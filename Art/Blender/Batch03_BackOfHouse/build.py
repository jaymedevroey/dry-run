"""Batch 03, back of house (L1): the furniture and fittings of the jeweller's back rooms.

    blender.exe --background --factory-startup --python Art/Blender/Batch03_BackOfHouse/build.py -- --round 1
    options: --no-render (geometry, FBX, LODs, metrics, FBX round trip), --only <model,...> (that model's studio
             views), --sets-only, --studio-only, --sheet-only, --set <view,...>, --out <folder>
    detached (a remote shell call must return in about 2 minutes): powershell -File Art\\Batch03_BackOfHouse\\run.ps1

Every model stands in the box JewellerBuilder (or EscapePass) builds for it, at the real size of the real product
where the box allows; differences are level tickets (metrics.json `level_tickets`). Sources are in each model's
`reference`. No maker marks; the notices carry invented English text.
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

from common3 import REPO, RG, geo        # noqa: E402
from drylib import export as X           # noqa: E402
from drylib import level_l1 as L1        # noqa: E402
from drylib import materials as MAT      # noqa: E402
from drylib import materials_boh as MB   # noqa: E402
from drylib import render as R           # noqa: E402
from drylib import review as RV          # noqa: E402
import models_a                          # noqa: E402
import models_b                          # noqa: E402

BATCH = "Batch03_BackOfHouse"
EXPOSURE = {"day": 1.42, "night": 3.42, "lit": 1.42}   # the pipeline's fixed exposure (batch 01 round 2 onward)
TORCH_W = 4.0                                          # batch 05 round 3's one torch (10 W x 0.4)
DETAIL_FOV = 28.0
U = geo.blender_to_unity
B = L1.B
BUDGET = {"prop": 3000, "hero": 8000}


def r4(v):
    return [round(float(x), 4) for x in v]


def unity_matrix(pos, yaw):
    return Matrix.Translation(Vector(B(*pos))) @ Matrix.Rotation(math.radians(-yaw), 4, "Z")


def registry():
    return models_a.registry_a() + models_b.registry_b()


# ---------------------------------------------------------------- posing

def pose(rig, state):
    RG.reset(rig)
    for name, v in rig.states.get(state, {}).items():
        p = rig.get(name)
        mo = p.motion
        if mo["kind"] == "translate":
            RG.move(p, translate=Vector(mo["axis"]) * v)
        else:
            sign = 1.0 if mo["range_deg"][1] > 0 else -1.0
            RG.move(p, axis=mo["axis"], deg=sign * v)
    bpy.context.view_layer.update()


def place(rig, mw):
    rig.root.matrix_world = mw
    host = getattr(rig, "host_rig", None)
    if host is not None:
        host.root.matrix_world = mw
    bpy.context.view_layer.update()


def meshes(rig):
    """The rig's visible meshes, and its host's while a render-only kit is shown on the furniture it dresses."""
    host = getattr(rig, "host_rig", None)
    return RG.meshes(rig) + (RG.meshes(host) if host is not None else [])


def rest_state(rig):
    return next(iter(rig.states))


def studio_place(rig):
    place(rig, Matrix.Identity(4))
    mn, mx = RG.bounds(meshes(rig))
    place(rig, Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))
    return RG.bounds(meshes(rig))


def hide_all(rigs):
    for r in rigs:
        for p in r.parts:
            p.obj.hide_render = True


def leds(rigs, materials, on):
    for r in rigs:
        for p in r.parts:
            if p.emitter:
                me = p.obj.data
                for i, mt in enumerate(me.materials):
                    base = mt.name.split("__")[0]
                    me.materials[i] = materials[base + "__on"] if on else materials[base]


# ---------------------------------------------------------------- review materials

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
    m = geo.Model("REVIEW_ScaleBar_" + label.replace(" ", ""), kind="architecture")
    n = int(round(length / step))
    h = max(step * 0.18, 0.0015)
    for i in range(n):
        x0 = at[0] + i * step
        m.box((x0, at[1], at[2]), (x0 + step, at[1] + h, at[2] + h), "SET_Label" if i % 2 == 0 else "Plastic_White")
    X.finish(m, coll, materials)
    txt = RV._label(coll, m.name + "_txt", label, (at[0] + length / 2, at[1], at[2] + h * 1.6 + h * 2.2), h * 2.2,
                    materials["SET_Label"])
    txt.rotation_euler = (math.radians(90), 0, math.radians(180))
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


def three_quarter(scene, rig, out, log, cove, lights, tag, front=None, az=35.0, el=22.0, override=None):
    mn, mx = RG.bounds(meshes(rig))
    centre = (mn + mx) / 2
    radius = max((mx - mn).length / 2, 0.03) * 0.92
    d = RV._yaw(Vector(front or rig.front), az)
    cam = _cam_studio(scene, cove, lights, centre, d, radius, el=el)
    path = os.path.join(out, f"{rig.name}{tag}_34.png")
    vl = scene.view_layers[0]
    vl.material_override = override
    st = R.render(scene, path, log)
    vl.material_override = None
    return {"file": os.path.basename(path), "framing": R.framing(scene, cam, meshes(rig)), "stats": st}


def elevation(scene, rig, out, log, cove, lights, materials, coll):
    mn, mx = RG.bounds(meshes(rig))
    w, h = mx.x - mn.x, mx.z - mn.z
    big = max(w, h)
    if big > 0.6:
        length, step, label = 1.0, 0.1, "1 m (0.1 m steps)"
    elif big > 0.12:
        length, step, label = 0.1, 0.01, "100 mm (10 mm steps)"
    else:
        length, step, label = 0.05, 0.005, "50 mm (5 mm steps)"
    gap = big * 0.06
    # seen from the front (+y): the viewer's right is -x, so the bar stands at the model's -x side
    bar = scale_bar(coll, materials, length, step, (mn.x - gap - length, mx.y + 0.01, mn.z), label)
    for o in bar:
        o.rotation_euler.z += 0.0
    aspect = scene.render.resolution_x / scene.render.resolution_y
    x_lo, x_hi = mn.x - gap - length, mx.x
    centre = Vector(((x_lo + x_hi) / 2, mx.y, (mn.z + mx.z) / 2))
    scale = max((mx.z - mn.z) * 1.18, (x_hi - x_lo) * 1.08 / aspect)
    cam = R.camera(scene, "Cam", centre + Vector((0, 20, 0)), centre, ortho=scale)
    RV._place_studio(cove, lights, (mn + mx) / 2, Vector((0, 1, 0)), max((mx - mn).length / 2, 0.05))
    path = os.path.join(out, f"{rig.name}_elev.png")
    st = R.render(scene, path, log)
    cam.data.type = "PERSP"
    for o in bar:
        bpy.data.objects.remove(o, do_unlink=True)
    return {"file": os.path.basename(path), "scale_bar": label, "ortho_scale_m": round(scale, 3), "stats": st,
            "note": "orthographic, from the front (+y); the scale bar stands at the model's foot on the viewer's left"}


def player_view(scene, rig, out, log, cove, lights, tag="", front=None):
    """ART_PIPELINE 4: 2.5 m in front of the face, eye 1.65 m, Unity's 75 degree vertical field of view; standing
    pieces are set on the floor as placed (the notice board at its 1.2 m mounting height)."""
    mn, mx = RG.bounds(meshes(rig))
    centre = (mn + mx) / 2
    f = Vector(front or rig.front).normalized()
    reach = max(abs((mx - centre).dot(f)), abs((mn - centre).dot(f)))
    tz = min(max(centre.z, 0.5), 1.2)
    face = Vector((centre.x, centre.y, tz)) + f * reach
    loc = face + f * R.REACH
    loc.z = R.EYE
    cam = R.camera(scene, "Cam", loc, face, fov=R.PLAYER_FOV)
    RV._place_studio(cove, lights, centre, f, (mx - mn).length / 2)
    path = os.path.join(out, f"{rig.name}{tag}_close.png")
    st = R.render(scene, path, log)
    return {"file": os.path.basename(path), "framing": R.framing(scene, cam, meshes(rig)), "stats": st}


def detail(scene, rig, out, log, cove, lights, spec):
    name, state, point, dvec, dist = spec
    pose(rig, state)
    studio_place(rig)
    p = rig.root.matrix_world @ Vector(point)
    d = Vector(dvec).normalized()
    cam = R.camera(scene, "Cam", p + d * dist, p, fov=DETAIL_FOV)
    cam.data.clip_start = 0.004
    flat = Vector((d.x, d.y, 0))
    RV._place_studio(cove, lights, p, flat.normalized() if flat.length > 0.1 else Vector((0, 1, 0)), max(0.15, dist * 0.5))
    path = os.path.join(out, f"{rig.name}_detail_{name}.png")
    st = R.render(scene, path, log)
    return {"file": os.path.basename(path), "state": state, "point_model": r4(point), "distance_m": dist,
            "fov_v_deg": DETAIL_FOV, "stats": st}


def studio_views(scene, rigs, rig, out, log, cove, lights, materials, coll, clay, wire):
    v = {}
    hide_all(rigs)
    host = next((r for r in rigs if r.tag == getattr(rig, "host", None)), None)
    if host is not None:
        pose(host, rest_state(host))
        for p in host.parts:
            p.obj.hide_render = p.hidden
        rig.host_rig = host
    rs = rest_state(rig)
    pose(rig, rs)
    studio_place(rig)
    v["elevation"] = elevation(scene, rig, out, log, cove, lights, materials, coll)
    for st in rig.states:
        pose(rig, st)
        studio_place(rig)
        tag = "" if st == rs else "_" + st
        v["three_quarter" + tag] = three_quarter(scene, rig, out, log, cove, lights, tag)
    pose(rig, rs)
    studio_place(rig)
    v["clay"] = three_quarter(scene, rig, out, log, cove, lights, "_clay", override=clay)
    v["wire"] = three_quarter(scene, rig, out, log, cove, lights, "_wire", override=wire)
    mn, mx = RG.bounds(meshes(rig))
    if max(mx - mn) > 0.25:
        if rig.tag == "NoticeBoard":
            place(rig, rig.root.matrix_world @ Matrix.Translation((0, 0, 1.2)))
        v["player_2_5m"] = player_view(scene, rig, out, log, cove, lights)
        studio_place(rig)
    for side, vec in rig.sides:
        v["three_quarter_" + side] = three_quarter(scene, rig, out, log, cove, lights, "_" + side, front=vec)
        v["player_2_5m_" + side] = player_view(scene, rig, out, log, cove, lights, "_" + side, front=vec)
    for spec in rig.details:
        v["detail_" + spec[0]] = detail(scene, rig, out, log, cove, lights, spec)
    pose(rig, rs)
    place(rig, Matrix.Identity(4))
    hide_all([rig])
    if host is not None:
        rig.host_rig = None
        place(host, Matrix.Identity(4))
        hide_all([host])
        v["host_shown"] = host.name + " (the furniture this render-only model dresses, shown under it in the studio views)"
    return v


def contact_sheet(scene, rigs, metrics, materials, out, log, cove, lights):
    coll = bpy.data.collections.new("Contact")
    scene.collection.children.link(coll)
    labels = []
    big = ["Racking", "Bench", "Desk", "ShelfB", "ShelfA", "Cabinet", "Locker"]
    rows = [[r for r in rigs if r.tag in big], [r for r in rigs if r.tag not in big]]
    y = 0.0
    xrow = []
    for row in rows:
        x = 0.0
        depth = 0.0
        for rig in row:
            pose(rig, rest_state(rig))
            studio_place(rig)
            mn, mx = RG.bounds(RG.meshes(rig))
            w = mx.x - mn.x
            place(rig, Matrix.Translation((x + w / 2, -y - (mx.y - mn.y) / 2, 0)) @ rig.root.matrix_world)
            size = metrics[rig.name]["size_unity"]
            txt = f"{rig.name}\n{size[0] * 1000:.0f} x {size[1] * 1000:.0f} x {size[2] * 1000:.0f} mm\n{metrics[rig.name]['triangles']} tris"
            labels.append(RV._label(coll, rig.name + "_label", txt, (x + w / 2, -y - (mx.y - mn.y) - 0.05, 0.001),
                                    0.05 if row is rows[0] else 0.035, materials["SET_Label"]))
            x += max(w, 0.35) + 0.25
            depth = max(depth, mx.y - mn.y)
        xrow.append(x)
        y += depth + 0.6
    bar = scale_bar(coll, materials, 1.0, 0.1, (xrow[1] + 0.1, -y + 0.5, 0.0), "1 m (0.1 m steps)")
    bpy.context.view_layer.update()
    objs = [o for r in rigs for o in RG.meshes(r)] + labels + bar
    mn, mx, pts = R.world_bounds(objs)
    centre = (mn + mx) / 2
    el = math.radians(30)
    fwd = Vector((0, math.cos(el), -math.sin(el)))
    up = Vector((0, math.sin(el), math.cos(el)))
    right = Vector((1, 0, 0))
    us = [(p - centre).dot(up) for p in pts]
    rs_ = [(p - centre).dot(right) for p in pts]
    aspect = scene.render.resolution_x / scene.render.resolution_y
    centre = centre + up * (max(us) + min(us)) / 2 + right * (max(rs_) + min(rs_)) / 2
    scale = max(max(us) - min(us), (max(rs_) - min(rs_)) / aspect) * 1.05
    cam = R.camera(scene, "Cam", centre - fwd * 30, centre, ortho=scale)
    cove.location = (centre.x, mx.y + 1.5, 0)
    cove.rotation_euler = (0, 0, 0)
    key, fill, rim = lights
    for obj, off, p in ((key, Vector((-4, -8, 8)), 2600), (fill, Vector((6, -8, 4)), 900), (rim, Vector((0, 8, 8)), 1200)):
        obj.location = centre + off
        R.look_at(obj, centre)
        obj.data.energy = p
        obj.data.size = 6.0
    path = os.path.join(out, "contact_sheet.png")
    st = R.render(scene, path, log)
    cam.data.type = "PERSP"
    coll.hide_render = True
    for rig in rigs:
        pose(rig, rest_state(rig))
        place(rig, Matrix.Identity(4))
    hide_all(rigs)
    return {"file": "contact_sheet.png", "stats": st, "ortho_scale_m": round(scale, 3),
            "note": "every model in its rest state at one scale, from the front (+y of each model), 30 degrees down; "
                    "labels in mm, Unity x y z of the model as authored (x across, y up, z depth)"}


# ---------------------------------------------------------------- metrics

def _corners(mn, mx):
    return [Vector((x, y, z)) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])]


def _unity_box(points):
    us = [U(p) for p in points]
    return [min(u[i] for u in us) for i in range(3)], [max(u[i] for u in us) for i in range(3)]


def _inside(u, mn, mx, shrink=0.002):
    return all(mn[i] + shrink < u[i] < mx[i] - shrink for i in range(3))


def footprint(rig):
    """Core parts (panels, carcass, leaves; no hardware, no dressing) in the rest state at the level placement, against
    the builder box(es); then everything but dressing for the hardware that projects."""
    n, pos, yaw, _ = rig.place[0]
    M = unity_matrix(pos, yaw)
    groups = getattr(rig, "builder_parts", None) or [None] * len(rig.builder)
    out = []
    for (bname, bmin, bmax), names in zip(rig.builder, groups):
        parts = [p for p in rig.parts if p.short not in rig.dressing and (names is None or p.short in names)]
        pts = []
        for p in parts:
            cb = RG.core_box(p)
            if cb is not None:
                pts += [M @ c for c in _corners(cb[0], cb[1])]
        cmn, cmx = _unity_box(pts)
        allpts = []
        for p in parts:
            mw = M @ p.root_matrix
            allpts += [mw @ v.co for v in p.obj.data.vertices]
        amn, amx = _unity_box(allpts)
        dev_min = [round((a - c) * 1000, 2) for a, c in zip(cmn, bmin)]
        dev_max = [round((a - c) * 1000, 2) for a, c in zip(cmx, bmax)]
        beyond = max(max(bmin[i] - amn[i], amx[i] - bmax[i], 0.0) for i in range(3))
        out.append({"builder": bname, "builder_min": list(bmin), "builder_max": list(bmax),
                    "parts": sorted(p.short for p in parts),
                    "core_min_unity": r4(cmn), "core_max_unity": r4(cmx),
                    "core_deviation_min_mm": dev_min, "core_deviation_max_mm": dev_max,
                    "core_max_deviation_mm": max(abs(d) for d in dev_min + dev_max),
                    "match_1_5mm": all(abs(d) <= 1.5 for d in dev_min + dev_max),
                    "hardware_bounds_unity": {"min": r4(amn), "max": r4(amx)},
                    "beyond_footprint_mm": round(beyond * 1000, 1)})
    if rig.dressing:
        pts = []
        for p in rig.parts:
            if p.short in rig.dressing:
                mw = M @ p.root_matrix
                pts += [mw @ v.co for v in p.obj.data.vertices]
        dmn, dmx = _unity_box(pts)
        bmin = [min(b[1][i] for b in rig.builder) for i in range(3)]
        bmax = [max(b[2][i] for b in rig.builder) for i in range(3)]
        out.append({"dressing_parts": sorted(rig.dressing), "dressing_bounds_unity": {"min": r4(dmn), "max": r4(dmx)},
                    "dressing_beyond_box_mm": round(max(max(bmin[i] - dmn[i], dmx[i] - bmax[i], 0.0)
                                                        for i in range(3)) * 1000, 1),
                    "note": "render only, no collider (ModelPass gives a model none)"})
    return out


def clearances(rig):
    """Vertices of the model (rest state, as placed) inside the keep-clear boxes (loot, pickups, the level's intel
    sheets) and the hiding volumes; 2 mm inside each box's faces counts, touching does not."""
    n, pos, yaw, _ = rig.place[0]
    M = unity_matrix(pos, yaw)
    ignore = getattr(rig, "keep_clear_ignore", set())
    res = []
    for kind, boxes in (("keep_clear", rig.keep_clear), ("volume", rig.volumes)):
        for (bname, bmin, bmax) in boxes:
            if bname in ignore:
                continue
            hits = {}
            skip = getattr(rig, "keep_clear_ignore_parts", set()) if kind == "keep_clear" else set()
            for p in rig.parts:
                if p.short in skip:
                    continue
                mw = M @ p.root_matrix
                k = 0
                for v in p.obj.data.vertices:
                    if _inside(U(mw @ v.co), bmin, bmax):
                        k += 1
                for f in p.obj.data.polygons:
                    if _inside(U(mw @ f.center), bmin, bmax):
                        k += 1
                if k:
                    hits[p.short] = k
            res.append({"kind": kind, "box": bname, "min": list(bmin), "max": list(bmax), "hits": hits,
                        "clear": not hits})
    return res


def open_edges_where(rig, p):
    """Boundary edges of a part in model coordinates: on the floor (z 0), on the wall plane behind the model (its
    footprint's back face, y min) or elsewhere (ART_PIPELINE 2 allows only the first two)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(p.obj.data)
    rm = p.root_matrix
    yback = rig.footprint[0][1] if rig.footprint else None
    floor = wall = other = 0
    for e in bm.edges:
        if len(e.link_faces) >= 2:
            continue
        a, b = rm @ e.verts[0].co, rm @ e.verts[1].co
        if abs(a.z) < 1e-4 and abs(b.z) < 1e-4:
            floor += 1
        elif yback is not None and abs(a.y - yback) < 1e-4 and abs(b.y - yback) < 1e-4:
            wall += 1
        else:
            other += 1
    bm.free()
    return {"floor": floor, "wall": wall, "elsewhere": other}


def part_entry(rig, p):
    o = p.obj
    pm = o.matrix_world
    e = {"name": o.name, "parent": p.parent_part.obj.name if p.parent_part else rig.name, "role": p.role,
         "triangles": RG.tris([o]), "slots": list(p.slots), "open_edges": p.open_edges,
         "faces_under_0_01_mm2": p.degenerate_faces, "dressing": p.short in rig.dressing,
         "open_edges_where": open_edges_where(rig, p),
         "pivot_unity_local": r4(U(pm.translation))}
    if p.motion:
        mo = dict(p.motion)
        mo["axis_unity"] = r4(U(Vector(mo.pop("axis"))))
        mo["pivot_unity_local"] = r4(U(pm.translation))
        e["motion"] = mo
    if p.emitter:
        e["emitter"] = p.emitter
    return e


def model_metrics(rig, fbx):
    pose(rig, rest_state(rig))
    place(rig, Matrix.Identity(4))
    ms = RG.meshes(rig)
    mn, mx = RG.bounds(ms)
    size = mx - mn
    tri_all = RG.tris([p.obj for p in rig.parts])
    per_state = {}
    for st in rig.states:
        pose(rig, st)
        per_state[st] = RG.tris(RG.meshes(rig))
    pose(rig, rest_state(rig))
    slots = []
    for p in rig.parts:
        for s in p.slots:
            if s not in slots:
                slots.append(s)
    refs = []
    for ref in rig.reference:
        e = dict(ref)
        key = e.pop("key")
        m = rig.checks.get(key)
        e["measured"] = m
        if ref.get("ref_m") is not None and m is not None:
            a = ref["ref_m"] if isinstance(ref["ref_m"], (list, tuple)) else [ref["ref_m"]]
            b = m if isinstance(m, (list, tuple)) else [m]
            e["deviation_pct"] = [round(100 * (bb - aa) / aa, 2) for aa, bb in zip(a, b)]
        refs.append(e)
    budget = BUDGET[rig.kind]
    out = {"role": rig.role, "kind": rig.kind, "triangles": tri_all, "triangles_note": "all parts",
           "triangles_visible_per_state": per_state, "budget": budget, "within_budget": tri_all <= budget,
           "size_unity": r4(U(size)), "bounds_unity": {"min": r4(U(mn)), "max": r4(U(mx))},
           "texel_density_px_per_m": 1024, "uv": "box projection in metres, 1 UV per metre on a 1024 texture (1024 px/m)",
           "material_slots": slots, "unknown_slots": [s for s in slots if s not in MAT.CLASSES],
           "reference": refs, "parts": [part_entry(rig, p) for p in rig.parts],
           "states": list(rig.states), "rest_state": rest_state(rig),
           "states_detail": {k: v for k, v in rig.states.items()},
           "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"),
           "open_edges": sum(p.open_edges for p in rig.parts),
           "open_edges_elsewhere": sum(open_edges_where(rig, p)["elsewhere"] for p in rig.parts),
           "faces_under_0_01_mm2": sum(p.degenerate_faces for p in rig.parts),
           "zero_area_faces": sum(1 for p in rig.parts for f in p.obj.data.polygons if f.area < 1e-12),
           "pivot": "plan centre of the builder box on its base (render-only models: the pivot of the piece they dress)",
           "placements": [{"instance": n_, "unity_position": list(pos), "unity_yaw": yaw, "builder": b_}
                          for n_, pos, yaw, b_ in rig.place],
           "grid": {"pivot_on_grid_0_1": [all(geo.on_grid(c) for c in pos) for _, pos, _, _ in rig.place],
                    "extents_on_grid_0_1": [geo.on_grid(s_) for s_ in U(size)]},
           "notes": rig.notes}
    if rig.builder:
        out["footprint"] = footprint(rig)
    out["clearance"] = clearances(rig)
    if getattr(rig, "printed_text", None):
        out["printed_text"] = rig.printed_text
    if getattr(rig, "builder_parts", None):
        out["builder_parts"] = [sorted(s) for s in rig.builder_parts]
    return out


def led_check(rig, level_box):
    p = next(q for q in rig.parts if q.emitter)
    n, pos, yaw, _ = rig.place[0]
    M = unity_matrix(pos, yaw)
    pts = [M @ p.root_matrix @ v.co for v in p.obj.data.vertices]
    mn, mx = _unity_box(pts)
    c = [(a + b) / 2 for a, b in zip(mn, mx)]
    lc = [(a + b) / 2 for a, b in zip(level_box[0], level_box[1])]
    return {"part": p.obj.name, "model_led_unity": {"min": r4(mn), "max": r4(mx)},
            "level_led_box": {"min": list(level_box[0]), "max": list(level_box[1])},
            "centre_offset_mm": [round((a - b) * 1000, 1) for a, b in zip(c, lc)],
            "inside_level_box": all(level_box[0][i] - 0.002 <= c[i] <= level_box[1][i] + 0.002 for i in range(3))}


# ---------------------------------------------------------------- the L1 set

BOH_REMOVED = {"Kitchen Counter", "Workbench", "Parts Cabinet", "Stock Shelves", "Strong Room Shelves", "Safe",
               "Safe Tray Stand", "Office Desk", "Storage Crates"}
WORKLIGHTS = [("Stockroom", (8.35, 2.8, 10.5)), ("Strong Room", (8.35, 2.8, 12.75)), ("Storage", (6.7, -0.4, 7.25)),
              ("Utility", (8.35, -0.4, 11.75))]
BANDS = {"staff": {"day": (0.12, 0.20), "night": (0.02, 0.05)},
         "dark": {"day": (0.02, 0.05), "night": (0.02, 0.05)}}


def import_fbx(path, materials):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=False)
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
    return roots, new


def others(materials, log):
    """Approved models of other batches at their level placements, review dressing only: the batch 05 safe and the
    loot on this batch's furniture, the batch 08 level 1 card on the counter."""
    rows = []
    m5 = json.load(open(os.path.join(REPO, "Art", "Export", "Batch05_SafeLoot", "metrics.json"), encoding="utf-8"))["models"]
    for name in ("SM_Safe_A", "SM_Loot_WatchBox_A", "SM_Loot_GoldCase_A", "SM_Loot_CashBox_A"):
        for pl in m5[name]["placements"]:
            rows.append((os.path.join(REPO, "Art", "Export", "Batch05_SafeLoot", name + ".fbx"), tuple(pl["unity_position"]),
                         pl["unity_yaw"], name))
    rows.append((os.path.join(REPO, "Art", "Export", "Batch08_ToolsGear", "SM_Tool_KeyCard_L1.fbx"), (2.02, 0.9039, 12.345),
                 -90.0, "SM_Tool_KeyCard_L1"))
    placed = []
    for path, pos, yaw, name in rows:
        if not os.path.isfile(path):
            log(f"  set: {name} missing at {path}")
            continue
        roots, new = import_fbx(path, materials)
        for root in roots:
            mw0 = root.matrix_world.copy()
            root.matrix_world = unity_matrix(pos, yaw) @ mw0
        placed.append({"model": name, "unity_position": list(pos), "unity_yaw": yaw})
    bpy.context.view_layer.update()
    return placed


def set_shell(coll, materials):
    objs, boxes = L1.build_building(coll, materials, [])
    blocks = next(o for o in objs if o.name.startswith("SET_PropBlocks"))
    bpy.data.objects.remove(blocks, do_unlink=True)
    p = geo.Model("SET_PropBlocks3", kind="architecture")
    for name, mn, mx in L1.PROP_BOXES:
        if name not in BOH_REMOVED:
            p.box(B(*mn), B(*mx), "SET_Prop", skip=("-z",))
    X.finish(p, coll, materials)


SET_VIEWS = [
    # name, camera, target, fov, band, worklight, note
    ("office", (3.2, 1.65, 11.35), (0.8, 0.6, 10.7), 75.0, "staff", None,
     "from the office door, eye 1.65 m, 75 degrees: the desk side-on, its knee-hole and drawers towards the room"),
    ("office_desk", (1.85, 1.65, 10.55), (0.75, 0.78, 10.85), 75.0, "staff", None,
     "the manager's place at the desk: monitor, keyboard, the cash box and the safe code note's place"),
    ("staffroom_counter", (3.2, 1.65, 13.75), (1.95, 0.85, 12.4), 75.0, "staff", None,
     "from the staff room door: the base unit, kettle, mugs and the level 1 card on its lanyard"),
    ("staffroom_board", (2.15, 1.65, 12.85), (2.1, 1.45, 13.9), 75.0, "staff", None,
     "at the rota (T4 stand point area), 1 m from the board: the notices, the rota and checklist places"),
    ("workshop", (5.5, 1.65, 8.95), (8.6, 0.9, 8.1), 75.0, "staff", None,
     "from the workshop door: the bench along the east wall, the parts cabinet on the south wall"),
    ("workshop_bench", (8.55, 1.65, 8.55), (9.55, 0.86, 8.2), 75.0, "staff", None,
     "standing at the jeweller's place: the cut-out, bench pin, catch tray, tools, lamp and flex shaft"),
    ("workshop_cabinet", (7.35, 1.65, 9.05), (7.1, 1.05, 7.35), 75.0, "staff", None,
     "the jeweller's stop at the parts cabinet (GDD routine 7.1, 8.1)"),
    ("stockroom", (8.9, 1.65, 9.75), (7.05, 1.0, 10.5), 75.0, "dark", "Stockroom",
     "from the stockroom door: the shelving with the two watch boxes on the 0.9 m shelf"),
    ("strongroom", (8.55, 1.65, 11.7), (7.05, 1.0, 12.8), 75.0, "dark", "Strong Room",
     "from the strong room door: the shelving with the gold bar case, the safe on the right"),
    ("storage", (7.2, -0.95, 9.25), (4.1, -1.5, 7.1), 75.0, "dark", "Storage",
     "from the foot of the basement stairs: the racking along the west wall, its north bay foot the hiding spot"),
    ("storage_locker", (5.2, -0.95, 8.6), (7.4, -1.6, 5.6), 75.0, "dark", "Storage",
     "towards the south wall: the staff locker and the crate stack"),
    ("utility", (8.1, -0.95, 10.3), (8.35, -2.0, 13.6), 75.0, "dark", "Utility",
     "the utility room towards the basement window: the pine crate under it"),
]


def render_sets(scene, rigs, materials, out, log, only=None):
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    set_shell(coll, materials)
    # the level's own intel sheets on the board, where the level ticket puts them (on the cork): review dressing
    sh = geo.Model("SET_IntelSheets", kind="architecture")
    for x0, x1, rows in ((1.95, 2.16, 9), (2.25, 2.46, 6)):
        sh.box(B(x0, 1.33, 13.8727), B(x1, 1.63, 13.873), "Paper_Label")
        for i in range(rows):
            yv = 1.585 - i * 0.026
            sh.box(B(x0 + 0.015, yv, 13.8724), B(x1 - 0.015 - 0.03 * (i % 3), yv + 0.0016, 13.8727), "Plastic_Dark")
        sh.box(B(x0 + 0.015, 1.60, 13.8724), B(x0 + 0.12, 1.612, 13.8727), "Plastic_Dark")
    X.finish(sh, coll, materials)
    day, night = L1.build_keys(scene, materials, [dict(name="West", x0=0.1, x1=3.25), dict(name="East", x0=6.75, x1=9.9)])
    L1.build_keys_boh(scene, day, night)
    work = bpy.data.collections.new("Key_Worklight")
    scene.collection.children.link(work)
    for name, p in WORKLIGHTS:
        L1._emitter(work, "Worklight " + name, (p[0] - 0.06, p[1] + 0.14, p[2] - 0.6), (p[0] + 0.06, p[1] + 0.199, p[2] + 0.6),
                    MAT.emissive("EMIT_Work_" + name.replace(" ", ""), "#F4F7FF", 8.0))
        R.light(scene, work, "Worklight Light " + name, "AREA", B(p[0], p[1] + 0.13, p[2]), B(p[0], p[1] - 3, p[2]),
                power=L1.BOH_DAY * 1.9, colour="#F4F7FF", size=1.2)
    work.hide_render = True
    torch_coll = bpy.data.collections.new("Torch")
    scene.collection.children.link(torch_coll)
    torch = R.light(scene, torch_coll, "Player Torch", "SPOT", (0, 0, 0), None, power=TORCH_W, colour="#FFF4E0", angle=40,
                    blend=0.9, radius=0.01)
    for rig in rigs:
        pose(rig, rest_state(rig))
        n, pos, yaw, _ = rig.place[0]
        place(rig, unity_matrix(pos, yaw))
        for p in rig.parts:
            p.obj.hide_render = p.hidden
    placed = others(materials, log)
    leds(rigs, materials, True)
    results = {"other_batches_placed": placed}
    for (name, cam, target, fov, band, wl, note) in SET_VIEWS:
        keys = ["day", "night"] + (["lit"] if wl else [])
        for k in keys:
            nm = f"set_{name}_{k}"
            if only and nm not in only and name not in only:
                continue
            L1.apply_key(scene, "day" if k == "lit" else k, day, night)
            work.hide_render = k != "lit"
            for o in work.objects:
                o.hide_render = not (k == "lit" and o.name.endswith(wl))
            torch.hide_render = k != "night"
            if k == "night":
                torch.location = Vector(B(*cam)) + Vector((0.06, 0.0, -0.12))
                R.look_at(torch, Vector(B(*target)))
            scene.view_settings.exposure = EXPOSURE[k]
            c = R.camera(scene, "Cam", B(*cam), B(*target), fov=fov)
            c.data.clip_start = 0.02
            path = os.path.join(out, nm + ".png")
            st = R.render(scene, path, log)
            bd = BANDS[band]["day" if k == "lit" else k] if k != "lit" else None
            results[nm] = {"file": nm + ".png",
                           "key": {"day": "L1 day (ART_BIBLE 5.3; review keys drylib.level_l1)",
                                   "night": "L1 night (5.2) with the player's torch",
                                   "lit": f"L1 day with the {wl} batten switched on (staff in the room; 5.3 keeps "
                                          "it off by day) - for legibility, not a 5.1 stand point"}[k],
                           "exposure_stops": EXPOSURE[k], "camera_unity": list(cam), "target_unity": list(target),
                           "fov_v_deg": fov, "player_torch_w": TORCH_W if k == "night" else 0.0, "note": note,
                           "stats": st, "band": bd,
                           "in_band": (bd[0] <= st["mean_log_luminance"] <= bd[1]) if bd else None}
    torch.hide_render = True
    return results


# ---------------------------------------------------------------- metadata

DECISIONS = [
    "Every model is a rig (drylib.rig): a root empty at the pivot (the plan centre of the builder box on its base) with "
    "one mesh per part; drawers, doors and the catch tray are their own parts with the pivot on the runner end or the "
    "hinge axis and a `motion` entry; render-only dressing (things standing on or in the furniture) is its own part, "
    "listed under `dressing`, outside the core footprint check.",
    "Office desk: beech-effect melamine (Wood_Beech) rather than the showroom's walnut veneer, so front and back of house "
    "read apart (ART_BIBLE pillar Hitman row: polished front, plainer back). The pedestal follows the builder's 0.6 m.",
    "Kitchen counter: no sink. The level puts the level 1 card and its lanyard (x 1.63 to 2.05) and the kettle's "
    "standby LED (x 2.3) on the worktop; a bowl would not fit beside them, and the staff room has no drain. It is a "
    "tea point: a 1000 mm base unit, two drawers over two doors, laminate worktop, kettle, mugs, a caddy.",
    "Workbench: a fitted two-pedestal bench at the box's 1900 x 700 x 900, with one jeweller's place in the middle "
    "(the routine stands at z 8.25, the box's centre), the work surface at 850 and a 50 mm surround to 900 (Durston "
    "practice), so the box's top is the surround, not the work surface. Stock benches are 945 to 1240 long and 960 to "
    "1010 high (level ticket on the height).",
    "Parts cabinet: the 32 small drawers are one mesh (Body); the two cupboard doors are parts. Split the drawers if "
    "gameplay ever searches them.",
    "Shelving: two models (1200 and 1600 long) of one design, galvanised boltless shelving with a bottom shelf at 80 mm "
    "added to the builder's four boards (0.45, 0.9, 1.35, 1.8, unchanged). The 0.9 m shelf carries nothing where the "
    "level puts the watch boxes and the gold case.",
    "Racking: light grey longspan, not orange-and-blue: one saturated colour at a time (pillar 3). Nothing stands on "
    "the floor under either bay: the north bay is the hiding spot and the south bay has no collider under its 1.2 m deck.",
    "Crate stack: Euro containers laid as a pinwheel, the only arrangement of 600 x 400 that fills the box's 1000 x 1000.",
    "Window crate: a sawn pine packing crate (the player stands on it to reach the window); the lid is worn where feet go.",
    "Staff locker: the builder's body box and leaf (0.72 x 1.92 x 0.03, 5 mm in front of the body, hinge east) kept "
    "exactly; the leaf is an overlay door on the body's front flange. Coat rail and hooks above 1.9 m so the hiding "
    "volume stays clear.",
    "Notice board: the rota and the closing checklist are the level's own sheets (IntelSubject, AlarmCodeNote); the board "
    "leaves their places free and pins them (Pins_Intel). Every other notice is invented text.",
    "Kettle and desk kit carry the two standby LEDs the level already places (LightingPass); each LED is its own part with "
    "one Emit_Red slot, as the batch 04 practicals.",
]

INTEGRATION = [
    "Placement: every model at `placements` (Unity position and yaw) as the visual of the builder piece named there; the "
    "builder boxes keep their colliders, the models get none (ModelPass rule). Rows for ModelPass: Office Desk (Top, "
    "Pedestal, Modesty Panel, End Panel), Kitchen Counter, Workbench, Parts Cabinet, Stock Shelves and Strong Room Shelves "
    "(Back, End South, End North, Board), Storage Shelves (Upright, Board), Storage Crates, Window Crate, Notice "
    "Board/Board; Staff Locker: the body boxes under the root, SM_Furn_Locker_Staff_A's Door part under 'Locker "
    "Door/Pivot' (its pivot is the Flap's hinge, Unity 6.76, -2.6, 5.88) replacing the Leaf renderer, so it turns with "
    "the gameplay door.",
    "Render-only models (no box): SM_Prop_Desk_Kit_A and SM_Prop_Bench_Kit_A at the desk's and the bench's placement, "
    "SM_Prop_Kettle_A at Unity (2.32, 0.9, 12.315) yaw 0.",
    "Practicals: SM_Prop_Kettle_A 'Kettle_Base_LED' and SM_Prop_Desk_Kit_A 'DeskKit_Monitor_LED' are the LEDs of "
    "LightingPass 'Standby LED Kettle' and 'Standby LED Monitor' (Practical.Kind.Standby): Practical.Show switches their "
    "renderer to Fittings.red; the level's own LED boxes can go (led_checks gives the offsets).",
    "Moving parts: drawers translate along their motion axis (Unity local +z of the model, i.e. out of the front); doors "
    "turn about Unity +y at their pivot within range_deg. None of them is wired to gameplay in this batch.",
    "Wear: the Wear vertex colour mask (R scuffs and chips, G hand polish, B dust) on every part, as batches 04, 05, 08. "
    "Paint_Enclosure_Grey, Steel_Painted and the plastics read it as their existing wear classes; the new classes "
    "Wood_Beech, Melamine_White, Laminate_Worktop, Chipboard, Wood_Pine, Cardboard, Cork take a grime response (darker, "
    "duller where the mask is high; polish is smoothness only) that the Unity package has to add to DryRun/Wear Lit "
    "(new `_WearGrime` mode, not built).",
]

LEVEL_TICKETS = [
    "Rota and Closing Checklist (JewellerBuilder.BuildRota, SecurityPass): the sheets stand at Unity z 13.855 to 13.865, "
    "5 to 15 mm in front of the board's frame (13.87) and 8 to 18 mm in front of the cork face (13.873 in the model): "
    "they float (lesson 6). Move both onto the cork: z 13.8727 to 13.873, x and y unchanged (the model pins their top "
    "corners there; the set shots show them there).",
    "Workbench height: stock jeweller's benches are 960 to 1010 mm high (Durston TB1920, Superior); the box is 900. The "
    "model's work surface is at 850 with the surround to 900. Raise the box to 0.95 to 1.0 m if the bench should match a "
    "stock bench (the jeweller's routine and the snapshot views do not depend on it).",
    "Office desk pedestal: the builder's Pedestal box is 0.6 m wide; stock pedestals are 400 to 430 mm. The model keeps "
    "0.6 m. Narrowing it would widen the knee-hole hiding spot (z 10.05 to 10.98 now).",
    "Kitchen Counter: no sink (decision above). If a sink is wanted, the key card and its lanyard move to the east end and "
    "the kettle LED with it.",
    "Staff locker leaf: the builder's leaf sits 5 mm in front of the body (z 5.865 to 5.895, body to 5.86); the model "
    "keeps it as an overlay door. A flush door would need the leaf at z 5.83 to 5.86 inside the body's front flange.",
    "Racking south bay: no collider under the 1.24 m deck (only the north bay is a hiding spot); the model leaves the "
    "floor clear. If dressing should stand there, add a box.",
    "Monitor and kettle LEDs: the level's LED boxes are replaced by the models' LED parts (offsets in led_checks).",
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
    set_names = set(argv[argv.index("--set") + 1].split(",")) if "--set" in argv else None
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
    MAT.build_security_details(materials)
    MB.build_boh(materials)
    MAT.set_emit_scale(materials, 0.5)
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    rigs = registry()
    for rig in rigs:
        RG.realize(rig, coll, materials)
        log(f"realized {rig.name}: {RG.tris([p.obj for p in rig.parts])} tris, {len(rig.parts)} parts")
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    os.makedirs(export_dir, exist_ok=True)
    metrics = {}
    for rig in rigs:
        pose(rig, rest_state(rig))
        place(rig, Matrix.Identity(4))
        fbx = RG.export_nested(rig, export_dir)
        trip = RG.roundtrip(rig, fbx, log)
        pose(rig, rest_state(rig))
        place(rig, Matrix.Identity(4))
        m = model_metrics(rig, fbx)
        if rig.lods and max(m["size_unity"]) >= 0.3:
            m["lods"] = [dict(d, fbx=os.path.relpath(d["fbx"], REPO).replace("\\", "/"))
                         for d in RG.export_lods_nested(rig, export_dir)]
        else:
            m["lods"] = "one LOD (under 0.3 m: ART_BIBLE 7, culled below 1 %)"
        m["fbx_round_trip"] = trip
        metrics[rig.name] = m
        fp = m.get("footprint", [])
        log(f"{rig.name}: {m['triangles']} / {m['budget']} tris, size {m['size_unity']}, open {m['open_edges']}, "
            f"elsewhere {m['open_edges_elsewhere']}, small {m['faces_under_0_01_mm2']}, footprint {[(f.get('core_max_deviation_mm'), f.get('beyond_footprint_mm')) for f in fp]}, "
            f"clear {[(c['box'][:24], c['clear']) for c in m['clearance']]}")
        hide_all([rig])
    by = {r.tag: r for r in rigs}
    extra = {"decisions": DECISIONS, "integration": INTEGRATION, "level_tickets": LEVEL_TICKETS,
             "exposure_fixed": {"day": EXPOSURE["day"], "night": EXPOSURE["night"]},
             "led_checks": {"kettle": led_check(by["Kettle"], ((2.3, 0.9, 12.38), (2.34, 0.92, 12.42))),
                            "monitor": led_check(by["DeskKit"], ((0.6, 0.75, 10.62), (0.64, 0.77, 10.66)))}}
    slots = sorted({s for m in metrics.values() for s in m["material_slots"]})
    extra["materials"] = MB.material_rows(slots)
    views = {}
    if not no_render:
        device = R.setup_cycles(scene, samples=96)
        log(f"cycles device {device}")
        studio_coll, cove, lights = RV.studio(scene, materials)
        clay, wire = review_materials()
        rcoll = bpy.data.collections.new("Review")
        scene.collection.children.link(rcoll)
        leds(rigs, materials, True)
        if not sets_only and not sheet_only:
            for rig in rigs:
                if only is None or rig.name in only:
                    scene.view_settings.exposure = 0.0
                    R.world(scene, "#9A9A9A", 0.35)
                    views[rig.name] = studio_views(scene, rigs, rig, out, log, cove, lights, materials, rcoll, clay, wire)
        if (only is None and not sets_only and not studio_only) or sheet_only:
            scene.view_settings.exposure = 0.0
            R.world(scene, "#9A9A9A", 0.45)
            extra["contact_sheet"] = contact_sheet(scene, rigs, metrics, materials, out, log, cove, lights)
        if (only is None and not studio_only and not sheet_only) or sets_only:
            studio_coll.hide_render = True
            extra["sets"] = render_sets(scene, rigs, materials, out, log, set_names)
    mpath = os.path.join(out, "metrics.json")
    if os.path.isfile(mpath) and (only or sets_only or studio_only or sheet_only):
        old = json.load(open(mpath, encoding="utf-8"))
        merged = old.get("views", {})
        merged.update(views)
        views = merged
        for k in ("contact_sheet", "sets"):
            if k in old and k not in extra:
                extra[k] = old[k]
            elif k in old and k == "sets" and set_names:
                o2 = old[k]
                o2.update(extra[k])
                extra[k] = o2
    RV.write_metrics(mpath, BATCH, round_no, metrics, views, extra)
    RV.write_metrics(os.path.join(export_dir, "metrics.json"), BATCH, round_no, metrics, {}, extra)
    for o in scene.objects:
        o.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"), compress=True)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


if __name__ == "__main__":
    main()
