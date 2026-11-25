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

        FirstPersonController controller;

        void Awake() => controller = GetComponent<FirstPersonController>();

        void Update()
        {
            Current = null;
            Prompt = null;
            if (controller.IsTraversing || controller.Frozen) return;

            Transform eye = controller.cameraPivot;
            if (!Physics.Raycast(eye.position, eye.forward, out RaycastHit hit, range, mask, QueryTriggerInteraction.Collide)) return;

            Current = hit.collider.GetComponentInParent<IInteractable>();
            if (Current == null) return;

            Prompt = Current.Prompt(controller);
            if (controller.LastInput.interact) Current.Interact(controller);
        }
    }
}
