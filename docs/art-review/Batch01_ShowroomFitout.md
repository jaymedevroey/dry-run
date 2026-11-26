# Batch01_ShowroomFitout: art review

Reviewer: separate agent, against `docs/ART_BIBLE.md` (sections 9.1 and the "Outside" columns void, `ART_PIPELINE.md`),
GDD 3 and 14. Material: `Builds/art-review/Batch01_ShowroomFitout/round1/` (contact sheet, 6 set shots, 24 model views,
`metrics.json`, `build.log`). Image names below are that folder's JPGs.

## Round 1 (26-11-2026)

**Batch verdict: rework.** Every footprint matches the builder and every model is inside budget, but the room does not yet
read as a jeweller: it reads as an empty office with two 3 m veneer walls, the shop entrance reads as a service door, the
consultation table reads as a cabinet, and the showcase door has no handle (ART_BIBLE 7: "a visible handle" at 2.5 m).

### Verdicts

| Model | Verdict | Main reason |
| --- | --- | --- |
| SM_Case_Counter_A | rework | The staff side (drawers, sliding doors, ratchet locks: the only interactable side) is in no image; the locks show only as dark tabs through two panes in `SM_Case_Counter_A_close` |
| SM_Case_Island_A | rework | Same: the north (staff) side with cupboards, sliding doors and lock is in no image; `SM_Case_Island_A_close` shows the lock as a 1 to 2 px dot through the glass |
| SM_Case_Tower_A | approve | Credible vitrine: hinged glass door on patch fittings, lock patch, cupboard with cam lock, canopy, feet; the door side is the camera side in `SM_Case_Tower_A_close` and the lock patch reads |
| SM_Counter_Sales_A | rework | Reads as an office sideboard (`SM_Counter_Sales_A_34`, `set_showroom_day`): no till, no card terminal, no display pad, empty shelves in the till bay |
| SM_Case_Window_West | rework | A 3.2 x 3.0 m flat veneer slab with arbitrary panel joints is the largest surface in `set_showroom_day` and the most generic one |
| SM_Case_Window_East | rework | Same model mirrored; same changes |
| SM_Case_Window_Door_A | rework | No handle; the cam lock is an 8 px dot at 2.5 m (`SM_Case_Window_Door_A_close`) |
| SM_Grille_Roller_A | approve | Correct tube-and-link construction, galvanised, bottom bar and end locks; open by day, reads as a grille at night (`SM_Grille_Roller_A_34`, `set_shopfront_night`) |
| SM_Table_Consultation_A | rework | The cloth reads as rigid cabinet panels with slots, not fabric (`SM_Table_Consultation_A_34`, `set_consultation_day`) |
| SM_Prop_Chair_Consultation_A | approve | Credible upholstered side chair, right size, frame, rails, stretchers, glides (`SM_Prop_Chair_Consultation_A_34`) |
| SM_Door_Leaf_Front_A | rework | Blank painted steel leaf with an office lever set reads as a fire or service door, not a jeweller's shop entrance (`set_shopfront_day`) |
| SM_Door_Frame_Front_A | approve | Pressed-steel frame with linings, architraves, integral stops at the light-seal dimensions and a stainless threshold; reads correctly in `SM_Door_Frame_Front_A_34` (revisit only if the leaf decision below changes the door type) |

### Change lists (most important first)

**SM_Case_Counter_A**

| # | Change |
| --- | --- |
| 1 | Render the staff side: a three-quarter view from the wall side and a player view from the 0.5 m staff aisle (eye 1.65 m, looking along the case), both for Counter West's transform |
| 2 | Make the ratchet locks read at 2.5 m and from the aisle: stainless body at least 40 x 25 mm at each meeting stile, dark key slot, on the outer face of the front pane |
| 3 | Show drawer pulls on the staff face (finger-pull rail or 128 mm bar pulls, `Stainless_Brushed`); if they exist, they must be visible in the new views |

**SM_Case_Island_A**

| # | Change |
| --- | --- |
| 1 | Render the north (staff) side: three-quarter and a 2.5 m player view from z +3.1 |
| 2 | Same lock legibility rule as the counter case: stainless lock body at least 40 x 25 mm at the sliding doors' meeting stile; cupboard cam locks with a 25 mm stainless rose |
| 3 | Move the LED profile note out of `notes` into the integration list (the `Display Strip Island` emitter at y 1.30 sits on the glass) so it is not lost |

**SM_Counter_Sales_A** (1260 tris, budget 3000)

| # | Change |
| --- | --- |
| 1 | Fill the till bay: a cash drawer front (`Steel_Painted`, about 410 x 100 mm) under the top and a card terminal on its cradle on the top (`Plastic_Dark`, about 80 x 170 x 60 mm), near the grommet already modelled |
| 2 | A display pad on the customer edge of the top: 600 x 400 x 12 mm, `Fabric_Felt`, 3-segment rounded edge; this is the object that says "jeweller" at the counter |
| 3 | Customer face: one horizontal 6 mm shadow gap or 20 mm stainless band about 0.1 m under the top, so the three doors stop reading as flat sideboard fronts |
| 4 | Top overhang to the customer side: 30 mm with an edge band, if the builder box allows; otherwise keep flush |

**SM_Case_Window_West / East** (510 tris each)

| # | Change |
| --- | --- |
| 1 | Replace the arbitrary joints with a deliberate panel grid on the showroom face: panels about 0.8 m wide aligned to the showcase opening, 5 mm reveals (real chamfers), joints running full height |
| 2 | A 50 mm shadow gap (`Steel_Painted`) where the partition meets the ceiling, and a stainless or veneer lip around the showcase opening (15 mm), so the opening reads as a fitted access door, not a hole |
| 3 | Kick to match the counters (same height and setback as `SM_Case_Counter_A`'s plinth), so the fit-out reads as one shopfitter's work |
| 4 | Street side: the felt back reads as a uniform grey field in `set_shopfront_day`; break it with a 20 mm stainless or veneer frame at the bed edge and a slim display shelf or riser line, placed clear of the loot positions in `SecurityPass` |

**SM_Case_Window_Door_A**

| # | Change |
| --- | --- |
| 1 | Add a handle on the showroom face, opposite the pivots: a flush finger pull (60 x 20 mm, stainless) or a 96 mm bar pull |
| 2 | Cam lock: 25 mm stainless rose around a dark key slot, at the same height as the pull, so the lock reads at 2.5 m |

**SM_Table_Consultation_A**

| # | Change |
| --- | --- |
| 1 | Round the top edge into the drop (radius 10 to 15 mm, 3 segments) so the cloth falls over the edge instead of meeting it at 90 degrees |
| 2 | Replace the flat panels with slots by a skirt with depth: soft folds or box pleats inset 15 to 25 mm (inside the builder box), with a 30 mm hem line |
| 3 | Break the uniform navy: show the table frame or a contrasting top (veneer top with a felt pad of about 700 x 500 mm) if the builder's cloth boxes allow; if the cloth must cover the top, keep it, but with the edge and folds above |

**SM_Door_Leaf_Front_A**

| # | Change |
| --- | --- |
| 1 | Outside: replace the lever-and-rose set with a shop pull handle (stainless bar, 300 to 450 mm, 25 to 32 mm diameter, 65 mm stand-offs) at 1.0 m; keep the euro cylinder below it as the pick target |
| 2 | Inside: push plate (stainless, about 300 x 100 mm) with the thumb turn; keep the latch |
| 3 | Open decision for Jayme (not the builder's call): a real high-street jeweller has a glazed laminated door. A glazed leaf changes perception (`Sight.ThroughGlassMask`), so it is a gameplay change. Until decided, the leaf stays opaque |

### Batch-level points

| # | Point | Seen in |
| --- | --- | --- |
| 1 | The room reads as an empty office or clinic: white walls, honey veneer, two 3 m veneer walls, nothing that only a jeweller has. This batch should carry the counter display pad, the till and terminal, case handles and locks that read; loot, mirrors, signage and lit profiles are later batches but the room will stay generic without them | `set_showroom_day`, `set_showroom_night` |
| 2 | Review veneer is cloud noise, not the straight grain section 4 asks for, and renders honey-orange (lit face of the sales counter `#996942`). The slot albedo `#7A573C` is inside 3.2; fix the review shader in `drylib/materials.py` so the renders show what `M_Prop` will show | `SM_Counter_Sales_A_close`, `SM_Case_Window_West_close` |
| 3 | Review glass veils the felt: beds read grey-green through the glass (`#566A71` to `#657E83`) against navy felt elsewhere. Match the review glass to section 4 (alpha 0.18 to 0.25, faint edge tint) | `SM_Case_Counter_A_close`, `SM_Case_Island_A_close`, `set_shopfront_day` |
| 4 | Exposure per view hides the day-to-night step: showroom day +4.68 stops, night +4.39 (0.3 stops apart); consultation day -0.33 against showroom day +4.68 (5 stops between neighbouring rooms under one key). Render the set shots at one exposure per phase (5.1, 6.1: day 0.0, night +2.0 relative) | `metrics.json` `sets` |
| 5 | Open edges (40 to 228 per model) come from cylinder ends left open against the model's own parts (glides, stems, lock bodies, grille tubes). `ART_PIPELINE` 2 allows open faces only against floor, wall or ceiling: cap them or amend the rule | `metrics.json`, `build.py` `caps=` |
| 6 | Pillar 4 holds: every object of the day shots is recognisable at night in all three set pairs | `set_*_day` / `set_*_night` |
| 7 | Numbers hold: all 11 boxed models match the builder footprint with 0.0 mm core deviation; door leaf and frame hardware project 56.5 and 138 mm, render only, accepted; all under 3 k triangles (max 2536); off-grid extents and pivots are builder dimensions (0.95 m counters, 0.75 m table, 0.76 x 1.01 m showcase leaf, 1.06 m door leaf), accepted under the stated rule | `metrics.json` |

### Could not judge

| Item | Why |
| --- | --- |
| Staff sides of the counter cases and the island; the till bay at eye height | No view of them |
| FBX import into Unity, axes, slot mapping to `MaterialLibrary`, collider independence | Not tested by the builder; no Unity material |
| Final look of veneer, felt and glass | The renders use review node trees, not `M_Prop`, `M_Fabric_Cloth`, `M_Glass` |
| Night read under the real key | Set shots are exposed per view, not at the 5.1 fixed exposure |
| Front door inside face (thumb turn, push side) | The close view is from the street only |
