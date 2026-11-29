"""Fit the comparison camera to the layout's fit points (docs/level/L1_block.json, camera.fit_points).

Least squares (Levenberg-Marquardt, numpy) over position, yaw, pitch and focal length; the principal point stays at
the image centre, so the result is a plain Unity camera without lens shift. Writes Tools/level/camera_fit.json, which
build_block.py picks up: run build_block.py again afterwards.

Usage: python calibrate.py
"""
import json
import math
import os

import numpy as np

import l1cam

HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK = os.path.join(HERE, "..", "..", "docs", "level", "L1_block.json")


def cam_of(p, base):
    c = dict(base)
    c.update(pos=[p[0], p[1], p[2]], yaw_deg=p[3], pitch_deg=p[4], focal_px=p[5], cx=base["width"] / 2, cy=base["height"] / 2)
    return c


def residuals(p, base, pts):
    c = cam_of(p, base)
    out = []
    for pt in pts:
        q = l1cam.project(c, pt["world"])
        if q is None:
            out += [1e4, 1e4]
        else:
            out += [q[0] - pt["px"][0], q[1] - pt["px"][1]]
    return np.array(out)


def fit(base, pts):
    p = np.array(base["pos"] + [base["yaw_deg"], base["pitch_deg"], base["focal_px"]], float)
    lam = 1e-3
    r = residuals(p, base, pts)
    cost = r @ r
    for _ in range(300):
        jac = np.zeros((len(r), len(p)))
        for i in range(len(p)):
            d = np.zeros(len(p))
            d[i] = 1e-4 * max(1.0, abs(p[i]))
            jac[:, i] = (residuals(p + d, base, pts) - r) / d[i]
        a, g = jac.T @ jac, jac.T @ r
        improved = False
        while lam < 1e12:
            step = np.linalg.solve(a + lam * np.diag(np.diag(a) + 1e-9), -g)
            rn = residuals(p + step, base, pts)
            cn = rn @ rn
            if cn < cost:
                p, r, cost, lam, improved = p + step, rn, cn, lam * 0.3, True
                break
            lam *= 10
        if not improved or np.linalg.norm(step) < 1e-9:
            break
    return p, r


if __name__ == "__main__":
    with open(BLOCK, encoding="utf-8") as fh:
        block = json.load(fh)
    base = {k: block["camera"][k] for k in ("pos", "yaw_deg", "pitch_deg", "focal_px", "cx", "cy", "width", "height")}
    pts = block["camera"]["fit_points"]
    p, r = fit(base, pts)
    cam = cam_of([round(v, 3) for v in p[:3]] + [round(p[3], 3), round(p[4], 3), round(p[5], 1)], base)
    rms = math.sqrt(float(r @ r) / (len(r) / 2))
    print("camera", json.dumps(cam))
    print("rms %.1f px over %d points" % (rms, len(pts)))
    for pt, i in zip(pts, range(0, len(r), 2)):
        print("  %-42s dx %+6.1f dy %+6.1f" % (pt["name"], r[i], r[i + 1]))
    with open(os.path.join(HERE, "camera_fit.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"camera": cam, "rms_px": round(rms, 2), "points": len(pts),
                   "note": "written by calibrate.py; read by build_block.py"}, fh, indent=1)
        fh.write("\n")
