# Batch02_Doors: art review

Reviewer: separate agent, against `docs/ART_BIBLE.md` (9.1 and the "Outside" columns void), `docs/ART_PIPELINE.md`, GDD 3,
8, 13.2 to 13.4, 13.11 and 14, `docs/LEVEL_JEWELLER.md` (lock table) and `IntelSubject.LockFacts` / `MaglockFacts` (what
the player reads from 2.5 m). Material: `Builds/art-review/Batch02_Doors/round1/` at `e1d2029` (all 97 JPGs, `metrics.json`).
Image names below are that folder's JPGs.

## Round 1 (26-11-2026)

**Batch verdict: rework.** The numbers are clean (every footprint 0.0 mm, max 1340 of 3000 tris) and the system is built
on the right rules: passage, card and one-sided doors are told apart on both faces, devices sit where an installer puts
them, front and back of house read apart by finish. It fails the job this batch exists for in three places the game
itself states as readable facts (`IntelSubject.LockFacts`: "card level N", "card reader, alarmed", "maglock; green
break-glass on the ... side"): card level 1 and 2 doors look identical, the secure doors show nothing of their alarm or
maglock from the side the player scouts them from, and the back door's thumb turn does not read at 2.5 m. The worn paint
reads as cloud blotches, not use.

### Verdicts per model

| Model | Verdict | Main reason |
| --- | --- | --- |
| SM_Door_Leaf_Veneer_A | approve | Credible flush veneer leaf, lippings, kick plates, pivot straps (`SM_Door_Leaf_Veneer_A_34`, `set_staff_door_showroom_day`) |
| SM_Door_Leaf_Steel_A | rework | Geometry right; the `Steel_Painted_Worn` mask paints grey cloud blobs at the hand band and the foot (`SM_Door_Leaf_Steel_A_34`, `_stopface_34`) |
| SM_Door_Leaf_Security_A | rework | At 2.5 m it is the steel leaf with white dots; the 3.5 mm sheeting is inset 2 mm and invisible (`door_Secure_workshop_close`, `SM_Door_Leaf_Security_A_34`) |
| SM_Door_Frame_Timber_A | approve | Linings, architraves, stops, floor-spring plate read correctly (`SM_Door_Frame_Timber_A_34`, `_stopface_34`) |
| SM_Door_Frame_Steel_A | rework | Same wear mask: blotches on both jamb feet (`SM_Door_Frame_Steel_A_34`, `door_Card_BOH_office_close`) |
| SM_Door_Frame_Security_A | approve | Welded frame, returns, threshold, keeps on the latch jamb (`SM_Door_Frame_Security_A_stopface_34`) |
| SM_Door_Iron_Passage_A | approve | Levers on roses, latch only: nothing that locks (`SM_Door_Iron_Passage_A_34`, `door_Passage_BOH_corridor_close`) |
| SM_Door_Iron_Card_A | approve | Levers, euro escutcheon both faces, sashlock forend; tier 1 reads as roses (`SM_Door_Iron_Card_A_34`) |
| SM_Door_Iron_Secure_A | rework | Approach (pull) face carries no tell of the maglock armature (`door_Secure_workshop_close`, crop of the head) |
| SM_Door_Iron_Exit_A | rework | Inside thumb turn is a 10 x 20 px oval on the backplate, indistinguishable from the secure door's cylinder (`door_Exit_corridor_close` against `door_Secure_workshop_close`) |
| SM_Door_Reader_A | approve | Credible mullion reader; keep it as the level 1 reader (`SM_Door_Reader_A_34`) |
| SM_Door_Maglock_A | rework | Featureless dark slab, same tone as the leaf and frame; vanishes at the head (`SM_Door_Maglock_A_34`, `set_stockroom_secure_face_day`) |
| SM_Door_Contact_A | approve | Surface reed contact, white, at the head on the protected side (`SM_Door_Contact_A_34`, `door_Secure_stockroom_close`) |
| SM_Device_BreakGlass_A | rework | 8 degenerate faces (`metrics.json`; ART_PIPELINE 2 forbids zero-area faces); otherwise reads as a green release from 2.5 m |
| SM_Device_Keypad_Alarm_A | approve | White LCD keypad on a back box, reads as the alarm keypad (`door_Exit_corridor_34`, `set_corridor_back_door_night` LED) |
| SM_Door_Sign_StaffOnly_A | rework | Builder box `ArtPass.StaffSign` is 6 mm deep, model 3.4 mm, footprint not computed (`match: null`); the O is an octagon (`SM_Door_Sign_StaffOnly_A_34`) |

### Verdicts per door type (both faces at 2.5 m, against GDD 8 and the lock table)

| Type (door) | Lock by the rules | Reads on face A | Reads on face B | Verdict |
| --- | --- | --- | --- | --- |
| Passage_FOH (consultation) | none | lever only (`_showroom_close`) | lever only (`_consultation_close`) | approve |
| Card_FOH (staff, L1) | card 1, both sides, not alarmed | lever, cylinder, reader, Staff Only (`_showroom_close`) | lever, cylinder, reader (`_corridor_close`) | approve |
| Card_BOH (office L2; workshop L1 shares it) | card 2 / card 1, both sides | lever, cylinder, reader | same | rework: level 1 and 2 identical (`set_workshop_stockroom_door_day` shows both side by side) |
| Passage_BOH (staff room; stair, utility share it) | none | lever only | lever only | rework: wear mask; stair and utility are fire doors by the builder's own decision and carry no fire-door sign |
| Secure (stockroom; strong room shares it) | card 2 both sides, Z6 contact, maglock, break-glass on the secure side | workshop face: backplate lever, anti-drill cylinder, reader; no alarm or maglock tell (`_workshop_close`) | maglock, contact, break-glass, reader (`_stockroom_close`) | rework |
| Exit (back door) | key outside, thumb turn inside, Z2 contact, keypad | alley: pull bar and cylinder, no lever: one-sided reads (`_alley_close`) | lever on backplate, keypad beside; thumb turn does not read (`_corridor_close`) | rework |

No door shows a lock the rules do not give it. The key-override cylinder on card doors is accepted: it is the pick
target the GDD's "card or tool" needs. Tier reads from the furniture (roses = tier 1, backplate and anti-drill escutcheon =
tier 2), which matches the lock table.

### Change lists (most important first)

**Card level (Card_BOH, Secure): new SM_Door_Reader_B**

| # | Change |
| --- | --- |
| 1 | Level 2 doors (office, stockroom, strong room) get a second reader model told apart by shape, not colour (UI rule 8): single-gang square wall reader about 86 x 86 x 25 mm on its back box, same `Plastic_Dark` body and white card target, a printed "2" zone label of at least 15 mm cap height on the plate. Level 1 doors (staff, workshop) keep SM_Door_Reader_A. Same 1.0 m centre, latch side, both faces |
| 2 | Show A and B side by side in `door_schedule` and in one set shot from the workshop (workshop door and stockroom door in frame) |

**SM_Door_Leaf_Security_A and the Secure type**

| # | Change |
| --- | --- |
| 1 | Approach-face tell for "alarmed" and "maglock" on the workshop face of the stockroom door and the stockroom face of the strong room door: an engraved sign as SM_Door_Sign_StaffOnly_A's system (stainless, black capitals, at least 20 mm cap height, about 300 x 150 mm, centre 1.6 m), text "SECURE AREA / AUTHORISED STAFF ONLY / ALARMED DOOR" (new SM_Door_Sign_Secure_A) |
| 2 | Latch-edge guard on the same (pull) face: stainless angle 40 mm wide, 2 mm, full leaf height minus 100 mm, lapping the 20 mm latch gap onto the frame, cut round the backplate; it is real anti-jemmy hardware and the clearest "heavy door" read |
| 3 | Make the sheeting visible: plate face 15 mm in from every leaf edge with a 3.5 mm step and 1 mm chamfer, so the leaf reads as a plated door, not a flush one |
| 4 | SM_Door_Iron_Secure_A: show the armature's through-bolts on the pull face: two 38 mm stainless caps at the armature centres (latch-side top), so the maglock has a physical trace on the side it is scouted from |
| 5 | Optional, recommended: paint secure and exterior steel at the light end of ART_BIBLE 3.2 (`#5A5F66`); at `#4A4F55` the strong room door is a black slab in its 0.03 room (`set_stockroom_strong_room_door_day`) |

**SM_Door_Maglock_A**

| # | Change |
| --- | --- |
| 1 | Housing in `Stainless_Brushed` (anodised aluminium in reality) instead of the dark slab, so it reads against the anthracite leaf and frame |
| 2 | End caps (5 mm, `Plastic_Dark`), cable entry at the hinge end with a 20 mm conduit run into the frame head, a 30 x 15 mm label patch; keep within 3 k tris |

**SM_Door_Iron_Exit_A**

| # | Change |
| --- | --- |
| 1 | Thumb turn that reads at 2.5 m: wing 50 mm wide, 30 mm proud, set horizontal on a 52 mm round rose below the lever, clearly unlike the keyhole escutcheon of the secure set |
| 2 | Outside (alley) face: an alarm-company label on the leaf at 1.5 m, about 120 x 80 mm, white with black text "PROTECTED BY INTRUDER ALARM" (no brand), so "contact" is honest from the alley |

**Steel_Painted_Worn (SM_Door_Leaf_Steel_A, SM_Door_Frame_Steel_A)**

| # | Change |
| --- | --- |
| 1 | Replace the cloud-noise blotches with wear where use makes it (ART_BIBLE 4 "edge wear on handles"): 2 to 5 mm chipped strips along the latch-stile edge and the frame arrises at 0.8 to 1.3 m and below 0.3 m; a smoothness-only polished hand zone round the lever (about 150 x 250 mm), no albedo change there; short horizontal scuffs on the jamb feet. No patch wider than 30 mm |
| 2 | Keep scuff albedo inside 3.2 painted steel where the paint is not worn through; primer `#7C8084` only in the chip strips |

**Passage_BOH (stair door, utility door)**

| # | Change |
| --- | --- |
| 1 | The builder calls both fire doors: add a round fire-door sign on both faces at 1.6 m (about 80 mm diameter, blue with white text "FIRE DOOR KEEP SHUT", new SM_Door_Sign_FireDoor_A), as a real installation carries |

**SM_Device_BreakGlass_A**

| # | Change |
| --- | --- |
| 1 | Remove the 8 degenerate faces |

**SM_Door_Sign_StaffOnly_A**

| # | Change |
| --- | --- |
| 1 | Compute the footprint against `ArtPass.StaffSign` (0.3 x 0.1 x 0.006) and meet it: 3 mm plate on a 3 mm hidden stand-off, or 6 mm plate |
| 2 | Letter curves at 16 segments or more (the O reads as an octagon at 1 m) |

### Batch-level points

| # | Point | Seen in |
| --- | --- | --- |
| 1 | FOH and BOH read apart at a glance (veneer and timber against anthracite steel); the BOH reads as one building with one door family | `set_staff_door_showroom_day`, `set_corridor_south_day` |
| 2 | The three security levels: passage against card reads (reader, cylinder); card against secure is weak (dots and a backplate). Points above lift it | `set_workshop_stockroom_door_day` |
| 3 | Pillar 4 holds: every object of each day set is recognisable at night | all `set_*` pairs |
| 4 | Generic where it matters: without signage the corridor reads as an office corridor. The secure and fire-door signs above are the minimum; door labels (office "PRIVATE") would lift it further | `set_corridor_south_day` |
| 5 | New material classes: `Steel_Painted_Worn` is the zone variant ART_BIBLE 4 asks for (one class per zone) and justified; `Plastic_White` (`#E2E2DC`, luma 226) and `Plastic_Green` (`#2E9A4E`, luma 113) are inside the 40 to 235 rule and needed (keypad, contacts, release). ART_BIBLE 4 has no plastic row: add "Plastic, devices" and "Painted steel, worn (BOH)" rows (doc ticket for the art lead, not the builder) | `metrics.json`, ART_PIPELINE 3 |
| 6 | Numbers: 16 models, every footprint core 0.0 mm, all within 3 k (max 1340); hardware projections 0.5 to 145 mm render only, accepted as in batch 1 with the same two Unity conditions (no collider on render-only parts; swing-test the pulls); off-grid extents are builder dimensions; 80 open edges per frame plausibly the reveal and floor faces, not verified one by one | `metrics.json` |
| 7 | Centre-hung pivots with floor springs on every door are unusual for a staff room or stair door but are forced by the builder's hinge axis; accepted | `decisions` |
| 8 | The `_close` views of ironmongery and devices show the object a few pixels wide on an empty cyclorama; judged from the `door_<Type>` views and crops instead. Next round: a 1 m detail view of each furniture face | `SM_Door_Iron_*_close`, `SM_Device_*_close` |

### Rulings on the level data problems

| Problem | Owner | Ruling |
| --- | --- | --- |
| Leaf body enters the hinge reveal from 52.5 deg, up to 5.2 / 5.7 mm, and the wall by 4.7 / 5.2 mm at 90 deg | Level (`JewellerBuilder` hinge roots) | Not the art's: with the axis at mid-thickness 20 mm from the jamb, a 50 mm leaf must cut 5 mm into the reveal at 90 deg whatever the model. Move every hinge root 10 mm into the opening (axis 30 mm from the jamb, latch gap 10 mm), then the art refits the frames. Do not cap the opening angle below 90 (corridor passage) |
| Leaves open one way against their stops; the level swings both ways (`Door.swingAway = true`) | Gameplay / level | Not the art's: the stops are ART_BIBLE 5.4 and GDD 14.9 #8. Set `swingAway = false` on stopped doors with the direction of the door schedule; check guard and police door handling with the fixed direction |
| Maglock and contact boxes placed where real devices cannot work | Level (`SecurityPass` MaglockTable, ZoneTable; `LightingPass` keypad LED) | Move the boxes to the art positions (secure side; keypad LED inside the bezel). The maglock intel read from the workshop stays honest only with the approach-face tells in the change list; keeping its read volume on the workshop side is a gameplay call |
| Back door is a fire exit that opens inward | none | Keep. A staff-only exit used by a few people may open inward, the thumb turn meets GDD 13.4 (usable by hand from inside), and an inward alley door keeps its pivots inside. No ticket |
| Found in review: the staff room door and the back door sweep the same corridor floor (arcs 5 and 7 in `door_schedule`); with the back door open the staff room door hits it | Level | Level ticket: hang the staff room door into the staff room (move the kitchen counter clear, the reverse swing check hits it at 90 deg) or move its hinge to the north end |
| Found in review: GDD 13.3 puts the keypad on the west wall (3.6, 1.4, 13.8); `SecurityPass.KeypadCentre` and the model are east of the door (5.08, 1.4, 13.88) | Design doc | GDD ticket to state the built position; the art follows the builder |

### Could not judge

| Item | Why |
| --- | --- |
| FBX import, axes, slot mapping, colliders on render-only parts | Untested by the builder |
| Final look of `M_Steel_Painted_Worn` | The material does not exist in Unity yet; the review mask is the reference |
| Night read under the game key | Several set views are outside their 5.1 band (staff door night 0.13 against 0.04 to 0.08; corridor back door night 0.060; strong room day 0.015 and storage day 0.014 below the 0.02 floor); they are not reference stand points. The utility door is not readable in `set_storage_utility_door_day` |
| Ironmongery and device detail at 1 m | No usable detail views (batch point 8) |
| Swing clearance of the projecting furniture in the level | Needs the doors opened in Unity |

## Round 2 (26-11-2026)

Material: `Builds/art-review/Batch02_Doors/round2/` at `2ac8180` (all 158 JPGs, `metrics.json`), compared item by item
with round 1. Added requirement from the main session, judged on `compare_levels_BOH` scaled to 480 px wide: the
security levels must read apart at 2.5 m at a glance, as a thumbnail.

**Batch verdict: approve.** Every round 1 point is answered in the pictures. The four back-of-house levels read apart as
a thumbnail, card level 1 and 2 are told apart by the reader, the secure doors carry their alarm and maglock on the side
they are scouted from, and the back door reads one-sided from 2.5 m. The non-blocking points below go to the Unity
package and the lighting key, not to another art round.

### Thumbnail test (`compare_levels_BOH` at 480 px)

| Pair | Reads apart? | What carries it |
| --- | --- | --- |
| Passage / card level 1 | yes, weakest pair | vertical pull bar against lever, plus the WORKSHOP plate; the reader itself is 2 px at that size |
| Card level 1 / card level 2 | yes | dark steel against veneer; reader A against reader B on inspection |
| Card level 2 / secure | yes | veneer against galvanised plate, sign, guard and bolt caps |
| Passage / secure | yes | value alone (dark slab against light grey) |

The builder's own call that passage against level 1 is the weakest pair is right. It passes because the pull bar has no
lever: the lock difference is in the hardware, not only in the plate.

### Verdicts per model

| Model | Verdict | Main reason |
| --- | --- | --- |
| SM_Door_Leaf_Veneer_A | approve | Unchanged geometry; now also the office leaf |
| SM_Door_Leaf_Steel_A | approve | Blotches gone; chips on arrises read at 1 m (`detail_Card_BOH_L1_corridor_Door_Iron_Card_A`), leaf reads clean at 2.5 m (`SM_Door_Leaf_Steel_A_34`) |
| SM_Door_Leaf_Security_A | approve | Galvanised plates stepped 2 mm proud, `#5A5F66` edges: reads as a plated security door at a glance (`compare_levels_BOH`, `set_workshop_stockroom_door_day`) |
| SM_Door_Frame_Timber_A | approve | Unchanged |
| SM_Door_Frame_Steel_A | approve | Blotches gone (`SM_Door_Frame_Steel_A_34` against round 1) |
| SM_Door_Frame_Security_A | approve | Unchanged |
| SM_Door_Iron_Passage_A | approve | Unchanged; now front of house only (consultation) |
| SM_Door_Iron_Push_A (new) | approve | Pull bar on stand-offs one face, push plate the other, no latch: "nothing to lock" in the hardware (`detail_Passage_BOH_*_Door_Iron_Push_A`) |
| SM_Door_Iron_Card_A | approve | Unchanged |
| SM_Door_Iron_Secure_A | approve | Two 38 mm bolt caps and the latch-edge guard read from the workshop (`detail_Secure_workshop_Door_Iron_Secure_A_head`) |
| SM_Door_Iron_Exit_A | approve | Horizontal thumb-turn wing on its own rose, unlike the round keyhole escutcheon (`detail_Exit_corridor_Door_Iron_Exit_A`); alarm label outside (`door_Exit_alley_close`) |
| SM_Door_Reader_A | approve | Unchanged; level 1 |
| SM_Door_Reader_B (new) | approve | Square wall reader with a "2" label; told from A by shape (`detail_Card_BOH_corridor_Door_Reader_B`, `set_workshop_stockroom_door_day`) |
| SM_Door_Maglock_A | approve | Aluminium housing, end cap, cable bracket, label (`detail_Secure_stockroom_Door_Maglock_A`) |
| SM_Door_Contact_A | approve | Unchanged |
| SM_Device_BreakGlass_A | approve | 0 degenerate faces (`metrics.json`) |
| SM_Device_Keypad_Alarm_A | approve | Unchanged |
| SM_Door_Sign_StaffOnly_A | approve | 6.4 mm, footprint match, round letters |
| SM_Door_Sign_Secure_A (new) | approve | 420 x 160 accepted: 20 mm capitals need the width; legible at 2.5 m (`door_Secure_workshop_close`) |
| SM_Door_Sign_FireDoor_A (new) | approve | Both faces of stair and utility doors (`detail_Passage_BOH_Fire_*_Sign_FireDoor_A`, `set_storage_utility_door_day`) |
| SM_Door_Sign_Workshop_A (new) | approve | Same sign system |
| SM_Door_Sign_Private_A (new) | approve | Same sign system |

### Verdicts per door type

| Type (door) | Verdict | Reads on both faces |
| --- | --- | --- |
| Passage_FOH (consultation) | approve | levers, no cylinder, no reader |
| Card_FOH (staff, L1) | approve | lever, cylinder, reader A both faces, Staff Only |
| Card_BOH (office, L2) | approve | veneer, lever, cylinder, reader B both faces, PRIVATE |
| Card_BOH_L1 (workshop) | approve | steel, lever, cylinder, reader A both faces, WORKSHOP / STAFF ONLY |
| Passage_BOH (staff room) | approve | pull bar corridor side, push plate staff room side |
| Passage_BOH_Fire (stair; utility shares it) | approve | push / pull plus fire-door disc both faces |
| Secure (stockroom; strong room shares it) | approve | workshop face: galvanised, sign, guard, bolt caps, reader B; secure face: maglock, contact, break-glass, reader B |
| Exit (back door) | approve | alley: pull bar, cylinder, alarm label; corridor: lever, thumb turn, keypad beside |

### Round 1 points against round 2

| Item | Round 1 point | Round 2 |
| --- | --- | --- |
| Card level | 1 reader B | Answered |
| | 2 A and B side by side | Answered in `door_schedule` and `set_workshop_stockroom_door_day`; `set_workshop_readers_day` crops reader B off the right edge |
| Secure | 1 sign | Answered, 420 x 160 accepted |
| | 2 latch-edge guard | Answered |
| | 3 visible sheeting | Answered differently (galvanised plates); accepted, it reads more strongly than a painted step |
| | 4 bolt caps | Answered |
| | 5 lighter steel (optional) | Answered (`Steel_Painted_Secure` `#5A5F66` edges) |
| Maglock | 1 metal housing; 2 caps, cable, label | Answered |
| Exit | 1 thumb turn; 2 alarm label | Answered |
| Worn paint | 1 wear where use makes it; 2 albedo | Answered: blotches gone, chips at 1 m. Subtle at 2.5 m, as the builder says; accepted, the "a little shabby" read of pillar 4 is for walls, floors and props too |
| Fire doors | 1 fire-door signs | Answered |
| Break-glass | 1 degenerate faces | Answered |
| Staff Only sign | 1 footprint; 2 letter curves | Answered |
| Batch point 8 | 1 m detail views | Answered (37 views) |

### Builder's deviations

| Deviation | Decision | Why |
| --- | --- | --- |
| Never-locking BOH doors get push plate and pull bar (`SM_Door_Iron_Push_A`), no latch | Accepted | Real commercial back-of-house hardware on self-closing doors, and it puts "no lock" in the hardware, which is what makes the passage / level 1 pair pass the thumbnail test. A non-latching fire door on a closer is acceptable |
| Office (L2) on the veneer leaf and hardwood frame | Accepted | A manager's office with the better door is believable and gives level 2 a thumbnail read. Veneer no longer means "front of house only"; the level code is the reader, the finish is the at-a-glance cue |
| `Galvanised` plates, `Steel_Painted_Secure` `#5A5F66` | Accepted | Existing class; `#5A5F66` is the top of ART_BIBLE 3.2 painted steel |
| `Sign_Blue` `#1F4E8C` | Accepted | Luma about 71, inside 40 to 235. Add it with the plastic classes to ART_BIBLE 4 (round 1 batch point 5, doc ticket) |
| `set_staff_door_showroom` out of band (day 0.416, night 0.105) | Not an art point | Batch 01 showroom lights; lighting key ticket |
| Approved models re-exported | Accepted | Geometry code unchanged; renders match round 1 |
| Level tickets untouched | Accepted | Not the art's; `integration` lists the model consequences correctly. With the 2 mm plates the secure leaf's half thickness is 27 mm against the planned 30 mm axis offset: still clears |

### Remaining points (non-blocking; for the Unity package, lighting or a later pass)

| # | Point | Seen in |
| --- | --- | --- |
| 1 | The review veneer reads as a wavy ripple at 1 m (carried from batch 01); check `M_Prop` in Unity at the same distance | `detail_Card_BOH_office_Door_Reader_B`, `detail_Passage_FOH_*` |
| 2 | Reader A next to a dark steel frame merges into it at a distance; a standby LED on both readers (lighting package) would strengthen the card read, by night most of all | `set_corridor_south_day`, `compare_levels_BOH` |
| 3 | Lettering is geometry: Sign_Secure 2764 tris, FireDoor disc 1256, Iron_Exit 2704. Inside the 3 k prop budget; if view budgets tighten, move text to a texture in Unity | `metrics.json` |
| 4 | In the 0.02 to 0.05 rooms the secure leaves still read near black (lighting, not material) | `set_stockroom_strong_room_door_day`, `set_strong_room_secure_face_day` |
| 5 | Secure frame stays `Steel_Painted` `#4A4F55` against `#5A5F66` leaf edges; visible only at 1 m | `detail_Secure_stockroom_Door_Maglock_A` |

### Could not judge

| Item | Why |
| --- | --- |
| FBX import, axes, slot mapping, colliders on render-only parts | Still untested by the builder |
| Final look of `M_Steel_Painted_Worn`, `Steel_Painted_Secure`, `Sign_Blue` in Unity | Materials do not exist yet |
| Swing clearance of the projecting furniture and the 54 mm plated leaf in the level | Needs the doors opened in Unity after the hinge ticket |
| Night read under the game key in the showroom | `set_staff_door_showroom_night` is out of band (0.105) |
