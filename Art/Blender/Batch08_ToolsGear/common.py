"""Batch08 framework: a Tool is a root empty with Parts (one mesh each, pivot on its real axis) and empties for the
hand grips and the working end. Parts are authored in the tool frame (`p.tool_frame()`), so geometry reads in one set
of coordinates while every pivot sits where the real part turns or slides.

Tool frame (Blender, metres): +y towards the working end, +z up as the tool is held or stands, x = y cross z.
Unity reads Blender (x, y, z) as (x, z, y): +y here is Unity forward (+z).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as X          # noqa: E402
from drylib import geo                  # noqa: E402
from drylib import shapes as S          # noqa: E402

# Round 2 rulings: ground tool steel is Stainless_Brushed, print ink is Plastic_Dark, the LED is the Emissive class.
SS = "Stainless_Brushed"
TS, TSD, PTB, RG, AB, AC = SS, "Tool_Steel_Dark", "Paint_Tool_Black", "Rubber_Grip", "Anodised_Black", "Aluminium_Cast"
PTBW = "Paint_Tool_Black_Worn"
PM, PD, PW, NW, FN, GL = "Plastic_Mid", "Plastic_Dark", "Plastic_White", "Nylon_Webbing", "Fabric_Nylon", "Glass_Laminated"
FB, FL = "Fabric_Ballistic", "Fabric_Lining"
RS, ZC = "Rubber_Smooth", "Zip_Coil"     # round 3: the cutter's smooth suction cup; the coil zip chain
RUN_UV_SLOTS = (ZC,)                     # slots whose faces take UVs from the vertex layers "u_run" / "v_run"
CPVC, CG, CR, CI, LED = "Card_PVC", "Card_Print_Green", "Card_Print_Red", "Plastic_Dark", "Emissive"

MM = 0.001


def mm(*v):
    return tuple(x * MM for x in v)


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def basis(x, y, z):
    """3x3 matrix with columns x, y, z (where the part's local axes point in its parent)."""
    return Matrix((tuple(x), tuple(y), tuple(z))).transposed()


class Part(geo.Model):
    def __init__(self, tool, name, parent=None, loc=(0, 0, 0), rot3=None, motion=None, hidden=False, note=""):
        super().__init__(f"{tool.tag}_{name}", kind="hero", role=note)
        self.tool = tool
        self.short = name
        self.parent_part = parent
        self.loc = Vector(loc)
        self.rot3 = rot3 if rot3 is not None else Matrix.Identity(3)
        self.motion = motion
        self.hidden = hidden
        local = Matrix.Translation(self.loc) @ self.rot3.to_4x4()
        self.root_matrix = (parent.root_matrix @ local) if parent is not None else local

    def tool_frame(self):
        """Author the following geometry in tool coordinates; pop() when done."""
        self.push(self.root_matrix.inverted())


class Tool:
    def __init__(self, name, tag, role, reference, studio=None, front=(0, -1, 0)):
        self.name = name
        self.tag = tag
        self.role = role
        self.reference = reference          # list of dict(what, ref_m, source, measure=callable or key)
        self.parts = []
        self.empties = []
        self.studio = studio or Matrix.Identity(3)     # rotation that lays the tool on the studio floor
        self.front = Vector(front)
        self.root = None
        self.notes = []
        self.states = {}                    # name -> callable(tool) that poses parts for a view
        self.checks = {}                    # measured values for the reference table
        self.wear = None                    # callable(part_short, p_tool, n_tool, convex) -> (r, g, b) wear mask
        self.lods = False                   # LOD1 and LOD2 (ART_BIBLE 7: hero props above 0.3 m)
        self.export_mode = None

    def part(self, name, **kw):
        p = Part(self, name, **kw)
        self.parts.append(p)
        return p

    def get(self, short):
        return next(p for p in self.parts if p.short == short)

    def empty(self, name, loc, parent=None, rot3=None, note=""):
        """loc in tool coordinates; stored relative to the parent part's pivot."""
        pm = parent.root_matrix if parent is not None else Matrix.Identity(4)
        r3 = rot3 if rot3 is not None else Matrix.Identity(3)
        local = pm.inverted() @ (Matrix.Translation(Vector(loc)) @ r3.to_4x4())
        self.empties.append(dict(name=name, local=local, parent=parent, note=note, tool_loc=Vector(loc)))


def realize(tool, coll, materials):
    root = bpy.data.objects.new(tool.name, None)
    root.empty_display_size = 0.05
    coll.objects.link(root)
    for p in tool.parts:
        # collapse zero-length edges and zero-area faces left by clamped bevels and lettering
        bmesh.ops.dissolve_degenerate(p.bm, edges=list(p.bm.edges), dist=1e-6)
        # faces under 0.01 mm2 (lettering caps, boolean slivers): collapse their shortest edge, after the n-gons are
        # triangulated (as export.finish would) so the slivers that makes are caught too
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
        X.finish(p, coll, materials)
        run_uvs(p)
    for p in tool.parts:
        apply_wear(tool, p)
    for p in tool.parts:
        o = p.obj
        o.parent = p.parent_part.obj if p.parent_part is not None else root
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Translation(p.loc) @ p.rot3.to_4x4()
        o.hide_render = p.hidden
        p.rest = o.matrix_basis.copy()
    for e in tool.empties:
        eo = bpy.data.objects.new(f"{tool.tag}__{e['name']}", None)
        eo.empty_display_type = "ARROWS"
        eo.empty_display_size = 0.02
        coll.objects.link(eo)
        eo.parent = e["parent"].obj if e["parent"] is not None else root
        eo.matrix_parent_inverse = Matrix.Identity(4)
        eo.matrix_basis = e["local"]
        e["obj"] = eo
    tool.root = root
    return root


def run_uvs(p):
    """Round 3: faces in a RUN_UV_SLOTS slot (the zip coil) take their UVs from the vertex layers "u_run" (metres
    along the run) and "v_run" (metres across it) the builder wrote, in place of the box projection, so a rib normal
    along U follows the chain round the corners. The two layers are dropped from the mesh afterwards."""
    me = p.obj.data
    if "u_run" not in me.attributes or "v_run" not in me.attributes:
        return
    ua = [d.value for d in me.attributes["u_run"].data]
    va = [d.value for d in me.attributes["v_run"].data]
    idx = {i for i, mt in enumerate(me.materials) if mt is not None and mt.name in RUN_UV_SLOTS}
    uv = me.uv_layers["UVMap"].data
    for poly in me.polygons:
        if poly.material_index in idx:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                uv[li].uv = (ua[vi], va[vi])
    for name in ("u_run", "v_run"):
        me.attributes.remove(me.attributes[name])


def crowbar_streaks(bend_r, y_bend, tilt_deg, across=2400.0, along=45.0):
    """Scratch pattern for the crowbar's bare steel (drylib.materials.add_worn_through): a noise stretched along the
    bar. On the wide faces it varies across the width (x); on the side faces across the distance from the
    gooseneck's centre line, so the scratches follow the bend (past the offset bend the 12 degree drop of the chisel
    is taken out); the two are mixed by the object-space normal."""
    from drylib import materials as MAT

    def build(nt):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        x, y, z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
        ym = MAT._math(nt, "MINIMUM", y, 0.0)
        dz = MAT._math(nt, "SUBTRACT", z, bend_r)
        rho = MAT._math(nt, "SQRT", MAT._math(nt, "ADD", MAT._math(nt, "MULTIPLY", ym, ym), MAT._math(nt, "MULTIPLY", dz, dz)))
        past = MAT._math(nt, "MAXIMUM", MAT._math(nt, "SUBTRACT", y, y_bend), 0.0)
        rho = MAT._math(nt, "SUBTRACT", rho, MAT._math(nt, "MULTIPLY", past, math.tan(math.radians(tilt_deg))))
        slow = MAT._math(nt, "MULTIPLY", MAT._math(nt, "ADD", y, z), along)
        facs = []
        for cross, seed in ((x, 0.0), (rho, 7.3)):
            comb = nt.nodes.new("ShaderNodeCombineXYZ")
            nt.links.new(MAT._math(nt, "MULTIPLY", cross, across), comb.inputs["X"])
            comb.inputs["Y"].default_value = seed
            nt.links.new(slow, comb.inputs["Z"])
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 1.0
            noise.inputs["Detail"].default_value = 2.0
            nt.links.new(comb.outputs["Vector"], noise.inputs["Vector"])
            facs.append(noise.outputs["Fac"])
        sepn = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Normal"], sepn.inputs["Vector"])
        side = MAT._map(nt, MAT._math(nt, "ABSOLUTE", sepn.outputs["X"]), 0.35, 0.75)
        return MAT._math(nt, "ADD", MAT._math(nt, "MULTIPLY", facs[0], MAT._math(nt, "SUBTRACT", 1.0, side)),
                         MAT._math(nt, "MULTIPLY", facs[1], side))

    return build


def ramp(s, pts):
    """Piecewise linear through pts [(s, value), ...] (s rising); the end values hold outside."""
    if s <= pts[0][0]:
        return pts[0][1]
    for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
        if s <= s1:
            return v0 + (v1 - v0) * (s - s0) / max(1e-9, s1 - s0)
    return pts[-1][1]


def apply_wear(tool, p):
    """Vertex colour 'Wear' (R chips and scuffs, G hand polish, B dust), from the tool's wear function evaluated in
    tool coordinates with each vertex's convexity (sharp convex edges chip first). Round 3: a wear function may
    return a fourth value, 'worn through' (the coat gone to bare steel, a fabric rubbed pale); it is stored as
    alpha = 1 - worn through, so alpha stays 1 wherever a function returns three values."""
    me = p.obj.data
    attr = me.color_attributes.new("Wear", "BYTE_COLOR", "POINT")
    me.color_attributes.active_color = attr
    try:
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception:
        pass
    if tool.wear is None:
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
        vals.append(tool.wear(p.short, pt, nt, conv[v.index]))
    bm.free()
    for d, v in zip(attr.data, vals):
        r, g, b = v[0], v[1], v[2]
        a = 1.0 - (v[3] if len(v) > 3 else 0.0)
        d.color = (max(0.0, min(1.0, r)), max(0.0, min(1.0, g)), max(0.0, min(1.0, b)), max(0.0, min(1.0, a)))


def zone(p, c, r, soft=0.5):
    """1 inside a sphere of radius r round c, falling to 0 over soft * r outside it."""
    d = (Vector(p) - Vector(c)).length
    if d <= r:
        return 1.0
    return max(0.0, 1.0 - (d - r) / max(1e-6, soft * r))


def hash01(p, s=1.0):
    """Cheap repeatable pseudo-random 0..1 from a position (for scuff and dent placement)."""
    x = math.sin(p[0] * 127.1 * s + p[1] * 311.7 * s + p[2] * 74.7 * s) * 43758.5453
    return x - math.floor(x)


def reset(tool):
    for p in tool.parts:
        p.obj.matrix_basis = p.rest.copy()
        p.obj.hide_render = p.hidden


def move(part, translate=(0, 0, 0), axis=None, deg=0.0):
    """Pose a part from its rest: translate in its parent's frame, rotate about its own local axis."""
    m = part.rest.copy()
    if axis is not None and deg:
        m = m @ Matrix.Rotation(math.radians(deg), 4, Vector(axis))
    part.obj.matrix_basis = Matrix.Translation(Vector(translate)) @ m


def descendants(obj):
    out = [obj]
    for c in obj.children:
        out += descendants(c)
    return out


def meshes(tool, visible_only=True):
    return [o for o in descendants(tool.root) if o.type == "MESH" and (not visible_only or not o.hide_render)]


def bounds(objs, inv=None):
    pts = []
    for o in objs:
        mw = o.matrix_world if inv is None else inv @ o.matrix_world
        pts += [mw @ v.co for v in o.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def volume(objs):
    total = 0.0
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        total += abs(bm.calc_volume(signed=True))
        bm.free()
    return total


def tris(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


FBX_AXES = dict(axis_forward="Z", axis_up="Y")


def _fbx(path, bake):
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"EMPTY", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
        bake_space_transform=bake, use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True,
        use_triangles=False, colors_type="SRGB", use_custom_props=False, add_leaf_bones=False, bake_anim=False,
        path_mode="STRIP", embed_textures=False, use_metadata=False, **FBX_AXES)


def export_tool(tool, folder, nested=True):
    """nested=True: the hierarchy as built (parts under the parts they ride on), no bake_space_transform: the axis
    conversion sits on the root object only. nested=False: every part re-parented to the root (round 1; the baked
    conversion mis-placed grandchildren)."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, tool.name + ".fbx")
    for o in bpy.context.scene.objects:
        o.select_set(False)
    renamed = []
    for e in tool.empties:
        eo = e["obj"]
        renamed.append((eo, eo.name))
        eo.name = e["name"]
    objs = descendants(tool.root)
    bpy.context.view_layer.update()
    saved = []
    if not nested:
        saved = [(o, o.parent, o.matrix_basis.copy(), o.matrix_parent_inverse.copy(), o.matrix_world.copy())
                 for o in objs[1:] if o.parent is not tool.root]
        for o, _, _, _, mw in saved:
            o.parent = tool.root
            o.matrix_parent_inverse = tool.root.matrix_world.inverted()
            o.matrix_world = mw
        bpy.context.view_layer.update()
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = tool.root
    _fbx(path, bake=not nested)
    for eo, name in renamed:
        eo.name = name
    for o, parent, basis_m, pinv, _ in saved:
        o.parent = parent
        o.matrix_parent_inverse = pinv
        o.matrix_basis = basis_m
    bpy.context.view_layer.update()
    for o in objs:
        o.select_set(False)
    tool.export_mode = "nested" if nested else "flat"
    return path


def export_lods(tool, folder, ratios=(0.5, 0.25)):
    """LOD1 and LOD2 (ART_BIBLE 7: 50 % and 25 % of LOD0): the visible parts in the rest pose joined into one mesh and
    decimated (collapse), one FBX each: <name>_LOD1.fbx, <name>_LOD2.fbx. Beyond 50 % screen height the moving parts
    do not need to move, so the LODs are single static meshes under a root of the same name."""
    out = []
    src = meshes(tool)
    base = tris(src)
    for k, ratio in enumerate(ratios, start=1):
        dg = bpy.context.evaluated_depsgraph_get()
        bm = bmesh.new()
        mats = []
        for o in src:
            me = o.evaluated_get(dg).to_mesh()
            tmp = bmesh.new()
            tmp.from_mesh(me)
            off = len(mats)
            for f in tmp.faces:
                f.material_index += off
            mats += list(o.data.materials)
            tmp.transform(tool.root.matrix_world.inverted() @ o.matrix_world)
            me2 = bpy.data.meshes.new("tmp")
            tmp.to_mesh(me2)
            bm.from_mesh(me2)
            bpy.data.meshes.remove(me2)
            tmp.free()
            o.evaluated_get(dg).to_mesh_clear()
        name = f"{tool.name}_LOD{k}"
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for mt in mats:
            me.materials.append(mt)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.matrix_world = tool.root.matrix_world
        mod = ob.modifiers.new("Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        # merge duplicate material slots by name
        for o in bpy.context.scene.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(folder, name + ".fbx")
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0, bake_space_transform=True,
            use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True, use_triangles=False, colors_type="SRGB",
            add_leaf_bones=False, bake_anim=False, path_mode="STRIP", embed_textures=False, use_metadata=False, **FBX_AXES)
        t_ = tris([ob])
        out.append({"lod": k, "fbx": path, "triangles": t_, "ratio_of_lod0": round(t_ / max(1, base), 3)})
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(me)
    return out
