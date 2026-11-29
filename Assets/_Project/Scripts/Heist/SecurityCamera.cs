using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // Sweeps left and right. The beam is the view cone, so what is lit is what it sees; it sees through glass.
    // Night: making the player out raises a silent alarm (remotely monitored CCTV, GDD 13.2): nothing on site changes,
    // the beam turning red is the only tell. Day: it reports to the Recon, which decides by the zone he is in.
    // Planning: it does not run.
    public sealed class SecurityCamera : MonoBehaviour, IWatcher
    {
        public Transform head;
        public Light beam;
        public float baseYaw;
        public float pitch = 25f;
        public float sweep = 30f;
        public float period = 9f;
        public float fov = 55f;
        public float range = 9f;

        public const string Reason = "A camera saw you.";

        public float Meter { get; private set; }

        static readonly Color Idle = new Color(1f, 0.95f, 0.82f);
        static readonly Color Seeing = new Color(1f, 0.2f, 0.15f);

        HeistState heist;

        void OnEnable()
        {
            heist = HeistState.Instance;
            heist.Watchers.Add(this);
        }

        void OnDisable()
        {
            heist.Watchers.Remove(this);
            Meter = 0f;
        }

        void Update()
        {
            if (Session.Phase == LevelPhase.Planning)
            {
                Meter = 0f;
                return;
            }

            // The beam is a night read of the view cone; with the shop lights on it would only wash the room out.
            beam.enabled = heist.PowerOn && Session.Phase == LevelPhase.Night;
            if (!heist.PowerOn || heist.Current == HeistState.Phase.Ended)
            {
                Meter = 0f;
                return;
            }

            // The sweep runs from the scene load, the same in every run (lesson 12), not from the global clock.
            float yaw = baseYaw + Mathf.Sin(Time.timeSinceLevelLoad * 2f * Mathf.PI / period) * sweep;
            head.rotation = Quaternion.Euler(pitch, yaw, 0f);

            bool visible = Sight.CanSee(head.position, head.forward, fov, range, heist.Player, out float distance);
            // By day a customer in a public zone is seen by nothing (GDD 12): nothing builds up there, as for staff
            // (Civilian.Perceive). Otherwise a player who browsed in its view carried a full meter through the staff
            // door and was reported the frame his feet crossed it, without the time to detect (M6-start-capture).
            bool counts = visible && (Session.Phase == LevelPhase.Night || Recon.ZoneOf(heist.Player.transform.position) != ZoneAccess.Public);
            Meter = Sight.Advance(Meter, counts, distance, range, heist.Player.IsCrouching);
            beam.color = visible ? Seeing : Idle;
            if (Meter < 1f) return;

            if (Session.Phase == LevelPhase.Night) heist.RaiseAlarm(AlarmKind.Silent, Reason, head.position);
            else if (visible && Recon.Instance != null) Recon.Instance.ReportSeen(Recon.ZoneOf(heist.Player.transform.position), name);
        }
    }
}
