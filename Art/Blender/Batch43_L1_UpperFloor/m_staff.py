"""Batch43 staff room, hall and stairwell models: the kitchen counter with sink and under-counter fridge (Batch03's
base unit, lengthened and given a sink), the wall cupboard, kettle (Batch03), microwave, wall table and stacking
chairs, the locker pair (Batch03's locker, narrowed to the 30-11 room), the notice board (Batch03's, re-laid for the
rota and the checklist), the three textured intel cards, coat hooks with coats, pedal bin; the hall runner, first-aid
box, fire extinguisher, stationery cupboard, printer on its stand."""

import math

from mathutils import Matrix, Vector

from common43 import (AS, CARD, CER, ERED, FF, GL, INK, LAM, MELW, PAPER, PD, PEG, PG, PM, PR, PW, S, SB, SP, SS,
                      Frame, at, bar_handle, bx, door, drawer, grid_cuts, knob)
from kit43 import (BRASS, CORK, LEATHER, NYLON, RUG, WHITE, card_front, cord, hsh, ink_lines, label, paper, pin, rig,
                   socket_plate, wear_default)

COUNTER_W, COUNTER_D, COUNTER_H = 1.50, 0.42, 0.916
COUNTER_AT = (12.49, 6.85)      # level x, z; yaw 270 (front faces west; model +x is north)


def counter():
    W, D, H = COUNTER_W, COUNTER_D, COUNTER_H
    r = rig("Staff_Counter", "Counter", "The staff room's kitchen counter on the east wall (Kitchen Counter, the level "
            "1 key card on it): 1500 x 420 x 916, white melamine units, grey laminate worktop with an inset stainless "
            "sink and a pillar tap at the north end, an under-counter fridge at the south end, a cutlery drawer, two "
            "doors. Carcass, drawer and door code from Batch03 SM_Furn_Kitchen_BaseUnit_A; slimmed to 420 mm so the fire exit's "
            "approach and 1.38 m of the 1.8 m room stay clear", kind="hero")
    top = r.part("Worktop", note="38 mm laminate worktop with the sink cut-out, an upstand at the wall")
    sx0, sx1, sy0, sy1 = 0.32, 0.70, -0.16, 0.17
    with Frame(top):
        zt0 = H - 0.038
        bx(top, (-W / 2, -D / 2, zt0), (sx0, D / 2, H), LAM, bev=0.003, seg=2)
        bx(top, (sx1, -D / 2, zt0), (W / 2, D / 2, H), LAM, bev=0.003, seg=2)
        bx(top, (sx0, -D / 2, zt0), (sx1, sy0, H), LAM, bev=0.002)
        bx(top, (sx0, sy1, zt0), (sx1, D / 2, H), LAM, bev=0.003, seg=2)
        bx(top, (-W / 2, -D / 2, H), (W / 2, -D / 2 + 0.012, H + 0.08), LAM, bev=0.002)
        # sink bowl: rim, walls, floor, waste
        bx(top, (sx0 - 0.01, sy0 - 0.01, H), (sx1 + 0.01, sy0 + 0.005, H + 0.004), SS, bev=0.001)
        bx(top, (sx0 - 0.01, sy1 - 0.005, H), (sx1 + 0.01, sy1 + 0.01, H + 0.004), SS, bev=0.001)
        bx(top, (sx0 - 0.01, sy0, H), (sx0 + 0.005, sy1, H + 0.004), SS, bev=0.001)
        bx(top, (sx1 - 0.005, sy0, H), (sx1 + 0.01, sy1, H + 0.004), SS, bev=0.001)
        for (a, b2, c, d2) in ((sx0, sx1, sy0, sy0 + 0.004), (sx0, sx1, sy1 - 0.004, sy1), (sx0, sx0 + 0.004, sy0, sy1),
                               (sx1 - 0.004, sx1, sy0, sy1)):
            bx(top, (a, c, H - 0.17), (b2, d2, H), SS, bev=0.0)
        bx(top, (sx0, sy0, H - 0.174), (sx1, sy1, H - 0.17), SS, bev=0.0)
        top.cyl(((sx0 + sx1) / 2, 0.0, H - 0.1695), ((sx0 + sx1) / 2, 0.0, H - 0.169), 0.035, PD, segs=12, core=False)
        # pillar tap and a drainer mat
        tx, ty = (sx0 + sx1) / 2, -0.18
        S.lathe(top, [(0.0, H), (0.025, H), (0.02, H + 0.02), (0.012, H + 0.04), (0.012, H + 0.22), (0.0, H + 0.23)],
                SS, segs=12, at=at(tx, ty, 0.0))
        S.sweep(top, [(tx, ty, H + 0.2), (tx, ty + 0.06, H + 0.24), (tx, ty + 0.15, H + 0.20), (tx, ty + 0.16, H + 0.16)],
                S.circle(0.009, 8), SS, core=False)
        for dx in (-0.045, 0.045):
            S.lathe(top, [(0.0, H + 0.06), (0.018, H + 0.06), (0.018, H + 0.09), (0.0, H + 0.095)],
                    PR if dx < 0 else SB, segs=8, at=at(tx + dx, ty + 0.02, 0.0))
    grid_cuts(top, ys=(0.15,), xs=(-0.4, 0.0))
    car = r.part("Carcass", note="melamine carcass, plinth, fridge housing")
    with Frame(car):
        for x0, x1 in ((-W / 2, -W / 2 + 0.018), (W / 2 - 0.018, W / 2), (-0.159, -0.141), (0.291, 0.309)):
            bx(car, (x0, -D / 2, 0.0), (x1, D / 2 - 0.02, H - 0.038), MELW, skip=("-z",))
        bx(car, (-W / 2 + 0.018, -D / 2, 0.15), (W / 2 - 0.018, -D / 2 + 0.008, H - 0.038), MELW, bev=0.0)
        bx(car, (-W / 2 + 0.018, -D / 2 + 0.008, 0.15), (W / 2 - 0.018, D / 2 - 0.02, 0.168), MELW, bev=0.0)
        bx(car, (-W / 2 + 0.018, D / 2 - 0.08, 0.0), (W / 2 - 0.018, D / 2 - 0.065, 0.148), MELW, bev=0.0015,
           skip=("-z",))
    grid_cuts(car, zs=(0.05,))
    yf = D / 2
    # fridge door (south end, model -x), hinged on its outer edge
    p, (xa, xb), deg = door(r, "Fridge_Door", -W / 2 + 0.003, yf - 0.02, 0.153, 0.587, max_deg=100.0,
                            note="under-counter fridge door")
    with Frame(p):
        bx(p, (xa, yf - 0.02, 0.153), (xb, yf, H - 0.05), PW, bev=0.003)
        bx(p, (xb - 0.04, yf, H - 0.12), (xb - 0.02, yf + 0.02, H - 0.06), PW, bev=0.004, core=False)
        bx(p, (xa + 0.03, yf, 0.18), (xa + 0.18, yf + 0.0004, 0.2), INK, bev=0.0, core=False)
    drawer(r, "Drawer", None, -0.138, 0.288, H - 0.19, H - 0.045, yf, 0.38, MELW, 0.3,
           pull=lambda p, cx, cz, y: bar_handle(p, cx, cz, y, 0.128, SS, d=0.010, stand=0.02), note="cutlery drawer")
    for name, hx, w in (("Door_Mid", -0.138, 0.424), ("Door_Sink", W / 2 - 0.02, 0.432)):
        p, (xa, xb), deg = door(r, name, hx, yf - 0.02, 0.153, w, max_deg=100.0)
        with Frame(p):
            bx(p, (xa, yf - 0.02, 0.153), (xb, yf, H - 0.195), MELW, bev=0.0015)
            free = xb - 0.045 if hx < 0 else xa + 0.045
            bar_handle(p, free, H - 0.3, yf, 0.128, SS, d=0.010, stand=0.02, vertical=True)
    dr = r.part("Dressing", note="washing-up liquid, sponge, drainer with two plates and a mug, tea caddy, mug tree "
                                 "(clear of the key card's place)")
    with Frame(dr):
        S.lathe(dr, [(0.0, H), (0.03, H), (0.03, H + 0.17), (0.012, H + 0.2), (0.0, H + 0.21)], "Plastic_Green",
                segs=10, at=at(0.73, -0.17, 0.0))
        bx(dr, (0.70, 0.06, H), (0.74, 0.16, H + 0.03), "Sign_Yellow", bev=0.006)
        bx(dr, (W / 2 - 0.02 - 0.0, -0.15, H), (W / 2 - 0.02, 0.15, H + 0.0), MELW, bev=0.0) if False else None
        for i, slot in enumerate((PW, PW)):
            dr.push(Matrix.Translation((0.52 + i * 0.03, 0.0, H - 0.165)) @ Matrix.Rotation(math.radians(-8), 4, "Y"))
            S.lathe(dr, [(0.0, 0.0), (0.11, 0.0), (0.12, 0.012), (0.112, 0.014), (0.0, 0.006)], CER, segs=16,
                    at=Matrix.Rotation(math.radians(90), 4, "Y"))
            dr.pop()
        S.lathe(dr, [(0.0, H), (0.05, H), (0.05, H + 0.14), (0.052, H + 0.14), (0.052, H + 0.16), (0.0, H + 0.165)],
                "Plastic_Red", segs=14, at=at(-0.25, 0.10, 0.0))
        dr.cyl((0.10, -0.16, H), (0.10, -0.16, H + 0.28), 0.008, "Wood_Beech", segs=8)
        S.lathe(dr, S.chamfered_cyl(0.06, H, H + 0.015, 0.004), "Wood_Beech", segs=12, at=at(0.10, -0.16, 0.0))
        for i in range(3):
            a = math.radians(90 + i * 120)
            dr.cyl((0.10, -0.16, H + 0.18 + i * 0.03), (0.10 + 0.06 * math.cos(a), -0.16 + 0.06 * math.sin(a),
                   H + 0.22 + i * 0.03), 0.005, "Wood_Beech", segs=6)
            cx, cy = 0.10 + 0.075 * math.cos(a), -0.16 + 0.075 * math.sin(a)
            S.lathe(dr, [(0.0, -0.05), (0.036, -0.05), (0.04, 0.04), (0.036, 0.04), (0.032, -0.04), (0.0, -0.04)],
                    [CER, "Sign_Blue", "Plastic_Red"][i], segs=12,
                    at=Matrix.Translation((cx, cy, H + 0.16 + i * 0.03)) @ Matrix.Rotation(math.radians(160), 4, "X"))
    rules = [dict(box=((-W / 2, D / 2 - 0.03, H - 0.05), (W / 2, D / 2 + 0.01, H + 0.01)), soft=0.04, r=0.45, edge=0.6,
                  parts={"Worktop"}),
             dict(box=((-W / 2, D / 2 - 0.1, -0.01), (W / 2, D / 2, 0.1)), soft=0.05, r=0.5, edge=0.2),
             dict(box=((-W / 2, D / 2 - 0.05, 0.5), (-0.1, D / 2 + 0.02, H)), soft=0.06, r=0.3, g=0.6)]
    wear_default(r, rules)
    return r


def wall_cupboard():
    W, D, H = 1.40, 0.30, 0.70
    r = rig("Staff_WallCupboard", "WallCupboard", "Wall cupboard over the counter: white melamine, two doors, bar "
            "handles; pivot at the bottom centre of its back (hung 1.45 m above the floor)")
    b = r.part("Carcass")
    with Frame(b):
        bx(b, (-W / 2, -D / 2, 0.0), (W / 2, D / 2 - 0.018, H), MELW, bev=0.002)
    for name, hx in (("Door_L", W / 2 - 0.002), ("Door_R", -W / 2 + 0.002)):
        p, (xa, xb), deg = door(r, name, hx, D / 2 - 0.018, 0.0, W / 2 - 0.004, max_deg=100.0)
        with Frame(p):
            bx(p, (xa, D / 2 - 0.018, 0.002), (xb, D / 2, H - 0.002), MELW, bev=0.0015)
            free = xa + 0.04 if hx > 0 else xb - 0.04
            bar_handle(p, free, 0.08, D / 2, 0.128, SS, d=0.010, stand=0.02, vertical=True)
    wear_default(r, [dict(box=((-0.2, D / 2 - 0.02, 0.0), (0.2, D / 2 + 0.03, 0.25)), soft=0.06, r=0.3, g=0.6)],
                 dust_top=H - 0.002, dust=0.6)
    r.solid = False
    return r


def kettle():
    """Batch03 SM_Prop_Kettle_A (models_a.kettle), copied: 1.7 l jug kettle on its base, standby LED."""
    r = rig("Staff_Kettle", "Kettle", "A 1.7 litre cordless jug kettle on its power base, white plastic, water window, "
            "mains lead to the wall; the base's standby LED (Emit_Red, on at night). Code from Batch03 "
            "SM_Prop_Kettle_A", lods=False)
    r.solid = False
    base = r.part("Base", note="power base with mains lead")
    with Frame(base):
        S.lathe(base, [(0.0, 0.0), (0.083, 0.0), (0.085, 0.006), (0.082, 0.018), (0.07, 0.021), (0.0, 0.021)], PD, segs=24)
    jug = r.part("Jug", loc=(0.0, 0.0, 0.021), note="the jug; lifts off the base (+z)")
    with Frame(jug):
        prof = [(0.0, 0.021), (0.074, 0.021), (0.079, 0.03), (0.080, 0.08), (0.074, 0.17), (0.066, 0.225),
                (0.064, 0.232), (0.0, 0.232)]
        S.lathe(jug, prof, PW, segs=24)
        S.lathe(jug, [(0.0, 0.232), (0.060, 0.232), (0.052, 0.242), (0.03, 0.247), (0.0, 0.248)], PW, segs=20)
        bx(jug, (-0.012, 0.010, 0.243), (0.012, 0.046, 0.252), PD, bev=0.003, core=False)
        S.sweep(jug, [(0.0, 0.062, 0.215), (0.0, 0.105, 0.205), (0.0, 0.118, 0.15), (0.0, 0.108, 0.075),
                      (0.0, 0.074, 0.045)], S.rounded_rect(0.020, 0.026, 0.008, 2), PW, up=(1, 0, 0), core=False)
        S.plate(jug, [(-0.03, 0.0), (0.03, 0.0), (0.012, 0.042), (-0.012, 0.042)], 0.205, 0.214, PW, chamfer=0.002,
                at=at(0.0, -0.066, 0.0, 180.0))
        bx(jug, (-0.010, 0.056, 0.03), (0.010, 0.08, 0.05), PD, bev=0.003, core=False)
        bx(jug, (0.074, -0.012, 0.05), (0.0795, 0.012, 0.18), GL, bev=0.001, core=False)
    led = r.part("Base_LED", note="standby LED (Emit_Red)", emitter=dict(slot=ERED, state="standby",
                                                                        practical="Standby LED Kettle"))
    with Frame(led):
        led.box((-0.004, 0.0805, 0.008), (0.004, 0.0845, 0.013), ERED, core=False)
    return r


def microwave():
    W, D, H = 0.45, 0.34, 0.26
    r = rig("Staff_Microwave", "Microwave", "Small white microwave on the counter's south end: door with a dark "
            "window and a pull handle, dial controls, a clock display (dark), lead to the socket", lods=False)
    r.solid = False
    b = r.part("Body")
    with Frame(b):
        bx(b, (-W / 2, -D / 2, 0.01), (W / 2, D / 2, H), PW, bev=0.008, seg=2)
        for x in (-W / 2 + 0.03, W / 2 - 0.03):
            for y in (-D / 2 + 0.03, D / 2 - 0.03):
                b.cyl((x, y, 0.0), (x, y, 0.012), 0.01, PD, segs=6)
        bx(b, (-W / 2 + 0.01, D / 2, 0.025), (W / 2 - 0.12, D / 2 + 0.008, H - 0.02), PW, bev=0.003)
        bx(b, (-W / 2 + 0.04, D / 2 + 0.008, 0.06), (W / 2 - 0.16, D / 2 + 0.0088, H - 0.05), "Glass_Clear", bev=0.0)
        bx(b, (W / 2 - 0.15, D / 2 + 0.008, 0.06), (W / 2 - 0.13, D / 2 + 0.03, H - 0.05), PD, bev=0.004)
        bx(b, (W / 2 - 0.11, D / 2, 0.025), (W / 2 - 0.01, D / 2 + 0.004, H - 0.02), PM, bev=0.002)
        bx(b, (W / 2 - 0.10, D / 2 + 0.004, H - 0.06), (W / 2 - 0.02, D / 2 + 0.005, H - 0.035), PD, bev=0.0)
        for zc in (0.15, 0.08):
            S.lathe(b, S.chamfered_cyl(0.022, 0.0, 0.018, 0.003), PW, segs=14,
                    at=S.axis_frame(Vector((W / 2 - 0.06, D / 2 + 0.004, zc)), Vector((W / 2 - 0.06, 1.0, zc))))
        cord(b, [(0.0, -D / 2, 0.05), (0.0, -D / 2 - 0.03, 0.03), (0.08, -D / 2 - 0.05, 0.03), (0.15, -D / 2 - 0.06, 0.2)],
             r=0.003, slot=PW)
    return r


def wall_table():
    W, D, H = 0.70, 0.50, 0.73
    r = rig("Staff_Table", "Table", "Small staff table against the west wall, laminate top on a steel frame; a "
            "newspaper, a mug and a biscuit tin on it")
    b = r.part("Table")
    with Frame(b):
        bx(b, (-W / 2, -D / 2, H - 0.025), (W / 2, D / 2, H), LAM, bev=0.003, seg=2)
        for x in (-W / 2 + 0.03, W / 2 - 0.03):
            for y in (-D / 2 + 0.03, D / 2 - 0.03):
                bx(b, (x - 0.015, y - 0.015, 0.0), (x + 0.015, y + 0.015, H - 0.025), SP, bev=0.002, skip=("-z",))
        bx(b, (-W / 2 + 0.03, -D / 2 + 0.02, H - 0.1), (W / 2 - 0.03, -D / 2 + 0.035, H - 0.025), SP, bev=0.0)
        z = H
        b.push(Matrix.Translation((-0.1, 0.02, z)) @ Matrix.Rotation(math.radians(8), 4, "Z"))
        bx(b, (-0.15, -0.2, 0.0), (0.15, 0.2, 0.006), PAPER, bev=0.0)
        bx(b, (-0.13, 0.12, 0.006), (0.13, 0.17, 0.0064), INK, bev=0.0)
        for i in range(6):
            b.box((-0.13, 0.08 - i * 0.04, 0.006), (0.0 - 0.06 * (i % 2), 0.09 - i * 0.04, 0.0064), INK, core=False)
        b.pop()
        S.lathe(b, [(0.0, z), (0.038, z), (0.041, z + 0.095), (0.036, z + 0.095), (0.034, z + 0.008), (0.0, z + 0.008)],
                CER, segs=14, at=at(0.2, 0.12, 0.0))
        S.lathe(b, [(0.0, z), (0.09, z), (0.09, z + 0.08), (0.092, z + 0.08), (0.092, z + 0.1), (0.0, z + 0.1)],
                "Sign_Blue", segs=18, at=at(0.18, -0.12, 0.0))
    return r


def stacking_chair():
    r = rig("Staff_Chair", "StackChair", "Stacking chair: grey steel tube frame, moulded plastic seat and back")
    b = r.part("Chair")
    with Frame(b):
        for s in (-1, 1):
            cord(b, [(s * 0.2, 0.2, 0.0), (s * 0.2, 0.18, 0.44), (s * 0.2, -0.18, 0.44), (s * 0.2, -0.2, 0.0)],
                 r=0.011, slot=SP)
            cord(b, [(s * 0.19, -0.17, 0.44), (s * 0.19, -0.21, 0.82)], r=0.01, slot=SP)
        bx(b, (-0.21, -0.19, 0.44), (0.21, 0.21, 0.462), PM, bev=0.008, seg=2)
        b.push(Matrix.Translation((0.0, -0.21, 0.56)) @ Matrix.Rotation(math.radians(-8), 4, "X"))
        bx(b, (-0.2, -0.008, 0.0), (0.2, 0.008, 0.24), PM, bev=0.006, seg=2)
        b.pop()
    return r


def locker_pair():
    W, D, H = 1.06, 0.58, 1.95
    cw = W / 2
    r = rig("Staff_Lockers", "Lockers", "Two full-height steel staff lockers on the north wall, light grey powder "
            "coat: the west one (07) is the Staff Locker hiding spot (stand; door 0.50 x 1.86, inside 0.49 x 0.53 m), "
            "louvred doors on knuckle hinges, turn handles with padlock hasps, number plates. Body and door code from "
            "Batch03 SM_Furn_Locker_Staff_A, narrowed 800 -> 530 per locker", kind="hero")
    b = r.part("Body", note="sides, divider, back, top, base, coat rails")
    with Frame(b):
        for x0, x1 in ((-W / 2, -W / 2 + 0.02), (-0.01, 0.01), (W / 2 - 0.02, W / 2)):
            bx(b, (x0, -D / 2, 0.0), (x1, D / 2, H), PEG, bev=0.002, skip=("-z",))
        bx(b, (-W / 2 + 0.02, -D / 2, 0.0), (W / 2 - 0.02, -D / 2 + 0.01, H), PEG, bev=0.0, skip=("-z",))
        bx(b, (-W / 2 + 0.02, -D / 2 + 0.01, H - 0.03), (W / 2 - 0.02, D / 2, H), PEG, bev=0.002)
        bx(b, (-W / 2 + 0.02, -D / 2 + 0.01, 0.0), (W / 2 - 0.02, D / 2, 0.012), PEG, bev=0.0015, skip=("-z",))
        for xc in (-cw / 2, cw / 2):
            b.cyl((xc - 0.2, 0.0, H - 0.07), (xc + 0.2, 0.0, H - 0.07), 0.009, SS, segs=8, core=False)
        bx(b, (-W / 2 + 0.02, D / 2 - 0.02, H - 0.05), (W / 2 - 0.02, D / 2, H - 0.03), PEG, bev=0.0)
        # a holdall and a helmet on top
        S.lathe(b, [(0.0, 0.0), (0.12, 0.0), (0.12, 0.25), (0.0, 0.25)], NYLON, segs=10,
                at=Matrix.Translation((0.25, -0.05, H + 0.12)) @ Matrix.Rotation(math.radians(90), 4, "Y") @
                Matrix.Translation((0, 0, -0.125)), core=False)
    for name, xc, num, hide in (("Door_07", cw / 2, "07", True), ("Door_08", -cw / 2, "08", False)):
        hinge = xc + cw / 2 - 0.02
        p, (xa, xb), deg = door(r, name, hinge, D / 2, 0.0, cw - 0.03, max_deg=95.0,
                                note=("the hiding locker's door" if hide else "second locker door") +
                                     ", hinged on its east edge (model +x), opens out to +y")
        with Frame(p):
            yb_, yf_ = D / 2, D / 2 + 0.025
            bx(p, (xa, yb_, 0.03), (xb, yf_, H - 0.06), PEG, bev=0.002)
            for z0 in (0.13, 1.55):
                for i in range(6):
                    zc = z0 + i * 0.03
                    bx(p, (xc - 0.12, yf_, zc), (xc + 0.12, yf_ + 0.004, zc + 0.012), PEG, bev=0.0015, core=False)
                    p.box((xc - 0.11, yf_, zc - 0.006), (xc + 0.11, yf_ + 0.0003, zc - 0.0015), PD, core=False)
            hx = xa + 0.05
            bx(p, (hx - 0.018, yf_, 0.95), (hx + 0.018, yf_ + 0.006, 1.12), SS, bev=0.002, core=False)
            p.cyl((hx, yf_ + 0.006, 1.05), (hx, yf_ + 0.018, 1.05), 0.010, SS, segs=12, core=False)
            bx(p, (hx - 0.006, yf_ + 0.018, 1.02), (hx + 0.006, yf_ + 0.032, 1.08), PD, bev=0.004, core=False)
            bx(p, (xc - 0.04, yf_, 1.42), (xc + 0.04, yf_ + 0.0015, 1.47), SS, bev=0.0005, core=False)
            S.label(p, num, 0.03, SS, INK, 0.075, 0.045, 0.0002,
                    at=S.frame((xc, yf_ + 0.0015, 1.445), (-1, 0, 0), (0, 0, 1)), resolution=3, core=False)
            for zc in (0.22, 0.97, 1.72):
                p.cyl((hinge - 0.008, yf_ - 0.01, zc - 0.05), (hinge - 0.008, yf_ - 0.01, zc + 0.05), 0.006, PEG,
                      segs=8, core=False)
    rules = [dict(box=((-W / 2, D / 2, 0.9), (W / 2, D / 2 + 0.06, 1.2)), soft=0.06, r=0.5, g=0.7, edge=0.8),
             dict(box=((-W / 2, D / 2 - 0.02, 0.0), (W / 2, D / 2 + 0.03, 0.25)), soft=0.06, r=0.55)]
    wear_default(r, rules, dust_top=H - 0.005, dust=0.6)
    r.hide_volume = ((0.01, -D / 2 + 0.01, 0.012), (cw - 0.02, D / 2, H - 0.03))
    return r


NB_W, NB_H, NB_D = 1.0, 0.70, 0.05


def notice_board():
    W, H, D = NB_W, NB_H, NB_D
    r = rig("Staff_NoticeBoard", "NoticeBoard", "The staff room notice board on the east wall: 1000 x 700 cork in an "
            "aluminium frame on 20 mm battens, staff notices pinned round the two intel sheets (fire action, lunch "
            "orders, staff meeting, annual leave chart, a sticky note, a mug reminder, a takeaway menu; invented "
            "text). The rota and the closing checklist are their own models (cards with textures) at the JSON's places. "
            "Notice code from Batch03 SM_Prop_NoticeBoard_A, re-laid; pivot: the board's bottom centre on the wall",
            kind="hero")
    b = r.part("Board", note="battens, MDF back, cork face (front at y 0.05), frame, corner caps")
    yc = D
    with Frame(b):
        for xx in (-0.4, 0.4):
            bx(b, (xx - 0.02, 0.0, 0.05), (xx + 0.02, 0.02, H - 0.05), "Wood_Pine", bev=0.0, skip=("-y",))
        bx(b, (-0.48, 0.02, 0.02), (0.48, yc - 0.007, H - 0.02), PD, bev=0.0)
        bx(b, (-0.48, yc - 0.007, 0.02), (0.48, yc, H - 0.02), CORK, bev=0.0005)
        for (x0, x1, z0, z1) in ((-0.5, 0.5, 0.0, 0.022), (-0.5, 0.5, H - 0.022, H), (-0.5, -0.478, 0.022, H - 0.022),
                                 (0.478, 0.5, 0.022, H - 0.022)):
            bx(b, (x0, 0.02, z0), (x1, yc + 0.004, z1), AS, bev=0.0015)
    grid_cuts(b, zs=(0.15, 0.55), xs=(-0.3, 0.3))
    n = r.part("Notices", note="staff notices (fine print as ink lines)")
    pins = []
    t0 = 0.0003
    # board-local x: seen from the front the viewer's right is -x. The board hangs with yaw 270 (model +x = north):
    # the intel sheets are at board x -0.10 (rota, level z 8.0) and +0.20 (checklist, level z 8.3); keep them free.
    with Frame(n):
        fr = paper(n, -0.37, 0.43, 0.21, 0.297, 1.0, yc)          # fire action, A4, south end
        n.push(fr)
        bx(n, (-0.105, 0.098, t0), (0.105, 0.1485, t0 + 0.0001), SB, bev=0.0)
        n.pop()
        label(n, fr, "FIRE ACTION", 0.0, 0.1235, 0.026, t0 + 0.0001, 0.19, 0.035, slot=SB, ink=PW)
        label(n, fr, "IF YOU DISCOVER A FIRE", 0.0, 0.080, 0.0095, t0, 0.19, 0.012)
        ink_lines(n, fr, -0.09, 0.09, 0.064, 4, 0.0085, t0)
        label(n, fr, "EXIT: STAFF ROOM FIRE DOOR", 0.0, 0.020, 0.0085, t0, 0.19, 0.012)
        ink_lines(n, fr, -0.09, 0.09, 0.004, 5, 0.0085, t0)
        label(n, fr, "ASSEMBLY POINT: QUAY RAILINGS", 0.0, -0.058, 0.0075, t0, 0.195, 0.011)
        ink_lines(n, fr, -0.09, 0.07, -0.078, 3, 0.0085, t0)
        pins += [(fr, -0.09, 0.135), (fr, 0.09, 0.135)]
        fr = paper(n, -0.38, 0.13, 0.148, 0.105, -2.5, yc)          # lunch orders
        label(n, fr, "LUNCH ORDERS - FRIDAY", 0.0, 0.036, 0.0085, t0, 0.14, 0.012)
        n.push(fr)
        for i in range(5):
            v = 0.018 - i * 0.012
            bx(n, (-0.065, v - 0.0005, t0), (0.065, v + 0.0005, t0 + 0.0001), INK, bev=0.0)
            bx(n, (-0.065, v + 0.002, t0), (-0.02 + 0.01 * (i % 3), v + 0.0045, t0 + 0.0001), INK, bev=0.0)
        n.pop()
        pins += [(fr, 0.0, 0.045)]
        fr = paper(n, -0.10, 0.60, 0.148, 0.105, 0.8, yc)           # staff meeting, above the rota
        label(n, fr, "STAFF MEETING", 0.0, 0.032, 0.0125, t0, 0.14, 0.016)
        ink_lines(n, fr, -0.05, 0.05, 0.012, 1, 0.0085, t0, w=0.0025, ragged=False)
        ink_lines(n, fr, -0.06, 0.06, -0.008, 3, 0.0085, t0)
        pins += [(fr, -0.06, 0.044), (fr, 0.06, 0.044)]
        fr = paper(n, 0.21, 0.60, 0.148, 0.105, -1.0, yc)           # annual leave, above the checklist
        label(n, fr, "ANNUAL LEAVE 2026", 0.0, 0.040, 0.0085, t0, 0.14, 0.012)
        n.push(fr)
        for i in range(7):
            v = 0.026 - i * 0.0105
            bx(n, (-0.068, v - 0.0003, t0), (0.068, v + 0.0003, t0 + 0.0001), INK, bev=0.0)
        for j in range(13):
            u = -0.068 + j * (0.136 / 12)
            bx(n, (u - 0.0003, -0.037, t0), (u + 0.0003, 0.026, t0 + 0.0001), INK, bev=0.0)
        for (ci, ri, nn) in ((2, 1, 3), (6, 3, 2), (9, 0, 2), (4, 5, 4)):
            u0 = -0.068 + ci * (0.136 / 12)
            v0 = 0.026 - (ri + 1) * 0.0105
            bx(n, (u0 + 0.001, v0 + 0.0015, t0), (u0 + nn * (0.136 / 12) - 0.001, v0 + 0.009, t0 + 0.0001), SB, bev=0.0)
        n.pop()
        pins += [(fr, -0.065, 0.046), (fr, 0.065, 0.046)]
        fr = paper(n, 0.41, 0.45, 0.076, 0.076, 4.0, yc, t=0.0002, slot="Sign_Yellow")   # sticky note
        n.push(fr)
        for i, (a, b2) in enumerate(((-0.03, 0.02), (-0.03, 0.028), (-0.03, 0.005))):
            v = 0.02 - i * 0.014
            bx(n, (a, v - 0.0008, 0.0002), (b2, v + 0.0008, 0.0003), SB, bev=0.0)
        n.pop()
        fr = paper(n, 0.05, 0.10, 0.30, 0.055, -0.6, yc)            # mug strip, under the intel sheets
        label(n, fr, "PLEASE WASH YOUR OWN MUG", 0.0, 0.004, 0.017, t0, 0.29, 0.03)
        pins += [(fr, -0.14, 0.02), (fr, 0.14, 0.02)]
        fr = paper(n, 0.40, 0.18, 0.10, 0.21, 3.0, yc, t=0.0004)    # takeaway menu, folded leaflet
        label(n, fr, "PIZZA", 0.0, 0.08, 0.016, 0.0004, 0.09, 0.025, slot="Plastic_Red", ink=PW)
        ink_lines(n, fr, -0.04, 0.04, 0.05, 12, 0.009, 0.0004)
        pins += [(fr, 0.0, 0.095)]
        for i, (fr, u, v) in enumerate(pins):
            pin(n, fr, u, v, 0.0003, [PR, PW, PG, SB, PD][i % 5])
    wear_default(r, [dict(box=((-0.5, 0.0, 0.0), (0.5, 0.06, 0.03)), soft=0.02, r=0.3, edge=0.5, parts={"Board"})],
                 dust_top=H - 0.01, dust=0.6)
    r.solid = False
    return r


def intel_card(name, w, h, slot, role, pins_top=True, t=0.0004, flat=False):
    r = rig(name, name.split("_")[-1], role, lods=False)
    r.solid = False
    p = r.part("Sheet", note="the sheet; front face mapped 0..1 to its texture")
    with Frame(p):
        if flat:       # lying on a desk: top face up, text reading along +x, its top edge towards +y
            bx(p, (-w / 2, -h / 2, 0.0), (w / 2, h / 2, t), slot, bev=0.0)
        else:
            card_front(p, w, h, t, slot)
    r.card = ("Sheet", None, "z" if flat else "y")
    if flat:
        return r
    if pins_top:
        q = r.part("Pins", note="two drawing pins at the top corners")
        fr = S.frame((0.0, t, 0.0), (-1, 0, 0), (0, 0, 1))
        with Frame(q):
            for u in (-w / 2 + 0.015, w / 2 - 0.015):
                pin(q, fr, -u, h / 2 - 0.015, 0.0, PR)
    return r


def coat_hooks():
    r = rig("Staff_CoatHooks", "CoatHooks", "A beech hook rail on the north wall over the corner chair with a parka, a "
            "fleece and a striped scarf on its hooks")
    r.solid = False
    b = r.part("Rail")
    with Frame(b):
        bx(b, (-0.30, 0.0, 1.68), (0.30, 0.02, 1.77), "Wood_Beech", bev=0.004)
        for i in range(4):
            x = -0.22 + i * 0.147
            S.sweep(b, [(x, 0.02, 1.72), (x, 0.07, 1.72), (x, 0.085, 1.75)], S.circle(0.005, 6), BRASS, core=False)
        for x, slot, l, wd in ((-0.22, NYLON, 0.75, 0.40), (0.07, "Plastic_Mid", 0.55, 0.34)):
            S.sweep(b, [(x, 0.075, 1.73), (x, 0.11, 1.60), (x, 0.13, 1.40), (x, 0.13, 1.73 - l)],
                    [S.rounded_rect(0.06, 0.04, 0.015, 1), S.rounded_rect(wd, 0.12, 0.04, 2),
                     S.rounded_rect(wd + 0.03, 0.14, 0.05, 2), S.rounded_rect(wd + 0.04, 0.12, 0.05, 2)],
                    slot, up=(0, -1, 0), core=False)
        S.sweep(b, [(0.217, 0.08, 1.735), (0.21, 0.1, 1.5), (0.23, 0.1, 1.25)], S.rounded_rect(0.13, 0.012, 0.005, 1),
                "Fabric_Rug", up=(0, -1, 0), core=False)
    return r


def pedal_bin():
    r = rig("Staff_PedalBin", "PedalBin", "Stainless pedal bin under the table, lid ajar on a bin liner, a crisp "
            "packet and a tea bag wrapper visible", lods=False)
    r.solid = False
    b = r.part("Bin")
    with Frame(b):
        S.lathe(b, [(0.0, 0.01), (0.13, 0.01), (0.13, 0.40), (0.0, 0.40)], SS, segs=20)
        S.lathe(b, [(0.12, 0.0), (0.135, 0.0), (0.135, 0.02), (0.12, 0.02)], PD, segs=20)
        bx(b, (-0.04, 0.12, 0.0), (0.04, 0.2, 0.025), PD, bev=0.004)
        b.push(Matrix.Translation((0.0, -0.13, 0.40)) @ Matrix.Rotation(math.radians(-25), 4, "X"))
        S.lathe(b, [(0.0, 0.0), (0.133, 0.0), (0.133, 0.012), (0.1, 0.025), (0.0, 0.03)], SS, segs=20,
                at=Matrix.Translation((0.0, 0.13, 0.0)))
        b.pop()
        S.lathe(b, [(0.0, 0.33), (0.125, 0.40), (0.131, 0.41), (0.0, 0.36)], PD, segs=14)
        bx(b, (-0.05, -0.02, 0.38), (0.05, 0.05, 0.395), "Sign_Yellow", bev=0.004, core=False)
    return r


# ---------------------------------------------------------------- hall

def runner(L=2.8, W=0.8):
    r = rig("Hall_Runner", "Runner", "Hall carpet runner %.1f x %.1f m: navy border, madder field, worn pale down the "
            "middle where the round goes (8 mm, no collision)" % (L, W))
    r.solid = False
    r.floor_item = True
    b = r.part("Runner")
    with Frame(b):
        bx(b, (-W / 2, -L / 2, 0.0), (W / 2, L / 2, 0.007), "Fabric_Felt", bev=0.002, skip=("-z",))
        bx(b, (-W / 2 + 0.08, -L / 2 + 0.08, 0.007), (W / 2 - 0.08, L / 2 - 0.08, 0.0085), RUG, bev=0.0)
    wear_default(r, [dict(box=((-0.18, -L / 2, 0.0), (0.18, L / 2, 0.01)), soft=0.12, r=0.6)])
    return r


def first_aid():
    r = rig("Hall_FirstAid", "FirstAid", "Wall-mounted first-aid box: green steel box, white cross, hinged lid with "
            "a catch, a laminated list of contents beside it", lods=False)
    r.solid = False
    b = r.part("Box")
    with Frame(b):
        bx(b, (-0.17, 0.0, -0.13), (0.17, 0.11, 0.13), "Plastic_Green", bev=0.006)
        bx(b, (-0.025, 0.11, -0.08), (0.025, 0.1115, 0.08), PW, bev=0.0)
        bx(b, (-0.08, 0.11, -0.025), (0.08, 0.1115, 0.025), PW, bev=0.0)
        bx(b, (-0.02, 0.11, -0.13), (0.02, 0.12, -0.11), SS, bev=0.002, core=False)
        bx(b, (0.20, 0.0, -0.15), (0.35, 0.002, 0.06), PAPER, bev=0.0)
        for i in range(9):
            b.box((0.215, 0.002, 0.03 - i * 0.02), (0.30 - 0.02 * (i % 3), 0.0024, 0.033 - i * 0.02), INK, core=False)
    return r


def extinguisher():
    r = rig("Hall_Extinguisher", "Extinguisher", "Water fire extinguisher (9 l, red, cream band) on its wall bracket "
            "with the identification sign above; pivot: the wall face at floor level", lods=False)
    r.solid = False
    b = r.part("Unit")
    with Frame(b):
        bx(b, (-0.04, 0.0, 0.62), (0.04, 0.02, 0.70), SP, bev=0.002)
        S.lathe(b, [(0.0, 0.12), (0.075, 0.12), (0.08, 0.13), (0.08, 0.66), (0.06, 0.70), (0.02, 0.72), (0.0, 0.72)],
                "Plastic_Red", segs=16, at=at(0.0, 0.10, 0.0))
        S.lathe(b, [(0.081, 0.48), (0.083, 0.48), (0.083, 0.56), (0.081, 0.56)], PAPER, segs=16, at=at(0.0, 0.10, 0.0))
        bx(b, (-0.015, 0.085, 0.72), (0.015, 0.115, 0.78), PD, bev=0.003)
        bx(b, (-0.06, 0.09, 0.77), (0.04, 0.11, 0.785), PD, bev=0.002)
        cord(b, [(0.0, 0.12, 0.74), (0.05, 0.17, 0.70), (0.07, 0.18, 0.45)], r=0.008)
        bx(b, (-0.10, 0.0, 1.10), (0.10, 0.003, 1.40), "Plastic_Red", bev=0.0)
        bx(b, (-0.09, 0.003, 1.12), (0.09, 0.0034, 1.18), PW, bev=0.0)
    return r


def cupboard_tall():
    W, D, H = 0.90, 0.45, 1.90
    r = rig("Hall_Cupboard", "Cupboard", "Tall stationery cupboard in the hall: white melamine, two doors, a lock; "
            "archive boxes and a ream box on top")
    b = r.part("Carcass")
    with Frame(b):
        bx(b, (-W / 2, -D / 2, 0.0), (W / 2, D / 2 - 0.018, H), MELW, bev=0.002, skip=("-z",))
        for i in range(2):
            bx(b, (-0.38 + i * 0.4, -0.15, H), (-0.02 + i * 0.4, 0.15, H + 0.26 - 0.02 * i), "Paper_Label" if i else CARD,
               bev=0.003, core=False)
    for name, hx in (("Door_L", W / 2 - 0.002), ("Door_R", -W / 2 + 0.002)):
        p, (xa, xb), deg = door(r, name, hx, D / 2 - 0.018, 0.0, W / 2 - 0.004, max_deg=100.0)
        with Frame(p):
            bx(p, (xa, D / 2 - 0.018, 0.04), (xb, D / 2, H - 0.003), MELW, bev=0.0015)
            free = xa + 0.04 if hx > 0 else xb - 0.04
            bar_handle(p, free, 1.0, D / 2, 0.128, SS, d=0.010, stand=0.02, vertical=True)
            if hx < 0:
                p.cyl((free, D / 2, 1.15), (free, D / 2 + 0.004, 1.15), 0.009, SS, segs=10, core=False)
    wear_default(r, [dict(box=((-0.1, D / 2 - 0.02, 0.85), (0.1, D / 2 + 0.03, 1.2)), soft=0.06, r=0.3, g=0.6)],
                 dust_top=H - 0.002, dust=0.6)
    return r


def printer_stand():
    W, D, H = 0.60, 0.45, 0.65
    r = rig("Hall_Printer", "Printer", "Office laser printer on a steel stand with a shelf of paper reams, its lead "
            "and network cable to the wall")
    b = r.part("Unit")
    with Frame(b):
        for x in (-W / 2 + 0.02, W / 2 - 0.02):
            for y in (-D / 2 + 0.02, D / 2 - 0.02):
                bx(b, (x - 0.015, y - 0.015, 0.0), (x + 0.015, y + 0.015, H - 0.02), SP, bev=0.002, skip=("-z",))
        bx(b, (-W / 2, -D / 2, H - 0.02), (W / 2, D / 2, H), SP, bev=0.002)
        bx(b, (-W / 2 + 0.03, -D / 2 + 0.03, 0.15), (W / 2 - 0.03, D / 2 - 0.03, 0.165), SP, bev=0.001)
        for i in range(3):
            bx(b, (-0.25 + i * 0.17, -0.15, 0.165), (-0.1 + i * 0.17, 0.06, 0.165 + 0.05 + 0.002 * i),
               "Paper_Label" if i != 1 else "Sign_Blue", bev=0.002, core=False)
        z = H
        bx(b, (-0.21, -0.20, z), (0.21, 0.18, z + 0.28), PW, bev=0.012, seg=2)
        bx(b, (-0.18, 0.18, z + 0.03), (0.18, 0.22, z + 0.10), PM, bev=0.005)
        bx(b, (-0.17, -0.10, z + 0.28), (0.17, 0.12, z + 0.282), PD, bev=0.0)
        bx(b, (-0.11, -0.02, z + 0.282), (0.11, 0.10, z + 0.29), PAPER, bev=0.0)
        bx(b, (0.09, 0.13, z + 0.22), (0.19, 0.18, z + 0.27), PD, bev=0.004)
        cord(b, [(0.0, -0.2, z + 0.05), (0.0, -0.24, z + 0.02), (0.1, -0.23, 0.3)], r=0.003)
    return r


def registry():
    return [counter(), wall_cupboard(), kettle(), microwave(), wall_table(), stacking_chair(), locker_pair(),
            notice_board(),
            intel_card("Intel_Rota", 0.297, 0.21, "Paper_Rota", "The night rota (intel 'Rota'): A4 landscape, the "
                       "week's night guard shifts, his round in seven stops and his belt card; texture "
                       "T_L1_Upper_Rota_BC (invented names and times)"),
            intel_card("Intel_Checklist", 0.21, 0.297, "Paper_Checklist", "The closing checklist (intel 'Closing "
                       "Checklist', day only): A4 portrait, the four doors checked at closing, the two lamps left on, "
                       "the alarm code 2481; texture T_L1_Upper_Checklist_BC"),
            intel_card("Intel_SafeNote", 0.127, 0.076, "Paper_SafeNote", "The safe code note (intel 'Safe code "
                       "note'): a pale yellow 5 x 3 index card lying on the desk, the combination in the manager's "
                       "hand; texture T_L1_Upper_SafeNote_BC", pins_top=False, flat=True),
            coat_hooks(), pedal_bin(), runner(), first_aid(), extinguisher(), cupboard_tall(), printer_stand()]
