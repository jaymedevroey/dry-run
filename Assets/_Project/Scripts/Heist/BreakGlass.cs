using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // M4.04, GDD 13.4. The green emergency door release beside a maglocked door, on its egress side only (fire code).
    // Interact releases the maglock for the rest of the run. Only usable from the side of the door it is mounted on,
    // and its prompt shows only while the maglock is holding.
    public sealed class BreakGlass : MonoBehaviour, IInteractable
    {
        public Maglock maglock;

        public string Prompt(FirstPersonController by) => Usable(by) ? "Break the glass (door release)" : null;

        public void Interact(FirstPersonController by)
        {
            if (Usable(by)) maglock.Release();
        }

        bool Usable(FirstPersonController by) =>
            maglock != null && maglock.Holding && by != null && OnMountedSide(by.transform.position);

        // The device sits on one face of the wall; the far side of the door has nothing to press.
        public bool OnMountedSide(Vector3 position)
        {
            Door door = maglock != null ? maglock.door : null;
            if (door == null) return false;
            Transform frame = door.transform;
            Vector3 centre = door.DoorwayCenter;
            float mounted = Vector3.Dot(transform.position - centre, frame.forward);
            float standing = Vector3.Dot(position - centre, frame.forward);
            return mounted * standing > 0f;
        }
    }
}
