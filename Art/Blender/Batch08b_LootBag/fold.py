"""Batch08b: folding the flattened bag in thirds (kinematic, on the simulated flat shell).

The `flat` cloth run presses the empty, closed bag flat (about 16 mm, crumpled). That shell is folded here the way a
crew folds a duffel to pack it: the two outer thirds tucked under the middle (two folds across the width), then the
whole stack folded under in half along its length. Each fold maps the sheet round a roll: a point at arc length u past
the fold line and height h in the stack goes to radius (R - h) round the roll's axis, and past half a turn it lies back
on the stack (z = 2R - h). R is chosen so the folded layer lands on the stack it folds onto with 4 mm of air at least
(R >= layer thickness + 4 mm): the rolls are the soft, thick fold edges of real fabric, the layers keep the crumple the
solver gave them. Then the shoulder strap, wrapped once round the middle, pulls the pack in by up to 6 mm.
"""

import math

import numpy as np


def align(rest, co):
    """Undo the drift of the flat run: best-fit rotation (in plan) of the deformed shell onto the rest pattern,
    centred on the origin, lowest point on z = 0."""
    r = rest[:, :2] - rest[:, :2].mean(axis=0)
    d = co[:, :2] - co[:, :2].mean(axis=0)
    th = math.atan2((r[:, 0] * d[:, 1] - r[:, 1] * d[:, 0]).sum(), (r[:, 0] * d[:, 0] + r[:, 1] * d[:, 1]).sum())
    c, s = math.cos(-th), math.sin(-th)
    out = co.copy()
    out[:, 0] = c * d[:, 0] - s * d[:, 1]
    out[:, 1] = s * d[:, 0] + c * d[:, 1]
    out[:, 2] -= out[:, 2].min()
    return out, math.degrees(th)


def fold(co, axis, at, side, under=True, clearance=0.004, log=None):
    """Fold the part of the sheet on `side` (+1: coordinate > at, -1: < at) round a roll at `at`, under the stack
    (under=True) or over it. Returns the new positions and the roll radius."""
    co = co.copy()
    zmax = co[:, 2].max()
    h_all = (zmax - co[:, 2]) if under else co[:, 2].copy()
    u = side * (co[:, axis] - at)
    part = u > 0
    t_layer = h_all[part].max() if part.any() else 0.0
    near = (~part) & (np.abs(u) < 0.06)
    s_stack = h_all[near].max() if near.any() else t_layer
    R = max((s_stack + t_layer) / 2.0, t_layer + clearance)
    h = h_all[part]
    uu = u[part]
    th = np.minimum(uu / R, math.pi)
    on_roll = uu <= math.pi * R
    U = np.where(on_roll, (R - h) * np.sin(th), -(uu - math.pi * R))
    Wv = np.where(on_roll, R - (R - h) * np.cos(th), 2 * R - h)
    co[part, axis] = at + side * U
    if under:
        co[part, 2] = zmax - Wv
    else:
        co[part, 2] = Wv
    co[:, 2] -= co[:, 2].min()
    if log:
        log(f"  fold axis {'xy'[axis]} at {at:+.3f} side {side:+d}: layer {t_layer * 1000:.1f} mm on stack "
            f"{s_stack * 1000:.1f} mm, roll radius {R * 1000:.1f} mm")
    return co, R


def fold_in_thirds(rest, co, log=None):
    co, spin = align(rest, co)
    info = {"flat_spin_removed_deg": round(spin, 2), "flat_size_m": [round(float(v), 4) for v in co.max(axis=0) - co.min(axis=0)]}
    x0, x1 = co[:, 0].min(), co[:, 0].max()
    a, b = x0 + (x1 - x0) / 3, x1 - (x1 - x0) / 3
    co, r1 = fold(co, 0, a, -1, log=log)
    co, r2 = fold(co, 0, b, +1, log=log)
    y0, y1 = co[:, 1].min(), co[:, 1].max()
    ym = (y0 + y1) / 2
    co, r3 = fold(co, 1, ym, +1, log=log)
    # centre the pack on the origin
    c = (co.min(axis=0) + co.max(axis=0)) / 2
    co[:, 0] -= c[0]
    co[:, 1] -= c[1]
    info["rolls_mm"] = [round(r * 1000, 1) for r in (r1, r2, r3)]
    return co, info


def strap_squeeze(co, y_s, depth=0.006, half=0.045):
    """The strap round the pack at y = y_s pulls the top and the sides in (up to `depth`), fading over `half`."""
    co = co.copy()
    zc = (co[:, 2].min() + co[:, 2].max()) / 2
    zt = co[:, 2].max() - zc
    xc = (co[:, 0].min() + co[:, 0].max()) / 2
    xt = co[:, 0].max() - xc
    g = np.exp(-((co[:, 1] - y_s) / half) ** 2)
    up = co[:, 2] > zc
    co[up, 2] = zc + (co[up, 2] - zc) * (1 - depth / zt * g[up])
    co[:, 0] = xc + (co[:, 0] - xc) * (1 - 0.5 * depth / xt * g)
    return co