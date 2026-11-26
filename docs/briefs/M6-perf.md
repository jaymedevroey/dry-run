# M6 brief: perf (capture mode, budgets, optimisation)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Budgets: `docs/TDD.md` 7. Method: `docs/TDD.md` 8e.8 (your spec).
Design context: `docs/GDD.md` 14.7, 14.9 rows 24 and 25; `docs/ART_BIBLE.md` 5, 6, 7 (what may be cut and what may
not). Starts only after ui, materials, lighting, audio, feedback and tutorial have merged into `feature/M6-slice`.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-perf`, `feature/M6-perf`, from `feature/M6-slice` after the six merges; PR target the same |
| Tickets | M6.10 (#78) |
| Owns | New `Scripts/Perf/**` (`PerfCapture` for `-perf`, `ReplayInput : IInputSource`, `InputRecording`); `Editor/BuildScript.cs`; new `Editor/PerfGate.cs`; `ProjectSettings/ProjectSettings.asset`; `Assets/Settings/**` and the quality settings for optimisation; new `Tools/ci/perf.ps1`; the "Measured" column of `docs/TDD.md` 7; new `Tests/PlayMode/PerfTests.cs`; optimisation edits in any file, each reported with file, owner, measured gain |
| Not yours | Gameplay numbers, the art bible keys (a cut that changes a key, for example fewer shadowed lights than ART_BIBLE 5.2, is proposed in the report, not made, unless the budget cannot be met otherwise; then make it and list it for sign-off) |
| First | Full suite on the integration branch; a player build (`BuildScript.BuildWindows`); a first `-perf` run on the RTX 4090 for the baseline |

## TICKET

M6.10 Performance pass. Acceptance (#78): 16.6 ms on min spec, measured as TDD 7 "Gate on this PC" by `PerfGate`.

- `PerfCapture` exactly as TDD 8e.8 (stand points from `StandPoints`, both phases, warm-up, hold, yaw sweep; CSV and
  `summary.json`; level load time). `-perf-replay <file>` plays an `InputRecording` through `ReplayInput`.
- `InputRecording`: a JSON list of `InputFrame` per frame at `captureFramerate` 50, written by a test helper from a
  guided run (the tutorial's `GuidedBot` T1, recorded in `PerfTests`), replayed bit for bit. `Bot` steers with
  `FirstPersonController.SetLook` and sometimes `Teleport`, not through `InputFrame.look`, so each recorded frame also
  stores yaw, pitch and any teleport, and `ReplayInput` applies them. Determinism check: the replay reaches the same
  `HeistState.Result` and take.
- `BuildScript`: `enableFrameTimingStats = true`; an option for a development build when a counter needs it (say which).
- `PerfGate.Check` (batch editor method): reads `summary.json`, writes `Builds/perf.txt`, exits non-zero on a miss.
- `Tools/ci/perf.ps1`: build, run `-perf` on the hidden desktop through `Tools/ci/unity.ps1`'s helper, run the gate;
  second pass with the GPU preference for `DryRun.exe` set to the integrated UHD 770 (8e.8), restored afterwards even
  on failure. If Windows will not run the player on the integrated GPU, say so and gate the GPU on counts only.
- Optimise to budget in this order: what costs nothing visible (static batching flags, shadow distance, culling
  masks, reflection probe refresh, light range trims, SRP batcher breaks), then cuts that change the look (listed for
  sign-off).

## TESTS

| Test | Mutation it must catch |
| --- | --- |
| `Percentiles_Are_Computed_On_Sorted_Frames`: known arrays give known p50, p95, p99 | p95 from the unsorted list |
| `Gate_Fails_A_Summary_Over_Budget`: a synthetic `summary.json` with p95 17 ms fails; one at 16 ms passes; a missing phase fails | Gate that only warns |
| `Replay_Reproduces_The_Guided_Run`: record T1's input, replay it in a fresh session: same outcome, take and final position within 0.05 m | Replay reading real input |
| `Capture_Visits_Every_Stand_Point`: run `PerfCapture` in play mode with 10 frames per point: one summary entry per stand point and phase | A skipped room |
| The real gate: `perf.ps1` on this PC, both GPU passes | It is the acceptance |

## FINISH

- Compile check clean; full suite green; the gate green or every miss reported with numbers; nothing generated
  committed except `Builds/perf.txt` if the integrator wants it (ask in the report, do not commit `Builds/`).
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M6-slice` (playbook
  body, `Refs #78`). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m6-perf: <what>`.

## REPORT

Playbook format, plus: the TDD 7 table with measured values (4090 and UHD 770 passes), the three worst stand points
with their cost breakdown, every optimisation with its gain, every cut listed for sign-off, what the proxy does not say.
