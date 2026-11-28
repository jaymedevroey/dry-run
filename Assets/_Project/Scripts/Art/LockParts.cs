using DryRun.Heist;
using UnityEngine;

namespace DryRun.Art
{
    // Batch 06: the moving parts of a lock follow it. Locked, the front door's hook bolt is thrown 19 mm and the thumb
    // turn's wing lies horizontal; unlocked, the bolt is drawn and the turn stands a quarter round. The roof hatch's
    // roof-side lever lies along the edge when latched and turns 60 degrees when unlatched.
    public sealed class LockParts : MonoBehaviour
    {
        public Lock target;
        public Transform[] parts = new Transform[0];
        public Vector3[] lockedPosition = new Vector3[0], openPosition = new Vector3[0];
        public Quaternion[] lockedRotation = new Quaternion[0], openRotation = new Quaternion[0];

        public bool ShowsLocked { get; private set; }

        void Start() => Apply();

        void LateUpdate()
        {
            if (target != null && target.IsLocked != ShowsLocked) Apply();
        }

        void Apply()
        {
            ShowsLocked = target == null || target.IsLocked;
            for (int i = 0; i < parts.Length; i++)
            {
                if (parts[i] == null) continue;
                parts[i].localPosition = ShowsLocked ? lockedPosition[i] : openPosition[i];
                parts[i].localRotation = ShowsLocked ? lockedRotation[i] : openRotation[i];
            }
        }
    }
}
