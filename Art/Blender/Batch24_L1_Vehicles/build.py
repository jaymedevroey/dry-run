"""Batch 24, L1 vehicles (zone VEHICLES of the M6 L1 art brief, Builds/l1-ref/BRIEF.md): V01 panel van (the crew's van
and the getaway vehicle), V02 estate, V03 hatchback, V04 small saloon. Round 7 rebuild: smooth parametric bodies
(body.py), grooved shut lines, lens-over-reflector lamps, real wheels, glass with thickness and a cabin behind it
(parts.py, specs.py). Rigged models as before (drylib.rig export): body, glass, three lamp emitters, four wheels on
their axles, and on the van the sliding door and the two rear doors on their rail and hinges.

    blender.exe --background --factory-startup --python Art/Blender/Batch24_L1_Vehicles/build.py -- --round 7
    options: --no-render, --only V01,V02 (ids), --views front34,side (subset of the review views)

Writes Art/Export/Batch24_L1_Vehicles/ (nested FBX, LOD1, LOD2, placement.json) and Builds/art-review/<batch>/round<N>/.
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import geo                 # noqa: E402
from drylib import materials as MAT    # noqa: E402
from drylib import render as R         # noqa: E402
from drylib import rig as RG           # noqa: E402

BATCH = "Batch24_L1_Vehicles"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
CONCEPT = os.path.normpath(r"C:\Users\jayme\source\repos\dry-run\docs\reference\tutorial-surroundings\concept_01.png")
U = geo.blender_to_unity

# Slots of this batch (name: albedo sRGB, metallic, smoothness, what it is). Paints sampled from the concept image
# under overcast light and lifted to albedo: the estate dark grey, the hatchback a cool silver (not beige), the saloon
# a dark warm grey-brown, the van an off-white (the concept's light van, dirty). Metallic paints keep a high smoothness
# so the Unity wet layer can sit on them.
NEW_CLASSES = {
    "Paint_Car_White":      dict(albedo="#C4C7C8", metallic=0.0, smooth=0.80,
                                 what="V01 panel van: off-white solid body paint (round 7; replaces Paint_Car_SilverGrey)"),
    "Paint_Car_DarkGrey":   dict(albedo="#3D3F43", metallic=0.5, smooth=0.86,
                                 what="V02 estate: dark grey metallic body paint"),
    "Paint_Car_Silver":     dict(albedo="#A3A7AB", metallic=0.65, smooth=0.84,
                                 what="V03 hatchback: cool silver metallic body paint"),
    "Paint_Car_Dark":       dict(albedo="#3B3735", metallic=0.45, smooth=0.84,
                                 what="V04 saloon: dark warm grey metallic body paint"),
    "Glass_Car_Tint":       dict(albedo="#1E2326", metallic=0.0, smooth=0.95,
                                 what="tinted vehicle glazing; transparent in Unity (alpha about 0.6), the cabin reads behind it"),
    "Tyre_Rubber":          dict(albedo="#2B2B2C", metallic=0.0, smooth=0.30, what="tyre rubber, tread and sidewalls"),
    "Emit_Car_Head":        dict(albedo="#C9CDD0", metallic=0.5, smooth=0.92,
                                 what="headlamp bulb areas behind the lens (unlit); lit #F4F6FF x 6"),
    "Emit_Car_Tail":        dict(albedo="#6E1916", metallic=0.0, smooth=0.90, what="tail lamp bulb areas (unlit); lit #FF2A1C x 4"),
    "Emit_Car_Indicator":   dict(albedo="#B8742E", metallic=0.0, smooth=0.90,
                                 what="indicator bulb areas, amber (unlit); lit #FF8A1A x 5"),
    "Plate_Yellow":         dict(albedo="#D8B23C", metallic=0.0, smooth=0.60,
                                 what="rear number plate, retro-reflective yellow; invented registration in raised Plastic_Dark"),
    "Mirror_Glass":         dict(albedo="#C9CDD0", metallic=1.0, smooth=0.95, what="door mirror glass"),
    "Paint_Wheel_Silver":   dict(albedo="#B9BCBF", metallic=0.6, smooth=0.70,
                                 what="silver-painted alloy wheels and the van's wheel covers (round 8)"),
    "Lens_Clear":           dict(albedo="#D9DEE0", metallic=0.0, smooth=0.95,
                                 what="clear headlamp lens over the chrome reflector; transparent in Unity (alpha about 0.15)"),
    "Lens_Red":             dict(albedo="#8E1E18", metallic=0.0, smooth=0.93,
                                 what="red tail lamp lens over its housing; transparent in Unity (alpha about 0.7)"),
}
STAND_IN = {"Boarding_Ply": dict(albedo="#A88762", metallic=0.0, smooth=0.25,
                                 what="stand-in for the kit slot: plywood load floor of the van")}
EMIT_ON = {"Emit_Car_Head": ("#F4F6FF", 6.0), "Emit_Car_Tail": ("#FF2A1C", 4.0), "Emit_Car_Indicator": ("#FF8A1A", 5.0)}
EXISTING = ["Plastic_Dark", "Plastic_White", "Fabric_Nylon", "Aluminium_Cast", "Stainless_Brushed",
            "Tool_Steel_Dark", "Steel_Painted"]
GRIME = "#6A645B"


def _attr_b(nt):
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "Wear"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(a.outputs["Color"], sep.inputs["Color"])
    return sep.outputs["Blue"]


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
    m.diffuse_color = MAT.hex_lin(spec["albedo"])
    if name in ("Glass_Car_Tint", "Lens_Clear", "Lens_Red"):
        glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
        glossy.inputs["Roughness"].default_value = 0.02
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tint = {"Glass_Car_Tint": "#7F888D", "Lens_Clear": "#F2F4F5", "Lens_Red": "#C8231A"}[name]
        tr.inputs["Color"].default_value = MAT.hex_lin(tint)
        fr = nt.nodes.new("ShaderNodeFresnel")
        fr.inputs["IOR"].default_value = 1.52
        mix = nt.nodes.new("ShaderNodeMixShader")
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        add.inputs[1].default_value = 0.03 if name != "Lens_Red" else 0.10
        nt.links.new(fr.outputs["Fac"], add.inputs[0])
        nt.links.new(add.outputs["Value"], mix.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(glossy.outputs["BSDF"], mix.inputs[2])
        if name == "Lens_Red":
            d = nt.nodes.new("ShaderNodeBsdfDiffuse")
            d.inputs["Color"].default_value = MAT.hex_lin("#4A0E0B")
            mx2 = nt.nodes.new("ShaderNodeMixShader")
            mx2.inputs["Fac"].default_value = 0.35
            nt.links.new(mix.outputs["Shader"], mx2.inputs[1])
            nt.links.new(d.outputs["BSDF"], mx2.inputs[2])
            nt.links.new(mx2.outputs["Shader"], out.inputs["Surface"])
        else:
            nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        return m
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    base = MAT.hex_lin(spec["albedo"])
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = 1.0 - spec["smooth"]
    if name.startswith("Paint_") or name == "Tyre_Rubber":
        b = _attr_b(nt)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = base
        mix.inputs["B"].default_value = MAT.hex_lin(GRIME if name != "Tyre_Rubber" else "#5B5650")
        k = nt.nodes.new("ShaderNodeMath")
        k.operation = "MULTIPLY"
        k.inputs[1].default_value = 0.85 if name != "Tyre_Rubber" else 0.6
        nt.links.new(b, k.inputs[0])
        nt.links.new(k.outputs["Value"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.inputs["To Min"].default_value = 1.0 - spec["smooth"]
        rm.inputs["To Max"].default_value = 0.6
        nt.links.new(b, rm.inputs["Value"])
        nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
        if name.startswith("Paint_"):
            bsdf.inputs["Coat Weight"].default_value = 1.0
            bsdf.inputs["Coat Roughness"].default_value = 0.03
            inv = nt.nodes.new("ShaderNodeMath")
            inv.operation = "SUBTRACT"
            inv.inputs[0].default_value = 1.0
            nt.links.new(k.outputs["Value"], inv.inputs[1])
            nt.links.new(inv.outputs["Value"], bsdf.inputs["Coat Weight"])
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
    for need in EXISTING:
        if need not in mats:
            mats[need] = MAT.build(need, MAT.CLASSES[need])
    return mats

# ---------------------------------------------------------------- parts to objects


def finish_part(rig, p, coll, mats):
    import geom as G
    mesh = rig.meshes.get(p.short) or G.Mesh()
    inv = p.root_matrix.inverted()
    bm = bmesh.new()
    vs = [bm.verts.new(inv @ v) for v in mesh.v]
    slots = []
    for f, s in zip(mesh.f, mesh.s):
        if len(set(f)) < 3:
            continue
        try:
            face = bm.faces.new([vs[i] for i in f])
        except ValueError:
            continue
        if s not in slots:
            slots.append(s)
        face.material_index = slots.index(s)
    bmesh.ops.dissolve_degenerate(bm, edges=list(bm.edges), dist=1e-6)
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.normal_update()
    sharp = math.radians(36.0)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < sharp
    for f in bm.faces:
        f.smooth = True
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for loop in f.loops:
            c = loop.vert.co
            if ax == 0:
                u_, v_ = c.y * (1 if n.x > 0 else -1), c.z
            elif ax == 1:
                u_, v_ = c.x * (-1 if n.y > 0 else 1), c.z
            else:
                u_, v_ = c.x, c.y * (1 if n.z > 0 else -1)
            loop[uv].uv = (u_, v_)
    p.open_edges = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    me = bpy.data.meshes.new(p.name)
    bm.to_mesh(me)
    bm.free()
    for s in slots:
        me.materials.append(mats.get(s) or bpy.data.materials.get(s) or bpy.data.materials.new(s))
    ob = bpy.data.objects.new(p.name, me)
    coll.objects.link(ob)
    p.obj = ob
    mn, mx = rig.cores.get(p.short, (Vector((1e9,) * 3), Vector((-1e9,) * 3)))
    if mn.x <= mx.x:
        pts = [inv @ Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y) for z in (mn.z, mx.z)]
        p.core_min = Vector((min(q.x for q in pts), min(q.y for q in pts), min(q.z for q in pts)))
        p.core_max = Vector((max(q.x for q in pts), max(q.y for q in pts), max(q.z for q in pts)))
    return ob


def realize(rig, coll, mats):
    root = bpy.data.objects.new(rig.name, None)
    root.empty_display_size = 0.05
    coll.objects.link(root)
    for p in rig.parts:
        finish_part(rig, p, coll, mats)
    for p in rig.parts:
        RG.apply_wear(rig, p)
    for p in rig.parts:
        o = p.obj
        o.parent = p.parent_part.obj if p.parent_part is not None else root
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Translation(p.loc) @ p.rot3.to_4x4()
        o.hide_render = p.hidden
        p.rest = o.matrix_basis.copy()
    rig.root = root
    return root

# ---------------------------------------------------------------- export, metrics, placement


def r4(v):
    return [round(float(x), 4) for x in v]


def ub(p):
    return r4(U(tuple(p)))


def block():
    with open(BLOCK, encoding="utf-8") as fh:
        return json.load(fh)


def vehicle_entry(blk, vid):
    return next(v for v in blk["vehicles"] if v["id"] == vid)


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
                             "pivot_unity": ub(p.root_matrix.translation), "open_edges": p.open_edges,
                             "parent": p.parent_part.obj.name if p.parent_part else r.name, "note": p.role}
    cores = [RG.core_box(p) for p in r.parts]
    cores = [c for c in cores if c]
    cmn = Vector((min(c[0].x for c in cores), min(c[0].y for c in cores), min(c[0].z for c in cores)))
    cmx = Vector((max(c[1].x for c in cores), max(c[1].y for c in cores), max(c[1].z for c in cores)))
    mn, mx = RG.bounds(RG.meshes(r, visible_only=False))
    fmn, fmx = Vector(r.footprint[0]), Vector(r.footprint[1])
    dev = max(max(abs(a - b) for a, b in zip(cmn, fmn)), max(abs(a - b) for a, b in zip(cmx, fmx)))
    beyond = max(max(fmn[i] - mn[i], mx[i] - fmx[i], 0.0) for i in range(3))
    return {
        "id": r.spec["id"], "role": r.role, "triangles": total, "target": [25000, 45000],
        "within_target": 25000 <= total <= 45000, "parts": parts,
        "size_unity": r4(U(tuple(cmx - cmn))), "bounds_with_hardware_unity": {"min": ub(mn), "max": ub(mx)},
        "footprint": {"builder": r.builder, "unity_size": r4(U(tuple(fmx - fmn))),
                      "core_max_deviation_mm": round(dev * 1000, 2), "beyond_footprint_mm": round(beyond * 1000, 1),
                      "match": dev <= 0.01,
                      "beyond_note": "door mirrors, handles, plates and the van's step project as the real fittings do"},
        "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"), "roundtrip": trip,
        "lods": [{"lod": d_["lod"], "fbx": os.path.relpath(d_["fbx"], REPO).replace("\\", "/"),
                  "triangles": d_["triangles"]} for d_ in lods],
        "moving_parts": [moving_unity(m) for m in r.moving],
        "emitters": {p.obj.name: p.emitter for p in r.parts if p.emitter},
        "hull_stations": len(r.hull.st), "greenhouse_stations": len(r.house.st),
    }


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

# ---------------------------------------------------------------- review renders


CROPS = {"V01": (1780, 740, 600, 330), "V02": (1350, 1120, 440, 230), "V03": (1950, 1030, 360, 200),
         "V04": (100, 820, 360, 220)}
VIEWS = ("front34", "rear34", "side", "wheel", "head", "tail", "night", "zebra", "front", "r6cam")
TILE = (520, 292)


def _coll(scene, name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
    return c


def world_sky(scene, kind):
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    if kind == "zebra":
        mth = nt.nodes.new("ShaderNodeMath")
        mth.operation = "SINE"
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = 28.0
        nt.links.new(sep.outputs["Z"], mul.inputs[0])
        nt.links.new(mul.outputs["Value"], mth.inputs[0])
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = 0.0
        nt.links.new(mth.outputs["Value"], gt.inputs[0])
        nt.links.new(gt.outputs["Value"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.2
        return
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    els = ramp.color_ramp.elements
    if kind == "day":
        els[0].position, els[0].color = 0.47, MAT.hex_lin("#3E3D3B")
        els[1].position, els[1].color = 0.53, MAT.hex_lin("#B6B9BC")
        e = els.new(0.9)
        e.color = MAT.hex_lin("#9DA2A8")
        bg.inputs["Strength"].default_value = 2.6
    else:
        els[0].position, els[0].color = 0.47, MAT.hex_lin("#020203")
        els[1].position, els[1].color = 0.53, MAT.hex_lin("#0B1020")
        bg.inputs["Strength"].default_value = 0.25
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])


def ground(scene, coll):
    me = bpy.data.meshes.new("review_ground")
    s = 40.0
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("review_ground", me)
    coll.objects.link(ob)
    m = bpy.data.materials.new("review_wet_asphalt")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = MAT.hex_lin("#3B3A38")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.6
    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.inputs["From Min"].default_value = 0.45
    rm.inputs["From Max"].default_value = 0.62
    rm.inputs["To Min"].default_value = 0.42
    rm.inputs["To Max"].default_value = 0.06
    nt.links.new(noise.outputs["Fac"], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], b.inputs["Roughness"])
    me.materials.append(m)
    return ob


def clay():
    m = bpy.data.materials.get("review_clay") or bpy.data.materials.new("review_clay")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = MAT.hex_lin("#101010")
    b.inputs["Roughness"].default_value = 0.02
    return m


def review(scene, rigs, mats, out, log, only_views=None):
    import numpy as np
    R.setup_cycles(scene, samples=40, res=(1280, 720))
    scene.cycles.adaptive_threshold = 0.04
    scene.view_settings.view_transform = "AgX"
    lc = _coll(scene, "ReviewLights")
    gc = _coll(scene, "ReviewGround")
    ground(scene, gc)
    studio = None
    if not only_views or "r6cam" in only_views:
        from drylib import review as RV
        studio = RV.studio(scene, mats)
        studio[0].hide_render = True
    views = {}
    ref = None
    for r in rigs:
        sp = r.spec
        L, W = sp["L"], sp["W"]
        for o in RG.meshes(rigs[0]) and []:
            pass
        for q in rigs:
            for o in RG.descendants(q.root):
                if o.type == "MESH":
                    o.hide_render = q is not r
        RG.reset(r)
        r.root.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        fa = sp["axles"][1] - L / 2
        tiles = {}
        for v in VIEWS:
            if only_views and v not in only_views:
                continue
            for o in list(lc.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            kind = "night" if v == "night" else ("zebra" if v == "zebra" else "day")
            world_sky(scene, kind)
            scene.view_layers[0].material_override = clay() if v == "zebra" else None
            gc.hide_render = v in ("zebra", "r6cam")
            if studio is not None:
                studio[0].hide_render = v != "r6cam"
            lamps(r, mats, False)
            scene.view_settings.exposure = 0.0
            if kind == "day":
                R.light(scene, lc, "soft_sun", "SUN", (0, 0, 30), target=(-8, -14, 0), power=2.2, colour="#EDEFF2",
                        angle=35)
            if kind == "night":
                R.light(scene, lc, "street_lamp", "POINT", (W / 2 + 2.6, 1.2, 4.6), power=1400, colour="#FFB866",
                        radius=0.12)
                R.light(scene, lc, "spill", "AREA", (-6, -6, 6), target=(0, 0, 0), power=60, colour="#7F90B8",
                        size=6)
                scene.view_settings.exposure = 0.4
            cam_fov = 50.0
            if v in ("front34", "night", "zebra"):
                d = Vector((1.0, 1.15, 0)).normalized()
                loc = Vector((W / 2, L / 2, 0)) + d * 2.5
                loc.z = 1.65
                R.camera(scene, "Cam", loc, Vector((0, L * 0.08, 0.62)), fov=cam_fov)
            elif v == "rear34":
                d = Vector((-1.0, -1.15, 0)).normalized()
                loc = Vector((-W / 2, -L / 2, 0)) + d * 2.5
                loc.z = 1.65
                R.camera(scene, "Cam", loc, Vector((0, -L * 0.08, 0.66)), fov=cam_fov)
            elif v == "r6cam":
                # the round 1 to 6 studio camera (yaw -35, elevation 16, fitted to the bounds) and cove lights
                from drylib import review as RV
                world_sky(scene, "day")
                for o in list(lc.objects):
                    bpy.data.objects.remove(o, do_unlink=True)
                R.world(scene, "#9A9A9A", 0.35)
                mn, mx = RG.bounds(RG.meshes(r))
                centre = (mn + mx) / 2
                radius = (mx - mn).length / 2
                d = RV._yaw(Vector((0, 1, 0)), -35)
                e = math.radians(16)
                dist = R.fit_distance(radius, R.STUDIO_FOV, 1280 / 720) * 0.92
                loc = centre + Vector((d.x * math.cos(e) * dist, d.y * math.cos(e) * dist, math.sin(e) * dist))
                R.camera(scene, "Cam", loc, centre, fov=R.STUDIO_FOV)
                RV._place_studio(studio[1], studio[2], centre, d, radius)
                scene.view_settings.view_transform = "ACES 1.3"
            elif v == "front":
                R.camera(scene, "Cam", Vector((0, L / 2 + 3.2, 1.25)), Vector((0, 0, 0.75)), fov=34.0)
            elif v == "side":
                R.camera(scene, "Cam", Vector((9.0, 0, 0.8 + (sp["H"] - 1.4) / 2)),
                         Vector((0, 0, 0.8 + (sp["H"] - 1.4) / 2)), ortho=L * 1.12 * 720 / 1280)
            elif v == "wheel":
                w = sp["wheel"]
                R.camera(scene, "Cam", Vector((w["x"] + 0.95, fa + 0.55, 0.62)), Vector((w["x"], fa, w["R"])),
                         fov=34.0)
            elif v == "head":
                R.camera(scene, "Cam", Vector((W / 2 * 0.6 + 0.7, L / 2 + 1.0, 1.15)),
                         Vector((W / 2 * 0.62, L / 2 - 0.12, 0.70)), fov=36.0)
            elif v == "tail":
                R.camera(scene, "Cam", Vector((W / 2 * 0.6 + 0.65, -L / 2 - 1.0, 1.35)),
                         Vector((W / 2 * 0.68, -L / 2 + 0.05, 0.95 if sp["H"] < 2 else 1.1)), fov=36.0)
            path = os.path.join(out, f"{r.name}_{v}.png")
            views[f"{r.name}_{v}"] = R.render(scene, path, log)
            scene.view_settings.view_transform = "AgX"
            tiles[v] = path
        scene.view_layers[0].material_override = None
        gc.hide_render = False
        if only_views:
            continue
        if ref is None:
            ref = _pixels(CONCEPT)
        x, y, w_, h_ = CROPS[sp["id"]]
        H = ref.shape[0]
        crop = ref[H - (y + h_):H - y, x:x + w_]
        grid = [[crop, tiles["front34"], tiles["rear34"]], [tiles["side"], tiles["wheel"], tiles["head"]],
                [tiles["tail"], tiles["night"], tiles["zebra"]]]
        sheet(grid, os.path.join(out, f"sheet_{r.name}.jpg"))
    for q in rigs:
        for o in RG.descendants(q.root):
            if o.type == "MESH":
                o.hide_render = False
    return views


def lamps(r, mats, lit):
    for p in r.parts:
        if p.emitter:
            slot = p.emitter["slot"]
            ms = p.obj.data.materials
            for i in range(len(ms)):
                ms[i] = mats[slot + "__on"] if lit else mats[slot]


def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def _fit(a, tw, th):
    import numpy as np
    h, w = a.shape[:2]
    k = min(tw / w, th / h)
    nw, nh = max(1, int(w * k)), max(1, int(h * k))
    yi = (np.arange(nh) / k).astype(int).clip(0, h - 1)
    xi = (np.arange(nw) / k).astype(int).clip(0, w - 1)
    small = a[yi][:, xi]
    t = np.full((th, tw, 4), 0.12, dtype=np.float32)
    t[..., 3] = 1
    oy, ox = (th - nh) // 2, (tw - nw) // 2
    t[oy:oy + nh, ox:ox + nw] = small
    return t


def sheet(grid, path):
    import numpy as np
    tw, th = TILE
    rows = []
    for row in grid:
        cells = []
        for c in row:
            a = c if not isinstance(c, str) else _pixels(c)
            cells.append(_fit(a, tw, th))
            cells.append(np.ones((th, 4, 4), dtype=np.float32))
        rows.append(np.concatenate(cells[:-1], axis=1))
    rows = list(reversed(rows))
    img = np.concatenate(rows, axis=0)
    out = bpy.data.images.new("sheet", img.shape[1], img.shape[0], alpha=False)
    out.pixels.foreach_set(img.astype(np.float32).ravel())
    out.filepath_raw = path
    out.file_format = "JPEG"
    out.save()
    bpy.data.images.remove(out)

# ---------------------------------------------------------------- main


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 7
    no_render = "--no-render" in argv
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    only_views = set(argv[argv.index("--views") + 1].split(",")) if "--views" in argv else None
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    import specs as SP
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
    rigs = []
    for s in specs:
        t = time.time()
        r = SP.make(s)
        realize(r, coll, mats)
        rigs.append(r)
        log(f"{r.name}: made in {time.time() - t:.1f} s {r.stats}")
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    os.makedirs(export_dir, exist_ok=True)
    metrics = {}
    for r in rigs:
        RG.reset(r)
        r.root.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        fbx = RG.export_nested(r, export_dir)
        trip = RG.roundtrip(r, fbx, log)
        lods = RG.export_lods_nested(r, export_dir, keep_normals=True)
        metrics[r.name] = rig_metrics(r, fbx, trip, lods)
        e = metrics[r.name]
        log(f"{r.name}: {e['triangles']} tris, size {e['size_unity']}, footprint dev "
            f"{e['footprint']['core_max_deviation_mm']} mm, beyond {e['footprint']['beyond_footprint_mm']} mm, "
            f"lods {[x['triangles'] for x in e['lods']]}, trip {trip['ok']}, parts "
            f"{ {k.split('_')[-1]: (v['triangles'], v['open_edges']) for k, v in e['parts'].items()} }")
    if only is None:
        with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(placement(rigs, blk), fh, indent=2)
            fh.write("\n")
    slots = {k: dict(v, kind="new") for k, v in NEW_CLASSES.items()}
    slots.update({k: dict(v, kind="stand-in for the kit slot") for k, v in STAND_IN.items()})
    extra = {"batch": BATCH, "round": round_no, "slots": slots, "slots_existing": EXISTING,
             "emit_on": {k: {"lit": v[0], "strength": v[1]} for k, v in EMIT_ON.items()}}
    views = {}
    if not no_render:
        views = review(scene, rigs, mats, out, log, only_views)
    extra["views"] = views
    extra["models"] = metrics
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(extra, fh, indent=2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"))
    log("done")


if __name__ == "__main__":
    main()
