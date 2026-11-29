"""Batch11 round 2: the batch 08 drill's carry handle refitted to take a gloved hand (integrator ruling of 29-11-2026).

    blender --background --factory-startup --python Art/Blender/Batch11_FirstPersonArms/drill_refit.py

Builds only SM_Tool_Drill_Mag_A from Art/Blender/Batch08_ToolsGear/tools_b.py (the handle is the only change there),
re-exports its FBX and LODs into Art/Export/Batch08_ToolsGear, replaces only its entry in that folder's metrics.json,
and renders the handle before (the FBX on disk when this runs) and after into the Batch11 review folder.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
B8 = os.path.join(REPO, "Art", "Blender", "Batch08_ToolsGear")
sys.path[:0] = [B8, os.path.join(REPO, "Tools", "blender")]
EXPORT8 = os.path.join(REPO, "Art", "Export", "Batch08_ToolsGear")
NAME = "SM_Tool_Drill_Mag_A"
OUT = os.path.join(REPO, "Builds", "art-review", "Batch11_FirstPersonArms", "round2")
VIEWS = {"34": ((0.55, -0.45, 0.62), (0.0, -0.111, 0.44)), "side": ((0.70, -0.111, 0.47), (0.0, -0.111, 0.44)),
         "end": ((0.05, 0.55, 0.50), (0.0, -0.111, 0.44))}


def log(*a):
    print(*a, flush=True)


def setup(scene):
    from drylib import render as R
    R.setup_cycles(scene, samples=48, res=(1200, 900))
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.56, 0.58, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    scene.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(40), math.radians(-20), math.radians(30))
    scene.collection.objects.link(sun)


def shoot(scene, tag):
    for vn, (loc, tgt) in VIEWS.items():
        cam = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        if cam.name not in scene.collection.objects:
            scene.collection.objects.link(cam)
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Z").to_euler()
        cam.data.lens = 50
        cam.data.clip_start = 0.01
        scene.camera = cam
        scene.render.filepath = os.path.join(OUT, f"drill_handle_{tag}_{vn}.png")
        bpy.ops.render.render(write_still=True)
        log("rendered", scene.render.filepath)


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup(scene)
    # before: the FBX as it is on disk (batch 08 round 3), in the Blender frame of the batch (z up the column)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(EXPORT8, NAME + ".fbx"), use_manual_orientation=True,
                             axis_forward="Z", axis_up="Y", global_scale=1.0, bake_space_transform=False)
    new = [o for o in bpy.data.objects if o not in before]
    root = next(o for o in new if o.parent is None and o.name.startswith(NAME))
    root.matrix_world = Matrix()          # imported with the batch's axis settings: the column along Blender z
    shoot(scene, "before")
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    # after: built from the batch 08 script with the refitted handle
    import common as C
    import tools_b
    import build as b8
    from drylib import materials as MAT
    materials = MAT.build_all()
    MAT.build_tool_details(materials)
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    t = tools_b.drill()
    C.realize(t, coll, materials)
    b8.pose(t, "rest")
    b8.place(t, Matrix.Identity(4))
    shoot(scene, "after")
    fbx = C.export_tool(t, EXPORT8, nested=True)
    trip = b8.roundtrip(t, fbx, log, nested=True)
    b8.pose(t, "rest")
    b8.place(t, Matrix.Identity(4))
    entry = b8.tool_metrics(t, fbx)
    if t.lods:
        entry["lods"] = [dict(d, fbx=os.path.relpath(d["fbx"], REPO).replace("\\", "/")) for d in C.export_lods(t, EXPORT8)]
    entry["fbx_round_trip"] = trip
    entry["fbx_hierarchy"] = trip.get("mode")
    mpath = os.path.join(EXPORT8, "metrics.json")
    m = json.load(open(mpath, encoding="utf-8"))
    old = m["models"][NAME]
    for k in ("status", "round3_fixes", "notes"):
        if k in old and k not in entry:
            entry[k] = old[k]
    entry["batch11_refit"] = {
        "date": "29-11-2026", "by": "Batch11_FirstPersonArms round 2 (integrator ruling on the arms review round 1)",
        "change": "carry handle only: 120 mm between the posts' inner faces (was 54 mm between the corner radii), "
                  "30 mm rubber grip sleeve on the 21 mm tube, 35 mm clear over the top plate (was 25 mm), posts on two "
                  "cast feet with two M5 cap screws each; Grip_L moved from (0, 0.444, -0.111) to (0, 0.458, -0.111) "
                  "Unity local",
        "source": "CCOHS, Hand Tool Ergonomics - Tool Design (ccohs.ca/oshanswers/ergonomics/handtools/tooldesign.html): "
                  "handles not less than 100 mm, about 120 mm recommended, gloves need longer handles; 30 to 50 mm "
                  "diameter for a power grip",
        "triangles_before": old.get("triangles"), "triangles_after": entry.get("triangles")}
    m["models"][NAME] = entry
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2, default=str)
    log("drill refit:", json.dumps({k: entry.get(k) for k in ("triangles", "budget", "within_budget", "size_unity")}),
        "round trip", json.dumps(trip)[:300])


if __name__ == "__main__":
    main()
