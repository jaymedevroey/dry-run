using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // M4.04, GDD 13.4. A magnetic lock on a door, registered as the door's IDoorRestraint. Holds while lockdown is
    // commanded (HeistState.LockdownEngaged), the door is shut and there is mains power: fail-safe, it lets go the
    // moment the power goes and holds again when it returns while lockdown lasts. An open door is held when it next
    // shuts. Cards and tools do nothing on a held door (Door.HeldShut). A BreakGlass on the egress side releases it for
    // the rest of the run.
    public sealed class Maglock : MonoBehaviour, IDoorRestraint
    {
        public Door door;

        public bool Released { get; private set; }

        public bool Holding
        {
            get
            {
                HeistState state = HeistState.Instance;
                return !Released && state != null && state.LockdownEngaged && state.PowerOn && door != null && !door.IsOpen;
            }
        }

        Door registered;

        void OnEnable()
        {
            if (door == null) door = GetComponent<Door>();
            Attach();
        }

        void OnDisable()
        {
            if (registered != null) registered.RemoveRestraint(this);
            registered = null;
        }

        void Update()
        {
            if (registered != door) Attach();
        }

        void Attach()
        {
            if (registered != null) registered.RemoveRestraint(this);
            registered = door;
            if (registered != null) registered.AddRestraint(this);
        }

        // Called by a BreakGlass.
        public void Release() => Released = true;
    }
}
