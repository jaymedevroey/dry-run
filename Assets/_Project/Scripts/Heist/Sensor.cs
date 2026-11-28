using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    public enum SensorKind { Contact, GlassBreak, ForcedDoor, Seismic }

    // M4.03 M4.10, GDD 13.3 zone table. One alarm zone; reports to AlarmPanel.Instance, which decides.
    // Contact: trips when its door, lid or pane leaf starts to open, by any means.
    // GlassBreak: when its pane is smashed.
    // ForcedDoor: when its door opens while the door's lock was last unlocked by a tool (Lock.UnlockedBy == Tool);
    // a card, a keyholder (the guard opens it locked) or a hand from inside is a valid opening.
    // Seismic: after EscalationRules.SeismicSeconds of drilling on its safe in total, counted only while the zone is live.
    // entryRoute: the zone starts the entry delay instead of tripping at once (L1: the back door).
    // Placed by the level package (SecurityPass) under Level/Security/Alarm.
    public sealed class Sensor : MonoBehaviour
    {
        public string zone;                     // the keypad's zone name, e.g. "Z1 Front door"
        public SensorKind kind;
        public AlarmKind alarm = AlarmKind.Loud;
        public bool entryRoute;
        public Door door;                       // Contact, ForcedDoor
        public GlassPane pane;                  // GlassBreak
        public GlassPane[] alsoHears = new GlassPane[0]; // GlassBreak: more glass in its range (the front door's pane)
        public Safe safe;                       // Seismic

        // Left open at closing: the panel set without this zone for the night. Set by the panel.
        public bool Omitted { get; set; }

        // Seconds of drilling the seismic sensor has felt while live.
        public float SeismicSeconds { get; private set; }

        // The condition the sensor watches holds right now: the leaf standing open, the pane broken, a secure door
        // standing open after a tool. A seismic sensor has no standing condition.
        public bool IsOpen
        {
            get
            {
                switch (kind)
                {
                    case SensorKind.Contact: return door != null && door.IsOpen;
                    case SensorKind.GlassBreak: return (pane != null && pane.Broken) || AnyHeardBroken;
                    case SensorKind.ForcedDoor: return door != null && door.IsOpen && OpenedByTool;
                    default: return false;
                }
            }
        }

        // The lock that secures the watched opening: on the door itself, or on the traversal link a lid or pane
        // belongs to (L1: the roof hatch, the basement window).
        public Lock GuardedLock
        {
            get
            {
                if (door == null) return null;
                if (door.Lock != null) return door.Lock;
                TraversalLink link = door.GetComponentInParent<TraversalLink>();
                return link != null ? link.Lock : null;
            }
        }

        bool OpenedByTool
        {
            get
            {
                Lock guarded = GuardedLock;
                return guarded != null && guarded.UnlockedBy == LockOpener.Tool;
            }
        }

        bool AnyHeardBroken
        {
            get
            {
                if (alsoHears == null) return false;
                foreach (GlassPane heard in alsoHears)
                    if (heard != null && heard.Broken) return true;
                return false;
            }
        }

        AlarmPanel panel;
        GlassPane[] watchedHeard;
        Door watchedDoor;
        GlassPane watchedPane;
        Safe watchedSafe;

        void OnEnable()
        {
            panel = AlarmPanel.Instance != null ? AlarmPanel.Instance : FindAnyObjectByType<AlarmPanel>();
            if (panel != null) panel.Register(this);
            Watch();
        }

        void OnDisable() => Unwatch();

        // A test or the builder may wire the target after enable; pick it up on the next frame.
        void Update()
        {
            if (panel == null)
            {
                panel = AlarmPanel.Instance;
                if (panel != null) panel.Register(this);
            }

            if (watchedDoor != door || watchedPane != pane || watchedSafe != safe || watchedHeard != alsoHears)
            {
                Unwatch();
                Watch();
            }
        }

        void Watch()
        {
            watchedDoor = door;
            watchedPane = pane;
            watchedSafe = safe;
            if (watchedDoor != null) watchedDoor.Changed += OnDoor;
            if (watchedPane != null) watchedPane.Smashed += OnSmashed;
            if (watchedSafe != null) watchedSafe.Worked += OnWorked;
            watchedHeard = alsoHears;
            if (watchedHeard != null)
                foreach (GlassPane heard in watchedHeard)
                    if (heard != null) heard.Smashed += OnSmashed;
        }

        void Unwatch()
        {
            if (watchedDoor != null) watchedDoor.Changed -= OnDoor;
            if (watchedPane != null) watchedPane.Smashed -= OnSmashed;
            if (watchedSafe != null) watchedSafe.Worked -= OnWorked;
            if (watchedHeard != null)
                foreach (GlassPane heard in watchedHeard)
                    if (heard != null) heard.Smashed -= OnSmashed;
            watchedHeard = null;
            watchedDoor = null;
            watchedPane = null;
            watchedSafe = null;
        }

        void OnDoor(Door changed, bool opened)
        {
            if (!opened || panel == null) return;
            if (kind == SensorKind.Contact) panel.Report(this, zone + " tripped");
            else if (kind == SensorKind.ForcedDoor && OpenedByTool) panel.Report(this, zone + " tripped: forced entry");
        }

        void OnSmashed(GlassPane smashed)
        {
            if (kind == SensorKind.GlassBreak && panel != null) panel.Report(this, zone + " tripped");
        }

        void OnWorked(Safe worked, float seconds)
        {
            if (kind != SensorKind.Seismic || panel == null || !panel.Live(this)) return;
            SeismicSeconds += seconds;
            if (SeismicSeconds >= EscalationRules.SeismicSeconds - 1e-4f) panel.Report(this, zone + " tripped");
        }
    }
}
