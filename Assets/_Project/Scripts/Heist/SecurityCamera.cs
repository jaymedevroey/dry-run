using UnityEngine;

namespace DryRun.Heist
{
    // Sweeps left and right. The beam is the view cone, so what is lit is what it sees.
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
            beam.enabled = heist.PowerOn;
            if (!heist.PowerOn || heist.Current == HeistState.Phase.Ended)
            {
                Meter = 0f;
                return;
            }

            float yaw = baseYaw + Mathf.Sin(Time.time * 2f * Mathf.PI / period) * sweep;
            head.rotation = Quaternion.Euler(pitch, yaw, 0f);

            bool visible = Sight.CanSee(head.position, head.forward, fov, range, heist.Player, out float distance);
            Meter = Sight.Advance(Meter, visible, distance, range, heist.Player.IsCrouching);
            beam.color = visible ? Seeing : Idle;
            if (Meter >= 1f) heist.RaiseAlarm("A camera saw you.");
        }
    }
}
