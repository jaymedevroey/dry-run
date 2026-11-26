"""Hand tools of Batch08: lock pick set (picks, tension tools, zip case), crowbar, torch, key cards."""

import math

from mathutils import Matrix, Vector

from common import (AB, CG, CI, CPVC, CR, FN, GL, LED, MM, NW, PD, PM, PTB, PW, RG, S, TS, TSD, Tool, basis, rot)

PLANE_YZ = S.frame((0, 0, 0), (0, 1, 0), (0, 0, 1))     # plate coords (u, w, t) -> part (y, z, x)


def local_empty(t, name, part, loc, note=""):
    t.empties.append(dict(name=name, local=Matrix.Translation(Vector(loc)), parent=part, note=note,
                          tool_loc=part.root_matrix @ Vector(loc)))


# ---------------------------------------------------------------- lock pick set

PICK_T = 0.635 * MM          # 0.025 in
PICK_UT = 0.056              # tip, from u = 0 near the handle's front end
HANDLE_T = 3.6 * MM
HANDLE_U0 = -0.052


def pick_outline(kind):
    """Steel of a pick in (u along the blade, w height), counter-clockwise; shank bottom at w = -1 mm, shank 2.0 mm
    high (euro reduced profile) tapering to 1.3 mm over the last 20 mm. The tang runs 13 mm into the handle."""
    u0, ut, lo = -0.004, PICK_UT, -0.0010
    pts = [(u0, lo), (ut - 0.0004, lo)]
    if kind == "hook_short":
        top = [(ut, lo + 0.0004), (ut + 0.0002, 0.0018), (ut - 0.0001, 0.0026), (ut - 0.0007, 0.0028),
               (ut - 0.0012, 0.0024), (ut - 0.0013, 0.0010), (ut - 0.0020, 0.0003)]
    elif kind == "hook_deep":
        top = [(ut, lo + 0.0004), (ut + 0.0006, 0.0028), (ut + 0.0004, 0.0038), (ut - 0.0002, 0.0041),
               (ut - 0.0008, 0.0037), (ut - 0.0009, 0.0012), (ut - 0.0018, 0.0003)]
    elif kind == "half_diamond":
        top = [(ut, lo + 0.0005), (ut - 0.0035, 0.0024), (ut - 0.0045, 0.0024), (ut - 0.0090, 0.0003)]
    else:   # city rake: three peaks
        top = [(ut, lo + 0.0006), (ut - 0.0015, 0.0016), (ut - 0.0035, 0.0007), (ut - 0.0055, 0.0019),
               (ut - 0.0075, 0.0007), (ut - 0.0095, 0.0018), (ut - 0.0120, 0.0003)]
    return pts + top + [(ut - 0.020, 0.0003), (u0 + 0.012, 0.0010), (u0, 0.0010)]


def handle_outline():
    """Thermoplastic handle (u -0.052..0.0095): rounded tail, finger scallops on the lower edge, tapering nose."""
    tail = []
    for i in range(9):
        a = math.radians(90 + 180 * i / 8)
        tail.append((HANDLE_U0 + 0.0046 + 0.0046 * math.cos(a), 0.0046 * math.sin(a)))
    lower = [(-0.040, -0.0046), (-0.033, -0.0040), (-0.026, -0.0046), (-0.019, -0.0040), (-0.012, -0.0044),
             (-0.002, -0.0038), (0.006, -0.0032), (0.0095, -0.0026)]
    upper = [(0.0095, 0.0026), (0.006, 0.0032), (-0.010, 0.0040), (-0.030, 0.0044), (-0.042, 0.0046)]
    return tail + lower + upper


def build_pick(p, kind):
    S.plate(p, pick_outline(kind), -PICK_T / 2, PICK_T / 2, TS, at=PLANE_YZ)
    S.plate(p, handle_outline(), -HANDLE_T / 2, HANDLE_T / 2, RG, chamfer=0.0005, at=PLANE_YZ)
    for k in range(5):                      # moulded grip ribs on both faces
        u = -0.038 + k * 0.0055
        p.box((HANDLE_T / 2 - 0.0001, u - 0.0007, -0.0029), (HANDLE_T / 2 + 0.00035, u + 0.0007, 0.0029), RG, bevel=0.00012)
        p.box((-HANDLE_T / 2 - 0.00035, u - 0.0007, -0.0029), (-HANDLE_T / 2 + 0.0001, u + 0.0007, 0.0029), RG, bevel=0.00012)


def tray(m, outline, z0, z1, wall, floor_up, slot, lining_slot, lining_z):
    """A padded case half: a wall swept round the outline (chamfered outer edges) and a floor; lining on the floor.
    floor_up: the floor is at z0 (lower half) or at z1 (lid half)."""
    h = z1 - z0
    ft = 0.0040
    zs, h = (z0 + ft - 0.0006, z1 - z0 - ft + 0.0006) if floor_up else (z0, z1 - z0 - ft + 0.0006)
    sec = [(0.0015, 0.0), (wall, 0.0), (wall, h), (0.0015, h), (0.0, h - 0.0015), (0.0, 0.0015)]
    path = [(x, y, zs) for x, y in outline] + [(outline[0][0], outline[0][1], zs)]
    S.sweep(m, path, sec, slot, up=(0, 0, 1))
    ft = 0.0040
    # the outer panel covers the whole half (one sewn panel, piped to the side gusset: the wall ring)
    if floor_up:
        S.plate(m, outline, z0, z0 + ft, slot, chamfer=0.0022)
        S.plate(m, S.rounded_rect(_w(outline) - 2 * wall, _l(outline) - 2 * wall, 0.007, seg=3), z0 + ft, lining_z, lining_slot)
    else:
        S.plate(m, outline, z1 - ft, z1, slot, chamfer=0.0022)
        S.plate(m, S.rounded_rect(_w(outline) - 2 * wall, _l(outline) - 2 * wall, 0.007, seg=3), lining_z, z1 - ft, lining_slot)


def _w(o):
    return max(p[0] for p in o) - min(p[0] for p in o)


def _l(o):
    return max(p[1] for p in o) - min(p[1] for p in o)


def zip_coil(m, outline, zc, inset=0.0012):
    """Coil zip on the three free edges of a case half, one tooth per 2.5 mm; the spine (x = min) is sewn, no zip."""
    xmin = min(p[0] for p in outline)
    n = len(outline)
    ring = outline + [outline[0]]
    dense = []
    for i in range(n):
        a, b = Vector((*ring[i], 0)), Vector((*ring[i + 1], 0))
        steps = max(1, int((b - a).length / 0.0025))
        for s in range(steps):
            dense.append(a.lerp(b, s / steps))
    cx = (max(p[0] for p in outline) + xmin) / 2
    keep = [p for p in dense if p.x > xmin + 0.006]
    gaps = [(keep[(i + 1) % len(keep)] - keep[i]).length for i in range(len(keep))]
    br = max(range(len(keep)), key=lambda i: gaps[i])
    keep = keep[br + 1:] + keep[:br + 1]
    path = []
    for p in keep:
        d = Vector((p.x - cx, p.y, 0)).normalized()
        path.append((p.x - d.x * inset, p.y - d.y * inset, zc))
    secs = []
    for i in range(len(path)):
        k = 1.0 if i % 2 == 0 else 0.6
        secs.append([(x * k, y) for x, y in S.rect(0.0026, 0.0016)])
    S.sweep(m, path, secs, PD, up=(0, 0, 1))
    return path


def lock_pick_set():
    ref = [
        dict(what="pick steel thickness", ref_m=0.000635, source="0.025 in: Sparrows 'Hooker' set page (301 steel); "
             "M. Blaze, Notes on picking and torque tools (LAB, Peterson)", key="pick_t"),
        dict(what="tension tool (BOK) thickness", ref_m=0.000838, source="0.033 in, LAB torque tools (Blaze)", key="bok_t"),
        dict(what="tension tool (BOK) width", ref_m=0.00254, source="0.100 in, Falle-Safe bent torque tools (Blaze)", key="bok_w"),
        dict(what="pick overall length", ref_m=None, source="estimate 108 mm: the maker pages fetched give no length "
             "(a 4 to 4.5 in handled hook)", key="pick_l", estimate=True),
        dict(what="case closed, W x L x D", ref_m=None, source="estimate: zip wallet sized to its contents", key="case",
             estimate=True),
    ]
    t = Tool("SM_Tool_LockPick_Set", "LockPick", "Lock pick set: four handled picks (short hook, deep hook, half "
             "diamond, city rake), two tension tools (bottom and top of keyway), padded zip case. GDD 8 lock pick: 1 "
             "slot, tier 1 6 s, tier 2 14 s, 1 m noise, no damage", ref)
    L, W, R = 0.150, 0.085, 0.012
    spine_x = -W / 2
    outline = S.rounded_rect(W, L, R, seg=4)
    body = t.part("Case_Body", note="case, lower half: padded 1000D nylon tray, lining, two elastic loop rows")
    tray(body, outline, 0.0, 0.0114, 0.005, True, FN, NW, 0.0043)
    zip_coil(body, outline, 0.0114)
    xs = [-0.026, -0.013, 0.000, 0.013]
    for row_y, hgt, wid in ((-0.034, HANDLE_T, 0.012), (0.022, PICK_T * 1.5, 0.008)):
        path = [(-0.033, row_y, 0.0045)]
        for x in xs:
            hz = 0.0043 + hgt + 0.0005
            path += [(x - 0.0058, row_y, 0.0046), (x - 0.0045, row_y, hz), (x + 0.0045, row_y, hz), (x + 0.0058, row_y, 0.0046)]
        path.append((0.026, row_y, 0.0045))
        S.sweep(body, path, S.rect(0.0010, wid), NW, up=(0, 1, 0))
        for x in (-0.033, 0.026):                    # bar tacks where the loops are sewn down
            body.box((x - 0.0012, row_y - wid / 2, 0.0043), (x + 0.0012, row_y + wid / 2, 0.0049), NW)
    slider = t.part("Case_Slider", parent=body, loc=(spine_x + 0.0075, -L / 2 + 0.0035, 0.0122),
                    motion=dict(kind="path", travel_m=[0.0, 0.385], note="along the zip round the three free edges: "
                                "0 at the spine end y- (case open, as exported), 0.385 at the spine end y+ (closed)"))
    slider.box((-0.0034, -0.0055, -0.0018), (0.0034, 0.0055, 0.0018), TSD, bevel=0.0006)
    slider.box((-0.0012, -0.0110, -0.0012), (0.0012, -0.0045, 0.0004), TSD, bevel=0.0004)     # pull tab, hanging
    slider.box((-0.0028, -0.0135, -0.0118), (0.0028, -0.0095, -0.0006), RG, bevel=0.0010)    # rubber pull, down the end
    lid = t.part("Case_Lid", parent=body, loc=(spine_x, 0, 0.0122),
                 motion=dict(kind="rotate", axis=(0, -1, 0), travel_deg=[0, 180], note="0 closed (as exported), 180 open flat"))
    lid.push(Matrix.Translation((-spine_x, 0, -0.0122)))           # author the closed lid in root coordinates
    tray(lid, outline, 0.0122, 0.0240, 0.005, False, FN, NW, 0.0122 + 0.0118 - 0.0043)
    zip_coil(lid, outline, 0.0130)
    lid.pop()
    # mesh pocket on the lid lining, over the tension tools (lid coordinates: lining at z 0.0075, facing -z)
    lid.box((0.050, -0.064, 0.0038), (0.079, 0.000, 0.0044), NW)
    lid.box((0.050, -0.002, 0.0038), (0.079, 0.000, 0.0075), NW)
    flat = basis((0, 0, 1), (0, 1, 0), (-1, 0, 0))     # pick thickness -> +z, length +y, height -> -x
    names = (("HookShort", "hook_short"), ("HookDeep", "hook_deep"), ("HalfDiamond", "half_diamond"), ("Rake", "city_rake"))
    picks = []
    for i, (name, kind) in enumerate(names):
        p = t.part(f"Pick_{name}", parent=body, loc=(xs[i], -0.006, 0.0043 + HANDLE_T / 2 + 0.0001), rot3=flat,
                   note=f"pick, {kind.replace('_', ' ')}: 0.025 in steel, thermoplastic handle",
                   motion=dict(kind="free", note="lifted out of its loops; held at Grip_R_" + name))
        build_pick(p, kind)
        local_empty(t, f"Grip_R_{name}", p, (0, -0.021, 0), "pinch grip on the handle, blade horizontal, tip up")
        local_empty(t, f"Use_Point_{name}", p, (0, PICK_UT, 0.0006), "tip")
        picks.append(p)
    # tension tools lying on their edge in the lid pocket: long leg along lid +y, short leg along lid +x
    edge = basis((0, 0, -1), (1, 0, 0), (0, -1, 0))
    bok = t.part("Wrench_BOK", parent=lid, loc=(0.058, -0.040, 0.0075 - 0.00135), rot3=edge,
                 note="tension tool, bottom of keyway: 0.033 x 0.100 in flat stock folded to an L",
                 motion=dict(kind="free", note="held at Grip_L_BOK"))
    _bok(bok)
    tok = t.part("Wrench_TOK", parent=lid, loc=(0.068, -0.052, 0.0075 - 0.0017), rot3=edge,
                 note="tension tool, top of keyway: 0.050 in flat bar, serrated tip",
                 motion=dict(kind="free", note="held at Grip_L_TOK"))
    _tok(tok)
    local_empty(t, "Grip_L_BOK", bok, (0, 0, -0.045), "left index finger on the long leg")
    local_empty(t, "Use_Point_BOK", bok, (0, 0.011, 0), "short leg tip")
    local_empty(t, "Grip_L_TOK", tok, (0, 0, -0.055), "left index finger on the bar")
    local_empty(t, "Use_Point_TOK", tok, (0, 0.009, 0), "tip")
    t.checks.update(pick_t=PICK_T, bok_t=0.000838, bok_w=0.00254, pick_l=PICK_UT - HANDLE_U0 + 0.0002, case=(W, L, 0.0240))
    t.picks, t.lid, t.body, t.slider = picks, lid, body, slider
    t.front = Vector((0.2, -1, 0))
    return t


def _bok(p):
    """In its own frame: short leg 12 mm along +y at z = 0, a 1.6 mm fold, long leg 75 mm down -z."""
    th, w, r = 0.000838, 0.00254, 0.0016
    path = [(0, 0, -0.075), (0, 0, -r)]
    for i in range(1, 6):
        a = math.radians(90 * i / 6)
        path.append((0, r - r * math.cos(a), -r + r * math.sin(a)))
    path += [(0, r, 0), (0, 0.012, 0)]
    S.sweep(p, path, S.rect(th, w), TS, up=(1, 0, 0))


def _tok(p):
    th, w, r = 0.00127, 0.0032, 0.0015
    path = [(0, 0, -0.090), (0, 0, -r)]
    for i in range(1, 6):
        a = math.radians(90 * i / 6)
        path.append((0, r - r * math.cos(a), -r + r * math.sin(a)))
    path += [(0, r, 0), (0, 0.009, 0)]
    S.sweep(p, path, S.rect(th, w), TS, up=(1, 0, 0))
    for k in range(4):                               # serrations on the tip's top face
        y = 0.0040 + k * 0.0012
        p.box((-w / 2, y, th / 2 - 0.0001), (w / 2, y + 0.0005, th / 2 + 0.00025), TS)


# ---------------------------------------------------------------- crowbar

def crowbar():
    ref = [
        dict(what="overall length", ref_m=0.600, source="600 mm hex wrecking bar, KRT465002 class (varo.com: 600 mm, "
             "16 mm, 1.12 kg net)", key="length"),
        dict(what="hex across flats", ref_m=0.016, source="same (16 mm)", key="af"),
        dict(what="mass of the mesh at 7850 kg/m3", ref_m=1.12, source="same (1.12 kg net)", key="mass", unit="kg"),
    ]
    t = Tool("SM_Tool_Crowbar_A", "Crowbar", "Crowbar: 600 mm forged hex wrecking bar, gooseneck with split nail claw, "
             "offset chisel. GDD 8: 2 slots, tier 1 2 s, tier 2 5 s, 12 m burst, visible damage; laminated glazing 1.5 s", ref)
    bar = t.part("Bar", note="forged 16 mm hex bar, black powder coat, ground claw and chisel")
    AF = 0.016

    def hexsec():
        rc = AF / math.sqrt(3)
        pts = []
        for i in range(6):
            P = Vector((rc * math.cos(math.radians(30 + 60 * i)), rc * math.sin(math.radians(30 + 60 * i))))
            Q = Vector((rc * math.cos(math.radians(90 + 60 * i)), rc * math.sin(math.radians(90 + 60 * i))))
            for f in (0.05, 0.35, 0.65, 0.95):          # corners broken by 0.4 mm (forged, not machined)
                q = P.lerp(Q, f)
                pts.append((q.x, q.y))
        return pts

    H = hexsec()

    def flat(a_size, b_size):
        out = []
        for x, y in H:
            ang = math.atan2(y, x)
            c, s = math.cos(ang), math.sin(ang)
            e = 6.0
            r = 1.0 / ((abs(c) / (a_size / 2)) ** e + (abs(s) / (b_size / 2)) ** e) ** (1 / e)
            out.append((r * c, r * s))
        return out

    def blend(a, b, k):
        return [(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k) for (x0, y0), (x1, y1) in zip(a, b)]

    ys, yc = 0.2390, -0.2590
    path, secs, bright = [], [], []
    ang = math.radians(11)
    for f in (1.0, 0.96, 0.9, 0.8, 0.65, 0.48, 0.3, 0.14, 0.0):      # chisel: 62 mm, offset 11 degrees
        Lc = 0.062 * f
        path.append((0, ys + Lc * math.cos(ang), -Lc * math.sin(ang)))
        secs.append(blend(H, flat(0.0016 + 0.0124 * (1 - f) ** 1.6, 0.020), min(1.0, f * 1.25) ** 0.8))
        bright.append(f > 0.82)
    for y in (0.16, 0.06, -0.04, -0.14, yc + 0.02):
        path.append((0, y, 0))
        secs.append(H)
        bright.append(False)
    R = 0.033
    for i in range(15):                                              # gooseneck, radius 33 mm
        a = math.radians(-90 - 12.5 * i)
        path.append((0, yc + R * math.cos(a), R + R * math.sin(a)))
        secs.append(H)
        bright.append(False)
    last = Vector(path[-1])
    for f in (0.25, 0.5, 0.75, 1.0):                                 # claw neck flattening to 26 x 5 mm
        path.append(tuple(last + Vector((0, 0.0240 * f, -0.0085 * f))))
        secs.append(blend(H, flat(0.0050, 0.026), f))
        bright.append(f >= 1.0)
    path, secs, bright = path[::-1], secs[::-1], bright[::-1]
    S.sweep(bar, path, secs, PTB, up=(1, 0, 0), cap_slots=(PTB, TS),
            slot_fn=lambda i, k: TS if bright[i] and bright[i + 1] else PTB)
    p0, p1 = Vector(path[0]), Vector(path[1])
    d = (p0 - p1).normalized()
    o = p0 - d * 0.004
    # split claw: two tines forged from the flat, the nail slot opening from 1.6 to 7 mm, edges ground thin
    n_t = 9
    for sg in (-1, 1):
        tp, ts, tb = [], [], []
        for j in range(n_t):
            f = j / (n_t - 1)
            tp.append(tuple(o + d * (0.028 * f) + Vector((0, 0, 0))))
            e_in, e_out = 0.0008 + 0.0027 * f ** 1.3, 0.0130 - 0.0018 * f ** 2
            th = 0.0050 - 0.0036 * f ** 1.5
            w = e_out - e_in
            c = sg * (e_in + e_out) / 2
            sec = [(x_, y_ + c) for x_, y_ in S.rounded_rect(th, w, min(th, w) * 0.35, seg=2)]
            ts.append(sec)
            tb.append(f > 0.55)
        S.sweep(bar, tp, ts, PTB, up=(1, 0, 0), cap_slots=(PTB, TS),
                slot_fn=lambda i, k, tb=tb: TS if tb[i] and tb[i + 1] else PTB)
    claw_tip = o + d * 0.028
    t.empty("Grip_R", (0, -0.150, 0), note="right hand on the shank behind the gooseneck")
    t.empty("Grip_L", (0, 0.020, 0), note="left hand mid-shank: two-handed levering")
    t.empty("Use_Point", (0, ys + 0.062 * math.cos(ang), -0.062 * math.sin(ang)), note="chisel edge: door edge, glazing")
    t.empty("Use_Point_Claw", tuple(o + d * 0.016), note="claw nail slot")
    t.checks["af"] = AF
    t.studio = rot("Y", 90)
    t.front = Vector((0, 0, 1))
    t.claw_tip = claw_tip
    return t


# ---------------------------------------------------------------- torch

def torch():
    ref = [
        dict(what="length", ref_m=0.134, source="Fenix PD35 V3.0 maker data (fenixlighting.com): 134 mm; no brand on the model",
             key="length"),
        dict(what="head diameter", ref_m=0.0254, source="same: 25.4 mm", key="head"),
        dict(what="body tube diameter", ref_m=0.0228, source="same: 22.8 mm", key="tube"),
    ]
    t = Tool("SM_Gear_Torch_A", "Torch", "Torch: compact single-cell (18650) LED torch, hard-anodised A6061 body, "
             "knurled tube, tail switch, side mode button, pocket clip. Not in GDD 8 or ToolCatalog (GDD 12 open "
             "question 2): built as listed in ART_PIPELINE batch 8", ref)
    ax = S.frame((0, 0, 0), (1, 0, 0), (0, 0, -1))       # lathe z -> tool +y
    body = t.part("Body", note="tail cap, knurled tube, finned head, stainless bezel, lens, reflector, LED")
    prof = [(0.0, 0.0016), (0.0072, 0.0016), (0.0080, 0.0012), (0.0105, 0.0010), (0.0114, 0.0022),
            (0.0114, 0.0055), (0.0110, 0.0060), (0.0110, 0.0185), (0.0114, 0.0190), (0.0114, 0.0215),
            (0.0109, 0.0222), (0.0109, 0.0340), (0.0105, 0.0345), (0.0105, 0.0352), (0.0, 0.0352)]
    S.lathe(body, prof, AB, segs=28, at=ax)
    S.knurl(body, 0.0114, 0.0345, 0.0855, AB, cells=24, depth=0.00045, at=ax)
    S.knurl(body, 0.0112, 0.0062, 0.0183, AB, cells=24, depth=0.0004, at=ax)
    head = [(0.0, 0.0850), (0.0105, 0.0850), (0.0109, 0.0858), (0.0109, 0.0985), (0.0127, 0.1010),
            (0.0127, 0.1035), (0.0118, 0.1040), (0.0118, 0.1065), (0.0127, 0.1070), (0.0127, 0.1095),
            (0.0118, 0.1100), (0.0118, 0.1125), (0.0127, 0.1130), (0.0127, 0.1275), (0.0124, 0.1280)]
    bezel = [(0.0127, 0.1280), (0.0127, 0.1336), (0.0122, 0.1340), (0.0108, 0.1340), (0.0106, 0.1328), (0.0104, 0.1305)]
    refl = [(0.0102, 0.1300), (0.0030, 0.1190), (0.0, 0.1190)]
    pts = head + bezel + refl
    slots = [AB] * 15 + [TS] * 5 + [TS] + [TS] * 2
    S.lathe(body, pts, AB, segs=32, slots=slots, at=ax)
    S.lathe(body, [(0.0, 0.1300), (0.0104, 0.1300), (0.0104, 0.1316), (0.0, 0.1316)], GL, segs=32, at=ax)
    body.box((-0.0022, 0.1190, -0.0022), (0.0022, 0.1200, 0.0022), PW)
    body.box((-0.0014, 0.1199, -0.0014), (0.0014, 0.1212, 0.0014), LED, bevel=0.0003)
    S.lathe(body, [(0.0, 0.0189), (0.0118, 0.0189), (0.0122, 0.0192), (0.0122, 0.0211), (0.0118, 0.0213), (0.0, 0.0213)],
            TSD, segs=28, at=ax)
    clip = [(0, 0.0200, 0.0121), (0, 0.0240, 0.0128), (0, 0.0300, 0.0132), (0, 0.0620, 0.0125),
            (0, 0.0660, 0.0118), (0, 0.0680, 0.0119), (0, 0.0700, 0.0124)]
    S.sweep(body, clip, S.rect(0.0008, 0.0060), TSD, up=(1, 0, 0))
    S.cap_screw(body, S.frame((0, 0.0255, 0.0132), (1, 0, 0), (0, 1, 0)), 0.002, TSD, head=0.0032)
    side = t.part("Button_Mode", loc=(0.0, 0.1200, 0.0122),
                  motion=dict(kind="translate", axis=(0, 0, -1), travel_m=[0.0, 0.0006], note="mode button press"))
    S.lathe(side, [(0.0, 0.0), (0.0042, 0.0), (0.0042, 0.0007), (0.0036, 0.0016), (0.0, 0.0020)], RG, segs=16)
    tail = t.part("Button_Tail", loc=(0, 0.0016, 0),
                  motion=dict(kind="translate", axis=(0, 1, 0), travel_m=[0.0, 0.0015], note="tail switch press (on, off)"))
    S.lathe(tail, [(0.0, -0.0018), (0.0030, -0.0017), (0.0060, -0.0013), (0.0069, -0.0006), (0.0069, 0.0004),
                   (0.0, 0.0004)], RG, segs=24, at=ax)
    t.empty("Grip_R", (0, 0.060, 0), note="fist round the knurled tube, thumb on the tail switch")
    t.empty("Use_Point", (0, 0.1340, 0), note="lens centre: the spot light's origin, beam along +y")
    t.front = Vector((1, -0.3, 0))
    return t


# ---------------------------------------------------------------- key cards

CARD_W, CARD_H, CARD_T, CARD_R = 0.08560, 0.05398, 0.00076, 0.00318     # ISO/IEC 7810 ID-1


def card_outline(slot_hole):
    seg = 4
    o = S.rounded_rect(CARD_W, CARD_H, CARD_R, seg=seg)
    if not slot_hole:
        return o
    sy, hh, g = CARD_H / 2 - 0.0065, 0.0015, 0.000025
    k = 2 * (seg + 1) - 1                           # last point of the upper right corner; the top edge follows
    hole = list(reversed(S.rounded_rect(0.013, 0.003, 0.0014, seg=3, cy=sy)))     # clockwise
    j = next(i for i in range(len(hole)) if hole[i][1] > sy + hh - 1e-6 and hole[i][0] > 0)
    ring = hole[j:] + hole[:j]
    return o[:k + 1] + [(g, CARD_H / 2), (g, sy + hh)] + ring + [(-g, sy + hh), (-g, CARD_H / 2)] + o[k + 1:]


def card_body(p, level, slot_hole):
    S.plate(p, card_outline(slot_hole), -CARD_T / 2, CARD_T / 2, CPVC, chamfer=0.0 if slot_hole else 0.00012)
    face = CARD_T / 2
    band = CG if level == 1 else CR
    bh = 0.0140
    y1 = CARD_H / 2 - 0.0009
    if slot_hole:
        for cx, w in ((-0.0255, 0.0330), (0.0255, 0.0330)):
            S.plate(p, S.rounded_rect(w, bh, 0.0022, seg=3, cx=cx, cy=y1 - bh / 2), face, face + 0.00004, band)
    else:
        S.plate(p, S.rounded_rect(CARD_W - 0.0018, bh, 0.0022, seg=3, cy=y1 - bh / 2), face, face + 0.00004, band)
    if level == 1:
        g = [(-4.0, -7.0), (4.0, -7.0), (4.0, -5.0), (1.5, -5.0), (1.5, 7.0), (-0.7, 7.0), (-4.3, 4.3), (-3.3, 2.8),
             (-1.4, 4.2), (-1.4, -5.0), (-4.0, -5.0)]
        S.plate(p, [(0.0290 + x_ * 0.00135, -0.0110 + y_ * 0.00135) for x_, y_ in g], face, face + 0.00005, band)
    else:
        S.text(p, str(level), 0.0260, band, depth=0.00005, resolution=3, at=Matrix.Translation((0.0290, -0.0110, face)))
    S.text(p, "STAFF", 0.0062, CI, depth=0.00004, resolution=2, at=Matrix.Translation((-0.0230, 0.0010, face)))
    S.text(p, "ACCESS LEVEL %d" % level, 0.0032, CI, depth=0.00004, resolution=1, at=Matrix.Translation((-0.0185, -0.0065, face)))
    S.text(p, "0417-%02d" % (12 + level), 0.0028, CI, depth=0.00004, resolution=1, at=Matrix.Translation((-0.0265, -0.0195, face)))
    p.box((-CARD_W / 2 + 0.005, -0.0060, -face - 0.00004), (CARD_W / 2 - 0.005, 0.0040, -face), CI)     # back: printed band


def key_card_l1():
    ref = [dict(what="card W x H x T", ref_m=(CARD_W, CARD_H, CARD_T), source="ISO/IEC 7810 ID-1: 85.60 x 53.98 x "
                "0.76 mm, corner radius 3.18 mm", key="card")]
    t = Tool("SM_Tool_KeyCard_L1", "CardL1", "Key card level 1: white PVC proximity card with a green band and a big 1, "
             "slot-punched, on a staff lanyard with a swivel J-hook. L1: the spare card on the staff room counter "
             "(JewellerBuilder 'Key Card L1')", ref)
    card = t.part("Card", note="ISO ID-1 card, level 1, slot punch")
    card_body(card, 1, slot_hole=True)
    lan = t.part("Lanyard", note="20 mm polyester lanyard with a breakaway clip, laid flat (900 mm loop)",
                 motion=dict(kind="cloth", note="flat-laid rest shape; drape with cloth or bones in Unity"))
    hy = CARD_H / 2 - 0.0065
    pts, ups = [], []
    n = 64
    y0 = hy + 0.040
    for i in range(n + 1):
        f = i / n
        a = math.radians(-90 + 360 * f)
        r = 1.0 - 0.84 * math.exp(-(f ** 2) / 0.004) - 0.84 * math.exp(-((f - 1.0) ** 2) / 0.004)
        wob = 0.012 * math.sin(f * 11.0) + 0.006 * math.sin(f * 23.0 + 1.0)
        x_ = (0.100 + wob) * math.cos(a) * r
        y_ = hy + 0.200 + (0.150 + wob * 0.5) * math.sin(a)
        tw = min(1.0, max(0.0, (f - 0.60) / 0.07))           # a half twist where the strap folded over
        z_ = 0.0006 + 0.0090 * math.sin(math.pi * tw)
        pts.append((x_, y_, z_))
    pts = pts[2:-2]
    pts = [(-0.0050, y0 - 0.004, 0.0012)] + pts + [(0.0050, y0 - 0.004, 0.0012)]
    for i, p in enumerate(pts):
        f = i / (len(pts) - 1)
        tw = min(1.0, max(0.0, (f - 0.60) / 0.07)) * math.pi
        a = Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])
        side = a.cross(Vector((0, 0, 1))).normalized()
        ups.append(tuple(Vector((0, 0, 1)) * math.cos(tw) + side * math.sin(tw)))
    S.sweep(lan, pts, S.rect(0.020, 0.0008), NW, up=ups)
    top = Vector(pts[len(pts) // 2])
    lan.box((top.x - 0.0125, top.y - 0.0075, top.z - 0.0018), (top.x + 0.0125, top.y + 0.0075, top.z + 0.0042), PD, bevel=0.0012)
    hook = t.part("Hook", note="nickel swivel J-hook with crimp ferrule",
                  motion=dict(kind="free", note="swivel: free rotation about the hook axis"))
    hook.box((-0.0115, y0 - 0.012, 0.0001), (0.0115, y0, 0.0042), TSD, bevel=0.0008)
    y0 = y0 - 0.002
    S.lathe(hook, S.chamfered_cyl(0.0032, 0.0, 0.006, 0.0006), TS, segs=16,
            at=S.frame((0, y0 - 0.010, 0.0022), (1, 0, 0), (0, 0, 1)))
    jp = [(0, y0 - 0.016, 0.0022), (0, hy + 0.0045, 0.0022), (0, hy + 0.0012, 0.0012), (0, hy, 0.0),
          (0, hy - 0.0008, -0.0014), (0, hy - 0.0004, -0.0026), (0, hy + 0.0020, -0.0030), (0, hy + 0.0050, -0.0022)]
    S.sweep(hook, jp, S.circle(0.0009, 8), TS, up=(1, 0, 0))
    t.empty("Grip_R", (0.012, -0.012, 0), note="card held between thumb and fingers, face out")
    t.empty("Use_Point", (0, 0, -CARD_T / 2), note="card centre, presented to the reader target")
    t.checks["card"] = (CARD_W, CARD_H, CARD_T)
    t.front = Vector((0, -0.6, 1))
    return t


def key_card_l2():
    ref = [dict(what="card W x H x T", ref_m=(CARD_W, CARD_H, CARD_T), source="ISO/IEC 7810 ID-1", key="card"),
           dict(what="badge reel housing diameter", ref_m=None, source="estimate 32 mm: the common retractable badge reel",
                key="reel", estimate=True)]
    t = Tool("SM_Tool_KeyCard_L2", "CardL2", "Key card level 2: the night guard's card, PVC card with a red band and a "
             "big 2 in a rigid holder, on a retractable reel clipped to his belt (Pickpocket; IntelSubject 'level 2, on "
             "a belt')", ref)
    disc = S.frame((0, 0, 0), (1, 0, 0), (0, 1, 0))
    reel = t.part("Reel", note="retractable badge reel: 32 mm housing, spring-steel belt clip, rivet")
    S.lathe(reel, [(0.0, -0.0045), (0.0152, -0.0045), (0.0160, -0.0037), (0.0160, 0.0037), (0.0152, 0.0045),
                   (0.0, 0.0045)], PD, segs=32, at=disc)
    S.lathe(reel, [(0.0, 0.0044), (0.0128, 0.0044), (0.0128, 0.0052), (0.0122, 0.0056), (0.0, 0.0056)], PM, segs=32, at=disc)
    S.lathe(reel, S.chamfered_cyl(0.0022, 0.0, 0.0040, 0.0006), PD, segs=12,
            at=S.frame((0, -0.0150, 0), (1, 0, 0), (0, 0, 1)))
    clip = [(0, 0.0120, -0.0045), (0, 0.0160, -0.0058), (0, 0.0168, -0.0072), (0, 0.0150, -0.0084),
            (0, 0.0080, -0.0086), (0, -0.0120, -0.0076), (0, -0.0140, -0.0068)]
    S.sweep(reel, clip, S.rect(0.0008, 0.0110), TS, up=(1, 0, 0))
    S.lathe(reel, S.chamfered_cyl(0.0021, -0.0050, -0.0042, 0.0004), TS, segs=12,
            at=Matrix.Translation((0, 0.0040, 0)))
    cord = t.part("Cord", parent=reel, loc=(0, -0.0190, 0),
                  motion=dict(kind="scale", axis=(0, -1, 0), travel_m=[0.020, 0.600],
                              note="nylon cord paid out from the reel; scale along -y with the holder's travel"))
    cord.cyl((0, 0, 0), (0, -0.020, 0), 0.00045, NW, segs=6)
    holder = t.part("CardHolder", parent=reel, loc=(0, -0.0390, 0),
                    motion=dict(kind="translate", axis=(0, -1, 0), travel_m=[0.0, 0.580],
                                note="holder pulled from the reel to a reader"))
    holder.box((-0.0040, -0.0060, -0.0007), (0.0040, 0.0010, 0.0007), TSD, bevel=0.0003)
    holder.box((-0.0065, -0.0270, -0.0006), (0.0065, -0.0055, 0.0006), NW, bevel=0.0003)
    S.lathe(holder, S.chamfered_cyl(0.0034, 0.0006, 0.0020, 0.0004), TS, segs=16, at=Matrix.Translation((0, -0.0200, 0)))
    fw, fh, ft = 0.0900, 0.0585, 0.0022
    hy = -0.0270 - 0.0050 - fh / 2
    holder.push(Matrix.Translation((0, hy, 0)))
    S.plate(holder, S.rounded_rect(fw, fh, 0.0045, seg=4), -ft / 2, -CARD_T / 2 - 0.00005, PD, chamfer=0.0002)
    for (x0, y0, x1, y1) in ((-fw / 2, -fh / 2, fw / 2, -fh / 2 + 0.0030), (-fw / 2, fh / 2 - 0.0030, fw / 2, fh / 2),
                             (-fw / 2, -fh / 2, -fw / 2 + 0.0025, fh / 2), (fw / 2 - 0.0025, -fh / 2, fw / 2, fh / 2)):
        holder.box((x0, y0, -ft / 2), (x1, y1, ft / 2), PD, bevel=0.0004)
    holder.box((-0.0090, fh / 2 - 0.0010, -0.0008), (0.0090, fh / 2 + 0.0052, 0.0008), PD, bevel=0.0005)
    holder.box((-0.0045, fh / 2 + 0.0012, -0.0009), (0.0045, fh / 2 + 0.0034, 0.0009), "Rubber_Grip")
    holder.pop()
    card = t.part("Card", parent=holder, loc=(0, hy, 0), note="ISO ID-1 card, level 2")
    card_body(card, 2, slot_hole=False)
    local_empty(t, "Grip_R", holder, (0.014, hy - 0.016, 0), "holder pinched at its lower corner")
    local_empty(t, "Use_Point", holder, (0, hy, -0.0011), "card centre, to the reader target")
    t.empty("Belt_Clip", (0, 0.0, -0.0080), note="where the clip grips the belt")
    t.checks["card"] = (CARD_W, CARD_H, CARD_T)
    t.checks["reel"] = 0.032
    t.front = Vector((0, -0.6, 1))
    return t
