using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Level
{
    public sealed class TraversalEnd : MonoBehaviour, IHoldInteractable
    {
        public enum Side { Start, End, ByNormal }

        public TraversalLink link;
        public Side side;
        public Vector3 startSideNormal = Vector3.forward;
        public string prompt = "Climb";

        readonly LockHold hold = new LockHold();

        public string Prompt(FirstPersonController by) => link.IsLocked ? link.Lock.LockedLabel : prompt;

        public void Interact(FirstPersonController by)
        {
            if (link.IsLocked) return;

            bool fromStart = side == Side.Start ||
                (side == Side.ByNormal && Vector3.Dot(by.transform.position - transform.position, startSideNormal) > 0f);
            link.Use(by, fromStart);
        }

        public bool CanHold(FirstPersonController by, out float seconds, out string holdPrompt) =>
            LockHold.CanHold(link.Lock, by, out seconds, out holdPrompt);

        public void HoldTick(FirstPersonController by, float progress) =>
            hold.Tick(link.Lock, transform.position, by, progress, Time.deltaTime);

        public void HoldComplete(FirstPersonController by) => hold.Complete(link.Lock, transform.position, by);
    }
}
