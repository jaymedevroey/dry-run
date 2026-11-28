using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using DryRun.Heist;
using DryRun.Level;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // The game's own Blender models in the level (docs/ART_PIPELINE.md; batch 01, the showroom fit-out). The level scene
    // after a rebuild. Editor types (ModelPass, the imported assets) are reached by reflection: the test assembly does not
    // reference the editor one.
    public class ArtImportTests
    {
        const string ArtFolder = "Assets/_Project/Materials/Art/M_";
        const string ModelFolder = "Assets/_Project/Art/";
        const string LitShader = "Universal Render Pipeline/Lit";
        const float Tolerance = 0.002f;   // ART_PIPELINE 2: core parts meet each box face within 1.5 mm, plus float noise

        // ART_PIPELINE 3, written out here on purpose: the art material each slot of the material contract resolves to.
        static readonly Dictionary<string, string> SlotMaterial = new Dictionary<string, string>
        {
            ["Wood_Veneer"] = "M_Prop",
            ["Stainless_Brushed"] = "M_Grille",
            ["Steel_Painted"] = "M_Door",
            ["Glass_Laminated"] = "M_Glass",
            ["Fabric_Felt"] = "M_Fabric_Cloth",
            ["Galvanised"] = "M_Galvanised_Plate",
            ["Plastic_Dark"] = "M_Device",
            // Batch 02 doors.
            ["Steel_Painted_Worn"] = "M_Steel_Painted_Worn",
            ["Steel_Painted_Secure"] = "M_Steel_Painted_Secure",
            ["Sign_Blue"] = "M_Sign_Blue",
            ["Plastic_White"] = "M_Contact",
            ["Plastic_Green"] = "M_BreakGlass",
        };

        // Batch 01's fourteen showroom rows plus the 59 models of the eleven doors in Art/Export/level_door_refit.json.
        const int Models = 73;
        const int NestedRows = 2;   // batch 06: the front door's leaf and frame (nested, ArchPass)
        const int ReplacingBoxes = 40;   // 42 before batch 06: the front door's two rows are nested now (NestedRows)

        // The NavMesh of feature/M6-slice at 89b1a41, before any model was imported. The models add no collider, so the
        // bake must not move. A ticket that changes the layout on purpose updates this value in the same commit: batch 05
        // (feature/M6-b05-import) cut the safe's box to the model's footprint (0.8 x 1.0 m to 0.63 x 0.75 m) and removed the
        // tray stand; was "vertices 702, triangles 332, area 794.942 m2, hash 262B3B646C47B891".
        const string NavMeshAt89b1a41 = "vertices 702, triangles 332, area 795.175 m2, hash 507DBC47C7B06C16";

        sealed class Row
        {
            public string model, piece, parent;
            public string[] replaces, shadowOnly;
            public Vector3 at;
            public float yaw, beyond;
            public string door;
            public bool hasWorld;
            public Bounds world;
        }

        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        static IEnumerator Load(LevelPhase phase)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
        }

        static Type Pass
        {
            get
            {
                Type t = Type.GetType("DryRun.EditorTools.ModelPass, DryRun.Editor");
                Assert.IsNotNull(t, "Editor type ModelPass not found");
                return t;
            }
        }

        static object Call(string method, Type[] signature, params object[] args)
        {
            MethodInfo m = Pass.GetMethod(method, BindingFlags.Public | BindingFlags.Static, null, signature, null);
            Assert.IsNotNull(m, "ModelPass." + method + " not found");
            return m.Invoke(null, args);
        }

        static List<Row> Table()
        {
            var rows = new List<Row>();
            foreach (object o in (Array)Pass.GetField("Table").GetValue(null))
            {
                Type t = o.GetType();
                T F<T>(string name) => (T)t.GetField(name).GetValue(o);
                rows.Add(new Row
                {
                    model = F<string>("model"), piece = F<string>("piece"), parent = F<string>("parent"),
                    replaces = F<string[]>("replaces"), shadowOnly = F<string[]>("shadowOnly"),
                    at = F<Vector3>("at"), yaw = F<float>("yaw"), beyond = F<float>("beyond"),
                    door = F<string>("door"), hasWorld = F<bool>("hasWorld"), world = F<Bounds>("world"),
                });
            }

            Assert.AreEqual(Models, rows.Count, "Control: batch 01's showroom and the doors of the refit file");
            // Batch 06's front door (SM_Door_Leaf_Front_B, SM_Door_Frame_Front_B) comes through the same refit rows but is a
            // nested model with states, placed by ArchPass; its checks are Batch06Tests'. These checks are single-mesh rows.
            rows.RemoveAll(r => r.model.EndsWith("_Front_B", StringComparison.Ordinal));
            Assert.AreEqual(Models - NestedRows, rows.Count, "Control: the batch 06 front door's two rows");
            return rows;
        }

        static Transform Level()
        {
            GameObject level = GameObject.Find("Level");
            Assert.IsNotNull(level, "No Level");
            return level.transform;
        }

        // Every moving part as it was built: doors closed, grilles up.
        static void Rest(Transform level)
        {
            foreach (Door door in level.GetComponentsInChildren<Door>(true)) door.pivot.localRotation = Quaternion.identity;
            foreach (Shutter shutter in level.GetComponentsInChildren<Shutter>(true))
                if (shutter.leaf != null) shutter.leaf.localPosition = shutter.upPosition;
        }

        // The model a row placed: the child of its parent with the model's name nearest to its placement.
        static MeshRenderer Placed(Transform level, Row row)
        {
            Transform parent = level.Find(row.parent);
            Assert.IsNotNull(parent, $"{row.model}: no parent {row.parent}");
            MeshRenderer best = null;
            foreach (Transform child in parent)
            {
                if (child.name != row.model) continue;
                var r = child.GetComponent<MeshRenderer>();
                if (r != null && (best == null || (child.position - row.at).sqrMagnitude < (best.transform.position - row.at).sqrMagnitude)) best = r;
            }

            Assert.IsNotNull(best, $"{row.model} is not under {row.parent}");
            return best;
        }

        static List<Transform> Resolve(Transform piece, string path)
        {
            var current = new List<Transform> { piece };
            if (string.IsNullOrEmpty(path)) return current;
            foreach (string part in path.Split('/'))
                current = current.SelectMany(t => t.Cast<Transform>().Where(c => c.name == part)).ToList();
            return current;
        }

        // A builder box is a unit cube under its transform (LevelKit.Box, Flap); its renderer is gone, its transform stays.
        static Bounds BoxOf(Transform t)
        {
            var b = new Bounds(t.TransformPoint(Vector3.zero), Vector3.zero);
            for (int i = 0; i < 8; i++)
                b.Encapsulate(t.TransformPoint(new Vector3((i & 1) - 0.5f, ((i >> 1) & 1) - 0.5f, ((i >> 2) & 1) - 0.5f)));
            return b;
        }

        [UnityTest]
        public IEnumerator Every_Batch_Model_Is_In_The_Scene_At_Its_Builder_Placement()
        {
            yield return Load(LevelPhase.Night);
            Transform level = Level();
            Rest(level);
            var seen = new HashSet<MeshRenderer>();
            foreach (Row row in Table())
            {
                MeshRenderer r = Placed(level, row);
                Assert.IsTrue(seen.Add(r), $"{row.model} at {row.at} shares its object with another row");
                Assert.IsTrue(r.enabled && r.gameObject.activeInHierarchy, $"{row.model} is not shown");
                Assert.Less((r.transform.position - row.at).magnitude, 0.001f, $"{row.model}: at {r.transform.position:F3}, placement {row.at:F3}");
                Assert.Less(Quaternion.Angle(r.transform.rotation, Quaternion.Euler(0f, row.yaw, 0f)), 0.05f, $"{row.model}: yaw");
                Assert.Less((r.transform.lossyScale - Vector3.one).magnitude, 1e-4f, $"{row.model}: scale {r.transform.lossyScale}");
                string asset = (string)Call("AssetPathOf", new[] { typeof(string) }, row.model);
                Assert.IsNotNull(asset, $"{row.model}: no imported model");
                StringAssert.StartsWith(ModelFolder, asset);
                Mesh mesh = r.GetComponent<MeshFilter>().sharedMesh;
                Assert.IsNotNull(mesh, row.model + ": no mesh");
                if (!r.isPartOfStaticBatch) Assert.AreEqual(Call("MeshOf", new[] { typeof(string) }, row.model), mesh, $"{row.model}: not the imported mesh");
            }

            Assert.AreEqual(Models - NestedRows, seen.Count, "Every row placed its own model");
        }

        [UnityTest]
        public IEnumerator Batch_Models_Match_The_Boxes_They_Replace()
        {
            yield return Load(LevelPhase.Night);
            Transform level = Level();
            Rest(level);
            int compared = 0;
            foreach (Row row in Table())
            {
                MeshRenderer r = Placed(level, row);
                Bounds model = r.bounds;
                if (row.hasWorld)
                {
                    // A door model the refit file measured as built (devices, signs, readers): where the art side put it.
                    Assert.Less((model.min - row.world.min).magnitude, Tolerance, $"{row.model} on {row.door}: min {model.min:F4}, file {row.world.min:F4}");
                    Assert.Less((model.max - row.world.max).magnitude, Tolerance, $"{row.model} on {row.door}: max {model.max:F4}, file {row.world.max:F4}");
                }

                if (row.piece == null && row.door != null)
                {
                    // Render only on a door (ironmongery, readers, signs): on its leaf or beside its opening, never loose.
                    Door door = level.Find("Doors/" + row.door).GetComponent<Door>();
                    Bounds near = door.leaf.bounds;
                    near.Expand(new Vector3(0.6f, 0.2f, 0.6f));
                    Assert.IsTrue(near.Intersects(model), $"{row.model} on {row.door} is not at its door ({model.center:F3})");
                    continue;
                }

                if (row.piece == null)
                {
                    // Render only (the chairs): it stands on the floor at its stop.
                    Assert.Less(Mathf.Abs(model.min.y - row.at.y), Tolerance, $"{row.model} does not stand on the floor");
                    Assert.Less(Vector2.Distance(new Vector2(model.center.x, model.center.z), new Vector2(row.at.x, row.at.z)), 0.05f, $"{row.model} is not at its stop");
                    continue;
                }

                Transform piece = level.Find(row.piece);
                var boxes = new List<Bounds>();
                foreach (string path in row.replaces)
                    foreach (Transform t in Resolve(piece, path))
                    {
                        Assert.IsNull(t.GetComponent<MeshRenderer>(), $"{row.model}: the box {t.name} it replaces still renders");
                        boxes.Add(BoxOf(t));
                    }

                foreach (string path in row.shadowOnly)
                {
                    Transform t = level.Find(path);
                    Assert.IsNotNull(t, path);
                    Assert.AreEqual(UnityEngine.Rendering.ShadowCastingMode.ShadowsOnly, t.GetComponent<MeshRenderer>().shadowCastingMode, path + " renders twice");
                    boxes.Add(t.GetComponent<MeshRenderer>().bounds);
                }

                Assert.IsNotEmpty(boxes, row.model + ": nothing to compare with");
                Bounds union = boxes[0];
                foreach (Bounds b in boxes) union.Encapsulate(b);
                for (int axis = 0; axis < 3; axis++)
                {
                    float under = Mathf.Max(model.min[axis] - union.min[axis], union.max[axis] - model.max[axis]);
                    float over = Mathf.Max(union.min[axis] - model.min[axis], model.max[axis] - union.max[axis]);
                    Assert.LessOrEqual(under, Tolerance, $"{row.model}: {under * 1000f:0.0} mm short of its boxes on {"xyz"[axis]}");
                    Assert.LessOrEqual(over, row.beyond + Tolerance, $"{row.model}: {over * 1000f:0.0} mm beyond its boxes on {"xyz"[axis]} (hardware allowance {row.beyond * 1000f:0.0} mm)");
                }

                compared++;
            }

            Assert.AreEqual(ReplacingBoxes, compared, "Control: the models that replace builder boxes");
        }

        [UnityTest]
        public IEnumerator No_Imported_Mesh_Collides()
        {
            yield return Load(LevelPhase.Night);
            Transform level = Level();
            var names = new HashSet<string>(Table().Select(r => r.model));
            int models = 0;
            foreach (MeshRenderer r in level.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!names.Contains(r.name)) continue;
                models++;
                Assert.IsEmpty(r.GetComponentsInChildren<Collider>(true), r.name + " collides");
                Assert.IsNull(r.GetComponent<Rigidbody>(), r.name + " has a body");
            }

            Assert.AreEqual(Models - NestedRows, models, "Control: every placed single-mesh model");
            Assert.IsEmpty(level.GetComponentsInChildren<MeshCollider>(true), "A render mesh became a collider");

            // The import itself: no colliders, cameras or lights in any model of the pipeline.
            foreach (string name in names)
            {
                var asset = (GameObject)Call("Load", new[] { typeof(string) }, name);
                Assert.IsNotNull(asset, name);
                Assert.IsEmpty(asset.GetComponentsInChildren<Collider>(true), name + ": the import generated a collider");
                Assert.IsEmpty(asset.GetComponentsInChildren<Camera>(true), name + ": the import brought a camera");
                Assert.IsEmpty(asset.GetComponentsInChildren<Light>(true), name + ": the import brought a light");
                Assert.AreEqual(1, asset.GetComponentsInChildren<MeshFilter>(true).Length, name + ": one mesh per model");
                Assert.AreEqual(Vector3.one, asset.transform.localScale, name + ": import scale");
                Assert.AreEqual(Quaternion.identity, asset.transform.localRotation, name + ": import axes left a root rotation");
            }
        }

        [UnityTest]
        public IEnumerator Every_Slot_Resolves_To_Its_Art_Material()
        {
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Night })
            {
                yield return Load(phase);
                Transform level = Level();
                int slots = 0;
                foreach (Row row in Table())
                {
                    MeshRenderer r = Placed(level, row);
                    var asset = (GameObject)Call("Load", new[] { typeof(string) }, row.model);
                    Material[] source = asset.GetComponent<MeshRenderer>().sharedMaterials;
                    Material[] used = r.sharedMaterials;
                    Assert.AreEqual(source.Length, used.Length, $"{row.model}: one material per slot");
                    for (int i = 0; i < used.Length; i++)
                    {
                        Assert.IsTrue(SlotMaterial.TryGetValue(source[i].name, out string want), $"{row.model}: slot {source[i].name} is not in the material contract");
                        Assert.IsNotNull(used[i], $"{row.model}: slot {source[i].name} has no material");
                        Assert.AreEqual(want, used[i].name, $"{row.model}: slot {source[i].name}");
                        string path = (string)Type.GetType("DryRun.EditorTools.MaterialLibrary, DryRun.Editor")
                            .GetMethod("AssetPath", BindingFlags.Public | BindingFlags.Static).Invoke(null, new object[] { used[i] });
                        StringAssert.StartsWith(ArtFolder, path ?? "", $"{row.model}: slot {source[i].name} is not an art material");
                        Assert.AreEqual(LitShader, used[i].shader.name, $"{row.model}: slot {source[i].name}");
                        slots++;
                    }

                    Assert.IsFalse(r.HasPropertyBlock(), row.model + ": property block");
                }

                Assert.Greater(slots, 160, "Control: the slots of every placed model");
            }
        }

        [UnityTest]
        public IEnumerator The_Models_Leave_The_NavMesh_Of_89b1a41()
        {
            yield return Load(LevelPhase.Night);
            NavMeshHolder holder = UnityEngine.Object.FindObjectsByType<NavMeshHolder>(FindObjectsInactive.Include).Single();
            Assert.AreEqual(NavMeshAt89b1a41, holder.fingerprint, "The NavMesh moved: a model or the import changed gameplay geometry");
        }

        // Review condition 2 of batch 01 and the batch 02 review's Unity points: every hinged leaf with a model, through its
        // whole swing (every 10 degrees for a one-way door), its leaf, ironmongery and signs clear of the frame, the walls,
        // the trims and every device. The art side measured 0.0 mm on every door; any depth here is a finding. The build
        // measures it in edit mode, where the meshes are readable and not yet statically batched; this reads its report
        // and checks that the report belongs to the code that built the scene in play.
        [UnityTest]
        public IEnumerator Hinged_Leaves_Swing_Clear_With_Their_Hardware()
        {
            yield return Load(LevelPhase.Night);
            string path = (string)Pass.GetField("ReportPath").GetValue(null);
            Assert.IsTrue(System.IO.File.Exists(path), "No model pass report: rebuild the level");
            string[] lines = System.IO.File.ReadAllLines(path);
            Assert.AreEqual("code " + NavMeshHolder.CodeHash(), lines[0], "The model pass report is from another build: rebuild the level");
            string[] checkedLines = lines.Where(l => l.StartsWith("checked ", StringComparison.Ordinal)).ToArray();
            string[] clashes = lines.Where(l => l.StartsWith("HARDWARE ", StringComparison.Ordinal) || l.StartsWith("BODY ", StringComparison.Ordinal)).ToArray();
            foreach (string line in checkedLines.Concat(clashes)) Debug.Log("[DryRun] Swing: " + line);
            var doors = new List<string> { "Showcase West", "Showcase East" };
            foreach (Row row in Table()) if (row.door != null && !doors.Contains("Doors/" + row.door)) doors.Add("Doors/" + row.door);
            // Batch 06's front door is no single-mesh row any more, but its leaf still swings through the same check.
            if (!doors.Contains("Doors/Front Door")) doors.Add("Doors/Front Door");
            Assert.AreEqual(13, doors.Count, "Control: two showcase doors and the eleven doors of the refit file");
            foreach (string door in doors)
                for (int angle = 10; angle <= 90; angle += 10)
                    Assert.IsTrue(checkedLines.Any(l => l.Contains(door + " at " + angle + " deg") && !l.Contains(" 0 leaf triangles")), $"Not checked: {door} at {angle}");
            Assert.IsEmpty(clashes, "Swing clashes:\n" + string.Join("\n", clashes));
        }

        // The batch 02 review's Unity points: lettering stays geometry (no printed texture on any sign), the staff sign's
        // builder box is gone, the device boxes sit on the models, and both kinds of card reader carry a standby LED.
        [UnityTest]
        public IEnumerator Door_Signs_Devices_And_Reader_Leds_Are_Where_The_Hardware_Is()
        {
            yield return Load(LevelPhase.Night);
            Transform level = Level();
            Rest(level);
            Assert.IsNull(level.Find("Doors/Staff Door/Pivot/Staff Only Sign"), "The printed staff sign box is still there under the model");
            List<Row> rows = Table();
            foreach (Row row in rows.Where(r => r.model.StartsWith("SM_Door_Sign_", StringComparison.Ordinal)))
            {
                MeshRenderer r = Placed(level, row);
                foreach (Material m in r.sharedMaterials)
                    Assert.IsFalse(m.mainTexture != null && m.mainTexture.name.StartsWith("TG_Sign_", StringComparison.Ordinal), $"{row.model}: lettering printed, not geometry");
                Mesh mesh = r.GetComponent<MeshFilter>().sharedMesh;
                long indices = 0;
                for (int i = 0; i < mesh.subMeshCount; i++) indices += mesh.GetIndexCount(i);
                Assert.Greater(indices / 3, 300, row.model + ": no lettering geometry");
            }

            foreach (var (box, model) in new[]
            {
                ("Security/Alarm/Back Door Contact", "SM_Door_Contact_A"), ("Security/Alarm/Stockroom Door Contact", "SM_Door_Contact_A"),
                ("Security/Alarm/Strong Room Door Contact", "SM_Door_Contact_A"), ("Security/Alarm/Keypad", "SM_Device_Keypad_Alarm_A"),
                ("Doors/Stockroom Door/Maglock", "SM_Door_Maglock_A"), ("Doors/Strong Room Door/Maglock", "SM_Door_Maglock_A"),
            })
            {
                Transform t = level.Find(box);
                Assert.IsNotNull(t, box);
                Bounds b = BoxOf(t);
                Row row = rows.Single(r => r.model == model && r.piece != null &&
                    (r.piece == box || r.replaces.Length == 1 && r.piece + "/" + r.replaces[0] == box));
                Assert.Less((b.min - row.world.min).magnitude, Tolerance, box + " is not where its model is");
                Assert.Less((b.max - row.world.max).magnitude, Tolerance, box + " is not where its model is");
            }

            Practical[] leds = level.GetComponentsInChildren<Practical>(true).Where(p => p.name == "Reader LED").ToArray();
            int readers = rows.Count(r => r.model.StartsWith("SM_Door_Reader_", StringComparison.Ordinal));
            Assert.AreEqual(10, readers, "Control: a reader on both faces of the five card doors");
            Assert.AreEqual(readers, leds.Length, "Every card reader carries a standby LED");
            foreach (Practical led in leds)
            {
                Assert.AreEqual(Practical.Kind.Standby, led.kind, "A reader LED is a standby LED");
                Assert.IsTrue(led.Lit, "Reader LED dark at night with the power on: " + led.transform.parent.name);
                Assert.IsNull(led.GetComponent<Collider>(), "An LED collides");
                MeshRenderer reader = led.transform.parent.GetComponentsInChildren<MeshRenderer>(true)
                    .Where(m => m.name.StartsWith("SM_Door_Reader_", StringComparison.Ordinal))
                    .OrderBy(m => (m.bounds.center - led.transform.position).sqrMagnitude).First();
                Bounds lens = reader.bounds;
                lens.Expand(0.004f);   // the LED stands up to 0.8 mm proud of the lens
                Assert.IsTrue(lens.Contains(led.GetComponent<Renderer>().bounds.center), $"{led.transform.parent.name}: LED off its reader");
            }
        }
    }
}
