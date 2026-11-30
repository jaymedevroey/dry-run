using System.Collections.Generic;
using System.Text;
using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // The rules that put an IntelSubject on everything in a level the player can learn about. Runtime code so that
    // PlayMode tests can run it on worlds they build; the level builder calls it through EditorTools.IntelPass.
    public static class IntelPlacement
    {
        public const string FocusName = "Intel Focus";

        // Ranges are how far a thing is made out at all (the read range for lock facts is IntelSubject.ReadRange).
        public const float RoomRange = 15f;
        public const float DoorRange = 12f;
        public const float CameraRange = 12f;
        public const float GuardRange = 15f;
        public const float LootRange = 8f;
        public const float SafeRange = 10f;
        public const float KeyCardRange = 6f;
        public const float BeltCardRange = 4f;
        public const float FuseBoxRange = 8f;
        public const float GetawayRange = 30f;
        public const float SensorRange = 4f;       // M4.11: a contact or detector is made out from 4 m
        public const float PanelRange = 4f;
        public const float MaglockRange = 4f;
        public const float HidingRange = 6f;

        // A room's focus is its centre at standing eye height above its floor.
        const float RoomFocusHeight = 1.5f;
        const float PlaceFocusHeight = 1f;
        const float GetawayFocusHeight = 2.4f;   // above the roof of a van parked on the bay
        const float SolidProbe = 0.005f;      // a point, all but: a card lies 1.5 cm proud of its counter

        public static void Apply(Transform level, List<string> problems)
        {
            var inSafes = new HashSet<GameObject>();
            foreach (Safe safe in level.GetComponentsInChildren<Safe>(true))
                if (safe.contents != null)
                    foreach (GameObject item in safe.contents)
                        if (item != null) inSafes.Add(item);

            foreach (RoomVolume volume in level.GetComponentsInChildren<RoomVolume>(true))
                Add(volume.gameObject, IntelKind.Room, volume.roomName, () => RoomFocus(volume), RoomRange);

            foreach (Door door in level.GetComponentsInChildren<Door>(true))
            {
                bool entry = door.GetComponent<EntryPoint>() != null;
                if (!entry && door.GetComponent<Lock>() == null) continue;
                Vector3 point = door.leaf != null ? door.leaf.transform.position : door.transform.position;
                Add(door.gameObject, entry ? IntelKind.Entry : IntelKind.Door, door.name, () => FocusAt(door.transform, point), DoorRange);
            }

            foreach (TraversalLink link in level.GetComponentsInChildren<TraversalLink>(true))
            {
                bool entry = link.GetComponent<EntryPoint>() != null;
                if (!entry && link.GetComponent<Lock>() == null) continue;
                Add(link.gameObject, entry ? IntelKind.Entry : IntelKind.Door, link.name, () => FocusAt(link.transform, Barrier(link)), DoorRange);
            }

            foreach (EntryPoint entry in level.GetComponentsInChildren<EntryPoint>(true))
                if (entry.GetComponent<Door>() == null && entry.GetComponent<TraversalLink>() == null)
                    Add(entry.gameObject, IntelKind.Entry, entry.name, () => Raised(entry.transform), DoorRange);

            foreach (SecurityCamera camera in level.GetComponentsInChildren<SecurityCamera>(true))
                Add(camera.gameObject, IntelKind.Camera, camera.name, () => camera.head, CameraRange);

            foreach (Guard guard in level.GetComponentsInChildren<Guard>(true))
            {
                Transform body = guard.transform.Find("Body");
                Add(guard.gameObject, IntelKind.Guard, guard.name,
                    () => body != null ? body : FocusAt(guard.transform, guard.transform.position + Vector3.up * 1.2f), GuardRange);
            }

            foreach (Loot loot in level.GetComponentsInChildren<Loot>(true))
            {
                if (InSafe(loot.transform, inSafes)) continue;
                Add(loot.gameObject, IntelKind.Loot, loot.label, null, LootRange);
            }

            foreach (Safe safe in level.GetComponentsInChildren<Safe>(true))
                Add(safe.gameObject, IntelKind.Safe, safe.name, null, SafeRange);
            foreach (KeyCard card in level.GetComponentsInChildren<KeyCard>(true))
                Add(card.gameObject, IntelKind.KeyCard, card.name, null, KeyCardRange);
            foreach (Pickpocket belt in level.GetComponentsInChildren<Pickpocket>(true))
                Add(belt.gameObject, IntelKind.KeyCard, belt.name, null, BeltCardRange);
            foreach (FuseBox box in level.GetComponentsInChildren<FuseBox>(true))
                Add(box.gameObject, IntelKind.FuseBox, box.name, null, FuseBoxRange);
            foreach (SafeCodeNote note in level.GetComponentsInChildren<SafeCodeNote>(true))
                Add(note.gameObject, IntelKind.Note, note.name, null, 0f, true);
            foreach (GetawaySpot spot in level.GetComponentsInChildren<GetawaySpot>(true))
                Add(spot.gameObject, IntelKind.Getaway, spot.name,
                    () => FocusAt(spot.transform, spot.transform.position + Vector3.up * GetawayFocusHeight), GetawayRange);

            // M4.11, M4.08: the alarm and the places to hide.
            foreach (Sensor sensor in level.GetComponentsInChildren<Sensor>(true))
                Add(sensor.gameObject, IntelKind.Sensor, sensor.name, null, SensorRange);
            foreach (AlarmPanel panel in level.GetComponentsInChildren<AlarmPanel>(true))
                Add(panel.gameObject, IntelKind.Panel, "Alarm panel", null, PanelRange);
            foreach (Keypad keypad in level.GetComponentsInChildren<Keypad>(true))
                Add(keypad.gameObject, IntelKind.Panel, "Alarm keypad", null, 0f, true);
            foreach (AlarmCodeNote note in level.GetComponentsInChildren<AlarmCodeNote>(true))
                Add(note.gameObject, IntelKind.Note, "Closing checklist", null, 0f, true);
            foreach (Maglock maglock in level.GetComponentsInChildren<Maglock>(true))
            {
                // The subject sits on the magnet, a child of the door: the door root carries the door's own subject.
                Transform magnet = maglock.transform.Find(MagnetName);
                if (magnet == null) { problems.Add($"Intel: maglock on {maglock.name} has no {MagnetName} child"); continue; }
                // Read where the level put its tell (an "Intel Focus" child: the armature's bolt caps on the approach face), else on the magnet.
                Add(magnet.gameObject, IntelKind.Maglock, maglock.name + " maglock", () => magnet.Find(FocusName), MaglockRange);
            }

            foreach (HidingSpot spot in level.GetComponentsInChildren<HidingSpot>(true))
                Add(spot.gameObject, IntelKind.HidingSpot, spot.name, () => FocusAt(spot.transform, HideFocus(spot)), HidingRange);

            Validate(level, problems);
        }

        public const string MagnetName = "Maglock";

        // A hiding spot is seen at the face of its volume nearest its opening, at half its height (at most 0.6 m),
        // just outside it, so a shut locker door or a cloth does not hide what is being looked for.
        public static Vector3 HideFocus(HidingSpot spot)
        {
            Bounds v = spot.volume;
            Vector3 o = spot.opening;
            float y = v.min.y + Mathf.Min(0.6f, v.size.y * 0.5f);
            var faces = new[]
            {
                new Vector3(v.min.x - 0.12f, y, v.center.z), new Vector3(v.max.x + 0.12f, y, v.center.z),
                new Vector3(v.center.x, y, v.min.z - 0.12f), new Vector3(v.center.x, y, v.max.z + 0.12f),
            };
            Vector3 best = faces[0];
            foreach (Vector3 f in faces)
                if (new Vector2(f.x - o.x, f.z - o.z).sqrMagnitude < new Vector2(best.x - o.x, best.z - o.z).sqrMagnitude) best = f;
            return best;
        }

        // Ids for subjects that have none, then the checks: one id per subject, and a focus that can be seen.
        static void Validate(Transform level, List<string> problems)
        {
            Physics.SyncTransforms();
            var owners = new Dictionary<string, IntelSubject>();
            var hits = new Collider[16];
            foreach (IntelSubject subject in level.GetComponentsInChildren<IntelSubject>(true))
            {
                if (string.IsNullOrEmpty(subject.id)) subject.id = PathOf(subject.transform, level);
                if (string.IsNullOrEmpty(subject.label)) subject.label = subject.name;

                if (owners.TryGetValue(subject.id, out IntelSubject first))
                    problems.Add($"Intel: id {subject.id} is used by {PathOf(first.transform, level)} and {PathOf(subject.transform, level)}");
                else owners.Add(subject.id, subject);

                if (subject.Range <= 0f) problems.Add($"Intel: {subject.id} has no range");

                Vector3 focus = subject.Focus;
                int count = Physics.OverlapSphereNonAlloc(focus, SolidProbe, hits, Sight.Mask, QueryTriggerInteraction.Ignore);
                for (int i = 0; i < count; i++)
                {
                    if (hits[i].transform.IsChildOf(subject.transform)) continue;
                    problems.Add($"Intel: {subject.id} has its focus {focus} inside {PathOf(hits[i].transform, level)}");
                    break;
                }
            }
        }

        // The focus is made only for a subject that is actually added, so a level's own subject leaves no stray points.
        static void Add(GameObject target, IntelKind kind, string label, System.Func<Transform> focus, float range, bool closeOnly = false)
        {
            if (target.GetComponent<IntelSubject>() != null) return;
            var subject = target.AddComponent<IntelSubject>();
            subject.kind = kind;
            subject.label = label;
            subject.focus = focus != null ? focus() : null;
            subject.range = range;
            subject.closeOnly = closeOnly;
        }

        // A fixed point under the subject's root, so a swinging leaf or a turning head never moves what is looked for.
        static Transform FocusAt(Transform parent, Vector3 position)
        {
            var point = new GameObject(FocusName).transform;
            point.SetParent(parent, false);
            point.position = position;
            return point;
        }

        // A place marked on the ground (a parking spot, an entry with nothing to open) is looked for a metre above it.
        static Transform Raised(Transform place) => FocusAt(place, place.position + Vector3.up * PlaceFocusHeight);

        static Transform RoomFocus(RoomVolume volume)
        {
            Bounds bounds = volume.bounds;
            float y = Mathf.Clamp(volume.anchor.y + RoomFocusHeight, bounds.min.y, bounds.max.y);
            return FocusAt(volume.transform, new Vector3(bounds.center.x, y, bounds.center.z));
        }

        // The leaf a link passes through nearest the middle of its route: the pane of a window, the lid of a hatch. A link
        // with several barriers (L1's basement window: the grille on the facade, then the pane at the foot of the light
        // shaft) is scouted at the first one met from its start: the grille, which stands where the street sees it.
        static Vector3 Barrier(TraversalLink link)
        {
            if (link.barriers != null && link.barriers.Length > 1 && link.opens != null && link.opens.Length > 0 && link.opens[0] != null && link.opens[0].leaf != null)
                return link.opens[0].leaf.transform.position;
            Vector3 middle = link.waypoints != null && link.waypoints.Length > 0
                ? (link.StartPoint + link.EndPoint) * 0.5f
                : link.transform.position;
            Vector3 best = middle;
            float nearest = float.PositiveInfinity;
            if (link.opens == null) return best;
            foreach (Door door in link.opens)
            {
                if (door == null || door.leaf == null) continue;
                float distance = (door.leaf.transform.position - middle).sqrMagnitude;
                if (distance >= nearest) continue;
                nearest = distance;
                best = door.leaf.transform.position;
            }

            return best;
        }

        static bool InSafe(Transform item, HashSet<GameObject> inSafes)
        {
            for (Transform t = item; t != null; t = t.parent)
                if (inSafes.Contains(t.gameObject)) return true;
            return false;
        }

        // The path under the level. A name repeated among siblings gets its place among them ("watch box #2").
        public static string PathOf(Transform target, Transform level)
        {
            var segments = new List<string>();
            for (Transform t = target; t != null && t != level; t = t.parent)
            {
                int place = 1;
                if (t.parent != null)
                    for (int i = 0; i < t.GetSiblingIndex(); i++)
                        if (t.parent.GetChild(i).name == t.name) place++;
                segments.Add(place > 1 ? $"{t.name} #{place}" : t.name);
            }

            var path = new StringBuilder();
            for (int i = segments.Count - 1; i >= 0; i--)
            {
                path.Append(segments[i]);
                if (i > 0) path.Append('/');
            }

            return path.ToString();
        }
    }
}
