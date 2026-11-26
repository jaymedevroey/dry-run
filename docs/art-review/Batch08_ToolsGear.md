# Batch08_ToolsGear: art review

Reviewer: separate agent, against `docs/ART_BIBLE.md` (9.1 and the "Outside" columns void), `docs/ART_PIPELINE.md`, the
standard set in `Batch01_ShowroomFitout.md` and `Batch02_Doors.md`, GDD 2, 5, 8, 12, 13.9, 13.10, 13.13 #17 and 14,
`docs/UI_STYLE_GUIDE.md` 6.3, and the code (`Tools.cs`, `Inventory.cs`, `Lock.cs`, `GlassPane.cs`, `Loot.cs`,
`JewellerBuilder` loot load). Material: `Builds/art-review/Batch08_ToolsGear/round1/` at `9a278bf` (all 48 JPGs,
`metrics.json`). Image names below are that folder's JPGs.

## Round 1 (26-11-2026)

**Batch verdict: rework.** One model is ready for the player's hands: the torch. The pick profiles, the drill's build
(magnet base, slide, rack feed, capstan, battery) and the key-card system are right in concept, and every reference
dimension holds to 3 percent. But the work ends where a tradesman's eye starts. The crowbar is a blockout (claw is two
square prongs on a faceted bend). The drill's bits look like twisted ribbon and its chuck jaws are cubes outside the
nose. The bag's three states do not read as one bag, and the open one has torn-looking flaps and a strap lying loose
beside it. Everything is factory-new matte black: it reads as a catalogue, not a working crew's kit. Two of the seven
in-use shots do not show the tool working (crowbar, drill).

### Verdicts per model

| Model | Verdict | Main reason (image) |
| --- | --- | --- |
| SM_Tool_LockPick_Set | rework | Picks right (short hook, deep hook, half diamond, city rake, BOK L and TOK bar: `_detail`). The case reads as a moulded plastic box: a crimped rubber band where the zip should be, flat strips for elastic loops; closed it is a featureless slab with no zip pull (`_closed_34`). Handles are flat blocks with two scored ticks |
| SM_Tool_Crowbar_A | rework | Blockout. Claw is a bar split into two square prongs with a black collar step. The gooseneck shows its segments. No forged taper anywhere. The chisel end is a uniform flat with a square bright band. Uniform paint, 2016 of 8000 tris (`_detail_claw`, `_detail`, `_34`) |
| SM_Tool_Drill_Mag_A | rework | Right machine, built the right way (`_34`, `_fed_34`). At 0.3 m it fails: the 8 mm bit is a twisted ribbon with no core, and the chuck shows two cubes outside the nose for jaws (`_detail`). The capstan hub is an octagon (`_detail_controls`). The motor is a plain tube with no vents and no gearbox. Nothing on it is worn |
| SM_Tool_Drill_Bits_A | rework | Same ribbon bits. The 6 mm is stair-stepped (`_detail`). The tips are masonry-style spears, not metal-drilling points. The case is a plain box (`_34`) |
| SM_Tool_GlassCutter_A | rework | Credible compass cutter: cup, pivot boss, rod, head, knob (`_34`). But the six-wheel turret does not read at 0.3 m (a block with two pins, `_detail`). The scale is raised rings, not engraved marks. The cut disc renders as grey streaks (`_cut_34`) |
| SM_Tool_KeyCard_L1 | rework | Card right (ID-1, green band, big 1, slot punch). The lanyard is a stiff flat ring with a sharp tent-shaped spike at the fold (`_34`, `_fp`). The first C in "ACCESS" is a "<" and the 0 of the serial is a diamond (`_detail`) |
| SM_Tool_KeyCard_L2 | rework | Holder, reel and card credible (`_34`). Same glyph faults: "ACCESS" and the 0 of "0417-14" (`_detail`). Small fix |
| SM_Gear_Bag_Folded | rework | Reads as a padded box with crossed straps, not a folded duffel. It shares no feature with the open and full bag: no zip, handles, D-rings or base panel (`_34`, `_detail`) |
| SM_Gear_Bag_Open | rework | Flap edges jagged like torn plastic. Strap lies detached on the floor and the clips float in air (`_34`). Sliver triangles stick up inside (`_detail`, three visible). Interior near black |
| SM_Gear_Bag_Full | rework | Handles are stiff flat strips whose ends stick up in the air. No strap attached. Body is a smooth cushion with no sign of what is inside. Side bands stop abruptly (`_34`, `_detail`, `_fp`) |
| SM_Gear_Torch_A | approve | Credible single-18650 EDC torch: knurled tube, clip on its screw, tail cap, side button, bezel, reflector and LED. Detail holds at 0.3 m (`_34`, `_detail`). Note fix below, non-blocking |

### In-use shots (point 3 of the brief)

| Shot | Tool reads as working? | What is seen |
| --- | --- | --- |
| `use_lockpick_back_door` | yes | Hook in the upper keyway, BOK tension tool at the bottom of the keyway. Best read of the batch. Exposure 0.146 against the outside night band 0.05 to 0.09: it reads as day |
| `use_crowbar_stockroom_door` | no | The bar lies on the bench top, its chisel just touching the leaf edge. No gap, no leverage angle, leaf unmoved, bar tiny in frame. The approved stockroom door has a latch-edge guard on this face (Batch02 round 1, Secure #2), and the shot ignores it |
| `use_drill_safe` | partly | Base clamped on the door, body standing off it. The bit, the hole, swarf and any feed travel are invisible. The drill point sits about 0.4 m from the dial |
| `use_cutter_basement_window` | partly | Disc lifted out on the cup, beside the casement handle. The hole reads only as a hair-thin outline, and it overlaps the disc's own outline into a confusing double circle. Mean 0.0178, below the 0.02 floor, 7 percent crushed |
| `use_card_office_reader` | yes | Level 2 card at the square reader with the "2". It matches reader B of Batch02. But the reel hangs in mid-air on the wall plate |
| `use_bag_strong_room` | yes | Open bag on the floor, tray going in. The bag reads as a crumpled black sack |
| `use_torch_office` | beam yes, torch no | Beam pool on the desk and the note. The torch is a dark stub at the frame edge, and I cannot tell that the beam leaves its lens |

Level 1 and 2 cards read apart at a glance by band colour, numeral and carrier: lanyard against reel and holder
(`contact_sheet`, `loadout_layout`). Never colour alone: holds. No shot shows the level 1 card at the slim reader A.

### Change lists (most important first)

**SM_Tool_Crowbar_A** (the tool Jayme put first; 2016 of 8000 tris: use them)

| # | Change |
| --- | --- |
| 1 | Claw: forge it from the hex. The section flattens through the last 60 mm of the gooseneck into a curved claw 30 mm wide at the tips. V nail slot: 2 to 3 mm at the tips, opening to 10 mm over 35 mm. Tips taper to about 2 mm thick, inner faces ground bright. No square prongs, no collar step |
| 2 | Gooseneck: at least 32 segments round the bend (bend radius about 50 mm to the centreline), hex section carried through the bend, no visible facets at 0.3 m |
| 3 | Chisel end: 10 to 15 degree offset bend, then a wedge tapering from 16 mm to a 1.5 mm edge over 40 mm, about 25 mm wide, one bevel ground bright. Replace the flat with a square band |
| 4 | Wear on `Paint_Tool_Black`, as the Batch02 worn-paint rule: powder coat chipped to bare steel on the first 40 to 60 mm of both working ends, burr and dents on the chisel edge, polished patches where the hands go (`Grip_R`, `Grip_L`), scuffs along the shank. No patch wider than 30 mm except at the working ends |
| 5 | Forging line: a faint parting seam along two opposite hex flats, and a size or "600" stamp on a flat near the claw (no maker) |

**SM_Tool_Drill_Mag_A** (stared at for 45 s on the safe)

| # | Change |
| --- | --- |
| 1 | 8 mm bit as a real carbide-tipped twist drill: two flutes round a core of 15 to 20 percent of diameter, margins, helix about 30 degrees, at least 16 segments round. Point 118 to 135 degrees with two cutting lips, the brazed carbide tip a lighter insert (`Tool_Steel` on `Tool_Steel_Dark`) |
| 2 | Chuck: three jaws inside the nose bore, closing on the shank. Bevelled nose, three key holes on the body, toothed key ring as now. Remove the cubes outside the nose |
| 3 | Motor and gearbox: intake slots in the top cap and an exhaust slot ring near the gearbox; a gearbox housing between motor and spindle (`Aluminium_Cast`), with a gear selector. Break up the plain tube |
| 4 | Capstan hub and knobs at 24 or more segments. Knobs with grip texture (`Rubber_Grip`) |
| 5 | Wear: magnet pole faces bright ground steel with fine scratches; paint chipped on the base edges; swarf and dust in the base corners and on the slide; scuffed battery |
| 6 | Budget: 7960 of 8000 leaves no room. Recover triangles from hidden faces and flat panels (the chuck alone is 1672). Make LOD1 and LOD2 (ART_BIBLE 7: the drill is 0.46 m) |
| 7 | `Mount_Point` note says face normal -z. The bounds (min y 0) and the feed axis (-y) put the magnet face on y = 0, normal -y. Correct the note, or the axis if the note is right |
| 8 | Safety strap: the builder says a real job uses one. Add a 25 mm ratchet strap through the base's strap eye, round the safe, in the in-use set. It is the clearest "professional" cue in the shot |

**SM_Tool_Drill_Bits_A**

| # | Change |
| --- | --- |
| 1 | Bits 6, 10 and 13 mm with the geometry of Drill_Mag #1. The 6 mm needs at least 12 segments round and a smooth helix (it is stair-stepped now) |
| 2 | Size etched on each shank ("6.0", "10.0", "13.0"). A moulded size number at each cradle |
| 3 | Case: visible hinge barrels, a latch that reads as a snap catch, cradles that clip the shanks (they lie loose now: `_open_34`), scuffs on the lid |

**SM_Gear_Bag_Folded / _Open / _Full** (one bag, three states)

| # | Change |
| --- | --- |
| 1 | One pattern on all three states: top coil zip with a double slider and pulls. Two 38 mm webbing handles sewn to a webbing harness that runs down both sides and under the base. Grip wrap. End panels with D-rings. A darker ballistic base panel. Piping on the panel seams. The folded state shows these parts folded: the zip line and pulls, the handles on top, the end D-rings |
| 2 | Bag_Full: handles as loops, both ends sewn down. No free strap ends in the air. Strap clipped D-ring to D-ring with snap hooks. Contents press the fabric: two or three box corners 10 to 20 mm proud on the sides and top |
| 3 | Bag_Open: flap edges bound with the zip tape, straight and clean; no jagged tears. Strap clipped to its D-rings and draped beside the bag; no floating clips. Delete the sliver triangles inside (`_detail`) |
| 4 | Bag_Folded: a duffel folded in thirds or rolled, held by the shoulder strap wrapped once round it. Crease rolls 10 to 20 mm radius, the zip line visible on a fold. Size 360 x 275 x 94 mm is plausible; keep it |
| 5 | Fabric: `Fabric_Nylon` needs a 1000D basket-weave normal (about 0.5 mm pitch at 1024 px/m) and a slight sheen. Webbing needs a rib normal (about 1 mm). Stitch rows on webbing ends (box-X stitch) and seams. Today the fabric reads as smooth moulded plastic |
| 6 | Lining one step lighter than the shell (for example `#4A4F55`-class value, non-metal), so the open bag and its contents read in the dark. Re-render `_Open_detail` lit |
| 7 | Wear: scuffed base, dust on the base panel, frayed edges on webbing ends |

**SM_Tool_LockPick_Set**

| # | Change |
| --- | --- |
| 1 | Case as soft goods: a 5 mm coil zip (tape about 6 mm wide, teeth readable at 0.3 m) on the seam, an 8 mm stitched binding on the edges, panels crowned 2 to 3 mm. The slider with its pull must be visible in the closed state (`_closed_34` shows none) |
| 2 | Elastic loops: 15 mm elastic with stitch bars between the picks, slightly lifted over each handle |
| 3 | Handles: rounded section with a real grip pattern (ribs or stipple) along the thumb area, not two scored ticks |
| 4 | Wear: steel polished bright at the blade tips, case corners rubbed |

**SM_Tool_GlassCutter_A**

| # | Change |
| --- | --- |
| 1 | Turret: six wheels about 5 mm across on a disc about 18 mm across, each on its axle pin, the working wheel indexed down. It must read in `_detail` |
| 2 | Rod: engraved marks every 5 mm and figures every 50 mm (radius or diameter; no brand), instead of raised rings |
| 3 | Suction cup: a cam lever on the boss that sets the vacuum (the real way the cup holds and lifts the disc); keep the 60 mm cup |
| 4 | Knob: about 25 mm mushroom knob, rubber over, in place of the large ribbed grip, so the push point reads as a press knob |
| 5 | Disc: no streaked texture (`_cut_34`). Clear glass with the ART_BIBLE 4 faint green edge tint `#B9D6C9` on the 4 mm cut edge, so disc and hole read by their edges |

**SM_Tool_KeyCard_L1**

| # | Change |
| --- | --- |
| 1 | Lanyard: 20 mm woven polyester with a fine rib normal, laid in a loose loop with soft folds. No sharp tent at the fold. Outline smooth (at least 48 segments round the loop). The breakaway safety clip at the neck as two halves |
| 2 | Glyphs: every curve at 16 or more segments (the Batch02 ruling): "ACCESS", the serial's 0, the numerals |
| 3 | Slight wear: rubbed corners, a hairline scratch across the print |

**SM_Tool_KeyCard_L2**

| # | Change |
| --- | --- |
| 1 | Glyphs as L1 #2. Clean the 16 faces under 0.01 mm2 with it (L1: 7) |

**SM_Gear_Torch_A** (approved; non-blocking, with the next export)

| # | Change |
| --- | --- |
| 1 | `Use_Point` note says the beam is along +y. The torch's length axis is z (`size_unity` z 0.134, `Use_Point` at z 0.134). Correct the note to +z |
| 2 | Optional: anodising worn to bare aluminium on the bezel crown and the tail edge |

**In-use set (round 2)**

| # | Change |
| --- | --- |
| 1 | Crowbar: shoot at 1.0 to 1.2 m. The chisel goes in the latch gap at lock height, bar swung about 30 degrees off the leaf face (the levering position), leaf edge sprung 5 to 10 mm, crushed paint or splinters at the bite. Use a door without a latch-edge guard (office or workshop), or show the bar biting behind the stockroom guard |
| 2 | Drill: a camera angle where the bit enters the door, fed about 40 mm. A curl of swarf and a ring of chips below the hole. The strap of Drill_Mag #8 |
| 3 | Cutter: the hole's green edge reads (change GlassCutter #5). Disc held clear of the hole outline. Mean log luminance inside 0.02 to 0.05 |
| 4 | Card: no floating reel. The cord runs out of frame toward the hand position, card face flat to the reader target. Add the level 1 card at reader A (staff or workshop door) |
| 5 | Lock pick: re-key to the outside night band (0.05 to 0.09; it is 0.146) |
| 6 | Torch: torch large enough in frame to see the lit lens, beam leaving it |

### Batch-level points

| # | Point | Seen in |
| --- | --- | --- |
| 1 | Tone: everything is new, clean and matte black. A working crew's kit shows use: polish where hands go, chips on struck and levered steel, dust and swarf on the drill, a scuffed bag base. ART_BIBLE pillar 1 asks for the real object, and a real crew's tools are used | `contact_sheet`, `loadout_layout` |
| 2 | Value: six near-black dielectric classes (sRGB luma 45 to 61) cover nearly every surface. The kit reads as one black mass on the mat and will vanish at night. Separate by value, not hue (pillar 3): `Plastic_Mid` on the drill housings, a lighter lining, charcoal webbing against a black shell | `loadout_layout`, `use_bag_strong_room` |
| 3 | Real maker marks: none seen in any image. Text on the models is generic ("18V 9000N", "CARBIDE TIPPED 6-13", "STAFF / ACCESS LEVEL n", serials). Holds | all `_detail` views |
| 4 | Pick profiles, drill construction, cutter type, card system and bag size are the right choices. The rework is detail and finish, not concept | `SM_Tool_LockPick_Set_detail`, `SM_Tool_Drill_Mag_A_34` |
| 5 | `loadout_layout`: the cutter's rod runs under the folded bag (intersection) | `loadout_layout` |
| 6 | LODs: drill (0.46 m), crowbar (0.6 m) and the bags (up to 0.85 m) need LOD1 and LOD2 by ART_BIBLE 7. None are reported. Builder for round 2, or the Unity package if the art lead agrees | `metrics.json` |
| 7 | Metadata contradictions: `integration` says "FBX per model with its hierarchy", while the export code flattens it (rulings below). Bits lid note says "110 propped open" against a travel of 0 to 180. Make them agree | `metrics.json` |

### Material classes (ART_BIBLE 3.2 and 4)

All 14 pass the 40 to 235 luma rule. Rulings:

| Class | Ruling | Why |
| --- | --- | --- |
| `Tool_Steel` `#A9ACAF`, M1, 0.62 | merge into `Stainless_Brushed` | Same metallic and smoothness, albedo within 7 luma. Ground direction comes from UVs, as the brush direction does. Pick steel (301) is stainless anyway |
| `Tool_Steel_Dark` `#5A5D61`, M1, 0.45 | keep, fix | Black oxide and carbide need their own class. But a metallic 1 at luma 93 is below plausible bare metal (sRGB about 170 and up). Make it a dielectric coating (metallic 0, smoothness about 0.45), as `Anodised_Black` is, or raise the albedo |
| `Paint_Tool_Black` | keep, with a worn variant | The crowbar's finish. Needs the wear mask of the crowbar change list #4 |
| `Anodised_Black` | keep | Torch and cutter. Dielectric treatment is correct |
| `Rubber_Grip` | keep, add texture | Needs a stipple or rib normal. Smooth today, it reads as plastic |
| `Aluminium_Cast` | keep | Bare cast aluminium, rougher than stainless |
| `Plastic_Mid` | keep | The only value break on the drill; use it more |
| `Nylon_Webbing`, `Fabric_Nylon` | keep both, add weave | Different weaves (bag change #5). Today they read as smooth plastic |
| `Card_PVC` | keep | Gloss white card stock |
| `Card_Print_Green`, `Card_Print_Red` | keep as slot names, map to the existing `M_KeyCard1` / `M_KeyCard2` | No new Unity material, as the builder proposes |
| `Card_Print_Ink` `#2B2D31` | merge into `Plastic_Dark` (`#2E3033`) | Within 3 luma. Smoothness difference invisible on 0.04 mm print |
| `Led_Phosphor` | merge into the ART_BIBLE 4 "Emissive" class, emission off by default, on with the torch | It is an emitter, not a surface class |
| `Glass_Laminated` on lens and cut disc | accept the slot | One glass class in Unity. The disc is float glass, not laminated, but `M_Glass` serves; fix the review render (cutter change #5) |

Doc ticket for the art lead, not the builder: add the kept classes as ART_BIBLE 3.2 and 4 rows, together with the
plastic, worn-steel and sign rows from Batch02.

### Numbers

| Check | Result |
| --- | --- |
| 3 percent rule where a reference exists | Holds on every referenced dimension: pick 0.635 mm, BOK 0.838 x 2.54 mm, crowbar 600 mm, 16 mm hex, mass 2.2 percent, magnet base 195 x 70, stroke 135, DIN 338 bits, cutter 65 to 300 mm, ID-1 cards, duffel 711 x 407 x 399 (-1.7 percent), torch 134.2 / 25.4 / 22.8 mm. Bag volume 91.3 L against 95 L published (-3.9 percent): derived, not a reference dimension; accepted |
| Estimates | Pick 108 mm: plausible (handled hooks run 100 to 140 mm). Case 86 x 160 x 24: plausible. Reel 32 mm: right. Cutter cup 60 mm: plausible, rod 220 mm: needed for the 150 mm radius plus the head, right. Drill 136 x 456 x 296: plausible for an 18 V mag drill with a 135 mm stroke. Accepted |
| Triangles | All within 8 k: drill 7960 (no headroom), torch 7228, full bag 7184, open bag 6928, pick set 6328, cutter 5888, bits 5004, card L2 2680, folded bag 2252, card L1 2016, crowbar 2016 (underspent) |
| Grips and use points | Where a hand and the working end are, as far as the numbers show. Crowbar hands on the shank toward the claw for leverage, use point at the chisel edge, second at the claw. Drill right hand on a capstan knob (0.12 m off the hub), left on the carry handle, use point at the bit tip. Cutter left on the cup boss, right on the knob, use point at the wheel. Errors: drill `Mount_Point` normal, torch beam axis (notes, above) |
| Moving parts | On real axes with sensible travel. Drill feed 135 mm against 430 degrees of capstan at a 36 mm pinion: consistent. Cutter radius 32.5 to 150 mm: matches the 65 to 300 mm range. Lid 0 to 180, zip path 0.385 m against a 0.406 m perimeter. Reel cord 0.6 m. Spindle 130 to 520 rpm is slow for 8 mm carbide in hard plate, but within mag-drill gearing. Accepted |
| Mesh faults | 0 open edges, 0 zero-area faces. Faces under 0.01 mm2: drill 5, bits 3, card L1 7, card L2 16 (glyphs; clean them with the glyph fix). Sliver triangles inside Bag_Open (`_detail`). Glyph curves too coarse (cards). FBX round trip reported ok on all 11 |

### Rulings on the builder's open points

| Point | Ruling |
| --- | --- |
| Cutter shown on the basement window, not shop glazing | Right for the art, and right for the real world: a circle cut on one face cannot release a laminated pane, the PVB holds it. It is a **design ticket**: GDD 8 ("glazing 8 s") and the loadout tooltip ("Cuts through glazing quietly in 8 s") promise the shop windows, but `GlassPane` refuses the cutter there. GDD and tooltip must say "not laminated glass", or the design changes the panes. Not the builder's to fix |
| No gloves | Right: neither the GDD nor the code gives any. Gloves belong to the first-person arms (Batch10 / M6.06), not to a tool model. Ticket for the arms brief: the player's hands are gloved (thin dark work gloves); a pro leaves no prints |
| No safe-code object | Right: the code is knowledge (`Inventory.KnowsSafeCode`); the note is a Batch05 / ArtPass paper prop |
| Flattened FBX hierarchy | Accepted for round 1 only. Confirmed in `Art/Blender/Batch08_ToolsGear/common.py` (export re-parents every part to the root because `bake_space_transform` mis-converts grandchildren; parent inverses are already identity). Animation needs the chains: carriage to chuck, arm to head to turret, reel to holder to card, case lid to tension tools. Round 2: try a nested export without `bake_space_transform` (axis conversion on the root object only, Unity reads the root rotation) and prove it with the existing `fbx_round_trip` on the nested parts. If that fails, the Unity package rebuilds the hierarchy from `metrics.json` `parent` with the pivots kept, tested on the drill, cutter and L2 card before any animation. Fix the `integration` line, which still says "with its hierarchy" |
| Small tools look tiny at true size, 75 degrees | Models stay at true size: the world, the in-use shots and the grip and use points depend on it. This is a **design and tech ticket**: a viewmodel camera with its own vertical field of view (about 50 to 55 degrees) and hold distances of about 0.30 to 0.35 m. That doubles the on-screen size, and the held tool must not clip into walls. With that, the `_detail` views at 0.3 m are the standard each held model must meet. Today the torch meets it, the picks nearly do, and the crowbar, drill bits, chuck, cutter head and lanyard do not. The drill is not held while it runs: it is seen at 0.6 to 0.8 m on the safe for 45 s, which is its standard |
| Open bag detail dark | Accepted as a fault of the model, not only the light: the lining is as dark as the shell (bag change #6) |
| Fabric fairly smooth | Rework (bag change #5) |
| 6 mm bit chunky | Rework (bits change #1) |
| In-use shots with a longer lens and the player's torch | Accepted as review shots: they show the contact. The torch is not in the code (GDD 12 question 2), so these shots assume a design decision not yet made; say so in the slice report |
| Drill point 0.4 m from the dial (`ArtPass.DrillScars`: face centre, 1.25 m) | Found in review. **Level ticket**: a safe is drilled close to the dial, on the lock side, within about 100 mm, to reach the lock. Move the drill-scar point there; the art follows |

### Could not judge

| Item | Why |
| --- | --- |
| FBX import, axes, slot mapping | Nothing imported into Unity. The flattened export is confirmed in the build code only, not by opening the FBX files |
| Final look of the 14 material classes in Unity | No Unity materials yet |
| Level 1 card against reader A | No shot |
| Torch beam direction in `use_torch_office` | The lens is not visible in frame |
| Viewmodel read at the real hold distance | No viewmodel camera exists |
| Weight and handling of the full bag (gold bar case in a soft bag) | Not shown; GDD load is per piece |

## Round 2 (26-11-2026)

Reviewer: a separate agent, neither the builder nor the round 1 reviewer. Material:
`Builds/art-review/Batch08_ToolsGear/round2/` at `567f9c6` (all 63 JPGs, `metrics.json`, `build.log`), each reworked
model compared with its round 1 images. Image names below are that folder's JPGs. This is the last rework round the
project allows for this batch, so every `rework` says how it ends.

**Batch verdict: rework.** Five of the eleven models are ready for the player's hands: the torch, both key cards, the
magnetic drill and the bit case. Three are close and need small, fully specified fixes with no further reviewer round:
the crowbar (both working ends are still blunt), the lock pick set and the glass cutter (one shared rubber material
reads as pumice; a zip, a knob). The loot bag fails in all three states: it is assembled from rigid slabs and planks
and does not read as fabric, the folded state worst. It must be rebuilt as soft goods. The hard tools no longer read as
a catalogue (wear, value steps, real twist drills), and seven of the eight in-use shots show the tool working.

### Verdicts per model

| Model | Verdict | How it ends | Main reason (image) |
| --- | --- | --- | --- |
| SM_Tool_LockPick_Set | rework | small fix, no review | Picks, tension tools, lifted elastic loops, lighter lining and a visible zip pull are right (`_detail`, `_closed_34`). The handles read as pumice, not ribbed rubber (`_detail`, `_vm`). The zip is a row of square blocks standing on one half's rim. The case keeps straight 15 mm walls, flat panels and corners of a few facets, so it still reads half as a moulded tray (`_detail`, `_closed_34`) |
| SM_Tool_Crowbar_A | rework | small fix, no review; Jayme sees the re-rendered detail views | No longer a blockout: one forged bar, smooth gooseneck, hex carried through, a curved claw with a real nail slot, chips, a "600" stamp (`_detail_claw`, `_vm`). But both working ends are blunt. The chisel is a stub cut off by one steep bevel, with a hard-edged bright square on it (`_detail`; side profile in `contact_sheet`). The claw tips are square-cut and about 5 mm thick (`_detail_claw`) |
| SM_Tool_Drill_Mag_A | approve | ready | All eight points answered. A real twist drill held by jaws inside the nose, vented motor, cast gearbox, round hub, chipped base, ground pole faces, swarf (`_detail`, `_detail_chuck`, `_detail_base`, `_34`). Reads as a machine at work on the safe (`use_drill_safe`). Notes below go with the export |
| SM_Tool_Drill_Bits_A | approve | ready | Real two-flute bits with margins and brazed tips; clips, hinge barrels, snap catch; the empty cradle marked 8 says where the fourth bit is (`_detail`, `_open_34`). Notes below |
| SM_Tool_GlassCutter_A | rework | small fix, no review | The build answers all five points: six-wheel turret on pins, engraved scale with figures, cam lever, mushroom knob, green disc edge (`_detail_turret`, `_detail`, `_fp`). But the suction cup, smooth dark rubber in round 1, now reads as cast iron or stone (`_detail`, `_34`, `use_cutter_basement_window`), and the knob shows its facets (`_detail`) |
| SM_Tool_KeyCard_L1 | approve | ready | Clean glyphs, a hairline scratch, rubbed patches. The lanyard is a smooth ribbed loop with a two-half breakaway clip and no tent (`_detail`, `_34`, `_vm`) |
| SM_Tool_KeyCard_L2 | approve | ready | Clean glyphs, 0 faces under 0.01 mm2 (`_detail`, `_vm`, `metrics.json`) |
| SM_Gear_Bag_Folded | rework | rebuild | About 15 flat rectangular slabs with square ends stacked on a box; a strap end and the slider parts stand clear of the pack and project past its edge (`_34`, `_vm`, `_detail`). It carries the zip line, handles, D-rings and base panel round 1 asked for, but under 1 m it does not read as folded fabric |
| SM_Gear_Bag_Open | rework | rebuild, with the shared pattern | Flap edges clean, strap clipped, lining lighter (`_34`, `use_bag_strong_room`). But the flaps are rigid boards standing out like trunk lids, the strap is five straight pieces with hard kinks (`_34`), pointed shards stand at both mouth corners and the lining shows its facets (`_vm`) |
| SM_Gear_Bag_Full | rework | rebuild, with the shared pattern | Reads as a duffel from 1.5 m: harness with box-X tacks, loop handles, piping, darker base, strap hooked to a D-ring (`_34`). At 0.3 m the handles, wrap and strap are rigid ribbed slabs 4 to 10 mm thick (`_detail`, `_vm`). The shell is a smooth cushion: no contents pressing through, no stitch rows (`_34`, `contact_sheet`) |
| SM_Gear_Torch_A | approve | ready (round 1) | Unchanged; `Use_Point` note corrected to +z |

### Round 1 points against round 2

| Model | Round 1 point | Round 2 (image) |
| --- | --- | --- |
| Crowbar | 1 claw | Partly. Forged from the hex, curved, 30 mm, no collar, no square prongs. The slot is built 10 mm at the tips narrowing to a 2.5 mm throat: that is the real nail slot and is accepted (round 1's numbers were the wrong way round). Tips not tapered to 2 mm: square-cut, about 5 mm (`_detail_claw`) |
| | 2 gooseneck | Answered (`_detail_claw`) |
| | 3 chisel | Partly. The 12 degree offset is there. The wedge is not 16 to 1.5 mm over 40 mm: close to full thickness to the end, then one steep bevel; the bright face is still a hard-edged square (`_detail`, `contact_sheet`) |
| | 4 wear | Partly. Chips near both ends and grip polish read (`_detail`, `_vm`). The bare steel on the claw is an even 3 to 5 mm mottle that reads as a cast surface, not scratched steel (`_detail_claw`) |
| | 5 seam, stamp | Answered (`_detail_claw`, `_vm`) |
| Drill | 1 bit, 2 chuck, 3 motor and gearbox, 4 hub and knobs, 5 wear | Answered (`_detail`, `_detail_chuck`, `_34`, `_detail_controls`, `_detail_base`) |
| | 6 budget, LODs | Answered: 7544 of 8000, LOD1 3772, LOD2 1886 |
| | 7 `Mount_Point` | Answered: normal -y |
| | 8 strap | Answered (`use_drill_safe`) |
| Bits | 1 bit geometry | Answered (`_detail`) |
| | 2 sizes | Partly. Cradle numbers read; the shank etching is about 1 mm high and reads as specks at 0.3 m (`_detail`) |
| | 3 case | Answered (`_open_34`, `_detail`) |
| Bags | 1 one pattern | Answered as a parts list on all three (`_34` of each). Read as one bag: full and open yes, folded only by its parts |
| | 2 full | Partly. Loop handles sewn down, strap hooked D-ring to D-ring, no ends in the air (`_Full_34`). Contents pressing through: seen in no image |
| | 3 open | Partly. Clean bound flap edges, strap clipped and draped, no floating clips (`_Open_34`). Shards at the mouth corners (`_Open_vm`). Slivers inside: not judged, `_Open_detail` is a dark gradient |
| | 4 folded | Not answered. Folded in thirds with one strap round it as asked, but it reads as slabs on a box and a strap end is in the air (`_Folded_34`, `_Folded_vm`) |
| | 5 fabric | Partly. Basket weave and rib normals read at 0.3 m (`_Full_detail`, `_Folded_detail`), but a rib on a 4 to 10 mm slab reads as corrugated plastic. Box-X tacks yes, stitch rows none |
| | 6 lining | Answered in `use_bag_strong_room`. `_Open_detail` still shows nothing |
| | 7 wear | Partly. Darker base reads; scuffs, dust and frayed tacks are visible in no view |
| Lock pick | 1 soft case | Partly. Binding and a visible slider with pull: yes (`_closed_34`). Coil zip: blocks about 2.5 mm at 6 mm pitch on one half only, a plain ridge when closed. Crown: none reads, the panel lies inside a raised rim |
| | 2 elastic | Answered (`_detail`) |
| | 3 handles | Partly. Rounded section yes; the eight ribs do not read under the stipple (`_detail`, `_vm`) |
| | 4 wear | Partly. Blades bright; rubbed corners not seen |
| Cutter | 1 turret, 2 scale, 3 cam lever, 4 knob | Answered (`_detail_turret`, `_detail`) |
| | 5 disc | Answered in `_fp`, `_vm` and the in-use shot. `_cut_34` still shows grey bands across the disc: a studio reflection, not the model |
| Card L1 | 1 lanyard, 2 glyphs, 3 wear | Answered (`_34`, `_detail`) |
| Card L2 | 1 glyphs | Answered (`_detail`) |
| Torch | 1 note | Answered. 2 (optional worn anodising): not done |

### In-use shots

| Shot | Tool reads as working? | What is seen |
| --- | --- | --- |
| `use_lockpick_back_door` | yes | 0.084, inside the 0.05 to 0.09 band. The camera moved back: pick and cylinder are about 100 px, where round 1's framing read best |
| `use_crowbar_office_door` | partly | The chisel touches the leaf edge with two splinters. The bar hangs down the leaf face (the builder's own note); a bar levers a latch from the side. No lever handle, cylinder or reader in frame, no sprung gap to see. Still the weakest shot |
| `use_drill_safe` | yes | Base beside the dial, bit in the plate, swarf curl and chips, strap through the eye. Best shot of the batch. 0.0191, 0.001 under the floor: accepted |
| `use_cutter_basement_window` | yes | Hole and disc both read by their green edges. The two circles still overlap in the frame but read as two objects. 0.0217 |
| `use_card_l1_workshop_reader` | yes | Level 1 card flat to slim reader A; the lanyard is one taut straight band |
| `use_card_l2_office_reader` | yes | Level 2 holder flat to square reader B, cord out of frame, no floating reel |
| `use_bag_strong_room` | yes | Lining lighter than the shell, trays read inside |
| `use_torch_office` | yes | Lit lens and a cone leaving it. 0.079 against the office band 0.02 to 0.05 (the review haze); desk and note are out of frame |

### Remaining change lists (most important first)

**Shared: materials and lettering** (fixes the main fault of the lock pick set and the cutter)

| # | Change |
| --- | --- |
| S1 | `Rubber_Grip`: stipple no higher than 0.1 mm at 0.4 to 0.6 mm pitch. Now the pits read 0.5 to 1 mm: pick handles, cutter knob and torch buttons look like pumice |
| S2 | Cutter suction cup: no stipple and at most 20 percent of the dust mask. Smooth moulded rubber, smoothness about 0.45, on its own slot (`Rubber_Smooth`, albedo as `Rubber_Grip`) |
| S3 | Ground steel on the crowbar: no `Stainless_Brushed` patch with a straight boundary. Bare steel comes from the wear mask and fades over 5 to 10 mm |
| S4 | Lettering lost since round 1: restore "18V 9000N" on the drill plate (now three bars: `SM_Tool_Drill_Mag_A_detail_base`) and "CARBIDE TIPPED 6-13" on the bit case lid (now a blank label: `SM_Tool_Drill_Bits_A_34`), as glyph geometry at 16 segments per curve like the cards |

**SM_Tool_Crowbar_A** (small; accepted by the numbers in `metrics.json`; Jayme sees the re-rendered views)

| # | Change |
| --- | --- |
| 1 | Chisel: behind the 12 degree offset one straight wedge 45 to 50 mm long, 25 mm wide at the edge, 16 mm thick tapering to a 1.5 to 2 mm edge; the ground bevel on the last 12 mm only. Remove the pinched waist behind it. Report `chisel_edge_mm` and `chisel_taper_mm` |
| 2 | Claw tips: taper to 2 to 2.5 mm over the last 30 mm (now about 5 mm, square-cut), tip ends rounded in plan (radius about 3 mm). Slot unchanged. Report `claw_tip_mm` |
| 3 | S3 |
| 4 | Bare steel on the last 40 to 60 mm of both ends: scratches running along the bar and 1 to 4 mm chips on the arrises, in place of the even mottle |
| 5 | Re-render `_detail`, `_detail_claw` and one side profile of each end at 0.3 m |

**SM_Tool_LockPick_Set** (small)

| # | Change |
| --- | --- |
| 1 | S1, so the eight handle ribs read (ribs 0.5 mm deep at about 3 mm pitch) |
| 2 | Zip: coil on both tapes at a pitch of 1.5 mm or less, as a ribbed bead about 2.5 mm wide (normal detail is enough). Remove the square blocks on the lower rim |
| 3 | Shell: panels crowned 2 to 3 mm above the binding, side walls convex, closed thickness 24 mm or less (now 30) |
| 4 | Corners: radius 12 mm or more, 8 or more segments each |
| 5 | Wear mask on the four outer corners, patches of 8 to 10 mm |

**SM_Tool_GlassCutter_A** (small)

| # | Change |
| --- | --- |
| 1 | S2 |
| 2 | Knob: 24 or more segments round and 10 or more rings on the profile; check the diameter against round 1's 25 mm (it reads wider than the head block in `_34`) |
| 3 | Review render only: `_cut_34` on a darker card or tilted 10 degrees, so the disc reads clear as it does in `_fp` |

**SM_Gear_Bag_Folded / _Open / _Full** (rebuild as soft goods; pattern, shell size, hardware and materials stay)

| # | Change |
| --- | --- |
| 1 | Webbing, handles, shoulder strap and grip wrap as soft strips 2 mm thick (now 4 to 10 mm slabs with square ends): swept ribbons with 12 or more segments per 100 mm, lying on the shell, sagging 5 to 15 mm between tacks. No straight unsupported run, no end in the air |
| 2 | Folded: fold rolls of 10 to 20 mm radius continuous round the three layers; the top layer sags 5 to 10 mm; the strap pulls the pack in 5 to 8 mm where it wraps; handles lie flat and curved; the cam buckle has a slot, a bar and a tail. At most 8 separate strips visible on top (now about 15) |
| 3 | Full: three corners of the contents 10 to 20 mm proud (the builder states five; none is seen); the harness bites 3 to 5 mm into the shell; the top sags 10 to 15 mm along the zip between the handles; two stitch rows (3 mm stitch) along webbing edges and piping, as normal detail |
| 4 | Open: flaps as fabric: each slumps over the side with a 20 to 40 mm droop. Remove the shards where the flap ends meet the end panels. Lining at 24 or more segments round the section. Strap as one soft curve |
| 5 | Zip as lock pick #2, on a 12 mm tape each side |
| 6 | `_Open_detail` aimed at the mouth edge: binding, zip tape and lining in one lit frame. `_vm` at a distance that frames the bag |

**Approved models: notes to carry with the next export** (no review)

| Model | Note |
| --- | --- |
| Drill | Carry handle: 8 or more segments per 90 degree bend, round section, smooth shaded; it is flat-shaded facets in `_vm` and `use_drill_safe`. S4. Column housing: one split line and four screw bosses on the side, the largest face is a blank slab (`use_drill_safe`). Chuck key holes as 6 mm round blind holes (hex patches in `_detail_chuck`). The three white squares on the gearbox (`_detail_controls`) become a selector legend or go |
| Bits | S4. Shank sizes etched 2.5 mm high |
| Card L1 | The rubbed patches read as pale blotches beside "STAFF" and the "1" (`_detail`, `use_card_l1_workshop_reader`): halve their contrast |

**In-use set** (set dressing, no model change, no review)

| # | Change |
| --- | --- |
| 1 | Crowbar: bar level at lock height (1.0 m), square to the gap, swung 30 degrees off the leaf in plan; camera level with the lock at 1.0 to 1.2 m; lever handle, cylinder and reader B in frame; the 8 mm sprung gap against a lit frame edge |
| 2 | Lock pick: keep the key (0.084), go back to round 1's framing (pick and cylinder about a third of the frame height) |

### Batch-level points

| Point | Round 2 | Seen in |
| --- | --- | --- |
| Round 1 #1, tone | Answered for the hard tools: chipped paint, ground faces, swarf, a scratched card. The bags show no use | `SM_Tool_Drill_Mag_A_detail_base`, `SM_Tool_KeyCard_L1_detail` |
| Round 1 #2, value | Answered: drill housing mid grey, webbing charcoal, lining lighter; the dark classes now span luma 46 to 98 | `loadout_layout`, `metrics.json` |
| Round 1 #3, maker marks | Holds: none | all `_detail` views |
| Round 1 #5, #6, #7 | Answered: cutter clear of the folded bag; LOD1 and LOD2 for crowbar, drill, three bags and the level 1 card; `integration` and the lid note agree | `loadout_layout`, `metrics.json` |
| Material rulings | Followed: `Tool_Steel` and `Card_Print_Ink` merged, `Tool_Steel_Dark` dielectric, `Led_Phosphor` under Emissive, weave and rib normals added. `Rubber_Grip` texture overdone (S1). New `Fabric_Ballistic` `#2C2E32` (luma 46) and `Fabric_Lining` `#4E535A` (luma 82): accepted | `metrics.json` `materials_added` |
| New: wear in Unity | The wear is a vertex colour mask (`Wear`: R chips, G polish, B dust). URP Lit does not read vertex colours. **Tech ticket**: one wear shader graph or baked mask textures; until then the tools import unworn, and what these renders show is not what the game shows | `metrics.json` `integration` |
| New: viewmodel | The proposed viewmodel camera (0.32 m, 52 degrees) does not frame the crowbar or any bag (`framing.inside` false). The design ticket of round 1 stays open | `_vm` of crowbar and bags |

### Numbers

| Check | Result |
| --- | --- |
| 3 percent rule | Holds on every referenced dimension (pick 0.635 mm, BOK 0.838 x 2.54, bar 600 and 16 mm, mass +2.4 percent, base 195 x 70, stroke 135, DIN 338 bits, cutter 65 to 300 and the 180 mm hole, ID-1 cards, torch). Bag 711 x 412 x 402 against 711 x 406 x 406 (+1.4, -0.9 percent); 90.7 L holds the 79.5 L take |
| Estimates changed | Pick case 94 x 174 x 30 (was 86 x 160 x 24): thick for a pick case, see lock pick #3. Folded bag 284 x 112 x 391 (was 275 x 94 x 360): follows the fold in thirds, accepted |
| Triangles | All within 8 k: drill 7544, torch 7228, full bag 7060, pick set 6960, open bag 6844, bits 6442, cutter 6202, crowbar 5404, card L2 3404, card L1 3246, folded bag 2996 |
| LODs | 50 and 25 percent on the six models over 0.3 m. Cutter (0.24 m), pick case, bits, card L2 and torch: one LOD, as ART_BIBLE 7 |
| Mesh faults | 0 open edges, 0 zero-area faces, 0 faces under 0.01 mm2 on all 11 |
| FBX | Nested hierarchy, round trip 0.0 mm on all 11 (the builder's own Blender re-import); 23 files in `Art/Export/Batch08_ToolsGear/` |

### How the batch ends (no further rework round)

| Group | Models | Next step |
| --- | --- | --- |
| Ready | Torch, key cards L1 and L2, drill, bit case | To the Unity package, with the notes above |
| Small fixes | Crowbar, lock pick set, glass cutter; S1 to S4; two in-use shots | The builder works the lists, re-renders the named views and writes the measured numbers to `metrics.json`; the integrator shows Jayme those views. No reviewer round |
| Rebuild | Bag folded, open, full | A new build as its own batch, with its own review. Until then the three bags are `in-repo placeholder` (ART_BIBLE pillar 5), usable from 1.5 m, not final |

### Could not judge

| Item | Why |
| --- | --- |
| FBX import, axes, slot mapping, the nested hierarchy in Unity | Nothing imported into Unity |
| Wear in the game | No shader reads the vertex colour mask yet |
| Final look of the 15 material classes in Unity | No Unity materials yet; the review materials are the reference |
| Crowbar edge and tip thickness | Estimated from the pictures; `metrics.json` carries no such number |
| Inside of the open bag (slivers, lining) | `SM_Gear_Bag_Open_detail` is a dark gradient |
| The five box corners in the full bag | Not visible; whether they exist in the mesh is not in `metrics.json` |
| LOD1 and LOD2 meshes | Triangle counts only, no image |
| Viewmodel read of the crowbar and the bags | `_vm` crops them |
| Wear under the night key | The in-use shots are too dark to show it |
