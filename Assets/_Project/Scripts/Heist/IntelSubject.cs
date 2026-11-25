using System.Collections.Generic;
using System.Globalization;
using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // Sits on anything the player can learn about. The level builder places these; the Observer on the player reads them.
    public sealed class IntelSubject : MonoBehaviour
    {
        // GDD 12: a lock's tier and card level, and anything written down, are read from the interact reach.
        public const float ReadRange = 2.5f;

        public string id;
        public IntelKind kind;
        public string label;
        public Transform focus;            // the point that has to be seen; this transform when null
        public float range = 12f;
        public bool closeOnly;             // readable from 2.5 m only: the make of a lock, a note on a board
        public IntelSubject[] reveals;     // learning this one teaches these too (the rota reveals the night guard)

        static readonly List<IntelSubject> active = new List<IntelSubject>();

        // Subjects whose object is active in this phase: the only ones that can be seen. Inactive ones are still
        // described when something reveals them.
        public static IReadOnlyList<IntelSubject> Active => active;

        public Vector3 Focus => focus != null ? focus.position : transform.position;
        public float Range => closeOnly ? ReadRange : range;

        // Seen from afar it gives its position; its lock facts only from the read range. Subjects without a lock, and
        // closeOnly subjects (seen and read at the same distance), are known in full the first time.
        public bool HasCloseFacts => !closeOnly && LockFacts(GetComponent<Lock>()) != null &&
            (kind == IntelKind.Door || kind == IntelKind.Entry || kind == IntelKind.Safe);

        void OnEnable() => active.Add(this);
        void OnDisable() => active.Remove(this);

        // The truth about this subject as the level stands, in either phase and whether or not the object is active.
        public IntelRecord Describe() => Describe(true);

        // readClose false: what can be made out from beyond the read range, so without the lock facts.
        public IntelRecord Describe(bool readClose)
        {
            var record = new IntelRecord { id = id, kind = kind, label = label, position = Focus };
            switch (kind)
            {
                case IntelKind.Room:
                    RoomVolume volume = GetComponent<RoomVolume>();
                    if (volume != null)
                    {
                        record.room = volume.roomName;
                        record.path = new[] { volume.bounds.min, volume.bounds.max };
                        return record;
                    }
                    break;

                case IntelKind.Door:
                case IntelKind.Entry:
                case IntelKind.Safe:
                    if (readClose || !HasCloseFacts) record.facts = LockFacts(GetComponent<Lock>());
                    break;

                case IntelKind.Camera:
                    SecurityCamera camera = GetComponent<SecurityCamera>();
                    if (camera != null) record.path = SweepEnds(camera);
                    break;

                case IntelKind.Guard:
                    Guard guard = GetComponent<Guard>();
                    if (guard != null && guard.route != null && guard.route.Length > 0)
                    {
                        // He moves; the record is his route, placed at its first point, never where he happens to be.
                        record.position = guard.route[0];
                        record.path = (Vector3[])guard.route.Clone();
                    }
                    break;

                case IntelKind.Loot:
                    Loot loot = GetComponent<Loot>();
                    if (loot != null) record.facts = "value " + loot.value.ToString(CultureInfo.InvariantCulture);
                    break;

                case IntelKind.KeyCard:
                    KeyCard card = GetComponent<KeyCard>();
                    Pickpocket belt = GetComponent<Pickpocket>();
                    if (card != null) record.facts = "level " + card.level.ToString(CultureInfo.InvariantCulture);
                    else if (belt != null)
                    {
                        record.facts = "level " + belt.level.ToString(CultureInfo.InvariantCulture) + ", on a belt";
                        Transform owner = belt.owner != null ? belt.owner : transform.parent;
                        Guard wearer = owner != null ? owner.GetComponent<Guard>() : null;
                        if (wearer != null && wearer.route != null && wearer.route.Length > 0) record.position = wearer.route[0];
                    }
                    break;

                case IntelKind.Note:
                    if (GetComponent<SafeCodeNote>() != null) record.facts = "safe code";
                    break;

                case IntelKind.Getaway:
                    GetawaySpot spot = GetComponent<GetawaySpot>();
                    if (spot != null) record.facts = "price " + spot.cost.ToString(CultureInfo.InvariantCulture);
                    break;
            }

            RoomVolume room = RoomVolume.At(record.position);
            record.room = room != null ? room.roomName : null;
            return record;
        }

        // One line from a lock, null when there is none. The order is fixed so records compare as strings.
        public static string LockFacts(Lock padlock)
        {
            if (padlock == null) return null;
            var parts = new List<string>(4);
            parts.Add(padlock.glazing ? "glazing" : "tier " + padlock.tier.ToString(CultureInfo.InvariantCulture));
            if (padlock.keyLevel > 0) parts.Add("card level " + padlock.keyLevel.ToString(CultureInfo.InvariantCulture));
            if (padlock.oneSided) parts.Add("opens by hand from inside");
            if (padlock.openByDay) parts.Add("open while the shop is open");
            return string.Join(", ", parts);
        }

        // Where the two edges of the sweep meet the floor of the camera's room, or the end of its range if they do not.
        // Taken from the camera's parameters, never from where the head points at this moment.
        public static Vector3[] SweepEnds(SecurityCamera camera)
        {
            Vector3 eye = camera.head != null ? camera.head.position : camera.transform.position;
            float floor = float.NegativeInfinity;
            foreach (RoomVolume volume in RoomVolume.All)
                if (volume.bounds.Contains(eye)) { floor = volume.anchor.y; break; }

            var ends = new Vector3[2];
            for (int i = 0; i < 2; i++)
            {
                float yaw = camera.baseYaw + (i == 0 ? -camera.sweep : camera.sweep);
                Vector3 direction = Quaternion.Euler(camera.pitch, yaw, 0f) * Vector3.forward;
                float distance = camera.range;
                if (direction.y < -1e-4f && !float.IsNegativeInfinity(floor))
                    distance = Mathf.Min(distance, (floor - eye.y) / direction.y);
                ends[i] = eye + direction * distance;
            }

            return ends;
        }
    }
}
