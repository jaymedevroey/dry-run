using DryRun.Player;

namespace DryRun
{
    public interface IInteractable
    {
        string Prompt(FirstPersonController by);
        void Interact(FirstPersonController by);
    }
}
