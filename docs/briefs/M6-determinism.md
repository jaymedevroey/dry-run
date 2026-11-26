# M6 brief: the level rebuild must be reproducible (integration defect, found in wave 1)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Contract: `docs/TDD.md` 8e. Lessons 7, 12 and 13 apply.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-determinism`, `feature/M6-determinism`, from `feature/M6-slice` (stubs and ui merged); PR target `feature/M6-slice` |
| Tickets | Integration defect under M6.11 (#79). Refs #148 |
| Owns | The root cause, wherever it is, with the smallest fix, each file reported. Expected places: `Editor/JewellerBuilder.cs` (not its lighting region: the lighting package is changing `BuildLighting`, the colour constants and `DayLights` in an open PR), `Level/NavMeshHolder.cs`, `Heist/AgentWalker.cs`, `Heist/Guard.cs`, `Tests/PlayMode/PreparedPlayer.cs`, `PreparedModels.cs`, `PlayerSenses.cs`, `PreparedRunTests.cs`, `BlindRunTests.cs`, `RecoveryTests.cs`, `EscapingPlayer.cs`. New `Tests/PlayMode/DeterminismTests.cs` and, if useful, an editor check in a new file |
| Not yours | `Editor/LevelKit.cs`, `Editor/ArtPass.cs`, `Editor/LightingPass.cs`, `Scripts/UI/**`, `Tests/PlayMode/Bot.cs` (report a needed change instead; if the cause is in `Bot.cs`, make the smallest fix and report it) |

## THE DEFECT

The same code gives a green or a red suite depending on the level rebuild. Measured on 26-11-2026 by four wave 1
packages and by the integrator:

- After some runs of `JewellerBuilder.Build`, `PreparedRunTests.Route_A_From_The_Day_Visit_To_A_Clean_Getaway_With_Everything_Live`
  and `Mutation_A_Shorter_Dwell_Closes_The_Windows_And_The_Run_Fails` fail with
  `Bot stuck at (6.75, 0.03, 8.33) in Workshop, heading for (5.15, 0.00, 8.45) (target (4.40, 0.00, 8.75))`, and
  sometimes `Stockroom_Forced_Lockdown_Break_Glass_Out` ends in an arrest. After another rebuild of the same code
  they pass. Rates seen: 1 of 4 rebuilds red with the original builder, 4 of 7 with more scene objects.
- Two builds of the same code gave scene files that differ only in fileIDs, so something at runtime depends on
  object or load order (candidates: the NavMesh bake input order or its result, `FindObjectsByType` order, physics
  overlap order, the order components wake in), or the bake itself is not reproducible.
- Measured in one worktree: the guard's lap was 45.84 s on a passing scene and 45.76 s on a failing one, and the
  corridor camera meter reached 1.0 on the office hop. The margins of the prepared route are thin (GDD 13.14).
- Separate bug in `PreparedRunTests`: the dwell mutation removes its `sceneLoaded` handler in a `finally` that does
  not run when the test fails inside the coroutine, so the 2 s dwell leaks into the next test (it measured a 2.38 s
  dwell in Route A). A test sets and restores its own state (lesson 12).

## WHAT TO DO

1. Reproduce: rebuild and run the three tests several times, keep each scene and its NavMesh data aside in your
   own `Builds\` folder, and find what differs between a passing and a failing build (NavMesh triangulation and
   area near the Workshop door at (5.15, 8.45), the guard's route timing, object order). Measure, do not guess
   (lesson 7).
2. Fix the cause so that two rebuilds of the same code give the same play: the same NavMesh, the same guard lap to
   the frame, the same bot run. Where order matters, make it explicit (sort by a stable key such as the hierarchy
   path) instead of depending on engine order. If the bake cannot be made bit-identical, make play independent of
   the difference (for example a bot stuck on a door jamb is a steering defect, and a route with no margin is a
   route defect) and say which of the two you did. Do not widen a gameplay rule to hide it: GDD 13 stands, the
   blind cap and every gate stay as they are.
3. `DeterminismTests` (or an editor check that fails the build), able to fail: the level built twice gives the same
   NavMesh (vertex and triangle counts and a hash of rounded positions) and the same guard lap; plus the guard's lap
   and dwell measured in a night with nobody in the building are equal across two loads in one run.
4. Fix the `finally` leak, and look for the same pattern in the other suites that hook `sceneLoaded`.
5. Proof: at least eight consecutive rebuild-and-full-suite cycles green in your worktree, with the per-cycle
   counts and the guard lap of each in the report. The baseline on this branch is 330 tests.

## FINISH

Playbook steps. Do not commit the scene or generated assets. Commit and push work in progress. Keep
`C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh as `<ISO time> agent m6-determinism: <what>`.

## REPORT

Playbook format, plus: the root cause with the measurement that shows it; the fix, file by file; the eight cycles;
what is still order- or bake-dependent; whether the tutorial's guided loop (`TutorialTests`, in open PR #157, which
reuses `PreparedPlayer` waypoints) needs anything from this fix.

## STATE ON 26-11-2026 12:05 (second agent on this worktree; the first one's session ended at 09:59)

The first agent's work is committed as `16e5fd7` (work in progress, not green) and its measurements are in
`Builds\det` (`r-summary.txt`, `e-summary.txt`, `f-summary.txt`, `cycle.ps1`, per-cycle scenes, logs and results).
Keep what holds, check it before building on it (lesson 7):

- 22 rebuild cycles of the five `PreparedRunTests`. The NavMesh asset has the same hash on every rebuild, so the
  bake is reproducible and the defect is runtime order.
- Unordered (r1 to r14): 11 green, 3 red. Each line gives the dwell mutation's lap first, then Route A's. Green:
  39.80 to 39.94 s and 45.80 to 45.94 s. Red: 39.76 s, and Route A then ran with the leaked 2.38 s dwell. The
  guard's lap moves by frames with the scene's file ids, and the prepared route passes at 45.80 s and fails at
  45.76 s (e1 to e5 below): it has no margin.
- With `[DefaultExecutionOrder(50)]` on `Door` and `(-50)` on `FirstPersonController` (e1 to e5): the lap is 45.76 s
  on every rebuild and Route A fails on every rebuild at the same place. So the order is now explicit and the result
  is reproducible, but the route was tuned on the other laps.
- The `LateGrace` change in `PreparedPlayer.Night` (f1 to f3) moves the failure to
  `Bot stuck at (10.68, 0.03, 9.63) in Side Passage, heading for (10.85, 0.00, 7.00)`. Not analysed. `diag.py` holds
  the diagnostic notes it was about to add. Whether a late-arrival grace is the right fix or hides a route with no
  margin is yours to judge: the prepared player should plan from the lap it measures, not from a lap it was tuned on.
- `PreparedRunTests.TearDown` now removes the dwell mutation's `sceneLoaded` hook (done, check the other suites).

The branch now holds `feature/M6-slice` at `ff286fd`: materials (PR #156) and lighting (PR #158) are merged, the
baseline is 351 tests, and the first rebuild in this worktree bakes the lighting (about 16 s more). Three tests fail
on that base for another reason and are being fixed by another agent in `m6-lighting` (do not touch them or their
files): `LightingTests.Exposure_Is_Keyed_Per_Phase`, `MaterialTests.Art_Materials_Are_Srp_Batcher_Compatible`,
`MaterialTests.No_Greybox_Material_In_Shot`. A proof cycle is green when everything else passes; list those three
separately. Audio (#153), feedback (#154) and tutorial (#157) are not merged yet; the integrator merges them after
your fix, so say what the tutorial's `GuidedBot` and `TutorialTests` (branch `origin/feature/M6-tutorial`, read
only) will need from it.