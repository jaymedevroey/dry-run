# M6 brief: lighting on the merged art materials (integration failures after PR #158)

Read `Tools/ci/AGENT_PLAYBOOK.md` first and follow it. Contract: `docs/TDD.md` 8e. Design: `docs/ART_BIBLE.md` 6 and
its material keys, `docs/briefs/M6-lighting.md`, `docs/briefs/M6-materials.md`. Lessons 5, 7 and 13 apply.

## YOUR PACKAGE

| | |
| --- | --- |
| Worktree, branch | `m6-lighting`, `feature/M6-lighting-integration`, from `feature/M6-slice` at `ff286fd` (stubs, ui, materials and lighting merged); PR target `feature/M6-slice` |
| Tickets | M6.04 (#72), integration with M6.03 (#71) |
| Owns | Everything the lighting package owns in TDD 8e.3 (`Editor/LightingPass.cs`, the lighting region of `Editor/JewellerBuilder.cs`, `Scripts/Level/PhaseLighting.cs`, `BeamCone.cs`, `Practical.cs`, `CameraRig.cs`, `StandPoints.cs`, `Lighting/**`, `Assets/Settings/**`, `Tests/PlayMode/LightingTests.cs`, `docs/ART_BIBLE.md` 6). `.gitignore` for the generated lighting output |
| Not yours | `Editor/ArtPass.cs`, `Editor/MaterialLibrary.cs`, `Editor/TextureBake.cs`, `Editor/LevelKit.cs`, `Tests/PlayMode/MaterialTests.cs` (materials package: smallest fix only when the cause is there, reported with file and reason). `Scripts/Level/Door.cs`, `Scripts/Player/FirstPersonController.cs`, `Tests/PlayMode/PreparedPlayer.cs`, `PreparedRunTests.cs`: another agent is changing them in `m6-determinism`, do not touch them |

## THE DEFECT

Lighting (PR #158) was green alone, 315 of 315, on greybox materials. Merged after materials (PR #156) the full suite on
the rebuilt level is 348 of 351 (`dry-run-wt\m6-slice\Builds\integ\m2-lighting\results.xml`, 26-11-2026, lesson 13):

1. `LightingTests.Exposure_Is_Keyed_Per_Phase`: the art materials are darker than the greybox the lights were keyed on.
   Measured: Day Staff Room 0.0900, Corridor 0.0785, Stairwell 0.0836 (band 0.12 to 0.20); Day Stockroom 0.0166,
   Basement Stairs 0.0167 (band 0.02 to 0.05); Day Side Passage 0.0452, Alley 0.0651, Roof 0.0398 (band 0.20 to 0.28);
   Night Basement Stairs 0.0170, Side Passage 0.0084, Alley 0.0129, Roof 0.0077 (floor 0.02).
2. `MaterialTests.Art_Materials_Are_Srp_Batcher_Compatible`: `Beam Cone: M_BeamCone (Head)` three times and
   `M_BeamCone (Eye)` use `DryRun/BeamCone`, which is not SRP Batcher compatible.
3. `MaterialTests.No_Greybox_Material_In_Shot` (night): the same four beam cone materials have no asset path, so they
   count as unknown. The materials package allows lighting materials by path (`/Lighting/`).

## WHAT TO DO

1. Reproduce on your branch: rebuild the level, run the full suite, see the same three and nothing else. Your `Library`
   has the lighting bake; the materials package's generated textures and materials are built on the first rebuild.
2. Exposure. Measure before changing anything (lesson 7): the average albedo of each art material class against the
   albedo range the art bible gives for it. A class outside its range is a materials defect: smallest fix there,
   reported. Inside the range: re-key the lights, the fills and the post exposure so that every stand point is inside
   its band on the art materials, day and night. The bands of ART_BIBLE 6 stand; change a band only when the art bible
   itself says the number was a greybox measurement, and say so. Write the final values into ART_BIBLE 6.
   The leak audit stays clean; no light is added that has no fitting in the fiction (a real shop has lamps where the
   light comes from).
3. Beam cones. Make `DryRun/BeamCone` SRP Batcher compatible (per-material properties in `UnityPerMaterial`) and give
   the cone materials an asset path under `Assets/_Project/Lighting/` that the materials rule accepts, instead of
   scene-embedded instances. The two material tests stay as they are; if their rule is wrong for a legitimate effect
   material, make the smallest edit and report it.
4. Look at it (lesson 5): `LevelSnapshot.Capture`, then look at the day and night frames of every room yourself
   (`device_stage_files`, contact sheet). Nothing blown out, nothing black where a player must read the room, no
   light leak. Describe what you saw in the report; these are in-repo placeholder materials (rule 5).
5. `.gitignore`: `Assets/_Project/Lighting/Generated/`, `Assets/_Project/Lighting/Generated.meta`,
   `Assets/_Project/Scenes/Jeweller/`, `Assets/_Project/Scenes/Jeweller.meta` show as untracked after every rebuild.
   Ignore what is generated and must not be committed; check first that nothing tracked depends on those meta files.
6. Proof: two consecutive rebuild-and-full-suite cycles green in your worktree, 351 of 351. Known and not yours: on
   some rebuilds `PreparedRunTests` (Route A, its dwell mutation, sometimes `Stockroom_Forced_Lockdown_Break_Glass_Out`)
   fails with `Bot stuck at (6.7x, 0.03, 8.3x) in Workshop`; that is the rebuild order defect being fixed in
   `m6-determinism`. A cycle with only that signature is rebuilt and run again, and reported as such. If your light
   changes alter what a guard or camera sees (check whether perception reads light level), say so.

## FINISH

Playbook steps. Do not commit the scene or generated assets. Commit and push work in progress early and after every
step that compiles. Keep `C:\Users\jayme\source\repos\dry-run\Builds\session.lock` fresh (one line, no byte order mark,
rewritten at every state change and before every wait) as `<ISO time> agent m6-lighting-integration: <what>`.

## REPORT

Playbook format, plus: the albedo measurement per class; every light and exposure value changed, old and new; the
measured value per stand point, day and night, after the change; what the frames show; anything in the materials
package you had to change.