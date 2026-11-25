using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class FuseBox : MonoBehaviour, IInteractable
    {
        public string Prompt(FirstPersonController by) =>
            HeistState.Instance.PowerOn ? "Cut the power" : "The power is out";

        public void Interact(FirstPersonController by) => HeistState.Instance.SetPower(false);
    }
}
