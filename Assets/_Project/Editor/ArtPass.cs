using System;
using System.Collections.Generic;
using DryRun.Art;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;
using UnityEngine.Rendering;
using static DryRun.EditorTools.LevelKit;

namespace DryRun.EditorTools
{
    // M6.03 and M6.02 in-repo parts (TDD 8e.2 hook, ART_BIBLE 4, 7, 9). Runs in JewellerBuilder.Build after WireRota,
    // before the lighting pass. In-repo placeholder (rule 5). It never touches a collider: every change is a mesh, a
    // material or a new child without a collider, so NavMesh, sight lines, cover and the audits see the same level.
    //   Finishes: wall faces by the zone they face (front of house, back of house, secure, basement, exterior brick),
    //             ceiling tile under the ceiling slabs and roofing on top, a concrete soffit under the ground slab.
    //   Trims:    skirting and cornice along the interior walls of the ground floor, broken at openings and props.
    //   Props:    cloth, galvanised shelving, a painted cabinet where the builder's Prop key is not the right class.
    //   Paper:    the rota, closing checklist and safe code note printed with the facts their IntelSubject reveals;
    //             the "Staff only" plate on the showroom face of the staff door.
    //   Damage:   hidden marks on every forceable lock and pane (DamageMarks shows them).
    public static class ArtPass
    {
        const float CeilingY = 3f;
        const float Probe = 0.06f;

        static readonly HashSet<string> Outdoor = new HashSet<string> { "Street", "Side Passage", "Alley", "Light Well", "Roof" };

        // M6.02: the trims as data (ART_BIBLE 7: skirting 0.1 m, cornice 0.08 m), laid along the builder's wall runs.
        static readonly (string name, bool atCeiling, float height, float depth)[] TrimTable =
        {
            ("Skirting", false, 0.1f, 0.018f),
            ("Cornice", true, 0.08f, 0.025f),
        };

        public static void Apply(Transform level, List<string> problems)
        {
            problems.AddRange(MaterialLibrary.TakeProblems());
            if (MaterialLibrary.Greybox) return;
            Physics.SyncTransforms();
            RoomVolume[] rooms = level.GetComponentsInChildren<RoomVolume>(true);
            Transform art = Group("Art", level);
            Finishes(level, rooms);
            Trims(level, rooms, Group("Trim", art), problems);
            Props(level);
            Notes(level, rooms, problems);
            StaffSign(level, rooms, problems);
            Damage(level, rooms, problems);
            problems.AddRange(MaterialLibrary.TakeProblems());
        }

        static Material Key(string key) => MaterialLibrary.Resolve(key, Color.white);

        static Material Variant(string name) => MaterialLibrary.Variant(name);

        static RoomVolume RoomAt(RoomVolume[] rooms, Vector3 point)
        {
            foreach (RoomVolume room in rooms)
                if (room.bounds.Contains(point)) return room;
            return null;
        }

        // ---- Finishes ----

        static void Finishes(Transform level, RoomVolume[] rooms)
        {
            Material wall = Key("Wall"), ceiling = Key("Ceiling");
            Material roof = Variant("Roof_Membrane"), soffit = Variant("Concrete_Soffit"), back = Variant("Plaster_BackOfHouse");
            Material alley = Variant("Asphalt_Alley"), concrete = Variant("Concrete_Wall");
            foreach (MeshRenderer renderer in level.GetComponentsInChildren<MeshRenderer>(true))
            {
                Material material = renderer.sharedMaterial;
                if (material == null) continue;
                string obj = renderer.gameObject.name;
                Transform t = renderer.transform;
                if (material == wall) PerFace(renderer, f => ZoneWall(RoomAt(rooms, FaceProbe(t, f, Probe))));
                else if (material == ceiling) PerFace(renderer, f => f == 2 ? roof : f == 3 ? ceiling : back);
                else if (obj.StartsWith("Floor ", StringComparison.Ordinal) || obj == "Stair Landing") PerFace(renderer, f => f == 3 ? soffit : material);
                else if (obj == "Alley") SetMaterial(renderer, alley);
                else if (obj.StartsWith("Well ", StringComparison.Ordinal)) SetMaterial(renderer, concrete);
            }
        }

        // The finish a wall face gets from the room it faces; null for a face that faces no room (buried or capped).
        static Material ZoneWall(RoomVolume room)
        {
            if (room == null) return null;
            if (Outdoor.Contains(room.roomName)) return Key("Neighbour");
            if (room.bounds.max.y < 0f) return Variant("Concrete_Wall");
            switch (room.access)
            {
                case ZoneAccess.Public: return Key("Wall");
                case ZoneAccess.Secure: return Variant("Plaster_Secure");
                default: return Variant("Plaster_BackOfHouse");
            }
        }

        static Vector3 FaceProbe(Transform t, int face, float distance)
        {
            Vector3 normal = t.TransformDirection(FaceNormals[face]).normalized;
            return t.TransformPoint(FaceNormals[face] * 0.5f) + normal * distance;
        }

        // One material per face, as submeshes of one renderer (same shader and keywords: SRP batching holds).
        static void PerFace(MeshRenderer renderer, Func<int, Material> pick)
        {
            var chosen = new Material[6];
            var count = new Dictionary<Material, int>();
            Material common = null;
            for (int f = 0; f < 6; f++)
            {
                chosen[f] = pick(f);
                if (chosen[f] == null) continue;
                count.TryGetValue(chosen[f], out int c);
                count[chosen[f]] = ++c;
                if (common == null || c > count[common]) common = chosen[f];
            }

            if (common == null) return;
            var materials = new List<Material>();
            var groups = new int[6];
            var tiles = new float[6];
            for (int f = 0; f < 6; f++)
            {
                Material m = chosen[f] ?? common;
                int g = materials.IndexOf(m);
                if (g < 0) { materials.Add(m); g = materials.Count - 1; }
                groups[f] = g;
                tiles[f] = MaterialLibrary.TileOf(m);
            }

            renderer.GetComponent<MeshFilter>().sharedMesh = BoxMesh(renderer.transform.lossyScale, tiles, materials.Count > 1 ? groups : null);
            renderer.sharedMaterials = materials.ToArray();
        }

        static void SetMaterial(MeshRenderer renderer, Material material)
        {
            renderer.sharedMaterial = material;
            MeshFilter filter = renderer.GetComponent<MeshFilter>();
            if (filter != null && filter.sharedMesh != null && filter.sharedMesh.name.StartsWith("SM_Box", StringComparison.Ordinal))
                filter.sharedMesh = BoxMesh(renderer.transform.lossyScale, MaterialLibrary.TileOf(material));
        }

        // ---- Trims (M6.02) ----

        sealed class Run
        {
            public float lo, hi, bottom, top;
        }

        static void Trims(Transform level, RoomVolume[] rooms, Transform parent, List<string> problems)
        {
            Transform ground = level.Find("Ground");
            if (ground == null) { problems.Add("Art pass: no Ground storey for the trims"); return; }
            Material front = Variant("Skirting_Front"), back = Variant("Skirting_Back"), cornice = Variant("Cornice");

            // The room-facing vertical faces of the ground floor's walls, posts, sills and lintels, grouped by plane.
            var planes = new SortedDictionary<string, (int face, float plane, List<Run> runs)>(StringComparer.Ordinal);
            foreach (Transform child in ground)
            {
                string n = child.name;
                if (n != "Wall" && n != "Post" && !n.StartsWith("Sill ", StringComparison.Ordinal) && !n.StartsWith("Lintel ", StringComparison.Ordinal)) continue;
                Renderer renderer = child.GetComponent<Renderer>();
                if (renderer == null) continue;
                Bounds b = renderer.bounds;
                foreach (int f in new[] { 0, 1, 4, 5 })
                {
                    bool alongX = f >= 4;
                    float plane = alongX ? (f == 4 ? b.max.z : b.min.z) : (f == 0 ? b.max.x : b.min.x);
                    string key = f + "|" + Mathf.RoundToInt(plane * 1000f);
                    if (!planes.TryGetValue(key, out var entry)) planes[key] = entry = (f, plane, new List<Run>());
                    entry.runs.Add(new Run { lo = alongX ? b.min.x : b.min.z, hi = alongX ? b.max.x : b.max.z, bottom = b.min.y, top = b.max.y });
                }
            }

            foreach (var entry in planes.Values)
            foreach (var trim in TrimTable)
            {
                var spans = new List<Run>();
                foreach (Run r in entry.runs)
                    if (trim.atCeiling ? r.top >= CeilingY - 0.01f : r.bottom <= 0.01f) spans.Add(r);
                foreach (Run span in Merge(spans))
                    LayTrim(parent, rooms, entry.face, entry.plane, span, trim, trim.atCeiling ? cornice : null, front, back);
            }
        }

        static List<Run> Merge(List<Run> spans)
        {
            spans.Sort((p, q) => p.lo.CompareTo(q.lo));
            var merged = new List<Run>();
            foreach (Run s in spans)
            {
                if (merged.Count > 0 && s.lo <= merged[merged.Count - 1].hi + 0.001f)
                    merged[merged.Count - 1].hi = Mathf.Max(merged[merged.Count - 1].hi, s.hi);
                else merged.Add(new Run { lo = s.lo, hi = s.hi });
            }

            return merged;
        }
        static void LayTrim(Transform parent, RoomVolume[] rooms, int face, float plane, Run span,
            (string name, bool atCeiling, float height, float depth) trim, Material fixedMaterial, Material front, Material back)
        {
            Vector3 n = FaceNormals[face];
            bool alongX = face >= 4;
            float y0 = trim.atCeiling ? CeilingY - trim.height : 0f, y1 = y0 + trim.height;
            const float step = 0.01f;
            int samples = Mathf.CeilToInt((span.hi - span.lo) / step - 0.001f);
            float start = float.NaN;
            for (int i = 0; i <= samples; i++)
            {
                float a = Mathf.Min(span.lo + i * step, span.hi);
                bool ok = i < samples && Clear(rooms, Point(alongX, plane, Mathf.Min(span.lo + (i + 0.5f) * step, span.hi - 0.001f), (y0 + y1) * 0.5f) + n * 0.03f, trim.atCeiling);
                if (ok && float.IsNaN(start)) start = a;
                if (ok || float.IsNaN(start)) continue;
                float lo = start, hi = a;
                start = float.NaN;
                if (!alongX) { lo += trim.depth; hi -= trim.depth; }   // faces along z give way at corners: no overlap
                if (hi - lo < 0.02f) continue;
                RoomVolume room = RoomAt(rooms, Point(alongX, plane, (lo + hi) * 0.5f, 1f) + n * 0.1f);
                Material material = fixedMaterial ?? (room != null && room.access == ZoneAccess.Public ? front : back);
                float near = plane, far = plane + (alongX ? n.z : n.x) * trim.depth;
                Vector3 min = alongX ? V(lo, y0, Mathf.Min(near, far)) : V(Mathf.Min(near, far), y0, lo);
                Vector3 max = alongX ? V(hi, y1, Mathf.Max(near, far)) : V(Mathf.Max(near, far), y1, hi);
                GameObject strip = Box(trim.name, parent, min, max, material, false, true);
                strip.GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            }
        }

        static Vector3 Point(bool alongX, float plane, float along, float y) => alongX ? V(along, y, plane) : V(plane, y, along);

        // A trim may lie here: in front of the wall there is an interior room, no collider (another wall, a prop, a
        // door) and a floor under it (a ceiling over it for the cornice), so nothing hangs in space (lesson 6).
        static bool Clear(RoomVolume[] rooms, Vector3 p, bool atCeiling)
        {
            const int mask = ~(1 << DryRun.Player.PlayerFactory.PlayerLayer);
            if (Physics.CheckBox(p, Vector3.one * 0.004f, Quaternion.identity, mask, QueryTriggerInteraction.Ignore)) return false;
            RoomVolume room = RoomAt(rooms, V(p.x, 1f, p.z));
            if (room == null || Outdoor.Contains(room.roomName)) return false;
            return Physics.Raycast(p, atCeiling ? Vector3.up : Vector3.down, 0.1f, mask, QueryTriggerInteraction.Ignore);
        }

        // ---- Props ----

        static void Props(Transform level)
        {
            Material cloth = Variant("Fabric_Cloth"), shelving = Variant("Galvanised_Shelving"), cabinet = Variant("Steel_Cabinet");
            foreach (string path in new[] { "Ground/Props/Stock Shelves", "Ground/Props/Strong Room Shelves", "Basement/Props/Storage Shelves" })
            {
                Transform group = level.Find(path);
                if (group != null) foreach (MeshRenderer r in group.GetComponentsInChildren<MeshRenderer>(true)) SetMaterial(r, shelving);
            }

            Transform table = level.Find("Ground/Props/Consultation Table");
            if (table != null)
                foreach (MeshRenderer r in table.GetComponentsInChildren<MeshRenderer>(true))
                    if (r.name.StartsWith("Cloth", StringComparison.Ordinal)) SetMaterial(r, cloth);

            Transform parts = level.Find("Ground/Props/Parts Cabinet");
            if (parts != null) SetMaterial(parts.GetComponent<MeshRenderer>(), cabinet);
        }

        // ---- Printed paper ----

        static void Notes(Transform level, RoomVolume[] rooms, List<string> problems)
        {
            Transform rota = level.Find("Ground/Props/Notice Board/Rota");
            IntelSubject rotaSubject = rota != null ? rota.GetComponent<IntelSubject>() : null;
            if (rotaSubject == null || rotaSubject.reveals == null || rotaSubject.reveals.Length == 0 || rotaSubject.reveals[0] == null)
                problems.Add("Art pass: the rota reveals no subject to print");
            else
            {
                var lines = new List<string> { "NIGHT GUARD ROTA", "PATROL ROUTE:" };
                lines.AddRange(RouteLines(rotaSubject.reveals[0].Describe().path, rooms));
                if (lines.Count == 2) problems.Add("Art pass: the night guard's route has no rooms to print on the rota");
                Print(rota, rooms, "Note_Rota", lines, TextureBake.Sheet, "Paper");
            }

            Transform checklist = level.Find("Security/Alarm/Closing Checklist");
            IntelSubject checklistSubject = checklist != null ? checklist.GetComponent<IntelSubject>() : null;
            if (checklistSubject == null) problems.Add("Art pass: no closing checklist with an IntelSubject to print");
            else
            {
                var lines = new List<string> { "CLOSING CHECKLIST" };
                lines.AddRange(TextureBake.Wrap(checklistSubject.Describe().facts ?? "", TextureBake.Sheet));
                Print(checklist, rooms, "Note_Checklist", lines, TextureBake.Sheet, "Paper");
            }

            Transform note = level.Find("Pickups/Safe Code Note");
            IntelSubject noteSubject = note != null ? note.GetComponent<IntelSubject>() : null;
            if (noteSubject == null) problems.Add("Art pass: no safe code note with an IntelSubject to print");
            else Print(note, rooms, "Note_SafeCode", TextureBake.Wrap(noteSubject.Describe().facts ?? "", TextureBake.Slip), TextureBake.Slip, "Paper");
        }

        // The rooms of a route in order, a repeat of the same room folded into one line: "1 SHOWROOM", "2 CORRIDOR".
        public static List<string> RouteLines(Vector3[] route, RoomVolume[] rooms)
        {
            var lines = new List<string>();
            if (route == null) return lines;
            string last = null;
            foreach (Vector3 point in route)
            {
                RoomVolume room = RoomAt(rooms, point + Vector3.up * 0.5f);
                if (room == null || room.roomName == last) continue;
                last = room.roomName;
                lines.Add((lines.Count + 1) + " " + room.roomName.ToUpperInvariant());
            }

            return lines;
        }

        static void Print(Transform sheet, RoomVolume[] rooms, string name, IList<string> lines, TextureBake.PrintSpec spec, string surface)
        {
            TextureBake.Map map = TextureBake.Print("TG_" + name + "_BC", lines, spec, surface);
            Material material = MaterialLibrary.Printed(name, map, surface, 0.1f);
            var renderer = sheet.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.GetComponent<MeshFilter>().sharedMesh = BoxMesh(sheet.lossyScale, new[] { 1f, 1f, 1f, 1f, 1f, 1f }, null, FrontFace(sheet, rooms));
        }

        // The face a sheet is read from: across its thinnest side, towards the middle of its room.
        static int FrontFace(Transform sheet, RoomVolume[] rooms)
        {
            Vector3 s = sheet.lossyScale;
            int axis = s.x <= s.y && s.x <= s.z ? 0 : s.y <= s.z ? 1 : 2;
            RoomVolume room = RoomAt(rooms, sheet.position);
            Vector3 toward = room != null ? room.bounds.center - sheet.position : Vector3.up;
            bool positive = toward[axis] >= 0f;
            return axis * 2 + (positive ? 0 : 1);
        }
        static void StaffSign(Transform level, RoomVolume[] rooms, List<string> problems)
        {
            Transform holder = level.Find("Doors/Staff Door");
            Door door = holder != null ? holder.GetComponent<Door>() : null;
            if (door == null) { problems.Add("Art pass: no Staff Door for its sign"); return; }
            Transform leaf = door.leaf.transform, pivot = door.pivot;
            Vector3 thin = leaf.forward, centre = leaf.position;
            Vector3 side = Vector3.zero;
            foreach (float s in new[] { 1f, -1f })
            {
                RoomVolume room = RoomAt(rooms, V(centre.x, holder.position.y + 1f, centre.z) + thin * (s * 0.4f));
                if (room != null && room.roomName == "Showroom") side = thin * s;
            }

            if (side == Vector3.zero) { problems.Add("Art pass: the staff door has no showroom side"); return; }
            var size = V(0.3f, 0.1f, 0.006f);
            Vector3 at = V(centre.x, holder.position.y + 1.6f, centre.z) + side * (leaf.lossyScale.z * 0.5f + size.z * 0.5f + 0.001f);
            TextureBake.Map map = TextureBake.Print("TG_Sign_StaffOnly_BC", new[] { "STAFF ONLY" }, TextureBake.Plate, "Plastic");
            Material material = MaterialLibrary.Printed("Sign_StaffOnly", map, "Plastic", 0.5f);
            GameObject sign = Box("Staff Only Sign", pivot, -size * 0.5f, size * 0.5f, material, false, false);
            sign.transform.localPosition = pivot.InverseTransformPoint(at);
            sign.transform.localRotation = Quaternion.LookRotation(pivot.InverseTransformDirection(side), pivot.InverseTransformDirection(Vector3.up));
            sign.transform.localScale = size;
            sign.GetComponent<MeshFilter>().sharedMesh = BoxMesh(size, new[] { 1f, 1f, 1f, 1f, 1f, 1f }, null, 4);
        }

        // ---- Damage marks (GDD 8) ----

        static void Damage(Transform level, RoomVolume[] rooms, List<string> problems)
        {
            Material splinter = Variant("Damage_Splinter"), cut = Variant("Damage_GlassCut");
            Material smash = Variant("Damage_GlassSmash"), drill = Variant("Damage_Drill");
            foreach (Lock padlock in level.GetComponentsInChildren<Lock>(true))
            {
                var marks = new List<GameObject>();
                Door door = padlock.GetComponent<Door>();
                TraversalLink link = padlock.GetComponent<TraversalLink>();
                if (padlock.GetComponent<Safe>() != null) DrillScars(padlock.transform, rooms, drill, marks);
                else if (door != null) LeafMarks(door, padlock.glazing ? cut : splinter, padlock.glazing, marks);
                else if (link != null && link.opens != null)
                {
                    Door leaf = null;
                    foreach (Door d in link.opens)
                        if (d != null && (d.leaf.gameObject.layer == Sight.GlassLayer) == padlock.glazing) { leaf = d; break; }
                    if (leaf != null) LeafMarks(leaf, padlock.glazing ? cut : splinter, padlock.glazing, marks);
                }

                if (marks.Count == 0) { problems.Add($"Art pass: no damage mark for the lock on {padlock.Id}"); continue; }
                Attach(padlock.gameObject, padlock, null, marks);
            }

            foreach (GlassPane pane in level.GetComponentsInChildren<GlassPane>(true))
            {
                var marks = new List<GameObject>();
                Bounds b = pane.GetComponent<Renderer>().bounds;
                Transform parent = pane.transform.parent;
                foreach (float s in new[] { 1f, -1f })
                {
                    Vector3 n = V(0f, 0f, s);
                    Vector3 at = V(b.center.x, Mathf.Min(b.min.y + 0.7f, b.center.y), b.center.z + s * (b.extents.z + 0.003f));
                    marks.Add(DecalQuad("Damage Mark", parent, parent.InverseTransformPoint(at),
                        Quaternion.Inverse(parent.rotation) * Quaternion.LookRotation(-n, Vector3.up), new Vector2(0.9f, 0.9f), smash));
                }

                Attach(pane.gameObject, null, pane, marks);
            }
        }

        static void Attach(GameObject holder, Lock target, GlassPane pane, List<GameObject> marks)
        {
            var damage = holder.AddComponent<DamageMarks>();
            damage.target = target;
            damage.pane = pane;
            damage.marks = marks.ToArray();
            foreach (GameObject mark in marks) mark.SetActive(false);
        }

        // On both faces of a leaf: splinters at the latch edge (lock height on a door), or a cut hole mid-pane.
        static void LeafMarks(Door door, Material material, bool glass, List<GameObject> marks)
        {
            Transform leaf = door.leaf.transform, pivot = door.pivot;
            Vector3 c = leaf.localPosition, s = leaf.localScale;
            int thin = s.x <= s.y && s.x <= s.z ? 0 : s.y <= s.z ? 1 : 2;
            Vector3 a = door.axis;
            int hinge = Mathf.Abs(a.x) >= Mathf.Abs(a.y) && Mathf.Abs(a.x) >= Mathf.Abs(a.z) ? 0 : Mathf.Abs(a.y) >= Mathf.Abs(a.z) ? 1 : 2;
            if (hinge == thin) return;
            int latch = 3 - thin - hinge;
            Vector3 centre = c;
            Vector2 size;
            if (glass) size = Vector2.one * Mathf.Min(s[latch], s[hinge]) * 0.6f;
            else
            {
                float sign = c[latch] < 0f ? -1f : 1f;
                centre[latch] = c[latch] + sign * (s[latch] * 0.5f - 0.06f);
                if (hinge == 1 && s.y > 1.5f) centre.y = 1f;
                size = new Vector2(0.14f, Mathf.Min(0.45f, s[hinge] * 0.6f));
            }

            Vector3 up = Vector3.zero;
            up[hinge] = 1f;
            foreach (float side in new[] { 1f, -1f })
            {
                Vector3 n = Vector3.zero;
                n[thin] = side;
                marks.Add(DecalQuad("Damage Mark", pivot, centre + n * (s[thin] * 0.5f + 0.002f), Quaternion.LookRotation(-n, up), size, material));
            }
        }

        // Drill scars at dial height on the safe's front: the face that looks into its room.
        static void DrillScars(Transform safe, RoomVolume[] rooms, Material material, List<GameObject> marks)
        {
            Bounds b = safe.GetComponent<Renderer>().bounds;
            RoomVolume room = RoomAt(rooms, b.center);
            Vector3 to = room != null ? room.bounds.center - b.center : Vector3.left;
            Vector3 n = Mathf.Abs(to.x) > Mathf.Abs(to.z) ? V(Mathf.Sign(to.x), 0f, 0f) : V(0f, 0f, Mathf.Sign(to.z));
            Vector3 at = b.center + Vector3.Scale(n, b.extents) + n * 0.003f;
            at.y = Mathf.Min(b.min.y + 1.25f, b.max.y - 0.2f);
            Transform parent = safe.parent;
            marks.Add(DecalQuad("Damage Mark", parent, parent.InverseTransformPoint(at),
                Quaternion.Inverse(parent.rotation) * Quaternion.LookRotation(-n, Vector3.up), new Vector2(0.36f, 0.36f), material));
        }

        // An alpha-tested quad without a collider; LookRotation(-n) makes its visible -Z side face n.
        static GameObject DecalQuad(string name, Transform parent, Vector3 localPosition, Quaternion localRotation, Vector2 size, Material material)
        {
            var mark = new GameObject(name);
            mark.transform.SetParent(parent, false);
            mark.transform.localPosition = localPosition;
            mark.transform.localRotation = localRotation;
            mark.transform.localScale = V(size.x, size.y, 1f);
            mark.AddComponent<MeshFilter>().sharedMesh = Quad();
            var renderer = mark.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            return mark;
        }
    }
}