"""Batch 21, L1 quay and canal (LEVEL_L1 17.2 zone "Quay and canal"): quay wall X02 X03 with coping, outlets, mooring
rings and ladders; walkways G11 G12; water G15 G16 with the canal bed and far wall base; the railing on P50 to P72 and
P85 to P87.

    blender.exe --background --factory-startup --python Art/Blender/Batch21_L1_QuayCanal/build.py -- --round 1
    options: --no-render, --views concept_day,bend_down_day,...  --samples 32

Writes Art/Export/Batch21_L1_QuayCanal/SM_L1_Quay_*.fbx, placement.json, metrics.json and the review renders in
Builds/art-review/Batch21_L1_QuayCanal/round<N>/ (compare.py makes the side-by-sides afterwards).
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as EX       # noqa: E402
from drylib import geo                # noqa: E402
import mats as MT                     # noqa: E402
import quay as QY                     # noqa: E402

BATCH = "Batch21_L1_QuayCanal"
OUT = os.path.join(REPO, "Art", "Export", BATCH)
U = geo.blender_to_unity


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = {"round": 1, "render": True, "views": None, "samples": 32}
    i = 0
    while i < len(a):
        if a[i] == "--round":
            o["round"] = int(a[i + 1]); i += 1
        elif a[i] == "--no-render":
            o["render"] = False
        elif a[i] == "--views":
            o["views"] = a[i + 1].split(","); i += 1
        elif a[i] == "--samples":
            o["samples"] = int(a[i + 1]); i += 1
        i += 1
    return o


def r4(v):
    return [round(float(x), 4) for x in v]


def clusters(runs, tol=0.012):
    groups = []
    for L in sorted(r[4] for r in runs):
        if groups and L - groups[-1][0] <= tol:
            groups[-1].append(L)
        else:
            groups.append([L])
    return [sum(g) / len(g) for g in groups]


def build_models():
    arch = [QY.quay_wall("W"), QY.quay_wall("S"), QY.coping("W"), QY.coping("S"), QY.walkway("W"),
            QY.walkway("S"), QY.water("W"), QY.water("S"), QY.canal_bed()]
    for m in arch:
        m.kind = "architecture"
        m.placements.append((m.name, U(m.pivot), 0, "+".join(m.ids)))
    post, corner = QY.rail_post(False), QY.rail_post(True)
    runs = QY.bays()
    lengths = clusters(runs)
    run_models = {}
    for L in lengths:
        run_models[L] = QY.rail_run(L, f"{int(round(L * 1000)):04d}")
    inst = []          # (model, instance name, level pos, yaw, ids, solid, note)
    for p in QY.posts():
        m = corner if p["id"] == "P50" else post
        inst.append((m, f"{m.name}_{p['id']}", p["pos"], 0, [p["id"]], True, p["name"]))
    for arm, a, b, pa, L in runs:
        Lm = min(lengths, key=lambda x: abs(x - L))
        m = run_models[Lm]
        yaw = -90 if arm == "W" else 0
        inst.append((m, f"{m.name}_{a}_{b}", pa, yaw, [a, b, "X02" if arm == "W" else "X03"], True,
                     f"bay {a} to {b}, {L:.3f} m (model {Lm:.3f} m, ends {abs(L - Lm) * 500:.1f} mm in the bosses)"))
    lad, ring = QY.ladder(), QY.mooring_ring()
    for arm, s in QY.LADDERS:
        pos = [QY.FACE_W, 0.0, s] if arm == "W" else [s, 0.0, QY.FACE_S]
        inst.append((lad, f"{lad.name}_{arm}", pos, 90 if arm == "W" else 0, ["X02" if arm == "W" else "X03"], False,
                     "on the wall face, from the coping into the water"))
    for k, (arm, s) in enumerate(QY.RINGS):
        pos = [QY.FACE_W, 0.0, s] if arm == "W" else [s, 0.0, QY.FACE_S]
        inst.append((ring, f"{ring.name}_{arm}{k}", pos, 90 if arm == "W" else 0, ["X02" if arm == "W" else "X03"],
                     False, "on the wall face under the coping"))
    for m, name, pos, yaw, ids, solid, note in inst:
        m.placements.append((name, tuple(pos), yaw, "+".join(ids)))
    singles = [post, corner] + list(run_models.values()) + [lad, ring]
    return arch, singles, inst


SOLID = {"SM_L1_Quay_Wall_West": False, "SM_L1_Quay_Wall_South": False, "SM_L1_Quay_CanalBed": False,
         "SM_L1_Quay_Water_West": False, "SM_L1_Quay_Water_South": False}
WALK = {"SM_L1_Quay_Walkway_West", "SM_L1_Quay_Walkway_South", "SM_L1_Quay_Coping_West", "SM_L1_Quay_Coping_South"}


def make(log):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    coll = bpy.data.collections.new(BATCH)
    bpy.context.scene.collection.children.link(coll)
    mats = MT.build_all()
    arch, singles, inst = build_models()
    os.makedirs(OUT, exist_ok=True)
    metrics, placement = {}, []
    for m in arch + singles:
        if getattr(m, "colfn", None):
            QY.paint(m, m.colfn)
        EX.finish(m, coll, mats)
        fbx = EX.export_fbx(m, OUT)
        kind = m.kind
        if kind == "architecture":
            m.kind = "hero"
        e = EX.metrics(m, fbx, REPO)
        m.kind = kind
        e["kind"] = kind
        if kind == "architecture":
            e["budget"] = "architecture: no prop budget (ART_BIBLE 7), 512 px/m UVs"
            e["within_budget"] = None
        e["unknown_slots"] = [s for s in m.slots if s not in MT.SLOTS]
        e["vertex_colour"] = "Col: R wet and dark, G algae and moss, B soot streak" if getattr(m, "colfn", None) else None
        metrics[m.name] = e
        log(f"{m.name}: {e['triangles']} tris, slots {m.slots}, open edges {m.open_edges}, size {e['bounds_unity']['size']}")
    for m in arch:
        placement.append({"model": m.name, "instance": m.name, "ids": m.ids, "position": r4(U(m.pivot)), "yaw": 0,
                          "scale": [1, 1, 1], "solid": SOLID.get(m.name, False), "walkable": m.name in WALK,
                          "note": m.role})
    for m, name, pos, yaw, ids, solid, note in inst:
        placement.append({"model": m.name, "instance": name, "ids": ids, "position": r4(pos), "yaw": yaw,
                          "scale": [1, 1, 1], "solid": solid, "walkable": False, "note": note})
    doc = {
        "batch": BATCH, "zone": "Quay and canal (LEVEL_L1 17.2)",
        "axes": "level/Unity: x east, y up, z north; yaw about +y, 0 looks along +z, 90 along +x; position = model pivot",
        "pivots": "architecture: plan centre of the model on its datum (coping top y 0, water y -2.2, bed y -3.7); "
                  "railing post: base centre on the coping; rail run: start post centre at coping level, rails along "
                  "local +x; ladder and ring: on the wall face at coping level, water towards local -z",
        "collision": "X02, X03: box wall 1.1 m on the railing line (L1_block.json); solid marks what a person bumps into",
        "instances": placement,
    }
    with open(os.path.join(OUT, "placement.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    with open(os.path.join(OUT, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": BATCH, "slots": {k: {"albedo": v[0], "metallic": v[1], "smoothness": v[2], "what": v[3]}
                                             for k, v in MT.SLOTS.items()}, "models": metrics}, f, indent=1)
    return mats, arch, singles, inst, coll

# ---------------------------------------------------------------- review set (context from the JSON, not exported)

def B(p):
    return Vector((p[0], p[2], p[1]))


def place(arch, singles, inst, coll):
    for m in arch:
        m.obj.location = m.pivot
    first = set()
    for m, name, pos, yaw, ids, solid, note in inst:
        if m.name not in first:
            o = m.obj
            first.add(m.name)
        else:
            o = bpy.data.objects.new(name, m.obj.data)
            coll.objects.link(o)
        o.location = B(pos)
        o.rotation_euler = (0, 0, -math.radians(yaw))


def ccw(pts):
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else list(reversed(pts))


def dedup(pts):
    out = []
    for p in pts:
        if not out or abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > 1e-6:
            out.append(tuple(p))
    if abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    return out


def prism(coll, name, pts, z0, z1, mat):
    me = bpy.data.meshes.new(name)
    pts = ccw(dedup(pts))
    n = len(pts)
    vs = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    fs = [list(reversed(range(n))), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    me.from_pydata(vs, [], fs)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def box(coll, name, c, size, yaw, mat):
    hx, hy = size[0] / 2, size[2] / 2
    t = math.radians(yaw)
    cs, sn = math.cos(t), math.sin(t)
    pts = [(c[0] + x * cs + y * sn, c[2] - x * sn + y * cs) for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
    return prism(coll, name, pts, c[1], c[1] + size[1], mat)


def context_set(mats, qm):
    sm = MT.build_set()
    coll = bpy.data.collections.new("SET")
    bpy.context.scene.collection.children.link(coll)
    blk = QY.BLOCK
    road = {"G01", "G02", "G03", "G04", "G05", "G06", "G07", "G08", "G17"}
    for g in blk["ground"]:
        if g["id"] in ("G11", "G12", "G15", "G16"):
            continue
        mat = sm["SET_Asphalt"] if g["id"] in road else sm["SET_Mud"] if g["id"] == "G14" else \
            qm["Water_Canal"] if g["id"] == "G20" else sm["SET_Paving"]
        prism(coll, "SET_" + g["id"], g["polygon"], g["y"] - 0.3, g["y"], mat)
    for b in blk["buildings"]:
        mat = sm["SET_Brick"] if "brick" in b["material"].lower()[:40] else sm["SET_Facade"]
        if b["id"] == "B22":
            continue
        prism(coll, "SET_" + b["id"], b["footprint"], b.get("base_y", 0.0) - 2.0, b["eaves"], mat)
        rid = b.get("ridge") or b["eaves"]
        if rid > b["eaves"]:
            prism(coll, "SET_" + b["id"] + "_roof", b["footprint"], b["eaves"], b["eaves"] + 0.45 * (rid - b["eaves"]),
                  sm["SET_Roof"])
    for v in blk["vehicles"]:
        box(coll, "SET_" + v["id"], [v["pos"][0], v["pos"][1] + 0.25, v["pos"][2]], [v["size"][0], v["size"][1] - 0.25, v["size"][2]],
            v.get("yaw", 0), sm["SET_Car"])
    props = {p["id"]: p for p in blk["props"]}
    lamps = []
    for pid in ("P01", "P02"):
        p = props[pid]["pos"]
        box(coll, "SET_" + pid, [p[0], 0, p[2]], [0.12, 3.7, 0.12], 0, sm["SET_Dark"])
        box(coll, "SET_" + pid + "_lantern", [p[0], 3.7, p[2]], [0.26, 0.38, 0.26], 0, sm["SET_EmitLamp"])
        lamps.append((p[0], 3.85, p[2]))
    for pid in ("P03", "P04", "P05", "P06"):
        p = props[pid]["pos"]
        box(coll, "SET_" + pid, p, [0.2, 0.25, 0.2], 0, sm["SET_EmitLamp"])
        lamps.append((p[0], p[1] + 0.1, p[2] - 0.2))
    p = props["P07"]
    c, s = p["pos"], p["size"]
    for dx in (-s[0] / 2 + 0.05, s[0] / 2 - 0.05):
        for dz in (-s[2] / 2 + 0.05, s[2] / 2 - 0.05):
            box(coll, "SET_P07_post", [c[0] + dx, 0, c[2] + dz], [0.07, 2.3, 0.07], 0, sm["SET_Dark"])
    box(coll, "SET_P07_roof", [c[0], 2.3, c[2]], [s[0], 0.06, s[2]], 0, sm["SET_Glass"])
    box(coll, "SET_P07_back", [c[0] - s[0] / 2 + 0.05, 0.1, c[2]], [0.02, 2.1, s[2]], 0, sm["SET_Glass"])
    p = props["P08"]
    box(coll, "SET_P08", p["pos"], p["size"], 0, sm["SET_Prop"] if "SET_Prop" in sm else sm["SET_Car"])
    p = props["P09"]
    box(coll, "SET_P09", p["pos"], [0.55, 1.0, 0.55], 0, sm["SET_Dark"])
    # lit shop window and door of the jeweller (night practicals of the image)
    box(coll, "SET_ShopWindow", [3.0, 0.95, -0.115], [4.2, 1.2, 0.01], 0, sm["SET_EmitWindow"])
    box(coll, "SET_DoorGlow", [-0.65, 0.05, 1.1], [0.05, 2.0, 1.6], -59, sm["SET_EmitWindow"])
    return sm, lamps


def lights(scene, phase, lamps, sm):
    for o in [o for o in bpy.data.objects if o.name.startswith("LGT_")]:
        bpy.data.objects.remove(o)
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background")
    sky = nt.nodes.get("Grad") or nt.nodes.new("ShaderNodeTexGradient")
    sky.name = "Grad"
    if phase == "day":
        bg.inputs["Color"].default_value = MT.hex_lin("#B4B8BB")
        bg.inputs["Strength"].default_value = 1.8
        d = bpy.data.lights.new("LGT_sun", "SUN")
        d.energy = 0.9
        d.angle = math.radians(25)
        d.color = MT.hex_lin("#E9E2D6")[:3]
        o = bpy.data.objects.new("LGT_sun", d)
        scene.collection.objects.link(o)
        o.rotation_euler = (math.radians(55), 0, math.radians(-140))
        MT.set_emission(sm, False)
    else:
        bg.inputs["Color"].default_value = MT.hex_lin("#141A26")
        bg.inputs["Strength"].default_value = 0.2
        MT.set_emission(sm, True)
        for i, p in enumerate(lamps):
            d = bpy.data.lights.new(f"LGT_lamp{i}", "POINT")
            d.energy = 220.0 if i < 2 else 40.0
            d.color = MT.hex_lin("#FFC47A")[:3]
            d.shadow_soft_size = 0.12
            o = bpy.data.objects.new(f"LGT_lamp{i}", d)
            scene.collection.objects.link(o)
            o.location = B(p)
        d = bpy.data.lights.new("LGT_shop", "AREA")
        d.energy = 260.0
        d.size = 4.0
        d.color = MT.hex_lin("#FFCF94")[:3]
        o = bpy.data.objects.new("LGT_shop", d)
        scene.collection.objects.link(o)
        o.location = (3.0, -0.4, 1.4)
        o.rotation_euler = (math.radians(-90), 0, 0)


def cam_concept(scene):
    c = QY.BLOCK["camera"]
    yaw, pit = math.radians(c["yaw_deg"]), math.radians(c["pitch_deg"])
    f = (math.sin(yaw) * math.cos(pit), -math.sin(pit), math.cos(yaw) * math.cos(pit))
    o = new_cam(scene, "CAM_concept", B(c["pos"]), B(c["pos"]) + B(f))
    o.data.sensor_fit = "HORIZONTAL"
    o.data.sensor_width = 36.0
    o.data.lens = c["focal_px"] * 36.0 / c["width"]
    return o, (1280, int(round(1280 * c["height"] / c["width"])))


def new_cam(scene, name, loc, target):
    o = bpy.data.objects.get(name)
    if o is None:
        o = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        scene.collection.objects.link(o)
    o.location = Vector(loc)
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    o.data.clip_start = 0.05
    o.data.clip_end = 600
    return o


EYES = {   # level coordinates: eye, target (eye height 1.65 m)
    "quay_east": ((1.0, 1.65, -14.35), (14.0, 0.7, -15.35)),
    "bend_down": ((-10.95, 1.65, -15.1), (-12.6, -2.2, -11.2)),
    "shelter_bend": ((-10.0, 1.65, -7.4), (-11.0, 0.5, -15.4)),
    "post_detail": ((-10.2, 1.65, -11.7), (-11.0, 0.7, -10.7)),
}
VIEWS = ["concept_day", "concept_night", "quay_east_day", "bend_down_day", "bend_down_night", "shelter_bend_day",
         "post_detail_day"]
EXPOSURE = {"day": 0.35, "night": 1.6}


def render_views(o, mats, coll, log, out):
    scene = bpy.context.scene
    from drylib import render as R
    dev = R.setup_cycles(scene, samples=o["samples"], res=(1280, 720))
    log(f"device {dev}")
    sm, lamps = context_set(mats, mats)
    for v in o["views"] or VIEWS:
        name, phase = v.rsplit("_", 1)
        if name == "concept":
            cam, res = cam_concept(scene)
        else:
            e, t = EYES[name]
            cam, res = new_cam(scene, "CAM_" + name, B(e), B(t)), (1280, 720)
            cam.data.sensor_fit = "VERTICAL"
            cam.data.angle_y = math.radians(75.0 if name != "post_detail" else 50.0)
        far = name == "concept"      # far_bank.layer: hidden from the comparison camera except B16
        for ob in bpy.data.objects:
            if ob.name.startswith(("SET_B17", "SET_B18", "SET_B19", "SET_B20", "SET_B21", "SET_G18", "SET_G19")):
                ob.hide_render = far
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y = res
        lights(scene, phase, lamps, sm)
        scene.view_settings.exposure = EXPOSURE[phase]
        path = os.path.join(out, v + ".png")
        t0 = time.time()
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        log(f"render {v}: {time.time() - t0:.1f} s -> {path}")


def main():
    o = args()
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{o['round']}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")

    def log(s):
        print(s)
        logf.write(s + "\n")
        logf.flush()
    log(f"== {BATCH} round {o['round']} {time.strftime('%Y-%m-%d %H:%M:%S')}")
    mats, arch, singles, inst, coll = make(log)
    if o["render"]:
        place(arch, singles, inst, coll)
        render_views(o, mats, coll, log, out)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"))
    log("done")


main()