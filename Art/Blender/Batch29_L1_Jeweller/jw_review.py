"""Review set for Batch29 (never exported): the streets, yard and canal from the JSON's ground polygons, the
neighbours as roofed prisms on their footprints, stand-ins for the yard's air conditioning units, bins and fire
escape, the showroom display, the lit rooms behind the windows; the concept camera, eye cameras, day and night
lighting, the side-by-side."""

import math
import os

import bpy
from mathutils import Matrix, Vector

from drylib import kit_l1 as K
from drylib import render as R
from drylib import shapes as SH
import jwlib as J

MINE = {"B01", "B02", "B03", "B16", "B17", "B18", "B19", "B20", "B21", "B22"}   # far bank: other zones
WALL = {"B04": "Brick_RedBrown", "B05": "Render_White", "B06": "Brick_RedBrown", "B07": "Brick_RedBrown",
        "B08": "Stone_Dressed", "B09": "Render_White", "B10": "Brick_RedBrown", "B11": "Render_White",
        "B12": "Brick_RedBrown", "B13": "Render_White", "B14": "Brick_RedBrown", "B15": "Brick_RedBrown",
        "B22": "Stone_Quay"}
GROUND = {"G13": "Concrete_Slab", "G15": "Water_Canal", "G16": "Water_Canal", "G20": "Water_Canal",
          "G09": "Stone_Flag", "G10": "Stone_Flag", "G11": "Stone_Flag", "G12": "Stone_Flag", "G18": "Stone_Flag",
          "G19": "Stone_Flag"}


def _ridge(fp):
    k = 0 if (Vector(fp[1]) - Vector(fp[0])).length < (Vector(fp[2]) - Vector(fp[1])).length else 1
    r0 = (Vector(fp[k]) + Vector(fp[k + 1])) / 2
    r1 = (Vector(fp[(k + 2) % 4]) + Vector(fp[(k + 3) % 4])) / 2
    return r0, r1


def _closest(r0, r1, p):
    d = r1 - r0
    t = max(0.0, min(1.0, (Vector(p) - r0).dot(d) / d.length_squared))
    return r0 + d * t


def neighbours(s, data):
    for b in data["buildings"]:
        if b["id"] in MINE:
            continue
        fp = [tuple(p) for p in b["footprint"]]
        if J.area2(fp) < 0:
            fp = fp[::-1]
        base = b.get("base_y", 0.0) or 0.0
        slot = WALL.get(b["id"], "Brick_RedBrown")
        J.prism(s, fp, base - 2.5, b["eaves"], slot)
        if b["ridge"] > b["eaves"] + 0.01 and len(fp) == 4:
            r0, r1 = _ridge(fp)
            if b["roof"].get("ridge"):
                r0, r1 = Vector(b["roof"]["ridge"][0]), Vector(b["roof"]["ridge"][1])
            for i in range(4):
                p, q = fp[i], fp[(i + 1) % 4]
                Rp, Rq = _closest(r0, r1, p), _closest(r0, r1, q)
                pts = [(p[0], p[1], b["eaves"]), (q[0], q[1], b["eaves"]), (Rq.x, Rq.y, b["ridge"])]
                if (Rp - Rq).length > 1e-4:
                    pts.append((Rp.x, Rp.y, b["ridge"]))
                if abs(J.newell(pts).z) < 1e-6:
                    J.prism(s, [(p[0], p[1]), (q[0], q[1]), (Rq.x + 0.001, Rq.y + 0.001)], b["eaves"], b["ridge"],
                            slot)
                    continue
                J.slab(s, pts, 0.05, "Slate_Roof")
            for c in b["roof"].get("chimneys", []) or []:
                x, y = c["pos"]
                K.chimney(s, x, y, b["eaves"], c.get("top", b["ridge"] + 1.0), width=c["size"][0],
                          depth=c["size"][2], pots=max(2, min(6, c.get("pots", 2))) if c.get("pots", 2) in (2, 3, 4, 6)
                          else 2)


def ground(s, data):
    for g in data["ground"]:
        poly = [tuple(p) for p in g["polygon"]]
        clean = []
        for p in poly:
            if not clean or (Vector(p) - Vector(clean[-1])).length > 1e-4:
                clean.append(p)
        if (Vector(clean[0]) - Vector(clean[-1])).length < 1e-4:
            clean.pop()
        if len(clean) < 3:
            continue
        slot = GROUND.get(g["id"], "Asphalt")
        y = g["y"]
        J.prism(s, clean, y - 0.4, y, slot)
    # quay walls under the walkways' edge and the far bank
    J.prism(s, [(-11.2, -15.6), (15.14, -15.6), (15.14, -15.9), (-11.4, -15.9)], -2.6, 0.0, "Stone_Quay")
    J.prism(s, [(-11.2, -15.6), (-11.2, 17.5), (-11.5, 17.5), (-11.5, -15.6)], -2.6, 0.0, "Stone_Quay")
    J.prism(s, [(-12.0, -14.9), (-11.25, -14.9), (-11.25, -15.6), (-12.0, -15.6)], -0.4, 0.0, "Stone_Flag") if False \
        else None
    for x in range(-11, 15, 2):                                                  # railing along the south arm
        s.box((x + 0.0, -15.42, 0.0), (x + 0.05, -15.37, 1.1), "Cast_Iron_Black")
    s.box((-11.0, -15.42, 1.06), (15.0, -15.37, 1.1), "Cast_Iron_Black")
    s.box((-11.0, -15.42, 0.55), (15.0, -15.38, 0.57), "Cast_Iron_Black")
    # kerbs along the pavements
    for (a, b) in (((-3.8, -3.6), (17.5, -3.6)), ((-3.8, -3.6), (-3.8, 17.5))):
        if a[1] == b[1]:
            s.box((a[0], a[1] - 0.15, -0.14), (b[0], a[1], 0.0), "Granite_Kerb")
        else:
            s.box((a[0] - 0.15, a[1], -0.14), (a[0], b[1], 0.0), "Granite_Kerb")


def yard(s, data):
    pr = {p["id"]: p for p in data["props"]}
    for pid, slot in (("P31", "SET_Prop"), ("P32", "SET_Prop"), ("P33", "SET_Prop"), ("P37", "Foliage_Green"),
                      ("P38", "SET_Dark")):
        p = pr[pid]
        x, y, z = p["pos"]
        sx, sy, sz = p["size"]
        s.box((x - sx / 2, z - sz / 2, y), (x + sx / 2, z + sz / 2, y + sy), slot, bevel=0.01)
    # fire escape: stair slab, landing (x 9.1 to 12.8, z 4.8 to 6.0 at 3.2), balustrades, gate and cage panel
    J.slab(s, [(11.9, 1.0, 0.0), (12.7, 1.0, 0.0), (12.7, 4.8, 3.2), (11.9, 4.8, 3.2)], 0.12, "Cast_Iron_Black")
    s.box((9.1, 4.8, 3.12), (12.8, 6.0, 3.2), "Cast_Iron_Black")
    s.box((9.1, 4.8, 3.2), (11.9, 4.84, 4.25), "Cast_Iron_Black") if False else None
    for x in [9.1 + 0.3 * i for i in range(10)]:
        s.box((x, 4.8, 3.2), (x + 0.02, 4.82, 4.25), "Cast_Iron_Black")
    s.box((9.1, 4.79, 4.23), (11.9, 4.83, 4.27), "Cast_Iron_Black")
    s.box((9.08, 4.8, 3.2), (9.12, 6.0, 4.27), "Cast_Iron_Black")
    for i in range(14):
        zz = 1.0 + 3.8 * i / 13
        hh = 3.2 * i / 13
        s.box((12.66, zz, hh), (12.7, zz + 0.02, hh + 1.0), "Cast_Iron_Black")
    s.box((11.8, 0.86, 0.0), (12.8, 0.94, 2.45), "Cast_Iron_Black")
    s.box((11.77, 1.0, 0.0), (11.83, 3.4, 2.45), "Cast_Iron_Black")


def interiors(s, data):
    """The lit insides seen through the glass: the showroom (floor, back wall, ceiling), the window display (bed,
    back, busts with necklaces, ring trays), the office and workshop (back wall, ceiling), the stairwell."""
    inner = [(0.057, 0.1), (5.9, 0.1), (5.9, 5.9), (1.1, 5.9), (1.1, 2.1), (-1.124, 2.1)]
    J.prism(s, inner, -0.05, 0.0, "SET_Terrazzo")
    s.box((1.1, 4.0, 0.0), (5.9, 4.1, 3.0), "SET_Plaster")
    J.prism(s, inner, 3.0, 3.2, "SET_Ceiling")
    J.prism(s, inner, 3.2, 3.25, "SET_Vinyl")
    s.box((1.1, 2.6, 3.25), (5.9, 2.7, 6.2), "SET_Plaster")
    s.box((-0.95, 1.9, 3.25), (1.1, 2.0, 6.2), "SET_Plaster")
    J.prism(s, inner, 6.2, 6.3, "SET_Ceiling")
    s.box((3.6, 0.1, 3.25), (3.7, 2.6, 6.2), "SET_Plaster")
    # window display: bed, closed back (to the shutter's housing), busts and trays
    s.box((1.3, 0.1, 0.0), (4.5, 0.9, 0.90), "SET_Prop")
    s.box((1.3, 0.9, 0.0), (4.5, 0.96, 2.9), "SET_Plaster")
    s.box((1.3, 0.1, 0.88), (4.5, 0.9, 0.92), "SET_PlasterBack")
    for i, x in enumerate((1.75, 2.45, 3.15, 3.85)):
        prof = [(0.0, 0.0), (0.09, 0.0), (0.07, 0.03), (0.035, 0.18), (0.10, 0.27), (0.11, 0.33), (0.05, 0.40),
                (0.03, 0.46), (0.0, 0.47)]
        SH.lathe(s, prof, "SET_Plaster", segs=12, at=Matrix.Translation((x, 0.55, 0.92)))
        s.box((x - 0.06, 0.44, 1.12), (x + 0.06, 0.445, 1.2), "Gold_Polished") if False else None
        s.cyl((x - 0.07, 0.43, 1.21), (x + 0.07, 0.43, 1.21), 0.006, "Gold_Polished", segs=6)
        s.cyl((x - 0.07, 0.43, 1.21), (x, 0.43, 1.12), 0.006, "Gold_Polished", segs=6)
        s.cyl((x + 0.07, 0.43, 1.21), (x, 0.43, 1.12), 0.006, "Gold_Polished", segs=6)
        tx = x + 0.32
        if tx < 4.4:
            s.box((tx - 0.12, 0.25, 0.92), (tx + 0.12, 0.45, 0.96), "Fabric_Velvet", bevel=0.005)
            for k in range(5):
                s.cyl((tx - 0.09 + k * 0.045, 0.34, 0.96), (tx - 0.09 + k * 0.045, 0.34, 0.99), 0.012,
                      "Gold_Polished", segs=8)
    # stairwell behind the stair window, staff room behind the fire exit
    s.box((8.4, 6.1, 3.2), (12.7, 9.3, 3.25), "SET_Vinyl")
    s.box((8.4, 8.0, 3.25), (12.7, 8.1, 6.2), "SET_Plaster")


def lights(scene, key, data, lamps):
    for o in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)
    coll = scene.collection
    if key == "day":
        R.world(scene, "#B4B8BE", 1.6)
        sun = R.light(scene, coll, "Sun", "SUN", (0, 0, 30), power=0.9, colour="#F2E8DE", angle=25)
        sun.rotation_euler = (math.radians(62), 0.0, math.radians(-110))
        scene.view_settings.exposure = 0.3
        k = 0.35
    else:
        R.world(scene, "#1A2233", 0.10)
        scene.view_settings.exposure = 1.7
        k = 1.0
        for name, pos in lamps:
            R.light(scene, coll, name, "POINT", pos, power=35.0, colour="#FFC98A", size=0.08)
        R.light(scene, coll, "StreetLamp", "POINT", (-10.8, 0.1, 4.0), power=120.0, colour="#FFC27A", size=0.2)
        R.light(scene, coll, "StreetLamp2", "POINT", (-9.5, 14.5, 4.0), power=100.0, colour="#FFC27A", size=0.2)
    # rooms: warm area lights under the ceilings (on in both keys: the image is lit inside by day)
    for name, loc, size, pw in (("Showroom", (2.5, 2.0, 2.9), 3.0, 260.0), ("Display", (2.9, 0.5, 2.0), 2.5, 160.0),
                                ("Office", (1.0, 1.4, 6.1), 2.0, 90.0), ("Workshop", (4.8, 1.4, 6.1), 1.5, 60.0),
                                ("Stair", (9.8, 7.0, 6.0), 1.2, 25.0)):
        lt = R.light(scene, coll, name, "AREA", loc, power=pw * (0.6 if key == "day" else 1.0), colour="#FFC98A",
                     size=size)
        lt.rotation_euler = (0.0, 0.0, 0.0)
    return k


def concept_camera(scene, cam_json, res_x):
    yaw, pitch = math.radians(cam_json["yaw_deg"]), math.radians(cam_json["pitch_deg"])
    sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)
    f = Vector((sy * cp, cy * cp, -sp))
    r = Vector((cy, -sy, 0.0))
    u = r.cross(f)
    cam = bpy.data.objects.get("ConceptCam")
    if cam is None:
        cam = bpy.data.objects.new("ConceptCam", bpy.data.cameras.new("ConceptCam"))
        scene.collection.objects.link(cam)
    rot = Matrix(((r.x, u.x, -f.x), (r.y, u.y, -f.y), (r.z, u.z, -f.z)))
    p = cam_json["pos"]
    cam.matrix_world = Matrix.Translation((p[0], p[2], p[1])) @ rot.to_4x4()
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = 2 * math.atan(cam_json["height"] / 2 / cam_json["focal_px"])
    cam.data.clip_start, cam.data.clip_end = 1.0, 2000.0
    scene.camera = cam
    scene.render.resolution_x = res_x
    scene.render.resolution_y = round(res_x * cam_json["height"] / cam_json["width"])
    return cam


def render_crop(scene, cam_json, crop, path, log):
    concept_camera(scene, cam_json, cam_json["width"])
    x, y, w, h = crop
    W, H = cam_json["width"], cam_json["height"]
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x / W, (x + w) / W
    scene.render.border_min_y, scene.render.border_max_y = 1 - (y + h) / H, 1 - y / H
    st = R.render(scene, path, log)
    scene.render.use_border = False
    scene.render.use_crop_to_border = False
    return st


def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def side_by_side(left, right, out):
    import numpy as np
    a, b = _pixels(left), _pixels(right)
    h = max(a.shape[0], b.shape[0])
    canvas = np.ones((h, a.shape[1] + b.shape[1] + 8, 4), dtype=np.float32)
    canvas[h - a.shape[0]:, :a.shape[1]] = a
    canvas[h - b.shape[0]:, a.shape[1] + 8:] = b
    img = bpy.data.images.new("sbs", canvas.shape[1], h, alpha=False)
    img.pixels.foreach_set(canvas.ravel())
    img.filepath_raw = out
    img.file_format = "JPEG"
    img.save()
    bpy.data.images.remove(img)
    return out
