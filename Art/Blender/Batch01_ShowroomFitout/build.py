"""Batch 01, showroom fit-out (L1). Every fitted piece JewellerBuilder, SecurityPass and LightingPass place in the
showroom and the consultation room, rebuilt as real shopfitting at the builder's footprints.

    blender.exe --background --factory-startup --python Art/Blender/Batch01_ShowroomFitout/build.py -- --round 1
    options: --no-render (geometry, FBX and metrics only), --only <model name> (one model's views, no set)

Footprints are Unity world metres from the builder (sources named per model); the Blender frame is x east, y north,
z up (Unity x, z, y). Pivots: box pieces at the plan centre of the builder box on its base; hinged leaves at their
hinge (the builder's Door root); the grille at the Shutter root (curtain bottom, centre).
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as X          # noqa: E402
from drylib import geo                  # noqa: E402
from drylib import level_l1 as L1       # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
from drylib import review as RV         # noqa: E402

BATCH = "Batch01_ShowroomFitout"
WV, SS, SP, GL, FF, GV, PD = ("Wood_Veneer", "Stainless_Brushed", "Steel_Painted", "Glass_Laminated", "Fabric_Felt",
                              "Galvanised", "Plastic_Dark")
T = 0.018        # board thickness
ROT_N = Matrix.Rotation(math.radians(-90), 4, "Z")   # canonical staff side (-X) to north (+Y)

# SecurityPass.Displays and its constants (BedTop 0.9, BedBack 0.9, HousingBottom 1.95, GrilleZ 0.145).
DISPLAYS = [
    dict(name="West", x0=0.1, x1=3.25, side0=3.25, side1=3.3, door0=1.8, door1=2.6, glass0=0.8, glass1=3.25),
    dict(name="East", x0=6.75, x1=9.9, side0=6.7, side1=6.75, door0=7.4, door1=8.2, glass0=6.75, glass1=9.2),
]
BED_TOP, HOUSING_BOTTOM, GRILLE_Z = 0.9, 1.95, 0.145


# Points for the Unity integration package (metrics.json "integration"), collected while the models build.
INTEGRATION = [
    "SecurityPass 'Front Door Contact' (4.9..5.1, y 2.13..2.19, z 0.1..0.13) sits on the top edge of the front frame's "
    "inside head architrave (y 2.09..2.13): touching, not intersecting; move it 10 mm up if a gap is wanted.",
    "LightingPass.BuildFrames stops for the Front Door: keep them as shadow casters (ShadowsOnly) once "
    "SM_Door_Frame_Front_A renders the same stops; otherwise two coplanar stops flicker.",
]


# ---------------------------------------------------------------- shared shopfitting assemblies (canonical frame)
# Canonical frame: long axis Y, customer side +X, staff side -X, floor z = 0.

def feet(m, hx, hy, h, inset=0.07):
    ys = [-hy + inset, hy - inset] + ([0.0] if 2 * hy > 1.5 else [])
    for x in (-hx + inset, hx - inset):
        for y in ys:
            m.cyl((x, y, 0), (x, y, 0.008), 0.022, PD, segs=12, caps=(False, True))       # levelling glide
            m.cyl((x, y, 0.008), (x, y, 0.018), 0.012, SS, segs=6)                          # lock nut
            m.cyl((x, y, 0.018), (x, y, h - 0.01), 0.006, SS, segs=8, caps=(False, False))  # threaded stem
            m.box((x - 0.03, y - 0.03, h - 0.01), (x + 0.03, y + 0.03, h), SS, bevel=0.001)  # mounting plate


def front(m, xf, y0, y1, z0, z1, lock_y=None, round1=False):
    """An 18 mm front at x = xf (facing -X): a 20 mm stainless J-pull rail along its top edge (lip on the face,
    finger groove behind it) and an optional cam lock with a 25 mm stainless rose and a dark key slot.
    round1: the approved round 1 front (12 mm J-pull, 17 mm lock), kept for SM_Case_Tower_A."""
    if round1:
        m.box((xf + 0.001, y0, z0), (xf + T, y1, z1 - 0.012), WV, bevel=0.0015)
        m.box((xf + 0.001, y0, z1 - 0.012), (xf + 0.005, y1, z1), SS)
        m.box((xf + 0.005, y0, z1 - 0.012), (xf + T, y1, z1 - 0.009), SS)
        if lock_y is not None:
            zc = z1 - 0.045
            m.cyl((xf + 0.0004, lock_y, zc), (xf + 0.004, lock_y, zc), 0.0085, SS, segs=12)
            m.box((xf, lock_y - 0.0012, zc - 0.005), (xf + 0.001, lock_y + 0.0012, zc + 0.005), PD)
        return
    m.box((xf + 0.001, y0, z0), (xf + T, y1, z1 - 0.02), WV, bevel=0.0015)
    m.box((xf + 0.001, y0, z1 - 0.02), (xf + 0.004, y1, z1), SS, bevel=0.0007)
    m.box((xf + 0.004, y0, z1 - 0.02), (xf + T, y1, z1 - 0.016), SS)
    if lock_y is not None:
        zc = z1 - 0.055
        m.cyl((xf + 0.0004, lock_y, zc), (xf + 0.004, lock_y, zc), 0.0125, SS, segs=12)
        m.box((xf, lock_y - 0.0013, zc - 0.006), (xf + 0.0006, lock_y + 0.0013, zc + 0.006), PD)


def cabinet(m, L, W, zt, kick, fronts, modules=1, round1=False):
    """Lower cabinet: plinth or levelling feet, carcass, customer face panels, staff fronts (drawers or doors)."""
    hx, hy = W / 2, L / 2
    if kick == "plinth":
        zk = 0.1
        m.box((-hx + 0.05, -hy + 0.05, 0), (hx - 0.05, hy - 0.05, zk), SP, skip=("-z",))
    else:
        zk = kick
        feet(m, hx, hy, zk)
    m.box((-hx, -hy, zk), (hx, hy, zk + T), WV, bevel=0.0015)                      # bottom board
    m.box((-hx, -hy, zk + T), (hx, -hy + T, zt - 0.003), WV, bevel=0.0015)          # end panels
    m.box((-hx, hy - T, zk + T), (hx, hy, zt - 0.003), WV, bevel=0.0015)
    m.box((-hx + T, -hy + T, zk + T), (hx - T, hy - T, zt), WV)                     # carcass, seen in the shadow gaps
    cuts = [-hy + T] + [-hy + L * k / modules for k in range(1, modules)] + [hy - T]
    for i in range(modules):
        a = cuts[i] + (0.0015 if i > 0 else 0.0)
        b = cuts[i + 1] - (0.0015 if i < modules - 1 else 0.0)
        m.box((hx - T, a, zk + T), (hx - 0.001, b, zt - 0.003), WV, bevel=0.0015)  # customer face panel
        cols, rows, kind = fronts
        width = (cuts[i + 1] - cuts[i]) / cols
        height = (zt - 0.003 - (zk + 0.002)) / rows
        for c in range(cols):
            y0 = cuts[i] + c * width + 0.0015
            y1 = cuts[i] + (c + 1) * width - 0.0015
            for r in range(rows):
                z0 = zk + 0.002 + r * height + (0.0015 if r > 0 else 0.0)
                z1 = zk + 0.002 + (r + 1) * height - (0.0015 if r < rows - 1 else 0.0)
                if kind == "drawer":
                    lock = (y0 + y1) / 2
                else:
                    lock = y1 - 0.045 if c == 0 else (y0 + 0.045 if cols == 2 else (y0 + y1) / 2)
                front(m, -hx, y0, y1, z0, z1, lock, round1)


def vitrine(m, L, W, zb, zt, modules=1, staff="sliding", top="glass", track="lipped"):
    """Glass case on a deck at zb: stainless frame (rails, 20 mm posts, top lip ring), 9 mm laminated glass set
    5 mm into the rails and posts, felt deck, LED profile with its cable to a grommet in the deck. Staff side:
    sliding doors in a three-lip double track with finger pulls and a ratchet lock, or a hinged glass door on
    patch fittings with a glass-door lock. track 'solid' (Batch41, walk 2): the track as one 30 x 20 mm bar with the
    doors standing in it; its three 2 to 3 mm lips were a pixel wide from the aisle and glinted on and off in brass."""
    hx, hy = W / 2, L / 2
    P = 0.02
    sr = 0.03 if staff == "sliding" else P
    zp1 = zt - 0.03
    joints = [-hy + L * k / modules for k in range(1, modules)]
    edges = [-hy + P] + [v for j in joints for v in (j - 0.01, j + 0.01)] + [hy - P]
    spans = [(edges[k], edges[k + 1]) for k in range(0, len(edges), 2)]

    m.box((hx - P, -hy, zb), (hx, hy, zb + 0.025), SS, bevel=0.001)
    if staff == "sliding" and track == "solid":
        m.box((-hx, -hy, zb), (-hx + sr, hy, zb + 0.02), SS, bevel=0.001)
        staff_top = zb + 0.02
    elif staff == "sliding":
        m.box((-hx, -hy, zb), (-hx + sr, hy, zb + 0.008), SS)
        for a, b in ((0.0, 0.002), (0.0135, 0.0165), (0.028, 0.03)):
            m.box((-hx + a, -hy, zb + 0.008), (-hx + b, hy, zb + 0.02), SS)
        staff_top = zb + 0.02
    else:
        m.box((-hx, -hy, zb), (-hx + P, hy, zb + 0.025), SS, bevel=0.001)
        staff_top = zb + 0.025
    for y0, y1 in ((-hy, -hy + P), (hy - P, hy)):
        m.box((-hx + sr, y0, zb), (hx - P, y1, zb + 0.025), SS, bevel=0.001)
    for j in joints:
        m.box((-hx + sr, j - 0.01, zb), (hx - P, j + 0.01, zb + 0.025), SS, bevel=0.001)
    for ya, yb in spans:
        m.box((-hx + sr, ya, zb), (hx - P, yb, zb + 0.012), FF)

    for y0, y1 in [(-hy, -hy + P), (hy - P, hy)] + [(j - 0.01, j + 0.01) for j in joints]:
        m.box((hx - P, y0, zb + 0.025), (hx, y1, zp1), SS, bevel=0.001)
        m.box((-hx, y0, staff_top), (-hx + P, y1, zp1), SS, bevel=0.001)

    m.box((hx - P, -hy, zp1), (hx, hy, zt), SS, bevel=0.001)
    m.box((-hx, -hy, zp1), (-hx + sr, hy, zt), SS, bevel=0.001)
    for y0, y1 in ((-hy, -hy + P), (hy - P, hy)):
        m.box((-hx + sr, y0, zp1), (hx - P, y1, zt), SS, bevel=0.001)
    for j in joints:
        m.box((-hx + sr, j - 0.01, zp1), (hx - P, j + 0.01, zt), SS, bevel=0.001)
    if top == "glass":
        for ya, yb in spans:
            m.box((hx - P - 0.008, ya, zp1), (hx - P, yb, zt - 0.01), SS)
            m.box((-hx + sr, ya, zp1), (-hx + sr + 0.008, yb, zt - 0.01), SS)
            m.box((-hx + sr + 0.008, ya, zp1), (hx - P - 0.008, ya + 0.008, zt - 0.01), SS)
            m.box((-hx + sr + 0.008, yb - 0.008, zp1), (hx - P - 0.008, yb, zt - 0.01), SS)
            m.box((-hx + sr + 0.0005, ya + 0.0005, zt - 0.01), (hx - P - 0.0005, yb - 0.0005, zt), GL)

    zg0, zg1 = zb + 0.02, zp1 + 0.005
    for ya, yb in spans:
        m.box((hx - P / 2 - 0.0045, ya - 0.005, zg0), (hx - P / 2 + 0.0045, yb + 0.005, zg1), GL)
    for ye in (-hy + P / 2, hy - P / 2):
        m.box((-hx + 0.015, ye - 0.0045, zg0), (hx - 0.015, ye + 0.0045, zg1), GL)

    zc = (zb + zt) / 2
    if staff == "sliding":
        for ya, yb in spans:
            mid = (ya + yb) / 2
            m.box((-hx + 0.0045, ya - 0.005, zb + 0.012), (-hx + 0.0105, mid + 0.015, zg1), GL)
            m.box((-hx + 0.019, mid - 0.015, zb + 0.012), (-hx + 0.025, yb + 0.005, zg1), GL)
            m.box((-hx, mid - 0.045, zc - 0.03), (-hx + 0.0045, mid - 0.015, zc + 0.03), SS, bevel=0.0008)
            m.box((-hx + 0.0145, mid + 0.015, zc - 0.03), (-hx + 0.019, mid + 0.045, zc + 0.03), SS, bevel=0.0008)
            m.box((-hx + 0.025, mid - 0.012, zb + 0.02), (-hx + 0.045, mid + 0.012, zb + 0.058), SS, bevel=0.001)
            # Ratchet lock body on the outer face at the meeting stile: 40 x 25 mm, dark key slot facing the aisle.
            zl = zb + 0.0345
            m.box((-hx + 0.0005, mid - 0.02, zl - 0.0125), (-hx + 0.0045, mid + 0.02, zl + 0.0125), SS)
            m.box((-hx, mid - 0.0013, zl - 0.006), (-hx + 0.0006, mid + 0.0013, zl + 0.006), PD)
    else:
        ya, yb = -hy + P, hy - P
        m.box((-hx + 0.006, ya + 0.003, zb + 0.029), (-hx + 0.016, yb - 0.003, zp1 - 0.004), GL)
        for z0, z1 in ((zb + 0.029, zb + 0.065), (zp1 - 0.04, zp1 - 0.004)):
            m.box((-hx + 0.002, ya + 0.003, z0), (-hx + 0.02, ya + 0.06, z1), SS, bevel=0.001)
        m.box((-hx + 0.002, yb - 0.055, zc - 0.035), (-hx + 0.02, yb - 0.003, zc + 0.035), SS, bevel=0.001)
        m.cyl((-hx, yb - 0.029, zc), (-hx + 0.002, yb - 0.029, zc), 0.009, SS, segs=12, caps=(True, False))

    zled = zp1 if top == "glass" else zt
    m.box((hx - P - 0.016, -hy + P + 0.01, zled - 0.015), (hx - P - 0.002, hy - P - 0.01, zled), SS)
    cx, cy = hx - P - 0.009, hy - P - 0.026
    m.cyl((cx, cy, zb + 0.012), (cx, cy, zled - 0.015), 0.0025, PD, segs=6, caps=(False, False))
    m.cyl((cx, cy, zb + 0.012), (cx, cy, zb + 0.015), 0.009, PD, segs=12, caps=(False, True))


# ---------------------------------------------------------------- models

def counter_case():
    m = geo.Model("SM_Case_Counter_A", kind="prop", footprint=((-0.35, -2.0, 0), (0.35, 2.0, 0.95)),
                  builder="JewellerBuilder.BuildProps: Box Counter West (0.6,0,1.5)-(1.3,0.95,5.5), Counter East (8.7,0,1.5)-(9.4,0.95,5.5)",
                  role="Wall counter case, two 2 m modules: drawers and sliding doors on the staff (wall) side")
    cabinet(m, 4.0, 0.7, 0.60, "plinth", (2, 2, "drawer"), modules=2)
    m.box((-0.35, -2.0, 0.60), (0.35, 2.0, 0.62), WV, bevel=0.002)
    vitrine(m, 4.0, 0.7, 0.62, 0.95, modules=2, staff="sliding")
    m.front = Vector((1, 0, 0))
    m.sides = [("staff", Vector((-1, 0, 0)))]
    m.placements = [("Counter West", (0.95, 0.0, 3.5), 0.0, "Ground/Props/Counter West"),
                    ("Counter East", (9.05, 0.0, 3.5), 180.0, "Ground/Props/Counter East")]
    m.close_target_z = 0.8
    return m


def island_case():
    m = geo.Model("SM_Case_Island_A", kind="prop", footprint=((-1.0, -0.6, 0), (1.0, 0.6, 1.3)),
                  builder="JewellerBuilder.BuildProps: Box Display Island (4,0,2.8)-(6,1.3,4)",
                  role="Island case on levelling feet; cupboards and sliding doors on the north (staff) side")
    m.push(ROT_N)
    cabinet(m, 2.0, 1.2, 0.88, 0.08, (2, 1, "door"))
    m.box((-0.6, -1.0, 0.88), (0.6, 1.0, 0.90), WV, bevel=0.002)
    vitrine(m, 2.0, 1.2, 0.90, 1.30, modules=1, staff="sliding")
    m.pop()
    m.front = Vector((0, -1, 0))
    m.sides = [("staff", Vector((0, 1, 0)))]
    m.placements = [("Display Island", (5.0, 0.0, 3.4), 0.0, "Ground/Props/Display Island")]
    INTEGRATION.append("LightingPass 'Display Strip Island' (4.1..5.9, y 1.30..1.31, z 2.9..2.92) lies on the island's "
                       "glass top. Move the emitter into the case's LED profile under the south top rail (Unity y "
                       "1.255..1.27, z 2.822..2.836, x 4.03..5.97) when SM_Case_Island_A replaces the box.")
    return m


def tower_case():
    m = geo.Model("SM_Case_Tower_A", kind="prop", footprint=((-0.3, -0.3, 0), (0.3, 0.3, 1.5)),
                  builder="JewellerBuilder.BuildProps: Box Display Tower (7,0,3.4)-(7.6,1.5,4)",
                  role="Tower vitrine: cupboard base, hinged glass door on patch fittings, lit canopy")
    m.push(ROT_N)
    cabinet(m, 0.6, 0.6, 0.80, 0.06, (1, 1, "door"), round1=True)
    m.box((-0.3, -0.3, 0.80), (0.3, 0.3, 0.82), WV, bevel=0.002)
    vitrine(m, 0.6, 0.6, 0.82, 1.42, modules=1, staff="hinged", top="canopy")
    m.pop()
    m.box((-0.3, -0.3, 1.42), (0.3, 0.3, 1.5), WV, bevel=0.002)
    m.cyl((0, 0, 1.416), (0, 0, 1.42), 0.035, SS, segs=20, caps=(True, False))
    m.cyl((0, 0, 1.4145), (0, 0, 1.416), 0.026, PD, segs=20, caps=(True, False))
    m.front = Vector((0, 1, 0))
    m.placements = [("Display Tower", (7.3, 0.0, 3.7), 0.0, "Ground/Props/Display Tower")]
    return m


def sales_counter():
    m = geo.Model("SM_Counter_Sales_A", kind="prop", footprint=((-1.7, -0.35, 0), (1.7, 0.35, 0.95)),
                  builder="JewellerBuilder.BuildProps: Box Counter Till (5.6,0,5.4)-(9,0.95,6.1)",
                  role="Sales counter: veneer front to the customer, drawer pedestals and an open till bay to the staff")
    m.box((-1.64, -0.29, 0), (1.64, 0.30, 0.1), SP, skip=("-z",))
    # Top: 29 mm board with a solid lipping on the customer edge, overhanging the front by 30 mm (the builder box
    # allows exactly that: the front sits at y -0.32).
    m.box((-1.7, -0.342, 0.92), (1.7, 0.35, 0.949), WV, bevel=0.003)
    m.box((-1.7, -0.35, 0.92), (1.7, -0.342, 0.949), WV, bevel=0.0025)
    m.cyl((0.75, 0.22, 0.949), (0.75, 0.22, 0.95), 0.032, PD, segs=16)
    for x0, x1 in ((-1.68, -1.662), (1.662, 1.68)):
        m.box((x0, -0.32, 0.1), (x1, 0.349, 0.92), WV, bevel=0.0015)
    # Customer face: three doors below a 20 mm brushed band, a continuous veneer rail above it.
    w = (1.662 * 2) / 3
    for i in range(3):
        a = -1.662 + i * w + (0.0015 if i > 0 else 0)
        b = -1.662 + (i + 1) * w - (0.0015 if i < 2 else 0)
        m.box((a, -0.32, 0.1), (b, -0.302, 0.792), WV, bevel=0.0015)
    m.box((-1.662, -0.32, 0.795), (1.662, -0.302, 0.815), SS, bevel=0.0008)
    m.box((-1.662, -0.32, 0.818), (1.662, -0.302, 0.917), WV, bevel=0.0015)
    m.box((-1.662, -0.302, 0.792), (1.662, -0.296, 0.917), WV)                           # backing behind band and rail
    m.box((-1.662, -0.302, 0.1), (1.662, 0.349, 0.118), WV)
    # Display pad on the customer edge: 600 x 400 x 12 mm felt, rounded (the object that says jeweller).
    m.box((-0.95, -0.335, 0.949), (-0.35, 0.065, 0.961), FF, bevel=0.005, seg=3, core=False)
    # Card terminal on its cradle near the grommet, tilted to the customer; keypad and screen on its face.
    m.box((0.86, 0.10, 0.949), (0.96, 0.24, 0.962), PD, bevel=0.003, core=False)
    m.box((0.875, 0.2, 0.962), (0.945, 0.235, 0.985), PD, bevel=0.002, core=False)       # cradle back rest
    tilt = Matrix.Translation((0.91, 0.105, 0.962)) @ Matrix.Rotation(math.radians(12), 4, "X")
    m.push(tilt)
    m.box((-0.04, 0.0, 0.0), (0.04, 0.17, 0.035), PD, bevel=0.004, seg=2, core=False)
    m.box((-0.03, 0.1, 0.035), (0.03, 0.155, 0.0365), GL, core=False)
    for r in range(4):
        for c in range(3):
            kx, ky = -0.022 + c * 0.022, 0.015 + r * 0.018
            m.box((kx - 0.008, ky - 0.006, 0.035), (kx + 0.008, ky + 0.006, 0.038), SS, core=False)
    m.pop()
    # Cash drawer under the top in the till bay: steel housing, drawer front with media lock and finger recess.
    m.box((0.24, -0.15, 0.80), (0.67, 0.33, 0.92), SP, bevel=0.001)
    m.box((0.25, 0.33, 0.803), (0.66, 0.348, 0.897), SP, bevel=0.0015)
    m.box((0.38, 0.347, 0.805), (0.53, 0.3485, 0.815), PD)
    m.cyl((0.6, 0.348, 0.86), (0.6, 0.35, 0.86), 0.009, SS, segs=12)
    m.box((0.5992, 0.3495, 0.855), (0.6008, 0.35, 0.865), PD)
    for x0, x1 in ((-1.162, -1.144), (1.144, 1.162), (-0.009, 0.009)):
        m.box((x0, -0.296, 0.118), (x1, 0.33, 0.92), WV, bevel=0.0015)
    for x0, x1 in ((-1.144, -0.009), (0.009, 1.144)):
        m.box((x0, -0.296, 0.45), (x1, 0.32, 0.468), WV, bevel=0.0015)
    for sx in (-1, 1):
        lo, hi = sorted((sx * 1.162, sx * 1.662))
        m.box((lo, -0.296, 0.118), (hi, 0.331, 0.917), WV)
    # Till bay stock: a bag roll and two gift-box stacks on the shelves (the bay is a working bay, not empty).
    m.box((-0.95, -0.05, 0.468), (-0.55, 0.25, 0.6), PD, bevel=0.004, core=False)
    for x0 in (-0.45, -0.2):
        m.box((x0, 0.0, 0.468), (x0 + 0.16, 0.16, 0.52), FF, bevel=0.003)
        m.box((x0 + 0.02, 0.02, 0.52), (x0 + 0.14, 0.14, 0.56), FF, bevel=0.003)
    m.push(ROT_N)   # canonical x = -world y: fronts face north (+Y)
    for sx in (-1, 1):
        lo, hi = sorted((sx * 1.162, sx * 1.662))
        rows = [(0.12, 0.3805), (0.3835, 0.6505), (0.6535, 0.917)]
        for z0, z1 in rows:
            front(m, -0.35, lo + 0.0015, hi - 0.0015, z0, z1, (lo + hi) / 2)
    m.pop()
    m.front = Vector((0, -1, 0))
    m.sides = [("staff", Vector((0, 1, 0)))]
    m.notes.append("Display pad, card terminal and the bag box on the shelf are dressing on and in the counter: they "
                   "stand above the builder box top (pad 11 mm, terminal about 95 mm), render only.")
    m.placements = [("Counter Till", (7.3, 0.0, 5.75), 0.0, "Ground/Props/Counter Till")]
    m.close_target_z = 0.7
    return m


def window_display(d):
    left, right = min(d["x0"], d["side0"]), max(d["x1"], d["side1"])
    cx, cy = (left + right) / 2, 0.5
    m = geo.Model(f"SM_Case_Window_{d['name']}", kind="prop",
                  footprint=((left - cx, 0.1 - cy, 0), (right - cx, 0.9 - cy, 3.0)),
                  builder=f"SecurityPass.BuildDisplay '{d['name']}': bed, side panel, partition, partition head, grille housing",
                  role="Closed-back window display: felt bed with a stainless frame and a riser behind the shop window, "
                       "full-height return, veneer panel grid with 5 mm reveals on the showroom face, a framed showcase "
                       "opening, ceiling shadow gap, roller-grille housing and guides")
    m.push(Matrix.Translation((-cx, -cy, 0)))
    x0, x1 = d["x0"], d["x1"]
    door0, door1 = d["door0"], d["door1"]
    ws = ("-x",) if abs(x0 - 0.1) < 1e-6 else ("+x",) if abs(x1 - 9.9) < 1e-6 else ()
    inner = "-x" if d["side0"] >= x1 - 1e-6 else "+x"
    pa = d["side1"] if d["side1"] <= x0 + 1e-6 else x0
    pb = d["side0"] if d["side0"] >= x1 - 1e-6 else x1

    def wall_skip(a, b):
        return (("-x",) if abs(a - 0.1) < 1e-6 else ()) + (("+x",) if abs(b - 9.9) < 1e-6 else ())

    # Bed: street fascia, carcass, kick at the counters' height and setback (0.1 m, 50 mm), felt bed in a 20 mm
    # stainless frame, the sill plate the grille lands on, a veneer riser along the back.
    m.box((x0, 0.1, 0), (x1, 0.118, 0.882), WV, skip=("-z",) + ws)
    m.box((x0, 0.118, 0), (x1, 0.83, 0.882), WV, skip=("-z",) + ws)
    m.box((x0, 0.83, 0), (x1, 0.85, 0.1), SP, skip=("-z",) + ws)
    m.box((x0, 0.83, 0.1), (x1, 0.888, 0.118), SP, skip=ws)
    m.box((x0, 0.83, 0.118), (x1, 0.85, 0.882), WV, skip=ws)
    m.box((x0, 0.85, 0.882), (x1, 0.888, 0.9), WV, skip=ws)                              # sill board under the partition
    m.box((x0, 0.17, 0.882), (x1, 0.83, 0.894), WV, skip=ws)                             # display board
    m.box((x0 + 0.02, 0.17, 0.894), (x1 - 0.02, 0.83, 0.9), FF)                          # felt bed
    m.box((x0, 0.83, 0.894), (x1, 0.85, 0.9), SS, skip=ws)                               # bed frame, back
    m.box((x0, 0.17, 0.894), (x0 + 0.02, 0.83, 0.9), SS, skip=ws if "-x" in ws else ())
    m.box((x1 - 0.02, 0.17, 0.894), (x1, 0.83, 0.9), SS, skip=ws if "+x" in ws else ())
    m.box((x0, 0.1, 0.882), (x1, 0.17, 0.9), SS, bevel=0.001, skip=ws)                   # sill plate
    m.box((x0 + 0.25, 0.68, 0.9), (x1 - 0.25, 0.80, 0.97), WV, bevel=0.003)              # riser
    # Full-height return panel.
    m.box((d["side0"], 0.1, 0), (d["side1"], 0.9, 3.0), WV, bevel=0.0015, skip=("-z",), faces={inner: FF})
    # Partition backing: felt to the display, dark painted face to the showroom, which shows in the 5 mm reveals
    # and in the 50 mm shadow gap at the ceiling.
    for a, b, z0, z1 in ((pa, door0, 0.9, 3.0), (door1, pb, 0.9, 3.0), (door0, door1, HOUSING_BOTTOM, 3.0)):
        m.box((a, 0.85, z0), (b, 0.888, z1), WV, skip=wall_skip(a, b), faces={"-y": FF, "+y": SP})
    m.box((pa, 0.85, 0.118), (pb, 0.888, 0.882), SP, skip=wall_skip(pa, pb))
    # Showroom face: veneer panels on a grid about 0.8 m wide, aligned to the framed opening, joints full height.
    o0, o1 = door0 - 0.015, door1 + 0.015
    cols = []
    for a, b in ((pa, o0), (o1, pb)):
        n = max(1, int(round((b - a) / 0.8)))
        cols += [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]
    g = 0.0025
    for a, b in cols:
        ga = 0.0 if abs(a - 0.1) < 1e-6 else g
        gb = 0.0 if abs(b - 9.9) < 1e-6 else g
        m.box((a + ga, 0.888, 0.1), (b - gb, 0.9, 2.95), WV, bevel=0.0015, skip=wall_skip(a + ga, b - gb))
    m.box((o0 + g, 0.888, 0.1), (o1 - g, 0.9, 0.885 - g), WV, bevel=0.0015)             # panel under the opening
    m.box((o0 + g, 0.888, 1.965 + g), (o1 - g, 0.9, 2.95), WV, bevel=0.0015)             # panel over the opening
    # 15 mm stainless lip round the opening: the access door reads as fitted, not as a hole.
    m.box((o0, 0.888, 0.885), (door0, 0.9, 1.965), SS, bevel=0.0008)
    m.box((door1, 0.888, 0.885), (o1, 0.9, 1.965), SS, bevel=0.0008)
    m.box((door0, 0.888, 1.95), (door1, 0.9, 1.965), SS, bevel=0.0008)
    m.box((door0, 0.888, 0.885), (door1, 0.9, 0.9), SS, bevel=0.0008)
    # Stops on the display side, 35 mm into the opening on all four sides.
    m.box((door0, 0.845, 0.9), (door0 + 0.035, 0.85, HOUSING_BOTTOM), WV)
    m.box((door1 - 0.035, 0.845, 0.9), (door1, 0.85, HOUSING_BOTTOM), WV)
    m.box((door0 + 0.035, 0.845, HOUSING_BOTTOM - 0.035), (door1 - 0.035, 0.85, HOUSING_BOTTOM), WV)
    m.box((door0 + 0.035, 0.845, 0.9), (door1 - 0.035, 0.85, 0.935), WV)
    m.box((door1 - 0.045, 0.855, 1.946), (door1, 0.885, 1.95), SS)                       # top pivot bracket
    m.box((door1 - 0.045, 0.855, 0.9), (door1, 0.885, 0.904), SS)                        # bottom pivot bracket
    m.box((door0, 0.858, 1.36), (door0 + 0.003, 0.882, 1.44), SS)                        # cam lock keep
    # Display shelves on the felt backdrop, left and right of the opening, on stainless brackets.
    for a, b in ((x0 + 0.15, door0 - 0.1), (door1 + 0.1, x1 - 0.15)):
        a, b = max(a, pa + 0.15), min(b, pb - 0.15)
        if b - a < 0.3:
            continue
        m.box((a, 0.73, 1.45), (b, 0.85, 1.46), GL)
        for xb in (a + 0.06, b - 0.08):
            m.box((xb, 0.79, 1.40), (xb + 0.02, 0.85, 1.45), SS, bevel=0.001)
    # Grille housing (pelmet) and guides.
    m.box((x0, 0.1, HOUSING_BOTTOM), (x1, 0.112, 3.0), SP, bevel=0.001, skip=ws)
    m.box((x0, 0.112, HOUSING_BOTTOM), (x1, 0.125, 1.962), SP, skip=ws)
    m.box((x0, 0.165, HOUSING_BOTTOM), (x1, 0.3, 1.962), SP, skip=ws)
    m.box((x0, 0.288, 1.962), (x1, 0.3, 3.0), SP, skip=ws)
    m.box((x0, 0.112, 1.962), (x0 + 0.012, 0.288, 3.0), SP, skip=(("-x",) if "-x" in ws else ()))
    m.box((x1 - 0.012, 0.112, 1.962), (x1, 0.288, 3.0), SP, skip=(("+x",) if "+x" in ws else ()))
    c0, c1 = d["glass0"] + 0.01, d["glass1"] - 0.01
    for web, fl in (((c0 - 0.01, c0 - 0.005), (c0 - 0.005, c0 + 0.02)), ((c1 + 0.005, c1 + 0.01), (c1 - 0.02, c1 + 0.005))):
        m.box((web[0], 0.122, BED_TOP), (web[1], 0.168, HOUSING_BOTTOM), SS)
        m.box((fl[0], 0.122, BED_TOP), (fl[1], 0.127, HOUSING_BOTTOM), SS)
        m.box((fl[0], 0.163, BED_TOP), (fl[1], 0.168, HOUSING_BOTTOM), SS)
    m.pop()
    m.front = Vector((0, 1, 0))
    m.sides = [("street", Vector((0, -1, 0)))]
    m.placements = [(f"Window {d['name']}", (cx, 0.0, cy), 0.0, f"Ground/Props/Window {d['name']}")]
    m.close_target_z = 1.3
    m.notes.append("Partition clipped at the side panel: the builder's partition box overlaps the side panel by 50 mm "
                   "(two coplanar showroom faces); the render mesh does not repeat that overlap.")
    m.notes.append("Riser and shelves keep clear of the display watch (Unity x 7.65..7.95, z 0.4..0.6) and of the "
                   "glass-break detectors (y 1.7..1.82).")
    return m


def showcase_door():
    m = geo.Model("SM_Case_Window_Door_A", kind="prop", footprint=((-0.76, -0.02, 0.01), (0.0, 0.02, 1.02)),
                  builder="SecurityPass.BuildDisplay: Flap 'Showcase West/East' leaf 0.76 x 1.01 x 0.04, hinge at door1 - 0.02",
                  role="Showcase door in the display partition: veneer to the showroom, felt to the display, top and "
                       "bottom pivots on the builder's hinge axis, cam lock")
    m.box((-0.76, -0.019, 0.014), (0.0, 0.019, 1.016), WV, bevel=0.0015, faces={"-y": FF})
    for z0, z1 in ((0.01, 0.014), (1.016, 1.02)):
        m.box((-0.045, -0.016, z0), (0.0, 0.016, z1), SS)
    # Cam lock (25 mm stainless rose, dark key slot) and a 96 mm bar pull beside it at the same height, on the
    # showroom face opposite the pivots.
    lx, lz = -0.725, 0.56
    m.cyl((lx, 0.019, lz), (lx, 0.0198, lz), 0.0125, SS, segs=16)
    m.box((lx - 0.0013, 0.0194, lz - 0.006), (lx + 0.0013, 0.02, lz + 0.006), PD)
    m.cyl((lx, -0.02, lz), (lx, -0.019, lz), 0.011, SS, segs=12)
    px = -0.672
    for z in (lz - 0.048, lz + 0.048):
        m.cyl((px, 0.019, z), (px, 0.042, z), 0.0045, SS, segs=10, core=False)
    m.cyl((px, 0.042, lz - 0.064), (px, 0.042, lz + 0.064), 0.0055, SS, segs=12, core=False)
    m.notes.append("The bar pull stands 28 mm off the showroom face, outside the builder leaf box (render only).")
    m.front = Vector((0, 1, 0))
    m.placements = [("Showcase West", (2.58, 0.9, 0.875), 0.0, "Ground/Props/Window West/Showcase West"),
                    ("Showcase East", (8.18, 0.9, 0.875), 0.0, "Ground/Props/Window East/Showcase East")]
    m.close_target_z = 0.5
    return m


def grille():
    m = geo.Model("SM_Grille_Roller_A", kind="prop", footprint=((-1.215, -0.015, 0), (1.215, 0.015, 1.05)),
                  builder="SecurityPass.AddGrille: Leaf (glass0+0.01..glass1-0.01) x 1.05 x 0.03 under the Shutter root",
                  role="Tube-and-link roller grille curtain: galvanised tubes threaded through brick-bond links, "
                       "bottom bar, nylon end locks that run in the guides")
    m.box((-1.215, -0.015, 0), (1.215, 0.015, 0.05), GV, bevel=0.003)
    zs = [0.0625 + 0.07 * i for i in range(15)]
    for z in zs:
        m.cyl((-1.2, 0, z), (1.2, 0, z), 0.0075, GV, segs=6, caps=(False, False))
        for x0, x1 in ((-1.215, -1.2), (1.2, 1.215)):
            m.box((x0, -0.0075, z - 0.0075), (x1, 0.0075, z + 0.0075), PD)
    for r in range(15):
        z0 = 0.038 if r == 0 else zs[r - 1] - 0.006
        z1 = zs[r] + 0.006
        off = 0.11 if r % 2 else 0.0
        x = -1.1 + off
        while x <= 1.12:
            m.box((x - 0.0015, -0.011, z0), (x + 0.0015, 0.011, z1), GV)
            x += 0.22
    m.front = Vector((0, -1, 0))
    m.placements = [("Grille West", (2.025, 0.9, 0.145), 0.0, "Security/Alarm/Grille West (down; up is +1.05)"),
                    ("Grille East", (7.975, 0.9, 0.145), 0.0, "Security/Alarm/Grille East (down; up is +1.05)")]
    m.close_target_z = 0.6
    return m


def folds(m, a, b, fixed, axis, inward, z0, z1, depth=0.018, period=0.15):
    """One side of a fitted table skirt from a to b along `axis`: soft folds of `depth` (inside the builder box,
    outer crests on the line `fixed`), a 2 mm fabric, and a 30 mm turned hem that stands 1 mm proud of the skirt
    so its line reads."""
    length = abs(b - a)
    n = max(1, int(round(length / period)))
    steps = n * 4
    s = 1.0 if b > a else -1.0

    def profile(out):
        pts = []
        for i in range(steps + 1):
            t = length * i / steps
            off = out + depth * (1 - math.cos(2 * math.pi * i / 4)) / 2
            u = a + s * t
            pts.append((u, fixed + inward[1] * off) if axis == "x" else (fixed + inward[0] * off, u))
        return pts

    m.sheet(profile(0.001), inward, z0 + 0.03, z1, 0.002, FF)
    m.sheet(profile(0.0), inward, z0, z0 + 0.032, 0.003, FF)


def consultation_table():
    m = geo.Model("SM_Table_Consultation_A", kind="prop", footprint=((-0.55, -0.4, 0.0), (0.55, 0.4, 0.75)),
                  builder="JewellerBuilder.DrapedTable: Top (1.2,0.72,8.2)-(2.3,0.75,9) (Prop), Cloth S/W/N to 0.02, Cloth E from 0.3",
                  role="Consultation table: solid frame, veneer top with a 12 mm bullnose edge and a felt viewing pad, a "
                       "fitted felt skirt in soft folds to the floor on three sides, short on the assistant's (east) side")
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx * 0.49, sx * 0.525))
            y0, y1 = sorted((sy * 0.34, sy * 0.375))
            m.box((x0, y0, 0.008), (x1, y1, 0.72), WV, bevel=0.002)
            m.cyl(((x0 + x1) / 2, (y0 + y1) / 2, 0), ((x0 + x1) / 2, (y0 + y1) / 2, 0.008), 0.014, PD, segs=12, caps=(False, True))
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 0.355, sy * 0.375))
        m.box((-0.49, y0, 0.62), (0.49, y1, 0.72), WV, bevel=0.0015)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.505, sx * 0.525))
        m.box((x0, -0.34, 0.62), (x1, 0.34, 0.72), WV, bevel=0.0015)
    m.box((-0.55, -0.4, 0.72), (0.55, 0.4, 0.75), WV, bevel=0.012, seg=3)
    m.box((-0.35, -0.25, 0.75), (0.35, 0.25, 0.755), FF, bevel=0.0025, seg=3, core=False)
    zt = 0.718
    folds(m, -0.55, 0.55, -0.4, "x", (0, 1), 0.02, zt)
    folds(m, -0.4, 0.4, -0.55, "y", (1, 0), 0.02, zt)
    folds(m, -0.55, 0.55, 0.4, "x", (0, -1), 0.02, zt)
    folds(m, -0.4, 0.4, 0.55, "y", (-1, 0), 0.30, zt)
    m.front = Vector((0, -1, 0))
    m.sides = [("assistant", Vector((1, 0, 0)))]
    m.placements = [("Consultation Table", (1.75, 0.0, 8.6), 0.0, "Ground/Props/Consultation Table")]
    m.close_target_z = 0.5
    m.notes.append("Builder: the Top box is Prop (veneer) and only the four Cloth boxes are cloth (ArtPass Props), so "
                   "the top is veneer with a felt pad and the felt is the skirt. Fold depth 18 mm, the most the gap "
                   "between the legs (0.525, 0.375) and the box edge allows.")
    m.notes.append("The felt pad stands 5 mm above the builder box top (dressing, render only).")
    return m


def chair():
    m = geo.Model("SM_Prop_Chair_Consultation_A", kind="prop", footprint=None,
                  builder="none: render only, at the routine stops 'consultation chair' (0.7,0,8.6) facing 90 and the "
                          "assistant's stop (2.8,0,8.6) facing 270 (JewellerBuilder day routines, EncounterAudit)",
                  role="Upholstered side chair: solid frame, raked back legs, seat rails, stretchers, felt glides")
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.18, sx * 0.215))
        m.box((x0, 0.19, 0.006), (x1, 0.225, 0.43), WV, bevel=0.002)
        m.cyl(((x0 + x1) / 2, 0.2075, 0), ((x0 + x1) / 2, 0.2075, 0.006), 0.013, PD, segs=10, caps=(False, True))
        xc = (x0 + x1) / 2
        m.bar((xc, -0.2075, 0.006), (xc, -0.235, 0.84), 0.035, 0.035, WV, up=(1, 0, 0), bevel=0.002)
        m.cyl((xc, -0.2075, 0), (xc, -0.2075, 0.006), 0.013, PD, segs=10, caps=(False, True))
        m.box((min(sx * 0.215, sx * 0.195), -0.2, 0.36), (max(sx * 0.215, sx * 0.195), 0.19, 0.43), WV, bevel=0.0015)
        m.box((min(sx * 0.21, sx * 0.19), -0.2, 0.14), (max(sx * 0.21, sx * 0.19), 0.19, 0.16), WV, bevel=0.0015)
    m.box((-0.18, 0.19, 0.36), (0.18, 0.21, 0.43), WV, bevel=0.0015)
    m.box((-0.18, -0.218, 0.36), (0.18, -0.198, 0.43), WV, bevel=0.0015)
    m.box((-0.225, -0.215, 0.43), (0.225, 0.235, 0.485), FF, bevel=0.014, seg=3)
    m.box((-0.2, -0.228, 0.56), (0.2, -0.188, 0.8), FF, bevel=0.012, seg=3)
    m.front = Vector((0, 1, 0))
    m.placements = [("Consultation Chair", (0.7, 0.0, 8.6), 90.0, "none (customer stop)"),
                    ("Assistant Chair", (2.8, 0.0, 8.6), 270.0, "none (assistant stop)")]
    m.close_target_z = 0.45
    return m


def front_door_leaf():
    m = geo.Model("SM_Door_Leaf_Front_A", kind="prop", footprint=((0.0, -0.025, 0.01), (1.06, 0.025, 2.07)),
                  builder="JewellerBuilder.BuildDoor 'Front Door': leaf 1.06 x 2.06 x 0.05, hinge root (4.47,0,0) + HINGE_ROOT_OFFSET",
                  role="Shop front door leaf: painted steel, stainless kick plates, floor-spring straps on the builder's "
                       "hinge axis, lever handles, euro cylinder outside, thumb turn inside, latch")
    m.box((0.0, -0.0235, 0.014), (1.06, 0.0235, 2.066), SP, bevel=0.002)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.0235, s * 0.025))
        m.box((0.13, y0, 0.014), (1.03, y1, 0.26), SS, bevel=0.0005)
        m.box((0.0, y0, 0.014), (0.12, y1, 0.075), SS, bevel=0.0005)
        m.box((0.0, y0, 2.005), (0.12, y1, 2.066), SS, bevel=0.0005)
    m.box((0.0, -0.025, 0.01), (0.12, 0.025, 0.014), SS)
    m.box((0.0, -0.025, 2.066), (0.12, 0.025, 2.07), SS)
    # Outside (street, -Y): a shop pull handle, 28 mm stainless bar 420 mm long on 65 mm stand-offs, centred at
    # 1.05 m; the euro cylinder of the deadlock below it at 0.72 m is the pick target.
    hx = 0.975
    for z in (0.89, 1.21):
        m.cyl((hx, -0.0235, z), (hx, -0.0235 - 0.006, z), 0.019, SS, segs=20, core=False)
        m.cyl((hx, -0.0295, z), (hx, -0.0885, z), 0.0095, SS, segs=12, core=False)
    m.cyl((hx, -0.0885, 0.84), (hx, -0.0885, 1.26), 0.014, SS, segs=16, core=False)
    zc = 0.72
    m.cyl((1.0, -0.0235, zc), (1.0, -0.0315, zc), 0.022, SS, segs=24, core=False)
    m.cyl((1.0, -0.0315, zc), (1.0, -0.0345, zc), 0.0085, SS, segs=16, core=False)
    m.box((0.9945, -0.0345, zc - 0.016), (1.0055, -0.0315, zc), SS, core=False)
    m.box((0.9988, -0.035, zc - 0.012), (1.0012, -0.0344, zc + 0.006), PD, core=False)
    # Inside (showroom, +Y): a 300 x 100 mm stainless push plate at the pull's height, the thumb turn of the same
    # deadlock at 0.72 m.
    m.box((0.93, 0.0235, 0.90), (1.03, 0.025, 1.20), SS, bevel=0.0006, core=False)
    m.cyl((1.0, 0.0235, zc), (1.0, 0.0315, zc), 0.022, SS, segs=24, core=False)
    m.cyl((1.0, 0.0315, zc), (1.0, 0.037, zc), 0.01, SS, segs=12, core=False)
    m.box((0.994, 0.037, zc - 0.022), (1.006, 0.052, zc + 0.022), SS, bevel=0.003, core=False)
    m.box((1.06, -0.012, 0.68), (1.062, 0.012, 1.12), SS, core=False)
    # Latch tongue 4 mm off the leaf edge, its tip at the mouth of the strike's keep (refit 26-11-2026: the latch gap
    # is now 10 mm; a fixed tongue that entered the keep would catch its side as the leaf turns).
    m.box((1.062, -0.007, 1.03), (1.064, 0.007, 1.06), SS, core=False)
    m.front = Vector((0, -1, 0))
    m.sides = [("inside", Vector((0, 1, 0)))]
    m.placements = [("Front Door", (4.47 + L1.HINGE_ROOT_OFFSET, 0.0, 0.0), 0.0,
                     "Doors/Front Door (leaf under Pivot; root refitted 26-11-2026)")]
    m.close_target_z = 1.05
    m.notes.append("Pull handle, cylinder, thumb turn and latch project beyond the builder leaf box as real hardware does "
                   "(render only; the leaf collider is unchanged). The leaf stays opaque: glazing is Jayme's gameplay call.")
    return m


def front_door_frame():
    # Refit of 26-11-2026 (batch 02 level ticket): the hinge root moves L1.HINGE_ROOT_OFFSET into the opening, so every
    # wall-fixed part is authored OFF further from the new root; the floor spring and the top pivot stay on the axis.
    # The leaf's latch tongue (12 mm) now enters a keep pocket in the latch lining instead of stopping short of it.
    o = L1.HINGE_ROOT_OFFSET
    m = geo.Model("SM_Door_Frame_Front_A", kind="prop", footprint=((-0.02 - o, 0.025, 0.0), (1.08 - o, 0.055, 2.09)),
                  builder="LightingPass.BuildFrames 'Front Door' at the refitted root (hinge stop from the hinge jamb, "
                          "latch stop to the latch jamb), 30 mm deep, 15 mm over the leaf",
                  role="Pressed-steel frame: linings, architraves both faces, integral stops at the light-seal "
                       "dimensions, strike with a keep pocket, stainless threshold, floor spring (the closer) and top "
                       "pivot")
    h0, h1, l0, l1 = -0.03 - o, -0.016 - o, 1.076 - o, 1.09 - o     # hinge and latch lining (faces h1, l0)
    zt0, zt1, ty = 1.025, 1.065, 0.009                               # keep pocket for the latch tongue
    m.box((h0, -0.1, 0.0), (h1, 0.1, 2.09), SP, core=False)
    m.box((l0, -0.1, 0.0), (l1, 0.1, zt0), SP, core=False)
    m.box((l0, -0.1, zt1), (l1, 0.1, 2.09), SP, core=False)
    m.box((l0, -0.1, zt0), (l1, -ty, zt1), SP, core=False)
    m.box((l0, ty, zt0), (l1, 0.1, zt1), SP, core=False)
    m.box((l1 - 0.003, -ty, zt0), (l1, ty, zt1), SS, core=False)                       # back of the keep pocket
    m.box((h0, -0.1, 2.09), (l1, 0.1, 2.11), SP, core=False)
    for y0, y1 in ((0.1, 0.113), (-0.113, -0.1)):
        m.box((-0.055 - o, y0, 0.0), (h1, y1, 2.09), SP, bevel=0.0015, skip=("-z",), core=False)
        m.box((l0, y0, 0.0), (1.115 - o, y1, 2.09), SP, bevel=0.0015, skip=("-z",), core=False)
        m.box((-0.055 - o, y0, 2.09), (1.115 - o, y1, 2.13), SP, bevel=0.0015, core=False)
    m.box((-0.02 - o, 0.025, 0.0), (0.015, 0.055, 2.055), SP, bevel=0.001, skip=("-z",))
    m.box((1.045, 0.025, 0.0), (1.08 - o, 0.055, 2.055), SP, bevel=0.001, skip=("-z",))
    m.box((-0.02 - o, 0.025, 2.055), (1.08 - o, 0.055, 2.09), SP, bevel=0.001)
    # Strike plate on the latch lining face, cut round the keep pocket.
    sx0 = l0 - 0.0015
    m.box((sx0, -0.012, 0.95), (l0, 0.012, zt0), SS, core=False)
    m.box((sx0, -0.012, zt1), (l0, 0.012, 1.1), SS, core=False)
    m.box((sx0, -0.012, zt0), (l0, -ty, zt1), SS, core=False)
    m.box((sx0, ty, zt0), (l0, 0.012, zt1), SS, core=False)
    m.box((h1, -0.1, 0.0), (l0, 0.025, 0.006), SS, bevel=0.0015, skip=("-z",), core=False)
    m.box((-0.014, -0.045, 0.006), (0.29, 0.02, 0.008), SS, bevel=0.0008, core=False)
    m.cyl((0, 0, 0.008), (0, 0, 0.01), 0.014, SS, segs=16, caps=(False, True), core=False)
    m.box((-0.016, -0.02, 2.084), (0.06, 0.02, 2.09), SS, core=False)
    m.cyl((0, 0, 2.07), (0, 0, 2.084), 0.006, SS, segs=8, caps=(True, False), core=False)
    m.front = Vector((0, 1, 0))
    m.placements = [("Front Door Frame", (4.47 + o, 0.0, 0.0), 0.0,
                     "Doors/Front Door root (refitted); replaces Lighting/Door Frames/Front Door render")]
    m.close_target_z = 1.05
    m.notes.append("Core = the three stops at the refitted root (hinge stop from the jamb, latch stop to the jamb); "
                   "linings, architraves and the threshold wrap the reveal (render only). Refit 26-11-2026: root moved "
                   f"{o * 1000:.0f} mm into the opening (drylib.level_l1.HINGE_ROOT_OFFSET).")
    return m


def build_models():
    models = [counter_case(), island_case(), tower_case(), sales_counter()]
    models += [window_display(d) for d in DISPLAYS]
    models += [showcase_door(), grille(), consultation_table(), chair(), front_door_leaf(), front_door_frame()]
    return models


# ---------------------------------------------------------------- set

def instance(coll, model, name, pos, yaw):
    o = bpy.data.objects.new(name, model.obj.data)
    o.location = geo.unity_to_blender(pos)
    o.rotation_euler = (0, 0, -math.radians(yaw))
    coll.objects.link(o)
    return o


def build_set(scene, models, materials):
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    L1.build_shell(coll, materials)
    grilles = []
    for m in models:
        for name, pos, yaw, _ in m.placements:
            o = instance(coll, m, "SET_" + name, pos, yaw)
            if m.name == "SM_Grille_Roller_A":
                grilles.append(o)
    day, night = L1.build_keys(scene, materials, DISPLAYS)
    return coll, grilles, day, night


SHOTS = [
    # name, key, camera (Unity), target (Unity), ART_BIBLE 5.1 band of the view (for the record; exposure is fixed)
    ("set_showroom_day", "day", (9.35, 1.65, 6.55), (3.6, 0.7, 1.2), (0.16, 0.24)),
    ("set_showroom_night", "night", (9.35, 1.65, 6.55), (3.6, 0.7, 1.2), (0.04, 0.08)),
    ("set_consultation_day", "day", (3.15, 1.65, 7.35), (1.3, 0.55, 8.9), (0.16, 0.24)),
    ("set_consultation_night", "night", (3.15, 1.65, 7.35), (1.3, 0.55, 8.9), (0.04, 0.08)),
    ("set_shopfront_day", "day", (5.0, 1.65, -3.6), (5.0, 1.35, 0.4), (0.20, 0.28)),
    ("set_shopfront_night", "night", (5.0, 1.65, -3.6), (5.0, 1.35, 0.4), (0.05, 0.09)),
    # Staff-side views (review round 1, could not judge): Counter West from the 0.5 m aisle along the wall, the till
    # bay at eye height from behind the sales counter, the front door's inside face.
    ("set_counter_staff_aisle_day", "day", (0.22, 1.65, 0.95), (0.5, 0.45, 4.6), (0.16, 0.24)),
    ("set_till_bay_day", "day", (7.0, 1.65, 6.75), (7.2, 0.55, 5.85), (0.16, 0.24)),
    ("set_front_door_inside_day", "day", (5.6, 1.65, 2.6), (5.0, 1.0, 0.0), (0.16, 0.24)),
]
REFERENCE_SHOT = "set_showroom_day"   # the day exposure is calibrated here once; night = day + 2 stops (5.1, 6.1)
REFERENCE_TARGET = 0.20


def render_set(scene, models, materials, out, log):
    coll, grilles, day, night = build_set(scene, models, materials)
    results = {}
    ref = next(s for s in SHOTS if s[0] == REFERENCE_SHOT)
    L1.apply_key(scene, "day", day, night)
    R.camera(scene, "Cam", geo.unity_to_blender(ref[2]), geo.unity_to_blender(ref[3]), fov=R.PLAYER_FOV)
    scene.view_settings.exposure = 0.0
    ev_day = R.calibrate(scene, os.path.join(out, "_probe.png"), REFERENCE_TARGET, log)
    exposure = {"day": ev_day, "night": round(ev_day + 2.0, 2)}
    log(f"fixed exposure per phase: {exposure}")
    for name, key, cam, target, band in SHOTS:
        L1.apply_key(scene, key, day, night)
        for g in grilles:
            g.location.z = BED_TOP + (0.0 if key == "night" else 1.05)
        R.camera(scene, "Cam", geo.unity_to_blender(cam), geo.unity_to_blender(target), fov=R.PLAYER_FOV)
        scene.view_settings.exposure = exposure[key]
        path = os.path.join(out, name + ".png")
        stats = R.render(scene, path, log)
        m = stats["mean_log_luminance"]
        results[name] = {"file": name + ".png", "key": key, "camera_unity": cam, "exposure_stops": exposure[key],
                         "band_5_1": band, "in_band": band[0] <= m <= band[1], "stats": stats,
                         "grilles": "down" if key == "night" else "up (in the housing)"}
    coll.hide_render = True
    day.hide_render = night.hide_render = True
    scene.view_settings.exposure = 0.0
    return results


# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    sets_only = "--sets-only" in argv
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    materials = MAT.build_all()
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    models = build_models()
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    metrics = {}
    for m in models:
        X.finish(m, coll, materials)
        path = X.export_fbx(m, export_dir)
        metrics[m.name] = X.metrics(m, path, REPO)
        e = metrics[m.name]
        log(f"{m.name}: {e['triangles']} tris, slots {e['material_slots']}, size {e['bounds_unity']['size']}, "
            f"footprint {e['footprint'].get('match')} (core dev {e['footprint'].get('core_max_deviation_mm')} mm, "
            f"beyond {e['footprint'].get('beyond_footprint_mm')} mm)")
    blend = os.path.join(HERE, BATCH + ".blend")
    views, extra = {}, {"integration": INTEGRATION}
    if not no_render:
        device = R.setup_cycles(scene, samples=96)
        log(f"cycles device {device}")
        studio_coll, cove, lights = RV.studio(scene, materials)
        if not sets_only:
            sel = [m for m in models if only is None or m.name == only]
            for m in models:
                m.obj.hide_render = m not in sel
            views = RV.model_views(scene, sel, out, log, cove, lights)
        if only is None:
            if not sets_only:
                extra["contact_sheet"] = RV.contact_sheet(scene, models, metrics, out, log, materials, cove, lights)
            studio_coll.hide_render = True
            for m in models:
                m.obj.hide_render = True
            extra["sets"] = render_set(scene, models, materials, out, log)
    for o in scene.objects:
        o.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    RV.write_metrics(os.path.join(out, "metrics.json"), BATCH, round_no, metrics, views, extra)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


if __name__ == "__main__":
    main()
