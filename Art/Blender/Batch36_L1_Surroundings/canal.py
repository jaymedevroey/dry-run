"""Batch36 canal beyond the bridge (G21, O64): the canal does not end. North of the humpback bridge B22 the canal runs
on at full width and bends west on a 60 m radius, so from the quay the water is seen to turn left behind the trees,
the lock cottage and the mill; a cast-iron footbridge crosses it in the bend; out of sight beyond the bend it passes
under a road. The towpath runs on round the inside of the bend. The quay railing runs on along the near quay to the
bridge and along the outer quay of the bend (rows of Batch21's railing models).

Level frame: x east, y up, z north, metres. Blender authoring frame (x, y, z) = level (x, z, y); everything is
authored in world position. Water -2.2, towpath -1.5 (as G19), outer quay coping from 0 at the bridge to 0.6.

A first version carried a broad lock just past the bridge: through the bridge's arch its narrowing read as a wall
across the canal, the very thing the walk complained of, so the lock was dropped for the bend.

Second walk (01-12): from the quay, the pavements and the roadworks the line through the arch crosses the bend and lands
on its outer bank about 95 m off, and a vertical quay wall there filled the opening above the water: at eye level the
canal still ended on a wall. Past the bridge's own quay (SOFT_TH) the outer bank is now a soft bank, a low stone toe
0.35 m over the water and a grass slope up to the town (westbank.surface), with the narrowboat moored against it and the
footbridge in front of it, both on the sight lines through the arch.
"""

import math

from mathutils import Vector

import arch as A
import layout as LY

LOW, TOW = -2.2, -1.5
BED = -2.6
C = LY.CURVE_C
R_IN, R_OUT = LY.CURVE_R             # water from 53.6 to 66.4 (12.8 m, as the west arm)
R_TOW, R_WALL = R_IN - 2.5, R_IN - 3.0
TH_END = LY.CURVE_END                # degrees from east towards north
RUN = LY.RUN_LEN
FOOT_TH = 30.0                       # in front of the moored boat, on the sight lines through the bridge's arch
SOFT_TH = (16.0, 26.0)               # the outer quay wall turns into a soft bank between these angles
TOE = -1.85                          # top of the soft bank's stone toe (0.35 m over the water)
BANK_RISE = 9.0                      # radial run of the soft bank's slope from the toe to the town's ground
BOAT_TH = 42.0                       # the narrowboat moored on the soft bank

QUAY, STONE, GRAVEL, GRASS = "Stone_Quay", "Stone_Dressed", "Gravel_Towpath", "Grass_Bank"
WATER, IRON, BRICK = "Water_Canal", "Cast_Iron_Black", "Brick_RedBrown"


def P(r, th):
    """level (x, z) on the bend's circle"""
    return C[0] + r * math.cos(math.radians(th)), C[1] + r * math.sin(math.radians(th))


def th_at_z(r, z):
    return math.degrees(math.asin((z - C[1]) / r))


def outer_top(th):
    """the outer quay's coping: level with the street at the bridge, rising to the town's ground"""
    return 0.0 + 0.6 * max(0.0, min(1.0, (th - 6.0) / 14.0))


def soft(th):
    """0 where the outer bank is a quay wall, 1 where it is a soft bank (smooth between SOFT_TH)"""
    t = max(0.0, min(1.0, (th - SOFT_TH[0]) / (SOFT_TH[1] - SOFT_TH[0])))
    return t * t * (3 - 2 * t)


def outer_edge(th):
    """top of the outer edge: the quay's coping, going down to the soft bank's toe"""
    return outer_top(th) + (TOE - outer_top(th)) * soft(th)


def poly(m, pts, slot, up=True):
    """a face on level points (x, y, z); flipped to face up (or down)"""
    f = m.bm.faces.new([m._vert((p[0], p[2], p[1]), True) for p in pts])
    f.material_index = m.slot(slot)
    f.normal_update()
    if (f.normal.z < 0) == up:
        f.normal_flip()
    return f


def wall(m, a, b, y0, y1, slot, t=0.3, top_slot=None, ya=None, yb=None):
    """a wall from plan point a to b (level x, z), t thick to the left of a->b; top heights ya, yb (default y1)"""
    ya = y1 if ya is None else ya
    yb = y1 if yb is None else yb
    if t < 0:
        a, b, ya, yb, t = b, a, yb, ya, -t
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    nx, nz = -dz / L * t, dx / L * t
    pa, pb, qa, qb = (a[0], a[1]), (b[0], b[1]), (a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz)
    V = lambda p, y: m._vert((p[0], p[1], y), True)
    s, ts = m.slot(slot), m.slot(top_slot or slot)
    b0, b1, b2, b3 = V(pa, y0), V(pb, y0), V(qb, y0), V(qa, y0)
    t0, t1, t2, t3 = V(pa, ya), V(pb, yb), V(qb, yb), V(qa, ya)
    for q in ((b0, b1, t1, t0), (b2, b3, t3, t2), (b1, b2, t2, t1), (b3, b0, t0, t3)):
        m.bm.faces.new(q).material_index = s
    f = m.bm.faces.new((t0, t1, t2, t3))
    f.material_index = ts
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    m.parts += 1


def coping(m, a, b, y, slot=STONE, w=0.42, h=0.1, over=0.06):
    """a coping strip along a -> b, w wide to the left, overhanging to the right (the water) by `over`"""
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    wall(m, (a[0] + uz * over, a[1] - ux * over), (b[0] + uz * over, b[1] - ux * over), y, y + h, slot, t=w + over)


def run_frame():
    """the straight run past the bend: start point on the centreline, its direction"""
    th = math.radians(TH_END)
    return P((R_IN + R_OUT) / 2, TH_END), (-math.sin(th), math.cos(th))


def canal(m, ground):
    """water, walls, copings, towpath and the grass strips that lap the west ground's grid edge"""
    n = 40
    cz = C[1]
    ti0 = to0 = tw0 = 0.0
    # the lead-in: straight on at full width from Batch21's water (z 58) to the bend
    poly(m, [(-24.0, LOW, 58.0), (-11.2, LOW, 58.0), (-11.2, LOW, cz), (-24.0, LOW, cz)], WATER)
    wall(m, (-24.0, 57.7), (-24.0, cz), BED, TOW + 0.06, QUAY, t=0.3)
    poly(m, [(-26.5, TOW, 58.0), (-24.3, TOW, 58.0), (-24.3, TOW, cz), (-26.5, TOW, cz)], GRAVEL)
    inner = [P(R_IN, ti0 + (TH_END - ti0) * k / n) for k in range(n + 1)]
    outer = [P(R_OUT, to0 + (TH_END - to0) * k / n) for k in range(n + 1)]
    tow = [P(R_TOW, tw0 + (TH_END - tw0) * k / n) for k in range(n + 1)]
    back = [P(R_WALL, tw0 + (TH_END - tw0) * k / n) for k in range(n + 1)]
    ths = [to0 + (TH_END - to0) * k / n for k in range(n + 1)]
    for k in range(n):
        poly(m, [(inner[k][0], LOW, inner[k][1]), (outer[k][0], LOW, outer[k][1]), (outer[k + 1][0], LOW, outer[k + 1][1]),
                 (inner[k + 1][0], LOW, inner[k + 1][1])], WATER)
        # inner: quay edge, towpath, retaining wall with coping (the bank rises behind it)
        wall(m, inner[k], inner[k + 1], BED, TOW + 0.06, QUAY, t=0.3)
        poly(m, [(tow[k][0], TOW, tow[k][1]), (inner[k][0], TOW, inner[k][1]), (inner[k + 1][0], TOW, inner[k + 1][1]),
                 (tow[k + 1][0], TOW, tow[k + 1][1])], GRAVEL)
        wall(m, tow[k], tow[k + 1], TOW - 0.3, -0.9, BRICK, t=0.5)
        coping(m, tow[k], tow[k + 1], -0.9, w=0.5, h=0.08, over=0.04)
        # outer: quay wall to the coping
        ya, yb = outer_edge(ths[k + 1]), outer_edge(ths[k])
        wall(m, outer[k + 1], outer[k], BED, None, QUAY, t=0.4, ya=ya - 0.1, yb=yb - 0.1)
        coping(m, outer[k + 1], outer[k], max(ya, yb) - 0.1, w=0.5, h=0.12)
    # the east quay between the bridge and the bend's start
    wall(m, (-11.2, cz), (-11.2, 55.0), BED, -0.1, QUAY, t=0.4)
    coping(m, (-11.2, cz), (-11.2, 55.0), -0.1, w=0.5, h=0.12)
    # the straight run past the bend to the road
    (sx, sz), (ux, uz) = run_frame()
    nx, nz = -uz, ux                       # to the right of the run (north side)
    half = (R_OUT - R_IN) / 2
    def Q(u, v):
        return sx + ux * u + nx * v, sz + uz * u + nz * v
    a, b, c, d = Q(0, -half), Q(RUN, -half), Q(RUN, half), Q(0, half)
    poly(m, [(a[0], LOW, a[1]), (b[0], LOW, b[1]), (c[0], LOW, c[1]), (d[0], LOW, d[1])], WATER)
    # n points to the inside of the bend (south): the towpath side is +v, the outer quay -v
    wall(m, Q(0, half), Q(RUN, half), BED, TOW + 0.06, QUAY, t=0.3)
    t0, t1 = Q(0, half + 2.5), Q(RUN, half + 2.5)
    poly(m, [(t0[0], TOW, t0[1]), (t1[0], TOW, t1[1]), (c[0], TOW, c[1]), (d[0], TOW, d[1])], GRAVEL)
    wall(m, t0, t1, TOW - 0.3, -0.9, BRICK, t=0.5)
    wall(m, Q(RUN, -half), Q(0, -half), BED, outer_edge(TH_END) - 0.1, QUAY, t=0.4)
    coping(m, Q(RUN, -half), Q(0, -half), outer_edge(TH_END) - 0.1, w=0.5, h=0.12)
    # grass over the west ground's edge: inner, a strip behind the retaining wall; outer, the whole slope of the soft
    # bank in rings (the ground's grid lies 0.3 m under it there, westbank.sink), a strip behind the quay's coping
    rings_out = [R_OUT + 0.5 + (BANK_RISE + 0.5) * i / 5 for i in range(6)]
    for radii in ([R_WALL, R_WALL - 3.5], rings_out):
        k0 = tw0 if radii[0] == R_WALL else to0
        for j in range(len(radii) - 1):
            r0, r1 = radii[j], radii[j + 1]
            rows = []
            for k in range(n + 1):
                th = k0 + (TH_END - k0) * k / n
                rows.append((P(r0, th), P(r1, th), th))
            for k in range(n):
                (a0, b0, t0), (a1, b1, t1) = rows[k], rows[k + 1]
                if max(a0[0], b0[0], a1[0], b1[0]) > -11.3:
                    continue                   # Batch28's ground beyond x -11.2
                if radii is rings_out and j > 0 and max(soft(t0), soft(t1)) <= 0.0:
                    continue                   # behind the quay wall the strip next to the coping is enough
                g = lambda p: ground(*p) + 0.05
                poly(m, [(a0[0], g(a0), a0[1]), (b0[0], g(b0), b0[1]), (b1[0], g(b1), b1[1]), (a1[0], g(a1), a1[1])], GRASS)
    # the same on the run's outer side, from its toe up the slope
    for j in range(5):
        v0, v1 = -half - 0.5 - (BANK_RISE + 0.5) * j / 5, -half - 0.5 - (BANK_RISE + 0.5) * (j + 1) / 5
        for i in range(4):
            u0, u1 = RUN * i / 4, RUN * (i + 1) / 4
            pts = [Q(u0, v0), Q(u1, v0), Q(u1, v1), Q(u0, v1)]
            poly(m, [(p[0], ground(*p) + 0.05, p[1]) for p in pts], GRASS)


def footbridge(m, ground):
    """a cast-iron arched footbridge on brick abutments across the bend"""
    th = math.radians(FOOT_TH)
    ux, uz = math.cos(th), math.sin(th)          # across the canal, outwards
    vx, vz = -uz, ux                             # along the canal
    o = P(R_WALL - 1.5, FOOT_TH)
    L = (R_OUT + 2.0) - (R_WALL - 1.5)
    m.push(A.frame((o[0], o[1], 0.0), (ux, uz, 0.0), (vx, vz, 0.0), (0.0, 0.0, 1.0)))
    g0, g1 = ground(*o), ground(*P(R_OUT + 2.0, FOOT_TH))
    deck = lambda u: 0.9 + 1.6 * math.sin(math.pi * max(0.0, min(1.0, u / L)))
    for ua, ub, gg in ((0.0, 1.6, g0), (L - 2.2, L, g1)):
        m.box((ua, -1.1, BED if ua > 0 else gg - 0.6), (ub, 1.1, deck((ua + ub) / 2) - 0.12), BRICK)
        m.box((ua - 0.05, -1.18, deck((ua + ub) / 2) - 0.12), (ub + 0.05, 1.18, deck((ua + ub) / 2)), STONE)
    us = [1.6 + (L - 3.8) * k / 10 for k in range(11)]
    for a, b in zip(us, us[1:]):
        m.bar((a, 0.0, deck(a) - 0.05), (b, 0.0, deck(b) - 0.05), 2.0, 0.12, IRON)
        for side in (-1.0, 1.0):
            m.bar((a, side * 1.0, deck(a) + 1.0), (b, side * 1.0, deck(b) + 1.0), 0.05, 0.05, IRON)
            m.bar((a, side * 1.0, deck(a) - 0.25), (b, side * 1.0, deck(b) - 0.25), 0.06, 0.25, IRON)
    for u in us:
        for side in (-1.0, 1.0):
            m.box((u - 0.03, side * 1.0 - 0.03, deck(u)), (u + 0.03, side * 1.0 + 0.03, deck(u) + 1.0), IRON)
    m.pop()


def tunnel(m):
    """the road over the run's end: an embankment wall in brick with a stone ring and a dark mouth"""
    (sx, sz), (ux, uz) = run_frame()
    ex, ez = sx + ux * RUN, sz + uz * RUN
    nx, nz = -uz, ux
    m.push(A.frame((ex, ez, 0.0), (-nx, -nz, 0.0), (ux, uz, 0.0), (0.0, 0.0, 1.0)))
    half = (R_OUT - R_IN) / 2 + 3.0
    m.box((-24.0, 0.0, BED), (24.0, 0.7, 6.2), BRICK)
    m.box((-24.0, -0.1, 6.2), (24.0, 0.8, 6.45), STONE)
    m.box((-24.0, 0.7, BED), (24.0, 9.0, 6.0), GRASS)
    m.box((-24.0, 0.0, 6.45), (24.0, 0.4, 7.3), BRICK)
    m.box((-half + 2.0, -0.02, LOW), (half - 2.0, -0.01, LOW + 4.0), "Plastic_Dark")
    for k in range(9):
        a0, a1 = math.pi * k / 9, math.pi * (k + 1) / 9
        r = half - 1.4
        ua, ub = r * math.cos(a0), r * math.cos(a1)
        ya, yb = LOW + 2.6 + 2.2 * math.sin(a0), LOW + 2.6 + 2.2 * math.sin(a1)
        m.box((min(ua, ub) - 0.2, -0.12, min(ya, yb) - 0.15), (max(ua, ub) + 0.2, 0.0, max(ya, yb) + 0.4), STONE)
    m.pop()


def railing_rows():
    """Batch21's cast-iron railing carried on: the near quay of the west arm from the roadworks (post P64, z 17.5) to
    the bridge, then the outer quay from north of the bridge round the bend. Rows: (model, (x, y, z), yaw)."""
    rows = []
    x = -11.0
    for z0, z1, y, first in ((17.5, 48.05, 0.0, False), (55.4, C[1], 0.02, True)):
        posts = []
        z = z0
        while z <= z1 + 1e-6:
            posts.append(z)
            z += 2.35
        for i, z in enumerate(posts):
            if i > 0 or first:
                rows.append(("SM_L1_Quay_RailPost", (x, y, z), 0.0))
            if i + 1 < len(posts):
                rows.append(("SM_L1_Quay_RailRun_2350", (x, y, z), -90.0))
    last = posts[-1]
    rows.append(("SM_L1_Quay_RailRun_2350", (x, 0.02, last), -90.0))
    # the outer quay round the bend: posts 0.25 m in from the coping's face, 2.35 m apart along the arc
    r = R_OUT + 0.25
    th = math.degrees((2.35 - (C[1] - last)) / r)
    dth = math.degrees(2.35 / r)
    while th + dth <= SOFT_TH[0]:          # along the quay wall only: the soft bank has no railing
        p, q = P(r, th), P(r, th + dth)
        y = outer_top(th) + 0.02
        rows.append(("SM_L1_Quay_RailPost", (p[0], y, p[1]), 0.0))
        yaw = -math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        rows.append(("SM_L1_Quay_RailRun_2350", (p[0], y, p[1]), round(yaw, 2)))
        th += dth
    p = P(r, th)
    rows.append(("SM_L1_Quay_RailPost", (p[0], outer_top(th) + 0.02, p[1]), 0.0))
    return rows
