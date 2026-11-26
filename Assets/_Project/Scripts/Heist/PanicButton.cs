using UnityEngine;

namespace DryRun.Heist
{
    // M4.03, GDD 13.3 (Z8). A silent hold-up input, always active: also when the panel is unset or has no power, since
    // it signals the receiving centre by radio. L1 has one: the night guard's pendant, pressed by the guard (guards
    // package) when he finds evidence of a break-in. A silent alarm gives the player no cue: nothing here sounds,
    // shows or commands lockdown.
    public sealed class PanicButton : MonoBehaviour
    {
        public string label = "panic pendant";

        public int Presses { get; private set; }

        public void Press(string reason)
        {
            Presses++;
            HeistState state = HeistState.Instance;
            if (state == null) return;
            state.RaiseAlarm(AlarmKind.Silent, string.IsNullOrEmpty(reason) ? label + " pressed" : reason, transform.position);
        }
    }
}
