"""Round 5 review sheets, after pistol_r5.py's views stage (system Python with Pillow and numpy):

    py -3 Art\\Blender\\BatchW1_Firearms\\annotate_r5.py

    <model>_right, _left             the title written into the top-left corner (not into the 3D scene: round 4's
                                     title collided with the dimension lines)
    <model>_right_dims, _left_dims   the published dimensions drawn on at the view's scale, every line and label laid
                                     out clear of the gun (METHOD 0.10): lines above the gun, below it, or under the
                                     guard with leaders; each label box is tested against the gun's own pixel mask
                                     (Builds/tmp_r5/masks) and the result written to annotate.json
    <model>_maps                     the maps of the material (BC, N, MS metal and smoothness, AO) and the curvature
    <model>_clay_vs_textured         high poly in clay beside the textured low poly, one camera
    compare_r4_r5                    round 4 | round 5: right elevations at one scale (6 px per mm), three-quarter
                                     views, first-person aimed views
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
R5 = os.path.join(REV, "round5")
MASKS = os.path.join(REPO, "Builds", "tmp_r5", "masks")
TEX = os.path.join(REPO, "Art", "Export", "BatchW1_Firearms", "round5", "Textures")
NAME = "SM_Weapon_Pistol_A"
REPORT = {}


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


def gun_mask(view):
    p = os.path.join(MASKS, f"{NAME}_{view}_mask.png")
    if not os.path.exists(p):
        return None
    return np.array(Image.open(p).convert("RGBA"))[..., 3] > 127


def title(img, text):
    """The view's title in the bottom-left corner, above the two figure lines (the top is the dimension lines')."""
    d = ImageDraw.Draw(img)
    d.text((20, img.height - 112), text, fill=(25, 25, 25), font=font(30))


def dims(side, views, metrics):
    v = views[side]
    cam = v["camera"]
    src = os.path.join(R5, f"{NAME}_{side}.png")
    img = Image.open(src).convert("RGB")
    title(img, f"{NAME}  ({side} side)  round 5")
    save(img, src)                                    # the plain elevation gets its title too
    d = ImageDraw.Draw(img)
    f = font(20)
    fs = font(16)
    col = (20, 70, 160)
    dm = metrics["dimensions"]
    b = metrics["bounds_mm"]
    mask = gun_mask(side)
    boxes = []

    def label(xy, text, fnt=f):
        x0, y0, x1, y1 = d.textbbox(xy, text, font=fnt)
        d.text(xy, text, fill=col, font=fnt)
        boxes.append((text, (int(x0), int(y0), int(x1), int(y1))))

    def hline(z, y0, y1, text, up=True, leaders_to=None):
        (a, za), _ = to_px(cam, side, y0, z)
        (c, _), _ = to_px(cam, side, y1, z)
        d.line([(a, za), (c, za)], fill=col, width=2)
        for x in (a, c):
            d.line([(x, za - 8), (x, za + 8)], fill=col, width=2)
        if leaders_to is not None:                     # thin leaders up to where the figure is measured
            (_, zt), _ = to_px(cam, side, y0, leaders_to)
            for x in (a, c):
                for yy in range(int(min(za, zt)), int(max(za, zt)), 10):
                    d.line([(x, yy), (x, yy + 5)], fill=col, width=1)
        tw = d.textlength(text, font=f)
        label(((a + c) / 2 - tw / 2, za - 28 if up else za + 6), text)

    def vline(y, z0, z1, text):
        (x, a), _ = to_px(cam, side, y, z0)
        (_, c), _ = to_px(cam, side, y, z1)
        d.line([(x, a), (x, c)], fill=col, width=2)
        for zz in (a, c):
            d.line([(x - 8, zz), (x + 8, zz)], fill=col, width=2)
        label((x + 10, (a + c) / 2 - 10), text)

    def fmt(key, lab):
        e = dm[key]
        return f"{lab} {e['built']:.1f} mm (published {e['published']}, {e['deviation_pct']:+.1f} %)"

    zmin, zmax = b["min"][2], b["max"][2]
    # above the gun, stacked: sight radius, barrel, overall length (head room reserved by the blank 3D label)
    hline(zmax + 5.0, -64.5, 92.5, fmt("sight_radius_polymer", "sight radius"))
    hline(zmax + 13.0, 0.0, 102.0, fmt("barrel_length", "barrel (breech face to muzzle)"))
    hline(zmax + 21.0, b["min"][1], b["max"][1], fmt("length_overall", "length"))
    # below the gun: slide; under the guard: trigger distance with leaders up to z -40 where it is measured
    hline(zmin - 6.0, -71.0, 103.0, fmt("slide_length", "slide"), up=False)
    tp = dm["_trigger_points"]
    hline(zmin - 17.0, tp["back_y"], tp["trigger_y"], fmt("trigger_distance", "trigger distance (at z -40)"),
          up=False, leaders_to=-40.0)
    ylab = b["max"][1] + 8 if side == "right" else b["min"][1] - 8
    vline(ylab, zmin, zmax, fmt("height_incl_magazine", "height"))
    label((20, img.height - 70), f"grip angle (backstrap) {dm['grip_angle_deg']['built']:.1f} deg from the bore "
          f"perpendicular (published 22, line not defined by the source), magazine axis "
          f"{dm['magazine_axis_deg']['built']:.0f}, front strap {dm['front_strap_angle_deg']['built']:.1f}; width "
          f"{dm['width_overall']['built']:.1f} mm (published 34, {dm['width_overall']['deviation_pct']:+.1f} %)", fs)
    label((20, img.height - 45), "Figures: maker's specification table (eu.glock.com, G19 Gen5 MOS class); "
          "scale bar 100 mm. Generic markings only.", fs)
    hits = {}
    if mask is not None:
        for text, (x0, y0, x1, y1) in boxes:
            n = int(mask[max(y0, 0):max(y1, 0), max(x0, 0):max(x1, 0)].sum())
            if n:
                hits[text[:40]] = n
    REPORT[f"{side}_dims"] = {"labels": len(boxes), "labels_on_gun_px": hits, "mask": mask is not None,
                              "pass": mask is not None and not hits}
    save(img, os.path.join(R5, f"{NAME}_{side}_dims.png"))


def maps_sheet():
    names = [("BC", "base colour (sRGB)"), ("N", "normal (tangent, OpenGL)"), ("MS", "metallic (R)"),
             ("MS_A", "smoothness (MS alpha)"), ("AO", "ambient occlusion"), ("Curvature", "curvature")]
    tile = 900
    sheet = Image.new("RGB", (tile * 3 + 40, tile * 2 + 120), (235, 235, 232))
    d = ImageDraw.Draw(sheet)
    f = font(26)
    for i, (k, lab) in enumerate(names):
        if k == "MS_A":
            im = Image.open(os.path.join(TEX, "T_Weapon_Pistol_A_MS.png")).getchannel("A").convert("RGB")
        elif k == "MS":
            im = Image.open(os.path.join(TEX, "T_Weapon_Pistol_A_MS.png")).getchannel("R").convert("RGB")
        else:
            im = Image.open(os.path.join(TEX, f"T_Weapon_Pistol_A_{k}.png")).convert("RGB")
        im = im.resize((tile, tile), Image.LANCZOS)
        x, y = 10 + (i % 3) * (tile + 10), 50 + (i // 3) * (tile + 60)
        sheet.paste(im, (x, y))
        d.text((x, y - 36), f"T_Weapon_Pistol_A_{k.replace('_A', '')}: {lab}, 2048 px", fill=(20, 20, 20), font=f)
    save(sheet, os.path.join(R5, f"{NAME}_maps.png"))


def side_by_side():
    a = Image.open(os.path.join(R5, f"{NAME}_clay_high.png")).convert("RGB")
    b = Image.open(os.path.join(R5, f"{NAME}_textured_low.png")).convert("RGB")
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
    save(sheet, os.path.join(R5, f"{NAME}_clay_vs_textured.png"))


def elevation_at(folder, oh, target=6.0):
    im = Image.open(os.path.join(REV, folder, f"{NAME}_right.png")).convert("RGB")
    k = im.height / (oh * 1000.0)
    sc = target / k
    im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
    cx, cy = im.width // 2, im.height // 2
    return im.crop((cx - 700, cy - 470, cx + 700, cy + 520))


def compare():
    """Round 4 against round 5: right elevations at one scale (6 px/mm, each from its own ortho height), the
    three-quarter views and the first-person aimed views as rendered (round 4: 75 deg, eye 0.40 m; round 5: 55 deg,
    eye 0.30 m)."""
    v4 = json.load(open(os.path.join(R4, "views.json")))
    v5 = json.load(open(os.path.join(R5, "views.json")))
    rows = [("right elevation, 6 px/mm", elevation_at("round4", v4["right"]["ortho_height_m"]),
             elevation_at("round5", v5["right"]["ortho_height_m"]))]
    for view, lab4, lab5 in (("34", "three-quarter", "three-quarter"),
                             ("fp_aim", "aimed, 75 deg, eye 0.40 m", "aimed, 55 deg viewmodel, eye 0.30 m")):
        a = Image.open(os.path.join(R4, f"{NAME}_{view}.png")).convert("RGB").resize((1400, 788), Image.LANCZOS)
        b = Image.open(os.path.join(R5, f"{NAME}_{view}.png")).convert("RGB").resize((1400, 788), Image.LANCZOS)
        rows.append((f"{lab4} | {lab5}", a, b))
    H = sum(r[1].height + 60 for r in rows) + 80
    sheet = Image.new("RGB", (1400 * 2 + 30, H), (235, 235, 232))
    d = ImageDraw.Draw(sheet)
    f = font(34)
    d.text((10, 15), "round 4 (left)  |  round 5 (right)", fill=(20, 20, 20), font=font(40))
    y = 80
    for lab, a, b in rows:
        d.text((10, y), lab, fill=(20, 20, 20), font=f)
        sheet.paste(a, (10, y + 50))
        sheet.paste(b, (1420, y + 50))
        y += a.height + 60
    save(sheet, os.path.join(R5, "compare_r4_r5.png"))


def jpgs():
    for f in os.listdir(R5):
        if f.endswith(".png"):
            j = os.path.join(R5, f[:-4] + ".jpg")
            if not os.path.exists(j) or os.path.getmtime(j) < os.path.getmtime(os.path.join(R5, f)):
                Image.open(os.path.join(R5, f)).convert("RGB").save(j, quality=90)


if __name__ == "__main__":
    views = json.load(open(os.path.join(R5, "views.json")))
    metrics = json.load(open(os.path.join(R5, "metrics.json")))
    for side in ("right", "left"):
        dims(side, views, metrics)
    maps_sheet()
    side_by_side()
    compare()
    jpgs()
    json.dump(REPORT, open(os.path.join(R5, "annotate.json"), "w"), indent=1)
    print("annotate done", json.dumps(REPORT))
