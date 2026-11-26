using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4.10, GDD 13.3. The closing checklist on the staff room board: the alarm code and which openings staff check at
    // closing. Read by day through the Observer (intel, closeOnly); read at night by Interact, which sets
    // Inventory.KnowsAlarmCode. Like SafeCodeNote, except that the checklist stays on the board: it is the staff's.
    public sealed class AlarmCodeNote : MonoBehaviour, IInteractable
    {
        public string Prompt(FirstPersonController by)
        {
            if (Session.Phase != LevelPhase.Night) return null;
            return Inventory.Of(by).KnowsAlarmCode ? "Closing checklist (alarm code known)" : "Read the closing checklist (alarm code)";
        }

        public void Interact(FirstPersonController by)
        {
            if (Session.Phase != LevelPhase.Night) return;
            Inventory.Of(by).KnowsAlarmCode = true;
        }
    }
}
