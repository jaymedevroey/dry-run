using System.Collections.Generic;
using System.Runtime.CompilerServices;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using DryRun.UI;
using UnityEngine;

namespace DryRun.Tutorial
{
    // What the tutorial remembers for one run (Session.Begin to the drive-off). Keyed on the Session.Intel instance,
    // like the PlanBoardModel draft: Session.Begin makes a new Intel and so a fresh tutorial. Session.cs is not edited.
    public sealed class RunStore
    {
        static readonly ConditionalWeakTable<Intel, RunStore> stores = new ConditionalWeakTable<Intel, RunStore>();

        public static RunStore For(Intel intel) => stores.GetValue(intel, _ => new RunStore());

        public readonly List<string> Shown = new List<string>();
        public readonly List<string> ShownLog = new List<string>();          // "phase t=... id" for reports
        public readonly HashSet<string> Done = new HashSet<string>();
        public readonly Dictionary<string, int> Fires = new Dictionary<string, int>();
        public readonly Dictionary<string, float> FirstShown = new Dictionary<string, float>();
        public HintRoute Route = HintTable.DefaultRoute;
        public float Clock;                    // run clock: game seconds the director ran, over every phase
        public bool VisitedStaff, VisitedShowroom;
        public float ShowroomSeconds;          // by day, in the showroom
        public float WatchSeconds;             // at night, standing still on the street after the way in is open
        public float LastProgressAt;           // run clock of the last progress (the director's stall clock)
    }

    // A person Oskar sees through the shop window by day (TUTORIAL_L1 2).
    public readonly struct Sighting
    {
        public readonly Civilian.Role Role;
        public readonly Vector3 Position;
        public readonly float Yaw;
        public readonly Vector3 Velocity;

        public Sighting(Civilian.Role role, Vector3 position, float yaw, Vector3 velocity)
        {
            Role = role;
            Position = position;
            Yaw = yaw;
            Velocity = velocity;
        }
    }

    // Scene references and the last tick's positions, held by the director so a capture stays cheap.
    public sealed class WorldMemory
    {
        public FirstPersonController Player;
        public Interactor Interactor;
        public Inventory Inventory;
        public PlanBoard Board;
        public Civilian[] People;
        public readonly Dictionary<Civilian, Vector3> LastPositions = new Dictionary<Civilian, Vector3>();
        public Vector3 LastPlayer;
        public float LastTime = -1f;
        public int IntelChanges;
        public Intel Subscribed;
        readonly Dictionary<string, Door> doors = new Dictionary<string, Door>();
        readonly Dictionary<string, Safe> safes = new Dictionary<string, Safe>();

        public void Bind(FirstPersonController player)
        {
            Player = player;
            Interactor = player != null ? player.GetComponent<Interactor>() : null;
            Inventory = player != null ? player.GetComponent<Inventory>() : null;
            Board = player != null ? player.GetComponent<PlanBoard>() : null;
            People = Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude);
        }

        public void Watch(Intel intel)
        {
            if (ReferenceEquals(intel, Subscribed)) return;
            if (Subscribed != null) Subscribed.Learned -= OnLearned;
            Subscribed = intel;
            if (intel != null) intel.Learned += OnLearned;
        }

        public void Release()
        {
            if (Subscribed != null) Subscribed.Learned -= OnLearned;
            Subscribed = null;
        }

        void OnLearned(IntelRecord record) => IntelChanges++;

        // The door named by a record the player knows (its leaf is what he would try).
        public Door DoorOf(string id)
        {
            if (id == null) return null;
            if (doors.TryGetValue(id, out Door door)) return door;
            GameObject found = GameObject.Find("Level/" + id);
            door = found != null ? found.GetComponent<Door>() : null;
            doors[id] = door;
            return door;
        }

        Safe[] allSafes;
        public Safe[] Safes() => allSafes ??= Object.FindObjectsByType<Safe>(FindObjectsInactive.Exclude);

        public Safe SafeOf(string id)
        {
            if (id == null) return null;
            if (safes.TryGetValue(id, out Safe safe)) return safe;
            GameObject found = GameObject.Find("Level/" + id);
            safe = found != null ? found.GetComponent<Safe>() : null;
            safes[id] = safe;
            return safe;
        }
    }
    // M6.12 (TUTORIAL_L1 3.1, TDD 8e.5): one snapshot of everything a hint rule may read. The knowledge boundary of
    // the tutorial: Capture is the only place that reads the scene, and it reads only
    //   - the run: Session.Phase, Session.Intel, the plan board draft;
    //   - the HUD a player has: Recon state and warning timer, the alarm (loud only), power, the keypad's entry delay,
    //     the police stage, key card level, safe code known, take, whether he is working a lock;
    //   - the player himself (he tells Oskar): position, room and zone, speed, the guard when he has him in a clear
    //     line of sight (no cone: his torch), the lock and open state of doors and the safe he knows of;
    //   - the guard's state only as HeistState.GuardAlert says it (a silent alarm is not in it, GDD 13.2);
    //   - Oskar's view through the shop window by day: staff and the day guard while they stand in the showroom,
    //     and whether the staff door is open.
    public readonly struct WorldView
    {
        public readonly LevelPhase Phase;
        public readonly Intel Intel;
        public readonly RunStore Store;
        public readonly float Clock;
        public readonly bool HasPlayer;
        public readonly Vector3 PlayerPosition;
        public readonly string Room;
        public readonly ZoneAccess Zone;
        public readonly bool Holding;
        public readonly float Speed;
        public readonly Recon.State? ReconState;
        public readonly float WarnTimer;
        public readonly Sighting[] Seen;
        public readonly bool StaffDoorOpen;
        public readonly PlanBoardModel Board;
        public readonly HeistState.Phase? Heist;
        public readonly AlertLevel GuardAlert;
        public readonly bool Loud;
        public readonly bool PowerOn;
        public readonly bool PanelSet;
        public readonly float EntryDelay;
        public readonly int PoliceStage;
        public readonly int KeyLevel;
        public readonly bool KnowsSafeCode;
        public readonly int Take;
        public readonly bool GuardInSight;
        readonly WorldMemory memory;

        public const string StaffDoorId = "Doors/Staff Door";

        WorldView(WorldMemory memory, RunStore store, float clock)
        {
            this.memory = memory;
            Store = store;
            Clock = clock;
            Phase = Session.Phase;
            Intel = Session.Intel;
            FirstPersonController player = memory.Player;
            HasPlayer = player != null;
            PlayerPosition = HasPlayer ? player.transform.position : Vector3.zero;
            RoomVolume room = HasPlayer ? RoomVolume.At(PlayerPosition) : null;
            Room = room != null ? room.roomName : null;
            Zone = room != null ? room.access : ZoneAccess.Public;
            Holding = memory.Interactor != null && memory.Interactor.IsHolding;
            float dt = memory.LastTime >= 0f ? clock - memory.LastTime : 0f;
            Vector3 flat = PlayerPosition - memory.LastPlayer;
            flat.y = 0f;
            Speed = dt > 1e-4f ? flat.magnitude / dt : 0f;

            Recon recon = Recon.Instance;
            ReconState = recon != null ? recon.Current : (Recon.State?)null;
            WarnTimer = recon != null ? recon.WarnTimer : 0f;

            // Oskar's view by day: the showroom through the windows.
            var seen = new List<Sighting>();
            if (Phase == LevelPhase.Day && memory.People != null)
                foreach (Civilian person in memory.People)
                {
                    if (person == null || !person.isActiveAndEnabled || person.role == Civilian.Role.Customer) continue;
                    Vector3 p = person.transform.position;
                    RoomVolume where = RoomVolume.At(p);
                    Vector3 last = memory.LastPositions.TryGetValue(person, out Vector3 l) ? l : p;
                    if (where != null && where.roomName == "Showroom")
                        seen.Add(new Sighting(person.role, p, person.transform.eulerAngles.y, dt > 1e-4f ? (p - last) / dt : Vector3.zero));
                }
            Seen = seen.ToArray();
            Door staffDoor = Phase == LevelPhase.Day ? memory.DoorOf(StaffDoorId) : null;
            StaffDoorOpen = staffDoor != null && staffDoor.IsOpen;

            Board = memory.Board != null && memory.Board.IsOpen ? memory.Board.Model : null;

            HeistState heist = HeistState.Instance;
            Heist = heist != null ? heist.Current : (HeistState.Phase?)null;
            GuardAlert = heist != null ? heist.GuardAlert() : AlertLevel.Unaware;
            Loud = heist != null && heist.Kind == AlarmKind.Loud;
            PowerOn = heist == null || heist.PowerOn;
            Take = heist != null ? heist.Loot : 0;
            AlarmPanel panel = AlarmPanel.Instance;
            PanelSet = panel != null && panel.IsSet;
            EntryDelay = panel != null ? panel.EntryDelayRemaining : -1f;
            PoliceStage = PoliceResponse.Instance != null ? PoliceResponse.Instance.Stage : 0;
            KeyLevel = memory.Inventory != null ? memory.Inventory.KeyLevel : 0;
            KnowsSafeCode = memory.Inventory != null && memory.Inventory.KnowsSafeCode;

            bool inSight = false;
            if (Phase == LevelPhase.Night && heist != null && HasPlayer)
                foreach (Guard guard in heist.Guards)
                {
                    if (guard == null || !guard.isActiveAndEnabled) continue;
                    Vector3 eye = player.EyePosition, chest = guard.transform.position + Vector3.up * 0.95f;
                    if (Vector3.Distance(eye, chest) > 20f) continue;
                    if (!Physics.Linecast(eye, chest, Sight.WatcherMask, QueryTriggerInteraction.Ignore)) inSight = true;
                }
            GuardInSight = inSight;
        }

        public static WorldView Capture(WorldMemory memory, RunStore store, float clock)
        {
            var view = new WorldView(memory, store, clock);
            memory.LastTime = clock;
            memory.LastPlayer = view.PlayerPosition;
            if (memory.People != null)
                foreach (Civilian person in memory.People)
                    if (person != null) memory.LastPositions[person] = person.transform.position;
            return view;
        }
        // ---- Questions a rule asks -------------------------------------------------------------------------------

        public bool Knows(string id) => Intel != null && Intel.Knows(id);
        public IntelRecord Record(string id) => Intel != null ? Intel.Get(id) : null;

        public IEnumerable<IntelRecord> OfKind(IntelKind kind)
        {
            if (Intel == null) yield break;
            foreach (IntelRecord record in Intel.OfKind(kind)) yield return record;
        }

        public int Count(IntelKind kind)
        {
            int n = 0;
            foreach (IntelRecord _ in OfKind(kind)) n++;
            return n;
        }

        public bool InRoom(params string[] names)
        {
            foreach (string name in names)
                if (Room == name) return true;
            return false;
        }

        public bool Outside => HasPlayer && (Room == "Street" || Room == "Side Passage" || Room == "Alley");

        // Seconds since the player last made progress (the stall clock).
        public float SinceProgress => Store != null ? Clock - Store.LastProgressAt : 0f;

        public float FlatDistance(Vector3 point)
        {
            Vector3 a = PlayerPosition, b = point;
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }

        // A door's lock as the player knows it: only for doors in his intel. Null when unknown or without a lock.
        public bool? Locked(string id)
        {
            if (!Knows(id)) return null;
            Door door = memory != null ? memory.DoorOf(id) : null;
            if (door == null || door.Lock == null) return null;
            return door.IsLocked;
        }

        public bool Unlocked(string id) => Locked(id) == false;

        public bool IsOpen(string id)
        {
            if (!Knows(id)) return false;
            Door door = memory != null ? memory.DoorOf(id) : null;
            return door != null && door.IsOpen;
        }

        // Only the player opens a safe: an open one is one he opened, known or not.
        public bool SafeOpen()
        {
            if (memory == null) return false;
            foreach (Safe safe in memory.Safes())
                if (safe != null && safe.IsOpen) return true;
            return false;
        }

        // The progress signature (TUTORIAL_L1 3.2): any change of it resets the stall clock. Progress is what the
        // player achieved: intel learned or changed, a room change, a lock opened, an item taken, a card, the safe
        // code, the panel unset, the power, a plan field, the phase.
        public long Progress()
        {
            unchecked
            {
                long h = 17;
                h = h * 31 + (int)Phase;
                h = h * 31 + (memory != null ? memory.IntelChanges : 0);
                h = h * 31 + (Room != null ? Room.GetHashCode() : 0);
                h = h * 31 + Take;
                h = h * 31 + KeyLevel;
                h = h * 31 + (KnowsSafeCode ? 1 : 0);
                h = h * 31 + (PanelSet ? 1 : 0);
                h = h * 31 + (EntryDelay > 0f ? 1 : 0);
                h = h * 31 + (PowerOn ? 1 : 0);
                if (Intel != null)
                    foreach (IntelRecord record in Intel.Records)
                        if ((record.kind == IntelKind.Door || record.kind == IntelKind.Entry) && Locked(record.id) == false)
                            h = h * 31 + record.id.GetHashCode();
                if (Board != null)
                {
                    Plan draft = Board.Draft;
                    h = h * 31 + (draft.entryId != null ? draft.entryId.GetHashCode() : 0);
                    h = h * 31 + (draft.getawayId != null ? draft.getawayId.GetHashCode() : 0);
                    foreach (ToolId tool in draft.loadout) h = h * 31 + (int)tool + 1;
                }

                return h;
            }
        }
    }
}