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

        public string gatePrompt = "Lift grate";

        public string Prompt(FirstPersonController by)
        {
            if (AtShutGate) return gatePrompt;
            return Blocks(by) ? link.Lock.LockedLabel : prompt;
        }

        // The start end of a link behind a shut cover: the first act is lifting it, nothing else.
        bool AtShutGate => side == Side.Start && link.GateShut;

        public void Interact(FirstPersonController by)
        {
            if (AtShutGate)
            {
                link.LiftGate(by);
                return;
            }

            if (Blocks(by)) return;
            if (link.IsLocked) link.Lock.Unlock(false, LockOpener.Hand);

            bool fromStart = side == Side.Start ||
                (side == Side.ByNormal && Vector3.Dot(by.transform.position - transform.position, startSideNormal) > 0f);
            link.Use(by, fromStart);
        }

        public bool CanHold(FirstPersonController by, out float seconds, out string holdPrompt)
        {
            if (!AtShutGate && Blocks(by)) return LockHold.CanHold(link.Lock, by, out seconds, out holdPrompt);
            seconds = 0f;
            holdPrompt = null;
            return false;
        }

        // A locked link stops the player, except from the inside of a one-sided lock.
        bool Blocks(FirstPersonController by) => link.IsLocked && !link.Lock.OpensFromInside(by.transform.position);

        public void HoldTick(FirstPersonController by, float progress) =>
            hold.Tick(link.Lock, transform.position, by, progress, Time.deltaTime);

        public void HoldComplete(FirstPersonController by)
        {
            if (AtShutGate) return;
            hold.Complete(link.Lock, transform.position, by);
        }
    }
}
