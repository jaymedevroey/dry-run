"""Batch 24, L1 vehicles (zone VEHICLES of the M6 L1 art brief, Builds/l1-ref/BRIEF.md): V01 panel van (the crew's van
and the getaway vehicle), V02 estate, V03 hatchback, V04 small saloon. Rigged models (drylib.rig): body, glass, three
lamp emitters, four wheels on their axles, and on the van the sliding door and the two rear doors on their rail and hinges.

    blender.exe --background --factory-startup --python Art/Blender/Batch24_L1_Vehicles/build.py -- --round 1
    options: --no-render, --only V01,V02 (ids), --skip-studio, --skip-level

Writes Art/Export/Batch24_L1_Vehicles/ (nested FBX, LOD1, LOD2, placement.json) and Builds/art-review/<batch>/round<N>/.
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

from drylib import geo                 # noqa: E402
from drylib import materials as MAT    # noqa: E402
from drylib import render as R         # noqa: E402
from drylib import review as RV        # noqa: E402
from drylib import rig as RG           # noqa: E402
import specs as SP                     # noqa: E402

BATCH = "Batch24_L1_Vehicles"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
CONCEPT = os.path.normpath(r"C:\Users\jayme\source\repos\dry-run\docs\reference\tutorial-surroundings\concept_01.png")
U = geo.blender_to_unity

# New slots of this batch (name: albedo sRGB, metallic, smoothness, what it is). Albedo of the paints sampled from the
# concept image (van side #6A6866, estate door #2C2B2B, hatchback door #68615D, saloon #312F30 under overcast light)
# and lifted to albedo; metallic paints keep their smoothness high so the Unity wet layer can sit on them.
NEW_CLASSES = {
    "Paint_Car_SilverGrey": dict(albedo="#858380", metallic=0.55, smooth=0.82,
                                 what="V01 panel van: silver-grey metallic body paint"),
    "Paint_Car_DarkGrey":   dict(albedo="#4C4D50", metallic=0.5, smooth=0.84,
                                 what="V02 estate: dark grey metallic body paint"),
    "Paint_Car_Silver":     dict(albedo="#948D86", metallic=0.6, smooth=0.84,
                                 what="V03 hatchback: warm silver metallic body paint"),
    "Paint_Car_Dark":       dict(albedo="#46434A", metallic=0.45, smooth=0.84,
                                 what="V04 saloon: dark warm grey metallic body paint"),
    "Glass_Car_Tint":       dict(albedo="#1E2326", metallic=0.0, smooth=0.95,
                                 what="tinted vehicle glazing; transparent in Unity (alpha about 0.6), the cabin reads behind it"),
    "Tyre_Rubber":          dict(albedo="#2B2B2C", metallic=0.0, smooth=0.30, what="tyre rubber, tread and sidewalls"),
    "Emit_Car_Head":        dict(albedo="#C9CDD0", metallic=0.5, smooth=0.92,
                                 what="headlamp lens over its reflector (unlit); lit #F4F6FF x 6"),
    "Emit_Car_Tail":        dict(albedo="#6E1916", metallic=0.0, smooth=0.90, what="tail lamp lens (unlit); lit #FF2A1C x 4"),
    "Emit_Car_Indicator":   dict(albedo="#B8742E", metallic=0.0, smooth=0.90,
                                 what="front indicator lens, amber (unlit); lit #FF8A1A x 5"),
    "Plate_Yellow":         dict(albedo="#D8B23C", metallic=0.0, smooth=0.60,
                                 what="rear number plate, retro-reflective yellow, blank (no registration)"),
    "Mirror_Glass":         dict(albedo="#C9CDD0", metallic=1.0, smooth=0.95, what="door mirror glass"),
}
# Kit slot this batch needs before feature/M6-art-l1-kit is merged: stand-in under the kit's name.
STAND_IN = {"Boarding_Ply": dict(albedo="#A88762", metallic=0.0, smooth=0.25,
                                 what="stand-in for the kit slot: plywood lining and load floor of the van's load bay")}
EMIT_ON = {"Emit_Car_Head": ("#F4F6FF", 6.0), "Emit_Car_Tail": ("#FF2A1C", 4.0), "Emit_Car_Indicator": ("#FF8A1A", 5.0)}
REVIEW_EMIT = 0.35   # review renders only: the lit lamps at this share of their Unity HDR strength (no bloom here)
EXISTING = ["Plastic_Dark", "Plastic_White", "Rubber_Smooth", "Fabric_Nylon", "Aluminium_Cast", "Stainless_Brushed",
            "Tool_Steel_Dark", "Steel_Painted"]

SETM = {"SETV_Asphalt": ("#454341", 0.45), "SETV_Paving": ("#6E6A64", 0.35), "SETV_Water": ("#1E2422", 0.9),
        "SETV_Wall": ("#8A8378", 0.15), "SETV_Iron": ("#25272A", 0.4), "SETV_Kerb": ("#7D7A75", 0.3)}

# Crops of the concept image (2688 x 1520 px) per vehicle: x, y, w, h.
CROPS = {"V01": (1880, 790, 400, 240), "V02_V03": (1330, 1020, 1000, 320), "V04": (140, 850, 280, 170)}

# Eye points (Unity, metres; eye 1.65 m above the pavement) and what they look at.
EYES = {
    "eye_van_rear": ((7.4, 1.65, -3.3), (9.6, 1.25, -4.65), "pavement beside the van, at its rear doors"),
    "eye_quay_estate": ((-3.3, 1.65, -15.0), (-3.3, 0.75, -12.3), "quay railing, the estate side on"),
    "eye_quay_hatch": ((5.4, 1.65, -15.0), (5.4, 0.75, -12.3), "quay railing, the hatchback side on"),
    "eye_terrace_saloon": ((-2.5, 1.65, 7.9), (-8.1, 0.7, 10.9), "cafe terrace, south table, at the saloon"),
}


def r4(v):
    return [round(float(x), 4) for x in v]


def ub(p):
    """Blender model point -> Unity."""
    return r4(U(tuple(p)))


def review_material(name, spec):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if name == "Glass_Car_Tint":
        glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
        glossy.inputs["Roughness"].default_value = 0.03
        glossy.inputs["Color"].default_value = (1, 1, 1, 1)
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = MAT.hex_lin("#9AA3A8")
        fr = nt.nodes.new("ShaderNodeFresnel")
        fr.inputs["IOR"].default_value = 1.52
        mix = nt.nodes.new("ShaderNodeMixShader")
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        add.inputs[1].default_value = 0.04
        nt.links.new(fr.outputs["Fac"], add.inputs[0])
        nt.links.new(add.outputs["Value"], mix.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        return m
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = MAT.hex_lin(spec["albedo"])
    bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = 1.0 - spec["smooth"]
    m.diffuse_color = MAT.hex_lin(spec["albedo"])
    return m


def build_materials():
    mats = MAT.build_all()
    for name, spec in list(NEW_CLASSES.items()) + list(STAND_IN.items()):
        mats[name] = review_material(name, spec)
    for name, (hexc, strength) in EMIT_ON.items():
        on = mats[name].copy()
        on.name = name + "__on"
        b = on.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = MAT.hex_lin(hexc)
        b.inputs["Emission Strength"].default_value = strength
        mats[name + "__on"] = on
    for name, (hexc, smooth) in SETM.items():
        mats[name] = review_material(name, dict(albedo=hexc, smooth=smooth))
    return mats

# ---------------------------------------------------------------- export, metrics, placement

def block():
    with open(BLOCK, encoding="utf-8") as fh:
        return json.load(fh)


def vehicle_entry(blk, vid):
    return next(v for v in blk["vehicles"] if v["id"] == vid)


def rig_metrics(r, fbx, trip, lods):
    RG.reset(r)
    r.root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    parts = {}
    total = 0
    for p in r.parts:
        t = RG.tris([p.obj])
        total += t
        parts[p.obj.name] = {"triangles": t, "slots": [m.name for m in p.obj.data.materials],
                             "pivot_unity": ub(p.root_matrix.translation),
                             "parent": p.parent_part.obj.name if p.parent_part else r.name, "note": p.role}
    cores = [RG.core_box(p) for p in r.parts]
    cores = [c for c in cores if c]
    cmn = Vector((min(c[0].x for c in cores), min(c[0].y for c in cores), min(c[0].z for c in cores)))
    cmx = Vector((max(c[1].x for c in cores), max(c[1].y for c in cores), max(c[1].z for c in cores)))
    mn, mx = RG.bounds(RG.meshes(r, visible_only=False))
    fmn, fmx = Vector(r.footprint[0]), Vector(r.footprint[1])
    dev = max(max(abs(a - b) for a, b in zip(cmn, fmn)), max(abs(a - b) for a, b in zip(cmx, fmx)))
    beyond = max(max(fmn[i] - mn[i], mx[i] - fmx[i], 0.0) for i in range(3))
    open_edges = 0
    for p in r.parts:
        me = p.obj.data
        cnt = {}
        for poly in me.polygons:
            for ek in poly.edge_keys:
                cnt[ek] = cnt.get(ek, 0) + 1
        open_edges += sum(1 for v in cnt.values() if v < 2)
    return {
        "id": r.spec["id"], "role": r.role, "triangles": total, "target": [25000, 45000],
        "within_target": 25000 <= total <= 45000, "parts": parts,
        "size_unity": r4(U(tuple(cmx - cmn))), "bounds_with_hardware_unity": {"min": ub(mn), "max": ub(mx)},
        "footprint": {"builder": r.builder, "unity_size": r4(U(tuple(fmx - fmn))),
                      "core_max_deviation_mm": round(dev * 1000, 2), "beyond_footprint_mm": round(beyond * 1000, 1),
                      "match": dev <= geo.FOOTPRINT_TOL,
                      "beyond_note": "door mirrors, handles and the rail cover project as the real fittings do"},
        "open_edges": open_edges, "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"), "roundtrip": trip,
        "lods": [{"lod": d_["lod"], "fbx": os.path.relpath(d_["fbx"], REPO).replace("\\", "/"),
                  "triangles": d_["triangles"]} for d_ in lods],
        "moving_parts": [moving_unity(m) for m in r.moving],
        "emitters": {p.obj.name: p.emitter for p in r.parts if p.emitter},
        "stations": len(r.body.S),
    }


def moving_unity(m):
    out = {"part": m["part"], "kind": m["kind"], "pivot_unity": ub(m["pivot_model"])}
    if "axis_model" in m:
        out["axis_unity"] = r4(U(m["axis_model"]))
    if "open_offset_model" in m:
        out["open_offset_unity"] = r4(U(m["open_offset_model"]))
    if "open_deg" in m:
        out["open_deg_about_axis"] = m["open_deg"]
    if "note" in m:
        out["note"] = m["note"]
    return out


def placement(rigs, blk):
    items = []
    for r in rigs:
        v = vehicle_entry(blk, r.spec["id"])
        items.append({"id": v["id"], "name": v["name"], "model": r.name,
                      "fbx": f"Art/Export/{BATCH}/{r.name}.fbx",
                      "position_unity": v["pos"], "yaw_deg": v["yaw"], "scale": 1.0, "solid": True,
                      "size_unity": [r.spec["W"], r.spec["H"], r.spec["L"]], "json_size": v["size"],
                      "size_note": r.spec.get("H_note", "as the JSON box"),
                      "pivot": "plan centre of the vehicle on the ground under its tyres (the JSON box base centre)",
                      "state": v["state"], "moving_parts": [moving_unity(m) for m in r.moving],
                      "emitters_off_by_default": [p.obj.name for p in r.parts if p.emitter]})
    return {"batch": BATCH, "units": "metres, Unity axes (x east, y up, z north); yaw degrees about +y, 0 = nose north",
            "source": "docs/level/L1_block.json vehicles", "instances": items,
            "collision": "solid: a person bumps into every vehicle; doors and wheels are children of the body"}

# ---------------------------------------------------------------- review set (level context from the JSON)

def _coll(scene, name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
    return c


def _prism_obj(coll, name, poly, z0, z1, mat):
    import bmesh
    bm = bmesh.new()
    lo = [bm.verts.new((p[0], p[1], z0)) for p in poly]
    hi = [bm.verts.new((p[0], p[1], z1)) for p in poly]
    try:
        bm.faces.new(lo)
        bm.faces.new(hi)
    except ValueError:
        pass
    n = len(poly)
    for i in range(n):
        q = (i + 1) % n
        try:
            bm.faces.new((lo[i], lo[q], hi[q], hi[i]))
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def build_context(scene, mats, blk):
    coll = _coll(scene, "Context")
    for g in blk["ground"]:
        poly = [(p[0], p[1]) for p in g["polygon"]]
        kind = g["kind"]
        if kind == "water":
            _prism_obj(coll, "ctx_" + g["name"], poly, g["y"] - 0.5, g["y"], mats["SETV_Water"])
        elif kind in ("road", "bays"):
            _prism_obj(coll, "ctx_" + g["name"], poly, -0.6, g["y"], mats["SETV_Asphalt"])
        else:
            _prism_obj(coll, "ctx_" + g["name"], poly, -2.3 if "Quay" in g["name"] else -0.6, g["y"],
                       mats["SETV_Paving"])
    for b in blk["buildings"]:
        if "view_" in b.get("source", "") and "concept_01" not in b.get("source", ""):
            continue
        _prism_obj(coll, "ctx_" + b["id"], [(p[0], p[1]) for p in b["footprint"]], b.get("base_y", 0.0) - 0.3,
                   b["eaves"], mats["SETV_Wall"])
    q = blk["streets"]["quay"]
    rail = q["railing"]
    h = q["railing_height"]
    import bmesh
    for k, (a, b) in enumerate(zip(rail, rail[1:])):
        for z in (h, h * 0.5):
            _bar_obj(coll, f"ctx_rail{k}_{z}", (a[0], a[1], z), (b[0], b[1], z), 0.022, mats["SETV_Iron"])
    for p in blk["props"]:
        if p["kind"] == "railing post":
            x, y, z = p["pos"]
            _bar_obj(coll, "ctx_" + p["id"], (x, z, 0.0), (x, z, h + 0.04), 0.03, mats["SETV_Iron"])
        if p["id"] in ("P01", "P02"):
            x, y, z = p["pos"]
            _bar_obj(coll, "ctx_" + p["id"], (x, z, 0.0), (x, z, 4.1), 0.06, mats["SETV_Iron"])
    return coll


def _bar_obj(coll, name, p0, p1, r, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=r, depth=1.0)
    ob = bpy.context.active_object
    for c in ob.users_collection:
        c.objects.unlink(ob)
    coll.objects.link(ob)
    ob.name = name
    a, b = Vector(p0), Vector(p1)
    ob.location = (a + b) / 2
    ob.scale = (1, 1, (b - a).length)
    ob.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    ob.data.materials.append(mat)
    return ob


def place_level(rigs, blk):
    for r in rigs:
        v = vehicle_entry(blk, r.spec["id"])
        RG.reset(r)
        x, y, z = v["pos"]
        r.root.matrix_world = Matrix.Translation((x, z, y)) @ Matrix.Rotation(-math.radians(v["yaw"]), 4, "Z")
    bpy.context.view_layer.update()


def show(rigs, keep, doors_open=False):
    for r in rigs:
        RG.reset(r)
        on = r in keep
        for o in RG.descendants(r.root):
            if o.type == "MESH":
                o.hide_render = not on
        if doors_open and on:
            for m in r.moving:
                p = next(pp for pp in r.parts if pp.obj.name == m["part"])
                if m["kind"] == "hinge":
                    RG.move(p, axis=(0, 0, 1), deg=m["open_deg"] * 0.6)
                elif m["kind"] == "slide":
                    RG.move(p, translate=m["open_offset_model"])
    bpy.context.view_layer.update()


def lamps(rigs, mats, lit):
    for r in rigs:
        for p in r.parts:
            if p.emitter:
                slot = p.emitter["slot"]
                p.obj.data.materials[0] = mats[slot + "__on"] if lit else mats[slot]
    for name, (hexc, strength) in EMIT_ON.items():
        b = mats[name + "__on"].node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Strength"].default_value = strength * REVIEW_EMIT


def concept_camera(scene, blk, res_x=1280):
    cam = blk["camera"]
    c = bpy.data.objects.get("ConceptCam")
    if c is None:
        c = bpy.data.objects.new("ConceptCam", bpy.data.cameras.new("ConceptCam"))
        scene.collection.objects.link(c)
    px, py, pz = cam["pos"]
    yaw, pitch = math.radians(cam["yaw_deg"]), math.radians(cam["pitch_deg"])
    f = Vector((math.sin(yaw) * math.cos(pitch), -math.sin(pitch), math.cos(yaw) * math.cos(pitch)))
    c.location = (px, pz, py)
    R.look_at(c, Vector((px + f.x, pz + f.z, py + f.y)))
    c.data.type = "PERSP"
    c.data.sensor_fit = "HORIZONTAL"
    c.data.sensor_width = 36.0
    c.data.lens = cam["focal_px"] * 36.0 / cam["width"]
    c.data.clip_start = 0.1
    c.data.clip_end = 600
    scene.camera = c
    return c


def eye_camera(scene, name, eye, target):
    e, t = Vector(U(eye)), Vector(U(target))
    return R.camera(scene, name, e, t, fov=R.PLAYER_FOV)


def light_level(scene, coll, day):
    for o in list(coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    if day:
        R.world(scene, "#A7AEB6", 1.5)
        R.light(scene, coll, "Sun", "SUN", (0, 0, 50), target=(18, 30, 0), power=0.8, colour="#E8EAF0", angle=25)
        scene.view_settings.exposure = 1.1
    else:
        R.world(scene, "#0C1220", 0.02)
        warm = "#FFC07A"
        for name, loc, pw in (("lamp_P01", (-10.8, 0.1, 4.0), 260), ("lamp_P02", (-9.5, 14.5, 4.0), 260),
                              ("wall_P03", (-1.17, 1.98, 2.45), 45), ("wall_P04", (7.15, -0.15, 2.55), 45),
                              ("van_lamp", (9.0, -2.6, 5.0), 160), ("estate_lamp", (2.0, -14.0, 5.0), 120)):
            R.light(scene, coll, name, "POINT", loc, power=pw, colour=warm, radius=0.15)
        R.light(scene, coll, "shop_glow", "AREA", (3.0, -0.2, 1.6), target=(3.0, -5, 0.5), power=220,
                colour="#FFD9A0", size=2.5)
        scene.view_settings.exposure = 1.0

# ---------------------------------------------------------------- renders

def studio_views(scene, rigs, out, log, cove, lights, studio_coll, ctx, lcoll):
    studio_coll.hide_render = False
    ctx.hide_render = True
    lcoll.hide_render = True
    R.world(scene, "#9A9A9A", 0.35)
    scene.view_settings.exposure = 0.0
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    aspect = 1280 / 720
    views = {}
    for r in rigs:
        r.root.matrix_world = Matrix.Identity(4)
        shots = [("front34", -35, False), ("rear34", 145, False)]
        if r.spec["id"] == "V01":
            shots.append(("rear34_open", -145, True))
        for tag, yaw, opened in shots:
            show(rigs, [r], doors_open=opened)
            r.root.matrix_world = Matrix.Identity(4)
            bpy.context.view_layer.update()
            mn, mx = RG.bounds(RG.meshes(r))
            centre = (mn + mx) / 2
            radius = (mx - mn).length / 2
            d = RV._yaw(Vector((0, 1, 0)), yaw)
            e = math.radians(16)
            dist = R.fit_distance(radius, R.STUDIO_FOV, aspect) * 0.92
            loc = centre + Vector((d.x * math.cos(e) * dist, d.y * math.cos(e) * dist, math.sin(e) * dist))
            R.camera(scene, "Cam", loc, centre, fov=R.STUDIO_FOV)
            RV._place_studio(cove, lights, centre, d, radius)
            path = os.path.join(out, f"{r.name}_{tag}.png")
            views[f"{r.name}_{tag}"] = R.render(scene, path, log)
    return views


def level_views(scene, rigs, mats, blk, out, log, studio_coll, ctx, lcoll):
    studio_coll.hide_render = True
    ctx.hide_render = False
    lcoll.hide_render = False
    views = {}
    place_level(rigs, blk)
    for day in (True, False):
        tag = "day" if day else "night"
        light_level(scene, lcoll, day)
        lamps(rigs, mats, lit=not day)
        show(rigs, rigs)
        place_level(rigs, blk)
        concept_camera(scene, blk)
        scene.render.resolution_x, scene.render.resolution_y = 1280, 724
        scene.render.use_border = False
        path = os.path.join(out, f"concept_cam_{tag}.png")
        views[f"concept_cam_{tag}"] = R.render(scene, path, log)
        if day:
            scene.render.resolution_x, scene.render.resolution_y = 2688, 1520
            scene.render.use_border = True
            scene.render.use_crop_to_border = True
            for key, (x, y, w, h) in CROPS.items():
                scene.render.border_min_x, scene.render.border_max_x = x / 2688, (x + w) / 2688
                scene.render.border_min_y, scene.render.border_max_y = 1 - (y + h) / 1520, 1 - y / 1520
                path = os.path.join(out, f"crop_{key}.png")
                views[f"crop_{key}"] = R.render(scene, path, log)
                side_by_side(path, (x, y, w, h), os.path.join(out, f"compare_{key}.jpg"))
            scene.render.use_border = False
            scene.render.use_crop_to_border = False
        scene.render.resolution_x, scene.render.resolution_y = 1280, 720
        for name, (eye, target, what) in EYES.items():
            if not day and name not in ("eye_van_rear",):
                continue
            eye_camera(scene, "EyeCam", eye, target)
            path = os.path.join(out, f"{name}_{tag}.png")
            views[f"{name}_{tag}"] = R.render(scene, path, log)
            if day and name == "eye_van_rear":
                show(rigs, rigs, doors_open=False)
                van = next(r for r in rigs if r.spec["id"] == "V01")
                show(rigs, rigs)
                for m in van.moving:
                    p = next(pp for pp in van.parts if pp.obj.name == m["part"])
                    if m["kind"] == "hinge":
                        RG.move(p, axis=(0, 0, 1), deg=m["open_deg"] * 0.55)
                    elif m["kind"] == "slide":
                        RG.move(p, translate=m["open_offset_model"])
                bpy.context.view_layer.update()
                path = os.path.join(out, f"{name}_doors_open_{tag}.png")
                views[f"{name}_doors_open_{tag}"] = R.render(scene, path, log)
                show(rigs, rigs)
    lamps(rigs, mats, lit=False)
    return views


_REF = {}


def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def side_by_side(render_png, box, out_jpg):
    """Reference crop above the render crop (same pixels of the concept frame), one JPG."""
    import numpy as np
    if "concept" not in _REF:
        _REF["concept"] = _pixels(CONCEPT)
    ref = _REF["concept"]
    x, y, w, h = box
    H = ref.shape[0]
    rc = ref[H - (y + h):H - y, x:x + w]
    rn = _pixels(render_png)
    if rn.shape[:2] != rc.shape[:2]:
        hh, ww = min(rn.shape[0], rc.shape[0]), min(rn.shape[1], rc.shape[1])
        rn, rc = rn[:hh, :ww], rc[:hh, :ww]
    gap = np.ones((6, rc.shape[1], 4), dtype=np.float32)
    stack = np.concatenate([rn, gap, rc], axis=0)
    k = 2 if stack.shape[1] < 700 else 1
    if k > 1:
        stack = np.repeat(np.repeat(stack, k, axis=0), k, axis=1)
    img = bpy.data.images.new("sbs", stack.shape[1], stack.shape[0], alpha=False)
    img.pixels.foreach_set(stack.astype(np.float32).ravel())
    img.filepath_raw = out_jpg
    img.file_format = "JPEG"
    img.save()
    bpy.data.images.remove(img)

# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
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
    mats = build_materials()
    blk = block()
    coll = _coll(scene, "Models")
    specs = [s for s in SP.ALL if only is None or s["id"] in only]
    rigs = [SP.make(s) for s in specs]
    for r in rigs:
        RG.realize(r, coll, mats)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    os.makedirs(export_dir, exist_ok=True)
    metrics = {}
    for r in rigs:
        RG.reset(r)
        r.root.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        fbx = RG.export_nested(r, export_dir)
        trip = RG.roundtrip(r, fbx, log)
        lods = RG.export_lods_nested(r, export_dir)
        metrics[r.name] = rig_metrics(r, fbx, trip, lods)
        e = metrics[r.name]
        log(f"{r.name}: {e['triangles']} tris, size {e['size_unity']}, footprint dev {e['footprint']['core_max_deviation_mm']} mm "
            f"match {e['footprint']['match']}, beyond {e['footprint']['beyond_footprint_mm']} mm, open edges "
            f"{e['open_edges']}, lods {[x['triangles'] for x in e['lods']]}, trip {trip['ok']}")
    if only is None:
        with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(placement(rigs, blk), fh, indent=2)
            fh.write("\n")
    slots = {k: dict(v, kind="new") for k, v in NEW_CLASSES.items()}
    slots.update({k: dict(v, kind="stand-in for the kit slot") for k, v in STAND_IN.items()})
    extra = {"batch": BATCH, "round": round_no, "slots_added": slots, "slots_existing": EXISTING,
             "emit_on": {k: {"lit": v[0], "strength": v[1]} for k, v in EMIT_ON.items()}}
    views = {}
    if not no_render:
        dev = R.setup_cycles(scene, samples=48, res=(1280, 720))
        scene.cycles.adaptive_threshold = 0.03
        log(f"cycles device {dev}")
        studio_coll, cove, lights = RV.studio(scene, mats)
        ctx = build_context(scene, mats, blk)
        lcoll = _coll(scene, "LevelLights")
        if "--skip-studio" not in argv:
            views.update(studio_views(scene, rigs, out, log, cove, lights, studio_coll, ctx, lcoll))
        if "--skip-level" not in argv and only is None:
            views.update(level_views(scene, rigs, mats, blk, out, log, studio_coll, ctx, lcoll))
    extra["views"] = views
    extra["models"] = metrics
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(extra, fh, indent=2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"))
    log("done")


if __name__ == "__main__":
    main()