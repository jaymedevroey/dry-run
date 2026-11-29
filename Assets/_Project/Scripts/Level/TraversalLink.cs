using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Level
{
    // A scripted route between two standing points (ladder, hatch, window).
    public sealed class TraversalLink : MonoBehaviour
    {
        public Vector3[] waypoints;
        public float speed = 2.4f;
        public float eyeHeight = -1f;
        public Door[] opens;
        public float openDelay = 0.35f;

        // M6-L1: more than one barrier on the way, in order from the start end (the basement window: the padlocked
        // grille, then the pane). Empty: the link's own Lock is its one barrier.
        public Lock[] barriers = new Lock[0];

        public Lock Lock => barriers.Length > 0 ? FirstLocked(true) : linkLock != null ? linkLock : (linkLock = GetComponent<Lock>());
        public bool IsLocked => barriers.Length > 0 ? FirstLocked(true).IsLocked : Lock != null && Lock.IsLocked;

        // The barrier a player meets first from where he stands: the nearest end's first locked one.
        public Lock BarrierFacing(Vector3 from)
        {
            if (barriers.Length == 0) return Lock;
            return FirstLocked((from - StartPoint).sqrMagnitude <= (from - EndPoint).sqrMagnitude);
        }

        Lock FirstLocked(bool fromStart)
        {
            for (int i = 0; i < barriers.Length; i++)
            {
                Lock barrier = barriers[fromStart ? i : barriers.Length - 1 - i];
                if (barrier != null && barrier.IsLocked) return barrier;
            }

            return barriers[fromStart ? 0 : barriers.Length - 1];
        }

        Lock linkLock;

        public Vector3 StartPoint => waypoints[0];
        public Vector3 EndPoint => waypoints[waypoints.Length - 1];

        public void Use(FirstPersonController player, bool fromStart)
        {
            if (player.IsTraversing) return;

            bool openedSomething = false;
            foreach (Door door in opens)
            {
                if (door.IsOpen) continue;
                door.Open(player.transform.position);
                openedSomething = true;
            }

            var path = new List<Vector3>(waypoints.Length);
            if (fromStart)
                for (int i = 1; i < waypoints.Length; i++) path.Add(waypoints[i]);
            else
                for (int i = waypoints.Length - 2; i >= 0; i--) path.Add(waypoints[i]);

            player.StartTraversal(path, speed, eyeHeight, openedSomething ? openDelay : 0f);
        }
    }
}
