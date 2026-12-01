"""Batch27 models: the west far bank of L1 (LEVEL_L1 12.1). Positions and sizes from docs/level/L1_block.json.

Level frame: x east, y up, z north (Unity). Blender authoring frame: (x, y, z) = level (x, z, y). Buildings, walls and
ground pieces are authored in world position and shifted to their pivot (plan centre of the footprint, on its base);
props (trees, boat, lamps, house) are authored about their own pivot and placed by placement.json.
"""

import math
import random

from mathutils import Matrix, Vector

from drylib import geo
import arch as A
from arch import (BRICK, STONE, SLATE, RIDGE, LEAD, TIMBER, GLASS, IRON, QUAY, AUTUMN, GREEN, BARK, WATER, E_WIN,
                  E_LAMP, BOAT_G, BOAT_M, CANVAS, GRAVEL, GRASS)

ZONE = "SM_L1_FarBankWest_"
Z0 = -1.6          # foot of the warehouse walls (towpath at -1.5)
ZE = 8.45          # top of the eaves walls (eaves 8.5)
ZG = 8.42          # gable wall corners
OVH = 0.35         # eaves overhang
VERGE = 0.25       # verge overhang at the gables
THICK = 0.18       # roof slab
FLOORS = [(-0.5, 1.3), (2.5, 4.2), (5.6, 7.2)]
HOIST_SILL = [1.8, 5.1]


class Placed:
    def __init__(self, model, id_, pos, yaw=0.0, scale=1.0, note=""):
        self.model, self.id, self.pos, self.yaw, self.scale, self.note = model, id_, pos, yaw, scale, note


def new(name, kind, pivot, ids, world=True):
    """pivot in level coordinates. world=True: the model is authored in world position and shifted to the pivot."""
    m = geo.Model(ZONE + name, kind=kind, role=", ".join(ids))
    m.pivot = pivot
    m.ids = ids
    if world:
        m.push(Matrix.Translation((-pivot[0], -pivot[2], -pivot[1])))
    return m


def rect(L, z0=Z0, ze=ZE):
    return [(0.0, z0), (L, z0), (L, ze), (0.0, ze)]


def gable(L, up, ridge, z0=Z0):
    return [(0.0, z0), (L, z0), (L, ZG), (up, ridge - 0.1), (0.0, ZG)]


def bays(us, doors=(), hoists=(), lit=(), w=1.05):
    ops = []
    for i, u in enumerate(us):
        for f, (v0, v1) in enumerate(FLOORS):
            if f == 0 and i in doors:
                ops.append(dict(u=u, w=2.0, v0=-1.5, v1=0.9, rise=0.4, kind="door"))
            elif f > 0 and i in hoists:
                s = HOIST_SILL[f - 1]
                ops.append(dict(u=u, w=1.5, v0=s, v1=s + 2.0, rise=0.25, kind="door"))
            else:
                ops.append(dict(u=u, w=w, v0=v0, v1=v1, rise=0.22, kind="win", lit=(i, f) in lit))
    return ops


def loft(u, lit=False):
    return dict(u=u, w=1.1, v0=8.75, v1=9.75, rise=0.2, kind="door")


def gable_roof_z(m, x_ridge, x_e, x_w, z_s, z_n, ridge=11.0, eaves=8.5):
    """Gabled roof, ridge along y (level z) at x_ridge; walls at x_e (east) and x_w (west); gables at z_s, z_n."""
    ke = (ridge - eaves) / (x_e - x_ridge)
    kw = (ridge - eaves) / (x_ridge - x_w)
    ys, yn = z_s - VERGE, z_n + VERGE
    he, hw = eaves - ke * OVH, eaves - kw * OVH
    A.slab(m, [(x_e + OVH, ys, he), (x_e + OVH, yn, he), (x_ridge, yn, ridge), (x_ridge, ys, ridge)], THICK, SLATE)
    A.slab(m, [(x_w - OVH, yn, hw), (x_w - OVH, ys, hw), (x_ridge, ys, ridge), (x_ridge, yn, ridge)], THICK, SLATE)
    m.bar((x_ridge, ys, ridge + 0.02), (x_ridge, yn, ridge + 0.02), 0.3, 0.16, RIDGE)


# ---------------------------------------------------------------- B20 corner warehouse

def b20():
    m = new("B20_CornerWarehouse", "architecture", (-28.0, -1.5, -30.0), ["B20"])
    # canal faces (inside of the L)
    A.facade(m, (-18.0, -29.5), (0, 1), rect(8.5), bays([1.4, 4.25, 7.1], doors={1}))
    A.eaves_dressing(m, (-18.0, -29.5), (0, 1), 8.5, 8.5, [0.3])
    A.facade(m, (-26.5, -29.5), (1, 0), rect(11.5), bays([1.45, 4.3, 7.2, 10.05], doors={1}, lit={(3, 1)}))
    A.eaves_dressing(m, (-26.5, -29.5), (1, 0), 11.5, 8.5, [11.2])
    # gables
    A.facade(m, (-18.0, -42.0), (1, 0), gable(12.5, 6.25, 11.0), bays([1.6, 4.7, 7.8, 10.9]) + [loft(6.25)])
    A.facade(m, (-26.5, -18.0), (0, 1), gable(11.5, 5.75, 11.0), bays([2.0, 5.75, 9.5]) + [loft(5.75)])
    # backs (never seen from the playable side)
    A.facade(m, (-38.0, -18.0), (-1, 0), rect(24.0), [])
    A.facade(m, (-38.0, -42.0), (0, -1), rect(20.0), [])
    # L roof: two gabled ranges, hip at the outer corner, valley at the inner one
    ks, kw = 2.5 / 6.25, 2.5 / 5.75
    hS = lambda z: 8.5 + ks * (z + 42.0)
    hN = lambda z: 8.5 + ks * (-29.5 - z)
    hW = lambda x: 8.5 + kw * (x + 38.0)
    hE = lambda x: 8.5 + kw * (-26.5 - x)
    o, g = OVH, VERGE
    C = (-32.25, -35.75, 11.0)
    OC = (-38.0 - o, -42.0 - o, (hS(-42.0 - o) + hW(-38.0 - o)) / 2)
    IC = (-26.5 + o, -29.5 + o, (hN(-29.5 + o) + hE(-26.5 + o)) / 2)
    A.slab(m, [OC, (-18.0 + g, -42.0 - o, hS(-42.0 - o)), (-18.0 + g, -35.75, 11.0), C], THICK, SLATE)
    A.slab(m, [(-38.0 - o, -18.0 + g, hW(-38.0 - o)), OC, C, (-32.25, -18.0 + g, 11.0)], THICK, SLATE)
    A.slab(m, [(-18.0 + g, -29.5 + o, hN(-29.5 + o)), IC, C, (-18.0 + g, -35.75, 11.0)], THICK, SLATE)
    A.slab(m, [IC, (-26.5 + o, -18.0 + g, hE(-26.5 + o)), (-32.25, -18.0 + g, 11.0), C], THICK, SLATE)
    up = lambda p, d=0.03: (p[0], p[1], p[2] + d)
    m.bar(up(C), (-18.0 + g, -35.75, 11.03), 0.3, 0.16, RIDGE)
    m.bar(up(C), (-32.25, -18.0 + g, 11.03), 0.3, 0.16, RIDGE)
    m.bar(up(OC), up(C), 0.3, 0.16, RIDGE)
    m.bar(up(IC, 0.01), up(C, 0.01), 0.4, 0.04, LEAD)
    dn = Vector((0, -6.25, 2.5)).normalized()
    for a in (2.6, 5.6):
        A.rooflight(m, (-18.0, -29.5, 8.5), (-1, 0, 0), dn, 1.3, a)
    de = Vector((-5.75, 0, 2.5)).normalized()
    for a in (4.4, 8.6):
        A.rooflight(m, (-26.5, -29.5, 8.5), (0, 1, 0), de, 1.3, a)
    # yard between the warehouses (behind P78): gravel floor and a back wall so the gap ends on brick
    m.box((-33.6, -17.98, -1.75), (-26.9, -14.02, -1.5), GRAVEL)
    # a three-storey link block across the back of the yard, joining the two warehouses: the gap between the gables
    # ends on brick and slate up to 9.6 m (seen from the jeweller's first floor over P78)
    yard = [dict(u=2.0, w=1.8, v0=-1.5, v1=0.8, rise=0.35, kind="door")]
    yard += [dict(u=2.0, w=1.0, v0=v0, v1=v1, rise=0.2, kind="win", lit=False) for v0, v1 in ((2.5, 4.0), (5.6, 7.0))]
    A.facade(m, (-33.6, -18.0), (1, 0), rect(4.0, Z0, 8.0), yard)
    A.eaves_dressing(m, (-33.6, -18.0), (1, 0), 4.0, 8.05, [3.7])
    A.slab(m, [(-33.25, -18.0, 7.92), (-33.25, -14.0, 7.92), (-38.0, -14.0, 9.6), (-38.0, -18.0, 9.6)], THICK, SLATE)
    m.box((-38.0, -18.0, -1.6), (-37.6, -14.0, 9.5), BRICK)
    return m


# ---------------------------------------------------------------- B21 hoist warehouse

B21_US = [1.625 + 3.25 * i for i in range(8)]
B21_DOORS = {1, 3, 6}
B21_HOISTS = {3, 6}


def b21():
    m = new("B21_HoistWarehouse", "architecture", (-32.25, -1.5, -1.0), ["B21", "O62"])
    A.facade(m, (-26.5, -14.0), (1, 0), rect(26.0),
             bays(B21_US, doors=B21_DOORS, hoists=B21_HOISTS, lit={(0, 1), (4, 2), (7, 0)}))
    A.eaves_dressing(m, (-26.5, -14.0), (1, 0), 26.0, 8.5, [0.3, 13.0, 25.7])
    A.facade(m, (-38.0, -14.0), (0, -1), gable(11.5, 5.7, 11.0), bays([2.0, 5.7, 9.4]) + [loft(5.7)])
    A.facade(m, (-26.5, 12.0), (0, 1), gable(11.5, 5.8, 11.0), bays([2.0, 5.8, 9.6], lit={(1, 2)}) + [loft(5.8)])
    A.facade(m, (-38.0, 12.0), (-1, 0), rect(26.0), [])
    gable_roof_z(m, -32.3, -26.5, -38.0, -14.0, 12.0)
    de = Vector((-5.8, 0, 2.5)).normalized()
    for a in (4.5, 16.0, 24.0):
        A.rooflight(m, (-26.5, -14.0, 8.5), (0, 1, 0), de, 1.3, a)
    A.chimney(m, -32.3, 10.6, 1.2, 0.8, 10.0, 12.6, 2)
    # hoist beams (two): a beam out of the roof over each hoist column, a raking brace from the wall, a pulley,
    # a rope and a hook
    for i in sorted(B21_HOISTS):
        zc = -14.0 + B21_US[i]
        m.box((-27.6, zc - 0.16, 8.75), (-24.0, zc + 0.16, 9.07), TIMBER, bevel=0.01)
        m.bar((-26.5, zc, 6.25), (-24.45, zc, 8.8), 0.24, 0.24, TIMBER)
        m.box((-26.56, zc - 0.22, 6.0), (-26.48, zc + 0.22, 6.5), IRON)
        for x in (-24.9, -26.1):
            m.box((x - 0.06, zc - 0.18, 8.72), (x + 0.06, zc + 0.18, 9.1), IRON)
        m.cyl((-24.25, zc - 0.07, 8.6), (-24.25, zc + 0.07, 8.6), 0.2, TIMBER, segs=10)
        m.box((-24.3, zc - 0.09, 8.6), (-24.2, zc + 0.09, 8.75), IRON)
        m.cyl((-24.05, zc, 8.6), (-24.05, zc, 6.6), 0.02, CANVAS, segs=5)
        m.cyl((-24.45, zc, 8.6), (-24.45, zc, 7.4), 0.02, CANVAS, segs=5)
        m.box((-24.12, zc - 0.05, 6.4), (-23.98, zc + 0.05, 6.62), IRON)
    return m


# ---------------------------------------------------------------- P78 yard wall

def p78():
    m = new("P78_YardWall", "architecture", (-26.7, -1.5, -16.0), ["P78"])
    x0, x1 = -26.9, -26.5
    m.box((x0, -18.0, -1.6), (x1, -17.2, 1.75), BRICK)
    m.box((x0, -14.8, -1.6), (x1, -14.0, 1.75), BRICK)
    m.box((x0, -17.2, 1.18), (x1, -14.8, 1.75), BRICK)
    m.box((x0 - 0.02, -17.3, 1.0), (x1 + 0.02, -14.7, 1.18), STONE)
    m.box((x0 - 0.05, -18.0, 1.75), (x1 + 0.05, -14.0, 1.9), BRICK)
    m.box((-26.8, -17.18, -1.5), (-26.72, -16.02, 0.98), TIMBER)
    m.box((-26.8, -15.98, -1.5), (-26.72, -14.82, 0.98), TIMBER)
    for zz in (-1.0, 0.5):
        m.box((-26.72, -17.1, zz), (-26.70, -16.1, zz + 0.05), IRON)
        m.box((-26.72, -15.9, zz), (-26.70, -14.9, zz + 0.05), IRON)
    for k, (y, z, r) in enumerate(((-17.6, 1.85, 0.6), (-17.0, 1.9, 0.45), (-17.75, 0.9, 0.42), (-17.7, 0.1, 0.32),
                                   (-14.4, 1.8, 0.5), (-14.3, 1.1, 0.35))):
        m.push(Matrix.Translation((-26.5, y, z)) @ Matrix.Scale(0.35, 4, (1, 0, 0)))
        A.blob(m, (0, 0, 0), r, GREEN, 3 + k, squash=1.0, sub=2, rough=0.2, flat=1.0)
        m.pop()
    return m

# ---------------------------------------------------------------- B22 humpback bridge, O58 arch

BR_XC = -17.6                 # crown over the middle of the arch
BR_ARCH = (-23.0, -12.2)      # O58
BR_SPRING, BR_CROWN = -0.7, 1.6
BR_Y = (50.0, 55.0)           # level z of the faces


def deck(x):
    L = (BR_XC + 31.0) if x <= BR_XC else (5.0 - BR_XC)
    t = min(1.0, abs(x - BR_XC) / L)
    return 0.3 + 2.0 * (1.0 - t * t)


def bridge_arch():
    w = (BR_ARCH[1] - BR_ARCH[0]) / 2
    rise = BR_CROWN - BR_SPRING
    R = (w * w + rise * rise) / (2 * rise)
    vc = BR_CROWN - R
    a0 = math.atan2(BR_SPRING - vc, w)
    return R, vc, a0


def b22():
    m = new("B22_HumpbackBridge", "architecture", (-13.0, -2.2, 52.5), ["B22", "O58"])
    R, vc, a0 = bridge_arch()
    xs = sorted(set([round(-31.0 + 0.8 * i, 3) for i in range(46)] + [5.0, BR_ARCH[0], BR_ARCH[1], BR_XC]))
    xs = [x for x in xs if -31.0 <= x <= 5.0]
    segs = 14
    arc = [(BR_XC + R * math.cos(math.pi - a0 - (math.pi - 2 * a0) * k / segs),
            vc + R * math.sin(math.pi - a0 - (math.pi - 2 * a0) * k / segs)) for k in range(segs + 1)]
    bottom = -2.6
    outline = [(-31.0, bottom), (BR_ARCH[0], bottom)] + arc + [(BR_ARCH[1], bottom), (5.0, bottom)]
    outline += [(x, deck(x) + 0.88) for x in reversed(xs)]
    for (ox, oy), n, sgn in (((-31.0, BR_Y[0]), (0, -1), 1), ((5.0, BR_Y[1]), (0, 1), -1)):
        m.push(A.facade_frame((ox, oy), n))
        loop = [((x - ox) * sgn, 0.0, z) for x, z in outline]
        A.fill(m, [loop], BRICK, (0, -1, 0))
        uc = (BR_XC - ox) * sgn
        A.arc_band(m, uc, vc, R, R + 0.45, a0, math.pi - a0, segs, -0.05, STONE)
        m.pop()
    y0, y1 = BR_Y
    for k in range(segs):
        (xa, za), (xb, zb) = arc[k], arc[k + 1]
        A.face(m, [(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)], BRICK,
               (BR_XC - (xa + xb) / 2, 0, vc - (za + zb) / 2))
    A.face(m, [(BR_ARCH[0], y0, bottom), (BR_ARCH[0], y1, bottom), (BR_ARCH[0], y1, BR_SPRING),
               (BR_ARCH[0], y0, BR_SPRING)], BRICK, (1, 0, 0))
    A.face(m, [(BR_ARCH[1], y0, bottom), (BR_ARCH[1], y1, bottom), (BR_ARCH[1], y1, BR_SPRING),
               (BR_ARCH[1], y0, BR_SPRING)], BRICK, (-1, 0, 0))
    for xe, w in ((-31.0, (-1, 0, 0)), (5.0, (1, 0, 0))):
        A.face(m, [(xe, y0, bottom), (xe, y1, bottom), (xe, y1, deck(xe) + 0.88), (xe, y0, deck(xe) + 0.88)], BRICK, w)
    # parapets, deck, copings, string course
    A.sweep_x(m, xs, y0 + 0.01, y0 + 0.4, lambda x: deck(x) - 0.3, lambda x: deck(x) + 0.88, BRICK)
    A.sweep_x(m, xs, y1 - 0.4, y1 - 0.01, lambda x: deck(x) - 0.3, lambda x: deck(x) + 0.88, BRICK)
    A.sweep_x(m, xs, y0 + 0.4, y1 - 0.4, lambda x: deck(x) - 0.3, deck, QUAY)
    A.sweep_x(m, xs, y0 - 0.06, y0 + 0.46, lambda x: deck(x) + 0.88, lambda x: deck(x) + 1.0, STONE)
    A.sweep_x(m, xs, y1 - 0.46, y1 + 0.06, lambda x: deck(x) + 0.88, lambda x: deck(x) + 1.0, STONE)
    A.sweep_x(m, xs, y0 - 0.07, y0, lambda x: deck(x) - 0.17, lambda x: deck(x) - 0.02, STONE)
    A.sweep_x(m, xs, y1, y1 + 0.07, lambda x: deck(x) - 0.17, lambda x: deck(x) - 0.02, STONE)
    # end piers
    for xa, xb, foot in ((-31.0, -30.4, -1.6), (4.4, 5.0, -0.2)):
        for ya, yb in ((y0 - 0.1, y0 + 0.5), (y1 - 0.5, y1 + 0.1)):
            top = deck((xa + xb) / 2) + 1.25
            m.box((xa, ya, foot), (xb, yb, top), BRICK)
            m.box((xa - 0.05, ya - 0.05, top), (xb + 0.05, yb + 0.05, top + 0.15), STONE)
    # cutwaters at the feet of the arch, in the water
    for xa, xb in ((BR_ARCH[0] - 0.3, BR_ARCH[0] + 0.25), (BR_ARCH[1] - 0.25, BR_ARCH[1] + 0.3)):
        m.box((xa, y0 - 0.15, -2.6), (xb, y1 + 0.15, -1.9), QUAY)
    return m


def bridge_lamp_pos():
    x = -14.6
    return (x, deck(x) + 1.0, 50.2)


def b22_lamp():
    m = new("B22_Lamp", "prop", (0, 0, 0), ["B22"], world=False)
    m.box((-0.17, -0.17, 0.0), (0.17, 0.17, 0.32), IRON, bevel=0.01)
    m.cyl((0, 0, 0.32), (0, 0, 0.5), 0.11, IRON, segs=8)
    m.cyl((0, 0, 0.5), (0, 0, 2.85), 0.065, IRON, segs=8)
    m.cyl((0, 0, 2.85), (0, 0, 2.95), 0.1, IRON, segs=8)
    _lantern(m, (0, 0, 2.95), 0.15, 0.48)
    return m


def _lantern(m, base, hw, h):
    """A square cast-iron lantern: tray, glass (lit), corner posts, pyramid cap and finial."""
    bx, by, bz = base
    m.box((bx - hw * 0.7, by - hw * 0.7, bz), (bx + hw * 0.7, by + hw * 0.7, bz + 0.05), IRON)
    m.box((bx - hw + 0.02, by - hw + 0.02, bz + 0.05), (bx + hw - 0.02, by + hw - 0.02, bz + h), E_LAMP)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((bx + sx * hw - 0.02, by + sy * hw - 0.02, bz + 0.05), (bx + sx * hw + 0.02, by + sy * hw + 0.02, bz + h), IRON)
    m.box((bx - hw - 0.03, by - hw - 0.03, bz + h), (bx + hw + 0.03, by + hw + 0.03, bz + h + 0.04), IRON)
    A.prism(m, [(bx - hw - 0.03, by - hw - 0.03), (bx + hw + 0.03, by - hw - 0.03), (bx + hw + 0.03, by + hw + 0.03),
                (bx - hw - 0.03, by + hw + 0.03)], bz + h + 0.04, bz + h + 0.06, IRON)
    pts = [(bx - hw - 0.03, by - hw - 0.03), (bx + hw + 0.03, by - hw - 0.03), (bx + hw + 0.03, by + hw + 0.03),
           (bx - hw - 0.03, by + hw + 0.03)]
    vs = [m._vert((p[0], p[1], bz + h + 0.06), True) for p in pts]
    apex = m._vert((bx, by, bz + h + 0.06 + hw * 1.1), True)
    s = m.slot(IRON)
    for i in range(4):
        m.bm.faces.new((vs[i], vs[(i + 1) % 4], apex)).material_index = s
    m.cyl((bx, by, bz + h + 0.06 + hw * 1.0), (bx, by, bz + h + 0.06 + hw * 1.5), 0.02, IRON, segs=6)


# ---------------------------------------------------------------- P84 wall lamp

def p84_lamp():
    """Bracket lantern; pivot on the wall at the bracket, front (out of the wall) along -y."""
    m = new("P84_WallLamp", "prop", (0, 0, 0), ["P84"], world=False)
    m.box((-0.07, -0.03, -0.16), (0.07, 0.0, 0.16), IRON, bevel=0.005)
    m.bar((0, -0.03, 0.08), (0, -0.46, 0.08), 0.04, 0.04, IRON)
    m.bar((0, -0.03, -0.12), (0, -0.3, 0.07), 0.03, 0.03, IRON)
    m.cyl((0, -0.44, 0.08), (0, -0.44, 0.0), 0.015, IRON, segs=6)
    _lantern(m, (0, -0.44, -0.36), 0.1, 0.3)
    return m


# ---------------------------------------------------------------- P83 narrowboat

def p83():
    m = new("P83_Narrowboat", "prop", (-22.8, -2.2, 7.0), ["P83"], world=False)
    half = [(0.0, -8.5), (0.5, -8.05), (0.85, -7.3), (1.02, -6.3), (1.05, -5.4), (1.05, 7.1), (0.96, 7.85),
            (0.72, 8.3), (0.32, 8.5)]
    plan = half + [(-x, y) for x, y in reversed(half) if x > 0]
    A.prism(m, plan, -0.5, 0.53, IRON)
    A.prism(m, [(x * 1.02, y * 1.002) for x, y in plan], 0.36, 0.45, BOAT_M, top_slot=IRON)
    m.cyl((-0.25, -8.55, 0.2), (0.25, -8.55, 0.2), 0.16, CANVAS, segs=8)
    m.cyl((-0.2, 8.62, 0.1), (0.2, 8.62, 0.1), 0.15, CANVAS, segs=8)
    # canvas over the well deck
    m.push(A.frame((0, 0, 0), (1, 0, 0), (0, 0, 1), (0, -1, 0)))
    A.prism(m, [(-0.98, 0.5), (0.98, 0.5), (0.98, 0.88), (0.0, 1.32), (-0.98, 0.88)], 2.9, 6.1, CANVAS)
    m.pop()
    # cabin
    m.box((-0.95, -2.9, 0.53), (0.95, 6.6, 1.5), BOAT_G)
    m.box((-1.0, -2.96, 1.5), (1.0, 6.66, 1.6), BOAT_M)
    m.box((-0.35, -2.93, 0.6), (0.35, -2.9, 1.42), BOAT_M)
    for s in (1, -1):
        xo = 0.95 * s
        m.box((min(xo, xo + 0.012 * s), -2.8, 1.36), (max(xo, xo + 0.012 * s), 6.5, 1.42), BOAT_M)
        for y in (-1.6, 0.2, 2.0, 3.8, 5.4):
            m.box((min(xo, xo + 0.018 * s), y - 0.3, 0.9), (max(xo, xo + 0.018 * s), y + 0.3, 1.3), BOAT_M)
            m.box((min(xo + 0.018 * s, xo + 0.026 * s), y - 0.24, 0.95), (max(xo + 0.018 * s, xo + 0.026 * s), y + 0.24, 1.25), E_WIN)
        # roof rail
        xr = 0.78 * s
        m.cyl((xr, -2.6, 1.74), (xr, 6.3, 1.74), 0.022, IRON, segs=6)
        for y in (-2.5, 0.4, 3.3, 6.2):
            m.cyl((xr, y, 1.6), (xr, y, 1.74), 0.018, IRON, segs=5)
    m.cyl((0.3, 4.6, 1.6), (0.3, 4.6, 2.05), 0.07, IRON, segs=8)
    m.cyl((0.3, 4.6, 2.05), (0.3, 4.6, 2.1), 0.1, IRON, segs=8)
    # stern: rudder post, swan neck and tiller
    m.cyl((0, 8.42, -0.4), (0, 8.42, 1.05), 0.04, IRON, segs=6)
    m.bar((0, 8.42, 1.05), (0, 7.65, 1.22), 0.05, 0.05, IRON)
    m.bar((0, 7.65, 1.22), (0, 6.95, 1.16), 0.045, 0.045, TIMBER)
    m.box((-0.03, 8.44, -0.5), (0.03, 8.85, 0.25), IRON)
    return m

# ---------------------------------------------------------------- G19 towpath

def g19():
    m = new("G19_Towpath", "architecture", (-25.25, -1.5, 14.25), ["G19"])
    # 01-12 walk: the towpath runs on north of the bridge to the lock's ramp (Batch36 canal.py, from z 62)
    m.box((-26.5, -29.5, -1.8), (-24.3, 62.0, -1.5), GRAVEL, skip=("-z",))
    m.box((-24.3, -29.5, -1.8), (-24.0, -27.0, -1.5), GRAVEL, skip=("-z",))
    m.box((-24.3, -27.0, -2.7), (-24.0, 57.7, -1.44), QUAY, skip=("-z",))
    return m


# ---------------------------------------------------------------- P81 bank, undergrowth, trees

def bank_h(x, z):
    t = max(0.0, min(1.0, (-26.5 - x) / 48.5))
    return -1.5 + 12.0 * t ** 1.5 + 0.35 * math.sin(z * 0.37) * t


def grid(m, x0, x1, z0, z1, nx, nz, h, slot, xs=None, zs=None, keep=None):
    xs = xs or [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = zs or [z0 + (z1 - z0) * k / nz for k in range(nz + 1)]
    nx, nz = len(xs) - 1, len(zs) - 1
    vs = [[m._vert((x, z, h(x, z)), True) for z in zs] for x in xs]
    s = m.slot(slot)
    for i in range(nx):
        for k in range(nz):
            if keep is not None and not keep((xs[i] + xs[i + 1]) / 2, (zs[k] + zs[k + 1]) / 2):
                continue
            f = m.bm.faces.new((vs[i][k], vs[i + 1][k], vs[i + 1][k + 1], vs[i][k + 1]))
            f.material_index = s
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
    m.parts += 1


def p81_bank():
    m = new("P81_Bank", "architecture", (-50.75, -1.5, 29.0), ["P81"])
    grid(m, 0, 0, 0, 0, 0, 0, bank_h, GRASS, xs=[-75.0 + 3.0 * i for i in range(14)] + [-33.0, -30.0, -26.5], zs=[2.9 * k for k in range(21)] + [61.3, 64.6], keep=lambda x, z: not (x > -36.0 and z > 58.0))
    return m


def p81_undergrowth():
    m = new("P81_Undergrowth", "prop", (-36.0, -1.5, 31.0), ["P81"])
    rnd = random.Random(81)
    i = 0
    for row, (xa, xb, step, ra, rb) in enumerate(((-28.4, -27.1, (1.3, 1.9), 0.7, 1.15), (-31.5, -29.2, (2.2, 3.0), 1.0, 1.6))):
        z = 12.6 + row * 0.8
        while z < 49.8:
            x = rnd.uniform(xa, xb)
            r = rnd.uniform(ra, rb)
            A.blob(m, (x, z, bank_h(x, z) + r * 0.3), r, GREEN if rnd.random() < 0.55 else AUTUMN, 100 + i,
                   squash=0.85, sub=3 if row == 0 else 2, rough=0.18 if row == 0 else 0.12)
            z += rnd.uniform(*step)
            i += 1
    # back belt: a hedge of rough masses on the rise behind the trees, so the ground never ends against the sky
    z = 0.5
    while z < 58.0:
        x = rnd.uniform(-46.5, -44.0)
        r = rnd.uniform(2.0, 2.8)
        A.blob(m, (x, z, bank_h(x, z) + r * 0.5), r, GREEN if rnd.random() < 0.5 else AUTUMN, 300 + i, squash=0.9, sub=2, rough=0.15)
        z += rnd.uniform(3.0, 4.0)
        i += 1
    return m


TREE_SPECS = {"A": (11, 0.15), "B": (23, 0.55), "C": (37, 0.3)}


def tree_model(key):
    seed, bare = TREE_SPECS[key]
    m = new("P81_Tree_" + key, "prop", (0, 0, 0), ["P81", "K13"], world=False)
    A.tree(m, seed, 14.0, bare)
    return m


def tree_low():
    m = new("K13_TreeLow", "prop", (0, 0, 0), ["K13"], world=False)
    A.tree(m, 57, 14.0, 0.35, low=True)
    return m


P81_TREES = [(-29.0, 15.2, "A", 20, 1.0), (-32.6, 19.4, "B", 140, 0.95), (-28.9, 24.0, "C", 75, 1.05),
             (-31.2, 28.6, "A", 200, 0.92), (-29.3, 33.0, "B", 310, 1.0), (-33.0, 36.8, "C", 15, 1.08),
             (-29.0, 41.0, "A", 260, 1.0), (-31.6, 45.2, "B", 95, 0.97), (-28.7, 48.8, "C", 180, 1.02),
             (-35.8, 22.5, "C", 230, 1.1), (-36.2, 31.5, "A", 45, 1.12), (-35.5, 41.8, "B", 330, 1.06)]


# ---------------------------------------------------------------- K13 beyond the bridge

def hill_h(x, z):
    edge = -0.75 if x < -11.2 else -0.1
    if x < -36.0:
        edge = max(-0.75, bank_h(x, 64.5) - 0.2)
    t = max(0.0, (z - 64.5) / 30.5)
    return edge + 8.5 * t ** 1.2 + 0.6 * math.sin(x * 0.11) * t + 0.4 * math.sin(x * 0.29 + z * 0.2) * t


def k13_hillside():
    m = new("K13_Hillside", "architecture", (-10.0, 0.0, 77.0), ["K13"])
    m.push(Matrix.Identity(4))
    grid(m, -75.0, 45.0, 64.5, 95.0, 24, 10, hill_h, GRASS)
    m.pop()
    # level land either side of the canal end, up to the foot of the hill

    m.box((-75.0, 64.5, -2.6), (45.0, 64.9, -0.55), GRASS)
    m.box((-10.9, 55.0, -0.4), (45.0, 66.5, 0.0), GRASS)
    return m


def k13_canal_end():
    """The canal bends west beyond the bridge: water, a far quay wall across the end and the bend's walls."""
    m = new("K13_CanalEnd", "architecture", (-23.6, -2.2, 61.25), ["K13"])
    m.box((-36.0, 58.0, -2.6), (-11.2, 64.5, -2.2), WATER, skip=("-z",))
    m.box((-36.0, 64.5, -2.6), (-10.9, 65.0, -1.05), QUAY, skip=("-z",))
    m.box((-36.1, 64.4, -1.05), (-10.9, 65.0, -0.92), STONE)
    m.box((-36.5, 57.7, -2.6), (-36.0, 65.0, -1.05), QUAY, skip=("-z",))
    m.box((-36.0, 57.7, -2.6), (-26.5, 58.0, -1.42), QUAY, skip=("-z",))
    m.box((-11.2, 55.0, -2.6), (-10.9, 64.5, 0.0), QUAY, skip=("-z",))
    return m


def k13_house():
    m = new("K13_House", "architecture", (0, 0, 0), ["K13"], world=False)
    m.box((-3.5, -3.0, -0.5), (3.5, 3.0, 5.0), BRICK)
    for x in (-2.0, 2.0):
        for z, lit in ((1.0, False), (3.3, x > 0)):
            m.box((x - 0.5, -3.04, z), (x + 0.5, -3.0, z + 1.3), E_WIN if lit else GLASS)
    A.slab(m, [(-3.8, -3.35, 4.85), (3.8, -3.35, 4.85), (3.8, 0.0, 7.4), (-3.8, 0.0, 7.4)], 0.15, SLATE)
    A.slab(m, [(3.8, 3.35, 4.85), (-3.8, 3.35, 4.85), (-3.8, 0.0, 7.4), (3.8, 0.0, 7.4)], 0.15, SLATE)

    m.push(A.frame((0, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0)))
    A.prism(m, [(-3.0, 5.0), (3.0, 5.0), (0.0, 7.35)], -3.5, 3.5, BRICK)
    m.pop()
    A.chimney(m, 2.4, 0.0, 0.7, 0.6, 6.0, 8.2, 2)
    return m


K13_TREES = [(-62.0, 68.0, 1.1), (-55.0, 66.0, 1.0), (-48.5, 70.0, 1.2), (-42.0, 66.5, 0.95), (-36.0, 69.5, 1.15),
             (-30.0, 67.0, 1.05), (-23.5, 70.5, 1.2), (-17.0, 67.5, 1.0), (-10.5, 69.0, 1.1), (-4.0, 66.5, 0.95),
             (2.5, 70.0, 1.15), (9.0, 67.0, 1.0), (15.5, 69.5, 1.1), (22.0, 66.5, 1.0), (29.0, 70.0, 1.2),
             (36.0, 67.0, 1.05), (42.5, 69.0, 1.1), (-45.0, 78.0, 1.25), (-20.0, 79.0, 1.3), (5.0, 78.0, 1.25),
             (30.0, 79.0, 1.3)]
BACK_BELT = [(-47.5, 2.0 + 6.0 * i, 1.0 + 0.1 * (i % 3)) for i in range(10)]
K13_HOUSES = [(-40.0, 74.0, 10.0), (-2.0, 75.5, -8.0)]