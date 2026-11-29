using System.Collections.Generic;
using System.Globalization;
using DryRun.Level;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Heist
{
    // M4.08 ESCAPE audit (GDD 13.4, 13.5). Runtime code so PlayMode tests run it on the loaded level and on changed
    // copies of it; the level builder runs it in EncounterAudit and fails the build on its problems.
    // Exits are the entry gates (objects with an EntryPoint): a way out of the building by hand. From every room of the
    // building, in each lockdown state, at least MinExits distinct exits must be reachable by hand: card doors count as
    // passable (he came through them), a one-sided lock opens from its inside only, a held maglock is passable only from
    // the side its break-glass is on. Grilles close shop windows, which are no exit (the sill is too high).
    // Police: at stage 2 (posts of stages 1 and 2) every exit is inside some post's swept cone; at stage 1 at least one
    // exit is outside every cone.
    public static class EscapeAudit
    {
        public enum State { NoLockdown, LockdownPowered, LockdownUnpowered }

        public const int MinExits = 2;
        public const float OfficerEye = 1.6f;
        const float SweepStep = 2f;
        const float Chest = 0.95f, Eye = 1.65f;

        public sealed class Exit
        {
            public string gate, inside, outsideRoom;
            public Vector3 point;       // where the player stands on public ground once out
        }

        public sealed class Result
        {
            public string room;
            public State state;
            public List<string> exits = new List<string>();
        }

        public static string Name(State state)
        {
            switch (state)
            {
                case State.LockdownPowered: return "lockdown, powered";
                case State.LockdownUnpowered: return "lockdown, no power";
                default: return "no lockdown";
            }
        }

        // The room a point stands in, from the level's own volumes (works in edit mode, where RoomVolume.All is empty).
        public static string RoomAt(Transform level, Vector3 feet)
        {
            Vector3 point = feet + Vector3.up * 0.5f;
            foreach (RoomVolume v in level.GetComponentsInChildren<RoomVolume>(true))
                if (v.bounds.Contains(point)) return v.roomName;
            return null;
        }

        static Transform Holder(Transform level, string via)
        {
            Transform t = level.Find("Doors/" + via);
            return t != null ? t : level.Find("Traversals/" + via);
        }

        static RoomGraph.Link[] Links(Transform level)
        {
            RoomGraph graph = level.GetComponentInChildren<RoomGraph>(true);
            return graph != null && graph.links != null ? graph.links : new RoomGraph.Link[0];
        }

        public static List<Exit> Exits(Transform level)
        {
            var exits = new List<Exit>();
            foreach (EntryPoint entry in level.GetComponentsInChildren<EntryPoint>(true))
            {
                Lock gate = entry.GetComponent<Lock>();
                string inside = gate != null && gate.oneSided ? RoomAt(level, gate.insidePoint) : null;
                string beyond = gate != null && gate.oneSided ? RoomAt(level, gate.outsidePoint) : null;
                Vector3 point = gate != null ? gate.outsidePoint : entry.spawn;
                if (entry.GetComponent<Door>() != null) point.y = entry.transform.position.y;   // the floor outside the leaf
                exits.Add(new Exit { gate = entry.name, inside = inside, outsideRoom = beyond, point = point });
            }

            // An exit that leads onto the roof is out only once the player is down a link to public ground.
            HashSet<string> building = Building(level);
            var publicRooms = new HashSet<string>();
            foreach (RoomVolume v in level.GetComponentsInChildren<RoomVolume>(true))
                if (v.access == ZoneAccess.Public && !building.Contains(v.roomName)) publicRooms.Add(v.roomName);

            foreach (Exit exit in exits)
            {
                if (exit.outsideRoom == null || publicRooms.Contains(exit.outsideRoom)) continue;
                foreach (RoomGraph.Link link in Links(level))
                {
                    string other = link.a == exit.outsideRoom ? link.b : link.b == exit.outsideRoom ? link.a : null;
                    if (other == null || !publicRooms.Contains(other)) continue;
                    TraversalLink traversal = Holder(level, link.via) != null ? Holder(level, link.via).GetComponent<TraversalLink>() : null;
                    if (traversal == null) continue;
                    exit.point = RoomAt(level, traversal.StartPoint) == other ? traversal.StartPoint : traversal.EndPoint;
                    exit.outsideRoom = other;
                    break;
                }
            }

            return exits;
        }

        // The rooms of the building: everything reachable from an exit's inside room without passing an exit.
        public static HashSet<string> Building(Transform level)
        {
            var gates = new HashSet<string>();
            var rooms = new HashSet<string>();
            var queue = new Queue<string>();
            foreach (EntryPoint entry in level.GetComponentsInChildren<EntryPoint>(true))
            {
                gates.Add(entry.name);
                Lock gate = entry.GetComponent<Lock>();
                string inside = gate != null && gate.oneSided ? RoomAt(level, gate.insidePoint) : null;
                if (inside != null && rooms.Add(inside)) queue.Enqueue(inside);
            }

            RoomGraph.Link[] links = Links(level);
            while (queue.Count > 0)
            {
                string room = queue.Dequeue();
                foreach (RoomGraph.Link link in links)
                {
                    if (gates.Contains(link.via)) continue;
                    string other = link.a == room ? link.b : link.b == room ? link.a : null;
                    if (other != null && rooms.Add(other)) queue.Enqueue(other);
                }
            }

            return rooms;
        }

        // Can a player with no tool pass this link from `from` in this state?
        public static bool Passable(Transform level, string via, string from, State state)
        {
            Transform holder = Holder(level, via);
            if (holder == null) return true;   // a portal, the stair foot

            Lock padlock = holder.GetComponent<Lock>();
            if (padlock != null && padlock.startsLocked)
            {
                bool byHand = padlock.keyLevel > 0 || (padlock.oneSided && RoomAt(level, padlock.insidePoint) == from);
                if (!byHand) return false;
            }

            Maglock maglock = holder.GetComponent<Maglock>();
            if (maglock != null && state == State.LockdownPowered)
            {
                foreach (BreakGlass glass in level.GetComponentsInChildren<BreakGlass>(true))
                    if (glass.maglock == maglock && RoomAt(level, glass.transform.position) == from) return true;
                return false;
            }

            return true;
        }

        public static List<Result> Reach(Transform level)
        {
            var results = new List<Result>();
            var gates = new HashSet<string>();
            foreach (EntryPoint entry in level.GetComponentsInChildren<EntryPoint>(true)) gates.Add(entry.name);
            RoomGraph.Link[] links = Links(level);
            var rooms = new List<string>(Building(level));
            rooms.Sort(System.StringComparer.Ordinal);

            foreach (State state in new[] { State.NoLockdown, State.LockdownPowered, State.LockdownUnpowered })
                foreach (string start in rooms)
                {
                    var result = new Result { room = start, state = state };
                    var seen = new HashSet<string> { start };
                    var queue = new Queue<string>();
                    queue.Enqueue(start);
                    while (queue.Count > 0)
                    {
                        string room = queue.Dequeue();
                        foreach (RoomGraph.Link link in links)
                        {
                            string other = link.a == room ? link.b : link.b == room ? link.a : null;
                            if (other == null || !Passable(level, link.via, room, state)) continue;
                            if (gates.Contains(link.via))
                            {
                                if (!result.exits.Contains(link.via)) result.exits.Add(link.via);
                                continue;
                            }

                            if (seen.Add(other)) queue.Enqueue(other);
                        }
                    }

                    result.exits.Sort(System.StringComparer.Ordinal);
                    results.Add(result);
                }

            return results;
        }

        // A standing player at `point` is inside the post's cone at some facing of its sweep, within range, with a clear
        // line through glass. Door leaves do not block (he opened the door), nor does the getaway van (it moves).
        public static bool Covers(PolicePost post, Vector3 point)
        {
            Vector3 eye = post.position + Vector3.up * OfficerEye;
            Vector3 chest = point + Vector3.up * Chest, head = point + Vector3.up * Eye;
            if (Vector3.Distance(eye, chest) > EscalationRules.OfficerRange) return false;
            for (float offset = -post.sweep; offset <= post.sweep + 1e-3f; offset += SweepStep)
            {
                Vector3 forward = Quaternion.Euler(0f, post.yaw + offset, 0f) * Vector3.forward;
                if (Sees(eye, forward, chest) || Sees(eye, forward, head)) return true;
            }

            return false;
        }

        static bool Sees(Vector3 eye, Vector3 forward, Vector3 target)
        {
            if (Vector3.Angle(forward, target - eye) > EscalationRules.OfficerFov * 0.5f) return false;
            Vector3 d = target - eye;
            foreach (RaycastHit hit in Physics.RaycastAll(eye, d.normalized, d.magnitude, Sight.ThroughGlassMask, QueryTriggerInteraction.Ignore))
            {
                if (hit.collider.GetComponentInParent<Door>() != null || hit.collider.GetComponentInParent<Getaway>() != null) continue;
                return false;
            }

            return true;
        }

        // The hinged doors a NavMesh walk from `from` to `to` passes through (within DoorReach of the closed leaf's
        // centre, on its storey). Doors are not NavMesh obstacles, so a path happily runs through the shop; null when
        // there is no complete path.
        public const float DoorReach = 0.6f;

        public static List<string> DoorsOnWalk(Transform level, Vector3 from, Vector3 to)
        {
            if (!NavMesh.SamplePosition(from, out NavMeshHit a, 0.5f, NavMesh.AllAreas) ||
                !NavMesh.SamplePosition(to, out NavMeshHit b, 0.5f, NavMesh.AllAreas)) return null;
            var path = new NavMeshPath();
            if (!NavMesh.CalculatePath(a.position, b.position, NavMesh.AllAreas, path) || path.status != NavMeshPathStatus.PathComplete) return null;
            var crossed = new List<string>();
            foreach (Door door in level.GetComponentsInChildren<Door>(true))
            {
                if (door.leaf == null) continue;
                Vector3 c = door.leaf.bounds.center;
                for (int i = 1; i < path.corners.Length; i++)
                {
                    Vector3 p = path.corners[i - 1], q = path.corners[i];
                    if (Mathf.Abs(Mathf.Lerp(p.y, q.y, 0.5f) - door.transform.position.y) > 1f) continue;
                    if (FlatDistance(p, q, c) < DoorReach) { crossed.Add(door.name); break; }
                }
            }

            return crossed;
        }

        static float FlatDistance(Vector3 a, Vector3 b, Vector3 p)
        {
            var a2 = new Vector2(a.x, a.z); var b2 = new Vector2(b.x, b.z); var p2 = new Vector2(p.x, p.z);
            Vector2 ab = b2 - a2;
            float t = ab.sqrMagnitude > 1e-6f ? Mathf.Clamp01(Vector2.Dot(p2 - a2, ab) / ab.sqrMagnitude) : 0f;
            return Vector2.Distance(a2 + ab * t, p2);
        }

        // Runs the whole audit, appends the ESCAPE section to the report and returns the problems.
        public static List<string> Run(Transform level, List<string> report)
        {
            var problems = new List<string>();
            report?.Add($"ESCAPE (exits by hand per room and lockdown state, at least {MinExits}; card doors passable, held maglocks only from their break-glass side, one-sided locks from inside)");
            List<Exit> exits = Exits(level);
            foreach (Exit exit in exits)
                report?.Add($"  exit {exit.gate}: from {exit.inside ?? "?"} to {exit.outsideRoom ?? "?"}, out at {Fmt(exit.point)}");
            report?.Add("  grilles close the shop windows, which are no exit (the sill is too high): they remove no exit");
            if (exits.Count < MinExits) problems.Add($"Escape: the level has {exits.Count} exits, needs at least {MinExits}");

            List<Result> reach = Reach(level);
            foreach (State state in new[] { State.NoLockdown, State.LockdownPowered, State.LockdownUnpowered })
            {
                report?.Add($"  {Name(state)}:");
                foreach (Result r in reach)
                {
                    if (r.state != state) continue;
                    report?.Add($"    {r.room}: {r.exits.Count} ({string.Join(", ", r.exits)})");
                    if (r.exits.Count < MinExits)
                        problems.Add($"Escape: {r.room} has {r.exits.Count} exits by hand in {Name(state)} ({string.Join(", ", r.exits)}); needs {MinExits}");
                }
            }

            var posts = new List<PolicePost>(level.GetComponentsInChildren<PolicePost>(true));
            report?.Add($"  police posts (eye {OfficerEye} m, fov {EscalationRules.OfficerFov}, range {EscalationRules.OfficerRange}, through glass, swept):");
            foreach (PolicePost p in posts)
                report?.Add($"    stage {p.stage} {p.role} {p.name} at {Fmt(p.position)} yaw {p.yaw:0} +-{p.sweep:0}: watches {p.watches}");

            int uncoveredAtOne = 0;
            foreach (Exit exit in exits)
            {
                var one = new List<string>();
                var two = new List<string>();
                foreach (PolicePost p in posts)
                {
                    if (p.role != PolicePost.Role.Perimeter || !Covers(p, exit.point)) continue;
                    if (p.stage <= 1) one.Add(p.name);
                    if (p.stage <= 2) two.Add(p.name);
                }

                if (one.Count == 0) uncoveredAtOne++;
                report?.Add($"    {exit.gate} out at {Fmt(exit.point)}: stage 1 {(one.Count > 0 ? string.Join(", ", one) : "NOT COVERED")}; stage 2 {(two.Count > 0 ? string.Join(", ", two) : "NOT COVERED")}");
                if (two.Count == 0) problems.Add($"Escape: at police stage 2 no post sees the {exit.gate} exit at {Fmt(exit.point)}");
            }

            if (exits.Count > 0 && uncoveredAtOne == 0) problems.Add("Escape: at police stage 1 every exit is in a post's view; one must be left open");

            // Every officer gets out on public ground outside the shop and walks to his post through no door.
            HashSet<string> building = Building(level);
            report?.Add("  car stands (where each officer gets out) and the walk to the post:");
            foreach (PolicePost p in posts)
            {
                string room = RoomAt(level, p.carStand);
                List<string> doors = p.carStand == Vector3.zero ? null : DoorsOnWalk(level, p.carStand, p.position);
                report?.Add($"    {p.name}: out at {Fmt(p.carStand)} in {room ?? "nowhere"}, walk " +
                    (doors == null ? "NONE" : doors.Count == 0 ? "through no door" : "through " + string.Join(", ", doors)));
                if (p.carStand == Vector3.zero) problems.Add($"Escape: police post {p.name} has no car stand");
                else if (room == null || building.Contains(room)) problems.Add($"Escape: police post {p.name} car stand {Fmt(p.carStand)} is not outside");
                else if (doors == null) problems.Add($"Escape: no walk from {p.name}'s car stand to its post");
                else if (doors.Count > 0) problems.Add($"Escape: {p.name}'s walk from the car passes {string.Join(", ", doors)}");
            }
            report?.Add("");
            return problems;
        }

        static string Fmt(Vector3 v) => string.Format(CultureInfo.InvariantCulture, "({0:0.00}, {1:0.00}, {2:0.00})", v.x, v.y, v.z);
    }
}
