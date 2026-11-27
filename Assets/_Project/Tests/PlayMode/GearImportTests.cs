using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using DryRun.Heist;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // Batch 08, tools and gear (docs/ART_PIPELINE.md; docs/art-review/Batch08_ToolsGear_UnityImport.md). Each imported
    // model against the batch's metrics.json, and the models where the level shows a stand-in. Batch 08b replaced the
    // full and open loot bags: their entries in that file are batch 08b's (with "batch": "Batch08b_LootBag"), and each
    // file is checked against the export of the batch it comes from. Editor types (GearPass, the
    // JSON reader, ShaderUtil) are reached by reflection: the test assembly does not reference the editor one.
    public class GearImportTests
    {
        const string MetricsPath = "Art/Export/Batch08_ToolsGear/metrics.json";
        const string Batch08 = "Batch08_ToolsGear";
        const string Batch08b = "Batch08b_LootBag";
        const string ToolFolder = "Assets/_Project/Art/Tools/";
        const string ArtFolder = "Assets/_Project/Materials/Art/M_";
        const string WearShader = "DryRun/Wear Lit";
        const string LitShader = "Universal Render Pipeline/Lit";
        const float Millimetre = 0.001f;
        const int Models = 11;

        // Slots that keep a plain Lit material on a tool (the round 1 rulings): the card prints, the glass, the LED.
        static readonly string[] Plain = { "M_KeyCard1", "M_KeyCard2", "M_Glass", "M_Led", "M_Led_Lit" };

        // The stand-ins the level shows today and the model each becomes (GearPass.Table): piece, replaced renderer, model.
        static readonly (string piece, string standIn, string model, int lods)[] StandIns =
        {
            ("Level/Pickups/Key Card L1", "Level/Pickups/Key Card L1", "SM_Tool_KeyCard_L1", 3),
            ("Level/Security/Guard/Belt Card", "Level/Security/Guard/Belt Card/Card", "SM_Tool_KeyCard_L2", 1),
            ("Level/Security/Guard/Eye", "Level/Security/Guard/Eye/Torch", "SM_Gear_Torch_A", 1),
        };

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

        static Type Editor(string name)
        {
            Type t = Type.GetType("DryRun.EditorTools." + name + ", DryRun.Editor");
            Assert.IsNotNull(t, "Editor type " + name + " not found");
            return t;
        }

        static GameObject Asset(string name) =>
            (GameObject)Editor("GearPass").GetMethod("Load", BindingFlags.Public | BindingFlags.Static).Invoke(null, new object[] { name });

        static string AssetPath(string name) =>
            (string)Editor("GearPass").GetMethod("AssetPathOf", BindingFlags.Public | BindingFlags.Static).Invoke(null, new object[] { name });

        static string MaterialPath(UnityEngine.Object m) =>
            (string)Editor("MaterialLibrary").GetMethod("AssetPath", BindingFlags.Public | BindingFlags.Static).Invoke(null, new object[] { m });

        static Dictionary<string, object> metrics;

        static Dictionary<string, object> ModelsOf()
        {
            if (metrics != null) return metrics;
            Assert.IsTrue(File.Exists(MetricsPath), "No " + MetricsPath);
            MethodInfo parse = Editor("DoorRefit+Json").GetMethod("Parse", BindingFlags.Public | BindingFlags.Static);
            var root = (Dictionary<string, object>)parse.Invoke(null, new object[] { File.ReadAllText(MetricsPath) });
            metrics = (Dictionary<string, object>)root["models"];
            Assert.AreEqual(Models, metrics.Count, "Control: the eleven models of batch 08");
            return metrics;
        }

        static Dictionary<string, object> D(object o) => (Dictionary<string, object>)o;
        static List<object> L(object o) => (List<object>)o;
        static float F(object o) => (float)(double)o;
        static Vector3 V(object o) { List<object> l = L(o); return new Vector3(F(l[0]), F(l[1]), F(l[2])); }

        static Transform Find(Transform root, string name) =>
            root.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == name && t != root && !(t.parent == root && t.name == root.name));

        static long Triangles(Mesh mesh)
        {
            long n = 0;
            for (int s = 0; s < mesh.subMeshCount; s++) n += mesh.GetIndexCount(s) / 3;
            return n;
        }

        // The bounds of meshes in the model root's space, from each mesh's own bounds (the vertices are not readable in
        // play mode). Exact where every part turns by right angles against the root; else (the bags' flaps) an outer box,
        // and exact comes back false.
        static Bounds RootBounds(Transform root, IEnumerable<MeshFilter> filters, out bool exact)
        {
            exact = true;
            bool first = true;
            var b = new Bounds();
            foreach (MeshFilter f in filters)
            {
                Matrix4x4 m = root.worldToLocalMatrix * f.transform.localToWorldMatrix;
                for (int r = 0; r < 3; r++)
                    for (int c = 0; c < 3; c++)
                    {
                        float e = Mathf.Abs(m[r, c]);
                        if (e > 1e-4f && Mathf.Abs(e - 1f) > 1e-4f) exact = false;
                    }

                Bounds mb = f.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    Vector3 p = m.MultiplyPoint3x4(mb.center + Vector3.Scale(mb.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1)));
                    if (first) { b = new Bounds(p, Vector3.zero); first = false; }
                    else b.Encapsulate(p);
                }
            }

            return b;
        }

        [Test]
        public void Every_Tool_Model_Imports_As_Its_Metrics()
        {
            var report = new List<string>();
            foreach (var pair in ModelsOf())
            {
                string name = pair.Key;
                Dictionary<string, object> m = D(pair.Value);
                GameObject asset = Asset(name);
                Assert.IsNotNull(asset, name + ": not imported");
                StringAssert.StartsWith(ToolFolder, AssetPath(name));
                Transform root = asset.transform;
                Assert.AreEqual(Vector3.one, root.localScale, name + ": import scale");
                Assert.IsEmpty(asset.GetComponentsInChildren<Collider>(true), name + ": the import generated a collider");
                Assert.IsEmpty(asset.GetComponentsInChildren<Camera>(true), name + ": camera");
                Assert.IsEmpty(asset.GetComponentsInChildren<Light>(true), name + ": light");

                // Hierarchy: every part under the part it rides on, its pivot where metrics.json has it (root space). Batch 08b
                // lists its three meshes by triangles only (triangles_by_part): each hangs under the model's root.
                var hidden = new HashSet<string>();
                long total = 0;
                var parts = m.TryGetValue("parts", out object listed) ? L(listed).Select(D).ToList()
                    : D(m["triangles_by_part"]).Select(kv => new Dictionary<string, object> { ["name"] = kv.Key, ["parent"] = name, ["triangles"] = kv.Value }).ToList();
                foreach (Dictionary<string, object> part in parts)
                {
                    string partName = (string)part["name"];
                    Transform t = Find(root, partName);
                    if (t == null) { report.Add($"{name}: no part {partName}"); continue; }
                    if (t.parent.name != (string)part["parent"]) report.Add($"{name}: {partName} hangs under {t.parent.name}, metrics {part["parent"]}");
                    Vector3 pivot = root.InverseTransformPoint(t.position);
                    if (part.ContainsKey("pivot_unity") && (pivot - V(part["pivot_unity"])).magnitude > Millimetre) report.Add($"{name}: {partName} pivot {pivot:F4}, metrics {V(part["pivot_unity"]):F4}");
                    var filter = t.GetComponent<MeshFilter>();
                    if (filter == null || filter.sharedMesh == null) { report.Add($"{name}: {partName} has no mesh"); continue; }
                    long tris = Triangles(filter.sharedMesh);
                    total += tris;
                    if (tris != (long)(double)part["triangles"]) report.Add($"{name}: {partName} {tris} triangles, metrics {part["triangles"]}");
                    if (!filter.sharedMesh.HasVertexAttribute(VertexAttribute.Color)) report.Add($"{name}: {partName} lost its Wear vertex colours");
                    if (part.TryGetValue("hidden_at_rest", out object h) && h is bool hide && hide) hidden.Add(partName);
                }

                if (total != (long)(double)m["triangles"]) report.Add($"{name}: {total} triangles, metrics {m["triangles"]}");

                // Grip, use and mount points: transforms, where metrics.json has them (root space).
                foreach (object o in L(m["empties"]))
                {
                    Dictionary<string, object> e = D(o);
                    Transform t = Find(root, (string)e["name"]);
                    if (t == null) { report.Add($"{name}: no empty {e["name"]}"); continue; }
                    if (t.GetComponent<MeshFilter>() != null) report.Add($"{name}: {e["name"]} is a mesh, not an empty");
                    string parent = e.TryGetValue("parent", out object p) ? (string)p : name;
                    if (t.parent.name != parent) report.Add($"{name}: {e["name"]} under {t.parent.name}, metrics {parent}");
                    Vector3 at = root.InverseTransformPoint(t.position);
                    if ((at - V(e["unity_local"])).magnitude > Millimetre) report.Add($"{name}: {e["name"]} at {at:F4}, metrics {V(e["unity_local"]):F4}");
                }

                // Bounds of the rest pose (hidden parts out) and the slot set.
                MeshFilter[] filters = asset.GetComponentsInChildren<MeshFilter>(true).Where(f => !hidden.Contains(f.name)).ToArray();
                Bounds b = RootBounds(root, filters, out bool exact);
                Dictionary<string, object> want = D(m["bounds_unity"]);
                Vector3 wantMin = V(want["min"]), wantMax = V(want["max"]);
                if (exact ? (b.min - wantMin).magnitude > Millimetre || (b.max - wantMax).magnitude > Millimetre
                          : Vector3.Max(b.min - wantMin, wantMax - b.max).magnitude > 0f && (Mathf.Max(b.min.x - wantMin.x, b.min.y - wantMin.y, b.min.z - wantMin.z, wantMax.x - b.max.x, wantMax.y - b.max.y, wantMax.z - b.max.z) > Millimetre))
                    report.Add($"{name}: bounds {b.min:F4}..{b.max:F4} ({(exact ? "exact" : "outer box")}), metrics {wantMin:F4}..{wantMax:F4}");
                var slots = new HashSet<string>(asset.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r => r.sharedMaterials).Select(x => x.name));
                var wanted = new HashSet<string>(L(m["material_slots"]).Cast<string>());
                if (!slots.SetEquals(wanted)) report.Add($"{name}: slots {string.Join(",", slots.OrderBy(s => s))}, metrics {string.Join(",", wanted.OrderBy(s => s))}");

                // LODs: one static mesh per file, its triangles as metrics.json says, its bounds within 3 mm of LOD0's.
                if (m.TryGetValue("lods", out object lods))
                    foreach (object o in L(lods))
                    {
                        Dictionary<string, object> lod = D(o);
                        string file = Path.GetFileNameWithoutExtension((string)lod["fbx"]);
                        GameObject l = Asset(file);
                        if (l == null) { report.Add($"{name}: no LOD file {file}"); continue; }
                        MeshFilter[] lf = l.GetComponentsInChildren<MeshFilter>(true);
                        if (lf.Length != 1) { report.Add($"{file}: {lf.Length} meshes, one wanted"); continue; }
                        if (Triangles(lf[0].sharedMesh) != (long)(double)lod["triangles"]) report.Add($"{file}: {Triangles(lf[0].sharedMesh)} triangles, metrics {lod["triangles"]}");
                        Bounds lb = RootBounds(l.transform, lf, out _);
                        if ((lb.min - wantMin).magnitude > 3f * Millimetre || (lb.max - wantMax).magnitude > 3f * Millimetre)
                            report.Add($"{file}: bounds {lb.min:F4}..{lb.max:F4} against the model's {wantMin:F4}..{wantMax:F4}");
                    }
            }

            Assert.IsEmpty(report, string.Join("\n", report));
        }

        [UnityTest]
        public IEnumerator The_Models_Replace_The_Level_Stand_Ins()
        {
            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                yield return Load(phase);
                int placed = 0;
                foreach (var row in StandIns)
                {
                    GameObject piece = GameObject.Find(row.piece);
                    // The night guard's objects are night only (PhaseGroup); where the day scene still holds them, they are checked too.
                    if (phase == LevelPhase.Day && row.piece.Contains("/Guard/") && (piece == null || !piece.activeInHierarchy)) continue;
                    Assert.IsNotNull(piece, row.piece);
                    GameObject standIn = GameObject.Find(row.standIn);
                    Assert.IsNotNull(standIn, row.standIn + ": the stand-in's object must stay (its collider and transform are gameplay)");
                    Assert.IsNull(standIn.GetComponent<MeshRenderer>(), row.standIn + " still renders under the model");
                    Transform model = piece.transform.Find(row.model);
                    Assert.IsNotNull(model, $"{row.model} is not under {row.piece}");
                    Assert.Less((model.lossyScale - Vector3.one).magnitude, 1e-4f, row.model + ": scale in the world");
                    Assert.IsEmpty(model.GetComponentsInChildren<Collider>(true), row.model + " collides");
                    LODGroup lods = model.GetComponent<LODGroup>();
                    Assert.IsNotNull(lods, row.model + ": no LODGroup");
                    Assert.AreEqual(row.lods, lods.lodCount, row.model + ": LOD count (ART_BIBLE 7)");
                    foreach (string empty in new[] { "Grip_R", "Use_Point" })
                        Assert.IsTrue(model.GetComponentsInChildren<Transform>(true).Any(t => t.name == empty), $"{row.model}: no {empty}");
                    foreach (MeshRenderer r in model.GetComponentsInChildren<MeshRenderer>(true))
                        foreach (Material material in r.sharedMaterials)
                        {
                            Assert.IsNotNull(material, $"{row.model}/{r.name}: a slot has no material");
                            StringAssert.StartsWith(ArtFolder, MaterialPath(material) ?? "", $"{row.model}/{r.name}: {material.name} is not an art material");
                            string shader = Plain.Contains(material.name) ? LitShader : WearShader;
                            Assert.AreEqual(shader, material.shader.name, $"{row.model}/{r.name}: {material.name}");
                        }

                    placed++;
                }

                Assert.GreaterOrEqual(placed, phase == LevelPhase.Night ? 3 : 1, "Control: the stand-ins of the phase");
            }
        }

        // The gameplay of the stand-ins is untouched: the card's pick-up box and the belt trigger as the builder made them,
        // the torch's light at the eye; the card model goes when the KeyCard object goes.
        [UnityTest]
        public IEnumerator Stand_In_Gameplay_Is_Unchanged()
        {
            yield return Load(LevelPhase.Night);
            GameObject card = GameObject.Find("Level/Pickups/Key Card L1");
            Assert.IsNotNull(card.GetComponent<KeyCard>());
            var box = card.GetComponent<BoxCollider>();
            Assert.IsNotNull(box, "The card's pick-up box");
            Assert.Less((box.bounds.min - new Vector3(1.95f, 0.9f, 12.3f)).magnitude, 1e-3f, "Pick-up box min");
            Assert.Less((box.bounds.max - new Vector3(2.09f, 0.93f, 12.39f)).magnitude, 1e-3f, "Pick-up box max");
            GameObject belt = GameObject.Find("Level/Security/Guard/Belt Card");
            var trigger = belt.GetComponent<SphereCollider>();
            Assert.IsTrue(trigger != null && trigger.isTrigger && Mathf.Abs(trigger.radius - 0.15f) < 1e-5f, "The belt card trigger");
            Assert.IsNotNull(belt.GetComponent<Pickpocket>());
            Assert.IsNotNull(GameObject.Find("Level/Security/Guard/Eye").GetComponent<Light>(), "The guard's torch light");

            Transform model = card.transform.Find("SM_Tool_KeyCard_L1");
            Assert.IsTrue(model.gameObject.activeInHierarchy);
            card.SetActive(false);
            Assert.IsFalse(model.gameObject.activeInHierarchy, "A taken card leaves its model behind");
        }

        static bool Same(object a, object b)
        {
            if (a is Dictionary<string, object> da && b is Dictionary<string, object> db)
                return da.Count == db.Count && da.All(kv => db.TryGetValue(kv.Key, out object v) && Same(kv.Value, v));
            if (a is List<object> la && b is List<object> lb) return la.Count == lb.Count && la.Zip(lb, Same).All(x => x);
            return Equals(a, b);
        }

        // Each model file in Art/Tools (and its LODs) is, byte for byte, the export of the batch its metrics entry names:
        // the full and open bags from batch 08b (and their entries are batch 08b's own, as exported), the folded bag and
        // the tools from batch 08. The two unique normal maps are batch 08b's too; the folded bag has none.
        [Test]
        public void Every_Tool_File_Is_Its_Batchs_Export()
        {
            var report = new List<string>();
            MethodInfo parse = Editor("DoorRefit+Json").GetMethod("Parse", BindingFlags.Public | BindingFlags.Static);
            var b08b = D(D(parse.Invoke(null, new object[] { File.ReadAllText($"Art/Export/{Batch08b}/metrics.json") }))["models"]);
            var from = new Dictionary<string, int>();
            foreach (var pair in ModelsOf())
            {
                Dictionary<string, object> m = D(pair.Value);
                string batch = m.TryGetValue("batch", out object b) ? (string)b : Batch08;
                from[batch] = from.TryGetValue(batch, out int n) ? n + 1 : 1;
                var files = new List<string> { pair.Key };
                if (m.TryGetValue("lods", out object lods)) files.AddRange(L(lods).Select(o => Path.GetFileNameWithoutExtension((string)D(o)["fbx"])));
                foreach (string file in files)
                {
                    string export = $"Art/Export/{batch}/{file}.fbx", asset = ToolFolder + file + ".fbx";
                    if (!File.Exists(export)) { report.Add($"{file}: no {export}"); continue; }
                    if (!File.ReadAllBytes(asset).SequenceEqual(File.ReadAllBytes(export))) report.Add($"{asset} is not {export}");
                }

                if (batch == Batch08b)
                {
                    var own = m.Where(kv => kv.Key != "batch" && kv.Key != "metrics" && kv.Key != "note").ToDictionary(kv => kv.Key, kv => kv.Value);
                    if (!b08b.TryGetValue(pair.Key, out object exported) || !Same(own, exported)) report.Add($"{pair.Key}: entry differs from Art/Export/{Batch08b}/metrics.json");
                    string map = $"T_{pair.Key.Substring(3)}_N.png";
                    if (!File.Exists(ToolFolder + map) || !File.ReadAllBytes(ToolFolder + map).SequenceEqual(File.ReadAllBytes($"Art/Export/{Batch08b}/{map}")))
                        report.Add($"{ToolFolder}{map} is not batch 08b's map");
                }
            }

            Assert.IsEmpty(report, string.Join("\n", report));
            Assert.AreEqual(2, from.TryGetValue(Batch08b, out int c) ? c : 0, "Control: the full and open bags come from batch 08b");
            Assert.AreEqual(Models - 2, from[Batch08], "Control: the folded bag and the tools come from batch 08");
            Assert.IsFalse(D(ModelsOf()["SM_Gear_Bag_Folded"]).ContainsKey("batch"), "The folded bag ships from batch 08 (Batch08b round 3 ruling)");
            Assert.IsFalse(File.ReadAllBytes(ToolFolder + "SM_Gear_Bag_Folded.fbx").SequenceEqual(File.ReadAllBytes($"Art/Export/{Batch08b}/SM_Gear_Bag_Folded.fbx")),
                "Control: batch 08b's folded bag differs from the one that ships");
            Assert.IsFalse(File.Exists(ToolFolder + "T_Gear_Bag_Folded_N.png"), "The folded bag (batch 08) has no unique map");
        }

        // Batch 08b's unique normal maps in Unity against Blender's reading of the same files (Editor/BagNormalCheck,
        // Tools/blender/bag_normal_probe.py): import settings, the imported texture against the PNG, the shader's UV1
        // tangent frame and green convention at Blender's sample points, and which submeshes take the map.
        [Test]
        public void Bag_Normal_Maps_Agree_With_Blender()
        {
            Type check = Editor("BagNormalCheck");
            check.GetMethod("Run", BindingFlags.Public | BindingFlags.Static).Invoke(null, null);
            var lines = (List<string>)check.GetField("Lines").GetValue(null);
            var problems = (List<string>)check.GetField("Problems").GetValue(null);
            foreach (string line in lines) Debug.Log("[DryRun] Bag normal check: " + line);
            Assert.IsEmpty(problems, string.Join("\n", problems) + "\n" + string.Join("\n", lines));
            Assert.Greater(lines.Count, 10, "Control: both states measured");
        }

        static object ShaderUtilCall(string method, params object[] args)
        {
            Type util = AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType("UnityEditor.ShaderUtil")).FirstOrDefault(t => t != null);
            Assert.IsNotNull(util, "UnityEditor.ShaderUtil not found");
            MethodInfo m = util.GetMethod(method, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static, null, args.Select(a => a.GetType()).ToArray(), null);
            Assert.IsNotNull(m, "ShaderUtil." + method + " not found");
            return m.Invoke(null, args);
        }

        // The wear shader is URP Lit plus the mask: it compiles, the SRP batcher takes it, and every wear material sets
        // the wear properties the Blender wear nodes use.
        [UnityTest]
        public IEnumerator Wear_Shader_Compiles_And_Is_Srp_Batcher_Compatible()
        {
            yield return Load(LevelPhase.Night);
            Shader shader = Shader.Find(WearShader);
            Assert.IsNotNull(shader, WearShader);
            Assert.IsTrue(shader.isSupported, WearShader + " is not supported here");
            Assert.IsFalse((bool)ShaderUtilCall("ShaderHasError", shader), WearShader + " has errors");
            // The editor answers the SRP batcher query only for a subshader it has drawn (else "Not initialized"): draw the
            // staff room counter, where the level 1 card's wear materials are, then compare with URP Lit drawn in the
            // same frame. Wherever Lit is compatible, the wear shader must be too.
            var holder = new GameObject("SRP Batcher Probe");
            var view = holder.AddComponent<Camera>();
            view.transform.SetPositionAndRotation(new Vector3(2.0f, 1.2f, 12.95f), Quaternion.Euler(27f, 180f, 0f));
            view.fieldOfView = 45f;
            var target = new RenderTexture(640, 360, 24);
            view.targetTexture = target;
            view.Render();
            view.targetTexture = null;
            UnityEngine.Object.Destroy(target);
            UnityEngine.Object.Destroy(holder);
            Shader lit = Shader.Find(LitShader);
            var codes = new List<string>();
            int compatible = 0;
            for (int s = 0; s < Mathf.Min(shader.subshaderCount, lit.subshaderCount); s++)
            {
                int wear = (int)ShaderUtilCall("GetSRPBatcherCompatibilityCode", shader, s);
                int plain = (int)ShaderUtilCall("GetSRPBatcherCompatibilityCode", lit, s);
                codes.Add($"subshader {s}: wear {wear} ({ShaderUtilCall("GetSRPBatcherCompatibilityIssueReason", shader, s, wear)}), Lit {plain}");
                if (plain != 0) continue;
                Assert.AreEqual(0, wear, WearShader + " is not SRP batcher compatible where URP Lit is:\n" + string.Join("\n", codes));
                compatible++;
            }

            Debug.Log("[DryRun] SRP batcher: " + string.Join("; ", codes));
            Assert.Greater(compatible, 0, "Control: a subshader both shaders were drawn with:\n" + string.Join("\n", codes));
            int wearMaterials = 0;
            foreach (MeshRenderer r in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                foreach (Material m in r.sharedMaterials)
                    if (m != null && m.shader == shader)
                    {
                        wearMaterials++;
                        Assert.Greater(m.GetFloat("_WearScale"), 100f, m.name + ": wear noise scale");
                        Assert.Greater(m.GetFloat("_WearChipWeight"), 0f, m.name + ": wear chip weight");
                    }

            Assert.Greater(wearMaterials, 5, "Control: the placed tools carry wear materials");
        }
    }
}
