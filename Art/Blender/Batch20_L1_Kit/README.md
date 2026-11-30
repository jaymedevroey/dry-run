# Batch20_L1_Kit: the L1 building kit

`Tools/blender/drylib/kit_l1.py` (import as `from drylib import kit_l1 as K`). Materials: `mats = MAT.build_l1()`
builds every class plus the kit slots; `MAT.set_l1_emission(mats, "night")` lights the two `Emit_*` slots for review.
Weathering is in the materials: an optional vertex colour attribute `Weather` on any mesh adds soot (R) and moss or
algae (G); the quay's algae band also follows object z below -0.5 m (coping at 0), slate moss grows below z 7.8 m.
Every function draws into a `geo.Model` `m` in its current frame and returns a dict (`slots`, and `opening`, `lit`,
`pitch_deg`, `top` or `outlet_y` where named). Facade frame: u along the wall left to right seen from outside, outer
face at y = 0, wall into +y, z up from the pavement; push it with `with K.at(m, K.facade_frame(a, b)):` where a and b
are the plan ends (level x, z) of the outer face, a on the left seen from outside. Roofs use the front wall's frame:
ridge along u, front wall face y = 0, back wall face y = depth. Openings come from the JSON with
`K.opening_from_json(o, a, b)`. Proof of use: `build.py` (B06), `-- --round N [--no-render]`.

| Function | What it makes | Slots |
| --- | --- | --- |
| `new_model(name, role="", kind="architecture")` | A `geo.Model` for a building (512 px/m UVs, budget `export.BUDGET["architecture"]` 24 k) | |
| `facade_frame(a, b, z=0)`, `at(m, matrix)`, `u_along(a, b, p)`, `opening_from_json(o, a, b)`, `Opening(u, width, sill, head)` | Frames and openings | |
| `realize(m, collection, mats)` | UVs, normals, the Blender object (`export.finish`) | |
| `wall(m, length, height, openings=(), material="brick", t=0.30, z0=0, u0=0, skip=())` | Solid wall with the openings cut through: jambs, heads and beds are the reveals. material `brick`, `render_buff`, `render_white`, `ashlar`, `stone`, `quay` or a slot | `Brick_RedBrown`, `Render_Buff`, `Render_White`, `Stone_Ashlar_Buff` |
| `gable_wall(m, depth, eaves_z, ridge_z, material="brick", t=0.30, u=0, inward=True)` | Gable triangle above the eaves at u | wall slot |
| `plinth(m, u0, u1, height=0.35, proj=0.03)` | Stone plinth band | `Stone_Dressed` |
| `quoins(m, u, z0, z1, side="left", course=0.30, long=0.45, short=0.25, proud=0.025, wrap=True)` | Raised alternating quoins at a corner, turning onto the return | `Stone_Dressed` |
| `string_course(m, u0, u1, z, height=0.22, proj=0.08, returns=(True, True))` | Moulded string course (bed mould, corona, weathering) | `Stone_Dressed` |
| `cornice(m, u0, u1, z, height=0.50, proj=0.40, gutter=True)` | Stone cornice with a stone gutter (lip and lead-lined channel); returns `top` | `Stone_Dressed`, `Lead_Sheet` |
| `stone_head(m, u, width, head, depth=0.22, ears=0.10, keystone=False)`, `stone_sill(m, u, width, sill, proj=0.06)` | Lintel and projecting sill of an opening | `Stone_Dressed` |
| `architrave(m, u, width, sill, head, band=0.15, keystone=True)` | The jeweller's raised window surround with keystone and sill | `Stone_Dressed` |
| `sash_window(m, u, sill, size="M", width=None, height=None, lit=False, dress="blind", head="stone", keystone=False, sill_stone=True, head_depth=0.22)` | Sash 2 over 2, sizes `SASH` S 0.75 x 1.20, M 0.90 x 1.40, L 1.05 x 1.80: box frame 0.10 back, two sashes, meeting rail, glazing bars, glass, stone head and sill, room box behind (lit: glowing; dress `blind`, `curtain`, `("blind", fraction)` or None) | `Timber_Painted_Light`, `Glass_Window`, `Stone_Dressed`, `Emit_Window_Warm` (lit) or `Timber_Painted_Dark` (dark), `Fabric_Felt` (curtain) |
| `casement_window(m, u, sill, width=0.60, height=0.90, lights=2, lit=False, dress=None, head="stone")` | Small casement, 1 or 2 leaves with a bar | as sash |
| `dormer(m, u, depth, eaves_z, ridge_z, width=1.10, height=1.25, setback=0.35, lit=False, side="front", length=0)` | Dormer on a `gable_roof` slope: slate-hung cheeks, timber face, casement, slate gable roof, clay ridge, lead apron | `Slate_Roof`, `Timber_Painted_Dark`, `Lead_Sheet`, `Clay_Ridge`, window slots |
| `rooflight(m, depth, eaves_z, ridge_z, u, up, width=0.55, height=0.80, side="front", length=0)` | Cast-iron rooflight on a slope, `up` m above the eaves | `Cast_Iron_Black`, `Glass_Window` |
| `roof_slope_frame(depth, eaves_z, ridge_z, side="front", length=0)` | (Matrix, slope length, pitch) of a slope: x along the eaves, y up the slope, z out | |
| `shopfront(m, u, width, sill, head, fascia=0.50, pilaster=0.28, mullions=2, transom=0.40, lit=False, dress=None)` | Timber shopfront: panelled stall riser, pilasters with consoles (outside u..u+width), fascia, cornice with lead top, frame, mullions, transom lights, large pane, room box | `Timber_Painted_Dark`, `Lead_Sheet`, `Glass_Window`, `Emit_Window_Warm` or `Timber_Painted_Dark` |
| `door_glazed_pair(m, u, width=1.1, height=2.1, transom=0.45)` | The jeweller's pair of glazed leaves with long pulls under a transom light (opening height + transom) | `Timber_Painted_Dark`, `Glass_Window`, `Stainless_Brushed` |
| `door_shop(m, u, width=1.0, height=2.1, transom=0)` | Part-glazed shop door, pull bar, step | `Timber_Painted_Dark`, `Glass_Window`, `Stainless_Brushed`, `Stone_Dressed` |
| `door_panelled(m, u, width=1.0, height=2.1, panels=4, fanlight=0, surround="stone", knocker=True)` | Panelled house door (4 or 6 panels), fanlight, stone architrave with hood, step | `Timber_Painted_Dark`, `Stone_Dressed`, `Cast_Iron_Black`, `Glass_Window` |
| `boarded_opening(m, u, width, sill, head, battens=2)` | Plywood sheet and battens over an opening | `Boarding_Ply` |
| `wall_lamp(m, u, z, lit=False, arm=0.32)` | Bracket lantern; its glass is the emitter | `Cast_Iron_Black`, `Emit_Lamp_Warm` |
| `gable_roof(m, length, depth, eaves_z, ridge_z, overhang=0.20, verge=0.08, t=0.06, ridge=True, ends=("plain", "plain"), wall_material="brick")` | Slate gable roof sheet, soffits, clay ridge; ends `plain`, `gable` (gable wall) or `coped`; returns `pitch_deg` | `Slate_Roof`, `Timber_Painted_Dark`, `Clay_Ridge`, wall slot |
| `coped_gable(m, depth, eaves_z, ridge_z, u, inward=True, material="brick", rise=0.25)` | Gable parapet with stone kneelers and coping | wall slot, `Stone_Dressed` |
| `hip_roof(m, length, depth, eaves_z, ridge_z, overhang=0.20, ends=("hip", "hip"), ridge=True)` | Solid slate hip roof (hip or gable per end), ridge and hip tiles, soffit underside | `Slate_Roof`, `Clay_Ridge`, `Timber_Painted_Dark` |
| `lead_valley(m, p0, p1, width=0.35)` | Lead valley or flashing strip | `Lead_Sheet` |
| `chimney(m, x, y, base_z, top_z, width=1.20, depth=0.60, pots=4, material="brick")` | Brick stack, two oversailing courses, flaunching, 2, 3, 4 or 6 clay pots | `Brick_RedBrown`, `Stone_Dressed`, `Clay_Pot` |
| `gutter(m, u0, u1, z, proj=0.0, size=0.115)` | Cast-iron U gutter, top at z, in front of y = -proj; returns `outlet_y` | `Cast_Iron_Black` |
| `downpipe(m, u, z_top, z_bot=0, off=0.05, gutter_y=None)` | Downpipe with ears, shoe and offset bend to the gutter | `Cast_Iron_Black` |

Proof: `SM_L1_Kit_TerraceHouse1` (B06, openings O21 to O25, roof, rooflight, chimney with 4 pots), 6 k triangles,
pivot at the footprint centroid (level 2.305, 0, 18.2), yaw 0, in `Art/Export/Batch20_L1_Kit/placement.json`.

## Texture sets for Unity (`bake_textures.py`)

`blender --background --factory-startup --python Art\Blender\Batch20_L1_Kit\bake_textures.py -- [--only A,B] [--proof N] [--no-maps]`
(about 10 minutes for all 30 sets, CPU only). Writes `Art/Export/Batch20_L1_Kit/Textures/T_L1_<Slot>_{Albedo,Normal,Mask}.png`
and `manifest.json` (tile size in metres, tiling axes, smoothness dry and wet per slot). The node graphs are not baked
in Cycles (their noise is not periodic): the script draws the same recipes with periodic noise, so every set tiles.
Albedo sRGB with the slot's albedo as its mean (use `_BaseColor` white); normal OpenGL Y+; mask R metallic, G AO,
B wetness (ground: standing water; walls, roofs: porosity), A smoothness. `Weather_Grime` (linear multiply map) and
`Weather_Moss` are the sets for the `Weather` vertex colour R and G. `--proof N` renders each set on a flat wall or
floor (node graph, baked 4 m, baked 3 x 3 tiles, concept crop) to `Builds/art-review/Batch20_L1_Kit/bake_round<N>/`.

UVs of the L1 meshes (measured on the exported FBX): box projection in metres per face, 0.5 UV per metre on
architecture and ground meshes, 1.0 on props; walls have v up. Material tiling = 1 / (tile_m x UV per metre).

Interior sets (--interior bakes only these; --proof-int N renders each from the baked maps alone on a flat 3 x 3 m
wall or floor, at 3 x 3 tiles and 0.5 m close, with a 1.75 m figure or a 1 m / 0.2 m ruler, to
Builds/art-review/Batch20_L1_Kit/int_round<N>/): Plaster_Int_White, Plaster_Int_Staff, Floor_Terrazzo (mask R =
the brass strips, metallic), Floor_Vinyl, Floor_Boards, Wood_Veneer, Fabric_Linen, Fabric_Velvet_Navy,
Fabric_Rug, Leather_Brown; manifest entries carry "interior": true and smoothness wet = dry. Grain and boards run
along V. Mask B indoors is 0 or a little dirt under 0.4 (never a puddle). Timber_Painted_Dark and _Light carry no
chips: brush marks along V and a soft rubbed band at v 0.0 to 0.15 of their 1 m tile (hand height over a floor at v = 0).
Contact sheet of a proof round: `make_int_sheet.ps1 -Dir Builds\art-review\Batch20_L1_Kit\int_round<N> -Out <jpg>`.
