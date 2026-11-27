using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using static DryRun.EditorTools.LevelKit;

namespace DryRun.EditorTools
{
    // Batch 08, tools and gear (docs/ART_PIPELINE.md 3 and 5; metrics.json "integration"), in the level. The models keep
    // their hierarchy (ArtImport): a root named after the model, each part under the part it rides on, the Grip_R,
    // Grip_L, Use_Point and Mount_Point empties as transforms. Each row puts one model where the level already shows a
    // stand-in for it, as that stand-in's visual: the stand-in loses only its MeshRenderer and MeshFilter, so its
    // collider, trigger, interactable and transform stay as they were, and the model gets no collider. Where the game
    // shows nothing for a tool there is no row (docs/art-review/Batch08_ToolsGear_UnityImport.md, "Not in the game yet").
    // Called by ModelPass.Apply; ArtSnapshots lays the whole kit out on the workshop bench with Instantiate.
    public static class GearPass
    {
        public const string MetricsPath = "Art/Export/Batch08_ToolsGear/metrics.json";
        public const string Folder = LevelKit.Root + "/Art/Tools";

        // ART_BIBLE 7: LOD0 above 25 % screen height, LOD1 above 10 %, LOD2 down to the cull at 1.5 %; a model under 0.3 m
        // has one LOD, culled below 1 %.
        public static readonly float[] LodHeights = { 0.25f, 0.10f, 0.015f };
        public const float SmallCull = 0.01f;

        public sealed class Row
        {
            public string model;
            public string piece;       // the builder object that shows the stand-in (path under Level)
            public string parent;      // where the model hangs
            public string[] replaces;  // renderers removed, relative to the piece ("" the piece itself)
            public bool local;         // at and euler in the parent's space (a moving parent), else world
            public Vector3 at;
            public Vector3 euler;
            public bool lit;           // the model's torch is on (its Emissive slot glows)
        }

        public static readonly Row[] Table =
        {
            // The level 1 spare card on the staff room's kitchen counter (top 0.9 m, x 1.5 to 2.5, z 12.1 to 12.7). The model
            // lies flat as built, the card on the stand-in's centre, its lanyard laid out west along the counter (yaw -90:
            // east it ran over the kettle's standby LED at x 2.3), the hook's underside on the top. Under the KeyCard
            // object, so it goes when the card is taken.
            new Row { model = "SM_Tool_KeyCard_L1", piece = "Pickups/Key Card L1", parent = "Pickups/Key Card L1", replaces = new[] { "" },
                at = V(2.02f, 0.9039f, 12.345f), euler = V(0f, -90f, 0f) },
            // The night guard's level 2 card on his belt at the back (the Pickpocket trigger): the holder clipped at 1.04 m,
            // hanging down (x -90), its face outward (-z), its back on the body's surface (0.35 m behind his centre).
            new Row { model = "SM_Tool_KeyCard_L2", piece = "Security/Guard/Belt Card", parent = "Security/Guard/Belt Card", replaces = new[] { "Card" },
                local = true, at = V(0f, 0.04f, -0.059f), euler = V(-90f, 0f, 0f) },
            // The night guard's torch at his eye, beam along +z: the lens (Use_Point) where the stand-in's front was, 0.16 m
            // ahead of the light. Lit: the guard's torch is always on at night.
            new Row { model = "SM_Gear_Torch_A", piece = "Security/Guard/Eye", parent = "Security/Guard/Eye", replaces = new[] { "Torch" },
                local = true, at = V(0f, 0f, 0.026f), euler = V(0f, 0f, 0f), lit = true },
        };

        public static void Apply(Transform level, List<string> problems, List<string> report)
        {
            report.Add("");
            report.Add("Gear pass (batch 08 tools and gear): placements");
            foreach (Row row in Table) Place(level, row, problems, report);
            Kit(level, problems, report);
        }

        // The models the runtime gear presenter (Scripts/Gear) shows while a tool or the bag is in use: one prefab each,
        // written under Generated/Gear like the art materials, and wired to a GearKit on the level, so the built player
        // instantiates them without a path. The moving tools (drill, cutter) keep LOD0 only: the LOD meshes are single static
        // meshes, so at a distance the carriage would jump back to rest and the arm stop.
        public const string KitFolder = LevelKit.Root + "/Generated/Gear";

        static readonly (string model, bool animated)[] KitModels =
        {
            ("SM_Tool_Drill_Mag_A", true), ("SM_Tool_Drill_Bits_A", false), ("SM_Tool_GlassCutter_A", true),
            ("SM_Gear_Bag_Open", false), ("SM_Gear_Bag_Full", false),
            // The held view (HeldGearView) poses the lock pick and the crowbar in first person: LOD0 only, like the moving tools.
            ("SM_Tool_LockPick_Set", true), ("SM_Tool_Crowbar_A", true),
        };

        static void Kit(Transform level, List<string> problems, List<string> report)
        {
            if (!AssetDatabase.IsValidFolder(LevelKit.Root + "/Generated")) AssetDatabase.CreateFolder(LevelKit.Root, "Generated");
            if (!AssetDatabase.IsValidFolder(KitFolder)) AssetDatabase.CreateFolder(LevelKit.Root + "/Generated", "Gear");
            var prefabs = new GameObject[KitModels.Length];
            report.Add("");
            report.Add("Gear kit (runtime presenter prefabs)");
            for (int i = 0; i < KitModels.Length; i++)
            {
                (string name, bool animated) = KitModels[i];
                GameObject model = Instantiate(name, null, Vector3.zero, Quaternion.identity, false, problems);
                if (model == null) continue;
                if (animated)
                {
                    Object.DestroyImmediate(model.GetComponent<LODGroup>());
                    foreach (string lod in Metrics.Lods(name))
                    {
                        Transform child = model.transform.Find(lod);
                        if (child != null) Object.DestroyImmediate(child.gameObject);
                    }
                }

                foreach (Transform t in model.GetComponentsInChildren<Transform>(true))
                {
                    t.gameObject.layer = 0;
                    t.gameObject.isStatic = false;
                }

                foreach (Collider c in model.GetComponentsInChildren<Collider>(true))
                    problems.Add($"Gear kit: {name} has a collider {c.name}: the presenter's models must not touch gameplay");
                string path = $"{KitFolder}/{name}.prefab";
                prefabs[i] = PrefabUtility.SaveAsPrefabAsset(model, path);
                Object.DestroyImmediate(model);
                if (prefabs[i] == null) { problems.Add($"Gear kit: could not save {path}"); continue; }
                report.Add($"{name}: {path}, {prefabs[i].GetComponentsInChildren<MeshRenderer>(true).Length} renderers{(animated ? ", LOD0 only" : "")}");
            }

            var holder = new GameObject("Gear Kit");
            holder.transform.SetParent(level, false);
            var kit = holder.AddComponent<DryRun.Gear.GearKit>();
            kit.drill = prefabs[0];
            kit.bitCase = prefabs[1];
            kit.cutter = prefabs[2];
            kit.bagOpen = prefabs[3];
            kit.bagFull = prefabs[4];
            kit.lockPick = prefabs[5];
            kit.crowbar = prefabs[6];
            if (kit.lockPick == null || kit.crowbar == null) problems.Add("Gear kit: a held tool model is missing; the held view will not show it");
            if (!kit.Complete) problems.Add("Gear kit: a model is missing; the presenter will show nothing");
        }

        static void Place(Transform level, Row row, List<string> problems, List<string> report)
        {
            Transform piece = level.Find(row.piece);
            Transform parent = level.Find(row.parent);
            if (piece == null || parent == null) { problems.Add($"Gear pass: {row.model}: no {(piece == null ? row.piece : row.parent)}"); return; }
            var replaced = new List<GameObject>();
            foreach (string path in row.replaces)
            {
                Transform t = path == "" ? piece : piece.Find(path);
                if (t == null || t.GetComponent<MeshRenderer>() == null) { problems.Add($"Gear pass: {row.model}: no stand-in renderer {row.piece}/{path}"); continue; }
                replaced.Add(t.gameObject);
            }

            if (replaced.Count == 0) return;
            GameObject like = replaced[0];
            ShadowCastingMode shadows = like.GetComponent<MeshRenderer>().shadowCastingMode;
            Vector3 at = row.local ? parent.TransformPoint(row.at) : row.at;
            Quaternion rotation = row.local ? parent.rotation * Quaternion.Euler(row.euler) : Quaternion.Euler(row.euler);
            GameObject model = Instantiate(row.model, parent, at, rotation, row.lit, problems);
            if (model == null) return;
            foreach (Transform t in model.GetComponentsInChildren<Transform>(true))
            {
                t.gameObject.layer = like.layer;
                t.gameObject.isStatic = like.isStatic;
            }

            foreach (MeshRenderer r in model.GetComponentsInChildren<MeshRenderer>(true)) r.shadowCastingMode = shadows;
            foreach (GameObject box in replaced)
            {
                Object.DestroyImmediate(box.GetComponent<MeshRenderer>());
                Object.DestroyImmediate(box.GetComponent<MeshFilter>());
            }

            LODGroup lods = model.GetComponent<LODGroup>();
            report.Add(string.Format(CultureInfo.InvariantCulture, "{0} at {1} rot {2} under {3}: replaces {4} renderers; {5} renderers, {6} LODs; shadows {7}, layer {8}, static {9}{10}",
                row.model, model.transform.position.ToString("F4"), model.transform.rotation.eulerAngles.ToString("F1"), row.parent, replaced.Count,
                model.GetComponentsInChildren<MeshRenderer>(true).Length, lods != null ? lods.lodCount : 0, shadows, like.layer, like.isStatic, row.lit ? "; lit" : ""));
        }

        // A copy of a model under parent at a world pose: its hierarchy with every slot on its art material (the worn
        // variants, MaterialLibrary.GearSlot), the parts metrics.json hides at rest hidden, and a LODGroup with the _LOD1
        // and _LOD2 files as single static meshes under the root (one LOD for a model under 0.3 m), at scale 1 in the
        // world. No colliders, cameras or lights: the import brings none.
        public static GameObject Instantiate(string name, Transform parent, Vector3 position, Quaternion rotation, bool lit, List<string> problems)
        {
            GameObject asset = Asset(name);
            if (asset == null) { problems.Add($"Gear pass: no model {name} under {Folder}"); return null; }
            var model = (GameObject)Object.Instantiate(asset);
            model.name = name;
            model.transform.SetParent(parent, false);
            model.transform.SetPositionAndRotation(position, rotation);
            Unscale(model.transform, problems);
            string normalMap = ArtImport.UniqueNormalMap(AssetPathOf(name));

            var lod0 = new List<Renderer>();
            foreach (MeshRenderer r in model.GetComponentsInChildren<MeshRenderer>(true))
            {
                Map(r, name, normalMap, lit, problems);
                r.receiveGI = ReceiveGI.LightProbes;
                if (Metrics.HiddenAtRest(name, r.name)) r.enabled = false;
                else lod0.Add(r);
            }

            var levels = new List<LOD>();
            List<string> files = Metrics.Lods(name);
            if (files.Count == 0)
                levels.Add(new LOD(Metrics.Size(name) < 0.3f ? SmallCull : LodHeights[LodHeights.Length - 1], lod0.ToArray()));
            else
            {
                levels.Add(new LOD(LodHeights[0], lod0.ToArray()));
                for (int k = 0; k < files.Count; k++)
                {
                    GameObject lodAsset = Asset(files[k]);
                    MeshFilter source = lodAsset != null ? lodAsset.GetComponent<MeshFilter>() : null;
                    if (source == null) { problems.Add($"Gear pass: {name}: no LOD model {files[k]}"); continue; }
                    var child = new GameObject(files[k]);
                    child.transform.SetParent(model.transform, false);
                    child.AddComponent<MeshFilter>().sharedMesh = source.sharedMesh;
                    var r = child.AddComponent<MeshRenderer>();
                    r.sharedMaterials = lodAsset.GetComponent<MeshRenderer>().sharedMaterials;
                    Map(r, name, normalMap, lit, problems);
                    r.receiveGI = ReceiveGI.LightProbes;
                    levels.Add(new LOD(LodHeights[Mathf.Min(k + 1, LodHeights.Length - 1)], new Renderer[] { r }));
                }
            }

            LODGroup group = model.AddComponent<LODGroup>();
            group.SetLODs(levels.ToArray());
            group.RecalculateBounds();
            return model;
        }

        static GameObject Asset(string name)
        {
            foreach (string guid in AssetDatabase.FindAssets(name + " t:Model", new[] { Folder }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (Path.GetFileNameWithoutExtension(path) == name) return AssetDatabase.LoadAssetAtPath<GameObject>(path);
            }

            return null;
        }

        // The imported model of a batch 08 file name (its LOD files too), for tests reached by reflection.
        public static GameObject Load(string name) => Asset(name);

        public static string AssetPathOf(string name)
        {
            GameObject go = Asset(name);
            return go != null ? AssetDatabase.GetAssetPath(go) : null;
        }

        // Every slot of a renderer, from its imported placeholder's name (the slot name), to its art material; on a model
        // with a unique normal map (batch 08b) the slots that carry UV1 take the model's variant (MaterialLibrary.BagSlot).
        static void Map(MeshRenderer r, string model, string normalMap, bool lit, List<string> problems)
        {
            Material[] slots = r.sharedMaterials;
            var materials = new Material[slots.Length];
            for (int i = 0; i < slots.Length; i++)
            {
                string slot = SlotName(slots[i]);
                materials[i] = MaterialLibrary.BagSlot(model, slot, normalMap) ?? MaterialLibrary.GearSlot(slot, lit, problems);
            }

            r.sharedMaterials = materials;
        }

        // Blender's duplicate-name suffix (".001") is not part of the slot name.
        public static string SlotName(Material m)
        {
            if (m == null) return "(none)";
            string n = m.name;
            int dot = n.LastIndexOf('.');
            return dot > 0 && dot + 4 == n.Length && int.TryParse(n.Substring(dot + 1), out _) ? n.Substring(0, dot) : n;
        }

        // Scale 1 in the world under a scaled parent: each local axis takes the inverse of the parent axis it lies on.
        // Only right-angle turns keep that free of shear; anything else under a non-uniform parent is a build problem.
        static void Unscale(Transform t, List<string> problems)
        {
            Vector3 s = t.parent != null ? t.parent.lossyScale : Vector3.one;
            Vector3 scale = Vector3.one;
            for (int i = 0; i < 3; i++)
            {
                Vector3 axis = t.localRotation * (i == 0 ? Vector3.right : i == 1 ? Vector3.up : Vector3.forward);
                int a = Mathf.Abs(axis.x) >= Mathf.Abs(axis.y) && Mathf.Abs(axis.x) >= Mathf.Abs(axis.z) ? 0 : Mathf.Abs(axis.y) >= Mathf.Abs(axis.z) ? 1 : 2;
                if (Mathf.Abs(axis[a]) < 0.9999f && Mathf.Abs(s.x - s.y) + Mathf.Abs(s.y - s.z) > 1e-4f)
                    problems.Add($"Gear pass: {t.name} turns off the axes of its scaled parent {t.parent.name}");
                scale[i] = 1f / s[a];
            }

            t.localScale = scale;
            Matrix4x4 m = t.localToWorldMatrix;
            for (int i = 0; i < 3; i++)
                if (Mathf.Abs(((Vector3)m.GetColumn(i)).magnitude - 1f) > 1e-4f) problems.Add($"Gear pass: {t.name} is not at scale 1 in the world");
        }

        // The batch's metrics.json (copied from the art side's round3_fixes review folder, which is not in git; the exports
        // in Art/Export/Batch08_ToolsGear are that round's, byte for byte).
        public static class Metrics
        {
            static Dictionary<string, object> models;

            static Dictionary<string, object> Models
            {
                get
                {
                    if (models != null) return models;
                    var root = (Dictionary<string, object>)DoorRefit.Json.Parse(File.ReadAllText(MetricsPath));
                    models = (Dictionary<string, object>)root["models"];
                    return models;
                }
            }

            public static IEnumerable<string> Names => Models.Keys;

            static Dictionary<string, object> Model(string name) =>
                Models.TryGetValue(name, out object m) ? (Dictionary<string, object>)m : new Dictionary<string, object>();

            public static bool HiddenAtRest(string name, string part)
            {
                if (!Model(name).TryGetValue("parts", out object parts)) return false;
                foreach (object o in (List<object>)parts)
                {
                    var p = (Dictionary<string, object>)o;
                    if ((string)p["name"] == part && p.TryGetValue("hidden_at_rest", out object h) && h is bool hidden) return hidden;
                }

                return false;
            }

            public static List<string> Lods(string name)
            {
                var files = new List<string>();
                if (Model(name).TryGetValue("lods", out object lods) && lods is List<object> list)
                    foreach (object o in list) files.Add(Path.GetFileNameWithoutExtension((string)((Dictionary<string, object>)o)["fbx"]));
                return files;
            }

            // The longest side, metres.
            public static float Size(string name)
            {
                if (!Model(name).TryGetValue("size_unity", out object s)) return 0f;
                float max = 0f;
                foreach (object v in (List<object>)s) max = Mathf.Max(max, (float)(double)v);
                return max;
            }
        }
    }
}
