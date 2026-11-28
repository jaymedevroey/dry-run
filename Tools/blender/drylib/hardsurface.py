"""Hard-surface parts built twice from one construction: a high poly (bake source) and a low poly (game mesh).

Added for BatchW1_Firearms round 4 (Art/Blender/BatchW1_Firearms/METHOD.md). Additive: nothing in rig.py, geo.py or
the other modules changes behaviour.

A part is one construction function `build(c)` that writes into a Construction `c`:
    c.S        rig.Solid in millimetres: the union of the part's bodies (prism, lathe, sweep, box, loft)
    c.cut()    a new cutter Solid; every cutter is subtracted with Blender's exact boolean (ports, bores, slots,
               serrations, pockets, pin holes)
    c.after    a Solid joined after the boolean without a union (inlays, lettering, flush pins on the high only)
    c.hi       True on the high-poly pass; c.n(hi, lo) picks a value per pass (segments, detail on or off)
The same function is run once per level, so the low poly cannot drift from the high poly: it is the same bodies
with fewer segments and without the cuts that only the normal map carries.

High-poly finishing, by material class (what the real part is made of decides the edge):
    finish_machined(obj, width_mm)  bevel modifier on every edge sharper than 30 degrees: machined steel, 0.3 to
                                    0.8 mm, 3 segments, harden normals
    finish_moulded(obj, voxel_mm)   voxel remesh plus Laplacian smoothing: moulded polymer, every edge and every
                                    junction between bodies gets the same soft radius (about 2 to 3 voxels)
    displace(obj, fn)               true displacement of the dense high poly along its normals (grip texture,
                                    moulding lines), fn(points_mm, normals) -> heights_mm
Low-poly finishing: finish_low(obj) welds, removes slivers and triangulates (the bake and the game must see the same
triangles: MikkTSpace tangents differ between a quad and its two triangles).
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from .rig import Solid, _to_object, arc, circle, clean2d, rrect, smooth2d  # noqa: F401 (re-exported for builders)

HI, LO = "hi", "lo"


# ------------------------------------------------------------------ first-person segment rules (round 5)
# Anything a first-person weapon shows is drawn at about 3.5 px per mm (55 deg viewmodel field, eye 0.30 m behind the
# rear sight, 1080 px high): a facet whose chord stands more than SAGITTA_MM off the true curve starts to show in a
# silhouette or a highlight. Every circle and every curved outline of a Construction is checked against it, at both
# levels; a violation fails the build (SegmentRuleError) with the part, the primitive and the count it needs.
# The low poly may stand 0.08 mm off (0.28 px at 3.5 px/mm: no visible facet in a silhouette; the normal map carries
# the shading); the high poly, which the normal map is baked from, 0.03 mm.
SAGITTA_MM = 0.08
SAGITTA_HI_MM = 0.03
CORNER_DEG = 40.0          # a vertex turning more than this is a designed corner, not a sampled curve


class SegmentRuleError(ValueError):
    pass


def min_segments(d_mm):
    """Floor by size: 24 for any circle of 8 mm or more, 16 for smaller holes, pins and screws."""
    return 24 if d_mm >= 8.0 else 16


def arc_segments(r_mm, sweep_deg=360.0, sagitta=SAGITTA_MM):
    """Segments an arc of radius r needs so no chord stands more than `sagitta` off the circle."""
    if r_mm <= sagitta:
        return 1
    step = 2.0 * math.acos(1.0 - sagitta / r_mm)
    return max(1, int(math.ceil(math.radians(sweep_deg) / step)))


def circle_segments(d_mm, mult=4):
    """Segments for a full circle of diameter d: the size floor or the sagitta rule, whichever is more, rounded up to
    a multiple of `mult` (quadrants stay symmetric)."""
    n = max(min_segments(d_mm), arc_segments(d_mm / 2.0))
    return int(math.ceil(n / mult) * mult)


def outline_faults(pts, closed=True, sagitta=SAGITTA_MM):
    """Vertices of a 2D or 3D polyline that sample a curve too coarsely: the vertex turns between 3 and CORNER_DEG
    degrees, a neighbour turns the same way (a run of bends is a curve; one bend is a soft corner), and the chord
    sagitta L * theta / 8 (L the shorter of its two segments) exceeds `sagitta`. Returns [(index, sagitta_mm)]."""
    P = [Vector(tuple(p) + ((0.0,) if len(p) == 2 else ())) for p in pts]
    n = len(P)
    if n < 3:
        return []
    turn, sgn, lens = [0.0] * n, [0] * n, [0.0] * n
    rng = range(n) if closed else range(1, n - 1)
    ref = None
    for i in rng:
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        u, v = b - a, c - b
        if u.length < 1e-9 or v.length < 1e-9:
            continue
        ang = u.angle(v)
        turn[i] = math.degrees(ang)
        cr = u.cross(v)
        if ref is None and cr.length > 1e-12:
            ref = cr.normalized()
        sgn[i] = (1 if ref is None or cr.dot(ref) >= 0 else -1) if cr.length > 1e-12 else 0
        lens[i] = min(u.length, v.length)       # the shorter chord: a tangent point next to a long flat is no fault
    out = []
    for i in rng:
        if not 3.0 < turn[i] < CORNER_DEG:
            continue
        nb = [j % n for j in (i - 1, i + 1) if closed or 0 < j < n - 1]
        if not any(3.0 < turn[j] < CORNER_DEG and sgn[j] == sgn[i] for j in nb):
            continue
        s = lens[i] * math.radians(turn[i]) / 8.0
        if s > sagitta:
            out.append((i, round(s, 3)))
    return out


def fair(pts, closed=True, passes=None, corner_deg=CORNER_DEG, sagitta=SAGITTA_HI_MM):
    """Chaikin corner cutting of the curved runs of an outline until outline_faults is empty (at most 6 passes):
    every soft vertex is replaced by two points a quarter of its shorter edge away from it; vertices turning
    corner_deg or more (and the ends of an open outline) stay where they are. For outlines drawn as control points."""
    pts = [tuple(float(x) for x in p) for p in pts]
    dim = len(pts[0])
    for _ in range(passes or 6):
        if passes is None and not outline_faults(pts, closed, sagitta):
            break
        n = len(pts)
        V = [Vector(p + (0.0,) * (3 - dim)) for p in pts]
        out = []
        for i in range(n):
            a, b, c = V[i - 1], V[i], V[(i + 1) % n]
            if (not closed and i in (0, n - 1)) or (b - a).length < 1e-9 or (c - b).length < 1e-9:
                out.append(pts[i])
                continue
            turn = math.degrees((b - a).angle(c - b))
            if turn >= corner_deg:
                out.append(pts[i])
                continue
            if turn < 0.5:                  # a point on a straight run: drop it (no extra faces on a flat)
                continue
            # cut a quarter of the SHORTER edge on both sides: a soft vertex next to a long flat stays local
            d = 0.25 * min((b - a).length, (c - b).length)
            out.append(tuple((b + (a - b).normalized() * d)[:dim]))
            out.append(tuple((b + (c - b).normalized() * d)[:dim]))
        pts = out
    return pts


class RuleSolid(Solid):
    """rig.Solid that checks every circle and curved outline against the first-person segment rules."""

    def _rule(self, what, msg):
        log = getattr(self, "violations", None)
        if log is not None:
            log.append(f"{self.name}: {what}: {msg}")

    def _segs(self, what, d_mm, segs):
        need = circle_segments(d_mm)
        if segs < need:
            self._rule(what, f"diameter {d_mm:.2f} mm with {segs} segments, needs {need}")

    def _outline(self, what, pts, closed=True):
        f = outline_faults(pts, closed, getattr(self, "sagitta", SAGITTA_MM))
        if f:
            worst = max(f, key=lambda t: t[1])
            self._rule(what, f"{len(f)} curve vertices too coarse (worst sagitta {worst[1]} mm at vertex "
                             f"{worst[0]} of {len(pts)}); draw the curve with arc_segments or HS.fair")

    def tube(self, p0, p1, r_out, r_in, slot, segs=16, **kw):
        self._segs("tube", 2 * r_out, segs)
        return super().tube(p0, p1, r_out, r_in, slot, segs=segs, **kw)

    def lathe(self, prof, p0, axis, slot, segs=16, **kw):
        self._segs("lathe", 2 * max(abs(p[0]) for p in prof), segs)
        self._outline("lathe profile", prof, closed=True)
        return super().lathe(prof, p0, axis, slot, segs=segs, **kw)

    def prism(self, pts, a0, a1, slot, **kw):
        self._outline("prism outline", pts, closed=True)
        return super().prism(pts, a0, a1, slot, **kw)

    def sweep(self, path, w, h, slot, **kw):
        self._outline("sweep path", path, closed=kw.get("closed", False))
        return super().sweep(path, w, h, slot, **kw)


class Construction:
    def __init__(self, name, lvl, rules=True):
        self.name = name
        self.lvl = lvl
        self.rules = rules
        self.violations = []
        self.S = self._solid(name)
        self.after = self._solid(name + ".after")
        self.cutters = []

    def _solid(self, name):
        s = (RuleSolid if self.rules else Solid)(name).mm()
        s.violations = self.violations
        s.sagitta = SAGITTA_HI_MM if self.lvl == HI else SAGITTA_MM
        return s

    @property
    def hi(self):
        return self.lvl == HI

    def n(self, hi, lo):
        return hi if self.lvl == HI else lo

    @property
    def sagitta(self):
        return SAGITTA_HI_MM if self.lvl == HI else SAGITTA_MM

    def seg(self, d_mm, mult=4):
        """Segments for a full circle of diameter d at this level (size floor, sagitta rule)."""
        n = max(circle_segments(d_mm, mult), arc_segments(d_mm / 2.0, 360.0, self.sagitta))
        return int(math.ceil(n / mult) * mult)

    def arcn(self, r_mm, sweep_deg=90.0, least=2):
        """Segments for an arc of radius r and the given sweep at this level."""
        return max(least, arc_segments(r_mm, sweep_deg, self.sagitta))

    def fair(self, pts, closed=True):
        return fair(pts, closed, sagitta=self.sagitta * 0.9)

    def cut(self):
        c = self._solid(f"{self.name}.cut{len(self.cutters)}")
        self.cutters.append(c)
        return c


# ------------------------------------------------------------------ extra primitives

def loft(S, rings, slot, caps=True):
    """A closed solid through rings of equal vertex count (lists of (x, y, z) in the Solid's units, here mm): a grip
    from its real cross-sections, a tapered barrel, a magazine body. Caps are n-gons (triangulated later)."""
    n = len(rings[0])
    if any(len(r) != n for r in rings):
        raise ValueError(f"{S.name}: loft rings differ in vertex count")
    if isinstance(S, RuleSolid):
        for k, r in enumerate(rings):
            S._outline(f"loft ring {k}", r, closed=True)
        if len(rings) > 2:
            for i in range(n):
                S._outline(f"loft rail {i}", [r[i] for r in rings], closed=False)
    vs = [[S._vert(p, True) for p in r] for r in rings]
    faces = []
    for k in range(len(vs) - 1):
        a, b = vs[k], vs[k + 1]
        for i in range(n):
            j = (i + 1) % n
            faces.append(S.bm.faces.new((a[i], a[j], b[j], b[i])))
    if caps:
        faces.append(S.bm.faces.new(list(reversed(vs[0]))))
        faces.append(S.bm.faces.new(vs[-1]))
    return S._closed(faces, slot, 0.0, 1, 30.0)


def ring_in_frame(pts2d, origin, ax_u, ax_v):
    """2D section points (u, v) placed on the plane through origin spanned by ax_u, ax_v (3D, mm)."""
    o, u, v = Vector(origin), Vector(ax_u), Vector(ax_v)
    return [tuple(o + u * p[0] + v * p[1]) for p in pts2d]


def resample_closed(pts, n):
    """n points evenly spaced by arc length round a closed 2D polyline (lofts need equal counts)."""
    pts = [Vector(p) for p in pts]
    seg = [(pts[(i + 1) % len(pts)] - pts[i]).length for i in range(len(pts))]
    total = sum(seg)
    out, acc, i = [], 0.0, 0
    for k in range(n):
        target = total * k / n
        while acc + seg[i] < target - 1e-12:
            acc += seg[i]
            i += 1
        t = (target - acc) / seg[i] if seg[i] > 0 else 0.0
        p = pts[i].lerp(pts[(i + 1) % len(pts)], t)
        out.append((p.x, p.y))
    return out


def helix(S, p0, axis, r, pitch, length, wire_w, wire_h, slot, segs=12):
    """A flat-wire coil spring (rectangular wire wire_w along the axis, wire_h radial), real geometry."""
    p0, a = Vector(p0), Vector(axis).normalized()
    helper = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    u = helper.cross(a).normalized()
    v = a.cross(u)
    turns = length / pitch
    steps = max(8, int(turns * segs))
    rings = []
    for k in range(steps + 1):
        th = 2 * math.pi * turns * k / steps
        c = p0 + a * (length * k / steps)
        radial = u * math.cos(th) + v * math.sin(th)
        ring = []
        for dr, da in ((-wire_h / 2, -wire_w / 2), (wire_h / 2, -wire_w / 2), (wire_h / 2, wire_w / 2),
                       (-wire_h / 2, wire_w / 2)):
            ring.append(tuple(c + radial * (r + dr) + a * da))
        rings.append(ring)
    return loft(S, rings, slot)


# ------------------------------------------------------------------ construction -> object

def realise(c, coll, materials, name=None, log=None):
    """Run the exact boolean of a Construction: union of c.S (self intersection resolved) minus every cutter, then
    c.after joined. Returns a mesh object in metres in the assembly frame (origin at the assembly origin)."""
    name = name or c.name
    if c.violations:
        raise SegmentRuleError(f"{name} ({c.lvl}): first-person segment rules:\n  " + "\n  ".join(c.violations))
    obj = _to_object(c.S, coll, materials, name)
    cc = bpy.data.collections.new(name + ".cutters")
    bpy.context.scene.collection.children.link(cc)
    cut_objs = [_to_object(k, cc, materials, f"{name}.cut{i}") for i, k in enumerate(c.cutters) if len(k.bm.faces)]
    if not cut_objs:
        d = Solid(name + ".dummy")
        d.box((5.0, 5.0, 5.0), (5.001, 5.001, 5.001), c.S.slots[0])
        cut_objs.append(_to_object(d, cc, materials, name + ".dummy"))
    for co in cut_objs:
        co.hide_render = True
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
    old = obj.data
    obj.modifiers.clear()
    if len(new.polygons) >= 4:
        obj.data = new
        bpy.data.meshes.remove(old)
    else:
        bpy.data.meshes.remove(new)
        if log:
            log(f"  boolean failed on {name}; kept the uncut union")
    for co in cut_objs:
        m = co.data
        bpy.data.objects.remove(co, do_unlink=True)
        bpy.data.meshes.remove(m)
    bpy.data.collections.remove(cc)
    if len(c.after.bm.faces):
        join_solid(obj, c.after, materials)
    weld(obj)
    return obj


def join_solid(obj, solid, materials):
    names = [m.name for m in obj.data.materials]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    nf = len(bm.faces)
    tmp = bpy.data.meshes.new("tmp_join")
    solid.bm.to_mesh(tmp)
    bm.from_mesh(tmp)
    bm.faces.ensure_lookup_table()
    for f in list(bm.faces)[nf:]:
        s = solid.slots[f.material_index]
        if s not in names:
            obj.data.materials.append(materials[s])
            names.append(s)
        f.material_index = names.index(s)
    bm.to_mesh(obj.data)
    bm.free()
    bpy.data.meshes.remove(tmp)


def join_objects(target, others):
    """Join mesh objects into target (materials merged by name)."""
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in [target] + list(others):
        o.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.join()
    return target


def weld(obj, dist=1e-6):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-6)
    bad = [f for f in bm.faces if f.calc_area() < 1e-11]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES_ONLY")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()


def _apply(obj, mod):
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.object.modifier_apply(modifier=mod.name)


# ------------------------------------------------------------------ high-poly finishing

def finish_machined(obj, width_mm=0.5, segments=3, angle=30.0, log=None):
    """Every edge sharper than `angle` gets a round of width_mm (machined steel edge break). Falls back to a fine
    remesh if the bevel leaves open or non-manifold edges (reported)."""
    before = faults(obj)
    # merge the coplanar triangles a boolean leaves on a flat into one n-gon first: weighted normals then see the
    # whole flat's area, not slivers (slivers let the round's normals bleed into the flat as diamond shading)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.5), use_dissolve_boundaries=False, verts=bm.verts,
                             edges=bm.edges, delimit={"MATERIAL"})
    bm.to_mesh(obj.data)
    bm.free()
    keep = obj.data.copy()
    mod = obj.modifiers.new("EdgeBreak", "BEVEL")
    mod.width = width_mm * 0.001
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle)
    mod.profile = 0.5
    mod.use_clamp_overlap = True
    mod.loop_slide = True
    mod.harden_normals = False
    mod.miter_outer = "MITER_ARC"
    _apply(obj, mod)
    weld(obj)
    after = faults(obj)
    ok = after["open_edges"] <= before["open_edges"] and after["nonmanifold_edges"] <= before["nonmanifold_edges"]
    if not ok:
        if log:
            log(f"  bevel on {obj.name} left faults {after} (before {before}); remeshing instead")
        old = obj.data
        obj.data = keep
        bpy.data.meshes.remove(old)
        src = obj.data.copy()
        finish_moulded(obj, voxel_mm=max(0.06, width_mm / 5), iterations=2, factor=0.4)
        transfer_slots(obj, src)
        bpy.data.meshes.remove(src)
        return {"method": "remesh_fallback", "faults": faults(obj)}
    bpy.data.meshes.remove(keep)
    for p in obj.data.polygons:
        p.use_smooth = True
    # flats stay flat, the rounds carry the blend: face-area weighted normals over the whole high poly
    wn = obj.modifiers.new("Weighted", "WEIGHTED_NORMAL")
    wn.mode = "FACE_AREA"
    wn.weight = 100
    wn.keep_sharp = False
    _apply(obj, wn)
    traced = flat_normal_check(obj)          # the diamond shading of round 4, measured before the fix
    flat = flatten_planar_normals(obj)
    chk = flat_normal_check(obj)
    if chk["max_dev_deg"] > FLAT_NORMAL_TOL_DEG:
        raise FlatNormalError(f"{obj.name}: shading normals on a planar region deviate {chk['max_dev_deg']} deg "
                              f"(limit {FLAT_NORMAL_TOL_DEG}): {chk}")
    return {"method": "bevel", "width_mm": width_mm, "segments": segments, "faults": after,
            "planar_regions": flat, "flat_normal_before_deg": traced["max_dev_deg"], "flat_normal_check": chk}


# ------------------------------------------------------------------ flat-normal rule (METHOD 0.6)

FLAT_NORMAL_TOL_DEG = 1.0


class FlatNormalError(ValueError):
    pass


def planar_regions(obj, tol_deg=0.5, min_width_mm=1.0):
    """Connected faces within tol_deg of their region's seed normal; kept when the region's width (2 area /
    perimeter) is at least min_width_mm (a flat, not the strip of a round). Returns [(face indices, normal)]."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    tol = math.radians(tol_deg)
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen or f.calc_area() <= 0:
            continue
        n0 = f.normal.copy()
        grp, stack = [f], [f]
        seen.add(f.index)
        while stack:
            g = stack.pop()
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and h.normal.length > 0 and h.normal.angle(n0, 1.0) < tol:
                        seen.add(h.index)
                        grp.append(h)
                        stack.append(h)
        ids = {g.index for g in grp}
        area = sum(g.calc_area() for g in grp) * 1e6
        per = 0.0
        for g in grp:
            for e in g.edges:
                if sum(1 for h in e.link_faces if h.index in ids) == 1:
                    per += e.calc_length() * 1000.0
        if per > 0 and 2 * area / per >= min_width_mm:
            nrm = sum((g.normal * g.calc_area() for g in grp), n0 * 0.0).normalized()
            out.append((sorted(ids), tuple(nrm)))
    bm.free()
    return out


def flatten_planar_normals(obj, tol_deg=0.5, min_width_mm=1.0):
    """Set the custom shading normal of every corner of a planar region to the region normal (after the weighted
    normals of the bevel): a flat shades flat, whatever slivers a boolean left in it."""
    me = obj.data
    regions = planar_regions(obj, tol_deg, min_width_mm)
    cn = [tuple(c.vector) for c in me.corner_normals]
    for ids, nrm in regions:
        for fi in ids:
            for li in me.polygons[fi].loop_indices:
                cn[li] = nrm
    me.normals_split_custom_set(cn)
    me.update()
    return {"regions": len(regions), "faces": sum(len(r[0]) for r in regions)}


def flat_normal_check(obj, tol_deg=0.5, min_width_mm=1.0):
    """Largest angle between a corner's shading normal and its planar region's normal (degrees)."""
    me = obj.data
    worst, n = 0.0, 0
    cn = me.corner_normals
    for ids, nrm in planar_regions(obj, tol_deg, min_width_mm):
        v = Vector(nrm)
        for fi in ids:
            for li in me.polygons[fi].loop_indices:
                worst = max(worst, math.degrees(Vector(cn[li].vector).angle(v, 0.0)))
                n += 1
    return {"max_dev_deg": round(worst, 3), "corners_checked": n}


def finish_moulded(obj, voxel_mm=0.2, iterations=5, factor=0.5):
    """Voxel remesh and smooth: one soft radius on every edge and every junction of a moulded part. Material slots
    are lost by the remesh; assign them afterwards by position (assign_slots)."""
    mats = [m for m in obj.data.materials]
    mod = obj.modifiers.new("Remesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel_mm * 0.001
    mod.adaptivity = 0.0
    mod.use_smooth_shade = True
    _apply(obj, mod)
    if iterations:
        sm = obj.modifiers.new("Soften", "SMOOTH")
        sm.factor = factor
        sm.iterations = iterations
        _apply(obj, sm)
    obj.data.materials.clear()
    for m in mats:
        obj.data.materials.append(m)
    for p in obj.data.polygons:
        p.use_smooth = True
    return {"method": "remesh", "voxel_mm": voxel_mm, "smooth": [iterations, factor], "faults": faults(obj)}


def transfer_slots(obj, src_mesh):
    """Material index per face from the nearest face of src_mesh (a copy taken before a remesh)."""
    from mathutils.bvhtree import BVHTree
    verts = [v.co for v in src_mesh.vertices]
    polys = [tuple(p.vertices) for p in src_mesh.polygons]
    mi = [p.material_index for p in src_mesh.polygons]
    tree = BVHTree.FromPolygons(verts, polys)
    me = obj.data
    n = len(me.polygons)
    c = np.empty(n * 3)
    me.polygons.foreach_get("center", c)
    c = c.reshape(n, 3)
    idx = np.zeros(n, dtype=np.int32)
    for k in range(n):
        hit = tree.find_nearest(Vector(c[k]))
        if hit[2] is not None:
            idx[k] = mi[hit[2]]
    me.polygons.foreach_set("material_index", idx)
    me.update()


def vertex_arrays(obj):
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co)
    me.update()
    nr = np.empty(n * 3, dtype=np.float64)
    me.vertices.foreach_get("normal", nr)
    return co.reshape(n, 3) * 1000.0, nr.reshape(n, 3)


def displace(obj, fn):
    """Move every vertex along its normal by fn(points_mm (n, 3), normals (n, 3)) -> heights in mm."""
    co, nr = vertex_arrays(obj)
    h = np.asarray(fn(co, nr), dtype=np.float64)
    new = (co + nr * h[:, None]) / 1000.0
    obj.data.vertices.foreach_set("co", new.ravel())
    obj.data.update()
    return {"displaced_vertices": int((np.abs(h) > 1e-4).sum()), "max_mm": round(float(np.abs(h).max()), 3)}


def assign_slots(obj, fn, materials):
    """Material slot per face from fn(centres_mm (n, 3), normals (n, 3)) -> list of slot names."""
    me = obj.data
    n = len(me.polygons)
    c = np.empty(n * 3)
    me.polygons.foreach_get("center", c)
    nr = np.empty(n * 3)
    me.polygons.foreach_get("normal", nr)
    names = fn(c.reshape(n, 3) * 1000.0, nr.reshape(n, 3))
    have = [m.name for m in me.materials]
    idx = np.empty(n, dtype=np.int32)
    for k, s in enumerate(names):
        if s not in have:
            me.materials.append(materials[s])
            have.append(s)
        idx[k] = have.index(s)
    me.polygons.foreach_set("material_index", idx)
    me.update()


# ------------------------------------------------------------------ low-poly finishing and checks

def finish_low(obj):
    weld(obj, 1e-6)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bad = [f for f in bm.faces if f.calc_area() < 1e-11]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES_ONLY")
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    for f in bm.faces:
        f.smooth = True
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    return faults(obj)


def faults(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    r = {"open_edges": sum(1 for e in bm.edges if len(e.link_faces) < 2),
         "nonmanifold_edges": sum(1 for e in bm.edges if len(e.link_faces) > 2),
         "degenerate_faces": sum(1 for f in bm.faces if f.calc_area() < 1e-11),
         "loose_vertices": sum(1 for v in bm.verts if not v.link_faces),
         "triangles": sum(len(f.verts) - 2 for f in bm.faces)}
    bm.free()
    return r


def set_pivot(obj, pivot_m):
    """Move the mesh so the object origin is the pivot (metres, assembly frame); location = pivot."""
    obj.data.transform(Matrix.Translation(-Vector(pivot_m)))
    obj.location = Vector(pivot_m)


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def decimate_copy(obj, ratio, name, coll):
    """LOD copy: collapse decimation to `ratio` of the triangles, triangulated, same materials and UVs."""
    me = obj.data.copy()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.matrix_world = obj.matrix_world.copy()
    mod = o.modifiers.new("Dec", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    _apply(o, mod)
    finish_low(o)
    return o
