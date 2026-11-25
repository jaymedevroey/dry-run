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

        public Lock Lock => linkLock != null ? linkLock : (linkLock = GetComponent<Lock>());
        public bool IsLocked => Lock != null && Lock.IsLocked;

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
