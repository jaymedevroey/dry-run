using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4.10, GDD 13.3. The closing checklist on the staff room board: the alarm code and which openings staff check at
    // closing. Day only: it hangs on the board while the shop is open and is read through the Observer (intel,
    // closeOnly); the closer takes it with him at closing, so at night it is not in the building. What was read by day
    // stays true at night: the Keypad knows the code from its intel id (decided by the integrator in the M4 qa wave,
    // pending the owner; GDD 13.13 #13).
    public sealed class AlarmCodeNote : MonoBehaviour, IInteractable
    {
        void Awake()
        {
            if (Session.Phase == LevelPhase.Night) gameObject.SetActive(false);
        }

        public string Prompt(FirstPersonController by) => null;

        public void Interact(FirstPersonController by) { }
    }
}
