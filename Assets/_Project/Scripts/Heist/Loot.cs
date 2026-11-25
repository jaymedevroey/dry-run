using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class Loot : MonoBehaviour, IInteractable
    {
        public string label = "loot";
        public int value;
        public float load = 1f;

        public string Prompt(FirstPersonController by) => $"Take {label} ({HeistState.Money(value)})";

        public void Interact(FirstPersonController by)
        {
            if (HeistState.Instance != null) HeistState.Instance.AddLoot(value);
            Inventory inventory = Inventory.Of(by);
            if (inventory != null) inventory.AddLoad(load);
            gameObject.SetActive(false);
        }
    }
}
