using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class KeyCard : MonoBehaviour, IInteractable
    {
        public int level = 1;

        public string Prompt(FirstPersonController by) => $"Take key card (level {level})";

        public void Interact(FirstPersonController by)
        {
            Inventory.Of(by).AddKeyCard(level);
            gameObject.SetActive(false);
        }
    }
}
