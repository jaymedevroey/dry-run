using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class Loot : MonoBehaviour, IInteractable
    {
        public string label = "loot";
        public int value;

        public string Prompt(FirstPersonController by) => $"Take {label} ({HeistState.Money(value)})";

        public void Interact(FirstPersonController by)
        {
            HeistState.Instance.AddLoot(value);
            gameObject.SetActive(false);
        }
    }
}
