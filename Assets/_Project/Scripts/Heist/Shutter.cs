using UnityEngine;

namespace DryRun.Heist
{
    // M4.04, GDD 13.4. A motorised security grille (L1: inside each shop window). Drops over
    // EscalationRules.GrilleDropSeconds while lockdown is commanded with mains power on; without power it stays where it
    // is and carries on when power returns. It does not rise again by itself (a keyholder resets it). The leaf carries
    // the collider: down, it blocks reach and passage through the opening it covers.
    public sealed class Shutter : MonoBehaviour
    {
        public Transform leaf;
        public Vector3 upPosition;      // local
        public Vector3 downPosition;    // local

        public bool IsDown => progress >= 1f;
        public float Progress => progress;    // 0 up, 1 down

        float progress;

        void OnEnable() => Place();

        void Update()
        {
            HeistState state = HeistState.Instance;
            if (progress >= 1f || state == null || !state.LockdownEngaged || !state.PowerOn) return;
            progress = Mathf.Min(1f, progress + Time.deltaTime / EscalationRules.GrilleDropSeconds);
            Place();
        }

        void Place()
        {
            if (leaf == null) return;
            leaf.localPosition = Vector3.Lerp(upPosition, downPosition, progress);
            Physics.SyncTransforms();
        }
    }
}
