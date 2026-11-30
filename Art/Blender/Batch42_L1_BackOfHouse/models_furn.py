"""Batch42 furniture and props: back hall (packing bench, coat hooks, cleaner's cupboard, mop bucket, box stacks, sack
truck, notice board), strong room (shelving, ledger table, safe plinth), cellar (longspan racking with the crouch
bay, dust-sheeted display case and stand, old shop fittings, boiler, sump, crate, shelving, cobweb), utility (water
tank, workbench), under the basement stair (stepladder and tins)."""

import math

from mathutils import Matrix, Vector

from common42 import (AS, BEECH, CARD, CER, CHIP, CONC, COP, CORK, DUST, E_DIFF, E_RED, FF, FN, GV, INK, IRON, LAM,
                      MELW, PAPER, PD, PEG, PG, PINE, PM, PR, PW, PWA, RED, RGRIP, S, SAFE, SB, SP, SS, SY, TPD, TPL,
                      WEB, Frame, angle_upright, archive, at, bx, carton, grid_cuts, inst, knob, label, light, new_rig,
                      pipe, wear_rules)
from models_fit import prism_y


# ---------------------------------------------------------------- back hall

def packing_bench():
    W, D, H = 1.8, 0.7, 0.9
    r = new_rig("SM_L1_Back_PackingBench_A",
                "Packing bench of the back hall: grey laminate top on a light grey steel frame, a slatted pine "
                "undershelf of flat cartons, a wall shelf at 1.55 m (fixed to the wall) with boxes and bubble wrap; on "
                "the top a brown paper roll on its holder, a tape gun, a parcel scale, padded bags and a half-packed "
                "box. Pivot: plan centre on the floor, back to the wall", kind="hero")
    f = r.part("Bench")
    yb, yf = -D / 2, D / 2
    with Frame(f):
        bx(f, (-W / 2, yb, H - 0.03), (W / 2, yf, H), LAM, bev=0.002)
        for x in (-W / 2 + 0.02, W / 2 - 0.06):
            for y in (yb + 0.02, yf - 0.06):
                bx(f, (x, y, 0.0), (x + 0.04, y + 0.04, H - 0.03), PEG, bev=0.002, skip=("-z",))
        for y in (yb + 0.02, yf - 0.06):
            bx(f, (-W / 2 + 0.06, y, H - 0.09), (W / 2 - 0.06, y + 0.04, H - 0.03), PEG, bev=0.002)
        for i in range(7):
            x0 = -W / 2 + 0.07 + i * 0.237
            bx(f, (x0, yb + 0.04, 0.16), (x0 + 0.2, yf - 0.04, 0.18), PINE, bev=0.002)
        for y in (yb + 0.02, yf - 0.06):
            bx(f, (-W / 2 + 0.06, y, 0.12), (W / 2 - 0.06, y + 0.04, 0.16), PEG, bev=0.002)
        # wall shelf
        bx(f, (-0.85, yb, 1.53), (0.85, yb + 0.3, 1.555), PINE, bev=0.002)
        for x in (-0.7, 0.7):
            bx(f, (x - 0.015, yb, 1.33), (x + 0.015, yb + 0.004, 1.53), GV, bev=0.0)
            bx(f, (x - 0.015, yb, 1.51), (x + 0.015, yb + 0.27, 1.53), GV, bev=0.0)
    s = r.part("Kit", note="what is on and under the bench")
    with Frame(s):
        T = H
        for i in range(6):
            bx(s, (-0.8, yb + 0.06 + i * 0.002, 0.18 + i * 0.012), (-0.1, yf - 0.08, 0.18 + (i + 1) * 0.012 - 0.001),
               CARD, bev=0.0)
        carton(s, 0.05, yb + 0.08, 0.18, 0.5, yf - 0.1, 0.5)
        carton(s, 0.55, yb + 0.1, 0.18, 0.82, yf - 0.12, 0.38)
        # paper roll holder at the back left
        for x in (-0.82, -0.28):
            bx(s, (x - 0.01, yb + 0.03, T), (x + 0.01, yb + 0.07, T + 0.16), GV, bev=0.001)
        s.cyl((-0.82, yb + 0.06, T + 0.12), (-0.28, yb + 0.06, T + 0.12), 0.055, CARD, segs=14)
        s.cyl((-0.84, yb + 0.06, T + 0.12), (-0.26, yb + 0.06, T + 0.12), 0.012, GV, segs=8, core=False)
        bx(s, (-0.8, yb + 0.06, T + 0.002), (-0.3, yb + 0.30, T + 0.003), CARD, bev=0.0)
        # half-packed box with flaps open
        x0, x1, y0, y1, z1 = -0.15, 0.25, -0.12, 0.18, T + 0.25
        bx(s, (x0, y0, T), (x1, y0 + 0.004, z1), CARD, bev=0.0)
        bx(s, (x0, y1 - 0.004, T), (x1, y1, z1), CARD, bev=0.0)
        bx(s, (x0, y0, T), (x0 + 0.004, y1, z1), CARD, bev=0.0)
        bx(s, (x1 - 0.004, y0, T), (x1, y1, z1), CARD, bev=0.0)
        bx(s, (x0 + 0.004, y0 + 0.004, T), (x1 - 0.004, y1 - 0.004, T + 0.004), CARD, bev=0.0)
        S.plate(s, [(x0, y1), (x1, y1), (x1, y1 + 0.003), (x0, y1 + 0.003)], z1 - 0.003, z1, CARD,
                at=Matrix.Translation((0, 0, 0)))
        s.push(Matrix.Translation((0, y1, z1)) @ Matrix.Rotation(math.radians(-60), 4, "X") @
               Matrix.Translation((0, -y1, -z1)))
        bx(s, (x0, y1, z1 - 0.003), (x1, y1 + 0.14, z1), CARD, bev=0.0)
        s.pop()
        bx(s, (x0 + 0.02, y0 + 0.02, T + 0.004), (x1 - 0.02, y1 - 0.02, T + 0.12), PWA, bev=0.02)
        # parcel scale
        bx(s, (0.45, -0.1, T), (0.75, 0.2, T + 0.035), PD, bev=0.004)
        bx(s, (0.46, -0.09, T + 0.035), (0.74, 0.19, T + 0.042), SS, bev=0.002)
        bx(s, (0.56, 0.2, T + 0.006), (0.66, 0.202, T + 0.03), PG, bev=0.0)
        # padded bags and the tape gun
        for i in range(4):
            bx(s, (0.35 + i * 0.004, -0.33, T + i * 0.006), (0.62, -0.13, T + (i + 1) * 0.006 - 0.0005), SY, bev=0.002)
        bx(s, (-0.48, 0.05, T), (-0.36, 0.09, T + 0.09), RED, bev=0.006)
        s.cyl((-0.42, 0.04, T + 0.07), (-0.42, 0.1, T + 0.07), 0.045, PM, segs=12)
        bx(s, (-0.45, 0.07, T + 0.09), (-0.35, 0.08, T + 0.14), RED, bev=0.004)
        # wall shelf contents
        carton(s, -0.8, yb + 0.02, 1.555, -0.42, yb + 0.28, 1.80)
        carton(s, -0.38, yb + 0.02, 1.555, -0.06, yb + 0.26, 1.74)
        s.cyl((0.0, yb + 0.15, 1.555 + 0.13), (0.55, yb + 0.15, 1.555 + 0.13), 0.13, PWA, segs=14, core=False)
        for i in range(3):
            bx(s, (0.6 + i * 0.07, yb + 0.03, 1.555), (0.66 + i * 0.07, yb + 0.25, 1.555 + 0.22), PAPER, bev=0.002)
    grid_cuts(f, xs=(-0.6, 0.0, 0.6), ys=(0.2,))
    r.wear = wear_rules([dict(box=((-W / 2, yf - 0.05, H - 0.04), (W / 2, yf + 0.01, H + 0.001)), soft=0.02, r=0.6,
                               g=0.5, edge=0.6, parts={"Bench"}),
                         dict(box=((-0.5, -0.2, H - 0.001), (0.5, yf, H + 0.001)), soft=0.2, g=0.4, r=0.2,
                              parts={"Bench"}),
                         dict(box=((-W / 2, yb, 0.0), (W / 2, yf + 0.01, 0.2)), soft=0.05, r=0.7, edge=0.5,
                              parts={"Bench"})],
                        dust_above=1.5, dust=0.5)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    inst(r, "Back Hall", (5.2, 0.0, 8.95), 180.0, solid=True, note="north wall; the plan's packing bench")
    return r


def _coat(p, cx, yb, ztop, zhem, w, d, slot, sleeve=True):
    pts = [(cx, yb + d / 2 + 0.01, ztop), (cx, yb + d / 2 + 0.01, ztop - 0.12), (cx, yb + d / 2 + 0.01, ztop - 0.35),
           (cx, yb + d / 2 + 0.01, zhem)]
    secs = [S.rounded_rect(0.12, 0.06, 0.025, seg=2), S.rounded_rect(w, d, 0.05, seg=2),
            S.rounded_rect(w * 0.92, d * 1.05, 0.05, seg=2), S.rounded_rect(w * 1.05, d * 0.9, 0.04, seg=2)]
    S.sweep(p, pts, secs, slot, up=(0, 1, 0), core=False)
    if sleeve:
        for s in (-1, 1):
            p.cyl((cx + s * (w / 2 - 0.01), yb + d / 2 + 0.01, ztop - 0.13),
                  (cx + s * (w / 2 + 0.005), yb + d / 2 + 0.03, zhem + 0.18), 0.045, slot, segs=8, core=False)


def coat_hooks():
    r = new_rig("SM_L1_Back_CoatHooks_A",
                "Staff coat hooks: a painted board with five double hooks at 1.7 m on the wall, two winter coats, a "
                "hi-vis vest and a shoulder bag hanging, a boot tray with wellingtons below. Pivot: wall face at "
                "floor level")
    b = r.part("Hooks")
    with Frame(b):
        bx(b, (-0.5, 0.0, 1.64), (0.5, 0.022, 1.74), TPL, bev=0.003)
        for i in range(5):
            x = -0.4 + i * 0.2
            b.cyl((x, 0.022, 1.70), (x, 0.06, 1.70), 0.006, SS, segs=8, core=False)
            b.cyl((x, 0.06, 1.70), (x, 0.065, 1.73), 0.006, SS, segs=8, core=False)
    c = r.part("Coats")
    with Frame(c):
        _coat(c, -0.4, 0.02, 1.70, 0.86, 0.46, 0.21, FN)
        _coat(c, -0.2, 0.05, 1.69, 0.95, 0.42, 0.19, "Fabric_Lining")
        _coat(c, 0.2, 0.03, 1.70, 1.18, 0.40, 0.06, SY, sleeve=False)
        c.cyl((0.4, 0.06, 1.70), (0.36, 0.06, 1.25), 0.008, PD, segs=6, core=False)
        bx(c, (0.25, 0.03, 0.95), (0.47, 0.13, 1.25), PD, bev=0.02)
        bx(c, (-0.42, 0.03, 0.0), (0.18, 0.37, 0.025), PD, bev=0.003, skip=("-z",))
        for x in (-0.3, -0.18):
            bx(c, (x, 0.08, 0.025), (x + 0.1, 0.32, 0.06), PD, bev=0.02)
            c.cyl((x + 0.05, 0.12, 0.06), (x + 0.05, 0.12, 0.38), 0.05, PD, segs=10, core=False)
    r.wear = wear_rules([dict(box=((-0.5, 0.0, 0.0), (0.2, 0.4, 0.2)), soft=0.05, r=0.8, parts={"Coats"}),
                         dict(box=((-0.5, 0.02, 1.64), (0.5, 0.03, 1.74)), soft=0.02, r=0.4, g=0.4, edge=0.6)])
    inst(r, "Back Hall", (6.75, 0.0, 9.3), 180.0, solid=False, note="north wall between bench and cupboard")
    return r


def cleaner_cupboard():
    W, D, H = 0.6, 0.6, 1.9
    r = new_rig("SM_L1_Back_CleanerCupboard_A",
                "Cleaner's cupboard: a full-height white melamine cupboard with one door, a turn knob and a hand-written "
                "label; kick plinth. Pivot: plan centre on the floor, back to the wall")
    b = r.part("Body")
    with Frame(b):
        bx(b, (-W / 2, -D / 2, 0.0), (-W / 2 + 0.018, D / 2, H), MELW, bev=0.0015, skip=("-z",))
        bx(b, (W / 2 - 0.018, -D / 2, 0.0), (W / 2, D / 2, H), MELW, bev=0.0015, skip=("-z",))
        bx(b, (-W / 2 + 0.018, -D / 2, 0.0), (W / 2 - 0.018, -D / 2 + 0.01, H), MELW, bev=0.0, skip=("-z",))
        bx(b, (-W / 2 + 0.018, -D / 2, H - 0.018), (W / 2 - 0.018, D / 2, H), MELW, bev=0.0015)
        bx(b, (-W / 2 + 0.018, D / 2 - 0.07, 0.0), (W / 2 - 0.018, D / 2 - 0.05, 0.08), PD, bev=0.0, skip=("-z",))
        bx(b, (-W / 2 + 0.018, -D / 2 + 0.01, 0.08), (W / 2 - 0.018, D / 2 - 0.05, 0.098), MELW, bev=0.0)
        bx(b, (-W / 2 + 0.002, D / 2, 0.1), (W / 2 - 0.002, D / 2 + 0.018, H - 0.002), MELW, bev=0.0015)
        knob(b, -W / 2 + 0.06, 1.05, D / 2 + 0.018, d=0.03, h=0.025, slot=SS)
        bx(b, (-0.08, D / 2 + 0.018, 1.45), (0.08, D / 2 + 0.0185, 1.53), PAPER, bev=0.0, core=False)
        label(b, "CLEANER", (0.0, D / 2 + 0.0185, 1.49), (0, 1, 0), (0, 0, 1), 0.02, 0.15, 0.05, slot=PAPER, ink=SB)
    grid_cuts(b, zs=(0.25, 0.9, 1.2), xs=(-0.2,))
    r.wear = wear_rules([dict(box=((-W / 2, D / 2, 0.9), (-W / 2 + 0.15, D / 2 + 0.02, 1.2)), soft=0.08, r=0.5,
                               g=0.6),
                         dict(box=((-W / 2, D / 2 - 0.08, 0.0), (W / 2, D / 2 + 0.02, 0.3)), soft=0.06, r=0.8)],
                        dust_above=H - 0.01, dust=0.8)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2 + 0.018, H))
    inst(r, "Back Hall", (8.0, 0.0, 9.0), 180.0, solid=True, note="north-east corner")
    return r


def mop_bucket():
    r = new_rig("SM_L1_Back_MopBucket_A",
                "Mop and bucket: a yellow plastic mop bucket on four castors with its grey wringer, a cotton mop "
                "standing in it, the handle leaning back against the wall. Pivot: bucket centre on the floor")
    b = r.part("Bucket")
    with Frame(b):
        S.plate(b, S.rounded_rect(0.40, 0.28, 0.06, seg=3), 0.04, 0.06, SY, chamfer=0.003)
        S.lathe(b, [(0.0, 0.06), (0.12, 0.06), (0.15, 0.30), (0.14, 0.30), (0.11, 0.075), (0.0, 0.075)], SY, segs=16,
                at=Matrix.Translation((-0.06, 0.0, 0.0)))
        bx(b, (0.06, -0.1, 0.06), (0.19, 0.1, 0.34), PM, bev=0.01)
        for x in (-0.16, 0.16):
            for y in (-0.1, 0.1):
                b.cyl((x, y - 0.015, 0.02), (x, y + 0.015, 0.02), 0.02, PD, segs=8, core=False)
        b.cyl((-0.06, -0.15, 0.30), (-0.06, 0.15, 0.30), 0.004, GV, segs=6, core=False)
    m = r.part("Mop")
    with Frame(m):
        top = (-0.06, -0.15, 1.30)
        m.cyl((-0.06, -0.02, 0.16), top, 0.012, AS, segs=8, core=False)
        for i in range(10):
            a = 2 * math.pi * i / 10
            m.cyl((-0.06, -0.02, 0.2), (-0.06 + 0.07 * math.cos(a), -0.02 + 0.07 * math.sin(a), 0.09), 0.012, DUST,
                  segs=5, core=False)
        m.cyl((-0.06, -0.15 * 1.0, 1.30), (-0.06, -0.153, 1.34), 0.015, PR, segs=8, core=False)
    r.wear = wear_rules([dict(box=((-0.25, -0.2, 0.0), (0.25, 0.2, 0.12)), soft=0.05, r=0.7),
                         dict(box=((-0.2, -0.2, 0.0), (0.1, 0.2, 0.3)), soft=0.05, r=0.6, parts={"Mop"})])
    r.lods = False
    inst(r, "Back Hall", (7.45, 0.0, 8.97), 180.0, solid=False, note="beside the cleaner's cupboard")
    return r


def box_stack_a():
    r = new_rig("SM_L1_Back_BoxStack_A",
                "Delivery boxes: a stack of taped cartons, three high, labelled and scuffed at the corners. Pivot: plan "
                "centre on the floor")
    s = r.part("Stack")
    with Frame(s):
        carton(s, -0.40, -0.30, 0.0, 0.20, 0.10, 0.40)
        carton(s, 0.20, -0.28, 0.0, 0.40, 0.12, 0.32)
        carton(s, -0.38, -0.28, 0.40, 0.18, 0.12, 0.72)
        carton(s, 0.0, 0.12, 0.0, 0.40, 0.30, 0.25)
        carton(s, -0.40, 0.10, 0.0, -0.02, 0.30, 0.45)
        carton(s, -0.33, -0.25, 0.72, 0.12, 0.10, 1.0)
        for (x, y, z) in ((-0.1, 0.10, 0.2), (0.3, 0.12, 0.16), (-0.1, 0.10, 0.56)):
            bx(s, (x - 0.06, y, z - 0.04), (x + 0.06, y + 0.0004, z + 0.04), PAPER, bev=0.0, core=False)
    r.wear = wear_rules([dict(box=((-0.4, -0.3, 0.0), (0.4, 0.3, 1.0)), soft=0.01, r=0.5, edge=0.9, vary=0.7)],
                        dust_above=0.2, dust=0.35, damp_below=0.12, damp=0.4)
    r.footprint = ((-0.4, -0.3, 0.0), (0.4, 0.3, 1.0))
    inst(r, "Back Hall", (4.1, 0.0, 6.52), 90.0, solid=True, note="south-west corner, today's deliveries")
    inst(r, "Cellar", (6.3, -2.6, 4.05), 0.0, solid=True, note="south wall, old stock")
    return r


def box_stack_b():
    r = new_rig("SM_L1_Back_BoxStack_B",
                "Delivery boxes, low: two cartons and a stack of flattened ones on a carton. Pivot: plan centre")
    s = r.part("Stack")
    with Frame(s):
        carton(s, -0.35, -0.25, 0.0, 0.10, 0.25, 0.34)
        carton(s, 0.12, -0.22, 0.0, 0.35, 0.20, 0.28)
        for i in range(5):
            bx(s, (-0.33 + i * 0.004, -0.24, 0.34 + i * 0.008), (0.08, 0.22 - i * 0.004, 0.34 + (i + 1) * 0.008 - 0.0005),
               CARD, bev=0.0)
        carton(s, 0.12, -0.20, 0.28, 0.33, 0.12, 0.5)
    r.wear = wear_rules([dict(box=((-0.35, -0.25, 0.0), (0.35, 0.25, 0.6)), soft=0.01, r=0.45, edge=0.9, vary=0.7)],
                        dust_above=0.2, dust=0.35, damp_below=0.12, damp=0.4)
    r.footprint = ((-0.35, -0.25, 0.0), (0.35, 0.25, 0.5))
    inst(r, "Back Hall", (4.85, 0.0, 6.4), 0.0, solid=True)
    inst(r, "Cellar", (6.5, -2.6, 5.3), 0.0, solid=True)
    return r


def sack_truck():
    r = new_rig("SM_L1_Back_SackTruck_A",
                "Sack truck: a grey steel two-wheeled hand truck with a toe plate and rubber tyres, parked leaning back "
                "against the wall. Pivot: between the wheels on the floor")
    f = r.part("Truck")
    lean = math.radians(14)
    with Frame(f, Matrix.Rotation(lean, 4, "X")):
        for x in (-0.2, 0.2):
            f.cyl((x, 0.0, 0.1), (x, 0.0, 1.22), 0.014, SP, segs=8, core=False)
        f.cyl((-0.2, 0.0, 1.22), (-0.2, -0.08, 1.3), 0.014, SP, segs=8, core=False)
        f.cyl((0.2, 0.0, 1.22), (0.2, -0.08, 1.3), 0.014, SP, segs=8, core=False)
        f.cyl((-0.2, -0.08, 1.3), (0.2, -0.08, 1.3), 0.016, RGRIP, segs=8, core=False)
        for z in (0.45, 0.8):
            f.cyl((-0.2, 0.0, z), (0.2, 0.0, z), 0.01, SP, segs=6, core=False)
        bx(f, (-0.18, 0.0, 0.04), (0.18, 0.22, 0.05), SP, bev=0.002)
    w = r.part("Wheels")
    with Frame(w):
        for x in (-0.24, 0.24):
            w.cyl((x - 0.03, -0.1, 0.1), (x + 0.03, -0.1, 0.1), 0.1, RGRIP, segs=14, core=False)
        w.cyl((-0.27, -0.1, 0.1), (0.27, -0.1, 0.1), 0.01, SP, segs=6, core=False)
    r.wear = wear_rules([dict(box=((-0.25, -0.2, 0.0), (0.25, 0.3, 0.15)), soft=0.05, r=0.7, edge=0.5),
                         dict(box=((-0.25, -0.4, 1.2), (0.25, 0.1, 1.4)), soft=0.05, g=0.7)])
    r.lods = False
    inst(r, "Back Hall", (5.55, 0.0, 6.42), 0.0, solid=False, note="leaning back against the south wall")
    return r


def notice_board():
    W, H, D = 0.9, 0.6, 0.03
    r = new_rig("SM_L1_Back_NoticeBoard_A",
                "Staff notice board (Batch03's board, re-dressed for the back hall): cork in an aluminium frame at 1.15 "
                "to 1.75 m, pinned notices with invented wording (deliveries, staff meeting, holiday chart, a sticky "
                "note, a parcel log), headings as geometry, fine print as ink lines. Pivot: wall face at floor level")
    b = r.part("Board")
    Z0 = 1.15
    with Frame(b):
        bx(b, (-W / 2 + 0.02, 0.0, Z0 + 0.02), (W / 2 - 0.02, D - 0.01, Z0 + H - 0.02), PD, bev=0.0, skip=("-y",))
        bx(b, (-W / 2 + 0.02, D - 0.01, Z0 + 0.02), (W / 2 - 0.02, D - 0.003, Z0 + H - 0.02), CORK, bev=0.0005)
        for (x0, x1, z0, z1) in ((-W / 2, W / 2, 0.0, 0.022), (-W / 2, W / 2, H - 0.022, H),
                                 (-W / 2, -W / 2 + 0.022, 0.022, H - 0.022), (W / 2 - 0.022, W / 2, 0.022, H - 0.022)):
            bx(b, (x0, 0.0, Z0 + z0), (x1, D, Z0 + z1), AS, bev=0.0015, skip=("-y",))
    n = r.part("Notices")
    yc = D - 0.003
    sheets = [(-0.27, 1.55, 0.21, 0.297, 1.5, "DELIVERIES", SB), (0.0, 1.6, 0.148, 0.105, -2.0, "STAFF MEETING", None),
              (0.25, 1.48, 0.21, 0.15, 0.8, "HOLIDAYS 2026", None), (0.03, 1.36, 0.148, 0.105, -1.0, "PARCEL LOG", None),
              (0.33, 1.28, 0.076, 0.076, 4.0, None, None)]
    with Frame(n):
        for (cx, cz, w, h, rot, head, band) in sheets:
            # sheet as a thin box in the board plane (rotation about y)
            n.push(Matrix.Translation((cx, yc, cz)) @ Matrix.Rotation(math.radians(rot), 4, "Y"))
            slot = SY if head is None else PAPER
            bx(n, (-w / 2, 0.0, -h / 2), (w / 2, 0.0004, h / 2), slot, bev=0.0)
            if band:
                bx(n, (-w / 2, 0.0004, h / 2 - 0.04), (w / 2, 0.0005, h / 2), band, bev=0.0)
            if head:
                label(n, head, (0.0, 0.0005, h / 2 - 0.02), (0, 1, 0), (0, 0, 1), 0.014, w - 0.02, 0.025,
                      slot=band or PAPER, ink=PW if band else INK)
                for i in range(int((h - 0.05) / 0.012)):
                    zl = h / 2 - 0.045 - i * 0.012
                    bx(n, (-w / 2 + 0.012, 0.0004, zl), (w / 2 - 0.012 - 0.03 * (i % 3), 0.0005, zl + 0.0015), INK,
                       bev=0.0, core=False)
            n.cyl((0.0, 0.0004, h / 2 - 0.008), (0.0, 0.008, h / 2 - 0.008), 0.004, PR, segs=6, core=False)
            n.pop()
    r.wear = wear_rules([dict(box=((-W / 2, 0.0, Z0), (W / 2, D, Z0 + 0.03)), soft=0.02, r=0.3, edge=0.5,
                               parts={"Board"})], dust_above=Z0 + H - 0.01, dust=0.6)
    inst(r, "Back Hall", (3.7, 0.0, 7.9), 90.0, note="west wall, above the radiator")
    return r


# ---------------------------------------------------------------- strong room

def strong_shelving():
    L, D, H = 1.8, 0.5, 2.0
    r = new_rig("SM_L1_Back_Shelving_Strong_A",
                "Strong room shelving (Batch03's boltless galvanised shelving, 1800 x 500 x 2000): four angle uprights, "
                "five shelves (0.08, 0.45, 0.9, 1.35, 1.8 m), X bracing; grey stock trays, ring and pendant boxes, "
                "archive boxes and envelopes on every board but the 0.9 m board, which is left clear for the gold bar "
                "case and the two watch boxes (level loot). Pivot: plan centre on the floor, back to the wall",
                kind="hero")
    f = r.part("Frame")
    tops = [0.08, 0.45, 0.9, 1.35, 1.8]
    with Frame(f):
        for (x, sx) in ((-L / 2, 1), (L / 2, -1)):
            for (y, sy) in ((-D / 2, 1), (D / 2, -1)):
                angle_upright(f, x, y, sx, sy, 0.012, H)
                xa, xb = sorted([x, x + sx * 0.038])
                ya, yb = sorted([y, y + sy * 0.038])
                bx(f, (xa, ya, 0.0), (xb, yb, 0.012), PD, bev=0.002, skip=("-z",))
        for zt in tops:
            bx(f, (-L / 2 + 0.003, -D / 2 + 0.003, zt - 0.0012), (L / 2 - 0.003, D / 2 - 0.003, zt), GV, bev=0.0)
            for (y0, y1) in ((-D / 2 + 0.0025, -D / 2 + 0.004), (D / 2 - 0.004, D / 2 - 0.0025)):
                bx(f, (-L / 2 + 0.0025, y0, zt - 0.03), (L / 2 - 0.0025, y1, zt), GV, bev=0.0)
            for (x0, x1) in ((-L / 2 + 0.0025, -L / 2 + 0.004), (L / 2 - 0.004, L / 2 - 0.0025)):
                bx(f, (x0, -D / 2 + 0.004, zt - 0.03), (x1, D / 2 - 0.004, zt), GV, bev=0.0)
        for (z0, z1) in ((0.08, 0.9), (0.9, 1.8)):
            for s in (1, -1):
                f.bar((-L / 2 + 0.03, -D / 2 + 0.001, z0 if s > 0 else z1),
                      (L / 2 - 0.03, -D / 2 + 0.001, z1 if s > 0 else z0), 0.025, 0.0016, GV, up=(0, 1, 0))
    grid_cuts(f, xs=(-0.6, 0.0, 0.6))
    s = r.part("Stock")
    with Frame(s):
        for i in range(4):
            x0 = -0.86 + i * 0.43
            for k in range(3):
                z = 1.35 + k * 0.05
                bx(s, (x0, -0.2, z), (x0 + 0.4, 0.2, z + 0.045), PM, bev=0.004)
                bx(s, (x0 + 0.02, -0.18, z + 0.045 - 0.006), (x0 + 0.38, 0.18, z + 0.045 - 0.001), FF, bev=0.0,
                   core=False)
        for i, (a, b2, word) in enumerate(((-0.86, -0.5, "VALUATIONS"), (-0.46, -0.1, "REPAIRS"),
                                           (-0.06, 0.3, "INSURANCE"), (0.34, 0.7, "CERTIFICATES"))):
            bx(s, (a, -0.21, 1.8), (b2, 0.15, 1.8 + 0.16), CARD, bev=0.002)
            label(s, word, ((a + b2) / 2, 0.15, 1.8 + 0.09), (0, 1, 0), (0, 0, 1), 0.016, b2 - a - 0.04, 0.03, PAPER)
        for i in range(8):
            x0 = -0.85 + i * 0.11
            bx(s, (x0, -0.15, 0.45), (x0 + 0.09, 0.1, 0.45 + 0.06 + 0.02 * (i % 3)), "Fabric_Velvet" if i % 2 else PD,
               bev=0.004)
        carton(s, 0.1, -0.21, 0.45, 0.5, 0.17, 0.45 + 0.28)
        carton(s, 0.55, -0.21, 0.45, 0.86, 0.12, 0.45 + 0.22)
        carton(s, -0.85, -0.21, 0.08, -0.3, 0.2, 0.08 + 0.32)
        carton(s, -0.25, -0.21, 0.08, 0.25, 0.2, 0.08 + 0.3)
        archive(s, 0.35, -0.2, 0.08, 0.8, 0.18, 0.08 + 0.3)
    r.wear = wear_rules([dict(box=((-L / 2, D / 2 - 0.04, 0.0), (L / 2, D / 2 + 0.01, H)), soft=0.02, r=0.4, edge=0.9,
                               parts={"Frame"}),
                         dict(box=((-L / 2, -D / 2, 0.0), (L / 2, D / 2 + 0.01, 0.15)), soft=0.05, r=0.6, edge=0.4,
                              parts={"Frame"})],
                        dust_above=1.9, dust=0.5)
    r.footprint = ((-L / 2, -D / 2, 0.0), (L / 2, D / 2, H))
    inst(r, "Strong Room", (12.45, 0.0, 7.35), 270.0, solid=True, note="east wall shelf; 0.9 m board holds the loot")
    return r


def ledger_table():
    W, D, H = 0.7, 0.45, 0.75
    r = new_rig("SM_L1_Back_LedgerTable_A",
                "Strong room table: a small steel-framed table with a beech top; the stock ledger open on it, a pen, a "
                "jeweller's digital scale with its draught cover, a loupe and a tray of tags; a stool under it. Pivot: "
                "plan centre on the floor, back to the wall")
    t = r.part("Table")
    with Frame(t):
        bx(t, (-W / 2, -D / 2, H - 0.025), (W / 2, D / 2, H), BEECH, bev=0.002)
        for x in (-W / 2 + 0.02, W / 2 - 0.045):
            for y in (-D / 2 + 0.02, D / 2 - 0.045):
                bx(t, (x, y, 0.0), (x + 0.025, y + 0.025, H - 0.025), SP, bev=0.002, skip=("-z",))
        bx(t, (-W / 2 + 0.02, -D / 2 + 0.02, H - 0.08), (W / 2 - 0.02, -D / 2 + 0.035, H - 0.025), SP, bev=0.0)
        S.lathe(t, [(0.0, 0.0), (0.02, 0.0), (0.02, 0.45), (0.15, 0.45), (0.15, 0.48), (0.0, 0.48)], SP, segs=12,
                at=Matrix.Translation((0.1, 0.05, 0.0)))
    k = r.part("Kit")
    with Frame(k):
        T = H
        bx(k, (-0.32, -0.12, T), (0.0, 0.13, T + 0.006), FF, bev=0.001)
        bx(k, (-0.31, -0.115, T + 0.006), (-0.163, 0.125, T + 0.022), PAPER, bev=0.002)
        bx(k, (-0.157, -0.115, T + 0.006), (-0.01, 0.125, T + 0.02), PAPER, bev=0.002)
        for i in range(12):
            for (x0, x1) in ((-0.30, -0.175), (-0.145, -0.02)):
                bx(k, (x0, 0.1 - i * 0.017, T + 0.0205), (x1 - 0.02 * (i % 3), 0.1 - i * 0.017 + 0.0012, T + 0.0225),
                   INK, bev=0.0, core=False)
        k.cyl((-0.12, -0.08, T + 0.023), (0.02, -0.03, T + 0.03), 0.004, PD, segs=6, core=False)
        bx(k, (0.08, -0.1, T), (0.26, 0.1, T + 0.05), PD, bev=0.004)
        bx(k, (0.10, -0.1, T + 0.012), (0.24, -0.101, T + 0.035), PG, bev=0.0)
        k.cyl((0.17, 0.02, T + 0.05), (0.17, 0.02, T + 0.056), 0.045, SS, segs=16)
        bx(k, (0.09, -0.06, T + 0.05), (0.25, 0.1, T + 0.051), "Glass_Laminated", bev=0.0, core=False)
        for (a0, b0, a1, b1) in ((0.09, -0.06, 0.092, 0.1), (0.248, -0.06, 0.25, 0.1)):
            bx(k, (a0, b0, T + 0.05), (a1, b1, T + 0.15), "Glass_Laminated", bev=0.0, core=False)
        bx(k, (0.09, 0.098, T + 0.05), (0.25, 0.1, T + 0.15), "Glass_Laminated", bev=0.0, core=False)
        bx(k, (0.09, -0.06, T + 0.148), (0.25, 0.1, T + 0.15), "Glass_Laminated", bev=0.0, core=False)
        k.cyl((0.28, 0.15, T), (0.28, 0.15, T + 0.02), 0.015, PD, segs=10)
        bx(k, (-0.32, 0.15, T), (-0.18, 0.21, T + 0.02), PM, bev=0.003)
    r.wear = wear_rules([dict(box=((-W / 2, D / 2 - 0.05, H - 0.03), (W / 2, D / 2 + 0.01, H + 0.001)), soft=0.03,
                               r=0.5, g=0.6, edge=0.6, parts={"Table"}),
                         dict(box=((-W / 2, -D / 2, 0.0), (W / 2, D / 2, 0.12)), soft=0.04, r=0.6, parts={"Table"})])
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    inst(r, "Strong Room", (11.8, 0.0, 6.33), 0.0, solid=True, note="south-west corner, out of the safe door's swing")
    return r


def safe_plinth():
    r = new_rig("SM_L1_Back_SafePlinth_A",
                "Safe anchoring: a 12 mm steel flat-bar kerb frame round the safe's 750 x 630 base (5 mm clear of it, "
                "so the safe still stands on the floor at y 0 as the JSON says), four corner plates with M16 "
                "expansion anchors, hex nuts and washers, grout and dust at the foot. Pivot: the safe's pivot")
    p = r.part("Frame")
    hx, hy, gap, w, t = 0.375, 0.315, 0.005, 0.07, 0.012
    with Frame(p):
        ix, iy = hx + gap, hy + gap
        ox, oy = ix + w, iy + w
        bx(p, (-ox, -oy, 0.0), (ox, -iy, t), SAFE, bev=0.002, skip=("-z",))
        bx(p, (-ox, iy, 0.0), (ox, oy, t), SAFE, bev=0.002, skip=("-z",))
        bx(p, (-ox, -iy, 0.0), (-ix, iy, t), SAFE, bev=0.002, skip=("-z",))
        bx(p, (ix, -iy, 0.0), (ox, iy, t), SAFE, bev=0.002, skip=("-z",))
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = sx * (ix + w / 2), sy * (iy + w / 2)
                p.cyl((cx, cy, t), (cx, cy, t + 0.003), 0.018, GV, segs=12)
                S.lathe(p, [(0.0, t + 0.003), (0.014, t + 0.003), (0.014, t + 0.017), (0.0, t + 0.017)], GV, segs=6,
                        at=Matrix.Translation((cx, cy, 0.0)))
                p.cyl((cx, cy, t + 0.017), (cx, cy, t + 0.03), 0.008, GV, segs=8)
    r.wear = wear_rules([dict(box=((-0.5, -0.5, 0.0), (0.5, 0.5, 0.05)), soft=0.05, r=0.55, edge=0.8)],
                        dust_above=0.0, dust=0.7)
    r.lods = False
    inst(r, "Strong Room", (11.8, 0.0, 8.95), 0.0, solid=False, note="round SM_Safe_A; same pivot")
    return r


# ---------------------------------------------------------------- cellar

def racking():
    W, D, H = 3.6, 0.7, 2.3
    r = new_rig("SM_L1_Back_Racking_A",
                "Cellar racking (Batch03's longspan racking, refitted): two 1.75 m bays of grey longspan shelving, "
                "50 mm box uprights with lacing, step beams and chipboard decks at 1.24, 1.74 and 2.24 m; the west "
                "bay's foot is empty below 1.13 m (the crouch hiding spot, opening (5.0, 8.6)); the east bay has a "
                "low deck at 0.35 m with paint tins and a crate; archive boxes and cartons above, a dust sheet "
                "thrown over the top of the west bay. Pivot: plan centre on the floor, back to the north wall",
                kind="hero")
    f = r.part("Frame")
    frames = [(1.75, 1.8), (-0.025, 0.025), (-1.8, -1.75)]
    tops = [1.24, 1.74, 2.24]
    with Frame(f):
        for (x0, x1) in frames:
            for (y0, y1) in ((-D / 2, -D / 2 + 0.05), (D / 2 - 0.05, D / 2)):
                bx(f, (x0, y0, 0.006), (x1, y1, H), PEG, bev=0.002)
                bx(f, (max(x0 - 0.025, -W / 2), y0, 0.0), (min(x1 + 0.025, W / 2), y1, 0.006), PEG, bev=0.0,
                   skip=("-z",))
            xm = (x0 + x1) / 2
            ys = (-D / 2 + 0.05, D / 2 - 0.05)
            zs = [0.15, 0.55, 0.95, 1.35, 1.75, 2.2]
            for i in range(len(zs) - 1):
                f.bar((xm, ys[i % 2], zs[i]), (xm, ys[(i + 1) % 2], zs[i + 1]), 0.025, 0.02, PEG, up=(1, 0, 0))
            for zz in (0.15, 2.2):
                f.bar((xm, ys[0], zz), (xm, ys[1], zz), 0.03, 0.02, PEG, up=(1, 0, 0))
        bays = [(-1.75, -0.025), (0.025, 1.75)]
        for zt, bays_here in [(t, bays) for t in tops] + [(0.35, [bays[0]])]:
            for (a, b) in bays_here:
                for (y0, y1) in ((D / 2 - 0.05, D / 2), (-D / 2, -D / 2 + 0.05)):
                    bx(f, (a, y0, zt - 0.10), (b, y1, zt - 0.018), PEG, bev=0.0015)
                for i in range(3):
                    span = (b - a) / 3
                    bx(f, (a + i * span + 0.002, -D / 2 + 0.03, zt - 0.018), (a + (i + 1) * span - 0.002,
                                                                              D / 2 - 0.03, zt), CHIP, bev=0.0)
    grid_cuts(f, zs=(0.12, 0.3))
    s = r.part("Stock")
    with Frame(s):
        y0 = -0.32
        rows = [(1.24, [(0.06, 0.44, 0.34, "WINDOW XMAS"), (0.48, 0.86, 0.30, None), (0.92, 1.30, 0.34, "ARCHIVE 2019-21"),
                        (1.34, 1.70, 0.25, None)]),
                (1.24, [(-1.70, -1.30, 0.30, "DISPLAY STANDS"), (-1.24, -0.86, 0.34, None), (-0.80, -0.44, 0.25, None)]),
                (1.74, [(0.10, 0.48, 0.30, "ARCHIVE 2022-24"), (0.54, 0.92, 0.30, None), (1.10, 1.60, 0.36, None)]),
                (1.74, [(-1.62, -1.24, 0.30, None), (-1.18, -0.80, 0.30, None), (-0.70, -0.20, 0.22, None)]),
                (2.24, [(-1.5, -1.0, 0.04, None)])]
        for zt, row in rows:
            for (a, b, h, word) in row:
                if word:
                    archive(s, a, y0, zt, b, 0.28, zt + h)
                    label(s, word, ((a + b) / 2, 0.2775, zt + h * 0.45), (0, 1, 0), (0, 0, 1), 0.026, b - a - 0.04,
                          0.045, PAPER)
                elif h < 0.05:
                    bx(s, (a, y0, zt), (b, 0.28, zt + h), CARD, bev=0.002)
                else:
                    carton(s, a, y0, zt, b, 0.28, zt + h)
        for i, x in enumerate((-1.65, -1.48, -1.31)):
            S.lathe(s, [(0.0, 0.35), (0.085, 0.35), (0.085, 0.35 + 0.19), (0.075, 0.35 + 0.2), (0.0, 0.35 + 0.2)],
                    SS if i != 1 else PW, segs=14, at=Matrix.Translation((x, -0.05, 0.0)))
        carton(s, -1.1, -0.28, 0.35, -0.5, 0.25, 0.35 + 0.35)
        # dust sheet over the west bay's top deck, hanging down the front to 1.45 m at its west end
        top = 2.245
        pts = []
        for i in range(17):
            x = 0.05 + i * 1.65 / 16
            pts.append((x, 0.33 + 0.012 * math.sin(i * 1.7), 1.75 + 0.25 * (x / 1.7) + 0.05 * math.sin(i * 2.3)))
        bx(s, (0.05, -0.32, top), (1.70, 0.33, top + 0.006), "Fabric_Dustsheet", bev=0.002)
        for i in range(16):
            a, b = pts[i], pts[i + 1]
            bx(s, (a[0], 0.33, min(a[2], b[2])), (b[0], 0.336 + 0.01 * (i % 2), top + 0.006), "Fabric_Dustsheet",
               bev=0.0)
    r.wear = wear_rules([dict(box=((-W / 2, D / 2 - 0.06, -0.01), (W / 2, D / 2 + 0.01, 0.45)), soft=0.1, r=0.75,
                               edge=0.5, parts={"Frame"}),
                         dict(box=((-W / 2, D / 2 - 0.06, 1.1), (W / 2, D / 2 + 0.01, 1.85)), soft=0.05, r=0.35,
                              edge=0.9, parts={"Frame"})],
                        dust_above=0.3, dust=0.85, damp_below=0.25, damp=0.6)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    # the crouch bay: model x 0.025..1.75 (level x 5.475..3.75), full depth, floor to 1.13 m
    r.keep = [("Cellar Racking hiding spot (west bay foot)", (0.03, -0.33, 0.005), (1.745, 0.35, 1.13))]
    inst(r, "Cellar", (5.5, -2.6, 8.95), 180.0, solid=True, id="Cellar Racking",
         note="north wall; hiding spot opening (5.0, -2.6, 8.6) on the west bay's front, crouch")
    return r


def _wavy(n, a, b, amp, phase):
    return [(a + (b - a) * i / n, amp * math.sin(phase + i * 2.1) + amp * 0.5 * math.sin(phase * 1.7 + i * 4.3))
            for i in range(n + 1)]


def dustsheet_case():
    W, D, H = 1.4, 0.6, 1.0
    r = new_rig("SM_L1_Back_DustSheet_Case_A",
                "An old glazed counter case of the shop under a cotton dust sheet: the sheet drapes over the top with "
                "rounded edges and hangs in folds to 60 mm above the floor, the case's walnut plinth showing below "
                "the hem. Pivot: plan centre on the floor")
    c = r.part("Case")
    with Frame(c):
        bx(c, (-W / 2 + 0.03, -D / 2 + 0.03, 0.0), (W / 2 - 0.03, D / 2 - 0.03, 0.10), "Wood_Veneer", bev=0.004,
           skip=("-z",))
        bx(c, (-W / 2 + 0.035, -D / 2 + 0.035, 0.10), (W / 2 - 0.035, D / 2 - 0.035, H - 0.03), "Wood_Veneer",
           bev=0.0)
        S.plate(c, S.rounded_rect(W, D, 0.04, seg=3), H - 0.03, H, DUST, chamfer=0.008, seg=2)
        for side in range(4):
            if side < 2:
                sgn = -1 if side == 0 else 1
                pts = [(x, sgn * (D / 2 - 0.004) + sgn * abs(o)) for x, o in _wavy(12, -W / 2 - 0.01, W / 2 + 0.01,
                                                                                     0.018, side * 1.3)]
                inward = (0, -sgn)
            else:
                sgn = -1 if side == 2 else 1
                pts = [(sgn * (W / 2 - 0.004) + sgn * abs(o), y) for y, o in _wavy(6, -D / 2 - 0.01, D / 2 + 0.01,
                                                                                     0.015, side * 0.9)]
                inward = (-sgn, 0)
            c.sheet(pts, inward, 0.06, H - 0.02, 0.006, DUST)
    r.wear = wear_rules([dict(box=((-W, -D, 0.0), (W, D, 0.25)), soft=0.15, r=0.6)], dust_above=0.9, dust=0.9)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    inst(r, "Cellar", (4.02, -2.6, 5.4), 90.0, solid=True, note="west wall")
    return r


def dustsheet_stand():
    r = new_rig("SM_L1_Back_DustSheet_Stand_A",
                "A tall display stand (a necklace bust on a column) under a dust sheet that falls in folds to the "
                "floor. Pivot: plan centre on the floor")
    c = r.part("Stand")
    with Frame(c):
        def sec(rad, ph, n=14):
            return [((rad + 0.018 * math.sin(ph + k * 2.4)) * math.cos(2 * math.pi * k / n),
                     (rad + 0.018 * math.sin(ph + k * 2.4)) * math.sin(2 * math.pi * k / n)) for k in range(n)]
        path = [(0.0, 0.0, 0.0), (0.0, 0.0, 0.6), (0.0, 0.0, 1.25), (0.0, 0.0, 1.5), (0.0, 0.0, 1.66), (0.0, 0.0, 1.72)]
        secs = [sec(0.22, 0.3), sec(0.19, 1.1), sec(0.12, 1.9), sec(0.16, 2.4), sec(0.13, 3.0), sec(0.04, 3.3)]
        S.sweep(c, path, secs, DUST, up=(0, 1, 0))
    r.wear = wear_rules([dict(box=((-0.3, -0.3, 0.0), (0.3, 0.3, 0.2)), soft=0.12, r=0.6)], dust_above=1.4, dust=0.9)
    r.lods = True
    inst(r, "Cellar", (4.0, -2.6, 6.6), 90.0, solid=True, note="west wall corner of the old fittings")
    return r


def shop_fittings():
    r = new_rig("SM_L1_Back_ShopFittings_A",
                "Old shop fittings stored against the wall: a painted fascia board (invented wording) leaning on the "
                "wall, three velvet display risers stacked, two necklace busts, a cracked mirror panel, a roll of "
                "carpet. Pivot: plan centre on the floor, back to the wall")
    p = r.part("Fittings")
    with Frame(p):
        lean = Matrix.Translation((0.0, -0.06, 0.0)) @ Matrix.Rotation(math.radians(8), 4, "X")
        p.push(lean)
        bx(p, (-0.48, 0.0, 0.0), (0.48, 0.025, 1.15), TPD, bev=0.003)
        label(p, "REPAIRS & VALUATIONS", (0.0, 0.025, 0.9), (0, 1, 0), (0, 0, 1), 0.07, 0.9, 0.12, slot=TPD,
              ink="Stone_Dressed")
        p.pop()
        p.push(Matrix.Translation((0.25, 0.05, 0.0)) @ Matrix.Rotation(math.radians(5), 4, "X"))
        bx(p, (-0.2, 0.0, 0.0), (0.2, 0.02, 0.9), TPL, bev=0.003)
        bx(p, (-0.17, 0.02, 0.03), (0.17, 0.024, 0.87), "Glass_Window", bev=0.0)
        p.pop()
        for i, (w, h) in enumerate(((0.36, 0.12), (0.3, 0.12), (0.24, 0.12))):
            z0 = i * 0.12
            bx(p, (-0.4, 0.06, z0), (-0.4 + w, 0.06 + w * 0.7, z0 + h), "Fabric_Velvet", bev=0.006,
               skip=("-z",) if i == 0 else ())
        for x in (0.05, 0.3):
            S.lathe(p, [(0.0, 0.0), (0.07, 0.0), (0.07, 0.015), (0.015, 0.03), (0.015, 0.3), (0.06, 0.34),
                        (0.075, 0.42), (0.05, 0.47), (0.0, 0.48)], "Fabric_Velvet", segs=12,
                    at=Matrix.Translation((x, 0.12, 0.0)))
    r.wear = wear_rules([], dust_above=0.1, dust=0.9, damp_below=0.2, damp=0.5)
    r.footprint = ((-0.5, -0.25, 0.0), (0.5, 0.31, 1.15))
    inst(r, "Cellar", (3.98, -2.6, 7.7), 90.0, solid=True, note="west wall, south of the racking")
    return r


def boiler():
    W, D = 0.8, 0.7
    r = new_rig("SM_L1_Back_Boiler_A",
                "Old floor-standing gas boiler in the cellar's north-east corner: grey enamel casing on a plinth, "
                "control panel with thermostat dial and a red running LED, a pressure gauge, a 130 mm flue rising to "
                "the ceiling and turning into the north wall, copper flow and return and a gas cock rising to the "
                "ceiling, a red expansion vessel on a wall bracket. Pivot: plan centre on the floor, back to the wall",
                kind="hero")
    b = r.part("Body")
    H = 0.95
    with Frame(b):
        bx(b, (-0.3, -0.28, 0.0), (0.3, 0.3, 0.06), PD, bev=0.003, skip=("-z",))
        bx(b, (-0.32, -0.3, 0.06), (0.32, 0.33, H), PEG, bev=0.008)
        bx(b, (-0.29, 0.33, 0.70), (0.29, 0.345, 0.88), PD, bev=0.004)
        knob(b, -0.18, 0.79, 0.345, d=0.05, h=0.02, slot=PW)
        knob(b, -0.06, 0.79, 0.345, d=0.035, h=0.018, slot=PW)
        b.cyl((0.12, 0.345, 0.79), (0.12, 0.355, 0.79), 0.035, SS, segs=16)
        b.cyl((0.12, 0.355, 0.79), (0.12, 0.357, 0.79), 0.03, PW, segs=16)
        bx(b, (-0.3, 0.33, 0.1), (0.3, 0.334, 0.65), PEG, bev=0.0)
        for z in (0.15, 0.6):
            bx(b, (-0.25, 0.334, z), (0.25, 0.337, z + 0.01), PD, bev=0.0, core=False)
        # flue: up from the top to the ceiling (2.38), elbow into the back wall
        b.cyl((0.0, -0.05, H), (0.0, -0.05, 2.2), 0.065, GV, segs=14)
        b.cyl((0.0, -0.05, 2.2), (0.0, -0.35, 2.2), 0.065, GV, segs=14)
        b.cyl((0.0, -0.05, 2.12), (0.0, -0.05, 2.28), 0.072, GV, segs=14)
        b.cyl((0.0, -0.35, 2.2), (0.0, -0.33, 2.2), 0.09, GV, segs=14, core=False)
        for x in (0.2, 0.26):
            pipe(b, [(x, -0.2, H), (x, -0.2, 2.38)], 0.011, COP)
        pipe(b, [(-0.2, -0.2, H), (-0.2, -0.2, 1.3), (-0.36, -0.2, 1.3), (-0.36, -0.2, 2.38)], 0.009, COP)
        bx(b, (-0.38, -0.215, 1.22), (-0.34, -0.185, 1.26), SY, bev=0.002)
        # expansion vessel on its bracket on the back wall, east of the flue
        S.lathe(b, [(0.0, 0.0), (0.09, 0.02), (0.11, 0.08), (0.11, 0.32), (0.09, 0.38), (0.0, 0.40)], RED, segs=14,
                at=Matrix.Translation((0.25, -0.22, 1.5)))
        bx(b, (0.22, -0.35, 1.7), (0.28, -0.12, 1.73), GV, bev=0.002)
    led = r.part("LED_Running", parent=b, emitter=dict(slot=E_RED, always_lit=True, practical=None, night=True,
                                                       state="lit while the boiler runs (always, in the level)"))
    with Frame(led):
        led.cyl((0.22, 0.345, 0.79), (0.22, 0.35, 0.79), 0.004, E_RED, segs=8)
    r.wear = wear_rules([dict(box=((-0.35, 0.25, 0.0), (0.35, 0.36, 0.25)), soft=0.08, r=0.7, edge=0.5),
                         dict(box=((-0.25, 0.33, 0.72), (0.0, 0.36, 0.86)), soft=0.04, g=0.6)],
                        dust_above=0.5, dust=0.9, damp_below=0.2, damp=0.5)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    light(r, "LED_Running", (0.22, 0.4, 0.79), "point", "#FF3B2F", 0.05, 0.6, night=True, switched=False,
          note="optional: the running LED's red speck")
    inst(r, "Cellar", (7.85, -2.6, 8.95), 180.0, solid=True, note="north-east corner")
    return r


def sump():
    r = new_rig("SM_L1_Back_Sump_A",
                "Floor sump: a cast iron frame and galvanised bar grating on the cellar floor (12 mm proud), a standing wet patch round it (1.5 mm, the canal water class), "
                "wet dark stain round it, the pump's discharge hose rising out of the grating to the wall pipe. Pivot: "
                "centre on the floor")
    p = r.part("Sump")
    with Frame(p):
        o, i = 0.28, 0.24
        for (a, b) in (((-o, -o), (o, -i)), ((-o, i), (o, o)), ((-o, -i), (-i, i)), ((i, -i), (o, i))):
            bx(p, (a[0], a[1], 0.0), (b[0], b[1], 0.012), IRON, bev=0.002, skip=("-z",))
        for k in range(9):
            x = -i + 0.02 + k * (2 * i - 0.04) / 8
            bx(p, (x - 0.004, -i, 0.0), (x + 0.004, i, 0.01), GV, bev=0.0, skip=("-z",))
        p.cyl((0.0, 0.05, 0.01), (0.05, 0.05, 0.2), 0.02, PD, segs=8, core=False)
        blob = [(0.42 * math.cos(a) * (1 + 0.18 * math.sin(3 * a + 1.0)) - 0.05,
                 0.38 * math.sin(a) * (1 + 0.15 * math.cos(2 * a)) + 0.04) for a in [i * 2 * math.pi / 20 for i in range(20)]]
        S.plate(p, blob, 0.0, 0.0015, "Water_Canal", core=False)
    r.wear = wear_rules([dict(box=((-0.3, -0.3, 0.0), (0.3, 0.3, 0.02)), soft=0.05, r=0.9, b=0.2)])
    r.lods = False
    inst(r, "Cellar", (7.9, -2.6, 4.1), 0.0, solid=False, note="south-east corner")
    return r


def crate():
    W, D, H = 0.7, 0.5, 0.55
    r = new_rig("SM_L1_Back_Crate_A",
                "Sawn-pine packing crate (Batch03's crate at 700 x 500 x 550): sheathing boards in a battened frame on "
                "two skids, nailed lid, stencilled handling marks (invented). Stands under the basement pane as a "
                "step and in the cellar with old stock. Pivot: plan centre on the floor")
    c = r.part("Crate")
    T, BW, BT = 0.018, 0.06, 0.02
    with Frame(c):
        for x0, x1 in ((-0.28, -0.2), (0.2, 0.28)):
            bx(c, (x0, -D / 2 + 0.01, 0.0), (x1, D / 2 - 0.01, 0.045), PINE, bev=0.003, skip=("-z",))
        z0, z1 = 0.045, H - T
        n = 4
        for sgn in (1, -1):
            yo = sgn * (D / 2 - BT)
            ya, yb = sorted([yo, yo - sgn * T])
            for i in range(n):
                za = z0 + i * (z1 - z0) / n + 0.0015
                zb = z0 + (i + 1) * (z1 - z0) / n - 0.0015
                bx(c, (-W / 2 + BT, ya, za), (W / 2 - BT, yb, zb), PINE, bev=0.002)
            yba, ybb = sorted([sgn * D / 2, yo])
            for (a, b, za, zb) in ((-W / 2 + BT, W / 2 - BT, z0, z0 + BW), (-W / 2 + BT, W / 2 - BT, z1 - BW, z1),
                                   (-W / 2 + BT, -W / 2 + BT + BW, z0 + BW, z1 - BW),
                                   (W / 2 - BT - BW, W / 2 - BT, z0 + BW, z1 - BW)):
                bx(c, (a, yba, za), (b, ybb, zb), PINE, bev=0.003)
        for sgn in (1, -1):
            xo = sgn * (W / 2 - BT)
            xa, xb = sorted([xo, xo - sgn * T])
            for i in range(n):
                za = z0 + i * (z1 - z0) / n + 0.0015
                zb = z0 + (i + 1) * (z1 - z0) / n - 0.0015
                bx(c, (xa, -D / 2 + BT + T, za), (xb, D / 2 - BT - T, zb), PINE, bev=0.002)
            xba, xbb = sorted([sgn * W / 2, xo])
            for (a, b, za, zb) in ((-D / 2, D / 2, z0, z0 + BW), (-D / 2, D / 2, z1 - BW, z1)):
                bx(c, (xba, a, za), (xbb, b, zb), PINE, bev=0.003)
        for i in range(4):
            xa = -W / 2 + i * W / 4 + 0.002
            xb = -W / 2 + (i + 1) * W / 4 - 0.002
            bx(c, (xa, -D / 2, z1), (xb, D / 2, H), PINE, bev=0.003)
        label(c, "THIS WAY UP", (0.0, D / 2 - BT, 0.33), (0, 1, 0), (0, 0, 1), 0.035, 0.36, 0.04, slot=PINE)
        label(c, "FRAGILE", (0.0, D / 2 - BT, 0.18), (0, 1, 0), (0, 0, 1), 0.045, 0.36, 0.05, slot=PINE)
    grid_cuts(c, ys=(-0.1, 0.1))
    r.wear = wear_rules([dict(box=((-0.2, -0.15, H - 0.001), (0.2, 0.15, H + 0.001)), soft=0.1, r=0.6, g=0.55,
                               face=(0, 0, 1), vary=0.6),
                         dict(box=((-W / 2, -D / 2, H - 0.03), (W / 2, D / 2, H + 0.001)), soft=0.02, r=0.6, edge=0.9)],
                        dust_above=0.3, dust=0.5, damp_below=0.12, damp=0.6)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    inst(r, "Utility", (2.8, -2.6, 0.5), 90.0, solid=True, note="under the pane's west end: the step up to it")
    inst(r, "Cellar", (7.8, -2.6, 5.45), 270.0, solid=True, note="south-east, by the sump")
    inst(r, "Cellar", (7.8, -2.05, 5.5), 260.0, solid=True, note="stacked on the one below")
    return r


def cellar_shelving():
    L, D, H = 1.2, 0.45, 1.8
    r = new_rig("SM_L1_Back_Shelving_Cellar_A",
                "Cellar shelving: boltless galvanised shelving 1200 x 450 x 1800 with five shelves of old boxes, paint "
                "tins, a toolbox, bulbs in sleeves and a dusty kettle; damp at the feet. Pivot: plan centre on the "
                "floor, back to the wall")
    f = r.part("Frame")
    tops = [0.08, 0.5, 0.92, 1.34, 1.76]
    with Frame(f):
        for (x, sx) in ((-L / 2, 1), (L / 2, -1)):
            for (y, sy) in ((-D / 2, 1), (D / 2, -1)):
                angle_upright(f, x, y, sx, sy, 0.0, H)
        for zt in tops:
            bx(f, (-L / 2 + 0.003, -D / 2 + 0.003, zt - 0.0012), (L / 2 - 0.003, D / 2 - 0.003, zt), GV, bev=0.0)
            for (y0, y1) in ((-D / 2 + 0.0025, -D / 2 + 0.004), (D / 2 - 0.004, D / 2 - 0.0025)):
                bx(f, (-L / 2 + 0.0025, y0, zt - 0.03), (L / 2 - 0.0025, y1, zt), GV, bev=0.0)
    s = r.part("Stock")
    with Frame(s):
        for i, x in enumerate((-0.5, -0.33, -0.16)):
            S.lathe(s, [(0.0, 0.08), (0.075, 0.08), (0.075, 0.25), (0.068, 0.26), (0.0, 0.26)], SS, segs=12,
                    at=Matrix.Translation((x, -0.05, 0.0)))
        carton(s, 0.0, -0.2, 0.08, 0.55, 0.2, 0.4)
        bx(s, (-0.55, -0.15, 0.5), (-0.1, 0.1, 0.68), RED, bev=0.01)
        bx(s, (-0.5, -0.02, 0.68), (-0.15, 0.02, 0.71), PD, bev=0.005)
        for i in range(6):
            bx(s, (0.0 + i * 0.09, -0.1, 0.5), (0.07 + i * 0.09, 0.05, 0.5 + 0.12), PAPER, bev=0.002)
        archive(s, -0.55, -0.2, 0.92, -0.05, 0.18, 0.92 + 0.3)
        carton(s, 0.0, -0.2, 0.92, 0.55, 0.18, 0.92 + 0.26)
        carton(s, -0.55, -0.2, 1.34, 0.1, 0.18, 1.34 + 0.3)
        S.lathe(s, [(0.0, 1.34), (0.08, 1.34), (0.09, 1.4), (0.085, 1.52), (0.05, 1.55), (0.0, 1.56)], SS, segs=14,
                at=Matrix.Translation((0.35, 0.0, 0.0)))
        bx(s, (-0.5, -0.18, 1.76), (0.4, 0.18, 1.76 + 0.03), CARD, bev=0.002)
    r.wear = wear_rules([dict(box=((-L / 2, -D / 2, 0.0), (L / 2, D / 2, 0.15)), soft=0.05, r=0.7, edge=0.4,
                               parts={"Frame"})], dust_above=0.05, dust=0.85, damp_below=0.25, damp=0.6)
    r.footprint = ((-L / 2, -D / 2, 0.0), (L / 2, D / 2, H))
    inst(r, "Cellar", (8.07, -2.6, 8.0), 270.0, solid=True, note="east wall north of the stair door's swing")
    return r


def cobweb():
    r = new_rig("SM_L1_Back_Cobweb_A",
                "A corner cobweb: radial and spiral strands (0.8 mm closed strands) spanning the corner between two "
                "walls and the ceiling. Pivot: the corner on the ceiling; the walls lie along the model's x = 0 and "
                "y = 0 planes, the room in +x, +y")
    p = r.part("Web")
    P0, P1, P2 = Vector((0.34, 0.004, -0.004)), Vector((0.004, 0.34, -0.004)), Vector((0.004, 0.004, -0.36))
    hub = (P0 + P1 + P2) / 3 + Vector((0.02, 0.02, 0.0))
    edge_pts = []
    for (a, b) in ((P0, P1), (P1, P2), (P2, P0)):
        for k in range(4):
            edge_pts.append(a.lerp(b, k / 4))
    with Frame(p):
        for q in edge_pts:
            p.cyl(hub, q, 0.0004, WEB, segs=4, core=False)
        for ring in (0.25, 0.45, 0.65, 0.85):
            pts = [hub.lerp(q, ring) for q in edge_pts] + [hub.lerp(edge_pts[0], ring)]
            for a, b in zip(pts[:-1], pts[1:]):
                p.cyl(a, b, 0.0004, WEB, segs=4, core=False)
    r.wear = wear_rules([], dust_above=-1.0, dust=0.6)
    r.lods = False
    inst(r, "Cellar", (3.7, -0.2, 3.7), 0.0, note="south-west corner")
    inst(r, "Cellar", (8.3, -0.2, 3.7), 270.0, note="south-east corner")
    inst(r, "Cellar", (8.4, -0.2, 9.3), 180.0, note="north-east corner over the boiler")
    inst(r, "Utility", (2.5, -0.2, 0.1), 0.0, note="south-west corner")
    inst(r, "Basement Stairs", (8.5, -0.2, 6.1), 0.0, note="over the cellar door")
    return r


# ---------------------------------------------------------------- utility

def water_tank():
    r = new_rig("SM_L1_Back_WaterTank_A",
                "Cold water storage tank: a black plastic cistern 900 x 550 x 520 with a loose lid on a timber stand "
                "600 mm high, ball-valve inlet, outlet and overflow in copper and grey plastic, insulation jacket "
                "strapped round it. Pivot: plan centre on the floor, back to the west wall")
    t = r.part("Tank")
    W, D = 0.9, 0.55
    with Frame(t):
        for x in (-0.43, 0.38):
            for y in (-0.25, 0.2):
                bx(t, (x, y, 0.0), (x + 0.05, y + 0.05, 0.6), PINE, bev=0.003, skip=("-z",))
        bx(t, (-0.45, -0.27, 0.58), (0.45, 0.27, 0.6), "Boarding_Ply", bev=0.002)
        for z in (0.15,):
            bx(t, (-0.43, -0.25, z), (0.43, -0.22, z + 0.07), PINE, bev=0.002)
        S.plate(t, S.rounded_rect(0.82, 0.5, 0.05, seg=3), 0.6, 1.10, PD, chamfer=0.006)
        S.plate(t, S.rounded_rect(0.88, 0.56, 0.05, seg=3), 1.10, 1.13, PD, chamfer=0.004)
        for z in (0.75, 0.95):
            S.plate(t, S.rounded_rect(0.84, 0.52, 0.05, seg=3), z, z + 0.03, "Fabric_Nylon", chamfer=0.0)
        pipe(t, [(-0.3, -0.27, 1.0), (-0.3, -0.27, 2.38)], 0.011, COP)
        pipe(t, [(0.3, 0.0, 0.62), (0.3, 0.0, 0.45), (0.3, -0.27, 0.45), (0.3, -0.27, 2.38)], 0.011, COP)
        pipe(t, [(0.41, 0.1, 1.02), (0.5, 0.1, 1.02), (0.5, 0.1, 0.05)], 0.014, PEG)
    r.wear = wear_rules([], dust_above=1.0, dust=0.9, damp_below=0.25, damp=0.5)
    r.footprint = ((-0.45, -0.28, 0.0), (0.45, 0.28, 1.13))
    inst(r, "Utility", (2.79, -2.6, 1.8), 90.0, solid=True, note="west wall")
    return r


def workbench():
    W, D, H = 1.6, 0.6, 0.9
    r = new_rig("SM_L1_Back_Workbench_A",
                "Utility workbench: a heavy pine bench with a lower shelf, an engineer's vice at one end, a "
                "pegboard on the wall above with hammer, saw, spanners and screwdrivers, a red toolbox, a coil of "
                "cable, a torch and tins on the shelf. Pivot: plan centre on the floor, back to the wall", kind="hero")
    b = r.part("Bench")
    with Frame(b):
        bx(b, (-W / 2, -D / 2, H - 0.04), (W / 2, D / 2, H), PINE, bev=0.003)
        for x in (-W / 2 + 0.03, W / 2 - 0.1):
            for y in (-D / 2 + 0.02, D / 2 - 0.09):
                bx(b, (x, y, 0.0), (x + 0.07, y + 0.07, H - 0.04), PINE, bev=0.003, skip=("-z",))
        bx(b, (-W / 2 + 0.03, -D / 2 + 0.02, 0.15), (W / 2 - 0.03, D / 2 - 0.02, 0.17), "Boarding_Ply", bev=0.002)
        bx(b, (-0.7, -D / 2, 1.05), (0.5, -D / 2 + 0.006, 1.75), "Boarding_Ply", bev=0.001)
        for k in range(10):
            for j in range(6):
                bx(b, (-0.66 + k * 0.12, -D / 2 + 0.0060, 1.1 + j * 0.11), (-0.655 + k * 0.12, -D / 2 + 0.0062,
                                                                          1.105 + j * 0.11), PD, bev=0.0, core=False)
    k = r.part("Tools")
    with Frame(k):
        yw = -D / 2 + 0.006
        # vice at the east end (model +x... front edge)
        bx(k, (0.55, D / 2 - 0.12, H), (0.72, D / 2 - 0.02, H + 0.05), SP, bev=0.005)
        bx(k, (0.57, D / 2 - 0.02, H + 0.03), (0.7, D / 2 + 0.03, H + 0.11), SP, bev=0.004)
        bx(k, (0.57, D / 2 - 0.12, H + 0.03), (0.7, D / 2 - 0.08, H + 0.11), SP, bev=0.004)
        k.cyl((0.635, D / 2 + 0.03, H + 0.07), (0.635, D / 2 + 0.14, H + 0.07), 0.008, SS, segs=8)
        k.cyl((0.58, D / 2 + 0.14, H + 0.07), (0.69, D / 2 + 0.14, H + 0.07), 0.006, SS, segs=6)
        # pegboard tools
        k.cyl((-0.55, yw + 0.02, 1.35), (-0.55, yw + 0.02, 1.65), 0.013, BEECH, segs=8)
        bx(k, (-0.6, yw + 0.005, 1.63), (-0.5, yw + 0.035, 1.67), SS, bev=0.004)
        S.plate(k, [(-0.35, 1.25), (-0.1, 1.25), (-0.1, 1.33), (-0.35, 1.29)], 0.0, 0.002, SS,
                at=S.frame((0.0, yw + 0.012, 0.0), (1, 0, 0), (0, 0, 1)))
        bx(k, (-0.12, yw + 0.005, 1.27), (-0.02, yw + 0.035, 1.37), BEECH, bev=0.006)
        for i in range(4):
            x = 0.05 + i * 0.07
            bx(k, (x, yw + 0.005, 1.3), (x + 0.015, yw + 0.012, 1.52 - i * 0.03), SS, bev=0.001)
        for i in range(3):
            x = 0.33 + i * 0.05
            k.cyl((x, yw + 0.02, 1.45), (x, yw + 0.02, 1.58), 0.012, PR if i % 2 else SY, segs=8)
            k.cyl((x, yw + 0.02, 1.33), (x, yw + 0.02, 1.45), 0.003, SS, segs=6)
        # toolbox, cable coil, torch
        bx(k, (-0.7, -0.15, H), (-0.25, 0.08, H + 0.2), RED, bev=0.008)
        bx(k, (-0.55, -0.04, H + 0.2), (-0.4, -0.02, H + 0.24), PD, bev=0.004)
        S.lathe(k, [(0.06, H), (0.14, H), (0.14, H + 0.06), (0.06, H + 0.06)], PR, segs=16,
                at=Matrix.Translation((-0.05, 0.05, 0.0)))
        k.cyl((0.25, 0.1, H + 0.02), (0.42, 0.12, H + 0.02), 0.02, PD, segs=10)
        for i, x in enumerate((-0.65, -0.48, -0.31)):
            S.lathe(k, [(0.0, 0.17), (0.07, 0.17), (0.07, 0.34), (0.0, 0.34)], SS if i else PW, segs=12,
                    at=Matrix.Translation((x, 0.0, 0.0)))
    r.wear = wear_rules([dict(box=((-W / 2, D / 2 - 0.05, H - 0.04), (W / 2, D / 2 + 0.01, H + 0.001)), soft=0.03,
                               r=0.6, g=0.4, edge=0.6, parts={"Bench"}),
                         dict(box=((-0.3, -0.2, H - 0.001), (0.5, D / 2, H + 0.001)), soft=0.2, r=0.5,
                              parts={"Bench"})],
                        dust_above=0.15, dust=0.55, damp_below=0.2, damp=0.5)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    inst(r, "Utility", (3.45, -2.6, 3.2), 180.0, solid=True, note="north wall west of the door")
    return r


def under_stair():
    r = new_rig("SM_L1_Back_UnderStair_A",
                "Under the basement flight: a folded aluminium stepladder leaning on the wall, paint tins, a roll of "
                "dust sheet and a bucket. Pivot: plan centre on the floor, open side (+y) to the landing")
    p = r.part("Clutter")
    with Frame(p):
        p.push(Matrix.Translation((-0.35, 0.3, 0.0)) @ Matrix.Rotation(math.radians(90), 4, "Z") @
               Matrix.Rotation(math.radians(12), 4, "X"))
        for x in (-0.2, 0.2):
            bx(p, (x - 0.02, -0.03, 0.0), (x + 0.02, 0.0, 1.5), AS, bev=0.002)
        for k in range(5):
            z = 0.25 + k * 0.25
            bx(p, (-0.2, -0.04, z), (0.2, 0.0, z + 0.03), AS, bev=0.002)
        p.pop()
        for i, (x, y) in enumerate(((0.1, 0.2), (0.28, 0.25), (0.15, -0.05), (0.32, -0.02))):
            S.lathe(p, [(0.0, 0.0), (0.085, 0.0), (0.085, 0.19), (0.075, 0.2), (0.0, 0.2)], SS if i % 2 else PW,
                    segs=12, at=Matrix.Translation((x, y, 0.0)))
        p.cyl((-0.1, -0.4, 0.09), (0.35, -0.4, 0.09), 0.09, DUST, segs=12)
        S.lathe(p, [(0.0, 0.0), (0.11, 0.0), (0.14, 0.28), (0.13, 0.28), (0.1, 0.015), (0.0, 0.015)], PM, segs=14,
                at=Matrix.Translation((0.25, -0.2, 0.0)))
    r.wear = wear_rules([], dust_above=0.1, dust=0.85, damp_below=0.15, damp=0.4)
    r.footprint = ((-0.45, -0.6, 0.0), (0.45, 0.6, 1.5))
    inst(r, "Basement Stairs", (9.0, -2.6, 8.15), 180.0, solid=True, note="under the first flight down")
    return r



def registry_furn():
    return [packing_bench(), coat_hooks(), cleaner_cupboard(), mop_bucket(), box_stack_a(), box_stack_b(), sack_truck(),
            notice_board(), strong_shelving(), ledger_table(), safe_plinth(), racking(), dustsheet_case(),
            dustsheet_stand(), shop_fittings(), boiler(), sump(), crate(), cellar_shelving(), cobweb(), water_tank(),
            workbench(), under_stair()]
