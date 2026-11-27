"""Batch06 helpers: paths, slots, glazing members, panes with holes, fracture patterns."""

import math
import os
import random
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import arch_materials as AM   # noqa: E402
from drylib import assembly as A          # noqa: E402
from drylib import geo                    # noqa: E402
from drylib import shapes as S            # noqa: E402

AM.register()

BATCH = "Batch06_Architecture"
PC, ST, GL, GC = "Powder_Coat_Anthracite", "Stone_Granite", "Glass_Laminated", "Glass_Crazed"
SS, GV, AL, RS, RG = "Stainless_Brushed", "Galvanised", "Aluminium_Cast", "Rubber_Smooth", "Rubber_Grip"
PM, PD, PW, SP, SPW = "Plastic_Mid", "Plastic_Dark", "Plastic_White", "Steel_Painted", "Steel_Painted_Worn"
CS, RM, SKF, SKB, CO = "Concrete_Stair", "Roof_Membrane", "Skirting_Front", "Skirting_Back", "Cornice"
MM = 0.001


def B(x, y, z):
    """Unity (x, y, z) to Blender (x, z, y)."""
    return (x, z, y)


# ---------------------------------------------------------------- the glazing system section (metres, y = depth)
# Street face y = -0.025, inside face y = +0.025 (system depth 50 mm, the builder's leaf depth). Glass 15 mm on the
# street side of the centre (EN 356 P6B laminated, 15 mm), held by an outer fixed lip and an inner clip-on bead (beads
# inside: a security pane cannot be unbeaded from the street), EPDM wedge gaskets both faces.
SYS = dict(yo=-0.025, lip=-0.017, gl0=-0.013, gl1=0.002, bead0=0.006, yi=0.025, pocket=0.018, g_in=0.0048, g_vis=0.002)
GLASS_T = SYS["gl1"] - SYS["gl0"]


def mbox(p, ori, a0, a1, c0, c1, y0, y1, slot, bevel=0.0, core=True, skip=()):
    if a1 - a0 < 1e-5 or c1 - c0 < 1e-5 or y1 - y0 < 1e-5:
        return
    if ori == "v":
        p.box((c0, y0, a0), (c1, y1, a1), slot, bevel=bevel, core=core, skip=skip)
    else:
        p.box((a0, y0, c0), (a1, y1, c1), slot, bevel=bevel, core=core, skip=skip)


def member(p, ori, a0, a1, c0, c1, glaze, back=None, slot=PC, s=SYS, bevel=0.0008, front_skip=()):
    """A glazing member: along a0..a1, across c0..c1 (sightline), glaze: {side: [(ga0, ga1), ...]} where side +1
    means the glass is on the c1 side, -1 on the c0 side, and each range is a run of bead and gasket."""
    back = s["yi"] if back is None else back
    pocket = s["pocket"]
    mbox(p, ori, a0, a1, c0, c1, s["yo"], s["lip"], slot, bevel)
    cc0 = c0 + (pocket if -1 in glaze else 0.0)
    cc1 = c1 - (pocket if 1 in glaze else 0.0)
    mbox(p, ori, a0, a1, cc0, cc1, s["lip"], min(back, s["yi"]), slot, bevel)
    if back > s["yi"] + 1e-6:
        mbox(p, ori, a0, a1, c0, c1, s["yi"], back, slot, bevel)
    for side, runs in glaze.items():
        edge = c1 if side > 0 else c0
        b0, b1 = (edge - pocket, edge) if side > 0 else (edge, edge + pocket)
        g0, g1 = (edge - s["g_in"], edge + s["g_vis"]) if side > 0 else (edge - s["g_vis"], edge + s["g_in"])
        for ga0, ga1 in runs:
            mbox(p, ori, ga0, ga1, b0, b1, s["bead0"], s["yi"], slot, 0.0015)
            mbox(p, ori, ga0, ga1, g0, g1, s["lip"], s["gl0"], RS)
            mbox(p, ori, ga0, ga1, g0, g1, s["gl1"], s["bead0"], RS)


# ---------------------------------------------------------------- panes (in the pane plane: u = x, v = z)

def pane_frame():
    """Plate frame: plate-local (u, v, w) -> assembly (x, z, -y), so S.plate's w runs towards the street."""
    return Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def pane(p, x0, x1, z0, z1, slot=GL, s=SYS, chamfer=0.0007):
    p.box((x0, s["gl0"], z0), (x1, s["gl1"], z1), slot, bevel=chamfer)


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def _inside(pt, poly):
    hit = False
    x, z = pt
    n = len(poly)
    for i in range(n):
        (ax, az), (bx, bz) = poly[i], poly[(i + 1) % n]
        if (az > z) != (bz > z) and ax + (z - az) * (bx - ax) / (bz - az) > x:
            hit = not hit
    return hit


def glass_pane(p, x0, x1, z0, z1, slot=GL, s=SYS, centre=None, rim=None, craze=None, dish=0.0, seed=1, n_craze=260,
               rim_slot=GC, frost=None):
    """One closed solid pane between y gl0 (street) and gl1 (inside), in the plane u = x, v = z.

    Its two faces are one constrained Delaunay triangulation of the outline, the hole rim (rim: [(x, z), ...] round
    centre, or None) and points scattered in the crazed zone; walls stand only on the outline and on the hole rim, so
    a hole or a crazed zone never shows a seam. craze = (r_in, r_out): triangles take Glass_Crazed with a probability
    of 1 up to r_in + 30 mm falling to 0 at r_out (the white crazing of a laminated pane round a blow), and the pane is
    dished into the room (+y) by `dish` inside r_in, easing to 0 at r_out. frost = r: a scored ring (Glass_Crazed)
    from the hole rim to r (a cutter hole's ground edge). Returns (triangles in Glass_Crazed, all triangles)."""
    from mathutils.geometry import delaunay_2d_cdt
    rnd = random.Random(seed)
    pts, cons = [], []

    def loop(poly):
        b = len(pts)
        pts.extend(Vector(q) for q in poly)
        cons.extend((b + i, b + (i + 1) % len(poly)) for i in range(len(poly)))

    loop([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])
    if rim:
        loop(rim)
    cx, cz = centre if centre is not None else ((x0 + x1) / 2, (z0 + z1) / 2)
    r_hole = max(math.hypot(x - cx, z - cz) for x, z in rim) if rim else 0.0

    def ok(x, z, pad=0.004):
        return x0 + pad < x < x1 - pad and z0 + pad < z < z1 - pad and (not rim or math.hypot(x - cx, z - cz) > r_hole + 0.004)

    if craze:
        r_in, r_out = craze
        if not rim:
            pts.append(Vector((cx, cz)))
        for k in range(n_craze):
            r = max(r_hole + 0.004, r_in * 0.15) + (r_out - max(r_hole + 0.004, r_in * 0.15)) * rnd.random() ** 1.15
            a = rnd.uniform(0, 2 * math.pi)
            x, z = cx + r * math.cos(a), cz + r * math.sin(a)
            if ok(x, z):
                pts.append(Vector((x, z)))
        for r, n in ((r_out, 28), (r_out + 0.09, 18)):
            for k in range(n):
                a = 2 * math.pi * (k + rnd.uniform(-0.3, 0.3)) / n
                x, z = cx + r * math.cos(a), cz + r * math.sin(a)
                if ok(x, z, 0.01):
                    pts.append(Vector((x, z)))
    if frost:
        for k in range(len(rim)):
            a = math.atan2(rim[k][1] - cz, rim[k][0] - cx)
            pts.append(Vector((cx + frost * math.cos(a), cz + frost * math.sin(a))))
    ov, _, faces, _, _, _ = delaunay_2d_cdt(pts, cons, [], 0, 1e-7)
    tris = []
    for f in faces:
        f = list(f)
        c = (ov[f[0]] + ov[f[1]] + ov[f[2]]) / 3
        if not (x0 < c.x < x1 and z0 < c.y < z1):
            continue
        if rim and _inside((c.x, c.y), rim):
            continue
        a, b, c3 = f
        if (ov[b] - ov[a]).cross(ov[c3] - ov[a]) < 0:
            b, c3 = c3, b
        tris.append((a, b, c3))

    def dy(v):
        if not craze or dish <= 0:
            return 0.0
        r = math.hypot(v.x - cx, v.y - cz)
        return dish * (1.0 - _smooth((r - craze[0]) / max(1e-6, craze[1] - craze[0])))

    used = sorted({i for t in tris for i in t})
    vs = {i: p._vert((ov[i].x, s["gl0"] + dy(ov[i]), ov[i].y), True) for i in used}
    vi = {i: p._vert((ov[i].x, s["gl1"] + dy(ov[i]), ov[i].y), True) for i in used}
    sg = p.slot(slot)
    n_craze_tris = 0
    for a, b, c3 in tris:
        cen = (ov[a] + ov[b] + ov[c3]) / 3
        r = math.hypot(cen.x - cx, cen.y - cz)
        crazed = False
        if craze:
            r_in, r_out = craze
            pr = 1.0 - (r - r_in - 0.03) / max(1e-6, r_out - r_in - 0.03)
            crazed = rnd.random() < max(0.0, min(1.0, pr)) ** 1.3
        if frost and r < frost:
            crazed = True
        ms = p.slot(GC) if crazed else sg
        n_craze_tris += 2 if crazed else 0
        p.bm.faces.new((vs[a], vs[b], vs[c3])).material_index = ms      # street face (-y)
        p.bm.faces.new((vi[c3], vi[b], vi[a])).material_index = ms      # inside face (+y)
    directed = {(a, b) for t in tris for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
    for a, b in directed:
        if (b, a) in directed:
            continue
        pa, pb = ov[a], ov[b]
        on_outline = all(abs(q.x - x0) < 1e-6 or abs(q.x - x1) < 1e-6 or abs(q.y - z0) < 1e-6 or abs(q.y - z1) < 1e-6
                         for q in (pa, pb))
        p.bm.faces.new((vs[b], vs[a], vi[a], vi[b])).material_index = sg if on_outline else p.slot(rim_slot)
    p.parts += 1
    return n_craze_tris, 2 * len(tris)


def interlayer(p, rim, centre, seed, y0=-0.0062, y1=-0.0048, slot=PM, dy=0.0):
    """The torn PVB interlayer of a smashed laminated pane: a ragged film from 1 mm inside the glass to 3 to 12 mm
    into the hole, at the pane's middle (one closed ring)."""
    rnd = random.Random(seed)
    cx, cz = centre
    outer, inner = [], []
    for x, z in rim:
        d = Vector((x - cx, 0, z - cz))
        L = d.length
        d.normalize()
        outer.append((x + d.x * 0.001, z + d.z * 0.001))
        k = min(rnd.uniform(0.003, 0.012), 0.6 * L)
        inner.append((x - d.x * k, z - d.z * k))
    n = len(rim)
    y0, y1 = y0 + dy, y1 + dy
    vo0 = [p._vert((x, y0, z), False) for x, z in outer]
    vo1 = [p._vert((x, y1, z), False) for x, z in outer]
    vi0 = [p._vert((x, y0, z), False) for x, z in inner]
    vi1 = [p._vert((x, y1, z), False) for x, z in inner]
    sl = p.slot(slot)
    for i in range(n):
        j = (i + 1) % n
        for q in ((vi0[i], vi0[j], vo0[j], vo0[i]), (vo1[i], vo1[j], vi1[j], vi1[i]), (vo0[i], vo0[j], vo1[j], vo1[i]),
                  (vi1[i], vi1[j], vi0[j], vi0[i])):
            p.bm.faces.new(q).material_index = sl
    p.parts += 1


def jagged_rim(centre, r, n, seed, spread=0.35):
    rnd = random.Random(seed)
    cx, cz = centre
    angs = [2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / n for i in range(n)]
    angs = [a % (2 * math.pi) for a in angs]
    for d in (0.25, 0.75, 1.25, 1.75):
        angs = [a for a in angs if abs(a - d * math.pi) > 0.08]
    angs = sorted(angs + [d * math.pi for d in (0.25, 0.75, 1.25, 1.75)])
    out = []
    for a in angs:
        rr = r * (1.0 - spread / 2 + spread * rnd.random())
        out.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    return out


def circle_rim(centre, r, n=48):
    """n a multiple of 4; the first point at 45 degrees, so the diagonals are rim points."""
    ph = math.pi / 4
    return [(centre[0] + r * math.cos(ph + 2 * math.pi * i / n), centre[1] + r * math.sin(ph + 2 * math.pi * i / n))
            for i in range(n)]


def fracture(p, centre, bounds, seed, radials=14, rings=(0.04, 0.09, 0.16), reach=(0.25, 0.9), r0=0.0, faces=("out",),
             width=0.0008, s=SYS, slot=GC, steps=9):
    """Crazing of a laminated pane round an impact point: radial cracks that wander and branch, spider-web rings
    between neighbouring radials. Strips 0.8 mm wide, 0.25 mm thick, straddling the pane face (no coplanar face).
    Returns the segment count."""
    rnd = random.Random(seed)
    cx, cz = centre
    x0, x1, z0, z1 = bounds
    angs = sorted(2 * math.pi * (i + rnd.uniform(-0.35, 0.35)) / radials for i in range(radials))
    polylines = []
    radial_pts = []
    for a in angs:
        L = rnd.uniform(*reach)
        pts = []
        ang = a
        for k in range(steps + 1):
            r = r0 + (L - r0) * (k / steps) ** 1.15
            ang += rnd.uniform(-0.09, 0.09)
            x, z = cx + r * math.cos(ang), cz + r * math.sin(ang)
            x = min(max(x, x0 + 0.002), x1 - 0.002)
            z = min(max(z, z0 + 0.002), z1 - 0.002)
            pts.append((x, z))
        polylines.append(pts)
        radial_pts.append((a, L))
        if rnd.random() < 0.45:           # a branch from the middle third
            k0 = rnd.randint(3, 5)
            bx_, bz_ = pts[k0]
            ba = a + rnd.choice((-1, 1)) * rnd.uniform(0.3, 0.6)
            bl = rnd.uniform(0.08, 0.25)
            br = [(bx_, bz_)]
            for k in range(1, 5):
                br.append((min(max(bx_ + bl * k / 4 * math.cos(ba), x0 + 0.002), x1 - 0.002),
                           min(max(bz_ + bl * k / 4 * math.sin(ba), z0 + 0.002), z1 - 0.002)))
            polylines.append(br)
    for rr in rings:
        ring = []
        for (a, L) in radial_pts:
            if L > rr:
                rj = rr * rnd.uniform(0.85, 1.15)
                ring.append((min(max(cx + rj * math.cos(a), x0 + 0.002), x1 - 0.002),
                             min(max(cz + rj * math.sin(a), z0 + 0.002), z1 - 0.002)))
            else:
                if len(ring) > 1:
                    polylines.append(ring)
                ring = []
        if len(ring) > 1:
            if len(ring) == len(radial_pts):
                ring.append(ring[0])
            polylines.append(ring)
    n = 0
    t = 0.00025
    for face in faces:
        yc = s["gl0"] if face == "out" else s["gl1"]
        up = (0, 1, 0)
        for pl in polylines:
            for (ax, az), (bx_, bz_) in zip(pl, pl[1:]):
                if math.hypot(bx_ - ax, bz_ - az) < 0.002:
                    continue
                p.bar((ax, yc, az), (bx_, yc, bz_), width, t, slot, up=up, core=False)
                n += 1
    return n


def plate_at(p, outline, w0, w1, slot, origin, u, v, chamfer=0.0, core=True):
    """S.plate in a frame at origin with plate axes u, v (w = u x v)."""
    u = Vector(u).normalized()
    v = Vector(v).normalized()
    w = u.cross(v)
    m = Matrix(((u.x, v.x, w.x, origin[0]), (u.y, v.y, w.y, origin[1]), (u.z, v.z, w.z, origin[2]), (0, 0, 0, 1)))
    return S.plate(p, outline, w0, w1, slot, chamfer=chamfer, at=m, core=core)


def text_at(p, body, size, slot, origin, u, v, depth=0.0006, align="CENTER", width=None):
    u = Vector(u).normalized()
    v = Vector(v).normalized()
    w = u.cross(v)
    m = Matrix(((u.x, v.x, w.x, origin[0]), (u.y, v.y, w.y, origin[1]), (u.z, v.z, w.z, origin[2]), (0, 0, 0, 1)))
    return S.text(p, body, size, slot, depth=depth, at=m, align=align, width=width, core=False)


def pipe(p, path, r, slot, segs=24, caps=(True, True), core=False):
    """A round tube along a polyline with mitred joints: each ring lies in the plane that bisects its corner (no
    pinch at a bend), the section carried along by parallel transport (no twist). Round 2: handrail returns and the
    roof ladder's goose-neck."""
    P = [Vector(q) for q in path]
    n = len(P)
    d = [(P[i + 1] - P[i]).normalized() for i in range(n - 1)]
    helper = Vector((0, 0, 1)) if abs(d[0].z) < 0.9 else Vector((1, 0, 0))
    x = helper.cross(d[0]).normalized()
    frames = [x]
    for i in range(1, n - 1):
        q = d[i - 1].rotation_difference(d[i])
        frames.append((q @ frames[-1]).normalized())
    rings = []
    for i in range(n):
        seg = min(i, n - 2)
        din = d[max(i - 1, 0)]
        xi = frames[max(i - 1, 0)] if i > 0 else frames[0]
        yi = din.cross(xi).normalized()
        if 0 < i < n - 1:
            m = (d[i - 1] + d[i]).normalized()
        else:
            m = din
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            q = P[i] + (xi * math.cos(a) + yi * math.sin(a)) * r
            t = (q - P[i]).dot(m) / din.dot(m)
            ring.append(p._vert(tuple(q - din * t), core))
        rings.append(ring)
    sl = p.slot(slot)
    for i in range(n - 1):
        for k in range(segs):
            j = (k + 1) % segs
            p.bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k])).material_index = sl
    if caps[0]:
        p.bm.faces.new(list(reversed(rings[0]))).material_index = sl
    if caps[1]:
        p.bm.faces.new(rings[-1]).material_index = sl
    p.parts += 1
