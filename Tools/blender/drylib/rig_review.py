"""Review views for assemblies (rig.py): orthographic elevations with a scale bar, three-quarter view, first-person
views from the aiming eye, a close detail, an exploded view with part names, a common-scale contact sheet and a bench
shot. Every PNG gets a JPG copy (render.render). Additive to review.py; uses its studio cove.
"""

import math
import os

import bpy
from mathutils import Matrix, Vector

from . import render as R
from . import review as RV
from .rig import Solid, _to_object

LABEL_DARK = "SET_Label"
LIGHT_SCALE = 0.55          # with WORLD_STRENGTH: the ambient lights weapon and backdrop alike, so black reads black
WORLD_STRENGTH = 1.2
LABEL_LIGHT = "SET_Plaster"


def _coll(scene, name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
    return c


def text_obj(coll, name, body, size, materials, mat=LABEL_DARK, align="CENTER", valign="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = valign
    cu.extrude = 0.0002
    cu.materials.append(materials[mat])
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    return ob


def face_camera(ob, right, up, loc):
    r, u = Vector(right).normalized(), Vector(up).normalized()
    n = r.cross(u)
    ob.matrix_world = Matrix(((r.x, u.x, n.x, loc[0]), (r.y, u.y, n.y, loc[1]), (r.z, u.z, n.z, loc[2]),
                              (0, 0, 0, 1)))


def scale_bar(coll, materials, origin, right, up, name="ScaleBar", length=0.1, h=0.004):
    """A 100 mm bar in 10 mm cells, alternating dark and light, with end ticks and a '100 mm' label."""
    s = Solid(name)
    r, u = Vector(right).normalized(), Vector(up).normalized()
    n = r.cross(u)
    o = Vector(origin)
    for i in range(10):
        slot = LABEL_DARK if i % 2 == 0 else LABEL_LIGHT
        a = o + r * (length * i / 10)
        b = o + r * (length * (i + 1) / 10) + u * h + n * 0.001
        corners = [a, b]
        mn = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
        mx = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
        for k in range(3):
            if mx[k] - mn[k] < 1e-5:
                mx[k] = mn[k] + 0.0005
        s.box(tuple(mn), tuple(mx), slot)
    for t in (0.0, length):
        a = o + r * (t - 0.0004) - u * 0.002
        b = o + r * (t + 0.0004) + u * (h + 0.002) + n * 0.0012
        mn = Vector((min(a.x, b.x), min(a.y, b.y), min(a.z, b.z)))
        mx = Vector((max(a.x, b.x), max(a.y, b.y), max(a.z, b.z)))
        for k in range(3):
            if mx[k] - mn[k] < 1e-5:
                mx[k] = mn[k] + 0.0005
        s.box(tuple(mn), tuple(mx), LABEL_DARK)
    ob = _to_object(s, coll, materials, name)
    lab = text_obj(coll, name + "_label", "100 mm", 0.009, materials)
    face_camera(lab, r, u, o + r * (length / 2) - u * 0.008 + n * 0.001)
    return [ob, lab]


def lights_for(scene, coll):
    """Weapon studio: large soft key, fill, rim and an overhead strip that draws a highlight along slides and
    barrels (a metal object shows its shape through what it reflects)."""
    out = {}
    for name, size in (("W Key", 1.6), ("W Fill", 2.4), ("W Rim", 1.2), ("W Top", 1.0)):
        ob = bpy.data.objects.get(name)
        if ob is None:
            ob = R.light(scene, coll, name, "AREA", (0, 0, 2), power=100, size=size)
            ob.data.shape = "RECTANGLE"
            ob.data.size = size
            ob.data.size_y = size * (0.25 if name == "W Top" else 1.0)
        out[name] = ob
    return out


def place_lights(L, centre, d, dist=1.6, k=1.0):
    """d: horizontal unit vector from the object towards the camera."""
    def at(ob, yaw, elev, dd, power):
        a = math.radians(yaw)
        v = Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), 0))
        e = math.radians(elev)
        ob.location = centre + Vector((v.x * math.cos(e) * dd, v.y * math.cos(e) * dd, math.sin(e) * dd))
        R.look_at(ob, centre)
        ob.data.energy = power * k * LIGHT_SCALE
    # Dark finishes (blued steel, black polymer) read by their edges: the key and fill sit well off the mirror
    # direction of the faces turned to the camera, the top strip draws a line along the slide's upper chamfers.
    at(L["W Key"], 72, 52, dist, 300)
    at(L["W Fill"], -85, 12, dist * 1.3, 60)
    at(L["W Rim"], 160, 35, dist, 300)
    at(L["W Top"], 0, 86, dist * 0.8, 160)


def place_cove(cove, centre, d, floor_z, back=0.9):
    b = -Vector((d.x, d.y, 0)).normalized()
    cove.location = (centre.x + b.x * back, centre.y + b.y * back, floor_z)
    cove.rotation_euler = (0.0, 0.0, math.atan2(-b.x, b.y))


def elevation(scene, asm, side, path, log, materials, cove, L, alts=(), hidden=(), label=None, margin=1.12):
    """Orthographic side elevation. side 'right' looks from +X, 'left' from -X; a 100 mm scale bar under the weapon's
    rear end, the label over it."""
    coll = _coll(scene, "Annot")
    mn, mx = asm.bounds()
    centre = (mn + mx) / 2
    s = 1 if side == "right" else -1
    d = Vector((s, 0, 0))
    right = Vector((0, s, 0))
    up = Vector((0, 0, 1))
    length = mx.y - mn.y
    ts = min(max(length * 0.05, 0.007), 0.03)
    xs = mx.x + 0.01 if s > 0 else mn.x - 0.01
    rear = mn.y if s > 0 else mx.y
    annot = scale_bar(coll, materials, Vector((xs, rear, mn.z - 0.03)), right, up, name=f"{asm.key}_bar_{side}")
    top = mx.z
    if label:
        t = text_obj(coll, f"{asm.key}_lab_{side}", label, ts, materials, align="LEFT", valign="BOTTOM")
        face_camera(t, right, up, Vector((xs, rear, mx.z + ts * 0.8)))
        annot.append(t)
        top = mx.z + ts * 2.0
    aspect = scene.render.resolution_x / scene.render.resolution_y
    lo = mn.z - 0.05
    hgt = top - lo
    wid = length
    scale = max(hgt, wid / aspect) * margin
    cz = (top + lo) / 2
    cam = R.camera(scene, "Cam", (centre.x + s * 3.0, centre.y, cz), (centre.x, centre.y, cz), ortho=scale)
    place_cove(cove, centre, d, mn.z - 0.5, back=1.2)
    place_lights(L, centre, d)
    st = R.render(scene, path, log)
    for o in annot:
        o.hide_render = True
    return {"file": os.path.basename(path), "stats": st, "ortho_height_m": round(scale, 4)}


def three_quarter(scene, asm, path, log, cove, L, yaw=35.0, elev=20.0, fov=24.0):
    mn, mx = asm.bounds()
    centre = (mn + mx) / 2
    radius = (mx - mn).length / 2
    d = Vector((math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0))
    aspect = scene.render.resolution_x / scene.render.resolution_y
    dist = R.fit_distance(radius, fov, aspect) * 0.92
    e = math.radians(elev)
    loc = centre + Vector((d.x * math.cos(e) * dist, d.y * math.cos(e) * dist, math.sin(e) * dist))
    cam = R.camera(scene, "Cam", loc, centre, fov=fov)
    place_cove(cove, centre, d, mn.z - 0.3, back=0.8)
    place_lights(L, centre, d)
    st = R.render(scene, path, log)
    return {"file": os.path.basename(path), "stats": st, "framing": R.framing(scene, cam, asm.objects())}


def first_person(scene, asm, path, log, cove, L, eye, hip=None):
    """Camera at the aiming eye looking along +Y (Unity's 75 degree vertical field of view); no hands. hip: the
    weapon's offset from the aimed position (dx, dy, dz in metres, yaw, pitch, roll in degrees)."""
    if hip:
        dx, dy, dz, yaw, pitch, roll = hip
        rot = (Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X")
               @ Matrix.Rotation(math.radians(roll), 4, "Y"))
        asm.root.matrix_world = Matrix.Translation(eye + Vector((dx, dy, dz))) @ rot @ Matrix.Translation(-eye)
    else:
        asm.root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    cam = R.camera(scene, "Cam", eye, eye + Vector((0, 1, 0)), fov=R.PLAYER_FOV)
    cam.data.clip_start = 0.01
    place_cove(cove, eye + Vector((0, 2.2, 0)), Vector((0, -1, 0)), eye.z - 1.4, back=1.6)
    place_lights(L, eye + Vector((0, 0.35, -0.08)), Vector((0.3, -1, 0)).normalized(), dist=1.2, k=1.0)
    st = R.render(scene, path, log)
    asm.root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    return {"file": os.path.basename(path), "stats": st, "eye_unity": [round(eye.x, 4), round(eye.z, 4),
                                                                         round(eye.y, 4)], "hip_offset": hip}


def detail(scene, asm, path, log, cove, L, target, view, width=0.25, fov=24.0):
    """A close view framing `width` metres (horizontal) round target, seen from direction `view` (towards camera)."""
    v = Vector(view).normalized()
    aspect = scene.render.resolution_x / scene.render.resolution_y
    fov_h = 2 * math.atan(math.tan(math.radians(fov) / 2) * aspect)
    dist = (width / 2) / math.tan(fov_h / 2)
    loc = Vector(target) + v * dist
    cam = R.camera(scene, "Cam", loc, target, fov=fov)
    cam.data.clip_start = 0.01
    mn, _ = asm.bounds()
    place_cove(cove, Vector(target), Vector((v.x, v.y, 0)).normalized() if abs(v.z) < 0.95 else Vector((0, -1, 0)),
               mn.z - 0.3, back=0.8)
    place_lights(L, Vector(target), Vector((v.x, v.y, 0)).normalized() if abs(v.z) < 0.95 else Vector((0, -1, 0)),
                 dist=1.0, k=0.6)
    st = R.render(scene, path, log)
    return {"file": os.path.basename(path), "stats": st, "width_m": width}


def exploded(scene, asm, path, log, materials, cove, L, names, side="right"):
    """Orthographic exploded view (rig.Assembly.pose(explode=1)) with every part's name under it."""
    coll = _coll(scene, "Annot")
    asm.pose(explode=1.0)
    mn, mx = asm.bounds()
    centre = (mn + mx) / 2
    s = 1 if side == "right" else -1
    right, up = Vector((0, s, 0)), Vector((0, 0, 1))
    labels = []
    xs = mx.x + 0.02
    ts = min(max((mx.y - mn.y) * 0.04, 0.0075), 0.026)
    for p in asm.parts.values():
        if p.obj.hide_render:
            continue
        vs = [p.obj.matrix_world @ v.co for v in p.obj.data.vertices]
        pmn = Vector((min(q.x for q in vs), min(q.y for q in vs), min(q.z for q in vs)))
        pmx = Vector((max(q.x for q in vs), max(q.y for q in vs), max(q.z for q in vs)))
        at = Vector((xs, pmx.y + ts * 0.6, (pmn.z + pmx.z) / 2))
        t = text_obj(coll, f"{asm.key}_x_{p.part}", names.get(p.part, p.part), ts, materials, align="LEFT")
        face_camera(t, right, up, at)
        labels.append(t)
        mx.y = max(mx.y, pmx.y + ts * 0.6 + ts * 0.62 * len(names.get(p.part, p.part)))
    bar = scale_bar(coll, materials, Vector((xs, mn.y, mn.z - 0.045)), right, up, name=f"{asm.key}_bar_x")
    aspect = scene.render.resolution_x / scene.render.resolution_y
    lo = mn.z - 0.06
    hgt = mx.z - lo
    scale = max(hgt, (mx.y - mn.y) / aspect) * 1.12
    cz = (mx.z + lo) / 2
    R.camera(scene, "Cam", (centre.x + 3.0, centre.y, cz), (centre.x, centre.y, cz), ortho=scale)
    place_cove(cove, centre, Vector((1, 0, 0)), mn.z - 0.6, back=1.2)
    place_lights(L, centre, Vector((1, 0, 0)))
    st = R.render(scene, path, log)
    for o in labels + bar:
        o.hide_render = True
    asm.pose()
    return {"file": os.path.basename(path), "stats": st}
