using System.Collections.Generic;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Heist
{
    // M4.05, GDD 13.5. One officer, spawned by PoliceResponse at the street when his stage arrives.
    // Every officer sees by the one Sight rule (OfficerFov, OfficerRange) and holds every key: AgentWalker opens any
    // door on his way that is not held shut, and a held door stops him. He knows where the player is only by seeing
    // him; his last known position (Lkp) moves only while he sees him.
    //   Perimeter: walks to his post around the outside of the building when there is a way that passes no door (a
    //              first unit contains, it does not enter before the keyholder), stands looking around post.yaw +- post.sweep (period SweepPeriod, phase from his
    //              own spawn). Seen: runs to the Lkp, arrests at OfficerCatch with a clear line; OfficerLoseSeconds
    //              unseen: walks back to the post.
    //   Entry:     walks to his post at the front door and waits for the keyholder (PoliceResponse), then takes rooms
    //              from the team's sweep in order: the room anchor, a look around, then every HidingSpot of the room,
    //              standing at its opening for HideCheckSeconds with HidingSpot.Check. Found or seen: arrest. With no
    //              room left he goes back to his post and holds it like a perimeter officer.
    public sealed class PoliceOfficer : MonoBehaviour
    {
        public enum State { Approach, Watch, Gather, Sweep, Pursue, Return }

        public const float SweepPeriod = 8f;
        public const float TurnSpeed = 240f;
        public const float RoomLookSeconds = 2f;
        public const float BlockedGiveUp = 1f;

        public PolicePost post;
        public Transform eye;

        public State Current { get; private set; }

        // Where he stands for his post: the post's position, unless a parked vehicle stands on it (StandFor).
        public Vector3 PostStand { get; private set; }
        public bool SeesPlayer { get; private set; }
        public Vector3? Lkp { get; private set; }
        public float Age { get; private set; }

        // Entry team: the room being swept and the spot being checked (null when none).
        public string Room { get; private set; }
        public HidingSpot Checking { get; private set; }

        // Every spot this officer has finished checking, in order: for the tests and the debug overlay.
        public readonly List<HidingSpot> Checked = new List<HidingSpot>();

        NavMeshAgent agent;
        AgentWalker walker;
        PoliceResponse response;
        HeistState heist;
        float unseen;
        float repath;
        float dwell;
        float blocked;
        bool atTarget;
        readonly List<HidingSpot> spots = new List<HidingSpot>();
        readonly List<Vector3> route = new List<Vector3>();
        int routeLeg;
        float routeSpeed;
        Door[] doors;

        // Built from code, like the guard's body in the level builder: a kinematic body on the player layer (sight
        // passes through people), an agent added once he stands on the NavMesh, an eye with a torch.
        public static PoliceOfficer Spawn(PolicePost post, Vector3 at, Transform parent, int index)
        {
            var root = new GameObject($"Officer {index + 1} ({post.name})") { layer = PlayerFactory.PlayerLayer };
            root.SetActive(false);
            root.transform.SetParent(parent, false);
            root.transform.SetPositionAndRotation(at, Quaternion.Euler(0f, AgentWalker.YawTo(at, post.position), 0f));
            root.AddComponent<Rigidbody>().isKinematic = true;

            GameObject body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            body.name = "Body";
            body.layer = PlayerFactory.PlayerLayer;
            body.transform.SetParent(root.transform, false);
            body.transform.localPosition = new Vector3(0f, 0.9f, 0f);
            body.transform.localScale = new Vector3(0.7f, 0.9f, 0.7f);
            var renderer = body.GetComponent<MeshRenderer>();
            renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            Material uniform = renderer.material;
            var navy = new Color(0.08f, 0.1f, 0.16f);
            uniform.color = navy;
            if (uniform.HasProperty("_BaseColor")) uniform.SetColor("_BaseColor", navy);

            var eye = new GameObject("Eye") { layer = PlayerFactory.PlayerLayer }.transform;
            eye.SetParent(root.transform, false);
            eye.localPosition = new Vector3(0f, 1.6f, 0.3f);
            var torch = eye.gameObject.AddComponent<Light>();
            torch.type = LightType.Spot;
            torch.spotAngle = EscalationRules.OfficerFov;
            torch.innerSpotAngle = EscalationRules.OfficerFov * 0.85f;
            torch.range = EscalationRules.OfficerRange;
            torch.intensity = 8f;
            torch.color = new Color(0.92f, 0.95f, 1f);
            torch.shadows = LightShadows.Hard;

            var agent = root.AddComponent<NavMeshAgent>();
            agent.radius = 0.35f;
            agent.height = 1.8f;
            agent.angularSpeed = 360f;
            agent.acceleration = 20f;
            agent.stoppingDistance = 0.05f;
            agent.obstacleAvoidanceType = ObstacleAvoidanceType.NoObstacleAvoidance;

            var officer = root.AddComponent<PoliceOfficer>();
            officer.post = post;
            officer.eye = eye;
            root.SetActive(true);
            return officer;
        }

        void Awake()
        {
            agent = GetComponent<NavMeshAgent>();
            walker = new AgentWalker(agent);
            PostStand = post != null ? StandFor(post) : transform.position;
        }

        const float VehicleClearance = 0.4f;

        // A real patrol takes the stand his post gives him, unless a parked vehicle (L1: the getaway van planned on the
        // alley bay, opposite the back door) is on it. Then he steps to the nearest free point beside it on the NavMesh
        // and keeps the same watch (yaw and sweep).
        public static Vector3 StandFor(PolicePost post)
        {
            Vector3 stand = post.position;
            foreach (Getaway van in FindObjectsByType<Getaway>(FindObjectsInactive.Exclude))
            {
                Collider body = van.GetComponent<Collider>();
                if (body == null) continue;
                Bounds footprint = body.bounds;
                footprint.Expand(new Vector3(2f * VehicleClearance, 0f, 2f * VehicleClearance));
                if (!OnFootprint(footprint, stand)) continue;

                const float step = 0.05f;
                Vector3 best = stand;
                float bestDistance = float.MaxValue;
                foreach (Vector3 candidate in new[]
                         {
                             new Vector3(footprint.min.x - step, stand.y, stand.z), new Vector3(footprint.max.x + step, stand.y, stand.z),
                             new Vector3(stand.x, stand.y, footprint.min.z - step), new Vector3(stand.x, stand.y, footprint.max.z + step),
                         })
                {
                    if (!NavMesh.SamplePosition(candidate, out NavMeshHit hit, 0.2f, NavMesh.AllAreas) || OnFootprint(footprint, hit.position)) continue;
                    float distance = Vector3.Distance(stand, hit.position);
                    if (distance >= bestDistance) continue;
                    bestDistance = distance;
                    best = hit.position;
                }

                stand = best;
            }

            return stand;
        }

        static bool OnFootprint(Bounds footprint, Vector3 point) =>
            point.x > footprint.min.x && point.x < footprint.max.x && point.z > footprint.min.z && point.z < footprint.max.z;

        void Start()
        {
            response = PoliceResponse.Instance;
            heist = HeistState.Instance;
            doors = FindObjectsByType<Door>(FindObjectsInactive.Exclude);
            agent.Warp(transform.position);
            Current = State.Approach;
            Travel(PostStand, EscalationRules.OfficerWalk);
        }

        void Update()
        {
            if (heist == null || !agent.isOnNavMesh) return;
            if (heist.Current == HeistState.Phase.Ended)
            {
                SeesPlayer = false;
                agent.isStopped = true;
                return;
            }

            Age += Time.deltaTime;
            FirstPersonController player = heist.Player;
            SeesPlayer = player != null &&
                Sight.CanSee(eye.position, eye.forward, EscalationRules.OfficerFov, EscalationRules.OfficerRange, player, out _);

            if (SeesPlayer)
            {
                Lkp = player.transform.position;
                unseen = 0f;
                if (Current != State.Pursue) BeginPursuit();
            }

            switch (Current)
            {
                case State.Approach: Approach(); break;
                case State.Watch: Watch(); break;
                case State.Gather: Gather(); break;
                case State.Sweep: SweepRooms(player); break;
                case State.Pursue: Pursue(player); break;
                case State.Return: Return(); break;
            }

            if (heist.Current == HeistState.Phase.Ended) return;
            agent.isStopped = walker.UseDoors(Current == State.Pursue);
            blocked = walker.Blocked != null ? blocked + Time.deltaTime : 0f;
        }

        void Approach()
        {
            if (!TravelArrived()) return;
            if (post.role == PolicePost.Role.Entry && response != null && !response.TeamMayEnter)
            {
                Current = State.Gather;
                return;
            }

            if (post.role == PolicePost.Role.Entry) StartSweep();
            else Current = State.Watch;
        }

        // Standing at the post: the look-around, phase from his own clock (lesson 12).
        void Watch() => walker.Face(post.yaw + post.sweep * Mathf.Sin(2f * Mathf.PI * Age / SweepPeriod), TurnSpeed);

        void Gather()
        {
            Watch();
            if (response == null || response.TeamMayEnter) StartSweep();
        }

        void StartSweep()
        {
            Current = State.Sweep;
            NextRoom();
        }

        void NextRoom()
        {
            Checking = null;
            spots.Clear();
            Room = response != null ? response.NextRoom(CanReach) : null;
            if (Room == null)
            {
                // Nothing left to sweep: back to the post, and hold it.
                Current = State.Return;
                Travel(PostStand, EscalationRules.OfficerWalk);
                return;
            }

            RoomVolume volume = RoomVolume.Find(Room);
            foreach (HidingSpot spot in HidingSpot.All)
                if (spot != null && spot.room == Room) spots.Add(spot);
            spots.Sort((a, b) => Vector3.Distance(volume.anchor, a.opening).CompareTo(Vector3.Distance(volume.anchor, b.opening)));
            GoTarget(volume.anchor);
        }

        // A room is reachable when a complete path leads to its anchor without crossing a door held shut now.
        bool CanReach(string room)
        {
            RoomVolume volume = RoomVolume.Find(room);
            if (volume == null) return false;
            var path = new NavMeshPath();
            if (!NavMesh.SamplePosition(volume.anchor, out NavMeshHit goal, 1.5f, NavMesh.AllAreas)) return false;
            if (!NavMesh.CalculatePath(transform.position, goal.position, NavMesh.AllAreas, path)) return false;
            if (path.status != NavMeshPathStatus.PathComplete) return false;
            return walker.FirstForbiddenDoor(path, doors, door => !door.HeldShut) == null;
        }

        void GoTarget(Vector3 point)
        {
            atTarget = false;
            dwell = 0f;
            walker.GoTo(Stand(point), EscalationRules.OfficerWalk);
        }

        void SweepRooms(FirstPersonController player)
        {
            if (blocked > BlockedGiveUp)
            {
                // A door was held shut on his way after he set off: the room waits for later.
                response?.Defer(Room);
                NextRoom();
                return;
            }

            if (!atTarget)
            {
                if (!walker.Arrived()) return;
                atTarget = true;
                dwell = 0f;
            }

            dwell += Time.deltaTime;
            if (Checking == null)
            {
                transform.Rotate(0f, Mathf.Cos(dwell * 1.6f) * 70f * Time.deltaTime, 0f);
                if (dwell < RoomLookSeconds) return;
                NextSpot();
                return;
            }

            walker.Face(AgentWalker.YawTo(transform.position, Checking.volume.center), TurnSpeed);
            if (player != null && Checking.Check(transform, player))
            {
                heist.Arrest("The police");
                return;
            }

            // HidingSpot.Check counts from its first call, a frame after the dwell starts: stay a little past the check
            // time (as the guard does), or the check is always one frame short and never finds anyone.
            if (dwell < EscalationRules.HideCheckSeconds + 0.1f) return;
            Checked.Add(Checking);
            NextSpot();
        }

        void NextSpot()
        {
            if (spots.Count == 0)
            {
                NextRoom();
                return;
            }

            Checking = spots[0];
            spots.RemoveAt(0);
            GoTarget(Checking.opening);
        }

        void BeginPursuit()
        {
            if (Current == State.Sweep && Checking != null) spots.Insert(0, Checking);
            if (Current == State.Sweep) response?.Defer(Room);
            Checking = null;
            Current = State.Pursue;
            repath = 0f;
        }

        void Pursue(FirstPersonController player)
        {
            if (Lkp == null) return;
            // GDD 13.5: arrest at OfficerCatch with a clear line. Seeing him through a shop window is not reaching him.
            if (SeesPlayer && player != null &&
                Vector3.Distance(transform.position, player.transform.position) <= EscalationRules.OfficerCatch &&
                Sight.ClearLine(eye.position, player))
            {
                heist.Arrest("The police");
                return;
            }

            if (!SeesPlayer)
            {
                unseen += Time.deltaTime;
                if (unseen >= EscalationRules.OfficerLoseSeconds)
                {
                    GiveUp();
                    return;
                }

                if (walker.Arrived()) transform.Rotate(0f, 90f * Time.deltaTime, 0f);
            }

            repath -= Time.deltaTime;
            if (repath > 0f) return;
            repath = 0.25f;
            walker.GoTo(Stand(Lkp.Value), EscalationRules.OfficerRun);
        }

        void GiveUp()
        {
            unseen = 0f;
            if (post.role == PolicePost.Role.Entry && response != null && response.TeamMayEnter)
            {
                StartSweep();
                return;
            }

            Current = State.Return;
            Travel(PostStand, EscalationRules.OfficerWalk);
        }

        void Return()
        {
            if (TravelArrived()) Current = State.Watch;
        }

        // A walk in legs. A perimeter officer goes around the building: when the straight path crosses a door, the
        // route runs through room anchors (the street, the side passage, the alley) on legs that cross none. With no
        // such route (he is inside) he takes the straight one; he holds every key.
        void Travel(Vector3 goal, float speed)
        {
            route.Clear();
            routeLeg = 0;
            routeSpeed = speed;
            Vector3 end = Stand(goal);
            if (post.role == PolicePost.Role.Perimeter) route.AddRange(OutsideRoute(Stand(transform.position), end));
            if (route.Count == 0) route.Add(end);
            walker.GoTo(route[0], speed);
        }

        bool TravelArrived()
        {
            if (!walker.Arrived()) return false;
            if (routeLeg >= route.Count - 1) return true;
            routeLeg++;
            walker.GoTo(route[routeLeg], routeSpeed);
            return false;
        }

        // Shortest route from `from` to `to` over room anchors whose every leg is a complete path through no door.
        // Empty when there is none. Dijkstra over at most a few dozen nodes, once per approach or return.
        List<Vector3> OutsideRoute(Vector3 from, Vector3 to)
        {
            var nodes = new List<Vector3> { from, to };
            if (LegLength(from, to) >= 0f) return new List<Vector3> { to };
            foreach (RoomVolume volume in RoomVolume.All)
                if (volume != null && NavMesh.SamplePosition(volume.anchor, out NavMeshHit hit, 1.5f, NavMesh.AllAreas))
                    nodes.Add(hit.position);

            int count = nodes.Count;
            var best = new float[count];
            var previous = new int[count];
            var done = new bool[count];
            for (int i = 0; i < count; i++)
            {
                best[i] = float.MaxValue;
                previous[i] = -1;
            }

            best[0] = 0f;
            for (int step = 0; step < count; step++)
            {
                int current = -1;
                for (int i = 0; i < count; i++)
                    if (!done[i] && best[i] < float.MaxValue && (current < 0 || best[i] < best[current])) current = i;
                if (current < 0 || current == 1) break;
                done[current] = true;
                for (int next = 0; next < count; next++)
                {
                    if (done[next]) continue;
                    float length = LegLength(nodes[current], nodes[next]);
                    if (length < 0f || best[current] + length >= best[next]) continue;
                    best[next] = best[current] + length;
                    previous[next] = current;
                }
            }

            var legs = new List<Vector3>();
            if (previous[1] < 0) return legs;
            for (int i = 1; i > 0; i = previous[i]) legs.Insert(0, nodes[i]);
            return legs;
        }

        // Length of a complete NavMesh path that crosses no hinged door, or -1.
        float LegLength(Vector3 a, Vector3 b)
        {
            var path = new NavMeshPath();
            if (!NavMesh.CalculatePath(a, b, NavMesh.AllAreas, path) || path.status != NavMeshPathStatus.PathComplete) return -1f;
            if (walker.FirstForbiddenDoor(path, doors, door => !door.swingAway) != null) return -1f;
            float length = 0f;
            for (int i = 1; i < path.corners.Length; i++) length += Vector3.Distance(path.corners[i - 1], path.corners[i]);
            return length;
        }

        static Vector3 Stand(Vector3 point) =>
            NavMesh.SamplePosition(point, out NavMeshHit hit, 1.5f, NavMesh.AllAreas) ? hit.position : point;
    }
}
