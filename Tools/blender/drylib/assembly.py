"""Nested assemblies (added for Batch06_Architecture; new module, nothing else in drylib changes).

The same construction as Batch08's tool framework (Art/Blender/Batch08_ToolsGear/common.py), generalised for kit pieces
of the level: an Assembly is a root empty at the builder's pivot with Parts (one mesh each, pivot on its real axis,
parented to the part it rides on) and empties for contact and attachment points. Parts are authored in assembly
coordinates (`part.frame()` ... `part.pop()`), so geometry reads in one set of coordinates while every pivot sits where
the real part turns or slides.

States: a part belongs to the base (always shown) or to one or more named states ("Intact", "Broken", "Open" ...). A
state group lists mutually exclusive states; `pose()` shows the parts of the chosen state of every group and applies
the transforms the state sets (a lid at 85 degrees). metrics.json lists every part with its states.

Wear: a vertex colour attribute "Wear" (R chips and scuffs, G hand polish, B dirt and dust, A 1 - worn through), the
convention of Batch08 (`DryRun/Wear Lit` reads it), from the assembly's wear function evaluated in assembly
coordinates with each vertex's convexity.

Frame: Blender x east, y north, z up (Unity x, z, y). Export: nested, the axis conversion on the root only.
"""

import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import export as X
from . import geo

MM = 0.001


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


class Part(geo.Model):
    def __init__(self, asm, name, parent=None, loc=(0, 0, 0), rot3=None, kind="prop", states=None, note="",
                 motion=None, lod=True):
        super().__init__(f"{asm.tag}_{name}", kind=kind, role=note)
        self.asm = asm
        self.short = name
        self.parent_part = parent
        self.loc = Vector(loc)
        self.rot3 = rot3 if rot3 is not None else Matrix.Identity(3)
        self.states = dict(states or {})      # group -> set of state names this part is shown in
        self.motion = motion                  # dict(axis=(x,y,z) local, kind="rotate"/"slide", range=(a, b), unit)
        self.lod = lod
        local = Matrix.Translation(self.loc) @ self.rot3.to_4x4()
        self.root_matrix = (parent.root_matrix @ local) if parent is not None else local

    def frame(self):
        """Author the following geometry in assembly coordinates; pop() when done."""
        self.push(self.root_matrix.inverted())


class Assembly:
    def __init__(self, name, tag, role, kind="prop", budget=None, footprint=None, builder=""):
        self.name = name
        self.tag = tag
        self.role = role
        self.kind = kind
        self.budget = budget or X.BUDGET.get(kind, 3000)
        self.footprint = footprint            # ((x0,y0,z0),(x1,y1,z1)) assembly coords (Blender) or None
        self.builder = builder
        self.parts = []
        self.empties = []
        self.groups = {}                      # group -> (states list, default)
        self.poses = {}                       # (group, state) -> callable(asm) that moves parts
        self.wear = None
        self.notes = []
        self.reference = []                   # dict(what, model_m, ref_m, source)
        self.placements = []                  # (instance, unity pos, unity yaw, builder path)
        self.integration = []
        self.front = Vector((0, -1, 0))
        self.sides = []
        self.root = None
        self.lods = True
        self.core_min = Vector((1e9, 1e9, 1e9))
        self.core_max = Vector((-1e9, -1e9, -1e9))

    def part(self, name, **kw):
        p = Part(self, name, **kw)
        self.parts.append(p)
        return p

    def get(self, short):
        return next(p for p in self.parts if p.short == short)

    def group(self, name, states, default):
        self.groups[name] = (list(states), default)

    def empty(self, name, loc, parent=None, rot3=None, note=""):
        pm = parent.root_matrix if parent is not None else Matrix.Identity(4)
        r3 = rot3 if rot3 is not None else Matrix.Identity(3)
        local = pm.inverted() @ (Matrix.Translation(Vector(loc)) @ r3.to_4x4())
        self.empties.append(dict(name=name, local=local, parent=parent, note=note, loc=Vector(loc)))


def _clean(p):
    bmesh.ops.recalc_face_normals(p.bm, faces=list(p.bm.faces))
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


def realize(asm, coll, materials):
    root = bpy.data.objects.new(asm.name, None)
    root.empty_display_size = 0.1
    coll.objects.link(root)
    for p in asm.parts:
        if len(p.bm.verts) == 0:
            raise ValueError(f"{p.name}: empty part")
        # core bounds in assembly coordinates (geo.Model tracks them in the part's own frame after the push)
        _clean(p)
        X.finish(p, coll, materials)
    for p in asm.parts:
        apply_wear(asm, p)
    for p in asm.parts:
        o = p.obj
        o.parent = p.parent_part.obj if p.parent_part is not None else root
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Translation(p.loc) @ p.rot3.to_4x4()
        p.rest = o.matrix_basis.copy()
    for e in asm.empties:
        eo = bpy.data.objects.new(f"{asm.tag}__{e['name']}", None)
        eo.empty_display_type = "ARROWS"
        eo.empty_display_size = 0.03
        coll.objects.link(eo)
        eo.parent = e["parent"].obj if e["parent"] is not None else root
        eo.matrix_parent_inverse = Matrix.Identity(4)
        eo.matrix_basis = e["local"]
        e["obj"] = eo
    asm.root = root
    return root


def apply_wear(asm, p):
    me = p.obj.data
    attr = me.color_attributes.new("Wear", "BYTE_COLOR", "POINT")
    me.color_attributes.active_color = attr
    try:
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception:
        pass
    if asm.wear is None:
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
        pt = rm @ v.co
        nt = (r3 @ v.normal).normalized()
        vals.append(asm.wear(p.short, pt, nt, conv[v.index]))
    bm.free()
    for d, v in zip(attr.data, vals):
        r, g, b = v[0], v[1], v[2]
        a = 1.0 - (v[3] if len(v) > 3 else 0.0)
        d.color = tuple(max(0.0, min(1.0, c)) for c in (r, g, b, a))


def zone(p, c, r, soft=0.5):
    d = (Vector(p) - Vector(c)).length
    if d <= r:
        return 1.0
    return max(0.0, 1.0 - (d - r) / max(1e-6, soft * r))


def hash01(p, s=1.0):
    x = math.sin(p[0] * 127.1 * s + p[1] * 311.7 * s + p[2] * 74.7 * s) * 43758.5453
    return x - math.floor(x)


def ramp(s, pts):
    if s <= pts[0][0]:
        return pts[0][1]
    for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
        if s <= s1:
            return v0 + (v1 - v0) * (s - s0) / max(1e-9, s1 - s0)
    return pts[-1][1]


# ---------------------------------------------------------------- states and poses

def visible_in(p, chosen):
    for g, st in p.states.items():
        if chosen.get(g) not in st:
            return False
    return True


def pose(asm, chosen=None):
    """chosen: group -> state (missing groups take their default)."""
    chosen = dict(chosen or {})
    for g, (_, default) in asm.groups.items():
        chosen.setdefault(g, default)
    for p in asm.parts:
        p.obj.matrix_basis = p.rest.copy()
        p.obj.hide_render = not visible_in(p, chosen)
        p.obj.hide_viewport = p.obj.hide_render
    for g, s in chosen.items():
        f = asm.poses.get((g, s))
        if f is not None:
            f(asm)
    bpy.context.view_layer.update()
    return chosen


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


def meshes(asm, visible_only=True):
    return [o for o in descendants(asm.root) if o.type == "MESH" and (not visible_only or not o.hide_render)]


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


def place(asm, mw):
    asm.root.matrix_world = mw
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- export

def _fbx(path, bake, types=("EMPTY", "MESH")):
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types=set(types),
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
        bake_space_transform=bake, use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True,
        use_triangles=False, colors_type="SRGB", use_custom_props=False, add_leaf_bones=False, bake_anim=False,
        path_mode="STRIP", embed_textures=False, use_metadata=False, axis_forward="Z", axis_up="Y")


def export_nested(asm, folder):
    """The hierarchy as built (parts under the parts they ride on), every state part included, in the rest pose,
    no bake_space_transform: the axis conversion sits on the root object only (Batch08 round 2 method)."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, asm.name + ".fbx")
    saved_mw = asm.root.matrix_world.copy()
    asm.root.matrix_world = Matrix.Identity(4)
    for p in asm.parts:
        p.obj.matrix_basis = p.rest.copy()
        p.obj.hide_render = False
        p.obj.hide_viewport = False
    for o in bpy.context.scene.objects:
        o.select_set(False)
    renamed = []
    for e in asm.empties:
        eo = e["obj"]
        renamed.append((eo, eo.name))
        eo.name = e["name"]
    bpy.context.view_layer.update()
    objs = descendants(asm.root)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = asm.root
    _fbx(path, bake=False)
    for eo, name in renamed:
        eo.name = name
    for o in objs:
        o.select_set(False)
    asm.root.matrix_world = saved_mw
    bpy.context.view_layer.update()
    return path


def export_lods(asm, folder, chosen=None, ratios=(0.5, 0.25)):
    """LOD1 and LOD2 (ART_BIBLE 7): the parts of the default state in the rest pose joined into one mesh and
    decimated (collapse), one FBX each, <name>_LOD1.fbx and _LOD2.fbx."""
    out = []
    saved_mw = asm.root.matrix_world.copy()
    asm.root.matrix_world = Matrix.Identity(4)
    pose(asm, chosen)
    src = [p.obj for p in asm.parts if p.lod and not p.obj.hide_render]
    base = tris(src)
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
            tmp.transform(o.matrix_world)
            me2 = bpy.data.meshes.new("tmp")
            tmp.to_mesh(me2)
            bm.from_mesh(me2)
            bpy.data.meshes.remove(me2)
            tmp.free()
        name = f"{asm.name}_LOD{k}"
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        # one slot per material name
        uniq = []
        remap = []
        for mt in mats:
            if mt not in uniq:
                uniq.append(mt)
            remap.append(uniq.index(mt))
        for poly in me.polygons:
            poly.material_index = remap[poly.material_index]
        for mt in uniq:
            me.materials.append(mt)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        mod = ob.modifiers.new("Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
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
            axis_forward="Z", axis_up="Y")
        t_ = tris([ob])
        out.append({"lod": k, "fbx": os.path.basename(path), "triangles": t_, "ratio_of_lod0": round(t_ / max(1, base), 3)})
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(me)
    asm.root.matrix_world = saved_mw
    pose(asm)
    return out, base


def roundtrip(asm, fbx, log=None):
    """Re-import the nested FBX and compare every part's world vertex bounds with the built ones (rest pose)."""
    saved_mw = asm.root.matrix_world.copy()
    asm.root.matrix_world = Matrix.Identity(4)
    for p in asm.parts:
        p.obj.matrix_basis = p.rest.copy()
    bpy.context.view_layer.update()
    ref = {}
    for p in asm.parts:
        mn, mx = bounds([p.obj])
        ref[p.obj.name] = (mn, mx)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx, use_manual_orientation=False, global_scale=1.0)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    worst = 0.0
    missing = []
    for name, (mn, mx) in ref.items():
        o = next((n for n in new if n.type == "MESH" and n.name.split(".")[0] == name), None)
        if o is None:
            missing.append(name)
            continue
        a, b = bounds([o])
        for v0, v1 in ((a, mn), (b, mx)):
            for i in range(3):
                worst = max(worst, abs(v0[i] - v1[i]))
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    asm.root.matrix_world = saved_mw
    bpy.context.view_layer.update()
    return {"max_deviation_mm": round(worst * 1000, 3), "missing": missing, "ok": worst < 0.0005 and not missing}
