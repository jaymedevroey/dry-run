"""Batch05: the loot of L1 as the game counts and carries it (JewellerBuilder.BuildHeist, SecurityPass display watch).

Eight pieces, each an eighth of a bag (GDD 13.13 #17), each built in the builder's box: three jewellery trays side by
side on the safe's middle shelf (rings, chains, earrings; round 2 ruling, no tray stand), the gold bar case on the
strong room shelf, two watch boxes on the stockroom shelf, the cash box on the office desk, the display watch in the
east window. The game takes a piece whole (Loot.Interact deactivates its object), so a piece has no taken state of its
own; what stays behind is the display watch's cuff (SM_Prop_WatchStand_A). Closed and open states are built
for the boxes and the case (the game shows them closed; the open state is the review's look inside and a later
interaction's).

Model frame: x along the piece's long side, y into it (its front faces -y), z up; origin the plan centre of the
builder box, on its base.
"""

import math

from mathutils import Matrix, Vector

import common5 as K
from common5 import (AC, FF, GC, GL, GP, PB, PD, PN, PSI, PSW, PW, RG, S, SS, TSD, VEL, WV, Tool, mm)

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


def ring(p, c, axis, R, band_w, band_t, slot, stone=None, stone_slot=GL, nu=20, nv=4):
    """A finger ring: centre c, its axis along `axis`; band of width band_w (along the axis) and thickness band_t
    (radial). nv 4: a flat-sided band (inner, outer and two side faces, the section of a real band), smooth round its
    nu segments. stone: None, ("solitaire", d), ("trio", d), ("signet", w)."""
    at = S.axis_frame(Vector(c), Vector(c) + Vector(axis))
    k_ = math.sqrt(2.0) if nv == 4 else 1.0         # the 4 corners sit at 45 degrees: scale to the true section
    p.push(at)
    rings = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        ring_ = []
        for k in range(nv):
            b = 2 * math.pi * k / nv + math.pi / nv
            rr = R + k_ * band_t / 2 * math.cos(b)
            ring_.append(p._vert((rr * math.cos(a), rr * math.sin(a), k_ * band_w / 2 * math.sin(b)), True))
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
    tangent = Vector(axis).cross(Vector((0, 0, 1))).normalized()      # along the band at its top
    if kind == "signet":
        ax = Vector(axis).normalized()
        q0 = top - tangent * d / 2 - ax * 0.0035 + Vector((0, 0, -0.0010))
        q1 = top + tangent * d / 2 + ax * 0.0035 + Vector((0, 0, 0.0012))
        K.box(p, tuple(min(a, b) for a, b in zip(q0, q1)), tuple(max(a, b) for a, b in zip(q0, q1)), slot, bevel=0.0004)
        return
    if kind == "solitaire":
        set_stone(p, top + Vector((0, 0, 0.0012 + d * 0.43 * 0.6)), d, slot, stone_slot, n=12, basket_to=top.z - 0.0004)
    else:                                   # three stones in a rubbed-over channel along the band's top
        for o in (-d * 1.02, 0.0, d * 1.02):
            oc = top + tangent * o
            K.lathe_ring(p, d * 0.50, d * 0.62, -0.0008, d * 0.22, slot, segs=8, at=Matrix.Translation(oc))
            K.brilliant(p, oc + Vector((0, 0, d * 0.10)), d, stone_slot, n=8)


def set_stone(p, c, d, metal, stone_slot=GL, n=12, claws=4, basket_to=None):
    """A round brilliant (girdle centre c, n facets round, a table) held by `claws` square claws that rise past its
    girdle and lean over the crown; basket_to: z down to which a small cone basket carries it."""
    K.brilliant(p, c, d, stone_slot, n=n)
    r = d / 2
    for k in range(claws):
        a = math.pi / 4 + 2 * math.pi * k / claws
        q = Vector((c.x + r * 1.02 * math.cos(a), c.y + r * 1.02 * math.sin(a), c.z))
        K.box(p, (q.x - 0.00028, q.y - 0.00028, c.z - d * 0.30), (q.x + 0.00028, q.y + 0.00028, c.z + d * 0.10), metal)
    if basket_to is not None:
        S.lathe(p, [(0.0, basket_to - c.z), (r * 0.35, basket_to - c.z), (r * 0.80, -d * 0.30), (0.0, -d * 0.30)],
                metal, segs=6, at=Matrix.Translation(c))


def chaikin(path, n=2):
    """Corner-cutting smoothing of a polyline (end points kept)."""
    pts = [Vector(q) for q in path]
    for _ in range(n):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        out.append(pts[-1])
        pts = out
    return pts


def chain(p, path, w, slot, pitch=0.0022):
    """A rope chain lying along a smoothed path: a hexagonal section turned 30 degrees at every 2.2 mm step, so its
    six faceted strands twist along the chain and catch the light at about 4.4 mm (no normal map in this pipeline)."""
    path = chaikin(path, 2)
    pts = []
    for a, b in zip(path, path[1:]):
        n = max(1, int(round((b - a).length / (pitch / 8))))
        for i in range(n):
            pts.append(a + (b - a) * (i / n))
    pts.append(path[-1])
    # resample at an even pitch so the twist is regular
    even = [pts[0]]
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        acc += (b - a).length
        if acc >= pitch:
            even.append(b)
            acc = 0.0
    if (even[-1] - pts[-1]).length > 1e-6:
        even.append(pts[-1])
    pts = even
    secs = []
    for i in range(len(pts)):
        ph = math.radians(30) * i
        secs.append([(w / 2 * math.cos(ph + math.pi / 3 * k), w / 2 * math.sin(ph + math.pi / 3 * k)) for k in range(6)])
    S.sweep(p, [tuple(q) for q in pts], secs, slot, up=(0, 0, 1))
    return sum((b - a).length for a, b in zip(pts, pts[1:]))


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
    3 o'clock +x): case with its bezel, four lugs growing out of the case middle and curving down (20 mm between
    them), crystal, dial with applied indices, hands, fluted crown. Generic dial, no maker. hero: 48 segments round,
    minute track, date, seconds hand; box version: 32 segments, the same construction simplified."""
    segs = 48 if hero else 32
    p.push(at)
    # case middle, bezel (its own slot) and the dial seat: one closed lathe
    if hero:
        prof = [(0.0, -0.0060), (0.0168, -0.0060), (0.0190, -0.0042), (0.0197, -0.0010), (0.0197, 0.0022),
                (0.0194, 0.0034), (0.0180, 0.0046), (0.0163, 0.0046), (0.0160, 0.0016), (0.0, 0.0016)]
        slots = [case_slot] * 4 + [bezel_slot] * 4 + [case_slot]
    else:                                       # box version: the seat is the dial itself
        prof = [(0.0, -0.0050), (0.0185, -0.0050), (0.0197, -0.0020), (0.0197, 0.0024), (0.0172, 0.0046),
                (0.0162, 0.0046), (0.0160, 0.0020), (0.0, 0.0020)]
        slots = [case_slot] * 3 + [bezel_slot] * 3 + [dial_slot]
    S.lathe(p, prof, case_slot, segs=segs, slots=slots)
    if hero:                                    # dial with the minute track on the seat
        marks = []
        for i in range(60):
            if i % 5 == 0:
                continue
            a = math.pi / 2 - 2 * math.pi * i / 60
            marks.append(rect_mark(0.0148 * math.cos(a), 0.0148 * math.sin(a), 0.0016, 0.00028, a))
        print_disc(p, 0.0159, 0.0020, marks, dial_slot, PD, n=segs)
    # applied indices: batons, double at 12; the 3 o'clock gives way to the date window
    for i in range(12):
        a = math.pi / 2 - 2 * math.pi * i / 12
        if (hero and i == 3) or (not hero and i % 3):
            continue
        c = Vector((0.0122 * math.cos(a), 0.0122 * math.sin(a), 0.0020))
        offs = [-0.0009, 0.0009] if i == 0 else [0.0]
        for o in offs:
            q = c + Vector((-math.sin(a), math.cos(a), 0)) * o
            p.push(Matrix.Translation(q) @ Matrix.Rotation(a, 4, "Z"))
            p.box((-0.0022, -0.00055, 0.0), (0.0022, 0.00055, 0.00045), hand_slot, bevel=0.00012 if hero else 0.0)
            p.pop()
    if hero:                                    # date window at 3
        K.box(p, (0.0094, -0.0016, 0.0020), (0.0130, 0.0016, 0.0023), hand_slot)
        K.box(p, (0.0098, -0.0012, 0.0023), (0.0126, 0.0012, 0.00235), PW)
        K.box(p, (0.0106, -0.0008, 0.00235), (0.0109, 0.0008, 0.0024), PD)
        K.box(p, (0.0113, -0.0008, 0.00235), (0.0118, 0.0008, 0.0024), PD)
    # hands (10:09), centre cap
    hands = ((math.radians(90 - 304.5), 0.0085, 0.0013, hand_slot, 0.0025),
             (math.radians(90 - 54), 0.0128, 0.0010, hand_slot, 0.0028),
             (math.radians(90 - 200), 0.0140, 0.00030, case_slot, 0.0031))
    for ang, L_, w_, slot, z0 in (hands if hero else hands[:2]):
        p.push(Matrix.Rotation(ang, 4, "Z"))
        S.plate(p, [(-0.0020, -w_ * 0.5), (L_ * 0.85, -w_ * 0.5), (L_, 0.0), (L_ * 0.85, w_ * 0.5), (-0.0020, w_ * 0.5)],
                z0, z0 + 0.00025, slot)
        p.pop()
    if hero:
        S.lathe(p, [(0.0, 0.0025), (0.0011, 0.0025), (0.0011, 0.0034), (0.0, 0.0035)], hand_slot, segs=8)
    # crystal: sapphire, its top faintly domed (a flat top mirrors the room as a hard half-and-half split)
    if hero:
        S.lathe(p, [(0.0, 0.0037), (0.0162, 0.0037), (0.0162, 0.0046), (0.0120, 0.0051), (0.0, 0.0054)], GL, segs=segs)
    # box version: no crystal mesh. A flat or low-poly crystal mirrors the lid and the lights as hard patches across
    # the dark dials at 0.3 m (round 1 'split dial'); at the box's distance a glass shader adds nothing
    # lugs: grow out of the case middle and curve down past the case back's level, 20 mm apart inside
    nl = 6 if hero else 2
    sec = S.rounded_rect(0.0026, 0.0034, 0.0006, seg=1) if hero else S.rect(0.0026, 0.0034)
    for sy in (-1, 1):
        for sx in (-1, 1):
            x = sx * (0.0100 + 0.0017)
            path = []
            for k in range(nl + 1):
                f = k / nl
                path.append((x, sy * (0.0150 + 0.0098 * f), -0.0008 - 0.0050 * f * f))
            S.sweep(p, path, [sec] * len(path), case_slot, up=(1, 0, 0))
    # crown at 3: fluted, 48 points round (hero) or 8
    fl = 24 if hero else 4
    sec = [((0.0029 if k % 2 == 0 else 0.0026) * math.cos(math.pi * k / fl),
            (0.0029 if k % 2 == 0 else 0.0026) * math.sin(math.pi * k / fl)) for k in range(fl * 2)]
    S.plate(p, sec, 0.0, 0.0030, case_slot, at=S.axis_frame((0.0194, 0.0, -0.0012), (0.04, 0.0, -0.0012)))
    p.pop()


LUG_TIP = (0.0248, -0.0058)       # head frame: (along 12-6, z) of the lug tips' centre line


def end_links(p, at, outer=SS, centre=GP, hero=True):
    """The bracelet's end links, fitted between the lugs at 12 and 6 (spring bars hidden in them)."""
    p.push(at)
    y0, z = LUG_TIP
    rows_ = ((-0.0099, -0.0032, outer), (-0.0032, 0.0032, centre), (0.0032, 0.0099, outer)) if hero else \
        ((-0.0099, 0.0099, outer),)
    for sy in (-1, 1):
        for x0, x1, sl in rows_:
            ya, yb = sy * (y0 - 0.0055), sy * (y0 + 0.0002)
            p.box((x0 + 0.00015, min(ya, yb), z - 0.0012), (x1 - 0.00015, max(ya, yb), z + 0.0016), sl,
                  bevel=0.0003 if hero else 0.0)
    p.pop()


def bracelet_on_oval(p, at, ay, az, t_from, t_to, links, hero=True, outer=SS, centre=GP):
    """A three-row-link bracelet on an oval in the y-z plane of `at` (semi-axes ay, az, centred on its origin; the
    point at parameter t is (0, ay sin t, az cos t)), from t_from to t_to: links 0.3 mm apart, a folding clasp at the
    bottom of the loop."""
    p.push(at)
    span = t_to - t_from
    n = links
    pt_at = lambda t_: Vector((0.0, ay * math.sin(t_), az * math.cos(t_)))
    for i in range(n):
        t0 = t_from + span * i / n
        t1 = t_from + span * (i + 1) / n
        tm = (t0 + t1) / 2
        pt = pt_at(tm)
        tan = Vector((0.0, ay * math.cos(tm), -az * math.sin(tm))).normalized()
        L_ = (pt_at(t1) - pt_at(t0)).length - 0.0003
        fr = S.frame(pt, (1, 0, 0), tan)          # x across, y along, z out of the oval
        p.push(fr)
        clasp = abs(((tm % (2 * math.pi)) - math.pi)) < abs(span) / n * 0.6
        w_half = 0.0098
        if clasp:                               # folding clasp: blade, cover, hinge barrel, lift lip
            p.box((-0.0084, -L_ * 1.5, -0.0012), (0.0084, L_ * 1.5, 0.0008), outer, bevel=0.0003)
            p.box((-0.0078, -L_ * 1.35, 0.0008), (0.0078, L_ * 1.25, 0.0020), outer, bevel=0.0004)
            S.lathe(p, S.chamfered_cyl(0.0010, -0.0080, 0.0080, 0.0002), outer, segs=8,
                    at=S.axis_frame((-0.0080, -L_ * 1.45, 0.0004), (0.0080, -L_ * 1.45, 0.0004)) @ Matrix.Translation((0, 0, 0.0080)))
            p.box((-0.0030, L_ * 1.25, 0.0012), (0.0030, L_ * 1.25 + 0.0012, 0.0020), outer, bevel=0.0002)
        elif abs(((tm % (2 * math.pi)) - math.pi)) < abs(span) / n * 1.6:
            pass                                # the clasp's blades fill the links next to it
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
    p = t.part("Tray", note="shell, six velvet ring rolls, 30 rings seated in the five slits")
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
                    (0.0, L / 2 - wall - 0.0005)], VEL, segs=12, at=S.axis_frame((0, y, zc), (1, y, zc)))
    # 30 rings, 6 per slit: the band pinched between two rolls, its lowest point 2 mm under the rolls' centre line,
    # so 5 to 7 mm of the band is down in the slit (the rolls meet the band 6 mm under their tops)
    styles = [("band", GP), ("solitaire", GP), ("band", SS), ("signet", GP), ("band", GP), ("solitaire", SS),
              ("trio", GP), ("band", GP), ("solitaire", GP), ("band", SS)]
    k = 0
    seat = []
    for g in range(n_rolls - 1):
        y = -inner_w / 2 + r_roll * 2 * (g + 1)
        for j in range(6):
            x = -L / 2 + wall + 0.024 + j * (L - 2 * wall - 0.048) / 5
            style, slot = styles[(j + 3 * g) % len(styles)]
            R = 0.0085 + 0.0004 * ((j + g) % 3)
            bt = 0.0017
            c = (x, y, zc - 0.002 + R + bt / 2)
            seat.append(round((TRAY_H - (zc - 0.002)) * 1000, 1))
            if style == "band":
                ring(p, c, (0, 1, 0), R, 0.0045 if slot == GP else 0.0035, bt, slot)
            elif style == "solitaire":
                ring(p, c, (0, 1, 0), R, 0.0024, bt, slot, stone=("solitaire", 0.0055))
            elif style == "trio":
                ring(p, c, (0, 1, 0), R, 0.0026, bt, slot, stone=("trio", 0.0032))
            else:
                ring(p, c, (0, 1, 0), R, 0.0030, 0.0020, slot, stone=("signet", 0.009))
            k += 1
    t.checks.update(box=None, plan=(L, Wd))
    t.notes.append(f"{k} rings seated in the slits (band bottom {seat[0]} mm under the roll tops; the rolls close on "
                   "the band 6 mm under their tops), bands 20 segments round with a flat 4-sided section: plain bands, "
                   "solitaires on four claws, three-stone channel rings, signets; yellow gold and white gold "
                   "(Stainless_Brushed stands for white gold and platinum)")
    t.wear = _tray_wear
    t.front = Vector((0, -1, 0))
    return t


def tray_chains():
    t = _tray_tool("SM_Loot_Tray_Chains_A", "TrayChains", "chains and pendants", "tray_chains")
    p = t.part("Tray", note="shell, velvet pad in four channels, four chains laid in a soft U with pendants")
    floor = tray_shell(p)
    L, Wd, wall = TRAY_L, TRAY_W, 0.008
    zt = floor + 0.016
    K.box(p, (-L / 2 + wall, -Wd / 2 + wall, floor), (L / 2 - wall, Wd / 2 - wall, zt), VEL, bevel=0.0015)
    cw = (L - 2 * wall) / 4
    for k in range(1, 4):                       # velvet ribs between the channels
        x = -L / 2 + wall + cw * k
        K.box(p, (x - 0.0025, -Wd / 2 + wall, zt - 0.001), (x + 0.0025, Wd / 2 - wall, zt + 0.005), VEL, bevel=0.0015)
    lengths = []
    for k in range(4):
        cx = -L / 2 + wall + cw * (k + 0.5)
        w = (0.0018, 0.0022, 0.0016, 0.0024)[k]
        slot = (GP, GP, SS, GP)[k]
        z = zt + w / 2
        a = 0.015 + 0.002 * (k % 2)
        y_top = Wd / 2 - wall - 0.014
        y_b = -Wd / 2 + wall + 0.040
        path = []
        # the clasp end, the left leg with slack, the U round the bottom, the right leg, the ring end
        path.append((cx - 0.004, y_top + 0.006, z))
        for s_ in range(0, 13):
            f = s_ / 12
            yy = y_top + (y_b - y_top) * f
            path.append((cx - a - 0.003 * math.sin(math.pi * f * 1.5 + k) * (1 - f) - 0.004 * (1 - f) ** 3, yy, z))
        for s_ in range(1, 12):
            ang = math.pi + math.pi * s_ / 12
            path.append((cx + a * math.cos(ang), y_b + a * math.sin(ang) * 1.15, z))
        for s_ in range(0, 13):
            f = 1 - s_ / 12
            yy = y_top + (y_b - y_top) * f
            path.append((cx + a + 0.003 * math.sin(math.pi * f * 1.3 + 2 * k) * (1 - f) + 0.004 * (1 - f) ** 3, yy, z))
        path.append((cx + 0.004, y_top + 0.006, z))
        lengths.append(round(chain(p, path, w, slot) * 1000))
        # lobster clasp on one end, the jump ring on the other, both lying on the velvet
        K.ellipsoid(p, (cx - 0.006, y_top + 0.0095, zt + 0.0012), 0.0018, 0.0034, 0.0012, slot, nu=10, nv=5)
        K.torus(p, 0.0020, 0.0005, slot, nu=10, nv=4, at=Matrix.Translation((cx + 0.005, y_top + 0.0085, zt + 0.0005)))
        # a pendant threaded on the U's bottom: a bail round the chain, the pendant lying below it
        yb = y_b - a * 1.15
        S.lathe(p, [(0.0, -0.0012), (0.0017, -0.0012), (0.0017, 0.0012), (0.0, 0.0012)], slot, segs=10,
                at=S.axis_frame((cx - 0.0012, yb, z), (cx + 0.0012, yb, z)))
        K.torus(p, 0.0019, 0.0005, slot, nu=10, nv=4, at=S.axis_frame((cx - 0.001, yb, z + 0.0002), (cx + 0.001, yb, z + 0.0002)))
        kind = ("disc", "solitaire", "bar", "disc")[k]
        if kind == "disc":
            pc = Vector((cx, yb - 0.0025 - 0.0065, zt + 0.0006))
            S.lathe(p, [(0.0, -0.0006), (0.0065, -0.0006), (0.0065, 0.0004), (0.0058, 0.0008), (0.0, 0.0008)],
                    slot, segs=28, at=Matrix.Translation(pc))
        elif kind == "solitaire":
            pc = Vector((cx, yb - 0.0025 - 0.004, zt + 0.0022))
            K.lathe_ring(p, 0.0031, 0.0038, -0.0022, 0.0006, slot, segs=16, at=Matrix.Translation(pc))
            K.brilliant(p, pc + Vector((0, 0, 0.0004)), 0.0062, GL, n=12)
        else:
            pc = Vector((cx, yb - 0.0025 - 0.009, zt + 0.0006))
            K.box(p, (pc.x - 0.0016, pc.y - 0.009, zt), (pc.x + 0.0016, pc.y + 0.009, zt + 0.0012), slot, bevel=0.0004)
    t.checks.update(box=None, plan=(L, Wd))
    t.notes.append(f"four chains, each in its own velvet channel, laid in a soft U with slack (laid lengths "
                   f"{lengths} mm), a rope chain: hexagonal section turned 30 degrees every 2.2 mm (the strands twist "
                   "and catch the light; no normal map in this pipeline), lobster clasp and jump ring at the ends; pendants on "
                   "bails at the bottom of the U: two discs, a solitaire in a bezel, a bar")
    t.wear = _tray_wear
    t.front = Vector((0, -1, 0))
    return t


def tray_earrings():
    t = _tray_tool("SM_Loot_Tray_Earrings_A", "TrayEarrings", "earrings", "tray_earrings")
    p = t.part("Tray", note="shell, four rows of slit cushions (pairs of velvet rolls), 5 x 4 cells, 20 pairs")
    floor = tray_shell(p)
    L, Wd, wall = TRAY_L, TRAY_W, 0.008
    inner_w = Wd - 2 * wall
    rows, cols = 4, 5
    r_roll = inner_w / (2 * rows) / 2
    zc = TRAY_H - 0.004 - r_roll
    K.box(p, (-L / 2 + wall, -Wd / 2 + wall, floor), (L / 2 - wall, Wd / 2 - wall, zc), VEL)
    for i in range(2 * rows):
        y = -inner_w / 2 + r_roll * (2 * i + 1)
        S.lathe(p, [(0.0, -L / 2 + wall + 0.0005), (r_roll, -L / 2 + wall + 0.0005), (r_roll, L / 2 - wall - 0.0005),
                    (0.0, L / 2 - wall - 0.0005)], VEL, segs=16, at=S.axis_frame((0, y, zc), (1, y, zc)))
    cell = (L - 2 * wall) / cols
    for c_ in range(1, cols):                   # thin velvet dividers mark the cells across the rows
        x = -L / 2 + wall + cell * c_
        K.box(p, (x - 0.0007, -Wd / 2 + wall, zc), (x + 0.0007, Wd / 2 - wall, zc + r_roll + 0.0015), VEL)
    top_at = lambda dy: zc + math.sqrt(max(0.0, r_roll ** 2 - (r_roll - abs(dy)) ** 2))
    plan = ["hoop", "stud", "drop", "stud", "hoop",
            "stud", "hoop", "stud", "drop", "stud",
            "drop", "stud", "hoop", "stud", "drop",
            "hoop", "drop", "stud", "hoop", "stud"]
    n = 0
    clear = []
    for r_ in range(rows):
        ys = -inner_w / 2 + r_roll * (4 * r_ + 2)              # the slit of row r_ (between its two rolls)
        for c_ in range(cols):
            x = -L / 2 + wall + cell * (c_ + 0.5)
            kind = plan[r_ * cols + c_]
            slot = GP if (r_ + 2 * c_) % 3 else SS
            if kind == "hoop":                 # side by side in the slit, in one plane, 2 mm clear
                R, bt = 0.0072, 0.0016
                off = R + bt / 2 + 0.001
                for s_ in (-1, 1):
                    ring(p, (x + s_ * off, ys, zc + 0.002 + R + bt / 2), (0, 1, 0), R, 0.0020, bt, slot, nu=24)
                clear.append(round((2 * off - 2 * (R + bt / 2)) * 1000, 2))
            elif kind == "stud":               # pushed through the slit: the setting on the velvet, the post below
                for s_ in (-1, 1):
                    set_stone(p, Vector((x + s_ * 0.0065, ys, top_at(0.0018) + 0.0012)), 0.0048, slot, n=12)
            else:                              # ball stud in the slit, a pear drop lying on the front roll
                for s_ in (-1, 1):
                    q = Vector((x + s_ * 0.0075, ys, top_at(0.0018)))
                    K.ellipsoid(p, (q.x, q.y, q.z + 0.0018), 0.0021, 0.0021, 0.0019, slot, nu=10, nv=4)
                    yd = ys - 0.0068
                    K.ellipsoid(p, (q.x, yd, top_at(yd - ys) + 0.0011), 0.0026, 0.0040, 0.0013, slot, nu=10, nv=4)
            n += 1
    t.checks.update(box=None, plan=(L, Wd))
    t.notes.append(f"{n} pairs in a 5 x 4 grid of slit cushions, one pair per cell: studs (round brilliants, 12 facets "
                   f"and a table, on four claws), hoops standing in the slit side by side, 24 segments round, "
                   f"{min(clear)} mm clear between them, ball studs with a pear drop lying on the front roll")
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
            d_ = abs((q - head).dot(twelve) - sign * (LUG_TIP[0] + 0.0012))
            if d_ < best:
                best, tb = d_, t_
        return tb
    t12, t6 = solve(1), solve(-1)
    end_links(p, fr, hero=True)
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
    # eight pillows (2 rows of 4), each with a watch: four on leather straps with a buckle, four on steel or gold
    # bracelets; strap and bracelet leave the lugs and lie round the pillow, their ends tucked into the tray floor
    cols, rows = 4, 2
    pw = (sx - 2 * wall) / cols
    ph = (sy - 2 * wall) / rows
    looks = [(SS, SS, PW, "strap"), (GP, GP, PW, "bracelet"), (SS, GP, PD, "bracelet"), (SS, SS, PD, "strap"),
             (GP, GP, PW, "strap"), (SS, GP, PW, "bracelet"), (SS, SS, PW, "bracelet"), (GP, SS, PD, "strap")]
    k = 0
    for r_ in range(rows):
        for c_ in range(cols):
            cx = -sx / 2 + wall + pw * (c_ + 0.5)
            cy = -sy / 2 + wall + ph * (r_ + 0.5)
            ay, az = 0.030, 0.021
            pzc = zf + az - 0.004
            S.sweep(base, [(cx - pw * 0.40, cy, pzc), (cx + pw * 0.40, cy, pzc)],
                    [(ay * math.cos(2 * math.pi * i / 12), az * math.sin(2 * math.pi * i / 12)) for i in range(12)], VEL,
                    up=(0, 0, 1))
            case, bez, dial, kind = looks[k % len(looks)]
            top = Vector((cx, cy, pzc + az + 0.0052))
            fr = S.frame(top, (1, 0, 0), (0, 1, 0))
            watch_head(base, fr, hero=False, bezel_slot=bez, case_slot=case, dial_slot=dial,
                       hand_slot=GP if bez == GP else SS)
            if kind == "bracelet":
                end_links(base, fr, outer=case, centre=bez, hero=False)
            for sy_ in (-1, 1):
                # from the lug tips (or the end link) down onto the pillow and round it to the floor
                y_tip = LUG_TIP[0] + (0.0 if kind == "strap" else 0.0004)
                path = [Vector((cx, cy + sy_ * (y_tip - 0.0030), top.z + LUG_TIP[1]))]
                for i in range(5):
                    a = math.radians(62 + (142 - 62) * i / 4)
                    path.append(Vector((cx, cy + sy_ * (ay + 0.0010) * math.sin(a), pzc + (az + 0.0010) * math.cos(a))))
                if kind == "strap":
                    S.sweep(base, [tuple(q) for q in path], S.rect(0.0016, 0.0196), PD, up=(1, 0, 0))
                    if sy_ < 0:                 # the buckle on the six o'clock strap, low on the pillow's front
                        a = math.radians(118)
                        bc = Vector((cx, cy - (ay + 0.0012) * math.sin(a), pzc + (az + 0.0012) * math.cos(a)))
                        tan = Vector((0.0, -ay * math.cos(a), -az * math.sin(a))).normalized()
                        base.push(S.frame(bc, (1, 0, 0), tan))
                        for x0, x1 in ((-0.0112, -0.0100), (0.0100, 0.0112)):
                            base.box((x0, -0.0050, -0.0012), (x1, 0.0050, 0.0016), case)
                        base.box((-0.0112, 0.0040, -0.0012), (0.0112, 0.0050, 0.0016), case)
                        base.box((-0.0005, -0.0040, 0.0008), (0.0005, 0.0046, 0.0015), case)
                        base.pop()
                else:                           # links of the simplified bracelet: one row, 0.3 mm apart
                    dist = [0.0]
                    for a_, b_ in zip(path, path[1:]):
                        dist.append(dist[-1] + (b_ - a_).length)
                    pitch = 0.0065
                    nlk = int(dist[-1] / pitch)
                    for i in range(nlk):
                        d_ = (i + 0.5) * pitch
                        j = max(q for q in range(len(dist)) if dist[q] <= d_)
                        j = min(j, len(path) - 2)
                        f = (d_ - dist[j]) / max(1e-9, dist[j + 1] - dist[j])
                        q = path[j].lerp(path[j + 1], f)
                        tan = (path[j + 1] - path[j]).normalized()
                        base.push(S.frame(q, (1, 0, 0), tan))
                        base.box((-0.0098, -(pitch - 0.0003) / 2, -0.0013), (0.0098, (pitch - 0.0003) / 2, 0.0013),
                                 case if i % 2 == 0 or bez == case else bez)
                        base.pop()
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

POCKETS = [  # (weight g, length, width): the insert's 16 pockets, cut for a cast bar each (Valcambi cast bar sizes)
    (500, 0.085, 0.040), (500, 0.085, 0.040),
    (250, 0.060, 0.033), (250, 0.060, 0.033), (250, 0.060, 0.033), (250, 0.060, 0.033),
    (100, 0.044, 0.026), (100, 0.044, 0.026), (100, 0.044, 0.026), (100, 0.044, 0.026), (100, 0.044, 0.026), (100, 0.044, 0.026),
    (50, 0.030, 0.020), (20, 0.023, 0.014), (20, 0.023, 0.014), (10, 0.019, 0.011),
]
FILLED = (12, 13, 14, 15)          # round 2 value ruling: about 100 g in small bars, the other pockets empty
BARS = [POCKETS[i] for i in FILLED]
AL = "Aluminium_Sheet"            # round 2: smooth sheet, not the cast speckle
DRAFT = math.radians(4.0)          # casting draft on every side
EDGE = 0.0012                      # the top arris, rounded


def bar_height(g, L, W):
    """Thickness of a cast bar of g grams on an L x W base with the casting draft (frustum volume), by iteration."""
    v = g / 1000 / GOLD_DENSITY
    h = v / (L * W)
    for _ in range(30):
        d = h * math.tan(DRAFT)
        a1 = L * W
        a2 = (L - 2 * d) * (W - 2 * d)
        h = 3 * v / (a1 + a2 + math.sqrt(a1 * a2))
    return h


def cast_bar(m, g, L, W):
    """A cast bar at the origin (base on z 0, L along x): 4 degree draft, 2 mm rounded corners in plan, the top arris
    rounded over 1.2 mm, the top faintly concave (0.1 mm); weight and fineness stamped 0.3 mm into the top."""
    h = bar_height(g, L, W)
    d = h * math.tan(DRAFT)

    def solid(s):
        rings = []
        for z, ins in ((0.0, 0.0), (h - EDGE, (h - EDGE) * math.tan(DRAFT)),
                       (h - EDGE * 0.3, (h - EDGE) * math.tan(DRAFT) + EDGE * 0.7), (h, d + EDGE)):
            outline = S.rounded_rect(L - 2 * ins, W - 2 * ins, max(0.0006, 0.0020 - ins * 0.5), seg=2)
            rings.append([s._vert((u, v, z), True) for u, v in outline])
        sl = s.slot(GC)
        n = len(rings[0])
        s.bm.faces.new(list(reversed(rings[0]))).material_index = sl
        for a_, b_ in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                s.bm.faces.new((a_[i], a_[j], b_[j], b_[i])).material_index = sl
        c = s._vert((0.0, 0.0, h - 0.00010), True)
        for i in range(n):
            s.bm.faces.new((rings[-1][i], rings[-1][(i + 1) % n], c)).material_index = sl

    size_ = min(0.0036, W * 0.20)
    lines = [(f"{g} g", W * 0.17), ("999.9", -W * 0.17)]

    def stamp(body, yo):
        def cut(s):
            S.text(s, body, size_, GC, depth=0.0008, resolution=4, width=L - 2 * d - 0.006,
                   at=Matrix.Translation((0.0, yo, h - 0.0003 - 0.0003)))
        return cut
    K.boolean_many(m, solid, [stamp(b, yo) for b, yo in lines])
    return h


def gold_case():
    sx, sy, sz = 0.450, 0.300, 0.100
    ref = [dict(what="builder box (Unity x, y, z), core", ref_m=[0.3, 0.1, 0.45],
                source="JewellerBuilder.BuildHeist gold bar case: Unity 0.3 x 0.1 x 0.45 m (strong room shelf); latches "
                       "and handle stand off it (footprint)", key="box"),
           dict(what="500 g pocket length x width", ref_m=[0.085, 0.040], source="Valcambi cast bars: 500 g 40 x 85 mm",
                key="b500"),
           dict(what="50 g bar length x width", ref_m=[0.030, 0.020], source="Valcambi cast bars: 50 g 20 x 30 mm",
                key="b50")]
    total = sum(b[0] for b in BARS)
    t = Tool("SM_Loot_GoldCase_A", "GoldCase", f"Gold bar case: an aluminium sheet case with a black foam insert cut "
             f"for 16 cast bars, of which {len(BARS)} hold cast 999.9 bars ({total} g: 1 x 50 g, 2 x 20 g, 1 x 10 g, "
             f"the shop's working stock; round 2 value ruling) and twelve stand empty; weight and fineness stamped, "
             f"no refiner mark; two latches, a carry handle; 8,000 in the game's money, an eighth of a bag", ref)
    base = t.part("Base", note="lower shell, frame and corners, latches, handle, foam insert, four bars")
    hb = 0.070
    frame = 0.006
    # shell: a 2 mm aluminium sheet tray (floor and four walls) inside an extrusion frame round the rim, corner caps
    K.box(base, (-sx / 2 + 0.002, -sy / 2 + 0.002, 0.0), (sx / 2 - 0.002, sy / 2 - 0.002, 0.004), AL, bevel=0.0015)
    for yy in (-1, 1):
        y0 = -sy / 2 + 0.002 if yy < 0 else sy / 2 - 0.004
        K.box(base, (-sx / 2 + 0.002, y0, 0.004), (sx / 2 - 0.002, y0 + 0.002, hb - frame * 2), AL)
    for xx in (-1, 1):
        x0 = -sx / 2 + 0.002 if xx < 0 else sx / 2 - 0.004
        K.box(base, (x0, -sy / 2 + 0.004, 0.004), (x0 + 0.002, sy / 2 - 0.004, hb - frame * 2), AL)
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - frame
        K.box(base, (-sx / 2, y0, hb - frame * 2), (sx / 2, y0 + frame, hb), AL, bevel=0.001)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - frame
        K.box(base, (x0, -sy / 2 + frame, hb - frame * 2), (x0 + frame, sy / 2 - frame, hb), AL, bevel=0.001)
    for xx in (-1, 1):
        for yy in (-1, 1):
            cx, cy = xx * (sx / 2 - 0.012), yy * (sy / 2 - 0.012)
            K.box(base, (cx - 0.013, cy - 0.013, 0.0), (cx + 0.013, cy + 0.013, 0.016), PD, bevel=0.003)
    # foam insert with the 16 pockets (boolean); four bars in the small pockets, the rest empty
    zf0, zf1 = 0.004, hb - 0.004
    lay = _bar_layout(sx - 0.030, sy - 0.030)

    def foam(m):
        m.box((-sx / 2 + frame + 0.001, -sy / 2 + frame + 0.001, zf0), (sx / 2 - frame - 0.001, sy / 2 - frame - 0.001, zf1), RG)

    def pockets(m):
        for (g, L, W), (x, y) in lay:
            m.box((x - L / 2 - 0.0015, y - W / 2 - 0.0015, zf1 - bar_height(g, L, W) - 0.004),
                  (x + L / 2 + 0.0015, y + W / 2 + 0.0015, zf1 + 0.002), RG)
    S.boolean(base, foam, pockets)
    heights = []
    for k, ((g, L, W), (x, y)) in enumerate(lay):
        if k not in FILLED:
            continue
        z0 = zf1 - bar_height(g, L, W) - 0.004
        base.push(Matrix.Translation((x, y, z0)))
        heights.append((g, round(cast_bar(base, g, L, W) * 1000, 2)))
        base.pop()
    # front latches and handle
    for x in (-0.13, 0.13):
        K.box(base, (x - 0.020, -sy / 2 - 0.006, hb - 0.028), (x + 0.020, -sy / 2, hb - 0.004), SS, bevel=0.0012)
    S.sweep(base, [(-0.060, -sy / 2 - 0.002, hb - 0.020), (-0.055, -sy / 2 - 0.024, hb - 0.030), (0.055, -sy / 2 - 0.024, hb - 0.030),
                   (0.060, -sy / 2 - 0.002, hb - 0.020)], S.rounded_rect(0.012, 0.016, 0.004, seg=2), PD, up=(0, 0, 1))
    lid = t.part("Lid", parent=base, loc=(0.0, sy / 2, hb),
                 motion=dict(kind="rotate", axis=(-1, 0, 0), travel_deg=[0, 100], note="0 shut, 100 open"))
    lid.tool_frame()
    lh = sz - hb
    K.box(lid, (-sx / 2 + 0.002, -sy / 2 + 0.002, hb + lh - 0.004), (sx / 2 - 0.002, sy / 2 - 0.002, hb + lh), AL, bevel=0.0015)
    for yy in (-1, 1):
        y0 = -sy / 2 + 0.002 if yy < 0 else sy / 2 - 0.004
        K.box(lid, (-sx / 2 + 0.002, y0, hb + frame * 2), (sx / 2 - 0.002, y0 + 0.002, hb + lh - 0.004), AL)
    for xx in (-1, 1):
        x0 = -sx / 2 + 0.002 if xx < 0 else sx / 2 - 0.004
        K.box(lid, (x0, -sy / 2 + 0.004, hb + frame * 2), (x0 + 0.002, sy / 2 - 0.004, hb + lh - 0.004), AL)
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - frame
        K.box(lid, (-sx / 2, y0, hb), (sx / 2, y0 + frame, hb + frame * 2), AL, bevel=0.001)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - frame
        K.box(lid, (x0, -sy / 2 + frame, hb), (x0 + frame, sy / 2 - frame, hb + frame * 2), AL, bevel=0.001)
    K.box(lid, (-sx / 2 + frame + 0.001, -sy / 2 + frame + 0.001, hb + lh - 0.016), (sx / 2 - frame - 0.001, sy / 2 - frame - 0.001, hb + lh - 0.004), RG)
    for xx in (-1, 1):
        for yy in (-1, 1):
            cx, cy = xx * (sx / 2 - 0.012), yy * (sy / 2 - 0.012)
            K.box(lid, (cx - 0.013, cy - 0.013, hb + lh - 0.012), (cx + 0.013, cy + 0.013, hb + lh), PD, bevel=0.003)
    for x in (-0.13, 0.13):
        K.box(lid, (x - 0.014, -sy / 2 - 0.004, hb + 0.002), (x + 0.014, -sy / 2, hb + 0.012), SS, bevel=0.0008)
    lid.pop()
    t.checks.update(box=[sy, sz, sx], b500=(0.085, 0.040), b50=(0.030, 0.020))
    t.notes.append("bar thicknesses from the mass at 19.32 g/cm3 with a 4 degree draft: " +
                   ", ".join(f"{g} g {h_} mm" for g, h_ in heights) +
                   "; 20 g and 10 g bar plans (23 x 14, 19 x 11 mm) are estimates, no source fetched; figures stamped "
                   "0.3 mm deep by boolean, in Gold_Cast")

    def wear(part, p_, n, conv):
        # a working case: corners and the lid's front edge scratched and knocked (wear mask, no dents modelled)
        corner = min(abs(abs(p_.x) - sx / 2), abs(abs(p_.y) - sy / 2)) < 0.004 and \
            (abs(abs(p_.x) - sx / 2) < 0.03 or abs(abs(p_.y) - sy / 2) < 0.03)
        lid_edge = part == "Lid" and p_.y < -sy / 2 + 0.008 and p_.z < hb + 0.014
        r = max(0.45 * conv, 0.85 if (corner and (abs(abs(p_.x) - sx / 2) < 0.03 and abs(abs(p_.y) - sy / 2) < 0.03)) else 0.0,
                0.7 if lid_edge else 0.0)
        b = 0.25 if (n.z > 0.9 and p_.z > sz - 0.003) else 0.0
        g = 0.6 if (abs(p_.y + sy / 2) < 0.03 and abs(p_.x) < 0.07 and p_.z < hb) else 0.0
        return (r, g, b)

    t.wear = wear
    t.lods = True
    t.front = Vector((0, -1, 0))
    return t


def _bar_layout(W_, D_):
    """Rows of pockets in the foam: two 500 g and two 250 g, then two 250 g and three 100 g, then three 100 g and the
    four small bars (50, 20, 20, 10 g), even gaps."""
    rows = [POCKETS[0:4], POCKETS[4:9], POCKETS[9:16]]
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

NOTE_L, NOTE_W, NOTE_T = 0.140, 0.077, 0.00011        # euro-50 size class, about 0.11 mm a sheet
CASH = [(50, 20), (20, 20), (10, 10)]                  # (value, count): 1,000 + 400 + 100 = 1,500 (GDD value)


def note_print(p, z, value, ink_a=PB, ink_b=PSI, ink_c=PSW, base=PN, corners=(True, True, True, True)):
    """The top note of a group: a 140 x 77 mm sheet whose top face carries a generic print as faces of a constrained
    triangulation (border, a portrait-free oval panel, guilloche-like waves, a value panel) in two low-contrast
    tones, the figure raised 0.1 mm in each corner (16 segments a curve) in a third. Side and underside closed."""
    from mathutils.geometry import delaunay_2d_cdt
    L, W = NOTE_L, NOTE_W
    marks = []                                         # (outer polygon, [holes], slot)

    def rect(x0, y0, x1, y1):
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

    def ellipse(cx, cy, rx, ry, n=28):
        return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
    marks.append((rect(-L / 2 + 0.003, -W / 2 + 0.003, L / 2 - 0.003, W / 2 - 0.003),
                  [rect(-L / 2 + 0.0042, -W / 2 + 0.0042, L / 2 - 0.0042, W / 2 - 0.0042)], ink_a))
    marks.append((ellipse(0.028, 0.0, 0.021, 0.024), [ellipse(0.028, 0.0, 0.0185, 0.0215)], ink_a))
    marks.append((ellipse(0.028, 0.0, 0.0150, 0.0175), [], ink_b))
    marks.append((rect(-L / 2 + 0.010, -0.020, -L / 2 + 0.042, 0.020), [], ink_b))
    for k in range(3):                                 # guilloche-like waves across the middle
        y0 = -0.026 + 0.026 * k
        top = [(-0.026 + 0.050 * i / 24, y0 + 0.004 * math.sin(i / 24 * 4 * math.pi + k)) for i in range(25)]
        strip = top + [(x, y - 0.0007) for x, y in reversed(top)]
        marks.append((strip, [], ink_a))
    verts, cons = [], []
    for outer, holes, _ in marks:
        for poly in [outer] + holes:
            b = len(verts)
            verts += poly
            cons += [(b + i, b + (i + 1) % len(poly)) for i in range(len(poly))]
    b_out = len(verts)
    verts += rect(-L / 2, -W / 2, L / 2, W / 2)
    cons += [(b_out + i, b_out + (i + 1) % 4) for i in range(4)]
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
        if abs(cen.x) > L / 2 or abs(cen.y) > W / 2:
            continue
        if (ov[b] - ov[a]).cross(ov[c] - ov[a]) < 0:
            b, c = c, b
        slot = base
        for outer, holes, sl in marks:
            if inside(cen, outer) and not any(inside(cen, h) for h in holes):
                slot = sl
        p.bm.faces.new((top[a], top[b], top[c])).material_index = p.slot(slot)
    where = {}
    for k, origs in enumerate(orig):
        for o in origs:
            where.setdefault(o, k)
    edge = [top[where[b_out + i]] for i in range(4)]
    bot = [p._vert((x, y, z - NOTE_T), True) for x, y in rect(-L / 2, -W / 2, L / 2, W / 2)]
    sl = p.slot(base)
    for i in range(4):
        j = (i + 1) % 4
        p.bm.faces.new((bot[i], bot[j], edge[j], edge[i])).material_index = sl
    p.bm.faces.new(list(reversed(bot))).material_index = sl
    p.parts += 1
    big, small = 0.0105, 0.0065
    for (sx_, sy_), on in zip(((1, 1), (-1, -1), (-1, 1), (1, -1)), corners):
        if not on:
            continue
        size_ = big if sx_ * sy_ > 0 else small
        S.text(p, str(value), size_, ink_c, depth=0.0001, resolution=16,
               at=Matrix.Translation((sx_ * (L / 2 - 0.016), sy_ * (W / 2 - 0.011), z)))


def note_pile(p, at, rng):
    """The office's float: about 20 x 50, 20 x 20 and 10 x 10 in one pile, each value slightly turned and shifted
    from the one under it (the edges fan), a few sheets in each value standing proud, one rubber band round it."""
    p.push(at)
    z = 0.0
    for gi, (value, count) in enumerate(CASH):
        rot_ = (-0.05, 0.035, -0.02)[gi]
        off = Vector(((0.004, -0.003, 0.002)[gi], (0.002, -0.002, 0.003)[gi], 0.0))
        p.push(Matrix.Translation(off + Vector((0, 0, z))) @ Matrix.Rotation(rot_, 4, "Z"))
        h_group = count * NOTE_T
        # the group's sheets as four packets, each shifted by up to 1 mm: the side shows stacked lines and uneven edges
        packets = 4 if count >= 20 else 2
        hp = (h_group - NOTE_T) / packets
        for k in range(packets):
            dx, dy = rng.uniform(-0.0010, 0.0010), rng.uniform(-0.0008, 0.0008)
            p.box((-NOTE_L / 2 + dx, -NOTE_W / 2 + dy, k * hp), (NOTE_L / 2 + dx, NOTE_W / 2 + dy, (k + 1) * hp - 0.00002), PN)
        corners = (True, True, True, True) if gi == len(CASH) - 1 else (False, False, False, False)
        note_print(p, h_group, value, corners=corners)
        p.pop()
        z += h_group + 0.00002
    # one rubber band across the pile, 40 mm in from its right end
    hz = z
    xb = 0.030
    ring_ = []
    for a in range(16):
        t = 2 * math.pi * a / 16
        y = (NOTE_W / 2 + 0.0012) * max(-1.0, min(1.0, 1.25 * math.cos(t)))
        zz = hz / 2 + (hz / 2 + 0.0008) * max(-1.0, min(1.0, 1.25 * math.sin(t)))
        ring_.append((xb, y, zz))
    S.sweep(p, ring_ + [ring_[0]], S.rect(0.0016, 0.0006), RG, up=[(1, 0, 0)] * 17, caps=(True, True))
    p.pop()
    return hz


def cash_box():
    sx, sy, sz = 0.300, 0.300, 0.150
    total = sum(v * n for v, n in CASH)
    ref = [dict(what="builder box (Unity x, y, z), core", ref_m=[0.3, 0.15, 0.3],
                source="JewellerBuilder.BuildHeist cash box: Unity 0.3 x 0.15 x 0.3 m (office desk); lock, feet and the "
                       "piano hinge stand off it (footprint)", key="box"),
           dict(what="banknote 140 x 77 mm", ref_m=[0.140, 0.077], source="euro 50 size (the game's euro implies it; "
                "review round 1): a generic note, no real design", key="note")]
    t = Tool("SM_Loot_CashBox_A", "CashBox", f"Cash box: the office's painted steel cash box, its handle folded flat "
             f"into a recess in the lid, a piano hinge at the back and a cylinder lock; a lift-out coin tray and under "
             f"it the float in one pile under a rubber band (20 x 50, 20 x 20, 10 x 10 = {total:,} in generic notes, "
             f"no bank straps); 1,500 in the game's money, an eighth of a bag", ref)
    base = t.part("Base", note="steel body, lock, the lower half of the piano hinge, the pile of notes")
    hb = 0.110
    K.box(base, (-sx / 2, -sy / 2, 0.0), (sx / 2, sy / 2, 0.004), PSW, bevel=0.002)
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - 0.004
        K.box(base, (-sx / 2, y0, 0.004), (sx / 2, y0 + 0.004, hb), PSW, bevel=0.0015)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - 0.004
        K.box(base, (x0, -sy / 2 + 0.004, 0.004), (x0 + 0.004, sy / 2 - 0.004, hb), PSW, bevel=0.0015)
    # lock: cylinder escutcheon on the front, its key slot
    S.lathe(base, S.chamfered_cyl(0.011, 0.0, 0.004, 0.001), SS, segs=16,
            at=K.clear_frame(Vector((0.0, -sy / 2, hb - 0.022)), (0, -1, 0)))
    K.box(base, (-0.0009, -sy / 2 - 0.0045, hb - 0.028), (0.0009, -sy / 2 - 0.0040, hb - 0.016), PD)
    # piano hinge along the back: 12 knuckles on the hinge axis, the even ones on the body, the odd ones on the lid
    n_k, kl = 12, (sx - 0.020) / 12
    hinge_axis = (sy / 2 + 0.0025, hb)
    for k in range(n_k):
        x0 = -sx / 2 + 0.010 + k * kl + 0.0003
        part_ = base if k % 2 == 0 else None
        if part_ is None:
            continue
        S.lathe(base, S.chamfered_cyl(0.0025, 0.0, kl - 0.0006, 0.0003), SS, segs=8,
                at=S.axis_frame((x0, hinge_axis[0], hinge_axis[1]), (x0 + 1, hinge_axis[0], hinge_axis[1])))
        K.box(base, (x0, sy / 2, hb - 0.012), (x0 + kl - 0.0006, sy / 2 + 0.0008, hb - 0.0015), SS)
    import random
    rng = random.Random(7)
    pile_h = note_pile(base, Matrix.Translation((-0.050, 0.020, 0.004)) @ Matrix.Rotation(0.06, 4, "Z"), rng)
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
    rng = random.Random(3)
    for k in range(5):
        cx = -tw / 2 + tw * (k + 0.5) / 5
        d = (0.0233, 0.0258, 0.0243, 0.0222, 0.0197)[k]
        for j in range(3 + k % 3):
            c = Vector((cx + rng.uniform(-0.012, 0.012), -sy / 2 + 0.051 + rng.uniform(-0.025, 0.025), tz0 + 0.003 + 0.002 * j))
            slot = GP if k in (0, 1) and j % 2 == 0 else SS
            S.lathe(tray, S.chamfered_cyl(d / 2, 0.0, 0.0021, 0.0004), slot, segs=12,
                    at=Matrix.Translation(c) @ Matrix.Rotation(rng.uniform(-0.15, 0.15), 4, "X"))
    tray.pop()
    lid = t.part("Lid", parent=base, loc=(0.0, sy / 2 + 0.0025, hb),
                 motion=dict(kind="rotate", axis=(-1, 0, 0), travel_deg=[0, 100], note="0 shut, 100 open (piano hinge)"))
    lid.tool_frame()
    lh = sz - hb
    # lid top with a recess pressed in for the folded handle (150 x 34 x 3 mm): the top plate in four abutting pieces
    # round it (flat, no bevel, so no joint shows) and the recess floor under it
    rx0, rx1, ry0, ry1, rd = -0.075, 0.075, -0.047, -0.013, 0.003
    zt0, zt1 = hb + lh - 0.004, hb + lh
    K.box(lid, (-sx / 2, -sy / 2, zt0), (sx / 2, ry0, zt1), PSW)
    K.box(lid, (-sx / 2, ry1, zt0), (sx / 2, sy / 2, zt1), PSW)
    K.box(lid, (-sx / 2, ry0, zt0), (rx0, ry1, zt1), PSW)
    K.box(lid, (rx1, ry0, zt0), (sx / 2, ry1, zt1), PSW)
    K.box(lid, (rx0, ry0, zt0), (rx1, ry1, zt1 - rd), PSW)
    for yy in (-1, 1):
        y0 = -sy / 2 if yy < 0 else sy / 2 - 0.004
        K.box(lid, (-sx / 2, y0, hb), (sx / 2, y0 + 0.004, hb + lh - 0.004), PSW, bevel=0.0015)
    for xx in (-1, 1):
        x0 = -sx / 2 if xx < 0 else sx / 2 - 0.004
        K.box(lid, (x0, -sy / 2 + 0.004, hb), (x0 + 0.004, sy / 2 - 0.004, hb + lh - 0.004), PSW, bevel=0.0015)
    # the handle folded flat in its recess: two pivot blocks and a flat steel bow
    zr = zt1 - rd
    for x in (rx0 + 0.006, rx1 - 0.006):
        K.box(lid, (x - 0.004, ry1 - 0.010, zr), (x + 0.004, ry1 - 0.002, zr + 0.0026), SS, bevel=0.0006)
    S.sweep(lid, [(rx0 + 0.006, ry1 - 0.006, zr + 0.0013), (rx0 + 0.012, ry0 + 0.008, zr + 0.0013),
                  (rx1 - 0.012, ry0 + 0.008, zr + 0.0013), (rx1 - 0.006, ry1 - 0.006, zr + 0.0013)],
            S.rounded_rect(0.008, 0.0024, 0.0008, seg=1), SS, up=(0, 0, 1))
    # the lid's half of the piano hinge
    for k in range(n_k):
        if k % 2 == 0:
            continue
        x0 = -sx / 2 + 0.010 + k * kl + 0.0003
        S.lathe(lid, S.chamfered_cyl(0.0025, 0.0, kl - 0.0006, 0.0003), SS, segs=8,
                at=S.axis_frame((x0, hinge_axis[0], hinge_axis[1]), (x0 + 1, hinge_axis[0], hinge_axis[1])))
        K.box(lid, (x0, sy / 2, hb + 0.0015), (x0 + kl - 0.0006, sy / 2 + 0.0008, hb + 0.012), SS)
    lid.pop()
    t.checks.update(box=[sy, sz, sx], note=(NOTE_L, NOTE_W))
    t.notes.append(f"notes 140 x 77 mm, {sum(n for _, n in CASH)} sheets in one pile {pile_h * 1000:.1f} mm high: "
                   f"{', '.join(f'{n} x {v}' for v, n in CASH)} = {total:,}; one rubber band, no bank straps; print "
                   "generic (border, oval panel, waves, value panel) in Paper_Band and Paint_Safe_Interior on "
                   "Paper_Banknote, figures raised 0.1 mm in Paint_Safe_Worn at 16 segments a curve")

    def wear(part, p_, n, conv):
        # the office's daily box: corners and the base scuffed to bare steel, the handle recess rubbed
        corner = abs(abs(p_.x) - sx / 2) < 0.006 and abs(abs(p_.y) - sy / 2) < 0.006
        r = max(0.4 * conv, 0.9 * conv + 0.3 if corner else 0.0, 0.6 if p_.z < 0.006 else 0.0)
        g = 0.7 if (part == "Lid" and abs(p_.y + 0.03) < 0.02 and abs(p_.x) < 0.075 and n.z > 0.5
                    and p_.z > sz - 0.0035) else 0.0
        b = 0.3 if (n.z > 0.9 and p_.z > sz - 0.003 and part == "Lid") else 0.0
        return (min(1.0, r), g, b)

    t.wear = wear
    t.lods = True
    t.front = Vector((0, -1, 0))
    return t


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
                    details=[("open", "open", ("tool", (0.0, 0.0, 0.065)), (0.10, -0.62, 0.78), 0.32),
                             ("bars", "open", ("tool", (0.105, 0.079, 0.060)), (0.05, -0.55, 0.83), 0.20)],
                    place=[("gold bar case", centre("gold"), 270.0, "Loot/gold bar case")],
                    builder=dict(name="Loot/gold bar case", min=BOX["gold"][0], max=BOX["gold"][1])))
    t = cash_box()
    out.append(dict(tool=t, pose=pose_box, states=["closed", "open", "open_tray_out"], rest="closed",
                    details=[("open", "open_tray_out", ("tool", (0.0, -0.01, 0.03)), (0.10, -0.62, 0.78), 0.34),
                             ("notes", "open_tray_out", ("tool", (-0.045, 0.020, 0.008)), (0.25, -0.55, 0.80), 0.22),
                             ("lid", "closed", ("tool", (0.0, -0.03, 0.150)), (0.30, -0.70, 0.65), 0.30)],
                    place=[("cash box", centre("cash"), 270.0, "Loot/cash box")],
                    builder=dict(name="Loot/cash box", min=BOX["cash"][0], max=BOX["cash"][1])))
    return out


def set_trays(entries, visible):
    for e in entries:
        if e["tool"].tag.startswith("Tray"):
            for p in e["tool"].parts:
                p.obj.hide_render = not visible


def set_shots(shot, entries):
    """Each loot piece where the level puts it, by night (room fill and the player's torch) and by day: first from a
    game viewpoint (eye 1.65 m, the player's 75 degrees, inside the room's ART_BIBLE 5.1 band), then a close-up that is
    no stand point."""
    def closed(k):
        for e in entries:
            if e.get("pose"):
                e["pose"](e["tool"], e["rest"])
        set_trays(entries, False)
    sr = dict(band="secure", fills=("Fill Strong Room",))
    shot("gold_case_shelf", (8.30, 1.65, 12.30), (7.10, 0.95, 12.52), 75.0, torch_at=(8.34, 1.52, 12.32),
         torch_to=(7.10, 0.95, 12.52), torch_w=30.0, prep=closed, **sr,
         note="game view: from inside the strong room door, eye 1.65 m, 75 degrees, 1.4 m from the gold bar case on the "
              "shelf's 0.9 m board (grey shelf unit: batch 3)")
    shot("gold_case_close", (8.05, 1.55, 12.10), (7.10, 0.95, 12.52), 60.0, torch_at=(8.10, 1.50, 12.14),
         torch_to=(7.10, 0.95, 12.52), torch_w=22.0, prep=closed,
         note="close-up, no stand point: the case on its shelf")
    st = dict(band="secure", fills=("Fill Stockroom",))
    shot("watch_boxes_shelf", (8.30, 1.65, 10.45), (7.10, 0.97, 10.50), 75.0, torch_at=(8.34, 1.52, 10.47),
         torch_to=(7.10, 0.97, 10.5), torch_w=30.0, prep=closed, **st,
         note="game view: in the stockroom, eye 1.65 m, 75 degrees, 1.4 m from the two watch boxes on the shelf's 0.9 m "
              "board (grey shelf unit: batch 3)")
    shot("watch_boxes_close", (8.25, 1.55, 10.05), (7.10, 0.97, 10.50), 60.0, torch_at=(8.30, 1.50, 10.10),
         torch_to=(7.10, 0.97, 10.5), torch_w=22.0, prep=closed, note="close-up, no stand point")
    of = dict(band="office", fills=("Fill Office",))
    shot("cash_box_desk", (2.05, 1.65, 10.55), (0.80, 0.82, 10.80), 75.0, torch_at=(2.08, 1.52, 10.57),
         torch_to=(0.80, 0.82, 10.8), torch_w=30.0, prep=closed, **of,
         note="game view: in the office, eye 1.65 m, 75 degrees, 1.5 m from the cash box on the desk (grey block: the "
              "desk is a later batch)")
    shot("cash_box_close", (2.15, 1.50, 10.35), (0.80, 0.80, 10.80), 60.0, torch_at=(2.10, 1.45, 10.40),
         torch_to=(0.80, 0.80, 10.8), torch_w=22.0, prep=closed, note="close-up, no stand point")
    sw = dict(band="street", fills=("Street Lamp",))
    shot("display_watch_window", (7.80, 1.65, -1.80), (7.80, 0.93, 0.50), 75.0, torch_at=(7.70, 1.50, -1.75),
         torch_to=(7.80, 0.93, 0.50), torch_w=30.0, prep=closed, **sw,
         note="game view: from the pavement, eye 1.65 m, 75 degrees, 2.3 m from the display watch on its cuff in the "
              "east window bed (bed, partition and housing as SecurityPass builds them); grille up; street lamps and "
              "the player's torch through the glass by night")
    shot("display_watch_close", (7.72, 1.45, -0.55), (7.80, 0.93, 0.50), 30.0, torch_at=(7.62, 1.40, -0.50),
         torch_to=(7.80, 0.93, 0.50), torch_w=10.0, prep=closed,
         note="close-up, no stand point: 0.55 m off the glass, 30 degree lens")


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
