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
ACTIONS = [  # (action, tool, mode): the static clips of the animation contract (M6-player-arms-anim 2)
    ("Empty_Rest", None, "rest"),
    ("LockPick_Rest", "SM_Tool_LockPick_Set", "rest"), ("LockPick_Work", "SM_Tool_LockPick_Set", "work"),
    ("Crowbar_Rest", "SM_Tool_Crowbar_A", "rest"), ("Crowbar_Work", "SM_Tool_Crowbar_A", "work"),
    ("Drill_Rest", "SM_Tool_Drill_Mag_A", "rest"), ("Drill_Work", "SM_Tool_Drill_Mag_A", "work"),
    ("Cutter_Rest", "SM_Tool_GlassCutter_A", "rest"), ("Cutter_Work", "SM_Tool_GlassCutter_A", "work"),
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
    import pose3 as P3
    t = tools[tool]
    kind = name.split("_")[0]
    # round 3 (rulings v2): the viewmodel poses of pose3; the round 2 solvers in actions.py are kept for reference
    return (P3.rest if mode == "rest" else P3.work)(kind, arm, skin, t, t.items)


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
    import actions as A
    import review as RVW
    A.OBSTACLES = RVW.load_b8().build_standins(coll("Stands"), mats)
    import heldtools as HT
    HT.move_keyway(A.OBSTACLES)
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
    gposes = {}
    for name, tool, mode in ACTIONS:
        if only and name not in only.split(","):
            continue
        t0 = time.time()
        ctx = solve_action(name, tool, mode, arm, skin, tools)
        AR.apply_pose(arm, ctx.rots, ctx.locs)
        gposes[name] = (dict(ctx.rots), dict(ctx.locs))
        if tool:
            import review as RVW
            holding = [s for s in AR.SIDES if "nothing" not in ctx.report["hands"].get(s, {}).get("holds", "nothing")]
            ctx.report["fit"] = RVW.fit_numbers(ctx, arm, mesh, [tools[tool]], holding)
        report[name] = ctx.report
        log(name, f"solved in {time.time() - t0:.1f} s", json.dumps(ctx.report, default=str)[:1500])
        if tool:
            f_ = ctx.report["fit"]
            log(f"  FIT {name}: worst penetration {f_['worst_penetration_mm']} mm, inside >0.5 mm "
                f"{f_['vertices_inside_over_0p5mm']}; " + "; ".join(
                    f"{s} contacts {f_[s]['segments_within_3mm']}" for s in holding) + "; stand: " +
                str(ctx.report.get("stand", "level")))
        import heldtools as HT
        fov = HT.VIEW_FOV        # round 3c: rest and work at 55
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
    jc = joint_check(gposes, report)
    log("JOINT CHECK worst per action: " + json.dumps(jc["worst_per_action"]))
    log("JOINT CHECK failures: " + json.dumps(jc["failures"]))
    report["_joint_check"] = jc
    with open(os.path.join(out, "grips.json"), "w") as f:
        json.dump(report, f, indent=1, default=str)


EXPORT = os.path.join(REPO, "Art", "Export", BATCH)
CACHE = os.path.join(REPO, "Builds", "arms-cache")
TEX = "Player_Arms_A"


def stage_bake(out):
    import numpy as np
    import armdetail as D
    import armtex as TX
    from drylib import bake as BK
    scene = setup_scene(16, (1920, 1080))
    os.makedirs(EXPORT, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    parts = build_arms()
    lows = [parts["glove_lo"], parts["sleeve_lo"]]
    TX.unwrap(lows)
    TX.save_uvs(lows, os.path.join(CACHE, "uv.npz"))
    for o in lows:
        log(f"  {o.name}: {G.tri_count(o)} triangles, texel density {BK.texel_density(o, TX.PX)}")
    c_hi = coll("High")
    gh, gd = TX.build_high(parts["glove_cage"], "Glove_R_high", c_hi, False, 4, log)
    sh, sd = TX.build_high(parts["sleeve_cage"], "Sleeve_R_high", c_hi, True, 4, log)
    bake_dir = os.path.join(CACHE, "bake")
    maps, rep = BK.run([(lows[0], gh), (lows[1], sh)], bake_dir, "arms", D.CLASS_NAMES, cage_mm=3.0, ray_mm=5.0,
                       ao_mm=8.0, edge_mm=1.0, px=TX.PX, log=log, wide_cage_mm=7.5,
                       cages={"Glove_R_low": 3.0, "Sleeve_R_low": 7.0})
    ids, count = BK.raster(lows, TX.PX)
    rep["wide_cage_texels"] = BK.merge_wide(maps, ids)
    flat = BK.flatten_rest(maps, ids)
    np.savez_compressed(os.path.join(CACHE, "maps.npz"), **{k: v for k, v in maps.items()})
    rids, pos, nrm = TX.raster_attr(lows, TX.PX)
    files, stats, nmap = TX.compose(maps, ids, count, pos, nrm, EXPORT, TEX, log)
    saved = BK.load_png(files["N"])
    chk, inward, unusable = BK.checks(maps, ids, count, normal_png=saved, flattened=flat)
    rep["checks"] = chk
    rep["classes"] = stats
    rep["high_displacement_mm"] = {"glove": [round(float(gd.min()), 2), round(float(gd.max()), 2)],
                                   "sleeve": [round(float(sd.min()), 2), round(float(sd.max()), 2)]}
    rep["high_vertices"] = {"glove": len(gh.data.vertices), "sleeve": len(sh.data.vertices)}
    rep["texel_density"] = {o.name: BK.texel_density(o, TX.PX) for o in lows}
    rep["texel_mm"] = round(TX.texel_size_mm(ids, pos), 4)
    import numpy as np
    for nm_, m_ in (("check_inward.png", inward), ("check_unusable.png", unusable)):
        im = np.zeros((TX.PX, TX.PX, 3))
        im[ids >= 0] = 0.25
        im[m_] = (1, 0, 0)
        TX._save_rgb(im, os.path.join(bake_dir, nm_), srgb=False)
    with open(os.path.join(CACHE, "bake.json"), "w") as f:
        json.dump(rep, f, indent=1, default=str)
    log("bake checks", json.dumps(chk))
    if chk["inward_texels"] > 0 or chk["unusable_pct"] > 3.0:
        log("BAKE CHECK FAILED")


def u_vec(v):
    return [round(float(v[0]), 4), round(float(v[2]), 4), round(float(v[1]), 4)]


def bone_report(arm, pose, name):
    m = pose[name]
    return {"position_unity_cam": u_vec(m.translation), "forward_unity_cam": u_vec(m.to_3x3() @ Vector((0, 1, 0))),
            "up_unity_cam": u_vec(m.to_3x3() @ Vector((0, 0, 1)))}


def studio_set(scene, out, arm, mesh, mats, st, tools, arm_mat):
    from drylib import review as RV
    from drylib import render as R
    for t in tools.values():
        t.show(False)
    st["coll"].hide_render = True
    st["day"].hide_render = True
    st["night"].hide_render = True
    st["torch"].data.energy = 0.0
    R.world(scene, "#8A9099", 0.35)
    scene.view_settings.exposure = 0.0
    _, cove, lights = RV.studio(scene, mats)
    # raised 1 m over the cove's floor so the views from below (palms) stay above it
    arm.matrix_world = Matrix.Translation((0.0, 0.0, 2.05))
    centre = Vector((0.0, 0.25, 1.58))
    clay = clay_mat("Clay_Studio", (0.42, 0.43, 0.45))
    wire = bpy.data.materials.new("Wire_Studio")
    wire.use_nodes = True
    nt = wire.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.6
    wf = nt.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 1.2
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.55, 0.56, 0.58, 1)
    mix.inputs["B"].default_value = (0.05, 0.05, 0.06, 1)
    nt.links.new(wf.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    views = {}

    def shot(fname, d, elev, dist, fov=28.0, target=None, mat=None):
        tgt = target or centre
        dd = Vector((d[0], d[1], 0)).normalized()
        RV._place_studio(cove, lights, tgt, dd, 0.45)
        e = math.radians(elev)
        loc = tgt + Vector((dd.x * math.cos(e), dd.y * math.cos(e), math.sin(e))) * dist
        R.camera(scene, "StudioCam", loc, tgt, fov=fov)
        scene.camera.data.clip_start = 0.01
        mesh.data.materials[0] = mat or arm_mat
        render(scene, os.path.join(out, fname))
        views[fname] = {"camera": [round(x, 3) for x in loc], "target": [round(x, 3) for x in tgt], "fov_v_deg": fov}

    rots = {}
    for side in AR.SIDES:
        PO.apply_shape(rots, side, "relaxed")
    AR.apply_pose(arm, rots)
    shot(f"{NAME}_34.png", (0.7, 1.0), 25, 1.6)
    shot(f"{NAME}_back_34.png", (-0.5, -1.0), 30, 1.6)
    shot(f"{NAME}_backs.png", (0.05, 1.0), 72, 1.2)
    shot(f"{NAME}_palms.png", (0.05, 1.0), -55, 1.1)
    shot(f"{NAME}_clay_34.png", (0.7, 1.0), 25, 1.6, mat=clay)
    shot(f"{NAME}_wire_34.png", (0.7, 1.0), 25, 1.6, mat=wire)
    hand_c = Vector((0.19, 0.335, 1.52))
    shot(f"{NAME}_hand_close_34.png", (0.8, 1.0), 30, 0.55, target=hand_c)
    shot(f"{NAME}_hand_close_palm.png", (0.3, 1.0), -50, 0.5, target=hand_c)
    shot(f"{NAME}_hand_close_clay.png", (0.8, 1.0), 30, 0.55, target=hand_c, mat=clay)
    shot(f"{NAME}_hand_close_wire.png", (0.8, 1.0), 30, 0.55, target=hand_c, mat=wire)
    tests = {"fist": dict(shape="fist"), "flat": dict(shape="flat"), "pinch": dict(shape="pinch"),
             "wrist_flex60": dict(shape="relaxed", wrist=-60.0), "wrist_ext60": dict(shape="relaxed", wrist=60.0)}
    for tn, spec in tests.items():
        rots = {}
        for side in AR.SIDES:
            PO.apply_shape(rots, side, spec["shape"])
            if "wrist" in spec:
                rots["Hand" + side] = Quaternion(Vector((1, 0, 0)), math.radians(spec["wrist"]))
        AR.apply_pose(arm, rots)
        shot(f"deform_{tn}.png", (1.0, 0.9) if "wrist" in tn else (0.8, 1.0), 20 if "wrist" in tn else 35, 0.6,
             target=hand_c + Vector((0, 0.02, 0)))
        shot(f"deform_{tn}_clay.png", (1.0, 0.9) if "wrist" in tn else (0.8, 1.0), 20 if "wrist" in tn else 35, 0.6,
             target=hand_c + Vector((0, 0.02, 0)), mat=clay)
    mesh.data.materials[0] = arm_mat
    AR.apply_pose(arm, {})
    arm.matrix_world = Matrix()
    for o in list(bpy.data.collections["Studio"].objects):
        o.hide_render = True
    st["coll"].hide_render = False
    return views


def stage_review(out):
    import actions as A
    import armtex as TX
    import grips as GR
    import heldtools as HT
    import review as RVW
    from drylib import bake as BK
    samples = int(arg("--samples", 64))
    # session 2: the world passes in _tmp are reused within a run only (a pass left from an earlier run carries that
    # run's exposure and key)
    import shutil
    shutil.rmtree(os.path.join(out, "_tmp"), ignore_errors=True)
    scene = setup_scene(samples, (1920, 1080))
    parts = build_arms()
    lows = [parts["glove_lo"], parts["sleeve_lo"]]
    TX.load_uvs(lows, os.path.join(CACHE, "uv.npz"))
    c_out = coll("Arms")
    arm, mesh = assemble(parts, c_out)
    for o in list(coll("ArmsWork").objects):
        o.hide_render = True
    tools, mats = load_tools(coll("Tools"))
    arm_mat = TX.material("M_Player_Arms_A", EXPORT, TEX)
    mesh.data.materials.clear()
    mesh.data.materials.append(arm_mat)
    skin = GR.Skin(mesh, arm)
    st = RVW.build_set(scene, mats, log)
    cam_obj = camera(scene, "FPCam", Matrix(), HT.WORLD_FOV, 0.02)
    A.REST_STAND = RVW.SHOWROOM_STAND
    held = [mesh] + [o for t in tools.values() for o in t.objs.values() if o.type == "MESH"]
    for k_ in ("day", "night"):
        if arg(f"--fill-{k_}"):
            RVW.FILL_URP[k_] = float(arg(f"--fill-{k_}"))
    RVW.FILL_W = {k_: 4.0 * math.pi * RVW.URP_TO_W_M2 * v_ for k_, v_ in RVW.FILL_URP.items()}
    log(f"held fill URP {RVW.FILL_URP} (game {RVW.FILL_URP_GAME}), watts {RVW.FILL_W}")
    st["fill"] = RVW.build_fill(scene, held)
    only = arg("--only")
    keys = arg("--keys", "day,night").split(",")
    poses = {}
    table = {}
    frames = {}
    calibrated = False
    for name, tool, mode in ACTIONS:
        t0 = time.time()
        ctx = solve_action(name, tool, mode, arm, skin, tools)
        AR.apply_pose(arm, ctx.rots, ctx.locs)
        poses[name] = (dict(ctx.rots), dict(ctx.locs))
        holding = [s for s in AR.SIDES if "nothing" not in ctx.report["hands"].get(s, {}).get("holds", "nothing")]
        fit = RVW.fit_numbers(ctx, arm, mesh, [tools[tool]] if tool else [], holding) if tool else {}
        pose = AR.fk(arm, ctx.rots, ctx.locs)
        entry = dict(ctx.report)
        entry["fit"] = fit
        entry["sockets"] = {s: bone_report(arm, pose, f"Grip{s}_Socket") for s in AR.SIDES}
        entry["hand_bones"] = {s: bone_report(arm, pose, f"Hand{s}") for s in AR.SIDES}
        entry["mode"] = mode
        entry["tool"] = tool
        if mode == "rest" and tool:
            entry["rest_transform_unity_cam"] = ctx.report.get("rest_transform_unity_cam")
        table[name] = entry
        log(name, f"solved in {time.time() - t0:.1f} s; fit {json.dumps(fit)[:400]}")
        # 2x crops: the bounding box of each holding hand in the frame (1920 x 1080 pixels, top left origin)
        fov = HT.VIEW_FOV        # round 3c: rest and work at 55
        crops = {}
        for s_ in holding:
            idx = skin.verts_of([f"Hand{s_}"] + [f"{n}_0{k}{s_}" for n in list(G.FINGERS) + ["Thumb"] for k in (1, 2, 3)])
            P = skin.deform(pose, idx)
            px = [A.screen_px(Vector(p_), fov) for p_ in P if p_[1] > 0.05]
            if px:
                xs, ys = [q[0] for q in px], [q[1] for q in px]
                crops[s_] = [round(max(0, min(xs) - 30)), round(max(0, min(ys) - 30)), round(min(1920, max(xs) + 30)),
                             round(min(1080, max(ys) + 30))]
        frames[name] = {"crops": crops}
        if only and name not in only.split(","):
            continue
        if not calibrated and "day" in keys:
            # day exposure at the 5.1 showroom band centre (0.20 mean log luminance) on the empty rest view
            RVW.set_key(scene, st, "day")
            RVW.set_torch(st, ctx.cam, 0.0)
            tmp = os.path.join(out, "_tmp", "calib.png")
            os.makedirs(os.path.dirname(tmp), exist_ok=True)
            cam_obj.matrix_world = ctx.cam.blender() @ Matrix.Rotation(math.radians(90), 4, "X")
            cam_obj.data.angle_y = math.radians(HT.WORLD_FOV)
            rx, ry = scene.render.resolution_x, scene.render.resolution_y
            scene.render.resolution_x, scene.render.resolution_y = 480, 270
            # session 2: gain 1.0 (round 2's 1.4 overshot from 0.317 to 0.148 and stopped there, 0.4 stop dark)
            for it_ in range(5):
                RVW.render_to(scene, tmp, log)
                m_ = RVW.mean_log_lum(tmp)
                step = max(-2.0, min(2.0, math.log2(0.20 / max(m_, 1e-4))))
                log(f"  exposure {RVW.EXPOSURE['day']:.2f}: mean log luminance {m_:.3f}")
                if abs(m_ - 0.20) < 0.015 or it_ == 4:
                    break
                RVW.EXPOSURE["day"] += step
                scene.view_settings.exposure = RVW.EXPOSURE["day"]
            RVW.EXPOSURE["night"] = RVW.EXPOSURE["day"] + 2.0
            scene.render.resolution_x, scene.render.resolution_y = rx, ry
            calibrated = True
            frames["_exposure"] = dict(RVW.EXPOSURE, showroom_mean_log_luminance=round(m_, 3))
        for key in keys:
            RVW.set_key(scene, st, key)
            RVW.set_torch(st, ctx.cam, 0.0)
            RVW.place_fill(st["fill"], ctx.cam)
            if mode == "work":
                work_exposure(scene, st, ctx, name, key, out, mesh, cam_obj, frames, log)
            for hands in ((True, False) if tool else (True,)):
                p = RVW.fp_frame(scene, st, ctx, mode, key, f"fp_{name}", out, arm, mesh, tools, hands, log, cam_obj)
                frames[name][f"{key}{'' if hands else '_nohands'}"] = os.path.basename(p)
                if hands:
                    frames[name][f"{key}_hand_stats"] = {s_: RVW.region_mean_srgb(p, box=b_) for s_, b_ in crops.items()}
            if key == "night" and name == "LockPick_Work":
                st["fill_on"] = False
                RVW.set_key(scene, st, key)
                scene.view_settings.exposure = frames[name][f"{key}_exposure"]["exposure"]
                p = RVW.fp_frame(scene, st, ctx, mode, key, f"fp_{name}_nofill", out, arm, mesh, tools, True, log, cam_obj)
                frames[name]["night_nofill"] = os.path.basename(p)
                frames[name]["night_nofill_hand_stats"] = {s_: RVW.region_mean_srgb(p, box=b_) for s_, b_ in crops.items()}
                st["fill_on"] = True
        # outside view: both arms, shoulder to fingertips, three-quarter from the front right, plain background
        # round 3: the outside pair looks at the holding hands, wrists, forearms and the tool only (V2)
        sides_ = holding or list(AR.SIDES)
        fidx = skin.verts_of([b_ for s_ in sides_ for b_ in [f"Hand{s_}", f"LowerArmTwist{s_}"] +
                              [f"{n}_0{k}{s_}" for n in list(G.FINGERS) + ["Thumb"] for k in (1, 2, 3)]])
        focus = [tuple(p_) for p_ in skin.deform(pose, fidx)]
        p = RVW.outside_view(scene, st, ctx, name, out, log, cam_obj, mesh, focus=focus)
        frames[name]["outside"] = os.path.basename(p)
        mesh.hide_render = False
    views = {} if arg("--no-studio") else studio_set(scene, out, arm, mesh, mats, st, tools, arm_mat)
    with open(os.path.join(out, "poses.json"), "w") as f:
        json.dump({"table": table, "frames": frames, "studio": views}, f, indent=1, default=str)
    if not arg("--no-export"):
        export_and_metrics(arm, mesh, poses, table, frames, views, out, tools)


# Session 2: the work frames are exposed for their place's band in the game (ART_BIBLE 5.1, measured in 6.1), not with
# the showroom's exposure. The review set (drylib level_l1) is not balanced room to room like the game's key: exposed
# for the showroom band, the alley and the light well came out about 2.5 stops under the game's alley (0.24 by day),
# so the day work frames were near black and nothing in them read. Each work view (hands hidden) is exposed to the
# centre of its place's band; the held fill keeps the game's values, so what the hands get is what the game gives them.
WORK_EV = 2.0
WORK_PLACE = {"LockPick": "alley", "Crowbar": "alley", "Cutter": "alley", "Drill": "strong room"}
PLACE_BAND = {"alley": {"day": 0.24, "night": 0.07}, "strong room": {"day": 0.035, "night": 0.035}}


def work_exposure(scene, st, ctx, name, key, out, mesh, cam_obj, frames, log):
    import heldtools as HT
    import review as RVW
    place = WORK_PLACE[name.split("_")[0]]
    target = PLACE_BAND[place][key]
    hid = mesh.hide_render
    mesh.hide_render = True
    cam_obj.matrix_world = ctx.cam.blender() @ Matrix.Rotation(math.radians(90), 4, "X")
    cam_obj.data.angle_y = math.radians(HT.VIEW_FOV)
    rx, ry = scene.render.resolution_x, scene.render.resolution_y
    scene.render.resolution_x, scene.render.resolution_y = 480, 270
    tmp = os.path.join(out, "_tmp", f"calib_{name}_{key}.png")
    # round 3 (R7): one stated exposure for every work frame, the phase's plus WORK_EV, no per-place correction; the
    # frames judge pose, grip and framing only (the glove's value is judged on the Unity captures)
    ev = RVW.EXPOSURE[key] + WORK_EV
    scene.render.resolution_x, scene.render.resolution_y = 480, 270
    scene.view_settings.exposure = ev
    RVW.render_to(scene, tmp, log)
    m_ = RVW.mean_log_lum(tmp)
    scene.render.resolution_x, scene.render.resolution_y = rx, ry
    mesh.hide_render = hid
    # the held fill is the game's light, not the set's: it does not get the set's correction, so it is lowered by the
    # stops the exposure was raised (the hands then get the fill they get in the game at the phase's exposure)
    dv = ev - RVW.EXPOSURE[key]
    if st.get("fill") is not None and st.get("fill_on", True):
        st["fill"].data.energy = RVW.FILL_W[key]
    frames[name][f"{key}_exposure"] = {"place": place, "band_centre": target, "exposure": round(ev, 2),
                                        "mean_log_luminance": round(m_, 3),
                                        "stops_over_the_phase_exposure": round(dv, 2),
                                        "fill_w": round(st["fill"].data.energy, 3) if st.get("fill") else None}
    log(f"  work exposure {name} {key}: {place} band {target}, exposure {ev:.2f} ({m_:.3f})")


def joint_limits():
    """The ranges the solver and the joint check use, degrees (contract 4 key joint_limits)."""
    import fp as F
    return {"wrist": dict(F.WRIST_LIMITS), "forearm_from_neutral": dict(F.FOREARM_LIMITS),
            "elbow_flexion": [0.0, F.ELBOW_MAX],
            "finger_mcp_flexion": [-F.FINGER_LIMITS["mcp"][0] * -1, F.FINGER_LIMITS["mcp"][1]],
            "finger_mcp_spread": F.FINGER_LIMITS["spread"], "finger_pip": list(F.FINGER_LIMITS["pip"]),
            "finger_dip": list(F.FINGER_LIMITS["dip"]), "thumb_cmc_flexion": list(F.THUMB_LIMITS["cmc_flex"]),
            "thumb_cmc_abduction": list(F.THUMB_LIMITS["cmc_spread"]), "thumb_roll": list(F.THUMB_LIMITS["cmc_roll"]),
            "thumb_mcp": list(F.THUMB_LIMITS["mcp"]), "thumb_ip": list(F.THUMB_LIMITS["ip"]),
            "elbow_placement": "not above both shoulder and wrist by more than 3 cm, not within 8 cm of the body's centre "
                               "line, not inside the torso box",
            "source": "fp.py: AAOS 1965 / Norkin and White 2009 normal ranges, the integrator's ruling of 29-11 and the "
                      "animation contract 4 (the tighter of each)"}


def joint_check(poses, table):
    """Round 2 build check: every joint of every action inside its range (fp.WRIST_LIMITS, FOREARM_LIMITS, ELBOW_MAX,
    FINGER_LIMITS, THUMB_LIMITS). Rows (action, joint, angle, low, high, ok); the worst case per action."""
    import fp as F
    rows, worst = [], {}

    def add(action, joint, angle, lo, hi):
        ok = lo - 0.05 <= angle <= hi + 0.05
        rows.append(dict(action=action, joint=joint, angle=round(angle, 1), low=lo, high=hi, ok=ok))
        over = max(0.0, lo - angle, angle - hi)
        frac = over if over > 0 else -min(angle - lo, hi - angle) / max(hi - lo, 1e-6)
        if action not in worst or frac > worst[action]["margin_key"]:
            worst[action] = dict(joint=joint, angle=round(angle, 1), low=lo, high=hi, over_deg=round(over, 1),
                                 margin_key=frac)

    FL, TL = F.FINGER_LIMITS, F.THUMB_LIMITS
    for action, (rots, locs) in poses.items():
        hands = table.get(action, {}).get("hands", {})
        for side in AR.SIDES:
            for n in G.FINGERS:
                e1 = rots.get(f"{n}_01{side}", Quaternion()).to_euler("YXZ")
                e2 = rots.get(f"{n}_02{side}", Quaternion()).to_euler("YXZ")
                e3 = rots.get(f"{n}_03{side}", Quaternion()).to_euler("YXZ")
                f1, f2, f3 = -math.degrees(e1.x), -math.degrees(e2.x), -math.degrees(e3.x)
                add(action, f"{n}_01{side} flexion", f1, *FL["mcp"])
                add(action, f"{n}_01{side} spread", math.degrees(e1.z), -FL["spread"], FL["spread"])
                add(action, f"{n}_02{side} flexion", f2, *FL["pip"])
                add(action, f"{n}_03{side} flexion", f3, *FL["dip"])
                for k, e in ((2, e2), (3, e3)):
                    add(action, f"{n}_0{k}{side} side bend", math.degrees(e.z), -0.5, 0.5)
            t1 = rots.get(f"Thumb_01{side}", Quaternion()).to_euler("YXZ")
            sx = 1.0 if side == "_R" else -1.0
            add(action, f"Thumb_01{side} flexion", -math.degrees(t1.x), *TL["cmc_flex"])
            add(action, f"Thumb_01{side} spread", sx * math.degrees(t1.z), *TL["cmc_spread"])
            tr = rots.get(f"Thumb_Roll{side}", Quaternion()).to_euler("YXZ")
            add(action, f"Thumb_Roll{side} opposition", sx * math.degrees(tr.y), *TL["cmc_roll"])
            add(action, f"Thumb_01{side} own roll", math.degrees(t1.y), -0.5, 0.5)
            add(action, f"Thumb_02{side} flexion", -math.degrees(rots.get(f"Thumb_02{side}", Quaternion()).to_euler("YXZ").x), *TL["mcp"])
            add(action, f"Thumb_03{side} flexion", -math.degrees(rots.get(f"Thumb_03{side}", Quaternion()).to_euler("YXZ").x), *TL["ip"])
            rep = hands.get(side)
            if isinstance(rep, dict) and "wrist_flexion_deg" in rep:
                flex, ext, ulnar, radial = F.wrist_parts(rep, side)
                pro, sup = F.forearm_parts(rep, side)
                W = F.WRIST_LIMITS
                add(action, f"Hand{side} wrist flexion", flex, 0.0, W["flexion"])
                add(action, f"Hand{side} wrist extension", ext, 0.0, W["extension"])
                add(action, f"Hand{side} wrist ulnar deviation", ulnar, 0.0, W["ulnar"])
                add(action, f"Hand{side} wrist radial deviation", radial, 0.0, W["radial"])
                add(action, f"LowerArm{side} pronation", pro, 0.0, F.FOREARM_LIMITS["pronation"])
                add(action, f"LowerArm{side} supination", sup, 0.0, F.FOREARM_LIMITS["supination"])
                add(action, f"LowerArm{side} elbow flexion", rep["elbow_flexion_deg"], 0.0, F.ELBOW_MAX)
                if not str(rep.get("holds", "nothing")).startswith("nothing"):
                    # round 3, rulings v2 (V3): what the player sees of a holding hand
                    add(action, f"Hand{side} V3 wrist extension (flexion negative)", ext - flex, -10.0, 35.0)
                    add(action, f"Hand{side} V3 wrist ulnar", ulnar, 0.0, 20.0)
                    add(action, f"Hand{side} V3 wrist radial", radial, 0.0, 10.0)
                    add(action, f"LowerArm{side} V3 pronation", pro, 0.0, 50.0)
                    add(action, f"LowerArm{side} V3 supination", sup, 0.0, 50.0)
                    fe = rep.get("forearm_entry", {})
                    add(action, f"LowerArm{side} V3 forearm entry ({fe.get('edge')} at {fe.get('px')}, {fe.get('py')})",
                        1.0 if fe.get("ok") else 0.0, 1.0, 1.0)
                    if rep.get("upper_arm_in_frame_px") is not None:
                        add(action, f"UpperArm{side} B upper arm above the bottom fifth (px, 6 cm sleeve)",
                            rep["upper_arm_in_frame_px"], -1e6, 0.0)
                    if "work_target" in table.get(action, {}):
                        # round 3c (ruling W, W4): at work nothing of the elbow, the upper arm or its open end in frame
                        add(action, f"LowerArm{side} W elbow in frame", 1.0 if rep.get("elbow_in_frame") else 0.0, 0.0, 0.0)
                        if rep.get("upper_arm_inside_px") is not None:
                            add(action, f"UpperArm{side} W upper arm in frame (px inside the edge, 6 cm sleeve)",
                                rep["upper_arm_inside_px"], -1e6, 0.0)
                        if "beyond_work_surface_mm" in rep:
                            add(action, f"Hand{side} W beyond the work surface's plane mm", rep["beyond_work_surface_mm"], 0.0, 1.0)
                    if rep.get("elbow_in_frame"):
                        add(action, f"LowerArm{side} V3 elbow in frame", rep["elbow_flexion_deg"], 30.0, 130.0)
                    for dg, gap in rep.get("contact_gap_mm", {}).items():
                        add(action, f"{dg}{side} V3 contact gap mm", gap, -1.0, CONTACT_MM)
                add(action, f"Hand{side} reach (mm short)", rep.get("hand_miss_mm", 0.0), 0.0, 1.0)
    for action, entry in table.items():
        fit = entry.get("fit") or entry.get("report_fit") or {}
        # round 3c: the work poses' stand-ins are a backdrop; their row is the work surface's plane (per hand) instead
        for k in (("worst_penetration_mm",) if "work_target" in entry else ("worst_penetration_mm", "set_worst_penetration_mm")):
            if k in fit:
                add(action, f"V3 {k}", float(fit[k]), 0.0, 1.0)
    for w in worst.values():
        w.pop("margin_key")
    # the game's current rest transforms (*_Rest) are rendered for comparison only; the rests that ship are the
    # *_RestProposed actions (integrator ruling of 29-11), so only their rows can fail the build
    fails = [r for r in rows if not r["ok"] and r["action"] not in COMPARE_ONLY]
    compare_fails = [r for r in rows if not r["ok"] and r["action"] in COMPARE_ONLY]
    return dict(rows=rows, worst_per_action=worst, failures=fails, comparison_only_failures=compare_fails,
                comparison_only_actions=sorted(COMPARE_ONLY), passed=not fails)


COMPARE_ONLY = set()
CONTACT_MM = 5.0          # a contact digit's middle or end segment within this of the tool (V3: "in contact")


def export_and_metrics(arm, mesh, poses, table, frames, views, out, tools):
    import review as RVW
    import heldtools as HT
    acts = RVW.bake_actions(arm, poses)
    fbx = os.path.join(EXPORT, NAME + ".fbx")
    md = NAME + "_Mesh"                    # contract 1: mesh data without a .001 suffix
    other = bpy.data.meshes.get(md)
    if other is not None and other is not mesh.data:
        other.name = md + "_unused"
    mesh.data.name = md
    for t in tools.values():
        t.show(False)
    RVW.export_fbx(arm, mesh, fbx)
    log("exported", fbx, "actions", len(acts))
    rt = RVW.round_trip(fbx, log)
    bake = json.load(open(os.path.join(CACHE, "bake.json")))
    tris = G.tri_count(mesh)
    bones = [b.name for b in arm.data.bones]
    m = {
        "batch": BATCH, "round": int(arg("--round", 1)), "model": NAME,
        "units": "metres; positions and directions in Unity camera space (x right, y up, z forward) unless named",
        "triangles": tris, "budget_triangles": 12000, "within_budget": tris <= 12000,
        "bones_added_round2": ["Thumb_Roll_R", "Thumb_Roll_L"], "bones_renamed_round2": [],
        "joint_limits": joint_limits(),
        "triangles_per_part": {"glove_per_arm": G.tri_count(bpy.data.objects["Glove_R_low"]),
                               "sleeve_per_arm": G.tri_count(bpy.data.objects["Sleeve_R_low"])},
        "bones": len(bones), "bone_names": bones,
        "deforming_bones": [b.name for b in arm.data.bones if b.use_deform],
        "max_influences": 4,
        "material": {"slot": "M_Player_Arms_A", "textures": {k: f"T_{TEX}_{k}.png" for k in ("BC", "N", "MS", "AO")},
                     "size_px": 2048, "normal": "OpenGL tangent space (Y+), MikkTSpace on the triangulated low",
                     "MS": "R metallic (0), A smoothness", "uv": "UV0; the left arm shares the right arm's islands mirrored"},
        "bake": bake,
        "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"),
        "fbx_round_trip": rt,
        "actions": sorted(poses.keys()),
        "camera": {"rest_fov_v_deg": HT.VIEW_FOV, "work_fov_v_deg": HT.VIEW_FOV, "near_m": 0.02,
                   "stand_eye_m": HT.EYE, "crouch_eye_m": HT.CROUCH_EYE,
                   "shoulder": "body-fixed, 0.23 m under the eye and 0.19 m to the side (HeldGearView: 1.42 m, 0.19 m)"},
        "poses": table, "frames": frames, "studio_views": views,
        "proposed_rest_transforms_unity_cam": {f"{k[0]}[{k[1]}]": {"at": v[0], "dir": v[1], "up": v[2]}
                                               for k, v in HT.REST_PROPOSED.items()},
        "game_rest_transforms_unity_cam": {f"{k[0]}[{k[1]}]": {"at": v[0], "dir": v[1], "up": v[2]}
                                           for k, v in HT.REST.items()},
    }
    jc = joint_check(poses, table)
    m["joint_check"] = jc
    with open(os.path.join(EXPORT, "metrics.json"), "w") as f:
        json.dump(m, f, indent=1, default=str)
    with open(os.path.join(out, "metrics.json"), "w") as f:
        json.dump(m, f, indent=1, default=str)
    log("metrics written")
    log("JOINT CHECK worst per action: " + json.dumps(jc["worst_per_action"]))
    if not jc["passed"]:
        log("BUILD CHECK FAILED: " + json.dumps(jc["failures"][:20]))
        sys.stdout.flush()
        if not arg("--export-despite-joint-check"):
            os._exit(3)
        log("exported despite the failed joint check (--export-despite-joint-check): see metrics.json joint_check")


def main():
    global LOGF
    stage = arg("--stage", "rigtest")
    rnd = int(arg("--round", 1))
    out = arg("--out", os.path.join(REPO, "Builds", "art-review", BATCH, f"round{rnd}"))
    if stage in ("rigtest", "grips", "bake", "shapes", "pose3"):
        out = os.path.join(REPO, "Builds", "arms-scratch", stage)
    os.makedirs(out, exist_ok=True)
    LOGF = os.path.join(out, f"{stage}.log")
    open(LOGF, "w").close()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    {"rigtest": stage_rigtest, "grips": stage_grips, "bake": stage_bake, "review": stage_review,
     "shapes": lambda o: __import__("shapes").stage_shapes(o, sys.modules[__name__]),
     "pose3": lambda o: __import__("pose3").stage_pose3(o, sys.modules[__name__])}[stage](out)
    log(f"done {stage} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
