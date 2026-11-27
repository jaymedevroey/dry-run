# Batch08b_LootBag: art review

Reviewer: separate agent, not the builder. Read against `docs/ART_BIBLE.md` (9.1 and the "Outside" columns void),
`docs/ART_PIPELINE.md` (section 4 and the 8b row), every round of `docs/art-review/Batch08_ToolsGear.md` (the three
scripted bags and why they were sent to a rebuild), the standard of `Batch01_ShowroomFitout.md`, and GDD 8 (bags,
encumbrance, loadout) and 13.13 #17 (the level 1 take is one bag). Material: `Builds/art-review/Batch08b_LootBag/round1/`
at `8c97514` (all 36 JPGs, `metrics.json`, `build.log`). I also opened the three exported normal maps
(`Art/Export/Batch08b_LootBag/T_Gear_Bag_<State>_N.png`), which the builder had not. Image names below are that folder's
JPGs.

## Round 1 (27-11-2026)

**Batch verdict: rework.** The method is the right one and the full bag proves it. Next to batch 08 it is the only state
that is clearly better: the side panels wrinkle like coated nylon, the handles are loops that meet at a grip wrap over the
zip, the harness runs down the sides and the proportions are those of a 95 L holdall. But it is not yet something I would
put in the player's hands. It reads as a box with a bag skin on it. The webbing shows black holes in every material
render. The top edges carry torn-looking shards. The take does not read through the fabric. The open and folded states are
worse than the scripted ones they replace. The open bag reads as a crumpled tarp, not an open bag that loot goes into. The
folded bag reads as a crushed, torn pack. Both carry a broken normal-map bake: 12 and 17 percent of their texels are
garbage. These two states are beyond what a second run of the same setup can fix. Each needs a changed method, given
below.

### Verdicts per model

| Model | Verdict | Main reason (image) |
| --- | --- | --- |
| SM_Gear_Bag_Full | rework | Better than batch 08: real fabric on the side panels, loop handles to a grip wrap, a duffel's proportions (`compare_full`, `_side`, `_clay`). But: black slots in the strap and at both handle roots (`_34`, `_detail_handle_root`, `_detail_d_ring`; gone in `_clay`, so it is shading, not holes). Torn-looking shards and a box-lid overhang where the top panels meet the end panels (`_side`, `_detail_d_ring`). The harness stands off the shell with a dark gap and kinks in zigzags (`_detail_handle_root`, `_34`). Flat panels and hard vertical edges with no box corner and no sag: the take does not read (`_side`, `_end`, `_with_take`). Width 392.9 mm fails the 3 percent rule |
| SM_Gear_Bag_Open | rework (new setup) | Reads as a crumpled heap 155 mm high, not as an open bag (`compare_open`, `_34`, `_end`, `_side`). The mouth is closed (23 mm), so loot has nowhere to go. The inside is covered in pale squares and black blotches (`_inside`, `_top`, `_vm`; gone in `_clay`). The normal map is 12 percent garbage. Webbing tabs stand on edge, the handles lie flat on the floor. Worse than the batch 08 open bag, which at least read as open |
| SM_Gear_Bag_Folded | rework (new method) | Reads as crushed, torn scrap: ragged shard edges all round, webbing strips standing on edge, handles as bent boards, black voids (`compare_folded`, `_34`, `_end`, `_vm`, `_clay`). There is no roll at the folds (`_end` and `_side` show a flat slab), and the strap does not read as wrapped round it. In `loadout_layout` it is the one item that looks like rubbish. Worse than the batch 08 folded bag |

### The three comparison sheets (question 1)

| Sheet | Cloth with weight? | Better than batch 08, or only different? |
| --- | --- | --- |
| `compare_full` | Partly. The sides hang and crease, and the strap curves to the floor with weight. The top is a flat lid, the ends are flat boards with hard vertical edges, and the handles stand up in an arch | Better in material and construction, and closer to the real bag. But it trades batch 08's soft cushion for a box, and it adds shading defects batch 08 did not have |
| `compare_open` | Yes, too much: the empty shell collapsed flat under its own weight | Worse. Batch 08's open bag read as an open bag from across the room. This one reads as a dropped tarp with straps |
| `compare_folded` | No. It is a flat sheet folded by a transform, so the layers clash and leave shards | Worse. Batch 08's slabs read as a folded pack. This reads as crushed packaging |

### Change lists (most important first)

**Shared: bake and shading** (behind the black slots, the pale squares and part of the "torn" look in all three states)

| # | Change | Seen in |
| --- | --- | --- |
| S1 | The normal maps hold tangent-space normals pointing into the surface (blue channel under 128): Full 1.3 percent of texels, Open 7.6 percent, Folded 13.8 percent. On top of that, Open has 12 percent and Folded 17 percent garbage texels (blue under 192, not flat). On Full they are the small rectangular webbing islands, which match the black slots in the strap and handle roots. On Open and Folded they cover whole panels. Rebake with a cage or a maximum ray distance of 3 mm at most, so the ray cannot reach another cloth layer. Bake each sub-mesh (shell, lining, webbing) against its own high poly only. Add a check to `metrics.json`: 0 texels with blue under 128 in every map. Open each map as an image before handing over | `T_Gear_Bag_*_N.png`; `SM_Gear_Bag_Full_34`, `_detail_handle_root`, `SM_Gear_Bag_Open_inside` |
| S2 | Webbing, binding and rim faces with collapsed UV1 (`bagparts.COLLAPSED`) read whatever the bake left at one texel. Give every face that carries a fabric slot a real UV1 island. Otherwise give those faces a material variant without the unique normal map | `_detail_handle_root`, `_detail_d_ring` |
| S3 | The open bag's lining shares the shell's UV1 (`bagparts.py`), so it gets the outside's baked folds through an inward-facing tangent frame. Give it its own UV1 islands and its own bake. Keep it at least 4 mm inside the shell at the coarse shell step, so the two layers never cross: the pale squares look like crossing layers | `SM_Gear_Bag_Open_inside`, `_top` |
| S4 | Wear: none reads at 1.5 m. The base is not scuffed or dusty, there is no faded strap patch, and the five loose threads only show at 0.3 m (`_detail_base_corner`). Batch 08's tech ticket still stands: URP does not read the `Wear` vertex colour, so the game will show none of it. Make the scuffing on the ballistic base (bottom 80 mm, both ends, 30 to 60 percent of the area) and the hand polish on the grip wrap strong enough to read in `_34` | `SM_Gear_Bag_Full_34`, `_side` |

**SM_Gear_Bag_Full** (one more simulation round can fix it)

| # | Change | Seen in |
| --- | --- | --- |
| 1 | S1, S2: no black slot anywhere on the strap, handles or harness in any material render | `_34`, `_end`, `_detail_d_ring`, `_detail_base_corner`, `_detail_handle_root` |
| 2 | Top-to-end-panel seam: remove the shards at all four top corners. The piping should be a round cord about 5 mm across, sewn into the seam. It should not be a flat flange that overhangs the end panel like a lid. Same at the base, where the piping reads as a thin plate standing off the bottom edge | `_side`, `_end`, `_detail_d_ring`, `_detail_base_corner` |
| 3 | Make the take read. Lower the pressure, or shrink the proxies' grow, so the shell closes onto the boxes. Three box corners or edges 10 to 20 mm proud on the side and top panels. The top sags 10 to 15 mm along the zip into the 10 mm gap over the gold bar case. The end panels round off and lose the hard vertical edges (corner radius 40 mm or more as loaded). Fabric between box corners drapes in shallow diagonal folds | `_side`, `_end`, `_top`, `_with_take` |
| 4 | Harness: sewn flat onto the shell, with no dark gap (contact within 1 mm along its length) and no zigzag kinks. Box-X tacks where it passes the handle roots and the base. It must run under the base, not stop at the base wrap | `_detail_handle_root`, `_34`, `_side` |
| 5 | Width to 394 mm or more (3 percent of 406). It fails by 1.3 mm (392.9). The change in #3 that rounds the ends will move it; check it after #3, not by scaling | `metrics.json` |
| 6 | Handles: lying over the top, both loops falling to the grip wrap and the wrap closed round both. Today they cross in a figure 8 over a rigid block (`_detail_zip`) and stand as an arch with the apex 430 mm above the floor (`_34`, `_clay`). Handles about 25 mm above the shell at most. Grip wrap: soft, 2 to 3 mm thick, wrapped round both handles, not a solid bar. At least 24 segments per handle loop: they read faceted at 0.3 m | `_detail_zip`, `_34`, `_vm` |
| 7 | Snap hook: forged hook with a sprung gate, eye at 12 or more segments (it is an octagon) and a swivel. D-ring visible on its tab | `_detail_d_ring` |
| 8 | The base sits 4.6 mm below the floor (bounds min y -0.0046). Pivot on the base, nothing below 0 except where the fabric meets the floor | `metrics.json` |

**SM_Gear_Bag_Open** (a new sim setup: retuning the same run will not make it read as open)

| # | Change | Seen in |
| --- | --- | --- |
| 1 | Method. Simulate the open bag partly loaded and held open. Put a low collision proxy in the base, for example the cash box and one watch box (about 150 mm high), so the bag keeps a floor and some wall. Pin the two zip edges to an opening frame that you animate out to a mouth of at least 250 x 500 mm. Then release the frame with a goal stiffness, so the edges keep their shape while the walls slump. Self-collision on. The walls should stand 200 to 300 mm with a slump of 40 to 80 mm. The inside is visible from 1.65 m eye height at 1.5 m distance, with lining and loot both reading. The proxy is collision only and is not exported: the exported bag is empty, but it keeps the shape the proxy gave it, as a bag that has been used does | `compare_open`, `_34`, `_end` |
| 2 | S1, S3: no pale squares and no black blotches on the lining or shell | `_inside`, `_top`, `_vm` |
| 3 | Shell step 30 mm or less (it is 42.1). Take the triangles from the webbing (#5) | `_wire` |
| 4 | Handles in a believable rest: one lying out over each side wall to the floor, not standing on edge. No webbing tab on edge at the mouth | `_34`, `_clay` |
| 5 | Triangles: webbing 3192 and hardware 1300 against a shell of 1544 plus 1600 of lining. Webbing under 2000 (single-sided ribbon with a 2 mm edge, fewer segments on straight runs) and hardware under 900. Put the rest into the shell | `metrics.json` |
| 6 | The bag reaches 17 mm below the floor (bounds min y -0.0171). Fix it | `metrics.json` |
| 7 | `_inside` aimed at the mouth along the opening: binding, zip tape, lining and the floor of the bag in one lit frame | `_inside` |

**SM_Gear_Bag_Folded** (a new method: the computed fold of a flat sheet cannot give rolls)

| # | Change | Seen in |
| --- | --- | --- |
| 1 | Method. Simulate the fold, do not compute it. Fold the pressed flat bag in thirds with animated hinge colliders (or rotating pin groups), self-collision on, so each fold forms a real roll of 15 to 25 mm radius. Duffels are often rolled instead: rolling round a cylinder collider is an equal choice and may read better. The webbing (harness, handles) must be in the cloth as a stiffer vertex group, not carried on afterwards as rigid strips: carried strips cannot follow a fold and leave the shards and standing edges seen now. Then solve the strap as a rope wrapped once round the pack, pulling it in 5 to 8 mm, buckled | `compare_folded`, `_34`, `_end`, `_wire` |
| 2 | No ragged edge and no shard anywhere on the outline. Every visible outline is a fold, a seam with piping, or a bound edge | `_34`, `_top`, `_clay` |
| 3 | Handles lie flat on the top layer, curved, at most 10 mm proud (`handles_apex_above_floor` is 77 mm on a 65 mm pack now). Zip line and pulls visible on the top layer. End D-ring and snap hook tucked under the strap, not sticking out past the outline (`_top`, `_vm`) | `_34`, `_top`, `_vm` |
| 4 | S1: 13.8 percent inverted texels | `T_Gear_Bag_Folded_N.png` |
| 5 | Triangles: webbing 4196 against a shell of 2460. Shell first: step 25 mm or less, webbing under 2000 | `metrics.json` |
| 6 | Size: about 360 to 420 x 280 to 320 x 80 to 110 mm when folded in thirds with rolls (now 521 x 65 x 305, which is the flat press, not a fold) | `metrics.json` |

**In-use set** (set dressing and shots)

| # | Change | Seen in |
| --- | --- | --- |
| 1 | Carried: the bag does not read as carried. It sits on the floor beside a black slab, the handles lie on the top with no hand, and the slab fills a fifth of the frame (19 percent crushed by day, 13 percent at night). Night mean 0.013 is under the 0.02 floor. Lift the bag so its base is 300 to 400 mm off the floor, hang it from the handles with the handles taut to a hand point, and frame from eye height 1.65 m looking down at the right hip. The capsule out of frame or behind the bag. Night inside 0.02 to 0.05 | `use_bag_carried_night`, `use_bag_carried_day` |
| 2 | Carried states need a hanging shape: a full bag carried by its handles sags between the handle roots and bulges at the base. Either a fourth model (`SM_Gear_Bag_Full_Carried`, the same full run hung from the handle roots) or a ruling from design that the carried view never shows the bag. Design ticket, not the builder's call | `use_bag_carried_day` |
| 3 | Set-down by the safe: good read. Keep it, and add the open bag at `Use_Point` beside the open safe with a tray going in, which is the shot that proves the open state | `use_bag_by_safe_night` |

### Use and tone (question 3)

A crew's used bag needs a scuffed and dusty base, polish on the grip, a faded strap and frayed webbing ends. None of
these reads at the distances the game shows the bag. The loose threads are visible only in `_detail_base_corner`. The
ragged edges of the open and folded states read as damage, not use, and that is the wrong story: a crew's bag is worn,
not torn. Shading change S4.

### Values and materials (question 4)

| Point | Ruling | Seen in |
| --- | --- | --- |
| Albedo | All five fabric classes inside 40 to 235: Fabric_Ballistic `#2C2E32` (luma 46), Zip_Coil `#34363A` (54), Fabric_Nylon `#3A3D42` (60), Nylon_Webbing `#4A4E54` (77), Fabric_Lining `#4E535A` (82). No new class: accepted | `Tools/blender/drylib/materials.py` |
| Night read | Holds where it counts. Under the torch by the safe, the full bag reads as a holdall: silhouette, lighter webbing harness and handles, the zip line (mean 0.0295, inside the strong room band 0.02 to 0.05) | `use_bag_by_safe_night` |
| Near-black separation | Webbing against shell: yes, by day and at night. Ballistic base against shell (14 luma): seen in no image, day or night. Either give the base a texture break the eye can find (the weave at 0.7 mm already differs) or step it to `#26282B` (luma 40). Lining against webbing (82 against 77): no separation needed, they never meet in view | `_side`, `use_bag_by_safe_day` |
| Day | By the safe under the batten: reads, 0.116 (the strong room by day is lit only when staff go in; accepted as a review key, as in Batch08) | `use_bag_by_safe_day` |
| Exposure of the studio views | Not checked against 5.1 by the builder; studio views are not reference stand points, so no ruling | `build.log` |

### Numbers

| Check | Result | Ruling |
| --- | --- | --- |
| 3 percent rule, full shell against the 711 x 406 x 406 class | 727.7 x 392.9 x 418.1 mm: +2.35, -3.22, +2.97 percent | Fails on width by 1.3 mm. Rework, Full #5. Length and height pass, but both are near the limit. Do not fix width by scaling: the shape change of Full #3 is where it moves |
| Pattern tube cut at 645 mm (-9.3 percent) | Deliberate, so the domed end panels bring the loaded bag to the class length | Accepted. The reference is the outside of the loaded bag, and real duffel patterns are cut to the sewn and loaded size, not to the catalogue figure. The note in `metrics.json` says why. The same cut serves all three states, which keeps them one bag |
| Volume | Full shell encloses 95.0 L, the packed take is 78.55 L (83 percent) | Accepted. The 79.5 L of the brief included a piece the builder boxes do not have; the display watch is one watch, not a box, and fits in a corner. With 16 L of slack the top must sag (Full #3), which today it does not |
| Triangles (budget 8000) | Full 7864 (shell 3708, webbing 3028, hardware 1128). Open 7636 (shell and lining 3144, webbing 3192, hardware 1300). Folded 7784 (shell 2460, webbing 4196, hardware 1128) | Within budget, wrongly spent. Webbing takes 39 to 54 percent. The shell, which carries the silhouette and the folds, is starved on Open (42.1 mm step) and Folded (33.7 mm). Webbing under 2000 and hardware under 900 per state; the shell gets the rest |
| LODs | 50 and 25 percent on all three, as ART_BIBLE 7 | Counts only, not rendered: not judged |
| Mesh faults | 0 open edges, 0 non-manifold edges, 0 faces under 0.01 mm2, 0 zero-area faces on all nine sub-meshes | Accepted. But the shards and standing edges are geometry the fault checks do not catch: a clean mesh, not a clean model |
| Bounds against the floor | Full min y -4.6 mm, Open -17.1 mm, Folded +0.8 mm | Full #8, Open #6 |
| Textures | One 2048 tangent-space normal map per state on UV1 at 1280 px/m; UV0 tiling classes at 1024 px/m | Size and density accepted (ART_BIBLE 7: 1024 or 2048). Content fails (S1) |
| FBX | Round trip 0.0 mm on bounds and empties, UV layers and `Wear` kept, slots as listed, on all three | Accepted (Blender re-import only) |
| Use points | Full `Use_Point` on the zip at 414 mm, `Grip_R` on the grip wrap; Open `Use_Point` 17 mm above the bag floor | Right places. The open bag's point only works once the mouth is open (Open #1) |

### Rulings on the builder's stated weak points

| Builder's point | Ruling |
| --- | --- |
| Open bag flat and the mouth does not read as open | Agreed, and it is the main fault of the batch: Open #1 |
| Handles bunch at the mouth (open) | Agreed: Open #4 |
| Unexplained light patches on the lining | Found: crossing lining and shell layers plus the shared UV1 and a bake that hit other layers (S1, S3) |
| Folded: flat pack, stiff webbing strips, edges that look torn | Agreed. The cause is the method (Folded #1), not the tuning |
| Full: boxy, about 10 mm air over the gold bar case | Agreed: Full #3 |
| Strap slide reads as black slots | Partly. The slide itself reads (`_detail_base_corner`). The black slots are elsewhere on the strap and at the handle roots, and come from the bake (S1, S2) |
| Full bag handles stand as an arch | Agreed: Full #6 |
| Carried shots use a capsule; `_vm` views have no hands | The capsule is acceptable as a stand-in, but the shot does not show a carry (in-use #1). Hands: as Batch08, the arms are Batch10 / M6.06 |
| Fabric stiffness tuned by eye | Accepted for a review prop. Write the reference into `sim.py` for the next round: coated 1000D nylon stands in folds about 10 to 20 mm wide and holds a crease; it does not crumple like foil the way the open bag ends do (`_Open_end`) |
| Final images not reopened; normal maps not opened | The normal maps were the cause of several faults. ART_PIPELINE 4 step 2 is a rule: every image of the round, including the maps, is looked at before hand-over |

### How the batch goes on

| State | Next step |
| --- | --- |
| Full | Round 2 with the same method: S1, S2, S4 and Full #1 to #8. Expected to pass |
| Open | Round 2 with the new setup of Open #1 (partial-fill proxy, pinned and released mouth, self-collision). If round 2 still does not read as open at 1.5 m, the last round goes to shape keys authored by hand on the simulated mesh, not to another sim run |
| Folded | Round 2 with the fold simulated (Folded #1). If round 2 fails, the last round goes to a rolled bag simulated round a cylinder, the simpler and more common carry state |
| Batch 08 bag FBX files | Stay in `Art/Export/Batch08_ToolsGear` as the placeholders until this batch is approved (ART_BIBLE pillar 5) |

### Could not judge

| Item | Why |
| --- | --- |
| The normal maps in Unity (OpenGL +Y as baked, MikkTSpace, UV1 import) | Nothing imported into Unity. I read the maps as images only |
| LOD1 and LOD2 | Triangle counts only, no image |
| Wear in the game | URP does not read the `Wear` vertex colour (Batch08 tech ticket open). The review renders show more than the game would |
| The open bag in use (a tray going in at `Use_Point`) | No shot |
| The carried read in first person | No viewmodel camera and no arms; the carried shots do not show a carry |
| The round grey disc above the top in `SM_Gear_Bag_Full_vm` | It may be a studio reflection or geometry; not visible in any other view |
| The full bag's weight read when moved (sway, sag on lift) | Static meshes only; GDD 8 load is per bag, not per piece |
| Fabric stiffness against a measured value | No measured reference in the repository |

## Round 2 (27-11-2026)

Reviewer: the same separate agent as round 1. Material: `Builds/art-review/Batch08b_LootBag/round2/` at `77f44cb` (all 41
JPGs, `metrics.json`). I opened the three maps in `Art/Export/Batch08b_LootBag/` again and counted their texels. Every
state was compared with its round 1 images (`round1_round2_*`). Image names below are that folder's JPGs. One rework
round is left by the project's rule, so every state that is not approved is ruled (a) a short list a last round can
finish, (b) a method that cannot get there and what replaces it, or (c) good enough at the distances the game shows it,
with the distance where it stops holding.

**Batch verdict: rework, with one round left and a ruling for each state.**
- **Full bag: approved for the game.** It reads as a loaded holdall set down by the safe at night, by day, and seen from
  the carrier's eye. It does not hold up as a 0.3 m hero shot. That is not a distance the game shows a full bag.
- **Open bag: rework (a).** It now reads as an open bag that loot goes into, the biggest gain of the round. A short list
  finishes it: pale patches on the shell, shards on the rim.
- **Folded bag: (c) in the loadout, and (b) for anything closer.** Simulating the fold did not get there. It reads as a
  packed soft bundle on the loadout mat from above. From 1 m and lower it reads as a crumpled, torn tarp roll with a
  hollow end.

### Verdicts per model

| Model | Verdict | Ruling | Main reason (image) |
| --- | --- | --- | --- |
| SM_Gear_Bag_Full | approve | For 1 m and further: set down, carried, in the strong room at night | The black slots are gone. The harness lies on the shell, the base reads a step darker, and the snap hook has a gate. It reads as a holdall with the take in it at 1.5 m (`round1_round2_full`, `use_bag_by_safe_night`, `use_bag_by_safe_day`, `use_bag_carried_night`). At 0.3 m it is still rough: torn-looking tabs at the handle roots and the harness ends, a flat flange where the top meets the end panels, and a faceted strap (`_detail_handle_root`, `_detail_d_ring`, `_detail_base_corner`). The notes below go with the next export and are not a review gate |
| SM_Gear_Bag_Open | rework | (a) | Held open over a partial fill: walls stand, the mouth is 340 mm, the lining reads, a tray goes in at `Use_Point` (`round1_round2_open`, `use_bag_open_by_safe_night`, `_inside`). Two faults show at game distance. Pale rectangular patches on the shell, absent in `_clay`, read in `use_bag_open_by_safe_day` at about 1.6 m and in `_34`, `_side`, `_vm`. Shards stand at the binding ends and the rim corners (`_inside`, `_end`) |
| SM_Gear_Bag_Folded | rework | (c) in the loadout, (b) closer | The fold is now simulated (rolls, harness in the cloth), but it reads as a rolled, crumpled tarp. The layer edges are ragged, one roll end is an open hollow tube, and strips stand on edge (`_34`, `_end`, `_side`, `_vm`, `_clay`). In `loadout_layout`, seen from above at about 1.2 m, it reads as a packed soft bag on the mat, and that holds. It stops holding below about 1 m or from any low angle |

### Round 1 points against round 2

| State | Round 1 point | Round 2 (image) |
| --- | --- | --- |
| Shared | S1 bake | Answered in the method, partly in the result. Maps as saved: 0 inverted texels in all three (my count). Strongly tilted non-flat texels: Full 0.09 percent, Open 1.7 percent, Folded 2.5 percent, as folds should give. But the builder's check reached 0 by setting inverted texels flat: 0.95, 0.97 and 7.0 percent. Flat texels inside a folded panel read as pale patches, which is what the open bag shows (`use_bag_open_by_safe_day`). Ruling below |
| | S2 collapsed UV1 | Answered: no black face on any webbing, in any image |
| | S3 lining | Answered: no map on the lining, 5 mm inside, clean in `_inside` and `use_bag_open_by_safe_night` |
| | S4 wear | Partly. The base reads a step darker (`_side`, `use_bag_by_safe_day`), and there is scuffing at the base corner at 0.3 m (`_detail_base_corner`). Nothing reads as use at 1.5 m. The blurred dark band across the top of the end panel (`_end`, `_detail_d_ring`) reads as a smudge, not dust. The tech ticket stands: URP does not read the `Wear` vertex colour, so the game shows none of it |
| Full | 1 black slots | Answered (`round1_round2_full`) |
| | 2 shards and flange at the top seam, piping | Partly. The shards are mostly gone at 1.5 m. The top-to-end seam is still a flat flange standing proud of the end panel, not a round cord (`_detail_d_ring`, `_end`). The base piping is still a flat plate (`_detail_base_corner`) |
| | 3 take reads, sag, rounded ends | Not answered. Still a box with flat panels and hard vertical edges (`_side`, `_with_take`). Ruled under "Rulings": accepted for a bag packed with rigid boxes |
| | 4 harness on the shell | Answered along its length (`_side`, `_34`). Its ends and the tabs at the handle roots still end in torn-looking jags (`_detail_handle_root`, `_detail_base_corner`, `_side`) |
| | 5 width | Answered: 413.8 mm (+1.92 percent). Height now 419.3 mm (+3.28 percent). Ruled below |
| | 6 handles | Partly. They lie on the top (17 mm above the shell at most), with a soft wrap. They cross in a figure 8, and the loops are faceted at 0.3 m (`_detail_zip`) |
| | 7 snap hook | Partly. Gate and swivel read; the eye is still an octagon (`_detail_d_ring`) |
| | 8 below the floor | Answered: bounds min y 0.0 |
| Open | 1 new setup | Answered. Open, standing, usable (`_34`, `_top`, `use_bag_open_by_safe_night`) |
| | 2 patches, blotches | Black blotches answered. Pale patches remain (S1 flattening; see above) |
| | 3 shell step | Answered: 34.6 mm (asked 30 or less; the walls read smooth enough in `_34`, accepted) |
| | 4 handles at rest | Answered: one handle out over each wall (`_side`) |
| | 5 triangles | Answered: shell 4400, webbing 1994. Hardware 916 against my 900: accepted, 16 triangles |
| | 6 below the floor | Answered |
| | 7 `_inside` | Answered |
| Folded | 1 simulated fold, webbing in the cloth, strap | Partly. Fold simulated, harness as a stiffer group. No roll reads at the ends: one end is an open tube (`_34`, `_side`). The strap does not read as wrapped round the pack in any view |
| | 2 no ragged edge | Not answered (`_34`, `_top`, `_clay`) |
| | 3 handles flat, zip visible | Handles flat: answered (3 mm proud at most). Zip line: partly, a short run on top (`_top`). Hook tucked: answered |
| | 4 bake | Ruled below |
| | 5 triangles | Answered: shell 5076, webbing 1804 |
| | 6 size 360 to 420 x 280 to 320 x 80 to 110 | Not answered: 550 x 242 x 128 mm. Accepted under the (c) ruling, since a roll of this bag is this long |
| In-use | 1 carried | Answered. It hangs from the hand point with the handles taut, it is clear of the floor (offset shadow), and it is seen from the carrier's eye. Night 0.027, inside the band (`use_bag_carried_night`, `use_bag_carried_day`) |
| | 2 carried shape (design) | Open. The review shot uses a taut-handle variant of the webbing. The exported full bag has the handles lying on the top |
| | 3 open bag by the safe | Answered (`use_bag_open_by_safe_night`, `use_bag_open_by_safe_day`) |

### Rulings

| Point | Ruling |
| --- | --- |
| Flattening inverted texels to pass the bake check | Accepted as a guard, not as a fix. On the full map (0.95 percent, on webbing and seam edges) nothing shows: accepted. On the open map it shows as pale patches on the shell at 1.6 m: not accepted, Open #1. On the folded map (7.0 percent) it hides that layers lie within 3 mm of each other. Accepted only because the folded bag is ruled (c): seen from above at 1.2 m, the patches are lost in the crumple |
| Full bag height 419.3 mm (+3.28 percent, 1.3 mm over) | Accepted. The 406 mm is the catalogue figure of an empty, shaped bag. The full height is set by the stacked take (300 mm of boxes plus the 100 mm gold bar case) under 2 mm fabric, and lowering it would mean squeezing the take. The width, the reference dimension that was failing, is now in |
| Full bag still a box, no box corners proud, no sag | Accepted for the game. A duffel packed with seven rigid boxes is a box with soft edges. At 1.5 m under the torch it reads as a loaded holdall, which is what the game needs. Round 1's #3 asked for more than the read needs |
| Base `#26282B` changed in the shared `drylib/materials.py` | Accepted, since I asked for it. The batch 08 placeholder renders change with it, and they are superseded anyway. Doc ticket for the art lead: write `Fabric_Ballistic` `#26282B` into the ART_PIPELINE 3 slot table |
| Webbing now has open edges (Full 232, Open 212, Folded 222; round 1: 0) | The 2 mm ribbons I asked for were built single-sided with uncapped ends and sides. ART_PIPELINE 2 asks for closed solids, and a single-sided strap seen from below is invisible in Unity unless the material is double-sided. Cap the ribbon sides and ends with the next export. Non-blocking, but it must not reach the Unity package as it is |
| `metrics.json` `decisions` | Stale. It still describes round 1: a computed fold, a 2.2 mm lining, pressure 0.3. Update it with the next export |
| Folded "pack floats about 13 mm" | Explained by the pictures. `_wire` shows a stray thin line from the pack to the floor. That strand sets the bounds minimum at 0, so the "lift to floor" stopped 13.6 mm short, and the pack sits on two bulges with a gap under the middle (`_side`). Delete the strand, then rest the pack on the floor |

### Change lists

**SM_Gear_Bag_Full** (approved; notes for the next export, no review gate)

| # | Change | Seen in |
| --- | --- | --- |
| 1 | Cap the webbing ribbons (open edges 232 to 0) | `metrics.json` |
| 2 | Handle-root tabs and harness ends: square-cut webbing ends with a box-X tack, no jagged tip | `_detail_handle_root`, `_side`, `_detail_base_corner` |
| 3 | Remove the blurred dark band across the top of the end panels, or turn it into dust that follows the seam | `_end`, `_detail_d_ring` |
| 4 | Update `decisions` in `metrics.json` | `metrics.json` |

**SM_Gear_Bag_Open** (a: the last round, one review)

| # | Change | Seen in |
| --- | --- | --- |
| 1 | Pale patches on the shell. Do not set the inverted texels flat on this map. Rebake them with a shorter ray (1.5 mm), or fill them from their neighbours (dilate or inpaint within each UV island), so they carry the fold around them. Check in `_34`, `_side` and `use_bag_open_by_safe_day` that no rectangle reads | `use_bag_open_by_safe_day`, `_34`, `_side`, `_vm` |
| 2 | Rim: no shard at the binding ends or the mouth corners. The binding ends tuck under the end-panel piping | `_inside`, `_end`, `_34` |
| 3 | Cap the webbing ribbons (open edges 212 to 0) | `metrics.json` |
| 4 | Re-render `_34`, `_inside` and both `use_bag_open_by_safe_*` | |

**SM_Gear_Bag_Folded** ((c) in the loadout; (b) closer)

| # | Change | Seen in |
| --- | --- | --- |
| 1 | For the loadout, the last round does only this. Delete the stray strand and rest the pack on the floor. Close or turn the hollow roll end away from the loadout camera. Cap the webbing (open edges 222 to 0). Check `loadout_layout` again | `_wire`, `_side`, `_34`, `loadout_layout` |
| 2 | If the game is ever to show it closer than 1 m (set down in the level, on a bench, in a hand), the cloth method does not reach it in one round. Replace it with a computed roll. Roll the pressed flat run round an axis along a spiral, layer gap equal to the sheet thickness plus 2 mm, so no two layers can meet. Carry the webbing by the same mapping. Close the ends with the end panels tucked in. Wrap the strap once round it as a rope, pulling it in 5 to 8 mm, buckled. That is geometry with no collision to fail, and it ends ragged edges and hollow ends by construction. It is a new build, not this batch's last round | `_34`, `_end`, `_clay` |

### Numbers

| Check | Result | Ruling |
| --- | --- | --- |
| Full shell against 711 x 406 x 406 | 728.0 x 413.8 x 419.3 mm: +2.39, +1.92, +3.28 percent | Accepted (Rulings) |
| End panels cut at 420 mm (+3.45 percent on the pattern) | To bring the loaded width up | Accepted. The pattern is the means, and the loaded outside is the check |
| Volume | 96.4 L round the 78.55 L take | Accepted |
| Triangles (8000) | Full 7892 (shell 5076, webbing 1936, hardware 880). Open 7310 (4400, 1994, 916). Folded 7760 (5076, 1804, 880) | Accepted. The shell is now the largest share in all three |
| Shell step | Full 23.3 mm, Open 34.6 mm, Folded 23.3 mm | Accepted |
| LODs | 50 and 25 percent on all three (Full 3946 / 1973, Open 3655 / 1826, Folded 3880 / 1939) | Counts only, not rendered |
| Mesh faults | Shell and hardware 0 on all three. Webbing open edges 232 / 212 / 222 | Cap them (Rulings) |
| Normal maps as saved | 0 inverted texels in all three; flattened as baked 0.95 / 0.97 / 7.0 percent | Rulings |
| Bounds | Full and Open min y 0.0. Folded 0.0 only through a stray strand | Folded #1 |
| Night exposure | By the safe 0.0295, open by the safe 0.0299, carried 0.0274: all inside the strong room band 0.02 to 0.05 | Accepted |
| Folded size | 548 x 148 x 238 mm bounds (pack 550 x 242 x 128 as reported) | Accepted under (c) |

### Could not judge

| Item | Why |
| --- | --- |
| The maps in Unity (OpenGL +Y as baked, MikkTSpace, UV1 import) | Nothing imported. I counted texels and looked at the maps as images only |
| LOD1 and LOD2 | Counts only, no image. The ragged folded mesh at 25 percent may lose its silhouette |
| Wear in the game | URP does not read the `Wear` vertex colour |
| Whether the cloth cache rebuilds to the same meshes | Not rebuilt clean by the builder |
| The carried bag in the game | The shot uses a review variant with taut handles. The game mesh has them lying on the top, and there are no arms |
| The folded bag anywhere but the loadout | No shot places it in the level. The (c) ruling rests on the loadout view only |

## Round 3 (final, 27-11-2026)

Reviewer: the same separate agent as rounds 1 and 2. Material: `Builds/art-review/Batch08b_LootBag/round3/` at `80e913d`
(all 43 JPGs, `metrics.json`), exported from a clean re-simulation. I opened the three maps in
`Art/Export/Batch08b_LootBag/` again and counted their texels. This is the last round the project allows, so there is no
further rework list. Each state gets one of two rulings: `approve`, with the nearest distance it holds at, or
`in-repo placeholder` (ART_BIBLE pillar 5), with where it is usable, what a later version must fix and what should
replace the method. For each state I also say whether batch 08b's model or batch 08's scripted model is the better one to
ship now. Image names below are the round 3 folder's JPGs.

**Batch verdict: closed.**
- **Full bag: approve.** The round 2 approval is confirmed.
- **Open bag: in-repo placeholder.** Ship batch 08b's.
- **Folded bag: in-repo placeholder.** Ship batch 08's scripted one.

### Rulings per state

| State | Ruling | Holds from, in | Ship now | Why (image) |
| --- | --- | --- | --- | --- |
| SM_Gear_Bag_Full | approve (round 2 approval confirmed) | 1 m and further: set down by the safe at night and by day, carried at the hip seen from the carrier's eye, the strong room at night. Not a 0.3 m hero view | batch 08b | The export changes since round 2 are closed webbing, the body on the floor and capped ribbons. They change nothing that reads at 1 m (`use_bag_by_safe_night` 0.0295, `use_bag_by_safe_day`, `use_bag_carried_night` 0.0274, `use_bag_carried_day`, `compare_full`). Batch 08's full bag is a smooth cushion; 08b's is a loaded holdall. What is still rough at 0.3 m is unchanged and not seen in play: ragged webbing ends at the handle roots (`_detail_handle_root`), a flat flange at the top seam and a smudged band at the top of the end panel (`_detail_d_ring`, `_end`), a small shard and a few threads at a base corner (`_detail_base_corner`) |
| SM_Gear_Bag_Open | in-repo placeholder | 1.2 m and further, standing over the bag by the safe at night under the torch, loot going in. By day it holds from about 2 m | batch 08b | It reads as an open, standing holdall with a lighter lining and a mouth loot goes into (`use_bag_open_by_safe_night`, `round2_round3_open`). It is much better than batch 08's open bag, whose flaps stand like trunk lids (`compare_open`). Not final, for three reasons. Pale blocky patches remain on the shell sides along the harness. They read by day at about 1.6 m (`use_bag_open_by_safe_day`, `_side`, `_vm`) and come from the neighbour fill smeared through the harness and end-panel regions of the map. Shards and small flaps stand at both ends of the mouth (`_inside`, `_end`, `_34`). The lining collar stands stiff and even like a tub rim (`_inside`, `_top`) |
| SM_Gear_Bag_Folded | in-repo placeholder | Batch 08's scripted folded bag: in the loadout from above, at the `loadout_layout` distance (about 1.2 m) | batch 08 | The geometric roll fixed the silhouette, the floor contact and the stray strand. From 1.2 m at night it reads as a dark rolled bundle (`use_bag_rolled_1.2m_night` 0.0324). But it reads as a rolled mat or tarp, not a duffel. The outer surface carries torn-looking flaps and spiky webbing and piping edges at every distance shown, 0.6 m and 1.2 m and in the loadout (`use_bag_rolled_0.6m_day`, `use_bag_rolled_1.2m_day`, `loadout_layout`, `_34`, `_clay`). The ends are open spirals with the hook visible in the core (`_end`, `_34`). The strap runs along the roll and is neither wrapped nor buckled (`_top`, `_vm`). The shell has no baked map (99.3 percent flat texels). Batch 08's folded pack is cruder, but it is clean, strapped and reads as a folded bag with handles and buckle from the loadout camera (`compare_folded`). Under pillar 5, a clean placeholder beats a detailed one that looks damaged |

### What a later version must fix, and what replaces the method

| State | Must fix | Method |
| --- | --- | --- |
| Open | 1. No pale patches on the shell by day at 1.5 m: harness and shell baked separately with a cage, no neighbour fill across islands. 2. Mouth ends closed into the end-panel piping, no shard or flap. 3. A collar that slumps unevenly (20 to 40 mm) instead of a level rim | Keep the cloth simulation for the body. It works. Finish the mouth and the seams by hand on the simulated mesh (a sculpt or shape-key pass), then bake against that cleaned high poly |
| Folded | 1. A clean outer surface, with no flap, shard or spiky edge. 2. Closed ends, with the end panels tucked in and no spiral or hardware visible in the core. 3. Strap wrapped once round the roll and buckled, handles lying on the outside so it reads as a duffel | Do not roll the pressed, crumpled cloth result. Roll the clean flat pattern from `pattern.py` along the spiral, with the crumple only in a baked shell map. Or model the roll by hand, as a closed lofted roll with tucked ends and one strap. Either way, carry the webbing as surface-following strips with closed ends |
| Full (approved, for a later polish, not a condition) | Square-cut, box-X-tacked webbing ends at the handle roots. Round cord piping in place of the flat flange at the top seam. No smudged band on the end panel | Same simulation; the fixes are in the part placement and the bake |

### Round 2 points against round 3

| State | Round 2 point | Round 3 (image) |
| --- | --- | --- |
| Full | 1 cap ribbons | Answered: 0 open edges on all sub-meshes |
| | 2 webbing ends | Not answered (`_detail_handle_root`) |
| | 3 smudged band | Not answered (`_end`, `_detail_d_ring`) |
| | 4 `decisions` text | Not checked; immaterial to the ruling |
| Open | 1 pale patches | Partly. Filled from neighbours, not flattened: no inverted texel as saved (my count). The patches remain by day along the harness (`use_bag_open_by_safe_day`, `_side`) |
| | 2 rim shards | Partly. Smaller; still at both mouth ends (`_inside`) |
| | 3 cap ribbons | Answered |
| | 4 re-render | Answered |
| Folded | 1 floor, strand, roll end, caps | Floor contact, strand and caps answered. The open roll ends now show the whole spiral (`_end`) |
| | 2 computed roll (a new build) | Done in this round, as a spiral roll. The silhouette is right; the surface is not (rulings above) |

### Numbers

| Check | Result | Ruling |
| --- | --- | --- |
| Full shell against 711 x 406 x 406 | 728.0 x 413.8 x 419.3 mm (+2.39, +1.92, +3.28 percent), unchanged | Accepted as in round 2 |
| Volume | 96.4 L round the 78.55 L take | Accepted |
| Triangles (8000) | Full 7906 (shell 5076, webbing 1950, hardware 880). Open 7438 (4616, 1938, 884). Folded 7780 (5076, 1824, 880) | Accepted |
| LODs | Full 3952 / 1976, Open 3718 / 1858, Folded 3890 / 1944 | Counts only, not rendered |
| Mesh faults | 0 open edges, 0 non-manifold edges, 0 small or zero-area faces on all nine sub-meshes | Accepted |
| Bounds | min y 0.0 on all three; the folded strand is gone | Accepted |
| Normal maps as saved | 0 inverted texels on all three. Non-flat share: Full 26.5 percent, Open 38.8 percent, Folded 0.7 percent (webbing only, the shell unbaked). Open: neighbour fill 1.235 percent, smeared along the harness and end-panel islands | Full accepted; Open and Folded as ruled |
| Exposure, night (strong room band 0.02 to 0.05) | Full by the safe 0.0295, carried 0.0274, open by the safe 0.0299, rolled at 1.2 m 0.0324 | All in band |
| Rolled bag size | 474 x 175 x 171 mm | Plausible for this bag rolled; immaterial since batch 08's folded ships |

### Could not judge

| Item | Why |
| --- | --- |
| The maps and the materials in Unity | Nothing imported; maps read as images and counted only |
| LOD1 and LOD2 | Counts only, no image |
| Wear in the game | URP does not read the `Wear` vertex colour (tech ticket from Batch08 still open) |
| Batch 08's folded bag in this round's loadout | `loadout_layout` shows batch 08b's roll; my choice of batch 08 rests on `compare_folded` and its batch 08 review. Check it on the mat once it is placed |
| The carried bag in the game | The shot uses a taut-handle review variant; the game mesh has the handles lying on the top, and there are no arms |
| The two models side by side in one level | Batch 08's folded bag and batch 08b's open and full bags differ in fabric detail; whether that shows when the player sees the loadout and then the heist was not shown |
