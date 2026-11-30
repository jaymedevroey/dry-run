"""Batch 20, the L1 building kit (drylib/kit_l1.py) and its proof: terrace house 1 (B06 in docs/level/L1_block.json,
brick shop with a lit doorway) built from the kit alone at its JSON size, with its openings O21 to O25, roof,
rooflight and chimney; rendered by day and night from the concept image's camera beside the reference crop, and
from two eye points on Canal Side.

    blender.exe --background --factory-startup --python Art/Blender/Batch20_L1_Kit/build.py -- --round 1
    options: --no-render, --samples N
Output: Art/Export/Batch20_L1_Kit/SM_L1_Kit_TerraceHouse1.fbx and placement.json; review renders in
Builds/art-review/Batch20_L1_Kit/round<N>/.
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

from drylib import export as E          # noqa: E402
from drylib import kit_l1 as K          # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
from drylib import shapes as SH         # noqa: E402

BATCH = "Batch20_L1_Kit"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
REF = os.path.join(REPO, "docs", "reference", "tutorial-surroundings", "concept_01.png")
NAME = "SM_L1_Kit_TerraceHouse1"
B06_CROP = (470, 300, 260, 540)          # x, y, w, h in concept_01 pixels: terrace house 1 and its neighbours' edges
EYES = {"eye_front": ((-5.5, 1.65, 18.6), (1.2, 2.6, 18.4)), "eye_oblique": ((-4.0, 1.65, 10.5), (1.0, 3.0, 19.0))}


def load():
    with open(BLOCK, encoding="utf-8") as fh:
        data = json.load(fh)
    b = next(x for x in data["buildings"] if x["id"] == "B06")
    ops = {o["id"]: o for o in data["openings"] if o.get("building") == "B06"}
    return data, b, ops


def build_b06(b, ops):
    """Terrace house 1 from the kit only. Plan points are level (x, z) = Blender (x, y); the model's pivot is the
    footprint's centroid on its base, with no rotation (placement yaw 0)."""
    fp = [tuple(p) for p in b["footprint"]]          # SW front, NW front, NE back, SE back
    sw, nw, ne, se = fp
    piv = (sum(p[0] for p in fp) / 4, sum(p[1] for p in fp) / 4)
    eaves, ridge = b["eaves"], b["ridge"]
    m = K.new_model(NAME, role="L1 B06 terrace house 1, kit proof")
    m.front = Vector((-1.0, 0.0, 0.0))
    info = {"pivot_level": [round(piv[0], 4), 0.0, round(piv[1], 4)], "openings": {}}
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    # front (west, Canal Side): seen from the street its left end is the north corner
    a, c = nw, sw
    flen = (Vector(c) - Vector(a)).length
    o = {k: K.opening_from_json(v, a, c) for k, v in ops.items()}
    for k, v in o.items():
        info["openings"][k] = {"u": round(v.u, 3), "width": v.width, "sill": v.sill, "head": v.head}
    shop, door = o["O22"], o["O21"]
    with K.at(m, K.facade_frame(a, c)):
        K.wall(m, flen, eaves, list(o.values()), "brick")
        K.shopfront(m, shop.u, shop.width, shop.sill, shop.head, fascia=0.42, pilaster=0.26, mullions=2,
                    transom=0.42, lit=True, dress=None)      # JSON state "dim": the shop lit low
        K.door_panelled(m, door.u, door.width, door.head, panels=4, surround="stone")
        K.wall_lamp(m, door.u + door.width / 2, 2.62, lit=True, arm=0.28)
        for k, dress in (("O23", "curtain"), ("O24", ("blind", 0.35)), ("O25", "curtain")):
            w = o[k]
            # JSON heads at 5.0 under eaves at 5.2: the stone head is cut to 0.11 m so it stays under the slates
            K.sash_window(m, w.u, w.sill, width=w.width, height=w.height, lit=False, dress=dress, head="stone",
                          head_depth=min(0.22, eaves - 0.09 - w.head))
        # roof over the whole house in the front wall's frame: depth to the back wall (mean of the two side walls)
        depth = ((Vector(se) - Vector(sw)).length + (Vector(ne) - Vector(nw)).length) / 2
        info["roof_depth"] = round(depth, 3)
        rf = K.gable_roof(m, flen, depth, eaves, ridge, overhang=0.18, verge=0.0, ends=("gable", "gable"))
        info["pitch_deg"] = round(rf["pitch_deg"], 2)
        p = math.radians(rf["pitch_deg"])
        e_hi = eaves - 0.18 * math.tan(p) - 0.06 / math.cos(p)
        g = K.gutter(m, 0.0, flen, e_hi - 0.01, proj=0.06)
        K.downpipe(m, flen - 0.22, e_hi - 0.02, 0.0, gutter_y=g["outlet_y"])
        K.rooflight(m, depth, eaves, ridge, flen * 0.35, 0.9, side="back", length=flen)
    # back (east): left end seen from outside is the south corner
    with K.at(m, K.facade_frame(se, ne)):
        blen = (Vector(ne) - Vector(se)).length
        K.wall(m, blen, eaves, [], "brick")
        K.gutter(m, 0.0, blen, eaves - 0.18 * math.tan(p) - 0.07, proj=0.06)
    # party walls (south against B04, north against B07), between the front and back walls
    for a_, b_ in ((sw, se), (ne, nw)):
        ln = (Vector(b_) - Vector(a_)).length
        with K.at(m, K.facade_frame(a_, b_)):
            K.wall(m, ln - 2 * K.WALL_T, eaves, [], "brick", u0=K.WALL_T)
    # chimney: JSON pos (level x, z), size [along x, height, along z], top
    ch = b["roof"]["chimneys"][0]
    K.chimney(m, ch["pos"][0], ch["pos"][1], eaves, ch["top"], width=ch["size"][0], depth=ch["size"][2],
              pots=ch["pots"])
    m.pop()
    return m, info

# ---------------------------------------------------------------- review set (never exported)

def review_set(scene, mats, piv):
    """Pavement, kerb and road in front of the house, neighbour stand-ins at its party walls, so the house does not
    float (B05 the cafe to the south, B07 to the north). All in Blender world = level (x, z) plan, z up."""
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    s = K.new_model("SET_Ground", kind="architecture")
    s.box((-4.0, 10.0, -0.12), (8.0, 27.0, 0.0), "Stone_Flag")            # pavement and the house's plot
    s.box((-4.15, 10.0, -0.12), (-4.0, 27.0, 0.0), "Granite_Kerb")
    s.box((-14.0, 10.0, -0.30), (-4.15, 27.0, -0.12), "Asphalt")
    for bid, slot in (("B05", "Render_White"), ("B07", "Brick_RedBrown")):      # neighbour stand-ins, JSON prisms
        nb = next(x for x in DATA["buildings"] if x["id"] == bid)
        fp = [tuple(p) for p in nb["footprint"]]
        area = sum(fp[i][0] * fp[(i + 1) % len(fp)][1] - fp[(i + 1) % len(fp)][0] * fp[i][1] for i in range(len(fp)))
        if area < 0:
            fp = fp[::-1]
        SH.plate(s, fp, 0.0, nb["eaves"], slot)
    obj = K.realize(s, coll, mats)
    obj.location = (0.0, 0.0, 0.0)
    return coll


def concept_camera(scene, cam_json, res_x):
    """The concept image's camera (docs/level/L1_block.json camera; Tools/level/l1cam.py) in Blender: Unity
    (x, y, z) -> Blender (x, z, y); vertical field of view from focal_px."""
    yaw, pitch = math.radians(cam_json["yaw_deg"]), math.radians(cam_json["pitch_deg"])
    sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)
    f = Vector((sy * cp, cy * cp, -sp))                  # Blender axes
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
    for o in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)
    coll = scene.collection
    if key == "day":
        # overcast late afternoon: a bright grey sky and a weak, very soft sun from the west-south-west
        R.world(scene, "#B4B8BE", 1.6)
        sun = R.light(scene, coll, "Sun", "SUN", (0, 0, 30), power=0.9, colour="#F2E8DE", angle=25)
        sun.rotation_euler = (math.radians(62), 0.0, math.radians(-110))
        scene.view_settings.exposure = 0.3
    else:
        R.world(scene, "#1A2233", 0.12)
        scene.view_settings.exposure = 2.6
    return key


def lamp_light(scene, m_info, piv, lamp_world):
    R.light(scene, scene.collection, "LampLight", "POINT", lamp_world, power=60.0, colour="#FFC98A", radius=0.08)


def crop_ref(out):
    """The reference crop of B06 (concept_01 pixels B06_CROP) as a JPG beside the renders."""
    img = bpy.data.images.load(REF, check_existing=False)
    x, y, w, h = B06_CROP
    W, H = img.size
    import numpy as np
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(H, W, 4)[H - (y + h):H - y, x:x + w, :].copy()
    bpy.data.images.remove(img)
    out_img = bpy.data.images.new("ref_crop", w, h, alpha=False)
    out_img.pixels.foreach_set(px.ravel())
    out_img.filepath_raw = out
    out_img.file_format = "PNG"
    out_img.save()
    return out

def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def side_by_side(left, right, out):
    """Two images of one height next to each other (render left, reference right), 8 px gap."""
    import numpy as np
    a, b = _pixels(left), _pixels(right)
    h = max(a.shape[0], b.shape[0])
    canvas = np.ones((h, a.shape[1] + b.shape[1] + 8, 4), dtype=np.float32)
    canvas[h - a.shape[0]:, :a.shape[1]] = a
    canvas[h - b.shape[0]:, a.shape[1] + 8:] = b
    img = bpy.data.images.new("sbs", canvas.shape[1], h, alpha=False)
    img.pixels.foreach_set(canvas.ravel())
    img.filepath_raw = out
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return out


def render_crop(scene, cam_json, path, log):
    """The concept camera at full image size with the render border on B06_CROP: pixel for pixel the reference
    crop."""
    concept_camera(scene, cam_json, cam_json["width"])
    x, y, w, h = B06_CROP
    W, H = cam_json["width"], cam_json["height"]
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x / W, (x + w) / W
    scene.render.border_min_y, scene.render.border_max_y = 1 - (y + h) / H, 1 - y / H
    st = R.render(scene, path, log)
    scene.render.use_border = False
    scene.render.use_crop_to_border = False
    return st


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 48
    no_render = "--no-render" in argv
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
    mats = MAT.build_l1()
    global DATA
    data, b, ops = load()
    DATA = data
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    m, info = build_b06(b, ops)
    obj = K.realize(m, coll, mats)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    fbx = E.export_fbx(m, export_dir)
    piv = info["pivot_level"]
    m.placements.append(("B06", piv, 0.0, "L1_block.json B06 footprint centroid"))
    met = E.metrics(m, fbx, REPO)
    met["b06"] = info
    log(f"{NAME}: {met['triangles']} tris of {met['budget']}, slots {met['material_slots']}, open edges "
        f"{met['open_edges']}, size {met['bounds_unity']['size']}, info {info}")
    placement = {"batch": BATCH, "units": "metres, level (Unity) axes: x east, y up, z north; yaw about +y",
                 "instances": [{"model": NAME, "id": "B06", "position": piv, "yaw": 0.0, "scale": 1.0,
                                "solid": True, "lit": ["Emit_Lamp_Warm (wall lamp over the door, O21)"]}]}
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(placement, fh, indent=2)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump({NAME: met}, fh, indent=2)
    obj.location = (piv[0], piv[2], 0.0)
    if no_render:
        log("done (no render)")
        return
    review_set(scene, mats, piv)
    R.setup_cycles(scene, samples=samples, res=(1280, 724))
    cam_json = data["camera"]
    lamp = (piv[0], piv[2], 0.0)
    ref = crop_ref(os.path.join(out, "ref_B06.png"))
    for key in ("day", "night"):
        lighting(scene, key)
        MAT.set_l1_emission(mats, key, scale=0.15 if key == "day" else 0.5)
        if key == "night":
            front = (Vector(b["footprint"][1]) + Vector(b["footprint"][0])) / 2
            o21 = ops["O21"]
            lx, ly = (o21["a"][0] + o21["b"][0]) / 2 - 0.45, (o21["a"][1] + o21["b"][1]) / 2
            R.light(scene, scene.collection, "LampLight", "POINT", (lx, ly, 2.75), power=40.0, colour="#FFC98A",
                    radius=0.08)
        p = os.path.join(out, f"concept_crop_{key}.png")
        render_crop(scene, cam_json, p, log)
        side_by_side(p, ref, os.path.join(out, f"sbs_concept_{key}.png"))
        concept_camera(scene, cam_json, 1280)
        R.render(scene, os.path.join(out, f"concept_full_{key}.png"), log)
        for name, (eye, tgt) in EYES.items():
            if key == "night" and name != "eye_front":
                continue
            R.camera(scene, "EyeCam", (eye[0], eye[2], eye[1]), (tgt[0], tgt[2], tgt[1]), fov=R.PLAYER_FOV)
            scene.render.resolution_x, scene.render.resolution_y = 1280, 720
            R.render(scene, os.path.join(out, f"{name}_{key}.png"), log)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"))
    log("done")


if __name__ == "__main__":
    main()