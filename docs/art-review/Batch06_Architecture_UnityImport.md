# Batch06_Architecture: Unity import and level package

`feature/M6-b06-import` (from `feature/M6-slice` 9cc57bc, `feature/M6-art-b06-architecture` merged at its round 2 approval
`def8870`; the slice merged again after the batch 04 import and the bake chain fix) puts the approved architecture models
into the jeweller level, with the gameplay data the integrator ruled after the review (`docs/art-review/Batch06_Architecture.md`,
HANDOFF "Batch 06", "Front door").

## Import

| Point | How |
| --- | --- |
| Files | The 16 models of `Art/Export/Batch06_Architecture` and their LOD1 and LOD2, byte for byte, under `Assets/_Project/Art/Architecture` |
| Hierarchy | Nested (`ArtImport.ArchitectureFolder`, import version 7): a root empty, each state of a part a part of its own, the moving parts on their real pivots, the `Contact_`, `Cut_Centre`, `Impact_Point` empties as transforms |
| Materials | Through `MaterialLibrary.Slot` (the level's own classes, not the kit's worn variants): new `Powder_Coat_Anthracite` (wear class, chips to bare aluminium), `Stone_Granite` (tinted paint class at the granite's albedo and gloss; ART_BIBLE 4 has no stone class), `Glass_Crazed` (alpha 0.85, the review's render value, not ART_PIPELINE's 0.55; one render queue step after `M_Glass`, and its submesh comes after the clear one in every pane, so it never sorts behind); `Glass_Float` = the Glass key, `Concrete_Stair` = the Stairs key, `Roof_Membrane`, `Skirting_Front`, `Skirting_Back`, `Cornice` = the ArtPass variants |
| Shadows | Every renderer whose slots are all glass casts no shadow |
| LODs | A model with moving or state parts (shop windows, front door leaf, hatch, grate, basement window) keeps LOD0 only: the LOD files are single meshes in the rest pose and would show a smashed pane whole or an open lid shut from across the street. The frame, fascia, stair and ladders keep their LODs |
| Placement | `Editor/ArchPass.cs` (called by `ModelPass.Apply`); the front door's leaf and frame come through `ModelPass`'s door rows from `Art/Export/level_door_refit.json`, which now names `SM_Door_Leaf_Front_B` and `SM_Door_Frame_Front_B` (same root, same stops). The art side's `Art/Blender/Batch02_Doors/build.py` still writes `Front_A` when it regenerates the file (ticket) |

## In the level

| Model | Where, what it replaces | States and runtime |
| --- | --- | --- |
| `SM_Shopfront_Window_West`, `_East` | (2.3 / 7.7, 0.6, 0); the glass box's render (its 40 mm collider stays the `GlassPane` on the glass layer) | `PaneStates`: Intact, Cracked once the crowbar's hold passes half, Broken when smashed. The DamageMarks decal gave way to the model's Broken pane |
| `SM_Door_Leaf_Front_B`, `SM_Door_Frame_Front_B` | Front door root (4.48, 0, 0); the leaf under the pivot. The leaf box moved to the glass layer; five solid members (two stiles, top, lock and bottom rails) are `Door.leafParts`; the upper pane is a `GlassPane` (laminated, `door` set: anything but a glass-breaking tool goes to the door) | `PaneStates` on the upper pane; `PhaseSign` (OPEN to the street by day, CLOSED by night, turned about the vertical cord); `LockParts` (hook bolt thrown 19 mm and the thumb turn's wing horizontal while locked). The swing check counts the leaf's brush seal on its own threshold (2.0 mm, under 3 mm) as SEAL, not hardware |
| `SM_Shopfront_Fascia_A` | (5.0, 2.55, -0.1) under Outside, render only, DELACOURT | The bell box moved 50 mm forward onto its panel: `SecurityArtPass.Moves["Bell Box"]` and the LightingPass placeholder |
| `SM_Stair_Basement_A` | (6.0, -2.6, 11.1607); the 13 Step renders (the ramp collider stays) | |
| `SM_Roof_Hatch_A` | (0.25, 3.2, 13.05); the lid leaf and the new upstand box | Lid on the Hatch Lid pivot (hinge raised to y 3.536); `HatchStates`: unlatched it rests ajar at 8 degrees, the struts aimed at each other every frame; `LockParts`: levers 60 degrees, bolts 25 mm |
| `SM_Ladder_Hatch_A`, `SM_Ladder_Roof_A` | (0.13, 0, 13.05), (1.8, 0, 14.1); the TraversalEnd boxes lose their render and stay as handles | |
| `SM_LightWell_Grate_A` | (8.35, 0, 15.05); the grate leaf rides the Well Grate pivot; the padlock is removed (L1) | |
| `SM_Window_Basement_A` | (8.35, -1.08, 14); the Window Pane leaf's render; the vent rides its pivot | `WindowStates`: Intact, Cut (glass cutter), Broken (crowbar, with the splinters); `HatchStates`: unlatched by day the vent rests ajar at 5 degrees. ArtPass's cut-hole decals stay as the marks (renderers off) that `DamageMarks` shows and the cutter seats on (`GearMounts.CutPoint`), moved onto `Cut_Centre` |
| Trims | ArtPass's strips | Each strip is its profile's 2 m length stretched along it (a constant profile): torus skirting in the public rooms, PVC cove behind, cove-and-bead cornice in the public rooms, the 24 x 19 wall angle elsewhere (14, 45, 8 and 29 runs). `SM_Trim_Cornice_Back_A` is not laid. Corner pieces and end stops are not laid: the runs butt as the strips did (debt) |

## Level package (rules of the integrator, GDD 13.11 and 13.13 #18 to #21)

| Rule | Done | Test (`Batch06Tests`) |
| --- | --- | --- |
| Front door glazed: sight through its panes | Leaf box on `Sight.GlassLayer`, frame members solid; watchers (`WatcherMask`) and the scouting player (`ThroughGlassMask`) see through both panes and not through the stiles and rails; nothing passes for a body | `Watchers_See_Through_The_Front_Door_Panes_But_Not_Its_Frame` |
| Laminated glass cannot be cut | `GlassPane.Cuts(tool, annealed)`: the crowbar breaks any glass, the cutter only annealed glass; glazing locks use the same rule (`Lock.laminated`) | `The_Cutter_Is_Refused_On_The_Front_Door_And_The_Shop_Windows` |
| Force on the door's glass as on the shop windows | Crowbar: cracked past half the hold, smashed at the end, 12 m, Z5 (the west detector hears the door's pane, `Sensor.alsoHears`), evidence; the door stays shut and locked | `The_Front_Door_Pane_Cracks_Then_Smashes_Under_The_Crowbar_And_Z5_Hears_It`, `A_Shop_Window_Shows_Intact_Cracked_And_Broken` |
| The basement window is the cutter's only target; a cut hole is noticed | Annealed glazing lock; `Lock.evidence` is the pane, so a guard sees the damage at the pane | `The_Basement_Pane_Is_Cut_Only_After_The_Grate_Is_Lifted`, `A_Cut_Hole_In_The_Basement_Window_Is_Noticed` |
| The grate is lifted before the pane | `TraversalLink.gate`: at the grate the first act is "Lift grate" (3 m noise), no hold before it; from below `Use` pushes it up | as above |
| Roof hatch: upstand, ajar, tier 1 euro cylinder | Upstand box on the roof, hinge raised, waypoints over it; `HatchStates` | `The_Roof_Hatch_Rests_Ajar_When_Unlatched_And_Opens_On_Its_Upstand` |
| The sign follows the phase | `PhaseSign` | `The_Door_Sign_Reads_Open_By_Day_And_Closed_By_Night` |

## What the snapshots show (`Builds/Snapshots/b06_{day,night}_*.jpg`, `ArchSnapshots.Capture`)

| View | Seen |
| --- | --- |
| Shopfront from the street (`shopfront_street`) | Anthracite frames on granite risers, the glazed door between the piers, the fascia with the bell box at its east end. By day DELACOURT is dark on dark and barely legible at 5 m; by night it reads under the street lamp |
| Front door (`front_door_street`, `_inside`, `front_door_street_scouting`) | By day OPEN to the street and CLOSED inside; by night the reverse. Through the panes the showroom reads clearly from the pavement, day and night (the scouting view) |
| Glass states (`shopfront_street_glass_*`, `window_east_glass_*`, `front_door_glass_*_inside`) | Cracked: a small white star; Broken: a white crazed ring round a dark hole, readable at 3.5 m by day and night; the door's Broken pane sits beside the thumb turn |
| Stair (`stair_from_landing`, `_from_basement`) | Concrete flight, nosings, handrails both sides; reads by day; by night dim from the landing |
| Roof hatch (`hatch_{shut,ajar,open}_roof`) | Upstand on the roof, lid shut, ajar (a dark gap under the skirt) and open on its struts. From the staff room the three states look almost alike (the review's finding) |
| Alley ladder (`alley_roof_ladder`) | Caged ladder up the back wall, goose-neck over the parapet, by day and night |
| Light well (`well_grate_shut`, `_lifted`, `well_window_*_in_well`, `_from_utility`) | The grate flush in the alley and standing up lifted; the window whole, cut (a white ring by the fastener, clear from the utility) and broken (shards) |

## Measured

GDD 13.14, "Measured again with batch 06". Last full run: 451 total, 442 passed, 7 failed, 2 explicit skips.

| Red | Cause |
| --- | --- |
| `PreparedRunTests` (route A and its two lap variants; the 2 s dwell mutation) | The guard makes the bot out through the glazed door: at its street timing slot (4.0, -2.75) from his first rota point (5.0, 1.4), t = 46.0 to 46.8 s; in the mutation while it picks the front door, t = 36.1 s. Not bent; the proposal is in GDD 13.14 |
| `TutorialTests.Guided_Bot_Completes_The_Loop_On_Route_A`, `Guidance_Falls_Silent_For_A_Player_Ahead_Of_It` | The same street leg of route A: "The guard saw you" at about 46 s |
| `LightingTests.Exposure_Is_Keyed_Per_Phase` | Day Street 0.1949 (band 0.20 to 0.28), Night Basement Stairs 0.0192 (floor 0.02): the batch 06 surfaces are darker than the boxes they replaced (anthracite fascia and frames, granite risers; the stair's dark skirtings and handrails). Cause not isolated per model; a lighting-package call |

## Tests changed

| Test | Why (what changed in the fiction or the level data) |
| --- | --- |
| `JewellerTests.Basement_Window_Reaches_Every_Room`, `RouteTests.Crowbar_Window_Route_...`, `LockTests.Glazing_Lock_...`, `GearRuntimeTests` (2), `HeldGearTests.Cutter_Goes_To_The_Pane_...`, `LockPassTests.Hatch_And_Window_Open_By_Hand_From_Inside_Only` | The grate is lifted before the pane is worked (13.13 #19): each first lifts it through the Bot; `LockPassTests` lifts it and checks the window is still locked |
| `BlindRunTests.Defeat`, `RecoveryTests.Front_Door_Forced_Loud` | The front door's leaf is mostly glass, and a crowbar at the glass smashes it: the bar goes to the lock stile |
| `DeterminismTests.Round` | The street spawn is in the guard's view through the glazed door (measured: made out at 44.8 s): the round is measured with the player in the alley |
| `ArtImportTests` (rows, `ReplacingBoxes` 42 to 40, swing doors) | The front door's two models are nested batch 06 models, placed by `ArchPass`; their checks are `Batch06Tests`'; the front door is still swing-checked |
| `MaterialTests.Colliders_Unchanged` (floor 10 to 5 unbatched boxes) | The batch 06 models took the render of the traversal handles and leaves that were most of those boxes (6 left) |
| `MaterialTests.Forced_Lock_Shows_Damage_And_A_Pick_Does_Not` | Unchanged: the cut-hole marks stay, without render, at the model's hole |
