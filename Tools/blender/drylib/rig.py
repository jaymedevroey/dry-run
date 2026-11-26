"""Assemblies: hero props built from separate moving parts on real pivots (weapons, GDD 15.13 viewmodel; W1 onward).

An Assembly is one model (one FBX) made of Parts. Every Part is its own mesh object whose origin is its pivot: a slide
or a pump on its travel axis, a cylinder crane or a stock on its hinge, a hammer or a trigger on its pin. Parts are
parented the way the real object carries them (the slide rides the frame, the cylinder rides the crane), so a code
path that moves a parent moves everything on it. Named empties carry the points other code and later batches need:
mount points (`Mount_Muzzle`, `Mount_Optic`, `Mount_UnderRail`, `Mount_SideRail`, `Mount_Magazine`, ...), hand
positions (`Grip_R`, `Grip_L`) and the aiming eye (`Aim_Eye`).

Assembly frame (Blender): +Y forward (the muzzle), +Z up, +X right (the shooter's right); metres. Unity reads it as
+Z forward, +Y up, +X right (export.py's axis rule). Every part is authored in this frame at its rest pose; origins are
moved onto the pivots at finish. Rest pose: action closed, hammer down, stock deployed, every part home.

Geometry: parts are unions of closed solids (box, prism, lathe, sweep), with optional cutters (ports, bores, wells,
serrations) applied by Blender's exact boolean, which also removes the faces the solids hide inside each other.
Additive to geo.py: geo.Model's box, cyl and bar work on a Part too.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import geo
from .export import BUDGET, SHARP_ANGLE, TEXEL_PX_PER_M, TEXTURE_PX

PLANES = {
    # 2D (u, v) in the plane and depth w along its normal -> assembly (x, y, z)
    "yz": lambda u, v, w: (w, u, v),     # side profile (u forward, v up), extruded across x
    "xy": lambda u, v, w: (u, v, w),     # plan profile (u right, v forward), extruded along z
    "xz": lambda u, v, w: (u, w, v),     # front profile (u right, v up), extruded along y
}


# ------------------------------------------------------------------ 2D helpers (profiles in mm-free metres)

def arc(c, r, a0, a1, n):
    """n + 1 points on a circle round c from angle a0 to a1 (degrees, counter-clockwise for a1 > a0)."""
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def rrect(u0, v0, u1, v1, r, n=3):
    """Rounded rectangle, counter-clockwise; r may be a scalar or (r00, r10, r11, r01) per corner."""
    rs = r if isinstance(r, (tuple, list)) else (r, r, r, r)
    pts = []
    for (cu, cv, a, rr) in ((u0, v0, 180, rs[0]), (u1, v0, 270, rs[1]), (u1, v1, 0, rs[2]), (u0, v1, 90, rs[3])):
        su = 1 if cu == u0 else -1
        sv = 1 if cv == v0 else -1
        if rr <= 0:
            pts.append((cu, cv))
        else:
            pts += arc((cu + su * rr, cv + sv * rr), rr, a, a + 90, n)
    return pts


def circle(c, r, n=16, phase=0.0):
    return [(c[0] + r * math.cos(phase + 2 * math.pi * i / n), c[1] + r * math.sin(phase + 2 * math.pi * i / n))
            for i in range(n)]


def area2d(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                     for i in range(len(pts)))


def smooth2d(pts, n=2, keep=()):
    """Chaikin corner cutting of a closed control outline: n passes turn a polygon into a fair curve. Indices in
    `keep` stay sharp corners (their points are repeated through every pass)."""
    pts = [tuple(p) for p in pts]
    hard = {pts[i] for i in keep}
    for _ in range(n):
        out = []
        m = len(pts)
        for i in range(m):
            a, b = pts[i], pts[(i + 1) % m]
            if a in hard:
                out.append(a)
            else:
                pass
            q = (0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1])
            r = (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])
            if a not in hard:
                out.append(q)
            if b not in hard:
                out.append(r)
        pts = out
    return clean2d(pts)


def clean2d(pts, tol=1e-6):
    out = []
    for p in pts:
        if not out or (abs(p[0] - out[-1][0]) > tol or abs(p[1] - out[-1][1]) > tol):
            out.append((float(p[0]), float(p[1])))
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) < tol and abs(out[0][1] - out[-1][1]) < tol:
        out.pop()
    return out


# ------------------------------------------------------------------ solids

class Solid(geo.Model):
    """geo.Model with the primitives a machined, moulded or stamped part needs. After mm() every coordinate,
    radius and bevel of this solid is in millimetres."""

    unit = 1.0

    def mm(self):
        self.push(Matrix.Scale(0.001, 4))
        self.unit = 0.001
        return self

    def box(self, mn, mx, slot, bevel=0.0, **kw):
        return super().box(mn, mx, slot, bevel=bevel * self.unit, **kw)

    def _bevel_sharp(self, faces, offset, segments, slot, angle=30.0):
        lim = math.radians(angle)
        offset = offset * self.unit
        edges = [e for f in faces for e in f.edges
                 if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > lim]
        edges = list(set(edges))
        if edges and offset > 0:
            res = bmesh.ops.bevel(self.bm, geom=edges, offset=offset, offset_type="OFFSET", segments=segments,
                                  profile=0.5, affect="EDGES", clamp_overlap=True)
            index = self.slot(slot)
            for f in res["faces"]:
                f.material_index = index

    def _closed(self, faces, slot, bevel, seg, angle):
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        m = self.slot(slot)
        for f in faces:
            f.material_index = m
        if bevel > 0:
            self._bevel_sharp(faces, bevel, seg, slot, angle)
        self.parts += 1
        return faces

    def absorb(self, other):
        """Append another Solid's geometry (same frame, metres) with its slots."""
        tmp = bpy.data.meshes.new("tmp_absorb")
        other.bm.to_mesh(tmp)
        nf = len(self.bm.faces)
        self.bm.from_mesh(tmp)
        self.bm.faces.ensure_lookup_table()
        for f in list(self.bm.faces)[nf:]:
            f.material_index = self.slot(other.slots[f.material_index])
        bpy.data.meshes.remove(tmp)
        self.parts += other.parts

    def body(self, outline, half, slot, width=None, bevel=3.0, seg=3, smooth=2, keep=(), paint=None, angle=25.0):
        """A moulded or forged body from its real side outline (mm, y forward, z up): the control outline is faired
        (smooth2d), extruded to +-half, every edge rounded with `bevel` (seg segments), then the section width is
        shaped by width(y, z) -> half width (taper, palm swell, flare into the frame). paint(y, z, x) -> slot name
        re-assigns faces (grip texture zones)."""
        t = Solid(self.name + ".body")
        if self.unit != 1.0:
            t.mm()
        pts = smooth2d(outline, smooth, keep) if smooth else outline
        t.prism(pts, -half, half, slot, bevel=bevel, seg=seg, angle=angle)
        if width is not None:
            for v in t.bm.verts:
                y, z = v.co.y * 1000, v.co.z * 1000
                v.co.x = v.co.x * width(y, z) / half
        if paint is not None:
            for f in t.bm.faces:
                c = f.calc_center_median() * 1000
                sname = paint(c.y, c.z, c.x)
                if sname:
                    f.material_index = t.slot(sname)
        self.absorb(t)
        return t

    def prism(self, pts, a0, a1, slot, plane="yz", bevel=0.0, seg=1, angle=30.0, core=True):
        """A 2D profile (simple polygon, any winding, concave allowed) extruded from depth a0 to a1."""
        pts = clean2d(pts)
        if len(pts) < 3 or abs(area2d(pts)) < 1e-9 or a1 - a0 < 1e-6:
            raise ValueError(f"{self.name}: degenerate prism")
        f3 = PLANES[plane]
        r0 = [self._vert(f3(u, v, a0), core) for u, v in pts]
        r1 = [self._vert(f3(u, v, a1), core) for u, v in pts]
        faces = [self.bm.faces.new(r0), self.bm.faces.new(list(reversed(r1)))]
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((r0[i], r0[j], r1[j], r1[i])))
        return self._closed(faces, slot, bevel, seg, angle)

    def lathe(self, prof, p0, axis, slot, segs=16, phase=0.0, bevel=0.0, angle=30.0, core=True):
        """A solid of revolution: prof is a closed loop of (r, t) points, t along `axis` from p0. r = 0 points are
        poles (one vertex). A loop with an inner radius makes a tube (bore, crown, can)."""
        prof = clean2d(prof)
        p0, a = Vector(p0), Vector(axis).normalized()
        helper = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
        u = helper.cross(a).normalized()
        v = a.cross(u)
        rings = []
        for r, t in prof:
            if r < 1e-7:
                rings.append([self._vert(p0 + a * t, core)])
            else:
                ring = []
                for i in range(segs):
                    ang = phase + 2 * math.pi * i / segs
                    ring.append(self._vert(p0 + a * t + u * (math.cos(ang) * r) + v * (math.sin(ang) * r), core))
                rings.append(ring)
        faces = []
        n = len(rings)
        for k in range(n):
            ra, rb = rings[k], rings[(k + 1) % n]
            if len(ra) == 1 and len(rb) == 1:
                continue
            for i in range(segs):
                j = (i + 1) % segs
                if len(ra) == 1:
                    faces.append(self.bm.faces.new((ra[0], rb[i], rb[j])))
                elif len(rb) == 1:
                    faces.append(self.bm.faces.new((ra[i], ra[j], rb[0])))
                else:
                    faces.append(self.bm.faces.new((ra[i], ra[j], rb[j], rb[i])))
        return self._closed(faces, slot, bevel, 1, angle)

    def tube(self, p0, p1, r_out, r_in, slot, segs=16, chamfer=0.0, phase=0.0, core=True):
        """A tube from p0 to p1 with a visible wall (bore r_in); chamfer breaks the outer and inner arrises."""
        L = (Vector(p1) - Vector(p0)).length
        c = min(chamfer, (r_out - r_in) / 3, L / 4)
        if r_in > 0:
            prof = [(r_in + c, 0), (r_out - c, 0), (r_out, c), (r_out, L - c), (r_out - c, L), (r_in + c, L),
                    (r_in, L - c), (r_in, c)]
        else:
            prof = [(0, 0), (r_out - c, 0), (r_out, c), (r_out, L - c), (r_out - c, L), (0, L)]
        return self.lathe(prof, p0, Vector(p1) - Vector(p0), slot, segs=segs, phase=phase, core=core)

    def rod(self, p0, p1, r, slot, segs=10, chamfer=0.0, core=True):
        return self.tube(p0, p1, r, 0.0, slot, segs=segs, chamfer=chamfer, core=core)

    def sweep(self, path, w, h, slot, plane="yz", closed=False, depth=0.0, bevel=0.0, angle=30.0, core=True):
        """A rectangular section (w along the plane normal, centred on `depth`; h across the path in the plane)
        swept along a 2D polyline: trigger guards, straps, spurs, bent wire."""
        path = clean2d(path)
        f3 = PLANES[plane]
        n = len(path)
        rings = []
        for i in range(n):
            if closed:
                a, b = Vector(path[i - 1]), Vector(path[(i + 1) % n])
            else:
                a, b = Vector(path[max(i - 1, 0)]), Vector(path[min(i + 1, n - 1)])
            d = (b - a).normalized()
            nn = Vector((-d.y, d.x))
            # mitre: keep the section width across a corner
            if 0 < i < n - 1 or closed:
                d0 = (Vector(path[i]) - Vector(path[i - 1])).normalized()
                k = max(0.35, nn.dot(Vector((-d0.y, d0.x))))
                nn = nn / k
            p = Vector(path[i])
            ring = []
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                q = p + nn * (s * h / 2)
                ring.append(self._vert(f3(q.x, q.y, depth + t * w / 2), core))
            rings.append(ring)
        faces = []
        last = n if closed else n - 1
        for k in range(last):
            ra, rb = rings[k], rings[(k + 1) % n]
            for i in range(4):
                j = (i + 1) % 4
                faces.append(self.bm.faces.new((ra[i], ra[j], rb[j], rb[i])))
        if not closed:
            faces.append(self.bm.faces.new(rings[0]))
            faces.append(self.bm.faces.new(list(reversed(rings[-1]))))
        return self._closed(faces, slot, bevel, 1, angle)

    def text(self, body, size, origin, right, up, depth, slot, width=None, resolution=3):
        """Raised lettering (Blender's built-in font, extruded `depth` out of the face) on the plane through `origin`
        spanned by `right` (reading direction) and `up`; it stands out along right x up. Generic markings only."""
        cu = bpy.data.curves.new("txt", "FONT")
        cu.body = body
        cu.size = size
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.extrude = depth / 2
        cu.resolution_u = resolution
        cu.fill_mode = "BOTH"
        ob = bpy.data.objects.new("txt", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        xs = [v.co.x for v in mesh.vertices]
        scale = 1.0
        if width is not None and xs and (max(xs) - min(xs)) > width:
            scale = width / (max(xs) - min(xs))
        o, r, u = Vector(origin), Vector(right).normalized(), Vector(up).normalized()
        nrm = r.cross(u)
        m = self.slot(slot)
        vmap = [self.bm.verts.new(self.stack[-1] @ (o + r * (v.co.x * scale) + u * (v.co.y * scale)
                                                    + nrm * (v.co.z + depth / 2))) for v in mesh.vertices]
        made = []
        for poly in mesh.polygons:
            try:
                f = self.bm.faces.new([vmap[i] for i in poly.vertices])
                f.material_index = m
                made.append(f)
            except ValueError:
                pass
        bmesh.ops.remove_doubles(self.bm, verts=vmap, dist=2e-6)
        live = [v for v in vmap if v.is_valid]
        bmesh.ops.dissolve_degenerate(self.bm, edges=list({e for v in live for e in v.link_edges}), dist=2e-6)
        ev.to_mesh_clear()
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.curves.remove(cu)
        self.parts += 1


class Part(Solid):
    def __init__(self, asm, name, parent=None, pivot=(0, 0, 0), motion=None, alt=None, desc="", explode=(0, 0, 0),
                 union=True):
        super().__init__(f"{asm.key}.{name}", kind="hero", role=desc)
        self.asm = asm
        self.part = name
        self.parent = parent
        self.pivot = Vector(pivot)
        self.motion = motion            # dict(type="translate"|"rotate", axis, travel (m or deg), note)
        self.alt = alt                  # None: in the default build; else the option group it belongs to
        self.desc = desc
        self.explode = Vector(explode)
        self.union = union
        self.cutters = []
        self.after = Solid(f"{self.name}.after")      # added after the boolean: markings, pins, small bits
        self.tris = 0

    def mm(self):
        super().mm()
        self.after.mm()
        return self

    def cutter(self):
        c = Solid(f"{self.name}.cut{len(self.cutters)}")
        if self.unit != 1.0:
            c.mm()
        self.cutters.append(c)
        return c


class Assembly:
    def __init__(self, key, name, weapon_id, klass, reference, notes=()):
        self.key = key                  # short internal key (object names stay unique inside one .blend)
        self.name = name                # SM_ model name, FBX file name, root object name in the FBX
        self.weapon_id = weapon_id
        self.klass = klass
        self.reference = reference      # dict: what real object, and the figures checked
        self.notes = list(notes)
        self.parts = {}
        self.empties = []               # dict(name, loc, parent, fwd, up, info)
        self.root = None
        self.views = {}

    def part(self, name, **kw):
        p = Part(self, name, **kw)
        self.parts[name] = p
        return p

    def empty(self, name, loc, parent=None, fwd=(0, 1, 0), up=(0, 0, 1), info=""):
        self.empties.append(dict(name=name, loc=Vector(loc), parent=parent, fwd=Vector(fwd).normalized(),
                                 up=Vector(up).normalized(), info=info, obj=None))

    # ---- build

    def build(self, collection, materials, log=None):
        self.root = bpy.data.objects.new(f"{self.key}.root", None)
        self.root.empty_display_size = 0.05
        collection.objects.link(self.root)
        for p in self._ordered():
            obj = finish_part(p, collection, materials, log)
            parent = self.parts[p.parent].obj if p.parent else self.root
            ppivot = self.parts[p.parent].pivot if p.parent else Vector((0, 0, 0))
            obj.parent = parent
            obj.location = p.pivot - ppivot
            p.rest = obj.location.copy()
        for e in self.empties:
            ob = bpy.data.objects.new(f"{self.key}.{e['name']}", None)
            ob.empty_display_type = "ARROWS"
            ob.empty_display_size = 0.015
            collection.objects.link(ob)
            par = self.parts[e["parent"]] if e["parent"] else None
            ob.parent = par.obj if par else self.root
            ob.location = e["loc"] - (par.pivot if par else Vector((0, 0, 0)))
            ob.rotation_euler = _basis(e["fwd"], e["up"]).to_euler()
            e["obj"] = ob
        return self.root

    def _ordered(self):
        done, out = set(), []

        def visit(p):
            if p.part in done:
                return
            if p.parent:
                visit(self.parts[p.parent])
            done.add(p.part)
            out.append(p)

        for p in self.parts.values():
            visit(p)
        return out

    def objects(self, include_alt=False, alts=()):
        return [p.obj for p in self.parts.values() if p.alt is None or include_alt or p.alt in alts]

    def configure(self, alts=()):
        """Show the default build plus the option parts named in alts (render only)."""
        hidden = set()
        for p in self.parts.values():
            if p.alt is not None and p.alt not in alts:
                hidden.add(p.part)
            if p.alt is not None and p.alt in alts:
                for q in self.parts.values():
                    if getattr(q, "replaced_by", None) == p.alt:
                        hidden.add(q.part)
        for p in self.parts.values():
            p.obj.hide_render = p.part in hidden or self._under(p, hidden)
        return hidden

    def _under(self, p, hidden):
        while p.parent:
            if p.parent in hidden:
                return True
            p = self.parts[p.parent]
        return False

    def pose(self, state=None, explode=0.0):
        """state: part -> fraction of its travel (0 rest, 1 full). explode moves every part by its explode vector."""
        state = state or {}
        for p in self.parts.values():
            p.obj.location = p.rest.copy()
            p.obj.rotation_euler = (0, 0, 0)
            f = state.get(p.part, 0.0)
            if p.motion and f:
                ax = Vector(p.motion["axis"]).normalized()
                if p.motion["type"] == "translate":
                    p.obj.location = p.rest + ax * (p.motion["travel"] * f)
                else:
                    p.obj.rotation_euler = Matrix.Rotation(math.radians(p.motion["travel"] * f), 3, ax).to_euler()
            if explode:
                p.obj.location = p.obj.location + p.explode * explode
        bpy.context.view_layer.update()

    def set_hidden(self, hidden):
        for p in self.parts.values():
            p.obj.hide_render = p.part in hidden

    def bounds(self, alts=(), skip=()):
        pts = []
        for p in self.parts.values():
            if p.part in skip or p.obj.hide_render:
                continue
            mw = p.obj.matrix_world
            pts += [mw @ v.co for v in p.obj.data.vertices]
        mn = Vector((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts)))
        mx = Vector((max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts)))
        return mn, mx

    def triangles(self, alts=()):
        """Triangles of the default build with the option groups in alts fitted (an option replaces the part whose
        replaced_by names it)."""
        return sum(p.tris for p in self.parts.values()
                   if (p.alt is None and getattr(p, "replaced_by", None) not in alts) or p.alt in alts)

    # ---- export

    def export_fbx(self, folder):
        """One FBX per assembly: the root empty with every part (default and option parts) and every named empty,
        under their plain names (Slide, Mount_Muzzle, ...). Option parts are siblings the game enables per build."""
        import os
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, self.name + ".fbx")
        renamed = []
        for ob in bpy.data.objects:
            if "." not in ob.name and ob.name not in ("Cam",):
                pass
        objs = [self.root] + [p.obj for p in self.parts.values()] + [e["obj"] for e in self.empties]
        for ob, new in [(self.root, self.name)] + [(p.obj, p.part) for p in self.parts.values()] + \
                [(e["obj"], e["name"]) for e in self.empties]:
            clash = bpy.data.objects.get(new)
            if clash is not None and clash is not ob:
                renamed.append((clash, clash.name))
                clash.name = clash.name + ".hold"
            renamed.append((ob, ob.name))
            ob.name = new
        for o in bpy.context.scene.objects:
            o.select_set(False)
        for ob in objs:
            ob.hide_set(False)
            ob.select_set(True)
        bpy.context.view_layer.objects.active = self.root
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
            apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
            axis_forward="Z", axis_up="Y", bake_space_transform=True,
            use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True, use_triangles=False,
            use_custom_props=False, add_leaf_bones=False, bake_anim=False, path_mode="STRIP",
            embed_textures=False, use_metadata=False)
        for ob, old in reversed(renamed):
            ob.name = old
        for ob in objs:
            ob.select_set(False)
        return path


def _basis(fwd, up):
    """Rotation whose local +Y is fwd and +Z is up (Unity: +Z forward, +Y up)."""
    y = Vector(fwd).normalized()
    x = y.cross(Vector(up)).normalized()
    z = x.cross(y)
    return Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z)))


def _to_object(model, collection, materials, name):
    mesh = bpy.data.meshes.new(name)
    model.bm.to_mesh(mesh)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    for s in model.slots:
        mesh.materials.append(materials[s])
    return obj


def finish_part(p, collection, materials, log=None):
    """bmesh -> object: exact boolean (self union, minus cutters), triangulation, sharp edges, box UVs in metres,
    weighted normals; origin moved onto the pivot."""
    obj = _to_object(p, collection, materials, p.name)
    if p.cutters or p.union:
        cc = bpy.data.collections.new(p.name + ".cutters")
        bpy.context.scene.collection.children.link(cc)
        cutters = []
        for i, c in enumerate(p.cutters):
            co = _to_object(c, cc, materials, f"{p.name}.cut{i}") if c.slots or len(c.bm.faces) else None
            if co is not None:
                cutters.append(co)
        if not cutters:
            # self union only: a tiny solid well away from the part
            dummy = Solid(p.name + ".dummy")
            dummy.box((5.0, 5.0, 5.0), (5.001, 5.001, 5.001), "Plastic_Dark")
            cutters.append(_to_object(dummy, cc, materials, p.name + ".dummy"))
        for co in cutters:
            co.hide_render = True
            co.hide_set(True)
        mod = obj.modifiers.new("Cut", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.operand_type = "COLLECTION"
        mod.collection = cc
        mod.solver = "EXACT"
        mod.use_self = True
        mod.use_hole_tolerant = True
        try:
            mod.material_mode = "TRANSFER"
        except Exception:
            pass
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        if len(new.polygons) >= 4:
            old = obj.data
            obj.modifiers.clear()
            obj.data = new
            bpy.data.meshes.remove(old)
        else:
            obj.modifiers.clear()
            bpy.data.meshes.remove(new)
            if log:
                log(f"  boolean failed on {p.name}; kept the uncut union")
        for co in cutters:
            m = co.data
            bpy.data.objects.remove(co, do_unlink=True)
            bpy.data.meshes.remove(m)
        bpy.data.collections.remove(cc)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-6)
    if len(p.after.bm.faces):
        names = [m.name for m in obj.data.materials]
        nf = len(bm.faces)
        tmp = bpy.data.meshes.new("tmp_after")
        p.after.bm.to_mesh(tmp)
        bm.from_mesh(tmp)
        bm.faces.ensure_lookup_table()
        for f in list(bm.faces)[nf:]:
            s = p.after.slots[f.material_index]
            if s not in names:
                obj.data.materials.append(materials[s])
                names.append(s)
            f.material_index = names.index(s)
        bpy.data.meshes.remove(tmp)
    bad = [f for f in bm.faces if f.calc_area() < 1e-10]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES_ONLY")
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.normal_update()
    sharp = math.radians(SHARP_ANGLE)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < sharp
    for f in bm.faces:
        f.smooth = True
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    scale = TEXEL_PX_PER_M["hero"] / TEXTURE_PX
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for loop in f.loops:
            c = loop.vert.co
            if ax == 0:
                u, v = c.y * (1 if n.x > 0 else -1), c.z
            elif ax == 1:
                u, v = c.x * (-1 if n.y > 0 else 1), c.z
            else:
                u, v = c.x, c.y * (1 if n.z > 0 else -1)
            loop[uv].uv = (u * scale, v * scale)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    p.degenerate_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    p.open_edges = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    p.nonmanifold_edges = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bm.transform(Matrix.Translation(-p.pivot))
    bm.to_mesh(obj.data)
    bm.free()
    mod = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    mod.mode = "FACE_AREA"
    mod.keep_sharp = True
    mod.weight = 50
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    p.obj = obj
    p.tris = sum(len(q.vertices) - 2 for q in obj.data.polygons)
    p.slots_used = sorted({obj.data.materials[q.material_index].name for q in obj.data.polygons
                           if q.material_index < len(obj.data.materials)})
    return obj


def budget(kind="hero"):
    return BUDGET[kind]
