using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the alarm package (M4.04). GDD 13.4.
    // The green emergency door release beside a maglocked door, on its egress side only (fire code). Interact
    // releases the maglock for the rest of the run. Prompt only while the maglock is holding.
    public sealed class BreakGlass : MonoBehaviour, IInteractable
    {
        public Maglock maglock;

        public string Prompt(FirstPersonController by) => null;

        public void Interact(FirstPersonController by) { }
    }
}
