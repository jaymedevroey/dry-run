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

TS, TSD, PTB, RG, AB, AC = "Tool_Steel", "Tool_Steel_Dark", "Paint_Tool_Black", "Rubber_Grip", "Anodised_Black", "Aluminium_Cast"
PM, PD, PW, NW, FN, GL = "Plastic_Mid", "Plastic_Dark", "Plastic_White", "Nylon_Webbing", "Fabric_Nylon", "Glass_Laminated"
CPVC, CG, CR, CI, LED = "Card_PVC", "Card_Print_Green", "Card_Print_Red", "Card_Print_Ink", "Led_Phosphor"
SS = "Stainless_Brushed"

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
        X.finish(p, coll, materials)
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


def export_tool(tool, folder):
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
    # The FBX exporter's bake_space_transform mis-converts grandchildren (measured: a chuck under its carriage came
    # back 170 mm off), so every part and empty is exported as a direct child of the root, keeping its world pose and
    # its own pivot; the logical parent (what it rides on) is in metrics.json.
    bpy.context.view_layer.update()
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
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"EMPTY", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
        axis_forward="Z", axis_up="Y", bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True, use_triangles=False,
        use_custom_props=False, add_leaf_bones=False, bake_anim=False, path_mode="STRIP",
        embed_textures=False, use_metadata=False)
    for eo, name in renamed:
        eo.name = name
    for o, parent, basis_m, pinv, _ in saved:
        o.parent = parent
        o.matrix_parent_inverse = pinv
        o.matrix_basis = basis_m
    bpy.context.view_layer.update()
    for o in objs:
        o.select_set(False)
    return path
