using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4.10, GDD 13.3. The alarm keypad inside the entry route (L1: corridor, by the back door). Interact with the
    // code known (Inventory.KnowsAlarmCode, or the AlarmCodeNote's intel id in Session.Intel) unsets the panel:
    // silent and instant. Dead without power. Its display is intel read from 2.5 m by day (zone list, BATTERY FAULT);
    // by day it takes no input from a customer.
    public sealed class Keypad : MonoBehaviour, IInteractable
    {
        public AlarmPanel panel;

        AlarmPanel Panel => panel != null ? panel : AlarmPanel.Instance;

        public string Prompt(FirstPersonController by)
        {
            AlarmPanel target = Panel;
            if (Session.Phase != LevelPhase.Night || target == null) return null;
            if (!target.Powered) return "Alarm keypad (no power)";
            if (!target.IsSet) return "Alarm keypad (unset)";
            return KnowsCode(by) ? "Enter the alarm code" : "Alarm keypad (needs the code)";
        }

        public void Interact(FirstPersonController by)
        {
            AlarmPanel target = Panel;
            if (Session.Phase != LevelPhase.Night || target == null || !target.IsSet || !KnowsCode(by)) return;
            target.Disarm(target.code);
        }

        public static bool KnowsCode(FirstPersonController by)
        {
            Inventory inventory = by != null ? Inventory.Of(by) : null;
            if (inventory != null && inventory.KnowsAlarmCode) return true;
            foreach (AlarmCodeNote note in FindObjectsByType<AlarmCodeNote>(FindObjectsInactive.Include))
            {
                var subject = note.GetComponent<IntelSubject>();
                if (subject != null && !string.IsNullOrEmpty(subject.id) && Session.Intel.Knows(subject.id)) return true;
            }

            return false;
        }
    }
}
