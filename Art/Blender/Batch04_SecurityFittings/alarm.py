"""Batch04, alarm devices: control panel, glass-break detector, PIR, external sounder, hatch and window contacts.

Reference figures (real product classes; no maker marks are modelled):
- Control panel: steel casing for a panel with a 17 Ah battery, 320 x 398 x 121 mm, front 325 x 405 mm, 8 mm off the
  wall, DC01 steel 0.7 mm (Pulsar AWO250PU class, pulsar.pl data page, read 27-11-2026). Battery 12 V 17 Ah VRLA
  181 x 76 x 167 mm (the common 17 Ah block size).
- Acoustic glass-break detector: 50 x 70 x 25 mm (W x H x D), ABS, white, mounted across from the glass, 9 m
  (ABUS GB2000 class, abus.com data page).
- PIR: 60 x 107 x 48 mm (W x H x D), ABS, 12 x 12 m, 90 degrees, "ideal for corner mounting" (ABUS BW8080 class).
- External sounder with strobe: 325 x 197 x 55 mm (H x W x D), polycarbonate and ABS cover over an inner PCB cover,
  vertical (Kinetic Aztech 220 class, adk-security.com data page). Lens in amber for ART_BIBLE alarm-sounder #FF6A00.
- Window contact: the surface reed contact of batch 02 (SM_Door_Contact_A, 60 x 23 x 13 mm) with its magnet
  (40 x 12 x 12 mm, estimate). Hatch contact: die-cast heavy-duty contact, 80 x 25 x 14 mm with a stainless armoured
  cable, magnet 60 x 25 x 14 mm (estimates; the class is the roller-shutter and hatch contact).
"""

import math

from mathutils import Matrix, Vector

from common import (face_frame, label_block, AB, AC, E_ORANGE, E_RED, GL, GV, MM, PAPER, PD, PEG, PG, PW, PWA, RG, S, SB, SS, halo, label,
                    prism_x, prism_y, prism_z, screw, smooth_path, tube_path, wear_profile)

Rig = RG.Rig


def ref(what, ref_m, source, key, check=None):
    d = dict(what=what, ref_m=ref_m, source=source, key=key)
    if check:
        d["check"] = check
    return d


# ---------------------------------------------------------------- control panel

def alarm_panel():
    W, H, D = 0.320, 0.398, 0.121
    LW, LH = 0.325, 0.405
    r = Rig("SM_Sec_AlarmPanel_A", "AlarmPanel", kind="prop",
            role="Intruder alarm control panel in a RAL 7035 steel casing: hinged lid (left) with two captive screws, "
                 "power LED and the installer's label; inside the board on stand-offs, terminal strip, transformer, a "
                 "17 Ah battery and the lid tamper switch; two 20 mm conduits and a flex enter the top",
            reference=[ref("casing W x H x D", [0.320, 0.398, 0.121], "Pulsar AWO250PU class: 320 x 398 x 121 mm", "body"),
                       ref("lid W x H", [0.325, 0.405], "same: front panel 325 x 405 mm", "lid"),
                       ref("battery W x D x H", [0.181, 0.076, 0.167], "12 V 17 Ah VRLA block", "battery")])
    r.builder = ("SecurityPass.Apply: 'Alarm Panel' box (9.72, -1.6, 11.8)-(9.9, -1.1, 12.2), 0.18 x 0.5 x 0.4; the real "
                 "casing is smaller (deviation, see decisions): centred on the box, back on the wall")
    r.footprint = None
    body = r.part("Body", note="Casing (back box), stand-offs, interior, conduits; fixed to the wall")
    p = body
    p.model_frame()
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.cyl((sx * 0.13, 0.0, sz * 0.17), (sx * 0.13, 0.008, sz * 0.17), 0.007, PD, segs=8)
    t = 0.001
    yb = 0.106
    p.box((-W / 2, 0.008, -H / 2), (W / 2, 0.009, H / 2), PEG, bevel=0.0004)
    p.box((-W / 2, 0.009, H / 2 - t), (W / 2, yb, H / 2), PEG, bevel=0.0004)
    p.box((-W / 2, 0.009, -H / 2), (W / 2, yb, -H / 2 + t), PEG, bevel=0.0004)
    p.box((-W / 2, 0.009, -H / 2 + t), (-W / 2 + t, yb, H / 2 - t), PEG, bevel=0.0004)
    p.box((W / 2 - t, 0.009, -H / 2 + t), (W / 2, yb, H / 2 - t), PEG, bevel=0.0004)
    # keyhole and fixing screws on the back plate
    for x, z in ((0.0, 0.16), (-0.12, -0.17), (0.12, -0.17)):
        screw(p, (x, 0.009, z), (0, 1, 0), r=0.0045, h=0.002, slot=SS, recess=None, segs=6)
    # board on nylon stand-offs, terminal strip, chips, relay
    pcb_y = 0.024
    for x, z in ((-0.09, 0.005), (0.09, 0.005), (-0.09, 0.145), (0.09, 0.145)):
        p.cyl((x, 0.009, z), (x, pcb_y, z), 0.003, PW, segs=6)
    p.box((-0.10, pcb_y, -0.005), (0.10, pcb_y + 0.0016, 0.155), PG)
    y1 = pcb_y + 0.0016
    p.box((-0.098, y1, 0.0), (0.098, y1 + 0.010, 0.012), PD)
    for i in range(14):
        x = -0.091 + i * 0.014
        p.box((x - 0.0022, y1 + 0.010, 0.004), (x + 0.0022, y1 + 0.0104, 0.008), SS)
    for x0, z0, x1, z1, hh, s in ((-0.07, 0.07, -0.03, 0.09, 0.003, PD), (0.0, 0.06, 0.03, 0.11, 0.0035, PD),
                                 (0.045, 0.10, 0.08, 0.13, 0.016, PW), (-0.08, 0.115, -0.04, 0.14, 0.006, SB)):
        p.box((x0, y1, z0), (x1, y1 + hh, z1), s)
    # transformer
    p.box((0.055, 0.009, -0.19), (0.135, 0.062, -0.125), GV, bevel=0.001)
    p.cyl((0.095, 0.03, -0.135), (0.095, 0.03, -0.115), 0.028, PD, segs=10)
    # 17 Ah battery standing on the bottom wall, label band, terminals
    bx0, bx1, by0, by1, bz0, bz1 = -0.145, 0.036, 0.009, 0.085, -H / 2 + t, -H / 2 + t + 0.167
    p.box((bx0, by0, bz0), (bx1, by1, bz1), PD, bevel=0.0025)
    label_block(p, ((bx0 + bx1) / 2, by1, bz0 + 0.075), (0, 1, 0), 0.15, heading="12V 17Ah", cap=0.011,
                slot=PWA, resolution=2)
    for x in (bx0 + 0.022, bx1 - 0.022):
        p.box((x - 0.004, by0 + 0.03, bz1), (x + 0.004, by0 + 0.04, bz1 + 0.008), SS)
    tube_path(p, smooth_path([(bx0 + 0.022, by0 + 0.035, bz1 + 0.006), (bx0 + 0.022, 0.05, bz1 + 0.03),
                              (-0.06, 0.04, -0.01), (-0.06, y1 + 0.006, 0.004)], n=2), 0.0016, PD, segs=4)
    tube_path(p, smooth_path([(bx1 - 0.022, by0 + 0.035, bz1 + 0.006), (bx1 - 0.022, 0.055, bz1 + 0.03),
                              (-0.046, 0.045, -0.01), (-0.046, y1 + 0.006, 0.004)], n=2), 0.0016, PEG, segs=4)
    # lid tamper switch on its bracket (top right as seen from the front: -x)
    p.box((-0.150, 0.009, 0.160), (-0.115, 0.07, 0.164), GV)
    p.box((-0.145, 0.07, 0.150), (-0.120, 0.084, 0.170), PD)
    p.cyl((-0.1325, 0.084, 0.160), (-0.1325, 0.1005, 0.160), 0.0025, PW, segs=8)
    # cables from the top entries down to the terminal strip
    for x, xe in ((-0.06, -0.035),):
        tube_path(p, smooth_path([(x, 0.05, H / 2), (x, 0.05, 0.17), (xe, 0.035, 0.05), (xe, y1 + 0.006, 0.006)], n=2),
                  0.0028, PWA, segs=5)
    tube_path(p, smooth_path([(0.06, 0.06, H / 2), (0.06, 0.06, 0.15), (0.095, 0.04, -0.115)], n=2), 0.003, PWA, segs=5)
    # conduits up the wall (stubs, 300 mm) with grommets and saddles; a flex for the mains feed
    for x in (-0.06, -0.10):
        p.cyl((x, 0.05, H / 2), (x, 0.05, H / 2 + 0.006), 0.012, PD, segs=10, core=False)
        tube_path(p, [(x, 0.05, H / 2 + 0.006), (x, 0.05, H / 2 + 0.30)], 0.010, PWA, segs=12)
        p.box((x - 0.013, 0.0, H / 2 + 0.16), (x + 0.013, 0.062, H / 2 + 0.175), PWA, core=False)
    p.cyl((0.06, 0.06, H / 2), (0.06, 0.06, H / 2 + 0.005), 0.009, PD, segs=10, core=False)
    tube_path(p, smooth_path([(0.06, 0.06, H / 2 + 0.005), (0.06, 0.06, H / 2 + 0.05), (0.07, 0.012, H / 2 + 0.12),
                              (0.07, 0.007, H / 2 + 0.30)], n=2), 0.0042, PWA, segs=6)
    p.pop()

    hinge_x, hinge_y = LW / 2, 0.111
    lid = r.part("Lid", parent=body, loc=(hinge_x, hinge_y, 0.0),
                 motion=dict(kind="rotate", axis=(0, 0, -1), min_deg=0.0, max_deg=110.0,
                             note="Hinged on the left as seen from the front; opens out of the wall. The game never "
                                  "opens it (AlarmPanel has no interaction): closed in the level"),
                 note="Lid: front, returns, louvres, label, captive screws, LED bezel")
    q = lid
    q.model_frame()
    q.box((-LW / 2, 0.1195, -LH / 2), (LW / 2, 0.121, LH / 2), PEG, bevel=0.0012, seg=2)
    for (x0, z0, x1, z1) in ((-LW / 2, LH / 2 - t, LW / 2, LH / 2), (-LW / 2, -LH / 2, LW / 2, -LH / 2 + t),
                             (-LW / 2, -LH / 2 + t, -LW / 2 + t, LH / 2 - t), (LW / 2 - t, -LH / 2 + t, LW / 2, LH / 2 - t)):
        q.box((x0, 0.103, z0), (x1, 0.1195, z1), PEG)
    for row_z in (0.165, -0.165):
        for i in range(5):
            x = -0.04 + i * 0.02
            q.box((x - 0.007, 0.121, row_z - 0.0025), (x + 0.007, 0.1222, row_z + 0.0025), PEG, core=False)
            q.box((x - 0.006, 0.1222, row_z - 0.0024), (x + 0.006, 0.1224, row_z - 0.0012), PD, core=False)
    for z in (0.17, -0.17):
        screw(q, (-0.142, 0.121, z), (0, 1, 0), r=0.0045, h=0.0022, slot=SS, recess=PD)
    for z in (0.12, -0.12):
        q.cyl((LW / 2 + 0.0015, 0.111, z - 0.015), (LW / 2 + 0.0015, 0.111, z + 0.015), 0.0035, PEG, segs=8, core=False)
    q.cyl((0.10, 0.121, 0.15), (0.10, 0.1228, 0.15), 0.0048, PD, segs=14, core=False)
    r.printed = label_block(q, (-0.01, 0.121, 0.04), (0, 1, 0), 0.12, heading="INTRUDER ALARM", cap=0.0065,
                            lines=["CONTROL PANEL  ZONES 1-8", "SERVICE: SEE LOG BOOK", "TAMPER PROTECTED - DO NOT OPEN"],
                            line_cap=0.0028, resolution=2)
    q.pop()
    led = r.part("LED_Power", parent=lid, loc=(0.10 - hinge_x, 0.1228 - hinge_y, 0.15),
                 emitter=dict(slot=E_RED, state="lit while the panel has power (Practical.Kind.PanelLed); dark when "
                                                 "the power is cut (L1: no standby battery)", practical="PanelLed"),
                 note="Power LED, 5 mm, red")
    led.model_frame()
    led.cyl((0.10, 0.1228, 0.15), (0.10, 0.1238, 0.15), 0.0025, E_RED, segs=12)
    led.cyl((0.10, 0.1238, 0.15), (0.10, 0.1245, 0.15), 0.0017, E_RED, segs=12)
    led.pop()
    r.empty("Focus", (0.0, 0.121, 0.0), parent=lid, note="Front face centre: intel focus point")
    r.wear = wear_profile(dust=0.9, chips=0.3, part_chips={"Lid": 0.45}, none=("LED_Power",),
                          polish=[(Vector((-0.142, 0.122, 0.17)), 0.010, 0.9), (Vector((-0.142, 0.122, -0.17)), 0.010, 0.9)])
    r.lods = True
    r.states = {
        "rest": dict(desc="Lid closed, power on: LED lit (the level at night and by day)", emit={"LED_Power": True}),
        "power_cut": dict(desc="Lid closed, power cut at the fuse box: LED dark, every zone dead", emit={"LED_Power": False}),
        "open": dict(desc="Lid open 100 degrees (review only: the game does not open it)", pose={"Lid": 100.0},
                     emit={"LED_Power": True}),
    }
    r.placements = [dict(instance="Alarm Panel", unity_position=(9.9, -1.35, 12.0), unity_yaw=-90.0,
                         builder="Level/Security/Alarm/Alarm Panel",
                         replaces="the box's MeshRenderer and MeshFilter (AlarmPanel and its collider stay)")]
    r.checks = {"body": (W, H, D), "lid": (LW, LH), "battery": (bx1 - bx0, by1 - by0, bz1 - bz0)}
    return r


# ---------------------------------------------------------------- glass-break detector

def glass_break():
    W, H, D = 0.050, 0.070, 0.025
    r = Rig("SM_Sec_GlassBreak_A", "GlassBreak", kind="prop",
            role="Acoustic glass-break detector on the street face of the window display partition, across from the "
                 "pane: base, cover with the microphone grille and the alarm LED, cover screw, cable down the partition",
            reference=[ref("W x H x D", [W, H, D], "ABUS GB2000 class: 50 x 70 x 25 mm", "size")])
    r.builder = "SecurityPass.ZoneTable 'Glass Break West/East' boxes 0.12 x 0.12 x 0.02 on the partition (z 0.83..0.85)"
    base = r.part("Body", note="Base and cover, fixed to the partition")
    p = base
    p.model_frame()
    prism_y(p, S.rounded_rect(W, H, 0.006, seg=4), 0.0, 0.007, PWA, chamfer=0.0006)
    prism_y(p, S.rounded_rect(W - 0.002, H - 0.002, 0.0055, seg=4), 0.007, D - 0.004, PWA)
    prism_y(p, S.rounded_rect(W - 0.004, H - 0.004, 0.0045, seg=4), D - 0.004, D, PWA, chamfer=0.0018, seg=2)
    p.box((-W / 2 + 0.002, 0.0068, -H / 2 + 0.002), (W / 2 - 0.002, 0.0072, H / 2 - 0.002), PD, core=False)  # parting line
    # microphone grille: a round recessed boss with radial slots, as acoustic detectors have
    S.lathe(p, [(0.0, 0.0), (0.009, 0.0), (0.009, 0.0006), (0.0, 0.0006)], PD, segs=24,
            at=face_frame((0.0, D - 0.0002, 0.004), (0, 1, 0)), core=False)
    for k in range(12):
        a_ = math.radians(30.0 * k)
        c, s_ = math.cos(a_), math.sin(a_)
        f = face_frame((0.0, D + 0.0004, 0.004), (0, 1, 0)) @ Matrix.Rotation(a_, 4, "Z")
        p.push(f)
        p.box((0.0025, -0.0006, 0.0), (0.0075, 0.0006, 0.0003), PWA, core=False)
        p.pop()
    label_block(p, (0.0, D, -0.016), (0, 1, 0), 0.032, lines=["GLASS BREAK"], line_cap=0.0022, slot=PWA, t=0.0002)
    screw(p, (0.0, D, -0.026), (0, 1, 0), r=0.0026, h=0.0008, slot=PW, recess=PD, segs=8)
    tube_path(p, smooth_path([(0.0, 0.004, -H / 2 + 0.001), (0.0, 0.004, -H / 2 - 0.02), (0.0, 0.003, -H / 2 - 0.15)]),
              0.0025, PWA, segs=8)
    for z in (-H / 2 - 0.06, -H / 2 - 0.12):
        p.box((-0.004, 0.0, z - 0.003), (0.004, 0.0062, z + 0.003), PWA, bevel=0.0006, core=False)
        p.cyl((0.0, 0.0062, z), (0.0, 0.0072, z), 0.0011, SS, segs=6, core=False)
    p.pop()
    led = r.part("LED_Alarm", parent=base, loc=(0.014, D, 0.026),
                 emitter=dict(slot=E_RED, state="dark in normal; lit (latched alarm memory) once the zone tripped: the "
                                                 "pane smashed (Sensor.IsOpen for GlassBreak)", practical="new: Tripped"),
                 note="Alarm LED, 3 mm")
    led.model_frame()
    led.cyl((0.014, D - 0.0002, 0.026), (0.014, D + 0.0008, 0.026), 0.0017, E_RED, segs=10)
    led.pop()
    r.wear = wear_profile(dust=0.9, chips=0.06, none=("LED_Alarm",))
    r.states = {"rest": dict(desc="Normal: LED dark", emit={"LED_Alarm": False}),
                "tripped": dict(desc="The pane was smashed: LED lit (alarm memory)", emit={"LED_Alarm": True})}
    r.placements = [dict(instance="Glass Break West", unity_position=(0.96, 1.76, 0.85), unity_yaw=180.0,
                         builder="Level/Security/Alarm/Glass Break West", replaces="the box's renderer"),
                    dict(instance="Glass Break East", unity_position=(9.06, 1.76, 0.85), unity_yaw=180.0,
                         builder="Level/Security/Alarm/Glass Break East", replaces="the box's renderer")]
    r.checks = {"size": (W, H, D)}
    return r


# ---------------------------------------------------------------- PIR on a corner bracket

def pir():
    W, H, D = 0.060, 0.107, 0.048
    k = 0.030 * math.sqrt(2)          # bracket depth along the bisector: its front meets both walls 30 mm out
    r = Rig("SM_Sec_PIR_A", "PIR", kind="prop",
            role="Wired passive-infrared detector on its corner bracket: body, Fresnel lens window, walk-test LED, "
                 "cover screw, cable down the corner; mounted at 2.3 m in a room corner",
            reference=[ref("detector W x H x D", [W, H, D], "ABUS BW8080 class: 60 x 107 x 48 mm", "size")])
    r.builder = ("render only: no builder box. GDD 13.3 sets the L1 panel in perimeter mode (interior motion is M7), so "
                 "these heads are installed and not set at night; placement proposal")
    br = r.part("Bracket", note="Corner bracket; the pivot is the corner line, +y bisects the corner into the room")
    p = br
    p.model_frame()
    # bracket: a wedge whose back faces lie on the two walls (y = |x| in plan), front face at y = 0.030
    yf = 0.030
    # plan outline counter-clockwise: corner apex, then +x at the front, then -x
    wedge = [(0.0, 0.0008), (yf - 0.0008, yf), (-(yf - 0.0008), yf)]
    prism_z(p, wedge, -H / 2 + 0.004, H / 2 - 0.004, PWA)
    p.box((-0.030, yf - 0.0005, -H / 2 + 0.004), (0.030, yf + 0.002, H / 2 - 0.004), PWA, bevel=0.0006)
    p.pop()
    body = r.part("Body", parent=br, loc=(0.0, yf + 0.002, 0.0), note="Detector body on the bracket")
    q = body
    q.model_frame()
    y0 = yf + 0.002
    prism_y(q, S.rounded_rect(W, H, 0.008, seg=4), y0, y0 + 0.036, PWA, chamfer=0.0006)
    prism_y(q, S.rounded_rect(W - 0.0008, H - 0.0008, 0.0076, seg=4), y0 + 0.036, y0 + 0.0475, PWA, chamfer=0.006, seg=3)
    # Fresnel lens window: upper part of the front, vertical ribs
    lz0, lz1 = 0.004, 0.044
    yl = y0 + 0.0475
    # Fresnel lens: five horizontal facets bowed forward (deepest in the middle), dark joints between them
    q.box((-0.0225, yl - 0.004, lz0 - 0.0015), (0.0225, yl - 0.0002, lz1 + 0.0015), PD, bevel=0.001)
    for i, dy in enumerate((0.0004, 0.0012, 0.0016, 0.0012, 0.0004)):
        z0 = lz0 + i * 0.008
        q.box((-0.022, yl - 0.004, z0 + 0.0003), (0.022, yl + dy, z0 + 0.0077), PW, bevel=0.0007)
    screw(q, (0.0, y0 + 0.0475, -0.044), (0, 1, 0), r=0.0024, h=0.0007, slot=PWA, recess=PD, segs=8)
    q.pop()
    led = r.part("LED_WalkTest", parent=body, loc=(0.0, y0 + 0.0475 - (yf + 0.002), -0.006),
                 emitter=dict(slot=E_RED, state="dark at night (zone not set in perimeter mode, GDD 13.3). Real heads "
                                                 "flash it on movement when the walk-test LED is enabled: a design "
                                                 "option by day, not in the code", practical="none (proposal)"),
                 note="Walk-test LED, 3 mm")
    led.model_frame()
    led.cyl((0.0, y0 + 0.0471, -0.006), (0.0, y0 + 0.0481, -0.006), 0.0016, E_RED, segs=10)
    led.pop()
    cab = r.part("Cable", parent=br, note="Cable from the bracket down the corner (stub)")
    c = cab
    c.model_frame()
    tube_path(c, smooth_path([(0.0, 0.012, -H / 2 + 0.006), (0.0, 0.006, -H / 2 - 0.01), (0.0, 0.0035, -H / 2 - 0.25)]),
              0.0025, PWA, segs=8, caps=(True, True))
    c.pop()
    r.wear = wear_profile(dust=1.0, chips=0.06, none=("LED_WalkTest",))
    r.states = {"rest": dict(desc="Installed, not set (perimeter mode): LED dark", emit={"LED_WalkTest": False}),
                "walk_test": dict(desc="Walk-test LED lit (design option by day)", emit={"LED_WalkTest": True})}
    r.placements = [
        dict(instance="PIR Showroom", unity_position=(0.1, 2.33, 6.9), unity_yaw=135.0, builder="none: proposal",
             replaces="nothing", note="NW corner, looks across the sales floor to the door"),
        dict(instance="PIR Corridor", unity_position=(5.2, 2.33, 7.1), unity_yaw=-45.0, builder="none: proposal",
             replaces="nothing", note="SE corner by the staff door, looks up the corridor to the back door"),
        dict(instance="PIR Stockroom", unity_position=(9.9, 2.33, 11.4), unity_yaw=-135.0, builder="none: proposal",
             replaces="nothing", note="NE corner, covers the stockroom door"),
        dict(instance="PIR Strong Room", unity_position=(6.8, 2.33, 13.9), unity_yaw=135.0, builder="none: proposal",
             replaces="nothing", note="NW corner, covers the safe and the door"),
    ]
    r.checks = {"size": (W, H, D)}
    return r


# ---------------------------------------------------------------- external sounder (bell box)

def bell_box():
    H, W, D = 0.325, 0.197, 0.055
    r = Rig("SM_Sec_BellBox_A", "BellBox", kind="prop",
            role="External sounder with strobe on the front wall between the east window head and the fascia: "
                 "backplate, polycarbonate cover with sound louvres and the printed 'ALARM' panel, amber strobe lens "
                 "across the foot, cover screw; weathered: grime runs under the louvres, yellowed",
            reference=[ref("H x W x D", [H, W, D], "Kinetic Aztech 220 class: 325 x 197 x 55 mm", "size")])
    r.builder = ("LightingPass.BuildEvents: 'Bell Box' (8.3, 2.65, -0.2)-(8.7, 3.0, -0.1) and 'Bell Box Strobe' lens "
                 "(8.42, 2.6, -0.18)-(8.58, 2.65, -0.11); the real unit is narrower and carries its lens")
    base = r.part("Base", note="Backplate and cover, fixed to the brick")
    p = base
    p.model_frame()
    prism_y(p, S.rounded_rect(W, H, 0.012, seg=4), 0.0, 0.010, PWA, chamfer=0.0008)
    # cover: one moulding with a deep rounded edge
    prism_y(p, S.rounded_rect(W - 0.002, H - 0.002, 0.011, seg=4), 0.010, D, PWA, chamfer=0.009, seg=3)
    # raised front panel with the printed ALARM legend
    pw, ph = W - 0.05, 0.12
    p.box((-pw / 2, D, -0.005), (pw / 2, D + 0.002, ph - 0.005), PWA, bevel=0.0012, seg=2)
    label(p, [("ALARM", 0.026)], (0.0, D + 0.002, ph / 2 - 0.005 + 0.012), (0, 1, 0), pw - 0.02, slot=PWA, ink=SB, t=0.0003)
    label(p, [("PROTECTED PREMISES", 0.0075)], (0.0, D + 0.002, 0.020), (0, 1, 0), pw - 0.02, slot=PWA, ink=SB, t=0.0003,
          resolution=2)
    # sound louvres: horizontal slots under the panel
    for i in range(6):
        z = -0.035 - i * 0.012
        p.box((-0.06, D - 0.0004, z - 0.0025), (0.06, D + 0.0012, z + 0.0025), PWA, core=False)
        p.box((-0.058, D + 0.0012, z - 0.0024), (0.058, D + 0.0015, z - 0.0010), PD, core=False)
    # lens bezel across the foot
    p.box((-0.075, D - 0.001, -H / 2 + 0.012), (0.075, D + 0.0015, -H / 2 + 0.050), PWA, bevel=0.0012, seg=2)
    screw(p, (0.0, 0.021, -H / 2 + 0.002), (0, 0, -1), r=0.0035, h=0.0014, slot=SS, recess=PD)
    p.pop()
    lens = r.part("Lens_Strobe", parent=base, loc=(0.0, D - 0.004, -H / 2 + 0.031),
                  emitter=dict(slot=E_ORANGE, state="flashes at 2 Hz while the loud alarm sounds (Practical.Kind.Strobe: "
                                                     "AlarmPanel.Sounding); dark otherwise and with the power cut",
                               practical="Strobe"),
                  note="Strobe lens, amber, across the foot")
    q = lens
    q.model_frame()
    prism_y(q, S.rounded_rect(0.136, 0.030, 0.006, seg=3), D - 0.004, D + 0.0055, E_ORANGE, chamfer=0.0035, seg=2,
            cz=-H / 2 + 0.031)
    q.pop()
    r.empty("Strobe_Point", (0.0, D + 0.01, -H / 2 + 0.031), parent=lens, note="Where the strobe light sits")

    def streak(pp, n):
        if n.y < 0.5:
            return 0.0
        z = pp.z
        if z > -0.035 or z < -H / 2 + 0.05:
            return 0.0
        s = RG.hash01(Vector((round(pp.x / 0.008) * 0.008, 0, 0)) * 13.0)
        return 0.55 * max(0.0, s - 0.4) * min(1.0, (-0.035 - z) / 0.04)

    r.wear = wear_profile(dust=1.0, chips=0.08, streak=streak, none=("Lens_Strobe",), dust_floor=0.08)
    r.lods = True
    r.states = {"rest": dict(desc="Quiet: lens dark", emit={"Lens_Strobe": False}),
                "sounding": dict(desc="Loud alarm: strobe lit (the 2 Hz flash's on phase)", emit={"Lens_Strobe": True})}
    r.placements = [dict(instance="Bell Box", unity_position=(8.5, 2.8225, -0.1), unity_yaw=180.0,
                         builder="Level/Lighting/Night/Bell Box (+ Bell Box Strobe)",
                         replaces="'Bell Box' renderer; 'Bell Box Strobe' becomes this model's Lens_Strobe")]
    r.checks = {"size": (W, H, D)}
    return r


# ---------------------------------------------------------------- contacts

def contact_window():
    r = Rig("SM_Sec_Contact_Window_A", "ContactWindow", kind="prop",
            role="Surface reed contact on the basement casement: the switch of batch 02's door contact (same product "
                 "line, 15 years in a basement) on the east reveal, its magnet on the casement, cable down the reveal",
            reference=[ref("switch L x W x H", [0.060, 0.023, 0.013], "SM_Door_Contact_A (batch 02): 60 x 23 x 13 mm",
                           "switch"),
                       ref("switch to magnet gap", 0.015, "surface reed contacts: 15 mm working gap (estimate)", "gap")])
    r.builder = ("SecurityPass.ZoneTable 'Basement Window Contact' box (8.87..8.95, -0.85..-0.75, 13.87..13.9) on the "
                 "wall face, 80 mm from the pane: moved into the reveal next to the casement (integration)")
    sw = r.part("Switch", note="Reed switch on the reveal; pivot at the centre of its mounting face")
    p = sw
    p.model_frame()
    # long axis vertical (z), 23 mm across (x), 13 mm off the reveal (y)
    p.box((-0.0115, 0.0, -0.030), (0.0115, 0.013, 0.030), PWA, bevel=0.002, seg=2)
    for z in (-0.022, 0.022):
        p.cyl((0.0, 0.013, z), (0.0, 0.0134, z), 0.003, PWA, segs=10, core=False)
    tube_path(p, smooth_path([(0.0, 0.006, -0.030), (0.0, 0.005, -0.045), (0.0, 0.003, -0.26)]), 0.0022, PWA, segs=8)
    for z in (-0.10, -0.19):
        p.box((-0.0035, 0.0, z - 0.003), (0.0035, 0.0058, z + 0.003), PWA, bevel=0.0006, core=False)
    p.pop()
    mg = r.part("Magnet", parent=sw, loc=(0.0135, 0.034, 0.0),
                note="Magnet on the casement's inside face; rides on the Window Pane leaf (parent it there in Unity)",
                motion=dict(kind="rides", axis=(0, 0, 0), note="moves with Traversals/Basement Window/Window Pane"))
    q = mg
    q.model_frame()
    q.box((0.0015, 0.028, -0.020), (0.0135, 0.040, 0.020), PWA, bevel=0.0018, seg=2)
    q.pop()
    r.wear = wear_profile(dust=1.0, chips=0.06)
    r.states = {"rest": dict(desc="Casement shut: magnet 15 mm from the switch", emit={})}
    r.placements = [dict(instance="Basement Window Contact", unity_position=(8.85, -0.70, 13.9665), unity_yaw=-90.0,
                         builder="Level/Security/Alarm/Basement Window Contact",
                         replaces="the box's renderer; the box moves to the switch (integration)")]
    r.checks = {"switch": (0.060, 0.023, 0.013), "gap": 0.015}
    return r


def contact_hatch():
    r = Rig("SM_Sec_Contact_HeavyDuty_A", "ContactHatch", kind="prop",
            role="Heavy-duty die-cast contact on the roof hatch: switch on the east reveal of the opening just under "
                 "the lid, magnet on the lid's underside, stainless armoured cable down the reveal to a junction box "
                 "on the staff room ceiling",
            reference=[ref("switch L x W x H", [0.080, 0.025, 0.014], "heavy-duty contact class (estimate)", "switch")])
    r.builder = ("SecurityPass.ZoneTable 'Roof Hatch Contact' box (1.2..1.28, 2.94..3.0, 13.0..13.1) on the ceiling, "
                 "200 mm under the lid: moved to the top of the opening (integration)")
    sw = r.part("Switch", note="Switch on the reveal; pivot at the centre of its mounting face")
    p = sw
    p.model_frame()
    # long axis along x (Unity z), 25 mm high (z), 14 mm off the reveal (y)
    p.box((-0.040, 0.0, -0.0125), (0.040, 0.014, 0.0125), AC, bevel=0.0015, seg=2)
    for x in (-0.048, 0.048):
        p.box((x - 0.008, 0.0, -0.0125), (x + 0.008, 0.004, 0.0125), AC, bevel=0.0008)
        screw(p, (x, 0.004, 0.0), (0, 1, 0), r=0.003, h=0.0015, slot=SS, recess=PD, segs=10)
    p.cyl((0.056, 0.008, 0.0), (0.064, 0.008, 0.0), 0.0055, PD, segs=10, core=False)
    path = smooth_path([(0.064, 0.008, 0.0), (0.074, 0.008, 0.0), (0.082, 0.006, -0.03), (0.082, 0.006, -0.165),
                        (0.082, -0.03, -0.172), (0.082, -0.12, -0.172)])
    tube_path(p, path, 0.0042, SS, segs=10)
    p.cyl((0.082, -0.12, -0.178), (0.082, -0.12, -0.165), 0.006, PD, segs=10, core=False)
    p.box((0.082 - 0.0375, -0.12 - 0.0375, -0.2), (0.082 + 0.0375, -0.12 + 0.0375, -0.165), PWA, bevel=0.002,
          core=False)
    p.pop()
    mg = r.part("Magnet", parent=sw, loc=(0.0, 0.009, 0.035),
                note="Magnet under the lid; rides on Traversals/Roof Hatch/Hatch Lid (parent it there in Unity)",
                motion=dict(kind="rides", axis=(0, 0, 0), note="moves with the Hatch Lid leaf"))
    q = mg
    q.model_frame()
    q.box((-0.030, 0.002, 0.021), (0.030, 0.016, 0.035), AC, bevel=0.0015, seg=2)
    q.pop()
    r.wear = wear_profile(dust=0.9, chips=0.45)
    r.states = {"rest": dict(desc="Lid shut: magnet 8 mm over the switch", emit={})}
    r.placements = [dict(instance="Roof Hatch Contact", unity_position=(1.25, 3.165, 13.05), unity_yaw=-90.0,
                         builder="Level/Security/Alarm/Roof Hatch Contact",
                         replaces="the box's renderer; the box moves to the switch (integration)",
                         note="needs the hatch opening cut in the staff room ceiling (level: the slab is solid in the "
                              "review set too, cut here by a boolean)")]
    r.checks = {"switch": (0.080, 0.025, 0.014)}
    return r
