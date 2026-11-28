using System;
using System.Collections.Generic;
using System.Globalization;
using DryRun.Art;
using DryRun.Gear;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;
using UnityEngine.Rendering;
using static DryRun.EditorTools.LevelKit;
using Object = UnityEngine.Object;

namespace DryRun.EditorTools
{
    // Batch 06, architecture (docs/art-review/Batch06_Architecture.md, approved in round 2; its metrics.json placements and
    // integration notes), in the level. The models keep their hierarchy (ArtImport) and are made by GearPass.Instantiate.
    // Each one is the visual of the builder pieces it replaces: those lose their MeshRenderer and MeshFilter and keep
    // their colliders, doors, links and locks. The moving parts ride on the builder's Door pivots (the front door's leaf,
    // the hatch lid, the grate, the basement window's vent); the state parts are switched by the runtime components of
    // Scripts/Art (PaneStates, WindowStates, HatchStates, LockParts, PhaseSign). A model with moving or state parts keeps
    // LOD0 only: the LOD files are single static meshes in the rest pose and would show a smashed pane whole or an open
    // lid shut from across the street. Called by ModelPass.Apply; the front door's two models come through the door rows
    // of ModelPass (Art/Export/level_door_refit.json) and are placed by PlaceDoorModel.
    public static class ArchPass
    {
        public const string Folder = GearPass.ArchitectureFolder;

        public static bool IsArchitecture(string model)
        {
            string path = GearPass.AssetPathOf(model);
            return path != null && path.StartsWith(Folder + "/", StringComparison.Ordinal);
        }

        public static void Apply(Transform level, List<string> problems, List<string> report)
        {
            report.Add("");
            report.Add("Architecture pass (batch 06): placements");
            ShopWindow(level, "West", V(2.3f, 0.6f, 0f), problems, report);
            ShopWindow(level, "East", V(7.7f, 0.6f, 0f), problems, report);
            Put(level, "SM_Shopfront_Fascia_A", "Outside", V(5f, 2.55f, -0.1f), true, problems, report);
            Put(level, "SM_Stair_Basement_A", "Basement", V(6f, -2.6f, 11.1607f), true, problems, report, ("Basement", "Step"));
            Hatch(level, problems, report);
            Put(level, "SM_Ladder_Hatch_A", "Traversals/Roof Hatch", V(0.13f, 0f, 13.05f), true, problems, report, ("Traversals/Roof Hatch", "Hatch Ladder"));
            Put(level, "SM_Ladder_Roof_A", "Traversals/Roof Ladder", V(1.8f, 0f, 14.1f), true, problems, report,
                ("Traversals/Roof Ladder", "Ladder"), ("Traversals/Roof Ladder", "Ladder Top"));
            Grate(level, problems, report);
            BasementWindow(level, problems, report);
            Trims(level, problems, report);
        }

        // ---- Placement ----

        // A model at a world position (yaw 0) under parent, replacing the renderers named under each piece (every child of
        // that name), static unless it moves.
        static GameObject Put(Transform level, string model, string parentPath, Vector3 at, bool lods, List<string> problems, List<string> report,
            params (string piece, string name)[] replaces)
        {
            Transform parent = level.Find(parentPath);
            if (parent == null) { problems.Add($"Architecture pass: {model}: no {parentPath}"); return null; }
            GameObject go = GearPass.Instantiate(model, parent, at, Quaternion.identity, false, problems);
            if (go == null) return null;
            if (!lods) Lod0Only(go);
            int removed = 0;
            foreach ((string piece, string name) in replaces)
            {
                Transform group = level.Find(piece);
                if (group == null) { problems.Add($"Architecture pass: {model}: no {piece}"); continue; }
                var found = new List<Transform>();
                if (group.name == name && group.GetComponent<MeshRenderer>() != null) found.Add(group);
                foreach (Transform child in group)
                    if (child.name == name && child.GetComponent<MeshRenderer>() != null) found.Add(child);
                if (found.Count == 0) problems.Add($"Architecture pass: {model}: no renderer {name} under {piece}");
                foreach (Transform t in found) { Hide(t); removed++; }
            }

            foreach (Transform t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.isStatic = true;
            foreach (MeshRenderer r in go.GetComponentsInChildren<MeshRenderer>(true))
                r.shadowCastingMode = Glassy(r) ? ShadowCastingMode.Off : ShadowCastingMode.On;
            report.Add(string.Format(CultureInfo.InvariantCulture, "{0} at {1} under {2}: replaces {3} renderers; {4} renderers{5}",
                model, at.ToString("F4"), parentPath, removed, go.GetComponentsInChildren<MeshRenderer>(true).Length, lods ? "" : ", LOD0 only"));
            return go;
        }

        static void Hide(Transform box)
        {
            Object.DestroyImmediate(box.GetComponent<MeshRenderer>());
            Object.DestroyImmediate(box.GetComponent<MeshFilter>());
        }

        // A renderer whose every slot is glass: it casts no shadow (a transparent material that casts throws a solid one).
        static bool Glassy(Renderer r)
        {
            foreach (Material m in r.sharedMaterials)
                if (m == null || m.renderQueue < (int)RenderQueue.Transparent) return false;
            return true;
        }

        static void Lod0Only(GameObject go)
        {
            LODGroup group = go.GetComponent<LODGroup>();
            var keep = new List<Renderer>();
            foreach (Transform child in go.GetComponentsInChildren<Transform>(true))
                if (child != go.transform && child.name.Contains("_LOD") && child.parent == go.transform) Object.DestroyImmediate(child.gameObject);
            foreach (MeshRenderer r in go.GetComponentsInChildren<MeshRenderer>(true)) keep.Add(r);
            if (group != null)
            {
                group.SetLODs(new[] { new LOD(GearPass.LodHeights[GearPass.LodHeights.Length - 1], keep.ToArray()) });
                group.RecalculateBounds();
            }
        }

        static Transform Part(GameObject model, string name, List<string> problems)
        {
            Transform t = GearPart.Find(model.transform, name);
            if (t == null) problems.Add($"Architecture pass: {model.name} has no {name}");
            return t;
        }

        // A part that moves: on the Door pivot it rides on (world pose kept), never static.
        static void Ride(Transform part, Transform pivot)
        {
            if (part == null || pivot == null) return;
            part.SetParent(pivot, true);
            Moving(part);
        }

        static void Moving(Transform part)
        {
            if (part == null) return;
            foreach (Transform t in part.GetComponentsInChildren<Transform>(true)) t.gameObject.isStatic = false;
        }

        // ---- Shop windows ----

        // The 40 mm glass box stays as the GlassPane collider on the glass layer; the frame is render only. The main pane's
        // three states follow the GlassPane; the DamageMarks decal gives way to the model's Broken pane.
        static void ShopWindow(Transform level, string side, Vector3 at, List<string> problems, List<string> report)
        {
            string path = "Security/Alarm/Shop Window " + side;
            GameObject model = Put(level, "SM_Shopfront_Window_" + side, "Security/Alarm", at, false, problems, report, (path, "Shop Window " + side));
            Transform glass = level.Find(path);
            if (model == null || glass == null) return;
            string p = side == "West" ? "WinW" : "WinE";
            var states = model.AddComponent<PaneStates>();
            states.pane = glass.GetComponent<GlassPane>();
            states.intact = Part(model, p + "_Pane_Main_Intact", problems)?.gameObject;
            states.cracked = Part(model, p + "_Pane_Main_Cracked", problems)?.gameObject;
            states.broken = Part(model, p + "_Pane_Main_Broken", problems)?.gameObject;
            foreach (GameObject g in new[] { states.intact, states.cracked, states.broken }) if (g != null) Moving(g.transform);
            if (states.cracked != null) states.cracked.SetActive(false);
            if (states.broken != null) states.broken.SetActive(false);
            if (states.pane == null) problems.Add($"Architecture pass: {path} has no GlassPane");
            ModelDamage(glass.GetComponent<DamageMarks>(), states.broken);
        }

        // The decal quads of a DamageMarks give way to the model's own damage part.
        static void ModelDamage(DamageMarks damage, GameObject part)
        {
            if (damage == null) return;
            if (damage.marks != null)
                foreach (GameObject decal in damage.marks)
                    if (decal != null) Object.DestroyImmediate(decal);
            damage.marks = part != null ? new[] { part } : new GameObject[0];
        }

        // ---- Front door (ModelPass door rows) ----

        // The front door's frame (fixed to the door root) and its glazed leaf (on the pivot). The leaf box collider moves to
        // the glass layer and the stiles and rails become solid boxes of their own (Door.leafParts), so a watcher's eye and
        // a scouting player's view pass the panes (Sight.ThroughGlassMask) and stop at the frame. The upper pane is a
        // laminated GlassPane (the crowbar smashes it, loud, Z5's west detector hears it; the cutter is refused); the lower
        // pane is the leaf box. Aimed at with anything else, the pane hands the player to the door.
        public static void PlaceDoorModel(Transform level, ModelPass.Row row, List<string> problems, List<string> report)
        {
            Transform parent = level.Find(row.parent);
            if (parent == null) { problems.Add($"Architecture pass: {row.model}: no {row.parent}"); return; }
            bool leaf = row.model.StartsWith("SM_Door_Leaf_", StringComparison.Ordinal);
            GameObject model = GearPass.Instantiate(row.model, parent, row.at, Quaternion.Euler(0f, row.yaw, 0f), false, problems);
            if (model == null) return;
            if (leaf) Lod0Only(model);
            foreach (Transform t in model.GetComponentsInChildren<Transform>(true)) t.gameObject.isStatic = !leaf;
            foreach (MeshRenderer r in model.GetComponentsInChildren<MeshRenderer>(true))
                r.shadowCastingMode = Glassy(r) ? ShadowCastingMode.Off : ShadowCastingMode.On;
            foreach (string path in row.shadowOnly)
            {
                Transform t = level.Find(path);
                MeshRenderer r = t != null ? t.GetComponent<MeshRenderer>() : null;
                if (r == null) { problems.Add($"Architecture pass: {row.model}: no renderer {path} to keep as a shadow caster"); continue; }
                r.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
            }

            string note = "";
            if (leaf) note = GlazedLeaf(level, row, model, problems);
            report.Add(string.Format(CultureInfo.InvariantCulture, "{0} at {1} yaw {2} under {3}{4}", row.model, row.at.ToString("F3"), row.yaw, row.parent, note));
        }

        // Leaf-local boxes of metrics.json (SM_Door_Leaf_Front_B integration): x from the hinge axis, y up.
        static readonly (string name, float x0, float x1, float y0, float y1)[] FrameMembers =
        {
            ("Stile Hinge", 0f, 0.0889f, 0.01f, 2.07f),
            ("Stile Lock", 0.9711f, 1.06f, 0.01f, 2.07f),
            ("Rail Top", 0.0889f, 0.9711f, 1.9811f, 2.07f),
            ("Rail Lock", 0.0889f, 0.9711f, 0.7556f, 0.8444f),
            ("Rail Bottom", 0.0889f, 0.9711f, 0.01f, 0.1751f),
        };

        static string GlazedLeaf(Transform level, ModelPass.Row row, GameObject model, List<string> problems)
        {
            Transform piece = level.Find(row.piece);
            Door door = piece != null ? piece.GetComponent<Door>() : null;
            if (door == null) { problems.Add($"Architecture pass: {row.model}: no door at {row.piece}"); return ""; }
            Hide(door.leaf.transform);
            door.leaf.gameObject.layer = Sight.GlassLayer;

            var parts = new List<Collider>();
            foreach (var m in FrameMembers)
                parts.Add(LeafBox(m.name, door.pivot, m.x0, m.x1, m.y0, m.y1, 0.025f, 0).GetComponent<Collider>());
            door.leafParts = parts.ToArray();

            // The upper pane, 5 mm proud of the leaf box on each face, so a ray at the glass meets the pane first.
            GameObject upper = LeafBox("Upper Pane", door.pivot, 0.0889f, 0.9711f, 0.8444f, 1.9811f, 0.03f, Sight.GlassLayer);
            var pane = upper.AddComponent<GlassPane>();
            pane.pane = upper.GetComponent<Collider>();
            pane.door = door;
            // Open, the pane turns to a trigger with the rest of the leaf (it stays in reach of a hand and an eye).
            parts.Add(pane.pane);
            door.leafParts = parts.ToArray();
            var states = model.AddComponent<PaneStates>();
            states.pane = pane;
            states.intact = Part(model, "DoorB_Glass_Upper_Intact", problems)?.gameObject;
            states.cracked = Part(model, "DoorB_Glass_Upper_Cracked", problems)?.gameObject;
            states.broken = Part(model, "DoorB_Glass_Upper_Broken", problems)?.gameObject;
            if (states.cracked != null) states.cracked.SetActive(false);
            if (states.broken != null) states.broken.SetActive(false);

            // Z5: the west window's acoustic detector, 3.5 m from the door's pane, hears it break.
            Transform west = level.Find("Security/Alarm/Glass Break West");
            Sensor sensor = west != null ? west.GetComponent<Sensor>() : null;
            if (sensor != null) sensor.alsoHears = new[] { pane };
            else problems.Add("Architecture pass: no Glass Break West sensor to hear the front door's pane");

            // The sign follows the shop's hours. The export rests at rotation 0, OPEN to the street (seen in the first b06
            // snapshots: with a half turn added, the street read OPEN mirrored through the plate by day).
            var sign = model.AddComponent<PhaseSign>();
            sign.sign = Part(model, "DoorB_Sign_OpenClosed", problems);
            if (sign.sign != null)
            {
                sign.open = sign.sign.localRotation;
                // The cord is vertical in the world; the part's own axes are Blender's (z up), so its turn axis is the
                // world's up in the part's frame (Vector3.up there turned the sign upside down).
                sign.axis = sign.sign.InverseTransformDirection(Vector3.up).normalized;
            }

            // Locked: the hook bolt thrown 19 mm through the latch gap, the thumb turn's wing horizontal (the rest pose);
            // unlocked: the bolt drawn, the turn a quarter round.
            Transform bolt = Part(model, "DoorB_Bolt", problems), turn = Part(model, "DoorB_Thumb_Turn", problems);
            if (bolt != null && turn != null)
            {
                var lockParts = model.AddComponent<LockParts>();
                lockParts.target = door.Lock;
                lockParts.parts = new[] { bolt, turn };
                lockParts.lockedPosition = new[] { bolt.localPosition, turn.localPosition };
                lockParts.openPosition = new[] { bolt.localPosition - bolt.parent.InverseTransformVector(door.pivot.right * 0.019f), turn.localPosition };
                lockParts.lockedRotation = new[] { bolt.localRotation, turn.localRotation };
                Vector3 through = turn.parent.InverseTransformDirection(door.pivot.forward);
                lockParts.openRotation = new[] { bolt.localRotation, Quaternion.AngleAxis(90f, through) * turn.localRotation };
            }

            return "; glazed: 5 frame members solid, leaf box on the glass layer, upper pane a laminated GlassPane, sign by phase";
        }

        static GameObject LeafBox(string name, Transform pivot, float x0, float x1, float y0, float y1, float halfDepth, int layer)
        {
            var go = new GameObject(name);
            go.transform.SetParent(pivot, false);
            go.transform.localPosition = V((x0 + x1) * 0.5f, (y0 + y1) * 0.5f, 0f);
            go.AddComponent<BoxCollider>().size = V(x1 - x0, y1 - y0, 2f * halfDepth);
            go.AddComponent<Rigidbody>().isKinematic = true;
            go.layer = layer;
            return go;
        }

        // ---- Roof hatch ----

        // On its upstand: the lid rides the Hatch Lid pivot (hinge raised to the upstand, JewellerBuilder), the upstand box
        // takes the model's render. Unlatched it rests ajar at 8 degrees on its struts (HatchStates); the roof-side and
        // inside levers turn 60 degrees and the two bolts draw 25 mm (LockParts). The hatch's lock is a tier 1 euro
        // cylinder on a two-point latch (Cylinder_Face), not a padlock.
        static void Hatch(Transform level, List<string> problems, List<string> report)
        {
            const string link = "Traversals/Roof Hatch";
            GameObject model = Put(level, "SM_Roof_Hatch_A", link, V(0.25f, 3.2f, 13.05f), false, problems, report,
                (link + "/Hatch Lid/Pivot", "Leaf"), (link, "Hatch Upstand"));
            Transform hatch = level.Find(link);
            Door lid = level.Find(link + "/Hatch Lid")?.GetComponent<Door>();
            if (model == null || lid == null) return;
            Transform cover = Part(model, "Hatch_Lid", problems);
            var found = new Dictionary<string, Transform>();
            foreach (string name in new[] { "Hatch_Strut_Rod_0", "Hatch_Strut_Rod_1", "Hatch_Outside_Lever", "Hatch_Inside_Lever", "Hatch_Latch_Bolt_0", "Hatch_Latch_Bolt_1" })
                found[name] = Part(model, name, problems);
            Ride(cover, lid.pivot);
            Transform Found(string name) => found.TryGetValue(name, out Transform t) ? t : null;
            var states = model.AddComponent<HatchStates>();
            states.door = lid;
            states.latch = hatch.GetComponent<Lock>();
            states.cover = cover;
            states.ajarAngle = 8f;
            states.strutBodies = new[] { Part(model, "Hatch_Strut_Body_0", problems), Part(model, "Hatch_Strut_Body_1", problems) };
            states.strutRods = new[] { Found("Hatch_Strut_Rod_0"), Found("Hatch_Strut_Rod_1") };
            foreach (Transform t in states.strutBodies) Moving(t);

            var parts = new List<Transform>();
            var lockedP = new List<Vector3>();
            var openP = new List<Vector3>();
            var lockedR = new List<Quaternion>();
            var openR = new List<Quaternion>();
            foreach (string lever in new[] { "Hatch_Outside_Lever", "Hatch_Inside_Lever" })
            {
                Transform t = Found(lever);
                if (t == null) continue;
                parts.Add(t);
                lockedP.Add(t.localPosition);
                openP.Add(t.localPosition);
                lockedR.Add(t.localRotation);
                openR.Add(Quaternion.AngleAxis(60f, t.parent.InverseTransformDirection(Vector3.right)) * t.localRotation);
            }

            foreach (string boltName in new[] { "Hatch_Latch_Bolt_0", "Hatch_Latch_Bolt_1" })
            {
                Transform t = Found(boltName);
                if (t == null) continue;
                parts.Add(t);
                lockedP.Add(t.localPosition);
                openP.Add(t.localPosition - t.parent.InverseTransformVector(Vector3.right * 0.025f));
                lockedR.Add(t.localRotation);
                openR.Add(t.localRotation);
            }

            var lockParts = model.AddComponent<LockParts>();
            lockParts.target = states.latch;
            lockParts.parts = parts.ToArray();
            lockParts.lockedPosition = lockedP.ToArray();
            lockParts.openPosition = openP.ToArray();
            lockParts.lockedRotation = lockedR.ToArray();
            lockParts.openRotation = openR.ToArray();
        }

        // ---- Light well ----

        // Walkable grating flush in the slab's hole on the builder's Well Grate flap (hinged on its north edge). L1 ships
        // without the padlock (Padlock = Removed): the hasp is a plain tab at the wall.
        static void Grate(Transform level, List<string> problems, List<string> report)
        {
            const string link = "Traversals/Basement Window";
            GameObject model = Put(level, "SM_LightWell_Grate_A", link, V(8.35f, 0f, 15.05f), false, problems, report, (link + "/Well Grate/Pivot", "Leaf"));
            Door grate = level.Find(link + "/Well Grate")?.GetComponent<Door>();
            if (model == null || grate == null) return;
            Ride(Part(model, "Grate_Grate", problems), grate.pivot);
            Transform padlock = Part(model, "Grate_Padlock", problems);
            if (padlock != null) Object.DestroyImmediate(padlock.gameObject);
        }

        // The annealed float pane in its steel frame, on the Window Pane flap: the vent rides the flap; the glass state
        // follows the link's lock (WindowStates: Cut by the cutter, Broken by the crowbar); unlatched by day it rests ajar
        // at 5 degrees (GDD 13.3, off its seal). The decal marks give way to the model's states.
        static void BasementWindow(Transform level, List<string> problems, List<string> report)
        {
            const string link = "Traversals/Basement Window";
            GameObject model = Put(level, "SM_Window_Basement_A", link, V(8.35f, -1.08f, 14f), false, problems, report, (link + "/Window Pane/Pivot", "Leaf"));
            Transform holder = level.Find(link);
            Door pane = level.Find(link + "/Window Pane")?.GetComponent<Door>();
            if (model == null || pane == null) return;
            Transform vent = Part(model, "WinB_Vent", problems);
            Lock glass = holder.GetComponent<Lock>();
            var states = model.AddComponent<WindowStates>();
            states.glass = glass;
            states.intact = Part(model, "WinB_Glass_Intact", problems)?.gameObject;
            states.cut = Part(model, "WinB_Glass_Cut", problems)?.gameObject;
            states.broken = Part(model, "WinB_Glass_Broken", problems)?.gameObject;
            states.splinters = Part(model, "WinB_Splinters", problems)?.gameObject;
            Ride(vent, pane.pivot);
            foreach (GameObject g in new[] { states.cut, states.broken, states.splinters })
                if (g != null) { Moving(g.transform); g.SetActive(false); }
            var ajar = model.AddComponent<HatchStates>();
            ajar.door = pane;
            ajar.latch = glass;
            ajar.cover = vent;
            ajar.ajarAngle = 5f;
            // ArtPass's cut-hole decals stay as the marks DamageMarks shows and the glass cutter seats on (GearMounts.CutPoint),
            // without their renderers (the model's Cut state is the hole), moved onto the model's hole by the fastener
            // (Cut_Centre), one on each face of the pane.
            DamageMarks damage = holder.GetComponent<DamageMarks>();
            Transform centre = Part(model, "Cut_Centre", problems);
            if (damage != null && damage.marks != null && centre != null)
                foreach (GameObject mark in damage.marks)
                {
                    if (mark == null) continue;
                    MeshRenderer r = mark.GetComponent<MeshRenderer>();
                    if (r != null) r.enabled = false;
                    Vector3 at = mark.transform.position;
                    mark.transform.position = V(centre.position.x, centre.position.y, at.z);
                }
            else problems.Add("Architecture pass: the basement window has no cut marks to seat the cutter on");
        }

        // ---- Trims ----

        // ArtPass's skirting and cornice strips take the batch 06 profiles: the timber torus skirting in the public rooms,
        // the PVC cove behind; the cove-and-bead cornice in the public rooms and the 24 x 19 steel wall angle in the rooms
        // with the 600 grid (SM_Trim_Cornice_Back_A is not laid in L1). Each strip becomes its profile's 2 m length
        // stretched along the strip (a constant profile, so the stretch changes nothing but its length), its back on the
        // wall line. Corner pieces and end stops are not laid: where two runs meet, one butts against the other, as the
        // strips did.
        static void Trims(Transform level, List<string> problems, List<string> report)
        {
            Transform trims = level.Find("Art/Trim");
            if (trims == null) { problems.Add("Architecture pass: no Art/Trim"); return; }
            Physics.SyncTransforms();
            var counts = new Dictionary<string, int>();
            var strips = new List<MeshRenderer>(trims.GetComponentsInChildren<MeshRenderer>(true));
            foreach (MeshRenderer strip in strips)
            {
                string mat = strip.sharedMaterial != null ? strip.sharedMaterial.name : "";
                bool cornice = strip.name == "Cornice";
                // The room in front of the strip (ArtPass lays a strip only where an interior room lies in front of it).
                bool publicRoom = PublicRoomAt(strip.bounds.center);
                string model = cornice ? (publicRoom ? "SM_Trim_Cornice_Front_A" : "SM_Trim_WallAngle_A")
                    : (mat.Contains("Skirting_Front") ? "SM_Trim_Skirting_Front_A" : "SM_Trim_Skirting_Back_A");
                string prefix = model == "SM_Trim_Cornice_Front_A" ? "CoF" : model == "SM_Trim_WallAngle_A" ? "WaA" : model.Contains("Front") ? "SkF" : "SkB";
                if (!LayProfile(strip, model, prefix + "_Length_2000", cornice, problems)) continue;
                counts[model] = counts.TryGetValue(model, out int n) ? n + 1 : 1;
                Hide(strip.transform);
            }

            foreach (var pair in counts) report.Add($"  trim {pair.Key}: {pair.Value} runs");
        }

        static bool PublicRoomAt(Vector3 p)
        {
            foreach (RoomVolume room in Object.FindObjectsByType<RoomVolume>())
                if (room.bounds.Contains(V(p.x, 1f, p.z))) return room.access == ZoneAccess.Public;
            return false;
        }

        static readonly Dictionary<string, GameObject> profileSources = new Dictionary<string, GameObject>();

        // The part's pose in its model's root (Unity axes as metrics.json: x along the run from 0, y up, the room on -z,
        // z 0 the wall line) is kept under a holder at the run's start that is stretched along its x.
        static bool LayProfile(MeshRenderer strip, string model, string part, bool atCeiling, List<string> problems)
        {
            if (!profileSources.TryGetValue(model, out GameObject source) || source == null)
                profileSources[model] = source = GearPass.Load(model);
            Transform length = source != null ? GearPart.Find(source.transform, part) : null;
            MeshFilter filter = length != null ? length.GetComponent<MeshFilter>() : null;
            if (filter == null) { problems.Add($"Architecture pass: no {part} in {model}"); return false; }
            Bounds b = strip.bounds;
            bool alongX = b.size.x >= b.size.z;
            // The wall is on the side of the strip where a solid stands just beyond its face.
            Vector3 c = b.center;
            float half = alongX ? b.extents.z : b.extents.x;
            Vector3 across = alongX ? Vector3.forward : Vector3.right;
            const int mask = ~(1 << DryRun.Player.PlayerFactory.PlayerLayer);
            bool plus = Physics.CheckBox(c + across * (half + 0.006f), Vector3.one * 0.003f, Quaternion.identity, mask, QueryTriggerInteraction.Ignore);
            bool minus = Physics.CheckBox(c - across * (half + 0.006f), Vector3.one * 0.003f, Quaternion.identity, mask, QueryTriggerInteraction.Ignore);
            if (plus == minus) { problems.Add($"Architecture pass: trim strip at {b.center:F3} has {(plus ? "walls on both sides" : "no wall")}"); return false; }
            Vector3 room = plus ? -across : across;
            Vector3 along = alongX ? Vector3.right : Vector3.forward;
            float lo = alongX ? b.min.x : b.min.z, hi = alongX ? b.max.x : b.max.z;
            float wall = alongX ? (plus ? b.max.z : b.min.z) : (plus ? b.max.x : b.min.x);
            float y = atCeiling ? b.max.y : b.min.y;
            Quaternion rot = Quaternion.LookRotation(-room, Vector3.up);
            float startAlong = Vector3.Dot(rot * Vector3.right, along) > 0f ? lo : hi;
            Vector3 start = alongX ? V(startAlong, y, wall) : V(wall, y, startAlong);

            var holder = new GameObject(strip.name + " Profile");
            holder.transform.SetParent(strip.transform.parent, false);
            holder.transform.SetPositionAndRotation(start, rot);
            Vector3 ps = strip.transform.parent.lossyScale;
            holder.transform.localScale = V((hi - lo) / 2f / ps.x, 1f / ps.y, 1f / ps.z);
            holder.isStatic = true;
            var go = new GameObject(part);
            go.transform.SetParent(holder.transform, false);
            go.transform.localPosition = source.transform.InverseTransformPoint(length.position);
            go.transform.localRotation = Quaternion.Inverse(source.transform.rotation) * length.rotation;
            go.AddComponent<MeshFilter>().sharedMesh = filter.sharedMesh;
            var r = go.AddComponent<MeshRenderer>();
            Material[] slots = filter.GetComponent<MeshRenderer>().sharedMaterials;
            var mats = new Material[slots.Length];
            for (int i = 0; i < mats.Length; i++) mats[i] = MaterialLibrary.Slot(GearPass.SlotName(slots[i]), problems);
            r.sharedMaterials = mats;
            r.shadowCastingMode = ShadowCastingMode.Off;
            r.receiveGI = ReceiveGI.LightProbes;
            go.isStatic = true;
            return true;
        }
    }
}
