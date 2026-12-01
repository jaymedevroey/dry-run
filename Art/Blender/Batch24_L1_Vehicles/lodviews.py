"""Batch 24 LOD views (walk of 01-12): every vehicle's exported LOD0, LOD1 and LOD2 FBX imported back and rendered in
the review set of build.py (day sky, soft sun, wet asphalt) from its front34 and rear34 cameras, with the review
materials (paint over the Wear road film), so each level of what Unity draws can be put beside the Blender render.

    blender.exe --background --factory-startup --python Art/Blender/Batch24_L1_Vehicles/lodviews.py -- [--out DIR] [--prefix P] [--src DIR]
Writes <DIR>/<P>_veh_<model>_<view>_lod<n>.jpg (default Builds/l1-ref/show, prefix blender).
"""

import os
import re
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B                       # noqa: E402  (sets the drylib path)
from drylib import render as R          # noqa: E402

MODELS = ("PanelVan", "Estate", "Hatchback", "Saloon")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(B.REPO, "Builds", "l1-ref", "show")
    prefix = argv[argv.index("--prefix") + 1] if "--prefix" in argv else "blender"
    os.makedirs(out, exist_ok=True)
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    mats = B.build_materials()
    R.setup_cycles(scene, samples=40, res=(1280, 720))
    scene.view_settings.view_transform = "AgX"
    lc = B._coll(scene, "ReviewLights")
    B.ground(scene, B._coll(scene, "ReviewGround"))
    B.world_sky(scene, "day")
    R.light(scene, lc, "soft_sun", "SUN", (0, 0, 30), target=(-8, -14, 0), power=2.2, colour="#EDEFF2", angle=35)
    folder = argv[argv.index("--src") + 1] if "--src" in argv else os.path.join(B.REPO, "Art", "Export", B.BATCH)
    for name in MODELS:
        for lod in range(3):
            path = os.path.join(folder, f"SM_L1_Vehicles_{name}" + (f"_LOD{lod}" if lod else "") + ".fbx")
            before = set(bpy.data.objects)
            bpy.ops.import_scene.fbx(filepath=path, axis_forward="Z", axis_up="Y")
            new = [o for o in bpy.data.objects if o not in before]
            for o in new:
                if o.type != "MESH":
                    continue
                for s in o.material_slots:
                    base = re.sub(r"\.\d+$", "", s.material.name) if s.material else None
                    if base in mats:
                        s.material = mats[base]
            bpy.context.view_layer.update()
            pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
            mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            W, L = mx.x - mn.x, mx.y - mn.y
            c = (mn + mx) / 2
            for view, sgn in (("front34", 1.0), ("rear34", -1.0)):
                d = Vector((1.0, 1.15, 0)).normalized() * sgn
                loc = Vector((c.x + sgn * W / 2, c.y + sgn * L / 2, 0)) + d * 2.5
                loc.z = mn.z + 1.65
                tgt = Vector((c.x, c.y + sgn * L * 0.08, mn.z + (0.62 if sgn > 0 else 0.66)))
                R.camera(scene, "Cam", loc, tgt, fov=50.0)
                png = os.path.join(out, f"_{prefix}_{name}_{view}_lod{lod}.png")
                R.render(scene, png)
                img = bpy.data.images.load(png)
                fmt = scene.render.image_settings.file_format
                scene.render.image_settings.file_format = "JPEG"
                scene.render.image_settings.quality = 90
                img.save_render(os.path.join(out, f"{prefix}_veh_{name}_{view}_lod{lod}.jpg"), scene=scene)
                scene.render.image_settings.file_format = fmt
                bpy.data.images.remove(img)
                os.remove(png)
            for o in new:
                bpy.data.objects.remove(o, do_unlink=True)
    print("lodviews done")


if __name__ == "__main__":
    main()
