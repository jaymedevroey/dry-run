using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    public enum SensorKind { Contact, GlassBreak, ForcedDoor, Seismic }

    // M4 contract stub, owned by the alarm package (M4.03 M4.10). GDD 13.3 zone table.
    // One alarm zone. Contact: trips when its door or flap opens. GlassBreak: when its pane is smashed.
    // ForcedDoor: when its door opens while the door's lock was last unlocked by a tool (Lock.UnlockedBy == Tool);
    // a card, a keyholder (the guard opens it locked) or a hand from inside is a valid opening.
    // Seismic: after EscalationRules.SeismicSeconds of drilling on its safe (Safe.Worked).
    // entryRoute: the zone starts the entry delay instead of tripping at once (L1: the back door).
    // Placed by the level package (SecurityPass) under Level/Security/Alarm; reports to AlarmPanel.Instance.
    public sealed class Sensor : MonoBehaviour
    {
        public string zone;                     // the keypad's zone name, e.g. "Z1 Front door"
        public SensorKind kind;
        public AlarmKind alarm = AlarmKind.Loud;
        public bool entryRoute;
        public Door door;                       // Contact, ForcedDoor
        public GlassPane pane;                  // GlassBreak
        public Safe safe;                       // Seismic

        // Left open at closing: the panel set without this zone for the night. Set by the alarm package.
        public bool Omitted { get; set; }

        // The condition the sensor watches holds right now (door open, pane broken). The alarm package implements it.
        public bool IsOpen => false;
    }
}
