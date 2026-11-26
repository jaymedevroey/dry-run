"""Door schedule image for the batch 02 review: a plan of both storeys with every door, its swing, lock and side, and
the schedule table, from the round's metrics.json (door_schedule, swing_check) and the room table in level_l1.py.

    python Art/Blender/Batch02_Doors/schedule.py --round 1      (Python 3 with Pillow; run after build.py)
"""

import ast
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ROUND = int(sys.argv[sys.argv.index("--round") + 1]) if "--round" in sys.argv else 1
DIR = sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else f"round{ROUND}"
OUT = os.path.join(REPO, "Builds", "art-review", "Batch02_Doors", DIR)


def rooms():
    src = open(os.path.join(REPO, "Tools", "blender", "drylib", "level_l1.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "ROOMS":
            text = ast.get_source_segment(src, node.value).replace("GROUND", "0.0").replace("BASEMENT", "-2.6")
            return ast.literal_eval(text)
    raise SystemExit("ROOMS not found")


def font(size, bold=False):
    for name in (("arialbd.ttf" if bold else "arial.ttf"), ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")):
        for d in ("C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu", ""):
            try:
                return ImageFont.truetype(os.path.join(d, name) if d else name, size)
            except OSError:
                continue
    return ImageFont.load_default()


COL = {"none": (150, 150, 150), "card1": (40, 110, 210), "card2": (140, 60, 190), "secure": (205, 45, 45),
       "key": (230, 130, 20)}


def kind(row):
    lock = row["lock"]
    if lock == "None":
        return "none"
    if "Mechanical" in lock:
        return "key"
    if "maglock" in lock:
        return "secure"
    return "card2" if "level 2" in lock else "card1"


def image_stats(path):
    """render.image_stats in Python with Pillow: mean log luminance (linear, after the view transform), clipped and
    crushed fractions, from the PNG on disk. Batch 02 round 2: Blender's in-process numbers drifted from the PNGs
    partway through a long run (same images, different numbers); these replace them in metrics.json."""
    import numpy as np
    raw = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32).reshape(-1, 3)[::7] / 255.0
    lin = np.where(raw <= 0.04045, raw / 12.92, ((raw + 0.055) / 1.055) ** 2.4)
    lum = 0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2]
    return {"mean_log_luminance": round(float(np.exp(np.mean(np.log(lum + 1e-4)))), 4),
            "mean_luminance": round(float(lum.mean()), 4), "clipped": round(float((raw.max(axis=1) > 0.995).mean()), 4),
            "crushed": round(float((lum < 0.002).mean()), 4), "measured_by": "schedule.py (Pillow, from the PNG)"}


def restat(data):
    def walk(node):
        if isinstance(node, dict):
            f = node.get("file")
            if isinstance(f, str) and f.endswith(".png") and "stats" in node and os.path.isfile(os.path.join(OUT, f)):
                seconds = node["stats"].get("seconds")
                node["stats"] = image_stats(os.path.join(OUT, f))
                if seconds is not None:
                    node["stats"]["seconds"] = seconds
                if "band_5_1" in node:
                    b = node["band_5_1"]
                    node["in_band"] = b[0] <= node["stats"]["mean_log_luminance"] <= b[1]
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(data)


def compare(data):
    """compare_levels_BOH: the four back-of-house security levels at 2.5 m, eye height, the same light, side by side."""
    tiles = data.get("door_types", {}).get("_compare_levels_BOH")
    if not tiles:
        return
    crops = []
    for t in tiles:
        im = Image.open(os.path.join(OUT, t["file"])).convert("RGB")
        crops.append(im.crop((520, 0, 1400, 1080)))
    W = Image.new("RGB", (880 * len(crops), 1180), (30, 30, 30))
    g = ImageDraw.Draw(W)
    for i, (c, t) in enumerate(zip(crops, tiles)):
        W.paste(c, (880 * i, 100))
        g.text((880 * i + 24, 18), t["label"], fill=(255, 255, 255), font=font(40, True))
        g.text((880 * i + 24, 64), f"{t['door']}, {t['face']} face, 2.5 m, eye 1.65 m", fill=(200, 200, 200), font=font(22))
    W = W.resize((1920, int(1180 * 1920 / W.width)))
    W.save(os.path.join(OUT, "compare_levels_BOH.png"))
    W.save(os.path.join(OUT, "compare_levels_BOH.jpg"), quality=90)
    for t in tiles:
        for ext in (".png", ".jpg"):
            try:
                os.remove(os.path.join(OUT, t["file"][:-4] + ext))
            except OSError:
                pass


def main():
    mpath = os.path.join(OUT, "metrics.json")
    data = json.load(open(mpath, encoding="utf-8"))
    restat(data)
    json.dump(data, open(mpath, "w", encoding="utf-8"), indent=2)
    sched, swing = data["door_schedule"], data["swing_check"]
    W, S = 2400, 62
    img = Image.new("RGB", (W, 2440), (245, 244, 240))
    g = ImageDraw.Draw(img)
    f_title, f, fs, fb = font(34, True), font(20), font(17), font(20, True)
    g.text((40, 25), "Batch02_Doors %s: door schedule (L1, the jeweller)" % DIR, fill=(20, 20, 20), font=f_title)
    g.text((40, 70), "Plan from JewellerBuilder: every door's hinge, leaf open at the builder's 90 degrees (arc), the side "
                     "its lock blocks, readers (small squares) and alarm (A). North up.", fill=(60, 60, 60), font=fs)
    plans = [("Ground floor", 0.0, (60, 130), (-0.6, -1.0, 10.8, 18.4)), ("Basement", -2.6, (1000, 130), (3.2, 4.6, 10.4, 14.6))]
    for title, fy, (ox, oy), (x0, z0, x1, z1) in plans:
        def P(x, z):
            return (ox + (x - x0) * S, oy + (z1 - z) * S)
        g.text((ox, oy - 30), title, fill=(20, 20, 20), font=fb)
        for name, ry, rx0, rz0, rx1, rz1, zone in rooms():
            if abs(ry - fy) > 0.1:
                continue
            fill = {"public": (233, 226, 210), "staff": (222, 225, 228), "stair": (222, 225, 228),
                    "secure": (236, 214, 214), "basement": (214, 214, 214)}[zone]
            a, b = P(rx0, rz1), P(rx1, rz0)
            g.rectangle([a, b], fill=fill, outline=(90, 90, 90), width=5)
            g.text((a[0] + 8, a[1] + 6), name, fill=(70, 70, 70), font=fs)
        if fy == 0.0:
            g.text(P(0.3, 16.6), "Alley", fill=(90, 90, 90), font=fs)
            g.text(P(0.3, -0.7), "Street", fill=(90, 90, 90), font=fs)
        for i, row in enumerate(sched, 1):
            hx, hy, hz = row["hinge_unity"]
            if abs(hy - fy) > 0.1:
                continue
            yaw = math.radians(row["yaw"])
            lx = (math.cos(yaw), -math.sin(yaw))          # leaf direction in plan (Unity x, z)
            oy_ = (-lx[1], lx[0])                          # local +y (stop side) in plan
            op = (-oy_[0], -oy_[1])                        # opening side
            c = COL[kind(row)]
            closed = (hx + lx[0] * 1.06, hz + lx[1] * 1.06)
            opened = (hx + op[0] * 1.06, hz + op[1] * 1.06)
            g.line([P(hx - lx[0] * 0.02, hz - lx[1] * 0.02), P(hx + lx[0] * 1.08, hz + lx[1] * 1.08)], fill=(245, 244, 240), width=9)
            pts = [P(hx + 1.06 * (math.cos(t) * lx[0] + math.sin(t) * op[0]), hz + 1.06 * (math.cos(t) * lx[1] + math.sin(t) * op[1]))
                   for t in [k * math.pi / 40 for k in range(21)]]
            g.line(pts, fill=c, width=2)
            g.line([P(hx, hz), P(*opened)], fill=c, width=6)
            g.ellipse([P(hx, hz)[0] - 6, P(hx, hz)[1] - 6, P(hx, hz)[0] + 6, P(hx, hz)[1] + 6], fill=(30, 30, 30))
            mid = (hx + lx[0] * 0.53, hz + lx[1] * 0.53)
            k = kind(row)
            if k == "key":    # one-sided: a bar on the outside face only
                side = oy_ if row["face_plus_y"] == "Alley" else op
                g.line([P(mid[0] + side[0] * 0.18 - lx[0] * 0.3, mid[1] + side[1] * 0.18 - lx[1] * 0.3),
                        P(mid[0] + side[0] * 0.18 + lx[0] * 0.3, mid[1] + side[1] * 0.18 + lx[1] * 0.3)], fill=c, width=7)
            elif k != "none":
                for sd in (oy_, op):
                    g.line([P(mid[0] + sd[0] * 0.18 - lx[0] * 0.3, mid[1] + sd[1] * 0.18 - lx[1] * 0.3),
                            P(mid[0] + sd[0] * 0.18 + lx[0] * 0.3, mid[1] + sd[1] * 0.18 + lx[1] * 0.3)], fill=c, width=7)
            if "SM_Door_Reader_A" in row["devices"]:
                for sd in (oy_, op):
                    q = P(hx + lx[0] * 1.156 + sd[0] * 0.13, hz + lx[1] * 1.156 + sd[1] * 0.13)
                    g.rectangle([q[0] - 3, q[1] - 7, q[0] + 3, q[1] + 7], fill=(25, 25, 25))
            if "SM_Door_Reader_B" in row["devices"]:
                for sd in (oy_, op):
                    q = P(hx + lx[0] * 1.18 + sd[0] * 0.16, hz + lx[1] * 1.18 + sd[1] * 0.16)
                    g.rectangle([q[0] - 9, q[1] - 9, q[0] + 9, q[1] + 9], fill=(25, 25, 25))
                    g.text((q[0] - 5, q[1] - 10), "2", fill=(255, 255, 255), font=fs)
            if row["alarmed"].startswith("Yes"):
                q = P(hx + lx[0] * 0.53 + oy_[0] * 0.42, hz + lx[1] * 0.53 + oy_[1] * 0.42)
                g.ellipse([q[0] - 13, q[1] - 13, q[0] + 13, q[1] + 13], fill=(205, 45, 45))
                g.text((q[0] - 7, q[1] - 11), "A", fill=(255, 255, 255), font=fb)
            q = P(hx + lx[0] * 0.53 - op[0] * 0.45, hz + lx[1] * 0.53 - op[1] * 0.45)
            if row["face_plus_y"] == "Alley" or row["door"] in ("Stockroom Door", "Strong Room Door"):
                q = P(hx + lx[0] * 0.25 + op[0] * 0.3, hz + lx[1] * 0.25 + op[1] * 0.3)
            g.ellipse([q[0] - 15, q[1] - 15, q[0] + 15, q[1] + 15], fill=(255, 255, 255), outline=(30, 30, 30), width=2)
            g.text((q[0] - (6 if i < 10 else 11), q[1] - 11), str(i), fill=(20, 20, 20), font=fb)
    lx0, ly = 1000, 790
    g.text((lx0, ly), "Key", fill=(20, 20, 20), font=fb)
    for j, (k, label) in enumerate((("none", "no lock: opens both sides"), ("card1", "card level 1 or tool, both sides"),
                                    ("card2", "card level 2 or tool, both sides"),
                                    ("secure", "secure: card level 2 or tool both sides, maglock on lockdown"),
                                    ("key", "key or tool from outside only; thumb turn inside"))):
        y = ly + 35 + j * 32
        g.line([(lx0, y + 10), (lx0 + 50, y + 10)], fill=COL[k], width=7)
        g.text((lx0 + 65, y), label, fill=(40, 40, 40), font=fs)
    y = ly + 35 + 5 * 32
    g.text((lx0, y), "Bars beside a leaf: the faces its lock holds on.  Arc: the swing.  Black dot: hinge (pivot).", fill=(40, 40, 40), font=fs)
    g.text((lx0, y + 28), "Readers: thin bar = SM_Door_Reader_A (level 1 mullion), square with 2 = SM_Door_Reader_B "
                          "(level 2).  Red A: on the alarm panel.", fill=(40, 40, 40), font=fs)
    # The two readers side by side, from the round's 1 m detail views.
    tiles = [("SM_Door_Reader_A (card level 1)", "detail_Card_BOH_L1_corridor_Door_Reader_A.jpg"),
             ("SM_Door_Reader_B (card level 2)", "detail_Card_BOH_corridor_Door_Reader_B.jpg")]
    for j, (label, fn) in enumerate(tiles):
        path = os.path.join(OUT, fn)
        if os.path.isfile(path):
            t = Image.open(path)
            t = t.crop((t.width // 2 - 300, t.height // 2 - 220, t.width // 2 + 300, t.height // 2 + 220)).resize((300, 220))
            img.paste(t, (lx0 + j * 320, y + 70))
            g.text((lx0 + j * 320, y + 295), label, fill=(40, 40, 40), font=fs)
    cols = [("#", 36), ("Door", 190), ("Leaf / frame / ironmongery", 520), ("Lock (LockTable)", 330),
            ("Blocks", 440), ("Alarmed", 300), ("Opens into", 140), ("Swing check (builder 90 deg)", 0)]
    ty = 1395
    x = 40
    widths = [c[1] for c in cols]
    g.rectangle([30, ty - 8, W - 30, ty + 30], fill=(40, 40, 40))
    for (name, wdt) in cols:
        g.text((x, ty), name, fill=(255, 255, 255), font=fb)
        x += wdt
    for i, row in enumerate(sched, 1):
        y = ty + 40 + (i - 1) * 88
        if i % 2 == 0:
            g.rectangle([30, y - 6, W - 30, y + 80], fill=(232, 231, 226))
        sw = swing[row["door"]]["summary"]
        check = ("Hardware clear to 90." if sw["hardware_clear_to_90"] else "HARDWARE HITS.") + \
                (" Leaf body clear to 90." if sw["leaf_first_hit_angle"] is None else
                 f" Leaf body into hinge reveal from {sw['leaf_first_hit_angle']} deg, max {sw['leaf_max_depth_mm']} mm.") + \
                f" Other way: stops at {sw['reverse_blocked_at']} deg."
        cells = [str(i), row["door"],
                 f"{row['leaf'][8:]} / {row['frame'][8:]} / " +
                 (row['ironmongery'][8:] if row['ironmongery'].startswith("SM_") else row['ironmongery']) +
                 ("\n+ " + ", ".join(sorted({d[3:] for d in row["devices"]})) if row["devices"] else ""),
                 row["lock"], row["blocks"], row["alarmed"], row["swings_into"], check]
        x = 40
        for (name, wdt), cell in zip(cols, cells):
            width = (wdt or (W - 60 - x)) - 12
            lines = []
            for para in cell.split("\n"):
                words, cur = para.split(" "), ""
                for w_ in words:
                    t = (cur + " " + w_).strip()
                    if g.textlength(t, font=fs) > width:
                        lines.append(cur)
                        cur = w_
                    else:
                        cur = t
                lines.append(cur)
            g.text((x, y), "\n".join(lines[:4]), fill=(25, 25, 25), font=fs, spacing=3)
            x += wdt
    compare(data)
    path = os.path.join(OUT, "door_schedule.png")
    img.save(path)
    img.convert("RGB").resize((1920, int(img.height * 1920 / img.width))).save(path[:-4] + ".jpg", quality=90)
    print("wrote", path)


if __name__ == "__main__":
    main()
