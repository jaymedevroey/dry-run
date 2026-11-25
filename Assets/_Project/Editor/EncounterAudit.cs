using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using DryRun.Heist;
using DryRun.Level;
using UnityEditor;
using UnityEngine;
using UnityEngine.AI;
using static DryRun.EditorTools.LevelKit;

namespace DryRun.EditorTools
{
    // Plays the security layout on paper: guard route, loot reach, camera coverage and cover.
    // Failures join the build's problem list; the full report goes to Builds/encounter.txt.
    public static class EncounterAudit
    {
        public sealed class Doorway
        {
            public string name, from, to;
            public Vector3 center, across;

            // Anyone passing stands on both approaches and in the opening itself.
            public IEnumerable<Vector3> Stands()
            {
                yield return center;
                yield return center - across * 0.5f;
                yield return center + across * 0.5f;
            }
        }

        public sealed class Link
        {
            public string name, from, to;
        }

        const int PlayerLayer = DryRun.Player.PlayerFactory.PlayerLayer;
        const float Reach = 2.5f;
        const float EyeHeight = 1.65f;
        const float Standing = 0.95f;
        const float Crouched = 0.55f;
        const float CoverHeight = 1.2f;
        const float WaypointClearance = 0.5f;
        const float Cell = 0.25f;
        const int Phases = 72;
        const int MinHiddenCells = 6;
        const string Start = "Street";
        const string Showroom = "Showroom";

        public static void Run(NavMeshData data, Transform level, List<Doorway> doorways, List<Link> links,
            Func<Vector3, string> roomOf, Vector3 spawn, Vector3[] route, List<string> problems)
        {
            System.Threading.Thread.CurrentThread.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
            Physics.SyncTransforms();
            var report = new List<string>();
            NavMeshDataInstance instance = NavMesh.AddNavMeshData(data);
            try
            {
                if (!Physics.Raycast(V(5f, 2f, 3.4f), Vector3.down, 3f, Sight.Mask))
                {
                    problems.Add("Encounter audit: physics queries find nothing in the edit-mode scene");
                    return;
                }

                NavMesh.SamplePosition(spawn, out NavMeshHit start, 1f, NavMesh.AllAreas);
                var cameras = level.Find("Security").GetComponentsInChildren<SecurityCamera>();
                var loot = level.Find("Loot").GetComponentsInChildren<Loot>();

                AuditRoute(route, start.position, report, problems);
                var lootRooms = AuditLoot(loot, start.position, roomOf, report, problems);
                AuditPickups(level, start.position, roomOf, report, problems);
                var permanent = AuditCameras(cameras, doorways, report, problems);
                AuditAccess(doorways, links, permanent, lootRooms, report, problems);
                AuditCover(level.Find("Ground/Props"), cameras, roomOf, start.position, report, problems);
            }
            finally
            {
                instance.Remove();
            }

            Directory.CreateDirectory("Builds");
            File.WriteAllLines("Builds/encounter.txt", report);
        }

        static void AuditRoute(Vector3[] route, Vector3 start, List<string> report, List<string> problems)
        {
            report.Add("GUARD ROUTE");
            var path = new NavMeshPath();
            float total = 0f;
            for (int i = 0; i < route.Length; i++)
            {
                Vector3 point = route[i];
                bool onMesh = NavMesh.SamplePosition(point, out NavMeshHit hit, 0.3f, NavMesh.AllAreas);
                string nearest = "free";
                Collider[] near = Physics.OverlapCapsule(point + Vector3.up * 0.95f, point + Vector3.up * 1.5f,
                    WaypointClearance, Sight.Mask, QueryTriggerInteraction.Ignore);
                if (near.Length > 0)
                {
                    nearest = near[0].name;
                    problems.Add($"Guard waypoint {i} at {point} is within {WaypointClearance} m of {near[0].name}");
                }

                Vector3 next = route[(i + 1) % route.Length];
                float leg = 0f;
                if (onMesh && NavMesh.CalculatePath(hit.position, next, NavMesh.AllAreas, path) &&
                    path.status == NavMeshPathStatus.PathComplete)
                    for (int c = 1; c < path.corners.Length; c++) leg += Vector3.Distance(path.corners[c - 1], path.corners[c]);
                else problems.Add($"Guard leg {i} to {(i + 1) % route.Length} has no complete path");

                total += leg;
                report.Add($"  wp{i} {Fmt(point)} onMesh={onMesh} clearance={nearest} leg={leg:0.0} m");
            }

            report.Add($"  loop {total:0.0} m, {total / 1.4f:0} s walking plus dwell");
            report.Add("");
        }

        static Dictionary<Loot, string> AuditLoot(Loot[] loot, Vector3 start, Func<Vector3, string> roomOf,
            List<string> report, List<string> problems)
        {
            report.Add($"LOOT (reach {Reach} m from eye {EyeHeight} m)");
            var rooms = new Dictionary<Loot, string>();
            var path = new NavMeshPath();
            foreach (Loot item in loot)
            {
                Collider body = item.GetComponent<Collider>();
                string room = roomOf(body.bounds.center);
                rooms[item] = room;
                CheckReach("Loot", item.label, item.value > 0 ? HeistState.Money(item.value) : "", body, start, room, path, report, problems);
            }

            report.Add("");
            return rooms;
        }

        // Supported by something solid, and a walkable point within reach with a clear line from the eye.
        static void CheckReach(string kind, string label, string extra, Collider body, Vector3 start, string room,
            NavMeshPath path, List<string> report, List<string> problems)
        {
            Bounds b = body.bounds;
            Vector3 under = V(b.center.x, b.min.y - 0.02f, b.center.z);
            bool supported = Physics.CheckBox(under, V(b.extents.x * 0.8f, 0.03f, b.extents.z * 0.8f), Quaternion.identity,
                Sight.Mask, QueryTriggerInteraction.Ignore);
            if (!supported) problems.Add($"{kind} {label} in {room} at {Fmt(b.center)} floats: nothing under it");

            int standable = 0;
            float best = float.MaxValue;
            Vector3 bestPoint = default;
            for (float dx = -Reach; dx <= Reach; dx += 0.2f)
            for (float dz = -Reach; dz <= Reach; dz += 0.2f)
            {
                var want = V(b.center.x + dx, b.center.y < -1f ? -2.6f : 0f, b.center.z + dz);
                if (!NavMesh.SamplePosition(want, out NavMeshHit hit, 0.3f, NavMesh.AllAreas)) continue;
                if (new Vector2(hit.position.x - want.x, hit.position.z - want.z).magnitude > 0.05f) continue;

                Vector3 eye = hit.position + Vector3.up * EyeHeight;
                Vector3 target = body.ClosestPoint(eye);
                float distance = Vector3.Distance(eye, target);
                if (distance > Reach) continue;
                if (!Physics.Raycast(eye, (target - eye).normalized, out RaycastHit ray, Reach, Sight.Mask,
                        QueryTriggerInteraction.Collide) || ray.collider != body) continue;

                standable++;
                if (distance < best)
                {
                    best = distance;
                    bestPoint = hit.position;
                }
            }

            bool reachable = standable > 0 && NavMesh.CalculatePath(start, bestPoint, NavMesh.AllAreas, path) &&
                path.status == NavMeshPathStatus.PathComplete;
            if (!reachable) problems.Add($"{kind} {label} in {room} at {Fmt(b.center)} cannot be reached: no walkable NavMesh point within {Reach} m with a clear line");
            report.Add($"  {label}{(extra.Length > 0 ? " " + extra : "")} in {room} at {Fmt(b.center)}: supported={supported} standingPoints={standable} closest={(standable > 0 ? best.ToString("0.00") : "n/a")} m");
        }

        // Key cards, the code note, the safe and the guard's belt card: reachable, supported, set up to be found.
        static void AuditPickups(Transform level, Vector3 start, Func<Vector3, string> roomOf,
            List<string> report, List<string> problems)
        {
            report.Add($"PICKUPS AND LOCKS (reach {Reach} m from eye {EyeHeight} m)");
            var path = new NavMeshPath();
            foreach (KeyCard card in level.GetComponentsInChildren<KeyCard>())
            {
                Collider body = card.GetComponent<Collider>();
                if (body == null) { problems.Add($"Key card {card.name} has no collider"); continue; }
                CheckReach("Key card", $"{card.name} (level {card.level})", "", body, start, roomOf(body.bounds.center), path, report, problems);
            }

            foreach (SafeCodeNote note in level.GetComponentsInChildren<SafeCodeNote>())
            {
                Collider body = note.GetComponent<Collider>();
                if (body == null) { problems.Add($"Safe code note {note.name} has no collider"); continue; }
                CheckReach("Safe code note", note.name, "", body, start, roomOf(body.bounds.center), path, report, problems);
            }

            var safes = level.GetComponentsInChildren<Safe>();
            if (safes.Length == 0) problems.Add("No safe in the level");
            foreach (Safe safe in safes)
            {
                Lock safeLock = safe.GetComponent<Lock>();
                Collider body = safe.GetComponent<Collider>();
                if (safeLock == null || safeLock.tier != 3) problems.Add($"Safe {safe.name} needs a tier 3 lock");
                if (body == null) { problems.Add($"Safe {safe.name} has no collider"); continue; }
                CheckReach("Safe", safe.name, "(front)", body, start, roomOf(body.bounds.center), path, report, problems);

                if (safe.contents == null || safe.contents.Length == 0) problems.Add($"Safe {safe.name} holds nothing");
                else
                    foreach (GameObject item in safe.contents)
                    {
                        if (item.GetComponent<Loot>() == null) problems.Add($"Safe content {item.name} is not loot");
                        Collider itemBody = item.GetComponent<Collider>();
                        if (itemBody == null) continue;
                        string room = roomOf(itemBody.bounds.center);
                        if (room != roomOf(body.bounds.center)) problems.Add($"Safe content {item.name} is in {room}, not in the safe's room");
                        if (Vector3.Distance(itemBody.bounds.center, body.bounds.center) > 1.5f)
                            problems.Add($"Safe content {item.name} lies {Vector3.Distance(itemBody.bounds.center, body.bounds.center):0.0} m from the safe; it must read as part of it");
                    }

                report.Add($"  {safe.name}: tier {(safeLock != null ? safeLock.tier : 0)}, {safe.contents.Length} items inside, active until opened at runtime");
            }

            foreach (Pickpocket belt in level.GetComponentsInChildren<Pickpocket>())
            {
                Collider trigger = belt.GetComponent<Collider>();
                bool ok = trigger != null && trigger.isTrigger && belt.gameObject.layer == 0 && belt.owner != null &&
                    belt.transform.IsChildOf(belt.owner) && belt.owner.gameObject.layer == PlayerLayer &&
                    belt.owner.GetComponent<Guard>() != null;
                if (!ok) problems.Add($"Pickpocket {belt.name}: needs a trigger collider on the Default layer, a guard owner on the player layer, and to be his child");
                else
                {
                    float height = belt.transform.position.y - belt.owner.position.y;
                    report.Add($"  {belt.name}: level {belt.level} card on {belt.owner.name}, trigger r {((SphereCollider)trigger).radius:0.00} m at belt height {height:0.00} m, behind the guard");
                    if (height < 0.8f || height > 1.2f) problems.Add($"Pickpocket {belt.name} at {height:0.00} m is not at belt height");
                }
            }

            foreach (Lock padlock in level.GetComponentsInChildren<Lock>())
                report.Add($"  lock {padlock.name}: {(padlock.glazing ? "glazing" : "tier " + padlock.tier)}, keyLevel {padlock.keyLevel}");
            report.Add("");
        }

        // Standing chest and eye points in the doorway centre, tested against the cone at every phase of the sweep.
        static Dictionary<string, string> AuditCameras(SecurityCamera[] cameras, List<Doorway> doorways,
            List<string> report, List<string> problems)
        {
            var permanent = new Dictionary<string, string>();
            report.Add("CAMERAS (doorway centre and 0.5 m either side, standing; swept = covered for part of the cycle)");
            foreach (SecurityCamera cam in cameras)
            {
                Vector3 eye = cam.head.position;
                report.Add($"  {cam.name} at {Fmt(eye)} yaw {cam.baseYaw} +-{cam.sweep} pitch {cam.pitch} fov {cam.fov} range {cam.range}");
                if (Physics.CheckSphere(eye, 0.1f, Sight.Mask, QueryTriggerInteraction.Ignore))
                    problems.Add($"{cam.name} is inside geometry");

                foreach (float s in new[] { -1f, -0.5f, 0f, 0.5f, 1f })
                {
                    Vector3 axis = Quaternion.Euler(cam.pitch, cam.baseYaw + s * cam.sweep, 0f) * Vector3.forward;
                    if (Physics.Raycast(eye, axis, out RaycastHit block, 1.2f, Sight.Mask, QueryTriggerInteraction.Ignore))
                        problems.Add($"{cam.name} beam is blocked by {block.collider.name} {block.distance:0.00} m out at sweep {s}");
                }

                foreach (Doorway door in doorways)
                {
                    int covered = 0;
                    for (int p = 0; p < Phases; p++)
                    {
                        Vector3 forward = Quaternion.Euler(cam.pitch, cam.baseYaw + Mathf.Sin(p * 2f * Mathf.PI / Phases) * cam.sweep, 0f) * Vector3.forward;
                        foreach (Vector3 stand in door.Stands())
                            if (Sees(eye, forward, cam.fov, cam.range, stand + Vector3.up * Standing, stand + Vector3.up * EyeHeight, null))
                            {
                                covered++;
                                break;
                            }
                    }

                    if (covered == 0) { report.Add($"    {door.name}: never covered"); continue; }
                    if (covered == Phases)
                    {
                        report.Add($"    {door.name}: PERMANENTLY covered");
                        permanent[door.name] = cam.name;
                    }
                    else report.Add($"    {door.name}: swept, covered {100 * covered / Phases}% of the cycle");
                }
            }

            report.Add("");
            return permanent;
        }

        // Every room with loot must stay enterable without crossing a doorway a camera covers at every sweep angle.
        static void AuditAccess(List<Doorway> doorways, List<Link> links, Dictionary<string, string> permanent,
            Dictionary<Loot, string> lootRooms, List<string> report, List<string> problems)
        {
            var targets = new SortedSet<string>(lootRooms.Values);
            report.Add("ACCESS (loot rooms: " + string.Join(", ", targets) + ")");

            foreach (Doorway door in doorways)
            {
                var cut = Reachable(doorways, links, door.name);
                var lost = new List<string>();
                foreach (string room in targets) if (!cut.Contains(room)) lost.Add(room);
                if (lost.Count > 0) report.Add($"  chokepoint {door.name}: only way to {string.Join(", ", lost)}{(permanent.ContainsKey(door.name) ? " (PERMANENTLY covered)" : "")}");
            }

            var open = Reachable(doorways, links, null, permanent);
            foreach (string room in targets)
                if (!open.Contains(room))
                    problems.Add($"{room} holds loot but every way in crosses a doorway covered at every sweep angle ({string.Join(", ", permanent.Keys)})");
            report.Add("");
        }

        static HashSet<string> Reachable(List<Doorway> doorways, List<Link> links, string skip,
            Dictionary<string, string> blocked = null)
        {
            var seen = new HashSet<string> { Start };
            var queue = new Queue<string>();
            queue.Enqueue(Start);
            while (queue.Count > 0)
            {
                string room = queue.Dequeue();
                foreach (Doorway d in doorways)
                {
                    if (d.name == skip || (blocked != null && blocked.ContainsKey(d.name))) continue;
                    if (d.from == room && seen.Add(d.to)) queue.Enqueue(d.to);
                    else if (d.to == room && seen.Add(d.from)) queue.Enqueue(d.from);
                }

                foreach (Link l in links)
                {
                    if (l.name == skip) continue;
                    if (l.from == room && seen.Add(l.to)) queue.Enqueue(l.to);
                    else if (l.to == room && seen.Add(l.from)) queue.Enqueue(l.from);
                }
            }

            return seen;
        }

        static void AuditCover(Transform props, SecurityCamera[] cameras, Func<Vector3, string> roomOf, Vector3 start,
            List<string> report, List<string> problems)
        {
            report.Add($"COVER (props on the floor, >= {CoverHeight} m; crouched chest {Crouched} m, eye {Standing} m)");
            var cover = new List<Collider>();
            foreach (Collider c in props.GetComponentsInChildren<Collider>())
                if (c.bounds.size.y >= CoverHeight && c.bounds.min.y < 0.3f) cover.Add(c);

            foreach (string room in new[] { Showroom, "Corridor", "Workshop" })
            {
                var names = new List<string>();
                foreach (Collider c in cover)
                    if (roomOf(c.bounds.center) == room && !names.Contains($"{Label(c)} {Top(c):0.0} m")) names.Add($"{Label(c)} {Top(c):0.0} m");
                report.Add($"  {room}: {(names.Count > 0 ? string.Join(", ", names) : "none")}");
            }

            SecurityCamera watcher = null;
            foreach (SecurityCamera cam in cameras)
                if (roomOf(cam.head.position) == Showroom) watcher = cam;
            if (watcher == null) { problems.Add("No camera watches the showroom"); return; }

            var cells = new List<Vector3>();
            for (float x = 0.3f; x < 9.8f; x += Cell)
            for (float z = 0.3f; z < 6.9f; z += Cell)
                if (NavMesh.SamplePosition(V(x, 0f, z), out NavMeshHit hit, 0.1f, NavMesh.AllAreas) &&
                    new Vector2(hit.position.x - x, hit.position.z - z).magnitude < 0.02f) cells.Add(hit.position);

            int pieces = 0;
            foreach (Collider c in cover)
            {
                if (roomOf(c.bounds.center) != Showroom) continue;
                int hidden = 0;
                foreach (Vector3 cell in cells)
                    if (HiddenBy(c, watcher, cell)) hidden++;
                report.Add($"  {Label(c)} hides {hidden} showroom cells ({hidden * Cell * Cell:0.0} m2) from {watcher.name} at some sweep angle");
                if (hidden >= MinHiddenCells) pieces++;
            }

            report.Add($"  showroom cover pieces that break the camera's line of sight: {pieces}");
            if (pieces < 2) problems.Add($"Showroom has {pieces} cover pieces that hide a crouched player from {watcher.name}; need 2");

            var path = new NavMeshPath();
            NavMesh.CalculatePath(V(5f, 0f, 0.6f), V(4.4f, 0f, 6.5f), NavMesh.AllAreas, path);
            report.Add("  route front door to staff door: " + (path.status == NavMeshPathStatus.PathComplete ? string.Join(" > ", Array.ConvertAll(path.corners, Fmt)) : path.status.ToString()));
            report.Add("");
        }

        static string Label(Collider c) => c.transform.parent.name == "Props" ? c.name : c.transform.parent.name;

        static float Top(Collider c) => c.bounds.max.y;

        static bool HiddenBy(Collider cover, SecurityCamera cam, Vector3 cell)
        {
            Vector3 eye = cam.head.position;
            Vector3 chest = cell + Vector3.up * Crouched;
            Vector3 head = cell + Vector3.up * Standing;
            for (int p = 0; p < 24; p++)
            {
                Vector3 forward = Quaternion.Euler(cam.pitch, cam.baseYaw + Mathf.Sin(p * 2f * Mathf.PI / 24f) * cam.sweep, 0f) * Vector3.forward;
                if (Sees(eye, forward, cam.fov, cam.range, chest, head, null)) continue;
                if (Sees(eye, forward, cam.fov, cam.range, chest, head, cover)) return true;
            }

            return false;
        }

        // Same rule as Sight.CanSee: range to the chest, cone and line of sight to the chest or the head.
        // Door leaves are ignored (someone in the doorway has opened it); `ignore` drops one prop to see what it hides.
        static bool Sees(Vector3 eye, Vector3 forward, float fov, float range, Vector3 chest, Vector3 head,
            Collider ignore)
        {
            if (Vector3.Distance(eye, chest) > range) return false;
            return Visible(eye, forward, fov, chest, ignore) || Visible(eye, forward, fov, head, ignore);
        }

        static bool Visible(Vector3 eye, Vector3 forward, float fov, Vector3 point, Collider ignore)
        {
            if (Vector3.Angle(forward, point - eye) > fov * 0.5f) return false;
            Vector3 d = point - eye;
            foreach (RaycastHit hit in Physics.RaycastAll(eye, d.normalized, d.magnitude, Sight.Mask, QueryTriggerInteraction.Ignore))
                if (hit.collider != ignore && hit.collider.GetComponentInParent<Door>() == null) return false;
            return true;
        }

        static string Fmt(Vector3 v) => $"({v.x:0.00}, {v.y:0.00}, {v.z:0.00})";
    }
}
