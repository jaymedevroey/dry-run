using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // Needs a Lock (tier 3) on the same object. Opens with the code at once, or with the drill over time.
    // Its contents stay inactive until it opens.
    [RequireComponent(typeof(Lock))]
    public sealed class Safe : MonoBehaviour, IHoldInteractable
    {
        public GameObject[] contents;

        public bool IsOpen { get; private set; }

        readonly LockHold hold = new LockHold();
        Lock safeLock;

        void Awake()
        {
            safeLock = GetComponent<Lock>();
            SetContents(false);
        }

        public string Prompt(FirstPersonController by)
        {
            if (IsOpen || Session.Phase == LevelPhase.Day) return null;
            return Inventory.Of(by).KnowsSafeCode ? "Enter the safe code" : "Safe (needs the code or a drill)";
        }

        public void Interact(FirstPersonController by)
        {
            if (!IsOpen && Session.Phase != LevelPhase.Day && Inventory.Of(by).KnowsSafeCode) Open(false);
        }

        public bool CanHold(FirstPersonController by, out float seconds, out string prompt)
        {
            if (IsOpen || Session.Phase == LevelPhase.Day || Inventory.Of(by).KnowsSafeCode)
            {
                seconds = 0f;
                prompt = null;
                return false;
            }

            return LockHold.CanHold(safeLock, by, out seconds, out prompt);
        }

        public void HoldTick(FirstPersonController by, float progress) =>
            hold.Tick(safeLock, transform.position, by, progress, Time.deltaTime);

        public void HoldComplete(FirstPersonController by)
        {
            if (IsOpen || Session.Phase == LevelPhase.Day || !hold.Complete(safeLock, transform.position, by)) return;
            Open(safeLock.WasForced);
        }

        void Open(bool forced)
        {
            IsOpen = true;
            safeLock.Unlock(forced);
            SetContents(true);
        }

        void SetContents(bool active)
        {
            if (contents == null) return;
            foreach (GameObject item in contents)
                if (item != null) item.SetActive(active);
        }
    }
}
