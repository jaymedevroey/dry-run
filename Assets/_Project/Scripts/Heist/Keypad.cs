using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the alarm package (M4.10). GDD 13.3.
    // The alarm keypad inside the entry route (L1: corridor, by the back door). Interact with the code known
    // (Inventory.KnowsAlarmCode, or the AlarmCodeNote's intel id in Session.Intel) disarms the panel silently.
    // Its display is intel read from 2.5 m by day: zone list and, on L1, BATTERY FAULT.
    public sealed class Keypad : MonoBehaviour, IInteractable
    {
        public AlarmPanel panel;

        public string Prompt(FirstPersonController by) => null;

        public void Interact(FirstPersonController by) { }
    }
}
