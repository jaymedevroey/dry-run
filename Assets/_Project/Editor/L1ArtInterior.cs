using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace DryRun.EditorTools
{
    // M6-L1 interior art: the jeweller's inside from the interior batches (Batch41 showroom, Batch42 back of house,
    // Batch43 upper floor) and the interior shell of Batch29 (role interior_shell), all through the same placement contract.
    //   - Rows that reuse another batch's model (batch, fbx) are copied with that batch's file (ReferencedModels).
    //   - material_override {slot: slot} per instance; the 'stock' list is placed like instances, without colliders
    //     (static batching under L1_Art; every L1 material has GPU instancing on).
    //   - Interior lights from each batch's lights list (the formats of the three batches), day only, night only or both,
    //     switched with the art's day and night state; one interior post volume darkens the inside at night.
    //   - The grey-box visuals the art replaces go (furniture boxes by id, window displays, and with the interior shell the
    //     walls, floors, ceilings and stairs of each storey); every collider, door, pivot and gameplay object stays.
    //   - A row naming a gameplay door (the showcase) rides its pivot; a row naming loot, a key card or a note rides that
    //     object, so taking it takes the art.
    //   - Fit-out that blocks a door's swing (closer than SwingClearance to the leaf at any angle) is a problem.
    public static partial class L1ArtImport
    {
        public const float SwingClearance = 0.15f;
        public const float InteriorNightExposure = -0.6f;     // EV at night inside the jeweller (tuned on the captures)

        // Placement corrections the import applies until the batch owner moves the row (reported every run).
        // The plant by the side door: at (7.95, 0.35) the side door's leaf passed it by 62 mm; west of the door, against
        // the wall between the shop window and the side door, it clears the swing and stays out of both walking loops.
        static readonly Dictionary<string, Vector3> PositionOverrides = new Dictionary<string, Vector3>
        {
            ["SM_L1_Showroom_Plant|Showroom"] = new Vector3(6.05f, 0f, 0.3f),
        };

        static Dictionary<string, string> slotOverride;
        static bool fixtureOn;

        // ---------------------------------------------------------------- level of detail
        // A model exported with _LOD1 and _LOD2 files (Batch43 for pieces of 0.3 m and more, Batch24's vehicles) gets an
        // LODGroup on its placed object, switched by distance from the player camera (vertical fov 75, the quality level's
        // LOD bias). Interior pieces: LOD0 within InteriorLod0 m, LOD1 to InteriorLod1 m, LOD2 beyond. Vehicles (C): LOD0
        // (44k triangles, five times the art bible's hero budget) is never drawn; LOD1 within VehicleLod1 m, LOD2 beyond.
        public const float InteriorLod0 = 4f, InteriorLod1 = 10f, VehicleLod1 = 6f, PlayerFov = 75f;

        static bool Lods(GameObject go, string folder, string model, bool vehicle, List<string> report)
        {
            var lod1 = AssetDatabase.LoadAssetAtPath<GameObject>($"{folder}/{model}_LOD1.fbx");
            var lod2 = AssetDatabase.LoadAssetAtPath<GameObject>($"{folder}/{model}_LOD2.fbx");
            if (lod1 == null || lod2 == null) return false;
            Renderer[] r0 = go.GetComponentsInChildren<Renderer>(true);
            GameObject g1 = (GameObject)PrefabUtility.InstantiatePrefab(lod1, go.transform);
            GameObject g2 = (GameObject)PrefabUtility.InstantiatePrefab(lod2, go.transform);
            // Each LOD file keeps its own root pose relative to LOD0's: the placement replaced LOD0's root pose, so the
            // others sit under it with (LOD0 root)^-1 x (their root). Batch24's _LOD1/_LOD2 files carry the Blender axis
            // conversion on their root (270, 180, 0) where the LOD0 file has an empty root; reset to identity, the
            // vehicles stood on their noses, 4.5 m tall black boxes seen from below.
            GameObject source = PrefabUtility.GetCorrespondingObjectFromSource(go);
            Matrix4x4 inverse0 = source != null ? LocalMatrix(source.transform).inverse : Matrix4x4.identity;
            foreach ((GameObject g, GameObject asset) in new[] { (g1, lod1), (g2, lod2) })
            {
                Matrix4x4 m = inverse0 * LocalMatrix(asset.transform);
                g.transform.localPosition = m.GetPosition();
                g.transform.localRotation = m.rotation;
                g.transform.localScale = m.lossyScale;
            }

            Renderer[] r1 = g1.GetComponentsInChildren<Renderer>(true), r2 = g2.GetComponentsInChildren<Renderer>(true);
            LODGroup group = go.GetComponent<LODGroup>();
            if (group == null) group = go.AddComponent<LODGroup>();
            group.SetLODs(new[] { new LOD(0.5f, r0), new LOD(0.2f, r1), new LOD(0.01f, r2) });
            group.RecalculateBounds();
            // Unity scales the screen height by the LOD bias before it compares it with the thresholds.
            float H(float metres) => group.size / (2f * metres * Mathf.Tan(PlayerFov * 0.5f * Mathf.Deg2Rad)) * Mathf.Max(0.01f, QualitySettings.lodBias);
            if (vehicle)
            {
                foreach (Renderer r in r0) r.enabled = false;
                group.SetLODs(new[] { new LOD(H(VehicleLod1), r1), new LOD(0.002f, r2) });
            }
            else group.SetLODs(new[] { new LOD(H(InteriorLod0), r0), new LOD(H(InteriorLod1), r1), new LOD(0.005f, r2) });
            group.fadeMode = LODFadeMode.None;
            return true;
        }

        static Matrix4x4 LocalMatrix(Transform t) => Matrix4x4.TRS(t.localPosition, t.localRotation, t.localScale);

        // ---------------------------------------------------------------- printed cards
        // A batch's 'textures' {Key: png} print on the slot Paper_<Key> (Paper_Rota, Paper_Checklist, Paper_SafeNote,
        // Paper_Photo for 'Photos').
        static Dictionary<string, string> cards;

        static Dictionary<string, string> Cards()
        {
            if (cards != null) return cards;
            cards = new Dictionary<string, string>();
            foreach (Zone z in Zones.Where(q => q.interior))
            {
                string path = PlacementPath(z);
                if (!File.Exists(path)) continue;
                L1Json doc = L1Json.Parse(File.ReadAllText(path));
                if (!doc.Has("textures")) continue;
                foreach (string key in doc["textures"].Keys)
                {
                    string asset = $"{ArtFolder}/{z.batch}/{Path.GetFileName(doc["textures"][key].S)}";
                    cards["Paper_" + key] = asset;
                    if (key.EndsWith("s", StringComparison.Ordinal)) cards["Paper_" + key.Substring(0, key.Length - 1)] = asset;
                }
            }

            return cards;
        }

        static bool InteriorBatch(string batch) => Zones.Any(z => z.interior && z.batch == batch);

        static void PrintedCard(Material m, string slot, List<string> problems)
        {
            if (!Cards().TryGetValue(SpecSlot(slot), out string asset)) return;
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(asset);
            if (tex == null) { problems.Add($"{slot}: no printed texture {asset}"); return; }
            m.SetTexture("_BaseMap", tex);
            m.SetTextureScale("_BaseMap", Vector2.one);
            m.SetTextureOffset("_BaseMap", Vector2.zero);
            m.SetColor("_BaseColor", Color.white);
        }

        // Models of other batches the rows reuse: batch -> file names (Batch01, 04, 05, 08 for the fit-out).
        static Dictionary<string, HashSet<string>> ReferencedModels()
        {
            var zoneBatches = new HashSet<string>(Zones.Select(z => z.batch)) { TreeBatch };
            var refs = new Dictionary<string, HashSet<string>>();
            foreach (Zone z in Zones)
                foreach (Row r in ReadRows(z))
                {
                    if (r.batch == null || zoneBatches.Contains(r.batch)) continue;
                    if (!refs.TryGetValue(r.batch, out var set)) refs[r.batch] = set = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                    set.Add(r.model + ".fbx");
                }

            KitModels(refs);
            return refs;
        }

        static string MappedSlot(string slot)
        {
            if (slotOverride != null && slotOverride.TryGetValue(slot, out string to)) slot = to;
            if (fixtureOn && Emitters.ContainsKey(slot + OnSuffix)) slot += OnSuffix;
            return slot;
        }

        const string OnSuffix = "_On";

        // The slot class of an emitter variant (Emit_Diffuser_On is Emit_Diffuser, lit at night).
        static string SpecSlot(string slot) => slot.EndsWith(OnSuffix, StringComparison.Ordinal) && Emitters.ContainsKey(slot)
            ? slot.Substring(0, slot.Length - OnSuffix.Length) : slot;

        sealed class InteriorResult
        {
            public readonly List<Light> day = new List<Light>(), night = new List<Light>(), both = new List<Light>();
            public readonly List<Light> greyboxReplaced = new List<Light>();
            public Volume volume;

            public void Apply(L1ArtLighting art)
            {
                art.dayLights = day.ToArray();
                art.nightLights = art.nightLights.Concat(night).ToArray();
                art.allDayLights = art.allDayLights.Concat(both).ToArray();
                art.interiorVolume = volume;
                art.replacedGreyboxLights = art.replacedGreyboxLights.Concat(greyboxReplaced).Distinct().ToArray();
            }
        }

        static InteriorResult Interior(Transform level, Transform root, List<Placed> placed, List<Renderer> hidden, List<string> report, List<string> problems)
        {
            var result = new InteriorResult();
            List<Placed> inside = placed.Where(p => p.zone.interior || p.row.role == "interior_shell").ToList();
            report.Add($"interior: {inside.Count} instances ({inside.Count(p => p.row.stock)} stock) from " +
                       string.Join(", ", Zones.Where(z => z.interior).Select(z => $"{z.batch} {(File.Exists(PlacementPath(z)) ? "placed" : "not exported yet")}")));

            CheckHeights(inside, report, problems);
            HideInteriorGreybox(level, placed, hidden, report);
            // The shell's shutter curtain carries its own housing; the shell's light shaft replaces the basement pane's ledge.
            if (placed.Any(p => p.row.model.EndsWith("_ShutterCurtain", StringComparison.Ordinal)) && level.Find("Security/Alarm/Shop Window Shutter/Housing") is Transform housing)
                HideRenderers(housing, hidden);
            if (placed.Any(p => p.row.model.Contains("O04_BasementPane")) && level.Find("Traversals/Basement Window/Shaft Ledge") is Transform ledge)
                HideRenderers(ledge, hidden);
            RideGameplay(level, inside, hidden, report, problems);
            CheckSwings(level, inside, report, problems);
            Lights(root, result, report, problems);
            // The grey-box's one showroom security downlight: the fit-out's own security downlight takes over.
            if (result.night.Count + result.both.Count > 0)
                foreach (Light l in level.GetComponentsInChildren<Light>(true))
                    if (l.name.StartsWith("Security Downlight", StringComparison.Ordinal)) result.greyboxReplaced.Add(l);
            result.volume = InteriorVolume(root, level);

            var noCollision = inside.Where(p => p.row.solid && !p.row.stock && !attached.Contains(p.go) && !GreyboxUnder(level, p.go)).Select(p => p.row.Name).ToList();
            report.Add($"interior: solid fit-out with no grey-box collision (walk-through until the JSON or the builder gives it one): {string.Join(", ", noCollision)}");
            return result;
        }

        // Each placed interior model's height against the height its batch measured in Blender (placement 'models' size_unity
        // or metrics.json bounds_unity / size_unity): a model lying on its side (an axis conversion the import got wrong) is
        // a problem, not a picture to find later.
        static void CheckHeights(List<Placed> inside, List<string> report, List<string> problems)
        {
            var expected = new Dictionary<string, float>();
            foreach (Zone z in Zones.Where(q => q.interior || q.name == "jeweller"))
            {
                foreach (string file in new[] { PlacementPath(z), $"{ExportRoot}/{z.batch}/metrics.json" })
                {
                    if (!File.Exists(file)) continue;
                    L1Json doc = L1Json.Parse(File.ReadAllText(file));
                    if (!doc.Has("models") || !(doc["models"].Value is Dictionary<string, object>)) continue;
                    foreach (string m in doc["models"].Keys)
                    {
                        L1Json e = doc["models"][m];
                        L1Json size = e.Has("size_unity") ? e["size_unity"] : e.Has("bounds_unity") && e["bounds_unity"].Has("size") ? e["bounds_unity"]["size"] : null;
                        if (size != null && size.Count == 3 && !expected.ContainsKey(m)) expected[m] = size[1].F;
                    }
                }
            }

            int checkedCount = 0;
            var wrong = new List<string>();
            foreach (Placed p in inside)
            {
                if (!expected.TryGetValue(p.row.model, out float want)) continue;
                LODGroup g = p.go.GetComponent<LODGroup>();
                Renderer[] rs = g != null ? g.GetLODs()[0].renderers.Where(r => r != null).ToArray() : p.go.GetComponentsInChildren<Renderer>(true);
                if (rs.Length == 0) continue;
                Bounds b = rs[0].bounds;
                foreach (Renderer r in rs) b.Encapsulate(r.bounds);
                checkedCount++;
                float have = b.size.y, should = want * p.row.scale.y;
                if (Mathf.Abs(have - should) > Mathf.Max(0.05f, should * 0.1f)) wrong.Add($"{p.row.Name} {have:0.00} m high, measured {should:0.00} m");
            }

            foreach (string w in wrong) problems.Add("Model height: " + w + " (lying on its side? check the batch's axis export and ArtImport.Nested)");
            report.Add($"interior: heights checked on {checkedCount} placed models against their batch's measures: {(wrong.Count == 0 ? "all match" : wrong.Count + " differ")}");
        }

        // Solid fit-out with no grey-box collider under it (the cases, chairs, plant and crates the JSON has no box for)
        // gets a box collider of its model's own bounds, so the player stops at it, and the NavMesh is baked again with
        // them (L1Builder.Rebake, at the end of the import) so the guard and the people walk round it.
        static void FitOutColliders(Transform level, List<Placed> placed, List<string> report, List<string> problems)
        {
            Physics.SyncTransforms();
            var added = new List<string>();
            foreach (Placed p in placed)
            {
                if (!p.zone.interior || !p.row.solid || p.row.stock || p.row.moving || attached.Contains(p.go) || GreyboxUnder(level, p.go)) continue;
                Bounds local = new Bounds();
                bool first = true;
                LODGroup g = p.go.GetComponent<LODGroup>();
                IEnumerable<MeshFilter> filters = g != null
                    ? g.GetLODs()[0].renderers.Where(r => r != null).Select(r => r.GetComponent<MeshFilter>()).Where(f => f != null)
                    : p.go.GetComponentsInChildren<MeshFilter>(true);
                foreach (MeshFilter f in filters)
                {
                    if (f.sharedMesh == null) continue;
                    Matrix4x4 m = p.go.transform.worldToLocalMatrix * f.transform.localToWorldMatrix;
                    Bounds mb = f.sharedMesh.bounds;
                    for (int i = 0; i < 8; i++)
                    {
                        Vector3 q = m.MultiplyPoint3x4(new Vector3((i & 1) == 0 ? mb.min.x : mb.max.x, (i & 2) == 0 ? mb.min.y : mb.max.y, (i & 4) == 0 ? mb.min.z : mb.max.z));
                        if (first) { local = new Bounds(q, Vector3.zero); first = false; }
                        else local.Encapsulate(q);
                    }
                }

                if (first) continue;
                // A plant's bounds are its spread of leaves, which a body brushes through: the box is the pot and stem
                // (the middle half of the footprint), so it does not narrow the side door it stands by.
                if (p.row.Name.Contains("Plant")) local.size = new Vector3(local.size.x * 0.5f, local.size.y, local.size.z * 0.5f);
                var box = p.go.AddComponent<BoxCollider>();
                box.center = local.center;
                box.size = local.size;
                added.Add(p.row.Name);
            }

            report.Add($"interior colliders: {added.Count} solid pieces with no grey-box collider got a box: {string.Join(", ", added)}");

            // The narrowest aisle on the showroom's walking loops with these colliders in: the widest upright body (a
            // capsule from 0.05 m to 1.5 m) that fits at every point, in 1 cm steps.
            Physics.SyncTransforms();
            L1Layout layout = level.GetComponentInChildren<L1Layout>(true);
            if (layout == null) return;
            float narrowest = float.MaxValue;
            Vector2 where = Vector2.zero;
            int mask = ~(1 << PlayerFactory.PlayerLayer);
            foreach (L1Layout.Loop loop in layout.showroomLoops)
                for (int i = 0; i < loop.points.Length; i++)
                {
                    Vector2 a = loop.points[i], b = loop.points[(i + 1) % loop.points.Length];
                    int steps = Mathf.CeilToInt((b - a).magnitude / 0.05f);
                    for (int k = 0; k <= steps; k++)
                    {
                        Vector2 p = Vector2.Lerp(a, b, (float)k / steps);
                        float r = 0.3f;
                        while (r < 1.2f && !Physics.CheckCapsule(new Vector3(p.x, 0.05f + r, p.y), new Vector3(p.x, 1.5f, p.y), r + 0.01f, mask, QueryTriggerInteraction.Ignore)) r += 0.01f;
                        if (2f * r < narrowest) { narrowest = 2f * r; where = p; }
                    }
                }

            report.Add($"interior colliders: the narrowest aisle on the showroom loops is {narrowest.ToString("0.00", CultureInfo.InvariantCulture)} m at ({where.x.ToString("0.00", CultureInfo.InvariantCulture)}, {where.y.ToString("0.00", CultureInfo.InvariantCulture)})");
        }

        static bool GreyboxUnder(Transform level, GameObject go)
        {
            Renderer[] rs = go.GetComponentsInChildren<Renderer>(true);
            if (rs.Length == 0) return true;
            Bounds b = rs[0].bounds;
            foreach (Renderer r in rs) b.Encapsulate(r.bounds);
            b.Expand(-0.05f);
            return Physics.OverlapBox(b.center, b.extents, Quaternion.identity, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore)
                .Any(c => c.transform.IsChildOf(level) && !c.transform.name.StartsWith("Wall", StringComparison.Ordinal));
        }

        // ---------------------------------------------------------------- grey-box visuals the interior art replaces
        static void HideInteriorGreybox(Transform level, List<Placed> placed, List<Renderer> hidden, List<string> report)
        {
            Transform jeweller = level.Find("Jeweller");
            if (jeweller == null) return;
            var gone = new List<string>();
            var ids = new HashSet<string>(placed.Where(p => p.zone.interior).Select(p => p.row.id));

            // Furniture boxes of the JSON (and the hook-up's fittings: desk, counter, shelf, locker, racking) whose id has
            // art, or whose box stands for the most part inside a placed solid piece of the fit-out.
            var solids = new List<Bounds>();
            foreach (Placed p in placed.Where(q => q.zone.interior && q.row.solid && !q.row.stock))
            {
                Renderer[] rs = p.go.GetComponentsInChildren<Renderer>(true);
                if (rs.Length == 0) continue;
                Bounds b = rs[0].bounds;
                foreach (Renderer r in rs) b.Encapsulate(r.bounds);
                b.Expand(0.1f);
                solids.Add(b);
            }

            foreach (Transform storey in jeweller)
            {
                Transform furniture = storey.Find("Furniture");
                if (furniture == null) continue;
                foreach (Transform piece in furniture)
                {
                    Renderer[] own = piece.GetComponentsInChildren<Renderer>(true);
                    if (own.Length == 0) continue;
                    Bounds pb = own[0].bounds;
                    foreach (Renderer r in own) pb.Encapsulate(r.bounds);
                    bool inside = solids.Any(s => s.Contains(pb.min) && s.Contains(pb.max) || s.Contains(pb.center) && Volume(Intersect(s, pb)) > 0.6f * Volume(pb));
                    if (!ids.Contains(piece.name) && !inside) continue;
                    HideRenderers(piece, hidden);
                    gone.Add(piece.name);
                }
            }

            // The window displays: the canal window's by its id O12 (fit-out), the shop window's O03 by Batch29's display.
            Transform ground = jeweller.Find("Ground");
            if (ground != null)
            {
                if (ids.Contains("O12") && ground.Find("Canal window Display") is Transform canal) { HideRenderers(canal, hidden); gone.Add("Canal window Display"); }
                bool o03 = placed.Any(p => p.row.role == "window_display" && p.row.id == "O03");
                Transform shop = ground.Find("Window Display");
                if (o03 && shop != null)
                {
                    foreach (Transform t in shop)
                        if (t.GetComponent<Door>() == null) HideRenderers(t, hidden);
                    gone.Add("Window Display (bed and back; the showcase door stays)");
                }
            }

            // The interior shell: SM_L1_Jeweller_Int_<Storey> takes that storey's walls, floors and ceilings, _Int_Stairs the
            // stairs. Furniture and the displays have their own rules above.
            foreach (Placed p in placed.Where(q => q.row.role == "interior_shell"))
            {
                string part = p.row.model.Substring(p.row.model.LastIndexOf('_') + 1);
                Transform target = jeweller.Find(part == "Stairs" ? "Stairs" : part);
                if (target == null) { report.Add($"interior: shell {p.row.model}: no grey-box group {part}"); continue; }
                foreach (Transform t in target)
                {
                    if (t.name == "Furniture" || t.name.EndsWith("Display", StringComparison.Ordinal)) continue;
                    HideRenderers(t, hidden);
                }

                gone.Add($"{part} walls, floors, ceilings");
            }

            report.Add($"interior: grey-box visuals hidden: {string.Join(", ", gone)}");
        }

        static float Volume(Bounds b) => Mathf.Max(0f, b.size.x) * Mathf.Max(0f, b.size.y) * Mathf.Max(0f, b.size.z);

        static Bounds Intersect(Bounds a, Bounds b)
        {
            Vector3 min = Vector3.Max(a.min, b.min), max = Vector3.Min(a.max, b.max);
            var r = new Bounds();
            r.SetMinMax(min, Vector3.Max(min, max));
            return r;
        }

        static void HideRenderers(Transform t, List<Renderer> hidden)
        {
            foreach (Renderer r in t.GetComponentsInChildren<Renderer>(true))
                if (r.enabled && !hidden.Contains(r)) { r.enabled = false; hidden.Add(r); }
        }

        // ---------------------------------------------------------------- art that rides gameplay objects
        static string Key(string s) => new string((s ?? "").ToLowerInvariant().Where(char.IsLetterOrDigit).ToArray());

        static void RideGameplay(Transform level, List<Placed> inside, List<Renderer> hidden, List<string> report, List<string> problems)
        {
            var doors = level.GetComponentsInChildren<Door>(true).Where(d => d.pivot != null).ToList();
            var pickups = new List<(string key, Transform t)>();
            foreach (Loot l in level.GetComponentsInChildren<Loot>(true)) pickups.Add((Key(l.label), l.transform));
            foreach (KeyCard c in level.GetComponentsInChildren<KeyCard>(true)) pickups.Add((Key(c.name), c.transform));
            foreach (SafeCodeNote n in level.GetComponentsInChildren<SafeCodeNote>(true)) pickups.Add((Key(n.name), n.transform));
            foreach (AlarmCodeNote n in level.GetComponentsInChildren<AlarmCodeNote>(true)) pickups.Add((Key(n.name), n.transform));
            foreach (IntelSubject s in level.GetComponentsInChildren<IntelSubject>(true))
                if (s.kind == IntelKind.Note && s.GetComponent<SafeCodeNote>() == null && s.GetComponent<AlarmCodeNote>() == null) pickups.Add((Key(s.name), s.transform));

            var devices = new List<Transform>();
            foreach (Safe s in level.GetComponentsInChildren<Safe>(true)) devices.Add(s.transform);
            foreach (AlarmPanel a in level.GetComponentsInChildren<AlarmPanel>(true)) devices.Add(a.transform);
            foreach (FuseBox f in level.GetComponentsInChildren<FuseBox>(true)) devices.Add(f.transform);
            foreach (Keypad k in level.GetComponentsInChildren<Keypad>(true)) devices.Add(k.transform);
            var rode = new List<string>();
            var used = new HashSet<Transform>();
            foreach (Placed p in inside)
            {
                if (attached.Contains(p.go)) continue;
                // A gameplay door of the same name (the showcase): the art turns with its leaf.
                Door door = doors.FirstOrDefault(d => d.name == p.row.id && (d.leaf.bounds.center - ArtCentre(p.go)).magnitude < 0.5f);
                if (door != null)
                {
                    HideAll(door.pivot, hidden);
                    Attach(p.go, door.pivot);
                    rode.Add($"{p.row.Name} on door {door.name}");
                    continue;
                }

                string key = Key(p.row.loot ?? p.row.id);
                Vector3 at = ArtCentre(p.go);

                // A fixed device of the same name (the safe, the alarm panel, the fuse box, the keypad): the art stands where
                // the gameplay object is, which keeps its collider and loses its grey-box look.
                Transform device = devices.FirstOrDefault(d => Key(d.name) == key ||
                    p.row.model.Contains("AlarmPanel") && d.GetComponent<AlarmPanel>() != null || p.row.model.Contains("FuseBox") && d.GetComponent<FuseBox>() != null);
                if (device != null)
                {
                    Bounds db = device.GetComponent<Collider>() != null ? device.GetComponent<Collider>().bounds : new Bounds(device.position, Vector3.zero);
                    Renderer[] ar = p.go.GetComponentsInChildren<Renderer>(true);
                    Bounds ab = ar.Length > 0 ? ar[0].bounds : new Bounds(at, Vector3.zero);
                    foreach (Renderer r in ar) ab.Encapsulate(r.bounds);
                    float off = (new Vector2(db.center.x, db.center.z) - new Vector2(ab.center.x, ab.center.z)).magnitude;
                    HideRenderers(device, hidden);
                    rode.Add($"{p.row.Name} at {device.name} (centres {off * 1000f:0} mm apart in plan)");
                    if (off > 0.15f) problems.Add($"{p.row.Name}: the art stands {off:0.00} m from its gameplay {device.name} ({db.center} against {ab.center})");
                    continue;
                }

                // "Jewellery trays (3)" and "Watch boxes (2)" name several pieces of one label: each art piece takes the
                // nearest piece not yet taken.
                var match = pickups.Where(q => (q.key == key || key.StartsWith(q.key, StringComparison.Ordinal) &&
                                                 System.Text.RegularExpressions.Regex.IsMatch(key.Substring(q.key.Length), @"^(e?s)?\d*$")) && !used.Contains(q.t))
                    .OrderBy(q => (q.t.position - at).sqrMagnitude).FirstOrDefault();
                if (match.t == null)
                {
                    if (p.row.loot != null) problems.Add($"{p.row.Name}: names loot '{p.row.loot}', which the level does not have");
                    continue;
                }

                if ((match.t.position - at).magnitude > 1.0f)
                {
                    problems.Add($"{p.row.Name}: its gameplay object {match.t.name} stands {(match.t.position - at).magnitude:0.00} m away");
                    continue;
                }

                used.Add(match.t);
                HideRenderers(match.t, hidden);
                // The rota's cork board goes with it: the art's notice board carries the sheet.
                if (match.t.parent != null && match.t.parent.name == "Notice Board") HideRenderers(match.t.parent, hidden);
                Attach(p.go, match.t);
                rode.Add($"{p.row.Name} on {match.t.name}");
            }

            report.Add($"interior: art riding gameplay objects: {string.Join(", ", rode)}");

            // The hiding spots against the art that hides the player (rows with a 'hiding' block or the spot's name).
            var spots = new List<string>();
            foreach (HidingSpot h in level.GetComponentsInChildren<HidingSpot>(true))
            {
                Placed art = inside.FirstOrDefault(p => Key(p.row.id) == Key(h.name));
                if (art == null) { spots.Add($"{h.name}: no art row"); continue; }
                Renderer[] rs = art.go.GetComponentsInChildren<Renderer>(true);
                if (rs.Length == 0) continue;
                Bounds b = rs[0].bounds;
                foreach (Renderer r in rs) b.Encapsulate(r.bounds);
                b.Expand(0.05f);
                bool held = b.Contains(h.volume.center);
                spots.Add($"{h.name}: volume centre {(held ? "inside" : "OUTSIDE")} {art.row.Name}");
                if (!held) problems.Add($"Hiding spot {h.name}: its volume ({h.volume.center}) is not inside its art {art.row.Name} ({b.min} to {b.max})");
            }

            report.Add($"interior: hiding spots: {string.Join("; ", spots)}");
        }

        static void Attach(GameObject go, Transform to)
        {
            go.transform.SetParent(to, true);
            foreach (Transform t in go.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(t.gameObject, 0);
            attached.Add(go);
        }

        // ---------------------------------------------------------------- door swings
        // Every door leaf swept from shut to open in 5 degree steps, in plan; the nearest solid fit-out (renderer bounds,
        // its lowest 1.2 m) must stay SwingClearance clear of it.
        static void CheckSwings(Transform level, List<Placed> inside, List<string> report, List<string> problems)
        {
            Physics.SyncTransforms();
            var tight = new List<string>();
            foreach (Door door in level.GetComponentsInChildren<Door>(true))
            {
                if (door.pivot == null || door.leaf == null || !door.doorway) continue;
                foreach (Placed p in inside)
                {
                    if (!p.zone.interior || !p.row.solid || p.row.stock || p.row.moving || attached.Contains(p.go)) continue;
                    float nearest = SwingClear(level, PieceBounds(p.go), door);
                    if (nearest < SwingClearance) tight.Add($"{p.row.Name} {nearest * 1000f:0} mm from the swing of {door.name}");
                }
            }

            // A piece a leaf passes closer than the clearance moves the least distance (1 cm steps along x or z, at most
            // 0.6 m) that clears every door by SwingClearance without entering a wall or another solid piece: a computed
            // placement override, reported for the batch owner. A piece nothing frees is a problem.
            var moved = new List<string>();
            foreach (Placed p in inside.Where(q => tight.Any(t => t.StartsWith(q.row.Name + " ", StringComparison.Ordinal))).ToList())
            {
                Bounds b = PieceBounds(p.go);
                Vector3 best = Vector3.zero;
                float bestD = float.MaxValue;
                foreach (Vector3 dir in new[] { Vector3.right, Vector3.left, Vector3.forward, Vector3.back })
                    for (float s = 0.01f; s <= 0.6f && s < bestD; s += 0.01f)
                    {
                        var c = new Bounds(b.center + dir * s, b.size);
                        if (SwingClear(level, c) < SwingClearance || Blocked(level, inside, p, c)) continue;
                        best = dir * s;
                        bestD = s;
                        break;
                    }

                if (bestD == float.MaxValue) { problems.Add($"Door swing: {p.row.Name} cannot be moved clear of a door by {SwingClearance * 1000f:0} mm within 0.6 m"); continue; }
                p.go.transform.position += best;
                moved.Add($"{p.row.Name} by ({best.x.ToString("0.00", CultureInfo.InvariantCulture)}, {best.z.ToString("0.00", CultureInfo.InvariantCulture)}) to {p.go.transform.position}");
            }

            report.Add($"interior: door swings checked against the fit-out: {(tight.Count == 0 ? "all clear by " + SwingClearance * 1000f + " mm" : "below " + SwingClearance * 1000f + " mm before the overrides: " + string.Join("; ", tight))}");
            if (moved.Count > 0) report.Add($"placement override (computed, for the batch owners): {string.Join("; ", moved)}");
        }

        static Bounds PieceBounds(GameObject go)
        {
            LODGroup g = go.GetComponent<LODGroup>();
            Renderer[] rs = g != null ? g.GetLODs()[0].renderers.Where(r => r != null).ToArray() : go.GetComponentsInChildren<Renderer>(true);
            Bounds b = rs.Length > 0 ? rs[0].bounds : new Bounds(go.transform.position, Vector3.zero);
            foreach (Renderer r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        // The least plan distance from a box to any door leaf swept from shut to open.
        static float SwingClear(Transform level, Bounds b, Door only = null)
        {
            float nearest = float.MaxValue;
            foreach (Door door in level.GetComponentsInChildren<Door>(true))
            {
                if (door.pivot == null || door.leaf == null || !door.doorway || only != null && door != only) continue;
                Vector3 hinge = door.pivot.position;
                if (b.min.y > hinge.y + 2.1f || b.max.y < hinge.y + 0.05f) continue;
                // Only the side the leaf opens into (door-local -z): a piece behind the stops never meets it.
                if (!door.swingAway && door.transform.InverseTransformPoint(b.center).z > 0f) continue;
                Vector3 local = door.transform.InverseTransformPoint(door.leaf.transform.position);
                float reach = Mathf.Abs(local.x) + door.leaf.transform.lossyScale.x * 0.5f, hand = local.x < 0f ? -1f : 1f;
                if ((new Vector2(b.center.x, b.center.z) - new Vector2(hinge.x, hinge.z)).magnitude > reach + 3f) continue;
                foreach (float sign in door.swingAway ? new[] { 1f, -1f } : new[] { 1f })
                    for (float a = 5f; a <= Mathf.Abs(door.openAngle) + 0.01f; a += 5f)
                    {
                        Vector3 tip = hinge + door.transform.rotation * Quaternion.AngleAxis(a * Mathf.Sign(door.openAngle) * sign, door.axis) * new Vector3(hand * reach, 0f, 0f);
                        nearest = Mathf.Min(nearest, PlanDistance(b, new Vector2(hinge.x, hinge.z), new Vector2(tip.x, tip.z)));
                    }
            }

            return nearest;
        }

        // A moved piece may not enter a wall, a door's frame or another solid piece of the fit-out.
        static bool Blocked(Transform level, List<Placed> inside, Placed self, Bounds c)
        {
            var probe = new Bounds(new Vector3(c.center.x, c.min.y + 0.1f + (c.size.y - 0.15f) * 0.5f, c.center.z), new Vector3(c.size.x - 0.04f, Mathf.Max(0.05f, c.size.y - 0.15f), c.size.z - 0.04f));
            foreach (Collider col in Physics.OverlapBox(probe.center, probe.extents, Quaternion.identity, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore))
                if (col.transform.IsChildOf(level) && !col.transform.IsChildOf(level.Find("Rooms") ?? level)) return true;
            foreach (Placed o in inside)
            {
                if (o == self || !o.row.solid || o.row.stock || o.row.role == "interior_shell") continue;
                Bounds ob = PieceBounds(o.go);
                ob.Expand(-0.04f);
                if (ob.Intersects(probe)) return true;
            }

            return false;
        }

        // Plan distance from a box to a segment (0 when they cross).
        static float PlanDistance(Bounds b, Vector2 a, Vector2 c)
        {
            var rect = Rect.MinMaxRect(b.min.x, b.min.z, b.max.x, b.max.z);
            float best = float.MaxValue;
            for (int i = 0; i <= 20; i++)
            {
                Vector2 p = Vector2.Lerp(a, c, i / 20f);
                if (rect.Contains(p)) return 0f;
                float dx = Mathf.Max(rect.xMin - p.x, 0f, p.x - rect.xMax), dz = Mathf.Max(rect.yMin - p.y, 0f, p.y - rect.yMax);
                best = Mathf.Min(best, Mathf.Sqrt(dx * dx + dz * dz));
            }

            return best;
        }

        // ---------------------------------------------------------------- interior lights
        // The three batches write their lights differently; one reader: type|kind, position, colour, intensity |
        // unity_intensity | intensity_lm (lumen / 150), range | range_m, spot_angle | spot_angle_deg, rotation_euler_unity |
        // direction "down" (a spot points down by default), day | on_by_day (default on), night | on_at_night (default off).
        public const float LumenPerUnit = 150f;
        public const float ExitSignIntensity = 0.15f, ExitSignRange = 0.8f;

        static void Lights(Transform root, InteriorResult result, List<string> report, List<string> problems)
        {
            Transform group = root.Find("InteriorLights") ?? LevelKit.Group("InteriorLights", root);
            int day = 0, night = 0, both = 0;
            foreach (Zone z in Zones.Where(q => q.interior))
            {
                string path = PlacementPath(z);
                if (!File.Exists(path)) continue;
                L1Json doc = L1Json.Parse(File.ReadAllText(path));
                if (!doc.Has("lights")) continue;
                int k = 0;
                foreach (L1Json l in doc["lights"].Items)
                {
                    string name = l.Get("name").Str(null) ?? $"{l.Get("model").Str("light")}#{k}";
                    k++;
                    string type = l.Get("type").Str(null) ?? l.Get("kind").Str("point");
                    var light = new GameObject($"{z.name} {name}").AddComponent<Light>();
                    light.transform.SetParent(group, false);
                    light.transform.position = l["position"].V3;
                    light.type = type == "spot" ? LightType.Spot : LightType.Point;
                    light.color = ColorUtility.TryParseHtmlString(l.Get("colour").Str("#FFF1DC"), out Color c) ? c : Color.white;
                    float intensity = l.Num("intensity", l.Num("unity_intensity", -1f));
                    if (intensity < 0f) intensity = l.Num("intensity_lm", 300f) / LumenPerUnit;
                    light.intensity = intensity;
                    light.range = l.Num("range", l.Num("range_m", 4f));
                    if (light.type == LightType.Spot)
                    {
                        light.spotAngle = l.Num("spot_angle", l.Num("spot_angle_deg", 60f));
                        light.innerSpotAngle = l.Num("inner_spot_angle", light.spotAngle * 0.66f);
                        light.transform.rotation = l.Has("rotation_euler_unity") ? Quaternion.Euler(l["rotation_euler_unity"].V3) : Quaternion.Euler(90f, 0f, 0f);
                    }

                    light.shadows = LightShadows.None;
                    light.lightmapBakeType = LightmapBakeType.Realtime;
                    // An exit sign glows; it does not light the room: a faint local glow at most.
                    if (name.IndexOf("Exit", StringComparison.OrdinalIgnoreCase) >= 0 || light.color.g > 1.4f * Mathf.Max(light.color.r, 0.01f))
                    {
                        light.intensity = Mathf.Min(light.intensity, ExitSignIntensity);
                        light.range = Mathf.Min(light.range, ExitSignRange);
                    }
                    bool on = Flag(l, "day", Flag(l, "on_by_day", true));
                    bool atNight = Flag(l, "night", Flag(l, "on_at_night", false));
                    if (on && atNight) { result.both.Add(light); both++; }
                    else if (atNight) { result.night.Add(light); night++; }
                    else if (on) { result.day.Add(light); day++; }
                    else problems.Add($"Interior light {name} ({z.batch}) is on neither by day nor at night");
                }
            }

            report.Add($"interior lights: {day} day only, {night} night only, {both} day and night");
        }

        static bool Flag(L1Json l, string key, bool fallback) => l.Has(key) && l[key].Value is bool b ? b : fallback;

        // ---------------------------------------------------------------- the interior at night
        // One local post volume over the jeweller (its outer outline, all storeys): at night the inside is darker than the
        // street by InteriorNightExposure, so what the security downlight, the displays and the street light through the
        // windows show is what the player has. L1ArtLighting sets its weight by the state (0 by day). On the player layer,
        // which every gameplay query leaves out; the cameras' volume mask takes that layer (CameraRig).
        static Volume InteriorVolume(Transform root, Transform level)
        {
            Transform old = root.Find("InteriorVolume");
            if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
            var go = new GameObject("InteriorVolume") { layer = PlayerFactory.PlayerLayer };
            go.transform.SetParent(root, false);
            Bounds b = default;
            bool first = true;
            foreach (RoomVolume v in level.GetComponentsInChildren<RoomVolume>(true))
            {
                if (v.access == ZoneAccess.Public && v.roomName != "Showroom") continue;
                if (v.roomName == "Fire Escape") continue;
                if (first) { b = v.bounds; first = false; }
                else b.Encapsulate(v.bounds);
            }

            go.transform.position = b.center;
            var box = go.AddComponent<BoxCollider>();
            box.isTrigger = true;
            box.size = b.size;
            var volume = go.AddComponent<Volume>();
            volume.isGlobal = false;
            volume.priority = 5f;
            volume.blendDistance = 0.4f;
            volume.weight = 0f;
            string path = "Assets/_Project/Lighting/Profiles/VP_L1_InteriorNight.asset";
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(path);
            if (profile == null)
            {
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, path);
            }

            if (!profile.TryGet(out ColorAdjustments adjust))
            {
                adjust = profile.Add<ColorAdjustments>(true);
                AssetDatabase.AddObjectToAsset(adjust, profile);
            }

            adjust.postExposure.overrideState = true;
            adjust.postExposure.value = InteriorNightExposure;
            EditorUtility.SetDirty(profile);
            volume.sharedProfile = profile;
            return volume;
        }
    }
}
