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
# B15's line (11.3 degrees east of north, 9 m crest, rails at 7.0) carried on north; from s 90 it bends east on a
# 380 m radius so the church (K01, 70, 235) stands west of the tracks as in the image, then runs straight again.
BEAR0 = math.atan2(0.2, 1.0)
X0 = 22.72
S_MIN, S_MAX = -70.0, 470.0
CURVE = (90.0, 280.0, 380.0)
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
    s0, s1, r = CURVE
    if s <= s0:
        return BEAR0
    return BEAR0 + (min(s, s1) - s0) / r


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
    if t < 0:
        wf = _wall_factor(s)
        if wf > 0:
            wall = (1.2 + (CREST_Y - 1.2) * (t - WALL_T) / (-CREST_HALF - WALL_T)) if t >= WALL_T else BASE
            nat = wf * wall + (1 - wf) * max(nat, BASE)
    return nat if nat > BASE + 0.01 else None


def ground_rise(x, z, t):
    r = math.hypot(x - CENTRE[0], z - CENTRE[1])
    corridor = smooth(28.0, 70.0, abs(t))
    rise = 10.0 * smooth(250.0, 420.0, r) * corridor
    rise += 1.4 * math.sin(x / 41.0 + 0.7) * math.cos(z / 57.0) * smooth(140.0, 260.0, r) * corridor
    return rise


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
    r = math.hypot(x - CENTRE[0], z - CENTRE[1])
    return r <= R_OUT and z >= -62.0 and x >= -165.0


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


STREETS_Z = [-8.0, 36.0, 80.0, 124.0, 168.0, 212.0, 256.0, 300.0]
CROSS_X = [-40.0, 95.0, 160.0, 222.0]
HOUSE_DEPTH = 7.5
FRONT_OFF = 5.0                              # house fronts 5 m from the street centreline (3 m half carriageway + 2 m pavement)
CHURCH = dict(pos=(70.0, 235.0), yard=(40.0, 100.0, 214.0, 256.0))
TREE_KEEP = [(-6.0, 95.0, 10.5), (-20.0, 110.0, 7.0), (50.0, 95.0, 7.0), (20.8, 69.5, 5.0)]


def street_ok(x, z):
    """a point of a K09 street or house is allowed here"""
    if not in_land(x, z) or in_hole(x, z):
        return False
    s, t = ST(x, z)
    if abs(t) < 17.0:
        return False
    if t < 0 and z < 66.5:
        return False                         # the block, the roadworks, the near row and its gardens
    if 0 < t < 32.0 and s < 170.0:
        return False                         # the tree belt beyond the railway (K06), as in the image
    if x < -24.0 and z < 66.0:
        return False
    if math.hypot(x - CENTRE[0], z - CENTRE[1]) > 345.0:
        return False
    return True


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
            while x < 240.0:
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
            s, t = ST(x, z)
            b = bearing(s)
            depth.append((LANE_T[0] - 0.23 - t) / (n[0] * math.cos(b) - n[1] * math.sin(b)))
        p.update(u=u, n=n, width=L, depth=depth)
    return out


# ---------------------------------------------------------------- trees and lamps (instances)
def tree_list(houses, seed=7):
    rnd = random.Random(seed)
    T = []

    def add(model, kid, x, z, scale=1.0, yaw=None):
        T.append(dict(model=model, id=kid, x=x, z=z, yaw=rnd.uniform(0, 360) if yaw is None else yaw, scale=scale))

    add("Tree_Oak", "K02", -6.0, 95.0, 1.0, 20.0)
    add("Tree_K04", "K04", -20.0, 110.0, 1.0)
    add("Tree_K05", "K05", 50.0, 95.0, 1.0)
    add("Tree_Bare", "K03", 20.8, 69.5, 1.0, 40.0)
    # K06: trees and scrub on both banks of the railway, thickest by the near row
    for s, t, sc in ((32, -7.6, 1.0), (44, 8.5, 1.1), (51, -8.2, 0.9), (58, 9.0, 1.15), (66, -7.4, 1.05), (73, 8.2, 0.95)):
        x, z = P(s, t)
        add("Tree_Scrub", "K06", x, z, sc)
    # K06 beyond the railway: a belt of trees and scrub between the bank and the first streets
    s = 12.0
    while s < 172.0:
        x, z = P(s, rnd.uniform(17.0, 27.0))
        add(rnd.choice(("Tree_Scrub", "Tree_Scrub", "Tree_Belt", "Bush_Ivy")), "K06", x, z, rnd.uniform(0.7, 0.95))
        s += rnd.uniform(12.0, 22.0)
    s = 95.0
    while s < 400.0:
        t = rnd.choice((-1, 1)) * rnd.uniform(7.5, 10.0)
        x, z = P(s, t)
        add("Tree_Scrub" if rnd.random() < 0.6 else "Tree_Far", "K06", x, z, rnd.uniform(0.85, 1.2))
        s += rnd.uniform(14.0, 30.0)
    # ivy and bramble mounds on the banks (K10)
    s = 14.0
    while s < 120.0:
        x, z = P(s, rnd.uniform(-9.2, -5.6))
        add("Bush_Ivy", "K10", x, z, rnd.uniform(0.8, 1.3))
        s += rnd.uniform(4.0, 7.0)
    s = 10.0
    while s < 120.0:
        x, z = P(s, rnd.uniform(6.0, 12.0))
        add("Bush_Ivy", "K10", x, z, rnd.uniform(0.8, 1.2))
        s += rnd.uniform(6.0, 10.0)
    cx, cz = CHURCH["pos"]
    for dx, dz, m in ((-30, -14, "Tree_Rust"), (-26, 16, "Tree_Far"), (14, -16, "Tree_Yellow"), (-6, 18, "Tree_Far"),
                      (20, 14, "Tree_Far")):
        add(m, "K01", cx + dx, cz + dz, rnd.uniform(0.9, 1.2))
    # K09: trees in the yards and alleys between the rows
    models = ["Tree_Far"] * 5 + ["Tree_Tall"] * 3 + ["Tree_Rust", "Tree_Yellow"]
    for zs in STREETS_Z:
        za = zs + 22.0
        x = -125.0 + rnd.uniform(0, 15)
        while x < 235.0:
            z = za + rnd.uniform(-5.0, 5.0)
            r = math.hypot(x - CENTRE[0], z - CENTRE[1])
            if street_ok(x, z) and rnd.random() < (0.45 if r < 130 else (0.75 if r < 220 else 0.55)) and \
                    all(math.hypot(x - h["cx"], z - h["cz"]) > 5.0 for h in houses if abs(h["cz"] - z) < 12 and abs(h["cx"] - x) < 12):
                add(rnd.choice(models), "K09", x, z, rnd.uniform(0.8, 1.3))
            x += rnd.uniform(11.0, 22.0)
    # gardens behind the near row and the block
    for x, z, m, sc in ((15.8, 30.5, "Tree_Belt", 0.7), (16.6, 49.0, "Tree_Yellow", 0.65), (18.6, 60.5, "Tree_Belt", 0.8),
                        (7.6, 12.6, "Tree_Far", 0.55)):
        add(m, "X09", x, z, sc)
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
            add(rnd.choice(("Tree_Tall", "Tree_Yellow", "Tree_Far")), "K09", b[0] + dz / L0 * off, b[1] - dx / L0 * off,
                rnd.uniform(0.8, 1.0))
            side = -side
    for t in T:
        t["y"] = H(t["x"], t["z"]) - 0.3
    return T


def lamp_list(seed=11):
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
    for zs in (80.0, 124.0, 168.0, -8.0, 36.0):
        x = -60.0 + rnd.uniform(0, 10)
        while x < 170.0:
            sgn = 1 if (int(x) // 31) % 2 else -1
            z = zs + sgn * (CARRIAGE / 2 + 0.45)
            if street_ok(x, z) and lateral(CANAL_SIDE, x, z) > 6.0:
                L.append(dict(x=x, z=z, yaw=180.0 if sgn > 0 else 0.0))
            x += rnd.uniform(28.0, 36.0)
    for l in L:
        l["y"] = H(l["x"], l["z"]) + 0.08
    return L