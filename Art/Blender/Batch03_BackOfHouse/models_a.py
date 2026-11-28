"""Batch03 models, front part: the office desk and its kit, the staff room base unit and kettle, the notice board."""

import math

from mathutils import Matrix, Vector

from common3 import (AS, BEECH, CER, CORK, ERED, GL, INK, LAM, MELW, PAPER, PD, PG, PM, PR, PW, RG, S, SB, SS, Frame,
                     at, bar_handle, bx, drawer, door, grid_cuts, knob, wear_rules)


def _rig(name, tag, role, kind="prop", reference=None):
    r = RG.Rig(name, tag, role, kind=kind, reference=reference or [])
    r.lods = True
    r.dressing = set()
    r.builder = []
    r.keep_clear = []
    r.volumes = []
    return r


# ---------------------------------------------------------------- office desk

def desk():
    W, D, H = 1.6, 0.8, 0.75
    r = _rig("SM_Furn_Desk_Pedestal_A", "Desk",
             "The manager's single pedestal desk (Office Desk, GDD 13.7 hiding spot): 1600 x 800 x 750 beech-effect "
             "melamine, 30 mm top, fixed three-drawer pedestal (pencil, box, file) at the north end with a cylinder "
             "lock, full-height end panel at the south, modesty panel on the wall side; the knee-hole opens east to the "
             "manager's chair",
             reference=[dict(what="desk top 1600 x 800, height 740 +- 20 (EN 527-1 fixed-height work desk; stated from "
                                  "the standard, not fetched); the builder's 750 is inside the band", key="outside",
                             ref_m=[1.6, 0.8, 0.75], source="EN 527-1 office work desks (not fetched); builder box"),
                        dict(what="pedestal width", key="pedestal_w", ref_m=0.6,
                             source="builder box (Pedestal 0.6 m); stock pedestals are 400 to 430 mm: level ticket")])
    top = r.part("Top", note="30 mm beech-effect melamine top, 2 mm PVC edge radius, cable grommet")
    with Frame(top):
        bx(top, (-W / 2, -D / 2, 0.72), (W / 2, D / 2, H), BEECH, bev=0.002)
        S.lathe(top, [(0.026, H), (0.033, H), (0.033, H + 0.0015), (0.026, H + 0.0015)], PD, segs=16,
                at=at(0.28, -0.33, 0.0), core=False)
    grid_cuts(top, xs=(-0.2, -0.1, 0.25, 0.6, 0.77), ys=(0.15, 0.27, 0.34))
    car = r.part("Carcass", note="pedestal carcass (sides, back, bottom, recessed kick), end panel, modesty panel")
    with Frame(car):
        for x0, x1 in ((-0.8, -0.782), (-0.218, -0.2)):
            bx(car, (x0, -D / 2, 0.0), (x1, 0.382, 0.72), BEECH, skip=("-z",))
        bx(car, (-0.782, -D / 2, 0.0), (-0.218, -0.382, 0.72), BEECH, bev=0.0)
        bx(car, (-0.782, 0.33, 0.0), (-0.218, 0.348, 0.045), PD, bev=0.001, skip=("-z",))
        bx(car, (-0.782, -0.382, 0.045), (-0.218, 0.348, 0.063), BEECH, bev=0.0)
        bx(car, (0.77, -D / 2, 0.0), (W / 2, D / 2, 0.72), BEECH, skip=("-z",))
        bx(car, (-0.2, -0.385, 0.10), (0.77, -0.367, 0.72), BEECH)
    grid_cuts(car, zs=(0.13, 0.2), ys=(0.22,))
    pulls = {}

    def handle(zh):
        def f(p, cx, cz, yf):
            bar_handle(p, cx, zh, yf, 0.160, AS, d=0.010, stand=0.030)
        return f

    for name, z0, z1, zh, travel in (("Drawer_File", 0.065, 0.395, 0.355, 0.50), ("Drawer_Box", 0.398, 0.556, 0.52, 0.45),
                                     ("Drawer_Pencil", 0.559, 0.717, 0.675, 0.40)):
        d = drawer(r, name, None, -0.797, -0.203, z0, z1, D / 2, 0.66, BEECH, travel, pull=handle(zh),
                   note=f"pedestal drawer on ball-bearing runners, {round((z1 - z0) * 1000)} mm front")
        pulls[name] = zh
        if name == "Drawer_Pencil":
            with Frame(d):
                d.cyl((-0.28, D / 2, 0.675), (-0.28, D / 2 + 0.004, 0.675), 0.0095, SS, segs=12, core=False)
                d.box((-0.2815, D / 2 + 0.004, 0.669), (-0.2785, D / 2 + 0.0042, 0.681), PD, core=False)
        grid_cuts(d, xs=(-0.62, -0.38), zs=(zh - 0.045, zh + 0.045))
    r.drawer_handles = pulls
    rules = [
        dict(box=((-0.2, 0.33, 0.70), (0.77, 0.42, 0.76)), soft=0.06, r=0.55, g=0.3, edge=0.45, parts={"Top"}),
        dict(box=((-0.1, 0.12, 0.745), (0.6, 0.36, 0.76)), soft=0.1, g=0.65, r=0.1, face=(0, 0, 1), parts={"Top"}),
        dict(box=((-0.8, 0.30, -0.01), (-0.2, 0.42, 0.13)), soft=0.05, r=0.65, edge=0.3),
        dict(box=((0.76, 0.18, -0.01), (0.81, 0.42, 0.16)), soft=0.05, r=0.6, edge=0.3),
        dict(box=((0.76, 0.18, -0.01), (0.81, 0.42, 0.16)), soft=0.05, r=0.6, edge=0.3),
    ]
    for name, zh in pulls.items():
        rules.append(dict(box=((-0.6, 0.39, zh - 0.03), (-0.4, 0.45, zh + 0.03)), soft=0.05, r=0.3, g=0.75,
                          parts={name}))
    r.wear = wear_rules(rules, dust_above=None)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    r.place = [("Office Desk", (0.8, 0.0, 10.8), 90.0, "Ground/Props/Office Desk")]
    r.builder = [("Ground/Props/Office Desk (Top, Pedestal, Modesty Panel, End Panel)", (0.4, 0.0, 10.0), (1.2, 0.75, 11.6))]
    r.volumes = [("Office Desk Knee-hole (EscapePass hiding spot)", (0.45, 0.0, 10.05), (1.2, 0.72, 10.98))]
    r.checks["outside"] = [W, D, H]
    r.checks["pedestal_w"] = 0.6
    r.states = {"closed": {}, "drawers_open": {"Drawer_File": 0.35, "Drawer_Box": 0.30, "Drawer_Pencil": 0.25}}
    r.sides = [("wall", (0, -1, 0))]
    r.details = [("drawers", "drawers_open", (-0.5, 0.45, 0.45), (0.55, 1.0, 0.55), 1.1),
                 ("top_edge", "closed", (0.25, 0.38, 0.75), (0.25, 1.0, 0.55), 0.55),
                 ("lock", "closed", (-0.28, 0.4, 0.675), (0.1, 1.0, 0.25), 0.3)]
    return r


def desk_kit():
    r = _rig("SM_Prop_Desk_Kit_A", "DeskKit",
             "What is on the manager's desk (render only, no builder box): a 24 inch monitor on its foot with the standby "
             "LED where LightingPass puts 'Standby LED Monitor', keyboard, mouse, desk phone, two stacked A4 letter "
             "trays with paperwork, a pen pot and a mug; clear of the cash box, the safe code note and the knee-hole",
             reference=[dict(what="24 inch 16:9 monitor, panel 531 x 299 active (24 in diagonal at 16:9)", key="panel",
                             ref_m=[0.531, 0.299], source="geometry of a 24 inch 16:9 panel (computed)")])
    k = r.part("Kit", note="monitor, keyboard, mouse, phone, trays, pen pot, mug")
    z = 0.75
    with Frame(k):
        # monitor: foot, neck, panel with a 1 mm recessed screen, back housing, cable to the grommet
        S.plate(k, S.rounded_rect(0.24, 0.18, 0.03, 3), z, z + 0.012, PD, chamfer=0.002, at=at(0.27, -0.27, 0.0))
        bx(k, (0.245, -0.322, z + 0.012), (0.295, -0.300, 0.985), PD, bev=0.003)
        bx(k, (0.0, -0.305, 0.90), (0.54, -0.290, 1.222), PD, bev=0.002)
        bx(k, (0.0045, -0.2905, 0.9105), (0.5355, -0.2896, 1.2095), PM, bev=0.0)
        bx(k, (0.08, -0.340, 0.95), (0.46, -0.305, 1.17), PD, bev=0.008)
        S.sweep(k, [(0.27, -0.335, 0.96), (0.27, -0.345, 0.85), (0.28, -0.34, 0.78), (0.28, -0.33, 0.752)],
                S.circle(0.0035, 6), PD, core=False)
        k.box((0.188, -0.181, z + 0.0035), (0.192, -0.179, z + 0.0075), PW, core=False)
        # keyboard: chassis and key clusters in rows (rows run along x, the typing edge at +y)
        bx(k, (0.06, 0.18, z), (0.50, 0.31, z + 0.016), PD, bev=0.003)
        rows = [(0.292, 0.012), (0.272, 0.016), (0.253, 0.016), (0.234, 0.016), (0.215, 0.016), (0.196, 0.016)]
        for i, (yc, d_) in enumerate(rows):
            segs = [(0.072, 0.162), (0.170, 0.330), (0.338, 0.395), (0.405, 0.488)] if i else [(0.072, 0.488)]
            if i == 5:
                segs = [(0.072, 0.130), (0.138, 0.300), (0.308, 0.395), (0.405, 0.488)]
            for a, b in segs:
                bx(k, (a, yc - d_ / 2, z + 0.016), (b, yc + d_ / 2, z + 0.024), PM, bev=0.0015)
        # mouse (user's right of the keyboard: -x), a low rounded body
        S.lathe(k, [(0.0, 0.0), (0.028, 0.0), (0.030, 0.012), (0.022, 0.030), (0.0, 0.036)], PD, segs=12,
                at=Matrix.Translation((-0.05, 0.25, z)) @ Matrix.Diagonal((1.0, 1.6, 1.0, 1.0)))
        # desk phone: wedge body, handset in its cradle, keypad block, coiled cord as a loop
        ph = Matrix.Translation((-0.60, 0.06, z)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        S.plate(k, [(0.0, 0.0), (0.18, 0.0), (0.18, 0.035), (0.0, 0.075)], -0.10, 0.10, PD, chamfer=0.003, at=ph)

        def sl(t):
            return 0.075 - 0.04 * t / 0.18
        S.plate(k, [(0.085, sl(0.085) - 0.003), (0.165, sl(0.165) - 0.003), (0.165, sl(0.165) + 0.0025),
                    (0.085, sl(0.085) + 0.0025)], -0.05, 0.05, PM, chamfer=0.001, at=ph)
        bx(k, (-0.69, 0.065, z + 0.058), (-0.51, 0.068 + 0.04, z + 0.088), PD, bev=0.008)
        S.sweep(k, [(-0.69, 0.095, z + 0.06), (-0.72, 0.09, z + 0.03), (-0.73, 0.12, z + 0.004), (-0.71, 0.16, z + 0.004),
                    (-0.70, 0.17, z + 0.03)], S.circle(0.003, 6), PD, core=False)
        # two stacked A4 letter trays with paperwork
        for zt in (z, z + 0.065):
            bx(k, (0.52, -0.39, zt), (0.77, -0.04, zt + 0.004), PM, bev=0.001)
            bx(k, (0.52, -0.39, zt + 0.004), (0.526, -0.04, zt + 0.060), PM, bev=0.001)
            bx(k, (0.764, -0.39, zt + 0.004), (0.77, -0.04, zt + 0.060), PM, bev=0.001)
            bx(k, (0.526, -0.39, zt + 0.004), (0.764, -0.384, zt + 0.060), PM, bev=0.001)
            bx(k, (0.535, -0.375, zt + 0.004), (0.745, -0.08, zt + 0.004 + (0.018 if zt == z else 0.008)), PAPER, bev=0.0005)
        # pen pot with pens, mug
        S.lathe(k, [(0.0, z), (0.035, z), (0.035, z + 0.10), (0.032, z + 0.10), (0.032, z + 0.006), (0.0, z + 0.006)], PD,
                segs=12, at=at(-0.72, -0.32, 0.0))
        for i, (dx, dy, col) in enumerate(((0.01, 0.006, SB), (-0.012, 0.004, PD), (0.0, -0.014, PR))):
            k.cyl((-0.72 + dx, -0.32 + dy, z + 0.01), (-0.72 + dx * 1.6, -0.32 + dy * 1.6, z + 0.145), 0.0045, col,
                  segs=6, core=False)
        S.lathe(k, [(0.0, z), (0.038, z), (0.041, z + 0.095), (0.036, z + 0.095), (0.034, z + 0.008), (0.0, z + 0.008)],
                CER, segs=14, at=at(-0.25, 0.30, 0.0))
        S.sweep(k, [(-0.21, 0.30, z + 0.075), (-0.192, 0.30, z + 0.07), (-0.19, 0.30, z + 0.035), (-0.21, 0.30, z + 0.025)],
                S.circle(0.005, 6), CER, core=False)
    led = r.part("Monitor_LED", note="the monitor's standby LED (Emit_Red): LightingPass 'Standby LED Monitor' "
                                     "(Unity 0.6..0.64, 0.75..0.77, 10.62..10.66)",
                 emitter=dict(slot=ERED, state="standby", practical="Standby LED Monitor (Practical.Kind.Standby)"))
    with Frame(led):
        led.box((0.1755, -0.1835, z + 0.004), (0.1835, -0.1795, z + 0.0075), ERED, core=False)
    r.wear = wear_rules([dict(box=((0.06, 0.18, 0.76), (0.5, 0.31, 0.8)), soft=0.02, g=0.6, r=0.2, parts={"Kit"}),
                         dict(box=((-0.3, 0.25, 0.75), (-0.2, 0.35, 0.85)), soft=0.02, r=0.4, parts={"Kit"})])
    r.host = "Desk"
    r.footprint = None
    r.place = [("Desk kit", (0.8, 0.0, 10.8), 90.0, None)]
    r.keep_clear = [("Cash box (Loot)", (0.65, 0.75, 10.65), (0.95, 0.9, 10.95)),
                    ("Safe Code Note (pickup)", (0.5, 0.75, 11.2), (0.7, 0.78, 11.4))]
    r.volumes = [("Office Desk Knee-hole", (0.45, 0.0, 10.05), (1.2, 0.72, 10.98))]
    r.lods = True
    r.states = {"standby": {}}
    r.sides = []
    r.details = [("monitor_led", "standby", (0.16, -0.18, 0.76), (0.2, 1.0, 0.35), 0.30),
                 ("keyboard", "standby", (0.28, 0.245, 0.77), (0.15, 1.0, 1.2), 0.45)]
    return r


# ---------------------------------------------------------------- staff room base unit

def kitchen():
    W, D, H = 1.0, 0.6, 0.9
    r = _rig("SM_Furn_Kitchen_BaseUnit_A", "Kitchen",
             "The staff room's tea point (Kitchen Counter): a 1000 mm kitchen base unit, white melamine carcass, two "
             "drawers over two doors, bar handles, recessed plinth, 38 mm grey laminate worktop. No sink: the counter "
             "carries the level 1 key card with its lanyard and the kettle, which leave no room for a bowl, and the "
             "staff room has no drain in the level (level ticket)",
             reference=[dict(what="base unit 1000 wide, 600 deep worktop, 900 to the worktop (EN 1116 co-ordinating "
                                  "sizes: depth 600, worktop 850 to 950; stated, not fetched)", key="outside",
                             ref_m=[1.0, 0.6, 0.9], source="EN 1116 (not fetched); builder box"),
                        dict(what="plinth 150 mm, carcass 720 mm", key="plinth", ref_m=0.15,
                             source="common European kitchen system sizes (stated, not fetched)")])
    top = r.part("Worktop", note="38 mm laminate worktop, front edge radius 3 mm, flush with the unit's sides")
    with Frame(top):
        bx(top, (-W / 2, -D / 2, 0.862), (W / 2, D / 2, H), LAM, bev=0.003, seg=2)
    grid_cuts(top, ys=(0.2, 0.25), xs=(-0.3, 0.0, 0.25))
    car = r.part("Carcass", note="18 mm melamine sides, back, bottom, top rails, recessed plinth, legs")
    with Frame(car):
        for x0, x1 in ((-W / 2, -W / 2 + 0.018), (W / 2 - 0.018, W / 2)):
            bx(car, (x0, -D / 2, 0.0), (x1, 0.255, 0.862), MELW, skip=("-z",))
        bx(car, (-W / 2 + 0.018, -D / 2, 0.15), (W / 2 - 0.018, -D / 2 + 0.008, 0.862), MELW, bev=0.0)
        bx(car, (-W / 2 + 0.018, -0.292, 0.15), (W / 2 - 0.018, 0.255, 0.168), MELW, bev=0.0)
        bx(car, (-W / 2 + 0.018, 0.155, 0.844), (W / 2 - 0.018, 0.255, 0.862), MELW, bev=0.0)
        bx(car, (-0.009, -0.29, 0.168), (0.009, 0.255, 0.844), MELW, bev=0.0)
        bx(car, (-W / 2 + 0.018, 0.19, 0.0), (W / 2 - 0.018, 0.206, 0.148), MELW, bev=0.0015, skip=("-z",))
        for x in (-0.44, 0.44):
            for y in (-0.24, 0.14):
                car.cyl((x, y, 0.0), (x, y, 0.15), 0.014, PD, segs=8, caps=(False, True), core=False)
    grid_cuts(car, zs=(0.05, 0.1))
    # drawers over doors: fronts 18 mm, 3 mm gaps; the left door (+x, the viewer's left) hinges on +x
    def hz(zh):
        def f(p, cx, cz, yf):
            bar_handle(p, cx, zh, yf, 0.128, SS, d=0.010, stand=0.030)
        return f
    for name, x0, x1 in (("Drawer_Left", 0.0015, 0.4985), ("Drawer_Right", -0.4985, -0.0015)):
        d = drawer(r, name, None, x0, x1, 0.712, 0.858, 0.275, 0.46, MELW, 0.40, pull=hz(0.80),
                   note="cutlery and tea-towel drawer on metal runners")
        grid_cuts(d, xs=((x0 + x1) / 2 - 0.1, (x0 + x1) / 2 + 0.1))
    for name, hx in (("Door_Left", 0.4985), ("Door_Right", -0.4985)):
        p, (xa, xb), deg = door(r, name, hx, 0.257, 0.153, 0.497, max_deg=105.0,
                                note="cupboard door on concealed hinges (two cups on the hinge side)")
        with Frame(p):
            bx(p, (xa, 0.257, 0.153), (xb, 0.275, 0.709), MELW, bev=0.0015)
            free = xa + 0.045 if hx > 0 else xb - 0.045
            bar_handle(p, free, 0.62, 0.275, 0.128, SS, d=0.010, stand=0.030, vertical=True)
            hinge_x = xb - 0.02 if hx > 0 else xa + 0.02
            for zc in (0.25, 0.61):
                bx(p, (hinge_x - 0.012, 0.236, zc - 0.025), (hinge_x + 0.012, 0.257, zc + 0.025), SS, bev=0.001, core=False)
        grid_cuts(p, zs=(0.55, 0.7, 0.2), xs=(free - 0.06, free + 0.06))
        p.free_edge_x = free
    dr = r.part("Dressing", note="two mugs, a tea caddy; render only, on the worktop (beyond the box top)")
    zt = H
    with Frame(dr):
        for (x, y, rot) in ((0.30, 0.19, 30.0), (0.41, 0.15, -70.0)):
            S.lathe(dr, [(0.0, zt), (0.036, zt), (0.040, zt + 0.092), (0.0365, zt + 0.092), (0.0335, zt + 0.007),
                         (0.0, zt + 0.007)], CER, segs=14, at=at(x, y, 0.0))
            c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            hp = [(x + c * 0.038, y + s * 0.038, zt + 0.074), (x + c * 0.056, y + s * 0.056, zt + 0.068),
                  (x + c * 0.057, y + s * 0.057, zt + 0.032), (x + c * 0.038, y + s * 0.038, zt + 0.024)]
            S.sweep(dr, hp, S.circle(0.0055, 6), CER, core=False)
        S.lathe(dr, [(0.0, zt), (0.05, zt), (0.05, zt + 0.13), (0.052, zt + 0.13), (0.052, zt + 0.155), (0.0, zt + 0.16)],
                SS, segs=16, at=at(-0.43, -0.22, 0.0))
    r.dressing = {"Dressing"}
    rules = [
        dict(box=((-0.5, 0.24, 0.86), (0.5, 0.31, 0.91)), soft=0.04, r=0.45, edge=0.6, parts={"Worktop"}),
        dict(box=((-0.5, 0.18, -0.01), (0.5, 0.22, 0.10)), soft=0.05, r=0.45, edge=0.2, parts={"Carcass"}),
        dict(box=((-0.5, 0.24, 0.15), (0.5, 0.3, 0.26)), soft=0.06, r=0.4, edge=0.5),
    ]
    for name in ("Drawer_Left", "Drawer_Right"):
        cx = 0.25 if name == "Drawer_Left" else -0.25
        rules.append(dict(box=((cx - 0.09, 0.27, 0.77), (cx + 0.09, 0.33, 0.83)), soft=0.05, r=0.35, g=0.7, edge=0.8, parts={name}))
    for name, fx in (("Door_Left", 0.0465), ("Door_Right", -0.0465)):
        rules.append(dict(box=((fx - 0.05, 0.27, 0.5), (fx + 0.05, 0.33, 0.72)), soft=0.06, r=0.45, g=0.6, edge=0.7, parts={name}))
    r.wear = wear_rules(rules)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    r.place = [("Kitchen Counter", (2.0, 0.0, 12.4), 0.0, "Ground/Props/Kitchen Counter")]
    r.builder = [("Ground/Props/Kitchen Counter", (1.5, 0.0, 12.1), (2.5, 0.9, 12.7))]
    r.keep_clear = [("Key Card L1 with its lanyard (SM_Tool_KeyCard_L1 as GearPass lays it)", (1.63, 0.9, 12.235),
                     (2.05, 0.92, 12.455)),
                    ("Standby LED Kettle (LightingPass)", (2.3, 0.9, 12.38), (2.34, 0.92, 12.42))]
    r.keep_clear_ignore = {"Standby LED Kettle (LightingPass)"}
    r.checks["outside"] = [W, D, H]
    r.checks["plinth"] = 0.15
    r.states = {"closed": {}, "open": {"Drawer_Left": 0.30, "Door_Right": 95.0}}
    r.sides = []
    r.details = [("door_handle", "closed", (0.04, 0.29, 0.6), (0.4, 1.0, 0.3), 0.6),
                 ("plinth", "closed", (0.0, 0.25, 0.1), (0.3, 1.0, 0.45), 0.8)]
    return r


# ---------------------------------------------------------------- kettle

def kettle():
    r = _rig("SM_Prop_Kettle_A", "Kettle",
             "A 1.7 litre cordless jug kettle on its 360 degree power base, white plastic, water window, lever switch "
             "under the handle, a mains lead to the wall; the base's standby LED is where LightingPass puts 'Standby LED "
             "Kettle'. Pivot: centre of the base on the worktop (Unity 2.32, 0.9, 12.315)",
             reference=[dict(what="jug kettle about 230 x 160 x 250 mm, 1.7 L (typical published sizes of 1.7 L jug "
                                  "kettles; stated, not fetched)", key="outside", ref_m=[0.23, 0.17, 0.25],
                             source="typical 1.7 L jug kettle (not fetched)")])
    base = r.part("Base", note="power base with mains lead")
    with Frame(base):
        S.lathe(base, [(0.0, 0.0), (0.083, 0.0), (0.085, 0.006), (0.082, 0.018), (0.07, 0.021), (0.0, 0.021)], PD,
                segs=24)
        S.sweep(base, [(0.0, -0.075, 0.008), (0.0, -0.10, 0.006), (0.02, -0.15, 0.004), (0.06, -0.20, 0.004),
                       (0.07, -0.21, 0.03), (0.07, -0.211, 0.12)], S.circle(0.0028, 6), PW, core=False)
    jug = r.part("Jug", parent=None, loc=(0.0, 0.0, 0.021), note="the jug; lifts off the base (+z)")
    with Frame(jug):
        prof = [(0.0, 0.021), (0.074, 0.021), (0.079, 0.03), (0.080, 0.08), (0.074, 0.17), (0.066, 0.225),
                (0.064, 0.232), (0.0, 0.232)]
        S.lathe(jug, prof, PW, segs=24)
        S.lathe(jug, [(0.0, 0.232), (0.060, 0.232), (0.052, 0.242), (0.03, 0.247), (0.0, 0.248)], PW, segs=20)
        bx(jug, (-0.012, 0.010, 0.243), (0.012, 0.046, 0.252), PD, bev=0.003, core=False)
        # handle on +y (to the room), spout on -y
        S.sweep(jug, [(0.0, 0.062, 0.215), (0.0, 0.105, 0.205), (0.0, 0.118, 0.15), (0.0, 0.108, 0.075),
                      (0.0, 0.074, 0.045)], S.rounded_rect(0.020, 0.026, 0.008, 2), PW, up=(1, 0, 0), core=False)
        S.plate(jug, [(-0.03, 0.0), (0.03, 0.0), (0.012, 0.042), (-0.012, 0.042)], 0.205, 0.214, PW, chamfer=0.002,
                at=at(0.0, -0.066, 0.0, 180.0))
        bx(jug, (-0.010, 0.056, 0.03), (0.010, 0.08, 0.05), PD, bev=0.003, core=False)
        bx(jug, (0.074, -0.012, 0.05), (0.0795, 0.012, 0.18), GL, bev=0.001, core=False)
        for zc in (0.08, 0.115, 0.15):
            jug.box((0.0794, -0.008, zc), (0.0799, 0.008, zc + 0.0012), PD, core=False)
    led = r.part("Base_LED", note="standby LED on the base's front (Emit_Red), the level's 'Standby LED Kettle'",
                 emitter=dict(slot=ERED, state="standby", practical="Standby LED Kettle (Practical.Kind.Standby)"))
    with Frame(led):
        led.box((-0.004, 0.0805, 0.008), (0.004, 0.0845, 0.013), ERED, core=False)
    r.wear = wear_rules([dict(box=((-0.03, 0.08, 0.04), (0.03, 0.13, 0.22)), soft=0.03, g=0.6, r=0.15, parts={"Jug"}),
                         dict(box=((-0.09, -0.09, 0.02), (0.09, 0.09, 0.06)), soft=0.02, r=0.35, parts={"Jug"})])
    r.footprint = None
    r.lods = False
    r.place = [("Kettle", (2.32, 0.9, 12.315), 0.0, None)]
    r.keep_clear = [("Key Card L1 with its lanyard", (1.63, 0.9, 12.235), (2.05, 0.92, 12.455))]
    r.checks["outside"] = None
    r.states = {"standby": {}}
    r.sides = []
    r.details = [("base_led", "standby", (0.0, 0.085, 0.01), (0.0, 1.0, 0.25), 0.25)]
    return r


# ---------------------------------------------------------------- notice board

def _paper(p, cx, cz, w, h, rot, y0, t=0.0003, slot=PAPER):
    """A sheet on the cork: centre (cx, cz) in model x and height, turned rot degrees in the board plane."""
    fr = S.frame((cx, y0, cz), (-math.cos(math.radians(rot)), 0, math.sin(math.radians(rot))),
                 (math.sin(math.radians(rot)), 0, math.cos(math.radians(rot))))
    p.push(fr)
    bx(p, (-w / 2, -h / 2, 0.0), (w / 2, h / 2, t), slot, bev=0.0)
    p.pop()
    return fr


def _on(fr, u, v, z=0.0):
    return fr @ Vector((u, v, z))


def _ink_lines(p, fr, u0, u1, v0, n, pitch, t0, w=0.0012, ragged=True, slot=INK):
    p.push(fr)
    for i in range(n):
        v = v0 - i * pitch
        end = u1 - (0.25 * (u1 - u0) * ((i * 7) % 5) / 4 if ragged else 0.0)
        bx(p, (u0, v - w / 2, t0), (end, v + w / 2, t0 + 0.0001), slot, bev=0.0)
    p.pop()


def _label(p, fr, text, u, v, size, t0, w, h, slot=PAPER, ink=INK):
    S.label(p, text, size, slot, ink, w, h, 0.0001, at=fr @ Matrix.Translation((u, v, t0)), resolution=2)


def _pin(p, fr, u, v, t0, slot):
    q = fr @ Vector((u, v, t0))
    S.lathe(p, [(0.0, 0.0), (0.0046, 0.0), (0.0030, 0.004), (0.0028, 0.009), (0.0045, 0.0105), (0.0, 0.0122)], slot,
            segs=6,
            at=Matrix.Translation(q) @ fr.to_3x3().to_4x4(), core=False)


def notice_board():
    W, H, D = 1.0, 0.6, 0.03
    r = _rig("SM_Prop_NoticeBoard_A", "NoticeBoard",
             "The staff room notice board on the north wall: a 1000 x 600 cork board in a silver anodised aluminium "
             "frame with grey corner caps, staff notices pinned on it (fire action notice, lunch orders, staff meeting, "
             "annual leave chart, a sticky note, a mug reminder; invented English text, no brands or names). The night "
             "guard rota and the closing checklist are the level's own intel sheets; their places are left clear and "
             "pinned (part Pins_Intel)", kind="hero",
             reference=[dict(what="cork notice board 1000 x 600 mm (a stock size: 900 x 600, 1200 x 900 are the "
                                  "others; stated, not fetched)", key="outside", ref_m=[1.0, 0.6],
                             source="stock cork board sizes (not fetched); builder box")])
    b = r.part("Board", note="MDF back, 7 mm cork face 3 mm below the frame's front, aluminium frame, corner caps")
    yb, yf = -D / 2, D / 2
    yc = 0.012
    with Frame(b):
        bx(b, (-0.48, yb, 0.02), (0.48, yc - 0.007, 0.58), PD, bev=0.0, skip=("-y",))
        bx(b, (-0.48, yc - 0.007, 0.02), (0.48, yc, 0.58), CORK, bev=0.0005)
        for (x0, x1, z0, z1) in ((-0.5, 0.5, 0.0, 0.022), (-0.5, 0.5, 0.578, 0.6), (-0.5, -0.478, 0.022, 0.578),
                                 (0.478, 0.5, 0.022, 0.578)):
            bx(b, (x0, yb, z0), (x1, yf - 0.001, z1), AS, bev=0.0015, skip=("-y",))
        for cx in (-0.5, 0.5):
            for cz in (0.0, 0.6):
                sx = 1 if cx < 0 else -1
                sz = 1 if cz < 0.3 else -1
                xa, xb = sorted([cx, cx + sx * 0.035])
                za, zb = sorted([cz, cz + sz * 0.035])
                bx(b, (xa, yb, za), (xb, yf, zb), PM, bev=0.003, skip=("-y",))
    grid_cuts(b, zs=(0.1, 0.5), xs=(-0.3, 0.3))
    n = r.part("Notices", note="the staff notices; paper 0.3 mm on the cork, print 0.1 mm, headings as geometry, "
                               "fine print as ink lines (printed_text in metrics.json)")
    pins_cols = [PR, PW, PG, SB, PD, PR, PW]
    pin_list = []
    with Frame(n):
        t0 = 0.0003
        # 1 fire action notice, A4 portrait, blue band
        fr = _paper(n, 0.335, 0.265, 0.210, 0.297, 1.2, yc)
        n.push(fr)
        bx(n, (-0.105, 0.098, t0), (0.105, 0.1485, t0 + 0.0001), SB, bev=0.0)
        n.pop()
        _label(n, fr, "FIRE ACTION", 0.0, 0.1235, 0.026, t0 + 0.0001, 0.19, 0.035, slot=SB, ink=PW)
        _label(n, fr, "IF YOU DISCOVER A FIRE", 0.0, 0.080, 0.0095, t0, 0.19, 0.012)
        _ink_lines(n, fr, -0.09, 0.09, 0.064, 4, 0.0085, t0)
        _label(n, fr, "ON HEARING THE ALARM", 0.0, 0.020, 0.0095, t0, 0.19, 0.012)
        _ink_lines(n, fr, -0.09, 0.09, 0.004, 5, 0.0085, t0)
        _label(n, fr, "ASSEMBLY POINT: REAR ALLEY, EAST END", 0.0, -0.058, 0.0075, t0, 0.195, 0.011)
        _ink_lines(n, fr, -0.09, 0.07, -0.078, 3, 0.0085, t0)
        _ink_lines(n, fr, -0.08, 0.08, -0.118, 1, 0.0085, t0, w=0.002, ragged=False)
        pin_list += [(fr, -0.09, 0.135), (fr, 0.09, 0.135)]
        # 2 lunch orders, A6 landscape
        fr = _paper(n, 0.335, 0.49, 0.148, 0.105, -2.5, yc)
        _label(n, fr, "LUNCH ORDERS - FRIDAY", 0.0, 0.036, 0.0085, t0, 0.14, 0.012)
        n.push(fr)
        for i in range(5):
            v = 0.018 - i * 0.012
            bx(n, (-0.065, v - 0.0005, t0), (0.065, v + 0.0005, t0 + 0.0001), INK, bev=0.0)
            bx(n, (-0.065, v + 0.002, t0), (-0.02 + 0.01 * (i % 3), v + 0.0045, t0 + 0.0001), INK, bev=0.0)
        n.pop()
        pin_list += [(fr, 0.0, 0.045)]
        # 3 staff meeting memo, A6 landscape, above the rota
        fr = _paper(n, 0.03, 0.502, 0.148, 0.105, 0.8, yc)
        _label(n, fr, "STAFF MEETING", 0.0, 0.032, 0.0125, t0, 0.14, 0.016)
        _ink_lines(n, fr, -0.05, 0.05, 0.012, 1, 0.0085, t0, w=0.0025, ragged=False)
        _ink_lines(n, fr, -0.06, 0.06, -0.008, 4, 0.0085, t0)
        pin_list += [(fr, -0.06, 0.044), (fr, 0.06, 0.044)]
        # 4 annual leave chart, A6 landscape, above the checklist
        fr = _paper(n, -0.255, 0.50, 0.148, 0.105, -1.0, yc)
        _label(n, fr, "ANNUAL LEAVE 2026", 0.0, 0.040, 0.0085, t0, 0.14, 0.012)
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
            bx(n, (u0 + 0.001, v0 + 0.0015, t0), (u0 + nn * (0.136 / 12) - 0.001, v0 + 0.009, t0 + 0.0001), SB,
               bev=0.0)
        n.pop()
        pin_list += [(fr, -0.065, 0.046), (fr, 0.065, 0.046)]
        # 5 sticky note on the right edge, 76 x 76, handwritten (ink strokes)
        fr = _paper(n, -0.418, 0.33, 0.076, 0.076, 4.0, yc, t=0.0002)
        n.push(fr)
        for i, (a, b2) in enumerate(((-0.03, 0.02), (-0.03, 0.028), (-0.03, 0.005))):
            v = 0.02 - i * 0.014
            bx(n, (a, v - 0.0008, 0.0002), (b2, v + 0.0008, 0.0003), SB, bev=0.0)
        n.pop()
        _label(n, fr, "KETTLE DESCALED", 0.0, 0.028, 0.0062, 0.0002, 0.07, 0.009, ink=SB)
        # 6 mug reminder strip below the rota and checklist
        fr = _paper(n, -0.10, 0.075, 0.30, 0.055, -0.6, yc)
        _label(n, fr, "PLEASE WASH YOUR OWN MUG", 0.0, 0.004, 0.017, t0, 0.29, 0.03)
        pin_list += [(fr, -0.14, 0.02), (fr, 0.14, 0.02)]
        # 7 a delivery card on the left edge
        fr = _paper(n, 0.452, 0.08, 0.04, 0.09, 3.0, yc, t=0.0004, slot=PAPER)
        _ink_lines(n, fr, -0.015, 0.015, 0.03, 6, 0.008, 0.0004)
        pin_list += [(fr, 0.0, 0.038)]
        for i, (fr, u, v) in enumerate(pin_list):
            _pin(n, fr, u, v, 0.0003, pins_cols[i % len(pins_cols)])
    pi = r.part("Pins_Intel", note="the pins of the level's own Rota and Closing Checklist sheets (their top corners; "
                                   "level ticket: move the sheets onto the cork)")
    with Frame(pi):
        ident = S.frame((0.0, yc, 0.0), (-1, 0, 0), (0, 0, 1))
        for ux in (1.97, 2.14, 2.27, 2.44):
            mx = -(ux - 2.1)
            _pin(pi, ident, -mx, 0.415, 0.0, PR if ux < 2.2 else PW)
    r.wear = wear_rules([dict(box=((-0.5, -0.02, 0.0), (0.5, 0.02, 0.025)), soft=0.02, r=0.3, edge=0.5, parts={"Board"}),
                         dict(box=((-0.48, 0.0, 0.1), (0.2, 0.02, 0.45)), soft=0.1, r=0.25, parts={"Board"})],
                        dust_above=0.59, dust=0.6)
    r.footprint = ((-W / 2, -D / 2, 0.0), (W / 2, D / 2, H))
    r.place = [("Notice Board", (2.1, 1.2, 13.885), 180.0, "Ground/Props/Notice Board/Board")]
    r.builder = [("Ground/Props/Notice Board/Board", (1.6, 1.2, 13.87), (2.6, 1.8, 13.9))]
    r.keep_clear = [("Rota (IntelSubject, close only)", (1.95, 1.33, 13.855), (2.16, 1.63, 13.865)),
                    ("Closing Checklist (AlarmCodeNote)", (2.25, 1.33, 13.85), (2.46, 1.63, 13.865))]
    r.keep_clear_ignore_parts = {"Pins_Intel"}
    r.dressing = {"Notices", "Pins_Intel"}
    r.checks["outside"] = [W, H]
    r.states = {"rest": {}}
    r.sides = []
    r.details = [("fire_action", "rest", (0.335, 0.012, 0.265), (0.0, 1.0, 0.0), 0.45),
                 ("intel_gap", "rest", (-0.1, 0.012, 0.3), (0.0, 1.0, 0.0), 0.75)]
    r.printed_text = ["FIRE ACTION / IF YOU DISCOVER A FIRE / ON HEARING THE ALARM / ASSEMBLY POINT: REAR ALLEY, EAST END / "
                      "a bold closing line as an ink bar (A4, blue band)", "LUNCH ORDERS - FRIDAY (A6, ruled list)",
                      "STAFF MEETING (A6; the time line as a bold ink bar)", "ANNUAL LEAVE 2026 (A6, 12 x 6 grid, "
                      "four booked blocks in blue)", "KETTLE DESCALED (sticky note, blue ink)",
                      "PLEASE WASH YOUR OWN MUG (strip)", "a delivery card, ink lines only"]
    return r


def registry_a():
    return [desk(), desk_kit(), kitchen(), kettle(), notice_board()]
