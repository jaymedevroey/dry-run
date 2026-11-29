# CLAUDE.md: Dry Run

Read this before changing anything. It is written for AI assistants and for Jayme.

Starting cold, also from a schedule: read `tasks/HANDOFF.md` first. Its section 1 says how to tell whether another
session is already working; if one is, stop.

## Project

Dry Run (working title) is a serious, first-person, single-player heist game. You case a building,
make your own plan, and execute it. Nothing is scripted: the level is a set of consistent systems
(guards, cameras, locks, power, noise) and any plan that respects those systems is valid.

Tone: grounded and tense, not goofy. One contained building per mission, never an open world.

## Language

**Everything in this repository is English**: code, identifiers, comments, UI text, commit messages,
docs and task files. No Dutch anywhere, even though conversations with Jayme are in Dutch.

## Stack

- Unity **6000.4.8f1** (URP 17.4). Do not use another version.
- Input System 1.19 (read directly from `Keyboard.current` / `Mouse.current`, by physical key position)
- Unity Test Framework (PlayMode tests)
- No networking. Co-op may come later; do not design for it yet.

## Layout

- `Assets/_Project/Scripts/` runtime code, assembly `DryRun`
  - `Core/` `IInteractable`, `IHoldInteractable`, `Session` (phase, plan, intel, heat: what survives a scene load)
  - `Player/` `FirstPersonController`, `Interactor`, `InputFrame` (input abstraction), `Inventory`, `Observer`
    (scouting), `PlayerFactory`
  - `Level/` `Door`, `TraversalLink` + `TraversalEnd`, `RoomVolume`, `RoomGraph`, `EntryPoint`, `GetawaySpot`,
    `PolicePost`, `PhaseGroup` + `PhaseLighting` (day and night), `NavMeshHolder`
  - `Heist/` the mission systems: `HeistState` (phase, alarm, alert ladder, outcome), `Escalation` (every tuning
    constant: `EscalationRules`), `Guard`, `Civilian`, `SecurityCamera`, `Sight`, `Noise`, `AlarmPanel` + `Sensor` +
    `Keypad`, `Lock`, `Maglock`, `Shutter`, `Safe`, `Loot`, `Tools`, `HidingSpot`, `PoliceResponse` + `PoliceOfficer`,
    `Recon`, `Intel` + `IntelSubject` + `IntelPlacement`, `Plan`, `EscapeAudit`
  - `UI/` placeholder IMGUI: `Hud`, `LoadoutScreen`, `PlanBoard` (+ `PlanBoardModel`, `BoardDraw`)
- `Assets/_Project/Editor/` editor tools, run by `JewellerBuilder.Build` in this order: `JewellerBuilder` (level data
  + generator, on `LevelKit`), `SecurityPass` (alarm, sensors, displays), `EscapePass` (hiding spots, police posts),
  `IntelPass` (intel subjects), then the audits `EncounterAudit` (guard route, coverage, cover, escape) and
  `RouteSolver` (ways to every loot target). Also `LevelSnapshot`, `PlayLauncher`, `BuildScript`
- `Assets/_Project/Tests/PlayMode/` tests, including `Bot`, which plays through real input
- `docs/` `GDD.md` design, `TDD.md` technology, `LEVEL_JEWELLER.md` L1, `ROADMAP.md` generated plan and status board
- `tasks/HANDOFF.md` live state for a cold start. `tasks/todo.md` plan, progress and reviews. `tasks/lessons.md`
  rules learned from corrections.

## Working agreement

Operate as a professional game developer for the whole project: industry process, terminology and
tools (production milestones and gates, GDD and TDD, ticketed features with acceptance criteria,
paper design before blockout, metrics, budgets, profiling, CI, tagged builds). Do not simplify
plans, explanations or deliverables to make them easier for Jayme. More detail means denser
structure (tables, figures, tickets), not more prose.

## Plan

`docs/ROADMAP.md` is the production plan: the milestones, each a set of feature tickets with acceptance criteria
and an exit criterion. It is generated, and so is the status block at the top of `README.md` (status figure, latest
build, current milestone, pillars): edit `Tools/roadmap/plan.py`, run `python Tools/roadmap/build.py`. Never edit
either by hand. Design lives in `docs/GDD.md`, technology in `docs/TDD.md`.

- Work ticket by ticket on `feature/<id>-<slug>` branches, merged by pull request.
- A milestone closes on a tagged gate build signed off by Jayme, not on merged code.
- Jayme steers by id (`build M1`, `M2.03: ...`, `gate M1: ...`).
- `README.md` and `docs/ROADMAP.md` on `main` are the live status board: the README is the short public page, the
  roadmap holds the tables. Regenerate and push both at every state change: a milestone starting, a work package
  merging, a gate build, a gate result, a plan change. Never leave them stale. Keep the README short: the hand-written
  parts are the pitch, the state-of-the-build line, build and run, documents and licence.

## Rules

1. **Scenes are generated.** `Jeweller.unity` is written by `Dry Run > Rebuild Jeweller`. Change the
   layout data in `JewellerBuilder`, never the scene, or the next rebuild erases your work.
2. **Systems over scripts.** Never hard-code a solution to a heist. Add a rule that always holds and
   let plans emerge from it.
3. **Input goes through `IInputSource`.** Tests drive the game with `ScriptedInput`, so anything a
   player can do must be reachable through an `InputFrame`.
4. **Every gameplay rule gets a PlayMode test** where possible, played by the `Bot` through real input.
5. **Be honest about quality.** Greybox is greybox. Never present placeholders as finished.
6. Minimal, targeted changes. No refactors or extra features beyond the request.
7. Commit before and after each AI session. No secrets in the repo.

## Commands (Windows, Unity editor closed)

```powershell
# Always through Tools\ci\unity.ps1: it runs the batch-mode editor on a hidden desktop. Started directly, the editor
# takes the foreground when it enters play mode and throws Jayme out of whatever he is doing (measured 25-11-2026).
$unity = "powershell -NoProfile -ExecutionPolicy Bypass -File Tools\ci\unity.ps1 -Arguments"
# Rebuild the level from layout data (also bakes the NavMesh and writes Builds/audit.txt, encounter.txt, routes.txt)
iex "$unity '-quit -executeMethod DryRun.EditorTools.JewellerBuilder.Build -logFile build.log'"
# Floor plans and eye-level views to Builds/Snapshots
iex "$unity '-quit -executeMethod DryRun.EditorTools.LevelSnapshot.Capture -logFile snap.log'"
# PlayMode tests
iex "$unity '-runTests -testPlatform PlayMode -testResults results.xml -logFile test.log'"
```

Unity cannot open a project twice, so close the editor before running batch mode.
