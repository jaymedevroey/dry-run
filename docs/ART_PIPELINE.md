# Art pipeline (Blender)

Decision of 26-11-2026: the game ships no downloaded assets, free or paid. Every model is made in Blender from a Python
script in this repository, so it can be rebuilt and changed from text. Characters, animation and audio are outside this
pipeline. ART_BIBLE sections 9.1 and the "Outside" columns are void under this decision.

## 1. Layout

| Path | Content | In git |
| --- | --- | --- |
| `Tools/blender/drylib/` | Shared library: `geo` (parts, bevels, footprints), `materials` (surface classes), `export` (UVs, normals, FBX, metrics), `render` (Cycles rig, stats), `review` (contact sheet, model views, metrics.json), `level_l1` (L1 review set and light keys) | yes |
| `Art/Blender/<Batch>/build.py` | One build script per batch | yes |
| `Art/Blender/<Batch>/<Batch>.blend` | Written by the build | no (`.gitignore`) |
| `Art/Export/<Batch>/SM_*.fbx` | One FBX per model | yes |
| `Builds/art-review/<Batch>/round<N>/` | Review output of a round | no (`Builds/` is ignored) |
| `docs/art-review/<Batch>.md` | The reviewer's verdict per round | yes |

Nothing in this pipeline writes under `Assets/`. A later Unity package imports the FBX files and maps the material slots.

## 2. Build, render, export

Blender 5.2.1 LTS, background mode only (never a window: the PC is in use).

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
# full round: geometry, FBX, metrics, studio views, contact sheet, set shots (about 1 minute on the RTX 4090)
& $blender --background --factory-startup --python Art\Blender\Batch01_ShowroomFitout\build.py -- --round 1
# geometry, FBX and metrics only (seconds)
& $blender --background --factory-startup --python Art\Blender\Batch01_ShowroomFitout\build.py -- --round 1 --no-render
# batch 2 door refit (level data file, swing check, round3_refit views): about 1 minute
& $blender --background --factory-startup --python Art\Blender\Batch02_Doors\build.py -- --refit
# batch 2 takes about 3.5 minutes: start it detached and follow round<N>\build.log
powershell -File Art\Blender\Batch02_Doors\run.ps1 -Arguments "--round 1"
# batch 08b loot bag: cloth runs (about 5 minutes the first time, cached in Builds\bag-cache), bake, export, renders
powershell -File Art\Blender\Batch08b_LootBag\run.ps1 -Script build.py -Arguments "--round 1" -Log build
# one model's views only
& $blender --background --factory-startup --python Art\Blender\Batch01_ShowroomFitout\build.py -- --round 1 --only SM_Case_Tower_A
```

| Step | Rule |
| --- | --- |
| Units | Metres, scene unit scale 1.0 |
| Axes | Authored with Blender X = east, Y = north, Z = up (Unity X, Z, Y). FBX: forward `Z`, up `Y`, `bake_space_transform`, `FBX_SCALE_UNITS`; Unity reads Blender (x, y, z) as Unity (x, z, y), scale 1 |
| Footprint | Every model with a builder box is built inside that box; its core parts (panels, frames, glass) must meet each face within 1.5 mm. Hardware (handles, cylinders) may project as the real object does and is reported as `beyond_footprint_mm` |
| Pivot | Box pieces: plan centre of the builder box, on its base. Hinged leaves: the builder's hinge (Door root). Grille: the Shutter root (curtain bottom, centre). The world placement of every instance is in `metrics.json` |
| Grid | Extents and pivots are checked against 0.1 m and reported; the builder's footprint wins where it is off the grid |
| Bevels | Real chamfers (`bmesh.ops.bevel`, 1 segment, 0.5 to 3 mm; cushions 3 segments) on edges that catch light |
| Normals | Smooth below 40 degrees, weighted normals (face area, keep sharp) applied before export |
| UVs | Box projection in metres: props and hero props 1024 px/m (1 UV per metre on a 1024 texture), architecture 512 px/m (ART_BIBLE 7) |
| Faces | Closed solids; a face is only left out where it lies against the floor, a wall or the ceiling (`geo.cyl` caps every cylinder end that is not on the floor). No zero-thickness faces. N-gons are triangulated so every face carries tangents |
| Budgets | Prop 3 k triangles, hero prop 8 k (ART_BIBLE 7) |
| Names | `SM_<Category>_<Name>_<Variant>` (ART_BIBLE 8) |

## 3. Material contract

Every material slot is named after one ART_BIBLE section 4 surface class. Blender builds one material per class from the
3.2 albedo target and the section 4 metallic and smoothness; those node trees exist only for the review renders. The
Unity package maps the slot name to an existing art material:

| Slot | Albedo (sRGB) | Metallic | Smoothness | Unity material (`MaterialLibrary`) |
| --- | --- | ---: | ---: | --- |
| `Wood_Veneer` | `#7A573C` (grain `#6B4A32` to `#8A6345`) | 0 | 0.52 | `M_Prop` (Veneer) |
| `Stainless_Brushed` | `#B8BBBE` | 1 | 0.62 | `M_Grille` (Stainless) |
| `Steel_Painted` | `#4A4F55` | 0 | 0.42 | `M_Door` (SteelPainted) |
| `Glass_Laminated` | `#DCEDE6`, edge tint `#B9D6C9` | 0 | 0.95 | `M_Glass` |
| `Fabric_Felt` | `#2E3A4A` | 0 | 0.10 | `M_Fabric_Cloth` |
| `Galvanised` | `#A7ABAE` | 1 | 0.42 | `M_Galvanised_Shelving` |
| `Plastic_Dark` | `#2E3033` | 0 | 0.45 | `M_Device` (Plastic); section 4 has no plastic class, the library already has one |
| `Steel_Painted_Worn` | `#4A4F55`, scuffs `#3E4247`, primer chips `#7C8084` | 0 | 0.38 (hand polish up to 0.63) | New variant `M_Steel_Painted_Worn`: SteelPainted with the back-of-house wear mask (primer chips on arrises at the latch side 0.8 to 1.3 m and below 0.3 m, short foot scuffs, smoothness-only hand polish round the lever); added for batch 2 |
| `Plastic_White` | `#E2E2DC` | 0 | 0.50 | `M_Contact` (Plastic); keypad, door contacts (batch 2) |
| `Plastic_Green` | `#2E9A4E` | 0 | 0.50 | `M_BreakGlass` (Plastic); emergency door release (batch 2) |
| `Steel_Painted_Secure` | `#5A5F66` | 0 | 0.45 | New variant `M_Steel_Painted_Secure`: SteelPainted at the light end of 3.2, edges of the secure and exterior leaves (batch 2) |
| `Sign_Blue` | `#1F4E8C` | 0 | 0.50 | New variant `M_Sign_Blue` (Plastic tint): mandatory-sign blue, fire-door signs (batch 2) |
| `Fabric_Nylon` | `#3A3D42` | 0 | 0.32 | New `M_Fabric_Nylon`: 1000D coated nylon shell, 0.5 mm basket-weave detail normal (batch 8; the loot bag of 8b) |
| `Fabric_Ballistic` | `#26282B` (was `#2C2E32`, stepped to luma 40 in Batch08b round 2 so the base separates from the shell) | 0 | 0.30 | New `M_Fabric_Ballistic`: 840D ballistic base panel, 0.7 mm weave (batch 8, 8b) |
| `Fabric_Lining` | `#4E535A` | 0 | 0.34 | New `M_Fabric_Lining`: 210D lining, a step lighter than the shell; on the 8b open bag without the unique normal map |
| `Nylon_Webbing` | `#4A4E54` | 0 | 0.28 | New `M_Nylon_Webbing`: woven webbing, tape, binding and piping, 1 mm rib along UV0 u (batch 8, 8b) |
| `Zip_Coil` | `#34363A` | 0 | 0.46 | New `M_Zip_Coil`: coil zip chain, rib along UV0 u (batch 8, 8b) |

No model in batch 1 needs a unique baked texture: every surface is a tiling class on world-scaled UVs.

## 4. Review loop (rule)

| Step | Who | Output |
| --- | --- | --- |
| 1. Build a batch round | Builder agent | FBX in `Art/Export/<Batch>/`, review folder `Builds/art-review/<Batch>/round<N>/` |
| 2. Self-check | Builder agent | Looks at every image of the round before handing over (lesson 5) |
| 3. Judge | A separate reviewer agent that has read all of `docs/ART_BIBLE.md` | Approve or rework, per model and for the batch, with reasons, in `docs/art-review/<Batch>.md`, from the pictures and `metrics.json` |
| 4. Show | Integrator | Jayme sees the pictures and the verdict after every review |
| 5. Rework | Builder agent | Round N+1; at most two rework rounds per batch |

Review folder of a round:

| File | Content |
| --- | --- |
| `contact_sheet.png` | Every model of the batch, front to camera, with name, size (Unity x, y, z) and triangles |
| `<model>_34.png` | Three-quarter product view, studio cyclorama |
| `<model>_close.png` | Player view: 2.5 m in front of the front face, eye 1.65 m, Unity's 75 degree vertical field of view |
| `<model>_<side>_34.png`, `<model>_<side>_close.png` | The same two views of every other side that matters (`Model.sides`): the staff side of a case, the inside face of a door, the street side of a window display |
| `set_<view>_day.png`, `set_<view>_night.png` | The batch placed at its builder transforms in the L1 shell under the day key (ART_BIBLE 5.3) and the night key (5.2). One exposure per phase for every view: the day exposure is calibrated once on `set_showroom_day` to the 5.1 band centre, night = day + 2 stops (5.1, 6.1); each view's mean log luminance and whether it is in its 5.1 band are recorded |
| `*.jpg` | A JPG copy (quality 90, 1920 px) of every PNG |
| `metrics.json` | Per model: bounds, pivot and placements, triangles and budget, material slots, grid check, builder footprint and match, open edges, framing of each view, image statistics; `integration`: points for the Unity package |
| `door_<type>_<room>_34.png`, `door_<type>_<room>_close.png` | Batch 2 onward, assembled pieces: one door of each type in a wall stub, both faces (the room on that face in the name) |
| `detail_<type>_<room>_<part>.png` | Batch 2 round 2 onward: every handle set face and device in place, eye 1 m off its face, 28 degree lens |
| `compare_levels_BOH.png` | Batch 2 round 2 onward: the back-of-house security levels side by side at 2.5 m, eye 1.65 m, the same light |
| `door_schedule.png` | Batch 2: plan of both storeys with every door, its swing, type, lock and side, and the schedule table (`Art/Blender/Batch02_Doors/schedule.py`, Python with Pillow, run after the build; it also re-measures every image's statistics from the PNGs and writes `compare_levels_BOH`) |
| `build.log` | The run |

Cycles on the GPU (OptiX), 96 samples adaptive, OptiX denoiser, 1920 x 1080, ACES 1.3 view transform. Glass passes
shadow rays (no caustics), so lit cases are not black boxes.

## 5. Batches

| # | Batch | Content | State |
| --- | --- | --- | --- |
| 1 | `Batch01_ShowroomFitout` | Counter cases, island, tower, sales counter, window displays with showcase door, roller grille, consultation table and chairs, front door leaf and frame | Approved, round 2 (`2f03ad6`; round 1: rework, `docs/art-review/Batch01_ShowroomFitout.md`). Door refit of 26-11-2026: `SM_Door_Frame_Front_A` refitted to the new hinge root and `SM_Door_Leaf_Front_A`'s latch tongue shortened to 4 mm; the other ten models unchanged |
| 2 | `Batch02_Doors` | The other 10 doors (staff, consultation, workshop, office, staff room, stair, back, stockroom, strong room, utility) as a door system: 3 leaf types, 3 frame types, 4 ironmongery sets; card readers, maglocks, door contacts, the alarm keypad by the back door and the break-glass units as they sit on and beside the doors; door signs (staff only, secure, name plates, fire door) | Approved, round 2 (`324fbcc`; round 1: rework, `docs/art-review/Batch02_Doors.md`). Refit of 26-11-2026: hinge roots 10 mm into the opening (`drylib.level_l1.HINGE_ROOT_OFFSET`), frames, bolts and the latch guard refitted, staff room door rehung into the staff room; the level applies `Art/Export/level_door_refit.json` (review output `round3_refit`) |
| 3 | `Batch03_BackOfHouse` | Office desk, kitchen counter and kettle, workbench, parts cabinet, stock and strong room shelves, storage racking and crates, lockers, notice board | Planned |
| 4 | `Batch04_SecurityFittings` | Security (was batch 4): alarm panel, contacts (front door, roof hatch, basement window), glass-break detectors, PIR heads, cameras, fuse box, bell box; the keypad, the secure-door contacts and the break-glass units are built in batch 2. Fittings (was batch 8): light fittings, exit signs, the security downlight, display LED profiles as emitters | Planned |
| 5 | `Batch05_SafeLoot` | Safe (was batch 5): safe body, door, dial, tray stand. Loot (was batch 7): trays, watch boxes, gold case, cash box, display watch | Planned |
| 6 | `Batch06_Architecture` | Shopfront glazing system, skirting and cornice profiles, stairs and handrail, roof hatch, ladder, light-well grate | Planned |
| 7 | `Batch07_Exterior` | Facade, lamp posts, bins, van (was batch 9) | Planned |
| 8 | `Batch08_ToolsGear` | Tools and gear of GDD 8 and the loadout: lock pick, crowbar, drill, glass cutter, key cards (level 1 and 2), loot bag, torch (added 26-11-2026: the models cover everything the tutorial heist shows, not only the building) | Planned |
| 8b | `Batch08b_LootBag` | The loot bag rebuilt as simulated soft goods, same model names (`SM_Gear_Bag_Folded`, `_Open`, `_Full`): a sewn pattern meshed as one shell, Blender's cloth solver for every state (full round collision proxies of the packed L1 take, open, pressed flat and folded in thirds), decimated game shell with sewn, free and hard parts carried on the simulated surface, unique normal maps baked from the high poly (`T_Gear_Bag_<State>_N.png`, UV1). Scripts `pattern.py`, `sim.py`, `fold.py`, `surface.py`, `bagparts.py`, `assemble.py`, `build.py`, `review_bag.py`; cloth cache in `Builds/bag-cache` (not in git, rebuilt with `--resim`) | Round 2 review (`docs/art-review/Batch08b_LootBag.md`): full approved (1 m and further), open rework (a), folded usable in the loadout. Round 3 built for the last review: open with filled (not flattened) normal texels and no rim shards; folded rebuilt as a computed spiral roll of the pressed flat run (`fold.roll_spiral`); closed sewn webbing on all three; the body rests on the floor (build check); `sheets.py` makes `round<a>_round<b>_<state>`. Supersedes the three Batch08 bag FBX files, which stay in `Art/Export/Batch08_ToolsGear` until this batch is approved |
| 9 | `Batch09_Vehicles` | Vehicles of GDD 13.5 and the getaway: patrol car, police van, getaway van (batch 7's van becomes the getaway van here) | Planned |
| 10 | `Batch10_Characters` | Night guard, day guard, staff, customers, police officers, keyholder; built together with their animation, which Jayme placed later in the plan (outside this Blender pipeline until then) | Planned, later |
