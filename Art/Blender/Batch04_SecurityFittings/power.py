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

from common import (greek, face_frame, label_block, AB, AC, E_RED, GL, GV, MM, PAPER, PD, PEG, PW, PWA, RG, S, SB, SS, SY, label, prism_x, prism_y,
                    prism_z, screw, smooth_path, tube_path, wear_profile)
from alarm import ref

Rig = RG.Rig


def ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return list(pts) if a > 0 else list(reversed(pts))


# ---------------------------------------------------------------- fuse box

def fuse_box():
    W, H, D = 0.600, 0.800, 0.150
    BW, BH = 0.596, 0.796          # body inside the door's returns
    DOOR_IN = 0.128                 # body front edge; the door returns cover it to 0.150
    r = Rig("SM_Sec_FuseBox_A", "FuseBox", kind="hero",
            role="The building's distribution board in a RAL 7035 steel wall box: door hinged right with a quarter-turn "
                 "double-bar lock and the electrical hazard sign; inside the galvanised mounting plate, three DIN rails "
                 "behind a shroud (main switch, two RCDs, MCBs, blanks), labelled circuits, the circuit chart in the "
                 "door pocket; three conduits into the top",
            reference=[ref("box H x W x D", [0.800, 0.600, 0.150], "Spacial S3D class 800 x 600 x 150 mm", "box"),
                       ref("module width", 0.0175, "EN 60898 modular device: 17.5 mm", "module")])
    r.builder = "JewellerBuilder.BuildProps: 'Fuse Box' (9.75, -1.5, 11.0)-(9.9, -0.7, 11.6), 0.15 x 0.8 x 0.6 (FuseBox)"
    r.footprint = ((-W / 2, 0.0, -H / 2), (W / 2, D, H / 2))
    body = r.part("Body", note="Wall box, mounting plate, rails and devices, shroud, conduits")
    p = body
    p.model_frame()
    t = 0.0012
    p.box((-BW / 2, 0.0, -BH / 2), (BW / 2, 0.0015, BH / 2), PEG)
    for (x0, z0, x1, z1) in ((-BW / 2, BH / 2 - t, BW / 2, BH / 2), (-BW / 2, -BH / 2, BW / 2, -BH / 2 + t),
                             (-BW / 2, -BH / 2 + t, -BW / 2 + t, BH / 2 - t), (BW / 2 - t, -BH / 2 + t, BW / 2, BH / 2 - t)):
        p.box((x0, 0.0015, z0), (x1, DOOR_IN, z1), PEG, bevel=0.0005)
    # front flange (rebate for the door gasket)
    for (x0, z0, x1, z1) in ((-BW / 2, BH / 2 - 0.018, BW / 2, BH / 2 - t), (-BW / 2, -BH / 2 + t, BW / 2, -BH / 2 + 0.018),
                             (-BW / 2 + t, -BH / 2 + 0.018, -BW / 2 + 0.018, BH / 2 - 0.018),
                             (BW / 2 - 0.018, -BH / 2 + 0.018, BW / 2 - t, BH / 2 - 0.018)):
        p.box((x0, DOOR_IN - 0.0015, z0), (x1, DOOR_IN, z1), PEG)
    # mounting plate on studs
    p.box((-0.270, 0.012, -0.370), (0.270, 0.0145, 0.370), GV, bevel=0.0006)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.cyl((sx * 0.255, 0.0015, sz * 0.355), (sx * 0.255, 0.012, sz * 0.355), 0.005, GV, segs=8)
            screw(p, (sx * 0.255, 0.0145, sz * 0.355), (0, 1, 0), r=0.0045, h=0.002, slot=SS, recess=None, segs=6)
    rows = [0.215, 0.0, -0.215]
    rail_y0, rail_y1 = 0.0145, 0.0220
    dev_front = 0.104              # nose front of the devices (shroud at 0.093)
    shroud_y = 0.093
    x_left = 0.2625                # devices run from +x (viewer's left) towards -x
    M = 0.0175
    layout = [
        [("main", 4), ("rcd", 4), ("rcd", 4), ("spd", 2), ("blank", 2), ("mcb", 1), ("mcb", 1), ("mcb", 1), ("mcb", 1),
         ("mcb", 1), ("mcb", 1), ("blank", 4), ("blank", 4)],
        [("mcb", 1)] * 16 + [("blank", 4), ("blank", 4), ("blank", 4)][:2] + [("blank", 2)],
        [("mcb", 1)] * 10 + [("contactor", 2), ("blank", 4), ("blank", 4), ("blank", 4), ("blank", 2)],
    ]
    circuits = [["MAIN", "RCD 1", "RCD 2", "SPD", "", "1", "2", "3", "4", "5", "6"],
                ["SHOP L", "WIND L", "SEC L", "SOCK S", "SOCK S", "TILL", "OFFICE", "WSHOP", "WSHOP", "KITCH",
                 "BOH L", "STAIR L", "BSMT L", "BSMT S", "ALARM", "CCTV"],
                ["EXIT", "SIGN", "BOILER", "PUMP", "SPARE", "SPARE", "VENT", "WATER", "AC", "AC", "TIMER"]]
    main_xz = None
    printed = []
    win = 0.0235                   # half height of each row's window in the shroud (the noses are 45 mm)
    for row, (z, devs) in enumerate(zip(rows, layout)):
        p.box((-0.265, rail_y0, z - 0.0175), (0.265, rail_y1, z + 0.0175), GV, bevel=0.0005)
        for x in (-0.24, 0.0, 0.24):
            screw(p, (x, rail_y1, z), (0, 1, 0), r=0.0035, h=0.0015, slot=SS, recess=None, segs=6)
        # circuit label strip on the shroud under the row (fine print: ink bars, names in metrics)
        p.box((-0.2625, shroud_y + 0.0012, z - 0.0375), (0.2625, shroud_y + 0.0015, z - 0.0305), PAPER, core=False)
        x = x_left
        lab = iter(circuits[row])
        for kind, mods in devs:
            w = mods * M
            if x - w < -x_left - 1e-6:
                break
            xa, xb = x - w + 0.0003, x - 0.0003
            cx = (xa + xb) / 2
            if kind == "blank":
                p.box((xa, shroud_y - 0.001, z - win), (xb, shroud_y + 0.003, z + win), PWA)
                x -= w
                continue
            slot = PW if kind != "spd" else PWA
            p.box((xa, rail_y1, z - 0.044), (xb, 0.087, z + 0.044), slot)
            p.box((xa, 0.087, z - 0.0225), (xb, dev_front, z + 0.0225), slot, bevel=0.0008)
            if kind == "main":
                main_xz = (cx, z)
            else:
                tw = 0.0085 if kind == "mcb" else 0.012
                hz = 0.008
                p.box((cx - tw / 2, dev_front, z + 0.004 - hz / 2), (cx + tw / 2, dev_front + 0.009, z + 0.004 + hz / 2),
                      PD)
                if kind == "rcd":
                    p.box((cx - 0.018, dev_front, z - 0.017), (cx - 0.010, dev_front + 0.003, z - 0.011), SY, bevel=0.0005)
                    greek(p, face_frame((cx + 0.008, dev_front, z - 0.014), (0, 1, 0)), -0.006, 0.006, 0.0, 0.0028)
                if kind == "spd":
                    p.box((cx - 0.006, dev_front, z - 0.016), (cx + 0.006, dev_front + 0.0006, z - 0.010), SB)
            text = next(lab, "")
            if text:
                f = face_frame((cx, shroud_y + 0.0015, z - 0.034), (0, 1, 0))
                span = min(w - 0.003, len(text) * 0.0016)
                p.push(f)
                p.box((-span / 2, -0.0009, 0.0), (span / 2, 0.0009, 0.00008), PD, core=False)
                p.pop()
                printed.append(f"row {row + 1}: {text}")
            x -= w
        if x > -x_left + 0.001:      # the rest of the row: blanking strip
            p.box((-x_left + 0.0003, shroud_y - 0.001, z - win), (x - 0.0003, shroud_y + 0.003, z + win), PWA,
                  bevel=0.0006)
    # shroud: strips between the row windows and the side strips
    edges = [0.33, rows[0] + win, rows[0] - win, rows[1] + win, rows[1] - win, rows[2] + win, rows[2] - win, -0.37]
    for z1, z0 in zip(edges[0::2], edges[1::2]):
        p.box((-0.268, shroud_y, z0), (0.268, shroud_y + 0.0012, z1), PEG, bevel=0.0004)
    for xs in ((0.2625, 0.268), (-0.268, -0.2625)):
        for z in rows:
            p.box((xs[0], shroud_y, z - win), (xs[1], shroud_y + 0.0012, z + win), PEG)
    # shroud fixings
    for x in (-0.255, 0.255):
        for z in (0.31, -0.35):
            screw(p, (x, shroud_y + 0.0012, z), (0, 1, 0), r=0.004, h=0.0018, slot=PEG, recess=None, segs=8)
    # stand-offs that carry the shroud
    for x in (-0.262, 0.262):
        for z in (0.31, -0.35):
            p.cyl((x, 0.0145, z), (x, shroud_y, z), 0.004, GV, segs=8)
    # conduits into the top (stubs up the wall) with couplers, and cables inside to the top row
    for x, rr in ((0.15, 0.0125), (0.05, 0.0125), (-0.08, 0.010)):
        p.cyl((x, 0.075, BH / 2), (x, 0.075, BH / 2 + 0.010), rr + 0.003, PD, segs=12, core=False)
        tube_path(p, [(x, 0.075, BH / 2 + 0.010), (x, 0.075, BH / 2 + 0.35)], rr, PEG, segs=12)
        p.box((x - rr - 0.002, 0.0, BH / 2 + 0.20), (x + rr + 0.002, 0.075 + rr + 0.002, BH / 2 + 0.215), PEG,
              bevel=0.001, core=False)
    for x, xe in ((0.15, 0.23), (0.05, 0.20), (-0.08, -0.05)):
        tube_path(p, smooth_path([(x, 0.075, BH / 2), (x, 0.06, 0.33), (xe, 0.05, 0.27), (xe, 0.04, rows[0] + 0.05)], n=3),
                  0.006, PD if x > 0 else PWA, segs=6)
    p.pop()

    # main switch handle (moves)
    mx, mz = main_xz
    sw = r.part("Main_Switch", parent=body, loc=(mx, dev_front + 0.002, mz + 0.004),
                motion=dict(kind="rotate", axis=(1, 0, 0), min_deg=-42.0, max_deg=0.0,
                            note="Rest (0) = I, power on, handle up; -42 = O, power cut, handle down "
                                 "(FuseBox.Interact: HeistState.SetPower(false); the guard's repair puts it back)"),
                note="Main isolator handle, 4-pole")
    q = sw
    q.model_frame()
    py, pz = dev_front + 0.002, mz + 0.004
    hb = Matrix.Translation((mx, py, pz)) @ Matrix.Rotation(math.radians(21), 4, "X") @ Matrix.Translation((-mx, -py, -pz))
    q.push(hb)
    q.box((mx - 0.024, py - 0.002, pz - 0.006), (mx + 0.024, py + 0.006, pz + 0.006), PD, bevel=0.001)
    q.box((mx - 0.022, py + 0.006, pz - 0.005), (mx + 0.022, py + 0.024, pz + 0.004), PD, bevel=0.002, seg=2)
    q.pop()
    q.pop()
    body.model_frame()
    # I and O marks on the nose (a bar and a ring), MAIN SWITCH label on the shroud
    body.box((mx - 0.0006, dev_front, mz + 0.0135), (mx + 0.0006, dev_front + 0.0002, mz + 0.0205), PD)
    S.lathe(body, [(0.0025, 0.0), (0.0035, 0.0), (0.0035, 0.0002), (0.0025, 0.0002)], PD, segs=12,
            at=face_frame((mx, dev_front, mz - 0.0175), (0, 1, 0)))
    label(body, [("MAIN SWITCH", 0.004)], (mx, shroud_y + 0.0012, mz + 0.050), (0, 1, 0), 0.07, slot=PAPER, ink=PD,
          resolution=2)
    body.pop()

    # door (hinged on the viewer's right, -x)
    hx, hy = -W / 2, 0.139
    door = r.part("Door", parent=body, loc=(hx, hy, 0.0),
                  motion=dict(kind="rotate", axis=(0, 0, 1), min_deg=0.0, max_deg=120.0,
                              note="Hinged on the right as seen from the front, opens away from the alarm panel; the "
                                   "game has no door state: open it when the player interacts, before the switch"),
                  note="Door: panel, returns, gasket, lock insert, hazard sign, label, pocket with the circuit chart")
    d = door
    d.model_frame()
    d.box((-W / 2, 0.1485, -H / 2), (W / 2, D, H / 2), PEG, bevel=0.0015, seg=2)
    for (x0, z0, x1, z1) in ((-W / 2, H / 2 - 0.0015, W / 2, H / 2), (-W / 2, -H / 2, W / 2, -H / 2 + 0.0015),
                             (-W / 2, -H / 2 + 0.0015, -W / 2 + 0.0015, H / 2 - 0.0015),
                             (W / 2 - 0.0015, -H / 2 + 0.0015, W / 2, H / 2 - 0.0015)):
        d.box((x0, DOOR_IN + 0.002, z0), (x1, 0.1485, z1), PEG)
    for (x0, z0, x1, z1) in ((-0.290, 0.380, 0.290, 0.390), (-0.290, -0.390, 0.290, -0.380),
                             (-0.290, -0.380, -0.280, 0.380), (0.280, -0.380, 0.290, 0.380)):
        d.box((x0, DOOR_IN + 0.0005, z0), (x1, 0.1485, z1), PD)
    # hinge barrels on the right edge
    for z in (0.30, -0.30):
        d.cyl((hx - 0.004, hy, z - 0.03), (hx - 0.004, hy, z + 0.03), 0.005, PEG, segs=10, core=False)
    # lock insert: round boss with a double-bar
    lx = 0.255
    d.cyl((lx, D, 0.0), (lx, D + 0.004, 0.0), 0.012, PD, segs=16, core=False)
    d.box((lx - 0.0055, D + 0.004, -0.0016), (lx + 0.0055, D + 0.0062, -0.0004), SS, core=False)
    d.box((lx - 0.0055, D + 0.004, 0.0004), (lx + 0.0055, D + 0.0062, 0.0016), SS, core=False)
    # hazard sign (ISO 7010 W012): yellow triangle, black border, bolt
    prism_y(d, [(-0.052, -0.045), (0.052, -0.045), (0.0, 0.045)], D, D + 0.0003, PD, cz=0.24, core=False)
    prism_y(d, [(-0.044, -0.040), (0.044, -0.040), (0.0, 0.036)], D + 0.0003, D + 0.0006, SY, cz=0.24, core=False)
    bolt = [(0.004, 0.024), (-0.010, -0.002), (-0.001, -0.002), (-0.006, -0.030), (0.010, 0.003), (0.001, 0.003),
            (0.006, 0.024)]
    prism_y(d, ccw(bolt), D + 0.0006, D + 0.0009, PD, cz=0.24, core=False)
    printed += label_block(d, (0.0, D, 0.155), (0, 1, 0), 0.16, heading="DISTRIBUTION BOARD", cap=0.007,
                           lines=["DANGER 400 V - ISOLATE BEFORE WORK"], line_cap=0.003)
    # document pocket and circuit chart on the inside face
    d.box((-0.13, 0.1385, -0.26), (0.13, 0.1485, 0.06), PD, bevel=0.0015)
    chart = [("CIRCUIT CHART", 0.007), ("1 SHOP LIGHTS     2 WINDOW LIGHTS", 0.0035), ("3 SECURITY LIGHT  4 SOCKETS SHOP", 0.0035),
             ("6 TILL           7 OFFICE", 0.0035), ("8 WORKSHOP       10 KITCHEN", 0.0035), ("15 ALARM PANEL  16 CCTV", 0.0035),
             ("TESTED: SEE CERTIFICATE", 0.003)]
    printed += label_block(d, (0.0, 0.1385, -0.10), (0, -1, 0), 0.22, heading=chart[0][0], cap=0.007,
                           lines=[c for c, _ in chart[1:]], line_cap=0.0045)
    r.printed = printed
    d.pop()
    r.empty("Focus", (0.0, D, 0.0), parent=door, note="Door centre: intel focus and the interaction point")
    r.empty("Switch_Point", (mx, dev_front + 0.02, mz), parent=body, note="Where a hand works the main switch")
    r.wear = wear_profile(dust=0.7, chips=0.28,
                          scuffs=[(Vector((0.29, D, -0.39)), 0.04, 0.8), (Vector((-0.29, D, -0.39)), 0.03, 0.6),
                                  (Vector((0.255, D, 0.0)), 0.025, 0.5)],
                          polish=[(Vector((0.255, D + 0.004, 0.0)), 0.02, 0.9), (Vector((0.29, D, 0.0)), 0.06, 0.5),
                                  (Vector((mx, dev_front + 0.02, mz)), 0.03, 0.8)])
    r.lods = True
    r.states = {
        "rest": dict(desc="Door shut, main switch I (power on)", emit={}),
        "open": dict(desc="Door open 110 degrees, switch I", pose={"Door": 110.0}),
        "power_cut": dict(desc="Door open, main switch O: the power is cut", pose={"Door": 110.0, "Main_Switch": -42.0}),
    }
    r.placements = [dict(instance="Fuse Box", unity_position=(9.9, -1.1, 11.3), unity_yaw=-90.0,
                         builder="Level/Basement/Props/Fuse Box",
                         replaces="the box's MeshRenderer and MeshFilter (FuseBox and its collider stay)")]
    r.checks = {"box": (W, H, D), "module": M}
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
    led = r.part("LED_Status", parent=head, loc=(-0.040, yf, zb + 0.011),
                 emitter=dict(slot=E_RED, state="lit while the power is on (the camera records; Practical.Kind.Standby "
                                                 "on the head); dark with the power cut, when the beam is off too",
                              practical="Standby"),
                 note="Tally LED, 3 mm, on the bezel")
    l = led
    l.model_frame()
    l.cyl((-0.040, yf - 0.0005, zb + 0.011), (-0.040, yf + 0.0010, zb + 0.011), 0.0018, E_RED, segs=10)
    l.pop()
    r.empty("Lens_Point", (0.0, yf, zc + 0.004), parent=head,
            note="Window centre: where the beam and Sight should start (now the head pivot, 0.10 m behind and 0.08 m "
                 "above it)")
    r.wear = wear_profile(dust=0.7, chips=0.15, none=("LED_Status",),
                          scuffs=[(Vector((0.0, yf, zb)), 0.02, 0.4)])
    r.lods = True
    r.states = {"rest": dict(desc="Head at its base yaw, pitch 0 (as authored), LED lit", emit={"LED_Status": True}),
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
