"""Batch43 workshop models: the jeweller's bench (Batch03's workbench, re-sized to the 30-11 workshop) and its kit
(Batch03's bench kit plus a vice, pliers rack and ring clamp), the flex-shaft floor stand, stool, parts drawers
(from Batch03's parts cabinet), polishing unit with hood, side bench with ultrasonic cleaner and anvil, repair
envelope board, small bin."""

import math

from mathutils import Matrix, Vector

from common43 import (AS, BEECH, CARD, CER, FF, GL, GV, INK, PAPER, PD, PEG, PM, PR, PW, RGRIP, S, SB, SP, SS, TSD,
                      Frame, at, bx, drawer, grid_cuts, knob)
from kit43 import (BRASS, CORK, LAMP, LEATHER, books, cord, hsh, rig, wear_default)

BENCH_W, BENCH_D, BENCH_H, BENCH_ZT = 1.5, 0.65, 0.9, 0.85
BENCH_AT = (4.2, 0.425)          # level x, z; yaw 0 (the cut-out faces north, the jeweller at (4.2, 1.0))


def _bench_top_outline(W, D, rc=0.24):
    pts = [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (rc, D / 2)]
    n = 14
    for i in range(1, n):
        a = -math.pi * i / n
        pts.append((rc * math.cos(a), D / 2 + rc * math.sin(a)))
    pts += [(-rc, D / 2), (-W / 2, D / 2)]
    return pts


def workbench():
    W, D, H, ZT = BENCH_W, BENCH_D, BENCH_H, BENCH_ZT
    r = rig("Workshop_Bench", "Bench", "The jeweller's bench under window O07: two pedestals of four felt-lined "
            "drawers in lacquered beech, 40 mm top at 850 mm with a half-moon cut-out and its leather skin (the "
            "catch skin slung under the cut-out), retaining surround, bench pin. Code from Batch03 "
            "SM_Furn_Workbench_Jeweller_A, re-sized 1900 x 700 -> 1500 x 650 and the stainless tray replaced by a "
            "skin", kind="hero")
    top = r.part("Top", note="40 mm beech top with the cut-out, surround on the back and both ends")
    with Frame(top):
        S.plate(top, _bench_top_outline(W, D), ZT - 0.04, ZT, BEECH, chamfer=0.002)
        bx(top, (-W / 2, -D / 2, ZT), (W / 2, -D / 2 + 0.02, H), BEECH, bev=0.002)
        for x0, x1 in ((-W / 2, -W / 2 + 0.02), (W / 2 - 0.02, W / 2)):
            bx(top, (x0, -D / 2 + 0.02, ZT), (x1, D / 2 - 0.04, H), BEECH, bev=0.002)
    grid_cuts(top, xs=(-0.35, -0.12, 0.12, 0.35), ys=(0.0, 0.2))
    car = r.part("Carcass", note="pedestals, knee-hole back, plinths, skin frame")
    px = 0.27
    with Frame(car):
        for x0, x1 in ((px, W / 2), (-W / 2, -px)):
            for a, b in ((x0, x0 + 0.02), (x1 - 0.02, x1)):
                bx(car, (a, -D / 2, 0.0), (b, D / 2 - 0.015, ZT - 0.04), BEECH, skip=("-z",))
            bx(car, (x0 + 0.02, -D / 2, 0.0), (x1 - 0.02, -D / 2 + 0.02, ZT - 0.04), BEECH, bev=0.0, skip=("-z",))
            bx(car, (x0 + 0.02, D / 2 - 0.08, 0.0), (x1 - 0.02, D / 2 - 0.06, 0.075), PD, bev=0.001, skip=("-z",))
            bx(car, (x0 + 0.02, -D / 2 + 0.02, 0.075), (x1 - 0.02, D / 2 - 0.06, 0.093), BEECH, bev=0.0)
        bx(car, (-px, -D / 2, 0.28), (px, -D / 2 + 0.02, ZT - 0.04), BEECH, bev=0.0015)
        for x in (-px, px - 0.018):
            bx(car, (x, -0.2, 0.70), (x + 0.018, D / 2, 0.72), BEECH, bev=0.0005)
    grid_cuts(car, zs=(0.12, 0.3))
    skin = r.part("Skin", note="the leather catch skin slung under the cut-out between two rails")
    with Frame(skin):
        pts = []
        for i in range(9):
            t = i / 8
            pts.append((-px + 0.02 + t * (2 * px - 0.04), -0.18, 0.705 - 0.07 * math.sin(math.pi * t)))
        S.sweep(skin, [(p[0], 0.28, p[2]) for p in pts],
                [(-0.002, 0.0), (0.002, 0.0), (0.002, 0.46), (-0.002, 0.46)], LEATHER, up=(0, -1, 0), core=False)
    pin = r.part("Bench_Pin", note="beech bench pin with a V slot")
    with Frame(pin):
        S.plate(pin, [(-0.032, D / 2 - 0.20), (0.032, D / 2 - 0.20), (0.032, D / 2 + 0.01), (0.009, D / 2 + 0.01),
                      (0.0, D / 2 - 0.05), (-0.009, D / 2 + 0.01), (-0.032, D / 2 + 0.01)], ZT - 0.012, ZT + 0.003,
                BEECH, chamfer=0.0015)
        bx(pin, (-0.045, D / 2 - 0.20, ZT - 0.062), (0.045, D / 2 - 0.12, ZT - 0.04), TSD, bev=0.002)
    knobs = []
    for side, (x0, x1) in (("L", (px + 0.02, W / 2 - 0.02)), ("R", (-W / 2 + 0.02, -px - 0.02))):
        for i in range(4):
            z0 = 0.096 + i * 0.175
            z1 = z0 + 0.171
            name = f"Drawer_{side}{i + 1}"
            drawer(r, name, None, x0, x1, z0, z1, D / 2 - 0.06, 0.5, BEECH, 0.38,
                   pull=lambda p, cx, cz, yf: knob(p, cx, cz, yf, d=0.028, h=0.024, slot=BEECH),
                   note="felt-lined bench drawer", lining=FF)
            knobs.append((name, (x0 + x1) / 2, (z0 + z1) / 2))
    rules = [dict(box=((-0.26, 0.05, ZT - 0.05), (0.26, D / 2 + 0.01, ZT + 0.001)), soft=0.05, r=0.55, g=0.55, edge=0.5,
                  parts={"Top"}),
             dict(box=((-0.45, -0.1, ZT - 0.001), (0.45, D / 2, ZT + 0.001)), soft=0.12, r=0.4, g=0.2, face=(0, 0, 1),
                  parts={"Top"}, vary=0.6),
             dict(box=((-0.03, 0.15, ZT - 0.03), (0.03, D / 2 + 0.02, ZT + 0.004)), soft=0.03, r=0.8, parts={"Bench_Pin"}),
             dict(box=((-W / 2, D / 2 - 0.1, -0.01), (W / 2, D / 2, 0.12)), soft=0.04, r=0.6, edge=0.3)]
    for name, cx, cz in knobs:
        rules.append(dict(box=((cx - 0.04, D / 2 - 0.07, cz - 0.035), (cx + 0.04, D / 2, cz + 0.035)), soft=0.04,
                          r=0.35, g=0.65, parts={name}))
    wear_default(r, rules)
    return r


def bench_kit():
    """On and over the bench, in the bench's model frame (Batch03 bench kit: lamp, mandrel, block, pliers, files,
    tweezers, parts tray; added: bench vice, ring clamp, pliers rack, envelope of a repair, a loupe)."""
    r = rig("Workshop_BenchKit", "BenchKit", "The jeweller's tools on the bench: steel ring mandrel, bench block, a "
            "small bench vice, pliers in a beech rack, needle files, tweezers, ring clamp, loupe, a parts tray and the "
            "repair in hand in its envelope (render only)", kind="hero")
    r.solid = False
    ZT = BENCH_ZT
    k = r.part("Kit", note="tools")
    with Frame(k):
        # ring mandrel on its side, bench block, parts tray
        S.lathe(k, [(0.0, 0.0), (0.005, 0.0), (0.013, 0.30), (0.016, 0.305), (0.016, 0.40), (0.0, 0.405)], SS, segs=12,
                at=Matrix.Translation((0.20, -0.05, ZT + 0.016)) @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0),
                                                                        (0, 0, 0, 1))))
        bx(k, (0.33, 0.06, ZT), (0.43, 0.16, ZT + 0.022), SS, bev=0.002)
        bx(k, (0.40, -0.20, ZT), (0.52, -0.12, ZT + 0.004), PD, bev=0.002)
        for x0 in (0.40, 0.516):
            bx(k, (x0, -0.20, ZT + 0.004), (x0 + 0.004, -0.12, ZT + 0.018), PD, bev=0.001)
        for y0 in (-0.20, -0.124):
            bx(k, (0.404, y0, ZT + 0.004), (0.516, y0 + 0.004, ZT + 0.018), PD, bev=0.001)
        # bench vice clamped on the east end, jaws north
        vx = 0.62
        bx(k, (vx - 0.05, 0.10, ZT - 0.08), (vx + 0.05, 0.16, ZT), TSD, bev=0.003)
        k.cyl((vx, 0.13, ZT - 0.08), (vx, 0.13, ZT - 0.13), 0.008, SS, segs=8)
        bx(k, (vx - 0.055, 0.05, ZT), (vx + 0.055, 0.17, ZT + 0.05), "Sign_Blue", bev=0.004)
        bx(k, (vx - 0.05, 0.17, ZT + 0.01), (vx + 0.05, 0.19, ZT + 0.085), "Sign_Blue", bev=0.003)
        bx(k, (vx - 0.05, 0.195, ZT + 0.01), (vx + 0.05, 0.215, ZT + 0.085), "Sign_Blue", bev=0.003)
        k.cyl((vx, 0.215, ZT + 0.045), (vx, 0.30, ZT + 0.045), 0.007, SS, segs=8)
        k.cyl((vx - 0.06, 0.30, ZT + 0.045), (vx + 0.06, 0.30, ZT + 0.045), 0.004, SS, segs=6)
        # pliers rack on the back surround (west part): beech block with slots and five pairs of pliers
        bx(k, (-0.62, -0.30, ZT), (-0.30, -0.24, ZT + 0.06), "Wood_Beech", bev=0.003)
        for i in range(5):
            x = -0.59 + i * 0.065
            ang = (hsh(i, 9) - 0.5) * 12
            k.push(Matrix.Translation((x, -0.27, ZT + 0.06)) @ Matrix.Rotation(math.radians(ang), 4, "Y"))
            for s in (-1, 1):
                S.sweep(k, [(s * 0.004, 0.0, -0.03), (s * 0.006, 0.0, 0.06), (s * 0.016, 0.0, 0.13)],
                        S.rounded_rect(0.009, 0.007, 0.003, 1), "Rubber_Grip" if i % 2 else "Plastic_Red", core=False)
            k.cyl((0.0, -0.006, 0.0), (0.0, 0.006, 0.0), 0.007, TSD, segs=8)
            k.pop()
        # two pliers and needle files lying west of the cut-out, tweezers east
        for (cx, cy, rot, jaw) in ((-0.36, 0.08, 20.0, 0.055), (-0.42, -0.05, -35.0, 0.045)):
            fr = Matrix.Translation((cx, cy, ZT)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
            k.push(fr)
            S.plate(k, [(0.0, -0.007), (jaw, -0.0025), (jaw, 0.0025), (0.0, 0.007)], 0.002, 0.010, TSD, chamfer=0.0008)
            k.cyl((0.0, 0.0, 0.0015), (0.0, 0.0, 0.0105), 0.009, TSD, segs=10)
            for s in (1, -1):
                S.sweep(k, [(-0.005, s * 0.004, 0.006), (-0.04, s * 0.012, 0.006), (-0.10, s * 0.022, 0.006),
                            (-0.125, s * 0.020, 0.006)], S.rounded_rect(0.012, 0.009, 0.004, 1), "Rubber_Grip",
                        core=False)
            k.pop()
        for i, (cx, cy, rot) in enumerate(((-0.52, 0.12, 8.0), (-0.53, 0.15, 3.0), (-0.51, 0.18, -4.0))):
            k.push(Matrix.Translation((cx, cy, ZT)) @ Matrix.Rotation(math.radians(rot), 4, "Z"))
            bx(k, (-0.08, -0.0025, 0.0), (0.08, 0.0025, 0.0035), TSD, bev=0.0006)
            k.cyl((-0.08, 0.0, 0.0018), (-0.14, 0.0, 0.0018), 0.0019, TSD, segs=6)
            k.pop()
        k.push(Matrix.Translation((0.22, 0.20, ZT)) @ Matrix.Rotation(math.radians(70), 4, "Z"))
        S.plate(k, [(-0.06, -0.004), (0.06, -0.0008), (0.06, 0.0008), (-0.06, 0.004)], 0.0, 0.0018, SS, chamfer=0.0004)
        k.pop()
        # ring clamp and loupe on the pin, a ring in the clamp
        k.push(Matrix.Translation((0.07, 0.24, ZT)) @ Matrix.Rotation(math.radians(-30), 4, "Z"))
        bx(k, (-0.09, -0.012, 0.0), (0.09, 0.012, 0.02), "Wood_Beech", bev=0.004)
        bx(k, (0.08, -0.004, 0.0), (0.11, 0.004, 0.022), "Leather_Brown", bev=0.002)
        k.pop()
        S.lathe(k, [(0.0, 0.0), (0.012, 0.0), (0.016, 0.004), (0.015, 0.022), (0.011, 0.025), (0.0, 0.025)], PD, segs=12,
                at=at(-0.12, 0.20, ZT))
        S.lathe(k, [(0.0091, 0.0), (0.0105, 0.0), (0.0105, 0.004), (0.0091, 0.004)], "Gold_Polished", segs=16,
                at=Matrix.Translation((0.18, 0.21, ZT + 0.025)) @ Matrix.Rotation(math.radians(90), 4, "X"))
        # repair envelope in hand, open, by the vice
        k.push(Matrix.Translation((0.45, 0.22, ZT)) @ Matrix.Rotation(math.radians(12), 4, "Z"))
        bx(k, (-0.06, -0.04, 0.0), (0.06, 0.04, 0.002), CARD, bev=0.0)
        bx(k, (-0.05, -0.02, 0.002), (0.03, -0.017, 0.0024), INK, bev=0.0, core=False)
        bx(k, (-0.05, -0.008, 0.002), (0.04, -0.005, 0.0024), INK, bev=0.0, core=False)
        k.pop()
    wear_default(r, [dict(box=((-0.65, -0.32, 0.8), (-0.3, -0.2, 1.0)), soft=0.03, r=0.3, g=0.5, parts={"Kit"})])
    return r


def bench_lamp():
    r = rig("Workshop_BenchLamp", "BenchLamp", "Clamp-on articulated bench lamp at the bench's east back corner: "
            "clamp, two arms, a round head with a warm bulb behind a diffuser. Left on at night (the warm light behind "
            "O07); pivot: the clamp on the surround")
    r.solid = False
    b = r.part("Arm", note="clamp, post, arms, springs, head shell")
    with Frame(b):
        bx(b, (-0.03, -0.015, -0.085), (0.03, 0.015, 0.0), PD, bev=0.004)
        b.cyl((0.0, 0.0, 0.0), (0.0, 0.0, 0.10), 0.009, AS, segs=10)
        b.cyl((0.0, 0.0, 0.10), (-0.12, 0.08, 0.46), 0.007, AS, segs=8)
        b.cyl((-0.12, 0.08, 0.46), (-0.36, 0.30, 0.42), 0.007, AS, segs=8)
        b.cyl((-0.11, 0.09, 0.40), (-0.02, 0.02, 0.15), 0.004, SS, segs=6, core=False)
        for c in ((0.0, 0.0, 0.10), (-0.12, 0.08, 0.46)):
            b.cyl((c[0] - 0.015, c[1], c[2]), (c[0] + 0.015, c[1], c[2]), 0.012, PD, segs=10)
        S.lathe(b, [(0.0, 0.0), (0.012, 0.0), (0.06, 0.04), (0.068, 0.07), (0.064, 0.072), (0.056, 0.045),
                    (0.0, 0.01)], PW, segs=18, at=S.axis_frame(Vector((-0.38, 0.32, 0.47)), Vector((-0.38, 0.32, 0.0))))
        cord(b, [(0.0, -0.016, -0.02), (0.02, -0.03, -0.1), (0.06, -0.04, -0.3), (0.13, -0.05, -0.62)], r=0.0028)
    g = r.part("Diffuser", note="the head's diffuser and bulb: Emit_Lamp_Warm",
               emitter=dict(slot=LAMP, state="on", practical="Bench lamp (on at night)"))
    with Frame(g):
        S.lathe(g, [(0.0, 0.0), (0.055, 0.0), (0.055, 0.003), (0.0, 0.006)], LAMP, segs=18,
                at=S.axis_frame(Vector((-0.38, 0.32, 0.405)), Vector((-0.38, 0.32, 0.0))))
    r.light = dict(local=(-0.38, 0.32, 0.39), type="spot", angle=80, colour="#FFD9A0", intensity_lm=500, range=3.0,
                   night=True, why="left on at night: the jeweller leaves his bench lamp on (the checklist's second "
                                    "'leave on' line); it is the warm light behind O07's half-down blind")
    return r


def flex_stand():
    r = rig("Workshop_FlexShaftStand", "FlexStand", "Flexible-shaft motor on its floor stand east of the bench: "
            "tripod foot, 1.75 m pole, hook arm, the motor hanging, its sheath and handpiece laid on the bench; foot "
            "pedal on the floor under the bench (pivot: the stand's foot)")
    b = r.part("Stand")
    with Frame(b):
        for i in range(3):
            a = math.radians(90 + 120 * i)
            S.sweep(b, [(0.0, 0.0, 0.08), (0.18 * math.cos(a), 0.18 * math.sin(a), 0.01)], S.circle(0.012, 6), PD)
            b.cyl((0.18 * math.cos(a), 0.18 * math.sin(a), 0.02), (0.18 * math.cos(a), 0.18 * math.sin(a), 0.0),
                  0.015, "Rubber_Grip", segs=8, caps=(True, True))
        b.cyl((0.0, 0.0, 0.0), (0.0, 0.0, 1.75), 0.012, AS, segs=10, caps=(True, True))
        b.cyl((0.0, 0.0, 1.73), (-0.16, 0.0, 1.73), 0.008, AS, segs=8)
        S.sweep(b, [(-0.16, 0.0, 1.73), (-0.165, 0.0, 1.70), (-0.16, 0.0, 1.68)], S.circle(0.003, 6), AS, core=False)
        S.lathe(b, [(0.0, 1.38), (0.022, 1.38), (0.05, 1.41), (0.052, 1.58), (0.042, 1.62), (0.0, 1.625)], PD,
                segs=16, at=at(-0.16, 0.0, 0.0))
        b.cyl((-0.16, 0.0, 1.625), (-0.16, 0.0, 1.68), 0.004, AS, segs=6, core=False)
        # sheath to the handpiece on the bench (bench at -0.95 in x; top 0.85)
        sheath = [(-0.16, 0.0, 1.38), (-0.18, 0.02, 1.2), (-0.26, 0.08, 1.02), (-0.42, 0.14, 0.92),
                  (-0.50, 0.08, 0.865), (-0.58, 0.06, 0.862)]
        cord(b, sheath, r=0.0075, slot="Rubber_Grip")
        b.cyl((-0.58, 0.06, 0.862), (-0.70, 0.08, 0.861), 0.0095, AS, segs=10)
        b.cyl((-0.70, 0.08, 0.861), (-0.725, 0.085, 0.86), 0.003, SS, segs=6)
        # pedal under the bench, its lead up to the motor
        S.plate(b, [(-0.11, 0.0), (0.11, 0.0), (0.11, 0.045), (-0.11, 0.025)], -0.09, 0.09, PD, chamfer=0.004,
                at=Matrix.Translation((-0.85, 0.42, 0.0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0),
                                                                     (0, 0, 0, 1))))
        cord(b, [(-0.85, 0.30, 0.01), (-0.5, 0.15, 0.004), (-0.05, 0.05, 0.004), (0.0, 0.02, 0.3), (-0.13, 0.0, 1.38)],
             r=0.003)
    return r


def stool():
    r = rig("Workshop_Stool", "Stool", "The jeweller's stool: round padded seat at 0.64 m, gas lift, foot ring, five "
            "feet on glides")
    b = r.part("Stool")
    with Frame(b):
        for i in range(5):
            a = math.radians(90 + 72 * i)
            S.sweep(b, [(0.0, 0.0, 0.08), (0.27 * math.cos(a), 0.27 * math.sin(a), 0.03)],
                    S.rounded_rect(0.035, 0.025, 0.008, 1), PD)
            b.cyl((0.27 * math.cos(a), 0.27 * math.sin(a), 0.03), (0.27 * math.cos(a), 0.27 * math.sin(a), 0.0),
                  0.018, PD, segs=8, caps=(True, True))
        b.cyl((0.0, 0.0, 0.05), (0.0, 0.0, 0.60), 0.025, SS, segs=12)
        S.lathe(b, [(0.19, 0.30), (0.20, 0.30), (0.20, 0.315), (0.19, 0.315)], SS, segs=20)
        for i in range(3):
            a = math.radians(30 + 120 * i)
            b.cyl((0.0, 0.0, 0.31), (0.195 * math.cos(a), 0.195 * math.sin(a), 0.31), 0.006, SS, segs=6)
        S.lathe(b, [(0.0, 0.58), (0.17, 0.58), (0.19, 0.6), (0.19, 0.625), (0.17, 0.645), (0.0, 0.648)], PD, segs=22)
    wear_default(r, [dict(box=((-0.2, -0.2, 0.62), (0.2, 0.2, 0.65)), soft=0.1, r=0.4, g=0.5)])
    return r


def parts_drawers():
    W, D, H = 0.80, 0.45, 1.20
    r = rig("Workshop_PartsDrawers", "Parts", "Steel parts cabinet on the west wall: 30 small drawers (5 x 6) with "
            "label holders for findings, stones, watch parts and spares; on top a spool rack of wire, a jar of "
            "brushes, ring boxes. Drawer bank code from Batch03 SM_Furn_PartsCabinet_A", kind="hero")
    b = r.part("Body", note="carcass, plinth and the 30 drawers as one mesh")
    yf = D / 2
    with Frame(b):
        for x0, x1 in ((-W / 2, -W / 2 + 0.02), (W / 2 - 0.02, W / 2)):
            bx(b, (x0, -D / 2, 0.0), (x1, yf, H), PEG, bev=0.002, skip=("-z",))
        bx(b, (-W / 2 + 0.02, -D / 2, 0.0), (W / 2 - 0.02, -D / 2 + 0.01, H), PEG, bev=0.0, skip=("-z",))
        bx(b, (-W / 2 + 0.02, -D / 2, H - 0.02), (W / 2 - 0.02, yf, H), PEG, bev=0.002)
        bx(b, (-W / 2 + 0.02, 0.15, 0.0), (W / 2 - 0.02, 0.17, 0.06), PD, bev=0.001, skip=("-z",))
        bx(b, (-W / 2 + 0.02, -D / 2 + 0.01, 0.06), (W / 2 - 0.02, yf - 0.02, 0.075), PEG, bev=0.0)
        bx(b, (-W / 2 + 0.02, yf - 0.03, 0.075), (W / 2 - 0.02, yf - 0.02, H - 0.02), PD, bev=0.0)
        cols, rows = 5, 6
        x0, x1, z0, z1 = -W / 2 + 0.02, W / 2 - 0.02, 0.078, H - 0.022
        cw, rh = (x1 - x0) / cols, (z1 - z0) / rows
        for c in range(cols):
            for rr in range(rows):
                a, b2 = x0 + c * cw + 0.0015, x0 + (c + 1) * cw - 0.0015
                za, zb = z0 + rr * rh + 0.0015, z0 + (rr + 1) * rh - 0.0015
                bx(b, (a, yf - 0.015, za), (b2, yf, zb), PEG, bev=0.001)
                cx = (a + b2) / 2
                bx(b, (cx - 0.035, yf, zb - 0.045), (cx + 0.035, yf + 0.003, zb - 0.018), SS, bev=0.0, core=False)
                b.box((cx - 0.031, yf + 0.003, zb - 0.042), (cx + 0.031, yf + 0.0034, zb - 0.021), PAPER, core=False)
                for j in range(2):
                    b.box((cx - 0.025, yf + 0.0034, zb - 0.035 + j * 0.006), (cx - 0.025 + 0.02 + 0.03 * hsh(c * 7 + rr, j),
                          yf + 0.0036, zb - 0.033 + j * 0.006), INK, core=False)
                bx(b, (cx - 0.05, yf, za + 0.014), (cx + 0.05, yf + 0.016, za + 0.024), PEG, bev=0.0, core=False)
        # top: spool rack with wire, a jar of brushes, ring boxes
        bx(b, (-0.36, -0.15, H), (-0.06, -0.05, H + 0.012), "Wood_Beech", bev=0.002, core=False)
        for xx in (-0.355, -0.075):
            bx(b, (xx, -0.12, H + 0.012), (xx + 0.015, -0.08, H + 0.12), "Wood_Beech", bev=0.002, core=False)
        b.cyl((-0.355, -0.10, H + 0.10), (-0.06, -0.10, H + 0.10), 0.004, SS, segs=6, core=False)
        for i, slot in enumerate(("Gold_Polished", SS, "Gold_Cast", SS)):
            xc = -0.31 + i * 0.065
            S.lathe(b, [(0.004, 0.0), (0.03, 0.0), (0.03, 0.006), (0.02, 0.006), (0.02, 0.04), (0.03, 0.04),
                        (0.03, 0.046), (0.004, 0.046)], slot if i % 2 == 0 else PD, segs=12,
                    at=Matrix.Translation((xc - 0.023, -0.10, H + 0.10)) @ Matrix.Rotation(math.radians(90), 4, "Y"),
                    core=False)
        S.lathe(b, [(0.0, H), (0.04, H), (0.042, H + 0.12), (0.036, H + 0.12), (0.034, H + 0.006), (0.0, H + 0.006)],
                GL, segs=12, at=at(0.1, -0.05, 0.0))
        for i in range(5):
            a = i * 1.3
            b.cyl((0.1 + 0.012 * math.cos(a), -0.05 + 0.012 * math.sin(a), H + 0.01),
                  (0.1 + 0.03 * math.cos(a), -0.05 + 0.03 * math.sin(a), H + 0.2), 0.004,
                  "Wood_Beech" if i % 2 else PR, segs=5, core=False)
        for i in range(3):
            bx(b, (0.2 + i * 0.06, 0.02 - i * 0.01, H), (0.25 + i * 0.06, 0.07 - i * 0.01, H + 0.04),
               ["Fabric_Velvet", PR, "Fabric_Velvet"][i], bev=0.004, core=False)
    wear_default(r, [dict(box=((-0.4, 0.2, 0.07), (0.4, 0.25, 0.9)), soft=0.05, r=0.3, g=0.5, face=(0, 1, 0)),
                     dict(box=((-0.4, 0.14, -0.01), (0.4, 0.25, 0.12)), soft=0.05, r=0.6, edge=0.4)],
                 dust_top=H - 0.005, dust=0.6)
    return r


def polishing_unit():
    W, D, H = 0.90, 0.45, 0.85
    r = rig("Workshop_PolishingUnit", "Polisher", "Polishing unit on the west wall: steel stand with a beech top, a "
            "double-ended polishing motor with two mops inside a grey steel hood with a perspex visor, the extractor "
            "box under the top, a tin of compound bars", kind="hero")
    b = r.part("Unit")
    with Frame(b):
        for x in (-W / 2 + 0.02, W / 2 - 0.02):
            for y in (-D / 2 + 0.02, D / 2 - 0.02):
                bx(b, (x - 0.02, y - 0.02, 0.0), (x + 0.02, y + 0.02, H - 0.03), SP, bev=0.002, skip=("-z",))
        bx(b, (-W / 2, -D / 2, H - 0.03), (W / 2, D / 2, H), "Wood_Beech", bev=0.003)
        bx(b, (-W / 2 + 0.04, -D / 2 + 0.04, 0.12), (W / 2 - 0.04, D / 2 - 0.04, 0.14), SP, bev=0.001)
        bx(b, (-0.3, -0.18, 0.14), (0.3, 0.16, 0.62), PEG, bev=0.004)
        b.cyl((0.0, 0.0, 0.62), (0.0, -0.02, H - 0.03), 0.05, "Rubber_Grip", segs=12)
        for i in range(3):
            b.box((-0.25 + i * 0.03, 0.16, 0.45), (-0.24 + i * 0.03, 0.163, 0.58), PD, core=False)
        # hood over the motor
        hz = H
        bx(b, (-0.40, -0.20, hz), (0.40, -0.17, hz + 0.40), PEG, bev=0.003)
        for x0 in (-0.40, 0.37):
            bx(b, (x0, -0.17, hz), (x0 + 0.03, 0.12, hz + 0.40), PEG, bev=0.003)
        bx(b, (-0.40, -0.17, hz + 0.37), (0.40, 0.12, hz + 0.40), PEG, bev=0.003)
        bx(b, (-0.37, 0.10, hz + 0.25), (0.37, 0.104, hz + 0.37), GL, bev=0.0, core=False)
        bx(b, (-0.1, -0.17, hz), (0.1, 0.0, hz + 0.02), PEG, bev=0.002)
        S.lathe(b, [(0.0, 0.0), (0.06, 0.0), (0.065, 0.02), (0.065, 0.20), (0.06, 0.22), (0.0, 0.22)], PEG, segs=16,
                at=S.axis_frame(Vector((-0.11, -0.05, hz + 0.12)), Vector((0.11, -0.05, hz + 0.12))))
        for s in (-1, 1):
            b.cyl((s * 0.11, -0.05, hz + 0.12), (s * 0.24, -0.05, hz + 0.12), 0.008, SS, segs=8)
            S.lathe(b, [(0.0, 0.0), (0.075, 0.0), (0.08, 0.01), (0.08, 0.03), (0.075, 0.04), (0.0, 0.04)],
                    "Fabric_Lining" if s < 0 else PAPER, segs=18,
                    at=S.axis_frame(Vector((s * 0.22, -0.05, hz + 0.12)), Vector((s * 0.22 + s, -0.05, hz + 0.12))))
        S.lathe(b, S.chamfered_cyl(0.05, H, H + 0.04, 0.004), SS, segs=14, at=at(0.33, 0.18, 0.0))
        for i in range(3):
            bx(b, (0.12 + i * 0.05, 0.15, H), (0.16 + i * 0.05, 0.21, H + 0.025), ["Plastic_Red", PW, "Gold_Cast"][i],
               bev=0.003, core=False)
    wear_default(r, [dict(box=((-0.35, -0.15, H + 0.04), (0.35, 0.12, H + 0.30)), soft=0.15, b=0.8),
                     dict(box=((-0.45, 0.0, H - 0.01), (0.45, 0.23, H + 0.005)), soft=0.1, r=0.5, b=0.5)],
                 dust_top=H - 0.002, dust=0.5)
    return r


def side_bench():
    W, D, H = 1.20, 0.45, 0.90
    r = rig("Workshop_SideBench", "SideBench", "Side bench on the east wall: steel frame, beech top, a shelf of boxed "
            "spares; on it the ultrasonic cleaner, a small bench anvil on a leather pad, pocket scales, a ring-sizer "
            "set, a steam-clean jar and a box of polishing cloths", kind="hero")
    b = r.part("Bench")
    with Frame(b):
        for x in (-W / 2 + 0.02, W / 2 - 0.02):
            for y in (-D / 2 + 0.02, D / 2 - 0.02):
                bx(b, (x - 0.02, y - 0.02, 0.0), (x + 0.02, y + 0.02, H - 0.03), SP, bev=0.002, skip=("-z",))
        bx(b, (-W / 2, -D / 2, H - 0.03), (W / 2, D / 2, H), "Wood_Beech", bev=0.003)
        bx(b, (-W / 2 + 0.03, -D / 2 + 0.03, 0.20), (W / 2 - 0.03, D / 2 - 0.03, 0.22), SP, bev=0.001)
        for i in range(4):
            x0 = -W / 2 + 0.06 + i * 0.27
            bx(b, (x0, -0.15, 0.22), (x0 + 0.24, 0.15, 0.22 + 0.12 + 0.04 * hsh(i, 2)), CARD, bev=0.003, core=False)
        z = H
        # ultrasonic cleaner
        bx(b, (-0.52, -0.15, z), (-0.24, 0.12, z + 0.16), SS, bev=0.006)
        bx(b, (-0.53, -0.16, z + 0.16), (-0.23, 0.13, z + 0.19), PD, bev=0.006)
        bx(b, (-0.50, 0.12, z + 0.03), (-0.26, 0.124, z + 0.12), PD, bev=0.001, core=False)
        for i in range(3):
            b.cyl((-0.48 + i * 0.03, 0.124, z + 0.06), (-0.48 + i * 0.03, 0.13, z + 0.06), 0.007,
                  [ "Plastic_Red", PW, PW][i], segs=8, core=False)
        cord(b, [(-0.38, -0.15, z + 0.05), (-0.38, -0.21, z + 0.04), (-0.4, -0.222, z + 0.15)], r=0.003)
        # anvil on a leather pad
        bx(b, (-0.10, -0.10, z), (0.12, 0.08, z + 0.006), "Leather_Brown", bev=0.002)
        bx(b, (-0.03, -0.04, z + 0.006), (0.05, 0.03, z + 0.05), TSD, bev=0.004)
        bx(b, (-0.06, -0.035, z + 0.05), (0.08, 0.025, z + 0.075), TSD, bev=0.003)
        S.lathe(b, [(0.0, 0.0), (0.02, 0.0), (0.0, 0.07)], TSD, segs=8,
                at=S.axis_frame(Vector((0.08, -0.005, z + 0.0625)), Vector((1.0, -0.005, z + 0.0625))))
        # scales, ring sizer, jar, cloths
        bx(b, (0.20, -0.12, z), (0.32, -0.02, z + 0.02), PD, bev=0.004)
        bx(b, (0.215, -0.105, z + 0.02), (0.305, -0.035, z + 0.022), SS, bev=0.0)
        bx(b, (0.20, -0.02, z + 0.012), (0.24, -0.01, z + 0.018), "Emit_Red", bev=0.0, core=False)
        S.lathe(b, [(0.004, 0.0), (0.035, 0.0), (0.035, 0.012), (0.004, 0.012)], SS, segs=16,
                at=Matrix.Translation((0.27, 0.08, z + 0.04)) @ Matrix.Rotation(math.radians(80), 4, "X"))
        S.lathe(b, [(0.0, z), (0.045, z), (0.047, z + 0.13), (0.04, z + 0.14), (0.0, z + 0.14)], GL, segs=14,
                at=at(0.44, 0.0, 0.0))
        bx(b, (0.38, 0.08, z), (0.56, 0.20, z + 0.06), CARD, bev=0.003)
        bx(b, (0.40, 0.10, z + 0.06), (0.52, 0.18, z + 0.075), "Fabric_Velvet", bev=0.004, core=False)
    wear_default(r, [dict(box=((-0.6, -0.2, H - 0.002), (0.6, 0.23, H + 0.002)), soft=0.1, r=0.4, b=0.3)],
                 dust_top=H - 0.002, dust=0.2)
    return r


def envelope_board():
    W, H = 0.90, 0.55
    r = rig("Workshop_EnvelopeBoard", "Envelopes", "The repairs board over the side bench: a cork board in a beech "
            "frame with brass cup hooks; brown repair envelopes hang in four rows, each with a customer's name, the "
            "job and a date as ink strokes (no readable names)")
    r.solid = False
    b = r.part("Board")
    with Frame(b):
        bx(b, (-W / 2, 0.0, -H / 2), (W / 2, 0.02, H / 2), "Wood_Beech", bev=0.003)
        bx(b, (-W / 2 + 0.025, 0.02, -H / 2 + 0.025), (W / 2 - 0.025, 0.023, H / 2 - 0.025), CORK, bev=0.0)
        for row in range(4):
            zt = H / 2 - 0.06 - row * 0.12
            for c in range(6):
                if hsh(row * 6 + c, 3) < 0.15:
                    continue
                xc = -W / 2 + 0.09 + c * 0.145
                b.cyl((xc, 0.023, zt + 0.01), (xc, 0.04, zt + 0.01), 0.002, BRASS, segs=5, core=False)
                rot = (hsh(row * 6 + c, 1) - 0.5) * 6
                b.push(Matrix.Translation((xc, 0.03, zt)) @ Matrix.Rotation(math.radians(rot), 4, "Y"))
                bx(b, (-0.055, 0.0, -0.10), (0.055, 0.006, 0.0), CARD, bev=0.001)
                for j in range(3):
                    l = 0.03 + 0.05 * hsh(row * 6 + c, j + 4)
                    b.box((-0.045, 0.006, -0.025 - j * 0.014), (-0.045 + l, 0.0064, -0.022 - j * 0.014), INK, core=False)
                b.box((0.02, 0.006, -0.09), (0.045, 0.0064, -0.08), "Plastic_Red" if c % 3 == 0 else INK, core=False)
                b.pop()
    return r


def registry():
    from m_office import waste_bin
    return [workbench(), bench_kit(), bench_lamp(), flex_stand(), stool(), parts_drawers(), polishing_unit(),
            side_bench(), envelope_board(), waste_bin("Workshop_Bin", PEG)]
