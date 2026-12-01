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
| Lock-up shop B04 | Brick front on Canal Side, 3.8 m wide, 2.3 m deep; since 30-11 part of the jeweller on both floors (section 4.1) | visible |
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

Drawing: `docs/level/L1_jeweller_floors.svg` (also as a PNG preview, `Builds/map-scratch/preview/L1_jeweller_floors.png`).
Rooms are polygons or rectangles on wall centre lines (walls 0.2 m), as the builder works; every size below is a clear
size (between the walls' inner faces; `clear` in the JSON). Storey 3.0 m clear with a 0.2 m slab: floors at -2.6, 0.0
and +3.2 m, eaves 6.4 m. The image shows no interior beyond the lit display, the door glass and the blinds: every plan
is inferred.

### 4.1 30-11 enlargement

Jayme walked the grey-box (30-11): the showroom was far too small to walk round. His decision: the jeweller takes the
house next to it, the lock-up shop B04.

| What | 29-11 | 30-11 | Why |
| --- | --- | --- | --- |
| Parts | B01, B02, B03 | B01, B02, B03, B04 | The lock-up is taken over on both floors |
| Showroom | B01 alone: 4.8 x 5.8 m plus the entrance wedge, 31.1 m2 | B01, B04 and B02 in one room: 9.4 x 5.8 m, 53.2 m2 | B04 adds only 8.7 m2 of floor; only folding in the side passage passes 50 m2 |
| Party walls | B01 to B04, B01 to B02 | None on the ground floor (beams over the openings); none upstairs to B04 | One room to walk round |
| Side passage B02 | Staff corridor 2.1 x 5.8 m behind the side door | The east end of the showroom | 4.3: what it costs and how depth is kept |
| Rear range, ground | Hall 2.2, strong room 2.2, stockroom 1.8 m wide | Back Hall 4.6 x 3.2 m; Strong Room in the stockroom's bay | Fewer, larger rooms; one secure room |
| First floor | Office 2.4 m wide, workshop 2.2, upper hall 2.2, upper landing | Office 4.1 x 5.8 m with B04's upper floor; Workshop 2.8 x 3.4; Upper Hall (hall and landing in one) | The same rule upstairs |
| Basement | Storage 2.2, cellar passage 2.1 m wide | Cellar 4.6 x 5.6 m (the two in one) | Route D crosses it |
| Showroom fit-out | Counters, island, tower, sales counter, table (paper only) | Five pieces, built as grey-box boxes with collision, on two walking loops | Reduce and re-place the furniture, never squeeze the player |
| Ways in | 6 | 7: B04's shop door is the Canal Door | 5 |

| Rule (Jayme's brief, 30-11) | Target | Plan | Checked by |
| --- | --- | --- | --- |
| Showroom floor | at least 50 m2 | 53.2 m2 clear | `validate.py` 10; `L1JewellerPlanTests` (0.1 m grid count in the built scene) |
| Aisles of the walking loops | at least 1.4 m (the player and a guard side by side) | narrowest 1.40 m, at the sales counter's south-west corner | `validate.py` 10; test: a 1.38 m body swept along both loops, NavMesh legs straight |
| Dead-end pockets | none narrower than 1.2 m | none | test, with a 1.0 m control pocket that must be found |
| Rooms the player must cross | 2.8 m clear in the short direction; stairs 2.2 m, one corridor 1.5 m | Showroom 5.8, Back Hall 3.2, Upper Hall 2.8 (its arm in B01), Cellar 4.6, stairwells 2.2; no corridor | plan |
| Rear range east bay | merge the 2.2 m slices | Strong Room and Staff Room stay 1.8 m wide | The stair cannot move (its window O10 and its bump in B03's footprint are outside), so the bay east of it stays one 2.0 m slice a floor. Both rooms are dead ends nobody must cross: the strong room is the goal, the staff room's fire exit is a way out |

### 4.2 Rooms

| Floor | Room | Zone | Clear size | Area | 29-11 | Notes |
| --- | --- | --- | --- | ---: | --- | --- |
| Ground | Showroom | Public | 9.4 x 5.8 m (corner block, B04 and B02; the canted door face cuts the south-west corner) | 53.2 m2 | 4.8 x 5.8 m plus the wedge, 31.1 m2 | Front door on the canted face; Canal Door and canal window (B04's shopfront) on Canal Side; side door and keypad at the east end; shop window O03 with the closed-back display; staff door in the north wall |
| Ground | Back Hall | Staff | 4.6 x 3.2 m | 14.7 m2 | Hall 2.2 x 3.2 and Strong Room 2.2 x 3.2 | Packing bench; staff door from the showroom, stair door east |
| Ground | Stairwell | Staff | 2.2 x 4.2 m | 9.2 m2 | same | Dog-leg stair, two 40 degree flights per storey, half landings at +1.6 and -1.3 m |
| Ground | Strong Room | Secure | 1.8 x 3.2 m | 5.8 m2 | Stockroom 1.8 x 3.2 | Safe against the north wall, gold bar case and watch boxes on the east wall shelf; entered from the stairwell |
| First | Office | Staff | 4.1 x 5.8 m (with B04's upper floor; canted south-west corner) | 22.4 m2 | 2.4 x 5.8 m plus the wedge, 17.2 m2 | Manager: desk with the cash box and the safe code note; windows O05, O06 (B01), O13, O14 (B04). Desk 1.15 m off the south wall (01-12, was 0.76 m): the manager's chair behind it facing the monitor, pushed in at the knee-hole's west part; the visitor's chair in front of it; the knee-hole's mouth (2.5, 1.95) east of the chair. The grey-box desk (its collider: top, pedestal, modesty and end panels) and the knee-hole's volume stand on the desk's footprint in the JSON (`hiding` "desk": x 1.1 to 2.85, z 1.21 to 2.01, Batch43's desk as placed; walk 2: they stood on the cash box, 0.5 to 0.75 m west of it) |
| First | Workshop | Staff | 2.8 x 3.4 m | 9.5 m2 | 2.2 x 4.0 | Bench under window O07 |
| First | Upper Hall | Staff | L: an arm in B01 2.8 x 2.4 m, the part in B03 4.6 x 3.2 m | 21.3 m2 | Upper Hall 2.2 x 5.0 and Upper Landing 2.2 x 3.2 | Office door, workshop door, stair door |
| First | Stairwell | Staff | 2.2 x 4.2 m | 9.2 m2 | same | Stair window O10 in its south wall |
| First | Staff Room | Staff | 1.8 x 3.2 m | 5.8 m2 | same | Kitchen counter with the level 1 card, locker, notice board with rota and closing checklist, fire exit O09 |
| Basement | Basement Stairs | Staff | 2.2 x 4.2 m | 9.2 m2 | same | |
| Basement | Cellar | Staff | L: 4.6 x 5.6 m overall, under the back hall and the showroom's east half | 25.5 m2 | Storage 2.2 x 3.2 and Cellar Passage 2.1 x 5.8 | Racking (hiding spot) |
| Basement | Utility | Staff | 3.4 x 3.4 m | 11.6 m2 | same | Fuse box and alarm panel on the east wall; basement pane under the grille O04; door north into the cellar |
| Roof | | | | | | No access: the slate hip is not walkable and the image shows no hatch or ladder |

Outside rooms: Street (both streets, pavements and quay, Public), Yard (Public), Fire Escape (stair and landing, Staff).
### 4.3 Showroom fit-out and walking loops

`jeweller.furniture` and `jeweller.showroom_floor` in the JSON; built as grey-box boxes under `Level/Jeweller/Ground/Furniture`.

| Piece | Plan, x0, z0 to x1, z1 (m) | Height | Notes |
| --- | --- | ---: | --- |
| Display Island | 2.4, 2.5 to 4.6, 3.5 | 0.95 | Glass-topped; loop 1 runs round it |
| Sales Counter | 6.2, 2.0 to 6.8, 4.2 | 0.95 | Till on the staff side; 1.4 m to the east wall, open at both ends; loop 2 runs round it |
| Consultation Desk | -0.8, 5.3 to 0.3, 5.9 | 0.75 | North wall run, west end beside the canal display: one module, one chair tucked under it; no hiding spot (GDD 13.7) |
| Tower Case | 0.3, 5.3 to 0.85, 5.9 | 2.1 | North wall run: tall case, half a module |
| Wall Case | 0.85, 5.3 to 3.05, 5.9 | 0.95 | North wall run: two modules, the wall cabinet over it (1.35 to 2.1 m) the same 2.2 m |
| Watch Case | 3.05, 5.3 to 3.6, 5.9 | 2.1 | North wall run: tall case, half a module |
| Window display, O03 | x 1.3 to 4.5, 0.8 m deep | bed 0.9, closed back to 2.9 | Unchanged |
| Canal window display, O12 | z 3.6 to 5.5, 0.5 m deep | bed 0.6, open back | New: the showroom is seen through it from Canal Side |

| Loop | Corners (x, z) | Aisles (clear) |
| --- | --- | --- |
| Round the island | (1.5, 1.7), (5.4, 1.7), (5.4, 4.4), (1.5, 4.4) | south 1.6 (display bed to island), east 1.6 (island to counter), north 1.85 (island to wall case), west open to B04 |
| Round the sales counter | (5.4, 1.3), (7.5, 1.3), (7.5, 5.05), (5.4, 5.05) | west 1.6, east 1.4 (counter to east wall), south 1.9, north 1.7 |

Against the 29-11 list (counters, island, tower case, sales counter, consultation table): one counter fewer, and every piece but the island and the sales counter stands against a wall.

One shopfitter's system (walk of 01-12; Jayme: the cases were of random sizes and lengths, and a loose table with two
chairs stood by the canal door). Every case and counter is built from it (`Art/Blender/Batch41_L1_Showroom/sr_models.py`,
tested by `L1ShowroomFitTests`):

| Rule | Value |
| --- | --- |
| Module widths | 1.1 m and half a module, 0.55 m: island 2 x 1.1, sales counter 1.1 showcase + 1.1 solid top, wall case 2 x 1.1, tall cases 0.55, desk 1.1 |
| Plinth | 0.1 m, set back 0.05 m, painted steel (Batch01's cabinet) |
| Counter height | 0.95 m, deck 0.62 m |
| Wall units | 0.6 m deep, one front line at z 5.3, the run end to end from the canal display (x -0.8) to x 3.6 |
| Top line | 2.1 m (the door heads): tall cases and the wall cabinet |
| Shelf lines | 0.95, 1.35, 1.72 m: the tall cases' glass shelves on the counter top, the wall cabinet's underside and its shelf |
| Trim | aged brass (`Brass_Aged`) on every frame and edge, veneer carcasses |
| Consultation | a fitted desk at the west end of the run, out of the walking lines of the front door and the canal door (a 1.2 m body walks from each to the island loop); the loose table and its two chairs are gone |

### 4.4 The side passage and the security depth

| | 29-11 | 30-11 |
| --- | --- | --- |
| The side door opens into | Corridor (staff) | Showroom (public) |
| From the side door to the safe | corridor, hall door (none), strong room door (card 2, maglock), safe | showroom (camera), staff door (card 1), back hall (camera), stair door, strong room door (card 2, maglock), safe |
| What it costs | | The side door no longer leads straight into the staff zone. A night entry by the side door lands on the shop floor in the showroom camera's sweep, and routes A and D gain the staff door (pick 6 s, or the card) |
| How the depth is kept | | Every ground-floor way in (front door, canal door, side door) lands in the public showroom; the staff rooms lie behind the staff door (card 1) and the value behind the strong room door (card 2, maglock, alarmed) and the safe, whichever door is used. Only the first-floor fire exit and stair window and the basement window land in staff rooms, as before |
| Keypad | Corridor, east wall (8.15, 1.4, 0.75) | The same place, now in the showroom beside the side door: the 30 s entry route still works |

Security depth to the value: Showroom > Staff Door (card 1) > Back Hall > Stair Door > Stairwell > Strong Room Door
(card 2, maglock, alarmed) > Safe (code or drill, seismic). One secure room: the stockroom's stock is in the strong room.

Two readings of the image decide the plan:

1. The yard is open and the gate closes the stair. The image shows two bins in an open yard mouth and a spear-headed
   gate at the foot of the fire escape. The gate is therefore the stair's (a locked gate at the foot of an external
   escape stair is common practice), 0.9 m back from the street line, with a fixed bar panel along the stair's yard
   side. The yard is entered between the grey bin and the gate post (0.95 m).
2. The beige wall with the fire exit is the back of the yard. Read through the camera, that wall is 6 m behind the
   street line and 4 m of it are seen right of the chimney; the rest is hidden by the corner block's roof. The lean-to
   with the side door is the street end of a single-storey side passage that runs back to it. The image shows only the
   front 1.5 m of that roof under the air conditioning units; the rest is inferred.

## 5. Entrances

| Entrance | From | Into | Kind | In the image |
| --- | --- | --- | --- | --- |
| Front Door | Street, door face | Showroom | Glazed pair in a 1.1 m kit opening, transom light | O01, O02 |
| Canal Door (30-11) | Street, Canal Side | Showroom | The lock-up's part-glazed shop door, widened to the 1.1 m kit opening (was 0.9 m), thumb turn inside | O11 |
| Side Door | Street | Showroom (was Corridor) | Steel security door; the alarm's entry route, keypad beside it inside | O08 |
| Stair Gate, then Fire Escape | Street, 0.9 m inside the yard mouth | Fire Escape landing at +3.2 m | Padlocked gate; walkable steel stair, 40 degrees | P41, P39, P40 |
| Fire Exit | Fire Escape landing | Staff Room | Steel door, push bar inside | O09 |
| Stair Window | Fire Escape landing, 0.4 m from its west end | Stairwell, first floor | Sash window: glazing link | O10 |
| Basement Window | Street, at the plinth grille | Utility | Padlocked hinged grille over a 0.2 m light shaft, then the pane: glazing link | O04 |
| Shop Window | Street | reach to the display bed only | Smash for reach (crowbar); never a way in | O03 |
| Canal window (30-11) | Street, Canal Side | none: seen through | The lock-up's shop window, the second display; laminated, glass-break sensor, no reach target | O12 |
| First-floor front windows | | | Not reachable: 4.2 m sills (O13, O14: 3.9 m), nothing to climb | O05 to O07, O13, O14 |

Seven ways in (the old level had four) and one smash-and-grab.
## 6. Security

To be generated by the hook-up wave and checked by `EncounterAudit`; the numbers below are the data it needs (30-11 plan).

| Camera | Position | Yaw, sweep | Pitch | Covers |
| --- | --- | --- | --- | --- |
| Showroom | 3.0, 2.7, 5.75 (north wall) | 195 +- 35 | 22 | Side door, front door and canal door across its sweep, the island and the counter between; not the staff door behind it |
| Back Hall (was Corridor) | 3.85, 2.7, 9.15 (north-west corner) | 125 +- 35 | 22 | Staff door and stair door, each 76 per cent of its cycle (01-12: was 115 +- 25, which held the stair door all the time); blind under its bracket at the west end |
| Strong Room | 11.05, 2.7, 6.25 (over the door) | 25 +- 25 | 30 | The safe front and the shelf; the doorway is under its bracket (01-12: it hung in the north-west corner and held its only door at every sweep angle, an unavoidable cone) |

All cameras: fov 55, range 9, 9 s sine sweep. Coverage shares must be measured by the audit; the layout only places them.

| Guard | Detail |
| --- | --- |
| Route | Showroom (5.4, 2.6) > Showroom (2.0, 4.4) > Back Hall (6.0, 7.7) > Upper Hall (6.0, 7.7, +3.2) > Upper Hall (4.5, 4.8) > Office (1.3, 3.0) > Upper Hall (4.5, 8.2) > down and round again |
| Doors on it | Staff, Stair, Upper Stair, Office: never an exterior door (GDD 13.13 #16) |
| Lap | About 52 m: 37 s at 1.4 m/s plus seven 3 s stops, 58 s; an estimate until the builder walks it |
| Sight | fov 90, range 11; torch cone equals it |

| Loot | Value | Where |
| --- | ---: | --- |
| 3 jewellery trays | 12,000 each | In the safe, strong room |
| Gold bar case | 8,000 | Strong room shelf, east wall |
| 2 watch boxes | 4,000 each | Strong room shelf, east wall (the stockroom's stock) |
| Cash box | 1,500 | Office desk, first floor |
| Display watch | 1,500 | Window display bed, behind the laminated pane, the shutter and the showcase lock |

Total 55,000, unchanged.

| Alarm zone | Device | Target | Mode | Kind |
| --- | --- | --- | --- | --- |
| Z1 Front doors | Front Door Contact, Canal Door Contact | Front Door, Canal Door | Instant | Loud |
| Z2 Side door | Side Door Contact | Side Door | Entry route, 30 s | Loud |
| Z3 Fire exit | Fire Exit Contact | Fire Exit | Instant | Loud |
| Z4 Windows | Stair Window Contact, Basement Window Contact | each pane | Instant | Loud |
| Z5 Shop windows | Glass Break (O03), Glass Break Canal (O12) | each pane | Instant | Loud |
| Z6 Secure door | Strong Room Door Contact | Strong Room Door | Instant, tool-opened only | Loud |
| Z7 Safe | Seismic detector | Safe | 3 s drilling | Silent |
| Z8 Pendant | Panic pendant | Night guard | Radio | Silent |

| Item | Where |
| --- | --- |
| Alarm panel, fuse box | Utility, east wall (5.85, -1.35, 2.9) and (5.85, -1.25, 2.2); code 2481, standby battery dead |
| Keypad | Showroom, east wall beside the side door (8.15, 1.4, 0.75) |
| Bell box | Street face of the side passage: the grey service box P34 of the image |
| Closing checklist | Staff room notice board, next to the rota; day only: "alarm code 2481; checked at closing: front door, canal door, side door, fire exit" |
| Maglock, break-glass | Strong Room Door; break-glass on the strong room side (10.94, 1.18, 7.45) |
| Safe | Strong room, against the north wall (11.8, 0, 8.95), door facing south; seismic detector on its west side (11.38, 0.56, 9.05; it stood inside the safe until 01-12) |
| Shutter | The external roller shutter of the image is the lockdown grille of GDD 13.4: half raised day and night (bottom lath at 2.15 m), down in 3 s on a loud alarm while powered. The canal window has none (the image shows none) |
| Showcase | Access door of the window display O03, showroom side: tier 1, card level 1 |

Z4 holds both windows: one pane left ajar by day omits the zone at closing, so the other pane is unarmed as well.
Balance call for the gate; the alternative is one zone a pane.

## 7. Locks

Tools and times from `ToolCatalog` (GDD 8).

| Lock | Tier | keyLevel | Opens by hand from | Why |
| --- | --- | --- | --- | --- |
| Front Door | 2 | 0 | Showroom | Glazed and in the showroom camera's sweep |
| Canal Door (30-11) | 2 | 0 | Showroom | Part-glazed shop door on Canal Side; checked at closing |
| Side Door | 2 | 0 | Showroom | Entry route: 30 s to the keypad |
| Fire Exit | 2 | 0 | Staff Room | Push bar; relatches when it shuts, so it cannot be left unlatched |
| Stair Gate (link) | 1 | 0 | Fire Escape | Padlock outside, panic latch on the stair side |
| Basement grille (link) | 1 | 0 | nowhere | Padlock on the street side; the pane behind it is glazing: cutter 8 s or crowbar 1.5 s, by hand from the utility |
| Stair Window (link) | glazing | 0 | Stairwell | Cutter 8 s or crowbar 1.5 s; either leaves visible damage |
| Staff Door | 1 | 1 | | Showroom to the back hall (moved 30-11 from the showroom's east wall to its north wall) |
| Workshop Door | 1 | 1 | | |
| Office Door | 1 | 2 | | The guard's card, or a tool |
| Strong Room Door | 2 | 2 | | Maglocked, alarmed when opened by a tool; from the stairwell (the stockroom door's place) |
| Safe | 3 | 0 | | Drill or code |
| Showcase | 1 | 1 | | |
| Stair, Upper Stair, Staff Room, Basement Stair, Utility doors | none | | | Fire doors on push plates |

Mechanical locks block from outside only, card locks from both sides. Checked at closing: front door, canal door, side
door, fire exit. Not checked: the stair window and the basement pane, so either unlatched by day is open at night; the
pane still has the grille's padlock in front of it.

| Key | Where | Level |
| --- | --- | --- |
| Key card | Staff room kitchen counter | 1 |
| Key card | On the night guard's belt (`Pickpocket`) | 2 |
| Safe code note | Office desk | opens the safe |

Doors (leaf, frame, ironmongery from the batch 02 kit) are in `jeweller.floors[].doors` of the JSON: 13 doors (was 16;
the hall, upper hall, cellar and stockroom doors went with the merged rooms, the canal door came with B04), each a 1.1 x
2.1 m kit opening, with hinge side, swing and devices.
## 8. Day pass

Zones as in section 4 (30-11 plan). Six people, from `jeweller.day` in the JSON:

| Person | Stops |
| --- | --- |
| Shop Assistant | Till behind the sales counter (7.5, 3.1) 60 s; wall case (2.3, 4.8) 40 s |
| Jeweller | Bench in the workshop upstairs (4.2, 1.0) 90 s; packing bench in the back hall (5.0, 8.7) 20 s. His trip opens the workshop, upper stair and stair doors |
| Manager | Office desk, beside his chair (2.45, 2.55) 120 s; showroom floor by the staff door (6.2, 5.0) 45 s. His trip opens the office, both stair and staff doors |
| Day Guard | Post inside the front door (0.9, 1.6): 25 s facing the door, 25 s facing the floor |
| Customer A | Display island (3.5, 1.9), canal window display (-0.2, 4.4), sales counter (5.6, 3.1) |
| Customer B | Consultation table in the former lock-up (-0.1, 4.6) 90 s; window display back (3.0, 1.5) 25 s |

The tailgate window is at the staff door, in the showroom's north wall, when the manager walks back to the office. The
back hall camera (sweep 115 +- 25) covers the staff door from the back hall's far corner, so the first warning is as good
as certain and the taught behaviour (walk on, read, leave inside 10 s) carries over. From the staff door to the staff
room is about 12 m: the back hall, the stair door, two flights up and the staff room door.

Vantage points (`scouting` in the JSON), as measured in the built level with the art (`L1ProofTests`, 01-12: from each
stand the bot looks at every intel subject in range for 1 s; the Observer's rules, glass seen through):

| Stand | Teaches (asserted) | Not from here, though the JSON once said so |
| --- | --- | --- |
| Bus shelter on the quay (day start) | Front door, canal door, the Side Street bay (and the Street and Yard Mouth bays) | The showroom camera: 16.8 m off since 30-11, past the 12 m a camera is made out at |
| Cafe terrace, south table | Canal door, the Side Street bay | Anything inside the showroom: the canal window is met at a grazing angle and the cafe front closes the rest |
| Pavement at the canal window (30-11) | Canal door with its lock facts, the canal glass-break sensor, the showroom camera, the Side Street bay (and the showcase, the side door) | The canal door's contact: just above the door head from this line |
| Pavement at the shop window | Display watch, glass-break sensor, showcase with its lock, the front door's contact (through the clear glass), the basement window with the grille's padlock, the side door | Since 01-12 the basement window is learned here: its intel focus was on the pane under the pavement (fixed in `IntelPlacement`) |
| Quay railing opposite the shop | The Street, Yard Mouth and Side Street bays | The side door: 15 m off, past the 12 m a door is made out at |
| Beside the van | Side door, stair gate, stair window (sash), bins, the Street and Yard Mouth bays | The fire exit: its leaf is behind the landing's balustrade (seen from under the landing in the yard) |
| Yard mouth by the bins | Side door with its lock facts, stair gate, the Yard Mouth bay | The gate's padlock: read from 2.5 m, the stand is 3.7 m off (a step further in reads it) |
| Oskar's estate car across the street | The speaker's view, not a player stand | |

Observability, from `validate.py` on the 30-11 plan (rules of `docs/LEVEL_JEWELLER.md`: legitimate from a public stand
with doors shut; door open through doors that stand open by day; trespass from a staff or secure stand):

| Seen | Assets |
| --- | --- |
| Legitimate | Camera Showroom; Front, Canal, Side and Staff doors and the front, canal and side door contacts; the keypad (in the showroom since 30-11); Fire Exit; every traversal link (basement grille, stair gate, fire escape, stair window, shop window); stair window contact (through the glass from the yard); both glass-break sensors; bell box; the three getaway spots |
| Legitimate, door open | Camera Back Hall, Stair Door and Strong Room Door (from the showroom through the staff door and the stairwell) |
| Trespass, staff | Office, Workshop, Upper Stair, Staff Room, Basement Stair and Utility doors; fuse box; alarm panel; closing checklist; rota; level 1 card; safe code note; fire exit and basement window contacts |
| Trespass, secure | Camera Strong Room, safe, seismic detector, strong room door contact, strong room break-glass |
| Open points | Strong room camera, safe, seismic detector and strong room contact are seen only from inside the strong room, which nobody opens by day: night-only knowledge, as in the old level. The level 2 card is on a guard who is not there by day |

## 9. Entries, getaway spots, hiding, police

| Entry | Night spawn | Yaw | Faces |
| --- | --- | ---: | --- |
| Front Door | 0.9, -1.8 (Quay Road pavement, by the west end of the shop window) | 332 | The door from 2.9 m, from the side: out of the lines through the door glass, the canal glass and the window's clear strips (the terrace stand of 29-11 is in the canal window's view since 30-11) |
| Canal Door (30-11) | -3.2, 7.4 (Canal Side, past the cafe's south table) | 160 | The canal door from 4.6 m, north of the canal window's lines |
| Side Door | 7.15, -1.3 | 0 | The side door, 1.2 m |
| Fire Escape | 11.4, -0.9 | 25 | The stair gate past the bins, 2 m |
| Basement Window | 3.7, -1.2 | 0 | The grille, 1.2 m, in front of the closed back of the window display |

| Spot | Cost | Van centre, yaw | Why there |
| --- | ---: | --- | --- |
| Street | 0 | 12.0, -4.65, 90 | The loading bay where the image parks the van: 4 m from the stair gate, 6 m from the side door, 14 m from the front door, in full view of Quay Road |
| Side Street | 800 | -8.4, 5.6, 0 | The empty bay on Canal Side: 8 m from the front door, 7 m from the canal door, round the corner from Quay Road |
| Yard Mouth | 1,500 | 10.3, -2.2, 90 | On the pavement in front of the bins: 2 m from the gate, 3 m from the side door; 1.2 m walkway left |

| Hiding spot | Room | Stance |
| --- | --- | --- |
| Office desk knee-hole | Office | Crouch |
| Staff locker | Staff Room | Stand |
| Cellar racking (was the storage racking) | Cellar | Crouch |
| Bins | Yard, behind the two bins | Crouch |

No hiding spot in the showroom: the consultation table stands there, and GDD 13.7 allows none.

| Police post | Stage | Position, yaw | Watches |
| --- | ---: | --- | --- |
| Front | 1 | -4.6, 2.4, 110 | Front door, the door face and the canal door; not the shop-window face round the corner |
| Yard | 1 | 10.0, -2.6, 0 | Side door, stair gate, yard, fire escape |
| Canal Side | 2 | -5.6, 10.0, 150 | The canal door and the door face from the north |
| Quay Road | 2 | 15.5, -6.0, 285 | The shop-window face: shop window, basement grille; the loading bay |
| Entry 1 to 3 | 3 | -1.6, 0.2, 45 | Front door |

At stage 1 the basement grille is the one exit no officer watches, as the light well was in the old level.

## 10. Night start

Complaint about the first build: the player is caught straight away. Cause in the old layout: the spawn stood 1.2 m in
front of the glazed front door while the guard's first waypoint was 2.6 m behind it, and guards see through glass since
M4.15.

| | |
| --- | --- |
| Default night start | (13.9, 0, -2.9), yaw 285: on the pavement in front of the cottages at the nose of the van, 8 m east of the shop front, with the side passage, now the showroom's east end, and the yard between it and the guard |
| Checked by `validate.py` | A sight line from 48 guard eye points (every waypoint, every 0.5 m between waypoints on one floor, every door centre on his route, eye 1.6 m, range 11 m, any facing) and from the 3 cameras (cone plus sweep, range 9 m) to the chest (0.95 m) and the eye (1.65 m) of a player standing on the start. Walls, floor slabs and other buildings block; the door glass, the canal door's glass, the transom, the clear strips of the shop window, the canal window, the first-floor windows and every door on his route let it through |
| Result (30-11 plan) | Unseen; nearest guard point 10.1 m |
| Entry spawns | The same check on all five: unseen (nearest guard point 4.2 to 6.9 m). The front door spawn moved on 30-11: its old stand on the terrace pavement is seen through the canal window by the showroom camera and from two of the guard's showroom points |
| Not covered | Hearing (a start is silent), and the route as the NavMesh will walk it: the check uses straight lines between waypoints. The builder's audit walks the guard's legs on the baked NavMesh |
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
| X04 | Underpass barrier (7 m) | The road under the railway is shut at the near mouth: a boom on two posts with guard-rail panels under it. The road runs on under the railway to a street beyond, closed by a second road-closed barrier at the far mouth (K14, art only) | Box wall 2.0 m across the arch at the near mouth; nothing beyond it is walked |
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
| K14 | Underpass and the street beyond: the road runs on under the railway, a second road-closed barrier at the far mouth, yard walls, a cross street, two house fronts, one street lamp (Batch34 Beyond, BarrierFar, StreetLamp; no end wall since the viaduct rebuild) | 11 m behind the road arch and beyond | | D |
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

### 12.2 Surroundings after the first walk (01-12, `Batch36_L1_Surroundings`)

Jayme's first free walk found the far bank a flat lawn with one kind of tree in rows, nothing behind it, the bridge
leading nowhere, the canal ending at a wall past the bridge, the quay railing stopping at the barriers, and from the air
the world ending in grey. Batch 36 (zone `surroundings`, art only, no collision, no gameplay data changed) replaces
P81 and K13 of batch 27 and closes every horizon:

| Id | What | Where (x, z) |
| --- | --- | --- |
| G21, O64 | The canal runs on at full width 11 m past the bridge, then bends west on a 60 m radius round the mill, a cast-iron footbridge (O64) in the bend and a moored narrowboat, and passes under a road out of sight; towpath round the inside, quays with copings and a railing outside. A broad lock just past the bridge was tried first and dropped: through the arch its narrowing read as a wall across the canal. Walk 2 (01-12): from the quay, the pavements and the roadworks the canal still ended on a wall through the arch: Batch28's old canal head (a stone face across the water at z 58, right behind the bridge) and, 95 m off, the outer quay wall where the lines of sight meet the bend. The canal head is cut back to the towpath wall (x -27); from 16 to 26 degrees round the bend the outer quay wall turns into a soft bank (a stone toe 0.35 m over the water, a grass slope up over 9 m to ground 0.8 m higher than before), with the narrowboat moored against it at 42 degrees and the footbridge at 30 degrees in front of it, on those lines of sight; the wharf warehouse stands 7 m further north on the bank's top. Checked by `L1Walk2GeometryTests` (three eyes, quay wall under 15 % of the opening above the water) | lead-in x -24 to -11.2, z 58 to 66; bend round (-77.6, 66), water r 53.6 to 66.4, 0 to 78 degrees; run 16 m to the road |
| G20 | Past the viaduct the canal turns south along the back of the terrace K15 to a road at z -58 instead of ending at its quay wall (batch 26) | x 32.5 to 39.3, z -24.6 to -58 |
| P88 | Quay railing carried on (batch 21 posts and runs) along the near quay past the roadworks to the bridge, and round the outer quay of the bend | x -11.0, z 17.5 to 48; then the arc to 16 degrees (the soft bank beyond has none) |
| G22, P89 | West bank ground, uneven (lumps up to about 1 m, mud patches), a brick towpath wall with coping, garden walls, a field fence. Walk 2 (01-12), landform that reads from the quay: a bank from the towpath wall's top up to a ridge about 2 m over it (x -27 to -33), mounds of 0.5 to 1.8 m under the tree groups, the gravel path in a dip up to 1.1 m deep cut through the ridge (z 10.5 to 50; `westbank.py` MOUNDS, form) | x -80 to -27 (to -11.2 north of z 66), z 0 to 140 |
| G23 | Lane from the bridge's west end between houses to a chapel, setts, low walls, two lamp columns (each with an unshadowed 40 W point light at the lantern, Exterior layer only, range 8.9 m: L1ArtImport LampLights); a gravel path across the green with two benches and bramble drifts | z 50.3 to 54.7, x -31 to -69 |
| B23 to B29 | Lane row (4 houses), canal cottage, two pairs of cottages, chapel at the lane's end, four-storey mill with a 27 m chimney inside the bend, wharf warehouse on the outer bank, a terrace of six whose fronts look east through the trees | see `Art/Blender/Batch36_L1_Surroundings/westbank.py` |
| P81, K13 | Batch 35 library trees of eight species and three sizes in groups with clearings, garden trees, shrubs in drifts, hedges | placement rows naming batch 35 |
| K16 to K19 | The skirt (ground wherever no other zone has ground, also under the slits of the south far bank), the hill ring round the full circle (rises from 392 m to a crest of 18 to 38 m at 410 m, inside the player's 450 m far clip), far terrace streets with lit windows at night and woods; every model ends in `_Far` (no shadows) | 0 to 420 m from (2, 0) |

Batch 28 leaves holes for it (x -80 to -11.2, z 58 to 140; x 28.8 to 42, z -62 to -24.6). Checked by `L1SurroundingsTests` (PlayMode): from 18 stands
(streets, quay, yard, fire escape, the jeweller's windows on both floors, the roof), eight views each, by day and by
night, no ray below 2 degrees above eye level meets nothing (report `Builds/L1/void_sweep.txt`).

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

Step by step, with tools, on the 30-11 plan; step 3's route solver has to confirm them. Card and code facts as in GDD 13.
`L1JewellerPlanTests` walks the way in of A, B and C to the strong room with the Bot (locks open) and checks that
they share no room before the stairwell.

| Route | Day | Night | Tools | Take |
| --- | --- | --- | --- | ---: |
| A Code (taught) | Tailgate the manager through the staff door; back hall, stairs, staff room: read the checklist (code) and the rota; out by the side door (through the showroom) or the fire exit, both open by hand from inside | 1 Pick the side door (14 s). 2 Keypad 1 m inside on the right, now in the showroom: code, panel unset. 3 Cross to the staff door while the showroom camera sweeps the front of the shop (the staff door is behind its back). 4 Pick the staff door (6 s). 5 Under the back hall camera's bracket at the west end until his lap takes him upstairs. 6 Follow up; lift his card as he leaves the office. 7 Office: code note, cash box. 8 Down; strong room by card from the stairwell, safe by code: trays, gold case, watch boxes. 9 Showcase by card: display watch. 10 Out by the side door | Lock pick | 55,000 |
| B Window ajar | As A as far as the stairwell; unlatch the stair window on the way (not checked at closing: Z4 is omitted) | 1 Pick the gate padlock (6 s). 2 Up the fire escape; the window opens by hand, no alarm. 3 Stairwell, first floor: he passes here every lap, wait in the staff room. 4 Card lift, office, then down the stairwell to the strong room door: no ground-floor room crossed. 5 As A 8 and 9. 6 Leave by the window: the fire exit is still armed | Lock pick | 55,000 |
| C Power from below | Read BATTERY FAULT on the keypad by the side door; go down and see the fuse box in the utility; unlatch the basement pane beside it | 1 Pick the grille's padlock at the plinth, in view of the street (6 s). 2 Through the pane into the utility. 3 Fuse box: every zone and camera dead, no lockdown. 4 Hide in the cellar racking while the guard comes down to repair (4 s). 5 Up the basement stairs to the strong room door: pick it while the power is still off, or after his repair with the card. Safe: code note from the office, or the drill while the seismic zone is dead | Lock pick; drill if the code is skipped | 55,000 |
| D Power in thirty seconds | BATTERY FAULT and the fuse box, nothing unlatched | 1 Pick the side door. 2 Showroom, staff door (picked, 6 s), back hall, stairwell, down two flights, cellar, utility: about 21 m and five doors, about 12 s walking plus the pick, inside the 30 s. 3 As C from step 3 | Lock pick | 55,000 |
| E Forced | None | Crowbar the gate and the stair window, the side door or the canal door: loud alarm, lockdown holds the strong room; the office cash box and the display watch are what is left | Crowbar | about 3,000 |
| F Smash and grab | None | Crowbar through the shop window O03, reach the display watch before the shutter is down (3 s) | Crowbar | 1,500 |

| Route | What scouting has to reveal |
| --- | --- |
| A | Side door and its lock facts (yard mouth); the keypad (showroom, by day through the side of the shop); the code and "checked at closing" (checklist); the guard's route and his card (rota); the showroom and back hall cameras' sweeps; the safe code note's place |
| B | The fire escape, the gate padlock and the stair window (from the van or the quay); that the window opens from inside and is not on the checklist; the rota |
| C | The grille and its padlock (pavement); BATTERY FAULT (keypad); the fuse box and the pane beside it (utility); the cellar racking |
| D | BATTERY FAULT, the fuse box, and the way down counted in steps |
| E, F | Nothing: these are the blind runs the 25 per cent cap of GDD 13.12 is measured on |

Two entries, two routes that share nothing before the stairwell: A (side door, showroom, staff door, back hall) and C
(basement window, utility, cellar, basement stairs); B is a third (fire escape, stair window). The strong room has one
door, so every route ends through the stairwell.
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
| `SM_Table_Consultation_A`, `SM_Prop_Chair_Consultation_A` (01) | Showroom, north-west corner | the table is replaced by Batch41's fitted `SM_L1_Showroom_Desk_Consultation` (walk of 01-12); one chair stays, tucked under the desk; no hiding spot |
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
| `Level/Jeweller/Ground/Window Display`, `Canal window Display` | The closed-back display behind the shop window (bed and back); the open-backed bed behind the canal window (30-11) |
| `Level/Jeweller/Ground/Furniture` | The showroom fit-out of `jeweller.furniture` (30-11): five boxes with collision, in the NavMesh bake |
| `Level/Doors/<name>` | The 13 doors of `jeweller.floors[].doors`, named as the JSON names them: one-way leaves hinged where the JSON says, opening into the room it says; locks with tier, card level, one-sided side, `openByDay` from `day_open_doors`, `checkedAtClosing` on the three one-sided exterior doors. The front door's leaf is glass (one leaf, not the image's pair) |
| `Level/Traversals/Stair Gate` | The gate as a door (label "gate"), padlocked tier 1, opens by hand from the stair side; `EntryPoint` (Fire Escape) |
| `Level/Traversals/Fire Escape` | The walkable steel stair (ramp collider across the clear width between the cage panel and the wall), the landing, its balustrade and the yard-side handrail. Plain geometry, not a `TraversalLink` |
| `Level/Traversals/Basement Window` | `TraversalLink` with two barriers (`TraversalLink.barriers`): the padlocked grille on the facade (tier 1, the link's own `Lock`), then `Basement Pane` (glazing, by hand from the utility). `EntryPoint` (Basement Window) |
| `Level/Traversals/Stair Window` | `TraversalLink` with one barrier: the sash (glazing, by hand from the stairwell) |
| `Level/Traversals/Shop Window (smash)/Pane` | The laminated shop window as a `GlassPane` (crowbar only, reach, never a way in) |
| `Level/Rooms` | `RoomVolume`s for the 11 rooms (the stairwell is one volume over two storeys; the polygon rooms, showroom, office, upper hall and cellar, are cut into strips), Street, Yard and Fire Escape (foot and landing, one anchor on each floor) |
| `Level/Outside/Ground`, `Quay`, `Canal` | Every walkable ground polygon as a slab with its kerb, a ground fill under the playable polygon, the quay wall and railing, water 2.2 m down |
| `Level/Outside/Buildings` | B05, B06, B13 to B15 as shells (B04 is the jeweller's since 30-11) with roofs, colliders on their faces and their openings as flat panels; the viaduct cut at its two arches |
| `Level/Outside/Props`, `Vehicles` | Props and vehicles as boxes at their real sizes; colliders on everything a person would bump into |
| `Level/Outside/Boundary` | One collider per non-own segment of `boundary.segments`, on its line, outside the polygon, at its height; the water-filled barriers, mesh panels and the underpass boom on them |
| `Level/Backdrop/FarBank` | Every JSON entry in `far_bank.ids` or with a `source` of view_B, view_C, view_D or "carried round" (B16 included: it is in `far_bank.ids`); no collision |
| `Level/Backdrop/Ring` | The rest of the backdrop: K01 to K11, the far terrace B07 to B12, the roadworks set, the underpass floor and its lights; no collision |
| `Level/Scouting/<stand>` | The seven stands as empty objects at their positions |
| `Level/Starts` | Day Start and Night Start, and `L1Walk` (places the player at the phase's start; dev keys F2 day and night light, F3 back to the start) |
| `Level/Getaway Spots/<name>` | `GetawaySpot` with cost and van position, painted bay |
| `Level/Lighting` | `PhaseLighting`: overcast day (soft sun, bright flat ambient); night with a raised ambient, the street, wall and tunnel lamps and one showroom security downlight; linear fog from 60 m |
| `Level/NavMesh` | Agent 0.35 m, climb 0.3 m, slope 45 degrees; doors, the gate and the window links left out of the bake |

Since the hook-up (20.6) the scene runs the mission; `L1Walk` stays as the start placement and the dev keys.

### 20.2 Changes to the JSON (through `Tools/level/build_block.py`)

| What | Before | After | Why |
| --- | --- | --- | --- |
| Fire escape landing P40 | centre (11.7, 3.2, 5.5), 2.2 x 1.0 m | centre (10.95, 3.2, 5.4), 3.7 x 1.2 m (x 9.1 to 12.8, z 4.8 to 6.0) | The stair window (x 9.3 to 10.2) was 0.4 m beyond the landing's end, so nobody could stand at it; and the fire exit's leaf (1.06 m, opening outwards) hit the landing's balustrade at 1.0 m |
| Fire escape stair P39 and traversal Fire Escape | foot z 1.2, head z 5.0 | foot z 1.0, head z 4.8 | The deeper landing; still 40 degrees, still behind the gate at z 0.9 |
| Traversal Stair Window start | (10.75, 3.2, 5.5) | (9.75, 3.2, 5.4) | On the landing, in front of the window |
| Hall Door `opens_into` | Hall | Corridor | Its leaf and the strong room door's leaf swept the same corner of the hall; it now opens in the direction of escape |
| Overlay check points "Fire escape, head / foot of the stair" | z 5.0 / 1.2 | z 4.8 / 1.0 | Follow the stair (check points only; the camera fit is unchanged) |

`validate.py` passes (9 checks); the three SVGs are regenerated.

30-11 enlargement (section 4.1), through `build_block.py`:

| What | Before | After | Why |
| --- | --- | --- | --- |
| `jeweller.parts` | B01, B02, B03 | B01, B02, B03, B04 | The lock-up is the jeweller's |
| B04 `access`, `note` | see; a facade shell, not enterable | enter; part of the jeweller on both floors | |
| O11 Lock-up shop door | 0.9 m, z 2.4 to 3.3, access see | 1.1 m kit opening, z 2.35 to 3.45, access enter; the Canal Door | The kit door (decision 2); centre 0.05 m north to clear the corner post at z 2.2 |
| O12 Lock-up shop window | see | see, unchanged; the second display (`floors.ground.windows` "Canal window") | Seen through, never a reach |
| Boundary segment (-1.3, 6.0) to (-1.3, 2.2) | X06 "lock-up shop front" | own building, "jeweller, Canal Side front of the former lock-up (Canal Door)" | A boundary collider on it would block the canal door |
| Rooms, doors, windows of all three floors | 16 rooms, 16 doors | 11 rooms, 13 doors (section 4.2, 7) | Re-partition |
| Security, loot, guard, day, hiding, police, entries, scouting, zones, glazed and day-open doors | 29-11 plan | 30-11 plan (sections 6 to 9 data in the JSON) | Follow the rooms |
| Entry spawn Front Door | (-3.0, 3.6), yaw 135 | (0.9, -1.8), yaw 332 | The old stand is now seen through the canal window by the showroom camera and the guard (validate 7) |
| New: entry Canal Door, scouting stand "Pavement at the canal window", `furniture`, `showroom_floor`, `history`, room `clear` | | | |
| Traversal Shop Window (smash) | | `opening`: O03 | The builder finds its pane by it, not by being the only shop window |

`validate.py` passes 10 checks (10: the showroom's floor and loop aisles).

### 20.3 Deviations from this document

- The basement light shaft is the JSON's 0.1 m between the facade's inner face and the pane: the climb is a scripted
  link, so it works, but no body fits it. The pane hangs on a ledge proud of the utility's south wall; the shaft is not
  cut through the ground slab or under the display. A real shaft needs about 0.6 m: open point for the layout.
- The grille hangs on the facade's outer face, not in the wall's middle, so it can be reached from the pavement.
- Arches (road arch, canal arch) are rectangular openings to their crowns; the roofs are prisms from the eaves to the
  ridge (hip and gable ends as they fall), not modelled slopes.
- The night ambient is raised above ART_BIBLE 3.1 (#2B3040 instead of #1A2030) so the grey-box reads at night.
- The fire escape ramp collider spans the clear width between the cage panel and the wall (0.9 m), the treads 0.8 m.
- (30-11) B04's grey-box roof and chimney start at the kit storey's wall head, 6.4 m, not at its eaves of 5.8 m: the
  office's walls and ceiling are kit height (3.0 m clear) under the lock-up's roof. The art keeps the image's roof line.
- (30-11) The JSON's footprints of the jeweller are wall centre lines, of other buildings outer faces. B04 now follows
  the jeweller's rule, so its Canal Side face stands 0.1 m west of the line it stood on as a neighbour's shell.
- (30-11) The dormer window O15 is not cut into any wall: its sill (6.3 m) is above the first floor's wall head; the roof
  and the art carry it.
- (30-11) The first-floor walls of the B01 party line with B02 (x 6.0) stand on the showroom's ceiling with no wall under
  them: in the fiction a beam carries them.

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

### 20.5 The 30-11 enlargement in the grey-box

| Item | Result |
| --- | --- |
| Build | `Dry Run > Rebuild L1`: 11 rooms (12 room plans on 3 storeys), 13 doors and the gate, 7 ways in, audit clean; with the art import (default) 0 art problems |
| PlayMode suite, before (fresh worktree, 29-11 plan) | 458 total, 417 passed, 39 failed, 2 skipped |
| PlayMode suite, after (30-11 plan, art imported) | 463 total, 422 passed, 39 failed, 2 skipped: the same 39 failures (Jeweller-scene and gear assets a fresh worktree never generates), none in L1 |
| New tests (`L1JewellerPlanTests`) | showroom clear floor >= 50 m2; both walking loops swept with a 1.38 m body and walked straight on the NavMesh; no dead end under 1.2 m (control pocket found); all 13 doors walked both ways; routes from the side door, the basement window and the stair window reach the strong room sharing no room before the stairwell |
| Walk proof | `Dry Run > Capture L1 Plan Walk` (grey-box, `DRYRUN_L1_NO_ART=1`): 14 views `plan_*.jpg`; floor plans `L1_jeweller_floors.png` |

Art models that no longer match the 30-11 interior (for the art wave):

| Model | Id | Batch | Clash |
| --- | --- | --- | --- |
| SM_L1_Jeweller_B01_Shell | B01 | Batch29_L1_Jeweller | Modelled on B01's own footprint: its party walls to B04 (x 1.0) and B02 (x 6.0) and their inner faces stand in the showroom and the office if the shell models them; no collision |
| SM_L1_Jeweller_B02_Shell | B02 | Batch29_L1_Jeweller | A lean-to passage: its inside is now the showroom's east end (side door into the shop, keypad wall) |
| SM_L1_Jeweller_B03_Shell | B03 | Batch29_L1_Jeweller | Rear range rooms re-cut (back hall, strong room in the old stockroom bay, upper hall, cellar below); only its outside is unchanged |
| SM_L1_Jeweller_B01_ShopBackdrop | B01 | Batch29_L1_Jeweller | The showroom seen through the door and window glass is the 29-11 showroom |
| SM_L1_CafeLockup_LockupShop | B04, O11 to O15 | Batch30_L1_CafeLockup | A closed neighbour's shell: its back wall at x 1.0, its interior, a 0.9 m door that is static (the grey-box Canal Door is 1.1 m and opens; its glass leaf is hidden by the import), shop window goods instead of the second display, upstairs windows now the office's |

Unchanged and still matching: B01 roof, blinds O05 to O07, window display O03, the moving parts (O01, O03 shutter, O04, O08, O09, O10), P03, P04, P05, P34 to P36.

## 20.6 Hook-up (M6-L1-hookup)

`L1BuilderHeist.cs` (a part of `L1Builder`) places the mission from the JSON on every Rebuild L1; the objects below are
left out of the NavMesh bake, and the builder walks the guard's legs, the day people's stops, the hiding openings, the
police posts and the fuse box stand on the baked NavMesh (audit).

| Object path | From the JSON | Component |
| --- | --- | --- |
| `Level/Heist/Heist State` | `fuse_box` (stand 0.7 m in front) | `HeistState` (loot total 55,000) |
| `Level/Heist/Getaway Van` | `vehicles` V01 on the cost-0 spot | `Getaway`; the van model rides it |
| `Level/Jeweller/Ground/Furniture/Safe` | `security.safe` | `Lock` tier 3, `Safe` (3 trays), `SafeDoor` (no gameplay leaf) |
| `Level/Loot` | `loot` | 8 `Loot`: 3 trays, gold bar case, 2 watch boxes, cash box, display watch |
| `Level/Pickups` | `security.key_cards`, `notes` | `KeyCard` level 1 on the kitchen counter, `SafeCodeNote` on the office desk, the rota on the notice board (reveals the guard) |
| `Level/Security/Camera *` | `security.cameras` | 3 `SecurityCamera` (fov, range, sweep, period) |
| `Level/Security/Alarm` | `security.alarm`, `fuse_box`, `maglocks`, `shutter`, `showcase` | `AlarmPanel` (2481, no standby battery), `FuseBox`, `Keypad`, `AlarmCodeNote` (day only), bell box, 10 `Sensor` on Z1 to Z7, `BreakGlass`, `Shutter` (O03, bottom 2.15 to 1.0 m in 3 s) |
| `Level/Doors/Strong Room Door` | `maglocks` | `Maglock` with the magnet on the stairwell side |
| `Level/Doors/Front Door` | O01, O02 | a pair: the active leaf (lock, contact, entry) and `Door.pairPivot` |
| `Level/Jeweller/Ground/Window Display/Showcase` | `showcase` | `Door` + `Lock` tier 1, card 1 in the display back |
| Canal window O12 pane | Z5 Glass Break Canal | `GlassPane` (laminated, crowbar) |
| `Level/Security/Guard` | `guard` | `Guard` (route of 7 points on both floors, post at the first, level 2 `Pickpocket`, `PanicButton`), night only |
| `Level/Day/People` | `day.people` | 6 `Civilian`, day only |
| `Level/Hiding Spots` | `hiding` | 4 `HidingSpot`: office desk knee-hole, staff locker, cellar racking, bins |
| `Level/Police` | `police` | 7 `PolicePost` (the entry team as three), 3 car stands |
| `Level/Room Graph` | doors, traversals, `links` | `RoomGraph` |
| Furniture | | office desk (on the knee-hole entry's desk footprint), kitchen counter, strong room shelf, staff locker, cellar racking (grey-box, kit sizes) |

| Flow | Behaviour |
| --- | --- |
| Build settings | L1 first, the Jeweller second: a fresh game starts L1's day visit |
| Day | Start at the bus shelter; leaving by the van ends the visit; the plan board loads in L1 (`HeistState` sets `Session.Level`) |
| Plan board | The sheet above the ground floor is named First floor in L1 (3.2 m) |
| Night | At the planned entry with the planned loadout and van, else at the night start with the loadout screen |
| Shutter | Not raised by any player means (GDD 13.4: a keyholder resets it) |

| Test (`L1MissionTests`) | Checks |
| --- | --- |
| Mission_Is_Placed_From_The_Json | every item above, by room |
| Day_Visit_Then_Plan_Board_Then_Planned_Night_Stay_In_L1 | the whole flow in L1, the planned entry and bay, driving off ends the night |
| Every_Lock_Behaves_By_Its_Type | section 7 table; side door by hand from inside only; staff door by card from both sides |
| Front_Door_Opens_As_A_Pair | both leaves turn, mirrored, into the showroom |
| Front_Door_Contact_Raises_A_Loud_Alarm_Lockdown_And_The_Shutter_Drops | Z1, lockdown, maglock, shutter down in 3 s, police clock |
| Side_Door_Entry_Route_Gives_30_s_And_The_Code_Unsets_The_Panel, Side_Door_Without_The_Code_Alarms_After_30_s | Z2 entry route |
| Power_Cut_Inside_The_Entry_Delay_Kills_Zones_And_Cameras | route D |
| Guard_Walks_His_Round_Up_To_The_Office_And_Back, Careless_Player_In_The_Back_Hall_Is_Caught_By_The_Guard | the round, an arrest for a fact on the rota |
| Two_Nights_From_The_Same_Start_Run_The_Same | determinism |

Not done in the hook-up: the guided-bot prepared runs along routes A, B and C, the blind-run cap, `EncounterAudit` and
`RouteSolver` on L1, intel-per-stand tests, the tutorial anchors (`HintTable`). The art's shop and canal glass are part
of the shell models, so a smashed pane leaves the art glass standing (the import finds no separate glass to hide).

## 20.7 Proof (M6-L1-proof, 01-12)

| Point | Where | Result |
| --- | --- | --- |
| Careless runs | `L1ProofTests.Careless_*` | Canal door picked in the showroom camera's view: seen through its glass in 2 s (silent alarm, no HUD cue); front door opened: Z1, lockdown, shutter; shop window smashed: Z5, shutter. The end screen names no cause (only an arrest names who caught him): the cause is on the HUD's ALARM line, and not at all for a silent alarm |
| No silent entry without a scouted fact | `L1ProofTests.No_Silent_Entry_Without_The_Scouted_Fact` (7 ways in), `Window_Unlatched_By_Day_Lets_The_Night_In_Silently` (2) | Front and canal door: Z1 instant; side door: Z2 after 30 s; fire exit: Z3; stair gate: silent itself, but only the fire exit and the stair window lie behind it; stair window and basement window forced: Z4; the same windows unlatched by day: silent |
| Intel per stand | `L1ProofTests.Each_Stand_Teaches_What_The_Json_Says` (7 stands) | Section 8 table; the JSON's `sees` lists follow the measurement |
| Encounter audit, route solver | `L1BuilderAudit` (every Rebuild L1), `Builds/L1/encounter.txt`, `Builds/L1/routes.txt` | Clean: guard route, armed doors, reach, no doorway covered at every sweep angle, every security asset observable (the strong room's assets by trespass in it, as section 8 says); every target 16 to 24 solutions, 3 approach classes, no quiet blind full take; prepared routes A (side door, code), B (stair window ajar), C (basement pane ajar, power), D (power in 30 s) each take everything quietly on the lock graph |
| Guided prepared runs A, B, C | not done | See the proof report: the lock graph has the routes; a bot that scouts, plans and times the guard and the cameras through them is still to be built for L1 |
