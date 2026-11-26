using System.Collections.Generic;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Heist
{
    // The night guard (GDD 13.6). No omniscience: he knows where the player is only through Sight and Noise, and his
    // last known position (LKP) changes only when he perceives the player. He holds every key.
    [RequireComponent(typeof(NavMeshAgent))]
    public sealed class Guard : MonoBehaviour, IWatcher
    {
        public enum State { Patrol, Investigate, RestorePower, Chase, Search, Respond, Post }

        public const string SawYou = "The guard saw you.";
        public const string Caught = "The guard";

        public Vector3[] route;
        public Transform eye;
        public float fov = 90f;
        public float range = 11f;
        public float patrolSpeed = 1.4f;
        public float investigateSpeed = 2.2f;
        public float respondSpeed = EscalationRules.RespondSpeed;
        public float chaseSpeed = 4.3f;
        public float waitAtPoint = 3f;
        public float searchTime = 5f;
        public float searchLook = EscalationRules.SearchLookSeconds;
        public float searchGiveUp = EscalationRules.SearchGiveUpSeconds;
        public float searchGiveUpVigilant = EscalationRules.SearchGiveUpSecondsVigilant;
        public float repairTime = 4f;
        public float catchDistance = 1.3f;
        public Vector3 post = EscalationRules.L1GuardPost;
        public float postYaw = 180f;

        public State Current { get; private set; }
        public float Meter { get; private set; }
        public int Laps { get; private set; }

        // Where he last perceived the player; null until he has.
        public Vector3? LastKnown { get; private set; }

        // After any search, and from Session.Heat >= HeatVigilantGuard: detection time x VigilantDetectionScale and the
        // longer give-up.
        public bool Vigilant { get; private set; }

        // He knows the police are coming: he raised the alarm himself (sight, his pendant) or heard a loud one.
        public bool KnowsAlarm { get; private set; }

        // The current search: where it started, seconds into it, and the rooms it sweeps in order.
        public Vector3 SearchOrigin { get; private set; }
        public float SearchElapsed { get; private set; }
        public IReadOnlyList<string> SearchRooms => searchRooms;

        public float GiveUpSeconds => Vigilant ? searchGiveUpVigilant : searchGiveUp;
        float DetectionScale => Vigilant ? EscalationRules.VigilantDetectionScale : 1f;
        float AlertSpeed => KnowsAlarm ? respondSpeed : investigateSpeed;

        struct Step
        {
            public Vector3 point;
            public HidingSpot spot;
        }

        NavMeshAgent agent;
        AgentWalker walker;
        HeistState heist;
        Door closeDoor;
        Vector3 interest;
        Vector3 respondTo;
        State resume;
        int index;
        float wait;
        float repath;
        float unseen;
        float blocked;
        bool reported;
        bool sighted;       // this investigation was started by making the player out (meter >= 0.4), not by a noise or a door
        PanicButton pendant;
        readonly List<Step> steps = new List<Step>();
        readonly List<string> searchRooms = new List<string>();
        int step;
        readonly HashSet<string> exteriorLinks = new HashSet<string>();
        readonly HashSet<Door> exteriorDoors = new HashSet<Door>();

        // GDD 13.13 #16: he never opens an exterior door (an entry) on his round, an investigation or a search. It is
        // on the alarm: opening it starts the entry delay or trips its contact, and his job is inside. At the back door
        // he stops at the shut leaf. Only a chase, already loud, takes him through one after the player.
        void Awake()
        {
            agent = GetComponent<NavMeshAgent>();
            walker = new AgentWalker(agent, door => Current == State.Chase || !exteriorDoors.Contains(door));
        }

        void OnEnable()
        {
            heist = HeistState.Instance;
            heist.Watchers.Add(this);
            heist.Guards.Add(this);
            heist.AlarmRaised += OnAlarm;
            Noise.Emitted += OnNoise;
        }

        void OnDisable()
        {
            heist.Watchers.Remove(this);
            heist.Guards.Remove(this);
            heist.AlarmRaised -= OnAlarm;
            Noise.Emitted -= OnNoise;
            Meter = 0f;
        }

        // The agent is saved disabled and switched on here, after the NavMesh has been loaded.
        void Start()
        {
            agent.enabled = true;
            if (Session.Heat >= EscalationRules.HeatVigilantGuard) Vigilant = true;
            foreach (EntryPoint entry in FindObjectsByType<EntryPoint>(FindObjectsInactive.Include))
            {
                exteriorLinks.Add(entry.name);
                Door door = entry.GetComponent<Door>();
                if (door != null) exteriorDoors.Add(door);
            }
            GoTo(route[0], patrolSpeed);
        }

        void Update()
        {
            if (!agent.isOnNavMesh) return;
            if (heist.Current == HeistState.Phase.Ended)
            {
                agent.isStopped = true;
                return;
            }

            FirstPersonController player = heist.Player;
            bool visible = false;
            float distance = range;
            if (player != null) visible = Sight.CanSee(eye.position, eye.forward, fov, range, player, out distance);
            Meter = Sight.Advance(Meter, visible, distance, range, player != null && player.IsCrouching, DetectionScale);
            if (visible)
            {
                LastKnown = player.transform.position;
                unseen = 0f;
            }
            else unseen += Time.deltaTime;

            if (Current == State.Chase) ChaseTick(player);
            else if (visible && Meter >= 1f) StartChase(player);
            else
            {
                if (visible && Meter >= 0.4f)
                {
                    Perceived(player.transform.position);
                    if (Current == State.Investigate) sighted = true;
                }
                else NoticeWorld();
                Tick(player);
            }

            // The night guard holds every key: he opens any door on his way that is not held shut.
            agent.isStopped = walker.UseDoors(Current == State.Chase);
        }

        // Sends him to look at a point (M1 entry point; the stimulus says nothing about where the player is).
        public void Investigate(Vector3 position) => InvestigateAt(position, null);

        // Starts a search from a point that is not a sighting: an alarm zone reached, a colleague's call. The LKP is
        // left as it is. Ignored during a chase.
        public void SearchFrom(Vector3 origin)
        {
            if (Current == State.Chase) return;
            StartSearch(origin);
        }

        public void OnPowerCut(Vector3 fuseBoxStand)
        {
            if (Current == State.Chase) return;
            if (Current != State.RestorePower)
                resume = Current == State.Search || Current == State.Respond || Current == State.Post ? Current : State.Patrol;
            Current = State.RestorePower;
            closeDoor = null;
            GoTo(fuseBoxStand, AlertSpeed);
        }

        // The player seen (meter >= 0.4) or heard at a point: that point becomes the LKP.
        void Perceived(Vector3 position)
        {
            LastKnown = position;
            switch (Current)
            {
                case State.Search:
                    if (Flat(position, SearchOrigin) > 1f) StartSearch(position);
                    break;
                case State.Respond:
                case State.Post:
                    StartSearch(position);
                    break;
                default:
                    InvestigateAt(position, null);
                    break;
            }
        }

        void InvestigateAt(Vector3 position, Door doorToClose)
        {
            if (Current == State.Chase) return;
            if (Current != State.Investigate) sighted = false;
            if (Current == State.Investigate && (position - interest).sqrMagnitude < 1f)
            {
                if (doorToClose != null) closeDoor = doorToClose;
                return;
            }

            if (!NavMesh.SamplePosition(position, out NavMeshHit hit, 2f, NavMesh.AllAreas)) return;
            Current = State.Investigate;
            interest = position;
            closeDoor = doorToClose;
            GoTo(hit.position, investigateSpeed);
        }

        // Signs of a break-in. Evidence, or the third open door of the night: his pendant (a silent alarm) and a search
        // from the spot. A single open door: he goes and shuts it.
        void NoticeWorld()
        {
            if (Current == State.Chase || Current == State.Post || Current == State.RestorePower) return;
            WorldState world = WorldState.Ensure();
            if (!world.TryNotice(eye.position, eye.forward, fov, range, out WorldState.Anomaly anomaly)) return;

            Vector3 spot = anomaly.point;
            if (anomaly.door != null)
            {
                Vector3 away = transform.position - spot;
                away.y = 0f;
                if (away.sqrMagnitude > 0.01f) spot += away.normalized * 1.1f;
            }

            spot.y = transform.position.y;
            if (WorldState.IsEvidence(anomaly.kind) || world.WeakSigns >= EscalationRules.OpenDoorsForReport)
            {
                Report(anomaly.point);
                StartSearch(spot);
            }
            else if (Current == State.Patrol || Current == State.Investigate)
                InvestigateAt(spot, anomaly.door);
        }

        // His panic pendant (Z8, PanicButton): a silent alarm by radio, the one path for his report. He knows he pressed
        // it; nothing on site tells the player. A guard without a pendant has nothing to report with.
        void Report(Vector3 where)
        {
            KnowsAlarm = true;
            if (reported) return;
            reported = true;
            if (pendant == null) pendant = GetComponentInChildren<PanicButton>(true);
            if (pendant != null) pendant.Press(WorldState.AlarmReason);
        }

        // A loud alarm with a source: he responds to it. Without a source: he searches from where he is.
        // A silent alarm never reaches him (the ARC does not tip off the site).
        void OnAlarm(AlarmKind kind, string reason)
        {
            if (kind != AlarmKind.Loud || Current == State.Chase || heist.Current == HeistState.Phase.Ended) return;
            KnowsAlarm = true;
            Vector3? source = heist.AlarmSource;
            if (!source.HasValue)
            {
                StartSearch(transform.position);
                return;
            }

            StartRespond(source.Value);
        }

        void StartRespond(Vector3 source)
        {
            Current = State.Respond;
            respondTo = source;
            closeDoor = null;
            blocked = 0f;
            Vector3 target = NavMesh.SamplePosition(source, out NavMeshHit hit, 3f, NavMesh.AllAreas) ? hit.position : source;
            GoTo(target, respondSpeed);
        }

        void StartChase(FirstPersonController player)
        {
            Current = State.Chase;
            closeDoor = null;
            repath = 0f;
            unseen = 0f;
            LastKnown = player.transform.position;
            KnowsAlarm = true;
            heist.RaiseAlarm(AlarmKind.Loud, SawYou, player.transform.position);
        }

        // Pursues the LKP, never the player himself: once he is out of sight the guard runs to where he last saw him.
        void ChaseTick(FirstPersonController player)
        {
            agent.speed = chaseSpeed;
            repath -= Time.deltaTime;
            if (repath <= 0f && LastKnown.HasValue)
            {
                repath = 0.25f;
                agent.SetDestination(LastKnown.Value);
            }

            // Arm's reach with nothing solid between them, glass included, and the player not hidden: caught.
            if (player != null && HidingSpot.Hiding(player) == null &&
                Flat(player.transform.position, transform.position) < catchDistance &&
                Mathf.Abs(player.transform.position.y - transform.position.y) < 1.5f && Sight.ClearLine(eye.position, player))
            {
                heist.Arrest(Caught);
                return;
            }

            if (unseen >= EscalationRules.LostContactSeconds && LastKnown.HasValue) StartSearch(LastKnown.Value);
        }

        // Search (GDD 13.6): the origin, a check of any hiding spot whose opening is within reach of the LKP, then the
        // anchors of the origin's room and the nearest rooms by the room graph, a look-around at each.
        void StartSearch(Vector3 origin)
        {
            sighted = false;
            Current = State.Search;
            SearchOrigin = origin;
            SearchElapsed = 0f;
            closeDoor = null;
            steps.Clear();
            searchRooms.Clear();

            string room = RoomOf(origin);
            searchRooms.AddRange(RoomsToSweep(room));
            steps.Add(new Step { point = origin });

            if (LastKnown.HasValue && searchRooms.Contains(RoomOf(LastKnown.Value) ?? ""))
                foreach (HidingSpot spot in HidingSpot.All)
                    if (Flat(spot.opening, LastKnown.Value) <= EscalationRules.HideCheckReach)
                        steps.Add(new Step { point = spot.opening, spot = spot });

            foreach (string name in searchRooms)
            {
                RoomVolume volume = RoomVolume.Find(name);
                if (volume != null && Vector3.Distance(volume.anchor, origin) > 1.5f) steps.Add(new Step { point = volume.anchor });
            }

            step = -1;
            NextStep();
        }

        // The origin's room first, then rooms in room-graph order, at most 1 + SearchRooms. He stays inside: a link
        // that is an entry (front and back door, hatch, window) is not his way to search, as opening it trips the alarm.
        List<string> RoomsToSweep(string room)
        {
            var result = new List<string>();
            if (string.IsNullOrEmpty(room)) return result;
            RoomGraph graph = RoomGraph.Instance;
            if (graph == null)
            {
                result.Add(room);
                return result;
            }

            var reachable = new HashSet<string> { room };
            var queue = new Queue<string>();
            queue.Enqueue(room);
            while (queue.Count > 0)
            {
                string from = queue.Dequeue();
                foreach (string next in graph.Neighbours(from))
                {
                    if (reachable.Contains(next) || exteriorLinks.Contains(graph.Via(from, next) ?? "")) continue;
                    reachable.Add(next);
                    queue.Enqueue(next);
                }
            }

            foreach (string name in graph.Nearest(room, graph.links.Length + 1))
            {
                if (!reachable.Contains(name)) continue;
                result.Add(name);
                if (result.Count >= 1 + EscalationRules.SearchRooms) break;
            }

            return result;
        }

        void NextStep()
        {
            wait = 0f;
            blocked = 0f;
            var path = new NavMeshPath();
            while (++step < steps.Count)
            {
                if (!NavMesh.SamplePosition(steps[step].point, out NavMeshHit hit, 1.5f, NavMesh.AllAreas)) continue;
                if (!NavMesh.CalculatePath(transform.position, hit.position, NavMesh.AllAreas, path) ||
                    path.status != NavMeshPathStatus.PathComplete) continue;
                walker.Follow(path, AlertSpeed);
                return;
            }

            GiveUp();
        }

        void GiveUp()
        {
            Vigilant = true;
            Resume();
        }

        void Tick(FirstPersonController player)
        {
            switch (Current)
            {
                case State.Patrol:
                    if (!Arrived())
                    {
                        wait = 0f;
                        return;
                    }

                    LookAround();
                    if (wait < waitAtPoint) return;
                    index = (index + 1) % route.Length;
                    if (index == 0) Laps++;
                    GoTo(route[index], patrolSpeed);
                    break;
                case State.Investigate:
                    // GDD 13.6, 13.13 #14: he made the player out and lost him for 2 s: a search, no alarm. It gives
                    // up to Patrol, since he knows of no alarm (Resume).
                    if (sighted && unseen >= EscalationRules.LostContactSeconds && LastKnown.HasValue)
                    {
                        StartSearch(LastKnown.Value);
                        return;
                    }

                    if (!Arrived())
                    {
                        wait = 0f;
                        return;
                    }

                    LookAround();
                    if (closeDoor != null && closeDoor.Close()) closeDoor = null;
                    if (wait >= searchTime) Resume();
                    break;
                case State.RestorePower:
                    if (!Arrived())
                    {
                        wait = 0f;
                        return;
                    }

                    wait += Time.deltaTime;
                    if (wait < repairTime) return;
                    heist.SetPower(true);
                    AfterRepair();
                    break;
                case State.Search:
                    SearchTick(player);
                    break;
                case State.Respond:
                    if (Blocked()) StartSearch(transform.position);
                    else if (Arrived()) StartSearch(respondTo);
                    break;
                case State.Post:
                    if (Arrived()) walker.Face(postYaw, 180f);
                    break;
            }
        }

        void SearchTick(FirstPersonController player)
        {
            SearchElapsed += Time.deltaTime;
            if (SearchElapsed >= GiveUpSeconds)
            {
                GiveUp();
                return;
            }

            if (Blocked())
            {
                NextStep();
                return;
            }

            if (!Arrived())
            {
                wait = 0f;
                return;
            }

            Step current = steps[step];
            if (current.spot == null)
            {
                LookAround();
                if (wait >= searchLook) NextStep();
                return;
            }

            wait += Time.deltaTime;
            walker.Face(AgentWalker.YawTo(transform.position, current.spot.volume.center), 360f);
            if (player != null && current.spot.Check(transform, player))
            {
                Meter = 1f;
                StartChase(player);
                return;
            }

            if (wait >= EscalationRules.HideCheckSeconds + 0.1f) NextStep();
        }

        // A door held shut on the way for two seconds: that step is out of reach.
        bool Blocked()
        {
            if (walker.Blocked == null)
            {
                blocked = 0f;
                return false;
            }

            blocked += Time.deltaTime;
            return blocked >= 2f;
        }

        void LookAround()
        {
            wait += Time.deltaTime;
            transform.Rotate(0f, Mathf.Cos(wait * 1.6f) * 70f * Time.deltaTime, 0f);
        }

        void AfterRepair()
        {
            switch (resume)
            {
                case State.Search:
                    StartSearch(SearchOrigin);
                    break;
                case State.Respond:
                    StartRespond(respondTo);
                    break;
                default:
                    Resume();
                    break;
            }
        }

        // Back to his routine: the fuse box while the power is off, the front door once he knows the police are
        // coming, otherwise his patrol.
        void Resume()
        {
            closeDoor = null;
            if (!heist.PowerOn)
            {
                OnPowerCut(heist.fuseBoxStand);
                return;
            }

            if (KnowsAlarm)
            {
                Current = State.Post;
                GoTo(post, AlertSpeed);
                return;
            }

            Current = State.Patrol;
            GoTo(route[index], patrolSpeed);
        }

        void OnNoise(Vector3 position, float radius)
        {
            if (heist.Current == HeistState.Phase.Ended || (Current == State.Chase && unseen <= 0f)) return;
            float distance = Vector3.Distance(transform.position, position);
            bool muffled = Physics.Linecast(transform.position + Vector3.up * 1.5f, position + Vector3.up * 0.5f,
                Sight.Mask, QueryTriggerInteraction.Ignore);
            if (distance > (muffled ? radius * 0.6f : radius)) return;
            if (Current == State.Chase) LastKnown = position;
            else Perceived(position);
        }

        static string RoomOf(Vector3 point)
        {
            RoomVolume volume = RoomVolume.At(point);
            return volume != null ? volume.roomName : null;
        }

        void GoTo(Vector3 position, float speed)
        {
            wait = 0f;
            walker.GoTo(position, speed);
        }

        bool Arrived() => walker.Arrived();

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}
