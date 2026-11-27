"""Batch04: the fuse box (distribution board) and the CCTV camera on its auto-pan scanner.

Reference figures:
- Fuse box: sheet-steel wall box IP66, 800 x 600 x 150 mm (H x W x D), RAL 7035, one door with a 3 mm double-bar
  lock (Schneider Spacial S3D(M) class, NSYS3DM8615T and the RS 800 x 600 x 150 mm steel wall box listings, read
  27-11-2026). It fits JewellerBuilder's 'Fuse Box' box exactly. Modular devices on 35 mm DIN rails: 17.5 mm per
  module, 85 to 90 mm high, a 45 mm front nose (EN 60715 / EN 60898 modular format).
- Camera: indoor box-camera housing in cast aluminium, 279 mm long (Bosch LTC 9405/00 class, 'internal', read
  27-11-2026; its 140 x 162 mm section includes the mount: the housing section here is 120 x 105 mm, an estimate),
  on an indoor auto-pan scanner (100 mm diameter, estimate) hung on a 32 mm drop tube from a 120 mm ceiling flange.
"""

import math

from mathutils import Matrix, Vector

from common import (greek, face_frame, label_block, AB, AC, E_RED, GL, GV, MM, PAPER, PD, PEG, PG, PR, PW, PWA, RG, S, SB, SS, SY, label, prism_x, prism_y,
                    prism_z, screw, smooth_path, tube_path, wear_profile)
from alarm import ref

Rig = RG.Rig


def ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return list(pts) if a > 0 else list(reversed(pts))


# ---------------------------------------------------------------- fuse box

SOFFIT_ABOVE_TOP = 0.50        # Unity: box top at -0.70, basement soffit (ground slab underside) at -0.20


def _mcb(p, xa, xb, z, dev_front, slot, toggle=True, patch=True, tw=0.008, on=True):
    """A modular device's front as it shows through the shroud: a nose with 45 mm shoulders and a raised centre 22 mm
    high standing 4 mm proud, a lever toggle (tw wide) standing 9 mm proud of the centre (up = on), a rating patch.
    w_mods > 1: a multi-pole device, one wide toggle."""
    y0, y1, y2 = 0.080, dev_front, dev_front + 0.004
    side = [(y0, -0.0225), (y1, -0.0225), (y2, -0.011), (y2, 0.011), (y1, 0.0225), (y0, 0.0225)]
    at = S.frame((xa, 0.0, z), (0, 1, 0), (0, 0, 1))
    S.plate(p, side, 0.0, xb - xa, slot, at=at)
    cx = (xa + xb) / 2
    if toggle:
        f = Matrix.Translation((cx, y2, z + 0.001)) @ Matrix.Rotation(math.radians(28 if on else -28), 4, "X")
        p.push(f)
        p.box((-tw / 2, 0.0, -0.003), (tw / 2, 0.009, 0.003), PD)
        p.pop()
    if patch:                         # rating patch on the raised centre under the toggle
        hw = min(0.0055, (xb - xa) / 2 - 0.0015)
        p.box((cx - hw, y2, z - 0.0100), (cx + hw, y2 + 0.0003, z - 0.0055), PAPER, core=False)


def fuse_box():
    W, H, D = 0.600, 0.800, 0.150
    BW, BH = 0.596, 0.796          # body inside the door's returns
    DOOR_IN = 0.128                 # body front edge; the door returns cover it to 0.150
    TOP = SOFFIT_ABOVE_TOP + 0.010  # trunking and cable run 10 mm into the slab
    r = Rig("SM_Sec_FuseBox_A", "FuseBox", kind="hero",
            role="The building's distribution board in a RAL 7035 steel wall box: door hinged right with a swing handle "
                 "on its quarter-turn lock and the electrical hazard sign; inside the galvanised mounting plate, four "
                 "DIN rows behind a shroud: a red-on-yellow rotary main switch top left under its MAIN SWITCH label, "
                 "two RCDs, SPD, MCBs with lever toggles, blanks; the circuit chart filling the door pocket; a 100 x 50 "
                 "trunking and the armoured supply on saddles up to the slab",
            reference=[ref("box H x W x D", [0.800, 0.600, 0.150], "Spacial S3D class 800 x 600 x 150 mm", "box"),
                       ref("module width", 0.0175, "EN 60898 modular device: 17.5 mm", "module"),
                       ref("trunking W x D", [0.100, 0.050], "PVC trunking 100 x 50 mm (common size)", "trunking"),
                       ref("switch plate", 0.090, "rotary isolator front plate, about 90 x 90 mm (review round 1)",
                           "plate")])
    r.builder = "JewellerBuilder.BuildProps: 'Fuse Box' (9.75, -1.5, 11.0)-(9.9, -0.7, 11.6), 0.15 x 0.8 x 0.6 (FuseBox)"
    r.footprint = ((-W / 2, 0.0, -H / 2), (W / 2, D, H / 2))
    body = r.part("Body", note="Wall box, mounting plate, rails and devices, shroud, trunking and supply cable")
    p = body
    p.model_frame()
    t = 0.0012
    p.box((-BW / 2, 0.0, -BH / 2), (BW / 2, 0.0015, BH / 2), PEG)
    for (x0, z0, x1, z1) in ((-BW / 2, BH / 2 - t, BW / 2, BH / 2), (-BW / 2, -BH / 2, BW / 2, -BH / 2 + t),
                             (-BW / 2, -BH / 2 + t, -BW / 2 + t, BH / 2 - t), (BW / 2 - t, -BH / 2 + t, BW / 2, BH / 2 - t)):
        p.box((x0, 0.0015, z0), (x1, DOOR_IN, z1), PEG, bevel=0.0005)
    for (x0, z0, x1, z1) in ((-BW / 2, BH / 2 - 0.018, BW / 2, BH / 2 - t), (-BW / 2, -BH / 2 + t, BW / 2, -BH / 2 + 0.018),
                             (-BW / 2 + t, -BH / 2 + 0.018, -BW / 2 + 0.018, BH / 2 - 0.018),
                             (BW / 2 - 0.018, -BH / 2 + 0.018, BW / 2 - t, BH / 2 - 0.018)):
        p.box((x0, DOOR_IN - 0.0015, z0), (x1, DOOR_IN, z1), PEG)
    p.box((-0.270, 0.012, -0.370), (0.270, 0.0145, 0.370), GV)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.cyl((sx * 0.255, 0.0015, sz * 0.355), (sx * 0.255, 0.012, sz * 0.355), 0.005, GV, segs=6)
    rows = [0.18, 0.03, -0.12, -0.27]
    rail_y0, rail_y1 = 0.0145, 0.0220
    dev_front = 0.104
    shroud_y = 0.093
    x_left = 0.2625
    M = 0.0175
    PLATE = 0.090
    mx, mz = x_left - PLATE / 2, rows[0]         # rotary main switch: top left as seen from the front (+x)
    layout = [
        [("gap", 0.0925 / 0.0175), ("rcd", 4), ("rcd", 4), ("spd", 2)] + [("mcb", 1)] * 10 + [("blank", 2), ("blank", 2)],
        [("mcb", 1)] * 12 + [("blank", 1)] + [("mcb", 1)] * 12 + [("blank", 4), ("blank", 1)],
        [("mcb", 1)] * 11 + [("mcb3", 3)] * 3 + [("contactor", 2), ("timer", 2), ("blank", 4), ("blank", 2)],
        [("mcb", 1)] * 10 + [("blank", 1)] + [("mcb3", 3)] * 2 + [("mcb", 1)] * 6 + [("mcb3", 3)] + [("blank", 4),
                                                                                              ("blank", 3)],
    ]
    circuits = [["RCD 1", "RCD 2", "SPD", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"],
                ["SHOP L", "WIND L", "SEC L", "SOCK S", "SOCK S", "TILL", "OFFICE", "WSHOP", "WSHOP", "KITCH",
                 "BOH L", "STAIR L", "BSMT L", "BSMT S", "ALARM", "CCTV", "EXIT", "SIGN", "BOILER", "PUMP"],
                ["VENT", "WATER", "AC", "AC", "SPARE", "SPARE"], []]
    off = {(1, 3), (2, 17), (3, 6)}        # a few toggles down: spare ways
    printed = []
    win = 0.0235
    n_dev = 0
    for row, (z, devs) in enumerate(zip(rows, layout)):
        p.box((-0.265, rail_y0, z - 0.0175), (0.265, rail_y1, z + 0.0175), GV)
        p.box((-0.2625, shroud_y + 0.0012, z - 0.0375), (0.2625, shroud_y + 0.0015, z - 0.0305), PAPER, core=False)
        x = x_left
        lab = iter(circuits[row])
        k = 0
        for kind, mods in devs:
            w = mods * M
            if x - w < -x_left - 1e-6:
                break
            xa, xb = x - w + 0.0003, x - 0.0003
            cx = (xa + xb) / 2
            if kind == "gap":
                x -= w
                continue
            if kind == "blank":
                p.box((xa, shroud_y - 0.001, z - win), (xb, shroud_y + 0.003, z + win), PWA)
                x -= w
                continue
            n_dev += 1
            if kind == "mcb":
                _mcb(p, xa, xb, z, dev_front, PW, on=(row, k) not in off)
            elif kind == "mcb3":
                _mcb(p, xa, xb, z, dev_front, PW, tw=0.046, on=(row, k) not in off)
            elif kind in ("rcd", "contactor", "timer"):
                _mcb(p, xa, xb, z, dev_front, PW, tw=0.014 if kind == "rcd" else 0.008, patch=False)
                if kind == "rcd":
                    p.box((cx - 0.026, dev_front + 0.004, z - 0.008), (cx - 0.016, dev_front + 0.0065, z - 0.002), SY,
                          bevel=0.0006)
                    greek(p, face_frame((cx + 0.012, dev_front + 0.004, z - 0.005), (0, 1, 0)), -0.008, 0.008, 0.0,
                          0.0028)
                if kind == "timer":
                    p.cyl((cx, dev_front + 0.004, z - 0.005), (cx, dev_front + 0.0055, z - 0.005), 0.012, PD, segs=16,
                          core=False)
            elif kind == "spd":
                _mcb(p, xa, xb, z, dev_front, PWA, toggle=False, patch=False)
                p.box((cx - 0.006, dev_front + 0.004, z - 0.006), (cx + 0.006, dev_front + 0.0046, z + 0.004), PG,
                      core=False)
            text = next(lab, "")
            if text:          # the circuit names under the row: texture content on the label strip (printed_text)
                printed.append(f"row {row + 1} label strip: {text}")
            k += 1
            x -= w
        if x > -x_left + 0.001:
            p.box((-x_left + 0.0003, shroud_y - 0.001, z - win), (x - 0.0003, shroud_y + 0.003, z + win), PWA)
    # shroud: strips between the row windows, a dark rail cover band along each window's edges (the rails read)
    edges = [0.33]
    for z in rows:
        edges += [z + win, z - win]
    edges.append(-0.37)
    for z1, z0 in zip(edges[0::2], edges[1::2]):
        p.box((-0.268, shroud_y, z0), (0.268, shroud_y + 0.0012, z1), PEG)
    for z in rows:
        for zz in (z + win, z - win - 0.004):
            p.box((-0.262, shroud_y + 0.0012, zz), (0.262, shroud_y + 0.0016, zz + 0.004), PD, core=False)
        for xs in ((0.2625, 0.268), (-0.268, -0.2625)):
            p.box((xs[0], shroud_y, z - win), (xs[1], shroud_y + 0.0012, z + win), PEG)
    for x in (-0.255, 0.255):
        for z in (0.31, -0.35):
            screw(p, (x, shroud_y + 0.0012, z), (0, 1, 0), r=0.004, h=0.0018, slot=PEG, recess=None, segs=6)
    for x in (-0.262, 0.262):
        for z in (0.31, -0.35):
            p.cyl((x, 0.0145, z), (x, shroud_y, z), 0.004, GV, segs=6)
    # main switch plate (yellow, 90 x 90) on the shroud, I and O engraved 8 mm, MAIN SWITCH label above
    py0 = shroud_y + 0.0012
    p.box((mx - PLATE / 2, py0, mz - PLATE / 2), (mx + PLATE / 2, py0 + 0.003, mz + PLATE / 2), SY, bevel=0.001)
    label(p, [("I", 0.008)], (mx + 0.027, py0 + 0.003, mz + 0.030), (0, 1, 0), 0.010, slot=SY, ink=PD, resolution=2)
    label(p, [("O", 0.008)], (mx - 0.029, py0 + 0.003, mz + 0.030), (0, 1, 0), 0.012, slot=SY, ink=PD, resolution=2)
    label(p, [("MAIN SWITCH", 0.012)], (x_left - 0.060, py0, mz + PLATE / 2 + 0.016), (0, 1, 0), 0.118, slot=PAPER, ink=PD,
          resolution=2)
    printed += ["MAIN SWITCH (12 mm, glyphs)", "I / O on the switch plate (8 mm, glyphs)"]
    # trunking 100 x 50 to the slab, its lid seam; cables inside down to the top row
    tx = 0.07
    p.box((tx - 0.050, 0.0, BH / 2), (tx + 0.050, 0.046, H / 2 + TOP), PWA, core=False)
    p.box((tx - 0.051, 0.046, BH / 2), (tx + 0.051, 0.050, H / 2 + TOP), PWA, bevel=0.0008, core=False)
    for z in (H / 2 + 0.16, H / 2 + 0.36):     # lid coupler joints
        p.box((tx - 0.0515, 0.0, z), (tx + 0.0515, 0.0505, z + 0.004), PWA, core=False)
    for x, xe in ((tx + 0.03, 0.10),):
        tube_path(p, smooth_path([(x, 0.03, BH / 2), (x, 0.06, 0.32), (xe, 0.05, 0.26), (xe, 0.04, rows[0] + 0.03)], n=3),
                  0.005, PD if x > tx else PWA, segs=5)
    # incoming supply: 25 mm armoured cable on saddles into a gland plate on the box top
    cx_ = -0.17
    p.box((cx_ - 0.06, 0.0, BH / 2), (cx_ + 0.06, 0.06, H / 2 + 0.003), GV, bevel=0.0008, core=False)
    p.cyl((cx_, 0.0165, H / 2 + 0.003), (cx_, 0.0165, H / 2 + 0.028), 0.016, GV, segs=6, core=False)
    tube_path(p, [(cx_, 0.0165, H / 2 + 0.028), (cx_, 0.0165, H / 2 + TOP)], 0.0125, PD, segs=10)
    for z in (H / 2 + 0.12, H / 2 + 0.38):
        p.box((cx_ - 0.022, 0.0, z - 0.008), (cx_ + 0.022, 0.0305, z + 0.008), GV, bevel=0.001, core=False)
    p.pop()

    # rotary main switch handle (moves): red, 70 x 22, on a hub; vertical = I (on), horizontal = O (off)
    hy = py0 + 0.003
    sw = r.part("Main_Switch", parent=body, loc=(mx, hy, mz),
                motion=dict(kind="rotate", axis=(0, 1, 0), min_deg=-90.0, max_deg=0.0,
                            note="Rest (0) = I, power on, handle vertical; -90 = O, power cut, handle horizontal "
                                 "(a quarter turn about the plate's normal). The game does not drive it yet: see "
                                 "tickets (FuseBox.Interact)"),
                note="Rotary isolator handle, 4-pole, red on the yellow plate")
    q = sw
    q.model_frame()
    q.cyl((mx, hy, mz), (mx, hy + 0.010, mz), 0.019, PR, segs=20)
    q.box((mx - 0.011, hy + 0.006, mz - 0.035), (mx + 0.011, hy + 0.024, mz + 0.035), PR, bevel=0.004, seg=2)
    q.box((mx - 0.0015, hy + 0.0238, mz + 0.012), (mx + 0.0015, hy + 0.0246, mz + 0.031), PW, core=False)  # pointer
    q.pop()

    # door (hinged on the viewer's right, -x)
    hx, hy_ = -W / 2, 0.139
    door = r.part("Door", parent=body, loc=(hx, hy_, 0.0),
                  motion=dict(kind="rotate", axis=(0, 0, 1), min_deg=0.0, max_deg=110.0,
                              note="Hinged on the right as seen from the front, opens away from the alarm panel; 0 to "
                                   "110 degrees. The game does not drive it yet: see tickets (FuseBox.Interact)"),
                  note="Door: front sheet (a grid, so the wear mask can sit round the handle), returns, gasket, lock "
                       "with swing handle, hazard sign, label, pocket with the circuit chart")
    d = door
    d.model_frame()
    xs_ = [W / 2 - i * (W / 6) for i in range(7)]
    zs_ = [-H / 2 + i * (H / 8) for i in range(9)]
    grid = [[(x, D, z) for x in xs_] for z in zs_]
    S.shell(d, grid, 0.0015, PEG)
    for (x0, z0, x1, z1) in ((-W / 2, H / 2 - 0.0015, W / 2, H / 2), (-W / 2, -H / 2, W / 2, -H / 2 + 0.0015),
                             (-W / 2, -H / 2 + 0.0015, -W / 2 + 0.0015, H / 2 - 0.0015),
                             (W / 2 - 0.0015, -H / 2 + 0.0015, W / 2, H / 2 - 0.0015)):
        d.box((x0, DOOR_IN + 0.002, z0), (x1, 0.1485, z1), PEG)
    for (x0, z0, x1, z1) in ((-0.290, 0.380, 0.290, 0.390), (-0.290, -0.390, 0.290, -0.380),
                             (-0.290, -0.380, -0.280, 0.380), (0.280, -0.380, 0.290, 0.380)):
        d.box((x0, DOOR_IN + 0.0005, z0), (x1, 0.1485, z1), PD)
    for z in (0.30, -0.30):
        d.cyl((hx - 0.004, hy_, z - 0.03), (hx - 0.004, hy_, z + 0.03), 0.005, PEG, segs=8, core=False)
    # lock with a swing handle: 20 mm escutcheon, hub, a 90 mm lever hanging down, chromed zinc
    lx = 0.245
    d.cyl((lx, D, 0.0), (lx, D + 0.003, 0.0), 0.010, SS, segs=12, core=False)
    d.cyl((lx, D + 0.003, 0.0), (lx, D + 0.014, 0.0), 0.0065, SS, segs=12, core=False)
    d.box((lx - 0.008, D + 0.008, -0.082), (lx + 0.008, D + 0.016, 0.009), SS, bevel=0.003, seg=2, core=False)
    d.box((lx - 0.0012, D + 0.0159, -0.074), (lx + 0.0012, D + 0.0164, -0.050), PD, core=False)   # finger groove
    # hazard sign (ISO 7010 W012)
    prism_y(d, [(-0.052, -0.045), (0.052, -0.045), (0.0, 0.045)], D, D + 0.0003, PD, cz=0.24, core=False)
    prism_y(d, [(-0.044, -0.040), (0.044, -0.040), (0.0, 0.036)], D + 0.0003, D + 0.0006, SY, cz=0.24, core=False)
    bolt = [(0.004, 0.024), (-0.010, -0.002), (-0.001, -0.002), (-0.006, -0.030), (0.010, 0.003), (0.001, 0.003),
            (0.006, 0.024)]
    prism_y(d, ccw(bolt), D + 0.0006, D + 0.0009, PD, cz=0.24, core=False)
    printed += label_block(d, (0.0, D, 0.155), (0, 1, 0), 0.16, heading="DISTRIBUTION BOARD", cap=0.007,
                           lines=["DANGER 400 V - ISOLATE BEFORE WORK"], line_cap=0.003)
    # document pocket (230 x 330) on the inside face, the circuit chart sheet (210 x 297) filling it
    d.box((-0.115, 0.1405, -0.285), (0.115, 0.1485, 0.045), PD, bevel=0.0012)
    cy = 0.1405
    chart_lines = ["1 SHOP LIGHTS  2 WINDOW LIGHTS  3 SECURITY LIGHT", "4 5 SOCKETS SHOP  6 TILL  7 OFFICE",
                   "8 9 WORKSHOP  10 KITCHEN  11 BOH LIGHTS", "12 STAIR LIGHTS  13 14 BASEMENT",
                   "17 EXIT SIGNS  18 SHOP SIGN", "19 BOILER  20 PUMP  RCD 1: 1-10  RCD 2: 11-20",
                   "TESTED: SEE CERTIFICATE"]
    d.box((-0.105, cy - 0.0003, -0.2785), (0.105, cy, 0.0185), PAPER, core=False)
    printed += label_block(d, (0.0, cy - 0.0003, -0.0025), (0, -1, 0), 0.19, heading="CIRCUIT CHART", cap=0.009,
                           lines=[], slot=PAPER)
    chart_f = face_frame((0.0, cy - 0.0003, 0.0), (0, -1, 0))
    for i, text in enumerate(chart_lines):
        v = -0.035 - i * 0.02 if i < 4 else -0.035 - (i + 2) * 0.02
        span = min(0.18, len(text) * 0.0035 * 0.62)
        greek(d, chart_f, -0.09, -0.09 + span, v, 0.0045, z=0.0)
        printed.append("chart: " + text)
    for i, text in enumerate(("15 ALARM PANEL", "16 CCTV")):
        label(d, [(text, 0.0065)], (-0.02, cy - 0.0003, -0.035 - (4 + i) * 0.02), (0, -1, 0), 0.15, slot=PAPER,
              ink=PD, resolution=2)
        printed.append(f"chart: {text} (6.5 mm, glyphs)")
    r.printed = printed
    d.pop()
    r.empty("Focus", (0.0, D, 0.0), parent=door, note="Door centre: intel focus and the interaction point")
    r.empty("Handle_Point", (lx, D + 0.016, -0.04), parent=door, note="Where a hand takes the door handle")
    r.empty("Switch_Point", (mx, hy + 0.024, mz), parent=body, note="Where a hand turns the main switch")

    handle = Vector((lx, D + 0.01, -0.03))
    sw_c = Vector((mx, hy + 0.01, mz))

    def wear(part, pp, n, conv, up):
        u = max(0.0, min(1.0, (up - 0.8) / 0.2))
        b = 0.9 * u * (0.8 + 0.2 * RG.hash01(pp * 37.0))
        g = 0.0
        if part == "Door":
            zh = RG.zone(pp, handle, 0.075, 0.8)
            r_ = 0.55 * (0.75 + 0.25 * conv)
            if pp.y > D + 0.0025 and zh > 0.99:             # the handle itself: polished by hands, no grime
                return (0.2, 1.0, 0.0)
            g = 0.85 * zh
            b = max(b, 0.85 * zh)                           # grime of hands round the handle
            r_ = max(r_, 0.75 * zh)                         # key and ring scuffs round the lock
            if pp.x > W / 2 - 0.05:                         # the opening edge
                r_ = max(r_, 0.95)
        elif part == "Main_Switch":
            g, r_ = 0.7, 0.15
        else:
            r_ = 0.35 * (0.75 + 0.25 * conv)
            if abs(pp.x) > BW / 2 - 0.03 and abs(pp.z) > BH / 2 - 0.03:   # box corners
                r_ = 0.9
            g = 0.6 * RG.zone(pp, sw_c, 0.04, 0.6)
        return (r_, g, b)

    r.wear = wear
    r.lods = True
    r.states = {
        "rest": dict(desc="Door shut, main switch I (power on)", emit={}),
        "open": dict(desc="Door open 110 degrees, switch I (power on)", pose={"Door": 110.0}),
        "power_cut": dict(desc="Door open 110 degrees, main switch O (horizontal): the power is cut",
                          pose={"Door": 110.0, "Main_Switch": -90.0}),
    }
    r.placements = [dict(instance="Fuse Box", unity_position=(9.9, -1.1, 11.3), unity_yaw=-90.0,
                         builder="Level/Basement/Props/Fuse Box",
                         replaces="the box's MeshRenderer and MeshFilter (FuseBox and its collider stay)")]
    r.checks = {"box": (W, H, D), "module": M, "trunking": (0.100, 0.050), "plate": PLATE}
    r.devices = n_dev
    return r


# ---------------------------------------------------------------- camera

def camera():
    L, CW, CH = 0.279, 0.120, 0.105
    yf, yr = 0.100, 0.100 - L
    zt = -0.036                       # housing top under the tilt plate
    zb = zt - CH
    r = Rig("SM_Sec_Camera_A", "Camera", kind="prop",
            role="CCTV box camera in an indoor cast housing on an auto-pan scanner, hung from the ceiling on a drop "
                 "tube: the head (housing, window, lens, tally LED, tilt bracket and knuckle) turns on the pivot the "
                 "game sweeps; flange, tube and scanner stay",
            reference=[ref("housing length", 0.279, "Bosch LTC 9405/00 class (internal housing): 279 mm", "length"),
                       ref("pivot below the ceiling", 0.300, "JewellerBuilder.AddCamera: head at 2.7 m, plate to 3.0 m",
                           "drop")])
    r.builder = ("JewellerBuilder.AddCamera: root at the head pivot; Plate (0.24 x 0.06 x 0.24) and Stem (0.06 x 0.24 x "
                 "0.06) above it, Head turning Euler(pitch, yaw, 0), housing 0.12 x 0.12 x 0.26 trailing the pivot")
    mount = r.part("Mount", note="Ceiling flange, drop tube, scanner and turntable: fixed")
    p = mount
    p.model_frame()
    S.lathe(p, [(0.0, 0.2915), (0.058, 0.2915), (0.060, 0.2935), (0.060, 0.300), (0.0, 0.300)], PWA, segs=24)
    for a in (90, 210, 330):
        x, y = 0.045 * math.cos(math.radians(a)), 0.045 * math.sin(math.radians(a))
        screw(p, (x, y, 0.2915), (0, 0, -1), r=0.0038, h=0.0016, slot=SS, recess=None, segs=6)
    p.cyl((0.0, 0.0, 0.11), (0.0, 0.0, 0.2915), 0.016, PWA, segs=16)
    S.lathe(p, [(0.0, 0.022), (0.042, 0.022), (0.046, 0.026), (0.052, 0.032), (0.052, 0.098), (0.046, 0.106),
                (0.022, 0.110), (0.0, 0.110)], PWA, segs=20)
    label(p, [("24V AC", 0.003)], (0.0, 0.0522, 0.066), (0, 1, 0), 0.02, slot=PWA, ink=PD, resolution=2)
    S.lathe(p, [(0.0, 0.0145), (0.036, 0.0145), (0.040, 0.018), (0.040, 0.022), (0.0, 0.022)], PD, segs=24)
    p.cyl((0.050, 0.0, 0.08), (0.062, 0.0, 0.08), 0.005, PD, segs=8, core=False)
    p.pop()

    head = r.part("Head", parent=mount, loc=(0.0, 0.0, 0.0),
                  motion=dict(kind="rotate_euler", axis=(0, 0, 1), note="SecurityCamera.Update: head.rotation = "
                              "Euler(pitch, baseYaw + sin(2 pi t / period) * sweep, 0) about the pivot; the pitch is "
                              "fixed per camera"),
                  note="Turning head: knuckle, tilt bracket, housing, window, lens, cable")
    q = head
    q.model_frame()
    S.lathe(q, [(0.0, -0.0145), (0.008, -0.013), (0.0125, -0.006), (0.0135, 0.0), (0.0125, 0.006), (0.008, 0.012),
                (0.0, 0.0145)], AC, segs=16)
    q.cyl((0.0, 0.0, -0.030), (0.0, 0.0, -0.012), 0.007, AC, segs=12)
    q.box((-0.030, -0.045, -0.036), (0.030, 0.035, -0.030), AC, bevel=0.001)
    for sx in (-1, 1):
        q.box((sx * 0.026 - 0.003, -0.012, -0.030), (sx * 0.026 + 0.003, 0.012, -0.016), AC, bevel=0.0008)
    q.cyl((-0.032, 0.0, -0.022), (0.032, 0.0, -0.022), 0.004, SS, segs=10)
    # housing: extruded rounded section along y (front +y)
    py = prism_y
    py(q, [(u, v) for u, v in S.rounded_rect(CW, CH, 0.014, seg=4)], yr + 0.010, yf - 0.012, PEG, cz=(zt + zb) / 2)
    zc = (zt + zb) / 2
    py(q, S.rounded_rect(CW + 0.002, CH + 0.002, 0.015, seg=4), yr, yr + 0.010, PEG, chamfer=0.0015, cz=zc)
    # rear cap screws, cable gland and the service loop up into the scanner
    for sx in (-1, 1):
        for sz in (-1, 1):
            screw(q, (sx * 0.046, yr, zc + sz * 0.038), (0, -1, 0), r=0.003, h=0.0012, slot=SS, recess=None, segs=6)
    q.cyl((0.0, yr, zc - 0.012), (0.0, yr - 0.014, zc - 0.012), 0.008, PD, segs=12, core=False)
    tube_path(q, smooth_path([(0.0, yr - 0.014, zc - 0.012), (0.0, yr - 0.045, zc - 0.005), (0.0, yr - 0.05, zt + 0.02),
                              (0.0, yr + 0.06, 0.004), (0.0, -0.03, 0.010)], n=4), 0.0035, PD, segs=6)
    # front bezel with the window recess cut by a boolean (the recess floor reads dark: the camera inside)
    def bezel(m):
        prism_y(m, S.rounded_rect(CW + 0.004, CH + 0.004, 0.016, seg=4), yf - 0.012, yf, PEG, chamfer=0.0015, cz=zc)

    def recess(m):
        prism_y(m, S.rounded_rect(0.090, 0.070, 0.008, seg=3), yf - 0.0045, yf + 0.002, PD, cz=zc + 0.004)

    S.boolean(q, bezel, recess)
    q.cyl((0.0, yf - 0.0045, zc + 0.004), (0.0, yf - 0.0030, zc + 0.004), 0.019, AB, segs=18)
    q.cyl((0.0, yf - 0.0030, zc + 0.004), (0.0, yf - 0.0024, zc + 0.004), 0.013, PD, segs=14)
    q.cyl((0.0, yf - 0.0024, zc + 0.004), (0.0, yf - 0.0020, zc + 0.004), 0.009, GL, segs=12)
    prism_y(q, S.rounded_rect(0.0895, 0.0695, 0.008, seg=3), yf - 0.0016, yf - 0.0006, GL, cz=zc + 0.004)
    label(q, [("CCTV", 0.008)], (0.060, (yf + yr) / 2 + 0.03, zc + 0.01), (1, 0, 0), 0.05, slot=PEG, ink=PD,
          resolution=2)
    label(q, [("CCTV", 0.008)], (-0.060, (yf + yr) / 2 - 0.03, zc + 0.01), (-1, 0, 0), 0.05, slot=PEG, ink=PD,
          resolution=2)
    q.pop()
    ly = yf - 0.030
    led = r.part("LED_Status", parent=head, loc=(0.0, ly, zb),
                 emitter=dict(slot=E_RED, state="lit while the power is on (the camera records; Practical.Kind.Standby "
                                                 "on the head); dark with the power cut, when the beam is off too",
                              practical="Standby"),
                 note="Tally LED, 5 mm, on the underside of the housing 30 mm behind the bezel: seen from below")
    l = led
    l.model_frame()
    l.cyl((0.0, ly, zb + 0.0005), (0.0, ly, zb - 0.0010), 0.0034, PD, segs=12)
    l.cyl((0.0, ly, zb - 0.0010), (0.0, ly, zb - 0.0022), 0.0025, E_RED, segs=12)
    l.pop()
    r.empty("Lens_Point", (0.0, yf, zc + 0.004), parent=head,
            note="Window centre: where the beam and Sight should start (now the head pivot, 0.10 m behind and 0.08 m "
                 "above it)")
    r.wear = wear_profile(dust=1.0, chips=0.3, none=("LED_Status",))
    r.lods = True
    r.states = {"rest": dict(desc="Head at its base yaw, pitch 0 (as authored), LED lit", emit={"LED_Status": True}),
                "installed": dict(desc="As in the showroom: pitch 22 degrees, LED lit", pose={"Head": (0.0, 22.0)},
                                  emit={"LED_Status": True}),
                "power_cut": dict(desc="Power cut: LED dark, the head stops where it was", emit={"LED_Status": False})}
    r.placements = [
        dict(instance="Camera Showroom", unity_position=(9.5, 2.7, 6.5), unity_yaw=0.0, pitch=22.0, base_yaw=225.0,
             sweep=32.0, builder="Level/Security/Camera Showroom", replaces="Plate, Stem, Head/Housing renderers"),
        dict(instance="Camera Corridor", unity_position=(4.4, 2.7, 13.5), unity_yaw=0.0, pitch=20.0, base_yaw=180.0,
             sweep=38.0, builder="Level/Security/Camera Corridor", replaces="Plate, Stem, Head/Housing renderers"),
        dict(instance="Camera Strong Room", unity_position=(9.5, 2.7, 13.5), unity_yaw=0.0, pitch=30.0,
             base_yaw=225.0, sweep=32.0, builder="Level/Security/Camera Strong Room",
             replaces="Plate, Stem, Head/Housing renderers"),
    ]
    r.checks = {"length": L, "drop": 0.300}
    return r
