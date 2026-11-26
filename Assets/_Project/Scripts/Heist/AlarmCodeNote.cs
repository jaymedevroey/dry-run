using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the alarm package (M4.10). GDD 13.3.
    // The closing checklist on the staff room board: the alarm code and which openings staff check at closing.
    // Read by day through the Observer (intel, closeOnly); read at night by Interact, which sets
    // Inventory.KnowsAlarmCode. Like SafeCodeNote.
    public sealed class AlarmCodeNote : MonoBehaviour, IInteractable
    {
        public string Prompt(FirstPersonController by) => null;

        public void Interact(FirstPersonController by) { }
    }
}
