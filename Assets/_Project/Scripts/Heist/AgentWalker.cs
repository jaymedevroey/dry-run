using System;
using DryRun.Level;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Heist
{
    // The walking every NPC shares: path following on a NavMeshAgent, door use and turning to a heading.
    // Doors: open the closed door ahead, wait for the leaf, close it again once 1.6 m past (GDD section 6).
    // Who may open which door is the owner's call through mayOpen; a door it may not open stops the walk and is
    // reported in Blocked, never opened.
    public sealed class AgentWalker
    {
        public const float DoorProbe = 1.1f;
        public const float CloseBehind = 1.6f;
        const float DoorwayHalfWidth = 0.7f;

        public readonly NavMeshAgent Agent;
        public Door Blocked { get; private set; }
        public Door Holding => opened;

        readonly Transform body;
        readonly Func<Door, bool> mayOpen;
        Door opened;

        public AgentWalker(NavMeshAgent agent, Func<Door, bool> mayOpen = null)
        {
            Agent = agent;
            body = agent.transform;
            this.mayOpen = mayOpen;
        }

        public bool MayOpen(Door door) => mayOpen == null || mayOpen(door);

        public void GoTo(Vector3 position, float speed)
        {
            Agent.speed = speed;
            Agent.SetDestination(position);
        }

        // A path computed now and applied at once, so the walk never waits a frame on the pathfinder.
        public bool Follow(NavMeshPath path, float speed)
        {
            Agent.speed = speed;
            return Agent.SetPath(path);
        }

        public bool Arrived() => !Agent.pathPending && Agent.remainingDistance <= Agent.stoppingDistance + 0.2f;

        public void Face(float yaw, float degreesPerSecond)
        {
            Quaternion target = Quaternion.Euler(0f, yaw, 0f);
            body.rotation = Quaternion.RotateTowards(body.rotation, target, degreesPerSecond * Time.deltaTime);
        }

        public static float YawTo(Vector3 from, Vector3 to)
        {
            Vector3 gap = to - from;
            return Mathf.Atan2(gap.x, gap.z) * Mathf.Rad2Deg;
        }

        // Returns true while the walk has to hold for a door: a leaf still swinging, or a door it may not open.
        // holdOpen keeps the last door open behind it (a chase does not stop to close doors).
        public bool UseDoors(bool holdOpen)
        {
            bool waiting = false;
            Blocked = null;
            Vector3 heading = Agent.steeringTarget - body.position;
            heading.y = 0f;

            if (Agent.hasPath && heading.sqrMagnitude > 0.01f &&
                Physics.Raycast(body.position + Vector3.up, heading.normalized, out RaycastHit hit, DoorProbe,
                    Sight.Mask, QueryTriggerInteraction.Collide))
            {
                Door door = hit.collider.GetComponentInParent<Door>();
                if (door != null && door.swingAway)
                {
                    if (!door.IsOpen && (!MayOpen(door) || door.HeldShut))
                    {
                        Blocked = door;
                        waiting = true;
                    }
                    else
                    {
                        if (!door.IsOpen)
                        {
                            if (opened != null && opened != door) opened.Close();
                            door.Open(body.position);
                            opened = door;
                            WorldState.Ensure().MarkAiOpened(door);
                        }

                        waiting = door.IsMoving;
                    }
                }
            }

            if (opened != null && !opened.IsMoving && !holdOpen &&
                Vector3.Distance(body.position, opened.DoorwayCenter) > CloseBehind)
            {
                if (opened.Close()) opened = null;
            }

            return waiting;
        }

        // The first door on the path that the walker may not pass, or null. Doors are not in the NavMesh bake, so a
        // path runs straight through every doorway; this is how a walker without the key knows before it sets off.
        public Door FirstForbiddenDoor(NavMeshPath path, Door[] doors, Func<Door, bool> mayPass)
        {
            Vector3[] corners = path.corners;
            for (int i = 0; i + 1 < corners.Length; i++)
                foreach (Door door in doors)
                    if (door != null && !mayPass(door) && Crosses(door, corners[i], corners[i + 1]))
                        return door;
            return null;
        }

        static bool Crosses(Door door, Vector3 from, Vector3 to)
        {
            Vector3 centre = door.DoorwayCenter;
            Vector3 normal = door.transform.forward;
            float a = Vector3.Dot(from - centre, normal);
            float b = Vector3.Dot(to - centre, normal);
            if (a * b > 0f || Mathf.Approximately(a, b)) return false;

            Vector3 point = Vector3.Lerp(from, to, a / (a - b));
            if (Mathf.Abs(point.y - centre.y) > 1.5f) return false;
            Vector3 along = point - centre;
            along -= normal * Vector3.Dot(along, normal);
            along.y = 0f;
            return along.magnitude <= DoorwayHalfWidth;
        }
    }
}
