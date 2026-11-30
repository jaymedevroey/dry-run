"""Batch 28 layout of the land-side backdrop, in level coordinates (x east, y up, z north, metres).

Sources: docs/level/L1_block.json (`backdrop`, `backdrop_ring`, `boundary`, `buildings`, `ground`), LEVEL_L1 sections 11
and 12, and the top third of concept_01. Everything here is decided once and shared by the builders and the checks.
"""

import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
BLOCK = json.load(open(os.path.join(REPO, "docs", "level", "L1_block.json"), encoding="utf-8"))
BACK = {k["id"]: k for k in BLOCK["backdrop"]}
BUILD = {b["id"]: b for b in BLOCK["buildings"]}
GROUND = {g["id"]: g for g in BLOCK["ground"]}

CENTRE = (2.0, 0.0)
R_OUT = 432.0
BASE = -0.2                    # backdrop ground under the level's own streets (carriageway -0.12, pavement 0)


def poly_xy(p):
    return [tuple(v["value"]) if isinstance(v, dict) else tuple(v) for v in p]


PLAY = [tuple(s["from"]) for s in BLOCK["boundary"]["segments"]]
G14 = poly_xy(GROUND["G14"]["polygon"])


def inside(poly, x, z):
    c = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if (z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
            c = not c
    return c


def smooth(e0, e1, v):
    t = min(1.0, max(0.0, (v - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- railway (K10)
# Round 2 (concept_01): the line leaves B15's viaduct (11.3 degrees east of north) and at once bends north-east on an
# 80 m radius, along the brow of the hill, to run east-north-east (83 degrees): from the concept camera it climbs the
# right edge of the frame and leaves it at the top right, leaving the roofscape behind the terrace open.
BEAR0 = math.atan2(0.2, 1.0)
X0 = 22.72
S_MIN, S_MAX = -70.0, 400.0
CURVE = (0.0, 80.0, math.radians(72.0))       # start chainage, radius, total turn
RAIL_Y = 7.0
CREST_Y = 6.6
CREST_HALF = 4.6
WALL_T = -10.7                 # west retaining wall along the back lane
LANE_T = (-14.2, -10.7)
LANE_S = (9.0, 79.0)
SLOPE = 1.6                    # natural bank, 1 in 1.6
TRACKS = (2.0, -2.0)           # track centres (t)
GAUGE = 1.435


def bearing(s):
    s0, r, turn = CURVE
    if s <= s0:
        return BEAR0
    return BEAR0 + min(turn, (s - s0) / r)


def P0(s, t=0.0):
    """the old straight line of B15 carried north: the back lane and the plots of the block are laid out on it"""
    x, z = X0 + math.sin(BEAR0) * s, math.cos(BEAR0) * s
    return (x + t * math.cos(BEAR0), z - t * math.sin(BEAR0))


def ST0(x, z):
    dx = x - X0
    return (dx * math.sin(BEAR0) + z * math.cos(BEAR0), dx * math.cos(BEAR0) - z * math.sin(BEAR0))


def _centreline(step=5.0):
    s = 0.0
    x, z = X0, 0.0
    fwd = [(s, x, z)]
    while s < S_MAX:
        b = bearing(s + step / 2)
        x += math.sin(b) * step
        z += math.cos(b) * step
        s += step
        fwd.append((s, x, z))
    s, x, z = 0.0, X0, 0.0
    back = []
    while s > S_MIN:
        x -= math.sin(BEAR0) * step
        z -= math.cos(BEAR0) * step
        s -= step
        back.append((s, x, z))
    return list(reversed(back)) + fwd


LINE = _centreline()


def P(s, t=0.0):
    """level (x, z) at chainage s, offset t (east positive)"""
    s = min(max(s, LINE[0][0]), LINE[-1][0])
    for i in range(len(LINE) - 1):
        s0, x0, z0 = LINE[i]
        s1, x1, z1 = LINE[i + 1]
        if s <= s1 or i == len(LINE) - 2:
            k = (s - s0) / (s1 - s0)
            x, z = x0 + (x1 - x0) * k, z0 + (z1 - z0) * k
            b = math.atan2(x1 - x0, z1 - z0)
            return (x + t * math.cos(b), z - t * math.sin(b))


def heading_deg(s):
    """level yaw of the line at s (0 along +z, 90 along +x)"""
    a, b = P(s - 1), P(s + 1)
    return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))


def ST(x, z):
    """chainage and east offset of a level point from the railway centreline"""
    best = None
    for i in range(len(LINE) - 1):
        s0, x0, z0 = LINE[i]
        s1, x1, z1 = LINE[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L2 = dx * dx + dz * dz
        k = ((x - x0) * dx + (z - z0) * dz) / L2
        kc = min(1.0, max(0.0, k))
        px, pz = x0 + dx * kc, z0 + dz * kc
        d2 = (x - px) ** 2 + (z - pz) ** 2
        if best is None or d2 < best[0]:
            L = math.sqrt(L2)
            t = ((x - x0) * dz - (z - z0) * dx) / L
            best = (d2, s0 + (s1 - s0) * k, t)
    return best[1], best[2]


def _wall_factor(s):
    a, b = LANE_S
    if a <= s <= b:
        return 1.0
    d = (a - s) if s < a else (s - b)
    return max(0.0, 1.0 - d / 8.0)


def emb_height(s, t):
    if abs(t) <= CREST_HALF:
        return CREST_Y
    nat = CREST_Y - (abs(t) - CREST_HALF) / SLOPE
    return nat if nat > BASE + 0.01 else None


# ---------------------------------------------------------------- the town falls away to the north-east
# The concept camera (JSON camera) looks down 11 degrees with a long lens: the top of its frame meets flat ground only
# 270 m away, so a flat town can never show the image's roofscape, church and hazy horizon. Inside that camera's view
# (bearings 12 to 72 degrees from it) the ground behind the railway falls: a steep wooded bank under the line, then a
# hillside of terraces whose rows each rise a little in the frame, down to a valley edge and a far tree line.
# From the block's streets this is all below the near roofs and the railway; outside the sector the town stays level.
CAM = (BLOCK["camera"]["pos"][0], BLOCK["camera"]["pos"][2])
# round 2b: the rows' ridges (ground + 8 m) climb from 4.9 to 4.3 degrees below the camera's level between 200 and
# 600 m, so each row shows over the one before it in the 90 px strip the frame leaves above the block's own roofs
# round 2e: beyond 620 m the valley's far side rises again, wooded, a low ridge 11 m under the town: from the concept camera
# only its foot shows (at the top edge of the frame); from the block's high windows and the roofs it fills the band
# between the railway and the sky, so the block never stands against an empty horizon
PROFILE = [(148.0, 0.0), (200.0, -5.6), (250.0, -9.6), (300.0, -13.4), (400.0, -20.5), (500.0, -27.2), (600.0, -33.4),
           (640.0, -35.0), (700.0, -29.0), (760.0, -19.0), (810.0, -13.0), (840.0, -11.0)]
D_END = 835.0                  # the valley ground ends here, behind the far tree line
HOLLOW = (-8.0, 50.0)          # the church stands in a shallow hollow (depth, radius)
CHURCH_LANE = 2.6              # Church Street: no houses within this many degrees of the church's bearing, so the
                               # concept camera sees the church down the street over the falling roofs


def cam_polar(x, z):
    """distance and bearing (degrees, 0 north, 90 east) of a level point from the concept camera"""
    return math.hypot(x - CAM[0], z - CAM[1]), math.degrees(math.atan2(x - CAM[0], z - CAM[1]))


def cam_point(D, b):
    return (CAM[0] + D * math.sin(math.radians(b)), CAM[1] + D * math.cos(math.radians(b)))


def sector(b):
    return smooth(12.0, 21.0, b) * (1.0 - smooth(58.0, 72.0, b))


def prof(D):
    if D <= PROFILE[0][0]:
        return 0.0
    for (d0, h0), (d1, h1) in zip(PROFILE, PROFILE[1:]):
        if D <= d1:
            k = (D - d0) / (d1 - d0)
            if d0 == PROFILE[0][0]:
                k = k * k * (3 - 2 * k)
            return h0 + (h1 - h0) * k
    return PROFILE[-1][1]


def ground_rise(x, z, t):
    D, b = cam_polar(x, z)
    w = sector(b)
    if w <= 0.0:
        return 0.0
    side = smooth(13.0, 32.0, -t)          # the line keeps its level: the land falls on its north-west side only
    h = prof(D)
    cx, cz = CHURCH["pos"]
    h += HOLLOW[0] * math.exp(-((x - cx) ** 2 + (z - cz) ** 2) / (2 * HOLLOW[1] ** 2))
    return w * side * h


def Hg(x, z, st=None):
    """the backdrop ground (terrain mesh): flat town, rising wooded ground towards the horizon"""
    s, t = st if st else ST(x, z)
    return BASE + ground_rise(x, z, t)


def H(x, z, st=None):
    """ground or embankment, whichever is higher: where things stand"""
    s, t = st if st else ST(x, z)
    h = BASE + ground_rise(x, z, t)
    if s > 9.0:
        e = emb_height(s, t)
        if e is not None:
            h = max(h, e)
    return h

# ---------------------------------------------------------------- what the backdrop ground leaves to other zones
HOLES = [
    (-1e9, -11.2, -1e9, 58.0),    # canal west arm, far bank and K13's strip (far-bank zone)
    (-1e9, 15.2, -1e9, -15.6),    # quay, canal south arm, far bank
    (12.8, 30.0, -17.6, 12.0),    # cottages, brick block, viaduct (B15), underpass (G17) and its end wall (K14)
    (12.8, 40.0, -24.6, -17.6),   # canal beyond the viaduct (G20) up to K15
]


def in_hole(x, z):
    for x0, x1, z0, z1 in HOLES:
        if x0 <= x <= x1 and z0 <= z <= z1:
            return True
    return inside(PLAY, x, z) or inside(G14, x, z)


def in_land(x, z):
    if z < -62.0 or x < -165.0:
        return False
    if math.hypot(x - CENTRE[0], z - CENTRE[1]) <= R_OUT:
        return True
    D, b = cam_polar(x, z)
    return D <= D_END and sector(b) > 0.02


# ---------------------------------------------------------------- streets
# Canal Side runs on north behind the roadworks (G14 ends at z 50), bends round the end of the near row and carries
# on north through the terraced streets.
CANAL_SIDE = [(-5.6, 50.0), (-5.0, 56.0), (-2.6, 63.0), (1.6, 70.0), (4.6, 80.0), (5.8, 110.0), (5.6, 150.0),
              (3.0, 210.0), (-2.0, 280.0), (-9.0, 360.0), (-16.0, 440.0)]
CARRIAGE = 6.5
PAVE = 2.0
ROW_U = (0.196, 0.981)                       # Canal Side row front direction (B11, B12)
ROW_FRONT0 = (6.48, 52.0)                    # B12 front, north end


def row_front_x(z):
    return ROW_FRONT0[0] + (z - ROW_FRONT0[1]) * ROW_U[0] / ROW_U[1]


def densify(pl, step):
    out = [pl[0]]
    for a, b in zip(pl, pl[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(math.ceil(L / step)))
        for i in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    return out


def lateral(pl, x, z):
    best = 1e9
    for a, b in zip(pl, pl[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dz * dz
        k = min(1.0, max(0.0, ((x - a[0]) * dx + (z - a[1]) * dz) / L2))
        best = min(best, math.hypot(x - a[0] - dx * k, z - a[1] - dz * k))
    return best


STREETS_Z = [-8.0, 36.0, 80.0, 124.0, 168.0, 212.0, 256.0, 300.0, 344.0, 388.0, 432.0, 476.0, 520.0, 564.0, 608.0, 652.0]
CROSS_X = [-40.0, 95.0, 160.0, 222.0, 290.0, 356.0, 420.0]
HOUSE_DEPTH = 7.5
FRONT_OFF = 5.0                              # house fronts 5 m from the street centreline (3 m half carriageway + 2 m pavement)
# K01 stands where the concept shows it from the comparison camera: 37 degrees, 520 m from it, low in the valley
CHURCH_D, CHURCH_B, CHURCH_SCALE = 520.0, 37.2, 0.4
_cp = (CAM[0] + CHURCH_D * math.sin(math.radians(CHURCH_B)), CAM[1] + CHURCH_D * math.cos(math.radians(CHURCH_B)))
CHURCH = dict(pos=_cp, yard=(_cp[0] - 22.0, _cp[0] + 22.0, _cp[1] - 18.0, _cp[1] + 18.0))
TREE_KEEP = [(-6.0, 95.0, 10.5), (-20.0, 110.0, 7.0), (50.0, 95.0, 7.0), (20.8, 69.5, 5.0)]
BAND_D = (612.0, 650.0, 690.0, 735.0, 780.0, 822.0)   # tree lines on the valley floor and up its far side (K11)


def on_bank(x, z):
    """the steep wooded bank under the railway (K06): no houses, trees and scrub"""
    D, b = cam_polar(x, z)
    return sector(b) > 0.25 and 146.0 < D < 198.0 and ST(x, z)[1] < 0


def street_ok(x, z):
    """a point of a K09 street or house is allowed here"""
    if not in_land(x, z) or in_hole(x, z):
        return False
    s, t = ST(x, z)
    if abs(t) < 17.0:
        return False
    if z < 70.0 and -24.0 < x < 72.0 and not (x > 50.0 and t > 0.0):
        return False                         # the block, the roadworks, the near row, its gardens and the land in the curve
    if on_bank(x, z):
        return False
    if x < -24.0 and z < 66.0:
        return False
    D, b = cam_polar(x, z)
    if sector(b) > 0.3:
        return D < BAND_D[0] - 25.0 or 700.0 < D < 800.0      # the town, and a village on the far side
    return math.hypot(x - CENTRE[0], z - CENTRE[1]) <= 345.0


def in_church_lane(x, z):
    D, b = cam_polar(x, z)
    return 190.0 < D < CHURCH_D + 14.0 and abs(b - CHURCH_B) < CHURCH_LANE + 120.0 / D


def house_ok(cx, cz, w, d):
    for dx in (-w / 2, w / 2):
        for dz in (-d / 2, d / 2):
            if not street_ok(cx + dx, cz + dz):
                return False
    if lateral(CANAL_SIDE, cx, cz) < 5.25 + HOUSE_DEPTH + 1.0 + w / 2:
        return False
    for xc in CROSS_X:
        if abs(cx - xc) < 4.0 + w / 2:
            return False
    for tx, tz, tr in TREE_KEEP:
        if math.hypot(cx - tx, cz - tz) < tr + max(w, d) / 2:
            return False
    x0, x1, z0, z1 = CHURCH["yard"]
    if x0 - w / 2 < cx < x1 + w / 2 and z0 - d / 2 < cz < z1 + d / 2:
        return False
    if in_church_lane(cx, cz):
        return False
    return True


def terraces(seed=28):
    """K09 houses: dicts cx, cz, w, d, facing (+1 front faces north, -1 south), eaves, facade, terrace id, street"""
    rnd = random.Random(seed)
    houses = []
    tid = 0
    for zs in STREETS_Z:
        for side in (-1, 1):
            cz = zs + side * (FRONT_OFF + HOUSE_DEPTH / 2)
            x = -130.0 + rnd.uniform(0, 6)
            run, limit = 0, 8
            eaves = 5.4
            facade = "Facade_Brick_Windowed"
            while x < 700.0:
                w = rnd.uniform(4.7, 5.6)
                cx = x + w / 2
                if run < limit and house_ok(cx, cz, w, HOUSE_DEPTH):
                    if run == 0:
                        tid += 1
                        limit = rnd.randint(6, 14)
                        eaves = rnd.uniform(5.0, 5.9)
                        facade = "Facade_Render_Windowed" if rnd.random() < 0.25 else "Facade_Brick_Windowed"
                    houses.append(dict(cx=cx, cz=cz, w=w, d=HOUSE_DEPTH, facing=-side, eaves=eaves, facade=facade,
                                       tid=tid, zs=zs, ua=(1.0, 0.0)))
                    run += 1
                    x += w
                else:
                    x += rnd.uniform(2.5, 6.0) if run else 1.0
                    run = 0
    # Canal Side north: terraces fronting the road on both sides, so the street closes the view up it
    pts = densify(CANAL_SIDE, 1.0)
    for side in (-1, 1):                     # -1 west (left of the road going north), +1 east
        acc, run, limit = 0.0, 0, 8
        need = rnd.uniform(4.7, 5.6)
        for a, b in zip(pts, pts[1:]):
            acc += math.hypot(b[0] - a[0], b[1] - a[1])
            if acc < need or b[1] < 82.0 or b[1] > 275.0:
                continue
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ua = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            rn = (ua[1], -ua[0])             # right-hand normal (east)
            w = need
            off = side * (CARRIAGE / 2 + PAVE + HOUSE_DEPTH / 2)
            mid = (b[0] - ua[0] * w / 2 + rn[0] * off, b[1] - ua[1] * w / 2 + rn[1] * off)
            acc = 0.0
            need = rnd.uniform(4.7, 5.6)
            ok = run < limit and all(abs(mid[1] - zs) > FRONT_OFF + w / 2 + 0.5 for zs in STREETS_Z)
            if ok:
                for dx in (-w / 2, w / 2):
                    for dd in (-HOUSE_DEPTH / 2, HOUSE_DEPTH / 2):
                        px = mid[0] + ua[0] * dx + rn[0] * dd
                        pz = mid[1] + ua[1] * dx + rn[1] * dd
                        if not (in_land(px, pz) and not in_hole(px, pz) and abs(ST(px, pz)[1]) > 17.0):
                            ok = False
                for tx, tz, tr in TREE_KEEP:
                    if math.hypot(mid[0] - tx, mid[1] - tz) < tr + 4.0:
                        ok = False
            if ok:
                if run == 0:
                    tid += 1
                    limit = rnd.randint(7, 14)
                    eaves = rnd.uniform(5.0, 5.9)
                    facade = "Facade_Render_Windowed" if rnd.random() < 0.3 else "Facade_Brick_Windowed"
                houses.append(dict(cx=mid[0], cz=mid[1], w=w, d=HOUSE_DEPTH, facing=side, eaves=eaves, facade=facade,
                                   tid=tid, zs=None, ua=ua))
                run += 1
            else:
                run = 0
    return houses

# ---------------------------------------------------------------- the backs of the block (X09) and the near row
N_IN = (ROW_U[1], -ROW_U[0])                 # into the row houses, from the front (east)
NEAR_W = 4.487
NEAR_DEPTH = 4.5
NEAR = []
for _i in range(3):
    f0 = (ROW_FRONT0[0] + ROW_U[0] * NEAR_W * _i, ROW_FRONT0[1] + ROW_U[1] * NEAR_W * _i)
    f1 = (f0[0] + ROW_U[0] * NEAR_W, f0[1] + ROW_U[1] * NEAR_W)
    b0 = (f0[0] + N_IN[0] * NEAR_DEPTH, f0[1] + N_IN[1] * NEAR_DEPTH)
    b1 = (f1[0] + N_IN[0] * NEAR_DEPTH, f1[1] + N_IN[1] * NEAR_DEPTH)
    NEAR.append(dict(id=f"N{_i + 1}", front=(f0, f1), back=(b0, b1), eaves=4.1, ridge=5.4,
                     wall=["Brick_RedBrown", "Render_White", "Brick_RedBrown"][_i]))
NEAR_END_Z = NEAR[-1]["front"][1][1]


def plots():
    """one back plot per row house: back edge (south, north corners) and how far the garden runs to the lane"""
    out = []
    for bid in ("B06", "B07", "B08", "B09", "B10", "B11", "B12"):
        fp = BUILD[bid]["footprint"]
        out.append(dict(id=bid, back=(tuple(fp[3]), tuple(fp[2])), eaves=BUILD[bid]["eaves"]))
    for n in NEAR:
        out.append(dict(id=n["id"], back=n["back"], eaves=n["eaves"]))
    for p in out:
        (x0, z0), (x1, z1) = p["back"]
        L = math.hypot(x1 - x0, z1 - z0)
        u = ((x1 - x0) / L, (z1 - z0) / L)
        n = (u[1], -u[0])
        depth = []
        for (x, z) in p["back"]:
            s, t = ST0(x, z)
            b = BEAR0
            depth.append((LANE_T[0] - 0.23 - t) / (n[0] * math.cos(b) - n[1] * math.sin(b)))
        p.update(u=u, n=n, width=L, depth=depth)
    return out


# ---------------------------------------------------------------- trees (Batch35 library) and lamps (instances)
# Every tree, shrub and hedge of the backdrop is a Batch35 library model, named in placement.json as it stands: near
# model within LIB_NEAR_M of the block, the _Far model beyond (the assembly's rule). The concept's trees are soft and
# half bare: a third of them are the bare models, and a "half bare" tree is a bare one with a small crowned one in it.
LIB_BATCH = "Batch35_L1_Trees"
LIB_NEAR_M = 60.0
LIB_CENTRE = (3.0, 3.0)
LIB_H = {"Oak_Large_Autumn": 17.3, "Bare_Large_A": 15.0, "Bare_Large_B": 15.4, "Autumn_Medium_A": 13.0,
         "Autumn_Medium_B": 12.5, "Autumn_Medium_C": 12.0, "RowTree_Tall_A": 14.4, "RowTree_Tall_B": 14.6,
         "RowTree_Tall_C": 13.3, "Garden_Small_A": 5.0, "Garden_Small_B": 3.9, "Shrub_A": 1.05, "Shrub_B": 1.6,
         "Shrub_C": 2.2, "Hedge_Section": 2.7, "Ivy_Patch": 4.0, "Ivy_Hanging": 0.6}
LEAFY = ["Autumn_Medium_A", "Autumn_Medium_B", "Autumn_Medium_C"]
BARE = ["Bare_Large_A", "Bare_Large_B"]
ROW = ["RowTree_Tall_A", "RowTree_Tall_B", "RowTree_Tall_C"]


def lib_model(name, x, z):
    far = math.hypot(x - LIB_CENTRE[0], z - LIB_CENTRE[1]) > LIB_NEAR_M
    return "SM_L1_Trees_" + name + ("_Far" if far else "")


def frame_cap(x, z):
    """the tallest a tree may stand here without closing the concept frame's sky: the top of the frame meets this
    height (plus a little, so a few crowns break the skyline as in the image)"""
    D, b = cam_polar(x, z)
    if not (18.0 < b < 52.0):
        return 99.0
    if 26.0 < b < 46.0:
        # the middle of the frame: in front of the roofscape keep trees under the line of its nearest rows
        if D < 240.0:
            return 19.562 - D * math.tan(math.radians(4.95))
        return H(x, z) + 10.5
    return 19.562 - D * math.tan(math.radians(4.17)) + 2.0


def tree_list(houses, seed=7):
    rnd = random.Random(seed)
    T = []

    def add(name, kid, x, z, scale=1.0, yaw=None, cap=True):
        g = H(x, z)
        if cap and name in LIB_H and LIB_H[name] > 3.0:
            room = frame_cap(x, z) - g
            if room / LIB_H[name] < 0.5:
                # no room for a tree here: a garden tree or a bramble clump instead
                name = "Garden_Small_A" if room > 3.5 else "Shrub_C"
                scale = min(1.2, max(0.6, room / LIB_H[name]))
            else:
                scale = min(scale, room / LIB_H[name])
        T.append(dict(model=lib_model(name, x, z), lib=name, id=kid, x=x, z=z, y=g,
                      yaw=rnd.uniform(0, 360) if yaw is None else yaw, scale=scale))

    def tree(kid, x, z, sc, kinds=(0.45, 0.3, 0.12, 0.13)):
        """one town tree: leafy, bare, row tree or half bare (a bare tree with a small crowned one in it)"""
        r = rnd.random()
        if r < kinds[0]:
            add(rnd.choice(LEAFY), kid, x, z, sc)
        elif r < kinds[0] + kinds[1]:
            add(rnd.choice(BARE), kid, x, z, sc * 0.95)
        elif r < kinds[0] + kinds[1] + kinds[2]:
            add(rnd.choice(ROW), kid, x, z, sc)
        else:
            add(rnd.choice(BARE), kid, x, z, sc)
            add("Autumn_Medium_C", kid, x + rnd.uniform(-1.2, 1.2), z + rnd.uniform(-1.2, 1.2), sc * 0.62)

    # the named trees of the JSON (positions for a player on the ground)
    add("Oak_Large_Autumn", "K02", -6.0, 95.0, 1.0, 20.0, cap=False)
    add("Autumn_Medium_A", "K04", -20.0, 110.0, 1.0, cap=False)
    add("Autumn_Medium_B", "K05", 50.0, 95.0, 1.0)
    add("Bare_Large_A", "K03", 20.8, 69.5, 1.0, 40.0, cap=False)
    # the concept's big bare tree over the roofs, left of the church (as the comparison camera sees it)
    x, z = cam_point(300.0, 32.3)
    add("Bare_Large_B", "K09", x, z, 0.8, 115.0)
    # K06: the wooded bank under the railway, thick, a third of it bare
    for b in range(14, 66, 3):
        for D in (156.0, 170.0, 184.0):
            x, z = cam_point(D + rnd.uniform(-5, 5), b + rnd.uniform(-1.2, 1.2))
            if not on_bank(x, z) or in_hole(x, z) or abs(ST(x, z)[1]) < 15.0 or rnd.random() < 0.25:
                continue
            tree("K06", x, z, rnd.uniform(0.6, 0.85), kinds=(0.5, 0.3, 0.0, 0.2))
            if rnd.random() < 0.6:
                add(rnd.choice(("Shrub_B", "Shrub_C")), "K06", x + rnd.uniform(-4, 4), z + rnd.uniform(-4, 4),
                    rnd.uniform(1.0, 1.5))
    # K06: the scrubby land inside the curve, between the back lane and the railway
    for x, z, n in ((27.0, 26.0, "Autumn_Medium_C"), (31.0, 40.0, "Garden_Small_A"), (36.0, 52.0, "Autumn_Medium_A"),
                    (22.0, 47.0, "Garden_Small_A"), (44.0, 60.0, "Autumn_Medium_B"), (25.5, 36.0, "Shrub_C"),
                    (33.0, 30.0, "Shrub_B"), (40.0, 45.0, "Shrub_C"), (29.0, 58.0, "Shrub_B")):
        if abs(ST(x, z)[1]) > 12.0:
            add(n, "K06", x, z, rnd.uniform(0.75, 0.95))
    for _ in range(46):                      # bramble and scrub over the rest of that rough ground
        x, z = rnd.uniform(14.0, 62.0), rnd.uniform(12.0, 68.0)
        if ST0(x, z)[1] > -9.5 and ST(x, z)[1] < -13.0 and not in_hole(x, z):
            add(rnd.choice(("Shrub_C", "Shrub_B", "Shrub_C", "Garden_Small_A")), "K06", x, z, rnd.uniform(1.0, 1.6))
    # K06: trees beyond the line on its south-east side (the top right corner of the concept, over the rails)
    for s in range(48, 132, 7):
        for t in (19.0, 26.0, 33.0, 41.0, 50.0):
            if rnd.random() < 0.3:
                continue
            x, z = P(s + rnd.uniform(-3, 3), t + rnd.uniform(-3, 3))
            if in_hole(x, z) or not in_land(x, z):
                continue
            tree("K06", x, z, rnd.uniform(0.7, 0.95), kinds=(0.55, 0.25, 0.0, 0.2))
    # K10: library shrubs as accents on the embankment's ivy carpet
    s = 12.0
    while s < 300.0:
        for side in (-1, 1):
            if rnd.random() < 0.55:
                x, z = P(s + rnd.uniform(-2, 2), side * rnd.uniform(6.0, 9.5))
                add(rnd.choice(("Shrub_B", "Shrub_C", "Shrub_B")), "K10", x, z, rnd.uniform(0.9, 1.3))
        s += rnd.uniform(8.0, 13.0)
    # K01: the churchyard
    cx, cz = CHURCH["pos"]
    for dx, dz in ((-20, -12), (-17, 13), (14, -14), (-4, 16), (18, 12), (6, -17)):
        tree("K01", cx + dx, cz + dz, rnd.uniform(0.7, 0.9), kinds=(0.45, 0.35, 0.0, 0.2))
    # K09: trees in the yards and alleys between the rows, the town's soft half-bare canopy
    for zs in STREETS_Z:
        za = zs + 22.0
        x = -125.0 + rnd.uniform(0, 15)
        while x < 470.0:
            z = za + rnd.uniform(-5.0, 5.0)
            r = math.hypot(x - CENTRE[0], z - CENTRE[1])
            if street_ok(x, z) and not in_church_lane(x, z) and rnd.random() < (0.45 if r < 130 else 0.6) and \
                    all(math.hypot(x - h["cx"], z - h["cz"]) > 5.0 for h in houses if abs(h["cz"] - z) < 12 and abs(h["cx"] - x) < 12):
                tree("K09", x, z, rnd.uniform(0.7, 1.0))
            x += rnd.uniform(11.0, 22.0)
    # gardens behind the near row and the block
    for x, z, n, sc in ((16.6, 49.0, "Garden_Small_B", 1.0), (18.6, 60.5, "Garden_Small_A", 1.0),
                        (7.6, 12.6, "Garden_Small_A", 0.8)):
        add(n, "X09", x, z, sc, cap=False)
    # street trees on Canal Side north, in the pavement
    pts = densify(CANAL_SIDE, 2.0)
    acc, side = 0.0, 1
    for a, b in zip(pts, pts[1:]):
        acc += math.hypot(b[0] - a[0], b[1] - a[1])
        if acc >= 21.0 and 84.0 < b[1] < 260.0 and all(abs(b[1] - zs) > 8.0 for zs in STREETS_Z):
            acc = 0.0
            dx, dz = b[0] - a[0], b[1] - a[1]
            L0 = math.hypot(dx, dz)
            off = side * (CARRIAGE / 2 + 1.1)
            tree("K09", b[0] + dz / L0 * off, b[1] - dx / L0 * off, rnd.uniform(0.75, 0.95), kinds=(0.25, 0.35, 0.4, 0.0))
            side = -side
    return T


def hedge_list():
    """K07: the clipped hedges at the garden ends of the row (were blobs in the Backs model)"""
    out = []
    for p in plots():
        if p["id"] not in ("B06", "B07", "B08", "B09", "N2"):
            continue
        (x0, z0), _ = p["back"]
        u, n = p["u"], p["n"]
        dep = min(p["depth"])
        yaw = math.degrees(math.atan2(-u[1], u[0]))
        k = max(1, int(round(p["width"] / 3.6)))
        for j in range(k):
            a = p["width"] * (j + 0.5) / k
            d = -dep + 1.0                   # garden end, d negative is away from the house (n points into it)
            x, z = x0 + u[0] * a - n[0] * d, z0 + u[1] * a - n[1] * d
            out.append(dict(model=lib_model("Hedge_Section", x, z), lib="Hedge_Section", id="K07", x=x, z=z,
                            y=BASE, yaw=yaw, scale=round(p["width"] / k / 3.65 * 1.05, 3)))
        if p["id"] in ("B07", "N2"):
            x, z = x0 + u[0] * 0.9 + n[0] * 5.6, z0 + u[1] * 0.9 + n[1] * 5.6
            out.append(dict(model=lib_model("Garden_Small_B", x, z), lib="Garden_Small_B", id="X09", x=x, z=z,
                            y=BASE, yaw=37.0 * len(out), scale=0.8))
    return out


def lamp_list(seed=11):
    """street lamps of Canal Side north and every terrace street: far, they read at night as a string of points"""
    rnd = random.Random(seed)
    L = []
    pts = densify(CANAL_SIDE, 2.0)
    acc, side = 0.0, 1
    for a, b in zip(pts, pts[1:]):
        acc += math.hypot(b[0] - a[0], b[1] - a[1])
        if acc >= 30.0 and b[1] > 57.0:
            acc = 0.0
            dx, dz = b[0] - a[0], b[1] - a[1]
            L0 = math.hypot(dx, dz)
            nx, nz = dz / L0, -dx / L0
            off = side * (CARRIAGE / 2 + 0.45)
            L.append(dict(x=b[0] + nx * off, z=b[1] + nz * off, yaw=math.degrees(math.atan2(-nx * side, -nz * side))))
            side = -side
    for zs in STREETS_Z:
        x = -120.0 + rnd.uniform(0, 10)
        while x < 700.0:
            sgn = 1 if (int(x) // 31) % 2 else -1
            z = zs + sgn * (CARRIAGE / 2 + 0.45)
            seen = sector(cam_polar(x, z)[1]) > 0.3 or math.hypot(x - CENTRE[0], z - CENTRE[1]) < 160.0
            if seen and street_ok(x, z) and street_ok(x, zs) and lateral(CANAL_SIDE, x, z) > 6.0:
                L.append(dict(x=x, z=z, yaw=180.0 if sgn > 0 else 0.0))
            x += rnd.uniform(26.0, 34.0)
    for l in L:
        l["y"] = H(l["x"], l["z"]) + 0.08
    return L
