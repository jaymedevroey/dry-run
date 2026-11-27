"""Batch08b: folding the flattened bag in thirds (kinematic, on the simulated flat shell).

The `flat` cloth run presses the empty, closed bag flat (about 16 mm, crumpled). That shell is folded here the way a
crew folds a duffel to pack it: the two end thirds tucked under the middle. Each fold maps the sheet round a roll: a point at arc length u past
the fold line and height h in the stack goes to radius (R - h) round the roll's axis, and past half a turn it lies back
on the stack (z = 2R - h). R is chosen so the folded layer lands on the stack it folds onto with 4 mm of air at least
(R >= layer thickness + 4 mm): the rolls are the soft, thick fold edges of real fabric, the layers keep the crumple the
solver gave them. Then the shoulder strap, wrapped once round the middle, pulls the pack in by up to 6 mm.
Round 1 folds the length in thirds only (a third fold across the width made the pack 143 mm thick and chaotic).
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
    y0, y1 = co[:, 1].min(), co[:, 1].max()
    a, b = y0 + (y1 - y0) / 3, y1 - (y1 - y0) / 3
    co, r1 = fold(co, 1, a, -1, log=log)
    co, r2 = fold(co, 1, b, +1, log=log)
    # centre the pack on the origin
    c = (co.min(axis=0) + co.max(axis=0)) / 2
    co[:, 0] -= c[0]
    co[:, 1] -= c[1]
    info["rolls_mm"] = [round(r * 1000, 1) for r in (r1, r2)]
    return co, info


def strap_squeeze(co, x_s, depth=0.006, half=0.045):
    """The strap round the pack at x = x_s pulls the top and the ends in (up to `depth`), fading over `half`."""
    co = co.copy()
    zc = (co[:, 2].min() + co[:, 2].max()) / 2
    zt = co[:, 2].max() - zc
    yc = (co[:, 1].min() + co[:, 1].max()) / 2
    yt = co[:, 1].max() - yc
    g = np.exp(-((co[:, 0] - x_s) / half) ** 2)
    up = co[:, 2] > zc
    co[up, 2] = zc + (co[up, 2] - zc) * (1 - depth / zt * g[up])
    co[:, 1] = yc + (co[:, 1] - yc) * (1 - 0.5 * depth / yt * g)
    return co

# ---------------------------------------------------------------- round 3: the rolled bag (computed, by the review's
# method): the pressed flat run rolled along an Archimedean spiral whose turns lie a fixed gap apart, so no two layers
# can meet; the long edges are turned in first so the roll ends show folded fabric, not a cut edge.

def roll_spiral(rest, co, log=None, crumple=0.35, tuck=0.045, core=0.022, gap_extra=0.010):
    co, spin = align(rest, co)
    info = {"flat_spin_removed_deg": round(spin, 2), "flat_size_m": [round(float(v), 4) for v in co.max(axis=0) - co.min(axis=0)]}
    # keep the fine crumple of the press low: the sheet's height is scaled towards the floor (it read as foil)
    co[:, 2] = co[:, 2] * crumple
    # turn both long edges in over the top (the roll's ends close with the fabric's own folded edge)
    x0, x1 = co[:, 0].min(), co[:, 0].max()
    co, r1 = fold(co, 0, x0 + tuck, -1, under=False, clearance=0.002, log=log)
    co, r2 = fold(co, 0, x1 - tuck, +1, under=False, clearance=0.002, log=log)
    T = float(co[:, 2].max() - co[:, 2].min())
    co[:, 2] -= co[:, 2].min()
    g = T + gap_extra                       # one turn outward per sheet thickness plus the gap
    y0 = co[:, 1].min()
    u = co[:, 1] - y0                       # arc length along the roll, from the core
    h = co[:, 2]                            # height in the sheet: radially outward (the zip side ends outside)
    k = g / (2 * math.pi)
    th = (-core + np.sqrt(core * core + 2 * k * u)) / k
    th_end = float(th.max())
    phase = -th_end - math.pi / 2           # the free outer end lies at the bottom, under the roll's weight
    a = th + phase
    r = core + k * th + h
    out = co.copy()
    out[:, 1] = r * np.cos(a)
    out[:, 2] = r * np.sin(a)
    out[:, 2] -= out[:, 2].min()
    out[:, 1] -= (out[:, 1].min() + out[:, 1].max()) / 2
    out[:, 0] -= (out[:, 0].min() + out[:, 0].max()) / 2
    info.update({"crumple_scale": crumple, "edge_tuck_m": tuck, "sheet_thickness_m": round(T, 4), "turn_gap_m": round(g, 4),
                 "core_radius_m": core, "turns": round(th_end / (2 * math.pi), 2), "outer_radius_m": round(float(r.max()), 4),
                 "tuck_rolls_mm": [round(r1 * 1000, 1), round(r2 * 1000, 1)]})
    if log:
        log(f"  roll: {info}")
    return out, info


def roll_squeeze(co, x_s, depth=0.006, half=0.04):
    """The strap round the roll at x = x_s draws it in radially by up to `depth`."""
    co = co.copy()
    yc = (co[:, 1].min() + co[:, 1].max()) / 2
    zc = (co[:, 2].min() + co[:, 2].max()) / 2
    R = max(co[:, 1].max() - yc, co[:, 2].max() - zc)
    g = np.exp(-((co[:, 0] - x_s) / half) ** 2)
    dy, dz = co[:, 1] - yc, co[:, 2] - zc
    rr = np.sqrt(dy * dy + dz * dz) + 1e-9
    f = 1 - depth / R * g * (rr / R)
    co[:, 1] = yc + dy * f
    co[:, 2] = zc + dz * f
    co[:, 2] -= co[:, 2].min()
    return co