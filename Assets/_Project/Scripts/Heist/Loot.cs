using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class Loot : MonoBehaviour, IInteractable
    {
        public string label = "loot";
        public int value;
        public float load = 1f;

        // By day the player is a customer: nothing can be taken.
        public string Prompt(FirstPersonController by) =>
            Session.Phase != LevelPhase.Day ? $"Take {label} ({HeistState.Money(value)})" : null;

        public void Interact(FirstPersonController by)
        {
            if (Session.Phase == LevelPhase.Day) return;
            if (HeistState.Instance != null) HeistState.Instance.AddLoot(value);
            Inventory inventory = Inventory.Of(by);
            if (inventory != null) inventory.AddLoad(load);
            gameObject.SetActive(false);
        }
    }
}
