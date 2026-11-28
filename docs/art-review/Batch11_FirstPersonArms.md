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
