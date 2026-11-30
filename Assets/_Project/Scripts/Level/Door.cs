using System;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Level
{
    // M4 contract: something that can hold a shut door shut whatever its lock says (a maglock in lockdown).
    public interface IDoorRestraint
    {
        bool Holding { get; }
    }

    // A hinged leaf. Closed it is solid; open it turns into a trigger so it never blocks movement.
    // Runs after everyone who opens or waits on a door (the player, the guard, civilians, police): left to the engine,
    // the order follows the scene's random file ids and a rebuild of the level shifts the guard's lap by frames.
    [DefaultExecutionOrder(50)]
    public sealed class Door : MonoBehaviour, IHoldInteractable
    {
        public Transform pivot;
        public Collider leaf;
        public Vector3 axis = Vector3.up;
        public float openAngle = 90f;
        // Both ways, away from whoever opens it (a door without stops). A door with stops (every building door since the
        // batch 02 refit) has this off and always turns to +openAngle, towards local -z: pushed from +z, pulled from -z.
        public bool swingAway = true;
        // A doorway people walk through (the building's doors), as against a lid, grate, pane, locker or showcase door.
        // NPCs only open doorways, and only a doorway left open is a sign to a guard.
        public bool doorway = true;
        public float duration = 0.35f;
        public string label = "door";
        // M6-L1: the second leaf of a pair (the jeweller's front door) hangs on the far jamb and turns with this one,
        // mirrored, so both open into the same room. Optional; the lock, contact and intel stay on this leaf.
        public Transform pairPivot;
        public Collider pairLeaf;

        public bool IsOpen { get; private set; }
        public bool IsMoving { get; private set; }
        public Vector3 DoorwayCenter => transform.TransformPoint(closedLocalPosition);

        // The lock is found on first use so a lock added at runtime counts too.
        public Lock Lock => doorLock != null ? doorLock : (doorLock = GetComponent<Lock>());
        public bool IsLocked => Lock != null && Lock.IsLocked;

        // M4 contract. Fires when the leaf starts to open (true) or to close (false). Sensors listen.
        public event Action<Door, bool> Changed;

        // M4 contract. A shut door that a restraint holds opens for nobody: no hand, card or tool, no NPC.
        public bool HeldShut
        {
            get
            {
                if (IsOpen) return false;
                foreach (IDoorRestraint restraint in restraints)
                    if (restraint != null && restraint.Holding) return true;
                return false;
            }
        }

        public void AddRestraint(IDoorRestraint restraint)
        {
            if (restraint != null && !restraints.Contains(restraint)) restraints.Add(restraint);
        }

        public void RemoveRestraint(IDoorRestraint restraint) => restraints.Remove(restraint);

        readonly List<IDoorRestraint> restraints = new List<IDoorRestraint>();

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

        // The side the leaf opens into, seen from a point: true where the leaf comes towards whoever stands there (a pull).
        public bool OpensTowards(Vector3 point)
        {
            float z = transform.InverseTransformPoint(point).z;
            return swingAway ? false : z < 0f;
        }

        // Where the leaf's free edge runs, from the hinge axis: what a person on the pull side has to stand clear of.
        public float LeafReach => Mathf.Abs(closedLocalPosition.x) + halfExtents.x;

        public string Prompt(FirstPersonController by)
        {
            if (IsOpen) return "Close " + label;
            if (HeldShut) return "Held shut (magnetic lock)";
            if (!IsLocked) return "Open " + label;
            if (Lock.OpensFromInside(by.transform.position)) return "Unlock " + label;
            return Lock.OpensWithCard(Inventory.Of(by).KeyLevel) ? "Unlock " + label + " with key card" : Lock.LockedLabel;
        }

        // A locked door stays shut for the player. Its inside, or a card of high enough level, unlocks it first.
        public void Interact(FirstPersonController by)
        {
            if (HeldShut) return;
            if (!IsOpen && IsLocked)
            {
                bool inside = Lock.OpensFromInside(by.transform.position);
                if (!inside && !Lock.OpensWithCard(Inventory.Of(by).KeyLevel)) return;
                Lock.Unlock(false, inside ? LockOpener.Hand : LockOpener.Card);
            }

            if (IsOpen) Close();
            else Open(by.transform.position);
            Noise.Emit(new NoiseEvent(DoorwayCenter, 3f, NoiseSource.Door, this, true));
        }

        public bool CanHold(FirstPersonController by, out float seconds, out string prompt)
        {
            if (IsOpen || HeldShut || (IsLocked && Lock.OpensFromInside(by.transform.position)))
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
            if (IsOpen || HeldShut) return;
            bool flip = swingAway && transform.InverseTransformPoint(from).z < 0f;
            target = flip ? -openAngle : openAngle;
            IsOpen = true;
            IsMoving = true;
            leaf.isTrigger = true;
            if (pairLeaf != null) pairLeaf.isTrigger = true;
            Changed?.Invoke(this, true);
        }

        public bool Close()
        {
            if (!IsOpen) return true;
            if (DoorwayOccupied()) return false;
            target = 0f;
            IsOpen = false;
            IsMoving = true;
            Changed?.Invoke(this, false);
            return true;
        }

        void Update()
        {
            if (Mathf.Approximately(angle, target))
            {
                if (!IsMoving) return;
                IsMoving = false;
                if (!IsOpen)
                {
                    leaf.isTrigger = false;
                    if (pairLeaf != null) pairLeaf.isTrigger = false;
                }

                return;
            }

            angle = Mathf.MoveTowards(angle, target, Mathf.Abs(openAngle) / duration * Time.deltaTime);
            pivot.localRotation = Quaternion.AngleAxis(angle, axis);
            if (pairPivot != null) pairPivot.localRotation = Quaternion.AngleAxis(-angle, axis);
            if (IsOpen) StepAside();
        }

        // A one-way leaf opening towards the player who pulled it: he takes the step back a real door makes him take, so
        // the leaf never passes through him. While it swings, a player inside its sweep is moved straight back from the
        // wall until the leaf, at its current angle, clears his capsule; walls stop him as they always do. NPCs step back
        // on their own before they pull (AgentWalker).
        void StepAside()
        {
            if (swingAway || !doorway || axis != Vector3.up) return;
            int count = Physics.OverlapBoxNonAlloc(leaf.transform.position, halfExtents + new Vector3(0.4f, 0f, 0.4f), overlaps, leaf.transform.rotation,
                ~0, QueryTriggerInteraction.Ignore);
            float reach = LeafReach;
            // M6-L1: a leaf may lie along -x from its hinge (and open to -openAngle); every Jeweller leaf lies along +x.
            float hand = closedLocalPosition.x < 0f ? -1f : 1f;
            var tip = new Vector2(Mathf.Cos(angle * Mathf.Deg2Rad), -Mathf.Sin(angle * Mathf.Deg2Rad)) * (reach * hand);
            for (int i = 0; i < count; i++)
            {
                if (!(overlaps[i] is CharacterController body) || !body.enabled || body.GetComponent<FirstPersonController>() == null) continue;
                Vector3 p = transform.InverseTransformPoint(body.transform.position);
                float clear = body.radius + halfExtents.z + 0.01f;
                if (p.z > clear || p.x * hand < -clear) continue;
                float back = 0f;
                while (back < 1.2f && Distance(new Vector2(p.x, p.z - back), tip) < clear) back += 0.01f;
                if (back <= 0f) continue;
                Vector3 step = transform.TransformVector(new Vector3(0f, 0f, -back));
                step.y = 0f;
                body.Move(step);
            }
        }

        // From a point to the leaf in plan, the segment from the hinge axis to its tip.
        static float Distance(Vector2 p, Vector2 tip)
        {
            float t = Mathf.Clamp01(Vector2.Dot(p, tip) / tip.sqrMagnitude);
            return (p - tip * t).magnitude;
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
