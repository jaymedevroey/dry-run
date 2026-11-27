"""Batch05: the loot of L1 as the game counts and carries it (JewellerBuilder.BuildHeist, SecurityPass display watch).

Eight pieces, each an eighth of a bag (GDD 13.13 #17), each built in the builder's box: three jewellery trays on the
safe's tray stand (rings, chains, earrings), the gold bar case on the strong room shelf, two watch boxes on the
stockroom shelf, the cash box on the office desk, the display watch in the east window. The game takes a piece whole
(Loot.Interact deactivates its object), so a piece has no taken state of its own; what stays behind is the stand
(SM_Safe_TrayStand_A, empty) and the display watch's cuff (SM_Prop_WatchStand_A). Closed and open states are built
for the boxes and the case (the game shows them closed; the open state is the review's look inside and a later
interaction's).

Model frame: x along the piece's long side, y into it (its front faces -y), z up; origin the plan centre of the
builder box, on its base.
"""

import math

from mathutils import Matrix, Vector

import common5 as K
from common5 import (AC, FF, GC, GL, GP, PB, PD, PN, PSW, PW, RG, S, SS, TSD, VEL, WV, Tool, mm)

# builder boxes (Unity min, max) and their placements
# round 2 (review ruling): the trays lie side by side on the safe's middle shelf; their Loot boxes move there
BOX = {
    "tray_rings": ((9.15, 0.843, 13.265), (9.42, 0.963, 13.425)),
    "tray_chains": ((9.15, 0.843, 13.095), (9.42, 0.963, 13.255)),
    "tray_earrings": ((9.15, 0.843, 12.925), (9.42, 0.963, 13.085)),
    "gold": ((6.95, 0.9, 12.3), (7.25, 1.0, 12.75)),
    "watchbox1": ((6.95, 0.9, 10.0), (7.25, 1.05, 10.4)),
    "watchbox2": ((6.95, 0.9, 10.6), (7.25, 1.05, 11.0)),
    "cash": ((0.65, 0.75, 10.65), (0.95, 0.9, 10.95)),
    "watch": ((7.65, 0.9, 0.4), (7.95, 0.98, 0.6)),
}
TRAY_L, TRAY_W, TRAY_H = 0.270, 0.160, 0.038
GOLD_DENSITY = 19.32e3          # kg/m3, 999.9 fine gold
TRAY_POSITIONS = {k: {"unity_min": list(BOX[k][0]), "unity_max": list(BOX[k][1]), "yaw": 0.0,
                      "note": "Loot box (pick-up volume, 120 mm); the tray model's base at y 0.843, 270 mm along x"}
                  for k in ("tray_rings", "tray_chains", "tray_earrings")}


def centre(key):
    mn, mx = BOX[key]
    return ((mn[0] + mx[0]) / 2, mn[1], (mn[2] + mx[2]) / 2)


def size(key):
    mn, mx = BOX[key]
    return tuple(round(b - a, 4) for a, b in zip(mn, mx))


# ---------------------------------------------------------------- shared pieces

def tray_shell(p, slot=WV, lining=VEL, inner_depth=0.006):
    """A display tray 270 x 160 x 38 mm: walnut-veneer shell, 8 mm walls, rounded 2 mm arrises, velvet floor
    `inner_depth` below the top of a 6 mm floor; returns the z of the velvet surface."""
    L, Wd, H, wall, floor = TRAY_L, TRAY_W, TRAY_H, 0.008, 0.006
    K.box(p, (-L / 2, -Wd / 2, 0.0), (L / 2, Wd / 2, floor), slot, bevel=0.0015)
    for sy in (-1, 1):
        y0 = -Wd / 2 if sy < 0 else Wd / 2 - wall
        K.box(p, (-L / 2, y0, floor), (L / 2, y0 + wall, H), slot, bevel=0.0015)
    for sx in (-1, 1):
        x0 = -L / 2 if sx < 0 else L / 2 - wall
        K.box(p, (x0, -Wd / 2 + wall, floor), (x0 + wall, Wd / 2 - wall, H), slot, bevel=0.0015)
    return floor


def ring(p, c, axis, R, band_w, band_t, slot, stone=None, stone_slot=GL, nu=14, nv=5):
    """A finger ring standing in a slit: centre c, its axis along `axis`; band of width band_w (along the axis) and
    thickness band_t (radial); stone: None, ("solitaire", d), ("trio", d), ("signet", w)."""
    at = S.axis_frame(Vector(c), Vector(c) + Vector(axis))
    # torus whose tube is an ellipse: radial half-thickness band_t/2, axial half-width band_w/2
    p.push(at)
    rings = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        ring_ = []
        for k in range(nv):
            b = 2 * math.pi * k / nv + math.pi / nv
            rr = R + band_t / 2 * math.cos(b)
            ring_.append(p._vert((rr * math.cos(a), rr * math.sin(a), band_w / 2 * math.sin(b)), True))
        rings.append(ring_)
    sl = p.slot(slot)
    for i in range(nu):
        a_, b_ = rings[i], rings[(i + 1) % nu]
        for k in range(nv):
            j = (k + 1) % nv
            p.bm.faces.new((a_[k], b_[k], b_[j], a_[j])).material_index = sl
    p.parts += 1
    p.pop()
    if stone is None:
        return
    top = Vector(c) + Vector((0, 0, R + band_t / 2))
    kind, d = stone
    if kind == "signet":
        K.box(p, (top.x - d / 2 * abs(axis[1]) - 0.0035 * abs(axis[0]), top.y - d / 2 * abs(axis[0]) - 0.0035 * abs(axis[1]), top.z - 0.0012),
              (top.x + d / 2 * abs(axis[1]) + 0.0035 * abs(axis[0]), top.y + d / 2 * abs(axis[0]) + 0.0035 * abs(axis[1]), top.z + 0.0012),
              slot, bevel=0.0004)
        return
    # a four-claw head (a small cone) and the stone(s)
    offs = [0.0] if kind == "solitaire" else [-d * 0.95, 0.0, d * 0.95]
    tangent = Vector(axis).cross(Vector((0, 0, 1))).normalized()      # along the band at its top
    for o in offs:
        oc = top + tangent * o
        dd = d if o == 0.0 else d * 0.7
        S.lathe(p, [(0.0, -0.0012), (dd * 0.28, -0.0012), (dd * 0.46, dd * 0.18), (0.0, dd * 0.18)], slot, segs=6,
                at=Matrix.Translation(oc))
        K.brilliant(p, oc + Vector((0, 0, dd * 0.43 + dd * 0.12)), dd, stone_slot, n=8)


def chain(p, path, w, slot, pitch=0.003):
    """A chain lying on velvet along a polyline: a twisted square section (rope chain), its twist every 1.5 pitches
    so the light runs along the links."""
    pts = []
    for a, b in zip(path, path[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / pitch))
        for i in range(n):
            pts.append(a + (b - a) * (i / n))
    pts.append(Vector(path[-1]))
    secs = []
    for i in range(len(pts)):
        # cable chain: each link a flat oval, every other one turned 90 degrees (the section alternates its long axis)
        a = w / 2
        b = w * 0.24
        if i % 2:
            a, b = b, a
        secs.append([(a, 0.0), (0.0, b), (-a, 0.0), (0.0, -b)])
    S.sweep(p, [tuple(q) for q in pts], secs, slot, up=(0, 0, 1))


def print_disc(p, r, z, marks, base_slot, ink_slot, n=36):
    """A flat disc of radius r at height z whose top face is cut into printed marks (constrained triangulation; each
    mark a closed polygon), its side and underside closed: no relief, nothing coplanar."""
    from mathutils.geometry import delaunay_2d_cdt
    verts, cons = [], []
    for poly in marks:
        b = len(verts)
        verts += poly
        cons += [(b + i, b + (i + 1) % len(poly)) for i in range(len(poly))]
    b_out = len(verts)
    verts += [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    cons += [(b_out + i, b_out + (i + 1) % n) for i in range(n)]
    ov, _, faces, orig, _, _ = delaunay_2d_cdt([Vector(v) for v in verts], cons, [], 0, 1e-9)

    def inside(pt, poly):
        hit = False
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            if (a[1] > pt[1]) != (b[1] > pt[1]) and a[0] + (pt[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) > pt[0]:
                hit = not hit
        return hit

    top = [p._vert((v.x, v.y, z), True) for v in ov]
    for f in faces:
        a, b, c = f
        cen = (ov[a] + ov[b] + ov[c]) / 3
        if cen.length > r + 1e-7:
            continue
        if (ov[b] - ov[a]).cross(ov[c] - ov[a]) < 0:
            b, c = c, b
        ink = any(inside(cen, poly) for poly in marks)
        p.bm.faces.new((top[a], top[b], top[c])).material_index = p.slot(ink_slot if ink else base_slot)
    where = {}
    for k, origs in enumerate(orig):
        for o in origs:
            where[o] = k
    outer = [top[where[b_out + i]] for i in range(n)]
    bot = [p._vert((ov[where[b_out + i]].x, ov[where[b_out + i]].y, z - 0.0004), True) for i in range(n)]
    sl = p.slot(base_slot)
    for i in range(n):
        j = (i + 1) % n
        p.bm.faces.new((bot[i], bot[j], outer[j], outer[i])).material_index = sl
    p.bm.faces.new(list(reversed(bot))).material_index = sl
    p.parts += 1


def rect_mark(cx, cy, w, h, ang):
    c, s = math.cos(ang), math.sin(ang)
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


# ---------------------------------------------------------------- the watch (hero and box versions)

def watch_head(p, at, hero=True, bezel_slot=GP, case_slot=SS, dial_slot=PW, hand_slot=GP):
    """A 40 mm automatic wristwatch head in the frame `at` (dial centre on the origin, face +z, 12 o'clock +y, crown at
    3 o'clock +x): case, lugs, bezel, crystal, dial with its minute track, applied indices, date window, hands,
    crown. Generic dial, no maker."""
    segs = 48 if hero else 16
    p.push(at)
    # case: back, mid-case and the bezel seat
    # (a ring round the dial: the dial sits on the case's seat at z 0.0012, under the crystal)
    if hero:
        S.lathe(p, [(0.0, -0.0080), (0.0150, -0.0080), (0.0175, -0.0062), (0.0195, -0.0040), (0.0197, 0.0010),
                    (0.0185, 0.0022), (0.0160, 0.0022), (0.0160, 0.0012), (0.0, 0.0012)], case_slot, segs=segs)
    else:
        S.lathe(p, [(0.0, -0.0080), (0.0170, -0.0080), (0.0197, -0.0040), (0.0197, 0.0022), (0.0160, 0.0022),
                    (0.0160, 0.0012), (0.0, 0.0012)], case_slot, segs=segs)
    # bezel: polished gold, sloped, inner edge round the crystal
    K.lathe_ring(p, 0.0160, 0.0194, 0.0022, 0.0046, bezel_slot, segs=segs, c=0.0012)
    # dial with the minute track (hero) and the date window
    marks = []
    if hero:
        for i in range(60):
            if i % 5 == 0:
                continue
            a = math.pi / 2 - 2 * math.pi * i / 60
            marks.append(rect_mark(0.0148 * math.cos(a), 0.0148 * math.sin(a), 0.0016, 0.00028, a))
    print_disc(p, 0.0158, 0.0016, marks, dial_slot, PD, n=segs)
    # applied indices: batons, double at 12; the 3 o'clock gives way to the date window
    for i in range(12):
        a = math.pi / 2 - 2 * math.pi * i / 12
        if i == 3 or (not hero and i % 3):
            continue
        r_ = 0.0122
        c = Vector((r_ * math.cos(a), r_ * math.sin(a), 0.0016))
        offs = [-0.0009, 0.0009] if i == 0 else [0.0]
        for o in offs:
            q = c + Vector((-math.sin(a), math.cos(a), 0)) * o
            p.push(Matrix.Translation(q) @ Matrix.Rotation(a, 4, "Z"))
            p.box((-0.0022, -0.00055, 0.0), (0.0022, 0.00055, 0.00045), hand_slot, bevel=0.00012 if hero else 0.0)
            p.pop()
    # date window at 3: a gold frame round a white date wheel with a dark figure stroke
    if hero:
        K.box(p, (0.0094, -0.0016, 0.0016), (0.0130, 0.0016, 0.0019), hand_slot)
        K.box(p, (0.0098, -0.0012, 0.0019), (0.0126, 0.0012, 0.00195), PW)
        K.box(p, (0.0106, -0.0008, 0.00195), (0.0109, 0.0008, 0.0020), PD)
        K.box(p, (0.0113, -0.0008, 0.00195), (0.0118, 0.0008, 0.0020), PD)
    # hands (10:09), centre cap
    hands = ((math.radians(90 - 304.5), 0.0085, 0.0013, hand_slot, 0.0021),
             (math.radians(90 - 54), 0.0128, 0.0010, hand_slot, 0.0024),
             (math.radians(90 - 200), 0.0140, 0.00030, case_slot, 0.0027))
    for ang, L_, w_, slot, z0 in (hands if hero else hands[:2]):
        p.push(Matrix.Rotation(ang, 4, "Z"))
        S.plate(p, [(-0.0020, -w_ * 0.5), (L_ * 0.85, -w_ * 0.5), (L_, 0.0), (L_ * 0.85, w_ * 0.5), (-0.0020, w_ * 0.5)],
                z0, z0 + 0.00025, slot)
        p.pop()
    if hero:
        S.lathe(p, [(0.0, 0.0021), (0.0011, 0.0021), (0.0011, 0.0030), (0.0, 0.0031)], hand_slot, segs=8)
    # crystal: sapphire, flat with a bevelled edge, seated in the bezel
    if hero:
        S.lathe(p, [(0.0, 0.0033), (0.0161, 0.0033), (0.0161, 0.0046), (0.0150, 0.0052), (0.0, 0.0053)], GL, segs=segs)
    else:
        S.lathe(p, [(0.0, 0.0033), (0.0161, 0.0033), (0.0161, 0.0050), (0.0, 0.0050)], GL, segs=segs)
    # lugs at 12 and 6, 20 mm apart inside
    for sy in (-1, 1):
        for sx in (-1, 1):
            x0 = sx * 0.0100
            x1 = sx * 0.0135
            K.box(p, (min(x0, x1), sy * 0.0130 if sy > 0 else -0.0245, -0.0058),
                  (max(x0, x1), 0.0245 if sy > 0 else -0.0130, 0.0004), case_slot, bevel=0.0009 if hero else 0.0)
    # crown at 3: fluted
    fl = 12 if hero else 4
    sec = [((0.0029 if k % 2 == 0 else 0.0026) * math.cos(math.pi * k / fl), (0.0029 if k % 2 == 0 else 0.0026) * math.sin(math.pi * k / fl))
           for k in range(fl * 2)]
    S.plate(p, sec, 0.0, 0.0034, case_slot, at=S.axis_frame((0.0196, 0.0, -0.0020), (0.04, 0.0, -0.0020)))
    p.pop()


def bracelet_on_oval(p, at, ay, az, t_from, t_to, links, hero=True, outer=SS, centre=GP):
    """A three-piece-link bracelet on an oval in the y-z plane of `at` (semi-axes ay, az, centred on its origin; the
    point at parameter t is (0, ay sin t, az cos t)), from t_from to t_to, the clasp at the bottom."""
    p.push(at)
    span = t_to - t_from
    n = links
    for i in range(n):
        t0 = t_from + span * i / n
        t1 = t_from + span * (i + 0.86) / n
        tm = (t0 + t1) / 2
        pt = Vector((0.0, ay * math.sin(tm), az * math.cos(tm)))
        tan = Vector((0.0, ay * math.cos(tm), -az * math.sin(tm))).normalized()
        L_ = (Vector((0.0, ay * math.sin(t1), az * math.cos(t1))) - Vector((0.0, ay * math.sin(t0), az * math.cos(t0)))).length
        fr = S.frame(pt, (1, 0, 0), tan)          # x across, y along, z out of the oval
        p.push(fr)
        clasp = abs(((tm % (2 * math.pi)) - math.pi)) < abs(span) / n * 0.6
        w_half = 0.0098
        if clasp:
            p.box((-0.0085, -L_ * 1.3, -0.0010), (0.0085, L_ * 1.3, 0.0022), outer, bevel=0.0004)
        else:
            for x0, x1, sl in ((-w_half, -0.0032, outer), (-0.0032, 0.0032, centre), (0.0032, w_half, outer)):
                p.box((x0 + 0.00015, -L_ / 2, -0.0016), (x1 - 0.00015, L_ / 2, 0.0016), sl,
                      bevel=0.0004 if hero else 0.0)
        p.pop()
    p.pop()


# ---------------------------------------------------------------- the trays

def _tray_tool(name, tag, contents, key):
    sz = size(key)
    ref = [dict(what="builder box (Unity x, y, z)", ref_m=list(sz),
                source=f"round 2 tray box in the safe (review ruling; JewellerBuilder to follow): Unity min {BOX[key][0]}, max {BOX[key][1]}; the "
                       "tray takes its 270 x 160 mm plan; the 120 mm box height is a pick-up volume (a display tray "
                       "is 30 to 50 mm deep): see integration", key="box", check="max"),
           dict(what="tray plan 270 x 160 mm", ref_m=[0.270, 0.160], source="builder box plan; real display trays run "
                "240 to 350 x 150 to 240 mm (estimate, no source fetched)", key="plan")]
    return Tool(name, tag, f"Jewellery display tray ({contents}): walnut-veneer shell 270 x 160 x 38 mm, velvet insert, "
                f"the pieces modelled one by one; one of the three trays in the safe (12,000 each, an eighth of a bag)",
                ref)


def tray_rings():
    t = _tray_tool("SM_Loot_Tray_Rings_A", "TrayRings", "rings", "tray_rings")
    p = t.part("Tray", note="shell, six velvet ring rolls, 35 rings in their slits")
    floor = tray_shell(p)
    L, Wd, wall = TRAY_L, TRAY_W, 0.008
    n_rolls = 6
    inner_w = Wd - 2 * wall
    r_roll = inner_w / n_rolls / 2
    zc = TRAY_H - r_roll
    K.box(p, (-L / 2 + wall, -Wd / 2 + wall, floor), (L / 2 - wall, Wd / 2 - wall, zc), VEL)
    for i in range(n_rolls):
        y = -inner_w / 2 + r_roll * (2 * i + 1)
        S.lathe(p, [(0.0, -L / 2 + wall + 0.0005), (r_roll, -L / 2 + wall + 0.0005), (r_roll, L / 2 - wall - 0.0005),
                    (0.0, L / 2 - wall - 0.0005)], VEL, segs=12, at=S.axis_frame((0, y, zc), (1, y, zc)) @ Matrix.Translation((0, 0, 0)))
    styles = [("band", GP), ("solitaire", GP), ("band", SS), ("trio", GP), ("signet", GP), ("solitaire", SS), ("band", GP)]
    k = 0
    for g in range(n_rolls - 1):
        y = -inner_w / 2 + r_roll * 2 * (g + 1)
        for j in range(7):
            x = -L / 2 + wall + 0.020 + j * (L - 2 * wall - 0.040) / 6
            style, slot = styles[(j + 2 * g) % len(styles)]
            R = 0.0088 + 0.0004 * ((j + g) % 3)
            c = (x, y, TRAY_H + 0.012 - R)
            # the ring's band is pinched in the slit between two rolls: its plane along the slit, its hole to the front
            if style == "band":
                ring(p, c, (0, 1, 0), R, 0.0040 if slot == GP else 0.0030, 0.0018, slot)
            elif style == "solitaire":
                ring(p, c, (0, 1, 0), R, 0.0022, 0.0016, slot, stone=("solitaire", 0.0052))
            elif style == "trio":
                ring(p, c, (0, 1, 0), R, 0.0024, 0.0016, slot, stone=("trio", 0.0036))
            else:
                ring(p, c, (0, 1, 0), R, 0.0028, 0.0018, slot, stone=("signet", 0.009))
            k += 1
    t.checks.update(box=None, plan=(L, Wd))
    t.notes.append(f"{k} rings: plain bands, solitaires, three-stone rings, signets; yellow gold and white gold "
                   "(Stainless_Brushed stands for white gold and platinum)")
    t.wear = _tray_wear
    t.front = Vector((0, -1, 0))
    return t


def tray_chains():
    t = _tray_tool("SM_Loot_Tray_Chains_A", "TrayChains", "chains and pendants", "tray_chains")
    p = t.part("Tray", note="shell, velvet pad, six chains laid in loops, four with pendants")
    floor = tray_shell(p)
    L, Wd, wall = TRAY_L, TRAY_W, 0.008
    zt = floor + 0.022
    K.box(p, (-L / 2 + wall, -Wd / 2 + wall, floor), (L / 2 - wall, Wd / 2 - wall, zt), VEL, bevel=0.002)
    pitch = (Wd - 2 * wall - 0.012) / 6
    for i in range(6):
        y0 = -Wd / 2 + wall + 0.006 + pitch * i + 0.004
        y1 = y0 + pitch * 0.55
        xa, xb = -L / 2 + wall + 0.012, L / 2 - wall - 0.022
        w = 0.0011 + 0.0003 * (i % 3)
        z = zt + w / 2
        path = []
        for s_ in range(11):
            f = s_ / 10
            path.append((xa + (xb - xa) * f, y0 + 0.0008 * math.sin(f * 9 + i), z))
        rr = (y1 - y0) / 2
        for s_ in range(1, 8):
            a = -math.pi / 2 + math.pi * s_ / 8
            path.append((xb + rr * math.cos(a), (y0 + y1) / 2 + rr * math.sin(a), z))
        for s_ in range(11):
            f = s_ / 10
            path.append((xb - (xb - xa) * f, y1 + 0.0008 * math.sin(f * 7 + i * 2), z))
        slot = GP if i % 3 != 2 else SS
        chain(p, path, w, slot, pitch=0.0032)
        # clasp ring at the open ends and a pendant on four of them at the loop
        for yy in (y0, y1):
            K.torus(p, 0.0016, 0.0004, slot, nu=8, nv=4, at=Matrix.Translation((xa - 0.002, yy, z)))
        if i % 3 != 1:
            pc = Vector((xb + rr + 0.006, (y0 + y1) / 2, zt + 0.0012))
            if i % 2 == 0:
                S.lathe(p, S.chamfered_cyl(0.0050, -0.0008, 0.0008, 0.0004), slot, segs=16, at=Matrix.Translation(pc))
            else:
                K.brilliant(p, pc + Vector((0, 0, 0.0015)), 0.0060, GL, n=8)
                K.lathe_ring(p, 0.0029, 0.0034, -0.0012, 0.0012, slot, segs=12, at=Matrix.Translation(pc))
    t.checks.update(box=None, plan=(L, Wd))
    t.notes.append("six chains (rope chain, twisted square section at 3.2 mm pitch: the links read by their twist), "
                   "loops 450 to 480 mm long, two discs and two solitaire pendants")
    t.wear = _tray_wear
    t.front = Vector((0, -1, 0))
    return t


def tray_earrings():
    t = _tray_tool("SM_Loot_Tray_Earrings_A", "TrayEarrings", "earrings", "tray_earrings")
    p = t.part("Tray", note="shell, velvet insert with a slit per pair, 20 pairs: studs, hoops, drops")
    floor = tray_shell(p)
    L, Wd, wall = TRAY_L, TRAY_W, 0.008
    zt = floor + 0.024
    K.box(p, (-L / 2 + wall, -Wd / 2 + wall, floor), (L / 2 - wall, Wd / 2 - wall, zt), VEL, bevel=0.002)
    cols, rows = 5, 4
    n = 0
    for r_ in range(rows):
        for c_ in range(cols):
            x = -L / 2 + wall + 0.026 + c_ * (L - 2 * wall - 0.052) / (cols - 1)
            y = -Wd / 2 + wall + 0.020 + r_ * (Wd - 2 * wall - 0.040) / (rows - 1)
            kind = (r_ + c_) % 3
            slot = GP if (r_ + 2 * c_) % 4 else SS
            for s_ in (-1, 1):
                q = Vector((x + s_ * 0.0085, y, zt))
                if kind == 0:          # studs: a solitaire in a four-claw setting, post in the velvet
                    S.lathe(p, [(0.0, -0.0004), (0.0013, -0.0004), (0.0022, 0.0012), (0.0, 0.0012)], slot, segs=6,
                            at=Matrix.Translation(q))
                    K.brilliant(p, q + Vector((0, 0, 0.0012 + 0.0016)), 0.0042, GL, n=8)
                elif kind == 1:        # hoops standing in the slit
                    ring(p, (q.x, q.y, q.z + 0.0060), (0, 1, 0), 0.0085, 0.0022, 0.0018, slot, nu=14, nv=5)
                else:                  # drops: a ball and a pear-shaped drop on a short bar
                    K.ellipsoid(p, (q.x, q.y, q.z + 0.0018), 0.0020, 0.0020, 0.0018, slot, nu=8, nv=4)
                    K.box(p, (q.x - 0.0004, q.y - 0.0004, q.z + 0.0030), (q.x + 0.0004, q.y + 0.0004, q.z + 0.0040), slot)
                    K.ellipsoid(p, (q.x, q.y - 0.0055, q.z + 0.0012), 0.0028, 0.0042, 0.0014, slot, nu=10, nv=4)
            n += 1
    t.checks.update(box=None, plan=(L, Wd))
    t.notes.append(f"{n} pairs on a velvet insert: solitaire studs, hoops standing in their slits, ball-and-drop "
                   "earrings lying flat")
    t.wear = _tray_wear
    t.front = Vector((0, -1, 0))
    return t


def _tray_wear(part, p, n, conv):
    # trays are handled every day: the veneer's arrises rubbed, the velvet a little dusty in the corners
    r = 0.25 * conv if abs(p.z - TRAY_H) < 0.002 or p.z < 0.002 else 0.1 * conv
    g = 0.4 if abs(p.z - TRAY_H) < 0.002 and abs(p.x) > TRAY_L / 2 - 0.03 else 0.0
    return (r, g, 0.0)


# ---------------------------------------------------------------- the display watch and its cuff

CUFF_AY, CUFF_AZ = 0.031, 0.025          # the cuff's oval (half-axes), the bracelet lies on it
CUFF_TILT = math.radians(35)             # the face leans back 35 degrees from vertical, towards the street
CUFF_ZC = 0.006 + 0.025 + 0.008          # the cuff's axis height: the clasp clears the acrylic block


def _watch_frame():
    """Dial frame of the display watch in the model frame: the cuff's axis along x at height zc, the dial on the oval's
    upper front, its face towards -y and up."""
    zc = CUFF_ZC
    # the head's 12 o'clock towards +z-ish: dial normal n = (0, -sin t, cos t) rotated: face to the street
    nrm = Vector((0.0, -math.cos(CUFF_TILT), math.sin(CUFF_TILT)))
    twelve = Vector((0.0, math.sin(CUFF_TILT), math.cos(CUFF_TILT)))
    # the case back touches the oval at the point whose normal is nrm
    t = math.atan2(nrm.y * CUFF_AY, nrm.z * CUFF_AZ)
    on_oval = Vector((0.0, CUFF_AY * math.sin(t), zc + CUFF_AZ * math.cos(t)))
    origin = on_oval + nrm * (0.0080 + 0.0020)
    x = twelve.cross(nrm)
    return S.frame(origin, -x if x.x < 0 else x, twelve), zc, on_oval, t


def display_watch():
    sz = size("watch")
    ref = [dict(what="builder box (Unity x, y, z)", ref_m=list(sz),
                source="SecurityPass display watch: Unity (7.65, 0.9, 0.4) to (7.95, 0.98, 0.6), east window bed",
                key="box", check="max"),
           dict(what="case diameter", ref_m=0.040, source="a classic 40 mm men's automatic (common size; estimate)",
                key="case")]
    t = Tool("SM_Loot_Watch_Display_A", "Watch", "Display watch, the hero piece of the east window: a 40 mm two-tone "
             "automatic, steel case and bracelet with a polished gold bezel and centre links, silver dial with applied "
             "gold batons, date at 3, sapphire crystal; worn on the window's velvet cuff (SM_Prop_WatchStand_A). "
             "Generic dial, no maker. 1,500, an eighth of a bag", ref)
    p = t.part("Watch", note="head and bracelet as worn on the cuff")
    fr, zc, on_oval, tw = _watch_frame()
    watch_head(p, fr, hero=True)
    # bracelet: from the 12 o'clock lug round the back of the cuff to the 6 o'clock lug
    ay, az = CUFF_AY + 0.0018, CUFF_AZ + 0.0018
    twelve = fr.to_3x3() @ Vector((0, 1, 0))
    head = Vector((0.0, ay * math.sin(tw), zc + az * math.cos(tw)))

    def solve(sign):
        best, tb = 9.0, tw
        for k in range(1, 400):
            t_ = tw + sign * k * 0.002
            q = Vector((0.0, ay * math.sin(t_), zc + az * math.cos(t_)))
            d_ = abs((q - head).dot(twelve) - sign * 0.0240)
            if d_ < best:
                best, tb = d_, t_
        return tb
    t12, t6 = solve(1), solve(-1)
    bracelet_on_oval(p, Matrix.Translation((0, 0, zc)), ay, az, t12, t6 + 2 * math.pi, 26, hero=True)
    t.checks.update(box=None, case=0.0394)
    t.empty("Grip_R", tuple(fr.translation), note="the watch head, where a hand takes it")
    t.wear = lambda part, p_, n, conv: (0.05 * conv, 0.2, 0.0)
    t.front = Vector((0, -1, 0))
    return t


def watch_stand():
    ref = [dict(what="cuff oval and width", ref_m=[0.062, 0.050, 0.060], source="estimate: a C-cuff for a men's "
                "bracelet (inside circumference about 180 mm)", key="cuff")]
    t = Tool("SM_Prop_WatchStand_A", "WatchStand", "Window watch stand: a velvet-covered oval cuff on a clear acrylic "
             "block; render only, it stays in the window when the watch is taken (the display watch's taken state)",
             ref)
    p = t.part("Stand", note="acrylic block 100 x 60 x 6 mm, stem, velvet oval cuff")
    K.box(p, (-0.050, -0.030, 0.0), (0.050, 0.030, 0.006), GL, bevel=0.0015)
    zc = CUFF_ZC
    # two acrylic cheeks outside the bracelet's width carry the cuff
    for sx_ in (-1, 1):
        K.box(p, (sx_ * 0.030 - 0.003, -0.012, 0.006), (sx_ * 0.030 + 0.003, 0.012, zc + 0.006), GL, bevel=0.0008)
    # the cuff: a closed oval velvet band 54 mm wide along x, the bracelet wraps it
    nu = 28
    sec = S.rounded_rect(0.0050, 0.054, 0.0018, seg=2)
    rings = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        c = Vector((0.0, CUFF_AY * math.sin(a), zc + CUFF_AZ * math.cos(a)))
        n_ = Vector((0.0, math.sin(a) / CUFF_AY, math.cos(a) / CUFF_AZ)).normalized()     # outward normal
        rings.append([p._vert(tuple(c + n_ * (u - 0.0025) + Vector((v, 0, 0))), True) for u, v in sec])
    sl = p.slot(VEL)
    for i in range(nu):
        a_, b_ = rings[i], rings[(i + 1) % nu]
        m_ = len(sec)
        for k in range(m_):
            j = (k + 1) % m_
            p.bm.faces.new((a_[k], a_[j], b_[j], b_[k])).material_index = sl
    p.parts += 1
    t.checks.update(cuff=(CUFF_AY * 2, CUFF_AZ * 2, 0.060))
    t.wear = lambda part, p_, n, conv: (0.1 * conv, 0.0, 0.25 if n.z > 0.8 else 0.0)
    t.front = Vector((0, -1, 0))
    return t


# ---------------------------------------------------------------- watch box

def watch_box():
    sx, sy, sz = 0.400, 0.300, 0.150
    ref = [dict(what="builder box (Unity x, y, z), core", ref_m=[0.3, 0.15, 0.4],
                source="JewellerBuilder.BuildHeist watch box: Unity 0.3 x 0.15 x 0.4 m (stockroom shelf); hinges and "
                       "escutcheon stand off it (footprint)", key="box")]
    t = Tool("SM_Loot_WatchBox_A", "WatchBox", "Watch box: a walnut-veneer collector's case for eight watches, glass "
             "lid on two hinges, lock escutcheon, velvet tray with eight pillows, each with a watch (steel, gold and "
             "two-tone, generic dials); 4,000, an eighth of a bag; two of them on the stockroom shelf", ref)
    base = t.part("Base", note="case, velvet tray, pillows and watches")
    hz = 0.105
    wall = 0.012
    K.box(base, (-sx / 2, -sy / 2, 0.0), (sx / 2, sy / 2, 0.010), WV, bevel=0.002)
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - wall
        K.box(base, (-sx / 2, y0, 0.010), (sx / 2, y0 + wall, hz), WV, bevel=0.002)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - wall
        K.box(base, (x0, -sy / 2 + wall, 0.010), (x0 + wall, sy / 2 - wall, hz), WV, bevel=0.002)
    zf = 0.032
    K.box(base, (-sx / 2 + wall, -sy / 2 + wall, 0.010), (sx / 2 - wall, sy / 2 - wall, zf), VEL)
    # lock escutcheon on the front wall
    K.box(base, (-0.012, -sy / 2 - 0.0012, hz - 0.030), (0.012, -sy / 2, hz - 0.004), SS, bevel=0.0005)
    K.box(base, (-0.0012, -sy / 2 - 0.0014, hz - 0.022), (0.0012, -sy / 2 - 0.0012, hz - 0.012), PD)
    # eight pillows (2 rows of 4), each with a watch whose bracelet or strap goes round it
    cols, rows = 4, 2
    pw = (sx - 2 * wall) / cols
    ph = (sy - 2 * wall) / rows
    looks = [(SS, SS, PW), (GP, GP, PW), (SS, GP, PD), (SS, SS, PD), (GP, GP, PW), (SS, GP, PW), (SS, SS, PW), (GP, SS, PD)]
    k = 0
    for r_ in range(rows):
        for c_ in range(cols):
            cx = -sx / 2 + wall + pw * (c_ + 0.5)
            cy = -sy / 2 + wall + ph * (r_ + 0.5)
            ay, az = 0.026, 0.020
            pzc = zf + az - 0.004
            # pillow: a velvet roll along x
            S.sweep(base, [(cx - pw * 0.40, cy, pzc), (cx + pw * 0.40, cy, pzc)],
                    [(ay * math.cos(2 * math.pi * i / 12), az * math.sin(2 * math.pi * i / 12)) for i in range(12)], VEL,
                    up=(0, 0, 1))
            case, bez, dial = looks[k % len(looks)]
            top = Vector((cx, cy, pzc + az + 0.0016 + 0.0080))
            fr = S.frame(top, (1, 0, 0), (0, 1, 0))
            watch_head(base, fr, hero=False, bezel_slot=bez, case_slot=case, dial_slot=dial,
                       hand_slot=GP if bez == GP else SS)
            # bracelet as a band round the pillow (box watches: one swept band, 18 mm)
            band = []
            for i in range(17):
                a = math.radians(22) + (2 * math.pi - math.radians(44)) * i / 16
                band.append((cx, cy + (ay + 0.0012) * math.sin(a), pzc + (az + 0.0012) * math.cos(a)))
            S.sweep(base, band, S.rect(0.0024, 0.018), case, up=(1, 0, 0))
            k += 1
    lid = t.part("Lid", parent=base, loc=(0.0, sy / 2, hz),
                 motion=dict(kind="rotate", axis=(-1, 0, 0), travel_deg=[0, 105], note="0 shut, 105 open (hinged at the back)"))
    lid.tool_frame()
    lh = sz - hz
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - wall
        K.box(lid, (-sx / 2, y0, hz), (sx / 2, y0 + wall, hz + lh), WV, bevel=0.002)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - wall
        K.box(lid, (x0, -sy / 2 + wall, hz), (x0 + wall, sy / 2 - wall, hz + lh), WV, bevel=0.002)
    K.box(lid, (-sx / 2 + wall, -sy / 2 + wall, hz + lh - 0.008), (sx / 2 - wall, sy / 2 - wall, hz + lh - 0.004), GL)
    K.box(lid, (-0.010, -sy / 2 - 0.0012, hz + 0.004), (0.010, -sy / 2, hz + 0.014), SS, bevel=0.0005)
    for x in (-0.12, 0.12):
        K.box(lid, (x - 0.018, sy / 2, hz - 0.012), (x + 0.018, sy / 2 + 0.0015, hz + 0.012), SS, bevel=0.0004)
        S.lathe(lid, S.chamfered_cyl(0.0022, -0.018, 0.018, 0.0004), SS, segs=8,
                at=S.axis_frame((x - 0.018, sy / 2 + 0.0022, hz), (x + 0.018, sy / 2 + 0.0022, hz)) @ Matrix.Translation((0, 0, 0.018)))
    lid.pop()
    t.checks.update(box=[sy, sz, sx])
    t.wear = lambda part, p_, n, conv: (0.25 * conv, 0.4 if (part == "Lid" and p_.y < -sy / 2 + 0.01) else 0.0,
                                         0.3 if (n.z > 0.9 and p_.z > sz - 0.003) else 0.0)
    t.lods = True
    t.front = Vector((0, -1, 0))
    return t


# ---------------------------------------------------------------- gold bar case

BARS = [  # (weight g, length, width) cast 999.9, Valcambi cast bar sizes
    (500, 0.085, 0.040), (500, 0.085, 0.040),
    (250, 0.060, 0.033), (250, 0.060, 0.033), (250, 0.060, 0.033), (250, 0.060, 0.033),
    (100, 0.044, 0.026), (100, 0.044, 0.026), (100, 0.044, 0.026), (100, 0.044, 0.026), (100, 0.044, 0.026), (100, 0.044, 0.026),
    (50, 0.030, 0.020), (50, 0.030, 0.020), (50, 0.030, 0.020), (50, 0.030, 0.020),
]
TAPER = 0.003          # the casting draft: the top is 3 mm in from the base on every side


def bar_height(g, L, W):
    v = g / 1000 / GOLD_DENSITY
    a1 = L * W
    a2 = (L - 2 * TAPER) * (W - 2 * TAPER)
    return 3 * v / (a1 + a2 + math.sqrt(a1 * a2))


def gold_case():
    sx, sy, sz = 0.450, 0.300, 0.100
    ref = [dict(what="builder box (Unity x, y, z), core", ref_m=[0.3, 0.1, 0.45],
                source="JewellerBuilder.BuildHeist gold bar case: Unity 0.3 x 0.1 x 0.45 m (strong room shelf); latches "
                       "and handle stand off it (footprint)", key="box"),
           dict(what="500 g bar length x width", ref_m=[0.085, 0.040], source="Valcambi cast bars: 500 g 40 x 85 mm",
                key="b500"),
           dict(what="250 g bar length x width", ref_m=[0.060, 0.033], source="Valcambi cast bars: 250 g 33 x 60 mm",
                key="b250"),
           dict(what="100 g bar length x width", ref_m=[0.044, 0.026], source="Valcambi cast bars: 100 g 26 x 44 mm",
                key="b100"),
           dict(what="50 g bar length x width", ref_m=[0.030, 0.020], source="Valcambi cast bars: 50 g 20 x 30 mm",
                key="b50")]
    total = sum(b[0] for b in BARS)
    t = Tool("SM_Loot_GoldCase_A", "GoldCase", f"Gold bar case: an aluminium-framed case with a black foam insert "
             f"holding {len(BARS)} cast 999.9 investment bars ({total / 1000:.2f} kg: 2 x 500 g, 4 x 250 g, 6 x 100 g, "
             f"4 x 50 g), stamped with weight and fineness, no refiner mark; two latches, a carry handle; 8,000 in the "
             f"game's money, an eighth of a bag", ref)
    base = t.part("Base", note="lower shell, aluminium frame and corners, latches, handle, foam insert, bars")
    hb = 0.070
    frame = 0.006
    # shell: a 2 mm aluminium tray (floor and four walls) inside an extrusion frame round the rim, corner caps
    K.box(base, (-sx / 2 + 0.002, -sy / 2 + 0.002, 0.0), (sx / 2 - 0.002, sy / 2 - 0.002, 0.004), AC, bevel=0.0015)
    for yy in (-1, 1):
        y0 = -sy / 2 + 0.002 if yy < 0 else sy / 2 - 0.004
        K.box(base, (-sx / 2 + 0.002, y0, 0.004), (sx / 2 - 0.002, y0 + 0.002, hb - frame * 2), AC)
    for xx in (-1, 1):
        x0 = -sx / 2 + 0.002 if xx < 0 else sx / 2 - 0.004
        K.box(base, (x0, -sy / 2 + 0.004, 0.004), (x0 + 0.002, sy / 2 - 0.004, hb - frame * 2), AC)
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - frame
        K.box(base, (-sx / 2, y0, hb - frame * 2), (sx / 2, y0 + frame, hb), AC, bevel=0.001)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - frame
        K.box(base, (x0, -sy / 2 + frame, hb - frame * 2), (x0 + frame, sy / 2 - frame, hb), AC, bevel=0.001)
    for xx in (-1, 1):
        for yy in (-1, 1):
            cx, cy = xx * (sx / 2 - 0.012), yy * (sy / 2 - 0.012)
            K.box(base, (cx - 0.013, cy - 0.013, 0.0), (cx + 0.013, cy + 0.013, 0.016), SS, bevel=0.003)
    # foam insert with the pockets (boolean), the bars in them, 2 mm below the foam top
    zf0, zf1 = 0.004, hb - 0.004
    lay = _bar_layout(sx - 0.030, sy - 0.030)

    def foam(m):
        m.box((-sx / 2 + frame + 0.001, -sy / 2 + frame + 0.001, zf0), (sx / 2 - frame - 0.001, sy / 2 - frame - 0.001, zf1), RG)

    def pockets(m):
        for (g, L, W), (x, y) in lay:
            m.box((x - L / 2 - 0.0015, y - W / 2 - 0.0015, zf1 - bar_height(g, L, W) - 0.004),
                  (x + L / 2 + 0.0015, y + W / 2 + 0.0015, zf1 + 0.002), RG)
    S.boolean(base, foam, pockets)
    for (g, L, W), (x, y) in lay:
        h = bar_height(g, L, W)
        z0 = zf1 - h - 0.004
        b_ = [(x - L / 2, y - W / 2), (x + L / 2, y - W / 2), (x + L / 2, y + W / 2), (x - L / 2, y + W / 2)]
        tp = [(x - L / 2 + TAPER, y - W / 2 + TAPER), (x + L / 2 - TAPER, y - W / 2 + TAPER),
              (x + L / 2 - TAPER, y + W / 2 - TAPER), (x - L / 2 + TAPER, y + W / 2 - TAPER)]
        vb = [base._vert((u, v, z0), True) for u, v in b_]
        vt = [base._vert((u, v, z0 + h), True) for u, v in tp]
        sl = base.slot(GC)
        base.bm.faces.new(list(reversed(vb))).material_index = sl
        base.bm.faces.new(vt).material_index = sl
        for i in range(4):
            j = (i + 1) % 4
            base.bm.faces.new((vb[i], vb[j], vt[j], vt[i])).material_index = sl
        # stamped top: weight and fineness polished into the frosted cast face
        txt = f"{g} g" if g < 250 else f"{g} g  999.9"
        try:
            S.label(base, txt, min(W, L) * 0.22, GC, GP, L - 2 * TAPER - 0.002, W - 2 * TAPER - 0.002, 0.0003,
                    resolution=2, width=(L - 2 * TAPER) * 0.8, at=Matrix.Translation((x, y, z0 + h)))
        except ValueError:
            pass
    # front latches and handle
    for x in (-0.13, 0.13):
        K.box(base, (x - 0.020, -sy / 2 - 0.006, hb - 0.028), (x + 0.020, -sy / 2, hb - 0.004), SS, bevel=0.0012)
    S.sweep(base, [(-0.060, -sy / 2 - 0.002, hb - 0.020), (-0.055, -sy / 2 - 0.024, hb - 0.030), (0.055, -sy / 2 - 0.024, hb - 0.030),
                   (0.060, -sy / 2 - 0.002, hb - 0.020)], S.rounded_rect(0.012, 0.016, 0.004, seg=2), PD, up=(0, 0, 1))
    lid = t.part("Lid", parent=base, loc=(0.0, sy / 2, hb),
                 motion=dict(kind="rotate", axis=(-1, 0, 0), travel_deg=[0, 100], note="0 shut, 100 open"))
    lid.tool_frame()
    lh = sz - hb
    K.box(lid, (-sx / 2 + 0.002, -sy / 2 + 0.002, hb + lh - 0.004), (sx / 2 - 0.002, sy / 2 - 0.002, hb + lh), AC, bevel=0.0015)
    for yy in (-1, 1):
        y0 = -sy / 2 + 0.002 if yy < 0 else sy / 2 - 0.004
        K.box(lid, (-sx / 2 + 0.002, y0, hb + frame * 2), (sx / 2 - 0.002, y0 + 0.002, hb + lh - 0.004), AC)
    for xx in (-1, 1):
        x0 = -sx / 2 + 0.002 if xx < 0 else sx / 2 - 0.004
        K.box(lid, (x0, -sy / 2 + 0.004, hb + frame * 2), (x0 + 0.002, sy / 2 - 0.004, hb + lh - 0.004), AC)
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - frame
        K.box(lid, (-sx / 2, y0, hb), (sx / 2, y0 + frame, hb + frame * 2), AC, bevel=0.001)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - frame
        K.box(lid, (x0, -sy / 2 + frame, hb), (x0 + frame, sy / 2 - frame, hb + frame * 2), AC, bevel=0.001)
    K.box(lid, (-sx / 2 + frame + 0.001, -sy / 2 + frame + 0.001, hb + lh - 0.016), (sx / 2 - frame - 0.001, sy / 2 - frame - 0.001, hb + lh - 0.004), RG)
    for xx in (-1, 1):
        for yy in (-1, 1):
            cx, cy = xx * (sx / 2 - 0.012), yy * (sy / 2 - 0.012)
            K.box(lid, (cx - 0.013, cy - 0.013, hb + lh - 0.012), (cx + 0.013, cy + 0.013, hb + lh), SS, bevel=0.003)
    for x in (-0.13, 0.13):
        K.box(lid, (x - 0.014, -sy / 2 - 0.004, hb + 0.002), (x + 0.014, -sy / 2, hb + 0.012), SS, bevel=0.0008)
    lid.pop()
    t.checks.update(box=[sy, sz, sx], b500=(0.085, 0.040), b250=(0.060, 0.033), b100=(0.044, 0.026),
                    b50=(0.030, 0.020))
    t.notes.append("bar thicknesses from the mass at 19.32 g/cm3 with a 3 mm casting draft: " +
                   ", ".join(f"{g} g {bar_height(g, L, W) * 1000:.1f} mm" for g, L, W in sorted(set(BARS), reverse=True)))

    def wear(part, p_, n, conv):
        r = 0.45 * conv
        b = 0.25 if (n.z > 0.9 and p_.z > sz - 0.003) else 0.0
        g = 0.6 if (abs(p_.y + sy / 2) < 0.03 and abs(p_.x) < 0.07 and p_.z < hb) else 0.0
        return (r, g, b)

    t.wear = wear
    t.lods = True
    t.front = Vector((0, -1, 0))
    return t


def _bar_layout(W_, D_):
    """Rows of bars in the foam: two 500 g, then the 250 g, then the 100 g and 50 g, 10 mm between pockets."""
    rows = [[b for b in BARS if b[0] == 500] + [b for b in BARS if b[0] == 250][:2],
            [b for b in BARS if b[0] == 250][2:] + [b for b in BARS if b[0] == 100][:3],
            [b for b in BARS if b[0] == 100][3:] + [b for b in BARS if b[0] == 50]]
    out = []
    depth = [max(b[2] for b in r) for r in rows]
    gap_y = (D_ - sum(depth)) / (len(rows) + 1)
    y = -D_ / 2 + gap_y
    for r, d in zip(rows, depth):
        gap_x = (W_ - sum(b[1] for b in r)) / (len(r) + 1)
        x = -W_ / 2 + gap_x
        for b in r:
            out.append((b, (x + b[1] / 2, y + d / 2)))
            x += b[1] + gap_x
        y += d + gap_y
    return out


# ---------------------------------------------------------------- cash box

def cash_box():
    sx, sy, sz = 0.300, 0.300, 0.150
    ref = [dict(what="builder box (Unity x, y, z), core", ref_m=[0.3, 0.15, 0.3],
                source="JewellerBuilder.BuildHeist cash box: Unity 0.3 x 0.15 x 0.3 m (office desk); lock, feet and the "
                       "folded handle stand off it (footprint)", key="box"),
           dict(what="banknote 140 x 72 mm", ref_m=[0.140, 0.072], source="generic note of euro-50 size class "
                "(estimate; no real design)", key="note")]
    t = Tool("SM_Loot_CashBox_A", "CashBox", "Cash box: a painted steel cash box with a folding handle and a cylinder "
             "lock, a lift-out coin tray, and under it banded bundles of generic notes; 1,500 in the game's money, an "
             "eighth of a bag", ref)
    base = t.part("Base", note="steel body, lock, coin tray with coins, note bundles")
    hb = 0.110
    th = 0.0012
    K.box(base, (-sx / 2, -sy / 2, 0.0), (sx / 2, sy / 2, 0.004), PSW, bevel=0.002)
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - 0.004
        K.box(base, (-sx / 2, y0, 0.004), (sx / 2, y0 + 0.004, hb), PSW, bevel=0.0015)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - 0.004
        K.box(base, (x0, -sy / 2 + 0.004, 0.004), (x0 + 0.004, sy / 2 - 0.004, hb), PSW, bevel=0.0015)
    # lock: cylinder escutcheon on the front, the bolt keep
    S.lathe(base, S.chamfered_cyl(0.011, 0.0, 0.004, 0.001), SS, segs=16,
            at=K.clear_frame(Vector((0.0, -sy / 2, hb - 0.022)), (0, -1, 0)))
    K.box(base, (-0.0009, -sy / 2 - 0.0045, hb - 0.028), (0.0009, -sy / 2 - 0.0040, hb - 0.016), PD)
    # banded note bundles: 4 bundles of 100 notes (140 x 72 x 11 mm), paper band round the middle
    for i, (x, y, rot_) in enumerate(((-0.072, -0.060, 0.0), (0.072, -0.060, 0.0), (-0.072, 0.060, 0.0), (0.072, 0.060, 0.03))):
        _bundle(base, Vector((x, y, 0.004)), rot_, 0.011, i)
        _bundle(base, Vector((x, y, 0.015)), rot_ + 0.02 * (i - 1.5), 0.011, i + 4)
    # coin tray: lifts out, five compartments, coins
    tray = t.part("Coin_Tray", parent=base, loc=(0.0, 0.0, hb - 0.045),
                  motion=dict(kind="slide", axis=(0, 0, 1), travel_m=[0.0, 0.08], note="lifts out: 0 seated, up 80 mm"))
    tray.tool_frame()
    tz0 = hb - 0.045
    tw = sx - 0.012
    K.box(tray, (-tw / 2, -sy / 2 + 0.006, tz0), (tw / 2, sy / 2 - 0.006, tz0 + 0.003), PD, bevel=0.001)
    for xx in (-1, 1):
        K.box(tray, (xx * tw / 2 - (0.003 if xx > 0 else 0), -sy / 2 + 0.006, tz0), (xx * tw / 2 + (0.003 if xx < 0 else 0), sy / 2 - 0.006, tz0 + 0.035), PD)
    for yy in (-1, 1):
        K.box(tray, (-tw / 2, yy * (sy / 2 - 0.006) - (0.003 if yy > 0 else 0), tz0), (tw / 2, yy * (sy / 2 - 0.006) + (0.003 if yy < 0 else 0), tz0 + 0.035), PD)
    comp_y0, comp_y1 = -sy / 2 + 0.006, -sy / 2 + 0.006 + 0.090
    for k in range(1, 5):
        x = -tw / 2 + tw * k / 5
        K.box(tray, (x - 0.0015, comp_y0, tz0 + 0.003), (x + 0.0015, comp_y1, tz0 + 0.030), PD)
    K.box(tray, (-tw / 2, comp_y1 - 0.0015, tz0 + 0.003), (tw / 2, comp_y1 + 0.0015, tz0 + 0.030), PD)
    import random
    rng = random.Random(3)
    for k in range(5):
        cx = -tw / 2 + tw * (k + 0.5) / 5
        d = (0.0233, 0.0258, 0.0243, 0.0222, 0.0197)[k]
        for j in range(3 + k % 3):
            c = Vector((cx + rng.uniform(-0.012, 0.012), -sy / 2 + 0.051 + rng.uniform(-0.025, 0.025), tz0 + 0.003 + 0.002 * j))
            slot = GP if k in (0, 1) and j % 2 == 0 else SS
            S.lathe(tray, S.chamfered_cyl(d / 2, 0.0, 0.0021, 0.0004), slot, segs=16,
                    at=Matrix.Translation(c) @ Matrix.Rotation(rng.uniform(-0.15, 0.15), 4, "X"))
    # a few loose notes in the back of the tray, folded once
    for k in range(2):
        z = tz0 + 0.003 + 0.0012 * k
        K.box(tray, (-0.11 + 0.02 * k, comp_y1 + 0.010, z), (0.03 + 0.02 * k, comp_y1 + 0.082, z + 0.0012), PN)
    tray.pop()
    lid = t.part("Lid", parent=base, loc=(0.0, sy / 2, hb),
                 motion=dict(kind="rotate", axis=(-1, 0, 0), travel_deg=[0, 100], note="0 shut, 100 open"))
    lid.tool_frame()
    lh = sz - hb
    K.box(lid, (-sx / 2, -sy / 2, hb + lh - 0.004), (sx / 2, sy / 2, hb + lh), PSW, bevel=0.002)
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - 0.004
        K.box(lid, (-sx / 2, y0, hb), (sx / 2, y0 + 0.004, hb + lh - 0.004), PSW, bevel=0.0015)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - 0.004
        K.box(lid, (x0, -sy / 2 + 0.004, hb), (x0 + 0.004, sy / 2 - 0.004, hb + lh - 0.004), PSW, bevel=0.0015)
    # folding handle on the lid: two pivots and a bar lying flat
    for x in (-0.07, 0.07):
        K.box(lid, (x - 0.008, -0.006, sz), (x + 0.008, 0.006, sz + 0.008), PSW, bevel=0.0015)
    S.sweep(lid, [(-0.070, 0.0, sz + 0.006), (-0.066, -0.030, sz + 0.006), (0.066, -0.030, sz + 0.006), (0.070, 0.0, sz + 0.006)],
            S.circle(0.0035, 8), SS, up=(0, 0, 1))
    lid.pop()
    t.checks.update(box=[sy, sz, sx], note=(0.140, 0.072))

    def wear(part, p_, n, conv):
        r = 0.4 * conv + (0.25 if p_.z < 0.01 else 0.0)
        g = 0.7 if (part == "Lid" and p_.z > sz and abs(p_.y + 0.03) < 0.006) else 0.0
        b = 0.3 if (n.z > 0.9 and p_.z > sz - 0.003 and part == "Lid") else 0.0
        return (r, g, b)

    t.wear = wear
    t.lods = True
    t.front = Vector((0, -1, 0))
    return t


def _bundle(p, at, rot_, h, seed):
    """A bundle of notes 140 x 72 mm: a stack (its edge lines as three slabs), the top note's print, a paper band."""
    p.push(Matrix.Translation(at) @ Matrix.Rotation(rot_, 4, "Z"))
    L, W = 0.140, 0.072
    for k in range(3):
        dz = h / 3
        o = 0.0008 * ((seed + k) % 3 - 1)
        p.box((-L / 2 + o, -W / 2 - o, k * dz), (L / 2 + o, W / 2 - o, (k + 1) * dz - 0.0001), PN, bevel=0.0003)
    # top note print: a frame line, a broad value panel and the figure "50", generic
    z = h - 0.0001
    p.box((-L / 2 + 0.006, -W / 2 + 0.005, z), (-L / 2 + 0.040, W / 2 - 0.005, z + 0.0001), PD)
    try:
        S.label(p, "50", 0.016, PN, PD, 0.034, 0.020, 0.0001, resolution=2, at=Matrix.Translation((0.044, 0.016, z)))
    except ValueError:
        pass
    # band
    p.box((-0.016, -W / 2 - 0.0004, -0.0004), (0.016, W / 2 + 0.0004, h + 0.0003), PB)
    p.pop()


# ---------------------------------------------------------------- registry, poses, sets

def pose_box(t, state):
    C = K.C
    C.reset(t)
    if state in ("open", "open_tray_out"):
        lid = t.get("Lid")
        C.move(lid, axis=(-1, 0, 0), deg=100 if t.tag != "WatchBox" else 105)
    if state == "open_tray_out":
        # the coin tray lifted out and set down beside the box: the note bundles show
        C.move(t.get("Coin_Tray"), translate=(0.33, -0.02, -(0.110 - 0.045)))


BUILDERS = {}


def registry():
    out = []
    for key, fn, tag in (("tray_rings", tray_rings, "rings"), ("tray_chains", tray_chains, "chains"),
                         ("tray_earrings", tray_earrings, "earrings")):
        t = fn()
        out.append(dict(tool=t, pose=None, states=["rest"], rest="rest",
                        details=[("tray", "rest", ("tool", (0.0, 0.0, 0.030)), (0.10, -0.70, 0.72), 0.30)],
                        place=[(f"jewellery tray ({tag})", centre(key), 0.0, "Loot/jewellery tray")],
                        builder=dict(name="Loot/jewellery tray", min=BOX[key][0], max=BOX[key][1])))
    t = display_watch()
    out.append(dict(tool=t, pose=None, states=["rest"], rest="rest",
                    details=[("face", "rest", ("empty", "Grip_R"), (0.0, -0.82, 0.57), 0.30),
                             ("face_close", "rest", ("empty", "Grip_R"), (0.15, -0.82, 0.55), 0.13)],
                    place=[("display watch", centre("watch"), 0.0, "Loot/display watch")],
                    builder=dict(name="Loot/display watch", min=BOX["watch"][0], max=BOX["watch"][1])))
    t = watch_stand()
    out.append(dict(tool=t, pose=None, states=["rest"], rest="rest", details=[],
                    place=[("window watch stand", centre("watch"), 0.0, None)], builder=None))
    t = watch_box()
    out.append(dict(tool=t, pose=pose_box, states=["closed", "open"], rest="closed",
                    details=[("open", "open", ("tool", (0.05, 0.0, 0.07)), (0.15, -0.75, 0.65), 0.30)],
                    place=[("watch box", centre("watchbox1"), 270.0, "Loot/watch box"),
                           ("watch box #2", centre("watchbox2"), 270.0, "Loot/watch box")],
                    builder=dict(name="Loot/watch box", min=BOX["watchbox1"][0], max=BOX["watchbox1"][1])))
    t = gold_case()
    out.append(dict(tool=t, pose=pose_box, states=["closed", "open"], rest="closed",
                    details=[("open", "open", ("tool", (0.0, 0.0, 0.065)), (0.10, -0.62, 0.78), 0.32)],
                    place=[("gold bar case", centre("gold"), 270.0, "Loot/gold bar case")],
                    builder=dict(name="Loot/gold bar case", min=BOX["gold"][0], max=BOX["gold"][1])))
    t = cash_box()
    out.append(dict(tool=t, pose=pose_box, states=["closed", "open", "open_tray_out"], rest="closed",
                    details=[("open", "open_tray_out", ("tool", (0.0, -0.01, 0.03)), (0.10, -0.62, 0.78), 0.34)],
                    place=[("cash box", centre("cash"), 270.0, "Loot/cash box")],
                    builder=dict(name="Loot/cash box", min=BOX["cash"][0], max=BOX["cash"][1])))
    return out


def set_trays(entries, visible):
    for e in entries:
        if e["tool"].tag.startswith("Tray"):
            for p in e["tool"].parts:
                p.obj.hide_render = not visible


def set_shots(shot, entries):
    """Each loot piece where the level puts it, by night (room fill and the player's torch) and by day."""
    def closed(k):
        for e in entries:
            if e.get("pose"):
                e["pose"](e["tool"], e["rest"])
        set_trays(entries, False)
    shot("gold_case_shelf", (8.05, 1.55, 12.10), (7.10, 0.95, 12.52), 60.0, torch_at=(8.10, 1.50, 12.14),
         torch_to=(7.10, 0.95, 12.52), torch_w=22.0, prep=closed,
         note="the gold bar case on the strong room shelf's 0.9 m board (grey shelf unit: batch 3)")
    shot("watch_boxes_shelf", (8.25, 1.55, 10.05), (7.10, 0.97, 10.50), 60.0, torch_at=(8.30, 1.50, 10.10),
         torch_to=(7.10, 0.97, 10.5), torch_w=22.0, prep=closed,
         note="the two watch boxes on the stockroom shelf's 0.9 m board (grey shelf unit: batch 3)")
    shot("cash_box_desk", (2.15, 1.50, 10.35), (0.80, 0.80, 10.80), 60.0, torch_at=(2.10, 1.45, 10.40),
         torch_to=(0.80, 0.80, 10.8), torch_w=22.0, prep=closed,
         note="the cash box on the office desk (grey block: the desk is a later batch), the code note beside it is "
              "ArtPass paper")
    shot("display_watch_window", (7.72, 1.45, -0.55), (7.80, 0.93, 0.50), 30.0, torch_at=(7.62, 1.40, -0.50),
         torch_to=(7.80, 0.93, 0.50), torch_w=10.0, prep=closed,
         note="the display watch on its cuff in the east window bed (bed, partition and housing as SecurityPass builds "
              "them, felt as batch 01's windows), from the pavement 0.55 m off the glass, 30 degree lens; grille up; "
              "street lamps and the player's torch through the glass by night")


def take_layout(scene, entries, materials, out, log, cove, lights, import_fbx):
    """The whole take (eight pieces, closed, as carried) laid out beside the batch 08 full bag, one scale; with the
    volumes against the bag's 79.5 L reference list."""
    import os
    import bpy
    from drylib import render as R
    from common5 import REPO
    C = K.C
    rows = [["TrayRings", "TrayChains", "TrayEarrings", "Watch"], ["GoldCase", "WatchBox", "WatchBox", "CashBox"]]
    by = {e["tool"].tag: e for e in entries}
    placed, copies = [], []
    used = set()
    width = 0.0
    for r_i, row in enumerate(rows):
        x = 0.0
        y = -0.22 - 0.42 * r_i
        for tag in row:
            e = by[tag]
            t = e["tool"]
            if e.get("pose"):
                e["pose"](t, e["rest"])
            else:
                C.reset(t)
            if tag in used:
                mn, mx = C.bounds(C.meshes(t))
                copies += _copy(t, Matrix.Translation((x - mn.x, 0, 0)) @ t.root.matrix_world)
                x += (mx.x - mn.x) + 0.06
                continue
            used.add(tag)
            t.root.matrix_world = Matrix.Identity(4)
            bpy.context.view_layer.update()
            mn, mx = C.bounds(C.meshes(t))
            t.root.matrix_world = Matrix.Translation((x - mn.x, y - (mn.y + mx.y) / 2, -mn.z))
            bpy.context.view_layer.update()
            placed.append(t)
            x += (mx.x - mn.x) + 0.06
        width = max(width, x)
    x = width
    bag_root, bag_objs = import_fbx(os.path.join(REPO, "Art", "Export", "Batch08_ToolsGear", "SM_Gear_Bag_Full.fbx"),
                                    materials, "SM_Gear_Bag_Full")
    bpy.context.view_layer.update()
    bm = [o for o in bag_objs if o.type == "MESH"]
    bmn, bmx = C.bounds(bm)
    bag_root.matrix_world = Matrix.Translation((x / 2 - (bmn.x + bmx.x) / 2, 0.30 - bmn.y, -bmn.z)) @ bag_root.matrix_world
    bpy.context.view_layer.update()
    objs = [o for t in placed for o in C.meshes(t)] + copies + bm
    mn, mx, pts = R.world_bounds(objs)
    centre = (mn + mx) / 2
    d = Vector((0.30, -1.0, 0.0)).normalized()
    e_ = math.radians(42)
    radius = (mx - mn).length / 2
    aspect = scene.render.resolution_x / scene.render.resolution_y
    dist = R.fit_distance(radius * 0.80, 28.0, aspect)
    cam = R.camera(scene, "Cam", centre + Vector((d.x * math.cos(e_) * dist, d.y * math.cos(e_) * dist, math.sin(e_) * dist)),
                   centre, fov=28.0)
    from drylib import review as RV
    RV._place_studio(cove, lights, centre, d, radius)
    path = os.path.join(out, "take_beside_bag.png")
    st = R.render(scene, path, log)
    for o in bag_objs + copies:
        bpy.data.objects.remove(o, do_unlink=True)
    for t in placed:
        t.root.matrix_world = Matrix.Identity(4)
        for p in t.parts:
            p.obj.hide_render = True
    return {"file": "take_beside_bag.png", "stats": st, "volumes": take_volumes(entries)}


def _copy(t, mw):
    import bpy
    out = []
    inv = t.root.matrix_world.inverted()
    for o in K.C.meshes(t):
        c = bpy.data.objects.new(o.name + "_copy", o.data)
        bpy.context.scene.collection.objects.link(c)
        c.matrix_world = mw @ (inv @ o.matrix_world)
        out.append(c)
    return out


def take_volumes(entries):
    """Builder boxes and model bounds of the eight pieces against the bag's reference list (79.5 L)."""
    rows = []
    for key, label in (("tray_rings", "jewellery tray (rings)"), ("tray_chains", "jewellery tray (chains)"),
                       ("tray_earrings", "jewellery tray (earrings)"), ("gold", "gold bar case"),
                       ("watchbox1", "watch box"), ("watchbox2", "watch box #2"), ("cash", "cash box"),
                       ("watch", "display watch")):
        sx, sy, sz = size(key)
        rows.append({"piece": label, "builder_box_m": [sx, sy, sz], "builder_box_l": round(sx * sy * sz * 1000, 2)})
    seven = sum(r["builder_box_l"] for r in rows[:7])
    eight = sum(r["builder_box_l"] for r in rows)
    return {"pieces": rows, "builder_boxes_seven_pieces_l": round(seven, 2), "builder_boxes_eight_pieces_l": round(eight, 2),
            "bag_reference_list_l": 79.5, "bag_volume_l": 90.7,
            "finding": f"The bag's list (Batch08 bag.py: 3 trays, gold bar case, 2 watch boxes, cash box = 79.5 L) does not "
                       f"match the code's boxes: those seven come to {seven:.2f} L, and the eighth piece the GDD counts "
                       f"(the display watch, SecurityPass) is missing from the list; all eight are {eight:.2f} L. The "
                       f"models follow the code. Both figures are under the bag's 90.7 L."}


EXTRA = {}
