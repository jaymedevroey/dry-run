"""Round 4 review sheets, after pistol_r4.py's views stage (system Python with Pillow and numpy):

    py -3 Art\\Blender\\BatchW1_Firearms\\annotate_r4.py

    <model>_right_dims, _left_dims   the elevations with the published dimensions drawn on at the view's scale
    <model>_maps                     the four maps of the material (BC, N, MS metal and smoothness, AO) and the curvature
    <model>_clay_vs_textured         high poly in clay beside the textured low poly, one camera
    compare_r2_r3_r4                 scripted round 2 | AI round 3 | round 4, right elevations at one scale (px per mm)
Every PNG gets a JPG copy (quality 90).
"""

import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
REV = os.path.join(REPO, "Builds", "art-review", "BatchW1_Firearms")
R4 = os.path.join(REV, "round4")
TEX = os.path.join(REPO, "Art", "Export", "BatchW1_Firearms", "round4", "Textures")
NAME = "SM_Weapon_Pistol_A"


def font(size):
    for f in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def save(img, path):
    img.save(path)
    img.convert("RGB").save(os.path.splitext(path)[0] + ".jpg", quality=90)


def to_px(cam, side, y, z):
    """Assembly mm -> pixel in an orthographic side view (camera on +X for right, -X for left; sensor fit vertical)."""
    w, h = cam["res"]
    k = h / (cam["ortho_m"] * 1000.0)
    cy, cz = cam["loc_mm"][1], cam["loc_mm"][2]
    s = 1 if side == "right" else -1
    return (w / 2 + s * (y - cy) * k, h / 2 - (z - cz) * k), k


def dims(side, views, metrics):
    v = views[side]
    cam = v["camera"]
    img = Image.open(os.path.join(R4, f"{NAME}_{side}.png")).convert("RGB")
    d = ImageDraw.Draw(img)
    f = font(20)
    fs = font(16)
    col = (20, 70, 160)
    dm = metrics["dimensions"]
    b = metrics["bounds_mm"]

    def hline(z, y0, y1, text, up=True):
        (a, za), _ = to_px(cam, side, y0, z)
        (c, _), _ = to_px(cam, side, y1, z)
        d.line([(a, za), (c, za)], fill=col, width=2)
        for x in (a, c):
            d.line([(x, za - 8), (x, za + 8)], fill=col, width=2)
        tw = d.textlength(text, font=f)
        d.text(((a + c) / 2 - tw / 2, za - 28 if up else za + 6), text, fill=col, font=f)

    def vline(y, z0, z1, text):
        (x, a), _ = to_px(cam, side, y, z0)
        (_, c), _ = to_px(cam, side, y, z1)
        d.line([(x, a), (x, c)], fill=col, width=2)
        for zz in (a, c):
            d.line([(x - 8, zz), (x + 8, zz)], fill=col, width=2)
        d.text((x + 10, (a + c) / 2 - 10), text, fill=col, font=f)

    def fmt(key, label):
        e = dm[key]
        return f"{label} {e['built']:.1f} mm (published {e['published']}, {e['deviation_pct']:+.1f} %)"

    top = b["max"][2] + 14
    hline(top, b["min"][1], b["max"][1], fmt("length_overall", "length"))
    hline(-120.0, -71.0, 103.0, fmt("slide_length", "slide"), up=False)
    hline(30.0, -64.5, 92.5, fmt("sight_radius_polymer", "sight radius"))
    hline(6.0, 0.0, 102.0, fmt("barrel_length", "barrel (breech face to muzzle)"), up=True)
    hline(-40.0, dm["_trigger_points"]["back_y"], dm["_trigger_points"]["trigger_y"],
          fmt("trigger_distance", "trigger distance"), up=True)
    ylab = b["max"][1] + 8 if side == "right" else b["min"][1] - 8
    vline(ylab, b["min"][2], b["max"][2], fmt("height_incl_magazine", "height"))
    d.text((20, img.height - 70), f"grip angle (backstrap) {dm['grip_angle_deg']['built']:.1f} deg from the bore "
           f"perpendicular (published 22, line not defined by the source), magazine axis "
           f"{dm['magazine_axis_deg']['built']:.0f}, front strap {dm['front_strap_angle_deg']['built']:.1f}; width {dm['width_overall']['built']:.1f} mm (published 34, {dm['width_overall']['deviation_pct']:+.1f} %)",
           fill=col, font=fs)
    d.text((20, img.height - 45), "Figures: maker's specification table (eu.glock.com, G19 Gen5 MOS class); "
           "scale bar 100 mm. Generic markings only.", fill=(60, 60, 60), font=fs)
    save(img, os.path.join(R4, f"{NAME}_{side}_dims.png"))


def maps_sheet():
    names = [("BC", "base colour (sRGB)"), ("N", "normal (tangent, OpenGL)"), ("MS", "metallic (R)"),
             ("MS_A", "smoothness (MS alpha)"), ("AO", "ambient occlusion"), ("Curvature", "curvature")]
    tile = 900
    sheet = Image.new("RGB", (tile * 3 + 40, tile * 2 + 120), (235, 235, 232))
    d = ImageDraw.Draw(sheet)
    f = font(26)
    for i, (k, label) in enumerate(names):
        if k == "MS_A":
            im = Image.open(os.path.join(TEX, f"T_Weapon_Pistol_A_MS.png")).getchannel("A").convert("RGB")
        elif k == "MS":
            im = Image.open(os.path.join(TEX, f"T_Weapon_Pistol_A_MS.png")).getchannel("R").convert("RGB")
        else:
            im = Image.open(os.path.join(TEX, f"T_Weapon_Pistol_A_{k}.png")).convert("RGB")
        im = im.resize((tile, tile), Image.LANCZOS)
        x, y = 10 + (i % 3) * (tile + 10), 50 + (i // 3) * (tile + 60)
        sheet.paste(im, (x, y))
        d.text((x, y - 36), f"T_Weapon_Pistol_A_{k.replace('_A', '')}: {label}, 2048 px", fill=(20, 20, 20), font=f)
    save(sheet, os.path.join(R4, f"{NAME}_maps.png"))


def side_by_side():
    a = Image.open(os.path.join(R4, f"{NAME}_clay_high.png")).convert("RGB")
    b = Image.open(os.path.join(R4, f"{NAME}_textured_low.png")).convert("RGB")
    w, h = a.size
    crop = (int(w * 0.18), int(h * 0.06), int(w * 0.82), int(h * 0.94))
    a, b = a.crop(crop), b.crop(crop)
    sheet = Image.new("RGB", (a.width * 2 + 30, a.height + 70), (235, 235, 232))
    sheet.paste(a, (10, 60))
    sheet.paste(b, (a.width + 20, 60))
    d = ImageDraw.Draw(sheet)
    f = font(30)
    d.text((20, 15), "high poly (clay, bake source)", fill=(20, 20, 20), font=f)
    d.text((a.width + 30, 15), "low poly LOD0, baked maps (game mesh)", fill=(20, 20, 20), font=f)
    save(sheet, os.path.join(R4, f"{NAME}_clay_vs_textured.png"))


def compare():
    """Right elevations of rounds 2, 3 and 4 at one scale (6 px per mm), each from its own ortho height."""
    target = 6.0
    rows = []
    for folder, label in (("round2", "scripted, round 2"), ("round3_ai", "AI base, round 3"), ("round4", "round 4")):
        m = json.load(open(os.path.join(REV, folder, "views.json" if folder == "round4" else "metrics.json")))
        if folder == "round4":
            oh = m["right"]["ortho_height_m"]
        elif folder == "round2":
            oh = m["views"]["SM_Weapon_Pistol_A"]["right"]["ortho_height_m"]
        else:
            s = json.dumps(m)
            i = s.find('"right": {"file": "SM_Weapon_Pistol_A_right.png"')
            j = s.find('"ortho_height_m":', i)
            oh = float(s[j + 17:s.find("}", j)].strip())
        im = Image.open(os.path.join(REV, folder, f"{NAME}_right.png")).convert("RGB")
        k = im.height / (oh * 1000.0)
        sc = target / k
        im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
        cx, cy = im.width // 2, im.height // 2
        box = (cx - 700, cy - 520, cx + 700, cy + 520)
        rows.append((label, im.crop(box), oh))
    W = 1400 * 3 + 40
    sheet = Image.new("RGB", (W, 1040 + 90), (235, 235, 232))
    d = ImageDraw.Draw(sheet)
    f = font(34)
    for i, (label, im, oh) in enumerate(rows):
        x = 10 + i * 1410
        sheet.paste(im, (x, 80))
        d.text((x + 10, 20), f"{label}  (6 px/mm, from ortho {oh:.4f} m)", fill=(20, 20, 20), font=f)
    save(sheet, os.path.join(R4, "compare_r2_r3_r4.png"))


def jpgs():
    for f in os.listdir(R4):
        if f.endswith(".png"):
            j = os.path.join(R4, f[:-4] + ".jpg")
            if not os.path.exists(j) or os.path.getmtime(j) < os.path.getmtime(os.path.join(R4, f)):
                Image.open(os.path.join(R4, f)).convert("RGB").save(j, quality=90)


if __name__ == "__main__":
    views = json.load(open(os.path.join(R4, "views.json")))
    metrics = json.load(open(os.path.join(R4, "metrics.json")))
    for side in ("right", "left"):
        dims(side, views, metrics)
    maps_sheet()
    side_by_side()
    compare()
    jpgs()
    print("annotate done")
