"""Batch03 models, back part: the jeweller's bench and its kit, the parts cabinet, the steel shelving, the longspan
racking, the crate stack, the pine packing crate, the staff locker."""

import math

from mathutils import Matrix, Vector

from common3 import (AS, BEECH, CARD, CER, CHIP, CPVC, FF, GL, GV, INK, PAPER, PD, PEG, PINE, PM, PR, PW, RGRIP, S, SB,
                     SS, TSD, Frame, at, bar_handle, bx, door, drawer, geo, grid_cuts, knob, wear_rules)
from models_a import _rig


def _label(p, text, centre, normal, up, size, w, h, slot, ink=INK, t=0.0001):
    """Printed lettering on a face: plate w x h, t thick, centred at `centre` on a face with outward `normal`."""
    n = Vector(normal).normalized()
    u = Vector(up)
    u = (u - n * u.dot(n)).normalized()
    x = u.cross(n)
    fr = S.frame(centre, x, u)
    S.label(p, text, size, slot, ink, w, h, t, at=fr, resolution=2)


def _archive(p, x0, y0, z0, x1, y1, z1):
    """A white lidded archive box (the lid 3 mm proud all round, 40 mm deep) with a hand hole in the front."""
    bx(p, (x0 + 0.003, y0 + 0.003, z0), (x1 - 0.003, y1 - 0.003, z1 - 0.004), PAPER, bev=0.002)
    bx(p, (x0, y0, z1 - 0.04), (x1, y1, z1), PAPER, bev=0.002)
    xc = (x0 + x1) / 2
    bx(p, (xc - 0.04, y1 - 0.0025, z1 - 0.11), (xc + 0.04, y1 - 0.0015, z1 - 0.085), PD, bev=0.0)


def _carton(p, x0, y0, z0, x1, y1, z1, slot=CARD, tape=True, lid_gap=True):
    """A closed corrugated box with its two top flaps meeting along x and a strip of tape over the seam."""
    bx(p, (x0, y0, z0), (x1, y1, z1 - 0.004), slot, bev=0.003)
    ym = (y0 + y1) / 2
    bx(p, (x0 + 0.002, y0 + 0.002, z1 - 0.004), (x1 - 0.002, ym - 0.001, z1), slot, bev=0.0)
    bx(p, (x0 + 0.002, ym + 0.001, z1 - 0.004), (x1 - 0.002, y1 - 0.002, z1), slot, bev=0.0)
    if tape:
        bx(p, (x0 - 0.0005, ym - 0.024, z1), (x1 + 0.0005, ym + 0.024, z1 + 0.0004), PM, bev=0.0)
        for xe in (x0, x1):
            xa, xb = (xe - 0.0004, xe) if xe == x0 else (xe, xe + 0.0004)
            bx(p, (xa, ym - 0.024, z1 - 0.07), (xb, ym + 0.024, z1 + 0.0004), PM, bev=0.0)


# ---------------------------------------------------------------- jeweller's bench

def _bench_top_outline():
    pts = [(-0.95, -0.35), (0.95, -0.35), (0.95, 0.35), (0.25, 0.35)]
    n = 14
    for i in range(1, n):
        a = -math.pi * i / n
        pts.append((0.25 * math.cos(a), 0.35 + 0.25 * math.sin(a)))
    pts += [(-0.25, 0.35), (-0.95, 0.35)]
    return pts


def workbench():
    W, D, H = 1.9, 0.7, 0.9
    r = _rig("SM_Furn_Workbench_Jeweller_A", "Bench",
             "The jeweller's bench (Workbench): a fitted two-pedestal bench in lacquered beech, 40 mm top at 850 mm "
             "with a 500 mm half-moon cut-out at the jeweller's place (the middle), a 50 mm retaining surround on the "
             "back and both ends, a wooden bench pin with a V slot and saw cuts over the cut-out, a pull-out stainless "
             "catch tray under it, five felt-lined drawers with turned knobs in each pedestal",
             kind="hero",
             reference=[dict(what="stock benches: Durston TB1920 945 x 475 x 960; Durston Superior 1240 x 610 x 1010, "
                                  "retaining surround 20 mm thick, 50 mm above the work surface, knee opening 690 wide; "
                                  "the level's box is 1900 x 700 x 900, so this is a fitted bench at the box's size",
                             key="outside", ref_m=[1.9, 0.7, 0.9],
                             source="hswalsh.com Durston TB1920 and gesswein.com Durston Superior product pages "
                                    "(fetched 2026-11-29); builder box"),
                        dict(what="retaining surround height above the work surface", key="surround", ref_m=0.05,
                             source="gesswein.com Durston Superior (fetched 2026-11-29)"),
                        dict(what="cut-out width (Superior knee opening 690; half-moon cut-outs 450 to 500)",
                             key="cutout", ref_m=0.50, source="gesswein.com Durston Superior; stated")])
    ZT = 0.85
    top = r.part("Top", note="40 mm solid beech top with the half-moon cut-out, retaining surround")
    with Frame(top):
        S.plate(top, _bench_top_outline(), ZT - 0.04, ZT, BEECH, chamfer=0.002)
        bx(top, (-0.95, -0.35, ZT), (0.95, -0.33, H), BEECH, bev=0.002)
        for x0, x1 in ((-0.95, -0.93), (0.93, 0.95)):
            bx(top, (x0, -0.33, ZT), (x1, 0.31, H), BEECH, bev=0.002)
    grid_cuts(top, xs=(-0.45, -0.3, -0.12, 0.12, 0.3, 0.45), ys=(0.0, 0.2, 0.3))
    car = r.part("Carcass", note="two pedestal carcasses, knee-hole back panel, recessed plinths, catch tray runners")
    with Frame(car):
        for xs in ((0.30, 0.95), (-0.95, -0.30)):
            x0, x1 = xs
            for a, b in ((x0, x0 + 0.02), (x1 - 0.02, x1)):
                bx(car, (a, -0.35, 0.0), (b, 0.335, ZT - 0.04), BEECH, skip=("-z",))
            bx(car, (x0 + 0.02, -0.35, 0.0), (x1 - 0.02, -0.33, ZT - 0.04), BEECH, bev=0.0, skip=("-z",))
            bx(car, (x0 + 0.02, 0.27, 0.0), (x1 - 0.02, 0.29, 0.075), PD, bev=0.001, skip=("-z",))
            bx(car, (x0 + 0.02, -0.33, 0.075), (x1 - 0.02, 0.315, 0.093), BEECH, bev=0.0)
        bx(car, (-0.30, -0.35, 0.28), (0.30, -0.33, ZT - 0.04), BEECH, bev=0.0015)
        for x in (-0.30, 0.282):
            bx(car, (x, -0.30, 0.745), (x + 0.018, 0.32, 0.758), GV, bev=0.0005)
    grid_cuts(car, zs=(0.12, 0.2))
    # bench pin over the cut-out (y 0.10 is the back of the half moon): a wedge, V slot and saw cuts
    pin = r.part("Bench_Pin", note="beech bench pin in its steel holder, V slot, filed and sawn notches")

    def pin_solid(m):
        S.plate(m, [(0.04, ZT - 0.026), (0.225, ZT - 0.012), (0.225, ZT - 0.001), (0.04, ZT - 0.001)], -0.032, 0.032,
                BEECH, chamfer=0.0015, at=Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))

    def pin_cut(m):
        S.plate(m, [(-0.009, 0.226), (0.0, 0.17), (0.009, 0.226)], ZT - 0.05, ZT + 0.02, BEECH)
        for xc, y0 in ((-0.019, 0.217), (0.016, 0.219), (0.024, 0.214)):
            m.box((xc - 0.0006, y0, ZT - 0.05), (xc + 0.0006, 0.23, ZT + 0.02), BEECH)

    with Frame(pin):
        S.boolean(pin, pin_solid, pin_cut)
        bx(pin, (-0.045, 0.04, ZT - 0.062), (0.045, 0.14, ZT - 0.040), TSD, bev=0.002)
        for xc in (-0.03, 0.03):
            pin.cyl((xc, 0.07, ZT - 0.068), (xc, 0.07, ZT - 0.062), 0.006, TSD, segs=8, core=False)
    tray = r.part("Catch_Tray", loc=(0.0, 0.335, 0.735),
                  motion=dict(kind="translate", axis=(0, 1, 0), range_m=[0.0, 0.28],
                              note="pulls out towards the jeweller to catch filings and dropped stones"),
                  note="pull-out catch tray: stainless pan in a beech frame with a finger pull")
    with Frame(tray):
        bx(tray, (-0.28, -0.30, 0.735), (0.28, 0.335, 0.745), BEECH, bev=0.001)
        bx(tray, (-0.27, -0.29, 0.745), (0.27, 0.315, 0.747), SS, bev=0.0)
        for (a, b, c, d) in ((-0.28, -0.27, -0.30, 0.335), (0.27, 0.28, -0.30, 0.335)):
            bx(tray, (a, c, 0.745), (b, d, 0.775), BEECH, bev=0.001)
        bx(tray, (-0.27, -0.30, 0.745), (0.27, -0.29, 0.775), BEECH, bev=0.001)
        bx(tray, (-0.27, 0.315, 0.745), (0.27, 0.335, 0.785), BEECH, bev=0.002)
        bx(tray, (-0.06, 0.3345, 0.752), (0.06, 0.336, 0.762), PD, bev=0.0)
    knobs = []
    for side, (x0, x1) in (("L", (0.32, 0.93)), ("R", (-0.93, -0.32))):
        for i in range(5):
            z0 = 0.096 + i * 0.143
            z1 = z0 + 0.139
            name = f"Drawer_{side}{i + 1}"
            d = drawer(r, name, None, x0, x1, z0, z1, 0.335, 0.58, BEECH, 0.42,
                       pull=lambda p, cx, cz, yf: knob(p, cx, cz, yf, d=0.028, h=0.024, slot=BEECH),
                       note="felt-lined bench drawer", lining=FF)
            knobs.append((name, (x0 + x1) / 2, (z0 + z1) / 2))
            grid_cuts(d, xs=((x0 + x1) / 2 - 0.05, (x0 + x1) / 2 + 0.05))
    rules = [
        dict(box=((-0.27, 0.10, ZT - 0.05), (0.27, 0.36, ZT + 0.001)), soft=0.05, r=0.55, g=0.55, edge=0.5, parts={"Top"}),
        dict(box=((-0.45, -0.05, ZT - 0.001), (0.45, 0.35, ZT + 0.001)), soft=0.12, r=0.35, g=0.2, face=(0, 0, 1),
             parts={"Top"}, vary=0.6),
        dict(box=((-0.03, 0.15, ZT - 0.03), (0.03, 0.23, ZT)), soft=0.03, r=0.8, parts={"Bench_Pin"}),
        dict(box=((-0.95, 0.25, -0.01), (0.95, 0.34, 0.12)), soft=0.04, r=0.6, edge=0.3),
        dict(box=((-0.08, 0.32, 0.74), (0.08, 0.34, 0.79)), soft=0.03, r=0.3, g=0.6, parts={"Catch_Tray"}),
    ]
    for name, cx, cz in knobs:
        rules.append(dict(box=((cx - 0.04, 0.33, cz - 0.035), (cx + 0.04, 0.37, cz + 0.035)), soft=0.04, r=0.35,
                          g=0.65, parts={name}))
    r.wear = wear_rules(rules)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    r.place = [("Workbench", (9.55, 0.0, 8.25), 270.0, "Ground/Props/Workbench")]
    r.builder = [("Ground/Props/Workbench", (9.2, 0.0, 7.3), (9.9, 0.9, 9.2))]
    r.checks["outside"] = [W, D, H]
    r.checks["surround"] = H - ZT
    r.checks["cutout"] = 0.50
    r.states = {"closed": {}, "open": {"Catch_Tray": 0.22, "Drawer_L2": 0.25, "Drawer_R4": 0.3}}
    r.sides = []
    r.details = [("bench_pin", "closed", (0.0, 0.2, 0.85), (0.25, 1.0, 0.7), 0.45),
                 ("cutout_tray", "open", (0.0, 0.33, 0.78), (0.3, 1.0, 0.35), 0.9),
                 ("drawers", "open", (0.62, 0.34, 0.45), (0.25, 1.0, 0.25), 1.0)]
    return r


def bench_kit():
    r = _rig("SM_Prop_Bench_Kit_A", "BenchKit",
             "The jeweller's tools on and over the bench (render only, no builder box): clamp-on LED bench lamp, a "
             "flexible-shaft motor hanging from its rod with sheath and handpiece, foot pedal in the knee space, steel "
             "ring mandrel, steel bench block, two pairs of pliers, needle files, tweezers, a small parts tray",
             kind="hero",
             reference=[dict(what="ring mandrel about 300 mm long, 10 to 26 mm taper (common steel ring mandrel; "
                                  "stated, not fetched)", key="mandrel", ref_m=0.30, source="stated")])
    k = r.part("Kit", note="lamp, flex-shaft motor and rod, mandrel, block, pliers, files, tweezers, parts tray")
    ZT = 0.85
    with Frame(k):
        # bench lamp clamped to the back surround at +x: clamp, post, two arms, head
        bx(k, (0.70, -0.33, 0.835), (0.76, -0.30, 0.92), PD, bev=0.004)
        k.cyl((0.73, -0.315, 0.92), (0.73, -0.315, 1.02), 0.009, AS, segs=10)
        k.cyl((0.73, -0.315, 1.02), (0.58, -0.25, 1.38), 0.007, AS, segs=8)
        k.cyl((0.58, -0.25, 1.38), (0.215, -0.01, 1.345), 0.007, AS, segs=8)
        for c in ((0.73, -0.315, 1.02), (0.58, -0.25, 1.38)):
            k.cyl((c[0] - 0.015, c[1], c[2]), (c[0] + 0.015, c[1], c[2]), 0.012, PD, segs=10)
        S.lathe(k, [(0.0, 0.0), (0.012, 0.0), (0.055, 0.035), (0.06, 0.05), (0.0, 0.05)], PW, segs=16,
                at=S.axis_frame(Vector((0.20, 0.0, 1.345)), Vector((0.20, 0.0, 1.0))) @ Matrix.Translation((0, 0, -0.05)))
        # flex shaft: rod clamped at -x back, hook, motor, sheath to the handpiece on the bench, pedal on the floor
        bx(k, (-0.84, -0.33, 0.835), (-0.78, -0.30, 0.92), PD, bev=0.004)
        k.cyl((-0.81, -0.315, 0.92), (-0.81, -0.315, 1.62), 0.008, AS, segs=8)
        k.cyl((-0.81, -0.315, 1.62), (-0.66, -0.20, 1.62), 0.006, AS, segs=8)
        S.sweep(k, [(-0.66, -0.20, 1.62), (-0.655, -0.195, 1.595), (-0.66, -0.20, 1.575)], S.circle(0.0025, 6), AS,
                core=False)
        S.lathe(k, [(0.0, 1.33), (0.022, 1.33), (0.05, 1.36), (0.052, 1.52), (0.042, 1.56), (0.0, 1.565)], PD, segs=16,
                at=at(-0.66, -0.20, 0.0))
        S.sweep(k, [(-0.66, -0.20, 1.565), (-0.66, -0.20, 1.575)], S.circle(0.004, 6), AS, core=False)
        sheath = [(-0.66, -0.20, 1.33), (-0.66, -0.19, 1.20), (-0.63, -0.14, 1.05), (-0.55, -0.06, 0.94),
                  (-0.42, 0.02, 0.89), (-0.30, 0.07, ZT + 0.012), (-0.18, 0.12, ZT + 0.012)]
        S.sweep(k, sheath, S.circle(0.0075, 8), RGRIP, core=False)
        k.cyl((-0.18, 0.12, ZT + 0.012), (-0.06, 0.16, ZT + 0.011), 0.0095, AS, segs=10)
        k.cyl((-0.06, 0.16, ZT + 0.011), (-0.035, 0.168, ZT + 0.010), 0.003, SS, segs=6)
        S.plate(k, [(-0.11, 0.0), (0.11, 0.0), (0.11, 0.045), (-0.11, 0.025)], -0.09, 0.09, PD, chamfer=0.004,
                at=Matrix.Translation((0.0, 0.10, 0.0)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        S.sweep(k, [(0.0, 0.0, 0.01), (0.05, -0.12, 0.006), (0.25, -0.28, 0.006), (0.29, -0.33, 0.25)],
                S.circle(0.003, 6), PD, core=False)
        # ring mandrel along x on the bench at +x
        S.lathe(k, [(0.0, 0.0), (0.005, 0.0), (0.013, 0.30), (0.016, 0.305), (0.016, 0.43), (0.0, 0.435)], SS, segs=12,
                at=Matrix.Translation((0.30, -0.10, ZT + 0.016)) @ Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1))))
        # steel bench block, parts tray
        bx(k, (0.33, 0.06, ZT), (0.43, 0.16, ZT + 0.022), SS, bev=0.002)
        bx(k, (0.52, -0.02, ZT), (0.64, 0.06, ZT + 0.004), PD, bev=0.002)
        for x0 in (0.52, 0.636):
            bx(k, (x0, -0.02, ZT + 0.004), (x0 + 0.004, 0.06, ZT + 0.018), PD, bev=0.001)
        for y0 in (-0.02, 0.056):
            bx(k, (0.524, y0, ZT + 0.004), (0.636, y0 + 0.004, ZT + 0.018), PD, bev=0.001)
        bx(k, (0.578, -0.016, ZT + 0.004), (0.582, 0.056, ZT + 0.014), PD, bev=0.0)
        # two pairs of pliers lying on the top at -x of the cut-out
        for (cx, cy, rot, jaw) in ((-0.40, 0.05, 20.0, 0.055), (-0.47, -0.08, -35.0, 0.045)):
            fr = Matrix.Translation((cx, cy, ZT)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
            k.push(fr)
            S.plate(k, [(0.0, -0.007), (jaw, -0.0025), (jaw, 0.0025), (0.0, 0.007)], 0.002, 0.010, TSD, chamfer=0.0008)
            k.cyl((0.0, 0.0, 0.0015), (0.0, 0.0, 0.0105), 0.009, TSD, segs=10)
            for s in (1, -1):
                pts = [(-0.005, s * 0.004, 0.006), (-0.04, s * 0.012, 0.006), (-0.10, s * 0.022, 0.006),
                       (-0.125, s * 0.020, 0.006)]
                S.sweep(k, pts, S.rounded_rect(0.012, 0.009, 0.004, 1), RGRIP, core=False)
            k.pop()
        # needle files and tweezers
        for i, (cx, cy, rot) in enumerate(((-0.55, 0.12, 8.0), (-0.56, 0.15, 3.0), (-0.54, 0.18, -4.0))):
            fr = Matrix.Translation((cx, cy, ZT)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
            k.push(fr)
            bx(k, (-0.08, -0.0025, 0.0), (0.08, 0.0025, 0.0035 if i != 1 else 0.003), TSD, bev=0.0006)
            k.cyl((-0.08, 0.0, 0.0018), (-0.14, 0.0, 0.0018), 0.0019, TSD, segs=6)
            k.pop()
        fr = Matrix.Translation((0.20, 0.22, ZT)) @ Matrix.Rotation(math.radians(70), 4, "Z")
        k.push(fr)
        S.plate(k, [(-0.06, -0.004), (0.06, -0.0008), (0.06, 0.0008), (-0.06, 0.004)], 0.0, 0.0018, SS, chamfer=0.0004)
        k.pop()
    r.wear = wear_rules([dict(box=((-0.14, -0.5, 0.0), (0.14, 0.5, 0.06)), soft=0.03, r=0.5, parts={"Kit"}),
                         dict(box=((-0.68, -0.22, 1.3), (-0.64, -0.18, 1.58)), soft=0.02, g=0.4, parts={"Kit"})])
    r.host = "Bench"
    r.footprint = None
    r.place = [("Bench kit", (9.55, 0.0, 8.25), 270.0, None)]
    r.lods = True
    r.states = {"rest": {}}
    r.sides = []
    r.details = [("tools", "rest", (-0.3, 0.1, 0.86), (0.2, 1.0, 0.9), 0.55),
                 ("flex_shaft", "rest", (-0.62, -0.15, 1.35), (0.4, 1.0, 0.1), 0.8)]
    return r


# ---------------------------------------------------------------- parts cabinet

def parts_cabinet():
    W, D, H = 1.0, 0.5, 1.8
    r = _rig("SM_Furn_PartsCabinet_A", "Cabinet",
             "The workshop's steel parts cabinet (Parts Cabinet): light grey powder-coated steel, a bank of 24 small "
             "drawers (4 x 6, 240 x 145 mm fronts) with label holders and pull lips for findings, stones and spares, "
             "over a two-door cupboard with a swing handle and cylinder lock, recessed plinth",
             reference=[dict(what="steel drawer cabinet 1000 x 500 x 1800 (the builder box; workshop drawer cabinets "
                                  "come 1000 to 1950 high, 500 to 600 deep: stated, not fetched)", key="outside",
                             ref_m=[1.0, 0.5, 1.8], source="builder box; stated range")])
    body = r.part("Body", note="steel carcass: sides, back, top, rails, plinth, the 24 small drawers as one mesh "
                               "(gameplay is not expected to open them; split them if it does)")
    yf = D / 2
    with Frame(body):
        for x0, x1 in ((-W / 2, -W / 2 + 0.02), (W / 2 - 0.02, W / 2)):
            bx(body, (x0, -D / 2, 0.0), (x1, yf, H), PEG, bev=0.002, skip=("-z",))
        bx(body, (-W / 2 + 0.02, -D / 2, 0.0), (W / 2 - 0.02, -D / 2 + 0.01, H), PEG, bev=0.0, skip=("-z",))
        bx(body, (-W / 2 + 0.02, -D / 2, H - 0.02), (W / 2 - 0.02, yf, H), PEG, bev=0.002)
        bx(body, (-W / 2 + 0.02, 0.18, 0.0), (W / 2 - 0.02, 0.20, 0.055), PD, bev=0.001, skip=("-z",))
        bx(body, (-W / 2 + 0.02, -D / 2 + 0.01, 0.055), (W / 2 - 0.02, yf - 0.02, 0.07), PEG, bev=0.0)
        bx(body, (-W / 2 + 0.02, -D / 2 + 0.01, 0.855), (W / 2 - 0.02, yf, 0.885), PEG, bev=0.0015)
        bx(body, (-W / 2 + 0.02, -D / 2 + 0.01, 0.45), (W / 2 - 0.02, yf - 0.03, 0.46), PEG, bev=0.0)
        cols, rows = 4, 6
        bx(body, (-W / 2 + 0.02, yf - 0.03, 0.885), (W / 2 - 0.02, yf - 0.02, H - 0.02), PD, bev=0.0)
        x0, x1, z0, z1 = -W / 2 + 0.02, W / 2 - 0.02, 0.888, H - 0.022
        cw, rh = (x1 - x0) / cols, (z1 - z0) / rows
        for c in range(cols):
            for rr in range(rows):
                a, b = x0 + c * cw + 0.0015, x0 + (c + 1) * cw - 0.0015
                za, zb = z0 + rr * rh + 0.0015, z0 + (rr + 1) * rh - 0.0015
                bx(body, (a, yf - 0.015, za), (b, yf, zb), PEG, bev=0.001)
                cx = (a + b) / 2
                bx(body, (cx - 0.04, yf, zb - 0.040), (cx + 0.04, yf + 0.003, zb - 0.012), SS, bev=0.0, core=False)
                body.box((cx - 0.036, yf + 0.003, zb - 0.037), (cx + 0.036, yf + 0.0034, zb - 0.015), PAPER, core=False)
                bx(body, (cx - 0.06, yf, za + 0.014), (cx + 0.06, yf + 0.016, za + 0.024), PEG, bev=0.0, core=False)
    grid_cuts(body, zs=(0.12, 1.2), xs=(-0.25, 0.25))
    for name, hx in (("Door_Left", 0.48), ("Door_Right", -0.48)):
        p, (xa, xb), deg = door(r, name, hx, yf - 0.02, 0.072, 0.4785, max_deg=110.0,
                                note="steel cupboard door, hinged on its outer edge")
        with Frame(p):
            bx(p, (xa, yf - 0.02, 0.072), (xb, yf, 0.852), PEG, bev=0.002)
            if hx < 0:
                fx = xb - 0.04
                bx(p, (fx - 0.018, yf, 0.40), (fx + 0.018, yf + 0.008, 0.56), PD, bev=0.003, core=False)
                bx(p, (fx - 0.008, yf + 0.008, 0.43), (fx + 0.008, yf + 0.026, 0.53), PD, bev=0.004, core=False)
                p.cyl((fx, yf + 0.008, 0.58), (fx, yf + 0.012, 0.58), 0.008, SS, segs=12, core=False)
            hz = xb - 0.01 if hx > 0 else xa + 0.01
            for zc in (0.15, 0.77):
                p.cyl((hx, yf + 0.004, zc - 0.03), (hx, yf + 0.004, zc + 0.03), 0.005, PEG, segs=8, core=False)
        grid_cuts(p, zs=(0.38, 0.6, 0.2), xs=((xb - 0.1) if hx < 0 else (xa + 0.1),))
    rules = [
        dict(box=((-0.5, 0.17, -0.01), (0.5, 0.27, 0.13)), soft=0.05, r=0.6, edge=0.4),
        dict(box=((-0.5, 0.24, 0.88), (0.5, 0.29, 1.55)), soft=0.05, r=0.2, g=0.5, parts={"Body"}, face=(0, 1, 0)),
        dict(box=((-0.5, 0.24, 0.88), (0.5, 0.29, 1.55)), soft=0.03, r=0.5, edge=0.9, parts={"Body"}),
        dict(box=((-0.1, 0.24, 0.35), (0.0, 0.29, 0.62)), soft=0.05, r=0.45, g=0.7, parts={"Door_Right"}),
        dict(box=((-0.5, 0.24, 0.72), (0.5, 0.29, 0.86)), soft=0.03, r=0.45, edge=0.8),
    ]
    r.wear = wear_rules(rules, dust_above=H - 0.005, dust=0.7)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    r.place = [("Parts Cabinet", (7.1, 0.0, 7.35), 0.0, "Ground/Props/Parts Cabinet")]
    r.builder = [("Ground/Props/Parts Cabinet", (6.6, 0.0, 7.1), (7.6, 1.8, 7.6))]
    r.checks["outside"] = [W, D, H]
    r.states = {"closed": {}, "open": {"Door_Left": 100.0, "Door_Right": 70.0}}
    r.sides = []
    r.details = [("drawers", "closed", (0.0, 0.25, 1.3), (0.2, 1.0, 0.15), 0.9),
                 ("handle", "closed", (-0.04, 0.25, 0.5), (-0.3, 1.0, 0.2), 0.45)]
    return r


# ---------------------------------------------------------------- steel shelving

def _angle(p, x, y, sx, sy, z0, z1, slot=GV, a=0.035, t=0.002):
    """An L-angle upright with its corner at (x, y), the legs running to sx and sy (+-1)."""
    xa, xb = sorted([x, x + sx * a])
    ya, yb = sorted([y, y + sy * t])
    bx(p, (xa, ya, z0), (xb, yb, z1), slot, bev=0.0005)
    xa, xb = sorted([x, x + sx * t])
    ya, yb = sorted([y + sy * t, y + sy * a])
    bx(p, (xa, ya, z0), (xb, yb, z1), slot, bev=0.0005)


def shelving(variant):
    L = 1.2 if variant == "A" else 1.6
    D, H = 0.5, 2.0
    piece = "Stock Shelves" if variant == "A" else "Strong Room Shelves"
    r = _rig(f"SM_Furn_Shelving_Steel_{variant}", f"Shelf{variant}",
             f"{piece}: boltless galvanised steel shelving {round(L * 1000)} x 500 x 2000, four 35 mm angle uprights "
             "with plastic feet, five shelves (bottom 80 mm, then the builder's boards topped at 0.45, 0.9, 1.35, 1.8 m) "
             "with 30 mm folded edges, X bracing at the back, and the room's stock on it; the 0.9 m shelf is left clear "
             "where the level puts its loot",
             reference=[dict(what=f"galvanised boltless shelving {round(L * 1000)} x 500 x 2000 with 5 shelves (a stock "
                                  "size; stated, not fetched)", key="outside", ref_m=[L, D, H],
                             source="builder box; stock shelving sizes (not fetched)"),
                        dict(what="shelf tops as the builder (loot on the 0.9 m board)", key="tops",
                             ref_m=[0.45, 0.9, 1.35, 1.8], source="JewellerBuilder.Shelf")])
    f = r.part("Frame", note="uprights, feet, shelves, X bracing")
    tops = [0.08, 0.45, 0.9, 1.35, 1.8]
    with Frame(f):
        for (x, sx) in ((-L / 2, 1), (L / 2, -1)):
            for (y, sy) in ((-D / 2, 1), (D / 2, -1)):
                _angle(f, x, y, sx, sy, 0.012, H)
                xa, xb = sorted([x, x + sx * 0.038])
                ya, yb = sorted([y, y + sy * 0.038])
                bx(f, (xa, ya, 0.0), (xb, yb, 0.012), PD, bev=0.002, skip=("-z",))
        for zt in tops:
            bx(f, (-L / 2 + 0.003, -D / 2 + 0.003, zt - 0.0012), (L / 2 - 0.003, D / 2 - 0.003, zt), GV, bev=0.0)
            for (a, b) in (((-L / 2 + 0.0025, -D / 2 + 0.0025), (L / 2 - 0.0025, -D / 2 + 0.004)),
                           ((-L / 2 + 0.0025, D / 2 - 0.004), (L / 2 - 0.0025, D / 2 - 0.0025))):
                bx(f, (a[0], a[1], zt - 0.03), (b[0], b[1], zt), GV, bev=0.0)
            for (a, b) in (((-L / 2 + 0.0025, -D / 2 + 0.004), (-L / 2 + 0.004, D / 2 - 0.004)),
                           ((L / 2 - 0.004, -D / 2 + 0.004), (L / 2 - 0.0025, D / 2 - 0.004))):
                bx(f, (a[0], a[1], zt - 0.03), (b[0], b[1], zt), GV, bev=0.0)
        for (z0, z1) in ((0.08, 0.9), (0.9, 1.8)):
            for s in (1, -1):
                f.bar((-L / 2 + 0.03, -D / 2 + 0.001, z0 if s > 0 else z1), (L / 2 - 0.03, -D / 2 + 0.001, z1 if s > 0 else z0),
                      0.025, 0.0016, GV, up=(0, 1, 0))
        for xs in (-L / 2 + 0.012, L / 2 - 0.012):
            f.bar((xs, -D / 2 + 0.03, 0.08), (xs, D / 2 - 0.03, 0.9), 0.02, 0.0016, GV, up=(1, 0, 0))
    grid_cuts(f, xs=(-L / 2 + 0.1, L / 2 - 0.1))
    s = r.part("Stock", note="what is kept on the shelves (cartons, jewellery packaging, document boxes); none on "
                             "the 0.9 m shelf where the level's loot sits")
    with Frame(s):
        if variant == "A":
            _carton(s, -0.55, -0.22, 1.8, -0.17, 0.10, 2.0 - 0.012)
            _carton(s, -0.14, -0.22, 1.8, 0.24, 0.10, 1.96)
            for i in range(3):
                bx(s, (0.30, -0.20 + i * 0.002, 1.35 + i * 0.07), (0.56, 0.12, 1.35 + (i + 1) * 0.07 - 0.002), PAPER,
                   bev=0.002)
            for i in range(4):
                bx(s, (-0.52 + i * 0.105, -0.18, 1.35), (-0.42 + i * 0.105, 0.04, 1.35 + 0.05 + 0.02 * (i % 2)), PD,
                   bev=0.002)
            bx(s, (-0.06, -0.21, 1.35), (0.22, 0.15, 1.35 + 0.18), PAPER, bev=0.002)
            _label(s, "GIFT BOXES", (0.08, 0.15, 1.35 + 0.12), (0, 1, 0), (0, 0, 1), 0.016, 0.24, 0.03, PAPER)
            _carton(s, -0.56, -0.21, 0.45, -0.06, 0.17, 0.45 + 0.30)
            _carton(s, 0.02, -0.21, 0.45, 0.36, 0.11, 0.45 + 0.22)
            for i in range(5):
                bx(s, (0.40, -0.20, 0.45 + i * 0.012), (0.56, 0.08, 0.45 + (i + 1) * 0.012 - 0.001), PW, bev=0.002)
            s.cyl((-0.50, 0.0, 0.08 + 0.15), (0.20, 0.0, 0.08 + 0.15), 0.15, PW, segs=14, core=False)
            _carton(s, 0.25, -0.21, 0.08, 0.56, 0.17, 0.08 + 0.33)
        else:
            for i, (a, b, word) in enumerate(((-0.76, -0.42, "VALUATIONS"), (-0.40, -0.06, "INSURANCE"),
                                              (-0.04, 0.30, "REPAIRS"))):
                bx(s, (a, -0.21, 1.8), (b, 0.15, 1.8 + 0.155), CARD, bev=0.002)
                _label(s, word, ((a + b) / 2, 0.15, 1.8 + 0.09), (0, 1, 0), (0, 0, 1), 0.017, b - a - 0.04, 0.03, PAPER)
            for i in range(3):
                x0 = -0.76 + i * 0.36
                bx(s, (x0, -0.22, 1.35), (x0 + 0.34, 0.16, 1.35 + 0.20), PM, bev=0.006)
                bx(s, (x0 - 0.004, -0.224, 1.35 + 0.20), (x0 + 0.344, 0.164, 1.35 + 0.215), PM, bev=0.004)
            bx(s, (-0.76, -0.21, 0.9), (-0.40, 0.13, 0.9 + 0.12), CARD, bev=0.002)
            _label(s, "ENVELOPES", (-0.58, 0.13, 0.9 + 0.07), (0, 1, 0), (0, 0, 1), 0.016, 0.33, 0.025, PAPER)
            _carton(s, -0.74, -0.21, 0.45, -0.30, 0.16, 0.45 + 0.26)
            _carton(s, -0.26, -0.21, 0.45, 0.10, 0.10, 0.45 + 0.20)
            _carton(s, -0.30, -0.21, 0.08, 0.30, 0.20, 0.08 + 0.32)
    r.dressing = {"Stock"}
    r.wear = wear_rules([dict(box=((-L / 2, D / 2 - 0.04, 0.0), (L / 2, D / 2 + 0.01, H)), soft=0.02, r=0.4, edge=0.9,
                               parts={"Frame"}),
                          dict(box=((-L / 2 - 0.01, -D / 2, 0.0), (L / 2 + 0.01, D / 2 + 0.01, 0.15)), soft=0.05, r=0.6,
                               edge=0.4, parts={"Frame"})],
                         dust_above=0.05, dust=0.35, dust_parts={"Stock"})
    r.footprint = ((-L / 2, -D / 2, 0.0), (L / 2, D / 2, H))
    zc = 10.5 if variant == "A" else 12.8
    r.place = [(piece, (7.05, 0.0, zc), 90.0, f"Ground/Props/{piece}")]
    r.builder = [(f"Ground/Props/{piece} (Back, End South, End North, Boards)", (6.8, 0.0, zc - L / 2), (7.3, 2.0, zc + L / 2))]
    if variant == "A":
        r.keep_clear = [("watch box (Loot)", (6.95, 0.9, 10.0), (7.25, 1.05, 10.4)),
                        ("watch box (Loot) #2", (6.95, 0.9, 10.6), (7.25, 1.05, 11.0))]
    else:
        r.keep_clear = [("gold bar case (Loot)", (6.95, 0.9, 12.3), (7.25, 1.0, 12.75))]
    r.checks["outside"] = [L, D, H]
    r.checks["tops"] = [0.45, 0.9, 1.35, 1.8]
    r.states = {"rest": {}}
    r.sides = []
    r.details = [("corner", "rest", (L / 2, D / 2, 0.9), (0.6, 1.0, 0.2), 0.55),
                 ("stock", "rest", (0.0, 0.25, 1.45), (0.1, 1.0, 0.1), 1.3)]
    return r


# ---------------------------------------------------------------- longspan racking

def racking():
    W, D, H = 3.6, 0.85, 2.4
    r = _rig("SM_Furn_Racking_Longspan_A", "Racking",
             "Storage racking (Storage Shelves): two bays of light grey longspan shelving, 2400 high frames of 50 mm box "
             "uprights with welded lacing and base plates, 100 mm step beams front and back, 18 mm chipboard decks at "
             "1.24, 1.79 and 2.34 m (the builder's boards), nothing below 1.14 m so the north bay's foot is the "
             "crouching hiding spot; the stock on the decks is SM_Prop_Storage_Stock_A (the top deck is 60 mm under the "
             "basement ceiling)",
             reference=[dict(what="longspan bays 1.8 m, frames 0.85 m deep, 2.4 m high (builder; longspan beams run "
                                  "1.2 to 2.4 m, frames 0.3 to 1.2 m: stated, not fetched)", key="outside",
                             ref_m=[3.6, 0.85, 2.4], source="JewellerBuilder.Racking; stated range"),
                        dict(what="deck tops", key="tops", ref_m=[1.24, 1.79, 2.34], source="JewellerBuilder.Racking")])
    f = r.part("Frame", note="three upright frames, step beams, decks, deck supports")
    frames = [(1.75, 1.8), (-0.025, 0.025), (-1.8, -1.75)]
    tops = [1.24, 1.79, 2.34]
    with Frame(f):
        for (x0, x1) in frames:
            for (y0, y1) in ((-D / 2, -D / 2 + 0.05), (D / 2 - 0.05, D / 2)):
                bx(f, (x0, y0, 0.006), (x1, y1, H), PEG, bev=0.002, skip=())
                bx(f, (max(x0 - 0.025, -W / 2), y0, 0.0), (min(x1 + 0.025, W / 2), y1, 0.006), PEG, bev=0.0, skip=("-z",))
            xm = (x0 + x1) / 2
            ys = (-D / 2 + 0.05, D / 2 - 0.05)
            for zz in (0.15, 2.25):
                f.bar((xm, ys[0], zz), (xm, ys[1], zz), 0.03, 0.02, PEG, up=(1, 0, 0), bevel=0.0)
            zs = [0.15, 0.55, 0.95, 1.35, 1.75, 2.25]
            for i in range(len(zs) - 1):
                a = (xm, ys[i % 2], zs[i])
                b = (xm, ys[(i + 1) % 2], zs[i + 1])
                f.bar(a, b, 0.025, 0.02, PEG, up=(1, 0, 0), bevel=0.0)
        bays = [(-1.75, -0.025), (0.025, 1.75)]
        for zt in tops:
            for (a, b) in bays:
                for (y0, y1, ylip) in ((D / 2 - 0.05, D / 2, D / 2 - 0.03), (-D / 2, -D / 2 + 0.05, -D / 2 + 0.03)):
                    bx(f, (a, y0, zt - 0.10), (b, y1, zt - 0.018), PEG, bev=0.0015)
                    lo, hi = sorted([ylip, y1 if ylip > 0 else y0])
                    bx(f, (a, lo, zt - 0.018), (b, hi, zt), PEG, bev=0.0015)
                n = 3
                span = (b - a) / n
                for i in range(n):
                    bx(f, (a + i * span + 0.002, -D / 2 + 0.03, zt - 0.018), (a + (i + 1) * span - 0.002, D / 2 - 0.03, zt),
                       CHIP, bev=0.0)
                for xs in (a + (b - a) / 3, a + 2 * (b - a) / 3):
                    bx(f, (xs - 0.02, -D / 2 + 0.05, zt - 0.048), (xs + 0.02, D / 2 - 0.05, zt - 0.018), GV, bev=0.0)
    grid_cuts(f, zs=(0.12, 0.3))
    rules = [dict(box=((-W / 2, D / 2 - 0.06, -0.01), (W / 2, D / 2 + 0.01, 0.45)), soft=0.1, r=0.75, edge=0.5,
                  parts={"Frame"}),
             dict(box=((-W / 2, D / 2 - 0.06, 1.1), (W / 2, D / 2 + 0.01, 1.85)), soft=0.05, r=0.35, edge=0.9,
                  parts={"Frame"})]
    r.wear = wear_rules(rules, dust_above=1.2, dust=0.45)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    r.place = [("Storage Shelves", (4.025, -2.6, 7.2), 90.0, "Basement/Props/Storage Shelves")]
    r.builder = [("Basement/Props/Storage Shelves (Uprights, Boards)", (3.6, -2.6, 5.4), (4.45, -0.2, 9.0))]
    r.volumes = [("Storage Racking hiding spot (north bay foot, 1.2 m clear)", (3.65, -2.6, 7.25), (4.4, -1.47, 8.95)),
                 ("South bay foot (kept clear: no collider there)", (3.65, -2.6, 5.45), (4.4, -1.47, 7.15))]
    r.checks["outside"] = [W, D, H]
    r.checks["tops"] = tops
    r.states = {"rest": {}}
    r.sides = []
    r.details = [("upright_foot", "rest", (1.775, 0.4, 0.2), (-0.5, 1.0, 0.3), 0.8),
                 ("deck", "rest", (0.9, 0.42, 1.3), (0.2, 1.0, 0.2), 1.4)]
    return r


def storage_stock():
    r = _rig("SM_Prop_Storage_Stock_A", "StorageStock",
             "What the shop keeps on the storage racking (render only, the racking's pivot): archive boxes and seasonal "
             "window and display stock in taped and labelled cartons on the 1.24 and 1.79 m decks, a poster tube, a "
             "paint tin; nothing on the floor under either bay",
             reference=[dict(what="archive and shipping cartons 340 to 500 wide (stated)", key="none", ref_m=None,
                             source="stated")])
    W, D = 3.6, 0.85
    s = r.part("Stock", note="archive boxes and seasonal shop stock on the 1.24 and 1.79 m decks")
    with Frame(s):
        y0 = -0.38
        items = [
            (1.24, [(0.06, 0.44, 0.34, "WINDOW XMAS"), (0.48, 0.86, 0.30, None), (0.92, 1.30, 0.34, "ARCHIVE 2019-21"),
                    (1.34, 1.70, 0.25, None)]),
            (1.24, [(-1.70, -1.30, 0.30, "DISPLAY STANDS"), (-1.24, -0.86, 0.34, None), (-0.80, -0.44, 0.25, None)]),
            (1.79, [(0.10, 0.48, 0.30, "ARCHIVE 2022-24"), (0.54, 0.92, 0.30, None), (1.10, 1.60, 0.36, None)]),
            (1.79, [(-1.62, -1.24, 0.30, None), (-1.18, -0.80, 0.30, None), (-0.70, -0.20, 0.22, None)]),
        ]
        for zt, row in items:
            for (a, b, h, word) in row:
                if word:
                    _archive(s, a, y0, zt, b, 0.30, zt + h)
                    _label(s, word, ((a + b) / 2, 0.2975, zt + h * 0.45), (0, 1, 0), (0, 0, 1), 0.026, b - a - 0.04, 0.045,
                           PAPER)
                else:
                    _carton(s, a, y0, zt, b, 0.30, zt + h)
        s.cyl((-0.15, -0.30, 1.24 + 0.06), (-0.15, 0.36, 1.24 + 0.06), 0.06, CARD, segs=10, core=False)
        S.lathe(s, [(0.0, 1.79), (0.074, 1.79), (0.074, 1.79 + 0.19), (0.066, 1.79 + 0.2), (0.0, 1.79 + 0.2)], SS,
                segs=14, at=at(1.0, 0.1, 0.0))
    r.wear = wear_rules([dict(box=((-W / 2, -D / 2, 1.2), (W / 2, D / 2, 2.4)), soft=0.01, r=0.35, edge=0.9, vary=0.7)],
                        dust_above=1.2, dust=0.5)
    r.host = "Racking"
    r.footprint = None
    r.place = [("Storage stock", (4.025, -2.6, 7.2), 90.0, None)]
    r.volumes = [("Storage Racking hiding spot (north bay foot, 1.2 m clear)", (3.65, -2.6, 7.25), (4.4, -1.47, 8.95)),
                 ("South bay foot (kept clear: no collider there)", (3.65, -2.6, 5.45), (4.4, -1.47, 7.15))]
    r.states = {"rest": {}}
    r.sides = []
    r.details = [("labels", "rest", (-1.5, 0.3, 1.4), (0.2, 1.0, 0.1), 1.0)]
    return r


# ---------------------------------------------------------------- crate stack

def _euro_crate(p, x0, y0, z0, along_x, h=0.32, slot=PM, label=True, rim_bev=0.0015):
    """A 600 x 400 x h Euro stacking container (VDA 4500 / EN 13199 footprint), open top, hand holes in the short
    ends, a rim, vertical ribs on the long sides."""
    L, Wd = (0.6, 0.4) if along_x else (0.4, 0.6)
    X0, Y0 = x0, y0
    x1, y1, z1 = x0 + L, y0 + Wd, z0 + h
    # walls stand 3 mm inside the rim's outline, on a foot 10 mm inside it (the stacking step)
    x0, y0, x1, y1 = x0 + 0.003, y0 + 0.003, x1 - 0.003, y1 - 0.003
    t = 0.004
    bx(p, (x0 + 0.007, y0 + 0.007, z0), (x1 - 0.007, y1 - 0.007, z0 + 0.016), slot, bev=0.0, skip=("-z",) if z0 < 1e-6 else ())
    z0 = z0 + 0.010
    bx(p, (x0 + 0.01, y0 + 0.01, z0), (x1 - 0.01, y1 - 0.01, z0 + 0.006), slot, bev=0.0, skip=("-z",) if z0 < 1e-6 else ())

    wb = 0.001 if rim_bev > 0 else 0.0

    def wall_x(y_a, y_b, holes):
        bx(p, (x0, y_a, z0 + 0.006), (x1, y_b, z1 - 0.012), slot, bev=wb)

    def wall_y(x_a, x_b, hole):
        zh0, zh1 = z1 - 0.075, z1 - 0.040
        ya, yb = (y0 + t, y1 - t)
        ym0, ym1 = (y0 + y1) / 2 - 0.06, (y0 + y1) / 2 + 0.06
        bx(p, (x_a, ya, z0 + 0.006), (x_b, yb, zh0), slot, bev=wb)
        bx(p, (x_a, ya, zh1), (x_b, yb, z1 - 0.012), slot, bev=0.0)
        bx(p, (x_a, ya, zh0), (x_b, ym0, zh1), slot, bev=0.0)
        bx(p, (x_a, ym1, zh0), (x_b, yb, zh1), slot, bev=0.0)

    if along_x:
        wall_x(y0, y0 + t, None)
        wall_x(y1 - t, y1, None)
        wall_y(x0, x0 + t, True)
        wall_y(x1 - t, x1, True)
    else:
        bx(p, (x0 + t, y0, z0 + 0.006), (x1 - t, y0 + t, z1 - 0.075), slot, bev=wb)
        bx(p, (x0 + t, y0, z1 - 0.040), (x1 - t, y0 + t, z1 - 0.012), slot, bev=0.0)
        bx(p, (x0 + t, y0, z1 - 0.075), ((x0 + x1) / 2 - 0.06, y0 + t, z1 - 0.040), slot, bev=0.0)
        bx(p, ((x0 + x1) / 2 + 0.06, y0, z1 - 0.075), (x1 - t, y0 + t, z1 - 0.040), slot, bev=0.0)
        bx(p, (x0 + t, y1 - t, z0 + 0.006), (x1 - t, y1, z1 - 0.075), slot, bev=wb)
        bx(p, (x0 + t, y1 - t, z1 - 0.040), (x1 - t, y1, z1 - 0.012), slot, bev=0.0)
        bx(p, (x0 + t, y1 - t, z1 - 0.075), ((x0 + x1) / 2 - 0.06, y1, z1 - 0.040), slot, bev=0.0)
        bx(p, ((x0 + x1) / 2 + 0.06, y1 - t, z1 - 0.075), (x1 - t, y1, z1 - 0.040), slot, bev=0.0)
        bx(p, (x0, y0 + t, z0 + 0.006), (x0 + t, y1 - t, z1 - 0.012), slot, bev=wb)
        bx(p, (x1 - t, y0 + t, z0 + 0.006), (x1, y1 - t, z1 - 0.012), slot, bev=wb)
    # rim (inside the 600 x 400 envelope, the real rim is flush with the walls' outside)
    xo0, yo0, xo1, yo1 = X0, Y0, X0 + L, Y0 + Wd
    for (a, b) in (((xo0, yo0, z1 - 0.022), (xo1, yo0 + 0.015, z1)), ((xo0, yo1 - 0.015, z1 - 0.022), (xo1, yo1, z1)),
                   ((xo0, yo0 + 0.015, z1 - 0.022), (xo0 + 0.015, yo1 - 0.015, z1)),
                   ((xo1 - 0.015, yo0 + 0.015, z1 - 0.022), (xo1, yo1 - 0.015, z1))):
        bx(p, a, b, slot, bev=rim_bev)
    if label:
        if along_x:
            p.box((x0 - 0.0006, y0 + 0.13, z0 + 0.10), (x0, y0 + 0.27, z0 + 0.17), PAPER, core=False)
        else:
            p.box((x0 + 0.13, y0 - 0.0006, z0 + 0.10), (x0 + 0.27, y0, z0 + 0.17), PAPER, core=False)


def crates():
    r = _rig("SM_Prop_Crates_Stack_A", "Crates",
             "Storage Crates: two layers of four grey 600 x 400 x 320 Euro stacking containers laid as a pinwheel "
             "(1000 x 1000) with two taped cartons on top, 1.0 m high: the shop's packaging and display spares",
             reference=[dict(what="Euro container 600 x 400 (VDA 4500 / EN 13199-1 footprint), 320 high (a standard "
                                  "height); stated, not fetched", key="crate", ref_m=[0.6, 0.4, 0.32],
                             source="VDA 4500 / EN 13199-1 (not fetched)")])
    c = r.part("Stack", note="eight containers and two cartons")
    pin1 = [(-0.5, -0.5, True), (0.1, -0.5, False), (-0.1, 0.1, True), (-0.5, -0.1, False)]
    pin2 = [(-0.5, -0.5, False), (-0.1, -0.5, True), (0.1, -0.1, False), (-0.5, 0.1, True)]
    with Frame(c):
        for (x, y, ax) in pin1:
            _euro_crate(c, x, y, 0.0, ax, rim_bev=0.0)
        for (x, y, ax) in pin2:
            _euro_crate(c, x, y, 0.32, ax)
        _carton(c, -0.49, -0.49, 0.64, 0.10, -0.11, 1.0)
        bx(c, (-0.45, 0.15, 0.346), (-0.13, 0.455, 0.43), FF, bev=0.006)
        bx(c, (-0.11, 0.16, 0.346), (0.05, 0.31, 0.47), CARD, bev=0.002)
        _carton(c, 0.08, 0.06, 0.64, 0.46, 0.46, 0.89, tape=True)
        for i in range(2):
            bx(c, (0.12, -0.45 + i * 0.002, 0.64 + 0.003 + i * 0.016), (0.46, 0.0, 0.64 + 0.003 + (i + 1) * 0.016 - 0.002),
               CARD, bev=0.0)
    r.wear = wear_rules([dict(box=((-0.5, -0.5, 0.0), (0.5, 0.5, 0.64)), soft=0.01, r=0.45, edge=0.9, vary=0.7)])
    r.footprint = ((-0.5, -0.5, 0.0), (0.5, 0.5, 1.0))
    r.place = [("Storage Crates", (9.0, -2.6, 5.8), 0.0, "Basement/Props/Storage Crates")]
    r.builder = [("Basement/Props/Storage Crates", (8.5, -2.6, 5.3), (9.5, -1.6, 6.3))]
    r.checks["crate"] = [0.6, 0.4, 0.32]
    r.states = {"rest": {}}
    r.sides = [("back", (0, -1, 0))]
    r.details = [("handhole", "rest", (-0.5, -0.3, 0.6), (-1.0, 0.3, 0.2), 0.6)]
    return r


# ---------------------------------------------------------------- pine packing crate

def pine_crate():
    W, D, H = 0.8, 0.6, 0.8
    r = _rig("SM_Prop_Crate_Pine_A", "PineCrate",
             "Window Crate: a sawn-pine packing crate (800 x 600 x 800) that the shop keeps under the basement window: "
             "sheathing boards in a battened frame, two skids, a nailed lid worn where it is stood on, stencilled "
             "handling marks. The player climbs on it to the window",
             reference=[dict(what="made-to-measure export crate, 18 mm boards on 22 x 70 battens (common crate "
                                  "practice; stated, not fetched)", key="outside", ref_m=[W, D, H],
                             source="builder box; stated")])
    c = r.part("Crate", note="boards, battens, skids, lid, stencils")
    T, BW, BT = 0.018, 0.07, 0.022
    with Frame(c):
        for x0, x1 in ((-0.33, -0.23), (0.23, 0.33)):
            bx(c, (x0, -D / 2 + 0.01, 0.0), (x1, D / 2 - 0.01, 0.05), PINE, bev=0.003, skip=("-z",))
        z0, z1 = 0.05, H - T
        n = 5
        # front and back sheathing (y = +-), behind the battens
        for sgn in (1, -1):
            yo = sgn * (D / 2 - BT)
            ya, yb = sorted([yo, yo - sgn * T])
            for i in range(n):
                za = z0 + i * (z1 - z0) / n + 0.0015
                zb = z0 + (i + 1) * (z1 - z0) / n - 0.0015
                bx(c, (-W / 2 + BT, ya, za), (W / 2 - BT, yb, zb), PINE, bev=0.002)
            yba, ybb = sorted([sgn * D / 2, yo])
            for (a, b, za, zb) in ((-W / 2 + BT, W / 2 - BT, z0, z0 + BW), (-W / 2 + BT, W / 2 - BT, z1 - BW, z1),
                                   (-W / 2 + BT, -W / 2 + BT + BW, z0 + BW, z1 - BW), (W / 2 - BT - BW, W / 2 - BT, z0 + BW, z1 - BW)):
                bx(c, (a, yba, za), (b, ybb, zb), PINE, bev=0.003)
        for sgn in (1, -1):
            xo = sgn * (W / 2 - BT)
            xa, xb = sorted([xo, xo - sgn * T])
            for i in range(n):
                za = z0 + i * (z1 - z0) / n + 0.0015
                zb = z0 + (i + 1) * (z1 - z0) / n - 0.0015
                bx(c, (xa, -D / 2 + BT + T, za), (xb, D / 2 - BT - T, zb), PINE, bev=0.002)
            xba, xbb = sorted([sgn * W / 2, xo])
            for (a, b, za, zb) in ((-D / 2, D / 2, z0, z0 + BW), (-D / 2, D / 2, z1 - BW, z1),
                                   (-D / 2, -D / 2 + BW, z0 + BW, z1 - BW), (D / 2 - BW, D / 2, z0 + BW, z1 - BW)):
                bx(c, (xba, a, za), (xbb, b, zb), PINE, bev=0.003)
        for i in range(4):
            xa = -W / 2 + i * W / 4 + 0.002
            xb = -W / 2 + (i + 1) * W / 4 - 0.002
            bx(c, (xa, -D / 2, z1), (xb, D / 2, H), PINE, bev=0.003)
        _label(c, "THIS WAY UP", (0.0, D / 2 - BT, 0.56), (0, 1, 0), (0, 0, 1), 0.045, 0.40, 0.05, PINE)
        for xa_ in (-0.09, 0.09):
            S.plate(c, [(-0.012, -0.035), (0.012, -0.035), (0.012, 0.0), (0.03, 0.0), (0.0, 0.035), (-0.03, 0.0),
                        (-0.012, 0.0)], 0.0, 0.0001, INK, at=S.frame((xa_, D / 2 - BT, 0.47), (-1, 0, 0), (0, 0, 1)), core=False)
        _label(c, "FRAGILE", (0.0, D / 2 - BT, 0.30), (0, 1, 0), (0, 0, 1), 0.055, 0.40, 0.06, PINE)
    grid_cuts(c, ys=(-0.12, 0.12))
    r.wear = wear_rules([dict(box=((-0.3, -0.22, H - 0.001), (0.3, 0.22, H + 0.001)), soft=0.12, r=0.6, g=0.55,
                               face=(0, 0, 1), vary=0.6),
                          dict(box=((-W / 2, -D / 2, H - 0.03), (W / 2, D / 2, H + 0.001)), soft=0.02, r=0.6, edge=0.9),
                          dict(box=((-W / 2, D / 2 - 0.03, 0.0), (W / 2, D / 2 + 0.01, 0.2)), soft=0.05, r=0.5)])
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    r.place = [("Window Crate", (8.35, -2.6, 13.6), 180.0, "Basement/Props/Window Crate")]
    r.builder = [("Basement/Props/Window Crate", (7.95, -2.6, 13.3), (8.75, -1.8, 13.9))]
    r.checks["outside"] = [W, D, H]
    r.states = {"rest": {}}
    r.sides = []
    r.details = [("lid", "rest", (0.0, 0.0, 0.8), (0.3, 0.6, 1.0), 0.7)]
    return r


# ---------------------------------------------------------------- staff locker

def locker():
    W, D, H = 0.8, 0.76, 1.98
    r = _rig("SM_Furn_Locker_Staff_A", "Locker",
             "Staff Locker (EscapePass hiding spot): a full-height single-door steel wardrobe locker, 800 x 760 x 1980, "
             "light grey powder coat, louvred door hung on three knuckle hinges on the east edge, turn handle with "
             "padlock hasp and a number plate, coat rail and two hooks under the top; inside 0.74 x 0.72 m so a standing "
             "body fits with the door shut",
             reference=[dict(what="steel lockers are 1800 to 1980 high; single-door wardrobe lockers 600 to 800 wide "
                                  "(stated, not fetched); the builder box", key="outside", ref_m=[W, D, H],
                             source="builder box (EscapePass.BuildLocker); stated range"),
                        dict(what="door leaf as the builder's Flap: 0.72 x 1.92 x 0.03 m, hinge (Unity 6.76, -2.6, 5.88)",
                             key="leaf", ref_m=[0.72, 1.92, 0.03], source="EscapePass.BuildLocker")])
    b = r.part("Body", note="sides, back, top, base, front flange round the opening, coat rail and hooks")
    with Frame(b):
        for x0, x1 in ((-W / 2, -W / 2 + 0.02), (W / 2 - 0.02, W / 2)):
            bx(b, (x0, -D / 2, 0.0), (x1, D / 2, H), PEG, bev=0.002, skip=("-z",))
        bx(b, (-W / 2 + 0.02, -D / 2, 0.0), (W / 2 - 0.02, -D / 2 + 0.01, H), PEG, bev=0.0, skip=("-z",))
        bx(b, (-W / 2 + 0.02, -D / 2 + 0.01, H - 0.03), (W / 2 - 0.02, D / 2, H), PEG, bev=0.002)
        bx(b, (-W / 2 + 0.02, -D / 2 + 0.01, 0.0), (W / 2 - 0.02, D / 2, 0.012), PEG, bev=0.0015, skip=("-z",))
        bx(b, (-W / 2 + 0.02, D / 2 - 0.02, H - 0.05), (W / 2 - 0.02, D / 2, H - 0.03), PEG, bev=0.0)
        b.cyl((-0.35, 0.0, H - 0.055), (0.35, 0.0, H - 0.055), 0.009, SS, segs=8, core=False)
        for xh in (-0.2, 0.2):
            S.sweep(b, [(xh, -D / 2 + 0.01, H - 0.035), (xh, -D / 2 + 0.05, H - 0.035), (xh, -D / 2 + 0.065, H - 0.065)],
                    S.circle(0.004, 6), SS, core=False)
        for sx in (-1, 1):
            xa_, xb_ = sorted([sx * (W / 2 - 0.02), sx * 0.36])
            bx(b, (xa_, D / 2 - 0.02, 0.012), (xb_, D / 2, H - 0.03), PEG, bev=0.0015)
    grid_cuts(b, zs=(0.15, 0.8, 1.3), ys=(D / 2 - 0.05,))
    p, (xa, xb), deg = door(r, "Door", 0.36, 0.385, 0.0, 0.72, max_deg=90.0,
                            note="the builder's Locker Door leaf (0.72 x 1.92 x 0.03), hinged on the east edge, opens "
                                 "north (the model's +y) by up to 90 degrees")
    with Frame(p):
        yb_, yf_ = 0.385, 0.415
        bx(p, (xa, yb_, 0.01), (xb, yf_, 1.93), PEG, bev=0.002)
        for z0 in (0.13, 1.62):
            for i in range(6):
                zc = z0 + i * 0.03
                bx(p, (-0.16, yf_, zc), (0.16, yf_ + 0.004, zc + 0.012), PEG, bev=0.0015, core=False)
                p.box((-0.15, yf_, zc - 0.006), (0.15, yf_ + 0.0003, zc - 0.0015), PD, core=False)
        hx = xa + 0.06
        bx(p, (hx - 0.02, yf_, 0.95), (hx + 0.02, yf_ + 0.006, 1.13), SS, bev=0.002, core=False)
        p.cyl((hx, yf_ + 0.006, 1.06), (hx, yf_ + 0.018, 1.06), 0.011, SS, segs=12, core=False)
        bx(p, (hx - 0.006, yf_ + 0.018, 1.03), (hx + 0.006, yf_ + 0.032, 1.09), PD, bev=0.004, core=False)
        bx(p, (hx - 0.012, yf_ + 0.006, 0.98), (hx + 0.012, yf_ + 0.016, 0.995), SS, bev=0.001, core=False)
        bx(p, (-0.05, yf_, 1.45), (0.05, yf_ + 0.0015, 1.51), SS, bev=0.0005, core=False)
        S.label(p, "07", 0.035, SS, INK, 0.09, 0.05, 0.0002,
                at=S.frame((0.0, yf_ + 0.0015, 1.48), (-1, 0, 0), (0, 0, 1)), resolution=3, core=False)
        for zc in (0.22, 0.97, 1.72):
            p.cyl((0.372, 0.40, zc - 0.05), (0.372, 0.40, zc + 0.05), 0.006, PEG, segs=8, core=False)
    grid_cuts(p, zs=(0.25, 0.9, 1.2), xs=(xa + 0.12, xb - 0.06))
    rules = [
        dict(box=((xa, 0.41, 0.93), (xa + 0.12, 0.46, 1.16)), soft=0.06, r=0.5, g=0.7, edge=0.8, parts={"Door"}),
        dict(box=((xa - 0.01, 0.38, 0.8), (xa + 0.02, 0.42, 1.3)), soft=0.04, r=0.6, edge=0.9, parts={"Door"}),
        dict(box=((-0.4, 0.38, 0.0), (0.4, 0.42, 0.25)), soft=0.06, r=0.55, parts={"Door"}),
        dict(box=((-0.4, 0.36, 0.0), (0.4, 0.39, 0.15)), soft=0.04, r=0.6, edge=0.4, parts={"Body"}),
        dict(box=((-0.4, 0.36, 0.8), (-0.36, 0.39, 1.3)), soft=0.05, r=0.45, edge=0.9, parts={"Body"}),
    ]
    r.wear = wear_rules(rules, dust_above=H - 0.005, dust=0.7)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, 0.415, H))
    r.place = [("Staff Locker", (6.4, -2.6, 5.48), 0.0, "Basement/Props/Staff Locker")]
    r.builder = [("Basement/Props/Staff Locker (Side West, Side East, Back, Top)", (6.0, -2.6, 5.1), (6.8, -0.62, 5.86)),
                 ("Basement/Props/Staff Locker/Locker Door/Pivot/Leaf", (6.04, -2.59, 5.865), (6.76, -0.67, 5.895))]
    r.builder_parts = [{"Body"}, {"Door"}]
    r.volumes = [("Staff Locker hiding spot (EscapePass HideTable; from 20 mm above the floor: the locker's own floor "
                  "panel is where he stands)", (6.05, -2.58, 5.15), (6.75, -0.7, 5.83))]
    r.checks["outside"] = [W, D, H]
    r.checks["leaf"] = [0.72, 1.92, 0.03]
    r.states = {"closed": {}, "open": {"Door": 90.0}}
    r.sides = []
    r.details = [("handle", "closed", (-0.30, 0.415, 1.06), (-0.3, 1.0, 0.1), 0.45),
                 ("inside", "open", (0.0, 0.0, 1.2), (0.25, 1.0, 0.15), 1.6)]
    return r


def registry_b():
    return [workbench(), bench_kit(), parts_cabinet(), shelving("A"), shelving("B"), racking(), storage_stock(), crates(),
            pine_crate(), locker()]
