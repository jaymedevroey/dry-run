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

## Round 2 (28-11-2026)

Reviewer: separate agent (not the builder), against the same sources as round 1 and the round 1 lists above. Material:
`Builds/art-review/Batch05_SafeLoot/round2/` at `e0d27a2` (all 108 JPGs: 70 model views, 31 set views, 5 `compare_*`
sheets, the contact sheet and `take_beside_bag`; full resolution for the dial, handle, drilled, base, earrings, bars and the
trays-in-safe and drilled-door night views, the rest at half resolution), `Art/Export/Batch05_SafeLoot/metrics.json`
(identical to the review folder's copy) and `build.log`. `round2_interrupted` and `round2_probe` were not used.

**Batch verdict: rework, last round, `SM_Safe_A` only (four points below).** Eight of the nine models are approved
and can go to the Unity import now. The loot came a long way: the chains, earrings and rings now read as a jeweller's
stock at arm's length, the two value fictions are fixed in the models, the wood is walnut, the bars are cast bars,
the notes are paper. The safe's big round 1 faults are gone (no cloud halo, the hole reads, the handle is round), but
the one part the player handles longest, the dial knob, is still wrong in a new way, and the drilled door now carries
a drawn rectangle that is the most visible mark on it at 0.5 m by night. Both are cheap to fix and both sit exactly
where the player looks, so the last round is worth spending on them.

### Last round: SM_Safe_A (most important first)

| # | Change | Seen in |
| --- | --- | --- |
| R1 | Dial knob grip. The flutes are an irregular collar of black blocks sticking out from under a large smooth chrome cap; their mirror faces carry reflections of the scale figures, which read as doubled or mirrored numbers ("60" next to "09", ghosts under "0" and "10"). Build the grip as the knob itself: 20 to 24 regular, rounded flutes round a 45 to 50 mm knob skirt, flush with a smaller domed cap, smooth shading with hard edges only at the flute tips; finish satin black or dark chrome at smoothness 0.5 to 0.6, not a mirror | `SM_Safe_A_detail_dial`, `_detail_drilled`, `set_drilled_open_door_night` |
| R2 | Drilled state. (a) The magnet footprint is a thin dark outline 195 x 70 mm: at 0.5 m under the torch it reads as a drawn panel line. Replace it with what a magnet base leaves: two short bright scuffs along the long edges and a few dull rub marks, no closed outline; or delete it. (b) The bare ring round the hole is a regular cog edge with grey speckle: make the edge irregular (no repeating teeth) and add the heat tint (straw to blue, low saturation) on its inner half | `_detail_drilled`, `set_drilled_open_door_night`, `_drilled_34` |
| R3 | Hand-wear scratches. The arcs below the dial and at the rose are long, dark, even hairlines concentric with the dial: they read as pencil arcs. Key scratches cut paint to primer: make them light (`#7C8084` and bare steel), short (20 to 40 mm), slightly irregular, five to eight, not concentric. Fewer and lighter is better than these | `_detail_dial`, `_detail_handle`, `set_drilled_open_door_night` |
| R4 | Round the bolt holes in both jambs and the bolt heads: they are 8-sided and in the money shot they are black octagons at arm's length beside the trays. 16 segments is enough at that distance | `set_trays_in_safe_night`, `_detail_interior`, `_detail_bolts` |

Budget for the last round: 7890 of 8000 counting hidden state parts. **Ruling:** the 8 k hero budget applies to what
is drawn in one state, as a renderer only draws what is switched on: the worst state is drilled at 7574, so R1 to R4
have about 420 triangles. If they need more, take them from the door face's interior fan (it carries no detail).

Not in the last round, ship as is: the smoothness-only polish zone and the primer and bare patches round dial and
rose (round 1 #2). They do not show because the door face is a fan of long triangles from the hole rims to the
corners (`_wire_34`): a vertex mask has no vertices 60 to 80 mm out to live on. Doing it right needs a baked mask on
the door face's metre UVs, a material job (`DryRun/Wear Lit`), not a modelling job; record it as debt. The door
without it reads as a well kept enamel door, which is honest; the cloud of round 1 was not.

### Round 1 points, one line each

| Round 1 point | Round 2 | What I see |
| --- | --- | --- |
| Safe #1 wear skins | Fixed | No skins in `_wire_34`, no outline, no z-fight, no halo by day or night |
| Safe #2 what the wear shows | Not | No polish zone, no primer or bare patches; the arc scratches are dark hairlines (R3; the polish zone deferred as debt, above) |
| Safe #3 dial knob | Not | Cap domed, ring round enough (its silhouette shows facets at 0.3 m, acceptable); the flutes are irregular blocks with mirror ghosts (R1) |
| Safe #4 drilled state | Partly | Bore reads dark with a bright chamfer; swarf is two small bright curls at the hole, right; chips on the floor part. Bare ring a regular cog, no heat tint; footprint a drawn outline (R2) |
| Safe #5 handle ball and hub | Fixed | Round and smooth at 0.3 m; rose silhouette faintly faceted, acceptable |
| Safe #6 plinth chips, dust | Partly, accepted | A continuous fine chip line along the plinth arris and one bright scrape on the corner; no scuffs below 0.15 m. Dust is a fine stipple on the top (`_detail_dust`). Invisible from the player's 0.9 m; ships |
| Rings #1 seated in the slits | Fixed | Bands sit down between the rolls (`_detail_tray`, `_elev`) |
| Rings #2 bands | Fixed | Smooth round bands; 30 rings; 7992 of 8000 |
| Chains #1 to #3 | Fixed | Four chains, each in its own channel in a soft U, rope reads as a twisted chain, lobster clasps, pendants on bails at the bottom of the U |
| Earrings #1 grid | Fixed | 5 x 4 cells of slit cushions, one pair per cell, hoops side by side and clear of each other |
| Earrings #2 brilliants, hoops | Fixed | Studs read as claw-set brilliants; hoops round |
| Watch #1 lugs | Partly, accepted | Lugs now join case and bracelet, but as straight square slabs, not curved horns |
| Watch #2 bracelet | Partly, accepted | Three rows, two-tone, links touch; still square blocks, the clasp a flat plate (`_clay_34`) |
| Watch #3 bezel, case, crown | Fixed | Smooth bezel and case; crown fluted |
| Watch box #1 watches | Partly, accepted | Round cases, no pucks; lugs stand out as square ears, bracelets carry a mottled noise like stone; no crystals (recorded by the builder) |
| Watch box #2 split dial | Fixed | No split dial in `_detail_open` |
| Gold case #1 cast bars | Fixed | Draft, rounded edges, frosted tops, figures sunk into the metal. The figures glow orange in Cycles (gold inter-reflection in the recess); URP will not show that (Unity notes) |
| Gold case #2 contents | Fixed | Four bars, 50 + 20 + 20 + 10 g = 100 g, in one corner of the 16-cavity insert |
| Gold case #3 sheet aluminium, dents | Partly, accepted | Smooth sheet shell, black corner caps (right for such a case); no dents seen; the latch plates still carry the hammertone speckle (`_elev`) |
| Cash box #1 notes | Fixed | Thin paper sheets, 140 x 77, generic print in low contrast, no black block (`_detail_notes`) |
| Cash box #2 contents | Fixed | One pile under a rubber band, no bank straps; coins in the tray |
| Cash box #3 glyphs | Fixed | Figures round |
| Cash box #4 handle, hinge, scuffs | Partly, accepted | Handle folded into a lid recess, piano hinge at the back; no scuffs on corners or base, the box looks new. Read at the desk from 1 m it does not matter |
| S1 wood | Fixed | Straight fine grain. Lit by the torch it measures `#805E43` to `#825B3D` in `set_trays_in_safe_night` (studio `#6E584B`), inside the 3.2 veneer range; still the warmest thing in the night frame, acceptable as one warm colour (pillar 3) |
| S2 velvet | Fixed | The stucco is gone on the cuff, rolls and pillows |
| S3 gold values | Fixed | Bars deeper and more saturated than the jewellery (`compare_gold_cash`, `compare_trays`); values in ART_PIPELINE 3 |
| Set #1 strap, bit entry | Fixed | Ratchet strap round the safe through the base's eye (`set_drill_strap_*`); the bit entering the door (`set_drill_bit_entry_night`) |
| Set #2 trays in the safe | Fixed | `set_safe_open_*`, `set_trays_in_safe_night` with the door at 105 degrees |
| Set #3 drilled door at 0.5 m by night | Fixed | `set_drilled_open_door_night` (it shows R1 to R3) |
| Ruling: no tray stand | Done | Stand deleted; trays on the middle shelf at the round 1 positions (`tray_positions`); level tickets carried in `metrics.json` |
| F1 gold, F2 cash | Done in the models | 100 g of fine gold; 1,500 in notes. Nit: `decisions` still says "two cast 50 g bars" while the model has four bars; the model is right, the sentence is stale |
| 5.1 bands | Done, with a caveat | All 15 banded views are in band. Four reach it by scaling a review fill per view (`review_fill_factor`: strong room 0.66 and 1.99, gold shelf 2.23, the street lamp 2.22), so "in band" here says nothing about the level's own key; and `set_display_watch_window_night` is in band with 10 % of its pixels clipped on an orange-lit window reveal, with the watch a speck in a black bed. Not a model fault |
| Doc ticket: kept classes into ART_BIBLE 3.2 and 4 | Open | ART_BIBLE has no row for the gold, velvet, banknote or safe paint classes yet (they are in ART_PIPELINE 3) |

### Verdicts per model

| Model | Verdict | Reasons (image) | Holds from |
| --- | --- | --- | --- |
| SM_Safe_A | Rework (R1 to R4) | Right safe, right construction, as round 1. The front reads at the player's drill and dial distance by day and by night (`set_safe_front_*`, `set_safe_front_drill_*`). Closer, the knob grip is a ragged collar, the drilled door shows a drawn rectangle and dark pencil arcs, and the jamb holes are octagons beside the trays | 0.9 m now (the drill stand point); 0.5 m after R1 to R3 |
| SM_Loot_Tray_Rings_A | Approve | Rings seated in the slits, gold and white, solitaires, signets, three-stone rings; walnut shell (`_detail_tray`, `_elev`) | 0.3 m |
| SM_Loot_Tray_Chains_A | Approve | Four chains in channels with slack, clasps, pendants on bails; the twist reads as a chain, not wire (`_detail_tray`) | 0.3 m |
| SM_Loot_Tray_Earrings_A | Approve | Ordered 5 x 4 cushion grid, pairs side by side, claw-set studs, hoops and drops (`_detail_tray`) | 0.3 m |
| SM_Loot_Watch_Display_A | Approve, ships as is | Face, hands, batons, date, bezel and crown are good at 0.3 m (`_detail_face_close`); the bracelet and lugs are blocky at 0.3 m. The player sees it through the window from the pavement and takes it in a smash-and-grab; he never holds it up | 0.5 m |
| SM_Prop_WatchStand_A | Approve (round 1) | Velvet no longer stucco (`compare_watches`) | 0.3 m |
| SM_Loot_WatchBox_A | Approve, ships as is | Reads as a walnut watch box with eight watches under a glass lid on the shelf by torch (`set_watch_boxes_*`). Close up the watches' square lugs and mottled bracelets show; no crystals, but they lie under the lid's glass | 0.5 m through the lid; 1 m open |
| SM_Loot_GoldCase_A | Approve | Aluminium case with corner caps, cast bars in a mostly empty insert, which is the fiction (`_detail_bars`, `_open_34`). On the shelf at night its lid reflects the dark room and reads dark, the sides read aluminium (`set_gold_case_shelf_night`) | 0.3 m |
| SM_Loot_CashBox_A | Approve, ships as is | Office cash box with recessed handle, lock, lift-out coin tray, paper notes under a band. Factory clean: no scuffs | 1 m (the desk); the notes hold at 0.3 m |

### For the Unity import and the level package

| Point | Note |
| --- | --- |
| Hidden state parts | `Door_Face_Drilled`, `Drill_Damage`, `Drill_Chips_Floor` are off in the closed state; `ArtPass.DrillScars` switches them instead of the decal quad, at the `Drill_Scar` empty (round 1 ruling stands). The magnet footprint is inside `Door_Face_Drilled` or `Drill_Damage`: after R2 it must not show under the drill's base as a line when the drill is mounted |
| Wear | `DryRun/Wear Lit` reads the same vertex mask: the door face will show no polish zone in Unity either (fan topology). Expect the door to look clean round the dial; that is the accepted state until a baked mask exists |
| Gold and jewellery in URP | The Cycles frames get their warm gold and the orange stamped figures from multi-bounce light inside recesses and the safe's cavity. URP Lit metals reflect the reflection probe: inside the safe the strong room's box probe is the wrong environment. Check in Unity that the trays' gold reads as gold under the torch at arm's length (`set_trays_in_safe_night` is the reference); if it reads grey, give the safe cavity its own small probe or raise the jewellery's smoothness. The stamped figures will read as faint grooves, which is right |
| Velvet | `M_Fabric_Cloth` variant; no sheen in URP (round 1 ruling stands) |
| Trays | Loot boxes move into the safe at `tray_positions`; the boxes stay 120 mm pick-up volumes and the GDD 14.4 brackets must frame the render bounds (38 to 48 mm), as ruled in round 1 |
| Tray stand point | `PreparedPlayer.TrayStand` to about (8.4, 13.0) and the open leaf's collider, as in `level_tickets` (round 1 ruling 2) |
| Open edges | Safe 8 under the plinth against the floor: allowed. Gold case 6 in the stamped figures (the shared `realize` of batch 08): invisible at any game distance, no shading fault seen; fix with batch 08's tool, not a blocker |
| Triangles | Rings tray 7992 of 8000: no headroom, any later change there must pay for itself |
| LODs | Safe, watch box, gold case and cash box at 50 and 25 %; counts only, no LOD image in the round |
| Bag | The eight pieces are 83.34 L of builder boxes against the bag's 90.7 L (`take_volumes`); `take_beside_bag` shows the set beside the bag but not packed: Batch08b decides whether two rigid 400 x 300 watch boxes, the case and the cash box pack into it |

### Could not judge

| Item | Why |
| --- | --- |
| Anything in Unity (import axes, `DryRun/Wear Lit`, the gold under URP, the trays' read in the game's torch) | Nothing imported; all frames are Cycles |
| The display watch in the window at night | `set_display_watch_window_night` is clipped and the watch is a speck in it; only the close night view (`set_display_watch_close_night`) shows it |
| LOD1 and LOD2 looks | Counts only |
| The open states of the loot in play | `Loot.cs` takes a piece whole and switches it off: the game never shows the cash box, gold case or watch box open. Their open states and contents are judged from the review frames only; if a later package adds an open state, the notes and bars hold at 0.3 m, the box watches at 0.5 m |
| Whether the drill point meets the lock case | Lock case not modelled (round 1) |
| The 20 g and 10 g bar plans and the jewellery sizes | Builder's estimates, plausible in the pictures, not measured against a source |

## Round 3 (28-11-2026)

Reviewer: separate agent (not the builder), against round 2's last-round list R1 to R4 and its rulings (the 8000
triangle budget counts one drawn state; the polished wear zone is recorded debt), ART_BIBLE 3.2 and 4 and the code
(`Art/Blender/Batch05_SafeLoot/safe.py`, diff `55091ee..2943a25`). Material: `Builds/art-review/Batch05_SafeLoot/round3/`
at `2943a25`, all 26 JPGs (17 safe studio views, 8 set views, `compare_safe`), full-resolution PNGs and crops for
`_detail_dial`, `_detail_drilled`, `_detail_interior`, `_detail_bolts`, `_detail_base`, `set_drilled_open_door_night`,
`set_safe_front_night` and `set_safe_front_drill_night`; `Art/Export/Batch05_SafeLoot/metrics.json` against the round 2
review copy; `build.log`. Scope: `SM_Safe_A` only; the other eight models stay approved as in round 2.

**Verdict: `SM_Safe_A` approved.** All four points are fixed where the player looks: the knob is a satin black fluted
knob with no mirror ghosts, the drilled door no longer carries a drawn rectangle, the pencil arcs are gone, the keeps are
round beside the trays. It holds from 0.5 m (drilled hole and open door by torch at night), 0.9 m (the drill stand
point) and arm's length (trays in the safe). Closer than 0.5 m one fault remains, the temper ring drawn as flat bands
(debt 2); it is not worth a model round, since the player sees the hole at 0.5 m at the closest. Batch 05 is closed;
all nine models can go to the Unity import.

### R1 to R4

| # | Round 3 | What I see |
| --- | --- | --- |
| R1 dial knob | Fixed | The grip is the knob itself: 20 regular rounded flutes on a 48 mm skirt (`safe.py`: `flutes, per = 20, 3`), a smaller 34 mm domed cap flush on its top, satin black (`Plastic_Dark`, polish to 0.50, was 0.95 chrome). No doubled or mirrored figures in any view (`_detail_dial`, `_detail_drilled`, `set_drilled_open_door_night`). Flute tips crisp, scallops smooth; the dome has a clean foot. At 0.9 m it reads as a dark domed knob on a numbered dial (`set_safe_front_night`). Remaining: the 27 mm tall knob hides the 30 to 50 figures in the oblique studio view; real dials do the same, and the player reads the index at the top. The chrome ring's outer silhouette still shows facets at 0.3 m (accepted in round 2) |
| R2a magnet footprint | Fixed | No outline. Two short vertical scuffs on the base's long edges and a 9 mm nick, the same light strokes as the key scratches; at 0.5 m by night they read as two more scratches below the hole (`set_drilled_open_door_night`), which is what a magnet base leaves |
| R2b bare ring and temper | Fixed, with a limit (debt 2) | Edges irregular, no repeating teeth; blue next to the bore, straw outside it, then a ragged halo of the light first coat (not bare steel: the builder grinds to the first coat, consistent with R3 and ART_BIBLE 4). The order is right (blue is the hotter colour, nearest the bit). But the bands are flat faces with hard polygonal edges: at 0.3 m in the studio the straw reads olive-khaki (`#665B44` rendered) and the whole reads as painted concentric zones, and the outer halo's straight segments show at 0.5 m. Under the torch at 0.5 m it reads as a cream abraded ring round a dark bore with two bright curls of swarf, which is the read the game needs (`set_drilled_open_door_night`). The builder's own note (straw a little olive-brown in the studio) is right |
| R3 hand-wear scratches | Fixed | Seven short strokes, 21 to 36 mm, up to 0.5 mm wide, tapered, slightly bent, in no common direction, five below and right of the dial, two right of the rose; light (`Paint_Safe_Interior` `#A9ADA8`, the first coat) instead of dark arcs. In the studio they read as clean uniform light hairlines, a little "drawn" (no variation in width or brightness along a stroke), but not as pencil arcs. At 0.9 m they are barely visible (`set_safe_front_night`, crop); at 0.5 m by night they read as light scratches (`set_drilled_open_door_night`) |
| R4 keeps and bolts | Fixed | 16 segments on keeps and bolts (`KEEP_SEGS = BOLT_SEGS = 16`): round holes in both jambs beside the trays (`set_trays_in_safe_night`, `_detail_interior`); at 0.2 m the bolt's tip chamfer shows its 16 facets (`_detail_bolts`), invisible at arm's length |

### Changes outside the list (paid for R1 to R4)

| Change | Ruling | Why |
| --- | --- | --- |
| Shelf pegs to one support rail per side (5 x 10 mm, front to back less 36 mm each end) | Accept | A ledge rail is how many safes carry shelves; under the shelf and behind its front lip it is not visible from the eye at 1.65 m in any view (`_detail_interior`, `set_safe_open_*`). I could not see the rails in any image |
| Anchor bolt hardware: chamfer on the visible top edge only, flat caps; bolt chamfer on the visible tip only | Accept | The hidden ends are inside the door or against the floor; the floor anchors read the same in `_open_34` and `_drilled_open_34` |
| Bore: armour fill and hardplate as one dark band (was steel, dark, steel) | Accept | The 8.5 mm bore reads dark with a bright 1 mm chamfer at 0.3 m and 0.5 m; the inner bright band was not readable down a 40 mm hole at any game distance |
| Fewer swarf curls and chips on the door and the floor | Accept | Two to three bright curls at the hole and a few chips still read as freshly drilled (`_detail_drilled`, `set_drilled_open_door_night`) |
| Polish loops round dial and rose removed | Accept | They carried the polish zone, which is debt (round 2 ruling); the door now reads as a well kept enamel door with key scratches |
| Not stated by the builder: the bare ring is the light first coat (`Paint_Safe_Interior`), and the key scratches go to the first coat, not to primer `#7C8084` or bare steel as R3 asked | Accept | Consistent fiction (the safe was repainted once), recorded in ART_BIBLE 3.2 and 4. It reads lighter than a primer would, which is what made R3 readable |

### Numbers

| Check | Result |
| --- | --- |
| Markers and dimensions | No change against round 2 (`round2/metrics.json`): `Mount_Point` (9.0, 1.0925, 13.085), `Drill_Scar` (9.0, 1.23, 13.085), `Dial_Point` (8.966, 1.2, 13.175), `Handle_Point` (8.935, 1.0, 12.89), hinge axis (8.977, 0, 13.518), size 0.75 x 1.6 x 0.695, `door_swing`, `drill_fit`, empties, states, `tray_positions` (shelf top 0.843) and `level_tickets` identical. Only triangles, slots and one role text differ |
| Triangles | Drawn per state: closed, open, open thrown 7332; drilled, drilled open 7968 of 8000 (round 2 ruling: within budget). All parts with hidden state parts: 8128, so `within_budget` is `false` in `metrics.json`; anything that reads that flag must read `triangles_visible_per_state` instead. No headroom left: a later change to the safe must pay for itself |
| LODs | 3666 and 1832 (50 and 25 % of the closed state); counts only, no image |
| Mesh and FBX | Open edges 8 (under the plinth, allowed), 0 small or zero-area faces; nested round trip 0.0 mm, wear colours present (`build.log`) |
| Temper classes (ART_BIBLE 3.2 and 4) | Sound. Blue `#97A0B2` and straw `#BBAE8E`, metallic 1, smoothness 0.55, plain Lit, low saturation as asked; blue nearest the bore is the right order (straw forms first and lower, blue hotter). They skip the brown and purple between straw and blue, which is fine at this size. Straw is a desaturated tan rather than a clean pale yellow, so on a neutral grey environment it reads olive; under the warm torch it reads cream. Being metals, the 40 to 235 albedo rule does not apply; both values sit in the range of a steel specular colour |
| Light setup | One setup, no per-view fill, review fill factor 1.0. The "10 W torch" is the build's `--torch 10`; the render multiplies it by `TORCH_SCALE` 0.4, so the torch in the frames is 4 W (`light_setup.player_torch.energy_w`). At 0.5 m the pool lifts the `#5A5F66` door to a near white `#C6C5C1` with a hard edge: a review-light look, not the model. `set_safe_open_day` 0.0176 under its 0.02 band (strong room lights off by day); `set_trays_in_safe_night` aims the pool at the back wall above the trays, which sit in its edge. Not held against the model |
| Stale text | `decisions` and the `safe.py` header say 22 flutes; the code and ART_PIPELINE say 20 (20 is built). `Safe_Body` role still says "three shelves on pegs" (rails now). Round 2's nit on "two cast 50 g bars" stands. None affect the model |

### Debt and recorded limits (no further rework round)

| # | Debt | Owner |
| --- | --- | --- |
| 1 | Polished hand-wear zone round dial and rose (round 1 #2, round 2 ruling): needs a baked mask on the door face's metre UVs, read by `DryRun/Wear Lit`; the door face is a fan of long triangles and cannot carry a vertex mask | Material job (Unity side or a later art batch) |
| 2 | Temper ring as flat bands with hard polygonal edges, straw olive in neutral light: a smooth blue to straw gradient needs a small radial texture or vertex colours on a denser ring. Holds from 0.5 m; at 0.3 m it reads as painted zones | Material job, with debt 1 (same door face) |
| 3 | Key scratches are uniform light hairlines (no width or brightness variation along a stroke) | With debt 1: a baked mask would carry them better than faces |
| 4 | Chrome dial ring silhouette faceted at 0.3 m; bolt tip chamfer facets at 0.2 m | Recorded limit, invisible at game distances |
| 5 | Metadata: `within_budget: false` (all parts counted), 22 flutes in the text, "pegs" in the role | Next writer of `metrics.json`; the import must use `triangles_visible_per_state` |

### For the Unity import (this round)

| Point | Note |
| --- | --- |
| Two new material classes | `M_Steel_Temper_Blue` (`#97A0B2`) and `M_Steel_Temper_Straw` (`#BBAE8E`), metallic 1, smoothness 0.55, plain Lit (no wear mask), used only on `Door_Face_Drilled`. As full metals they show only reflection: in the strong room's dark box probe they may read near black except in the torch's highlight, as the bare steel ring and chamfer will. Check `set_drilled_open_door_night` against the game torch at 0.5 m; if the ring reads black, lower their metallic (about 0.5) rather than brighten the albedo. Do not give them the wear profile |
| Slots per part | `Door_Face` now carries `Paint_Safe_Worn` and `Paint_Safe_Interior` (the scratches); `Door_Face_Drilled` seven slots (`Paint_Safe_Interior`, `Paint_Safe_Worn`, `Stainless_Brushed`, the two temper classes, `Tool_Steel_Dark`, `Glass_Laminated`); `Safe_Dial` lost `Stainless_Brushed` (knob is `Plastic_Dark`). Map them as ART_PIPELINE 3 |
| Shelf rails | One 5 x 10 mm rail per side under each shelf, part of `Safe_Body` (`Stainless_Brushed`), render only: no collider needed. Shelf heights unchanged, so `tray_positions` (base at y 0.843) and the Loot boxes stand as in round 2 |
| Drilled state | Unchanged hierarchy: `ArtPass.DrillScars` switches `Door_Face` off and `Door_Face_Drilled`, `Drill_Damage`, `Drill_Chips_Floor` on at `Drill_Scar`. The magnet-base scuffs are faces of `Door_Face_Drilled` at the base's long edges (hole x +- 34 mm): with the drill still mounted they sit at the base's edge, not as an outline |
| Budget | Read `triangles_visible_per_state` (drilled 7968), not `within_budget` |
| Round 2 notes | Gold under URP, velvet, tray brackets, tray stand point, open-leaf collider, bag: unchanged, as in round 2 |

### Could not judge

| Item | Why |
| --- | --- |
| Anything in Unity: the temper metals and the scratches in URP under the game torch, `DryRun/Wear Lit` on the new slots | Nothing imported; all frames are Cycles |
| The shelf rails | Not visible in any of the 26 images (under the shelves) |
| The drilled face with the drill still mounted | No view shows the drilled state under the drill; the scuffs' place is taken from `safe.py` |
| The magnet base's nick | Not identifiable in any frame at the given resolutions |
| Round 2 against round 3 one to one | Round 3 renders with one 4 W torch and no per-view fill; the trays and the open safe by day are darker for that, not for the model |
| LOD1 and LOD2 looks | Counts only |
| Whether the drill point meets the lock case | Lock case not modelled (round 1) |
