"""Wear material for baked weapons (W1 round 4 onward; Art/Blender/BatchW1_Firearms/METHOD.md). Additive.

Input: the bake maps of drylib.bake (class index, part index, position, occlusion, convex edge) and a class table.
Output: base colour (sRGB, no light in it), metallic and smoothness, as numpy arrays, plus statistics per class.

Layers, in order, each a weight 0..1 per texel:
    base         the class albedo with low-frequency value noise (+-3 %): moulded or finished stock, no light
    grime        cavities (1 - AO): darker, rougher, less metallic, a non-metal dirt film; strongest in serrations,
                 round pins and controls, where a used gun collects it
    holster      broad rubbing on the regions a holster and a hand touch (a callable mask in real space): metal is
                 polished a little lighter and smoother, polymer gets a satin polish
    edge wear    convex edges (bevel mask) x breakup noise x region weight: metal to bare steel, polymer to a
                 lighter scuffed grey; the region weight puts it on the slide's corners, muzzle and front edges
    scratches    thin streaks in real space along the draw direction on the flanks
Rules held after compositing (and reported): metallic 0 on every non-metal class; non-metal albedo luma inside sRGB
40..235; metal albedo luma not below the class floor.

Round 5 wear rules (method change 4; they hold for every weapon, no rule table can switch them off):
    edge wear and scratches only brighten: a texel they touch is never darker than it was before them (checked
        per texel and repaired; the count before the repair is reported as `wear_darkened_texels_repaired`)
    no dark notches on crowns, bores and muzzles: grime on metal is a smooth film from occlusion alone (no
        breakup noise, at most 45 %), and classes with grime=False (a crown's polished ring, a feed ramp) get none
    bright metal is the finish's own bare steel (drylib.finishes steel_bare), rubbed regions polish lighter and
        smoother in the same neutral grey: wear never adds a colour cast
"""

import numpy as np

from .finishes import FINISHES


def srgb_to_lin(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(np.asarray(c, dtype=np.float64), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hex_srgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def luma(c):
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def value_noise(shape, cells, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((cells + 2, cells + 2))
    ys = np.linspace(0, cells, shape[0], endpoint=False)
    xs = np.linspace(0, cells, shape[1], endpoint=False)
    yi, xi = np.floor(ys).astype(int), np.floor(xs).astype(int)
    fy, fx = ys - yi, xs - xi
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a, b = g[yi][:, xi], g[yi][:, xi + 1]
    c, d = g[yi + 1][:, xi], g[yi + 1][:, xi + 1]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def noise3(pos, cell_mm, seed):
    """Smooth value noise in real space (mm): wear shapes do not follow UV seams."""
    rng = np.random.default_rng(seed)
    G = 64
    g = rng.random((G, G, G))
    p = pos / cell_mm
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    i %= G
    j = (i + 1) % G
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                ix = j[..., 0] if dx else i[..., 0]
                iy = j[..., 1] if dy else i[..., 1]
                iz = j[..., 2] if dz else i[..., 2]
                w = ((f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1])
                     * (f[..., 2] if dz else 1 - f[..., 2]))
                out = out + g[ix, iy, iz] * w
    return out


def fbm3(pos, cell_mm, seed, octaves=3):
    s, a, tot = 0.0, 1.0, 0.0
    for k in range(octaves):
        s = s + a * noise3(pos, cell_mm / (2 ** k), seed + k)
        tot += a
        a *= 0.5
    return s / tot


def scratches(pos, direction, spacing_mm, width_mm, seed, density=0.25):
    """Thin straight streaks along `direction` in real space, broken up so each is a few mm to a few cm long."""
    d = np.asarray(direction, dtype=np.float64)
    d /= np.linalg.norm(d)
    helper = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    a = np.cross(helper, d)
    a /= np.linalg.norm(a)
    b = np.cross(d, a)
    across = pos @ a + 0.35 * (pos @ b)
    along = pos @ d
    jitter = (noise3(pos * np.array([0.2, 0.2, 0.2]), 6.0, seed) - 0.5) * spacing_mm
    ph = (across + jitter) / spacing_mm
    line = np.abs(ph - np.round(ph)) * spacing_mm < width_mm / 2
    lane = np.round(ph)
    keep = noise3(np.stack([lane * 7.1, along / 18.0, lane * 0.37], -1), 1.0, seed + 3) < density
    return (line & keep).astype(np.float64)


def compose(cls_idx, part_idx, pos, ao, edge, used, classes, part_names, rules, seed=7):
    """classes: list of dicts (name, albedo hex, metallic 0/1, smooth, metal_floor_luma optional).
    rules: dict with callables of (pos, part_name_array) -> weight arrays: 'holster', 'edge_region', 'scratch_region',
    and per class 'wear_to' (name of the class an edge wears through to). Returns bc (sRGB), metal, smooth, stats."""
    names = np.array([c["name"] for c in classes])
    alb = np.stack([hex_srgb(c["albedo"]) for c in classes])
    met = np.array([c["metallic"] for c in classes], dtype=np.float64)
    smo = np.array([c["smooth"] for c in classes], dtype=np.float64)
    bc = srgb_to_lin(alb[cls_idx])
    metal = met[cls_idx].copy()
    smooth = smo[cls_idx].copy()
    is_metal = metal > 0.5
    pname = np.array(list(part_names) + ["-"])[np.where(part_idx >= 0, part_idx, len(part_names))]
    # base: low-frequency value variation and fine grain (machining or moulding)
    n_lo = fbm3(pos, 9.0, seed)
    n_hi = noise3(pos, 0.35, seed + 11)
    bc *= (0.97 + 0.06 * n_lo)[..., None]
    # a finish's own fine pattern (drylib.finishes 'mottle': the crystalline coat of a phosphate finish)
    for i, c in enumerate(classes):
        if c.get("mottle"):
            amp, cell = c["mottle"]
            m = cls_idx == i
            if m.any():
                mt = fbm3(pos[m], cell, seed + 21) - 0.5
                bc[m] *= (1.0 + 2.0 * amp * mt)[:, None]
                smooth[m] += 0.08 * mt
    # metal: half the low-frequency smoothness wander (round 4's barrel read as a wrinkled surface at 0.1 m)
    smooth += (n_hi - 0.5) * 0.06 + (n_lo - 0.5) * np.where(is_metal, 0.025, 0.05)
    # grime in cavities: patchy on polymer, a smooth film on metal (patchy grime on a crown reads as chips)
    cav_s = np.clip((0.82 - ao) / 0.5, 0, 1) ** 1.3
    cav = cav_s * np.where(is_metal, 1.0, 0.55 + 0.45 * fbm3(pos, 2.5, seed + 2))
    grime_col = srgb_to_lin(hex_srgb("#2C2A27"))
    no_grime = np.array([not c.get("grime", True) for c in classes])[cls_idx]
    gw = cav * np.where(is_metal, 0.45, 0.75) * (~no_grime)
    bc = bc * (1 - gw[..., None]) + grime_col * gw[..., None]
    smooth = smooth * (1 - gw) + 0.22 * gw
    metal = metal * (1 - 0.6 * gw)
    # holster and hand rubbing
    hol = np.clip(rules["holster"](pos, pname), 0, 1) * (0.5 + 0.5 * fbm3(pos, 6.0, seed + 4))
    rub_m = srgb_to_lin(hex_srgb("#5B5C5D"))
    hm = hol * is_metal * 0.45
    bc = bc * (1 - hm[..., None]) + rub_m * hm[..., None]
    smooth = smooth + hol * np.where(is_metal, 0.12, 0.14)
    # edge wear
    # breakup in 4 mm cells: worn runs a few mm to a few cm long (1.6 mm cells read as a dotted line)
    brk = np.clip((fbm3(pos, 4.0, seed + 5) - 0.42) * 3.0, 0, 1)
    ew = np.clip((edge - 0.08) * 2.6, 0, 1) * brk * np.clip(rules["edge_region"](pos, pname), 0, 1)
    ew *= np.clip((ao - 0.55) * 4.0, 0, 1)
    bare = srgb_to_lin(hex_srgb(FINISHES["steel_bare"]["albedo"]))
    bc_before = bc.copy()
    sm_before = smooth.copy()
    scuff = srgb_to_lin(hex_srgb("#56595D"))
    em = ew * is_metal * 0.8
    bc = bc * (1 - em[..., None]) + bare * em[..., None]
    smooth = smooth * (1 - em) + 0.68 * em
    metal = np.where(is_metal, metal * (1 - em) + em, metal)
    ep = ew * (~is_metal) * 0.7
    bc = bc * (1 - ep[..., None]) + scuff * ep[..., None]
    smooth = smooth - 0.08 * ep
    # scratches
    sr = np.clip(rules["scratch_region"](pos, pname), 0, 1)
    sc = (np.maximum(scratches(pos, (0, 1, 0.12), 2.3, 0.12, seed + 8, 0.18),
                     0.6 * scratches(pos, (0, 1, -0.5), 5.0, 0.09, seed + 9, 0.12)) * sr)
    smm = sc * is_metal * 0.65
    bc = bc * (1 - smm[..., None]) + bare * smm[..., None]
    metal = np.where(is_metal, np.maximum(metal, smm), metal)
    spp = sc * (~is_metal) * 0.5
    bc = bc * (1 - spp[..., None]) + scuff * spp[..., None]
    # wear only brightens: wherever edge wear or a scratch touched a texel, it may not end darker than before
    touched = (ew > 0.02) | (sc > 0.02)
    darker = touched & (luma(bc) < luma(bc_before) - 1e-6)
    n_darkened = int((darker & used).sum())
    bc = np.where(darker[..., None], bc_before, bc)
    smooth = np.where(darker, np.maximum(smooth, sm_before), smooth)
    smooth = np.clip(smooth, 0.05, 0.92)
    # rules: metallic 0 on non-metals, non-metal albedo inside 40..235 sRGB luma, metal not below its floor
    metal = np.where(is_metal, np.clip(metal, 0, 1), 0.0)
    out = lin_to_srgb(bc)
    L = luma(out)
    lo, hi = 40.0 / 255.0, 235.0 / 255.0
    gain = np.where(~is_metal & (L < lo), lo / np.maximum(L, 1e-4), 1.0)
    gain = np.where(~is_metal & (L > hi), hi / np.maximum(L, 1e-4), gain)
    floors = np.array([c.get("metal_floor_luma", 0) / 255.0 for c in classes])[cls_idx]
    gain = np.where(is_metal & (L < floors), floors / np.maximum(L, 1e-4), gain)
    out = np.clip(out * gain[..., None], 0, 1)
    stats = {}
    L = luma(out)
    for i, c in enumerate(classes):
        m = used & (cls_idx == i)
        if m.any():
            stats[c["name"]] = {"texels": int(m.sum()), "albedo_luma_srgb_median": round(float(np.median(L[m])) * 255, 1),
                                "albedo_luma_srgb_min": round(float(L[m].min()) * 255, 1),
                                "albedo_luma_srgb_max": round(float(L[m].max()) * 255, 1),
                                "metallic_mean": round(float(metal[m].mean()), 3),
                                "smoothness_mean": round(float(smooth[m].mean()), 3)}
    stats["_layers_pct_of_used"] = {
        "grime_over_0p3": round(float((used & (gw > 0.3)).sum() / max(used.sum(), 1) * 100), 2),
        "holster_over_0p3": round(float((used & (hol > 0.3)).sum() / max(used.sum(), 1) * 100), 2),
        "edge_wear_over_0p3": round(float((used & (ew > 0.3)).sum() / max(used.sum(), 1) * 100), 2),
        "scratch_texels": round(float((used & (sc > 0.3)).sum() / max(used.sum(), 1) * 100), 2),
        "wear_darkened_texels_repaired": n_darkened}
    Lb = luma(lin_to_srgb(bc_before))
    stats["_wear_rule"] = {"edge_or_scratch_texels": int((touched & used).sum()),
                           "darker_than_before_after_repair": int((touched & used & (L < Lb - 0.5 / 255)).sum())}
    return out, metal, smooth, stats
