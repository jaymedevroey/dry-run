using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // Night: drive off and end the run. Day: the way out of the visit.
    public sealed class Getaway : MonoBehaviour, IInteractable
    {
        public string Prompt(FirstPersonController by)
        {
            if (Session.Phase == LevelPhase.Day) return Recon.Instance != null && !Recon.Instance.Over ? "Leave" : null;
            int loot = HeistState.Instance.Loot;
            return loot > 0 ? $"Drive off with {HeistState.Money(loot)}" : "Drive off empty-handed";
        }

        public void Interact(FirstPersonController by)
        {
            if (Session.Phase == LevelPhase.Day)
            {
                if (Recon.Instance != null) Recon.Instance.Leave();
            }
            else HeistState.Instance.Leave();
        }
    }
}
