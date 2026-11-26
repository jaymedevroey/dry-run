using System;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the alarm package (M4.10, M4.11 smash-and-grab). GDD 13.3.
    // A fixed pane (L1: the two shop windows). Laminated: the crowbar smashes it (Hold E, crowbar glazing seconds,
    // its 12 m noise burst); no other tool works. Smashed, its collider stops blocking reach and Smashed fires
    // (a GlassBreak sensor listens). The hole is visible damage (WorldState). It does not become a way in or out:
    // the sill is too high to step over.
    public sealed class GlassPane : MonoBehaviour, IHoldInteractable
    {
        public Collider pane;

        public bool Broken { get; private set; }

        // A stub event with no storage; the alarm package gives it one.
        public event Action<GlassPane> Smashed { add { } remove { } }

        public string Prompt(FirstPersonController by) => null;

        public void Interact(FirstPersonController by) { }

        public bool CanHold(FirstPersonController by, out float seconds, out string prompt)
        {
            seconds = 0f;
            prompt = null;
            return false;
        }

        public void HoldTick(FirstPersonController by, float progress) { }

        public void HoldComplete(FirstPersonController by) { }
    }
}
