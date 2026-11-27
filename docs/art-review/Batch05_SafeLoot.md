# Batch05_SafeLoot: art review

Reviewer: separate agent (not the builder), against `docs/ART_BIBLE.md` (9.1 and the "Outside" columns void),
`docs/ART_PIPELINE.md` (3 with the seven batch 5 rows, 4, the batch 5 row), the standard of `Batch01_ShowroomFitout.md`,
`Batch02_Doors.md`, `Batch08_ToolsGear.md` (both rounds) and `Batch08_ToolsGear_UnityImport.md`, GDD 8, 11, 13.10 to
13.14 (13.13 #17) and 14, and the code (`Safe.cs`, `Loot.cs`, `Inventory.cs`, `JewellerBuilder.BuildHeist` and the
safe and stand boxes, `SecurityPass` display watch, `ArtPass.DrillScars`, `PreparedPlayer.TrayStand`). Material:
`Builds/art-review/Batch05_SafeLoot/round1/` at `d3dfdab` (all 88 JPGs, `metrics.json`, `build.log`). Image names below
are that folder's JPGs.

## Round 1 (27-11-2026)

**Batch verdict: rework.** The safe is the right class of object and is built the way a safe is built: real outside and
inside sizes of a Grade III cabinet, a 118 mm stepped door in a rebate, two outside hinges, a three-sided boltwork
with fixed hinge-side bolts and matching holes, a mechanical dial with its opening and change index, a lever handle,
a light interior with felted shelves, floor anchors, a rating plate inside the door (`SM_Safe_A_open_34`,
`_open_thrown_34`, `_detail_bolt_edge`). The gold bar case and its published bar sizes, the watch dial and the cash
box's coin tray are good starts. But the batch fails where the player looks longest. At 0.3 m on the safe, the hand
wear is a grey spray-cloud with a visible polygon outline round dial and handle, and at night it renders as a black
furry halo (`_detail_dial`, `_detail_handle`, `set_drill_on_safe_night`). The drilled hole does not read. Of the loot,
only the rings and the watch face survive a close look: the chains are wire hairpins, the earring hoops cross into each
other, the watch lugs are loose sticks and its bracelet is floating blocks, and the banknotes are thick plates with a
black block. Two fictions are off by a factor: 2.8 kg of fine gold sold as 8,000, and four banded bundles of 50s in a
1,500 cash box. The tray stand cannot exist with a hinged door and should go.

### Verdicts per model

| Model | Verdict | Main reason (image) |
| --- | --- | --- |
| SM_Safe_A | rework | Right object, right construction (`_open_thrown_34`, `_elev`). Fails at the drill and dial distance: hand wear as cloud discs on skins 0.3 mm off the door with a polygonal outline, black and furry at night; dial grip a ring of irregular blocks; drilled hole invisible under an 8-sided wire loop; handle ball and hub faceted (`_detail_dial`, `_detail_handle`, `_detail_drilled`, `set_drill_on_safe_night`) |
| SM_Safe_TrayStand_A | rework: drop | Credible welded stand, but the door's swing passes through it from 0 degrees and it stands across the open safe's lower half (`set_safe_open_night`, `metrics.json` `door_swing`); the drill body sits in its tray (`set_drill_on_safe_night`). Ruling below |
| SM_Loot_Tray_Rings_A | rework | Reads as a ring tray: rolls, 35 rings, yellow and white gold, stones (`_detail_tray`). Rings stand on top of the rolls instead of in the slits; bands 12-sided at 0.3 m; shell in cartoon zebra veneer, the most saturated thing at night (`_elev`, `_detail_tray`, `set_trays_on_stand_night`) |
| SM_Loot_Tray_Chains_A | rework | Six chains laid as dead-straight parallel hairpins read as heating wire or cable; no link reads; the pendants lie beside the loops, not on them (`_detail_tray`, `_34`, `set_trays_on_stand_night`) |
| SM_Loot_Tray_Earrings_A | rework | Each pair of hoops intersects into a figure eight; studs read as hex nuts; sparse, unordered layout on a flat pad reads as scattered specks at 1 m (`_detail_tray`, `_34`) |
| SM_Loot_Watch_Display_A | rework | Dial, applied batons, hands, date window and bezel survive a close look (`_detail_face_close`). The four lugs are separate bars standing off the case, the bracelet is rows of unconnected blocks that do not meet the lugs, no clasp; bezel and crown faceted (`_34`, `_elev`, `_clay_34`) |
| SM_Prop_WatchStand_A | approve | A velvet cuff on an acrylic stand, right size, reads in the window by day and as an empty cuff when the watch is gone (`_34`, `set_display_watch_window_day`). Notes below (velvet texture, shared fix) |
| SM_Loot_WatchBox_A | rework | Right object (eight pillows, glass window lid, escutcheon). Its eight watches are 12-sided pucks with plain strap bands and the same stick lugs; one dial renders split half grey (`_detail_open`); cartoon veneer (`_elev`, `set_watch_boxes_shelf_night`) |
| SM_Loot_GoldCase_A | rework | Case credible, bar sizes exact. Bars are flat flush plates with printed-looking figures, no casting draft or rounded edges; the figures turn white in highlights (`_detail_open`). 2.8 kg of fine gold contradicts its 8,000 (ruling below) |
| SM_Loot_CashBox_A | rework | Box, lock and lift-out coin tray read; tray-out state reads (`_open_tray_out_34`). Notes are five thick plates per bundle with a black block and a faceted "50": play money (`_detail_open`). Four banded bundles of 50s are far more than 1,500. Rigid bar handle; factory new |

### The safe as a safe engineer sees it

| Point | Ruling | Seen in |
| --- | --- | --- |
| Class and size | Right: a single-door Grade III value safe at the published 1600 x 750 x 630 mm, inside 1425 x 580 x 380 | `_elev`, `metrics.json` |
| Door, rebate, hinges | Right: stepped 118 mm door in a rebate, two outside barrel hinges sized for the leaf | `_open_thrown_34`, `_detail_bolt_edge` |
| Boltwork | Right: 4 lock-side bolts, 2 top, 2 bottom on the handle, fixed hinge-side bolts, matching holes in both jambs, 30 mm throw | `_open_thrown_34`, `_detail_bolts`, `_detail_interior` |
| Dial numbering | **Right as built.** 0 at the opening index, 10 to its right, 90 to its left: numbers rise clockwise round the face, so turning left (counterclockwise) brings them up in rising order, as Sargent and Greenleaf's mechanical lock instructions state for dialling wheel 1 left ("numbers go from lower to higher"). The second index at about 10 o'clock is the change index, as on that maker's dials | `_detail_dial` |
| Dial knob | Wrong: the grip ring is irregular blocks round a flat black cap | `_detail_dial`, `_detail_drilled` |
| Handle | Right type (lever on a rose, 65 mm projection) | `_detail_handle` |
| Anchoring, plate | Right: two anchor bolts through the floor, plate inside the door, no maker | `_detail_bolt_edge`, `_open_34` |
| Drill point | Acceptable for the game: lock side, 95 mm from the spindle, base below on flat plate, 5 mm clear of the dial ring and 40 mm of the rose. A real scope hole is often nearer the spindle (40 to 60 mm); here the 195 mm base forbids it. The lock case is not modelled, so I cannot say the hole meets it | `metrics.json` `drill_fit` |
| Drilled state | Fails: no hole reads | `_detail_drilled`, `_drilled_34` |
| Drill seated | Yes: magnet base flat on the door below the dial, column out from the door, chuck at the hole, swarf and chips (`set_drill_on_safe_night`). No safety strap (Batch08 round 2 had one); the drill's body rests in the stand's tray | `set_drill_on_safe_night`, `_day` |

### Change lists (most important first)

**SM_Safe_A** (7998 of 8000 counting hidden parts: the first change pays for the rest)

| # | Change |
| --- | --- |
| 1 | Delete the two wear skins (the radial discs in `_wire_34`). Put the hand wear in the door face itself: either a baked mask on the door's metre UVs, as `Steel_Painted_Worn` is made (`TextureBake`), or 2 to 3 concentric vertex loops inset in the door face round dial and rose carrying the `Wear` mask. No offset geometry, no outline, no z-fight |
| 2 | What the wear shows: a smoothness-only polished zone (up to 0.6) 60 to 80 mm round the dial ring and round the handle rose, no albedo change; paint rubbed to primer `#7C8084` and bare steel only on the dial ring's lower right and the rose edge, patches no wider than 15 mm; short arc scratches 20 to 40 mm long below and right of the dial (key bunches). It must read as polish and scratches, not as a cloud, by day and under the torch at night |
| 3 | Dial knob: 20 to 24 regular flutes round the grip, a domed or chamfered cap, 32 or more segments round knob and ring |
| 4 | Drilled state (`Door_Face_Drilled`, `Drill_Damage`): an 8.5 mm bore that reads dark, a 1 mm bright chamfer, a 15 to 20 mm ring of bare and heat-tinted steel round it; swarf as two or three flat helical ribbons (1.5 mm wide, 12 or more segments per turn) curling from the hole and down the door, not a round wire; a 195 x 70 mm magnet footprint below the hole where paint is scuffed bright on its edges. Re-render `_detail_drilled` with the swarf beside the hole, not over it |
| 5 | Handle ball and hub: 24 or more segments round, smooth shaded (12 and 8 sides now, `_detail_handle`) |
| 6 | Base and top: the chipped base reads as a noise band in `_elev`; make it chips on the plinth arris (2 to 5 mm) and scuffs below 0.15 m. Dust on top: show it in one view (it cannot be judged in the studio top light) |

**SM_Loot_Tray_Chains_A** (rebuild the contents)

| # | Change |
| --- | --- |
| 1 | Lay the chains as a jeweller does: each on its own velvet bar or in its own channel, hanging or laid in a soft U with slack, not straight lines with a sharp hairpin. Two can lie in loose coils |
| 2 | Links that read at 0.3 m: a rope or curb pattern of about 1.5 to 3 mm pitch carried by a normal map on a round 2 to 3 mm section, smooth shaded. Clasps (lobster or ring) at the ends, not tiny rings |
| 3 | Pendants threaded on the loop's bottom, hanging from a bail |

**SM_Loot_Tray_Earrings_A**

| # | Change |
| --- | --- |
| 1 | Insert as a grid of slit cushions or a pierced velvet card, 5 x 4 cells, one pair per cell, studs pushed through, hoops standing in their slits side by side with 2 mm clear between them (they intersect now) |
| 2 | Stones as round brilliants: at least 8 facets round and a table, not a hex prism; hoops 24 or more segments round |

**SM_Loot_Tray_Rings_A**

| # | Change |
| --- | --- |
| 1 | Seat each ring 5 to 7 mm down into the slit between two rolls, as a ring tray holds them (`_elev`: they stand on top now) |
| 2 | Bands: 20 or more segments round, smooth shaded; stay within 8000 by a 4-sided band section |
| 3 | The three tray shells: shared change S1 below |

**SM_Loot_Watch_Display_A**

| # | Change |
| --- | --- |
| 1 | Lugs: four lugs that grow out of the case middle, curving down, 20 mm between them, spring bars hidden; no free-standing bars |
| 2 | Bracelet: three-row links (two-tone: steel outer, polished gold centre) that touch each other with a 0.3 mm gap, end links fitted between the lugs, a folding clasp at the bottom of the loop |
| 3 | Bezel, case and crown 48 or more segments round; crown fluted |
| 4 | The same lug and case rules on the watch box's eight watches (below) |

**SM_Loot_WatchBox_A**

| # | Change |
| --- | --- |
| 1 | Watches: cases 32 or more segments round, lugs and bracelets or leather straps as the display watch's rules (a simplified version is fine: straps as one smooth band with a buckle), no 12-sided pucks |
| 2 | Fix the dial that renders split half grey (`_detail_open`, bottom centre and upper right) |
| 3 | Shell: S1 |

**SM_Loot_GoldCase_A**

| # | Change |
| --- | --- |
| 1 | Bars as cast bars: 3 to 5 degree draft on all sides, 1 to 2 mm rounded edges, a slightly frosted, faintly concave top; figures stamped 0.3 mm into the metal on a stamped rectangle, not raised or printed; the figures in `Gold_Cast` too (they read white in `_detail_open`) |
| 2 | Contents to match the value (ruling below): if Jayme keeps 8,000, fill 3 or 4 of the 16 cavities (for example 1 x 50 g, 2 x 20 g, 1 x 10 g, cut to those bars' sizes) and leave the rest empty, which also reads as a working shop's stock |
| 3 | Case wear: dented and scratched aluminium on the corners and the lid edge; the `Aluminium_Cast` speckle reads as hammertone on sheet aluminium (`_elev`): use smooth or brushed sheet (`Stainless_Brushed` class at lower smoothness) |

**SM_Loot_CashBox_A**

| # | Change |
| --- | --- |
| 1 | Notes as paper: a bundle is many 0.1 mm sheets, so the side shows fine stacked lines (normal map) and slightly fanned, uneven edges, not five 3 mm plates. Print: a generic design (portrait-free panel, guilloche-like lines, a figure in each corner) in two or three ink tones at low contrast, no flat black block. Size 140 x 77 mm (the euro 50 the game's euro implies; 140 x 72 matches no euro note) |
| 2 | Contents to match 1,500: about 20 x 50 and 20 x 20 and a few 10s, loose or under one rubber band; no bank straps (a strap means 100 notes); coins as now |
| 3 | Glyphs at 16 or more segments per curve (Batch02 rule; the "50" is octagonal) |
| 4 | Handle folded flat into a recess in the lid; piano hinge at the back; scuffs on corners and the base (it is the office's daily box) |

**Shared**

| # | Change |
| --- | --- |
| S1 | Wood on trays and watch box: the review veneer is cloud stripes in saturated orange, the most saturated thing in the night frames (`set_trays_on_stand_night`, `set_watch_boxes_shelf_night`; Batch01 remaining point 1, still open). Straight fine grain at the dark end of 3.2 (`#6B4A32`). Trays handled daily: rubbed corners, velvet nap flattened at the edges |
| S2 | `Fabric_Velvet` review texture reads as stucco (`SM_Prop_WatchStand_A_34`, the ring rolls): bump no higher than 0.1 mm at 0.3 to 0.5 mm, and a grazing sheen if the renderer can show one |
| S3 | `Gold_Cast` and `Gold_Polished` the other way round in value: fine gold is the deeper, more saturated yellow, 18 carat the paler. Cast about `#F5CC78`, polished 18 carat about `#EED39A`; keep the smoothness split (0.66 against 0.90) |

**Review set (no model change, no reviewer round)**

| # | Change |
| --- | --- |
| 1 | `set_drill_on_safe`: the Batch08 strap through the base's eye round the safe; a view where the bit enters the door (the gearbox hides it now) |
| 2 | `set_trays_on_stand` shows the trays with the safe shut; the game hides them until it opens. After the stand ruling: `set_trays_in_safe` with the door at 105 degrees |
| 3 | A night view of the drilled and opened door at 0.5 m under the torch |

### Rulings on the four level decisions

| Decision | Ruling | Fiction and what the player sees | What it costs the level |
| --- | --- | --- | --- |
| Safe box 0.8 x 1.6 x 1.0 m against the model's real 0.63 x 1.6 x 0.75 m | **Accept the model's size and cut the box** to x 9.0 to 9.63, z 12.8 to 13.55 (the builder's level ticket) | A 1.0 m deep single-door safe does not exist; the real size is what the player measures with his eyes at the dial. Front face (x 9.0) and south face (z 12.8, seismic detector) stay where gameplay has them. The 0.17 m and 0.25 m gaps to the walls are narrower than the agent, so nobody walks there | `JewellerBuilder` box; NavMesh fingerprint re-recorded; `EncounterAudit` reach rerun; `ArtPass.DrillScars` reads renderer bounds (moves anyway, row 4). The Strong Room camera (9.5, 2.7, 13.5) then hangs over the gap, not the safe: no change in what it sees |
| Tray stand in the door's swing | **Accept the builder's proposal: no stand; the three trays inside the safe.** All three fit side by side on the middle shelf (3 x 160 = 480 mm of the 580 inside, 270 of the 380 depth, shelf top Unity y 0.843), front edges 30 mm behind the rebate | Real practice: stock trays spend the night in the safe; a stand in front of a hinged door is impossible (contact from 0 degrees). Opening the door and seeing the trays inside is the payoff of the level; a stand in front tells the player the safe was never closed on anything | Tray Loot boxes move into the safe; `Safe.contents` unchanged (still hidden until open). The open leaf at 105 degrees lies about x 8.37 to 8.98, z 13.4 to 13.7: `PreparedPlayer.TrayStand` (8.38, 13.38) is within about 0.2 m of its inner face, inside the 0.35 m agent: move it south to about (8.4, 13.0) and re-measure the strong room camera meter there (GDD 13.14 row "Strong room camera over the safe": 5 percent of the sweep at the old point), `GuidedBot` and `PreparedPlayer` tray stops, and give the open leaf a thin box collider or confirm in Unity that nothing walks through it |
| Tray boxes 120 mm, real trays 38 to 55 mm | **Accept: the model keeps the real height, the box stays a pick-up volume** | A 120 mm tray is a drawer, not a display tray | One condition for the Unity package: the corner brackets of GDD 14.4 must frame the render bounds, not the 120 mm box, or the bracket floats 65 to 80 mm above the tray. If they read the collider, cut the tray boxes to 0.06 m |
| Bag list 79.5 L against the code's 78.54 L (83.34 L with the display watch) | **Accept: the code's boxes are the truth.** Batch08b's bag list takes all eight pieces, 83.34 L, under the bag's 90.7 L | The display watch is loot (GDD 11, 13.11) and goes in the bag | `Batch08b_LootBag` list and its "contents press the fabric" corners use the eight real model sizes, not the boxes |
| `ArtPass.DrillScars` to the new drill point | **Accept, and replace the 0.36 m decal quad with the model's drilled state** (`Door_Face_Drilled`, `Drill_Damage`, `Drill_Chips_Floor` switched on), anchored at `Drill_Scar` (Unity 9.0, 1.23, 13.085) | The decal quad at face centre, 1.25 m, is 0.4 m from the dial: not where a lock is drilled (Batch08 round 1 ticket) | `ArtPass.DrillScars` and its damage-mark tests (count and placement); `GearPass` runtime drill aligns `Mount_Point` to the safe's |

**Two fiction tickets for Jayme (design, not the builder's):**

| # | Ticket |
| --- | --- |
| F1 | Gold bar case: 16 bars of 999.9 fine gold, 2.80 kg, are worth well over 150,000 at any gold price of the last decade (above 60 euro a gram), not 8,000. Either the case holds about 100 g (change list GoldCase #2; recommended, the level's values stand) or the GDD value changes, which moves the take, the blind cap margin (13.12) and the route values |
| F2 | Cash box: 1,500 is about 20 notes of 50 and 20 of 20, a till float. Four strapped bundles would be up to 20,000. CashBox #2 makes the model match the GDD |

### Values and exposure (ART_BIBLE 5.1; fixed exposure day +1.42, night +3.42)

| Set shot | Band (room) | Day | Night | Out of band because of |
| --- | --- | --- | --- | --- |
| `set_strongroom_first` | 0.02 to 0.05 | 0.037 | 0.051 | night 0.001 over: accepted |
| `set_safe_open` | 0.02 to 0.05 | 0.033 | 0.048 | in band |
| `set_drill_on_safe` | 0.02 to 0.05 | 0.012 | 0.022 | day: review lighting (strong room lights off by day, 5.3; 50 degree close-up into the dark door) |
| `set_trays_on_stand` | 0.02 to 0.05 | 0.012 | 0.021 | day: same |
| `set_gold_case_shelf` | 0.02 to 0.05 | 0.010 | 0.017 | both: review lighting and framing (a 60 degree view into a dark grey-block shelf), partly the model: the metal case reflects a dark room and reads as a black briefcase under the torch |
| `set_watch_boxes_shelf` | 0.02 to 0.05 | 0.015 | 0.024 | day: review lighting |
| `set_cash_box_desk` | office: day 0.12 to 0.20, night 0.02 to 0.05 | 0.148 | 0.042 | in band |
| `set_display_watch_window` | street: 0.20 to 0.28, 0.05 to 0.09 | 0.266 | 0.012 (32 % crushed) | night: review lighting (no security downlight on the window bed, a street lamp out of focus); not the model: the dial is the one readable thing in it |

None of these are the 5.1 reference stand points; as in Batch01 and Batch02, close-ups out of band are not held against
a model. Albedo: all seven new classes pass the 40 to 235 rule for non-metals (gold is metallic). Pillar 3: at night
the orange veneer is the second saturated colour beside the warm torch (S1).

### Tone (pillars 1 and 4)

Used where it should be, in concept: the safe is "repainted once, decades of hands", but the execution (cloud halos)
reads as soot. New where it should not be: the cash box (office daily use), the gold case (aluminium cases dent), the
tray shells. New is right for the watches and jewellery (stock). Day and night show the same objects (pillar 4 holds).

### Material classes (ART_PIPELINE 3)

| Class | Ruling | Why |
| --- | --- | --- |
| `Paint_Safe_Worn` `#5A5F66` | keep | Same albedo as `Steel_Painted_Secure` but a wear class in `DryRun/Wear Lit` for a free-standing body; the door mask of `Steel_Painted_Worn` does not fit. Also used on the cash box: acceptable |
| `Paint_Safe_Interior` `#A9ADA8` | keep | The open safe reads by torch because of it (`set_safe_open_night`) |
| `Gold_Polished`, `Gold_Cast` | keep both, fix values (S3) | The smoothness split makes jewellery and bars read apart |
| `Fabric_Velvet` `#3A4250` | keep the slot, map to `M_Fabric_Cloth` unless the Unity package adds a sheen term | URP Lit has no sheen: in Unity velvet and felt are the same surface 12 luma apart. No new Unity material until a sheen exists, as the card prints were ruled in Batch08 |
| `Paper_Banknote`, `Paper_Band` | keep | ART_BIBLE 4 Paper class; the band must read lighter than the notes |

Doc ticket for the art lead: add the kept classes to ART_BIBLE 3.2 and 4 with the Batch02 and Batch08 rows.

### Numbers

| Check | Result |
| --- | --- |
| 3 percent rule | Holds on every reference: safe outside 1600 x 750 x 630 (0.0 %), inside 1425 x 580 x 380 (-0.35 %), handle 64.4 mm (-0.9 %), door 118 mm (-1.7 %), drill base 195 x 70 (0.0 %), Valcambi cast bars 500, 250, 100, 50 g (0.0 %). References taken as stated by the builder; not fetched |
| Estimates | Tray plan 270 x 160 (builder box), 38 to 55 mm deep: plausible. Watch 40 mm: right. Cuff 62 x 50 x 60: right. Banknote 140 x 72: -6.5 % against the euro 50's 77 mm (CashBox #1). Watch box 400 x 300 x 150 for eight: large but the builder box; accepted. Cash box 300 x 300 x 150: square, accepted |
| Triangles | Safe 7998 of 8000 (7352 closed, 7938 drilled visible): no headroom until the skins go. Rings 7840, chains 7800, watch box 7008, watch 6144, gold case 5808, earrings 5328, cash box 5196, stand 1336, cuff 804. All within 8 k |
| LODs | 50 and 25 % on the six over 0.3 m (safe 3676 and 1838; stand, watch box, gold case, cash box). Trays (0.27 m), watch and cuff: one LOD, as ART_BIBLE 7. LOD meshes not seen |
| Mesh faults | 0 zero-area faces, 0 faces under 0.01 mm2 on all ten. Open edges: safe 8 (under the plinth, against the floor: allowed), others 0 |
| FBX | Nested, round trip 0.0 mm on all ten, wear colours present (builder's Blender re-import) |
| Footprints | Safe off the builder box by design (ruling 1). Stand within 2.5 mm, lip 15 mm above the box. Trays meet the plan, below the box height (ruling 3). Watch box, gold case, cash box: core on the box, hardware beyond it (4.4, 30, 9.5 mm), accepted as in Batch01 with no collider on render-only parts |
| Integration notes | Consistent with the code: `Safe` on the box, contents hidden until open; drilled parts as switches; `Mount_Point` axes match the drill's -y face. One gap: the open leaf has no collider (ruling 2) |

### Could not judge

| Item | Why |
| --- | --- |
| Unity import, axes of the nested files, slot mapping | Nothing imported; the Batch08 import found a 180 degree turn on nested FBX that `ArtImport` now fixes, untested on these files |
| Wear in `DryRun/Wear Lit` | No Unity render; the review halo may differ in the game shader |
| Door swing in the level, the open leaf against the stand points | No Unity scene; leaf position computed from `metrics.json` (hinge axis, 630 mm door, 105 degrees), about 0.05 m accuracy |
| LOD1 and LOD2 looks | Counts only, no image |
| Whether the drill point meets the lock case | The lock case is not modelled |
| Dust on the safe's top | The studio top light washes it out; not visible at night |
| Ring, earring and watch sizes, cash box style | Estimates by the builder, plausible from the pictures; not measured against a source |
| The MUELLER and Valcambi figures | Taken from `metrics.json`; not fetched |
