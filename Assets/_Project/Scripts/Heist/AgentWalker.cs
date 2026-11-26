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
        public const float PullProbe = 1.9f;         // a door that opens towards the walker is seen this far ahead
        public const float SwingMargin = 0.05f;      // clearance kept from the sweep of a pulled leaf, beyond the body radius
        public const float StepBackSpeed = 1.0f;     // m/s, backing off a door before pulling it
        public const float GiveUpStepBack = 2f;      // s: cornered (a wall behind), it pulls the door where it stands
        const float DoorwayHalfWidth = 0.7f;

        public readonly NavMeshAgent Agent;
        public Door Blocked { get; private set; }
        public Door Holding => opened;

        readonly Transform body;
        readonly Func<Door, bool> mayOpen;
        Door opened;
        Vector3 openedFrom;
        float stepBack;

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
        // A one-way door is pushed from its stop side as before. From the other side it is pulled: the walker stops clear
        // of the leaf's sweep (it steps back if it is inside it), opens it, waits for the leaf and walks through, as a
        // person does at a door that opens towards him. A doorway that swings both ways is opened as before.
        public bool UseDoors(bool holdOpen)
        {
            bool waiting = false;
            Blocked = null;
            Vector3 heading = Agent.steeringTarget - body.position;
            heading.y = 0f;
            bool backing = false;

            if (Agent.hasPath && heading.sqrMagnitude > 0.01f &&
                Physics.Raycast(body.position + Vector3.up, heading.normalized, out RaycastHit hit, PullProbe,
                    Sight.Mask, QueryTriggerInteraction.Collide))
            {
                Door door = hit.collider.GetComponentInParent<Door>();
                if (door != null && door.doorway)
                {
                    bool pull = !door.IsOpen && door.OpensTowards(body.position) && MayOpen(door) && !door.HeldShut;
                    if (pull)
                    {
                        if (InSwing(door) && stepBack < GiveUpStepBack)
                        {
                            StepBack(door);
                            backing = true;
                            waiting = true;
                        }
                        else
                        {
                            OpenDoor(door);
                            waiting = door.IsMoving;
                        }
                    }
                    else if (hit.distance <= DoorProbe)
                    {
                        if (!door.IsOpen && (!MayOpen(door) || door.HeldShut))
                        {
                            Blocked = door;
                            waiting = true;
                        }
                        else
                        {
                            if (!door.IsOpen) OpenDoor(door);
                            waiting = door.IsMoving;
                        }
                    }
                }
            }

            if (!backing) stepBack = 0f;

            // Closed again once 1.6 m past it, or once it walked away from it without going through: a door pulled from
            // further off than 1.6 m is not closed in its face.
            if (opened != null && !opened.IsMoving && !holdOpen)
            {
                float away = Vector3.Distance(body.position, opened.DoorwayCenter);
                bool through = Side(opened, body.position) != Side(opened, openedFrom);
                if (away > CloseBehind && (through || away > Vector3.Distance(openedFrom, opened.DoorwayCenter) + 0.5f) && opened.Close()) opened = null;
            }

            return waiting;
        }

        void OpenDoor(Door door)
        {
            if (opened != null && opened != door) opened.Close();
            door.Open(body.position);
            opened = door;
            openedFrom = body.position;
            WorldState.Ensure().MarkAiOpened(door);
        }

        static bool Side(Door door, Vector3 point) => door.transform.InverseTransformPoint(point).z > 0f;

        // Inside the quarter circle the leaf sweeps on its pull side, grown by the body's radius. Behind the hinge line
        // (beyond the open leaf) is clear.
        bool InSwing(Door door)
        {
            Vector3 p = door.transform.InverseTransformPoint(body.position);
            float r = Agent.radius + SwingMargin;
            if (p.z > r || p.x < -r) return false;
            return new Vector2(p.x, p.z).magnitude < door.LeafReach + r;
        }

        // One step straight away from the hinge, the way a person backs off a door he is about to pull.
        void StepBack(Door door)
        {
            Vector3 p = door.transform.InverseTransformPoint(body.position);
            var away = new Vector3(p.x, 0f, Mathf.Min(p.z, -0.05f));
            if (away.sqrMagnitude < 1e-4f) away = Vector3.back;
            Vector3 step = door.transform.TransformDirection(away.normalized);
            step.y = 0f;
            Agent.Move(step.normalized * StepBackSpeed * Time.deltaTime);
            stepBack += Time.deltaTime;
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
