"""Batch 23 models: the street furniture of L1 (P01, P02 street lamps; P07 bus shelter; P08 its bench; P09 litter bin;
P10, P11 bollards; P12 cycle hoop; P13 sign pole). Blender frame: x east, y north, z up, metres; pivot at the plan centre
of the L1_block.json box, on its base. Hero props at arm's length: fluting, glazing bars, clamps, fixings are geometry.
"""

import math

from mathutils import Matrix, Vector

from drylib import geo
from drylib import shapes as S

IRON = "Cast_Iron_Black"
LAMP = "Emit_Lamp_Warm"
STEEL = "Steel_Painted"
GLASS = "Glass_Laminated"
CLAMP = "Stainless_Brushed"
HARDWOOD = "Timber_Hardwood"
SLAT = "Timber_Painted_Dark"
GALV = "Galvanised"
PAPER = "Paper_Label"
INK = "Plastic_Dark"

LANTERN_CENTRE = (0.0, 0.0, 3.47)       # local, Blender axes: where the lamp's light source sits


def hexa(m, pts, slot, core=True, bevel=0.0):
    """A closed six-faced solid from 8 corners in geo.Model.box order (bottom 0..3, top 4..7). Faces are turned
    outward against the solid's centroid, so it must be convex."""
    vs = [m._vert(p, core) for p in pts]
    c = Vector((0, 0, 0))
    for v in vs:
        c += v.co
    c /= 8
    made = []
    for idx in geo.FACES.values():
        f = m.bm.faces.new([vs[i] for i in idx])
        f.material_index = m.slot(slot)
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0:
            f.normal_flip()
        made.append(f)
    if bevel > 0:
        m._bevel(made, bevel, 1, slot)
    m.parts += 1


def frustum(m, h0, z0, h1, z1, slot, core=True):
    """Square frustum: half widths h0 at z0 and h1 at z1."""
    pts = [(-h0, -h0, z0), (h0, -h0, z0), (h0, h0, z0), (-h0, h0, z0),
           (-h1, -h1, z1), (h1, -h1, z1), (h1, h1, z1), (-h1, h1, z1)]
    hexa(m, pts, slot, core)


def revolve_closed(m, profile, slot, segs=32, phase=0.0, core=True, at=None):
    """A ring solid: the closed (r, z) loop revolved about local z (no caps)."""
    n = len(profile)
    area = sum(profile[i][0] * profile[(i + 1) % n][1] - profile[(i + 1) % n][0] * profile[i][1] for i in range(n))
    if area < 0:
        profile = list(reversed(profile))
    if at is not None:
        m.push(at)
    rings = []
    for r, z in profile:
        rings.append([m._vert((r * math.cos(phase + 2 * math.pi * i / segs), r * math.sin(phase + 2 * math.pi * i / segs), z),
                              core) for i in range(segs)])
    idx = m.slot(slot)
    for s in range(n):
        a, b = rings[s], rings[(s + 1) % n]
        for i in range(segs):
            j = (i + 1) % segs
            m.bm.faces.new((a[i], a[j], b[j], b[i])).material_index = idx
    m.parts += 1
    if at is not None:
        m.pop()


def sphere(m, c, r, slot, segs=12, core=True):
    prof = [(0.0, -r)] + [(r * math.sin(math.pi * k / 6), -r * math.cos(math.pi * k / 6)) for k in range(1, 6)] + [(0.0, r)]
    S.lathe(m, prof, slot, segs=segs, core=core, at=Matrix.Translation(Vector(c)))


def rotz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")

# ---------------------------------------------------------------- P01, P02 street lamp

def street_lamp():
    m = geo.Model("SM_L1_Furniture_StreetLamp", kind="hero",
                  footprint=((-0.175, -0.175, 0.0), (0.175, 0.175, 4.1)),
                  builder="docs/level/L1_block.json P01, P02: 0.35 x 4.1 x 0.35",
                  role="Street lamp on the quay walkway: black cast iron, fluted column, four-sided lantern, lit warm")
    # Base: plinth, body with an access door, neck mouldings.
    S.lathe(m, [(0.0, 0.0), (0.175, 0.0), (0.175, 0.045), (0.166, 0.054), (0.166, 0.072), (0.152, 0.086),
                (0.142, 0.096), (0.142, 0.112), (0.128, 0.124), (0.124, 0.44), (0.137, 0.452), (0.137, 0.474),
                (0.121, 0.49), (0.106, 0.52), (0.096, 0.56), (0.088, 0.60), (0.088, 0.62), (0.0, 0.62)],
            IRON, segs=32)
    m.box((0.112, -0.045, 0.17), (0.129, 0.045, 0.37), IRON, bevel=0.003)            # access door, east face
    m.box((0.126, -0.036, 0.18), (0.131, 0.036, 0.36), IRON, bevel=0.0015)          # raised door panel
    m.cyl((0.130, 0.0, 0.33), (0.135, 0.0, 0.33), 0.006, IRON, segs=8)              # lock boss
    # Fluted column: 16 flutes, plain bands at both ends, tapering 0.072 to 0.056.
    rings = [(0.60, 0.0), (0.70, 0.0), (0.745, 0.0065), (2.62, 0.0065), (2.665, 0.0), (2.78, 0.0)]
    nu = 64

    def col_pt(i, k):
        z, d = rings[i]
        rr = 0.072 + (0.056 - 0.072) * (z - 0.60) / (2.78 - 0.60)
        t = 2 * math.pi * k / nu
        r = rr - d * (0.5 + 0.5 * math.cos(16 * t))
        return (r * math.cos(t), r * math.sin(t), z)

    S.tube(m, col_pt, nu, len(rings), IRON)
    # Collar and ladder bar (the lamplighter's ladder rest).
    S.lathe(m, [(0.0, 2.76), (0.068, 2.76), (0.078, 2.772), (0.078, 2.80), (0.067, 2.814), (0.067, 2.84),
                (0.075, 2.85), (0.075, 2.866), (0.0, 2.866)], IRON, segs=32)
    m.bar((-0.232, 0.0, 2.93), (0.232, 0.0, 2.93), 0.018, 0.03, IRON, bevel=0.002, core=False)
    for sx in (-1, 1):
        sphere(m, (sx * 0.24, 0.0, 2.93), 0.021, IRON, core=False)
    # Neck and cup under the lantern.
    S.lathe(m, [(0.0, 2.866), (0.05, 2.866), (0.046, 2.95), (0.044, 3.02), (0.05, 3.06), (0.068, 3.10),
                (0.088, 3.13), (0.094, 3.15), (0.0, 3.15)], IRON, segs=24)
    # Lantern: inverted square frustum, half width 0.112 at 3.235 to 0.166 at 3.70.
    z0, z1, h0, h1 = 3.235, 3.70, 0.112, 0.166
    frustum(m, 0.075, 3.15, 0.118, 3.205, IRON)                    # tray
    frustum(m, 0.122, 3.205, 0.122, z0, IRON)                      # bottom frame
    bar = 0.008
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):            # corner glazing bars
        c0 = (sx * h0, sy * h0)
        c1 = (sx * h1, sy * h1)
        hexa(m, [(c0[0] - bar, c0[1] - bar, z0), (c0[0] + bar, c0[1] - bar, z0), (c0[0] + bar, c0[1] + bar, z0),
                 (c0[0] - bar, c0[1] + bar, z0), (c1[0] - bar, c1[1] - bar, z1), (c1[0] + bar, c1[1] - bar, z1),
                 (c1[0] + bar, c1[1] + bar, z1), (c1[0] - bar, c1[1] + bar, z1)], IRON)

    def hz(z):
        return h0 + (h1 - h0) * (z - z0) / (z1 - z0)

    zm = 3.43
    for ang in (0, 90, 180, 270):
        m.push(rotz(ang))
        # Pane (the emitter): frosted glass set 4 mm in from the bars' outer faces.
        a0, a1 = hz(z0) - 0.004, hz(z1) - 0.004
        hexa(m, [(a0 - 0.004, -(a0 - 0.004), z0), (a0, -(a0 - 0.004), z0), (a0, a0 - 0.004, z0),
                 (a0 - 0.004, a0 - 0.004, z0), (a1 - 0.004, -(a1 - 0.004), z1), (a1, -(a1 - 0.004), z1),
                 (a1, a1 - 0.004, z1), (a1 - 0.004, a1 - 0.004, z1)], LAMP)
        # Horizontal glazing bar across the face.
        b0, b1 = hz(zm - 0.008), hz(zm + 0.008)
        hexa(m, [(b0 - 0.006, -b0, zm - 0.008), (b0 + 0.005, -b0, zm - 0.008), (b0 + 0.005, b0, zm - 0.008),
                 (b0 - 0.006, b0, zm - 0.008), (b1 - 0.006, -b1, zm + 0.008), (b1 + 0.005, -b1, zm + 0.008),
                 (b1 + 0.005, b1, zm + 0.008), (b1 - 0.006, b1, zm + 0.008)], IRON)
        # Vertical glazing bar down the middle of the upper pane.
        c0, c1 = hz(zm), hz(z1)
        hexa(m, [(c0 - 0.006, -0.005, zm), (c0 + 0.004, -0.005, zm), (c0 + 0.004, 0.005, zm), (c0 - 0.006, 0.005, zm),
                 (c1 - 0.006, -0.005, z1), (c1 + 0.004, -0.005, z1), (c1 + 0.004, 0.005, z1), (c1 - 0.006, 0.005, z1)], IRON)
        m.pop()
    # Lamp holder seen through the glass (dark), and the top frame.
    S.lathe(m, [(0.0, z0), (0.03, z0), (0.03, 3.30), (0.022, 3.32), (0.0, 3.32)], IRON, segs=12)
    frustum(m, 0.170, z1, 0.170, 3.73, IRON)
    # Canopy: brim, hipped roof, vent crown and finial.
    frustum(m, 0.175, 3.73, 0.175, 3.75, IRON)
    frustum(m, 0.165, 3.75, 0.05, 3.90, IRON)
    S.lathe(m, [(0.0, 3.90), (0.05, 3.90), (0.05, 3.915), (0.042, 3.93), (0.042, 3.945), (0.0, 3.945)], IRON, segs=16)
    S.lathe(m, [(0.0, 3.945), (0.034, 3.945), (0.034, 3.96), (0.02, 3.972), (0.012, 3.99), (0.022, 4.008),
                (0.026, 4.024), (0.022, 4.04), (0.01, 4.056), (0.006, 4.08), (0.0, 4.1)], IRON, segs=16)
    m.notes.append("ladder bar and its ball ends project 0.086 m beyond the 0.35 m footprint on x (hardware)")
    m.notes.append("light source: lantern centre, local Unity (0, 3.47, 0); the four panes are the Emit_Lamp_Warm emitter")
    return m

# ---------------------------------------------------------------- P07 bus shelter

def _clamp(m, x0, x1, y0, y1, zc, bolt_axis, bolt_at):
    m.box((x0, y0, zc - 0.03), (x1, y1, zc + 0.03), CLAMP, bevel=0.002)
    p0 = Vector(bolt_at)
    m.cyl(p0, p0 + Vector(bolt_axis) * 0.006, 0.008, CLAMP, segs=12)


def bus_shelter():
    m = geo.Model("SM_L1_Furniture_BusShelter", kind="hero",
                  footprint=((-0.7, -2.6, 0.0), (0.7, 2.6, 2.3)),
                  builder="docs/level/L1_block.json P07: 1.4 x 2.3 x 5.2, open east side",
                  role="Bus shelter on the quay: dark grey steel frame, glass back and north end, flat roof of three glass panels")
    # Roof: fascia frame, rafters over the posts, three glass panes, cover strips over the joints.
    zf0, zf1 = 2.21, 2.30
    m.box((-0.70, -2.60, zf0), (-0.65, 2.60, zf1), STEEL, bevel=0.002)
    m.box((0.65, -2.60, zf0), (0.70, 2.60, zf1), STEEL, bevel=0.002)
    m.box((-0.65, -2.60, zf0), (0.65, -2.55, zf1), STEEL, bevel=0.002)
    m.box((-0.65, 2.55, zf0), (0.65, 2.60, zf1), STEEL, bevel=0.002)
    ys = (-2.50, -0.82, 0.82, 2.50)
    for y in ys:
        m.box((-0.65, y - 0.04, 2.20), (0.65, y + 0.04, 2.27), STEEL, bevel=0.002)
    for y0, y1 in ((-2.55, -0.835), (-0.805, 0.805), (0.835, 2.55)):
        m.box((-0.65, y0, 2.27), (0.65, y1, 2.282), GLASS)
    for y in (-0.82, 0.82):
        m.box((-0.65, y - 0.03, 2.282), (0.65, y + 0.03, 2.294), STEEL, bevel=0.002)
    # Posts on base plates with anchor nuts.
    posts = [(-0.58, y) for y in ys] + [(0.58, -2.50), (0.58, 2.50)]
    for x, y in posts:
        m.box((x - 0.04, y - 0.04, 0.012), (x + 0.04, y + 0.04, 2.20), STEEL, bevel=0.003)
        m.box((x - 0.09, y - 0.09, 0.0), (x + 0.09, y + 0.09, 0.012), STEEL, bevel=0.002, skip=("-z",))
        for dx, dy in ((-0.06, -0.06), (0.06, -0.06), (0.06, 0.06), (-0.06, 0.06)):
            m.cyl((x + dx, y + dy, 0.012), (x + dx, y + dy, 0.026), 0.011, STEEL, segs=6)
            m.cyl((x + dx, y + dy, 0.026), (x + dx, y + dy, 0.034), 0.006, STEEL, segs=6)
    # Head rails between the back posts, the front posts and across the glazed north end.
    m.box((-0.61, -2.46, 2.13), (-0.55, 2.46, 2.20), STEEL, bevel=0.002)
    m.box((0.55, -2.46, 2.14), (0.61, 2.46, 2.20), STEEL, bevel=0.002)
    m.box((-0.54, 2.47, 2.14), (0.54, 2.53, 2.20), STEEL, bevel=0.002)
    # Glazing: three 10 mm laminated back panes and the north end pane, two clamps on each vertical edge.
    zg0, zg1 = 0.10, 2.05
    for y0, y1 in ((-2.445, -0.875), (-0.765, 0.765), (0.875, 2.445)):
        m.box((-0.585, y0, zg0), (-0.575, y1, zg1), GLASS)
        for zc in (0.32, 1.85):
            _clamp(m, -0.598, -0.562, y0 - 0.025, y0 + 0.035, zc, (1, 0, 0), (-0.562, y0 + 0.012, zc))
            _clamp(m, -0.598, -0.562, y1 - 0.035, y1 + 0.025, zc, (1, 0, 0), (-0.562, y1 - 0.012, zc))
    m.box((-0.525, 2.495, zg0), (0.525, 2.505, zg1), GLASS)
    for zc in (0.32, 1.85):
        _clamp(m, -0.55, -0.49, 2.482, 2.518, zc, (0, -1, 0), (-0.513, 2.482, zc))
        _clamp(m, 0.49, 0.55, 2.482, 2.518, zc, (0, -1, 0), (0.513, 2.482, zc))
    # Timetable case on the inside of the north back pane (generic text, no operator's name).
    ty0, ty1, tz0, tz1 = 1.30, 1.98, 1.02, 1.82
    xb = -0.575
    m.box((xb, ty0, tz0), (xb + 0.010, ty1, tz1), STEEL)
    for a, b in (((xb, ty0, tz0), (xb + 0.034, ty0 + 0.03, tz1)), ((xb, ty1 - 0.03, tz0), (xb + 0.034, ty1, tz1)),
                 ((xb, ty0 + 0.03, tz0), (xb + 0.034, ty1 - 0.03, tz0 + 0.03)),
                 ((xb, ty0 + 0.03, tz1 - 0.03), (xb + 0.034, ty1 - 0.03, tz1))):
        m.box(a, b, STEEL, bevel=0.002)
    m.box((xb + 0.010, ty0 + 0.03, tz0 + 0.03), (xb + 0.013, ty1 - 0.03, tz1 - 0.03), PAPER)
    m.box((xb + 0.026, ty0 + 0.03, tz0 + 0.03), (xb + 0.030, ty1 - 0.03, tz1 - 0.03), GLASS)
    xp = xb + 0.013
    m.box((xp, ty0 + 0.05, tz1 - 0.12), (xp + 0.0008, ty1 - 0.05, tz1 - 0.05), INK)
    S.text(m, "BUS TIMES", 0.042, PAPER, depth=0.0006, width=0.42,
           at=S.frame((xp + 0.0008, (ty0 + ty1) / 2, tz1 - 0.085), (0, 1, 0), (0, 0, 1)))
    S.text(m, "4   12   31", 0.03, INK, depth=0.0006, width=0.3,
           at=S.frame((xp, (ty0 + ty1) / 2, tz1 - 0.16), (0, 1, 0), (0, 0, 1)))
    for i in range(14):
        z = tz1 - 0.21 - i * 0.036
        m.box((xp, ty0 + 0.06, z - 0.006), (xp + 0.0006, ty0 + 0.17, z + 0.006), INK)
        for j in range(4):
            y = ty0 + 0.21 + j * 0.10
            m.box((xp, y, z - 0.005), (xp + 0.0006, y + 0.06, z + 0.005), INK)
    m.notes.append("open side faces east (+x, the road); glass back on the west (canal) side and at the north end")
    m.notes.append("timetable case on the inside of the north back pane: 'BUS TIMES', route numbers and ink rows only")
    return m

# ---------------------------------------------------------------- P08 bench

def bench():
    m = geo.Model("SM_L1_Furniture_ShelterBench", kind="hero",
                  footprint=((-0.225, -1.2, 0.0), (0.225, 1.2, 0.45)),
                  builder="docs/level/L1_block.json P08: 0.45 x 0.45 x 2.4",
                  role="Backless bench in the bus shelter: five hardwood slats on three steel supports")
    xs = (-0.19, -0.095, 0.0, 0.095, 0.19)
    for x in xs:
        m.box((x - 0.035, -1.2, 0.41), (x + 0.035, 1.2, 0.45), HARDWOOD, bevel=0.004)
    for y in (-0.95, 0.0, 0.95):
        m.box((-0.215, y - 0.03, 0.36), (0.215, y + 0.03, 0.41), STEEL, bevel=0.003)
        for x in (-0.15, 0.15):
            m.box((x - 0.02, y - 0.02, 0.012), (x + 0.02, y + 0.02, 0.36), STEEL, bevel=0.003)
            m.box((x - 0.05, y - 0.05, 0.0), (x + 0.05, y + 0.05, 0.012), STEEL, bevel=0.002, skip=("-z",))
            for dy in (-0.032, 0.032):
                m.cyl((x, y + dy, 0.012), (x, y + dy, 0.024), 0.009, STEEL, segs=6)
                m.cyl((x, y + dy, 0.024), (x, y + dy, 0.03), 0.005, STEEL, segs=6)
        for x in xs:
            S.lathe(m, [(0.0, 0.45), (0.0095, 0.45), (0.008, 0.4525), (0.0045, 0.4545), (0.0, 0.455)], CLAMP,
                    segs=12, core=False, at=Matrix.Translation((x, y, 0.0)))
    m.box((-0.02, -0.95, 0.30), (0.02, 0.95, 0.34), STEEL, bevel=0.002)
    m.notes.append("carriage bolt heads stand 5 mm proud of the slats (hardware)")
    return m


# ---------------------------------------------------------------- P09 litter bin

def litter_bin():
    m = geo.Model("SM_L1_Furniture_LitterBin", kind="hero",
                  footprint=((-0.375, -0.375, 0.0), (0.375, 0.375, 1.1)),
                  builder="docs/level/L1_block.json P09: 0.75 x 1.1 x 0.75",
                  role="Round litter bin: dark steel bands, vertical timber slats, open top with a galvanised liner")
    S.lathe(m, [(0.0, 0.0), (0.37, 0.0), (0.375, 0.005), (0.375, 0.105), (0.37, 0.11), (0.0, 0.11)], IRON, segs=48)
    n = 24
    for k in range(n):
        m.push(rotz(360.0 * (k + 0.5) / n))
        m.box((0.333, -0.036, 0.11), (0.357, 0.036, 0.975), SLAT, bevel=0.003)
        for z in (0.06, 1.035):
            m.cyl((0.374, 0.0, z), (0.379, 0.0, z), 0.0065, STEEL, segs=6, core=False)
        m.pop()
    revolve_closed(m, [(0.33, 0.97), (0.375, 0.97), (0.375, 1.095), (0.37, 1.1), (0.335, 1.1), (0.33, 1.095)],
                   IRON, segs=48)
    revolve_closed(m, [(0.326, 0.11), (0.333, 0.11), (0.333, 0.975), (0.326, 0.975)], IRON, segs=48)
    # Liner: galvanised drum with a rolled rim and two wire handles.
    S.lathe(m, [(0.0, 0.115), (0.302, 0.115), (0.306, 0.122), (0.306, 0.13), (0.0, 0.13)], GALV, segs=40)
    revolve_closed(m, [(0.300, 0.125), (0.306, 0.125), (0.306, 1.045), (0.300, 1.045)], GALV, segs=40)
    revolve_closed(m, [(0.300, 1.045), (0.306, 1.045), (0.316, 1.052), (0.318, 1.062), (0.310, 1.068),
                       (0.302, 1.062)], GALV, segs=40)
    for sx in (-1, 1):
        path = [(sx * 0.296, -0.06, 1.0), (sx * 0.28, -0.05, 1.035), (sx * 0.272, 0.0, 1.05),
                (sx * 0.28, 0.05, 1.035), (sx * 0.296, 0.06, 1.0)]
        S.sweep(m, path, S.circle(0.0035, 6), GALV, up=(1, 0, 0))
    m.notes.append("24 slats between a cast base and a top band; slat screws stand 4 mm proud (hardware)")
    return m


# ---------------------------------------------------------------- P10, P11 bollard

def bollard():
    m = geo.Model("SM_L1_Furniture_Bollard", kind="prop",
                  footprint=((-0.06, -0.06, 0.0), (0.06, 0.06, 0.6)),
                  builder="docs/level/L1_block.json P10, P11: 0.12 x 0.6 x 0.12",
                  role="Black steel bollard at the pavement edge")
    S.lathe(m, [(0.0, 0.0), (0.06, 0.0), (0.06, 0.465), (0.055, 0.47), (0.055, 0.49), (0.06, 0.495),
                (0.06, 0.53), (0.057, 0.548), (0.048, 0.568), (0.034, 0.585), (0.016, 0.596), (0.0, 0.6)],
            IRON, segs=24)
    return m


# ---------------------------------------------------------------- P12 cycle hoop

def cycle_hoop():
    m = geo.Model("SM_L1_Furniture_CycleHoop", kind="prop",
                  footprint=((-0.15, -0.03, 0.0), (0.15, 0.03, 0.6)),
                  builder="docs/level/L1_block.json P12: 0.3 x 0.6 x 0.06",
                  role="Black steel cycle hoop, a bent 60 mm tube set in the pavement")
    r, rc, zc = 0.03, 0.12, 0.45
    path = [(-rc, 0.0, 0.0), (-rc, 0.0, 0.2), (-rc, 0.0, zc)]
    for k in range(1, 12):
        p = math.pi - math.pi * k / 12
        path.append((rc * math.cos(p), 0.0, zc + rc * math.sin(p)))
    path += [(rc, 0.0, zc), (rc, 0.0, 0.2), (rc, 0.0, 0.0)]
    S.sweep(m, path, S.circle(r, 16), IRON, up=(0, 1, 0))
    for x in (-rc, rc):
        S.lathe(m, [(0.0, 0.0), (0.036, 0.0), (0.036, 0.008), (0.031, 0.014), (0.0, 0.014)], IRON, segs=16,
                core=False, at=Matrix.Translation((x, 0.0, 0.0)))
    m.notes.append("ground collars 6 mm beyond the 60 mm footprint depth (hardware)")
    return m


# ---------------------------------------------------------------- P13 sign pole

def sign_pole():
    m = geo.Model("SM_L1_Furniture_SignPole", kind="prop",
                  footprint=((-0.04, -0.04, 0.0), (0.04, 0.04, 2.4)),
                  builder="docs/level/L1_block.json P13: 0.08 x 2.4 x 0.08",
                  role="Galvanised sign pole with no sign plate, two empty band clips")
    S.lathe(m, [(0.0, 0.0), (0.038, 0.0), (0.038, 2.36), (0.0, 2.36)], GALV, segs=20)
    S.lathe(m, [(0.0, 2.355), (0.04, 2.355), (0.04, 2.382), (0.032, 2.396), (0.0, 2.4)], INK, segs=20)
    for zc in (1.92, 2.22):
        revolve_closed(m, [(0.0375, zc - 0.016), (0.0425, zc - 0.016), (0.0425, zc + 0.016), (0.0375, zc + 0.016)],
                       GALV, segs=20, core=False)
        m.box((-0.014, 0.040, zc - 0.016), (-0.004, 0.068, zc + 0.016), GALV, bevel=0.001, core=False)
        m.box((0.004, 0.040, zc - 0.016), (0.014, 0.068, zc + 0.016), GALV, bevel=0.001, core=False)
        m.cyl((-0.02, 0.058, zc), (0.02, 0.058, zc), 0.004, GALV, segs=6, core=False)
    m.notes.append("two empty band clips (lugs to the north) project 28 mm beyond the footprint (hardware)")
    return m


def all_models():
    return [street_lamp(), bus_shelter(), bench(), litter_bin(), bollard(), cycle_hoop(), sign_pole()]