"""Geometry: a Model is one render mesh built from real parts (boxes, cylinders, bars, sheets) in one bmesh.

Units are metres. Every part is a closed solid unless a face is skipped because it lies against the floor, a wall or
the ceiling (named in `skip`). Bevels are real chamfers that catch light; normals are weighted at export.
"""

import math

import bmesh
from mathutils import Matrix, Vector

GRID = 0.1
FOOTPRINT_TOL = 0.0015      # 1.5 mm: hardware may sit up to the envelope, panels sit 1 mm inside it

# Face keys of an axis-aligned box and their corner order (outward winding).
FACES = {
    "-z": (0, 3, 2, 1), "+z": (4, 5, 6, 7),
    "-y": (0, 1, 5, 4), "+y": (2, 3, 7, 6),
    "-x": (3, 0, 4, 7), "+x": (1, 2, 6, 5),
}


def on_grid(value, grid=GRID, tol=1e-4):
    return abs(value - round(value / grid) * grid) < tol


def unity_to_blender(p):
    """Unity (x, y, z) to the Blender authoring frame (x, z, y)."""
    return (p[0], p[2], p[1])


def blender_to_unity(p):
    return (p[0], p[2], p[1])


class Model:
    def __init__(self, name, kind="prop", footprint=None, builder="", role=""):
        self.name = name
        self.kind = kind                    # "prop" (3 k) or "hero" (8 k), ART_BIBLE 7
        self.footprint = footprint          # ((x0, y0, z0), (x1, y1, z1)) local, Blender axes; None: render only
        self.builder = builder              # where the footprint comes from
        self.role = role
        self.bm = bmesh.new()
        self.slots = []
        self.stack = [Matrix.Identity(4)]
        self.core_min = Vector((1e9, 1e9, 1e9))
        self.core_max = Vector((-1e9, -1e9, -1e9))
        self.placements = []                # (instance, unity position, unity yaw, builder object)
        self.front = Vector((0.0, -1.0, 0.0))
        self.close_target_z = None
        self.notes = []
        self.parts = 0
        self.obj = None

    # ---- frame ----

    def slot(self, name):
        if name not in self.slots:
            self.slots.append(name)
        return self.slots.index(name)

    def push(self, matrix):
        if matrix.to_3x3().determinant() <= 0:
            raise ValueError(f"{self.name}: mirrored frames flip the winding; build the other hand explicitly")
        self.stack.append(self.stack[-1] @ matrix)

    def pop(self):
        self.stack.pop()

    def _vert(self, co, core):
        p = self.stack[-1] @ Vector(co)
        if core:
            for i in range(3):
                self.core_min[i] = min(self.core_min[i], p[i])
                self.core_max[i] = max(self.core_max[i], p[i])
        return self.bm.verts.new(p)

    def _bevel(self, faces, offset, segments, slot):
        edges = {e for f in faces for e in f.edges if len(e.link_faces) == 2}
        if edges:
            res = bmesh.ops.bevel(self.bm, geom=list(edges), offset=offset, offset_type="OFFSET", segments=segments,
                                  profile=0.5, affect="EDGES", clamp_overlap=True)
            # New chamfer faces take the part's own material (bmesh would give them slot 0).
            index = self.slot(slot)
            for f in res["faces"]:
                f.material_index = index

    # ---- primitives ----

    def box(self, mn, mx, slot, bevel=0.0, seg=1, skip=(), faces=None, core=True):
        x0, y0, z0 = mn
        x1, y1, z1 = mx
        if x1 - x0 < 1e-5 or y1 - y0 < 1e-5 or z1 - z0 < 1e-5:
            raise ValueError(f"{self.name}: degenerate box {mn} {mx}")
        corners = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                   (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        vs = [self._vert(c, core) for c in corners]
        made = []
        for key, idx in FACES.items():
            if key in skip:
                continue
            f = self.bm.faces.new([vs[i] for i in idx])
            f.material_index = self.slot((faces or {}).get(key, slot))
            made.append(f)
        if bevel > 0:
            self._bevel(made, bevel, seg, slot)
        self.parts += 1
        return made

    def cyl(self, p0, p1, r, slot, segs=8, caps=(True, True), core=True, phase=0.0):
        p0, p1 = Vector(p0), Vector(p1)
        a = p1 - p0
        if a.length < 1e-6:
            raise ValueError(f"{self.name}: degenerate cylinder")
        a.normalize()
        helper = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
        u = helper.cross(a).normalized()
        v = a.cross(u)
        ring0, ring1 = [], []
        for i in range(segs):
            t = phase + 2 * math.pi * i / segs
            d = u * (math.cos(t) * r) + v * (math.sin(t) * r)
            ring0.append(self._vert(p0 + d, core))
            ring1.append(self._vert(p1 + d, core))
        m = self.slot(slot)
        for i in range(segs):
            j = (i + 1) % segs
            self.bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i])).material_index = m

        # ART_PIPELINE 2: an end may stay open only where it stands on the floor (z = 0 of the model frame).
        def on_floor(ring):
            return all(abs(v.co.z) < 1e-6 for v in ring)

        if caps[1] or not on_floor(ring1):
            self.bm.faces.new(ring1).material_index = m
        if caps[0] or not on_floor(ring0):
            self.bm.faces.new(list(reversed(ring0))).material_index = m
        self.parts += 1

    def bar(self, p0, p1, w, t, slot, up=(0, 0, 1), bevel=0.0, core=True):
        """A rectangular section (w across, t deep) from p0 to p1."""
        p0, p1 = Vector(p0), Vector(p1)
        a = p1 - p0
        length = a.length
        a.normalize()
        s = Vector(up).cross(a).normalized()
        n = a.cross(s)
        frame = Matrix((
            (a.x, s.x, n.x, p0.x),
            (a.y, s.y, n.y, p0.y),
            (a.z, s.z, n.z, p0.z),
            (0, 0, 0, 1)))
        self.push(frame)
        self.box((0, -w / 2, -t / 2), (length, w / 2, t / 2), slot, bevel=bevel, core=core)
        self.pop()

    def sheet(self, pts, inward, z0, z1, t, slot, core=True):
        """A solid sheet of thickness t standing on the polyline pts (outer face), thickened along `inward`."""
        n = len(pts)
        normals = []
        for i in range(n):
            a = Vector(pts[max(i - 1, 0)])
            b = Vector(pts[min(i + 1, n - 1)])
            d = (b - a).normalized()
            nv = Vector((-d.y, d.x))
            if nv.dot(Vector(inward)) < 0:
                nv = -nv
            normals.append(nv)
        po = [(self._vert((p[0], p[1], z0), core), self._vert((p[0], p[1], z1), core)) for p in pts]
        pi = [(self._vert((p[0] + nv.x * t, p[1] + nv.y * t, z0), core),
               self._vert((p[0] + nv.x * t, p[1] + nv.y * t, z1), core)) for p, nv in zip(pts, normals)]
        m = self.slot(slot)
        inv = Vector((inward[0], inward[1], 0))

        def face(vs, want):
            f = self.bm.faces.new(vs)
            f.material_index = m
            f.normal_update()
            if f.normal.dot(want) < 0:
                f.normal_flip()

        for i in range(n - 1):
            face((po[i][0], po[i + 1][0], po[i + 1][1], po[i][1]), -inv)
            face((pi[i][0], pi[i][1], pi[i + 1][1], pi[i + 1][0]), inv)
            face((po[i][1], po[i + 1][1], pi[i + 1][1], pi[i][1]), Vector((0, 0, 1)))
            face((po[i][0], pi[i][0], pi[i + 1][0], po[i + 1][0]), Vector((0, 0, -1)))
        for i in (0, n - 1):
            j = 1 if i == 0 else n - 2
            tangent = Vector((pts[i][0] - pts[j][0], pts[i][1] - pts[j][1], 0)).normalized()
            face((po[i][0], po[i][1], pi[i][1], pi[i][0]), tangent)
        self.parts += 1

    def card(self, x0, x1, z0, z1, y, slot, du, dv, ou=None, ov=None, core=True):
        """A two-sided card (one quad, no thickness) in the local x-z plane at y, from x0 to x1 and z0 to z1, for a
        repeating alpha map in Unity (walk 2: welded mesh and bar infill seen from a distance, where real wire under a
        pixel shimmers). Its UVs are not the metre projection: u = (x - ou) / du, v = (z - ov) / dv (ou, ov default to
        x0, z0), one cell of the map per UV unit; export.finish writes them."""
        ou = x0 if ou is None else ou
        ov = z0 if ov is None else ov
        if not hasattr(self, "card_uv"):
            self.card_uv = {}
        vs = []
        for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1)):
            v = self._vert((x, y, z), core)
            self.card_uv[v] = ((x - ou) / du, (z - ov) / dv)
            vs.append(v)
        self.bm.faces.new(vs).material_index = self.slot(slot)
        self.parts += 1

    def core_bounds(self):
        return tuple(self.core_min), tuple(self.core_max)
