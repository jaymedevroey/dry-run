using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using DryRun.Heist;
using DryRun.Level;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using static DryRun.EditorTools.LevelKit;

namespace DryRun.EditorTools
{
    // The game's own Blender models in the level (docs/ART_PIPELINE.md, ART_BIBLE 7 and 8). Runs in JewellerBuilder.Build
    // after the lighting pass, before the NavMesh bake. Every row of the table puts one imported model where its
    // placement in the batch's metrics.json says, as the visual of the builder piece it replaces, and removes only the
    // MeshRenderer and MeshFilter of the boxes it replaces. Colliders, triggers, interactables, loot, sight blockers and
    // every gameplay component stay as they are; a model gets no collider, so hardware that projects beyond a box never
    // collides. A new batch adds rows, not code.
    public static class ModelPass
    {
        public const string Folder = LevelKit.Root + "/Art";
        public const string ReportPath = "Builds/art-import.txt";
        public const float BoxTolerance = 0.0015f;   // ART_PIPELINE 2: core parts meet each box face within 1.5 mm
        public const float ClashTolerance = 0.0005f; // a swing clash is a penetration deeper than 0.5 mm
        public const float SwingStep = 10f;          // degrees between the checked angles of a one-way door
        public const float SealTolerance = 0.003f;   // a leaf's own seal brushing its own frame (batch 06 front door: the brush seal on the threshold)

        public sealed class Row
        {
            public string model;          // SM_ name, the FBX under Assets/_Project/Art
            public string piece;          // the builder piece (path under Level) the placement belongs to
            public string parent;         // where the model hangs: the piece's moving part when it moves, else its group
            public string[] replaces;     // renderers removed, relative to the piece ("" the piece itself; a name matches every child of that name)
            public string[] shadowOnly;   // renderers under Level kept as shadow casters only, because the model renders them
            public Vector3 at;            // world position of the model's pivot as built
            public float yaw;
            public float beyond;          // metres the model's real hardware may project beyond what it replaces (metrics beyond_footprint_mm)
            public string door;           // the door of the refit file the row comes from (null: batch 01 table row)
            public bool hasWorld;         // the refit file gives the model's world bounds as built (doors closed)
            public Bounds world;
        }

        static Row R(string model, string piece, string parent, string[] replaces, Vector3 at, float yaw, float beyondMm, params string[] shadowOnly) =>
            new Row { model = model, piece = piece, parent = parent, replaces = replaces, at = at, yaw = yaw, beyond = beyondMm / 1000f, shadowOnly = shadowOnly };

        static readonly string[] Self = { "" };
        static readonly string[] None = new string[0];
        static readonly string[] Leaf = { "Pivot/Leaf" };
        static readonly string[] DisplayBoxes = { "Bed", "Side Panel", "Partition", "Partition Head", "Grille Housing" };
        static readonly string[] TableBoxes = { "Top", "Cloth South", "Cloth West", "Cloth North", "Cloth East" };

        // Batch 01, showroom fit-out (Builds/art-review/Batch01_ShowroomFitout/round2/metrics.json, approved in round 2).
        static readonly Row[] Showroom =
        {
            R("SM_Case_Counter_A", "Ground/Props/Counter West", "Ground/Props", Self, V(0.95f, 0f, 3.5f), 0f, 0f),
            R("SM_Case_Counter_A", "Ground/Props/Counter East", "Ground/Props", Self, V(9.05f, 0f, 3.5f), 180f, 0f),
            R("SM_Case_Island_A", "Ground/Props/Display Island", "Ground/Props", Self, V(5f, 0f, 3.4f), 0f, 0f),
            R("SM_Case_Tower_A", "Ground/Props/Display Tower", "Ground/Props", Self, V(7.3f, 0f, 3.7f), 0f, 0f),
            R("SM_Counter_Sales_A", "Ground/Props/Counter Till", "Ground/Props", Self, V(7.3f, 0f, 5.75f), 0f, 80.75f),
            R("SM_Case_Window_West", "Ground/Props/Window West", "Ground/Props/Window West", DisplayBoxes, V(1.7f, 0f, 0.5f), 0f, 0f),
            R("SM_Case_Window_East", "Ground/Props/Window East", "Ground/Props/Window East", DisplayBoxes, V(8.3f, 0f, 0.5f), 0f, 0f),
            R("SM_Case_Window_Door_A", "Ground/Props/Window West/Showcase West", "Ground/Props/Window West/Showcase West/Pivot", Leaf, V(2.58f, 0.9f, 0.875f), 0f, 27.5f),
            R("SM_Case_Window_Door_A", "Ground/Props/Window East/Showcase East", "Ground/Props/Window East/Showcase East/Pivot", Leaf, V(8.18f, 0.9f, 0.875f), 0f, 27.5f),
            // metrics.json lists the grille down (curtain bottom on the bed top, y 0.9); the builder builds it up, 1.05 higher.
            R("SM_Grille_Roller_A", "Security/Alarm/Grille West", "Security/Alarm/Grille West/Leaf", new[] { "Leaf" }, V(2.025f, 1.95f, 0.145f), 0f, 0f),
            R("SM_Grille_Roller_A", "Security/Alarm/Grille East", "Security/Alarm/Grille East/Leaf", new[] { "Leaf" }, V(7.975f, 1.95f, 0.145f), 0f, 0f),
            // The legs and the hem reach the floor; the builder's cloth boxes stop 20 mm above it (metrics: 5 mm beyond its footprint).
            R("SM_Table_Consultation_A", "Ground/Props/Consultation Table", "Ground/Props/Consultation Table", TableBoxes, V(1.75f, 0f, 8.6f), 0f, 20f),
            // Render only, at the day routines' stops (no builder box).
            R("SM_Prop_Chair_Consultation_A", null, "Ground/Props", None, V(0.7f, 0f, 8.6f), 90f, 0f),
            R("SM_Prop_Chair_Consultation_A", null, "Ground/Props", None, V(2.8f, 0f, 8.6f), 270f, 0f),
        };

        // What each door model replaces, and how far its real hardware may stand beyond that (metrics projection, mm).
        static readonly Dictionary<string, float> Beyond = new Dictionary<string, float>
        {
            ["SM_Door_Leaf_Front_A"] = 77.5f,
            ["SM_Door_Frame_Front_A"] = 138f,
            ["SM_Door_Leaf_Security_A"] = 2f,
            ["SM_Door_Frame_Timber_A"] = 143f,
            ["SM_Door_Frame_Steel_A"] = 138f,
            ["SM_Door_Frame_Security_A"] = 145f,
            ["SM_Device_BreakGlass_A"] = 3.5f,
        };

        // Every row: batch 01's showroom rows, then the eleven doors of the refit file (the front door's leaf and frame from
        // batch 01, the other ten from batch 02), composed of the file's models where the file says, under the door's
        // Pivot or its root. Generated from Art/Export/level_door_refit.json at every build: the file is the one place
        // the placements live.
        public static readonly Row[] Table = Rows();

        // The hinged leaves that carry a model, opened through their swing by the clearance check (both ways if they swing away).
        public static readonly string[] SwingDoors = SwingPaths();

        static string[] SwingPaths()
        {
            var paths = new List<string> { "Ground/Props/Window West/Showcase West", "Ground/Props/Window East/Showcase East" };
            foreach (DoorRefit.Entry e in DoorRefit.Doors) paths.Add(e.Path);
            return paths.ToArray();
        }

        static Row[] Rows()
        {
            var rows = new List<Row>(Showroom);
            foreach (DoorRefit.Entry e in DoorRefit.Doors)
                foreach (DoorRefit.Instance i in e.instances)
                {
                    var row = new Row
                    {
                        model = i.model,
                        parent = i.onPivot ? e.Path + "/Pivot" : e.Path,
                        at = e.World(i.local),
                        yaw = Mathf.Repeat(e.yaw + i.localYaw + 180f, 360f) - 180f,
                        replaces = None,
                        shadowOnly = None,
                        beyond = (Beyond.TryGetValue(i.model, out float mm) ? mm : 0f) / 1000f,
                        door = e.name,
                        hasWorld = i.hasWorld,
                        world = i.world,
                    };

                    if (i.model.StartsWith("SM_Door_Leaf_", StringComparison.Ordinal))
                    {
                        row.piece = e.Path;
                        row.replaces = Leaf;
                    }
                    else if (i.model.StartsWith("SM_Door_Frame_", StringComparison.Ordinal))
                    {
                        // The frame renders the light-seal stops LightingPass built from the same file: those stay as
                        // shadow casters only (the leak rule still sees them), so no two coplanar stops flicker.
                        row.piece = e.Path;
                        var stops = new List<string>();
                        foreach (string stop in e.stops.Keys) stops.Add("Lighting/Door Frames/" + e.name + "/" + stop);
                        row.shadowOnly = stops.ToArray();
                    }
                    else if (i.builderObject != null)
                    {
                        // A device that replaces a SecurityPass box (moved to the model's bounds by the same file).
                        string path = i.builderObject.StartsWith("Level/", StringComparison.Ordinal) ? i.builderObject.Substring(6) : i.builderObject;
                        int cut = path.LastIndexOf('/');
                        if (path.StartsWith("Doors/", StringComparison.Ordinal))
                        {
                            row.piece = path.Substring(0, cut);
                            row.replaces = new[] { path.Substring(cut + 1) };
                        }
                        else
                        {
                            row.piece = path;
                            row.replaces = Self;
                        }
                    }

                    rows.Add(row);
                }

            return rows.ToArray();
        }

        public static void Apply(Transform level, List<string> problems)
        {
            if (MaterialLibrary.Greybox) return;
            var report = new List<string> { "code " + NavMeshHolder.CodeHash(), "Model pass (ART_PIPELINE): placements" };
            foreach (Row row in Table) Place(level, row, problems, report);
            GearPass.Apply(level, problems, report);
            ArchPass.Apply(level, problems, report);
            SecurityArtPass.Apply(level, problems, report);
            problems.AddRange(MaterialLibrary.TakeProblems());

            report.Add("");
            report.Add("Swing check (full swing; HARDWARE = parts beyond the builder leaf box, BODY = the leaf inside it)");
            List<string> clashes = SwingClashes(level, out List<string> checkedLines);
            report.AddRange(checkedLines);
            report.AddRange(clashes);
            foreach (string clash in clashes)
                if (clash.StartsWith("HARDWARE", StringComparison.Ordinal)) problems.Add("Model pass: " + clash);
            Directory.CreateDirectory(Path.GetDirectoryName(ReportPath));
            File.WriteAllLines(ReportPath, report);
        }

        static void Place(Transform level, Row row, List<string> problems, List<string> report)
        {
            // Batch 06's front door (nested, with states) is placed by the architecture pass on the same row.
            if (ArchPass.IsArchitecture(row.model)) { ArchPass.PlaceDoorModel(level, row, problems, report); return; }
            Transform parent = level.Find(row.parent);
            if (parent == null) { problems.Add($"Model pass: {row.model}: no parent {row.parent}"); return; }
            Transform piece = row.piece != null ? level.Find(row.piece) : null;
            if (row.piece != null && piece == null) { problems.Add($"Model pass: {row.model}: no builder piece {row.piece}"); return; }
            GameObject source = Load(row.model);
            MeshFilter sourceFilter = source != null ? source.GetComponent<MeshFilter>() : null;
            if (sourceFilter == null || sourceFilter.sharedMesh == null || source.GetComponentsInChildren<MeshFilter>(true).Length != 1)
            {
                problems.Add($"Model pass: {row.model}: no single-mesh model under {Folder}");
                return;
            }

            Material[] slots = source.GetComponent<MeshRenderer>().sharedMaterials;
            var materials = new Material[slots.Length];
            var names = new List<string>();
            for (int i = 0; i < slots.Length; i++)
            {
                string slot = slots[i] != null ? slots[i].name : "(none)";
                materials[i] = MaterialLibrary.Slot(slot, problems);
                names.Add(slot + "=" + (materials[i] != null ? materials[i].name : "?"));
            }

            var replaced = new List<GameObject>();
            foreach (string path in row.replaces)
            {
                List<Transform> found = Resolve(piece, path);
                if (found.Count == 0) problems.Add($"Model pass: {row.model}: nothing to replace at {row.piece}/{path}");
                foreach (Transform t in found)
                {
                    if (t.GetComponent<MeshRenderer>() == null) { problems.Add($"Model pass: {row.model}: {t.name} has no renderer to replace"); continue; }
                    replaced.Add(t.gameObject);
                }
            }

            var model = new GameObject(row.model);
            model.transform.SetParent(parent, false);
            model.transform.SetPositionAndRotation(row.at, Quaternion.Euler(0f, row.yaw, 0f));
            Vector3 s = parent.lossyScale;
            model.transform.localScale = new Vector3(1f / s.x, 1f / s.y, 1f / s.z);
            if ((model.transform.lossyScale - Vector3.one).magnitude > 1e-4f)
                problems.Add($"Model pass: {row.model} under {row.parent} is not at scale 1 ({model.transform.lossyScale})");
            model.AddComponent<MeshFilter>().sharedMesh = sourceFilter.sharedMesh;
            var renderer = model.AddComponent<MeshRenderer>();
            renderer.sharedMaterials = materials;
            renderer.shadowCastingMode = ShadowCastingMode.On;
            renderer.receiveShadows = true;
            renderer.receiveGI = ReceiveGI.LightProbes;
            GameObject like = replaced.Count > 0 ? replaced[0] : null;
            // Static only where nothing moves it: a model under a door's pivot turns with the leaf and is never batched.
            Door moving = parent.GetComponentInParent<Door>();
            bool onLeaf = moving != null && moving.pivot != null && parent.IsChildOf(moving.pivot);
            model.isStatic = !onLeaf && (like == null || like.isStatic);
            model.layer = like != null ? like.layer : 0;

            foreach (GameObject box in replaced)
            {
                UnityEngine.Object.DestroyImmediate(box.GetComponent<MeshRenderer>());
                UnityEngine.Object.DestroyImmediate(box.GetComponent<MeshFilter>());
            }

            foreach (string path in row.shadowOnly)
            {
                Transform t = level.Find(path);
                MeshRenderer r = t != null ? t.GetComponent<MeshRenderer>() : null;
                if (r == null) { problems.Add($"Model pass: {row.model}: no renderer {path} to keep as a shadow caster"); continue; }
                r.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
            }

            if (row.hasWorld)
            {
                Bounds b = renderer.bounds;
                float off = Mathf.Max((b.min - row.world.min).magnitude, (b.max - row.world.max).magnitude);
                if (off > DoorRefit.Tolerance)
                    problems.Add($"Model pass: {row.model} on {row.door} renders at {b.min:F4}..{b.max:F4}, the refit file has {row.world.min:F4}..{row.world.max:F4}");
            }

            if (row.model.StartsWith("SM_Door_Reader_", StringComparison.Ordinal)) ReaderLed(level, row, model.transform, sourceFilter.sharedMesh, slots, problems, report);
            if (row.model.StartsWith("SM_Door_Leaf_", StringComparison.Ordinal)) LiftMarks(level.Find(row.piece).GetComponent<Door>(), sourceFilter.sharedMesh);

            var cutLines = new List<string>();
            int cut = GiveWay(level, renderer.bounds, cutLines);
            report.Add(string.Format(CultureInfo.InvariantCulture, "{0} at {1} yaw {2} under {3}: replaces {4} renderers; slots {5}{6}",
                row.model, row.at.ToString("F3"), row.yaw, row.parent, replaced.Count, string.Join(", ", names),
                cut > 0 ? $"; {cut} trim strips cut back" : ""));
            report.AddRange(cutLines);
        }

        // The standby LED of a card reader (batch 02 review, remaining point 2), behind the reader's own lens (its
        // Glass_Laminated part): standby-red, emissive only, under the door root. The lens is the model's, so the LED
        // follows the art.
        static void ReaderLed(Transform level, Row row, Transform model, Mesh mesh, Material[] slots, List<string> problems, List<string> report)
        {
            int lens = -1;
            for (int i = 0; i < slots.Length; i++)
                if (slots[i] != null && slots[i].name == "Glass_Laminated") lens = i;
            if (lens < 0) { problems.Add($"Model pass: {row.model} has no lens for its standby LED"); return; }
            Read(mesh, out Vector3[] v, out int[][] indices);
            var b = new Bounds(v[indices[lens][0]], Vector3.zero);
            foreach (int i in indices[lens]) b.Encapsulate(v[i]);
            // The lens's footprint, a 0.6 mm lit dome standing 0.2 mm proud of its face (no shared plane, nothing to hide it).
            Vector3 min = new Vector3(b.min.x, b.min.y, b.max.z + 0.0002f);
            Vector3 max = new Vector3(b.max.x, b.max.y, b.max.z + 0.0008f);
            Vector3 a = model.TransformPoint(min), c = model.TransformPoint(max);
            Transform door = level.Find("Doors/" + row.door);
            GameObject led = LightingPass.ReaderLed("Reader LED", door, Vector3.Min(a, c), Vector3.Max(a, c));
            led.isStatic = true;
            report.Add(string.Format(CultureInfo.InvariantCulture, "  standby LED {0} {1}..{2} (lens {3}..{4} model-local)", row.door,
                Vector3.Min(a, c).ToString("F4"), Vector3.Max(a, c).ToString("F4"), b.min.ToString("F4"), b.max.ToString("F4")));
        }

        // ArtPass's damage marks (splintered latch edge) lie 2 mm off the builder leaf's faces; a model leaf can be thicker
        // (the security leaf's plates, 54 mm): they move out to 2 mm off the model's own faces, so they never z-fight.
        static void LiftMarks(Door door, Mesh leafMesh)
        {
            if (door == null) return;
            float half = Mathf.Max(Mathf.Abs(leafMesh.bounds.min.z), Mathf.Abs(leafMesh.bounds.max.z));
            foreach (Transform t in door.pivot)
            {
                if (t.name != "Damage Mark") continue;
                Vector3 p = t.localPosition;
                if (Mathf.Abs(p.z) < 0.01f) continue;
                p.z = Mathf.Sign(p.z) * (half + 0.002f);
                t.localPosition = p;
            }
        }

        // A trim (ArtPass skirting and cornice) gives way to a model as it gives way to a collider: a strip that runs more
        // than 2 mm into the model's bounds is cut back to them, as a fitter stops a skirting at an architrave.
        static int GiveWay(Transform level, Bounds model, List<string> report)
        {
            Transform trims = level.Find("Art/Trim");
            if (trims == null) return 0;
            const float into = 0.002f;
            var cut = new List<MeshRenderer>();
            foreach (MeshRenderer strip in trims.GetComponentsInChildren<MeshRenderer>(true))
            {
                Bounds b = strip.bounds;
                bool overlaps = true;
                for (int axis = 0; axis < 3; axis++)
                    if (Mathf.Min(b.max[axis], model.max[axis]) - Mathf.Max(b.min[axis], model.min[axis]) <= into) overlaps = false;
                if (overlaps) cut.Add(strip);
            }

            foreach (MeshRenderer strip in cut)
            {
                Bounds b = strip.bounds;
                int axis = b.size.x >= b.size.z ? 0 : 2;
                var kept = new List<string>();
                foreach ((float lo, float hi) in new[] { (b.min[axis], Mathf.Min(b.max[axis], model.min[axis])), (Mathf.Max(b.min[axis], model.max[axis]), b.max[axis]) })
                {
                    if (hi - lo < 0.02f) continue;
                    Vector3 min = b.min, max = b.max;
                    min[axis] = lo;
                    max[axis] = hi;
                    GameObject piece = Box(strip.name, strip.transform.parent, min, max, strip.sharedMaterial, false, true);
                    MeshRenderer r = piece.GetComponent<MeshRenderer>();
                    r.shadowCastingMode = strip.shadowCastingMode;
                    r.receiveGI = ReceiveGI.LightProbes;
                    kept.Add(string.Format(CultureInfo.InvariantCulture, "{0:0.000}..{1:0.000}", lo, hi));
                }

                report.Add(string.Format(CultureInfo.InvariantCulture, "  {0} {1}..{2} cut back on {3}: kept {4}", strip.name,
                    b.min.ToString("F3"), b.max.ToString("F3"), "xyz"[axis], kept.Count > 0 ? string.Join(", ", kept) : "nothing"));
                UnityEngine.Object.DestroyImmediate(strip.gameObject);
            }

            return cut.Count;
        }

        static List<Transform> Resolve(Transform piece, string path)
        {
            var current = new List<Transform> { piece };
            if (string.IsNullOrEmpty(path)) return current;
            foreach (string part in path.Split('/'))
            {
                var next = new List<Transform>();
                foreach (Transform t in current)
                    foreach (Transform child in t)
                        if (child.name == part) next.Add(child);
                current = next;
            }

            return current;
        }

        static readonly Dictionary<string, GameObject> models = new Dictionary<string, GameObject>();

        // The imported model of an SM_ name under Assets/_Project/Art (null when there is none).
        public static GameObject Load(string name)
        {
            if (models.TryGetValue(name, out GameObject cached) && cached != null) return cached;
            foreach (string guid in AssetDatabase.FindAssets(name + " t:Model", new[] { Folder }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                if (Path.GetFileNameWithoutExtension(path) != name) continue;
                GameObject go = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                models[name] = go;
                return go;
            }

            return null;
        }

        public static string AssetPathOf(string name)
        {
            GameObject go = Load(name);
            return go != null ? AssetDatabase.GetAssetPath(go) : null;
        }

        public static Mesh MeshOf(string name)
        {
            GameObject go = Load(name);
            MeshFilter f = go != null ? go.GetComponent<MeshFilter>() : null;
            return f != null ? f.sharedMesh : null;
        }

        // ---- Swing clearance (review condition 2, docs/art-review/Batch01_ShowroomFitout.md round 2) ----

        sealed class Tri
        {
            public Vector3 a, b, c;
            public Bounds bounds;
            public bool hardware;
        }

        // Runs in the build (edit mode), which fails on a hardware clash; ArtImportTests reads the report it writes.
        // Opens every leaf of SwingDoors to its full swing, both ways for a leaf that swings away from the player, and
        // measures where its model cuts into any other visible mesh of the level (walls, frames, the window display
        // returns, trims, devices). Each line: "<HARDWARE|BODY> <door> <angle> <obstacle path> <depth> mm". The leaf is
        // put back closed afterwards.
        public static List<string> SwingClashes(Transform level, out List<string> checkedLines)
        {
            var clashes = new List<string>();
            checkedLines = new List<string>();
            var geometry = new Dictionary<MeshRenderer, List<Tri>>();
            foreach (string path in SwingDoors)
            {
                Transform holder = level.Find(path);
                Door door = holder != null ? holder.GetComponent<Door>() : null;
                var models = new List<MeshFilter>();
                if (door != null)
                    foreach (MeshFilter f in door.pivot.GetComponentsInChildren<MeshFilter>(true))
                        if (f.name.StartsWith("SM_", StringComparison.Ordinal) || InModel(f.transform, door.pivot)) models.Add(f);
                if (door == null || models.Count == 0) { clashes.Add($"HARDWARE {path}: no door with a model to swing"); continue; }

                Bounds leafBox = new Bounds(door.leaf.transform.localPosition, door.leaf.transform.localScale);
                leafBox.Expand(2f * BoxTolerance);
                Quaternion closed = door.pivot.localRotation;
                // A one-way door is checked through its swing, every SwingStep degrees to its open angle; a door that swings
                // away from the player at its full angle both ways (the batch 01 rule).
                var angles = new List<float>();
                if (door.swingAway) angles.AddRange(new[] { door.openAngle, -door.openAngle });
                else
                {
                    for (float a = SwingStep; a < door.openAngle - 0.01f; a += SwingStep) angles.Add(a);
                    angles.Add(door.openAngle);
                }

                foreach (float angle in angles)
                {
                    door.pivot.localRotation = Quaternion.AngleAxis(angle, door.axis);
                    Matrix4x4 toPivot = door.pivot.worldToLocalMatrix;
                    var leaf = new List<Tri>();
                    foreach (MeshFilter model in models)
                        leaf.AddRange(Tris(MeshOf(model.name) ?? model.sharedMesh, model.transform.localToWorldMatrix, v => !leafBox.Contains(toPivot.MultiplyPoint3x4(v))));
                    Bounds swept = Envelope(leaf);
                    swept.Expand(0.01f);
                    var worst = new Dictionary<string, float>();
                    int obstacles = 0;
                    foreach (MeshRenderer r in level.GetComponentsInChildren<MeshRenderer>(false))
                    {
                        if (!r.enabled || r.shadowCastingMode == ShadowCastingMode.ShadowsOnly) continue;
                        if (r.transform.IsChildOf(door.pivot) || !r.bounds.Intersects(swept)) continue;
                        if (!geometry.TryGetValue(r, out List<Tri> other)) geometry[r] = other = Geometry(r);
                        if (other == null) continue;
                        obstacles++;
                        bool own = r.transform.IsChildOf(door.transform);
                        Bounds near = r.bounds;
                        near.Expand(0.01f);
                        // The leaf's vertices inside the obstacle, and the obstacle's vertices inside the leaf.
                        foreach (Tri t in leaf)
                            foreach (Vector3 v in new[] { t.a, t.b, t.c })
                            {
                                if (!near.Contains(v)) continue;
                                float depth = Depth(v, other);
                                if (depth > ClashTolerance) Worst(worst, (own && depth <= SealTolerance ? "SEAL " : t.hardware ? "HARDWARE " : "BODY ") + PathOf(r.transform, level), depth);
                            }

                        foreach (Tri t in other)
                            foreach (Vector3 v in new[] { t.a, t.b, t.c })
                            {
                                if (!swept.Contains(v)) continue;
                                float depth = Depth(v, leaf);
                                bool hardware = !leafBox.Contains(toPivot.MultiplyPoint3x4(v));
                                if (depth > ClashTolerance) Worst(worst, (own && depth <= SealTolerance ? "SEAL " : hardware ? "HARDWARE " : "BODY ") + PathOf(r.transform, level), depth);
                            }
                    }

                    checkedLines.Add(string.Format(CultureInfo.InvariantCulture, "checked {0} at {1:0} deg: {2} leaf triangles ({3} hardware) of {4} models against {5} meshes",
                        path, angle, leaf.Count, leaf.FindAll(t => t.hardware).Count, models.Count, obstacles));
                    foreach (var pair in worst)
                    {
                        string[] parts = pair.Key.Split(new[] { ' ' }, 2);
                        clashes.Add(string.Format(CultureInfo.InvariantCulture, "{0} {1} {2:0} deg: {3} {4:0.0} mm", parts[0], path, angle, parts[1], pair.Value * 1000f));
                    }
                }

                door.pivot.localRotation = closed;
            }

            return clashes;
        }

        // A part of a nested model (batch 06's front door leaf) under the pivot: an ancestor below the pivot is an SM_ root.
        static bool InModel(Transform t, Transform pivot)
        {
            for (Transform p = t.parent; p != null && p != pivot; p = p.parent)
                if (p.name.StartsWith("SM_", StringComparison.Ordinal)) return true;
            return false;
        }

        static string PathOf(Transform t, Transform root) => t == root || t.parent == null ? t.name : PathOf(t.parent, root) + "/" + t.name;

        static Bounds Envelope(List<Tri> tris)
        {
            var b = new Bounds();
            bool first = true;
            foreach (Tri t in tris)
            {
                if (first) { b = t.bounds; first = false; }
                else b.Encapsulate(t.bounds);
            }

            return b;
        }

        // World triangles of a renderer: an imported model from its asset, anything else from its mesh and transform. Edit
        // mode only (the build): in play the static batches have replaced the meshes and imported meshes are not readable.
        static List<Tri> Geometry(MeshRenderer r)
        {
            MeshFilter f = r.GetComponent<MeshFilter>();
            if (f == null || f.sharedMesh == null) return null;
            if (r.name.StartsWith("SM_", StringComparison.Ordinal))
            {
                Mesh asset = MeshOf(r.name);
                if (asset != null) return Tris(asset, r.transform.localToWorldMatrix, null);
            }

            return Tris(f.sharedMesh, r.transform.localToWorldMatrix, null);
        }

        static List<Tri> Tris(Mesh mesh, Matrix4x4 m, Func<Vector3, bool> outside)
        {
            var list = new List<Tri>();
            Read(mesh, out Vector3[] v, out int[][] indices);
            foreach (int[] idx in indices) AddTris(list, v, idx, m, outside);
            return list;
        }

        // Vertices and triangle indices per submesh.
        static void Read(Mesh mesh, out Vector3[] vertices, out int[][] indices)
        {
            using (Mesh.MeshDataArray all = Mesh.AcquireReadOnlyMeshData(mesh))
            {
                Mesh.MeshData data = all[0];
                using (var v = new NativeArray<Vector3>(data.vertexCount, Allocator.Temp))
                {
                    data.GetVertices(v);
                    vertices = v.ToArray();
                }

                indices = new int[data.subMeshCount][];
                for (int s = 0; s < data.subMeshCount; s++)
                    using (var idx = new NativeArray<int>(data.GetSubMesh(s).indexCount, Allocator.Temp))
                    {
                        data.GetIndices(idx, s);
                        indices[s] = idx.ToArray();
                    }
            }
        }

        static void AddTris(List<Tri> list, Vector3[] v, int[] idx, Matrix4x4 m, Func<Vector3, bool> outside)
        {
            for (int i = 0; i + 2 < idx.Length; i += 3)
            {
                var t = new Tri { a = m.MultiplyPoint3x4(v[idx[i]]), b = m.MultiplyPoint3x4(v[idx[i + 1]]), c = m.MultiplyPoint3x4(v[idx[i + 2]]) };
                t.bounds = new Bounds(t.a, Vector3.zero);
                t.bounds.Encapsulate(t.b);
                t.bounds.Encapsulate(t.c);
                t.bounds.Expand(2f * ClashTolerance);
                t.hardware = outside != null && (outside(t.a) || outside(t.b) || outside(t.c));
                list.Add(t);
            }
        }

        static void Worst(Dictionary<string, float> worst, string key, float depth)
        {
            if (!worst.TryGetValue(key, out float d) || depth > d) worst[key] = depth;
        }

        // How deep a point lies inside a solid given by its triangles: 0 outside, else its distance to the nearest
        // triangle. Inside is the parity of an upward ray, which holds for the pipeline's solids even where a face that
        // lies on the floor is left out (ART_PIPELINE 2).
        static float Depth(Vector3 p, List<Tri> solid)
        {
            Vector3 o = p + new Vector3(1.3e-5f, 0f, 0.7e-5f);
            int crossings = 0;
            foreach (Tri t in solid)
            {
                if (o.x < t.bounds.min.x || o.x > t.bounds.max.x || o.z < t.bounds.min.z || o.z > t.bounds.max.z || t.bounds.max.y < o.y) continue;
                if (UpwardHit(o, t)) crossings++;
            }

            if ((crossings & 1) == 0) return 0f;
            float nearest = float.MaxValue;
            foreach (Tri t in solid) nearest = Mathf.Min(nearest, (Closest(p, t) - p).magnitude);
            return nearest;
        }

        static bool UpwardHit(Vector3 o, Tri t)
        {
            float d = (t.b.x - t.a.x) * (t.c.z - t.a.z) - (t.c.x - t.a.x) * (t.b.z - t.a.z);
            if (Mathf.Abs(d) < 1e-12f) return false;
            float u = ((o.x - t.a.x) * (t.c.z - t.a.z) - (t.c.x - t.a.x) * (o.z - t.a.z)) / d;
            float v = ((t.b.x - t.a.x) * (o.z - t.a.z) - (o.x - t.a.x) * (t.b.z - t.a.z)) / d;
            if (u < 0f || v < 0f || u + v > 1f) return false;
            float y = t.a.y + u * (t.b.y - t.a.y) + v * (t.c.y - t.a.y);
            return y > o.y;
        }

        // The closest point of a triangle to p (Ericson, Real-Time Collision Detection 5.1.5).
        static Vector3 Closest(Vector3 p, Tri t)
        {
            Vector3 a = t.a, b = t.b, c = t.c, ab = b - a, ac = c - a, ap = p - a;
            float d1 = Vector3.Dot(ab, ap), d2 = Vector3.Dot(ac, ap);
            if (d1 <= 0f && d2 <= 0f) return a;
            Vector3 bp = p - b;
            float d3 = Vector3.Dot(ab, bp), d4 = Vector3.Dot(ac, bp);
            if (d3 >= 0f && d4 <= d3) return b;
            float vc = d1 * d4 - d3 * d2;
            if (vc <= 0f && d1 >= 0f && d3 <= 0f) return a + ab * (d1 / (d1 - d3));
            Vector3 cp = p - c;
            float d5 = Vector3.Dot(ab, cp), d6 = Vector3.Dot(ac, cp);
            if (d6 >= 0f && d5 <= d6) return c;
            float vb = d5 * d2 - d1 * d6;
            if (vb <= 0f && d2 >= 0f && d6 <= 0f) return a + ac * (d2 / (d2 - d6));
            float va = d3 * d6 - d5 * d4;
            if (va <= 0f && d4 - d3 >= 0f && d5 - d6 >= 0f) return b + (c - b) * ((d4 - d3) / (d4 - d3 + (d5 - d6)));
            float denom = 1f / (va + vb + vc);
            return a + ab * (vb * denom) + ac * (vc * denom);
        }
    }
}
