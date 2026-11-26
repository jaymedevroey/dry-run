"""Hand tools of Batch08: lock pick set (picks, tension tools, zip case), crowbar, torch, key cards."""

import math

from mathutils import Matrix, Vector

import common as C
from common import (AB, CG, CI, CPVC, CR, FL, FN, GL, LED, MM, NW, PD, PM, PTB, PTBW, PW, RG, S, TS, TSD, Tool, ZC, basis,
                    rot)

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


def _poly_interp(pts, u):
    pts = sorted(pts)
    if u <= pts[0][0]:
        return pts[0][1]
    for (u0, w0), (u1, w1) in zip(pts, pts[1:]):
        if u0 <= u <= u1:
            return w0 + (w1 - w0) * (u - u0) / max(1e-9, u1 - u0)
    return pts[-1][1]


HANDLE_LOWER = [(-0.0475, -0.0046), (-0.040, -0.0046), (-0.033, -0.0040), (-0.026, -0.0046), (-0.019, -0.0040),
                (-0.012, -0.0044), (-0.002, -0.0038), (0.006, -0.0032), (0.0095, -0.0026)]
HANDLE_UPPER = [(-0.0475, 0.0046), (-0.042, 0.0046), (-0.030, 0.0044), (-0.010, 0.0040), (0.006, 0.0032), (0.0095, 0.0026)]


def build_pick(p, kind):
    """Steel blade (0.025 in) in a moulded handle of rounded section; the thumb area carries eight grip ribs, 0.5 mm
    deep at a 3 mm pitch (round 3: each rib has its valley ring; before, crest met crest and no rib stood)."""
    S.plate(p, pick_outline(kind), -PICK_T / 2, PICK_T / 2, TS, at=PLANE_YZ)
    us = [HANDLE_U0 + 0.0003, HANDLE_U0 + 0.0013, HANDLE_U0 + 0.0030, HANDLE_U0 + 0.0046]
    crests = []
    u = -0.0330                                       # the ribs sit where thumb and finger pinch (Grip_R, u -21 mm)
    us.append(u - 0.0009)                             # the valley before the first rib
    for _ in range(8):
        us += [u, u + 0.0012, u + 0.0021]             # crest, crest, the valley after it
        crests.append(u + 0.0006)
        u += 0.0030
    us += [-0.006, 0.000, 0.0050, 0.0095]
    us = sorted(set(round(x, 5) for x in us if x > HANDLE_U0))
    nr = len(us)

    def point(i, k):
        uu = us[i]
        lo, hi = _poly_interp(HANDLE_LOWER, uu), _poly_interp(HANDLE_UPPER, uu)
        c, b = (lo + hi) / 2, (hi - lo) / 2
        a = HANDLE_T / 2
        if uu < HANDLE_U0 + 0.0046:                  # the rounded tail
            f = (uu - HANDLE_U0) / 0.0046
            s_ = math.sqrt(max(0.0, 1 - (1 - f) ** 2))
            b *= max(0.15, s_)
            a *= max(0.35, s_ ** 0.5)
        if any(abs(uu - (cr - 0.0006)) < 1e-6 or abs(uu - (cr + 0.0006)) < 1e-6 for cr in crests):
            a *= 1.0 + 0.0005 / (HANDLE_T / 2)        # grip rib crest, 0.5 mm proud
        th = 2 * math.pi * k / 10
        se = 2.6
        cx, sy = math.cos(th), math.sin(th)
        rx = abs(cx) ** (2 / se) * math.copysign(1, cx)
        ry = abs(sy) ** (2 / se) * math.copysign(1, sy)
        return Vector((-a * rx, uu, c + b * ry))

    S.tube(p, point, 10, nr, RG)


# The soft zip wallet (round 3): each half is one closed soft shell, no tray walls and no rim round the panel.
LP_W, LP_L, LP_R, LP_T, LP_SEG = 0.084, 0.156, 0.013, 0.023, 8     # outline, corner radius, closed thickness, corner segments
LP_SEAM = LP_T / 2                                                  # the zip seam, mid height
LP_FLOOR = 0.0043                                                   # lining floor above the centre of the outer panel
# Profile of the lower half from the middle of its lining to the middle of its outer panel: (inset from the outline,
# z, slot of the band that follows). The lid is the same profile mirrored about the seam.
LP_PROFILE = [
    (0.0300, 0.00430, FL),       # lining floor
    (0.0048, 0.00430, FL),
    (0.0040, 0.00500, FL),       # inner wall
    (0.0037, 0.01090, FL),
    (0.0033, 0.01120, NW),       # the rim: the zip tape sewn along it
    (0.0005, 0.01120, FN),
    (0.0000, 0.01070, FN),       # the side wall, convex: 1.2 mm of belly
    (-0.0008, 0.00900, FN),
    (-0.0012, 0.00700, FN),
    (-0.00095, 0.00540, FN),
    (-0.0003, 0.00440, NW),      # the 8 mm binding over the shoulder, 0.45 mm proud
    (-0.00075, 0.00425, NW),
    (0.0003, 0.00310, NW),
    (0.0022, 0.00260, NW),
    (0.0046, 0.00260, NW),
    (0.0049, 0.00305, FN),       # the panel, crowned: its centre stands 2.6 mm above the binding
    (0.0080, 0.00215, FN),
    (0.0125, 0.00120, FN),
    (0.0180, 0.00050, FN),
    (0.0250, 0.00012, FN),
    (0.0330, 0.00000, FN),
]


def soft_shell(m, lid=False):
    """One half of the wallet as a single closed shell: lining floor, inner wall, rim with the zip tape, convex side
    wall, binding over the shoulder, crowned outer panel. Corners keep a 13 mm radius at the outline (8 segments)."""
    def ring(d):
        return S.rounded_rect(LP_W - 2 * d, LP_L - 2 * d, max(LP_R - d, 0.24 * (LP_W / 2 - d)), seg=LP_SEG)

    rings = [ring(d) for d, _, _ in LP_PROFILE]
    n = len(rings[0])

    def point(i, k):
        z = LP_PROFILE[i][1]
        x, y = rings[i][k if lid else n - 1 - k]
        return Vector((x, y, LP_T - z if lid else z))

    S.tube(m, point, n, len(LP_PROFILE), FN, slot_fn=lambda i, k: LP_PROFILE[i][2], cap_slots=(FL, FN))


def zip_path(off=0.0002):
    """The coil chain's run round the three free edges, from the corner by the spine at y- to the one at y+."""
    out = S.rounded_rect(LP_W + 2 * off, LP_L + 2 * off, LP_R + off, seg=LP_SEG)
    k = 2 * (LP_SEG + 1)
    return [out[-1]] + out[:k] + [out[k]]


def zip_bead(m, lid=False):
    """Half of the coil zip: a half-round bead 2.5 mm wide just outside the seam edge (the two halves' beads meet as
    a 5 mm chain). The coils are normal detail: slot Zip_Coil, a rib every 1.25 mm along U, and these faces carry
    UVs that run along the chain (vertex layers u_run / v_run, common.run_uvs)."""
    zc = (LP_T - (LP_SEAM - 0.0013)) if lid else (LP_SEAM - 0.0013)
    path = [(x, y, zc) for x, y in zip_path()]
    sec = [(0.0, -0.00125), (0.0006, 0.0), (0.0, 0.00125), (-0.0009, 0.00095), (-0.00135, 0.0), (-0.0009, -0.00095)]
    lu = m.bm.verts.layers.float.get("u_run") or m.bm.verts.layers.float.new("u_run")     # before the vertices:
    lv = m.bm.verts.layers.float.get("v_run") or m.bm.verts.layers.float.new("v_run")     # a new layer drops them
    rings = S.sweep(m, path, sec, ZC, up=(0, 0, 1))
    run = 0.0
    for i, ring in enumerate(rings):
        if i:
            run += (Vector(path[i]) - Vector(path[i - 1])).length
        for k, v in enumerate(ring):
            v[lu] = run
            v[lv] = 0.0008 * k
    return run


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


def lock_pick_set():
    ref = [
        dict(what="pick steel thickness", ref_m=0.000635, source="0.025 in: Sparrows 'Hooker' set page (301 steel); "
             "M. Blaze, Notes on picking and torque tools (LAB, Peterson)", key="pick_t"),
        dict(what="tension tool (BOK) thickness", ref_m=0.000838, source="0.033 in, LAB torque tools (Blaze)", key="bok_t"),
        dict(what="tension tool (BOK) width", ref_m=0.00254, source="0.100 in, Falle-Safe bent torque tools (Blaze)", key="bok_w"),
        dict(what="pick overall length", ref_m=None, source="estimate 108 mm: the maker pages fetched give no length "
             "(a 4 to 4.5 in handled hook)", key="pick_l", estimate=True),
        dict(what="case closed with its slider and pull, W x L x D", ref_m=None, source="estimate: zip wallet sized "
             "to its contents", key="case", estimate=True),
        dict(what="case shell closed (both halves, no slider), W x L x D", ref_m=None, source="estimate; round 2 "
             "review: closed thickness 24 mm or less", key="case_shell", estimate=True),
    ]
    t = Tool("SM_Tool_LockPick_Set", "LockPick", "Lock pick set: four handled picks (short hook, deep hook, half "
             "diamond, city rake) with ribbed rounded handles, two tension tools (bottom and top of keyway), in a soft "
             "zip wallet: crowned 1000D panels, convex side walls, 8 mm binding, a 5 mm coil zip (a 2.5 mm coil bead on "
             "each tape) with a slider and rubber pull, 15 mm elastic loops with stitch bars, rubbed corners. GDD 8 "
             "lock pick: 1 slot, tier 1 6 s, tier 2 14 s, 1 m noise, no damage", ref)
    L, W = LP_L, LP_W
    spine_x = -W / 2
    body = t.part("Case_Body", note="case, lower half: soft shell (crowned panel, convex wall, binding, lining), zip "
                                    "tape and coil bead, elastic rows")
    soft_shell(body)
    zip_len = zip_bead(body)
    xs = [-0.026, -0.013, 0.000, 0.013]
    # round 3: the handle loops sit over the smooth tail of the handles (they covered the grip ribs)
    for row_y, hgt, wid in ((-0.047, HANDLE_T * 1.18, 0.015), (0.022, PICK_T * 1.5, 0.010)):
        path = [(-0.034, row_y, 0.0045)]
        for x in xs:
            hz = 0.0043 + hgt + 0.0006
            path += [(x - 0.0060, row_y, 0.0047), (x - 0.0040, row_y, hz), (x, row_y, hz + 0.0003),
                     (x + 0.0040, row_y, hz), (x + 0.0060, row_y, 0.0047)]
        path.append((0.027, row_y, 0.0045))
        S.sweep(body, path, S.rect(0.0011, wid), NW, up=(0, 1, 0))
        for x in [-0.034, 0.027] + [x_ + 0.0065 for x_ in xs[:-1]]:     # stitch bars between the picks
            body.box((x - 0.0008, row_y - wid / 2, 0.0043), (x + 0.0008, row_y + wid / 2, 0.0059), FL)
    # slider: rides the chain, nose along +x at the start of the run on the y+ edge (the wallet open); pull outward
    sy = L / 2 + 0.0009
    slider = t.part("Case_Slider", parent=body, loc=(spine_x + LP_R + 0.008, sy, LP_SEAM),
                    motion=dict(kind="path", travel_m=[0.0, round(zip_len - 0.016, 3)], note="along the coil chain round "
                                "the three free edges: 0 at the corner by the spine on the y+ edge (wallet open, as "
                                "exported), full travel at the corner by the spine on the y- edge (closed, turned half a "
                                "turn, the pull hanging off that end)"))
    slider.box((-0.0055, -0.0030, -0.0022), (0.0055, 0.0030, 0.0022), TSD, bevel=0.0007)
    slider.box((-0.0020, 0.0028, -0.0012), (0.0020, 0.0046, 0.0012), TSD, bevel=0.0004)     # pull bridge
    S.sweep(slider, [(0.0, 0.0040, 0.0), (0.0, 0.0075, -0.0008), (0.0, 0.0105, -0.0028)], S.rect(0.0026, 0.0011),
            TSD, up=(1, 0, 0))                                                              # pull tab
    S.sweep(slider, [(0.0, 0.0095, -0.0018), (0.0, 0.0130, -0.0040), (0.0, 0.0150, -0.0070), (0.0, 0.0156, -0.0092)],
            S.rounded_rect(0.0060, 0.0030, 0.0012, seg=1), RG, up=(1, 0, 0))                # rubber pull
    lid = t.part("Case_Lid", parent=body, loc=(spine_x, 0, LP_SEAM),
                 motion=dict(kind="rotate", axis=(0, -1, 0), travel_deg=[0, 180], note="0 closed (as exported), 180 open flat"))
    lid.push(Matrix.Translation((-spine_x, 0, -LP_SEAM)))           # author the closed lid in root coordinates
    soft_shell(lid, lid=True)
    zip_bead(lid, lid=True)
    lid.pop()
    lz = LP_T - LP_FLOOR - LP_SEAM                                  # the lid's lining, in the lid frame
    lid.box((0.050, -0.064, lz - 0.0037), (0.078, 0.000, lz - 0.0031), NW)   # mesh pocket for the tension tools
    lid.box((0.050, -0.002, lz - 0.0037), (0.078, 0.000, lz), NW)
    flat = basis((0, 0, 1), (0, 1, 0), (-1, 0, 0))     # pick thickness -> +z, length +y, height -> -x
    names = (("HookShort", "hook_short"), ("HookDeep", "hook_deep"), ("HalfDiamond", "half_diamond"), ("Rake", "city_rake"))
    picks = []
    for i, (name, kind) in enumerate(names):
        p = t.part(f"Pick_{name}", parent=body, loc=(xs[i], -0.006, 0.0043 + HANDLE_T / 2 + 0.0001), rot3=flat,
                   note=f"pick, {kind.replace('_', ' ')}: 0.025 in steel, ribbed thermoplastic handle",
                   motion=dict(kind="free", note="lifted out of its loops; held at Grip_R_" + name))
        build_pick(p, kind)
        local_empty(t, f"Grip_R_{name}", p, (0, -0.021, 0), "pinch grip on the handle, blade horizontal, tip up")
        local_empty(t, f"Use_Point_{name}", p, (0, PICK_UT, 0.0006), "tip")
        picks.append(p)
    edge = basis((0, 0, -1), (1, 0, 0), (0, -1, 0))
    bok = t.part("Wrench_BOK", parent=lid, loc=(0.058, -0.040, lz - 0.00135), rot3=edge,
                 note="tension tool, bottom of keyway: 0.033 x 0.100 in flat stock folded to an L",
                 motion=dict(kind="free", note="held at Grip_L_BOK"))
    _bok(bok)
    tok = t.part("Wrench_TOK", parent=lid, loc=(0.068, -0.052, lz - 0.0017), rot3=edge,
                 note="tension tool, top of keyway: 0.050 in flat bar, serrated tip",
                 motion=dict(kind="free", note="held at Grip_L_TOK"))
    _tok(tok)
    local_empty(t, "Grip_L_BOK", bok, (0, 0, -0.045), "left index finger on the long leg")
    local_empty(t, "Use_Point_BOK", bok, (0, 0.011, 0), "short leg tip")
    local_empty(t, "Grip_L_TOK", tok, (0, 0, -0.055), "left index finger on the bar")
    local_empty(t, "Use_Point_TOK", tok, (0, 0.009, 0), "tip")
    t.checks.update(pick_t=PICK_T, bok_t=0.000838, bok_w=0.00254, pick_l=PICK_UT - HANDLE_U0 + 0.0002, case=(W, L, LP_T))
    t.picks, t.lid, t.body, t.slider = picks, lid, body, slider
    t.slider_closed = (0.0, -2 * sy, 0.0)
    t.front = Vector((0.2, -1, 0))
    # rubbed corners: a patch of 8 to 10 mm on the shoulder of each outer corner, on both halves ('worn through')
    k = LP_R * (1 - math.sqrt(0.5))
    corners = [Vector((sx * (W / 2 - k), sy_ * (L / 2 - k), z)) for sx in (-1, 1) for sy_ in (-1, 1)
               for z in (0.0036, LP_T - 0.0036)]

    def wear(part, p, n, conv):
        if part.startswith("Pick"):
            return (0.0, 0.8, 0.0)                       # blade tips and the thumb area polished by use
        if part in ("Case_Body", "Case_Lid"):
            rub = max(C.zone(p, c, 0.0020, 2.0) for c in corners)
            return (0.15 * rub * conv, 0.0, 0.1 if part == "Case_Body" else 0.0, 0.75 * rub)
        return (0.2 * conv, 0.5, 0.0)

    t.wear = wear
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

CB_AF = 0.016               # hex across flats
CB_R = 0.050                # gooseneck bend radius to the centreline
CB_PHI = 182.0              # total turn of the gooseneck (claw tips point back along the shank, a little down)
CB_CLAW = 0.060             # the last 60 mm of the bend flatten into the claw
CB_OFFSET = 12.0            # chisel offset bend, degrees
CB_WEDGE = 0.048            # chisel: one straight wedge, 48 mm from the 16 mm bar to the edge (round 3)
CB_EDGE = 0.0018            # thickness of the chisel edge
CB_BEVEL = 0.012            # the ground bevel: the last 12 mm of the wedge's top face
CB_BEVEL_T = 0.0056         # thickness where the bevel starts (forged taper 16 to 5.6 mm, ground 5.6 to 1.8 mm)
CB_CHISEL_W = 0.025         # width at the edge
CB_TIP = 0.0023             # claw tine section thickness at the tip
CB_TIP_TAPER = 0.030        # the tines taper to it over their last 30 mm
CB_TIP_R = 0.003            # tine ends rounded in plan
# Section angles (degrees, 0 = the a axis = the inner side of the gooseneck, the top of the shank): three points round
# each broken hex corner, the middle of each flat, and a 0.5 mm forging seam on the flats at 60 and 240 degrees.
CB_THETA = []
for _k in range(6):
    _c = 30 + 60 * _k
    _f = 60 * _k
    if _f in (60, 240):
        CB_THETA += [_f - 1.8, _f, _f + 1.8]
    else:
        CB_THETA += [_f]
    CB_THETA += [_c - 5, _c, _c + 5]
CB_THETA = sorted(t % 360 for t in CB_THETA)


def cb_hex_r(t, seam=True):
    """Forged hex, flats at 0, 60.. degrees, corners rounded (r clamped 0.5 mm inside the sharp corner)."""
    k = round(t / 60.0) * 60.0
    d = math.radians(t - k)
    r = (CB_AF / 2) / math.cos(d)
    r = min(r, CB_AF / math.sqrt(3) - 0.0005)
    if seam and abs(((t - 60) + 180) % 360 - 180) < 0.5 or seam and abs(((t - 240) + 180) % 360 - 180) < 0.5:
        r += 0.00012
    return r


def cb_section(kind, f, seam=True):
    """Section at a station: kind 'hex', 'claw' (f 0..1 over the 60 mm flattening), 'chisel' (f 0..1 over the wedge)."""
    if kind == "hex":
        return S.polar(lambda t: cb_hex_r(t, seam), CB_THETA)
    if kind == "claw":
        s = max(0.0, 1.0 - f) * CB_CLAW               # distance from the tine tips along the bend
        k = min(1.0, f / 0.55) ** 1.2                 # hex to lens over the first 55 %
        f30 = 1.0 - CB_TIP_TAPER / CB_CLAW
        if s >= CB_TIP_TAPER:
            th = CB_AF - (CB_AF - 0.0080) * min(1.0, f / 0.55)
        else:                                          # round 3: a straight taper to the tip over the last 30 mm
            th30 = CB_AF - (CB_AF - 0.0080) * min(1.0, f30 / 0.55)
            th = CB_TIP + (th30 - CB_TIP) * s / CB_TIP_TAPER
        w = CB_AF + (0.030 - CB_AF) * (1 - (1 - min(1.0, f / 0.75)) ** 2)
        if s < CB_TIP_R:                               # tine ends rounded in plan (3 mm)
            w -= 2 * (CB_TIP_R - math.sqrt(max(0.0, CB_TIP_R ** 2 - (CB_TIP_R - s) ** 2)))
        e = 3.2 + 2.8 * max(0.0, 1.0 - s / CB_TIP_TAPER)      # the section squares up toward the tips
        se = S.superellipse_r(th / 2, w / 2, e=e)
        return S.polar(lambda t: cb_hex_r(t, False) * (1 - k) + se(t) * k, CB_THETA)
    # chisel (round 3): one straight wedge. The bottom face stays in line with the bar's bottom flat (a = -8 mm),
    # the top face runs straight from the full 16 mm to the edge, the ground bevel being its last 12 mm; the width
    # only grows, from the hex's 17.5 mm across corners to 25 mm at the edge (no waist).
    s = f * CB_WEDGE
    sb = CB_WEDGE - CB_BEVEL
    if s <= sb:
        th = CB_AF - (CB_AF - CB_BEVEL_T) * s / sb
    else:
        th = CB_BEVEL_T - (CB_BEVEL_T - CB_EDGE) * (s - sb) / CB_BEVEL
    w0 = 2 * (CB_AF / math.sqrt(3) - 0.0005)
    w = w0 + (CB_CHISEL_W - w0) * f ** 1.3
    k = min(1.0, f / 0.25)
    k = k * k * (3 - 2 * k)
    e = 2.0 + 5.0 * min(1.0, f / 0.6)
    co = -(CB_AF - th) / 2
    pts = []
    for t in CB_THETA:
        rh = cb_hex_r(t, False)
        c, sn = math.cos(math.radians(t)), math.sin(math.radians(t))
        pa = co + (th / 2) * math.copysign(abs(c) ** (2 / e), c)
        pb = (w / 2) * math.copysign(abs(sn) ** (2 / e), sn)
        # the hex squashed to the wedge's thickness and width, blended into the rounded rectangle: every station
        # is exactly th thick and w wide, so the top face is one straight line
        pts.append(((co + rh * c * th / CB_AF) * (1 - k) + pa * k, (rh * sn * w / w0) * (1 - k) + pb * k))
    return pts


def crowbar_path(ls):
    """Stations (point, kind, f) from the claw tips to the chisel edge, in the tool frame (y along, z up)."""
    st = []
    n_bend = 40
    arc_claw = math.degrees(CB_CLAW / CB_R)
    phis = [CB_PHI * (1 - i / n_bend) for i in range(n_bend + 1)]
    phis += [CB_PHI - math.degrees(s_ / CB_R) for s_ in (0.0005, 0.0014, 0.0030)]     # the rounded tine ends
    for phi in sorted(set(phis), reverse=True):        # from the claw tips (phi = CB_PHI) to the shank (phi = 0)
        p = (0.0, -CB_R * math.sin(math.radians(phi)), CB_R - CB_R * math.cos(math.radians(phi)))
        fc = (phi - (CB_PHI - arc_claw)) / arc_claw
        st.append((p, "claw", fc) if fc > 0 else (p, "hex", 0.0))
    # straight shank every 15 mm (enough rings for the scuffs and the hand polish)
    n_sh = int(ls / 0.015)
    for i in range(1, n_sh + 1):
        st.append(((0.0, ls * i / n_sh, 0.0), "hex", 0.0))
    # offset bend (radius 60 mm, 12 degrees down) then the wedge
    rb = 0.060
    a_end = math.radians(CB_OFFSET)
    for i in range(1, 5):
        a = a_end * i / 4
        st.append(((0.0, ls + rb * math.sin(a), -rb + rb * math.cos(a)), "hex", 0.0))
    p0 = Vector(st[-1][0])
    d = Vector((0.0, math.cos(a_end), -math.sin(a_end)))
    for i in range(1, 13):
        f = i / 12
        st.append((tuple(p0 + d * CB_WEDGE * f), "chisel", f))
    return st


def crowbar():
    ref = [
        dict(what="overall length", ref_m=0.600, source="600 mm hex wrecking bar, KRT465002 class (varo.com: 600 mm, "
             "16 mm, 1.12 kg net)", key="length"),
        dict(what="hex across flats", ref_m=0.016, source="same (16 mm)", key="af"),
        dict(what="mass of the mesh at 7850 kg/m3", ref_m=1.12, source="same (1.12 kg net)", key="mass", unit="kg"),
    ]
    t = Tool("SM_Tool_Crowbar_A", "Crowbar", "Crowbar: 600 mm forged hex wrecking bar: gooseneck (r 50 mm) flattening "
             "into a curved split nail claw, 12 degree offset chisel ground to a single bevel; worn black powder coat. "
             "GDD 8: 2 slots, tier 1 2 s, tier 2 5 s, 12 m burst, visible damage; laminated glazing 1.5 s", ref)
    bar = t.part("Bar", note="forged 16 mm hex bar, worn black powder coat, ground claw slot and chisel bevel, "
                             "forging seam, size stamp")

    def extent(ls):
        st = crowbar_path(ls)
        frames = S.path_frames([s[0] for s in st], (1, 0, 0))
        ys = []
        for (p, x, y, _), (_, kind, f) in zip(frames, st):
            for a, b in cb_section(kind, f):
                ys.append((p + x * a + y * b).y)
        return min(ys), max(ys)

    ls = 0.49
    for _ in range(4):                                 # shank length for exactly 600 mm overall
        lo, hi = extent(ls)
        ls += 0.600 - (hi - lo)
    st = crowbar_path(ls)
    path = [s[0] for s in st]
    secs = [cb_section(k, f) for _, k, f in st]
    n = len(st)
    nu = len(CB_THETA)
    # burrs and dents along the chisel edge: the last ring's points pushed back up to 0.35 mm
    last = []
    for k, (a, b) in enumerate(secs[-1]):
        last.append((a, b))
    frames = S.path_frames(path, (1, 0, 0))
    claw_n = sum(1 for s in st if s[1] == "claw")

    # round 3: no Stainless_Brushed patches on the bar: bare steel at both ends comes from the wear mask (the
    # fourth value of wear() below) and fades; only the cut nail slot keeps its ground faces
    def solid(m):
        def point(i, k):
            p, x, y, tt = frames[i]
            a, b = secs[i][k]
            q = p + x * a + y * b
            if i == n - 1:                               # dents in the edge
                q -= tt * (0.00035 * C.hash01((b * 1000, 3.0, 1.0)) ** 2)
            return q
        S.tube(m, point, nu, n, PTBW)

    # cutters: the V nail slot (2.5 mm at the throat, opening to 10 mm at the tips over 35 mm) through the claw, and
    # the size stamp "600" sunk 0.3 mm in the top flat near the gooseneck
    arc = 0.0
    slot_pts = []
    for i in range(claw_n + 1):
        slot_pts.append(i)
    lens = [0.0]
    for i in range(1, n):
        lens.append(lens[-1] + (Vector(path[i]) - Vector(path[i - 1])).length)
    s_end = 0.035
    cut_idx = [i for i in range(n) if lens[i] <= s_end + 1e-6]
    cut_idx.append(cut_idx[-1] + 1)

    def cutter(m):
        p0, x0, y0, t0 = frames[0]
        cpath = [tuple(Vector(p0) - t0 * 0.006)] + [path[i] for i in cut_idx]
        csec = []
        for j, pt in enumerate(cpath):
            s = 0.0 if j == 0 else lens[cut_idx[j - 1]]
            g = 0.010 - (0.010 - 0.0025) * min(1.0, s / s_end)
            csec.append(S.rect(0.020, g))
        S.sweep(m, cpath, csec, TS, up=(1, 0, 0))
        S.text(m, "600", 0.0050, PD, depth=0.0006, resolution=4,
               at=S.frame((0.0, 0.058, CB_AF / 2 - 0.0003), (0, 1, 0), (-1, 0, 0)))

    S.boolean(bar, solid, cutter)
    pc = Vector(path[-1])
    t.empty("Grip_R", (0, 0.045, 0), note="right hand on the shank behind the gooseneck: the long lever for the claw")
    t.empty("Grip_L", (0, 0.250, 0), note="left hand mid-shank: two-handed levering")
    t.empty("Use_Point", tuple(pc), note="chisel edge: the latch gap of a door, laminated glazing")
    claw_tip = Vector(path[0])
    t.empty("Use_Point_Claw", tuple(Vector(path[cut_idx[-2]])), note="claw nail slot throat")
    t.checks["af"] = CB_AF
    t.studio = rot("Y", 90)
    t.front = Vector((0, 0, 1))
    t.claw_tip = claw_tip
    chisel_tip = pc
    grips = (Vector((0, 0.045, 0)), Vector((0, 0.250, 0)))

    edge_dir = (Vector(path[-1]) - Vector(path[-2])).normalized()
    edge_up = frames[-1][1].copy()
    bend_c = Vector((0.0, 0.0, CB_R))
    t.cb = dict(path=path, frames=frames, edge_dir=edge_dir)

    def wear(part, p, nrm, conv):
        # working ends (round 3): the coat is worn through to bare steel (the fourth value): solid on the ground
        # bevel and the tine tips, fading over the next 5 to 10 mm into scratches along the bar that thin out by
        # 40 to 60 mm; chips of 1 to 4 mm on the arrises only (r), no mottle on the flats
        r = bare = 0.0
        s_ch = (chisel_tip - p).dot(edge_dir)
        in_claw = p.y < 0.0 or p.z > 0.03
        arris = min(1.0, 2.2 * conv)
        if in_claw:
            phi = math.degrees(math.atan2(-p.y, CB_R - p.z))
            if phi < -90.0:
                phi += 360.0
            s_cl = max(0.0, math.radians(CB_PHI - phi) * CB_R)
            if s_cl < 0.075:
                if abs(nrm.dot((bend_c - p).normalized())) > 0.5:      # the two wide faces of the claw
                    bare = C.ramp(s_cl, [(0.0, 1.0), (0.008, 1.0), (0.014, 0.55), (0.022, 0.40), (0.036, 0.26), (0.058, 0.0)])
                else:
                    bare = C.ramp(s_cl, [(0.0, 0.9), (0.005, 0.7), (0.014, 0.40), (0.035, 0.0)])
                bare = min(1.0, bare + 0.25 * conv * C.ramp(s_cl, [(0.0, 1.0), (0.060, 0.0)]))
                r = 0.6 * arris * C.ramp(s_cl, [(0.0, 1.0), (0.045, 1.0), (0.065, 0.0)])
        elif s_ch < 0.075:
            top = nrm.dot(edge_up)
            if top > 0.5:                                    # top face: the ground bevel is its last 12 mm
                bare = C.ramp(s_ch, [(0.0, 1.0), (0.012, 1.0), (0.016, 0.55), (0.020, 0.42), (0.032, 0.28), (0.055, 0.0)])
            elif top < -0.5:                                 # bottom face: scraped where it bears on the work
                bare = C.ramp(s_ch, [(0.0, 0.95), (0.008, 0.9), (0.014, 0.50), (0.026, 0.30), (0.050, 0.0)])
            else:
                bare = C.ramp(s_ch, [(0.0, 0.9), (0.004, 0.7), (0.012, 0.40), (0.035, 0.0)])
            bare = min(1.0, bare + 0.25 * conv * C.ramp(s_ch, [(0.0, 1.0), (0.060, 0.0)]))
            r = 0.9 * arris * C.ramp(s_ch, [(0.0, 1.0), (0.045, 1.0), (0.065, 0.0)])
        # scuffs along the shank: short patches (at most about 30 mm) where it was dropped and dragged
        if -0.01 < p.y < ls - 0.02 and abs(p.z) < 0.02:
            cell = math.floor(p.y / 0.03)
            h = C.hash01((cell, 1.7, 0.3))
            if h > 0.55:
                c = (cell + 0.5) * 0.03
                side = 1.0 if C.hash01((cell, 9.1, 2.0)) > 0.5 else -1.0
                facing = max(0.0, (nrm.x * side + 0.3 * nrm.z) / 1.3)
                r = max(r, (0.25 + 0.35 * conv) * max(0.0, 1 - abs(p.y - c) / 0.012) * facing * (h - 0.4) * 2)
        g = max(C.zone(p, grips[0], 0.045, 0.6), C.zone(p, grips[1], 0.050, 0.6)) * 0.85
        # round 3: the grime mask in the bend is gone: its dust mottle was what read as a cast surface on the claw
        return (r, g, 0.0, bare)

    t.wear = wear
    t.lods = True
    t.shank = ls
    return t


def crowbar_numbers(t):
    """Round 3: the working ends measured on the built mesh (vertex extents and ray casts), millimetres. Run with
    the tool at the origin in its rest pose."""
    import bpy
    from mathutils.bvhtree import BVHTree
    o = t.get("Bar").obj
    bvh = BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())
    path, frames, d = t.cb["path"], t.cb["frames"], t.cb["edge_dir"]
    tip, up, side = Vector(path[-1]), frames[-1][1], frames[-1][2]
    verts = [v.co.copy() for v in o.data.vertices]

    def span(pts, axis):
        vals = [p.dot(axis) for p in pts]
        return (max(vals) - min(vals)) if vals else None

    def hits(q, nrm):
        h1, h2 = bvh.ray_cast(q + nrm * 0.06, -nrm), bvh.ray_cast(q - nrm * 0.06, nrm)
        return (h1[0], h2[0]) if h1[0] is not None and h2[0] is not None else None

    def thick(q, nrm):
        h = hits(q, nrm)
        return None if h is None else (h[0] - h[1]).length

    def mm_(v, nd=2):
        return None if v is None else round(v * 1000, nd)

    edge = [v for v in verts if (tip - v).dot(d) < 0.0005]
    taper = None
    s = 0.001
    while s < 0.090 and taper is None:
        tk = thick(tip - d * s, up)
        if tk is not None and tk >= CB_AF - 0.00005:
            taper = s
        s += 0.0005
    widths, thicks = {}, {}
    for back in (1, 4, 8, 12, 16, 24, 32, 40, 48, 56, 64):
        h = hits(tip - d * (back / 1000.0), up)
        if h is None:
            continue
        thicks[str(back)] = mm_((h[0] - h[1]).length)
        widths[str(back)] = mm_(thick((h[0] + h[1]) / 2, side))
    wl = [widths[k] for k in sorted(widths, key=int) if widths[k] is not None]
    p0, x0, y0, t0 = frames[0]
    tipv = [v for v in verts if (v - p0).dot(t0) < 0.0003 and (v - p0).length < 0.020]
    lens = [0.0]
    for i in range(1, len(path)):
        lens.append(lens[-1] + (Vector(path[i]) - Vector(path[i - 1])).length)

    def tine(back, across=0.0085):
        i = min(range(len(path)), key=lambda j: abs(lens[j] - back))
        p, x, y, _ = frames[i]
        return thick(p + y * across, x)

    return {
        "chisel_edge_mm": mm_(span(edge, up)),
        "chisel_taper_mm": mm_(taper, 1),
        "claw_tip_mm": mm_(span(tipv, x0)),
        "chisel_width_at_edge_mm": mm_(span(edge, side)),
        "chisel_ground_bevel_mm": mm_(CB_BEVEL, 1),
        "chisel_thickness_by_mm_behind_edge": thicks,
        "chisel_width_by_mm_behind_edge": widths,
        "chisel_width_never_grows_going_back": all(a >= b - 0.02 for a, b in zip(wl, wl[1:])),
        "claw_tine_mm_1_behind_tip": mm_(tine(0.001)),
        "claw_tine_mm_10_behind_tip": mm_(tine(0.010)),
        "claw_tine_mm_20_behind_tip": mm_(tine(0.020)),
        "claw_tine_mm_30_behind_tip": mm_(tine(0.030)),
        "claw_tip_taper_mm": mm_(CB_TIP_TAPER, 1),
        "how": "chisel_edge_mm and claw_tip_mm: thickness of the end face (vertex extent of the last ring across "
               "the section); chisel_taper_mm: distance from the edge back to the first full 16 mm section (ray "
               "casts every 0.5 mm on the centre line); claw_tine_mm_*: ray cast through a tine 8.5 mm off the "
               "claw's centre line",
    }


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
    t.empty("Use_Point", (0, 0.1340, 0), note="lens centre: the spot light's origin, beam along the torch's length axis, Unity +z (Blender tool +y)")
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
    if slot_hole:                                    # the punched slot cut with a boolean (no bridge slit)
        sy = CARD_H / 2 - 0.0065
        S.boolean(p, lambda m: S.plate(m, card_outline(False), -CARD_T / 2, CARD_T / 2, CPVC, chamfer=0.00012),
                  lambda m: S.plate(m, S.rounded_rect(0.013, 0.003, 0.0014, seg=4, cy=sy), -0.001, 0.001, CPVC), weld=2e-5)
    else:
        S.plate(p, card_outline(False), -CARD_T / 2, CARD_T / 2, CPVC, chamfer=0.00012)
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
        S.text(p, str(level), 0.0260, band, depth=0.00010, resolution=6, weld=5e-5, at=Matrix.Translation((0.0290, -0.0110, face)))
    # print: every glyph curve at 16 or more segments (Batch02 ruling), 0.1 mm proud
    S.text(p, "STAFF", 0.0062, CI, depth=0.00010, resolution=5, weld=5e-5, at=Matrix.Translation((-0.0230, 0.0010, face)))
    S.text(p, "ACCESS LEVEL %d" % level, 0.0032, CI, depth=0.00012, resolution=4, weld=1.2e-4, at=Matrix.Translation((-0.0185, -0.0065, face)))
    S.text(p, "0417-%02d" % (12 + level), 0.0028, CI, depth=0.00012, resolution=4, weld=1.2e-4, at=Matrix.Translation((-0.0265, -0.0195, face)))
    if level == 1:                                    # a hairline scratch across the band and the print
        p.push(Matrix.Translation((-0.004, 0.008, face)) @ Matrix.Rotation(math.radians(-24), 4, "Z"))
        p.box((-0.016, -0.0001, 0.00003), (0.016, 0.0001, 0.00009), CPVC)
        p.pop()
    p.box((-CARD_W / 2 + 0.005, -0.0060, -face - 0.00004), (CARD_W / 2 - 0.005, 0.0040, -face), CI)     # back: printed band


def key_card_l1():
    ref = [dict(what="card W x H x T", ref_m=(CARD_W, CARD_H, CARD_T), source="ISO/IEC 7810 ID-1: 85.60 x 53.98 x "
                "0.76 mm, corner radius 3.18 mm", key="card")]
    t = Tool("SM_Tool_KeyCard_L1", "CardL1", "Key card level 1: white PVC proximity card with a green band and a big 1, "
             "slot-punched, on a staff lanyard with a swivel J-hook. L1: the spare card on the staff room counter "
             "(JewellerBuilder 'Key Card L1')", ref)
    card = t.part("Card", note="ISO ID-1 card, level 1, slot punch")
    card_body(card, 1, slot_hole=True)
    lan = t.part("Lanyard", note="20 mm woven polyester lanyard laid in a loose loop, breakaway safety clip at the neck",
                 motion=dict(kind="cloth", note="flat-laid rest shape; drape with cloth or bones in Unity"))
    hy = CARD_H / 2 - 0.0065
    y0 = hy + 0.040
    pts, ups = [], []
    n = 72                                            # 72 stations round the loop (at least 48 asked)
    for i in range(n + 1):
        f = i / n
        a_ = math.radians(-90 + 360 * f)
        pinch = 1.0 - 0.80 * math.exp(-(f ** 2) / 0.006) - 0.80 * math.exp(-((f - 1.0) ** 2) / 0.006)
        wob = 0.010 * math.sin(f * 2 * math.pi * 2 + 0.6) + 0.005 * math.sin(f * 2 * math.pi * 3 + 1.9)
        x_ = (0.105 + wob) * math.cos(a_) * pinch
        y_ = hy + 0.205 + (0.150 + wob * 0.6) * math.sin(a_)
        z_ = 0.0008 + 0.0022 * max(0.0, math.sin(f * 2 * math.pi * 3 + 0.4)) ** 2     # soft folds lying on the bench
        pts.append((x_, y_, z_))
    pts = pts[3:-3]
    pts = [(-0.0045, y0 - 0.004, 0.0012)] + pts + [(0.0045, y0 - 0.004, 0.0012)]
    for i, p in enumerate(pts):
        f = i / (len(pts) - 1)
        tilt = 0.22 * math.sin(f * 2 * math.pi * 3 + 0.4)              # the strap rolls a little into each fold
        a3 = Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])
        side = a3.cross(Vector((0, 0, 1))).normalized()
        ups.append(tuple((Vector((0, 0, 1)) * math.cos(tilt) + side * math.sin(tilt)).normalized()))
    S.sweep(lan, pts, S.rect(0.020, 0.0009), NW, up=ups)
    # breakaway safety clip at the neck: two moulded halves pressed together
    top = Vector(pts[len(pts) // 2])
    tdir = (Vector(pts[len(pts) // 2 + 1]) - Vector(pts[len(pts) // 2 - 1])).normalized()
    lan.push(S.frame(tuple(top), tuple(tdir), (-tdir.y, tdir.x, 0)))
    S.plate(lan, S.rounded_rect(0.0150, 0.0240, 0.0030, seg=3, cx=-0.0082), 0.0, 0.0050, PD, chamfer=0.0006)
    S.plate(lan, S.rounded_rect(0.0150, 0.0240, 0.0030, seg=3, cx=0.0082), 0.0, 0.0050, PD, chamfer=0.0006)
    lan.box((-0.0008, -0.0070, 0.0012), (0.0008, 0.0070, 0.0052), PM)                      # the release tongue
    lan.pop()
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
    t.wear = card_wear
    t.lods = True                                    # 0.40 m with its lanyard laid out
    return t


def card_wear(part, p, n, conv):
    """Cards: corners rubbed white, the lanyard and the holder handled."""
    if part == "Card":
        r = 0.0
        for sx in (-1, 1):
            for sy in (-1, 1):
                r = max(r, C.zone(Vector((p.x, p.y, 0)), (sx * CARD_W / 2, sy * CARD_H / 2, 0), 0.004, 1.0))
        return (0.7 * r, 0.0, 0.0)
    if part in ("Lanyard", "CardHolder"):
        return (0.3 * conv, 0.4, 0.0)
    return (0.2 * conv, 0.3, 0.0)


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
    t.wear = card_wear
    return t
