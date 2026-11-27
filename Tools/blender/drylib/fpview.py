"""First-person and review views for baked weapons (W1 round 4 onward; Art/Blender/BatchW1_Firearms/METHOD.md).
Additive to rig_review.py (whose elevation, three_quarter, detail, exploded and silhouette views are reused).

review_room   a back-of-house room built round the eye, lit so dark steel has something to reflect: two ceiling
              battens (4500 K), a frosted window panel on the left wall ahead of the shooter (the long highlight on
              the slide's top chamfer and left flank), a light wall straight ahead (the background the sights are
              read against) and a dark door leaf to the right (a darker reflection for value contrast on the
              right flank). Everything is a real surface or a fitting; no light is painted into a material.
first_person  camera at the weapon's Aim_Eye (eye distance and field of view stated per call), weapon moved by
              the viewmodel offset for the hip view
elevation_map pixel mapping of a rig_review.elevation render (for drawn dimensions, annotate step in Python+PIL)
wire / clay   overrides for the low-poly wireframe and the high-poly clay render
"""

import math
import os

import bpy
from mathutils import Matrix, Vector

from . import render as R
from .rig import Solid, _to_object

ROOM = "FPReviewRoom"


def _coll(scene, name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
    return c


def _emitter(name, colour, strength):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = colour
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def review_room(scene, materials, eye, window_strength=6.0, batten_power=140.0):
    """Room round the eye (x -2..2, y -2.5..4.5, floor 1.55 m below the eye, ceiling 1.35 m above)."""
    coll = _coll(scene, ROOM)
    if not coll.objects:
        s = Solid("FPRoomShell")
        x0, x1, y0, y1, z0, z1, t = -2.0, 2.0, -2.5, 4.5, -1.55, 1.35, 0.1
        s.box((x0, y0, z0 - t), (x1, y1, z0), "SET_Vinyl")
        s.box((x0, y0, z1), (x1, y1, z1 + t), "SET_Ceiling")
        s.box((x0 - t, y0, z0), (x0, y1, z1), "SET_PlasterBack")
        s.box((x1, y0, z0), (x1 + t, y1, z1), "SET_PlasterBack")
        s.box((x0, y1, z0), (x1, y1 + t, z1), "SET_Plaster")
        s.box((x0, y0 - t, z0), (x1, y0, z1), "SET_Plaster")              # wall behind the shooter
        s.box((x1 - 0.05, 1.2, z0), (x1, 2.3, z0 + 2.1), "SET_DoorLeaf")      # door leaf, right wall, ahead
        s.box((x0 + 0.6, y1 - 0.6, z0), (x0 + 1.5, y1 - 0.05, z0 + 0.9), "SET_Prop")   # a cabinet in the far corner
        sh = _to_object(s, coll, materials, "FPRoomShell")
        sh["offset"] = (0.0, 0.0, 0.0)
        win = bpy.data.meshes.new("FPWindow")
        win.from_pydata([(x0 + 0.01, 0.9, -0.1), (x0 + 0.01, 2.7, -0.1), (x0 + 0.01, 2.7, 1.0),
                         (x0 + 0.01, 0.9, 1.0)], [], [(0, 1, 2, 3)])
        win.materials.append(_emitter("SET_WindowFrosted", (0.92, 0.95, 1.0, 1.0), window_strength))
        wo = bpy.data.objects.new("FPWindow", win)
        coll.objects.link(wo)
        wo["offset"] = (0.0, 0.0, 0.0)
        for i, y in enumerate((-0.9, 0.5, 2.6)):   # one batten behind the eye: the rear face sees it
            L = R.light(scene, coll, f"FP Batten {i}", "AREA", (0.0, y, z1 - 0.02), power=batten_power,
                        colour="#F4F7FF")
            L.data.shape = "RECTANGLE"
            L.data.size, L.data.size_y = 1.2, 0.18
            L.rotation_euler = (0, 0, 0)
            L["offset"] = (0.0, y, z1 - 0.02)
            tube = bpy.data.meshes.new(f"FPBattenTube{i}")
            tube.from_pydata([(-0.6, y - 0.03, z1 - 0.025), (0.6, y - 0.03, z1 - 0.025), (0.6, y + 0.03, z1 - 0.025),
                              (-0.6, y + 0.03, z1 - 0.025)], [], [(3, 2, 1, 0)])
            tube.materials.append(_emitter("SET_BattenTube", (0.95, 0.97, 1.0, 1.0), 12.0))
            to = bpy.data.objects.new(f"FPBattenTube{i}", tube)
            coll.objects.link(to)
            to["offset"] = (0.0, 0.0, 0.0)
    for o in coll.objects:
        off = Vector(o["offset"]) if "offset" in o else Vector((0, 0, 0))
        if o.type == "LIGHT":
            o.location = eye + off
        else:
            o.location = eye
        o.hide_render = False
    return coll


def hide_room(scene):
    c = bpy.data.collections.get(ROOM)
    if c:
        for o in c.objects:
            o.hide_render = True


def first_person(scene, asm, path, log, eye, aim, fov, hide=(), hip=None, materials=None, exposure=0.0,
                 extra=None):
    """Camera at `eye` looking along +Y. The weapon is placed so its Aim_Eye point `aim` sits on the camera
    (aimed), then moved by hip = (dx, dy, dz metres, yaw, pitch, roll degrees) for the hip view."""
    base = Matrix.Translation(eye - aim)
    if hip:
        dx, dy, dz, yaw, pitch, roll = hip
        rot = (Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X")
               @ Matrix.Rotation(math.radians(roll), 4, "Y"))
        asm.root.matrix_world = Matrix.Translation(eye + Vector((dx, dy, dz))) @ rot @ Matrix.Translation(-eye) @ base
    else:
        asm.root.matrix_world = base
    bpy.context.view_layer.update()
    cam = R.camera(scene, "Cam", eye, eye + Vector((0, 1, 0)), fov=fov)
    cam.data.clip_start = 0.005
    for o in hide:
        o.hide_render = True
    review_room(scene, materials, eye)
    old = scene.view_settings.exposure
    scene.view_settings.exposure = exposure
    st = R.render(scene, path, log)
    scene.view_settings.exposure = old
    hide_room(scene)
    for o in hide:
        o.hide_render = False
    asm.root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    out = {"file": os.path.basename(path), "stats": st, "eye_behind_rear_sight_m": None,
           "fov_vertical_deg": fov, "hip_offset": hip}
    if extra:
        out.update(extra)
    return out


def elevation_map(scene, cam, side, centre_y, centre_z, ortho):
    """Pixel of an assembly point (y, z in mm) in an orthographic side view: right view looks from +X (muzzle to
    the right), left view from -X."""
    w, h = scene.render.resolution_x, scene.render.resolution_y
    k = h / ortho / 1000.0      # px per mm
    s = 1 if side == "right" else -1
    return {"px_per_mm": k, "cx": w / 2, "cy": h / 2, "centre_y_mm": centre_y * 1000, "centre_z_mm": centre_z * 1000,
            "sign": s, "w": w, "h": h}


def override_material(objs, mat):
    old = {}
    for o in objs:
        old[o.name] = [s.material for s in o.material_slots]
        for s in o.material_slots:
            s.material = mat
    return old


def restore_material(objs, old):
    for o in objs:
        for s, m in zip(o.material_slots, old.get(o.name, [])):
            s.material = m


def clay_material():
    m = bpy.data.materials.get("REV_Clay")
    if m:
        return m
    m = bpy.data.materials.new("REV_Clay")
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.42, 0.42, 0.41, 1)
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Metallic"].default_value = 0.0
    return m


def wire_material():
    """Shaded grey with the triangle edges in black (Cycles wireframe node, pixel size)."""
    m = bpy.data.materials.get("REV_Wire")
    if m:
        return m
    m = bpy.data.materials.new("REV_Wire")
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.6
    wf = nt.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.62, 0.62, 0.6, 1)
    mix.inputs["B"].default_value = (0.02, 0.02, 0.02, 1)
    nt.links.new(wf.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m
