"""Batch 24 vehicle generator: a lofted body shell from cross-sections along the length, panels, glazing, lamps and
doors cut from that shell as their own solids, wheels revolved about the axle.

Model frame (Blender, metres): x to the vehicle's right, +y its nose (Unity forward), +z up; origin on the ground at the
plan centre. A station is a plane y = const; its section is a ring of RING points (right half from the bottom centre up
to the roof centre, then the left half down). Half-row k is the band between section rows k and k + 1:

    k 0..1 underbody, 2..3 rocker (the wheelhouse at an arch), 4..6 lower side, 7..10 upper side (doors, lamps),
    11 belt trim, 12..15 side glass, 16 window head trim, 17 roof side rail (A to D pillars),
    18..23 roof (hood, screen, rear window at the ends)

Specs give lengths as s, metres forward from the rear face of the body.
"""

import math

import bmesh
from mathutils import Matrix, Vector

NROW = 25
P0, P1, P1B, P2, P3, P4, P5, P6 = 0, 2, 3, 4, 7, 11, 17, 24
RING = 2 * (NROW - 1)
F_FRACS = (0.0, 0.06, 0.3, 0.55, 0.8, 0.94, 1.0)


def pchip(keys):
    """Monotone cubic through [(s, v), ...] (no overshoot), held flat outside."""
    keys = sorted(keys)
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    n = len(xs)
    if n == 1:
        return lambda s: ys[0]
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(s):
        if s <= xs[0]:
            return ys[0]
        if s >= xs[-1]:
            return ys[-1]
        lo, hi = 0, n - 2
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if xs[mid] <= s:
                lo = mid
            else:
                hi = mid - 1
        i = lo
        t = (s - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1]
                + (t3 - t2) * h[i] * m[i + 1])
    return f


def side_of(j):
    """Ring index of a face's first vertex -> (side, half-row k)."""
    if j < NROW - 1:
        return "R", j
    return "L", RING - 1 - j


def ring_index(k, side):
    """Vertex row k on a side -> ring index."""
    return k if side == "R" else (RING - k) % RING


class Body:
    def __init__(self, sp):
        self.sp = sp
        self.Lb = sp["L"] - 2 * sp["plate_t"]
        self.zt = pchip(sp["zt"])
        self.zs = pchip(sp["zs"])
        self.zf = pchip(sp["zf"])
        self.zoff = pchip(sp["ze_off"])
        self.we = pchip(sp["we"])
        self.axles = []
        for sa in sp["axles"]:
            w = sp["wheel"]
            self.axles.append(dict(s=sa, R=w["R"] + sp.get("arch_gap", 0.045), zc=w["R"],
                                   xin=0.03 + w["tw"] + 0.06))

    def y(self, s):
        return s - self.Lb / 2

    def inset(self, s):
        sp = self.sp
        out = 0.0
        for d, r in ((s, sp["Rp_rear"]), (self.Lb - s, sp["Rp_front"])):
            if d < r:
                out = max(out, r - math.sqrt(max(0.0, r * r - (r - d) ** 2)))
        return out

    def arch(self, s):
        for a in self.axles:
            if abs(s - a["s"]) < a["R"]:
                return a
        return None

    def heights(self, s):
        sp = self.sp
        zf, zs, zt = self.zf(s), self.zs(s), self.zt(s)
        ze = max(zt - self.zoff(s), zs + 0.004)
        zt = max(zt, ze + 0.004)
        zm = min(sp["zm"], zs - sp["lamp_h"])
        zm = max(zm, zf + sp["rb"] + 0.05)
        return zf, zm, zs, ze, zt

    def half(self, s):
        sp = self.sp
        ins = self.inset(s)
        w = sp["W"] / 2 - ins
        ws = sp["W"] / 2 - sp["tumble"] - ins
        we = max(0.08, min(self.we(s) - ins * 0.8, ws - 0.01))
        zf, zm, zs, ze, zt = self.heights(s)
        rb = sp["rb"]
        tuck = sp.get("tuck", 0.015)
        sh = sp.get("shoulder", 1.8)
        a = self.arch(s)
        if a is not None:
            za = a["zc"] + math.sqrt(max(0.0, a["R"] ** 2 - (s - a["s"]) ** 2))
            za = min(za, zm - 0.02)
            x_in = min(w - a["xin"], w - tuck - rb - 0.01)
            p1, p1b, p2 = (x_in, zf), (x_in, za), (w - tuck, za)
        else:
            p1, p1b, p2 = (w - tuck - rb, zf), (w - tuck - rb * 0.29, zf + rb * 0.29), (w - tuck, zf + rb)
        pts = []
        for t in (0.0, 0.5):
            pts.append((p1[0] * t, zf))
        pts += [p1, p1b]
        for t in (0.0, 0.4, 0.75):
            pts.append((w - tuck * (1 - t) ** 1.5, p2[1] + (zm - p2[1]) * t))
        for i in range(4):
            t = i / 4
            pts.append((w - (w - ws) * t ** sh, zm + (zs - zm) * t))
        for t in F_FRACS[:-1]:
            pts.append((ws + (we - ws) * t, zs + (ze - zs) * t))
        pts.append((we, ze))
        xq = max(0.04, we - sp["pillar_w"])
        zq = ze + 0.65 * (zt - ze)
        pts.append((xq, zq))
        for i in range(1, 7):
            x = xq * (1 - i / 6)
            pts.append((x, zq + (zt - zq) * (1 - (x / xq) ** 2)))
        assert len(pts) == NROW, len(pts)
        return pts

    def ring(self, s):
        h = self.half(s)
        return h + [(-x, z) for x, z in reversed(h[1:-1])]

    # ---- stations

    def stations(self):
        sp, Lb = self.sp, self.Lb
        key = [0.0, Lb] + list(sp.get("breaks", []))
        for a in self.axles:
            for sg in (-1, 1):
                key += [a["s"] + sg * (a["R"] + 0.0015), a["s"] + sg * (a["R"] - 0.0015)]
            for k in range(1, 13):
                key.append(a["s"] - a["R"] * math.cos(math.pi * k / 13))
        for sm in sp.get("seams", []):
            key += [sm[0] - 0.003, sm[0], sm[0] + 0.003]
        for r, end in ((sp["Rp_rear"], 0.0), (sp["Rp_front"], Lb)):
            nr = max(3, int(r / 0.03))
            for k in range(1, nr + 1):
                d = r * (1 - math.cos(math.pi / 2 * k / nr))
                key.append(d if end == 0.0 else Lb - d)
        key = sorted(x for x in key if -1e-9 <= x <= Lb + 1e-9)
        out = []
        for x in key:
            if not out or x - out[-1] > 0.0008:
                out.append(x)
        filled = [out[0]]
        step = sp.get("step", 0.1)
        for x in out[1:]:
            gap = x - filled[-1]
            if gap > step:
                n = int(math.ceil(gap / step))
                base = filled[-1]
                for k in range(1, n):
                    filled.append(base + gap * k / n)
            filled.append(x)
        return filled
    # ---- shell

    def build(self):
        sp = self.sp
        S = self.stations()
        self.S = S
        P = []
        for s in S:
            y = self.y(s)
            P.append([Vector((x, y, z)) for x, z in self.ring(s)])
        W2 = sp["W"] / 2
        for i, s in enumerate(S):
            for zone, sign, bow in ((self.Lb - sp["Rp_front"], -1, sp.get("bow_front", 0.0)), (sp["Rp_rear"], 1, sp.get("bow_rear", 0.0))):
                t = (s - zone) / sp["Rp_front"] if sign < 0 else (zone - s) / sp["Rp_rear"]
                if bow and t > 0:
                    for v in P[i]:
                        v.y += sign * bow * (v.x / W2) ** 2 * t * t
        # shut lines: the middle station of each seam triple pushed in along the section normal
        self.seam_faces = set()
        for sm in sp.get("seams", []):
            s0, k0, k1, sides = sm
            i = min(range(len(S)), key=lambda q: abs(S[q] - s0))
            ring = P[i]
            orig = [v.copy() for v in ring]
            for side in ("R", "L") if sides == "B" else (sides,):
                for k in range(k0, k1 + 1):
                    j = ring_index(k, side)
                    a, b = orig[(j - 1) % RING], orig[(j + 1) % RING]
                    n = Vector((b.z - a.z, 0, -(b.x - a.x))).normalized()
                    ring[j] = orig[j] - n * 0.004
                for k in range(k0, k1):
                    j = k if side == "R" else RING - 1 - k
                    self.seam_faces.add((i - 1, j))
                    self.seam_faces.add((i, j))
        self.P = P
        self.face_op = {}
        for i in range(len(S) - 1):
            sm = (S[i] + S[i + 1]) / 2
            for j in range(RING):
                side, k = side_of(j)
                self.face_op[(i, j)] = self.classify(i, j, sm, side, k)
        return self

    def base_slot(self, sm, side, k):
        sp = self.sp
        if k < 2:
            return sp["under_slot"]
        if k < 4 and self.arch(sm) is not None:
            return sp["under_slot"]
        for (s0, s1, k0, k1, sides, slot) in sp.get("bands", []):
            if s0 <= sm <= s1 and k0 <= k < k1 and (sides == "B" or sides == side):
                return slot
        return sp["paint"]

    def classify(self, i, j, sm, side, k):
        for r in self.sp["rules"]:
            op, s0, s1, k0, k1, sides = r[:6]
            slot = r[6] if len(r) > 6 else None
            if s0 <= sm <= s1 and k0 <= k < k1 and (sides == "B" or sides == side):
                return op, (slot or self.base_slot(sm, side, k))
        slot = self.base_slot(sm, side, k)
        if (i, j) in self.seam_faces and slot == self.sp["paint"]:
            slot = self.sp["shut_slot"]
        return "body", slot

    def vnormal(self, i, j):
        P = self.P
        n = len(P)
        a, b = P[max(i - 1, 0)][j], P[min(i + 1, n - 1)][j]
        c, d = P[i][(j - 1) % RING], P[i][(j + 1) % RING]
        nv = (d - c).cross(b - a)
        if nv.length < 1e-9:
            return Vector((0, 0, 1))
        nv.normalize()
        ring_out = Vector((d.z - c.z, 0, -(d.x - c.x)))
        if nv.dot(ring_out) < 0:
            nv = -nv
        return nv

    # ---- caps

    def cap_rings(self, end):
        """Outer ring of an end station and the inner ring of its frame (end: 'rear' or 'front')."""
        sp = self.sp
        i = 0 if end == "rear" else len(self.S) - 1
        outer = self.P[i]
        c = sp["caps"][end]
        xs = [v.x for v in outer]
        zs = [v.z for v in outer]
        xmax, zmin, zmax = max(xs), min(zs), max(zs)
        xi = xmax - c["mx"]
        zlo = c.get("zlo", zmin + c.get("mb", 0.05))
        zhi = c.get("zhi", zmax - c.get("mt", 0.05))
        inner = [Vector((v.x * xi / xmax, v.y, zlo + (v.z - zmin) * (zhi - zlo) / (zmax - zmin))) for v in outer]
        return i, outer, inner

    # ---- emit into parts

    def emit_shell(self, part, interior_fn):
        """The body shell (every face whose op is 'body') with its end caps, solidified inward."""
        sp = self.sp
        bm = bmesh.new()
        slot_layer = bm.faces.layers.int.new("slot")
        names = []

        def sid(name):
            if name not in names:
                names.append(name)
            return names.index(name)

        V = [[bm.verts.new(v) for v in row] for row in self.P]
        for (i, j), (op, slot) in self.face_op.items():
            if op != "body":
                continue
            a, b = V[i][j], V[i][(j + 1) % RING]
            c, d = V[i + 1][(j + 1) % RING], V[i + 1][j]
            f = bm.faces.new((a, d, c, b))
            f[slot_layer] = sid(slot)
        for end, want in (("rear", -1.0), ("front", 1.0)):
            i, outer, inner = self.cap_rings(end)
            c = sp["caps"][end]
            ov = V[i]
            iv = [bm.verts.new(v) for v in inner]
            for j in range(RING):
                q = (j + 1) % RING
                f = bm.faces.new((ov[j], ov[q], iv[q], iv[j]))
                f.normal_update()
                if f.normal.y * want < 0:
                    f.normal_flip()
                zc = (ov[j].co.z + ov[q].co.z + iv[q].co.z + iv[j].co.z) / 4
                slot = c["frame"](zc) if callable(c["frame"]) else c["frame"]
                f[slot_layer] = sid(slot)
            if c.get("fill") is not None:
                f = bm.faces.new(iv)
                f.normal_update()
                if f.normal.y * want < 0:
                    f.normal_flip()
                f[slot_layer] = sid(c["fill"])
        bm.normal_update()
        orig = set(bm.faces)
        bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=sp.get("shell_t", 0.015))
        for f in bm.faces:
            if f not in orig:
                f[slot_layer] = sid(interior_fn(f.calc_center_median()))
        self._copy(bm, part, slot_layer, names, core=True)
        bm.free()

    def _copy(self, bm, part, slot_layer, names, core=True):
        part.model_frame()
        vm = {v: part._vert(tuple(v.co), core) for v in bm.verts}
        for f in bm.faces:
            nf = part.bm.faces.new([vm[v] for v in f.verts])
            nf.material_index = part.slot(names[f[slot_layer]])
        part.pop()
        part.parts += 1

    def patch(self, part, op, gap=0.004, t=0.02, off=0.0, slot=None, core=True):
        """Every face whose op is `op` as a solid: the outer face on the shell (moved by off along the normal), its
        boundary pulled in by gap (the shut line), thickness t inward."""
        faces = {ij: s for ij, (o, s) in self.face_op.items() if o == op}
        if not faces:
            return 0
        P = self.P

        def has(i, j):
            return (i, j % RING) in faces

        verts = set()
        for (i, j) in faces:
            verts |= {(i, j), (i, (j + 1) % RING), (i + 1, j), (i + 1, (j + 1) % RING)}
        pos = {}
        for (i, j) in verts:
            inc = [(ii, jj % RING) for ii, jj in ((i - 1, j - 1), (i - 1, j), (i, j - 1), (i, j)) if has(ii, jj)]
            p = P[i][j].copy()
            n = self.vnormal(i, j)
            if len(inc) < 4:
                cen = Vector((0, 0, 0))
                for (ii, jj) in inc:
                    cen += (P[ii][jj] + P[ii + 1][jj] + P[ii][(jj + 1) % RING] + P[ii + 1][(jj + 1) % RING]) / 4
                cen /= len(inc)
                dvec = cen - p
                dvec -= n * dvec.dot(n)
                if dvec.length > 1e-9:
                    p = p + dvec.normalized() * min(gap * (1.3 if len(inc) == 1 else 1.0), dvec.length * 0.45)
            pos[(i, j)] = (p + n * off, p + n * (off - t))
        part.model_frame()
        vo = {k: part._vert(tuple(v[0]), core) for k, v in pos.items()}
        vi = {k: part._vert(tuple(v[1]), core) for k, v in pos.items()}
        for (i, j), s in faces.items():
            q = (j + 1) % RING
            loop = [(i, j), (i + 1, j), (i + 1, q), (i, q)]
            sl = part.slot(slot or s)
            part.bm.faces.new([vo[x] for x in loop]).material_index = sl
            part.bm.faces.new([vi[x] for x in reversed(loop)]).material_index = sl
            nb = {((i, j), (i + 1, j)): (i, j - 1), ((i + 1, j), (i + 1, q)): (i + 1, j),
                  ((i + 1, q), (i, q)): (i, j + 1), ((i, q), (i, j)): (i - 1, j)}
            for (pa, pb), other in nb.items():
                if has(*other):
                    continue
                part.bm.faces.new((vo[pb], vo[pa], vi[pa], vi[pb])).material_index = sl
        part.pop()
        part.parts += 1
        return len(faces)
    # ---- sampling the surface for fittings

    def side_point(self, s, z, side=1):
        """Point on the body side at height z (between P2 and P5) and its outward normal (model frame)."""
        h = self.half(s)
        x, n = h[P3][0], Vector((1, 0, 0))
        for k in range(P2, P5):
            (x0, z0), (x1, z1) = h[k], h[k + 1]
            if min(z0, z1) - 1e-6 <= z <= max(z0, z1) + 1e-6 and abs(z1 - z0) > 1e-6:
                t = (z - z0) / (z1 - z0)
                x = x0 + (x1 - x0) * t
                n = Vector((z1 - z0, 0, -(x1 - x0))).normalized()
                break
        return Vector((x * side, self.y(s), z)), Vector((n.x * side, 0, n.z))

    def top_z(self, s, x):
        """Height of the upper surface (P4..P6) above lateral position |x|."""
        h = self.half(s)
        ax = abs(x)
        for k in range(P4, P6):
            (x0, z0), (x1, z1) = h[k], h[k + 1]
            if x1 - 1e-9 <= ax <= x0 + 1e-9 and x0 - x1 > 1e-9:
                t = (x0 - ax) / (x0 - x1)
                return z0 + (z1 - z0) * t
        return h[P6][1]


# ---------------------------------------------------------------- solids for fittings

def _orient_local(faces):
    if not faces:
        return
    c0 = Vector((0, 0, 0))
    n = 0
    for f in faces:
        for v in f.verts:
            c0 += v.co
            n += 1
    c0 /= n
    vol = 0.0
    for f in faces:
        f.normal_update()
        vol += (f.calc_center_median() - c0).dot(f.normal) * f.calc_area()
    if vol < 0:
        for f in faces:
            f.normal_flip()


def revolve(part, prof, slot, segs, loop=True, frame=None, core=True, phase=0.0):
    """Revolve (a, r) profile points about the local x axis. loop: the profile closes on itself (a torus)."""
    if frame is not None:
        part.push(frame)
    rings = []
    for a, r in prof:
        if r < 1e-7:
            rings.append([part._vert((a, 0.0, 0.0), core)])
        else:
            rings.append([part._vert((a, r * math.cos(phase + 2 * math.pi * i / segs),
                                      r * math.sin(phase + 2 * math.pi * i / segs)), core) for i in range(segs)])
    made = []
    m = part.slot(slot)
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if loop else [])
    for A, B in pairs:
        if len(A) == 1 and len(B) == 1:
            continue
        for i in range(segs):
            q = (i + 1) % segs
            if len(A) == 1:
                vs = (A[0], B[i], B[q])
            elif len(B) == 1:
                vs = (A[i], A[q], B[0])
            else:
                vs = (A[i], A[q], B[q], B[i])
            f = part.bm.faces.new(vs)
            f.material_index = m
            made.append(f)
    if not loop:
        for R_ in (rings[0], rings[-1]):
            if len(R_) > 1:
                f = part.bm.faces.new(R_)
                f.material_index = m
                made.append(f)
    if frame is not None:
        part.pop()
    _orient_local(made)
    part.parts += 1
    return made


def prism(part, poly, a0, a1, slot, axis="y", core=True, slots=None):
    """Extrude a polygon from a0 to a1 along `axis`; poly (u, v) is (x, z) for axis y, (y, z) for x, (x, y) for z."""
    def P(u, v, a):
        if axis == "y":
            return (u, a, v)
        if axis == "x":
            return (a, u, v)
        return (u, v, a)
    A = [part._vert(P(u, v, a0), core) for u, v in poly]
    B = [part._vert(P(u, v, a1), core) for u, v in poly]
    made = []
    n = len(poly)
    f = part.bm.faces.new(A)
    f.material_index = part.slot((slots or {}).get("a0", slot))
    made.append(f)
    f = part.bm.faces.new(list(reversed(B)))
    f.material_index = part.slot((slots or {}).get("a1", slot))
    made.append(f)
    for i in range(n):
        q = (i + 1) % n
        f = part.bm.faces.new((A[q], A[i], B[i], B[q]))
        f.material_index = part.slot((slots or {}).get("side", slot))
        made.append(f)
    _orient_local(made)
    part.parts += 1
    return made


def frame_at(origin, x_axis, z_hint=(0, 0, 1)):
    """A right-handed frame at origin with local x along x_axis and local z as close to z_hint as it can be."""
    xa = Vector(x_axis).normalized()
    za = Vector(z_hint)
    ya = za.cross(xa).normalized()
    za = xa.cross(ya).normalized()
    return Matrix(((xa.x, ya.x, za.x, origin[0]), (xa.y, ya.y, za.y, origin[1]), (xa.z, ya.z, za.z, origin[2]),
                   (0, 0, 0, 1)))