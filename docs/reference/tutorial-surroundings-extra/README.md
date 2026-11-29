# Tutorial surroundings: extra references for the sides the concept image does not show

Three views from the ground, generated from `docs/reference/tutorial-surroundings/concept_01.png` as the reference
image (same place, weather, materials and mood).

- **Status:** approved by Jayme on 29-11-2026 as references for the unseen sides of the tutorial level. View B is his
  favourite ("the best one, the railway bridge is visible").
- **References only:** nothing from these images goes into the game. Every asset stays own Blender work.
- **Used in:** `docs/level/L1_block.json` (entries with `source` `view_B`, `view_C`, `view_D`), `docs/LEVEL_L1.md`
  section 12.1.

| File | View | What it decides |
| --- | --- | --- |
| `view_B_far_bank_south.png` | Eye level, back to the shop window, looking south across Quay Road | The far bank straight opposite the shop: towpath, two three-storey red-brown brick warehouses with arched doors and wall lamps, a gap with trees, the backs of a terrace with brick garden walls down to the water, a moored narrowboat; at the left the railway viaduct continues across the canal on arches |
| `view_C_west_arm_north.png` | From the bus shelter, looking north along Canal Side | The far bank along the west arm (warehouse with hoist beams, towpath, narrowboat, trees) and the north end of the water: a low humpback brick bridge that closes the view |
| `view_D_east_end.png` | From the quay corner, looking east along Quay Road | The east end: the canal passes under a second, lower arch of the same viaduct, the quay and its railing run on to the viaduct, and a tall plain brick building rises straight from the water |

## Rules for using them

- `concept_01.png` and the layout stay the authority for everything `concept_01.png` shows. These views decide only what
  stands on the sides it does not show.
- Known conflicts, resolved for `concept_01.png`: in view D the cars stand nose to the railway (the bays stay along the
  quay); in view C the quay walkway runs on past the roadworks (the mesh panel that closes it stays); any church in
  these views is ignored (the church stays behind the block).
- The bend of the canal, where the south and the west far bank meet, is on no image: view B's warehouses are carried
  round the corner until they meet view C's.
- The images are not geometrically consistent with each other or with the plan. Content, style, storey counts and
  rough proportions come from them; positions and sizes in metres are the layout's.
- A fourth view, from the shop door, was rejected (church on the wrong side, a car where the concept image has none).
  It is not a source and is not in the repository.

## How they were made

Higgsfield, GPT Image 2.6, medium quality, 2k (2688 x 1520), with `concept_01.png` as the reference image. Four images
were generated (the three here and the rejected one) for 7 credits in total. The prompts were written by the
integrator in the chat session and are not recorded here; each asked for one view of the same block from the ground,
as described in the table.
