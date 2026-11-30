"""Batch 24 round 7 geometry kit: smooth profiles, a light mesh container and the solids the vehicles are built from.

Everything is authored in the vehicle's model frame (metres; x right, y forward, z up; origin on the ground at the plan
centre). A Mesh is a list of vertices, faces and one slot name per face; parts are merged from Meshes and finished in
build.py. Booleans (shut lines, lamp and grille recesses) run through Blender's exact solver on temporary objects.
"""

import bisect
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def sstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3 - 2 * t)


def softplus(x):
    return x if x > 30 else math.log1p(math.exp(x))


def lerp(a, b, t):
    return a + (b - a) * t


class Prof:
    """Monotone cubic (Fritsch-Carlson) through (x, y) keys: C1, no overshoot, flat beyond the end keys."""

    def __init__(self, keys):
        if isinstance(keys, (int, float)):
            keys = [(0.0, float(keys)), (1.0, float(keys))]
        keys = sorted(keys)
        self.x = [float(k[0]) for k in keys]
        self.y = [float(k[1]) for k in keys]
        n = len(self.x)
        d = [(self.y[i + 1] - self.y[i]) / (self.x[i + 1] - self.x[i]) for i in range(n - 1)]
        m = [0.0] * n
        if n == 2:
            m = [d[0], d[0]]
        else:
            m[0], m[-1] = d[0], d[-1]
            for i in range(1, n - 1):
                m[i] = 0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2
            for i in range(n - 1):
                if d[i] == 0:
                    m[i] = m[i + 1] = 0.0
                    continue
                a, b = m[i] / d[i], m[i + 1] / d[i]
                h = a * a + b * b
                if h > 9:
                    t = 3 / math.sqrt(h)
                    m[i], m[i + 1] = t * a * d[i], t * b * d[i]
        self.m = m

    def __call__(self, x):
        xs = self.x
        if x <= xs[0]:
            return self.y[0]
        if x >= xs[-1]:
            return self.y[-1]
        i = bisect.bisect_right(xs, x) - 1
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * self.y[i] + (t3 - 2 * t2 + t) * h * self.m[i]
                + (-2 * t3 + 3 * t2) * self.y[i + 1] + (t3 - t2) * h * self.m[i + 1])


def P(v):
    return v if isinstance(v, Prof) else Prof(v)


class Mesh:
    def __init__(self):
        self.v = []
        self.f = []
        self.s = []

    def add_v(self, p):
        self.v.append(Vector(p))
        return len(self.v) - 1

    def add_f(self, idx, slot):
        self.f.append(tuple(idx))
        self.s.append(slot)

    def merge(self, o, mat=None):
        off = len(self.v)
        for p in o.v:
            self.v.append(mat @ p if mat is not None else p.copy())
        for f, s in zip(o.f, o.s):
            self.f.append(tuple(i + off for i in f))
            self.s.append(s)
        return self

    def transform(self, mat):
        self.v = [mat @ p for p in self.v]
        return self

    def flip(self):
        self.f = [tuple(reversed(f)) for f in self.f]
        return self

    def reslot(self, fn):
        self.s = [fn(s) for s in self.s]
        return self

    def volume(self):
        vol = 0.0
        for f in self.f:
            a = self.v[f[0]]
            for k in range(1, len(f) - 1):
                vol += a.dot(self.v[f[k]].cross(self.v[f[k + 1]])) / 6.0
        return vol

    def outward(self):
        if self.volume() < 0:
            self.flip()
        return self

    def bounds(self):
        xs = [p.x for p in self.v]
        ys = [p.y for p in self.v]
        zs = [p.z for p in self.v]
        return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))

    def tris(self):
        return sum(len(f) - 2 for f in self.f)


def join(meshes):
    out = Mesh()
    for m in meshes:
        out.merge(m)
    return out

# ---------------------------------------------------------------- primitives


def rbox(half, r, slot, mat=None, m=2, flat=1, deform=None, slots=None):
    """Rounded box: half sizes (a, b, c), edge radius r (m segments per quarter), flat segments across the faces.
    deform(p) -> p bends or tapers it before mat. slots: {'+x': slot, ...} per face side."""
    A = [float(h) for h in half]
    R = min(r, min(A) * 0.98)

    def axis(a):
        inner = a - R
        vals = set()
        for k in range(flat + 1):
            vals.add(round(-inner + 2 * inner * k / flat, 9))
        for k in range(1, m + 1):
            x = inner + R * math.sin(math.pi / 2 * k / m)
            vals.add(round(x, 9))
            vals.add(round(-x, 9))
        return sorted(vals)

    ax = [axis(a) for a in A]
    out = Mesh()
    index = {}

    def vid(q):
        key = tuple(round(c, 7) for c in q)
        if key in index:
            return index[key]
        inner = Vector([max(-(A[i] - R), min(A[i] - R, q[i])) for i in range(3)])
        d = Vector(q) - inner
        p = inner + d.normalized() * R if d.length > 1e-9 else Vector(q)
        if deform is not None:
            p = deform(p)
        if mat is not None:
            p = mat @ p
        index[key] = out.add_v(p)
        return index[key]

    for k in range(3):
        a, b = (k + 1) % 3, (k + 2) % 3
        for sg in (1, -1):
            name = ("+" if sg > 0 else "-") + "xyz"[k]
            sl = (slots or {}).get(name, slot)
            for i in range(len(ax[a]) - 1):
                for j in range(len(ax[b]) - 1):
                    quad = []
                    for (ia, jb) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        q = [0.0, 0.0, 0.0]
                        q[k] = sg * A[k]
                        q[a] = ax[a][ia]
                        q[b] = ax[b][jb]
                        quad.append(vid(q))
                    if sg < 0:
                        quad.reverse()
                    out.add_f(quad, sl)
    return out


def lathe(profile, segs, slot, mat=None, phase=0.0, band_slots=None, closed=True):
    """Revolve a closed (r, w) profile about the local x axis (w along x). band_slots[j]: slot of profile band j."""
    out = Mesh()
    n = len(profile)
    rows = []
    axis_ids = {}
    for i in range(segs):
        t = phase + 2 * math.pi * i / segs
        c, s = math.cos(t), math.sin(t)
        row = []
        for j, (r, w) in enumerate(profile):
            if abs(r) < 1e-9:
                if j not in axis_ids:
                    p = Vector((w, 0.0, 0.0))
                    axis_ids[j] = out.add_v(mat @ p if mat is not None else p)
                row.append(axis_ids[j])
                continue
            p = Vector((w, r * c, r * s))
            row.append(out.add_v(mat @ p if mat is not None else p))
        rows.append(row)
    nb = n if closed else n - 1
    for i in range(segs):
        a, b = rows[i], rows[(i + 1) % segs]
        for j in range(nb):
            k = (j + 1) % n
            sl = band_slots[j] if band_slots else slot
            out.add_f((a[j], a[k], b[k], b[j]), sl)
    # collapse rings on the axis (r == 0) are fine as degenerate quads; drop them
    keep_f, keep_s = [], []
    for f, s in zip(out.f, out.s):
        uniq = []
        for v in f:
            if not uniq or v != uniq[-1]:
                uniq.append(v)
        if len(uniq) > 1 and uniq[0] == uniq[-1]:
            uniq.pop()
        if len(uniq) >= 3:
            keep_f.append(tuple(uniq))
            keep_s.append(s)
    out.f, out.s = keep_f, keep_s
    return out.outward()


def cyl(p0, p1, r, slot, segs=12, r1=None):
    p0, p1 = Vector(p0), Vector(p1)
    a = p1 - p0
    L = a.length
    m = frame_x(a) 
    m.translation = p0
    r1 = r if r1 is None else r1
    return lathe([(0.0, 0.0), (r, 0.0), (r1, L), (0.0, L)], segs, slot, mat=m)


def frame_x(axis, up=(0, 0, 1)):
    """4x4 rotation whose local x is `axis`."""
    a = Vector(axis).normalized()
    u = Vector(up)
    if abs(a.dot(u)) > 0.95:
        u = Vector((0, 1, 0)) if abs(a.y) < 0.9 else Vector((1, 0, 0))
    b = u.cross(a).normalized()
    c = a.cross(b)
    m = Matrix(((a.x, b.x, c.x, 0), (a.y, b.y, c.y, 0), (a.z, b.z, c.z, 0), (0, 0, 0, 1)))
    return m


def torus(R, r, slot, mat, segs=24, rsegs=8):
    prof = [(R + r * math.cos(2 * math.pi * k / rsegs), r * math.sin(2 * math.pi * k / rsegs)) for k in range(rsegs)]
    return lathe(prof, segs, slot, mat=mat)


def loft(rows, slot_fn, closed=True, end0=None, end1=None):
    """Quad strips between consecutive rows of points (each row a loop of equal length). A row whose points all
    coincide is an apex (triangles). end0/end1: slot for an n-gon cap on the first/last row (None: open)."""
    out = Mesh()
    ids = []
    for row in rows:
        c = row[0]
        if max((Vector(p) - Vector(c)).length for p in row) < 1e-7:
            k = out.add_v(c)
            ids.append([k] * len(row))
        else:
            ids.append([out.add_v(p) for p in row])
    n = len(rows[0])
    nb = n if closed else n - 1
    for i in range(len(rows) - 1):
        a, b = ids[i], ids[i + 1]
        for j in range(nb):
            k = (j + 1) % n
            q = [a[j], a[k], b[k], b[j]]
            uq = []
            for v in q:
                if v not in uq:
                    uq.append(v)
            if len(uq) >= 3:
                out.add_f(uq, slot_fn(i, j))
    if end0 is not None and len(set(ids[0])) > 2:
        out.add_f(list(reversed(ids[0])), end0)
    if end1 is not None and len(set(ids[-1])) > 2:
        out.add_f(list(ids[-1]), end1)
    return out


def vertex_normals(V, F):
    N = [Vector((0, 0, 0)) for _ in V]
    for f in F:
        n = Vector((0, 0, 0))
        for k in range(len(f)):
            a, b = V[f[k]], V[f[(k + 1) % len(f)]]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        for i in f:
            N[i] += n
    return [n.normalized() if n.length > 1e-12 else Vector((0, 0, 1)) for n in N]


def patch_solid(V, N, faces, t, slot_in=None, slot_edge="Plastic_Dark", out_off=0.0):
    """faces: [(index tuple into V with outward winding, slot)], thickened inward by t along the normals N into a
    closed solid; the inner side takes slot_in (or the face's own slot), the cut edges slot_edge."""
    out = Mesh()
    used = sorted({i for f, s in faces for i in f})
    mo, mi = {}, {}
    for i in used:
        mo[i] = out.add_v(V[i] + N[i] * out_off)
        mi[i] = out.add_v(V[i] - N[i] * t)
    directed = set()
    for f, s in faces:
        out.add_f([mo[i] for i in f], s)
        out.add_f([mi[i] for i in reversed(f)], slot_in or s)
        for k in range(len(f)):
            directed.add((f[k], f[(k + 1) % len(f)]))
    for (a, b) in directed:
        if (b, a) not in directed:
            out.add_f((mo[b], mo[a], mi[a], mi[b]), slot_edge)
    return out


def tube(pts, normals, w, depth, out, slot, closed=False, side=None):
    """Rectangular section swept along points on a surface (normals outward): w across, from depth below the
    surface to `out` above it. Closed solid (end caps when open)."""
    n = len(pts)
    m = Mesh()
    rings = []
    for i in range(n):
        if closed:
            T = pts[(i + 1) % n] - pts[i - 1]
        else:
            T = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        T.normalize()
        Nn = normals[i]
        B = T.cross(Nn).normalized()
        c = pts[i]
        hw = w / 2 if side is None else w
        b0 = -hw if side is None else 0.0
        ring = [c + B * b0 - Nn * depth, c + B * hw - Nn * depth, c + B * hw + Nn * out, c + B * b0 + Nn * out]
        rings.append([m.add_v(p) for p in ring])
    segs = n if closed else n - 1
    for i in range(segs):
        a, b = rings[i], rings[(i + 1) % n]
        for k in range(4):
            q = (k + 1) % 4
            m.add_f((a[k], a[q], b[q], b[k]), slot)
    if not closed:
        m.add_f(list(reversed(rings[0])), slot)
        m.add_f(list(rings[-1]), slot)
    return m.outward()


def prism(loop_a, loop_b, slot, slot_cap=None):
    """Closed solid between two loops of equal length (side quads, n-gon caps)."""
    m = Mesh()
    a = [m.add_v(p) for p in loop_a]
    b = [m.add_v(p) for p in loop_b]
    n = len(a)
    for i in range(n):
        k = (i + 1) % n
        m.add_f((a[i], a[k], b[k], b[i]), slot)
    m.add_f(list(reversed(a)), slot_cap or slot)
    m.add_f(list(b), slot_cap or slot)
    return m.outward()


def bar(p0, p1, w, t, slot, up=(0, 0, 1), r=None):
    """Rounded bar from p0 to p1 (w across, t along `up`)."""
    p0, p1 = Vector(p0), Vector(p1)
    a = p1 - p0
    L = a.length
    m = frame_x(a, up)
    m.translation = (p0 + p1) / 2
    rr = min(w, t) * 0.45 if r is None else r
    return rbox((L / 2, w / 2, t / 2), rr, slot, mat=m, m=1)

# ---------------------------------------------------------------- spatial queries and booleans


class Surf:
    """BVH over a closed mesh (outward faces) for snapping, projection and normals."""

    def __init__(self, mesh):
        self.mesh = mesh
        self.bvh = BVHTree.FromPolygons([tuple(v) for v in mesh.v], [list(f) for f in mesh.f], epsilon=0.0)

    def nearest(self, p):
        loc, n, i, d = self.bvh.find_nearest(Vector(p))
        return loc, n

    def ray(self, origin, d, dist=10.0):
        loc, n, i, dd = self.bvh.ray_cast(Vector(origin), Vector(d).normalized(), dist)
        return loc, n

    def snap_line(self, pts, guess_dir=None, step=0.01):
        """Resample a polyline at `step` and snap each point to the surface; returns (points, normals)."""
        pts = [Vector(p) for p in pts]
        out = []
        for a, b in zip(pts, pts[1:]):
            k = max(1, int((b - a).length / step))
            for i in range(k):
                out.append(a.lerp(b, i / k))
        out.append(pts[-1])
        P_, N_ = [], []
        for p in out:
            if guess_dir is not None:
                loc, n = self.ray(p + Vector(guess_dir) * 0.5, -Vector(guess_dir), 2.0)
                if loc is None:
                    loc, n = self.nearest(p)
            else:
                loc, n = self.nearest(p)
            P_.append(loc)
            N_.append(n)
        return P_, N_


_MATS = {}


def _material(name, mats):
    if name in mats:
        return mats[name]
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    return m


def to_object(mesh, name, mats):
    slots = []
    for s in mesh.s:
        if s not in slots:
            slots.append(s)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in mesh.v], [], [list(f) for f in mesh.f])
    for s in slots:
        me.materials.append(_material(s, mats))
    idx = {s: i for i, s in enumerate(slots)}
    for poly, s in zip(me.polygons, mesh.s):
        poly.material_index = idx[s]
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def slot_name(m):
    n = m.name if m else "Plastic_Dark"
    if len(n) > 4 and n[-4] == "." and n[-3:].isdigit():
        n = n[:-4]
    return n


def from_mesh_data(me):
    out = Mesh()
    out.v = [v.co.copy() for v in me.vertices]
    names = [slot_name(m) for m in me.materials]
    for poly in me.polygons:
        out.f.append(tuple(poly.vertices))
        out.s.append(names[poly.material_index] if names else "Plastic_Dark")
    return out


def boolean(mesh, cutters, mats, op="DIFFERENCE"):
    """Exact boolean of mesh with the union of cutters (cutter faces keep the cutters' slots)."""
    if not cutters:
        return mesh
    tgt = to_object(mesh, "tmp_bool_target", mats)
    cut = to_object(join(cutters), "tmp_bool_cutter", mats)
    cut.hide_render = True
    mod = tgt.modifiers.new("cut", "BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = cut
    mod.use_self = True
    mod.use_hole_tolerant = True
    try:
        mod.material_mode = "TRANSFER"
    except Exception:
        pass
    dg = bpy.context.evaluated_depsgraph_get()
    ev = tgt.evaluated_get(dg)
    me = ev.to_mesh()
    out = from_mesh_data(me)
    ev.to_mesh_clear()
    for ob in (tgt, cut):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(data)
    return out


def section_fill(loop2d, rings=3):
    """A 2D outline (list of (u, v)) filled with concentric rings toward its centroid: list of rows for loft()."""
    cu = sum(p[0] for p in loop2d) / len(loop2d)
    cv = sum(p[1] for p in loop2d) / len(loop2d)
    rows = []
    for k in range(rings + 1):
        t = 1.0 - k / rings
        rows.append([(cu + (p[0] - cu) * t, cv + (p[1] - cv) * t) for p in loop2d])
    return rows


def rounded_rect(w, h, r, n=3, cx=0.0, cy=0.0, skew=0.0):
    """Outline of a rounded rectangle (counter-clockwise), skew shifts the top edge in u."""
    r = min(r, w / 2 * 0.99, h / 2 * 0.99)
    pts = []
    corners = [(w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
               (-w / 2 + r, -h / 2 + r, 180)]
    for (x, y, a0) in corners:
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            px, py = x + r * math.cos(a), y + r * math.sin(a)
            pts.append((cx + px + skew * (py / (h / 2)), cy + py))
    return pts
