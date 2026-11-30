# Brief: M6 art, level L1 (the block around the jeweller), step 4

Jayme, 30-11-2026: move on to making the map look good with many agents, one zone each. No reviewer agents: every
builder checks its own renders against the reference. The background must be filled in like the reference so the block
no longer looks as if it floats; it need not be detailed, but something must stand there.

## 1. Where you work

- Your worktree and branch are given in your prompt (`dry-run-wt\art-l1-<zone>`, `feature/M6-art-l1-<zone>`), cut from
  `feature/M6-art-l1`. Work only there. Other agents work in sibling worktrees at the same moment.
- Never touch another worktree, `main`, `feature/M6-slice` or `feature/M6-art-l1`. Never merge. Never start Unity.
  Blender in background mode only, never a window: the PC is in use.
- Do not edit `Tools/blender/drylib` (only the kit agent does) and do not edit `docs/level/L1_block.json`.

## 2. Read first (in your worktree)

| What | Why |
| --- | --- |
| `docs/ART_PIPELINE.md` sections 1 to 3 | Layout, build, export rules, material contract |
| `Art/Blender/Batch04_SecurityFittings/build.py` (skim) | The pattern of a batch and how `Tools/blender/drylib` is used |
| `docs/ART_BIBLE.md` sections 3, 4, 7, 8 | Palette, surface classes, budgets, names |
| `docs/level/L1_block.json` | Single source of truth: position, size, yaw, material note of every id. Axes x east, y up, z north, metres; origin on the pavement at the jeweller's corner. Blender (x, y, z) = level (x, z, y) |
| `docs/LEVEL_L1.md` sections 3, 11, 12, 17 | The block, boundaries, backdrop, zones |
| `Tools/level/overlay.py` | The camera maths of the concept image (`camera` in the JSON), reuse it for your comparison render |

## 3. Reference

The concept image is the authority for the look: shapes, materials, colours, wear, mood (overcast late afternoon, wet).
Views B, C, D decide only the sides it does not show.

Viewable copies in `C:\Users\jayme\source\repos\dry-run\Builds\l1-ref\`:
`concept_01_1600.jpg`, `view_B_1600.jpg` (far bank south), `view_C_1600.jpg` (west arm, north), `view_D_1600.jpg`
(east end), `L1_inventory_annotated_1600.jpg` (every id numbered on the image), `L1_site.jpg` (site plan),
`greybox\*.png` (the grey-box in Unity). Full resolution (2688 x 1520): `docs/reference/tutorial-surroundings/concept_01.png`
and `docs/reference/tutorial-surroundings-extra/`.

Crop into your zone before you model, and again when you compare:
`powershell -File C:\Users\jayme\source\repos\dry-run\Builds\l1-ref\crop.ps1 -Src <image> -X <px> -Y <px> -W <px> -H <px> -Out <jpg> [-MaxSide 1600]`
(leave X, Y, W, H out for the whole image). Only view images through such a JPEG: the PNGs are too large.

## 4. Rules

| Rule | |
| --- | --- |
| Own work only | Every model from a Python build script, `Art/Blender/<Batch>/build.py`. Nothing downloaded: no models, textures or HDRIs |
| Blender | `"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --background --factory-startup --python <build.py> -- <args>` |
| Shared GPU | Nine agents render at once: review renders at most 1280 px wide, low samples with denoising, no simulations |
| Sizes and places | From the JSON. If one looks wrong against the image, build it as the JSON says and report it |
| Export | One FBX per model in `Art/Export/<Batch>/`, named `SM_L1_<Zone>_<Name>`, pivots, axes, normals, UVs and faces per ART_PIPELINE 2 |
| Placement | `Art/Export/<Batch>/placement.json`: every instance with its model, inventory id, position in level coordinates, yaw and scale, so the Unity import places it without guessing |
| Collision | Not your concern, except: say in `placement.json` which models a person would bump into (`"solid": true`) |
| Night | The heist is at night. Every part that gives light in the image gets an emissive slot on the glowing part only |
| Brands | No real maker's name, logo or badge on anything |

## 5. Materials

Slot names are the contract (ART_PIPELINE 3). Use an existing slot where it fits. The L1 exterior slots below belong to
the kit agent (`feature/M6-art-l1-kit`), who builds them in `drylib/materials.py`. Until the kit is merged, make a
stand-in for a kit slot you need inside your own batch folder, under the same name, colour sampled from the image.
A new slot that only your zone needs: define it in your batch folder and list it in your report (name, albedo sRGB,
metallic, smoothness, what it is).

Kit slots: `Stone_Ashlar_Buff`, `Stone_Dressed` (heads, sills, copings, quoins), `Render_Buff`, `Render_White`,
`Brick_RedBrown`, `Slate_Roof`, `Clay_Ridge`, `Clay_Pot`, `Lead_Sheet`, `Timber_Painted_Dark`, `Timber_Painted_Light`,
`Glass_Window`, `Cast_Iron_Black`, `Stone_Flag` (sandstone paving), `Granite_Kerb`, `Stone_Quay` (quay wall blocks),
`Asphalt`, `Concrete_Slab`, `Boarding_Ply`, `Foliage_Autumn`, `Foliage_Green`, `Bark`, `Water_Canal`,
`Emit_Window_Warm` (lit window), `Emit_Lamp_Warm` (street and wall lamps).

Surface detail (brick courses, slates, paving joints, stains, moss) is material and vertex colour, not modelled piece by
piece, unless your prompt says a part is seen from arm's length.

## 6. Check your own work

There is no reviewer. Per round:

1. Render the zone from the concept image's camera (JSON `camera`, 2688 x 1520, render at 1280 wide) and from the eye
   points your prompt names (eye height 1.65 m), by day (overcast) and once by night with the emissive parts on.
2. Put each render beside the matching crop of the reference and look at both images.
3. Write down what differs and fix it. At least two rounds; stop when a third would change little.

Output of a round: `Builds/art-review/<Batch>/round<N>/` (not in git). Do not write a review document.

## 7. Deliver

- Commit in small steps and push your branch after every round, so nothing is lost if the session ends. Every commit
  message ends with the two trailer lines given in your prompt.
- Final report, under 300 words: head commit; models built with their ids, and ids not done; the paths of your final
  renders and side-by-sides; new slots; what still differs from the image; what you did not verify.
- If the PC cannot be reached or a tool will not load, stop and report that; do not work around it.