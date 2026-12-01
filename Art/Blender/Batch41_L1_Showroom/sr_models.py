"""Batch 41 models: the showroom's cases and counters (on Batch01's shopfitting assemblies, so the finish level matches
the reused chair), the O12 open-backed display, and the dressing that makes the shop a place someone
works in. Every model is authored in level orientation (Blender x east, y north, z up) with its pivot at the plan
centre of its base, unless the docstring says it hangs on a wall (pivot on the wall face, model in front of it, -y)
or from the ceiling (pivot on the ceiling, model below it). Free-standing dressing faces -y at yaw 0."""

import importlib.util
import math
import os
import sys

from mathutils import Matrix, Vector

from drylib import geo
from drylib import shapes as SH

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Art", "Blender", "Batch29_L1_Jeweller"))
import jw_dressing as JD          # noqa: E402  (Batch29's window-display dressing: busts, trays, pillows; used, not edited)

PRE = "SM_L1_Showroom_"
WV, SS, SP, GL, FF, PD = "Wood_Veneer", "Stainless_Brushed", "Steel_Painted", "Glass_Laminated", "Fabric_Felt", "Plastic_Dark"
BR = "Brass_Aged"                 # Batch29 slot: aged lacquered brass
VEL, LIN, GOLD = "Fabric_Velvet", "Fabric_Linen", "Gold_Polished"
CREAM, LABEL, WHITE = "Plastic_White_Aged", "Paper_Label", "Plastic_White"
EMIT = "Emit_Diffuser"            # Batch04 slot: the opal diffuser of every switched fitting (lit class per light)
MIRROR, COIR, INK, LEAF, POT = "Mirror_Silvered", "Coir_Mat", "Ink_Print", "Foliage_Green", "Ceramic_Glazed"

NEW_SLOTS = {
    "Mirror_Silvered": dict(albedo="#C9CDCF", metallic=1.0, smooth=0.97, kind="plain",
                            unity="M_Mirror (new: silvered glass of the customer mirror; a reflection probe in Unity)"),
    "Coir_Mat": dict(albedo="#7A6248", metallic=0.0, smooth=0.08, kind="fabric",
                     unity="M_Coir_Mat (new: coir door mat with a rubber edge; fibre noise, normal 0.6)"),
    "Ink_Print": dict(albedo="#2C2A28", metallic=0.0, smooth=0.30, kind="plain",
                      unity="M_Ink_Print (new: printed and painted lettering on signs, certificates and the clock dial)"),
    "Ceramic_Glazed": dict(albedo="#5E6B5A", metallic=0.0, smooth=0.70, kind="plain",
                           unity="M_Ceramic_Glazed (new: the plant pot's sage glaze)"),
}
# Slots another batch defined (stand-ins built from these specs when drylib has no class of that name).
BORROWED = {
    "Brass_Aged": dict(albedo="#9C8052", metallic=1.0, smooth=0.55, kind="plain", unity="Batch29 M_Brass_Aged"),
    "Fabric_Linen": dict(albedo="#D3C7AD", metallic=0.0, smooth=0.20, kind="plain", unity="Batch29 M_Fabric_Linen"),
    "Foliage_Green": dict(albedo="#4F5B36", metallic=0.0, smooth=0.20, kind="plain", unity="L1 kit M_Foliage_Green"),
}


# One shopfitter's system (walk of 01-12: the cases were of random sizes). Every case and counter is built from these:
# module widths of 1.1 m and half a module (0.55 m); one plinth (Batch01's 0.1 m, set back 0.05 m); one counter height
# (0.95 m, deck at 0.62 m); wall units 0.6 m deep on one front line; tall cases and the wall-hung cabinets end on one
# top line (2.1 m, the door heads); the same brass trim; the tall cases' glass shelves on the counter line, the wall
# cabinets' underside and the wall cabinets' shelf line, so the lines run through the whole wall.
MODULE = 1.1
HALF = MODULE / 2
COUNTER_H = 0.95
DECK = 0.62
CARCASS = 0.60
WALL_D = 0.6
TOP_LINE = 2.1
CANOPY = 0.08
UPPER_Z0 = 1.35
UPPER_D = 0.3
SHELF_LINES = (COUNTER_H, UPPER_Z0, 1.72)
DESK_H = 0.75


def load_b01():
    path = os.path.join(REPO, "Art", "Blender", "Batch01_ShowroomFitout", "build.py")
    spec = importlib.util.spec_from_file_location("b01_build", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # The new cases take Batch01's assemblies with brass in place of stainless (ART: old English jeweller, brass trim).
    mod.SS = BR
    return mod


B01 = load_b01()


def rz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def tr(x, y, z=0.0):
    return Matrix.Translation((x, y, z))


def rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def led(m, x0, x1, y0, y1, z0, z1):
    """A diffuser strip: the only faces on the emitter slot."""
    m.box((x0, y0, z0), (x1, y1, z1), EMIT)


def torus(m, c, R, r, slot, plane="xz", n=14, s=6):
    pts = []
    for i in range(n + 1):
        t = 2 * math.pi * i / n
        if plane == "xz":
            pts.append(Vector((c[0] + R * math.cos(t), c[1], c[2] + R * math.sin(t))))
        else:
            pts.append(Vector((c[0] + R * math.cos(t), c[1] + R * math.sin(t), c[2])))
    for a, b in zip(pts[:-1], pts[1:]):
        m.cyl(a, b, r, slot, segs=s)


# ================================================================ cases and counters

def case_island():
    m = geo.Model(PRE + "Case_Island", kind="hero", footprint=((-1.1, -0.5, 0), (1.1, 0.5, 0.95)),
                  builder="L1_block.json jeweller.furniture 'Display Island' rect [2.4, 2.5, 4.6, 3.5], height 0.95",
                  role="Glass-topped island counter case: two 1.1 m bays, drawers and sliding glass doors on the north "
                       "(staff) side, brass frame, felt deck, LED profile under the south top rail")
    m.push(rz(-90))       # canonical long axis y -> level x, customer +x -> south, staff -x -> north
    B01.cabinet(m, 2.2, 1.0, 0.60, "plinth", (2, 2, "drawer"), modules=2)
    m.box((-0.5, -1.1, 0.60), (0.5, 1.1, 0.62), WV, bevel=0.002)
    B01.vitrine(m, 2.2, 1.0, 0.62, 0.95, modules=2, staff="sliding", track="solid")
    hx = 0.5
    led(m, hx - 0.034, hx - 0.024, -1.1 + 0.03, 1.1 - 0.03, 0.902, 0.905)
    m.pop()
    m.notes.append("Emit_Diffuser: the strip under the brass LED profile, south top rail (lit class Emit_Display)")
    return m


def case_wall():
    L, D = 2 * MODULE, WALL_D
    m = geo.Model(PRE + "Case_Wall", kind="hero", footprint=((-L / 2, -D / 2, 0), (L / 2, D / 2, COUNTER_H)),
                  builder="L1_block.json jeweller.furniture 'Wall Case' rect [0.85, 5.3, 3.05, 5.9], height 0.95",
                  role="Wall counter case against the north wall, two 1.1 m modules: cupboards and sliding glass doors "
                       "to the room (south), felt back against the wall, brass frame, LED profile")
    m.push(rz(90))        # canonical staff -x -> south (the room), customer +x -> the wall
    B01.cabinet(m, L, D, CARCASS, "plinth", (2, 1, "door"), modules=2)
    m.box((-D / 2, -L / 2, CARCASS), (D / 2, L / 2, DECK), WV, bevel=0.002)
    B01.vitrine(m, L, D, DECK, COUNTER_H, modules=2, staff="sliding", track="solid")
    hx = D / 2
    m.box((hx - 0.03, -L / 2 + 0.02, DECK + 0.012), (hx - 0.02, -0.012, COUNTER_H - 0.055), FF)
    m.box((hx - 0.03, 0.012, DECK + 0.012), (hx - 0.02, L / 2 - 0.02, COUNTER_H - 0.055), FF)
    led(m, hx - 0.034, hx - 0.024, -L / 2 + 0.03, L / 2 - 0.03, 0.902, 0.905)
    m.pop()
    return m


def case_wall_upper():
    L, D, H, t = 2 * MODULE, UPPER_D, TOP_LINE - UPPER_Z0, 0.018
    m = geo.Model(PRE + "Case_WallUpper", kind="prop", footprint=((-L / 2, -D, 0), (L / 2, 0.0, H)),
                  builder="none: wall-hung over the Wall Case, its 2.2 m and its module joint, from 1.35 m to the "
                          "2.1 m top line (no floor footprint)",
                  role="Wall-hung glazed cabinet over the wall case: veneer carcass, felt back, a glass shelf on "
                       "brass studs on the 1.72 m shelf line, sliding glass front in a brass track, LED strip under "
                       "the top")
    hx = L / 2
    m.box((-hx, -t, 0), (hx, 0.0, H), WV, skip=("+y",))                                  # back on the wall
    m.box((-hx + t, -t - 0.004, 0.06), (hx - t, -t, H - 0.06), FF)                         # felt back
    m.box((-hx, -D, 0), (hx, -t, 0.06), WV, bevel=0.002)                                   # base
    m.box((-hx, -D, H - 0.06), (hx, -t, H), WV, bevel=0.002)                               # top
    for x0, x1 in ((-hx, -hx + t), (hx - t, hx)):
        m.box((x0, -D, 0.06), (x1, -t, H - 0.06), WV, bevel=0.0015)
    m.box((-0.009, -D + 0.04, 0.06), (0.009, -t, H - 0.06), WV)                             # centre division
    for z in (SHELF_LINES[2] - UPPER_Z0,):
        for a, b in ((-hx + t, -0.009), (0.009, hx - t)):
            m.box((a + 0.002, -D + 0.045, z), (b - 0.002, -t - 0.004, z + 0.008), GL)
            for xs in (a + 0.04, b - 0.04):
                m.cyl((xs, -t - 0.004, z - 0.006), (xs, -t - 0.03, z - 0.006), 0.004, BR, segs=6)
    # sliding front: two panes in a brass track, finger pulls
    for z0, z1 in ((0.06, 0.075), (H - 0.075, H - 0.06)):
        m.box((-hx + t, -D, z0), (hx - t, -D + 0.03, z1), BR)
    m.box((-hx + t, -D + 0.006, 0.075), (0.02, -D + 0.012, H - 0.075), GL)
    m.box((-0.02, -D + 0.018, 0.075), (hx - t, -D + 0.024, H - 0.075), GL)
    for x in (-0.04, 0.04):
        m.box((x - 0.012, -D + 0.0005 + (0.018 if x > 0 else 0.0), 0.2), (x + 0.012, -D + 0.006 + (0.018 if x > 0 else 0.0), 0.27), BR)
    m.box((-hx + 0.03, -D + 0.04, H - 0.072), (hx - 0.03, -D + 0.05, H - 0.06), BR)        # LED profile
    led(m, -hx + 0.035, hx - 0.035, -D + 0.041, -D + 0.049, H - 0.075, H - 0.072)
    return m


def case_tall():
    L, D = HALF, WALL_D
    m = geo.Model(PRE + "Case_Tall", kind="hero", footprint=((-L / 2, -D / 2, 0), (L / 2, D / 2, TOP_LINE)),
                  builder="L1_block.json jeweller.furniture 'Tower Case' rect [0.3, 5.3, 0.85, 5.9] and 'Watch Case' "
                          "rect [3.05, 5.3, 3.6, 5.9], height 2.1",
                  role="Tall case, half a module: the wall counter's cupboard base and deck, a hinged glass door on "
                       "brass patch fittings to the room, glass shelves on the counter line, the wall cabinets' "
                       "underside and their shelf line, lit canopy up to the 2.1 m top line")
    m.push(rz(90))        # canonical staff -x -> south (the room), customer +x -> the wall
    B01.cabinet(m, L, D, CARCASS, "plinth", (1, 1, "door"), modules=1)
    m.box((-D / 2, -L / 2, CARCASS), (D / 2, L / 2, DECK), WV, bevel=0.002)
    B01.vitrine(m, L, D, DECK, TOP_LINE - CANOPY, modules=1, staff="hinged", top="canopy")
    hx = D / 2
    m.box((hx - 0.03, -L / 2 + 0.02, DECK + 0.012), (hx - 0.02, L / 2 - 0.02, TOP_LINE - CANOPY - 0.03), FF)
    for z in SHELF_LINES:
        m.box((-hx + 0.03, -L / 2 + 0.03, z), (hx - 0.032, L / 2 - 0.03, z + 0.008), GL)
        for ys in (-L / 2 + 0.05, L / 2 - 0.05):
            m.box((hx - 0.045, ys - 0.01, z - 0.012), (hx - 0.032, ys + 0.01, z), BR)
    led(m, hx - 0.034, hx - 0.024, -L / 2 + 0.03, L / 2 - 0.03, TOP_LINE - CANOPY - 0.018, TOP_LINE - CANOPY - 0.015)
    m.pop()
    m.box((-L / 2, -D / 2, TOP_LINE - CANOPY), (L / 2, D / 2, TOP_LINE), WV, bevel=0.002)
    return m


def desk_consultation():
    L, D, H = MODULE, WALL_D, DESK_H
    m = geo.Model(PRE + "Desk_Consultation", kind="hero", footprint=((-L / 2, -D / 2, 0), (L / 2, D / 2, H)),
                  builder="L1_block.json jeweller.furniture 'Consultation Desk' rect [-0.8, 5.3, 0.3, 5.9], height 0.75",
                  role="Consultation desk, one module, fitted at the west end of the north wall run: drawer pedestal "
                       "on the plinth, veneer end panel and modesty panel, 30 mm veneer top with the cases' brass "
                       "edge and a felt viewing pad let into it; a chair is tucked under it (pivot plan centre, the "
                       "room to -y)")
    hx, hy, tp = L / 2, D / 2, 0.03
    T = 0.018
    pw = 0.4                                                                                 # pedestal width
    # pedestal on the system plinth, three drawers to the room
    m.box((-hx + 0.05, -hy + 0.05, 0), (-hx + pw - 0.05, hy - 0.05, 0.1), SP, skip=("-z",))
    m.box((-hx, -hy + 0.03, 0.1), (-hx + pw, hy, H - tp), WV, bevel=0.0015)
    dz = (H - tp - 0.1 - 0.004) / 3
    for k in range(3):
        z0, z1 = 0.102 + k * dz + 0.0015, 0.102 + (k + 1) * dz - 0.0015
        m.box((-hx + 0.003, -hy + 0.012, z0), (-hx + pw - 0.003, -hy + 0.03, z1), WV, bevel=0.0015)
        zc = (z0 + z1) / 2                                                                  # pull inside the top's line
        m.box((-hx + pw / 2 - 0.05, -hy, zc - 0.006), (-hx + pw / 2 + 0.05, -hy + 0.012, zc + 0.006), BR, bevel=0.002)
    # end panel at the east end, modesty panel against the wall
    m.box((hx - T, -hy, 0), (hx, hy, H - tp), WV, bevel=0.0015)
    m.box((-hx + pw, hy - T, 0.25), (hx - T, hy, H - tp), WV, bevel=0.0015)
    # top: veneer board, the cases' brass edge on the room side, a felt viewing pad let in flush
    px0, px1, py0, py1 = -0.2, 0.35, -hy + 0.08, hy - 0.12                                 # the pad's opening
    m.box((-hx, -hy + 0.008, H - tp), (hx, py0, H), WV, bevel=0.002)
    m.box((-hx, py1, H - tp), (hx, hy, H), WV, bevel=0.002)
    m.box((-hx, py0, H - tp), (px0, py1, H), WV)
    m.box((px1, py0, H - tp), (hx, py1, H), WV)
    m.box((px0, py0, H - tp), (px1, py1, H - 0.003), WV)
    m.box((px0, py0, H - 0.003), (px1, py1, H - 0.0005), FF)
    m.box((-hx, -hy, H - tp), (hx, -hy + 0.008, H), BR, bevel=0.001)
    return m


def counter_sales():
    m = geo.Model(PRE + "Counter_Sales", kind="hero", footprint=((-0.3, -1.1, 0), (0.3, 1.1, 0.95)),
                  builder="L1_block.json jeweller.furniture 'Sales Counter' rect [6.2, 2.0, 6.8, 4.2], height 0.95",
                  role="Sales counter, customer side west, two 1.1 m modules: a glass showcase to the north (drawers "
                       "and sliding doors to the staff), a solid veneer top to the south over two open staff bays "
                       "(shelf, bin and step stool space, cash drawer)")
    m.push(rz(180))       # canonical customer +x -> west; canonical +y -> south
    h = HALF
    m.push(tr(0, -h))     # canonical y -1.1..0: showcase (level north)
    B01.cabinet(m, MODULE, 0.6, CARCASS, "plinth", (2, 2, "drawer"), modules=1)
    m.box((-0.3, -h, CARCASS), (0.3, h, DECK), WV, bevel=0.002)
    B01.vitrine(m, MODULE, 0.6, DECK, COUNTER_H, modules=1, staff="sliding", track="solid")
    led(m, 0.3 - 0.034, 0.3 - 0.024, -h + 0.03, h - 0.03, 0.902, 0.905)
    m.pop()
    m.push(tr(0, h))      # canonical y 0..1.1: solid top over open bays (level south)
    e = h - 0.018
    m.box((-0.25, -h + 0.05, 0), (0.25, h - 0.05, 0.1), SP, skip=("-z",))
    m.box((-0.3, -h, 0.92), (0.3, h, COUNTER_H), WV, bevel=0.003)
    for y0, y1 in ((-h, -e), (e, h)):
        m.box((-0.3, y0, 0.1), (0.3, y1, 0.92), WV, bevel=0.0015)
    m.box((0.282, -e, 0.1), (0.3, e, 0.795), WV, bevel=0.0015)                              # customer face
    m.box((0.282, -e, 0.795), (0.3, e, 0.815), BR, bevel=0.0008)
    m.box((0.282, -e, 0.815), (0.3, e, 0.92), WV, bevel=0.0015)
    m.box((0.264, -e, 0.1), (0.282, e, 0.92), WV)                                           # backing
    m.box((-0.3, -e, 0.1), (0.264, e, 0.118), WV)                                           # bay floor
    m.box((-0.3, -0.009, 0.118), (0.264, 0.009, 0.92), WV, bevel=0.0015)                    # division
    for a, b in ((-e, -0.009), (0.009, e)):
        m.box((-0.29, a, 0.45), (0.264, b, 0.468), WV, bevel=0.0015)                        # shelves
    # cash drawer under the top in the bay at canonical y > 0 (level south end), front to the staff (canonical -x)
    m.box((-0.293, 0.05, 0.80), (0.1, 0.46, 0.92), SP, bevel=0.001)
    m.box((-0.297, 0.06, 0.805), (-0.293, 0.45, 0.915), SP)
    m.cyl((-0.297, 0.40, 0.86), (-0.2995, 0.40, 0.86), 0.009, BR, segs=10)
    m.pop()
    m.pop()
    return m


def o12_display():
    m = geo.Model(PRE + "O12_Display", kind="prop", footprint=((-0.2, -0.95, 0), (0.2, 0.95, 0.9)),
                  builder="L1_block.json jeweller.floors.ground.windows 'Canal window' display: x -1.3..-0.8 (wall "
                          "centre line), z 3.6..5.5, bed 0.6, open back; built from the wall's inner face (x -1.2)",
                  role="Open-backed canal window display: veneer bed at sill height, linen cloth, three stepped cream "
                       "plinth groups for busts and watch stands, brass lip on the room edge, LED strip in an upstand "
                       "behind the glass lighting the stock")
    x0, x1, y0, y1, bed = -0.2, 0.2, -0.95, 0.95, 0.6
    m.box((x0, y0, 0), (x1, y1, bed - 0.015), WV, skip=("-z",), bevel=0.0)
    m.box((x0 + 0.012, y0 + 0.01, bed - 0.015), (x1 - 0.01, y1 - 0.01, bed), LIN)
    m.box((x1 - 0.01, y0, bed - 0.04), (x1, y1, bed), BR)                                   # brass lip, room edge
    m.box((x1 - 0.03, y0 + 0.02, 0.0), (x1 - 0.02, y1 - 0.02, 0.1), SP, skip=("-z",))       # dark kick
    m.box((x0, y0, bed - 0.015), (x0 + 0.012, y1, bed + 0.03), WV)                          # street upstand
    led(m, x0 + 0.012, x0 + 0.024, y0 + 0.03, y1 - 0.03, bed, bed + 0.006)
    m.box((x0 + 0.024, y0 + 0.02, bed), (x0 + 0.03, y1 - 0.02, bed + 0.03), BR)
    plinths = []
    for yc in (-0.6, 0.0, 0.6):
        m.box((-0.07, yc - 0.07, bed), (0.07, yc + 0.07, bed + 0.30), CREAM, bevel=0.005)    # bust riser
        m.box((-0.074, yc - 0.074, bed + 0.282), (0.074, yc + 0.074, bed + 0.30), WV)
        plinths.append(("riser", (0.0, yc, bed + 0.30)))
        for dy in (-0.17, 0.17):
            m.box((-0.06, yc + dy - 0.07, bed), (0.08, yc + dy + 0.07, bed + 0.12), CREAM, bevel=0.005)
            plinths.append(("block", (0.01, yc + dy, bed + 0.12)))
    m.plinths = plinths
    return m


# ================================================================ stock (instanced, light)

def stock_bust():
    m = geo.Model(PRE + "Stock_Bust", kind="prop", role="Linen neck bust with two chains and a pendant (scale per instance)")
    JD.bust(m, 0.0, 0.0, 0.0, 1.0, chains=[("g", 0.312, 0.08), ("s", 0.30, 0.115)])
    return m


def stock_ring_tray():
    """A veneer tray, 8 mm base, with the velvet insert standing on it 5 mm in from its edge, 15 rings sunk into the
    insert's slots. Walk 2: the velvet box (Batch29's ring_tray) stood in the veneer slab, the slab's top a 3 mm ledge
    round a bevelled foot inside it, and the two flashed through each other behind the case glass (387 to 247 flashes
    per stand)."""
    m = geo.Model(PRE + "Stock_RingTray", kind="prop", role="Velvet ring tray, 15 rings in slots (dressing, not loot)")
    w, d, base, top = 0.266, 0.156, 0.008, 0.036
    m.box((-w / 2, -d / 2, 0.0), (w / 2, d / 2, base), WV, bevel=0.0015, skip=("-z",))
    iw, idp = w - 0.01, d - 0.01
    m.box((-iw / 2, -idp / 2, base), (iw / 2, idp / 2, top), VEL, bevel=0.004, skip=("-z",))
    for i in range(5):
        for k in range(3):
            px = -iw / 2 + 0.035 + i * (iw - 0.07) / 4
            py = -idp / 2 + 0.035 + k * (idp - 0.07) / 2
            m.cyl((px, py, top - 0.004), (px, py, top + 0.008), 0.009, GOLD if (i + k) % 2 == 0 else SS,
                  segs=8, caps=(False, True))
    return m


def stock_watch_tray():
    m = geo.Model(PRE + "Stock_WatchTray", kind="prop", role="Velvet tray with three watches on pillows")
    m.box((-0.16, -0.06, 0.0), (0.16, 0.06, 0.02), VEL, bevel=0.003)
    for x in (-0.1, 0.0, 0.1):
        JD.watch_pillow(m, x, 0.005, 0.02)
    return m


def stock_watch_pillow():
    m = geo.Model(PRE + "Stock_WatchPillow", kind="prop", role="One watch on a velvet pillow")
    JD.watch_pillow(m, 0.0, 0.0, 0.0)
    return m


def stock_earrings():
    m = geo.Model(PRE + "Stock_EarringStand", kind="prop", role="Brass T-bar earring stand with four drops")
    JD.earring_stand(m, 0.0, 0.0, 0.0)
    return m


def stock_ring_cones():
    m = geo.Model(PRE + "Stock_RingCones", kind="prop", role="Two velvet ring cones on a velvet base")
    m.box((-0.07, -0.035, 0.0), (0.07, 0.035, 0.01), VEL, bevel=0.002)
    for x in (-0.035, 0.035):
        JD.ring_cone(m, x, 0.0, 0.01)
    return m


def stock_bangles():
    m = geo.Model(PRE + "Stock_BangleStand", kind="prop", role="Velvet bangle bar on a brass stem with three bangles")
    m.cyl((0, 0, 0), (0, 0, 0.006), 0.04, BR, segs=12)
    m.cyl((0, 0, 0.006), (0, 0, 0.085), 0.005, BR, segs=6)
    m.cyl((-0.08, 0, 0.1), (0.08, 0, 0.1), 0.016, VEL, segs=10)
    for x, slot in ((-0.05, GOLD), (0.0, SS), (0.05, GOLD)):
        # a bangle hung on the bar: a circle in the y-z plane, its top resting on the bar
        pts = [Vector((x, 0.034 * math.sin(2 * math.pi * i / 14), 0.082 + 0.034 * math.cos(2 * math.pi * i / 14)))
               for i in range(15)]
        for a, b in zip(pts[:-1], pts[1:]):
            m.cyl(a, b, 0.0035, slot, segs=5)
    return m


def stock_pendants():
    m = geo.Model(PRE + "Stock_PendantBar", kind="prop", role="Brass T-bar with three pendants on short chains")
    m.box((-0.035, -0.03, 0), (0.035, 0.03, 0.008), BR, bevel=0.002)
    m.cyl((0, 0, 0.008), (0, 0, 0.18), 0.004, BR, segs=6)
    m.cyl((-0.08, 0, 0.18), (0.08, 0, 0.18), 0.004, BR, segs=6)
    for i, x in enumerate((-0.06, 0.0, 0.06)):
        m.cyl((x, 0, 0.176), (x, 0, 0.12), 0.0012, GOLD, segs=4)
        m.cyl((x, -0.003, 0.11), (x, 0.003, 0.11), 0.011 if i != 1 else 0.014, GOLD, segs=10)
        m.cyl((x, -0.0045, 0.11), (x, -0.003, 0.11), 0.006, GL if i == 1 else GOLD, segs=8)
    return m


def stock_ring_box():
    m = geo.Model(PRE + "Stock_RingBox", kind="prop", role="Open ring box: leatherette shell, velvet slot, one ring")
    m.box((-0.028, -0.028, 0), (0.028, 0.028, 0.026), PD, bevel=0.003)
    m.box((-0.024, -0.024, 0.026), (0.024, 0.024, 0.03), VEL)
    m.push(tr(0, 0.028, 0.028) @ rx(-100))
    m.box((-0.028, 0.0, -0.004), (0.028, 0.056, 0.014), PD, bevel=0.003)
    m.pop()
    m.cyl((0, 0, 0.03), (0, 0, 0.034), 0.004, VEL, segs=6)
    pts = [Vector((0.009 * math.cos(2 * math.pi * i / 12), 0.0, 0.045 + 0.009 * math.sin(2 * math.pi * i / 12))) for i in range(13)]
    for a, b in zip(pts[:-1], pts[1:]):
        m.cyl(a, b, 0.0018, GOLD, segs=5)
    m.cyl((0, -0.002, 0.056), (0, 0.002, 0.056), 0.003, GL, segs=8)
    return m


def stock_chain_pad():
    m = geo.Model(PRE + "Stock_ChainPad", kind="prop", role="Velvet neck pad (wedge) with a chain and pendant laid on it")
    m.box((-0.08, -0.06, 0.0), (0.08, 0.06, 0.015), VEL, bevel=0.004)
    m.push(tr(0, 0.0, 0.015) @ rx(18))
    m.box((-0.07, -0.05, 0.0), (0.07, 0.06, 0.02), VEL, bevel=0.006, seg=2)
    path = []
    for i in range(13):
        t = -1 + 2 * i / 12
        path.append(Vector((0.055 * t, 0.05 - 0.075 * (1 - t * t), 0.021)))
    for a, b in zip(path[:-1], path[1:]):
        m.cyl(a, b, 0.0016, GOLD, segs=4)
    p = path[6]
    m.cyl((p.x, p.y - 0.012, 0.021), (p.x, p.y - 0.012, 0.025), 0.008, GOLD, segs=10)
    m.pop()
    return m


def stock_ticket():
    m = geo.Model(PRE + "Stock_PriceTicket", kind="prop", role="Folded price ticket (white card, the price as ink)")
    m.push(rx(-20))
    m.box((-0.016, -0.0008, 0.0), (0.016, 0.0, 0.02), LABEL)
    m.box((-0.012, -0.0010, 0.007), (0.012, -0.0008, 0.011), INK)
    m.pop()
    m.push(rx(20))
    m.box((-0.016, 0.0, 0.0), (0.016, 0.0008, 0.02), LABEL)
    m.pop()
    return m


# ================================================================ dressing

def till():
    m = geo.Model(PRE + "Till", kind="prop", role="Electronic cash register: drawer base, sloped key deck, customer "
                  "display on a short pole, receipt slot; faces -y (the staff)")
    m.box((-0.19, -0.2, 0), (0.19, 0.2, 0.1), CREAM, bevel=0.004)
    m.box((-0.17, -0.202, 0.015), (0.17, -0.2, 0.085), CREAM)                               # drawer front line
    m.box((-0.03, -0.205, 0.04), (0.03, -0.2, 0.055), PD)
    m.push(tr(0, -0.05, 0.1) @ rx(12))
    m.box((-0.17, -0.14, 0), (0.17, 0.14, 0.06), CREAM, bevel=0.005)
    for r in range(5):
        for c in range(7):
            x, y = -0.13 + c * 0.043, -0.1 + r * 0.038
            m.box((x - 0.016, y - 0.013, 0.06), (x + 0.016, y + 0.013, 0.068), "Plastic_Red" if (r, c) == (0, 6) else (CREAM if r == 4 else PD))
    m.box((-0.15, 0.1, 0.06), (0.05, 0.13, 0.065), GL)
    m.pop()
    m.box((0.06, 0.06, 0.1), (0.17, 0.18, 0.2), CREAM, bevel=0.004)                         # printer
    m.box((0.075, 0.12, 0.2), (0.155, 0.125, 0.205), PD)
    m.box((0.08, 0.118, 0.2), (0.15, 0.123, 0.26), LABEL)                                   # receipt paper
    m.cyl((-0.12, 0.16, 0.1), (-0.12, 0.16, 0.3), 0.012, CREAM, segs=8)
    m.box((-0.18, 0.13, 0.3), (-0.06, 0.19, 0.36), PD, bevel=0.004)
    m.box((-0.17, 0.19, 0.31), (-0.07, 0.191, 0.35), "Emit_Red")                            # customer display (standby)
    return m


def counter_set():
    """Everything on and in the sales counter except the till, in the counter's frame (pivot = the counter's pivot,
    level orientation; customer side -x, staff +x; top at 0.95; solid top y -1.1..0.0 (one module), bays below it)."""
    m = geo.Model(PRE + "SalesCounter_Dressing", kind="hero",
                  role="Sales counter set: card terminal, repairs sign, felt pad with a service tray, loupe, ring "
                       "sizers and cloths, ledger and pen, cordless phone, watch-strap rack, gift bags, tissue and "
                       "repair envelopes on the staff shelves")
    top = 0.95
    # card terminal on its cradle, tilted to the customer (west)
    m.box((-0.27, -0.44, top), (-0.17, -0.32, top + 0.012), PD, bevel=0.003)
    m.push(tr(-0.2, -0.38, top + 0.012) @ rz(90) @ rx(20))
    m.box((-0.04, -0.075, 0), (0.04, 0.075, 0.03), PD, bevel=0.004, seg=2)
    m.box((-0.03, 0.01, 0.03), (0.03, 0.06, 0.0315), GL)
    for r in range(4):
        for c in range(3):
            m.box((-0.026 + c * 0.02, -0.065 + r * 0.017, 0.03), (-0.012 + c * 0.02, -0.055 + r * 0.017, 0.033), CREAM)
    m.pop()
    # repairs sign: acrylic A5 stand facing the customer
    m.box((-0.27, -0.62, top), (-0.22, -0.48, top + 0.008), GL)
    m.push(tr(-0.245, -0.55, top + 0.008) @ rz(-90) @ rx(80) @ tr(0, 0.1, 0))
    SH.label(m, "REPAIRS", 0.03, CREAM, INK, 0.15, 0.2, 0.004, at=None, width=0.12)
    m.pop()
    # felt pad with a service tray, loupe, ring sizers, cloth
    m.box((-0.28, -0.30, top), (0.0, -0.05, top + 0.006), FF, bevel=0.002)
    m.box((-0.25, -0.27, top + 0.006), (-0.09, -0.16, top + 0.026), WV, bevel=0.003)
    m.box((-0.24, -0.26, top + 0.012), (-0.1, -0.17, top + 0.022), VEL)
    for i in range(3):
        m.cyl((-0.21 + i * 0.045, -0.215, top + 0.022), (-0.21 + i * 0.045, -0.215, top + 0.026), 0.009, GOLD, segs=8)
    m.cyl((-0.05, -0.22, top + 0.006), (-0.05, -0.22, top + 0.026), 0.013, PD, segs=10)       # loupe
    m.cyl((-0.05, -0.22, top + 0.026), (-0.05, -0.22, top + 0.028), 0.011, GL, segs=10)
    m.cyl((-0.15, -0.1, top + 0.03), (-0.15, -0.1, top + 0.036), 0.03, SS, segs=12)         # ring sizer ring
    for k in range(10):
        a = 2 * math.pi * k / 10
        cx, cy = -0.15 + 0.03 * math.cos(a), -0.1 + 0.03 * math.sin(a)
        m.cyl((cx, cy, top + 0.006), (cx, cy, top + 0.03), 0.009 - 0.0003 * k, SS, segs=6)
    m.box((-0.09, -0.12, top + 0.006), (0.0, -0.06, top + 0.016), LIN, bevel=0.002)          # folded cloth
    # ledger, open, read from the staff side (east), and a pen
    m.box((0.03, -0.56, top), (0.29, -0.18, top + 0.008), "Fabric_Felt", bevel=0.002)
    for y0, y1 in ((-0.55, -0.372), (-0.368, -0.19)):
        m.box((0.04, y0, top + 0.008), (0.28, y1, top + 0.018), LABEL, bevel=0.002)
        for r in range(9):
            x = 0.06 + r * 0.024
            m.box((x, y0 + 0.012, top + 0.018), (x + 0.0015, y1 - 0.012, top + 0.0182), INK)
    m.cyl((0.12, -0.33, top + 0.02), (0.22, -0.31, top + 0.02), 0.004, PD, segs=6)
    # cordless phone and its base
    m.box((0.14, -0.16, top), (0.27, -0.02, top + 0.03), PD, bevel=0.006)
    m.push(tr(0.205, -0.07, top + 0.03) @ rx(-30))
    m.box((-0.025, -0.08, 0), (0.025, 0.08, 0.022), PD, bevel=0.006)
    m.box((-0.018, 0.02, 0.022), (0.018, 0.06, 0.023), GL)
    m.pop()
    # watch-strap rack: a turned stand with a ring of straps hanging from a disc
    rx_, ry_ = -0.22, -0.85                                                                 # south end, by the till
    m.cyl((rx_, ry_, top), (rx_, ry_, top + 0.01), 0.055, WV, segs=14)
    m.cyl((rx_, ry_, top + 0.01), (rx_, ry_, top + 0.34), 0.008, BR, segs=8)
    m.cyl((rx_, ry_, top + 0.3), (rx_, ry_, top + 0.312), 0.07, BR, segs=16)
    straps = ("Fabric_Felt", "Wood_Veneer", PD, "Fabric_Velvet")
    for k in range(12):
        a = 2 * math.pi * k / 12
        cx, cy = rx_ + 0.062 * math.cos(a), ry_ + 0.062 * math.sin(a)
        if cx < -0.29:
            continue
        m.push(tr(cx, cy, top + 0.3) @ rz(math.degrees(a)))
        m.box((-0.002, -0.009, -0.17), (0.002, 0.009, 0.0), straps[k % 4])
        m.pop()
    # staff bays (level y -1.1..-0.55 and -0.55..0.0): shelves at 0.468
    sh = 0.468
    for i in range(6):                                                                      # flat gift bags
        m.box((-0.2, -1.05, sh + i * 0.006), (0.1, -0.7, sh + i * 0.006 + 0.005), CREAM if i % 2 else LABEL)
    m.box((0.12, -1.0, sh), (0.25, -0.72, sh + 0.2), CREAM)                                 # a bag stood up
    for xh in (0.15, 0.22):
        m.cyl((xh, -0.86, sh + 0.2), (xh, -0.86, sh + 0.25), 0.0025, PD, segs=4)
    m.cyl((0.15, -0.86, sh + 0.25), (0.22, -0.86, sh + 0.25), 0.0025, PD, segs=4)
    m.box((-0.2, -0.45, sh), (0.05, -0.1, sh + 0.03), "Fabric_Linen", bevel=0.004)          # tissue pack
    m.box((0.08, -0.4, sh), (0.25, -0.15, sh + 0.12), WV, bevel=0.002)                      # repair envelopes box
    for k in range(8):
        y = -0.385 + k * 0.028
        m.box((0.09, y, sh + 0.02), (0.24, y + 0.004, sh + 0.17 - 0.006 * (k % 3)), "Paper_Band")
    return m


def stool():
    m = geo.Model(PRE + "StepStool", kind="prop", role="Two-step kick stool: painted steel frame, rubber treads")
    for x in (-0.17, 0.17):
        m.bar((x, 0.14, 0), (x, 0.06, 0.24), 0.02, 0.02, SP, up=(1, 0, 0))
        m.bar((x, -0.14, 0), (x, -0.06, 0.12), 0.02, 0.02, SP, up=(1, 0, 0))
    m.box((-0.19, -0.16, 0.11), (0.19, 0.02, 0.13), PD, bevel=0.003)
    m.box((-0.19, -0.02, 0.22), (0.19, 0.16, 0.24), PD, bevel=0.003)
    return m


def bin_():
    m = geo.Model(PRE + "WasteBin", kind="prop", role="Brushed waste paper bin, open top with a paper liner")
    SH.lathe(m, [(0.0, 0.0), (0.11, 0.0), (0.13, 0.28), (0.125, 0.28), (0.105, 0.006), (0.0, 0.006)], BR, segs=16)
    return m


def clock():
    m = geo.Model(PRE + "WallClock", kind="prop", role="Wall clock: brass bezel, cream dial, painted batons and "
                  "hands; hangs on the wall (pivot on the wall at its centre, dial to -y)")
    m.push(rx(90))         # local z (the dial normal) -> -y
    m.cyl((0, 0, 0), (0, 0, 0.04), 0.17, BR, segs=32)
    m.cyl((0, 0, 0.04), (0, 0, 0.045), 0.155, CREAM, segs=32)
    m.cyl((0, 0, 0.045), (0, 0, 0.05), 0.168, BR, segs=32, caps=(True, True))
    for k in range(12):
        a = 2 * math.pi * k / 12
        c, s = math.cos(a), math.sin(a)
        w = 0.006 if k % 3 else 0.01
        m.push(Matrix.Translation((0.13 * c, 0.13 * s, 0.045)) @ rz(math.degrees(a)))
        m.box((-0.015, -w / 2, 0), (0.015, w / 2, 0.0008), INK)
        m.pop()
    m.push(tr(0, 0, 0.0458) @ rz(60))
    m.box((-0.004, -0.01, 0), (0.004, 0.08, 0.001), INK)
    m.pop()
    m.push(tr(0, 0, 0.0468) @ rz(-150))
    m.box((-0.003, -0.012, 0), (0.003, 0.12, 0.001), INK)
    m.pop()
    m.cyl((0, 0, 0.045), (0, 0, 0.049), 0.006, BR, segs=8)
    m.pop()
    m.printed_text = ["dial: twelve batons, no name"]
    return m


def mirror():
    m = geo.Model(PRE + "Mirror", kind="prop", role="Customer mirror: moulded veneer frame, silvered glass, hung on "
                  "the wall (pivot on the wall at its foot centre)")
    w, h = 0.55, 0.75
    m.box((-w / 2, -0.03, 0), (w / 2, 0.0, 0.05), WV, bevel=0.004)
    m.box((-w / 2, -0.03, h - 0.05), (w / 2, 0.0, h), WV, bevel=0.004)
    for x0, x1 in ((-w / 2, -w / 2 + 0.05), (w / 2 - 0.05, w / 2)):
        m.box((x0, -0.03, 0.05), (x1, 0.0, h - 0.05), WV, bevel=0.004)
    m.box((-w / 2 + 0.05, -0.016, 0.05), (w / 2 - 0.05, -0.006, h - 0.05), MIRROR)
    m.box((-w / 2 + 0.012, -0.034, 0.012), (w / 2 - 0.012, -0.03, 0.018), BR)
    return m


def certificate():
    """A moulded black frame round a cream mount set 1 mm back in its rebate (deeper, the rebate's side showed as a flickering sliver at a slant), the heading and the small print on the
    mount. Walk 2: the frame was a slab behind a mount laid 2 mm on its face, the print 0.2 mm on the mount; with the
    import's coplanar layers (the frame and print pulled forward at a slant, the paper less) the frame showed through
    the mount and the print sank under it. Now no face lies behind another: the frame is a ring, the mount sits in it,
    the print stands 1 mm proud of the mount. The frame's edges are square: a 2 mm chamfer on its sight edge caught the
    window light as a line under a pixel and flashed (sr_westrun, 370 flashes)."""
    m = geo.Model(PRE + "Certificate", kind="prop", role="Framed certificate: black frame, cream mount, printed "
                  "heading as geometry, small print as ink bars (pivot on the wall at its foot centre)")
    w, h, f = 0.3, 0.4, 0.022
    for a, b in (((-w / 2, 0.0), (w / 2, f)), ((-w / 2, h - f), (w / 2, h))):
        m.box((a[0], -0.02, a[1]), (b[0], 0.0, b[1]), PD, skip=("+y",))
    for x0, x1 in ((-w / 2, -w / 2 + f), (w / 2 - f, w / 2)):
        m.box((x0, -0.02, f), (x1, 0.0, h - f), PD, skip=("+y",))
    ym = -0.019                                                                             # the mount's face, 1 mm in
    m.box((-w / 2 + f, ym, f), (w / 2 - f, 0.0, h - f), LABEL, skip=("+y",))
    m.push(tr(0, ym, 0.30) @ rx(90))
    SH.label(m, "CERTIFICATE", 0.022, LABEL, INK, 0.22, 0.04, 0.001, width=0.2)
    m.pop()
    for k in range(6):
        z = 0.24 - k * 0.022
        m.box((-0.09, ym - 0.001, z), (0.09 - 0.02 * (k % 2), ym, z + 0.005), INK, skip=("+y",))
    m.cyl((0.07, ym, 0.08), (0.07, ym - 0.002, 0.08), 0.022, "Plastic_Red", segs=14, caps=(False, True))   # seal
    return m


def sign_hanging():
    m = geo.Model(PRE + "Sign_Hanging", kind="prop", role="Hanging sign over the sales counter on two chains: painted "
                  "board, gilt lettering both faces (pivot on the ceiling, centre)")
    w, h, t = 0.9, 0.2, 0.025
    z0 = -0.75
    m.box((-w / 2, -t / 2, z0 - h), (w / 2, t / 2, z0), "Timber_Painted_Dark", bevel=0.003)
    for sgn, ang in ((-1, 90), (1, -90)):
        m.push(tr(0, sgn * t / 2, z0 - h / 2) @ rz(0 if sgn < 0 else 180) @ rx(90))
        SH.label(m, "WATCH REPAIRS  -  VALUATIONS", 0.05, "Timber_Painted_Dark", GOLD, 0.82, 0.12, 0.001, width=0.8)
        m.pop()
    for x in (-0.38, 0.38):
        m.cyl((x, 0, z0), (x, 0, 0.0), 0.003, BR, segs=5)
        m.cyl((x, 0, 0.0), (x, 0, -0.01), 0.02, BR, segs=10)
    return m


def door_mat():
    m = geo.Model(PRE + "DoorMat", kind="prop", role="Coir door mat with a rubber edge, 6 mm (below every leaf's 10 mm "
                  "undercut)")
    m.box((-0.6, -0.4, 0), (0.6, 0.4, 0.003), PD, skip=("-z",))
    m.box((-0.58, -0.38, 0.003), (0.58, 0.38, 0.006), COIR, bevel=0.001)
    return m


def plant():
    m = geo.Model(PRE + "Plant", kind="prop", role="Potted plant: glazed pot, soil, a spray of strap leaves")
    SH.lathe(m, [(0.0, 0.0), (0.11, 0.0), (0.15, 0.28), (0.14, 0.28), (0.0, 0.27)], POT, segs=16)
    m.cyl((0, 0, 0.255), (0, 0, 0.27), 0.137, "Ceramic_Glazed", segs=16)
    import random
    rnd = random.Random(41)
    for k in range(22):
        a = 2 * math.pi * k / 22 + rnd.uniform(-0.15, 0.15)
        tilt = rnd.uniform(8, 20)          # from the vertical
        length = rnd.uniform(0.35, 0.6)
        base = Vector((0.03 * math.cos(a), 0.03 * math.sin(a), 0.27))
        m.push(Matrix.Translation(base) @ rz(math.degrees(a) - 90) @ rx(90 - tilt))
        pts = [(0.0, 0.0), (0.02, length * 0.3), (0.016, length * 0.8), (0.0, length)]
        for (w0, y0), (w1, y1) in zip(pts[:-1], pts[1:]):
            bend = 0.0
            m.box((-max(w0, w1, 0.004), y0, -0.002 + bend), (max(w0, w1, 0.004), y1, 0.002 + bend), LEAF)
        m.pop()
    return m


def radiator():
    m = geo.Model(PRE + "Radiator", kind="prop", role="Column radiator, 1.0 m, wall brackets and valves (pivot on the "
                  "wall at its foot centre)")
    n = 14
    for i in range(n):
        x = -0.48 + i * (0.96 / (n - 1))
        m.box((x - 0.022, -0.09, 0.12), (x + 0.022, -0.03, 0.72), "Paint_Wall_Old", bevel=0.008, seg=2)
    m.box((-0.5, -0.08, 0.68), (0.5, -0.04, 0.7), "Paint_Wall_Old")
    m.box((-0.5, -0.08, 0.14), (0.5, -0.04, 0.16), "Paint_Wall_Old")
    for x in (-0.35, 0.35):
        m.box((x - 0.02, -0.04, 0.6), (x + 0.02, 0.0, 0.64), "Paint_Wall_Old")
    for x in (-0.53, 0.53):
        m.cyl((x, -0.06, 0.15), (x, -0.06, 0.0), 0.011, BR, segs=8, caps=(True, False))
        m.cyl((x * 0.96, -0.06, 0.15), (x, -0.06, 0.15), 0.011, BR, segs=8)
    m.cyl((-0.53, -0.06, 0.2), (-0.53, -0.06, 0.24), 0.02, "Plastic_White", segs=10)
    return m


def heater():
    m = geo.Model(PRE + "OverDoorHeater", kind="prop", role="Over-door fan heater: painted casing, slot grille, "
                  "status lamp; hangs on the wall above the front door (pivot on the wall at its foot centre)")
    m.box((-0.45, -0.16, 0), (0.45, 0.0, 0.15), "Plastic_White", bevel=0.006, seg=2)
    for k in range(12):
        x = -0.38 + k * 0.069
        m.box((x - 0.022, -0.13, -0.002), (x + 0.022, -0.04, 0.0), PD)
    m.cyl((0.4, -0.16, 0.1), (0.4, -0.163, 0.1), 0.004, "Emit_Red", segs=8)
    return m


def brolly_stand():
    m = geo.Model(PRE + "BrollyStand", kind="prop", role="Brass umbrella stand with two furled brollies")
    SH.lathe(m, [(0.0, 0.0), (0.11, 0.0), (0.11, 0.5), (0.1, 0.5), (0.1, 0.01), (0.0, 0.01)], BR, segs=18)
    for k, (dx, dy, tilt, col) in enumerate(((-0.03, 0.02, 8, PD), (0.035, -0.02, -10, "Timber_Painted_Dark"))):
        m.push(tr(dx, dy, 0.01) @ rx(tilt))
        SH.lathe(m, [(0.0, 0.0), (0.004, 0.0), (0.035, 0.45), (0.012, 0.7), (0.004, 0.72), (0.0, 0.72)], col, segs=8)
        m.cyl((0, 0, 0.72), (0, 0, 0.8), 0.006, col, segs=6)
        pts = [Vector((0.03 * (1 - math.cos(math.pi * i / 6)), 0, 0.8 + 0.03 * math.sin(math.pi * i / 6))) for i in range(7)]
        for a, b in zip(pts[:-1], pts[1:]):
            m.cyl(a, b, 0.008, "Wood_Veneer", segs=6)
        m.pop()
    return m


def pendant():
    m = geo.Model(PRE + "Pendant", kind="prop", role="Pendant over the consultation desk: brass ceiling rose and rod, "
                  "opal glass dome; the dome's inner skin is the emitter (pivot on the ceiling)")
    m.cyl((0, 0, 0), (0, 0, -0.02), 0.05, BR, segs=16)
    m.cyl((0, 0, -0.02), (0, 0, -1.15), 0.006, BR, segs=8)
    m.cyl((0, 0, -1.15), (0, 0, -1.2), 0.03, BR, segs=12)
    SH.lathe(m, [(0.0, -1.4), (0.175, -1.4), (0.17, -1.38), (0.13, -1.28), (0.05, -1.2), (0.0, -1.2)],
             EMIT, segs=20)                                                                   # opal dome: the emitter
    return m


def o03_facing():
    m = geo.Model(PRE + "O03_BackFacing", kind="prop",
                  role="Panelled facing on the showroom face of Batch29's O03 display back (west of the showcase door): "
                       "three veneer panels on 4 mm reveals, dark skirting, brass dado rail, a gilt-lettered shop board; "
                       "authored in level orientation, pivot at (2.44, 0, 0.96), faces north (+y)")
    cols = [(-1.16, -0.38), (-0.38, 0.40), (0.40, 1.18)]
    for a, b in cols:
        m.box((a + 0.002, 0.0, 0.1), (b - 0.002, 0.012, 2.85), WV, bevel=0.0015, skip=("-y",))
    m.box((-1.16, 0.0, 0.0), (1.18, 0.015, 0.1), "Timber_Painted_Dark", skip=("-y", "-z"))
    m.box((-1.16, 0.012, 0.9), (1.18, 0.022, 0.92), BR, bevel=0.002)
    m.box((-0.78, 0.012, 2.0), (0.78, 0.034, 2.36), "Timber_Painted_Dark", bevel=0.004)
    m.box((-0.8, 0.012, 1.98), (0.8, 0.03, 2.0), BR)
    m.box((-0.8, 0.012, 2.36), (0.8, 0.03, 2.38), BR)
    m.push(tr(0, 0.034, 2.18) @ rz(180) @ rx(90))
    SH.label(m, "FINE JEWELLERY  &  WATCHES", 0.07, "Timber_Painted_Dark", GOLD, 1.5, 0.3, 0.001, width=1.4)
    m.pop()
    return m


def all_models():
    return [case_island(), case_wall(), case_wall_upper(), case_tall(), desk_consultation(), counter_sales(), o12_display(), o03_facing(),
            stock_bust(), stock_ring_tray(), stock_watch_tray(), stock_watch_pillow(), stock_earrings(), stock_ring_cones(), stock_bangles(),
            stock_pendants(), stock_ring_box(), stock_chain_pad(), stock_ticket(),
            till(), counter_set(), stool(), bin_(), clock(), mirror(), certificate(), sign_hanging(), door_mat(),
            plant(), radiator(), heater(), brolly_stand(), pendant()]
