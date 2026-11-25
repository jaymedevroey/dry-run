using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Level
{
    // A hinged leaf. Closed it is solid; open it turns into a trigger so it never blocks movement.
    public sealed class Door : MonoBehaviour, IHoldInteractable
    {
        public Transform pivot;
        public Collider leaf;
        public Vector3 axis = Vector3.up;
        public float openAngle = 90f;
        public bool swingAway = true;
        public float duration = 0.35f;
        public string label = "door";

        public bool IsOpen { get; private set; }
        public bool IsMoving { get; private set; }
        public Vector3 DoorwayCenter => transform.TransformPoint(closedLocalPosition);

        // The lock is found on first use so a lock added at runtime counts too.
        public Lock Lock => doorLock != null ? doorLock : (doorLock = GetComponent<Lock>());
        public bool IsLocked => Lock != null && Lock.IsLocked;

        readonly LockHold hold = new LockHold();
        Lock doorLock;
        readonly Collider[] overlaps = new Collider[8];
        Vector3 closedLocalPosition;
        Quaternion closedLocalRotation;
        Vector3 halfExtents;
        float angle;
        float target;

        void Awake()
        {
            closedLocalPosition = transform.InverseTransformPoint(leaf.transform.position);
            closedLocalRotation = Quaternion.Inverse(transform.rotation) * leaf.transform.rotation;
            halfExtents = leaf.transform.lossyScale * 0.5f;
        }

        public string Prompt(FirstPersonController by)
        {
            if (IsOpen) return "Close " + label;
            if (!IsLocked) return "Open " + label;
            if (Lock.OpensFromInside(by.transform.position)) return "Unlock " + label;
            return Lock.OpensWithCard(Inventory.Of(by).KeyLevel) ? "Unlock " + label + " with key card" : Lock.LockedLabel;
        }

        // A locked door stays shut for the player. Its inside, or a card of high enough level, unlocks it first.
        public void Interact(FirstPersonController by)
        {
            if (!IsOpen && IsLocked)
            {
                if (!Lock.OpensFromInside(by.transform.position) && !Lock.OpensWithCard(Inventory.Of(by).KeyLevel)) return;
                Lock.Unlock(false);
            }

            if (IsOpen) Close();
            else Open(by.transform.position);
            Noise.Emit(DoorwayCenter, 3f);
        }

        public bool CanHold(FirstPersonController by, out float seconds, out string prompt)
        {
            if (IsOpen || (IsLocked && Lock.OpensFromInside(by.transform.position)))
            {
                seconds = 0f;
                prompt = null;
                return false;
            }

            return LockHold.CanHold(Lock, by, out seconds, out prompt);
        }

        public void HoldTick(FirstPersonController by, float progress) =>
            hold.Tick(Lock, DoorwayCenter, by, progress, Time.deltaTime);

        public void HoldComplete(FirstPersonController by) => hold.Complete(Lock, DoorwayCenter, by);

        public void Open(Vector3 from)
        {
            if (IsOpen) return;
            bool flip = swingAway && transform.InverseTransformPoint(from).z < 0f;
            target = flip ? -openAngle : openAngle;
            IsOpen = true;
            IsMoving = true;
            leaf.isTrigger = true;
        }

        public bool Close()
        {
            if (!IsOpen) return true;
            if (DoorwayOccupied()) return false;
            target = 0f;
            IsOpen = false;
            IsMoving = true;
            return true;
        }

        void Update()
        {
            if (Mathf.Approximately(angle, target))
            {
                if (!IsMoving) return;
                IsMoving = false;
                if (!IsOpen) leaf.isTrigger = false;
                return;
            }

            angle = Mathf.MoveTowards(angle, target, openAngle / duration * Time.deltaTime);
            pivot.localRotation = Quaternion.AngleAxis(angle, axis);
        }

        bool DoorwayOccupied()
        {
            int count = Physics.OverlapBoxNonAlloc(
                transform.TransformPoint(closedLocalPosition), halfExtents, overlaps,
                transform.rotation * closedLocalRotation, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
                if (overlaps[i] is CharacterController) return true;
            return false;
        }
    }
}
