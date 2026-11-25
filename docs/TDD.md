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
| Guards and cameras treat glass as a wall; the scouting player sees through it | M3 | M4 security pass |
| Plan board and day HUD driven by tests and captures only, never by a real mouse | M3 | Eyes-on at the M3 gate |
| A customer skips a stop when his shortest path crosses a locked door, even with a detour | M3 | Doors as NavMesh links (M4 search) |
| Camera sweep phase reads the global clock | M1 | Seeded phase with M9 replay seeds |
| Light leaks through door-leaf gaps | M1 | M6 art (frames, rebates) |
| HUD seen only through `-smoke` captures of a built player | M1 | Eyes-on at the gate reviews |
