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
LANTERN_GLASS = "Glass_Window"
STEEL = "Steel_Painted"
GLASS = "Glass_Laminated"
CLAMP = "Stainless_Brushed"
HARDWOOD = "Timber_Hardwood"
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
        # Pane: clear glass set 4 mm in from the bars' outer faces (the lamp inside is the emitter).
        a0, a1 = hz(z0) - 0.004, hz(z1) - 0.004
        hexa(m, [(a0 - 0.004, -(a0 - 0.004), z0), (a0, -(a0 - 0.004), z0), (a0, a0 - 0.004, z0),
                 (a0 - 0.004, a0 - 0.004, z0), (a1 - 0.004, -(a1 - 0.004), z1), (a1, -(a1 - 0.004), z1),
                 (a1, a1 - 0.004, z1), (a1 - 0.004, a1 - 0.004, z1)], LANTERN_GLASS)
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
    # the lamp: a frosted lantern-shaped bulb on the holder, the only emitter
    S.lathe(m, [(0.0, 3.32), (0.024, 3.32), (0.028, 3.345), (0.052, 3.40), (0.058, 3.46), (0.052, 3.53),
                (0.034, 3.585), (0.012, 3.605), (0.0, 3.61)], LAMP, segs=16)
    # four slim gas-style mantle stays from the tray to the top frame, seen through the glass
    for sx, sy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        m.cyl((sx * 0.07, sy * 0.07, 3.24), (sx * 0.10, sy * 0.10, 3.70), 0.004, IRON, segs=4)
    frustum(m, 0.170, z1, 0.170, 3.73, IRON)
    # Canopy: brim, hipped roof, vent crown and finial.
    frustum(m, 0.175, 3.73, 0.175, 3.75, IRON)
    frustum(m, 0.165, 3.75, 0.05, 3.90, IRON)
    S.lathe(m, [(0.0, 3.90), (0.05, 3.90), (0.05, 3.915), (0.042, 3.93), (0.042, 3.945), (0.0, 3.945)], IRON, segs=16)
    S.lathe(m, [(0.0, 3.945), (0.034, 3.945), (0.034, 3.96), (0.02, 3.972), (0.012, 3.99), (0.022, 4.008),
                (0.026, 4.024), (0.022, 4.04), (0.01, 4.056), (0.006, 4.08), (0.0, 4.1)], IRON, segs=16)
    m.notes.append("ladder bar and its ball ends project 0.086 m beyond the 0.35 m footprint on x (hardware)")
    m.notes.append("light source: lantern centre, local Unity (0, 3.47, 0); clear panes (Glass_Window), the frosted "
                   "bulb inside is the Emit_Lamp_Warm emitter")
    return m

# ---------------------------------------------------------------- P07 bus shelter

def _clamp(m, x0, x1, y0, y1, zc, bolt_axis, bolt_at):
    m.box((x0, y0, zc - 0.03), (x1, y1, zc + 0.03), CLAMP, bevel=0.002)
    p0 = Vector(bolt_at)
    m.cyl(p0, p0 + Vector(bolt_axis) * 0.006, 0.008, CLAMP, segs=12)


def bus_shelter():
    """P07 at arm's length (smallfixes): a light glass shelter, not a box. Dark steel frame of 100 x 60 hollow posts on
    bolted base plates; three 10 mm laminated back panes and the north end pane, each standing in a bottom and a top
    channel and held by stainless edge clamps, with a row of frit dots at eye height (the manifestation that makes
    clear glass read); a mono-pitch roof falling to the back: fascia frame, rafters over the posts, three 12 mm glass
    panes with cover strips; a head rail over the open front; a stainless perch rail in the north bay; a timetable case
    on the back pane above it."""
    m = geo.Model("SM_L1_Furniture_BusShelter", kind="hero",
                  footprint=((-0.7, -2.6, 0.0), (0.7, 2.6, 2.3)),
                  builder="docs/level/L1_block.json P07: 1.4 x 2.3 x 5.2, open east side",
                  role="Bus shelter on the quay: dark steel frame, clear laminated glass back and north end in "
                       "channels, glazed mono-pitch roof, perch rail, timetable case")
    F = IRON
    xb, xf = -0.60, 0.56
    ys = (-2.50, -0.835, 0.835, 2.50)
    rise = 0.07
    zc = 2.160

    def roof_under(x):
        """Underside of the roof frame (the fascia's bottom) at x: it falls 70 mm from the front to the back."""
        return zc + rise * x / 1.4

    # ---- posts on base plates
    posts = [(xb, y) for y in ys] + [(xf, -2.50), (xf, 2.50)]
    for x, y in posts:
        m.box((x - 0.05, y - 0.03, 0.012), (x + 0.05, y + 0.03, roof_under(x) + 0.01), F, bevel=0.004)
        m.box((x - 0.10, y - 0.08, 0.0), (x + 0.10, y + 0.08, 0.012), F, bevel=0.002, skip=("-z",))
        for dx, dy in ((-0.075, -0.055), (0.075, -0.055), (0.075, 0.055), (-0.075, 0.055)):
            m.cyl((x + dx, y + dy, 0.012), (x + dx, y + dy, 0.024), 0.011, F, segs=6)
            m.cyl((x + dx, y + dy, 0.024), (x + dx, y + dy, 0.034), 0.006, CLAMP, segs=6)
        m.box((x - 0.052, y - 0.032, roof_under(x) - 0.004), (x + 0.052, y + 0.032, roof_under(x) + 0.01), F)
    # ---- roof, in its own tilted frame (local z up from the fascia's bottom, x towards the open front)
    th = math.atan2(rise, 1.4)
    m.push(Matrix.Translation((0.0, 0.0, zc)) @ Matrix.Rotation(-th, 4, "Y"))
    m.box((-0.70, -2.60, 0.0), (-0.64, 2.60, 0.10), F, bevel=0.003)            # back fascia
    m.box((0.64, -2.60, 0.0), (0.70, 2.60, 0.10), F, bevel=0.003)              # front fascia
    m.box((-0.64, -2.60, 0.0), (0.64, -2.54, 0.10), F, bevel=0.003)
    m.box((-0.64, 2.54, 0.0), (0.64, 2.60, 0.10), F, bevel=0.003)
    for y in ys[1:3]:
        m.box((-0.64, y - 0.03, 0.01), (0.64, y + 0.03, 0.085), F, bevel=0.002)
    m.box((-0.64, -0.02, 0.03), (0.64, 0.02, 0.085), F)                        # purlin under the middle pane
    for y0, y1 in ((-2.54, -0.865), (-0.805, 0.805), (0.865, 2.54)):
        m.box((-0.64, y0, 0.085), (0.64, y1, 0.097), GLASS)                     # 12 mm laminated
    for y in ys[1:3]:
        m.box((-0.66, y - 0.035, 0.097), (0.66, y + 0.035, 0.106), F, bevel=0.002)   # cover strips
    m.box((-0.70, -2.60, 0.10), (-0.64, 2.60, 0.106), F)                       # drip edge over the back fascia
    m.pop()
    # ---- head rail over the open front
    top_f = roof_under(xf)
    m.box((xf - 0.03, -2.47, top_f - 0.09), (xf + 0.03, 2.47, top_f), F, bevel=0.003)
    # ---- glazing: back panes and the north end pane in channels, clamps, frit dots
    zg0 = 0.17
    bays = [(ys[i] + 0.042, ys[i + 1] - 0.042) for i in range(3)]
    zt_b = roof_under(xb) - 0.09
    for y0, y1 in bays:
        m.box((xb - 0.005, y0, zg0), (xb + 0.005, y1, zt_b), GLASS)
        for ye in (y0, y1 - 0.012):                                             # edge gaskets: the pane reads
            m.box((xb - 0.007, ye, zg0 + 0.02), (xb + 0.007, ye + 0.012, zt_b - 0.02), INK)
        m.box((xb - 0.025, y0 - 0.01, 0.10), (xb + 0.025, y1 + 0.01, zg0 + 0.02), F, bevel=0.002)   # bottom channel
        m.box((xb - 0.025, y0 - 0.01, zt_b - 0.02), (xb + 0.025, y1 + 0.01, zt_b + 0.05), F, bevel=0.002)
        for zc_ in (0.55, 1.55):
            _clamp(m, xb - 0.018, xb + 0.018, y0 - 0.03, y0 + 0.035, zc_, (1, 0, 0), (xb + 0.018, y0 + 0.012, zc_))
            _clamp(m, xb - 0.018, xb + 0.018, y1 - 0.035, y1 + 0.03, zc_, (1, 0, 0), (xb + 0.018, y1 - 0.012, zc_))
        y = y0 + 0.06
        while y < y1 - 0.05:                                                    # frit dots, inner face
            m.box((xb + 0.0052, y - 0.014, 1.47), (xb + 0.0064, y + 0.014, 1.498), "Plastic_White")
            y += 0.07
    xa, xz = xb + 0.055, xf - 0.055
    yn = ys[3]
    zt_n = roof_under(xz) - 0.09
    m.box((xa, yn - 0.005, zg0), (xz, yn + 0.005, roof_under(xa) - 0.09), GLASS)
    m.box((xa - 0.01, yn - 0.025, 0.10), (xz + 0.01, yn + 0.025, zg0 + 0.02), F, bevel=0.002)
    m.box((xa - 0.01, yn - 0.025, roof_under(xa) - 0.11), (xz + 0.01, yn + 0.025, roof_under(xa) - 0.04), F,
          bevel=0.002)
    for zc_ in (0.55, 1.55):
        _clamp(m, xa - 0.03, xa + 0.035, yn - 0.018, yn + 0.018, zc_, (0, -1, 0), (xa + 0.012, yn - 0.018, zc_))
        _clamp(m, xz - 0.035, xz + 0.03, yn - 0.018, yn + 0.018, zc_, (0, -1, 0), (xz - 0.012, yn - 0.018, zc_))
    x = xa + 0.06
    while x < xz - 0.05:
        m.box((x - 0.014, yn - 0.0064, 1.47), (x + 0.014, yn - 0.0052, 1.498), "Plastic_White")
        x += 0.07
    # ---- perch rail in the north bay (the bench P08 stands in the middle and south bays)
    for y in (ys[2] + 0.04, ys[3] - 0.04):
        m.box((xb + 0.05, y - 0.015, 0.66), (xb + 0.21, y + 0.015, 0.71), F, bevel=0.003)
        m.box((xb + 0.05, y - 0.015, 0.50), (xb + 0.07, y + 0.015, 0.71), F, bevel=0.002)
    m.cyl((xb + 0.17, ys[2] + 0.02, 0.745), (xb + 0.17, ys[3] - 0.02, 0.745), 0.038, CLAMP, segs=16)
    m.cyl((xb + 0.17, ys[2] + 0.02, 0.745), (xb + 0.17, ys[2] + 0.005, 0.745), 0.041, F, segs=16)
    m.cyl((xb + 0.17, ys[3] - 0.02, 0.745), (xb + 0.17, ys[3] - 0.005, 0.745), 0.041, F, segs=16)
    # ---- timetable case on the inside of the north back pane, above the perch (invented names only)
    ty0, ty1, tz0, tz1 = 1.18, 1.86, 1.05, 1.90
    xg = xb + 0.005
    for a, b in (((xg, ty0, tz0), (xg + 0.034, ty0 + 0.03, tz1)), ((xg, ty1 - 0.03, tz0), (xg + 0.034, ty1, tz1)),
                 ((xg, ty0 + 0.03, tz0), (xg + 0.034, ty1 - 0.03, tz0 + 0.03)),
                 ((xg, ty0 + 0.03, tz1 - 0.03), (xg + 0.034, ty1 - 0.03, tz1))):
        m.box(a, b, STEEL, bevel=0.002)
    m.box((xg, ty0 + 0.03, tz0 + 0.03), (xg + 0.004, ty1 - 0.03, tz1 - 0.03), PAPER)
    m.box((xg + 0.026, ty0 + 0.03, tz0 + 0.03), (xg + 0.030, ty1 - 0.03, tz1 - 0.03), GLASS)
    xp = xg + 0.004
    m.box((xp, ty0 + 0.05, tz1 - 0.15), (xp + 0.0008, ty1 - 0.05, tz1 - 0.05), INK)
    S.text(m, "QUAY ROAD", 0.045, PAPER, depth=0.0006, width=0.42,
           at=S.frame((xp + 0.0008, (ty0 + ty1) / 2, tz1 - 0.10), (0, 1, 0), (0, 0, 1)))
    S.text(m, "4   12   31", 0.03, INK, depth=0.0006, width=0.3,
           at=S.frame((xp, (ty0 + ty1) / 2, tz1 - 0.19), (0, 1, 0), (0, 0, 1)))
    for i in range(14):
        z = tz1 - 0.24 - i * 0.036
        m.box((xp, ty0 + 0.06, z - 0.006), (xp + 0.0006, ty0 + 0.17, z + 0.006), INK)
        for j in range(4):
            y = ty0 + 0.21 + j * 0.10
            m.box((xp, y, z - 0.005), (xp + 0.0006, y + 0.06, z + 0.005), INK)
    m.notes.append("open side faces east (+x, the road); glass back on the west (canal) side and at the north end")
    m.notes.append("roof falls 70 mm to the back; frit dots (Plastic_White) at 1.47 to 1.50 m on the inner faces")
    m.notes.append("timetable case: 'QUAY ROAD', route numbers and ink rows only (invented, no operator)")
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
            S.lathe(m, [(0.0, 0.45), (0.0095, 0.45), (0.008, 0.4525), (0.0045, 0.4545), (0.0, 0.455)], GALV,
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
        m.box((0.333, -0.036, 0.11), (0.357, 0.036, 0.975), HARDWOOD, bevel=0.003)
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
    # cast bollard: a flared foot that meets the paving, a plain shaft, a raised band, a domed cap
    S.lathe(m, [(0.0, 0.0), (0.060, 0.0), (0.060, 0.006), (0.055, 0.03), (0.052, 0.06), (0.052, 0.44),
                (0.056, 0.446), (0.056, 0.47), (0.052, 0.476), (0.052, 0.5), (0.058, 0.506), (0.058, 0.53),
                (0.054, 0.536), (0.054, 0.56), (0.050, 0.575), (0.040, 0.590), (0.024, 0.598), (0.0, 0.6)],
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
    S.lathe(m, [(0.0, 0.0), (0.040, 0.0), (0.040, 0.012), (0.038, 0.02), (0.038, 2.36), (0.0, 2.36)], GALV, segs=20)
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