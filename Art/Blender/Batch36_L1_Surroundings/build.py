"""Batch 36, L1 surroundings (the 01-12 walk): what lies beyond the playable block on every side, so that from no place
a player can stand the empty world shows.

Far layer (far.py, K16 to K19): the ground skirt where no other zone has ground, the hill ring that closes the horizon
round the full circle, far terrace streets and woods on them. Near layer: the canal beyond the bridge and its bend
(canal.py, G21, O64), the quay railing carried on (rows of batch 21's models, P88), the west bank (westbank.py: ground,
walls, lane, buildings B23 to B29, rows of batch 35's trees). The layout and what other zones cover: layout.py.

    blender.exe --background --factory-startup --python Art/Blender/Batch36_L1_Surroundings/build.py -- --round 1
    options: --no-render

Writes Art/Export/Batch36_L1_Surroundings/SM_L1_Surround_*.fbx and placement.json, and the review round to
Builds/art-review/Batch36_L1_Surroundings/round<N>/ (renders, metrics.json, build.log). Helpers and the slot stand-ins
for the review renders come from Batch27 (arch.py, mats.py).
"""

import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "Art", "Blender", "Batch27_L1_FarBankWest"))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as EX       # noqa: E402
from drylib import geo                # noqa: E402
import mats as MT                     # noqa: E402
import canal as CN                    # noqa: E402
import far as FAR                     # noqa: E402
import layout as LY                   # noqa: E402
import westbank as WB                 # noqa: E402

BATCH = "Batch36_L1_Surroundings"
PREFIX = "SM_L1_Surround_"
EXPORT = os.path.join(REPO, "Art", "Export", BATCH)
LOG = []

EXTRA_SLOTS = {   # slots of the L1 slot table (Tools/level/l1_slots.json) that Batch27's review stand-ins lack
    "Grass_Wet": ("#4A5332", 0.65), "Render_Buff": ("#BCAE98", 0.8), "Setts_Gravel": ("#5C574F", 0.5),
    "Asphalt": ("#55524F", 0.7), "Timber_Painted_Light": ("#D9D5CB", 0.55), "Stone_Flag": ("#857B70", 0.7),
    "Ground_Earth": ("#4E4438", 0.7), "Render_White": ("#CEC7BD", 0.8), "Plastic_Dark": ("#2E3033", 0.5),
    "Timber_Hardwood": ("#6E4A34", 0.6), "Foliage_Autumn_Yellow": ("#7A6A36", 0.8), "Foliage_Autumn_Rust": ("#6A4228", 0.8),
    "Bramble_Carpet": ("#564B32", 0.8), "Ivy_Carpet": ("#3E4A2A", 0.7),
}


def log(s):
    line = f"[{time.strftime('%H:%M:%S')}] {s}"
    print(line, flush=True)
    LOG.append(line)


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def materials():
    mats = MT.build_all(uv_scale=2.0)
    for name, (hexc, rough) in EXTRA_SLOTS.items():
        if name not in mats:
            mats[name] = MT.simple(name, hexc, rough)
    return mats


class Item:
    """a model and its placement rows"""

    def __init__(self, model, ids, rows, keep=False, layer=None, note=""):
        self.model, self.ids, self.rows, self.keep, self.layer, self.note = model, ids, rows, keep, layer, note


def world_model(name, kind, ids, role=""):
    m = geo.Model(PREFIX + name, kind=kind, role=role or ", ".join(ids))
    m.pivot = (0.0, 0.0, 0.0)
    m.ids = ids
    return m


# ---------------------------------------------------------------- far layer

def build_far(items):
    rnd = random.Random(3601)
    land = [world_model(f"Land_{k}_Far", "architecture", ["K16", "K17"]) for k in range(FAR.SECTORS)]
    cells = FAR.land(land)
    woods = [world_model(f"Woods_{k}_Far", "prop", ["K17", "K19"]) for k in range(FAR.SECTORS)]
    crowns = FAR.treeline(woods, rnd)
    clumps, crowns2 = FAR.woods(woods, rnd)
    town = [world_model(f"Town_{k}_Far", "architecture", ["K18"]) for k in range(FAR.SECTORS)]
    clusters, houses, lit = FAR.town(town, rnd)
    log(f"far: {cells} skirt cells, {crowns} crest crowns, {clumps} clumps with {crowns2} crowns, "
        f"{clusters} town clusters with {houses} houses ({lit} lit windows at night)")
    for group, keep in ((land, False), (woods, True), (town, False)):
        for m in group:
            if len(m.bm.faces):
                items.append(Item(m, m.ids, [((0.0, 0.0, 0.0), 0.0, 1.0)], keep=keep,
                                  note="far layer, world position; no shadows (_Far)"))


# ---------------------------------------------------------------- near layer: the canal beyond the bridge, the west bank

EXTERN = []        # rows naming models of other batches: (batch, model, (x, y, z), yaw, scale, ids, note)


def build_near(items):
    rnd = random.Random(3602)
    fb = "FarBank"
    m = world_model("CanalNorth", "architecture", ["G21", "K13"])
    CN.canal(m, WB.surface)
    items.append(Item(m, m.ids, [((0.0, 0.0, 0.0), 0.0, 1.0)], layer=fb, note="canal beyond the bridge: full width round the bend west, towpath, quays"))
    m = world_model("Footbridge", "prop", ["O64"])
    CN.footbridge(m, WB.surface)
    items.append(Item(m, m.ids, [((0.0, 0.0, 0.0), 0.0, 1.0)], layer=fb, note="cast-iron footbridge over the west run"))
    m = world_model("Tunnel", "architecture", ["O64"])
    CN.tunnel(m)
    items.append(Item(m, m.ids, [((0.0, 0.0, 0.0), 0.0, 1.0)], layer=fb, note="road over the run's end past the bend, a tunnel mouth"))
    m = world_model("WestGround", "architecture", ["G22", "P81", "K13"])
    cells = WB.ground_mesh(m)
    items.append(Item(m, m.ids, [((0.0, 0.0, 0.0), 0.0, 1.0)], layer=fb, note="west bank ground, uneven"))
    m = world_model("BankWall", "architecture", ["P89"])
    WB.bank_wall(m)
    WB.garden_walls(m)
    items.append(Item(m, m.ids, [((0.0, 0.0, 0.0), 0.0, 1.0)], layer=fb, note="towpath wall, garden walls, field fence"))
    m = world_model("Lane", "architecture", ["G23"])
    WB.lane(m)
    WB.footpath(m, rnd)
    items.append(Item(m, m.ids, [((0.0, 0.0, 0.0), 0.0, 1.0)], layer=fb, note="lane from the bridge to the chapel"))
    m = world_model("LaneLamp", "prop", ["G23"])
    WB.lane_lamp(m)
    items.append(Item(m, m.ids, WB.lane_lamp_rows(), layer=fb, note="lamp column on the lane, lit at night (light at the lantern, L1ArtImport)"))
    names = {"LaneRow": "B23", "CanalCottage": "B24", "LaneCottages": "B25", "Chapel": "B26", "Mill": "B27", "Wharf": "B28",
             "BackRow": "B29"}
    models = {k: world_model(k, "architecture", [v]) for k, v in names.items()}
    WB.buildings(models, rnd)
    for k, mm in models.items():
        items.append(Item(mm, mm.ids, [((0.0, 0.0, 0.0), 0.0, 1.0)], layer=fb, note="west bank building"))
    for model, pos, yaw in CN.railing_rows():
        EXTERN.append(("Batch21_L1_QuayCanal", model, pos, yaw, 1.0, ["P88"], "quay railing carried on past the roadworks"))
    # a narrowboat moored against the soft outer bank of the bend, behind the footbridge: from the quay, the pavements
    # and the roadworks the line through the bridge's arch lands on it, so the canal is seen to go on and be in use
    bx, bz = CN.P(CN.R_OUT - 1.3, CN.BOAT_TH)
    EXTERN.append(("Batch27_L1_FarBankWest", "SM_L1_FarBankWest_P83_Narrowboat", (round(bx, 3), -2.2, round(bz, 3)), -CN.BOAT_TH, 1.0,
                   ["P83"], "narrowboat moored in the bend"))
    trees = WB.plant(rnd)
    for model, pos, yaw, s in trees:
        EXTERN.append(("Batch35_L1_Trees", model, pos, round(yaw, 1), round(s, 3), ["P81", "K13"], "west bank planting"))
    log(f"near: west ground {cells} cells, {len(CN.railing_rows())} railing rows, {len(trees)} planting rows")


# ---------------------------------------------------------------- review renders

def setup_render(scene, w=1600, h=900, samples=48):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    w_ = scene.world or bpy.data.worlds.new("World")
    scene.world = w_
    nt = w_.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    from drylib.materials import hex_lin
    bg.inputs["Color"].default_value = hex_lin("#B4B2AE")
    bg.inputs["Strength"].default_value = 1.4
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 1.5
    sun.angle = math.radians(20)
    o = bpy.data.objects.new("Sun", sun)
    scene.collection.objects.link(o)
    o.rotation_euler = (math.radians(55), 0.0, math.radians(-120))


def camera(scene, eye, yaw, pitch, fov, far=3000.0):
    cam = bpy.data.objects.get("Cam")
    if cam is None:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        scene.collection.objects.link(cam)
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.angle = math.radians(fov)
    cam.data.clip_start = 0.1
    cam.data.clip_end = far
    cam.location = Vector((eye[0], eye[2], eye[1]))
    y, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), -math.sin(p)))
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam


VIEWS = {
    # name: eye (level x, y, z), yaw (0 north, 90 east), pitch (+ down), horizontal fov
    "bank_from_quay": ((-10.2, 1.65, 16.4), -45.0, 1.0, 80.0),
    "bend_through_arch": ((-10.6, 1.65, 38.0), -14.0, 0.0, 70.0),
    "arch_from_roadworks": ((-10.3, 1.65, 17.0), -11.6, 0.0, 40.0),
    "bend_from_above": ((0.0, 55.0, 15.0), -38.0, 38.0, 80.0),
    "lane_to_chapel": ((-32.0, 1.95, 52.5), -90.0, 1.0, 70.0),
    "far_roof_west": ((5.0, 8.0, 5.0), 270.0, 0.0, 90.0),
    "far_overview": ((2.0, 950.0, -700.0), 0.0, 52.0, 70.0),
}

CONTEXT = ["Batch21_L1_QuayCanal", "Batch27_L1_FarBankWest"]


def context(rows):
    """the neighbours for the review renders: batches 21 and 27 as placed, and this batch's rows of other batches"""
    c = coll("Context")
    meshes = {}

    def mesh(batch, model):
        key = (batch, model)
        if key not in meshes:
            path = os.path.join(REPO, "Art", "Export", batch, model + ".fbx")
            if not os.path.exists(path):
                meshes[key] = None
                return None
            before = set(bpy.data.objects)
            bpy.ops.import_scene.fbx(filepath=path, axis_forward="Z", axis_up="Y", bake_space_transform=True)
            new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
            meshes[key] = new[0].data if new else None
            for o in [o for o in bpy.data.objects if o not in before]:
                bpy.data.objects.remove(o, do_unlink=True)
        return meshes[key]

    placed = []
    for batch in CONTEXT:
        doc = json.load(open(os.path.join(REPO, "Art", "Export", batch, "placement.json"), encoding="utf-8"))
        for i in doc["instances"]:
            pos = i.get("position") or i.get("position_unity")
            placed.append((batch, i["model"], pos, i.get("yaw", i.get("yaw_deg", 0.0)) or 0.0, i.get("scale", 1.0)))
    for r in rows:
        if "batch" in r:
            placed.append((r["batch"], r["model"], r["position"], r["yaw"], r["scale"]))
    n = 0
    for batch, model, pos, yaw, scale in placed:
        me = mesh(batch, model)
        if me is None or pos is None:
            continue
        o = bpy.data.objects.new(model, me)
        c.objects.link(o)
        o.location = Vector((pos[0], pos[2], pos[1]))
        o.rotation_euler = (0.0, 0.0, math.radians(-yaw))
        s = scale if isinstance(scale, (int, float)) else scale[0]
        o.scale = (s, s, s)
        n += 1
    log(f"context: {n} instances of {len([k for k, v in meshes.items() if v])} models")


def render_views(out, names):
    scene = bpy.context.scene
    setup_render(scene)
    for name in names:
        eye, yaw, pitch, fov = VIEWS[name]
        camera(scene, eye, yaw, pitch, fov)
        scene.render.filepath = os.path.join(out, name + ".jpg")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        log(f"  render {name} {time.time() - t:.1f}s")


# ---------------------------------------------------------------- main

def r4(v):
    return [round(float(x), 4) for x in v]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    os.makedirs(EXPORT, exist_ok=True)
    for f in os.listdir(EXPORT):                  # a model dropped from the batch must not linger in the export
        if f.endswith(".fbx"):
            os.remove(os.path.join(EXPORT, f))
    clear()
    mats = materials()
    items = []
    build_far(items)
    build_near(items)
    cm = coll("Models")
    cp = coll("Placed")
    metrics, rows = {}, []
    total = 0
    for it in items:
        m = it.model
        bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=0.0002)
        obj = EX.finish(m, cm, mats)
        path = EX.export_fbx(m, EXPORT)
        tris = EX.triangles(obj)
        metrics[m.name] = {"ids": it.ids, "kind": m.kind, "triangles": tris, "material_slots": list(m.slots),
                           "open_edges": m.open_edges, "fbx": os.path.relpath(path, REPO).replace("\\", "/")}
        for pos, yaw, scale in it.rows:
            row = {"model": m.name, "id": it.ids[0], "ids": it.ids, "position": r4(pos), "yaw": yaw, "scale": scale,
                   "solid": False, "note": it.note}
            if it.keep:
                row["keep"] = True
            if it.layer:
                row["layer"] = it.layer
            rows.append(row)
            total += tris
            o = bpy.data.objects.new(m.name + "@" + str(len(rows)), obj.data)
            cp.objects.link(o)
            o.location = Vector((pos[0], pos[2], pos[1]))
            o.rotation_euler = (0.0, 0.0, math.radians(-yaw))
            o.scale = (scale,) * 3
        log(f"{m.name}: {tris} tris, {len(it.rows)} rows, slots {m.slots}")
    for batch, model, pos, yaw, scale, ids, note in EXTERN:
        row = {"model": model, "batch": batch, "id": ids[0], "ids": ids, "position": r4(pos), "yaw": yaw, "scale": scale,
               "solid": False, "layer": "FarBank", "note": note}
        rows.append(row)
    cm.hide_render = True
    for o in cm.objects:
        o.hide_set(True)
        o.hide_render = True
    doc = {
        "batch": BATCH,
        "frame": "level coordinates (Unity): x east, y up, z north, metres; yaw in degrees about +y; FBX per "
                 "ART_PIPELINE 2 (Blender (x, y, z) = Unity (x, z, y))",
        "collision": "none: everything here is outside the playable polygon (solid false on every row)",
        "far": "models ending in _Far cast no shadows (L1ArtImport); rows with keep true are finished foliage, not "
               "stand-ins for the Batch35 library",
        "instances": rows,
        "models": {k: {"triangles": v["triangles"], "ids": v["ids"], "fbx": v["fbx"]} for k, v in metrics.items()},
        "zone_triangles": total,
    }
    with open(os.path.join(EXPORT, "placement.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=1)
    log(f"zone: {len(rows)} instances, {total} triangles placed")
    if not no_render:
        context(rows)
        only = argv[argv.index("--views") + 1].split(",") if "--views" in argv else list(VIEWS)
        render_views(out, only)
    with open(os.path.join(out, "build.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(LOG) + "\n")


main()
