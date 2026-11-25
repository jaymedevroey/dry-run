using DryRun.Player;

namespace DryRun
{
    // An interaction that takes time: the player holds interact until the duration has elapsed.
    public interface IHoldInteractable : IInteractable
    {
        // False when holding does nothing right now (wrong tool, already open). Seconds is the full duration.
        bool CanHold(FirstPersonController by, out float seconds, out string prompt);

        // Called every frame while held, with progress in 0..1. Continuous noise is emitted from here.
        void HoldTick(FirstPersonController by, float progress);

        void HoldComplete(FirstPersonController by);
    }
}
