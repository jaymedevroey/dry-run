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
