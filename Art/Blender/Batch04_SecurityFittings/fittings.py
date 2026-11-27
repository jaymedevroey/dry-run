"""Batch04, light fittings: exit sign, showroom downlight, security downlight, batten, display LED profiles.

Reference figures:
- Exit sign: maintained LED exit box, 390 x 192 x 60 mm (W x H x D), steel, polycarbonate legend, charge LED and test
  button, 3 h (the yesss.co.uk 4 W maintained exit box listing, read 27-11-2026). Legend: ISO 7010 E001 running man
  through a door with a down arrow (the pictogram the EU uses; no words).
- Batten: single 4 ft T8 batten 1227 x 61 x 82 mm, steel, white (yesss.co.uk T8136HF listing) with its clip-on opal
  diffuser 1230 x 70 x 50 mm (T8DIFF136 listing).
- Downlights: surface-mounted LED cylinder downlights, 180 mm and 240 mm diameter, 40 mm deep: the builder's fitting
  boxes (LightingPass 0.18 x 0.04 x 0.18 and 0.24 x 0.04 x 0.24); the class is real, the figures are the boxes (no
  product reference fetched).
- Display LED profile: surface aluminium profile 17 x 8 mm with an opal diffuser (common 16 to 17 mm class, estimate).
"""

import math

from mathutils import Matrix, Vector

from common import (AC, E_COOL, E_DIFF, E_DISP, E_GREEN, E_WARM, E_WHITE, PD, PW, PWA, RG, S, SS, halo_offset, label,
                    prism_x, prism_y, prism_z, screw, smooth_path, tube_path, wear_profile)

PWF = PW    # round 2: Paint_White_Fitting is merged into Plastic_White (review round 1, material classes)
from alarm import ref

Rig = RG.Rig


def _ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return list(pts) if a > 0 else list(reversed(pts))


def _limb(m, a, b, w, y0, y1, slot, cx=0.0, cz=0.0):
    """A pictogram stroke from a to b (u, v in the sign plane), w wide, with round-ish ends (octagon caps)."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    nrm = Vector((-d.y, d.x)) * (w / 2)
    pts = [tuple(b + nrm), tuple(b + nrm * 0.7 + d * w * 0.35), tuple(b + d * w * 0.5), tuple(b - nrm * 0.7 + d * w * 0.35),
           tuple(b - nrm), tuple(a - nrm), tuple(a - nrm * 0.7 - d * w * 0.35), tuple(a - d * w * 0.5),
           tuple(a + nrm * 0.7 - d * w * 0.35), tuple(a + nrm)]
    prism_y(m, _ccw(pts), y0, y1, slot, cx=cx, cz=cz, core=False)


# ---------------------------------------------------------------- exit sign

def exit_sign():
    W, H, D = 0.390, 0.192, 0.060
    r = Rig("SM_Fit_ExitSign_A", "ExitSign", kind="prop",
            role="Maintained LED exit box over an exit: white steel body, green legend with the white ISO 7010 running "
                 "man and down arrow, charge LED and test button on the foot, mini-trunking up to the ceiling, the old "
                 "paint left round it when the wall was repainted",
            reference=[ref("W x H x D", [W, H, D], "maintained LED exit box listing: 390 x 192 x 60 mm", "size")])
    r.builder = ("LightingPass.ExitSign: 'Exit Sign Front / Back / Stair' emitters 0.5 x 0.15 x 0.03; the real box is "
                 "390 x 192 x 60 (deviation): centred on the emitter, back on the wall")
    body = r.part("Body", note="Steel box, legend frame, trunking stub; fixed to the wall")
    p = body
    p.model_frame()
    prism_y(p, S.rounded_rect(W, H, 0.006, seg=3), 0.0, D - 0.006, PWF, chamfer=0.0008)
    prism_y(p, S.rounded_rect(W - 0.004, H - 0.004, 0.005, seg=3), D - 0.006, D, PWF, chamfer=0.003, seg=2)
    # legend window frame: the legend sits 1 mm proud of the front in a 15 mm frame
    # foot: charge LED housing and test button
    p.cyl((0.150, 0.030, -H / 2), (0.150, 0.030, -H / 2 - 0.003), 0.004, PW, segs=12, core=False)
    p.box((0.120, 0.022, -H / 2 - 0.0012), (0.134, 0.038, -H / 2), PD, core=False)
    label(p, [("TEST", 0.0026)], (0.150, 0.045, -H / 2), (0, 0, -1), 0.012, slot=PWF, ink=PD, up=(0, 1, 0))
    # mini trunking 16 x 16 from the top to the ceiling (the three signs hang at one height: 2.421 m to 3.0 m)
    p.box((-0.008, 0.0, H / 2), (0.008, 0.016, H / 2 + 0.579), PWA, bevel=0.0008, core=False)
    p.box((-0.0085, 0.0, H / 2 + 0.579 - 0.06), (0.0085, 0.0165, H / 2 + 0.579 - 0.058), PWA, core=False)
    p.pop()
    leg = r.part("Legend", parent=body, loc=(0.0, D, 0.0),
                 emitter=dict(slot=E_GREEN, state="always lit, mains or battery (Practical.Kind.ExitSign): also with "
                                                   "the power cut", practical="ExitSign"),
                 note="Green legend panel")
    q = leg
    q.model_frame()
    prism_y(q, S.rounded_rect(W - 0.040, H - 0.040, 0.003, seg=2), D, D + 0.0012, E_GREEN)
    q.pop()
    fig = r.part("Legend_Figure", parent=body, loc=(0.0, D + 0.0012, 0.0),
                 emitter=dict(slot=E_WHITE, state="always lit: its own always-emissive white material, NOT in the "
                                                   "practical (Practical.Show gives every listed emitter one material: "
                                                   "with Fittings.green it would turn green and vanish)",
                              practical=None, always_lit=True),
                 note="White pictogram: running man, door, down arrow")
    f = fig
    f.model_frame()
    y0, y1 = D + 0.0012, D + 0.0016
    # (u, v): u to the viewer's right. Door at the right, man running into it, arrow at the left.
    ux, uh = 0.060, 0.120
    door = [(ux - 0.035, -0.055), (ux + 0.035, -0.055), (ux + 0.035, 0.055), (ux - 0.035, 0.055)]
    # door as a frame of four strokes
    for i, (a, b) in enumerate(((door[0], door[3]), (door[3], door[2]), (door[2], door[1]))):
        _limb(f, a, b, 0.010, y0 + i * 0.00002, y1 + i * 0.00002, E_WHITE)
    # man: head, torso, arms, legs (running to the right)
    S.lathe(f, [(0.0, 0.0), (0.0105, 0.0), (0.0105, y1 - y0), (0.0, y1 - y0)], E_WHITE, segs=20,
            at=S.frame((0.008, y0 + 0.0003, 0.040), (-1, 0, 0), (0, 0, 1)))
    strokes = [((-0.012, 0.020), (-0.002, -0.012)),           # torso
               ((-0.002, -0.012), (0.018, -0.022)), ((0.018, -0.022), (0.022, -0.048)),     # front leg
               ((-0.002, -0.012), (-0.020, -0.030)), ((-0.020, -0.030), (-0.040, -0.034)),  # back leg
               ((-0.012, 0.018), (0.010, 0.010)), ((0.010, 0.010), (0.020, 0.024)),         # front arm
               ((-0.012, 0.018), (-0.030, 0.006)), ((-0.030, 0.006), (-0.040, 0.016))]      # back arm
    for i, (a, b) in enumerate(strokes):
        dy = 0.0001 + i * 0.00002
        _limb(f, (a[0] - 0.008, a[1]), (b[0] - 0.008, b[1]), 0.010, y0 + dy, y1 + dy, E_WHITE)
    # down arrow at the left
    ax = -0.120
    arrow = [(ax - 0.007, 0.040), (ax + 0.007, 0.040), (ax + 0.007, -0.010), (ax + 0.025, -0.010), (ax, -0.050),
             (ax - 0.025, -0.010), (ax - 0.007, -0.010)]
    prism_y(f, _ccw(arrow), y0, y1, E_WHITE, core=False)
    f.pop()
    led = r.part("LED_Charge", parent=body, loc=(0.150, 0.030, -H / 2 - 0.003),
                 emitter=dict(slot=E_GREEN, state="always lit: Fittings.green assigned directly, NOT in the practical "
                                                   "(a real one goes dark on battery: a detail the game skips)",
                              practical=None, always_lit=True),
                 note="Charge LED")
    l = led
    l.model_frame()
    l.cyl((0.150, 0.030, -H / 2 - 0.003), (0.150, 0.030, -H / 2 - 0.0045), 0.0022, E_GREEN, segs=10)
    l.pop()
    hal = r.part("Halo", parent=body, note="Old paint where an older, larger sign hung: 14 mm above and 13 mm to the "
                                           "viewer's left of the box, 1.5 mm elsewhere (0.8 mm proud of the wall)")
    h = hal
    h.model_frame()
    halo_offset(h, W, H, seed=1.7)
    h.pop()
    r.wear = wear_profile(dust=1.0, chips=0.3, none=("Legend", "Legend_Figure", "LED_Charge", "Halo"))
    r.lods = True
    r.states = {"rest": dict(desc="Lit (always): legend by the ExitSign practical, figure and charge LED always-lit",
                             emit={"Legend": True, "Legend_Figure": True, "LED_Charge": True}),
                "unlit": dict(desc="Review only: the switched legend unlit (the figure and the LED keep their own "
                                   "always-lit materials)", emit={"Legend": False, "Legend_Figure": True,
                                                                  "LED_Charge": True})}
    r.placements = [
        dict(instance="Exit Sign Front", unity_position=(5.0, 2.325, 0.1), unity_yaw=0.0,
             builder="Level/Lighting/Night/Exit Sign Front", replaces="the emitter's renderer (its light stays)"),
        dict(instance="Exit Sign Back", unity_position=(4.4, 2.325, 13.9), unity_yaw=180.0,
             builder="Level/Lighting/Night/Exit Sign Back", replaces="the emitter's renderer"),
        dict(instance="Exit Sign Stair", unity_position=(5.2, 2.325, 13.3), unity_yaw=-90.0,
             builder="Level/Lighting/Night/Exit Sign Stair", replaces="the emitter's renderer"),
    ]
    r.checks = {"size": (W, H, D)}
    return r


# ---------------------------------------------------------------- downlights

def downlight(dia, name, tag, role, placements, builder, state, aperture, src_up, key_deg):
    """Round 2: a spot, not a panel. A white surface cylinder; in its foot a recessed specular reflector cone
    (Stainless_Brushed) rising to a small bright source (40 to 50 mm) set src_up into the can. Lit: a bright small
    source and a glowing reflector; off: a dark cavity."""
    R0 = dia / 2
    Dp = 0.040
    rs = 0.0225                       # source radius: a 45 mm COB lens
    zs = -Dp + src_up                 # source plane
    ra = aperture / 2                 # reflector mouth
    r = Rig(name, tag, kind="prop", role=role,
            reference=[ref("diameter x depth", [dia, Dp], builder, "size")], front=(0, 0, -1))
    r.builder = builder
    r.footprint = ((-R0, -R0, -Dp), (R0, R0, 0.0))
    body = r.part("Body", note=f"Surface LED spot: white can, {aperture * 1000:.0f} mm reflector mouth, reflector cone "
                               f"to a 45 mm source {src_up * 1000:.0f} mm up ({key_deg} degree key); pivot at the centre "
                               "of its top on the ceiling, hanging down (-z)")
    p = body
    p.model_frame()
    lip = 0.003
    prof = [(0.0, zs + 0.0004), (rs + 0.002, zs + 0.0004),              # cavity ceiling (behind the source)
            (rs + 0.003, zs - 0.001), (ra, -Dp + lip),                  # reflector cone
            (ra + 0.0015, -Dp), (R0 - 0.003, -Dp),                       # mouth lip, foot
            (R0, -Dp + 0.003), (R0, -0.002), (R0 - 0.002, 0.0), (0.0, 0.0)]
    slots = [PD, PD, SS, PW, PW, PW, PW, PW, PW, PW]
    S.lathe(p, prof, PW, segs=64, slots=slots)
    p.pop()
    dif = r.part("Diffuser", parent=body, loc=(0.0, 0.0, zs),
                 emitter=dict(slot=E_DIFF, lit=E_WARM, state=state, practical="Mains"),
                 note="The source: a 45 mm lens up in the reflector")
    q = dif
    q.model_frame()
    S.lathe(q, [(0.0, zs - 0.0015), (rs, zs - 0.0015), (rs, zs - 0.0002), (0.0, zs - 0.0002)], E_DIFF, segs=32)
    q.pop()
    r.wear = wear_profile(dust=0.6, chips=0.12, none=("Diffuser",))
    r.states = {"lit": dict(desc="On", emit={"Diffuser": True}), "off": dict(desc="Off", emit={"Diffuser": False})}
    r.placements = placements
    r.checks = {"size": (dia, Dp)}
    r.inner_light = dict(offset=0.006, power=1.5, colour="#FFE3BE")   # review: the source's light on its own reflector
    r.optics = {"aperture_mm": aperture * 1000, "source_mm": rs * 2000, "source_up_mm": src_up * 1000,
                "cut_off_half_angle_deg": round(math.degrees(math.atan((ra - rs) / (src_up - lip))), 1),
                "lighting_key_deg": key_deg}
    return r


def downlight_showroom():
    spots = [("Showroom Counter West", (1.9, 3.5)), ("Showroom Counter East", (8.4, 3.5)),
             ("Showroom South West", (3.6, 1.9)), ("Showroom South East", (6.4, 1.9)),
             ("Showroom North West", (3.6, 5.3)), ("Showroom North East", (6.4, 5.3))]
    pl = [dict(instance=f"Day Light {n} Fitting", unity_position=(x, 3.0, z), unity_yaw=0.0,
               builder=f"Level/Lighting/Day/Day Light {n} Fitting", replaces="the emitter's renderer (Practical stays)")
          for n, (x, z) in spots]
    return downlight(0.180, "SM_Fit_Downlight_A", "Downlight",
                     "Showroom downlight: surface-mounted LED spot cylinder, 180 mm, warm 3500 K, 60 degree reflector; six "
                     "over the sales floor",
                     pl, "LightingPass.BuildDayFittings: showroom fitting 0.18 x 0.04 x 0.18 under the ceiling",
                     "lit by day while the power is on (Practical Mains, day only); dark at night and with the power cut",
                     aperture=0.120, src_up=0.028, key_deg=60)


def downlight_security():
    pl = [dict(instance="Security Downlight Fitting", unity_position=(5.0, 3.0, 3.4), unity_yaw=0.0,
               builder="Level/Lighting/Night/Security Downlight Fitting", replaces="the emitter's renderer")]
    return downlight(0.240, "SM_Fit_Downlight_Security_A", "DownlightSec",
                     "The security downlight over the display island: the same spot family at 240 mm with a narrower "
                     "reflector (50 degrees), on the night circuit; the one light a closed jeweller leaves on for "
                     "passing patrols",
                     pl, "LightingPass.BuildInteriorNight: 'Security Downlight Fitting' 0.24 x 0.04 x 0.24",
                     "lit at night while the power is on (Practical Mains, night only); dark by day and with the power "
                     "cut: cutting the power puts the showroom in the dark",
                     aperture=0.100, src_up=0.030, key_deg=50)


# ---------------------------------------------------------------- batten

def batten():
    L, BW, BD = 1.227, 0.061, 0.045
    DL, DW = 1.230, 0.070
    r = Rig("SM_Fit_Batten_A", "Batten", kind="prop",
            role="Back-of-house fluorescent batten: white steel channel with end caps, clip-on opal diffuser, flex to a "
                 "round ceiling junction box at the feed end; long axis along Unity z",
            reference=[ref("batten L x W", [1.227, 0.061], "T8 4 ft single batten listing: 1227 x 61 x 82 mm", "body"),
                       ref("overall depth", 0.082, "same: 82 mm deep", "depth"),
                       ref("diffuser L x W", [1.230, 0.070], "T8 4 ft diffuser listing: 1230 x 70 x 50 mm", "diffuser")],
            front=(0, 0, -1))
    r.builder = "LightingPass.BuildDayFittings: '<Day Light> Batten' emitter 0.12 x 0.06 x 1.2 under the ceiling"
    body = r.part("Body", note="Channel and end caps; pivot at the centre of its top on the ceiling")
    p = body
    p.model_frame()
    sec = [(-BW / 2, 0.0), (BW / 2, 0.0), (BW / 2, -0.030), (BW / 2 - 0.006, -BD), (-BW / 2 + 0.006, -BD), (-BW / 2, -0.030)]
    for s_ in (-1, 1):
        y0 = s_ * (L / 2 - 0.004)
        y1 = s_ * L / 2
        p.box((-BW / 2, min(y0, y1), -BD + 0.002), (BW / 2, max(y0, y1), 0.0), PWA, bevel=0.0012)
    p.box((-BW / 2, -L / 2 + 0.004, -0.030), (BW / 2, L / 2 - 0.004, 0.0), PWF, bevel=0.0008)
    p.box((-BW / 2 + 0.006, -L / 2 + 0.004, -BD + 0.003), (BW / 2 - 0.006, L / 2 - 0.004, -0.030), PWF)
    # feed: round junction box on the ceiling beside the end, flex into the end cap
    p.cyl((0.0, L / 2 + 0.09, -0.032), (0.0, L / 2 + 0.09, 0.0), 0.034, PWA, segs=32, core=False)   # closed (round 2)
    tube_path(p, smooth_path([(0.0, L / 2 + 0.06, -0.022), (0.0, L / 2 + 0.03, -0.024), (0.0, L / 2 + 0.002, -0.020)]),
              0.0038, PWA, segs=8, core=False)
    p.pop()
    dif = r.part("Diffuser", parent=body, loc=(0.0, 0.0, -BD + 0.004),
                 emitter=dict(slot=E_DIFF, lit=E_COOL, state="lit by day while the power is on (Practical Mains, day only); dark "
                                                  "at night and with the power cut", practical="Mains"),
                 note="Opal prismatic diffuser")
    q = dif
    q.model_frame()
    # U section, 70 wide, from the channel's lower sides down to 82 mm below the ceiling
    n = 10
    outer = [(DW / 2 * math.cos(math.pi * k / n), -0.029 - 0.053 * math.sin(math.pi * k / n)) for k in range(n + 1)]
    inner = [(x * 0.94, -0.029 + (y + 0.029) * 0.93) for x, y in reversed(outer)]
    sec2 = _ccw(outer + inner)
    # the frame's z is model -y: the section (x, z) extrudes from +DL / 2 to -DL / 2
    S.plate(q, sec2, 0.0, DL, E_DIFF, at=S.frame((0.0, DL / 2, 0.0), (1, 0, 0), (0, 0, 1)))
    q.pop()
    r.wear = wear_profile(dust=1.0, chips=0.3, none=("Diffuser",))
    r.lods = True
    r.states = {"lit": dict(desc="On", emit={"Diffuser": True}), "off": dict(desc="Off", emit={"Diffuser": False})}
    battens = [("Consultation", 1.75, 8.25), ("Corridor South", 4.4, 8.8), ("Corridor North", 4.4, 12.2),
               ("Office", 1.75, 10.75), ("Staff Room", 2.4, 13.0), ("Workshop", 7.65, 8.25), ("Stairwell", 6.0, 13.3)]
    r.placements = [dict(instance=f"Day Light {n} Batten", unity_position=(x, 3.0, z), unity_yaw=0.0,
                         builder=f"Level/Lighting/Day/Day Light {n} Batten", replaces="the emitter's renderer")
                    for n, x, z in battens]
    r.checks = {"body": (BW, L), "depth": 0.082, "diffuser": (DW, DL)}
    return r


# ---------------------------------------------------------------- display LED profiles

def led_profile_window():
    L = 2.95
    PWd, PH = 0.017, 0.008
    r = Rig("SM_Fit_LEDProfile_Window_A", "LEDWindow", kind="prop",
            role="Surface aluminium LED profile under the window display pelmet: profile, opal diffuser, end caps, "
                 "clips, feed cable into the pelmet; one per window (west and east)",
            reference=[ref("profile W x H", [PWd, PH], "surface LED profile class 17 x 8 mm (estimate)", "section"),
                       ref("length", L, "LightingPass 'Display Strip' x0 + 0.1 .. x1 - 0.1 = 2.95 m", "length")],
            front=(0, 0, -1))
    r.builder = "LightingPass.BuildDayFittings: 'Display Strip West/East' 2.95 x 0.02 x 0.04 under the pelmet (y 1.95)"
    body = r.part("Body", note="Profile, end caps, clips, cable; pivot at the centre of its top on the pelmet")
    p = body
    p.model_frame()
    # long axis x; width along y (Unity z); hangs down from z = 0
    p.box((-L / 2 + 0.004, -PWd / 2, -PH + 0.001), (L / 2 - 0.004, -PWd / 2 + 0.0015, 0.0), AC)
    p.box((-L / 2 + 0.004, PWd / 2 - 0.0015, -PH + 0.001), (L / 2 - 0.004, PWd / 2, 0.0), AC)
    p.box((-L / 2 + 0.004, -PWd / 2, -0.0012), (L / 2 - 0.004, PWd / 2, 0.0), AC)
    for s_ in (-1, 1):
        p.box((min(s_ * (L / 2 - 0.004), s_ * L / 2), -PWd / 2 - 0.0005, -PH - 0.0005),
              (max(s_ * (L / 2 - 0.004), s_ * L / 2), PWd / 2 + 0.0005, 0.0), PD, bevel=0.0006, core=False)
    for i in range(6):
        x = -L / 2 + 0.1 + i * (L - 0.2) / 5
        p.box((x - 0.006, -PWd / 2 - 0.0012, -0.004), (x + 0.006, PWd / 2 + 0.0012, 0.0), SS, core=False)
    tube_path(p, smooth_path([(-L / 2 - 0.0005, 0.0, -0.004), (-L / 2 - 0.012, 0.0, -0.004), (-L / 2 - 0.016, 0.0, 0.0)]),
              0.002, PD, segs=6, core=False)
    p.pop()
    dif = r.part("Diffuser", parent=body, loc=(0.0, 0.0, -PH + 0.0015),
                 emitter=dict(slot=E_DIFF, lit=E_DISP, state="lit by day while the power is on (Practical Mains, day only)",
                              practical="Mains"), note="Opal diffuser")
    q = dif
    q.model_frame()
    q.box((-L / 2 + 0.004, -PWd / 2 + 0.0015, -PH), (L / 2 - 0.004, PWd / 2 - 0.0015, -0.0012), E_DIFF)
    q.pop()
    r.wear = wear_profile(dust=0.8, chips=0.2, none=("Diffuser",))
    r.lods = True
    r.states = {"lit": dict(desc="On", emit={"Diffuser": True}), "off": dict(desc="Off", emit={"Diffuser": False})}
    r.placements = [dict(instance="Display Strip West", unity_position=(1.675, 1.95, 0.27), unity_yaw=0.0,
                         builder="Level/Lighting/Day/Display Strip West", replaces="the emitter's renderer"),
                    dict(instance="Display Strip East", unity_position=(8.325, 1.95, 0.27), unity_yaw=0.0,
                         builder="Level/Lighting/Day/Display Strip East", replaces="the emitter's renderer")]
    r.checks = {"section": (PWd, PH), "length": L}
    return r


def led_strip_island():
    L = 1.94
    r = Rig("SM_Fit_LEDStrip_Island_A", "LEDIsland", kind="prop",
            role="The island case's LED: the opal diffuser and end caps on the underside of batch 01's stainless profile "
                 "under the south top rail of SM_Case_Island_A (that profile is a solid bar: the emitter goes under it)",
            reference=[ref("length", L, "LightingPass 'Display Strip Island' x 4.03..5.97", "length")], front=(0, 0, -1))
    r.builder = "LightingPass 'Display Strip Island' (4.03, 1.255, 2.822)-(5.97, 1.27, 2.836): inside batch 01's profile"
    body = r.part("Body", note="End caps; pivot at the centre of the diffuser's top, on the profile's underside")
    p = body
    p.model_frame()
    for s_ in (-1, 1):
        p.box((min(s_ * (L / 2 - 0.004), s_ * L / 2), -0.007, -0.002), (max(s_ * (L / 2 - 0.004), s_ * L / 2), 0.007, 0.0),
              PD, bevel=0.0004)
    p.pop()
    dif = r.part("Diffuser", parent=body, emitter=dict(slot=E_DIFF, lit=E_DISP, state="lit by day (Practical Mains, day only)",
                                                       practical="Mains"), note="Opal diffuser strip")
    q = dif
    q.model_frame()
    q.box((-L / 2 + 0.004, -0.006, -0.0015), (L / 2 - 0.004, 0.006, 0.0), E_DIFF)
    q.pop()
    r.wear = None
    r.states = {"lit": dict(desc="On", emit={"Diffuser": True}), "off": dict(desc="Off", emit={"Diffuser": False})}
    r.placements = [dict(instance="Display Strip Island", unity_position=(5.0, 1.255, 2.829), unity_yaw=0.0,
                         builder="Level/Lighting/Day/Display Strip Island",
                         replaces="the emitter's renderer (move it under the profile: integration)")]
    r.checks = {"length": L}
    return r
