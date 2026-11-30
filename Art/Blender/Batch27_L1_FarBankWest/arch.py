"""Batch27 geometry helpers: facades with arched openings and reveals, roof planes, swept profiles, tapered tubes and
foliage masses, on top of drylib.geo.Model (one bmesh per model, Blender axes: x east, y north, z up, metres).

Facade frame: local x runs along the wall (to the right seen from outside), local y goes into the wall (0 on the face,
negative is proud of it), local z is the world height. Openings are cut as holes in the wall face (scanfill), lined
with reveals to the frame depth and closed by a pane or a door leaf.
"""

import math
import random

import bmesh
from mathutils import Matrix, Vector, noise

BRICK = "Brick_RedBrown"
STONE = "Stone_Dressed"
SLATE = "Slate_Roof"
RIDGE = "Clay_Ridge"
POT = "Clay_Pot"
LEAD = "Lead_Sheet"
TIMBER = "Timber_Painted_Dark"
GLASS = "Glass_Window"
IRON = "Cast_Iron_Black"
QUAY = "Stone_Quay"
AUTUMN = "Foliage_Autumn"
GREEN = "Foliage_Green"
BARK = "Bark"
WATER = "Water_Canal"
E_WIN = "Emit_Window_Warm"
E_LAMP = "Emit_Lamp_Warm"
BOAT_G = "Paint_Boat_Green"
BOAT_M = "Paint_Boat_Maroon"
CANVAS = "Canvas_Cover"
GRAVEL = "Gravel_Towpath"
GRASS = "Grass_Bank"


def frame(o, x, y, z):
    return Matrix(((x[0], y[0], z[0], o[0]), (x[1], y[1], z[1], o[1]), (x[2], y[2], z[2], o[2]), (0, 0, 0, 1)))


def facade_frame(origin, n):
    nx, ny = n
    return frame((origin[0], origin[1], 0.0), (-ny, nx, 0.0), (-nx, -ny, 0.0), (0.0, 0.0, 1.0))


def face(m, pts, slot, want=None):
    """A face on local points; flipped so its normal agrees with `want` (a local direction)."""
    vs = [m._vert(p, True) for p in pts]
    f = m.bm.faces.new(vs)
    f.material_index = m.slot(slot)
    if want is not None:
        f.normal_update()
        w = (m.stack[-1].to_3x3() @ Vector(want))
        if f.normal.dot(w) < 0:
            f.normal_flip()
    return f


def fill(m, loops, slot, want):
    """Planar region on local points: loops[0] the outline, the rest holes (scanfill)."""
    bm = m.bm
    edges = []
    for loop in loops:
        vs = [m._vert(p, True) for p in loop]
        for i in range(len(vs)):
            edges.append(bm.edges.new((vs[i], vs[(i + 1) % len(vs)])))
    w = (m.stack[-1].to_3x3() @ Vector(want)).normalized()
    res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges, normal=w)
    idx = m.slot(slot)
    n = 0
    for g in res["geom"]:
        if isinstance(g, bmesh.types.BMFace):
            g.material_index = idx
            g.normal_update()
            if g.normal.dot(w) < 0:
                g.normal_flip()
            n += 1
    return n


def prism(m, pts, z0, z1, slot, top_slot=None, skip_bottom=False):
    """Vertical prism on a plan polygon (local x, y)."""
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if a < 0:
        pts = list(reversed(pts))
    b = [m._vert((p[0], p[1], z0), True) for p in pts]
    t = [m._vert((p[0], p[1], z1), True) for p in pts]
    s = m.slot(slot)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        m.bm.faces.new((b[i], b[j], t[j], t[i])).material_index = s
    m.bm.faces.new(t).material_index = m.slot(top_slot or slot)
    if not skip_bottom:
        m.bm.faces.new(list(reversed(b))).material_index = s
    m.parts += 1


def taper(m, p0, p1, r0, r1, slot, segs=8, caps=(True, True)):
    p0, p1 = Vector(p0), Vector(p1)
    a = (p1 - p0).normalized()
    helper = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    u = helper.cross(a).normalized()
    v = a.cross(u)
    r0s, r1s = [], []
    for i in range(segs):
        t = 2 * math.pi * i / segs
        d = u * math.cos(t) + v * math.sin(t)
        r0s.append(m._vert(p0 + d * r0, True))
        r1s.append(m._vert(p1 + d * r1, True))
    s = m.slot(slot)
    for i in range(segs):
        j = (i + 1) % segs
        m.bm.faces.new((r0s[i], r0s[j], r1s[j], r1s[i])).material_index = s
    if caps[1]:
        m.bm.faces.new(r1s).material_index = s
    if caps[0]:
        m.bm.faces.new(list(reversed(r0s))).material_index = s
    m.parts += 1


def blob(m, centre, radius, slot, seed, squash=0.75, sub=2, rough=0.35, flat=0.55):
    """A foliage mass: an icosphere pushed about by noise, flattened underneath."""
    c = Vector(centre)
    mat = m.stack[-1] @ Matrix.Translation(c)
    res = bmesh.ops.create_icosphere(m.bm, subdivisions=sub, radius=radius, matrix=mat, calc_uvs=False)
    vs = res["verts"]
    wc = mat.to_translation()
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    for v in vs:
        d = v.co - wc
        k = 1.0 + rough * noise.noise(d / radius * 1.3 + off)
        d *= k
        d.z *= squash if d.z > 0 else squash * flat
        v.co = wc + d
        for i in range(3):
            m.core_min[i] = min(m.core_min[i], v.co[i])
            m.core_max[i] = max(m.core_max[i], v.co[i])
    s = m.slot(slot)
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = s
    m.parts += 1

# ---------------------------------------------------------------- openings

def arch_pts(u0, u1, v1, rise, segs=6):
    """Segmental arch from (u1, v1) over to (u0, v1); returns points and (uc, vc, R, a0)."""
    w = (u1 - u0) / 2
    uc = (u0 + u1) / 2
    if rise <= 1e-4:
        return [(u1, v1), (u0, v1)], None
    R = (w * w + rise * rise) / (2 * rise)
    vc = v1 + rise - R
    a0 = math.atan2(v1 - vc, w)
    pts = []
    for k in range(segs + 1):
        a = a0 + (math.pi - 2 * a0) * k / segs
        pts.append((uc + R * math.cos(a), vc + R * math.sin(a)))
    return pts, (uc, vc, R, a0)


def opening_loop(o, segs=6):
    u0, u1 = o["u"] - o["w"] / 2, o["u"] + o["w"] / 2
    arc, _ = arch_pts(u0, u1, o["v1"], o.get("rise", 0.0), segs)
    return [(u0, o["v0"]), (u1, o["v0"])] + arc


def reveal(m, loop, y0, y1, slot):
    cu = sum(p[0] for p in loop) / len(loop)
    cv = sum(p[1] for p in loop) / len(loop)
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        mu, mv = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        face(m, [(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], slot,
             (cu - mu, 0.0, cv - mv))


def arc_band(m, uc, vc, r_in, r_out, a_from, a_to, segs, y, slot):
    """An arch ring proud of the face by -y (y < 0): front, outer, inner and end faces."""
    inner = [(uc + r_in * math.cos(a_from + (a_to - a_from) * k / segs), vc + r_in * math.sin(a_from + (a_to - a_from) * k / segs)) for k in range(segs + 1)]
    outer = [(uc + r_out * math.cos(a_from + (a_to - a_from) * k / segs), vc + r_out * math.sin(a_from + (a_to - a_from) * k / segs)) for k in range(segs + 1)]
    for k in range(segs):
        i0, i1, o0, o1 = inner[k], inner[k + 1], outer[k], outer[k + 1]
        face(m, [(i0[0], y, i0[1]), (i1[0], y, i1[1]), (o1[0], y, o1[1]), (o0[0], y, o0[1])], slot, (0, -1, 0))
        mu, mv = (o0[0] + o1[0]) / 2 - uc, (o0[1] + o1[1]) / 2 - vc
        face(m, [(o0[0], y, o0[1]), (o1[0], y, o1[1]), (o1[0], 0, o1[1]), (o0[0], 0, o0[1])], slot, (mu, 0, mv))
        face(m, [(i0[0], y, i0[1]), (i1[0], y, i1[1]), (i1[0], 0, i1[1]), (i0[0], 0, i0[1])], slot, (-mu, 0, -mv))
    for a, b in ((inner[0], outer[0]), (inner[-1], outer[-1])):
        face(m, [(a[0], y, a[1]), (b[0], y, b[1]), (b[0], 0, b[1]), (a[0], 0, a[1])], slot, (0, 0, -1))


def ring(m, o, proud=0.05, width=0.25, slot=BRICK, segs=6):
    u0, u1 = o["u"] - o["w"] / 2, o["u"] + o["w"] / 2
    pts, g = arch_pts(u0, u1, o["v1"], o.get("rise", 0.0), segs)
    if g is None:
        return
    uc, vc, R, a0 = g
    arc_band(m, uc, vc, R, R + width, a0, math.pi - a0, segs, -proud, slot)


def window(m, o, loop, depth, lit):
    u0, u1, v0, v1 = o["u"] - o["w"] / 2, o["u"] + o["w"] / 2, o["v0"], o["v1"]
    face(m, [(p[0], depth, p[1]) for p in loop], E_WIN if lit else GLASS, (0, -1, 0))
    f = 0.075
    y0, y1 = depth - 0.07, depth
    m.box((u0, y0, v0), (u0 + f, y1, v1), TIMBER)
    m.box((u1 - f, y0, v0), (u1, y1, v1), TIMBER)
    m.box((u0 + f, y0, v0), (u1 - f, y1, v0 + 0.09), TIMBER)
    m.box((u0 + f, y0, v1 - 0.03), (u1 - f, y1, v1 + 0.04), TIMBER)
    g = 0.035
    for k in (1, 2):
        uu = u0 + (u1 - u0) * k / 3
        m.box((uu - g / 2, y0 + 0.02, v0 + 0.09), (uu + g / 2, y1, v1 - 0.03), TIMBER)
    for k in (1, 2, 3):
        vv = v0 + 0.09 + (v1 - 0.03 - v0 - 0.09) * k / 4
        m.box((u0 + f, y0 + 0.02, vv - g / 2), (u1 - f, y1, vv + g / 2), TIMBER)
    m.box((u0 - 0.07, -0.06, v0 - 0.1), (u1 + 0.07, depth - 0.07, v0), STONE)


def door(m, o, loop, depth):
    u0, u1, v0, v1 = o["u"] - o["w"] / 2, o["u"] + o["w"] / 2, o["v0"], o["v1"]
    face(m, [(p[0], depth, p[1]) for p in loop], TIMBER, (0, -1, 0))
    y0 = depth - 0.05
    top = v1 + o.get("rise", 0.0) * 0.85
    m.box((u0, y0, v0), (u0 + 0.09, depth, v1), TIMBER)
    m.box((u1 - 0.09, y0, v0), (u1, depth, v1), TIMBER)
    uc = o["u"]
    m.box((uc - 0.035, y0 + 0.01, v0), (uc + 0.035, depth, top), TIMBER)
    for vv in (v0 + 0.35, v1 - 0.35):
        m.box((u0 + 0.12, depth - 0.02, vv - 0.035), (uc - 0.1, depth, vv + 0.035), IRON)
        m.box((uc + 0.1, depth - 0.02, vv - 0.035), (u1 - 0.12, depth, vv + 0.035), IRON)
    m.box((u0 - 0.05, -0.05, v0), (u1 + 0.05, depth - 0.05, v0 + 0.06), STONE)


def facade(m, origin, n, outline, opens, depth=0.28):
    """outline: CCW (u, v) loop of the wall face; opens: dicts u, w, v0, v1, rise, kind (win, door), lit."""
    m.push(facade_frame(origin, n))
    loops = [[(p[0], 0.0, p[1]) for p in outline]]
    holes = []
    for o in opens:
        loop = opening_loop(o)
        holes.append(loop)
        loops.append([(p[0], 0.0, p[1]) for p in loop])
    fill(m, loops, BRICK, (0, -1, 0))
    for o, loop in zip(opens, holes):
        reveal(m, loop, 0.0, depth, BRICK)
        if o["kind"] == "win":
            window(m, o, loop, depth, o.get("lit", False))
        else:
            door(m, o, loop, depth)
        ring(m, o)
    m.pop()


def eaves_dressing(m, origin, n, L, ze, pipes, overhang=0.35):
    """Corbel course, gutter and downpipes of an eaves wall (local u from 0 to L)."""
    m.push(facade_frame(origin, n))
    m.box((0.0, -0.07, ze - 0.42), (L, 0.0, ze - 0.26), BRICK)
    m.box((-0.15, -overhang - 0.14, ze - 0.36), (L + 0.15, -overhang + 0.0, ze - 0.24), IRON)
    for u in pipes:
        m.cyl((u, -overhang - 0.07, ze - 0.36), (u, -0.12, ze - 0.62), 0.045, IRON, segs=6)
        m.cyl((u, -0.12, ze - 0.62), (u, -0.12, -1.5), 0.05, IRON, segs=6)
        for zz in (1.0, 4.0, 7.0):
            m.box((u - 0.07, -0.18, zz), (u + 0.07, 0.0, zz + 0.05), IRON)
    m.pop()

# ---------------------------------------------------------------- roofs

def slab(m, pts, thick, slot, side_slot=None):
    """A roof plane: top polygon (world xyz), the same shifted down by `thick`, side faces."""
    top = [m._vert(p, True) for p in pts]
    bot = [m._vert((p[0], p[1], p[2] - thick), True) for p in pts]
    s = m.slot(slot)
    ss = m.slot(side_slot or slot)
    ft = m.bm.faces.new(top)
    ft.material_index = s
    ft.normal_update()
    if ft.normal.z < 0:
        ft.normal_flip()
    fb = m.bm.faces.new(bot)
    fb.material_index = ss
    fb.normal_update()
    if fb.normal.z > 0:
        fb.normal_flip()
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        f = m.bm.faces.new((top[i], top[j], bot[j], bot[i]))
        f.material_index = ss
        f.normal_update()
        mid = (Vector(pts[i][:2]) + Vector(pts[j][:2])) / 2 - Vector((cx, cy))
        if f.normal.to_2d().dot(mid) < 0:
            f.normal_flip()
    m.parts += 1


def plane_frame(origin, along, up):
    a = Vector(along).normalized()
    d = Vector(up).normalized()
    n = a.cross(d)
    return frame(origin, a, d, n)


def rooflight(m, origin, along, up, s0, a0, w=0.75, h=0.95):
    m.push(plane_frame(origin, along, up))
    m.box((a0 - w / 2, s0, -0.02), (a0 + w / 2, s0 + h, 0.1), LEAD, faces={"+z": GLASS})
    m.pop()


def chimney(m, x, y, sx, sy, z0, top, pots):
    m.box((x - sx / 2, y - sy / 2, z0), (x + sx / 2, y + sy / 2, top - 0.15), BRICK)
    m.box((x - sx / 2 - 0.06, y - sy / 2 - 0.06, top - 0.15), (x + sx / 2 + 0.06, y + sy / 2 + 0.06, top), STONE)
    for i in range(pots):
        px = x - sx / 2 + sx * (i + 0.5) / pots
        m.cyl((px, y, top), (px, y, top + 0.55), 0.13, POT, segs=8)


# ---------------------------------------------------------------- swept profiles (bridge)

def sweep_x(m, xs, y0, y1, zb, zt, slot, caps=True, skip_bottom=False):
    """A rectangle (y0..y1 across) swept along x with bottom zb(x) and top zt(x)."""
    rings = []
    for x in xs:
        b0, t0 = zb(x), zt(x)
        rings.append([m._vert((x, y0, b0), True), m._vert((x, y1, b0), True),
                      m._vert((x, y1, t0), True), m._vert((x, y0, t0), True)])
    s = m.slot(slot)
    wants = [Vector((0, 0, -1)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((0, -1, 0))]
    for k in range(len(xs) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for e in range(4):
            if skip_bottom and e == 0:
                continue
            f = m.bm.faces.new((r0[e], r0[(e + 1) % 4], r1[(e + 1) % 4], r1[e]))
            f.material_index = s
            f.normal_update()
            if f.normal.dot(wants[e]) < 0:
                f.normal_flip()
    if caps:
        for r, w in ((rings[0], Vector((-1, 0, 0))), (rings[-1], Vector((1, 0, 0)))):
            f = m.bm.faces.new(r)
            f.material_index = s
            f.normal_update()
            if f.normal.dot(w) < 0:
                f.normal_flip()
    m.parts += 1


# ---------------------------------------------------------------- trees

def tree(m, seed, height=14.0, bare=0.3, low=False):
    """Trunk, main branches, sub-branches and foliage masses; base at the origin (0.3 m below the ground)."""
    rnd = random.Random(seed)
    segs_t, segs_b = (6, 4) if low else (8, 5)
    trunk_h = height * rnd.uniform(0.42, 0.5)
    lean = Vector((rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0))
    base = Vector((0, 0, -0.3))
    top = Vector((0, 0, trunk_h)) + lean
    r_base = 0.18 + height * 0.016
    taper(m, base, top, r_base, r_base * 0.62, BARK, segs_t, caps=(False, False))
    leader = top + Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), height * 0.3))
    taper(m, top, leader, r_base * 0.62, r_base * 0.25, BARK, segs_t, caps=(False, True))
    masses = []
    nb = 5 if low else 6
    az0 = rnd.uniform(0, 2 * math.pi)
    for i in range(nb):
        h = trunk_h * rnd.uniform(0.55, 1.0)
        start = Vector((0, 0, h)) + lean * (h / trunk_h)
        az = az0 + 2 * math.pi * i / nb + rnd.uniform(-0.3, 0.3)
        el = math.radians(rnd.uniform(30, 60))
        L = height * rnd.uniform(0.28, 0.4)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        end = start + d * L
        r0 = r_base * 0.42
        taper(m, start, end, r0, r0 * 0.3, BARK, segs_b, caps=(False, True))
        subs = 1 if low else 3
        for k in range(subs):
            t = rnd.uniform(0.45, 0.85)
            p = start + d * L * t
            az2 = az + rnd.uniform(-0.9, 0.9)
            el2 = el + math.radians(rnd.uniform(-10, 25))
            d2 = Vector((math.cos(az2) * math.cos(el2), math.sin(az2) * math.cos(el2), math.sin(el2)))
            e2 = p + d2 * L * rnd.uniform(0.35, 0.55)
            if not low:
                taper(m, p, e2, r0 * 0.35, r0 * 0.1, BARK, 4, caps=(False, True))
            if rnd.random() > bare:
                masses.append((e2, rnd.uniform(1.2, 1.9) * height / 14.0, False))
        if rnd.random() > bare * 0.6:
            masses.append((end, rnd.uniform(1.8, 2.6) * height / 14.0, True))
    masses.append((leader, rnd.uniform(1.8, 2.4) * height / 14.0, True))
    for j, (c, r, big) in enumerate(masses):
        slot = AUTUMN if rnd.random() > 0.25 else GREEN
        sub = 2 if (low or not big) else 3
        blob(m, c, r, slot, seed * 31 + j, squash=0.82, sub=sub, rough=0.22 if sub == 3 else 0.12)
    return masses