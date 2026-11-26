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

## 8f. M12 contract (weapons and force)

Design: GDD 15 (with 15.8a to 15.8d and 15.9a, decided by Jayme on 26-11-2026), `docs/UI_STYLE_GUIDE.md` 6.10 to 6.12,
`docs/TUTORIAL_L1.md` 10. Integration branch `feature/M12-arms`,
cut from `feature/M6-slice` when the step 0 package starts (M6 art and perf keep merging into `feature/M6-slice`; the
integrator merges `feature/M6-slice` into `feature/M12-arms` before each wave). Step 0 lands the shared types; "complete"
pieces are not rewritten by a package (report a needed change, as 8d and 8e).

### 8f.1 Packages, waves and the playable steps

| Step | Wave | Package | Brief | Branch (from `feature/M12-arms`) | Tickets | Playable after it merges | Depends on |
| ---: | ---: | --- | --- | --- | --- | --- | --- |
| 0 | 0 | stubs | `M12-stubs.md` | `feature/M12-stubs` | M12.02 | Nothing new; the suite unchanged | `feature/M6-slice` green |
| 1 | 1 | arms | `M12-arms.md` | `feature/M12-arms-handling` | M12.03 | Carry, draw, aim, fire, reload every weapon and build in a test range and on L1; the guard reacts to the noise only (section 5) | stubs |
| 1 | 1 | ballistics | `M12-ballistics.md` | `feature/M12-ballistics` | M12.04 | Holes, penetration, crazed glass, wounds on test dummies, casings | stubs |
| 1 | 1 | level | `M12-level.md` | `feature/M12-level` | M12.07 | L1 surfaces, hold-up buttons, the lone-worker card, cover points, day stock data | stubs |
| 2 | 1 | threat | `M12-threat.md` | `feature/M12-threat` | M12.05 | People under a gun: recognition, cover, command, flight, buttons, the pendant (man-down, no-motion), the checks and the radio net (15.8d), restraints and gag, spray, CEW, armed evidence, a person lying seen at once | stubs (uses the stub `Ballistics` until ballistics merges) |
| 3 | 1 | police | `M12-police.md` | `feature/M12-police` | M12.06 | Armed class, stage table, contain, challenge, engage, surrender, the 3A team, player wounds and the new outcomes | stubs |
| 4 | 2 | ui | `M12-ui.md` (wave 2) | `feature/M12-ui` | M12.09 | HUD weapon block, the bench, plan board approach, weapons and risk panel | wave 1 merged |
| 4 | 2 | presentation | `M12-presentation.md` (wave 2) | `feature/M12-presentation` | M12.10 | Procedural viewmodel on the Blender models (greybox until batch W1 imports), synthesised gunfire, wound vignette | wave 1 merged; batch W1 imported for the models |
| 5 | 2 | melee | `M12-melee.md` | `feature/M12-melee` | M12.17 | Blows, knock-outs from behind, the waking clock, injuries and death by blows | wave 1 merged |
| 5 | 2 | bodies | `M12-bodies.md` | `feature/M12-bodies` | M12.19, M12.20 | Lift, carry, put down and hide a person; blood: spatter, pools, trails, footprints, the bloodied player, DNA | wave 1 merged |
| 6 | 2 | hostage | `M12-hostage.md` | `feature/M12-hostage` | M12.18 | Take, hold, secure, release; the shield through the line-of-fire rule; barricade, negotiator, roadblocks, deliberate entry | wave 1 merged |
| 7 | 2 | dayrun | `M12-dayrun.md` (wave 2) | `feature/M12-dayrun` | M12.08 | The day run: approach, start, day stock, staff "Open it", mask and identity, printing, drawing on a visit | wave 1 merged |
| 8 | 3 | tutorial | `M12-tutorial.md` (wave 3) | `feature/M12-tutorial` | M12.13 | TUTORIAL_L1 10 beats | ui, dayrun |
| 8 | 3 | qa | `M12-qa.md` (wave 3) | `feature/M12-qa` | M12.14, M12.15, M12.22 | Gates W1 to W17 measured | everything |
| | M7, M8 | armed guards | with the L2 and L3 level packages | | M7, M8 tickets | 15.9a on `ArmedResponder` | M12 police merged |
| | any | art | `docs/briefs/M7-art-batches.md` | `feature/M6-art-blender` (the art pipeline) | M12.11 | Models in the level | the art pipeline's queue |
| | parked | animation | none | none | M12.12 | First-person arms and NPC animation (GDD 15.13 list) | the owner's animation milestone |

Wave 1 briefs and the melee, bodies and hostage briefs are written (this design package); the ui, presentation, dayrun,
tutorial and qa briefs are written by the integrator after wave 1 merges, from this contract and what wave 1 reported.
Each package is sized for one agent session; threat, police and hostage are the largest (the AI packages) and may each
need a second session.

The slice (M6) shows steps 1 to 5 on L1 (M6.13); steps 6 to 8 close at the M12 gate. What waits for the characters and
their animation (placed later by Jayme), with the placeholder used until then: takedown blows and falls (capsule tips in
0.5 s), carrying a person (capsule on a shoulder transform), a hostage walking in front (capsule moved 0.4 m ahead),
waking, restraint, hands up and cowering (pose flags only), wounds on clothing (decal on the capsule).

### 8f.2 Step 0: shared types (stubs package)

Exact public surface. "Complete" means working and tested in step 0; "stub" means it compiles and does the least
named here.

```csharp
// Scripts/Arms/WeaponDefs.cs (namespace DryRun.Arms)  complete
public enum WeaponId { Replica, Pistol, Revolver, Shotgun, Smg, Rifle, PepperSpray, Cew, ClubHammer }
public enum WeaponClass { Replica, Handgun, Shotgun, Smg, Rifle, LessLethal, Tool }
public enum Concealment { Concealed, Bulky, Bag }
public enum Mount { Muzzle, Optic, UnderRail, SideRail, Magazine, Stock, Barrel, Ammunition }
public enum FireMode { Semi, Auto, Pump, DoubleAction, Stream, Cartridge, Blow }
public enum AmmoKind { Standard, Jhp, Subsonic, Blank, Buckshot, Birdshot, Slug, Breaching, BeanBag }
public enum ModId { ThreadedBarrel, ConvertedBarrel, PistolSuppressor, SmgSuppressor, RifleSuppressor, Compensator,
    RedDot, WeaponLight, Laser, LightLaser, Foregrip, Magazine24, Drum50, Magazine40, Speedloader, SideSaddle,
    FullStockBarrel, ShortBarrel, BrassCatcher, Jhp, Subsonic, Birdshot, Slug, Breaching, BeanBag }

public struct WeaponStats                    // every GDD 15.2 column after the build's modifications
{
    public int slots; public float limb, torso, head; public int pellets; public float range;
    public float roundsPerSecond; public FireMode[] modes; public int magazine;
    public float reloadPartial, reloadEmpty, perShellReload;
    public float decibels, heardRadius, identifiedRadius; public bool suppressed, ejectsCasings;
    public Concealment concealment; public float draw, holster, aimTime;
    public float spreadHip, spreadAimed, pelletCone, recoil, weight, threatRange;
    public int stoppageEvery;                // 0: never (GDD 15.13)
    public AmmoKind ammo; public bool light, laser;
}

public sealed class WeaponDef  { public WeaponId id; public string name; public WeaponClass cls; public Mount[] mounts;
                                 public WeaponStats baseStats; public int price; }
public sealed class ModDef     { public ModId id; public string name; public Mount mount; public WeaponId[] fits;
                                 public int price; public string effect; }   // effect: the GDD 15.5 wording, for the bench
public sealed class WeaponBuild
{
    public WeaponId weapon; public List<ModId> mods = new List<ModId>();
    public string serial;                    // assigned when bought for a run: "<weapon>-<n>"
    public WeaponStats Stats => ModRules.Compute(this);
    public int Price => ModRules.Price(this);
    public WeaponBuild Copy();
}

public static class WeaponCatalog { IReadOnlyList<WeaponDef> All; WeaponDef Get(WeaponId id);
                                    IReadOnlyList<ModDef> Mods; ModDef Get(ModId id); }
public static class ModRules
{
    public static bool Allowed(WeaponId weapon, IReadOnlyList<ModId> mods, out string reason);  // GDD 15.5 illegal table
    public static WeaponStats Compute(WeaponBuild build);                                         // order-independent
    public static int Price(WeaponBuild build);
}

// Scripts/Arms/WeaponRules.cs  complete: every GDD 15 number not in the catalogue
public static class WeaponRules
{
    public static float RadiusFor(float decibels);           // 12 * 2^((L - 105) / 10)
    public const float LevelWide = 60f;                      // radius above this reaches every listener in L1
    public const float CallDelayNight = 40f, CallDelayBurst = 20f, CallDelayDay = 15f; public const int BurstShots = 3;
    public const float BurstWindow = 10f, OpeningReach = 8f;
    public const float RecogniseMeter = 0.4f, RecogniseRange = 15f, CoverAngle = 10f, CoverRange = 10f, LaserCoverRange = 15f;
    public const float ShoutRadius = 8f, StartleSeconds = 1f, ButtonReach = 1.5f, ButtonReflex = 1.5f, PendantReflex = 1f;
    public const float ControlInView = 20f, ControlOutOfView = 6f, CowerSeconds = 30f, WarningShotReach = 10f;
    public const float RestrainSeconds = 4f, TakePendantSeconds = 2f, ManDownSeconds = 45f; public const int Restraints = 6;
    public const float WoundedAt = 1f, DownAt = 3f, CriticalAt = 4f, DeadAt = 6f, CriticalBleedSeconds = 600f;
    public static readonly float[] ArmedStageSeconds = { 0f, 45f, 120f, 300f };
    public const float ParamedicDelay = 60f, ChallengeSeconds = 2f, EngageAngle = 15f, EngageRange = 25f, FacingAngle = 45f;
    public const float PatrolReaction = 0.6f, TeamReaction = 0.35f, PatrolSpread = 1.5f, TeamSpread = 0.6f;
    public const float PairInterval = 0.25f, PairGap = 0.8f, SurrenderHold = 1f, MaskHold = 1.5f;
    public const float ArmedPayout = 0.6f; public const int HeatKilling = 5, HeatKilled = 3;
    public const float IdentifyWindow = 120f, IdentifyRange = 6f;
    public static float StageSeconds(IncidentClass c, int stage, int heat);   // burglary: EscalationRules.StageSeconds
}
```

```csharp
// Scripts/Arms/Ballistics.cs  stub: Fire does one raycast with Sight.Mask, no penetration, and reports it
public enum SurfaceKind { Glass, Plasterboard, TimberDoor, HollowSteel, PlatedSteel, Brick, Concrete, Safe, Furniture, Flesh }
public enum BodyZone { Limb, Torso, Head }
public sealed class SurfaceClass : MonoBehaviour { public SurfaceKind kind; }                 // complete
public readonly struct ShotSpec { public readonly Vector3 origin, direction; public readonly WeaponStats stats;
    public readonly int shotIndex; public readonly UnityEngine.Object shooter; public readonly bool byPlayer; /* ctor */ }
public readonly struct HitRecord { public readonly Vector3 point, normal; public readonly Collider collider;
    public readonly SurfaceKind surface; public readonly Wounds target; public readonly BodyZone zone;
    public readonly float points; public readonly bool passed; /* ctor */ }
public static class Ballistics
{
    public static event Action<ShotSpec, IReadOnlyList<HitRecord>> Fired;
    public static IReadOnlyList<HitRecord> Fire(in ShotSpec spec);
    public static Vector3 SpreadDirection(Vector3 forward, float halfAngleDeg, int shotIndex);   // complete: GDD 15.6 spiral
}

// Scripts/Arms/Wounds.cs  complete (state from points; no behaviour on the owner)
public enum WoundState { Unhurt, Wounded, Down, Critical, Dead }
public enum Armour { None, Soft, Plates }
public sealed class Wounds : MonoBehaviour
{
    public void KnockOut(float seconds);         // Unconscious until WakesAt; a second knock-out adds 1 point
    public bool Unconscious { get; } public float WakesAt { get; } public bool Stirring { get; }   // Stirring: the last 10 s
    public bool Bleeding { get; }                // Wounded or worse by a round or a weapon blow
    public Armour armour;
    public float Points { get; } public WoundState State { get; } public float CriticalSince { get; }
    public float IncapacitatedUntil { get; } public float BlindedUntil { get; }
    public bool Incapacitated { get; } public bool Blinded { get; }
    public void Take(in HitRecord hit);          // armour per GDD 15.7, then thresholds
    public void Incapacitate(float seconds); public void Blind(float seconds);
    public event Action<Wounds> Changed;
    public static IReadOnlyList<Wounds> All { get; }
}

// Scripts/Arms/Gunfire.cs  complete
public readonly struct GunshotEvent { public readonly Vector3 position; public readonly float heardRadius, identifiedRadius;
    public readonly bool outdoors; public readonly UnityEngine.Object shooter; public readonly bool byPlayer; /* ctor */ }
public static class Gunfire
{
    public static event Action<GunshotEvent> Shot;
    // Raises Shot, then Noise.Emit(new NoiseEvent(position, heardRadius, NoiseSource.Gunshot, shooter, byPlayer)).
    public static void Report(in GunshotEvent e);
}
```

```csharp
// Scripts/Heist/Escalation.cs  additions, complete (append only: serialized enum values keep their numbers)
public enum IncidentClass { Burglary, Armed }
// RunOutcome gains Killed, Killing at the end

// Scripts/Heist/RunLedger.cs  complete: what the night did, for outcome and heat (GDD 15.10)
public sealed class RunLedger
{
    public bool weaponRecognised, shotsIdentified, violence, playerWounded, identifiedUnmasked, killing, playerKilled, playerShot;
    public bool hostageTaken, dnaLeft;          // GDD 15.8a, 15.8c
    public int wounded;
    public int HeatModifiers();                  // the 15.10 table, before the cap
    public float PayoutFactor(IncidentClass c);  // 0.6 armed or violence, 0 killing, 1 otherwise
}

// Scripts/Heist/HeistState.cs  additions, complete
public IncidentClass Incident { get; }
public RunLedger Ledger { get; }
public int Payout { get; }                                              // Loot x Ledger.PayoutFactor(Incident)
public event Action<IncidentClass, string> IncidentUpgraded;
public void RaiseAlarm(AlarmKind kind, string reason, Vector3? source, IncidentClass incident);   // old overloads: Burglary
public void UpgradeIncident(IncidentClass incident, string reason);    // raises IncidentUpgraded once per class
public void Kill(string by);                                            // the player died: Killed
public bool Barricade { get; } public float BarricadeSince { get; }     // GDD 15.8a
public void DeclareBarricade(string reason);                            // once; raises IncidentUpgraded(Armed) when not armed yet
public static RunOutcome OutcomeFor(int take, bool alarmed, int policeStage, bool seenByPolice, bool arrested, RunLedger ledger);
// End(): Killed > Killing > the 13.8 rows (Identified when ledger.identifiedUnmasked); heat = 13.8 row + HeatModifiers,
// Killing sets 5; existing OutcomeFor(5 args) = the new one with an empty ledger (every M4 test unchanged)
```

```csharp
// Scripts/Heist/Noise.cs: one line, NoiseSource gains Gunshot at the end
// Scripts/Player/InputFrame.cs  additions; KeyboardMouseInput reads them (UI_STYLE_GUIDE 10)
public bool aim, fire, fireHeld, reload, fireMode, light, command, maskHeld, surrenderHeld, melee;   // melee: F, and fire with nothing in hand
// Tests/PlayMode/Bot.cs: ScriptedInput.Read clears fire, reload, fireMode, light, command (the one-shot fields)

// Scripts/Player/Inventory.cs  additions, complete
public enum CarriedKind { Tool, Weapon, Vest }
public readonly struct Carried { public readonly CarriedKind kind; public readonly ToolDef tool; public readonly WeaponBuild weapon; }
public IReadOnlyList<Carried> Items { get; }        // the slot strip order: tools as before, then weapons, then the vest
public WeaponBuild Selected { get; }               // the weapon the slot keys selected (WeaponHandler draws it); null: none
public bool HasVest { get; } public int RestraintsLeft { get; set; } public bool HasMask { get; set; }
public bool SetCarry(IEnumerable<ToolId> tools, IEnumerable<WeaponBuild> weapons, bool vest);   // slot budget over all
// SetLoadout(tools) = SetCarry(tools, none, false); Equip/ToggleEquip index Items; Equipped stays the tool (null while a weapon is selected)
public static int SlotsUsed(IEnumerable<ToolId> tools, IEnumerable<WeaponBuild> weapons, bool vest);

// Scripts/Heist/Plan.cs  additions, complete
public enum Approach { Night, Day }
public Approach approach; public List<WeaponBuild> weapons = new List<WeaponBuild>(); public bool vest, mask = true, restraints = true;
// PlanRules.Cost adds ModRules.Price per build (+ vest 600); Problems adds "over the slot budget" over all items and
// "illegal build: <reason>"; Copy copies the builds

// Scripts/Core/Session.cs  additions (two fields, cleared by Begin)
public static readonly HashSet<string> HotWeapons;   // serials fired or left in this session (GDD 15.12)
public static bool DayRun;                            // set by Session.Load(Day) when Plan.approach == Day; read by HeistState

// Scripts/Player/PlayerPart.cs order bands: 700-749 arms, 750-799 presentation, 800-849 threat (player side), 850-859 dayrun,
// 860-869 melee, 870-879 bodies, 880-889 hostage
// Scripts/Arms/WeaponRules.cs additions: knock-out times 30/60/90/120 s, stir 10 s, dazed 20 s, blow reaches, carry 1.6 m/s
// and + 2 m, checks 120 s with grace 20 s (alone) and 15 s (net), no-motion 90 + 15 s, barricade 600 s, negotiator 60 and
// 120 s, +120 s per answer x 3, roadblocks 60 s, hostage walk 1.0 m/s, line-of-fire clearance 0.5 m, precision 10 m
// Editor/WeaponPass.cs  empty: public static void Apply(Transform level, List<string> problems) { }
// Editor/JewellerBuilder.cs: one line `WeaponPass.Apply(level, problems);` directly after `ModelPass.Apply(level, problems);`
```

Step 0 test (`ArmsContractTests`): catalogue reproduces every GDD 15.2 and 15.5 row (a table-driven test reading the
expected values from the test); `ModRules.Allowed` rejects each row of the illegal table and accepts its legal twin;
`Compute` is order-independent; `RadiusFor` gives 12, 9.7, 543 and 55 m for 105, 102, 160 and 127 dB; the spread
spiral is deterministic and inside the cone; `Wounds` thresholds and armour; `RunLedger` heat and payout rows;
`HeistState.OutcomeFor` with an empty ledger equals the M4 table for every input of `OutcomeTests`; `Inventory.SetCarry`
rejects 5 slots over tools and weapons together; `PlanRules.Cost` with a build; the builder source contains the hook.
Level rebuilt; full suite green with the same count plus these.

### 8f.3 File ownership (wave 1)

Paths under `Assets/_Project/` unless they start at the repository root. A file not listed is not edited in wave 1
except by the integrator.

| Package | Owns |
| --- | --- |
| stubs | New `Scripts/Arms/WeaponDefs.cs`, `WeaponCatalog.cs`, `ModRules.cs`, `WeaponRules.cs`, `Ballistics.cs` (stub), `Wounds.cs`, `Gunfire.cs`, `Scripts/Heist/RunLedger.cs`, `Editor/WeaponPass.cs`, `Tests/PlayMode/ArmsContractTests.cs`; the additions of 8f.2 in `Heist/Escalation.cs`, `Heist/HeistState.cs`, `Heist/Noise.cs`, `Player/InputFrame.cs`, `Player/Inventory.cs`, `Heist/Plan.cs`, `Core/Session.cs`, `Player/PlayerPart.cs` (comment), `Tests/PlayMode/Bot.cs` (the clear lines), `Editor/JewellerBuilder.cs` (one line) |
| arms | New `Scripts/Arms/WeaponHandler.cs` (`[PlayerPart(700)]`: select, draw, holster, aim, fire, reload, modes, stoppage, recoil, spread, moving modifiers, muzzle position), `Scripts/Arms/Magazine.cs`, `Scripts/Arms/ShotEmitter.cs` (builds `ShotSpec`, calls `Ballistics.Fire` and `Gunfire.Report`, decides `outdoors` from `RoomVolume`); `Scripts/Arms/WeaponCatalog.cs` and `ModRules.cs` for fixes found while playing (reported); `Scripts/Player/FirstPersonController.cs` (only: aimed speed, lowered while sprinting, the long-gun and vest stride noise, read from `WeaponHandler`); new `Tests/PlayMode/ArmsTests.cs`, `Tests/PlayMode/ArmsBot.cs` (wraps `Bot`) |
| ballistics | `Scripts/Arms/Ballistics.cs` (the real body), new `Scripts/Arms/Penetration.cs`, `Scripts/Arms/Evidence.cs` (casing, hole, blood, dropped weapon, CEW tags: `Evidence.kind`, `noticeRange`, `armed`, pooled 64 casings and 128 decals), `Scripts/Arms/GlassDamage.cs` (holes and crazed discs on `GlassPane`), `Scripts/Arms/Wounds.cs` (bleed drops, critical timer); `Scripts/Heist/GlassPane.cs` (hole API, the three-hit push), `Scripts/Heist/Sight.cs` (one rule: a line through a pane inside a crazed disc is blocked), `Scripts/Heist/SecurityCamera.cs` (destroyed by a hit: video loss), `Scripts/Heist/Sensor.cs` (tamper on a hit); new `Tests/PlayMode/BallisticsTests.cs`, `WoundTests.cs` |
| level | `Editor/WeaponPass.cs` (surface classes per GDD 15.6, hold-up buttons, the lone-worker card as an intel subject, `PolicePost.cover`, the 3A post, day stock pickups under a day-run group), `Scripts/Level/PolicePost.cs` (fields `cover`, `armedOnly`), `Editor/EncounterAudit.cs` (a WEAPONS section: every collider in the level has a `SurfaceClass`; every post has a cover point on the NavMesh within 3 m), `docs/LEVEL_JEWELLER.md`; new `Tests/PlayMode/WeaponPassTests.cs` |
| threat | New `Scripts/Arms/Compliance.cs` (per person: recognised, covered, control, prone, restrained, fleeing, the role table of GDD 15.8), `Scripts/Arms/ThreatEmitter.cs` (`[PlayerPart(800)]`: covering, command, restrain, take pendant, mask, prompts `Threat.Prompt`), `Scripts/Arms/HoldUpButton.cs` (day buttons on `PanicButton`), `Scripts/Arms/ManDown.cs`; `Scripts/Heist/Guard.cs` (states Comply, Flee, Restrained, Incapacitated, Down; flight through exterior doors), `Scripts/Heist/Civilian.cs` (the same for day people; the bang-heard look), `Scripts/Heist/WorldState.cs` (armed evidence), `Scripts/Heist/PanicButton.cs` (the incident class); new `Tests/PlayMode/ThreatTests.cs`, `ComplianceTests.cs` |
| police (cont.) | see below; also extracts the engage logic into `Scripts/Arms/ArmedResponder.cs` (target test, line-of-fire clearance of 0.5 m to every other person, pairs, reaction, spread) so L2 and L3 armed guards reuse it |
| police | `Scripts/Heist/PoliceResponse.cs` (stage table by class, upgrade rules, paramedics), `Scripts/Heist/PoliceOfficer.cs` (Contain, Challenge, Engage, armed arrest; fires through `Ballistics.Fire` with `WeaponRules` spread and reaction), new `Scripts/Heist/ArmedTeam.cs` (3A, the distraction device), new `Scripts/Arms/PlayerWounds.cs` (`[PlayerPart(720)]`: the player's Wounds effects, Down and Dead to `HeistState`), new `Scripts/Arms/Surrender.cs`; new `Tests/PlayMode/ArmedPoliceTests.cs` (the W7 ROE cases), `IncidentTests.cs` |

| Wave 2 package | Owns |
| --- | --- |
| melee | New `Scripts/Arms/MeleeEmitter.cs` (`[PlayerPart(860)]`: blows, reach, the unaware test, catch), `Scripts/Arms/KnockOut.cs` (wake, stir, waking reactions by restraint and gag); `Scripts/Heist/Guard.cs`, `Scripts/Heist/Civilian.cs` (state Unconscious and the waking rows); new `Tests/PlayMode/MeleeTests.cs` |
| bodies | New `Scripts/Arms/Carry.cs` (`[PlayerPart(870)]`), `Scripts/Arms/Blood.cs` (spatter, pool growth, trails, smears, footprints, bloodied player, DNA in the ledger; on `Evidence` pools); `Scripts/Heist/HidingSpot.cs` (an occupant person: concealment and checks as for the player); `Scripts/Arms/Evidence.cs` (blood kinds); new `Tests/PlayMode/BodyTests.cs`, `BloodTests.cs` |
| hostage | New `Scripts/Arms/Hostage.cs` (`[PlayerPart(880)]`: take, hold, secure, release, the held transform), `Scripts/Heist/Barricade.cs` (declaration, negotiator calls on the shop phone, roadblocks, deliberate entry); `Scripts/Arms/Compliance.cs` (the hostage states); `Scripts/Heist/PoliceResponse.cs`, `PoliceOfficer.cs`, `ArmedTeam.cs` (containment, follow at 5 m, the precision rule); `Scripts/Heist/Getaway.cs` (refuses a hostage, roadblock arrest); new `Tests/PlayMode/HostageTests.cs` |

### 8f.4 Hot files

| File | Who edits it in M12 | How the others hook in |
| --- | --- | --- |
| `Scripts/Heist/HeistState.cs`, `Escalation.cs`, `Core/Session.cs` | stubs only (8f.2), then dayrun (wave 2: the day-run mode) | `UpgradeIncident`, `RaiseAlarm(..., IncidentClass)`, `Ledger` fields set by the package that knows the fact |
| `Scripts/Player/InputFrame.cs`, `Inventory.cs`, `Tests/PlayMode/Bot.cs` | stubs | Read only; packages wrap `Bot` (`ArmsBot`) |
| `Scripts/Heist/Guard.cs`, `Civilian.cs` | threat (wave 1), then melee (wave 2) | Police reads `Compliance` and `Wounds`; bodies and hostage read `Wounds` and `Compliance`; never edit the guard |
| `Scripts/Arms/Compliance.cs` | threat (wave 1), then hostage (wave 2) | `Compliance.Changed` |
| `Scripts/Heist/HidingSpot.cs` | bodies (wave 2) | `HidingSpot.Occupant` |
| `Scripts/Heist/PoliceOfficer.cs`, `PoliceResponse.cs` | police (wave 1), then hostage (wave 2) | Threat raises the class, hostage the barricade, through `HeistState`; nobody calls the police directly |
| `Scripts/Heist/Sight.cs`, `GlassPane.cs` | ballistics (one rule each) | `GlassDamage.Blocks(point)` |
| `Editor/JewellerBuilder.cs` | stubs (one line) | level through `WeaponPass.Apply` |
| `Scripts/Player/FirstPersonController.cs` | arms (three modifiers) | `WeaponHandler` exposes `SpeedMultiplier`, `StrideNoiseBonus`, `Lowered` |
| `Scripts/Heist/Noise.cs` | stubs (one enum value) | `Gunfire.Report` |

### 8f.5 Interfaces to the existing systems

| Existing system | Changes | Through | Stays untouched |
| --- | --- | --- | --- |
| Noise (GDD 5) | `NoiseSource.Gunshot`; guards hear gunfire as any noise of its radius | `Gunfire.Report` calls `Noise.Emit` | `Noise.Emitted`, every existing radius |
| Perception (`Sight`) | Crazed discs block a line through a pane; a lit weapon light scales range and time for its watcher | `GlassDamage.Blocks`; `WeaponHandler.LightOn` read by `Sight.Advance` callers | Cone, ranges, `Sight.Advance` curve |
| Alert ladder, alarm (13.1 to 13.3) | Incident class; new silent and loud sources | `HeistState.RaiseAlarm(kind, reason, source, class)` | The panel, zones, lockdown, maglocks, grilles |
| Guard (13.6) | Five states; flight; armed evidence | `Compliance` on the guard | Patrol, Investigate, Search, Respond, Chase, RestorePower, Post for an unarmed night |
| Civilians, Recon (12) | Reactions; printing; the bang-heard look; drawing turns a visit into a day run | `Compliance`; `Recon.Report` unchanged for zones | Zones, the warning rule, tailgating |
| Police (13.5) | Armed postures, stage table, 3A | `PoliceResponse` table by class | Posts, sweeps, the burglary times |
| Outcome and heat (13.8) | Ledger, modifiers, Killed, Killing, payout factor | `RunLedger` | Every 13.8 row with an empty ledger |
| Loadout and tools (8) | Shared slots, `Items` | `Inventory.SetCarry` | Tool times, noise, `ToolCatalog` |
| Interaction | E on a person (restrain, pendant) | People carry an `IHoldInteractable` from threat | `Interactor` |
| Intel, plan board (M3) | Hold-up button, lone-worker card, keys on the wrist, day stock records; approach and builds in `Plan` | `IntelKind` additions (HoldUpButton, Notice), `Plan` fields | `PlanBoardModel` API |
| Day phase (12) | The day run | `Session.DayRun`, dayrun package (wave 2) | The recon visit for an unarmed player |
| Tutorial | TUTORIAL_L1 10 | Rules appended to `HintTable.L1()` | Every existing rule (T1 to T8) |
| Route solver (M4.13) | A Force (weapon) method for timber doors and people | qa package | Classes per target |
| Hiding (13.7) | A spot holds a person put there; checks find him | `HidingSpot.Occupant` (bodies) | The player's concealment rule |
| Guard round (13.6) | Checks every 120 s answered by a free, conscious guard without stopping | `GuardChecks` (threat) | Laps, dwell, route A timing |
| Getaway (13.8) | Refuses a hostage; roadblock arrest after the barricade | hostage | Drive-off rules otherwise |
| Armed guards (L2, L3) | Built in M7 and M8 on `ArmedResponder` | police extracts it in M12 | |

### 8f.6 Test suites per package

| Package | Suite | Key cases (each with the mutation it must catch) |
| --- | --- | --- |
| stubs | `ArmsContractTests` | 8f.2 |
| arms | `ArmsTests` | Draw times per carry; aim time; magazine and reload partial or empty; semi and auto rates at 50 fps; spread within the cone and the spiral order; recoil recovery; no fire while sprinting, hiding or holding E; converted replica stoppage on shot 6; slot strip with weapons; one shot emits `Gunfire.Shot` with the build's radii (subsonic suppressed 55/6) |
| ballistics | `BallisticsTests`, `WoundTests` | Every row of the 15.6 surface table on a test wall; 2-layer limit and the point loss; crazed disc blocks `Sight` only inside it; three hits and a push; camera video loss after 5 s with the panel powered, none without; tamper loud; breaching opens a timber door, not a steel one; wounds thresholds, armour, critical death at 600 s; casings pooled |
| level | `WeaponPassTests` | Every collider classified; the four L1 classes where 15.6 says; buttons and card placed and observable; day stock only in a day run; every post has a cover point; rebuild fingerprint unchanged for the night (NavMesh, guard laps) |
| threat | `ThreatTests`, `ComplianceTests` | Recognition needs meter 0.4 and a drawn weapon (holstered: none); cover cone 10 deg and 10 m (laser 15); shout reaches 8 m with occlusion; control times 20 s and 6 s; each role row of 15.8; staff press only when uncovered and unobserved; guard flees through the front door and trips Z1; man-down at 45 s, not when seated; pendant taken: no report; spray, CEW, bean bag effects; armed evidence makes the guard flee |
| melee | `MeleeTests` | Each blow from behind unaware: knocked out for its time, the stir 10 s before; face to face: never (the 12 W15 cases); the second fist within 3 s; catch silences the fall; blows on a down person add up to Dead; waking free, tied, tied and gagged; the face remembered only if seen unmasked |
| bodies | `BodyTests`, `BloodTests` | Lift 2 s, carry speed and noise, put down silent, one per spot, a hidden person found only at 1.0 m or by a check; seen lying at once by a guard, staff, an officer and a monitored camera; spatter sizes, pool growth, trail spacing, footprints out of a pool, the bloodied player recognised at 6 m, DNA heat |
| hostage | `HostageTests` | One-hand weapons only; walk 1.0 m/s; officers never fire with the hostage within 0.5 m of the line; the 10 m precision rule; declaration triggers; no entry until harm (entry within 10 s, W12), release or 600 s; negotiator times and +120 s three times; roadblocks at 60 s; the van refuses; W11 strategies |
| threat (checks) | `ThreatTests` additions | Checks at 120, 240 s answered by the guard with no change to his lap; a knocked-out guard: alarm at check + 20 s; the pendant answered by the player; man-down 45 s; no-motion 105 s; on a three-guard net the nearest is sent after 15 + 30 s and the alarm follows within 60 s |
| police | `ArmedPoliceTests`, `IncidentTests` | 15.9 example table within 1 s; upgrade rules; contain does not enter before 3A; challenge then 2 s; the 12 ROE cases (W7); surrender; player Down to Arrested (shot), Dead to Killed; Killing pays 0 and sets heat 5; paramedics time |

### 8f.7 Merge order

| # | Merge | Then |
| ---: | --- | --- |
| 0 | stubs | Full suite green; start wave 1 |
| 1 | level | Rebuild the level (surfaces exist for the others); full suite; fingerprint |
| 2 | ballistics | Real `Fire`; full suite |
| 3 | arms | Fires through the real ballistics; full suite |
| 4 | threat | People react to recognised weapons and shots; full suite; `PreparedRunTests` (route A unchanged) |
| 5 | police | Armed class end to end; full suite; route A, blind runs and recovery probes unchanged without a weapon |
| 6 | merge `feature/M6-slice` in, then wave 2 in this order: melee, bodies, hostage, ui, presentation, dayrun | M6.13 integrates steps 1 to 5 into the slice after bodies |
| 7 | tutorial, qa | Gates |

After every merge: rebuild, full suite on `feature/M12-arms`, fix before the next (lesson 13). Without a weapon in the
loadout every M4 and M6 measurement must reproduce exactly (route A, blind runs, recovery probes, guided tutorial).

### 8f.8 Measured at the M12 gate

| Measure | From | Gate |
| --- | --- | --- |
| W1 to W10 | GDD 15.17 | Every row passes; results written into GDD 15.17 as 13.14 was |
| Regression | Full suite | Green; the M4 and M6 measurements unchanged without weapons |
| Determinism | Two runs of W3, W4, W5 | Identical event times |
| Performance | W10 through the perf capture (8e.8) | TDD 7 budgets |
| Honesty | Slice report | Every weapon model tagged `final` or `in-repo placeholder`; viewmodel without arms stated; animation not done |

### 8f.9 Cost

| Part | Ideal days | Why it costs |
| --- | ---: | --- |
| People under a gun with checks (threat) | 2.5 | Six roles, control timers, two guards, flight through alarmed doors, the pendant's alarms and the check net |
| Armed police (police) | 2.5 | Combat AI: cover, challenge, engage, a four-man entry, ROE that must never misfire on an unarmed player |
| Hostages (hostage) | 1.75 | The held person, the line-of-fire shield, the barricade timeline, negotiator, roadblocks |
| Melee and knock-outs | 1.25 | Blows, the unaware test, the waking clock and its reactions |
| Bodies and blood | 1.5 | Carry and hide (0.75); blood decals, growth, trails, footprints (0.75) |
| First-person and NPC animation (parked) | 3.0 | Arms rig, every weapon's set, takedowns, carrying, hostage holds; waits for the characters |
| Everything else | 15.75 | M12 tickets in `Tools/roadmap/plan.py` |
| Total M12 | 28.25 | Was 19.75 with 16 tickets; now 22 tickets. Plus M6.13 (0.75), M5.08 (0.5), M7.10 (0.75), M8.09 (0.5) |

### 8f.10 Integration risks

| Risk | Where | Mitigation |
| --- | --- | --- |
| A weapon becomes the easy way (GDD 15.17 risk row) | threat, police | W1 measured live by qa; the knobs listed there |
| ROE shoots an unarmed player in some edge case | police | 12-case suite; a log line for every officer shot with its reason |
| Guard flight through a door breaks 13.13 #16 tests | threat | The rule is scoped to flight from a weapon; `PreparedRunTests` and the #148 lap tests after merge 4 |
| The day run in `HeistState` by day breaks recon tests | dayrun | `Session.DayRun` false keeps every day test as it is |
| Surface tagging changes colliders | level | Tags are components only; the fingerprint test |
| Casings and decals cost frames | ballistics | Pools (64, 128); W10 |
| Viewmodel camera clips into walls | presentation | A second camera for the viewmodel (URP camera stack), or a pull-back on a short spherecast |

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
| Viewmodel without arms; weapon motion by code | M12 | First-person animation (M12.12) with the arms rig |
| Weapon spread is a fixed spiral | M12 | M9 seeds rotate it |
