using UnityEngine;

namespace DryRun.Heist
{
    // Sits on anything that can be locked: a door root, a hatch, a window, the safe.
    public sealed class Lock : MonoBehaviour
    {
        public int tier = 1;              // 1..3
        public int keyLevel;              // 0: no card opens it; N: a card of level >= N opens it at once
        public bool glazing;              // glass: cut or smashed, never picked
        public bool startsLocked = true;

        public bool IsLocked { get; private set; }
        public bool WasForced { get; private set; }

        void Awake() => IsLocked = startsLocked;

        public float SecondsWith(ToolDef tool)
        {
            if (tool == null || !IsLocked) return 0f;
            return glazing ? tool.glazingSeconds : tool.SecondsFor(tier);
        }

        public bool OpensWithCard(int cardLevel) => keyLevel > 0 && cardLevel >= keyLevel;

        // Forced means it leaves visible damage that security can notice.
        public void Unlock(bool forced)
        {
            IsLocked = false;
            WasForced |= forced;
        }
    }
}
