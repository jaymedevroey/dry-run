"""Shared builders for Batch26_L1_FarBankSouth: walls with arched openings, window and door inserts, roof slabs,
chimneys, gutters, foliage masses and branching trees.

Everything builds into a drylib geo.Model in Blender axes (x east, y north, z up), metres, in the model's current
frame (model.push / pop). Walls are cut into closed plates around their openings, so every opening has a real reveal.
"""

import math
import random

import bmesh
from mathutils import Matrix, Vector, noise

from drylib import shapes as S

RING = 0.12


def wall_frame(origin, normal):
    n = Vector((normal[0], normal[1], 0.0)).normalized()
    up = Vector((0.0, 0.0, 1.0))
    return S.frame(origin, up.cross(n), up)


def area(poly):
    a = 0.0
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        a += p[0] * q[1] - q[0] * p[1]
    return a / 2


def clip(poly, lines):
    for a, b in lines:
        out = []
        n = len(poly)
        for i in range(n):
            p, q = poly[i], poly[(i + 1) % n]
            fp, fq = a * p[0] + b - p[1], a * q[0] + b - q[1]
            if fp >= -1e-9:
                out.append(p)
            if (fp >= -1e-9) != (fq >= -1e-9):
                t = fp / (fp - fq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        poly = out
        if len(poly) < 3:
            return []
    clean = []
    for p in poly:
        if not clean or abs(p[0] - clean[-1][0]) > 1e-4 or abs(p[1] - clean[-1][1]) > 1e-4:
            clean.append(p)
    while len(clean) > 1 and abs(clean[0][0] - clean[-1][0]) < 1e-4 and abs(clean[0][1] - clean[-1][1]) < 1e-4:
        clean.pop()
    if len(clean) < 3 or area(clean) < 1e-4:
        return []
    return clean


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def arc(u0, u1, vs, vc, n=8):
    if vc - vs < 1e-3:
        return [(u1, vs), (u0, vs)]
    s, h = (u1 - u0) / 2, vc - vs
    r = (s * s + h * h) / (2 * h)
    uc, cv = (u0 + u1) / 2, vc - r
    t0 = math.atan2(vs - cv, s)
    return [(uc + r * math.cos(t0 + (math.pi - 2 * t0) * i / n), cv + r * math.sin(t0 + (math.pi - 2 * t0) * i / n))
            for i in range(n + 1)]


def outline(o, inset=0.0, n=8):
    u0, u1 = o["u0"] + inset, o["u1"] - inset
    sill, spring, crown = o["sill"] + inset, o["spring"], o["crown"] - inset
    spring = max(spring, sill + 0.05)
    crown = max(crown, spring)
    return [(u0, sill), (u1, sill)] + arc(u0, u1, spring, crown, n)


def arc_v(o, u, inset=0.0):
    u0, u1 = o["u0"] + inset, o["u1"] - inset
    vs, vc = o["spring"], o["crown"] - inset
    if vc - vs < 1e-3:
        return vs
    s, h = (u1 - u0) / 2, vc - vs
    r = (s * s + h * h) / (2 * h)
    uc, cv = (u0 + u1) / 2, vc - r
    return cv + math.sqrt(max(r * r - (u - uc) ** 2, 0.0))


def op(u0, u1, sill, spring, crown, kind="window", lit=False, **kw):
    d = dict(u0=u0, u1=u1, sill=sill, spring=spring, crown=crown, kind=kind, lit=lit)
    d.update(kw)
    return d

def wall(m, origin, normal, width, base, top, rows, t, slot, lines=(), seg=8):
    """Wall face from u = 0 to width (u = up x normal), v from base; rows are bands of openings (op()).
    top: flat top; lines: half-planes v <= a*u + b (gables). Returns the wall frame for the inserts."""
    frame = wall_frame(origin, normal)
    m.push(frame)
    lim = list(lines) + [(0.0, top)]

    def piece(poly):
        poly = clip(poly, lim)
        if poly:
            S.plate(m, poly, -t, 0.0, slot)

    v = base
    for row in rows:
        lo = min(o["sill"] for o in row)
        hi = max(o["crown"] for o in row) + RING
        if lo > v + 1e-4:
            piece(rect(0.0, width, v, lo))
        u = 0.0
        for o in sorted(row, key=lambda o: o["u0"]):
            if o["u0"] > u + 1e-4:
                piece(rect(u, o["u0"], lo, hi))
            if o["sill"] > lo + 1e-4:
                piece(rect(o["u0"], o["u1"], lo, o["sill"]))
            a = list(reversed(arc(o["u0"], o["u1"], o["spring"], o["crown"], seg)))
            piece(a + [(o["u1"], hi), (o["u0"], hi)])
            u = o["u1"]
        if width > u + 1e-4:
            piece(rect(u, width, lo, hi))
        v = hi
    peak = top
    for a, b in lines:
        peak = max(peak, b, a * width + b)
    if peak > v + 1e-4:
        piece(rect(0.0, width, v, peak + 0.01))
    m.pop()
    return frame


def window(m, frame, o, rec, frame_slot, glass_slot, sill_slot=None, cols=2, rows=2, fw=0.06, bar=0.025):
    m.push(frame)
    z1 = -rec
    z0 = z1 - 0.07
    u0, u1, sill = o["u0"], o["u1"], o["sill"]
    m.box((u0, sill, z0), (u1, sill + fw, z1), frame_slot)
    m.box((u0, sill + fw, z0), (u0 + fw, o["spring"], z1), frame_slot)
    m.box((u1 - fw, sill + fw, z0), (u1, o["spring"], z1), frame_slot)
    pts = arc(u0 + fw / 2, u1 - fw / 2, o["spring"], o["crown"] - fw / 2, 6)
    for p, q in zip(pts[:-1], pts[1:]):
        if (Vector(q) - Vector(p)).length > 1e-3:
            m.bar((q[0], q[1], (z0 + z1) / 2), (p[0], p[1], (z0 + z1) / 2), fw, z1 - z0, frame_slot, up=(0, 0, 1))
    S.plate(m, outline(o, fw * 0.6, 8), z0 + 0.015, z0 + 0.035, glass_slot)
    zb0, zb1 = z0 + 0.035, z0 + 0.06
    for i in range(1, cols):
        u = u0 + (u1 - u0) * i / cols
        top = arc_v(o, u, fw)
        m.box((u - bar / 2, sill + fw, zb0), (u + bar / 2, top, zb1), frame_slot)
    for j in range(1, rows):
        v = sill + (o["spring"] - sill) * j / rows
        m.box((u0 + fw, v - bar / 2, zb0), (u1 - fw, v + bar / 2, zb1), frame_slot)
    if sill_slot:
        m.box((u0 - 0.06, sill - 0.08, -0.12), (u1 + 0.06, sill, 0.05), sill_slot)
    m.pop()


def door(m, frame, o, rec, leaf_slot, iron_slot=None, leaves=2, ledges=3):
    m.push(frame)
    z1 = -rec
    z0 = z1 - 0.08
    S.plate(m, outline(o, 0.0, 8), z0, z1, leaf_slot)
    u0, u1, sill = o["u0"], o["u1"], o["sill"]
    h = o["spring"] - sill
    for j in range(ledges):
        v = sill + 0.25 + (h - 0.4) * j / max(ledges - 1, 1)
        m.box((u0 + 0.05, v - 0.06, z1), (u1 - 0.05, v + 0.06, z1 + 0.025), leaf_slot)
        if iron_slot:
            for k in range(leaves):
                ua = u0 + (u1 - u0) * k / leaves
                ub = u0 + (u1 - u0) * (k + 1) / leaves
                if k == 0:
                    m.box((ua + 0.02, v - 0.025, z1 + 0.025), (ua + (ub - ua) * 0.6, v + 0.025, z1 + 0.035), iron_slot)
                else:
                    m.box((ub - (ub - ua) * 0.6, v - 0.025, z1 + 0.025), (ub - 0.02, v + 0.025, z1 + 0.035), iron_slot)
    if leaves == 2:
        uc = (u0 + u1) / 2
        m.box((uc - 0.04, sill + 0.02, z1), (uc + 0.04, arc_v(o, uc) - 0.03, z1 + 0.03), leaf_slot)
    m.pop()


def slab(m, pts, t, slot):
    """Roof slab: planar polygon pts (world, in order round) extruded t along its upward normal."""
    p0 = Vector(pts[0])
    x = (Vector(pts[1]) - p0).normalized()
    y = None
    for p in pts[2:]:
        d = Vector(p) - p0
        d = d - x * d.dot(x)
        if d.length > 1e-4:
            y = d.normalized()
            break
    if x.cross(y).z < 0:
        y = -y
    f = S.frame(p0, x, y)
    inv = f.inverted()
    loc = [tuple((inv @ Vector(p)).to_2d()) for p in pts]
    if area(loc) < 0:
        loc = list(reversed(loc))
    S.plate(m, loc, 0.0, t, slot, at=f)
    return f


def rooflight(m, f, p, w, h, t, frame_slot, glass_slot):
    """Low rooflight on the slab frame f, centred over the world point p (only its plan position counts)."""
    q = f.inverted() @ Vector(p)
    s, d = q.x, q.y - h / 2
    m.push(f)
    m.box((s - w / 2, d, t - 0.02), (s + w / 2, d + h, t + 0.07), frame_slot)
    m.box((s - w / 2 + 0.05, d + 0.05, t + 0.07), (s + w / 2 - 0.05, d + h - 0.05, t + 0.085), glass_slot)
    m.pop()

def chimney(m, cx, cy, sx, sy, z0, top, brick, cap, pot_slot, pots=0, pot_h=0.6):
    m.box((cx - sx / 2, cy - sy / 2, z0), (cx + sx / 2, cy + sy / 2, top - 0.22), brick)
    m.box((cx - sx / 2 - 0.06, cy - sy / 2 - 0.06, top - 0.22), (cx + sx / 2 + 0.06, cy + sy / 2 + 0.06, top - 0.1), brick)
    m.box((cx - sx / 2 + 0.02, cy - sy / 2 + 0.02, top - 0.1), (cx + sx / 2 - 0.02, cy + sy / 2 - 0.02, top), cap)
    if pots:
        long_x = sx >= sy
        span = (sx if long_x else sy) - 0.34
        for i in range(pots):
            k = (i + 0.5) / pots - 0.5 if pots > 1 else 0.0
            px = cx + (k * span if long_x else 0.0)
            py = cy + (0.0 if long_x else k * span)
            hh = pot_h * (1.0 if i % 2 == 0 else 0.82)
            prof = [(0.0, 0.0), (0.15, 0.0), (0.13, hh * 0.15), (0.105, hh * 0.8), (0.125, hh * 0.86),
                    (0.125, hh), (0.0, hh)]
            S.lathe(m, prof, pot_slot, segs=10, at=Matrix.Translation((px, py, top)))


def gutter(m, p0, p1, slot, r=0.065):
    m.cyl(p0, p1, r, slot, segs=6)


def blob(m, c, rad, slot, sub=2, amp=0.35, freq=0.9, seed=0.0):
    """Lumpy foliage mass: an icosphere scaled to rad (rx, ry, rz) and displaced by noise."""
    mat = m.stack[-1] @ Matrix.Translation(c)
    res = bmesh.ops.create_icosphere(m.bm, subdivisions=sub, radius=1.0, matrix=Matrix.Identity(4), calc_uvs=False)
    vs = res["verts"]
    off = Vector((seed * 17.3, seed * 5.1, seed * 9.7))
    for v in vs:
        d = v.co.copy()
        k = 1.0 + amp * noise.noise(d * freq * 2.2 + off) + amp * 0.5 * noise.noise(d * freq * 5.0 + off * 2.0)
        v.co = mat @ Vector((d.x * rad[0] * k, d.y * rad[1] * k, d.z * rad[2] * k))
    faces = {f for v in vs for f in v.link_faces}
    idx = m.slot(slot)
    for f in faces:
        f.material_index = idx
    m.parts += 1


def limb(m, p, q, r0, r1, slot, segs=6):
    p, q = Vector(p), Vector(q)
    length = (q - p).length
    S.lathe(m, [(0.0, -r0 * 0.3), (r0, 0.0), (r1, length), (0.0, length + r1 * 0.3)], slot, segs=segs,
            at=S.axis_frame(p, q))


def tree(m, base, height, slot, rng, depth=5, trunk_frac=0.35, r0=0.25, kids=(2, 3), lean=(0.0, 0.0),
         min_r=0.012, first=0.42, flat=1.0, squash=(1.0, 1.0)):
    """Branching tree of tapered limbs from base; returns the tip points (for foliage)."""
    tips = []
    base = Vector(base)
    up = Vector((lean[0], lean[1], 1.0)).normalized()
    trunk_len = height * trunk_frac
    top = base + up * trunk_len
    limb(m, base, top, r0, r0 * 0.8, slot, segs=8)
    crown = height - trunk_len

    def grow(p, d, length, r, level):
        q = p + d * length
        r1 = max(r * 0.66, min_r)
        limb(m, p, q, r, r1, slot, segs=6 if r > 0.06 else 4)
        if level >= depth:
            tips.append(q)
            return
        n = rng.randint(*kids)
        for i in range(n):
            ang = math.radians(rng.uniform(22, 46))
            rot = rng.uniform(0, 2 * math.pi) + i * 2 * math.pi / n
            side = d.orthogonal().normalized()
            side.rotate(Matrix.Rotation(rot, 3, d))
            nd = (d * math.cos(ang) + side * math.sin(ang))
            nd = Vector((nd.x * squash[0], nd.y * squash[1], max(nd.z, 0.18)))
            nd.normalize()
            grow(q, nd, length * rng.uniform(0.64, 0.8), r1, level + 1)

    n0 = rng.randint(3, 4)
    for i in range(n0):
        rot = i * 2 * math.pi / n0 + rng.uniform(-0.3, 0.3)
        ang = math.radians(rng.uniform(26, 40) * flat)
        d = Vector((math.cos(rot) * math.sin(ang) * squash[0], math.sin(rot) * math.sin(ang) * squash[1],
                    math.cos(ang)))
        d = (d + up * 0.3).normalized()
        grow(top, d, crown * first, r0 * 0.7, 1)
    return tips

def crown(m, tips, rng, slots, r=(0.7, 1.1), keep=1.0, sub=2, lift=0.0, squash=0.8):
    """Foliage clumps at branch tips: one lumpy mass per kept tip (slots chosen at random by weight)."""
    n = 0
    for i, p in enumerate(tips):
        if rng.random() > keep:
            continue
        rr = rng.uniform(*r)
        s = slots[0] if len(slots) == 1 or rng.random() < 0.8 else slots[1]
        blob(m, (p.x, p.y, p.z + lift), (rr, rr, rr * squash), s, sub=sub, amp=0.45, freq=1.3, seed=i * 0.37 + 2.0)
        n += 1
    return n


def shrub(m, c, size, rng, slots, n=5, sub=2):
    """A shrub as a cluster of small lumpy masses inside an ellipsoid of half-sizes size about c (base at c.z)."""
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.0, 0.6)
        h = rng.uniform(0.35, 0.95)
        p = (c[0] + math.cos(a) * d * size[0], c[1] + math.sin(a) * d * size[1], c[2] + h * size[2] * 1.6)
        rr = rng.uniform(0.45, 0.7) * min(size[0], size[1]) * 1.1
        blob(m, p, (rr, rr, rr * 0.9), slots[i % len(slots)], sub=sub, amp=0.4, freq=1.6, seed=rng.random() * 50)

def arch_ring(m, frame, o, slot, w=0.115, proud=0.015, n=10):
    """Brick arch ring round an arched head, a little proud of the face (reads as the soldier course)."""
    vs, vc = o["spring"], o["crown"]
    if vc - vs < 0.06:
        return
    u0, u1 = o["u0"], o["u1"]
    s, h = (u1 - u0) / 2, vc - vs
    r = (s * s + h * h) / (2 * h)
    uc, cv = (u0 + u1) / 2, vc - r
    inner = arc(u0, u1, vs, vc, n)
    outer = [(uc + (p[0] - uc) * (r + w) / r, cv + (p[1] - cv) * (r + w) / r) for p in reversed(inner)]
    poly = inner + outer
    if area(poly) < 0:
        poly = list(reversed(poly))
    S.plate(m, poly, 0.0, proud, slot, at=frame)