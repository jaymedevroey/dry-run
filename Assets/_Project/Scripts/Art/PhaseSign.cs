using UnityEngine;

namespace DryRun.Art
{
    // Batch 06: the front door's OPEN / CLOSED sign hangs by the shop's hours, not by the lock: by day OPEN faces the
    // street (rotation 0 about its cord), by night CLOSED (180).
    public sealed class PhaseSign : MonoBehaviour
    {
        public Transform sign;
        public Quaternion open;      // local rotation, OPEN to the street
        public Vector3 axis = Vector3.up;

        public bool ShowsOpen { get; private set; }

        void Awake() => Apply();

        void LateUpdate()
        {
            if (ShowsOpen != (Session.Phase == LevelPhase.Day)) Apply();
        }

        void Apply()
        {
            ShowsOpen = Session.Phase == LevelPhase.Day;
            if (sign != null) sign.localRotation = ShowsOpen ? open : open * Quaternion.AngleAxis(180f, axis);
        }
    }
}
