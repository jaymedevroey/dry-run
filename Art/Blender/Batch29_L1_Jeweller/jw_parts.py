"""The parts the game moves or breaks (door leaves, the stair window's lower sash, the shop window pane, the shutter
curtain, the basement grille and pane) and the wall-mounted props (lamps, bell box, meter box, junction box).
Moving parts: built in level plan coordinates inside their facade frame, then moved so the pivot is the model's
origin (the pivot's level position goes to placement.json, yaw 0). Props: built facing Blender +y (Unity +z), pivot
at the JSON reference point, placed with the JSON (or wall-normal) yaw."""

import math

from mathutils import Matrix, Vector

from drylib import kit_l1 as K
from drylib import shapes as SH
import jwlib as J
from jwlib import T, DARK, LIGHT, GLASS, IRON

BRASS = "Brass_Aged"
STEEL = "Steel_Painted_Secure"
SS = "Stainless_Brushed"


def world(frame, p):
    return frame @ Vector(p)


def glazed_leaf(m, x0, x1, hinge_left, active, letter, y0=0.03, y1=0.075, z0=0.015, z1=2.09):
    """One leaf of the jeweller's glazed pair (facade frame): stiles and rails with an inner ovolo bead, a sheet of
    glass held by beads both sides, a long brass pull on the outside at the meeting stile, butt hinges inside;
    the active leaf has the lock's escutcheon, the passive one the letter plate in its bottom rail."""
    st, tr, br = 0.085, 0.085, 0.20
    m.box((x0, y0, z0), (x0 + st, y1, z1), DARK, bevel=0.003)
    m.box((x1 - st, y0, z0), (x1, y1, z1), DARK, bevel=0.003)
    m.box((x0 + st, y0, z1 - tr), (x1 - st, y1, z1), DARK, bevel=0.003)
    m.box((x0 + st, y0, z0), (x1 - st, y1, z0 + br), DARK, bevel=0.003)
    m.box((x0 + st, y0 + 0.012, z0 + br + 0.45), (x1 - st, y1 - 0.012, z0 + br + 0.47), DARK) if False else None
    gx0, gx1, gz0, gz1 = x0 + st, x1 - st, z0 + br, z1 - tr
    ym = (y0 + y1) / 2
    m.box((gx0 - 0.008, ym - 0.004, gz0 - 0.008), (gx1 + 0.008, ym + 0.004, gz1 + 0.008), GLASS)
    for (ya, yb) in ((y0 - 0.004, ym - 0.004), (ym + 0.004, y1)):
        for (p, q) in (((gx0, ya, gz0), (gx1, yb, gz0 + 0.016)), ((gx0, ya, gz1 - 0.016), (gx1, yb, gz1)),
                       ((gx0, ya, gz0 + 0.016), (gx0 + 0.016, yb, gz1 - 0.016)),
                       ((gx1 - 0.016, ya, gz0 + 0.016), (gx1, yb, gz1 - 0.016))):
            m.box(p, q, DARK, bevel=0.002)
    meet = x1 if hinge_left else x0
    hx = meet - 0.045 if hinge_left else meet + 0.045
    yo = y0 - 0.055
    m.cyl((hx, yo, 0.70), (hx, yo, 1.50), 0.0125, BRASS, segs=10)
    for z in (0.76, 1.44):
        m.cyl((hx, yo, z), (hx, y0, z), 0.007, BRASS, segs=8)
        m.cyl((hx, y0 - 0.004, z), (hx, y0, z), 0.016, BRASS, segs=10)
    if active:
        ex = meet - 0.045 if hinge_left else meet + 0.045
        m.box((ex - 0.018, y0 - 0.006, 1.00), (ex + 0.018, y0, 1.075), BRASS, bevel=0.003)
        m.cyl((ex, y0 - 0.010, 1.045), (ex, y0 - 0.006, 1.045), 0.0115, BRASS, segs=12)
        m.box((ex - 0.002, y0 - 0.011, 1.022), (ex + 0.002, y0 - 0.010, 1.052), "Plastic_Dark")
    if letter:
        c = (x0 + x1) / 2
        m.box((c - 0.13, y0 - 0.006, z0 + 0.07), (c + 0.13, y0, z0 + 0.145), BRASS, bevel=0.003)
        m.box((c - 0.115, y0 - 0.010, z0 + 0.085), (c + 0.115, y0 - 0.006, z0 + 0.13), BRASS, bevel=0.002)
        m.cyl((c - 0.115, y0 - 0.011, z0 + 0.128), (c + 0.115, y0 - 0.011, z0 + 0.128), 0.004, BRASS, segs=6)
    hxk = x0 if hinge_left else x1
    J.hinge_knuckles(m, hxk, y1, (0.22, 1.02, 1.82), r=0.008, slot=BRASS)


def steel_leaf(m, x0, x1, z0, z1, y0, y1, hinge_left, outside="lever", hinges_out=False, ribs=True, label=True):
    """A flush steel security leaf (facade frame): folded edges, two pressed ribs, a stainless kick plate; outside
    furniture 'lever' (lever on a long backplate with the cylinder under it) or 'cylinder' (escutcheon only, a fire
    exit); heavy hinge knuckles on the face they show on."""
    m.box((x0, y0, z0), (x1, y1, z1), STEEL, bevel=0.004)
    for x in (x0 + 0.012, x1 - 0.016):
        m.box((x, y0 - 0.002, z0 + 0.02), (x + 0.004, y0, z1 - 0.02), STEEL)            # edge folds
    if ribs:
        for zr in (z0 + 0.70, z0 + 1.45):
            m.box((x0 + 0.10, y0 - 0.003, zr), (x1 - 0.10, y0, zr + 0.03), STEEL, bevel=0.0015)
    m.box((x0 + 0.03, y0 - 0.0025, z0 + 0.01), (x1 - 0.03, y0, z0 + 0.26), SS)              # kick plate
    lx = x1 - 0.075 if hinge_left else x0 + 0.075
    if outside == "lever":
        m.box((lx - 0.024, y0 - 0.008, z0 + 0.86), (lx + 0.024, y0, z0 + 1.15), SS, bevel=0.003)
        m.cyl((lx, y0 - 0.008, z0 + 1.07), (lx, y0 - 0.055, z0 + 1.07), 0.010, SS, segs=10)
        tip = lx - 0.13 if hinge_left else lx + 0.13
        m.bar((lx, y0 - 0.058, z0 + 1.07), (tip, y0 - 0.058, z0 + 1.07), 0.022, 0.016, SS, up=(0, -1, 0),
              bevel=0.003)
        m.cyl((lx, y0 - 0.008, z0 + 0.93), (lx, y0 - 0.014, z0 + 0.93), 0.016, SS, segs=12)
        m.box((lx - 0.002, y0 - 0.015, z0 + 0.915), (lx + 0.002, y0 - 0.014, z0 + 0.945), "Plastic_Dark")
    else:
        m.box((lx - 0.022, y0 - 0.006, z0 + 0.97), (lx + 0.022, y0, z0 + 1.07), SS, bevel=0.003)
        m.cyl((lx, y0 - 0.006, z0 + 1.02), (lx, y0 - 0.012, z0 + 1.02), 0.0115, SS, segs=12)
        m.box((lx - 0.002, y0 - 0.013, z0 + 1.005), (lx + 0.002, y0 - 0.012, z0 + 1.035), "Plastic_Dark")
    if label:
        m.box((lx - 0.06, y0 - 0.0015, z0 + 1.45), (lx + 0.03, y0, z0 + 1.51), "Plastic_White_Aged")
    hx = x0 if hinge_left else x1
    hy = y0 if hinges_out else y1
    J.hinge_knuckles(m, hx, hy, (z0 + 0.20, z0 + 1.00, z0 + 1.80), r=0.012, h=0.12, slot=STEEL)


def curtain(m, x0, x1, y0, y1, zb, length, pitch=0.075):
    """The roller shutter's curtain from its bottom bar at zb: curved steel laths (one section extruded across the
    width), end locks, the bottom bar with two lift handles and the lock."""
    bar_h = 0.06
    z = zb + bar_h
    pts = []
    top = zb + length
    while z < top - 1e-6:
        zz = min(pitch, top - z)
        pts += [(y0 + 0.006, z), (y0, z + 0.18 * zz), (y0, z + 0.70 * zz), (y0 + 0.004, z + 0.86 * zz),
                (y0 + 0.009, z + 0.94 * zz)]
        z += zz
    outline = pts + [(y0 + 0.006, top), (y1 - 0.004, top), (y1 - 0.004, zb + bar_h)]
    SH.plate(m, outline, 0.0, x1 - x0, "Galvanised", at=K._yz_frame(x0))
    for x in (x0 - 0.008, x1 - 0.004):
        m.box((x, y0 + 0.006, zb + bar_h), (x + 0.012, y1 - 0.006, top), "Galvanised")       # end locks
    m.box((x0 - 0.008, y0 - 0.006, zb), (x1 + 0.008, y1, zb + bar_h), "Galvanised", bevel=0.003)
    m.box((x0 - 0.008, y0 - 0.002, zb - 0.008), (x1 + 0.008, y1 - 0.004, zb), "Rubber_Smooth")
    c = (x0 + x1) / 2
    for hx in (x0 + 0.6, x1 - 0.6):
        m.bar((hx - 0.06, y0 - 0.006, zb + 0.03), (hx - 0.06, y0 - 0.035, zb + 0.03), 0.012, 0.012, SS)
        m.bar((hx + 0.06, y0 - 0.006, zb + 0.03), (hx + 0.06, y0 - 0.035, zb + 0.03), 0.012, 0.012, SS)
        m.bar((hx - 0.066, y0 - 0.035, zb + 0.03), (hx + 0.066, y0 - 0.035, zb + 0.03), 0.014, 0.012, SS)
    m.box((c - 0.035, y0 - 0.012, zb + 0.008), (c + 0.035, y0 - 0.006, zb + 0.052), SS, bevel=0.002)
    m.cyl((c, y0 - 0.012, zb + 0.03), (c, y0 - 0.017, zb + 0.03), 0.011, SS, segs=12)
    m.box((c - 0.0018, y0 - 0.018, zb + 0.02), (c + 0.0018, y0 - 0.017, zb + 0.04), "Plastic_Dark")


def grille(m, o4):
    """The basement grille on the facade (south frame = level axes): flat-bar frame, seven square wrought bars, a
    middle rail, hinge straps and knuckles on the west pins, a hasp over the staple and the padlock through it."""
    x0, x1, z0, z1 = o4.u + 0.006, o4.u1 - 0.006, o4.sill + 0.006, o4.head - 0.006
    y0, y1 = -0.052, -0.038
    for (p, q) in (((x0, y0, z0), (x0 + 0.04, y1, z1)), ((x1 - 0.04, y0, z0), (x1, y1, z1)),
                   ((x0 + 0.04, y0, z0), (x1 - 0.04, y1, z0 + 0.04)), ((x0 + 0.04, y0, z1 - 0.04), (x1 - 0.04, y1, z1)),
                   ((x0 + 0.04, y0 - 0.004, (z0 + z1) / 2 - 0.016), (x1 - 0.04, y1 + 0.004, (z0 + z1) / 2 + 0.016))):
        m.box(p, q, IRON, bevel=0.002)
    for i in range(7):
        x = x0 + 0.04 + (x1 - x0 - 0.08) * (i + 1) / 8
        m.box((x - 0.008, y0 - 0.002, z0 + 0.02), (x + 0.008, y1 + 0.002, z1 - 0.02), IRON, bevel=0.002)
    hx = o4.u - 0.025
    for z in (o4.sill + 0.07, o4.head - 0.15):
        for zz in (z - 0.045, z + 0.09):
            m.cyl((hx, -0.08, zz), (hx, -0.08, zz + 0.035 if zz > z else zz + 0.04), 0.011, IRON, segs=8)
        m.box((hx, -0.092, z - 0.045), (x0 + 0.20, -0.078, z - 0.01), IRON, bevel=0.002)
        m.box((hx, -0.092, z + 0.09), (x0 + 0.20, -0.078, z + 0.125), IRON, bevel=0.002)
        m.box((x0, -0.078, z - 0.045), (x0 + 0.20, y0, z + 0.125), IRON) if False else None
        m.box((x0 + 0.02, -0.078, z - 0.045), (x0 + 0.20, y0, z - 0.01), IRON)
        m.box((x0 + 0.02, -0.078, z + 0.09), (x0 + 0.20, y0, z + 0.125), IRON)
    m.box((x1 - 0.06, -0.110, 0.275), (o4.u1 + 0.08, -0.104, 0.345), IRON, bevel=0.002)      # hasp
    m.box((x1 - 0.06, -0.104, 0.275), (x1 - 0.02, y0, 0.345), IRON)
    px = o4.u1 + 0.0425
    m.box((px - 0.024, -0.132, 0.17), (px + 0.024, -0.106, 0.235), BRASS, bevel=0.004)        # padlock body
    m.cyl((px, -0.1325, 0.195), (px, -0.136, 0.195), 0.007, "Plastic_Dark", segs=8)
    for dx in (-0.013, 0.013):
        m.cyl((px + dx, -0.119, 0.235), (px + dx, -0.119, 0.315), 0.0045, SS, segs=8)
    m.cyl((px - 0.0175, -0.119, 0.315), (px + 0.0175, -0.119, 0.315), 0.0045, SS, segs=8)
    return {"pivot": (hx, -0.08, o4.sill)}


def basement_pane(m, pane):
    """The pane at the foot of the light shaft (level z 0.2, sill -1.1, head -0.3): painted frame, glass, a turn
    handle on the utility side."""
    (ax, az), (bx, bz) = pane["a"], pane["b"]
    x0, x1, z0, z1 = ax + 0.02, bx - 0.02, pane["sill"] + 0.01, pane["head"] - 0.01
    y0, y1 = az, az + 0.045
    for (p, q) in (((x0, y0, z0), (x0 + 0.05, y1, z1)), ((x1 - 0.05, y0, z0), (x1, y1, z1)),
                   ((x0 + 0.05, y0, z0), (x1 - 0.05, y1, z0 + 0.06)), ((x0 + 0.05, y0, z1 - 0.05), (x1 - 0.05, y1, z1))):
        m.box(p, q, LIGHT, bevel=0.003)
    m.box((x0 + 0.045, y0 + 0.018, z0 + 0.055), (x1 - 0.045, y0 + 0.024, z1 - 0.045), GLASS)
    J._putty(m, x0 + 0.05, x1 - 0.05, z0 + 0.06, z1 - 0.05, y0 + 0.018)
    c = (x0 + x1) / 2
    m.box((c - 0.02, y1, z0 + 0.02), (c + 0.02, y1 + 0.01, z0 + 0.07), BRASS, bevel=0.002)
    m.bar((c, y1 + 0.02, z0 + 0.045), (c + 0.08, y1 + 0.02, z0 + 0.045), 0.014, 0.01, BRASS)
    m.cyl((c, y1 + 0.01, z0 + 0.045), (c, y1 + 0.025, z0 + 0.045), 0.008, BRASS, segs=8)
    return {"pivot": (c, y1, pane["head"])}

# ---------------------------------------------------------------- props (local frame, front +y, pivot at origin)


def lantern(m):
    """P03: the swan-neck bracket lantern by the front door (pivot on the wall at the back plate's centre): the kit's
    bracket lamp turned to face +y, a scrolled stay and a finial."""
    with K.at(m, Matrix.Rotation(math.pi, 4, "Z")):
        K.wall_lamp(m, 0.0, -0.25, lit=True, arm=0.20)
        m.cyl((0.0, -0.20, 0.20), (0.0, -0.20, 0.26), 0.012, IRON, segs=8)
        m.cyl((0.0, -0.20, 0.26), (0.0, -0.20, 0.30), 0.02, IRON, segs=8)
        for k in range(6):
            a0, a1 = math.pi * k / 6, math.pi * (k + 1) / 6
            r = 0.045
            p0 = (0.0, -0.02 - 0.06 + r * math.cos(a0) * 0 - 0.05 * (k / 6), 0.06 + r * math.sin(a0))
            p1 = (0.0, -0.02 - 0.06 - 0.05 * ((k + 1) / 6), 0.06 + r * math.sin(a1))
            m.cyl(p0, p1, 0.006, IRON, segs=6)
    return {"light_local": (0.0, 0.20, -0.10)}


def bulkhead(m):
    """P04, P05: a black bulkhead downlight 0.3 x 0.2 x 0.3 (pivot at its box centre): back plate, a hood sloping
    to the front, the diffuser underneath (the glowing part), a cable gland."""
    m.box((-0.15, -0.15, -0.10), (0.15, -0.135, 0.10), IRON, bevel=0.004)
    J.prism(m, [(-0.13, -0.135), (0.13, -0.135), (0.13, 0.15), (-0.13, 0.15)], -0.06, -0.02, IRON)
    with K.at(m, J.XZ_FRAME):
        pass
    with K.at(m, Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))):
        J.prism(m, [(-0.135, -0.02), (0.15, -0.02), (0.15, 0.0), (-0.135, 0.09)], -0.13, 0.13, IRON)
    m.box((-0.12, -0.12, -0.075), (0.12, 0.135, -0.06), "Emit_Lamp_Warm")
    m.box((-0.13, -0.135, -0.08), (0.13, 0.15, -0.075), IRON) if False else None
    for x in (-0.13, 0.125):
        m.box((x, -0.135, -0.085), (x + 0.005, 0.15, -0.06), IRON)
    m.box((-0.13, 0.145, -0.085), (0.13, 0.15, -0.06), IRON)
    m.cyl((0.0, -0.14, 0.10), (0.0, -0.14, 0.13), 0.012, "Plastic_Dark", segs=8) if False else None
    return {"light_local": (0.0, 0.0, -0.12)}


def bell_box(m, w=0.35, h=0.45, d=0.15):
    """P34: the alarm bell box (grey steel cover on a backplate, sound louvres, a strobe lens across the foot, cover
    screws), no maker's name."""
    m.box((-w / 2 + 0.01, -d / 2, -h / 2 + 0.01), (w / 2 - 0.01, -d / 2 + 0.02, h / 2 - 0.01), "Paint_Enclosure_Grey",
          bevel=0.003)
    m.box((-w / 2, -d / 2 + 0.02, -h / 2 + 0.05), (w / 2, d / 2 - 0.02, h / 2), "Paint_Enclosure_Grey", bevel=0.02,
          seg=2)
    m.box((-w / 2 + 0.03, d / 2 - 0.02, -h / 2 + 0.08), (w / 2 - 0.03, d / 2, h / 2 - 0.03), "Paint_Enclosure_Grey",
          bevel=0.01)
    for i in range(6):
        z = h / 2 - 0.08 - i * 0.03
        m.box((-0.09, d / 2 - 0.0005, z), (0.09, d / 2 + 0.002, z + 0.01), "Plastic_Dark")
    m.box((-w / 2 + 0.02, -d / 2 + 0.03, -h / 2), (w / 2 - 0.02, d / 2 - 0.03, -h / 2 + 0.05), "Emit_Orange",
          bevel=0.006)
    for x in (-0.14, 0.14):
        m.cyl((x, d / 2 - 0.02, -h / 2 + 0.08), (x, d / 2 - 0.016, -h / 2 + 0.08), 0.007, SS, segs=8) if False \
            else m.cyl((x, d / 2, h / 2 - 0.06), (x, d / 2 + 0.003, h / 2 - 0.06), 0.007, SS, segs=8)


def meter_box(m, w=0.20, h=0.30, d=0.12):
    """P35: a pale plastic meter box: body, a door with its frame groove and a reading window, the latch."""
    m.box((-w / 2, -d / 2, -h / 2), (w / 2, d / 2 - 0.012, h / 2), "Plastic_White_Aged", bevel=0.008)
    m.box((-w / 2 + 0.012, d / 2 - 0.012, -h / 2 + 0.012), (w / 2 - 0.012, d / 2, h / 2 - 0.012),
          "Plastic_White_Aged", bevel=0.004)
    m.box((-0.05, d / 2, 0.03), (0.05, d / 2 + 0.002, 0.09), GLASS)
    m.box((-0.012, d / 2, -0.09), (0.012, d / 2 + 0.008, -0.06), "Plastic_Dark", bevel=0.002)
    m.cyl((0.0, -d / 2 + 0.01, -h / 2), (0.0, -d / 2 + 0.01, -h / 2 - 0.03), 0.014, "Paint_Enclosure_Grey", segs=8)


def junction_box(m, w=0.15, h=0.25, d=0.10):
    """P36: a pale plastic junction box with a screwed lid and a cable gland under it."""
    m.box((-w / 2, -d / 2, -h / 2), (w / 2, d / 2 - 0.01, h / 2), "Plastic_White_Aged", bevel=0.006)
    m.box((-w / 2 + 0.005, d / 2 - 0.01, -h / 2 + 0.005), (w / 2 - 0.005, d / 2, h / 2 - 0.005),
          "Plastic_White_Aged", bevel=0.004)
    for x in (-w / 2 + 0.02, w / 2 - 0.02):
        for z in (-h / 2 + 0.02, h / 2 - 0.02):
            m.cyl((x, d / 2, z), (x, d / 2 + 0.002, z), 0.006, SS, segs=8)
    m.cyl((0.0, 0.0, -h / 2), (0.0, 0.0, -h / 2 - 0.025), 0.013, "Plastic_Dark", segs=8)
