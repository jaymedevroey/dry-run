"""Circulation kit of L1: the basement stair with nosings and handrails, the roof access hatch, the fixed ladders
(staff room to hatch, alley to roof) and the light-well grate over the basement window.

Sources (metrics.json `reference`):
  Approved Document K (England, 2013), via designingbuildings.co.uk: private stair rise 150..220, going 220..300, pitch
      <= 42 deg, 2R+G 550..700; utility stair rise 150..190, going 250..400; handrail 900..1000 mm above the pitch
      line, both sides from 1000 mm width, extended 300 mm beyond the top and bottom nosings; nosing contrast, no
      projection over 25 mm; headroom 2 m
  Roof hatch: Staka 900 x 900 mm clear opening, upstand 330 mm, gas springs, two-point closing with a euro cylinder
      (archiexpo catalogue); Gorter RHT: euro cylinder lock with indoor and outdoor operation (NBS Source)
  Fixed ladders: EN ISO 14122-4 (rung pitch 225..300 mm uniform, 400..600 mm clear between stiles, 200 mm toe
      clearance behind rungs, a cage or fall arrester above 3 m of climb, stiles 1.1 m over the arrival): from memory
      of the standard, not looked up in this session (stated in the report)
  Grate: clear gap under 100 mm (the 100 mm sphere of Approved Document K guarding), chosen so a hand, a forearm and
      the batch 08 cutter pass, an elbow does not
"""

import math

from mathutils import Matrix, Vector

from common import A, CS, GL, GV, PD, PM, RG, RM, SS, AL, S, B, plate_at, pipe
import sets

# ---------------------------------------------------------------- stair (JewellerBuilder.BuildStairs)
TOP_Z, BOT_Z, WEST, EAST, N_RISERS = 12.6, 9.5, 5.4, 6.6, 14
GOING = (TOP_Z - BOT_Z) / N_RISERS
RISE = 2.6 / N_RISERS
BASE_Y = -2.6
PCX, PCZ = (WEST + EAST) / 2, (TOP_Z - GOING * 13 + TOP_Z) / 2      # plan centre of the 13 step boxes
RAIL_H = 0.92                    # above the pitch line (AD K 900..1000)
RAIL_R = 0.0212                  # 42.4 mm tube (DN 32)
RAIL_OFF = 0.055 + RAIL_R        # 55 mm clear of the wall (AD K 50..75; 1005 mm between the rails)


def _sl(zu, yu):
    """Unity (z, y) of the stair to its local Blender (y, z)."""
    return (zu - PCZ, yu - BASE_Y)


def stair():
    asm = A.Assembly("SM_Stair_Basement_A", "Stair",
                     role="In-situ concrete basement flight between the stairwell walls: 13 treads to the landing, "
                          "anodised aluminium nosings with contrasting inserts, a landing nosing, raking PVC skirtings, "
                          "42.4 mm galvanised wall handrails both sides on brackets, returned to the wall",
                     kind="architecture", budget=8000,
                     footprint=((WEST - PCX, _sl(TOP_Z - 13 * GOING, 0)[0], 0.0), (EAST - PCX, _sl(TOP_Z, 0)[0], 13 * RISE)),
                     builder="JewellerBuilder.BuildStairs: 13 step boxes x 5.4..6.6, z 9.7214..12.6, rise 0.1857, "
                             "going 0.2214 (14 risers, the last the landing edge)")
    asm.placements = [("Stairs", (PCX, BASE_Y, PCZ), 0.0, "Basement/Step x13 (render), Stair Ramp collider unchanged")]
    fl = asm.part("Flight", kind="architecture", note="concrete flight, solid to the basement floor as the builder's steps")
    fl.frame()
    prof = [_sl(TOP_Z - 13 * GOING, 0.0 + BASE_Y)]
    for k in range(13):          # from the bottom step up
        i = 12 - k
        z_lo, z_hi, top = TOP_Z - (i + 1) * GOING, TOP_Z - i * GOING, -(i + 1) * RISE
        prof.append(_sl(z_lo, top))
        prof.append(_sl(z_hi, top))
    prof.append(_sl(TOP_Z, BASE_Y))
    pts = [(y, z) for y, z in prof]
    # outline in (u=y, v=z) extruded along x; counter-clockwise seen from +x
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = list(reversed(pts))
    plate_at(fl, pts, WEST - PCX, EAST - PCX, CS, (0, 0, 0), (0, 1, 0), (0, 0, 1), chamfer=0.003)
    fl.pop()
    ns = asm.part("Nosings", kind="hero", note="aluminium stair nosings 55 x 30 mm with two contrasting inserts, "
                                               "flush (no projection), 25 mm short of each wall")
    ns.frame()
    edges = [(TOP_Z - (i + 1) * GOING, -(i + 1) * RISE) for i in range(13)] + [(TOP_Z, 0.0)]
    for zu, yu in edges:
        y, z = _sl(zu, yu)
        x0, x1 = WEST - PCX + 0.025, EAST - PCX - 0.025
        ns.box((x0, y - 0.001, z - 0.004), (x1, y + 0.055, z + 0.0008), AL, bevel=0.0012, core=False)
        ns.box((x0, y - 0.001, z - 0.030), (x1, y + 0.002, z - 0.004), AL, bevel=0.0008, core=False)
        for a in (0.012, 0.030):
            ns.box((x0 + 0.01, y + a, z + 0.0008), (x1 - 0.01, y + a + 0.009, z + 0.0014), RG, core=False)
    ns.pop()
    # raking skirtings (100 mm PVC, the back-of-house class) on both walls, following the nosing line
    sk = asm.part("Skirting", kind="architecture", note="raking PVC skirting 100 x 18 on both walls, level returns")
    sk.frame()
    zb, yb = _sl(TOP_Z - 13 * GOING, -13 * RISE)
    zt, yt = _sl(TOP_Z, 0.0)
    for x, sgn in ((WEST - PCX, 1), (EAST - PCX, -1)):
        xa, xb = (x, x + 0.018) if sgn > 0 else (x - 0.018, x)
        # level run on the basement floor to the first riser, then the rake: its foot on the steps' inner corners,
        # its top 100 mm over the nosing line
        sk.box((xa, _sl(9.42, 0)[0], 0.0), (xb, zb, 0.1), "Skirting_Back", bevel=0.002, skip=("-z",), core=False)
        rake = [(zb, 0.0), (zt, 2.6 - RISE), (zt, 2.7), (zb, 2.6 - 13 * RISE + 0.1)]
        plate_at(sk, rake, xa, xb, "Skirting_Back", (0, 0, 0), (0, 1, 0), (0, 0, 1), core=False)
    sk.pop()
    # handrails: 42.4 mm galvanised tube, 920 mm above the pitch line, 300 mm level extensions, returned to the wall
    hr = asm.part("Handrails", kind="hero", note="two wall handrails, 42.4 mm galvanised steel tube on brackets")
    hr.frame()
    slope = RISE / GOING
    for x_wall, sgn, top_ext in ((WEST - PCX, 1, 12.68 - TOP_Z), (EAST - PCX, -1, 0.30)):
        xr = x_wall + sgn * RAIL_OFF
        y_b, z_b = _sl(TOP_Z - 13 * GOING, -13 * RISE)
        y_t, z_t = _sl(TOP_Z, 0.0)
        z_b += RAIL_H
        z_t += RAIL_H
        path = [(x_wall + sgn * 0.002, y_b - 0.30, z_b), (xr - sgn * 0.045, y_b - 0.30, z_b)]
        # quarter bend from the wall return into the rail; centre on the inside of the bend (round 1 put it on the
        # incoming line, which kinked the tube 90 degrees at the joint: the reviewer's pinch)
        path += _arc((xr - sgn * 0.045, y_b - 0.30, z_b), (xr, y_b - 0.30 + 0.045, z_b),
                     (xr - sgn * 0.045, y_b - 0.30 + 0.045, z_b), n=8)
        path += [(xr, y_b - 0.06, z_b)]
        path += _bend((xr, y_b - 0.06, z_b), (xr, y_b, z_b), (xr, y_b + 0.06, z_b + 0.06 * slope), n=8)
        # the top bend's half length fits the level extension before the return (west: 80 mm to the stair door
        # frame); round 1 ran 60 mm past the return's start there and folded the tube back on itself
        hb = min(0.06, top_ext - 0.045 - 0.008)
        path += [(xr, y_t - hb, z_t - hb * slope)]
        path += _bend((xr, y_t - hb, z_t - hb * slope), (xr, y_t, z_t), (xr, y_t + hb, z_t), n=8)
        ye = y_t + top_ext
        if ye - 0.045 > y_t + hb + 1e-4:
            path += [(xr, ye - 0.045, z_t)]
        path += _arc((xr, ye - 0.045, z_t), (xr - sgn * 0.045, ye, z_t), (xr - sgn * 0.045, ye - 0.045, z_t), n=8)
        path += [(x_wall + sgn * 0.002, ye, z_t)]
        pipe(hr, path, RAIL_R, GV, segs=20)
        for y_end in (y_b - 0.30, ye):
            zz = z_b if y_end < 0 else z_t
            hr.cyl((x_wall, y_end, zz), (x_wall + sgn * 0.006, y_end, zz), 0.036, GV, segs=24, core=False)
        for t in (0.12, 0.5, 0.88):
            yy = y_b + (y_t - y_b) * t
            zz = z_b + (z_t - z_b) * t
            hr.cyl((x_wall, yy, zz - 0.075), (x_wall + sgn * 0.006, yy, zz - 0.075), 0.035, GV, segs=24, core=False)
            hr.cyl((x_wall + sgn * 0.006, yy, zz - 0.075), (xr, yy, zz - 0.075), 0.008, GV, segs=12, core=False)
            hr.cyl((xr, yy, zz - 0.075), (xr, yy, zz - RAIL_R - 0.004), 0.008, GV, segs=12, core=False)
            hr.box((xr - 0.012, yy - 0.025, zz - RAIL_R - 0.006), (xr + 0.012, yy + 0.025, zz - RAIL_R + 0.002), GV,
                   bevel=0.002, core=False)
    hr.pop()
    asm.reference += [
        dict(what="rise", model_m=RISE, ref_m=(0.150, 0.220), source="AD K private stair 150..220 (utility 150..190: within)"),
        dict(what="going", model_m=GOING, ref_m=(0.220, 0.300), source="AD K private stair 220..300 (utility 250..400: NOT met)"),
        dict(what="pitch deg", model_m=math.degrees(math.atan(RISE / GOING)), ref_m=(0.0, 42.0), source="AD K private stair max 42"),
        dict(what="2R+G", model_m=2 * RISE + GOING, ref_m=(0.55, 0.70), source="AD K 550..700"),
        dict(what="handrail height above pitch line", model_m=RAIL_H, ref_m=(0.90, 1.00), source="AD K 900..1000"),
        dict(what="handrail clearance to wall", model_m=RAIL_OFF - RAIL_R, ref_m=(0.050, 0.075), source="AD K 50..75"),
        dict(what="clear width between handrails", model_m=(EAST - WEST) - 2 * (RAIL_OFF + RAIL_R), ref_m=(1.0, 9.0),
             source="AD K 1000 between handrails"),
        dict(what="handrail extension beyond nosing (east; west stops at the stair door frame)", model_m=0.30,
             ref_m=(0.30, 9.0), source="AD K at least 300"),
    ]
    asm.notes += [
        "Stair category: the builder's geometry (rise 185.7, going 221.4, 40.0 deg, 14 risers in one flight) meets AD K's "
        "private stair and the utility stair's rise, not its 250 mm going: an old building's stair, kept as built.",
        "West handrail extension stops at z 12.68 and returns to the wall: the stair door's frame starts at 12.75.",
        "No stringers: an in-situ concrete flight cast between two walls has none; the raking skirting is the wall string.",
    ]
    asm.integration += [
        "Replaces the 13 render boxes 'Step' under Basement (keep the Stair Ramp collider). Root at the plan centre of "
        f"the step boxes on the basement floor, Unity ({PCX}, {BASE_Y}, {PCZ:.4f}), yaw 0; the flight meets the step "
        "boxes exactly; the landing nosing sits on the Stair Landing slab's edge (z 12.6, y 0).",
        "Handrails, skirtings and nosings render only (no collider); the handrail stands 81 mm off each wall.",
    ]
    asm.front = Vector((0, -1, 0))
    asm.sides = [("top", Vector((0, 1, 0)))]

    def wear(part, pt, n, conv):
        x, y, z = pt
        r = g = b = 0.0
        mid = max(0.0, 1.0 - abs(x) / 0.45)
        if part == "Nosings":
            r = 0.6 * mid
            g = 0.4 * mid
        elif part == "Flight":
            if n.z > 0.7:
                r = 0.35 * mid
                b = 0.6 * (1.0 - mid)            # dust where nobody treads, at the walls
            if conv > 0.3:
                r = max(r, 0.4)
        elif part == "Handrails":
            if n.z > 0.3:
                g = 0.8
        elif part == "Skirting":
            r = 0.45 if z - (y + 0.0) * 0 < 0.06 else 0.1   # scuffed by feet along its bottom edge
        return (r, g, b)
    asm.wear = wear
    return asm


def _arc(p0, p1, c, n=5):
    """Quarter arc from p0 to p1 round centre c (all in one horizontal plane)."""
    c = Vector(c)
    a = Vector(p0) - c
    b = Vector(p1) - c
    out = []
    for k in range(1, n):
        t = k / n
        v = (a * math.cos(t * math.pi / 2) + b * math.sin(t * math.pi / 2))
        out.append(tuple(c + v))
    out.append(tuple(p1))
    return out


def _bend(p0, p1, p2, n=4):
    """Quadratic blend through a corner p1 (a bent tube)."""
    p0, p1, p2 = Vector(p0), Vector(p1), Vector(p2)
    out = []
    for k in range(1, n):
        t = k / n
        out.append(tuple((1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2))
    return out


# ---------------------------------------------------------------- roof hatch
HX0, HX1, HZ0, HZ1 = 0.3, 1.2, 12.6, 13.5      # ceiling hole (JewellerBuilder Staff Room ceilingHole)
ROOF_Y = 3.2
UPSTAND = 0.33                                  # Staka 900 x 900: upstand 330 mm
KERB_T = 0.04
LID_T = 0.07
HINGE = (0.25, ROOF_Y, 13.05)                   # builder Hatch Lid hinge (Unity)
AJAR_DEG = 8.0                                  # left unlatched by day: lid off its seal on the struts' first travel


def _h(xu, yu, zu):
    """Unity to hatch assembly coordinates (root at the builder's hinge)."""
    return (xu - HINGE[0], zu - HINGE[2], yu - HINGE[1])


def hatch():
    asm = A.Assembly("SM_Roof_Hatch_A", "Hatch",
                     role="Roof access hatch, 900 x 900 mm clear: insulated stainless upstand on the slab with the "
                          "membrane turned up and clamped, insulated lid on two gas struts, two-point latch with an "
                          "inside lever and a euro cylinder on the roof side, ceiling trim and grab handles",
                     kind="hero", budget=8000,
                     footprint=(_h(0.25, ROOF_Y, 12.55), _h(1.25, ROOF_Y + UPSTAND + 0.006 + LID_T + 0.006, 13.55)),
                     builder="Staff Room ceilingHole (0.3, 12.6, 0.9 x 0.9) and Traversals/Roof Hatch/Hatch Lid "
                             "(hinge (0.25, 3.2, 13.05), leaf 1.0 x 0.06 x 1.0, axis z, 90 deg)")
    asm.placements = [("Roof Hatch", HINGE, 0.0, "Traversals/Roof Hatch/Hatch Lid root")]
    kb = asm.part("Upstand", kind="architecture", note="double-skin stainless upstand 330 mm, 40 mm walls, on the slab")
    kb.frame()
    ox0, ox1, oz0, oz1 = HX0 - KERB_T, HX1 + KERB_T, HZ0 - KERB_T, HZ1 + KERB_T
    top = ROOF_Y + UPSTAND
    for mn, mx in (((ox0, ROOF_Y, oz0), (HX0, top, oz1)), ((HX1, ROOF_Y, oz0), (ox1, top, oz1)),
                   ((HX0, ROOF_Y, oz0), (HX1, top, HZ0)), ((HX0, ROOF_Y, HZ1), (HX1, top, oz1))):
        kb.box(_h(*mn), _h(*mx), SS, bevel=0.0015, skip=("-z",))
    # EPDM seal on the upstand's top edge
    for mn, mx in (((ox0 + 0.005, top, oz0 + 0.005), (HX0 - 0.005, top + 0.006, oz1 - 0.005)),
                   ((HX1 + 0.005, top, oz0 + 0.005), (ox1 - 0.005, top + 0.006, oz1 - 0.005)),
                   ((HX0 - 0.005, top, oz0 + 0.005), (HX1 + 0.005, top + 0.006, HZ0 - 0.005)),
                   ((HX0 - 0.005, top, HZ1 + 0.005), (HX1 + 0.005, top + 0.006, oz1 - 0.005))):
        kb.box(_h(*mn), _h(*mx), RG, core=False)
    # latch keeps on the upstand's east face (two-point closing), the hinge leaves on the west
    for zz in (12.78, 13.32):
        kb.box(_h(ox1, top - 0.06, zz - 0.02), _h(ox1 + 0.006, top - 0.01, zz + 0.02), SS, core=False)
        kb.box(_h(ox0 - 0.005, top - 0.05, zz - 0.06), _h(ox0, top, zz + 0.06), SS, core=False)
    kb.pop()
    mb = asm.part("Flashing", kind="architecture", note="bitumen membrane upturn 150 mm with an angle fillet, "
                                                        "aluminium termination bar and sealant")
    mb.frame()
    up = 0.15
    for (a0, a1, b0, b1, ax) in ((ox0 - 0.004, ox1 + 0.004, oz0 - 0.004, oz0, "z"), (ox0 - 0.004, ox1 + 0.004, oz1, oz1 + 0.004, "z"),
                                 (ox0 - 0.004, ox0, oz0, oz1, "x"), (ox1, ox1 + 0.004, oz0, oz1, "x")):
        mb.box(_h(a0, ROOF_Y, b0), _h(a1, ROOF_Y + up, b1), RM, core=False)
    # lap on the roof (3 mm) round the upstand, and the 50 mm fillet
    mb.box(_h(ox0 - 0.15, ROOF_Y, oz0 - 0.15), _h(ox1 + 0.15, ROOF_Y + 0.003, oz0 - 0.004), RM, skip=("-z",), core=False)
    mb.box(_h(ox0 - 0.15, ROOF_Y, oz1 + 0.004), _h(ox1 + 0.15, ROOF_Y + 0.003, oz1 + 0.15), RM, skip=("-z",), core=False)
    mb.box(_h(ox0 - 0.15, ROOF_Y, oz0 - 0.004), _h(ox0 - 0.004, ROOF_Y + 0.003, oz1 + 0.004), RM, skip=("-z",), core=False)
    mb.box(_h(ox1 + 0.004, ROOF_Y, oz0 - 0.004), _h(ox1 + 0.15, ROOF_Y + 0.003, oz1 + 0.004), RM, skip=("-z",), core=False)
    for (a0, a1, b0, b1) in ((ox0 - 0.004, ox1 + 0.004, oz0 - 0.009, oz0 - 0.004), (ox0 - 0.004, ox1 + 0.004, oz1 + 0.004, oz1 + 0.009),
                             (ox0 - 0.009, ox0 - 0.004, oz0 - 0.004, oz1 + 0.004), (ox1 + 0.004, ox1 + 0.009, oz0 - 0.004, oz1 + 0.004)):
        mb.box(_h(a0, ROOF_Y + up - 0.035, b0), _h(a1, ROOF_Y + up - 0.005, b1), AL, bevel=0.001, core=False)
        mb.box(_h(a0, ROOF_Y + up - 0.005, b0), _h(a1, ROOF_Y + up + 0.003, b1), PM, bevel=0.002, core=False)
    mb.pop()
    tr = asm.part("Ceiling_Trim", kind="architecture", note="painted steel trim round the hole on the staff room ceiling")
    tr.frame()
    for mn, mx in (((HX0 - 0.05, 2.995, HZ0 - 0.05), (HX1 + 0.05, 3.0, HZ0)), ((HX0 - 0.05, 2.995, HZ1), (HX1 + 0.05, 3.0, HZ1 + 0.05)),
                   ((HX0 - 0.05, 2.995, HZ0), (HX0, 3.0, HZ1)), ((HX1, 2.995, HZ0), (HX1 + 0.05, 3.0, HZ1))):
        tr.box(_h(*mn), _h(*mx), "Cornice", bevel=0.001, core=False)
    tr.pop()
    gh = asm.part("Grab_Handles", kind="hero", note="two galvanised grab handles inside the upstand, north and south")
    gh.frame()
    for zw, s_ in ((HZ0, 1), (HZ1, -1)):
        x0, x1 = 0.55, 0.95
        y = 3.32
        pts = [(x0, zw, y), (x0, zw + s_ * 0.07, y), (x1, zw + s_ * 0.07, y), (x1, zw, y)]
        path = [_h(px, py, pz) for px, pz, py in pts]
        S.sweep(gh, path, S.circle(0.0135, 14), GV, core=False)
    gh.pop()
    # the lid: its pivot on the hinge line at the upstand's top, west edge
    lid_piv = _h(HINGE[0], top, HINGE[2])
    lid = asm.part("Lid", loc=lid_piv, kind="hero",
                   motion=dict(kind="rotate", axis=(0, 1, 0), range=(0, -90), unit="deg"),
                   note="insulated stainless lid 1000 x 1000 x 70 with a 30 mm skirt, three hinges on the west edge")
    lid.frame()
    lx0, lx1, lz0, lz1 = 0.25, 1.25, 12.55, 13.55
    ly0, ly1 = top + 0.006, top + 0.006 + LID_T
    lid.box(_h(lx0, ly0, lz0), _h(lx1, ly1, lz1), SS, bevel=0.003)
    lid.box(_h(lx0 + 0.15, ly1, lz0 + 0.15), _h(lx1 - 0.15, ly1 + 0.006, lz1 - 0.15), SS, bevel=0.004)   # domed panel
    for mn, mx in (((lx0, ly0 - 0.03, lz0), (lx1, ly0, lz0 + 0.004)), ((lx0, ly0 - 0.03, lz1 - 0.004), (lx1, ly0, lz1)),
                   ((lx1 - 0.004, ly0 - 0.03, lz0), (lx1, ly0, lz1))):
        lid.box(_h(*mn), _h(*mx), SS, bevel=0.0008)
    for zz in (12.62, 13.05, 13.48):
        lid.cyl(_h(lx0 - 0.004, top + 0.006, zz - 0.04), _h(lx0 - 0.004, top + 0.006, zz + 0.04), 0.009, SS, segs=12, core=False)
    # roof-side euro cylinder in the east skirt (the pick target) with its rose
    lid.cyl(_h(lx1, ly0 - 0.015, 13.05), _h(lx1 + 0.008, ly0 - 0.015, 13.05), 0.022, SS, segs=28, core=False)
    lid.cyl(_h(lx1 + 0.008, ly0 - 0.015, 13.05), _h(lx1 + 0.011, ly0 - 0.015, 13.05), 0.0085, SS, segs=18, core=False)
    lid.box(_h(lx1 + 0.0105, ly0 - 0.027, 13.0489), _h(lx1 + 0.0115, ly0 - 0.009, 13.0511), PD, core=False)
    # inside: lever handle operating the two-point latch
    lid.box(_h(1.08, ly0 - 0.004, 12.9), _h(1.16, ly0, 13.2), SS, core=False)
    lid.pop()
    lever = asm.part("Inside_Lever", parent=lid, loc=(Vector(_h(1.12, ly0 - 0.004, 13.05)) - Vector(lid_piv)), kind="hero",
                     motion=dict(kind="rotate", axis=(0, 0, 1), range=(0, 60), unit="deg"),
                     note="inside lever of the two-point latch: turns 60 degrees to withdraw both bolts")
    lever.frame()
    lc = _h(1.12, ly0 - 0.004, 13.05)
    lever.cyl(lc, (lc[0], lc[1], lc[2] - 0.02), 0.012, SS, segs=16, core=False)
    lever.box((lc[0] - 0.01, lc[1] - 0.16, lc[2] - 0.035), (lc[0] + 0.01, lc[1] + 0.01, lc[2] - 0.02), SS, bevel=0.003, core=False)
    lever.pop()
    for k, zz in enumerate((12.78, 13.32)):
        bp = Vector(_h(lx1 - 0.004, top - 0.035, zz)) - Vector(lid_piv)
        bl = asm.part(f"Latch_Bolt_{k}", parent=lid, loc=bp, kind="hero",
                      motion=dict(kind="slide", axis=(1, 0, 0), range=(0.0, -0.025), unit="m"),
                      note="latch bolt hooking under the keep on the upstand (thrown when locked)")
        bl.frame()
        bl.box(_h(lx1 - 0.004, top - 0.045, zz - 0.012), _h(lx1 + 0.012, top - 0.025, zz + 0.012), SS, bevel=0.002, core=False)
        bl.pop()
    # gas struts: body pivoted on the upstand's inside, rod pivoted on the lid; the pose aims them at each other
    asm.struts = []
    for k, zz in enumerate((HZ0 + 0.03, HZ1 - 0.03)):
        pb = Vector(_h(HX0 + 0.10, top - 0.30, zz))      # lower pivot on the upstand
        pl_ = Vector(_h(HX0 + 0.25, ly0 - 0.02, zz))     # upper pivot on the lid
        body = asm.part(f"Strut_Body_{k}", loc=pb, kind="hero",
                        motion=dict(kind="aim", axis=(1, 0, 0), at=f"Strut_Rod_{k}", unit="look-at"),
                        note="gas strut cylinder, 22 mm, 250 mm, pivoted on the upstand; aims at its rod's pivot")
        rod = asm.part(f"Strut_Rod_{k}", parent=lid, loc=pl_ - Vector(lid_piv), kind="hero",
                       motion=dict(kind="aim", axis=(-1, 0, 0), at=f"Strut_Body_{k}", unit="look-at"),
                       note="gas strut rod, 10 mm, pivoted under the lid; aims at the cylinder's pivot")
        L = (pl_ - pb).length
        d = (pl_ - pb).normalized()
        # authored along local +x from each pivot, then rotated to the closed direction
        body.frame()
        rot_b = d.to_track_quat("X", "Z").to_matrix().to_4x4()
        body.push(Matrix.Translation(pb) @ rot_b)
        body.cyl((0, 0, 0), (0.30, 0, 0), 0.011, GV, segs=16, core=False)
        body.cyl((-0.012, 0, 0), (0.0, 0, 0), 0.006, PD, segs=10, core=False)
        body.pop()
        body.pop()
        rod.frame()
        rod.push(Matrix.Translation(pl_) @ rot_b)
        rod.cyl((-0.32, 0, 0), (0, 0, 0), 0.005, SS, segs=12, core=False)
        rod.cyl((0, 0, 0), (0.012, 0, 0), 0.006, PD, segs=10, core=False)
        rod.pop()
        rod.pop()
        asm.struts.append((body, rod))
    # roof-side lever on the lid, on a spindle to the two-point latch beside the cylinder: lying along the east edge
    # (north-south) when locked, turned 90 degrees to point into the lid when unlocked, so the latch state reads from
    # the roof (a closed hatch otherwise looks the same locked or not)
    hc = _h(1.16, ly1, 13.05)
    hl = asm.part("Outside_Lever", parent=lid, loc=Vector(hc) - Vector(lid_piv), kind="hero",
                  motion=dict(kind="rotate", axis=(0, 0, 1), range=(0, 90), unit="deg"),
                  note="roof-side lever on the latch spindle, black nylon-coated, 180 mm: along the edge = locked, "
                       "turned 90 degrees into the lid = unlocked; the cylinder in the east skirt locks it")
    hl.frame()
    hl.cyl(hc, (hc[0], hc[1], hc[2] + 0.006), 0.026, SS, segs=24, core=False)
    hl.cyl((hc[0], hc[1], hc[2] + 0.006), (hc[0], hc[1], hc[2] + 0.02), 0.011, PD, segs=16, core=False)
    # nylon-coated (black) lever, 180 mm: dark on the stainless lid, so its direction reads from the roof
    hl.box((hc[0] - 0.013, hc[1] - 0.018, hc[2] + 0.02), (hc[0] + 0.013, hc[1] + 0.18, hc[2] + 0.034), PD, bevel=0.004,
           core=False)
    hl.pop()
    asm.group("Lid", ["Closed", "Ajar", "Open"], "Closed")
    asm.group("Latch", ["Locked", "Unlocked"], "Locked")

    def lid_pose(deg):
        def f(a):
            A.move(a.get("Lid"), axis=(0, 1, 0), deg=-deg)
            _aim_struts(a)
        return f

    asm.poses[("Lid", "Open")] = lid_pose(88)
    asm.poses[("Lid", "Ajar")] = lid_pose(AJAR_DEG)
    asm.poses[("Lid", "Closed")] = lambda a: _aim_struts(a)
    asm.poses[("Latch", "Unlocked")] = lambda a: (A.move(a.get("Inside_Lever"), axis=(0, 0, 1), deg=60),
                                                  A.move(a.get("Outside_Lever"), axis=(0, 0, 1), deg=90),
                                                  [A.move(a.get(f"Latch_Bolt_{k}"), translate=(-0.025, 0, 0)) for k in (0, 1)])
    # strut reach through the swing (the rod slides in the 300 mm body; 320 mm rod): pivot distance per lid angle
    pb_ = Vector(_h(HX0 + 0.10, top - 0.30, HZ0 + 0.03))
    pl0 = Vector(_h(HX0 + 0.25, ly0 - 0.02, HZ0 + 0.03)) - Vector(lid_piv)
    reach = {}
    for deg in (0, AJAR_DEG, 30, 60, 88):
        r = Matrix.Rotation(math.radians(-deg), 3, (0, 1, 0)) @ pl0 + Vector(lid_piv)
        reach[deg] = round((r - pb_).length, 3)
    asm.notes += [f"Gas strut pivot distance by lid angle (deg: m) {reach}; body 0.30 + rod 0.32 = 0.62 m fully "
                  "extended, rod 0.32 m: the rod stays in the body at every angle (closed 3 mm short of the body's "
                  f"pivot, open 88 degrees {(0.62 - reach[88]) * 1000:.0f} mm still inside)."]
    asm.empty("Contact_Reed", _h(HX1, top - 0.02, 13.30), note="batch 04: surface reed contact on the upstand's inside "
              "face, east (latch) side, 20 mm under the top; magnet on the lid's skirt above it")
    asm.empty("Contact_Magnet", Vector(_h(HX1 - 0.004, ly0 - 0.01, 13.30)) - Vector(lid_piv), parent=lid,
              note="batch 04: the contact magnet, on the lid")
    asm.empty("Cylinder_Face", _h(lx1 + 0.011, ly0 - 0.015, 13.05), note="pick target on the roof side")
    asm.reference += [
        dict(what="clear opening", model_m=HX1 - HX0, ref_m=0.900, source="Staka roof hatch 900 x 900 mm clear"),
        dict(what="upstand height", model_m=UPSTAND, ref_m=0.330, source="Staka roof hatch upstand 330 mm"),
        dict(what="closed height above the deck", model_m=UPSTAND + 0.006 + LID_T, ref_m=0.375,
             source="Gorter RHT standard closed height 375 mm (another maker: 9 percent over, see notes)"),
        dict(what="membrane upturn", model_m=0.15, ref_m=0.15, source="150 mm upstand of a flat-roof membrane (trade "
             "practice, not looked up in this session)"),
    ]
    asm.notes += ["Closed height 406 mm follows the Staka upstand (330) plus a 70 mm lid; Gorter's 375 mm is a different "
                  "maker's figure and is listed for comparison, not matched."]
    asm.integration += [
        "LEVEL CHANGE: the lid sits on a 330 mm upstand, not flush on the roof. Hatch Lid hinge (0.25, 3.2, 13.05) moves "
        "up to (0.25, 3.536, 13.05) and its leaf box becomes 1.0 x 0.07 x 1.0 above it; the Roof Hatch link's roof "
        "waypoints step over the upstand (first point at roof level unchanged, add one at y 3.6 over the upstand).",
        "The upstand stands on the slab round the 0.9 m hole (outer 0.98 x 0.98): add a box collider for it on the "
        "roof (x 0.26..1.24, y 3.2..3.53, z 12.56..13.54) or the roof walk passes through it.",
        "Root at the builder's hinge (0.25, 3.2, 13.05), yaw 0; the Lid part's pivot is the real hinge line "
        "(0, 0.336 up, 0 in the root). States: Lid Closed / Open (-88 deg about Unity z; the struts aim at each "
        "other with a LookAt on Strut_Body_k and Strut_Rod_k); Latch Locked / Unlocked (lever 60 deg, bolts 25 mm).",
        "Contact for batch 04: Contact_Reed and Contact_Magnet (replaces SecurityPass 'Roof Hatch Contact' at the "
        "ceiling, which no reed switch could reach).",
    ]
    asm.front = Vector((1, 0, 0))
    asm.sides = [("below", Vector((0, 0, -1)))]

    def wear(part, pt, n, conv):
        x, y, z = pt
        r = g = b = 0.0
        if part == "Upstand":
            if z > UPSTAND - 0.01 and conv > 0.2:
                r = 0.6            # the rim, scuffed by knees and boots
            b = 0.4 if z < 0.2 else 0.15
        elif part == "Lid":
            b = 0.55 if n.z > 0.5 else 0.25
            if conv > 0.3:
                r = 0.25
        elif part in ("Inside_Lever", "Grab_Handles"):
            g = 0.8
        elif part == "Flashing":
            b = 0.6
        return (r, g, b)
    asm.wear = wear
    return asm


def _aim_struts(a):
    import bpy
    bpy.context.view_layer.update()
    for body, rod in a.struts:
        pb = body.obj.matrix_world.translation
        pr = rod.obj.matrix_world.translation
        # rest directions were authored along the closed line; rotate each part so it points at the other pivot
        for part, frm, to in ((body, pb, pr), (rod, pr, pb)):
            part.obj.matrix_basis = part.rest.copy()
            bpy.context.view_layer.update()
            cur = part.obj.matrix_world.to_3x3()
            rest_dir = (cur @ _rest_axis(part)).normalized()
            want = (to - frm).normalized()
            q = rest_dir.rotation_difference(want)
            mw = part.obj.matrix_world.copy()
            new = Matrix.Translation(mw.translation) @ q.to_matrix().to_4x4() @ mw.to_3x3().to_4x4()
            part.obj.matrix_world = new
        bpy.context.view_layer.update()


def _rest_axis(part):
    """Direction (in the part's local frame) from its pivot to the other pivot in the rest pose."""
    a = part.asm
    k = part.short[-1]
    other = a.get(("Strut_Rod_" if "Body" in part.short else "Strut_Body_") + k)
    d = other.root_matrix.translation - part.root_matrix.translation
    return (part.root_matrix.to_3x3().inverted() @ d).normalized()


# ---------------------------------------------------------------- fixed ladders

def _ladder(m, x0, x1, base, top, z_wall, sgn, rung_pitch, rungs, stile=(0.012, 0.065), rung_r=0.0125, toe=0.20,
            brackets=(), slot=GV, core=False, back=0.025):
    """A fixed steel ladder against a wall plane y = z_wall (Blender y), standing off towards sgn: flat-bar stiles,
    round rungs at toe clearance, wall brackets. Coordinates already in the assembly frame (x along the wall)."""
    yr = z_wall + sgn * (toe + rung_r)
    ys0, ys1 = sorted((yr - sgn * back, yr + sgn * (stile[1] - back)))
    for xa in (x0, x1 - stile[0]):
        m.box((xa, ys0, base), (xa + stile[0], ys1, top), slot, bevel=0.0012, core=core, skip=("-z",) if base <= 0.0 else ())
    for k in range(rungs):
        z = base + rung_pitch * (k + 1)
        m.cyl((x0 + stile[0], yr, z), (x1 - stile[0], yr, z), rung_r, slot, segs=14, core=False)
    for zb in brackets:
        for xa in (x0, x1 - stile[0]):
            ya, yb = sorted((z_wall, ys0 if sgn > 0 else ys1))
            m.box((xa, ya, zb - 0.03), (xa + 0.008, yb, zb + 0.03), slot, bevel=0.001, core=False)
            m.box((xa - 0.02, z_wall if sgn > 0 else z_wall - 0.008, zb - 0.05),
                  (xa + 0.028, z_wall + 0.008 if sgn > 0 else z_wall, zb + 0.05), slot, bevel=0.0015, core=False)
            for dz in (-0.03, 0.03):
                yy = z_wall + sgn * 0.008
                m.cyl((xa + 0.004, yy, zb + dz), (xa + 0.004, yy + sgn * 0.006, zb + dz), 0.007, slot, segs=6, core=False)


def ladder_hatch():
    # builder box x 0.1..0.16, y 0..3.0, z 12.8..13.3 (the TraversalEnd handle on the west wall)
    asm = A.Assembly("SM_Ladder_Hatch_A", "LadH",
                     role="Fixed galvanised steel ladder from the staff room floor into the hatch: 12 x 65 mm flat "
                          "stiles, 25 mm rungs at 250 mm, 200 mm toe clearance, wall brackets, stiles carried up the "
                          "upstand's inside", kind="prop", budget=3000,
                     footprint=None, builder="JewellerBuilder 'Hatch Ladder' box x 0.1..0.16 (TraversalEnd handle)")
    root = (0.13, 0.0, 13.05)
    asm.placements = [("Hatch Ladder", root, 0.0, "Traversals/Roof Hatch/Hatch Ladder (the box stays as the handle)")]
    m = asm.part("Ladder", kind="architecture", note="stiles, rungs, brackets")
    m.frame()
    # in the assembly frame: x = Unity x - 0.13 (towards the room), y = Unity z - 13.05 (along the wall), z = up
    # build in a ladder frame (x along the wall) then rotate: the wall is the plane x = -0.03 here
    m.push(Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))))
    _ladder(m, -0.25, 0.25, 0.0, ROOF_Y + 0.29, -0.03, 1, 0.25, 13, brackets=(0.6, 1.6, 2.6), back=0.0115)
    m.pop()
    m.pop()
    asm.reference += [
        dict(what="rung pitch", model_m=0.25, ref_m=(0.225, 0.300), source="EN ISO 14122-4 (from memory, see notes)"),
        dict(what="clear width between stiles", model_m=0.5 - 0.024, ref_m=(0.40, 0.60), source="EN ISO 14122-4"),
        dict(what="toe clearance behind rungs", model_m=0.20, ref_m=(0.20, 9.0), source="EN ISO 14122-4"),
    ]
    asm.notes += ["EN ISO 14122-4 figures are from memory of the standard, not looked up in this session.",
                  "Climb 3.2 m to the roof: the standard asks a cage or fall arrester above 3 m and stiles 1.1 m over "
                  "the arrival; through a hatch neither fits a closing lid, so the grab handles inside the upstand "
                  "stand in for the stile extension (common practice; a telescopic safety post would be the "
                  "compliant extra)."]
    asm.integration += ["Render only beside the builder's 'Hatch Ladder' box (x 0.1..0.16): the rungs stand 200 mm off "
                        "the wall (toe clearance), so the model reaches x 0.36; the box stays as the TraversalEnd "
                        "handle and should be made invisible (renderer off)."]
    asm.front = Vector((1, 0, 0))

    def wear(part, pt, n, conv):
        x, y, z = pt
        g = 0.7 if (n.z > 0.3 and abs(y) < 0.2) else 0.0
        r = 0.3 if z < 0.4 else 0.0
        return (r, g, 0.2 if z < 0.15 else 0.0)
    asm.wear = wear
    return asm


PARAPET = 3.7


def ladder_roof():
    # builder: 'Ladder' x 1.55..2.05, y 0.2..3.9, z 14.1..14.16; 'Ladder Top' on the parapet x 1.5..2.1, y 3.7..3.82
    asm = A.Assembly("SM_Ladder_Roof_A", "LadR",
                     role="Fixed galvanised ladder from the alley to the roof: flat stiles, rungs at 250 mm, wall "
                          "brackets, a hoop cage from 2.4 m, goose-neck stiles over the parapet to the roof",
                     kind="architecture", budget=8000, footprint=None,
                     builder="JewellerBuilder 'Roof Ladder' boxes (TraversalEnd handles)")
    root = (1.8, 0.0, 14.1)
    asm.placements = [("Roof Ladder", root, 0.0, "Traversals/Roof Ladder (the boxes stay as handles)")]
    m = asm.part("Ladder", kind="architecture", note="stiles, rungs, brackets")
    m.frame()
    # assembly frame: x = Unity x - 1.8, y = Unity z - 14.1 (wall face y = 0, alley +y), z = Unity y
    _ladder(m, -0.25, 0.25, 0.0, PARAPET + 0.05, 0.0, 1, 0.25, 14, brackets=(0.7, 1.9, 3.1))
    m.pop()
    gn = asm.part("Goose_Neck", kind="architecture", note="stiles bent over the parapet coping and down to the roof")
    gn.frame()
    yr = 0.2125
    for xa in (-0.25, 0.25 - 0.012):
        top = PARAPET + 1.1
        path = [(xa + 0.006, yr + 0.02, PARAPET + 0.05), (xa + 0.006, yr + 0.02, top - 0.25)]
        path += _bend((xa + 0.006, yr + 0.02, top - 0.25), (xa + 0.006, yr + 0.02, top), (xa + 0.006, yr - 0.25, top), n=16)
        path += [(xa + 0.006, -0.40, top)]
        path += _bend((xa + 0.006, -0.40, top), (xa + 0.006, -0.62, top), (xa + 0.006, -0.62, top - 0.22), n=16)
        path += [(xa + 0.006, -0.62, 3.2 - 0.0 + 0.0)]
        pipe(gn, path, 0.019, GV, segs=16)
        gn.box((xa - 0.02, -0.66, 3.2), (xa + 0.032, -0.58, 3.206), GV, core=False, skip=("-z",))
    gn.pop()
    cg = asm.part("Cage", kind="architecture", note="hoop cage: hoops every 0.75 m from 2.4 m, five vertical bars")
    cg.frame()
    yr = 0.2125
    R0 = 0.36
    yc = yr + 0.38
    hoops = (2.4, 3.15, 3.9)
    for zh in hoops:
        pts = []
        for k in range(17):
            a = math.pi * k / 16
            pts.append((-R0 * math.cos(a) * 1.0, yc + R0 * math.sin(a) * 0.0 + (R0 * math.sin(a)), zh))
        pts = [(-0.25, yr, zh)] + [(R0 * math.cos(math.pi - math.pi * k / 16), yc + R0 * math.sin(math.pi * k / 16) - R0 * 0.0, zh) for k in range(17)] + [(0.25, yr, zh)]
        S.sweep(cg, [(p[0], p[1], p[2]) for p in pts], S.rect(0.008, 0.05), GV, core=False)
    for k in range(5):
        a = math.pi * (k + 0.5) / 5
        x, y = R0 * math.cos(a), yc + R0 * math.sin(a)
        cg.box((x - 0.025, y - 0.004, hoops[0] - 0.03), (x + 0.025, y + 0.004, hoops[-1] + 0.03), GV, bevel=0.001, core=False)
    cg.pop()
    asm.reference += [
        dict(what="rung pitch", model_m=0.25, ref_m=(0.225, 0.300), source="EN ISO 14122-4 (from memory)"),
        dict(what="clear width between stiles", model_m=0.476, ref_m=(0.40, 0.60), source="EN ISO 14122-4"),
        dict(what="stile extension over the arrival (parapet top)", model_m=1.1, ref_m=1.1, source="EN ISO 14122-4"),
        dict(what="cage start above the base", model_m=2.4, ref_m=(2.2, 3.0), source="EN ISO 14122-4"),
    ]
    asm.notes += ["No anti-climb guard at the foot: a real owner would fit a lockable one; the game's ladder is free to "
                  "climb (a gameplay call, listed in the report)."]
    asm.integration += ["Render only round the builder's 'Ladder' and 'Ladder Top' boxes (keep them as TraversalEnd "
                        "handles, renderer off). The cage's hoops reach 0.95 m into the alley (z 15.05): the climb "
                        "waypoints (z 14.5) run inside it. Goose-neck stiles rise 1.1 m over the parapet (y 4.8) and "
                        "land on the roof at z 13.48: the roof waypoint (1.8, 3.2, 13.4) is between them."]
    asm.front = Vector((0, 1, 0))

    def wear(part, pt, n, conv):
        x, y, z = pt
        g = 0.7 if (part == "Ladder" and n.z > 0.3 and abs(x) < 0.2) else 0.0
        b = 0.7 * max(0.0, 1.0 - z / 0.5)
        if part == "Goose_Neck" and z > PARAPET + 0.6:
            g = 0.5
        return (0.25 * conv, g, b)
    asm.wear = wear
    return asm


# ---------------------------------------------------------------- light-well grate
WX0, WX1, WZ0, WZ1 = 7.6, 9.1, 14.1, 15.0     # alley slab hole
GHINGE = (8.35, 0.0, 15.05)                    # builder Well Grate hinge
PITCH, BAR_T, BAR_D = 0.034, 0.003, 0.030      # welded grating 30 x 3 bearing bars at 34 mm (31 mm clear)
CROSS = 0.100                                  # twisted square cross bars at 100 mm, flush with the top
STAPLE_X = 8.35


def _g(xu, yu, zu):
    return (xu - GHINGE[0], zu - GHINGE[2], yu - GHINGE[1])


def grate():
    asm = A.Assembly("SM_LightWell_Grate_A", "Grate",
                     role="Light-well grate over the basement window: galvanised angle frame cast into the paving, a "
                          "hinged welded walkway grating (30 x 3 bearing bars at 34 mm, 31 mm clear, twisted square "
                          "cross bars at 100 mm, flush with the alley), two hinges on the north edge, a hasp on the "
                          "south border over a staple set in the paving, padlock lying on top (removable state)",
                     kind="hero", budget=8000, footprint=(_g(WX0, -0.05, WZ0), _g(WX1, 0.0, WZ1)),
                     builder="Alley slab hole (7.6, 14.1, 1.5 x 0.9) and Traversals/Basement Window/Well Grate "
                             "(hinge (8.35, 0, 15.05), leaf 1.6 x 0.04 x 0.95, axis x, 90 deg)")
    asm.placements = [("Well Grate", GHINGE, 0.0, "Traversals/Basement Window/Well Grate root")]
    fr = asm.part("Frame", kind="architecture", note="50 x 50 x 6 galvanised angle round the hole, flush with the paving")
    fr.frame()
    t = 0.006
    for (x0, x1, z0, z1) in ((WX0, WX1, WZ0, WZ0 + 0.05), (WX0, WX1, WZ1 - 0.05, WZ1), (WX0, WX0 + 0.05, WZ0 + 0.05, WZ1 - 0.05),
                             (WX1 - 0.05, WX1, WZ0 + 0.05, WZ1 - 0.05)):
        # horizontal leg (the seat under the grating's border) and the vertical leg flush with the paving
        fr.box(_g(x0, -BAR_D - 0.001 - t, z0), _g(x1, -BAR_D - 0.001, z1), GV, bevel=0.001)
    for (x0, x1, z0, z1) in ((WX0, WX1, WZ0, WZ0 + t), (WX0, WX1, WZ1 - t, WZ1), (WX0, WX0 + t, WZ0 + t, WZ1 - t),
                             (WX1 - t, WX1, WZ0 + t, WZ1 - t)):
        fr.box(_g(x0, -0.05, z0), _g(x1, -0.0005, z1), GV, bevel=0.001)
    for xh in (7.85, 8.85):
        fr.box(_g(xh - 0.04, -0.03, WZ1 - 0.006), _g(xh + 0.04, -0.0005, WZ1 + 0.004), GV, core=False)
    fr.pop()
    gp = Vector(_g(8.35, -0.008, WZ1 - 0.012))
    gr = asm.part("Grate", loc=gp, kind="hero", motion=dict(kind="rotate", axis=(1, 0, 0), range=(0, 90), unit="deg"),
                  note="welded walkway grating: 30 x 3 bearing bars at 34 mm spanning north-south, 5 mm twisted square "
                       "cross bars at 100 mm pressed in flush, 30 x 3 border; the hasp rides on its south border; lifts "
                       "on the north hinges to 88 degrees")
    gr.frame()
    c = 0.006                     # clearance in the frame
    gx0, gx1, gz0, gz1 = WX0 + t + c, WX1 - t - c, WZ0 + t + c, WZ1 - t - c
    top = -0.001
    for (a0, a1, b0, b1) in ((gx0, gx1, gz0, gz0 + BAR_T), (gx0, gx1, gz1 - BAR_T, gz1),
                             (gx0, gx0 + BAR_T, gz0 + BAR_T, gz1 - BAR_T), (gx1 - BAR_T, gx1, gz0 + BAR_T, gz1 - BAR_T)):
        gr.box(_g(a0, top - BAR_D, b0), _g(a1, top, b1), GV, bevel=0.0006)
    inner = gx1 - gx0 - 2 * BAR_T
    nb = int((inner - BAR_T) // PITCH)
    span = nb * PITCH
    x_first = gx0 + BAR_T + (inner - span) / 2 + PITCH / 2
    xs = [x_first + PITCH * k for k in range(nb)]
    for xb in xs:
        gr.box(_g(xb - BAR_T / 2, top - BAR_D, gz0 + BAR_T), _g(xb + BAR_T / 2, top, gz1 - BAR_T), GV, bevel=0.0004)
    n_cross = int((gz1 - gz0) // CROSS)
    z_first = gz0 + ((gz1 - gz0) - (n_cross - 1) * CROSS) / 2
    for k in range(n_cross):
        zc = z_first + CROSS * k
        gr.box(_g(gx0 + BAR_T, top - 0.005, zc - 0.0025), _g(gx1 - BAR_T, top - 0.0003, zc + 0.0025), GV, core=False)
    for xh in (7.85, 8.85):
        gr.cyl(_g(xh - 0.03, -0.008, WZ1 - 0.012), _g(xh + 0.03, -0.008, WZ1 - 0.012), 0.01, GV, segs=16, core=False)
        gr.box(_g(xh - 0.03, -0.012, gz1 - 0.05), _g(xh + 0.03, -0.004, gz1), GV, core=False)
    # hasp: a 50 x 4 mm flat strap hinged on a knuckle welded to the south border, lying on the grating and over the
    # frame onto the paving, with a slot round the staple
    hz_k = gz0 + 0.06                 # knuckle on the grating, 60 mm in from the border
    hz_end = WZ0 - 0.085              # strap end on the paving
    sx0, sx1 = STAPLE_X - 0.025, STAPLE_X + 0.025
    slot0, slot1 = WZ0 - 0.060, WZ0 - 0.022
    y0h, y1h = 0.0, 0.004
    gr.cyl(_g(sx0, y1h + 0.002, hz_k), _g(sx1, y1h + 0.002, hz_k), 0.006, GV, segs=16, core=False)
    for (a0, a1, b0, b1) in ((sx0, sx1, slot1, hz_k), (sx0, sx1, hz_end, slot0), (sx0, STAPLE_X - 0.016, slot0, slot1),
                             (STAPLE_X + 0.016, sx1, slot0, slot1)):
        gr.box(_g(a0, y0h, b0), _g(a1, y1h, b1), GV, bevel=0.0008, core=False)
    gr.pop()
    # staple: a 7 mm bar loop on a plate set flush in the paving south of the frame, rising through the hasp's slot
    st = asm.part("Staple", kind="hero", note="staple: 7 mm bar loop welded to a 100 x 80 x 6 plate set flush in the "
                                             "paving south of the frame, through the hasp's slot")
    st.frame()
    st.box(_g(STAPLE_X - 0.05, -0.006, WZ0 - 0.1), _g(STAPLE_X + 0.05, 0.0, WZ0 - 0.02), GV, bevel=0.001, core=False)
    zs = (slot0 + slot1) / 2
    path = [(STAPLE_X - 0.011, 0.0, zs), (STAPLE_X - 0.011, 0.016, zs)]
    for k in range(1, 16):
        a = math.pi * k / 16
        path.append((STAPLE_X - 0.011 * math.cos(a), 0.016 + 0.011 * math.sin(a), zs))
    path.append((STAPLE_X + 0.011, 0.016, zs))
    path.append((STAPLE_X + 0.011, 0.0, zs))
    S.sweep(st, [_g(*q) for q in path], S.circle(0.0035, 12), GV, up=(0, 1, 0), core=False)
    st.pop()
    # padlock lying flat on the hasp: one shackle leg through the staple, the other beside it, the body to the north
    pl = asm.part("Padlock", kind="hero", states={"Padlock": {"Locked"}},
                  note="40 mm laminated steel padlock lying on the hasp, shackle through the staple (a pick target "
                       "from above for a later level)")
    pl.frame()
    yc = y1h + 0.0045                 # shackle centre height over the paving
    xa, xb = STAPLE_X, STAPLE_X + 0.024
    body0 = zs + 0.030
    pl.box(_g(xa - 0.009, y1h, body0), _g(xb + 0.009, y1h + 0.018, body0 + 0.040), SS, bevel=0.003, core=False)
    shk = [(xa, yc, body0 + 0.002), (xa, yc, zs - 0.012)]
    for k in range(1, 16):
        a = math.pi * k / 16
        shk.append(((xa + xb) / 2 - 0.012 * math.cos(a), yc, zs - 0.012 - 0.012 * math.sin(a)))
    shk += [(xb, yc, zs - 0.012), (xb, yc, body0 + 0.002)]
    S.sweep(pl, [_g(*q) for q in shk], S.circle(0.0035, 12), SS, up=(0, 0, 1), core=False)
    pl.pop()
    asm.group("Grate", ["Closed", "Open"], "Closed")
    asm.group("Padlock", ["Locked", "Removed"], "Removed")
    asm.poses[("Grate", "Open")] = lambda a: A.move(a.get("Grate"), axis=(1, 0, 0), deg=-88)
    clear = PITCH - BAR_T
    asm.reference += [
        dict(what="clear gap between bearing bars", model_m=round(clear, 4), ref_m=(0.0, 0.035),
             source="walkway openings about 35 mm or less (EN ISO 14122-2, from memory, see notes); the reviewer's "
                    "example section 30 x 3 at 34 mm"),
        dict(what="bearing bar depth for a 0.88 m span", model_m=BAR_D, ref_m=(0.025, 0.040),
             source="walkway grating 25 to 40 mm bars for spans under 1 m (trade practice, estimate)"),
    ]
    asm.notes += [
        f"Bar gap {clear * 1000:.0f} mm: a walkable grating (round 2, ruling 2: the grate is lifted before the basement "
        "pane can be cut; no reach-through). Bearing bars span north-south, the short way (0.88 m), and run along the "
        "alley stand point's line of sight, so the well reads through them from the alley.",
        "EN ISO 14122-2 opening limit (about 35 mm) is from memory of the standard, not looked up in this session.",
        "Padlock: L1 ships with Padlock = Removed (the lock table has no lock on the well grate); Locked is kept for a "
        "later level: the padlock lies on the hasp on top of the grating, a pick target from above.",
        "The grate is flush with the alley paving (top y -0.001), not lying 40 mm on it as the builder's leaf does.",
    ]
    asm.integration += [
        "LEVEL CHANGE: Well Grate leaf box becomes x 7.612..9.088, y -0.031..-0.001, z 14.112..14.988 (inside the hole, "
        "flush) and its hinge (8.35, -0.008, 15.038); open angle 88 deg (90 hits the frame's north leg).",
        "The Basement Window link requires the grate open (ruling 2); Padlock = Removed in L1. Hasp and staple stand "
        "4 mm and 25 mm over the paving at x 8.325..8.375, z 13.99..14.08: render only, no collider.",
    ]
    asm.front = Vector((0, 1, 0))

    def wear(part, pt, n, conv):
        x, y, z = pt
        r = g = b = 0.0
        if part == "Grate" and n.z > 0.6:
            g = 0.5 * max(0.0, 1.0 - abs(x) / 0.6)
            r = 0.3
        if part == "Frame":
            b = 0.7
            r = 0.3 * conv
        if part == "Grate" and z < -0.01:
            b = 0.6
        if part in ("Staple", "Padlock"):
            r = 0.4 * conv
            b = 0.3
        return (r, g, b)
    asm.wear = wear
    return asm


def build():
    return [stair(), hatch(), ladder_hatch(), ladder_roof(), grate()]


def plan(asm):
    n = asm.name
    STREET = (0, -1, 0)
    if n == "SM_Stair_Basement_A":
        nose = _sl(TOP_Z - 7 * GOING, -7 * RISE)
        return dict(elev=[("side", (1, 0, 0))], tq=[("", (0.7, -1, 0), 25, 25), ("top", (0.25, -1, 0), 10, 62)],
                    details=[("detail_nosing", (0.0, nose[0], nose[1]), (0.25, -1, 0.7), 0.32, None),
                             ("detail_handrail_bracket", (EAST - PCX - RAIL_OFF, 0.0, 2.6 * 0.5 + RAIL_H - 0.05), (-0.8, -0.5, 0.2), 0.40, None),
                             ("detail_handrail_return_bottom", (WEST - PCX + 0.05, _sl(BOT_Z + 0.2, 0)[0], -13 * RISE + 2.6 + RAIL_H),
                              (0.6, -0.8, 0.2), 0.45, None)],
                    state_dist=None, state_target=None)
    if n == "SM_Roof_Hatch_A":
        lc = _h(1.25, 3.6, 13.05)
        return dict(elev=[("east", (1, 0, 0))], tq=[("", (1, -0.6, 0), 35, 30), ("below", (1, -0.5, 0), 35, -35)],
                    details=[("detail_latch_cylinder", (lc[0] + 0.01, lc[1], lc[2] - 0.06), (1, -0.4, 0.3), 0.30, None),
                             ("detail_inside_lever", "Inside_Lever", (1, -0.35, 0.35), 0.30, {"Lid": "Open"}),
                             ("detail_rim_flashing", _h(1.24, 3.3, 12.56), (0.8, -1, 0.5), 0.45, None),
                             ("detail_strut_open", _h(0.45, 3.35, 12.66), (0.7, 0.25, 0.9), 0.55, {"Lid": "Open"}),
                             ("detail_strut_ajar", _h(0.45, 3.2, 12.66), (0.6, 0.35, -0.75), 0.6, {"Lid": "Ajar"}),
                             ("detail_outside_lever_locked", _h(1.16, 3.62, 13.1), (0.6, -0.6, 0.8), 0.40, {"Latch": "Locked"}),
                             ("detail_outside_lever_unlocked", _h(1.16, 3.62, 13.1), (0.6, -0.6, 0.8), 0.40, {"Latch": "Unlocked"})],
                    state_dist=None, state_target=None)
    if n == "SM_LightWell_Grate_A":
        return dict(elev=[("top", (0, 0, 1))] if False else [("south", (0, -1, 0))], tq=[("", (0.6, 1, 0), 35, 45)],
                    details=[("detail_hinge", _g(7.85, 0.0, WZ1 - 0.01), (0.3, 0.8, 0.6), 0.30, None),
                             ("detail_hasp_padlock", _g(STAPLE_X, 0.01, WZ0 - 0.04), (0.5, -0.8, 1.0), 0.35, {"Padlock": "Locked"}),
                             ("detail_hasp_removed", _g(STAPLE_X, 0.01, WZ0 - 0.04), (0.5, -0.8, 1.0), 0.35, None),
                             ("detail_bar_gap", _g(8.3, 0.0, 14.3), (0.2, 0.6, 1), 0.45, None)],
                    state_dist=None, state_target=None)
    if n == "SM_Ladder_Roof_A":
        return dict(elev=[("alley", (0, 1, 0))], tq=[("", (0.8, 1, 0), 35, 15)],
                    details=[("detail_bracket", (0.25, 0.1, 1.9), (0.7, 1, 0.2), 0.35, None),
                             ("detail_goose_neck", (0.0, -0.2, PARAPET + 0.9), (0.8, 0.8, 0.4), 0.9, None)],
                    state_dist=None, state_target=None)
    if n == "SM_Ladder_Hatch_A":
        return dict(elev=[("room", (1, 0, 0))], tq=[("", (1, -0.8, 0), 35, 15)],
                    details=[("detail_rung_bracket", (0.2, 0.25, 1.6), (1, -0.6, 0.2), 0.35, None)],
                    state_dist=None, state_target=None)
    return None


H, G, WB = "SM_Roof_Hatch_A", "SM_LightWell_Grate_A", "SM_Window_Basement_A"
_ROOF_CAM, _ROOF_TGT = (3.4, 4.85, 10.9), (0.8, 3.45, 13.0)
_LEVER_CAM, _LEVER_TGT = (0.5, 4.85, 11.6), (1.1, 3.6, 13.0)
_WELL_CAM, _WELL_TGT = (8.55, -0.15, 14.85), (8.35, -0.72, 14.02)
sets.EXTRA_VIEWS += [
    ("set_stairwell_from_landing", "staff", (6.25, 1.65, 13.7), (5.9, -1.3, 10.6), ("day", "night")),
    ("set_stairwell_from_basement", "dark", (6.1, -0.95, 8.9), (5.95, -0.9, 12.2), ("day", "night")),
    ("set_hatch_from_below", "staff", (2.7, 1.55, 12.35), (0.7, 2.95, 13.1), ("day", "night")),
    ("set_hatch_from_below_ajar", "staff", (2.7, 1.55, 12.35), (0.7, 2.95, 13.1), ("day", "night"),
     {H: {"Lid": "Ajar", "Latch": "Unlocked"}}),
    ("set_hatch_from_roof_locked", "street", _ROOF_CAM, _ROOF_TGT, ("day", "night"), {H: {"Lid": "Closed", "Latch": "Locked"}}),
    ("set_hatch_from_roof_unlocked", "street", _ROOF_CAM, _ROOF_TGT, ("day",), {H: {"Lid": "Closed", "Latch": "Unlocked"}}),
    ("set_hatch_from_roof_ajar", "street", _ROOF_CAM, _ROOF_TGT, ("day", "night"), {H: {"Lid": "Ajar", "Latch": "Unlocked"}}),
    ("set_hatch_from_roof_open", "street", _ROOF_CAM, _ROOF_TGT, ("day", "night"), {H: {"Lid": "Open", "Latch": "Unlocked"}}),
    ("set_hatch_lever_locked", "street", _LEVER_CAM, _LEVER_TGT, ("day", "night"), {H: {"Lid": "Closed", "Latch": "Locked"}}),
    ("set_hatch_lever_unlocked", "street", _LEVER_CAM, _LEVER_TGT, ("day", "night"), {H: {"Lid": "Closed", "Latch": "Unlocked"}}),
    ("set_grate_from_alley", "street", (7.6, 1.65, 16.3), (8.35, -0.35, 14.55), ("day", "night")),
    ("set_grate_from_above", "street", (8.35, 1.65, 15.25), (8.35, -1.2, 14.35), ("day", "night")),
    ("set_grate_padlocked_from_above", "street", (8.9, 1.65, 15.3), (8.36, 0.0, 14.05), ("day",), {G: {"Padlock": "Locked"}}),
    ("set_grate_open_from_alley", "street", (9.7, 1.65, 15.5), (8.35, -0.7, 14.06), ("day", "night"), {G: {"Grate": "Open"}}),
    ("set_well_from_above_open", "street", (8.0, 1.65, 14.75), (8.35, -0.85, 14.1), ("day", "night"), {G: {"Grate": "Open"}}),
    ("set_well_window_intact", "dark", _WELL_CAM, _WELL_TGT, ("day", "night"), {G: {"Grate": "Open"}}),
    ("set_well_window_cut", "dark", _WELL_CAM, _WELL_TGT, ("day", "night"), {G: {"Grate": "Open"}, WB: {"Glass": "Cut"}}),
    ("set_well_window_broken", "dark", _WELL_CAM, _WELL_TGT, ("day", "night"), {G: {"Grate": "Open"}, WB: {"Glass": "Broken"}}),
    ("set_well_window_ajar", "dark", _WELL_CAM, _WELL_TGT, ("day",), {G: {"Grate": "Open"}, WB: {"Vent": "Ajar"}}),
    ("set_basement_window_from_utility", "dark", (8.7, -0.95, 12.3), (8.35, -0.75, 14.0), ("day", "night")),
    ("set_roof_ladder_alley", "street", (3.6, 1.65, 17.4), (1.8, 2.2, 14.1), ("day", "night")),
]
