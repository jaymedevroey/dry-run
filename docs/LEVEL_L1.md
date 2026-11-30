# Level L1: the jeweller on the canal bend (tutorial level)

Paper design of the rebuilt tutorial level, steps 1 and 2 of the map work (`docs/briefs/M6-map-layout.md`). It takes
over the role of `docs/LEVEL_JEWELLER.md` for the new level; that file describes the level still in the game and stays
untouched until step 3 (grey-box) replaces it.

Decision (Jayme, 29-11-2026): the level is rebuilt one to one from the concept image
`docs/reference/tutorial-surroundings/concept_01.png` (on `main`). The image wins over the old level wherever they
differ. The game systems and the Blender models already made are reused.

| File | What |
| --- | --- |
| `docs/level/L1_block.json` | The layout: single source of truth, metres, Unity axes. Written by `Tools/level/build_block.py`, never by hand |
| `docs/level/L1_INVENTORY.md`, `L1_inventory_annotated.jpg` | Step 1: every element of the image with its id (`Tools/level/annotate.py`) |
| `docs/level/L1_site.svg`, `L1_jeweller_floors.svg`, `L1_security.svg` | Scale drawings from the JSON (`Tools/level/plan_svg.py`) |
| `docs/level/L1_overlay.jpg`, `L1_overlay.txt` | The layout as a wireframe on the image, and the pixel offsets (`Tools/level/overlay.py`) |
| `Tools/level/validate.py` | The nine layout checks; exit code 1 on failure |
| `docs/reference/tutorial-surroundings-extra/` | Three approved views from the ground (B, C, D): the source for the far bank and the canal ends, which the concept image does not show |
| `Tools/level/calibrate.py`, `camera_fit.json`, `l1cam.py` | The comparison camera: fit and maths |

Everything here is paper. Nothing was built or run in Unity; section 19 lists what is not verified.

## 1. References

The old level's reference still holds: a small jeweller is a sales floor, a point of sale, a back office, a bench and
a safe or strong room; stock leaves the display at closing, so at night the value is in the strong room, not in the
cases. New for this level: the building is a Victorian corner shop of two storeys in a northern English canal town
(ashlar front with quoins, slate hip, sash windows), with the shop on the ground floor, office and workshop above it,
and a rendered rear range across the back of a service yard. Corner shops of this kind keep the public floor small
(here 31 m2) and put everything else behind and above it.

## 2. Scale, camera and how far the layout matches the image

### 2.1 What the image is

The image is AI-generated and is not one perspective. Its foreground (the block) is drawn with a long lens: street
edges that are parallel in the world stay almost parallel in the picture. Its background is drawn with a wide lens:
the horizon is in frame, the far terrace shrinks three times faster than a long lens allows, and the far street lamp
is two thirds the height of the near one. No single camera reproduces both. Reading chosen: the playable block is
matched with one real pinhole camera; the backdrop is laid out for the player on the ground and does not line up from
that camera. This is the largest remaining mismatch and it cannot be removed without bending the block.

### 2.2 Scale references

Measured in the full-resolution image and read through the fitted camera of 2.3 (first calibration pass; the table is
`scale.references` in the JSON).

| Reference | Real size assumed | In the image | Through the camera |
| --- | --- | --- | --- |
| Quay railing posts (14 measured) | 1.1 m | 68 to 90 px | 0.91 to 1.05 m |
| Estate car | 4.75 x 1.80 m | side 321 px, rear 93 px | 5.04 x 2.07 m: drawn 6 and 15 per cent large |
| Hatchback | 4.35 x 1.80 m | side 258 px, rear 94 px | 4.87 x 2.29 m: drawn 12 and 27 per cent large |
| Panel van | 5.1 x 1.95 x 1.97 m | side 245 px, rear 75 px, 133 px tall | 4.95 x 1.80 x 1.92 m |
| Small saloon | 4.45 x 1.75 m | side 145 px, rear 88 px | 4.57 x 1.89 m |
| Bus shelter | about 4.2 x 1.5 x 2.4 m | roof 247 x 97 px, posts 168 to 183 px | 4.83 x 1.34 x 2.14 m |
| Street lamps | equal, about 4.2 m | 312 px and 197 px | 4.08 m and 2.93 m |
| Jeweller, cornice top | two kit storeys, 6.4 m | 470 px | 6.56 m |
| Jeweller, string course | first floor at 3.2 m | 261 px | 3.67 m: a band above floor level |
| Front door leaves | kit 2.1 m | 168 px | 2.40 m; transom top 2.84 m |
| Side door | kit 2.1 m | 112 px | 2.08 m |
| Wheelie bins | 1100 l, 1.37 m | 87 px | 1.29 m |
| Shop window | | sill 74 px, shutter bottom 154 px | sill 1.05 m, shutter bottom 2.18 m, glass 4.1 m wide |
| Basement grille | | 95 x 40 px | 1.6 m wide, top 0.57 m above the pavement |

Resulting scale: at the jeweller's shop-window face 1 m is 57.6 px along the facade and 72 px vertically (image 2688
px wide). The references that agree with each other (railing, van, saloon, two kit storeys, side door, bins) set the
scale; the ones that do not are kept at their real size and noted:

| Inconsistent in the image | Reading chosen |
| --- | --- |
| Estate and hatchback drawn 6 to 27 per cent too large | Real car sizes; their wireframes are smaller than the drawn cars |
| Front door leaves 2.4 m | Kit door 2.1 m with a transom light to 2.7 m: the opening as a whole keeps its drawn height within 0.15 m |
| First-floor fire exit drawn 1.57 m tall with its sill 0.45 m above the first floor | Kit door at first-floor level |
| Far street lamp two thirds the size of the near one | Both 4.1 m |
| Terrace houses lower and narrower with distance beyond what a camera gives | Eaves fall from 5.8 to 4.1 m and the row turns 6.5 then 11 degrees east, as drawn: forced perspective, all of it behind the roadworks or above reach |
| The gate stands beside an open yard mouth | The gate closes the foot of the fire escape, not the yard (section 4) |
| Barred window in the plinth, above pavement level, with the door at pavement level | A grille over a light shaft; the basement pane is at the foot of the shaft (section 5) |
| Cottage and viaduct drawn at about 0.75 scale (eaves 4.2 m, arch crown 3.5 m) | Brought to real size, because the night start is on the pavement in front of them: one cottage 5.3 m wide with storeys of 2.5 m (eaves 5.3 m, ridge 7.0 m, door 0.9 x 2.0 m), the brick block behind it eaves 7.8 m, the viaduct string course 5.6 m, parapet 6.6 m, track 7.0 m, road arch crown 4.4 m. Cost in the overlay: 2.4 |

### 2.3 Camera pose (the fixed comparison camera for Unity)

Fitted by `calibrate.py` (least squares over 22 named points of the layout; principal point fixed at the image centre,
no roll, no lens shift).

| | Value |
| --- | --- |
| Position | (-45.75, 19.56, -67.39) m: 81 m south-west of the jeweller's arris, 19.6 m up, over the far bank of the canal |
| Rotation (Unity euler) | pitch 11.14 (x), yaw 35.58 (y), roll 0 |
| Field of view | vertical 13.94 degrees, horizontal 24.39 degrees at 2688 x 1520 (aspect 1.768); focal length 6219 px |
| Fit | rms 16.1 px over the 22 fit points (0.6 per cent of the image width) |

### 2.4 Remaining mismatches (from `docs/level/L1_overlay.txt`, last run)

Offset = where the layout lands minus where the point is in the image, in pixels of the 2688 px image.

| Point | Offset x, y | Distance | Why |
| --- | --- | ---: | --- |
| Jeweller: arris, south-east corner, door face end at the pavement | -10, -1; +1, +2; -17, -1 | 10, 2, 17 | fit |
| Jeweller cornice at the same three corners | -12, -1; +2, +10; -20, +4 | 12, 10, 20 | fit |
| Shop window sill, basement grille foot, shutter bottom, first-floor sill | within 4, 6, 5, 8 | 4 to 8 | |
| Side door head, side passage roof corner | 0, -1; +8, -1 | 1, 9 | |
| Roof apex; ridge at the chimney | +7, +11; -39, -6 | 13, 40 | the drawn ridge is not parallel to the front |
| Front door leaf top | -15, +26 | 29 | kit 2.1 m against a drawn 2.4 m |
| Quay corner, corner railing post, quay at the image edge | -10, +12; +8, +12; -4, -1 | 16, 14, 5 | fit |
| Street lamp south: base, top | +23, -14; +7, -25 | 26, 25 | |
| Street lamp north, top | -13, -82 | 83 | drawn at two thirds size |
| Cottage corner, viaduct abutments | +21, 0; +25, +7; -19, -21 | 21, 26, 28 | fit |
| Cottage eaves, viaduct parapet, arch crown | -28, -86; +36, -78; +14, -68 | 90, 86, 70 | real size against a drawing at 0.75 scale; they were 32, 36 and 14 px at the drawn size |
| Fire exit sill; rear range wall top | -23, +33; -43, -20 | 40, 48 | the yard is the least consistent part of the image |
| Fire escape: foot, head; gate post top | +7, -4; -82, +35; +7, -20 | 8, 89, 21 | the drawn stair is steeper than a walkable 40 degree stair |
| Green bin | +3, -5 | 5 | |
| Van: rear and front on the road, roof | +13, +20; +41, +27; -22, +2 | 23, 49, 22 | real 5.0 m van against a drawn 4.6 m one |
| Estate rear, front; hatchback front; saloon rear | -7, +15; +11, +23; +6, +20; 0, +5 | 17, 26, 21, 5 | |
| Bus shelter posts | -6, +8; -27, +12; -30, -13 | 10, 29, 32 | |
| Cafe eaves; terrace 2 eaves; terrace 5 eaves | -7, -1; -6, +15; +21, +26 | 7, 17, 34 | |
| Excavator cab roof | -17, +23 | 28 | |
| Check points in the block and its set | | rms 40.7 (31 points) | 32.9 before the cottage and the viaduct went to real size |
| Church spire tip | -1832, -1019 | 2097 | backdrop, see 2.1: from this camera the true horizon is 465 px above the top edge |

What the last line means in Unity: seen from the comparison camera the game shows the block where the image has it,
and above the roofs it shows more town and no sky, where the image shows sky and a church. Seen from the street, the
church, the trees and the sky are where a person would see them. If the top band has to match as well, it takes a
second, wider comparison camera for the backdrop alone; proposed, not built.

### 2.5 The far bank and the comparison camera

The far bank and the canal ends are not in the concept image; they come from three approved views from the ground
(section 12). The concept image was drawn without them: from its camera the corner warehouse and the far-bank trees
would stand in the bottom of the frame, where the image has water (a volume 5 m high at the canal bend already reaches
the bottom edge). They are therefore on a layer of their own, `FarBank`, which the comparison camera does not render;
`overlay.py` leaves them out as well. The one exception is the terrace B16, whose roofs the concept image does show in
its bottom right corner.

## 3. The block

Axes: x east, y up, z north; origin at pavement level on the arris between the jeweller's canted door face and its
shop-window face. Drawing: `docs/level/L1_site.svg`.

| Part | Geometry | From the image |
| --- | --- | --- |
| Quay Road (east-west) | Pavement z 0 to -3.6 (cottages: -0.6 to -3.6), carriageway to -11.2, parallel bays to -13.4, quay walkway to -15.6. From the canal bend (x -11.2) to the viaduct (x 17) | all visible |
| Canal Side (north-south) | Quay walkway x -11.2 to -9.4, bays to -7.4, carriageway to -3.8, terrace pavement to the house fronts. From the bend (z -15.6) to the roadworks (z 17.5) | all visible |
| Canal | West arm 12.8 m wide (x -24.0 to -11.2), south arm 11.4 m wide (z -27.0 to -15.6); water 2.2 m below the coping; railing 1.1 m, posts every 2.3 m. The south arm runs on east to the viaduct and under its canal arch (7.0 m) | near side visible; widths and the east end from views B, C, D |
| Far bank | Towpath 2.5 m wide, 0.7 m above the water (y -1.5), then buildings: section 12 | views B, C, D |
| Jeweller B01 to B03 | Corner block 7.3 x 6 m, side passage 2.3 x 6 m, rear range 9.2 x 3.4 m (4.4 m at the stair) | block and passage front visible; rear range inferred but for 4 m of its yard wall |
| Lock-up shop B04 | Brick front on Canal Side, 3.8 m wide, shell 2.3 m deep in front of the showroom's west wall | visible |
| Cafe B05, terrace house 1 B06 | 8.5 m and 8.2 m of frontage; cafe terrace of three tables on the pavement | visible |
| Far terrace B07 to B12 | Six house fronts behind the roadworks | visible, set dressing |
| Yard G13 | 4.5 x 6 m between the side passage and the cottages: two bins at its mouth, fire escape on its east side | visible |
| Cottages B13, brick block B14 | Pair of low cottages on Quay Road; a taller brick block behind them forms the yard's east wall | visible |
| Viaduct B15 | West face from (16.3, -9.6) to (17.7, -2.6), running 11 degrees east of north; arch 7.0 m wide, crown 3.5 m | visible |
| Far-bank terrace B16 | The foreground roofs of the image. Read through the camera they stand on the far bank of the south arm (x -14 to -4, z -40 to -32), not on Quay Road: a building of 6 m east of the bays would hide the underpass that the image shows | roofs visible; canal side from view B |
| Quay Road, east end | The quay walkway, the bays strip and the railing run on to the viaduct pier between the road arch and the canal arch (x 15.1) | hidden under the roofs in the image; from view D |

Parking bays: quay side of Quay Road three (estate V02, a short hatched bay, hatchback V03); Canal Side two (south one
empty, saloon V04 in the north one); a loading bay on the north kerb in front of the cottages with the van V01.

## 4. The jeweller, floor by floor

Drawing: `docs/level/L1_jeweller_floors.svg`. Rooms are rectangles on wall centre lines (walls 0.2 m), as the builder
works; sizes below are clear sizes. Storey 3.0 m clear with a 0.2 m slab: floors at -2.6, 0.0 and +3.2 m, eaves 6.4 m.
The image shows no interior beyond the lit display, the door glass and the blinds: every plan is inferred.

| Floor | Room | Zone | Clear size | Notes |
| --- | --- | --- | --- | --- |
| Ground | Showroom | Public | 4.8 x 5.8 m plus the entrance wedge behind the door face, 31 m2 | Front door on the canted face; shop window with the closed-back display (3.2 m) and 0.45 m of clear glass either side; counters, island, tower, sales counter; consultation table in the north-west corner |
| Ground | Corridor | Staff | 2.1 x 5.8 m | The side passage: side door at its south end, keypad beside it, hall door at its north end, staff door in its west wall |
| Ground | Hall | Staff | 2.2 x 3.2 m | Hub of the rear range: strong room door west, stair door east |
| Ground | Strong Room | Secure | 2.2 x 3.2 m | Safe against the north wall, gold bar case on the shelf |
| Ground | Stairwell | Staff | 2.2 x 4.2 m | Dog-leg stair, two 40 degree flights per storey, half landings at +1.6 and -1.3 m |
| Ground | Stockroom | Secure | 1.8 x 3.2 m | Watch boxes on the shelf; entered from the stairwell landing |
| First | Office | Staff | 2.4 x 5.8 m plus the wedge | Manager: desk with the cash box and the safe code note; windows O05, O06 |
| First | Workshop | Staff | 2.2 x 4.0 m | Bench under window O07 |
| First | Upper Hall | Staff | 2.2 x 5.0 m | Office door and workshop door |
| First | Upper Landing | Staff | 2.2 x 3.2 m | Over the hall |
| First | Stairwell | Staff | 2.2 x 4.2 m | Stair window O10 in its south wall |
| First | Staff Room | Staff | 1.8 x 3.2 m | Kitchen counter with the level 1 card, locker, notice board with rota and closing checklist, fire exit O09 |
| Basement | Basement Stairs | Staff | 2.2 x 4.2 m | |
| Basement | Storage | Staff | 2.2 x 3.2 m | Racking |
| Basement | Cellar Passage | Staff | 2.1 x 5.8 m | Under the corridor |
| Basement | Utility | Staff | 3.4 x 3.4 m | Fuse box and alarm panel on the east wall; basement pane under the grille O04 |
| Roof | | | | No access: the slate hip is not walkable and the image shows no hatch or ladder |

Outside rooms: Street (both streets, pavements and quay, Public), Yard (Public), Fire Escape (stair and landing, Staff).

Two readings of the image decide the plan:

1. The yard is open and the gate closes the stair. The image shows two bins in an open yard mouth and a spear-headed
   gate at the foot of the fire escape. The gate is therefore the stair's (a locked gate at the foot of an external
   escape stair is common practice), 0.9 m back from the street line, with a fixed bar panel along the stair's yard
   side. The yard is entered between the grey bin and the gate post (0.95 m).
2. The beige wall with the fire exit is the back of the yard. Read through the camera, that wall is 6 m behind the
   street line and 4 m of it are seen right of the chimney; the rest is hidden by the corner block's roof. The lean-to
   with the side door is the street end of a single-storey side passage that runs back to it. The image shows only the
   front 1.5 m of that roof under the air conditioning units; the rest is inferred.

Security depth to the value: Showroom > Staff Door (card 1) > Corridor > Hall Door > Hall > Strong Room Door (card 2,
maglock, alarmed) > Safe (code or drill, seismic). The stockroom is a second secure room behind its own maglocked door.

## 5. Entrances

| Entrance | From | Into | Kind | In the image |
| --- | --- | --- | --- | --- |
| Front Door | Street, door face | Showroom | Glazed pair in a 1.1 m kit opening, transom light | O01, O02 |
| Side Door | Street | Corridor | Steel security door; the alarm's entry route | O08 |
| Stair Gate, then Fire Escape | Street, 0.9 m inside the yard mouth | Fire Escape landing at +3.2 m | Padlocked gate; walkable steel stair, 40 degrees | P41, P39, P40 |
| Fire Exit | Fire Escape landing | Staff Room | Steel door, push bar inside | O09 |
| Stair Window | Fire Escape landing, 0.4 m from its west end | Stairwell, first floor | Sash window: glazing link | O10 |
| Basement Window | Street, at the plinth grille | Utility | Padlocked hinged grille over a 0.2 m light shaft, then the pane: glazing link | O04 |
| Shop Window | Street | reach to the display bed only | Smash for reach (crowbar); never a way in | O03 |
| First-floor front windows | | | Not reachable: 4.2 m sills, nothing to climb | O05 to O07 |

Six ways in (the old level had four) and one smash-and-grab.

## 6. Security

To be generated by the builder and checked by `EncounterAudit` in step 3; the numbers below are the data it needs.

| Camera | Position | Yaw, sweep | Pitch | Covers |
| --- | --- | --- | --- | --- |
| Showroom | 3.5, 2.7, 5.8 (north wall) | 183 +- 38 | 22 | Front door at one end of the sweep, staff door at the other: each about 41 per cent of the cycle (cone plus sweep, before occlusion) |
| Corridor | 7.15, 2.7, 5.8 (north end) | 180 +- 20 | 20 | Side door, staff door, keypad; blind under its bracket at the hall door |
| Strong Room | 3.9, 2.7, 9.1 (north-west corner) | 135 +- 30 | 30 | Strong room door and the safe front |

All cameras: fov 55, range 9, 9 s sine sweep. Coverage shares must be measured by the audit; the layout only places them.

| Guard | Detail |
| --- | --- |
| Route | Showroom (3.4, 3.2) > Showroom (2.2, 4.9) > Corridor (7.15, 3.9) > Hall (7.2, 8.3) > Upper Landing (7.2, 8.3, +3.2) > Upper Hall (4.8, 5.0) > Office (2.4, 3.0) > Upper Hall (4.8, 8.2) > down and round again |
| Doors on it | Staff, Hall, Stair, Upper Stair, Upper Hall, Office: never an exterior door (GDD 13.13 #16) |
| Lap | About 60 m: 43 s at 1.4 m/s plus eight 3 s stops, 67 s; an estimate until the builder walks it |
| Sight | fov 90, range 11; torch cone equals it |

| Loot | Value | Where |
| --- | ---: | --- |
| 3 jewellery trays | 12,000 each | In the safe, strong room |
| Gold bar case | 8,000 | Strong room shelf |
| 2 watch boxes | 4,000 each | Stockroom shelf |
| Cash box | 1,500 | Office desk, first floor |
| Display watch | 1,500 | Window display bed, behind the laminated pane, the shutter and the showcase lock |

Total 55,000, unchanged.

| Alarm zone | Device | Target | Mode | Kind |
| --- | --- | --- | --- | --- |
| Z1 Front door | Front Door Contact | Front Door | Instant | Loud |
| Z2 Side door | Side Door Contact | Side Door | Entry route, 30 s | Loud |
| Z3 Fire exit | Fire Exit Contact | Fire Exit | Instant | Loud |
| Z4 Windows | Stair Window Contact, Basement Window Contact | each pane | Instant | Loud |
| Z5 Shop window | Glass Break (one) | the pane | Instant | Loud |
| Z6 Secure doors | Strong Room and Stockroom Door Contact | each door | Instant, tool-opened only | Loud |
| Z7 Safe | Seismic detector | Safe | 3 s drilling | Silent |
| Z8 Pendant | Panic pendant | Night guard | Radio | Silent |

| Item | Where |
| --- | --- |
| Alarm panel, fuse box | Utility, east wall (5.85, -1.35, 2.9) and (5.85, -1.25, 2.2); code 2481, standby battery dead |
| Keypad | Corridor, east wall beside the side door (8.15, 1.4, 0.75) |
| Bell box | Street face of the side passage: the grey service box P34 of the image |
| Closing checklist | Staff room notice board, next to the rota; day only: "alarm code 2481; checked at closing: front door, side door, fire exit" |
| Maglocks, break-glass | Strong Room Door and Stockroom Door; break-glass on each egress side |
| Shutter | The external roller shutter of the image is the lockdown grille of GDD 13.4: half raised day and night (bottom lath at 2.15 m), down in 3 s on a loud alarm while powered |
| Showcase | Access door of the window display, showroom side: tier 1, card level 1 |

Z4 holds both windows: one pane left ajar by day omits the zone at closing, so the other pane is unarmed as well.
Balance call for the gate; the alternative is one zone a pane (nine zones).

## 7. Locks

Tools and times from `ToolCatalog` (GDD 8).

| Lock | Tier | keyLevel | Opens by hand from | Why |
| --- | --- | --- | --- | --- |
| Front Door | 2 | 0 | Showroom | Glazed and in the showroom camera's sweep |
| Side Door | 2 | 0 | Corridor | Entry route: 30 s to the keypad |
| Fire Exit | 2 | 0 | Staff Room | Push bar; relatches when it shuts, so it cannot be left unlatched |
| Stair Gate (link) | 1 | 0 | Fire Escape | Padlock outside, panic latch on the stair side |
| Basement grille (link) | 1 | 0 | nowhere | Padlock on the street side; the pane behind it is glazing: cutter 8 s or crowbar 1.5 s, by hand from the utility |
| Stair Window (link) | glazing | 0 | Stairwell | Cutter 8 s or crowbar 1.5 s; either leaves visible damage |
| Staff Door | 1 | 1 | | Showroom to the back |
| Workshop Door | 1 | 1 | | |
| Office Door | 1 | 2 | | The guard's card, or a tool |
| Strong Room Door, Stockroom Door | 2 | 2 | | Maglocked, alarmed when opened by a tool |
| Safe | 3 | 0 | | Drill or code |
| Showcase | 1 | 1 | | |
| Hall, Stair, Upper Stair, Upper Hall, Staff Room, Basement Stair, Cellar, Utility doors | none | | | Fire doors on push plates |

Mechanical locks block from outside only, card locks from both sides. Checked at closing: front door, side door, fire
exit. Not checked: the stair window and the basement pane, so either unlatched by day is open at night; the pane still
has the grille's padlock in front of it.

| Key | Where | Level |
| --- | --- | --- |
| Key card | Staff room kitchen counter | 1 |
| Key card | On the night guard's belt (`Pickpocket`) | 2 |
| Safe code note | Office desk | opens the safe |

Doors (leaf, frame, ironmongery from the batch 02 kit) are in `jeweller.floors[].doors` of the JSON: 16 doors, each a
1.1 x 2.1 m kit opening, with hinge side, swing and devices.

## 8. Day pass

Zones as in section 4. Six people, as now:

| Person | Stops |
| --- | --- |
| Shop Assistant | Till (4.9, 4.9) 60 s; west counter (2.0, 4.6) 40 s |
| Jeweller | Bench in the workshop upstairs (4.8, 1.0) 90 s; stock shelves in the stockroom (11.8, 8.3) 20 s. His trip opens the workshop, stair and stockroom doors |
| Manager | Office desk (2.0, 1.9) 120 s; showroom floor by the staff door (4.6, 3.0) 45 s. His trip opens the office, upper hall, both stair, hall and staff doors |
| Day Guard | Post inside the front door (0.9, 1.6): 25 s facing the door, 25 s facing the floor |
| Customer A | Island, west counter, sales counter |
| Customer B | Consultation table in the north-west corner 90 s; window display back 25 s |

The tailgate window is at the staff door when the manager walks back, as now; the corridor camera then looks straight
down the corridor (sweep +- 20), so the first warning is as good as certain and the taught behaviour (walk on, read,
leave inside 10 s) carries over. From the staff door to the staff room is 20 m with two flights of stairs, against 7 m
in the old level: the day route to the rota and the checklist is longer and has to be re-timed in step 3.

Vantage points (`scouting` in the JSON):

| Stand | Sees |
| --- | --- |
| Bus shelter on the quay (day start) | Front door, shop window, the Side Street bay; the showroom camera through the door glass at 10.8 m |
| Cafe terrace, south table | Front door, the day guard through the door glass, the Side Street bay |
| Pavement at the shop window | Display watch, glass-break sensor, shutter, basement grille and its padlock, the showroom through the clear glass beside the display |
| Quay railing opposite the shop | The whole front, first-floor windows, side door, bell box, the Street and Yard Mouth spots |
| Beside the van | Side door, stair gate, fire escape, fire exit, stair window, bins |
| Yard mouth by the bins | Lock facts of the side door and the gate padlock (2.5 m) |
| Oskar's estate car across the street | Front door, shop window, the showroom through the door glass: the speaker's view, not a player stand |

Observability, from `validate.py` (rules of `docs/LEVEL_JEWELLER.md`: legitimate from a public stand with doors shut;
door open through doors that stand open by day; trespass from a staff or secure stand):

| Seen | Assets |
| --- | --- |
| Legitimate | Camera Showroom; Front Door and its contact; Staff Door; Side Door; Fire Exit; every traversal link (basement grille, stair gate, fire escape, stair window, shop window); stair window contact (through the glass from the yard); glass-break sensor; bell box; the three getaway spots |
| Legitimate, door open | Camera Corridor, Hall Door, Stair Door (from the showroom through the staff door) |
| Trespass, staff | Office, Workshop, Upper Hall, Upper Stair, Staff Room, Stockroom and basement doors; Strong Room Door; fuse box; alarm panel; keypad; closing checklist; rota; level 1 card; safe code note; side door, fire exit, basement window and stockroom door contacts; stockroom break-glass |
| Trespass, secure | Camera Strong Room, safe, seismic detector, strong room door contact, strong room break-glass |
| Open points | Strong room camera, safe, seismic detector and strong room contact are seen only from inside the strong room, which nobody opens by day: night-only knowledge, as in the old level. The level 2 card is on a guard who is not there by day |

## 9. Entries, getaway spots, hiding, police

| Entry | Night spawn | Yaw | Faces |
| --- | --- | ---: | --- |
| Front Door | -3.0, 3.6 (terrace pavement) | 135 | The door from 2.9 m, from the side: out of the lines through the door glass and the window |
| Side Door | 7.15, -1.3 | 0 | The side door, 1.2 m |
| Fire Escape | 11.4, -0.9 | 25 | The stair gate past the bins, 2 m |
| Basement Window | 3.7, -1.2 | 0 | The grille, 1.2 m, in front of the closed back of the window display |

| Spot | Cost | Van centre, yaw | Why there |
| --- | ---: | --- | --- |
| Street | 0 | 12.0, -4.65, 90 | The loading bay where the image parks the van: 4 m from the stair gate, 6 m from the side door, 14 m from the front door, in full view of Quay Road |
| Side Street | 800 | -8.4, 5.6, 0 | The empty bay on Canal Side: 8 m from the front door, round the corner from Quay Road |
| Yard Mouth | 1,500 | 10.3, -2.2, 90 | On the pavement in front of the bins: 2 m from the gate, 3 m from the side door; 1.2 m walkway left |

| Hiding spot | Room | Stance |
| --- | --- | --- |
| Office desk knee-hole | Office | Crouch |
| Staff locker | Staff Room (it fits here; the old level had moved it to the basement) | Stand |
| Storage racking | Storage | Crouch |
| Bins | Yard, behind the two bins | Crouch |

The consultation table spot goes: the table stands in the showroom, and GDD 13.7 allows no hiding spot there.

| Police post | Stage | Position, yaw | Watches |
| --- | ---: | --- | --- |
| Front | 1 | -4.6, 2.4, 110 | Front door and the door face; not the shop-window face round the corner |
| Yard | 1 | 10.0, -2.6, 0 | Side door, stair gate, yard, fire escape |
| Canal Side | 2 | -5.6, 10.0, 150 | The door face from the north |
| Quay Road | 2 | 15.5, -6.0, 285 | The shop-window face: shop window, basement grille; the loading bay |
| Entry 1 to 3 | 3 | -1.6, 0.2, 45 | Front door |

At stage 1 the basement grille is the one exit no officer watches, as the light well was in the old level.

## 10. Night start

Complaint about the current build: the player is caught straight away. Cause in the old layout: the spawn stood 1.2 m
in front of the glazed front door while the guard's first waypoint was 2.6 m behind it, and guards see through glass
since M4.15.

| | |
| --- | --- |
| Default night start | (13.9, 0, -2.9), yaw 285: on the pavement in front of the cottages at the nose of the van, 8 m east of the shop front, with the side passage and the yard between it and every room |
| Checked by `validate.py` | A sight line from 55 guard eye points (every waypoint, every 0.5 m between waypoints on one floor, every door centre on his route, eye 1.6 m, range 11 m, any facing) and from the 3 cameras (cone plus sweep, range 9 m) to the chest (0.95 m) and the eye (1.65 m) of a player standing on the start. Walls, floor slabs and other buildings block; the door glass, the transom, the clear strips of the shop window, the first-floor windows and every door on his route let it through |
| Result | Unseen; nearest guard point 9.6 m |
| Entry spawns | The same check on all four: unseen (nearest guard point 4.4 to 6.4 m). It failed the first basement-window spawn, which stood in the line through the clear glass east of the display; the spawn moved in front of the display back |
| Not covered | Hearing (a start is silent), and the route as the NavMesh will walk it: the check uses straight lines between waypoints. The builder's audit must repeat it on the baked route |

## 11. Boundaries

The playable ground outdoors is one closed polygon of 134 m in 17 segments (`boundary.segments`, anticlockwise from the quay corner).
The player has no jump or vault: anything above the 0.3 m step limit stops him, and every boundary is far above it.

| Id | Boundary | In the fiction | Collider |
| --- | --- | --- | --- |
| X02, X03 | Canal, west and south arm (59 m) | Quay wall with a cast-iron railing; the water is 2.2 m down | Box wall 1.1 m on the railing line |
| X01 | Roadworks (11 m) | Canal Side is dug up: water-filled barriers with mesh panels behind them across the carriageway, a mesh panel with orange mesh across the pavement, an open trench and an excavator beyond | Box wall 2.0 m on the barrier line |
| X06 | Unbroken terrace (15 m) | Shop and house fronts without a gap; doors shut | The facades |
| X07 | Cottages and brick block (12 m) | Boarded cottage fronts; the brick block is the yard's east wall | The facades |
| X05 | Railway embankment (6 m) | Brick and stone viaduct wall either side of the road arch, 5.6 m to the string course | The wall |
| X04 | Underpass barrier (7 m) | The road under the railway is shut: a boom on two posts with guard-rail panels under it | Box wall 2.0 m across the arch |
| X08 | Quay end at the viaduct (2 m) | The quay walkway and its railing end against the brick pier between the road arch and the canal arch (view D) | The viaduct wall |
| | Jeweller's own walls (21 m) | Entered through the doors and links of section 5 | |
| X09 | Backs of the block | Nothing behind the buildings is reached: the yard ends at the rear range | Building walls (inferred) |

Inferred closure outside the image: the quay walkway north of the lamp post runs out of the left edge of the picture.
The barrier line is carried across it to the railing (2 m of mesh panel) so the walkway does not lead round the works.

## 12. Backdrop

Everything outside the polygon: no collision, simple geometry, haze from 60 m (`backdrop`, `backdrop_ring`).

| Ring | Content |
| --- | --- |
| 20 to 50 m | The roadworks set (excavator, trench with shoring, spoil, two pallets of pavers, fence panels), six far terrace houses, the underpass interior with its two lights, the embankment with ivy, garden hedges and a brick outbuilding behind the block |
| 50 to 150 m | Railway on the embankment (two tracks, three masts, lineside fence), trees along it, rooftops of terraced streets, the large oak, the bare tree |
| 150 to 420 m | Church with spire, wooded horizon |
| Across the water, 11 to 13 m from the railing | The far bank and the canal ends: real volumes, table below |

### 12.1 Far bank and canal ends (views B, C, D)

Source: three views from the ground generated from the concept image and approved by Jayme (29-11-2026),
`docs/reference/tutorial-surroundings-extra/`. The concept image and this layout stay the authority for everything the
concept image shows; the views decide only what stands on the sides it does not show. They are not consistent with
each other or with the plan: content, style, storey counts and rough proportions are theirs, positions and sizes are
this layout's, set so that they read right from 1.65 m anywhere on the quay. All of it is 3D volume without collision
and with simplified detail: at 11 to 25 m a flat card would show.

| Id | What | Where (x, z) | Size | Source |
| --- | --- | --- | --- | --- |
| G18, G19 | Towpaths, 2.5 m, at y -1.5 | south bank x -24 to 5; west bank z -27 to 58 | | B, C |
| P75 | Low wall at the water's edge, 0.9 m | south bank | 29 m | B |
| B17 | East warehouse, rising straight from the water beside the canal arch; four arched loading doors at the waterline (O60) | 5 to 12.8, -40 to -27 | 3 storeys, eaves 8.5, ridge 11.0 | D, B |
| B18 | Link block | 3.6 to 5, -38 to -29.5 | eaves 6.6 | B |
| B19 | Gabled warehouse, gable end to the canal, arched door (O61) and lamp | -1.5 to 3.6, -41 to -29.5 | 3 storeys, eaves 8.0, ridge 11.0 | B |
| P79 | Trees and shrubs in the gap | -4 to -1.5 | 12 m | B |
| B16, P76 | Terrace of two-storey houses, backs to the water; garden walls 2.0 m with boarded doors down to the towpath | -14 to -4, -40.2 to -32.2 | eaves 5.3, ridge 8.0 | concept image (roofs), B |
| P80 | Bare tree behind the terrace | -8.5, -45 | 14 m | B |
| P82 | Narrowboat moored in front of the gardens, cabin windows lit | -20.5 to -3.5, -25.8 | 17 x 2.1 m | B |
| P77 | Gate wall with yard gates, 3.4 m | -18 to -13.5 | | carried round |
| B20 | Corner warehouse on the outside of the bend: L-shaped, on both arms | -38 to -18, -42 to -18 | 3 storeys, eaves 8.5, ridge 11.0 | carried round from B and C (the bend is on no image) |
| P78 | Yard wall with gate, 3.4 m | west bank, z -18 to -14 | | carried round |
| B21 | Warehouse with two timber hoist beams over loading doors (O62) | -38 to -26.5, -14 to 12 | 3 storeys, eaves 8.5, ridge 11.0 | C |
| P83 | Narrowboat moored in front of it | -22.8, -1.5 to 15.5 | 17 x 2.1 m | C |
| P81 | Row of tall trees with undergrowth | west bank, z 12 to 50 | 14 m | C |
| B22, O58 | Humpback brick bridge that closes the view up the canal; arch 10.8 m over the water | z 50 to 55, x -31 to 5 | deck 2.3 m at the crown, parapets to 3.3 | C |
| K13 | Trees and rising ground beyond the bridge | z 58 to 66 | 14 m | C |
| O59, G20, K15 | Canal arch of the viaduct, lower than the road arch (crown 1.2 m above the quay, 3.4 m above the water); the canal, a quay wall and a terrace beyond it | viaduct face, z -24.6 to -17.6 | 7.0 m wide | D |
| K14 | Underpass end: the road bends under the railway, a dark wall with one more light | 11 m behind the road arch | | D |
| P84 | Eight bracket lamps on the warehouses, lit | | | B, C |
| P85 to P87, X08 | Three more railing posts and the quay's end at the viaduct pier | Quay Road, x 10.6 to 15.1 | | D |

Conflicts, resolved for the concept image: in view D the cars stand nose to the railway (the bays stay along the quay);
in view C the quay walkway runs on past the roadworks (the mesh panel stays); a church in the views is ignored (K01
stays behind the block). A fourth view (from the shop door) was rejected and is not in the repository.

Could not be placed as drawn: view B shows a towpath in front of the warehouse next to the viaduct, view D shows that
building rising from the water: one building (B17) with view D's waterline. View B's second, narrower arch of the
viaduct across the canal is not built: one canal arch, as in view D. View D's tall building stands on the far side of
the water; the first pass had read the concept image's foreground roofs as a building on Quay Road itself, which the
camera rules out (section 3).

Checked by `validate.py` (check 9): from the seven scouting stands and both starts, a level line at eye height is
stopped in all 360 bearings within 71 m (viaduct, warehouses, terrace, trees, bridge, the underpass end through the
road arch); the far edges of both canal arms are bounded along their whole length. The check found one real slit of
0.3 m between the gate wall and the terrace, from the day start at bearing 189; the wall was lengthened.

| | |
| --- | --- |
| Left for step 4 | The low garden walls, the lamps and the narrowboats do not close any view; they are dressing |

## 13. Lighting

| | Day (the image) | Night (derived) |
| --- | --- | --- |
| Sky | Full overcast, layered grey, a paler band low in the east; no sun disc, no cast shadows | Overcast night: no moon disc, no stars; sky glow of the town, a little warmer towards the east |
| Key | Sky light only, cool and soft; ART_BIBLE 5.3 "overcast street" with the sun at shadow strength 0 | The practicals: two street lamps, the wall lamps at the front door, side door and fire exit, the two underpass lights; ART_BIBLE 5.2 |
| Ground | Wet everywhere: high smoothness on asphalt and flags, puddles in joints and ruts; reflections of every lit window | The same wet ground: it is what carries the lamps across the street |
| Jeweller | Showroom, display and three first-floor windows lit warm; blinds half down | One security downlight in the showroom (GDD 14.9 #6), the display dark, upstairs dark; the guard's torch moves behind the blinds |
| Neighbours | Cafe and lock-up shop lit; all else dark | All dark; cafe awning in, terrace furniture stacked |
| Haze | From 60 m to blue-grey | Denser, lit orange under the lamps |
| Shutter | Half raised | Half raised (section 6) |

The rule that the lit area is the seen area holds for cameras and the torch only. The street lamps light the pavement
in front of the shop but nobody watches it until the police arrive.

## 14. Routes to the value

Step by step, with tools; step 3's route solver has to confirm them. Card and code facts as in GDD 13.

| Route | Day | Night | Tools | Take |
| --- | --- | --- | --- | ---: |
| A Code (taught) | Tailgate the manager through the staff door; corridor, hall, stairs, staff room: read the checklist (code) and the rota; out by the side door or the fire exit, both open by hand from inside | 1 Pick the side door (14 s). 2 Keypad 1 m inside on the right, code: panel unset. 3 Under the corridor camera's bracket at the hall door until his lap takes him upstairs. 4 Follow up; lift his card as he leaves the office. 5 Office: code note, cash box. 6 Down; strong room by card, safe by code: trays, gold case. 7 Stockroom by card: watch boxes. 8 Showcase by card: display watch. 9 Out by the side door | Lock pick | 55,000 |
| B Window ajar | As A as far as the stairwell; unlatch the stair window on the way (not checked at closing: Z4 is omitted) | 1 Pick the gate padlock (6 s). 2 Up the fire escape; the window opens by hand, no alarm. 3 Stairwell, first floor: he passes here every lap, wait in the staff room. 4 Card lift, office, then down as A 6 to 8. 5 Leave by the window: the fire exit is still armed | Lock pick | 55,000 |
| C Power from below | Read BATTERY FAULT on the keypad in the corridor; go down and see the fuse box in the utility; unlatch the basement pane beside it | 1 Pick the grille's padlock at the plinth, in view of the street (6 s). 2 Through the pane into the utility. 3 Fuse box: every zone and camera dead, no lockdown. 4 Hide in the storage racking while the guard comes down to repair (4 s). 5 Up: pick the strong room door while the power is still off, or after his repair with the card. Safe: code note from the office, or the drill while the seismic zone is dead | Lock pick; drill if the code is skipped | 55,000 |
| D Power in thirty seconds | BATTERY FAULT and the fuse box, nothing unlatched | 1 Pick the side door. 2 Corridor, hall, stairwell, down two flights, storage, cellar passage, utility: 23 m and five doors, about 13 s walking, inside the 30 s. 3 As C from step 3 | Lock pick | 55,000 |
| E Forced | None | Crowbar the gate and the stair window, or the side door: loud alarm, lockdown holds both secure rooms; the office cash box and the display watch are what is left | Crowbar | about 3,000 |
| F Smash and grab | None | Crowbar through the shop window, reach the display watch before the shutter is down (3 s) | Crowbar | 1,500 |

| Route | What scouting has to reveal |
| --- | --- |
| A | Side door and its lock facts (yard mouth); the keypad (corridor); the code and "checked at closing" (checklist); the guard's route and his card (rota); the corridor camera's sweep; the safe code note's place |
| B | The fire escape, the gate padlock and the stair window (from the van or the quay); that the window opens from inside and is not on the checklist; the rota |
| C | The grille and its padlock (pavement); BATTERY FAULT (keypad); the fuse box and the pane beside it (utility); the storage racking |
| D | BATTERY FAULT, the fuse box, and the way down counted in steps |
| E, F | Nothing: these are the blind runs the 25 per cent cap of GDD 13.12 is measured on |

## 15. Reuse map

### 15.1 Systems that carry over unchanged (code)

Runtime scripts with no level data in them: `Player/*`, `Core/*`, `Level/Door.cs`, `TraversalLink.cs`, `TraversalEnd.cs`,
`RoomVolume.cs`, `RoomGraph.cs`, `NavMeshHolder.cs`, `EntryPoint.cs`, `GetawaySpot.cs`, `PhaseGroup.cs`, `PhaseLighting.cs`,
`PolicePost.cs`, `Practical.cs`, `BeamCone.cs`, `CameraRig.cs`; `Heist/Lock.cs`, `Tools.cs`, `Sight.cs`, `Noise.cs`,
`SecurityCamera.cs`, `Sensor.cs`, `AlarmPanel.cs`, `Keypad.cs`, `Maglock.cs`, `BreakGlass.cs`, `Shutter.cs`, `GlassPane.cs`,
`FuseBox.cs`, `Safe.cs`, `SafeDoor.cs`, `Loot.cs`, `KeyCard.cs`, `Pickpocket.cs`, `PanicButton.cs`, `HidingSpot.cs`, `Guard.cs`,
`AgentWalker.cs`, `Civilian.cs`, `PoliceOfficer.cs`, `PoliceResponse.cs` (`SweepFrom = "Showroom"` still names a room),
`HeistState.cs`, `Escalation.cs`, `Recon.cs`, `Intel*.cs`, `Plan.cs`, `Getaway.cs`, `WorldState.cs`, `EscapeAudit.cs`;
`Audio/*`, `Feedback/*`, `Gear/*`, `Art/*`; UI screens. Their comments name old places (back door, alley, roof hatch);
the behaviour does not depend on them.

Editor code that is rule, not data: `LevelKit.cs`, `RouteSolver.cs`, `EncounterAudit.cs` (rules), `MaterialLibrary.cs`,
`TextureBake.cs`, `ArtImport.cs`, `LevelFingerprint.cs`, `IntelPass.cs`, `BuildScript.cs`.

### 15.2 Systems that need new data or a new capability

| System | What changes | Kind |
| --- | --- | --- |
| `JewellerBuilder` | Rooms, openings, stairs, outside areas, props, traversals, heist data, entry, getaway and people tables: all from `L1_block.json` | Data |
| `JewellerBuilder` storeys | A third storey (first floor at +3.2 m) and a dog-leg stair of two flights with a half landing; today two storeys and one straight flight (`BuildStairs`) | Capability |
| `JewellerBuilder` walls | One canted wall (the door face, 30.6 degrees off north) with a door in it, and a non-rectangular showroom; walls today run along x or z only (`BuildWallLine(bool alongX, ...)`, `DoorAt(..., bool alongX, ...)`) | Capability |
| `JewellerBuilder.BuildOutside`, `OutsideAreas` | Two streets, quay, yard, fire escape and the neighbour shells instead of street, side passage and alley | Data, plus the block's set as models (step 4) |
| Traversal links | Stair gate (a gate with a one-sided lock), basement window behind a padlocked grille (two barriers on one link), stair window from the landing | Data; the double barrier is new |
| `SecurityPass` | `ZoneTable` (Z2 side door, Z3 fire exit, Z4 two windows, Z5 one pane), `MaglockTable`, `Displays` (one display), `KeypadCentre`; the shutter is external | Data |
| `EscapePass` | `HideTable` (four spots), `PostTable`, `CarTable` | Data |
| `LightingPass` | `OutsideAreas`, `DarkByDay`, `FrontOfHouse`, `StandTable`, `FillTable`, `OutsideFills`; overcast day without a shadow-casting sun; wet ground | Data, plus the wet look (materials) |
| `PlanBoardModel`, `UI/Elements/PlanMap` | The storey split is by height for basement and ground floor; a first floor has to be a third sheet | Capability |
| `Tutorial/HintTable.cs` (72 place names), `WorldView.cs`, `Guidance.cs` | Anchors and lines that name the alley, the back door, the side passage, the workshop route | Data and text |
| `UI/PlanBoardCapture.cs`, `Level/StandPoints.cs` | Capture and stand points by room | Data |
| `RouteSolver` layout | Six entries, the gate and grille as gates in the graph; the build rule "at least 2 solutions per target, no tool in all" has to hold again. Open point: the glass cutter alone no longer gets in (every glazed way in has a padlock before it) | Data, balance |
| Snapshots: `LevelSnapshot.cs`, `ArtSnapshots.cs`, `SafeLootSnapshots.cs`, `BagSnapshots.cs`, `GearSnapshots.cs` | Camera poses by coordinate (113, 137, 19, 13, 5 literals); add the comparison camera of 2.3 | Data |

### 15.3 Tests

Carry over unchanged (no level place in them): `Bot`, `PlayerSenses`, `TestWorld`, `ContractTests`, `ControllerTests`,
`DeterminismTests`, `HudTests`, `InventoryTests`, `NoImguiTests`, `PauseTests`, `SafeLootTests`. Probably small edits only
(one to seven place names each, their own coordinates; to be confirmed per file): `IntelTests`, `LockTests`, `LockdownTests`,
`HidingTests`, `GlassSightTests`, `GuardTests`.

Rules carry over, places and coordinates are rewritten (level-bound; counts are place names and coordinate literals
found): `PreparedPlayer` (193, 53), `GuidedBot` (135, 26), `CivilianTests` (96, 13), `RouteTests` (60, 22), `DayPassTests`
(57, 9), `RecoveryTests` (49, 18), `PoliceTests` (45, 26), `LoopTests` (41, 7), `SecurityPassTests` (38, 28), `PlanTests`
(34, 40), `BlindRunTests` (34, 12), `AwarenessTests` (33, 19), `FeedbackTests` (31, 13), `EscapePassTests` (30, 4),
`DoorSwingTests` (29, 10), `JewellerTests` (27, 12), `LockPassTests` (26, 12), `IntegrationTests` (25, 10), `HeistTests`
(24, 15), `SearchTests` (22, 13), `LightingTests` (17, 12), `PlanBoardUiTests` (16, 0), `IntelConsistencyTests` (14, 4),
`AlarmTests` (13, 31), `EscapingPlayer` (12, 6), `UiTests` (12, 27), `AudioTests` (10, 17), `ArtImportTests` (10, 1),
`SessionTests` (9, 7), `MaterialTests` (8, 4), `HeldGearTests` and `HeldGearCapture` (7, 2), `DayTheftTests` (6, 3),
`OutcomeTests` (5, 4), `GearRuntimeTests` (4, 4), `SecurityArtTests` (3, 4), `GearImportTests` (1, 3), `TutorialTests`,
`PreparedRunTests`, `PreparedModels`, `LadderTests` (8, 4).

### 15.4 Models: what fits what

| Model (batch) | Fits | Note |
| --- | --- | --- |
| `SM_Door_Frame_Front_A` (01) | Front Door, 1.1 m opening in the canted face | fits |
| `SM_Door_Leaf_Front_A` (01) | not the front door of the image | the image has a pair of glazed leaves and a transom: new pair leaf and transom light |
| Leaf Veneer, frame Timber, iron Card (02) | Staff Door, Office Door | fits |
| Leaf Steel, frame Steel, iron Card (02) | Workshop Door | fits |
| Leaf Steel, frame Steel, iron Push (02) | Hall, Stair, Upper Stair, Upper Hall, Staff Room, Basement Stair, Cellar, Utility doors (8) | fits |
| Leaf Security, frame Security, iron Exit (02) | Side Door, Fire Exit | fits; the image's doors are plain grey steel, as the model |
| Leaf Security, frame Security, iron Secure, `SM_Door_Maglock_A`, `SM_Device_BreakGlass_A` (02) | Strong Room Door, Stockroom Door | fits |
| `SM_Door_Reader_A`, `_B` (02) | Staff, Workshop (A); Office, Strong Room, Stockroom (B) | fits |
| `SM_Device_Keypad_Alarm_A`, `SM_Door_Contact_A` (02) | Keypad by the side door; contacts on front door, side door, fire exit, both secure doors | fits |
| Door signs (02) | Staff only, Private, Workshop, Secure x2, Fire door x8 | fits |
| `SM_Case_Window_East`, `SM_Case_Window_Door_A` (01) | The one shop window: 3.2 m display in a 4.1 m window, bed 0.9 m under a 1.0 m sill | fits |
| `SM_Case_Window_West` (01) | nothing | the image has one shop window |
| `SM_Grille_Roller_A` (01) | not the image's shutter | interior grille, 3.0 m; the image has an external lath shutter, 4.1 m: new model |
| `SM_Case_Counter_A`, `SM_Case_Island_A`, `SM_Case_Tower_A`, `SM_Counter_Sales_A` (01) | Showroom, 4.8 x 5.8 m | fit, fewer of them; the fit-out plan is step 3's |
| `SM_Table_Consultation_A`, `SM_Prop_Chair_Consultation_A` (01) | Showroom, north-west corner | fit; no longer a hiding spot |
| `SM_Safe_A` and the nine loot models (05) | Strong room, stockroom, office, display | fit |
| `SM_Sec_Camera_A` x3, `SM_Sec_AlarmPanel_A`, `SM_Sec_FuseBox_A`, `SM_Sec_GlassBreak_A` x1 (04) | As section 6 | fit |
| `SM_Sec_Contact_Window_A` x2 (04) | Stair window, basement pane | fit |
| `SM_Sec_Contact_HeavyDuty_A` (04) | was the roof hatch | free; candidate for the fire exit instead of the door contact |
| `SM_Sec_BellBox_A` (04) | Street face of the side passage, where the image has a grey box | fits |
| `SM_Fit_*` (04) | Downlights, battens, exit signs, one window LED profile, island strip | fit; a second window profile is spare |
| Tools, gear, bags (08, 08b) | unchanged | |
| `Art/Export/level_door_refit.json`, `Tools/blender/drylib/level_l1.py` | the old shell and its 11 doors | regenerate for the 16 doors of this layout |

## 16. Removal list for step 3

Everything of the old level that goes when the grey-box of this layout lands.

| Where | What goes |
| --- | --- |
| `Assets/_Project/Editor/JewellerBuilder.cs` | The room and opening lists in `Build`; `LockTable`, `EntryGates`, `TraversalLinks`, `OutsideAreas`, `DayLights`, `EntryTable`, `GetawayTable`, `PeopleTable`, `Spawn`, `RotaFocus`, `SafeHinge`; the bodies of `BuildStairs`, `BuildRoof` (roof, parapet, hatch), `BuildOutside` (street, side passage, alley), `BuildProps`, `BuildTraversals` (roof ladder, hatch, light well, basement window), `BuildHeist` (cameras, loot, guard route), `BuildGetawaySpots`, `BuildDay` |
| `Assets/_Project/Editor/SecurityPass.cs` | `ZoneTable`, `MaglockTable`, `Displays` (west display), `KeypadCentre` |
| `Assets/_Project/Editor/EscapePass.cs` | `HideTable`, `PostTable`, `CarTable`, `FirstCarFront` |
| `Assets/_Project/Editor/LightingPass.cs` | `OutsideAreas`, `DarkByDay`, `FrontOfHouse`, `StandTable`, `FillTable`, `OutsideFills`, the fitting positions |
| `Assets/_Project/Editor/ModelPass.cs`, `SecurityArtPass.cs`, `ArtPass.cs`, `DoorRefit.cs`, `GearPass.cs` | Placement rows by old piece name (`Showroom`, `Table`, `DisplayBoxes`, `TableBoxes`, `SwingDoors`, `Beyond`; `Table`, `Moves`; `TrimTable`, `Outdoor`); the door refit read |
| `Assets/_Project/Editor/EncounterAudit.cs` | Point lists by old room and door names (29 names); the rules stay |
| Snapshot tools | Every pose in `LevelSnapshot.cs`, `ArtSnapshots.cs`, `SafeLootSnapshots.cs`, `BagSnapshots.cs`, `GearSnapshots.cs` |
| `Assets/_Project/Scripts/Tutorial/HintTable.cs`, `WorldView.cs` | Anchors and conditions on Alley, Back Door, Side Passage, Corridor camera at the staff room, Workshop as the way to the stockroom |
| `Assets/_Project/Scripts/UI/PlanBoardCapture.cs`, `Level/StandPoints.cs` | Old room lists |
| Tests | Old places in the level-bound files of 15.3. `LadderTests` (5 tests) loses its subject: the roof ladder and hatch are gone and the fire escape is a walkable stair; keep the ladder link type under test on a test world or drop the suite. `RouteTests` solutions "via the roof" and "via the window" and `PreparedRunTests` route A are re-derived |
| `docs/TUTORIAL_L1.md` | Section 2 (the outside: side passage, alley; the two shop windows). D2 "Every shop has a back door. The side passage runs to the alley."; D4 (Alley anchor); D7d "Staff rooms are at the back, by the back door" (it is upstairs by the fire exit); D7c1 "That keypad by the back door"; P1, P3, N0, N1 (back door); N0f; N2 (the west window vantage); N3 and N4 (the corridor as the place to wait and lift); N5 "through the workshop into the stock room"; N7 "out the back, round to the front"; section 9 decisions 4, 5 and 6; the T1 timeline |
| `docs/GDD.md` | L1 row of 11; room lists of the zone table in 12; 13.3 zone table and keypad position; 13.4 grille "inside each shop window"; 13.5 police tables (side passage, alley, light-well grate); 13.6 Post position (5, 0, 1.3); 13.7 spot table; 13.11; 13.12 and 13.14 (blind and prepared runs measured on the old level: to be measured again) |
| `docs/LEVEL_JEWELLER.md` | The whole file, replaced by this one |
| `docs/ART_BIBLE.md` | 7: shop window sill and head (0.6, 2.5 becomes 1.0, 2.9); 9: rows for alley, side passage, roof hatch, ladder, light-well grate; 5.2 alley flood |
| `docs/ART_PIPELINE.md` | Batch 6 (roof hatch, ladder, light-well grate become fire escape, stair gate, plinth grille) and batch 7 (exterior) scopes |
| Models | `SM_Case_Window_West` unused; `SM_Door_Leaf_Front_A` and `SM_Grille_Roller_A` replaced (15.4); `Art/Export/level_door_refit.json` regenerated |

## 17. Asset list for step 4

### 17.1 Building kit (shared by every zone)

| Kit piece | Used on | From the image |
| --- | --- | --- |
| Ashlar wall, buff, weathered; raised quoins; moulded string course; cornice with stone gutter; window architrave with keystone | B01 | jeweller front |
| Rendered wall, buff and white, stained and flaking | B02, B03, B05 upper, B08, B09, B11, B13 west | |
| Brick wall, red-brown, soot-stained; stone heads and sills | B04, B06, B07, B10, B12, B13 east, B14, B15, B16 | |
| Slate roof: plain slopes, hip, clay ridge and hip tiles, stone-coped gable, lead valley; moss at the eaves | all pitched roofs | |
| Chimney stacks in brick with clay pots (2, 3, 4 and 6 pots) | 14 stacks, 53 pots | |
| Sash window 2 over 2 in three sizes; small casement; dormer with slate-hung cheeks; rooflight | O05 to O07, O10, O13 to O15, O18 to O20, O23 to O25, O27 onwards | |
| Timber shopfront: pilasters, fascia, cornice, stall riser, large panes | O12, O16, O22, O26 | |
| Doors: glazed pair with transom (jeweller), part-glazed shop door, panelled house door, boarded opening | O01, O02, O11, O17, O21, O46, O45 | |
| Cast-iron downpipes and gutters | every front | |
| Ground: sandstone flags, granite kerb and coping, asphalt with patches and markings, concrete yard slabs, wet variants with puddles | G01 to G13, G17 | |

### 17.2 Zones for parallel asset agents

Every inventory id has one owner.

| Zone | Buildings | Openings | Props, vehicles, ground, boundaries, backdrop |
| --- | --- | --- | --- |
| Jeweller (exterior and shell) | B01, B02, B03 | O01 to O10 | P03, P04, P05, P34, P35, P36 |
| Cafe and lock-up shop | B04, B05 | O11 to O20 | P14 to P30 (tables, chairs, planters, awning) |
| Terrace row | B06 to B12 | O21 to O44 | P06, X06 |
| Yard | | | P31, P32, P33 (air conditioning), P37, P38 (bins), P39 to P43 (fire escape, landing, gate, cage panel, clutter), G13 |
| Cottages and brick block | B13, B14 | O45 to O56 | X07 |
| Quay and canal | | | P50 to P72 and P85 to P87 (railing), G11, G12, G15, G16, X02, X03 |
| Far bank and canal ends (views B, C, D; no collision) | B16 to B22 | O58 to O62 | P75 to P84 (walls, trees, narrowboats, lamps), G18, G19, G20, X08, K13, K14, K15 |
| Roadworks | | | P44 to P49, G14, X01 |
| Railway embankment and underpass | B15 (to real size; its canal arch O59 belongs to the far-bank zone) | O57 | P73, P74, G17, X04, X05, K10 |
| Street furniture | | | P01, P02, P07, P08, P09, P10, P11, P12, P13 |
| Streets | | | G01 to G10 |
| Vehicles | | | V01 to V04 (V01 is the getaway van of batch 9) |
| Backdrop | | | K01 to K09, K11, K12, X09 |

## 18. Decisions for sign-off

| # | Decision | Rejected |
| --- | --- | --- |
| 1 | The block is matched by one long-lens camera; the backdrop is laid out for the ground and does not line up from it | A wide camera that shows the sky and stretches the block (vehicles and houses up to 25 per cent wrong) |
| 2 | Kit storeys (3.0 m clear) and kit doors (1.1 x 2.1 m) everywhere in the jeweller, also where the image draws them otherwise | Storeys and doors to the drawn heights (the kit and every door model would no longer fit) |
| 3 | The streets meet at a right angle; the terrace row leans 6.5 degrees east as drawn | A skewed block |
| 4 | The gate closes the fire escape; the yard is open | A fence across the yard mouth, which the image does not have |
| 5 | The lean-to is the end of a side passage that is the staff corridor; the rear range across the back of the yard holds the strong room, the stairs and the stockroom | A free-standing porch; the secure rooms inside the corner block (no room: 31 m2) |
| 6 | Workshop and office upstairs, staff room upstairs by the fire exit | Everything on the ground floor as in the old level |
| 7 | No consultation room: the table stands in the showroom and is no hiding spot | A public room upstairs |
| 8 | No roof access | A ladder or hatch that the image does not show |
| 9 | The barred plinth window is a padlocked grille over a light shaft with the pane behind it: two barriers on one link | A fixed grille (no basement entry); an open pane on the street front of a jeweller |
| 10 | The external shutter is the lockdown grille and stays half raised at night | Shutter down at night (no smash-and-grab, and the picture changes) |
| 11 | One shop window, one display, one glass-break sensor | Two, as in the old level |
| 12 | Both windows on one alarm zone (Z4) | A zone a pane |
| 13 | The silver van is the crew's van on the free Street spot; the dark estate across the street is Oskar's car | Extra vehicles |
| 14 | Day start at the bus shelter; night start in front of the cottages at the van's nose | Starts in front of the door glass |
| 15 | Stage 1 police leave the basement grille unwatched | Every exit watched from stage 1 |
| 16 | Vehicles keep real sizes although the image draws two of them large | Cars to the drawn size |
| 17 | The cottage, the brick block behind it and the viaduct are at real size (integrator's decision: the night start is beside them); the far terrace behind the roadworks keeps its forced perspective because the player never gets near it | Everything at the drawn size (dwarf houses beside the player), or everything at real size (the far terrace would stand above the jeweller in the picture for no gain) |
| 19 | The foreground roofs B16 are the far-bank terrace; Quay Road runs on to the viaduct with its railing | The first pass's canal-side building on Quay Road (it would hide the underpass from the image's camera) |
| 20 | The far bank is real volume on its own layer without collision, hidden from the comparison camera except B16 | Flat cards (they show at 11 to 25 m); a far bank low enough to stay out of the concept frame (it would not close the view from the quay) |
| 21 | Canal 11.4 m (south arm) and 12.8 m (west arm) wide; far towpath 0.7 m above the water | |
| 22 | The cottage pair is read as one house 5.3 m wide, part rendered: the image has one door, and two cottages of 2.6 m would not be believable at real size | Two cottages |
| 18 | Street names Quay Road and Canal Side: working names for the documents only | |

## 19. Inferred, open and not verified

Inferred (marked `inferred` in the JSON and the inventory, never seen in the image): every interior; the rear range
B03 except 4 m of its yard wall; the depth of the side passage behind its first 1.5 m; the walls of the canal-side
building under its roofs (superseded: see 12.1); the backs of the block (X09); the barrier line across the
quay walkway beyond the image's left edge; the depth of every neighbour behind its front.

Open points for step 3: the showroom fit-out in 31 m2; coverage shares of the three cameras (audit); the guard's lap
as walked; the day route to the staff room re-timed; the route solver's two-solutions rule and the glass cutter's
role; Z4 as one zone; whether the stair window should sit on the landing rather than 0.4 m beside it.

Not verified: nothing was built or run in Unity. Collision, NavMesh, door swings in the plan (taken from the kit's
rules, not tested), stair headroom, the canted wall in the builder, and every sight line beyond the plan-and-height
check of `validate.py` are unverified. The camera pose was fitted in Python; it has not been set on a Unity camera, and
the mapping of pitch, yaw and vertical field of view to `Transform.eulerAngles` and `Camera.fieldOfView` follows
Unity's conventions as documented, not a test. Pixel coordinates of the reference points were read by eye from
enlarged crops with a 20 px grid: about 3 to 8 px each. The far bank was laid out from three views that are not metrically consistent; its positions and sizes are design choices checked only by the plan-level closure test at eye height (prisms from footprints: the humpback of the bridge, the roof shapes and the lower ends of the bridge parapets are not in the test). Nothing was checked from first-floor windows or from the fire escape landing, where the player stands 3.2 m higher. The reuse map and the removal list come from a search of the code for the old place names and for coordinate literals, and from the member lists of the editor passes; the files were not read line by line. No image was generated for this work package.

## 20. Grey-box build (M6-L1-greybox)

Built by `DryRun.EditorTools.L1Builder.Build` (menu Dry Run > Rebuild L1) into `Assets/_Project/Scenes/L1.unity` and
`L1_NavMesh.asset`, beside the Jeweller, which is untouched. The builder reads `docs/level/L1_block.json` at every
build, so no layout number is typed in C#; the scene carries the JSON's hash (`Level/Layout`, `L1Layout.sourceHash`)
and `L1ShellTests` fails when the scene is older than the JSON. Problems (door swings, openings off a wall, rooms or
ways in off the NavMesh, room volumes the plan board would misfile) fail the build and are listed in
`Builds/L1/audit.txt`. Pictures: `DryRun.EditorTools.L1Snapshots.Capture` (menu Dry Run > Capture L1 Snapshots) to
`Builds/L1`. Materials are flat grey-box colours generated into `Assets/_Project/Generated/L1` (not committed).

### 20.1 What is in the scene

| Object path | What |
| --- | --- |
| `Level/Jeweller/Basement`, `Ground`, `First` | Walls (centre lines, 0.2 m, posts at every corner, the canted door face as one oblique wall), floor slabs, roof slabs where nothing is above, the outer band of exterior walls through each slab, the side passage's parapet to 3.6 m |
| `Level/Jeweller/Stairs` | Both dog-legs: each flight a smooth ramp collider with visual steps, half landings, a spine wall between the flights, a rail where the first floor meets the void |
| `Level/Jeweller/Roof` | The corner block's hipped roof and chimneys |
| `Level/Jeweller/Ground/Window Display` | The closed-back display behind the shop window (bed and back) |
| `Level/Doors/<name>` | The 16 doors of `jeweller.floors[].doors`, named as the JSON names them: one-way leaves hinged where the JSON says, opening into the room it says; locks with tier, card level, one-sided side, `openByDay` from `day_open_doors`, `checkedAtClosing` on the three one-sided exterior doors. The front door's leaf is glass (one leaf, not the image's pair) |
| `Level/Traversals/Stair Gate` | The gate as a door (label "gate"), padlocked tier 1, opens by hand from the stair side; `EntryPoint` (Fire Escape) |
| `Level/Traversals/Fire Escape` | The walkable steel stair (ramp collider across the clear width between the cage panel and the wall), the landing, its balustrade and the yard-side handrail. Plain geometry, not a `TraversalLink` |
| `Level/Traversals/Basement Window` | `TraversalLink` with two barriers (`TraversalLink.barriers`): the padlocked grille on the facade (tier 1, the link's own `Lock`), then `Basement Pane` (glazing, by hand from the utility). `EntryPoint` (Basement Window) |
| `Level/Traversals/Stair Window` | `TraversalLink` with one barrier: the sash (glazing, by hand from the stairwell) |
| `Level/Traversals/Shop Window (smash)/Pane` | The laminated shop window as a `GlassPane` (crowbar only, reach, never a way in) |
| `Level/Rooms` | `RoomVolume`s for the 16 rooms (the stairwell is one volume over two storeys; the showroom and office are cut into strips along the canted wall), Street, Yard and Fire Escape (foot and landing, one anchor on each floor) |
| `Level/Outside/Ground`, `Quay`, `Canal` | Every walkable ground polygon as a slab with its kerb, a ground fill under the playable polygon, the quay wall and railing, water 2.2 m down |
| `Level/Outside/Buildings` | B04 to B06, B13 to B15 as shells with roofs, colliders on their faces and their openings as flat panels; the viaduct cut at its two arches |
| `Level/Outside/Props`, `Vehicles` | Props and vehicles as boxes at their real sizes; colliders on everything a person would bump into |
| `Level/Outside/Boundary` | One collider per non-own segment of `boundary.segments`, on its line, outside the polygon, at its height; the water-filled barriers, mesh panels and the underpass boom on them |
| `Level/Backdrop/FarBank` | Every JSON entry in `far_bank.ids` or with a `source` of view_B, view_C, view_D or "carried round" (B16 included: it is in `far_bank.ids`); no collision |
| `Level/Backdrop/Ring` | The rest of the backdrop: K01 to K11, the far terrace B07 to B12, the roadworks set, the underpass floor and its lights; no collision |
| `Level/Scouting/<stand>` | The seven stands as empty objects at their positions |
| `Level/Starts` | Day Start and Night Start, and `L1Walk` (places the player at the phase's start; dev keys F2 day and night light, F3 back to the start) |
| `Level/Getaway Spots/<name>` | `GetawaySpot` with cost and van position, painted bay |
| `Level/Lighting` | `PhaseLighting`: overcast day (soft sun, bright flat ambient); night with a raised ambient, the street, wall and tunnel lamps and one showroom security downlight; linear fog from 60 m |
| `Level/NavMesh` | Agent 0.35 m, climb 0.3 m, slope 45 degrees; doors, the gate and the window links left out of the bake |

The scene has no `HeistState`: no visit timer, loadout, plan board or end screen runs, so a walk never ends.

### 20.2 Changes to the JSON (through `Tools/level/build_block.py`)

| What | Before | After | Why |
| --- | --- | --- | --- |
| Fire escape landing P40 | centre (11.7, 3.2, 5.5), 2.2 x 1.0 m | centre (10.95, 3.2, 5.4), 3.7 x 1.2 m (x 9.1 to 12.8, z 4.8 to 6.0) | The stair window (x 9.3 to 10.2) was 0.4 m beyond the landing's end, so nobody could stand at it; and the fire exit's leaf (1.06 m, opening outwards) hit the landing's balustrade at 1.0 m |
| Fire escape stair P39 and traversal Fire Escape | foot z 1.2, head z 5.0 | foot z 1.0, head z 4.8 | The deeper landing; still 40 degrees, still behind the gate at z 0.9 |
| Traversal Stair Window start | (10.75, 3.2, 5.5) | (9.75, 3.2, 5.4) | On the landing, in front of the window |
| Hall Door `opens_into` | Hall | Corridor | Its leaf and the strong room door's leaf swept the same corner of the hall; it now opens in the direction of escape |
| Overlay check points "Fire escape, head / foot of the stair" | z 5.0 / 1.2 | z 4.8 / 1.0 | Follow the stair (check points only; the camera fit is unchanged) |

`validate.py` passes (9 checks); the three SVGs are regenerated.

### 20.3 Deviations from this document

- The basement light shaft is the JSON's 0.1 m between the facade's inner face and the pane: the climb is a scripted
  link, so it works, but no body fits it. The pane hangs on a ledge proud of the utility's south wall; the shaft is not
  cut through the ground slab or under the display. A real shaft needs about 0.6 m: open point for the layout.
- The grille hangs on the facade's outer face, not in the wall's middle, so it can be reached from the pavement.
- Arches (road arch, canal arch) are rectangular openings to their crowns; the roofs are prisms from the eaves to the
  ridge (hip and gable ends as they fall), not modelled slopes.
- The night ambient is raised above ART_BIBLE 3.1 (#2B3040 instead of #1A2030) so the grey-box reads at night.
- The fire escape ramp collider spans the clear width between the cage panel and the wall (0.9 m), the treads 0.8 m.

### 20.4 For the hook-up wave

- Security, loot, keys, the guard and his route, day people, police posts, hiding spots, the shutter, `SecurityPass`,
  `EscapePass`, `LightingPass` (and the bake), `EncounterAudit` and `RouteSolver` data, the room graph
  (`RoomGraph`), the tutorial and the art models are not in the scene.
- Doors, links, rooms and starts carry the JSON's names; `L1Layout` holds the boundary, the starts, the six ways in
  with their outside points and the scouting stands.
- The two dog-leg stairs and the fire escape stair are plain walkable geometry: the plan board shows them as rooms only;
  a link on both sheets needs an `IntelSubject` record added by the hook-up wave.
- `TraversalLink.barriers` (new): barriers in order from the start end; `BarrierFacing(position)` is the first locked
  one from the player's side. A link without barriers works as before through its own `Lock`.
- Doors whose hand needs it lie along -x from the hinge with a negative `openAngle`; `Door` handles both hands.
