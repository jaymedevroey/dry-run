# CLAUDE.md: Dry Run

Read this before changing anything. It is written for AI assistants and for Jayme.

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
  - `Core/` shared interfaces (`IInteractable`)
  - `Player/` `FirstPersonController`, `Interactor`, `InputFrame` (input abstraction), `PlayerFactory`
  - `Level/` `Door`, `TraversalLink` + `TraversalEnd`, `RoomVolume`, `NavMeshHolder`
  - `UI/` `Hud` (placeholder IMGUI overlay)
- `Assets/_Project/Editor/` editor tools: `JewellerBuilder` (level data + generator), `LevelKit`, `LevelSnapshot`
- `Assets/_Project/Tests/PlayMode/` tests, including `Bot`, which plays through real input
- `tasks/todo.md` plan, progress and reviews. `tasks/lessons.md` rules learned from corrections.

## Plan

The roadmap in `README.md` is the plan for the whole game: phases P0 to P11, each ending in a test
gate that Jayme plays. Build one phase at a time, and do not start the next until Jayme has passed
the gate. The roadmap section is generated: edit `Tools/roadmap/phases.py`, run
`python Tools/roadmap/build.py`. Jayme wants the whole plan visible on the repository front page.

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
$u = "C:\Program Files\Unity\Hub\Editor\6000.4.8f1\Editor\Unity.exe"
# Rebuild the level from layout data (also bakes the NavMesh and writes Builds/audit.txt)
& $u -batchmode -quit -projectPath . -executeMethod DryRun.EditorTools.JewellerBuilder.Build -logFile build.log
# Floor plans and eye-level views to Builds/Snapshots
& $u -batchmode -quit -projectPath . -executeMethod DryRun.EditorTools.LevelSnapshot.Capture -logFile snap.log
# PlayMode tests
& $u -batchmode -projectPath . -runTests -testPlatform PlayMode -testResults results.xml -logFile test.log
```

Unity cannot open a project twice, so close the editor before running batch mode.
