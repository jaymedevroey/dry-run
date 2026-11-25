using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class Getaway : MonoBehaviour, IInteractable
    {
        public string Prompt(FirstPersonController by)
        {
            int loot = HeistState.Instance.Loot;
            return loot > 0 ? $"Drive off with {HeistState.Money(loot)}" : "Drive off empty-handed";
        }

        public void Interact(FirstPersonController by) => HeistState.Instance.Leave();
    }
}
