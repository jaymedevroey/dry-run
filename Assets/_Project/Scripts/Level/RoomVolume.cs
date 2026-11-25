using System.Collections.Generic;
using UnityEngine;

namespace DryRun.Level
{
    public sealed class RoomVolume : MonoBehaviour
    {
        public string roomName;
        public Bounds bounds;
        public Vector3 anchor;

        static readonly List<RoomVolume> all = new List<RoomVolume>();
        public static IReadOnlyList<RoomVolume> All => all;

        void OnEnable() => all.Add(this);
        void OnDisable() => all.Remove(this);

        public static RoomVolume At(Vector3 feet)
        {
            Vector3 point = feet + Vector3.up * 0.5f;
            foreach (RoomVolume volume in all)
                if (volume.bounds.Contains(point)) return volume;
            return null;
        }

        public static RoomVolume Find(string name)
        {
            foreach (RoomVolume volume in all)
                if (volume.roomName == name) return volume;
            return null;
        }
    }
}
