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

        public string Prompt(FirstPersonController by) => Blocks(by) ? Barrier(by).LockedLabel : prompt;

        public void Interact(FirstPersonController by)
        {
            if (Blocks(by)) return;
            Lock barrier = Barrier(by);
            if (barrier != null && barrier.IsLocked) barrier.Unlock(false, LockOpener.Hand);
            // M6-L1: a second barrier behind the first (TraversalLink.barriers) still holds the way.
            if (link.IsLocked) return;

            bool fromStart = side == Side.Start ||
                (side == Side.ByNormal && Vector3.Dot(by.transform.position - transform.position, startSideNormal) > 0f);
            link.Use(by, fromStart);
        }

        public bool CanHold(FirstPersonController by, out float seconds, out string holdPrompt)
        {
            if (Blocks(by)) return LockHold.CanHold(Barrier(by), by, out seconds, out holdPrompt);
            seconds = 0f;
            holdPrompt = null;
            return false;
        }

        // A locked link stops the player, except from the inside of a one-sided lock.
        bool Blocks(FirstPersonController by)
        {
            Lock barrier = Barrier(by);
            return barrier != null && barrier.IsLocked && !barrier.OpensFromInside(by.transform.position);
        }

        // The lock in the player's way: the link's own one, or of several barriers the first from his side.
        Lock Barrier(FirstPersonController by) => link.BarrierFacing(by.transform.position);

        public void HoldTick(FirstPersonController by, float progress) =>
            hold.Tick(Barrier(by), transform.position, by, progress, Time.deltaTime);

        public void HoldComplete(FirstPersonController by) => hold.Complete(Barrier(by), transform.position, by);
    }
}
