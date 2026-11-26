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

| Budget | Target |
| --- | --- |
| Frame | 16.6 ms at 1080p on min spec |
| Main thread, render thread | <= 8 ms, <= 6 ms |
| Draw calls, triangles | <= 1500 (SRP batcher), <= 1.5 M |
| Shadow-casting lights in view | <= 6 |
| Memory | <= 4 GB |
| Level load | <= 10 s |
| Min spec (proposal) | GTX 1060 6 GB, i5-8400, 8 GB RAM |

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
| `HeistState` additions | `Heist/HeistState.cs` | `RaiseAlarm(kind, reason, source)` (old overload = Loud); `Kind`, `AlarmSource`; `AlarmRaised`, `PowerChanged`, `RunEnded` events; `SetLockdown`/`LockdownEngaged`; `Arrest(by)`; `Alert`, `Result` (stubs); `policeSeconds`/`PoliceTimer` forward to `PoliceResponse` | Events, forwarding complete; `Alert`, `Result` stubs |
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

## 9. Tooling

Unity Profiler, Frame Debugger, Memory Profiler, Rendering Debugger, Test Runner, GameCI, `gh`, Git LFS, `Tools/roadmap` (plan generator), `Builds/compile-check.ps1` (Roslyn compile without editor licence).

## 10. Technical debt

| Item | Since | Pay down |
| --- | --- | --- |
| IMGUI HUD | M0 | M6 UI |
| Traversal is a scripted path, not locomotion | M0 | M6 animation |
| Open door leaf is a trigger (walk-through) | M0 | Revisit with character animation |
| Lids and grates cannot be closed | M0 | M2 world-state |
| Ground slab underside shows room floor colour | M0 | M6 art |
| Guards and cameras treat glass as a wall; the scouting player sees through it | M3 | M4.15 (guards package) |
| Plan board and day HUD driven by tests and captures only, never by a real mouse | M3 | Eyes-on at the M3 gate |
| A customer skips a stop when his shortest path crosses a locked door, even with a detour | M3 | Doors as NavMesh links (M4 search) |
| Camera sweep phase reads the global clock | M1 | Seeded phase with M9 replay seeds |
| Guard chase reads the player position every repath, seen or not | M1 | M4.02 (guards package) |
| `policeSeconds` and `PoliceTimer` forward to `PoliceResponse` for old tests | M4 contract | M4 qa wave |
| Light leaks through door-leaf gaps | M1 | M6 art (frames, rebates) |
| HUD seen only through `-smoke` captures of a built player | M1 | Eyes-on at the gate reviews |
