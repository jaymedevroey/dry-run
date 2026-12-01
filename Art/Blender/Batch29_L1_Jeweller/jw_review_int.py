"""Interior review of Batch29 (never exported): eye-height views of every room from the door it is entered by and
from its far corner, up and down both stairs, through the opening between the old shop and the former lock-up, out
through and in through the windows; plain overcast daylight through the windows plus a neutral fill in every room,
and a warm fill at night; contact sheets of the views."""

import math
import os

import bpy
from mathutils import Vector

from drylib import render as R
import jw_int as I

E = 1.65
G0, G1, GB = 0.0, 3.2, -2.6
VIEWS = [
    # name, eye (level x, y, z), target
    ("showroom_from_front_door", (-0.1, G0 + E, 1.1), (5.0, 1.35, 5.4)),
    ("showroom_from_canal_door", (-0.8, G0 + E, 2.9), (7.5, 1.3, 2.4)),
    ("showroom_from_side_door", (7.15, G0 + E, 0.45), (0.0, 1.4, 4.5)),
    ("showroom_far_corner", (8.0, G0 + E, 5.6), (-0.5, 1.2, 1.0)),
    ("showroom_from_staff_door", (7.15, G0 + E, 5.6), (2.0, 1.4, 0.5)),
    ("showroom_to_b04", (4.2, G0 + E, 4.6), (-1.2, 1.6, 3.6)),
    ("b04_to_showroom", (-0.9, G0 + E, 5.3), (6.0, 1.5, 1.5)),
    ("backhall_from_staff_door", (7.15, G0 + E, 6.4), (3.8, 1.2, 9.2)),
    ("backhall_far_corner", (3.95, G0 + E, 9.05), (8.2, 1.2, 6.2)),
    ("stair_ground_up", (10.25, G0 + E, 6.35), (10.15, 2.1, 9.9)),
    ("stair_ground_down", (9.0, G0 + E, 6.6), (9.0, -1.2, 9.6)),
    ("stair_landing_up", (9.9, 1.6 + E, 10.0), (9.0, 3.8, 7.0)),
    ("stair_first_down", (9.0, G1 + E, 6.55), (9.0, 1.2, 9.8)),
    ("stair_basement_up", (10.2, GB + E, 6.45), (10.2, -0.6, 9.8)),
    ("stair_basement_landing_down", (9.3, -1.3 + E, 10.05), (10.2, -2.8, 7.0)),
    ("strongroom_from_door", (10.95, G0 + E, 6.7), (12.7, 0.9, 9.2)),
    ("strongroom_far_corner", (12.55, G0 + E, 9.15), (10.9, 1.2, 6.3)),
    ("office_from_door", (2.75, G1 + E, 4.85), (-1.2, 4.3, 2.4)),
    ("office_far_corner", (-0.95, G1 + E, 5.65), (2.8, 4.4, 0.3)),
    ("office_east_wall", (0.2, G1 + E, 3.7), (2.9, 5.05, 4.3)),
    ("office_b04", (2.2, G1 + E, 1.0), (-1.2, 5.3, 5.0)),
    ("workshop_from_door", (4.75, G1 + E, 3.35), (4.2, 4.4, 0.1)),
    ("workshop_far_corner", (3.3, G1 + E, 0.35), (5.8, 4.3, 3.5)),
    ("upperhall_from_stair_door", (8.15, G1 + E, 6.75), (3.2, 4.3, 4.0)),
    ("upperhall_far_corner", (3.9, G1 + E, 9.1), (8.2, 4.3, 6.2)),
    ("upperhall_arm", (3.3, G1 + E, 3.9), (8.0, 4.3, 8.4)),
    ("stairwell_first_window", (9.75, G1 + E, 7.15), (9.75, 4.9, 6.0)),
    ("staffroom_from_door", (11.0, G1 + E, 6.75), (12.7, 4.2, 9.2)),
    ("staffroom_far_corner", (12.55, G1 + E, 9.15), (10.9, 4.4, 6.2)),
    ("cellar_from_stair_door", (8.15, GB + E, 6.75), (3.8, -1.6, 4.0)),
    ("cellar_far_corner", (3.85, GB + E, 9.15), (8.0, -1.6, 4.0)),
    ("cellar_from_utility_door", (4.95, GB + E, 3.85), (6.0, -1.5, 9.0)),
    ("utility_from_door", (4.95, GB + E, 3.3), (3.7, -1.0, 0.1)),
    ("utility_far_corner", (2.65, GB + E, 0.45), (5.8, -1.6, 3.4)),
    ("out_o12", (1.5, G0 + E, 4.5), (-6.0, 1.3, 4.5)),
    ("out_o05", (0.5, G1 + E, 1.9), (-4.0, 4.0, -1.0)),
    ("out_o06", (1.7, G1 + E, 1.2), (1.7, 4.4, -6.0)),
    ("out_o07", (4.2, G1 + E, 1.2), (4.2, 4.4, -6.0)),
    ("out_o13_o14", (0.8, G1 + E, 4.1), (-6.0, 4.1, 4.1)),
    ("out_o10", (9.75, G1 + E, 7.2), (9.75, 4.5, 0.0)),
    ("out_o04", (3.7, GB + 1.5, 1.6), (3.7, -0.7, 0.0)),
    ("in_o12", (-3.4, G0 + E, 4.5), (4.0, 1.2, 4.0)),
    ("b04_front", (-5.6, G0 + E, 2.6), (-1.3, 3.3, 4.0)),
    ("in_o03", (2.9, G0 + E, -2.0), (2.9, 1.4, 3.0)),
    ("in_o01", (-2.0, G0 + E, -0.45), (3.0, 1.4, 4.0)),
    ("in_o11", (-2.6, G0 + E, 2.9), (4.0, 1.3, 2.9)),
    ("in_o13_o14", (-4.2, G0 + E, 4.0), (-1.3, 4.6, 4.0)),
    ("in_o05_o07", (2.5, G0 + E, -4.5), (2.0, 4.9, 0.0)),
    ("in_o10", (9.75, G1 + E, 5.15), (9.75, 4.6, 8.0)),
    ("in_o04", (3.7, 0.9, -0.85), (3.7, -0.7, 0.3)),
]
NIGHT = ["showroom_from_front_door", "in_o12", "office_from_door", "stair_ground_up"]
FINAL = {
    "shell_showroom_from_front_door.jpg": "showroom_from_front_door_day",
    "shell_showroom_from_canal_door.jpg": "showroom_from_canal_door_day",
    "shell_back_hall.jpg": "backhall_from_staff_door_day",
    "shell_stairs.jpg": "stair_ground_up_day",
    "shell_office.jpg": "office_from_door_day",
    "shell_cellar.jpg": "cellar_from_stair_door_day",
    "shell_b04_front_day.jpg": "b04_front_day",
}


def centroid(poly):
    return sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)


def lights(scene, key, plan):
    """Room fills on top of the exterior key (jw_review.lights): one area light under every ceiling."""
    coll = scene.collection
    for o in [o for o in scene.objects if o.type == "LIGHT" and o.name.startswith("Fill_")]:
        bpy.data.objects.remove(o, do_unlink=True)
    for f, (y_f, y_c) in I.LEVELS.items():
        for r in plan.rooms[f]:
            x, z = centroid(r["inner"])
            xs = [p[0] for p in r["inner"]]
            zs = [p[1] for p in r["inner"]]
            area = abs(sum(r["inner"][i][0] * r["inner"][(i + 1) % len(r["inner"])][1] -
                           r["inner"][(i + 1) % len(r["inner"])][0] * r["inner"][i][1]
                           for i in range(len(r["inner"])))) / 2
            size = max(0.5, 0.5 * min(max(xs) - min(xs), max(zs) - min(zs)))
            yy = y_c - 0.15 if not (f == "first" and r["name"] == "Office") else 5.5
            if key == "day":
                R.light(scene, coll, f"Fill_{f}_{r['name']}", "AREA", (x, z, yy), power=9.0 * area,
                        colour="#F2F0EA", size=size)
            else:
                R.light(scene, coll, f"Fill_{f}_{r['name']}", "AREA", (x, z, yy), power=7.0 * area,
                        colour="#FFC98A", size=size)


def render_views(scene, key, out, log, only=None):
    done = []
    names = NIGHT if key == "night" else [v[0] for v in VIEWS]
    for name, eye, tgt in VIEWS:
        if name not in names or (only and name not in only):
            continue
        R.camera(scene, "IntCam", (eye[0], eye[2], eye[1]), (tgt[0], tgt[2], tgt[1]), fov=R.PLAYER_FOV)
        scene.camera.data.clip_start = 0.05
        scene.render.resolution_x, scene.render.resolution_y = 1280, 720
        p = os.path.join(out, f"{name}_{key}.png")
        R.render(scene, p, log)
        done.append(p)
    return done


def _px(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def contact_sheets(paths, out, per=9, cols=3, tw=512):
    """Sheets of `per` views (3 x 3), each 512 px wide, labelled by file order (names in sheets.txt)."""
    import numpy as np
    sheets = []
    th = round(tw * 720 / 1280)
    for s in range(0, len(paths), per):
        chunk = paths[s:s + per]
        rows = math.ceil(len(chunk) / cols)
        canvas = np.ones((rows * (th + 6), cols * (tw + 6), 4), dtype=np.float32)
        for k, p in enumerate(chunk):
            a = _px(p)
            h, w = a.shape[:2]
            yi = (np.arange(th) * h / th).astype(int)
            xi = (np.arange(tw) * w / tw).astype(int)
            small = a[yi][:, xi]
            r, c = divmod(k, cols)
            y0 = (rows - 1 - r) * (th + 6)
            canvas[y0:y0 + th, c * (tw + 6):c * (tw + 6) + tw] = small
        name = os.path.join(out, f"sheet_{s // per + 1:02d}.jpg")
        img = bpy.data.images.new("sheet", canvas.shape[1], canvas.shape[0], alpha=False)
        img.pixels.foreach_set(canvas.ravel())
        img.filepath_raw = name
        img.file_format = "JPEG"
        img.save()
        bpy.data.images.remove(img)
        sheets.append((name, [os.path.basename(p) for p in chunk]))
    with open(os.path.join(out, "sheets.txt"), "w", encoding="utf-8") as fh:
        for name, items in sheets:
            fh.write(os.path.basename(name) + ": " + ", ".join(items) + "\n")
    return sheets
