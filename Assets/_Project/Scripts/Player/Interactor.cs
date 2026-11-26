using UnityEngine;

namespace DryRun.Player
{
    [DefaultExecutionOrder(10)]
    [RequireComponent(typeof(FirstPersonController))]
    public sealed class Interactor : MonoBehaviour
    {
        public float range = 2.5f;
        public LayerMask mask = ~(1 << PlayerFactory.PlayerLayer);

        public IInteractable Current { get; private set; }
        public string Prompt { get; private set; }
        public float HoldProgress { get; private set; }
        public string HoldPrompt { get; private set; }
        public bool IsHolding { get; private set; }

        FirstPersonController controller;
        Inventory inventory;
        IHoldInteractable holdTarget;
        float holdElapsed;
        bool latched;

        void Awake()
        {
            controller = GetComponent<FirstPersonController>();
            inventory = GetComponent<Inventory>();
        }

        void Update()
        {
            Current = null;
            Prompt = null;
            HoldPrompt = null;
            HoldProgress = 0f;
            IsHolding = false;

            InputFrame input = controller.LastInput;
            if (input.equip > 0 && !controller.Frozen && inventory != null) inventory.ToggleEquip(input.equip);

            if (controller.IsTraversing || controller.Frozen || controller.HiddenIn != null)
            {
                ResetHold(input.interactHeld);
                return;
            }

            Transform eye = controller.cameraPivot;
            if (!Physics.Raycast(eye.position, eye.forward, out RaycastHit hit, range, mask, QueryTriggerInteraction.Collide))
            {
                ResetHold(input.interactHeld);
                return;
            }

            Current = hit.collider.GetComponentInParent<IInteractable>();
            if (Current == null)
            {
                ResetHold(input.interactHeld);
                return;
            }

            Prompt = Current.Prompt(controller);
            if (input.interact) Current.Interact(controller);

            if (Current is IHoldInteractable hold && hold.CanHold(controller, out float seconds, out string holdPrompt) && seconds > 0f)
                UpdateHold(hold, seconds, holdPrompt, input.interactHeld);
            else
                ResetHold(input.interactHeld);
        }

        void UpdateHold(IHoldInteractable hold, float seconds, string holdPrompt, bool held)
        {
            if (hold != holdTarget)
            {
                holdTarget = hold;
                holdElapsed = 0f;
            }

            HoldPrompt = holdPrompt;
            if (!held)
            {
                latched = false;
                holdElapsed = 0f;
                return;
            }

            if (latched) return;

            holdElapsed += Time.deltaTime;
            IsHolding = true;
            HoldProgress = Mathf.Clamp01(holdElapsed / seconds);
            hold.HoldTick(controller, HoldProgress);
            if (holdElapsed < seconds) return;

            latched = true;
            holdElapsed = 0f;
            IsHolding = false;
            HoldProgress = 0f;
            hold.HoldComplete(controller);
        }

        // A hold that was completed stays latched until interact is released, so it cannot restart by itself.
        void ResetHold(bool held)
        {
            holdTarget = null;
            holdElapsed = 0f;
            latched = latched && held;
        }
    }
}
