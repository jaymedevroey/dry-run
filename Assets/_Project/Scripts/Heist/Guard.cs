using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Heist
{
    [RequireComponent(typeof(NavMeshAgent))]
    public sealed class Guard : MonoBehaviour, IWatcher
    {
        public enum State { Patrol, Investigate, RestorePower, Chase }

        public Vector3[] route;
        public Transform eye;
        public float fov = 90f;
        public float range = 11f;
        public float patrolSpeed = 1.4f;
        public float investigateSpeed = 2.2f;
        public float chaseSpeed = 4.3f;
        public float waitAtPoint = 3f;
        public float searchTime = 5f;
        public float repairTime = 4f;
        public float catchDistance = 1.3f;

        public State Current { get; private set; }
        public float Meter { get; private set; }
        public int Laps { get; private set; }

        NavMeshAgent agent;
        HeistState heist;
        Door opened;
        Door closeDoor;
        Vector3 interest;
        int index;
        float wait;
        float repath;

        void Awake() => agent = GetComponent<NavMeshAgent>();

        void OnEnable()
        {
            heist = HeistState.Instance;
            heist.Watchers.Add(this);
            heist.Guards.Add(this);
            Noise.Emitted += OnNoise;
        }

        void OnDisable()
        {
            heist.Watchers.Remove(this);
            heist.Guards.Remove(this);
            Noise.Emitted -= OnNoise;
            Meter = 0f;
        }

        // The agent is saved disabled and switched on here, after the NavMesh has been loaded.
        void Start()
        {
            agent.enabled = true;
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
            bool visible = Sight.CanSee(eye.position, eye.forward, fov, range, player, out float distance);
            Meter = Sight.Advance(Meter, visible, distance, range, player.IsCrouching);

            if (heist.Current == HeistState.Phase.Stealth && Meter >= 1f) heist.RaiseAlarm("The guard saw you.");

            if (heist.Current == HeistState.Phase.Alarm) Chase(player, visible);
            else
            {
                if (visible && Meter >= 0.4f) Investigate(player.transform.position);
                else NoticeWorld();
                Tick();
            }

            HandleDoors();
        }

        public void Investigate(Vector3 position) => InvestigateAt(position, null);

        void InvestigateAt(Vector3 position, Door doorToClose)
        {
            if (Current == State.Chase) return;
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

        // Signs of a break-in: an open door that should be shut, a missing item, a forced lock.
        void NoticeWorld()
        {
            if (heist.Current != HeistState.Phase.Stealth) return;
            if (Current != State.Patrol && Current != State.Investigate) return;
            if (!WorldState.Ensure().TryNotice(eye.position, eye.forward, fov, range, out WorldState.Anomaly anomaly)) return;

            Vector3 spot = anomaly.point;
            if (anomaly.door != null)
            {
                Vector3 away = transform.position - spot;
                away.y = 0f;
                if (away.sqrMagnitude > 0.01f) spot += away.normalized * 1.1f;
            }

            spot.y = transform.position.y;
            InvestigateAt(spot, anomaly.kind == WorldState.Kind.OpenDoor ? anomaly.door : null);
        }

        public void OnPowerCut(Vector3 fuseBoxStand)
        {
            if (Current == State.Chase) return;
            Current = State.RestorePower;
            closeDoor = null;
            GoTo(fuseBoxStand, investigateSpeed);
        }

        void Tick()
        {
            if (!Arrived())
            {
                wait = 0f;
                return;
            }

            wait += Time.deltaTime;
            transform.Rotate(0f, Mathf.Cos(wait * 1.6f) * 70f * Time.deltaTime, 0f);

            switch (Current)
            {
                case State.Patrol:
                    if (wait < waitAtPoint) return;
                    index = (index + 1) % route.Length;
                    if (index == 0) Laps++;
                    GoTo(route[index], patrolSpeed);
                    break;
                case State.Investigate:
                    if (closeDoor != null && closeDoor.Close()) closeDoor = null;
                    if (wait >= searchTime) Resume();
                    break;
                case State.RestorePower:
                    if (wait < repairTime) return;
                    heist.SetPower(true);
                    Resume();
                    break;
            }
        }

        void Resume()
        {
            if (!heist.PowerOn)
            {
                OnPowerCut(heist.fuseBoxStand);
                return;
            }

            Current = State.Patrol;
            closeDoor = null;
            GoTo(route[index], patrolSpeed);
        }

        void Chase(FirstPersonController player, bool visible)
        {
            Current = State.Chase;
            agent.speed = chaseSpeed;
            repath -= Time.deltaTime;
            if (repath <= 0f)
            {
                repath = 0.25f;
                agent.SetDestination(player.transform.position);
            }

            Vector3 gap = player.transform.position - transform.position;
            if (visible && gap.magnitude < catchDistance) heist.Fail("The guard caught you.");
        }

        void OnNoise(Vector3 position, float radius)
        {
            if (heist.Current != HeistState.Phase.Stealth) return;
            float distance = Vector3.Distance(transform.position, position);
            bool muffled = Physics.Linecast(transform.position + Vector3.up * 1.5f, position + Vector3.up * 0.5f,
                Sight.Mask, QueryTriggerInteraction.Ignore);
            if (distance <= (muffled ? radius * 0.6f : radius)) Investigate(position);
        }

        // Guards open the door in front of them, wait for it, and close it again once they are through.
        void HandleDoors()
        {
            bool waiting = false;
            Vector3 heading = agent.steeringTarget - transform.position;
            heading.y = 0f;

            if (agent.hasPath && heading.sqrMagnitude > 0.01f &&
                Physics.Raycast(transform.position + Vector3.up, heading.normalized, out RaycastHit hit, 1.1f,
                    Sight.Mask, QueryTriggerInteraction.Collide))
            {
                Door door = hit.collider.GetComponentInParent<Door>();
                if (door != null && door.swingAway)
                {
                    if (!door.IsOpen)
                    {
                        if (opened != null && opened != door) opened.Close();
                        door.Open(transform.position);
                        opened = door;
                        WorldState.Ensure().MarkAiOpened(door);
                    }

                    waiting = door.IsMoving;
                }
            }

            if (opened != null && !opened.IsMoving && Current != State.Chase &&
                Vector3.Distance(transform.position, opened.DoorwayCenter) > 1.6f)
            {
                if (opened.Close()) opened = null;
            }

            agent.isStopped = waiting;
        }

        void GoTo(Vector3 position, float speed)
        {
            wait = 0f;
            agent.speed = speed;
            agent.SetDestination(position);
        }

        bool Arrived() => !agent.pathPending && agent.remainingDistance <= agent.stoppingDistance + 0.2f;
    }
}
