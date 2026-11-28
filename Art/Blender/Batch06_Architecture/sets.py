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
W, D = "SM_Shopfront_Window_West", "SM_Door_Leaf_Front_B"
VIEWS = [
    ("set_shopfront", "street", (5.0, 1.65, -3.6), (5.0, 1.35, 0.4), ("day", "night")),
    ("set_shopfront_west", "street", (3.9, 1.65, -2.3), (2.0, 1.25, 0.3), ("day", "night")),
    ("set_front_door_outside", "street", (5.45, 1.65, -1.9), (5.0, 1.1, 0.0), ("day", "night")),
    ("set_front_door_inside", "public", (5.7, 1.65, 2.4), (5.0, 1.05, 0.0), ("day", "night")),
    ("set_scouting_through_door", "street", (5.25, 1.65, -0.42), (6.2, 1.0, 4.5), ("day", "night")),
    ("set_smash_west", "street", (3.0, 1.65, -2.2), (2.15, 0.85, 0.2), ("day", "night"), {W: {"Glass": "Broken"}}),
    ("set_cracked_west", "street", (3.0, 1.65, -2.2), (2.15, 0.85, 0.2), ("day", "night"), {W: {"Glass": "Cracked"}}),
    ("set_door_broken_outside", "street", (5.45, 1.65, -1.9), (5.0, 1.1, 0.0), ("day", "night"), {D: {"Glass": "Broken"}}),
    ("set_fascia_street", "street", (5.0, 1.65, -7.5), (5.0, 2.2, 0.0), ("day", "night")),
    ("set_fascia_bellbox", "street", (7.4, 1.65, -2.4), (8.3, 2.7, -0.15), ("day",)),
]
STATE = {"day": {"SM_Door_Leaf_Front_B": {"Sign": "Open", "Lock": "Unlocked"}},
         "night": {"SM_Door_Leaf_Front_B": {"Sign": "Closed", "Lock": "Locked"}}}
VIEW_STATE = {}            # view name -> {assembly: {group: state}} (a view's own states may also be its 6th element)
NIGHT_LAMP_SCALE = 0.7     # review set only: the three street lamps at night (set_front_door_outside_night was 0.106
                           # against 0.05..0.09 with the shared key; level_l1 is not changed)
EXTRA_VIEWS = []           # circulation and profiles append theirs
# Review set only (level_l1 unchanged), set after the round 1 measurement: the shared keys' point-light fills and battens
# put the close back-of-house views far over their bands by day and the roof and the alley under; the game bakes these
# as probes (LightingPass), which these point lights only approximate.
REVIEW_FILLS = [           # (name, phase, unity pos, power W, colour, radius)
    ("Review Fill Roof Night A", "night", (2.5, 6.5, 10.5), 220.0, "#8FA3CF", 1.0),
    ("Review Fill Roof Night B", "night", (7.5, 6.5, 5.0), 220.0, "#8FA3CF", 1.0),
    ("Review Fill Roof Day", "day", (5.0, 8.0, 7.0), 650.0, "#E6ECF2", 1.5),
    ("Review Fill Alley Day A", "day", (2.0, 4.5, 16.4), 170.0, "#E6ECF2", 1.0),
    ("Review Fill Alley Day B", "day", (8.0, 4.5, 16.4), 170.0, "#E6ECF2", 1.0),
]
LIGHT_SCALE = {            # (phase, light name prefix): factor
    ("day", "Batten Light Stairwell"): 0.3, ("day", "Fill Storage"): 0.35, ("day", "Batten Light Staff Room"): 0.2,
    ("night", "Fill Staff Room"): 0.3, ("night", "Fill Basement Stairs"): 20.0, ("night", "Fill Stairwell"): 0.85, ("night", "Fill Showroom"): 0.6,
}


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


B02_DOORS = ("Back Door", "Stair Door")      # round 2 (review item 9): the batch 02 doors these pieces meet


def _batch02_doors(coll, materials, log):
    """Batch 02's approved back door and stair door (leaf, ironmongery, frame, door signs) from their FBX at the
    placements in Art/Export/level_door_refit.json, closed."""
    import json
    refit = json.load(open(os.path.join(REPO, "Art", "Export", "level_door_refit.json"), encoding="utf-8"))
    folder = os.path.join(REPO, "Art", "Export", "Batch02_Doors")
    meshes = {}
    n = 0
    for d in refit["doors"]:
        if d["name"] not in B02_DOORS:
            continue
        for m in d["models"]:
            name = m["model"]
            if name not in meshes:
                f = os.path.join(folder, name + ".fbx")
                before = set(bpy.data.objects)
                bpy.ops.import_scene.fbx(filepath=f, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                                         global_scale=1.0, bake_space_transform=True)
                new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
                o = new[0]
                o.data.transform(o.matrix_basis)
                for slot in o.material_slots:
                    base = slot.material.name.split(".")[0] if slot.material else None
                    if base in materials:
                        slot.material = materials[base]
                meshes[name] = o.data
                for x in [o for o in bpy.data.objects if o not in before]:
                    bpy.data.objects.remove(x, do_unlink=True)
            io = bpy.data.objects.new(f"B02_{d['name']}_{name}", meshes[name])
            io.matrix_world = Matrix.Translation(B(*m["world_position"])) @ Matrix.Rotation(-math.radians(m["world_yaw"]), 4, "Z")
            coll.objects.link(io)
            n += 1
    log(f"  batch 02 doors placed: {n} objects ({', '.join(B02_DOORS)})")


def _bellbox_envelope(coll, materials, asms):
    """Review only: batch 04's bell box is not on this branch (its FBX is in LFS on feature/M6-art-b04-security); a
    plain box of its exact size (0.197 x 0.325 x 0.0605) stands at the fascia's BellBox_Mount so the panel reads."""
    from drylib.export import finish
    fa = next((a for a in asms if a.name == "SM_Shopfront_Fascia_A"), None)
    if fa is None:
        return
    import shopfront as SF
    bx, by = SF.BELL
    w, h, dpt = SF.BELL_SIZE
    m = geo.Model("SET_BellBoxEnvelope", kind="architecture")
    m.box(B(bx - w / 2, by - h / 2, SF.FACE - dpt), B(bx + w / 2, by + h / 2, SF.FACE), "Plastic_White", bevel=0.004)
    finish(m, coll, materials)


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
    _batch02_doors(coll, materials, log)
    day, night = L1.build_keys(scene, materials, [dict(name="West", x0=0.1, x1=3.25), dict(name="East", x0=6.75, x1=9.9)])
    L1.build_keys_boh(scene, day, night)
    for name, phase, pos, power, colour, radius in REVIEW_FILLS:
        f = R.light(scene, day if phase == "day" else night, name, "POINT", B(*pos), power=power, colour=colour,
                    radius=radius)
        f.visible_glossy = False
        f.visible_transmission = False
    for o in night.objects:
        if o.type == "LIGHT" and o.name.startswith("Street Lamp"):
            o.data.energy *= NIGHT_LAMP_SCALE
    for (phase, prefix), k in LIGHT_SCALE.items():
        for o in (day if phase == "day" else night).objects:
            if o.type == "LIGHT" and o.name.startswith(prefix):
                o.data.energy *= k
    edit_building(coll, materials)
    place_all(asms)
    _bellbox_envelope(coll, materials, asms)
    return coll, grilles, day, night


def _drop_faces(obj, mn, mx, tol=0.002):
    """Delete the faces of a set mesh lying wholly inside the Unity box mn..mx (the builder boxes this batch's
    models replace)."""
    import bmesh
    bmn, bmx = Vector(B(*mn)), Vector(B(*mx))
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    dead = [f for f in bm.faces if all(all(bmn[i] - tol <= v.co[i] <= bmx[i] + tol for i in range(3)) for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    return len(dead)


def edit_building(coll, materials):
    from drylib.export import finish
    from drylib import materials as MAT
    b = bpy.data.objects["SET_Building"]
    n1 = _drop_faces(b, (5.4, -2.6, 9.7), (6.6, -0.18, 12.6))          # the 13 step boxes: the stair model
    n2 = _drop_faces(b, (7.6, -0.03, 14.1), (9.1, 0.0, 15.0))          # the grate box: the grate model
    n3 = _drop_faces(b, (0.0, 3.0, 12.0), (3.5, 3.2, 14.0))            # staff room ceiling: rebuilt with its hole
    if "SET_Roof" not in materials:
        MAT.SET["SET_Roof"] = dict(albedo="#4A4A4C", smooth=0.25, kind="plain")
        materials["SET_Roof"] = MAT.build("SET_Roof", MAT.SET["SET_Roof"])
    m = geo.Model("SET_Additions", kind="architecture")
    for mn, mx in (((0.0, 3.0, 12.0), (3.5, 3.2, 12.6)), ((0.0, 3.0, 13.5), (3.5, 3.2, 14.0)),
                   ((0.0, 3.0, 12.6), (0.3, 3.2, 13.5)), ((1.2, 3.0, 12.6), (3.5, 3.2, 13.5))):
        m.box(B(*mn), B(*mx), "SET_Ceiling", faces={"+z": "SET_Roof"})
    for mn, mx in (((7.6, -1.6, 14.1), (9.1, -1.4, 15.0)), ((7.6, -1.4, 15.0), (9.1, -0.2, 15.1)),
                   ((7.5, -1.6, 14.1), (7.6, -0.2, 15.1)), ((9.1, -1.6, 14.1), (9.2, -0.2, 15.1))):
        m.box(B(*mn), B(*mx), "SET_Concrete")
    # level_l1 stops the basement walls at the slab's underside (-0.2): in the stairwell void that leaves a 200 mm slot
    # under the ground walls (the builder's basement walls run to -0.02); close it for the stair views
    for mn, mx in (((5.2, -0.2, 9.5), (5.4, 0.0, 12.6)), ((6.6, -0.2, 9.5), (6.8, 0.0, 12.6)), ((5.4, -0.2, 9.4), (6.6, 0.0, 9.6))):
        m.box(B(*mn), B(*mx), "SET_PlasterBack")
    finish(m, coll, materials)
    # roof finish on the slab tops (the set's ceilings carry the ceiling material on every face)
    names = [mt.name for mt in b.data.materials]
    if "SET_Roof" not in names:
        b.data.materials.append(materials["SET_Roof"])
    ri = [mt.name for mt in b.data.materials].index("SET_Roof")
    for p in b.data.polygons:
        c = p.center
        if p.normal.z > 0.9 and abs(c.z - 3.2) < 0.003 and 0 <= c.x <= 10 and 0 <= c.y <= 14:
            p.material_index = ri
    return n1, n2, n3


def render_sets(scene, asms, materials, out, log, only=None):
    coll, grilles, day, night = build(scene, asms, materials, log)
    by_name = {a.name: a for a in asms}
    for a in asms:
        for o in A.meshes(a, visible_only=False):
            o.hide_render = False
        A.pose(a)
    results = {}
    log(f"fixed exposure per phase (batch 01): {EXPOSURE}; review fills {REVIEW_FILLS}")
    for entry in VIEWS + EXTRA_VIEWS:
        name, zone, cam, target, phases = entry[:5]
        own = entry[5] if len(entry) > 5 else {}
        if only and name not in only:
            continue
        for key in phases:
            L1.apply_key(scene, key, day, night)
            for gr in grilles:
                gr.location.z = 0.9 + (0.0 if key == "night" else 1.05)
            for a in asms:
                st = dict(STATE[key].get(a.name, {}))
                st.update(VIEW_STATE.get(name, {}).get(a.name, {}))
                st.update(own.get(a.name, {}))
                A.pose(a, st)
            R.camera(scene, "Cam", B(*cam), B(*target), fov=R.PLAYER_FOV)
            scene.view_settings.exposure = EXPOSURE[key]
            fname = f"{name}_{key}"
            stats = R.render(scene, os.path.join(out, fname + ".png"), log)
            band = BAND[(zone, key)]
            m = stats["mean_log_luminance"]
            results[fname] = {"file": fname + ".png", "key": key, "camera_unity": cam, "target_unity": target,
                              "states": {k: v for k, v in own.items()},
                              "exposure_stops": EXPOSURE[key], "band_5_1": band, "in_band": band[0] <= m <= band[1],
                              "stats": stats, "review_fills": [f[0] for f in REVIEW_FILLS if f[1] == key],
                              "review_light_scale": {f"{p}:{n}": k for (p, n), k in LIGHT_SCALE.items() if p == key},
                              "night_street_lamp_scale": NIGHT_LAMP_SCALE if key == "night" else None}
            log(f"  {fname}: {m} band {band} in_band {band[0] <= m <= band[1]}")
    for a in asms:
        A.pose(a)
    coll.hide_render = True
    day.hide_render = night.hide_render = True
    scene.view_settings.exposure = 0.0
    return results
