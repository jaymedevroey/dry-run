# BatchW1_Firearms: art review

Reviewer: separate agent, against `docs/ART_BIBLE.md` (9.1 and the "Outside" columns void), `docs/ART_PIPELINE.md`, the
standard set in `Batch01_ShowroomFitout.md` and `Batch02_Doors.md`, GDD 15.2, 15.5, 15.12, 15.13, 15.15 and
`docs/briefs/M7-art-batches.md` (row W1 and its acceptance table) from `origin/feature/M7-weapons-design`. Material:
`Builds/art-review/BatchW1_Firearms/round1/` at `c2ee99f` (all 48 JPGs, `metrics.json`, `build.log`). Image names below
are that folder's JPGs; pixel measurements are taken against each image's 100 mm bar.

## Round 1 (26-11-2026)

**Batch verdict: rework.** The numbers are clean where the brief checks them (every checked length, height and barrel
within 3 %, every weapon under 8 k triangles, separate parts on plausible pivots with travel, generic markings only),
and the club hammer is credible. The firearms are not: seen from the side they are blockouts of the right size (flat
boxes, wire-thin trigger guards, grips stuck on as separate slabs), the shotgun's open action is a black void, two of
the three aimed sight pictures are wrong, the shotgun's light mount sits inside the pump, and the set looks like a
clean catalogue, not a crew's worn guns. Two of the nine GDD 15.2 weapons are missing, and GDD 15.15 needs them on L1.

### Verdicts

| Model | Verdict | Main reason |
| --- | --- | --- |
| SM_Weapon_Pistol_A | rework | Right size and parts, wrong silhouette: flat frame bar with no tang or backstrap, grip a separate slab with a ledge, wire guard, rail as four hanging blocks; the front post is hidden in the aimed view (`_right`, `_action_open`, `_fp_aim`) |
| SM_Weapon_Replica_A | rework | Not a PPK/S-class shape: square box slide, guard not joined to the frame, thumb rest a flat box on the grip (`_right`, `_left`, `_34`) |
| SM_Weapon_Revolver_A | rework | Weakest firearm: rectangular box frame, flat 25 mm plank for a hammer spur, oversized lump grip, ejector rod with no lug; 3 degenerate faces, 31 open and 181 non-manifold edges (`_right`, `_34`, `metrics.json`) |
| SM_Weapon_Shotgun_A | rework | Empty black port with the action open, light mount inside the pump, nothing to aim with, sharp box receiver, slab stock (`_action_open`, `_fp_aim`, `_34`) |
| SM_Weapon_PepperSpray_A | rework | No nozzle: the player cannot tell which way it sprays; blank label band reads as a drinks flask (`_action_open`, `_34`) |
| SM_Weapon_CEW_A | rework | Guard not joined to the body, no laser or light window or arc electrodes in any view, featureless back in first person (`_left`, `_34`, `_fp_aim`) |
| SM_Weapon_ClubHammer_A | approve | Credible 1.25 kg club hammer: chamfered head, ground faces, weight mark, fibreglass shaft with rubber grip, 118 x 40 x 275 mm (`_34`, `_right`). Non-blocking points below |

### Change lists (most important first)

**SM_Weapon_Pistol_A** (6558 tris, 7612 threaded)

| # | Change |
| --- | --- |
| 1 | Frame and grip as one outline: backstrap rising into a tang that projects about 8 mm behind the slide (now a flat shelf at the frame rear, `_right` left end), front strap curving into the guard with the undercut, rear grip corners rounded (radius 8 mm or more); remove the textured ledge where the grip block meets the frame (`_action_open`, top of the grip) |
| 2 | Sight picture: front post top level with the top of the rear blades (equal height), the front dot sitting inside the white U; `Aim_Eye` on that line, not on the notch floor. In `_fp_aim` the notch shows no front post at all |
| 3 | Trigger guard in polymer section, at least 6 x 5 mm, squared front, joined to the frame and the grip (now a 3.5 mm wire, `_right`) |
| 4 | Accessory rail cut into the dust cover (side grooves and one cross slot, 21.2 mm over the flanks), not four blocks hanging below it (`_right` x 1155 to 1340) |
| 5 | Magazine release: flat button about 10 x 7 mm standing 1.5 mm proud, not a cube (`_left`); add the takedown lever above the trigger, both sides |
| 6 | Slide: front taper and chamfered top edges as the class has; keep serrations and port |
| 7 | Triangles: the recoil spring (1496 tris) is inside the slide in every assembled view; cut it to 400 or fewer and spend the budget on items 1, 3 and 6. Fix the 8 non-manifold edges on the magazine |

**SM_Weapon_Replica_A** (7460 tris)

| # | Change |
| --- | --- |
| 1 | PPK/S-class slide: round top across the width (radius about 8 mm on the 22.5 mm slide), nose tapered on the lower front edge; now a square box with a flat top (`_right`, `_34`) |
| 2 | Trigger guard part of the frame, at least 5 mm section, joined at both ends; now the rear end is a free hook in front of the grip (`_left` x 1090, `_right` x 825) |
| 3 | Thumb rest as a moulded lip along the top of the left grip panel, not a flat box glued on (`_left`); re-check width against 25 mm afterwards (now 26.9 mm, +7.6 %) |
| 4 | Grip panels wrapping a visible metal backstrap from the hammer down to the magazine floor plate, as the class has |
| 5 | Make the blocked barrel read from the front: the insert and cross pin visible at the muzzle (`_34` shows an open bore) |
| 6 | Mesh: 2 open edges and 134 non-manifold edges (frame 66, slide 57, magazine 10, barrel 1) to 0, or name each justified case in `metrics.json`. Recoil spring 1736 tris is hidden: cut to 400 or fewer |

**SM_Weapon_Revolver_A** (7245 tris)

| # | Change |
| --- | --- |
| 1 | Rebuild the frame as a small-frame revolver, not a rectangular window: rounded top strap flowing into the hammer, slim rounded front post (now a 14.5 mm square block, `_right` x 1135 to 1215), round recoil shield, frame cut round the cylinder below |
| 2 | Hammer spur about 15 mm, curved down over the grip, its top at most 3 mm above the strap; now a flat serrated plank about 25 mm long (`_right`, `_34`) |
| 3 | Grip: round-butt boot grip about 45 to 48 mm deep at the base (now 56 mm) and about 70 mm tall, wrapping the grip frame up to the hammer so the dark frame triangle above it (`_right` x 775 to 880) disappears; even finger grooves, not a lump (`_34`) |
| 4 | Barrel underlug: the ejector rod head locks into a lug under the barrel; now the rod head floats (`_right` x 1260 to 1300) |
| 5 | Sight picture: front blade top level with the top-strap groove edges; in `_fp_aim` the blade stands above the strap |
| 6 | Crane: the arm from the cylinder to the frame must read in `_action_open` (now the cylinder looks free of the frame); keep the 80 deg swing to the left and the 72 deg index |
| 7 | Mesh: 3 degenerate faces (crane 1, cylinder 2) to 0 (ART_PIPELINE 2); 31 open and 181 non-manifold edges on the frame to 0 or justified one by one |
| 8 | Close the cylinder-to-shield gap so the rims show as a line, not a 3 mm brass band (`_right`) |

**SM_Weapon_Shotgun_A** (5772 tris, 6232 full)

| # | Change |
| --- | --- |
| 1 | Open action: carrier (elevator) with a shell on it, the barrel's chamber end and extension at the front of the port, the bolt face with extractor at the rear. The port in `_action_open` is pure #000000 |
| 2 | `Mount_TubeClamp` collides: the pump runs from z 0.127 to 0.291 at rest (`_right`, measured on the bar) and the clamp seat is at 0.27, inside it. Shorten the fore-end to about 135 mm (front at about 0.262) and put the seat at about 0.281 for a clamp no wider than 18 mm; or move the seat to a barrel-and-tube clamp ahead of the pump. Report clearance with the pump forward and back |
| 3 | Something to aim with: a 3.5 mm bead refitted 8 mm behind the cut muzzle (or a sight groove on the receiver top), `Aim_Eye` set so the bead sits on the receiver's rear edge. `_fp_aim` shows only the white receiver top, no barrel |
| 4 | Receiver: rounded top edges (radius 5 mm or more), the rear tapering into the wrist, the loading port and shell latch underneath, a trigger plate with depth; guard with 16 or more segments (now 10 facets, `_action_open`) |
| 5 | Sawn stock: a rasped pistol grip with a rounded section and an angled, tool-marked cut face; now a flat-sided slab (`_right`, `_34`) |
| 6 | Full option: add a full-length magazine tube with the 51 cm barrel (a cut tube under a full barrel is not the factory gun) and a second clamp seat for that build |
| 7 | Mesh: 12 open edges on the barrel to 0 or justified |
| 8 | Wear (batch point 2): bright saw cut and file marks at the muzzle are right; extend to receiver edges and the walnut |

**SM_Weapon_PepperSpray_A** (1240 tris)

| # | Change |
| --- | --- |
| 1 | Actuator with a stream nozzle on its forward face (about 2 mm orifice in a raised spout) and a ridged thumb pad; now a flat disc with a square recess and no orifice (`_action_open`). The direction must read in `_fp_hip` |
| 2 | Printed generic label instead of a blank band: "PEPPER SPRAY", "OC", "STREAM", "50 ml", a hazard pictogram, one red band; no brand. Now it reads as a drinks flask (`_34`) |
| 3 | Flip-top safety shaped as a hinged shroud over the actuator, not a flat plate (`_right`) |

**SM_Weapon_CEW_A** (1416 tris)

| # | Change |
| --- | --- |
| 1 | Trigger guard joined to the body at both ends, at least 6 mm section; now a gap at the front top (`_left` x 940) |
| 2 | Front: the laser and light window (`metrics.json` lists a `Glass_Laminated` slot; it is in no image) and the two arc electrodes beside the cartridge bay |
| 3 | Battery pack in the grip base as a separate part with its release, as the class has |
| 4 | Back face built for first person: rear sight or sight rail, the safety switch readable from behind; `_fp_aim` shows a plain grey rectangle |
| 5 | Body: break the flat sides with the moulded steps and panel lines of the class (`_right`) |

### Batch-level points

| # | Point | Seen in |
| --- | --- | --- |
| 1 | Detail density: every firearm reads as a blockout of the right size. Flat sides with no section radius, constant-section wire guards (pistol, replica, revolver, CEW, shotgun), grips as separate slabs. These are hero props seen at 0.4 m for hours; the standard is batch 2's 1 m detail views, not a silhouette at 2.5 m | all `_right`, `_34` |
| 2 | Tone: everything is factory clean, a catalogue. A Benelux crew's guns are worn: holster wear to bare steel on slide edges, muzzle and cylinder front; scuffed polymer at the grip; scratched walnut; raw saw and rasp marks. Use an edge-wear mask as `Steel_Painted_Worn` does, smoothness and albedo inside the class. A generic serial field (not a real maker format) on the firearms fits GDD 15.12 | `contact_sheet`, `loadout_bench` |
| 3 | First-person framing: at 75 deg and 400 mm the aimed handguns are 45 to 60 px wide in 1920 (`*_fp_aim`): nothing about the sight picture can be judged at that size. Add `<model>_fp_aim_detail` (same eye, 20 deg vertical field) and keep `_fp_aim`. Separately, for design (GDD 15.13, not the art's): at this framing the player sees a speck; a viewmodel field of view or eye distance must be decided before the viewmodel code |
| 4 | First-person lighting: the floor glow lights black rubber and polymer near white (revolver grip #A3A3A3 in `_action_open`; grips in every `_fp_hip`), so the fp views misstate the materials. Light them as a room, not a cyclorama floor |
| 5 | Triangle spending: hidden parts take budget the silhouette needs (pistol spring 1496, replica spring 1736); pump 2756 is acceptable | `metrics.json` |
| 6 | Bench shot: the weapons sit in one row at the far edge and the pepper spray stands off the mat (`loadout_bench`). Lay them out across the mat (shotgun along the back, handguns in the middle row, less-lethals and hammer in front, 40 mm apart), mat filling at least 60 % of the frame width |
| 7 | Club hammer has no first-person views; add `_fp_hip` (held for a strike) next round |
| 8 | Self-check: the builder did not look at every final image (ART_PIPELINE 4 step 2). Round 2 must state that it did |
| 9 | Numbers hold: every brief dimension within 3 % (pistol length +0.11 %, height +0.55 %, barrel 0; replica 0, +1.1, 0; revolver -1.5, +0.93, 0; shotgun -0.62, full length and barrel 0; CEW 0, -1.23; spray -2.0; hammer 0, -1.79). Widths are outside the brief's three (pistol -4.7 %, replica +7.6 %): non-blocking, re-check the replica after item 3. All under 8 k (max 7612 with the threaded barrel). Pivots and travel are on the real axes and plausible: slide 41 mm held at 38, barrel tilt 1.46 deg, crane 80 deg left, cylinder 72 deg, ejector 12.7 mm, pump and bolt 95 mm, magazines along the grip axis (22 and 12 deg) | `metrics.json` |
| 10 | Branding: markings are generic only (9x19, 9 mm P.A.K., 12 GA, 1250 g, OC, CAUTION); no maker marks or logos in any image | `build.py`, all views |

### Mounts against GDD 15.5

| Weapon | GDD 15.5 needs | Built | Ruling |
| --- | --- | --- | --- |
| Pistol | muzzle (threaded only), optic plate, under rail, magazine | `Mount_Muzzle` on `Barrel_Threaded`, `Mount_Optic` on the slide pocket floor, `Mount_UnderRail`, `Mount_Magazine` | Present and placed where the real parts seat; the rail geometry under it must change (pistol item 4) |
| Replica | converted barrel, magazine | `Mount_Barrel`, `Mount_Magazine` | Correct |
| Revolver | speedloader | `Mount_Magazine` on the cylinder rear face (moves with the crane) | Correct |
| Shotgun | side-saddle, stock, barrel, light by clamp | `Mount_Magazine` (left receiver wall), `Mount_Stock`, `Mount_Barrel`, `Mount_TubeClamp` | Side-saddle on the left (port side right) is correct; `Mount_TubeClamp` misplaced (shotgun item 2) |
| CEW, spray, hammer | none | CEW `Mount_Magazine` for the cartridge | Correct |

### Rulings on the builder's open points

| Point | Ruling |
| --- | --- |
| `Polymer_Black` `#1F2124` (luma 33) against the 40 floor | The art bible wins: `#2E3033` (luma about 48, the existing `Plastic_Dark` value, which is where black moulded plastic sits) for `Polymer_Black` and `Polymer_Black_Textured`. Doc ticket for the integrator: change the brief's value. `Rubber_Black` `#2A2A2A` (luma 42) passes |
| `Polymer_Black_Textured` | Accepted: a variant with the grip normal, as `Steel_Painted_Worn` is to `Steel_Painted` |
| `Wood_Walnut_Oiled` `#5C3D28` | Accepted: gun walnut is not counter veneer; inside 40 to 235; renders as dark walnut (`#52382A` on the stock in `_right`) |
| `Steel_Bare` `#9A9DA1`, metallic | Accepted: cut faces, crowns, ground hammer faces need it |
| All W1 classes in the docs | Doc ticket (art lead): add `Steel_Blued`, `Polymer_Black`, `Polymer_Black_Textured`, `Brass_Cartridge`, `Rubber_Black`, `Wood_Walnut_Oiled`, `Steel_Bare` to ART_BIBLE 4 and ART_PIPELINE 3 |
| `Mount_Barrel`, `Mount_Stock`, `Mount_TubeClamp` | Names accepted (GDD 15.5 has barrel and stock swaps and a clamped light); the clamp position is not (shotgun item 2) |
| Shotgun 3 + 1 against GDD 15.2's 4 + 1 | The model is right: a flush tube on a 300 mm barrel holds three 70 mm shells. Keep the geometry. Design ticket: GDD 15.2 and `WeaponRules` to 3 + 1 for the sawn-off, 4 + 1 with the full option once it carries the full tube (shotgun item 6) |
| Empty dark port on the shotgun | Rework (shotgun item 1) |
| Bench crowding | Rework (batch point 6) |
| Revolver 31 open edges and 3 degenerate faces; replica 2; shotgun 12 | Degenerate faces must be 0 (ART_PIPELINE 2). Open and non-manifold edges to 0 or justified per case in `metrics.json` |
| Builder did not look at every image | Not acceptable for round 2 (batch point 8) |
| Nothing imported into Unity | As batches 1 and 2: not blocking for the art round; listed under could not judge |
| Reference figures from memory | Consistent with my own knowledge of each class (Glock 19, PPK/S, Model 36, 870, X26), not checked against a published source either. One correction: the shotgun's 612 mm is not a TAC-14 figure (that class has a 356 mm barrel); state it as derived from the full 870 figures |
| SMG and rifle left for round 2 | Not acceptable as scope: GDD 15.15 makes every 15.2 weapon buyable, fitted, carried and fired on L1 (the SMG at 3,500 and the rifle at 2,500 fit the 4,000 budget); that no L1 NPC carries them does not matter. Reviewing seven first is fine; round 2 must bring both, and the batch cannot be approved without them. Risk: they get one review round before the two-rework limit |

### Non-blocking points

| # | Point | Seen in |
| --- | --- | --- |
| 1 | Club hammer: the rubber grip's top edge meets the shaft with a ragged notch | `SM_Weapon_ClubHammer_A_right` y 515 |
| 2 | Club hammer: as clean as the rest; light wear on the head and grip with batch point 2 | `SM_Weapon_ClubHammer_A_34` |
| 3 | CEW body black for a civil-market unit: accepted (police yellow stays a police cue) | `SM_Weapon_CEW_A_34` |
| 4 | Pistol open action reads: slide held back, barrel exposed, top round in the magazine; the chamber hood in the port is dark but present | `SM_Weapon_Pistol_A_action_open` |

### Could not judge

| Item | Why |
| --- | --- |
| Sight pictures in detail, and front sights of the replica and CEW | The aimed weapons are 45 to 60 px wide (batch point 3) |
| Materials in first person | Floor glow lights black parts near white (batch point 4) |
| Club hammer in first person | No fp views |
| Shotgun height | No reference figure in `metrics.json` |
| CEW laser and light window | Not in any image |
| FBX import, axes, slot mapping, mount transforms in Unity, W2 seating (0.5 mm rule) | Nothing imported; W2 does not exist yet |
| SMG and rifle | Not built |

## Round 3 (AI base test, pistol only) (27-11-2026)

Reviewer: separate agent; same sources as round 1, plus `Art/Blender/BatchW1_Firearms/AI_METHOD.md`. Material:
`Builds/art-review/BatchW1_Firearms/round3_ai/` at `d8b839c` (all 16 JPGs, `before_cleanup/` (5 PNGs), `metrics.json`,
`build.log`), the four maps in `Art/Export/BatchW1_Firearms/round3_ai/Textures/` opened as images and sampled per
pixel, and the round 2 pistol views for comparison. Pixel positions are in each image's 1920 x 1080 frame; side views
are measured against the 100 mm bar (4.9 px/mm in `_right` and `_left`).

**Verdict for SM_Weapon_Pistol_A: rework.** Side by side at one scale it reads more like a real, used pistol than the
scripted round 2 (tang and beavertail, a guard joined to the frame, checkered panels, a worn colour), so the test showed
what it was meant to show. It is not something to put in the player's hands. Where the player looks for hours it is
worse than round 2: the rear of the slide and the frame tang in the aimed view are still a melted, faceted, near-black
mass; the open action shows an empty port; and the maps break the material rules (about a third of the normal map
points into the surface, every texel is metal including the grip panels, light is painted into the base colour). The
clean-up took the dents out of the flats and replaced the melted sights, but left the melted front strap, bumps and
shards, and added a pasted flat plate and texture-only serrations that read worse than the AI's own.

### Against round 2 and against the clean-up

| Question | Ruling | Seen in |
| --- | --- | --- |
| Better than round 2 as a whole? | At product distance, yes: the outline (tang, beavertail, guard section, grip rake, undercut) and the worn colour are what round 1 asked for and round 2 never reached. In first person and with the action open, no: round 2's rear face is boxy but clean and its port shows the chamber and a round; round 3's rear is lumpy black and its port is empty | `compare_scripted_r2_vs_ai`; `round2/_fp_aim_detail` against `_fp_aim_detail`; `round2/_action_open` against `_action_open` |
| Dents gone? | From the geometry, mostly: the slide and frame flats are true (the wireframe shows flat panels), the sights and the magazine base are rebuilt. From the colour, no: the base colour still carries the AI's light and dark specks and streaks, so the front half of the slide still reads dented and scratched | `_right` x 1040 to 1380, y 180 to 280; `_34` slide top; `_action_open` x 960 to 1490 |
| Melted detail gone? | Only partly. Still there: front strap (ragged strip with a see-through slit), bumps and a nut-like screw above the right grip panel, saw-tooth front of the trigger guard, a wave along the lower front edge of the slide, shards on the dust cover top that show when the slide is back, faceted shading inside the guard, the slide rear face and the tang | `_right` x 700 to 750 y 560 to 720 and x 740 to 800 y 380 to 470; `_silhouette` x 580 to 625 y 730 to 840; `_right` x 1050 to 1080 y 400 to 500 and x 1180 to 1380 y 260 to 290; `_action_open_front` x 1250 to 1600 y 560 to 720 and x 800 to 1000 y 620 to 830; `_fp_aim_detail` y 600 to 1080 |
| New problems from the clean-up | Serrations now a flat barcode in the colour map with no relief, worse than the AI's cut serrations; a flat black plate pasted over the right frame where the levers were cut, with a visible step to the AI surface; the scripted front sight has a crossbar standing past both slide flanks; a hole through the frame at the slide junction | `before_after_cleanup` top row; `_right` x 690 to 1070 y 295 to 375; `_action_open_front` x 1040 to 1260 y 280 to 370; `_silhouette` x 620 to 640 y 275 to 290 |

### Rework list (most important first)

| # | Change | Seen in |
| --- | --- | --- |
| 1 | Normal map: about 38 % of the used texels encode a normal pointing into the surface (tangent z below 0; value 128, 128, 0 on the slide flanks, the frame flanks, the right grip panel island and the dust cover strip). Rebake with the cage and tangents of the exported mesh after the X mirror (flipped winding is the likely cause, not verified) and check it after a Unity import. Target: no texel with z below 0.3 outside cut edges | `T_Weapon_Pistol_A_N.png` (the yellow-green islands); these faces render dark and flat in `_left`, `_fp_aim` |
| 2 | Slide rear face, hammer and tang, the view the player holds for hours: rebuild by script as clean hard surface (flat rear face with a 0.5 mm chamfer, rear sight base, firing-pin plate, the hammer with a 1 mm edge break, the tang as one smooth radius of 8 mm or more), not decimated AI. With the colour of item 4 the rear face must read clearly above black in `_fp_aim_detail` | `_fp_aim_detail` x 770 to 1150, y 580 to 1080; `_fp_aim`; `_fp_hip` |
| 3 | Open action: the barrel hood and chamber fill the port with the slide back, the top round visible on the magazine lips; port walls in the steel class, not the blurred fill. Port length 28 to 32 mm (now about 18 to 22 mm measured on the bar; a 9 x 19 case is 19 mm long and must clear it) | `_action_open` x 780 to 960 y 390 to 560; `_action_open_front` x 600 to 700 y 180 to 320; `_right` x 912 to 998 |
| 4 | Material split: metallic 0 on the grip panels, polymer and rubber parts (now every texel of `_MS` red is about 0.97, background included); non-metal base colour inside sRGB 40 to 235 (frame median now 28); blued steel no darker than `Steel_Blued` `#2B2E33`. Remove the painted highlights and dark specks from the base colour (flatten to the class value, then add wear through an edge mask as `Steel_Painted_Worn` does) | `T_Weapon_Pistol_A_MS.png`, `_BC.png`; `metrics.json` `maps_final` |
| 5 | Front strap and grip: remove the melted strip and close the slit; front strap as one smooth surface; remove the bumps and the hex-nut ring above the right panel, one flush grip screw per side | `_right` x 700 to 800 y 380 to 720; `_34` x 740 to 830 y 580 to 720; `_silhouette` x 580 to 625 y 730 to 840; `_wireframe_34` x 740 to 820 y 560 to 700 |
| 6 | Controls for a right-handed shooter (the mesh is mirrored): slide stop and decocker or safety on the left; magazine release as a separate button about 10 x 7 mm, 1.5 mm proud, on the left behind the guard (round 1 pistol item 5); the right frame gets its own surface back instead of the flat plate; takedown lever on both sides. Slide stop and magazine release as separate parts with pivots, since the viewmodel reload uses them | `_right` x 690 to 1070 y 295 to 375; `_left` x 940 to 960 y 310 to 350 |
| 7 | Serrations cut in the geometry (8 to 10 grooves, 1 mm deep, 1.5 mm wide) on both sides of the slide rear, as the AI mesh had before the clean-up, not a colour-map barcode; remove the diagonal "//" remnants | `_left` x 1060 to 1230 y 190 to 280; `_right` x 620 to 830 y 200 to 280; `before_after_cleanup` |
| 8 | Front sight: remove the crossbar so the base stays inside the slide width. The sight picture itself is right: post level with the rear blades, dot inside the white U | `_action_open_front` x 1040 to 1260 y 280 to 370; `_action_open` x 1390 to 1480 y 480 to 610; `_fp_aim_detail` x 930 to 990 y 540 to 570 |
| 9 | Under rail rebuilt by script as a true accessory rail (side grooves and three cross slots, 21.2 mm over the flanks); the AI teeth are ragged and a W2 light cannot seat on them within 0.5 mm | `_right` x 1180 to 1380 y 360 to 380; `_silhouette` x 1260 to 1480 y 405 to 415 |
| 10 | Trigger guard: a squared front with 3 or 4 shallow grooves instead of the saw teeth; smooth inside (no faceted highlights) | `_right` x 1050 to 1080 y 400 to 500; `_action_open_front` x 800 to 1000 y 620 to 830 |
| 11 | Slide lower front edge as one straight edge with a 0.5 mm chamfer (no wave); dust cover front without the round cap, its top without shards | `_right` x 1180 to 1380 y 260 to 290; `_muzzle` x 790 to 1120 y 640 to 1000; `_action_open_front` x 1250 to 1600 y 560 to 720 |
| 12 | AO: hard 0 over whole flat islands (frame flank, right grip panel) and black-and-white speckle on every island. Rebake with more samples and a 3 to 4 mm distance, or drop AO on a part this size (ART_BIBLE 4 uses AO only on rough classes) | `T_Weapon_Pistol_A_AO.png` |
| 13 | UVs: about 45 % packing and hundreds of tiny islands. Unwrap by part and by flat (slide flanks, top, frame flanks, grip panels as single islands), 65 % packing or more, 8 px padding; the 15 % fill then goes too | `T_Weapon_Pistol_A_BC.png` |
| 14 | Triangles where they show: the grip carries a dense uniform mesh for checkering the normal map already gives, while the slide flats are long slivers and the guard, beavertail and muzzle ring are coarse. Move about 1,000 triangles from the grip to the guard section, the rear face of item 2 and the muzzle ring (16 or more segments) | `_wireframe`, `_wireframe_34`, `_muzzle` |
| 15 | Mesh: the 4 non-manifold edges on the magazine to 0 (round 1 already asked); remove the stray sliver above the frame rear | `metrics.json`; `_exploded` x 700 to 712 y 365 to 390 |
| 16 | Marking `No 26-0417`: keep it generic, but as a serial field the code can vary, not one fixed number on every pistol in the world (GDD 15.12) | `_34`, `_right` |

### Class and side rulings

| Point | Ruling |
| --- | --- |
| Hammer-fired DA/SA service pistol against GDD 15.2's compact pistol | Acceptable in the fiction and fixable on paper, not a reason to reject. GDD 15.2 and the W1 brief say "compact pistol 9 x 19" with an optics plate, under rail and 15-round magazine; they do not say striker-fired, and a hammer-fired compact is as common on that market. Not acceptable is a model and a reference that disagree: `metrics.json` still names a Glock 19 while the model is a full-size service shape squashed to 185 x 128 mm (z squash 0.952 below the dust cover). Pick a hammer-fired compact as the reference and re-check the 3 % figures against it, or regenerate. Nothing in 15.2 or `WeaponRules` changes; the hammer gives the viewmodel a visible cocked state |
| Mirrored mesh, controls on the wrong side | Fixable, not a reason to reject: after the mirror the ejection port is right, and every control the shooter works is scripted now, so it can be built on the correct side (item 6). In `_fp_hip` the player sees the left side, so the wrong side shows in play |

### Surface and the material contract

| Point | Ruling |
| --- | --- |
| Painted-in highlights | Against the albedo rule: a base colour carries no light (item 4) |
| Flat fill, 15 % of texels | Shows as blurred grey on cut faces, the port walls among them (`_action_open_front`). Items 3 and 13 |
| AO speckle | Not "some islands": every island, and whole flat faces at 0 (item 12) |
| Normal map | Fails (item 1): the one map that has to be right on a baked weapon |
| Texel density 6,500 px/m | Enough. ART_BIBLE 7 has no first-person row; doc ticket (art lead): add "first-person weapons: 2,048 px/m or more, one 2048 sheet per weapon". At 65 % packing this weapon reaches about 8,500 px/m |
| `Baked_Weapon_Pistol_A` in the contract | Allowed for first-person weapons only, as a new class row in ART_PIPELINE 3, on these terms: slot `Baked_Weapon_<Name>`, Unity material `M_Weapon_<Name>` (one per weapon, SRP-batcher compatible, no property blocks); maps `T_Weapon_<Name>_BC`, `_N`, `_MS`, `_AO` at 2048; BC carries no lighting and keeps non-metals inside 40 to 235; metallic 0 on every non-metal; the normal map checked after import; the class slots (`Steel_Blued`, `Polymer_Black`, ...) stay for parts that need no bake. Not for architecture or props, where the tiling contract stands |
| Wear | Direction right (used, not new); execution not: it is the AI's painted noise, not edge wear, and the rubbed slide rear reads as texture rather than a worn edge |

### Mounts against GDD 15.5, hands and eye

| Item | Built | Ruling |
| --- | --- | --- |
| Muzzle (threaded only) | `Mount_Muzzle` on `Barrel_Threaded`, front face of the ring, thread 12 mm ahead | Correct |
| Optic plate | `Mount_Optic` on the pocket floor, 37.6 x 17.8 x 2 mm, screw holes at -35 and -9.5 mm | Correct; 2 mm is shallow for a plate cut, acceptable |
| Under rail | `Mount_UnderRail`, centre of the slotted length, up pointing down | Position right, geometry not (item 9) |
| Magazine 15, 24 | `Mount_Magazine` at the well mouth on the 20 deg grip axis | Correct |
| `Grip_R`, `Grip_L`, `Aim_Eye` | Palm centre on the grip axis; support hand left; eye on the sight line 400 mm behind the rear sight | Correct, but the fp views were rendered from 240 mm (`camera_eye_unity` z -0.288 against `Aim_Eye` z -0.448) at 54 deg: render from `Aim_Eye` next round, so the review shows what the code will show |

### Numbers

| Check | Value | Ruling |
| --- | --- | --- |
| Length, height, barrel (3 % rule) | 185.0 (0.0 %), 128.0 (0.0 %), 103.0 mm (+0.98 %) | Pass against the stated reference, which is the wrong class (class ruling) |
| Width | 32.0 mm (-5.9 % against 34) | Non-blocking, as in round 1; re-check against the new reference |
| Triangles | LOD0 7,600; threaded 7,996 (budget 8,000) | Pass, spent badly (item 14) |
| LODs | 3,798 and 1,894 (50 % and 25 %) | Pass |
| LOD naming | `<Part>` with children `<Part>_LOD1`, `_LOD2` | Accepted for moving parts with an integration note: Unity builds LOD groups on import only for `_LOD0`, `_LOD1` siblings, so the Unity package must build them by code; the viewmodel always uses LOD0. Doc ticket: write the convention into ART_PIPELINE 2 |
| Open edges, degenerate faces | 0, 0 | Pass |
| Non-manifold edges | 4 (magazine) | Fail (item 15) |
| See-through holes in the solid | 2 (frame rear at the slide, front strap) | Fail (item 5) |
| Material slots | `Baked_Weapon_Pistol_A` unknown to the contract | Allowed on the terms above |
| Motion | Slide 41 mm (held at 38), hammer 72 deg, trigger 12 deg, barrel tilt 1.56 deg, magazine 105 mm along the grip axis | Pass: real axes, plausible travel |
| Source and rebuild | Source GLB `Builds/higgsfield/pistol_tripo.glb` not in git | Fail against ART_PIPELINE 1: the model cannot be rebuilt from the repository. It is also outside the 26-11-2026 decision (every model from a script in this repository, no downloaded assets, free or paid); a paid generator needs Jayme's explicit change of that decision and a record of the generator's licence terms |

### Could not judge

| Item | Why |
| --- | --- |
| Unity import: axes, LOD children, slot mapping, the normal map under Unity's tangents, how the inverted texels look in URP | Nothing imported |
| The aimed view from the real eye point | fp views rendered from 240 mm, not from `Aim_Eye` (400 mm) |
| Reference figures | From memory, and for a different class than the model |
| W2 seating (0.5 mm) | W2 does not exist; the rail as built would fail it |
| Whether a better prompt gives the right class and port side | Not tried in this test |
| The generator's licence terms | Not in the repository |

### Method ruling for the nine weapons

Plainly: none of the automated ways tried so far reaches the standard of a first-person hero weapon. Scripting gave
clean blockouts (rounds 1 and 2); the AI base gives a believable outline and colour, but a mesh, UVs and maps that have
to be rebuilt exactly where the player looks, at the same 1.5 to 2 hours per weapon plus a paid generation, and it
cannot be rebuilt from the repository. Its real gain is the outline and the grip, which a scripted builder can take as
a traced reference without importing the mesh. For the firearms the player holds for hours, the standard is a
hard-surface weapon made by a person (high poly, low poly, bake, hand texture). Until then the automated route should
aim for a clean, honest scripted model with a proper high-to-low bake, labelled placeholder (pillar 5).

| Weapon | Build | Why |
| --- | --- | --- |
| Compact pistol | Hand modelling by a person; meanwhile scripted with a high-to-low bake, outline traced from the AI side view, no AI mesh | The most-seen weapon; this test shows the AI mesh fails at the rear face, the action and the maps |
| Replica blank pistol | Script only, with a bake | Small, smooth, machined slide; the AI fails worst on machined parts; seen less than the pistol |
| Snub revolver | Hand modelling by a person; meanwhile script only | Cylinder, crane, barrel and ejector are turned parts: script's strength, the AI's weakness (builder's own table) |
| Sawn-off pump shotgun | Hybrid: scripted metal (barrel, tube, receiver, pump travel, bead), AI shell for the walnut stock and pump only, retextured with no painted light; a person for the first-person finish | Wood is organic, where the AI helps; a cut and rasped stock is irregular by nature |
| Compact SMG | Hand modelling by a person; meanwhile script only | Many small controls, rails, a folding stock: everything the AI melts |
| Folding-stock rifle | Hybrid: scripted stamped receiver, dust cover, rails, barrels and stock hinge; AI shell for the handguard and grip furniture at most | Stamped flats and rails are scripted geometry; the furniture is the only organic part |
| Pepper spray | Script only | A cylinder, actuator and label; nothing for an AI to add |
| CEW | Script only | Panel-flat moulded body, cartridge bay, electrodes, window: small exact features |
| Club hammer | Script only (approved in round 1) | Done |

Cost, for Jayme's decision: either automated route costs about 1.5 to 2 hours of agent time per weapon (builder's
figure); a person modelling a first-person weapon to this standard takes days per weapon, not hours (reviewer's
estimate, not measured here). Hand modelling, like the AI route, needs Jayme to change the 26-11-2026 "every model from
a script" decision.

## Round 4 (scripted copy of the real weapon, pistol only) (28-11-2026)

Reviewer: separate agent; same sources as rounds 1 and 3, plus Jayme's decision of 27-11-2026 (Blender, by script,
copying the real weapon; no AI meshes, no downloaded models), `Art/Blender/BatchW1_Firearms/METHOD.md`, GDD 15.2 and
15.13 and the W1 row of `docs/briefs/M7-art-batches.md` (both from `origin/feature/M7-weapons-design`). Material:
`Builds/art-review/BatchW1_Firearms/round4/` at `f1c6b85` (all 28 images and `views.json`), the export and
`metrics.json` in `Art/Export/BatchW1_Firearms/round4/`, and the five maps opened and sampled per texel. Every image
was looked at; crops were made outside the repository. The reference is the G19 Gen5 MOS table on eu.glock.com
(re-read for this review: length 185, slide 174, width 34, slide width 25.5, height 128, sight radius 157 polymer,
trigger distance 70, barrel 102 mm; every figure matches `metrics.json`) and photographs of Gen5 pistols on Wikimedia
Commons, looked at in a browser and not saved. Pixel positions are in each image's 1920 x 1080 frame.

**Verdict for SM_Weapon_Pistol_A: rework, one last round, short list.** This is the first round that is the right
pistol: at hip and aim distance it reads as a G19 Gen5 MOS, the numbers are true to the maker's table, the bake is
clean (0 inward texels, checked again here: no texel with z below 0 in the saved map), serrations are cut, the sight
picture is right and the open action finally shows a round. What keeps it from approval is not the method but four
things a weapon artist would not ship: the slide and barrel were lightened and tinted blue to fix a review-room
problem, so the gun no longer has the class's near-black finish; the grip and frame are straight lofts with none of
the moulded curves the player's eye runs along in the hip view; the muzzle crown and guide-rod hole read chipped and
faceted in the close views a reload or inspect shows; and no first-person view was rendered at a framing the game can
use. All four are fixable inside the method in one round.

### Where it holds

| View | Distance on screen | Holds? | Why |
| --- | --- | --- | --- |
| In the hand at the hip (`fp_hip`) | 75 deg, eye 0.40 m | Shape yes, readability no | Right outline and controls, but the pistol is about 110 x 260 px in 1920 x 1080: a prop, not a weapon in hand (question 4) |
| Aimed through the sights (`fp_aim`, `fp_aim_detail`) | Same | Sight picture yes | Front post level with the rear blades, dot inside the white U, rear face readable in this room. At the game's framing the dot is about 2 px wide (question 4) |
| Reload view (GDD 15.13: dip 0.15 m, roll 30 deg, magazine out) | About 0.3 to 0.5 m | Mostly | Magazine, follower, top round and well read (`magazine_out`); the grip's straight sides and flat front strap show most here |
| Inspect or close-up (not in GDD 15.13 yet) | Under 0.25 m | No | Chipped crown and octagonal guide-rod hole (`muzzle`, `action_open_front`), dull flat grip panels, the slide's light blue-grey (`action_open`, `_34`) |
| On a table (planning, loadout) | 0.6 to 1.5 m | Yes | Class reads at once (`_34`, `_34_back`, `magazine_out`) once the finish is back to near-black |
| In another character's hand | 2 m and more | Yes | Silhouette and LODs (2,490 and 1,236 triangles) are ample |

### Per criterion

| Criterion | What I see | Ruling |
| --- | --- | --- |
| Class and silhouette | Reads as a G19 Gen5 MOS: Gen5 nose bevel, front and rear serrations, optics cut and plate, one-slot rail, ambidextrous slide stop, reversible release on the left, no finger grooves (`compare_r2_r3_r4`, `_silhouette`). Against the photographs: the tang is a pointed, flat-topped wedge (`_right` x 505 to 560 y 330 to 380) where the class has a short rounded beavertail with a concave underside; the grip is a straight block with parallel front and back straps and square lower corners, where the class has the palm swell under the tang, a gently curved front strap and the flared well; the frame flanks are flat panels, where the class has moulded shoulders under the slide and a curved step from the dust cover down into the guard; the trigger is a thin hook (`_right` x 915 to 950) where the class's shoe with its safety blade is about twice as wide in side view; curves in the guard and undercut are visibly polygonal in `_silhouette` (x 725 to 840 y 470 to 650) | Rework (items 2 and 4). `metrics.json` describes the frame as having a "flared well"; the builder's own limits say it has none, and the images agree with the limits |
| Dimensions | Length 185.7 (+0.4 %), slide 174.3, width 33.6 (-1.2 %), slide width 25.5, height 127.6, sight radius 157.0, trigger distance 70.5, barrel 102.0; all against the maker's table, which I re-read. Grip angle 22.0 deg on the backstrap, magazine axis 18 | Pass. The grip-angle definition is an inference, as the builder says; it is a sound one (the published 22 is meaningless without a line, and the backstrap is the line a shooter feels). It needs no further proof; re-measure it after the grip is reshaped |
| Triangles | LOD0 4,988 (threaded 5,180) of 8,000; LOD1 2,490, LOD2 1,236. Long slivers on the flats are harmless with the bake; curves are under-segmented (guard bottom, undercut, guide-rod hole 8 sides, `muzzle` x 900 to 1070 y 690 to 880) | Pass on budget, under-spent: about 3,000 triangles are free for item 2 and 4 |
| Bake | Confirmed on the saved map: 0 texels with z below 0. 45,961 texels below z 0.3 (2.4 % of the used texels, all on cut edges and steep walls; `metrics.json`'s 0.278 % uses another base, not traced). The large flat islands deviate from flat by about 2 deg at most (median 0.016 in x + y), so the high-poly diamond shading barely reaches the map | Pass. The diamond shading on the high-poly flanks (`clay_high` x 700 to 1160 y 250 to 420) is still a fault of the bake source and must be traced (method change 6) |
| Serrations | Cut in geometry front and rear, both sides, clean in every view; real grooves in `clay_high` and `wireframe_34` | Pass |
| Sights in the aimed view | `fp_aim_detail`: front post level with the rear blades, white dot inside the white U, gap even either side | Pass on geometry. At the game's framing the dot is about 2 px (question 4); judge again at the new framing |
| Rear of the slide in the aimed view | Readable grey with the cover plate in `fp_aim_detail`. The fix is in both places: the asset (slide albedo `#34373C` to `#50545A`, smoothness 0.44) and the room (a batten and a light wall behind the eye). The room part is the one that works: a dark metal face pointing at the camera mirrors what is behind it, and METHOD 7 says so itself. The asset part costs the class finish in every other view: the slide reads light blue-grey, lighter than the frame, where the real Gen5 slide is near-black (`_34`, `_right`, `action_open`) | Rework (item 1). Keep the room; put the finish back; solve readability in the game with a viewmodel light and reflection probe, and prove it with a dark-room render (item 6) |
| Frame against slide | Matte polymer against satin metal is visible (`_34_back` frame against slide top) | Pass on the contrast, wrong on the values: both should be near-black, the difference carried by smoothness, not by a lighter slide |
| Barrel | Reads as bright polished steel through the port and at the muzzle (`_34` x 890 to 1010 y 260 to 370; `action_open_front`). The class's barrel is the same dark nitride as the slide, rubbed bright only on the hood top and the locking surfaces | Rework (item 1) |
| Wear | Holster wear on the slide nose and muzzle face is right in kind; edge wear is almost invisible elsewhere (0.89 % of texels over 0.3); the crown wear reads as dark chips, i.e. damage, not wear (`muzzle` x 790 to 1140 y 230 to 600; `threaded` x 1000 to 1250 y 330 to 640) | Rework (item 3): wear brightens metal edges, never darkens them; a little more of it on the slide edges, serration ridges and rail edges |
| Action open | Slide held back, barrel forward and unlocked, top round on the follower under the feed ramp; port 30.5 to 32 mm (`action_open`, `action_open_port`). Inside the port it is dark, as a real one is | Pass |
| Magazine and reload parts | Magazine with lips, top round, orange follower, witness slot, floor plate (`magazine_out`, `exploded`); release, slide stop and lock are separate parts on pivots | Pass. `magazine_top` fails as a view: the grip covers the magazine mouth; reframe it (item 7) |
| Muzzle, threaded barrel | Thread reads well. Crown chipped (above); the slide's guide-rod hole and the rod end are 8-sided and ragged (`muzzle` x 890 to 1070 y 690 to 880); the barrel surface shows a wrinkled low-frequency pattern at 0.1 m (`action_open_front` x 760 to 1480 y 280 to 800) | Rework (item 3) |
| Grip texture | Pyramids read on the left panel; on the right panel the same pattern reads as horizontal ribs (`_right`, `_34`; side by side in a crop). Probably the review lights (no side light on that side), not traced; a lighter rectangle at the top of the right panel (`_right` x 600 to 800 y 380 to 480) marks the zone border | Check (item 2) |
| Moving parts, pivots, mounts | Slide 41 mm (held 38), extractor as loaded-chamber indicator, magazine along the 18 deg axis, `Mount_Optic`, `Mount_UnderRail`, `Mount_Muzzle` (threaded only), `Mount_Magazine`, `Grip_R`, `Grip_L`, `Aim_Eye`, `Serial_Field` | Pass, and every round 3 item on these is answered (controls on the correct side, serial as a field) |
| Maps and material rules | BC carries no light; non-metals metallic 0, polymer luma 44 to 76, white inserts 225, follower 106; metals at or above their floors | Pass |
| UV and atlas | 45.6 % of the sheet used; 4,294 px/m on the slide (ruling: 2,048 or more); sights at 3x | Pass for the pistol; not for the long guns (method change 7) |
| Review set | Complete and from `Aim_Eye`, as round 3 asked. Faults: `magazine_top` blocked by the grip; labels overlap the title and the controls on `left_dims` and `right_dims`; `top` is overexposed (mean luminance 0.74), the top flat clips white; the slide's top chamfer clips white in both elevations | Fix (item 7) |
| Branding | Generic "9x19" and serial field only | Pass |

### Rework list for the last round (most important first)

| # | Change | Seen in |
| --- | --- | --- |
| 1 | Finish back to the class: slide, barrel and small steel near-black and neutral (no blue cast), the slide no lighter than the frame; tell steel from polymer by smoothness (satin 0.40 to 0.45 against matte 0.25 to 0.32), not by a lighter albedo; barrel the same nitride as the slide, bright only where it rubs (hood top, locking lug faces, the crown's outer ring). Keep the metal floor rule, at the low end (about luma 55 to 60), and keep the review room's light behind the eye | `_34`, `_right`, `action_open`, `muzzle` |
| 2 | Grip and frame forms from measured sections, using the free triangles: rounded beavertail with a concave underside; palm swell on the backstrap; gently curved front strap; flared well with the front cut-out; frame shoulders under the slide and the curved step from the dust cover into the guard; rounded lower grip corners; undercut and guard bottom with enough segments that no facet shows at 0.3 m. Re-measure the grip angle after. Check the right grip panel under a side light; remove the lighter rectangle at its top | `_right`, `_left`, `_silhouette`, `fp_hip`, `_34_back` |
| 3 | Close-range parts: crown as a clean radius with a bright polished ring, no dark notches; guide-rod hole in the slide and the rod end round (24 segments or more, as METHOD 8 item 13 already says for the bore); barrel surface without the wrinkle pattern; trigger shoe at the class's width with the safety blade visible in side view; a little more edge wear on slide edges, serration ridges and rail edges, never darker than the base | `muzzle`, `threaded`, `action_open_front`, `_right` |
| 4 | Silhouette segments: guard, undercut, tang and floor plate curves with no visible polygon at the new first-person framing | `_silhouette` x 280 to 840 |
| 5 | High-poly slide flanks: trace and remove the diamond shading (custom normals after the boolean dissolve), so the bake source is clean | `clay_high`, `clay_vs_textured` |
| 6 | First-person views at the framing of question 4 (separate viewmodel field 55 deg, `Aim_Eye` 0.30 m), `fp_hip`, `fp_aim`, `fp_aim_detail`, plus one `fp_aim_night`: the same eye in the review room with the battens and light walls off and one 4000 K torch-coloured light at the player's chest, to show the rear face and sights without the room's help. Keep a 75 deg / 0.40 m pair for comparison | `fp_hip`, `fp_aim` |
| 7 | Review set: reframe `magazine_top` so the magazine mouth and top round are unobstructed; place the dimension labels clear of the title and the gun; expose `top` and the elevations so no surface of the gun clips | `magazine_top`, `left_dims`, `right_dims`, `top` |
| 8 | Optic plate: two screws on top as the description says (`top` shows one mark) | `top` x 940 to 990 y 850 to 890 |

Not on the list on purpose: atlas packing (enough density on a pistol), the grip-angle definition (accepted),
triangle count (fine).

### Question 1: the pistol

Rework with the list above, one round. After it, if items 1 to 4 and 6 hold, this is an approvable first-person
pistol for an in-repo build: it holds at hip, aimed, on a table and in another character's hand now, and with items 1
to 4 it will hold in the reload view. In a close inspect view it will still read as a clean scripted model rather than
a sculpted hero weapon (question 2); GDD 15.13 has no inspect view, so that is acceptable.

### Question 2: the method

**Yes, with the named changes of question 3 written into `METHOD.md` before the other weapons start.** It is the first
route that produced the right gun: real figures with sources, one function per real part, a bake with checks that
fail the build, and a mistakes table that already records fifteen real faults caught and fixed. Three builders can work from it.

What it reaches, plainly: exact dimensions and mechanics, correct parts and pivots, clean machined steel with correct
bevels, clean bakes, materials inside the rules, every model rebuildable from the repository in minutes of machine time
(about 7 minutes for the pistol's stages), agent time rather than a person's days per weapon, and consistency across
the nine. That is a good indie or AA first-person weapon at hip and aim distance.

What it does not reach against a hand-modelled hero weapon: the sculpted soft forms (grips, stocks, frame blends, thumb
rests) come out as lofts that are correct in section but stiff between sections; the surface has no authored story
(hand-placed wear where this particular gun was carried, tool marks, scratches with intent, crisp stamped markings),
only procedural layers; micro-detail is thinner (fewer small chamfers, screw heads, pins, marking depth); wood will read
as a wood-coloured material, not as walnut, at under 0.3 m. At hip and aim, after the finish fix, the gap is small; in
a close inspect it is obvious.

Risk per weapon for this method:

| Weapon | Risk | Why |
| --- | --- | --- |
| Pump shotgun (walnut stock and pump, sawn-off pistol grip) | High | Organic wood forms plus a wood class that does not exist yet; a rasped, hand-cut grip is irregular by nature; long part at one atlas density drops to about 1,900 px/m |
| Folding-stock rifle (stamped receiver) | High | Pressed sheet with ribs, dimples, rivets and a trunnion is not a prism or a lathe; wood or polymer furniture as above; length and atlas density as the shotgun |
| Snub revolver | Medium to high | Cylinder, barrel, ejector and crane are lathe work, the method's strength; the forged frame (top strap into the recoil shield, the grip frame curve, the frame window) is compound curvature that needs many measured sections, and it is what the player looks along in the aimed view |
| Compact SMG | Medium | Many small controls and a folding stock: tedious, not hard; polymer housing forms as the pistol grip; depends on the class picked |
| Replica (PPK/S class) | Medium | Round slide top and smooth blended frame; small and machined, so mostly within the method |
| Pepper spray, CEW | Low | Cylinders and panel-flat mouldings |

### Question 3: fix in the method before fanning out

| # | Change to `METHOD.md` (and the shared modules) | Why |
| --- | --- | --- |
| 1 | Decide the viewmodel framing first (question 4) and make `fpview` render at it by default, with the 75 deg pair kept for comparison; add the dark-room aimed view (item 6) to every weapon's review set | Nine weapons reviewed at a framing the game will not use would be judged wrong nine times |
| 2 | A shared finish table in one module, read by every builder: blued, nitride, parkerised, stainless, aluminium, polymer, rubber, walnut, laminate, brass, with albedo, metallic and smoothness, and the rule that readability comes from lighting, never from lifting a finish's albedo. Mistake 9 in METHOD 8 is written as the cure; reword it: the cure is the light behind the eye, the albedo change was a side effect | Round 4's blue-grey slide would otherwise be copied to every gun |
| 3 | Soft forms: every grip, stock, frame blend and fore-end as a loft through measured sections (pistol grip: 15 or more), with the side and top outlines traced at scale from photographs of the real weapon in a scratch folder outside the repository (an overlay the builder looks at; nothing from outside is committed), and the overlay checked before the bake | The builder's own first limit, and the main gap to the real gun |
| 4 | Wear rules: metal edges only brighten; no dark notches on crowns, bores or muzzles; wear on the edges a hand and holster touch, visible at 0.5 m | Crown chips in round 4 |
| 5 | Minimum segments by size for anything visible in first person: 24 for any circle of 8 mm or more, 16 for smaller holes and pins, and no facet visible in the silhouette at the first-person framing | Octagonal guide-rod hole, polygonal guard |
| 6 | A high-poly normal check: on every planar region the high poly's shading normals within 1 deg of the face normal, else the build fails (traces the diamond shading) | The bake source must be clean even when the bake hides it |
| 7 | Atlas: hand seams by part and by flat (flats as single islands), packing 60 % or more; long guns either islands by importance (receiver and the parts near the eye at 1.5x, stock 0.7x) or a second 2048 sheet, decided per weapon in its metrics | 45.6 % is fine on a pistol, not on a 0.6 to 0.9 m gun |
| 8 | Prove the two missing material and form techniques on small samples before the builders depend on them: a 10 cm walnut block (grain along the axis, oiled smoothness, checkering by displacement) and a 10 cm stamped sheet panel (thickness from a profile, one pressed rib, two rivets), each reviewed as an image | The two high-risk weapons rest on techniques nobody has built yet |
| 9 | Parallel work: `Tools/blender/drylib/*` gets one owner during the fan-out; builders put weapon-specific code in their own `<weapon>_parts.py` and `<weapon>.py`, and propose shared-module changes to that owner, who re-runs the pistol after each one; each builder keeps its own scratch folder and Blender output folder | Three builders editing `hardsurface.py` and `bake.py` at once will break each other's weapons silently |
| 10 | Review set fixes as standard: occlusion check for every close view (the subject's bounding box must be in view and unblocked), label layout that avoids the subject, an exposure check on the subject's pixels (no clipping on the gun, not only on the frame) | `magazine_top`, `*_dims`, `top` |
| 11 | One Unity import of the pistol before or alongside the fan-out (by the Unity package owner): axes, scale, LOD children, slot, the normal map under Unity's tangents, the viewmodel camera and light. A fault there would otherwise be built nine times | Nothing has been imported in four rounds |

### Question 4: viewmodel field of view for weapons

Recommendation: weapons use the same separate viewmodel field as the held tools, **55 deg vertical**, with handgun
`Aim_Eye` at **0.30 m** behind the rear sight; the world camera stays at 75 deg. Long guns put `Aim_Eye` at the real
cheek weld on the stock, same 55 deg. Worked from the views and the sight sizes in `metrics.json` (rear notch 4.0 mm,
front post 3.3 mm, front dot 1.6 mm, slide 25.5 mm), at 1080 px screen height; not rendered, so item 6 must show it:

| Framing | Slide rear width | Rear notch | Front post | Front dot |
| --- | ---: | ---: | ---: | ---: |
| Now: 75 deg, eye 0.40 m | 45 px | 7 px | 4 px | 2 px |
| 55 deg, eye 0.40 m | 66 px | 10 px | 6 px | 3 px |
| **55 deg, eye 0.30 m** | **88 px** | **14 px** | **7.5 px** | **3.6 px** |

Why: at 75 deg the measured views (`fp_aim` slide 45 px wide, `fp_hip` pistol about 110 x 260 px) confirm the table:
the weapon is a speck and the dot is unreadable. 55 deg and 0.30 m make the sight picture readable at 1080p, put the
aimed pistol at roughly a third of the screen height below the centre, and reuse one viewmodel camera and one rule for
everything held. At that framing the slide's rear face is drawn at about 3,500 px/m against the atlas's 4,294 px/m
(about 1.2 texels per pixel), so the texture holds; a closer eye than 0.30 m would need more density on the rear face.
Whether the world zooms while aiming is a design choice outside this review.

### What the Unity import needs to know

| Item | Value or rule |
| --- | --- |
| Frame | Blender +Y muzzle, +Z up, +X shooter's right; Unity +Z, +Y, +X (`metrics.json`, METHOD 2). The pistol must come in 0.186 m long at scale factor 1: check, do not assume |
| Parts | Every moving part its own object with its origin on the real pivot; motion in `metrics.json` `parts` (slide 41 mm translate, held at 38; extractor 0.5 mm; magazine along the 18 deg axis) |
| LODs | `<Part>` with children `<Part>_LOD1`, `_LOD2`: Unity does not build LOD groups from this naming; the Unity package builds them by code (round 3 ruling); the viewmodel uses LOD0 only |
| Material | One slot `M_Weapon_Pistol_A`, URP Lit, SRP-batcher compatible, no property blocks. `T_Weapon_Pistol_A_BC` sRGB; `_N` normal map, OpenGL convention (Unity's own, no flip); `_MS` linear, metallic R, smoothness A (URP "Metallic Alpha"); `_AO` linear into occlusion; `_Curvature` not imported. 2048, BC7 colour, BC5 normal, BC4 or BC7 masks |
| Tangents | The bake used Blender's MikkTSpace tangents on the exported triangles: import normals from the file and calculate MikkTSpace tangents; then look at the slide flanks and the grip under a moving light in URP (round 3 rule) |
| Mounts | Empties `Aim_Eye`, `Grip_R`, `Grip_L`, `Mount_Optic`, `Mount_UnderRail`, `Mount_Muzzle` (threaded barrel only), `Mount_Magazine`, `Serial_Field` come in as transforms; check each against its `metrics.json` position |
| Viewmodel rendering | Separate viewmodel camera at 55 deg (question 4), near plane about 0.01 m, its own layer; a viewmodel fill light and reflection probe, so the dark slide's rear face reads at night without lifting its albedo; the viewmodel does not cast shadows into the world |
| Options | `Barrel_Threaded` replaces `Barrel` (5,180 triangles with it) |

### Could not judge

| Item | Why |
| --- | --- |
| The pistol in Unity and URP: axes, scale, LOD children, the normal map under Unity's tangents, the finish under the night key | Nothing imported |
| The first-person views at the recommended framing | Not rendered; the numbers in question 4 are worked out, not measured |
| Readability of the rear face and sights in a dark room | Every view has the room's light wall behind the eye |
| Whether the right grip panel's ribbed look is lighting or the map | Not traced; item 2 asks for a side-lit check |
| The 21.2 mm rail width and every "not published" dimension | Built from knowledge of the construction, as the builder says; not checked against a drawing |
| The cause of the 0.278 % "z below 0.3" figure in `metrics.json` against the 2.4 % I measure on the saved map | Different base, not traced; both are far from a fault |
| Animation fit (hand placement on `Grip_R`, `Grip_L`) | No arms exist (GDD 15.13) |

## Round 5 (scripted copy, last round, pistol only) (29-11-2026)

Reviewer: separate agent, cold; same sources as round 4, plus the amended `Art/Blender/BatchW1_Firearms/METHOD.md`
(section 0, mistakes 16 to 23, section 10a), `Builds/pistol-r5-progress.txt` and the code behind each method rule
(`Tools/blender/drylib/finishes.py`, `hardsurface.py`, `bake.py`, `wear.py`, `fpview.py`, `pistol_r5.py`). Material:
`Builds/art-review/BatchW1_Firearms/round5/` at `f8ac580` (every view, both material samples, `metrics.json`,
`views.json`, `annotate.json`) beside `round4/`. Every image looked at full size; crops and pixel measurements made
with Pillow into `Builds/art-review/BatchW1_Firearms/round5_review_crops/` (not in git). Pixel positions are in each
image's 1920 x 1080 frame; luminance is sRGB luma 0 to 255.

**Verdict for SM_Weapon_Pistol_A: not approved as final art. Good enough for: the game's pistol now, as a labelled
placeholder (ART_BIBLE pillar 5) and as the reference the other weapons are built against. No round 6 by this
method: the remaining gap to the bar is not a list of faults this builder can close, it is the method's ceiling.**
At a glance and in silhouette it is a Glock 19 Gen5 MOS, true to the maker's table within 0.7 % on every figure, with a
clean bake, correct mechanics and a sight picture that reads at the ruled framing. Against a commercial first-person
game at the held distance it is not there: the part the player looks at for hours (slide rear, tang, rear sight) is a
flat black slab with a grey rectangle and a faceted wedge below it; in studio light the gun reads two-tone (near-black
slide on a mid-grey frame) where the real one reads black; the controls a reload shows are lumpy (slide stop) or flat
plates (trigger); there is no surface story (wear is invisible at play distance, the serial field is a squiggle); and
the dark-room test shows half the rear face crushed to pure black. It is a correct, clean, honest scripted model: a
good placeholder, not a hero weapon.

### 1. Round 4 findings

| # | Round 4 item | State | Evidence |
| --- | --- | --- | --- |
| 1 | Finish back to the class, readability from light | Partly. The albedo is right: slide 56, barrel 56, frame 56 median luma, no blue cast, `finishes.check` holds it (`metrics.json` `materials`). The read is not: in every studio view the matte polymer returns the grey backdrop and the satin nitride the dark one, so the right elevation measures slide 33 against frame 72 and grip 70 (crop measurement), a black-slide-on-grey-frame gun; a real Gen5 reads one near-black object with a sheen difference. The slide also reads dead matte black (no satin roll-off on the flanks) in `_34` and `_right` | `compare_r4_r5` top right; `_right_dims` slide x 600 to 1400 against frame x 560 to 1390 y 330 to 410; `_34`, `_34_back` |
| 2 | Grip and frame as real forms | Partly. Fixed: rounded beavertail with a concave underside (`_right_dims` x 505 to 600 y 325 to 440), palm swell, flared well, rounded lower corners, grip texture now reads as pyramids on both sides under raking light (the round 4 "ribs" were the lights). Not fixed: the upper grip, between the texture and the frame, is an inset trapezoid panel with hard facets and a notch at the front strap (`_grip_right_raking` x 900 to 1280 y 60 to 340, `_grip_left_raking` x 600 to 1110 y 60 to 340, `_clay_high_right` x 650 to 780 y 385 to 470): the round 4 "lighter rectangle" is geometry, not light. The tang seen from behind is a broad wedge of three flat facets (`_rear` x 870 to 1060 y 340 to 420), directly under the sights in `_fp_aim_detail` (x 830 to 1090 y 910 to 1060). The trigger still reads as two thin flat plates, not a shoe with a blade (`_trigger` x 700 to 1060 y 330 to 840), whatever its 6.0 mm in the parts table | as listed |
| 3 | Crown and guide-rod hole | Partly. The crown is a bright ring with no dark notches and the guide-rod hole is round. Still: a ragged white dotted line on the crown's inner edge, chipped edges on the slide's muzzle and guide-rod openings, dark blotches on the rod end (`_muzzle` x 800 to 1120 y 230 to 300 and x 900 to 1060 y 780 to 890; `_threaded` x 990 to 1250 y 300 to 660; `_action_open_front` x 1090 to 1140 y 400 to 700). White dashes on the vertical edges of the slide's front face (`_muzzle` x 600 to 610, x 1330 to 1340) are the round 4 dotted edge wear again | as listed |
| 4 | Silhouette segments | Fixed. Guard, undercut, tang and floor plate show no polygon in `_silhouette` | `_silhouette` |
| 5 | High-poly diamond shading | Not fixed in the picture. `flat_normal_check` reports 0.44 deg on the slide, yet `_clay_high_right` shows the same large light and dark wedges on the slide flank (x 700 to 960 y 190 to 320) and on the frame flank; the frame (moulded) is not covered by the check at all. The bake hides it today; a check that passes while the picture fails is the finding | `_clay_high_right`, `_clay_vs_textured` left |
| 6 | First-person framing | Fixed: 55 deg viewmodel, `Aim_Eye` 0.30 m (`mounts` `Aim_Eye` y -364.5 against the rear sight at -64.5), the dark-room view and the 75 deg pair | `fp_*` |
| 7 | Review set | Fixed: `magazine_top` 95 % unobstructed, dims labels clear of the gun, `top` lit and whole (subject luma 100, no clipping). New: the exploded view's labels overlap each other and the grip (`_exploded` "Trigger"/"TriggerSafety", "SlideStop", "MagRelease") | `_magazine_top`, `_left_dims`, `_top`, `_exploded` |
| 8 | Optic plate screws | Fixed: two screws | `_top` x 640 to 790 y 530 to 545 |

### 2. Likeness

| Aspect | Ruling | Evidence |
| --- | --- | --- |
| At a glance | Yes. Silhouette, proportions and every published figure match the G19 Gen5 MOS (length 185.2, slide 174.3, width 33.6, slide 25.5, height 127.6, sight radius 157.0, trigger distance 69.5, barrel 102.0; grip 21.5 deg on the two-ray measure, line built at 22) | `_right_dims`, `_left_dims`, `_silhouette` |
| Slide | Section, Gen5 nose bevel, front and rear serrations, port and MOS cut right. Against the real gun: the flanks read flat matte black with no satin; the serrations read as slots without visible floors from most angles (`_34` x 620 to 720); the extractor is a raised rectangular slab with square ends where the class's sits nearly flush and tapers (`_action_open` x 290 to 520 y 540 to 615); the slide's rear cover plate renders mid-grey (luma 70 against the face's 34 in `_fp_aim_detail`) and reads as a screen in the face, where the real plate is black | as listed |
| Grip, guard, undercut | Outline right; texture right in kind and pitch. Upper-grip inset panel and the front-strap step (item 2 above); guard section and squared front right | `_grip_*_raking`, `_trigger` |
| Controls and sides | Correct: magazine release left, slide stop both sides, takedown lever both sides. The slide stop is a lumpy remesh (`remesh_fallback` in `parts`): wavy faces, ragged serrations, smeared texture (`round5_review_crops/c4_slidestop_x2.png`, from `_action_open_port` x 1090 to 1670 y 880 to 1070). Pin holes have ragged dark rims (`_trigger` x 1100 to 1220 y 0 to 40; same crop) | as listed |
| Sights and MOS | Polymer factory sights: white U rear, white dot front, front post level with the rear blades; plate with two screws | `_fp_aim_detail`, `_top` |
| Open action | Slide back, barrel tilted and protruding, top round on the follower; the port interior is a dark void with a brown glow in which the barrel hood does not read (`_action_open_port` x 330 to 1290 y 150 to 640) | as listed |
| Markings | Generic only, no trademarks; but the serial field renders as an unreadable dashed squiggle (`_action_open` x 1070 to 1215 y 430 to 445; `_threaded` top left) | as listed |
| Under scrutiny | No. It reads as a clean CG copy: two-tone value, no sheen, invisible wear, lumpy and flat small parts | all of the above |

### 3. First person

| View | Ruling | Evidence |
| --- | --- | --- |
| Aimed (`fp_aim`, 55 deg, 0.30 m) | Sight picture right and readable: slide about 90 px wide, notch about 14 px, dot 3 to 4 px, as the round 4 table predicted. The rear of the gun holds its outline but no surface: slide face mean luma 34 against a 208 wall, a black silhouette with a grey rectangle; the tang below is three flat facets. Nothing clips (subject clip 0.0 %) | `_fp_aim`, `_fp_aim_detail`, `round5_review_crops/c1_fp_aim_rear_x5.png` |
| Hip (`fp_hip`) | Reads as the right pistol at a usable size (about 220 x 440 px). The grip's 1.05 mm pyramids alias into horizontal ribs at this size; in Unity the mips will smear them, so judge after import. No hands exist, so the grip in the hand cannot be judged | `_fp_hip`, `round5_review_crops/c2_fp_hip_gun_x3.png` |
| Dark room (`fp_aim_night`) | Fails pillar 2. The one light sits at the chest, below the gun: the tang throws its shadow over the lower half of the rear face (luma 0.15, pure black, `_fp_aim_night_detail` x 830 to 1090 y 790 to 960), while the polymer frame below is lit to luma 171 (cream) and the floor plate to 138; the front post is a black silhouette and its dot is not visible. The upper rear face (46) and the cover plate (106) read. This is a lighting finding, not an albedo one: do not lift the finish | `_fp_aim_night`, `_fp_aim_night_detail` |
| What the game's held-view light must do | A viewmodel-only fill on the viewmodel layer, from above and slightly behind the eye (not from the chest), soft and not shadowing the viewmodel onto itself, capped so the polymer stays inside about luma 40 to 90 in the night band; plus a viewmodel reflection probe whose upper hemisphere is lit, so the satin rear face and top chamfers return about luma 40 to 60 instead of black. The front dot needs that fill to reach the post's rear face; if it cannot, the dot is unreadable at night (factory white paint, no tritium) and that is a design choice to record | |

### 4. Materials against the art bible

| Item | Ruling |
| --- | --- |
| Nitride, polymer, finish table | Albedo and metallic inside the rules (non-metals 40 to 235, metallic 0 on non-metals, metals on their floors); `finishes.check` raises on a lifted or tinted class. The read in light is the problem (section 1 item 1): either take the polymer to the low end (round 1 ruled `#2E3033`, luma about 48, against the `#383838` now) and give the nitride a visible satin response, or accept the two-tone studio read and judge only in the Unity viewmodel light. Decide after the import, not before |
| Wear | Only where it belongs, never darker (0 texels darker after repair). But at play distance it is invisible: the gun is as factory-clean as round 1's catalogue, which round 1 point 2 already rejected for a crew's gun. Where it shows, at the slide's front edges and the crown, it still reads as white dashes |
| Texel density | Slide 4,752 px/m; at the aimed framing the rear face is drawn at about 3,500 px/m, so above one texel per pixel. Enough for the pistol |
| Bake | Clean: 0 inward texels, 0.145 % unusable, 0.199 % below z 0.3 (`bake_checks`). The maps sheet shows no painted light |
| Documentation | Still open from rounds 1 and 3: ART_BIBLE 4 and ART_PIPELINE 3 carry none of the weapon classes and no first-person texel-density row |

### 5. Technical

| Item | Ruling |
| --- | --- |
| Triangles | LOD0 7,752 (threaded 7,976) of 8,000; LOD1 3,874, LOD2 1,930. Spent: frame 2,898, slide 1,128, barrel 920 (threaded 1,144), magazine 724, rounds 672, guide 336. About 1,800 sit in parts seen only on reload or with the slide back; acceptable because those views exist, but the threaded build has 24 triangles of headroom, so any fix to the tang or trigger must be paid for elsewhere (rounds and magazine interior first) |
| LODs | 50 / 25 % per part as children; the Unity package must build the LOD groups by code (round 3 ruling) |
| Moving parts and pivots | Right: slide translates 41 mm (held at 38), barrel 3 mm back then 1.49 deg about its pivot, trigger 24 deg about the trigger pin, trigger safety 9 deg, slide stop 6.6 deg, slide lock 2 mm, magazine release 2.2 mm, magazine along the 18 deg axis, follower, recoil spring by scale (`parts`) |
| Mount points | `Aim_Eye`, `Grip_R`, `Grip_L`, `Mount_Optic`, `Mount_UnderRail`, `Mount_Muzzle` (threaded only), `Mount_Magazine`, `Serial_Field` present and seated where the real parts are |
| Atlas | 56.7 % against the 60 % rule. On a pistol the density is enough; the fault is that no code fails the build on it (`atlas_used_pct` is only recorded), so the rule is paper |
| Faults | 0 open, non-manifold and degenerate on every low and high part listed in `parts`; the remesh-fallback parts (slide stop, recoil spring, rounds) are where the visible lumps are |

### 6. The eleven method changes

| # | Change | In METHOD.md | Enforced by code | Met by this build |
| --- | --- | --- | --- | --- |
| 1 | Framing first | Yes (0.1) | Yes (`FRAMING`, `fpview`) | Yes |
| 2 | Finish table, light not albedo | Yes (0.2, mistake 9 reworded) | Yes (`finishes.check` raises) | Yes in albedo; the studio read is two-tone (section 1 item 1) |
| 3 | Soft forms by measured sections, traced photo overlay | Yes (0.3) | Sections yes (tables in `pistol_parts`); overlay no code | **No: overlay not done**, the builder says so. Paper on the step that decides likeness of soft forms |
| 4 | Wear only brightens | Yes (0.4) | Yes (`wear.compose` repairs and counts) | Yes by the count; dotted white edges remain |
| 5 | Minimum segments | Yes (0.5) | Yes (`RuleSolid`, `SegmentRuleError`) | Yes |
| 6 | Flat-normal check | Yes (0.6) | Partly: `finish_machined` only; moulded parts (frame) unchecked | **No in the picture**: `_clay_high_right` still shows the wedges the check reports gone |
| 7 | Seams by rule, 60 % packing | Yes (0.7) | Seams yes; the 60 % number is only recorded | **No: 56.7 %**, and nothing fails the build. Paper for the number |
| 8 | Walnut and stamped sheet proven on samples | Yes (0.8) | Yes (`samples_r5.py`) | Built, **not proven** (section 7) |
| 9 | One owner of drylib | Yes (0.9) | No (process) | **Paper**: the progress note says the arms worktree already holds copies of `bake.py` and `wear.py` |
| 10 | Standard review-set checks | Yes (0.10) | Partly: clipping re-renders darker but never fails; occlusion is judged only where a view sets `close`, so the close views it was written for record `null` (`muzzle` 53 %, `action_open_port` 16.5 %, `action_open_front` 69.7 %, subject box out of frame); the label test runs on the elevations only | Partly |
| 11 | One Unity import before the fan-out | Yes (0.11) | No | **Not done. Paper** |

Only on paper: 3 (overlay), 7 (the 60 % number), 9, 11; partly enforced: 6, 10.

### 7. Fan-out

What the method reaches, on this evidence: exact dimensions and mechanics, correct parts on correct pivots, clean
machined steel, clean bakes, rule-abiding materials, a rebuild from the repository in minutes. What it does not reach:
a surface a player believes at 0.3 m (sheen, authored wear, crisp small parts), soft moulded transitions without
facets, and organic material. Every weapon built by it will land where this pistol landed: a good placeholder.

The samples:

| Sample | Proven? | Evidence |
| --- | --- | --- |
| Walnut | **No.** Reads as cherry or pine, not oiled walnut: warm light orange-brown with a large cartoon flame figure; the top face clips near white in `_34`; the end face shows straight long-grain lines, not rings or pores; the checkering reads as cut checkering at 5 cm but soft-edged up close | `sample_walnut_34` x 500 to 1480 y 300 to 400 (top) and x 1340 to 1480 y 380 to 760 (end); `sample_walnut_close` |
| Stamped sheet | **No.** The rib is a soft blurred bulge with no shoulders, flange or run-out that reads; the close view is a blur, not a surface; dome rivets read, a rivet in a dimple and a rib turning a corner were not built; panel 10 cm, not receiver-sized | `sample_sheet_34` x 640 to 1370 y 430 to 620; `sample_sheet_close` |

| Weapon | Can a script builder following METHOD.md reach the bar? | Risk | First |
| --- | --- | --- | --- |
| Replica (PPK/S class) | Placeholder grade, yes; final, no | Medium-low: small, machined, round slide top | Build first, as the method's second proof |
| Pepper spray | Yes for what it is (a can, an actuator, a printed label); the bar is lower for a canister | Low | Any time, in parallel |
| CEW | Placeholder grade, yes | Low: panel-flat mouldings, small exact features | Any time, in parallel |
| Revolver | Placeholder grade only | Medium-high: the forged frame (top strap into the shield, grip-frame curve) is compound curvature, exactly where this pistol's tang and upper grip failed, and it is what the player looks along | After the replica and the Unity import; trace the overlay (rule 3) for real |
| SMG | Placeholder grade only | Medium: many small controls (the slide stop shows what remesh fallback does to them), polymer housing forms as the grip | After the revolver |
| Shotgun | **Not yet** | High: walnut not proven; rasped sawn-off grip irregular by nature; long-gun atlas | Only after a second walnut sample passes under the game's light at stock size (a 25 cm stock-shaped loft with end grain and a cut face) |
| Rifle | **Not yet** | High: stamped sheet not proven; trunnion, ribs into flanges, rivets in dimples | Only after a receiver-sized sheet sample passes (rib turning a corner, flange, rivet in a dimple) |

Order: Unity import of the pistol (rule 11) and the viewmodel light; then the replica; pepper spray and CEW in
parallel; revolver; SMG; shotgun and rifle only behind their samples. Not to be attempted by script at all: final-grade
wood (the shotgun's walnut stock, pump and rasped grip; any wood furniture on the rifle). Script can make their
placeholders; final wood needs a person, which is Jayme's decision under the 27-11-2026 rule. For every firearm, final
hero quality is outside this method; that too is Jayme's decision, not a builder's task.

### Debt list (fix in SM_Weapon_Pistol_A when it is next touched)

| # | Debt | How to check |
| --- | --- | --- |
| 1 | Slide stop rebuilt as a clean machined part (no remesh fallback): flat faces, crisp serrations | `_action_open_port` lower right at full size: no wavy faces; `parts.SlideStop.high_poly.method` is `bevel` |
| 2 | Tang from behind as one rounded form, not three facets | `_rear` x 870 to 1060 y 340 to 420 and `_fp_aim_detail` y 910 to 1060: a smooth gradient, no hard facet lines |
| 3 | Upper grip: remove the inset trapezoid panel and the notch at the front strap; texture border as a soft step on one surface | `_grip_right_raking`, `_grip_left_raking`, `_clay_high_right`: no rectangle, no notch |
| 4 | Trigger as a shoe with a blade that reads in side view | `_trigger`: a curved face with depth, not two plates |
| 5 | Crown, muzzle and guide-rod openings without dotted or chipped edges; rod end without blotches; no white dashes on the slide's front edges | `_muzzle`, `_threaded`, `_action_open_front` at full size |
| 6 | Slide rear cover plate black (polymer at the class value), not mid-grey | `_fp_aim_detail`: plate within 15 luma of the face |
| 7 | High-poly wedges traced and removed; extend the flat-normal check to moulded parts | `_clay_high_right` slide and frame flanks uniform; check reported for `Frame` |
| 8 | Two-tone studio read: decide after the Unity import whether polymer goes to `#2E3033` or the nitride gets a visible satin response | Right elevation: slide and frame within about 15 luma of each other, or a written decision |
| 9 | Wear visible at 0.5 m on slide edges, serration ridges, rail edges and the grip's high points, as round 1 point 2 asked | `_34` and `fp_hip`: wear seen without zoom |
| 10 | Serial field legible as engraving, not a squiggle | `_action_open` at full size |
| 11 | Extractor nearly flush with tapered ends | `_action_open` x 290 to 520 y 540 to 615 |
| 12 | Port: barrel hood readable with the slide back | `_action_open_port`: hood visible at the port's front |
| 13 | Atlas to 60 % as a failing check, or the rule changed in METHOD with a reason | `atlas_used_pct` and a build that fails below the limit |
| 14 | Triangle headroom for 1 to 4: take it from rounds and magazine interior | threaded build at most 8,000 |
| 15 | Exploded-view labels clear of each other and the gun | `_exploded`, label test extended to it |

### Method ruling

**Go with named conditions, for placeholder-grade weapons only.** Not a go for final art: on this evidence the method's
ceiling is a correct, clean placeholder, and five rounds have shown that further rounds of the same method buy
correctness, not believability. Conditions before the second weapon starts:

| # | Condition |
| --- | --- |
| 1 | Unity import of the pistol (rule 11) with the viewmodel camera, the held-view light of section 3 and a reflection probe; rerun the dark-room view in Unity. Until then the night read of every weapon is unknown |
| 2 | Rules 7 and 10 made failing checks (atlas limit or a written per-weapon decision; occlusion judged on every close view; clipping fails after two re-renders), and rule 6 extended to moulded parts and checked against the clay render |
| 3 | Rule 3's overlay actually done per weapon (photographs looked at in a scratch folder, nothing committed) or the weapon labelled as not traced; for the revolver it is mandatory |
| 4 | Rule 9 enforced: the arms worktree's copies of `bake.py` and `wear.py` reconciled with this branch before anyone builds |
| 5 | Remesh fallback is a build failure on any part seen in first person (slide stop, controls), not a silent substitute |
| 6 | Shotgun and rifle wait for samples that pass (section 7) |
| 7 | Every weapon ships labelled placeholder (pillar 5) until Jayme decides how final hero weapons are made |

### Five pictures

| Picture | What it shows |
| --- | --- |
| `C:\Users\jayme\source\repos\dry-run-wt\art-weapons\Builds\art-review\BatchW1_Firearms\round5\compare_r4_r5.jpg` | Round 4 against round 5: the finish back to near-black, and the new two-tone read against the grey frame |
| `C:\Users\jayme\source\repos\dry-run-wt\art-weapons\Builds\art-review\BatchW1_Firearms\round5\SM_Weapon_Pistol_A_right_dims.jpg` | The right gun to the millimetre, and its weak points at once: grey frame, upper-grip panel, flat trigger |
| `C:\Users\jayme\source\repos\dry-run-wt\art-weapons\Builds\art-review\BatchW1_Firearms\round5\SM_Weapon_Pistol_A_fp_aim_detail.png` | The view the player holds: a correct sight picture over a flat black slab, grey plate and faceted tang |
| `C:\Users\jayme\source\repos\dry-run-wt\art-weapons\Builds\art-review\BatchW1_Firearms\round5\SM_Weapon_Pistol_A_fp_aim_night_detail.png` | Weakest: the dark-room test, half the rear face crushed to black and the frame blown to cream |
| `C:\Users\jayme\source\repos\dry-run-wt\art-weapons\Builds\art-review\BatchW1_Firearms\round5_review_crops\c4_slidestop_x2.png` | Weakest detail: the slide stop a reload shows, a lumpy remesh with ragged pin holes |

### Could not judge

| Item | Why |
| --- | --- |
| The pistol in Unity and URP, the night read under a real viewmodel light, the grip texture after mipmapping | Nothing imported |
| The grip in the hand, hand placement on `Grip_R` and `Grip_L` | No arms exist |
| Likeness of the soft forms against tracings | No overlay was made; I compared against my knowledge of the class, not against a traced photograph |
| Unpublished dimensions (rail 21.2 mm, slide height, port, grip sections) | Not checked against a drawing |
| Walnut under the game's light | Studio render only |
