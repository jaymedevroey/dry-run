"""Batch 05, safe and loot (L1): the strong room safe and the eight pieces of the L1 take as the game
counts and carries them (JewellerBuilder.BuildHeist, SecurityPass display watch; GDD 13.13 #17: each an eighth of a bag).

    blender.exe --background --factory-startup --python Art/Blender/Batch05_SafeLoot/build.py -- --round 1
    options: --no-render (geometry, FBX, metrics, FBX round trip), --only <model,...> (that model's studio views),
             --sets-only, --studio-only, --sheet-only, --out <folder>
    detached (a remote shell call must return in about 2 minutes): powershell -File Art\\Blender\\Batch05_SafeLoot\\run.ps1

Real references (sources in each model's `reference` in metrics.json; 3 % rule on every sourced figure):
    safe          1600 x 750 x 630 mm outside, 1430 x 580 x 380 inside, handle 65 mm off the door, 180 degree door,
                  2 floor anchors, 1120 kg (MUELLER EN III-160, EN 1143-1 Grade III); door 120 mm (Guembel GEW 3)
    gold bars     cast 999.9: 100 g 26 x 44 mm, 250 g 33 x 60, 500 g 40 x 85 (Valcambi cast bar sizes); thickness
                  from the mass at 19.32 g/cm3
    the rest      the builder's boxes (the game's sizes) and stated estimates
No maker marks or logos are modelled; makers are named here only as dimension sources. Currency is generic.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import common5 as K                       # noqa: E402
from common5 import REPO, X, geo, S       # noqa: E402
from drylib import level_l1 as L1         # noqa: E402
from drylib import materials as MAT       # noqa: E402
from drylib import render as R            # noqa: E402
from drylib import review as RV           # noqa: E402
import safe as SAFE                       # noqa: E402

try:
    import loot as LOOT                   # noqa: E402
except ImportError:
    LOOT = None

C = K.C
BATCH = "Batch05_SafeLoot"
EXPOSURE = {"day": 1.42, "night": 3.42}  # the pipeline's fixed exposure (batch 01 round 2), as batches 02 and 08
TORCH_SCALE = 0.4                        # round 1 look: the first key burnt the torch pool out at +3.42 stops
# round 3 (review ruling on round 2's review_fill_factor): --one-light renders every set view under one light setup,
# no per-view fill scaling; --torch <W> gives every night view the same player torch
ONE_LIGHT = {"on": False, "torch_w": None}
DETAIL_FOV = 28.0
U = geo.blender_to_unity
B = L1.B


def r4(v):
    return [round(float(x), 4) for x in v]


def unity_matrix(pos, yaw):
    """Blender world matrix of a model placed at Unity position pos with Unity yaw (degrees, clockwise from above)."""
    return Matrix.Translation(Vector(B(*pos))) @ Matrix.Rotation(math.radians(-yaw), 4, "Z")


# ---------------------------------------------------------------- the models and where the level puts them

def registry():
    """Every model: its Tool, its states, close details, level placements and the builder box it stands in."""
    out = []
    t = SAFE.safe()
    out.append(dict(
        tool=t, pose=SAFE.pose, states=["closed", "open", "open_thrown", "drilled", "drilled_open"],
        rest="closed",
        details=[
            ("dial", "closed", ("empty", "Dial_Point"), (-0.30, -1.0, 0.22), 0.30),
            ("handle", "closed", ("empty", "Handle_Point"), (0.35, -1.0, 0.25), 0.30),
            ("bolts", "open_thrown", ("tool", (SAFE.DR_X + 0.015, SAFE.BOLT_Y, 1.320)), (0.10, -1.0, 0.28), 0.36),
            ("bolt_edge", "open_thrown", ("tool", (SAFE.DR_X, SAFE.BOLT_Y, 0.83)), (0.12, -1.0, 0.12), 1.75),
            ("drilled", "drilled", ("tool", tuple(SAFE.HOLE)), (0.25, -1.0, 0.20), 0.30),
            ("interior", "open", ("tool", (0.0, 0.0, 0.85)), (0.25, -1.0, 0.18), 1.35),
            ("dust", "closed", ("tool", (0.10, 0.12, 1.600)), (0.35, -0.55, 0.45), 0.55),
            ("base", "closed", ("tool", (0.30, -0.315, 0.05)), (0.45, -1.0, 0.25), 0.40),
        ],
        place=[("Safe", (9.315, 0.0, 13.175), 90.0, "Ground/Props/Safe")],
        builder=dict(name="Ground/Props/Safe", min=(9.0, 0.0, 12.8), max=(9.8, 1.6, 13.8)),
        model_box=dict(min=(9.0, 0.0, 12.8), max=(9.63, 1.6, 13.55)),
    ))
    if LOOT is not None:
        out += LOOT.registry()
    return out


def pose(entry, state):
    t = entry["tool"]
    if entry.get("pose"):
        entry["pose"](t, state)
    else:
        C.reset(t)
    bpy.context.view_layer.update()


def place(t, mw):
    t.root.matrix_world = mw
    bpy.context.view_layer.update()


def show(entries, visible):
    for e in entries:
        t = e["tool"]
        on = e in visible
        for p in t.parts:
            if not on:
                p.obj.hide_render = True
        if on:
            # the pose decides which state parts are shown; hidden parts stay hidden
            pass
    bpy.context.view_layer.update()


def world_point(t, kind, value):
    bpy.context.view_layer.update()
    if kind == "empty":
        e = next(e for e in t.empties if e["name"] == value)
        return e["obj"].matrix_world.translation.copy()
    # a point in tool coordinates, carried by the part that owns it at rest (the door for door points)
    door = next((p for p in t.parts if p.short == "Door"), None)
    if door is not None and value[1] < -0.19:
        rest_inv = door.root_matrix.inverted()
        return door.obj.matrix_world @ (rest_inv @ Vector(value))
    return t.root.matrix_world @ Vector(value)


def studio_place(t):
    place(t, Matrix.Identity(4))
    mn, mx = C.bounds(C.meshes(t))
    place(t, Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))
    return C.bounds(C.meshes(t))


# ---------------------------------------------------------------- review materials (clay, wireframe, scale bar)

def review_overrides(materials):
    """Round 2 review shaders for this batch's renders only (the slots and their Unity materials are unchanged):
    Wood_Veneer as straight fine grain at the dark end of ART_BIBLE 3.2 (the drylib wave read as orange cloud stripes);
    Fabric_Velvet with a pile no higher than 0.1 mm at 0.4 mm and a grazing sheen (the generic fabric bump read as
    stucco)."""
    m = materials["Wood_Veneer"]
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    for n in list(nt.nodes):
        if n.type not in ("BSDF_PRINCIPLED", "OUTPUT_MATERIAL", "ATTRIBUTE", "SEPARATE_COLOR", "TEX_COORD"):
            if n.type in ("TEX_WAVE", "VALTORGB", "MAPPING", "UVMAP"):
                nt.nodes.remove(n)
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = "UVMap"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uvn.outputs["UV"], sep.inputs["Vector"])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(MAT._math(nt, "MULTIPLY", sep.outputs["X"], 6.0), comb.inputs["X"])
    nt.links.new(MAT._math(nt, "MULTIPLY", sep.outputs["Y"], 900.0), comb.inputs["Y"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.0
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(comb.outputs["Vector"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = MAT.hex_lin("#4F3624")
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[1].color = MAT.hex_lin("#6B4A32")
    ramp.color_ramp.elements[1].position = 0.62
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    m = materials["Fabric_Velvet"]
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    for n in list(nt.nodes):
        if n.type in ("TEX_NOISE", "BUMP", "MAPPING", "TEX_COORD"):
            nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2500.0
    nz.inputs["Detail"].default_value = 1.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.0001
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Sheen Weight"].default_value = 1.0
    bsdf.inputs["Sheen Roughness"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.95
    return materials


def review_materials():
    clay = bpy.data.materials.new("REVIEW_Clay")
    clay.use_nodes = True
    b = clay.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = MAT.hex_lin("#A3A19C")
    b.inputs["Roughness"].default_value = 0.62
    wire = bpy.data.materials.new("REVIEW_Wire")
    wire.use_nodes = True
    nt = wire.node_tree
    bw = nt.nodes["Principled BSDF"]
    bw.inputs["Base Color"].default_value = MAT.hex_lin("#B9B7B2")
    bw.inputs["Roughness"].default_value = 0.7
    wf = nt.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 1.1
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.inputs[1].default_value = MAT.hex_lin("#B9B7B2")
    mix.inputs[2].default_value = MAT.hex_lin("#1E2A3A")
    nt.links.new(wf.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], bw.inputs["Base Color"])
    return clay, wire


def scale_bar(coll, materials, length, step, at, label):
    """Alternating dark and white blocks along +x from `at` (standing in the x-z plane, facing -y), with a label."""
    m = geo.Model("REVIEW_ScaleBar_" + label.replace(" ", ""), kind="architecture")
    n = int(round(length / step))
    h = max(step * 0.18, 0.0015)
    for i in range(n):
        x0 = at[0] + i * step
        m.box((x0, at[1], at[2]), (x0 + step, at[1] + h, at[2] + h), "SET_Label" if i % 2 == 0 else "Plastic_White")
    X.finish(m, coll, materials)
    txt = RV._label(coll, m.name + "_txt", label, (at[0] + length / 2, at[1], at[2] + h * 1.6 + h * 2.2), h * 2.2,
                    materials["SET_Label"])
    txt.rotation_euler = (math.radians(90), 0, 0)
    txt.data.align_y = "BOTTOM"
    return [m.obj, txt]


# ---------------------------------------------------------------- studio views

def _cam_studio(scene, cove, lights, centre, d, radius, fov=R.STUDIO_FOV, el=22.0):
    aspect = scene.render.resolution_x / scene.render.resolution_y
    e = math.radians(el)
    dist = R.fit_distance(radius, fov, aspect)
    loc = centre + Vector((d.x * math.cos(e) * dist, d.y * math.cos(e) * dist, math.sin(e) * dist))
    cam = R.camera(scene, "Cam", loc, centre, fov=fov)
    cam.data.clip_start = 0.005
    RV._place_studio(cove, lights, centre, d, radius)
    return cam


def three_quarter(scene, entry, out, log, cove, lights, tag, az=35.0, el=22.0, override=None):
    t = entry["tool"]
    mn, mx = C.bounds(C.meshes(t))
    centre = (mn + mx) / 2
    radius = max((mx - mn).length / 2, 0.03) * 0.92
    d = RV._yaw(Vector(t.front), az)
    cam = _cam_studio(scene, cove, lights, centre, d, radius, el=el)
    path = os.path.join(out, f"{t.name}{tag}_34.png")
    vl = scene.view_layers[0]
    vl.material_override = override
    st = R.render(scene, path, log)
    vl.material_override = None
    return {"file": os.path.basename(path), "framing": R.framing(scene, cam, C.meshes(t)), "stats": st}


def elevation(scene, entry, out, log, cove, lights, materials, coll):
    """Orthographic front elevation with a scale bar standing at the model's front foot."""
    t = entry["tool"]
    mn, mx = C.bounds(C.meshes(t))
    w, h = mx.x - mn.x, mx.z - mn.z
    big = max(w, h)
    if big > 0.6:
        length, step, label = 1.0, 0.1, "1 m (0.1 m steps)"
    elif big > 0.12:
        length, step, label = 0.1, 0.01, "100 mm (10 mm steps)"
    else:
        length, step, label = 0.05, 0.005, "50 mm (5 mm steps)"
    gap = big * 0.12
    bar = scale_bar(coll, materials, length, step, (mx.x + gap, mn.y, mn.z), label)
    aspect = scene.render.resolution_x / scene.render.resolution_y
    span_x = (mx.x + gap + length) - mn.x
    centre = Vector(((mn.x + mx.x + gap + length) / 2, mn.y, (mn.z + mx.z) / 2))
    scale = max((mx.z - mn.z) * 1.18, span_x * 1.12 / aspect)
    cam = R.camera(scene, "Cam", centre - Vector((0, 20, 0)), centre, ortho=scale)
    RV._place_studio(cove, lights, Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2)), Vector((0, -1, 0)),
                     max((mx - mn).length / 2, 0.05))
    path = os.path.join(out, f"{t.name}_elev.png")
    st = R.render(scene, path, log)
    cam.data.type = "PERSP"
    for o in bar:
        bpy.data.objects.remove(o, do_unlink=True)
    return {"file": os.path.basename(path), "scale_bar": label, "ortho_scale_m": round(scale, 3), "stats": st}


def player_view(scene, entry, out, log, cove, lights, tag=""):
    """ART_PIPELINE 4: 2.5 m in front of the front face, eye 1.65 m, Unity's 75 degree vertical field of view."""
    t = entry["tool"]
    mn, mx = C.bounds(C.meshes(t))
    centre = (mn + mx) / 2
    f = Vector(t.front).normalized()
    reach = max(abs((mx - centre).dot(f)), abs((mn - centre).dot(f)))
    tz = min(max(centre.z, 0.5), 1.2)
    face = Vector((centre.x, centre.y, tz)) + f * reach
    loc = face + f * R.REACH
    loc.z = R.EYE
    cam = R.camera(scene, "Cam", loc, face, fov=R.PLAYER_FOV)
    RV._place_studio(cove, lights, centre, f, (mx - mn).length / 2)
    path = os.path.join(out, f"{t.name}{tag}_close.png")
    st = R.render(scene, path, log)
    return {"file": os.path.basename(path), "framing": R.framing(scene, cam, C.meshes(t)), "stats": st}


def detail(scene, entry, out, log, cove, lights, spec):
    name, state, (kind, value), dvec, dist = spec
    t = entry["tool"]
    pose(entry, state)
    studio_place(t)
    p = world_point(t, kind, value)
    d = Vector(dvec).normalized()
    loc = p + d * dist
    cam = R.camera(scene, "Cam", loc, p, fov=DETAIL_FOV)
    cam.data.clip_start = 0.004
    flat = Vector((d.x, d.y, 0))
    RV._place_studio(cove, lights, p, flat.normalized() if flat.length > 0.1 else Vector((0, -1, 0)), max(0.15, dist * 0.5))
    path = os.path.join(out, f"{t.name}_detail_{name}.png")
    st = R.render(scene, path, log)
    return {"file": os.path.basename(path), "state": state, "point": value if kind == "empty" else r4(value),
            "distance_m": dist, "fov_v_deg": DETAIL_FOV, "stats": st}


def studio_views(scene, entries, entry, out, log, cove, lights, materials, coll, clay, wire):
    t = entry["tool"]
    v = {}
    for e in entries:
        for p in e["tool"].parts:
            p.obj.hide_render = True
    pose(entry, entry["rest"])
    studio_place(t)
    v["elevation"] = elevation(scene, entry, out, log, cove, lights, materials, coll)
    for st in entry["states"]:
        pose(entry, st)
        studio_place(t)
        tag = "" if st == entry["rest"] else "_" + st
        v["three_quarter" + tag] = three_quarter(scene, entry, out, log, cove, lights, tag)
    pose(entry, entry["rest"])
    studio_place(t)
    v["clay"] = three_quarter(scene, entry, out, log, cove, lights, "_clay", override=clay)
    v["wire"] = three_quarter(scene, entry, out, log, cove, lights, "_wire", override=wire)
    for extra in entry.get("extra_states_clay", []):
        pose(entry, extra)
        studio_place(t)
        v["wire_" + extra] = three_quarter(scene, entry, out, log, cove, lights, "_" + extra + "_wire", override=wire)
    pose(entry, entry["rest"])
    studio_place(t)
    if max(C.bounds(C.meshes(t))[1] - C.bounds(C.meshes(t))[0]) > 0.25:
        v["player_2_5m"] = player_view(scene, entry, out, log, cove, lights)
    for spec in entry["details"]:
        v["detail_" + spec[0]] = detail(scene, entry, out, log, cove, lights, spec)
    pose(entry, entry["rest"])
    place(t, Matrix.Identity(4))
    for p in t.parts:
        p.obj.hide_render = True
    return v


# ---------------------------------------------------------------- contact sheet (one scale)

def contact_sheet(scene, entries, metrics, materials, out, log, cove, lights):
    coll = bpy.data.collections.new("Contact")
    scene.collection.children.link(coll)
    labels, used = [], []
    rows = [[e for e in entries if e["tool"].tag in ("Safe", "Stand")],
            [e for e in entries if e["tool"].tag not in ("Safe", "Stand")]]
    y = 0.0
    for row in rows:
        x = 0.0
        depth = 0.0
        for e in row:
            t = e["tool"]
            pose(e, e["rest"])
            studio_place(t)
            mn, mx = C.bounds(C.meshes(t))
            w = mx.x - mn.x
            place(t, Matrix.Translation((x + w / 2, -y - (mx.y - mn.y) / 2, 0)) @ t.root.matrix_world)
            size = metrics[t.name]["size_unity"]
            txt = f"{t.name}\n{size[0] * 1000:.0f} x {size[1] * 1000:.0f} x {size[2] * 1000:.0f} mm\n{metrics[t.name]['triangles']} tris"
            lsize = 0.045 if t.tag in ("Safe", "Stand") else 0.016
            labels.append(RV._label(coll, t.name + "_label", txt, (x + w / 2, -y - (mx.y - mn.y) - 0.03, 0.001), lsize,
                                    materials["SET_Label"]))
            used.append(e)
            x += max(w, 0.10) + (0.25 if t.tag in ("Safe", "Stand") else 0.10)
            depth = max(depth, mx.y - mn.y)
        if row is rows[0]:
            x_row1 = x
        y += depth + 0.30
    bar = scale_bar(coll, materials, 1.0, 0.1, (x_row1 + 0.1, -0.1, 0.0), "1 m (0.1 m steps)")
    bpy.context.view_layer.update()
    objs = [o for e in used for o in C.meshes(e["tool"])] + labels + bar
    mn, mx, pts = R.world_bounds(objs)
    centre = (mn + mx) / 2
    el = math.radians(30)
    fwd = Vector((0, math.cos(el), -math.sin(el)))
    up = Vector((0, math.sin(el), math.cos(el)))
    right = Vector((1, 0, 0))
    us = [(p - centre).dot(up) for p in pts]
    rs = [(p - centre).dot(right) for p in pts]
    aspect = scene.render.resolution_x / scene.render.resolution_y
    centre = centre + up * (max(us) + min(us)) / 2 + right * (max(rs) + min(rs)) / 2
    scale = max(max(us) - min(us), (max(rs) - min(rs)) / aspect) * 1.06
    cam = R.camera(scene, "Cam", centre - fwd * 15, centre, ortho=scale)
    cove.location = (centre.x, mx.y + 1.5, 0)
    cove.rotation_euler = (0, 0, 0)
    key, fill, rim = lights
    for obj, off, p in ((key, Vector((-3, -5, 5)), 1600), (fill, Vector((4, -5, 3)), 520), (rim, Vector((0, 5, 5)), 700)):
        obj.location = centre + off
        R.look_at(obj, centre)
        obj.data.energy = p
        obj.data.size = 5.0
    path = os.path.join(out, "contact_sheet.png")
    st = R.render(scene, path, log)
    cam.data.type = "PERSP"
    coll.hide_render = True
    for e in used:
        pose(e, e["rest"])
        place(e["tool"], Matrix.Identity(4))
        for p in e["tool"].parts:
            p.obj.hide_render = True
    return {"file": "contact_sheet.png", "stats": st, "ortho_scale_m": round(scale, 3),
            "note": "every model in its rest state at one scale (orthographic, 30 degrees down), labels in mm Unity x y z"}


# ---------------------------------------------------------------- metrics

def model_metrics(entry, fbx):
    t = entry["tool"]
    pose(entry, entry["rest"])
    place(t, Matrix.Identity(4))
    ms = C.meshes(t)
    mn, mx = C.bounds(ms)
    size = mx - mn
    parts = []
    for p in t.parts:
        o = p.obj
        pm = o.matrix_world
        e = {"name": o.name, "parent": p.parent_part.obj.name if p.parent_part else t.name, "role": p.role,
             "triangles": C.tris([o]), "slots": list(p.slots), "open_edges": p.open_edges,
             "faces_under_0_01_mm2": p.degenerate_faces, "zero_area_faces": sum(1 for f in o.data.polygons if f.area < 1e-12),
             "hidden_at_rest": p.hidden, "pivot_unity": r4(U(pm.translation))}
        if p.motion:
            mo = dict(p.motion)
            if "axis" in mo:
                if mo["kind"] == "rotate":
                    ax = (pm.to_3x3() @ Vector(mo["axis"])).normalized()
                else:
                    pr = p.parent_part.obj.matrix_world.to_3x3() if p.parent_part else Matrix.Identity(3)
                    ax = (pr @ Vector(mo["axis"])).normalized()
                mo["axis_unity"] = r4(U(ax))
                mo.pop("axis")
            mo["pivot_unity"] = r4(U(pm.translation))
            e["motion"] = mo
        parts.append(e)
    empties = [{"name": em["name"], "parent": em["parent"].obj.name if em["parent"] else t.name,
                "unity_local": r4(U(em["obj"].matrix_world.translation)), "note": em["note"],
                "axes_unity": {"x": r4(U(em["obj"].matrix_world.to_3x3() @ Vector((1, 0, 0)))),
                               "y": r4(U(em["obj"].matrix_world.to_3x3() @ Vector((0, 1, 0)))),
                               "z": r4(U(em["obj"].matrix_world.to_3x3() @ Vector((0, 0, 1))))}}
               for em in t.empties]
    tri_all = C.tris([p.obj for p in t.parts])
    per_state = {}
    for st in entry["states"]:
        pose(entry, st)
        per_state[st] = C.tris(C.meshes(t))
    pose(entry, entry["rest"])
    slots = []
    for p in t.parts:
        for s in p.slots:
            if s not in slots:
                slots.append(s)
    if t.tag == "Safe":
        # measured on the body shell (hinge leaves and knuckles stand off the front, as the handle does)
        vs = [v.co for v in t.get("Body").obj.data.vertices if v.co.y >= SAFE.YF - 1e-4]
        t.checks["outside"] = (round(max(v.z for v in vs) - min(v.z for v in vs), 4),
                               round(max(v.x for v in vs) - min(v.x for v in vs), 4),
                               round(max(v.y for v in vs) - min(v.y for v in vs), 4))
        hv = [(t.get("Handle").obj.matrix_world @ v.co).y for v in t.get("Handle").obj.data.vertices]
        t.checks["handle"] = round(SAFE.YF - min(hv), 4)
    if "box" in t.checks and t.checks["box"] is None and entry.get("place"):
        n_, pos_, yaw_, _ = entry["place"][0]
        place(t, unity_matrix(pos_, yaw_))
        pts = [U(o.matrix_world @ v.co) for o in C.meshes(t) for v in o.data.vertices]
        t.checks["box"] = tuple(round(max(p_[i] for p_ in pts) - min(p_[i] for p_ in pts), 4) for i in range(3))
        place(t, Matrix.Identity(4))
    refs = []
    for r in t.reference:
        e = dict(r)
        key = e.pop("key")
        m = t.checks.get(key)
        e["measured"] = r4(m) if isinstance(m, (list, tuple)) else (round(m, 4) if m is not None else None)
        if r.get("ref_m") is not None and m is not None:
            a = r["ref_m"] if isinstance(r["ref_m"], (list, tuple)) else [r["ref_m"]]
            b = m if isinstance(m, (list, tuple)) else [m]
            dev = [round(100 * (bb - aa) / aa, 2) for aa, bb in zip(a, b)]
            e["deviation_pct"] = dev
            if r.get("check") == "min":
                e["requirement_met"] = all(bb >= aa for aa, bb in zip(a, b))
            elif r.get("check") == "max":
                e["requirement_met"] = all(bb <= aa for aa, bb in zip(a, b))
            else:
                e["within_3pct"] = all(abs(d_) <= 3.0 for d_ in dev)
        refs.append(e)
    kind = "hero"
    budget = 8000
    out = {"role": t.role, "kind": kind, "triangles": tri_all, "triangles_note": "all parts, hidden state parts included",
           "triangles_visible_per_state": per_state, "budget": budget, "within_budget": tri_all <= budget,
           "size_unity": r4(U(size)), "bounds_unity": {"min": r4(U(mn)), "max": r4(U(mx))},
           "texel_density_px_per_m": 1024, "material_slots": slots,
           "unknown_slots": [s for s in slots if s not in MAT.CLASSES], "reference": refs, "parts": parts,
           "empties": empties, "states": entry["states"], "rest_state": entry["rest"],
           "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"),
           "open_edges": sum(p.open_edges for p in t.parts),
           "faces_under_0_01_mm2": sum(p.degenerate_faces for p in t.parts),
           "zero_area_faces": sum(1 for p in t.parts for f in p.obj.data.polygons if f.area < 1e-12),
           "notes": t.notes,
           "placements": [{"instance": n, "unity_position": list(pos), "unity_yaw": yaw, "builder": b_}
                          for n, pos, yaw, b_ in entry["place"]]}
    if entry.get("builder"):
        out["footprint"] = footprint(entry)
    if entry.get("extra_metrics"):
        out.update(entry["extra_metrics"](t))
    return out


def footprint(entry):
    """World bounds of the model's core as placed, against the builder box (Unity, metres)."""
    t = entry["tool"]
    n, pos, yaw, _ = entry["place"][0]
    pose(entry, entry["rest"])
    place(t, unity_matrix(pos, yaw))
    pts = []
    for o in C.meshes(t):
        mw = o.matrix_world
        pts += [U(mw @ v.co) for v in o.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    b = entry["builder"]
    dev_min = [round((a - c) * 1000, 1) for a, c in zip(mn, b["min"])]
    dev_max = [round((a - c) * 1000, 1) for a, c in zip(mx, b["max"])]
    place(t, Matrix.Identity(4))
    res = {"builder": b["name"], "builder_min": list(b["min"]), "builder_max": list(b["max"]),
           "model_min_unity": r4(mn), "model_max_unity": r4(mx),
           "deviation_min_mm": dev_min, "deviation_max_mm": dev_max,
           "match_1_5mm": all(abs(d) <= 1.5 for d in dev_min + dev_max)}
    if entry.get("model_box"):
        res["proposed_box"] = entry["model_box"]
    return res


def roundtrip(entry, fbx, log):
    """Import the FBX as Unity's axes would and compare empties, part pivots, rotations and the mesh bounds with the
    rest pose (Batch08 method, nested export)."""
    t = entry["tool"]
    pose(entry, entry["rest"])
    place(t, Matrix.Identity(4))
    want_e = {e["name"]: e["obj"].matrix_world.translation.copy() for e in t.empties}
    want_mn, want_mx = C.bounds(C.meshes(t, visible_only=False))
    want_p = {p.obj.name: p.obj.matrix_world.copy() for p in t.parts}
    want_par = {p.obj.name: (p.parent_part.obj.name if p.parent_part else t.name) for p in t.parts}
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=False)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    got_e = {o.name.split(".")[0]: o.matrix_world.translation.copy() for o in new if o.type == "EMPTY"}
    meshes = [o for o in new if o.type == "MESH"]
    gmn, gmx = C.bounds(meshes)
    dev_b = max(max(abs(a - b) for a, b in zip(gmn, want_mn)), max(abs(a - b) for a, b in zip(gmx, want_mx)))
    dev_e = max([(got_e[k] - v).length for k, v in want_e.items() if k in got_e] or [0.0])
    missing = [k for k in want_e if k not in got_e]
    got_p = {o.name.split(".")[0]: o for o in meshes}
    dev_p, dev_r, parents_ok = 0.0, 0.0, True
    for k, mw in want_p.items():
        o = got_p.get(k)
        if o is None:
            missing.append(k)
            continue
        dev_p = max(dev_p, (o.matrix_world.translation - mw.translation).length)
        q = o.matrix_world.to_3x3().normalized() @ mw.to_3x3().normalized().inverted()
        dev_r = max(dev_r, math.degrees(q.to_quaternion().angle))
        par = o.parent.name.split(".")[0] if o.parent else None
        if par != want_par[k]:
            parents_ok = False
    has_wear = all(len(o.data.color_attributes) > 0 for o in meshes)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    res = {"mode": "nested", "objects": len(new), "meshes": len(meshes),
           "mesh_bounds_max_dev_mm": round(dev_b * 1000, 3), "empties_max_dev_mm": round(dev_e * 1000, 3),
           "part_pivots_max_dev_mm": round(dev_p * 1000, 3), "part_rotation_max_dev_deg": round(dev_r, 3),
           "hierarchy_kept": parents_ok, "wear_vertex_colours": has_wear, "missing": missing,
           "ok": dev_b < 0.0005 and dev_e < 0.0005 and dev_p < 0.0005 and dev_r < 0.05 and not missing and parents_ok}
    log(f"  fbx round trip {t.name}: {res}")
    return res


def material_table():
    rows = {}
    for name, spec in MAT.LOOT_CLASSES.items():
        luma = MAT.albedo_luma(spec["albedo"])
        rows[name] = {"albedo": spec["albedo"], "metallic": spec["metallic"], "smoothness": spec["smooth"],
                      "luma_srgb": luma, "albedo_rule_40_235": True if spec["metallic"] >= 1.0 else 40 <= luma <= 235,
                      "unity": spec["unity"]}
    return rows


# ---------------------------------------------------------------- safe checks: door swing, drill fit

def safe_checks(entry):
    """Door swing against the body (sampled), the strong room's north wall and the tray stand; the drill base's
    195 x 70 mm on the door against the dial ring and the handle."""
    t = entry["tool"]
    SAFE.pose(t, "closed")
    n, pos, yaw, _ = entry["place"][0]
    place(t, unity_matrix(pos, yaw))
    door = t.get("Door").obj
    door_parts = [o for o in C.descendants(door) if o.type == "MESH" and not o.hide_render]
    rest = door.matrix_basis.copy()
    hinge_w = door.matrix_world.translation.copy()

    def door_pts():
        pts = []
        for o in door_parts:
            mw = o.matrix_world
            pts += [mw @ v.co for v in list(o.data.vertices)[::3]]
        return pts

    wall_north = 13.9          # strong room north wall face (room z1 14.0, wall 0.2 thick)
    first_wall, leaf = None, None
    for ang in range(0, 181, 1):
        door.matrix_basis = rest @ Matrix.Rotation(math.radians(-ang), 4, "Z")
        bpy.context.view_layer.update()
        pts = [U(p) for p in door_pts()]
        if first_wall is None and max(p[2] for p in pts) > wall_north:
            first_wall = ang
        if ang == int(SAFE.DOOR_SWING_MAX):
            leaf = ([round(min(p[i] for p in pts), 3) for i in range(3)], [round(max(p[i] for p in pts), 3) for i in range(3)])
    door.matrix_basis = rest
    bpy.context.view_layer.update()
    # drill base footprint on the door (model frame): x hole.x +- 35 mm, z hole.z - 137.5 +- 97.5 mm
    hx, hz = SAFE.HOLE.x, SAFE.HOLE.z
    base = (hx - 0.035, hx + 0.035, hz - SAFE.MOUNT_DROP - 0.0975, hz - SAFE.MOUNT_DROP + 0.0975)
    dial_clear = min(abs(base[0] - (SAFE.DIAL.x + 0.050)), 9.9) if base[2] < SAFE.DIAL.z + 0.05 and base[3] > SAFE.DIAL.z - 0.05 else None
    rose = (SAFE.HANDLE.x - 0.035, SAFE.HANDLE.z)
    handle_clear = rose[0] - base[1]
    place(t, Matrix.Identity(4))
    return {
        "door_swing": {"hinge_axis_unity": r4(U(hinge_w)), "axis": "vertical", "travel_deg": [0, 180],
                       "first_contact_north_wall_deg": first_wall, "open_leaf_bounds_unity_at_open_state": leaf,
                       "open_state_deg": SAFE.DOOR_SWING_MAX,
                       "note": "sampled every degree on every third vertex of the door and its parts; the real door "
                               "opens 180 degrees, the room stops it at the north wall"},
        "drill_fit": {"drill_point_model": r4(SAFE.HOLE), "dial_centre_model": r4(SAFE.DIAL),
                      "drill_point_from_dial_mm": round((SAFE.HOLE - SAFE.DIAL).length * 1000, 1),
                      "base_on_door_x_z_model": [round(b, 4) for b in base],
                      "clear_of_dial_ring_mm": round((base[0] - (SAFE.DIAL.x + 0.050)) * 1000, 1),
                      "clear_of_handle_rose_mm": round(handle_clear * 1000, 1),
                      "door_plate_edges_model": [-SAFE.DF_X, SAFE.DF_X, SAFE.DF_Z0, SAFE.DF_Z1],
                      "fits": base[0] > SAFE.DIAL.x + 0.050 and base[1] < rose[0] and base[2] > SAFE.DF_Z0
                              and base[3] < SAFE.DF_Z1 and base[1] < SAFE.DF_X}}


# ---------------------------------------------------------------- the L1 set

def set_shell(coll, materials):
    """The whole building (drylib.level_l1), its grey prop blocks without the boxes this batch and the shelves
    replace, and open shelf units for the stock and strong room shelves (JewellerBuilder.Shelf: back, ends and boards
    0.04 m, boards topped at 0.45, 0.9, 1.35, 1.8 m)."""
    objs, boxes = L1.build_building(coll, materials, [])
    blocks = next(o for o in objs if o.name.startswith("SET_PropBlocks"))
    objs = [o for o in objs if o is not blocks]
    bpy.data.objects.remove(blocks, do_unlink=True)
    p = geo.Model("SET_PropBlocks5", kind="architecture")
    skip = {"Safe", "Safe Tray Stand", "Stock Shelves", "Strong Room Shelves"}
    for name, mn, mx in L1.PROP_BOXES:
        if name not in skip:
            p.box(B(*mn), B(*mx), "SET_Prop", skip=("-z",))
    for mn, mx in (((6.8, 0.0, 9.9), (7.3, 2.0, 11.1)), ((6.8, 0.0, 12.0), (7.3, 2.0, 13.6))):
        pn = 0.04
        p.box(B(mn[0], mn[1], mn[2]), B(mn[0] + pn, mx[1], mx[2]), "SET_Prop")
        p.box(B(mn[0], mn[1], mn[2]), B(mx[0], mx[1], mn[2] + pn), "SET_Prop")
        p.box(B(mn[0], mn[1], mx[2] - pn), B(mx[0], mx[1], mx[2]), "SET_Prop")
        top = 0.45
        while top < mx[1]:
            p.box(B(mn[0] + pn, top - pn, mn[2] + pn), B(mx[0], top, mx[2] - pn), "SET_Prop")
            top += 0.45
    # the two window displays as SecurityPass.BuildDisplay builds them (bed, side panel, partition, grille housing),
    # navy felt on the street faces as batch 01's approved windows; review dressing only
    for x0, x1, s0, s1 in ((0.1, 3.25, 3.25, 3.3), (6.75, 9.9, 6.7, 6.75)):
        p.box(B(x0, 0.0, 0.1), B(x1, 0.9, 0.9), "Fabric_Felt", skip=("-z",))
        p.box(B(min(x0, s0), 0.9, 0.85), B(max(x1, s1), 3.0, 0.9), "Fabric_Felt")
        p.box(B(s0, 0.0, 0.1), B(s1, 3.0, 0.85), "Fabric_Felt")
        p.box(B(x0, 1.95, 0.1), B(x1, 3.0, 0.3), "Steel_Painted")
    X.finish(p, coll, materials)
    return objs + [p.obj]


def instance(t, mw, coll, tag):
    """A linked copy of a model's visible meshes at mw (for the second watch box and the set dressing)."""
    out = []
    root_inv = t.root.matrix_world.inverted()
    for o in C.meshes(t):
        c = bpy.data.objects.new(o.name + "_" + tag, o.data)
        coll.objects.link(c)
        c.matrix_world = mw @ (root_inv @ o.matrix_world)
        out.append(c)
    return out


def import_fbx(path, materials, name_hint, flat=False):
    """Import a batch FBX as Unity reads it (nested: the axis conversion on the root; flat: baked, batches 01 and
    02) and put this pipeline's review materials on its slots."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=flat)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type != "MESH":
            continue
        me = o.data
        for i, mt in enumerate(me.materials):
            if mt is None:
                continue
            base = mt.name.split(".")[0]
            if base in materials:
                me.materials[i] = materials[base]
        if me.color_attributes:
            me.color_attributes[0].name = "Wear"
    roots = [o for o in new if o.parent is None]
    root = next((o for o in roots if o.name.startswith(name_hint)), roots[0])
    return root, new


def descend(o):
    out = [o]
    for c in o.children:
        out += descend(c)
    return out


def render_sets(scene, entries, materials, out, log, only=None):
    by = {e["tool"].tag: e for e in entries}
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    set_shell(coll, materials)
    day, night = L1.build_keys(scene, materials, [dict(name="West", x0=0.1, x1=3.25), dict(name="East", x0=6.75, x1=9.9)])
    L1.build_keys_boh(scene, day, night)
    torch_coll = bpy.data.collections.new("Torch")
    scene.collection.children.link(torch_coll)
    torch = R.light(scene, torch_coll, "Player Torch", "SPOT", (0, 0, 0), None, power=30.0, colour="#FFF4E0",
                    angle=40, blend=0.9, radius=0.01)
    # every model at its level placement, in its rest state
    for e in entries:
        t = e["tool"]
        pose(e, e["rest"])
        n, pos, yaw, _ = e["place"][0]
        place(t, unity_matrix(pos, yaw))
        for extra in e["place"][1:]:
            instance(t, unity_matrix(extra[1], extra[2]), coll, extra[0].replace(" ", ""))
        if LOOT is not None and hasattr(LOOT, "after_place"):
            LOOT.after_place(e, coll)
    drill_root, drill_objs = None, []
    drill_fbx = os.path.join(REPO, "Art", "Export", "Batch08_ToolsGear", "SM_Tool_Drill_Mag_A.fbx")
    if os.path.isfile(drill_fbx):
        drill_root, drill_objs = import_fbx(drill_fbx, materials, "SM_Tool_Drill_Mag_A")
        for o in drill_objs:
            o.hide_render = True
    results = {}

    BANDS = {"secure": {"day": (0.02, 0.05), "night": (0.02, 0.05)}, "office": {"day": (0.12, 0.20), "night": (0.02, 0.05)},
             "street": {"day": (0.20, 0.28), "night": (0.05, 0.09)}}

    def shot(name, cam, target, fov, keys=("night", "day"), torch_at=None, torch_to=None, torch_w=30.0, note="",
             prep=None, band=None, fills=()):
        """band: the ART_BIBLE 5.1 band of the room (stand-point views); when a render lands outside it, the room's
        review fills (point lights standing in for the baked probes, as batch 02 keyed them) are scaled once and the
        view rendered again; the factor is recorded."""
        for k in keys:
            nm = f"set_{name}_{k}"
            if only and nm not in only and name not in only:
                continue
            if prep:
                prep(k)
            L1.apply_key(scene, k, day, night)
            torch.hide_render = k != "night" or torch_at is None
            if torch_at is not None:
                torch.location = Vector(B(*torch_at))
                R.look_at(torch, Vector(B(*(torch_to or target))))
                torch.data.energy = (ONE_LIGHT["torch_w"] or torch_w) * TORCH_SCALE
            scene.view_settings.exposure = EXPOSURE[k]
            c = R.camera(scene, "Cam", B(*cam), B(*target), fov=fov)
            c.data.clip_start = 0.02
            path = os.path.join(out, nm + ".png")
            st = R.render(scene, path, log)
            factor = 1.0
            if band is not None:
                lo, hi = BANDS[band][k]
                coll_ = day if k == "day" else night
                lights_ = [o for o in coll_.objects if o.type == "LIGHT" and any(o.name.startswith(f) for f in fills)]
                base_e = [o.data.energy for o in lights_]
                for _ in range(0 if ONE_LIGHT["on"] else 3):     # up to three corrections of the review fills
                    m = st["mean_log_luminance"]
                    if lo <= m <= hi or not lights_:
                        break
                    factor = max(0.05, min(30.0, factor * (lo + hi) / 2 / max(m, 1e-4)))
                    for o, e0 in zip(lights_, base_e):
                        o.data.energy = e0 * factor
                    st = R.render(scene, path, log)
                for o, e0 in zip(lights_, base_e):
                    o.data.energy = e0
            results[nm] = {"file": nm + ".png", "key": k + " (ART_BIBLE 5.2 / 5.3, L1 review keys)",
                           "exposure_stops": EXPOSURE[k], "camera_unity": list(cam), "target_unity": list(target),
                           "fov_v_deg": fov, "player_torch": bool(k == "night" and torch_at is not None),
                           "note": note, "stats": st, "band": BANDS[band][k] if band else "close-up, not a 5.1 stand point",
                           "in_band": (BANDS[band][k][0] <= st["mean_log_luminance"] <= BANDS[band][k][1]) if band else None,
                           "review_fill_factor": round(factor, 2), "fills_scaled": list(fills) if factor != 1.0 else []}

    se = by["Safe"]


    def safe_state(state):
        def f(k):
            SAFE.pose(se["tool"], state)
            for o in drill_objs:
                o.hide_render = True
            if LOOT is not None and hasattr(LOOT, "set_trays"):
                LOOT.set_trays(entries, visible=state in ("open", "drilled_open", "drilled_open_60"))
            bpy.context.view_layer.update()
        return f

    sr = dict(band="secure", fills=("Fill Strong Room",))
    # 1 the safe as the player first sees it: from the strong room doorway, eye 1.65 m, the player's 75 degrees
    shot("strongroom_first", (8.35, 1.65, 11.62), (9.25, 0.85, 13.25), 75.0, torch_at=(8.50, 1.50, 11.66),
         torch_to=(9.25, 0.95, 13.2), torch_w=45.0, prep=safe_state("closed"), **sr,
         note="from the strong room door, eye 1.65 m, 75 degrees: the safe shut, the shelf with the gold bar case on the "
              "left; night: the room fill and the player's torch (the torch is a design question, GDD 12)")
    # 1b the player at the safe, door shut: where he stands to dial or to set the drill (0.9 m off the door face)
    shot("safe_front", (8.10, 1.65, 13.12), (9.00, 1.02, 13.17), 75.0, torch_at=(8.16, 1.52, 13.10),
         torch_to=(9.0, 1.15, 13.12), torch_w=12.0, prep=safe_state("closed"), **sr,
         note="game view: the player at the safe, 0.9 m off the door face, eye 1.65 m, 75 degrees, door shut: dial, "
              "handle and the plate below the dial where the drill's magnet base seats (Mount_Point)")
    # 2 the door open on the trays: from the proposed tray stand point (8.4, 13.0), eye 1.65 m, 75 degrees
    shot("safe_open", (8.40, 1.65, 13.00), (9.20, 0.95, 13.20), 75.0, torch_at=(8.46, 1.52, 13.02),
         torch_to=(9.2, 0.95, 13.2), torch_w=35.0, prep=safe_state("open"), **sr,
         note="the door open at 105 degrees, bolts withdrawn, the three trays side by side on the middle shelf; from "
              "the proposed tray stand point (Unity 8.4, 13.0; PreparedPlayer.TrayStand moves there), eye 1.65 m")
    shot("trays_in_safe", (8.62, 1.30, 13.02), (9.22, 0.88, 13.18), 50.0, torch_at=(8.66, 1.36, 13.04),
         torch_to=(9.22, 0.88, 13.18), torch_w=40.0, prep=safe_state("open"), keys=("night",),
         note="close-up into the open safe under the torch (night; by day the cavity is near black, 0.002): rings, chains and earrings trays on the middle shelf, 50 degree lens")
    # 3 the batch 08 drill seated on the Mount_Point, the bit 40 mm into the plate, the drilled state
    if drill_root is not None:
        strap = []

        def drill_prep(k):
            SAFE.pose(se["tool"], "drilled")
            if LOOT is not None and hasattr(LOOT, "set_trays"):
                LOOT.set_trays(entries, visible=False)
            bpy.context.view_layer.update()
            seat_drill(se["tool"], drill_root, drill_objs)
            if not strap:
                strap.append(build_strap(coll, materials))
        shot("drill_on_safe", (8.40, 1.42, 12.72), (9.00, 1.15, 13.22), 50.0, torch_at=(8.45, 1.55, 12.80),
             torch_to=(8.99, 1.20, 13.20), torch_w=14.0, prep=drill_prep,
             note="SM_Tool_Drill_Mag_A (Art/Export/Batch08_ToolsGear, imported as Unity reads it) with its Mount_Point "
                  "on the safe's Mount_Point, resting on the door only: magnet base below the drill point, the carriage "
                  "fed 50 mm so the bit tip is at the bottom of the 40 mm hole; a 25 mm ratchet strap through the base's "
                  "eye round the safe; 50 degree close-up lens")
        shot("safe_front_drill", (8.10, 1.65, 13.12), (9.00, 1.02, 13.17), 75.0, torch_at=(8.16, 1.52, 13.10),
             torch_to=(9.0, 1.15, 13.12), torch_w=12.0, prep=drill_prep, **sr,
             note="game view: the same stand point as set_safe_front with the batch 08 drill seated on Mount_Point "
                  "and strapped round the safe, eye 1.65 m, 75 degrees")
        shot("drill_bit_entry", (8.93, 1.28, 13.24), (9.00, 1.23, 13.085), 40.0, torch_at=(8.90, 1.33, 13.22),
             torch_to=(9.0, 1.23, 13.085), torch_w=4.0, prep=drill_prep, keys=("night",),
             note="from the dial side, 70 mm off the door, over the dial: the bit between the chuck and the plate "
                  "entering the drill point, swarf at the hole (from the south the motor hid it)")
        shot("drill_strap", (8.25, 1.30, 12.40), (8.98, 0.92, 13.05), 60.0, torch_at=(8.30, 1.40, 12.45),
             torch_to=(8.98, 0.92, 13.05), torch_w=20.0, prep=drill_prep,
             note="the batch 08 ratchet strap through the magnet base's eye and round the safe at 0.90 m, from the "
                  "south-west, 60 degree lens")
        for o in drill_objs:
            o.hide_render = True
        for o in strap:
            o.hide_render = True
    # 4 the drilled door opened, at 0.5 m under the torch
    def drilled_open(k):
        safe_state("drilled_open_60")(k)
    drilled_open("night")
    bpy.context.view_layer.update()
    ds = next(e for e in se["tool"].empties if e["name"] == "Drill_Scar")["obj"].matrix_world
    p_ = ds.translation
    n_ = (ds.to_3x3() @ Vector((0, 0, 1))).normalized()
    cam_b = p_ + n_ * 0.45 + Vector((0, 0, 0.12))
    cu = U(cam_b)
    pu = U(p_)
    shot("drilled_open_door", tuple(round(v, 3) for v in cu), tuple(round(v, 3) for v in pu), 50.0,
         torch_at=tuple(round(v, 3) for v in U(cam_b + Vector((0.05, 0, 0.05)))), torch_to=tuple(round(v, 3) for v in pu),
         torch_w=4.0, prep=drilled_open, keys=("night",),
         note="the drilled door swung open to 60 degrees (at 105 its outer face is 0.2 to 0.5 m from the north wall), "
              "the face at 0.5 m under the torch: bore, bare ring, swarf, footprint")
    SAFE.pose(se["tool"], "closed")
    if LOOT is not None and hasattr(LOOT, "set_shots"):
        LOOT.set_shots(shot, entries)
    return results


def light_setup(scene):
    """Round 3: the one light setup every set view of the round was rendered under (no per-view scaling)."""
    lights = []
    for o in scene.objects:
        if o.type == "LIGHT":
            colls = [c.name for c in o.users_collection]
            lights.append({"name": o.name, "collections": colls, "type": o.data.type, "energy_w": round(o.data.energy, 4),
                           "colour": [round(c, 4) for c in o.data.color]})
    return {"rule": "one setup for every set view: L1 review keys (drylib.level_l1.build_keys, build_keys_boh) as built, "
                     "each key's lights switched by L1.apply_key; no per-view fill scaling (review_fill_factor 1.0 "
                     "everywhere); fixed exposure day +1.42, night +3.42 stops",
            "player_torch": {"type": "SPOT 40 deg, blend 0.9, radius 0.01", "colour": "#FFF4E0",
                             "energy_w": (ONE_LIGHT["torch_w"] or 0) * TORCH_SCALE,
                             "note": "the same torch in every night view, held about 0.05 to 0.2 m beside the eye"},
            "lights": sorted(lights, key=lambda d: d["name"])}


def build_strap(coll, materials):
    """Review dressing: a 25 mm ratchet strap from the drill base's strap eye round the safe at about 0.98 m (as the
    batch 08 in-use set); the safe placed at its level transform, Unity coordinates."""
    m = geo.Model("STAND_Strap", kind="architecture")
    y = 0.900
    eye = (8.955, 0.99, 13.085)
    pts = [eye, (8.975, y, 13.03), (8.993, y, 12.86), (8.997, y, 12.797), (9.05, y, 12.794), (9.62, y, 12.794),
           (9.634, y, 12.81), (9.634, y, 13.54), (9.62, y, 13.556), (9.05, y, 13.556), (8.997, y, 13.552),
           (8.993, y, 13.40), (8.975, y, 13.14), eye]
    S.sweep(m, [B(*q) for q in pts], S.rect(0.0016, 0.025), "Nylon_Webbing", up=(0, 0, 1))
    m.box(B(8.958, y - 0.018, 13.30), B(8.985, y + 0.018, 13.38), "Tool_Steel_Dark", bevel=0.003)
    X.finish(m, coll, materials)
    return m.obj


def seat_drill(safe_t, drill_root, drill_objs):
    """Put the imported drill's Mount_Point on the safe's Mount_Point (same rotation) and feed the carriage."""
    bpy.context.view_layer.update()
    mount_s = next(e for e in safe_t.empties if e["name"] == "Mount_Point")["obj"].matrix_world.copy()
    mount_d = next(o for o in drill_objs if o.type == "EMPTY" and o.name.split(".")[0] == "Mount_Point")
    drill_root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    rest_root = drill_root.matrix_world.copy()
    local = rest_root.inverted() @ mount_d.matrix_world
    # the Mount_Point's own axes: its z is the magnet face normal reversed (Blender -z of the drill is the face
    # normal); the safe's empty: z out of the door. Both frames are the drill's root frame at the mount.
    drill_root.matrix_world = mount_s @ Matrix.Translation(-local.translation) @ rest_root
    bpy.context.view_layer.update()
    car = next((o for o in drill_objs if o.name.split(".")[0] == "Drill_Carriage"), None)
    if car is not None:
        rw = drill_root.matrix_world
        rot3 = (rw.to_3x3() @ rest_root.to_3x3().inverted())
        car.matrix_world = Matrix.Translation(rot3 @ Vector((0, 0, -0.050))) @ car.matrix_world
    for o in drill_objs:
        if o.type == "MESH":
            o.hide_render = False
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- metadata

DECISIONS = [
    "Safe class: a freestanding EN 1143-1 Grade III value safe, single door, of the late 1990s (rating plate 1997). A "
    "small independent high-street jeweller is insured overnight on a Grade III or IV safe; Grade III is the lower and "
    "the more common for a shop of this size, and EN 1143-1 lets a Grade III safe have one lock, which is what the game "
    "has (the code or the drill: one mechanical three-wheel combination lock). Age: decades of use show on the paint.",
    "Size: the real size of a current Grade III safe of 1.6 m (MUELLER EN III-160: 1600 x 750 x 630 mm), not the "
    "builder's 0.8 x 1.6 x 1.0 m box, which matches no single-door safe of this height found (they run 600 to 850 mm "
    "wide, 560 to 725 mm deep). The model stands in the box: door face on the box's front (x 9.0) so the drill scar and "
    "the interact point keep their face, south side on the box's south face (z 12.8) where SecurityPass hangs the "
    "seismic detector. Level ticket: cut the Safe box to x 9.0 to 9.63, z 12.8 to 13.55.",
    "Door: hinged on the north (left) edge so it opens towards the north wall and the opening faces the room and the "
    "doorway; the real door opens 180 degrees, the wall stops it near 110 (door_swing in this model's metrics).",
    "Drill point: lock side, 95 mm from the dial centre (90 mm towards the bolts, 30 mm up), where a safe engineer "
    "drills a combination lock to reach the wheel pack past the hardplate; the batch 08 drill's 195 x 70 mm magnet base "
    "fits below it on flat plate, clear of the dial ring and the handle rose (drill_fit). The hole is the 8 mm bit's: "
    "8.5 mm through 6 mm plate, 28 mm armour fill and 6 mm hardplate to the relocker glass.",
    "Drilled state: two hidden parts that the game swaps in (Door_Face_Drilled for Door_Face, Drill_Damage on the door) "
    "and one on the floor (Drill_Chips_Floor); the scar decal anchor is the Drill_Scar empty.",
    "Round 2 (review ruling): no tray stand. The three trays spend the night in the safe, side by side on its middle "
    "shelf (3 x 160 = 480 of the 580 mm inside, 270 of the 362 mm shelf depth, felt top at Unity y 0.843), their front "
    "edges 30 mm behind the rebate. SM_Safe_TrayStand_A is deleted from the batch.",
    "Round 2 (review ruling, GDD values): the gold bar case holds four cast bars, 1 x 50 g, 2 x 20 g and 1 x 10 g "
    "(100 g, the GDD's 8,000), its other 12 cavities empty; the cash box holds 20 x 50 and 20 x 20 under one rubber band and a few 10s loose (1,500 with "
    "the coins), no bank straps.",
    "Round 2: the hand wear is in the door face itself; the round 1 wear skins are gone.",
    "Round 3 (last rework, SM_Safe_A only; review R1 to R4): dial knob satin black (Plastic_Dark) with 22 regular "
    "rounded flutes on a 48 mm skirt and a smaller 34 mm domed cap; drilled face: an irregular bare ring round the "
    "bore with blue and straw temper colours on its inner half (Steel_Temper_Blue, Steel_Temper_Straw), two short "
    "scuffs and a nick from the magnet base's edges instead of the 195 x 70 mm outline; seven short scratches through "
    "the enamel to the first, light grey coat (Paint_Safe_Interior: the safe was repainted once) instead of the dark "
    "arcs; bolt keeps and bolts 16-sided. The polished wear zone round dial and rose is dropped and recorded as debt "
    "(it needs a baked mask on the door face's metre UVs). Dimensions, pivots, states, empties, hinge axis and shelf "
    "heights unchanged. The other eight models were not re-exported (their entries here are round 2's).",
]

INTEGRATION = [
    "SM_Safe_A replaces the renderer of Ground/Props/Safe: pivot (plan centre of the model's own footprint, on the floor) "
    "at Unity (9.315, 0, 13.175), yaw 90 (the front, model -z in Unity, faces west into the room). Nested FBX: root, "
    "Body, Door (hinge pivot) with Door_Face, Door_Face_Drilled, Drill_Damage, Dial, Handle, Bolts_Side, Bolts_Top, "
    "Bolts_Bottom; Drill_Chips_Floor under the root; empties Mount_Point, Drill_Scar, Dial_Point (door), Handle_Point "
    "(handle). The Safe box keeps its collider and the Lock and Safe components.",
    "Safe states for the Unity package: closed (as exported); open = Handle 90, bolts -0.030, Door -90 to -105 (the "
    "north wall stops the door near 110); drilled = Door_Face off, Door_Face_Drilled, Drill_Damage and Drill_Chips_Floor "
    "on (ArtPass.DrillScars' DamageMarks can switch these GameObjects instead of the 0.36 m decal quad).",
    "ArtPass.DrillScars puts the scar at the face centre, 1.25 m (Unity 8.997, 1.25, 13.3): move it to the model's "
    "Drill_Scar empty (world position under SM_Safe_A drill_scar_world_unity) or read the empty after import. The "
    "batch 08 import doc's drill runtime aligns SM_Tool_Drill_Mag_A's Mount_Point to the safe's Mount_Point (same "
    "rotation; the drill's root then sits on the drill point).",
    "Trays (round 2): inside the safe on its middle shelf, yaw 0 (the 270 mm side runs into the safe), base at Unity y "
    "0.843; centres x 9.285 and z 13.345 (rings, north), 13.175 (chains), 13.005 (earrings); each tray's plan x 9.15 to "
    "9.42, z centre +- 0.08. The Loot boxes move there (see tray_positions); they stay Safe.contents, hidden until it "
    "opens. The 'Safe Tray Stand' box and its renderer go.",
    "Wear: the Wear vertex colour mask (R chips, G hand polish, B dust, A 1 - worn through) on every part, read by "
    "DryRun/Wear Lit as batch 8. On batch 05 models the shared slots take worn variants as on batch 8 "
    "(Stainless_Brushed to M_Gear_Stainless_Brushed, Plastic_Dark, Plastic_White); Paint_Safe_Worn and "
    "Paint_Safe_Interior are wear classes; Wood_Veneer, Fabric_Felt, Galvanised and the new gold, velvet and paper "
    "classes are plain Lit (new stock, or no mask needed).",
]

LEVEL_TICKETS = [
    "Safe box (JewellerBuilder.BuildProps 'Safe'): 0.8 x 1.6 x 1.0 m to 0.63 x 1.6 x 0.75 m, x 9.0 to 9.63, z 12.8 to "
    "13.55, so the collider is the safe (now 0.17 m of invisible collider behind it and 0.25 m north of it, against "
    "the walls, where no player stands).",
    "Decided (review round 1): no tray stand. Delete JewellerBuilder's 'Safe Tray Stand' box; move the three tray Loot "
    "boxes into the safe on its middle shelf (tray_positions in this file), still Safe.contents. The open leaf at 105 "
    "degrees lies at SM_Safe_A door_swing.open_leaf_bounds_unity_at_open_state: PreparedPlayer.TrayStand (8.38, 13.38) "
    "is inside the agent's 0.35 m of it; move it south to about (8.4, 13.0), re-measure the strong room camera meter "
    "there (GDD 13.14), the GuidedBot and PreparedPlayer tray stops, and give the open leaf a thin box collider or "
    "confirm nothing walks through it.",
    "Tray Loot boxes stay 120 mm high as pick-up volumes; the GDD 14.4 corner brackets must frame the render bounds "
    "(38 to 55 mm trays) or the boxes are cut to 0.06 m.",
    "Drill scar point (ArtPass.DrillScars): from the face centre at 1.25 m to the model's Drill_Scar empty.",
]


# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    sets_only = "--sets-only" in argv
    studio_only = "--studio-only" in argv
    sheet_only = "--sheet-only" in argv
    set_names = argv[argv.index("--set") + 1].split(",") if "--set" in argv else None
    out_name = argv[argv.index("--out") + 1] if "--out" in argv else f"round{round_no}"
    out = os.path.join(REPO, "Builds", "art-review", BATCH, out_name)
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    log(f"build {argv}")
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    materials = MAT.build_all()
    MAT.build_tool_details(materials)
    MAT.build_loot_details(materials)
    review_overrides(materials)
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    entries = registry()
    for e in entries:
        C.realize(e["tool"], coll, materials)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    metrics = {}
    # round 3: --export <model,...> exports and measures only those models; the others keep their FBX files and their
    # metrics entries as committed in Art/Export (approved models are not re-exported)
    export_only = set(argv[argv.index("--export") + 1].split(",")) if "--export" in argv else None
    kept = {}
    if export_only:
        kept = json.load(open(os.path.join(export_dir, "metrics.json"), encoding="utf-8"))["models"]
    ONE_LIGHT["on"] = "--one-light" in argv
    ONE_LIGHT["torch_w"] = float(argv[argv.index("--torch") + 1]) if "--torch" in argv else None
    for e in entries:
        t = e["tool"]
        if export_only and t.name not in export_only:
            metrics[t.name] = kept[t.name]
            log(f"{t.name}: not exported (kept as committed: {metrics[t.name]['triangles']} tris)")
            for p in t.parts:
                p.obj.hide_render = True
            continue
        pose(e, e["rest"])
        place(t, Matrix.Identity(4))
        fbx = C.export_tool(t, export_dir, nested=True)
        trip = roundtrip(e, fbx, log)
        pose(e, e["rest"])
        place(t, Matrix.Identity(4))
        m = model_metrics(e, fbx)
        if t.lods and max(m["size_unity"]) >= 0.3:
            m["lods"] = [dict(d, fbx=os.path.relpath(d["fbx"], REPO).replace("\\", "/")) for d in C.export_lods(t, export_dir)]
        else:
            m["lods"] = "one LOD (under 0.3 m: ART_BIBLE 7, culled below 1 %)"
        m["fbx_round_trip"] = trip
        if t.tag == "Safe":
            m.update(safe_checks(e))
            n_, pos_, yaw_, _ = e["place"][0]
            place(t, unity_matrix(pos_, yaw_))
            for em in t.empties:
                m.setdefault("empties_world_unity", {})[em["name"]] = r4(U(em["obj"].matrix_world.translation))
            m["drill_scar_world_unity"] = m["empties_world_unity"]["Drill_Scar"]
            place(t, Matrix.Identity(4))
        metrics[t.name] = m
        log(f"{t.name}: {m['triangles']} tris (per state {m['triangles_visible_per_state']}), size {m['size_unity']}, "
            f"open {m['open_edges']}, small {m['faces_under_0_01_mm2']}, zero {m['zero_area_faces']}, refs "
            f"{[(r['what'], r.get('deviation_pct')) for r in m['reference']]}")
        if t.tag == "Safe":
            log(f"  door swing {m['door_swing']}, drill fit {m['drill_fit']}")
        for p in t.parts:
            p.obj.hide_render = True
    extra = {"decisions": DECISIONS, "integration": INTEGRATION, "level_tickets": LEVEL_TICKETS,
             "materials_added": material_table(), "exposure_fixed": EXPOSURE}
    if LOOT is not None:
        extra["take_volumes"] = LOOT.take_volumes(entries)
        extra["bag_list_for_batch08b_l"] = extra["take_volumes"]["builder_boxes_eight_pieces_l"]
        extra["tray_positions"] = LOOT.TRAY_POSITIONS
    if LOOT is not None and hasattr(LOOT, "EXTRA"):
        for k, v in LOOT.EXTRA.items():
            extra[k] = extra.get(k, []) + v if isinstance(v, list) else v
    views = {}
    if not no_render:
        device = R.setup_cycles(scene, samples=96)
        log(f"cycles device {device}")
        studio_coll, cove, lights = RV.studio(scene, materials)
        R.world(scene, "#9A9A9A", 0.35)
        clay, wire = review_materials()
        rcoll = bpy.data.collections.new("Review")
        scene.collection.children.link(rcoll)
        if not sets_only and not sheet_only:
            for e in entries:
                if only is None or e["tool"].name in only:
                    scene.view_settings.exposure = 0.0
                    R.world(scene, "#9A9A9A", 0.35)
                    views[e["tool"].name] = studio_views(scene, entries, e, out, log, cove, lights, materials, rcoll,
                                                         clay, wire)
        if (only is None and not sets_only) or sheet_only:
            scene.view_settings.exposure = 0.0
            R.world(scene, "#9A9A9A", 0.45)
            extra["contact_sheet"] = contact_sheet(scene, entries, metrics, materials, out, log, cove, lights)
            if LOOT is not None and hasattr(LOOT, "take_layout"):
                extra["take_layout"] = LOOT.take_layout(scene, entries, materials, out, log, cove, lights, import_fbx)
        if (only is None and not studio_only and not sheet_only) or sets_only:
            studio_coll.hide_render = True
            extra["sets"] = render_sets(scene, entries, materials, out, log, set_names)
            if ONE_LIGHT["on"]:
                extra["light_setup"] = light_setup(scene)
    mpath = os.path.join(out, "metrics.json")
    if os.path.isfile(mpath) and (only or sets_only or studio_only or sheet_only):
        old = json.load(open(mpath, encoding="utf-8"))
        merged = old.get("views", {})
        merged.update(views)
        views = merged
        for k in ("contact_sheet", "take_layout", "sets", "light_setup"):
            if k in old and k not in extra:
                extra[k] = old[k]
            elif k in old and k == "sets" and set_names:
                o2 = old[k]
                o2.update(extra[k])
                extra[k] = o2
    RV.write_metrics(mpath, BATCH, round_no, metrics, views, extra)
    for o in scene.objects:
        o.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"), compress=True)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


if __name__ == "__main__":
    main()
