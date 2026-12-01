"""Rigged models: a root empty with parts (one mesh each, pivot where the real part turns or slides) and named empties.

Added for Batch04_SecurityFittings (new module; nothing else in drylib changes). The scheme is Batch08's
(`Art/Blender/Batch08_ToolsGear/common.py`), moved here in a generic form so a batch of devices can use it without
importing another batch's script: parts are authored in the model frame (`part.model_frame()`), every part keeps its
own pivot, the export keeps the hierarchy (no `bake_space_transform`, the axis conversion sits on the root), LOD1 and
LOD2 are single static meshes, and a `Wear` vertex colour (R chips and scuffs, G hand polish, B dust, A 1 - worn
through) carries the wear the Unity shader `DryRun/Wear Lit` reads.

Model frame (Blender, metres): x right as built, +y the device's front (out of the wall, or Unity forward), +z up.
Unity reads Blender (x, y, z) as (x, z, y).
"""

import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import export as X
from . import geo


class Part(geo.Model):
    def __init__(self, rig, name, parent=None, loc=(0, 0, 0), rot3=None, motion=None, hidden=False, note="",
                 emitter=None):
        super().__init__(f"{rig.tag}_{name}", kind=rig.kind, role=note)
        self.rig = rig
        self.short = name
        self.parent_part = parent
        self.loc = Vector(loc)
        self.rot3 = rot3 if rot3 is not None else Matrix.Identity(3)
        self.motion = motion
        self.hidden = hidden
        self.emitter = emitter              # dict(slot, state, practical) for a part the game switches
        local = Matrix.Translation(self.loc) @ self.rot3.to_4x4()
        self.root_matrix = (parent.root_matrix @ local) if parent is not None else local

    def model_frame(self):
        """Author the following geometry in model coordinates; pop() when done."""
        self.push(self.root_matrix.inverted())


class Rig:
    def __init__(self, name, tag, role, kind="prop", reference=None, front=(0, 1, 0)):
        self.name = name
        self.tag = tag
        self.role = role
        self.kind = kind
        self.reference = reference or []
        self.parts = []
        self.empties = []
        self.front = Vector(front)
        self.root = None
        self.notes = []
        self.states = {}                     # state name -> dict(description, pose callable(rig), emit {part: on})
        self.wear = None                     # callable(part_short, p_model, n_model, convex, up) -> (r, g, b[, a])
        self.lods = False
        self.export_mode = None
        self.placements = []                 # dict(instance, unity_position, unity_yaw, replaces, note)
        self.footprint = None                # ((x0, y0, z0), (x1, y1, z1)) model frame, the builder box if any
        self.builder = ""
        self.checks = {}

    def part(self, name, **kw):
        p = Part(self, name, **kw)
        self.parts.append(p)
        return p

    def get(self, short):
        return next(p for p in self.parts if p.short == short)

    def empty(self, name, loc, parent=None, rot3=None, note=""):
        pm = parent.root_matrix if parent is not None else Matrix.Identity(4)
        r3 = rot3 if rot3 is not None else Matrix.Identity(3)
        local = pm.inverted() @ (Matrix.Translation(Vector(loc)) @ r3.to_4x4())
        self.empties.append(dict(name=name, local=local, parent=parent, note=note, model_loc=Vector(loc)))


def clean(p):
    """Collapse zero-length edges and faces under 0.01 mm2 (clamped bevels, lettering) before finishing."""
    bmesh.ops.dissolve_degenerate(p.bm, edges=list(p.bm.edges), dist=1e-6)
    ngons = [f for f in p.bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(p.bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    for _ in range(6):
        p.bm.faces.ensure_lookup_table()
        small = [f for f in p.bm.faces if f.calc_area() < 1e-8]
        if not small:
            break
        edges = {min(f.edges, key=lambda e: e.calc_length()) for f in small if f.is_valid}
        bmesh.ops.collapse(p.bm, edges=[e for e in edges if e.is_valid], uvs=False)


def realize(rig, coll, materials):
    root = bpy.data.objects.new(rig.name, None)
    root.empty_display_size = 0.05
    coll.objects.link(root)
    for p in rig.parts:
        clean(p)
        X.finish(p, coll, materials)
    for p in rig.parts:
        apply_wear(rig, p)
    for p in rig.parts:
        o = p.obj
        o.parent = p.parent_part.obj if p.parent_part is not None else root
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Translation(p.loc) @ p.rot3.to_4x4()
        o.hide_render = p.hidden
        p.rest = o.matrix_basis.copy()
    for e in rig.empties:
        eo = bpy.data.objects.new(f"{rig.tag}__{e['name']}", None)
        eo.empty_display_type = "ARROWS"
        eo.empty_display_size = 0.02
        coll.objects.link(eo)
        eo.parent = e["parent"].obj if e["parent"] is not None else root
        eo.matrix_parent_inverse = Matrix.Identity(4)
        eo.matrix_basis = e["local"]
        e["obj"] = eo
    rig.root = root
    return root


def apply_wear(rig, p):
    me = p.obj.data
    attr = me.color_attributes.new("Wear", "BYTE_COLOR", "POINT")
    me.color_attributes.active_color = attr
    try:
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception:
        pass
    if rig.wear is None:
        for d in attr.data:
            d.color = (0.0, 0.0, 0.0, 1.0)
        return
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    conv = [0.0] * len(bm.verts)
    for e in bm.edges:
        if len(e.link_faces) != 2:
            continue
        a = e.calc_face_angle_signed(0.0)
        if a > 0:
            for v in e.verts:
                conv[v.index] = max(conv[v.index], min(1.0, a / 1.2))
    rm = p.root_matrix
    r3 = rm.to_3x3()
    vals = []
    for v in bm.verts:
        # the area-weighted facing of the faces round the vertex (model frame): a top face's corners see about 1, a side
        # face's corners about 0 even where a small chamfer or cap looks up, so dust stays on what looks up
        fs = list(v.link_faces)
        area = sum(f.calc_area() for f in fs) or 1.0
        up = sum((r3 @ f.normal).normalized().z * f.calc_area() for f in fs) / area
        vals.append(rig.wear(p.short, rm @ v.co, (r3 @ v.normal).normalized(), conv[v.index], up))
    bm.free()
    for d, v in zip(attr.data, vals):
        a = 1.0 - (v[3] if len(v) > 3 else 0.0)
        d.color = tuple(max(0.0, min(1.0, c)) for c in (v[0], v[1], v[2], a))


def hash01(p, s=1.0):
    x = math.sin(p[0] * 127.1 * s + p[1] * 311.7 * s + p[2] * 74.7 * s) * 43758.5453
    return x - math.floor(x)


def zone(p, c, r, soft=0.5):
    d = (Vector(p) - Vector(c)).length
    if d <= r:
        return 1.0
    return max(0.0, 1.0 - (d - r) / max(1e-6, soft * r))


def reset(rig):
    for p in rig.parts:
        p.obj.matrix_basis = p.rest.copy()
        p.obj.hide_render = p.hidden


def move(part, translate=(0, 0, 0), axis=None, deg=0.0):
    m = part.rest.copy()
    if axis is not None and deg:
        m = m @ Matrix.Rotation(math.radians(deg), 4, Vector(axis))
    part.obj.matrix_basis = Matrix.Translation(Vector(translate)) @ m


def descendants(obj):
    out = [obj]
    for c in obj.children:
        out += descendants(c)
    return out


def meshes(rig, visible_only=True):
    return [o for o in descendants(rig.root) if o.type == "MESH" and (not visible_only or not o.hide_render)]


def bounds(objs, inv=None):
    pts = []
    for o in objs:
        mw = o.matrix_world if inv is None else inv @ o.matrix_world
        pts += [mw @ v.co for v in o.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def tris(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


FBX_AXES = dict(axis_forward="Z", axis_up="Y")


def _fbx(path, bake, types=("EMPTY", "MESH")):
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types=set(types),
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
        bake_space_transform=bake, use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True,
        use_triangles=False, colors_type="SRGB", use_custom_props=False, add_leaf_bones=False, bake_anim=False,
        path_mode="STRIP", embed_textures=False, use_metadata=False, **FBX_AXES)


def export_nested(rig, folder):
    """The hierarchy as built (parts under the parts they ride on, empties under their parts); the axis conversion
    on the root object only (Batch08 round 2 ruling)."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, rig.name + ".fbx")
    for o in bpy.context.scene.objects:
        o.select_set(False)
    renamed = []
    for e in rig.empties:
        eo = e["obj"]
        renamed.append((eo, eo.name))
        eo.name = e["name"]
    objs = descendants(rig.root)
    bpy.context.view_layer.update()
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig.root
    _fbx(path, bake=False)
    for eo, name in renamed:
        eo.name = name
    for o in objs:
        o.select_set(False)
    rig.export_mode = "nested"
    return path


def export_lods(rig, folder, ratios=(0.5, 0.25)):
    """LOD1 and LOD2 (ART_BIBLE 7): the visible parts in the rest pose joined into one static mesh and decimated."""
    out = []
    src = meshes(rig)
    base = tris(src)
    inv = rig.root.matrix_world.inverted()
    for k, ratio in enumerate(ratios, start=1):
        bm = bmesh.new()
        mats = []
        for o in src:
            tmp = bmesh.new()
            tmp.from_mesh(o.data)
            off = len(mats)
            for f in tmp.faces:
                f.material_index += off
            mats += list(o.data.materials)
            tmp.transform(inv @ o.matrix_world)
            me2 = bpy.data.meshes.new("tmp")
            tmp.to_mesh(me2)
            bm.from_mesh(me2)
            bpy.data.meshes.remove(me2)
            tmp.free()
        name = f"{rig.name}_LOD{k}"
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for mt in mats:
            me.materials.append(mt)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.matrix_world = rig.root.matrix_world
        mod = ob.modifiers.new("Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        # one slot per material (the joined parts repeat slots)
        names = []
        remap = []
        for mt in me.materials:
            key = mt.name if mt else None
            if key not in names:
                names.append(key)
            remap.append(names.index(key))
        uniq = []
        for mt in me.materials:
            if mt not in uniq:
                uniq.append(mt)
        for poly in me.polygons:
            poly.material_index = remap[poly.material_index]
        me.materials.clear()
        for mt in uniq:
            me.materials.append(mt)
        for o in bpy.context.scene.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(folder, name + ".fbx")
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0, bake_space_transform=True,
            use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True, use_triangles=False, colors_type="SRGB",
            add_leaf_bones=False, bake_anim=False, path_mode="STRIP", embed_textures=False, use_metadata=False,
            **FBX_AXES)
        t_ = tris([ob])
        out.append({"lod": k, "fbx": path, "triangles": t_, "ratio_of_lod0": round(t_ / max(1, base), 3),
                    "slots": [mt.name for mt in me.materials]})
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(me)
    return out


def roundtrip(rig, fbx, log):
    """Re-import the nested FBX as Unity's axes would and compare empties, part pivots, rotations and mesh bounds."""
    reset(rig)
    rig.root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    want_e = {e["name"]: e["obj"].matrix_world.translation.copy() for e in rig.empties}
    want_mn, want_mx = bounds(meshes(rig, visible_only=False))
    want_p = {p.obj.name: p.obj.matrix_world.copy() for p in rig.parts}
    want_par = {p.obj.name: (p.parent_part.obj.name if p.parent_part else rig.name) for p in rig.parts}
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=False)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    got_e = {o.name.split(".")[0]: o.matrix_world.translation.copy() for o in new if o.type == "EMPTY"}
    ms = [o for o in new if o.type == "MESH"]
    gmn, gmx = bounds(ms)
    dev_b = max(max(abs(a - b) for a, b in zip(gmn, want_mn)), max(abs(a - b) for a, b in zip(gmx, want_mx)))
    dev_e = max([(got_e[k] - v).length for k, v in want_e.items() if k in got_e] or [0.0])
    missing = [k for k in want_e if k not in got_e]
    got_p = {o.name.split(".")[0]: o for o in ms}
    dev_p, dev_r, parents_ok = 0.0, 0.0, True
    for k, mw in want_p.items():
        o = got_p.get(k)
        if o is None:
            missing.append(k)
            continue
        dev_p = max(dev_p, (o.matrix_world.translation - mw.translation).length)
        q = o.matrix_world.to_3x3().normalized() @ mw.to_3x3().normalized().inverted()
        dev_r = max(dev_r, math.degrees(q.to_quaternion().angle))
        par = o.parent.name.split(".")[0] if o.parent else None
        if par != want_par[k]:
            parents_ok = False
    has_wear = all(len(o.data.color_attributes) > 0 for o in ms)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    res = {"mode": "nested", "objects": len(new), "meshes": len(ms),
           "mesh_bounds_max_dev_mm": round(dev_b * 1000, 3), "empties_max_dev_mm": round(dev_e * 1000, 3),
           "part_pivots_max_dev_mm": round(dev_p * 1000, 3), "part_rotation_max_dev_deg": round(dev_r, 3),
           "hierarchy_kept": parents_ok, "wear_vertex_colours": has_wear, "missing": missing,
           "ok": dev_b < 0.0005 and dev_e < 0.0005 and dev_p < 0.0005 and dev_r < 0.05 and not missing and parents_ok}
    log(f"  fbx round trip {rig.name}: {res}")
    return res


def _project_normals(ob, src, inset=0.1, max_angle=60.0):
    """Custom normals of ob from the shading of src (its LOD0): each corner samples src's smooth corner normals at a
    point drawn a tenth of the way to its face's centre (so a corner on a crease samples its own side), interpolated
    over the nearest src face. A sample more than max_angle off the face's own normal (the nearest face is another
    panel) keeps the face normal."""
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    bpy.context.view_layer.update()
    sm, om = src.data, ob.data
    mw_s, mw_o = src.matrix_world, ob.matrix_world
    rot_s = mw_s.to_3x3().inverted().transposed()
    rot_o_inv = mw_o.to_3x3().transposed()                 # world normal back to ob's frame (inverse of inv-transpose)
    sv = [mw_s @ v.co for v in sm.vertices]
    polys = [list(p.vertices) for p in sm.polygons]
    tree = BVHTree.FromPolygons(sv, polys)
    scn = [(rot_s @ Vector(c.vector)).normalized() for c in sm.corner_normals]
    cos_max = math.cos(math.radians(max_angle))
    out = [None] * len(om.loops)
    for poly in om.polygons:
        corners = [mw_o @ om.vertices[om.loops[li].vertex_index].co for li in poly.loop_indices]
        centre = sum(corners, Vector()) / len(corners)
        fn = (mw_o.to_3x3().inverted().transposed() @ poly.normal).normalized()
        for li, c in zip(poly.loop_indices, corners):
            q = c.lerp(centre, inset)
            hit = tree.find_nearest(q)
            n = fn
            if hit[2] is not None:
                sp = sm.polygons[hit[2]]
                w = poly_3d_calc([sv[i] for i in sp.vertices], hit[0])
                s = Vector()
                for wi, sl in zip(w, sp.loop_indices):
                    s += scn[sl] * wi
                if s.length > 1e-6 and s.normalized().dot(fn) > cos_max:
                    n = s.normalized()
            out[li] = (rot_o_inv @ n).normalized()
    om.normals_split_custom_set(out)


def _apply(ob, kind, **settings):
    """One modifier on ob, set up and applied at once."""
    bpy.context.view_layer.update()
    mod = ob.modifiers.new(kind.title(), kind)
    for k, v in settings.items():
        setattr(mod, k, v)
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def export_lods_nested(rig, folder, ratios=(0.5, 0.25), keep_below=60, keep_normals=False):
    """LOD1 and LOD2 that keep the hierarchy: every visible part decimated on its own (a part under keep_below
    triangles, an LED or a lens, is copied whole), under a root and parents of the same names with a _LOD<k> suffix,
    so a door, lid or camera head keeps its pivot and state at a distance. One nested FBX per level.
    keep_normals: each decimated part takes LOD0's shading normals as custom normals (nearest corner with the best
    matching face normal), so a smooth glossy panel stays smooth at a distance. Without it the collapse leaves long
    triangles whose recomputed vertex normals lean across the panel: dents and smeared reflections on car paint
    (Batch24, walk of 01-12)."""
    out = []
    src = [p for p in rig.parts if not p.hidden]
    base = tris([p.obj for p in src])
    for k, ratio in enumerate(ratios, start=1):
        made = {}
        root = bpy.data.objects.new(f"{rig.name}_LOD{k}", None)
        bpy.context.scene.collection.objects.link(root)
        root.matrix_world = rig.root.matrix_world.copy()
        objs = [root]
        for p in src:
            me = p.obj.data.copy()
            me.name = f"{p.obj.name}_LOD{k}"
            ob = bpy.data.objects.new(me.name, me)
            bpy.context.scene.collection.objects.link(ob)
            par = made.get(p.parent_part.short) if p.parent_part is not None else root
            ob.parent = par if par is not None else root
            ob.matrix_parent_inverse = Matrix.Identity(4)
            ob.matrix_basis = p.rest.copy()
            n0 = tris([ob])
            if n0 >= keep_below:
                left = ratio
                if keep_normals:
                    # near-coplanar faces merged first (half a degree, never across a material, seam or sharp edge),
                    # which costs no shading; the collapse then only takes what is still over the target
                    _apply(ob, "DECIMATE", decimate_type="DISSOLVE", angle_limit=math.radians(0.5),
                           delimit={"NORMAL", "MATERIAL", "SEAM", "SHARP", "UV"})
                    _apply(ob, "TRIANGULATE", quad_method="BEAUTY", ngon_method="BEAUTY")
                    left = min(1.0, ratio * n0 / max(1, tris([ob])))
                if left < 0.97:
                    _apply(ob, "DECIMATE", decimate_type="COLLAPSE", ratio=left, use_collapse_triangulate=True)
                if keep_normals:
                    _project_normals(ob, p.obj)
            made[p.short] = ob
            objs.append(ob)
        for o in bpy.context.scene.objects:
            o.select_set(False)
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = root
        path = os.path.join(folder, f"{rig.name}_LOD{k}.fbx")
        _fbx(path, bake=False)
        t_ = tris(objs[1:])
        out.append({"lod": k, "fbx": path, "triangles": t_, "ratio_of_lod0": round(t_ / max(1, base), 3),
                    "parts": {p.short: tris([made[p.short]]) for p in src}})
        for o in objs:
            if o.type == "MESH":
                me = o.data
                bpy.data.objects.remove(o, do_unlink=True)
                bpy.data.meshes.remove(me)
            else:
                bpy.data.objects.remove(o, do_unlink=True)
    return out


def core_box(p):
    """The part's core bounds (geo.Model) in the model frame: the parts here turn only about their own pivots, so
    the eight corners carried by the part's rest matrix give its model-frame box."""
    mn, mx = p.core_min, p.core_max
    if mn.x > mx.x:
        return None
    pts = [p.root_matrix @ Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y) for z in (mn.z, mx.z)]
    return (Vector((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts))),
            Vector((max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts))))
