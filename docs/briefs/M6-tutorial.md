# M6 brief: tutorial (the guided first heist on L1)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/TUTORIAL_L1.md` (all of it: it is your spec),
`docs/GDD.md` 12, 13.1 to 13.3, 13.12, 14.6; `docs/UI_STYLE_GUIDE.md` 3, 4, 6.8. Contract: `docs/TDD.md` 8e (8e.2
`PlayerPart`, `UiPanels`, `GameOptions`, `GuidanceFocus`; 8e.4 "Session.cs: nobody"; 8e.5 rows "Tutorial ...").
Starts after the stubs package (step 0) has merged. Also read the #148 result if it has landed on `main` or
`feature/M6-slice` (`docs/GDD.md` 13.13 and 13.14, the `prepared` PR): it decides the default route.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-tutorial`, `feature/M6-tutorial`, from `feature/M6-slice`; PR target `feature/M6-slice` |
| Tickets | M6.12 (#146) |
| Owns | New `Scripts/Tutorial/**` (`Guidance` as `[PlayerPart(400)]`, `GuidanceLine`, `GuidanceAction`, `GuidanceVerb`, `HintRule`, `HintTable`, `WorldView`, `GuidanceLayer`); `Scripts/Core/GuidanceFocus.cs`; new `Tutorial/**` (UXML, USS); new `Tests/PlayMode/TutorialTests.cs`, `Tests/PlayMode/GuidedBot.cs`. Paths under `Assets/_Project/` |
| Not yours | `Session.cs` (nobody edits it: key run state on the `Session.Intel` instance like `PlanBoardModel`), the plan board and HUD (ui; you only write `GuidanceFocus`), `Bot.cs` (ui; wrap it), every gameplay type and the level. If a beat cannot be taught because the level or a rule blocks it, report it: do not change the level |
| First | Full suite as it is; read #148's findings if available and set `HintTable.DefaultRoute` (A, or C if route A was found unplayable live) |

## TICKET

M6.12 L1 as the tutorial heist. Acceptance (#146): a first-time player completes the loop on L1 without outside help,
measured as TUTORIAL_L1 section 7 (tests T1 to T8).

- `WorldView.Capture()`: the knowledge boundary of TUTORIAL_L1 3.1 and TDD 8e.5, one place, reviewed in the report.
  Oskar's view by day: staff and day-guard positions and facing only while they are inside the Showroom. If #148 has
  merged a perception helper, build on it.
- `HintTable.L1`: every beat of TUTORIAL_L1 4, 5 and 6, line text exactly as written there (you may shorten a line if
  it does not fit 900 px at `.dr-quote`; report it), with `When`, `Done`, stall, `Requires`, action.
- `Guidance` director: TUTORIAL_L1 3.2 exactly (tick 0.25 s, stall clock and its progress events, danger first, 6 s
  display, 15 s cooldown, two repeats, sticky done, beat skipping, `GameOptions.Guidance`). Publishes `Current`,
  `Shown`, `LineShown`; writes `GuidanceFocus.BoardIntelId` in the Planning phase and clears it after.
- `GuidanceLayer`: `UiPanels.Create("Guidance", player, UiLayer.Guidance)`, UI_STYLE_GUIDE 6.8 with `var(--token, hex)`
  fallbacks; stays visible over the plan board; hidden while paused (`timeScale` 0), on the end screen and on the visit
  outcome. Never touches the cursor or `Frozen`.
- `GuidedBot` (wraps `Bot`): acts only on `Guidance.Current.Action`, resolving targets through `Session.Intel` or public
  knowledge (outside area anchors), never other scene reads; waits when there is no line. Plan phase through
  `PlanBoardModel` (`ChooseEntry`, `ChooseGetaway`, `ToggleTool`, `Start`); the qa wave later switches it to
  `Bot.Click`. For `Tailgate` it follows the nearest staff member through the named door. For `WaitClear` and `Hide` it
  uses only what a player perceives (guard or camera in its own view cone and line of sight, footsteps in earshot).

## TESTS (`TutorialTests`, the level scene, `Time.captureFramerate = 50`)

| Test | Passes when | Mutation it must catch |
| --- | --- | --- |
| T1 `Guided_Bot_Completes_The_Loop_On_Route_A` | Day, plan and night from `Session.Begin(Day)`; `Result == Clean`; take 55,000 (or the take #148 measured reachable clean; say which) | Remove D7a from the table: not clean |
| T1c `Guided_Bot_Completes_The_Loop_On_Route_C` | Same with the default route C | Panel given a standby battery: not clean |
| T2 `Guidance_Falls_Silent_For_A_Player_Ahead_Of_It` | An expert bot (scripted route A, no waiting) sees at most 3 lines | All stalls set to 0: more than 3 |
| T3 `No_Line_Names_Anything_Unknown` | Every shown line's `Requires` is in `Session.Intel` when shown | A fixture rule naming the safe code early |
| T4 `Guidance_Off_Shows_Nothing` | `GameOptions.Guidance = false`: zero lines over 120 s of day and the plan phase | Option ignored |
| T5 `Guidance_Never_Gates_Input` | With a line showing, scripted input moves the player 2 m in 1 s; `Frozen` false | A line that freezes |
| T6 `Silent_Alarm_Changes_No_Line` | Silent camera alarm: `Current` unchanged for 5 s | A rule on silent alarms |
| T7 `Tailgate_Now_Line_Follows_The_World` | D6n shows only while its three conditions hold, over two manager cycles | Day guard facing the door: no D6n |
| T8 `Guidance_Is_Deterministic` | Two T1 runs give the same `Shown` sequence | `Random` or `Time.time` phase |

Budget: a loop test may take up to 6 minutes of wall time; no skip-ahead (it would hide stalls). Record each loop's
game time per phase.

## FINISH

- Compile check clean; full suite green (a level rebuild adds your part to the player); generated assets not committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M6-slice` (playbook
  body, `Refs #146`). No merging, no closing issues.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m6-tutorial: <what>`.

## REPORT

Playbook format, plus: the default route and why (#148); the line sequence of T1 with game times; the beats a
first-time player would wait longest on; every place `WorldView` reads the scene; any line you changed and why; any
beat that could not be taught and the blocker with numbers.
