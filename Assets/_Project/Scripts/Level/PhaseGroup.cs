using UnityEngine;

namespace DryRun.Level
{
    // The object and everything under it exist in one phase only. It switches itself off before anything under it wakes.
    [DefaultExecutionOrder(-1000)]
    public sealed class PhaseGroup : MonoBehaviour
    {
        public LevelPhase phase;

        void Awake()
        {
            if (Session.Phase != phase) gameObject.SetActive(false);
        }
    }
}
