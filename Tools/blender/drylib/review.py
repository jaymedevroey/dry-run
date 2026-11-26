"""Review output of a batch round: contact sheet, per-model studio and player-distance views, set shots, metrics.json.

Folder: Builds/art-review/<Batch>/round<N>/ (not in git). Every PNG gets a JPG copy (render.save_jpg).
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import render as R
from .materials import hex_lin


def _collection(scene, name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
    return c


def studio(scene, materials):
    """A cyclorama (floor curving into a back wall) and three area lights; repositioned per shot."""
    coll = _collection(scene, "Studio")
    bm = bmesh.new()
    prof = [(-30.0, 0.0), (0.0, 0.0)]
    for i in range(1, 9):
        t = math.radians(90 * i / 8)
        prof.append((3.0 * math.sin(t), 3.0 - 3.0 * math.cos(t)))
    prof.append((3.0, 20.0))
    rows = []
    for x in (-40.0, 40.0):
        rows.append([bm.verts.new((x, y, z)) for y, z in prof])
    for i in range(len(prof) - 1):
        f = bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        f.normal_update()
        if f.normal.z < 0 and i < 1:
            f.normal_flip()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new("Studio_Cove")
    bm.to_mesh(mesh)
    cove = bpy.data.objects.new("Studio_Cove", mesh)
    mesh.materials.append(materials["SET_Backdrop"])
    coll.objects.link(cove)
    key = R.light(scene, coll, "Studio Key", "AREA", (0, 0, 5), power=600, colour="#FFF4E8", size=2.5)
    fill = R.light(scene, coll, "Studio Fill", "AREA", (0, 0, 5), power=200, colour="#EAF0FF", size=4.0)
    rim = R.light(scene, coll, "Studio Rim", "AREA", (0, 0, 5), power=350, colour="#FFFFFF", size=2.0)
    return coll, cove, (key, fill, rim)


def _place_studio(cove, lights, centre, d, radius):
    """d: horizontal unit vector from the model towards the camera."""
    back = -d
    cove.location = (centre.x + back.x * (radius + 0.6), centre.y + back.y * (radius + 0.6), 0.0)
    cove.rotation_euler = (0.0, 0.0, math.atan2(-back.x, back.y))
    dist = max(3.0, radius * 2.2)
    scale = (dist / 4.0) ** 2
    key, fill, rim = lights

    def at(obj, yaw_deg, elev_deg, dd, power):
        yaw = math.radians(yaw_deg)
        v = Vector((d.x * math.cos(yaw) - d.y * math.sin(yaw), d.x * math.sin(yaw) + d.y * math.cos(yaw), 0))
        e = math.radians(elev_deg)
        obj.location = centre + Vector((v.x * math.cos(e) * dd, v.y * math.cos(e) * dd, math.sin(e) * dd))
        R.look_at(obj, centre)
        obj.data.energy = power * scale

    at(key, 45, 40, dist, 420)
    at(fill, -70, 20, dist * 1.2, 160)
    at(rim, 160, 50, dist, 420)


def _show_only(models, keep):
    for m in models:
        m.obj.hide_render = m is not keep


def _yaw(v, deg):
    a = math.radians(deg)
    return Vector((v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a), 0)).normalized()


def model_views(scene, models, out, log, cove, lights):
    views = {}
    aspect = scene.render.resolution_x / scene.render.resolution_y
    R.world(scene, "#9A9A9A", 0.35)
    scene.view_settings.exposure = 0.0
    for m in models:
        _show_only(models, m)
        mn, mx, _ = R.world_bounds([m.obj])
        centre = (mn + mx) / 2
        radius = (mx - mn).length / 2
        entry = {}
        # The front, then every other side that matters (the staff side of a case, the inside face of a door).
        for side, vec in [("", m.front)] + list(getattr(m, "sides", [])):
            tag = f"_{side}" if side else ""
            key = side or "front"
            f = Vector((vec.x, vec.y, 0)).normalized()
            # Three-quarter product view.
            d = _yaw(f, 35)
            e = math.radians(22)
            dist = R.fit_distance(radius, R.STUDIO_FOV, aspect)
            loc = centre + Vector((d.x * math.cos(e) * dist, d.y * math.cos(e) * dist, math.sin(e) * dist))
            cam = R.camera(scene, "Cam", loc, centre, fov=R.STUDIO_FOV)
            _place_studio(cove, lights, centre, d, radius)
            path = os.path.join(out, f"{m.name}{tag}_34.png")
            entry[f"{key}_three_quarter"] = {"file": os.path.basename(path), "framing": R.framing(scene, cam, [m.obj])}
            entry[f"{key}_three_quarter"]["stats"] = R.render(scene, path, log)
            # Player view: 2.5 m in front of that face, eye 1.65 m, Unity's 75 degree vertical field of view.
            reach = max(abs((mx - centre).dot(f)), abs((mn - centre).dot(f)))
            tz = m.close_target_z if m.close_target_z is not None else min(max(centre.z, 0.5), 1.2)
            face = Vector((centre.x, centre.y, tz)) + f * reach
            loc = face + f * R.REACH
            loc.z = R.EYE
            cam = R.camera(scene, "Cam", loc, face, fov=R.PLAYER_FOV)
            _place_studio(cove, lights, centre, f, radius)
            path = os.path.join(out, f"{m.name}{tag}_close.png")
            entry[f"{key}_player_2_5m"] = {"file": os.path.basename(path),
                                           "camera_local": [round(loc.x, 3), round(loc.y, 3), R.EYE],
                                           "framing": R.framing(scene, cam, [m.obj])}
            entry[f"{key}_player_2_5m"]["stats"] = R.render(scene, path, log)
        views[m.name] = entry
    for m in models:
        m.obj.hide_render = True
    return views


def _label(coll, name, text, loc, size, material):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "TOP"
    cu.materials.append(material)
    obj = bpy.data.objects.new(name, cu)
    obj.location = loc
    coll.objects.link(obj)
    return obj


def contact_sheet(scene, models, metrics, out, log, materials, cove, lights):
    coll = _collection(scene, "Contact")
    copies, labels = [], []
    row_limit, gap = 11.0, 0.9
    elev = math.radians(50)
    x = y = 0.0
    row_depth = 0.0
    # Tallest first: rows run towards the camera, so a short row never hides behind a tall one in front of it.
    order = sorted(models, key=lambda m: -(m.obj.dimensions.z))
    for m in order:
        rot = math.atan2(-1.0, 0.0) - math.atan2(m.front.y, m.front.x)
        o = bpy.data.objects.new(m.name + "_cs", m.obj.data)
        o.rotation_euler = (0, 0, rot)
        coll.objects.link(o)
        bpy.context.view_layer.update()
        mn, mx, _ = R.world_bounds([o])
        w, dpt = mx.x - mn.x, mx.y - mn.y
        if x > 0 and x + w > row_limit:
            x = 0.0
            y += row_depth + 0.55 + (mx.z - mn.z) / math.tan(elev)
            row_depth = 0.0
        o.location = (x - mn.x, -y - mx.y, 0.0)
        row_depth = max(row_depth, dpt)
        size = metrics[m.name]["bounds_unity"]["size"]
        text = f"{m.name}\n{size[0]:.3f} x {size[1]:.3f} x {size[2]:.3f} m\n{metrics[m.name]['triangles']} tris"
        labels.append(_label(coll, m.name + "_label", text, (x + w / 2, -y - mx.y + mn.y - 0.12, 0.002), 0.11,
                             materials["SET_Label"]))
        copies.append(o)
        x += max(w + gap, 1.6)    # small devices: room for their label (batch 2)
    bpy.context.view_layer.update()
    mn, mx, pts = R.world_bounds(copies + labels)
    centre = (mn + mx) / 2
    e = elev
    fwd = Vector((0, math.cos(e), -math.sin(e)))
    up = Vector((0, math.sin(e), math.cos(e)))
    right = Vector((1, 0, 0))
    us = [(p - centre).dot(up) for p in pts]
    rs = [(p - centre).dot(right) for p in pts]
    aspect = scene.render.resolution_x / scene.render.resolution_y
    centre = centre + up * (max(us) + min(us)) / 2 + right * (max(rs) + min(rs)) / 2
    scale = max(max(us) - min(us), (max(rs) - min(rs)) / aspect) * 1.08
    cam = R.camera(scene, "Cam", centre - fwd * 40, centre, ortho=scale)
    for m in models:
        m.obj.hide_render = True
    cove.location = (centre.x, mx.y + 1.5, 0)
    cove.rotation_euler = (0, 0, 0)
    key, fill, rim = lights
    for obj, off, p in ((key, Vector((-4, -9, 9)), 2600), (fill, Vector((7, -8, 4)), 900), (rim, Vector((0, 8, 8)), 1200)):
        obj.location = centre + off
        R.look_at(obj, centre)
        obj.data.energy = p
        obj.data.size = 6.0
    R.world(scene, "#9A9A9A", 0.45)
    path = os.path.join(out, "contact_sheet.png")
    stats = R.render(scene, path, log)
    coll.hide_render = True
    return {"file": "contact_sheet.png", "stats": stats, "framing": R.framing(scene, cam, copies)}


def write_metrics(path, batch, round_no, metrics, views, extra):
    data = {"batch": batch, "round": round_no, "units": "metres, Unity axes (x east, y up, z north)",
            "models": metrics, "views": views}
    data.update(extra)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
