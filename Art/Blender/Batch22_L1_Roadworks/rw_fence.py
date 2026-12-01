"""Batch22 models at arm's length: water-filled barrier, mesh fence panel (real wire), orange mesh, rubber foot, clamp.

Model frame (Blender): x along the length of the line, y across it (level +z when yaw is 0), z up; pivot on the
ground at the plan centre. Yaw 0 runs the line east-west.
"""

import math

from mathutils import Matrix, Vector

import rw_common as C
from drylib import geo
from drylib import shapes as S


def _rrect(hx, hy, r, seg=2):
    """Rounded rectangle, counter-clockwise, 4 * (seg + 1) points."""
    pts = []
    for cx, cy, a0 in ((hx - r, -hy + r, -90), (hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _loft(m, rings, slots):
    """Closed loft of equal-length rings [(z, [(x, y), ...])]; slots[i] for the band above ring i; caps end rings."""
    vs = [[m._vert((x, y, z), True) for x, y in pts] for z, pts in rings]
    n = len(vs[0])
    for i in range(len(vs) - 1):
        for k in range(n):
            j = (k + 1) % n
            f = m.bm.faces.new((vs[i][k], vs[i][j], vs[i + 1][j], vs[i + 1][k]))
            f.material_index = m.slot(slots[i])
    m.bm.faces.new(list(reversed(vs[0]))).material_index = m.slot(slots[0])
    m.bm.faces.new(vs[-1]).material_index = m.slot(slots[-1])
    m.parts += 1


# ---------------------------------------------------------------- water-filled barrier

def barrier(colour):
    """1.0 m water-filled barrier: HDPE body tapering from 0.45 m at the foot to 0.2 m at the top, fork tunnels,
    interlocking knuckles at both ends (pitch 1.15 m), fill cap, drain plug, moulded shoulder and side rib."""
    slot = C.RED if colour == "Red" else C.WHITE
    m = geo.Model(f"SM_L1_{C.ZONE}_WaterBarrier_{colour}", "prop",
                  footprint=None, builder="X01 elements: water barriers, 1.0 m",
                  role="X01 roadworks boundary, water-filled barrier unit")
    hx = 0.525
    # feet between the fork tunnels (0.08 m clear), mud-splashed
    for x0, x1 in ((-hx, -0.33), (-0.13, 0.13), (0.33, hx)):     # fork tunnels between the feet
        m.box((x0, -0.225, 0.0), (x1, 0.225, 0.09), slot, bevel=0.008, skip=("-z",), faces={"-y": C.MUD})
    # body: lofted rounded rectangles
    prof = [(0.09, 0.225, 0.03), (0.28, 0.225, 0.035), (0.42, 0.175, 0.04), (0.84, 0.105, 0.045), (0.96, 0.088, 0.05),
            (1.0, 0.058, 0.045)]
    rings = []
    for z, hy, r in prof:
        rings.append((z, _rrect(hx - (0.0 if z < 0.9 else 0.02), hy, min(r, hy - 0.01), 2)))
    _loft(m, rings, [slot] * 6)
    # horizontal rib on each long side at the shoulder
    for sy in (-1, 1):
        y0 = sy * 0.215
        m.box((-hx + 0.05, min(y0, y0 + sy * 0.018), 0.30), (hx - 0.05, max(y0, y0 + sy * 0.018), 0.34), slot, bevel=0.004)
    # interlocking knuckles: +x end low and high, -x end in the middle (they nest at the 1.15 m pitch)
    # The male knuckles are a size under the female ones (walk 2: two units on uneven ground overlapped their
    # knuckles' spans, and the same cylinder in the same place flashed white through red with TAA's jitter).
    for x, spans, r in ((0.575, ((0.12, 0.30), (0.62, 0.80)), 0.046), (-0.575, ((0.34, 0.58),), 0.05)):
        for z0, z1 in spans:
            m.cyl((x, 0.0, z0), (x, 0.0, z1), r, slot, segs=10)
            m.box((min(x, x - math.copysign(0.07, x)), -0.04, z0), (max(x, x - math.copysign(0.07, x)), 0.04, z1), slot)
    m.cyl((0.575, 0.0, 0.10), (0.575, 0.0, 0.84), 0.016, C.PDARK, segs=8)       # connecting pin
    m.cyl((0.575, 0.0, 0.84), (0.575, 0.0, 0.86), 0.03, C.PDARK, segs=8)
    # fill cap on top, drain plug low on one face
    m.cyl((0.18, 0.0, 0.995), (0.18, 0.0, 1.025), 0.055, slot, segs=12)
    m.cyl((0.18, 0.0, 1.025), (0.18, 0.0, 1.032), 0.045, slot, segs=12)
    m.cyl((0.0, -0.22, 0.16), (0.0, -0.245, 0.16), 0.035, C.PDARK, segs=10)
    # moulded hand recess frames on the slope (raised lips)
    for x in (-0.3, 0.3):
        for sy in (-1, 1):
            a = Vector((x - 0.11, sy * 0.163, 0.62))
            frame = Matrix.Translation(a) @ Matrix.Rotation(sy * math.radians(8.5), 4, "X")
            m.push(frame)
            m.box((0.0, -0.008, -0.07), (0.22, 0.008, -0.055), slot)
            m.box((0.0, -0.008, 0.055), (0.22, 0.008, 0.07), slot)
            m.pop()
    m.front = Vector((0, -1, 0))
    return m


# ---------------------------------------------------------------- mesh fence panel

PANEL_H = 2.0
TUBE_R = 0.019
LEG = 0.03          # bottom of the legs above the ground, inside the foot's holes


def panel(name, pitch, orange=False, lod=0):
    """Temporary fence panel: galvanised 38 mm tube frame, welded mesh of 4 mm wire at 75 x 225 mm modelled as real
    wire (square section), legs into the rubber feet. orange: orange barrier mesh tied over the lower 1.2 m.
    lod 1 and 2 (the _LOD1 and _LOD2 files, from 4 m in Unity): the same tubes and the welded
    mesh as one two-sided card in the wires' mid plane (slot Galvanised_Mesh, an alpha map of one mesh cell per UV
    unit; card_uv below). Walk 2: the real 4 mm wire is under a pixel from about 4 m, and a panel seen along the fence
    line packs its wires into moire that TAA cannot hold (the roadworks stand, 7300 flashes on one panel); the card's
    mipmapped alpha averages the wires into an even veil instead."""
    L = pitch - C.GAP
    hx = L / 2
    suffix = f"_LOD{lod}" if lod else ""
    m = geo.Model(f"SM_L1_{C.ZONE}_{name}{suffix}", "prop", footprint=None,
                  builder=f"X01 mesh panel at a {pitch:.3f} m joint pitch", role="X01 roadworks boundary, fence panel"
                  + (f", LOD{lod} (mesh card)" if lod else ""))
    xp = hx - TUBE_R
    for sx in (-1, 1):
        m.cyl((sx * xp, 0, LEG), (sx * xp, 0, PANEL_H), TUBE_R, C.GALV, segs=8)
    for z in (0.16, PANEL_H - 0.03):
        m.cyl((-xp, 0, z), (xp, 0, z), TUBE_R * 0.85, C.GALV, segs=8)
    w = 0.002
    z0, z1 = 0.16 + TUBE_R, PANEL_H - 0.03 - TUBE_R
    nv = max(2, int(round((2 * xp) / 0.075)))
    nh = max(2, int(round((z1 - z0) / 0.225)))
    if lod:
        # u: one vertical wire spacing per unit, v: one horizontal spacing per unit, the wires on the integers
        m.card(-xp, xp, z0 - 0.004, z1 + 0.004, 2 * w, C.MESH_CARD, 2 * xp / nv, (z1 - z0) / nh, ou=-xp, ov=z0)
        m.box((-0.06, -0.025, PANEL_H - 0.11), (0.06, -0.021, PANEL_H - 0.05), C.GALV)
        if orange:
            orange_mesh(m, xp, 0.2, 1.4)
        return m
    for i in range(1, nv):
        x = -xp + 2 * xp * i / nv
        m.box((x - w, -w, z0 - 0.004), (x + w, w, z1 + 0.004), C.GALV)
    for j in range(nh + 1):
        z = z0 + (z1 - z0) * j / nh
        m.box((-xp, w, z - w), (xp, 3 * w, z + w), C.GALV)
    # name plate clip on the top rail (blank, no maker's name)
    m.box((-0.06, -0.025, PANEL_H - 0.11), (0.06, -0.021, PANEL_H - 0.05), C.GALV)
    if orange:
        orange_mesh(m, xp, 0.2, 1.4)
    return m


def orange_mesh(m, xp, z0, z1):
    """Orange barrier mesh on the road side (-y) of the panel: horizontal strands every 0.09 m, vertical strands every
    0.06 m, a little sag between the cable ties at the posts and the rails."""
    y = -0.03
    t = 0.0016
    nx = int((2 * xp) / 0.06)
    nz = int((z1 - z0) / 0.09)
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz
        pts = []
        for i in range(9):
            x = -xp + 2 * xp * i / 8
            sag = 0.035 * math.sin(math.pi * i / 8)
            pts.append((x, z - sag))
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            m.bar((xa, y, za), (xb, y, zb), 0.012, t, C.ORANGE, up=(0, -1, 0))
    for i in range(nx + 1):
        x = -xp + 2 * xp * i / nx
        sag = 0.035 * math.sin(math.pi * (x + xp) / (2 * xp))
        m.box((x - 0.002, y - t, z0 - sag), (x + 0.002, y + t, z1 - sag), C.ORANGE)
    # cable ties round the posts and the top rail
    for sx in (-1, 1):
        for z in (z0 + 0.1, (z0 + z1) / 2, z1 - 0.05):
            m.box((sx * xp - 0.024, -0.024, z - 0.004), (sx * xp + 0.024, 0.024, z + 0.004), C.PDARK)


# ---------------------------------------------------------------- foot and clamp

def foot():
    """Recycled-rubber fence foot, 0.65 x 0.21 x 0.14 m, two holes 0.15 m apart, chamfered, ribbed ends."""
    m = geo.Model(f"SM_L1_{C.ZONE}_FenceFoot", "prop", footprint=((-0.325, -0.105, 0.0), (0.325, 0.105, C.FOOT_H)),
                  builder="X01 fence foot", role="X01 roadworks boundary, panel foot at every joint")

    def solid(a):
        _loft(a, [(0.0, _rrect(0.325, 0.105, 0.03, 2)), (C.FOOT_H - 0.04, _rrect(0.325, 0.105, 0.03, 2)),
                  (C.FOOT_H, _rrect(0.30, 0.085, 0.03, 2))], [C.RUBBER, C.RUBBER, C.RUBBER])

    def cutter(b):
        for x in (-0.075, 0.075):
            b.cyl((x, 0, 0.03), (x, 0, C.FOOT_H + 0.05), 0.024, C.PDARK, segs=12)
        for x in (-0.31, 0.31):
            for y in (-0.05, 0.0, 0.05):
                b.box((x - 0.03, y - 0.008, C.FOOT_H - 0.03), (x + 0.03, y + 0.008, C.FOOT_H + 0.02), C.RUBBER)

    S.boolean(m, solid, cutter)
    m.core_min = Vector((-0.325, -0.105, 0.0))
    m.core_max = Vector((0.325, 0.105, C.FOOT_H))
    m.footprint = None
    return m


def clamp():
    """Galvanised fence coupler round two tubes 0.15 m apart: two pressed plates and a bolt; pivot at its base."""
    m = geo.Model(f"SM_L1_{C.ZONE}_FenceClamp", "prop", footprint=None,
                  builder="X01 fence clamp", role="X01 roadworks boundary, coupler at every joint (two heights)")
    for sy in (-1, 1):
        y0, y1 = (sy * 0.021, sy * 0.027) if sy > 0 else (-0.027, -0.021)
        m.box((-0.12, min(y0, y1), 0.0), (0.12, max(y0, y1), 0.07), C.GALV, bevel=0.002)
        for x in (-0.075, 0.075):
            m.cyl((x, sy * 0.002, 0.0), (x, sy * 0.002, 0.07), 0.021, C.GALV, segs=10)
    m.cyl((0.0, -0.04, 0.035), (0.0, 0.04, 0.035), 0.006, C.STAIN, segs=8)
    for y in (-0.034, 0.034):
        m.cyl((0.0, y - 0.004, 0.035), (0.0, y + 0.004, 0.035), 0.011, C.STAIN, segs=6)
    return m