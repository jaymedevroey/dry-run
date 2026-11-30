"""Batch22 review set (render only, never exported): stand-in neighbours from L1_block.json so the works do not
float, the concept camera, the three eye points, the overcast day key and the night key."""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import rw_common as C
from drylib import materials as MAT
from drylib import render as R


def _mat(name, hexc, rough=0.6, emit=None):
    m, nt, bsdf, out = MAT._new("CTX_" + name)
    bsdf.inputs["Base Color"].default_value = MAT.hex_lin(hexc)
    bsdf.inputs["Roughness"].default_value = rough
    if emit:
        bsdf.inputs["Emission Color"].default_value = MAT.hex_lin(emit[0])
        bsdf.inputs["Emission Strength"].default_value = emit[1]
    return m


def _obj(coll, name, bm, mats):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _prism(bm, pts, y0, y1, mi=0):
    """pts (x, z) level, extruded from level y0 to y1."""
    lo = [bm.verts.new((x, z, y0)) for x, z in pts]
    hi = [bm.verts.new((x, z, y1)) for x, z in pts]
    fs = [bm.faces.new(list(reversed(lo))), bm.faces.new(hi)]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        fs.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    for f in fs:
        f.material_index = mi
    return fs


def build(scene):
    coll = bpy.data.collections.new("Context")
    scene.collection.children.link(coll)
    M = {k: _mat(k, *v) for k, v in {
        "asphalt": ("#38393B", 0.35), "flag": ("#8A8378", 0.45), "stone": ("#6E675C", 0.8), "water": ("#20262A", 0.04),
        "brick": ("#7C4A3B", 0.8), "render": ("#C9C0AE", 0.8), "stone_pale": ("#B2A893", 0.8), "slate": ("#3B3F44", 0.45),
        "iron": ("#1E1F21", 0.5), "glass": ("#1B1E22", 0.08), "car": ("#2E3134", 0.3), "tree": ("#5E5232", 0.9),
        "shop": ("#2B3236", 0.5)}.items()}
    lit = _mat("glass_lit", "#FFD9A0", 0.3, ("#FFC58A", 6.0))
    lamp = _mat("lamp", "#FFE2B8", 0.3, ("#FFC58A", 30.0))
    mats = list(M.values()) + [lit, lamp]
    idx = {m.name[4:]: i for i, m in enumerate(mats)}
    bm = bmesh.new()
    for g in C.BLOCK["ground"]:
        if g["id"] == "G14":
            continue
        kind = "water" if g["y"] <= -2.0 else ("flag" if g["y"] >= 0.0 or g["id"] in ("G18", "G19") else "asphalt")
        _prism(bm, g["polygon"], g["y"] - 0.3, g["y"], idx[kind])
    # canal beyond G14 to the north, quay walls, far-bank towpath
    _prism(bm, [(-24.0, 58.0), (-11.2, 58.0), (-11.2, 80.0), (-24.0, 80.0)], -2.5, -2.2, idx["water"])
    _prism(bm, [(-11.7, -15.6), (-11.2, -15.6), (-11.2, 58.0), (-11.7, 58.0)], -2.4, 0.0, idx["stone"])
    _prism(bm, [(-11.7, -16.1), (15.14, -16.1), (15.14, -15.6), (-11.7, -15.6)], -2.4, 0.0, idx["stone"])
    _prism(bm, [(-24.5, -27.0), (-24.0, -27.0), (-24.0, 58.0), (-24.5, 58.0)], -2.4, -1.5, idx["stone"])
    _prism(bm, [(-40.0, 50.0), (12.0, 50.0), (12.0, 90.0), (-40.0, 90.0)], -0.4, -0.15, idx["asphalt"])
    _prism(bm, [(-11.2, 17.5), (-11.2, 50.0), (-11.0, 50.0), (-11.0, 17.5)], -0.01, 0.0, idx["flag"])
    # railing on the quay edge (ends at the barrier line)
    for z in [-15.4 + 2.3 * i for i in range(15)]:
        if z > 17.6:
            break
        _prism(bm, [(-11.04, z - 0.04), (-10.96, z - 0.04), (-10.96, z + 0.04), (-11.04, z + 0.04)], 0.0, 1.1, idx["iron"])
    for y in (0.55, 1.05):
        _prism(bm, [(-11.02, -15.4), (-10.98, -15.4), (-10.98, 17.5), (-11.02, 17.5)], y - 0.02, y + 0.02, idx["iron"])
    # street lamps and the saloon
    for lid in ("P01", "P02"):
        x, _, z = C.PROPS[lid]["pos"]
        _prism(bm, [(x - 0.07, z - 0.07), (x + 0.07, z - 0.07), (x + 0.07, z + 0.07), (x - 0.07, z + 0.07)], 0.0, 3.6, idx["iron"])
        _prism(bm, [(x - 0.16, z - 0.16), (x + 0.16, z - 0.16), (x + 0.16, z + 0.16), (x - 0.16, z + 0.16)], 3.6, 4.05, idx["lamp"])
    for v in C.BLOCK["vehicles"]:
        x, y, z = v["pos"]
        w, h, l = v["size"]
        t = math.radians(v["yaw"])
        cs, sn = math.cos(t), math.sin(t)
        pts = [(x + a * cs + b * sn, z - a * sn + b * cs) for a, b in ((-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2))]
        _prism(bm, pts, y + 0.15, y + h * 0.6, idx["car"])
        pts2 = [(x + a * cs + b * sn, z - a * sn + b * cs) for a, b in ((-w / 2.4, -l / 4), (w / 2.4, -l / 4), (w / 2.4, l / 5), (-w / 2.4, l / 5))]
        _prism(bm, pts2, y + h * 0.6, y + h, idx["glass"])
    _obj(coll, "CTX_Ground", bm, mats)
    # buildings: convex hull of footprint, eaves and ridge, coloured by their name
    rnd = random.Random(5)
    for b in C.BLOCK["buildings"]:
        if b["id"] in ("B15", "B16"):
            continue
        fp = b["footprint"]
        bm = bmesh.new()
        base, ev, rg = b.get("base_y", 0.0), b["eaves"], b.get("ridge", b["eaves"])
        pts = [(x, z, base) for x, z in fp] + [(x, z, ev) for x, z in fp]
        roof = b["roof"]
        if rg > ev + 0.05:
            if "ridge" in roof:
                (a, c), (e, f) = roof["ridge"]
                pts += [(a, c, rg), (e, f, rg)]
            elif len(fp) == 4:
                pts += [((fp[0][0] + fp[3][0]) / 2, (fp[0][1] + fp[3][1]) / 2, rg),
                        ((fp[1][0] + fp[2][0]) / 2, (fp[1][1] + fp[2][1]) / 2, rg)]
        vs = [bm.verts.new(p) for p in pts]
        bmesh.ops.convex_hull(bm, input=vs)
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)
        name = b["name"].lower()
        wall = "render" if ("render" in name or "pale" in name or "cafe" in name) else ("stone_pale" if "stone" in name else "brick")
        for f in bm.faces:
            f.material_index = idx["slate"] if f.normal.z > 0.3 else idx[wall]
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        # windows on the street fronts of the terrace (B05 to B12): dark glass, some lit at night
        if b["id"] in ("B05", "B06", "B07", "B08", "B09", "B10", "B11", "B12"):
            (x0, z0), (x1, z1) = fp[0], fp[1]
            L = math.hypot(x1 - x0, z1 - z0)
            ux, uz = (x1 - x0) / L, (z1 - z0) / L
            nx, nz = -uz, ux
            for k, (s, y0, y1, w) in enumerate(((0.3, 3.0, 4.3, 0.9), (0.72, 3.0, 4.3, 0.9), (0.35, 0.6, 2.4, 1.6), (0.78, 0.0, 2.1, 1.0))):
                if y1 > ev - 0.3:
                    y1 = ev - 0.5
                cx, cz = x0 + ux * L * s, z0 + uz * L * s
                q = [(cx - ux * w / 2 - nx * 0.06, cz - uz * w / 2 - nz * 0.06), (cx + ux * w / 2 - nx * 0.06, cz + uz * w / 2 - nz * 0.06),
                     (cx + ux * w / 2 + nx * 0.02, cz + uz * w / 2 + nz * 0.02), (cx - ux * w / 2 + nx * 0.02, cz - uz * w / 2 + nz * 0.02)]
                m_ = "glass_lit" if rnd.random() < 0.45 else ("shop" if y0 < 0.1 else "glass")
                _prism(bm, q, y0, y1, idx[m_])
        o = _obj(coll, "CTX_" + b["id"], bm, mats)
        o["far_bank"] = "view_" in b["source"] and "concept_01" not in b["source"]
    return coll, lit


def keys(scene):
    day = bpy.data.collections.new("Key_Day")
    night = bpy.data.collections.new("Key_Night")
    scene.collection.children.link(day)
    scene.collection.children.link(night)
    R.light(scene, day, "Sun Overcast", "SUN", (0, 0, 0), Vector((0.229, -0.629, -0.743)), power=1.6, colour="#F3EDE2", angle=25)
    R.light(scene, night, "Moon Fill", "SUN", (0, 0, 0), Vector((0.43, 0.6, -0.79)), power=0.03, colour="#6E86B8", angle=5)
    for lid in ("P01", "P02"):
        x, _, z = C.PROPS[lid]["pos"]
        R.light(scene, night, "Lamp " + lid, "POINT", (x, z, 3.85), power=260, colour="#FFC58A", radius=0.12)
    for lid in ("P06", "P03"):
        x, y, z = C.PROPS[lid]["pos"]
        R.light(scene, night, "Wall lamp " + lid, "POINT", (x, z, y), power=50, colour="#FFC58A", radius=0.08)
    return day, night


def apply_key(scene, day, night, phase, lit_mat):
    day.hide_render = phase != "day"
    night.hide_render = phase != "night"
    bsdf = lit_mat.node_tree.nodes.get("Principled BSDF")
    if phase == "day":
        R.world(scene, "#9EADBD", 1.25)
        bsdf.inputs["Emission Strength"].default_value = 0.0
    else:
        R.world(scene, "#151A26", 0.12)
        bsdf.inputs["Emission Strength"].default_value = 6.0
    for m in bpy.data.materials:
        if m.name == "CTX_lamp":
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 30.0 if phase == "night" else 0.0


# ---------------------------------------------------------------- cameras

def concept_camera(scene, name, crop=None, width=1280):
    """The concept image camera (JSON camera); crop = (x, y, w, h) in concept pixels renders exactly that window."""
    cam = C.BLOCK["camera"]
    yaw, pitch = math.radians(cam["yaw_deg"]), math.radians(cam["pitch_deg"])
    sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)
    f = (sy * cp, -sp, cy * cp)
    r = (cy, 0.0, -sy)
    fb, rb = Vector((f[0], f[2], f[1])), Vector((r[0], r[2], r[1]))
    ub = rb.cross(fb)
    rot = Matrix((rb, ub, -fb)).transposed()
    o = bpy.data.objects.get(name) or bpy.data.objects.new(name, bpy.data.cameras.new(name))
    if o.name not in scene.collection.objects:
        scene.collection.objects.link(o)
    o.matrix_world = Matrix.Translation(C.to_b(cam["pos"])) @ rot.to_4x4()
    d = o.data
    d.sensor_fit = "HORIZONTAL"
    d.clip_start, d.clip_end = 0.5, 600
    W, H = cam["width"], cam["height"]
    x, y, w, h = crop or (0, 0, W, H)
    d.angle_x = 2 * math.atan((w / 2) / cam["focal_px"])
    big = max(w, h)
    d.shift_x = ((x + w / 2) - cam["cx"]) / big
    d.shift_y = (cam["cy"] - (y + h / 2)) / big
    res = (width, int(round(width * h / w)))
    return o, res


def eye_camera(scene, name, pos, target):
    o = R.camera(scene, name, C.to_b(pos), C.to_b(target), fov=R.PLAYER_FOV)
    o.data.clip_start = 0.05
    return o, (1280, 720)


EYES = {
    "eye_pavement": ((-3.0, 1.65, 14.5), (-3.0, 0.9, 30.0)),
    "eye_cafe": ((-1.8, 1.65, 10.5), (-11.5, 0.6, 20.2)),
    "eye_shelter": ((-10.1, 1.65, -7.5), (-6.4, 1.0, 25.0)),
}
CROP = (0, 250, 1000, 700)
EYES.update({"close_barrier": ((-5.6, 1.65, 15.9), (-6.6, 0.5, 18.0)),
             "close_excavator": ((-6.0, 1.65, 26.0), (0.0, 1.2, 32.0))})