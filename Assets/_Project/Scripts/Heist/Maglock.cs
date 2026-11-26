using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the alarm package (M4.04). GDD 13.4.
    // A magnetic lock on a door, registered as the door's IDoorRestraint. Holds while lockdown is commanded
    // (HeistState.LockdownEngaged), the door is shut and there is power. Fails open at once without power and holds
    // again when power returns during lockdown. Cards and tools do not open a held door. A BreakGlass on the egress
    // side releases it for the rest of the run.
    public sealed class Maglock : MonoBehaviour, IDoorRestraint
    {
        public Door door;

        public bool Released { get; private set; }

        public bool Holding => false;

        // Called by a BreakGlass. The alarm package implements it.
        public void Release() { }
    }
}
