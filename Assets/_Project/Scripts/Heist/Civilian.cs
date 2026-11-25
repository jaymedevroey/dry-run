using System;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Heist
{
    // Day people: customers browse, staff work their posts, the day guard stands at the door. M3.03.
    // Staff and guards who make the player out in a zone he may not be in call Recon.ReportSeen; customers never do.
    // Everything it needs (agent, collider, eye) it adds itself, so CivilianFactory.Create plus a routine is enough.
    public sealed class Civilian : MonoBehaviour, IWatcher
    {
        public enum Role { Customer, Staff, Guard }

        [Serializable]
        public struct Stop
        {
            public Vector3 position;
            public float facing;     // yaw in degrees while standing here
            public float seconds;    // how long before moving on
        }

        public const float TurnSpeed = 360f;

        public Role role;
        public Stop[] routine;       // walked in order, then from the start again
        public float fov = 100f;
        public float range = 9f;
        public float walkSpeed = 1.4f;    // staff and the day guard: the night guard's patrol pace
        public float strollSpeed = 1.0f;  // customers browse
        public Transform eye;

        public float Meter { get; private set; }
        public bool InView { get; private set; }        // the player is in this person's cone, in range, unoccluded
        public bool Confronting { get; private set; }   // stopped and facing the player he warned
        public bool Dwelling { get; private set; }
        public int StopIndex { get; private set; }
        public int Laps { get; private set; }
        public int Skipped { get; private set; }        // stops given up because a locked door was in the way
        public float Speed => role == Role.Customer ? strollSpeed : walkSpeed;

        // Staff and the day guard carry cards and keys; a customer never goes through a locked door, open or shut.
        public bool MayPass(Door door) => role != Role.Customer || !door.IsLocked;

        public event Action<int> ReachedStop;

        NavMeshAgent agent;
        AgentWalker walker;
        NavMeshPath path;
        Door[] doors;
        FirstPersonController player;
        HeistState heist;
        float dwell;
        bool started;

        void Awake() => Rig();

        // Idempotent: the factory calls it in the editor so the parts are saved with the scene; Awake covers the rest.
        public void Rig()
        {
            agent = GetComponent<NavMeshAgent>();
            if (agent == null)
            {
                agent = gameObject.AddComponent<NavMeshAgent>();
                agent.enabled = false;
                agent.radius = 0.35f;
                agent.height = 1.8f;
                agent.angularSpeed = TurnSpeed;
                agent.acceleration = 20f;
                agent.stoppingDistance = 0.05f;
                agent.obstacleAvoidanceType = ObstacleAvoidanceType.NoObstacleAvoidance;
            }

            if (GetComponent<Rigidbody>() == null) gameObject.AddComponent<Rigidbody>().isKinematic = true;

            if (GetComponentInChildren<Collider>() == null)
            {
                var capsule = gameObject.AddComponent<CapsuleCollider>();
                capsule.center = new Vector3(0f, 0.9f, 0f);
                capsule.height = 1.8f;
                capsule.radius = 0.3f;
            }

            if (eye == null)
            {
                eye = transform.Find("Eye");
                if (eye == null)
                {
                    eye = new GameObject("Eye").transform;
                    eye.SetParent(transform, false);
                    eye.localPosition = new Vector3(0f, 1.6f, 0.3f);
                }
            }
        }

        // The HUD's awareness reads every IWatcher. Registered from Start on, because a civilian made at runtime gets
        // its role after AddComponent has already run OnEnable.
        void OnEnable()
        {
            if (walker != null) Register();
        }

        void Register()
        {
            heist = HeistState.Instance;
            if (role != Role.Customer && heist != null && !heist.Watchers.Contains(this)) heist.Watchers.Add(this);
        }

        void OnDisable()
        {
            if (heist != null) heist.Watchers.Remove(this);
            heist = null;
            Meter = 0f;
            InView = false;
            Confronting = false;
        }

        // The agent is saved disabled and switched on here, after the NavMesh has been loaded.
        void Start()
        {
            walker = new AgentWalker(agent, MayPass);
            path = new NavMeshPath();
            doors = FindObjectsByType<Door>(FindObjectsInactive.Exclude);
            agent.enabled = true;
            Register();
        }

        void Update()
        {
            if (!agent.isOnNavMesh || routine == null || routine.Length == 0) return;
            if (!started)
            {
                started = true;
                Head(0);
            }

            Perceive();
            if (Confronting) walker.Face(AgentWalker.YawTo(transform.position, player.transform.position), TurnSpeed);
            else Walk();

            bool waiting = walker.UseDoors(false);
            if (walker.Blocked != null && !Dwelling && !Confronting) Next();
            agent.isStopped = waiting || Confronting || Dwelling;
        }

        void Walk()
        {
            if (!Dwelling)
            {
                if (!walker.Arrived()) return;
                Dwelling = true;
                dwell = 0f;
                ReachedStop?.Invoke(StopIndex);
            }

            Stop stop = routine[StopIndex];
            walker.Face(stop.facing, TurnSpeed);
            dwell += Time.deltaTime;
            if (dwell >= stop.seconds) Next();
        }

        void Next()
        {
            int next = (StopIndex + 1) % routine.Length;
            if (next == 0) Laps++;
            Head(next);
        }

        // Sets off for the stop at index, or the first stop after it that can be reached without a door this person
        // may not pass. Gives up for this frame if none can.
        void Head(int index)
        {
            for (int tries = 0; tries < routine.Length; tries++)
            {
                int i = (index + tries) % routine.Length;
                if (tries > 0 && i == 0) Laps++;
                StopIndex = i;
                Dwelling = false;
                if (agent.CalculatePath(routine[i].position, path) && path.status == NavMeshPathStatus.PathComplete &&
                    walker.FirstForbiddenDoor(path, doors, MayPass) == null && walker.Follow(path, Speed))
                    return;
                Skipped++;
            }

            agent.ResetPath();
            Dwelling = true;
            dwell = 0f;
        }

        // The one perception rule (Sight) and the recon ruleset (Recon). In a public zone the player is a customer
        // and nothing builds up. No Recon (night, planning) or a visit that is over: nobody watches.
        void Perceive()
        {
            Recon recon = Recon.Instance;
            if (role == Role.Customer || recon == null || recon.Over || !FindPlayer())
            {
                Meter = 0f;
                InView = false;
                Confronting = false;
                return;
            }

            InView = Sight.CanSee(eye.position, eye.forward, fov, range, player, out float distance);
            ZoneAccess zone = Recon.ZoneOf(player.transform.position);
            Meter = Sight.Advance(Meter, InView && zone != ZoneAccess.Public, distance, range, player.IsCrouching);
            if (Meter >= 1f) recon.ReportSeen(zone, name);

            // The witness of a warning stops and keeps his eyes on the player while he can see him.
            Confronting = InView && recon.Current == Recon.State.Warned && (recon.LastWitness == name || Meter >= 1f);
        }

        bool FindPlayer()
        {
            if (player == null) player = FindAnyObjectByType<FirstPersonController>();
            return player != null;
        }
    }

    public static class CivilianFactory
    {
        // A standing body with a Civilian on it. Root and body sit on the player layer so sight lines pass through
        // people the way they do through guards.
        public static Civilian Create(string name, Transform parent, Vector3 position, Civilian.Role role, Material material)
        {
            var root = new GameObject(name) { layer = PlayerFactory.PlayerLayer };
            root.transform.SetParent(parent, false);
            root.transform.position = position;

            GameObject body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            body.name = "Body";
            body.layer = PlayerFactory.PlayerLayer;
            body.transform.SetParent(root.transform, false);
            body.transform.localPosition = new Vector3(0f, 0.9f, 0f);
            body.transform.localScale = new Vector3(0.6f, 0.9f, 0.6f);
            if (material != null) body.GetComponent<Renderer>().sharedMaterial = material;

            var civilian = root.AddComponent<Civilian>();
            civilian.role = role;
            civilian.Rig();
            return civilian;
        }
    }
}
