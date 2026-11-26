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

        // M4 contract (TDD 8d). The M1 police timer now lives on PoliceResponse; these forward to it.
        public PoliceResponse Police => police;
        public float policeSeconds
        {
            get => police != null ? police.policeSeconds : 45f;
            set { if (police != null) police.policeSeconds = value; }
        }
        public float PoliceTimer => police != null ? police.PoliceTimer : 0f;

        // M4 contract. The first alarm's kind and where it came from (a sensor, the guard); null before any alarm or
        // when the source is unknown. Escalation package: a loud alarm after a silent one raises Kind to Loud.
        public AlarmKind? Kind { get; private set; }
        public Vector3? AlarmSource { get; private set; }

        // M4 contract stub, escalation package: the building's alert ladder (GDD 13.1). Until then it only tells
        // Unaware from Alarm.
        public AlertLevel Alert => Current == Phase.Alarm ? AlertLevel.Alarm : AlertLevel.Unaware;

        // M4 contract. Lockdown commanded by the alarm panel (AlarmPanel calls SetLockdown on a loud alarm with power).
        public bool LockdownEngaged { get; private set; }

        // M4 contract stub, escalation package: how the night ended (GDD 13.8). None until then.
        public RunOutcome Result { get; private set; }

        // M4 contract events. AlarmRaised: every alarm that is accepted (now: the first of the night only).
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

        // M4 contract. Every alarm input calls this: sensors and panic buttons (alarm package), the guard and the
        // camera (guards package). Now it behaves as M1: the first alarm of the night counts, whatever its kind.
        // Escalation package: silent and loud, a loud one after a silent one, and the ladder.
        public void RaiseAlarm(AlarmKind kind, string reason, Vector3? source)
        {
            if (Session.Phase != LevelPhase.Night || Current != Phase.Stealth) return;
            Current = Phase.Alarm;
            AlarmReason = reason;
            Kind = kind;
            AlarmSource = source;
            AlarmRaised?.Invoke(kind, reason);
        }

        // M4 contract. The alarm panel commands lockdown on and off; maglocks and grilles read LockdownEngaged.
        public void SetLockdown(bool on) => LockdownEngaged = on;

        public void AddLoot(int value) => Loot += value;

        public void SetPower(bool on)
        {
            if (PowerOn == on) return;
            PowerOn = on;
            PowerChanged?.Invoke(on);
            if (on) return;
            foreach (Guard guard in Guards) guard.OnPowerCut(fuseBoxStand);
        }

        public void Leave()
        {
            if (Loot > 0) End(true, $"You got away with {Money(Loot)} of {Money(lootTotal)}.");
            else End(false, "You left empty-handed.");
        }

        public void Fail(string outcome) => End(false, outcome);

        // M4 contract. The only failure: caught by the guard or an officer. Escalation package: Result Arrested and heat.
        public void Arrest(string by) => End(false, $"{by} caught you.");

        public static string Money(int value) => "€" + value.ToString("N0", CultureInfo.InvariantCulture);

        void End(bool won, string outcome)
        {
            if (Current == Phase.Ended) return;
            Current = Phase.Ended;
            Won = won;
            Outcome = outcome;
            if (Player != null) Player.Frozen = true;
            RunEnded?.Invoke();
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
