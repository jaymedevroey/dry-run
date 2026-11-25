using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // A key card on a guard's belt. Only liftable from behind. Lives on a small trigger collider on the
    // Default layer, because the guard itself is on the layer the interactor ignores.
    public sealed class Pickpocket : MonoBehaviour, IInteractable
    {
        public Transform owner;
        public int level = 2;

        public bool Taken { get; private set; }

        Transform Owner => owner != null ? owner : transform.parent;

        public bool FromBehind(FirstPersonController by)
        {
            if (Owner == null) return false;
            Vector3 toPlayer = by.transform.position - Owner.position;
            toPlayer.y = 0f;
            return Vector3.Dot(Owner.forward, toPlayer.normalized) < -0.3f;
        }

        public string Prompt(FirstPersonController by) =>
            Taken || Session.Phase == LevelPhase.Day ? null : FromBehind(by) ? $"Lift key card (level {level})" : "Key card on the belt (get behind)";

        public void Interact(FirstPersonController by)
        {
            if (Taken || Session.Phase == LevelPhase.Day || !FromBehind(by)) return;
            Taken = true;
            Inventory.Of(by).AddKeyCard(level);
        }
    }
}
