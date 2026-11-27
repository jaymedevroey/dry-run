"""Batch08b: carrying sewn and free parts on the simulated shell.

Surface: maps a point of the nominal sewn bag (the cloth's rest shape) onto the simulated shell through the triangle
it lies on (same barycentric weights on the deformed triangle) and gives the deformed surface normal there, so every
part defined on the pattern (zip, harness, tabs, piping, stitch rows) follows the folds the solver made.

rope: a small position-based solver (Verlet, distance and bending constraints, collision with the simulated shell and
the floor) for the free webbing: the shoulder strap between its D-rings and the two carry handles between their
roots. Deterministic (no random numbers); its settings are written to metrics.json.
"""

import math

from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree


def triangulate(faces):
    out, owner = [], []
    for k, f in enumerate(faces):
        for i in range(1, len(f) - 1):
            out.append((f[0], f[i], f[i + 1]))
            owner.append(k)
    return out, owner


class Surface:
    def __init__(self, rest, faces, deformed):
        self.rest = [Vector(v) for v in rest]
        self.defo = [Vector(v) for v in deformed]
        self.tris, self.owner = triangulate(faces)
        self.bvh_rest = BVHTree.FromPolygons(self.rest, self.tris)
        self.bvh_def = BVHTree.FromPolygons(self.defo, self.tris)
        vn = [Vector((0, 0, 0)) for _ in self.defo]
        for a, b, c in self.tris:
            n = (self.defo[b] - self.defo[a]).cross(self.defo[c] - self.defo[a])
            for v in (a, b, c):
                vn[v] += n
        self.vn = [n.normalized() if n.length > 1e-12 else Vector((0, 0, 1)) for n in vn]

    def weights(self, p):
        loc, _, idx, _ = self.bvh_rest.find_nearest(Vector(p))
        a, b, c = self.tris[idx]
        w = geometry.barycentric_transform(loc, self.rest[a], self.rest[b], self.rest[c],
                                           Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        return (a, b, c), w

    def map(self, p, offset=0.0):
        (a, b, c), w = self.weights(p)
        q = self.defo[a] * w.x + self.defo[b] * w.y + self.defo[c] * w.z
        n = (self.vn[a] * w.x + self.vn[b] * w.y + self.vn[c] * w.z)
        n = n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
        return q + n * offset, n

    def map_path(self, pts, offset=0.0):
        out = [self.map(p, offset) for p in pts]
        return [o[0] for o in out], [o[1] for o in out]

    def nearest(self, p):
        loc, n, idx, d = self.bvh_def.find_nearest(Vector(p))
        if loc is None:
            return None, None, 1e9
        a, b, c = self.tris[idx]
        w = geometry.barycentric_transform(loc, self.defo[a], self.defo[b], self.defo[c],
                                           Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        sn = (self.vn[a] * w.x + self.vn[b] * w.y + self.vn[c] * w.z).normalized()
        return loc, sn, d


def resample(pts, step):
    """Polyline resampled at a constant arc length step (last point kept)."""
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    acc = 0.0
    for p0, p1 in zip(pts, pts[1:]):
        seg = (p1 - p0).length
        t = step - acc
        while t <= seg:
            out.append(p0.lerp(p1, t / seg))
            t += step
        acc = (acc + seg) % step if seg > 0 else acc
        acc = seg - (t - step) if seg > 0 else acc
    if (out[-1] - pts[-1]).length > step * 0.3:
        out.append(pts[-1])
    else:
        out[-1] = pts[-1]
    return out


def length(pts):
    return sum((b - a).length for a, b in zip(pts, pts[1:]))


def rope(init, pins, surfaces, radius, steps=900, iters=4, gravity=-9.81, dt=1 / 240, bend=0.25, damping=0.985,
         joins=(), floor=0.0, push=(), breaks=()):
    """init: list of Vector (equal spacing defines rest length); pins: {index: Vector} fixed points; surfaces: list
    of Surface (collide with the deformed shell); joins: (i, j, dist) extra constraints (the grip wrap holding two
    handles together); breaks: indices i with no link between i and i + 1 (two ropes solved together)."""
    p = [Vector(v) for v in init]
    prev = [v.copy() for v in p]
    rest = [(p[i + 1] - p[i]).length for i in range(len(p) - 1)]
    rest2 = [(p[i + 2] - p[i]).length for i in range(len(p) - 2)]
    g = Vector((0, 0, gravity)) * dt * dt
    n = len(p)
    for step in range(steps):
        for i in range(n):
            if i in pins:
                continue
            v = (p[i] - prev[i]) * damping
            prev[i] = p[i].copy()
            p[i] = p[i] + v + g
        for _ in range(iters):
            for i in range(n - 1):
                if i in breaks:
                    continue
                d = p[i + 1] - p[i]
                L = d.length
                if L < 1e-9:
                    continue
                c = (L - rest[i]) / L
                wa = 0.0 if i in pins else 0.5
                wb = 0.0 if (i + 1) in pins else 0.5
                s = wa + wb
                if s == 0:
                    continue
                p[i] += d * (c * wa / s)
                p[i + 1] -= d * (c * wb / s)
            for i in range(n - 2):
                if i in breaks or (i + 1) in breaks:
                    continue
                d = p[i + 2] - p[i]
                L = d.length
                if L < 1e-9 or L >= rest2[i]:
                    continue
                c = (L - rest2[i]) / L * bend
                wa = 0.0 if i in pins else 0.5
                wb = 0.0 if (i + 2) in pins else 0.5
                p[i] += d * (c * wa)
                p[i + 2] -= d * (c * wb)
            for i, j, dist in joins:
                d = p[j] - p[i]
                L = d.length
                if L < 1e-9:
                    continue
                c = (L - dist) / L
                p[i] += d * (0.5 * c)
                p[j] -= d * (0.5 * c)
            for i in range(n):
                if i in pins:
                    continue
                if p[i].z < floor + radius:
                    p[i].z = floor + radius
                    prev[i] = prev[i].lerp(p[i], 0.6)          # friction on the floor
                for sf in surfaces:
                    loc, sn, d = sf.nearest(p[i])
                    if loc is None or d > radius * 3:
                        continue
                    side = (p[i] - loc).dot(sn)
                    if side < radius:
                        p[i] = loc + sn * radius
                        prev[i] = prev[i].lerp(p[i], 0.5)      # friction on the shell
        for i, v in pins.items():
            p[i] = Vector(v)
    return p


def frames_along(pts, ups):
    """Per point (tangent, side, up) with up orthogonalised to the tangent and kept continuous."""
    out = []
    prev_up = None
    for k, pt in enumerate(pts):
        a = pts[max(0, k - 1)]
        b = pts[min(len(pts) - 1, k + 1)]
        t = (b - a).normalized()
        u = Vector(ups[k])
        u = (u - t * u.dot(t))
        if u.length < 1e-6:
            u = prev_up if prev_up is not None else Vector((0, 0, 1))
        u.normalize()
        if prev_up is not None and u.dot(prev_up) < 0:
            u = -u
        s = t.cross(u).normalized()
        out.append((t, s, u))
        prev_up = u
    return out


def smooth_ups(ups, k=3):
    n = len(ups)
    out = []
    for i in range(n):
        acc = Vector((0, 0, 0))
        for j in range(max(0, i - k), min(n, i + k + 1)):
            acc += Vector(ups[j])
        out.append(acc.normalized() if acc.length > 1e-9 else Vector((0, 0, 1)))
    return out