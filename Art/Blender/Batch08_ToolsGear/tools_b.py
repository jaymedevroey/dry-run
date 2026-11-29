"""Batch08: magnetic core drill rig for the safe, its bit case, and the circle glass cutter."""

import math

from mathutils import Matrix, Vector

import common as C
from common import (AB, AC, CI, GL, NW, PD, PM, PTBW, PW, RG, RS, S, SS, TS, TSD, Tool, basis, rot)

LABEL_RES = 4          # printed lettering: 16 segments round a closed curve, as on the cards (Batch02 ruling)

# DIN 338 jobber drills: diameter -> (overall length, flute length), metres
DIN338 = {0.006: (0.093, 0.057), 0.008: (0.117, 0.075), 0.010: (0.133, 0.087), 0.013: (0.151, 0.101)}


def twist_r(R, phi):
    """Radius of a jobber twist drill section at angle phi (degrees, 0..360): two lands, each a 10 degree margin at
    full diameter then body clearance 3 % under it, and two flutes dipping to an 18 % core (web)."""
    a = phi % 180.0
    if a <= 10.0:
        return R
    if a <= 78.0:
        return R * 0.965
    u = (a - 78.0) / 102.0                      # across the flute: steep cutting face first, a long heel after
    g = 1.0 - math.sin(math.pi * min(1.0, u ** 0.8)) ** 0.85
    return R * (0.18 + (0.965 - 0.18) * g) if u < 0.97 else R * (0.18 + (1.0 - 0.18) * g)


TWIST_PHI = [0, 10, 40, 78, 94, 116, 140, 164]       # 16 round the section


def bit(m, d, at, slot_flute=TSD, slot_tip=TS, rings_per_pitch=18, etch=None, flat_slot=TS):
    """A DIN 338 jobber twist drill along local -z from z = 0 (shank end) to the point: shank, two flutes round an
    18 % web with 10 degree margins, 30 degree helix, 118 degree point with its two lips; the point is the brazed
    carbide (lighter: Stainless_Brushed on the Tool_Steel_Dark flutes). etch: size marking sunk into the shank."""
    L, F = DIN338[d]
    R = d / 2
    k = math.tan(math.radians(30)) / R          # helix twist per metre along the axis
    pitch = 2 * math.pi / k
    m.push(at)
    shank = L - F
    phis = TWIST_PHI + [p + 180 for p in TWIST_PHI]
    nu = len(phis)

    def shank_solid(mm_):
        S.lathe(mm_, [(0.0, -shank - 0.0015), (R * 0.985, -shank - 0.0015), (R, -shank + 0.001), (R, -0.0005),
                      (R - 0.0004, 0.0), (0.0, 0.0)], slot_flute, segs=nu)

    if etch:
        def cut(mm_):
            # round 3: figures 2.5 mm high (cap height 0.70 of the font size); they were about 1.5 mm and read as specks
            S.text(mm_, etch, 0.0025 / 0.70, flat_slot, depth=0.0009, resolution=3,
                   at=S.frame((R - 0.00035, 0.0, -shank * 0.45), (0, 0, -1), (0, 1, 0)))
        S.boolean(m, shank_solid, cut, weld=8e-5)      # a finer weld than round 2's 0.2 mm, which ate the decimal point
    else:
        shank_solid(m)
    rows = max(12, int(round(F / (pitch / rings_per_pitch))))
    zp = R / math.tan(math.radians(59))          # point length (118 degrees included)

    def point(i, kk):
        if i <= rows:
            z = -shank - F * i / rows
            scale = 1.0
        else:
            j = i - rows
            z = -shank - F - zp * j / 3
            scale = 1 - j / 3
        phi = -phis[kk]                       # clockwise seen from above: rings run down -z
        r = twist_r(R, -phi) * scale
        tw = math.radians(phi) + k * (-z - shank)
        return Vector((r * math.cos(tw), r * math.sin(tw), z))

    lip_rows = rows - max(1, int(round(0.004 / (F / rows))))
    S.tube(m, point, nu, rows + 3, slot_flute, slot_fn=lambda i, kk: slot_tip if i >= lip_rows else slot_flute,
           caps=(True, True), cap_slots=(slot_flute, slot_tip), apex=(None, (0.0, 0.0, -shank - F - zp)))
    m.pop()
    return L


def drill():
    ref = [
        dict(what="magnet base length x width", ref_m=(0.195, 0.070), source="FEIN AJMU 137 PMQW data sheet: magnet "
             "base 195 x 70 mm, 9,000 N, 18 V; no brand on the model", key="base"),
        dict(what="feed stroke", ref_m=0.135, source="same: stroke 135 mm (5 5/16 in)", key="stroke"),
        dict(what="twist drill 8 mm, overall x flute length", ref_m=(0.117, 0.075), source="DIN 338 jobber series",
             key="bit"),
        dict(what="overall height and length", ref_m=None, source="estimate: Milwaukee M18 FMDP class, length 350 mm, "
             "13 kg (Screwfix); height not published", key="overall", estimate=True),
    ]
    t = Tool("SM_Tool_Drill_Mag_A", "Drill", "Safe drill: 18 V cordless magnetic drill with a permanent-magnet "
             "base (holds on the safe's steel door), rack-and-pinion feed, cast gearbox with a two-speed selector, "
             "vented motor, keyed 13 mm chuck, carbide-tipped 8 mm twist drill, slide-on battery pack; a working "
             "crew's machine: chipped base paint, ground pole faces, swarf in the corners. GDD 8 drill: 3 slots, "
             "tier 3 safe 45 s, 10 m continuous", ref)
    # ---- magnet base (root frame: origin on the bit axis in the contact plane; spindle along -z)
    base = t.part("Base", note="permanent-magnet base: two ground pole shoes, non-magnetic separator, painted housing")
    y0, y1 = -0.235, -0.040
    base.box((-0.035, y0, 0.0), (-0.0015, y1, 0.010), TS, bevel=0.0006, faces={"+z": TSD, "-x": TSD, "+x": TSD, "-y": TSD, "+y": TSD})
    base.box((0.0015, y0, 0.0), (0.035, y1, 0.010), TS, bevel=0.0006, faces={"+z": TSD, "-x": TSD, "+x": TSD, "-y": TSD, "+y": TSD})
    base.box((-0.0015, y0 + 0.001, 0.0008), (0.0015, y1 - 0.001, 0.010), PD)
    S.plate(base, S.rounded_rect(0.070, y1 - y0, 0.006, seg=3, cy=(y0 + y1) / 2), 0.010, 0.058, PTBW, chamfer=0.002, seg=1)
    for x, nx in ((0.035, 1), (-0.035, -1)):
        S.cap_screw(base, S.frame((x, -0.065, 0.040), (0, nx, 0), (0, 0, 1)), 0.005, TSD)
    S.sweep(base, [(0.0, y0 + 0.002, 0.026), (0.0, y0 - 0.008, 0.028), (0.0, y0 - 0.013, 0.036), (0.0, y0 - 0.008, 0.044),
                   (0.0, y0 + 0.002, 0.046)], S.circle(0.0028, 8), TS, up=(1, 0, 0))     # safety-strap eye
    # rating plate, no maker (round 3: the lettering of round 1 is back, printed on the plate as glyph faces)
    S.label(base, "18V 9000N", 0.0060, TS, CI, 0.045, 0.014, 0.0006, resolution=LABEL_RES, width=0.036,
            at=S.frame((0.0350, -0.1175, 0.0270), (0, 1, 0), (0, 0, 1)))
    # swarf: three curls of 8 mm chips caught in the corners at the column foot
    for (cx, cy, a0) in ((0.024, -0.050, 0.3),):
        pts = []
        for s_ in range(9):
            a = a0 + s_ * 0.75
            rr = 0.0035 + 0.0006 * s_
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a), 0.0585 + 0.0011 * s_))
        S.sweep(base, pts, S.rect(0.0018, 0.0003), TS, up=(0, 0, 1))
    # ---- magnet switch lever (rotates about x, 0 OFF pointing -y, 180 ON)
    lever = t.part("Magnet_Lever", loc=(-0.0350, -0.150, 0.034),
                   motion=dict(kind="rotate", axis=(-1, 0, 0), travel_deg=[0, 180], note="magnet OFF at 0, ON at 180"))
    S.lathe(lever, [(0.0, 0.0), (0.0150, 0.0), (0.0150, 0.0060), (0.0135, 0.0075), (0.0, 0.0075)], AB, segs=16,
            at=S.frame((0, 0, 0), (0, 0, 1), (0, 1, 0)))
    lever.box((-0.0105, -0.072, -0.0045), (-0.0055, 0.0, 0.0045), AB, bevel=0.0012)
    S.lathe(lever, [(0.0, 0.0), (0.0075, 0.0), (0.0085, 0.0040), (0.0085, 0.0180), (0.0070, 0.0230), (0.0, 0.0240)], RG,
            segs=12, at=S.frame((-0.0105, -0.066, 0.0), (0, 0, 1), (0, 1, 0)))
    # ---- column (static): electronics housing, slide, battery rail, carry handle, controls, key holder
    col = t.part("Column", note="drill body: mid-grey housing, aluminium dovetail slide, battery rail, carry handle")
    S.plate(col, S.rounded_rect(0.092, 0.122, 0.010, seg=3, cy=-0.111), 0.058, 0.400, PM, chamfer=0.0025, seg=1)
    S.plate(col, S.rounded_rect(0.086, 0.116, 0.008, seg=3, cy=-0.111), 0.400, 0.408, PD, chamfer=0.0015)
    # round 3: the dovetail and the battery rail lose their sub-millimetre chamfers (they sit inside the slide and
    # behind the battery pack); the triangles pay for the handle, the bosses and the plate's lettering
    S.plate(col, [(-0.026, -0.0505), (0.026, -0.0505), (0.032, -0.042), (-0.032, -0.042)], 0.090, 0.396, AC)
    col.box((-0.036, -0.1765, 0.198), (0.036, -0.1715, 0.330), PD)                         # battery rail plate
    for x in (-0.030, 0.030):
        col.box((x - 0.003, -0.1790, 0.198), (x + 0.003, -0.1760, 0.330), AC)
    # carry handle (Batch11 refit, 29-11-2026, integrator ruling on the arms review round 1): sized for a gloved
    # hand. 111 mm between the posts' inner faces (CCOHS, Hand Tool Ergonomics - Tool Design: handles not less than
    # 100 mm, about 120 mm recommended, longer with gloves), a 30 mm rubber-gripped bar (same source: 30 to 50 mm for
    # a power grip), 35 mm clear between the bar and the top plate; the posts stand on two cast feet past the plate's
    # ends, each held by two M5 button-head screws. Was a 21 mm bar, 54 mm between the corner radii over a 25 mm gap.
    rb = 0.014
    ya, yb, zc = -0.0405, -0.1815, 0.458
    handle_path = [(0, ya, 0.404)]
    for cy, a0 in ((ya - rb, 0.0), (yb + rb, 90.0)):
        for i in range(6):
            a = math.radians(a0 + 90.0 * i / 5)
            handle_path.append((0, cy + rb * math.cos(a), zc - rb + rb * math.sin(a)))
    handle_path.append((0, yb, 0.404))
    S.sweep(col, handle_path, S.circle(0.015, 10), PD, up=(1, 0, 0), slot_fn=lambda i, k: RG if 1 <= i <= 12 else PD)
    for y in (ya, yb):                               # cast feet past the plate's ends, two cap screws each
        col.box((-0.016, y - 0.014, 0.400), (0.016, y + 0.014, 0.410), PD)
        for x in (-0.011, 0.011):
            # M5 button-head screw (ISO 7380: head 9.5 mm, 2.75 mm high), 6 segments for the triangle budget
            S.lathe(col, [(0.0, 0.0), (0.00475, 0.0), (0.00475, 0.0012), (0.0, 0.00275)], TSD, segs=6,
                    at=S.frame((x, y + (0.010 if y > -0.111 else -0.010), 0.410), (1, 0, 0), (0, 1, 0)))
    # round 3: the housing is two shells: the split line up both sides, four screw bosses on the control side
    for x0, x1, spans in ((-0.0463, -0.0460, ((0.062, 0.297), (0.375, 0.398))), (0.0460, 0.0463, ((0.062, 0.278), (0.322, 0.398)))):
        for z0, z1 in spans:
            col.box((x0, -0.1116, z0), (x1, -0.1104, z1), PD)
    for y, z in ((-0.150, 0.075), (-0.072, 0.075), (-0.150, 0.386), (-0.072, 0.386)):
        S.lathe(col, [(0.0, 0.0), (0.0048, 0.0), (0.0048, 0.0016), (0.0026, 0.0016), (0.0, 0.0016)],
                PM, segs=8, slots=[PM, PM, PM, TSD], at=S.frame((-0.046, y, z), (0, 0, 1), (0, 1, 0)))     # boss, screw head
    col.box((-0.0475, -0.150, 0.300), (-0.0455, -0.080, 0.372), PD, bevel=0.0008)        # control panel
    for (y, txt) in ((-0.130, "I"), (-0.100, "O")):
        S.lathe(col, [(0.0, 0.0), (0.0095, 0.0), (0.0095, 0.0030), (0.0085, 0.0042), (0.0, 0.0045)], RG, segs=12,
                at=S.frame((-0.0475, y, 0.348), (0, 0, 1), (0, 1, 0)))
        S.text(col, txt, 0.0080, PW, depth=0.0002, resolution=3, at=S.frame((-0.0520, y, 0.348), (0, -1, 0), (0, 0, 1)))
    S.lathe(col, [(0.0, 0.0), (0.0040, 0.0), (0.0040, 0.0015), (0.0, 0.0022)], PW, segs=12,
            at=S.frame((-0.0475, -0.115, 0.318), (0, 0, 1), (0, 1, 0)))
    col.box((-0.0500, -0.160, 0.170), (-0.0460, -0.130, 0.250), RG, bevel=0.0012)            # chuck key holder
    # ---- carriage: slides down the dovetail (feed), carries gearbox, motor, spindle
    car = t.part("Carriage", loc=(0, 0, 0.200),
                 motion=dict(kind="translate", axis=(0, 0, -1), travel_m=[0.0, 0.135],
                             note="feed: 0 retracted (bit tip 10 mm off the work), 0.135 full stroke; rack and pinion, "
                                  "about 113 mm per turn of the capstan"))
    car.tool_frame()
    car.box((-0.036, -0.042, 0.205), (0.036, -0.030, 0.386), AC)       # between column and motor: no chamfer (round 3)
    for x0, x1 in ((-0.041, -0.034), (0.034, 0.041)):
        car.box((x0, -0.0498, 0.205), (x1, -0.030, 0.386), AC)
    # cast gearbox: housing with a parting flange, three ribs, cap screws and the two-speed selector
    S.plate(car, S.rounded_rect(0.084, 0.074, 0.012, seg=3, cy=0.004), 0.200, 0.256, AC, chamfer=0.003, seg=1)
    S.plate(car, S.rounded_rect(0.088, 0.078, 0.013, seg=2, cy=0.004), 0.2285, 0.2325, AC)
    for y in (-0.016, 0.004, 0.024):
        car.box((-0.0455, y - 0.0018, 0.204), (-0.0405, y + 0.0018, 0.2525), AC, bevel=0.0007)
    for x, y in ((-0.034, 0.034), (0.034, 0.034)):
        S.cap_screw(car, S.frame((x, y, 0.256), (1, 0, 0), (0, 1, 0)), 0.004, TSD, segs=12)
    S.lathe(car, [(0.0, 0.0), (0.0110, 0.0), (0.0110, 0.0060), (0.0095, 0.0080), (0.0, 0.0085)], AB, segs=24,
            at=S.frame((0.042, 0.010, 0.229), (0, 1, 0), (0, 0, 1)))                 # selector knob on +x
    # round 3: the white pointer and the two white speed marks read as stray squares: the pointer is a rib of the
    # knob's own finish, the marks are gone
    car.box((0.0495, 0.0088, 0.2205), (0.0510, 0.0112, 0.2375), AB)
    # motor: mid-grey housing, exhaust slots near the gearbox, ribbed grip band, dark top cap with intake slots
    zc = 0.256

    def motor(mm_):
        S.lathe(mm_, [(0.0, zc), (0.040, zc), (0.040, zc + 0.006), (0.038, zc + 0.008), (0.038, 0.388),
                      (0.0368, 0.3905), (0.0340, 0.3925), (0.0, 0.394)], PM, segs=24, slots=[PM, PM, PM, PM, PD, PD, PD])

    def vents(mm_):
        for i in range(10):                                 # exhaust: 10 slots 3 x 16 mm round the bottom of the motor
            a = 2 * math.pi * (i + 0.5) / 10
            mm_.push(Matrix.Rotation(a, 4, "Z"))
            mm_.box((0.0345, -0.0015, zc + 0.012), (0.042, 0.0015, zc + 0.028), PD)
            mm_.pop()
        for i in range(6):                                  # intake: radial slots in the top
            a = 2 * math.pi * i / 6
            mm_.push(Matrix.Rotation(a, 4, "Z"))
            mm_.box((0.010, -0.0013, 0.3895), (0.030, 0.0013, 0.397), PD)
            mm_.pop()

    S.boolean(car, motor, vents)
    for i in range(12):                                     # ribbed grip band
        a = 2 * math.pi * (i + 0.5) / 12
        car.push(Matrix.Rotation(a, 4, "Z"))
        car.box((0.0372, -0.0015, 0.318), (0.0390, 0.0015, 0.372), PD)
        car.pop()
    for y in (-0.038, 0.038):                               # brush caps either side
        S.lathe(car, [(0.0, 0.0), (0.0065, 0.0), (0.0065, 0.0035), (0.0, 0.0035)], PD, segs=10,
                at=S.axis_frame((0.0, y * 0.97, 0.300), (0.0, y * 2.0, 0.300)))
    # spindle nose
    S.lathe(car, [(0.0, 0.170), (0.0110, 0.170), (0.0110, 0.180), (0.0165, 0.181), (0.0165, 0.199),
                  (0.0, 0.2005)], TSD, segs=12)
    car.pop()
    # chuck (spins about the spindle axis): bevelled nose with the bore and three jaws inside, key holes, gear ring
    chuck = t.part("Chuck", parent=car, loc=(0, 0, -0.030),
                   motion=dict(kind="rotate", axis=(0, 0, 1), travel_deg=["continuous"], note="spindle 130 to 520 rpm"))
    chuck.tool_frame()
    # round 3: the three chuck key holes are real 6 mm blind holes, 4.5 mm deep, cut into the body
    def chuck_body(mm_):
        S.lathe(mm_, [(0.0, 0.1080), (0.0062, 0.1080), (0.0062, 0.0990), (0.0074, 0.0975), (0.0100, 0.0975),
                      (0.0128, 0.0990), (0.0195, 0.1035), (0.0205, 0.1060), (0.0205, 0.1460), (0.0170, 0.1540),
                      (0.0120, 0.1610), (0.0110, 0.1700), (0.0, 0.1700)], TSD, segs=20,
                slots=[TSD, TSD, TS, TS, TS, TS, TS, TSD, TS, TS, TSD, TSD])

    def key_holes(mm_):
        for i in range(3):
            a = 2 * math.pi * i / 3 + 0.3
            p = Vector((math.cos(a), math.sin(a), 0))
            S.lathe(mm_, [(0.0, 0.0), (0.0030, 0.0), (0.0030, 0.0070), (0.0, 0.0070)], TSD, segs=10,
                    at=S.axis_frame(tuple(p * 0.0160 + Vector((0, 0, 0.1400))), tuple(p * 0.03 + Vector((0, 0, 0.1400)))))

    S.boolean(chuck, chuck_body, key_holes)

    def ring_pt(i, kk):
        r = 0.0225 if kk % 2 == 0 else 0.0204
        z = (0.1462, 0.1468, 0.1522, 0.1528)[i]
        rr = r if i in (1, 2) else 0.0204
        a = 2 * math.pi * kk / 36
        return Vector((rr * math.cos(a), rr * math.sin(a), z))

    S.tube(chuck, ring_pt, 36, 4, TS)                       # toothed key ring (18 teeth)
    for i in range(3):                                      # jaws: inside the bore, 15 degrees to the axis, on the shank
        a = 2 * math.pi * i / 3 + math.pi / 3
        c, s = math.cos(a), math.sin(a)
        chuck.push(Matrix(((c, -s, 0, 0), (s, c, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) @ Matrix.Translation((0.0040, 0, 0.0971))
                   @ Matrix.Rotation(math.radians(15), 4, "Y"))
        chuck.box((0.0, -0.0019, 0.0), (0.0024, 0.0019, 0.0110), TS)
        chuck.pop()
    bit_len = bit(chuck, 0.008, Matrix.Translation((0, 0, 0.0975 + 0.030)), rings_per_pitch=12)
    chuck.pop()
    # feed capstan (rotates about +x on the column's right side)
    feed = t.part("Feed_Handles", loc=(0.046, -0.111, 0.300),
                  motion=dict(kind="rotate", axis=(1, 0, 0), travel_deg=[0, 430],
                              note="capstan: one turn feeds about 113 mm (pinion pitch diameter 36 mm); 430 deg = 135 mm"))
    S.lathe(feed, [(0.0, 0.0), (0.0200, 0.0), (0.0200, 0.0140), (0.0185, 0.0165), (0.0110, 0.0172), (0.0110, 0.0200),
                   (0.0, 0.0205)], AB, segs=24, at=S.frame((0, 0, 0), (0, 0, 1), (0, -1, 0)))
    for i in range(3):
        a = math.radians(-30 + 120 * i)
        d = Vector((0, math.cos(a), math.sin(a)))
        p0 = Vector((0.008, 0, 0)) + d * 0.016
        p1 = Vector((0.008, 0, 0)) + d * 0.108
        S.lathe(feed, [(0.0, 0.0), (0.0052, 0.0), (0.0052, 0.092), (0.0, 0.0925)], TS, segs=10, at=S.axis_frame(p0, p1))
        S.lathe(feed, [(0.0, 0.0), (0.0080, 0.0), (0.0103, 0.0050), (0.0103, 0.0260), (0.0075, 0.0335),
                       (0.0, 0.0356)], RG, segs=24, at=S.axis_frame(p1 - d * 0.004, p1 + d))
        if i == 0:
            grip = p1 + d * 0.014
    # battery pack (slides up off its rail)
    bat = t.part("Battery", loc=(0, -0.2045, 0.205),
                 motion=dict(kind="translate", axis=(0, 0, 1), travel_m=[0.0, 0.070], note="release button, slide up to remove"))
    bat.tool_frame()
    S.plate(bat, S.rounded_rect(0.081, 0.064, 0.008, seg=3, cy=-0.2045), 0.205, 0.300, PD, chamfer=0.0025, seg=1)
    S.plate(bat, S.rounded_rect(0.077, 0.060, 0.007, seg=3, cy=-0.2045), 0.300, 0.318, PM, chamfer=0.0020, seg=1)
    for z in (0.222, 0.236, 0.250):
        bat.box((-0.0415, -0.226, z), (0.0415, -0.183, z + 0.006), RG, bevel=0.0012)
    bat.box((-0.012, -0.2335, 0.300), (0.012, -0.2280, 0.312), RG, bevel=0.0015)                # release button
    for i in range(4):
        bat.box((-0.012 + 0.006 * i - 0.0018, -0.2370, 0.290), (-0.012 + 0.006 * i + 0.0018, -0.2362, 0.2935), PW)
    bat.box((0.015, -0.2370, 0.2895), (0.021, -0.2362, 0.2940), RG)
    bat.pop()
    # chuck key in its holder
    key = t.part("Chuck_Key", loc=(-0.0480, -0.145, 0.252),
                 note="13 mm chuck key, stowed in the rubber holder", motion=dict(kind="free", note="taken to the chuck"))
    S.lathe(key, [(0.0, -0.075), (0.0024, -0.075), (0.0024, -0.064), (0.0045, -0.063), (0.0045, -0.012), (0.0060, -0.011),
                  (0.0060, 0.0), (0.0, 0.0)], TS, segs=10)
    S.lathe(key, [(0.0, -0.032), (0.0042, -0.032), (0.0042, 0.032), (0.0, 0.032)], TS, segs=8,
            at=S.frame((0, 0, -0.006), (0, 0, 1), (1, 0, 0)))
    for i in range(6):
        a = 2 * math.pi * i / 6
        c, s = math.cos(a), math.sin(a)
        key.push(Matrix(((c, -s, 0, 0), (s, c, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))))
        key.box((0.0040, -0.0008, -0.064), (0.0056, 0.0008, -0.059), TS)
        key.pop()
    t.empty("Grip_R", tuple(Vector((0.046, -0.111, 0.300)) + grip), note="right hand on the lowest feed knob")
    t.empty("Grip_L", (0, -0.111, 0.458), note="left hand on the carry handle (Batch11 refit: 120 mm inside, 30 mm sleeve)")
    t.empty("Use_Point", (0, 0, 0.1275 - DIN338[0.008][0]), parent=chuck, note="bit tip at rest; moves with the carriage")
    t.empty("Mount_Point", (0, -0.1375, 0.0), note="magnet face centre on the safe door: the face is the base's z = 0 "
            "plane, normal Unity -y (Blender -z), the feed axis")
    t.checks.update(base=(0.070, y1 - y0), stroke=0.135, bit=DIN338[0.008])
    t.front = Vector((0.5, 1, 0))
    t.bit_tip_rest = 0.1275 - DIN338[0.008][0]
    feed_knob = Vector((0.046, -0.111, 0.300)) + grip

    def wear(part, p, n, conv):
        r = g = b = 0.0
        if part == "Base":
            if p.z < 0.0002 and n.z < -0.9:
                r = 0.75                                           # ground pole faces: scratches
            elif p.x > 0.0352 and -0.141 < p.y < -0.094 and 0.019 < p.z < 0.035:
                r = 0.1 * conv                                     # the rating plate: its lettering stays clean
            else:
                r = conv * 0.95                                    # paint chipped off the arrises
            if n.z > 0.7 and p.z > 0.055:
                b = 0.65 * C.zone(p, (0, -0.111, 0.058), 0.050, 1.2)   # dust and chips round the column foot
        elif part == "Carriage":
            if abs(p.y + 0.040) < 0.012 and 0.20 < p.z < 0.39:
                b = 0.5                                            # swarf dust on the slide
            r = 0.3 * conv
            g = 0.4 * C.zone(p, (0, 0, 0.360), 0.03, 1.0)
        elif part == "Battery":
            r = 0.65 * conv + 0.15
        elif part == "Feed_Handles":
            g = 0.8 if n.length > 0 else 0.0
            r = 0.25 * conv
        elif part == "Column":
            g = 0.8 * C.zone(p, (0, -0.111, 0.444), 0.03, 0.8)
            r = 0.35 * conv
            b = 0.35 * max(0.0, n.z) * (1.0 if p.z < 0.1 else 0.0)
        elif part == "Chuck":
            r = 0.45 * conv
        elif part == "Magnet_Lever":
            g = 0.5
            r = 0.4 * conv
        return (r, g, b)

    t.wear = wear
    t.lods = True
    return t


def drill_bits():
    ref = [dict(what="bit 6 / 10 / 13 mm overall length", ref_m=(0.093, 0.133, 0.151), source="DIN 338 jobber series "
                "(6.0: 93/57, 10.0: 133/87, 13.0: 151/101)", key="bits")]
    t = Tool("SM_Tool_Drill_Bits_A", "Bits", "Drill bit case: carbide-tipped twist drills 6, 10 and 13 mm (the 8 mm is "
             "in the drill's chuck), each size etched on its shank; moulded case with hinge barrels, a snap catch, clip "
             "cradles and a moulded size at each", ref)
    case = t.part("Case_Base", note="moulded polypropylene base: tray, cradle insert with clips and moulded sizes, "
                                    "hinge knuckles, catch keeper")
    W, D, H = 0.172, 0.058, 0.014
    import tools_a
    tools_a.tray(case, S.rounded_rect(W, D, 0.006, seg=3), 0.0, H, 0.0025, True, PD, PD, 0.0042)
    case.box((-0.082, -0.026, 0.0040), (0.082, 0.026, 0.0080), PM, bevel=0.0008)        # cradle insert
    sizes = [0.006, 0.008, 0.010, 0.013]
    ys = [-0.019, -0.007, 0.006, 0.020]
    for d, y in zip(sizes, ys):
        zc = 0.0080 + d * 0.5
        # shank clip: a C of moulded plastic round the shank (open on top), and a V rest under the flutes
        rc = d / 2 + 0.0008
        arc = [(-0.068, y + rc * math.cos(math.radians(a)), zc + rc * math.sin(math.radians(a))) for a in range(130, 411, 35)]
        S.sweep(case, arc, S.rect(0.0012, 0.008), PM, up=(1, 0, 0))
        case.box((-0.0715, y - d / 2 - 0.0016, 0.0078), (-0.0645, y + d / 2 + 0.0016, zc), PM, bevel=0.0004)
        xr = -0.077 + DIN338[d][0] - DIN338[d][1] * 0.45
        for sgn in (-1, 1):
            case.box((xr - 0.003, y + sgn * (d * 0.36) - 0.0012, 0.0078), (xr + 0.003, y + sgn * (d * 0.36) + 0.0012,
                     zc - d * 0.12), PM)
        S.text(case, str(int(round(d * 1000))), 0.0042, PW, depth=0.0002, resolution=3,
               at=Matrix.Translation((-0.0790, y, 0.0080)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    # snap catch keeper on the front wall, hinge knuckles on the back wall
    case.box((-0.012, -D / 2 - 0.0022, 0.0085), (0.012, -D / 2 + 0.0005, 0.0115), PD, bevel=0.0006)
    for x in (-0.050, -0.010, 0.030):
        S.lathe(case, S.chamfered_cyl(0.0030, -0.0095, 0.0095, 0.0005), PD, segs=10,
                at=S.axis_frame((x, D / 2, H), (x + 1.0, D / 2, H)))
    for i, (d, y) in enumerate(zip(sizes, ys)):
        if d == 0.008:
            continue
        b = t.part(f"Bit_{int(round(d * 1000))}", parent=case, loc=(-0.077, y, 0.0080 + d * 0.5),
                   note=f"{int(round(d * 1000))} mm carbide-tipped twist drill, DIN 338, size etched on the shank",
                   motion=dict(kind="free", note="fitted in the chuck"))
        b.push(Matrix.Rotation(math.radians(-90), 4, "Y"))
        bit(b, d, Matrix.Identity(4), etch=f"{d * 1000:.1f}")
        b.pop()
    lid = t.part("Case_Lid", parent=case, loc=(0, D / 2, H),
                 motion=dict(kind="rotate", axis=(-1, 0, 0), travel_deg=[0, 180], note="0 closed (as exported), 180 "
                             "open flat; the review views show it at 110"))
    lid.tool_frame()
    tools_a.tray(lid, S.rounded_rect(W, D, 0.006, seg=3), H, H + 0.012, 0.0025, False, PD, PD, H + 0.012 - 0.0042)
    # label panel (round 3: the lettering of round 1 is back, printed on the label as glyph faces; no maker)
    S.label(lid, "CARBIDE TIPPED 6-13", 0.0085, PM, PW, 0.124, 0.040, 0.0003, resolution=LABEL_RES, width=0.104,
            at=Matrix.Translation((0, 0, H + 0.012)))
    for x0, x1 in ((-0.080, -0.064), (0.064, 0.080)):
        for yy in (-0.016, -0.006, 0.004, 0.014):                                            # grip ribs at the ends
            lid.box((x0, yy - 0.0012, H + 0.012), (x1, yy + 0.0012, H + 0.0128), PD)
    for x in (-0.030, 0.010, 0.050):                                                         # lid knuckles
        S.lathe(lid, S.chamfered_cyl(0.0030, -0.0095, 0.0095, 0.0005), PD, segs=10,
                at=S.axis_frame((x, D / 2, H), (x + 1.0, D / 2, H)))
    # snap catch: a flexible tongue down the front with a hooked lip over the keeper
    lid.box((-0.010, -D / 2 - 0.0016, H - 0.0062), (0.010, -D / 2 + 0.0002, H + 0.010), PD, bevel=0.0005)
    lid.box((-0.010, -D / 2 - 0.0016, H - 0.0062), (0.010, -D / 2 + 0.0010, H - 0.0045), PD, bevel=0.0004)
    lid.box((-0.007, -D / 2 - 0.0026, H + 0.002), (0.007, -D / 2 - 0.0014, H + 0.008), PD, bevel=0.0005)   # thumb tab
    lid.pop()
    t.empty("Grip_R", (0.0, 0.0, 0.006), note="case in the hand")
    t.empty("Use_Point", (0.0, 0.0, H), note="cradles")
    t.checks["bits"] = tuple(DIN338[d][0] for d in (0.006, 0.010, 0.013))
    t.front = Vector((0.0, -1, 0.0))

    def wear(part, p, n, conv):
        if part.startswith("Case"):
            r = 0.6 * conv
            if part == "Case_Lid" and n.z > 0.8 and p.z > H + 0.0115:
                r = max(r, 0.45 * C.hash01((round(p.x * 40), round(p.y * 40), 2.0)) ** 2)     # scuffs on the lid top
            return (r, 0.3 * C.zone(p, (0, -D / 2, H), 0.02, 1.0), 0.0)
        return (0.3 * conv, 0.2, 0.0)

    t.wear = wear
    return t


def glass_cutter():
    ref = [
        dict(what="cutting diameter range", ref_m=(0.065, 0.300), source="Silverline 101228 circle cutter data: 65 to "
             "300 mm, glass 2 to 8 mm, six-wheel carbide turret, graduated steel rod, 0.11 kg; no brand on the model",
             key="range"),
        dict(what="hole cut here (for a hand to the window handle)", ref_m=0.180, source="decision: 180 mm, inside the "
             "range", key="hole"),
        dict(what="suction cup diameter, rod length", ref_m=None, source="estimate 60 mm cup, 220 mm rod: not on the "
             "data sheet", key="cup", estimate=True),
    ]
    t = Tool("SM_Tool_GlassCutter_A", "Cutter", "Glass cutter: compass circle cutter: 60 mm suction cup with a cam "
             "lever that sets the vacuum (the cup holds and lifts the disc), pivot boss, graduated rod engraved every "
             "5 mm with radius figures every 50, a head with a six-wheel indexing turret and a rubber mushroom push knob; "
             "the cut disc stays on the cup. GDD 8: 1 slot, glazing 8 s, 2 m noise, leaves a hole (code: glazing locks; "
             "L1 the basement window)", ref)
    cup = t.part("Cup", note="60 mm rubber suction cup with its aluminium boss and pivot pin")
    S.lathe(cup, [(0.0, 0.0040), (0.0270, 0.0006), (0.0295, 0.0), (0.0305, 0.0006), (0.0300, 0.0018), (0.0240, 0.0055),
                  (0.0140, 0.0105), (0.0115, 0.0120), (0.0, 0.0122)], RS, segs=32)    # round 3: smooth rubber, own slot
    S.lathe(cup, [(0.0, 0.0115), (0.0110, 0.0115), (0.0110, 0.0240), (0.0100, 0.0255), (0.0, 0.0255)], AB, segs=24)
    S.lathe(cup, [(0.0, 0.0250), (0.0030, 0.0250), (0.0030, 0.0285), (0.0025, 0.0290), (0.0, 0.0290)], TS, segs=12)
    for sx in (-1, 1):                                  # lever pin lugs on the boss
        cup.box((sx * 0.0068 - 0.0012, -0.0150, 0.0180), (sx * 0.0068 + 0.0012, -0.0085, 0.0240), AB, bevel=0.0004)
    lever = t.part("Cup_Lever", parent=cup, loc=(0.0, -0.0118, 0.0222),
                   motion=dict(kind="rotate", axis=(1, 0, 0), travel_deg=[0, 95],
                               note="vacuum cam: 0 flat along the boss = cup holding (as exported), 95 up = released"))
    lever.tool_frame()
    S.lathe(lever, S.chamfered_cyl(0.0030, -0.0055, 0.0055, 0.0005), TS, segs=12,
            at=S.axis_frame((-0.0055, -0.0118, 0.0222), (0.0055, -0.0118, 0.0222)))      # cam on its pin
    lp = [(0.0, -0.0118, 0.0222), (0.0, -0.0040, 0.0262), (0.0, 0.0080, 0.0272), (0.0, 0.0260, 0.0262)]
    S.sweep(lever, lp, S.rounded_rect(0.0090, 0.0030, 0.0012, seg=1), AB, up=(0, 0, 1))
    lever.box((-0.0055, 0.0200, 0.0244), (0.0055, 0.0300, 0.0285), RG, bevel=0.0010)    # thumb pad
    lever.pop()
    arm = t.part("Arm", loc=(0, 0, 0.0),
                 motion=dict(kind="rotate", axis=(0, 0, 1), travel_deg=[0, 360], note="the arm swings round the pin; one "
                             "full turn scores the circle"))
    zr = 0.0330                                        # rod axis height
    S.lathe(arm, [(0.0, 0.0262), (0.0085, 0.0262), (0.0090, 0.0268), (0.0090, 0.0392), (0.0085, 0.0398), (0.0, 0.0398)],
            AB, segs=24)
    arm.box((-0.0055, 0.0040, zr - 0.0055), (0.0055, 0.0160, zr + 0.0055), AB, bevel=0.0010)
    S.knurl(arm, 0.0050, 0.0, 0.0070, AB, cells=14, depth=0.0004, at=S.frame((0, 0.0100, zr + 0.0055), (1, 0, 0), (0, 1, 0)))
    S.lathe(arm, S.chamfered_cyl(0.0052, 0.0070, 0.0085, 0.0006), AB, segs=16,
            at=S.frame((0, 0.0100, zr + 0.0055), (1, 0, 0), (0, 1, 0)))

    # graduated rod: 6 mm steel with a flat on top; marks engraved every 5 mm of cutting radius (long every 10, longer
    # every 50) and the radius figures 50, 100, 150 (mm)
    def rod(m):
        sec = []
        for k in range(16):
            a = 2 * math.pi * k / 16 + math.pi / 16
            sec.append((0.0030 * math.cos(a), min(0.0026, 0.0030 * math.sin(a))))
        S.sweep(m, [(0.0, -0.010, zr), (0.0, 0.210, zr)], sec, TS, up=(0, 0, 1))

    flat_z = zr + 0.0026

    def marks(m):
        for r5 in range(7, 31):
            y = r5 * 0.005
            ln = 0.0028 if r5 % 10 == 0 else (0.0016 if r5 % 2 == 0 else 0.0008)
            m.box((-0.0015, y - 0.00016, flat_z - 0.00025), (-0.0015 + ln, y + 0.00016, flat_z + 0.001), PD)
        for r in (50, 100, 150):
            S.text(m, str(r), 0.0020, PD, depth=0.0012, resolution=4,
                   at=S.frame((0.0004, r / 1000.0 + 0.0025, flat_z - 0.0002), (0, 1, 0), (-1, 0, 0)))

    S.boolean(arm, rod, marks, weld=1.5e-4)
    head = t.part("Head", parent=arm, loc=(0, 0.090, 0),
                  motion=dict(kind="translate", axis=(0, 1, 0), travel_m=[0.0325, 0.150],
                              note="cutting radius set on the rod scale and clamped (exported at 90 mm: a 180 mm hole)"))
    head.box((-0.0080, -0.0090, zr - 0.0070), (0.0080, 0.0090, zr + 0.0070), AB, bevel=0.0012)
    S.knurl(head, 0.0050, 0.0, 0.0070, AB, cells=14, depth=0.0004, at=S.frame((0.0080, 0.0, zr), (0, 0, 1), (0, -1, 0)))
    S.lathe(head, S.chamfered_cyl(0.0052, 0.0070, 0.0085, 0.0006), AB, segs=16,
            at=S.frame((0.0080, 0.0, zr), (0, 0, 1), (0, -1, 0)))
    head.box((-0.0040, -0.0040, 0.0040), (0.0040, -0.0018, zr - 0.0070), AB, bevel=0.0006)     # turret fork, cheeks
    head.box((-0.0040, 0.0018, 0.0040), (0.0040, 0.0040, zr - 0.0070), AB, bevel=0.0006)
    S.lathe(head, S.chamfered_cyl(0.0012, -0.0044, 0.0044, 0.0002), TS, segs=10,
            at=S.axis_frame((0.0, -0.0044, 0.0099), (0.0, 1.0, 0.0099)) @ Matrix.Translation((0, 0, 0.0044)))   # turret axle
    # stem and the rubber mushroom push knob (25 mm)
    S.lathe(head, [(0.0, zr + 0.0070), (0.0040, zr + 0.0070), (0.0040, 0.0560), (0.0, 0.0560)], TS, segs=12)
    # round 3: 28 segments round and 12 rings on the profile (it showed its facets at 24 by 7); still 25 mm across
    S.lathe(head, [(0.0, 0.0540), (0.0050, 0.0540), (0.0066, 0.0546), (0.0086, 0.0560), (0.0104, 0.0578),
                   (0.0117, 0.0598), (0.0124, 0.0620), (0.0125, 0.0640), (0.0120, 0.0662), (0.0108, 0.0682),
                   (0.0088, 0.0700), (0.0060, 0.0714), (0.0030, 0.0721), (0.0, 0.0722)], RG, segs=28)
    turret = t.part("Turret", parent=head, loc=(0, 0.0, 0.0099),
                    motion=dict(kind="rotate", axis=(0, 1, 0), travel_deg=[0, 60, 120, 180, 240, 300],
                                note="index a fresh wheel down in 60 degree steps; the working wheel is the lowest"))
    turret.tool_frame()
    tc = Vector((0.0, 0.090, 0.0099))
    for dy in (-0.00115, 0.00115):                      # two 18 mm cheek discs with the wheels between them
        y0_ = tc.y + dy - 0.00045
        S.lathe(turret, S.chamfered_cyl(0.0081, 0.0, 0.0009, 0.0002), AB, segs=24,
                at=S.axis_frame((tc.x, y0_, tc.z), (tc.x, y0_ + 1.0, tc.z)))
    S.lathe(turret, S.chamfered_cyl(0.0045, 0.0, 0.0024, 0.0001), AB, segs=16,
            at=S.axis_frame((tc.x, tc.y - 0.0012, tc.z), (tc.x, tc.y + 1.0, tc.z)))
    for i in range(6):
        a = math.radians(-90 + 60 * i)
        c = tc + Vector((0.0074 * math.cos(a), 0.0, 0.0074 * math.sin(a)))
        # 5 mm carbide wheel with a V edge, on its axle pin (domed heads on both cheeks)
        S.lathe(turret, [(0.0, -0.0005), (0.0019, -0.0005), (0.0025, 0.0), (0.0019, 0.0005), (0.0, 0.0005)], TS, segs=16,
                at=S.axis_frame(tuple(c), tuple(c + Vector((0, 1, 0)))))
        S.lathe(turret, [(0.0, -0.0019), (0.00045, -0.0019), (0.00045, 0.0019), (0.0, 0.0019)], TSD, segs=6,
                at=S.axis_frame(tuple(c), tuple(c + Vector((0, 1, 0)))))
        for sgn in (-1, 1):
            S.lathe(turret, [(0.0, 0.0), (0.0007, 0.0), (0.0005, 0.0003), (0.0, 0.0004)], TS, segs=8,
                    at=S.axis_frame(tuple(c + Vector((0, sgn * 0.0016, 0))), tuple(c + Vector((0, sgn * 2.0, 0)))))
    turret.pop()
    disc = t.part("Disc", loc=(0, 0, 0), hidden=True,
                  motion=dict(kind="visibility", note="hidden until the cut completes; then it lifts out on the cup "
                              "(the cup and disc move together, the pane gets the hole)"))
    S.grid_disc(disc, 0.0898, -0.0040, 0.0, GL, segs=64, rings=3)
    t.empty("Grip_R", (0, 0.090, 0.068), parent=head, note="right hand on the mushroom knob: press down and swing the arm")
    t.empty("Grip_L", (0, 0, 0.022), note="left hand holds the cup boss on the glass, thumb on the cam lever")
    t.empty("Use_Point", (0, 0.090, 0.0), parent=head, note="the lowest turret wheel on the glass")
    t.empty("Pivot", (0, 0, 0.0), note="cup centre on the glass: the circle's centre")
    t.checks.update(hole=0.180, range=(0.065, 0.300))
    t.front = Vector((1, -0.6, 0))

    def wear(part, p, n, conv):
        if part == "Head":
            return (0.3 * conv, 0.7 if p.z > 0.05 else 0.0, 0.0)
        if part == "Cup":            # round 3: the cup carries a fifth of the dust it had and fewer scuffs
            return (0.15 * conv, 0.5 * C.zone(p, (0, 0.02, 0.026), 0.012, 1.0), 0.03)
        if part == "Cup_Lever":
            return (0.35 * conv, 0.5 * C.zone(p, (0, 0.02, 0.026), 0.012, 1.0), 0.15)
        if part == "Arm":
            return (0.3 * conv, 0.3, 0.0)
        return (0.25 * conv, 0.0, 0.0)

    t.wear = wear
    return t
