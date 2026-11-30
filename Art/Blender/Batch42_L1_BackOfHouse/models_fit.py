"""Batch42 fittings: lights (bulkhead, emergency light, bare bulb pendant), fire safety (extinguisher, call point,
fire action notice), the wall radiator, and the per-room services models (conduit, switches, pipes, trunking, meters,
labels, the cable tray, rails)."""

import math

from mathutils import Matrix, Vector

from common42 import (AS, CARD, COP, CONC, E_DIFF, E_GREEN, E_RED, GV, INK, IRON, PAPER, PD, PEG, PG, PM, PR, PW, PWA,
                      RED, S, SB, SS, SY, TPD, TPL, BEECH, Frame, bx, clear_rect, inst, label, light, new_rig, pipe,
                      saddles, wear_rules)


def _ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return list(pts) if a > 0 else list(reversed(pts))


def prism_y(p, outline, y0, y1, slot, chamfer=0.0, seg=1, core=True, cx=0.0, cz=0.0):
    """Extrude an outline in the model's x-z plane ((u, v) = (x, z), any winding) from y0 to y1 along +y."""
    pts = _ccw(list(outline))
    # local (a, b, c) -> model (a + cx, -c, b + cz): a proper rotation (no mirror)
    fr = Matrix(((1, 0, 0, cx), (0, 0, -1, 0), (0, 1, 0, cz), (0, 0, 0, 1)))
    S.plate(p, pts, -y1, -y0, slot, chamfer=chamfer, seg=seg, core=core, at=fr)


def prism_z(p, outline, z0, z1, slot, chamfer=0.0, core=True, cx=0.0, cy=0.0):
    S.plate(p, _ccw(list(outline)), z0, z1, slot, chamfer=chamfer, core=core,
            at=Matrix.Translation((cx, cy, 0.0)))


# ---------------------------------------------------------------- lights

def bulkhead():
    W, H, D = 0.26, 0.16, 0.10
    r = new_rig("SM_L1_Back_Bulkhead_A",
                "Maintained emergency bulkhead for the stairs: oval aged-white polycarbonate base, opal diffuser in a "
                "three-bar wire cage, green charge LED; lit day and night (battery-backed). Pivot: on the wall face at "
                "the fitting's centre (placement y is its mounting height)")
    base = r.part("Body", note="base and cage, fixed to the wall")
    with Frame(base):
        prism_y(base, S.rounded_rect(W, H, 0.075, seg=4), 0.0, 0.05, PWA, chamfer=0.003)
        for x in (-0.06, 0.0, 0.06):
            base.cyl((x, 0.098, -0.072), (x, 0.098, 0.072), 0.003, GV, segs=6, core=False)
            for z in (-0.072, 0.072):
                base.cyl((x, 0.048, z), (x, 0.098, z), 0.003, GV, segs=6, core=False)
        for s in (-1, 1):
            base.cyl((s * 0.1, 0.03, 0.0), (s * 0.1, 0.052, 0.0), 0.006, PD, segs=8, core=False)
    dif = r.part("Diffuser", parent=base, emitter=dict(slot=E_DIFF, lit="Emit_Warm", practical="Mains+Battery",
                                                       state="lit day and night; stays lit with the power cut",
                                                       night=True), note="opal diffuser")
    with Frame(dif):
        prism_y(dif, S.rounded_rect(0.22, 0.12, 0.058, seg=4), 0.05, 0.092, E_DIFF, chamfer=0.01, seg=2)
    led = r.part("LED_Charge", parent=base, emitter=dict(slot=E_GREEN, always_lit=True, practical=None,
                                                         state="always lit", night=True), note="charge LED")
    with Frame(led):
        led.cyl((0.105, 0.05, -0.045), (0.105, 0.054, -0.045), 0.0025, E_GREEN, segs=8)
    r.wear = wear_rules([], dust_above=0.06, dust=0.8)
    r.lods = False
    light(r, "Diffuser", (0.0, 0.16, 0.0), "point", "#FFE2B8", 2.5, 6.0, night=True, switched=False,
          note="maintained: on in both phases; at night it is the stairs' only light")
    inst(r, "Stairwell", (9.6, 2.5, 6.1), 0.0, note="ground landing, south wall above the parked leaves")
    inst(r, "Stairwell", (9.6, 3.5, 10.3), 180.0, note="over the ground half landing (+1.6), north wall")
    inst(r, "Basement Stairs", (9.6, -0.45, 6.1), 0.0, note="basement landing, south wall")
    r.size = (W, D, H)
    return r


def emergency_light():
    W, H, D = 0.33, 0.11, 0.06
    r = new_rig("SM_L1_Back_EmergencyLight_A",
                "Maintained LED emergency light box over a staff exit: aged white steel body, opal front, green charge "
                "LED and test key; lit day and night. Pivot: wall face at the box centre")
    b = r.part("Body", note="box, back plate, conduit stub up 0.12 m")
    with Frame(b):
        prism_y(b, S.rounded_rect(W, H, 0.01, seg=2), 0.0, D - 0.008, PWA, chamfer=0.002)
        bx(b, (-0.008, 0.0, H / 2), (0.008, 0.016, H / 2 + 0.12), PWA, bev=0.0008, core=False)
        b.cyl((0.13, D - 0.008, -0.04), (0.13, D - 0.004, -0.04), 0.005, PD, segs=8, core=False)
    d = r.part("Diffuser", parent=b, emitter=dict(slot=E_DIFF, lit="Emit_Cool", practical="Battery", night=True,
                                                  state="lit day and night; stays lit with the power cut"))
    with Frame(d):
        prism_y(d, S.rounded_rect(W - 0.04, H - 0.03, 0.006, seg=2), D - 0.008, D, E_DIFF, chamfer=0.002)
    led = r.part("LED_Charge", parent=b, emitter=dict(slot=E_GREEN, always_lit=True, practical=None, night=True,
                                                      state="always lit"))
    with Frame(led):
        led.cyl((0.15, D - 0.008, -0.04), (0.15, D - 0.004, -0.04), 0.0025, E_GREEN, segs=8)
    r.wear = wear_rules([], dust_above=0.03, dust=0.8)
    r.lods = False
    light(r, "Diffuser", (0.0, 0.25, -0.05), "spot", "#F4F7FF", 1.5, 6.0, night=True, switched=False,
          note="maintained; aimed down 45 degrees", spot=110)
    inst(r, "Back Hall", (8.3, 2.42, 6.75), 270.0, note="east wall over the stair door")
    inst(r, "Cellar", (8.3, -0.38, 6.75), 270.0, note="over the basement stair door")
    inst(r, "Utility", (4.95, -0.38, 3.5), 180.0, note="over the utility door")
    return r


def bare_bulb():
    r = new_rig("SM_L1_Back_BareBulb_A",
                "Bare bulb pendant: bakelite ceiling rose, 0.5 m of cloth flex, brown lamp holder, pearl GLS bulb. "
                "Pivot: on the ceiling at the rose centre; it hangs 0.33 m, its bulb 2.07 m above the cellar floor (a 1.75 m person passes under it)")
    b = r.part("Body", note="rose, flex, holder")
    with Frame(b):
        S.lathe(b, [(0.0, -0.035), (0.03, -0.035), (0.042, -0.02), (0.045, 0.0), (0.0, 0.0)], PW, segs=16)
        b.cyl((0.0, 0.0, -0.035), (0.0, 0.0, -0.2), 0.0035, PD, segs=6, core=False)
        S.lathe(b, [(0.0, -0.27), (0.018, -0.27), (0.02, -0.24), (0.016, -0.2), (0.0, -0.198)], PD, segs=12)
    bulb = r.part("Bulb", parent=b, emitter=dict(slot=E_DIFF, lit="Emit_Warm", practical="Mains", night=False,
                                                 state="lit when the cellar switch is on (day; off at night; dead "
                                                       "with the power cut)"))
    with Frame(bulb):
        prof = [(0.0, -0.33), (0.012, -0.329), (0.025, -0.322), (0.032, -0.31), (0.033, -0.295), (0.026, -0.28),
                (0.014, -0.272), (0.013, -0.27), (0.0, -0.27)]
        S.lathe(bulb, [(a, z) for a, z in prof], E_DIFF, segs=14)
    r.wear = wear_rules([], dust_above=-0.05, dust=0.9)
    r.lods = False
    light(r, "Bulb", (0.0, 0.0, -0.30), "point", "#FFD39A", 4.0, 7.0, night=False, switched=True,
          note="60 W-class pull switch by the stair door; the cellar's one working light")
    inst(r, "Cellar", (6.0, -0.2, 6.6), 0.0)
    return r


# ---------------------------------------------------------------- fire safety

def extinguisher():
    r = new_rig("SM_L1_Back_FireExtinguisher_A",
                "Fire point: a 6 l water extinguisher (signal red body, cream instruction band, black head and hose) "
                "on a wall bracket at 1.1 m, its red identification sign above. Pivot: wall face at floor level")
    b = r.part("Body", note="bracket, cylinder, head, hose, sign")
    with Frame(b):
        bx(b, (-0.04, 0.0, 0.88), (0.04, 0.012, 1.08), PD, bev=0.002)
        bx(b, (-0.012, 0.0, 1.0), (0.012, 0.05, 1.03), PD, bev=0.002)
        S.lathe(b, [(0.0, 0.40), (0.075, 0.40), (0.08, 0.42), (0.08, 0.92), (0.07, 0.97), (0.035, 0.99), (0.0, 0.99)],
                RED, segs=18, at=Matrix.Translation((0.0, 0.095, 0.0)))
        S.lathe(b, [(0.0, 0.0), (0.0805, 0.0), (0.0805, 0.16), (0.0, 0.16)], PAPER, segs=18,
                at=Matrix.Translation((0.0, 0.095, 0.62)))
        b.cyl((0.0, 0.095, 0.99), (0.0, 0.095, 1.03), 0.02, PD, segs=10)
        bx(b, (-0.06, 0.08, 1.03), (0.05, 0.11, 1.05), PD, bev=0.003)
        bx(b, (-0.05, 0.08, 1.05), (0.04, 0.11, 1.065), PD, bev=0.003)
        S.sweep(b, [(0.03, 0.12, 1.02), (0.07, 0.16, 0.95), (0.085, 0.17, 0.75), (0.08, 0.14, 0.6)],
                S.circle(0.008, 6), PD, core=False)
        bx(b, (-0.1, 0.0, 1.35), (0.1, 0.004, 1.55), RED, bev=0.001)
        label(b, "FIRE", (0.0, 0.004, 1.49), (0, 1, 0), (0, 0, 1), 0.04, 0.17, 0.05, slot=RED, ink=PW)
        label(b, "EXTINGUISHER", (0.0, 0.004, 1.40), (0, 1, 0), (0, 0, 1), 0.022, 0.18, 0.035, slot=RED, ink=PW)
        label(b, "WATER", (0.0, 0.176, 0.70), (0, 1, 0), (0, 0, 1), 0.03, 0.1, 0.04, slot=PAPER, ink=INK)
    r.wear = wear_rules([dict(box=((-0.1, 0.0, 0.38), (0.1, 0.2, 0.46)), soft=0.05, r=0.6, edge=0.6)],
                        dust_above=0.9, dust=0.6)
    inst(r, "Back Hall", (3.7, 0.0, 8.95), 90.0, note="west wall by the packing bench, clear of the cross route")
    inst(r, "Utility", (5.72, -2.6, 3.5), 180.0, note="north wall beside the door, near the fuse box")
    return r


def call_point():
    r = new_rig("SM_L1_Back_CallPoint_A",
                "Manual fire alarm call point at 1.4 m: red square box with a white push element, back box and a "
                "conduit stub up to 2.0 m. Pivot: wall face at floor level")
    b = r.part("Body")
    with Frame(b):
        bx(b, (-0.045, 0.0, 1.355), (0.045, 0.045, 1.445), PR, bev=0.004)
        bx(b, (-0.03, 0.045, 1.37), (0.03, 0.05, 1.43), PW, bev=0.001)
        label(b, "PRESS", (0.0, 0.05, 1.40), (0, 1, 0), (0, 0, 1), 0.011, 0.05, 0.016, slot=PW, ink=INK)
        b.cyl((0.0, 0.012, 1.445), (0.0, 0.012, 2.0), 0.01, PWA, segs=8, core=False)
    r.wear = wear_rules([dict(box=((-0.03, 0.04, 1.37), (0.03, 0.06, 1.43)), soft=0.02, g=0.5)])
    r.lods = False
    inst(r, "Back Hall", (8.3, 0.0, 7.55), 270.0)
    return r


def fire_notice():
    r = new_rig("SM_L1_Back_FireActionNotice_A",
                "Fire action notice (invented wording, no brand): A4 rigid plastic, blue band, headings as geometry, "
                "fine print as ink lines. Pivot: wall face at floor level, sign centre at 1.5 m")
    b = r.part("Body")
    with Frame(b):
        bx(b, (-0.105, 0.0, 1.35), (0.105, 0.003, 1.65), PW, bev=0.0008)
        bx(b, (-0.105, 0.003, 1.59), (0.105, 0.0034, 1.65), SB, bev=0.0)
        label(b, "FIRE ACTION", (0.0, 0.0034, 1.62), (0, 1, 0), (0, 0, 1), 0.026, 0.19, 0.04, slot=SB, ink=PW)
        label(b, "RAISE THE ALARM", (0.0, 0.003, 1.565), (0, 1, 0), (0, 0, 1), 0.011, 0.19, 0.016, slot=PW, ink=INK)
        for i in range(4):
            bx(b, (-0.09, 0.003, 1.545 - i * 0.01), (0.07 - 0.02 * (i % 2), 0.0033, 1.5465 - i * 0.01), INK, bev=0.0,
               core=False)
        label(b, "LEAVE BY THE NEAREST EXIT", (0.0, 0.003, 1.49), (0, 1, 0), (0, 0, 1), 0.009, 0.19, 0.014, slot=PW,
              ink=INK)
        for i in range(4):
            bx(b, (-0.09, 0.003, 1.47 - i * 0.01), (0.08 - 0.03 * (i % 2), 0.0033, 1.4715 - i * 0.01), INK, bev=0.0,
               core=False)
        label(b, "ASSEMBLY POINT: QUAY CORNER", (0.0, 0.003, 1.40), (0, 1, 0), (0, 0, 1), 0.009, 0.19, 0.014,
              slot=PW, ink=INK)
        label(b, "DO NOT USE THE LIFT OR RETURN", (0.0, 0.003, 1.375), (0, 1, 0), (0, 0, 1), 0.008, 0.19, 0.012,
              slot=PW, ink=INK)
    r.wear = wear_rules([], dust_above=1.6, dust=0.5)
    r.lods = False
    inst(r, "Back Hall", (8.3, 0.0, 8.35), 270.0)
    inst(r, "Cellar", (8.3, -2.6, 5.4), 270.0, note="east wall on the way to the stairs")
    return r


def radiator():
    W, H = 1.0, 0.6
    r = new_rig("SM_L1_Back_Radiator_A",
                "Double steel panel radiator 1000 x 600, grey-white powder coat, top grille, wall brackets, thermostatic "
                "and lockshield valves on 15 mm copper tails to the floor. Pivot: wall face at floor level")
    b = r.part("Body")
    with Frame(b):
        z0, z1 = 0.15, 0.15 + H
        for y0 in (0.04, 0.075):
            bx(b, (-W / 2, y0, z0), (W / 2, y0 + 0.022, z1), PEG, bev=0.004)
        for i in range(14):
            x = -W / 2 + 0.04 + i * (W - 0.08) / 13
            bx(b, (x - 0.004, 0.064, z1 - 0.004), (x + 0.004, 0.073, z1), PD, bev=0.0, core=False)
        for x in (-0.38, 0.38):
            bx(b, (x - 0.02, 0.0, z1 - 0.08), (x + 0.02, 0.04, z1 - 0.04), PEG, bev=0.002, core=False)
        for s, slot in ((-1, PW), (1, PW)):
            xv = s * (W / 2 + 0.05)
            b.cyl((s * W / 2, 0.06, z0 + 0.03), (xv, 0.06, z0 + 0.03), 0.009, COP, segs=8, core=False)
            S.lathe(b, [(0.0, z0 - 0.02), (0.016, z0 - 0.02), (0.016, z0 + 0.06), (0.0, z0 + 0.06)], COP, segs=10,
                    at=Matrix.Translation((xv, 0.06, 0.0)))
            b.cyl((xv, 0.06, z0 + 0.06), (xv, 0.06, z0 + 0.14 if s < 0 else z0 + 0.09), 0.02 if s < 0 else 0.012,
                  slot, segs=10, core=False)
            b.cyl((xv, 0.06, 0.0), (xv, 0.06, z0 - 0.02), 0.0075, COP, segs=8, core=False)
    r.wear = wear_rules([dict(box=((-W / 2, 0.0, 0.15), (W / 2, 0.1, 0.25)), soft=0.05, r=0.35, edge=0.6)],
                        dust_above=0.7, dust=0.6)
    inst(r, "Back Hall", (3.7, 0.0, 7.9), 90.0, note="west wall, under the notice board")
    return r


# ---------------------------------------------------------------- services (one model per room, pivot = clear centre)

class Room:
    def __init__(self, name):
        (self.x0, self.z0, self.x1, self.z1), self.fy = clear_rect(name)
        self.cx, self.cz = round((self.x0 + self.x1) / 2, 3), round((self.z0 + self.z1) / 2, 3)

    def L(self, x, y, z):
        """level (x, y, z) -> model frame (pivot at the clear centre on the floor, yaw 0)."""
        return (x - self.cx, z - self.cz, y - self.fy)


def _switch(p, Rm, x, y, z, normal, gangs=1):
    """A metal-clad switch plate on a wall at level (x, y, z), its face along `normal` (level x or z)."""
    nx, nz = normal
    c = Vector(Rm.L(x, y, z))
    w = 0.087 if gangs == 1 else 0.146
    if nx:
        a = c + Vector((0.0 if nx > 0 else -0.035, -w / 2, -0.043))
        bx(p, (c.x, c.y - w / 2, c.z - 0.043), (c.x + nx * 0.035, c.y + w / 2, c.z + 0.043), GV, bev=0.003)
        for g in range(gangs):
            yy = c.y + (g - (gangs - 1) / 2) * 0.05
            bx(p, (c.x + nx * 0.035, yy - 0.01, c.z - 0.017), (c.x + nx * 0.045, yy + 0.01, c.z + 0.017), PW, bev=0.002)
    else:
        bx(p, (c.x - w / 2, c.y, c.z - 0.043), (c.x + w / 2, c.y + nz * 0.035, c.z + 0.043), GV, bev=0.003)
        for g in range(gangs):
            xx = c.x + (g - (gangs - 1) / 2) * 0.05
            bx(p, (xx - 0.01, c.y + nz * 0.035, c.z - 0.017), (xx + 0.01, c.y + nz * 0.045, c.z + 0.017), PW, bev=0.002)


def _run(p, Rm, pts, r=0.0105, slot=GV, sad=True):
    q = [Rm.L(*pt) for pt in pts]
    pipe(p, q, r, slot, segs=8, joints=True)
    if sad:
        for a, b in zip(q[:-1], q[1:]):
            saddles(p, a, b, r, slot=slot)


def _jbox(p, Rm, x, y, z, up=True):
    c = Rm.L(x, y, z)
    p.cyl((c[0], c[1], c[2] - (0.045 if up else 0.0)), (c[0], c[1], c[2] + (0.0 if up else 0.045)), 0.035, GV, segs=10,
          core=False)


def services_back_hall():
    Rm = Room("Back Hall")
    r = new_rig("SM_L1_Back_Services_BackHall_A",
                "Back hall services: two-gang switch by the staff door, galvanised steel conduit up the wall and along "
                "the ceiling to the two battens and the emergency light, round junction boxes; timber bump rails at "
                "hand (0.9 m) and trolley (0.3 m) height along the south wall, scuffed. Pivot: the hall's clear centre "
                "on the floor", kind="hero")
    p = r.part("Services")
    C = 2.985
    with Frame(p):
        _switch(p, Rm, 6.45, 1.2, 6.1, (0, 1), gangs=2)
        _run(p, Rm, [(6.45, 1.25, 6.111), (6.45, C, 6.111), (6.45, C, 8.5)], sad=True)
        _run(p, Rm, [(5.0, C, 8.5), (7.6, C, 8.5)])
        _run(p, Rm, [(7.6, C, 8.5), (8.289, C, 8.5), (8.289, C, 6.75), (8.289, 2.6, 6.75)])
        for x in (5.0, 6.45, 7.0):
            _jbox(p, Rm, x, C, 8.5)
        # bump rails
        for zc, h in ((0.30, 0.10), (0.90, 0.12)):
            a = Rm.L(4.5, zc - h / 2, 6.1)
            b = Rm.L(6.48, zc + h / 2, 6.125)
            bx(p, a, b, BEECH, bev=0.004)
    r.wear = wear_rules([dict(box=(Rm.L(4.5, 0.25, 6.12), Rm.L(6.48, 0.35, 6.13)), soft=0.01, r=0.85, edge=0.6,
                              vary=0.8),
                         dict(box=(Rm.L(4.5, 0.84, 6.12), Rm.L(6.48, 0.96, 6.13)), soft=0.01, r=0.6, g=0.4, edge=0.6,
                              vary=0.8),
                         dict(box=(Rm.L(6.4, 1.15, 6.1), Rm.L(6.5, 1.25, 6.16)), soft=0.03, g=0.7, r=0.3)],
                        dust_above=1.5, dust=0.5)
    r.lods = False
    inst(r, "Back Hall", (Rm.cx, Rm.fy, Rm.cz), 0.0)
    return r


def services_stair():
    Rm = Room("Stairwell")
    r = new_rig("SM_L1_Back_Services_Stair_A",
                "Stairwell services (ground to basement): light switches by the stair door at both levels, conduit up to "
                "the bulkheads. Pivot: the stairwell's clear centre on the ground floor", kind="hero")
    p = r.part("Services")
    with Frame(p):
        _switch(p, Rm, 8.5, 1.2, 7.45, (1, 0))
        _run(p, Rm, [(8.511, 1.25, 7.45), (8.511, 2.95, 7.45), (8.511, 2.95, 6.111), (9.45, 2.95, 6.111),
                     (9.45, 2.58, 6.111)])
        _switch(p, Rm, 8.5, -1.4, 7.45, (1, 0))
        _run(p, Rm, [(8.511, -1.35, 7.45), (8.511, -0.25, 7.45), (8.511, -0.25, 6.111), (9.45, -0.25, 6.111),
                     (9.45, -0.37, 6.111)])
    r.wear = wear_rules([], dust_above=-3.0, dust=0.4)
    r.lods = False
    inst(r, "Stairwell", (Rm.cx, Rm.fy, Rm.cz), 0.0, note="also serves the Basement Stairs (one volume)")
    return r


def services_cellar():
    Rm = Room("Cellar")
    r = new_rig("SM_L1_Back_Services_Cellar_A",
                "Cellar services: switch by the stair door and conduit to the bulb; a galvanised cable tray on drop rods "
                "from the utility's wall to the stair wall carrying the shop's supply and alarm cables; heating flow "
                "and return in copper from the boiler corner along the north and west walls to the utility; a cast "
                "iron soil stack with a rodding eye into the floor; a pump discharge pipe from the sump. Pivot: the "
                "cellar's clear centre on the floor", kind="hero")
    p = r.part("Services")
    C = -0.215
    with Frame(p):
        _switch(p, Rm, 8.3, -1.4, 7.45, (-1, 0))
        _run(p, Rm, [(8.289, -1.35, 7.45), (8.289, C, 7.45), (6.0, C, 7.45), (6.0, C, 6.68)])
        # cable tray along x 6.9, z 3.75 -> 9.25
        y0, y1 = -0.34, -0.30
        a, b = Rm.L(6.82, y0, 3.71), Rm.L(6.98, y0 + 0.004, 8.55)
        bx(p, a, b, GV, bev=0.0)
        for xs in (6.82, 6.976):
            bx(p, Rm.L(xs, y0, 3.71), Rm.L(xs + 0.004, y1, 8.55), GV, bev=0.0)
        for z in (4.2, 5.4, 6.6, 7.8):
            for xs in (6.81, 6.99):
                p.cyl(Rm.L(xs, y0 - 0.01, z), Rm.L(xs, -0.2, z), 0.004, GV, segs=6, core=False)
            bx(p, Rm.L(6.80, y0 - 0.012, z - 0.02), Rm.L(7.0, y0, z + 0.02), GV, bev=0.0)
        for i, (dx, rr, sl) in enumerate(((0.0, 0.009, PD), (0.03, 0.007, PWA), (0.06, 0.011, PD), (0.1, 0.006, PW),
                                          (0.12, 0.008, PD))):
            pipe(p, [Rm.L(6.84 + dx, y0 + 0.004 + rr, 3.71), Rm.L(6.84 + dx, y0 + 0.004 + rr, 8.5)], rr, sl, segs=6,
                 joints=False)
        # heating pipes: from the boiler riser (7.95, ceiling, 9.25) west along the north wall, south along the west
        for k, dy in ((0, 0.0), (1, 0.05)):
            pts = [(7.65 - k * 0.06, C - 0.02 - dy, 9.15), (7.65 - k * 0.06, C - 0.02 - dy, 9.25 - k * 0.06),
                   (3.75 + k * 0.06, C - 0.02 - dy, 9.25 - k * 0.06), (3.75 + k * 0.06, C - 0.02 - dy, 3.75)]
            q = [Rm.L(*t) for t in pts]
            pipe(p, q, 0.011, COP, segs=8)
            for aa, bb in zip(q[:-1], q[1:]):
                saddles(p, aa, bb, 0.011, slot=COP, every=1.0)
        # soil stack
        p.cyl(Rm.L(8.2, -2.6, 4.7), Rm.L(8.2, -0.2, 4.7), 0.055, IRON, segs=12, core=False)
        for y in (-1.2, -0.6):
            p.cyl(Rm.L(8.2, y - 0.04, 4.7), Rm.L(8.2, y + 0.04, 4.7), 0.065, IRON, segs=12, core=False)
        p.cyl(Rm.L(8.2, -2.25, 4.7), Rm.L(8.14, -2.25, 4.7), 0.035, IRON, segs=10, core=False)
        p.cyl(Rm.L(8.14, -2.25, 4.7), Rm.L(8.12, -2.25, 4.7), 0.04, IRON, segs=10, core=False)
        # pump discharge from the sump (7.9, 4.1) up the east wall to the ceiling
        pipe(p, [Rm.L(7.95, -2.6, 4.1), Rm.L(8.25, -2.4, 4.1), Rm.L(8.25, -0.3, 4.1), Rm.L(8.25, -0.3, 3.71)], 0.02,
             PD, segs=8)
    r.wear = wear_rules([], dust_above=-3.0, dust=0.75, damp_below=0.4, damp=0.7)
    r.lods = False
    inst(r, "Cellar", (Rm.cx, Rm.fy, Rm.cz), 0.0)
    return r


def services_utility():
    Rm = Room("Utility")
    r = new_rig("SM_L1_Back_Services_Utility_A",
                "Utility services on the east wall: a meter board (electricity meter, supplier's cut-out, earth block) "
                "fed from the floor, 100 x 50 cable trunking at high level tying the meter board, the fuse box riser "
                "and the alarm panel riser together, the telecom box north of the panel, warning and circuit labels "
                "(invented wording); the light switch and conduit to the batten; the water main with its stop tap in "
                "the north-west corner. Pivot: the utility's clear centre on the floor", kind="hero")
    p = r.part("Services")
    F = -2.6
    E = 5.9
    with Frame(p):
        # meter board 0.6 wide (z 0.35..0.95), 0.8 high on the east wall
        bx(p, Rm.L(E - 0.018, F + 1.0, 0.35), Rm.L(E, F + 1.8, 0.95), TPD, bev=0.002)
        bx(p, Rm.L(E - 0.018 - 0.11, F + 1.35, 0.45), Rm.L(E - 0.018, F + 1.62, 0.66), PEG, bev=0.006)
        bx(p, Rm.L(E - 0.018 - 0.113, F + 1.5, 0.48), Rm.L(E - 0.018 - 0.11, F + 1.58, 0.63), PD, bev=0.0)
        label(p, "0 4 7 2 9", Rm.L(E - 0.1315, F + 1.54, 0.555), (-1, 0, 0), (0, 0, 1), 0.016, 0.14, 0.03,
              slot=PD, ink=PW)
        bx(p, Rm.L(E - 0.018 - 0.09, F + 1.1, 0.70), Rm.L(E - 0.018, F + 1.32, 0.86), PD, bev=0.005)
        bx(p, Rm.L(E - 0.018 - 0.05, F + 1.1, 0.48), Rm.L(E - 0.018, F + 1.22, 0.62), PEG, bev=0.003)
        p.cyl(Rm.L(E - 0.06, F, 0.78), Rm.L(E - 0.06, F + 1.1, 0.78), 0.016, PD, segs=8, core=False)
        # high-level trunking z 0.4 .. 3.42 at y -0.62..-0.52
        bx(p, Rm.L(E - 0.05, -0.62, 0.40), Rm.L(E, -0.52, 3.42), PWA, bev=0.002)
        bx(p, Rm.L(E - 0.05, -0.62, 0.62), Rm.L(E, F + 1.8, 0.70), PWA, bev=0.002)
        # telecom box z 3.15..3.40
        bx(p, Rm.L(E - 0.07, -1.62, 3.15), Rm.L(E, -1.38, 3.40), PEG, bev=0.006)
        bx(p, Rm.L(E - 0.073, -1.55, 3.20), Rm.L(E - 0.07, -1.45, 3.35), PD, bev=0.0)
        p.cyl(Rm.L(E - 0.035, -1.38, 3.275), Rm.L(E - 0.035, -0.62, 3.275), 0.008, PWA, segs=8, core=False)
        # labels
        tri = [(0.0, 0.06), (-0.065, -0.05), (0.065, -0.05)]
        S.plate(p, _ccw(tri), 0.0, 0.002, "Sign_Yellow", core=False,
                at=S.frame(Rm.L(E, -1.0, 1.72), (0, -1, 0), (0, 0, 1)))
        bx(p, Rm.L(E - 0.0025, -1.2, 1.64), Rm.L(E, -1.12, 1.80), PAPER, bev=0.0)
        label(p, "DANGER 230 V", Rm.L(E - 0.0025, -1.16, 1.72), (-1, 0, 0), (0, 0, 1), 0.014, 0.15, 0.03,
              slot=PAPER, ink=INK)
        bx(p, Rm.L(E - 0.0025, -1.3, 1.64), Rm.L(E, -1.24, 1.80), PAPER, bev=0.0)
        label(p, "MAIN SWITCH: OFF = SHOP DARK", Rm.L(E - 0.0025, -1.27, 1.72), (-1, 0, 0), (0, 0, 1), 0.008,
              0.155, 0.02, slot=PAPER, ink=INK)
        bx(p, Rm.L(E - 0.0025, -1.05, 2.53), Rm.L(E, -0.95, 2.71), PAPER, bev=0.0)
        label(p, "ALARM CONTROL", Rm.L(E - 0.0025, -1.0, 2.62), (-1, 0, 0), (0, 0, 1), 0.012, 0.17, 0.03,
              slot=PAPER, ink=INK)
        bx(p, Rm.L(E - 0.0025, -0.98, 3.12), Rm.L(E, -0.9, 3.42), "Sign_Blue", bev=0.0)
        label(p, "DO NOT SWITCH OFF", Rm.L(E - 0.0025, -0.94, 3.27), (-1, 0, 0), (0, 0, 1), 0.012, 0.28, 0.03,
              slot="Sign_Blue", ink=PW)
        # light switch by the door (north wall, east of it) and conduit to the batten at (4.2, ceiling, 1.8)
        _switch(p, Rm, 5.68, -1.4, 3.5, (0, -1))
        _run(p, Rm, [(5.68, -1.35, 3.489), (5.68, -0.215, 3.489), (4.2, -0.215, 3.489), (4.2, -0.215, 2.6)])
        _jbox(p, Rm, 4.2, -0.215, 2.6)
        # water main and stop tap (north-west corner) to the tank (2.8, 1.8)
        pipe(p, [Rm.L(2.6, F, 3.3), Rm.L(2.6, F + 0.9, 3.3), Rm.L(2.6, F + 1.5, 3.3), Rm.L(2.6, F + 1.5, 2.3)], 0.011,
             COP, segs=8)
        p.cyl(Rm.L(2.6, F + 0.85, 3.3), Rm.L(2.6, F + 0.95, 3.3), 0.02, COP, segs=10, core=False)
        p.cyl(Rm.L(2.6, F + 0.9, 3.3), Rm.L(2.67, F + 0.9, 3.3), 0.006, COP, segs=6, core=False)
        bx(p, Rm.L(2.665, F + 0.88, 3.26), Rm.L(2.675, F + 0.92, 3.34), PR, bev=0.002)
    r.wear = wear_rules([dict(box=(Rm.L(5.5, -1.8, 1.8), Rm.L(5.9, -0.8, 3.1)), soft=0.2, g=0.3)], dust_above=-3.0,
                        dust=0.55, damp_below=0.3, damp=0.5)
    r.lods = False
    inst(r, "Utility", (Rm.cx, Rm.fy, Rm.cz), 0.0)
    return r


def registry_fit():
    return [bulkhead(), emergency_light(), bare_bulb(), extinguisher(), call_point(), fire_notice(), radiator(),
            services_back_hall(), services_stair(), services_cellar(), services_utility()]
