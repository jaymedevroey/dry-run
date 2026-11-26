using System.Collections.Generic;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Heist
{
    // M4.05, GDD 13.5. The police side of the night, on the HeistState object at night (HeistState adds it).
    // The clock starts at the first alarm signal of the night, silent or loud; a later alarm does not restart it.
    // Stage 1, 2, 3 follow at EscalationRules.StageSeconds(stage, Session.Heat). Each stage brings one PoliceOfficer per
    // PolicePost of that stage: he gets out at the street (the post's car stand) and walks to his post. Perimeter
    // officers hold their posts; the stage-3 entry team waits for its keyholder to unset the panel, goes in by the
    // front door and sweeps the rooms in room-graph order from the showroom, sharing one queue. Nothing here ends the
    // run on a timer: an officer's arrest (HeistState.Arrest) is the only way the police end the night.
    public sealed class PoliceResponse : MonoBehaviour
    {
        public const string SweepFrom = "Showroom";
        public const float GatherSeconds = 20f;       // the team goes in when all are at their posts, or after this

        public static PoliceResponse Instance { get; private set; }

        // Seconds until the next stage arrives; 0 before the first alarm and once stage 3 is on scene.
        public float PoliceTimer =>
            alarmed && Stage < 3 ? Mathf.Max(0f, EscalationRules.StageSeconds(Stage + 1, Session.Heat) - SinceAlarm) : 0f;

        // 0 before the first officers arrive, then 1..3.
        public int Stage { get; private set; }

        // Seconds since the first alarm signal; 0 before it. Counts with Time.deltaTime only.
        public float SinceAlarm { get; private set; }

        public bool Alarmed => alarmed;

        // Any officer has the player in sight right now.
        public bool PlayerSeen
        {
            get
            {
                foreach (PoliceOfficer officer in officers)
                    if (officer != null && officer.SeesPlayer) return true;
                return false;
            }
        }

        public IReadOnlyList<PoliceOfficer> Officers => officers;

        // The entry team's keyholder has unset the panel.
        public bool KeyholderDone { get; private set; }

        readonly List<PoliceOfficer> officers = new List<PoliceOfficer>();
        readonly List<string> sweep = new List<string>();
        readonly List<string> deferred = new List<string>();
        HeistState heist;
        Transform root;
        bool alarmed;
        bool sweepBuilt;
        float entrySince = -1f;

        void OnEnable()
        {
            Instance = this;
            heist = GetComponent<HeistState>();
            if (heist != null) heist.AlarmRaised += OnAlarm;
        }

        void OnDisable()
        {
            if (heist != null) heist.AlarmRaised -= OnAlarm;
            if (Instance == this) Instance = null;
        }

        void OnAlarm(AlarmKind kind, string reason)
        {
            if (alarmed) return;
            alarmed = true;
            SinceAlarm = 0f;
        }

        void Update()
        {
            if (heist == null || !alarmed || heist.Current == HeistState.Phase.Ended) return;
            SinceAlarm += Time.deltaTime;
            while (Stage < 3 && SinceAlarm >= EscalationRules.StageSeconds(Stage + 1, Session.Heat))
            {
                Stage++;
                Arrive(Stage);
            }

            UpdateEntry();
        }

        // The posts of a stage, placed by the level package (EscapePass).
        public static PolicePost[] PostsFor(int stage)
        {
            var found = new List<PolicePost>();
            foreach (PolicePost post in FindObjectsByType<PolicePost>(FindObjectsInactive.Include))
                if (post.stage == stage) found.Add(post);
            found.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
            return found.ToArray();
        }

        void Arrive(int stage)
        {
            PolicePost[] posts = PostsFor(stage);
            if (posts.Length == 0)
            {
                Debug.LogWarning($"[DryRun] Police stage {stage} has no PolicePost in the scene: nobody arrives.");
                return;
            }

            if (root == null) root = new GameObject("Police").transform;
            foreach (PolicePost post in posts)
            {
                Vector3 stand = CarStand(post);
                if (!NavMesh.SamplePosition(stand, out NavMeshHit hit, 2f, NavMesh.AllAreas))
                {
                    Debug.LogError($"[DryRun] The car stand {stand} of police post {post.name} is not on the NavMesh.");
                    continue;
                }

                officers.Add(PoliceOfficer.Spawn(post, hit.position, root, officers.Count));
            }

            if (stage == 3) entrySince = 0f;
        }

        // The post's own car stand, else one of its stage, else one of stage 1. A level without any is a level error:
        // the officer then gets out at his post, and the error says so.
        static Vector3 CarStand(PolicePost post)
        {
            if (post.carStand != Vector3.zero) return post.carStand;
            foreach (int stage in new[] { post.stage, 1 })
                foreach (PolicePost other in PostsFor(stage))
                    if (other.carStand != Vector3.zero) return other.carStand;
            Debug.LogError($"[DryRun] No police post gives a car stand; the officer of {post.name} starts at his post.");
            return post.position;
        }

        // The keyholder comes with the van. Once the team has gathered at its posts (or GatherSeconds passed) he unsets
        // the panel with its code, as any keyholder does, and the team goes in. A panel without power has every zone dead
        // already: the team goes in, and he keeps trying the keypad until the power is back.
        void UpdateEntry()
        {
            if (entrySince < 0f || KeyholderDone) return;
            entrySince += Time.deltaTime;
            bool gathered = true;
            foreach (PoliceOfficer officer in officers)
                if (officer != null && officer.post.role == PolicePost.Role.Entry && officer.Current == PoliceOfficer.State.Approach)
                    gathered = false;
            if (!gathered && entrySince < GatherSeconds) return;
            AlarmPanel panel = AlarmPanel.Instance;
            if (panel != null && panel.IsSet && !panel.Disarm(panel.code))
            {
                if (panel.Powered) Debug.LogError("[DryRun] The keyholder's code did not unset the panel.");
                TeamMayEnter = true;
                return;
            }

            TeamMayEnter = true;
            KeyholderDone = true;
        }

        // The entry team may go in: the panel is unset, or it has no power and every zone is dead.
        public bool TeamMayEnter { get; private set; }

        // The next room of the entry team's sweep, or null when every room has been taken. Rooms behind a door the
        // officer cannot pass now are deferred and offered again once the rest is done.
        public string NextRoom(System.Func<string, bool> reachable)
        {
            BuildSweep();
            for (int i = 0; i < sweep.Count; i++)
            {
                string room = sweep[i];
                sweep.RemoveAt(i--);
                if (reachable(room)) return room;
                if (!deferred.Contains(room)) deferred.Add(room);
            }

            for (int i = 0; i < deferred.Count; i++)
            {
                if (!reachable(deferred[i])) continue;
                string room = deferred[i];
                deferred.RemoveAt(i);
                return room;
            }

            return null;
        }

        // An officer could not finish a room (a door held shut on the way): it goes back on the deferred list.
        public void Defer(string room)
        {
            if (!string.IsNullOrEmpty(room) && !deferred.Contains(room)) deferred.Add(room);
        }

        public IReadOnlyList<string> SweepOrder
        {
            get
            {
                BuildSweep();
                return sweepOrder;
            }
        }

        readonly List<string> sweepOrder = new List<string>();

        void BuildSweep()
        {
            if (sweepBuilt) return;
            sweepBuilt = true;
            if (RoomGraph.Instance != null) sweepOrder.AddRange(RoomGraph.Instance.Nearest(SweepFrom, int.MaxValue));
            else
            {
                Debug.LogError("[DryRun] No RoomGraph in the scene: the entry team sweeps the rooms in scene order.");
                foreach (RoomVolume volume in RoomVolume.All) sweepOrder.Add(volume.roomName);
            }

            sweep.AddRange(sweepOrder);
        }

        public FirstPersonController Player => heist != null ? heist.Player : null;
        public HeistState Heist => heist;
    }
}
