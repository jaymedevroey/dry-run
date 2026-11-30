"""Batch 26, level L1 far bank of the south arm and the east end (docs/LEVEL_L1.md 12.1, Builds/l1-ref/BRIEF.md):
terrace B16, east warehouse B17 with O60, link block B18, gabled warehouse B19 with O61, walls P75 to P77, trees P79
and P80, narrowboat P82, wall lamps P84, towpath G18; east end: canal arch O59, quay end X08, canal G20, terrace K15.

    blender.exe --background --factory-startup --python Art/Blender/Batch26_L1_FarBankSouth/build.py -- --round 1
    options: --no-render, --only <Name,...>, --views <view,...>, --samples N

Writes Art/Export/Batch26_L1_FarBankSouth/SM_L1_FarBankSouth_*.fbx and placement.json, and the review renders,
metrics.json and gaps.json in Builds/art-review/Batch26_L1_FarBankSouth/round<N>/.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as EX       # noqa: E402
from drylib import geo                # noqa: E402
from drylib import render as R        # noqa: E402
from drylib import shapes as S        # noqa: E402
import kit as K                       # noqa: E402
import mats as MT                     # noqa: E402
import models as MD                   # noqa: E402

BATCH = "Batch26_L1_FarBankSouth"
ZONE_BUDGET = 120000
PREFIX_T = "SM_L1_FarBankSouth_Terrace"
CAMERA = {"pos": [-45.749, 19.562, -67.387], "yaw_deg": 35.583, "pitch_deg": 11.141, "focal_px": 6218.7,
          "width": 2688, "height": 1520}


def B(p):
    """Level (x, y, z) to Blender (x, y = level z, z = level y)."""
    return (p[0], p[2], p[1])


# eye points (level coordinates): position, target, vertical fov
VIEWS = {
    "B_shop":   ((3.0, 1.65, -1.5), (3.0, 1.0, -28.0), 40.0),
    "D_quay":   ((-2.5, 1.65, -14.3), (20.0, 1.2, -17.8), 40.0),
    "van_SE":   ((10.8, 1.65, -15.1), (14.3, -0.2, -21.1), 42.0),
    "up5_S":    ((0.5, 5.0, -0.6), (0.5, 0.5, -30.0), 45.0),
    "q_w_165":  ((-8.0, 1.65, -13.4), ("yp", 185.0, -12.0), 75.0),
    "q_w_5":    ((-8.0, 5.0, -11.4), ("yp", 185.0, -20.0), 75.0),
    "q_m_165":  ((3.0, 1.65, -13.4), ("yp", 180.0, -12.0), 75.0),
    "q_m_5":    ((3.0, 5.0, -11.4), ("yp", 180.0, -20.0), 75.0),
    "q_e_165":  ((12.0, 1.65, -13.4), ("yp", 150.0, -12.0), 75.0),
    "q_e_5":    ((12.0, 5.0, -11.4), ("yp", 150.0, -20.0), 75.0),
    "tree":     ((-2.0, 1.65, -14.0), (-2.75, 5.0, -34.0), 40.0),}
NIGHT = ["B_shop", "van_SE", "up5_S", "D_quay"]


def place(obj, pos_level, yaw):
    obj.location = Vector(B(pos_level))
    obj.rotation_euler = (0.0, 0.0, -math.radians(yaw))


# ---------------------------------------------------------------- context (render only, never exported)

def context(coll, mats):
    """Stand-ins for what other agents build: near quay and railing, water, viaduct with its two arches, the corner
    warehouse B20, warehouse B21 and the west towpath. Grey or plain so they read as context in the renders."""
    out = []
    m = geo.Model("CTX_Quay", kind="architecture")
    m.box((-11.2, -15.6, -0.12), (17.0, 6.0, 0.0), "SET_Pave", skip=("-z",))
    m.box((-11.2, -15.9, -2.6), (15.1, -15.6, 0.0), "Stone_Quay", skip=("-z",))
    m.box((-11.5, -15.9, -2.6), (-11.2, 20.0, 0.0), "Stone_Quay", skip=("-z",))
    m.box((-11.2, -15.68, -0.12), (15.1, -15.5, 0.03), "Stone_Quay")
    MD.railing(m, (-11.0, -15.4), (15.0, -15.4))
    MD.railing(m, (-11.0, -15.4), (-11.0, 18.0))
    S.plate(m, [(-30.0, -30.0), (45.0, -30.0), (45.0, 25.0), (-30.0, 25.0)], -2.25, -2.2, "Water_Canal")
    out.append(m)
    v = geo.Model("CTX_Viaduct", kind="architecture")
    v.push(MD.SHEAR)
    row = [K.op(35.4, 42.4, -0.12, 1.6, 4.4, "arch"), K.op(20.4, 27.4, -2.6, -0.6, 1.2, "arch")]
    K.wall(v, (9.0, -45.0, 0.0), (1, 0, 0), 60.0, -2.6, 6.6, [row], 9.0, "SET_Context", seg=14)
    v.pop()
    out.append(v)
    w = geo.Model("CTX_WestBank", kind="architecture")
    w.box((-38.0, -42.0, -1.6), (-18.0, -29.5, 8.5), "SET_Context")
    w.box((-38.0, -29.5, -1.6), (-26.5, -18.0, 8.5), "SET_Context")
    w.box((-38.0, -14.0, -1.6), (-26.5, 12.0, 8.5), "SET_Context")
    K.slab(w, [(-38.0, -42.2, 8.5), (-18.0, -42.2, 8.5), (-18.0, -35.75, 11.0), (-38.0, -35.75, 11.0)], 0.1, "Slate_Roof")
    K.slab(w, [(-38.0, -35.75, 11.0), (-18.0, -35.75, 11.0), (-18.0, -29.3, 8.5), (-38.0, -29.3, 8.5)], 0.1, "Slate_Roof")
    w.box((-26.5, -27.0, -2.6), (-24.0, 20.0, -1.5), "SET_Context")
    w.box((-26.5, -18.0, -2.6), (-24.0, -14.0, 1.9), "SET_Context")
    out.append(w)
    objs = []
    for mm in out:
        o = EX.finish(mm, coll, mats)
        objs.append(o)
    return objs


def world_day(scene):
    w = bpy.data.worlds.new("Day")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.0
    r.color_ramp.elements[0].color = MT.hex_lin("#BDB9B2")
    r.color_ramp.elements[1].position = 0.55
    r.color_ramp.elements[1].color = MT.hex_lin("#7F838B")
    e = r.color_ramp.elements.new(0.08)
    e.color = MT.hex_lin("#C7BFB4")
    nt.links.new(sep.outputs["Z"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], bg.inputs["Color"])
    # The sky as seen (camera and reflections) stays at 1; as light it is 3x, so the overcast ambient lifts the
    # facades the way the reference images show them (a review-render stand-in for the game's ambient).
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(lp.outputs["Is Glossy Ray"], mx.inputs[1])
    st = nt.nodes.new("ShaderNodeMapRange")
    st.inputs["To Min"].default_value = 3.0
    st.inputs["To Max"].default_value = 1.0
    nt.links.new(mx.outputs["Value"], st.inputs["Value"])
    nt.links.new(st.outputs["Result"], bg.inputs["Strength"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w


def world_night(scene):
    w = bpy.data.worlds.new("Night")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = MT.hex_lin("#1A1E28")
    bg.inputs["Strength"].default_value = 0.12
    return w

def concept_camera(scene):
    c = CAMERA
    yaw, pitch = math.radians(c["yaw_deg"]), math.radians(c["pitch_deg"])
    f = Vector(B((math.sin(yaw) * math.cos(pitch), -math.sin(pitch), math.cos(yaw) * math.cos(pitch))))
    r = Vector(B((math.cos(yaw), 0.0, -math.sin(yaw))))
    u = r.cross(f)
    cam = bpy.data.objects.get("CAM_concept") or bpy.data.objects.new("CAM_concept", bpy.data.cameras.new("CAM_concept"))
    if cam.name not in scene.collection.objects:
        scene.collection.objects.link(cam)
    mat = Matrix(((r.x, u.x, -f.x), (r.y, u.y, -f.y), (r.z, u.z, -f.z))).to_4x4()
    mat.translation = Vector(B(c["pos"]))
    cam.matrix_world = mat
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36.0
    cam.data.lens = c["focal_px"] * 36.0 / c["width"]
    cam.data.clip_end = 400
    scene.camera = cam
    return cam


def eye_camera(scene, name, pos, target, vfov):
    if target[0] == "yp":
        yaw, pitch = math.radians(target[1]), math.radians(target[2])
        target = (pos[0] + math.sin(yaw) * math.cos(pitch) * 10, pos[1] + math.sin(pitch) * 10,
                  pos[2] + math.cos(yaw) * math.cos(pitch) * 10)
    cam = R.camera(scene, "CAM_" + name, B(pos), B(target), fov=vfov)
    cam.data.clip_end = 400
    return cam


def ray_gaps(scene, log):
    """Level lines from the quay walkway at eye height and 5 m: a bearing is open where a ray at 0, -1 or -3 degrees
    runs 71 m without a hit (LEVEL_L1 12.1, validate check 9). Context stand-ins count as closed."""
    dg = bpy.context.evaluated_depsgraph_get()
    res = []
    for x in range(-10, 16, 2):
        for h in (1.65, 5.0):
            o = Vector(B((x, h, -15.3)))
            open_ = []
            for i in range(0, 69):
                b = 95.0 + i * 2.5
                for el in (0.0, -1.0, -3.0):
                    d = Vector((math.sin(math.radians(b)) * math.cos(math.radians(el)),
                                math.cos(math.radians(b)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
                    hit, loc, nrm, idx, obj, _ = scene.ray_cast(dg, o, d, distance=71.0)
                    if not hit:
                        open_.append((b, el))
            res.append({"x": x, "eye": h, "open": open_})
            if open_:
                log(f"gap check x {x} eye {h}: open at {open_[:12]}{' ...' if len(open_) > 12 else ''}")
    return res


def emitters(scene, coll, lamp_model, night):
    for o in list(coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    if not night:
        return
    for name, pos, yaw in lamp_model.instances:
        off = Vector(lamp_model.light_offset)
        off.rotate(Matrix.Rotation(-math.radians(yaw), 3, "Z"))
        R.light(scene, coll, "L_" + name, "POINT", Vector(pos) + off, power=35.0, colour="#FFC98A", radius=0.08)
    for i, p in enumerate(((-10.8, 4.1, 0.1), (5.0, 4.1, -14.6), (-9.5, 4.1, 14.5))):
        R.light(scene, coll, f"L_street{i}", "POINT", B(p), power=260.0, colour="#FFB870", radius=0.15)


def side_by_side(render, ref, out):
    try:
        a = bpy.data.images.load(render)
        b = bpy.data.images.load(ref)
    except Exception:
        return None
    h = 720
    wa, wb = int(a.size[0] * h / a.size[1]), int(b.size[0] * h / b.size[1])
    a.scale(wa, h)
    b.scale(wb, h)
    img = bpy.data.images.new("sbs", wa + wb + 8, h)
    px = [0.0] * ((wa + wb + 8) * h * 4)
    pa, pb = list(a.pixels), list(b.pixels)
    W = wa + wb + 8
    for y in range(h):
        row = y * W * 4
        px[row:row + wa * 4] = pa[y * wa * 4:(y + 1) * wa * 4]
        px[row + (wa + 8) * 4:row + W * 4] = pb[y * wb * 4:(y + 1) * wb * 4]
    img.pixels = px
    img.filepath_raw = out
    img.file_format = "JPEG"
    img.save()
    return out

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    views = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 48
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    log(f"start {' '.join(argv)}")
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    mats = MT.build_all()
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    models = MD.build_all(only)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    os.makedirs(export_dir, exist_ok=True)
    metrics, placement, total = {}, [], 0
    lamp = None
    for m in models:
        obj = EX.finish(m, coll, mats)
        fbx = EX.export_fbx(m, export_dir)
        tris = EX.triangles(obj)
        total += tris * max(1, len(m.instances))
        vs = [v.co for v in obj.data.vertices]
        mn = [min(v[i] for v in vs) for i in range(3)]
        mx = [max(v[i] for v in vs) for i in range(3)]
        metrics[m.name] = {
            "ids": m.ids, "role": m.role, "triangles": tris, "instances": len(m.instances),
            "material_slots": list(m.slots), "lit_windows": m.lit_windows,
            "bounds_local_unity": {"min": [round(c, 3) for c in geo.blender_to_unity(mn)],
                                   "max": [round(c, 3) for c in geo.blender_to_unity(mx)]},
            "open_edges": m.open_edges, "degenerate_faces": m.degenerate_faces,
            "fbx": os.path.relpath(fbx, REPO).replace("\\", "/")}
        for k, (iid, pos, yaw) in enumerate(m.instances):
            o = obj if k == 0 else obj.copy()
            if k:
                coll.objects.link(o)
                o.name = f"{m.name}.{k}"
            place(o, geo.blender_to_unity(pos), yaw)
            entry = {"model": m.name, "fbx": metrics[m.name]["fbx"], "id": iid,
                     "position": [round(c, 3) for c in geo.blender_to_unity(pos)], "yaw": yaw, "scale": [1, 1, 1],
                     "solid": m.solid, "collider": False, "layer": "FarBank"}
            if m.name.endswith("WallLamp"):
                off = Vector(m.light_offset)
                off.rotate(Matrix.Rotation(-math.radians(yaw), 3, "Z"))
                entry["light"] = {"kind": "point", "position": [round(c, 3) for c in geo.blender_to_unity(Vector(pos) + off)],
                                  "colour": "#FFC98A", "range": 6.0, "note": "lit by day and by night (view B)"}
            placement.append(entry)
        log(f"{m.name}: {tris} tris x {len(m.instances)}, slots {m.slots}, open edges {m.open_edges}, "
            f"degenerate {m.degenerate_faces}")
        if m.name.endswith("WallLamp"):
            lamp = m
    log(f"zone total {total} triangles of {ZONE_BUDGET}")
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": BATCH, "axes": "Unity: x east, y up, z north, metres; yaw in degrees about +y (0 = model "
                   "+z north); position = the model's pivot (plan centre on its base; the lamp: its wall fixing)",
                   "collision": "FarBank layer: no colliders (LEVEL_L1 12.1); 'solid' says only whether a person "
                   "would bump into it", "instances": placement}, f, indent=1)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": BATCH, "round": round_no, "zone_triangles": total, "zone_budget": ZONE_BUDGET,
                   "models": metrics, "new_slots": {k: {"albedo": v[0], "metallic": v[1], "smoothness": v[2],
                                                       "what": v[4]} for k, v in MT.NEW.items()}}, f, indent=1)
    if no_render:
        log("done (no render)")
        return
    ctx = bpy.data.collections.new("Context")
    scene.collection.children.link(ctx)
    context(ctx, mats)
    gaps = ray_gaps(scene, log)
    with open(os.path.join(out, "gaps.json"), "w", encoding="utf-8") as f:
        json.dump(gaps, f, indent=1)
    lights = bpy.data.collections.new("Lights")
    scene.collection.children.link(lights)
    R.setup_cycles(scene, samples=samples, res=(1280, 720))
    scene.cycles.use_adaptive_sampling = True
    shots = []
    if views is None or "concept" in views:
        shots.append(("concept", "day"))
    for name in VIEWS:
        if views is None or name in views:
            shots.append((name, "day"))
            if name in NIGHT:
                shots.append((name, "night"))
    for name, phase in shots:
        night = phase == "night"
        (world_night if night else world_day)(scene)
        emitters(scene, lights, lamp, night)
        MT.set_emission(mats, 1.0)
        scene.view_settings.exposure = 1.6 if night else 0.0
        keep = (PREFIX_T, "CTX_Quay", "CTX_Viaduct")
        for o in list(coll.objects) + list(ctx.objects):
            o.hide_render = name == "concept" and not (o.name == PREFIX_T or o.name.startswith(keep[1:]))
        if name == "concept":
            concept_camera(scene)
            scene.render.resolution_x, scene.render.resolution_y = 1280, 724
        else:
            pos, tgt, fov = VIEWS[name]
            eye_camera(scene, name, pos, tgt, fov)
            scene.render.resolution_x, scene.render.resolution_y = 1280, 720
        path = os.path.join(out, f"{name}_{phase}.png")
        scene.render.filepath = path
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        log(f"render {name} {phase}: {time.time() - t1:.1f}s")
    log("done")


main()