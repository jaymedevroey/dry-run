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
| `Galvanised` | `#A7ABAE` | 1 | 0.42 | `M_Galvanised_Plate` (Galvanised class at a fifth of the shelving's spangle size, the security leaves' plates; door package, 26-11-2026) |
| `Plastic_Dark` | `#2E3033` | 0 | 0.45 | `M_Device` (Plastic); section 4 has no plastic class, the library already has one |
| `Steel_Painted_Worn` | `#4A4F55`, scuffs `#3E4247`, primer chips `#7C8084` | 0 | 0.38 (hand polish up to 0.63) | New variant `M_Steel_Painted_Worn`: SteelPainted with the back-of-house wear mask (primer chips on arrises at the latch side 0.8 to 1.3 m and below 0.3 m, short foot scuffs, smoothness-only hand polish round the lever); added for batch 2 |
| `Plastic_White` | `#E2E2DC` | 0 | 0.50 | `M_Contact` (Plastic); keypad, door contacts (batch 2) |
| `Plastic_Green` | `#2E9A4E` | 0 | 0.50 | `M_BreakGlass` (Plastic); emergency door release (batch 2) |
| `Steel_Painted_Secure` | `#5A5F66` | 0 | 0.45 | New variant `M_Steel_Painted_Secure`: SteelPainted at the light end of 3.2, edges of the secure and exterior leaves (batch 2) |
| `Sign_Blue` | `#1F4E8C` | 0 | 0.50 | New variant `M_Sign_Blue` (Plastic tint): mandatory-sign blue, fire-door signs (batch 2) |
| `Tool_Steel_Dark` | `#5A5D61` | 0 | 0.45 | `M_Tool_Steel_Dark` (Paint tint, wear: chips to bare steel `#9A9DA1`): black-oxide and carbide coatings, dielectric (batch 8) |
| `Paint_Tool_Black` | `#35373B` | 0 | 0.48 | `M_Paint_Tool_Black` (Paint tint, wear: chips to bare steel `#8E9195`), powder-coated forged steel (batch 8) |
| `Paint_Tool_Black_Worn` | `#35373B` | 0 | 0.48 | `M_Paint_Tool_Black_Worn`: as `Paint_Tool_Black`; the crowbar's worn-through ends come from the mask's alpha (batch 8) |
| `Anodised_Black` | `#2F3135` | 0 | 0.58 | `M_Anodised_Black` (Plastic tint, wear: chips to bare aluminium `#9A9DA1`), torch and cutter (batch 8) |
| `Aluminium_Cast` | `#A6A9AC` | 1 | 0.40 | `M_Aluminium_Cast` (Stainless tint, wear: scratches), drill slide and gearbox (batch 8) |
| `Plastic_Mid` | `#5E6268` | 0 | 0.42 | `M_Plastic_Mid` (Plastic tint, wear: scuffs), drill housings (batch 8) |
| `Rubber_Grip` | `#303134` | 0 | 0.22 | `M_Rubber_Grip`: `Stipple` map, 0.5 mm pitch, bump about 0.1 mm (batch 8) |
| `Rubber_Smooth` | `#303134` | 0 | 0.45 | `M_Rubber_Smooth`: Plastic, no stipple; the cutter's suction cup (batch 8 round 3) |
| `Zip_Coil` | `#34363A` | 0 | 0.46 | `M_Zip_Coil`: `RibU` map, a rib every 1.25 mm along UV u (the chain's length on the model's UVs) (batch 8 round 3, 8b) |
| `Nylon_Webbing` | `#4A4E54` | 0 | 0.28 | `M_Nylon_Webbing`: `Rib` map, 1 mm along v; webbing, tape, binding and piping (batch 8, 8b) |
| `Fabric_Nylon` | `#3A3D42` | 0 | 0.32 | `M_Fabric_Nylon`: `Weave` map (2 x 2 basket), 0.5 mm thread pitch; 1000D coated nylon shell (batch 8, 8b) |
| `Fabric_Ballistic` | `#26282B` (was `#2C2E32`, stepped to luma 40 in Batch08b round 2 so the base separates from the shell) | 0 | 0.30 | `M_Fabric_Ballistic`: `Weave`, 0.7 mm; 840D ballistic base panel (batch 8, 8b) |
| `Fabric_Lining` | `#4E535A` | 0 | 0.34 | `M_Fabric_Lining`: `Weave`, 0.3 mm; 210D lining, a step lighter than the shell; on the 8b open bag without the unique normal map (batch 8, 8b) |
| `Card_PVC` | `#E3E1DA` | 0 | 0.70 | `M_Card_PVC` (Plastic tint, wear at half contrast) (batch 8) |
| `Card_Print_Green`, `Card_Print_Red` | `#3F9A5A`, `#B0383A` | 0 | 0.70 | The level's `M_KeyCard1`, `M_KeyCard2` (round 1 ruling); no wear on the print (batch 8) |
| `Emissive` | `#D6C98E` | 0 | 0.50 | `M_Led` (off); `M_Led_Lit`, HDR 4 x `#FFF4E0`, where the model's torch is on (the night guard's) (batch 8) |
| `Paint_Enclosure_Grey` | `#CBD0CC` | 0 | 0.42 | New `M_Paint_Enclosure_Grey` (wear: chips to bare steel): RAL 7035 powder-coated steel and painted cast aluminium of electrical and security enclosures (alarm panel, fuse box, camera housing) and grey PVC conduit; no light-grey painted class existed (batch 4) |
| `Plastic_White_Aged` | `#D8D2BE` | 0 | 0.40 | New `M_Plastic_White_Aged` (wear: scuffs): ABS and polycarbonate of 15-year-old detectors, contacts, the bell box, conduit and trunking, yellowed from `Plastic_White`; the brief asks for yellowed plastic on the old units (batch 4) |
| `Plastic_Red` | `#B0383A` | 0 | 0.50 | New `M_Plastic_Red` (Plastic tint, wear: scuffs): safety red of the fuse box's rotary main switch handle (batch 4 round 2) |
| `Paint_Wall_Old` | `#BDB5A4` | 0 | 0.25 | New `M_Paint_Wall_Old`, no wear: the older wall paint where an older, larger fitting hung (the exit sign's halo part, 13 to 15 mm on the top and one side; widened in round 2) (batch 4) |
| `Paper_Label` | `#E6E2D2` | 0 | 0.15 | The existing LevelKit key `Paper` (aged): installer label, circuit chart, breaker labels (batch 4) |
| `Sign_Yellow` | `#E8A90E` | 0 | 0.50 | New `M_Sign_Yellow` (Plastic tint): ISO 7010 warning yellow, the electrical hazard triangle; sibling of `Sign_Blue` (batch 4) |
| `Emit_Diffuser` | `#E6E4DC` (opal, unlit) | 0 | 0.50 | New `M_Diffuser_Off`: the one off material of every switched diffuser (downlight sources, batten, LED profiles), not `Fittings.dark` (a black diffuser by day). Lit: the part's emitter names `Emit_Warm` (`Fittings.warm`, `#FFF1DC` x4), `Emit_Cool` (`.cool`, `#F4F7FF` x3) or `Emit_Display` (`.display`, `#FFF6E8` x3), lit materials only (batch 4 round 2; the three off albedos were within 3 luma). `Paint_White_Fitting` of round 1 is merged into `Plastic_White` |
| `Emit_ExitGreen`, `Emit_ExitWhite` | `#3A9A62`, `#E8E8E2` | 0 | 0.60 | `Fittings.green` (`#3DDC84` x4): the legend, the exit sign practical's only emitter; the charge LED takes it directly, always lit. A new always-lit white (`#F4FFF8` x4) for the ISO 7010 pictogram, outside the practical (batch 4) |
| `Emit_Red`, `Emit_Orange` | `#5A1F1C`, `#C46A1C` (lens, unlit) | 0 | 0.70, 0.65 | Lit: `Fittings.red` (`#FF3B2F`, standby-red) for the panel, camera and detector LEDs; `Fittings.orange` (`#FF6A00` x6) for the bell box strobe; unlit: the lens colour (batch 4) |
| `Paint_Safe_Worn` | `#5A5F66` | 0 | 0.42 | New `M_Paint_Safe_Worn`, a wear class (`DryRun/Wear Lit`): the safe's enamel (and the cash box's) at the light end of 3.2 so the safe is no black slab in its dark room; chips to bare steel on arrises and at the base, rubbed through and polished round the dial and the handle, dust on top. `Steel_Painted_Worn`'s baked door mask does not fit a free-standing body (batch 5) |
| `Paint_Safe_Interior` | `#A9ADA8` | 0 | 0.40 | New `M_Paint_Safe_Interior`, a wear class: the light grey inside enamel safes are finished in, so the open safe reads by torch light (batch 5) |
| `Gold_Polished` | `#EED39A` | 1 | 0.90 | New `M_Gold_Polished`: 18 carat yellow gold, polished: rings, chains, earrings, the watch bezels and centre links; paler and less saturated than fine gold (batch 5, round 2 value) |
| `Gold_Cast` | `#F5CC78` | 1 | 0.66 | New `M_Gold_Cast`: 999.9 fine gold as cast, frosted: the investment bars and their stamped figures; deeper yellow and rougher than the jewellery so the two read apart (batch 5, round 2 value) |
| `Fabric_Velvet` | `#3A4250` | 0 | 0.12 | `M_Fabric_Cloth` (variant at this albedo): jeweller's velvet (tray inserts, ring rolls, watch pillows, the window cuff); the review renders a grazing sheen and a bump no higher than 0.1 mm, URP Lit has no sheen (batch 5) |
| `Paper_Banknote` | `#A9B09A` | 0 | 0.14 | New `M_Paper_Banknote` (ART_BIBLE 4 Paper): generic note stock, no real design; the print is `Plastic_Dark` ink (batch 5) |
| `Aluminium_Sheet` | `#B9BDC1` | 1 | 0.48 | New `M_Aluminium_Sheet`: smooth rolled aluminium sheet, the gold case's shell and frame; `Aluminium_Cast`'s speckle reads as hammertone on sheet (batch 5, round 2) |
| `Paper_Band` | `#D6CDB2` | 0 | 0.12 | New `M_Paper_Band` (Paper): the strap round a bundle of notes, lighter than the notes so a bundle reads as one (batch 5) |
| `Steel_Temper_Blue` | `#97A0B2` | 1 | 0.55 | New `M_Steel_Temper_Blue` (Stainless tint, plain Lit): the blue temper colour next to the drilled bore, low saturation (batch 5 round 3, review R2) |
| `Steel_Temper_Straw` | `#BBAE8E` | 1 | 0.55 | New `M_Steel_Temper_Straw` (Stainless tint, plain Lit): the straw temper colour outside the blue, on the inner half of the drilled face's bare ring (batch 5 round 3) |
| `Powder_Coat_Anthracite` | `#3B4045` | 0 | 0.55 | New variant `M_Powder_Coat_Anthracite` (exterior zone): polyester powder coat on the aluminium shopfront and front door; `Wear` B weathering dirt, R chips to bare aluminium `#A6A9AC` (batch 6) |
| `Stone_Granite` | `#3A3936`, speckle `#2C2B29` to `#6E6C66` | 0 | 0.80 | New `M_Stone_Granite`: polished granite stall riser and cill; ART_BIBLE 4 has no stone class (batch 6) |
| `Glass_Crazed` | `#D3DCD8` | 0 | 0.40 | New `M_Glass_Crazed`, transparent, alpha 0.85 (the review's render value; was about 0.55), one render queue step after `M_Glass`: the fracture lines of a cracked or smashed laminated pane; `M_Glass` has no albedo to show a fracture (batch 6) |
| `Concrete_Stair` | `#959390` (`#8C8A86` to `#9E9B95`) | 0 | 0.38 | Builder key `Stairs` (Concrete): the basement flight (batch 6) |
| `Roof_Membrane` | `#4A4A4C` | 0 | 0.25 | Variant `Roof_Membrane` (Asphalt): the roof hatch's membrane upturn (batch 6) |
| `Skirting_Front`, `Skirting_Back`, `Cornice` | `#CFC9BC`, `#4A4C4E`, `#E3DFD5` | 0 | 0.45, 0.35, 0.30 | The ArtPass trim variants of the same names (batch 6 skirting and cornice kit; no new material; round 2: the wall angle takes `Cornice`) |
| `Glass_Float` | `#DCEDE6` | 0 | 0.95 | `M_Glass` (key Glass): the same clear class; its own slot so the data says the basement window is annealed float glass the cutter can cut (batch 6 round 2) |

`Glass_Crazed` sits on the same part as `M_Glass` (round 2: the crazed triangles are part of the pane's own faces, both
faces of the solid): give `M_Glass_Crazed` a higher sort priority than `M_Glass` so the crazing never sorts behind the
clear pane. Review renders of batch 6 (round 2) let diffuse rays through `Glass_Laminated` and `Glass_Float` as shadow
rays already pass (`arch_materials.thin_pane`): with refractive caustics off the shared glass node dropped every bounce
of daylight into a surface behind a pane (the door sign's dark street face in round 1).

Batch 6 reuses `Rubber_Smooth` (EPDM glazing gaskets), `Plastic_Mid` (silicone sealant), `Rubber_Grip` (nosing inserts,
brush seal), `Aluminium_Cast` (stair nosings) and `Galvanised` (handrails, ladders, grate) and carries the same `Wear`
vertex colour mask on every part (`Tools/blender/drylib/assembly.py`); its classes are added by
`Tools/blender/drylib/arch_materials.py`.

Batch 4 uses the same `Wear` mask and nested FBX (`drylib/rig.py`, the batch 8 scheme as a shared module): every part a
state switches is its own mesh with one slot, because `Practical.Show` swaps a renderer's `sharedMaterial` and gives every
listed emitter the same one; the `Emit_*` classes are the emitters (switched by a practical, or always lit where the
model's `integration` line says so). Fine print below about 5 mm cap height is drawn as ink bars and listed per model under
`printed_text` in `metrics.json` (texture content for the Unity package); larger lettering is geometry.

Batch 8 (`Art/Tools/`, nested FBX) reads the `Wear` vertex colour mask (R chips, G hand polish, B dust, A 1 - worn
through; sRGB-encoded bytes) in `DryRun/Wear Lit` (`Assets/_Project/Shaders/WearLit.shader`): URP 17.4 Lit with the mask
applied to the surface data in the forward pass, generated from the installed URP by `Tools/shaders/make_wear_shader.py`
(regenerate after a URP upgrade). Same `UnityPerMaterial` buffer in every pass, so the SRP batcher takes it (tested). No
GBuffer pass: on a deferred renderer the material draws in the forward pass and keeps its wear. Chips follow the review
nodes: noise at 420 per metre on the part's coordinates, gathered on arrises by a curvature term in place of the bevel
node. Every batch 8 class above is a wear material; on batch 8 models the shared slots take worn variants
(`Stainless_Brushed` to `M_Gear_Stainless_Brushed`, `Plastic_Dark` to `M_Gear_Plastic_Dark`, `Plastic_White` to
`M_Gear_Plastic_White`), so the level's devices and grilles are unchanged. Merged in review round 1: `Tool_Steel` into
`Stainless_Brushed`, `Card_Print_Ink` into `Plastic_Dark`, `Led_Phosphor` into `Emissive`.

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
| 4 | `Batch04_SecurityFittings` | Security (was batch 4): alarm panel, contacts (front door, roof hatch, basement window), glass-break detectors, PIR heads, cameras, fuse box, bell box; the keypad, the secure-door contacts and the break-glass units are built in batch 2. Fittings (was batch 8): light fittings, exit signs, the security downlight, display LED profiles as emitters | Round 2 built and approved, imported in Unity (round 1 rework at `0ffce57`): 14 rigged models (`SM_Sec_AlarmPanel_A`, `SM_Sec_FuseBox_A`, `SM_Sec_Camera_A`, `SM_Sec_GlassBreak_A`, `SM_Sec_PIR_A`, `SM_Sec_BellBox_A`, `SM_Sec_Contact_Window_A`, `SM_Sec_Contact_HeavyDuty_A`, `SM_Fit_ExitSign_A`, `SM_Fit_Downlight_A`, `SM_Fit_Downlight_Security_A`, `SM_Fit_Batten_A`, `SM_Fit_LEDProfile_Window_A`, `SM_Fit_LEDStrip_Island_A`), nested FBX with hierarchical LOD1 and LOD2, `Wear` mask, state parts and emitters listed in `metrics.json` with the tickets for other packages. `SM_Sec_PIR_A` is built for the level that arms interior motion (M7) and is not placed in level 1. The front door contact is batch 2's `SM_Door_Contact_A` (placement only). Run detached: `powershell -File Art\Blender\Batch04_SecurityFittings\run.ps1 -Arguments "--round 2"` (about 12 minutes; follow `Builds\art-review\Batch04_SecurityFittings\run.log`). Round 2 set views: power-cut views switch the mains lights only (the room fills stand for the baked Night probes, which a cut does not change), and each room is keyed without the camera beams ; round 2 verdict: approve (`69186c2`). In Unity (`docs/art-review/Batch04_SecurityFittings.md`): imported under `Assets/_Project/Art/Security` as nested hierarchies with their LODs (`ArtImport.Nested` keeps the LOD files nested too, so a moving part moves at every distance); `SecurityArtPass` (called by `ModelPass.Apply`) places the 30 models of `metrics.json` as the visual of the builder piece it replaces (the piece keeps its collider, sensor, interactable and transform; the model has no collider); the pass reports every placement and its offset from the box it replaces in the build report. Hooks: `FuseBoxPose` turns the door and the rotary main switch (I to O) with the power; the panel, camera status, bell box strobe and exit sign legend are practicals switching their own emitter part (`Practical.Kind.PanelLed`, `CameraLed`, `Strobe`, `ExitSign`); the downlights, battens, window profiles and the island strip switch their diffuser (`Mains`); a camera head rides under the game's `Head`, so the code's pitch and yaw turn it; the contacts' magnets ride on the window pane and the hatch lid. The exit sign's legend is green and its running man white, both always lit (battery-backed), at emission strength 1.2 (the night exposure clipped x4 to white); their materials take the realtime emissive flag, because the URP Lit import turns `_EMISSION` off under the flag `Emissive()` gives the other fittings. Roof Hatch Contact is placed 50 mm toward -x of `metrics.json` (onto the level's hatch reveal at x 1.2; the review set's opening ended at 1.25). `SM_Sec_PIR_A` is not placed in level 1 (M7). No gameplay position moves. Wear: `DryRun/Wear Lit` gained `_WearDustTint` and `_WearPolishDarken`; the batch 04 classes opt in, every batch 08 and 08b material keeps both at 0 and renders byte-identically (21 tool and bag shots compared, old shader against new). Tests: `SecurityArtTests` (power cut and guard repair through the Bot, day lighting, strobe, dead camera, mounts on their walls, wear ruling, exit sign); snapshots `ArtSnapshots.CaptureSecurity` into `Builds/Snapshots/sec_*.jpg` |
| 5 | `Batch05_SafeLoot` | Safe (was batch 5): EN 1143-1 Grade III safe, 1600 x 750 x 630 mm, door on its hinges, dial, handle, three bolt bars, drilled state, `Mount_Point` and `Drill_Scar` for the batch 8 drill; the three jewellery trays on its middle shelf (no tray stand, review round 1). Loot (was batch 7): three jewellery trays (rings, chains, earrings), display watch and its window cuff, watch box, gold bar case, cash box: 9 models, nested hierarchy, `Wear` vertex colour mask, LOD1 and LOD2 for the four over 0.3 m | Round 1 rework (`docs/art-review/Batch05_SafeLoot.md`, `8327644`); round 2 built (rework round 1 of 2: models `a0cb329` to `5238bd2`, set shots in their 5.1 bands and dial flutes `ca34fb1`), review output `Builds/art-review/Batch05_SafeLoot/round2/` with `compare_*.png` round 1 against round 2 (`compare.py`, Pillow, run after the build); round 2 verdict: rework, last round, `SM_Safe_A` only (R1 to R4); the other eight approved. Round 3 built (`SM_Safe_A` only, re-exported with its LODs; the other eight not re-exported): R1 satin black knob with 20 rounded flutes and a smaller domed cap, R2 magnet-base scuffs instead of the outline and a ragged bare ring with blue and straw temper (`Steel_Temper_Blue`, `Steel_Temper_Straw`), R3 seven short light scratches to the first coat, R4 16-sided keeps and bolts; triangles drawn per state closed 7332, drilled 7968 of 8000; markers, pivots, size, door swing unchanged. Review output `round3/` (safe studio views, `detail_dial`, the drilled door at 0.5 m by night, the trays in the safe by night, the player at 0.9 m by day and night, `compare_safe` round 2 against round 3), set views under one light setup (`light_setup` in `metrics.json`: no per-view fill scaling, one 10 W torch); round 3 verdict: approve (`9dccfde`). Debt: the polished hand-wear zone round dial and rose needs a baked mask on the door face's metre UVs (material job). Gold case 999.9 bars 100 g (four bars, 50 + 20 + 20 + 10 g; F1, GDD 8,000), cash box 1,500 (F2). Level tickets and numbers in `Art/Export/Batch05_SafeLoot/metrics.json` (`level_tickets`, `tray_positions`, `SM_Safe_A.empties_world_unity`). In Unity (`docs/art-review/Batch05_SafeLoot_UnityImport.md`): imported under `Assets/_Project/Art/SafeLoot` as nested hierarchies with their LODs; the safe's box cut to the model's footprint, no tray stand, the three trays on the middle shelf as `Loot` boxes, the open safe a body (`SafeDoor`: back wall, side walls, shelves and the leaf at 105 degrees); `ArtPass.DrillScars` switches the model's drilled parts at `Drill_Scar`, `GearMounts.DrillPoint` seats the drill on the safe's `Mount_Point`; `PreparedPlayer.TrayStand` (8.68, 13.12); GDD values kept (gold 8,000, cash 1,500); route A re-measured in GDD 13.14 |
| 6 | `Batch06_Architecture` | Shopfront glazing system, fascia, skirting and cornice profiles, wall angle, stairs and handrail, roof hatch, ladder, light-well grate, basement window | Round 2 built, for review (`feature/M6-art-b06-architecture`; round 1: rework, `docs/art-review/Batch06_Architecture.md`): 17 nested assemblies in `Art/Export/Batch06_Architecture/` with its `metrics.json`. Round 2: laminated glass states as closed solids with the crazed ring in their own faces (`common.glass_pane`), door Cut state removed (ruling 1), walkable grate 30 x 3 at 34 mm with a hasp on top and `Padlock = Removed` in L1 (ruling 2), new `SM_Shopfront_Fascia_A` with room for batch 04's bell box (ruling 3), new `SM_Window_Basement_A` (annealed, Intact / Cut / Broken, vent Closed / Ajar / Open; ruling 4), hatch `Lid = Ajar` and a roof-side lever that shows the latch (ruling 5), new `SM_Trim_WallAngle_A` for the tile-grid rooms, `SM_Trim_Cornice_Back_A` approved but not laid (ruling 6). Level changes in each model's `integration` (front door leaf and frame, hatch upstand, flush grate, basement window, fascia and bell box) Round 2 verdict: approve (`def8870`). In Unity (`docs/art-review/Batch06_Architecture_UnityImport.md`): imported under `Assets/_Project/Art/Architecture` as nested hierarchies, placed by `Editor/ArchPass.cs` (the front door through the door rows of `ModelPass`, `level_door_refit.json` now naming `Front_B`); models with moving or state parts keep LOD0 only; states driven by `PaneStates`, `WindowStates`, `HatchStates`, `LockParts`, `PhaseSign`; trims laid as stretched 2 m lengths (no corner pieces or end stops yet), `SM_Trim_Cornice_Back_A` not laid; gameplay: glazed front door (sight through its panes, laminated, no cut), the grate as the basement window's gate, the cut hole noticed at the pane, the hatch upstand and its ajar state; snapshots `Builds/Snapshots/b06_*` (`ArchSnapshots.Capture`) |
| 7 | `Batch07_Exterior` | Facade, lamp posts, bins, van (was batch 9) | Planned |
| 8 | `Batch08_ToolsGear` | Tools and gear of GDD 8 and the loadout: lock pick set, crowbar, magnetic drill, bit case, glass cutter, key cards (level 1 and 2), loot bag (folded, open, full), torch: 11 models, nested hierarchy with grip, use and mount points, LOD1 and LOD2 for the six over 0.3 m, a `Wear` vertex colour mask | Round 1 and 2 rework, round 3 fixes without review (`5f7c406`; `docs/art-review/Batch08_ToolsGear.md`): torch, cards, drill and bit case approved; crowbar, lock pick set and cutter finished by the round 3 list; the three bags `in-repo placeholder`, rebuilt as `Batch08b_LootBag` with the same names. In Unity (`docs/art-review/Batch08_ToolsGear_UnityImport.md`): imported under `Assets/_Project/Art/Tools` with the batch's `metrics.json` (`Art/Export/Batch08_ToolsGear/`), worn in `DryRun/Wear Lit`; in the level where a stand-in was (the staff room's level 1 card, the night guard's belt card and torch); the drill, bit case and cutter shown in use by the gear presenter (`feature/M6-gear-runtime`). Bags: `SM_Gear_Bag_Folded` in the game is still this batch's scripted model (`in-repo placeholder`, Batch08b round 3 ruling); `_Open` and `_Full` were replaced by batch 08b's at the 08b import |
| 8b | `Batch08b_LootBag` | The loot bag rebuilt as simulated soft goods, same model names (`SM_Gear_Bag_Folded`, `_Open`, `_Full`): a sewn pattern meshed as one shell, Blender's cloth solver for every state (full round collision proxies of the packed L1 take, open, pressed flat and folded in thirds), decimated game shell with sewn, free and hard parts carried on the simulated surface, unique normal maps baked from the high poly (`T_Gear_Bag_<State>_N.png`, UV1). Scripts `pattern.py`, `sim.py`, `fold.py`, `surface.py`, `bagparts.py`, `assemble.py`, `build.py`, `review_bag.py`; cloth cache in `Builds/bag-cache` (not in git, rebuilt with `--resim`) | Round 2 review (`docs/art-review/Batch08b_LootBag.md`): full approved (1 m and further), open rework (a), folded usable in the loadout. Round 3 built for the last review: open with filled (not flattened) normal texels and no rim shards; folded rebuilt as a computed spiral roll of the pressed flat run (`fold.roll_spiral`); closed sewn webbing on all three; the body rests on the floor (build check); `sheets.py` makes `round<a>_round<b>_<state>`. Supersedes the three Batch08 bag FBX files, which stay in `Art/Export/Batch08_ToolsGear` until this batch is approved Round 3 final: Full approved (1 m and further), Open `in-repo placeholder` (ships from 8b), Folded `in-repo placeholder` (batch 08's ships, the 8b roll does not). In Unity (`docs/art-review/Batch08_ToolsGear_UnityImport.md`, "Batch 08b in the game"): `SM_Gear_Bag_Full` and `_Open` with their LODs under `Assets/_Project/Art/Tools` (same GUIDs), entries of `Art/Export/Batch08_ToolsGear/metrics.json` replaced by 8b's round 3 entries (copied to `Art/Export/Batch08b_LootBag/metrics.json`); `T_Gear_Bag_Full_N`, `_Open_N` as normal maps on UV1 through `DryRun/Wear Lit` `_BAGNORMALMAP` (per-bag variants `M_<slot>_Gear_Bag_<State>` of `Fabric_Nylon`, `Fabric_Ballistic`, `Nylon_Webbing`); shown by the gear presenter where loot is taken and on the workshop bench views |
| 9 | `Batch09_Vehicles` | Vehicles of GDD 13.5 and the getaway: patrol car, police van, getaway van (batch 7's van becomes the getaway van here) | Planned |
| 10 | `Batch10_Characters` | Night guard, day guard, staff, customers, police officers, keyholder; built together with their animation, which Jayme placed later in the plan (outside this Blender pipeline until then) | Planned, later |
