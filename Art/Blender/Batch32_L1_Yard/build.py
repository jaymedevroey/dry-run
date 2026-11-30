"""Batch 32, L1 zone "yard": the service yard between the jeweller's side passage and the railway cottages.

Models (docs/level/L1_block.json ids): fire escape stair P39, landing P40, stair gate P41 with its padlock, cage panel
P42, air conditioning units P31 to P33 with fans, rack and pipe runs, wheelie bins P37 and P38 with separate lids,
clutter under the stair P43, yard ground G13 with its Wet vertex colour mask (R wet 0 dry to 1 standing water, G dirt).

    blender.exe --background --factory-startup --python Art/Blender/Batch32_L1_Yard/build.py -- --round 1
    options: --no-render, --samples N, --only-day, --views a,b
Output: Art/Export/Batch32_L1_Yard/SM_L1_Yard_*.fbx and placement.json; review renders, side-by-sides and
metrics.json in Builds/art-review/Batch32_L1_Yard/round<N>/.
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
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))
sys.path.insert(0, HERE)

from drylib import export as E          # noqa: E402
from drylib import kit_l1 as K          # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
from drylib import shapes as SH         # noqa: E402

import yardlib as Y                     # noqa: E402
import fire_escape as FE                # noqa: E402
import yard_props as YP                 # noqa: E402
import yard_ground as YG                # noqa: E402

BATCH = "Batch32_L1_Yard"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
REF = os.path.join(REPO, "docs", "reference", "tutorial-surroundings", "concept_01.png")
CROP = (1560, 520, 440, 420)            # x, y, w, h in concept_01 pixels: the yard, fire escape, bins, units
EYES = {                                # level (x, y, z) eye and target; eye height 1.65 m above what one stands on
    "eye_mouth": ((11.25, 1.65, -0.70), (10.3, 1.3, 4.5)),
    "eye_gate": ((12.30, 1.65, -0.10), (12.3, 1.15, 0.9)),
    "eye_landing_down": ((12.25, 4.85, 5.35), (12.3, 1.6, 1.4)),
    "eye_landing_wall": ((12.40, 4.85, 5.30), (9.2, 4.5, 5.85)),
    "eye_across": ((10.50, 1.65, -14.6), (10.5, 2.5, 2.0)),
    "eye_yard_in": ((9.00, 1.65, 4.30), (12.0, 1.0, 0.6)),
    "eye_landing_ac": ((9.30, 4.85, 5.05), (7.0, 4.0, 1.0)),
    "detail_padlock": ((12.55, 1.30, 0.45), (12.76, 1.05, 0.86)),
}
NIGHT_VIEWS = ("eye_mouth", "eye_gate", "eye_landing_down")


def load():
    with open(BLOCK, encoding="utf-8") as fh:
        return json.load(fh)


def prop(data, pid):
    return next(p for p in data["props"] if p["id"] == pid)


def models(data):
    """Every model with its instances: (model, [(id, level position, yaw, solid, note)])."""
    out = []
    p = {k: prop(data, k) for k in ("P31", "P32", "P33", "P37", "P38", "P39", "P40", "P41", "P42", "P43")}
    out.append((FE.build_stair(), [("P39", p["P39"]["pos"], 0.0, True, "walkable: the grey-box ramp carries the player")]))
    out.append((FE.build_landing(), [("P40", p["P40"]["pos"], 0.0, True, "deck top 3.2 = the grey-box landing")]))
    out.append((FE.build_cage(), [("P42", p["P42"]["pos"], 0.0, True, "cage panel, gate hanging post, latch post")]))
    out.append((FE.build_gate(), [("P41", [FE.HINGE[0], 0.0, FE.HINGE[1]], 0.0, True,
                                   "hinge pivot; opens to -z (street), as L1Builder.Gate hangs it")]))
    out.append((FE.build_padlock(), [("P41_padlock", list(FE.PADLOCK_PIVOT), 0.0, False,
                                      "hangs in the staple of the latch post; remove when picked")]))
    for name, h, ids in (("SM_L1_Yard_ACUnit_A", 0.7, ("P31", "P32")), ("SM_L1_Yard_ACUnit_B", 0.8, ("P33",))):
        u = YP.build_ac_unit(name, h, p[ids[0]]["pos"], "/".join(ids))
        out.append((u, [(i, p[i]["pos"], 0.0, True, "on the side passage roof") for i in ids]))
        fan = YP.build_ac_fan(name.replace("ACUnit", "ACFan"), h, (0, 0, 0))
        cx, cz, _ = YP.fan_geometry(h)
        out.append((fan, [(i + "_fan", [p[i]["pos"][0] + cx, p[i]["pos"][1] + cz, p[i]["pos"][2] + YP.FAN_Y], 0.0,
                           False, "spins about level z while running") for i in ids]))
    out.append((YP.build_ac_rack(), [("P33_rack", [6.6, 3.6, 0.9], 0.0, True, "P33's rack over P31")]))
    out.append((YP.build_ac_pipes([p[i]["pos"] for i in ("P31", "P32", "P33")]),
                [("P31-P33_pipes", [6.0, 3.6, 1.26], 0.0, False, "trunking and pipe runs")]))
    for name, slot, pid in (("SM_L1_Yard_BinBody_Green", "Plastic_Bin_Green", "P37"),
                            ("SM_L1_Yard_BinBody_Grey", "Plastic_Bin_Grey", "P38")):
        out.append((YP.build_bin_body(name, slot, p[pid]["pos"], pid),
                    [(pid, p[pid]["pos"], 0.0, True, "cover: a player may hide behind it")]))
    hy, hz = YP.BIN_HINGE[1], YP.BIN_HINGE[2]
    out.append((YP.build_bin_lid("SM_L1_Yard_BinLid", (0, 0, 0)),
                [(pid + "_lid", [p[pid]["pos"][0], hz, p[pid]["pos"][2] + hy], 0.0, False,
                  "hinge pivot; opens by rotating about level x (negative angle lifts the front)") for pid in ("P37", "P38")]))
    out.append((YG.build_clutter(), [("P43", p["P43"]["pos"], 0.0, True, "")]))
    out.append((YG.build_ground(), [("G13", list(YG.G_PIVOT), 0.0, True, "floor: slab tops at 0 on the polygon edges")]))
    return out

# ---------------------------------------------------------------- review set (never exported)

def _plate(s, fp, z0, z1, slot):
    fp = [tuple(q) for q in fp]
    if Y.area2(fp) < 0:
        fp = fp[::-1]
    SH.plate(s, fp, z0, z1, slot)


def review_set(scene, mats, data):
    """Stand-ins of the neighbours so the yard does not float: pavement, kerb and road, the jeweller's corner block
    and side passage, the rear range's south wall with the fire exit and stair window (kit), the cottage and the
    brick block with their roofs. Blender world = level (x, z) plan, z up."""
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    b = {x["id"]: x for x in data["buildings"]}
    o = {x["id"]: x for x in data["openings"]}
    s = K.new_model("SET_Yard", kind="architecture")
    s.box((-2.0, -3.6, -0.12), (22.0, 0.0, 0.0), "Stone_Flag")
    s.box((-2.0, -3.75, -0.25), (22.0, -3.6, 0.0), "Granite_Kerb")
    s.box((-2.0, -11.2, -0.30), (22.0, -3.75, -0.12), "Asphalt")
    s.box((-2.0, -15.6, -0.30), (22.0, -11.2, -0.10), "Stone_Flag")
    s.box((-2.0, -18.0, -2.4), (22.0, -15.6, -2.2), "Water_Canal")
    _plate(s, b["B01"]["footprint"], 0.0, 6.4, "Stone_Ashlar_Buff")
    Y.prism_x(s, [(-0.2, 6.4), (6.2, 6.4), (2.6, 7.8)], -1.3, 6.0, "Slate_Roof")
    s.box((5.15, 2.25, 6.4), (6.25, 2.95, 9.5), "Brick_RedBrown")
    _plate(s, b["B02"]["footprint"], 0.0, 3.58, "Render_Buff")
    s.box((6.0, 0.0, 3.58), (8.3, 6.0, 3.6), "Lead_Sheet")
    s.box((8.15, 0.0, 3.6), (8.3, 6.0, 3.75), "Stone_Dressed")
    _plate(s, [(3.6, 6.3), (12.8, 6.3), (12.8, 9.4), (3.6, 9.4)], 0.0, 6.4, "Render_Buff")
    s.box((3.6, 6.0, 6.4), (12.8, 9.4, 6.5), "Stone_Dressed")
    _plate(s, b["B13"]["footprint"], 0.0, 5.3, "Brick_RedBrown")
    Y.prism_x(s, [(-0.8, 5.25), (4.6, 5.25), (1.9, 7.0)], 12.8, 18.6, "Slate_Roof")
    Y.prism_x(s, [(-0.6, 5.3), (4.4, 5.3), (1.9, 6.9)], 12.8, 12.9, "Brick_RedBrown")
    s.box((-20.0, -46.0, -2.4), (30.0, -36.0, 9.0), "Brick_RedBrown")
    _plate(s, b["B14"]["footprint"], 0.0, 7.8, "Brick_RedBrown")
    Y.prism_x(s, [(4.2, 7.75), (11.7, 7.75), (8.0, 9.6)], 12.7, 20.0, "Slate_Roof")
    Y.prism_x(s, [(4.4, 7.8), (11.5, 7.8), (8.0, 9.5)], 12.8, 12.9, "Brick_RedBrown")
    s.box((13.0, 6.0, 7.8), (13.9, 6.9, 11.4), "Brick_RedBrown")
    # rear range south wall from the kit: fire exit O09 (steel door), stair window O10 (lit dim), wall lamp
    a, c = (3.6, 6.0), (12.8, 6.0)
    ops = [K.opening_from_json(o[k], a, c) for k in ("O09", "O10")]
    with K.at(s, K.facade_frame(a, c)):
        K.wall(s, 9.2, 6.4, ops, "render_buff", t=0.30)
        d9, w10 = ops
        s.box((d9.u, 0.08, d9.sill), (d9.u + d9.width, 0.13, d9.head), "Steel_Painted_Secure")
        K.sash_window(s, w10.u, w10.sill, width=w10.width, height=w10.head - w10.sill, lit=True,
                      dress=("blind", 0.6), head="stone")
        K.wall_lamp(s, d9.u + d9.width / 2, d9.head + 0.28, lit=True, arm=0.30)
    # side door O08 of the passage (dark grey stand-in)
    s.box((6.6, -0.05, 0.0), (7.7, 0.0, 2.1), "Steel_Painted_Secure")
    obj = K.realize(s, coll, mats)
    return coll


def concept_camera(scene, cam_json, res_x):
    yaw, pitch = math.radians(cam_json["yaw_deg"]), math.radians(cam_json["pitch_deg"])
    sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)
    f = Vector((sy * cp, cy * cp, -sp))
    r = Vector((cy, -sy, 0.0))
    u = r.cross(f)
    cam = bpy.data.objects.get("ConceptCam")
    if cam is None:
        cam = bpy.data.objects.new("ConceptCam", bpy.data.cameras.new("ConceptCam"))
        scene.collection.objects.link(cam)
    rot = Matrix(((r.x, u.x, -f.x), (r.y, u.y, -f.y), (r.z, u.z, -f.z)))
    p = cam_json["pos"]
    cam.matrix_world = Matrix.Translation((p[0], p[2], p[1])) @ rot.to_4x4()
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = 2 * math.atan(cam_json["height"] / 2 / cam_json["focal_px"])
    cam.data.clip_start, cam.data.clip_end = 1.0, 2000.0
    scene.camera = cam
    scene.render.resolution_x = res_x
    scene.render.resolution_y = round(res_x * cam_json["height"] / cam_json["width"])
    return cam


def lighting(scene, key):
    for ob in [ob for ob in scene.objects if ob.type == "LIGHT"]:
        bpy.data.objects.remove(ob, do_unlink=True)
    coll = scene.collection
    if key == "day":
        R.world(scene, "#B4B8BE", 1.6)
        sun = R.light(scene, coll, "Sun", "SUN", (0, 0, 30), power=0.9, colour="#F2E8DE", angle=25)
        sun.rotation_euler = (math.radians(62), 0.0, math.radians(-110))
        scene.view_settings.exposure = 0.3
    else:
        R.world(scene, "#1A2233", 0.12)
        scene.view_settings.exposure = 2.6
        # stand-in for the jeweller agent's fire exit lamp (O09) and side door lamp (O08); a street lamp's spill
        R.light(scene, coll, "FireExitLamp", "POINT", Y.L(11.70, 5.58, 5.70), power=60.0, colour="#FFC98A", radius=0.08)
        R.light(scene, coll, "SideDoorLamp", "POINT", Y.L(7.15, 2.62, -0.30), power=40.0, colour="#FFC98A", radius=0.08)
        R.light(scene, coll, "StreetSpill", "POINT", Y.L(4.0, 4.1, -3.3), power=80.0, colour="#FFB872", radius=0.15)


def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def _save(arr, out):
    img = bpy.data.images.new("tmp_out", arr.shape[1], arr.shape[0], alpha=False)
    img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = out
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return out


def crop_ref(out):
    import numpy as np
    px = _pixels(REF)
    H = px.shape[0]
    x, y, w, h = CROP
    return _save(px[H - (y + h):H - y, x:x + w, :].copy(), out)


def side_by_side(left, right, out):
    import numpy as np
    a, b = _pixels(left), _pixels(right)
    h = max(a.shape[0], b.shape[0])
    canvas = np.ones((h, a.shape[1] + b.shape[1] + 8, 4), dtype=np.float32)
    canvas[h - a.shape[0]:, :a.shape[1]] = a
    canvas[h - b.shape[0]:, a.shape[1] + 8:] = b
    return _save(canvas, out)


def render_crop(scene, cam_json, path, log):
    concept_camera(scene, cam_json, cam_json["width"])
    x, y, w, h = CROP
    W, H = cam_json["width"], cam_json["height"]
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x / W, (x + w) / W
    scene.render.border_min_y, scene.render.border_max_y = 1 - (y + h) / H, 1 - y / H
    st = R.render(scene, path, log)
    scene.render.use_border = False
    scene.render.use_crop_to_border = False
    return st

# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 32
    views = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    no_render = "--no-render" in argv
    only_day = "--only-day" in argv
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
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    mats = MAT.build_l1()
    data = load()
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    os.makedirs(export_dir, exist_ok=True)
    built = models(data)
    metrics, instances, new_slots = {}, [], set()
    for m, insts in built:
        Y.ensure_slots(mats, m.slots)
        new_slots |= {s for s in m.slots if s in Y.SLOTS}
        obj = E.finish(m, coll, mats)
        extra = {}
        if m.name == "SM_L1_Yard_Ground":
            extra["wet_mask"] = YG.paint_wet_mask(obj)
        fbx = E.export_fbx(m, export_dir)
        for iid, pos, yaw, solid, note in insts:
            m.placements.append((iid, list(pos), yaw, note))
            instances.append({"model": m.name, "id": iid, "position": [round(v, 4) for v in pos], "yaw": yaw,
                              "scale": 1.0, "solid": solid, "note": note})
        met = E.metrics(m, fbx, REPO)
        met.update(extra)
        metrics[m.name] = met
        log(f"{m.name}: {met['triangles']} tris of {met['budget']}, slots {met['material_slots']}, open edges "
            f"{met['open_edges']}, degenerate {met['degenerate_faces']}, size {met['bounds_unity']['size']}")
        # review instances (linked duplicates) at their level positions
        for k, (iid, pos, yaw, solid, note) in enumerate(insts):
            ob = obj if k == 0 else bpy.data.objects.new(f"{m.name}.{iid}", obj.data)
            if k:
                coll.objects.link(ob)
            ob.location = Y.L(*pos)
            ob.rotation_euler = (0.0, 0.0, -math.radians(yaw))
    placement = {"batch": BATCH, "units": "metres, level (Unity) axes: x east, y up, z north; yaw about +y",
                 "pivot": "each model's FBX origin is the position below (props: plan centre on the base; gate and "
                          "lid: hinge axis; fans: hub on the spin axis; padlock: shackle crown; ground: polygon SW corner)",
                 "wet_mask": "SM_L1_Yard_Ground carries the FLOAT_COLOR vertex colour 'Wet': R wet (0 dry, 1 standing "
                             "water), G dirt, B 0, A 1 (batch 25 convention)",
                 "instances": instances}
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(placement, fh, indent=2)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump({"models": metrics, "new_slots": {k: Y.SLOTS[k] for k in sorted(new_slots)}}, fh, indent=2)
    if no_render:
        log("done (no render)")
        return
    review_set(scene, mats, data)
    Y.wet_ground_review(mats["Concrete_Slab"])
    for name in ("Cast_Iron_Black", "Plastic_Bin_Green", "Plastic_Bin_Grey", "Paint_Condenser_White", "Galvanised"):
        if name in mats:
            Y.wet_sheen_review(mats[name], 0.3)
    R.setup_cycles(scene, samples=samples, res=(1280, 720))
    cam_json = data["camera"]
    ref = crop_ref(os.path.join(out, "ref_yard.png"))
    for key in (("day",) if only_day else ("day", "night")):
        lighting(scene, key)
        MAT.set_l1_emission(mats, key, scale=0.15 if key == "day" else 0.5)
        scene.view_settings.exposure = 0.3 if key == "day" else 2.6
        if views is None or "concept" in views:
            p = os.path.join(out, f"concept_crop_{key}.png")
            render_crop(scene, cam_json, p, log)
            side_by_side(p, ref, os.path.join(out, f"sbs_concept_{key}.png"))
            concept_camera(scene, cam_json, 1280)
            R.render(scene, os.path.join(out, f"concept_full_{key}.png"), log)
        for name, (eye, tgt) in EYES.items():
            if views is not None and name not in views:
                continue
            if key == "night" and name not in NIGHT_VIEWS:
                continue
            R.camera(scene, "EyeCam", Y.L(*eye), Y.L(*tgt), fov=35.0 if name.startswith("detail") else 60.0)
            scene.view_settings.exposure = 1.5 if key == "day" else 3.2
            scene.render.resolution_x, scene.render.resolution_y = 1280, 720
            R.render(scene, os.path.join(out, f"{name}_{key}.png"), log)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"))
    log("done")


if __name__ == "__main__":
    main()