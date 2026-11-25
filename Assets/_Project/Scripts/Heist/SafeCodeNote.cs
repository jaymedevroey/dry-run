using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class SafeCodeNote : MonoBehaviour, IInteractable
    {
        public string Prompt(FirstPersonController by) => "Read the note (safe code)";

        public void Interact(FirstPersonController by)
        {
            Inventory.Of(by).KnowsSafeCode = true;
            gameObject.SetActive(false);
        }
    }
}
