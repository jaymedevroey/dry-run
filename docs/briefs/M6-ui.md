# M6 brief: ui (UI Toolkit HUD, screens, plan board)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/UI_STYLE_GUIDE.md` (all of it), `docs/GDD.md` 12,
13.2, 13.8, 14.3. Contract: `docs/TDD.md` 8e (8e.3 ownership, 8e.5 interfaces, 8e.6 test driving, 8e.7 IMGUI check).
Starts after the stubs package (step 0) has merged into `feature/M6-slice`.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-ui`, `feature/M6-ui`, from `feature/M6-slice`; PR target `feature/M6-slice` |
| Tickets | M6.08 (#76) |
| Owns | `Scripts/UI/**` (including `UiPanels.cs`; `BoardDraw.cs` is deleted), `Scripts/Core/GameOptions.cs`, `Scripts/Player/InputFrame.cs`, `Scripts/Player/PlayerFactory.cs`, `UI/**`, `Resources/UI/**`, `Tests/PlayMode/Bot.cs`; new `UiTests`, `NoImguiTests`, `HudTests`, `PlanBoardUiTests`, `PauseTests`; in existing suites only the methods that reference `Hud`, `LoadoutScreen`, `PlanBoard` or `PlanBoardCapture` (smallest edit, each reported). Paths under `Assets/_Project/` |
| Not yours | The feedback layer (detection chevrons, noise ring, brackets, alarm edge: feedback package), the guidance layer (tutorial), lighting, audio, `Session.cs` (nobody), `JewellerBuilder.cs` (lighting) |
| First | Full suite as it is; then verify in a throwaway test that a synthesised pointer down and up at a `Button`'s centre fires its `clicked` in a batch-mode run. The answer decides 8e.6 or its fallback; put it in the report |

## TICKETS

M6.08 UI. Acceptance: no IMGUI left (8e.7), every screen of UI_STYLE_GUIDE 6.1 to 6.7 built to the guide, every player
action on a screen reachable through `InputFrame` (8e.6).

- Fonts: copy `Inter-Regular.ttf`, `Inter-SemiBold.ttf`, `Inter-Italic.ttf`, `RobotoMono-Regular.ttf`,
  `RobotoMono-Bold.ttf` and both licence files from
  `C:\Program Files\Unity\Hub\Editor\6000.4.8f1\Editor\Data\Resources\Fonts\` to `UI/Fonts/`; make dynamic TextCore
  `FontAsset`s. Nothing is downloaded.
- Theme: `UI/Theme/Tokens.uss` (every token of guide 3 with the exact names and values), `Components.uss` (guide 5),
  `DryRun.tss`; `Resources/UI/DryRunTheme.tss` so `UiPanels.Get` finds it.
- `InputFrame` gains `pause`, `ui`, `uiPoint`, `uiButton`, `uiDrag`, `uiScroll` and `IUiInputSource` (8e.6);
  `KeyboardMouseInput` sets `pause` on Esc (and stops unlocking the cursor on Esc during play; the pause screen does).
  `ScriptedInput` implements `IUiInputSource` and clears the one-shot fields. `Bot` gains `Click`, `ClickAt`, `Drag`,
  `Scroll`, `Pause` and a constructor flag `drivesUi`.
- `UiInput` (`[PlayerPart(100)]`) as 8e.6, with `LastRefusal`.
- HUD (guide 6.1, 6.2) on `UiLayer.Hud`. `Hud` keeps every public member and string listed in 8e.5 with today's values;
  the awareness bar goes (the feedback package draws detection). `ShowsGameplay` as today.
- Loadout (6.3), visit over and thrown out (6.5), end screen with `end-retry` and `end-plan` (6.6), pause (6.7) with
  `Time.timeScale` 0 and back, options bound to `GameOptions` and `GameOptions.Load()` once at boot in a player.
  `MouseSensitivity` is applied by setting `FirstPersonController.lookSensitivity` from a ui part (do not edit the
  controller).
- Plan board (6.4): paper print, four inks, `plan-map` drawn with `Painter2D` plus child marker elements, side panel in
  today's order, every element name of 6.4. `PlanBoardModel` keeps its API; `PlanBoard` keeps `IsOpen`, `Model`,
  `Drawing`, `HoverLocked`, `Open()`. Ring the record in `GuidanceFocus.BoardIntelId` (brass halo, 1 Hz).
- Screens that freeze the player yield to a scripted source unless it `DrivesUi` (lesson 15).
- `SmokeCapture` and `PlanBoardCapture` keep their command lines and file names and capture the new screens; add
  `pause.png` and `end.png` to the smoke run.
- Delete `BoardDraw.cs` and every `OnGUI`.

## TESTS (`Bot` with `drivesUi` for every screen act; the level scene)

| Test | Mutation it must catch |
| --- | --- |
| `NoImguiTests` (three tests, 8e.7) | Any `OnGUI` or `GUI.` call left (they fail on today's code) |
| Loadout: `Click("loadout-tool-Drill")` with 3 slots used is refused (`LastRefusal` set, loadout unchanged); `Click("loadout-start")` closes it and unfreezes the player | A disabled chip that still toggles |
| Loadout yields to a scripted source without `DrivesUi` at any frame (lesson 15) | Screen holding input |
| Plan board through the UI only: choose entry and getaway by `plan-entry:<id>` and `plan-getaway:<id>`, toggle the pick, `plan-start` loads the night with that plan (the `LoopTests` route) | A button wired to the wrong record |
| `plan-start` is disabled with problems listed while the plan is invalid; `Click` is refused | Start enabled on an invalid plan |
| `ClickAt` a camera marker selects it (`Model.SelectedId`); `Scroll` zooms about the pointer (the world point under it moves less than 1 px); `Drag` with button 2 pans | Zoom about the board centre |
| Route tool: `plan-route-draw`, three `ClickAt`, right click removes the last point | Right click ignored |
| HUD: loud alarm shows the banner with `Hud.AlarmLine`; a silent alarm changes no element of the HUD tree (compare a snapshot of every label's text and display before and after) | A cue on silent |
| HUD day: warning banner text equals `Hud.WarningLine`; toast equals `LearnedLine` and leaves after 3 s | Toast stays |
| End screen: `end-retry` reloads the night keeping heat; `end-plan` loads the board; R and P still work | Buttons not wired |
| Pause: `Pause()` sets `timeScale` 0 and freezes the player; `pause-resume` restores both; `pause-guidance` toggles `GameOptions.Guidance` | timeScale left at 0 |
| Every element named in UI_STYLE_GUIDE 6 exists in its screen (a list test) | A renamed element |
| Contrast: the token values in `Tokens.uss` match guide 3.1 exactly (parse the file) | Token drift |

Then look at every smoke frame yourself (`device_stage_files` and `Read`) and describe each in the report.

## FINISH

- Compile check clean; level rebuilt (the player in the scene gains parts); full suite green; generated assets not
  committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M6-slice`
  (playbook body, `Refs #76`). No merging, no closing issues.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m6-ui: <what>`.

## REPORT

Playbook format, plus: the pointer-event finding of the first step; every smoke and plan board frame described; each
existing test method you edited and why; anything in the guide you could not build and what you did instead.
