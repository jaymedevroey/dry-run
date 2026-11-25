using UnityEngine;

namespace DryRun.Player
{
    // On the player. A subject is learned once it has been in view (Sight.CanSeePoint from the eye, within the
    // subject's Range) for `dwell` seconds without a break; the record goes to Session.Intel. M3.04.
    public sealed class Observer : MonoBehaviour
    {
        public float fov = 60f;
        public float dwell = 0.6f;
    }
}
