"""Camera-match overlay: the layout of docs/level/L1_block.json drawn as a wireframe on the concept image.

Projects building volumes with their roofs and chimneys, openings, kerbs, the quay edge and railing, props and
vehicles as boxes, the playable boundary and the jeweller's hidden parts through the comparison camera, and reports
how far every named fit and check point lands from its place in the image.

Usage: python overlay.py [path to concept_01.png]
Writes docs/level/L1_overlay.jpg and docs/level/L1_overlay.txt.
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw

import l1cam

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
BLOCK = os.path.join(ROOT, "docs", "level", "L1_block.json")
DEFAULT_IMAGE = r"C:\Users\jayme\source\repos\dry-run\docs\reference\tutorial-surroundings\concept_01.png"

COL = {"building": (0, 255, 255), "inferred": (255, 0, 255), "opening": (255, 255, 0), "ground": (60, 255, 60),
       "prop": (255, 140, 0), "vehicle": (255, 60, 60), "boundary": (255, 255, 255), "check": (255, 255, 255)}


class Draw:
    def __init__(self, cam, image):
        self.cam, self.im = cam, image
        self.d = ImageDraw.Draw(image)

    def line(self, a, b, col, width=2):
        p, q = l1cam.project(self.cam, a), l1cam.project(self.cam, b)
        if p and q:
            self.d.line([(p[0], p[1]), (q[0], q[1])], fill=col, width=width)

    def poly(self, pts, col, width=2, close=True):
        n = len(pts)
        for i in range(n if close else n - 1):
            self.line(pts[i], pts[(i + 1) % n], col, width)

    def prism(self, footprint, y0, y1, col, width=2):
        lo = [(p[0], y0, p[1]) for p in footprint]
        hi = [(p[0], y1, p[1]) for p in footprint]
        self.poly(lo, col, width)
        self.poly(hi, col, width)
        for a, b in zip(lo, hi):
            self.line(a, b, col, width)

    def box(self, pos, size, yaw, col, width=2):
        t = math.radians(yaw)
        c, s = math.cos(t), math.sin(t)
        hx, hz = size[0] / 2, size[2] / 2
        fp = [(pos[0] + x * c + z * s, pos[2] - x * s + z * c) for x, z in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
        self.prism(fp, pos[1], pos[1] + size[1], col, width)


def nearest(points, q, k):
    return sorted(points, key=lambda p: (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2)[:k]


def draw_building(dr, b):
    col = COL["inferred"] if b["inferred"] else COL["building"]
    fp, ev = b["footprint"], b["eaves"]
    dr.prism(fp, b["base_y"], ev, col)
    roof = b["roof"]
    if "ridge" in roof and b["ridge"] > ev:
        r0, r1 = roof["ridge"]
        a, c = (r0[0], b["ridge"], r0[1]), (r1[0], b["ridge"], r1[1])
        dr.line(a, c, col)
        if roof.get("hips_to"):
            for h in roof["hips_to"]:
                dr.line(a, (h[0], ev, h[1]), col)
            for p in nearest(fp, r1, 2):
                dr.line(c, (p[0], ev, p[1]), col)
        else:
            for end, pt in ((r0, a), (r1, c)):
                for p in nearest(fp, end, 2):
                    dr.line(pt, (p[0], ev, p[1]), col)
    elif roof.get("top", ev) > ev:
        dr.poly([(p[0], roof["top"], p[1]) for p in fp], col)
    for ch in roof.get("chimneys", []):
        base = b["ridge"] - 0.4
        dr.box((ch["pos"][0], base, ch["pos"][1]), (ch["size"][0], ch["top"] - 0.35 - base, ch["size"][2]), 0, col)
    for dm in roof.get("dormers", []):
        dr.box((dm["pos"][0], ev + 0.2, dm["pos"][1]), (1.2, dm["height"], dm["width"]), 0, col)


def draw_opening(dr, o):
    a, b = o["a"], o["b"]
    pts = [(a[0], o["sill"], a[1]), (b[0], o["sill"], b[1]), (b[0], o["head"], b[1]), (a[0], o["head"], a[1])]
    if o["kind"] == "arch":
        spring, n = o.get("spring", o["head"] * 0.5), 12
        arc = []
        for i in range(n + 1):
            t = math.pi * i / n
            f = (1 - math.cos(t)) / 2
            arc.append((a[0] + (b[0] - a[0]) * f, spring + (o["head"] - spring) * math.sin(t), a[1] + (b[1] - a[1]) * f))
        pts = [(a[0], 0, a[1])] + arc + [(b[0], 0, b[1])]
        dr.poly(pts, COL["opening"], 2, close=False)
        return
    dr.poly(pts, COL["opening"], 2)


def main():
    image_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IMAGE
    with open(BLOCK, encoding="utf-8") as fh:
        block = json.load(fh)
    cam = block["camera"]
    im = Image.open(image_path).convert("RGB")
    dr = Draw(cam, im)
    for g in block["ground"]:
        if g["kind"] in ("pavement", "yard", "bays"):
            dr.poly([(p[0], g["y"], p[1]) for p in g["polygon"]], COL["ground"], 1)
    for k in block["streets"]["kerbs"]:
        dr.poly([(p[0], 0.0, p[1]) for p in k["line"]], COL["ground"], 2, close=False)
    q = block["streets"]["quay"]
    dr.poly([(p[0], 0.0, p[1]) for p in q["coping_outer"]], COL["ground"], 3, close=False)
    dr.poly([(p[0], q["water_y"], p[1]) for p in q["coping_outer"]], COL["ground"], 1, close=False)
    dr.poly([(p[0], q["railing_height"], p[1]) for p in q["railing"]], COL["prop"], 1, close=False)
    def shown(e):
        return "view_" not in e["source"] or "concept_01" in e["source"]
    for b in block["buildings"]:
        if shown(b):
            draw_building(dr, b)
    for o in block["openings"]:
        if shown(o):
            draw_opening(dr, o)
    for p in block["props"]:
        if not shown(p):
            continue
        if p["kind"] == "stair":
            a, b = p["run"]
            for dx in (-p["size"][0] / 2, p["size"][0] / 2):
                dr.line((a[0] + dx, a[2], a[1]), (b[0] + dx, b[2], b[1]), COL["prop"], 2)
        else:
            dr.box(p["pos"], p["size"], p["yaw"], COL["prop"], 1 if p["kind"] == "railing post" else 2)
    for v in block["vehicles"]:
        dr.box(v["pos"], v["size"], v["yaw"], COL["vehicle"], 2)
    seg = block["boundary"]["segments"]
    for s in seg:
        dr.line((s["from"][0], 0.05, s["from"][1]), (s["to"][0], 0.05, s["to"][1]), COL["boundary"], 1)
    lines, worst = [], []
    for group, pts in (("fit", cam["fit_points"]), ("check", cam["check_points"])):
        tot = 0.0
        for pt in pts:
            pr = l1cam.project(cam, pt["world"])
            dx, dy = pr[0] - pt["px"][0], pr[1] - pt["px"][1]
            dist = math.hypot(dx, dy)
            tot += dist * dist
            lines.append("%-5s %-46s image (%4d,%4d) layout (%7.1f,%7.1f) offset %+7.1f %+7.1f = %6.1f px" %
                         (group, pt["name"], pt["px"][0], pt["px"][1], pr[0], pr[1], dx, dy, dist))
            c = (pt["px"][0], pt["px"][1])
            dr.d.ellipse([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], outline=COL["check"], width=2)
            if 0 <= pr[0] < im.size[0] and 0 <= pr[1] < im.size[1]:
                dr.d.line([c, (pr[0], pr[1])], fill=(255, 0, 0), width=3)
        lines.append("%-5s rms %.1f px over %d points" % (group, math.sqrt(tot / len(pts)), len(pts)))
        near = [math.hypot(l1cam.project(cam, pt["world"])[0] - pt["px"][0], l1cam.project(cam, pt["world"])[1] - pt["px"][1]) for pt in pts]
        near = [v for v in near if v < 500]
        if len(near) < len(pts):
            lines.append("%-5s rms %.1f px over the %d points inside the playable block and its set (backdrop points left out)" %
                         (group, math.sqrt(sum(v * v for v in near) / len(near)), len(near)))
    h, v = l1cam.fov_deg(cam)
    head = ["camera pos (%.2f, %.2f, %.2f) yaw %.2f pitch %.2f focal %.0f px, fov %.2f x %.2f deg, principal point (%.0f, %.0f)" %
            (cam["pos"][0], cam["pos"][1], cam["pos"][2], cam["yaw_deg"], cam["pitch_deg"], cam["focal_px"], h, v, cam["cx"], cam["cy"]),
            "white circle: the point in the image; red line: to where the layout puts it",
            "not drawn: the far bank and canal ends taken from views B, C and D (layer FarBank, hidden from this camera), except the terrace B16"]
    out = os.path.join(ROOT, "docs", "level", "L1_overlay.jpg")
    im.save(out, quality=86)
    with open(os.path.join(ROOT, "docs", "level", "L1_overlay.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(head + lines) + "\n")
    print("\n".join(head + lines))
    print("wrote", out)
    scratch = os.path.join(ROOT, "Builds", "map-scratch", "preview")
    os.makedirs(scratch, exist_ok=True)
    im.resize((1600, 905), Image.LANCZOS).save(os.path.join(scratch, "L1_overlay_1600.jpg"), quality=88)


if __name__ == "__main__":
    main()
