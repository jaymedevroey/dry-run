"""Batch 23, L1 street furniture (docs/level/L1_block.json P01, P02, P07 to P13): build, export, placement, review.

    blender.exe --background --factory-startup --python Art/Blender/Batch23_L1_StreetFurniture/build.py -- --round 1
    options: --no-render, --views <name,...>, --samples <n>

Writes Art/Export/Batch23_L1_StreetFurniture/SM_L1_Furniture_*.fbx, metrics.json, placement.json and the review round
in Builds/art-review/Batch23_L1_StreetFurniture/round<N>/ (concept camera, eye points by day and night, details,
side-by-sides with concept_01).
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

import context as CTX                  # noqa: E402
import furniture as F                  # noqa: E402
import mats as M                       # noqa: E402
from drylib import export as EX        # noqa: E402
from drylib import materials as MAT    # noqa: E402
from drylib import render as R         # noqa: E402

BATCH = "Batch23_L1_StreetFurniture"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
CONCEPT = os.path.join(REPO, "docs", "reference", "tutorial-surroundings", "concept_01.png")
RES = (1280, 724)
EYE = 1.65

# (model, inventory id, position override): one entry per placed instance.
INSTANCES = [
    ("SM_L1_Furniture_StreetLamp", "P01", None),
    ("SM_L1_Furniture_StreetLamp", "P02", None),
    ("SM_L1_Furniture_BusShelter", "P07", None),
    ("SM_L1_Furniture_ShelterBench", "P08", None),
    ("SM_L1_Furniture_LitterBin", "P09", None),
    ("SM_L1_Furniture_Bollard", "P10", None),
    ("SM_L1_Furniture_Bollard", "P11", None),
    ("SM_L1_Furniture_Bollard", None, [1.8, 0.0, -3.1]),
    ("SM_L1_Furniture_CycleHoop", "P12", None),
    ("SM_L1_Furniture_SignPole", "P13", None),
]
EXTRA_NOTE = ("no inventory id: the concept image shows a third bollard between P11 and the cycle hoop "
              "(image x 1433 px, pavement edge); placed at x 1.8 on the bollard line z -3.1")

# Views in Unity coordinates: (eye, target, vertical fov) or the concept camera ("concept", region or None).
VIEWS = {
    "concept":        ("concept", None),
    "concept_zone":   ("concept", (0, 620, 1200, 740)),
    "concept_pave":   ("concept", (1150, 860, 720, 300)),
    "concept_east":   ("concept", (2000, 640, 480, 360)),
    "eye_shelter":    ((-10.0, EYE, -6.3), (2.0, 1.3, 0.6), 75.0),
    "eye_quaylamp":   ((-10.35, EYE, -1.7), (-10.55, 3.6, 2.4), 75.0),
    "eye_corner":     ((-0.6, EYE, -1.1), (-10.15, 1.0, -7.5), 75.0),
    "detail_lantern": ((-9.75, 3.15, -1.15), (-10.8, 3.48, 0.1), 32.0),
    "detail_lampbase": ((-10.05, 1.25, -1.2), (-10.8, 0.45, 0.1), 42.0),
    "detail_shelter": ((-7.6, EYE, -10.4), (-10.15, 1.05, -7.4), 62.0),
    "detail_bench":   ((-9.65, 1.15, -9.6), (-10.4, 0.40, -8.2), 45.0),
    "detail_timetable": ((-9.75, 1.55, -5.86), (-10.72, 1.42, -5.86), 48.0),
    "detail_bin":     ((-9.35, 1.75, -4.25), (-10.3, 0.75, -3.3), 45.0),
    "detail_bollards": ((1.1, 1.45, -5.4), (1.2, 0.35, -3.1), 55.0),
    "detail_signpole": ((14.9, EYE, -4.6), (16.3, 1.5, -3.0), 60.0),
}
DAY_VIEWS = list(VIEWS)
NIGHT_VIEWS = ["concept", "concept_zone", "eye_quaylamp", "eye_shelter", "eye_corner", "detail_lantern"]
UNITY_POST = {"day": 0.0, "night": 1.5}
REF_REGION = {"concept": (0, 0, 2688, 1520)}


def U2B(p):
    return Vector((p[0], p[2], p[1]))


def r4(v):
    return [round(float(x), 4) for x in v]

# ---------------------------------------------------------------- cameras

def concept_camera(scene, cam_spec, region):
    """The concept image's pinhole camera (Tools/level/l1cam.py); a region renders that crop of the full frame."""
    yaw, pitch = math.radians(cam_spec["yaw_deg"]), math.radians(cam_spec["pitch_deg"])
    f = (math.sin(yaw) * math.cos(pitch), -math.sin(pitch), math.cos(yaw) * math.cos(pitch))
    pos = cam_spec["pos"]
    cam = R.camera(scene, "Cam_" + ("concept" if region is None else "crop"), U2B(pos),
                   U2B((pos[0] + f[0], pos[1] + f[1], pos[2] + f[2])), fov=30.0)
    x0, y0, w, h = region or (0, 0, cam_spec["width"], cam_spec["height"])
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.angle_x = 2 * math.atan(w / 2 / cam_spec["focal_px"])
    cam.data.shift_x = ((x0 + w / 2) - cam_spec["cx"]) / max(w, h)
    cam.data.shift_y = -((y0 + h / 2) - cam_spec["cy"]) / max(w, h)
    scene.render.resolution_x = RES[0]
    scene.render.resolution_y = int(round(RES[0] * h / w))
    return cam


def view_camera(scene, name):
    spec = VIEWS[name]
    for ob in scene.objects:
        if ob.get("hide_concept"):
            ob.hide_render = spec[0] == "concept"
    if spec[0] == "concept":
        return concept_camera(scene, BLOCK_DATA["camera"], spec[1])
    eye, target, fov = spec
    scene.render.resolution_x, scene.render.resolution_y = RES
    cam = R.camera(scene, "Cam_" + name, U2B(eye), U2B(target), fov=fov)
    cam.data.clip_start = 0.05
    cam.data.clip_end = 400
    return cam


# ---------------------------------------------------------------- lights

def unity_dir(yaw_deg, pitch_deg):
    y, p = math.radians(yaw_deg), math.radians(pitch_deg)
    return U2B((math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)))


def build_lights(scene, lamp_points):
    coll = bpy.data.collections.new("Lights")
    scene.collection.children.link(coll)
    day, night = [], []
    sun = R.light(scene, coll, "Sun_Overcast", "SUN", (0, 0, 50), target=Vector((0, 0, 50)) + unity_dir(160, 48),
                  power=1.2, colour="#F3EDE2", angle=40.0)
    day.append(sun)
    moon = R.light(scene, coll, "Moon", "SUN", (0, 0, 50), target=Vector((0, 0, 50)) + unity_dir(-35, 52),
                   power=0.03, colour="#6E86B8", angle=8.0)
    night.append(moon)
    lamps = []
    for name, p in lamp_points:
        lamps.append(R.light(scene, coll, "Lamp_" + name, "POINT", U2B(p), power=220.0, colour=M.LAMP_LIT[0],
                             radius=0.06))
    others = []
    for p in BLOCK_DATA["props"]:
        if p["kind"] == "wall lamp":
            others.append(R.light(scene, coll, "Wall_" + p["id"], "POINT",
                                  U2B((p["pos"][0], p["pos"][1] + 0.15, p["pos"][2])), power=25.0, colour="#FFC58A", radius=0.05))
        elif p["id"] in ("P73", "P74"):
            others.append(R.light(scene, coll, "Tunnel_" + p["id"], "POINT", U2B((p["pos"][0], p["pos"][1] - 0.1, p["pos"][2])),
                                  power=60.0, colour="#FFE6C2", radius=0.1))
    return {"day": day, "night": night, "lamps": lamps, "others": others}


def set_phase(scene, lights, mats, phase, exposure):
    for o in lights["day"]:
        o.hide_render = phase != "day"
    for o in lights["night"]:
        o.hide_render = phase != "night"
    for o in lights["lamps"] + lights["others"]:
        o.hide_render = False
    if phase == "day":
        R.world(scene, "#9EADBD", 1.0)
        M.set_windows(mats, 0.15)
    else:
        R.world(scene, "#0A0D16", 0.5)
        M.set_windows(mats, 0.5)
    # The emitter at its Unity HDR value seen through the review exposure instead of the game's postExposure
    # (ART_BIBLE 5.1: 0 by day, +1.5 at night): HDR x 2^(game - review), so the glass reads as it will in the game.
    M.set_lamp(mats, M.LAMP_LIT[1] * 2 ** (UNITY_POST[phase] - exposure))
    scene.view_settings.exposure = exposure


# ---------------------------------------------------------------- side by side

def _load(path):
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "Non-Color"
    return img


def _pixels(img):
    import numpy as np
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(h, w, 4)


def compare(ref_path, region, render_path, out_path, label_px=0):
    """Reference crop (left) beside the render (right), same height, written as a JPEG."""
    import numpy as np
    ren = _load(render_path)
    rw, rh = ren.size
    rp = _pixels(ren)
    ref = _load(ref_path)
    fw, fh = ref.size
    x0, y0, w, h = region
    full = _pixels(ref)
    crop = full[fh - (y0 + h):fh - y0, x0:x0 + w].copy()        # Blender rows run bottom up
    tmp = bpy.data.images.new("cmp_ref", w, h, alpha=True)
    tmp.colorspace_settings.name = "Non-Color"
    tmp.pixels.foreach_set(crop.ravel())
    tmp.scale(rw, rh)
    cp = _pixels(tmp)
    gap = np.ones((rh, 8, 4), dtype=np.float32)
    both = np.concatenate([cp, gap, rp], axis=1)
    out = bpy.data.images.new("cmp_out", both.shape[1], both.shape[0], alpha=True)
    out.colorspace_settings.name = "Non-Color"
    out.pixels.foreach_set(both.ravel())
    out.file_format = "JPEG"
    out.filepath_raw = out_path
    bpy.context.scene.render.image_settings.quality = 90
    out.save()
    for i in (ren, ref, tmp, out):
        bpy.data.images.remove(i)
    return out_path

# ---------------------------------------------------------------- placement

def placement(models, props):
    inst, lights = [], []
    for model, pid, override in INSTANCES:
        p = props[pid] if pid else None
        pos = override or p["pos"]
        e = {"model": model, "inventory_id": pid, "name": p["name"] if p else "Bollard 3 (no id)",
             "position": r4(pos), "yaw": p["yaw"] if p else 0, "scale": [1, 1, 1], "solid": True,
             "fbx": f"Art/Export/{BATCH}/{model}.fbx"}
        if not p:
            e["note"] = EXTRA_NOTE
        inst.append(e)
        if model == "SM_L1_Furniture_StreetLamp":
            c = F.LANTERN_CENTRE
            lights.append({"instance": pid, "model": model, "position": r4((pos[0] + c[0], pos[1] + c[2], pos[2] + c[1])),
                           "local_offset": r4((c[0], c[2], c[1])), "type": "Point (or a 160 deg downward spot)",
                           "colour": M.LAMP_LIT[0], "palette_key": "street-light (ART_BIBLE 3.1, 2700 K)",
                           "range_m": 10.0, "shadows": "soft", "emitter_slot": "Emit_Lamp_Warm",
                           "emissive_hdr": M.LAMP_LIT[1], "on": "day and night (lit in concept_01)",
                           "note": "inside the lantern glass; the cast iron tray and canopy cover the light below "
                                   "and above, so a light that ignores the lamp's own mesh is right"})
    return {"batch": BATCH, "units": "metres, degrees; Unity axes x east, y up, z north; yaw about +y, 0 looks along +z",
            "pivot": "every model's pivot is the plan centre of its L1_block.json box, on its base",
            "source": "docs/level/L1_block.json props", "instances": inst, "lights": lights,
            "solid_note": "solid: a person bumps into it (lamp column, shelter posts and glass, bench, bin, bollards, "
                          "hoop, pole); the shelter's open east side and its inside stay walkable"}


def main():
    global BLOCK_DATA
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only_views = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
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
    with open(BLOCK, encoding="utf-8") as fh:
        BLOCK_DATA = json.load(fh)
    props = {p["id"]: p for p in BLOCK_DATA["props"]}
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    mats = MAT.build_all()
    MAT.build_security_details(mats)
    M.build(mats)
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    models = F.all_models()
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    metrics = {}
    for m in models:
        EX.finish(m, coll, mats)
        fbx = EX.export_fbx(m, export_dir)
        e = EX.metrics(m, fbx, REPO)
        e["placements"] = [{"instance": i[1] or "no id", "unity_position": r4(i[2] or props[i[1]]["pos"]),
                            "unity_yaw": 0} for i in INSTANCES if i[0] == m.name]
        metrics[m.name] = e
        log(f"{m.name}: {e['triangles']} tris of {e['budget']}, slots {e['material_slots']}, open edges "
            f"{e['open_edges']}, degenerate {e['degenerate_faces']}, footprint match {e['footprint'].get('match')} "
            f"core dev {e['footprint'].get('core_max_deviation_mm')} mm, beyond {e['footprint'].get('beyond_footprint_mm')} mm, "
            f"size {e['bounds_unity']['size']}")
    with open(os.path.join(export_dir, "metrics.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"batch": BATCH, "round": round_no, "models": metrics, "materials_added": M.table()}, fh, indent=2)
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(placement(models, props), fh, indent=2)
    log("wrote metrics.json and placement.json")
    if no_render:
        return
    # Review set: context, instances of the exported meshes, lights.
    for m in models:
        m.obj.hide_render = True
    CTX.build(scene, BLOCK_DATA, mats)
    by_name = {m.name: m for m in models}
    lamp_points = []
    for model, pid, override in INSTANCES:
        pos = override or props[pid]["pos"]
        ob = bpy.data.objects.new(f"{model}_{pid or 'extra'}", by_name[model].obj.data)
        scene.collection.objects.link(ob)
        ob.location = U2B(pos)
        ob.rotation_euler = (0, 0, -math.radians(props[pid]["yaw"] if pid else 0))
        if model == "SM_L1_Furniture_StreetLamp":
            c = F.LANTERN_CENTRE
            lamp_points.append((pid, (pos[0] + c[0], pos[1] + c[2], pos[2] + c[1])))
    lights = build_lights(scene, lamp_points)
    device = R.setup_cycles(scene, samples=samples, res=RES)
    scene.cycles.adaptive_threshold = 0.03
    log(f"cycles device {device}, samples {samples}")
    set_phase(scene, lights, mats, "day", 0.0)
    view_camera(scene, "concept")
    day_exp = R.calibrate(scene, os.path.join(out, "_probe.png"), 0.21, log)
    exposure = {"day": day_exp, "night": round(day_exp + 2.0, 2)}
    log(f"exposure {exposure}")
    stats = {}
    for phase, names in (("day", DAY_VIEWS), ("night", NIGHT_VIEWS)):
        set_phase(scene, lights, mats, phase, exposure[phase])
        for name in names:
            if only_views and name not in only_views:
                continue
            view_camera(scene, name)
            path = os.path.join(out, f"{name}_{phase}.png")
            stats[f"{name}_{phase}"] = R.render(scene, path, log)
            if VIEWS[name][0] == "concept":
                region = VIEWS[name][1] or (0, 0, 2688, 1520)
                c = compare(CONCEPT, region, path, os.path.join(out, f"compare_{name}_{phase}.jpg"))
                log(f"side by side {os.path.basename(c)}")
    with open(os.path.join(out, "review.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"exposure": exposure, "views": {k: list(v) if v[0] != "concept" else ["concept", v[1]]
                                                    for k, v in VIEWS.items()}, "stats": stats}, fh, indent=2, default=str)
    log("done")


BLOCK_DATA = None
main()