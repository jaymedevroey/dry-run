"""B02 (side passage lean-to) and B03 (rear range): rendered shells with stone copings flush at the JSON tops, felt
roofs, the side door's stone surround and steel frame (O08), the fire exit's steel frame (O09), the stair window's
frame and upper sash (O10), conduits, downpipe. Level plan coordinates, pivot on the level origin."""

import math

from mathutils import Vector, noise

from drylib import kit_l1 as K
import jwlib as J
from jwlib import T, STONE, IRON

STEEL = "Steel_Painted_Secure"
GREY = "Paint_Enclosure_Grey"
MINERAL = "Roof_Felt_Mineral"
MOSS = "Moss_Roof"
B02_A, B02_B = (6.0, 0.0), (8.3, 0.0)
B03_A, B03_B = (3.6, 6.0), (12.8, 6.0)


def coping(top, wall_top):
    return [(-0.10, wall_top), (0.0, wall_top), (0.0, wall_top - 0.03), (0.05, wall_top - 0.03), (0.05, top),
            (-0.10, top)]


def steel_frame(m, o, reveal_y=(0.0, 0.10), stop="in", sill=None):
    """A pressed-steel door frame in the opening (facade frame): jambs and head 50 mm, the stop on the side the leaf
    closes against ('in': stop inside, the leaf opens out; 'out': stop outside, the leaf opens in)."""
    y0, y1 = reveal_y
    z0 = o.sill if sill is None else sill
    for x0, x1 in ((o.u, o.u + 0.05), (o.u1 - 0.05, o.u1)):
        m.box((x0, y0, z0), (x1, y1, o.head), STEEL, bevel=0.003)
    m.box((o.u + 0.05, y0, o.head - 0.05), (o.u1 - 0.05, y1, o.head), STEEL, bevel=0.003)
    sy = (0.075, 0.09) if stop == "in" else (0.01, 0.025)
    m.box((o.u + 0.05, sy[0], z0), (o.u + 0.065, sy[1], o.head - 0.05), STEEL)
    m.box((o.u1 - 0.065, sy[0], z0), (o.u1 - 0.05, sy[1], o.head - 0.05), STEEL)
    m.box((o.u + 0.05, sy[0], o.head - 0.065), (o.u1 - 0.05, sy[1], o.head - 0.05), STEEL)
    m.box((o.u + 0.05, y0, z0 - 0.005), (o.u1 - 0.05, y1, z0 + 0.012), "Stainless_Brushed")   # threshold plate


def conduit(m, pts, r=0.011):
    """A run of grey PVC conduit (facade frame points u, z at y = -0.02) with saddles every 0.5 m."""
    for a, b in zip(pts[:-1], pts[1:]):
        p0, p1 = Vector((a[0], -r - 0.002, a[1])), Vector((b[0], -r - 0.002, b[1]))
        m.cyl(p0, p1, r, GREY, segs=8)
        ln = (p1 - p0).length
        k = int(ln / 0.5)
        for i in range(1, k + 1):
            q = p0 + (p1 - p0) * (i / (k + 1))
            m.box((q.x - 0.012, -0.03, q.z - 0.01), (q.x + 0.012, 0.0, q.z + 0.01), GREY) if abs(p1.z - p0.z) > abs(
                p1.x - p0.x) else m.box((q.x - 0.01, -0.03, q.z - 0.012), (q.x + 0.01, 0.0, q.z + 0.012), GREY)


def build_b02(m, ops):
    o8 = K.opening_from_json(ops["O08"], B02_A, B02_B)
    with K.at(m, K.facade_frame(B02_A, B02_B)):
        K.wall(m, 2.3, 3.48, [o8], "render_buff", t=J.TW)
        K.plinth(m, 0.0, o8.u - 0.16, height=0.30, proj=0.03)
        K.plinth(m, o8.u1 + 0.16, 2.3, height=0.30, proj=0.03)
        bnd = 0.15
        for (bb, p) in ((bnd, 0.04), (0.04, 0.055)):
            m.box((o8.u - bb, -p, 0.0), (o8.u - 0.002, 0.02, o8.head + bb), STONE, bevel=0.006)
            m.box((o8.u1 + 0.002, -p, 0.0), (o8.u1 + bb, 0.02, o8.head + bb), STONE, bevel=0.006)
            m.box((o8.u - 0.002, -p, o8.head + 0.002), (o8.u1 + 0.002, 0.02, o8.head + bb), STONE, bevel=0.006)
        c = o8.u + o8.width / 2
        m.box((c - 0.07, -0.07, o8.head - 0.02), (c + 0.07, -0.02, o8.head + bnd + 0.04), STONE, bevel=0.006)
        m.box((o8.u - 0.03, -0.06, -0.02), (o8.u1 + 0.03, J.TW, 0.012), STONE, bevel=0.006)
        steel_frame(m, o8, stop="out", sill=0.012)
        # conduits: junction box P36 up to the bell box P34, meter box P35 down into the ground and up to the head
        conduit(m, [(0.2, 0.68), (0.2, 1.6), (0.35, 1.75), (0.35, 2.675)])
        conduit(m, [(0.35, 3.125), (0.35, 3.40)])
        conduit(m, [(1.95, -0.05), (1.95, 1.0)])
        conduit(m, [(1.95, 1.30), (1.95, 3.40)])
        conduit(m, [(0.2, -0.05), (0.2, 0.425)])
    with K.at(m, K.facade_frame(B02_B, (8.3, 6.0))):
        K.wall(m, 6.0, 3.48, [], "render_buff", t=J.TW)
        K.plinth(m, 0.0, 6.0, height=0.30, proj=0.03)
    J.mitred(m, [B02_A, B02_B, (8.3, 6.0)], [(0, -1), (1, 0)], coping(3.6, 3.48), STONE)
    # felt 0.1 m under the coping's top so the coping reads as a line round the roof; lead cover flashing against
    # B01's east wall, a felt upstand against the rear range
    top = 3.50
    J.prism(m, [(6.0, 0.05), (8.25, 0.05), (8.25, 6.0), (6.0, 6.0)], 3.2, top, "Roof_Felt")
    m.box((6.0, 0.05, top), (6.05, 6.0, 3.72), "Lead_Sheet")
    m.box((6.05, 5.93, top), (8.25, 6.0, 3.62), "Roof_Felt")
    m.box((6.05, 0.05, top), (8.25, 0.09, 3.56), "Roof_Felt")
    m.box((8.21, 0.09, top), (8.25, 5.93, 3.56), "Roof_Felt")
    dress_flat_roof(m, [(6.05, 0.09, 8.21, 5.93)], top, seed=2.0, along="y")
    return {"O08": {"u": o8.u, "width": o8.width, "head": o8.head}}


def build_b03(m, ops):
    o9 = K.opening_from_json(ops["O09"], B03_A, B03_B)
    o10 = K.opening_from_json(ops["O10"], B03_A, B03_B)
    wt = 6.28
    with K.at(m, K.facade_frame(B03_A, B03_B)):
        K.wall(m, 2.3, wt - 3.0, [], "render_buff", t=J.TW, z0=3.0, u0=2.4)    # 30-11: from the slab
        K.wall(m, 4.5, wt, [o9, o10], "render_buff", t=J.TW, u0=4.7)
        K.plinth(m, 4.7, 9.2, height=0.30, proj=0.03)
        # stair window: stone head and sill, frame and upper sash (the lower sash is its own model)
        m.box((o10.u - 0.08, -0.015, o10.head - 0.01), (o10.u1 + 0.08, J.TW, o10.head + 0.20), STONE, bevel=0.008)
        m.box((o10.u - 0.07, -0.06, o10.sill - 0.08), (o10.u1 + 0.07, 0.0, o10.sill + 0.012), STONE, bevel=0.008)
        m.box((o10.u, -0.001, o10.sill - 0.012), (o10.u1, T - 0.012, o10.sill + 0.012), STONE)
        # fire exit: steel frame (the leaf opens out onto the landing), a steel sill over the landing
        steel_frame(m, o9, stop="in", sill=o9.sill + 0.012)
        m.box((o9.u - 0.05, -0.08, o9.sill - 0.03), (o9.u1 + 0.05, 0.0, o9.sill + 0.012), "Galvanised")
        m.box((o9.u - 0.03, -0.05, o9.head), (o9.u1 + 0.03, 0.0, o9.head + 0.04), STONE, bevel=0.006)
        K.downpipe(m, 4.85, wt, 0.0, off=0.05)
        m.box((4.85 - 0.12, -0.25, wt - 0.32), (4.85 + 0.12, -0.03, wt - 0.12), IRON, bevel=0.006)   # hopper head
        m.box((4.85 - 0.04, -0.06, wt - 0.18), (4.85 + 0.04, 0.0, wt - 0.12), IRON)
    fp = [(3.6, 6.0), (12.8, 6.0), (12.8, 9.4), (10.8, 9.4), (10.8, 10.4), (8.4, 10.4), (8.4, 9.4), (3.6, 9.4)]
    for i in range(1, len(fp)):
        a, b = fp[i], fp[(i + 1) % len(fp)]
        ln = (Vector(b) - Vector(a)).length
        with K.at(m, K.facade_frame(a, b)):
            K.wall(m, ln, wt, [], "render_buff", t=J.TW)
    path = [(6.0, 6.0)] + fp[1:] + [fp[0]]
    J.mitred(m, path, [J.seg_normal(path[i], path[i + 1]) for i in range(len(path) - 1)], coping(6.4, wt), STONE)
    w = J.TW         # 30-11: the felt deck sits on the shells' masonry, over the interior's ceiling (6.2 to 6.22)
    J.prism(m, [(3.6 + w, 6.0), (6.0, 6.0), (6.0, 6.0 + w), (12.8 - w, 6.0 + w), (12.8 - w, 9.4 - w),
                (10.8 - w, 9.4 - w), (10.8 - w, 10.4 - w), (8.4 + w, 10.4 - w), (8.4 + w, 9.4 - w), (3.6 + w, 9.4 - w)],
            6.22, 6.3, "Roof_Felt")
    dress_flat_roof(m, [(3.75, 6.15, 12.65, 9.25), (8.55, 9.25, 10.65, 10.25)], 6.3, seed=7.0, along="x")
    return o9, o10


def _blob(m, cx, cy, r, z0, z1, slot, seed, n=12, sx=1.0, sy=1.0):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1.0 + 0.3 * noise.noise(Vector((math.cos(a) * 1.3 + seed, math.sin(a) * 1.3, seed)))
        pts.append((cx + math.cos(a) * r * k * sx, cy + math.sin(a) * r * k * sy))
    J.prism(m, pts, z0, z1, slot)


def dress_flat_roof(m, rects, top, seed=0.0, along="y"):
    """Mineral-surfaced cap sheet in rolls (lap lines in the dark base felt between them), dark bitumen repair
    patches, standing water in the low spots, moss along the upstands. rects: (x0, y0, x1, y1)."""
    z1 = top + 0.004
    for k, (x0, y0, x1, y1) in enumerate(rects):
        if along == "y":
            n = max(1, round((x1 - x0) / 0.95))
            w = (x1 - x0) / n
            for i in range(n):
                m.box((x0 + i * w + 0.012, y0, top), (x0 + (i + 1) * w - 0.012, y1, z1), MINERAL)
        else:
            n = max(1, round((y1 - y0) / 0.95))
            w = (y1 - y0) / n
            for i in range(n):
                m.box((x0, y0 + i * w + 0.012, top), (x1, y0 + (i + 1) * w - 0.012, z1), MINERAL)
        sx, sy = x1 - x0, y1 - y0
        rnd = lambda i, j: 0.5 + 0.5 * noise.noise(Vector((seed + i * 1.7, k * 3.1 + j * 2.3, 0.37)))
        for i in range(2):                                      # repair patches
            px, py = x0 + sx * (0.2 + 0.6 * rnd(i, 0)), y0 + sy * (0.2 + 0.6 * rnd(i, 1))
            hw, hh = 0.25 + 0.3 * rnd(i, 2), 0.2 + 0.35 * rnd(i, 3)
            m.box((max(x0, px - hw), max(y0, py - hh), z1), (min(x1, px + hw), min(y1, py + hh), z1 + 0.003),
                  "Roof_Felt")
        for i in range(3):                                      # puddles
            px, py = x0 + sx * (0.15 + 0.7 * rnd(i + 5, 0)), y0 + sy * (0.15 + 0.7 * rnd(i + 5, 1))
            r = 0.18 + 0.3 * rnd(i + 5, 2)
            r = min(r, 0.3 * min(sx, sy) / 1.4)
            rx, ry = r * 1.4 * 1.35, r * 0.8 * 1.35
            px = min(max(px, x0 + rx + 0.05), x1 - rx - 0.05)
            py = min(max(py, y0 + ry + 0.05), y1 - ry - 0.05)
            _blob(m, px, py, r, z1 - 0.001, z1 + 0.005, "Water_Canal", seed + i, sx=1.4, sy=0.8)
        for i in range(5):                                      # moss along the edges
            t = rnd(i + 11, 0)
            side = i % 4
            px, py = ((x0 + sx * t, y0 + 0.08), (x1 - 0.08, y0 + sy * t), (x0 + sx * t, y1 - 0.08),
                      (x0 + 0.08, y0 + sy * t))[side]
            _blob(m, px, py, 0.08 + 0.12 * rnd(i + 11, 1), z1 - 0.001, z1 + 0.012, MOSS, seed + 3 * i, n=10)
