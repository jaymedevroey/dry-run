"""Batch11, first-person arms: SK_Player_Arms_A (both arms, gloved), rig, grip actions, bake, export, review set.

    blender --background --factory-startup --python Art/Blender/Batch11_FirstPersonArms/build.py -- --stage <s> [--round 1]
    stages: rigtest (deformation poses, clay), grips (FP clay of every pose), bake, export, review (everything)
Long runs go through run.ps1 (detached). Method and findings: METHOD.md in this folder.
"""

import importlib
import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(REPO, "Tools", "blender")]

import armgeo as G       # noqa: E402
import armrig as AR      # noqa: E402
import poses as PO       # noqa: E402

BATCH = "Batch11_FirstPersonArms"
NAME = "SK_Player_Arms_A"
LOGF = None


def arg(name, default=None):
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if name in a:
        i = a.index(name)
        return a[i + 1] if i + 1 < len(a) and not a[i + 1].startswith("--") else True
    return default


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, "a", encoding="utf-8") as f:
            f.write(s + "\n")


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def join(objs, name):
    for o in bpy.context.scene.objects:
        o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def build_arms():
    """Cages, low (both arms, one object, skinned), high (right arm only, for the bake), armature."""
    c_work = coll("ArmsWork")
    gc, unused = G.build_right_glove_cage()
    sc = G.build_right_sleeve_cage()
    glove_c = G.cage_object(gc, "Glove_R_cage", c_work, unused)
    sleeve_c = G.cage_object(sc, "Sleeve_R_cage", c_work)
    glove_lo = G.subdivided(glove_c, "Glove_R_low", c_work, 1)
    sleeve_lo = G.subdivided(sleeve_c, "Sleeve_R_low", c_work, 1)
    for o in (glove_c, sleeve_c):
        o.hide_render = True
        o.hide_viewport = True
    return dict(glove_cage=glove_c, sleeve_cage=sleeve_c, glove_lo=glove_lo, sleeve_lo=sleeve_lo)


def assemble(parts, c_out):
    """Right low (glove + sleeve) mirrored to the left, all four joined into the skinned mesh; armature."""
    gl, sl = parts["glove_lo"], parts["sleeve_lo"]
    gl_l = G.mirror_object(gl, "Glove_L_low", gl.users_collection[0])
    sl_l = G.mirror_object(sl, "Sleeve_L_low", sl.users_collection[0])
    copies = []
    for o in (gl, sl, gl_l, sl_l):
        c = bpy.data.objects.new(o.name + "_j", o.data.copy())
        c_out.objects.link(c)
        copies.append(c)
    mesh = join(copies, NAME + "_Mesh")
    arm = AR.build_armature(c_out)
    AR.skin(mesh, arm)
    return arm, mesh


def setup_scene(samples=32, res=(1920, 1080)):
    scene = bpy.context.scene
    from drylib import render as R
    R.setup_cycles(scene, samples=samples, res=res)
    return scene


def clay_mat(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = 0.55
    return m


def camera(scene, name, mw, fov_v, clip=0.02):
    c = bpy.data.objects.get(name)
    if c is None:
        c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        scene.collection.objects.link(c)
    c.matrix_world = mw
    c.data.sensor_fit = "VERTICAL"
    c.data.angle = math.radians(fov_v)
    c.data.clip_start = clip
    c.data.clip_end = 200.0
    scene.camera = c
    return c


CAM_LOCAL = Matrix.Rotation(math.radians(90.0), 4, "X")   # a Blender camera looking along the rig's +Y, +Z up


def render(scene, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    log(f"  rendered {os.path.basename(path)} in {time.time() - t:.1f} s")


def measure(glove_lo):
    """Breadth of the low glove (limit surface) across each finger at its PIP and DIP, and the hand's breadth at the
    knuckles and wrist, against the targets (Greiner + glove)."""
    import numpy as np
    co = np.array([tuple(glove_lo.matrix_world @ v.co) for v in glove_lo.data.vertices], dtype=float) - np.array(tuple(G.WRIST_BIND))
    co *= 1000.0
    res = {}
    for name in G.FINGERS:
        o, x, y, z = G.finger_frame(name)
        J = G.finger_joints(name)
        for k, tag in ((1, "pip"), (2, "dip")):
            rel = co - J[k]
            sel = np.abs(rel @ y) < 2.5
            sel &= np.linalg.norm(rel - np.outer(rel @ y, y), axis=1) < 25
            if sel.sum():
                w = rel[sel] @ x
                h = rel[sel] @ z
                res[f"{name}_{tag}"] = (round(float(w.max() - w.min()), 1), round(float(h.max() - h.min()), 1), round(2 * G.FDATA[name][tag], 1))
    for yy, tag in ((80.0, "knuckles"), (0.0, "wrist")):
        sel = np.abs(co[:, 1] - yy) < 3
        res[tag] = (round(float(co[sel, 0].max() - co[sel, 0].min()), 1), round(float(co[sel, 2].max() - co[sel, 2].min()), 1))
    log("measure (breadth, thickness, target breadth) mm:", json.dumps(res))
    return res


# ---------------------------------------------------------------------------------------------------- stages

def stage_rigtest(out):
    scene = setup_scene(32, (1280, 960))
    c_out = coll("Arms")
    parts = build_arms()
    arm, mesh = assemble(parts, c_out)
    for o in list(coll("ArmsWork").objects):
        o.hide_render = True
    mesh.data.materials.clear()
    mesh.data.materials.append(clay_mat("Clay", (0.42, 0.43, 0.45)))
    log("low tris", G.tri_count(mesh))
    measure(parts["glove_lo"])
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.25, 0.27, 0.3, 1)
    scene.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(35), math.radians(-25), math.radians(20))
    scene.collection.objects.link(sun)
    rest = AR.rest_mats(arm)
    W = G.WRIST_BIND
    tests = {
        "flat": dict(shape="flat"), "fist": dict(shape="fist"), "pinch": dict(shape="pinch"),
        "wrist_flex60": dict(shape="relaxed", wrist=-60.0), "wrist_ext60": dict(shape="relaxed", wrist=60.0),
        "relaxed": dict(shape="relaxed"),
    }
    views = {"34": (Vector((0.24, 0.32, 0.20)), Vector((0.0, 0.07, 0.0))),
             "palm": (Vector((0.05, 0.28, -0.26)), Vector((0.0, 0.07, -0.01))),
             "side": (Vector((-0.34, 0.12, 0.02)), Vector((0.0, 0.05, -0.01)))}
    for tn, spec in tests.items():
        rots = {}
        for side in AR.SIDES:
            PO.apply_shape(rots, side, spec["shape"])
            if "wrist" in spec:
                rots["Hand" + side] = Quaternion(Vector((1, 0, 0)), math.radians(spec["wrist"]))
        AR.apply_pose(arm, rots)
        for vn, (loc, tgt) in views.items():
            if tn.startswith("wrist") and vn == "palm":
                continue
            loc, tgt = W + loc, W + tgt
            d = tgt - loc
            mw = Matrix.Translation(loc) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
            camera(scene, "Cam", mw, 34.0, 0.005)
            render(scene, os.path.join(out, f"deform_{tn}_{vn}.png"))


TOOLS = ("SM_Tool_LockPick_Set", "SM_Tool_Crowbar_A", "SM_Tool_Drill_Mag_A", "SM_Tool_GlassCutter_A")
ACTIONS = [  # (action, tool, mode)
    ("Empty", None, "rest"),
    ("LockPick_Rest", "SM_Tool_LockPick_Set", "rest"), ("LockPick_Work", "SM_Tool_LockPick_Set", "work"),
    ("Crowbar_Rest", "SM_Tool_Crowbar_A", "rest"), ("Crowbar_Work", "SM_Tool_Crowbar_A", "work"),
    ("Drill_Rest", "SM_Tool_Drill_Mag_A", "rest"), ("Drill_Work", "SM_Tool_Drill_Mag_A", "work"),
    ("Cutter_Rest", "SM_Tool_GlassCutter_A", "rest"), ("Cutter_Work", "SM_Tool_GlassCutter_A", "work"),
    ("LockPick_RestProposed", "SM_Tool_LockPick_Set", "rest"), ("Crowbar_RestProposed", "SM_Tool_Crowbar_A", "rest"),
    ("Drill_RestProposed", "SM_Tool_Drill_Mag_A", "rest"), ("Cutter_RestProposed", "SM_Tool_GlassCutter_A", "rest"),
]


def load_tools(c_tools):
    from drylib import materials as MAT
    import heldtools as HT
    mats = MAT.build_all()
    MAT.build_tool_details(mats)
    tools = {}
    for n in TOOLS:
        t = HT.import_tool(n, c_tools, mats)
        t.items = HT.items(t)
        t.show(False)
        tools[n] = t
    return tools, mats


def solve_action(name, tool, mode, arm, skin, tools, rest_override=None):
    import actions as A
    import heldtools as HT
    for t in tools.values():
        t.reset()
        t.show(False)
    if tool is None:
        return A.empty(arm, skin)
    t = tools[tool]
    fn = {"SM_Tool_LockPick_Set": A.lockpick, "SM_Tool_Crowbar_A": A.crowbar, "SM_Tool_Drill_Mag_A": A.drill,
          "SM_Tool_GlassCutter_A": A.cutter}[tool]
    if name.endswith("Proposed"):
        rest_override = HT.REST_PROPOSED
    return fn(arm, skin, t, t.items, mode, rest_override)


def stage_grips(out):
    import grips as GR
    scene = setup_scene(48, (1920, 1080))
    c_out = coll("Arms")
    parts = build_arms()
    arm, mesh = assemble(parts, c_out)
    for o in list(coll("ArmsWork").objects):
        o.hide_render = True
    mesh.data.materials.clear()
    mesh.data.materials.append(clay_mat("Clay", (0.30, 0.31, 0.33)))
    tools, mats = load_tools(coll("Tools"))
    skin = GR.Skin(mesh, arm)
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.37, 0.40, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
    scene.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 2.5
    sun.rotation_euler = (math.radians(40), math.radians(-30), math.radians(25))
    scene.collection.objects.link(sun)
    only = arg("--only")
    report = {}
    for name, tool, mode in ACTIONS:
        if only and name not in only.split(","):
            continue
        t0 = time.time()
        ctx = solve_action(name, tool, mode, arm, skin, tools)
        AR.apply_pose(arm, ctx.rots, ctx.locs)
        report[name] = ctx.report
        log(name, f"solved in {time.time() - t0:.1f} s", json.dumps(ctx.report, default=str)[:1500])
        import heldtools as HT
        fov = HT.VIEW_FOV if mode == "rest" else HT.WORLD_FOV
        camera(scene, "Cam", ctx.cam.blender() @ CAM_LOCAL, fov, 0.02)
        render(scene, os.path.join(out, f"fp_{name}.png"))
        if arg("--orbit"):
            pose = AR.fk(arm, ctx.rots, ctx.locs)
            for side in AR.SIDES:
                hp = arm.matrix_world @ (pose["Hand" + side] @ Vector((0, 0.06, 0)))
                rw = ctx.cam.blender().to_3x3()
                sx = 1.0 if side == "_R" else -1.0
                for vn, off in (("a", Vector((0.30 * sx, 0.10, 0.12))), ("b", Vector((0.05, 0.32, 0.05))),
                                ("c", Vector((-0.1 * sx, -0.05, -0.32)))):
                    loc = hp + rw @ off
                    d = hp - loc
                    mw = Matrix.Translation(loc) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
                    camera(scene, "Cam", mw, 40.0, 0.01)
                    scene.render.resolution_x, scene.render.resolution_y = 800, 600
                    render(scene, os.path.join(out, f"orbit_{name}{side}_{vn}.png"))
                    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    with open(os.path.join(out, "grips.json"), "w") as f:
        json.dump(report, f, indent=1, default=str)


def main():
    global LOGF
    stage = arg("--stage", "rigtest")
    rnd = int(arg("--round", 1))
    out = arg("--out", os.path.join(REPO, "Builds", "art-review", BATCH, f"round{rnd}"))
    if stage in ("rigtest", "grips"):
        out = os.path.join(REPO, "Builds", "arms-scratch", stage)
    os.makedirs(out, exist_ok=True)
    LOGF = os.path.join(out, f"{stage}.log")
    open(LOGF, "w").close()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    {"rigtest": stage_rigtest, "grips": stage_grips}[stage](out)
    log(f"done {stage} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
