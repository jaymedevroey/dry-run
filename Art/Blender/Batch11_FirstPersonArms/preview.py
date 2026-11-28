"""Working previews while building (not the review set): clay views of the cage, low and high.
blender --background --factory-startup --python preview.py -- --out <folder> [--what low,high,cage] [--pose name]
"""
import importlib
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(REPO, "Tools", "blender")]

import armgeo as G  # noqa: E402


def arg(name, default=None):
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return a[a.index(name) + 1] if name in a else default


def clay(name, hexc=(0.55, 0.55, 0.56)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexc, 1)
    b.inputs["Roughness"].default_value = 0.6
    return m


def cam(scene, loc, target, fov=30.0):
    c = bpy.data.objects.get("PCam")
    if c is None:
        c = bpy.data.objects.new("PCam", bpy.data.cameras.new("PCam"))
        scene.collection.objects.link(c)
    c.location = loc
    d = Vector(target) - Vector(loc)
    c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    c.data.sensor_fit = "VERTICAL"
    c.data.angle = math.radians(fov)
    c.data.clip_start = 0.005
    scene.camera = c


def main():
    out = arg("--out", os.path.join(REPO, "Builds", "arms-scratch", "prev"))
    os.makedirs(out, exist_ok=True)
    what = arg("--what", "cage,low,high").split(",")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.3, 0.32, 0.35, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    scene.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(40), math.radians(20), math.radians(30))
    scene.collection.objects.link(sun)
    coll = scene.collection
    gc, unused = G.build_right_glove_cage()
    sc = G.build_right_sleeve_cage()
    glove_c = G.cage_object(gc, "Glove_cage", coll, unused)
    sleeve_c = G.cage_object(sc, "Sleeve_cage", coll)
    objs = {"cage": [glove_c, sleeve_c]}
    objs["low"] = [G.subdivided(glove_c, "Glove_low", coll, 1), G.subdivided(sleeve_c, "Sleeve_low", coll, 1)]
    objs["high"] = [G.subdivided(glove_c, "Glove_high", coll, 3), G.subdivided(sleeve_c, "Sleeve_high", coll, 3)]
    print("tris: low glove", G.tri_count(objs["low"][0]), "sleeve", G.tri_count(objs["low"][1]))
    m_g, m_s = clay("ClayG", (0.35, 0.36, 0.38)), clay("ClayS", (0.45, 0.47, 0.52))
    for k, lst in objs.items():
        for o in lst:
            o.data.materials.append(m_g if "Glove" in o.name else m_s)
    W = G.WRIST_BIND
    views = {
        "back": (W + Vector((0.08, 0.02, 0.32)), W + Vector((0.0, 0.07, 0.0))),
        "palm": (W + Vector((0.08, 0.05, -0.32)), W + Vector((0.0, 0.07, 0.0))),
        "side_thumb": (W + Vector((-0.34, 0.05, 0.05)), W + Vector((0.0, 0.05, 0.0))),
        "front": (W + Vector((-0.1, 0.40, 0.12)), W + Vector((0.0, 0.05, 0.0))),
        "arm": (W + Vector((0.55, 0.1, 0.25)), W + Vector((0.0, -0.12, 0.02))),
    }
    for k in what:
        for kk, lst in objs.items():
            for o in lst:
                o.hide_render = kk != k
                if k == "cage":
                    pass
        for vn, (loc, tgt) in views.items():
            cam(scene, loc, tgt, 34.0 if vn != "arm" else 40.0)
            scene.render.filepath = os.path.join(out, f"{k}_{vn}.png")
            bpy.ops.render.render(write_still=True)
    print("done")


main()
