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
