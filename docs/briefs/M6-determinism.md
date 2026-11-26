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

## RESULT (third agent on this worktree, 26-11-2026 13:15)

Done on `feature/M6-determinism`. Measurements in `Builds\det2` (`b-summary.txt` baseline, `p-summary.txt` route
iterations, `x-summary.txt` the order experiment, `c-summary.txt` the proof cycles, `cycle2.ps1`, `table.py`, `legs.py`).

### Root cause, measured

1. Runtime order (fixed by the second agent, kept): with `Door` and `FirstPersonController` left to the engine's order,
   the guard's lap followed the scene's file ids (45.76 to 45.94 s over r1 to r14). The NavMesh asset had the same hash
   on every rebuild. Proof that the order still matters without the fix: with both `[DefaultExecutionOrder]` attributes
   removed (x1, no other change), `DeterminismTests.The_Guards_Round_Does_Not_Depend_On_The_Order_The_Doors_And_The_Guard_Wake_In`
   fails: with the doors woken before him the guard arrives at his first rota point of the count at 34.34 s instead
   of 34.26 s (four frames). With the attributes it passes in every cycle. In the same run, without the attributes,
   the six `PreparedRunTests` passed on that scene's order (one scene, not a proof of anything more).
2. The prepared route had no margin, in two places, so the lap it was tuned on decided green or red:
   - The workshop wait before the cash box was a moment (`Patrol.Next(Now, staffInto + 0.3)`), and the walk from the
     stockroom ended 0.01 s before it at a 45.80 s lap (r1: "waiting 0.01 s") and a few frames after it at 45.76 s, so
     he waited a whole lap in the workshop, on the guard's round (`Bot stuck at (6.75, 0.03, 8.33) in Workshop`).
   - The hop planner under-counted the time of each act at a stop on foot (StepTo's 0.3 s settle standing up and the
     leaf's swing: measured 0.30 and 0.39 s per act over the plan) and started every hop's meter at 0, ignoring the HUD
     meter. At 45.76 s it chose an on-foot hop into the office that it expected at 0.35 and the corridor camera reached
     1.00 at t=181.1 (b1): a silent alarm, police 60 s later in the side passage, and the bot stuck on the officer there
     (`Bot stuck at (10.68, 0.03, 9.63) in Side Passage`, t=241). The second agent's `LateGrace` fixed the first and
     exposed the second.

### Fix

- `PreparedPlayer`: acts are held in the plan for as long as he has measured them to take (per stance, re-measured
  after every hop); a hop starts from the HUD meter; a plan must keep every camera under 0.5 and under 0.7 when he is
  0.2 s early or late. The cash box leg is planned over the next six laps from his patrol and camera models, and he
  waits in the stockroom (not on the round) for the first lap in which both corridor hops fit with 1 s to spare. At
  the workshop the shop floor is a window, not a moment; if he misses it he aborts instead of waiting on the round.
  `LateGrace` is gone. No gameplay value changed.
- `PreparedModels`: `PatrolModel.Since`, `PatrolModel.Span`.
- `PreparedRunTests`: the guard mutation's `sceneLoaded` hook and the night watch's report are taken care of in
  `TearDown` (a failure inside the coroutine skips the test's `finally`); TearDown logs where the bot was, the alarm and
  the colliders near it. New `Route_A_Plans_From_The_Lap_It_Measures(-0.03, +0.03)`: the guard's dwell 0.03 s shorter
  or longer at every rota point (lap 45.52 and 45.88 s), and Route A still finishes clean.
- `NavMeshHolder`: `fingerprint`, `builtFrom`, `Fingerprint(triangulation)`, `CodeHash()`.
- `Editor/LevelFingerprint.cs` (new), one call in `JewellerBuilder.Build` after the bake: stamps the fingerprint and
  the code hash on the holder, writes `Builds/level-fingerprint.txt`, and fails the build (audit problem) when the same
  code bakes another NavMesh.
- `Tests/PlayMode/DeterminismTests.cs` (new, 4 tests): NavMesh in play equals the builder's stamp; the empty night's
  round equal to the frame in two loads; equal with the doors woken before or after the guard (fails without the
  execution order, x1); NavMesh and round equal to the last run of the same code in this folder (`Builds/determinism.txt`).

### Proof

Ten consecutive cycles of `JewellerBuilder.Build` and the full PlayMode suite, `Builds\det2\c1` to `c10`. c3 to c10
(eight) ran the final code; c1 and c2 ran it with an older comment in `PreparedPlayer` and the old lap counting in
`DeterminismTests` (so their "empty night lap" column counts wrong, 39.68 s; the round itself was the same). Every
cycle: 357 tests, 354 passed, the 3 failures are the lighting/material tests listed below and nothing else. The
NavMesh asset hash and fingerprint (702 vertices, 332 triangles, 794.942 m2, hash 262B3B646C47B891) are the same on
every rebuild, the scene file differs every time. The builder's check said "same code, same NavMesh as the last
build" on c2 and c4 to c10; `Rebuilds_Of_The_Same_Code_Give_The_Same_NavMesh_And_The_Same_Round` recorded on c3 and
compared (passed) on c4 to c10.

| Cycle | Total | Passed | Failed (of them lighting/material) | NavMesh asset | Scene file | Route A lap (dwell) | Probes -0.03 / +0.03 | Mutation lap | Empty night lap | Cross-rebuild check |
| --- | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| c1 | 357 | 354 | 3 (3) | D73168EB28BB | 5E79BA9B7BA8 | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 39.68 s (3.13) | recorded |
| c2 | 357 | 354 | 3 (3) | D73168EB28BB | 5C55915D96DB | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 39.68 s (3.13) | recorded |
| c3 | 357 | 354 | 3 (3) | D73168EB28BB | 6261C7C273C7 | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 45.76 s (3.37) | recorded |
| c4 | 357 | 354 | 3 (3) | D73168EB28BB | 3160DBED37E0 | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 45.76 s (3.37) | compared |
| c5 | 357 | 354 | 3 (3) | D73168EB28BB | 649EF08C29E0 | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 45.76 s (3.37) | compared |
| c6 | 357 | 354 | 3 (3) | D73168EB28BB | 13E470D6E3F2 | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 45.76 s (3.37) | compared |
| c7 | 357 | 354 | 3 (3) | D73168EB28BB | 6300C73702FB | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 45.76 s (3.37) | compared |
| c8 | 357 | 354 | 3 (3) | D73168EB28BB | FE7DC75EE588 | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 45.76 s (3.37) | compared |
| c9 | 357 | 354 | 3 (3) | D73168EB28BB | 60F1D47B39AB | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 45.76 s (3.37) | compared |
| c10 | 357 | 354 | 3 (3) | D73168EB28BB | F8C40383B98A | 45.76 s (3.38) | 45.52 s (3.34) / 45.88 s (3.40) | 39.76 s (2.38) | 45.76 s (3.37) | compared |

Route A in every one of c3 to c10, to the frame: waits 139.88 s in the stockroom for lap 3 (plan 1.24 s to spare),
the back door hop at a crouch with 1.82 s to spare, drives off at t=393.52 with 55,000, Clean, no alarm; peak meters
guard 0.01, corridor 0.49, strong room 0.53, showroom 0.44 (b1, before: corridor 1.00, silent alarm). Probes: -0.03 s
waits 146.96 s (1.24 s spare, on foot), +0.03 s waits 94.98 s (lap 2, 1.96 s spare); both Clean with 55,000. The dwell
mutation (lap 39.76 s) aborts in the stockroom: "no lap in the next 6 leaves time for the cash box and the back door".

Failing on the base for another reason (the `m6-lighting` agent's): `LightingTests.Exposure_Is_Keyed_Per_Phase`,
`MaterialTests.Art_Materials_Are_Srp_Batcher_Compatible`, `MaterialTests.No_Greybox_Material_In_Shot`.

### Still order- or bake-dependent, or not checked

- Only `Door` (50) and `FirstPersonController` (-50) have an explicit order. Guard, cameras, civilians, police,
  `HeistState`, `AlarmPanel` and the UI parts share order 0 and still run in engine order among themselves; the
  empty-night round and every suite are stable across the cycles above, but a day with several civilians at one door,
  or the guard and an officer at one door in the same frame, is not covered by a test.
- The scene file differs on every rebuild (file ids); only play is made independent of it. The lighting bake (APV,
  reflection probes) is not fingerprinted.
- The cross-rebuild test compares with the last run in the same folder: on a fresh checkout or after any code change
  it records and cannot fail.
- The same `finally` pattern (a static hook removed only in a coroutine's `finally`) is in `AlarmTests` (Noise.Emitted,
  line 615), `GuardTests` (Noise.Emitted, line 151), `PlanBoardUiTests` (GuidanceFocus, line 231) and `ContractTests`
  (captureFramerate, line 82). Not changed (not this package's files); none hooks `sceneLoaded` (`SessionTests` does it
  in SetUp and TearDown, correctly).
- GDD 13.14's Route A table is a record of the old timeline: the run now waits two or three laps in the stockroom before
  the cash box and drives off at about 348 to 394 s instead of 259 s. Not edited here.

### Tutorial (`origin/feature/M6-tutorial`, read only)

`GuidedBot` carries its own copy of the old `Peak`/`Hop` (meter from 0, no act time, no jitter) and the old workshop
moment (`Patrol.Next(Now, staffInto + 0.3f)`, GuidedBot.cs line 1279). With the execution order explicit every build
gives the 45.76 s lap on which that copy failed, so `Guided_Bot_Completes_The_Loop_On_Route_A` can be expected to fail
the same two ways after the merge (not run). It needs the same changes; better, the planner (`Padded`, `PlanHop`,
`QuietAt`, the lap-ahead cash box plan) moved into a shared class both bots use, instead of a second copy.
