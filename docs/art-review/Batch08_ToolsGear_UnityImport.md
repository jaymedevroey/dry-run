# Batch08_ToolsGear: Unity import

The Unity side of batch 08 (tools and gear), on `feature/M6-tools-import` from `feature/M6-slice` at `5bdb115` with
`feature/M6-art-blender` at `5f7c406` merged. It answers what the reviews of `Batch08_ToolsGear.md` could not judge
before the models were in Unity. Not a review round: no model was changed.

| Input | Where |
| --- | --- |
| Exports | `Art/Export/Batch08_ToolsGear/` (23 FBX: 11 models, LOD1 and LOD2 of six), copied to `Assets/_Project/Art/Tools/` |
| Metrics | `Art/Export/Batch08_ToolsGear/metrics.json`: the builder's `round3_fixes` file, copied from `dry-run-wt\art-tools\Builds\art-review\Batch08_ToolsGear\round3_fixes\` (review folders are not in git). Same round as the exports: the FBX files are byte for byte those of that worktree |
| Import rules | `Editor/ArtImport.cs` (nested batch) |
| Materials | `Editor/MaterialLibrary.cs` (batch 8 classes), `Editor/TextureBake.cs` (`Weave`, `Rib`, `RibU`, `Stipple`), `Shaders/WearLit.shader` |
| Placement | `Editor/GearPass.cs`, called by `ModelPass.Apply` |
| Tests | `Tests/PlayMode/GearImportTests.cs` |
| Views | `Builds/Snapshots/{day,night}_tools_*.jpg` (`ArtSnapshots.CaptureTools`) |

## Could not judge (rounds 1 and 2), answered

| Item | Answer | Evidence |
| --- | --- | --- |
| FBX import | All 23 files import with no collider, camera or light. Metres at scale 1 | `GearImportTests.Every_Tool_Model_Imports_As_Its_Metrics` |
| Axes | The nested files carry the axis conversion on their root empty (x -90). Without Unity's baked conversion an FBX faces -z in Unity, so every model came in turned 180 degrees about y against `metrics.json` (the drill's `Mount_Point` at z +0.1375 instead of -0.1375). `ArtImport` turns the root empty to exactly y 180 after x -90 (the file's value read 270.02, snapped). After that every part pivot and empty is within 1 mm of `metrics.json` on all 11 models, and the LOD files (baked conversion) agree with them | same test; `Builds/gear-probe` dump of 27-11 (not kept) |
| Slot mapping | Every slot of all 11 models and their LODs maps to an art material of the contract, the two new round 3 slots included (`Rubber_Smooth`, `Zip_Coil`). `docs/ART_PIPELINE.md` 3 has the rows | `GearImportTests.The_Models_Replace_The_Level_Stand_Ins`; `MaterialTests` |
| Nested hierarchy | Kept: each part under the part it rides on (carriage to chuck, arm to head to turret, reel to holder to card, case body to lid to tension tools), `Grip_R`, `Grip_L`, `Use_Point`, `Mount_Point` and the per-pick grip and use points as transforms where `metrics.json` puts them | `Every_Tool_Model_Imports_As_Its_Metrics` |
| Triangles | Per part and per model as `metrics.json` | same test |
| LOD1 and LOD2 meshes | One static mesh per file at the reported triangle counts, bounds within 3 mm of the model's. In the game as a `LODGroup` under the model's root at ART_BIBLE 7's heights (LOD0 above 25 %, LOD1 above 10 %, LOD2 to the cull at 1.5 %; one LOD, culled below 1 %, under 0.3 m) | same test; `The_Models_Replace_The_Level_Stand_Ins` |
| Wear in the game | Shown: `DryRun/Wear Lit` reads the `Wear` mask (below). Chips on the crowbar's claw and chisel, rubbed edges on the bit case, the drill base's arrises | `day_tools_bench_crowbar_claw`, `day_tools_bench_crowbar_chisel`, `day_tools_bench_drill` |
| Final look of the material classes | Seen in the workshop by day and by night (`*_tools_bench_*`). The dark classes read as the review renders' values; the steel (cutter rod, chuck, pick blades) reads as steel by day once the snapshot tool stopped switching phase in one scene (bugs, below). Fabrics read by value, the weave only within a metre | `day_tools_bench_close`, `day_tools_bench_cutter`, `day_tools_bench_kit` |
| Torch beam direction | The model's `Use_Point` axis is +z, the guard's light axis: the lens faces down the beam | `night_tools_guard_torch_close` |
| Wear under the night key | Visible on the steel only; the black classes at night read as silhouettes, as the art bible's night key intends | `night_tools_bench_*` |
| Level 1 card against reader A | Not answerable here: the game has no card-at-reader moment (a card is an inventory level, `Inventory.KeyLevel`) | |
| Viewmodel read at the hold distance | Not answerable: no viewmodel camera exists (below) | |
| Crowbar edge and tip thickness; inside of the open bag; the full bag's box corners; weight of the full bag | Not answered by an import: no mesh measurement was added, and the bags are placeholders to be replaced by `Batch08b_LootBag` | |

## Wear

The models' `Wear` vertex colours (R chips, G hand polish, B dust, A 1 - worn through) are sRGB-encoded bytes (a Blender
`BYTE_COLOR` attribute exported with `colors_type="SRGB"`: the distinct values decode to 0.15, 0.2, 0.3, 0.45, 0.6, 0.8).
URP Lit ignores vertex colours, so the batch reads them in its own shader, inside the material contract:

| Point | How |
| --- | --- |
| Shader | `DryRun/Wear Lit`: URP 17.4 Lit with `ApplyWear` on the surface data in the forward pass, generated from the installed URP's `Lit.shader`, `LitInput.hlsl` and `LitForwardPass.hlsl` by `Tools/shaders/make_wear_shader.py`. Regenerate after a URP upgrade |
| SRP batcher | One `UnityPerMaterial` buffer (Lit's plus eight wear values) in every pass. The editor's own compatibility query, after the test has drawn the staff room counter, answers 0 (compatible) on all three subshaders, as for URP Lit (`GearImportTests.Wear_Shader_Compiles_And_Is_Srp_Batcher_Compatible`; before a draw it answers "Not initialized") |
| Deferred | No GBuffer pass: on a deferred renderer the material draws forward and keeps its wear. The PC renderer is Forward+ |
| Pattern | As the review nodes (`drylib/materials.py` `add_wear`): value noise at 420 and 900 per metre on the part's coordinates; chips where noise plus the mask clears a threshold, gathered on arrises by a curvature term (the change of the normal per metre across the pixel) in place of the bevel node; worn-through (alpha) solid where high, thinning to scratches; dust (B) matt `#7E786E`; polish (G) raises smoothness by up to 0.28 |
| Per class | Paint and coat chip to bare steel or aluminium (metallic 1); metals scratch darker and rougher; plastics, rubber, fabrics and card scuff lighter. Values in `MaterialLibrary` (`Bare`, `Scratched`, `Scuffed`) |
| Shared slots | On batch 8 models `Stainless_Brushed`, `Plastic_Dark` and `Plastic_White` take worn variants (`M_Gear_*`), so the level's grilles and devices are unchanged. The card prints, glass and LED stay plain Lit |
| Seen and fixed | The first version used the mask without the arris term: the drill base and the bit case lid came out speckled like granite. With the curvature term the chips sit on the edges (`day_tools_bench_drill`) |

## In the game

| Stand-in today | Model | How |
| --- | --- | --- |
| The staff room's spare level 1 card (`Pickups/Key Card L1`, a 140 x 30 x 90 mm box on the kitchen counter) | `SM_Tool_KeyCard_L1` | Lying flat on the counter, the card on the box's centre, the lanyard laid out west (east it ran over the kettle's standby LED). Under the `KeyCard` object: taking the card takes the model. The box keeps its collider (the pick-up volume) |
| The night guard's belt card (`Security/Guard/Belt Card/Card`, a 100 x 130 x 20 mm cube) | `SM_Tool_KeyCard_L2` | Holder clipped at 1.04 m, card hanging, face outward, back on the body's surface. The `Pickpocket` trigger is unchanged |
| The night guard's torch (`Security/Guard/Eye/Torch`, a 90 x 90 x 240 mm cube) | `SM_Gear_Torch_A` | At the eye, beam along +z, the lens where the stand-in's front was; the LED lit (`M_Led_Lit`); casts no shadow, as the stand-in did not (it would shadow its own beam). The light, its angle and range are unchanged |

Gameplay data unchanged: the models have no colliders, the stand-ins keep their transforms, colliders and triggers. The
NavMesh fingerprint after the rebuild is `vertices 702, triangles 332, area 794.942 m2, hash 262B3B646C47B891`, as at
`5bdb115`.

## Not in the game yet

| Tool | What the game shows today | What it would take |
| --- | --- | --- |
| Any tool in the hand (lock pick, crowbar, drill carried, cutter) | Nothing: no first-person viewmodel exists | The viewmodel ticket of the round 1 review (own camera at about 52 degrees, hold 0.30 to 0.35 m, no clipping into walls), then the held models parented at `Grip_R` / `Grip_L`, `Use_Point` on the lock or pane. Gloved hands come with the arms batch |
| Drill on the safe door | Nothing during the 45 s hold; afterwards the drill-scar decal (`ArtPass.DrillScars`) | A runtime counterpart of `GearPass` that shows `SM_Tool_Drill_Mag_A` at the safe while the hold runs: `Mount_Point` on the door near the dial (the review's level ticket moves the scar point there first), the carriage fed along -y by the hold's progress (0 to 0.135 m), the chuck turning. Visual only, driven by `Safe.Worked` |
| Glass cutter and the cut disc | The cut-hole decal on the basement pane; nothing of the tool | The cutter at the pane during the 8 s hold, the head swept round the cup; on completion the `Cutter_Disc` part shown and carried off with the cup (the `integration` note). The shop windows refuse the cutter (laminated): design ticket of the round 1 review |
| Crowbar in use | The splinter decal afterwards | Viewmodel, then the levering pose of the round 2 in-use shot |
| Lock pick in use | Nothing | Viewmodel; picks at `Use_Point_<pick>` in the keyway |
| Loot bag (carried, dropped, by the safe) | Nothing: load is a number (`Inventory.Load`) | A bag object: on the player's back or in hand by load (`SM_Gear_Bag_Full`), put down at a loot point (`SM_Gear_Bag_Open`), and the folded one in the loadout. Wait for `Batch08b_LootBag` |
| Bit case | Nothing | Part of the drill's loadout object; no game moment |
| Loadout screen and plan board | Text chips and markers only, no objects | A 3D loadout layout (the review's `loadout_layout` arrangement) rendered to the UI; a UI ticket (UI_STYLE_GUIDE 6.3 does not ask for it today) |
| The player's torch | Not in the tool catalogue (GDD 12 question 2) | The design decision first; the model is ready (Use_Point is the spot origin, LED material switch on `M_Led_Lit`) |

## The bags (placeholders) and batch 08b

`SM_Gear_Bag_Folded`, `_Open` and `_Full` are imported like the tools and placed nowhere in the level (see above); they
appear only in the bench views, as `in-repo placeholder`. `Batch08b_LootBag` drops in by replacing the nine FBX files in
`Assets/_Project/Art/Tools/` (same names, same `.meta`, so the GUIDs hold) and the three bag entries of
`Art/Export/Batch08_ToolsGear/metrics.json` with the rebuild's: `GearImportTests` checks the files against that file,
so a new bag with old metrics fails on purpose.

## Bugs found

| Bug | Where | State |
| --- | --- | --- |
| `LightingTests.Exposure_Is_Keyed_Per_Phase` failed once, "Day Stairwell: 0.1195 outside 0.12..0.20", then passed on the next rebuild and run. Nothing of this package is in or near the stairwell; the lighting bake took 25 s on that build against 67 s on others | lighting | Not changed; a 0.0005 margin at the floor of the band |
| Nested FBX import turned 180 degrees about y | `ArtImport` (new for nested files) | Fixed in the import rule, tested |
| `metrics.json` of batch 08 not in git | art branch | Copied into `Art/Export/Batch08_ToolsGear/` |
| Phase switched in one editor session: the metals keep the first phase's reflection cubemaps (steel black by day), and a phase applied before the first render after opening keeps the scene's saved light-probe scenario | `ArtSnapshots` (and so the existing `art_*` day views, which are taken after the night views in one scene) | Fixed for the tool views (each phase from a freshly opened scene, the phase applied before and after a first render). The `art_*` door and showroom day views still switch in one session: their steel may read darker than the game shows. Not changed here |

## In the game: the gear runtime package

`feature/M6-gear-runtime` shows three rows of "Not in the game yet" while they are used. Visual only: `Scripts/Gear`
(`GearPresenter`, `[PlayerPart(700)]`) poses the models from the state the systems already keep (the `Interactor`'s
hold and progress, the equipped tool, the lock, `Inventory.Load`, the player's position) and keeps no timer of its own.
`GearPass` writes one prefab per model to `Generated/Gear` and wires them to `Level/Gear Kit` (`GearKit`).

| Row | Now |
| --- | --- |
| Drill on the safe door | On the drill point (`GearMounts.DrillPoint`: today the scar decal of `ArtPass.DrillScars`, the one place a later safe `Mount_Point` replaces), spindle on the point, magnet face on the door, base below; carriage fed 0 to 0.135 m by the hold's progress, capstan 430 degrees with it, chuck at 300 rpm over the hold's seconds, magnet lever on. Off on completion (the scar stays) and on release (a released hold keeps no progress). The bit case lies open (lid 110) on the floor beside it. LOD0 only |
| Glass cutter and the cut disc | On the pane by its cup at the cut-hole decal's centre, head on the decal's ring (90 mm), arm swept 360 degrees by progress; only where the game lets the cutter hold (L1: the basement window). Through: the disc on the cup, the cutter set down flat on the floor below the hole, 1 mm clear; the disc stays there when the player goes. The cut-hole decal now scales to the cutter's 180 mm hole (it was 365 mm) |
| Loot bag | `SM_Gear_Bag_Open` on the floor beside the player where he takes loot, `SM_Gear_Bag_Full` once `Inventory.Load` reaches a full bag (1.0); carried, and not drawn, once he is 3 m away or traversing (no body, shadow or reflection exists). Placement reads no bag mesh, so batch 08b drops in |

Views: `Builds/Snapshots/{night,day}_gear_*.jpg` (`GearSnapshots.Capture`). Tests: `GearRuntimeTests`; the full suite
run with `-no-gear` gives the same results, guard laps and NavMesh fingerprint as without it.
