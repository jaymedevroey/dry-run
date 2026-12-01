"""Batch36 west bank (replaces Batch27's flat lawn P81 and K13's hillside): uneven ground from the towpath wall back to
the town, a lane from the humpback bridge B22 west between houses to a chapel, a canal cottage, a mill inside the bend,
a terrace whose fronts look east through the trees, garden walls and hedges, and Batch35 trees of mixed species and
sizes at irregular spacing with undergrowth (placement rows naming the library models).

Level frame: x east, y up, z north, metres. Blender authoring frame (x, y, z) = level (x, z, y); buildings and ground
are authored in world position (pivot 0, 0, 0).
"""

import math
import random

import arch as A
import canal as CN
import layout as LY

BRICK, STONE, SLATE, RIDGE, TIMBER, IRON = "Brick_RedBrown", "Stone_Dressed", "Slate_Roof", "Clay_Ridge", "Timber_Painted_Dark", "Cast_Iron_Black"
SETTS, GRASS, GRAVEL, RENDER = "Setts_Gravel", "Grass_Bank", "Gravel_Towpath", "Render_Buff"

LANE_Z = (50.3, 54.7)
LANE_X = (-69.0, -31.0)
TOW = -1.5


def smooth(e0, e1, v):
    t = min(1.0, max(0.0, (v - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def n01(x, z, a, b, c, d, p=0.0):
    return 0.5 + 0.5 * math.sin(x * a + z * b + 0.7 + p) * math.sin(z * c - x * d + 1.9 + p)


def lane_h(x):
    return 0.3 + 0.012 * max(0.0, -31.0 - x)


def bank_top(z=None):
    """top of the towpath's retaining wall: 0.6 m above the towpath, along the west arm and round the bend"""
    return -0.9


def run_uv(x, z):
    """(u along the run past the bend, v towards the inside of the bend) from the run's start on its centreline"""
    th = math.radians(LY.CURVE_END)
    rm = (LY.CURVE_R[0] + LY.CURVE_R[1]) / 2
    sx, sz = LY.CURVE_C[0] + rm * math.cos(th), LY.CURVE_C[1] + rm * math.sin(th)
    ux, uz = -math.sin(th), math.cos(th)
    return (x - sx) * ux + (z - sz) * uz, (x - sx) * -uz + (z - sz) * ux


# Second walk (01-12): bumps of about a metre vanished under the overcast light and the bank read flat from the quay.
# The bank opposite the quay now has form at the scale the eye reads from 15 to 40 m: from the towpath wall it slopes up
# to a ridge about 2 m over the towpath wall's top, rises again in mounds under the tree groups, and the gravel path
# runs in a dip cut through the ridge, about 1 m deep (geometry only; the ground's material is unchanged).
MOUNDS = [(-41.0, 25.5, 4.5, 1.3), (-49.5, 21.0, 6.5, 1.8), (-45.0, 13.5, 4.5, 1.0), (-31.5, 40.0, 3.5, 0.5),
          (-33.5, 18.0, 3.0, 0.5)]
FORM_KEEP_OUT = [(-45.0, -35.6, 41.9, 49.9), (-56.0, -46.6, 41.9, 49.9), (-67.5, -58.5, 5.5, 37.7)]


def path_dist(x, z):
    best = 99.0
    for a, b in zip(PATH, PATH[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dz * dz
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / L2))
        best = min(best, math.hypot(x - a[0] - dx * t, z - a[1] - dz * t))
    return best


def form(x, z):
    """the bank's landform opposite the quay (metres over the old ground): ridge, mounds under the trees, the path's dip"""
    zone = smooth(10.5, 15.0, z) * (1.0 - smooth(46.0, 50.0, z)) * smooth(-27.0, -28.0, x)
    if zone <= 0.0:
        return 0.0
    for a, b, c, d in FORM_KEEP_OUT:
        dx = max(a - x, 0.0, x - b)
        dz = max(c - z, 0.0, z - d)
        zone *= smooth(0.5, 3.5, math.hypot(dx, dz))
    ridge = 1.5 * smooth(-27.0, -31.5, x) * (1.0 - smooth(-34.0, -44.0, x))
    mounds = sum(h * math.exp(-((x - mx) ** 2 + (z - mz) ** 2) / (r * r)) for mx, mz, r, h in MOUNDS)
    dip = 1.1 * (1.0 - smooth(0.8, 3.2, path_dist(x, z)))
    return zone * (ridge + mounds - dip)


def outer_bank(x, z):
    """(distance from the outer water's edge, softness 0..1) for a point outside the bend or the run, else None"""
    r_in, r_out = LY.CURVE_R
    half = (r_out - r_in) / 2
    r, th = LY.curve_polar(x, z)
    u, v = run_uv(x, z)
    if z < 55.0:
        return None
    if -1.0 <= u <= LY.RUN_LEN + 1.0 and v < -half:
        return -v - half, CN.soft(LY.CURVE_END)
    if -2.0 <= th <= LY.CURVE_END and r > r_out:
        return r - r_out, CN.soft(max(0.0, th))
    return None


def sink(x, z):
    """the ground's grid lies this far under the soft bank's grass rings (canal.py), so the coarse grid never pokes
    through them"""
    ob = outer_bank(x, z)
    if ob is None:
        return 0.0
    d, s = ob
    return 0.3 * s * (1.0 - smooth(CN.BANK_RISE + 0.2, CN.BANK_RISE + 1.0, d))


def ground(x, z):
    """the west bank's ground mesh: the surface, under the soft bank's grass by sink"""
    return surface(x, z) - sink(x, z)


def surface(x, z):
    """the west bank surface"""
    r_in, r_out = LY.CURVE_R
    r_wall = r_in - 3.0
    half = (r_out - r_in) / 2
    # under the canal, its towpath and walls (the grid's edge cells dive under them)
    if LY.in_curve(x, z, 3.0, 0.0) or LY.in_run(x, z, 3.0, 0.0):
        return -2.4
    base = 0.3 + 0.2 * smooth(56.0, 64.0, z)
    lump = 1.6 * (n01(x, z, 0.11, 0.07, 0.09, 0.05) - 0.5) + 0.6 * (n01(x, z, 0.31, 0.23, 0.27, 0.19, 1.3) - 0.5)
    lump += 0.9 * smooth(-45.0, -60.0, x) * (n01(x, z, 0.05, 0.03, 0.04, 0.02, 2.1) - 0.3)
    inner = base + lump * smooth(-30.0, -36.0, x) + form(x, z)
    # the lane and its verges
    if -31.0 > x > LANE_X[0] - 6.0:
        k = 1.0 - smooth(2.4, 4.5, abs(z - 52.5))
        inner = inner + (lane_h(x) - inner) * k
    r, th = LY.curve_polar(x, z)
    u, v = run_uv(x, z)
    ob = outer_bank(x, z)
    if ob is not None:
        # the outer bank of the bend: at the coping's (or the soft bank's toe's) height by the water, the town's ground
        # further back, a little higher where the bank is soft so that its slope reads from the quay
        d, s = ob
        top = CN.outer_edge(max(0.0, min(LY.CURVE_END, th)))
        town = inner + 0.8 * s
        h = top + (town - top) * smooth(0.5 + 0.5 * (1.0 - s), CN.BANK_RISE + 0.5 - 0.5 * (1.0 - s), d)
    else:
        # the inner bank, down to the towpath's retaining wall (x -27 along the arm, r 50.6 round the bend)
        d = -27.0 - x if z < LY.CURVE_C[1] else 99.0
        if z >= 55.0 and -2.0 <= th <= LY.CURVE_END + 0.5:
            d = min(d, r_wall - r) if z >= LY.CURVE_C[1] else d
        if -1.0 <= u <= LY.RUN_LEN + 1.0 and v > half:
            d = min(d, v - (half + 3.0))
        h = bank_top() + (inner - bank_top()) * smooth(0.0, 3.5 + 1.5 * smooth(10.5, 15.0, z) * (1.0 - smooth(46.0, 50.0, z)), d)
    # edges: Batch28's ground east of x -11.2 and north of z 128, the skirt west of x -80 and south of z 0
    h = h + (-0.2 - h) * smooth(-14.2, -11.2, x) * smooth(56.0, 62.0, z)
    h = h + (LY.BASE_FAR - h) * smooth(-72.0, -80.0, x)
    h = h + (-0.2 - h) * smooth(130.0, 140.0, z)
    if x < -38.0:
        h = h + (LY.BASE_FAR - h) * smooth(8.0, 0.0, z)
    return h


def in_b21(x, z):
    return -38.3 <= x <= -26.3 and z <= 12.3


def wanted(x, z):
    if z < 0.0 or z > 140.0 or x < LY.WEST_EDGE or x > -11.2:
        return False
    if z < LY.CURVE_C[1] and x > -27.0:
        return False
    if in_b21(x, z):
        return False
    return not (LY.in_curve(x, z, 3.0, 0.0) or LY.in_run(x, z, 3.0, 0.0))


def lines(lo, hi, step, required):
    v = []
    p = lo
    while p < hi - 1e-6:
        v.append(round(p, 3))
        p += step
    v.append(hi)
    for r in required:
        v = [a for a in v if abs(a - r) > step * 0.3] + [r]
    return sorted(set(v))


def ground_mesh(m):
    xs = lines(LY.WEST_EDGE, -11.2, 2.5, (-38.3, -27.0, -28.2, -29.4, -30.5, -31.0, -33.8))
    zs = lines(0.0, 140.0, 2.5, (12.3, 50.3, 54.7, 58.0, LY.CURVE_C[1]))
    verts = {}
    n = 0
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if not wanted(cx, cz):
                continue
            vs = []
            for key in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                if key not in verts:
                    x, z = xs[key[0]], zs[key[1]]
                    verts[key] = m._vert((x, z, ground(x, z)), True)
                vs.append(verts[key])
            f = m.bm.faces.new(vs)
            mud = n01(cx, cz, 0.21, 0.13, 0.17, 0.29) > 0.86 and cx < -29.0
            f.material_index = m.slot("Ground_Earth" if mud else "Grass_Wet")
            n += 1
    return n


# ---------------------------------------------------------------- walls, lane, fences

def bank_wall(m):
    """the towpath's retaining wall: brick, stone coping, from the warehouse B21 to the bend (canal.py goes on)"""
    z = 12.3
    step = 2.0
    while z < LY.CURVE_C[1] - 1e-6:
        z1 = min(LY.CURVE_C[1], z + step)
        if not (50.0 <= z <= 55.0 and z1 <= 55.0):
            CN.wall(m, (-27.0, z), (-27.0, z1), -1.8, None, BRICK, t=-0.5, ya=bank_top(z), yb=bank_top(z1))
            m.box((-27.08, z, min(bank_top(z), bank_top(z1)) - 0.02), (-26.42, z1, max(bank_top(z), bank_top(z1)) + 0.08), STONE)
        z = z1


def lane(m):
    """setts from the bridge's west end to the chapel, kerbs, low brick walls with gaps for the gates"""
    x = LANE_X[1]
    while x > LANE_X[0] + 1e-6:
        x1 = max(LANE_X[0], x - 2.5)
        pts = [(x1, lane_h(x1) + 0.05, LANE_Z[0]), (x, lane_h(x) + 0.05, LANE_Z[0]), (x, lane_h(x) + 0.05, LANE_Z[1]),
               (x1, lane_h(x1) + 0.05, LANE_Z[1])]
        CN.poly(m, pts, SETTS)
        x = x1
    # forecourt of the chapel
    CN.poly(m, [(LANE_X[0] - 1.0, lane_h(LANE_X[0]) + 0.05, 48.5), (LANE_X[0], lane_h(LANE_X[0]) + 0.05, 48.5),
                (LANE_X[0], lane_h(LANE_X[0]) + 0.05, 56.5), (LANE_X[0] - 1.0, lane_h(LANE_X[0]) + 0.05, 56.5)], SETTS)
    gates = (-40.5, -45.5, -50.5, -55.5, -46.0, -54.0, -41.0)
    for zw, side in ((LANE_Z[0] - 0.35, -1), (LANE_Z[1] + 0.05, 1)):
        x = -33.0
        while x > LANE_X[0] + 0.5:
            x1 = x - 2.0
            gap = any(x1 - 0.2 < g < x + 0.2 for g in (gates[:4] if side > 0 else gates[4:]))
            if not gap:
                y0 = min(lane_h(x), lane_h(x1)) - 0.3
                m.box((x1, zw, y0), (x, zw + 0.3, lane_h(x) + 0.95), BRICK)
                m.box((x1, zw - 0.04, lane_h(x) + 0.95), (x, zw + 0.34, lane_h(x) + 1.05), STONE)
            x = x1


# two lamp columns on the lane (cast iron, lit lantern): a model of their own, placed at their feet, so that the import
# gives each its light at the lantern (L1ArtImport LampLights; walk 2: they glowed at night and lit nothing)
LANE_LAMPS = [(-37.0, LANE_Z[1] + 0.6), (-58.0, LANE_Z[0] - 0.6)]


def lane_lamp(m):
    """one lamp column, its foot at the origin (the lane's surface); lantern 3.6 to 4.1 m up"""
    m.cyl((0.0, 0.0, -0.2), (0.0, 0.0, 3.6), 0.07, IRON, segs=8)
    m.cyl((0.0, 0.0, -0.2), (0.0, 0.0, 0.6), 0.13, IRON, segs=8)
    m.box((-0.2, -0.2, 3.6), (0.2, 0.2, 4.1), "Emit_Lamp_Warm")
    m.box((-0.25, -0.25, 4.1), (0.25, 0.25, 4.2), IRON)


def lane_lamp_rows():
    return [((lx, lane_h(lx), lz), 0.0, 1.0) for lx, lz in LANE_LAMPS]


PATH = [(-28.6, 13.0), (-31.0, 18.5), (-34.5, 24.0), (-35.0, 30.0), (-33.2, 36.0), (-35.0, 42.0), (-37.5, 49.9)]


def footpath(m, rnd):
    """a gravel path across the green from the warehouse to the lane, two benches by it, bramble in the rough"""
    pts = []
    for a, b in zip(PATH, PATH[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(L / 1.5))
        for i in range(n):
            pts.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    pts.append(PATH[-1])
    half = 0.8
    prev = None
    for i, p in enumerate(pts):
        q = pts[min(i + 1, len(pts) - 1)] if i + 1 < len(pts) else p
        o = pts[max(i - 1, 0)]
        dx, dz = q[0] - o[0], q[1] - o[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L * half, dx / L * half
        l = (p[0] + nx, p[1] + nz)
        r = (p[0] - nx, p[1] - nz)
        cur = (l, r)
        if prev is not None:
            (pl, pr), (cl, cr) = prev, cur
            CN.poly(m, [(pl[0], ground(*pl) + 0.04, pl[1]), (pr[0], ground(*pr) + 0.04, pr[1]),
                        (cr[0], ground(*cr) + 0.04, cr[1]), (cl[0], ground(*cl) + 0.04, cl[1])], GRAVEL)
        prev = cur
    for (x, z, yaw) in ((-32.6, 21.0, 30.0), (-35.6, 33.0, 95.0)):
        g = ground(x, z)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        m.push(A.frame((x, z, g), (c, -s, 0.0), (s, c, 0.0), (0.0, 0.0, 1.0)))
        m.box((-0.8, -0.2, 0.42), (0.8, 0.2, 0.47), "Timber_Hardwood")
        m.box((-0.8, 0.18, 0.5), (0.8, 0.23, 0.85), "Timber_Hardwood")
        for u in (-0.65, 0.65):
            m.box((u - 0.04, -0.2, -0.1), (u + 0.04, 0.22, 0.45), IRON)
            m.box((u - 0.04, 0.18, 0.45), (u + 0.04, 0.24, 0.86), IRON)
        m.pop()
    # bramble and rough grass mounds in loose drifts, not in a line
    drifts = [(-30.2, 26.0, 2.5), (-29.6, 40.5, 2.0), (-39.0, 17.0, 3.0), (-44.0, 29.0, 2.5), (-30.0, 47.0, 1.5),
              (-52.0, 14.0, 3.0), (-41.5, 45.5, 1.5), (-33.0, 60.0, 1.5), (-52.0, 70.5, 2.5)]
    for i, (dx0, dz0, sp) in enumerate(drifts):
        for k in range(rnd.randint(3, 6)):
            x, z = dx0 + rnd.gauss(0, sp), dz0 + rnd.gauss(0, sp * 0.8)
            if not clear_of(x, z, 0.3) and not (x < -27.6 and z < 62.0 and not near_path(x, z)):
                continue
            if near_path(x, z):
                continue
            r = rnd.uniform(0.6, 1.2)
            A.blob(m, (x, z, ground(x, z) + r * 0.25), r, "Bramble_Carpet" if rnd.random() < 0.6 else "Ivy_Carpet",
                   i * 10 + k, squash=0.55, sub=1, rough=0.35)


def near_path(x, z, d=1.4):
    for a, b in zip(PATH, PATH[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dz * dz
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / L2))
        if math.hypot(x - a[0] - dx * t, z - a[1] - dz * t) < d:
            return True
    return False


def garden_walls(m):
    """brick walls round the cottages' back gardens and a field wall west of the trees"""
    runs = [((-35.5, 34.0), (-35.5, 49.9)), ((-35.5, 34.0), (-56.5, 34.0)), ((-56.5, 34.0), (-56.5, 49.9)),
            ((-46.2, 34.0), (-46.2, 42.4))]
    for a, b in runs:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(L / 2.5))
        for i in range(k):
            p = (a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k)
            q = (a[0] + (b[0] - a[0]) * (i + 1) / k, a[1] + (b[1] - a[1]) * (i + 1) / k)
            g = min(ground(*p), ground(*q))
            CN.wall(m, p, q, g - 0.4, None, BRICK, t=0.25, ya=g + 1.7, yb=g + 1.7, top_slot=STONE)
    # a post-and-rail fence along the field west of the tree belt (x -57)
    z = 0.5
    while z < 30.0:
        g = ground(-57.0, z)
        m.box((-57.06, z - 0.06, g - 0.3), (-56.94, z + 0.06, g + 1.2), "Timber_Hardwood")
        if z + 2.4 < 30.0:
            g1 = ground(-57.0, z + 2.4)
            for hgt in (0.55, 1.05):
                m.box((-57.1, z, min(g, g1) + hgt - 0.05), (-57.02, z + 2.4, max(g, g1) + hgt + 0.05), "Timber_Hardwood")
        z += 2.4


# ---------------------------------------------------------------- buildings

def opens(L, storeys, base, step=2.6, door_at=(), lit=(), win_w=1.0, sill=0.9, head=2.25, first=None):
    """window bays along a wall of length L: storey heights 2.8 m from base"""
    n = max(1, int((L - 0.8) / step))
    us = [L * (i + 0.5) / n for i in range(n)]
    out = []
    for i, u in enumerate(us):
        for f in range(storeys):
            v0 = base + sill + f * 2.8
            if f == 0 and i in door_at:
                out.append(dict(u=u, w=1.0, v0=base + 0.05, v1=base + 2.15, rise=0.12, kind="door"))
            else:
                out.append(dict(u=u, w=win_w, v0=v0, v1=base + head + f * 2.8, rise=0.1, kind="win", lit=(i, f) in lit))
    return out


def building(m, x0, x1, z0, z1, eaves, ridge, along_x, front, storeys, rnd, doors=(0,), lit_p=0.2, chimneys=2,
             base=None, wall_opens=None):
    """a two-pitch house or terrace on its footprint: walls with openings (A.facade), roof slabs, chimneys.
    front: 'S', 'N', 'E' or 'W' (the side with the doors); eaves, ridge above the base"""
    if base is None:
        base = min(ground(x, z) for x in (x0, x1) for z in (z0, z1)) - 0.05
    sides = {"S": ((x0, z0), (0, -1), x1 - x0), "E": ((x1, z0), (1, 0), z1 - z0),
             "N": ((x1, z1), (0, 1), x1 - x0), "W": ((x0, z1), (-1, 0), z1 - z0)}
    gables = ("E", "W") if along_x else ("N", "S")
    e, r = base + eaves, base + ridge
    foot = base - 0.6
    for key, (o, n, L) in sides.items():
        if key in gables:
            outline = [(0.0, foot), (L, foot), (L, e), (L / 2, r - 0.12), (0.0, e)]
        else:
            outline = [(0.0, foot), (L, foot), (L, e), (0.0, e)]
        lit = {(i, f) for i in range(12) for f in range(storeys) if rnd.random() < lit_p}
        if wall_opens is not None and key in wall_opens:
            op = wall_opens[key]
        elif key == front:
            op = opens(L, storeys, base, door_at=doors, lit=lit)
        elif key in gables:
            op = opens(L, storeys, base, step=max(3.0, L / 2.0), lit=lit) if L > 4.0 and storeys > 1 else []
        else:
            op = opens(L, storeys, base, step=3.2, lit=lit)
        A.facade(m, o, n, outline, op, depth=0.24)
    o = 0.3
    if along_x:
        zm = (z0 + z1) / 2
        k = (r - e) / (zm - z0)
        A.slab(m, [(x0 - o, z0 - o, e - k * o), (x1 + o, z0 - o, e - k * o), (x1 + o, zm, r), (x0 - o, zm, r)], 0.16, SLATE)
        A.slab(m, [(x1 + o, z1 + o, e - k * o), (x0 - o, z1 + o, e - k * o), (x0 - o, zm, r), (x1 + o, zm, r)], 0.16, SLATE)
        m.bar((x0 - o, zm, r + 0.02), (x1 + o, zm, r + 0.02), 0.28, 0.15, RIDGE)
        for i in range(chimneys):
            cx = x0 + 0.5 + (x1 - x0 - 1.0) * (i / max(1, chimneys - 1)) if chimneys > 1 else (x0 + x1) / 2
            A.chimney(m, cx, zm, 0.7, 1.1, r - 1.0, r + 1.3, 2)
    else:
        xm = (x0 + x1) / 2
        k = (r - e) / (xm - x0)
        A.slab(m, [(x0 - o, z1 + o, e - k * o), (x0 - o, z0 - o, e - k * o), (xm, z0 - o, r), (xm, z1 + o, r)], 0.16, SLATE)
        A.slab(m, [(x1 + o, z0 - o, e - k * o), (x1 + o, z1 + o, e - k * o), (xm, z1 + o, r), (xm, z0 - o, r)], 0.16, SLATE)
        m.bar((xm, z0 - o, r + 0.02), (xm, z1 + o, r + 0.02), 0.28, 0.15, RIDGE)
        for i in range(chimneys):
            cz = z0 + 0.5 + (z1 - z0 - 1.0) * (i / max(1, chimneys - 1)) if chimneys > 1 else (z0 + z1) / 2
            A.chimney(m, xm, cz, 1.1, 0.7, r - 1.0, r + 1.3, 2)
    return base


def buildings(models, rnd):
    """models: dict name -> Model"""
    lit = {}
    # the lane row: four two-storey houses north of the lane, fronts on the lane behind small front gardens
    m = models["LaneRow"]
    for i in range(4):
        xa = -58.0 + i * 5.0
        building(m, xa, xa + 5.0, 56.6, 63.6, 5.5, 8.1, True, "S", 2, rnd, doors=(0,), chimneys=1)
    # the canal cottage on the inside of the bend, its front to the towpath
    building(models["CanalCottage"], -37.0, -31.2, 64.2, 70.4, 4.6, 6.9, False, "E", 2, rnd, doors=(1,), chimneys=1, lit_p=0.35)
    # two pairs of cottages south of the lane, fronts on the lane
    for xa in (-44.5, -55.5):
        building(models["LaneCottages"], xa, xa + 8.4, 42.4, 48.4, 4.8, 7.3, True, "N", 2, rnd, doors=(0, 2), chimneys=1)
    # the chapel at the lane's end: gable to the lane with a door, tall windows down its sides, a bellcote
    m = models["Chapel"]
    cx0, cx1, cz0, cz1 = -78.0, -68.6, 47.4, 57.6
    b = min(ground(x, z) for x in (cx0, cx1) for z in (cz0, cz1)) - 0.05
    tall = lambda L, lit_any: [dict(u=L * (i + 0.5) / 3, w=1.2, v0=b + 1.2, v1=b + 4.6, rise=0.5, kind="win",
                                    lit=lit_any and i == 1) for i in range(3)]
    building(m, cx0, cx1, cz0, cz1, 6.4, 10.6, True, "E", 1, rnd, chimneys=0, base=b,
             wall_opens={"E": [dict(u=5.1, w=1.5, v0=b + 0.05, v1=b + 2.8, rise=0.6, kind="door"),
                               dict(u=5.1, w=1.4, v0=b + 3.6, v1=b + 6.6, rise=0.7, kind="win", lit=True)],
                         "N": tall(cx1 - cx0, True), "S": tall(cx1 - cx0, False), "W": []})
    m.box((cx1 - 0.6, 52.1, b + 9.9), (cx1 - 0.0, 53.1, b + 11.9), STONE)
    A.slab(m, [(cx1 - 0.75, 51.95, b + 11.9), (cx1 + 0.15, 51.95, b + 11.9), (cx1 + 0.15, 52.6, b + 12.5), (cx1 - 0.75, 52.6, b + 12.5)], 0.1, SLATE)
    A.slab(m, [(cx1 + 0.15, 53.25, b + 11.9), (cx1 - 0.75, 53.25, b + 11.9), (cx1 - 0.75, 52.6, b + 12.5), (cx1 + 0.15, 52.6, b + 12.5)], 0.1, SLATE)
    # the mill on the inside of the bend: four storeys, long rows of windows, a tall square chimney
    m = models["Mill"]
    mb = building(m, -54.0, -38.0, 76.0, 92.0, 12.4, 15.6, False, "E", 4, rnd, doors=(2,), chimneys=0, lit_p=0.08)
    m.box((-57.5, 86.0, mb - 0.5), (-54.6, 88.9, mb + 27.0), BRICK)
    m.box((-57.75, 85.75, mb + 27.0), (-54.35, 89.15, mb + 27.6), STONE)
    m.box((-57.6, 85.9, mb + 6.0), (-54.5, 89.0, mb + 6.35), STONE)
    # the wharf warehouse on the outside of the bend, its loading doors to the water
    # (second walk: moved 7 m north, off the soft bank's slope, to stand on its top)
    building(models["Wharf"], -23.5, -11.5, 117.0, 126.0, 8.4, 11.0, False, "W", 3, rnd, doors=(0, 2), chimneys=1, lit_p=0.1)
    # the terrace west of the trees, its fronts looking east over the bank
    m = models["BackRow"]
    for i in range(6):
        za = 6.0 + i * 5.2
        building(m, -67.0, -59.0, za, za + 5.2, 5.6, 8.3, False, "E", 2, rnd, doors=(0,), chimneys=1)
    return lit


# ---------------------------------------------------------------- planting (Batch35 library rows)

BIG = ["Autumn_Medium_A", "Autumn_Medium_B", "Autumn_Medium_C", "Autumn_Medium_A", "Autumn_Medium_B",
       "RowTree_Tall_A", "RowTree_Tall_C", "Oak_Large_Autumn", "Bare_Large_A", "Bare_Large_B"]
SMALL = ["Garden_Small_A", "Garden_Small_B"]
SHRUB = ["Shrub_A", "Shrub_B", "Shrub_C", "Shrub_C"]
NEAR_M = 58.0


def clear_of(x, z, r):
    """no tree here: buildings, lane, gardens' houses, the canal and its sides, the towpath wall"""
    boxes = [(-58.5, -37.5, 55.6, 64.1), (-37.5, -30.7, 63.7, 70.9), (-45.0, -35.6, 41.9, 49.9), (-56.0, -46.6, 41.9, 49.9),
             (-78.5, -68.0, 46.9, 58.1), (-54.5, -37.5, 75.5, 92.5), (-58.0, -54.0, 85.5, 89.5), (-24.0, -11.0, 116.5, 126.5),
             (-67.5, -58.5, 5.5, 37.7), (LANE_X[0] - 1.0, LANE_X[1], LANE_Z[0] - 0.5, LANE_Z[1] + 0.5),
             (-38.5, -26.0, -1.0, 12.5)]
    for a, b, c, d in boxes:
        if a - r < x < b + r and c - r < z < d + r:
            return False
    if x > -29.0 - r * 0.3 and z < LY.CURVE_C[1]:
        return False
    if near_path(x, z, 1.2 + r * 0.5):
        return False
    if LY.in_curve(x, z, 3.0 + r * 0.6, 0.5 + r * 0.6) or LY.in_run(x, z, 3.0 + r * 0.6, 0.5 + r * 0.6) or LY.in_canal(x, z):
        return False
    return LY.WEST_EDGE + 2.0 < x < -11.5 and 1.0 < z < 139.0


def plant(rnd):
    """rows (model, (x, y, z), yaw, scale): big trees in groups with clearings, small garden trees, shrubs, hedges"""
    rows = []
    trees = []

    def add_tree(name, x, z, s):
        far = math.hypot(x - 3.0, z - 3.0) > NEAR_M
        rows.append(("SM_L1_Trees_" + name + ("_Far" if far else ""), (x, ground(x, z), z), rnd.uniform(0, 360), s))
        trees.append((x, z))

    # groups on the bank: centres, spread, count
    groups = [(-30.6, 27.5, 1.2, 1), (-30.9, 43.0, 1.2, 1), (-30.4, 21.0, 1.0, 1),
              (-33.0, 17.0, 3.0, 2), (-37.5, 26.5, 4.5, 3), (-31.5, 36.0, 2.5, 1), (-41.0, 38.5, 3.5, 2),
              (-50.0, 22.0, 5.0, 3), (-34.0, 46.5, 2.0, 1), (-47.0, 12.5, 4.0, 2), (-29.5, 58.5, 1.5, 1),
              (-58.0, 66.0, 3.0, 2), (-64.0, 84.0, 5.0, 3), (-20.0, 95.0, 2.5, 2), (-55.0, 96.0, 3.0, 2),
              (-14.5, 100.5, 2.0, 2), (-30.0, 128.0, 3.0, 2), (-34.0, 118.0, 3.0, 2),
              (-62.0, 100.0, 4.0, 2), (-8.5, 121.0, 3.0, 2), (-55.0, 124.0, 5.0, 3), (-73.0, 66.0, 4.0, 2),
              (-74.0, 30.0, 5.0, 3), (-70.0, 4.0, 4.0, 2)]
    for gx, gz, spread, k in groups:
        placed = 0
        for _ in range(40):
            if placed >= k:
                break
            x, z = gx + rnd.gauss(0, spread), gz + rnd.gauss(0, spread)
            if not clear_of(x, z, 2.0) or any(math.hypot(x - a, z - b) < 5.5 for a, b in trees):
                continue
            add_tree(rnd.choice(BIG), x, z, rnd.uniform(0.72, 1.12))
            placed += 1
    # garden trees behind the cottages and the lane row, by the chapel and the back row
    for gx, gz in ((-40.0, 37.5), (-52.0, 38.0), (-49.0, 66.0), (-43.0, 67.5), (-72.0, 45.0), (-63.0, 41.0),
                   (-70.5, 12.0), (-70.0, 23.0), (-31.0, 73.0), (-58.0, 109.5)):
        x, z = gx + rnd.uniform(-1, 1), gz + rnd.uniform(-1, 1)
        if clear_of(x, z, 1.0) and all(math.hypot(x - a, z - b) > 3.5 for a, b in trees):
            add_tree(rnd.choice(SMALL), x, z, rnd.uniform(0.8, 1.2))
    # undergrowth: shrubs in loose drifts under and between the trees, a few along the bank wall
    for _ in range(60):
        if rnd.random() < 0.18:
            x, z = rnd.uniform(-31.5, -28.0), rnd.uniform(13.0, 49.0)
        else:
            a, b = rnd.choice(trees)
            x, z = a + rnd.gauss(0, 3.0), b + rnd.gauss(0, 3.0)
        if near_path(x, z) or (not clear_of(x, z, 0.4) and not (-31.6 < x < -27.9 and z < 49.5)):
            continue
        name = rnd.choice(SHRUB)
        far = math.hypot(x - 3.0, z - 3.0) > NEAR_M
        rows.append(("SM_L1_Trees_" + name + ("_Far" if far else ""), (x, ground(x, z), z), rnd.uniform(0, 360), rnd.uniform(0.8, 1.35)))
    # hedges: along the lane's south verge west of the cottages, along the field fence, round the canal cottage garden
    hedges = [((-58.0, 49.4), (-66.0, 49.4)), ((-57.8, 1.0), (-57.8, 29.0)), ((-37.6, 71.4), (-32.0, 71.4)),
              ((-35.5, 33.4), (-56.5, 33.4))]
    for a, b in hedges:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(round(L / 3.5)))
        yaw = -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        for i in range(k):
            t = (i + 0.5) / k
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            far = math.hypot(x - 3.0, z - 3.0) > NEAR_M
            rows.append(("SM_L1_Trees_Hedge_Section" + ("_Far" if far else ""), (x, ground(x, z), z), yaw + rnd.uniform(-4, 4),
                         rnd.uniform(0.85, 1.1)))
    return rows