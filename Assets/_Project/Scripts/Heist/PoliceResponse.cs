using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract, owned by the police package (M4.05). GDD 13.5.
    // The police side of the night. Added to the HeistState object at night by HeistState itself.
    // Now: the M1 police timer, moved here unchanged so that HeistState and the police can be built in parallel:
    // the first alarm starts policeSeconds and its expiry fails the run.
    // The police package replaces that with the stages: Stage 1..3 at EscalationRules.StageSeconds(stage, heat)
    // after the first alarm signal, officers spawned at the PolicePosts of their stage, arrest through
    // HeistState.Arrest, and PlayerSeen for the outcome (seen by police while leaving: Identified).
    public sealed class PoliceResponse : MonoBehaviour
    {
        public static PoliceResponse Instance { get; private set; }

        public float policeSeconds = 45f;   // M1 rule, removed by the police package

        public float PoliceTimer { get; private set; }

        // 0 before the first officers arrive, then 1..3.
        public int Stage => 0;

        // Seconds since the first alarm signal; 0 before it.
        public float SinceAlarm { get; private set; }

        // Any officer has the player in sight right now.
        public bool PlayerSeen => false;

        HeistState heist;
        bool alarmed;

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
            PoliceTimer = policeSeconds;
        }

        void Update()
        {
            if (heist == null || !alarmed || heist.Current != HeistState.Phase.Alarm) return;
            SinceAlarm += Time.deltaTime;
            PoliceTimer -= Time.deltaTime;
            if (PoliceTimer <= 0f) heist.Fail("The police arrived before you got out.");
        }

        // The posts of a stage, placed by the level package (EscapePass).
        public static PolicePost[] PostsFor(int stage)
        {
            var found = new System.Collections.Generic.List<PolicePost>();
            foreach (PolicePost post in FindObjectsByType<PolicePost>(FindObjectsInactive.Include))
                if (post.stage == stage) found.Add(post);
            return found.ToArray();
        }
    }
}
