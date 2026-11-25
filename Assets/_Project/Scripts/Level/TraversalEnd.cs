using DryRun.Player;
using UnityEngine;

namespace DryRun.Level
{
    public sealed class TraversalEnd : MonoBehaviour, IInteractable
    {
        public enum Side { Start, End, ByNormal }

        public TraversalLink link;
        public Side side;
        public Vector3 startSideNormal = Vector3.forward;
        public string prompt = "Climb";

        public string Prompt(FirstPersonController by) => prompt;

        public void Interact(FirstPersonController by)
        {
            bool fromStart = side == Side.Start ||
                (side == Side.ByNormal && Vector3.Dot(by.transform.position - transform.position, startSideNormal) > 0f);
            link.Use(by, fromStart);
        }
    }
}
