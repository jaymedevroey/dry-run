using System.Collections.Generic;
using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // Scene-level registry of things a guard can find wrong: doors left open, loot spots that were emptied and
    // locks that were forced. Each anomaly is reported once; a door that changes state again is armed again.
    public sealed class WorldState : MonoBehaviour
    {
        public enum Kind { OpenDoor, MissingLoot, ForcedLock }

        public readonly struct Anomaly
        {
            public readonly Kind kind;
            public readonly Vector3 point;
            public readonly Door door;

            public Anomaly(Kind kind, Vector3 point, Door door)
            {
                this.kind = kind;
                this.point = point;
                this.door = door;
            }
        }

        public const int AlarmThreshold = 3;
        public const string AlarmReason = "The guard found signs of a break-in.";
        const float RefreshSeconds = 0.5f;

        public static WorldState Instance { get; private set; }

        // Anomalies noticed so far, over all guards. A re-armed door that is noticed again counts again.
        public int NoticedCount { get; private set; }

        sealed class Tracked
        {
            public Kind kind;
            public Door door;
            public Loot loot;
            public Lock latch;
            public Vector3 anchor;
            public bool noticed;
            public bool aiHeld;
        }

        readonly List<Tracked> tracked = new List<Tracked>();
        readonly Dictionary<Object, Tracked> lookup = new Dictionary<Object, Tracked>();
        float refresh;

        public static WorldState Ensure()
        {
            if (Instance == null) new GameObject("World State").AddComponent<WorldState>();
            return Instance;
        }

        void Awake()
        {
            Instance = this;
            Refresh();
        }

        void Update()
        {
            refresh -= Time.deltaTime;
            if (refresh <= 0f) Refresh();
            foreach (Tracked t in tracked) IsAnomalous(t);
        }

        // Picks up whatever appeared since the last look (items and locks can be added at runtime).
        void Refresh()
        {
            refresh = RefreshSeconds;
            foreach (Door door in FindObjectsByType<Door>()) Register(door);
            foreach (Loot loot in FindObjectsByType<Loot>()) Register(loot);
            foreach (Lock latch in FindObjectsByType<Lock>()) Register(latch);
        }

        public void Register(Door door)
        {
            if (door == null || !door.swingAway || lookup.ContainsKey(door)) return;
            Add(door, new Tracked { kind = Kind.OpenDoor, door = door });
        }

        // The spot is remembered now: "missing" later means this object is no longer active.
        public void Register(Loot loot)
        {
            if (loot == null || lookup.ContainsKey(loot)) return;
            Collider collider = loot.GetComponent<Collider>();
            Vector3 anchor = collider != null
                ? collider.bounds.center + Vector3.up * (collider.bounds.extents.y + 0.05f)
                : loot.transform.position + Vector3.up * 0.05f;
            Add(loot, new Tracked { kind = Kind.MissingLoot, loot = loot, anchor = anchor });
        }

        public void Register(Lock latch)
        {
            if (latch == null || lookup.ContainsKey(latch)) return;
            Add(latch, new Tracked { kind = Kind.ForcedLock, latch = latch });
        }

        // A door a guard opened on its own route is never an anomaly while it is held open.
        public void MarkAiOpened(Door door)
        {
            Register(door);
            if (door != null && lookup.TryGetValue(door, out Tracked t)) t.aiHeld = true;
        }

        public bool TryNotice(Vector3 eye, Vector3 forward, float fov, float range, out Anomaly anomaly)
        {
            Tracked best = null;
            float bestDistance = float.MaxValue;
            foreach (Tracked t in tracked)
            {
                if (t.noticed || !IsAnomalous(t)) continue;
                float distance = Vector3.Distance(eye, Anchor(t));
                if (distance >= bestDistance) continue;
                if (!Sight.CanSeePoint(eye, forward, fov, range, ViewPoint(t, eye))) continue;
                best = t;
                bestDistance = distance;
            }

            anomaly = default;
            if (best == null) return false;

            best.noticed = true;
            NoticedCount++;
            anomaly = new Anomaly(best.kind, Anchor(best), DoorOf(best));
            if (NoticedCount >= AlarmThreshold && HeistState.Instance != null) HeistState.Instance.RaiseAlarm(AlarmReason);
            return true;
        }

        void Add(Object key, Tracked t)
        {
            lookup[key] = t;
            tracked.Add(t);
        }

        // Also re-arms: a door that is closed again, or loot that is back, can be noticed anew.
        static bool IsAnomalous(Tracked t)
        {
            switch (t.kind)
            {
                case Kind.OpenDoor:
                    if (t.door == null) return false;
                    if (!t.door.IsOpen)
                    {
                        t.aiHeld = false;
                        t.noticed = false;
                        return false;
                    }

                    return !t.aiHeld;
                case Kind.MissingLoot:
                    bool missing = t.loot == null || !t.loot.gameObject.activeInHierarchy;
                    if (!missing) t.noticed = false;
                    return missing;
                default:
                    return t.latch != null && t.latch.WasForced;
            }
        }

        static Door DoorOf(Tracked t)
        {
            if (t.door != null) return t.door;
            return t.latch != null ? t.latch.GetComponentInParent<Door>() : null;
        }

        static Vector3 Anchor(Tracked t)
        {
            if (t.kind == Kind.MissingLoot) return t.anchor;
            Door door = DoorOf(t);
            if (door != null) return door.DoorwayCenter;
            if (t.latch == null) return t.anchor;
            Collider collider = t.latch.GetComponentInChildren<Collider>();
            return collider != null ? collider.bounds.center : t.latch.transform.position;
        }

        // Look at the face turned to the guard, a hand's width in front of it, so the object never blocks its own sight.
        static Vector3 ViewPoint(Tracked t, Vector3 eye)
        {
            Vector3 point = Anchor(t);
            if (t.kind == Kind.ForcedLock && DoorOf(t) == null)
            {
                Collider collider = t.latch.GetComponentInChildren<Collider>();
                if (collider != null) point = collider.ClosestPoint(eye);
            }

            Vector3 toEye = eye - point;
            return point + toEye.normalized * Mathf.Min(0.15f, toEye.magnitude);
        }
    }
}
