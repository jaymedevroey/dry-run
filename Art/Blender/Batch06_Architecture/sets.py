"""Set shots: the batch at its builder transforms in the L1 building (drylib.level_l1.build_building), batch 01's
approved FBX models at their placements, the game's day and night keys (ART_BIBLE 5.2, 5.3), one exposure per phase
(batch 01: day +1.42, night +3.42 stops), every view measured against its ART_BIBLE 5.1 band. Where a view lands
outside its band with the shared keys, this module adds review fills of its own (REVIEW_FILLS), never changing
level_l1 for the other batches; each fill is listed in metrics.json."""

import importlib.util
import math
import os

import bpy
from mathutils import Matrix, Vector

from common import A, B, REPO, geo
from drylib import level_l1 as L1
from drylib import render as R

EXPOSURE = {"day": 1.42, "night": 3.42}
BAND = {("public", "day"): (0.16, 0.24), ("public", "night"): (0.04, 0.08), ("staff", "day"): (0.12, 0.20),
        ("staff", "night"): (0.02, 0.05), ("dark", "day"): (0.02, 0.05), ("dark", "night"): (0.02, 0.05),
        ("street", "day"): (0.20, 0.28), ("street", "night"): (0.05, 0.09)}

# name, band zone, camera (Unity), target (Unity), phases, states per assembly per phase
VIEWS = [
    ("set_shopfront", "street", (5.0, 1.65, -3.6), (5.0, 1.35, 0.4), ("day", "night")),
    ("set_shopfront_west", "street", (3.9, 1.65, -2.3), (2.0, 1.25, 0.3), ("day", "night")),
    ("set_front_door_outside", "street", (5.45, 1.65, -1.9), (5.0, 1.1, 0.0), ("day", "night")),
    ("set_front_door_inside", "public", (5.7, 1.65, 2.4), (5.0, 1.05, 0.0), ("day", "night")),
    ("set_scouting_through_door", "street", (5.25, 1.65, -0.42), (6.2, 1.0, 4.5), ("day", "night")),
    ("set_smash_west", "street", (2.7, 1.65, -1.35), (2.2, 1.15, 0.3), ("night",)),
]
STATE = {"day": {"SM_Door_Leaf_Front_B": {"Sign": "Open", "Lock": "Unlocked"}},
         "night": {"SM_Door_Leaf_Front_B": {"Sign": "Closed", "Lock": "Locked"}}}
VIEW_STATE = {"set_smash_west": {"SM_Shopfront_Window_West": {"Glass": "Broken"}}}
EXTRA_VIEWS = []           # circulation and profiles append theirs
REVIEW_FILLS = []          # (name, phase, unity pos, power, colour, radius): set when a view is out of band


def _batch01(coll, materials, log):
    path = os.path.join(REPO, "Art", "Blender", "Batch01_ShowroomFitout", "build.py")
    spec = importlib.util.spec_from_file_location("b01build", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    models = mod.build_models()
    folder = os.path.join(REPO, "Art", "Export", "Batch01_ShowroomFitout")
    grilles = []
    for m in models:
        m.bm.free()
        if m.name in ("SM_Door_Leaf_Front_A", "SM_Door_Frame_Front_A"):
            continue
        f = os.path.join(folder, m.name + ".fbx")
        if not os.path.isfile(f):
            log(f"  batch 01 {m.name}: no FBX")
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=f, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                                 global_scale=1.0, bake_space_transform=True)
        new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        if not new:
            continue
        o = new[0]
        o.data.transform(o.matrix_basis)
        o.matrix_basis = Matrix.Identity(4)
        for slot in o.material_slots:
            base = slot.material.name.split(".")[0] if slot.material else None
            if base in materials:
                slot.material = materials[base]
        for c in list(o.users_collection):
            c.objects.unlink(o)
        for inst, pos, yaw, _ in m.placements:
            mw = Matrix.Translation(B(*pos)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z")
            io = bpy.data.objects.new("B01_" + inst, o.data)
            io.matrix_world = mw
            coll.objects.link(io)
            if m.name == "SM_Grille_Roller_A":
                grilles.append(io)
        bpy.data.objects.remove(o, do_unlink=True)
    log(f"  batch 01 imported: {len(coll.objects)} objects")
    return grilles


def place_all(asms):
    """Every assembly at its first placement; extra placements get linked copies (`_copies`)."""
    for a in asms:
        if not a.placements:
            continue
        inst, pos, yaw, _ = a.placements[0]
        a.root.matrix_world = Matrix.Translation(B(*pos)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z")
    bpy.context.view_layer.update()


def build(scene, asms, materials, log):
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    objs, boxes = L1.build_building(coll, materials)
    g = bpy.data.objects.get("SET_BuildingGlass")
    if g is not None:
        bpy.data.objects.remove(g, do_unlink=True)
    dark = materials["SET_DoorLeaf"]
    for a0, b0, z in L1.INNER_DOORS:
        m = geo.Model("SET_InnerDoor_%s" % a0, kind="architecture")
        m.box(B(a0 + 0.02, 0.01, z - 0.025), B(b0 - 0.02, 2.07, z + 0.025), "SET_DoorLeaf")
        from drylib.export import finish
        finish(m, coll, materials)
    grilles = _batch01(coll, materials, log)
    day, night = L1.build_keys(scene, materials, [dict(name="West", x0=0.1, x1=3.25), dict(name="East", x0=6.75, x1=9.9)])
    L1.build_keys_boh(scene, day, night)
    for name, phase, pos, power, colour, radius in REVIEW_FILLS:
        f = R.light(scene, day if phase == "day" else night, name, "POINT", B(*pos), power=power, colour=colour,
                    radius=radius)
        f.visible_glossy = False
        f.visible_transmission = False
    place_all(asms)
    return coll, grilles, day, night


def render_sets(scene, asms, materials, out, log, only=None):
    coll, grilles, day, night = build(scene, asms, materials, log)
    by_name = {a.name: a for a in asms}
    for a in asms:
        for o in A.meshes(a, visible_only=False):
            o.hide_render = False
        A.pose(a)
    results = {}
    log(f"fixed exposure per phase (batch 01): {EXPOSURE}; review fills {REVIEW_FILLS}")
    for name, zone, cam, target, phases in VIEWS + EXTRA_VIEWS:
        if only and name not in only:
            continue
        for key in phases:
            L1.apply_key(scene, key, day, night)
            for gr in grilles:
                gr.location.z = 0.9 + (0.0 if key == "night" else 1.05)
            for a in asms:
                st = dict(STATE[key].get(a.name, {}))
                st.update(VIEW_STATE.get(name, {}).get(a.name, {}))
                A.pose(a, st)
            R.camera(scene, "Cam", B(*cam), B(*target), fov=R.PLAYER_FOV)
            scene.view_settings.exposure = EXPOSURE[key]
            fname = f"{name}_{key}"
            stats = R.render(scene, os.path.join(out, fname + ".png"), log)
            band = BAND[(zone, key)]
            m = stats["mean_log_luminance"]
            results[fname] = {"file": fname + ".png", "key": key, "camera_unity": cam, "target_unity": target,
                              "exposure_stops": EXPOSURE[key], "band_5_1": band, "in_band": band[0] <= m <= band[1],
                              "stats": stats, "review_fills": [f[0] for f in REVIEW_FILLS if f[1] == key]}
            log(f"  {fname}: {m} band {band} in_band {band[0] <= m <= band[1]}")
    for a in asms:
        A.pose(a)
    coll.hide_render = True
    day.hide_render = night.hide_render = True
    scene.view_settings.exposure = 0.0
    return results
