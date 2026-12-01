"""Batch43 office models: the manager's pedestal desk (Batch03's desk, re-proportioned and re-skinned in walnut with
a leather inlay), what is on it, the desk lamp, the chairs, filing cabinets, bookcase, sideboard and drinks tray, club
armchair and side table, coat stand, rug, picture frames, wall clock, radiator, pendant, socket, waste bin.

Model frame: pivot on the floor at the plan centre, +y the front, +z up; seen from the front the viewer's right is -x.
"""

import math

from mathutils import Matrix, Vector

from common43 import (AS, CARD, CER, ERED, FF, INK, PAPER, PD, PEG, PM, PR, PW, S, SB, SP, SS, Frame, at, bar_handle,
                      bx, door, drawer, grid_cuts, knob)
from kit43 import (BOOK, BRASS, GLASS, GSHADE, LAMP, LEATHER, LEATHER_G, NYLON, RUG, WALNUT, WHITE, books, box_file,
                   cord, hsh, rig, socket_plate, wear_default)

DESK_W, DESK_D, DESK_H = 1.75, 0.80, 0.74
DESK_AT = (1.975, 1.61)          # level x, z of the desk's pivot (yaw 0: its front, the knee-hole, faces north)


def brass_pull(p, cx, cz, yf, w=0.10):
    """A swan-neck brass drop handle on two round back plates."""
    for s in (-1, 1):
        p.cyl((cx + s * w / 2, yf, cz), (cx + s * w / 2, yf + 0.004, cz), 0.011, BRASS, segs=10, core=False)
    S.sweep(p, [(cx - w / 2, yf + 0.004, cz), (cx - w / 2, yf + 0.02, cz - 0.012), (cx, yf + 0.026, cz - 0.03),
                (cx + w / 2, yf + 0.02, cz - 0.012), (cx + w / 2, yf + 0.004, cz)], S.circle(0.0035, 6), BRASS,
            core=False)


# ---------------------------------------------------------------- desk

def desk():
    W, D, H = DESK_W, DESK_D, DESK_H
    r = rig("Office_Desk", "Desk", "The manager's single pedestal desk (Office Desk Knee-hole, crouch hiding spot): "
            "1750 x 800 x 740 walnut veneer, green leather inlay, three-drawer pedestal on the west (the visitor's "
            "side), frieze drawer over the knee-hole, modesty panel on the window side, brass swan-neck pulls. "
            "Carcass and drawer code from Batch03 SM_Furn_Desk_Pedestal_A", kind="hero")
    xp0, xp1 = -W / 2, -W / 2 + 0.45                      # pedestal
    top = r.part("Top", note="30 mm walnut top with a moulded edge and a green leather inlay")
    with Frame(top):
        bx(top, (-W / 2, -D / 2, H - 0.03), (W / 2, D / 2, H - 0.008), WALNUT, bev=0.004, seg=2)
        bx(top, (-W / 2 + 0.006, -D / 2 + 0.006, H - 0.008), (W / 2 - 0.006, D / 2 - 0.006, H), WALNUT, bev=0.002)
        bx(top, (-W / 2 + 0.06, -D / 2 + 0.06, H - 0.002), (W / 2 - 0.06, D / 2 - 0.06, H + 0.0005), LEATHER_G, bev=0.0)
        S.lathe(top, [(0.026, H - 0.03), (0.032, H - 0.03), (0.032, H + 0.001), (0.026, H + 0.001)], BRASS, segs=12,
                at=at(0.45, -D / 2 + 0.07, 0.0), core=False)
    grid_cuts(top, xs=(-0.5, -0.1, 0.3, 0.6), ys=(0.2, 0.32))
    car = r.part("Carcass", note="pedestal carcass, plinth, end panel, modesty panel, frieze rail")
    with Frame(car):
        for x0, x1 in ((xp0, xp0 + 0.02), (xp1 - 0.02, xp1)):
            bx(car, (x0, -D / 2 + 0.01, 0.0), (x1, D / 2 - 0.02, H - 0.03), WALNUT, skip=("-z",))
        bx(car, (xp0 + 0.02, -D / 2 + 0.01, 0.0), (xp1 - 0.02, -D / 2 + 0.03, H - 0.03), WALNUT, bev=0.0, skip=("-z",))
        bx(car, (xp0 - 0.005, -D / 2 + 0.005, 0.0), (xp1 + 0.005, D / 2 - 0.015, 0.06), WALNUT, bev=0.003,
           skip=("-z",))
        bx(car, (W / 2 - 0.035, -D / 2 + 0.01, 0.0), (W / 2 - 0.01, D / 2 - 0.02, H - 0.03), WALNUT, bev=0.002,
           skip=("-z",))
        bx(car, (W / 2 - 0.04, -D / 2 + 0.005, 0.0), (W / 2 - 0.005, D / 2 - 0.015, 0.06), WALNUT, bev=0.003,
           skip=("-z",))
        bx(car, (xp1, -D / 2 + 0.02, 0.16), (W / 2 - 0.035, -D / 2 + 0.04, H - 0.03), WALNUT, bev=0.002)
        bx(car, (xp1, D / 2 - 0.04, H - 0.13), (W / 2 - 0.035, D / 2 - 0.02, H - 0.03), WALNUT, bev=0.0)
        for xx in (xp0 + 0.03, W / 2 - 0.04):      # panel mouldings on the visible ends (west, east)
            pass
        bx(car, (xp0 - 0.004, -0.25, 0.12), (xp0, 0.25, 0.60), WALNUT, bev=0.002, core=False)
        bx(car, (W / 2 - 0.01, -0.25, 0.12), (W / 2 - 0.006, 0.25, 0.60), WALNUT, bev=0.002, core=False)
    grid_cuts(car, zs=(0.1, 0.3), xs=(xp1 + 0.1,))
    yf = D / 2 - 0.02
    for name, z0, z1, travel in (("Drawer_File", 0.063, 0.39, 0.45), ("Drawer_Box", 0.393, 0.55, 0.40),
                                 ("Drawer_Pencil", 0.553, 0.705, 0.35)):
        zc = (z0 + z1) / 2
        drawer(r, name, None, xp0 + 0.022, xp1 - 0.022, z0, z1, yf, 0.6, WALNUT, travel,
               pull=lambda p, cx, cz, y, zc=zc: brass_pull(p, cx, zc + 0.02, y),
               note=f"pedestal drawer, {round((z1 - z0) * 1000)} mm front, lined with paper", lining=PAPER)
    fr = drawer(r, "Drawer_Frieze", None, xp1 + 0.05, W / 2 - 0.085, H - 0.125, H - 0.035, yf, 0.5, WALNUT, 0.3,
                pull=lambda p, cx, cz, y: brass_pull(p, cx, cz + 0.015, y), note="frieze drawer over the knee-hole")
    with Frame(fr):
        fr.cyl((-0.16, yf, H - 0.08), (-0.16, yf + 0.003, H - 0.08), 0.008, BRASS, segs=10, core=False)
        fr.box((-0.1615, yf + 0.003, H - 0.087), (-0.1585, yf + 0.0032, H - 0.073), PD, core=False)
    wear_default(r, [
        dict(box=((xp1, D / 2 - 0.05, H - 0.04), (W / 2, D / 2 + 0.01, H + 0.01)), soft=0.05, r=0.5, g=0.4, edge=0.4,
             parts={"Top"}),
        dict(box=((-0.2, 0.0, H - 0.003), (0.6, D / 2, H + 0.002)), soft=0.12, g=0.6, r=0.15, parts={"Top"}),
        dict(box=((-W / 2, -0.4, -0.01), (W / 2, 0.42, 0.07)), soft=0.04, r=0.55, edge=0.3),
    ])
    r.knee_hole = ((xp1, -D / 2 + 0.04, 0.0), (W / 2 - 0.035, D / 2, H - 0.13))
    return r


def desk_kit():
    """What is on the desk, authored in the desk's model frame (place it with the desk's transform)."""
    r = rig("Office_DeskKit", "DeskKit", "On the manager's desk: a monitor with its standby LED, keyboard, mouse, "
            "desk phone, two letter trays of paperwork, a blotter pad and pen, a pen pot, a framed family photo, a "
            "mug; the cables to the wall socket east of the desk. Clear of the cash box, the safe code note and the "
            "knee-hole (render only, no collision)")
    r.solid = False
    z = DESK_H + 0.0005
    k = r.part("Kit", note="monitor, keyboard, mouse, phone, trays, blotter, pen pot, photo, mug")
    with Frame(k):
        # monitor (screen faces +y, the manager), on a round foot
        mx, my = 0.15, -0.24
        S.lathe(k, S.chamfered_cyl(0.11, z, z + 0.012, 0.003), PD, segs=16, at=at(mx, my, 0.0))
        bx(k, (mx - 0.025, my - 0.03, z + 0.012), (mx + 0.025, my - 0.012, z + 0.27), PD, bev=0.003)
        bx(k, (mx - 0.25, my - 0.012, z + 0.10), (mx + 0.25, my + 0.006, z + 0.40), PD, bev=0.003)
        bx(k, (mx - 0.243, my + 0.006, z + 0.112), (mx + 0.243, my + 0.0068, z + 0.392), PM, bev=0.0)
        bx(k, (mx - 0.17, my - 0.05, z + 0.15), (mx + 0.17, my - 0.012, z + 0.35), PD, bev=0.01)
        # keyboard and mouse
        bx(k, (mx - 0.22, 0.13, z), (mx + 0.22, 0.27, z + 0.016), PD, bev=0.003)
        for i in range(5):
            yc = 0.15 + i * 0.022
            for a, b in ((mx - 0.205, mx + 0.07), (mx + 0.08, mx + 0.205)) if i else ((mx - 0.205, mx + 0.205),):
                bx(k, (a, yc - 0.008, z + 0.016), (b, yc + 0.008, z + 0.023), PM, bev=0.0015)
        S.lathe(k, [(0.0, 0.0), (0.028, 0.0), (0.030, 0.012), (0.022, 0.030), (0.0, 0.035)], PD, segs=12,
                at=Matrix.Translation((0.47, 0.20, z)) @ Matrix.Diagonal((1.0, 1.6, 1.0, 1.0)))
        # desk phone at the east end
        ph = Matrix.Translation((0.66, 0.12, z)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        S.plate(k, [(-0.09, 0.0), (0.09, 0.0), (0.09, 0.035), (-0.09, 0.075)], -0.10, 0.10, PD, chamfer=0.003, at=ph)
        bx(k, (0.57, 0.02, z + 0.058), (0.75, 0.065, z + 0.088), PD, bev=0.008)
        for i in range(4):
            for j in range(3):
                bx(k, (0.62 + j * 0.022, 0.115 + i * 0.016, z + 0.03 + i * 0.008), (0.636 + j * 0.022,
                   0.127 + i * 0.016, z + 0.04 + i * 0.008), PM, bev=0.001, core=False)
        cord(k, [(0.57, 0.04, z + 0.07), (0.55, 0.05, z + 0.03), (0.54, 0.09, z + 0.004), (0.56, 0.14, z + 0.004),
                 (0.58, 0.15, z + 0.02)], r=0.003)
        # letter trays (west, behind the cash box) with paperwork
        for zt in (z, z + 0.065):
            x0, x1, y0, y1 = -0.865, -0.645, -0.385, -0.06
            bx(k, (x0, y0, zt), (x1, y1, zt + 0.004), PM, bev=0.001)
            bx(k, (x0, y0, zt + 0.004), (x0 + 0.005, y1, zt + 0.06), PM, bev=0.001)
            bx(k, (x1 - 0.005, y0, zt + 0.004), (x1, y1, zt + 0.06), PM, bev=0.001)
            bx(k, (x0 + 0.005, y0, zt + 0.004), (x1 - 0.005, y0 + 0.005, zt + 0.06), PM, bev=0.001)
            bx(k, (x0 + 0.008, y0 + 0.01, zt + 0.004), (x1 - 0.008, y1 - 0.03, zt + 0.004 + (0.02 if zt == z else 0.01)),
               PAPER, bev=0.0005)
        # blotter pad with a sheet and a fountain pen, east of the keyboard
        bx(k, (0.33, -0.12, z), (0.62, -0.03, z + 0.006), LEATHER, bev=0.001)
        bx(k, (0.35, -0.11, z + 0.006), (0.56, -0.04, z + 0.0075), PAPER, bev=0.0)
        k.cyl((0.40, -0.06, z + 0.012), (0.53, -0.09, z + 0.012), 0.0055, PD, segs=8)
        # pen pot, framed photo, mug
        S.lathe(k, [(0.0, z), (0.035, z), (0.035, z + 0.10), (0.032, z + 0.10), (0.032, z + 0.006), (0.0, z + 0.006)],
                BRASS, segs=12, at=at(-0.27, -0.30, 0.0))
        for dx, dy, col in ((0.01, 0.006, SB), (-0.012, 0.004, PD), (0.0, -0.014, PR)):
            k.cyl((-0.27 + dx, -0.30 + dy, z + 0.01), (-0.27 + dx * 1.6, -0.30 + dy * 1.6, z + 0.145), 0.0045, col,
                  segs=6, core=False)
        fr = Matrix.Translation((-0.12, -0.33, z)) @ Matrix.Rotation(math.radians(-15), 4, "Z") @ \
            Matrix.Rotation(math.radians(-12), 4, "X")
        k.push(fr)
        bx(k, (-0.07, -0.006, 0.0), (0.07, 0.006, 0.18), BRASS, bev=0.002)
        bx(k, (-0.058, 0.006, 0.014), (0.058, 0.0068, 0.166), "Paper_Photo", bev=0.0)
        k.pop()
        S.lathe(k, [(0.0, z), (0.038, z), (0.041, z + 0.095), (0.036, z + 0.095), (0.034, z + 0.008),
                    (0.0, z + 0.008)], CER, segs=14, at=at(-0.20, 0.26, 0.0))
        S.sweep(k, [(-0.162, 0.26, z + 0.075), (-0.142, 0.26, z + 0.07), (-0.14, 0.26, z + 0.035),
                    (-0.162, 0.26, z + 0.025)], S.circle(0.005, 6), CER, core=False)
        # cables: monitor, lamp and phone through the grommet, down behind the modesty panel to the socket on the
        # east wall (model x 0.925 is the wall's face; socket at x 0.92, y 0.04, z 0.30)
        cord(k, [(mx, my - 0.03, z + 0.2), (mx + 0.1, my - 0.06, z + 0.05), (0.45, -0.33, z + 0.004)], r=0.0035)
        for dy, rr in ((0.0, 0.0035), (0.012, 0.003), (-0.012, 0.0025)):
            cord(k, [(0.45, -0.33 + dy, z - 0.035), (0.46, -0.33 + dy, 0.30), (0.62, -0.34 + dy, 0.03),
                     (0.85, -0.30 + dy, 0.012), (0.905, -0.1 + dy, 0.03), (0.912, 0.03 + dy, 0.27)], r=rr)
    led = r.part("Monitor_LED", note="the monitor's standby LED (Emit_Red, always on at night)",
                 emitter=dict(slot=ERED, state="standby", practical="Standby LED Monitor"))
    with Frame(led):
        led.box((0.15 + 0.2, -0.24 + 0.0068, z + 0.103), (0.15 + 0.208, -0.24 + 0.0085, z + 0.107), ERED, core=False)
    wear_default(r, [dict(box=((-0.07, 0.13, z), (0.37, 0.27, z + 0.03)), soft=0.02, g=0.6, r=0.2, parts={"Kit"})])
    return r


def desk_lamp():
    r = rig("Office_DeskLamp", "DeskLamp", "Banker's desk lamp: weighted brass base, stem and cradle, cased green "
            "glass shade (white inside), one warm bulb, brass pull chain, a fabric flex. Left on at night (Office: "
            "the warm light behind O05 and O06)")
    r.solid = False
    b = r.part("Body", note="base, stem, cradle, pull chain, flex")
    with Frame(b):
        S.lathe(b, [(0.0, 0.0), (0.09, 0.0), (0.092, 0.006), (0.085, 0.02), (0.05, 0.03), (0.016, 0.036),
                    (0.0, 0.036)], BRASS, segs=24, at=Matrix.Diagonal((1.0, 0.72, 1.0, 1.0)))
        b.cyl((0.0, 0.0, 0.03), (0.0, 0.0, 0.33), 0.008, BRASS, segs=10)
        S.sweep(b, [(-0.10, 0.0, 0.30), (-0.07, 0.0, 0.34), (0.0, 0.0, 0.35), (0.07, 0.0, 0.34), (0.10, 0.0, 0.30)],
                S.circle(0.004, 6), BRASS, core=False)
        for i in range(10):
            b.cyl((0.02, 0.09, 0.30 - i * 0.008), (0.02, 0.09, 0.295 - i * 0.008), 0.0022, BRASS, segs=5, core=False)
        S.lathe(b, [(0.0, 0.205), (0.006, 0.205), (0.006, 0.222), (0.0, 0.222)], BRASS, segs=8, at=at(0.02, 0.09, 0.0))
        cord(b, [(0.0, -0.06, 0.01), (0.0, -0.12, 0.004), (0.05, -0.2, 0.004)], r=0.0028, slot=PD)
    shade = r.part("Shade", note="cased green glass shade (outside Glass_Green_Shade)")
    yz = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    with Frame(shade):
        out = [(math.cos(math.pi * i / 10) * 0.075, math.sin(math.pi * i / 10) * 0.055 + 0.30) for i in range(11)]
        inn = [(x * 0.92, (y - 0.30) * 0.88 + 0.30) for x, y in reversed(out)]
        shade.push(Matrix.Translation((0.0, 0.035, 0.0)) @ yz)
        S.plate(shade, [(x, y) for x, y in out] + inn, -0.14, 0.14, GSHADE, chamfer=0.001)
        shade.pop()
    glow = r.part("Glow", note="bulb and the shade's white inner lining: Emit_Lamp_Warm, the lamp's only emitter",
                  emitter=dict(slot=LAMP, state="on", practical="Desk lamp (on at night)"))
    with Frame(glow):
        glow.push(Matrix.Translation((0.0, 0.035, 0.0)) @ yz)
        inn = [(math.cos(math.pi * i / 10) * 0.069, math.sin(math.pi * i / 10) * 0.048 + 0.30) for i in range(11)]
        S.plate(glow, inn + [(x * 0.97, (y - 0.30) * 0.94 + 0.30) for x, y in reversed(inn)], -0.135, 0.135, LAMP)
        glow.pop()
        S.lathe(glow, [(0.0, 0.0), (0.012, 0.0), (0.018, 0.03), (0.0, 0.04)], LAMP, segs=10,
                at=S.axis_frame(Vector((0.0, 0.035, 0.33)), Vector((-1.0, 0.035, 0.33))) @
                Matrix.Translation((0, 0, -0.05)))
    r.light = dict(local=(0.0, 0.035, 0.28), type="spot", angle=110, colour="#FFC98A", intensity_lm=450,
                   range=3.5, night=True, why="left on at night: the closing checklist says the manager's desk lamp "
                   "stays on (an occupied look from the street); it is the warm glow behind O05 and O06")
    return r


# ---------------------------------------------------------------- chairs

def _castor_star(p, r0=0.33, zc=0.05):
    for i in range(5):
        a = math.radians(90 + i * 72)
        e = (r0 * math.cos(a), r0 * math.sin(a))
        S.sweep(p, [(0.0, 0.0, zc + 0.04), (e[0] * 0.6, e[1] * 0.6, zc + 0.03), (e[0], e[1], zc)],
                S.rounded_rect(0.04, 0.03, 0.01, 1), PD, core=True)
        p.cyl((e[0], e[1], 0.045), (e[0], e[1], 0.005), 0.025, PD, segs=8, caps=(True, True))
    S.lathe(p, [(0.0, zc), (0.055, zc), (0.05, zc + 0.06), (0.03, zc + 0.08), (0.0, zc + 0.08)], PD, segs=12)


def chair_manager():
    r = rig("Office_Chair_Manager", "ChairMgr", "The manager's high-backed leather swivel chair, buttoned back, "
            "padded arms, five-star base on castors; seat 0.48 m", kind="prop")
    b = r.part("Chair", note="base, gas column, seat, back, arms")
    with Frame(b):
        _castor_star(b)
        b.cyl((0.0, 0.0, 0.13), (0.0, 0.0, 0.40), 0.025, SS, segs=12)
        bx(b, (-0.19, -0.18, 0.38), (0.19, 0.18, 0.42), PD, bev=0.005)
        bx(b, (-0.25, -0.24, 0.41), (0.25, 0.25, 0.49), LEATHER, bev=0.025, seg=3)
        back = Matrix.Translation((0.0, -0.22, 0.50)) @ Matrix.Rotation(math.radians(-10), 4, "X")
        b.push(back)
        bx(b, (-0.24, -0.06, 0.0), (0.24, 0.04, 0.68), LEATHER, bev=0.03, seg=3)
        for i in range(3):
            for j in range(3):
                b.cyl((-0.12 + j * 0.12, 0.04, 0.2 + i * 0.16), (-0.12 + j * 0.12, 0.046, 0.2 + i * 0.16), 0.008,
                      LEATHER, segs=6, core=False)
        b.pop()
        for s in (-1, 1):
            bx(b, (s * 0.27 - 0.03, -0.18, 0.62), (s * 0.27 + 0.03, 0.20, 0.66), LEATHER, bev=0.012, seg=2)
            bx(b, (s * 0.25 - 0.012, 0.05, 0.42), (s * 0.25 + 0.012, 0.12, 0.62), PD, bev=0.004)
            bx(b, (s * 0.25 - 0.012, -0.18, 0.42), (s * 0.25 + 0.012, -0.11, 0.62), PD, bev=0.004)
    wear_default(r, [dict(box=((-0.3, 0.15, 0.4), (0.3, 0.3, 0.5)), soft=0.05, r=0.5, g=0.6, edge=0.5),
                     dict(box=((-0.32, -0.1, 0.6), (0.32, 0.22, 0.67)), soft=0.05, g=0.7, r=0.3)])
    return r


def chair_visitor():
    r = rig("Office_Chair_Visitor", "ChairVis", "Visitor's chair: turned walnut frame, leather seat pad and back "
            "panel; seat 0.46 m", kind="prop")
    b = r.part("Chair", note="frame, seat, back")
    with Frame(b):
        for x in (-0.21, 0.21):
            for y in (-0.19, 0.2):
                top = 0.90 if y < 0 else 0.44
                b.cyl((x, y, 0.0), (x, y, top), 0.018, WALNUT, segs=8, caps=(False, True))
            b.cyl((x, -0.19, 0.15), (x, 0.2, 0.15), 0.01, WALNUT, segs=6)
        b.cyl((-0.21, 0.2, 0.18), (0.21, 0.2, 0.18), 0.01, WALNUT, segs=6)
        bx(b, (-0.23, -0.21, 0.40), (0.23, 0.22, 0.44), WALNUT, bev=0.004)
        bx(b, (-0.22, -0.2, 0.44), (0.22, 0.21, 0.47), LEATHER, bev=0.012, seg=2)
        bx(b, (-0.21, -0.215, 0.58), (0.21, -0.17, 0.86), LEATHER, bev=0.012, seg=2)
        bx(b, (-0.23, -0.21, 0.86), (0.23, -0.17, 0.90), WALNUT, bev=0.004)
    wear_default(r, [dict(box=((-0.23, 0.1, 0.43), (0.23, 0.23, 0.48)), soft=0.04, r=0.5, g=0.5, edge=0.5)])
    return r


def armchair():
    r = rig("Office_Armchair", "Armchair", "A worn leather club armchair in the former lock-up's half of the office "
            "(where visitors wait), rolled arms, loose seat cushion, bun feet", kind="prop")
    b = r.part("Chair", note="body, arms, back, cushion, feet")
    with Frame(b):
        for x in (-0.33, 0.33):
            for y in (-0.33, 0.33):
                S.lathe(b, S.chamfered_cyl(0.028, 0.0, 0.06, 0.008), WALNUT, segs=8, at=at(x, y, 0.0))
        bx(b, (-0.40, -0.40, 0.06), (0.40, 0.40, 0.34), LEATHER, bev=0.03, seg=3)
        bx(b, (-0.40, -0.40, 0.34), (0.40, -0.22, 0.80), LEATHER, bev=0.05, seg=3)
        for s in (-1, 1):
            bx(b, (s * 0.40 - (0.14 if s > 0 else 0.0), -0.40, 0.34), (s * 0.40 + (0.14 if s < 0 else 0.0), 0.40, 0.58),
               LEATHER, bev=0.04, seg=3)
            b.cyl((s * 0.33, 0.40, 0.58), (s * 0.33, -0.36, 0.58), 0.075, LEATHER, segs=12)
        bx(b, (-0.26, -0.22, 0.34), (0.26, 0.38, 0.44), LEATHER, bev=0.04, seg=3)
    wear_default(r, [dict(box=((-0.42, 0.2, 0.3), (0.42, 0.45, 0.66)), soft=0.08, r=0.6, g=0.6, edge=0.4),
                     dict(box=((-0.27, 0.0, 0.42), (0.27, 0.4, 0.46)), soft=0.06, r=0.5, g=0.4)])
    return r


# ---------------------------------------------------------------- storage

def filing_cabinet():
    W, D, H = 0.47, 0.62, 1.32
    r = rig("Office_FilingCabinet", "Filing", "Four-drawer steel filing cabinet, putty grey enamel, label holders and "
            "cup pulls, a lock in the top drawer; box files and a desk fan on top", kind="prop")
    b = r.part("Body", note="carcass and plinth")
    with Frame(b):
        bx(b, (-W / 2, -D / 2, 0.0), (W / 2, D / 2 - 0.02, H), PEG, bev=0.003, skip=("-z",))
        bx(b, (-W / 2 + 0.01, D / 2 - 0.03, 0.0), (W / 2 - 0.01, D / 2 - 0.01, 0.05), PD, bev=0.001, skip=("-z",))
    zz = [0.055 + i * 0.315 for i in range(5)]
    for i in range(4):
        z0, z1 = zz[i] + 0.002, zz[i + 1] - 0.002

        def pull(p, cx, cz, yf, z1=z1):
            bx(p, (cx - 0.06, yf, z1 - 0.07), (cx + 0.06, yf + 0.018, z1 - 0.05), SS, bev=0.003, core=False)
            bx(p, (cx - 0.04, yf, z1 - 0.04), (cx + 0.04, yf + 0.003, z1 - 0.012), SS, bev=0.0005, core=False)
            p.box((cx - 0.036, yf + 0.003, z1 - 0.037), (cx + 0.036, yf + 0.0034, z1 - 0.015), PAPER, core=False)
        drawer(r, f"Drawer_{i + 1}", None, -W / 2 + 0.006, W / 2 - 0.006, z0, z1, D / 2, 0.55, PEG, 0.45, pull=pull,
               note="suspension file drawer", box_slot=PEG, lining=PAPER)
    d = r.part("Dressing", note="box files and a desk fan on top")
    with Frame(d):
        box_file(d, -0.20, -0.18, H, 0.075, 0.28, 0.33, SB)
        box_file(d, -0.12, -0.18, H, 0.075, 0.28, 0.33, "Plastic_Red")
        S.lathe(d, S.chamfered_cyl(0.07, H, H + 0.03, 0.006), PW, segs=14, at=at(0.12, 0.05, 0.0))
        d.cyl((0.12, 0.05, H + 0.03), (0.12, 0.05, H + 0.22), 0.012, PW, segs=8)
        S.lathe(d, [(0.0, 0.0), (0.12, 0.0), (0.12, 0.06), (0.0, 0.06)], PW, segs=18,
                at=S.axis_frame(Vector((0.12, 0.02, H + 0.27)), Vector((0.12, 1.0, H + 0.27))))
    wear_default(r, [dict(box=((-0.25, 0.27, 0.0), (0.25, 0.33, 0.1)), soft=0.04, r=0.6, edge=0.4),
                     dict(box=((-0.25, 0.28, 0.9), (0.25, 0.34, 1.32)), soft=0.05, r=0.3, g=0.6)], dust_top=H - 0.005,
                 dust=0.5)
    return r


def bookcase():
    W, D, H = 1.8, 0.35, 2.0
    r = rig("Office_Bookcase", "Bookcase", "Walnut bookcase, three bays, five shelves: trade catalogues, ledgers, box "
            "files, binders of insurance and valuation papers, a carriage clock and two framed snapshots", kind="hero")
    c = r.part("Case", note="carcass, shelves, plinth, cornice")
    bays = [(-W / 2 + 0.02, -0.29), (-0.27, 0.27), (0.29, W / 2 - 0.02)]
    shelves = [0.08, 0.46, 0.80, 1.12, 1.44, 1.74, H - 0.06]
    with Frame(c):
        for x0, x1 in ((-W / 2, -W / 2 + 0.02), (-0.29, -0.27), (0.27, 0.29), (W / 2 - 0.02, W / 2)):
            bx(c, (x0, -D / 2, 0.0), (x1, D / 2 - 0.01, H - 0.04), WALNUT, bev=0.0015, skip=("-z",))
        bx(c, (-W / 2, -D / 2, 0.0), (W / 2, -D / 2 + 0.008, H - 0.04), WALNUT, bev=0.0, skip=("-z",))
        bx(c, (-W / 2 + 0.003, -D / 2 + 0.005, 0.0), (W / 2 - 0.003, D / 2 - 0.006, 0.08), WALNUT, bev=0.002,
           skip=("-z",))
        bx(c, (-W / 2 - 0.02, -D / 2, H - 0.04), (W / 2 + 0.02, D / 2 + 0.015, H), WALNUT, bev=0.004, seg=2)
        for z in shelves[1:-1]:
            bx(c, (-W / 2 + 0.02, -D / 2 + 0.008, z - 0.022), (W / 2 - 0.02, D / 2 - 0.012, z), WALNUT, bev=0.0015)
    grid_cuts(c, zs=(0.5, 1.0, 1.5))
    k = r.part("Contents", note="books, catalogues, box files, binders, ornaments")
    spines = [BOOK, "Sign_Blue", "Plastic_Red", BOOK, "Cardboard", "Paper_Label", LEATHER, "Fabric_Felt"]
    yb = -D / 2 + 0.01
    seed = 1
    with Frame(k):
        for bi, (x0, x1) in enumerate(bays):
            for si in range(len(shelves) - 1):
                z0 = shelves[si]
                hmax = shelves[si + 1] - z0 - 0.06
                seed += 17
                kind = (bi * 5 + si) % 6
                if kind == 0:          # box files
                    x = x0 + 0.01
                    for j in range(5):
                        box_file(k, x, yb, z0, 0.075, 0.28, min(0.33, hmax), spines[(j + bi) % 3 + 1])
                        x += 0.078
                    books(k, x + 0.01, x1 - 0.01, yb, 0.22, z0, min(0.24, hmax), seed, spines)
                elif kind == 3:        # catalogues lying flat, a carriage clock
                    for j in range(6):
                        bx(k, (x0 + 0.02, yb + 0.01, z0 + j * 0.012), (x0 + 0.30, yb + 0.23 + 0.01 * (j % 2),
                           z0 + (j + 1) * 0.012 - 0.001), spines[j % len(spines)], bev=0.001, core=False)
                    cx = (x0 + x1) / 2 + 0.12
                    bx(k, (cx - 0.05, yb + 0.06, z0), (cx + 0.05, yb + 0.13, z0 + 0.12), BRASS, bev=0.004, core=False)
                    k.cyl((cx, yb + 0.13, z0 + 0.075), (cx, yb + 0.1315, z0 + 0.075), 0.035, PW, segs=14, core=False)
                    k.cyl((cx, yb + 0.1, z0 + 0.12), (cx, yb + 0.1, z0 + 0.15), 0.006, BRASS, segs=6, core=False)
                elif kind == 5:        # framed snapshot and binders
                    books(k, x0 + 0.01, x0 + 0.32, yb, 0.27, z0, min(0.30, hmax), seed, ["Sign_Blue", "Paper_Label"],
                          lean_end=False)
                    fr = Matrix.Translation(((x0 + x1) / 2 + 0.12, yb + 0.12, z0)) @ Matrix.Rotation(math.radians(-8), 4, "X")
                    k.push(fr)
                    bx(k, (-0.065, -0.006, 0.0), (0.065, 0.006, 0.17), WALNUT, bev=0.002, core=False)
                    bx(k, (-0.052, 0.006, 0.014), (0.052, 0.0068, 0.156), "Paper_Photo", bev=0.0, core=False)
                    k.pop()
                else:
                    end = x1 - 0.01 - (0.12 if kind == 2 else 0.0)
                    books(k, x0 + 0.01, end, yb, 0.24, z0, min(0.30, hmax), seed, spines)
    wear_default(r, [], dust_top=H - 0.002, dust=0.6)
    return r


def sideboard():
    W, D, H = 1.2, 0.45, 0.68
    r = rig("Office_Sideboard", "Sideboard", "Low walnut sideboard under the south window of the former lock-up "
            "(O13): two drawers over two doors; on it a brass drinks tray with a decanter, two tumblers, a bottle and "
            "a soda siphon, and a pile of trade magazines", kind="prop")
    b = r.part("Body", note="carcass and plinth")
    with Frame(b):
        bx(b, (-W / 2, -D / 2, 0.06), (W / 2, D / 2 - 0.02, H - 0.025), WALNUT, bev=0.002)
        bx(b, (-W / 2 - 0.01, -D / 2, H - 0.025), (W / 2 + 0.01, D / 2 + 0.01, H), WALNUT, bev=0.004, seg=2)
        for x in (-W / 2 + 0.04, W / 2 - 0.04):
            for y in (-D / 2 + 0.04, D / 2 - 0.06):
                S.lathe(b, [(0.0, 0.0), (0.018, 0.0), (0.024, 0.04), (0.02, 0.06), (0.0, 0.06)], WALNUT, segs=8,
                        at=at(x, y, 0.0))
    for name, x0, x1 in (("Drawer_L", 0.003, W / 2 - 0.01), ("Drawer_R", -W / 2 + 0.01, -0.003)):
        drawer(r, name, None, x0, x1, H - 0.16, H - 0.03, D / 2, 0.38, WALNUT, 0.3,
               pull=lambda p, cx, cz, yf: brass_pull(p, cx, cz + 0.012, yf, w=0.08))
    for name, hx in (("Door_L", W / 2 - 0.01), ("Door_R", -W / 2 + 0.01)):
        p, (xa, xb), deg = door(r, name, hx, D / 2 - 0.02, 0.065, W / 2 - 0.013, max_deg=100.0)
        with Frame(p):
            bx(p, (xa, D / 2 - 0.02, 0.065), (xb, D / 2, H - 0.165), WALNUT, bev=0.002)
            bx(p, (xa + 0.04, D / 2, 0.11), (xb - 0.04, D / 2 + 0.004, H - 0.21), WALNUT, bev=0.002, core=False)
            fx = xa + 0.03 if hx > 0 else xb - 0.03
            knob(p, fx, 0.33, D / 2, d=0.022, h=0.02, slot=BRASS)
    t = r.part("Tray", note="drinks tray and magazines")
    z = H
    with Frame(t):
        tx, ty = 0.22, 0.0
        bx(t, (tx - 0.22, ty - 0.15, z), (tx + 0.22, ty + 0.15, z + 0.004), BRASS, bev=0.001)
        for (a, b2, c, d2) in ((-0.22, 0.22, -0.15, -0.145), (-0.22, 0.22, 0.145, 0.15), (-0.22, -0.215, -0.15, 0.15),
                               (0.215, 0.22, -0.15, 0.15)):
            bx(t, (tx + a, ty + c, z + 0.004), (tx + b2, ty + d2, z + 0.03), BRASS, bev=0.0005)
        z2 = z + 0.004
        S.lathe(t, [(0.0, z2), (0.06, z2), (0.065, z2 + 0.05), (0.06, z2 + 0.14), (0.02, z2 + 0.19), (0.018, z2 + 0.22),
                    (0.03, z2 + 0.235), (0.03, z2 + 0.28), (0.0, z2 + 0.29)], GLASS, segs=16, at=at(tx - 0.1, ty, 0.0))
        for dx, dy in ((0.03, 0.07), (0.1, -0.05)):
            S.lathe(t, [(0.0, z2), (0.036, z2), (0.04, z2 + 0.09), (0.036, z2 + 0.09), (0.032, z2 + 0.012), (0.0, z2 + 0.012)],
                    GLASS, segs=14, at=at(tx + dx, ty + dy, 0.0))
        S.lathe(t, [(0.0, z2), (0.04, z2), (0.04, z2 + 0.2), (0.015, z2 + 0.25), (0.014, z2 + 0.3), (0.0, z2 + 0.3)],
                PD, segs=12, at=at(tx + 0.15, ty + 0.08, 0.0))
        for j in range(5):
            bx(t, (-0.48, -0.15, z + j * 0.006), (-0.20, 0.08 + 0.01 * (j % 2), z + (j + 1) * 0.006 - 0.0005),
               ["Paper_Label", "Sign_Blue", BOOK][j % 3], bev=0.0, core=False)
    wear_default(r, [], dust_top=H - 0.002, dust=0.3)
    return r


def side_table():
    r = rig("Office_SideTable", "SideTable", "Round walnut wine table by the armchair, a magazine and an ashtray used "
            "as a paperclip dish", kind="prop")
    b = r.part("Table")
    with Frame(b):
        S.lathe(b, S.chamfered_cyl(0.22, 0.52, 0.545, 0.006), WALNUT, segs=20)
        S.lathe(b, [(0.0, 0.03), (0.03, 0.03), (0.02, 0.15), (0.028, 0.3), (0.016, 0.45), (0.022, 0.52), (0.0, 0.52)],
                WALNUT, segs=10)
        for i in range(3):
            a = math.radians(90 + 120 * i)
            S.sweep(b, [(0.0, 0.0, 0.06), (0.1 * math.cos(a), 0.1 * math.sin(a), 0.04),
                        (0.18 * math.cos(a), 0.18 * math.sin(a), 0.0)], S.rounded_rect(0.03, 0.025, 0.008, 1),
                    WALNUT, core=True)
        bx(b, (-0.12, -0.08, 0.545), (0.09, 0.07, 0.55), "Sign_Blue", bev=0.0, core=False)
        S.lathe(b, [(0.0, 0.545), (0.05, 0.545), (0.055, 0.565), (0.045, 0.565), (0.04, 0.552), (0.0, 0.552)], GLASS,
                segs=14, at=at(0.1, 0.1, 0.0))
    return r


def coat_stand():
    r = rig("Office_CoatStand", "CoatStand", "Bentwood coat stand by the office door: four splayed feet, a drip ring, "
            "brass-tipped hooks; the manager's raincoat and a scarf on it", kind="prop")
    b = r.part("Stand")
    with Frame(b):
        b.cyl((0.0, 0.0, 0.05), (0.0, 0.0, 1.80), 0.022, WALNUT, segs=10)
        S.lathe(b, [(0.0, 1.80), (0.03, 1.80), (0.03, 1.83), (0.0, 1.86)], WALNUT, segs=10)
        for i in range(4):
            a = math.radians(45 + 90 * i)
            c, s = math.cos(a), math.sin(a)
            S.sweep(b, [(0.0, 0.0, 0.35), (0.10 * c, 0.10 * s, 0.12), (0.20 * c, 0.20 * s, 0.01)],
                    S.circle(0.016, 6), WALNUT, core=True)
            S.sweep(b, [(0.0, 0.0, 1.66), (0.10 * c, 0.10 * s, 1.70), (0.14 * c, 0.14 * s, 1.66)], S.circle(0.012, 6),
                    WALNUT, core=True)
            b.cyl((0.14 * c, 0.14 * s, 1.66), (0.14 * c, 0.14 * s, 1.63), 0.009, BRASS, segs=6, core=False)
        S.lathe(b, [(0.12, 0.55), (0.135, 0.55), (0.135, 0.57), (0.12, 0.57)], WALNUT, segs=16)
        # raincoat hanging from the south-west hook (+-x, -y), scarf on the north-east hook
        c, s = math.cos(math.radians(225)), math.sin(math.radians(225))
        hx, hy = 0.14 * c, 0.14 * s
        coat = [(hx, hy, 1.64), (hx * 1.6, hy * 1.6, 1.52), (hx * 1.9, hy * 1.9, 1.2), (hx * 2.0, hy * 2.0, 0.85)]
        secs = [S.rounded_rect(0.08, 0.05, 0.02, 2), S.rounded_rect(0.36, 0.14, 0.05, 2),
                S.rounded_rect(0.42, 0.16, 0.06, 2), S.rounded_rect(0.46, 0.15, 0.06, 2)]
        S.sweep(b, coat, secs, "Book_Cloth", up=(-s, c, 0.0), core=False)
        c2, s2 = math.cos(math.radians(45)), math.sin(math.radians(45))
        S.sweep(b, [(0.14 * c2, 0.14 * s2, 1.65), (0.2 * c2, 0.2 * s2, 1.45), (0.22 * c2, 0.22 * s2, 1.2)],
                S.rounded_rect(0.12, 0.012, 0.005, 1), "Fabric_Rug", up=(-s2, c2, 0.0), core=False)
    return r


def rug():
    W, D = 2.4, 1.7
    r = rig("Office_Rug", "Rug", "Wool rug, madder red field with a navy border and fringes, under the desk and the "
            "manager's chair (10 mm, no collision)")
    r.solid = False
    r.floor_item = True
    b = r.part("Rug")
    with Frame(b):
        bx(b, (-W / 2, -D / 2, 0.0), (W / 2, D / 2, 0.008), "Fabric_Felt", bev=0.002, skip=("-z",))
        bx(b, (-W / 2 + 0.12, -D / 2 + 0.12, 0.008), (W / 2 - 0.12, D / 2 - 0.12, 0.0095), RUG, bev=0.0)
        S.plate(b, [(-0.42, 0.0), (0.0, -0.3), (0.42, 0.0), (0.0, 0.3)], 0.0095, 0.0105, "Fabric_Felt")
        S.plate(b, [(-0.3, 0.0), (0.0, -0.2), (0.3, 0.0), (0.0, 0.2)], 0.0105, 0.0112, RUG)
        for s in (-1, 1):
            xa, xb = (W / 2, W / 2 + 0.05) if s > 0 else (-W / 2 - 0.05, -W / 2)
            for i in range(30):
                y = -D / 2 + 0.04 + i * (D - 0.08) / 29
                bx(b, (xa, y - 0.004, 0.0), (xb, y + 0.004, 0.003), PAPER, bev=0.0, core=False)
    wear_default(r, [dict(box=((-0.5, 0.1, 0.0), (0.7, 0.9, 0.02)), soft=0.3, r=0.5)])
    return r


# ---------------------------------------------------------------- walls

def picture(name, w, h, quad, role, depth=0.022):
    r = rig(name, name.split("_")[-1], role)
    r.solid = False
    b = r.part("Frame", note="moulded frame, mount, the print on Paper_Photo (atlas quarter %d)" % quad)
    with Frame(b):
        bx(b, (-w / 2, 0.0, -h / 2), (w / 2, depth, h / 2), WALNUT if quad != 2 else BRASS, bev=0.004, seg=2)
        bx(b, (-w / 2 + 0.025, depth, -h / 2 + 0.025), (w / 2 - 0.025, depth + 0.001, h / 2 - 0.025), PAPER, bev=0.0)
    pr = r.part("Print", note="the photograph or certificate (texture atlas quarter)")
    with Frame(pr):
        m = 0.05
        bx(pr, (-w / 2 + m, depth + 0.001, -h / 2 + m), (w / 2 - m, depth + 0.0018, h / 2 - m), "Paper_Photo", bev=0.0)
    r.card = ("Print", quad, "y")
    return r


def wall_clock():
    r = rig("Office_WallClock", "Clock", "Round wall clock, walnut rim, white dial, black hands at ten past nine")
    r.solid = False
    b = r.part("Clock")
    fr = S.axis_frame(Vector((0, 0, 0)), Vector((0, 1, 0)))
    with Frame(b):
        S.lathe(b, [(0.0, 0.0), (0.16, 0.0), (0.165, 0.02), (0.15, 0.045), (0.14, 0.045), (0.14, 0.03), (0.0, 0.03)],
                WALNUT, segs=28, at=fr)
        S.lathe(b, [(0.0, 0.0), (0.139, 0.0), (0.139, 0.031), (0.0, 0.031)], PW, segs=28, at=fr)
        for i in range(12):
            a = math.radians(i * 30)
            c, s = math.sin(a), math.cos(a)
            l = 0.018 if i % 3 == 0 else 0.01
            b.bar((c * 0.125, 0.0315, s * 0.125), (c * (0.125 - l), 0.0315, s * (0.125 - l)), 0.004, 0.0008, PD,
                  up=(0, 1, 0), core=False)
        for ang, l, w in ((-90 + 2.5, 0.085, 0.006), (60, 0.115, 0.004)):
            a = math.radians(ang)
            b.bar((0, 0.033, 0), (math.sin(a) * l, 0.033, math.cos(a) * l), w, 0.001, PD, up=(0, 1, 0), core=False)
        b.cyl((0, 0.031, 0), (0, 0.036, 0), 0.006, PD, segs=8, core=False)
    return r


def radiator(L=0.8, Hh=0.6):
    r = rig("Radiator", "Radiator", "Double convector steel panel radiator, %d x %d mm, old white gloss, thermostatic "
            "valve and lockshield, wall brackets; pivot on the floor at the wall face" % (L * 1000, Hh * 1000))
    b = r.part("Radiator")
    z0 = 0.15
    with Frame(b):
        for y0 in (0.035, 0.075):
            bx(b, (-L / 2, y0, z0), (L / 2, y0 + 0.022, z0 + Hh), WHITE, bev=0.004)
            for i in range(int(L / 0.033)):
                x = -L / 2 + 0.017 + i * 0.033
                bx(b, (x - 0.004, y0 + 0.022, z0 + 0.03), (x + 0.004, y0 + 0.024, z0 + Hh - 0.03), WHITE, bev=0.0,
                   core=False)
        bx(b, (-L / 2 + 0.01, 0.035, z0 + Hh - 0.002), (L / 2 - 0.01, 0.097, z0 + Hh + 0.004), WHITE, bev=0.001)
        for x in (-L / 2 + 0.1, L / 2 - 0.1):
            bx(b, (x - 0.02, 0.0, z0 + Hh - 0.12), (x + 0.02, 0.035, z0 + Hh - 0.08), WHITE, bev=0.002)
        for s, slot in ((-1, PW), (1, WHITE)):
            x = s * (L / 2 + 0.03)
            b.cyl((s * L / 2, 0.06, z0 + 0.04), (x, 0.06, z0 + 0.04), 0.011, BRASS, segs=8)
            b.cyl((x, 0.06, z0 + 0.04), (x, 0.06, 0.0), 0.009, "Aluminium_Cast", segs=8, caps=(True, False))
            S.lathe(b, [(0.0, z0 + 0.045), (0.022, z0 + 0.045), (0.024, z0 + 0.1 if s < 0 else z0 + 0.07),
                        (0.0, z0 + 0.105 if s < 0 else z0 + 0.075)], slot, segs=12, at=at(x, 0.06, 0.0))
    wear_default(r, [dict(box=((-L / 2, 0.0, 0.1), (L / 2, 0.1, 0.25)), soft=0.06, r=0.4, edge=0.6)],
                 dust_top=z0 + Hh - 0.01, dust=0.5)
    r.solid = False
    return r


def pendant():
    r = rig("Pendant", "Pendant", "Ceiling pendant: white ceiling rose, braided flex 0.45 m, brass gallery, opal "
            "glass dome shade; the glass is the emitter. Pivot on the ceiling (model z 0 is the ceiling, the "
            "fitting hangs down to z -0.66)")
    r.solid = False
    b = r.part("Fitting", note="rose, flex, gallery")
    with Frame(b):
        S.lathe(b, [(0.0, 0.0), (0.06, 0.0), (0.058, -0.02), (0.03, -0.03), (0.0, -0.03)], PW, segs=16)
        b.cyl((0.0, 0.0, -0.03), (0.0, 0.0, -0.48), 0.0035, PD, segs=6)
        S.lathe(b, [(0.0, -0.48), (0.018, -0.48), (0.022, -0.53), (0.05, -0.55), (0.05, -0.56), (0.0, -0.56)], BRASS,
                segs=14)
    g = r.part("Glass", note="opal dome: Emit_Lamp_Warm", emitter=dict(slot=LAMP, state="on", practical="Mains (day)"))
    with Frame(g):
        prof = [(0.0, -0.56), (0.05, -0.56)] + [(0.05 + 0.13 * math.sin(math.pi / 2 * i / 6),
                                                -0.56 - 0.10 * (1 - math.cos(math.pi / 2 * i / 6))) for i in range(1, 7)]
        prof += [(0.175, -0.665), (0.0, -0.62)]
        S.lathe(g, prof, LAMP, segs=20)
    r.light = dict(local=(0.0, 0.0, -0.62), type="point", colour="#FFD7A8", intensity_lm=800, range=5.0,
                   night=False, why="room light, switched off at closing")
    return r


def socket():
    r = rig("Socket_Double", "Socket", "White double switched socket outlet on the wall (pivot: wall face, plate centre)",
            lods=False)
    r.solid = False
    b = r.part("Socket")
    with Frame(b):
        socket_plate(b, 0.0, 0.0, 0.0)
    return r


def waste_bin(name="Office_WasteBin", slot=SP):
    r = rig(name, name.split("_")[0] + "Bin", "Open steel waste-paper basket with crumpled paper and an envelope inside", lods=False)
    r.solid = False
    b = r.part("Bin")
    with Frame(b):
        S.lathe(b, [(0.0, 0.0), (0.11, 0.0), (0.14, 0.30), (0.145, 0.305), (0.137, 0.305), (0.107, 0.008),
                    (0.0, 0.008)], slot, segs=18)
        for i, (x, y, z) in enumerate(((0.02, 0.01, 0.06), (-0.04, 0.03, 0.09), (0.03, -0.04, 0.13), (-0.01, -0.02, 0.17))):
            S.lathe(b, [(0.0, -0.035), (0.03, -0.03), (0.04, 0.0), (0.03, 0.03), (0.0, 0.037)], PAPER, segs=7,
                    phase=i, at=Matrix.Translation((x, y, z)) @ Matrix.Rotation(i * 0.9, 4, "X"))
        b.push(Matrix.Translation((0.0, 0.03, 0.16)) @ Matrix.Rotation(math.radians(70), 4, "X"))
        bx(b, (-0.11, -0.055, 0.0), (0.11, 0.055, 0.002), PAPER, bev=0.0)
        b.pop()
    return r


def plant():
    r = rig("Office_Plant", "Plant", "A rubber plant in a glazed pot on a saucer in the former lock-up's corner: "
            "thick stems, broad leaves as bent plates")
    b = r.part("Plant")
    with Frame(b):
        S.lathe(b, [(0.0, 0.0), (0.17, 0.0), (0.18, 0.012), (0.17, 0.016), (0.0, 0.016)], "Clay_Pot", segs=16)
        S.lathe(b, [(0.0, 0.016), (0.12, 0.016), (0.16, 0.33), (0.172, 0.34), (0.162, 0.345), (0.15, 0.31),
                    (0.0, 0.31)], "Sign_Blue", segs=18)
        for i in range(5):
            a = i * 2.4
            top = (0.12 * math.cos(a), 0.12 * math.sin(a), 0.9 + 0.35 * hsh(i, 1))
            cord(b, [(0.02 * math.cos(a), 0.02 * math.sin(a), 0.3), (top[0] * 0.5, top[1] * 0.5, top[2] * 0.6), top],
                 r=0.008, slot="Bark")
            for j in range(4):
                h = 0.45 + j * (top[2] - 0.45) / 4
                ang = a + j * 1.7
                c, s = math.cos(ang), math.sin(ang)
                base = (top[0] * h / top[2], top[1] * h / top[2], h)
                b.push(Matrix.Translation(base) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(math.radians(-35), 4, "Y"))
                S.plate(b, [(0.0, 0.0), (0.06, -0.04), (0.17, -0.045), (0.25, 0.0), (0.17, 0.045), (0.06, 0.04)],
                        -0.002, 0.002, "Foliage_Green", core=False)
                b.pop()
    return r


def registry():
    return [plant(), desk(), desk_kit(), desk_lamp(), chair_manager(), chair_visitor(), armchair(), filing_cabinet(),
            bookcase(), sideboard(), side_table(), coat_stand(), rug(),
            picture("Office_Frame_Photo", 0.26, 0.32, 1, "Framed photograph: the shop's founders outside the original "
                    "premises (invented, sepia print)"),
            picture("Office_Frame_Certificate", 0.34, 0.44, 2, "Framed trade certificate of a goldsmiths' guild "
                    "apprenticeship (invented wording, no real institution)"),
            picture("Office_Frame_Canal", 0.42, 0.32, 3, "Framed print: the canal bend in the 1950s (invented)"),
            wall_clock(), radiator(), pendant(), socket(), waste_bin()]
