"""Batch 32 models: air conditioning units P31 to P33 (casing, grille, fan, rack, pipe runs) and wheelie bins P37, P38.

Local models are built in their own Blender frame: origin on the base at the JSON plan centre, x east,
y north (front faces -y, the street), z up.
"""

import math

from mathutils import Vector

from yardlib import L, annulus, fface, lbar, lbox, lcyl, local_model, loft_shell, model, panel_hole, ring_prism
from drylib import shapes as SH

WHITE = "Paint_Condenser_White"
DARK = "Plastic_Dark"
GALV = "Galvanised"


def fan_geometry(h):
    """Fan centre (x, z) and grille radius for a unit h tall (0.06 m feet + casing)."""
    cz = 0.06 + (h - 0.06) / 2
    r = (h - 0.06) / 2 - 0.085
    return -0.12, cz, r


FAN_Y = -0.105            # fan plane (local y)


def build_ac_unit(name, h, pivot, ids):
    m = local_model(name, pivot, kind="prop", role=f"L1 {ids} air conditioning condenser {0.9} x {h} x 0.4 m")
    cx, cz, r = fan_geometry(h)
    # steel feet: two galvanised rails on rubber pads
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.31, sx * 0.37))
        for y0, y1 in ((-0.19, -0.15), (0.15, 0.19)):
            m.box((x0 - 0.005, y0, 0.0), (x1 + 0.005, y1, 0.015), "Rubber_Smooth", bevel=0.002)
        m.box((x0, -0.2, 0.015), (x1, 0.2, 0.055), GALV, bevel=0.0015)
        m.box((x0 + 0.004, -0.19, 0.055), (x1 - 0.004, 0.19, 0.06), GALV)
    # casing: back block, side, top and bottom sheets round the fan chamber, front panel with the fan hole
    m.box((-0.45, -0.03, 0.06), (0.45, 0.185, h), WHITE, bevel=0.004)
    m.box((-0.45, -0.185, 0.06), (-0.44, -0.03, h), WHITE, bevel=0.002)
    m.box((0.44, -0.185, 0.06), (0.45, -0.03, h), WHITE, bevel=0.002)
    m.box((-0.44, -0.185, h - 0.012), (0.44, -0.03, h), WHITE)
    m.box((-0.44, -0.185, 0.06), (0.44, -0.03, 0.072), WHITE)
    panel_hole(m, -0.44, 0.44, 0.072, h - 0.012, cx, cz, r + 0.006, -0.185, -0.172, WHITE, n=32)
    # fan chamber: shroud (venturi) ring, dark back plate, motor and its four arms
    annulus(m, (cx, -0.172, cz), (0, 1, 0), r + 0.006, r + 0.014, 0.135, DARK, segs=32)
    m.box((cx - r - 0.02, -0.038, cz - r - 0.02), (cx + r + 0.02, -0.03, cz + r + 0.02), DARK)
    m.cyl((cx, -0.075, cz), (cx, -0.038, cz), 0.055, DARK, segs=16)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.bar((cx + 0.05 * math.cos(a), -0.06, cz + 0.05 * math.sin(a)),
              (cx + (r + 0.008) * math.cos(a), -0.06, cz + (r + 0.008) * math.sin(a)), 0.012, 0.006, DARK, up=(0, 1, 0))
    # grille: concentric rings and eight spokes in front of the hole, a plain centre cap (no maker's name)
    for f in (1.0, 0.78, 0.56, 0.34):
        rr = (r + 0.004) * f
        annulus(m, (cx, -0.2, cz), (0, 1, 0), rr - 0.004, rr, 0.008, DARK, segs=24)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        m.bar((cx + 0.04 * math.cos(a), -0.193, cz + 0.04 * math.sin(a)),
              (cx + (r + 0.004) * math.cos(a), -0.193, cz + (r + 0.004) * math.sin(a)), 0.005, 0.010, DARK, up=(0, 1, 0))
    m.cyl((cx, -0.2, cz), (cx, -0.188, cz), 0.045, DARK, segs=16)
    # right-hand front panel: louvres and a blank rating plate
    for k in range(6):
        z = 0.12 + k * 0.045
        m.box((0.20, -0.192, z), (0.40, -0.185, z + 0.018), WHITE, bevel=0.001)
    m.box((0.24, -0.188, h - 0.10), (0.39, -0.185, h - 0.05), GALV)
    # back: coil behind a wire guard, service valve cover and the two valves the pipes leave from
    m.box((-0.43, 0.185, 0.09), (0.20, 0.192, h - 0.03), GALV)
    for k in range(11):
        x = -0.42 + k * 0.06
        m.box((x - 0.0015, 0.192, 0.09), (x + 0.0015, 0.198, h - 0.03), DARK)
    for z in (0.12, 0.06 + (h - 0.06) / 2, h - 0.06):
        m.box((-0.43, 0.196, z - 0.0015), (0.20, 0.2, z + 0.0015), DARK)
    m.box((0.24, 0.185, 0.09), (0.43, 0.198, 0.34), WHITE, bevel=0.002)
    for vx in (0.30, 0.37):
        m.cyl((vx, 0.198, 0.17), (vx, 0.24, 0.17), 0.012, "Aluminium_Cast", segs=10)
        m.cyl((vx, 0.215, 0.17), (vx, 0.225, 0.17), 0.016, "Aluminium_Cast", segs=6)
    m.footprint = ((-0.45, -0.2, 0.0), (0.45, 0.2, h))
    m.builder = f"L1_block.json {ids} size 0.9 x {h} x 0.4"
    return m


def build_ac_fan(name, h, pivot):
    """Three-bladed axial fan; origin on its axis (local -y faces the grille), spins about local y."""
    m = local_model(name, pivot, kind="prop", role="L1 air conditioning fan (spins about level z while running)")
    _, _, r = fan_geometry(h)
    tip = r - 0.012
    m.cyl((0, -0.03, 0), (0, 0.03, 0), 0.05, DARK, segs=16)
    SH.lathe(m, [(0.0, 0.0), (0.05, 0.0), (0.03, 0.02), (0.0, 0.026)], DARK, segs=16,
             at=SH.frame((0, -0.03, 0), (1, 0, 0), (0, 0, 1)))
    for k in range(3):
        a = k * 2 * math.pi / 3
        u = Vector((math.cos(a), 0.0, math.sin(a)))
        t = Vector((-math.sin(a), 0.0, math.cos(a)))
        pitch = math.radians(28)
        v = t * math.cos(pitch) + Vector((0, -1, 0)) * math.sin(pitch)
        outline = [(0.045, -0.035), (tip * 0.55, -0.07), (tip * 0.92, -0.075), (tip, -0.04), (tip, 0.03),
                   (tip * 0.9, 0.065), (tip * 0.55, 0.055), (0.045, 0.03)]
        SH.plate(m, outline, -0.002, 0.002, "Plastic_Mid", at=SH.frame((0, 0, 0), u, v))
    m.footprint = None
    m.builder = "fan of the unit's grille"
    return m


def build_ac_rack():
    """P33's rack over unit 1 (P31): galvanised angle posts, top beams and bearers, side braces."""
    m = model("SM_L1_Yard_ACRack", (6.6, 3.6, 0.9), kind="prop", role="L1 P33 steel rack over P31")
    y0, yt = 3.6, 4.45
    posts = [(6.04, 0.62), (6.04, 1.14), (7.08, 0.62), (7.08, 1.14)]
    for px, pz in posts:
        lbox(m, px, px + 0.04, y0 + 0.006, yt - 0.08, pz, pz + 0.004, GALV)
        lbox(m, px, px + 0.004, y0 + 0.006, yt - 0.08, pz, pz + 0.04, GALV)
        lbox(m, px - 0.03, px + 0.07, y0, y0 + 0.006, pz - 0.03, pz + 0.07, GALV, bevel=0.0015)
    for pz in (0.62, 1.14):
        lbox(m, 6.04, 7.12, yt - 0.08, yt - 0.04, pz, pz + 0.04, GALV, bevel=0.0015)
        lbar(m, (6.06, y0 + 0.12, pz + 0.02), (7.10, yt - 0.10, pz + 0.02), 0.03, 0.004, GALV, up=(0, 1, 0))
    for bx in (6.34, 7.02):
        lbox(m, bx, bx + 0.04, yt - 0.04, yt, 0.62, 1.18, GALV, bevel=0.0015)
    for px in (6.04, 7.08):
        lbox(m, px, px + 0.04, yt - 0.30, yt - 0.27, 0.66, 1.14, GALV)
    m.footprint = None
    m.builder = "L1_block.json P33 'on a steel rack over unit 1'"
    return m


def build_ac_pipes(units):
    """Pipe runs: insulated refrigerant pairs and a condensate hose from each unit's back valves into white PVC
    trunking on the side passage roof, along it to the corner block's east wall (x 6.0) and up into the wall."""
    m = model("SM_L1_Yard_ACPipes", (6.0, 3.6, 1.26), kind="prop", role="L1 P31 to P33 pipe runs and trunking")
    T = "Plastic_White_Aged"
    INS = "Rubber_Smooth"
    zt0, zt1 = 1.22, 1.30
    lbox(m, 6.0, 8.02, 3.6, 3.66, zt0, zt1, T, bevel=0.002)                  # roof run
    lbox(m, 6.0, 6.06, 3.66, 4.92, zt0, zt1, T, bevel=0.002)                 # riser on the corner block wall
    lbox(m, 6.0, 6.09, 4.92, 5.02, zt0 - 0.01, zt1 + 0.01, T, bevel=0.002)   # wall entry box
    lbox(m, 6.06, 7.12, 4.60, 4.66, zt0, zt1, T, bevel=0.002)                # upper run for P33
    for k, x in enumerate((6.0, 6.9, 7.8)):
        lbox(m, x, x + 0.004, 3.6, 3.665, zt0 - 0.003, zt1 + 0.003, T)       # joint covers
    for (ux, uy, uz) in units:
        top_run = uy > 4.0
        ty = 4.63 if top_run else 3.63
        for i, dx in enumerate((0.30, 0.37)):
            x = ux + dx
            p0 = (x, uy + 0.17, uz + 0.24)
            if top_run:
                pts = [p0, (x, uy + 0.17, zt0 + 0.004)]
            else:
                pts = [p0, (x, uy + 0.17, uz + 0.28), (x, ty + 0.07, zt0 + 0.04), (x, ty, zt0 + 0.04)]
            sec = [(0.014 * math.cos(2 * math.pi * k / 8), 0.014 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
            SH.sweep(m, [L(*p) for p in pts], sec, INS, up=(1.0, 0.0, 0.0))
        hx = ux + 0.15
        hose = [(hx, uy + 0.065, uz + 0.17), (hx, uy + 0.03, uz + 0.30), (hx, 3.61, uz + 0.36)]
        sec = [(0.008 * math.cos(2 * math.pi * k / 6), 0.008 * math.sin(2 * math.pi * k / 6)) for k in range(6)]
        SH.sweep(m, [L(*p) for p in hose], sec, "Plastic_Mid", up=(1.0, 0.0, 0.0))
    m.footprint = None
    m.builder = "inferred route: the image shows no pipes; trunking to the corner block wall"
    return m

# ---------------------------------------------------------------- wheelie bins P37, P38 (1100 l, four castors)

BIN_HINGE = (0.0, 0.49, 1.29)          # lid hinge axis in the body's frame (y north = back, z up)


def _hw(z):
    return 0.52 + 0.075 * (z - 0.21) / 1.01


def _hd(z):
    return 0.39 + 0.075 * (z - 0.21) / 1.01


def castor(m, x, y):
    m.cyl((x - 0.022, y, 0.075), (x + 0.022, y, 0.075), 0.075, "Rubber_Smooth", segs=14)
    m.cyl((x - 0.034, y, 0.075), (x + 0.034, y, 0.075), 0.028, GALV, segs=8)
    for sx in (-1, 1):
        x0, x1 = sorted((x + sx * 0.026, x + sx * 0.032))
        m.box((x0, y - 0.03, 0.075), (x1, y + 0.03, 0.172), GALV)
    m.box((x - 0.055, y - 0.045, 0.172), (x + 0.055, y + 0.045, 0.182), GALV, bevel=0.002)
    m.cyl((x, y, 0.182), (x, y, 0.215), 0.035, GALV, segs=10)


def build_bin_body(name, slot, pivot, bid):
    m = local_model(name, pivot, kind="prop", role=f"L1 {bid} 1100 l wheelie bin body (lid separate)")
    rr = SH.rounded_rect
    z0, z1, t = 0.21, 1.22, 0.008
    loft_shell(m, rr(1.04, 0.78, 0.06, 2), z0, rr(1.19, 0.93, 0.07, 2), z1,
               rr(1.04 - 2 * t, 0.78 - 2 * t, 0.052, 2), rr(1.19 - 2 * t, 0.93 - 2 * t, 0.062, 2), t, slot)
    ring_prism(m, rr(1.25, 1.0, 0.08, 2), rr(1.17, 0.91, 0.06, 2), 1.20, 1.27, slot)
    for x in (-0.43, 0.43):
        for y in (-0.29, 0.29):
            castor(m, x, y)
    # under-frame lugs the castors bolt to
    for y in (-0.29, 0.29):
        m.box((-0.50, y - 0.06, 0.205), (0.50, y + 0.06, 0.225), slot, bevel=0.004)
    # side trunnions (lifting pegs)
    for sx in (-1, 1):
        a, b = sorted((sx * (_hw(1.0) - 0.012), sx * 0.600))
        m.cyl((a, 0.0, 1.0), (b, 0.0, 1.0), 0.03, slot, segs=12)
        a, b = sorted((sx * 0.600, sx * 0.613))
        m.cyl((a, 0.0, 1.0), (b, 0.0, 1.0), 0.042, slot, segs=12)
    # horizontal ribs round the body and two vertical ribs on the front
    for z in (0.55, 0.85):
        hw, hd = _hw(z), _hd(z)
        ring_prism(m, rr(2 * hw + 0.016, 2 * hd + 0.016, 0.07, 2), rr(2 * hw - 0.004, 2 * hd - 0.004, 0.06, 2),
                   z, z + 0.03, slot)
    for x in (-0.30, 0.30):
        m.bar((x, -_hd(0.25) + 0.002, 0.25), (x, -_hd(1.18) + 0.002, 1.18), 0.05, 0.016, slot, up=(0, 1, 0))
    # back push bar on two stand-offs, hinge knuckles on the rim
    yb = _hd(1.10)
    for x in (-0.40, 0.40):
        m.box((x - 0.02, yb - 0.01, 1.08), (x + 0.02, 0.475, 1.12), slot, bevel=0.003)
    m.cyl((-0.42, 0.482, 1.10), (0.42, 0.482, 1.10), 0.016, slot, segs=10)
    hy, hz = BIN_HINGE[1], BIN_HINGE[2]
    for x0, x1 in ((-0.46, -0.38), (0.38, 0.46)):
        m.box((x0, hy - 0.04, 1.24), (x1, hy + 0.004, hz), slot)
        m.cyl((x0, hy, hz), (x1, hy, hz), 0.018, slot, segs=10)
    # blank label plate on the front (no council name or maker)
    yl = -_hd(0.95)
    m.box((-0.15, yl - 0.008, 0.86), (0.15, yl + 0.004, 0.98), "Paper_Label", bevel=0.002)
    m.box((-0.13, yl - 0.009, 0.94), (0.13, yl - 0.007, 0.955), DARK)
    m.footprint = None
    m.builder = f"L1_block.json {bid} 1.25 x 1.35 x 1.0 (with the lid)"
    return m


def build_bin_lid(name, pivot):
    m = local_model(name, pivot, kind="prop", role="L1 P37 and P38 wheelie bin lid, green; pivot on the hinge axis, "
                                                    "opens by rotating about local x (level x)")
    rr = SH.rounded_rect
    S = "Plastic_Bin_Green"
    SH.plate(m, rr(1.24, 0.98, 0.08, 2, 0.0, -0.49), -0.02, 0.012, S, chamfer=0.004)
    SH.plate(m, rr(1.02, 0.74, 0.07, 2, 0.0, -0.50), 0.012, 0.048, S, chamfer=0.01)
    m.box((-0.60, -0.985, -0.075), (0.60, -0.968, -0.02), S, bevel=0.004)
    for sx in (-1, 1):
        a, b = sorted((sx * 0.600, sx * 0.618))
        m.box((a, -0.96, -0.05), (b, -0.06, -0.02), S, bevel=0.003)
    m.box((-0.25, -0.95, 0.012), (0.25, -0.915, 0.03), S, bevel=0.004)
    for x0, x1 in ((-0.55, -0.47), (-0.37, -0.29), (0.29, 0.37), (0.47, 0.55)):
        m.cyl((x0, 0.0, 0.0), (x1, 0.0, 0.0), 0.018, S, segs=10)
        m.box((x0, -0.07, -0.012), (x1, -0.004, 0.012), S)
    m.footprint = None
    m.builder = "lid of P37 and P38"
    return m