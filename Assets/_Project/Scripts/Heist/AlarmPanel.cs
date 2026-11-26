using System.Collections.Generic;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the alarm package (M4.03 M4.04 M4.10). GDD 13.3.
    // The building's intruder alarm. Set at night from the start, with every zone omitted that was left open at closing
    // (Session.Unlatched). A tripped zone raises HeistState.RaiseAlarm with the zone's kind; a loud alarm commands
    // lockdown (HeistState.SetLockdown) while the panel has power. No power and no standby battery: every zone is dead.
    // Power back: the panel resumes set and an open zone trips after EscalationRules.ResumeTripSeconds.
    // Disarmed by the code at a Keypad. Lives under Level/Security, so a test that switches security off has no alarm.
    // Inert until the alarm package lands: IsSet is false and nothing trips.
    public sealed class AlarmPanel : MonoBehaviour
    {
        public static AlarmPanel Instance { get; private set; }

        public string code = EscalationRules.L1AlarmCode;
        public bool standbyBattery;                   // L1: false (the keypad shows BATTERY FAULT)
        public float entryDelaySeconds = EscalationRules.EntryDelaySeconds;

        public bool IsSet { get; private set; }
        public bool Powered => HeistState.Instance == null || HeistState.Instance.PowerOn || standbyBattery;

        // Seconds left to enter the code after an entry-route zone opened; negative when no entry delay runs.
        // The HUD shows the keypad beeping while this runs (the escalation package draws it).
        public float EntryDelayRemaining { get; private set; } = -1f;

        public IReadOnlyList<Sensor> Zones => zones;
        readonly List<Sensor> zones = new List<Sensor>();

        void OnEnable() => Instance = this;

        void OnDisable()
        {
            if (Instance == this) Instance = null;
        }

        // Sensors register themselves on enable.
        public void Register(Sensor sensor)
        {
            if (sensor != null && !zones.Contains(sensor)) zones.Add(sensor);
        }

        // A sensor reports that it sees its condition (contact open, glass broken, forced door, drilling).
        // The alarm package decides: set, powered, not omitted, entry delay, then the alarm of the sensor's kind.
        public void Report(Sensor sensor, string reason) { }

        // The code typed at a keypad. True when it matched and the panel is now unset.
        public bool Disarm(string typed) => false;

        // Tests only: unset with no code and no event.
        public void ForceDisarm() => IsSet = false;
    }
}
