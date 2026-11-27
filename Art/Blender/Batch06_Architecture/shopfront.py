"""Shopfront glazing system (the two shop windows) and the glazed front door with its new aluminium frame.

Fiction: the brick terrace kept its punched openings, but the timber shopfront went in a 1990s refit when the insurer
asked for EN 356 P6B glazing behind an internal grille: a non-insulated 50 mm aluminium shopfront and door system,
butt-jointed (verticals run through, horizontals between), polyester powder coat RAL 7016 class, single-glazed 15 mm
laminated security glass on internal clip-on beads, a polished granite stall riser and cill. The front door is the same
system: a medium-stile glazed leaf on a floor spring and top pivot, a hook-bolt deadlock with a euro cylinder outside
and a thumb turn inside, pull handle outside, push plate inside, a letter plate with an inside security cowl in the
lock rail, and a hanging OPEN / CLOSED sign.

Sources (dimensions, see metrics.json `reference`):
  system depth 50 mm: Schueco ADS 50.NI, basic depth 50 mm, glazing 4 to 40 mm, leaf to 1400 x 3000 mm, 200 kg
      (schueco.com, ADS 50.NI product page and file)
  framing sightline 50.8 mm (2 in): Kawneer Trifab VersaGlaze 451/451T (kawneer.com)
  door stiles and top rail 88.9 mm, bottom rail 165.1 mm (medium stile): Kawneer 350 standard entrance (kawneer.com)
  glass 15 mm, EN 356 P6B laminated: AGC Stratobel Security Burglary 502-2 (agc-yourglass.com brochure)
  floor spring body 285 x 82 x 50 mm, door to 1100 mm and 120 kg: dormakaba BTS 75 V (lockandkey.co.uk datasheet)
  letter plate aperture 230 to 280 by 30 to 35 mm, mounting height 700 to 1700 mm: EN 13724 summary
      (briefkasten-manufaktur.de)
"""

import math

from mathutils import Matrix, Vector

from common import (A, AL, GC, GL, PC, PD, PM, PW, RG, RS, SS, ST, SYS, S, MM, fracture, jagged_rim, member, mbox, pane,
                    glass_pane, interlayer, plate_at, text_at)
from drylib import level_l1 as L1

SL = 0.0508          # sightline, Kawneer Trifab 451 (2 in)
JOINT = 0.008        # perimeter sealant joint to the masonry reveal
BITE = 0.015         # glass edge cover in the shopfront pocket
TRANSOM_U = 2.075    # Unity y of the transom's underside: level with the front door frame head
MULLIONS = {"West": 3.275, "East": 6.725}    # on the display return panels (SecurityPass.Displays side0..side1)
OPENINGS = {"West": (0.8, 3.8), "East": (6.2, 9.2)}
SILL_U, HEAD_U = 0.6, 2.5


def window(side):
    a, b = OPENINGS[side]
    xc = (a + b) / 2
    W, H = b - a, HEAD_U - SILL_U
    asm = A.Assembly(f"SM_Shopfront_Window_{side}", f"Win{side[0]}",
                     role="Shop window in the aluminium shopfront system: perimeter frame, mullion on the display "
                          "return, transom at the door head, internal beads and EPDM gaskets, four P6B laminated panes "
                          "(the display pane in three states), perimeter silicone, granite cill and stall riser",
                     kind="hero", budget=8000,
                     footprint=((-W / 2, SYS["yo"], 0.0), (W / 2, 0.075, H)),
                     builder=f"JewellerBuilder Opening 'Shop Window {side}' (x {a}..{b}, sill {SILL_U}, head {HEAD_U}); "
                             "the glass box is 40 mm deep on the wall line, the frame 50 mm on the same centre")
    asm.placements = [(f"Shop Window {side}", (xc, SILL_U, 0.0), 0.0, f"Ground/Shop Window {side} (the glass box)")]
    X0, X1 = -W / 2 + JOINT, W / 2 - JOINT
    Z0, Z1 = JOINT, H - JOINT
    mx = MULLIONS[side] - xc
    tz0 = TRANSOM_U - SILL_U
    tz1 = tz0 + SL
    big_left = mx > 0          # the display pane is the wide one
    fr = asm.part("Frame", kind="architecture", note="aluminium frame, mullion, transom, beads, gaskets, sealant")
    fr.frame()
    lo_run, hi_run = (Z0 + SL, tz0), (tz1, Z1 - SL)
    member(fr, "v", Z0, Z1, X0, X0 + SL, {1: [lo_run, hi_run]})
    member(fr, "v", Z0, Z1, X1 - SL, X1, {-1: [lo_run, hi_run]})
    member(fr, "h", X0 + SL, X1 - SL, Z1 - SL, Z1, {-1: [(X0 + SL, mx - SL / 2), (mx + SL / 2, X1 - SL)]})
    member(fr, "h", X0 + SL, X1 - SL, Z0, Z0 + SL, {1: [(X0 + SL, mx - SL / 2), (mx + SL / 2, X1 - SL)]})
    member(fr, "v", Z0 + SL, Z1 - SL, mx - SL / 2, mx + SL / 2, {-1: [lo_run, hi_run], 1: [lo_run, hi_run]}, back=0.075)
    for g0, g1 in ((X0 + SL, mx - SL / 2), (mx + SL / 2, X1 - SL)):
        member(fr, "h", g0, g1, tz0, tz1, {-1: [(g0, g1)], 1: [(g0, g1)]}, back=0.075)
    # mullion and transom end caps where the 75 mm reinforcement meets the head, sill and each other are flush (butt).
    # setting blocks under each pane at the quarter points (hidden behind the gaskets, as fitted)
    for g0, g1 in ((X0 + SL, mx - SL / 2), (mx + SL / 2, X1 - SL)):
        for zb in (Z0 + SL - BITE, tz1 - BITE):
            for q in (0.25, 0.75):
                xm = g0 + (g1 - g0) * q
                fr.box((xm - 0.05, SYS["gl0"], zb - 0.003), (xm + 0.05, SYS["gl1"], zb), PD, core=False)
    # perimeter silicone in the 8 mm joint to the reveal, street and inside faces (a backer rod between them)
    for y0, y1, sl in ((SYS["yo"], SYS["yo"] + 0.009, PM), (SYS["yo"] + 0.009, SYS["yi"] - 0.009, PD),
                       (SYS["yi"] - 0.009, SYS["yi"], PM)):
        fr.box((-W / 2, y0, 0.0), (X0, y1, H), sl, bevel=0.0015 if sl == PM else 0.0)
        fr.box((X1, y0, 0.0), (W / 2, y1, H), sl, bevel=0.0015 if sl == PM else 0.0)
        fr.box((X0, y0, Z1), (X1, y1, H), sl, bevel=0.0015 if sl == PM else 0.0)
        fr.box((X0, y0, 0.0), (X1, y1, Z0), sl)
    fr.pop()

    # granite cill (40 mm proud of the brick, falls 12 mm to a drip groove) and stall riser, in two slabs
    st = asm.part("StallRiser", kind="architecture", note="polished granite cill with a throated drip, stall riser")
    st.frame()
    cill = [(-0.025, -0.045), (-0.025, 0.02), (-0.14, 0.008), (-0.14, -0.045), (-0.126, -0.045), (-0.126, -0.037),
            (-0.118, -0.037), (-0.118, -0.045)]
    cill = [cill[0], cill[1], cill[2], cill[3], cill[4], cill[5], cill[6], cill[7]]
    plate_at(st, list(reversed(cill)) if _area(cill) < 0 else cill, -W / 2 - 0.05, W / 2 + 0.05, ST,
             (0, 0, 0), (0, 1, 0), (0, 0, 1), chamfer=0.0015, core=False)
    for x0_, x1_ in ((-W / 2, -0.0015), (0.0015, W / 2)):
        st.box((x0_, -0.12, -SILL_U), (x1_, -0.1, -0.045), ST, bevel=0.0018, skip=("-z",), core=False)
    st.box((-0.0015, -0.117, -SILL_U), (0.0015, -0.1, -0.045), PM, skip=("-z",), core=False)        # the slab joint
    st.pop()

    # the four panes; the display pane carries the states
    glass_runs = {"Main": None, "Side": None, "TopMain": None, "TopSide": None}
    disp = (X0 + SL - BITE, mx - SL / 2 + BITE) if big_left else (mx + SL / 2 - BITE, X1 - SL + BITE)
    side_ = (mx + SL / 2 - BITE, X1 - SL + BITE) if big_left else (X0 + SL - BITE, mx - SL / 2 + BITE)
    lo = (Z0 + SL - BITE, tz0 + BITE)
    hi = (tz1 - BITE, Z1 - SL + BITE)
    glass_runs = {"Main": (disp, lo), "Side": (side_, lo), "TopMain": (disp, hi), "TopSide": (side_, hi)}
    asm.group("Glass", ["Intact", "Cracked", "Broken"], "Intact")
    impact = ((disp[0] + disp[1]) / 2 + (0.18 if big_left else -0.18), 0.55)
    for name, ((x0_, x1_), (z0_, z1_)) in glass_runs.items():
        if name != "Main":
            g = asm.part(f"Pane_{name}", kind="architecture", note="P6B laminated pane, 15 mm, intact only")
            g.frame()
            pane(g, x0_, x1_, z0_, z1_)
            g.pop()
            continue
        gi = asm.part("Pane_Main_Intact", kind="architecture", states={"Glass": {"Intact"}},
                      note="display pane, P6B laminated 15 mm")
        gi.frame()
        pane(gi, x0_, x1_, z0_, z1_)
        gi.pop()
        gc = asm.part("Pane_Main_Cracked", kind="architecture", states={"Glass": {"Cracked"}},
                      note="crazed from one crowbar strike: a white crazed star round the blow, radial and ring "
                           "cracks beyond it, the interlayer holds; one closed solid")
        gc.frame()
        laminated(gc, (x0_, x1_, z0_, z1_), impact, hole=None, seed=11 if big_left else 12, **WIN_CRACK)
        gc.pop()
        gb = asm.part("Pane_Main_Broken", kind="architecture", states={"Glass": {"Broken"}},
                      note="smashed: a torn reach hole about 300 mm across, a white crazed ring round it, the pane "
                           "dished into the room at the rim, crumbs on the torn interlayer, cracks to about 0.6 m "
                           "(GlassPane.Smash); one closed solid")
        gb.frame()
        laminated(gb, (x0_, x1_, z0_, z1_), impact, hole=0.15, seed=5 if big_left else 6, **WIN_BREAK)
        gb.pop()
    asm.empty("Impact_Point", (impact[0], SYS["gl0"], impact[1]), note="centre of the crack and of the smash hole")
    asm.reference += [
        dict(what="framing sightline", model_m=SL, ref_m=0.0508, source="Kawneer Trifab VersaGlaze 451/451T, 2 in"),
        dict(what="system depth", model_m=SYS["yi"] - SYS["yo"], ref_m=0.050, source="Schueco ADS 50.NI basic depth"),
        dict(what="glass thickness (EN 356 P6B laminated)", model_m=SYS["gl1"] - SYS["gl0"], ref_m=0.015,
             source="AGC Stratobel Security Burglary 502-2, P6B, 15 mm"),
    ]
    asm.integration += [
        f"Replaces the render of Ground/Shop Window {side} (keep the 40 mm box as the GlassPane collider on the glass "
        "layer: the frame is render only, so a sight ray through a mullion still passes, a 50.8 mm error accepted).",
        "Root at (x centre, sill 0.6, wall line z 0), yaw 0. The frame meets the reveal through the 8 mm sealant: core "
        "= opening x and y exactly; depth -0.025..0.025 (the mullion and transom 75 mm into the room, clear of the "
        "window display at z 0.1).",
        "States: GlassPane.Broken false shows Pane_Main_Intact; GlassPane hold in progress (the crowbar's glazing "
        "seconds) may show Pane_Main_Cracked; Smashed shows Pane_Main_Broken. The other three panes stay intact.",
        "StallRiser projects 40 mm (cill) and 20 mm (riser) beyond the wall's street face: render only, no collider.",
    ]
    asm.front = Vector((0, -1, 0))
    asm.sides = [("inside", Vector((0, 1, 0)))]
    asm.wear = _window_wear(H)
    return asm


def _area(pts):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])) / 2


WIN_CRACK = dict(craze=(0.0, 0.20), dish=0.004, n_craze=380, radials=12, reach=(0.42, 0.68), rings=(0.27, 0.38))
WIN_BREAK = dict(craze=(0.17, 0.38), dish=0.012, n_craze=520, radials=12, reach=(0.5, 0.72), rings=(0.45, 0.56))
DOOR_CRACK = dict(craze=(0.0, 0.17), dish=0.004, n_craze=330, radials=11, reach=(0.38, 0.6), rings=(0.24, 0.33))
DOOR_BREAK = dict(craze=(0.15, 0.33), dish=0.010, n_craze=440, radials=11, reach=(0.42, 0.62), rings=(0.38, 0.47))


def laminated(p, bounds, centre, hole, seed, craze, dish, n_craze, radials, reach, rings):
    """A P6B laminated pane after the crowbar (ART_PIPELINE batch 6 round 2): one closed solid whose crazed zone is
    part of its own faces (Glass_Crazed triangles, densest at the blow), dished into the room at the rim; with a hole,
    a jagged rim (crazed walls), the torn interlayer and glass crumbs on it; beyond the crazed zone radial and ring
    cracks on the street face to about 0.6 m from the blow. Returns the glass_pane counts."""
    x0, x1, z0, z1 = bounds
    rim = jagged_rim(centre, hole, 40, seed=seed, spread=0.3) if hole else None
    res = glass_pane(p, x0, x1, z0, z1, centre=centre, rim=rim, craze=craze, dish=dish, seed=seed, n_craze=n_craze)
    if rim:
        interlayer(p, rim, centre, seed + 1, dy=dish)
        _flakes(p, rim, centre, seed + 2, dy=dish)
    fracture(p, centre, bounds, seed=seed + 3, radials=radials, reach=reach, r0=craze[1] + 0.01, rings=rings,
             faces=("out",), steps=6)
    return res


def _flakes(p, rim, centre, seed, dy=0.0):
    """Glass crumbs still bonded to the torn interlayer round the hole, bent into the room (alternately clear glass
    and crazed white)."""
    import random
    rnd = random.Random(seed)
    cx, cz = centre
    n = len(rim)
    for k, i in enumerate(range(0, n, 2)):
        x0, z0 = rim[i]
        x1, z1 = rim[(i + 1) % n]
        mxp, mzp = (x0 + x1) / 2, (z0 + z1) / 2
        d = Vector((cx - mxp, 0, cz - mzp)).normalized()
        L = rnd.uniform(0.010, 0.028)
        tang = Vector((x1 - x0, 0, z1 - z0)).normalized()
        bend = math.radians(rnd.uniform(15, 40))
        inward = d * math.cos(bend) + Vector((0, 1, 0)) * math.sin(bend)
        o = Vector((mxp, SYS["gl0"] + 0.004 + dy, mzp)) - tang * 0.006
        w = rnd.uniform(0.008, 0.016)
        tri = [(0.0, 0.0), (w, 0.0), (w * rnd.uniform(0.3, 0.7), L)]
        plate_at(p, tri, 0.0, 0.003, GC if k % 2 else GL, o, tang, inward, core=False)


def _window_wear(H):
    def wear(part, pt, n, conv):
        x, y, z = pt
        street = y < -0.02
        r = g = b = 0.0
        if part == "Frame":
            if street and n.z > 0.6 and z < 0.1:
                b = 0.75                                  # grime on the sill member's top
            elif street:
                b = 0.25 * max(0.0, 1.0 - z / H)          # weathering, heavier low down
            if street and conv > 0.3 and z < 0.08:
                r = 0.35                                  # chips on the sill's arris
            if not street and n.z > 0.6:
                b = 0.35                                  # dust on the inside ledges
        elif part == "StallRiser":
            b = 0.85 * max(0.0, 1.0 - (z + 0.6) / 0.22)    # splash-back dirt at the pavement
            if n.z > 0.5 and z > -0.05:
                b = max(b, 0.55)                          # dirt lying on the cill
            if z < -0.05 and z > -0.1:
                b = max(b, 0.4)                           # drip line under the cill
            r = 0.2 * conv if z > -0.05 else 0.0
        return (r, g, b)
    return wear


# ---------------------------------------------------------------- the glazed front door

O = L1.HINGE_ROOT_OFFSET          # 10 mm: hinge root 30 mm from the hinge jamb (level door refit, 26-11-2026)
LW, LT, LZ0, LZ1 = 1.06, 0.05, 0.01, 2.07   # leaf box: JewellerBuilder.BuildDoor 'Front Door' at the refitted root
STILE, TOP, BOT, MID = 0.0889, 0.0889, 0.1651, 0.0889
MID_C = 0.80                      # lock rail centre: the letter plate aperture at 0.80 m (EN 13724: 0.7 to 1.7 m)
DBITE = 0.012
LOCK_Z, BACKSET = 1.02, 0.032     # euro cylinder and thumb turn centre; backset from the leaf edge
PULL_X = LW - 0.068
DS = dict(SYS)


def door_leaf():
    asm = A.Assembly("SM_Door_Leaf_Front_B", "DoorB",
                     role="Glazed shop entrance leaf: medium-stile aluminium, lock rail with letter plate, two P6B "
                          "panes (the upper in four states), pull handle, push plate, hook-bolt deadlock, euro cylinder, "
                          "thumb turn, OPEN / CLOSED sign",
                     kind="hero", budget=8000, footprint=((0.0, -LT / 2, LZ0), (LW, LT / 2, LZ1)),
                     builder="JewellerBuilder.BuildDoor 'Front Door': leaf 1.06 x 2.06 x 0.05 under the Pivot, hinge "
                             "root (4.47,0,0) + HINGE_ROOT_OFFSET")
    asm.placements = [("Front Door", (4.47 + O, 0.0, 0.0), 0.0, "Doors/Front Door (leaf under Pivot)")]
    lf = asm.part("Leaf", kind="architecture", note="stiles, rails, beads, gaskets, letter plate aperture, brush seal")
    lf.frame()
    zt0 = LZ1 - TOP
    zb1 = LZ0 + BOT
    zm0, zm1 = MID_C - MID / 2, MID_C + MID / 2
    up_run, lo_run = (zm1, zt0), (zb1, zm0)
    s = DS
    # stiles run through (doors are cleat-jointed: rails between the stiles)
    member(lf, "v", LZ0, LZ1, 0.0, STILE, {1: [lo_run, up_run]}, s=s)
    member(lf, "v", LZ0, LZ1, LW - STILE, LW, {-1: [lo_run, up_run]}, s=s)
    member(lf, "h", STILE, LW - STILE, zt0, LZ1, {-1: [(STILE, LW - STILE)]}, s=s)
    member(lf, "h", STILE, LW - STILE, LZ0, zb1, {1: [(STILE, LW - STILE)]}, s=s)
    # lock rail, with the letter plate aperture (250 x 32 mm) through it
    ax0, ax1, az0, az1 = LW / 2 - 0.125, LW / 2 + 0.125, MID_C - 0.016, MID_C + 0.016
    for c0, c1 in ((zm0, az0), (az1, zm1)):
        lf.box((STILE, s["yo"], c0), (LW - STILE, s["yi"], c1), PC, bevel=0.0006)
    for a0, a1 in ((STILE, ax0), (ax1, LW - STILE)):
        lf.box((a0, s["yo"], az0), (a1, s["yi"], az1), PC, bevel=0.0006)
    for side, (c0, c1) in ((1, (zm1 - s["pocket"], zm1)), (-1, (zm0, zm0 + s["pocket"]))):
        edge = zm1 if side > 0 else zm0
        g0, g1 = (edge - s["g_in"], edge + s["g_vis"]) if side > 0 else (edge - s["g_vis"], edge + s["g_in"])
        for y0, y1, sl in ((s["bead0"], s["yi"] + 0.0, PC),):
            pass
        lf.box((STILE, s["lip"], g0), (LW - STILE, s["gl0"], g1), RS)
        lf.box((STILE, s["gl1"], g0), (LW - STILE, s["bead0"], g1), RS)
    # brush seal along the bottom rail's underside, threshold side (the 10 mm gap)
    lf.box((0.01, -0.006, LZ0 - 0.008), (LW - 0.01, 0.006, LZ0), RG, core=False)
    lf.pop()

    # glass: the upper pane takes the states (smash or cut beside the thumb turn), the lower stays intact
    gx0, gx1 = STILE - DBITE, LW - STILE + DBITE
    up = (zm1 - DBITE, zt0 + DBITE)
    lo = (zb1 - DBITE, zm0 + DBITE)
    asm.group("Glass", ["Intact", "Cracked", "Broken"], "Intact")
    hole = (LW - STILE - 0.17, LOCK_Z + 0.03)
    for name in ("Intact", "Cracked", "Broken"):
        g = asm.part(f"Glass_Upper_{name}", kind="architecture", states={"Glass": {name}},
                     note={"Intact": "P6B laminated 15 mm",
                           "Cracked": "crazed from a crowbar strike beside the lock stile; one closed solid",
                           "Broken": "torn hole about 260 mm across beside the thumb turn, crazed ring, torn interlayer, "
                                     "crumbs; one closed solid (the damage look; not a way in, review question 1)"}[name])
        g.frame()
        if name == "Intact":
            pane(g, gx0, gx1, up[0], up[1])
        else:
            laminated(g, (gx0, gx1, up[0], up[1]), hole, hole=0.13 if name == "Broken" else None,
                      seed=31 if name == "Cracked" else 41, **(DOOR_BREAK if name == "Broken" else DOOR_CRACK))
        g.pop()
    gl_ = asm.part("Glass_Lower", kind="architecture", note="P6B laminated 15 mm, intact only")
    gl_.frame()
    pane(gl_, gx0, gx1, lo[0], lo[1])
    gl_.pop()
    asm.empty("Impact_Point", (hole[0], 0.0, hole[1]), note="centre of the crack and of the smash hole; the thumb turn "
              f"is {math.hypot(LW - BACKSET - hole[0], LOCK_Z - hole[1]) * 1000:.0f} mm from it")

    # ironmongery (1024 px/m: in reach)
    hw = asm.part("Pull_Handle", kind="hero", note="street face: 28 mm stainless pull bar, 400 mm long on 300 mm "
                                                   "centres, 65 mm stand-offs, through-bolted to the lock stile")
    hw.frame()
    yo = s["yo"]
    for z in (0.90, 1.20):
        hw.cyl((PULL_X, yo, z), (PULL_X, yo - 0.005, z), 0.019, SS, segs=24, core=False)
        hw.cyl((PULL_X, yo - 0.005, z), (PULL_X, yo - 0.0745, z), 0.0095, SS, segs=16, core=False)
    S.lathe(hw, [(0.0, 0.0), (0.0125, 0.0), (0.014, 0.002), (0.014, 0.398), (0.0125, 0.4), (0.0, 0.4)], SS, segs=24,
            at=Matrix.Translation((PULL_X, yo - 0.0885, 0.85)), core=False)
    hw.pop()
    pp = asm.part("Push_Plate", kind="hero", note="inside: 300 x 75 x 1.5 mm stainless push plate on the lock stile, "
                                                  "above the thumb turn, countersunk screws")
    pp.frame()
    yi = s["yi"]
    pp.box((LW - 0.0785, yi, 1.10), (LW - 0.0035, yi + 0.0015, 1.40), SS, bevel=0.0007, core=False)
    for z in (1.115, 1.385):
        pp.cyl((LW - 0.041, yi + 0.0015, z), (LW - 0.041, yi + 0.0018, z), 0.004, SS, segs=12, core=False)
    pp.pop()
    lk = asm.part("Lock", kind="hero", note="hook-bolt deadlock: forend on the leaf edge, euro cylinder (street) "
                                            "with a 44 mm rose, the cylinder's turn side inside")
    lk.frame()
    lx = LW - BACKSET
    lk.box((LW, -0.011, LOCK_Z - 0.115), (LW + 0.0025, 0.011, LOCK_Z + 0.095), SS, bevel=0.0004, core=False)
    for z in (LOCK_Z - 0.105, LOCK_Z + 0.085):
        lk.cyl((LW + 0.0025, 0, z), (LW + 0.0029, 0, z), 0.0028, SS, segs=10, core=False)
    lk.cyl((lx, yo, LOCK_Z), (lx, yo - 0.007, LOCK_Z), 0.022, SS, segs=32, core=False)
    lk.cyl((lx, yo - 0.007, LOCK_Z), (lx, yo - 0.011, LOCK_Z), 0.0085, SS, segs=20, core=False)
    lk.box((lx - 0.0055, yo - 0.011, LOCK_Z - 0.0165), (lx + 0.0055, yo - 0.007, LOCK_Z), SS, core=False)
    lk.box((lx - 0.0011, yo - 0.0115, LOCK_Z - 0.012), (lx + 0.0011, yo - 0.0105, LOCK_Z + 0.006), PD, core=False)
    lk.cyl((lx, yi, LOCK_Z), (lx, yi + 0.007, LOCK_Z), 0.022, SS, segs=32, core=False)
    lk.pop()
    tt = asm.part("Thumb_Turn", parent=None, loc=(lx, yi + 0.007, LOCK_Z), kind="hero",
                  motion=dict(kind="rotate", axis=(0, 1, 0), range=(0, 90), unit="deg"),
                  note="inside thumb turn, horizontal wing 50 mm wide when locked, turns 90 degrees to unlock")
    tt.frame()
    tt.cyl((lx, yi + 0.007, LOCK_Z), (lx, yi + 0.012, LOCK_Z), 0.011, SS, segs=20, core=False)
    tt.box((lx - 0.025, yi + 0.012, LOCK_Z - 0.0055), (lx + 0.025, yi + 0.03, LOCK_Z + 0.0055), SS, bevel=0.002, core=False)
    tt.pop()
    bolt = asm.part("Bolt", loc=(LW, 0.0, LOCK_Z), kind="hero",
                    motion=dict(kind="slide", axis=(1, 0, 0), range=(0.0, 0.019), unit="m"),
                    note="hook bolt, thrown 19 mm through the 10 mm latch gap into the frame keep (locked)")
    bolt.frame()
    bolt.box((LW - 0.004, -0.004, LOCK_Z - 0.012), (LW + 0.0022, 0.004, LOCK_Z + 0.012), SS, core=False)
    bolt.pop()
    lp = asm.part("Letter_Plate", kind="hero", note="street: 300 x 70 mm satin stainless plate round the 250 x 32 mm "
                                                    "aperture; inside: a sheet-steel security cowl")
    lp.frame()
    lp.box((LW / 2 - 0.15, yo - 0.003, MID_C - 0.035), (LW / 2 - 0.13, yo, MID_C + 0.035), SS, bevel=0.0008, core=False)
    lp.box((LW / 2 + 0.13, yo - 0.003, MID_C - 0.035), (LW / 2 + 0.15, yo, MID_C + 0.035), SS, bevel=0.0008, core=False)
    lp.box((LW / 2 - 0.13, yo - 0.003, MID_C - 0.035), (LW / 2 + 0.13, yo, az0), SS, bevel=0.0006, core=False)
    lp.box((LW / 2 - 0.13, yo - 0.003, az1), (LW / 2 + 0.13, yo, MID_C + 0.035), SS, bevel=0.0006, core=False)
    # cowl: a hood over the aperture on the inside, open at the bottom (post drops into it, a hand cannot reach up)
    cw = (ax0 - 0.015, ax1 + 0.015)
    lp.box((cw[0], yi, az0 - 0.05), (cw[1], yi + 0.0015, az1 + 0.03), SP_COWL, core=False)
    lp.box((cw[0], yi + 0.0015, az1 + 0.028), (cw[1], yi + 0.075, az1 + 0.03), SP_COWL, core=False)
    lp.box((cw[0], yi + 0.0735, az0 - 0.05), (cw[1], yi + 0.075, az1 + 0.028), SP_COWL, core=False)
    for x0_ in (cw[0], cw[1] - 0.0015):
        lp.box((x0_, yi + 0.0015, az0 - 0.05), (x0_ + 0.0015, yi + 0.0735, az1 + 0.028), SP_COWL, core=False)
    lp.pop()
    fl = asm.part("Letter_Flap", loc=(LW / 2, yo - 0.003, az1), kind="hero",
                  motion=dict(kind="rotate", axis=(1, 0, 0), range=(0, 70), unit="deg"),
                  note="sprung outer flap, hinged at the top of the aperture, pushes in to 70 degrees")
    fl.frame()
    fl.box((ax0 - 0.004, yo - 0.006, az0 - 0.003), (ax1 + 0.004, yo - 0.003, az1), SS, bevel=0.0008, core=False)
    fl.cyl((ax0 - 0.004, yo - 0.0045, az1), (ax1 + 0.004, yo - 0.0045, az1), 0.002, SS, segs=10, core=False)
    fl.pop()
    # OPEN / CLOSED sign: a printed plate on a cord from a suction hook on the inside of the upper pane; the state turns
    # it 180 degrees about its cord, so OPEN or CLOSED faces the street.
    sx, sz = LW / 2 - 0.05, 1.47
    sh = asm.part("Sign_Hook", kind="hero", note="suction hook on the inner face of the upper pane, and the cord")
    sh.frame()
    sh.cyl((sx, s["gl1"], sz + 0.24), (sx, s["gl1"] + 0.004, sz + 0.24), 0.02, PW, segs=24, core=False)
    sh.cyl((sx, s["gl1"] + 0.004, sz + 0.24), (sx, s["gl1"] + 0.018, sz + 0.24), 0.005, PW, segs=12, core=False)
    sh.cyl((sx, s["gl1"] + 0.016, sz + 0.24), (sx, 0.040, sz + 0.205), 0.0012, PD, segs=6, core=False)
    sh.pop()
    sg = asm.part("Sign_OpenClosed", loc=(sx, 0.040, sz + 0.205), kind="hero",
                  motion=dict(kind="rotate", axis=(0, 0, 1), range=(0, 180), unit="deg"),
                  note="OPEN on the street face at 0 degrees (day), CLOSED at 180 (night)")
    sign_w, sign_h = 0.26, 0.10
    sg.frame()
    # two printed label plates back to back (S.label: the glyphs are cut into the top face, 16 segments round every
    # curve), 1.5 mm each, OPEN facing the street (-y), CLOSED the shop (+y); their backs meet at y 0.040 inside the
    # sign (opposite-facing, enclosed)
    for body, size, xdir, ydir in (("OPEN", 0.062, (1, 0, 0), (0, 0, 1)), ("CLOSED", 0.05, (-1, 0, 0), (0, 0, 1))):
        u, v = Vector(xdir), Vector(ydir)
        w_ = u.cross(v)
        at = Matrix(((u.x, v.x, w_.x, sx), (u.y, v.y, w_.y, 0.040), (u.z, v.z, w_.z, sz), (0, 0, 0, 1)))
        S.label(sg, body, size, PW, PD_PRINT, sign_w, sign_h, 0.0015, at=at, resolution=4, width=sign_w - 0.05,
                core=False)
    for dx in (-0.08, 0.08):
        sg.cyl((sx, 0.040, sz + 0.205), (sx + dx, 0.040, sz + sign_h / 2 - 0.004), 0.0009, PD, segs=6, core=False)
    sg.pop()
    asm.group("Sign", ["Open", "Closed"], "Closed")
    asm.poses[("Sign", "Closed")] = lambda a: A.move(a.get("Sign_OpenClosed"), axis=(0, 0, 1), deg=180)
    asm.group("Lock", ["Locked", "Unlocked"], "Locked")
    asm.poses[("Lock", "Locked")] = lambda a: A.move(a.get("Bolt"), translate=(0.019, 0, 0))
    asm.poses[("Lock", "Unlocked")] = lambda a: A.move(a.get("Thumb_Turn"), axis=(0, 1, 0), deg=90)
    asm.empty("Contact_Magnet", (LW - 0.30, s["yi"], LZ1 - 0.012),
              note="batch 04: the door contact's magnet, inside face of the top rail, 300 mm from the lock edge; the "
                   "reed half goes on the frame head's stop face opposite it")
    asm.empty("Cylinder_Face", (LW - BACKSET, yo - 0.011, LOCK_Z), note="pick target: the euro cylinder face, street side")
    asm.empty("Thumb_Turn_Grip", (LW - BACKSET, yi + 0.02, LOCK_Z), note="inside hand position")
    asm.reference += [
        dict(what="leaf depth", model_m=LT, ref_m=0.050, source="Schueco ADS 50.NI basic depth 50 mm (and the builder leaf)"),
        dict(what="stile width (medium stile)", model_m=STILE, ref_m=0.0889, source="Kawneer 350, 3-1/2 in"),
        dict(what="top rail", model_m=TOP, ref_m=0.0889, source="Kawneer 350, 3-1/2 in"),
        dict(what="bottom rail", model_m=BOT, ref_m=0.1651, source="Kawneer 350, 6-1/2 in"),
        dict(what="glass thickness", model_m=s["gl1"] - s["gl0"], ref_m=0.015, source="Stratobel Security Burglary 502-2 (P6B)"),
        dict(what="letter plate aperture width", model_m=0.25, ref_m=(0.23, 0.28), source="EN 13724 longitudinal insertion 230..280"),
        dict(what="letter plate aperture height", model_m=0.032, ref_m=(0.030, 0.035), source="EN 13724 insertion height 30..35"),
        dict(what="letter plate height above floor", model_m=MID_C, ref_m=(0.70, 1.70), source="EN 13724 mounting height"),
        dict(what="leaf width within the floor spring's range", model_m=LW, ref_m=(0.0, 1.10), source="dormakaba BTS 75 V, door to 1100 mm"),
    ]
    asm.integration += [
        "Replaces SM_Door_Leaf_Front_A under Doors/Front Door/Pivot, same root (4.48, 0, 0), yaw 0: the leaf box "
        "(0..1.06, 0.01..2.07, -0.025..0.025) is met by the stiles and rails within 0 mm.",
        "Sight (Sight.ThroughGlassMask): the single leaf collider must become the frame members on the default layer "
        "(hinge stile x 0..0.0889, lock stile 0.9711..1.06, top rail z 1.9811..2.07, lock rail 0.7556..0.8444, bottom "
        "rail 0.01..0.1751, all z -0.025..0.025 in the leaf frame) and two pane boxes on Sight.GlassLayer (upper x "
        "0.0889..0.9711, z 0.8444..1.9811; lower z 0.1751..0.7556), y -0.013..0.002; the leaf stays one Door.",
        "Glass states (round 2, ruling 1): Intact, Cracked, Broken; no Cut state (the door's P6B laminated glass "
        "refuses the cutter, as GlassPane says). Broken is the damage look of the same glass under a crowbar and is not "
        "wired as a way in for L1; if it is wired, it takes the GlassPane rules (crowbar only, loud, visible evidence) "
        "and no reach-through. Glass_Crazed is a second transparent material on the same part: sort it above M_Glass.",
        "Sign: Session day phase rotates Sign_OpenClosed to 0 (OPEN to the street), night to 180 (CLOSED).",
        "Lock: Locked throws Bolt 19 mm (+x); Unlocked (by hand from inside, or picked) retracts it and turns the "
        "thumb turn 90 degrees.",
        "Render-only projections: pull handle 102.5 mm to the street, push plate 1.5 mm, thumb turn 30 mm and the "
        "letter cowl 75 mm into the showroom, sign 66.5 mm; no colliders (batch 01 rule). Swing check: the pull "
        "handle passes the frame and reveal (the leaf turns outward, the handle leads away from the jamb).",
    ]
    asm.front = Vector((0, -1, 0))
    asm.sides = [("inside", Vector((0, 1, 0)))]
    asm.wear = _door_wear()
    return asm


SP_COWL = "Steel_Painted"
PD_PRINT = "Plastic_Dark"


def _door_wear():
    def wear(part, pt, n, conv):
        x, y, z = pt
        r = g = b = 0.0
        street = y < 0
        if part == "Leaf":
            if street and z < 0.3:
                r = 0.55 * (1.0 - z / 0.3)            # kick scuffs on the bottom rail
                b = 0.55 * (1.0 - z / 0.3)
            if conv > 0.3 and x > LW - 0.01 and 0.8 < z < 1.3:
                r = max(r, 0.5)                       # the lock edge, chipped where hands and keys go
            if street and n.z > 0.6:
                b = max(b, 0.5)
            if A.zone((x, y, z), (LW - BACKSET, -0.03, LOCK_Z), 0.03) > 0:
                r = max(r, 0.6 * A.zone((x, y, z), (LW - BACKSET, -0.03, LOCK_Z), 0.03))   # key scratches
        elif part == "Pull_Handle":
            g = A.zone((x, y, z), (PULL_X, y, 1.05), 0.09, soft=0.8)
            r = 0.25 * g
        elif part == "Push_Plate":
            g = A.zone((x, y, z), (LW - 0.041, y, 1.24), 0.07, soft=1.0)
        elif part == "Thumb_Turn":
            g = 0.8
        elif part == "Lock":
            r = 0.35 if street else 0.0
        elif part == "Letter_Flap":
            g = 0.5 * max(0.0, 1.0 - abs(x - LW / 2) / 0.1)
        return (r, g, b)
    return wear


def door_frame():
    asm = A.Assembly("SM_Door_Frame_Front_B", "FrameB",
                     role="Aluminium outer frame of the glazed entrance in the shopfront system: radiused pivot jamb, "
                          "lock jamb with hook-bolt keep, head with the light-seal stops, flush threshold plates, floor "
                          "spring cover and top pivot, perimeter silicone",
                     kind="prop", budget=3000,
                     footprint=((-0.02 - O, -0.025, 0.0), (1.08 - O, 0.055, 2.1)),
                     builder="Opening 'Front Door' (x 4.45..5.55, head 2.1) at the refitted root; LightingPass stops "
                             "(hinge stop from the jamb, latch stop to the jamb, 30 mm deep, 15 mm over the leaf)")
    asm.placements = [("Front Door Frame", (4.47 + O, 0.0, 0.0), 0.0, "Doors/Front Door root; replaces "
                       "SM_Door_Frame_Front_A and Lighting/Door Frames/Front Door render")]
    f = asm.part("Frame", kind="architecture", note="jambs, head, stops, keep, sealant")
    f.frame()
    j0, j1 = -0.02 - O, 1.08 - O              # reveal faces in root coordinates (-0.03, 1.07)
    yo, yi, ys = -0.025, 0.025, 0.055
    # pivot (hinge) jamb: the street half follows the leaf's swing radius (26 mm round the axis), so the slot a
    # plain jamb leaves beside a pivot leaf closes to 1 mm
    r = 0.026
    xa = -math.sqrt(r * r - yo * yo)
    ang0 = math.atan2(yo, xa)
    pts = [(j0, yo), (xa, yo)]
    for k in range(1, 12):
        a = ang0 + (-math.pi - ang0) * k / 11
        pts.append((r * math.cos(a), r * math.sin(a)))
    pts += [(-r, 0.001), (-0.001, 0.001), (-0.001, yi), (j0, yi)]
    outline = _ccw(pts)
    plate_at(f, outline, 0.0, 2.072, PC, (0, 0, 0), (1, 0, 0), (0, 1, 0), chamfer=0.0005)
    f.box((j0, yi, 0.0), (0.015, ys, 2.055), PC, bevel=0.0008, skip=("-z",))                 # hinge stop
    f.box((1.045, yi, 0.0), (j1, ys, 2.055), PC, bevel=0.0008, skip=("-z",))                 # latch stop
    f.box((j0, yi, 2.055), (j1, ys, 2.09), PC, bevel=0.0008)                                  # head stop
    f.box((1.061, yo, 0.0), (j1, yi, 2.072), PC, bevel=0.0005, skip=("-z",))                 # latch jamb
    f.box((j0, yo, 2.072), (j1, ys, 2.1), PC, bevel=0.0008)                                   # head
    # hook-bolt keep: a stainless strike on the latch jamb face with the bolt slot
    f.box((1.0605, -0.012, 0.88), (1.061, -0.005, 1.14), SS, core=False)
    f.box((1.0605, 0.005, 0.88), (1.061, 0.012, 1.14), SS, core=False)
    f.box((1.0605, -0.005, 0.88), (1.061, 0.005, 1.005), SS, core=False)
    f.box((1.0605, -0.005, 1.035), (1.061, 0.005, 1.14), SS, core=False)
    f.box((1.064, -0.005, 1.005), (1.066, 0.005, 1.035), PD, core=False)                      # the keep's dark pocket
    # perimeter silicone to the reveals and the soffit, both faces (no architraves on an aluminium frame)
    for y0, y1 in ((yo - 0.0001, yo + 0.006), (ys - 0.006, ys + 0.0001)):
        f.box((j0 - 0.004, y0, 0.0), (j0, y1, 2.1), PM, bevel=0.0012, skip=("-z",), core=False)
        f.box((j1, y0, 0.0), (j1 + 0.004, y1, 2.1), PM, bevel=0.0012, skip=("-z",), core=False)
    f.pop()
    th = asm.part("Threshold", kind="architecture", note="flush stainless threshold plates in the doorway and the "
                                                         "floor spring's cover plate (body 285 x 82 mm under it)")
    th.frame()
    cp = (-0.02, 0.285, -0.051, 0.051)          # cover plate over the 285 x 82 mm body round the axis
    th.box((cp[0], cp[2], 0.0), (cp[1], cp[3], 0.003), SS, bevel=0.0008, skip=("-z",), core=False)
    for x0_, x1_, y0, y1 in ((j0, j1, -0.1, cp[2] - 0.002), (j0, j1, cp[3] + 0.002, 0.1),
                             (cp[1] + 0.002, j1, cp[2] - 0.002, cp[3] + 0.002), (j0, cp[0] - 0.002, cp[2] - 0.002, cp[3] + 0.002)):
        th.box((x0_, y0, 0.0), (x1_, y1, 0.0025), SS, bevel=0.0012, skip=("-z",), core=False)
    for x in (0.02, 0.255):
        th.cyl((x, 0.0, 0.003), (x, 0.0, 0.0034), 0.004, SS, segs=12, caps=(False, True), core=False)
    th.cyl((0, 0, 0.003), (0, 0, 0.0055), 0.012, SS, segs=24, caps=(False, True), core=False)   # spindle boss
    th.pop()
    tp = asm.part("Top_Pivot", kind="hero", note="top centre pivot in the head on the leaf's axis")
    tp.frame()
    tp.box((-0.025, -0.012, 2.069), (0.045, 0.012, 2.072), SS, core=False)
    tp.cyl((0, 0, 2.07), (0, 0, 2.069), 0.006, SS, segs=12, core=False)
    tp.pop()
    asm.empty("Contact_Reed", (LW - 0.30, ys, 2.055),
              note="batch 04: the door contact's reed half on the head stop face, opposite the leaf's Contact_Magnet")
    asm.reference += [
        dict(what="floor spring body (cover plate over it)", model_m=(0.305, 0.102), ref_m=(0.285, 0.082),
             source="dormakaba BTS 75 V body 285 x 82 x 50; the cover plate is 10 mm over it each side (estimate)"),
    ]
    asm.integration += [
        "Replaces SM_Door_Frame_Front_A (pressed steel with architraves both faces: an interior frame, wrong for an "
        "aluminium shop entrance). Same root (4.48, 0, 0), yaw 0; the three stops keep the LightingPass light-seal "
        "position (hinge stop x -0.03..0.015, latch stop 1.045..1.07, head stop z 2.055..2.09, all z 0.025..0.055), so "
        "Lighting/Door Frames/Front Door stays as a ShadowsOnly caster (two coplanar stops otherwise flicker).",
        "The pivot jamb's street half is radiused 26 mm round the leaf axis: it clears the leaf at every angle 0..90 "
        "with 1 mm (the leaf's street corner sweeps 25 mm round the axis) and closes the 30 mm hinge-side slot.",
        "SecurityPass 'Front Door Contact' (y 2.13..2.19, z 0.1..0.13) no longer touches a frame (there is no "
        "architrave): batch 04 moves it to Contact_Reed on the head stop (Unity 5.18, 2.055, 0.055) with its magnet "
        "on the leaf (Contact_Magnet).",
    ]
    asm.front = Vector((0, -1, 0))
    asm.sides = [("inside", Vector((0, 1, 0)))]

    def wear(part, pt, n, conv):
        x, y, z = pt
        r = g = b = 0.0
        if part == "Threshold":
            mid = max(0.0, 1.0 - abs(x - 0.53) / 0.45)
            g = 0.7 * mid
            r = 0.4 * mid * (1.0 if conv > 0.2 else 0.5)
            b = 0.5 if (y < -0.06 or y > 0.07) else 0.15
        elif part == "Frame":
            if y < 0 and z < 0.25:
                b = 0.5 * (1.0 - z / 0.25)
            if conv > 0.3 and z < 0.3:
                r = 0.4
            if 0.9 < z < 1.2 and x > 1.0 and conv > 0.3:
                r = max(r, 0.35)
        return (r, g, b)
    asm.wear = wear
    return asm


def _ccw(pts):
    return pts if _area(pts) > 0 else list(reversed(pts))


# ---------------------------------------------------------------- fascia (round 2, ruling 3)
FASCIA_NAME = "DELACOURT"
FASCIA_LINE = "JEWELLERS  &  WATCHMAKERS"
FX0, FX1 = 0.3, 9.7               # Unity x: over the whole shopfront, 0.5 m past each window
FY0, FY1 = 2.55, 3.10             # bottom 50 mm over the window heads, top under the first-floor slab line
FACE = -0.15                      # board face (Unity z): 50 mm off the brick (z -0.1) on battens
BELL = (8.5, 2.8225)              # batch 04 SM_Sec_BellBox_A placement x, y (feature/M6-art-b04-security b747ffc)
BELL_SIZE = (0.197, 0.325, 0.0605)


def fascia():
    """A plain painted fascia board over the shopfront with built-up stainless letters (the shop's invented name) and
    a cut-vinyl trade line, an aluminium capping with a drip, a soffit to the brick and returned ends, and a clear
    panel at the east end for batch 04's bell box."""
    xc, yb = (FX0 + FX1) / 2, FY0
    asm = A.Assembly("SM_Shopfront_Fascia_A", "Fascia",
                     role="Fascia over the shopfront: 25 mm powder-coated aluminium tray on battens 50 mm off the "
                          "brick, aluminium capping with a drip, soffit and returned ends, built-up brushed stainless "
                          f"letters '{FASCIA_NAME}' and a cut-vinyl line '{FASCIA_LINE.split()[0]} & WATCHMAKERS', a "
                          "clear panel for the alarm bell box (batch 04) at the east end",
                     kind="hero", budget=8000, footprint=None,
                     builder="none: render only, new (the level has a brick band over the shopfront)")
    asm.placements = [("Fascia", (xc, yb, -0.1), 0.0, "new: Level/Exterior (render only, no collider)")]

    def f(xu, yu, zu):
        return (xu - xc, zu - (-0.1), yu - yb)

    bd = asm.part("Board", kind="architecture", note="fascia tray, soffit, returned ends, capping with a drip")
    bd.frame()
    bd.box(f(FX0, FY0, FACE), f(FX1, FY1, -0.1), PC, bevel=0.002, skip=("+y",))
    # capping: a sloped aluminium flashing over the board and the brick joint, with a 15 mm drip in front
    cap = [(0.0, 0.0), (0.0, 0.006), (-0.035, 0.012), (-0.072, 0.006), (-0.072, -0.015), (-0.066, -0.015),
           (-0.066, 0.0)]
    pts = [(-zz, yy) for zz, yy in cap]                    # (outward, up): outward = -z (Unity) = -y (Blender)
    outline = [(u_, v_) for u_, v_ in pts]
    plate_at(bd, list(reversed(outline)) if _area(outline) < 0 else outline, FX0 - 0.012 - xc, FX1 + 0.012 - xc,
             AL, (0, 0, FY1 - yb), (0, -1, 0), (0, 0, 1), core=False)
    bd.pop()
    lt = asm.part("Lettering", kind="hero", note=f"built-up brushed stainless letters '{FASCIA_NAME}', 12 mm deep, "
                                                 "cap height about 200 mm, bonded to the board; cut-vinyl trade line under them")
    lt.frame()
    name_x = 5.0
    u, v = Vector((1, 0, 0)), Vector((0, 0, 1))
    w_ = u.cross(v)

    def at(x, y, z):
        o = f(x, y, z)
        return Matrix(((u.x, v.x, w_.x, o[0]), (u.y, v.y, w_.y, o[1]), (u.z, v.z, w_.z, o[2]), (0, 0, 0, 1)))

    S.text(lt, FASCIA_NAME, 0.28, SS, depth=0.012, at=at(name_x, 2.905, FACE), resolution=10, core=False)
    S.label(lt, FASCIA_LINE, 0.06, PC, PW, 1.6, 0.07, 0.0006, at=at(name_x, 2.66, FACE), resolution=4, core=False)
    lt.pop()
    asm.empty("BellBox_Mount", f(BELL[0], BELL[1], FACE),
              note="batch 04 SM_Sec_BellBox_A: root here, yaw 180 (back on the fascia face); its x and y are batch 04's "
                   f"placement, its z moves from the brick (-0.1) to the board face ({FACE}); the panel x "
                   f"{BELL[0] - 0.25:.2f}..{BELL[0] + 0.25:.2f} is kept clear of lettering")
    asm.reference += [
        dict(what="fascia height", model_m=round(FY1 - FY0, 3), ref_m=(0.40, 0.70),
             source="typical high-street fascia board 400 to 700 mm (estimate; conservation-area shopfront guides "
                    "ask for a fascia in proportion to the shopfront, not looked up in this session)"),
        dict(what="letter cap height", model_m=0.20, ref_m=(0.15, 0.30), source="estimate for a 9.4 m fascia read "
             "from across the street"),
    ]
    asm.notes += [
        f"The shop's name '{FASCIA_NAME}' is invented (ART_BIBLE: no real brand); not checked against every real "
        "jeweller of that name.",
        "No illumination: the fascia reads at night under the middle street lamp (ART_BIBLE 5.2); a trough light "
        "would be a batch 04 fitting.",
    ]
    asm.integration += [
        f"New render-only object over the shopfront: root at ({xc}, {yb}, -0.1) (the brick face), yaw 0; board x "
        f"{FX0}..{FX1}, y {FY0}..{FY1}, z {FACE}..-0.1, capping to z -0.172 at y {FY1}..{FY1 + 0.012}; no collider "
        "(out of reach).",
        f"Bell box (batch 04): SM_Sec_BellBox_A moves from (8.5, 2.8225, -0.1) to BellBox_Mount (8.5, 2.8225, {FACE}), "
        f"yaw 180 unchanged; its Strobe_Point moves 50 mm south with it (world z -0.165 to {FACE - 0.065:.3f}).",
    ]
    asm.front = Vector((0, -1, 0))
    asm.lods = True

    def wear(part, pt, n, conv):
        x, y, z = pt
        r = g = b = 0.0
        if part == "Board":
            b = 0.35 + 0.35 * max(0.0, 1.0 - z / 0.15)      # streaks under the capping, dirt on the soffit edge
            if conv > 0.3:
                r = 0.2
        elif part == "Lettering":
            b = 0.2
        return (r, g, b)
    asm.wear = wear
    return asm
