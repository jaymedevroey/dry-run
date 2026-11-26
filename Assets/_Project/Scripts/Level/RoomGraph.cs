using System;
using System.Collections.Generic;
using UnityEngine;

namespace DryRun.Level
{
    // M4 contract, complete. Which rooms connect to which, through which door, portal or traversal: written by the
    // level builder from its doorway and link tables, read by the guard search (M4.02) and the police sweep (M4.05).
    public sealed class RoomGraph : MonoBehaviour
    {
        [Serializable]
        public struct Link
        {
            public string a, b, via;
        }

        public Link[] links = new Link[0];

        public static RoomGraph Instance { get; private set; }

        void OnEnable() => Instance = this;

        void OnDisable()
        {
            if (Instance == this) Instance = null;
        }

        public IEnumerable<string> Neighbours(string room)
        {
            foreach (Link link in links)
            {
                if (link.a == room && link.b != room) yield return link.b;
                else if (link.b == room && link.a != room) yield return link.a;
            }
        }

        // Rooms in order of the number of links from `from` (itself first), ties in link-table order; at most max.
        public List<string> Nearest(string from, int max)
        {
            var order = new List<string>();
            if (string.IsNullOrEmpty(from) || max <= 0) return order;
            var queue = new Queue<string>();
            queue.Enqueue(from);
            order.Add(from);
            while (queue.Count > 0 && order.Count < max)
            {
                string room = queue.Dequeue();
                foreach (string next in Neighbours(room))
                {
                    if (order.Contains(next)) continue;
                    order.Add(next);
                    queue.Enqueue(next);
                    if (order.Count >= max) break;
                }
            }

            return order;
        }

        // The door, portal or traversal between two rooms, or null when they are not linked.
        public string Via(string a, string b)
        {
            foreach (Link link in links)
                if ((link.a == a && link.b == b) || (link.a == b && link.b == a)) return link.via;
            return null;
        }
    }
}
