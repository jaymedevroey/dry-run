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
                    // A traversal link (window, hatch, stair) is seen with where it goes: its two ends, so the plan
                    // board can draw it on both storeys it joins.
                    TraversalLink link = GetComponent<TraversalLink>();
                    if (link != null && link.waypoints != null && link.waypoints.Length >= 2) record.path = new[] { link.StartPoint, link.EndPoint };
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
                    else if (GetComponent<AlarmCodeNote>() != null) record.facts = ChecklistFacts(transform.root);
                    break;

                case IntelKind.Sensor:
                    Sensor sensor = GetComponent<Sensor>();
                    if (sensor != null) record.facts = SensorFacts(sensor.kind);
                    break;

                case IntelKind.Panel:
                    Keypad keypad = GetComponent<Keypad>();
                    if (keypad != null) record.facts = KeypadFacts(transform.root, keypad.panel);
                    else if (GetComponent<AlarmPanel>() != null) record.facts = "alarm panel";
                    break;

                case IntelKind.Maglock:
                    Maglock maglock = GetComponentInParent<Maglock>();
                    if (maglock != null) record.facts = MaglockFacts(transform.root, maglock);
                    break;

                case IntelKind.HidingSpot:
                    HidingSpot hide = GetComponent<HidingSpot>();
                    if (hide != null) record.facts = hide.stance == HidingSpot.Stance.Crouch ? "hide crouching" : "hide standing";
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

            // M4.11: an alarm contact on the frame, or the reader of an alarmed secure door, is read with the lock.
            Door door = padlock.GetComponent<Door>();
            TraversalLink link = padlock.GetComponent<TraversalLink>();
            bool contact = false, reader = false;
            foreach (Sensor sensor in padlock.transform.root.GetComponentsInChildren<Sensor>(true))
            {
                if (sensor.door == null) continue;
                bool on = sensor.door == door || (link != null && link.opens != null && System.Array.IndexOf(link.opens, sensor.door) >= 0);
                if (!on) continue;
                if (sensor.kind == SensorKind.Contact) contact = true;
                if (sensor.kind == SensorKind.ForcedDoor) reader = true;
            }

            if (contact) parts.Add("contact");
            if (reader) parts.Add("card reader, alarmed");
            return string.Join(", ", parts);
        }

        public static string SensorFacts(SensorKind kind)
        {
            switch (kind)
            {
                case SensorKind.Contact: return "contact";
                case SensorKind.GlassBreak: return "glass-break detector";
                case SensorKind.ForcedDoor: return "access contact";
                default: return "seismic detector";
            }
        }

        // The keypad's display: the zone list as the installer labelled it and, without a standby battery, BATTERY FAULT.
        public static string KeypadFacts(Transform level, AlarmPanel panel)
        {
            var zones = new List<string>();
            foreach (Sensor sensor in level.GetComponentsInChildren<Sensor>(true))
                if (!string.IsNullOrEmpty(sensor.zone) && !zones.Contains(sensor.zone)) zones.Add(sensor.zone);
            zones.Sort(System.StringComparer.Ordinal);
            string facts = "zones: " + string.Join(", ", zones);
            if (panel != null && !panel.standbyBattery) facts += "; BATTERY FAULT";
            return facts;
        }

        // The closing checklist: the alarm code and the openings staff check when they lock up.
        public static string ChecklistFacts(Transform level)
        {
            AlarmPanel panel = level.GetComponentInChildren<AlarmPanel>(true);
            var checkedAtClosing = new List<string>();
            foreach (Lock padlock in level.GetComponentsInChildren<Lock>(true))
                if (padlock.checkedAtClosing) checkedAtClosing.Add(padlock.name.ToLowerInvariant());
            return $"alarm code {(panel != null ? panel.code : "?")}; checked at closing: {string.Join(", ", checkedAtClosing)}";
        }

        public static string MaglockFacts(Transform level, Maglock maglock)
        {
            foreach (BreakGlass glass in level.GetComponentsInChildren<BreakGlass>(true))
            {
                if (glass.maglock != maglock) continue;
                RoomVolume room = null;
                foreach (RoomVolume v in level.GetComponentsInChildren<RoomVolume>(true))
                    if (v.bounds.Contains(glass.transform.position + Vector3.up * 0.5f)) { room = v; break; }
                return "maglock; green break-glass on the " + (room != null ? room.roomName.ToLowerInvariant() : "far") + " side";
            }

            return "maglock";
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
