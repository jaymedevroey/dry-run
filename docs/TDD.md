# Technical Design Document

## 1. Stack

| | |
| --- | --- |
| Engine | Unity 6000.4.8f1, URP 17.4, Forward+ |
| Language | C# 9, .NET Standard 2.1 |
| Input | Input System 1.19, polled by physical key |
| Navigation | Runtime-built NavMeshData (agent r 0.35, voxel 0.05) |
| Tests | Unity Test Framework 1.6, PlayMode |
| VCS | Git, Git LFS, GitHub |
| Platform | Windows x64, DX11 |

## 2. Assemblies

| Assembly | Path | References |
| --- | --- | --- |
| `DryRun` | `Assets/_Project/Scripts` | Unity.InputSystem |
| `DryRun.Editor` | `Assets/_Project/Editor` | DryRun, URP runtime |
| `DryRun.Tests.PlayMode` | `Assets/_Project/Tests/PlayMode` | DryRun, TestRunner, NUnit |

Namespaces: `DryRun` (core), `.Player`, `.Level`, `.Heist`, `.UI`, `.EditorTools`, `.Tests`.

## 3. Architecture rules

| Rule | Reason |
| --- | --- |
| All player input passes through `IInputSource` / `InputFrame` | Tests drive the real game loop |
| Levels are data in a builder; scenes are build artefacts | Diffable layout, auditable, regenerable |
| One perception function (`Sight`) for every watcher | Consistent, explainable detection |
| Stimuli are events (`Noise.Emit`), not direct calls | Emitters and listeners stay decoupled |
| Mission state is a single state machine (`HeistState`) | One authority for phase and outcome |
| No scripted solutions; only rules | Pillar 1 |

## 4. Level pipeline

`JewellerBuilder` data -> geometry (walls from room edges, corner posts) -> doors, links, volumes -> NavMesh bake (doors excluded) -> audit (`Builds/audit.txt`) -> scene asset -> `LevelSnapshot` (plans, eye-level) -> PlayMode suites.

| Check | Tool | Fails on |
| --- | --- | --- |
| Opening on post or overlap | Builder audit | Any |
| Room or waypoint off mesh | Builder audit | Any |
| Reachability by input | `JewellerTests` | Any room unreachable per entrance |
| Solvability (M2+) | Route solver | Target with < required routes |

## 5. AI

| Topic | Decision |
| --- | --- |
| Model | Hand-written FSM per archetype; revisit behaviour trees at M4 if states exceed 6 |
| Movement | `NavMeshAgent`, no local avoidance, agent enabled after NavMesh load |
| Doors | Raycast on steering direction; open, wait, close |
| Perception | Polled per frame; cone test then linecasts to chest and head |
| Determinism | No randomness until M9 seeds; tests run at `captureFramerate = 50` |

## 6. Test strategy

| Layer | What | Count now |
| --- | --- | ---: |
| Controller | Speed, crouch clearance, look clamp | 4 |
| Level | Reachability per entrance, traversal both ways, stairs, door safety | 8 |
| AI (M1) | Patrol lap, cone detection, occlusion, noise, chase | 7 |
| Heist (M1) | Cameras, state machine, objectives, power grid, run end | 15 |
| Solver (M2) | Route enumeration against lock graph | planned |
| Sim (M5) | Scripted economy progressions | planned |

Every feature ships with a PlayMode test played by `Bot` through `ScriptedInput`. A reachability test also asserts door state, so a pass cannot come from teleporting.

## 7. Budgets (targets from M6)

Measured by the perf package's capture mode and gated by `PerfGate` (8e.8). "On this PC" is the gate the PC can run;
it is evidence for min spec, not proof. The "Measured" column is filled by the perf package (M6.10).

| Budget | Target on min spec | Gate on this PC | Measured |
| --- | --- | --- | --- |
| Frame time | p95 <= 16.6 ms, p99 <= 20 ms at 1080p | GPU frame p95 <= 16.6 ms on the integrated UHD 770 (proxy weaker than min spec); CPU frame p95 <= 9.1 ms on the i7-13700K | |
| Main thread, render thread | p95 <= 8 ms, <= 6 ms | p95 <= 4.4 ms, <= 3.3 ms (x 0.55, 8e.8) | |
| Draw calls, batches, SetPass calls | <= 1500 draw calls (SRP batcher), <= 300 SetPass calls | Same (hardware-independent), max over all stand points | |
| Triangles in view | <= 1.5 M | Same | |
| Shadow-casting lights in view | <= 6 | Same, every stand point | |
| Memory | <= 4 GB total reserved | Same | |
| Level load | <= 10 s from `Session.Load` to the first frame | Same on this PC's SSD; HDD not measured | |
| Builder (editor, with the APV bake) | <= 10 min | Same | |
| Min spec (proposal) | GTX 1060 6 GB, i5-8400, 8 GB RAM | Not available; see 8e.8 "What it does not say" | |

## 8. Branching and release

| | |
| --- | --- |
| Model | Trunk-based; `main` always green |
| Branch | `feature/M1.03-guard-fsm`, one ticket each |
| Merge | Pull request, squash, CI green (GameCI from M2.12; local batch until then) |
| Version | `v0.<milestone>.<patch>`; gate builds tagged and published as GitHub releases |
| Tickets | One issue per feature, GitHub milestone per production milestone, gate issue per milestone |

## 8b. M2 contract

Shared types land on the integration branch before the work packages start.

| Type | File | Contract |
| --- | --- | --- |
| `ToolId`, `ToolDef`, `ToolCatalog` | `Heist/Tools.cs` | Tool data from GDD 8; `SlotBudget` 4 |
| `Lock` | `Heist/Lock.cs` | `tier`, `keyLevel`, `glazing`, `oneSided` + `insidePoint`/`outsidePoint`, `IsLocked`, `WasForced`, `SecondsWith(tool)`, `OpensWithCard`, `OpensFromInside(position)`, `Unlock(forced)` |
| `IHoldInteractable` | `Core/IHoldInteractable.cs` | `CanHold`, `HoldTick(progress)`, `HoldComplete` |
| `Inventory` | `Player/Inventory.cs` | `SetLoadout`, `Equip(slot)`, `Equipped`, `KeyLevel`, `KnowsSafeCode`, `Load`, `SpeedMultiplier`, `StrideNoiseBonus` |
| `InputFrame` | `Player/InputFrame.cs` | `interactHeld`, `equip` (1..4) |

| Package | Tickets | Owns |
| --- | --- | --- |
| locks | M2.02 M2.03 M2.06 M2.07 | `Lock`, `Tools`, `Door`, `TraversalLink`, key card, safe, `LockTests` |
| player | M2.04 M2.05 M2.10 | `Inventory`, `Interactor`, `InputFrame`, `FirstPersonController`, `Loot`, `Hud`, `InventoryTests` |
| awareness | M2.08 | `Guard`, world-state types, `AwarenessTests` |
| level | M2.09 M2.11 | `JewellerBuilder`, `EncounterAudit`, route solver, level docs |

## 8c. M3 contract

| Type | File | Contract |
| --- | --- | --- |
| `Session`, `LevelPhase` | `Core/Session.cs` | Static run state across scene loads: `Phase` (Day, Planning, Night), `Intel`, `Plan` (null: level defaults and loadout screen), `Heat`; `Begin(phase)`; `Load(phase)` reloads the level keeping the rest |
| `PlanBoard` | `UI/PlanBoard.cs` | On the player (`PlayerFactory`); opens in the Planning phase; stores `Session.Plan` and calls `Session.Load` |
| `PhaseLighting` | `Level/PhaseLighting.cs` | Day and night light values on one object; applied by phase at load |
| `Intel`, `IntelRecord`, `IntelKind` | `Heist/Intel.cs` | Store keyed by id; `Learn` (true when new or changed), `Knows`, `Get`, `OfKind`, `Learned` event; `IntelRecord.SameAs` |
| `IntelSubject` | `Heist/IntelSubject.cs` | `id`, `kind`, `label`, `focus`, `range`, `closeOnly`, `reveals`; `Describe()` is the truth in either phase |
| `Observer` | `Player/Observer.cs` | On the player; learns subjects in view for `dwell` seconds into `Session.Intel` |
| `ZoneAccess`, `RoomVolume.access` | `Level/RoomVolume.cs` | Public, Staff, Secure |
| `PhaseGroup` | `Level/PhaseGroup.cs` | Object and children exist in one phase; order -1000 |
| `Recon` | `Heist/Recon.cs` | Day mission state: `ReportSeen(zone, by)`, `Leave()`, `Current`, `WarnTimer`, `Changed`; `ZoneOf(feet)` |
| `Civilian`, `CivilianFactory` | `Heist/Civilian.cs` | `role`, `routine` stops, `fov`, `range`; staff and guards report to `Recon` |
| `Plan`, `PlanRules` | `Heist/Plan.cs` | `entryId`, `getawayId`, `loadout`, `route`; budget and costs |
| `EntryPoint`, `GetawaySpot` | `Level/EntryPoint.cs` | Night spawn per entry; van position and cost per spot |
| `Lock.openByDay` | `Heist/Lock.cs` | Unlocked in the Day phase |
| `IntelPass.Apply` | `Editor/IntelPass.cs` | Builder hook that places `IntelSubject`s on a built level |

| Package | Tickets | Owns |
| --- | --- | --- |
| session | M3.02 M3.06 | `Session`, `PhaseGroup`, phase flow and scene loads, plan to night start, `HeistState`, `SecurityCamera` by day, `InputFrame`, `Hud`, `LoadoutScreen`, `SmokeCapture`, `PlayLauncher`, `PhaseLighting`, `SessionTests` |
| civilians | M3.03 | `Civilian`, `CivilianFactory`, `Guard` (split of the shared walking and door use), `CivilianTests` |
| intel | M3.04 M3.09 | `IntelSubject.Describe`, `Observer`, `IntelPass`, `IntelTests` |
| planboard | M3.05 M3.07 | `Plan`, `PlanRules`, `PlanBoard`, `PlanTests` |
| level | M3.08 | `JewellerBuilder`, `EncounterAudit`, `LevelSnapshot`, zones, day group, entries, getaway spots, rota, level docs, `DayPassTests` |

`Recon`, `Intel` and `Lock.openByDay` are complete in the contract; a package that needs one changed reports it.

## 8d. M4 contract

Design: GDD section 13. Shared types are on the integration branch `feature/M4-escalation` before the packages start.
Stubs compile and do nothing; "complete" pieces work now and are not to be rewritten by a package (report a needed change).

| Type | File | Contract | State |
| --- | --- | --- | --- |
| `AlertLevel`, `AlarmKind`, `RunOutcome`, `ApproachClass`, `EscalationRules` | `Heist/Escalation.cs` | Ladder, alarm kinds, outcomes, approach classes; every M4 number (GDD 13); `StageSeconds(stage, heat)`, `HeatFor(...)` | Complete |
| `HeistState` additions | `Heist/HeistState.cs` | `RaiseAlarm(kind, reason, source)` (old overload = Loud); `Kind`, `AlarmSource`; `AlarmRaised`, `PowerChanged`, `RunEnded` events; `SetLockdown`/`LockdownEngaged`; `Arrest(by)`; `Alert`, `Result`; `Police` (the `policeSeconds`/`PoliceTimer` forwarding was removed by the qa wave) | Complete |
| `PoliceResponse` | `Heist/PoliceResponse.cs` | On the HeistState object at night. Now holds the M1 45 s timer unchanged; becomes the stage clock: `Stage`, `SinceAlarm`, `PlayerSeen`, `PostsFor(stage)` | Legacy timer complete; stages stub |
| `PoliceOfficer` | `Heist/PoliceOfficer.cs` | One officer at a `post`; `SeesPlayer` | Stub |
| `PolicePost` | `Level/PolicePost.cs` | Level data: `stage`, `role` (Perimeter, Entry), `position`, `yaw`, `sweep`, `watches` | Complete |
| `RoomGraph` | `Level/RoomGraph.cs` | `links` (a, b, via) written by the builder from the doorway and link tables; `Neighbours`, `Nearest(from, max)`, `Via` | Complete |
| `AlarmPanel` | `Heist/AlarmPanel.cs` | `IsSet`, `Powered`, `standbyBattery`, `code`, `EntryDelayRemaining`, `Zones`, `Register`, `Report(sensor, reason)`, `Disarm(code)`, `ForceDisarm()` | Stub |
| `Sensor`, `SensorKind` | `Heist/Sensor.cs` | Zone: `kind` (Contact, GlassBreak, ForcedDoor, Seismic), `alarm`, `entryRoute`, `door`/`pane`/`safe`, `Omitted`, `IsOpen` | Stub |
| `Keypad`, `AlarmCodeNote`, `PanicButton` | `Heist/*.cs` | Disarm with the code; checklist note read at night; silent `Press(reason)` | Stub |
| `Maglock`, `Shutter`, `BreakGlass` | `Heist/*.cs` | `IDoorRestraint.Holding`, `Release()`; grille `IsDown`, `Progress`; egress release | Stub |
| `GlassPane` | `Heist/GlassPane.cs` | Smashable pane, `IHoldInteractable`, `Broken`, `Smashed` event | Stub |
| `HidingSpot` | `Heist/HidingSpot.cs` | `stance`, `volume`, `opening`, `room`, `All`, `Conceals(player)`, `Hiding(player)`, `Check(searcher, player)` | Stub |
| `IDoorRestraint`, `Door.Changed`, `Door.HeldShut` | `Level/Door.cs` | Held shut: no hand, card, tool or NPC opens it (Interact, CanHold, Open, prompt); `AddRestraint`; `Changed(door, opened)` | Complete |
| `LockOpener`, `Lock.UnlockedBy` | `Heist/Lock.cs` | None, Hand, Card, Tool, Code; set by every unlock path (door, link, tool hold, safe) | Complete |
| `Safe.Worked` | `Heist/Safe.cs` | Per frame of drilling, with seconds | Complete |
| `AgentWalker` | `Heist/AgentWalker.cs` | A held door blocks like a door the walker may not open | Complete |
| `Inventory.KnowsAlarmCode` | `Player/Inventory.cs` | Keypad reads it | Complete |
| `IntelKind` additions | `Heist/Intel.cs` | Sensor, Panel, Maglock, HidingSpot | Complete |
| `Guard.State` additions | `Heist/Guard.cs` | Search, Respond, Post | Enum only |
| `Session.DayCards`, `KeyCard.Id`, `KeyCard.noticedAtClosing` | `Core/Session.cs`, `Heist/KeyCard.cs` | Cards taken by day; cleared by `Begin` | Fields complete |
| `SecurityPass.Apply`, `EscapePass.Apply` | `Editor/*.cs` | Builder hooks, called after the day pass and before `IntelPass` | Empty |
| `TestWorld.DisarmAlarm()` | `Tests/PlayMode/TestWorld.cs` | Unsets every panel, for suites that test something else | Complete |

Placement rule: every alarm object sits under `Level/Security/Alarm` except a `Maglock`, which sits on its door. Suites
that switch `Level/Security` off then have no alarm, as before; a `Maglock` holds only on the panel's command.

| Package | Branch | Tickets | Owns |
| --- | --- | --- | --- |
| alarm | `feature/M4-alarm` | M4.03 M4.04 M4.10 | `AlarmPanel`, `Sensor`, `Keypad`, `AlarmCodeNote`, `PanicButton`, `Maglock`, `Shutter`, `BreakGlass`, `GlassPane`, `FuseBox`; `AlarmTests`, `LockdownTests` |
| guards | `feature/M4-guards` | M4.02 M4.06 M4.15 | `Guard`, `Sight`, `WorldState`, `SecurityCamera`, `HidingSpot`, `Noise`; `GuardTests`, `AwarenessTests`, the `Camera_*` methods of `HeistTests`; `SearchTests`, `HidingTests`, `GlassSightTests` |
| ladder | `feature/M4-ladder` | M4.01 M4.07 M4.14 | `HeistState`, `Session`, `Hud`, `Getaway`, `KeyCard`, `Recon`; the run-end methods of `HeistTests` (`Extraction_*`, `Van_*`, `Player_Is_Frozen_*`, `Restart_*`); `LadderTests`, `OutcomeTests`, `DayTheftTests` |
| police | `feature/M4-police` | M4.05 | `PoliceResponse`, `PoliceOfficer`; `HeistTests.Alarm_Starts_*`, the `PoliceTimer` lines of `SessionTests`; `PoliceTests` |
| level | `feature/M4-level` | M4.08 M4.11 | `JewellerBuilder`, `SecurityPass`, `EscapePass`, `EncounterAudit`, `IntelPlacement`, `IntelSubject`, `PlanBoard` (markers for the new kinds), `LevelSnapshot`, `docs/LEVEL_JEWELLER.md`; `HeistTests.Scene_Is_Wired_*`, `HeistTests.Taking_Every_Item_*`, `RouteTests`, `LockPassTests`, `DayPassTests`, `IntelTests`, `IntelConsistencyTests`, `JewellerTests`; `SecurityPassTests`, `EscapePassTests` |
| qa | `feature/M4-qa`, after the five merge | M4.09 M4.12 M4.13 | `RouteSolver` (classes, alarm model, blind mode), `RecoveryTests`, `BlindRunTests`; integration fixes in any file, each reported; removes `policeSeconds`/`PoliceTimer` forwarding once unused |

Shared test files are owned by method: edit only your methods. A test that another package's change breaks on the
integration branch is fixed by the package that caused it, with the smallest edit, reported.

| Existing test | Rule it encodes that M4 replaces | Rewritten by | To |
| --- | --- | --- | --- |
| `HeistTests.Scene_Is_Wired_For_The_Heist` | 45 s timer; 53,500 in 7 items | level | `PoliceResponse` on the HeistState object; 55,000 in 8 items |
| `HeistTests.Taking_Every_Item_Sums_To_The_Loot_Total` | 7 items | level | 8 items, the window piece through its showcase |
| `HeistTests.Alarm_Starts_The_Police_Timer_And_Expiry_Fails_The_Run` | Timer expiry fails the run | police | The alarm starts the stages; no end at 45 s; stage 1 at 60 s; an officer's arrest ends it |
| `HeistTests.Camera_Detects_Player_In_Its_Sweep_And_Raises_The_Alarm` | Camera alarm is the one alarm | guards | Same, plus `Kind == Silent`, no lockdown |
| `HeistTests.Extraction_During_The_Alarm_Still_Wins` | Win is binary | ladder | `Result == Hot`, heat +1 |
| `HeistTests.Van_Without_Loot_Fails` | Leaving empty is a failure | ladder | `Result == Empty`, not a win and not a failure |
| `GuardTests.Guard_Chases_And_Catches_A_Standing_Player_After_The_Alarm` | On alarm the guard knows where the player is | guards | Alarm with a source near the player: Respond, sight, Chase, `Result == Arrested` |
| `GuardTests.Player_In_The_Cone_Raises_The_Alarm` | Any alarm | guards | `Kind == Loud` |
| `AwarenessTests.Three_Distinct_Anomalies_Raise_The_Alarm` | Three anomalies, loud | guards | Three open doors: silent report; one forced lock: silent report and Search |
| `AwarenessTests.Missing_Loot_In_View_Is_Noticed_And_Investigated`, `Forced_Lock_Is_Noticed_But_An_Intact_One_Is_Not` | Evidence means Investigate | guards | Evidence means Search and a silent alarm |
| `SessionTests.Day_Has_No_Alarm_And_No_Loadout_Screen`, `Planning_Runs_Nothing_Of_The_Mission` | `PoliceTimer` is the police | police | No `PoliceResponse` by day or planning; `Alert == Unaware` |
| `RouteTests` (all three) | A blind crowbar or pick route takes everything | level | Prepared routes A, B, C of GDD 13.12, each quiet; the crowbar window route raises the alarm at the pane and the strong room is held |
| `HeistTests.Restart_Reloads_The_Level_Into_Stealth_With_The_Loot_Back` | Retry is a clean slate | ladder | Same, and heat carries over |

## 8e. M6 contract

Design: GDD 14, `docs/ART_BIBLE.md`, `docs/UI_STYLE_GUIDE.md`, `docs/TUTORIAL_L1.md`. Integration branch
`feature/M6-slice`. Step 0 lands the shared hooks (8e.2) on the integration branch before any other package starts;
"complete" pieces are not rewritten by a package (report a needed change, like 8d).

### 8e.1 Packages and waves

| Wave | Package | Brief | Worktree | Branch (from `feature/M6-slice`) | Tickets | Depends on |
| ---: | --- | --- | --- | --- | --- | --- |
| 0 | stubs | `M6-stubs.md` | `m6-stubs` | `feature/M6-stubs` | contract step (refs #69) | nothing |
| 1 | ui | `M6-ui.md` | `m6-ui` | `feature/M6-ui` | M6.08 (#76) | stubs |
| 1 | lighting | `M6-lighting.md` | `m6-lighting` | `feature/M6-lighting` | M6.04 (#72) | stubs |
| 1 | feedback | `M6-feedback.md` | `m6-feedback` | `feature/M6-feedback` | M6.09 (#77) | stubs |
| 1 | audio | `M6-audio.md` | `m6-audio` | `feature/M6-audio` | M6.07 in-repo part (#75) | stubs |
| 1 | materials | `M6-materials.md` | `m6-materials` | `feature/M6-materials` | M6.03 and M6.02 in-repo parts (#71, #70) | stubs |
| 1 | tutorial | `M6-tutorial.md` | `m6-tutorial` | `feature/M6-tutorial` | M6.12 (#146) | stubs; #148 for the default route (switchable constant) |
| 2 | perf | `M6-perf.md` | `m6-perf` | `feature/M6-perf` | M6.10 (#78) | the six of wave 1 merged |
| 3 | qa | `M6-qa.md` | `m6-qa` | `feature/M6-qa` | M6.11 (#79) | perf merged |
| parked | art | `M6-art-parked.md` | none | none | M6.02, M6.03, M6.05, M6.06, M6.07 remainders | the owner's yes on outside files |

Wave 1 packages run in parallel; each is sized for one agent session.

### 8e.2 Step 0: the shared hooks (stubs package)

Exact public surface. Bodies are small and complete (not stubs that do nothing), so wave 1 can build on them.

```csharp
// Scripts/Player/PlayerPart.cs  (namespace DryRun.Player)
[AttributeUsage(AttributeTargets.Class, Inherited = false)]
public sealed class PlayerPartAttribute : Attribute
{
    public PlayerPartAttribute(int order) { Order = order; }
    public int Order { get; }
}

public static class PlayerParts
{
    // Every MonoBehaviour type in the DryRun runtime assembly marked [PlayerPart], sorted by Order, then FullName.
    public static IReadOnlyList<Type> Types { get; }
    // Adds each type not already on root. PlayerFactory.Create calls it while root is still inactive, after the
    // existing components and before root.SetActive(true).
    public static void AddTo(GameObject root);
}
```

| Order band | Package |
| --- | --- |
| 100-199 | ui |
| 200-299 | feedback |
| 300-399 | audio |
| 400-499 | tutorial |
| 500-599 | lighting |
| 600-699 | perf |
| 900-999 | qa |

Rules for a part: it disables itself in `Awake` or `Start` when what it needs is missing (no `HeistState`, a test world,
the wrong phase); it never sets `FirstPersonController.Frozen`, except the UI screens that already do (loadout, plan
board, pause); it tolerates `PlayerFactory.Create` in an empty test world.

```csharp
// Scripts/UI/UiPanels.cs  (namespace DryRun.UI)
public static class UiLayer
{
    public const int Hud = 0, Feedback = 10, Guidance = 20, Screen = 100, Pause = 200;
}

public static class UiPanels
{
    public const string ThemeResource = "UI/DryRunTheme";          // Resources path; may be absent until ui merges
    public static readonly Vector2Int ReferenceResolution = new Vector2Int(1920, 1080);
    // One PanelSettings per sorting order, created once per domain: ScaleWithScreenSize, reference 1920 x 1080,
    // MatchWidthOrHeight with match 1, sortingOrder = the argument, theme from Resources.Load<ThemeStyleSheet>(ThemeResource)
    // when present.
    public static PanelSettings Get(int sortingOrder);
    // A UIDocument on a new child of parent, on Get(sortingOrder), with tree (null: the caller builds in code).
    public static UIDocument Create(string name, Transform parent, int sortingOrder, VisualTreeAsset tree = null);
}
```

```csharp
// Scripts/Core/GameOptions.cs  (namespace DryRun)
public static class GameOptions
{
    public static bool Guidance { get; set; }          // default true
    public static float MasterVolume { get; set; }     // 0..1, default 0.8
    public static float MouseSensitivity { get; set; } // default 0.12 (FirstPersonController.lookSensitivity)
    public static event Action Changed;               // after any setter changed a value
    public static void ResetToDefaults();
    public static void Load();                         // PlayerPrefs; called once at boot, never when Application.isBatchMode
    public static void Save();
}

// Scripts/Core/GuidanceFocus.cs  (namespace DryRun)
public static class GuidanceFocus
{
    public static string BoardIntelId;   // the plan board rings this record (brass halo, 1 Hz); null: none
    public static string ScreenElement;  // a named element the open screen pulses; null: none
    public static void Clear();
}
```

```csharp
// Scripts/Heist/Noise.cs  (namespace DryRun.Heist), replacing the file
public enum NoiseSource { Unknown, Footstep, Door, Tool, Glass, Voice, Alarm }

public readonly struct NoiseEvent
{
    public readonly Vector3 Position;
    public readonly float Radius;
    public readonly NoiseSource Source;
    public readonly UnityEngine.Object Emitter;   // the component that made it, or null
    public readonly bool ByPlayer;                // every M4 emitter is the player's act
    public NoiseEvent(Vector3 position, float radius, NoiseSource source, UnityEngine.Object emitter, bool byPlayer);
}

public static class Noise
{
    public static event Action<Vector3, float> Emitted;   // unchanged: guards listen
    public static event Action<NoiseEvent> Heard;          // audio and feedback listen
    public static void Emit(Vector3 position, float radius);   // = Emit(new NoiseEvent(p, r, Unknown, null, true))
    public static void Emit(in NoiseEvent e);                  // raises Emitted, then Heard
}
```

```csharp
// Editor/ArtPass.cs and Editor/LightingPass.cs  (namespace DryRun.EditorTools)
public static class ArtPass { public static void Apply(Transform level, List<string> problems) { } }
public static class LightingPass
{
    public static void Apply(Transform level, List<string> problems) { }
    public static void AfterSave(UnityEngine.SceneManagement.Scene scene, List<string> problems) { }
}
```

`JewellerBuilder.Build` gains three lines and nothing else: `ArtPass.Apply(level, problems);` and
`LightingPass.Apply(level, problems);` right after `WireRota(rota, security);` (in that order: lights are placed on
the final geometry), and `LightingPass.AfterSave(scene, problems);` right after `EditorSceneManager.SaveScene` (APV and
reflection bakes need the saved scene; problems found there are logged and throw like the audit).

Step 0 test: `ContractTests` (new): a `[PlayerPart]` type in the test assembly is not added (runtime assembly only);
`PlayerParts.Types` is sorted by order; `UiPanels.Get` returns one instance per order with the reference resolution
and match 1; `Noise.Emit(p, r)` raises `Emitted` and `Heard` once each with `Source == Unknown`; `GameOptions`
defaults and `Changed`; the source of `Editor/JewellerBuilder.cs` contains the three hook calls in the stated places
(a source check, so removing a hook fails it). Level rebuilt, full suite green.

### 8e.3 File ownership

One owner per file per wave. A wave 1 package edits only its rows; a file not listed is not edited in M6 except by
perf and qa in their waves (each edit reported with file and reason). Generated assets are never committed (playbook).

| Package | Owns (paths under `Assets/_Project/` unless they start at the repository root) |
| --- | --- |
| stubs (wave 0) | `Scripts/Player/PlayerPart.cs` (new), `Scripts/UI/UiPanels.cs` (new), `Scripts/Core/GameOptions.cs` (new), `Scripts/Core/GuidanceFocus.cs` (new), `Scripts/Heist/Noise.cs`, `Scripts/Player/PlayerFactory.cs` (one call line), `Editor/ArtPass.cs` (new), `Editor/LightingPass.cs` (new), `Editor/JewellerBuilder.cs` (three hook lines), `Tests/PlayMode/ContractTests.cs` (new) |
| ui | `Scripts/UI/**` (`Hud.cs`, `LoadoutScreen.cs`, `PlanBoard.cs`, `PlanBoardModel.cs`, `PlanBoardCapture.cs`, `SmokeCapture.cs`, `BoardDraw.cs` (deleted), `UiPanels.cs`, new `UiInput.cs`, `PauseScreen.cs`, `EndScreen.cs`, `Screens/*.cs`, `Elements/*.cs`); `Scripts/Core/GameOptions.cs`; `Scripts/Player/InputFrame.cs`; `Scripts/Player/PlayerFactory.cs`; `UI/**`; `Resources/UI/**`; `Tests/PlayMode/Bot.cs`; new `UiTests.cs`, `NoImguiTests.cs`, `HudTests.cs`, `PlanBoardUiTests.cs`, `PauseTests.cs`; in existing suites, the methods that reference `Hud`, `LoadoutScreen`, `PlanBoard` or `PlanBoardCapture`, smallest edit, each reported |
| lighting | `Scripts/Level/PhaseLighting.cs`; new `Scripts/Level/BeamCone.cs`, `Scripts/Level/Practical.cs` (LED blink, strobes, police bar), `Scripts/Level/CameraRig.cs` (`[PlayerPart(500)]`: URP camera data, SMAA, post on, world camera off in Planning), `Scripts/Level/StandPoints.cs` (the reference views, also read by perf); `Scripts/DryRun.asmdef` (URP runtime references); `Editor/LightingPass.cs`; `Editor/JewellerBuilder.cs` (`BuildLighting`, the four colour constants, `DayLights`; no other region); `Editor/LevelSnapshot.cs`; `Assets/Settings/**`; `ProjectSettings/GraphicsSettings.asset`, `ProjectSettings/QualitySettings.asset`; `Lighting/**`; new `Tests/PlayMode/LightingTests.cs`; the `PhaseLighting` methods of `SessionTests`; the final values in `docs/ART_BIBLE.md` 6 |
| feedback | new `Scripts/Feedback/**` (`DetectionFeedback`, `NoiseRing`, `InteractBrackets`, `AlarmEdge`, `FeedbackLayer`); `Feedback/**`; new `Tests/PlayMode/FeedbackTests.cs` |
| audio | new `Scripts/Audio/**` (`AudioBus`, `SynthBank` (runtime, deterministic `AudioClip.Create`), `NoiseAudio`, `SurfaceMap`, `NpcFootsteps`, `AlarmAudio`, `Ambience`); `Scripts/Heist/Noise.cs`; the `Noise.Emit` call lines only in `Scripts/Player/FirstPersonController.cs`, `Scripts/Level/Door.cs`, `Scripts/Heist/Lock.cs`, `Scripts/Heist/GlassPane.cs`; new `Tests/PlayMode/AudioTests.cs` |
| materials | `Editor/LevelKit.cs`; `Editor/ArtPass.cs`; new `Editor/MaterialLibrary.cs`, `Editor/TextureBake.cs`; new `Scripts/Art/DamageMarks.cs`; `Materials/Art/**` and `Generated/**` (not committed); `.gitignore` (adds `Assets/_Project/Generated/`); new `Tests/PlayMode/MaterialTests.cs` |
| tutorial | new `Scripts/Tutorial/**` (`Guidance`, `GuidanceLine`, `HintRule`, `HintTable`, `WorldView`, `GuidanceLayer`); `Scripts/Core/GuidanceFocus.cs`; `Tutorial/**`; new `Tests/PlayMode/TutorialTests.cs`, `Tests/PlayMode/GuidedBot.cs` |
| perf | new `Scripts/Perf/**` (`PerfCapture` for `-perf`, `ReplayInput`, `InputRecording`); `Editor/BuildScript.cs`; new `Editor/PerfGate.cs`; `ProjectSettings/ProjectSettings.asset`; new `Tools/ci/perf.ps1`; TDD 7 "Measured" column; new `Tests/PlayMode/PerfTests.cs`; optimisation edits anywhere, each reported |
| qa | new `Tests/PlayMode/SliceTests.cs`; `GuidedBot.cs` (switch to `Bot.Click`); `-footage` capture through `ReplayInput`; integration fixes anywhere, each reported with file and owner |

Not edited by any wave 1 package: `Scripts/Core/Session.cs`, `Scripts/Heist/HeistState.cs`, every M4 security type,
`Editor/EncounterAudit.cs`, `Editor/RouteSolver.cs`, `Editor/SecurityPass.cs`, `Editor/EscapePass.cs`,
`Packages/manifest.json`, `Tools/roadmap/plan.py`, `README.md`.

### 8e.4 Hot files

| File | Who edits it in M6 | How the others hook in |
| --- | --- | --- |
| `Editor/JewellerBuilder.cs` | stubs (three hook lines), then lighting (its lighting region only) | materials through `ArtPass.Apply` and the material keys of `LevelKit.Mat`; lighting through `LightingPass`; nobody else |
| `Scripts/Core/Session.cs` | nobody (qa for an integration fix only) | Run-scoped state keys on the `Session.Intel` instance, as `PlanBoardModel` keeps its draft; options live in `GameOptions` |
| `Scripts/UI/Hud.cs` | ui | Nobody reads or writes `Hud` from another package; they read the same sources (`HeistState`, `Recon`, `Interactor`) and draw on their own layer (`UiPanels.Create`) |
| `Scripts/Player/PlayerFactory.cs` | stubs, then ui | `[PlayerPart(order)]` on the component |
| `Tests/PlayMode/Bot.cs` | ui | Other packages wrap `Bot` in their own helper (`GuidedBot`) and never edit it |
| `Scripts/Player/InputFrame.cs` | ui | Nobody else needs new input |
| `Scripts/Heist/Noise.cs` | stubs, then audio | `Noise.Heard` |
| `Editor/LevelKit.cs` | materials | Lighting and others call its public helpers unchanged |
| `Assets/Settings/**`, graphics and quality settings | lighting (wave 1), perf (wave 2) | |

A package that finds it needs a hot file it does not own stops and reports; the integrator decides (lesson 13).

### 8e.5 Shared interfaces

| Need | Interface | Signature or source |
| --- | --- | --- |
| UI screens get their data | A presenter per screen builds a plain view struct each frame from existing APIs; the UXML binds to it. No other package calls a presenter | HUD: `HeistState.Instance` (`Loot`, `lootTotal`, `PowerOn`, `Current`, `Kind`, `AlarmReason`, `Result`, `HeatGained`, `ReconOutcomeTimer`), `Recon.Instance` (`Current`, `WarnTimer`, `LastWitness`, `EjectReason`), `Interactor` (`Prompt`, `HoldPrompt`, `HoldProgress`, `IsHolding`), `Inventory` (`Loadout`, `Equipped`, `KeyLevel`, `Load`, `SpeedMultiplier`), `AlarmPanel.Instance.EntryDelayRemaining`, `Session.Intel.Learned`, `RoomVolume.At`. Plan board: `PlanBoardModel` unchanged |
| The testable HUD text stays | `Hud` keeps `ZoneLabel`, `WarningLine`, `LearnedLine`, `AlarmLine`, `KeypadLine`, `EndTitle`, `EndText`, `ShowsGameplay`, `ListeningTo` and the static `ZoneName`, `AlarmText`, `KeypadText`, `EndTitleFor`, `OutcomeLine`, `EndTextFor` with today's values | existing tests read them |
| Screens keep their API | `LoadoutScreen.IsOpen`, `Confirm()`; `PlanBoard.IsOpen`, `Model`, `Drawing`, `HoverLocked`, `Open()` | existing tests |
| Another layer knows a modal screen is up | Hide while `Session.Phase == Planning`, `HeistState.Instance.Current == Ended`, `Recon.Instance.Over`, `Time.timeScale == 0`, or `LoadoutScreen.IsOpen` | existing APIs only (the guidance layer stays visible over the plan board) |
| Feedback reads detection | Poll per frame: `HeistState.Instance.Watchers` (`IWatcher.Meter`; cast to `Component` for the transform; `Guard.Current`, `Guard.eye`, `SecurityCamera.head`, `Civilian.eye`, `Civilian.InView`) | existing |
| Feedback and audio read noise | `Noise.Heard` (8e.2) | stubs |
| Feedback reads interaction | `Interactor.Current` (cast to `Component`; bounds from its colliders), `Interactor.IsHolding` | existing |
| Alarm events | `HeistState.AlarmRaised(AlarmKind, string)`, `PowerChanged(bool)`, `RunEnded`; `AlarmPanel.Instance.Sounding`, `EntryDelayRemaining` | existing |
| Feedback exposes for tests | `DetectionFeedback.Indicators : IReadOnlyList<Indicator>`; `struct Indicator { UnityEngine.Object watcher; float bearing; float fill; IndicatorShape shape; }`; `enum IndicatorShape { Outline, Suspicious, Search, Alert }`; `NoiseRing.Last : NoiseEvent?`; `InteractBrackets.Target : Component`; `AlarmEdge.Pulsing : bool` | feedback |
| Audio exposes for tests | `NoiseAudio.Played : event Action<NoiseEvent, AudioSource>`; `AudioBus.Volume(Bus) : float`, `enum Bus { Master, Sfx, Ambience, Ui }`; `SurfaceMap.SurfaceAt(Vector3 feet) : Surface`; `SynthBank.Clip(string key) : AudioClip`; `SynthBank.Hash(string key) : uint` | audio |
| Lighting follows the phase | Every phase is a scene load (`Session.Load`), so lighting applies once at load: `PhaseLighting` (order -900) in `Awake` sets lights and ambient and selects the volume profile (`dayProfile`, `nightProfile` on one global `Volume`) and the APV scenario (`Scenario => IsDay ? "Day" : "Night"`); Planning uses the night set and `CameraRig` turns the world camera off. No runtime phase switch exists or is added | lighting |
| Lighting exposes for tests | `PhaseLighting.ActiveProfile : VolumeProfile`, `PhaseLighting.Scenario : string`, `PhaseLighting.ApplyLights()`, `ApplySky()` (kept), `LightingPass.LeakAudit(Transform level) : List<string>` | lighting |
| Tutorial reads world state | `WorldView.Capture()` builds a readonly snapshot from: `Session.Phase`, `Session.Intel`, `Session.Plan`, the plan board draft (`PlanBoard.Model` while open), `Recon.Instance`, `HeistState.Instance` (`Alert`, `Kind` when loud, `PowerOn`, `Loot`, `Current`), `AlarmPanel.Instance` (`IsSet`, `EntryDelayRemaining`), `PoliceResponse.Instance.Stage`, the player's room and zone (`RoomVolume.At`), `Inventory`, the guard's state only as `HeistState.Alert` shows it, and Oskar's view (staff and day-guard positions and facing while they stand in the showroom by day) | tutorial |
| Tutorial publishes | `GuidanceLine` (class: `RuleId`, `Speaker`, `Text`, `Requires : string[]`, `Action : GuidanceAction`, `ShownAt : float`); `readonly struct GuidanceAction { GuidanceVerb Verb; string IntelId; Vector3? Point; ToolId? Tool; }`; `enum GuidanceVerb { None, LookAround, Go, Study, Tailgate, Leave, Choose, Toggle, Start, Hold, Use, WaitClear, Hide, Run }`; `Guidance` (`[PlayerPart(400)]`): `static Guidance Instance`, `GuidanceLine Current`, `IReadOnlyList<string> Shown` (rule ids in order this run), `event Action<GuidanceLine> LineShown`; writes `GuidanceFocus` | tutorial |
| Options | `GameOptions` (8e.2): ui binds the pause menu and applies `MouseSensitivity` to `FirstPersonController.lookSensitivity` from its own part; audio applies `MasterVolume` to `AudioListener.volume`; tutorial reads `Guidance` | stubs |

### 8e.6 Driving UI Toolkit screens in tests (rule 3)

Everything a player does on a screen is reachable through an `InputFrame`. The ui package adds to `InputFrame`:

```csharp
public bool pause;        // Esc this frame (keyboard and scripted)
public string ui;         // scripted: activate the named element this frame (a left click at its centre)
public Vector2 uiPoint;   // scripted: pointer in reference pixels (1920 x 1080, origin top-left)
public int uiButton;      // scripted: 0 none, 1 left, 2 right, 3 middle click at uiPoint
public Vector2 uiDrag;    // scripted: drag by this delta from uiPoint with uiButton held
public float uiScroll;    // scripted: wheel at uiPoint, positive zooms in

public interface IUiInputSource : IInputSource { bool DrivesUi { get; } }
```

| Part | Rule |
| --- | --- |
| `ScriptedInput` (in `Bot.cs`) | Implements `IUiInputSource` with `public bool drivesUi`; clears `pause`, `ui`, `uiButton`, `uiDrag`, `uiScroll` after each `Read`, like `interact` today |
| Lesson 15 | A screen that freezes the player still yields to a scripted source at any time, unless that source is an `IUiInputSource` with `DrivesUi` true. Every existing test keeps a scripted source without `DrivesUi`, so no start state changes |
| `UiInput` (`[PlayerPart(100)]`, runs after `FirstPersonController`) | Reads `controller.LastInput`. For `ui`: finds the element by name in the open documents from the highest sorting order down; refuses unless it is displayed, visible, `enabledInHierarchy`, inside the panel, and `panel.Pick(worldBound.center)` returns it or a descendant; then sends a pointer down and up at that centre so the element's own handler runs. A refusal sets `UiInput.LastRefusal` (string) and logs `[DryRun] UI refused <name>: <reason>`. For `uiPoint` and `uiButton`: converts reference pixels to panel space and sends the pointer events to `panel.Pick` at that point (the plan map handles select, route points, pan); `uiScroll` sends a wheel event |
| Fallback | If synthesised pointer events do not reach a `Button`'s clickable in a batch-mode player (to verify in the ui package's first hour), `UiInput` invokes the element's registered action through the screen's action table after the same visibility and pick checks, and the ui report says so |
| `Bot` additions (ui) | `IEnumerator Click(string name)` (sets `ui`, waits two frames, asserts `UiInput.LastRefusal == null`), `ClickAt(Vector2 point, int button = 1)`, `Drag(Vector2 from, Vector2 delta, int button)`, `Scroll(Vector2 point, float amount)`, `Pause()`; a `Bot` built with `drivesUi: true` |
| Names | The element names of UI_STYLE_GUIDE 6 are the contract (`loadout-start`, `plan-start`, `plan-entry:<intel id>`, `end-retry`, `pause-resume`, ...) |

### 8e.7 "No IMGUI left" (M6.08 acceptance)

`NoImguiTests` (ui), all three fail on the code as it is today:

| Test | Check |
| --- | --- |
| `Runtime_Assembly_Declares_No_OnGUI` | Reflection over `typeof(Session).Assembly.GetTypes()`: no type declares a method named `OnGUI` (instance, public or not, declared only) |
| `Runtime_Sources_Use_No_GUI_Api` | Every `.cs` under `Assets/_Project/Scripts/`: no match for `\bOnGUI\b`, `\bGUI(Layout|Utility|Style|Skin|Content)?\.`, `\bGUIStyle\b`, `\bGUISkin\b` |
| `No_Live_Behaviour_Has_OnGUI_In_Any_Phase` | Load the level in Day, Planning and Night (`Session.Begin` before each); after 10 frames no active `MonoBehaviour` in any loaded scene has an `OnGUI` method |

### 8e.8 Performance method (M6.10)

| Step | Method |
| --- | --- |
| Capture mode | `DryRun.exe -perf <folder> [-perf-phase day|night|both] [-perf-replay <file>]` in the built player (`PerfCapture`, like `-smoke`). For each phase: load, 300 frames warm-up, then at each stand point (one per room plus street, side passage, alley, roof: 16 per phase) teleport, hold 60 frames still, then a 360 deg yaw sweep over 240 frames. With `-perf-replay`, it plays a recorded `InputFrame` track (`ReplayInput`) of the guided route instead |
| Window | `-screen-width 1920 -screen-height 1080 -screen-fullscreen 0`, vsync off, `Application.targetFrameRate = -1`, run through `Tools/ci/unity.ps1`'s hidden desktop |
| Per frame | `FrameTimingManager` (`PlayerSettings.enableFrameTimingStats = true`): CPU frame, CPU main thread, CPU render thread, GPU frame; `ProfilerRecorder`: `Draw Calls Count`, `Batches Count`, `SetPass Calls Count`, `Triangles Count`, `Shadow Casters Count`; shadow-casting lights whose range intersects the camera frustum (`GeometryUtility.TestPlanesAABB`); `Profiler.GetTotalAllocatedMemoryLong`, `GetTotalReservedMemoryLong` |
| Output | `<folder>/frames-<phase>.csv` (one row per frame), `<folder>/summary.json` (per phase and per stand point: p50, p95, p99, max for each timing; max of each count; memory peak; level load seconds from `Session.Load` to the first rendered frame) |
| Gate | `PerfGate.Check` (editor, batch): reads `summary.json`, compares with TDD 7 and the proxy scaling below, writes `Builds/perf.txt`, exits non-zero on any miss. It fails on a summary from today's build if any budget is missed; a test (`PerfTests`) feeds it a synthetic summary over budget and asserts the failure |
| This PC | RTX 4090, i7-13700K (16 cores, 24 threads), 64 GB, two 1920 x 1080 monitors, plus an Intel UHD Graphics 770 integrated GPU |
| GPU proxy | Run the GPU capture on the UHD 770 (per-app Windows graphics preference "power saving" for `DryRun.exe`, or Unity's `-force-device-index` if the player honours it; to verify; restore the preference after). The UHD 770 is well below a GTX 1060 6 GB, so a GPU frame <= 16.6 ms there is evidence for min spec; a miss there is not proof of a min-spec miss |
| CPU proxy | Main-thread budget on this PC = TDD 7 budget x 0.55 (the i5-8400's single-thread speed relative to the i7-13700K, an estimate from memory of public benchmarks, to be replaced by a measurement on real min-spec hardware) |
| Hardware-independent | Draw calls, batches, SetPass calls, triangles, shadow-casting lights in view, memory: gated directly |
| What it does not say | Real min-spec GPU and CPU behaviour (driver, memory bandwidth, thermal), DX11 on Pascal specifically, HDD level load. Recorded as a risk until a min-spec machine is available |

### 8e.9 Merge order

| # | Merge | Then |
| ---: | --- | --- |
| 0 | stubs | Full suite green on `feature/M6-slice`; start wave 1 |
| 1 | ui | Largest API change (`InputFrame`, `Bot`, `PlayerFactory`); rebuild the level; full suite |
| 2 | materials | Changes every renderer's mesh and material; rebuild; full suite; snapshots |
| 3 | lighting | Lights on the final geometry; rebuild with the APV bake; full suite; snapshots |
| 4 | audio | `Noise` call lines; full suite |
| 5 | feedback | Reads noise and detection; full suite |
| 6 | tutorial | Reads everything; T1 and T1c on the integrated branch; full suite |
| 7 | perf | After the six; capture, gate, optimisations |
| 8 | qa | Slice suite, footage, gate build preparation |

After every merge: rebuild the level, run the full PlayMode suite on the integration branch and fix before the next
merge (lesson 13). A package rebases on `feature/M6-slice` before its PR is merged if an earlier merge touched a file it
reads.

### 8e.10 Integration risks

| Risk | Where | Mitigation |
| --- | --- | --- |
| A screen that captures input at scene start breaks tests (lesson 15) | ui | `DrivesUi` rule (8e.6); a test per screen that a scripted source without it closes the screen |
| UI Toolkit panels in an empty test world (no `UIDocument` lifecycle, no theme) | ui, feedback, tutorial | Parts disable themselves without a `HeistState`; `UiPanels` works without the theme |
| Synthesised pointer events do not trigger buttons | ui | Fallback in 8e.6, verified first |
| World-UV meshes change NavMesh, sight or cover results | materials | Colliders stay `BoxCollider`s of the same size; full suite plus `EncounterAudit` after the rebuild |
| APV bake fails or is slow in batch mode | lighting | Fallback of ART_BIBLE 5.5; bake time recorded; the builder must stay under 10 min |
| Lighting changes the night look the M4 tests captured | lighting | No test reads light values except `SessionTests` (`PhaseLighting` API kept) |
| Noise call-site edits collide with #148 runtime fixes | audio | #148 merges to `main` and then into `feature/M6-slice` before wave 1 merges; audio rebases |
| Two UI layers fight for the cursor | ui, tutorial | Only screens unlock the cursor; layers never touch `Cursor` |
| Guidance tests are slow (a full day visit at 50 fps) | tutorial | Budget 6 min per loop test; skip-ahead is not allowed (it would hide stalls) |
| #148 changes level data or GDD 13.13 and 13.14 | tutorial, docs | GDD 14 and TDD 8e do not touch those sections; the tutorial default route is one constant |
| Perf on a hidden desktop differs from a visible window | perf | Record both once and report the difference |
| Several Unity instances on the PC at once (six worktrees) | all | One Unity per worktree (playbook); each package runs its suite, the integrator runs the integration suite alone |

### 8e.11 Existing tests that M6 touches

| Test | Why | Edited by | Change |
| --- | --- | --- | --- |
| `SessionTests` methods using `LoadoutScreen` or `Hud` | IMGUI screen replaced | ui | Same assertions on the kept API |
| `SessionTests` `PhaseLighting` method | Lighting extended | lighting | Same assertions; profile and scenario added |
| Suites reading `PlanBoard.Model` (`LoopTests`, `PlanTests`) | Board rebuilt in UI Toolkit | ui | None expected: the API is kept |
| `HeistTests`, `LadderTests`, `OutcomeTests` reading `Hud` static text | HUD rebuilt | ui | None expected: the strings are kept |
| Every suite | `PlayerParts.AddTo` adds parts to every player | stubs | None expected; a failing suite is fixed by the part's owner |

### 8e.12 Chaining the probe bakes (lighting)

`LightingPass.Bake` bakes the Night and then the Day scenario into one fresh `ProbeVolumeBakingSet` per build.

| Rule | Why |
| --- | --- |
| Start the probe system (one render) and attach the set with `SetActiveBakingSet` before the first bake; fail if it does not hold | A batch-mode editor has no render pipeline until something renders. Without one the reference volume only schedules the set, once, and the schedule is spent when the bake's first render creates URP |
| A probe bake counts only when its scenario's files are on disk and no `AdaptiveProbeVolumes` exception was logged; otherwise re-attach and bake that scenario again, 3 attempts, then a build problem | `FinalizeBake` swallows exceptions of its write and `Lightmapping.Bake` still returns true. The write keys the scenario by the reference volume's scenario (`ProbeGIBaking.Serialization.cs` 1141), null once the volume has dropped the set, and leaves an empty entry that `HasBakedData` counts |
| After the final save, load each scenario the way a phase load does (release, select, attach, `PerformPendingOperations`); any error is a build problem | The build proves what the player will load. `LightingTests.Probe_Data_Of_Both_Scenarios_Is_On_Disk_And_Loads` holds the level to the same file check |
| Keep the guard: a scenario switch that does not hold before a bake is a build problem | A silent switch failure was the only trace of the fault in the logs |

The fault (cycles m15 and m16, 28-11-2026): a reset of the probe system during the first bake of a fresh set (the render
pipeline disposed and recreated, or the scene's `ProbeVolumePerSceneData` re-registered) drops the set for good, because
the per-scene data names no set until the first write, so the engine's own re-registration restores null. Both resets
reproduce the logged signature exactly when forced (`DRYRUN_BAKE_FAULT=pipeline|perscene`; `DRYRUN_BAKE_TRACE=1` for the
trace). Which reset happened on 28-11 under machine load was not identified; the chain no longer depends on it: a
second attempt runs with the per-scene data already naming the set, and a reset then recovers inside the bake.


### 8e.14 First-person arms: the animation contract (M6.06, #74)

The arms (`SK_Player_Arms_A`, Batch11) hold every tool in first person. The Blender builder delivers mesh, skeleton,
clips and `metrics.json`; Unity plays them on the held layer of `HeldGearView` (8e.5, PR #167) and adds only the
procedural layer below. A re-export with the names and data of this section drops in without a code change: the
importer (`Editor/ArmsPass.cs`) reads everything per tool from the FBX and `metrics.json` and fails the build on a
contract break. Brief for the builder: `docs/briefs/M6-player-arms-anim.md`.

Ownership (integrator's ruling of 29-11-2026, after the round 2 review): where each tool rests, where it sits at work and
the camera stance of each work pose are an **output of the art**, not inputs to it. Round 3 authors the body pose first and
the tool follows the hand; Unity reads `at`, `dir`, `up` per tool (`poses.<Tool>_Rest.rest_transform_unity_cam`), the work
placement (`poses.<Tool>_Work.sockets`) and the stance (`poses.<Tool>_Work.stance`) from `metrics.json` at import, and
nothing of it is in C#. The rest table below is round 2's values, the stand-in until round 3 lands.

Ruling W (integrator, 29-11-2026), after two art rounds failed on world-anchored work poses at 75 deg: **a work pose is a
camera-space pose**, like a rest. The arms and the held tool live in the held layer at 55 deg at work as at rest; the
export publishes per work pose the tool's camera-space transform, the pixel and depth of its working end and a stance hint,
and the game makes the world agree with the picture: the stance camera turns the world camera until the world's work point
for that interaction is drawn on the same pixel (8e.14.6). Where the export lacks a value, the integrator's
`Assets/_Project/Editor/ArmsStandIn.json` fills it in (`fill.poses`, merged by `ArmsPass` only at paths the export has no
value at, whatever its round; every value reported in `Builds/art-import.txt`). Until round 3c's export lands it carries
the work fields from WORK3 of `pose3.py`.

#### 8e.14.1 How Unity plays the arms

| Decision | Chosen | Rejected | Why |
| --- | --- | --- | --- |
| Player | Playables: one `PlayableGraph` per player (`ArmsAnimator`), an `AnimationMixerPlayable` per tool over `AnimationClipPlayable` inputs, `DirectorUpdateMode.Manual`, evaluated by `HeldGearView.LateUpdate` after the Interactor and the gear presenter have updated | Animator Controller with states, transitions and a blend tree per tool | The state is the game's: hold progress (0 to 1, owned by `Interactor`), raise (0 to 1) and the work weight are computed in code. An Animator would duplicate them as parameters and run its transitions on its own clock, so a release in the middle of a transition blends by Animator time, not by the game's value, and two runs at the same input can differ. Progress-driven clips are `SetTime(progress x length)` on a paused clip playable: direct in Playables, a normalized-time parameter per state in an Animator. Manual evaluation in the same `LateUpdate` keeps the hands and the moving parts of the held drill and cutter (`DrillRig`, `CutterRig` on the held models, driven by the same progress) on the same frame, and makes the pose a pure function of the inputs at `captureFramerate` (tests). With 4 to 8 inputs per tool a controller asset buys nothing and would be one more generated asset |
| Rig type | Generic, no Avatar retargeting, root node none, Optimize Game Objects off (the sockets and the hand bones stay transforms) | Humanoid | An arms-only skeleton cannot form a valid Humanoid avatar (Hips, Spine, Head and legs are required). Humanoid muscle space would re-solve and clamp the fingers the builder solved to sub-millimetre contact, and moves the sockets off the tool. Retargeting (the only gain) has no use: nothing else shares these clips |
| Root motion | None. `Root` sits at the eye (the camera origin) and is identity in every key of every clip | | Every motion of the arms as a whole is the game's (procedural layer, stance camera); a clip that moved `Root` would fight it |
| Missing clips | Each clip below is optional except `<Tool>_Rest` and `<Tool>_Work`. Unity falls back: no `_Rest_Idle`: the static `_Rest`; no `_Work_Loop` or `_Work_Progress`: the static `_Work`; no `_Equip`/`_Unequip`: the procedural raise and lower of 8e.14.3; no `_RestToWork`/`_WorkToRest`: a linear blend by the work weight | | Round 1 is one key per action; every later round adds clips without a code change |

#### 8e.14.2 Clips

Names are `<Tool>_<Clip>`, `<Tool>` one of `LockPick`, `Crowbar`, `Drill`, `Cutter` (the four `ToolId`s), plus `Empty`.
30 fps. A clip's driver says what sets its time: **clock** (game time, loops), **raise** (the held view's raise value
0 to 1: `time = raise x length`), **work** (the work weight 0 to 1), **progress** (the hold's `Interactor.HoldProgress`:
`time = progress x length`), **static** (one key, time 0).

The game's hold durations (`ToolCatalog`, `JewellerBuilder.LockTable`), which every work clip must look right at:

| Tool | Target in L1 | Hold |
| --- | --- | ---: |
| Lock pick | Tier 1 doors (staff, office, workshop, roof hatch) / tier 2 (front, back, stockroom, strong room) | 6 s / 14 s |
| Crowbar | Tier 1 / tier 2 / glazing (basement pane: breaks it) | 2 s / 5 s / 1.5 s |
| Drill | The safe (tier 3) | 45 s |
| Glass cutter | The basement pane | 8 s |

| Clip | Frames (s) | Loop | Driver | Shows |
| --- | --- | --- | --- | --- |
| `<Tool>_Equip` | 9 (0.30) | no | raise | Tool comes up from below the frame into the rest hold; last frame = `_Rest`. Unity plays it over `RaiseSeconds` (0.28 s) whatever its length |
| `<Tool>_Unequip` | 6 (0.20) | no | raise (1 - raise) | Rest hold down out of the frame; first frame = `_Rest`. Played over `LowerSeconds` (0.20 s) |
| `<Tool>_Rest` | 1 | no | static | **Required.** The rest hold at the ruled rest transform (8e.14.4) |
| `<Tool>_Rest_Idle` | 120 (4.0) | yes | clock | Small finger and grip shifts, one weight shift of the hand on the tool; no breathing and no sway (procedural). Hand within 5 mm and 3 degrees of `_Rest` at every frame; first frame = last frame = `_Rest` |
| `<Tool>_RestToWork` | 9 (0.30) | no | work | Rest hold to the work pose at progress 0, with any regrip (the crowbar's second hand, the lock pick's tension tool going to the left hand); last frame = `_Work` |
| `<Tool>_Work` | 1 | no | static | **Required.** The work pose at progress 0: camera space at 55 deg, the tool at `work_transform_unity_cam`, its working end on `work_target` (8e.14.4) |
| `LockPick_Work_Loop` | 48 (1.6) | yes | clock | Raking: two strokes of the pick in the keyway (1.25 strokes/s, as the held view rakes today), the pick's tip staying in the keyway (pivot at the tip, the handle rocks 6 to 10 degrees and the tip moves in and out 2 to 4 mm); the left index holds the tension tool with steady pressure (no motion). Seamless loop; every frame within 15 mm and 8 degrees of `_Work` at the hands, so a release at any frame blends out without a pop. Looks right at 6 s (3.75 loops) and 14 s (8.75 loops): nothing in it counts toward completion |
| `Crowbar_Work_Progress` | 30 (1.0) | no | progress | Levering: progress 0 the chisel seated in the latch gap (frame 0 = `_Work`), the bar's end pulled out from the leaf round the bite by 20 degrees at progress 1, both fists on the bar, the body leaning into it from the hinge side. 1.5 s, 2 s and 5 s are the same clip faster or slower: no step in it may read as a timed event |
| `Drill_Work_Progress` | 43 (1.43) | no | progress | Feeding: the right fist on the capstan knob turns the capstan 430 degrees over the 135 mm stroke (`DrillRig.CapstanDegrees`, one key per 10 degrees); the left palm steadies the column. The capstan, carriage and chuck of the held drill are posed by `DrillRig` from the same progress: the knob the right hand holds must be where `DrillRig` puts it at every key (the builder solves the hand to `DrillRig`'s knob at that progress, in camera space at the work transform) |
| `Cutter_Work_Progress` | 36 (1.2) | no | progress | Scoring: the right fist on the mushroom knob (`Grip_R` of the cutter's head) swings once round the cup, 360 degrees (`CutterRig.Pose`, one key per 10 degrees); the left palm presses the cup's boss, fingers over the skirt, thumb on the glass (static). Same rule as the drill: the knob is where `CutterRig` puts it |
| `<Tool>_WorkToRest` | 6 (0.20) | no | work (1 - work) | Work pose back to the rest hold (release or completion); last frame = `_Rest` |
| `Cutter_Lift` | 24 (0.8) | no | clock, once | On completion: the left hand pulls the cup back with the disc on it (event `DiscFree` at 0.5), lowers it out of the frame (the presenter sets the cutter down below the hole at event `SetDown`, 1.0) |
| `Empty_Rest` | 1 | no | static | Nothing held: hands lowered out of the frame (round 1's `Empty`) |
| `Empty_Idle` | 120 (4.0) | yes | clock | Nothing held, a hand at the frame's lower edge at most |
| `Empty_Door` | 18 (0.6) | no | clock, once | Right hand to a door handle or push plate at the aim point and back (played on `Interact` of a `Door`) |
| `Empty_Button` | 12 (0.4) | no | clock, once | Index press on a button or keypad key at the aim point (panic button, keypad, fuse box, switch) |
| `Empty_Loot` | 24 (0.8) | no | clock, once | Both hands reach to the aim point, take, and pull back toward the bag below the frame |

Which channels follow the game's progress, and which the clip's own time:

| Channel | Driven by | Why |
| --- | --- | --- |
| Rake of the pick, tension finger | Clip (clock, `LockPick_Work_Loop`) | Picking has no visible progress; a loop reads right at any length |
| Crowbar lever angle | Progress (`Crowbar_Work_Progress`) | The leaf gives when the hold completes: the bar must be at full lever then |
| Drill capstan, carriage, chuck | Progress (`DrillRig.Pose` on the held drill; the world rig on the safe is posed too, for every camera but the player's) | The bit's depth is the hold |
| Right hand on the drill's knob | Progress (`Drill_Work_Progress`) | Must stay on the knob `DrillRig` turns |
| Cutter arm and head | Progress (`CutterRig.Pose` on the held cutter, at the pane's cut radius) | The circle closes at completion |
| Right hand on the cutter's knob | Progress (`Cutter_Work_Progress`) | Must stay on the knob `CutterRig` swings |
| Rest idle | Clip (clock) | |
| Raise and lower | Raise value (code) | The switch timing is the game's (`RaiseSeconds`, `LowerSeconds`) |
| Rest to work and back | Work weight (code: 0.22 s in, 0.18 s out) | The release can come at any time |

Events: named moments are data, not FBX markers (Blender's FBX exporter does not carry markers as Unity events): the
builder lists them per clip in `metrics.json` (`poses.<Clip>.events: [{ "name": "PickSet", "t": 1.0 }]`, `t`
normalized to the clip's driver). Unity raises `ArmsAnimator.Event(name)` when the driver crosses `t`; gameplay never
waits on one (a lock opens when the hold completes, not on an event). Names: `PickSet` (lock pick, 1.0), `BarBite`
(crowbar, 0.05), `LeafGives` (crowbar, 1.0), `BitBites` (drill, 0.02), `Breakthrough` (drill, 1.0), `CircleClosed`
(cutter, 1.0), `DiscFree`, `SetDown` (`Cutter_Lift`).

#### 8e.14.3 What Blender animates and what Unity adds

Hands and fingers, every grip and regrip, the arms' own path between rest and work: clips. Everything that moves the
arms as one piece is Unity's, applied to the arms root (`Held Arms` under the view rig), additive on the clip pose,
never to a single joint. The tool is parented to its socket, so it moves with the root.

| Layer (Unity, arms root) | Numbers | At work (weight w) |
| --- | --- | --- |
| Look sway | Look input (pixels per frame, clamped to 40) low-passed at 10/s; offset -0.0005 m per pixel (x and y), turn -0.08 deg per pixel (yaw) and -0.05 (pitch) | x (1 - w) |
| Move bob | On the controller's own stride phase: vertical -0.008 m at foot strike (cos^2), lateral 0.006 m alternating, roll 1.2 deg per unit; x speed / walk speed, x 0.5 crouched, x 1.8 sprinting | x (1 - w) |
| Breathing | Vertical 0.0015 m and pitch 0.25 deg, period 4.0 s (15 breaths/min), sine | x (1 - 0.7 w) |
| Landing | Dip 0.004 m per m/s of the landing speed, at most 0.03 m, back over 0.25 s (critically damped) | x (1 - w) |
| Crouch offset | (-0.012, -0.025, -0.035) m | x (1 - w) |
| Sprint | (0.025, -0.06, -0.03) m, pitch 16 deg, roll -12 deg | x (1 - w) |
| Raise and lower (no `_Equip` clip) | Down (0.08, -0.34, -0.06) m and 32 deg pitch at raise 0, smoothstep | x (1 - w) |
| Rest correction | None: the rest is the art's (8e.14.4). `ArmsTool.restRotation`/`restOffset` stay identity | |
| Work root (ruling W) | None: the work pose is the art's, in camera space. Only while the tool has no `_Work_Loop` / `_Work_Progress` clip, the game's own rake (lock pick) or lever (crowbar, 20 deg with the progress) turned about the working end where the work transform puts it (interim, until the moving clips). The old work correction (moving the clip onto the world's target) is gone: the stance makes the world agree with the picture (8e.14.6). Measure: `HeldGearView.HeldEndPixel` (the held working end by the held camera) and `WorldPointPixel` (the world's work point by the world camera as the view renders it) against `WorkTargetPixel`, 12 px | x w |
| Recoil | Reserved for the firearms (additive on the root) | |

-no-view-motion turns the motion rows off (tests); the corrections stay.

#### 8e.14.4 Skeleton, files and data

| Rule | Value |
| --- | --- |
| Bones (frozen names) | The 43 of round 1: `Root`; per side `<S>` = `R`, `L`: `Clavicle_<S>`, `UpperArm_<S>`, `LowerArm_<S>`, `LowerArmTwist_<S>`, `Hand_<S>`, `Thumb_01..03_<S>`, `Index_01..03_<S>`, `Middle_01..03_<S>`, `Ring_01..03_<S>`, `Pinky_01..03_<S>`, `Grip_<S>_Socket`. A name is never changed or reused. Unity binds by name to `Root`, `Hand_<S>`, `Grip_<S>_Socket`, `LowerArm_<S>`, `UpperArm_<S>`; the clips bind by path, and mesh and clips come from one file, so a joint may be inserted (round 2's thumb roll: `Thumb_Roll_<S>` between `Hand_<S>` and `Thumb_01_<S>`) without breaking a clip |
| Sockets | `Grip_<S>_Socket`, child of `Hand_<S>`, not deforming. Its origin is the tool's grip marker (`Grip_R`, `Grip_L`, `Grip_R_HookShort`, `Grip_L_BOK`, ...) in every clip where that hand holds the tool; its axes carry the tool's `dir` (grip to working end) and `up`, published per clip as `sockets.<S>.forward_unity_cam` and `up_unity_cam`. The bone's own local axes are Blender's (bone Y = dir, Z = up), which is not Unity's +Z: `HeldGearView` takes the tool's pose in the socket from the published axes, never from the bone's. The hand-to-tool relation is the same in every clip of a hold; a regrip happens only in `_RestToWork` / `_WorkToRest`. Round 2: the left socket of `LockPick_Work` is 55 mm from the tension tool's grip where the game puts the tool in the keyway, so Unity keeps the tension tool at the game's pose and reports the gap (`ArmsTests`) |
| Which socket holds what | Lock pick: pick in `R` (rest, work); tension tool in `R` at rest, `L` at work. Crowbar: `R` at rest (balance point, `Grip_L` marker), `R` on `Grip_R` and `L` on `Grip_L` at work, the bar a child of `R`. Drill: `R` on the carry handle at rest; at work (ruling W, the drill in the hands) the part is a child of `R` on the capstan knob, `L` on the column. Cutter: `R` at rest (knob and head); at work a child of `R` on the knob (`Grip_R`), `L` on the boss (`Grip_L`). At rest and at work the part's grip is put on its socket and the part keeps the turn its transform gives it in that socket (`HeldGearView.Bind`); `WorkTransformGap` reports how far the export's work transform puts the grip from the work clip's socket (0 when solved together) |
| Root | `Root` at (0, 0, 0) = the eye, identity in every key; bind space = Unity camera space (x right, y up, z forward) |
| File | One FBX, `Art/Export/Batch11_FirstPersonArms/SK_Player_Arms_A.fbx`: mesh, skeleton and every clip (one file cannot drift between skeleton and clips; one per tool would need identical skeleton exports four times) |
| FBX export | Blender `export_scene.fbx`: metres, `FBX_SCALE_UNITS`, `global_scale` 1, `axis_forward` Z, `axis_up` Y, `bake_space_transform` off, `add_leaf_bones` off, primary bone axis Y, secondary X, `bake_anim` on, all actions, every bone keyed on every frame (`bake_anim_use_all_bones`, `force_startend_keying`), step 1, simplify 0, scene at 30 fps, triangulated, tangents on, 4 influences per vertex |
| Take names | The clip name alone (`Crowbar_Rest`), no armature or object prefix (round 1 has `SK_Player_Arms_A|`: Unity strips everything up to the last `|` and reports it). Mesh data `SK_Player_Arms_A_Mesh` |
| Materials and maps | One slot `M_Player_Arms_A`; `T_Player_Arms_A_BC` (sRGB), `_N` (OpenGL Y+), `_MS` (R metallic, A smoothness: URP's metallic map), `_AO` (G channel read), 2048 |
| Tools | Never in the arms FBX. The game parents the batch 08 model to the socket; moving parts are posed by `DrillRig` and `CutterRig` only (on the held model in the hands; `GearPresenter`'s world rig on the safe or the pane, which the player's camera does not draw while the held tool works, 8e.14.6) |
| `metrics.json` per clip | `poses.<Clip>`: `sockets` (as round 1), `hands.<S>.wrist_flexion_deg`, `wrist_deviation_deg`, `forearm_roll_deg`, `elbow_flexion_deg`, `fit` (as round 1), `events` (8e.14.2). Rest clips add `rest_transform_unity_cam: { "<model>[<item>]": { at, dir, up } }`, the transform the hold was solved at. Work clips (ruling W) add `work_transform_unity_cam: [ { part, at, dir, up } ]`, one per held part in the rest's order and form (`at` the grip marker, as `HeldGearView` `Place(Grip, at, dir, up, rest: true)` reads it); `work_target: { screen_px: [x, y] (1920 x 1080, y down), depth_m, what, eye_distance_m, point_unity_cam, surface_normal_unity_cam }`, where the working end is drawn; `fov_deg` 55 (any other value is a build problem); `stance_hint` (8e.14.6). Top level: `joint_limits` (8e.14.5), `fps` 30, `round` |

Rest transforms (Unity camera space at the 55 degree held view; the arguments of `HeldGearView` `Place`): the art's output,
read from `poses.<Tool>_Rest.rest_transform_unity_cam`. Round 2's, in the game until round 3 lands:

| Tool | `at` (m) | `dir` | `up` | Note |
| --- | --- | --- | --- | --- |
| Lock pick, pick | (0.115, -0.085, 0.300) | (-0.32, 0.45, 1.0) | (0.3, 1.0, 0.0) | Not moved for the framing test (ruling of 29-11-2026); round 3 moves it lower and further out |
| Lock pick, tension tool | (0.104, -0.097, 0.296) | (-0.28, 0.41, 1.0) | (-1.0, 0.3, 0.0) | Same fingers |
| Crowbar | (0.20, -0.15, 0.42) | (-0.27, -0.88, -0.42) | (-1.0, 0.0, 0.6) | Claw at 1330, 368 px |
| Drill | (0.26, -0.20, 0.46) | (1.0, -0.05, 0.25) | (0.05, 1.0, 0.1) | Turned a quarter round from round 1's dir (no grip on the carry bar there). Round 3: hook grip on the carry bar, the fist and the top of the drill rising from the bottom right |
| Cutter | (0.12, -0.115, 0.30) | (-0.32, 0.10, 1.0) | (0.05, 1.0, 0.0) | |

Framing (ruling of 29-11-2026, final wording; `ArmsTests.Rest_Framing_Holds_The_Rulings` and
`Work_Framing_Holds_The_Rulings`, at 1920 x 1080):

| Frame | Rule | How the test reads it |
| --- | --- | --- |
| Rest (looking level, 55 deg) | The tool's identifying part in the frame, 40 px or more from every edge; the gripping hand readable as a hand holding it; wrist and forearm may be cut by the bottom or right edge; the centre of the screen clear | Identifying marker: `Use_Point_HookShort` (pick), `Use_Point_Claw` (crowbar), `Grip_L` (drill carry handle), `Use_Point` (cutter cup). Readable: the four knuckles (`*_01_R`) and `Thumb_02_R` in the frame. Centre: nothing of the hand or the tool over the crosshair and the prompt, x 700 to 1220, y 500 to 665 px |
| Work (at the stance, 55 deg, ruling W) | Fingers, thumb and the tool's working end in the frame, 40 px or more from every edge; each forearm crosses the bottom edge in its own half or its own bottom corner; no elbow, upper arm or open mesh end in the frame | Every finger and thumb joint and fingertip of both hands; the held part's working end (the drill's and cutter's `Use_Point`); the wrist-to-elbow line leaves the frame through the bottom edge in its own half (right: x 960 or more) or the lowest quarter of its own side; `UpperArm_<S>` and `Clavicle_<S>` (the mesh's open end is at the shoulder) out of the frame |
| Out of frame | A rest the data marks `poses.<Tool>_Rest.out_of_frame_when_level: true` must be wholly out of the frame instead | Default off; no tool uses it (the drill rest is in the frame again) |

Field of view: the arms and the held tool are drawn by the held view's own camera, an overlay camera in the world
camera's URP camera stack that culls everything but the held layer and has its own projection: 55 deg, at rest and at
work (ruling W: no blend to the world camera's 75). The work clips are solved at 55 deg (`poses.<Tool>_Work.fov_deg`).

Work poses (ruling W): the art's output, read from `poses.<Tool>_Work`. Until round 3c's export carries them, the stand-in
(`ArmsStandIn.json`) holds WORK3 of `pose3.py` (yaw: the view turned right of the face's inward normal; pitch down), the
parts anchored by their working-end marker (`anchor`, stand-in only):

| Work | `screen_px` | `depth_m` | WORK3 yaw, pitch | Stance hint: eye over floor, pitch, distance, side | World work point (the game's) |
| --- | --- | ---: | --- | --- | --- |
| Lock pick | 960, 600 | 0.42 | -10, 18 | 1.133, -18.0, 0.386, +0.068 | Keyway (`HeldGearView.DoorPoints`) |
| Crowbar | 830, 560 | 0.55 | 40, 20 | 1.198, -20.0, 0.437, -0.277 | Latch gap (`DoorPoints`) |
| Drill | 820, 545 | 0.55 | 70, 30 | 1.597, -30.0, 0.232, -0.421 | Drill point on the safe (`GearMounts.DrillPoint`, the bit's entry) |
| Cutter | 840, 640 | 0.52 | -20, 25 | 0.975, -25.0, 0.402, +0.210 (over the light well's floor) | Cut centre on the pane (`GearMounts.CutPoint`) |

#### 8e.14.5 Joint limits

The builder enforces anatomical limits in the solve and publishes them in `metrics.json` (`joint_limits`, degrees,
per joint and axis). Wrist (review change 4, hard): flexion 75, extension 65, ulnar deviation 35, radial deviation 25.
The rest at least as tight as: elbow 0 to 145; forearm pronation 80, supination 85; finger MCP flexion 0 to 90,
extension 20, spread 20; PIP 0 to 105; DIP 0 to 80; thumb CMC flexion 50, abduction 60, opposition roll 0 to 60; thumb
MCP 0 to 55; thumb IP 0 to 80. A pose that needs more moves the elbow or the body (the stance), never the joint.

Unity adds no joint rotation: the procedural layer and both corrections move the arms root only, and the playable
graph writes the clip values unmodified (no IK, no Humanoid). `ArmsTests` checks at runtime that every bone's local
rotation equals the sampled clip pose within 0.5 degrees at rest and at work.

The build guard (`ArmsPass.JointBreaches`) takes whatever limits the export publishes, not a fixed list: (1) every row
of `joint_check.rows` (`action`, `joint`, `angle`, `low`, `high`) inside its own bounds, and `joint_check.passed` not
false; (2) every row inside each `joint_limits` entry whose path names its joint (the path's words, `wrist.flexion`,
`elbow_flexion`, `thumb_roll`, a later `shoulder_flexion` or forearm twist, all in the row's joint name; a number is the
upper limit from 0, a pair the range); an entry with `comfort` in its path is a comfort band, reported, never a problem;
(3) the wrists of `poses.<Clip>.hands.<S>` against `joint_limits.wrist` (the ruled 75, 65, 35, 25 where the export gives
none), with the signs round 2 writes and its `joint_check` confirms: `wrist_flexion_deg` negative = flexion, positive =
extension; `wrist_deviation_deg` negative = ulnar on the right hand, positive = ulnar on the left; a disagreement with the
same wrist's `joint_check` row over 0.2 deg is a problem (the sign convention changed). Reported for round 1, build
problems from round 2. Round 2 publishes 16 limits (wrist 70, 65, 30, 20, tighter than the contract's 75, 65, 35, 25);
702 rows, 126 row-to-limit matches, 18 hands: no breach. `ArmsJointLimitTests` proves it on the export, on hand-written
poses on each side of each wrist limit, on a row outside its bounds, on a row outside a published shoulder limit, on a
comfort band (passes) and on the export with the crowbar's rest wrist bent to 79.1 deg (fails).

#### 8e.14.6 Stance camera

| Decision | Chosen | Rejected |
| --- | --- | --- |
| What moves | The view only: `StanceView` (`[PlayerPart(705)]`) moves the camera pivot to the stance for the rendering of a frame (`RenderPipelineManager.beginContextRendering`) and back after it (`endContextRendering`). The body, its capsule, `FirstPersonController.EyePosition`, the Interactor's ray, guards' and cameras' `Sight` (chest and eye of the real body) and noise see the real position all the time | Moving the body (crouching it for the pick and the cutter): a gameplay change in a visual package (crouching slows detection x 1.6, `Sight.Advance`), and `-no-held-gear` would no longer give the same results |
| Where (ruling W) | From `poses.<Tool>_Work.stance_hint`: the eye `eye_height_m` over the floor under it (the light well's floor at the basement pane), `distance_m` off the face along its normal, `side_m` along the face (positive: right of the work point seen facing the surface), pitched `pitch_deg`, facing the work point in plan; then yaw and pitch (no roll) are corrected, 8 steps, until the world camera (75 deg, 1920 x 1080) draws the world's work point on `work_target.screen_px`. `StanceView.AimErrorPx` is what is left | The art's yaw as a number (the game's doors, safe and pane are not the art's stand-in world: the aim makes them agree whatever the face's turn) |
| Without the arms | No stance: the floating tools have no work pose | |
| Look input | The aim keeps reading the mouse as today: looking off the target ends the hold (unchanged rule) and the view returns. While the hold runs, the view adds half of the aim's turn since the hold began, clamped to 10 deg yaw and 8 deg pitch, so a small glance reads without leaving the stance (the picture and the world then part by that glance) | Freezing look (the player loses the way to abort by looking away) or passing look 1:1 (the stance breaks up) |
| Path | In 0.30 s (smoothstep), out 0.25 s; position along the straight line from the real eye, cut short at a sphere cast (radius 0.12 m) against the world; the stance eye itself needs 0.12 m of clearance or it moves toward the real eye until it has. Stopped short, the view is aimed from where it stopped, by the same correction | |
| Interrupted hold | The stance follows `Interactor.IsHolding`: any end (release, completion, a guard, a teleport) returns the view at once over 0.25 s; a teleport or traversal snaps it home | |
| World rigs | `GearPresenter` still places the drill on the safe (with the bit case) and the cutter on the pane, posed by the progress, and sets the cutter down by the hole after the cut. While the held tool works, `HeldGearView` refuses their renderers to the player's world camera only (`WorldRigHidden`); every other camera sees them. The cutter set down by the hole is the world's: the hands lower and take it up again when he leaves | |

#### 8e.14.7 Held-view light

A spot light on the view rig, 0.25 m above and 0.20 m behind the eye, aimed at the rest hold (forward and 35 deg
down), colour 4000 K, range 1.5 m, angle 80 deg, no shadows, rendering layer `HeldGearView.LitLayer` only (no world
renderer receives it). Intensity (URP): night 0.6, day 0.5. Day target (ruling of 29-11-2026, replaces
round 1's 60 to 90, judged on the game's captures, no exposure correction per place): glove mean sRGB 30 to 45, 10th
percentile 15 or more, form legible. Measured on round 2 (`HeldGearCapture`, glove = the arms' pixels inside the hands'
joint boxes; mean, p10):

| Day rest | Fill 0 | 0.2 | 0.5 | 1.0 | 1.5 |
| --- | --- | --- | --- | --- | --- |
| Lock pick | 74, 43 | 78, 45 | 83, 48 | 91, 52 | 99, 56 |
| Crowbar | 71, 27 | 73, 29 | 77, 31 | 82, 33 | 87, 35 |
| Drill | 14, 0 | 17, 2 | 21, 6 | 29, 15 | 36, 24 |
| Cutter | 83, 40 | 86, 43 | 91, 47 | 98, 51 | 104, 54 |

Only the drill rest (the hand low in the corner, shaded by the drill) depends much on the fill, and meets the target at
1.5 only; the other three are over 45 with the fill off, lit by the day level itself, so no fill value meets the target
for all four.

Which side sets the glove's value (`HeldGearCapture.Glove_Control`, 29-11-2026): the export's albedo is dark as
specified (`armtex.py` leather `#3B3C3F`, stretch `#2B2E33`; `T_Player_Arms_A_BC.png` non-black texels sRGB luma mean 56,
median 60) and Unity imports and wires it as the pipeline defines (BC sRGB, high-quality compression; `_BaseColor`
white; `_MS` linear with R metallic 0 and A smoothness, mean 0.14, on `_MetallicGlossMap` with `_Smoothness` 1 as the
multiplier; `_N` a normal map, `_AO` linear on `_OcclusionMap`; URP Lit). No import or wiring fault. The control puts a
sphere with the arms' material, and one with a flat Lit grey of sRGB 56, at the right hand's direction 0.45 m from the eye,
drawn once as the level draws its objects and once as the held view draws the arms, by day (sRGB mean):

| Day rest | Arms material, level | Arms material, held | Grey 56, level | Grey 56, held |
| --- | --- | --- | --- | --- |
| Lock pick (back door) | 46 | 38 | 68 | 42 |
| Crowbar (back door) | 74 | 71 | 90 | 78 |
| Drill (strong room) | 8 | 9 | 9 | 9 |
| Cutter (alley by the well) | 125 | 114 | 129 | 113 |

The level's own light lifts a sRGB 56 albedo to 68 to 129 at the outdoor rests by day, and the held view lights it no
brighter than the level does (the held fill adds 0 to 3 at 0.2). The glove reads pale because of the light and exposure
of those places, or because sRGB 56 is not dark enough for the art bible's dark work glove under that light: the albedo
choice or the day exposure, not the import. Day fill 0.5: the lowest of 0, 0.2 and 0.5 at which the drill rest's fist,
the one rest where the fill matters, keeps its fingers legible (at 0 it is a black silhouette, at 0.2 barely read). A realtime reflection probe on the rig (box
3 x 3 x 3 m, resolution 64, culls the held layer, refreshed on the player's room change and every 2 m of movement,
time-sliced) gives the held layer a reflection of where the player is. Values for the Blender renders:
`Builds/Snapshots/held/held-light.txt` (written by the capture).

#### 8e.14.8 Tests (`ArmsTests`, played through `Bot`)

| Test | Fails when |
| --- | --- |
| `Every_Tool_Has_Hands_At_Rest_And_At_Work` | A held tool shows without the arms' renderers drawn |
| `The_Tool_Sits_In_Its_Socket` | The tool's grip marker is more than 1 mm from its socket, at rest and at work (every tool, the tension tool in the left hand at work); the gap of the export's work transform to the work clip's socket is reported |
| `Nothing_Of_The_Arms_Is_Seen_By_World_Cameras_Or_Sight` | A pixel of another camera changes with the arms, or an arm has a collider or casts a shadow |
| `The_Stance_Camera_Reaches_Each_Stance_And_Returns` | The rendered view at the end of the transition is off the stance by more than 0.02 m or 2 deg, the world's work point is more than 12 px from the work target, or the view is not home 0.4 s after the release |
| `The_Working_End_And_The_Work_Point_Meet_On_The_Target` | Ruling W, W5: during a hold the held tool's working end (held camera, 55 deg) or the world's work point (world camera as rendered) is more than 12 px from `work_target.screen_px` |
| `An_Interrupted_Hold_Restores_The_Camera` | The view is not home after a hold ends by teleport or by the aim leaving the target |
| `Unity_Rotates_No_Joint` | A bone's local rotation differs from the sampled clip by more than 0.5 deg |
| `Rest_Framing_Holds_The_Rulings` | A rest breaks the rest framing of 8e.14.4 (identifying part 40 px in, gripping hand readable, centre clear; or a rest marked out of frame is seen). Round 2: red, the drill's `Thumb_02_R` is out of the frame |
| `Work_Framing_Holds_The_Rulings` | A work frame at 55 deg breaks the work framing of 8e.14.4 (fingers, thumb, working end 40 px in; each forearm across the bottom edge in its own half or its own bottom corner; no elbow, upper arm or clavicle in the frame) |
| `ArmsJointLimitTests.A_Wrist_Outside_The_Joint_Limits_Fails_The_Build` | The guard of 8e.14.5 passes a pose outside a published limit, or fails the delivered export |

## 9. Tooling

Unity Profiler, Frame Debugger, Memory Profiler, Rendering Debugger, Test Runner, GameCI, `gh`, Git LFS, `Tools/roadmap` (plan generator), `Builds/compile-check.ps1` (Roslyn compile without editor licence).

## 10. Technical debt

| Item | Since | Pay down |
| --- | --- | --- |
| IMGUI HUD | M0 | M6.08 ui package; `NoImguiTests` (8e.7) |
| Traversal is a scripted path, not locomotion | M0 | M6 animation |
| Open door leaf is a trigger (walk-through) | M0 | Revisit with character animation |
| Lids and grates cannot be closed | M0 | M2 world-state |
| Ground slab underside shows room floor colour | M0 | M6 materials package (`ArtPass`), or M6.03 with outside files |
| Guards and cameras treat glass as a wall; the scouting player sees through it | M3 | M4.15 (guards package) |
| Plan board and day HUD driven by tests and captures only, never by a real mouse | M3 | M6.08: scripted pointer through `UiInput` (8e.6); a real mouse at the gate review |
| Plan board look rejected by the owner as a placeholder | M3 | M6.08 (UI_STYLE_GUIDE 6.4) |
| Prepared routes B and C not played from the day visit with everything live (route A is: `PreparedRunTests`) | M4 | Before the tutorial design (#146) |
| A customer skips a stop when his shortest path crosses a locked door, even with a detour | M3 | Doors as NavMesh links (M4 search) |
| Guard chase reads the player position every repath, seen or not | M1 | M4.02 (guards package) |
| Light leaks through door-leaf gaps | M1 | M6.04 lighting package: frames with stops, `LightingPass.LeakAudit` |
| HUD seen only through `-smoke` captures of a built player | M1 | Eyes-on at the gate reviews |
| Audio buses in code, no `AudioMixer` asset | M6 | M6.07 with the outside audio |
| Synthesised placeholder audio | M6 | M6.07 with outside files |
| Procedural textures and box-assembly props | M6 | M6.02, M6.03 with outside files |
| Characters are capsules; no first-person arms or tool animation | M0 | M6.05, M6.06 with outside files |
| The guidance (Oskar) has no voice | M6 | Owner decision on a voice source |
| Min spec measured through proxies only (8e.8) | M6 | A GTX 1060 class machine |
| APV fallback to flat ambient, if the lighting package has to take it | M6 | Lighting package records it; M6.04 follow-up |
