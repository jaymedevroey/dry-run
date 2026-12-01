using System;
using System.Collections.Generic;
using System.Globalization;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    public interface IWatcher
    {
        float Meter { get; }
    }

    // The mission state of the loaded scene, by Session.Phase (GDD sections 7 and 12):
    // Day: the shop is open. A Recon runs the visit; nothing raises an alarm. When the visit is over the outcome is
    //      shown for reconOutcomeSeconds, then the plan board loads.
    // Planning: nothing in the mission runs; the player is frozen behind the plan board.
    // Night: the heist. Set up from Session.Plan when there is one: entry, loadout, van; otherwise the level defaults.
    [DefaultExecutionOrder(-100)]
    public sealed class HeistState : MonoBehaviour
    {
        public enum Phase { Stealth, Alarm, Ended }

        public static HeistState Instance { get; private set; }

        public float reconOutcomeSeconds = 4f;
        public int lootTotal;
        public Vector3 fuseBoxStand;

        public Phase Current { get; private set; }
        public bool Won { get; private set; }
        public string Outcome { get; private set; }
        public string AlarmReason { get; private set; }
        public int Loot { get; private set; }
        public bool PowerOn { get; private set; } = true;

        // The police side of the night (GDD 13.5): the stage clock and the officers. Null by day and at the plan board.
        public PoliceResponse Police => police;

        // The night's alarm kind and where its latest accepted signal came from (a sensor, the guard); null before any
        // alarm or when the source is unknown. A loud alarm after a silent one raises Kind to Loud (GDD 13.2).
        public AlarmKind? Kind { get; private set; }
        public Vector3? AlarmSource { get; private set; }

        // The building's alert ladder (GDD 13.1): the highest of what the guards and the alarm say. Below Alarm it
        // follows the guards and falls back when they do; from the first alarm on it only rises.
        public AlertLevel Alert
        {
            get
            {
                alertPeak = NextAlert(alertPeak, GuardAlert(), Current != Phase.Stealth && Kind.HasValue, LockdownEngaged,
                    police != null ? police.Stage : 0);
                return alertPeak;
            }
        }

        // M4 contract. Lockdown commanded by the alarm panel (AlarmPanel calls SetLockdown on a loud alarm with power).
        public bool LockdownEngaged { get; private set; }

        // How the night ended (GDD 13.8); None while it runs. Any take is a win, Arrested is the only failure, and
        // Empty is neither.
        public RunOutcome Result { get; private set; }
        public bool Failed => Result == RunOutcome.Arrested;

        // Heat this night added to Session.Heat when it ended (after the cap), and the heat it started with.
        public int HeatGained { get; private set; }
        public int HeatAtStart { get; private set; }

        // M4 contract events. AlarmRaised: every alarm that is accepted: the first of the night, and a loud one after a
        // silent one.
        // PowerChanged: the grid switched. RunEnded: the night is over (Won and Outcome are set).
        public event Action<AlarmKind, string> AlarmRaised;
        public event Action<bool> PowerChanged;
        public event Action RunEnded;

        // Night only: true when the loadout came from Session.Plan, so the loadout screen stays shut.
        public bool LoadoutFromPlan { get; private set; }

        // Day only: seconds left on the outcome screen before the plan board loads; negative while the visit runs.
        public float ReconOutcomeTimer { get; private set; } = -1f;

        public readonly List<IWatcher> Watchers = new List<IWatcher>();
        public readonly List<Guard> Guards = new List<Guard>();

        FirstPersonController player;
        Recon recon;
        PoliceResponse police;
        AlertLevel alertPeak;

        public FirstPersonController Player
        {
            get
            {
                if (player == null)
                {
                    GameObject found = GameObject.Find("Player");
                    if (found != null) player = found.GetComponent<FirstPersonController>();
                }

                return player;
            }
        }

        public float Awareness
        {
            get
            {
                float highest = 0f;
                foreach (IWatcher watcher in Watchers) highest = Mathf.Max(highest, watcher.Meter);
                return highest;
            }
        }

        void Awake()
        {
            Instance = this;
            // M6-L1: the next phase loads this level, not the default one. Only a scene the build can load by name counts
            // (a test world built in an empty scene does not).
            string scene = gameObject.scene.name;
            if (!string.IsNullOrEmpty(scene) && Application.CanStreamedLevelBeLoaded(scene)) Session.Level = scene;
            HeatAtStart = Session.Heat;
            if (Session.Phase == LevelPhase.Night)
            {
                police = GetComponent<PoliceResponse>();
                if (police == null) police = gameObject.AddComponent<PoliceResponse>();
            }

            if (Session.Phase != LevelPhase.Day) return;

            // The level does not place a Recon; the day visit always has one.
            recon = FindAnyObjectByType<Recon>(FindObjectsInactive.Include);
            if (recon == null) recon = new GameObject("Recon").AddComponent<Recon>();
        }

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        void Start()
        {
            FirstPersonController body = Player;
            ApplyDayCards(body);
            if (body == null) return;

            if (Session.Phase == LevelPhase.Planning)
            {
                body.Frozen = true;
                var observer = body.GetComponent<Observer>();
                if (observer != null) observer.enabled = false;
                return;
            }

            if (Session.Phase != LevelPhase.Night) return;
            KnowSafeCodeFromIntel(body);
            if (Session.Plan != null) ApplyPlan(Session.Plan, body);
        }

        void Update()
        {
            switch (Session.Phase)
            {
                case LevelPhase.Day:
                    UpdateDay();
                    break;
                case LevelPhase.Night:
                    _ = Alert;
                    UpdateNight();
                    break;
            }
        }

        void UpdateDay()
        {
            if (recon == null || !recon.Over) return;
            if (ReconOutcomeTimer < 0f)
            {
                ReconOutcomeTimer = reconOutcomeSeconds;
                if (Player != null) Player.Frozen = true;
            }

            ReconOutcomeTimer -= Time.deltaTime;
            if (ReconOutcomeTimer > 0f) return;
            ReconOutcomeTimer = 0f;
            enabled = false;
            Session.Load(LevelPhase.Planning);
        }

        void UpdateNight()
        {
            // The police clock runs on PoliceResponse.
            if (Current != Phase.Ended || Player == null) return;
            InputFrame input = Player.LastInput;
            if (input.restart) Reload(LevelPhase.Night);
            else if (input.plan) Reload(LevelPhase.Planning);
        }

        void Reload(LevelPhase phase)
        {
            enabled = false;
            Session.Load(phase);
        }

        // Only the night has an alarm. By day whoever makes the player out reports to the Recon instead.
        public void RaiseAlarm(string reason) => RaiseAlarm(AlarmKind.Loud, reason, null);

        // Every alarm input calls this: sensors and panic buttons, the guard and the camera (GDD 13.2).
        // The first alarm of either kind starts the night's alarm. A loud one after a silent one turns it loud and is
        // announced again (siren, lockdown, the guard responds); the police clock keeps running from the first.
        // Any other later alarm, of the same or a lower kind, changes nothing.
        public void RaiseAlarm(AlarmKind kind, string reason, Vector3? source)
        {
            if (Session.Phase != LevelPhase.Night || Current == Phase.Ended) return;
            if (Admin.On) return;   // admin mode: sensors, panels and panic buttons start nothing
            if (Current == Phase.Alarm && !(kind == AlarmKind.Loud && Kind == AlarmKind.Silent)) return;
            Current = Phase.Alarm;
            AlarmReason = reason;
            Kind = kind;
            AlarmSource = source;
            _ = Alert;
            AlarmRaised?.Invoke(kind, reason);
        }

        // M4 contract. The alarm panel commands lockdown on and off; maglocks and grilles read LockdownEngaged.
        public void SetLockdown(bool on)
        {
            LockdownEngaged = on;
            _ = Alert;
        }

        // GDD 13.1, one step of the ladder. peak: the level so far; guards: the highest any guard says (Unaware,
        // Suspicious or Search). Below Alarm the guards decide alone and the level can fall; from the first alarm the
        // alarm side (Alarm, Lockdown, Police 1..3) applies and the result never falls below the peak.
        public static AlertLevel NextAlert(AlertLevel peak, AlertLevel guards, bool alarmed, bool lockdown, int policeStage)
        {
            if (!alarmed && peak < AlertLevel.Alarm) return guards < AlertLevel.Alarm ? guards : AlertLevel.Search;
            AlertLevel alarm = AlertLevel.Alarm;
            if (lockdown) alarm = AlertLevel.Lockdown;
            if (policeStage >= 1) alarm = (AlertLevel)Mathf.Max((int)alarm, (int)AlertLevel.Police1 + Mathf.Min(policeStage, 3) - 1);
            AlertLevel now = (AlertLevel)Mathf.Max((int)alarm, (int)guards);
            return now > peak ? now : peak;
        }

        // What the guards say (GDD 13.1): investigating is Suspicious; searching, responding or chasing is Search.
        // Patrol, a task (power) and the post during an alarm say nothing.
        public AlertLevel GuardAlert()
        {
            AlertLevel highest = AlertLevel.Unaware;
            foreach (Guard guard in Guards)
            {
                if (guard == null || !guard.isActiveAndEnabled) continue;
                AlertLevel says = GuardSays(guard.Current);
                if (says > highest) highest = says;
            }

            return highest;
        }

        public static AlertLevel GuardSays(Guard.State state)
        {
            switch (state)
            {
                case Guard.State.Investigate: return AlertLevel.Suspicious;
                case Guard.State.Search:
                case Guard.State.Respond:
                case Guard.State.Chase: return AlertLevel.Search;
                default: return AlertLevel.Unaware;
            }
        }

        public void AddLoot(int value) => Loot += value;

        public void SetPower(bool on)
        {
            if (PowerOn == on) return;
            PowerOn = on;
            PowerChanged?.Invoke(on);
            if (on) return;
            foreach (Guard guard in Guards) guard.OnPowerCut(fuseBoxStand);
        }

        // Driving off. What the police know is read at this moment: on scene (stage 1 or more), and whether an officer
        // sees the player right now.
        public void Leave()
        {
            if (Loot > 0) End(false, $"You got away with {Money(Loot)} of {Money(lootTotal)}.");
            else End(false, "You left empty-handed.");
        }

        // Legacy entry point of M1 to M3 (the guard's catch, the M1 police timer). In M4 the only way a night fails is
        // an arrest, so every failure is one.
        public void Fail(string outcome) => End(true, outcome);

        // The only failure: caught by the guard or an officer.
        public void Arrest(string by) => End(true, $"{by} caught you.");

        public static string Money(int value) => "€" + value.ToString("N0", CultureInfo.InvariantCulture);

        // GDD 13.8, outcome table. Empty is checked before the police rows: driving off with nothing is Empty
        // whatever the police saw; its heat is the row it would have been with a take (EscalationRules.HeatFor).
        public static RunOutcome OutcomeFor(int take, bool alarmed, int policeStage, bool seenByPolice, bool arrested)
        {
            if (arrested) return RunOutcome.Arrested;
            if (take <= 0) return RunOutcome.Empty;
            if (seenByPolice) return RunOutcome.Identified;
            if (policeStage > 0) return RunOutcome.Pursued;
            return alarmed ? RunOutcome.Hot : RunOutcome.Clean;
        }

        void End(bool arrested, string outcome)
        {
            if (Current == Phase.Ended) return;
            if (Admin.On && arrested) return;   // admin mode: the night cannot be lost
            bool alarmed = Current == Phase.Alarm;
            int stage = police != null ? police.Stage : 0;
            bool seen = police != null && police.PlayerSeen;
            _ = Alert;
            Current = Phase.Ended;
            Result = OutcomeFor(Loot, alarmed, stage, seen, arrested);
            Won = Result != RunOutcome.Arrested && Result != RunOutcome.Empty;
            Outcome = outcome;
            if (Session.Phase == LevelPhase.Night)
            {
                int before = Session.Heat;
                Session.AddHeat(EscalationRules.HeatFor(alarmed, stage > 0, seen, arrested));
                HeatGained = Session.Heat - before;
            }

            if (Player != null) Player.Frozen = true;
            RunEnded?.Invoke();
        }

        // GDD 13.9. A key card taken by day is gone from where it lay, the next day visit included; at night it is in
        // the player's pocket from the start, with or without a plan.
        static void ApplyDayCards(FirstPersonController body)
        {
            if (Session.DayCards.Count == 0 || Session.Phase == LevelPhase.Planning) return;
            Inventory inventory = body != null ? Inventory.Of(body) : null;
            foreach (KeyCard card in FindObjectsByType<KeyCard>(FindObjectsInactive.Include))
            {
                if (!Session.DayCards.Contains(card.Id)) continue;
                card.gameObject.SetActive(false);
                if (Session.Phase == LevelPhase.Night && inventory != null) inventory.AddKeyCard(card.level);
            }
        }

        // GDD section 12: a safe code note read by day means the code is known at night.
        static void KnowSafeCodeFromIntel(FirstPersonController body)
        {
            Inventory inventory = Inventory.Of(body);
            if (inventory == null) return;
            foreach (SafeCodeNote note in FindObjectsByType<SafeCodeNote>(FindObjectsInactive.Include))
            {
                var subject = note.GetComponent<IntelSubject>();
                if (subject != null && Session.Intel.Knows(subject.id)) inventory.KnowsSafeCode = true;
            }
        }

        // M3.06. Every id the plan names must exist in the scene. One that does not is a hard error and that part of
        // the night falls back to the level default; it never silently starts somewhere else.
        void ApplyPlan(Plan plan, FirstPersonController body)
        {
            EntryPoint entry = FindBySubject<EntryPoint>(plan.entryId, "entry");
            if (entry != null) body.Teleport(entry.spawn, entry.yaw);

            Inventory inventory = Inventory.Of(body);
            if (inventory != null)
            {
                if (inventory.SetLoadout(plan.loadout)) LoadoutFromPlan = true;
                else Debug.LogError($"[DryRun] The plan's loadout ({string.Join(", ", plan.loadout)}) is over the slot budget; the loadout screen opens instead.");
            }

            GetawaySpot spot = FindBySubject<GetawaySpot>(plan.getawayId, "getaway spot");
            if (spot != null) PlaceVan(spot);
        }

        static T FindBySubject<T>(string id, string what) where T : Component
        {
            if (!string.IsNullOrEmpty(id))
            {
                foreach (T candidate in FindObjectsByType<T>(FindObjectsInactive.Include))
                {
                    var subject = candidate.GetComponent<IntelSubject>();
                    if (subject != null && subject.id == id) return candidate;
                }
            }

            Debug.LogError($"[DryRun] The plan names {what} '{id}', which is not in the scene; using the level default.");
            return null;
        }

        // The van's footprint centre goes to vanPosition (ground level), turned to vanYaw.
        static void PlaceVan(GetawaySpot spot)
        {
            Getaway van = FindAnyObjectByType<Getaway>(FindObjectsInactive.Include);
            if (van == null)
            {
                Debug.LogError("[DryRun] The plan names a getaway spot but the scene has no getaway van.");
                return;
            }

            Transform root = van.transform;
            var body = van.GetComponent<Collider>();
            float lift = body != null ? root.position.y - body.bounds.min.y : 0f;
            root.SetPositionAndRotation(spot.vanPosition + Vector3.up * lift, Quaternion.Euler(0f, spot.vanYaw, 0f));
            Physics.SyncTransforms();

            var renderer = van.GetComponent<Renderer>();
            if (renderer != null && renderer.isPartOfStaticBatch)
                Debug.LogWarning("[DryRun] The getaway van is statically batched: its collider moved to the planned spot but its mesh cannot. Build it non-static.");
        }
    }
}
