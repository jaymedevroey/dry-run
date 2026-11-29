"""Writes Tools/level/compare_fixture.json: the expected pixel positions of a few world points through the L1
comparison camera, computed with l1cam.py. The EditMode test CompareCameraTests renders cubes at the same points with
CompareCamera's conversion and checks that they land within 2 px of these numbers.

Usage: python Tools/level/make_compare_fixture.py   (run from anywhere; rewrites the fixture from L1_block.json)
"""
import json
import os

import l1cam

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
BLOCK = os.path.join(ROOT, "docs", "level", "L1_block.json")
OUT = os.path.join(HERE, "compare_fixture.json")

NAMED = ["Jeweller arris, pavement", "Jeweller south-east corner, cornice top", "Railing corner post, top",
         "Cottage corner at the yard, pavement", "Cafe / terrace house 1, pavement", "Basement grille, east foot"]
BACKPROJECTED = [("frame centre", (1344, 760)), ("top left", (250, 200)), ("top right", (2450, 200)),
                 ("bottom left", (250, 1350)), ("bottom right", (2450, 1350))]
DEPTH_M = 85.0


def main():
    with open(BLOCK, encoding="utf-8") as fh:
        block = json.load(fh)
    cam = block["camera"]
    points = []
    for name in NAMED:
        pt = next(p for p in cam["fit_points"] + cam["check_points"] if p["name"] == name)
        points.append((name, pt["world"]))
    for name, px in BACKPROJECTED:
        d = l1cam.ray(cam, px)
        t = DEPTH_M / cam["focal_px"]
        points.append(("back-projected " + name, [cam["pos"][i] + t * d[i] for i in range(3)]))
    out = {"note": "Made by Tools/level/make_compare_fixture.py with l1cam.project; do not edit by hand.",
           "camera": {k: cam[k] for k in ("pos", "yaw_deg", "pitch_deg", "focal_px", "cx", "cy", "width", "height")},
           "points": []}
    for name, world in points:
        u, v, depth = l1cam.project(cam, world)
        assert 80 < u < cam["width"] - 80 and 80 < v < cam["height"] - 80, name
        out["points"].append({"name": name, "world": [round(c, 4) for c in world],
                              "px": [round(u, 3), round(v, 3)], "depth": round(depth, 3)})
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=2)
        fh.write("\n")
    for p in out["points"]:
        print("%-45s world %-34s px (%8.2f, %8.2f) depth %6.1f" % (p["name"], p["world"], p["px"][0], p["px"][1], p["depth"]))


if __name__ == "__main__":
    main()
