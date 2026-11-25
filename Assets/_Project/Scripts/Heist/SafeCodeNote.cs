using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public sealed class SafeCodeNote : MonoBehaviour, IInteractable
    {
        // By day the note is learned by looking at it (Observer), not taken.
        public string Prompt(FirstPersonController by) => Session.Phase != LevelPhase.Day ? "Read the note (safe code)" : null;

        public void Interact(FirstPersonController by)
        {
            if (Session.Phase == LevelPhase.Day) return;
            Inventory.Of(by).KnowsSafeCode = true;
            gameObject.SetActive(false);
        }
    }
}
