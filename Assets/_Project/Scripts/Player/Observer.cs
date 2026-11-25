using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;

namespace DryRun.Player
{
    // On the player. A subject is learned once it has been in view (Sight's cone, range and clear-line rule from the
    // eye, within the subject's Range) for `dwell` seconds without a break; the record goes to Session.Intel together
    // with the records of everything it reveals. A room is also learned by standing in it for `dwell` seconds.
    // Doors, entries and the safe are learned in two steps: their position from anywhere in range, their lock facts
    // only after a dwell from within IntelSubject.ReadRange. Runs by day and at night; not in the planning phase.
    public sealed class Observer : MonoBehaviour
    {
        public float fov = 60f;
        public float dwell = 0.6f;

        // How much is known about one subject: nothing, its position (from afar), or everything.
        const int Unknown = 0, Seen = 1, Read = 2;

        sealed class Watch
        {
            public int known;        // the most this observer has learned about it
            public int most;         // the most there is to learn: Read, or Seen when nothing waits for the read range
            public int timing;       // the level the running timer is for; a change of level restarts it
            public float timer;
        }

        readonly Dictionary<IntelSubject, Watch> watches = new Dictionary<IntelSubject, Watch>();
        FirstPersonController player;
        Intel intel;
        RoomVolume standingIn;
        IntelSubject standingSubject;
        float standingTimer;

        void Awake() => player = GetComponent<FirstPersonController>();

        void Update() => Tick(Time.deltaTime);

        // One observation step. Public so a test can drive it on its own and measure what it costs.
        public void Tick(float deltaTime)
        {
            if (Session.Phase == LevelPhase.Planning || player == null || player.cameraPivot == null) return;

            // A new run starts a new store: everything known so far is forgotten with it.
            if (!ReferenceEquals(intel, Session.Intel))
            {
                intel = Session.Intel;
                watches.Clear();
                standingIn = null;
            }

            Vector3 eye = player.EyePosition;
            Vector3 forward = player.cameraPivot.forward;
            IReadOnlyList<IntelSubject> subjects = IntelSubject.Active;
            for (int i = 0; i < subjects.Count; i++) Look(subjects[i], eye, forward, deltaTime);

            Stand(deltaTime);
        }

        void Look(IntelSubject subject, Vector3 eye, Vector3 forward, float deltaTime)
        {
            Watch watch = WatchOf(subject);
            if (watch.known >= watch.most) return;

            Vector3 point = subject.Focus;
            float distance = Vector3.Distance(eye, point);
            if (!InView(subject, eye, forward, point, distance))
            {
                watch.timer = 0f;
                return;
            }

            int level = watch.most == Read && distance > IntelSubject.ReadRange ? Seen : watch.most;
            if (level <= watch.known)
            {
                watch.timer = 0f;
                return;
            }

            if (level != watch.timing)
            {
                watch.timing = level;
                watch.timer = 0f;
            }

            watch.timer += deltaTime;
            if (watch.timer < dwell) return;
            watch.timer = 0f;
            Learn(subject, watch, level);
        }

        // Sight.CanSeePoint, except that the subject does not hide itself: a line that first meets the subject's own
        // collider (a door leaf, the safe body, a box of loot) has reached what it was looking for.
        bool InView(IntelSubject subject, Vector3 eye, Vector3 forward, Vector3 point, float distance)
        {
            if (distance > subject.Range || Vector3.Angle(forward, point - eye) > fov * 0.5f) return false;
            if (!Physics.Linecast(eye, point, out RaycastHit hit, Sight.ThroughGlassMask, QueryTriggerInteraction.Ignore)) return true;
            return hit.collider.transform.IsChildOf(subject.transform);
        }

        void Stand(float deltaTime)
        {
            RoomVolume room = RoomVolume.At(player.transform.position);
            if (room != standingIn)
            {
                standingIn = room;
                standingSubject = room != null ? room.GetComponent<IntelSubject>() : null;
                standingTimer = 0f;
            }

            if (standingSubject == null || !standingSubject.isActiveAndEnabled) return;
            Watch watch = WatchOf(standingSubject);
            if (watch.known >= watch.most) return;
            standingTimer += deltaTime;
            if (standingTimer >= dwell) Learn(standingSubject, watch, watch.most);
        }

        Watch WatchOf(IntelSubject subject)
        {
            if (watches.TryGetValue(subject, out Watch watch)) return watch;
            watch = new Watch { most = subject.HasCloseFacts ? Read : Seen };
            watch.known = KnownLevel(subject, watch.most);
            watches.Add(subject, watch);
            return watch;
        }

        // What the store already holds, so a second visit never overwrites a read lock with a glimpse.
        int KnownLevel(IntelSubject subject, int most)
        {
            IntelRecord known = intel.Get(subject.id);
            if (known == null) return Unknown;
            if (most == Seen) return Seen;
            return known.facts != null ? Read : Seen;
        }

        void Learn(IntelSubject subject, Watch watch, int level)
        {
            watch.known = Mathf.Max(watch.known, KnownLevel(subject, watch.most));
            if (level > watch.known)
            {
                intel.Learn(subject.Describe(level == Read || watch.most == Seen));
                watch.known = level;
            }

            if (subject.reveals == null) return;
            foreach (IntelSubject revealed in subject.reveals)
            {
                if (revealed == null) continue;
                intel.Learn(revealed.Describe());
                if (watches.TryGetValue(revealed, out Watch other)) other.known = other.most;
            }
        }
    }
}
