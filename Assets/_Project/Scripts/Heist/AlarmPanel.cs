using System.Collections.Generic;
using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // M4.03 M4.04 M4.10, GDD 13.3 and 13.4. The building's intruder alarm.
    // Set at night start in perimeter mode: every registered zone is set, and a zone that is open at that moment or
    // whose opening was left unlatched by day (Session.Unlatched) is omitted for the night (force-set).
    // A live zone (set, powered, not omitted) that sees its condition trips once: HeistState.RaiseAlarm with the zone's
    // kind and position. An entry-route zone starts the entry delay instead and trips when it runs out.
    // No power and no standby battery: every zone is dead, the siren is off and the entry delay pauses.
    // Power back: the panel is still set; each zone open at that moment trips after EscalationRules.ResumeTripSeconds
    // and an entry-route zone (open, or with its delay paused) restarts its delay.
    // Lockdown: a loud alarm from any source (a zone, the guard) while powered commands HeistState.SetLockdown(true);
    // one raised without power commands it when power returns. The code at a Keypad unsets every zone and silences the
    // siren; it does not lift lockdown or cancel what was already signalled.
    public sealed class AlarmPanel : MonoBehaviour
    {
        public static AlarmPanel Instance { get; private set; }

        public string code = EscalationRules.L1AlarmCode;
        public bool standbyBattery;                   // L1: false (the keypad shows BATTERY FAULT)
        public float entryDelaySeconds = EscalationRules.EntryDelaySeconds;

        public bool IsSet { get; private set; }
        public bool Powered => HeistState.Instance == null || HeistState.Instance.PowerOn || standbyBattery;

        // Seconds left to enter the code after an entry-route zone opened; negative when no entry delay runs.
        // The HUD shows the keypad beeping while this runs (the escalation package draws it). It stands still while the
        // panel has no power.
        public float EntryDelayRemaining { get; private set; } = -1f;

        // The external sounder: on after a loud alarm while the panel has power, until the code silences it.
        public bool Sounding => loudAlarm && Powered && !silenced;

        public IReadOnlyList<Sensor> Zones => zones;
        readonly List<Sensor> zones = new List<Sensor>();
        readonly HashSet<Sensor> tripped = new HashSet<Sensor>();
        readonly List<Sensor> resumeZones = new List<Sensor>();
        float resumeTimer = -1f;
        Sensor entrySensor;
        bool loudAlarm;
        bool lockdownPending;
        bool silenced;
        bool wasPowered = true;
        HeistState heist;

        void OnEnable()
        {
            Instance = this;
            foreach (Sensor sensor in FindObjectsByType<Sensor>(FindObjectsInactive.Exclude)) Register(sensor);
            Subscribe();
        }

        void OnDisable()
        {
            if (Instance == this) Instance = null;
            Unsubscribe();
        }

        void Start()
        {
            Subscribe();
            if (Session.Phase == LevelPhase.Night) Set();
        }

        void Set()
        {
            IsSet = true;
            foreach (Sensor sensor in zones) sensor.Omitted = LeftOpen(sensor);
        }

        // Open at closing: the leaf or lid standing open, or the opening's lock left unlatched by day.
        static bool LeftOpen(Sensor sensor)
        {
            if (sensor.IsOpen) return true;
            Lock guarded = sensor.GuardedLock;
            return guarded != null && Session.Unlatched.Contains(guarded.Id);
        }

        // Sensors register themselves on enable. One that comes in after the panel set is set the same way.
        public void Register(Sensor sensor)
        {
            if (sensor == null || zones.Contains(sensor)) return;
            zones.Add(sensor);
            if (IsSet) sensor.Omitted = LeftOpen(sensor);
        }

        // The zone would trip right now if its condition held: set, powered and not omitted. Z8-style inputs
        // (PanicButton) do not go through the panel.
        public bool Live(Sensor sensor) => IsSet && Powered && sensor != null && !sensor.Omitted;

        public bool Tripped(Sensor sensor) => tripped.Contains(sensor);

        // A sensor reports that it sees its condition (contact open, glass broken, forced door, drilling done).
        public void Report(Sensor sensor, string reason)
        {
            if (!Live(sensor) || tripped.Contains(sensor) || !zones.Contains(sensor)) return;
            if (sensor.entryRoute)
            {
                if (EntryDelayRemaining < 0f)
                {
                    EntryDelayRemaining = entryDelaySeconds;
                    entrySensor = sensor;
                }

                return;
            }

            Trip(sensor, reason);
        }

        // The code typed at a keypad. True when it matched; the panel is then unset. The keypad is dead without power.
        public bool Disarm(string typed)
        {
            if (!Powered || typed != code) return false;
            IsSet = false;
            EntryDelayRemaining = -1f;
            entrySensor = null;
            resumeZones.Clear();
            resumeTimer = -1f;
            silenced = true;
            return true;
        }

        // Tests only: unset with no code and no event.
        public void ForceDisarm()
        {
            IsSet = false;
            EntryDelayRemaining = -1f;
            entrySensor = null;
            resumeZones.Clear();
            resumeTimer = -1f;
        }

        void Trip(Sensor sensor, string reason)
        {
            tripped.Add(sensor);
            HeistState state = HeistState.Instance;
            if (state == null) return;
            state.RaiseAlarm(sensor.alarm, string.IsNullOrEmpty(reason) ? sensor.zone + " tripped" : reason, sensor.transform.position);
            if (sensor.alarm == AlarmKind.Loud) OnLoud();
        }

        void OnAlarmRaised(AlarmKind kind, string reason)
        {
            if (kind == AlarmKind.Loud) OnLoud();
        }

        void OnLoud()
        {
            loudAlarm = true;
            silenced = false;
            if (Powered) Lockdown();
            else lockdownPending = true;
        }

        void Lockdown()
        {
            lockdownPending = false;
            if (HeistState.Instance != null && !HeistState.Instance.LockdownEngaged) HeistState.Instance.SetLockdown(true);
        }

        void Update()
        {
            Subscribe();
            if (Session.Phase != LevelPhase.Night) return;

            bool powered = Powered;
            if (powered != wasPowered)
            {
                wasPowered = powered;
                if (powered) OnPowerBack();
                else
                {
                    resumeZones.Clear();
                    resumeTimer = -1f;
                }
            }

            if (!powered) return;

            if (resumeTimer >= 0f)
            {
                resumeTimer -= Time.deltaTime;
                if (resumeTimer <= 0f)
                {
                    resumeTimer = -1f;
                    var due = new List<Sensor>(resumeZones);
                    resumeZones.Clear();
                    foreach (Sensor sensor in due)
                        if (Live(sensor) && !tripped.Contains(sensor)) Trip(sensor, sensor.zone + " open when the power came back");
                }
            }

            if (EntryDelayRemaining >= 0f)
            {
                if (!IsSet)
                {
                    EntryDelayRemaining = -1f;
                    entrySensor = null;
                    return;
                }

                EntryDelayRemaining -= Time.deltaTime;
                if (EntryDelayRemaining <= 0f)
                {
                    EntryDelayRemaining = -1f;
                    Sensor sensor = entrySensor;
                    entrySensor = null;
                    if (sensor != null && Live(sensor) && !tripped.Contains(sensor))
                        Trip(sensor, sensor.zone + ": entry delay ran out");
                }
            }
        }

        void OnPowerBack()
        {
            if (lockdownPending) Lockdown();
            if (!IsSet) return;

            bool delayWasRunning = EntryDelayRemaining >= 0f;
            foreach (Sensor sensor in zones)
            {
                if (sensor == null || sensor.Omitted || tripped.Contains(sensor)) continue;
                if (sensor.entryRoute)
                {
                    if (sensor.IsOpen || (delayWasRunning && sensor == entrySensor))
                    {
                        EntryDelayRemaining = entryDelaySeconds;
                        entrySensor = sensor;
                    }
                }
                else if (sensor.IsOpen) resumeZones.Add(sensor);
            }

            if (resumeZones.Count > 0) resumeTimer = EscalationRules.ResumeTripSeconds;
        }

        // HeistState may come up after the panel (tests build either first); attach once it exists.
        void Subscribe()
        {
            if (heist == HeistState.Instance) return;
            Unsubscribe();
            heist = HeistState.Instance;
            if (heist == null) return;
            heist.AlarmRaised += OnAlarmRaised;
            wasPowered = Powered;
        }

        void Unsubscribe()
        {
            if (heist != null) heist.AlarmRaised -= OnAlarmRaised;
            heist = null;
        }
    }
}
