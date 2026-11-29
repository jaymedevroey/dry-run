# Batch11_FirstPersonArms: art review

Reviewer: separate agent, neither the builder nor a reviewer of an earlier batch, against `docs/ART_BIBLE.md` (9.1 and
the "Outside" columns void), `docs/ART_PIPELINE.md` (section 4), the standard of `BatchW1_Firearms.md` round 4 and
`Batch08_ToolsGear.md`, the M6.06 row of `docs/briefs/M6-art-parked.md` and `HeldGearView.cs` on
`origin/feature/M6-slice` (PR #167). Material: `Builds/art-review/Batch11_FirstPersonArms/round1/` at `95aa8ef` (every
`fp_*` frame at full size, day and night, with and without hands; the `compare_*` side-by-sides; the studio and
deformation sets; `contact_sheet`), `Art/Export/Batch11_FirstPersonArms/metrics.json`, the four 2048 maps opened,
`METHOD.md`, `Builds/arms-progress.txt` and the geometry and pose code (`armgeo.py`, `poses.py`). Crops and
measurements were made in `Builds/arms-scratch/review/` (ignored by git). Pixel positions are in the 1920 x 1080 frame.

## Round 1 (28-11-2026)

**Batch verdict: rework. Two rework rounds remain (round 2 and round 3).**

The groundwork is right and worth keeping: the hand is built from measured anthropometry, the rig is clean (43 bones,
38 deforming, 4 influences, sockets posed per action), the bake is clean (0 inward texels), the budget has room
(8,256 of 12,000), and the fitting tools (fit numbers per segment, roll search) tell the truth about the poses. But
the bar is a hand that holds a tool the way a person does, seen at arm's length for hours, and only one of the eight
holds does that (crowbar rest). The thumb never opposes the fingers, so every pinch and pen grip is a hand near a
tool. Two work poses break the wrist (90 degrees of deviation on the lock pick's left hand). The drill is "carried"
by a hand lying on top of it. The crowbar work frame is the back of a glove with a finger raised. On the surface,
the forearm reads as a ribbed hose and the knuckle pad as four strips of pale tape. None of this is a dead end:
it is the pose solver and the form detail, and both are fixable in one round.

### Verdicts per item

| Item | Verdict | Main reason (image) |
| --- | --- | --- |
| `SK_Player_Arms_A`, the arms model | rework | Measured hand, clean topology and deformation at the fist and wrist. But round tube fingers with no joint form, a thumb that cannot reach the index (`deform_pinch_clay`: pads about 30 mm apart), a hollow fist face, evenly spaced ring bands on the forearm, pale block knuckle pads (`SK_Player_Arms_A_hand_close_34`, `deform_fist`) |
| LockPick rest (game and proposed) | rework | Pick lies against the side of the index tip; the thumb is not on it (gap 25 to 37 mm, `metrics.json`); a dark hollow where the thumb should close (`crop_lockpick_restprop_hand`) |
| LockPick work | rework | Left wrist bent 90.3 degrees sideways round the door frame, index finger laid out straight like a rod, the other fingers clutching the frame; right pen grip without the thumb; right wrist 48.9 degrees (`fp_LockPick_Work_day` x 520 to 880 y 370 to 560, `crop_lockpick_work_hands`) |
| Crowbar rest | approve the hold; adjust the transform | Fist round the hex reads as gripping at game view; the 4.1 mm palm penetration is not visible (`fp_Crowbar_RestProposed_night`, `crop_crowbar_restprop_fist`). The transform needs the change in question 6 |
| Crowbar work | rework | Back of the right glove fills the middle of the frame, one finger raised in the air (y 250 to 350), middle and ring open 29 to 45 mm; the chisel's bite is hidden by the left fist (`fp_Crowbar_Work_day`, `crop_crowbar_work_hands`) |
| Drill rest (game and proposed) | rework | The hand lies on top of the drill with the fingers draped over the far side and the thumb on the top plate; no finger is under the carry handle (`crop_drill_restprop_hand`). A 12 kg drill held like this falls |
| Drill work | rework | Looking down 40 degrees on the drill's top: the bit and the door are hidden behind the motor; arms crushed to sRGB 14 (day) and 25 (night) mean; right fist on a 2.8 mm spoke, index and middle 20 to 28 mm off (`fp_Drill_Work_night`, `crop_drill_work_hands`) |
| Cutter rest (game and proposed) | rework | A two-finger pinch at the very end of the 5.5 mm rod, the head and cup cantilevered 200 mm in front; thumb 24 to 27 mm off (`crop_cutter_restprop_hand`). Game rest: hand off-frame |
| Cutter work | rework, small | Best frame of the batch: both hands, the cut circle and the cup read (`fp_Cutter_Work_day`). The right fist on the knob is right. The left hand stands open with straight fingers in the air beside the cup instead of pressing it (fingers 15 to 70 mm off, `crop_cutter_work_hands`) |

### 1. Anatomy and proportion

| Part | What I see | Ruling |
| --- | --- | --- |
| Hand dimensions | From Greiner (1991) male means plus 1.5 mm glove (`armgeo.py`): hand length 194, breadth 90, palm 110.5, digits 69.7 to 83.8. Finger lengths, knuckle line (index, middle, ring, pinky MCP at y 87, 91, 88, 80 mm) and wrist breadth are right, and the hand never reads as a mitten in silhouette (`SK_Player_Arms_A_backs`) | Pass |
| Finger form | Every finger is a round tube of near constant width from base to tip, ending in a ball (`SK_Player_Arms_A_hand_close_clay` x 880 to 1360 y 520 to 940). No dorsal bump at the MCP and PIP, no narrowing between joints, no flat palmar side. 6-vertex cage rings, subdivided once: too few to carry those forms. At game view this is what reads as "rubber glove on a mannequin" | Rework (change 2) |
| Back of hand | Flat plane, no metacarpal heads under the knuckle pad, no tendon line toward the wrist (`hand_close_clay`) | Rework (change 2) |
| Thumb | Lies beside the index in the palm plane (CMC to tip at z -12 to -24 mm, `THUMB` in `armgeo.py`); the pinch shape leaves the thumb pad about 30 mm short of the index pad (`deform_pinch_clay` x 1000 to 1110 y 230 to 330); no grip uses a roll (opposition) at the CMC. This is the root of every pen-grip and pinch fault | Rework (change 1) |
| Fist | Folds credibly at the knuckles (`deform_fist_clay`), but the face of the fist is a hollow ring: fingertips stop short of the palm and the thumb does not close over the middle phalanges (`deform_fist` x 790 to 830 y 580 to 680, right hand x 1600 to 1700 y 210 to 310) | Rework (change 3) |
| Wrist | Bends at 60 degrees flexion and extension without collapse or candy-wrapping (`deform_wrist_flex60_clay`, `_ext60_clay`); reads soft but acceptable. The poses, not the skinning, break it: deviation 90.3 (LockPick work left), 48.9 (LockPick work right), 48.1 and 44.0 (Cutter rests); flexion 93.2 (Drill rest), 77.3 (Drill proposed rest) | Skinning pass; poses rework (change 4) |
| Forearm | Sleeve rings rx 40 to 50 mm, near-constant section: reads as a hose. The "compression folds" are evenly spaced parallel bands round the forearm (`SK_Player_Arms_A_hand_close_34` x 380 to 640 y 160 to 260, `fp_LockPick_Work_day` x 350 to 560 y 560 to 760) | Rework (change 5) |
| Elbow, upper arm | Elbow is a 60 mm radius tube bend; upper arm a uniform cylinder to a domed cap (`SK_Player_Arms_A_back_34`, `_palms`). Not seen in any first-person frame of this set | Debt (D1) |

### 2. Grips

| Tool, pose | Hold | Contact where force goes? | Ruling |
| --- | --- | --- | --- |
| LockPick rest | Pen grip | No: only index tip (and middle side) touch; thumb 25 to 37 mm off; tension tool sticks out from the knuckles | Fail |
| LockPick work, right | Pen grip, pick in the keyway | No: same, thumb 31 to 52 mm off; pick tip does reach the upper keyway | Fail |
| LockPick work, left | Index on the tension tool | Index pad on the leg (gap -0.07 mm), but via a 90 degree wrist and a fist round the frame edge | Fail |
| Crowbar rest | Fist at the balance point | Yes: index, middle, ring, pinky tips on the bar; thumb 1.7 mm at the base. Palm 4.07 mm inside (invisible at game view) | Pass |
| Crowbar work, right | Fist on the end | No: middle and ring 29 to 45 mm open; a finger raised above the fist | Fail |
| Crowbar work, left | Fist mid shank | Yes, as the rest | Pass |
| Drill rest | Hook on the carry handle | No: fingers on the top plate beyond the handle, palm backed off 28.5 mm | Fail |
| Drill work, right | Fist round a capstan spoke | Partly: index and middle 20 to 28 mm off at the base. The spoke is 2.8 mm; a person turns the capstan by the knob | Fail |
| Drill work, left | Palm on the column, steadying | Palm 2.6 mm, fingertips on the edge. Steadying the body is what a real operator does | Pass (change 17 reframes it) |
| Cutter rest | Rod pinch at the rod end | No: thumb 24 to 27 mm off; two finger pads cannot carry the head and cup cantilevered 200 mm | Fail |
| Cutter work, right | Palm on the knob, fist round it | Yes (gaps 0.16 mm palm, tips -0.25) | Pass |
| Cutter work, left | Palm beside the cup | No: fingers 15 to 70 mm off, hand open in the air | Fail |

Penetration at game view: none seen. The 48.8 mm reported on `Cutter_RestProposed` (`Middle_03`) is physically
impossible on a 5.5 mm rod and is most likely the signed-distance sign flip the builder suspects, but the middle
finger is hidden behind the index in the frame, so I cannot confirm it from the picture (change 15).

### 3. First-person framing

Measured as the pixels that change between each frame and its `_nohands` twin (arms), and between `_nohands` and
`fp_Empty` (tool):

| Pose | Arms share | Tool share | Working end and target readable? | Notes |
| --- | ---: | ---: | --- | --- |
| LockPick rest, game | 1.8 % | 0.3 % | Pick yes | Hand cut by the bottom edge (y 877 to 1079) |
| LockPick rest, proposed | 4.7 % | 0.2 % | Yes | Hand and pick fully in frame, lower right |
| LockPick work | 22 to 24 % | n/a | Pick tip in keyway yes; tension tool hidden under the finger | Left forearm along the wall at the left edge |
| Crowbar rest, game | 0.2 % | 1.5 % | Only the claw in the corner | Hand off-frame: fail |
| Crowbar rest, proposed | 3.0 % | 2.8 % | Claw yes | Bar upright from the bottom edge to 9 % from the top: a walking stick held up in front of the right third of the view |
| Crowbar work | 20 to 24 % | n/a | No: the bite is under the left fist | Right hand 0.17 m from the eye fills the centre; no clipping (near 0.02 m) but nothing to read |
| Drill rest, game | 2.5 % | 0.8 % | Handle and hand at the bottom edge | Plausible for a 12 kg carry |
| Drill rest, proposed | 5.6 % | 3.2 % | Yes | Drill held at mouth height (handle 0.105 m under the eye) |
| Drill work | 4 to 5 % | n/a | No: bit and door hidden by the motor at 40 degrees down | Arms near black |
| Cutter rest, game | 1.1 % | 1.1 % | Head yes | Hand off-frame: fail |
| Cutter rest, proposed | 2.9 % | 1.1 % | Head and cup yes | Hand cut at the right and bottom edges |
| Cutter work | 10 to 13 % | n/a | Yes: cut circle, cup and head | Best framing of the set |

Nothing in the set clips the 0.02 m near plane. In motion, the proposed lock pick and cutter rests sit within 30 to
60 px of the right and bottom edges: a bob of 0.02 m will cut the hand; keep 80 px clear (changes 9 and 15).

### 4. Materials and textures

| Point | Measured or seen | Ruling |
| --- | --- | --- |
| Albedo | Leather `#3C3D40` (luma 61), stretch `#2B2E33` (45.7, min 40.0), tab `#303134`, canvas `#3A4048` (63), rib `#2C2F35` (46.7, min 40.0); metallic 0 (`metrics.json`) | Pass: inside ART_BIBLE 3.2, every texel at or above 40, dark work kit separated by value (glove darker than the sleeve) as the Batch08 review asked |
| Glove leather and stretch | Grain and knit read in the studio close views; the stretch back with stitched seams is credible (`hand_close_34`) | Pass |
| Knuckle pad | Four flat light-grey blocks with hard edges, much lighter than the glove in every lit frame because the leather's smoothness 0.36 catches the key light; reads as tape (`hand_close_34` x 830 to 1120 y 455 to 555, `crop_cutter_work_hands`) | Rework (change 7) |
| Sleeve canvas and rib cuff | Twill reads; rib cuff reads. Forearm ring bands as above | Rework (change 5) |
| Normal map artefacts | Confirmed in `T_Player_Arms_A_N`: saturated rainbow edges on the rib cuff islands and the seam islands (in a 1024 view of the atlas: x 240 to 310 y 540 to 620, x 45 to 75 y 860 to 1010, x 860 to 890 y 500 to 560), and broad colour bands across the forearm islands (x 110 to 280 y 30 to 150, x 880 to 1000 y 240 to 370) | Rework (change 8) |
| Shoulder cap | Domed cap at the sleeve's top (`SK_Player_Arms_A_palms`, `_back_34`) | Debt (D1) |
| Texel density | Glove 4,458 px/m: above the screen's 3,460 px/m at 0.30 m and 55 degrees, holds. Sleeve 2,622 px/m: about 0.75 texel per pixel on the near forearm at 0.20 m in the 75 degree work views; canvas is forgiving | Pass glove; sleeve debt (D2) |
| Night read | Rest frames at night: glove mean sRGB 56 to 72, the hand reads as a dark blue-grey shape with its knuckles and seams (`fp_LockPick_RestProposed_night`). Work frames at night: Drill work arm mean 25, Cutter work 16, 10th percentile 3 to 7: crushed silhouettes, against pillar 2 ("never black-crushed") | Rework of the review lighting (change 18), not of the albedo |
| Day showroom rests | Glove mean sRGB 93 to 108: reads as a warm mid grey, room clipping white; the day exposure is batch 08's 1.42, not the 5.1 band | Re-key (change 19) |

### 5. Technical

| Point | Measured | Ruling |
| --- | --- | --- |
| Triangles | 8,256 of 12,000 (ART_BIBLE 7): glove 2,448 and sleeve 1,680 per arm. The low is the cage subdivided once, so density is even everywhere: the upper arm, which no frame shows, costs as much per area as the fingers (`SK_Player_Arms_A_wire_34`) | Pass on budget; spend the 3,700 free triangles on the fingers and thumb (change 2) |
| Skeleton | `Root > Clavicle > UpperArm > LowerArm (+ LowerArmTwist) > Hand > Thumb/Index/Middle/Ring/Pinky_01..03`, `Grip_<side>_Socket` under the hand; 38 deforming, Root, Clavicles and sockets non-deforming; 4 influences | Pass. Note: `HeldGearView.cs` on `feature/M6-slice` names no bones (it has no arm code yet); "HeldGearView names" in `ART_PIPELINE` row 11 means the builder's own names. The Unity package chooses the binding; these names map cleanly to a Humanoid hand |
| Deformation | Fist, flat, pinch, wrist flex and extension 60: no collapse, no candy-wrap at the twist bone | Pass for skinning |
| FBX | 14 takes. Take names in the file are `SK_Player_Arms_A|<Action>`, so Unity clips carry the armature prefix; mesh data is named `SK_Player_Arms_A_Mesh.001` (a leftover duplicate name). Round trip 43 bones, 8,256 triangles | Fix the names (change 21) |
| Actions | One key per action (static poses). The M6.06 brief asks for `in`, `loop` and `out` clips per `ToolId` | Debt for the animation package (D3) |
| Sockets | Posed per action with position, forward and up in Unity camera space | Pass |
| Bake | 0 inward texels, 0.885 % unusable, 58 % of the atlas used, left arm mirrors the right | Pass (artefacts in 4 are the height source, not the bake) |

### 6. Rest transforms: game against proposed

| Tool | Ruling | Why, and what to use |
| --- | --- | --- |
| Lock pick set | **Adopt the proposed** (`at` 0.115, -0.085, 0.300) | Hand and pick fully in frame; a few grams held at the chest is natural. After change 6 the closed thumb makes the hand bigger: keep 80 px clear of the right and bottom edges, move `at.x` in if needed |
| Crowbar | **Reject the game's** (hand off-frame). **Adjust the proposed** | Keep the hold. Lean the bar's top about 25 degrees away from the camera and 15 degrees outward so the claw sits between 20 and 35 % of the frame height from the top and right of the centre column, with the whole fist in frame. Check: claw tip below y 216 in 1080, fist bounding box inside the frame, bar never crossing x 960 |
| Magnetic drill | **Reject the proposed** (12 kg at mouth height is not credible). **Adopt the game's** (`at` 0.26, -0.20, 0.46) | With hands, the game rest finally reads: hand on the handle at the bottom edge, as a heavy drill is carried. Use it once change 13 puts the fingers under the handle |
| Glass cutter | **Reject the game's** (hand off-frame). **Adjust the proposed** | Carry it by the knob and head in a loose fist (change 15), rod forward and left, cup out front; keep about the proposed `at` (0.15, -0.115, 0.30) and move the hand 0.03 m left so it is not cut by the edges |

### 7. Stances of the work poses (recommendations; the integrator rules)

| Action | Builder's stance | Right for the fiction? | What the game must do |
| --- | --- | --- | --- |
| LockPick work | Crouched, eye 0.95 m, 0.40 m off the door | **Yes.** A picker gets his eye level with the lock and close to it; standing at 0.45 m the arm cannot reach | On the hold, lower the camera to the lock's height (eye 0.95 to 1.0 m for a lock at about 1.0 m), bring it to 0.40 m off the face over about 0.3 s, centred on the keyway, pitch near 0. The left arm must then come in from the left of the lock with a straight wrist (change 10) |
| Crowbar work | Crouched, searched, feet 0.30 m out and 0.60 m along the door | **No.** A latch at lock height is levered standing, beside the door, pulling the bar's end out from the leaf. Crouching to force a lock at 1 m is not what a person does, and the frame it gives (a glove's back filling the centre) shows nothing | Change `HeldGearView`'s crowbar work placement, not the stance: standing (eye 1.65 m), 0.45 to 0.55 m off the face, the body 0.25 to 0.35 m to the hinge side of the latch, camera pitched 25 to 35 degrees down at the bite; the bar's end at hip to waist height (1.0 to 1.1 m) so both fists reach it. The chisel and the sprung leaf edge must be visible above the left fist |
| Drill work | Standing 0.68 m off the safe, pitch -40 | **Standing yes, framing no.** Standing at a 1.25 m drill point is right; looking down on the motor hides the work | Stand 0.55 to 0.65 m off the door and 0.15 to 0.25 m to the capstan side of the drill axis, pitch -15 to -25 degrees, so the bit, its entry and the swarf read along the drill's side. The level ticket of Batch08 (drill point within about 100 mm of the dial) still applies |
| Cutter work | Crouched in the light well, 0.40 m off the pane | **Yes.** The basement pane is low in a pit; kneeling at it is the only way to work it | Crouch the camera on the hold (eye about 0.95 m over the well floor), 0.40 m off the pane, pitch about -30 as rendered. Keep the cup and the circle in the centre third |

### Change list for round 2 (most important first)

Worth the round (all of 1 to 21):

| # | Change | Check that it is fixed |
| --- | --- | --- |
| 1 | Thumb opposition: re-place the thumb chain so the CMC sits palmar of the index metacarpal (about z -30 to -35 mm at the MCP, not -19), add a roll (opposition, 0 to 60 degrees) at `Thumb_01`, and let every grip solve the thumb to contact with roll, flexion and spread (as `Fitter.curl` does for the fingers), not with fixed angles | `deform_pinch` shows thumb pad on index pad, gap 2 mm or less; `fit` Thumb_03 1 mm or less in LockPick rest and work and Cutter rest |
| 2 | Finger and hand form, paid from the even sleeve density: finger cage rings 6 to 8 vertices; joints 1.5 to 2 mm wider than the shafts between them; dorsal bumps of 2 to 3 mm at MCP and PIP; palmar side flattened (depth about 0.85 of the width); metacarpal heads under the knuckle pad; drop two rings from the upper arm | `SK_Player_Arms_A_hand_close_clay` reads joints and knuckles; triangles 12,000 or less |
| 3 | Fist: fingertips reach the palm (DIP and tip gaps closed) and the thumb wraps over the index and middle middle phalanges | `deform_fist` front: no dark hollow wider than 5 mm |
| 4 | Wrist limits as hard limits in the arm solve and the build: ulnar deviation 35, radial 25, flexion 75, extension 65 degrees; a pose that needs more moves the elbow or the body, never the wrist | Every `wrist_*` in `metrics.json` within the limits; no kinked wrist in any `fp_*` |
| 5 | Sleeve folds: replace the evenly spaced rings with folds that follow the bend: gathered in the crook of the elbow, a few diagonal twist folds on the forearm, bunching above the rib cuff; 3 mm or less on the outer forearm; taper the sleeve 10 to 15 % toward the cuff | `hand_close_34`, `fp_LockPick_Work_day`: no row of parallel rings |
| 6 | Pen grip, lock pick (rest and work): handle between thumb pad and index pad, resting on the side of the middle finger's last joint, handle end in the web of the thumb; tension tool at rest along the same fingers | `fit`: Thumb_03, Index_03 and Middle_03 1 mm or less; `crop` of the hand shows the thumb on the handle |
| 7 | Knuckle pad: one padded strip with segment grooves and rounded edges, leather smoothness 0.26 to 0.30 on the pad, no hard bright border | Day and night rest frames: pad mean within 15 sRGB of the glove back beside it |
| 8 | Normal map: clamp the height gradient on rib and seam forms (no texel normal below z 0.3 on those islands), dilate islands by 8 px, and keep the rib pitch at 4 texels or more | `T_Player_Arms_A_N`: no saturated edges on the rib and seam islands; no stripe on the cuffs in `fp_*` |
| 9 | LockPick rest framing after change 6: hand 80 px or more clear of the right and bottom edges | `fp_LockPick_RestProposed_*` |
| 10 | LockPick work, left hand: forearm in from the left with the wrist within change 4; index pad on the tension tool's long leg, thumb on the door or the rose, the other fingers loosely curled and touching nothing; no contact with the frame or the wall (run the fit check against the set's stand-ins too) | `fp_LockPick_Work_*`: no hand on the frame edge, `fit` within limits |
| 11 | Crowbar work, right hand: full fist with the bar across the palm, all four fingers 1 mm or less, thumb wrapped; palm penetration on both crowbar holds 1 mm or less; rendered at the standing stance of question 7 | `fit` for `Crowbar_Work` and both rests; no raised finger in the frame; chisel bite visible |
| 12 | Crowbar rest transform as question 6 | Claw tip below y 216, fist in frame |
| 13 | Drill carry: hook grip with four fingers under the carry handle's bar and the palm over it; for this, **the drill's carry handle must take a gloved hand** (now 54 mm between the corner radii over a 25 mm gap; a real one is sized for a glove): integrator to rule a Batch08 drill change to an inner length of 110 mm or more and a clearance of 35 mm or more. Drill rest uses the game's transform (question 6); Drill work left hand stays on the column | `crop` of `fp_Drill_Rest_*`: fingers under the bar, `fit` Index..Pinky_02 and _03 1 mm or less on the handle |
| 14 | Drill work, right hand: fist round the capstan **knob**, not the spoke, all fingers 1 mm or less; rendered at the stance of question 7 | `fp_Drill_Work_*`: bit, entry point and right fist on the knob readable |
| 15 | Cutter rest: carry it by the head and knob in a loose power grip, rod forward and left; fix the signed-distance test on thin parts (ray parity or winding number) and report the cutter rest again | `fit` worst penetration 1 mm or less and plausible; hand clear of the edges |
| 16 | Cutter work, left hand: palm pressing the cup's boss and lever, fingers curled over the cup's skirt (2 mm or less), thumb on the glass | `fp_Cutter_Work_*`: no open fingers in the air |
| 17 | Re-render every work frame at the stances of question 7 (crowbar standing; drill from the side) and keep the round 1 stances as a second set only if the integrator asks | New `fp_*_Work_*` |
| 18 | Night: add the held-view fill the weapons review ruled (`BatchW1_Firearms` round 4, Unity import: a viewmodel fill light and reflection probe), a 4000 K fill at the chest that puts the glove mean at sRGB 45 to 70 at night, on work and rest frames; keep one frame without it for comparison | Arm mean and 10th percentile in each night frame; no crushed hands |
| 19 | Day rest frames at the 5.1 showroom band (0.16 to 0.24), not batch 08's exposure 1.42 | Room does not clip; glove mean 60 to 90 sRGB |
| 20 | Add `crop_*` close-ups of every holding hand at 2x to the review set, as this review had to make them | Present in `round2/` |
| 21 | FBX names: takes named by the action alone (`Crowbar_Rest`, ...), mesh data `SK_Player_Arms_A_Mesh` without `.001` | `strings` on the FBX, round trip |

Debt to record, not a round:

| # | Debt | Why it can wait |
| --- | --- | --- |
| D1 | Upper arm and shoulder: uniform cylinder with a domed cap; tube elbow | Not in any first-person frame; the weapons' aim pose may show it: revisit with the firearms |
| D2 | Sleeve texel density 2,622 px/m (about 0.75 texel per pixel at 0.20 m) | Canvas, low contrast; raise if the atlas is repacked |
| D3 | Static one-key actions; the M6.06 brief asks for `in`, `loop`, `out` per `ToolId` | Animation package after the poses are approved |
| D4 | Work frames use batch 08's stand-ins, not the game's level geometry | Judge in Unity at import |

### Five pictures

| Picture | What it shows |
| --- | --- |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\art-review\Batch11_FirstPersonArms\round1\fp_Cutter_Work_day.png` | Best work frame: both hands, cup, head and cut circle readable; the open left hand is the fault left |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\art-review\Batch11_FirstPersonArms\round1\fp_Crowbar_RestProposed_night.png` | The one hold that reads as holding: a fist round the bar |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\art-review\Batch11_FirstPersonArms\round1\SK_Player_Arms_A_hand_close_34.png` | The model: measured hand, but tube fingers, tape-like knuckle pads and ring bands on the forearm |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\arms-scratch\review\crop_crowbar_work_hands.png` | Worst: the back of a glove filling the frame, a finger raised, two fingers open, the bite hidden |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\arms-scratch\review\crop_lockpick_work_hands.png` | The thumb problem and the 90 degree wrist: pick at the index tip with no thumb, left hand clutching the frame |

### Could not judge

| Item | Why |
| --- | --- |
| The arms in Unity: import, skinning under Unity's 4-bone limit, the held-view camera and its light, the normal map under Unity's tangents | Not imported; `HeldGearView` has no arm code yet |
| The work poses in the game's level and at the game's stances | Work frames use batch 08's stand-ins; the game's own capture of crowbar work stands elsewhere (`compare_Crowbar_work`) |
| The 48.8 mm cutter rest reading | The finger is hidden in the frame; the measure must be fixed (change 15) |
| Motion: bob, sway, the transitions rest to work | Static poses only |
| The arms with a firearm | Out of scope until the pistol is approved |

## Round 2 (29-11-2026)

Reviewer: a separate agent, neither the builder nor the round 1 reviewer, against `docs/ART_BIBLE.md`,
`docs/ART_PIPELINE.md` section 4, the round 1 list above, the animation contract
(`docs/briefs/M6-player-arms-anim.md` on `origin/feature/M6-player-arms`) and Jayme's verdict on round 1 ("fingers
and arms bend and fold at impossible angles in some pictures"). Material: `Builds/art-review/Batch11_FirstPersonArms/round2/`
at `3b2928f` (every `outside_*`, every `fp_*` day and night frame, every `crop_*`, `r1_r2_*`, `compare_*`, the studio
and `deform_*` sets, `contact_sheet`), judged from the pictures first; then `METHOD.md` "Round 2" and
`Art/Export/Batch11_FirstPersonArms/metrics.json` (`joint_check`, `joint_limits`, `poses.*.hands`). Arm share, glove
mean and bounding boxes below are my own measures (each frame against its `_nohands` twin, pixels changed by more than
12, sRGB luma; script in `round2/_review/`, not in git). Pixel positions are in the 1920 x 1080 frame. Body
coordinates are the build's: x to the side, y forward, z up, metres from the eye; the shoulder is at z -0.23.

**Batch verdict: rework. Round 3 is the last rework round the pipeline allows.**

Round 2 did what the numbers asked: every joint is inside its range on all nine clips, the thumb has an opposition
bone, the knuckle pad and the FBX names are fixed, the crowbar works standing. It did not do what the owner asked.
Looked at as a person, seven of the nine poses are still something nobody does, and the reasons are no longer wrist
angles:

- **The arms are raised to the face.** In every tool rest the hand is above the shoulder: the contract's grip points
  sit 0.085 (lock pick), 0.115 (cutter), 0.15 (crowbar) and 0.20 m (drill) under the eye, and the shoulder is 0.23 m
  under it. To reach them the upper arm is lifted forward about 50 degrees (elbows 0.20 to 0.25 m forward and only
  16 to 20 cm under the shoulder): `outside_LockPick_Rest`, `outside_Cutter_Rest`, `outside_Drill_Rest`. A person
  carries a pick or a cutter at the belly with the elbow at the side; nobody carries a 12 kg drill at chest height
  with a lifted elbow. In the lock pick work both elbows are at shoulder height (elbow z -0.237 and -0.248 against
  the shoulder's -0.23; `elbow_high_cm` 14.3 and 13.2), the arms winged out round the lock (`outside_LockPick_Work`).
  The joint check has no shoulder limit, so all of this passes.
- **Free fingers are left straight.** A digit that touches nothing keeps the solver's angle, often near zero: the left
  thumb in `LockPick_Work` sticks straight out (`crop_LockPick_Work_day_L`), the left middle and ring in `Cutter_Work`
  stand straight up beside the cup like a hand sign (`crop_Cutter_Work_day_L`). A relaxed finger is never straight;
  this is what the owner calls fingers at impossible angles.
- **Passing is not natural.** Several holds sit at the end of two ranges at once: `Crowbar_Rest` wrist flexion 69.1
  of 70 with 20.3 ulnar; `Cutter_Rest` flexion 48.8 with ulnar 27.0 of 30; pronation 79.9 of 80 (`LockPick_Work`
  right), 78.3 and 77.7 (`Cutter_Work`), 75.1 (`LockPick_Rest`). A hand held for 14 s at the end of pronation and
  flexion looks strained even when each number is legal.

The method is now the limit more than the effort; see "The scripted method" below.
### Verdicts per item

| Item | Verdict | Main reason (image) |
| --- | --- | --- |
| `SK_Player_Arms_A`, the model | rework | Knuckle pad fixed (one padded strip, reads as part of the glove). Still: fingers are tubes of near-constant width with the same three or four evenly spaced crease rings at every joint, straight or bent, so they read as rubber hose (`SK_Player_Arms_A_hand_close_34` x 900 to 1360 y 520 to 940, `_hand_close_palm` fingertips); in `_hand_close_clay` the joints and metacarpal heads added in round 2 hardly show; in the fist the thumb points down below the fingers instead of wrapping the middle phalanges (`deform_fist` x 940 to 1010 y 690 to 750); the pinch does not bring the thumb pad to the index pad (`deform_pinch_clay`, right hand) |
| `Empty_Rest` | **approve** | Both arms hang beside the torso, elbows 52.5 degrees, wrists 16.7 flexion, fingers loosely curled, out of the frame (`outside_Empty_Rest`). Natural |
| `LockPick_Rest` | rework | Hand above the shoulder at the chin (`outside_LockPick_Rest`), pronation 75.1 with extension 45.9. In frame it is the back of a closed fist with the pick as a wire out of its side; nothing says pen grip or pick set (`fp_LockPick_Rest_day` x 1190 to 1860 y 690 to 1080, `crop_LockPick_Rest_day_R`). Cut by the bottom edge, 57 px from the right |
| `LockPick_Work` | rework (weakest) | Both elbows at shoulder height (`outside_LockPick_Work`). Left: thumb straight out in the air, middle raised, only the index on the tension tool (`crop_LockPick_Work_day_L`). Right: a fist with the knuckles to the camera and the pick hidden in it, pronation 79.9 of 80: it reads as a fist pressed on the lock, not as picking (`crop_LockPick_Work_day_R`). One vertex 9.8 mm inside the door stand-in |
| `Crowbar_Rest` | rework, small | The grip reads: fingers and thumb round the bar (`crop_Crowbar_Rest_day_R`). But the wrist is at 69.1 of 70 flexion with 20.3 ulnar, the hand is above shoulder height, the fist is cut by the bottom edge (bbox y 809 to 1080) and the palm is 3.1 mm inside the bar (target 1). Claw at 34 % from the top: inside the contract's band |
| `Crowbar_Work` | **approve the pose**; the frame is a stance ruling | The most natural pose of the set: two fists wrapped round the bar at the hip, elbows low and bent about 100 degrees, the pull a person makes (`outside_Crowbar_Work`, `crop_Crowbar_Work_day_L`). The frame does not read: 5.4 % arms, only the left fist and the bite at the bottom edge (y 780 to 1080), the rest wall and door (`fp_Crowbar_Work_day`). At eye 1.65 m, 0.5 m off the face, the latch at 1.0 m is 52 degrees under the horizon; pitch -30 in the 75 degree work view puts it on the bottom edge. That is the contract's pitch, not the arms |
| `Drill_Rest` | rework | A 12 kg drill held at chest height by a hand over the carry bar, the upper arm lifted forward about 50 degrees and the elbow out (`outside_Drill_Rest`). The hanging left hand touches the drill's side (`outside_Drill_Rest` left, x 520 to 580 y 640 to 790). In frame: a fist in the corner and no drill (1.7 %, `fp_Drill_Rest_day`, `crop_Drill_Rest_day_R`). Built against the contract's `dir` (quarter turn) |
| `Drill_Work` | rework | Both hands under the frame (0.5 % day, 0.3 % night); the left hand is a dim outline on the motor (`crop_Drill_Work_day_L`), the right is not in frame; the camera looks along the motor so the bit and its entry are hidden (`fp_Drill_Work_day`). Right palm 13.4 mm inside the capstan (`poses.Drill_Work.hands._R.palm_gap_mm`). Nothing in the frame says drilling |
| `Cutter_Rest` | rework | Hand at the chin, wrist 48.8 flexion with 27.0 ulnar, upper arm lifted forward (`outside_Cutter_Rest`). In frame the fist round the knob and the cup read as a held tool (`fp_Cutter_Rest_day`), cut by the bottom edge |
| `Cutter_Work` | rework (regression) | Round 1's best frame got worse: the left middle and ring stand straight up beside the cup, the index rings with the thumb, and the hands now cover the cup, so cup and boss no longer read (`fp_Cutter_Work_day`, `r1_r2_Cutter_Work`, `crop_Cutter_Work_day_L`). The right fist on the knob is right |

### 1. Anatomy and proportion

| Part | What I see | Ruling |
| --- | --- | --- |
| Shoulder and upper arm | No shoulder limit in the solve or in `joint_check`; the only rule (`elbow_placement`) lets the elbow rise to shoulder height. Rests have the upper arm at about 50 degrees of flexion, `LockPick_Work` about 90 on both sides | Rework (changes 1, 2) |
| Elbow | Flexion 85 to 127 in the holds; reads well where the upper arm hangs (`outside_Crowbar_Work`, `outside_Cutter_Work`) | Pass |
| Wrist | Every value inside the contract, but two-axis end of range in `Crowbar_Rest` (69.1 flexion, 20.3 ulnar) and `Cutter_Rest` (48.8, 27.0), and pronation at 94 to 100 % of range in five hands | Rework (change 3) |
| Fingers that hold | Close to contact (`fit` 0.25 mm on most) | Pass |
| Fingers that do not hold | Left at the solver's angles, sometimes straight: `LockPick_Work` left thumb and middle, `Cutter_Work` left middle and ring | Rework (change 4) |
| Thumb | The roll bone works for the knob and bar grips. Fist: the thumb hangs below the fist (`deform_fist`). Pinch: a claw, pads apart (`deform_pinch_clay`). Pen grip: the thumb is on the pick but the hand closes round it as a fist (`crop_LockPick_Rest_day_R`) | Rework (changes 5, 6, 14) |
| Finger form | 8-vertex rings, but at game view the fingers still read as tubes; the joint creases are the same rings on every segment, also on a straight finger | Rework (change 9) |
| Sleeve | Taper and gathering at the elbow read in the first-person frames (`fp_LockPick_Work_day` forearms). The studio close view still shows near-even arcs on the forearm (`SK_Player_Arms_A_hand_close_34` x 300 to 700 y 100 to 250) | Pass at game view; debt D5 |

### 2. Grips

| Tool, pose | Hold | Contact where force goes? | The grip a person uses? | Ruling |
| --- | --- | --- | --- | --- |
| LockPick rest | Fist round the pick | Thumb -0.25 mm; index 4.2, middle 18 to 21 mm off (METHOD) | No: a pick is carried in a light pen or pinch grip, the tools visible | Fail |
| LockPick work, right | Fist round the pick, knuckles to the lock | Thumb 0.92 mm; pick hidden | No: picking is a pen grip, wrist low, the pick along the index | Fail |
| LockPick work, left | Index on the tension tool | Yes (-0.07 mm) | The index yes; the thumb straight out and the elbow at shoulder height no | Fail |
| Crowbar rest | Fist at the balance point | Yes; palm 3.1 mm inside | Yes | Hold passes; wrist rework |
| Crowbar work, both | Two fists, bar across the palms | Yes (fingers -0.25 mm; palms 0.7 and 2.2 mm inside) | Yes | Pass |
| Drill rest | Hand over the carry bar | Fingers round the bar (palm -0.08 mm) | Hook grip yes; height and lifted arm no | Fail |
| Drill work, right | Fist on capstan knob 0 | Index 2.4, middle 13.7 mm off; palm 13.4 mm inside | Yes in kind; cannot be seen | Fail (contact) |
| Drill work, left | Palm on the motor end | 0.5 mm | Steadying the drill: yes | Pass, not visible |
| Cutter rest | Loose fist round head and knob | 0.25 mm | Yes for a carry | Hold passes; wrist and height rework |
| Cutter work, right | Fist on the knob | Yes | Yes | Pass |
| Cutter work, left | Palm 10.5 mm off the boss, index to thumb, middle and ring straight up | No | No | Fail |
### 3. First-person framing

| Pose | Arms and tool share, day / night | Bbox (day) | Says what the player does? | Notes |
| --- | ---: | --- | --- | --- |
| LockPick rest | 6.7 / 5.4 % | x 1188 to 1863, y 689 to 1080 | Barely: a fist with a wire | 57 px from the right edge, cut by the bottom |
| Crowbar rest | 2.9 / 1.7 % | x 1325 to 1687, y 809 to 1080 | Yes: a crowbar held up | Fist cut by the bottom edge |
| Drill rest | 1.7 / 1.4 % | x 1371 to 1784, y 878 to 1080 | No: a fist in the corner, no drill | |
| Cutter rest | 3.4 / 2.2 % | x 1206 to 1617, y 829 to 1080 | Yes: cup and fist | Cut by the bottom edge |
| LockPick work | 29.8 / 20.0 % | lower half | Hands at the lock yes; picking no | Both forearms come in level from the sides: the lifted elbows |
| Crowbar work | 5.4 / 2.5 % | x 477 to 1463, y 812 to 1080 | Weakly: the bite at the bottom edge | Contract pitch (ruling 6) |
| Drill work | 0.5 / 0.3 % | x 620 to 897, y 772 to 1080 | No | Contract stance (ruling 6) |
| Cutter work | 15.1 / 13.6 % | x 278 to 1558, y 354 to 1080 | Hands at the pane yes; the cup is hidden | The left hand's sign reads first |

Every rest hand is cut by the bottom edge. That is how a first-person view shows a held tool and is acceptable; what
is not acceptable is the forearm rising to the face to get the hand into the frame.

### 4. Materials and light

| Point | Measured or seen | Ruling |
| --- | --- | --- |
| Knuckle pad | `#34363A`, smoothness 0.28, one strip with soft grooves; no bright border in any frame (`crop_LockPick_Work_day_R`) | Pass (round 1 change 7) |
| Normal map | No rainbow edges on cuffs or seams in any frame; not re-measured in the map | Pass by eye |
| Joint creases | The same crease rings at every finger joint and pad, whatever the flexion (`hand_close_34`, `hand_close_palm`) | Rework (change 9) |
| Rest frames, glove | Mean sRGB 31 to 40 by day (held fill 1.5), 45 to 60 at night (fill 1.0); p10 18 to 30 by day. Form and stitching read in the day crops | Night pass; day see ruling 6 |
| Work frames, glove | Mean 18 (drill, day) to 134 (cutter, day). In `fp_Cutter_Work_*` and `fp_LockPick_Work_*` the black leather glove renders as pale grey latex and the navy sleeve as light grey, while the same glove in the rest frames is near black (`contact_sheet` rows 1 to 3 against row 5). Cause: each work frame is exposed to its place's band with the hands hidden (up to +5 stops in the light well), so the hands are seen under a different exposure from every rest frame and from the game's per-phase exposure | Rework of the review rig (change 12); these frames cannot judge the glove's value |
| Night | No crushed hands (round 1 change 18 met); `fp_LockPick_Work_nofill_night` shows the fill is needed | Pass |
| Bible | Albedo, metallic and smoothness inside 3.2 and 4 (round 1); no colour added; pillar 3 holds (the glove adds no saturated colour) | Pass |

### 5. Technical (against the contract)

| Point | Measured | Ruling |
| --- | --- | --- |
| Triangles | 9,120 of 12,000 | Pass |
| Skeleton | 45 bones, 38 deforming, `Thumb_Roll_<S>` inserted, the 43 names unchanged, 4 influences | Pass |
| Takes and names | Nine takes named by the action (`fbx_round_trip.take_names_in_file`); mesh `SK_Player_Arms_A_Mesh`; `*_RestProposed` and `Rest` dropped | Pass (round 1 change 21) |
| Joint limits | `joint_limits` published, tighter than the contract in places; `joint_check.passed` true | Pass as a contract item; no shoulder limit (change 1) |
| Rest transforms | `rest_transform_unity_cam` on the four rests; drill `dir` (1.0, -0.05, 0.25) against the contract's (-0.25, -0.05, 1.0) | Open ruling (6) |
| Stances | `stance` and `target_unity_cam` on the four work clips; crowbar work adds `work_transform` (bar 40 degrees off the door, end 1.05 m) | Pass; the crowbar `work_transform` is right |
| Penetration | Drill work right palm 13.4 mm inside; lock pick work one vertex 9.8 mm in the door stand-in; crowbar rest palm 3.1 mm | Rework (change 7) |
| Events | None; the contract's events belong to the progress clips not built yet | Not due |

### 6. Open rulings (recommendations; the integrator rules)

| Ruling | Recommendation | Why, and the check |
| --- | --- | --- |
| Drill rest | **Low carry at the side, out of the frame, with the contract's `dir` back:** right arm hanging straight (elbow 0 to 15 degrees), hook grip with four fingers round the carry bar, the bar fore and aft along the walking line (that is the contract's `dir`), the drill beside the right thigh, the left arm free. The frame shows no drill at rest; `Drill_Equip` lifts it into the lower right and lowers it again; the HUD names the held tool. Reject any carry at chest height | A 12 kg drill is carried like a suitcase. The contract's `dir` failed only because the grip point was at chest height; at the side the bar along the forearm is the natural hold. Check: `outside_Drill_Rest` with the arm straight, shoulder flexion under 15 degrees, wrist within half of each range |
| Lock pick rest | **Do not move it up.** Bring it lower and further out: `at` about (0.10, -0.14, 0.36); accept the cut at the bottom edge (the forearm has to leave the frame there) and keep 80 px only from the right edge; turn the hand so the palm faces left and up (pronation 30 to 45, not 75) with the pick in a pen grip along the index and the tension tool beside it, both readable | 0.03 m up clears the edge but lifts the hand further above the shoulder, the root fault. Check: upper arm under 40 degrees forward in `outside_LockPick_Rest`; pick and tension tool each visible over 60 px; 80 px from the right edge |
| Drill work | **Change the stance:** side 0.35 m to the capstan side (not 0.20), distance 0.55 m, pitch -30, yaw on the bit's entry, so the drill is seen side on: bit, entry and swarf in the centre, the right fist on the capstan knob in the right third, the left palm on the motor in the left half | At side 0.20 and pitch -20 the camera looks along the motor and both hands fall under the frame (0.5 %). Check: arms 5 % or more, the bit entry inside the central 60 % of the frame, the right fist whole |
| Day held fill | **Do not take 1.5 on faith.** Void round 1's day target (glove 60 to 90): with a `#3C3D40` glove, a fill that lifts it there flattens the hand and lights the tool with it. New target: day rest glove mean 30 to 45, p10 15 or more, knuckles and finger gaps legible in the `crop_*`. The builder renders the four rests at 0.2, 0.5, 1.0 and 1.5; take the lowest value that meets it. From the two measured points (0.2: 22 to 24; 1.5: 31 to 40) I expect about 1.0 | A black glove in a bright room is a dark shape; that is correct and reads. Lost form (p10 under 15) is what must not happen |
| Crowbar work stance (related, not asked) | Pitch -45 to -50; everything else as the contract | Puts the bite and both fists in the lower centre instead of on the bottom edge. Check: both fists whole, the bite above the left fist and above y 600 |
| Start Batch11b | Per pose, section 7 | |

### 7. Readiness for Batch11b (animation)

| Pose | Animate now? | Condition |
| --- | --- | --- |
| `Empty_Rest` | **Yes** | `Empty_Idle`, `Empty_Door`, `Empty_Button`, `Empty_Loot` may start from it |
| `Crowbar_Work` | **Yes, the pose** | `Crowbar_Work_Progress` may start; the pitch ruling moves the camera, not the arms (the shoulder is fixed to the body). Keep both palms within 1 mm of the bar through the swing. `_RestToWork` waits for `Crowbar_Rest` |
| `Crowbar_Rest` | No | Changes 2 and 3; then `Crowbar_Equip`, `_Unequip`, `_Rest_Idle`, `_RestToWork` |
| `LockPick_Rest`, `LockPick_Work` | No | Changes 1, 2, 4, 6 |
| `Drill_Rest`, `Drill_Work` | No | Rulings in 6; changes 7, 10, 11 |
| `Cutter_Rest` | No | Changes 2, 3 |
| `Cutter_Work` | No | Changes 4, 8 |
### The scripted method

The solver finds a pose that is legal joint by joint and closes the digits that should touch. It knows nothing of the
whole body (no shoulder, no comfort, no rest shape for a free digit), and each round tunes pose by pose. Two things
fix that inside this pipeline, in Python:

1. **The constraints it lacks:** shoulder flexion and abduction limits for holds (rest 40, work 60, never above 70
   in a hold of the contract's 6 to 45 s); a comfort band (no joint above 75 % of its range, no two wrist axes above
   50 % at once); free digits in a relaxed cascade (MCP 25, 30, 35, 40 degrees index to pinky, PIP 35 to 50, DIP 15
   to 25, the thumb resting against the side of the index), never straight.
2. **A hand-shape library instead of solving every digit per pose:** five shapes authored once as angle tables and
   judged as pictures on their own (power fist, hook, pen, palm press with curled fingers, relaxed); each hold picks
   a shape, and the solver only places the wrist and closes the touching digits the last few degrees. This is how
   hand poses are made in production (a grip library on the rig); here it is data in `poses.py`.

If round 3 still fails on the poses, stop solving them: key the nine poses by eye in Blender's pose mode against
the tool and a torso proxy, write the bone rotations out as data (tables in `poses.py`, replayed by the build as
now) and let the build only check the limits and the contact. The pipeline's "every model from a script" still holds,
because the script replays the keyed values. The owner's criterion is a judgement of the eye; the eye has to set the
pose.

### Change list for round 3 (most important first)

| # | Change | Where | Check that it is fixed |
| --- | --- | --- | --- |
| 1 | Shoulder limits and a comfort band in the solve and in `joint_check`: shoulder flexion 40 in a rest, 60 in a work pose, never 70; abduction 45 in a hold; elbow 15 cm or more under the shoulder; no joint above 75 % of its range; no two wrist axes above 50 % together; pronation 60 or less unless the grip needs more | `fp.py`, `actions.wrist_cost`, `build.joint_check`, `metrics.json` `joint_limits` | Shoulder rows in `joint_check`; `outside_*` of every pose: no elbow near shoulder height |
| 2 | Rest heights: every tool rest lower and further out, the forearm entering from the bottom right, the hand allowed to be cut by the bottom edge, the tool's working end and the grip visible. Grip no higher than 0.14 m under the eye and 0.36 m or more ahead (lock pick, cutter; ruling 6); crowbar `at` y about -0.20 with the claw still in the contract's band; drill at the side (ruling 6). Integrator to amend the contract's rest table | `heldtools`, contract section 3 | `outside_*_Rest`: upper arm under 40 degrees forward; `fp_*_Rest_*`: tool readable, hand 80 px from the right edge |
| 3 | Wrists off the end stops: `Crowbar_Rest` flexion under 45 and ulnar under 15 (lean the bar less or move the elbow); `Cutter_Rest` ulnar under 15; pronation under 60 in `LockPick_*` and `Cutter_Work` where the grip allows | Pose solve | `joint_check` worst per action; `outside_*` |
| 4 | Free digits relaxed: every digit not in contact takes the relaxed cascade. The left thumb in `LockPick_Work` rests on the door or the rose; the left middle, ring and pinky in `Cutter_Work` curl over the cup's skirt; the left middle in `LockPick_Work` curls | Hand-shape library | `crop_LockPick_Work_*_L`, `crop_Cutter_Work_*_L`: no straight digit in the air |
| 5 | Fist thumb over the index and middle middle phalanges, not pointing down | `deform_fist`, every fist grip | `deform_fist`: the thumb tip on the middle finger's middle phalanx |
| 6 | Lock pick pen grip, rest and work: pick between the thumb pad and the side of the index's last joint, resting on the middle finger, handle end in the web; the hand turned so the pick shows along the index; at the lock the right wrist low and the elbow down; the tension tool visible at rest | Grip solve with the pen shape | `crop_LockPick_*_R`: the pick visible along at least half its handle; `fit` thumb, index, middle 1 mm or less |
| 7 | Penetration to 1 mm or less: drill work right palm (13.4 mm), lock pick work door stand-in (9.8 mm), crowbar rest palm (3.1 mm) | Fit | `fit` worst penetration per action, stand-ins included |
| 8 | Cutter work: the left palm on the boss, fingers curled over the skirt, thumb on the glass (contract); the right fist on the knob; the cup and the cut circle readable beside or between the hands | Pose; stance yaw if needed | `fp_Cutter_Work_day`: cup and circle visible, no raised finger |
| 9 | Finger form: creases only on the dorsal side of a bent joint and only when bent (drive them by joint angle or bake bent and straight states), fingers taper toward the tip, joints wider than the shafts at game view, metacarpal heads under the pad | `armgeo.py`, normal bake | `SK_Player_Arms_A_hand_close_34` and `_clay`: no crease rings on straight fingers, knuckles read |
| 10 | Drill rest as ruling 6 (side carry, the contract's `dir`) | Pose, `heldtools` | `outside_Drill_Rest`: arm straight; `fp_Drill_Rest_*`: no drill or the handle at the very bottom |
| 11 | Drill work and crowbar work stances as ruling 6, if the integrator rules so | Stance table | `fp_Drill_Work_*`: arms 5 % or more, the bit entry visible; `fp_Crowbar_Work_*`: both fists whole |
| 12 | One exposure for the arms across the set: render the work frames at the phase's exposure (the showroom-calibrated day, night +2) as the game does, and light the stand-in rooms to their band instead of moving the camera's exposure; or render the work frames in Unity. Report glove mean and p10 in every `fp_*` | `review`, `build.work_exposure` | Glove mean in the work frames within the rest frames' range for the same phase |
| 13 | Day held fill sweep 0.2, 0.5, 1.0, 1.5 on the four rests: glove mean and p10 per value | `review.FILL_URP` | Table in METHOD; the integrator picks (ruling 6) |
| 14 | Pinch: thumb pad on the index pad, gap 2 mm or less (round 1 change 1, not measured in round 2) | `deform_pinch` | Gap in `metrics.json` and the picture |

### Debt to record, not a round

| # | Debt | Why it can wait |
| --- | --- | --- |
| D1 to D4 | As round 1 | Unchanged |
| D5 | Near-even arcs on the forearm in the studio close view | Not visible in any first-person frame |
| D6 | The held fill casts no shadows, so the fingers put no contact shadow on the tools | Unity's SSAO gives part of it; judge in Unity |

### Five pictures

| Picture | What it shows |
| --- | --- |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\art-review\Batch11_FirstPersonArms\round2\outside_LockPick_Work.jpg` | Weakest pose: both elbows at shoulder height, the left thumb straight out, a fist on the lock instead of a pen grip |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\art-review\Batch11_FirstPersonArms\round2\fp_Cutter_Work_day.jpg` | Regression: two fingers raised straight over the cup, the cup hidden, the black glove rendered as pale latex by the per-place exposure |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\art-review\Batch11_FirstPersonArms\round2\outside_Drill_Rest.jpg` | A 12 kg drill held at chest height with the arm lifted: the drill rest ruling |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\art-review\Batch11_FirstPersonArms\round2\outside_Crowbar_Work.jpg` | The pose that is right: two fists on the bar at the hip, elbows low; the standard for the rest |
| `C:\Users\jayme\source\repos\dry-run-wt\art-arms\Builds\art-review\Batch11_FirstPersonArms\round2\SK_Player_Arms_A_hand_close_34.jpg` | The model: the knuckle pad now reads as part of the glove; the fingers are still tubes with crease rings |

### Could not judge

| Item | Why |
| --- | --- |
| The glove's real value in the work places | The work frames are exposed per place, not per phase (4, change 12) |
| The work poses against the game's level and the contract's 10 mm gap | Stand-ins only; Unity measures the gap |
| Motion, idles, regrips | Static clips only |
| `T_Player_Arms_A_N` texel by texel | Not re-measured; judged in the frames only |
| The arms in Unity (import, 4-bone skinning, the held-view light) | Not imported |