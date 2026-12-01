"""Authoring script for docs/level/L1_block.json, the layout of the tutorial level (M6 map layout, step 2).

The JSON is what every later step reads. This script is how it was derived from the concept image: sizes and
positions measured in the image through the comparison camera (l1cam.py), snapped to the 0.1 m kit grid, plus the
parts the image cannot show (marked inferred). Change a number here, run this script, then validate.py,
plan_svg.py, overlay.py, annotate.py and inventory_md.py. Never edit the JSON by hand.

World: metres, Unity axes (x east, y up, z north). Origin: pavement level at the arris between the jeweller's
canted door face and its shop-window face. y 0 is the pavement and the jeweller's ground floor.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "docs", "level", "L1_block.json")

# --------------------------------------------------------------------------------------------------------------
# Camera of the concept image (fitted by calibrate.py to the fit points below; see docs/LEVEL_L1.md section 2)
CAMERA = {"pos": [-53.9, 24.3, -79.0], "yaw_deg": 35.5, "pitch_deg": 12.6, "focal_px": 7190.0,
          "cx": 1344.0, "cy": 812.0, "width": 2688, "height": 1520}
_cam_override = os.path.join(HERE, "camera_fit.json")
if os.path.exists(_cam_override):
    with open(_cam_override, encoding="utf-8") as fh:
        CAMERA.update(json.load(fh)["camera"])

# Kit metrics (GDD 3, ART_BIBLE 7)
FFL0, FFL1, FFLB = 0.0, 3.2, -2.6
CLEAR = 3.0
T = 0.1           # half wall thickness; jeweller room rectangles are on wall centre lines
DOOR_W, DOOR_H = 1.1, 2.1
EAVES = 6.4
KERB = 0.12

items = {"buildings": [], "openings": [], "props": [], "vehicles": [], "ground": [], "boundaries": [], "backdrop": []}
PREFIX = {"buildings": "B", "openings": "O", "props": "P", "vehicles": "V", "ground": "G", "boundaries": "X",
          "backdrop": "K"}


def add(cat, name, **kw):
    n = len(items[cat]) + 1
    e = {"id": "%s%02d" % (PREFIX[cat], n), "name": name}
    e.update(kw)
    e.setdefault("inferred", False)
    e.setdefault("px", None)
    e.setdefault("source", "inferred" if e["inferred"] else "concept_01")
    items[cat].append(e)
    return e["id"]


def r2(v):
    return [round(c, 2) for c in v]


def lerp(a, b, t):
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]


def along(a, b, s):
    """Point at s metres from a towards b."""
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    return lerp(a, b, s / d)


def building(name, footprint, storeys, eaves, ridge, roof, material, access, where, state="", **kw):
    kw.setdefault("base_y", 0.0)
    return add("buildings", name, footprint=[r2(p) for p in footprint], storeys=storeys, eaves=eaves,
               ridge=ridge, roof=roof, material=material, access=access, where=where, state=state, **kw)


def opening(bid, name, kind, a, b, sill, head, material, state, access, **kw):
    owner = [e for e in items["buildings"] if e["id"] == bid][0]
    kw.setdefault("where", "%s, %s" % (owner["name"].split(" (")[0], "first floor or above" if sill >= 2.4 else "street level"))
    return add("openings", name, building=bid, kind=kind, a=r2(a), b=r2(b), sill=sill, head=head,
               width=round(math.hypot(b[0] - a[0], b[1] - a[1]), 2), material=material, state=state, access=access,
               **kw)


def facade_run(bid, a, b, specs):
    """specs: (name, kind, centre along the facade from a, width, sill, head, material, state, access)."""
    ids = []
    for name, kind, s, w, sill, head, material, state, access in specs:
        ids.append(opening(bid, name, kind, along(a, b, s - w / 2), along(a, b, s + w / 2), sill, head, material,
                           state, access))
    return ids


def prop(name, kind, pos, size, yaw, material, state, access, where, **kw):
    return add("props", name, kind=kind, pos=r2(pos), size=r2(size), yaw=yaw, material=material, state=state,
               access=access, where=where, **kw)


# --------------------------------------------------------------------------------------------------------------
# 1. Streets, pavements, quay, canal (ground surfaces). Polygons in plan [x, z].
QUAY_W, QUAY_S = -11.2, -15.6            # outer face of the quay coping (west arm, south arm)
RAIL_W, RAIL_S = -11.0, -15.4            # railing line
WALK_W, WALK_S = -9.4, -13.4             # inner kerb of the quay walkway
BAY_W, BAY_S = -7.4, -11.2               # road side of the parking bays
KERB_E, KERB_N = -3.8, -3.6              # kerb of the terrace pavement (Canal Side), of the north pavement (Quay Road)
RW_Z = 17.5                              # roadworks barrier line across Canal Side
VIA_X = 17.0                             # west face of the railway viaduct at z -6.1; it runs 11 degrees east of north
ARCH_Z0, ARCH_Z1 = -9.6, -2.6
FG_X, FG_Z = round(VIA_X + 0.2 * (RAIL_S + 6.1), 2), BAY_S   # east end of the quay at the viaduct pier (was the canal-side building)
COT_Z = -0.6                             # front of the railway cottages
YARD_E = 12.8                            # east side of the yard (west wall of the cottages)

J1, J2, J3 = [0.0, 0.0], [6.0, 0.0], [-1.3, 2.2]
ROW_A = [-1.3, 6.0]                      # row facade: straight north to here, then 6.5 degrees east of north


def row(z):
    """Row facade line: 6.5 degrees east of north from ROW_A, 11.3 degrees north of terrace house 1 (as drawn)."""
    if z <= 22.5:
        return [ROW_A[0] + 0.114 * (z - ROW_A[1]), z]
    return [ROW_A[0] + 0.114 * (22.5 - ROW_A[1]) + 0.2 * (z - 22.5), z]


def via(z):
    return [round(VIA_X + 0.2 * (z + 6.1), 2), z]


add("ground", "Quay Road carriageway", kind="road", polygon=[[BAY_W, KERB_N], [via(KERB_N)[0], KERB_N],
    [via(FG_Z)[0], FG_Z], [FG_X, FG_Z], [FG_X, BAY_S], [BAY_W, BAY_S]],
    y=-KERB, material="asphalt, dark grey, patched", state="wet, reflecting the shop light",
    access="reach", where="east-west street in front of the shop window, from the canal bend to the viaduct")
add("ground", "Canal Side carriageway", kind="road", polygon=[[BAY_W, KERB_N], [KERB_E, KERB_N], [KERB_E, RW_Z],
    [BAY_W, RW_Z]], y=-KERB, material="asphalt, dark grey", state="wet", access="reach",
    where="north-south side street in front of the cafe, from the canal bend to the roadworks")
add("ground", "Junction, canal bend", kind="road", polygon=[[WALK_W, WALK_S], [BAY_W, WALK_S], [BAY_W, BAY_S],
    [BAY_W, KERB_N], [WALK_W, KERB_N]], y=-KERB, material="asphalt", state="wet, give-way dashes",
    access="reach", where="where the two streets meet at the quay corner")
add("ground", "Parking bays, Quay Road quay side", kind="bays", polygon=[[BAY_W, BAY_S], [FG_X, BAY_S],
    [FG_X, WALK_S], [BAY_W, WALK_S]], y=-KERB, material="asphalt, white bay lines", state="wet; two of three bays taken",
    access="reach", where="south side of Quay Road, between carriageway and quay walkway",
    bays=[{"name": "Quay bay west", "x0": -6.0, "x1": -0.3, "holds": "V02"},
          {"name": "Quay bay middle (short, hatched)", "x0": -0.3, "x1": 2.3, "holds": None},
          {"name": "Quay bay east", "x0": 2.3, "x1": 8.3, "holds": "V03"}])
add("ground", "Parking bays, Canal Side quay side", kind="bays", polygon=[[WALK_W, 2.9], [BAY_W, 2.9],
    [BAY_W, 13.7], [WALK_W, 13.7]], y=-KERB, material="asphalt, white bay lines", state="wet; south bay empty",
    access="reach", where="west side of Canal Side, against the quay walkway",
    bays=[{"name": "Canal Side bay south", "z0": 2.9, "z1": 8.3, "holds": None},
          {"name": "Canal Side bay north", "z0": 8.3, "z1": 13.7, "holds": "V04"}])
add("ground", "Canal Side, quay side strip", kind="road", polygon=[[WALK_W, KERB_N], [BAY_W, KERB_N], [BAY_W, 2.9],
    [WALK_W, 2.9]], y=-KERB, material="asphalt", state="wet", access="reach", where="south of the Canal Side bays")
add("ground", "Canal Side, quay side strip north", kind="road", polygon=[[WALK_W, 13.7], [BAY_W, 13.7],
    [BAY_W, RW_Z], [WALK_W, RW_Z]], y=-KERB, material="asphalt, mud tracked from the works", state="wet, dirty",
    access="reach", where="north of the Canal Side bays, up to the barriers")
add("ground", "Loading bay, north kerb", kind="bays", polygon=[[9.2, KERB_N], [15.0, KERB_N], [15.0, -5.8],
    [9.2, -5.8]], y=-KERB, material="asphalt, dashed white line", state="wet; taken by the van V01",
    access="reach", where="north kerb of Quay Road in front of the cottages, east of the yard",
    bays=[{"name": "Loading bay", "x0": 9.2, "x1": 15.0, "holds": "V01"}])
add("ground", "North pavement", kind="pavement", polygon=[[KERB_E, 0.0], [KERB_E, -2.4], [-2.6, KERB_N],
    [via(KERB_N)[0], KERB_N], via(COT_Z), [YARD_E, COT_Z], [YARD_E, 0.0], [0.0, 0.0], [-1.3, 2.2], [KERB_E, 2.2]],
    y=0.0, material="sandstone flags, random lengths, some cracked", state="wet, strong warm reflections under the door and window",
    access="reach", where="in front of the jeweller, the yard and the cottages")
add("ground", "Terrace pavement", kind="pavement", polygon=[[KERB_E, 2.2], [-1.3, 2.2], [-1.3, 6.0],
    row(RW_Z), [KERB_E, RW_Z]], y=0.0, material="sandstone flags", state="wet", access="reach",
    where="east side of Canal Side, in front of the lock-up shop, the cafe and the first terrace house")
add("ground", "Quay walkway, west arm", kind="pavement", polygon=[[QUAY_W, QUAY_S], [WALK_W, QUAY_S],
    [WALK_W, RW_Z], [QUAY_W, RW_Z]], y=0.0, material="sandstone flags, granite coping 0.45 m wide with moss in the joints",
    state="wet", access="reach", where="along the canal on the west side of Canal Side")
add("ground", "Quay walkway, south arm", kind="pavement", polygon=[[WALK_W, QUAY_S], [FG_X, QUAY_S],
    [FG_X, WALK_S], [WALK_W, WALK_S]], y=0.0, material="sandstone flags, granite coping", state="wet",
    access="reach", where="along the canal on the south side of Quay Road")
add("ground", "Service yard", kind="yard", polygon=[[8.3, 0.0], [YARD_E, 0.0], [YARD_E, 6.0], [8.3, 6.0]], y=0.0,
    material="concrete slabs, stained", state="wet, littered under the stair", access="reach",
    where="beside the shop, between the side passage and the cottages")
add("ground", "Roadworks ground", kind="works", polygon=[[QUAY_W, RW_Z], row(RW_Z), row(50.0), [QUAY_W, 50.0]],
    y=-0.15, material="mud, broken asphalt, sub-base, spoil", state="wet, rutted, open trench", access="see",
    where="Canal Side north of the barriers")
add("ground", "Canal, west arm", kind="water", polygon=[[-24.0, -27.0], [QUAY_W, -27.0], [QUAY_W, 58.0],
    [-24.0, 58.0]], y=-2.2, material="water, dark green-grey; quay wall of coursed rubble with algae at the waterline",
    state="still, rippled reflections of the lamps", access="see", where="west of Canal Side")
add("ground", "Canal, south arm", kind="water", polygon=[[QUAY_W, -27.0], [FG_X, -27.0], [FG_X, QUAY_S],
    [QUAY_W, QUAY_S]], y=-2.2, material="water; quay wall of coursed rubble", state="still", access="see",
    where="south of Quay Road, ending at the canal-side building")
add("ground", "Underpass floor", kind="road", polygon=[via(ARCH_Z0), [via(ARCH_Z0)[0] + 9.0, ARCH_Z0],
    [via(ARCH_Z1)[0] + 9.0, ARCH_Z1], via(ARCH_Z1)], y=-KERB, material="asphalt", state="wet at the mouth, lit by two tunnel lights",
    access="see", where="under the railway, east end of Quay Road")

KERBS = [
    {"name": "North kerb, Quay Road", "line": [[-2.6, KERB_N], via(KERB_N)], "height": KERB},
    {"name": "Corner radius", "line": [[KERB_E, -2.4], [-3.45, -3.25], [-2.6, KERB_N]], "height": KERB},
    {"name": "East kerb, Canal Side", "line": [[KERB_E, -2.4], [KERB_E, RW_Z]], "height": KERB},
    {"name": "Quay walkway kerb, west arm", "line": [[WALK_W, WALK_S], [WALK_W, RW_Z]], "height": KERB},
    {"name": "Quay walkway kerb, south arm", "line": [[WALK_W, WALK_S], [FG_X, WALK_S]], "height": KERB},
]
QUAY = {"coping_outer": [[QUAY_W, 50.0], [QUAY_W, QUAY_S], [FG_X, QUAY_S]], "railing": [[RAIL_W, RW_Z],
        [RAIL_W, RAIL_S], [FG_X, RAIL_S]], "coping_y": 0.0, "water_y": -2.2, "wall_height": 2.2,
        "railing_height": 1.1, "railing_post_spacing": 2.3}

# --------------------------------------------------------------------------------------------------------------
# 2. Buildings
SLATE = "Welsh slate, dark grey, mossy at the eaves, red clay ridge and hip tiles"
B_J = building("Jeweller, corner block", [J1, J2, [6.0, 6.0], [1.0, 6.0], [1.0, 2.2], J3], 2, EAVES, 7.8,
               {"shape": "hipped", "ridge": [[1.6, 2.6], [6.0, 2.6]], "pitch_deg": 28, "hips_to": [J1, J3],
                "gable_east": True, "material": SLATE,
                "chimneys": [{"pos": [5.7, 2.6], "size": [1.1, 1.7, 0.7], "pots": 4, "top": 9.5},
                             {"pos": [1.6, 5.6], "size": [0.7, 1.0, 0.5], "pots": 2, "top": 8.6}]},
               "ashlar sandstone, buff, weathered; raised quoins at every corner; moulded string course at 3.5 m; "
               "cornice and stone gutter at the eaves", "enter",
               "street corner, canted door face to the south-west, shop-window face to the south",
               state="lit inside on both floors; cast-iron downpipe at the south-east corner", basement=True)
B_P = building("Jeweller, side passage (lean-to)", [[6.0, 0.0], [8.3, 0.0], [8.3, 6.0], [6.0, 6.0]], 1, 3.6, 3.6,
               {"shape": "flat", "material": "felt, moss, standing water", "top": 3.6}, "rendered masonry, buff, stained; "
               "conduits and three service boxes on the street face", "enter", "east side of the corner block, on the street line",
               state="wall lamp over the side door lit", note="visible: street face and the front 1.5 m of the roof; "
               "the rest of its depth is inferred (hidden behind the air conditioning units and the stair)")
B_R = building("Jeweller, rear range", [[3.6, 6.0], [YARD_E, 6.0], [YARD_E, 9.4], [10.8, 9.4], [10.8, 10.4],
               [8.4, 10.4], [8.4, 9.4], [3.6, 9.4]], 2, EAVES, EAVES,
               {"shape": "flat", "material": "felt, stone coping flush with the wall head", "top": EAVES},
               "rendered masonry, buff", "enter", "across the back of the yard and behind the corner block",
               state="first-floor window lit, lamp over the fire exit", inferred=True, px=[1625, 470],
               note="seen in the image: only the south wall east of x 8.5 (fire exit, stair window, wall lamp). Everything "
               "else of this range is hidden behind the corner block's roof and is inferred")
B_L = building("Lock-up shop (brick, dormer)", [J3, [-1.3, 6.0], [1.0, 6.0], [1.0, 2.2]], 2, 5.8, 7.2,
               {"shape": "mono-pitch, the west slope of the corner roof", "ridge": [[1.0, 2.2], [1.0, 6.0]],
                "material": SLATE, "dormers": [{"pos": [-0.4, 3.9], "width": 1.1, "height": 1.2, "cheeks": "slate-hung"}],
                "chimneys": [{"pos": [0.3, 5.8], "size": [1.6, 1.3, 0.6], "pots": 4, "top": 8.4}]},
               "red-brown brick, stone window heads and sills; dark painted timber shopfront", "enter",
               "Canal Side, between the jeweller's door face and the cafe", state="shop window lit warm", px=[960, 505],
               note="depth 2.3 m. Since 30-11 part of the jeweller on both floors: its ground floor is the west end of the showroom, "
                    "its upper floor the office; its shop door is the jeweller's Canal Door, its shop window the second display")
CAFE_A, CAFE_B = [-1.3, 6.0], row(14.4)
B_C = building("Cafe", [CAFE_A, CAFE_B, [3.9, 13.9], [3.3, 6.0]], 2, 5.4, 6.8,
               {"shape": "gabled, ridge parallel to the street", "ridge": [[0.9, 6.0], [1.8, 14.1]], "material": SLATE,
                "rooflights": 1, "chimneys": [{"pos": [1.2, 8.6], "size": [1.5, 1.3, 0.6], "pots": 4, "top": 8.2}]},
               "white painted brick above; dark grey painted timber shopfront with a continuous fascia", "see",
               "Canal Side, next to the lock-up shop", state="open, interior lit warm, tables laid", px=[760, 455])
R3_B = row(22.5)
B_T1 = building("Terrace house 1 (brick shop, lit doorway)", [CAFE_B, R3_B, [5.08, 22.0], [3.9, 13.9]], 2, 5.2, 6.5,
                {"shape": "gabled, ridge parallel to the street", "ridge": [[1.8, 14.1], [2.8, 22.2]], "material": SLATE,
                 "rooflights": 1, "chimneys": [{"pos": [2.3, 18.2], "size": [1.4, 1.2, 0.6], "pots": 4, "top": 7.8}]},
                "red-brown brick, stone dressings; dark shopfront; stone door surround", "see",
                "Canal Side; the roadworks barrier stands in front of it", state="wall lamp over the door lit", px=[555, 400])
far = [(28.75, 5.0, "Terrace house 2 (brick, dark shopfront)", "red-brown brick, dark timber shopfront", 3, 6),
       (33.55, 4.8, "Terrace house 3 (pale stone)", "pale ashlar or render, weathered", 2, 4),
       (38.75, 4.6, "Terrace house 4 (pale render)", "pale render, stained", 2, 0),
       (43.2, 4.4, "Terrace house 5 (brick)", "red-brown brick", 2, 4),
       (47.6, 4.2, "Terrace house 6 (pale render)", "pale render", 2, 0),
       (52.0, 4.1, "Terrace house 7 (brick, end of view)", "red-brown brick", 2, 4)]
FAR_IDS = []
FAR_PX = [[400, 335], [305, 300], [220, 285], [148, 270], [88, 262], [30, 255]]
z_prev = 22.5
for z_end, eav, nm, mat, nwin, pots in far:
    a, b = row(z_prev), row(z_end)
    FAR_IDS.append((building(nm, [a, b, [b[0] + 4.5, b[1] - 0.5], [a[0] + 4.5, a[1] - 0.5]], 2, eav, eav + 1.3,
                             {"shape": "gabled, ridge parallel to the street", "material": SLATE,
                              "chimneys": ([{"pos": r2(lerp(a, b, 0.95)) and [round(b[0] + 2.2, 2), round(b[1] - 0.4, 2)],
                                             "size": [1.3, 1.1, 0.6], "pots": pots, "top": eav + 2.4}] if pots else [])},
                             mat, "see", "Canal Side, north of the roadworks barriers",
                             state="dark, no lit windows", px=FAR_PX[len(FAR_IDS)], note="behind the roadworks: set dressing. Eaves heights fall "
                             "with distance as drawn in the image (forced perspective)"), a, b, nwin, eav))
    z_prev = z_end
B_COT = building("Railway cottage (one house, part rendered)", [[YARD_E, COT_Z], via(COT_Z), via(4.4), [YARD_E, 4.4]], 2, 5.3, 7.0,
                 {"shape": "gabled, ridge parallel to the street, stone-coped gable to the yard", "ridge": [[YARD_E, 1.9], via(1.9)],
                  "material": SLATE, "rooflights": 1,
                  "chimneys": [{"pos": [17.2, 1.9], "size": [1.6, 1.2, 0.6], "pots": 6, "top": 8.6}]},
                 "west half white painted render, flaking; east half red-brown brick; stone sills", "see",
                 "Quay Road, between the yard and the viaduct", state="dark, ground-floor openings partly boarded")
B_EY = building("Brick block behind the cottages", [[YARD_E, 4.4], via(4.4), via(11.5), [YARD_E, 11.5]], 3, 7.8, 9.6,
                {"shape": "gabled, ridge east-west", "ridge": [[YARD_E, 8.0], via(8.0)], "material": SLATE,
                 "chimneys": [{"pos": [13.4, 6.4], "size": [0.9, 1.6, 0.9], "pots": 4, "top": 11.4}]},
                "red-brown brick, soot-stained; five windows in the wall facing the yard", "see",
                "east side of the yard, behind the cottages", state="dark", px=[1800, 425])
B_VIA = building("Railway viaduct and embankment", [via(-60.0), [via(-60.0)[0] + 9.0, -60.0], [via(60.0)[0] + 9.0, 60.0],
                 via(60.0)], 1, 5.6, 7.0,
                 {"shape": "embankment crest with two tracks", "material": "ballast, ivy and scrub on the west slope",
                  "parapet_top": 6.6, "track_y": 7.0},
                 "red-brown brick abutments and spandrels, sandstone voussoirs, string course and coping; ivy", "see",
                 "east end of Quay Road, running north-south", state="two tunnel lights lit; no train", px=[2480, 640])
B_FG = building("Far-bank terrace (foreground roofs)", [[-14.0, -32.2], [-4.0, -32.2], [-4.0, -40.2], [-14.0, -40.2]],
                2, 5.3, 8.0, {"shape": "gabled, ridge parallel to the canal, rear outshots", "ridge": [[-14.0, -36.2], [-4.0, -36.2]], "material": SLATE,
                              "rooflights": 3,
                              "chimneys": [{"pos": [-13.4, -37.0], "size": [1.2, 1.4, 0.9], "pots": 3, "top": 9.6},
                                           {"pos": [-9.0, -36.2], "size": [1.4, 1.2, 0.7], "pots": 4, "top": 9.6},
                                           {"pos": [-11.5, -33.6], "size": [0.6, 0.7, 0.6], "pots": 0, "top": 7.2}]},
                "red-brown brick, soot-dark; back windows lit warm; slate roofs and three chimney stacks", "see",
                "far bank of the south arm, across the water from the quay corner and the estate car", base_y=-0.5,
                state="two back windows lit", px=[2500, 1330], source="concept_01 (roofs), view_B (canal side)",
                note="concept_01 shows its roofs in the bottom right corner; read through the camera they stand on the far bank, 36 m south of "
                "the shop front, not at the east end of Quay Road as the first pass had it (a 6 m building there would hide the underpass "
                "that the image shows). View B shows the same terrace from the shop window: its backs and garden walls face the water")

# --------------------------------------------------------------------------------------------------------------
# 3. Openings
CH = (J1, J3)                                                       # canted door face
O_FRONT = opening(B_J, "Front door", "door, glazed pair", along(J1, J3, 0.4), along(J1, J3, 1.5), 0.0, DOOR_H,
                  "two glazed leaves in a dark painted frame, brass pull handles", "shut; showroom lit behind", "enter",
                  note="kit opening 1.1 x 2.1 m; the image shows a pair of leaves, so the leaf is a new pair model")
opening(B_J, "Front door transom light", "window, fixed", along(J1, J3, 0.4), along(J1, J3, 1.5), DOOR_H, 2.7,
        "one pane, dark frame", "lit", "see")
O_SHOP = opening(B_J, "Shop window", "shop window", [0.85, 0.0], [4.95, 0.0], 1.0, 2.9,
                 "three laminated panes in a dark frame; external steel roller shutter, housing under the string course",
                 "shutter half raised (bottom lath at 2.15 m); display lit: busts with necklaces, ring trays", "reach",
                 note="glass is smashed for reach only (GDD 13.3 Z5); never an entry")
O_GRATE = opening(B_J, "Basement grille", "window, barred", [2.9, 0.0], [4.5, 0.0], 0.05, 0.57,
                  "seven wrought-iron bars in a hinged frame, padlocked; a pane behind it at the foot of a light shaft",
                  "shut; dark behind", "enter", note="traversal link into the basement utility room")
opening(B_J, "First-floor window, door face", "window, sash 2 over 2", along(J1, J3, 0.65), along(J1, J3, 1.6), 4.2, 5.7,
        "painted timber sash in a stone architrave with keystone", "lit, venetian blind three-quarters down", "see")
opening(B_J, "First-floor window, south west", "window, sash 2 over 2", [1.25, 0.0], [2.2, 0.0], 4.2, 5.7,
        "painted timber sash in a stone architrave with keystone", "lit, venetian blind half down", "see")
opening(B_J, "First-floor window, south east", "window, sash 2 over 2", [3.75, 0.0], [4.7, 0.0], 4.2, 5.7,
        "painted timber sash in a stone architrave with keystone", "lit, venetian blind half down", "see")
O_SIDE = opening(B_P, "Side door", "door, solid", [6.6, 0.0], [7.7, 0.0], 0.0, DOOR_H,
                 "grey steel security door, lever handle and escutcheon, stone surround", "shut", "enter")
O_FIRE = opening(B_R, "Fire exit, first floor", "door, solid", [11.15, 6.0], [12.25, 6.0], FFL1, FFL1 + DOOR_H,
                 "grey steel security door", "shut", "enter")
O_STAIRWIN = opening(B_R, "Stair window, first floor", "window, sash 2 over 2", [9.3, 6.0], [10.2, 6.0], 4.2, 5.6,
                     "painted timber sash, stone sill", "lit, dim", "enter",
                     note="reached from the fire-escape landing; traversal link into the stairwell")
# lock-up shop: Canal Side face runs from J3 north to (-1.3, 6.0)
LA, LB = J3, [-1.3, 6.0]
facade_run(B_L, LA, LB, [
    ("Lock-up shop door", "door, part glazed", 0.7, 1.1, 0.0, 2.1, "dark painted timber, glazed upper panel", "shut", "enter"),
    ("Lock-up shop window", "shop window", 2.35, 2.1, 0.6, 2.6, "four large panes in dark painted timber, stall riser below",
     "lit warm; goods on low tables", "see"),
    ("Lock-up shop, first-floor window south", "window, sash 2 over 2", 1.15, 0.9, 3.9, 5.3, "white painted sash, stone head and sill", "dark", "see"),
    ("Lock-up shop, first-floor window north", "window, sash 2 over 2", 2.75, 0.9, 3.9, 5.3, "white painted sash, stone head and sill", "dark", "see"),
    ("Lock-up shop dormer window", "window, casement", 1.7, 0.8, 6.3, 7.1, "white painted casement, slate-hung cheeks", "dark", "see")])
facade_run(B_C, CAFE_A, CAFE_B, [
    ("Cafe shopfront glazing", "shop window", 3.5, 5.6, 0.7, 2.6, "five tall panes with transoms, dark grey timber, panelled stall riser",
     "lit warm; tables and pendant lamps inside", "see"),
    ("Cafe door", "door, glazed", 7.3, 1.0, 0.0, 2.1, "dark grey timber, glazed", "shut", "see"),
    ("Cafe first-floor window 1", "window, sash 2 over 2", 1.5, 0.95, 3.6, 5.0, "white painted sash, stone sill", "dark", "see"),
    ("Cafe first-floor window 2", "window, sash 2 over 2", 4.2, 0.95, 3.6, 5.0, "white painted sash, stone sill", "dark", "see"),
    ("Cafe first-floor window 3", "window, sash 2 over 2", 6.9, 0.95, 3.6, 5.0, "white painted sash, stone sill", "dark", "see")])
facade_run(B_T1, CAFE_B, R3_B, [
    ("Terrace 1 doorway", "door, solid", 7.2, 1.0, 0.0, 2.1, "dark door in a stone surround", "shut", "see"),
    ("Terrace 1 shop window", "shop window", 3.2, 4.4, 0.7, 2.6, "large panes, dark fascia and cornice", "dim", "see"),
    ("Terrace 1 first-floor window 1", "window, sash 2 over 2", 1.5, 0.9, 3.6, 5.0, "white painted sash", "dark", "see"),
    ("Terrace 1 first-floor window 2", "window, sash 2 over 2", 4.0, 0.9, 3.6, 5.0, "white painted sash", "dark", "see"),
    ("Terrace 1 first-floor window 3", "window, sash 2 over 2", 7.0, 0.9, 3.6, 5.0, "white painted sash", "dark", "see")])
for bid, a, b, nwin, eav in FAR_IDS:
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    nm = [e for e in items["buildings"] if e["id"] == bid][0]["name"].split(" (")[0]
    specs = [("%s ground-floor front" % nm, "shop window" if nwin == 3 else "door and window", length / 2, length - 1.2,
              0.0, 2.3, "dark timber shopfront" if nwin == 3 else "door and one sash window", "dark", "see")]
    for i in range(nwin):
        specs.append(("%s first-floor window %d" % (nm, i + 1), "window, sash 2 over 2", length * (i + 0.5) / nwin, 0.8,
                      eav - 2.1, eav - 0.8, "painted sash, stone head", "dark", "see"))
    facade_run(bid, a, b, specs)
CA, CB = [YARD_E, COT_Z], via(COT_Z)
facade_run(B_COT, CA, CB, [
    ("Cottage west, ground-floor window", "window, boarded", 0.9, 0.9, 0.9, 2.0, "dark boarding", "boarded", "see"),
    ("Cottage west, door", "door, solid", 2.1, 0.9, 0.0, 2.0, "weathered timber under a stone hood", "shut", "see"),
    ("Cottage west, first-floor window 1", "window, sash 2 over 2", 0.9, 0.9, 3.3, 4.6, "white painted sash, stone surround", "dark", "see"),
    ("Cottage west, first-floor window 2", "window, sash 2 over 2", 2.2, 0.9, 3.3, 4.6, "white painted sash, stone surround", "dark", "see"),
    ("Cottage east, ground-floor window 1", "window, sash 2 over 2", 3.4, 0.8, 0.9, 2.0, "white painted sash", "dark", "see"),
    ("Cottage east, ground-floor window 2", "window, sash 2 over 2", 4.4, 0.8, 0.9, 2.0, "white painted sash, stone sill", "dark", "see"),
    ("Cottage east, first-floor window", "window, sash 2 over 2", 3.9, 0.9, 3.3, 4.6, "white painted sash, stone sill", "dark", "see")])
EA, EB = [YARD_E, 4.4], [YARD_E, 11.5]
facade_run(B_EY, EA, EB, [
    ("Brick block, yard window 1", "window, sash", 0.9, 0.5, 4.2, 5.0, "white painted sash, small", "dark", "see"),
    ("Brick block, yard window 2", "window, sash", 2.3, 0.8, 3.8, 5.3, "white painted sash, tall", "dark", "see"),
    ("Brick block, yard window 3", "window, sash", 3.3, 0.6, 2.4, 3.3, "white painted sash", "dark", "see"),
    ("Brick block, yard window 4", "window, sash", 3.4, 0.5, 4.3, 5.0, "white painted sash, small", "dark", "see"),
    ("Brick block, yard window 5", "window, sash", 4.6, 0.5, 2.5, 3.2, "white painted sash, small", "dark", "see")])
O_ARCH = opening(B_VIA, "Underpass arch", "arch", via(ARCH_Z1), via(ARCH_Z0), 0.0, 4.4,
                 "segmental arch, sandstone voussoirs and impost blocks, brick barrel, stone-faced tunnel walls",
                 "closed by the barrier X04; two tunnel lights lit inside", "see", spring=2.3)

# --------------------------------------------------------------------------------------------------------------
# 4. Props and street furniture. pos = centre of the base, size = [along x before yaw, height, along z before yaw].
LAMP = "cast iron, black, fluted column, four-sided lantern"
prop("Street lamp, quay south", "lamp post", [-10.8, 0, 0.1], [0.35, 4.1, 0.35], 0, LAMP, "lit, warm", "reach", "quay walkway, west arm, opposite the lock-up shop")
prop("Street lamp, quay north", "lamp post", [-9.5, 0, 14.5], [0.35, 4.1, 0.35], 0, LAMP, "lit, warm", "reach", "quay walkway, west arm, by the barriers")
prop("Wall lamp, front door", "wall lamp", along(J1, J3, 2.3) [:1] + [2.45] + along(J1, J3, 2.3)[1:], [0.25, 0.5, 0.3], 225, "black iron swan-neck bracket, glass lantern", "lit", "see", "west pier of the door face")
prop("Wall lamp, side door", "wall lamp", [7.15, 2.55, -0.15], [0.3, 0.2, 0.3], 180, "black bulkhead downlight", "lit", "see", "over the side door")
prop("Wall lamp, fire exit", "wall lamp", [11.7, FFL1 + 2.3, 5.85], [0.3, 0.2, 0.3], 180, "bulkhead light", "lit", "see", "over the first-floor fire exit")
prop("Wall lamp, terrace house 1 doorway", "wall lamp", along(CAFE_B, R3_B, 6.4) [:1] + [2.5] + along(CAFE_B, R3_B, 6.4)[1:], [0.25, 0.4, 0.3], 264, "black lantern on a bracket", "lit", "see", "beside the doorway of terrace house 1")
prop("Bus shelter", "bus shelter", [-10.15, 0, -7.5], [1.4, 2.3, 5.2], 0, "dark grey steel frame, clear glass back and one end, flat roof of three glass panels",
     "wet, empty", "reach", "quay walkway, west arm, near the canal bend, open to the road", note="open east side; bench inside")
prop("Bench in the bus shelter", "bench", [-10.4, 0, -8.2], [0.45, 0.45, 2.4], 0, "hardwood slats on a steel frame", "wet", "reach", "inside the bus shelter")
prop("Litter bin", "litter bin", [-10.3, 0, -3.3], [0.75, 1.1, 0.75], 0, "round, dark steel, vertical timber slats, open top", "", "reach", "quay walkway, north of the bus shelter")
prop("Bollard 1", "bollard", [-0.4, 0, -3.1], [0.12, 0.6, 0.12], 0, "black steel post", "wet", "reach", "north pavement edge, in front of the door face")
prop("Bollard 2", "bollard", [0.6, 0, -3.1], [0.12, 0.6, 0.12], 0, "black steel post", "wet", "reach", "north pavement edge, in front of the shop window")
prop("Cycle hoop", "cycle stand", [2.9, 0, -3.1], [0.3, 0.6, 0.06], 0, "black steel hoop (two posts close together)", "wet", "reach", "north pavement edge, in front of the basement grille")
prop("Sign pole", "pole", [16.3, 0, -3.0], [0.08, 2.4, 0.08], 0, "galvanised pole, no sign plate", "", "reach", "pavement end at the viaduct")
# cafe terrace: tables, chairs, planters (positions along the cafe front)
tables = [along(CAFE_A, CAFE_B, s) for s in (1.9, 4.4, 6.9)]
T_IDS = []
for i, p in enumerate(tables):
    c = [p[0] - 1.25, p[1] + 0.14]
    T_IDS.append(prop("Terrace table %d" % (i + 1), "table", [c[0], 0, c[1]], [0.7, 0.74, 0.7], 0, "round stone top on a cast-iron pedestal; a small bottle vase",
                      "wet", "reach", "cafe terrace"))
    for j, (dx, dz) in enumerate(((0.0, 0.62), (-0.55, -0.3), (0.55, -0.3)) if i != 1 else ((0.0, 0.62), (-0.55, -0.3), (0.55, -0.3), (0.0, -0.62))):
        prop("Terrace chair %d.%d" % (i + 1, j + 1), "chair", [c[0] + dx, 0, c[1] + dz], [0.5, 0.85, 0.5], round(math.degrees(math.atan2(-dx, -dz))),
             "rattan bistro chair, woven seat", "wet", "reach", "cafe terrace, at table %d" % (i + 1))
for i, (s, ln) in enumerate(((1.0, 2.0), (4.3, 2.4), (7.9, 1.2))):
    p = along(CAFE_A, CAFE_B, s)
    prop("Terrace planter %d" % (i + 1), "planter", [-3.45, 0, p[1]], [0.5, 0.55, ln], 0, "dark zinc trough, clipped box hedging to 0.95 m", "wet", "reach",
         "kerb edge of the cafe terrace")
prop("Cafe awning", "awning", [-2.25, 2.7, 9.5], [1.9, 0.6, 5.9], 6, "taupe canvas with a scalloped valance, folding arms", "extended, wet", "see",
     "over the cafe terrace; front edge at 2.1 m")
# yard
AC = "white steel casing, round fan grille, on steel feet"
prop("Air conditioning unit 1", "condenser", [6.6, 3.6, 0.9], [0.9, 0.7, 0.4], 0, AC, "running", "see", "on the side passage roof, west")
prop("Air conditioning unit 2", "condenser", [7.6, 3.6, 0.9], [0.9, 0.7, 0.4], 0, AC, "running", "see", "on the side passage roof, east")
prop("Air conditioning unit 3", "condenser", [6.7, 4.45, 0.9], [0.9, 0.8, 0.4], 0, AC + ", on a steel rack over unit 1", "running", "see", "on the side passage roof, upper")
prop("Service box (alarm bell box)", "service box", [6.35, 2.9, -0.08], [0.35, 0.45, 0.15], 180, "grey steel box with conduit", "", "see",
     "street face of the side passage, west of the side door, under the eaves", note="read as the alarm bell box (SM_Sec_BellBox_A)")
prop("Meter box", "service box", [7.95, 1.15, -0.06], [0.2, 0.3, 0.12], 180, "pale plastic box with conduit", "", "see", "street face of the side passage, east of the side door")
prop("Junction box", "service box", [6.2, 0.55, -0.05], [0.15, 0.25, 0.1], 180, "pale plastic box", "", "see", "street face of the side passage, low, west")
prop("Wheelie bin, green", "bin 1100 l", [8.95, 0, 1.0], [1.25, 1.35, 1.0], 0, "green plastic body and lid, four castors, label", "lid shut, wet", "reach", "yard mouth")
prop("Wheelie bin, grey", "bin 1100 l", [10.2, 0, 1.0], [1.25, 1.35, 1.0], 0, "dark grey body, green lid, four castors, label", "lid shut, wet", "reach", "yard mouth")
prop("Fire escape stair", "stair", [12.3, 0, 2.9], [0.8, FFL1, 3.8], 0, "black painted steel, open grating treads, two flat-bar handrails", "wet, rusting", "enter",
     "east side of the yard, against the cottages; foot at the street, head at the landing", run=[[12.3, 1.0, 0.0], [12.3, 4.8, FFL1]], treads=17)
prop("Fire escape landing", "landing", [10.95, FFL1, 5.4], [3.7, 1.1, 1.2], 0, "black painted steel grating deck, bar balustrade 1.1 m", "wet", "enter",
     "first floor, in front of the fire exit")
prop("Stair gate", "gate", [12.3, 0, 0.9], [1.0, 2.45, 0.08], 0, "black steel bars with spear heads, one hinged leaf between two posts",
     "shut, padlocked", "enter", "foot of the fire escape, 0.9 m back from the street line", note="the image shows the gate beside an open yard mouth: it secures the stair, not the yard")
prop("Stair cage panel", "fence", [11.8, 0, 2.1], [0.06, 2.45, 2.4], 0, "black steel bars with spear heads, fixed", "", "see",
     "yard side of the fire escape, from the gate post north to where the stair is out of reach")
prop("Yard clutter under the stair", "clutter", [11.0, 0, 3.4], [1.0, 0.9, 1.6], 0, "an old bicycle frame, a pallet, sacks", "wet", "reach", "yard, under the fire escape")
# roadworks
RW = "Canal Side, north of the barrier line"
prop("Excavator", "excavator", [0.5, -0.15, 33.5], [2.5, 2.9, 6.5], 190, "yellow tracked excavator, about 8 t, boom and bucket lowered to the ground, black cab glass", "parked, muddy", "see", RW)
prop("Trench", "trench", [-2.6, -0.15, 26.3], [1.6, -1.8, 10.5], 6, "open trench with timber sheet shoring and walings; a pipe in the bottom", "open, water in the bottom", "see", RW)
prop("Spoil and broken asphalt", "spoil", [-4.8, -0.15, 27.0], [2.2, 0.6, 9.0], 8, "mud, sub-base, kerb stones laid aside", "wet", "see", RW)
prop("Pallet of pavers 1", "pallet", [-0.5, -0.15, 26.4], [1.2, 1.0, 1.0], 10, "grey block pavers, shrink-wrapped, on a timber pallet", "wet", "see", RW + ", by the pavement fence")
prop("Pallet of pavers 2", "pallet", [-6.6, -0.15, 21.4], [1.2, 1.1, 1.0], 10, "grey block pavers, shrink-wrapped, on a timber pallet", "wet", "see", RW + ", behind the corner of the barriers")
prop("Timber road plate", "plank", [-1.0, -0.1, 29.6], [0.8, 0.08, 1.4], 10, "orange-brown timber board", "muddy", "see", RW + ", under the excavator bucket")
# quay railing posts (generated)
n_w = int(round((RW_Z - RAIL_S) / QUAY["railing_post_spacing"]))
for i in range(n_w + 1):
    z = RAIL_S + (RW_Z - RAIL_S) * i / n_w
    prop("Quay railing post W%02d" % i if i else "Quay railing post, corner", "railing post", [RAIL_W, 0, z], [0.1, 1.1, 0.1], 0,
         "black cast-iron post with ball finial, two round rails", "wet", "reach", "quay edge, west arm")
n_s = 8                                  # posts S01 to S08 keep their ids; S09 to S11 are appended with the far bank
for i in range(1, n_s + 1):
    x = RAIL_W + (8.4 - RAIL_W) * i / n_s
    prop("Quay railing post S%02d" % i, "railing post", [x, 0, RAIL_S], [0.1, 1.1, 0.1], 0, "black cast-iron post with ball finial, two round rails", "wet", "reach", "quay edge, south arm")
# tunnel lights
prop("Tunnel light 1", "wall lamp", [VIA_X + 2.9, 3.6, ARCH_Z1 - 0.9], [0.9, 0.12, 0.15], 270, "linear bulkhead", "lit, warm white", "see", "north wall of the underpass")
prop("Tunnel light 2", "wall lamp", [VIA_X + 5.7, 3.6, ARCH_Z1 - 0.9], [0.9, 0.12, 0.15], 270, "linear bulkhead", "lit, warm white", "see", "north wall of the underpass")

# vehicles
VAN = add("vehicles", "Panel van (the crew's van)", kind="van", pos=[12.0, -KERB, -4.65], size=[1.97, 1.97, 5.0], yaw=90,
          material="silver metallic medium panel van, unglazed load space, black bumpers", state="parked, wet, nose east",
          access="reach", where="loading bay on the north kerb, in front of the cottages",
          note="default getaway van (GDD 12): where the image parks it")
EST = add("vehicles", "Estate car (Oskar's car)", kind="car", pos=[-3.3, -KERB, -12.3], size=[1.85, 1.48, 4.8], yaw=90,
          material="dark grey estate with roof rails", state="parked, wet, nose east", access="reach",
          where="quay bay west, across the street from the shop window", note="the tutorial speaker's car (TUTORIAL_L1 2)")
HAT = add("vehicles", "Hatchback", kind="car", pos=[5.4, -KERB, -12.3], size=[1.8, 1.5, 4.35], yaw=90,
          material="silver-grey five-door hatchback", state="parked, wet, nose east", access="reach", where="quay bay east")
SAL = add("vehicles", "Small saloon", kind="car", pos=[-8.1, -KERB, 10.9], size=[1.75, 1.45, 4.45], yaw=0,
          material="dark grey small saloon", state="parked, wet, nose north", access="reach", where="Canal Side bay north, by the quay")

# boundaries (ids referenced by the boundary polygon)
X_RW = add("boundaries", "Roadworks", kind="roadworks", px=[250, 760], material="red and white water-filled barriers 1.0 m, steel mesh fence panels 2.0 m on rubber feet, orange mesh on the pavement panel",
           state="closed, wet", access="see", where="across Canal Side at z 17.5, returning north along the quay",
           elements={"water_barriers_across": 6, "water_barriers_along_quay": 6, "mesh_panels_across": 3, "mesh_panels_pavement": 2,
                     "mesh_panels_along_terrace": 6}, collider="box wall 2.0 m on the barrier line and across the pavement")
X_CW = add("boundaries", "Canal, west arm", kind="canal", px=[330, 1330], material="quay wall, granite coping, cast-iron railing 1.1 m", state="wet",
           access="see", where="west side of Canal Side", collider="box wall 1.1 m on the railing line; the water is never reached")
X_CS = add("boundaries", "Canal, south arm", kind="canal", px=[1560, 1490], material="quay wall, granite coping, cast-iron railing 1.1 m", state="wet",
           access="see", where="south side of Quay Road", collider="box wall 1.1 m on the railing line")
X_BOOM = add("boundaries", "Underpass barrier", kind="barrier", px=[2420, 940], material="red and white boom on two grey posts, pedestrian guard-rail panels under it",
             state="down, locked", access="see", where="mouth of the underpass", collider="box wall 2.0 m across the arch, 0.2 m in front of the portal",
             elements={"posts": 2, "boom_length": 7.0, "boom_y": 0.95, "guard_rail_panels": 3})
X_EMB = add("boundaries", "Railway embankment", kind="embankment", px=[2380, 560], material="brick and stone retaining wall, ivy; ballast, two tracks, lineside fence",
            state="wet", access="see", where="east end, north and south of the arch", collider="the viaduct wall itself")
X_ROW = add("boundaries", "Unbroken terrace, Canal Side", kind="terrace", px=[610, 640], material="shop fronts and house fronts without a gap", state="doors shut",
            access="see", where="east side of Canal Side from the jeweller to the roadworks", collider="the facades")
X_COT = add("boundaries", "Cottages and brick block", kind="terrace", px=[2060, 790], material="cottage fronts, the brick block's yard wall", state="doors shut, boarded",
            access="see", where="north side of Quay Road east of the yard, and the east side of the yard", collider="the facades")
X_FG = add("boundaries", "Quay end at the viaduct", kind="abutment", material="brick pier of the viaduct between its road arch and its canal arch; "
           "the quay walkway and its railing end against it", state="wet", access="see", where="south-east corner, where Quay Road meets the viaduct",
           collider="the viaduct wall", source="view_D", note="was the street wall of a canal-side building, inferred in the first pass; view D shows the "
           "quay running on to the viaduct, and the roofs it was inferred from are the far-bank terrace B16")
X_BACK = add("boundaries", "Backs of the block", kind="wall", material="the jeweller's own rear walls; garden walls and hedges beyond", state="",
             access="see", where="north of the jeweller and the yard", collider="the building walls: no outdoor ground behind them is walkable",
             inferred=True)

# backdrop
BD = [("Church with spire", [70.0, 0, 235.0], [14.0, 46.0, 30.0], "grey stone, tower with four pinnacles and a stone spire, slate nave roof", "hazy silhouette"),
      ("Large oak, autumn", [-6.0, 0, 95.0], [22.0, 17.0, 22.0], "olive and rust foliage", "half bare"),
      ("Bare tree behind the row", [22.0, 0, 70.0], [13.0, 15.0, 13.0], "bare branches", ""),
      ("Tree at the far left", [-20.0, 0, 110.0], [14.0, 14.0, 14.0], "rust foliage", ""),
      ("Autumn tree by the church road", [50.0, 0, 95.0], [14.0, 14.0, 14.0], "yellow-brown foliage", ""),
      ("Trees along the railway", [34.0, 0, 55.0], [10.0, 11.0, 30.0], "green and yellow scrub and trees on the embankment", ""),
      ("Garden hedges behind the block", [8.0, 0, 26.0], [22.0, 3.0, 6.0], "dense dark green hedge, shrubs", "wet"),
      ("Brick outbuilding in the gardens", [12.0, 0, 42.0], [8.0, 5.0, 5.0], "red-brown brick or timber shed, pitched roof", ""),
      ("Terraced streets beyond (rooftops)", [20.0, 0, 120.0], [160.0, 9.0, 80.0], "slate roofs, brick chimneys with clay pots, in haze", "no lit windows"),
      ("Railway on the embankment", [VIA_X + 4.5, 7.0, 80.0], [9.0, 0.3, 280.0], "two tracks on ballast, post-and-wire lineside fence, three overhead-line masts with catenary", "wet, empty"),
      ("Wooded horizon", [0.0, 0, 400.0], [900.0, 25.0, 40.0], "blue-grey tree line in haze", ""),
      ("Sky", [0.0, 0, 0.0], [0.0, 0.0, 0.0], "full overcast, layered grey cloud, a paler band low in the east", "late afternoon, soft light without shadows")]
BD_PX = {'Church with spire': [1500, 130], 'Large oak, autumn': [400, 170], 'Bare tree behind the row': [985, 200], 'Tree at the far left': [90, 120], 'Autumn tree by the church road': [1590, 260], 'Trees along the railway': [2560, 250], 'Garden hedges behind the block': [1100, 362], 'Brick outbuilding in the gardens': [1190, 285], 'Terraced streets beyond (rooftops)': [1400, 300], 'Railway on the embankment': [2300, 335], 'Wooded horizon': [760, 128], 'Sky': [2000, 60]}
for nm, pos, size, mat, st in BD:
    add("backdrop", nm, pos=pos, size=size, material=mat, state=st, access="see", where="beyond the boundary", px=BD_PX[nm],
        note="position and size are for a player on the ground; from the comparison camera the far backdrop does not line up (LEVEL_L1 2)")
# K10: the railway's centre line (level coordinates) is the authority for the art; pos and size stay the straight
# stand-in the grey-box builds (30-11, first added to the JSON by hand in 5b3a204).
_rail = next(e for e in items["backdrop"] if e["name"] == "Railway on the embankment")
_rail["route"] = [[22.72, 7, 0], [25.3, 7, 9.7], [29.0, 7, 18.9], [39.8, 7, 35.7], [54.5, 7, 49.3], [72.0, 7, 58.8], [91.3, 7, 63.7], [294.9, 7, 87.7]]
_rail["note"] = ("route is the authority (centre line, level coordinates): off the viaduct on an 80 m curve, then east-north-east, as the "
                 "concept shows; pos and size are the earlier straight stand-in the grey-box still uses. Position is for a player on the "
                 "ground; from the comparison camera the far backdrop does not line up (LEVEL_L1 2)")

# --------------------------------------------------------------------------------------------------------------
# 4b. Far bank and canal ends: the sides concept_01 does not show, from the approved views B, C and D
# (docs/reference/tutorial-surroundings-extra). Real volumes without collision, simplified detail. Appended after
# everything else so that no earlier id moves. Positions and sizes are this layout's: the views give content, style,
# storey counts and rough proportions only.
FAR_Y = -1.5                              # towpath level on both far banks, 0.7 m above the water
FAR_S, FAR_W = -27.0, -24.0               # far quay wall of the south arm (z) and of the west arm (x)
TOW = 2.5                                 # towpath width
WARE = "red-brown brick, soot-dark, three storeys of small-paned windows under brick arches, arched loading doors at towpath level, slate roof with rooflights"


def far(src, **kw):
    kw["source"] = src
    return kw


add("ground", "Towpath, south far bank", kind="pavement", polygon=[[FAR_W, FAR_S], [5.0, FAR_S], [5.0, FAR_S - TOW], [FAR_W, FAR_S - TOW]], y=FAR_Y,
    material="gravel and worn setts, grass at the water's edge, a low stone edge", state="wet", access="see", where="far bank of the south arm",
    **far("view_B"))
add("ground", "Towpath, west far bank", kind="pavement", polygon=[[FAR_W - TOW, FAR_S], [FAR_W, FAR_S], [FAR_W, 58.0], [FAR_W - TOW, 58.0]], y=FAR_Y,
    material="gravel and worn setts, stone edge", state="wet, fallen leaves", access="see", where="far bank of the west arm", **far("view_C"))
add("ground", "Canal beyond the viaduct", kind="water", polygon=[via(-24.6), [via(-24.6)[0] + 26.0, -24.6], [via(-17.6)[0] + 26.0, -17.6], via(-17.6)], y=-2.2,
    material="water; stone quay walls with railings either side", state="still, dim", access="see", where="east of the canal arch", **far("view_D"))
B_W1 = building("East warehouse (rises from the water)", [[5.0, FAR_S], via(FAR_S), via(-40.0), [5.0, -40.0]], 3, 8.5, 11.0,
                {"shape": "gabled, ridge parallel to the canal", "ridge": [[5.0, -33.5], via(-33.5)], "material": SLATE, "rooflights": 5,
                 "chimneys": [{"pos": [5.8, -33.5], "size": [1.2, 1.4, 0.8], "pots": 2, "top": 12.6}]},
                "tall plain red-brown brick, wet and dark at the waterline; " + WARE, "see", "far bank of the south arm at its east end, against the viaduct",
                base_y=-2.2, state="two windows lit, wall lamps lit", **far("view_D, view_B"),
                note="view D: a tall plain brick building rising straight from the water beside the canal arch; view B: the wide warehouse next to the viaduct")
B_LINK = building("Warehouse link block", [[3.6, FAR_S - TOW], [5.0, FAR_S - TOW], [5.0, -38.0], [3.6, -38.0]], 3, 6.6, 8.2,
                  {"shape": "mono-pitch between the two warehouses", "material": SLATE, "rooflights": 1}, "red-brown brick, one bay", "see",
                  "between the two warehouses of the south far bank", base_y=FAR_Y, state="dark", **far("view_B"))
B_W2 = building("Gabled warehouse", [[-1.5, FAR_S - TOW], [3.6, FAR_S - TOW], [3.6, -41.0], [-1.5, -41.0]], 3, 8.0, 11.0,
                {"shape": "gabled, gable end to the canal", "ridge": [[1.05, FAR_S - TOW], [1.05, -41.0]], "material": SLATE},
                "red-brown brick gable front with a loft opening, two arched windows a storey, one arched loading door; wall lamp", "see",
                "far bank of the south arm, straight across from the shop window", base_y=FAR_Y, state="door lamp lit", **far("view_B"))
B_CORNER = building("Corner warehouse (canal bend)", [[-38.0, -42.0], [-18.0, -42.0], [-18.0, FAR_S - TOW], [FAR_W - TOW, FAR_S - TOW], [FAR_W - TOW, -18.0], [-38.0, -18.0]],
                    3, 8.5, 11.0, {"shape": "gabled ranges meeting in a hip at the bend", "ridge": [[-32.0, -36.0], [-18.0, -36.0]], "material": SLATE},
                    WARE, "see", "outside of the canal bend: far bank of both arms", base_y=FAR_Y, state="dark; one wall lamp lit on each face",
                    **far("carried round from view_B and view_C"),
                    note="the bend is on no image: view B's warehouses are carried round the corner until they meet view C's")
B_HOIST = building("Warehouse with hoist beams", [[-38.0, -14.0], [FAR_W - TOW, -14.0], [FAR_W - TOW, 12.0], [-38.0, 12.0]], 3, 8.5, 11.0,
                   {"shape": "gabled, ridge parallel to the canal", "ridge": [[-32.3, -14.0], [-32.3, 12.0]], "material": SLATE,
                    "chimneys": [{"pos": [-32.3, 10.6], "size": [1.2, 1.4, 0.8], "pots": 2, "top": 12.6}]},
                   WARE + "; two timber hoist beams with braces over loading doors on the canal face", "see",
                   "far bank of the west arm, across the water from the bus shelter and the cafe", base_y=FAR_Y, state="three windows lit dim",
                   **far("view_C"))
B_BRIDGE = building("Humpback bridge", [[-31.0, 50.0], [5.0, 50.0], [5.0, 55.0], [-31.0, 55.0]], 1, 3.3, 3.3,
                    {"shape": "humpback: deck 0.3 m at the ends, 2.3 m at the crown, parapets 1.0 m", "top": 3.3, "material": "setts, stone copings"},
                    "red-brown brick, stone arch ring and copings, moss", "see", "north end of the west arm: closes the view up the canal",
                    base_y=-2.2, state="wet", **far("view_C"), note="carries a lane from Canal Side to the far bank; beyond the roadworks, never reached")
opening(B_BRIDGE, "Bridge arch", "arch", [-23.0, 50.0], [-12.2, 50.0], -2.2, 1.6, "segmental brick arch with a stone ring, towpath under its west side",
        "dark under the arch", "see", spring=-0.7, where="Humpback bridge, over the water", **far("view_C"))
opening(B_VIA, "Canal arch", "arch", via(-17.6), via(-24.6), -2.2, 1.2, "segmental arch in brick with stone voussoirs, lower than the road arch; quay walls run through",
        "dark, water glints", "see", spring=-0.6, where="Railway viaduct, over the south arm of the canal", **far("view_D"))
opening(B_W1, "East warehouse, loading doors", "door, arched pair (4)", [6.2, FAR_S], [11.6, FAR_S], -1.9, 0.9, "four arched double doors in dark timber, at the waterline",
        "shut", "see", where="East warehouse, canal face", **far("view_B"))
opening(B_W2, "Gabled warehouse, loading door", "door, arched pair", [0.1, FAR_S - TOW], [2.0, FAR_S - TOW], FAR_Y, 1.2, "arched double door in dark timber", "shut, lamp beside it lit",
        "see", where="Gabled warehouse, canal face", **far("view_B"))
opening(B_HOIST, "Hoist warehouse, loading doors", "door, arched pair (3)", [FAR_W - TOW, -11.0], [FAR_W - TOW, 9.0], FAR_Y, 1.2, "three arched double doors in dark timber, hoist doors above two of them",
        "shut", "see", where="Warehouse with hoist beams, canal face", **far("view_C"))
FWALL = "red-brown brick wall with a brick-on-edge coping, ivy"
prop("Low towpath wall, south far bank", "wall", [-9.5, FAR_Y, FAR_S - 0.2], [29.0, 0.9, 0.35], 0, FWALL, "wet, mossy", "see", "water's edge of the south far bank", **far("view_B"))
prop("Garden walls of the far-bank terrace", "wall", [-9.0, FAR_Y, FAR_S - TOW - 0.2], [10.0, 2.0, 0.3], 0, FWALL + "; two boarded garden doors", "wet", "see",
     "back of the towpath in front of the terrace B16", **far("view_B"), note="plus three cross walls 1.8 m high between the yards, 2.7 m long")
prop("Gate wall, corner warehouse to terrace", "wall", [-15.75, FAR_Y, FAR_S - TOW - 0.2], [4.5, 3.4, 0.4], 0, FWALL + "; a pair of boarded yard gates", "shut", "see",
     "south far bank, between the corner warehouse and the terrace", **far("carried round from view_B"))
prop("Yard wall between the west warehouses", "wall", [FAR_W - TOW - 0.2, FAR_Y, -16.0], [0.4, 3.4, 4.0], 0, FWALL + "; a boarded yard gate", "shut", "see",
     "west far bank, between the corner warehouse and the hoist warehouse", **far("carried round from view_C"))
prop("Trees in the gap, south far bank", "tree", [-2.75, FAR_Y, -33.5], [2.5, 12.0, 8.0], 0, "one tall tree in rust leaf, shrubs in yellow and green under it", "half bare", "see",
     "between the terrace and the gabled warehouse", **far("view_B"))
prop("Bare tree behind the terrace", "tree", [-8.5, -0.5, -45.0], [9.0, 14.0, 9.0], 0, "tall bare tree", "bare", "see", "behind the far-bank terrace", **far("view_B"))
prop("Tree row, west far bank", "tree", [-31.5, FAR_Y, 31.0], [10.0, 14.0, 38.0], 0, "tall trees, bare and rust, ivy on the trunks, undergrowth to the towpath", "half bare", "see",
     "west far bank from the hoist warehouse to the bridge", **far("view_C"))
prop("Narrowboat, south far bank", "narrowboat", [-12.0, -2.2, FAR_S + 1.2], [2.1, 1.7, 17.0], 90, "dark green and black steel hull, cabin with brass-framed windows, tiller", "moored, cabin windows lit", "see",
     "moored against the south far bank in front of the terrace gardens", **far("view_B"))
prop("Narrowboat, west far bank", "narrowboat", [FAR_W + 1.2, -2.2, 7.0], [2.1, 1.7, 17.0], 0, "green and maroon steel hull, canvas cover over the well deck", "moored, dark", "see",
     "moored against the west far bank in front of the hoist warehouse", **far("view_C"))
prop("Warehouse wall lamps", "wall lamp", [8.9, 0.6, FAR_S - 0.1], [0.3, 0.4, 0.3], 0, "black bracket lanterns: three on the east warehouse, one on the gabled warehouse, one on each face of the corner warehouse, two on the hoist warehouse",
     "lit, warm", "see", "far-bank warehouses, at first-floor sill height", count=8, **far("view_B, view_C"))
for k, xx in enumerate((10.65, 12.9, FG_X)):
    prop("Quay railing post S%02d" % (9 + k), "railing post", [xx, 0, RAIL_S], [0.1, 1.1, 0.1], 0, "black cast-iron post with ball finial, two round rails", "wet", "reach",
         "quay edge, south arm, east of the bays up to the viaduct", **far("view_D"))
add("backdrop", "Tree belt and hillside beyond the bridge", pos=[-10.0, 0, 62.0], size=[110.0, 14.0, 8.0], material="trees in haze on rising ground, a roof or two between them", state="hazy", access="see",
    where="north of the humpback bridge: what is seen over its parapet and under its arch", **far("view_C"))
add("backdrop", "Underpass and the street beyond", pos=[via(-6.1)[0] + 11.0, 0, -6.1], size=[4.0, 6.0, 44.0],
    material="the road runs on under the railway to a street beyond: a second road-closed barrier at the far mouth, yard walls, a cross street, two house fronts, one more street lamp",
    state="dark, barriered", access="see", where="east of the underpass, seen through the road arch past the boundary barrier X04; never walked",
    note="no end wall since the viaduct rebuild (Batch34: Beyond, BarrierFar, StreetLamp are filed under this id). The player is held at the near mouth by X04's collider; pos and size are the volume of the street beyond, the grey-box's stand-in", **far("view_D"))
add("backdrop", "Quay and houses beyond the canal arch", pos=[via(-21.0)[0] + 28.0, 0, -21.0], size=[4.0, 9.0, 30.0], material="stone quay wall with a railing, a brick terrace above it", state="dim, one window lit",
    access="see", where="east of the viaduct, seen under the canal arch", **far("view_D"))
FAR_BANK = {"towpath_y": FAR_Y, "canal_width": {"south_arm": round(QUAY_S - FAR_S, 1), "west_arm": round(QUAY_W - FAR_W, 1), "channel_at_the_canal_arch": 7.0},
            "far_quay": {"south_arm_z": FAR_S, "west_arm_x": FAR_W, "wall_above_water": 0.7},
            "layer": "FarBank: no collision. Hidden from the comparison camera, except B16: the concept image was drawn without the far bank, and from its camera "
                     "the corner warehouse and the trees would stand in the bottom of the frame where the image has water",
            "sources": {"view_B": "far bank of the south arm", "view_C": "far bank of the west arm and the bridge at its north end", "view_D": "east end: canal arch, quay end, east warehouse"},
            "ids": [e["id"] for c in items for e in items[c] if "view_" in e.get("source", "")]}

# --------------------------------------------------------------------------------------------------------------
# 5. The jeweller: rooms on wall centre lines (walls 0.2 m), per floor
def poly_area(p):
    return abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2


def inset(p, d):
    """The polygon p (wall centre lines) moved inwards by d on every edge: the clear outline inside 0.2 m walls."""
    n = len(p)
    if sum(p[i][0] * p[(i + 1) % n][1] - p[(i + 1) % n][0] * p[i][1] for i in range(n)) < 0:
        p = p[::-1]
    out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        d1, d2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        l1, l2 = math.hypot(*d1), math.hypot(*d2)
        p1 = (a[0] - d1[1] / l1 * d, a[1] + d1[0] / l1 * d)
        p2 = (b[0] - d2[1] / l2 * d, b[1] + d2[0] / l2 * d)
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-9:              # a corner on a straight wall
            out.append(p2)
            continue
        t = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
        out.append((p1[0] + d1[0] * t, p1[1] + d1[1] * t))
    return out


def room(name, zone, rect, inferred=True, polygon=None, note=""):
    r = {"name": name, "zone": zone, "rect": rect, "inferred": inferred}
    if polygon:
        r["polygon"] = polygon
    clear = inset(polygon or [[rect[0], rect[1]], [rect[2], rect[1]], [rect[2], rect[3]], [rect[0], rect[3]]], T)
    r["clear"] = {"size": [round(max(q[0] for q in clear) - min(q[0] for q in clear), 2), round(max(q[1] for q in clear) - min(q[1] for q in clear), 2)],
                  "area_m2": round(poly_area(clear), 1)}
    if note:
        r["note"] = note
    return r


def door(name, a, b, frm, to, leaf, frame, iron, tier, key, hand_from, hinge, opens_into, y, devices="", exterior=False, model_note=""):
    w = round(math.hypot(b[0] - a[0], b[1] - a[1]), 2)
    return {"name": name, "a": r2(a), "b": r2(b), "y": y, "width": w, "height": DOOR_H, "from": frm, "to": to, "leaf": leaf,
            "frame": frame, "ironmongery": iron, "lock": {"tier": tier, "keyLevel": key, "by_hand_from": hand_from},
            "hinge_at": hinge, "opens_into": opens_into, "devices": devices, "exterior": exterior, "model_note": model_note}


# 30-11 enlargement (Jayme walked the grey-box: "far too small, I can barely walk around on the ground floor"). The
# jeweller takes over the lock-up shop B04 on both floors and folds the side passage B02 into the showroom; inside the
# unchanged outer walls the rooms are re-partitioned (docs/LEVEL_L1.md 4 and 20.5). The old showroom stays on record for
# the drawings (dashed).
SHOW_POLY_2911 = [[0.0, 0.0], [6.0, 0.0], [6.0, 6.0], [1.0, 6.0], [1.0, 2.2], [-1.3, 2.2]]
# (6.0, 0.0) and (6.0, 6.0) stay as corners on the straight walls: they mark where the side passage's flat roof starts,
# so the builder gives that part its parapet and roof slab.
SHOW_POLY = [[0.0, 0.0], [6.0, 0.0], [8.3, 0.0], [8.3, 6.0], [6.0, 6.0], [-1.3, 6.0], [-1.3, 2.2]]
O_CANAL_DOOR, O_CANAL_WIN = "O11", "O12"          # the lock-up's shopfront, now the jeweller's (facade_run order)
GROUND = {"id": "ground", "y": FFL0, "clear": CLEAR, "rooms": [
    room("Showroom", "public", [-1.3, 0.0, 8.3, 6.0], polygon=SHOW_POLY,
         note="corner block, the former lock-up B04 and the former side passage B02 in one room: no party wall to B04 (a beam "
              "over the opening), none to B02. Front door, canal door and side door open into it; the staff door leads to the back"),
    room("Back Hall", "staff", [3.6, 6.0, 8.4, 9.4], note="the rear range west of the stair: the former hall and strong room in one room; packing bench"),
    room("Stairwell", "staff", [8.4, 6.0, 10.8, 10.4]),
    room("Strong Room", "secure", [10.8, 6.0, 12.8, 9.4], note="the former stockroom bay: safe, gold case and watch boxes in one secure room")],
    "doors": [
    door("Front Door", along(J1, J3, 0.4), along(J1, J3, 1.5), "Street", "Showroom", "Front pair (new, glazed)", "Front_A", "Front", 2, 0, "Showroom",
         "south end", "Showroom", FFL0, "Z1 contact on the head", True, "SM_Door_Frame_Front_A fits the 1.1 m opening; the single SM_Door_Leaf_Front_A does not match the image's pair"),
    door("Canal Door", [-1.3, 2.35], [-1.3, 3.45], "Street", "Showroom", "Lock-up door (part glazed, new)", "Timber", "Front", 2, 0, "Showroom",
         "south", "Showroom", FFL0, "Z1 contact on the head; thumb turn inside", True, "the lock-up shop's door O11, widened to the 1.1 m kit opening (was 0.9 m)"),
    door("Side Door", [6.6, 0.0], [7.7, 0.0], "Street", "Showroom", "Security", "Security", "Exit", 2, 0, "Showroom", "west", "Showroom", FFL0,
         "Z2 contact under the head, showroom side; keypad on the east wall beside it; alarm label outside", True),
    door("Staff Door", [6.6, 6.0], [7.7, 6.0], "Showroom", "Back Hall", "Veneer", "Timber", "Card", 1, 1, None, "west", "Showroom", FFL0,
         "Reader A both faces; STAFF ONLY on the showroom face"),
    door("Stair Door", [8.4, 6.2], [8.4, 7.3], "Back Hall", "Stairwell", "Steel", "Steel", "Push", 0, 0, None, "south", "Stairwell", FFL0, "fire-door sign both faces"),
    door("Strong Room Door", [10.8, 6.2], [10.8, 7.3], "Stairwell", "Strong Room", "Security", "Security", "Secure", 2, 2, None, "south", "Stairwell", FFL0,
         "Reader B both faces; SECURE AREA sign; maglock, Z6 contact, break-glass on the strong room side")],
    "windows": [{"name": "Shop window", "opening": O_SHOP, "display": {"a": [1.3, 0.0], "b": [4.5, 0.0], "bed_y": 0.9, "depth": 0.8, "back": True},
                 "note": "closed-back display behind it (SM_Case_Window_East, 3.2 m, x 1.3 to 4.5); 0.45 m of clear glass either side"},
                {"name": "Canal window", "opening": O_CANAL_WIN, "display": {"a": [-1.3, 3.6], "b": [-1.3, 5.5], "bed_y": 0.6, "depth": 0.5, "back": False},
                 "note": "the jeweller's second display, in the lock-up's shopfront: a low open-backed bed, so the showroom is seen through it from Canal Side"}],
    "stairs": [{"name": "Stair up, first flight", "from": [10.2, FFL0, 7.3], "to": [10.2, 1.6, 9.2], "width": 1.0},
               {"name": "Half landing", "rect": [8.5, 9.2, 10.7, 10.3], "y": 1.6},
               {"name": "Stair up, second flight", "from": [9.0, 1.6, 9.2], "to": [9.0, FFL1, 7.3], "width": 1.0}]}
UPPER_HALL = [[3.0, 3.6], [6.0, 3.6], [6.0, 6.0], [8.4, 6.0], [8.4, 9.4], [3.6, 9.4], [3.6, 6.0], [3.0, 6.0]]
FIRST = {"id": "first", "y": FFL1, "clear": CLEAR, "rooms": [
    room("Office", "staff", [-1.3, 0.0, 3.0, 6.0], polygon=[[0.0, 0.0], [3.0, 0.0], [3.0, 6.0], [-1.3, 6.0], [-1.3, 2.2]],
         note="the manager's office with the lock-up's upper floor: windows O05 (door face), O06, O13 and O14"),
    room("Workshop", "staff", [3.0, 0.0, 6.0, 3.6], note="window O07: lit with a blind in the image; bench under it"),
    room("Upper Hall", "staff", [3.0, 3.6, 8.4, 9.4], polygon=UPPER_HALL, note="the former upper hall and upper landing in one room"),
    room("Stairwell", "staff", [8.4, 6.0, 10.8, 10.4], note="stair window O10 in its south wall"),
    room("Staff Room", "staff", [10.8, 6.0, 12.8, 9.4], note="fire exit O09 in its south wall")],
    "doors": [
    door("Office Door", [3.0, 4.3], [3.0, 5.4], "Upper Hall", "Office", "Veneer", "Timber", "Card", 1, 2, None, "south", "Upper Hall", FFL1,
         "Reader B both faces; PRIVATE on the hall face"),
    door("Workshop Door", [4.2, 3.6], [5.3, 3.6], "Upper Hall", "Workshop", "Steel", "Steel", "Card", 1, 1, None, "west", "Workshop", FFL1,
         "Reader A both faces; WORKSHOP on the hall face"),
    door("Upper Stair Door", [8.4, 6.2], [8.4, 7.3], "Upper Hall", "Stairwell", "Steel", "Steel", "Push", 0, 0, None, "south", "Stairwell", FFL1, "fire-door sign both faces"),
    door("Staff Room Door", [10.8, 6.2], [10.8, 7.3], "Stairwell", "Staff Room", "Steel", "Steel", "Push", 0, 0, None, "south", "Staff Room", FFL1,
         "push plate on the stair face, pull bar in the staff room"),
    door("Fire Exit", [11.15, 6.0], [12.25, 6.0], "Fire Escape", "Staff Room", "Security", "Security", "Exit", 2, 0, "Staff Room", "west", "Fire Escape", FFL1,
         "Z3 contact under the head, staff room side; push bar inside; relatches when it shuts", True)],
    "windows": [{"name": "Stair window", "opening": O_STAIRWIN}],
    "stairs": []}
CELLAR = [[3.6, 3.6], [8.3, 3.6], [8.3, 6.0], [8.4, 6.0], [8.4, 9.4], [3.6, 9.4]]
BASEMENT = {"id": "basement", "y": FFLB, "clear": 2.4, "rooms": [
    room("Basement Stairs", "staff", [8.4, 6.0, 10.8, 10.4]),
    room("Cellar", "staff", [3.6, 3.6, 8.4, 9.4], polygon=CELLAR, note="the former storage and cellar passage in one room, under the back hall and the showroom's back half; racking"),
    room("Utility", "staff", [2.4, 0.0, 6.0, 3.6], note="the basement grille O04 is in its south wall, above a light shaft")],
    "doors": [
    door("Basement Stair Door", [8.4, 6.2], [8.4, 7.3], "Basement Stairs", "Cellar", "Steel", "Steel", "Push", 0, 0, None, "south", "Cellar", FFLB, "fire-door sign both faces"),
    door("Utility Door", [4.4, 3.6], [5.5, 3.6], "Cellar", "Utility", "Steel", "Steel", "Push", 0, 0, None, "west", "Cellar", FFLB, "fire-door sign both faces")],
    "windows": [{"name": "Basement window", "opening": O_GRATE, "pane": {"a": [2.9, 0.2], "b": [4.5, 0.2], "sill": FFLB + 1.5, "head": FFLB + 2.3},
                 "note": "pane at the foot of a 0.2 m light shaft behind the grille"}],
    "stairs": [{"name": "Stair down, first flight", "from": [9.0, FFL0, 7.3], "to": [9.0, -1.3, 8.85], "width": 1.0},
               {"name": "Half landing", "rect": [8.5, 8.85, 10.7, 10.3], "y": -1.3},
               {"name": "Stair down, second flight", "from": [10.2, -1.3, 8.85], "to": [10.2, FFLB, 7.3], "width": 1.0}]}
# Showroom fit-out (30-11): fewer pieces, placed for a walking loop. rect = [x0, z0, x1, z1] on the floor, clear of the
# walls' inner faces; height from the floor. Built as grey-box boxes with collision; the art wave dresses them.
FURNITURE = [
    {"name": "Display Island", "kind": "island case", "room": "Showroom", "floor": "ground", "rect": [2.4, 2.5, 4.6, 3.5], "height": 0.95,
     "note": "glass-topped island in the middle of the floor; the walking loop runs round it"},
    {"name": "Sales Counter", "kind": "counter", "room": "Showroom", "floor": "ground", "rect": [6.2, 2.0, 6.8, 4.2], "height": 0.95,
     "note": "till on the staff side (east), 1.4 m behind it to the east wall, open at both ends"},
    # The north wall run (walk of 01-12): one fitted system of 1.1 m modules and half modules, 0.6 m deep on one front
    # line (z 5.3), counters 0.95, tall cases to the 2.1 m top line (Batch41 sr_models: MODULE, COUNTER_H, TOP_LINE).
    {"name": "Wall Case", "kind": "wall case", "room": "Showroom", "floor": "ground", "rect": [0.85, 5.3, 3.05, 5.9], "height": 0.95,
     "note": "glazed counter case against the north wall, two modules; the wall cabinet over it has the same width"},
    {"name": "Tower Case", "kind": "tower case", "room": "Showroom", "floor": "ground", "rect": [0.3, 5.3, 0.85, 5.9], "height": 2.1,
     "note": "tall case, half a module, at the west end of the wall case"},
    {"name": "Watch Case", "kind": "tower case", "room": "Showroom", "floor": "ground", "rect": [3.05, 5.3, 3.6, 5.9], "height": 2.1,
     "note": "tall case, half a module, at the east end of the wall case"},
    {"name": "Consultation Desk", "kind": "desk", "room": "Showroom", "floor": "ground", "rect": [-0.8, 5.3, 0.3, 5.9], "height": 0.75,
     "note": "fitted at the west end of the north wall run, out of the doors' walking lines; one chair tucked under it; no hiding spot (GDD 13.7)"}]
# The walking loops the 1.4 m aisle rule is measured on (centre lines of the aisles, closed polygons).
SHOWROOM_FLOOR = {"area_min_m2": 50.0, "aisle_min": 1.4, "pocket_min": 1.2, "loops": [
    {"name": "Round the island", "points": [[1.5, 1.7], [5.4, 1.7], [5.4, 4.4], [1.5, 4.4]]},
    {"name": "Round the sales counter", "points": [[5.4, 1.3], [7.5, 1.3], [7.5, 5.05], [5.4, 5.05]]}]}
ROOF = {"id": "roof", "y": EAVES, "clear": 0, "rooms": [], "doors": [], "windows": [], "stairs": [],
        "note": "No roof access. The slate hip is not walkable; the image shows no hatch, ladder or rooflight on the jeweller. The flat roofs "
                "(side passage 3.6 m, rear range 6.4 m) are not reached from the fire escape: its landing serves the fire exit and the stair window only."}

TRAVERSALS = [
    {"name": "Basement Window", "kind": "window link", "from": "Street", "to": "Utility", "start": [3.7, 0.0, -0.45], "end": [3.7, FFLB, 0.75],
     "lock": {"tier": 1, "keyLevel": 0, "by_hand_from": None, "what": "padlock on the hinged grille"},
     "glazing": {"cutter_s": 8, "crowbar_s": 1.5, "by_hand_from": "Utility"},
     "note": "two barriers: the grille's padlock (pick 6 s or crowbar 2 s) and the pane behind it (glazing). The pane's handle is inside; the padlock is outside"},
    {"name": "Stair Gate", "kind": "gate", "from": "Street", "to": "Fire Escape", "start": [12.3, 0.0, 0.3], "end": [12.3, 0.0, 1.05],
     "lock": {"tier": 1, "keyLevel": 0, "by_hand_from": "Fire Escape", "what": "padlock on the street side, panic latch on the stair side"}},
    {"name": "Fire Escape", "kind": "stair (walkable ramp, 40 degrees)", "from": "Fire Escape", "to": "Fire Escape", "start": [12.3, 0.0, 1.0], "end": [12.3, FFL1, 4.8],
     "lock": None, "note": "free once inside the gate; open steel treads: stride noise as metal"},
    {"name": "Stair Window", "kind": "window link", "from": "Fire Escape", "to": "Stairwell", "start": [9.75, FFL1, 5.4], "end": [9.75, FFL1, 6.6],
     "lock": None, "glazing": {"cutter_s": 8, "crowbar_s": 1.5, "by_hand_from": "Stairwell"},
     "note": "sash window over the west end of the landing (the landing runs on to x 9.1 for it); latched by hand from inside; not checked at closing"},
    {"name": "Shop Window (smash)", "kind": "reach only", "opening": O_SHOP, "from": "Street", "to": "Showroom", "start": [2.9, 0.0, -0.6], "end": [2.9, 1.0, 0.5],
     "lock": None, "note": "crowbar smashes the laminated pane: reach to the display bed, never a way in (GDD 13.3)"}]

CAM = {"fov": 55, "range": 9, "sweep_period_s": 9}
SECURITY = {
    "cameras": [
        dict(CAM, name="Showroom", room="Showroom", pos=[3.0, 2.7, 5.75], yaw=195, sweep=35, pitch=22,
             covers="side door, front door and canal door across its sweep, the island and the counter between; not the staff door behind it"),
        dict(CAM, name="Back Hall", room="Back Hall", pos=[3.85, 2.7, 9.15], yaw=125, sweep=35, pitch=22,
             covers="staff door and stair door, each for part of its sweep (never one of them all the time: EncounterAudit); blind under its bracket at the west end of the back hall"),
        dict(CAM, name="Strong Room", room="Strong Room", pos=[11.05, 2.7, 6.25], yaw=25, sweep=25, pitch=30,
             covers="the safe front and the shelf, from above the door: the doorway is under its bracket, the safe in its sweep (no doorway covered all the time: EncounterAudit)")],
    "alarm": {"panel": {"room": "Utility", "pos": [5.85, FFLB + 1.25, 2.9], "code": 2481, "standbyBattery": False, "where": "east wall beside the fuse box"},
              "keypad": {"room": "Showroom", "pos": [8.15, 1.4, 0.75], "where": "east wall, latch side of the side door"},
              "bell_box": {"pos": [6.35, 2.9, -0.08], "prop": "Service box (alarm bell box)"},
              "checklist": {"room": "Staff Room", "pos": [12.65, FFL1 + 1.48, 8.3], "text": "alarm code 2481; checked at closing: front door, canal door, side door, fire exit", "day_only": True},
              "zones": [
                  {"zone": "Z1 Front doors", "device": "Front Door Contact", "target": "Front Door", "mode": "instant", "kind": "loud", "pos": [-0.4, 2.16, 0.92]},
                  {"zone": "Z1 Front doors", "device": "Canal Door Contact", "target": "Canal Door", "mode": "instant", "kind": "loud", "pos": [-1.24, 2.16, 2.9]},
                  {"zone": "Z2 Side door", "device": "Side Door Contact", "target": "Side Door", "mode": "entry route 30 s", "kind": "loud", "pos": [7.15, 2.08, 0.06]},
                  {"zone": "Z3 Fire exit", "device": "Fire Exit Contact", "target": "Fire Exit", "mode": "instant", "kind": "loud", "pos": [11.7, FFL1 + 2.08, 6.06]},
                  {"zone": "Z4 Windows", "device": "Stair Window Contact", "target": "Stair Window", "mode": "instant", "kind": "loud", "pos": [10.25, FFL1 + 1.6, 6.08]},
                  {"zone": "Z4 Windows", "device": "Basement Window Contact", "target": "Basement Window", "mode": "instant", "kind": "loud", "pos": [4.55, FFLB + 1.9, 0.3]},
                  {"zone": "Z5 Shop windows", "device": "Glass Break", "target": "Shop Window pane", "mode": "instant", "kind": "loud", "pos": [4.56, 1.76, 0.84]},
                  {"zone": "Z5 Shop windows", "device": "Glass Break Canal", "target": "Canal window pane", "mode": "instant", "kind": "loud", "pos": [-0.9, 2.4, 5.85]},
                  {"zone": "Z6 Secure doors", "device": "Strong Room Door Contact", "target": "Strong Room Door", "mode": "instant, tool-opened only", "kind": "loud", "pos": [10.86, 2.05, 6.75]},
                  {"zone": "Z7 Safe", "device": "Safe Seismic Detector", "target": "Safe", "mode": "3 s drilling", "kind": "silent", "pos": [11.38, 0.56, 9.05]},
                  {"zone": "Z8 Pendant", "device": "Panic Pendant", "target": "Night guard", "mode": "radio, always", "kind": "silent", "pos": None}]},
    "fuse_box": {"room": "Utility", "pos": [5.85, FFLB + 1.35, 2.2], "where": "east wall, south of the alarm panel"},
    "safe": {"room": "Strong Room", "pos": [11.8, 0.0, 8.95], "size": [0.75, 1.6, 0.63], "yaw": 0, "model": "SM_Safe_A", "tier": 3, "where": "against the north wall, door facing south",
             "yaw_note": "model yaw: SM_Safe_A faces its local -z, so its door faces south at yaw 0 (was 180, which turned the model into the north wall; Batch42)"},
    "maglocks": [{"door": "Strong Room Door", "break_glass": [10.94, 1.18, 7.45], "egress_side": "Strong Room"}],
    "shutter": {"name": "Shop window roller shutter", "opening": O_SHOP, "day_night_bottom_y": 2.15, "down_bottom_y": 1.0, "drop_s": 3,
                "note": "external, as in the image; it is the lockdown grille of GDD 13.4: half raised day and night, down in 3 s on a loud alarm while powered. The canal window has none (the image shows none)"},
    "showcase": {"name": "Showcase", "pos": [4.5, 0.0, 0.9], "tier": 1, "keyLevel": 1, "note": "access door of the closed-back window display, showroom side"},
    "key_cards": [{"name": "Key card L1", "level": 1, "room": "Staff Room", "pos": [12.5, FFL1 + 0.92, 6.6], "where": "kitchen counter"},
                  {"name": "Key card L2", "level": 2, "room": None, "pos": None, "where": "on the night guard's belt, at his back (Pickpocket)"}],
    "notes": [{"name": "Safe code note", "room": "Office", "pos": [1.5, FFL1 + 0.74, 1.95], "where": "office desk, next to the cash box"},
              {"name": "Rota", "room": "Staff Room", "pos": [12.65, FFL1 + 1.5, 8.0], "where": "notice board on the east wall; night guard, his route and belt card"}]}
LOOT = [
    {"name": "Jewellery trays (3)", "value": 36000, "each": 12000, "room": "Strong Room", "pos": [11.8, 0.8, 8.95], "where": "in the safe, middle shelf"},
    {"name": "Gold bar case", "value": 8000, "room": "Strong Room", "pos": [12.5, 0.9, 8.0], "where": "strong room shelf on the east wall, 0.9 m board"},
    {"name": "Watch boxes (2)", "value": 8000, "each": 4000, "room": "Strong Room", "pos": [12.5, 0.9, 7.0], "where": "strong room shelf on the east wall, 0.9 m board (the stockroom's stock since 30-11)"},
    {"name": "Cash box", "value": 1500, "room": "Office", "pos": [1.5, FFL1 + 0.74, 1.65], "where": "office desk"},
    {"name": "Display watch", "value": 1500, "room": "Showroom", "pos": [3.4, 0.94, 0.5], "where": "window display bed, behind the laminated pane, the shutter and the showcase lock"}]
GUARD = {"sight": {"fov": 90, "range": 11, "eye": 1.6}, "speed": 1.4, "dwell_s": 3,
         "night_route": [
             {"room": "Showroom", "pos": [5.4, FFL0, 2.6]}, {"room": "Showroom", "pos": [2.0, FFL0, 4.4]},
             {"room": "Back Hall", "pos": [6.0, FFL0, 7.7]}, {"room": "Upper Hall", "pos": [6.0, FFL1, 7.7]},
             {"room": "Upper Hall", "pos": [4.5, FFL1, 4.8]}, {"room": "Office", "pos": [1.3, FFL1, 3.0]},
             {"room": "Upper Hall", "pos": [4.5, FFL1, 8.2]}],
         "legs_through": ["Staff Door", "Stair Door", "Upper Stair Door", "Office Door"],
         "note": "a loop on both floors: showroom (round the island), staff door, back hall, up, office, back down. Never an exterior door (GDD 13.13 #16). Lap about 52 m: 37 s walking plus seven 3 s stops, an estimate until the builder walks it. "
                 "Every waypoint is at least 2.4 m from glazing that faces the street or the yard."}
DAY = {"people": [
    {"name": "Shop Assistant", "role": "staff", "stops": [{"room": "Showroom", "pos": [7.5, 0, 3.1], "facing": 270, "hold_s": 60, "what": "till, behind the sales counter"},
                                                            {"room": "Showroom", "pos": [2.3, 0, 4.8], "facing": 0, "hold_s": 40, "what": "wall case"}]},
    {"name": "Jeweller", "role": "staff", "stops": [{"room": "Workshop", "pos": [4.2, FFL1, 1.7], "facing": 180, "hold_s": 90, "what": "bench under the window (behind the bench stool: the bench kit of Batch43 and its stool reach z 1.33)"},
                                                      {"room": "Back Hall", "pos": [5.0, 0, 8.7], "facing": 0, "hold_s": 20, "what": "packing bench"}]},
    {"name": "Manager", "role": "staff", "stops": [{"room": "Office", "pos": [2.45, FFL1, 2.55], "facing": 180, "hold_s": 120, "what": "desk, beside his chair"},
                                                     {"room": "Showroom", "pos": [6.2, 0, 5.0], "facing": 200, "hold_s": 45, "what": "floor, by the staff door"}]},
    {"name": "Day Guard", "role": "guard", "stops": [{"room": "Showroom", "pos": [0.9, 0, 1.6], "facing": 225, "hold_s": 25, "what": "post, facing the door"},
                                                       {"room": "Showroom", "pos": [0.9, 0, 1.6], "facing": 60, "hold_s": 25, "what": "post, facing the floor"}]},
    {"name": "Customer A", "role": "customer", "stops": [{"room": "Showroom", "pos": [3.5, 0, 1.9], "facing": 0, "hold_s": 25, "what": "display island"},
                                                           {"room": "Showroom", "pos": [-0.2, 0, 4.4], "facing": 270, "hold_s": 20, "what": "canal window display"},
                                                           {"room": "Showroom", "pos": [5.6, 0, 3.1], "facing": 90, "hold_s": 20, "what": "sales counter"}]},
    {"name": "Customer B", "role": "customer", "stops": [{"room": "Showroom", "pos": [-0.1, 0, 4.6], "facing": 0, "hold_s": 90, "what": "consultation desk, west end of the north wall run"},
                                                           {"room": "Showroom", "pos": [3.0, 0, 1.5], "facing": 180, "hold_s": 25, "what": "window display back"}]}],
    "sight": {"fov": 100, "range": 9, "eye": 1.6},
    "note": "Six people as in the old level. The manager's trip to the floor crosses the office door, the stair doors and the staff door: "
            "the tailgate window is at the staff door when he walks back."}
HIDING = [
    # desk: the office desk's footprint (x0, z0, x1, z1), Batch43's single pedestal desk as placed (pivot 1.975, 1.61,
    # 1.75 x 0.80 m, pedestal at the west end, the knee-hole open to the north); the grey-box desk and the knee-hole's
    # volume are built on it (walk 2, 01-12: they stood on the cash box, 0.5 to 0.75 m west of the desk one sees)
    {"name": "Office Desk Knee-hole", "room": "Office", "stance": "crouch", "opening": [2.5, FFL1, 1.95], "desk": [1.1, 1.21, 2.85, 2.01]},
    {"name": "Staff Locker", "room": "Staff Room", "stance": "stand", "opening": [11.9, FFL1, 8.7]},
    {"name": "Cellar Racking", "room": "Cellar", "stance": "crouch", "opening": [5.0, FFLB, 8.6]},
    {"name": "Bins", "room": "Yard", "stance": "crouch", "opening": [10.4, 0.0, 2.1], "volume": [8.4, 1.55, 10.85, 2.3]}]
POLICE = {"posts": [
    {"name": "Front", "stage": 1, "pos": [-4.6, 0, 2.4], "yaw": 110, "sweep": 45, "watches": "front door, the door face and the canal door, Canal Side; not the shop-window face round the corner"},
    {"name": "Yard", "stage": 1, "pos": [10.0, 0, -2.6], "yaw": 0, "sweep": 45, "watches": "side door, stair gate, the yard and the fire escape"},
    {"name": "Canal Side", "stage": 2, "pos": [-5.6, 0, 10.0], "yaw": 150, "sweep": 45, "watches": "the canal door and the door face from the north, Canal Side"},
    {"name": "Quay Road", "stage": 2, "pos": [15.5, 0, -6.0], "yaw": 285, "sweep": 45, "watches": "the shop-window face with the shop window and the basement grille, the loading bay, the yard mouth"},
    {"name": "Entry 1-3", "stage": 3, "pos": [-1.6, 0, 0.2], "yaw": 45, "sweep": 30, "watches": "front door"}],
    "cars": [{"name": "Stage 1 Patrol Car", "pos": [1.0, 0, -6.4], "yaw": 90}, {"name": "Stage 2 Patrol Car", "pos": [-5.6, 0, 4.0], "yaw": 0},
             {"name": "Stage 3 Van", "pos": [5.5, 0, -8.6], "yaw": 270}]}
ENTRIES = [
    {"name": "Front Door", "on": "Front Door", "from": "Street (door face)", "into": "Showroom", "spawn": [0.9, 0, -1.8], "yaw": 332,
     "faces": "the door from 2.9 m, from the Quay Road side by the west end of the shop window: out of the lines through the door glass, the canal glass and the window's clear strips"},
    {"name": "Canal Door", "on": "Canal Door", "from": "Street (Canal Side)", "into": "Showroom", "spawn": [-3.2, 0, 7.4], "yaw": 160,
     "faces": "the canal door from 4.6 m, past the cafe's south table: north of the canal window's lines"},
    {"name": "Side Door", "on": "Side Door", "from": "Street", "into": "Showroom", "spawn": [7.15, 0, -1.3], "yaw": 0, "faces": "the side door, 1.2 m"},
    {"name": "Fire Escape", "on": "Stair Gate", "from": "Street", "into": "Staff Room (fire exit) or Stairwell (stair window)", "spawn": [11.4, 0, -0.9], "yaw": 25,
     "faces": "the stair gate past the bins, 2 m"},
    {"name": "Basement Window", "on": "Basement Window", "from": "Street", "into": "Utility", "spawn": [3.7, 0, -1.2], "yaw": 0,
     "faces": "the grille, 1.2 m, in front of the closed back of the window display"}]
SCOUTING = [
    {"name": "Bus shelter", "pos": [-9.7, 0, -5.2], "sees": ["Front Door", "Canal Door", "Shop window", "Display watch (too far to read)", "Getaway: Side Street"],
     "note": "the showroom camera is 16.8 m off since 30-11, past the 12 m a player makes out a camera at (L1ProofTests)"},
    {"name": "Cafe terrace, south table", "pos": [-2.5, 0, 7.9], "sees": ["Canal Door", "Canal window display (at a grazing angle)", "Getaway: Side Street"], "note": "the front door on the canted corner is out of sight from this table behind the lock-up front (B04); the bus shelter sees it. The canal window is met at a grazing angle: nothing inside the showroom is made out from here (L1ProofTests); the canal window pavement sees it"},
    {"name": "Pavement at the shop window", "pos": [2.9, 0, -1.2], "sees": ["Shop window", "Display watch", "Glass Break sensor", "Shutter", "Basement grille and its padlock", "Showcase", "Front Door Contact through the clear glass beside the display", "Side Door"]},
    {"name": "Quay railing opposite the shop", "pos": [2.9, 0, -14.6], "sees": ["Whole front", "First-floor windows", "Bell box", "Getaway: Street, Yard Mouth"],
     "note": "the side door is 15 m off, past the 12 m a player makes out a door at (L1ProofTests); the van and the yard mouth see it"},
    {"name": "Beside the parked van", "pos": [11.0, 0, -3.0], "sees": ["Side Door", "Stair Gate", "Fire escape", "Stair Window", "Bins", "Getaway: Street, Yard Mouth"],
     "note": "the fire exit's leaf is behind the landing's balustrade from here; it is seen from under the landing in the yard"},
    {"name": "Yard mouth, by the bins", "pos": [8.9, 0, -0.6], "sees": ["Side Door lock facts (2.5 m)", "Stair Gate (its padlock is read from 2.5 m, a step further in)", "Alarm label on the side door"]},
    {"name": "Oskar's car (the estate)", "pos": [-3.3, 0, -11.3], "sees": ["Front Door", "Shop window", "Showroom through the door glass", "Police arriving at night"], "note": "the speaker's view (TUTORIAL_L1 2), not a player stand"},
    {"name": "Pavement at the canal window", "pos": [-2.4, 0, 4.5], "sees": ["Canal window display", "Canal Door lock facts", "Glass Break Canal sensor", "Showroom through the canal window: island, sales counter, staff door, showroom camera"]}]
GETAWAY = [
    {"name": "Street", "cost": 0, "van_centre": [12.0, -4.65], "yaw": 90, "bay": "Loading bay", "why": "where the image parks the van: 4 m from the stair gate, 6 m from the side door, 14 m from the front door, in full view of Quay Road"},
    {"name": "Side Street", "cost": 800, "van_centre": [-8.4, 5.6], "yaw": 0, "bay": "Canal Side bay south", "why": "the empty bay on Canal Side: 8 m from the front door, round the corner from Quay Road and out of the yard post's view"},
    {"name": "Yard Mouth", "cost": 1500, "van_centre": [10.3, -2.2], "yaw": 90, "bay": None, "why": "on the pavement crossover in front of the bins: 2 m from the stair gate, 3 m from the side door; 1.2 m walkway left to the yard"}]
STARTS = {"day": {"pos": [-9.7, 0, -4.0], "yaw": 55, "where": "at the bus shelter on the quay: he arrives by bus, the whole front is in view"},
          "night": {"pos": [13.9, 0, -2.9], "yaw": 285, "where": "on the pavement in front of the cottages, at the nose of the van in the loading bay: east of the yard, with the side passage and the yard between it and every room"}}

# playable boundary: closed polygon, anticlockwise seen from above, every segment with its barrier
B = [([RAIL_W, RAIL_S], X_CW, "railing 1.1 m on the quay edge, canal beyond", 1.1),
     ([RAIL_W, RW_Z], X_RW, "water-filled barriers 1.0 m with mesh panels 2.0 m behind", 2.0),
     ([KERB_E, RW_Z], X_RW, "mesh panel 2.0 m with orange mesh across the pavement", 2.0),
     (row(RW_Z), X_ROW, "house and shop fronts (terrace house 1, cafe)", 5.3),
     ([-1.3, 6.0], None, "jeweller, Canal Side front of the former lock-up (Canal Door)", 5.8),
     (J3, None, "jeweller, door face (Front Door)", EAVES),
     (J1, None, "jeweller, shop-window face", EAVES),
     (J2, None, "side passage, street face (Side Door)", 3.6),
     ([8.3, 0.0], None, "side passage, yard wall", 3.6),
     ([8.3, 6.0], None, "rear range, yard wall (Fire Exit and Stair Window at first floor)", EAVES),
     ([YARD_E, 6.0], X_COT, "brick block and cottage gable, yard side", 5.3),
     ([YARD_E, COT_Z], X_COT, "cottage front", 5.3),
     (via(COT_Z), X_EMB, "viaduct abutment, north", 5.6),
     (via(ARCH_Z1), X_BOOM, "boom, posts and guard-rail panels across the arch", 2.0),
     (via(ARCH_Z0), X_EMB, "viaduct abutment, south", 5.6),
     (via(WALK_S), X_FG, "viaduct pier between the road arch and the canal arch: the quay walkway ends against it", 5.6),
     (via(RAIL_S), X_CS, "railing 1.1 m on the quay edge, canal beyond", 1.1)]
BOUNDARY = []
for i, (p, xid, what, h) in enumerate(B):
    q = B[(i + 1) % len(B)][0]
    BOUNDARY.append({"from": r2(p), "to": r2(q), "barrier": what, "boundary_id": xid, "height": h,
                     "own_building": xid is None})

# camera fit points: image pixel and the layout point it is. Used by calibrate.py and reported by overlay.py
FIT = [
    ("Jeweller arris, pavement", [1205, 1018], [0, 0, 0]), ("Jeweller south-east corner, pavement", [1548, 957], [6.0, 0, 0]),
    ("Door face west end, pavement", [1042, 1000], [-1.3, 0, 2.2]), ("Jeweller arris, cornice top", [1205, 548], [0, EAVES, 0]),
    ("Jeweller south-east corner, cornice top", [1550, 497], [6.0, EAVES, 0]), ("Door face west end, cornice top", [1040, 531], [-1.3, EAVES, 2.2]),
    ("Lock-up shop / cafe, pavement", [885, 950], [-1.3, 0, 6.0]), ("Cafe / terrace house 1, pavement", [642, 835], [CAFE_B[0], 0, CAFE_B[1]]),
    ("Quay corner, coping", [1159, 1436], [QUAY_W, 0, QUAY_S]), ("Quay west arm at the image edge", [0, 941], [QUAY_W, 0, 13.8]),
    ("Railing corner post, base", [1146, 1428], [RAIL_W, 0, RAIL_S]), ("Railing corner post, top", [1146, 1338], [RAIL_W, 1.1, RAIL_S]),
    ("Cottage corner at the yard, pavement", [1925, 905], [YARD_E, 0, COT_Z]), ("Viaduct, north abutment base", [2262, 880], [via(ARCH_Z1)[0], 0, ARCH_Z1]),
    ("Viaduct, south abutment base", [2590, 1010], [via(ARCH_Z0)[0], 0, ARCH_Z0]), ("Street lamp quay south, base", [452, 1147], [-10.8, 0, 0.1]),
    ("Street lamp quay south, top", [459, 836], [-10.8, 4.1, 0.1]), ("Side passage east corner, pavement", [1672, 935], [8.3, 0, 0]),
    ("Roadworks barrier, east end", [395, 805], [KERB_E + 0.9, 0, RW_Z]), ("North kerb at the loading bay", [1924, 980], [9.6, 0, KERB_N]),
    ("Shop window sill, west", [1250, 938], [0.85, 1.0, 0]), ("Basement grille, east foot", [1462, 975], [4.5, 0.05, 0])]
CHECK = [
    ("Roof apex (hips meet)", [1175, 400], [1.6, 7.8, 2.6]), ("Ridge east end at the chimney", [1480, 392], [6.0, 7.8, 2.6]),
    ("Side passage roof, front east corner", [1672, 690], [8.3, 3.6, 0]), ("Fire exit sill, centre", [1631, 600], [11.7, FFL1, 6.0]),
    ("Rear range wall top, east", [1690, 440], [12.4, EAVES, 6.0]), ("Fire escape, head of the stair", [1762, 603], [12.3, FFL1, 4.8]),
    ("Fire escape, foot of the stair", [1832, 892], [12.3, 0, 1.0]), ("Stair gate, west post top", [1822, 752], [11.8, 2.45, 0.9]),
    ("Side door head, centre", [1615, 803], [7.15, DOOR_H, 0]), ("Front door leaf top, centre", [1145, 833], [-0.48, DOOR_H, 0.82]),
    ("Shutter bottom lath, west", [1250, 858], [0.85, 2.15, 0]), ("First-floor window sill, south west", [1300, 705], [1.72, 4.2, 0]),
    ("Van, rear near corner on the road", [1993, 990], [9.5, -KERB, -5.64]), ("Van, front near corner on the road", [2232, 935], [14.5, -KERB, -5.64]),
    ("Van roof, rear far corner", [1935, 842], [9.5, 1.85, -3.67]), ("Estate, rear near corner", [1445, 1305], [-5.7, -KERB, -13.22]),
    ("Estate, front near corner", [1757, 1230], [-0.9, -KERB, -13.22]), ("Hatchback, front near corner", [2288, 1125], [7.58, -KERB, -13.2]),
    ("Saloon, rear west corner", [300, 990], [-8.98, -KERB, 8.68]), ("Bus shelter, north road-side post base", [778, 1195], [-9.45, 0, -4.9]),
    ("Bus shelter, south quay-side post base", [927, 1310], [-10.85, 0, -10.1]), ("Bus shelter, south quay-side post top", [927, 1135], [-10.85, 2.3, -10.1]),
    ("Street lamp quay north, top", [88, 718], [-9.5, 4.1, 14.5]), ("Green bin, top front", [1690, 838], [8.95, 1.35, 0.5]),
    ("Cafe eaves at terrace house 1", [645, 492], [CAFE_B[0], 5.4, CAFE_B[1]]), ("Terrace house 2 eaves, north end", [345, 385], [row(28.75)[0], 5.0, 28.75]),
    ("Terrace house 5 eaves, north end", [115, 310], [row(43.2)[0], 4.4, 43.2]), ("Cottage eaves at the viaduct", [2250, 598], [via(COT_Z)[0], 5.3, COT_Z]),
    ("Arch crown", [2420, 700], [VIA_X, 4.4, (ARCH_Z0 + ARCH_Z1) / 2]), ("Viaduct parapet at the cottages", [2262, 590], [via(ARCH_Z1)[0], 5.6, ARCH_Z1]),
    ("Excavator cab roof", [170, 480], [0.5, 2.75, 33.5]), ("Church spire tip", [1493, 0], [70.0, 46.0, 235.0])]

SCALE = {"references": [
    {"what": "Quay railing posts", "assumed": "1.1 m to the top rail", "px": "68 to 90 px tall (14 posts measured)", "gives": "0.91 to 1.05 m through the fitted camera"},
    {"what": "Estate car", "assumed": "4.75 x 1.80 m", "px": "side 321 px, rear 93 px", "gives": "5.04 x 2.07 m: drawn 6 and 15 per cent large"},
    {"what": "Hatchback", "assumed": "4.35 x 1.80 m", "px": "side 258 px, rear 94 px", "gives": "4.87 x 2.29 m: drawn 12 and 27 per cent large"},
    {"what": "Panel van", "assumed": "5.1 x 1.95 x 1.97 m", "px": "side 245 px, rear 75 px, 133 px tall", "gives": "4.95 x 1.80 x 1.92 m"},
    {"what": "Small saloon", "assumed": "4.45 x 1.75 m", "px": "side 145 px, rear 88 px", "gives": "4.57 x 1.89 m"},
    {"what": "Bus shelter", "assumed": "about 4.2 x 1.5 x 2.4 m (laid out 5.2 x 1.4 x 2.3 m as drawn)", "px": "roof 247 x 97 px, posts 168 to 183 px", "gives": "4.83 x 1.34 x 2.14 m"},
    {"what": "Street lamps", "assumed": "equal, about 4.2 m", "px": "312 px (south), 197 px (north)", "gives": "4.08 m and 2.93 m: the north lamp is drawn small"},
    {"what": "Jeweller, cornice top", "assumed": "two kit storeys, 6.4 m", "px": "470 px at the arris", "gives": "6.56 m"},
    {"what": "Jeweller, string course", "assumed": "first floor at 3.2 m", "px": "261 px above the pavement", "gives": "3.67 m (a band above the floor level)"},
    {"what": "Front door leaves", "assumed": "kit 2.1 m", "px": "168 px", "gives": "2.40 m: drawn 14 per cent tall; the transom tops out at 2.84 m"},
    {"what": "Side door", "assumed": "kit 2.1 m", "px": "112 px", "gives": "2.08 m"},
    {"what": "Wheelie bins", "assumed": "1100 l, 1.37 m", "px": "87 px", "gives": "1.29 m"},
    {"what": "Shop window", "assumed": "", "px": "sill 74 px, shutter bottom 154 px above the pavement", "gives": "sill 1.05 m, shutter bottom 2.18 m, glass 4.1 m wide"},
    {"what": "Basement grille", "assumed": "", "px": "95 x 40 px", "gives": "1.6 m wide, top 0.57 m above the pavement"}],
    "result": "At the jeweller's shop-window face 1 m is 57.6 px along the facade and 72 px vertically (full-resolution image, 2688 px wide). "
              "The image is not one perspective: its foreground is drawn with a long lens and its background with a wide one."}

doc = {
    "meta": {"level": "L1, the jeweller (tutorial)", "version": 1, "date": "2026-11-29", "units": "metres, degrees",
             "axes": "Unity: x east, y up, z north; yaw about +y, 0 looks along +z, 90 along +x",
             "origin": "pavement level at the arris between the jeweller's canted door face and its shop-window face",
             "image": "docs/reference/tutorial-surroundings/concept_01.png (2688 x 1520, on main)",
             "generated_by": "Tools/level/build_block.py; do not edit by hand",
             "conventions": ["footprints of the jeweller are wall centre lines (walls 0.2 m, outer face 0.1 m outside); other buildings: outer faces",
                             "props and vehicles: pos is the centre of the base, size is [along x before yaw, height, along z before yaw]; a vehicle's nose points along +z before yaw",
                             "px is the label anchor in the image; items without px are hidden or inferred",
                             "access: reach (walk to it), enter (go in or through), see (never reached)",
                             "inferred true: not visible in the image, invented in its place and style",
                             "source: concept_01 (seen in the concept image), view_B, view_C or view_D (taken from an approved extra reference, "
                             "docs/reference/tutorial-surroundings-extra), inferred"],
             "kit": {"wall": 0.2, "storey_clear": CLEAR, "slab": 0.2, "door": [DOOR_W, DOOR_H], "ffl": {"basement": FFLB, "ground": FFL0, "first": FFL1},
                     "kerb": KERB, "stair_pitch_deg": 40}},
    "scale": SCALE,
    "camera": dict(CAMERA, fit_points=[{"name": n, "px": p, "world": r2(w)} for n, p, w in FIT],
                   check_points=[{"name": n, "px": p, "world": r2(w)} for n, p, w in CHECK]),
    "streets": {"names": {"east_west": "Quay Road", "north_south": "Canal Side"}, "kerbs": KERBS, "quay": QUAY,
                "row_facade": {"from": J3, "via": ROW_A, "bearing_deg_from_via": 6.5}},
    "ground": items["ground"], "buildings": items["buildings"], "openings": items["openings"], "props": items["props"],
    "vehicles": items["vehicles"], "boundaries": items["boundaries"], "backdrop": items["backdrop"],
    "jeweller": {"parts": [B_J, B_P, B_R, B_L], "floors": [BASEMENT, GROUND, FIRST, ROOF], "traversals": TRAVERSALS, "security": SECURITY,
                 "loot": LOOT, "guard": GUARD, "day": DAY, "hiding": HIDING, "police": POLICE,
                 "furniture": FURNITURE, "showroom_floor": SHOWROOM_FLOOR,
                 "history": [{"date": "2026-11-30", "what": "enlargement: the lock-up shop B04 taken over on both floors, the side passage B02 folded into the showroom, the rear range, first floor and basement re-partitioned (docs/LEVEL_L1.md 20.5)",
                              "old_showroom": SHOW_POLY_2911}],
                 "links": [{"from": "Stairwell", "to": "Basement Stairs", "by": "stair down"}, {"from": "Street", "to": "Yard", "by": "open yard mouth, past the bins"}],
                 "glazed_doors": ["Front Door", "Canal Door"],
                 "day_open_doors": ["Front Door", "Staff Door", "Stair Door", "Upper Stair Door", "Office Door", "Workshop Door",
                                    "Staff Room Door", "Basement Stair Door", "Utility Door"],
                 "open_points": [
                     {"asset": "Camera Strong Room, Safe, Safe Seismic Detector, Strong Room Door Contact", "why": "nobody opens the strong room by day: seen only from inside the secure room, in practice night-only knowledge (as in the old level)"},
                     {"asset": "Key card L2", "why": "on the night guard, who is not in the building by day; the rota names it"}],
                 "zones": {"public": ["Street", "Yard", "Showroom"],
                           "staff": ["Back Hall", "Stairwell", "Upper Hall", "Office", "Workshop", "Staff Room",
                                     "Basement Stairs", "Cellar", "Utility", "Fire Escape"],
                           "secure": ["Strong Room"]}},
    "entries": ENTRIES, "scouting": SCOUTING, "getaway": GETAWAY, "starts": STARTS,
    "boundary": {"segments": BOUNDARY, "note": "closed polygon of the ground a player can stand on outdoors; the jeweller is entered through its doors and links"},
    "far_bank": FAR_BANK,
    "backdrop_ring": {"inner_radius": 45, "outer_radius": 420, "centre": [2.0, 0.0],
                      "note": "everything outside the boundary: K items, the far terrace houses, the roadworks set, the railway. Simplified geometry, no collision, haze from 60 m"},
}

if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=1)
        fh.write("\n")
    print("wrote", os.path.normpath(OUT))
    print({k: len(v) for k, v in items.items()})
