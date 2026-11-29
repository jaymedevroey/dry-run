using System;
using System.Collections.Generic;
using UnityEngine;

namespace DryRun.Heist
{
    // Sensor, Panel, Maglock and HidingSpot: M4 contract, placed and described by the level package.
    public enum IntelKind { Room, Door, Entry, Camera, Guard, Loot, Safe, KeyCard, FuseBox, Note, Getaway, Sensor, Panel, Maglock, HidingSpot }

    // One thing the player has learned. Everything the plan board draws comes from these and from nothing else.
    [Serializable]
    public sealed class IntelRecord
    {
        public string id;          // stable across phases: the subject's path under Level
        public IntelKind kind;
        public string label;
        public string room;
        public Vector3 position;
        public string facts;       // one line, e.g. "tier 2, card level 2"; null when there is nothing to say
        public Vector3[] path;     // Room: bounds min and max. Camera: the two ends of its sweep. Guard: his route. Door or Entry on a traversal link: its start and end. Else null.

        public bool SameAs(IntelRecord other)
        {
            if (other == null || id != other.id || kind != other.kind || label != other.label || room != other.room) return false;
            if (facts != other.facts || (position - other.position).sqrMagnitude > 1e-4f) return false;
            int count = path != null ? path.Length : 0;
            if (count != (other.path != null ? other.path.Length : 0)) return false;
            for (int i = 0; i < count; i++)
                if ((path[i] - other.path[i]).sqrMagnitude > 1e-4f) return false;
            return true;
        }
    }

    // The player's knowledge of one building. Unobserved subjects are simply not in here.
    public sealed class Intel
    {
        readonly Dictionary<string, IntelRecord> records = new Dictionary<string, IntelRecord>();

        public event Action<IntelRecord> Learned;

        public int Count => records.Count;
        public IEnumerable<IntelRecord> Records => records.Values;

        public bool Knows(string id) => id != null && records.ContainsKey(id);

        public IntelRecord Get(string id) => id != null && records.TryGetValue(id, out IntelRecord record) ? record : null;

        public IEnumerable<IntelRecord> OfKind(IntelKind kind)
        {
            foreach (IntelRecord record in records.Values)
                if (record.kind == kind) yield return record;
        }

        // Returns true when the record is new or says something different from what was known.
        public bool Learn(IntelRecord record)
        {
            if (record == null || string.IsNullOrEmpty(record.id)) return false;
            if (records.TryGetValue(record.id, out IntelRecord known) && known.SameAs(record)) return false;
            records[record.id] = record;
            Learned?.Invoke(record);
            return true;
        }
    }
}
