"""Batch 28 builders: every backdrop model from parts, in level coordinates."""

import math
import random

from mathutils import Vector

import world as W
from lib import Mesh


class Frame:
    """a local plan frame: a along ua, d along ud (ua turned 90 degrees anticlockwise seen from above)"""

    def __init__(self, o, ua):
        L = math.hypot(ua[0], ua[1])
        self.o = o
        self.ua = (ua[0] / L, ua[1] / L)
        self.ud = (-self.ua[1], self.ua[0])
        self.yaw = math.degrees(math.atan2(-self.ua[1], self.ua[0]))

    def w(self, a, d):
        return (self.o[0] + self.ua[0] * a + self.ud[0] * d, self.o[1] + self.ua[1] * a + self.ud[1] * d)

    def p(self, a, y, d):
        x, z = self.w(a, d)
        return (x, y, z)

    def box(self, m, a0, a1, d0, d1, y0, y1, slot, **kw):
        c = self.w((a0 + a1) / 2, (d0 + d1) / 2)
        return m.obox(c[0], c[1], y0, y1, (a1 - a0) / 2, (d1 - d0) / 2, self.yaw, slot, **kw)


def facade(m, fr, a0, a1, y0, y1, d_out, sign, openings, slot, thick=0.3, sill="Stone_Dressed", lit=None):
    """a wall with real openings (reveals). Outer face at d_out, wall runs thick inwards (-sign).
    openings: [(a0, a1, b0, b1, kind)] kind 'window' or 'door'. lit: Mesh for night panels or None"""
    d_in = d_out - sign * thick
    dlo, dhi = min(d_in, d_out), max(d_in, d_out)
    cuts = sorted({a0, a1} | {o[0] for o in openings} | {o[1] for o in openings})
    for xa, xb in zip(cuts, cuts[1:]):
        if xb - xa < 1e-4:
            continue
        holes = sorted((o[2], o[3]) for o in openings if o[0] <= xa + 1e-6 and o[1] >= xb - 1e-6)
        y = y0
        for b0, b1 in holes:
            if b0 - y > 1e-4:
                fr.box(m, xa, xb, dlo, dhi, y, b0, slot)
            y = max(y, b1)
        if y1 - y > 1e-4:
            fr.box(m, xa, xb, dlo, dhi, y, y1, slot)
    for o in openings:
        oa0, oa1, b0, b1, kind = o[:5]
        g0 = d_out - sign * 0.2
        if kind == "door":
            fr.box(m, oa0, oa1, min(g0, g0 - sign * 0.06), max(g0, g0 - sign * 0.06), b0, b1, "Timber_Painted_Dark")
        else:
            fr.box(m, oa0, oa1, min(g0, g0 - sign * 0.04), max(g0, g0 - sign * 0.04), b0, b1, "Glass_Window")
            fa, fb = sorted((g0, g0 + sign * 0.05))
            mid = (oa0 + oa1) / 2
            fr.box(m, mid - 0.03, mid + 0.03, fa, fb, b0, b1, "Timber_Painted_Dark")
            ym = (b0 + b1) / 2
            fr.box(m, oa0, oa1, fa, fb, ym - 0.03, ym + 0.03, "Timber_Painted_Dark")
            sa, sb = sorted((d_out - sign * 0.12, d_out + sign * 0.06))
            fr.box(m, oa0 - 0.08, oa1 + 0.08, sa, sb, b0 - 0.08, b0, sill)
            if lit is not None and len(o) > 5 and o[5]:
                la, lb = sorted((g0 + sign * 0.01, g0 + sign * 0.03))
                fr.box(lit, oa0 + 0.02, oa1 - 0.02, la, lb, b0 + 0.02, b1 - 0.02, "Emit_Window_Warm")
        ha, hb = sorted((d_out - sign * 0.05, d_out + sign * 0.03))
        fr.box(m, oa0 - 0.1, oa1 + 0.1, ha, hb, b1, b1 + 0.2, sill)


def gable_roof(m, fr, a0, a1, d0, d1, eaves, ridge, wall_slot, over_d=0.3, over_a=0.0, ridge_tiles=True):
    """gabled roof over a0..a1 x d0..d1, ridge along a; a closed hull: slate slopes, gable triangles in the wall slot"""
    dm = (d0 + d1) / 2
    pts = []
    for a in (a0 - over_a, a1 + over_a):
        pts += [fr.p(a, eaves - 0.08, d0 - over_d), fr.p(a, eaves - 0.08, d1 + over_d), fr.p(a, ridge, dm)]
    m.hull(pts, lambda n: "Slate_Roof" if abs(n[1]) > 0.3 else wall_slot)
    if ridge_tiles:
        fr.box(m, a0 - over_a, a1 + over_a, dm - 0.13, dm + 0.13, ridge - 0.06, ridge + 0.1, "Clay_Ridge")


def chimney(m, fr, a, d, y0, top, pots=4, round_pots=True, along="a", seed=0):
    """brick stack with a stone cap and clay pots in a row"""
    la, ld = (0.45, 0.32) if along == "a" else (0.32, 0.45)
    if pots >= 4:
        la, ld = (la * 1.6, ld) if along == "a" else (la, ld * 1.6)
    fr.box(m, a - la, a + la, d - ld, d + ld, y0, top, "Brick_RedBrown")
    fr.box(m, a - la - 0.06, a + la + 0.06, d - ld - 0.06, d + ld + 0.06, top, top + 0.12, "Stone_Dressed")
    rnd = random.Random(seed)
    span = 2 * (la if along == "a" else ld) - 0.3
    for i in range(pots):
        k = -span / 2 + span * (i + 0.5) / pots
        pa, pd = (a + k, d) if along == "a" else (a, d + k)
        h = rnd.uniform(0.45, 0.7)
        x, z = fr.w(pa, pd)
        if round_pots:
            m.cyl((x, top + 0.12, z), (x, top + 0.12 + h, z), 0.12, "Clay_Pot", segs=8, r1=0.1)
        else:
            m.obox(x, z, top + 0.12, top + 0.12 + h, 0.11, 0.11, fr.yaw, "Clay_Pot", bottom=False)


# ---------------------------------------------------------------- terrain (ground of K09, K11, X09)

def grid_lines(lo, hi, near, required, step0=4.0, grow=0.09, cap=24.0):
    lines = set()
    p = near[0]
    while p <= near[1]:
        lines.add(round(p, 2))
        p += step0
    p = near[1]
    while p < hi:
        p += min(cap, step0 + grow * (p - near[1]))
        lines.add(round(min(p, hi), 2))
    p = near[0]
    while p > lo:
        p -= min(cap, step0 + grow * (near[0] - p))
        lines.add(round(max(p, lo), 2))
    out = sorted(lines)
    for r in required:
        out = [v for v in out if abs(v - r) > 1.0] + [r]
    return sorted(out)


def terrain(m):
    xs = grid_lines(-165.0, 440.0, (-12.0, 64.0), [-80.0, -24.0, -11.2, 12.8, 15.2, 28.8, 30.0, 40.0, 42.0])
    zs = grid_lines(-62.0, 440.0, (6.0, 100.0), [-24.6, -17.6, -15.6, 12.0, 50.0, 58.0, 140.0])
    verts = {}
    hts = {}

    def vert(i, j):
        if (i, j) not in verts:
            x, z = xs[i], zs[j]
            h = W.Hg(x, z)
            verts[(i, j)] = m.V((x, h, z))
            hts[(i, j)] = h
        return verts[(i, j)]

    kept = 0
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if not W.in_land(cx, cz) or W.in_hole(cx, cz):
                continue
            q = [vert(i, j), vert(i + 1, j), vert(i + 1, j + 1), vert(i, j + 1)]
            f = m.bm.faces.new(q)
            f.material_index = m.slot("Grass_Wet")
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
            kept += 1
    cut_jeweller(m)
    return kept, len(xs), len(zs)


def cut_jeweller(m):
    """The jeweller has a basement (LEVEL_L1 4): the ground at -0.2 must not run through it. On the first walk (01-12)
    the grass plane lay across the basement stair at -0.2, a dark green floor where the flight goes down. The terrain
    is cut on every edge line of the jeweller's parts and every face inside a part's footprint goes."""
    import bmesh
    bm = m.bm
    parts = [W.poly_xy(b["footprint"]) for b in W.BLOCK["buildings"] if b["id"] in W.BLOCK["jeweller"]["parts"]]
    xs = [p[0] for q in parts for p in q]
    zs = [p[1] for q in parts for p in q]
    box = (min(xs) - 0.1, max(xs) + 0.1, min(zs) - 0.1, max(zs) + 0.1)

    def near():
        fs = [f for f in bm.faces if min(v.co.x for v in f.verts) <= box[1] and max(v.co.x for v in f.verts) >= box[0]
              and min(v.co.y for v in f.verts) <= box[3] and max(v.co.y for v in f.verts) >= box[2]]
        return list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs

    for q in parts:
        for i in range(len(q)):
            a, b = q[i], q[(i + 1) % len(q)]
            bmesh.ops.bisect_plane(bm, geom=near(), dist=1e-6, plane_co=(a[0], a[1], 0.0),
                                   plane_no=(-(b[1] - a[1]), b[0] - a[0], 0.0))
    kill = [f for f in bm.faces if any(W.inside(q, *f.calc_center_median().xy) for q in parts)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    return len(kill)

# ---------------------------------------------------------------- railway (K10)

def line_samples(s0, s1, step=5.0):
    return [s0] + [s for s, _, _ in W.LINE if s0 + 0.5 < s < s1 - 0.5] + [s1]

def extrude(m, ss, section, slots, y_fn=None, caps=True):
    """sweep a closed cross-section [(t, y)] along the railway at chainages ss; slots: one per section edge.
    section may be a function of s; y_fn(s) adds to every y"""
    rings = []
    for s in ss:
        sec = section(s) if callable(section) else section
        dy = y_fn(s) if y_fn else 0.0
        ring = []
        for t, y in sec:
            x, z = W.P(s, t)
            ring.append(m.V((x, y + dy, z)))
        rings.append(ring)
    n = len(rings[0])
    faces = []
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            if slots[i] is None:
                continue
            f = m.bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.material_index = m.slot(slots[i])
            faces.append(f)
    if caps:
        for ring in (rings[0], rings[-1]):
            f = m.bm.faces.new(ring)
            f.material_index = m.slot(slots[0] or slots[1])
            faces.append(f)
    m._fix(faces)
    return faces


def _vnoise(a, b, seed=0):
    """smooth value noise in [0, 1] on a 1 m lattice (deterministic)"""
    def h(i, j):
        n = (i * 73856093) ^ (j * 19349663) ^ (seed * 83492791)
        n = (n << 13) ^ n
        return ((n * (n * n * 15731 + 789221) + 1376312589) & 0x7fffffff) / 2147483647.0
    i, j = math.floor(a), math.floor(b)
    fa, fb = a - i, b - j
    fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)
    v0 = h(i, j) + (h(i + 1, j) - h(i, j)) * fa
    v1 = h(i, j + 1) + (h(i + 1, j + 1) - h(i, j + 1)) * fa
    return v0 + (v1 - v0) * fb


EMB_S = (10.0, 305.0)


def embankment(m):
    """the earth bank under the tracks from the viaduct round the curve and east: natural slopes both sides, carried
    3 m on below the ground so the bank meets the falling hillside without a gap; the boundary wall of the back lane
    stands on its own now (the line no longer runs beside it)"""
    foot = W.CREST_HALF + (W.CREST_Y - W.BASE) * W.SLOPE
    sec = [(-foot - 4.8, W.BASE - 3.0), (-foot, W.BASE), (-W.CREST_HALF, W.CREST_Y), (W.CREST_HALF, W.CREST_Y),
           (foot, W.BASE), (foot + 4.8, W.BASE - 3.0)]
    ss = line_samples(EMB_S[0], EMB_S[1], 5.0)
    extrude(m, ss, sec, ["Ground_Earth", "Ivy_Carpet", "Ballast", "Ivy_Carpet", "Ground_Earth", None])
    # back lane boundary wall, brick with a stone coping (on the old straight line of B15)
    a, b = W.LANE_S
    fp = [W.P0(a, W.WALL_T - 0.35), W.P0(b, W.WALL_T - 0.35), W.P0(b, W.WALL_T), W.P0(a, W.WALL_T)]
    m.prism(fp, W.BASE, 1.75, "Brick_RedBrown", bottom=False)
    fp2 = [W.P0(a, W.WALL_T - 0.42), W.P0(b, W.WALL_T - 0.42), W.P0(b, W.WALL_T + 0.05), W.P0(a, W.WALL_T + 0.05)]
    m.prism(fp2, 1.75, 1.87, "Stone_Dressed")


def embankment_cover(m):
    """K10: one continuous ivy and bramble carpet over both slopes of the bank: a lumpy skin 0.15 to 0.8 m proud of the
    slope, ragged along the crest edge and spilling over the foot, so the bank reads as one green mass"""
    foot = W.CREST_HALF + (W.CREST_Y - W.BASE) * W.SLOPE
    ss = []
    s = EMB_S[0]
    while s <= EMB_S[1] - 30.0:
        ss.append(s)
        s += 1.5
    for side in (-1, 1):
        us = [W.CREST_HALF - 0.15 + k * (foot + 2.6 - W.CREST_HALF) / 10 for k in range(11)]
        rows = []
        for s in ss:
            row = []
            for k, u in enumerate(us):
                ys = W.CREST_Y - (u - W.CREST_HALF) / W.SLOPE if u >= W.CREST_HALF else W.CREST_Y
                if u > foot:
                    ys = W.BASE - (u - foot) * 3.0 / 4.8
                n = _vnoise(s / 2.3, u / 1.7, 5 + side) * 0.7 + _vnoise(s / 0.9, u / 0.8, 9 + side) * 0.3
                lift = 0.15 + 1.15 * n ** 1.6
                if k == 0:
                    lift = 0.02 + 0.25 * n                 # ragged edge at the ballast shoulder
                if k == len(us) - 1:
                    lift = 0.05
                # push out along the slope normal (mostly up, a little outward)
                x, z = W.P(s, side * (u + lift * 0.45))
                row.append(m.V((x, ys + lift * 0.9, z)))
            rows.append(row)
        faces = []
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(len(us) - 1):
                f = m.bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
                c = f.calc_center_median()
                f.material_index = m.slot("Bramble_Carpet" if _vnoise(c.x / 3.1, c.y / 3.1, 17) > 0.62 else "Ivy_Carpet")
                f.normal_update()
                if f.normal.z < 0:
                    f.normal_flip()
                faces.append(f)


def track(m, s0, s1, wires=True, fence=True):
    ss = line_samples(s0, s1, 5.0)
    extrude(m, ss, [(-5.4, 6.1), (-4.4, 6.82), (4.4, 6.82), (5.4, 6.1)], ["Ballast", "Ballast", "Ballast", None])
    for tc in W.TRACKS:
        extrude(m, ss, [(tc - 1.3, 6.78), (tc - 1.3, 6.86), (tc + 1.3, 6.86), (tc + 1.3, 6.78)],
                ["Track_Sleepers"] * 3 + [None])
        for side in (-1, 1):
            c = tc + side * (W.GAUGE / 2 + 0.035)
            extrude(m, ss, [(c - 0.035, 6.86), (c + 0.035, 6.86), (c + 0.035, 7.0), (c - 0.035, 7.0)],
                    ["Steel_Rail"] * 4)
    if wires:
        def sag(depth):
            return lambda s: -depth * 4 * (((s - 15.0) % 55.0) / 55.0) * (1 - ((s - 15.0) % 55.0) / 55.0)
        q = 0.014
        for tc in W.TRACKS:
            for y, dep in ((12.1, 0.0), (13.3, 0.85)):
                extrude(m, ss, [(tc - q, y - q), (tc + q, y - q), (tc + q, y + q), (tc - q, y + q)],
                        ["Wire_Copper_Aged"] * 4, y_fn=sag(dep))
        extrude(m, ss, [(4.1 - q, 15.15 - q), (4.1 + q, 15.15 - q), (4.1 + q, 15.15 + q), (4.1 - q, 15.15 + q)],
                ["Wire_Copper_Aged"] * 4, y_fn=sag(0.6))
    if fence:
        fs = line_samples(s0, min(s1, 330.0), 5.0)
        for side in (-1, 1):
            t = side * 4.55
            for y in (7.1, 7.55, 8.0):
                extrude(m, fs, [(t - 0.02, y - 0.02), (t + 0.02, y - 0.02), (t + 0.02, y + 0.02), (t - 0.02, y + 0.02)],
                        ["Cast_Iron_Black"] * 4)
            s = s0 + 1.0
            while s < min(s1, 330.0):
                x, z = W.P(s, t)
                m.obox(x, z, 6.3, 8.1, 0.05, 0.05, W.heading_deg(s), "Cast_Iron_Black")
                s += 3.0 if s < 200.0 else 6.0


MAST_S = [-40.0, 12.0, 52.0, 92.0, 140.0, 190.0, 240.0, 290.0]
MAST_T = 4.1
SIGNALS = [(70.0, -4.0), (165.0, 4.0)]


def mast(m):
    """overhead-line mast on the east side of the tracks; local +x east, +z along the line, origin on the crest"""
    m.recentre = False
    m.obox(0, 0, -0.4, 0.25, 0.4, 0.4, 0, "Concrete_Slab")
    m.obox(0, 0, 0.2, 8.6, 0.16, 0.12, 0, "Cast_Iron_Black")
    for y in (1.5, 3.0, 4.5, 6.0, 7.5):
        m.obox(0, 0, y, y + 0.08, 0.17, 0.13, 0, "Cast_Iron_Black")
    m.cyl((0.1, 8.0, 0), (-7.6, 8.0, 0), 0.07, "Cast_Iron_Black", segs=6)
    m.cyl((0.0, 8.55, 0), (-4.6, 8.0, 0), 0.035, "Cast_Iron_Black", segs=5)
    for xt in (W.TRACKS[0] - MAST_T, W.TRACKS[1] - MAST_T):
        m.cyl((xt, 8.0, 0), (xt, 6.7, 0), 0.04, "Cast_Iron_Black", segs=5)
        m.cyl((0.0, 5.0, 0), (xt - 0.3, 6.72, 0), 0.04, "Cast_Iron_Black", segs=5)
        m.cyl((xt - 0.3, 5.65, 0), (xt + 0.6, 5.5, 0), 0.025, "Cast_Iron_Black", segs=5)
        m.cyl((xt - 0.25, 6.72, 0), (xt - 0.25, 5.62, 0), 0.03, "Cast_Iron_Black", segs=5)


def signal(m):
    """two signal heads on one post beside the line: red for the near track, green for the far one; lenses face -z"""
    m.recentre = False
    m.obox(0, 0, -0.4, 0.2, 0.3, 0.3, 0, "Concrete_Slab")
    m.cyl((0, 0.2, 0), (0, 4.4, 0), 0.08, "Cast_Iron_Black", segs=8)
    m.obox(-0.55, 0, 4.3, 4.4, 0.75, 0.06, 0, "Cast_Iron_Black")
    for hx, lit_slot, dark_y, lit_y in ((-0.95, "Emit_Signal_Red", 4.95, 4.62), (-0.15, "Emit_Signal_Green", 4.62, 4.95)):
        m.obox(hx, 0, 4.4, 5.25, 0.2, 0.14, 0, "Cast_Iron_Black")
        m.obox(hx, 0.13, 4.35, 5.3, 0.32, 0.02, 0, "Cast_Iron_Black")
        for y, sl in ((lit_y, lit_slot), (dark_y, "Glass_Window")):
            m.cyl((hx, y, -0.14), (hx, y, -0.18), 0.085, sl, segs=10)
            m.obox(hx, -0.2, y + 0.08, y + 0.11, 0.1, 0.06, 0, "Cast_Iron_Black")

# ---------------------------------------------------------------- streets (Canal Side north, K09 streets, back lane)

def slab_strip(m, left, right, top, slot, depth=0.15):
    """a road or pavement slab between two polylines of equal length (level x, z), tops per point"""
    for i in range(len(left) - 1):
        fp = [left[i], right[i], right[i + 1], left[i + 1]]
        ty = [top[i], top[i], top[i + 1], top[i + 1]]
        lo = min(ty) - depth
        m.prism(fp, lo, 0, slot, bottom=False, top_y=ty)


def ribbon(m, pts, half, pave_l, pave_r, kerb=0.12):
    """carriageway of half width `half` along pts, pavements of per-point widths left and right"""
    n = len(pts)
    L, R, Lp, Rp, top = [], [], [], [], []
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dz)
        nx, nz = dz / l, -dx / l                     # right-hand normal
        x, z = pts[i]
        L.append((x - nx * half, z - nz * half))
        R.append((x + nx * half, z + nz * half))
        Lp.append((x - nx * (half + pave_l[i]), z - nz * (half + pave_l[i])))
        Rp.append((x + nx * (half + pave_r[i]), z + nz * (half + pave_r[i])))
        top.append(W.Hg(x, z) + 0.08)
    slab_strip(m, L, R, top, "Asphalt")
    slab_strip(m, Lp, L, [t + kerb for t in top], "Stone_Flag")
    slab_strip(m, R, Rp, [t + kerb for t in top], "Stone_Flag")


def streets(m):
    # Canal Side north: the forecourt pavement widens to the near row's fronts, the west one to the canal head
    pts = W.densify(W.CANAL_SIDE[:5], 2.0) + W.densify(W.CANAL_SIDE[4:], 12.0)[1:]
    half = W.CARRIAGE / 2
    pl, pr = [], []
    for x, z in pts:
        pl.append(max(W.PAVE, x - half - (-11.2)) if z <= 58.0 else W.PAVE)
        pr.append(max(W.PAVE, W.row_front_x(z) - (x + half)) if z <= W.NEAR_END_Z + 0.5 else W.PAVE)
    ribbon(m, pts, half, pl, pr)
    # the east-west streets of the terraces, cut where the railway, the holes and the cross streets are
    for zs in W.STREETS_Z:
        x = -132.0
        run = []
        while x <= 700.0:
            ok = all(W.street_ok(x, zs + dz) for dz in (-5.0, 0.0, 5.0)) and W.lateral(W.CANAL_SIDE, x, zs) > half + W.PAVE + 0.5
            if ok:
                run.append((x, zs))
            if (not ok or x + 12.0 > 700.0) and len(run) >= 2:
                ribbon(m, run, 3.0, [2.0] * len(run), [2.0] * len(run))
                run = []
            elif not ok:
                run = []
            x += 12.0
    # cross streets: carriageway only
    for xc in W.CROSS_X:
        z = -60.0
        run = []
        while z <= 720.0:
            ok = W.street_ok(xc, z) and all(abs(z - zs) > 5.2 for zs in W.STREETS_Z)
            if ok:
                run.append((xc, z))
            if (not ok or z + 8.0 > 720.0) and len(run) >= 2:
                left = [(p[0] - 3.0, p[1]) for p in run]
                right = [(p[0] + 3.0, p[1]) for p in run]
                slab_strip(m, left, right, [W.Hg(*p) + 0.08 for p in run], "Asphalt")
                run = []
            elif not ok:
                run = []
            z += 8.0
    # back lane behind the gardens, at the foot of the retaining wall
    a, b = W.LANE_S
    ss = [a + 1.0, b + 2.0]
    left = [W.P0(s, W.LANE_T[0]) for s in ss]
    right = [W.P0(s, W.WALL_T - 0.35) for s in ss]
    slab_strip(m, left, right, [W.BASE + 0.1] * 2, "Concrete_Slab")
    # the lane row's street, in front of the row behind the block, running on north into the first terrace street
    pts = [W.P0(s, 5.25) for s in range(int(W.LANE_ROW_S[0]) - 4, 96, 6)]
    ribbon(m, pts, 3.25, [2.0] * len(pts), [2.0] * len(pts))
    # the step down to the far bank's towpath level along z 58, west of the towpath's retaining wall (x -27). It once
    # ran on across the water as the canal head: since the canal runs on past the bridge (Batch36), that piece stood as
    # a stone wall right behind the bridge's arch, and from the quay the canal still ended on it (walk 2, 01-12)
    m.prism([(-165.0, 58.0), (-27.0, 58.0), (-27.0, 58.4), (-165.0, 58.4)], -2.4, -0.05, "Stone_Quay")
    m.prism([(-11.6, 50.0), (-11.2, 50.0), (-11.2, 58.0), (-11.6, 58.0)], -2.4, 0.0, "Stone_Quay")


# ---------------------------------------------------------------- K09: the terraced streets beyond

def far_houses(m, houses, lit, seed=3):
    """silhouettes with correct roofs: body, gabled slate roof, chimney stacks on the party walls, rear outshots near
    the block; front and back walls carry the windowed facade slot (windows aligned per house by fix_facade_uvs)"""
    rnd = random.Random(seed)
    recs = {}
    for k, h in enumerate(houses):
        tag = k + 1
        m.tag = tag
        cx, cz, w, d = h["cx"], h["cz"], h["w"], h["d"]
        g = W.Hg(cx, cz)
        r = math.hypot(cx - W.CENTRE[0], cz - W.CENTRE[1])
        brick = h["facade"].startswith("Facade_Brick")
        plain = "Brick_RedBrown" if brick else "Render_Buff"
        ev = g + h["eaves"]
        ridge = ev + 2.6
        fr = Frame((cx, cz), h["ua"])
        foot = min(W.Hg(*fr.w(a, dd)) for a in (-w / 2, w / 2) for dd in (-d / 2, d / 2)) - 0.4
        fr.box(m, -w / 2, w / 2, -d / 2, d / 2, foot, ev, plain, sides=[h["facade"], plain, h["facade"], plain], bottom=False)
        recs[tag] = dict(cx=cx, cz=cz, g=g, ua=fr.ua)
        m.tag = 0
        gable_roof(m, fr, -w / 2, w / 2, -d / 2, d / 2, ev, ridge, plain, over_d=0.3, ridge_tiles=r < 80)
        back = -h["facing"]
        if r < 80 and rnd.random() < 0.8:
            ow = w * 0.45
            a0 = -w / 2 if (k % 2) else w / 2 - ow
            d0, d1 = sorted((back * d / 2, back * (d / 2 + 2.8)))
            fr.box(m, a0, a0 + ow, d0, d1, g - 0.4, g + 3.3, plain, bottom=False)
            dn, df = (d1, d0) if back > 0 else (d0, d1)
            pts = []
            for a in (a0 - 0.05, a0 + ow + 0.05):
                pts += [fr.p(a, g + 3.25, back * (d / 2 + 2.95)), fr.p(a, g + 3.45, back * (d / 2 + 2.95)),
                        fr.p(a, ev - 0.6, back * (d / 2 - 0.05)), fr.p(a, ev - 0.4, back * (d / 2 - 0.05))]
            m.hull(pts, lambda n: "Slate_Roof")
            m.hull([fr.p(a, y, dd) for a in (a0, a0 + ow) for y, dd in ((g + 3.3, back * (d / 2 + 2.8)),
                    (g + 3.3, back * d / 2), (ev - 0.6, back * d / 2))], lambda n: plain)
        if k % 2 == 0 and (k + 1 < len(houses) and houses[k + 1]["tid"] == h["tid"]):
            pots = 4 if r < 80 else 0
            fr.box(m, w / 2 - 0.35, w / 2 + 0.35, -0.55, 0.55, ridge - 1.0, ridge + 0.9, "Brick_RedBrown")
            for i in range(pots):
                pz = -0.36 + 0.72 * (i + 0.5) / pots
                x, z = fr.w(w / 2, pz)
                m.obox(x, z, ridge + 0.9, ridge + 0.9 + rnd.uniform(0.4, 0.6), 0.1, 0.1, fr.yaw, "Clay_Pot", bottom=False)
        if r < 80 and rnd.random() < 0.08:
            fd = h["facing"] * (d / 4 + 0.3)
            fr.box(m, -0.7, 0.7, fd - 0.6, fd + 0.6, ev - 0.4, ev + 1.1, "Slate_Roof")
        if lit is not None and rnd.random() < 0.75:
            # evening: most houses show one to three lit windows, front or back (the window grid of the facade slot)
            spots = [(sd, col, ys) for sd in (-1, 1) for col in (-1.2, 1.2) for ys in ((0.92, 2.28), (3.52, 4.78))]
            rnd.shuffle(spots)
            for sd, col, (y0, y1) in spots[:rnd.choice((1, 1, 2, 2, 3))]:
                if abs(col) * 2 + 0.9 > w:
                    col = 0.0
                dd = sd * (d / 2 + 0.03)
                lit.poly([fr.p(col - 0.43, g + y0, dd), fr.p(col + 0.43, g + y0, dd), fr.p(col + 0.43, g + y1, dd),
                          fr.p(col - 0.43, g + y1, dd)], "Emit_Window_Warm", up=(fr.ud[0] * sd, 0.0, fr.ud[1] * sd))
    return recs


def fix_facade_uvs(obj, mesh, recs):
    """windows of the far terraces sit per house: u from the house centre, v from its ground (0.5 UV per metre)"""
    me = obj.data
    attr = me.attributes.get("house")
    if attr is None:
        return 0
    uv = me.uv_layers["UVMap"].data
    piv = mesh.pivot
    fac = {i for i, s in enumerate(mesh.slots) if s.startswith("Facade_")}
    n = 0
    for poly in me.polygons:
        tag = attr.data[poly.index].value
        if not tag or poly.material_index not in fac:
            continue
        rec = recs[tag]
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            x, y = co.x + piv[0], co.z + piv[1]
            z = co.y + piv[2]
            a = (x - rec["cx"]) * rec["ua"][0] + (z - rec["cz"]) * rec["ua"][1]
            uv[li].uv = (a * 0.5, (y - rec["g"]) * 0.5)
        n += 1
    return n

# ---------------------------------------------------------------- the near row on Canal Side north (N1 to N3)

def near_row(m, lit):
    """three more two-storey houses continuing B12's row past the roadworks: modelled openings, sills and heads,
    slate roofs with clay ridges, stacks with pots, cast-iron gutter and downpipes"""
    last = len(W.NEAR) - 1
    for i, h in enumerate(W.NEAR):
        f0, f1 = h["front"]
        fr = Frame(f0, W.ROW_U)                    # a north along the front, d west (street side)
        wdt, dep = W.NEAR_W, W.NEAR_DEPTH
        wall = h["wall"]
        base, ev, ridge = -0.25, h["eaves"], h["ridge"]
        ops = [(0.45, 1.35, 0.0, 2.2, "door"), (2.05, 3.85, 0.75, 2.3, "window"),
               (0.55, 1.55, 2.7, 3.75, "window", i == 1), (2.75, 3.75, 2.7, 3.75, "window", i != 1)]
        facade(m, fr, 0.0, wdt, base, ev, 0.0, 1, ops, wall, thick=0.3, lit=lit)
        fr.box(m, 0.0, wdt, -dep, -0.3, base, ev, wall)
        fr.box(m, 0.35, 1.45, 0.0, 0.18, -0.1, 0.0, "Stone_Dressed")             # door step
        over_a = 0.12 if i == last else 0.0
        gable_roof(m, fr, 0.0, wdt, -dep, 0.0, ev, ridge, wall, over_d=0.28, over_a=over_a)
        fr.box(m, -0.0, wdt, 0.18, 0.32, ev - 0.18, ev - 0.06, "Cast_Iron_Black")   # gutter
        x, z = fr.w(wdt - 0.08, 0.2)
        m.cyl((x, 0.0, z), (x, ev - 0.12, z), 0.045, "Cast_Iron_Black", segs=6)
        if i < last:
            chimney(m, fr, wdt, -dep / 2, ridge - 1.2, ridge + 1.0, pots=4, along="a", seed=i)
        else:
            chimney(m, fr, wdt - 0.45, -dep / 2, ridge - 1.2, ridge + 1.1, pots=3, along="d", seed=9)
            # gable end window to the street beyond
            g = Frame(fr.w(wdt, 0.0), (-fr.ud[0], -fr.ud[1]))
            fr.box(m, wdt - 0.02, wdt + 0.04, -2.75, -1.75, 2.7, 3.7, "Glass_Window")
            fr.box(m, wdt - 0.02, wdt + 0.1, -2.83, -1.67, 2.62, 2.7, "Stone_Dressed")


# ---------------------------------------------------------------- X09: backs of the block, K07 hedges, K08 outbuilding

OUTBUILDING = dict(plots=("B10", "B11"), a=(0.6, 8.4), d_from_end=(0.25, 4.9), eaves=3.0, ridge=5.0)


def backs(m, rnd_seed=5):
    """the gardens between the row's backs and the back lane: two-storey rear outshots with real openings, garden
    walls with stone copings, the lane wall with gates, sheds, paving, hedges"""
    rnd = random.Random(rnd_seed)
    P = W.plots()
    for k, p in enumerate(P):
        fr = Frame(p["back"][0], p["u"])           # a north along the back, d west into the house, gardens at d < 0
        wdt = p["width"]
        dep = min(p["depth"])
        ev_main = p["eaves"]
        oev = max(3.0, ev_main - 1.0)
        top = ev_main - 0.35
        ow = min(2.7, wdt * 0.5)
        a0 = wdt - ow if k % 2 == 0 else 0.0
        a1 = a0 + ow
        od = 3.0
        # outshot: garden wall with openings (outer face at d = -od, outward -d), body behind it
        ops = [(ow / 2 - 0.5, ow / 2 + 0.5, 0.9, 2.1, "window")]
        if oev > 3.3:
            ops.append((ow / 2 - 0.45, ow / 2 + 0.45, oev - 1.45, oev - 0.35, "window"))
        fo = Frame(fr.w(a0, 0.0), fr.ua)
        facade(m, fo, 0.0, ow, W.BASE, oev, -od, -1, ops, "Brick_RedBrown", thick=0.25)
        fr.box(m, a0, a1, -od + 0.25, 0.0, W.BASE, oev, "Brick_RedBrown")
        pts = []
        for a in (a0 - 0.05, a1 + 0.05):
            pts += [fr.p(a, oev - 0.05, -od - 0.2), fr.p(a, oev + 0.12, -od - 0.2), fr.p(a, top - 0.12, 0.0),
                    fr.p(a, top, 0.0)]
        m.hull(pts, lambda n: "Slate_Roof")
        m.hull([fr.p(a, y, dd) for a in (a0, a1) for y, dd in ((oev, -od), (oev, 0.0), (top - 0.12, 0.0))],
               lambda n: "Brick_RedBrown")
        # side window of the outshot, looking along the open half of the yard
        sa = a0 if a0 > 0 else a1
        fr.box(m, sa - 0.03, sa + 0.03, -2.1, -1.1, 0.9, 2.0, "Glass_Window")
        fr.box(m, sa - 0.06, sa + 0.06, -2.18, -1.02, 0.82, 0.9, "Stone_Dressed")
        x, z = fr.w(a0 + 0.1 if a0 > 0 else a1 - 0.1, -od - 0.1)
        m.cyl((x, W.BASE, z), (x, oev - 0.05, z), 0.04, "Cast_Iron_Black", segs=6)
        # yard paving and the rest of the garden
        fa, fb = (0.0, a0) if a0 > 0 else (a1, wdt)
        fr.box(m, fa, fb, -od, 0.0, W.BASE, W.BASE + 0.1, "Concrete_Slab", bottom=False)
        fr.box(m, 0.0, wdt, -od - 1.6, -od, W.BASE, W.BASE + 0.1, "Concrete_Slab", bottom=False)
        # garden walls: the plot's south wall (and north for the last), the lane wall with a boarded gate
        for a in ([0.0, wdt] if k == len(P) - 1 else [0.0]):
            fr.box(m, a - 0.115, a + 0.115, -dep, 0.0, W.BASE, 1.8, "Brick_RedBrown", top="Stone_Dressed", bottom=False)
        fr.box(m, 0.0, wdt, -dep - 0.23, -dep, W.BASE, 1.9, "Brick_RedBrown", top="Stone_Dressed", bottom=False)
        if p["id"] not in OUTBUILDING["plots"]:
            ga = wdt / 2
            fr.box(m, ga - 0.5, ga + 0.5, -dep - 0.28, -dep + 0.05, -0.05, 1.75, "Timber_Painted_Dark")
        # sheds, beds and hedges (K07)
        if p["id"] not in OUTBUILDING["plots"] and k % 3 != 1:
            sa0 = 0.35 if a0 > 0.0 else wdt - 2.35
            fr.box(m, sa0, sa0 + 2.0, -dep + 0.3, -dep + 2.6, W.BASE, 1.95, "Timber_Painted_Dark", bottom=False)
            m.hull([fr.p(a, y, dd) for a in (sa0 - 0.1, sa0 + 2.1) for y, dd in
                    ((1.95, -dep + 0.2), (2.05, -dep + 0.2), (2.3, -dep + 2.7), (2.4, -dep + 2.7))], lambda n: "Roof_Felt")
        fr.box(m, 0.15, wdt - 0.15, -dep + 0.0, -dep + 0.9, W.BASE, W.BASE + 0.12, "Ground_Earth", bottom=False)
        # hedges and garden shrubs: Batch35 library instances (W.hedge_list), no stand-in blobs here
    # B05's yard behind the cafe, between the rear range and B06's garden wall
    m.prism([(10.5, 10.4), (10.73, 10.4), (10.73, 12.95), (10.5, 12.95)], W.BASE, 1.8, "Brick_RedBrown",
            top="Stone_Dressed", bottom=False)
    m.prism([(4.0, 10.4), (10.5, 10.4), (10.5, 13.0), (4.0, 13.8)], W.BASE, W.BASE + 0.1, "Concrete_Slab", bottom=False)
    m.obox(8.6, 12.0, W.BASE, 2.0, 1.0, 0.75, 8.0, "Timber_Painted_Dark", bottom=False)
    m.hull([(x, y, z) for x in (7.5, 9.7) for y, z in ((2.0, 11.15), (2.1, 11.15), (2.25, 12.85), (2.35, 12.85))],
           lambda n: "Roof_Felt")
    for x, z in ((5.3, 11.0), (6.1, 11.0)):
        m.obox(x, z, W.BASE, 1.05, 0.33, 0.36, 0.0, "Plastic_Dark" if False else "Timber_Painted_Dark", bottom=False)
    # round 3: a row of brick lock-up garages and workshops against the lane wall, between the lane and the railway
    # bank, south of the lane row (fills the ground behind the gardens seen from the corner and the yard)
    fr = Frame(W.P0(0.0, W.WALL_T), (math.sin(W.BEAR0), math.cos(W.BEAR0)))    # a along the lane, d west
    s = 12.0
    k = 0
    while s < W.LANE_ROW_S[0] - 3.0:
        w = 3.0 if k % 5 else 4.4
        dep = 5.6 if k % 5 else 6.4
        if all(abs(W.ST(*fr.w(a, -dd))[1]) > 8.5 for a in (s, s + w) for dd in (0.1, dep)):
            ht = 2.5 if k % 5 else 3.4
            fr.box(m, s, s + w - 0.05, -dep, -0.1, W.BASE, ht, "Brick_RedBrown", bottom=False)
            m.hull([fr.p(a, y, dd) for a in (s - 0.05, s + w) for y, dd in ((ht + 0.25, -0.0), (ht + 0.33, -0.0),
                                                                           (ht - 0.05, -dep - 0.25), (ht + 0.03, -dep - 0.25))],
                   lambda n: "Roof_Felt")
            fr.box(m, s + 0.25, s + w - 0.3, -dep - 0.06, -dep + 0.02, W.BASE, 2.1, "Timber_Painted_Dark")
        s += w
        k += 1


def outbuilding(m):
    """K08: old brick stable across the lane ends of B10's and B11's gardens: slate roof, gable to the south"""
    P = {p["id"]: p for p in W.plots()}
    p = P[OUTBUILDING["plots"][0]]
    fr = Frame(p["back"][0], p["u"])
    dep = min(p["depth"])
    a0, a1 = OUTBUILDING["a"]
    d0, d1 = -dep + OUTBUILDING["d_from_end"][0], -dep + OUTBUILDING["d_from_end"][1]
    ev, ridge = OUTBUILDING["eaves"], OUTBUILDING["ridge"]
    # west wall to the gardens with a door and a window (outward +d), the rest as a body
    ops = [(1.2, 2.2, 0.0, 2.05, "door"), (4.2, 5.4, 0.9, 2.0, "window")]
    fw = Frame(fr.w(a0, d1), fr.ua)
    facade(m, fw, 0.0, a1 - a0, W.BASE, ev, 0.0, 1, ops, "Brick_RedBrown", thick=0.25)
    fr.box(m, a0, a1, d0, d1 - 0.25, W.BASE, ev, "Brick_RedBrown")
    # gables (along d), the roof with its ridge along a
    pts = []
    for a in (a0 - 0.15, a1 + 0.15):
        pts += [fr.p(a, ev - 0.08, d0 - 0.25), fr.p(a, ev - 0.08, d1 + 0.25), fr.p(a, ridge, (d0 + d1) / 2)]
    m.hull(pts, lambda n: "Slate_Roof" if abs(n[1]) > 0.3 else "Brick_RedBrown")
    fr.box(m, a0 - 0.15, a1 + 0.15, (d0 + d1) / 2 - 0.13, (d0 + d1) / 2 + 0.13, ridge - 0.06, ridge + 0.1, "Clay_Ridge")
    for a in (a0, a1):
        m.hull([fr.p(a + s, y, dd) for s in (-0.04, 0.04) for y, dd in ((ev, d0), (ev, d1), (ridge - 0.05, (d0 + d1) / 2))],
               lambda n: "Brick_RedBrown")
    # south gable: a loft door under the apex
    am = a0
    fr.box(m, am - 0.06, am + 0.02, (d0 + d1) / 2 - 0.5, (d0 + d1) / 2 + 0.5, ev - 0.2, ev + 1.0, "Timber_Painted_Dark")
    chimney(m, fr, a1 - 0.6, (d0 + d1) / 2, ridge - 1.0, ridge + 0.7, pots=1, along="a", seed=4)

# ---------------------------------------------------------------- trees (instances; origin at the trunk foot)

def broadleaf(m, seed, height, crown, trunk_r, slots, branches=5, extra_blobs=2, bare=0.0, subdiv=1, lean=0.0,
              twig_blobs=True):
    """trunk, main branches, foliage masses; `bare` is the share of branch ends left without leaves"""
    m.recentre = False
    rnd = random.Random(seed)
    fork = height * rnd.uniform(0.22, 0.28)
    top = (lean * 0.5, fork, 0.0)
    m.cyl((0, -0.4, 0), top, trunk_r, "Bark", segs=7, r1=trunk_r * 0.72)
    ends = []
    for i in range(branches):
        ang = 2 * math.pi * i / branches + rnd.uniform(-0.35, 0.35)
        elev = math.radians(rnd.uniform(38, 62))
        L = (height - fork) * rnd.uniform(0.75, 0.95) / math.sin(elev) * 0.8
        L = min(L, crown * 0.45 / max(0.3, math.cos(elev)))
        e = (top[0] + math.cos(ang) * math.cos(elev) * L, fork + math.sin(elev) * L, math.sin(ang) * math.cos(elev) * L)
        m.cyl(top, e, trunk_r * 0.5, "Bark", segs=5, r1=trunk_r * 0.16)
        mid = tuple(top[j] + (e[j] - top[j]) * 0.55 for j in range(3))
        for sgn in (-1, 1):
            a2 = ang + sgn * rnd.uniform(0.5, 0.9)
            tw = (mid[0] + math.cos(a2) * L * 0.4, mid[1] + L * rnd.uniform(0.25, 0.4), mid[2] + math.sin(a2) * L * 0.4)
            m.cyl(mid, tw, trunk_r * 0.2, "Bark", segs=4, r1=trunk_r * 0.06, caps=False)
            if twig_blobs:
                ends.append((tw, True))
        ends.append((e, False))
    rnd.shuffle(ends)
    nbare = int(len(ends) * bare)
    for idx, (e, small) in enumerate(ends):
        if idx < nbare:
            continue
        r = crown * (rnd.uniform(0.2, 0.27) * (0.85 if small else 1.0) if twig_blobs else rnd.uniform(0.3, 0.36))
        c = (e[0], e[1] + r * 0.15, e[2])
        m.blob(c, (r, r * 0.78, r), slots[idx % len(slots)], subdiv=subdiv, seed=seed * 100 + idx,
               rough=0.12 if subdiv > 1 else 0.16)
    # inner crown mass: hides the bare middle when the tree is seen from above
    ri = crown * 0.4
    m.blob((top[0], fork + (height - fork) * 0.44, 0.0), (ri, (height - fork) * 0.42, ri), slots[0], subdiv=subdiv,
           seed=seed * 13, rough=0.1, flat_bottom=0.7)
    for j in range(extra_blobs):
        r = crown * rnd.uniform(0.26, 0.32)
        c = (top[0] + rnd.uniform(-1, 1) * crown * 0.15, height - r * 0.75, rnd.uniform(-1, 1) * crown * 0.15)
        m.blob(c, (r, r * 0.7, r), slots[j % len(slots)], subdiv=subdiv, seed=seed * 7 + j, rough=0.2)


def bare_tree(m, seed, height, trunk_r):
    """K03: a bare tree, branches only, four orders"""
    m.recentre = False
    rnd = random.Random(seed)

    def grow(p, dirv, L, r, depth):
        e = (p[0] + dirv[0] * L, p[1] + dirv[1] * L, p[2] + dirv[2] * L)
        m.cyl(p, e, r, "Bark", segs=5 if depth > 2 else 4, r1=r * 0.65, caps=depth > 2)
        if depth == 0:
            return
        n = 3 if depth > 1 else 2
        for i in range(n):
            ang = rnd.uniform(0, 2 * math.pi)
            spread = rnd.uniform(0.35, 0.75)
            d = (dirv[0] + math.cos(ang) * spread, dirv[1] + rnd.uniform(0.05, 0.35), dirv[2] + math.sin(ang) * spread)
            l = math.sqrt(sum(c * c for c in d))
            d = tuple(c / l for c in d)
            start = tuple(p[j] + (e[j] - p[j]) * rnd.uniform(0.65, 1.0) for j in range(3))
            grow(start, d, L * rnd.uniform(0.6, 0.75), r * 0.62, depth - 1)

    trunk_top = (0, height * 0.3, 0)
    m.cyl((0, -0.4, 0), trunk_top, trunk_r, "Bark", segs=7, r1=trunk_r * 0.8)
    for i in range(4):
        ang = 2 * math.pi * i / 4 + rnd.uniform(-0.3, 0.3)
        d = (math.cos(ang) * 0.55, 0.85, math.sin(ang) * 0.55)
        l = math.sqrt(sum(c * c for c in d))
        grow(trunk_top, tuple(c / l for c in d), height * 0.34, trunk_r * 0.55, 3)


def bush(m, seed, slots, size=1.0):
    m.recentre = False
    rnd = random.Random(seed)
    for i in range(3):
        c = (rnd.uniform(-0.8, 0.8) * size, (0.6 + rnd.uniform(0, 0.4)) * size, rnd.uniform(-0.8, 0.8) * size)
        m.blob(c, (1.2 * size, 0.95 * size, 1.1 * size), slots[i % len(slots)], subdiv=1, seed=seed + i, rough=0.28)


def lamp(m):
    """street lamp: cast-iron column and lantern, the glazing lit at night"""
    m.recentre = False
    m.cyl((0, -0.3, 0), (0, 0.6, 0), 0.13, "Cast_Iron_Black", segs=8, r1=0.09)
    m.cyl((0, 0.6, 0), (0, 3.95, 0), 0.07, "Cast_Iron_Black", segs=8, r1=0.055)
    m.obox(0, 0, 3.95, 4.05, 0.2, 0.2, 45, "Cast_Iron_Black")
    m.obox(0, 0, 4.05, 4.5, 0.15, 0.15, 45, "Emit_Lamp_Warm")
    for a in (0, 90, 180, 270):
        x, z = 0.2 * math.sin(math.radians(a + 45)), 0.2 * math.cos(math.radians(a + 45))
        m.obox(x * 0.9, z * 0.9, 4.05, 4.5, 0.02, 0.02, 45, "Cast_Iron_Black")
    m.hull([(0.23 * math.sin(math.radians(a)), 4.5, 0.23 * math.cos(math.radians(a))) for a in range(45, 360, 90)] +
           [(0, 4.8, 0)], lambda n: "Cast_Iron_Black")


# ---------------------------------------------------------------- K01 church

def church(m):
    cx, cz = W.CHURCH["pos"]
    g = W.Hg(cx, cz) - 0.5
    fr = Frame((cx, cz), (1.0, 0.0))                 # a east, d north
    st, sl = "Stone_Dressed", "Slate_Roof"
    # nave and chancel (west of the tower), porch on the south side
    fr.box(m, -22.0, 0.0, -5.0, 5.0, g, g + 9.5, st, bottom=False)
    gable_roof(m, fr, -22.0, 0.0, -5.0, 5.0, g + 9.5, g + 16.0, st, over_d=0.35, over_a=0.2, ridge_tiles=False)
    fr.box(m, -29.0, -22.0, -3.6, 3.6, g, g + 7.5, st, bottom=False)
    gable_roof(m, fr, -29.2, -22.0, -3.6, 3.6, g + 7.5, g + 11.8, st, over_d=0.3, ridge_tiles=False)
    fr.box(m, -14.5, -11.0, -8.0, -5.0, g, g + 3.8, st, bottom=False)
    pts = []
    for d in (-8.2, -5.0):
        pts += [fr.p(-14.7, g + 3.7, d), fr.p(-10.8, g + 3.7, d), fr.p(-12.75, g + 5.6, d)]
    m.hull(pts, lambda n: sl if abs(n[1]) > 0.3 else st)
    for i in range(5):
        a = -20.0 + i * 4.2
        for sgn in (-1, 1):
            if sgn < 0 and -15.0 < a < -10.5:
                continue
            fr.box(m, a - 0.35, a + 0.35, sgn * 5.0 - 0.7 if sgn < 0 else 5.0, sgn * 5.0 + 0.7 if sgn > 0 else -5.0, g, g + 6.5, st, bottom=False)
            fr.box(m, a + 1.6, a + 2.8, sgn * 5.03 - 0.02, sgn * 5.03 + 0.02, g + 3.0, g + 7.6, "Glass_Window")
    fr.box(m, -29.03, -28.97, -0.8, 0.8, g + 2.5, g + 6.0, "Glass_Window")
    # tower: buttressed, string courses, belfry openings, parapet, pinnacles, octagonal spire to 46 m
    t0, t1, h = 0.0, 7.0, 25.0
    fr.box(m, t0, t1, -3.5, 3.5, g, g + h, st, bottom=False)
    for a in (t0, t1):
        for dd in (-3.5, 3.5):
            fr.box(m, a - 0.55, a + 0.55, dd - 0.55, dd + 0.55, g, g + 15.0, st, bottom=False)
            fr.box(m, a - 0.4, a + 0.4, dd - 0.4, dd + 0.4, g + 15.0, g + 19.5, st)
    for y in (9.5, 17.0, 24.0):
        fr.box(m, t0 - 0.12, t1 + 0.12, -3.62, 3.62, g + y, g + y + 0.3, "Stone_Dressed")
    for face in range(4):
        for k in (-0.75, 0.75):
            if face < 2:
                a = t0 if face == 0 else t1
                fr.box(m, a - 0.03, a + 0.03, k - 0.4, k + 0.4, g + 19.0, g + 22.6, "Glass_Window")
            else:
                dd = -3.5 if face == 2 else 3.5
                fr.box(m, 3.5 + k - 0.4, 3.5 + k + 0.4, dd - 0.03, dd + 0.03, g + 19.0, g + 22.6, "Glass_Window")
    fr.box(m, t0 - 0.1, t1 + 0.1, -3.6, 3.6, g + h, g + h + 1.1, st)
    for a in (t0 + 0.2, t1 - 0.2):
        for dd in (-3.3, 3.3):
            x, z = fr.w(a, dd)
            m.cyl((x, g + h + 1.1, z), (x, g + h + 4.6, z), 0.42, "Stone_Dressed", segs=8, r1=0.04)
    x, z = fr.w(3.5, 0.0)
    m.cyl((x, g + h + 0.2, z), (x, g + 46.0 + 0.5, z), 3.05, "Stone_Dressed", segs=8, r1=0.06)
    m.cyl((x, g + 46.4, z), (x, g + 47.4, z), 0.04, "Cast_Iron_Black", segs=4)
    # built at the JSON's 46 m, then scaled about its foot: far down in the valley the concept shows a small church
    # whose spire just reaches the top of the frame
    k = W.CHURCH_SCALE
    for v in m.bm.verts:
        v.co.x = cx + (v.co.x - cx) * k
        v.co.y = cz + (v.co.y - cz) * k
        v.co.z = g + (v.co.z - g) * k
    tx, tz = fr.w(3.5, 0.0)
    m.cyl((cx + (tx - cx) * k, g + 46.4 * k, cz + (tz - cz) * k), (cx + (tx - cx) * k, g + 46.4 * k + 1.2, cz + (tz - cz) * k),
          0.05, "Cast_Iron_Black", segs=4)


# ---------------------------------------------------------------- K11 wooded horizon

# A low, flat tree line (no hills): two rings round the block on level ground, crowns 6.5 to 11 m.
HORIZON = [  # centre, radius, from, to (degrees), crown height min, max, seed, kind
    ("block", 300.0, -112.0, 192.0, 6.5, 9.5, 11, "ring"),
    ("block", 362.0, -112.0, 192.0, 7.5, 11.0, 23, "ring"),
]


def horizon(m):
    """irregular bands of tree crowns with a few roof groups, wandering a little in plan, on the ground under them"""
    for where, R0, th0, th1, hmin, hmax, seed, kind in HORIZON:
        rnd = random.Random(seed)
        ph1, ph2 = rnd.uniform(0, 6), rnd.uniform(0, 6)
        cen = W.CENTRE if where == "block" else W.CAM
        step = 0.6 if where == "block" else 0.18
        cols = []
        th = th0
        while th <= th1:
            cols.append(th)
            th += step
        prof = []
        while len(prof) < len(cols):
            kind_c = "roof" if rnd.random() < 0.12 else "tree"
            n = rnd.randint(3, 8) if where == "block" else rnd.randint(2, 5)
            hc = rnd.uniform(hmin, hmax)
            base = hmin * 0.7
            for j in range(n):
                f = (j + 0.5) / n
                if kind_c == "tree":
                    y = base + (hc - base) * (1 - (2 * f - 1) ** 2) ** 0.3 + rnd.uniform(-0.25, 0.25)
                    sl = "Foliage_Autumn" if rnd.random() < 0.35 else "Foliage_Green"
                else:
                    y = hmin * 0.6 + (1.2 if (j % 3 == 1) else 0.3)
                    sl = "Slate_Roof"
                prof.append((y, sl))
        segs, cur = [], []
        for k, th in enumerate(cols):
            a = math.radians(th)
            R = R0 + (12.0 if where == "block" else 8.0) * math.sin(3.1 * a + ph1) + 5.0 * math.sin(7.7 * a + ph2)
            x, z = cen[0] + math.sin(a) * R, cen[1] + math.cos(a) * R
            if where == "block":
                keep = 1.0
            else:
                keep = 1.0 if W.in_land(x, z) else 0.0
            if keep < 0.15:
                if len(cur) > 1:
                    segs.append(cur)
                cur = []
                continue
            cur.append((th, R, prof[k][0] * (0.5 + 0.5 * keep), prof[k][1]))
        if len(cur) > 1:
            segs.append(cur)
        for seg in segs:
            rows = []
            for th, R, hgt, sl in seg:
                a = math.radians(th)
                pts = []
                for dr in (-1.6, 1.6):
                    x, z = cen[0] + math.sin(a) * (R + dr), cen[1] + math.cos(a) * (R + dr)
                    pts.append((x, z, W.Hg(x, z)))
                gy = min(p[2] for p in pts)
                top = gy + hgt
                rows.append([m.V((pts[0][0], gy - 3.0, pts[0][1])), m.V((pts[0][0], top, pts[0][1])),
                             m.V((pts[1][0], top, pts[1][1])), m.V((pts[1][0], gy - 3.0, pts[1][1]))])

            def orient(f, want):
                f.normal_update()
                if f.normal.dot(want) < 0:
                    f.normal_flip()

            for k in range(len(rows) - 1):
                r0, r1 = rows[k], rows[k + 1]
                sl = m.slot(seg[k][3])
                c = (r0[0].co + r1[3].co) / 2
                radial = Vector((c.x - cen[0], c.y - cen[1], 0.0)).normalized()
                for (a, b), want in (((0, 1), -radial), ((1, 2), Vector((0, 0, 1))), ((2, 3), radial)):
                    f = m.bm.faces.new((r0[a], r0[b], r1[b], r1[a]))
                    f.material_index = sl
                    orient(f, want)
            for r, k in ((rows[0], 0), (rows[-1], len(rows) - 1)):
                f = m.bm.faces.new(r)
                f.material_index = m.slot("Foliage_Green")
                a = math.radians(seg[k][0])
                tang = Vector((math.cos(a), -math.sin(a), 0.0))
                orient(f, -tang if k == 0 else tang)
