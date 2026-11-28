# Weapon method (BatchW1 round 4 onward, amended for round 5)

How a first-person weapon is built in this repository: a scripted high poly baked onto a scripted low poly, one
atlas, wear from the bake masks, reviewed from the eye that plays it. Proven on `SM_Weapon_Pistol_A` (rounds 4 and
5); the other weapons are built from this file. Decision of 27-11-2026: Blender, by script, copying the real weapon as
closely as published figures allow; no AI meshes, no downloaded models or textures.

## 0. Round 5 rules (the eleven method changes of the round 4 review)

These come from `docs/art-review/BatchW1_Firearms.md`, round 4, question 3; where this summary and the review differ,
the review wins. Each rule names the code that enforces it. They hold for every weapon of the fan-out (revolver,
shotgun, rifle, SMG, replica) and override anything older in sections 1 to 10.

| # | Rule | Enforced by |
| --- | --- | --- |
| 1 | **Framing first.** Weapons use the held tools' separate viewmodel field: **55 deg vertical**, world camera stays 75. Handgun `Aim_Eye` **0.30 m** behind the rear sight; long guns put `Aim_Eye` at the real cheek weld on the stock. Every weapon's review set renders `fp_hip`, `fp_aim`, `fp_aim_detail` at that framing, plus `fp_aim_night` (room lights and light walls off, one 4000 K torch-coloured light at the chest) and the old 75 deg / 0.40 m pair `fp_hip_75`, `fp_aim_75` for comparison. Integrator ruling of 28-11-2026 | `FRAMING` in the weapon script; `fpview.first_person(..., night=True)` |
| 2 | **One table of real finishes** (`drylib/finishes.py`): nitride, black oxide, blued, parkerised, stainless, aluminium (anodised, bare), polymer, rubber, walnut, laminate, brass, copper, bare steel, marking. A weapon's classes are made with `finishes.classes()` from finish names; a class may be darker than its finish, never lighter, never with a colour cast the finish lacks; steel is told from polymer by smoothness. **Readability comes from light, never from a lighter finish**: a dark face that renders black is lit (review room, in the game a viewmodel fill light and reflection probe), its albedo is not lifted | `finishes.check` raises at build time |
| 3 | **Soft forms are lofts through measured sections.** Every grip, stock, frame blend and fore-end: `HS.loft` through 15 or more sections (pistol grip), each section from a table of measured widths and strap offsets along the grip axis (smooth Hermite interpolation through the table, so the loft's rails have no kinks), curves faired with `HS.fair`. The side and top outlines are traced at scale from photographs of the real weapon in a scratch folder outside the repository (an overlay the builder looks at; nothing from outside is committed) and the overlay is checked before the bake. A builder who may not fetch photographs states that the overlay was not done | the parts file's section tables (`pistol_parts.GRIP_HW`, `SWELL_B`, `SWELL_F`, `GRIP_T_HI`); the overlay is a manual step with no code in the repository (round 5: not done, no photographs fetched) |
| 4 | **Wear only brightens metal edges.** Edge wear and scratches never leave a texel darker than before them (checked per texel, repaired, counted); grime on metal is a smooth occlusion film at most 45 %, never broken up (broken grime on a crown reads as chips); classes with `grime=False` (crown ring, feed ramp) get none; wear on the edges a hand and holster touch, visible at 0.5 m | `wear.compose` (`_wear_rule` in metrics) |
| 5 | **Minimum segments by size** for anything visible in first person: 24 for any circle of 8 mm or more, 16 for smaller holes, pins and screws; every curved outline, lathe profile, sweep path and loft rail sampled finely enough that no chord stands more than 0.08 mm off the curve on the low poly (0.28 px at 3.5 px/mm), 0.03 mm on the high poly. A violation fails the build with the part, primitive and count needed | `hardsurface.RuleSolid`, `SegmentRuleError`; `HS.fair`, `HS.arc_segments`, `HS.circle_segments` |
| 6 | **Flat-normal build check.** On every planar region of a high poly (coplanar faces within 0.5 deg, wider than 1 mm), the shading normals are set to the region normal after the bevel, and checked: every loop within 1 deg, else the build fails. Traces and removes the diamond shading a boolean's slivers leave | `hardsurface.flatten_planar_normals`, `flat_normal_check` in `finish_machined` |
| 7 | **Seams by rule and 60 % packing.** Every hard edge of the low poly (over 60 deg, open, or a slot border) is a seam; each planar or gently curved group (all faces within 60 deg of its mean normal) is one island (conformal unwrap); bands and shells (barrel, lathe parts, grip loft) are cut by smart projection inside their group. Margin 4 px at 2048 (bled 12 px after the bake). Target 60 % of the sheet inside islands. Long guns: islands by importance (receiver and the parts near the eye 1.5x, stock 0.7x) or a second 2048 sheet, decided per weapon and written in its metrics | `bake.unwrap_seams`; `atlas_used_pct` in metrics |
| 8 | **Walnut and stamped sheet are proven on samples before a weapon uses them**: a 10 cm walnut block (grain along the axis, oiled smoothness, checkering by displacement) and a 10 cm stamped sheet panel (thickness from a profile, one pressed rib, two rivets), each built, baked and rendered by the same code a weapon uses | `samples_r5.py`; `finishes.walnut_albedo`; review images `sample_walnut_*`, `sample_sheet_*` |
| 9 | **One owner of `Tools/blender/drylib/`** during the fan-out: the weapons branch `feature/M6-art-weapons`. Builders put weapon-specific code in their own `<weapon>_parts.py` and `<weapon>.py`, keep their own scratch folder (`Builds/tmp_<weapon>`) and review folder, and propose a shared-module change to the owner, who makes it and re-runs the pistol after each one. Copies of drylib modules in other worktrees are not edited | this rule; review of each shared change |
| 10 | **Standard review-set checks.** Every view records, from its own extra renders: the subject in frame and unblocked (`occlusion`: the share of the subject part's own pixels that are front-most; a close view needs 90 % or more), the exposure on the subject's pixels (`subject_clip_pct`: pixels of the gun at 250 or more in any channel; 0.1 % or less, else the view is re-rendered half a stop darker, at most twice), and labels laid out clear of the gun and the title | `fpview.install_checks` (wraps `render.render`), `fpview.subject_stats`, `fpview.Checks`; `annotate_r5.py` label test (`annotate.json`) |
| 11 | **One Unity import of the pistol before or beside the fan-out** (by the Unity package owner, not by the weapon builders): axes, scale, LOD children, the slot, the normal map under Unity's tangents, the viewmodel camera at 55 deg and its light. A fault there would otherwise be built nine times | the integrator's Unity package; not done in this branch |

Files of the pistol, to copy for a new weapon (round 5 files; the round 4 scripts `pistol_r4.py`, `annotate_r4.py`,
`run_r4*.ps1` stay for the record and build round 4 only from commit `f1c6b85`):

| File | Role |
| --- | --- |
| `pistol_parts.py` | The weapon's parts as construction functions, its material classes (from `drylib.finishes`), section tables and key dimensions |
| `pistol_r5.py` | Stages `build`, `bake`, `export`, `views`, `metrics` (+ `preview` working views); the parts table (pivots, motion, explode, finish per part); `FRAMING`; published figures with sources |
| `annotate_r5.py` | System Python + Pillow: title and dimensions on the elevations (labels tested against the gun's mask), maps sheet, clay beside textured, round 4 against round 5 |
| `samples_r5.py` | The walnut and stamped-sheet samples (rule 0.8) |
| `run_r5.ps1` | Detached runs of one or more stages (a remote shell call must return in about 2 minutes) |
| `Tools/blender/drylib/finishes.py` | The finish table and `walnut_albedo` |
| `Tools/blender/drylib/hardsurface.py` | Construction, exact cuts, machined and moulded finishing, displacement, low-poly finishing, faults |
| `Tools/blender/drylib/bake.py` | Unwrap, two-cage per-pair bake, checks, curvature, map I/O |
| `Tools/blender/drylib/wear.py` | Class albedo, grime, holster rub, edge wear, scratches; albedo and metal rules |
| `Tools/blender/drylib/weapon.py` | Assembly of finished parts with LODs, scale and two-stage motion, FBX export |
| `Tools/blender/drylib/fpview.py` | Review room lit for dark steel, first-person views from `Aim_Eye`, clay and wire materials |

Nothing in `geo.py`, `rig.py`, `materials.py`, `render.py`, `review.py`, `rig_review.py` or `export.py` changed:
batches 01, 02, 04, 05 and 08 are unaffected (the new modules only import from them).

## 1. Research first (facts only)

1. Pick the real class and one example. Fetch the maker's specification table (overall length, height, width, slide
   or receiver width, barrel, sight radius, trigger distance, capacity) and the cartridge's C.I.P./SAAMI page.
   Record every figure with its URL in the build script's docstring and in `PUBLISHED` (value, source). Save nothing
   from the internet.
2. Write down what is not published but follows from the construction (slide height, port length, barrel diameter,
   magazine section) as such in `metrics.json` (`_not_published_built_from_construction`).
3. When a published figure does not say what it measures, find the definition that makes it agree with a known
   case, write that definition into `PUBLISHED` and the metrics, and build to it. Round 4: "22 deg grip angle"
   (American Rifleman, "All In The Grip"; gunmagwarehouse.com gives the same 22 against the M1911's 18, neither
   defines the line). On the M1911 the flat mainspring housing runs with the magazine, so its 18 is both lines; the
   class's extra 4 deg are the backstrap. Built: magazine axis 18 deg, backstrap 22.0 deg from the bore perpendicular
   (`pistol_parts.nb`), the butt 0.7 mm behind the tang (length 185.7 against 185). Measure angles with rays that
   cannot hit another part: a ray at z -90 mm passed under the grip and hit the floor plate (it read 12.6 deg).
4. When two published figures disagree with geometry, build to the hard ones (maker's table) and report the other
   with its built value.

## 2. Construction: one function per real part, run twice

```python
from drylib import hardsurface as HS
def slide(c):                      # c: HS.Construction, coordinates in mm, assembly frame
    c.S.prism(section_xz, y0, y1, "Steel_Slide", plane="xz")      # body from its real cross-section
    k = c.cut()                                                    # every cutter: exact boolean
    k.prism(port_outline_xy, z0, z1, "Steel_Slide", plane="xy")   # ejection port, serrations, optics cut ...
    if c.hi:                                                       # detail only the normal map carries
        c.after.text("9x19", 2.6, origin, right, up, 0.05, "Steel_Marking")
```

- Frame: origin on the bore axis at the breech face, +Y muzzle, +Z up, +X shooter's right (Unity +Z, +Y, +X).
- Bodies from real sections and profiles: `prism` (side outline or cross-section), `lathe` (barrels, rods, cartridges),
  `sweep` (trigger shoe, guard bars), `HS.loft` through sections (grip, magazine), `HS.helix` (springs).
- `c.hi` / `c.n(hi, lo)`: segments and detail per level. The low poly is the same construction with fewer segments
  and without the cuts the normal map carries (pin outlines, screw holes, guard grooves, lettering, rifling).
- Material class = the slot name of every body (`Polymer_Frame`, `Steel_Slide`, `Paint_White`, ...): the high
  poly's slots become the class (ID) map.
- Separate physical pieces that do not move (sights, cover plate) are separate constructions in the high poly
  (their seats are cut) and one construction in the low poly (unioned, no seats): see mistake 3.

## 3. High poly

| Finish | Call | When | Round 4 values |
| --- | --- | --- | --- |
| Machined | `HS.finish_machined(obj, width_mm, 3, 30)` | Steel: every edge over 30 deg gets a 3-segment round, then face-area weighted normals | slide 0.45, barrel 0.35, plate 0.3, controls 0.2 to 0.25 mm |
| Moulded | `HS.finish_moulded(obj, voxel_mm)` | Polymer: voxel remesh + 4 smoothing passes; every edge and every junction between bodies gets one soft radius (2 to 3 voxels) | frame 0.2, trigger 0.12, magazine 0.14 mm |
| Displacement | `HS.displace(obj, fn)` | Real geometry on the dense moulded mesh: grip texture, parting lines | square pyramids 1.05 mm pitch, 0.22 high; 0.05 mm parting line |
| Slots after remesh | `HS.assign_slots(obj, fn, mats)` | The remesh drops slots: assign by position (grip zone, inlays) | |
| Inlays | separate construction, `finish_machined`, `HS.join_objects` | Steel in polymer (pins, serial plate) | |

`finish_machined` first merges the coplanar triangles the booleans leave on a flat (`dissolve_limit` 0.5 deg, material
delimit), then bevels. It falls back to a fine remesh and transfers the slots by nearest face when the bevel leaves
open or non-manifold edges (reported as `remesh_fallback`; round 4: slide stop, recoil spring, top round).

## 4. Low poly

`HS.finish_low(obj)`: weld, drop slivers, triangulate (the bake and Unity must see the same triangles). Budget 8,000
triangles LOD0 for the default build; LOD1 and LOD2 by `HS.decimate_copy` at 50 and 25 % (ART_BIBLE 7), as
`<Part>_LOD1`, `_LOD2` children. Every moving part is its own object with its origin on the real pivot
(`HS.set_pivot`).

Rules that the bake checks enforce:
- Section points lie on the corner arcs (`rrect`, never an arc-length resample): the low poly may lie inside the high
  by at most r (1 - cos(step / 2)).
- No hidden faces: pieces that touch are unioned in the low poly (one construction).
- No acute concave notches the high poly fills with a fillet deeper than the cage (feed ramp floor, guard joint).

## 5. Bake (one atlas)

```python
BK.unwrap(lows, angle=50, margin_px=8,                 # smart projection, one texel density, 8 px gaps,
          boost={"Slide_lo": (sight_pred, 3.0)})       # hard edges = island borders over 20 deg, weighted normals;
                                                       # boost: faces whose vertices pass the predicate get 3x
                                                       # density (sights: the white U and dot are 0.95 mm features)
maps, rep = BK.run(pairs, out, "r4", CLASS_NAMES, cage_mm=0.35, ray_mm=2.5, cages=per_part, wide_cage_mm=1.5)
BK.merge_wide(maps, ids)                               # tight cage unless it points inward and the wide one not
flat = BK.flatten_rest(maps, ids)                      # still inward under both: low-poly normal, counted unusable
chk, inward, unusable = BK.checks(maps, ids, count, normal_png=<saved 8-bit map>, flattened=flat)
```

- Pairs: each low part baked only from its own high part, in a ray scene that holds only that pair (other objects
  hidden from render: also 10x faster than baking with the whole weapon visible).
- Passes: tangent normal (tight and wide cage), AO node with only-local (4 mm), bevel-node edge mask (0.6 mm),
  position, class ID, hit mask. 2048 px. Bake margin 3 px (under half the 8 px pack gap), the rest of the padding is
  bled from the finished maps.
- Cage per part: above the largest gap between low and high, below half the narrowest groove (slide serrations
  1.7 mm: 0.35; elsewhere 0.6).
- Checks (fail the build): `inward_texels` 0 on the saved 8-bit map (blue below 127), `unusable_pct` (missed, overlap,
  flattened) at most 3 %. Debug images `Builds/tmp_r4/bake/check_inward.png`, `check_unusable.png`; per-part counts
  and the position of every inward cluster in `bake.log`.
- `--reuse` re-runs the composite on the saved bake (`maps.npz`) without baking.

## 6. Material

One material per weapon, slot `M_Weapon_<Name>` (round 3 ruling: first-person weapons only), maps
`T_Weapon_<Name>_BC` (sRGB), `_N` (OpenGL tangent), `_MS` (metallic R, smoothness A), `_AO`, plus `_Curvature`
(authoring). `wear.compose` on the class map:

| Layer | Mask | Effect |
| --- | --- | --- |
| Base | class | albedo inside the art bible's range, value noise 3 %, no light |
| Grime | 1 - AO | darker, rougher, 60 % less metallic in recesses |
| Holster / hand | real-space region callable | metal polished lighter and smoother (slide front, barrel hood, muzzle), polymer satin |
| Edge wear | bevel mask x breakup x region | metal to bare steel `#9A9DA1`, polymer to scuffed grey |
| Edge wear breakup | real-space fBm in 4 mm cells | 1.6 mm cells read as a dotted line along every edge |
| Scratches | thin real-space streaks along the draw | slide flanks only (|x| > 11 mm), frame dust cover, magazine; never the rear face the player looks at |

Held after compositing: metallic 0 on non-metals, non-metal albedo luma 40 to 235, metal not below its class floor.

## 7. Views and checks

`views` renders, from `Aim_Eye` (eye distance and field of view stated in `metrics.json`): `_fp_hip`, `_fp_aim`,
`_fp_aim_detail` (20 deg); elevations left and right with the 100 mm bar (dimensions drawn by `annotate_r4.py`),
top, rear, front, three-quarter front and back, action open (side, port, front), magazine out and its top, muzzle,
threaded barrel, exploded, silhouette, low-poly wireframe, clay high beside textured low, maps sheet, comparison with
earlier rounds at one scale. The review room (`fpview.review_room`): plaster walls, three 4500 K battens (one behind
the eye), a frosted window panel ahead-left (the long highlight on the slide's top chamfer and left flank), a light
wall ahead (the background the sights are read against), a light wall behind the shooter (what the slide's rear face
reflects) and a dark door leaf on the right (a darker reflection on the right flank). A dark metal face facing the
camera reflects what is behind the camera: with nothing lit there it renders black whatever its maps say.

Look at every image before handing over (lesson 5).

## 8. Mistakes made on the pistol and how they were caught

| # | Mistake | Caught by | Fix |
| --- | --- | --- | --- |
| 1 | Bevel modifier with harden normals left big triangle shading patterns on the slide flats | preview clay render | no harden normals; face-area weighted normals after the bevel |
| 2 | 1.0 mm cage: in 1.7 mm serrations the ray started past the opposite wall and hit its back (38 % of a groove inverted) | inward check, debug image | per-part cage; serrated slide 0.35 mm |
| 3 | Hidden faces (cover-plate recess floor, sight dovetail) baked inverted: their cage started inside another piece | per-part inward report + position of the cluster | pieces unioned in the low poly, seats cut in the high poly only |
| 4 | Arc-length resampled sections cut the magazine's 3 mm corners by 1.4 mm: whole corner islands inverted | inward cluster at the magazine corners | points on the corner arcs |
| 5 | Ribbed low-poly spring inside the high-poly coil; rays through coil gaps missed | unusable share (26 % of the spring) | low spring = envelope cylinder; high poly gets a core |
| 6 | Acute concave notches (feed ramp floor into the lug, guard joint) | inward clusters after both cages | moved the cut out of the lug; guard rear inside the grip |
| 7 | Baking with every high poly visible: 16 minutes | bake log timings | one pair per ray scene: under 4 minutes |
| 8 | Removed-material remesh lost the class slots (cartridge brass and copper became one class) | ID map | slot transfer by nearest face |
| 9 | Slide rear face pure black in `_fp_aim_detail`: a dark metal face pointing at the camera mirrors what is behind the eye, and nothing was lit there | looking at the aimed view | The cure is the light behind the eye (a batten and a light wall in the review room; in the game a viewmodel fill light and reflection probe). Round 4 also lifted `Steel_Slide` to `#50545A`: that was a side effect and wrong (blue-grey slide in every other view, review round 4 item 1); round 5 puts the finish back (`finishes.nitride_black`) and the rule 0.2 forbids it |
| 10 | Frame rendered lighter than the slide in every studio view (polymer `#35373A`, slide near black) | side by side with the real class | polymer `#2D2F32` (luma 47, above the 40 floor); the contrast is now matte polymer against satin metal |
| 11 | See-through outline in `_silhouette`: the takedown lever slot went through the frame and the lever plates left 0.2 mm round it | silhouette | a recess per side and a shaft hole instead of a through slot |
| 12 | Empty port with the slide locked back | `_action_open_port` | top round moved forward under the feed ramp, a feed cut in the frame ahead of the well; port 32 mm |
| 13 | Ragged, polygonal bore and crown end-on (14 segments) | `_muzzle`, `_action_open_front` | 24 segments for bore, crown and barrel; 28 for the slide's muzzle opening; 12 for the guide rod |
| 14 | Edge wear as white dashes; scratches across the rear face | `_muzzle`, `_fp_aim_detail` | breakup 4 mm cells, metal wear 0.8; scratches on flanks only |
| 15 | Grip angle 18 deg against a published 22 | metrics | definition found (section 1.3) and built |
| 16 | Round 4 slide and barrel lifted to blue-grey (`#50545A`, `#5A5E63`) to cure a black rear face that was a lighting matter | review round 4 item 1 | the finish table (rule 0.2): nitride `#37383A`, black oxide `#363739`, polymer `#383838`; the review room's light behind the eye stays |
| 17 | Diamond shading on the high-poly slide flanks | `flat_normal_check` (rule 0.6): 9.65 deg on the slide's planar regions after the face-area weighted normals | the weighted normals of the slivers a boolean leaves still tilt a flat's corners; custom normals set to the region normal: 0.44 deg |
| 18 | Crown read as chipped in round 4 and still as a dotted ring in round 5's first run | `muzzle`, `action_open_front` crops | three causes: broken-up edge wear on the muzzle edges, broken-up holster rub, and a 0.65 mm face only three texels wide. Edge wear off on the muzzle face, crown radius and the slide's muzzle and guide-rod holes; rub on the barrel front 0.3 (was 0.7); the crown at 3x texel density (`unwrap_seams` boost); rifling stops before the crown cone |
| 19 | `top` read silver and showed 67 mm of the gun | the image | the overhead strip light sits in the mirror direction of every flat seen from above: off for that view; camera turned 90 deg so the gun lies along the frame |
| 20 | Samples laid flat rendered near white | `sample_*_34` | every studio light falls straight on an upward face: samples stand on edge, the worked face to the camera side, as a receiver flank is seen |
| 21 | Smart projection: 538 islands, 46 % of the sheet | atlas metrics | seams by rule (rule 0.7): 372 groups, 57 % (60 % on round 4's low poly at 4 px; the target is not met on round 5's) |
| 22 | Elevation title rendered into the 3D scene collided with the dimension lines; the trigger-distance label sat on the grip | `annotate.json` label test | title drawn in the image corner; trigger distance drawn under the gun with leaders up to z -40; every label box tested against the gun's mask |
| 23 | Slide's median albedo above the frame's in the first round 5 run (60 against 56) | `materials` in metrics | the holster rub had a 0.25 floor over the whole slide: rub only on the front flanks |

## 9. What the other weapons need beyond the pistol

| Weapon | Beyond the pistol |
| --- | --- |
| Revolver | Cylinder as a lathe with six chamber bores and flutes (cutters) on its own pivot on the crane; crane hinge; top strap and frame window as one outline with fillets (moulded finish is wrong: forged steel, use `finish_machined` with 0.6 mm); hammer spur checkering by displacement on a densified region; ejector star; rotation indexing in the parts table (72 deg for 5 shots); speedloader mount on the cylinder rear face. Bake: flutes are narrow concave grooves: cage under half the flute width |
| Pump shotgun | Long parts: the 2048 atlas at one density gives about 1,900 px/m for a 0.6 m gun; give the receiver and pump their own islands at 1.5x and the stock at 0.7x, or a second sheet; walnut needs a wood class (grain by real-space noise stretched along the stock axis, oiled smoothness), checkering by displacement; shell carrier and bolt as parts with travel; bead sight; the pump rides a two-tube motion |
| SMG | Stamped or machined receiver with many small controls: controls as separate constructions on real pivots (selector detents in the parts table); folding stock hinge; Picatinny top and under rails: slot pitch 10.01, width 5.23 (Wikipedia) cut by one loop of cutters; magazine with a curve: loft along a curved axis; threaded muzzle mount |
| Rifle | Stamped sheet receiver: thickness from a profile, rivets as inlays, dust cover as a separate part; wood or polymer furniture as moulded or wood class; gas tube and front sight block; folding stock hinge; two barrels (41.5 and 21 cm) as options; atlas density as the shotgun |
| All | Copy `PUBLISHED` with sources; keep every check; review from `Aim_Eye` at the game's 75 deg first, product views second |

## 10a. Round 5 result (pistol), measured on the last run

From `Builds/art-review/BatchW1_Firearms/round5/metrics.json` (copy in `Art/Export/BatchW1_Firearms/round5/`):

| Item | Round 4 | Round 5 |
| --- | --- | --- |
| Triangles LOD0 / LOD1 / LOD2 (budget 8,000) | 4,988 / 2,490 / 1,236 | 7,752 / 3,874 / 1,930 (threaded barrel build 7,976). The segment rules cost about 2,800 triangles; the cartridge's extractor groove is high-poly only and the low grip has 21 rings, to keep the threaded build inside 8,000 |
| Dimensions | as round 4 | length 185.2 (+0.1 %), slide 174.3, width 33.6 (-1.2 %), slide width 25.5, height 127.6 (-0.3 %), sight radius 157.0, trigger distance 69.5 (-0.7 %), barrel 102.0 |
| Grip angle on the backstrap rays (z -50, -85) | 22.0 deg | 21.5 deg: the backstrap LINE is still built at 22.0; the palm swell (1.1 mm at t 38) bulges the upper ray point back. Front strap 18.1 deg |
| Bake | 0 inward, 0.19 % unusable | 0 inward, 0.145 % unusable, 629 texels flattened |
| Atlas | 45.6 %, smart projection, 8 px | 56.7 %, seams by rule, 4 px (target 60 % not reached); slide 4,752 px/m; sights and crown 3x |
| Finish (albedo luma median, sRGB) | slide class `#50545A` (lifted), frame `#2D2F32` | slide 56.0, barrel 55.9, frame 56.0: the slide no lighter than the frame |
| Flat-normal check (slide) | not measured | 9.65 deg before, 0.44 after (limit 1.0) |
| Wear rule | dark crown notches | 0 texels darker than before edge wear or scratches |
| Grip sections | 15 rings, straight straps | 35 (high) and 21 (low) rings from the section tables |
| View checks | none | gun-pixel clipping 0.1 % or less on every view (re-rendered darker where needed: `exposure_stops_down` per view); `magazine_top` round 95 % unobstructed; dims labels clear of the gun |
| First person | 75 deg, eye 0.40 m | 55 deg viewmodel, eye 0.30 m (+ dark-room view, + the 75 deg pair) |

Samples (rule 0.8), same bake and wear code, one 1024 sheet each: walnut block 92 triangles low, 0 inward, 0.001 %
unusable, 78.8 % atlas, 7,182 px/m; stamped sheet 2,912 triangles low, 0 inward, 0.001 % unusable, 82.3 % atlas,
8,258 px/m. Images `sample_walnut_{34,close,clay}`, `sample_sheet_{34,close,clay}` in the round 5 review folder.

What the samples prove and what they do not: displacement checkering at 20 lpi reads as cut checkering at 5 cm, the
border groove reads; the grain follows the block's axis and shows figure on a face; a pressed rib with its run-out,
the sheet's thickness at its edge and dome rivets come from one profile loft and two lathes. Not proven: walnut
under the game's light (the colour reads warmer than oiled walnut in the studio), end grain (the block end shows the
rings only faintly), a rib that turns a corner or meets a flange, rivet heads set into a dimple, and a stock-sized
loft. Builders of the shotgun and rifle start from `samples_r5.py`, not from scratch.

## 10. Round 4 result (pistol) and the limits of the method

Measured on the last run (28-11-2026, `Art/Export/BatchW1_Firearms/round4/metrics.json`):

| Item | Value |
| --- | --- |
| Triangles LOD0 / LOD1 / LOD2 | 4,988 / 2,490 / 1,236 (threaded barrel build 5,180); budget 8,000 |
| Dimensions against the maker's table | length 185.7 (+0.4 %), slide 174.3 (+0.2 %), width 33.6 (-1.2 %), slide width 25.5 (0), height 127.6 (-0.3 %), sight radius 157.0 (0), trigger distance 70.5 (+0.7 %), barrel 102.0 (0); grip angle 22.0 deg on the backstrap |
| Bake checks | 0 inward texels, 0.19 % unusable (limit 3 %), 512 texels flattened to the low-poly normal, 274 from the wide cage |
| Atlas | 2048 px, 45.6 % of the texels inside islands, 4,294 px/m on the slide (first-person ruling: 2,048 or more); sights 3x |
| Run time | build about 30 s, bake about 4 min (pairs one at a time), export, views (23 renders) and metrics about 2 min, on the RTX 4090 |

Limits, honestly:

| Limit | Why | What would change it |
| --- | --- | --- |
| Reads as a clean, correct, scripted model, not a hand-sculpted hero weapon | every surface is a prism, lathe or loft from sections; the class's soft transitions (Gen5 front strap curve, flared magazine well lip, thumb rest, the frame's moulded shoulders under the slide) are flats with a 0.2 mm moulded radius | more sections per part (the grip as a loft of 15 measured sections is the pattern), or a person for the final finish (round 3 ruling) |
| Atlas use about 46 % | smart projection makes many small chamfer islands and the 8 px gap round each costs space | hand-made seams per part (flats as single islands), then a tighter pack |
| High-poly slide shows diamond shading in `_clay_high` | not traced to a cause in this round; the baked slide flanks show no trace of it in the textured views | inspect the high-poly custom normals on the flank |
| First-person views at the game's 75 deg show the pistol small | eye 0.4 m behind the rear sight, as `Aim_Eye` says | a viewmodel field of view or eye distance: a design decision (round 1 point 3) |
| Nothing imported into Unity | the pipeline stops at the FBX | the Unity package: import, slot mapping, the normal map under Unity's tangents |
| The 21.2 mm rail width and every "not published" dimension are from knowledge of the construction | no published source fetched | measure a real example or find a drawing |
