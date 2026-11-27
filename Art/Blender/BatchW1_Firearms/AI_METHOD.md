# AI base mesh to game model: the pistol test (batch W1, round 3)

Test asked for by the owner (27-11-2026): take one AI-generated mesh of the compact 9 mm pistol and make it
`SM_Weapon_Pistol_A` by script, to compare with the scripted round 2 pistol and decide the method for the nine W1
weapons. Script: `ai_pistol.py` (stages `prep`, `low`, `bake`, `assemble`), `run_ai.ps1`, `ai_before_after.py`.
Output: `Art/Export/BatchW1_Firearms/round3_ai/` (FBX and four 2048 maps); views and `metrics.json` in
`Builds/art-review/BatchW1_Firearms/round3_ai/`. The scripted round 2 FBX is untouched. The source GLB
(`Builds/higgsfield/pistol_tripo.glb`) is not in git, so the stages only rerun on a machine that has it.

## Result in numbers

| Item | Value |
| --- | --- |
| Length, height, barrel against the round 2 reference (185, 128, 102 mm) | 185.0 (0.0 %), 128.0 (0.0 %), 103.0 (+0.98 %) |
| Width (34 mm reference, not a 3 % figure) | 32.0 mm (-5.9 %) |
| Triangles LOD0, LOD1, LOD2 (default build) | 7 600, 3 798, 1 894; threaded barrel build 7 996 (budget 8 000) |
| Faults, all parts | 0 open edges, 0 degenerate faces; 4 non-manifold edges on the scripted magazine |
| Maps | `T_Weapon_Pistol_A_BC`, `_N`, `_MS` (metallic R, smoothness A), `_AO`, 2048, one atlas for the AI parts |
| Texel density | 6 500 px/m (ART_BIBLE 7 asks 1 024 px/m for props in reach; its own rule of one texel per pixel at 1080p and 75 deg gives about 1 790 px/m at 0.4 m, and the review framing at 0.24 m needs about 4 400 px/m) |
| Moving parts | slide 41 mm (held at 38), hammer 72 deg, trigger 12 deg, barrel tilt 1.56 deg, magazine 105 mm along the 20 deg grip axis |
| Mounts | `Mount_Muzzle`, `Mount_Optic`, `Mount_UnderRail`, `Mount_Magazine`; `Grip_R`, `Grip_L`, `Aim_Eye` |

## What is AI and what was rebuilt

Measured on the final LOD0 (`metrics.json`, `ai_share`):

| Share | Value |
| --- | --- |
| Surface carrying the AI shape and colour, all parts | 65.5 % (55 917 of 85 330 mm2) |
| Same, outer parts only (frame, slide, hammer, trigger) | 95.4 % |
| Triangles from the AI mesh | 4 360 of 7 600 (57 %) |
| High-resolution AI vertices moved onto a true flat by the clean-up | 394 527 of 2 196 356 (18 %) |
| High-resolution AI triangles cut away as melted small parts | about 9 % |

AI: the outer shape of frame, grip with its panels and checkering, trigger guard, dust cover with rail, slide body,
hammer and trigger, and the colour of all of them. Script: everything inside (barrel, hood, lug, spring, magazine
body and top round), the muzzle ring, magazine base plate, both sights with white inserts, decocker levers, slide
stop, takedown lever, pins, grip screws, optics plate, serrations (as a normal-map cut), markings, every cut that
makes the action work (barrel channel, ejection port, muzzle and guide-rod holes, optics pocket, magazine well).
The 95 % figure for the outer parts overstates how much of the AI was usable as delivered: 18 % of its surface had
to be pushed flat, and every small part a player looks at in first person was replaced.

## Steps

| # | Step | Automatic | Hand work in script (this weapon) |
| --- | --- | --- | --- |
| 1 | Import, turn, level on the slide's top line, scale to 185 mm, z-scale 0.952 below the dust cover for 128 mm | yes | choose the levelling band and the squash plane |
| 2 | Mirror in X | - | the generator put the ejection port on the left |
| 3 | Weld the 293 pieces (UV-seam splits; one closed component after a 0.0001 mm weld) | yes | - |
| 4 | Front sight raised 0.78 mm to the rear blade height | yes | - |
| 5 | Decimate to 300 k, voxel remesh at 0.15 mm into one watertight solid | yes | - |
| 6 | Measure the flats (histogram mode), snap vertices within 0.6 mm onto them | yes | which flats, which bands |
| 7 | Cut away melted sights, levers, front-strap lever | yes | one box per part, placed by eye from 0.1 mm grids |
| 8 | Split into slide, frame, hammer, trigger by side-profile regions (Manifold booleans) | yes | region outlines, from the grids |
| 9 | Script cuts: channel, port, muzzle and guide holes, optics pocket, magazine well (well fitted to the grip's own centre line) | yes | sizes and positions |
| 10 | Decimate to the part budgets, snap split planes and flats again, repair | yes | budgets |
| 11 | UV (smart project 72 deg, packed), bake normal, AO, edge mask and position from the cleaned solid, colour and metal/roughness from the AI textures | yes | - |
| 12 | Colour of removed parts flattened, edge wear, rubbed slide rear, albedo floor | yes | wear zones |
| 13 | Scripted internals and small parts, markings, LODs, FBX, metrics, views | yes | every part, as in build.py |

One full run of the stages takes about 6 minutes of machine time (prep 0.7, low 2.5, bake 1.2, assemble with views
1 min, Blender in background on the RTX 4090, shared with other jobs).

## Where the method broke

| Problem | Effect | What it took |
| --- | --- | --- |
| Wrong class | The generator made a hammer-fired DA/SA service pistol (decocker, ring hammer, slide stop) for a striker-fired compact | Kept; the model is now a different gun from the round 2 reference and the GDD's compact class. A new generation with a better prompt might fix it; not allowed in this test |
| Proportions | Frame 4 % too tall at 185 mm; ejection port on the wrong side; front sight 0.78 mm low | Scaled, mirrored, raised by script |
| Surface quality | Flats dented and lumpy, the AI normal map carries the dents, small parts melted (owner: "weird stuff, dents") | The whole clean-up pass (steps 6, 7, 12, 13); normal map baked from geometry, the AI normal map dropped |
| Booleans | Exact booleans on the raw mesh left hundreds of open edges | Voxel remesh first, then Manifold booleans |
| Decimation | 2-3 k triangles per part melt small features again and leave a few non-manifold edges | Snap after decimation, repair pass, small parts rebuilt by script |
| No inside | A fused shell: no barrel, spring, magazine, chamber | All internals scripted (as allowed) |
| Colour texture | Highlights are painted into the AI base colour (wet look); 15 % of the atlas texels saw no AI surface (split planes, cuts) and got a flat fill | Kept; would need a hand texture pass to remove the painted light |
| Material contract | A unique baked atlas does not fit ART_PIPELINE 3 (slot = tiling surface class) | New slot `Baked_Weapon_Pistol_A`; the Unity package needs a material per baked weapon |
| UV | Smart project on a decimated mesh gives hundreds of small islands (about 45 % packing) | Accepted; seams visible only close up |

## Time

This weapon took me about 2 hours of agent time from a measured GLB to the reviewed views, of which about 45
minutes were the clean-up pass after the owner's first look. Most of it was finding where the method fails, not
running it. A second weapon with the script in place: about 1.5 to 2 hours (new region outlines, cut boxes, flats,
scripted small parts and internals); the scripted round 2 builders took about the same per weapon.

## Expectation for the other weapons

| Weapon | AI good for | Must be rebuilt by script | Expected AI share of the outer surface |
| --- | --- | --- | --- |
| Snub revolver | Frame side profile, grip | Cylinder (true round, chambers, flutes), crane, ejector rod, barrel, sights: the parts a player looks at are all turned parts | about half |
| Pump shotgun | Wooden pump and stock (organic, the AI's strength), receiver outline | Barrel and magazine tube (true cylinders), pump travel split, bead, action internals | about half, most of it wood |
| Compact SMG | Receiver outline, grip | Rails (pic_rail), folding stock and hinge, charging handle, selector, magazine: many small controls that will melt | under half |
| Folding-stock rifle | Wood or polymer furniture, magazine curve | Stamped receiver flats, dust cover, rails, folding stock and hinge, barrels | about half |

## Conclusion

1. The AI base gives the overall shape, the grip, the checkering and a believable worn colour that the scripted round
   2 never reached; side by side at one scale it reads as a real pistol.
2. As delivered it is not a game asset: wrong class, wrong port side, dented flats, melted small parts, painted-in
   light, no inside. Every part a shooter looks at in first person (sights, levers, muzzle) had to be rebuilt.
3. After the clean-up about two thirds of the final surface is still AI, but a fifth of that had to be pushed flat;
   the internals, controls and every moving interface are script.
4. The cost per weapon is about the same as the scripted method (1.5 to 2 hours of agent time) plus a generation,
   and it fails worst on turned and machined parts, which the revolver, SMG and rifle are full of.
5. Use it as a hybrid where the AI's strength lies (grips, furniture, organic outer shells) on top of scripted
   mechanics; do not expect it to replace the scripted builders for the metal.

## Not verified

- Nothing was imported into Unity: axes, LOD children, material slot mapping and the baked maps in URP are unchecked.
- The texel density figure assumes the review framing; the viewmodel field of view and eye distance are still open
  (GDD 15.13).
- Mount seating against W2 models (0.5 mm rule) cannot be checked: W2 does not exist.
- Reference figures are the round 2 ones from memory (Glock 19 class), not checked against a published source.
