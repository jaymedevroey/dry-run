# M6 brief: lighting (night and day, probes, post)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Design: `docs/ART_BIBLE.md` 1, 3, 5, 6 (the lighting and post
keys are your spec), `docs/GDD.md` 14.2, 14.9 rows 1 to 8 and 24. Contract: `docs/TDD.md` 8e (8e.3, 8e.4, 8e.5 "Lighting
follows the phase"). Starts after the stubs package (step 0) has merged into `feature/M6-slice`.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-lighting`, `feature/M6-lighting`, from `feature/M6-slice`; PR target `feature/M6-slice` |
| Tickets | M6.04 (#72) |
| Owns | `Scripts/Level/PhaseLighting.cs`; new `Scripts/Level/BeamCone.cs`, `Practical.cs`, `CameraRig.cs` (`[PlayerPart(500)]`), `StandPoints.cs`; `Scripts/DryRun.asmdef` (add the URP runtime references); `Editor/LightingPass.cs`; in `Editor/JewellerBuilder.cs` only `BuildLighting`, `NightSky`, `NightAmbient`, `DaySky`, `DayAmbient` and `DayLights`; `Editor/LevelSnapshot.cs`; `Assets/Settings/**`; `ProjectSettings/GraphicsSettings.asset`, `ProjectSettings/QualitySettings.asset`; `Lighting/**`; new `Tests/PlayMode/LightingTests.cs`; the `PhaseLighting` test methods of `SessionTests`. Paths under `Assets/_Project/` |
| Not yours | Materials and `LevelKit` (materials package), every other builder region, the HUD and screens, audio. Door leaves and their colliders stay as they are: you add frames around them |
| First | Full suite as it is; one batch-mode rebuild with a trivial APV bake in `LightingPass.AfterSave` to learn whether APV bakes headless and how long it takes. The answer decides ART_BIBLE 5.5 or its fallback |

## TICKETS

M6.04 Lighting. Acceptance (#72): no light leaks; exposure keyed. Plus the night and day keys of ART_BIBLE 5 and the
post stack of 6.

- Lights per ART_BIBLE 5.2 and 5.3: build them in `LightingPass.Apply` (street lamps, alley flood, security downlight,
  exit signs, standby LEDs, keypad LED, bell box strobe, police light bar on the stage 1 car position, showroom
  downlights, display strips, battens); retune `Moon`, `Sun` and the night ambient in `BuildLighting`. Existing names
  `Moon`, `Sun`, `Level/Lighting` stay (tests and `LevelSnapshot` find them).
- `Practical` drives LEDs and strobes from state: keypad LED blinks 2 Hz while `AlarmPanel.Instance.EntryDelayRemaining
  > 0`; bell box strobe while `AlarmPanel.Instance.Sounding`; police bar from `PoliceResponse.Instance.Stage >= 1`; all
  off with the power except battery-backed exit signs. A silent alarm changes no light (GDD 13.2).
- `BeamCone`: an additive cone mesh on each camera beam and torch, matching the light's spot angle and range, its
  colour following the light's colour every frame (red on line of sight, existing `SecurityCamera` rule).
- Light seal: a frame with a 30 mm stop overlapping the leaf edge by 15 mm around every door (`LevelKit.Box`, no
  collider, material `LevelKit.Mat("Door", ...)`: add no new material key, the materials package fails the build on
  unknown keys; fittings use `Prop` or your own materials under `Lighting/`), and the leak rules of ART_BIBLE 5.4. `LightingPass.LeakAudit(level)` returns the problems; `Apply` adds
  them to `problems`, so a leak fails the build.
- Post: one global `Volume`, profiles `Lighting/Profiles/VP_Day.asset` and `VP_Night.asset` with the values of
  ART_BIBLE 6; `PhaseLighting` selects by phase (`ActiveProfile`). Tonemapping ACES. `CameraRig` sets the player
  camera's URP data (post on, SMAA High, renderer index) and turns the world camera off in the Planning phase.
- Probes: APV with scenarios `Day` and `Night` baked in `LightingPass.AfterSave`; `PhaseLighting.Scenario` picks it at
  load; one box-projected reflection probe per room. If headless baking fails, take the fallback and add the TDD 10 row
  text to your report.
- `StandPoints` (a component on `Level/Lighting`): one per room plus Street, Side Passage, Alley and Roof, eye 1.65 m,
  facing the room centre. Your tests and the perf package's capture read them.
- Exposure: tune `postExposure` within ART_BIBLE 6 so every reference view meets 5.1; write the final values back into
  ART_BIBLE 6 (you may edit that table only).

## TESTS (the level scene; `Session.Begin(<phase>)` before each load)

| Test | Mutation it must catch |
| --- | --- |
| `Exposure_Is_Keyed_Per_Phase`: render every stand point to a 480 x 270 HDR target through the player camera, mean log luminance after tonemapping within ART_BIBLE 5.1 for its phase and place; no night view below 0.02 | Night `postExposure` set to 0 |
| `Leak_Audit_Is_Clean` and `Leak_Audit_Catches_An_Unshadowed_Light_Through_A_Wall`: add a point light without shadows in the Office whose range crosses into the Staff Room; the audit reports it | Audit that reports nothing |
| `Dark_Room_Stays_Dark_Beside_A_Lit_Room`: for every pair of rooms sharing a wall with no opening, a view from the dark room 0.5 m from that wall changes by at most 0.01 (linear, max pixel) when the other room's lights switch on | A door frame without a stop; a wall gap |
| `Shadow_Casting_Lights_In_View_At_Most_Six` at every stand point, both phases | A seventh shadowed light in the showroom |
| `Phase_Picks_Profile_Scenario_And_Lights`: Day: `VP_Day`, `Day`, day lights on; Night: `VP_Night`, `Night`, practicals on; Planning: night set and the world camera disabled | Planning rendering the world |
| `Practicals_Follow_The_Alarm`: entry delay: keypad LED toggles at 2 Hz; loud alarm with power: strobe on; silent alarm: no light changes state; power cut: LEDs off, exit signs on | Strobe on a silent alarm |
| `Beam_Cone_Follows_The_Camera_Beam`: player in a camera's line of sight: cone colour equals `SecurityCamera` seeing colour within one frame | Cone with a fixed colour |
| `Every_Door_Has_A_Sealing_Frame`: each `Door` has a frame whose stop overlaps the closed leaf edge by >= 15 mm on both jambs and the head | A door built without a frame |
| `Post_Values_Within_The_Art_Bible_Ranges`: parse both profiles; every effect within ART_BIBLE 6 | Bloom intensity 0.8 |
| The `PhaseLighting` method of `SessionTests` (kept API) | |

Look at `LevelSnapshot` frames of every room in both phases before handing over (lesson 5) and describe them.

## FINISH

- Compile check clean; level rebuilt with the bake; builder time recorded (budget 10 min, TDD 7); full suite green;
  generated scenes, materials and bake data not committed unless the bake data cannot be regenerated in CI (say which).
- Commit and push work in progress at every green compile after a meaningful step. PR to `feature/M6-slice` (playbook
  body, `Refs #72`). No merging.
- Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh: `<ISO time> agent m6-lighting: <what>`.

## REPORT

Playbook format, plus: APV or fallback and the bake time; final exposure and post values; the snapshot descriptions;
every light added with its shadow setting; the shadow-caster count per stand point.
