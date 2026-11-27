# Batch06_Architecture: art review

Reviewer: separate agent, against `docs/ART_BIBLE.md` (9.1 and the "Outside" columns void), `docs/ART_PIPELINE.md` (sections
2 to 4, the batch 6 row and classes), GDD 2, 3, 8, 13.2 to 13.12 and 14, `docs/TUTORIAL_L1.md`, `docs/LEVEL_JEWELLER.md`
(entrances, lock table, doors) and `GlassPane` / `IntelSubject.LockFacts` (what the game says the glass and the locks
are). Material: `Builds/art-review/Batch06_Architecture/round1/` at `318b68b` (all 170 JPGs, `metrics.json`), the builder's
`Builds/b06-progress.txt` and the last three commit messages. Image names below are that folder's JPGs.

## Round 1 (27-11-2026)

**Batch verdict: rework.** The building products are right and well researched: the shopfront reads as a real aluminium
system on a granite cill and stall riser, the glazed door is a believable shop entrance with real ironmongery, the roof
hatch, both ladders and the stair are what an installer fits, and every footprint core meets its builder box at 0.0 to
0.5 mm with every assembly inside its budget. It fails where the game needs the pieces to say something: the smashed
pane, the evidence a guard reacts to and the result of the only loud act at the shop front, does not read at night and
does not read as laminated glass; every glass hole state shows a rectangular seam round its patch; the door's OPEN
face is illegible from the street by day, which is where the player first meets this door; the hatch has no "left
ajar" state although route B and GDD 13.3 are built on it; and the light-well grate is sized for a reach-through that
the recommended rule (question 2) does not use, at a bar gap no walkable grating has. Two items the level shows are not
built anywhere (fascia, basement window).

### Verdicts per assembly

| Assembly | Verdict | Reasons (images) |
| --- | --- | --- |
| SM_Shopfront_Window_West | rework | Frame, beads, gaskets, mullion and transom, granite cill and two-slab riser are right and read at every distance (`detail_mullion_transom_street`, `detail_cill_riser`, `set_shopfront_west_day`). The glass states are not: (1) Broken and Cracked show a rectangle of green edge lines round the hole patch, a mesh seam, not a crack (`state_Glass_Broken_inside`, `detail_smash_hole_street`; `Pane_Main_Broken` has 78 open edges); (2) the break is a star-shaped clean hole with 30 long hairline cracks: annealed glass, not P6B laminated, which crazes densely round the blow, goes white, and holds its fragments on the torn interlayer; (3) at night from the pavement the smash is almost invisible behind the dropped grille (`set_smash_west_night`, 0.042, below its band) |
| SM_Shopfront_Window_East | rework | Same model mirrored, same glass points (`state_Glass_Broken_street`); the crack pattern is identical to the West window's, acceptable since only one is broken in a night |
| SM_Door_Leaf_Front_B | rework | The leaf is a credible shop entrance: medium stiles and rails to Kawneer 350 / Schueco ADS 50 sizes, a lock rail at 0.8 m with an EN 13724 letter plate, pull bar, push plate, hook-bolt deadlock with euro cylinder and an inside thumb turn that reads one-sided (`detail_handle_lock_street`, `detail_lock_edge_bolt`, `detail_thumbturn_unlocked`, `set_front_door_outside_night`). Rework: (1) the OPEN face reads as a dark grey slab from the street by day (`set_front_door_outside_day`, `set_shopfront_day`, `set_scouting_through_door_day`), although the studio shows it light (`detail_sign_open_street`): the set and the studio disagree, so check the face's normals and material before redesigning; (2) the sign's O, C and S are faceted at 1 m (`detail_sign_closed_street`; batch 02 rule: 16 segments or more); (3) glass states as the windows (seam rectangle in `state_Glass_Cut_inside` and `state_Glass_Broken_inside`; 72 and 96 open edges); (4) the Cut state goes, by question 1 |
| SM_Door_Frame_Front_B | approve | Right replacement for the pressed-steel frame of batch 01: aluminium outer frame, radiused pivot jamb clearing the leaf by 1 mm, hook-bolt keep, stainless threshold with the floor-spring cover (`detail_keep_lock_jamb`, `detail_pivot_jamb_floor_spring`, `detail_pivot_jamb_radius_plan`). Its sightline is 10 to 30 mm against the window frames' 50.8 mm, forced by the 1.1 m opening and the 1.06 m leaf; at street distance the leaf stiles carry it (`set_shopfront_day`). The threshold wear is a soft white smear (`detail_threshold_wear`); reads only at 1 m, accepted |
| SM_Stair_Basement_A | approve | Concrete flight between walls, aluminium nosings with dark inserts, raking PVC skirtings, 42.4 mm galvanised wall handrails both sides with returns: reads as a back-of-house stair from both ends (`set_stairwell_from_basement_day`, `set_stairwell_from_landing_day`, `detail_nosing`). Rise, going, pitch, 2R+G, handrail height, clearance and extension sit inside Approved Document K's private-stair figures; the 221 mm going below a utility stair's 250 is the builder's geometry, accepted as an old building. One defect for round 2: the bottom return's joint pinches the tube to an ellipse (`detail_handrail_return_bottom`) |
| SM_Roof_Hatch_A | rework | The product is right and reads from the roof and from below: stainless upstand 330 mm on the slab, membrane turned up under a termination bar, insulated lid on two gas struts, two-point latch with an inside lever and a roof-side cylinder, ceiling trim, grab handles (`set_hatch_from_roof_day`, `set_hatch_from_below_day`, `detail_rim_flashing`, `detail_strut_open`). Missing state: GDD 13.3 and route B (13.12) rest on a hatch left unlatched by day standing ajar on its struts at closing, so its contact is omitted. Only Closed and Open (88 degrees) exist; Latch Locked and Unlocked look identical from the roof (`state_Latch_Locked_street`, `state_Latch_Unlocked_street`), as they would in reality, which makes the ajar lid the only tell |
| SM_Ladder_Hatch_A | approve | Flat stiles, 25 mm rungs at 250, 200 mm toe clearance, wall brackets, stiles carried up the upstand; reads from the staff room by day and night (`set_hatch_from_below_*`, `detail_rung_bracket`). No cage through a hatch is common practice (builder's note), accepted |
| SM_Ladder_Roof_A | approve | Caged ladder from 2.4 m, goose-neck stiles 1.1 m over the parapet: the alley's "this is the way up" read at night is clear (`set_roof_ladder_alley_night`). Minor: the goose-neck bends show 6 to 8 facets at 1 m (`detail_goose_neck`); 16 segments in round 2. No anti-climb guard at the foot is a gameplay call (the climb is free in the lock table), accepted |
| SM_LightWell_Grate_A | rework | Galvanised angle frame flush with the paving, hinged bar grate, hinges and staple read (`set_grate_from_alley_day`, `detail_hinge`). Rework: the 40 x 6 bearing bars at 100 mm (94 mm clear) were chosen to keep a reach-through cut possible; under question 2 that is not the rule, and a 94 mm gap in a walking surface of an alley is a foot trap no maker sells (walkable gratings keep openings to about 35 mm, EN ISO 14122-2, from memory). The padlock hangs in the well under the bars, reachable only through that gap (`detail_padlock_through_bars`) |
| SM_Trim_Skirting_Front_A | approve | Painted timber torus with chipped paint on the arrises, internal and external corners, end stop (`detail_corner_*`, `detail_section_end`). Note for the art lead: on a polished terrazzo floor a shopfitter would as often fit a terrazzo or stone skirting; the timber torus is plausible for an older shop and is kept |
| SM_Trim_Skirting_Back_A | approve | PVC sit-on cove with preformed corners and end caps: exactly what a back-of-house vinyl floor gets (`detail_corner_external`, `detail_section_end`) |
| SM_Trim_Cornice_Front_A | approve | Cove and bead, corners and stop read (`detail_corner_*`). Its `_clay` and `_wire` renders are black (failed renders), so the mesh flow is judged from the detail views only |
| SM_Trim_Cornice_Back_A | approve as a model, placement held | Plain cove, corners read. Held because the material library gives every room the mineral-fibre tile ceiling (`MaterialLibrary` key `Ceiling` = `CeilingTile`, ART_BIBLE 3.2 "600 x 600 grid"): a suspended grid meets the wall with a wall angle, not a plaster cove. See ruling 1 under batch points. `_clay` and `_wire` renders black, as the front cornice |

### Rework list (most important first)

| # | Item | What "fixed" looks like |
| --- | --- | --- |
| 1 | Laminated glass states, all three panes (windows West and East, door upper pane) | (a) No visible seam round any hole patch: the Broken and Cracked panes are closed solids whose only visible edges are crack lines and the hole rim; open edges 0 or each one explained in `metrics.json`. (b) Broken reads as P6B laminated: a white, densely crazed ring about 150 to 250 mm wide round the hole (`Glass_Crazed`, near opaque at the rim, fading outwards), radial and concentric cracks to about 0.6 m, glass crumbs left on a ragged rim with the torn interlayer showing as a thin dull edge, the pane slightly dished inwards at the rim. Cracked is the same pattern without the hole. (c) `set_smash_west_night` from the pavement at 2.5 m, inside its 5.1 band, shows the hole and the white crazing at a glance in front of the dropped grille, and a day view of the smashed pane is added to the set |
| 2 | OPEN / CLOSED sign | The street face reads OPEN by day in `set_front_door_outside_day` (2 m) and `set_shopfront_day` (3.6 m) at the review exposure; first find why the set renders the OPEN face dark while the studio renders it light (normals, back-face, material on that face). Curves at 16 segments or more. Keep it black on off-white: no new saturated colour at the shop front (pillar 3) |
| 3 | Roof hatch: Lid = Ajar | A third lid state, about 6 to 10 degrees, lid off its seal and resting on the struts' first travel, struts aimed at that angle (the LookAt rig shown to work there, not only at 0 and 88). Render it from the roof by night (`set_hatch_from_roof_night`) and from the staff room by day: a dark gap under the lid's skirt and daylight round the ceiling trim from below |
| 4 | Light-well grate | Bearing bars at a real walkable pitch: for example 30 x 3 mm at 34 mm centres (31 mm clear), cross bars at 100 mm, still galvanised, flush and hinged; stays within the 8 k hero budget (or 3 k if it is reclassed as a prop). Hasp and padlock moved to where a padlocked grate is locked in practice when it must be openable from the alley: a hasp on the south border with a staple through the frame, padlock lying on top, so a later level can make it a pick target from above. `Reach_Gap` removed. The well below must still read through the bars from the alley stand point (`set_grate_from_alley_day` and `_night`) |
| 5 | Door leaf: Cut state | `DoorB_Glass_Upper_Cut` removed from the export (question 1). The Broken state stays (it is the same pane under a crowbar, see question 1) |
| 6 | Fascia | The builder's open point. The shop has no fascia, so by day it reads as a building with windows, not a jeweller, and batch 04's bell box has nothing to sit on (ART_BIBLE 2: "alarm bell box above the fascia"). Either build it in round 2 as part of the shopfront system (fascia board on the head of the shopfront from 2.5 m, the shop's name in geometry lettering as the batch 02 signs, room for the bell box) or move it to batch 07 with a line in the ART_PIPELINE row. Fixed is one of the two, stated |
| 7 | Basement window | Not built in any batch: the window this grate exists for, and the only pane the glass cutter is meant for (question 1). Either add `SM_Window_Basement_A` here (painted steel or aluminium frame in the utility's north wall, annealed float glass 4 to 6 mm, states Intact, Cut (a round hole beside the window handle), Broken (crowbar), Ajar "off its seal" for GDD 13.3, a contact position for batch 04 on the east jamb) or give it a batch row. Fixed is one of the two, stated |
| 8 | Minor geometry | Stair handrail bottom return without the pinched joint; goose-neck bends and sign letters at 16 segments or more |
| 9 | Review set | Cornice `_clay` and `_wire` renders re-run; the back door and the stair door of batch 02 placed in the shell for the alley and stairwell sets (`set_roof_ladder_alley_*` shows the back door opening empty); sets rendered on the game key alone, or each set's review fills and light scales listed next to the image (see "Could not judge") |

Items 1 to 5 are the conditions for approval. Items 6 and 7 are approved by a stated owner, not necessarily by a model in
round 2. Items 8 and 9 do not block.

### Question 1: can the front door's glass be cut with the glass cutter?

**Recommendation: no. The door's panes are laminated like the shopfront, and laminated glass refuses the cutter.**

| Ground | Detail |
| --- | --- |
| The real product | A jeweller's glazed entrance door is safety glazing by law (EN 12600 impact class for glass in doors) and security glazing by the insurer: laminated, typically P4A to P6B. A glass cutter scores one surface of one ply; laminated glass needs both plies scored and the interlayer cut or melted, and a P6B build is several plies thick. Toughened glass, the other legal choice, shatters entirely when scored. Neither is cuttable with a hand cutter. The builder built both door panes as 15 mm P6B, the same as the windows beside them |
| The fiction already in the game | `GlassPane`: "A glass cutter cannot cut laminated glass". A door pane of the same glass, a metre from a shop window that refuses the cutter, accepting it would be the kind of inconsistency the art bible's pillar 1 exists to stop |
| What the cutter is for | GDD 8 lists the cutter for "glazing"; the lock table gives it one target, the basement window (8 s, a hole left behind). An old basement window in an unseen light well is the honest annealed pane on the property; that is where the cutter's quiet entry belongs, and why the basement window must exist as a model (rework item 7) |
| What a cuttable door would do to the routes | The front door would become an 8 s, 2 m noise entry next to the 14 s, 1 m pick; Z1 would still trip when the leaf opens, so it adds no silent route, but it adds a street-facing hole in camera view of the showroom (70 % of the sweep) and makes the cutter a front-door tool, which blurs the plan board's lesson that each tool has its own door |

What it means for the routes into the shop: nothing changes against GDD 13.10 to 13.12 and the lock table. The front door
stays a tier 2 mechanical lock (pick 14 s or crowbar 5 s, Z1 contact, a thumb turn inside); the shop windows stay
smash-and-grab only, never a way in; the cutter's only target is the basement window under the grate; the back door and the
hatch are unchanged. The door's Broken state (crowbar through the upper pane beside the thumb turn) is kept as the damage
look of the same glass, but it should not be wired as a way in for L1: smashing for a reach to the thumb turn is force
class, loud on Z5 and Z1 anyway, and buys nothing over forcing the lock, while it would make the door the one pane at the
front that is a way in. If the integrator wants the door pane breakable, it takes the `GlassPane` rules (crowbar only,
loud, visible evidence) and no reach-through.

### Question 2: must the light-well grate be opened before the basement pane can be cut?

**Recommendation: confirm the standing rule. The grate is lifted first; no cut through the bars.**

| Ground | Detail |
| --- | --- |
| The traversal goes through the grate anyway | The Basement Window link is the player climbing down the well and through the pane into the utility (`LEVEL_JEWELLER`: its start is 0.6 m from the grate). Whatever the order, the grate has to open for the entry; cutting first only adds a second interaction on the same spot |
| The cut through the bars is not a credible act | The pane is vertical in the well wall, 0.32 m (top edge) to about 1.1 m below the grate. The builder's own figures put a hand through a 94 mm gap at about 0.45 m down: the cutter's suction cup would have to be pressed flat on a vertical face with the wrist bent 90 degrees, then a circle scored blind, with the elbow on the bars. No one would do that when the grate lifts |
| It reads | One order, readable from the alley: grate up, then the pane. A cut through bars could not be seen from the player's eye (looking down past his own arm at a pane under him) |
| The model follows | With the rule confirmed, the 94 mm gap has no purpose and becomes a real walkable grating (rework item 4), and the padlock belongs where it is locked from above |

The padlock: the lock table gives the basement entry one lock, the pane ("glazing"), and `LEVEL_JEWELLER` says the well
grate has no zone. So L1 ships with `Padlock = Removed` (the grate lifts by hand, at its own small noise), and the Locked
state stays in the model for a later level or a heat rule. A padlocked grate in L1 would be a new lock and a GDD change,
not an art decision.

### Batch-level points

| # | Point | Seen in |
| --- | --- | --- |
| 1 | Ruling, ceilings and the back cornice: every room has the mineral-fibre tile ceiling today. Recommendation to the art lead: front of house gets a plastered ceiling (a jeweller's showroom with recessed downlights) and keeps the cove-and-bead cornice; back of house keeps the 600 grid and gets a 24 x 19 mm white wall angle instead of `SM_Trim_Cornice_Back_A` (a one-profile model in the same family, round 2). Until that is decided, the back cornice is not laid | `MaterialLibrary` `Ceiling`, ART_BIBLE 3.2 |
| 2 | Pillar 4 holds: every set pair shows the same objects by day and night; the shop front reads as the same building at night through the security light and the dropped grilles | `set_shopfront_day` / `_night` |
| 3 | Pillar 3: the shop front adds no saturated colour (anthracite, granite, stainless, black on off-white sign); keep it so in the sign rework | `set_shopfront_*` |
| 4 | Front and back of house still read apart: powder-coated aluminium and granite at the street, galvanised steel and PVC behind | `set_front_door_*`, `set_stairwell_*`, `set_hatch_*` |
| 5 | New classes: `Powder_Coat_Anthracite` (`#3B4045`, luma about 62), `Stone_Granite` (`#3A3936`, about 57), `Glass_Crazed` (`#D3DCD8`, about 216), `Roof_Membrane` and `Concrete_Stair` (existing Asphalt and Concrete), the three trim variants (existing ArtPass variants): all inside the 40 to 235 rule and justified. ART_BIBLE 4 has no stone or powder-coat row; add them with the plastic rows of the batch 02 doc ticket | `metrics.json` `materials_added`, ART_PIPELINE 3 |
| 6 | Numbers: 13 assemblies, footprint cores 0.0 mm (grate 0.5 mm), every FBX round trip at most 0.001 mm; worst state inside its budget (door 6352 of 8000 with the Broken pane, window 5780). Open edges outside the glass states sit on walls, floors and slabs (stall riser 20, frames 56 and 40, hatch upstand 32, ladder and stair feet 16), accepted as in batches 01 and 02. Hardware projections (door pull 102.5 mm, cill 40 mm, ladder cage 0.95 m into the alley) render only, accepted with the batch 01 conditions (no collider, swing-tested in Unity) | `metrics.json` |
| 7 | Budgets as labelled: the stair (5456) and the roof ladder (3036) are labelled `prop` with an 8 k budget; ART_BIBLE 7's prop budget is 3 k. Ruling: both are architecture assemblies, accepted at their counts with an 8 k ceiling; relabel them so the numbers say what they are | `metrics.json` |
| 8 | Out-of-band set shots (the builder's open point): 9 of 23, all close-ups or views that mix two zones (`set_shopfront_night` 0.048, `set_front_door_inside_day` 0.249, `set_scouting_through_door_day` 0.284 and `_night` 0.142, `set_smash_west_night` 0.042, `set_stairwell_from_landing_day` 0.285 and `_night` 0.055, `set_hatch_from_below_day` 0.204, `set_grate_from_alley_day` 0.350). None is a 5.1 reference stand point and none hides a geometry fault; `set_smash_west_night` matters (rework item 1) | `metrics.json` `sets` |
| 9 | Fit with batch 02: the front door B keeps the refitted hinge root, stops and light seal of the batch 02 refit; the west stair handrail stops short of the stair door frame (z 12.68 against 12.75) by the builder's report. Neither door of batch 02 that these pieces meet is in the set shell, so the fit is read from the numbers only | `metrics.json` `integration`, `set_roof_ladder_alley_*` |
| 10 | Wear: the `Wear` mask is on every part; at 1 m the powder coat, galvanising and paint chips read as use, at 2.5 m the pieces read clean. Right for a kept shop front; the back of house could take more dirt at the stair nosings and the ladder rungs in a later pass | `detail_*` |

### What the Unity import and the level package need to know

| # | Point |
| --- | --- |
| 1 | Front door: `SM_Door_Leaf_Front_B` and `SM_Door_Frame_Front_B` replace batch 01's `_Front_A` under the same root (4.48, 0, 0); `Art/Export/level_door_refit.json` still names Front_A and must be updated by the art side (it is the one place the door numbers live). The leaf collider splits into the frame members on the default layer and two panes on `Sight.GlassLayer` (boxes in the model's `integration`), the leaf staying one `Door` |
| 2 | Door glass: laminated, refuses the cutter (question 1); `Glass_Upper_Cut` not wired (and removed in round 2). Broken not wired in L1 |
| 3 | Door sign: day rotation 0 (OPEN to the street), night 180; it is `Session` phase, not the lock state |
| 4 | Door lock: Locked throws the bolt 19 mm, Unlocked retracts it and turns the thumb turn 90 degrees (horizontal wing = locked, as the batch 02 exit set) |
| 5 | Front door contact: batch 04 moves it from the head architrave (there is none on an aluminium frame) to `Contact_Reed` on the head stop, magnet `Contact_Magnet` on the leaf |
| 6 | Shop windows: keep the 40 mm GlassPane collider; the frame is render only. `GlassPane` hold in progress may show Cracked; Smashed shows Broken; the other three panes stay intact. `Glass_Crazed` is a second transparent material on the same part as `M_Glass`: set its sort priority above `M_Glass` so the crazing never sorts behind the clear pane |
| 7 | Roof hatch, level change: lid hinge up to y 3.536, a box collider for the upstand on the roof (x 0.26..1.24, y 3.2..3.53, z 12.56..13.54), a waypoint over the upstand in the link; contact on the upstand (`Contact_Reed`, `Contact_Magnet`), not the ceiling. The lid state "ajar" (rework 3) is the visual of an omitted Z3 at night and of the day preparation of route B; strut LookAt every frame the lid moves. `LEVEL_JEWELLER`'s lock table says "Padlock" for the hatch; the model is a tier 1 euro cylinder on a two-point latch: doc ticket to say so |
| 8 | Light-well grate, level change: the leaf box flush inside the hole, hinge (8.35, -0.008, 15.038), open 88 degrees; the Basement Window link requires the grate open (question 2); `Padlock = Removed` in L1 |
| 9 | Stair: replaces the 13 step boxes; the 40 degree ramp collider stays; handrails, nosings and skirtings render only |
| 10 | Ladders: the builder's `Hatch Ladder`, `Ladder` and `Ladder Top` boxes stay as TraversalEnd handles with the renderer off; the roof ladder's cage reaches 0.95 m into the alley at 2.4 m and up, clear of the alley van bay (x 3 to 7) |
| 11 | Trims: lay lengths, corners (internal, external) and end stops along the ArtPass runs, pivot on the wall line; material slots are the existing ArtPass variants. Hold the back cornice (batch point 1) |
| 12 | New Unity materials: `M_Powder_Coat_Anthracite`, `M_Stone_Granite`, `M_Glass_Crazed`; the others map to existing keys and variants (ART_PIPELINE 3). All through `DryRun/Wear Lit` with the `Wear` mask |

### Could not judge

| Item | Why |
| --- | --- |
| The night read under the game key in the back of house | The sets use review fills and scaled game lights (`Fill Basement Stairs` x 5 to x 20, staff room fill x 0.3, street lamps x 0.7, extra roof and alley fills); `set_stairwell_from_landing_*` is over its band. The pieces are judged as objects; their exact night value is the lighting package's |
| Fit with the batch 02 back door and stair door | Not placed in the set shell (`set_roof_ladder_alley_*` shows an empty back door opening) |
| The real cause of the dark OPEN face | Set and studio disagree; not traced (rework 2) |
| Gas strut geometry through the swing | Shown at 0 and 88 degrees only; the 250 mm strut's reach over a 1 m lid at intermediate angles is unverified |
| FBX import, axes, slot mapping, transparency sorting of `Glass_Crazed`, colliders on render-only parts, the swing of the pull handle past the reveal | Untested in Unity |
| Cornice mesh flow | `_clay` and `_wire` renders failed (black) |
| Whether the 94 mm reach-through was ever wired | Not in the code at `318b68b`; the recommendation removes it |
