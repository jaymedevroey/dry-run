"""Batch 22, L1 roadworks (zone Roadworks): P44 excavator, P45 trench, P46 spoil, P47 and P48 pallets of pavers,
P49 timber road plate, G14 roadworks ground, X01 boundary (water-filled barriers, mesh fence panels on rubber feet with
clamps, orange mesh across the pavement).

    blender.exe --background --factory-startup --python Art/Blender/Batch22_L1_Roadworks/build.py -- --round 1
    options: --no-render, --views <name,...>, --samples <n>
"""

import json
import math
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import rw_common as C          # noqa: E402
import rw_excavator as EX      # noqa: E402
import rw_fence as F           # noqa: E402
import rw_scene as SC          # noqa: E402
import rw_works as W           # noqa: E402
from drylib import export as E  # noqa: E402
from drylib import render as R  # noqa: E402

E.BUDGET.update({"architecture": 40000, "plant": 20000})
E.TEXEL_PX_PER_M.update({"plant": 512})


def r4(v):
    return [round(float(x), 4) for x in v]


def yaw_of(a, b):
    """Yaw that runs a model's local +x from point a to point b (level x, z)."""
    return round(math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0])) % 360, 3)


def layout():
    """Every instance: (model name, inventory id, level position, yaw, solid)."""
    out = []
    Z = C.ZONE

    def add(model, iid, x, z, yaw, solid, dy=0.0):
        out.append((f"SM_L1_{Z}_{model}", iid, (round(x, 4), round(C.height(x, z) + dy, 4), round(z, 4)), yaw, solid))

    for i in range(6):
        x = C.ACROSS_X0 + C.BARRIER_PITCH / 2 + i * C.BARRIER_PITCH
        add("WaterBarrier_" + ("Red" if i % 2 == 0 else "White"), "X01", x, C.EDGE_Z + C.BARRIER_DEPTH / 2, 0.0, True)
    for i in range(6):
        z = C.QUAY_Z0 + C.BARRIER_PITCH / 2 + i * C.BARRIER_PITCH
        add("WaterBarrier_" + ("White" if i % 2 == 0 else "Red"), "X01", C.QUAY_X, z, 270.0, True)
    lines = [
        ([(x, C.FENCE_Z) for x in C.FENCE_ACROSS] , "MeshPanel_A"),
        ([(x, C.FENCE_Z) for x in C.FENCE_PAVE], "MeshPanel_B_Orange"),
        (C.terrace_joints(), "MeshPanel_C"),
        (C.quay_fence_joints(), "MeshPanel_C"),
    ]
    feet = {}
    for joints, model in lines:
        for a, b in zip(joints, joints[1:]):
            yaw = yaw_of(a, b)
            add(model, "X01", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, yaw, True)
        for k, p in enumerate(joints):
            key = (round(p[0], 3), round(p[1], 3))
            q = joints[k + 1] if k + 1 < len(joints) else joints[k - 1]
            feet.setdefault(key, yaw_of(p, q) if k + 1 < len(joints) else yaw_of(q, p))
            interior = 0 < k < len(joints) - 1 or (model == "MeshPanel_B_Orange" and k == 0)
            if interior:
                for h in (0.35, 1.7):
                    add("FenceClamp", "X01", p[0], p[1], feet[key], False, dy=h)
    for (x, z), yaw in feet.items():
        add("FenceFoot", "X01", x, z, yaw, True)
    for pid, model in (("P44", "Excavator"), ("P45", "Trench"), ("P46", "Spoil"), ("P47", "PalletPavers_A"),
                       ("P48", "PalletPavers_B"), ("P49", "RoadPlate")):
        p = C.PROPS[pid]
        out.append((f"SM_L1_{Z}_{model}", pid, tuple(p["pos"]), float(p["yaw"]), pid in ("P44", "P47", "P48")))
    out.append((f"SM_L1_{Z}_Ground", "G14", (0.0, 0.0, 0.0), 0.0, False))
    return out


def models():
    p = C.PROPS
    return [
        F.barrier("Red"), F.barrier("White"),
        F.panel("MeshPanel_A", C.FENCE_ACROSS[1] - C.FENCE_ACROSS[0]),
        F.panel("MeshPanel_B_Orange", C.FENCE_PAVE[1] - C.FENCE_PAVE[0], orange=True),
        F.panel("MeshPanel_C", 3.5),
        F.panel("MeshPanel_A", C.FENCE_ACROSS[1] - C.FENCE_ACROSS[0], lod=1),
        F.panel("MeshPanel_A", C.FENCE_ACROSS[1] - C.FENCE_ACROSS[0], lod=2),
        F.panel("MeshPanel_B_Orange", C.FENCE_PAVE[1] - C.FENCE_PAVE[0], orange=True, lod=1),
        F.panel("MeshPanel_B_Orange", C.FENCE_PAVE[1] - C.FENCE_PAVE[0], orange=True, lod=2),
        F.panel("MeshPanel_C", 3.5, lod=1),
        F.panel("MeshPanel_C", 3.5, lod=2),
        F.foot(), F.clamp(),
        W.pallet("A", p["P47"]), W.pallet("B", p["P48"]), W.road_plate(p["P49"]), W.spoil(p["P46"]),
        W.trench(p["P45"]), EX.excavator(p["P44"]), W.ground(C.GROUND["G14"]),
    ]

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    views = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 48
    out = os.path.join(C.REVIEW, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "w", encoding="utf-8")

    def log(s):
        line = f"{time.strftime('%H:%M:%S')} {s}"
        print(line)
        logf.write(line + "\n")
        logf.flush()

    log(f"start {' '.join(argv)}")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene = bpy.context.scene
    scene.unit_settings.scale_length = 1.0
    mats = C.build_materials()
    coll = bpy.data.collections.new(C.BATCH)
    scene.collection.children.link(coll)
    built = {}
    metrics = {}
    os.makedirs(C.EXPORT, exist_ok=True)
    for m in models():
        t = time.time()
        E.finish(m, coll, mats)
        fbx = E.export_fbx(m, C.EXPORT)
        built[m.name] = m
        log(f"built {m.name}: {E.triangles(m.obj)} triangles, {len(m.slots)} slots, open edges {m.open_edges}, "
            f"{round(time.time() - t, 1)} s")
    inst = layout()
    for name, iid, pos, yaw, solid in inst:
        built[name].placements.append((iid, pos, yaw, "placement.json"))
    for name, m in built.items():
        metrics[name] = E.metrics(m, os.path.join(C.EXPORT, name + ".fbx"), C.REPO)
    ex = built[f"SM_L1_{C.ZONE}_Excavator"]
    bx = metrics[ex.name]["bounds_unity"]
    jb = C.EXC["size"]
    over = {ax: round(max(0.0, s - j), 3) for ax, s, j in zip("xyz", bx["size"], jb)}
    p44_note = {"json_box_size": jb, "model_bounds_min": bx["min"], "model_bounds_max": bx["max"],
                "model_size": bx["size"], "exceeds_json_box_by_m": over,
                "why": "integrator ruling (round 5): the JSON box was a grey-box placeholder and P44 is unreachable set "
                       "dressing behind the fence, so the excavator is posed and sized as concept_01 shows it: full-size "
                       "machine, boom raised to about 4.8 m, upper body slewed so the bucket rests on the plate P49",
                "pose": ex.notes}
    import mathutils
    tj = C.terrace_joints()
    mw = mathutils.Matrix.Translation(C.to_b(C.EXC["pos"])) @ mathutils.Matrix.Rotation(-math.radians(C.EXC["yaw"]), 4, "Z")
    dmin = min(min(C._seg_dist((mw @ v.co).x, (mw @ v.co).y, a, b) for a, b in zip(tj, tj[1:]))
               for v in ex.obj.data.vertices if v.co.z < 2.3)
    p44_note["clearance_to_terrace_fence_line_m"] = round(dmin, 3)
    log(f"P44 bounds {bx['size']}, over the JSON box {over}, fence clearance {dmin:.3f} m, {ex.notes}")
    placement = {
        "notes": {"P44": p44_note},        "batch": C.BATCH,
        "zone": C.ZONE,
        "frame": "level coordinates (docs/level/L1_block.json): x east, y up, z north, metres; yaw degrees about +y "
                 "as Unity (local +z turns towards +x); FBX read by Unity as (x, z, y) of Blender, scale 1",
        "models": {n: {"triangles": metrics[n]["triangles"], "slots": metrics[n]["material_slots"],
                       "bounds_size": metrics[n]["bounds_unity"]["size"], "role": built[n].role} for n in built},
        "instances": [{"model": n, "id": iid, "position": list(pos), "yaw": yaw, "scale": [1, 1, 1], "solid": solid}
                      for n, iid, pos, yaw, solid in inst],
        "colliders": {"X01": "box wall 2.0 m on the barrier line z 17.5 from x -11.0 to the house front at x 0.01 "
                             "(L1_block boundary.segments); the instances marked solid are what a person would bump into"},
        "slots_new": {k: {kk: vv for kk, vv in v.items() if kk != "kind"} for k, v in C.NEW_SLOTS.items()},
        "slots_kit_standin": list(C.KIT_STANDINS),
    }
    with open(os.path.join(C.EXPORT, "placement.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(placement, fh, indent=1)
    with open(os.path.join(C.EXPORT, "metrics.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(metrics, fh, indent=1)
    log(f"exported {len(built)} models, {len(inst)} instances")
    # set up the review scene: one linked object per instance
    for o in list(coll.objects):
        coll.objects.unlink(o)
    place = bpy.data.collections.new("Placed")
    scene.collection.children.link(place)
    for n, iid, pos, yaw, solid in inst:
        o = bpy.data.objects.new(f"{n}.{iid}", built[n].obj.data)
        o.location = C.to_b(pos)
        o.rotation_euler = (0.0, 0.0, -math.radians(yaw))
        place.objects.link(o)
    ctx, lit = SC.build(scene)
    day, night = SC.keys(scene)
    path = os.path.join(out, "roadworks.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    if no_render:
        log("no render")
        return
    R.setup_cycles(scene, samples=samples, res=(1280, 720))
    shots = [("concept_crop", "day"), ("concept_full", "day"), ("eye_pavement", "day"), ("eye_cafe", "day"),
             ("eye_shelter", "day"), ("close_barrier", "day"), ("close_excavator", "day"), ("eye_pavement", "night"),
             ("concept_crop", "night")]
    for view, phase in shots:
        if views and view not in views and f"{view}_{phase}" not in views:
            continue
        SC.apply_key(scene, day, night, phase, lit)
        scene.view_settings.exposure = 0.25 if phase == "day" else 2.0
        if view == "concept_crop":
            cam, res = SC.concept_camera(scene, "CamConceptCrop", SC.CROP)
        elif view == "concept_full":
            cam, res = SC.concept_camera(scene, "CamConcept")
        else:
            cam, res = SC.eye_camera(scene, "Cam_" + view, *SC.EYES[view])
        scene.camera = cam
        for o in ctx.objects:
            if o.get("far_bank"):
                o.hide_render = view.startswith("concept")      # the far bank is not drawn from the concept camera
        scene.render.resolution_x, scene.render.resolution_y = res
        R.render(scene, os.path.join(out, f"{view}_{phase}.png"), log)
    log("done")


main()