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
            ["Galvanised"] = "M_Galvanised_Shelving",
            ["Plastic_Dark"] = "M_Device",
        };

        // The NavMesh of feature/M6-slice at 89b1a41, before any model was imported. The models add no collider, so the
        // bake must not move. A ticket that changes the layout on purpose updates this value in the same commit.
        const string NavMeshAt89b1a41 = "vertices 702, triangles 332, area 794.942 m2, hash 262B3B646C47B891";

        sealed class Row
        {
            public string model, piece, parent;
            public string[] replaces, shadowOnly;
            public Vector3 at;
            public float yaw, beyond;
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
                });
            }

            Assert.GreaterOrEqual(rows.Count, 16, "Control: batch 01 places sixteen models");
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

            Assert.AreEqual(16, seen.Count, "Batch 01 places sixteen models");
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

            Assert.AreEqual(14, compared, "Control: fourteen models replace builder boxes");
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

            Assert.AreEqual(16, models, "Control: the sixteen placed models");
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

                Assert.Greater(slots, 60, "Control: the slots of sixteen models");
            }
        }

        [UnityTest]
        public IEnumerator The_Models_Leave_The_NavMesh_Of_89b1a41()
        {
            yield return Load(LevelPhase.Night);
            NavMeshHolder holder = UnityEngine.Object.FindObjectsByType<NavMeshHolder>(FindObjectsInactive.Include).Single();
            Assert.AreEqual(NavMeshAt89b1a41, holder.fingerprint, "The NavMesh moved: a model or the import changed gameplay geometry");
        }

        // Review condition 2 (docs/art-review/Batch01_ShowroomFitout.md, round 2): both hinged leaves at full swing, their
        // hardware clear of the frame, the window display returns and the walls. The build measures it in edit mode, where
        // the meshes are readable and not yet statically batched, and fails on a hardware clash; this reads its report and
        // checks that the report belongs to the code that built the scene in play.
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
            Assert.AreEqual(4, checkedLines.Length, "Control: the front door both ways and the two showcase doors");
            foreach (string door in new[] { "Doors/Front Door at 90", "Doors/Front Door at -90", "Showcase West at 90", "Showcase East at 90" })
                Assert.IsTrue(checkedLines.Any(l => l.Contains(door) && !l.Contains(" 0 leaf triangles") && !l.Contains("(0 hardware)")), "Not checked: " + door);
            Assert.IsEmpty(clashes.Where(c => c.StartsWith("HARDWARE", StringComparison.Ordinal)), string.Join("\n", clashes));
            Assert.IsEmpty(clashes.Where(c => c.Contains("Showcase")), string.Join("\n", clashes));
        }
    }
}
