# M6 brief: feedback (detection indicators, noise ring, interaction brackets)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/GDD.md` 4, 13.1, 13.2, 13.6, 14.4 (your signal
map); `docs/UI_STYLE_GUIDE.md` 3 (tokens), 4 (layers), 6.9 (your layer), 8, 9. Contract: `docs/TDD.md` 8e (8e.2
`UiPanels`, `PlayerPart`, `Noise.Heard`; 8e.5 rows "Feedback ..."). Starts after the stubs package (step 0) has merged.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-feedback`, `feature/M6-feedback`, from `feature/M6-slice`; PR target `feature/M6-slice` |
| Tickets | M6.09 (#77) |
| Owns | New `Scripts/Feedback/**` (`FeedbackLayer` as `[PlayerPart(200)]`, `DetectionFeedback`, `NoiseRing`, `InteractBrackets`, `AlarmEdge`), new `Feedback/**` (UXML, USS), new `Tests/PlayMode/FeedbackTests.cs`. Paths under `Assets/_Project/` |
| Not yours | The HUD and every screen (ui), lights and beams (lighting: the red camera beam stays the existing `SecurityCamera` rule), audio, any gameplay type. You read `Guard`, `SecurityCamera`, `Civilian`, `HeistState`, `Interactor`, `AlarmPanel` and never edit them |
| First | Full suite as it is |

## TICKET

M6.09 Feedback. Acceptance (#77): readable without HUD text. Every row of GDD 14.4 that names an overlay signal exists,
follows its state within one frame, and a silent alarm changes nothing.

- Layer: `UiPanels.Create("Feedback", player, UiLayer.Feedback)`, styles with `var(--token, <hex>)` fallbacks from the
  style guide (the theme may not be merged yet). Hidden while a modal is up (8e.5 "Another layer knows a modal screen
  is up"). Day and Night (the day rules for indicators are below); nothing in the Planning phase.
- `DetectionFeedback`: one indicator per `HeistState.Instance.Watchers` entry with `Meter > 0.01`, bearing from the
  player's camera to the watcher's eye (`Guard.eye`, `SecurityCamera.head`, `Civilian.eye`) on a 280 px circle;
  `fill = Meter`; shape: `Outline` below 0.4, `Suspicious` at >= 0.4 or a guard in Investigate, `Search` for a guard in
  Search or Respond, `Alert` for Chase or `Meter >= 1` (pulse 2 Hz). By day only staff and the day guard (civilians
  that report) get indicators, and only in a staff or secure zone (GDD 12: nobody reports a customer in public).
  Exposes `Indicators` (8e.5).
- `NoiseRing`: on `Noise.Heard` with `ByPlayer`, a ring under the crosshair sized 8 px per metre of radius, fading over
  600 ms; `Last` for tests. A crouched step without load has radius 0 (GDD 5): check in `FirstPersonController` whether
  it is emitted at all; either way no ring shows for a radius of 0.
- `InteractBrackets`: corners on the screen bounds of `Interactor.Current`'s colliders; brass while
  `Interactor.IsHolding`; `Target` for tests.
- `AlarmEdge`: edge pulse while `AlarmPanel.Instance.Sounding` (a loud alarm with power); never for a silent alarm.

## TESTS (the level scene, night unless said; `Bot` for every player act; `TestWorld` helpers to isolate)

| Test | Mutation it must catch |
| --- | --- |
| `Camera_Indicator_Points_At_The_Camera_And_Fills_With_Its_Meter`: bot stands in a camera's sweep; one indicator, bearing within 10 deg of the camera head, fill within 0.05 of `Meter` each frame for 2 s | Bearing from the camera's yaw instead of its position |
| `Indicator_Shape_Follows_The_Guard`: noise lures the guard (Investigate: `Suspicious`); evidence (Search: `Search`); sight at close range (Chase: `Alert`) | Shape from the meter only |
| `Silent_Alarm_Changes_No_Feedback`: snapshot the layer (indicators, ring, edge, every element's display and classes); raise a silent alarm with no watcher on the player; identical after 3 s | Edge pulse on any alarm |
| `Loud_Alarm_Pulses_The_Edge_Only_With_Power`: loud alarm: `Pulsing`; cut the power: not pulsing | Edge independent of `Sounding` |
| `Noise_Ring_Shows_Each_Player_Noise_With_Its_Radius`: walk (3.5 m), sprint (9 m), crowbar burst (12 m): `Last.Radius` and the ring size match; crouch walk without load: no ring | Ring on crouch |
| `Brackets_Follow_The_Focused_Interactable`: look at a door from 2 m: `Target` is the door; look away: null; hold a pick: brass class on | Brackets on the last target after looking away |
| `Day_Indicators_Only_From_Reporters_Outside_Public_Zones`: showroom by day: none for customers or staff; corridor: the corridor camera and staff | Customers indicated |
| `Readable_Without_Hud_Text`: hide the HUD layer entirely; play camera sight, guard investigate, guard chase, loud alarm; each state shows its GDD 14.4 overlay signal | A state with only a HUD cue |
| `Layer_Hides_Behind_Modal_Screens`: loadout open, plan board phase, end screen, `timeScale` 0: layer hidden | Indicators over the plan board |

## FINISH

- Compile check clean; full suite green (a level rebuild adds your part to the player); generated assets not committed.
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M6-slice` (playbook
  body, `Refs #77`). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m6-feedback: <what>`.

## REPORT

Playbook format, plus: a smoke or editor capture of each indicator state described; frame cost of the layer at night
(main thread, from the profiler or a timing test); anything in GDD 14.4 that play showed to be unreadable.
