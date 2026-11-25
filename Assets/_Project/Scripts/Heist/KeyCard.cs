using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class KeyCard : MonoBehaviour, IInteractable
    {
        public int level = 1;

        public string Prompt(FirstPersonController by) => Session.Phase != LevelPhase.Day ? $"Take key card (level {level})" : null;

        public void Interact(FirstPersonController by)
        {
            if (Session.Phase == LevelPhase.Day) return;
            Inventory.Of(by).AddKeyCard(level);
            gameObject.SetActive(false);
        }
    }
}
