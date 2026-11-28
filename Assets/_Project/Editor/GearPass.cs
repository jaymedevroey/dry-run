using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using DryRun.Art;
using DryRun.Gear;
using DryRun.Heist;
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
        // Batch 05, the safe and the loot: nested like batch 08 (ArtImport), placed by the same rows.
        public const string SafeLootMetricsPath = "Art/Export/Batch05_SafeLoot/metrics.json";
        public const string SafeLootFolder = LevelKit.Root + "/Art/SafeLoot";
        // Batch 06, architecture: nested the same way, placed by ArchPass with this class's Instantiate.
        public const string ArchitectureMetricsPath = "Art/Export/Batch06_Architecture/metrics.json";
        public const string ArchitectureFolder = LevelKit.Root + "/Art/Architecture";
        static readonly string[] Folders = { Folder, SafeLootFolder, ArchitectureFolder };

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
            public int index;          // the piece is the index-th child of that name (the level's loot shares names)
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

            // Batch 05 (docs/art-review/Batch05_SafeLoot.md round 2, eight approved; the safe in its round 3 export), at the
            // placements of its metrics.json. The safe's front (model -z) faces west into the strong room; its door, handle,
            // bolts and drilled state are wired to SafeDoor and DamageMarks (WireSafe).
            new Row { model = "SM_Safe_A", piece = "Ground/Props/Safe", parent = "Ground/Props/Safe", replaces = new[] { "" },
                at = V(9.315f, 0f, 13.175f), euler = V(0f, 90f, 0f) },
            // The trays on the safe's middle shelf (felt top 0.843), under their Loot boxes, so they go when taken.
            new Row { model = "SM_Loot_Tray_Earrings_A", piece = "Loot/jewellery tray", parent = "Loot/jewellery tray", replaces = new[] { "" },
                at = V(9.285f, 0.843f, 13.005f), index = 0 },
            new Row { model = "SM_Loot_Tray_Chains_A", piece = "Loot/jewellery tray", parent = "Loot/jewellery tray", replaces = new[] { "" },
                at = V(9.285f, 0.843f, 13.175f), index = 1 },
            new Row { model = "SM_Loot_Tray_Rings_A", piece = "Loot/jewellery tray", parent = "Loot/jewellery tray", replaces = new[] { "" },
                at = V(9.285f, 0.843f, 13.345f), index = 2 },
            // The stockroom shelf's two watch boxes and the strong room shelf's gold bar case (board top 0.9), lids to the room.
            new Row { model = "SM_Loot_WatchBox_A", piece = "Loot/watch box", parent = "Loot/watch box", replaces = new[] { "" },
                at = V(7.1f, 0.9f, 10.2f), euler = V(0f, 270f, 0f), index = 0 },
            new Row { model = "SM_Loot_WatchBox_A", piece = "Loot/watch box", parent = "Loot/watch box", replaces = new[] { "" },
                at = V(7.1f, 0.9f, 10.8f), euler = V(0f, 270f, 0f), index = 1 },
            new Row { model = "SM_Loot_GoldCase_A", piece = "Loot/gold bar case", parent = "Loot/gold bar case", replaces = new[] { "" },
                at = V(7.1f, 0.9f, 12.525f), euler = V(0f, 270f, 0f) },
            // The office's cash box on the desk (top 0.75).
            new Row { model = "SM_Loot_CashBox_A", piece = "Loot/cash box", parent = "Loot/cash box", replaces = new[] { "" },
                at = V(0.8f, 0.75f, 10.8f), euler = V(0f, 270f, 0f) },
            // The window piece on its velvet cuff in the east shop window's bed (top 0.9); the cuff stays when it is taken.
            new Row { model = "SM_Loot_Watch_Display_A", piece = "Loot/display watch", parent = "Loot/display watch", replaces = new[] { "" },
                at = V(7.8f, 0.9f, 0.5f) },
            new Row { model = "SM_Prop_WatchStand_A", piece = null, parent = "Ground/Props/Window East", replaces = new string[0],
                at = V(7.8f, 0.9f, 0.5f) },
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

        // The index-th child named like the path's last segment under the path's parent (level.Find takes the first).
        static Transform FindNth(Transform level, string path, int index)
        {
            if (index == 0) return level.Find(path);
            int cut = path.LastIndexOf('/');
            Transform group = cut < 0 ? level : level.Find(path.Substring(0, cut));
            string name = path.Substring(cut + 1);
            if (group == null) return null;
            int seen = 0;
            foreach (Transform child in group)
                if (child.name == name && seen++ == index) return child;
            return null;
        }

        static void Place(Transform level, Row row, List<string> problems, List<string> report)
        {
            Transform piece = row.piece != null ? FindNth(level, row.piece, row.index) : null;
            Transform parent = row.parent == row.piece ? piece : level.Find(row.parent);
            if ((row.piece != null && piece == null) || parent == null) { problems.Add($"Gear pass: {row.model}: no {(piece == null ? row.piece : row.parent)}"); return; }
            var replaced = new List<GameObject>();
            foreach (string path in row.replaces)
            {
                Transform t = path == "" ? piece : piece.Find(path);
                if (t == null || t.GetComponent<MeshRenderer>() == null) { problems.Add($"Gear pass: {row.model}: no stand-in renderer {row.piece}/{path}"); continue; }
                replaced.Add(t.gameObject);
            }

            // A render-only row (no builder piece: the watch cuff) is a static prop of its group.
            if (replaced.Count == 0 && row.replaces.Length > 0) return;
            GameObject like = replaced.Count > 0 ? replaced[0] : parent.gameObject;
            ShadowCastingMode shadows = replaced.Count > 0 ? like.GetComponent<MeshRenderer>().shadowCastingMode : ShadowCastingMode.On;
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

            if (row.model == DryRun.Gear.GearMounts.SafeModel) WireSafe(piece, model, problems, report);
            LODGroup lods = model.GetComponent<LODGroup>();
            report.Add(string.Format(CultureInfo.InvariantCulture, "{0} at {1} rot {2} under {3}: replaces {4} renderers; {5} renderers, {6} LODs; shadows {7}, layer {8}, static {9}{10}",
                row.model, model.transform.position.ToString("F4"), model.transform.rotation.eulerAngles.ToString("F1"), row.parent, replaced.Count,
                model.GetComponentsInChildren<MeshRenderer>(true).Length, lods != null ? lods.lodCount : 0, shadows, like.layer, like.isStatic, row.lit ? "; lit" : ""));
        }

        // Batch 05's safe: its states (metrics.json integration). Open: SafeDoor turns Safe_Door on its hinge to the open
        // angle, the handle a quarter turn down, the bolts 30 mm in. Drilled: ArtPass's decal quad gives way to the model's
        // own drilled parts (Door_Face_Drilled for Door_Face, Drill_Damage, Drill_Chips_Floor), switched by DamageMarks;
        // the drill point is the Drill_Scar empty (GearMounts.DrillPoint). The moving parts are not static, and the hidden
        // parts join LOD0 so they are culled with it.
        static void WireSafe(Transform piece, GameObject model, List<string> problems, List<string> report)
        {
            SafeDoor door = piece.GetComponent<SafeDoor>();
            DamageMarks damage = piece.GetComponent<DamageMarks>();
            Transform root = model.transform;
            Transform Part(string name)
            {
                Transform t = GearPart.Find(root, name);
                if (t == null) problems.Add($"Gear pass: {model.name} has no {name}");
                return t;
            }

            Transform leaf = Part("Safe_Door"), handle = Part("Safe_Handle"), grip = Part("Handle_Point");
            Transform face = Part("Safe_Door_Face");
            Transform[] drilled = { Part("Safe_Door_Face_Drilled"), Part("Safe_Drill_Damage"), Part("Safe_Drill_Chips_Floor") };
            foreach (string empty in new[] { GearMounts.SafeDrillScar, GearMounts.SafeMountPoint, "Dial_Point" }) Part(empty);
            if (door == null || damage == null || leaf == null || handle == null || grip == null || face == null)
            {
                problems.Add("Gear pass: the safe is missing SafeDoor, DamageMarks or a part");
                return;
            }

            foreach (Transform t in leaf.GetComponentsInChildren<Transform>(true)) t.gameObject.isStatic = false;
            door.doorPart = leaf;
            door.doorOpen = Quaternion.Inverse(leaf.parent.rotation) * Quaternion.AngleAxis(door.openAngle, Vector3.up) * leaf.rotation;

            // The handle turns a quarter about the model's z (axis_unity 0, 0, 1), the way that brings the lever down.
            Vector3 axis = root.TransformDirection(Vector3.forward);
            Quaternion best = handle.rotation;
            float lowest = float.MaxValue;
            foreach (float sign in new[] { 1f, -1f })
            {
                Quaternion q = Quaternion.AngleAxis(sign * 90f, axis) * handle.rotation;
                float y = (handle.position + q * Quaternion.Inverse(handle.rotation) * (grip.position - handle.position)).y;
                if (y < lowest) { lowest = y; best = q; }
            }

            door.handlePart = handle;
            door.handleOpen = Quaternion.Inverse(handle.parent.rotation) * best;

            var bolts = new List<Transform>();
            var drawn = new List<Vector3>();
            foreach ((string name, Vector3 along) in new[] { ("Safe_Bolts_Side", Vector3.right), ("Safe_Bolts_Top", Vector3.up), ("Safe_Bolts_Bottom", Vector3.down) })
            {
                Transform b = Part(name);
                if (b == null) continue;
                bolts.Add(b);
                drawn.Add(b.localPosition + b.parent.InverseTransformVector(root.TransformDirection(along) * -0.03f));
            }

            door.bolts = bolts.ToArray();
            door.boltsOpen = drawn.ToArray();
            door.lods = model.GetComponent<LODGroup>();
            door.damage = damage;

            if (damage.marks != null)
                foreach (GameObject decal in damage.marks)
                    if (decal != null) Object.DestroyImmediate(decal);
            var marks = new List<GameObject>();
            var extra = new List<Renderer>();
            foreach (Transform t in drilled)
            {
                if (t == null) continue;
                foreach (MeshRenderer r in t.GetComponentsInChildren<MeshRenderer>(true)) { r.enabled = true; extra.Add(r); }
                t.gameObject.isStatic = false;
                t.gameObject.SetActive(false);
                marks.Add(t.gameObject);
            }

            damage.marks = marks.ToArray();
            damage.intact = new[] { face.gameObject };
            if (door.lods != null && extra.Count > 0)
            {
                LOD[] levels = door.lods.GetLODs();
                var first = new List<Renderer>(levels[0].renderers);
                first.AddRange(extra);
                levels[0].renderers = first.ToArray();
                door.lods.SetLODs(levels);
            }

            Transform scar = GearPart.Find(root, GearMounts.SafeDrillScar);
            report.Add(string.Format(CultureInfo.InvariantCulture, "  safe states: door on its hinge to {0} deg, handle open {1}, {2} bolt sets, {3} drilled parts, drill point {4}",
                door.openAngle, best.eulerAngles.ToString("F0"), bolts.Count, marks.Count, scar != null ? scar.position.ToString("F4") : "none"));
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
            bool building = AssetPathOf(name).StartsWith(ArchitectureFolder + "/", System.StringComparison.Ordinal);

            var lod0 = new List<Renderer>();
            foreach (MeshRenderer r in model.GetComponentsInChildren<MeshRenderer>(true))
            {
                Map(r, name, normalMap, lit, building, problems);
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
                    Map(r, name, normalMap, lit, building, problems);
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
            foreach (string guid in AssetDatabase.FindAssets(name + " t:Model", Folders))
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
        // A building part (batch 06) takes the level's own class materials (MaterialLibrary.Slot), not the kit's worn variants.
        static void Map(MeshRenderer r, string model, string normalMap, bool lit, bool building, List<string> problems)
        {
            Material[] slots = r.sharedMaterials;
            var materials = new Material[slots.Length];
            for (int i = 0; i < slots.Length; i++)
            {
                string slot = SlotName(slots[i]);
                materials[i] = building ? MaterialLibrary.Slot(slot, problems)
                    : MaterialLibrary.BagSlot(model, slot, normalMap) ?? MaterialLibrary.GearSlot(slot, lit, problems);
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
                    models = new Dictionary<string, object>();
                    foreach (string path in new[] { MetricsPath, SafeLootMetricsPath, ArchitectureMetricsPath })
                    {
                        var root = (Dictionary<string, object>)DoorRefit.Json.Parse(File.ReadAllText(path));
                        foreach (var pair in (Dictionary<string, object>)root["models"]) models[pair.Key] = pair.Value;
                    }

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
