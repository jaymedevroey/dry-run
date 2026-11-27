"""Baked first-person weapon assembly (W1 round 4 onward; Art/Blender/BatchW1_Firearms/METHOD.md). Additive.

A Weapon is a rig.Assembly whose parts are finished objects (low poly, baked) instead of rig.Part solids: the review
views of rig_review (elevation, three_quarter, detail, exploded, silhouette) work on it unchanged. Additions:
    motion type "scale"   a spring compressing along its axis: travel is the end scale factor (0.55 = 55 %)
    motion "pre"          a translation (m) applied with the motion, as a barrel moves back before it tilts
    lods                  each part carries <Part>_LOD1 and <Part>_LOD2 children (ART_BIBLE 7 ratios); the
                          export writes them (the Unity package builds the LOD groups by code, round 3 ruling)
"""

import math
import os

import bpy
from mathutils import Matrix, Vector

from .rig import Assembly, _basis


class WPart:
    def __init__(self, name, obj, parent=None, pivot=(0, 0, 0), motion=None, alt=None, desc="", explode=(0, 0, 0)):
        self.part = name
        self.obj = obj
        self.parent = parent
        self.pivot = Vector(pivot)
        self.motion = motion
        self.alt = alt
        self.desc = desc
        self.explode = Vector(explode)
        self.lods = []
        self.high = None
        self.rest = None
        self.tris = 0


class Weapon(Assembly):
    def add(self, name, obj, **kw):
        p = WPart(name, obj, **kw)
        self.parts[name] = p
        return p

    def build(self, collection, materials=None, log=None):
        """Parent the finished part objects (origin already on the pivot, location = pivot in the assembly frame)
        and create the named empties."""
        self.root = bpy.data.objects.new(f"{self.key}.root", None)
        self.root.empty_display_size = 0.05
        collection.objects.link(self.root)
        for p in self._ordered():
            obj = p.obj
            parent = self.parts[p.parent].obj if p.parent else self.root
            ppivot = self.parts[p.parent].pivot if p.parent else Vector((0, 0, 0))
            obj.parent = parent
            obj.matrix_parent_inverse = Matrix.Identity(4)
            obj.location = p.pivot - ppivot
            p.rest = obj.location.copy()
            p.tris = sum(len(q.vertices) - 2 for q in obj.data.polygons)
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
        bpy.context.view_layer.update()
        return self.root

    def pose(self, state=None, explode=0.0):
        state = state or {}
        for p in self.parts.values():
            p.obj.location = p.rest.copy()
            p.obj.rotation_euler = (0, 0, 0)
            p.obj.scale = (1, 1, 1)
            f = state.get(p.part, 0.0)
            if p.motion and f:
                ax = Vector(p.motion["axis"]).normalized()
                kind = p.motion["type"]
                if kind == "translate":
                    p.obj.location = p.rest + ax * (p.motion["travel"] * f)
                elif kind == "rotate":
                    p.obj.rotation_euler = Matrix.Rotation(math.radians(p.motion["travel"] * f), 3, ax).to_euler()
                elif kind == "scale":
                    k = 1.0 + (p.motion["travel"] - 1.0) * f
                    s = [1.0, 1.0, 1.0]
                    s[max(range(3), key=lambda i: abs(ax[i]))] = k
                    p.obj.scale = s
                if "pre" in p.motion:            # a translation made before the main motion (a barrel's unlock)
                    p.obj.location = p.obj.location + Vector(p.motion["pre"]) * f
            if explode:
                p.obj.location = p.obj.location + p.explode * explode
        bpy.context.view_layer.update()

    def triangles(self, alts=(), lod=0):
        tot = 0
        for p in self.parts.values():
            on = (p.alt is None and getattr(p, "replaced_by", None) not in alts) or p.alt in alts
            if not on:
                continue
            o = p.obj if lod == 0 else (p.lods[lod - 1] if len(p.lods) >= lod else p.obj)
            tot += sum(len(q.vertices) - 2 for q in o.data.polygons)
        return tot

    def export_fbx(self, folder):
        """One FBX: the root, every part (default and option parts) with its LOD children, every empty, under plain
        names (Slide, Slide_LOD1, Mount_Muzzle, ...)."""
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, self.name + ".fbx")
        objs = [self.root]
        names = [(self.root, self.name)]
        for p in self.parts.values():
            objs.append(p.obj)
            names.append((p.obj, p.part))
            for i, l in enumerate(p.lods):
                objs.append(l)
                names.append((l, f"{p.part}_LOD{i + 1}"))
        for e in self.empties:
            objs.append(e["obj"])
            names.append((e["obj"], e["name"]))
        renamed = []
        for ob, new in names:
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
            ob.hide_render = False
            ob.select_set(True)
        bpy.context.view_layer.objects.active = self.root
        bpy.ops.export_scene.fbx(
            filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
            apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
            axis_forward="Z", axis_up="Y", bake_space_transform=True,
            use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True, use_triangles=True,
            use_custom_props=False, add_leaf_bones=False, bake_anim=False, path_mode="STRIP",
            embed_textures=False, use_metadata=False)
        for ob, old in reversed(renamed):
            ob.name = old
        for ob in objs:
            ob.select_set(False)
        return path
