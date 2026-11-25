using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class FuseBox : MonoBehaviour, IInteractable
    {
        public string Prompt(FirstPersonController by)
        {
            if (Session.Phase == LevelPhase.Day) return null;
            return HeistState.Instance.PowerOn ? "Cut the power" : "The power is out";
        }

        public void Interact(FirstPersonController by)
        {
            if (Session.Phase != LevelPhase.Day) HeistState.Instance.SetPower(false);
        }
    }
}
