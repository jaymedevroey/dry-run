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

        // One stop of a day person's routine, with the room the level data says it is in.
        public sealed class Post
        {
            public string person, room;
            public Civilian.Role role;
            public Vector3 position;
            public float facing, seconds;
        }

        // How a scouting player can come to see something by day.
        public enum Access { Legitimate, LegitimateOpenDoor, TrespassStaff, TrespassSecure, None }

        // A point the observability audit checks: what has to be seen (focus, within range), and for locks the point
        // whose facts are read from 2.5 m. The intel package's IntelSubjects are checked against this list at integration.
        public sealed class AuditPoint
        {
            public string name, kind;
            public Vector3 focus;
            public float range;
            public Collider own;
            public bool mustBeLegitimate;
            public bool hasRead;
            public Vector3 readFocus;
            public Collider readOwn;
        }

        public sealed class Observed
        {
            public AuditPoint point;
            public Access seen = Access.None, read = Access.None;
            public Vector3 seenFrom, readFrom;
            public string seenRoom, readRoom, seenThrough;
            public float seenDistance, readDistance;
            public int publicStands;
        }

        // The result of the last observability audit (filled by Run).
        public static readonly List<Observed> Observability = new List<Observed>();

        public const float SubjectRange = 12f;     // IntelSubject.range default
        public const float CloseRange = 2.5f;      // IntelSubject closeOnly
        public const float StaffWalkSpeed = 1.4f;  // assumed for routine timings (Guard.patrolSpeed); civilians own the real value
        const float PeopleEye = 1.6f;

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
            Func<Vector3, string> roomOf, Vector3 spawn, Vector3[] route, List<Post> posts, List<string> problems)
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
                AuditRouteAgainstArmedDoors(level, route, report, problems);
                var lootRooms = AuditLoot(loot, start.position, roomOf, report, problems);
                AuditPickups(level, start.position, roomOf, report, problems);
                var permanent = AuditCameras(cameras, doorways, report, problems);
                AuditAccess(doorways, links, permanent, lootRooms, report, problems);
                AuditCover(level.Find("Ground/Props"), cameras, roomOf, start.position, report, problems);

                RoomVolume[] volumes = level.Find("Rooms").GetComponentsInChildren<RoomVolume>();
                HashSet<string> crossed = AuditPeople(posts, doorways, roomOf, report, problems);
                HashSet<string> openable = DayOpenable(level, crossed);
                AuditSightlines(posts, cameras, report);
                List<Stand> stands = Stands(volumes);
                AuditObservability(SecurityPoints(level), stands, level, openable, report, problems);
                AuditVantage(SecurityPoints(level), level, openable, report);
                AuditGlassSightlines(level, cameras, spawn, report, problems);
                problems.AddRange(EscapeAudit.Run(level, report));
            }
            finally
            {
                instance.Remove();
            }

            Directory.CreateDirectory("Builds");
            File.WriteAllLines("Builds/encounter.txt", report);
        }

        // M6-L1 proof: the same audit on L1 (L1Builder, after the bake), from its own doorway and link tables. The parts
        // that read the Jeweller's own props or coordinates (cover in the shop, the tailgate points, the day people's
        // sightlines and vantages, the glass sightlines from the Jeweller's spawn, the escape pass) are left out; the
        // guard's route against armed doors, loot and pickup reach, camera coverage of every doorway with its access
        // check (no room with loot behind a doorway covered at every sweep angle) and the observability of every
        // security asset from stand points on the NavMesh run as they do for the Jeweller.
        public static void RunL1(NavMeshData data, Transform level, List<Doorway> doorways, List<Link> links,
            Func<Vector3, string> roomOf, Vector3 spawn, Vector3[] route, Rect area, float[] floors, string reportPath, List<string> problems)
        {
            System.Threading.Thread.CurrentThread.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
            Physics.SyncTransforms();
            var report = new List<string> { "L1 ENCOUNTER AUDIT (EncounterAudit.RunL1)", "" };
            NavMeshDataInstance instance = NavMesh.AddNavMeshData(data);
            try
            {
                NavMesh.SamplePosition(spawn, out NavMeshHit start, 1f, NavMesh.AllAreas);
                var cameras = level.Find("Security").GetComponentsInChildren<SecurityCamera>(true);
                var loot = level.Find("Loot").GetComponentsInChildren<Loot>(true);

                AuditRoute(route, start.position, report, problems);
                AuditRouteAgainstArmedDoors(level, route, report, problems);
                var lootRooms = AuditLoot(loot, start.position, roomOf, report, problems);
                AuditPickups(level, start.position, roomOf, report, problems);
                var permanent = AuditCameras(cameras, doorways, report, problems);
                AuditAccess(doorways, links, permanent, lootRooms, report, problems);

                RoomVolume[] volumes = level.Find("Rooms").GetComponentsInChildren<RoomVolume>(true);
                HashSet<string> openable = DayOpenable(level, new HashSet<string>());
                var stands = new List<Stand>();
                var seen = new HashSet<Vector3Int>();
                foreach (float y in floors)
                    for (float x = area.xMin; x <= area.xMax; x += Cell)
                    for (float z = area.yMin; z <= area.yMax; z += Cell)
                    {
                        if (!NavMesh.SamplePosition(V(x, y, z), out NavMeshHit hit, 0.3f, NavMesh.AllAreas)) continue;
                        if (new Vector2(hit.position.x - x, hit.position.z - z).magnitude > 0.05f || Mathf.Abs(hit.position.y - y) > 0.35f) continue;
                        var key = new Vector3Int(Mathf.RoundToInt(hit.position.x * 8f), Mathf.RoundToInt(hit.position.y * 4f), Mathf.RoundToInt(hit.position.z * 8f));
                        if (!seen.Add(key)) continue;
                        string room = RoomOfVolumes(volumes, hit.position, out ZoneAccess access);
                        if (room == null || InClosedDoor(hit.position)) continue;
                        stands.Add(new Stand { feet = hit.position, room = room, access = access });
                    }

                // SecurityPoints puts the rota's focus 1 cm in front of a board that faces -z (the Jeweller's); L1's board
                // hangs on the staff room's east wall, so its focus is moved 1 cm towards the room instead.
                List<AuditPoint> points = SecurityPoints(level);
                foreach (AuditPoint point in points)
                {
                    if (point.kind != "rota") continue;
                    foreach (IntelSubject note in level.GetComponentsInChildren<IntelSubject>(true))
                    {
                        if (note.kind != IntelKind.Note || note.name != "Rota") continue;
                        Vector3 middle = note.Focus;
                        foreach (RoomVolume v in volumes)
                            if (v.bounds.Contains(note.Focus)) { middle = v.bounds.center; break; }
                        Vector3 towards = new Vector3(middle.x - note.Focus.x, 0f, middle.z - note.Focus.z).normalized;
                        point.focus = note.Focus + towards * 0.01f;
                    }
                }

                AuditObservability(points, stands, level, openable, report, problems);
            }
            finally
            {
                instance.Remove();
            }

            Directory.CreateDirectory(Path.GetDirectoryName(reportPath));
            File.WriteAllLines(reportPath, report);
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

        // M4: the night guard must never open a perimeter door that is on a set zone (Z1 to Z4): he would trip the
        // alarm himself. His legs are walked on the NavMesh, which runs through doors, so every door a leg passes is one
        // he opens.
        static void AuditRouteAgainstArmedDoors(Transform level, Vector3[] route, List<string> report, List<string> problems)
        {
            var armed = new Dictionary<string, string>();
            foreach (Sensor sensor in level.GetComponentsInChildren<Sensor>(true))
                if (sensor.kind == SensorKind.Contact && sensor.door != null) armed[sensor.door.name] = sensor.zone;
            report.Add("GUARD ROUTE AND ARMED DOORS (contact zones: " + string.Join(", ", System.Linq.Enumerable.Select(armed, kv => $"{kv.Key} {kv.Value}")) + ")");
            for (int i = 0; i < route.Length; i++)
            {
                List<string> doors = EscapeAudit.DoorsOnWalk(level, route[i], route[(i + 1) % route.Length]);
                if (doors == null) continue;
                report.Add($"  leg {i} to {(i + 1) % route.Length}: {(doors.Count > 0 ? string.Join(", ", doors) : "no door")}");
                foreach (string door in doors)
                    if (armed.TryGetValue(door, out string zone))
                        problems.Add($"Guard leg {i} opens the {door}, which is on alarm zone {zone}");
            }

            // RestorePower: from any waypoint to the fuse box.
            HeistState state = level.GetComponentInChildren<HeistState>(true);
            for (int i = 0; state != null && i < route.Length; i++)
            {
                List<string> doors = EscapeAudit.DoorsOnWalk(level, route[i], state.fuseBoxStand);
                if (doors == null) { problems.Add($"Guard: no walk from waypoint {i} to the fuse box"); continue; }
                report.Add($"  waypoint {i} to the fuse box: {(doors.Count > 0 ? string.Join(", ", doors) : "no door")}");
                foreach (string door in doors)
                    if (armed.TryGetValue(door, out string zone))
                        problems.Add($"Guard: the walk from waypoint {i} to the fuse box opens the {door}, on alarm zone {zone}");
            }

            report.Add("");
        }

        static Dictionary<Loot, string> AuditLoot(Loot[] loot, Vector3 start, Func<Vector3, string> roomOf,
            List<string> report, List<string> problems)
        {
            report.Add($"LOOT (reach {Reach} m from eye {EyeHeight} m)");
            var rooms = new Dictionary<Loot, string>();
            var path = new NavMeshPath();
            // What lies in a safe is met with the safe open (batch 05: the trays on its middle shelf, behind its door).
            SafeDoor[] safes = UnityEngine.Object.FindObjectsByType<SafeDoor>(FindObjectsInactive.Include);
            foreach (SafeDoor safe in safes) safe.SetColliders(true);
            Physics.SyncTransforms();
            try
            {
                foreach (Loot item in loot)
                {
                    Collider body = item.GetComponent<Collider>();
                    string room = roomOf(body.bounds.center);
                    rooms[item] = room;
                    CheckReach("Loot", item.label, item.value > 0 ? HeistState.Money(item.value) : "", body, start, room, path, report, problems);
                }
            }
            finally
            {
                foreach (SafeDoor safe in safes) safe.SetColliders(false);
                Physics.SyncTransforms();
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
                // The floor under it: the basement, the ground floor, or (L1) the first floor at 3.2 m.
                var want = V(b.center.x + dx, b.center.y < -1f ? -2.6f : b.center.y > 3.4f ? 3.2f : 0f, b.center.z + dz);
                if (!NavMesh.SamplePosition(want, out NavMeshHit hit, 0.3f, NavMesh.AllAreas)) continue;
                if (new Vector2(hit.position.x - want.x, hit.position.z - want.z).magnitude > 0.05f) continue;

                Vector3 eye = hit.position + Vector3.up * EyeHeight;
                Vector3 target = body.ClosestPoint(eye);
                float distance = Vector3.Distance(eye, target);
                if (distance > Reach) continue;
                // A door in the way (a showcase door) is one the player opens: the first thing that is no door must be it.
                if (FirstSolid(eye, (target - eye).normalized, Reach) != body) continue;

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

        static Collider FirstSolid(Vector3 from, Vector3 direction, float distance)
        {
            RaycastHit[] hits = Physics.RaycastAll(from, direction, distance, Sight.Mask, QueryTriggerInteraction.Collide);
            Array.Sort(hits, (p, q) => p.distance.CompareTo(q.distance));
            foreach (RaycastHit hit in hits)
                if (hit.collider.GetComponentInParent<Door>() == null) return hit.collider;
            return null;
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

        // The watchers' own mask (Sight.WatcherMask): glass does not block a camera's or a person's eye.
        static bool Visible(Vector3 eye, Vector3 forward, float fov, Vector3 point, Collider ignore)
        {
            if (Vector3.Angle(forward, point - eye) > fov * 0.5f) return false;
            Vector3 d = point - eye;
            foreach (RaycastHit hit in Physics.RaycastAll(eye, d.normalized, d.magnitude, Sight.WatcherMask, QueryTriggerInteraction.Ignore))
                if (hit.collider != ignore && hit.collider.GetComponentInParent<Door>() == null) return false;
            return true;
        }


        // ---------------------------------------------------------------------------------------------------------
        // Day pass (M3.08)

        static string RoomOfVolumes(RoomVolume[] volumes, Vector3 feet, out ZoneAccess access)
        {
            Vector3 point = feet + Vector3.up * 0.5f;
            foreach (RoomVolume v in volumes)
                if (v.bounds.Contains(point))
                {
                    access = v.access;
                    return v.roomName;
                }

            access = ZoneAccess.Public;
            return null;
        }

        // Every routine stop on the NavMesh, in its room, clear of props and doorways and of other people's stops;
        // every leg walkable. Timings at StaffWalkSpeed.
        static HashSet<string> AuditPeople(List<Post> posts, List<Doorway> doorways, Func<Vector3, string> roomOf,
            List<string> report, List<string> problems)
        {
            var doorsCrossed = new HashSet<string>();
            report.Add($"DAY PEOPLE (routine stops; legs at {StaffWalkSpeed} m/s, an assumption until the civilians package walks them)");
            var path = new NavMeshPath();
            var persons = new List<string>();
            foreach (Post p in posts) if (!persons.Contains(p.person)) persons.Add(p.person);

            foreach (string person in persons)
            {
                List<Post> stops = posts.FindAll(p => p.person == person);
                report.Add($"  {person} ({stops[0].role})");
                float clock = 0f;
                for (int i = 0; i < stops.Count; i++)
                {
                    Post stop = stops[i];
                    bool onMesh = NavMesh.SamplePosition(stop.position, out NavMeshHit hit, 0.3f, NavMesh.AllAreas) &&
                        new Vector2(hit.position.x - stop.position.x, hit.position.z - stop.position.z).magnitude < 0.1f;
                    if (!onMesh) problems.Add($"{person} stop {i} at {Fmt(stop.position)} is not on the NavMesh");
                    string room = roomOf(stop.position);
                    if (room != stop.room) problems.Add($"{person} stop {i} at {Fmt(stop.position)} is in {room}, the table says {stop.room}");

                    foreach (Collider c in Physics.OverlapCapsule(stop.position + Vector3.up * 0.4f, stop.position + Vector3.up * 1.5f,
                                 0.3f, Sight.Mask, QueryTriggerInteraction.Ignore))
                        if (c.GetComponentInParent<Door>() == null)
                            problems.Add($"{person} stop {i} at {Fmt(stop.position)} stands within 0.3 m of {c.name}");

                    foreach (Doorway d in doorways)
                    {
                        float gap = new Vector2(d.center.x - stop.position.x, d.center.z - stop.position.z).magnitude;
                        if (Mathf.Abs(d.center.y - stop.position.y) < 1f && gap < 0.9f)
                            problems.Add($"{person} stop {i} stands {gap:0.00} m from the {d.name}: people must not block a doorway");
                    }

                    foreach (Post other in posts)
                        if (other.person != person && Vector3.Distance(other.position, stop.position) < 0.8f)
                            problems.Add($"{person} stop {i} is {Vector3.Distance(other.position, stop.position):0.00} m from a stop of {other.person}");

                    Post next = stops[(i + 1) % stops.Count];
                    float leg = 0f;
                    var crossed = new List<string>();
                    if (Vector3.Distance(stop.position, next.position) > 0.01f)
                    {
                        if (NavMesh.CalculatePath(stop.position, next.position, NavMesh.AllAreas, path) &&
                            path.status == NavMeshPathStatus.PathComplete)
                        {
                            for (int c = 1; c < path.corners.Length; c++)
                            {
                                Vector3 a = path.corners[c - 1], b = path.corners[c];
                                foreach (Doorway d in doorways)
                                {
                                    float along = leg + AlongTo(a, b, d.center, out float off);
                                    if (off < 0.45f && !crossed.Exists(x => x.StartsWith(d.name + " ")))
                                    {
                                        crossed.Add($"{d.name} at t+{(clock + stop.seconds + along / StaffWalkSpeed):0} s");
                                        doorsCrossed.Add(d.name);
                                    }
                                }

                                leg += Vector3.Distance(a, b);
                            }
                        }
                        else problems.Add($"{person} leg {i} to {(i + 1) % stops.Count} has no complete path");
                    }

                    report.Add($"    stop {i} {stop.room} {Fmt(stop.position)} facing {stop.facing:0} for {stop.seconds:0} s (t {clock:0}-{clock + stop.seconds:0}), onMesh={onMesh}; " +
                        $"leg to {(i + 1) % stops.Count}: {leg:0.0} m, {leg / StaffWalkSpeed:0.0} s" + (crossed.Count > 0 ? "; crosses " + string.Join(", ", crossed) : ""));
                    clock += stop.seconds + leg / StaffWalkSpeed;
                }

                report.Add($"    cycle {clock:0} s");
            }

            report.Add("");
            return doorsCrossed;
        }

        // Doors that can stand open by day: no lock, unlocked by day, or walked through by a day routine.
        static HashSet<string> DayOpenable(Transform level, HashSet<string> crossed)
        {
            var open = new HashSet<string>(crossed);
            foreach (Door door in level.Find("Doors").GetComponentsInChildren<Door>())
            {
                Lock padlock = door.GetComponent<Lock>();
                if (padlock == null || padlock.openByDay) open.Add(door.name);
            }

            return open;
        }

        // Distance along segment ab to the point nearest p, and how far p lies from the segment (horizontal).
        static float AlongTo(Vector3 a, Vector3 b, Vector3 p, out float off)
        {
            Vector2 a2 = new Vector2(a.x, a.z), b2 = new Vector2(b.x, b.z), p2 = new Vector2(p.x, p.z);
            Vector2 ab = b2 - a2;
            float t = ab.sqrMagnitude > 1e-6f ? Mathf.Clamp01(Vector2.Dot(p2 - a2, ab) / ab.sqrMagnitude) : 0f;
            off = Mathf.Abs(a.y - p.y) > 1f ? float.MaxValue : Vector2.Distance(a2 + ab * t, p2);
            return ab.magnitude * t;
        }

        // The tailgate: the stretch from the staff door to the rota, and who can see it. Doors count as open.
        static readonly (string name, Vector3 at)[] TailgatePoints =
        {
            ("staff door, showroom side (public)", V(4.4f, 0f, 6.4f)),
            ("T1 corridor, inside the staff door", V(4.4f, 0f, 7.5f)),
            ("T2 corridor, at the workshop door", V(4.4f, 0f, 8.6f)),
            ("T3 corridor, past the office door", V(4.4f, 0f, 11.5f)),
            ("T4 staff room, at the rota", V(2.2f, 0f, 13.4f)),
        };

        static void AuditSightlines(List<Post> posts, SecurityCamera[] cameras, List<string> report)
        {
            report.Add("DAY SIGHTLINES (standing chest 0.95 m or eye 1.65 m; people: fov 100, range 9, eye 1.6 m; door leaves open)");
            foreach (var t in TailgatePoints)
            {
                var seers = new List<string>();
                foreach (Post p in posts)
                {
                    if (p.role == Civilian.Role.Customer) continue;
                    if (SeesFromPost(p, t.at)) seers.Add($"{p.person} facing {p.facing:0}");
                }

                foreach (SecurityCamera cam in cameras)
                {
                    int covered = 0, longest = 0, run = 0;
                    for (int k = 0; k < 2 * Phases; k++)
                    {
                        int ph = k % Phases;
                        Vector3 forward = Quaternion.Euler(cam.pitch, cam.baseYaw + Mathf.Sin(ph * 2f * Mathf.PI / Phases) * cam.sweep, 0f) * Vector3.forward;
                        bool sees = Sees(cam.head.position, forward, cam.fov, cam.range, t.at + Vector3.up * Standing, t.at + Vector3.up * EyeHeight, null);
                        if (k < Phases && sees) covered++;
                        run = sees ? 0 : run + 1;
                        longest = Mathf.Max(longest, Mathf.Min(run, Phases));
                    }

                    if (covered > 0)
                        seers.Add($"{cam.name} {100 * covered / Phases}% of its {cam.period:0} s sweep (longest blind {longest * cam.period / Phases:0.0} s)");
                }

                report.Add($"  {t.name} {Fmt(t.at)}: {(seers.Count > 0 ? string.Join("; ", seers) : "nobody")}");
            }

            // Who watches T1 (the first step into the staff zone) at the moment the manager walks back through the staff
            // door, as a share of each watcher's own cycle (stops only; walking legs left out). Phases are independent.
            report.Add("  tailgate window at T1 when the manager walks back in (independent phases):");
            float free = 1f;
            var persons = new List<string>();
            foreach (Post p in posts) if (!persons.Contains(p.person) && p.person != "Manager" && p.role != Civilian.Role.Customer) persons.Add(p.person);
            foreach (string person in persons)
            {
                float total = 0f, seeing = 0f;
                foreach (Post p in posts.FindAll(x => x.person == person))
                {
                    total += p.seconds;
                    if (SeesFromPost(p, TailgatePoints[1].at)) seeing += p.seconds;
                }

                if (seeing > 0f) report.Add($"    {person} sees T1 {100f * seeing / total:0}% of his stop time");
                free *= 1f - seeing / total;
            }

            foreach (SecurityCamera cam in cameras)
            {
                int covered = 0;
                for (int ph = 0; ph < Phases; ph++)
                {
                    Vector3 forward = Quaternion.Euler(cam.pitch, cam.baseYaw + Mathf.Sin(ph * 2f * Mathf.PI / Phases) * cam.sweep, 0f) * Vector3.forward;
                    if (Sees(cam.head.position, forward, cam.fov, cam.range, TailgatePoints[1].at + Vector3.up * Standing, TailgatePoints[1].at + Vector3.up * EyeHeight, null)) covered++;
                }

                if (covered == 0) continue;
                report.Add($"    {cam.name} sees T1 {100 * covered / Phases}% of its sweep; it repeats every {cam.period:0} s, so the player can wait it out");
            }

            report.Add($"    share of manager trips with no person watching T1: {100f * free:0}%");
            report.Add("");
        }

        static bool SeesFromPost(Post p, Vector3 feet)
        {
            Vector3 forward = Quaternion.Euler(0f, p.facing, 0f) * Vector3.forward;
            Vector3 eye = p.position + Vector3.up * PeopleEye + forward * 0.3f;
            return Sees(eye, forward, 100f, 9f, feet + Vector3.up * Standing, feet + Vector3.up * EyeHeight, null);
        }

        public struct Stand
        {
            public Vector3 feet;
            public string room;
            public ZoneAccess access;
        }

        // Every standing point on the NavMesh on a 0.25 m grid: street, ground floor, basement, roof, light well.
        public static List<Stand> Stands(RoomVolume[] volumes)
        {
            var stands = new List<Stand>();
            var seen = new HashSet<Vector3Int>();
            foreach (float y in new[] { 0f, -2.6f, 3.2f, -1.4f })
                for (float x = -8f; x <= 18f; x += Cell)
                for (float z = -8f; z <= 18.3f; z += Cell)
                {
                    if (!NavMesh.SamplePosition(V(x, y, z), out NavMeshHit hit, 0.3f, NavMesh.AllAreas)) continue;
                    if (new Vector2(hit.position.x - x, hit.position.z - z).magnitude > 0.05f || Mathf.Abs(hit.position.y - y) > 0.35f) continue;
                    var key = new Vector3Int(Mathf.RoundToInt(hit.position.x * 8f), Mathf.RoundToInt(hit.position.y * 4f), Mathf.RoundToInt(hit.position.z * 8f));
                    if (!seen.Add(key)) continue;
                    string room = RoomOfVolumes(volumes, hit.position, out ZoneAccess access);
                    if (room == null || InClosedDoor(hit.position)) continue;
                    stands.Add(new Stand { feet = hit.position, room = room, access = access });
                }

            return stands;
        }

        // A body standing here would be inside a shut door leaf: the doorway itself, not a place to stand by day.
        static bool InClosedDoor(Vector3 feet)
        {
            foreach (Collider c in Physics.OverlapCapsule(feet + Vector3.up * 0.35f, feet + Vector3.up * 1.5f, 0.3f, Sight.Mask, QueryTriggerInteraction.Ignore))
                if (c.GetComponentInParent<Door>() != null) return true;
            return false;
        }

        // The security assets of a built level and the points that have to be seen to learn them.
        public static List<AuditPoint> SecurityPoints(Transform level)
        {
            var points = new List<AuditPoint>();
            foreach (SecurityCamera cam in level.Find("Security").GetComponentsInChildren<SecurityCamera>(true))
                points.Add(new AuditPoint { name = cam.name, kind = "camera", focus = cam.head.position, range = SubjectRange });

            foreach (Lock padlock in level.GetComponentsInChildren<Lock>(true))
            {
                if (padlock.GetComponent<Safe>() != null) continue;
                Door door = padlock.GetComponent<Door>();
                TraversalLink link = padlock.GetComponent<TraversalLink>();
                Collider seenLeaf = null, readLeaf = null;
                if (door != null) seenLeaf = readLeaf = door.leaf;
                else if (link != null && link.opens != null && link.opens.Length > 0)
                {
                    seenLeaf = link.opens[0].leaf;
                    readLeaf = link.opens[link.opens.Length - 1].leaf;
                }

                if (seenLeaf == null) continue;
                points.Add(new AuditPoint
                {
                    name = padlock.name, kind = padlock.GetComponent<EntryPoint>() != null ? "entry" : "locked door",
                    focus = seenLeaf.bounds.center, own = seenLeaf, range = SubjectRange,
                    hasRead = true, readFocus = readLeaf.bounds.center, readOwn = readLeaf,
                });
            }

            foreach (Safe safe in level.GetComponentsInChildren<Safe>(true))
            {
                Collider body = safe.GetComponent<Collider>();
                Vector3 front = FrontFace(body, level);
                points.Add(new AuditPoint { name = safe.name, kind = "safe", focus = front + Vector3.up * 0.4f, own = body, range = SubjectRange,
                    hasRead = true, readFocus = front + Vector3.up * 0.4f, readOwn = body });
            }

            foreach (FuseBox box in level.GetComponentsInChildren<FuseBox>(true))
            {
                Collider body = box.GetComponent<Collider>();
                points.Add(new AuditPoint { name = box.name, kind = "fuse box", focus = FrontFace(body, level), own = body, range = SubjectRange });
            }

            foreach (KeyCard card in level.GetComponentsInChildren<KeyCard>(true))
            {
                Collider body = card.GetComponent<Collider>();
                points.Add(new AuditPoint { name = card.name, kind = "key card", focus = body.bounds.center + Vector3.up * body.bounds.extents.y, own = body, range = SubjectRange });
            }

            foreach (IntelSubject note in level.GetComponentsInChildren<IntelSubject>(true))
                if (note.kind == IntelKind.Note && note.name == "Rota")
                    points.Add(new AuditPoint { name = "Rota (night guard, his route and belt card)", kind = "rota", focus = note.Focus + V(0f, 0f, -0.01f), range = note.Range });

            foreach (GetawaySpot spot in level.GetComponentsInChildren<GetawaySpot>(true))
                points.Add(new AuditPoint { name = "Getaway " + spot.name, kind = "getaway", focus = spot.vanPosition + Vector3.up * 0.05f, range = SubjectRange, mustBeLegitimate = true });

            // M4.11, M4.08: the alarm devices, the closing checklist, the maglocks and the hiding spots, as their
            // IntelSubjects have them (focus and range), so the audit checks exactly what the Observer looks for.
            foreach (IntelSubject subject in level.GetComponentsInChildren<IntelSubject>(true))
            {
                bool checklist = subject.kind == IntelKind.Note && subject.GetComponent<AlarmCodeNote>() != null;
                if (!checklist && subject.kind != IntelKind.Sensor && subject.kind != IntelKind.Panel &&
                    subject.kind != IntelKind.Maglock && subject.kind != IntelKind.HidingSpot) continue;
                string kind = checklist ? "checklist" : subject.kind == IntelKind.HidingSpot ? "hiding spot" : subject.kind.ToString().ToLowerInvariant();
                points.Add(new AuditPoint { name = subject.label, kind = kind, focus = subject.Focus, own = subject.GetComponent<Collider>(), range = subject.Range });
            }

            return points;
        }

        // The middle of the side face that looks into the room it stands in, at mid height.
        static Vector3 FrontFace(Collider body, Transform level)
        {
            Bounds b = body.bounds;
            RoomVolume[] volumes = level.Find("Rooms").GetComponentsInChildren<RoomVolume>();
            Vector3 middle = b.center;
            foreach (RoomVolume v in volumes)
                if (v.bounds.Contains(V(b.center.x, b.min.y + 0.5f, b.center.z))) { middle = v.bounds.center; break; }

            var faces = new[]
            {
                V(b.min.x, b.center.y, b.center.z), V(b.max.x, b.center.y, b.center.z),
                V(b.center.x, b.center.y, b.min.z), V(b.center.x, b.center.y, b.max.z),
            };
            Vector3 best = faces[0];
            foreach (Vector3 f in faces)
                if (new Vector2(f.x - middle.x, f.z - middle.z).sqrMagnitude < new Vector2(best.x - middle.x, best.z - middle.z).sqrMagnitude) best = f;
            return best;
        }

        // Same line rule as Sight.CanSeePoint: within range and nothing solid in between. The player turns his head, so
        // the 60 degree cone is always satisfiable from a stand point. `openDoors`: leaves under Level/Doors do not block.
        static bool LineClear(Vector3 eye, Vector3 focus, float range, Collider own, Transform doors, HashSet<string> openDoors, List<string> through)
        {
            Vector3 d = focus - eye;
            if (d.magnitude > range) return false;

            // A shut door fills its opening: the 2 cm gaps between leaf and jamb are not a view.
            var ray = new Ray(eye, d.normalized);
            foreach (Transform child in doors)
            {
                Door shut = child.GetComponent<Door>();
                if (shut == null || shut.leaf == own || (openDoors != null && openDoors.Contains(shut.name))) continue;
                // Grown in its own plane only (the gaps at the jambs and head): hardware mounted on a face of the leaf or its
                // frame, a contact or a maglock's bolt caps (batch 02), is seen from that face's side.
                Bounds opening = shut.leaf.bounds;
                Vector3 grow = Vector3.one * 0.1f;
                Vector3 size = opening.size;
                grow[size.x <= size.y && size.x <= size.z ? 0 : size.y <= size.z ? 1 : 2] = 0f;
                opening.Expand(grow);
                if (opening.IntersectRay(ray, out float enter) && enter <= d.magnitude) return false;
            }

            // The scouting player sees through glass (Observer), so the audit does too.
            foreach (RaycastHit hit in Physics.RaycastAll(eye, d.normalized, d.magnitude, Sight.ThroughGlassMask, QueryTriggerInteraction.Ignore))
            {
                if (hit.collider == own) continue;
                Door door = hit.collider.GetComponentInParent<Door>();
                if (openDoors != null && door != null && door.transform.parent == doors && openDoors.Contains(door.name))
                {
                    if (through != null && !through.Contains(door.name)) through.Add(door.name);
                    continue;
                }

                return false;
            }

            return true;
        }

        static void AuditObservability(List<AuditPoint> points, List<Stand> stands, Transform level, HashSet<string> openable,
            List<string> report, List<string> problems)
        {
            Observability.Clear();
            Transform doors = level.Find("Doors");
            int publicCount = stands.FindAll(st => st.access == ZoneAccess.Public).Count;
            report.Add($"OBSERVABILITY (stand points on the NavMesh every {Cell} m, eye {EyeHeight} m: {stands.Count}, {publicCount} public)");
            report.Add("  seen: within range with a clear line from a stand point. Legitimate = a public zone with every door shut;");
            report.Add("  open door = a public zone through a door that stands open by day (" + string.Join(", ", openable) + ");");
            report.Add("  trespass = only from a staff or secure zone, the same doors open. Stand points inside a shut door leaf do not count.");
            report.Add("  read: lock facts from 2.5 m, same classes.");
            foreach (AuditPoint point in points)
            {
                var result = new Observed { point = point };
                float best = float.MaxValue, bestRead = float.MaxValue;
                foreach (Stand st in stands)
                {
                    Vector3 eye = st.feet + Vector3.up * EyeHeight;
                    float distance = Vector3.Distance(eye, point.focus);
                    if (distance <= point.range)
                    {
                        Access cls = Classify(st, eye, point.focus, point.range, point.own, doors, openable, out List<string> through);
                        if (cls == Access.Legitimate) result.publicStands++;
                        if (cls < result.seen || (cls == result.seen && cls != Access.None && distance < best))
                        {
                            result.seen = cls;
                            result.seenFrom = st.feet;
                            result.seenRoom = st.room;
                            result.seenDistance = best = distance;
                            result.seenThrough = through != null && through.Count > 0 ? string.Join(", ", through) : null;
                        }
                    }

                    if (!point.hasRead) continue;
                    float readDistance = Vector3.Distance(eye, point.readFocus);
                    if (readDistance > CloseRange) continue;
                    Access readCls = Classify(st, eye, point.readFocus, CloseRange, point.readOwn, doors, openable, out _);
                    if (readCls < result.read || (readCls == result.read && readCls != Access.None && readDistance < bestRead))
                    {
                        result.read = readCls;
                        result.readFrom = st.feet;
                        result.readRoom = st.room;
                        result.readDistance = bestRead = readDistance;
                    }
                }

                Observability.Add(result);
                string seen = result.seen == Access.None ? "NOT SEEN FROM ANYWHERE"
                    : $"{Name(result.seen)} from {result.seenRoom} {Fmt(result.seenFrom)} at {result.seenDistance:0.0} m" +
                      (result.seen == Access.LegitimateOpenDoor ? $" through the {result.seenThrough}" : "");
                string read = !point.hasRead ? "" : result.read == Access.None ? "; read: nowhere"
                    : $"; read: {Name(result.read)} from {result.readRoom} {Fmt(result.readFrom)}";
                report.Add($"  {point.kind} {point.name} {Fmt(point.focus)} range {point.range:0.0}: {seen}; legitimate stand points {result.publicStands}{read}");

                if (result.seen == Access.None) problems.Add($"Observability: {point.kind} {point.name} cannot be seen from any stand point, legitimately or by trespass");
                if (point.mustBeLegitimate && result.seen != Access.Legitimate)
                    problems.Add($"Observability: {point.kind} {point.name} must be visible from a public zone, best is {Name(result.seen)}");
            }

            report.Add("");
        }

        static Access Classify(Stand st, Vector3 eye, Vector3 focus, float range, Collider own, Transform doors,
            HashSet<string> openable, out List<string> through)
        {
            through = null;
            if (st.access == ZoneAccess.Public)
            {
                if (LineClear(eye, focus, range, own, doors, null, null)) return Access.Legitimate;
                through = new List<string>();
                return LineClear(eye, focus, range, own, doors, openable, through) ? Access.LegitimateOpenDoor : Access.None;
            }

            if (!LineClear(eye, focus, range, own, doors, openable, null)) return Access.None;
            return st.access == ZoneAccess.Staff ? Access.TrespassStaff : Access.TrespassSecure;
        }

        public static string Name(Access a)
        {
            switch (a)
            {
                case Access.Legitimate: return "legitimate";
                case Access.LegitimateOpenDoor: return "legitimate, door open";
                case Access.TrespassStaff: return "trespass (staff zone)";
                case Access.TrespassSecure: return "trespass (secure zone)";
                default: return "none";
            }
        }

        // What a customer sees from a few places he can stand without raising an eyebrow.
        static readonly (string name, Vector3 at)[] Vantages =
        {
            ("street, opposite the front door", V(5f, 0f, -4f)),
            ("showroom, inside the front door", V(5f, 0f, 1.3f)),
            ("showroom, in front of the till", V(6.5f, 0f, 4.9f)),
            ("showroom, by the staff door", V(3.4f, 0f, 6.3f)),
            ("consultation chair", V(0.7f, 0f, 8.6f)),
            ("alley, opposite the back door", V(4.4f, 0f, 17f)),
        };

        static void AuditVantage(List<AuditPoint> points, Transform level, HashSet<string> openable, List<string> report)
        {
            Transform doors = level.Find("Doors");
            report.Add("CUSTOMER VANTAGE POINTS (what can be seen from each; [door open] needs that door opened by someone)");
            foreach (var v in Vantages)
            {
                Vector3 eye = v.at + Vector3.up * EyeHeight;
                var seen = new List<string>();
                foreach (AuditPoint p in points)
                {
                    if (LineClear(eye, p.focus, p.range, p.own, doors, null, null)) seen.Add(p.name);
                    else
                    {
                        var through = new List<string>();
                        if (LineClear(eye, p.focus, p.range, p.own, doors, openable, through)) seen.Add($"{p.name} [{string.Join(", ", through)} open]");
                    }
                }

                report.Add($"  {v.name} {Fmt(v.at)}: {(seen.Count > 0 ? string.Join("; ", seen) : "nothing")}");
            }

            report.Add("");
        }

        // M4.11: once cameras see through glass (M4.15), no camera may see the night spawn or the street walk to any
        // entry through a shop window. Doors are shut at night, so a leaf blocks here. Also lists, per camera, every
        // outside stand point it sees through glass at some angle of its sweep.
        static void AuditGlassSightlines(Transform level, SecurityCamera[] cameras, Vector3 spawn, List<string> report, List<string> problems)
        {
            report.Add($"GLASS SIGHTLINES (cameras through glass, M4.15; standing chest {Standing} m or eye {EyeHeight} m; doors shut; {Phases} sweep angles)");
            var walk = new List<(string entry, Vector3 at)> { ("night spawn", spawn) };
            Vector3 passage = V(10.85f, 0f, 7f);
            foreach (RoomVolume v in level.Find("Rooms").GetComponentsInChildren<RoomVolume>(true))
                if (v.roomName == "Side Passage") passage = v.anchor;
            var path = new NavMeshPath();
            foreach (EntryPoint entry in level.GetComponentsInChildren<EntryPoint>(true))
            {
                bool alley = entry.spawn.z > 7f;
                var legs = alley ? new[] { spawn, passage, entry.spawn } : new[] { spawn, entry.spawn };
                for (int i = 1; i < legs.Length; i++)
                {
                    NavMesh.SamplePosition(legs[i - 1], out NavMeshHit a, 1f, NavMesh.AllAreas);
                    NavMesh.SamplePosition(legs[i], out NavMeshHit b, 1f, NavMesh.AllAreas);
                    if (!NavMesh.CalculatePath(a.position, b.position, NavMesh.AllAreas, path) || path.status != NavMeshPathStatus.PathComplete)
                    {
                        problems.Add($"Glass sightlines: no street walk to the {entry.name} entry");
                        continue;
                    }

                    for (int c = 1; c < path.corners.Length; c++)
                    {
                        Vector3 from = path.corners[c - 1], to = path.corners[c];
                        int steps = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(from, to) / Cell));
                        for (int k = 0; k <= steps; k++) walk.Add((entry.name, Vector3.Lerp(from, to, k / (float)steps)));
                    }
                }
            }

            foreach (SecurityCamera cam in cameras)
            {
                var seenWalk = new List<string>();
                foreach (var w in walk)
                    if (CameraSeesThroughGlass(cam, w.at, out _)) seenWalk.Add($"{w.entry} {Fmt(w.at)}");
                report.Add($"  {cam.name}: street walk points seen {seenWalk.Count} of {walk.Count}");
                foreach (string p in seenWalk)
                {
                    report.Add("    SEEN " + p);
                    problems.Add($"Glass sightlines: {cam.name} sees the street walk at {p} through glass");
                }

                var windows = new SortedDictionary<string, int>();
                int outsideSeen = 0;
                for (float x = -8f; x <= 18f; x += 0.5f)
                for (float z = -8f; z <= 18.3f; z += 0.5f)
                {
                    var feet = V(x, 0f, z);
                    if (Vector3.Distance(feet, cam.head.position) > cam.range + 1f) continue;
                    if (!NavMesh.SamplePosition(feet, out NavMeshHit hit, 0.2f, NavMesh.AllAreas)) continue;
                    RoomVolume room = null;
                    foreach (RoomVolume v in level.Find("Rooms").GetComponentsInChildren<RoomVolume>(true))
                        if (v.bounds.Contains(hit.position + Vector3.up * 0.5f)) { room = v; break; }
                    if (room == null || (room.roomName != "Street" && room.roomName != "Side Passage" && room.roomName != "Alley")) continue;
                    if (!CameraSeesThroughGlass(cam, hit.position, out string through)) continue;
                    outsideSeen++;
                    windows.TryGetValue(through ?? "open air", out int n);
                    windows[through ?? "open air"] = n + 1;
                }

                report.Add($"  {cam.name}: outside points seen (0.5 m grid) {outsideSeen}" +
                    (windows.Count > 0 ? " through " + string.Join(", ", System.Linq.Enumerable.Select(windows, kv => $"{kv.Key} {kv.Value}")) : ""));
            }

            report.Add("");
        }

        static bool CameraSeesThroughGlass(SecurityCamera cam, Vector3 feet, out string through)
        {
            through = null;
            Vector3 eye = cam.head.position;
            foreach (Vector3 target in new[] { feet + Vector3.up * Standing, feet + Vector3.up * EyeHeight })
            {
                if (Vector3.Distance(eye, feet + Vector3.up * Standing) > cam.range) return false;
                Vector3 d = target - eye;
                bool clear = true;
                string glass = null;
                foreach (RaycastHit hit in Physics.RaycastAll(eye, d.normalized, d.magnitude, Sight.Mask, QueryTriggerInteraction.Ignore))
                {
                    if (hit.collider.gameObject.layer == Sight.GlassLayer) { glass = hit.collider.name; continue; }
                    clear = false;
                    break;
                }

                if (!clear) continue;
                for (int p = 0; p < Phases; p++)
                {
                    Vector3 forward = Quaternion.Euler(cam.pitch, cam.baseYaw + Mathf.Sin(p * 2f * Mathf.PI / Phases) * cam.sweep, 0f) * Vector3.forward;
                    if (Vector3.Angle(forward, d) > cam.fov * 0.5f) continue;
                    through = glass;
                    return true;
                }
            }

            return false;
        }

        static string Fmt(Vector3 v) => $"({v.x:0.00}, {v.y:0.00}, {v.z:0.00})";
    }
}
