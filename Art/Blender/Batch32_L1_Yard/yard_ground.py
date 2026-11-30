"""Batch 32 models: the clutter under the stair (P43) and the yard ground (G13) with its Wet vertex colour mask."""

import math
import random

from mathutils import Matrix, Vector

from yardlib import L, annulus, fface, lbar, lbox, lcyl, local_model, model
from drylib import shapes as SH

TIMBER = "Timber_Pallet"


# ---------------------------------------------------------------- P43 clutter

def pallet(m, x0, z0):
    """EUR pallet 0.8 x 1.2 x 0.144 lying flat, long side along level z."""
    xs = ((x0, x0 + 0.10), (x0 + 0.3275, x0 + 0.4725), (x0 + 0.70, x0 + 0.80))
    zs = ((z0, z0 + 0.145), (z0 + 0.5275, z0 + 0.6725), (z0 + 1.055, z0 + 1.20))
    for a, b in xs:
        lbox(m, a, b, 0.0, 0.022, z0, z0 + 1.2, TIMBER, bevel=0.002)
        for c, d in zs:
            lbox(m, a, b, 0.022, 0.100, c, d, TIMBER, bevel=0.003)
    for c, d in zs:
        lbox(m, x0, x0 + 0.8, 0.100, 0.122, c, d, TIMBER, bevel=0.002)
    x = x0
    for w in (0.145, 0.10, 0.145, 0.10, 0.145):
        lbox(m, x, x + w, 0.122, 0.144, z0, z0 + 1.2, TIMBER, bevel=0.002)
        x += w + 0.04125


def sack(m, c, length, width, height, yaw, seed):
    """A filled woven sack lying on its side, slumped, its neck tied at one end."""
    rnd = random.Random(seed)
    nu, nv = 16, 11
    ca, sa = math.cos(yaw), math.sin(yaw)
    lumps = [rnd.uniform(-0.05, 0.05) for _ in range(nu * nv)]

    def point(i, k):
        t = -1 + 2 * i / (nv - 1)
        s = max(0.05, (1 - abs(t) ** 3.5) ** 0.3)
        th = 2 * math.pi * k / nu
        cx, sy = math.cos(th), math.sin(th)
        x = 0.5 * width * s * math.copysign(abs(cx) ** 0.55, cx) * (1 + 0.15 * (1 - (sy + 1) / 2))
        y = height * (0.5 + 0.5 * math.copysign(abs(sy) ** 0.7, sy)) * (0.35 + 0.65 * s)
        bump = 1 + lumps[i * nu + k] * (1 if 0 < i < nv - 1 else 0)
        x *= bump
        y = y * bump if sy > -0.2 else y
        u = t * length / 2
        lx = c[0] + x * ca + u * sa
        lz = c[2] - x * sa + u * ca
        return Vector(L(lx, c[1] + y, lz))

    SH.tube(m, point, nu, nv, "Fabric_Sack")
    # tied neck
    end = point(nv - 1, 0) * 0 + Vector(L(c[0] + (length / 2) * sa, c[1] + height * 0.45, c[2] + (length / 2) * ca))
    tip = end + Vector(L(0.10 * sa, 0.03, 0.10 * ca))
    SH.sweep(m, [end, tip], [(0.03 * math.cos(2 * math.pi * k / 6), 0.03 * math.sin(2 * math.pi * k / 6))
                             for k in range(6)], "Fabric_Sack", up=(0, 0, 1))


def bike_frame(m, bb_x, bb_z, lean):
    """An old diamond-frame bicycle without its front wheel, resting on its rear wheel and fork tips, leaning `lean`
    radians from vertical towards -x. Frame plane coordinates (u forward along level +z, v up the plane)."""
    pts = {"BB": (0.0, 0.0), "R": (-0.41, 0.05), "S": (-0.12, 0.55), "H": (0.45, 0.50), "Hb": (0.48, 0.36),
           "F": (0.60, 0.05), "St": (0.43, 0.62), "Sp": (-0.15, 0.68)}
    rw = 0.33
    ang = -math.asin(rw / math.dist(pts["R"], pts["F"]))
    rx, rv = pts["R"]
    ca, sa = math.cos(ang), math.sin(ang)
    P = {k: (rx + (u - rx) * ca - (v - rv) * sa, rv + (u - rx) * sa + (v - rv) * ca) for k, (u, v) in pts.items()}
    base_v = rw - P["R"][1]
    up = Vector((-math.sin(lean), 0.0, math.cos(lean)))            # level (x, ., y) of the plane's v
    nrm = Vector((math.cos(lean), 0.0, math.sin(lean)))

    def W(key, w=0.0, du=0.0, dv=0.0):
        u, v = P[key] if isinstance(key, str) else key
        u, v = u + du, v + dv + base_v
        x = bb_x + up.x * v + nrm.x * w
        y = up.z * v + nrm.z * w
        return (x, y, bb_z + u - P["BB"][0])

    S = "Steel_Painted"
    tubes = [("BB", "S", 0, 0.015), ("S", "H", 0, 0.014), ("BB", "Hb", 0, 0.017), ("Hb", "H", 0, 0.018),
             ("H", "St", 0, 0.012), ("S", "Sp", 0, 0.012)]
    for a, b, w, r in tubes:
        lcyl(m, W(a, w), W(b, w), r, S, segs=8)
    for w in (-0.05, 0.05):
        lcyl(m, W("S", w * 0.3), W("R", w), 0.009, S, segs=6)
        lcyl(m, W("BB", w * 0.6), W("R", w), 0.010, S, segs=6)
        lcyl(m, W("Hb", w * 0.4), W("F", w), 0.012, S, segs=6)
    lcyl(m, W("St", -0.22), W("St", 0.22), 0.011, "Stainless_Brushed", segs=8)
    lcyl(m, W("BB", -0.07), W("BB", 0.07), 0.02, "Stainless_Brushed", segs=10)
    p0, p1 = Vector(L(*W("Sp", 0, -0.12, 0.0))), Vector(L(*W("Sp", 0, 0.12, 0.0)))
    m.bar(p0, p1, 0.12, 0.05, "Rubber_Smooth", up=tuple(Vector(L(up.x, up.z, 0.0))))
    # rear wheel: rim, tyre, hub and twelve spokes, in the frame plane
    c = Vector(L(*W("R")))
    ax = Vector(L(nrm.x, nrm.z, 0.0))
    annulus(m, c - ax * 0.012, ax, 0.290, 0.312, 0.024, "Stainless_Brushed", segs=28)
    annulus(m, c - ax * 0.016, ax, 0.312, rw, 0.032, "Rubber_Grip", segs=28)
    m.cyl(c - ax * 0.05, c + ax * 0.05, 0.022, "Stainless_Brushed", segs=8)
    e1 = Vector(L(*W("R", 0, 1.0, 0.0))) - c
    e1.normalize()
    e2 = ax.cross(e1)
    for k in range(12):
        a = 2 * math.pi * k / 12
        d = e1 * math.cos(a) + e2 * math.sin(a)
        side = ax * (0.03 if k % 2 else -0.03)
        m.cyl(c + side + d * 0.022, c + d * 0.29, 0.0018, "Stainless_Brushed", segs=4)


def build_clutter():
    m = model("SM_L1_Yard_Clutter", (11.0, 0.0, 3.4), kind="hero",
              role="L1 P43 clutter under the stair: pallet, sacks, flattened cardboard, crate, mop bucket, old bike")
    pallet(m, 10.56, 2.66)
    sack(m, (10.82, 0.144, 2.97), 0.50, 0.38, 0.26, 0.15, 3)
    sack(m, (10.98, 0.144, 3.42), 0.46, 0.34, 0.22, 1.25, 7)
    # crate (bottle crate) on the pallet's north end
    cx0, cx1, cz0, cz1 = 10.58, 10.88, 3.60, 3.86
    lbox(m, cx0, cx1, 0.144, 0.164, cz0, cz1, "Plastic_Red", bevel=0.003)
    for x in (cx0, cx1 - 0.02):
        for z in (cz0, cz1 - 0.02):
            lbox(m, x, x + 0.02, 0.164, 0.424, z, z + 0.02, "Plastic_Red", bevel=0.002)
    for y in (0.27, 0.40):
        lbox(m, cx0, cx1, y, y + 0.024, cz0, cz0 + 0.012, "Plastic_Red")
        lbox(m, cx0, cx1, y, y + 0.024, cz1 - 0.012, cz1, "Plastic_Red")
        lbox(m, cx0, cx0 + 0.012, y, y + 0.024, cz0, cz1, "Plastic_Red")
        lbox(m, cx1 - 0.012, cx1, y, y + 0.024, cz0, cz1, "Plastic_Red")
    # flattened cardboard: one sheet lying on the ground, one creased sheet leaning on the sacks
    lbar(m, (10.52, 0.004, 4.0), (11.02, 0.004, 4.08), 0.34, 0.006, "Cardboard_Wet", up=(0, 0, 1))
    lbar(m, (10.505, 0.01, 3.0), (10.585, 0.30, 3.02), 0.56, 0.006, "Cardboard_Wet", up=(1, 0, 0))
    lbar(m, (10.585, 0.30, 3.02), (10.64, 0.44, 3.04), 0.56, 0.006, "Cardboard_Wet", up=(1, 0, 0))
    # mop bucket with grey water, the mop leaning in it
    SH.lathe(m, [(0.0, 0.0), (0.125, 0.0), (0.15, 0.28), (0.138, 0.28), (0.115, 0.02), (0.0, 0.02)],
             "Plastic_Bucket_Yellow", segs=20, at=SH.frame(L(10.68, 0.0, 4.04), (1, 0, 0), (0, 1, 0)))
    SH.lathe(m, [(0.0, 0.0), (0.135, 0.0), (0.135, 0.004), (0.0, 0.004)], "Water_Canal", segs=20,
             at=SH.frame(L(10.68, 0.17, 4.04), (1, 0, 0), (0, 1, 0)))
    lbox(m, 10.56, 10.80, 0.28, 0.33, 4.12, 4.17, "Plastic_Bucket_Yellow", bevel=0.004)
    lcyl(m, (10.70, 0.08, 4.04), (10.98, 0.88, 3.98), 0.012, "Aluminium_Cast", segs=8)
    bike_frame(m, 11.40, 3.36, math.radians(27))
    m.footprint = None
    m.builder = "L1_block.json P43 box x 10.5 to 11.5, z 2.6 to 4.2, 0.9 m high"
    return m

# ---------------------------------------------------------------- G13 yard ground

G_PIVOT = (8.3, 0.0, 0.0)          # level: the polygon's south-west corner (side passage wall at the street line)
W, D = 4.5, 6.0                    # polygon x 8.3 to 12.8, z 0 to 6 (local x, y)
DRAIN = (1.5, 3.0)                 # local: level (9.8, 3.0)
DRAIN_H = 0.15
PUDDLES = [(1.5, 3.0, 0.75, 0.55), (2.95, 0.35, 0.45, 0.25), (3.95, 1.75, 0.30, 0.55), (0.45, 2.5, 0.35, 0.35),
           (2.1, 4.72, 0.75, 0.16), (1.05, 0.25, 0.4, 0.2)]


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _puddle(x, y):
    p = 0.0
    for cx, cy, rx, ry in PUDDLES:
        q = 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
        p = max(p, _smooth(q * 1.6))
    return p


def _vnoise(x, y, cell, seed):
    def h(i, j):
        n = math.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
        return n - math.floor(n)
    gx, gy = x / cell, y / cell
    i, j = math.floor(gx), math.floor(gy)
    fx, fy = _smooth(gx - i), _smooth(gy - j)
    a = h(i, j) * (1 - fx) + h(i + 1, j) * fx
    b = h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx
    return a * (1 - fy) + b * fy


def ground_height(x, y, slab):
    edge = min(x, W - x, y, D - y)
    s = _smooth(edge / 0.45)
    d = math.hypot(x - DRAIN[0], y - DRAIN[1])
    fall = -0.014 * max(0.0, 1 - d / 2.8) ** 1.5
    settle, tx, ty, xc, yc = slab
    h = fall + settle + tx * (x - xc) + ty * (y - yc) - 0.004 * _puddle(x, y)
    return min(0.0, s * h)


def wet_dirt(x, y, h):
    """Mask values at a local point: R wet (0 dry, 1 standing water), G dirt."""
    lx, lz = x + G_PIVOT[0], y + G_PIVOT[2]
    wet = 0.5 + 0.12 * (_vnoise(x, y, 0.7, 1) - 0.5)
    if 9.1 <= lx <= 12.8 and 4.85 <= lz <= 6.0:
        wet = 0.36 + 0.1 * _vnoise(x, y, 0.4, 2)
    if 4.62 <= lz <= 4.9 and 9.0 <= lx <= 12.8:
        wet = max(wet, 0.78)
    if x < 0.18 or x > W - 0.18 or y > D - 0.15:
        wet = max(wet, 0.66)
    wet = max(wet, min(1.0, 0.5 + (-h - 0.006) * 45))
    p = _puddle(x, y)
    if p > 0.12:
        wet = max(wet, 0.82 + 0.18 * p)
    dirt = 0.30 * _vnoise(x, y, 0.5, 3) + 0.15 * _vnoise(x, y, 0.13, 4)
    if 8.3 <= lx <= 10.9 and 0.4 <= lz <= 1.65:
        dirt = max(dirt, 0.45 + 0.3 * _vnoise(x, y, 0.25, 5))
    d = math.hypot(x - DRAIN[0], y - DRAIN[1])
    if d < 0.55:
        dirt = max(dirt, 0.75 * (1 - d / 0.55) + 0.2)
    if math.hypot(lx - 9.3, lz - 2.1) < 0.32:
        dirt = max(dirt, 0.85 * _smooth((0.32 - math.hypot(lx - 9.3, lz - 2.1)) / 0.12))
    if 11.85 <= lx <= 12.8 and 0.95 <= lz <= 1.5:
        dirt = max(dirt, 0.55 + 0.2 * _vnoise(x, y, 0.1, 6))
    if 10.45 <= lx <= 11.55 and 2.55 <= lz <= 4.25:
        dirt = max(dirt, 0.5)
    if x < 0.25 or x > W - 0.25 or y > D - 0.25:
        dirt = max(dirt, 0.38)
    return min(1.0, wet), min(1.0, dirt)

def build_ground():
    m = local_model("SM_L1_Yard_Ground", G_PIVOT, kind="architecture",
                    role="L1 G13 service yard: 1.2 m concrete slabs on joints, gully and grate, Wet mask R wet G dirt")
    S = "Concrete_Slab"
    J = 0.005
    rnd = random.Random(32)
    cols = [0.0, 1.2, 2.4, 3.6, W]
    rows = [0.0, 1.2, 2.4, 3.6, 4.8, D]
    m.box((0.0, 0.0, -0.10), (W, D, -0.012), S, skip=("-z",))
    hx0, hx1 = DRAIN[0] - DRAIN_H, DRAIN[0] + DRAIN_H
    hy0, hy1 = DRAIN[1] - DRAIN_H, DRAIN[1] + DRAIN_H
    hole_z = -0.06
    for ci in range(len(cols) - 1):
        for ri in range(len(rows) - 1):
            x0 = cols[ci] + (J if ci > 0 else 0.0)
            x1 = cols[ci + 1] - (J if ci < len(cols) - 2 else 0.0)
            y0 = rows[ri] + (J if ri > 0 else 0.0)
            y1 = rows[ri + 1] - (J if ri < len(rows) - 2 else 0.0)
            slab = (rnd.uniform(-0.0045, 0.001), rnd.uniform(-0.0025, 0.0025), rnd.uniform(-0.0025, 0.0025),
                    (x0 + x1) / 2, (y0 + y1) / 2)
            xs = [x0] + [k * 0.15 for k in range(1, 31) if x0 + 1e-6 < k * 0.15 < x1 - 1e-6] + [x1]
            ys = [y0] + [k * 0.15 for k in range(1, 41) if y0 + 1e-6 < k * 0.15 < y1 - 1e-6] + [y1]
            V = [[m._vert((x, y, ground_height(x, y, slab)), True) for y in ys] for x in xs]
            nx, ny = len(xs), len(ys)

            def hole(i, j):
                cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
                return hx0 < cx < hx1 and hy0 < cy < hy1

            for i in range(nx - 1):
                for j in range(ny - 1):
                    if hole(i, j):
                        for (di, dj, a, b) in ((-1, 0, V[i][j], V[i][j + 1]), (1, 0, V[i + 1][j], V[i + 1][j + 1]),
                                               (0, -1, V[i][j], V[i + 1][j]), (0, 1, V[i][j + 1], V[i + 1][j + 1])):
                            ii, jj = i + di, j + dj
                            if 0 <= ii < nx - 1 and 0 <= jj < ny - 1 and hole(ii, jj):
                                continue
                            a2 = m._vert((a.co.x, a.co.y, hole_z), True)
                            b2 = m._vert((b.co.x, b.co.y, hole_z), True)
                            fface(m, (a, b, b2, a2), S, (-di, -dj, 0.0))
                        continue
                    fface(m, (V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]), S, (0.0, 0.0, 1.0))
            sides = [([V[i][0] for i in range(nx)], (0, -1, 0)), ([V[i][-1] for i in range(nx)], (0, 1, 0)),
                     ([V[0][j] for j in range(ny)], (-1, 0, 0)), ([V[-1][j] for j in range(ny)], (1, 0, 0))]
            for edge, want in sides:
                low = [m._vert((v.co.x, v.co.y, -0.03), True) for v in edge]
                for k in range(len(edge) - 1):
                    fface(m, (edge[k], edge[k + 1], low[k + 1], low[k]), S, want)
            m.parts += 1
    hc = ground_height(DRAIN[0], DRAIN[1], (0, 0, 0, 0, 0)) - 0.002
    m.box((hx0, hy0, -0.10), (hx1, hy1, -0.068), "Water_Canal", skip=("-z",))
    I = "Cast_Iron_Black"
    for a, b, c, d in ((hx0, hx0 + 0.022, hy0, hy1), (hx1 - 0.022, hx1, hy0, hy1),
                       (hx0 + 0.022, hx1 - 0.022, hy0, hy0 + 0.022), (hx0 + 0.022, hx1 - 0.022, hy1 - 0.022, hy1)):
        m.box((a, c, hc - 0.035), (b, d, hc), I, bevel=0.001)
    for k in range(7):
        x = hx0 + 0.035 + k * 0.038
        m.box((x - 0.007, hy0 + 0.022, hc - 0.03), (x + 0.007, hy1 - 0.022, hc - 0.003), I)
    for y in (DRAIN[1] - 0.05, DRAIN[1] + 0.05):
        m.box((hx0 + 0.022, y - 0.006, hc - 0.03), (hx1 - 0.022, y + 0.006, hc - 0.006), I)
    m.footprint = None
    m.builder = "L1_block.json G13 polygon (8.3, 0) to (12.8, 6.0), top 0 at its edges"
    return m


def paint_wet_mask(obj):
    """The 'Wet' FLOAT_COLOR point attribute (streets convention, batch 25): R wet 0 dry to 1 standing water,
    G dirt, B 0, A 1."""
    me = obj.data
    attr = me.color_attributes.new("Wet", "FLOAT_COLOR", "POINT")
    stats = []
    for v, d in zip(me.vertices, attr.data):
        w, g = wet_dirt(v.co.x, v.co.y, v.co.z)
        d.color = (w, g, 0.0, 1.0)
        stats.append(w)
    me.color_attributes.active_color = attr
    me.color_attributes.render_color_index = me.color_attributes.active_color_index
    return {"vertices": len(stats), "wet_mean": round(sum(stats) / len(stats), 3),
            "standing_water_share": round(sum(1 for s in stats if s > 0.8) / len(stats), 3)}