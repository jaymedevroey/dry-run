# M6 brief: qa wave (slice regression, footage)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 14; `docs/TUTORIAL_L1.md` 7;
`docs/UI_STYLE_GUIDE.md` 6. Contract: `docs/TDD.md` 8e (8e.9 merge order, 8e.10 risks). Starts after perf has merged
into `feature/M6-slice`.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-qa`, `feature/M6-qa`, from `feature/M6-slice` after the perf merge; PR target the same |
| Tickets | M6.11 (#79) |
| Owns | New `Tests/PlayMode/SliceTests.cs`; `Tests/PlayMode/GuidedBot.cs` (switch the plan phase to `Bot.Click`); a `-footage <folder>` mode in `Scripts/Perf/` built on `ReplayInput` (perf hands it over); integration fixes in any file, each reported with file, owner and cause |
| Not yours | New features. A design problem found in play is reported with numbers, not fixed by bending a rule |
| First | Full suite on the integration branch. Every failure is an integration bug (lesson 13): fix or report before new work |

## TICKET

M6.11 Slice regression and footage. Acceptance (#79): all suites green on the integration branch.

- `GuidedBot` plans through the real screen: `Click("plan-entry:<id>")`, `Click("plan-getaway:<id>")`,
  `Click("plan-tool-<ToolId>")`, `Click("plan-start")`. T1 and T1c pass this way.
- `SliceTests`: one test per GDD 14 promise, each through the real input path:
  `Guided_Loop_Through_The_Real_Screens` (T1 with the UI); `No_Imgui_In_The_Integrated_Build` (rerun 8e.7);
  `Silent_Alarm_Is_Silent_On_Every_Layer` (HUD, feedback, guidance, audio and lights unchanged for 5 s after a silent
  alarm); `Loud_Alarm_Reaches_Every_Layer` (banner, edge pulse, siren, strobe, guidance NX4 within 1 s);
  `Every_Screen_Opens_And_Closes_Through_Input` (loadout, board, pause, end, visit over);
  `Pause_Freezes_Everything` (no guard moves, no audio source advances its time, no guidance timer runs).
- Wire the pause options end to end: guidance off silences the guidance layer; volume changes `AudioListener.volume`;
  sensitivity changes the look speed (each a test).
- Footage: `DryRun.exe -footage <folder>` replays the recorded T1 input at 50 fps and saves every second frame as PNG
  (25 fps) at 1920 x 1080 through the hidden desktop. No video encoder is installed or downloaded; the PNG sequence is
  the deliverable. Build a contact sheet of one frame per 10 s and look at it yourself.
- Prepare the gate build list for the integrator (HANDOFF "For a gate build"): version, suite count, perf gate result,
  footage folder, the quality label of every asset row of ART_BIBLE 9.

## TESTS

| Test | Mutation it must catch |
| --- | --- |
| The `SliceTests` above | Each names its own: a layer reacting to silence; a screen that only closes by script; a timer that runs while paused |
| Full suite on the integration branch | Any red |

## FINISH

- Compile check clean; level rebuilt; full suite green on the integration branch; nothing generated committed.
- Commit and push work in progress. PR to `feature/M6-slice` (playbook body, `Refs #79`). No merging, no tags.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m6-qa: <what>`.

## REPORT

Playbook format, plus: every integration fix with file and owner; the contact sheet described frame by frame; the
quality label table; anything in GDD 14 that play contradicted.
