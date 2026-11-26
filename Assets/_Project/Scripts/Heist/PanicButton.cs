using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the alarm package (M4.03). GDD 13.3.
    // A silent hold-up input, always active (also when the panel is unset or has no power: it signals by radio).
    // L1 has one: the night guard's pendant, pressed by the guard when he finds evidence of a break-in.
    public sealed class PanicButton : MonoBehaviour
    {
        public string label = "panic pendant";

        // Raises a silent alarm with this reason. The alarm package implements it.
        public void Press(string reason) { }
    }
}
