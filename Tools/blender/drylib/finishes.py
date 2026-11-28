"""Real finishes for first-person weapons (BatchW1 round 5 onward; Art/Blender/BatchW1_Firearms/METHOD.md).

One table for every firearm of the game: a builder names the finish of each material class, it never types an
albedo. Values are the finish as it leaves the factory, in the art bible's material contract (sRGB albedo with no
light in it, metallic 0 or 1, smoothness 0..1; ART_BIBLE 3.2 and 4).

The rule this module enforces (round 4 ruling, method change 2):
    Readability comes from light, never from a lighter finish. A dark slide whose rear face renders black in a
    review is a lighting problem (nothing bright behind the eye for it to reflect; in the game a viewmodel fill
    light and a reflection probe), not an albedo problem. A class may be darker than its finish (grime, a deeper
    blue), never lighter; steel is told from polymer by smoothness, not by a lighter colour. Bright metal appears
    only where wear exposes it (wear.py: edges and rubbed regions only brighten), never as a base colour.

    classes([...])    material classes for a weapon from finish names (checked)
    check(classes)    raises FinishError when a class is lighter than its finish, off its smoothness range, has a
                      colour cast its finish does not have, or puts metallic on a dielectric finish
"""

FINISHES = {
    # name: albedo sRGB, metallic, smoothness (default, min, max), metal floor luma (sRGB 0..255), note
    "nitride_black": dict(albedo="#37383A", metallic=1, smooth=(0.42, 0.38, 0.46), floor=55,
                          note="salt-bath nitride / nDLC on a striker pistol's slide and barrel: near-black, neutral, "
                               "satin. Same finish on the barrel: bright only where it rubs (hood, lugs, crown ring)"),
    "black_oxide": dict(albedo="#363739", metallic=1, smooth=(0.46, 0.40, 0.52), floor=52,
                        note="small steel parts: controls, pins, springs, screws, guide rod"),
    "blued": dict(albedo="#33373D", metallic=1, smooth=(0.55, 0.48, 0.65), floor=50,
                  note="hot-blued carbon steel (revolver frame and cylinder, shotgun receiver and barrel): blue-black, "
                       "the only finish with a cool cast"),
    "parkerised": dict(albedo="#45463F", metallic=0, smooth=(0.22, 0.16, 0.28), floor=0, mottle=(0.10, 0.45),
                       note="manganese or zinc phosphate (stamped receivers, military furniture): matte grey-green, a "
                            "crystalline coat over the steel, so dielectric; wear exposes steel through it"),
    "stainless_satin": dict(albedo="#9EA1A3", metallic=1, smooth=(0.55, 0.48, 0.62), floor=140,
                            note="bead-blasted or satin stainless (revolver option, barrels)"),
    "aluminium_anodised_black": dict(albedo="#2E2F31", metallic=0, smooth=(0.36, 0.30, 0.42), floor=0,
                                     note="hard-anodised receivers and rails: the dyed oxide is dielectric"),
    "aluminium_bare": dict(albedo="#B9BBBD", metallic=1, smooth=(0.50, 0.40, 0.60), floor=160,
                           note="machined aluminium where anodising is worn through"),
    "polymer": dict(albedo="#383838", metallic=0, smooth=(0.28, 0.25, 0.32), floor=0,
                    note="glass-filled nylon frames, triggers, magazines (matte; steel reads smoother than it). Luma 56: "
                         "a nitrided slide (55.9) is no lighter than its frame (review round 4 item 1)"),
    "polymer_textured": dict(albedo="#383838", metallic=0, smooth=(0.22, 0.16, 0.26), floor=0,
                             note="moulded grip texture zone of a polymer frame"),
    "polymer_coloured": dict(albedo="#A0602E", metallic=0, smooth=(0.40, 0.34, 0.46), floor=0,
                             note="a coloured moulding (magazine follower); the albedo is the part's dye: name it"),
    "paint_white": dict(albedo="#E2E2DC", metallic=0, smooth=(0.40, 0.32, 0.48), floor=0,
                        note="sight inserts and dots (never pure white: ART_BIBLE 3.2)"),
    "rubber": dict(albedo="#2A2A2A", metallic=0, smooth=(0.12, 0.06, 0.18), floor=0,
                   note="recoil pads, grip sleeves"),
    "walnut_oiled": dict(albedo="#5A3A26", metallic=0, smooth=(0.45, 0.38, 0.55), floor=0,
                         note="oiled walnut stock and fore-end: base of the grain (dark #3E2718, light #7A5236); "
                              "proven on a 10 cm sample before a weapon relies on it (METHOD 12)"),
    "laminate": dict(albedo="#6E4A30", metallic=0, smooth=(0.50, 0.42, 0.58), floor=0,
                     note="birch or beech laminate furniture, lacquered"),
    "brass": dict(albedo="#B08D57", metallic=1, smooth=(0.58, 0.50, 0.66), floor=120, note="cartridge cases"),
    "copper": dict(albedo="#B87A5E", metallic=1, smooth=(0.60, 0.52, 0.68), floor=110, note="bullet jackets"),
    "steel_bare": dict(albedo="#8E9092", metallic=1, smooth=(0.62, 0.55, 0.70), floor=120,
                       note="bare steel where a finish never was or is machined off on purpose (a crown's polished "
                            "ring, a feed ramp); also the colour wear rubs through to"),
    "marking": dict(albedo="#4A4B4C", metallic=1, smooth=(0.38, 0.30, 0.44), floor=55,
                    note="laser-etched markings in a black finish: slightly lighter, rougher"),
}


class FinishError(ValueError):
    pass


def walnut_albedo(pos_mm, axis=(0.0, 1.0, 0.0), seed=3, log_centre_mm=(-70.0, -160.0), ring_mm=1.7):
    """Oiled walnut base colour per texel (sRGB 0..1, no light in it), from real-space position (n, 3) in mm.
    Grain runs along `axis` (the stock or fore-end axis): growth rings are distances from a virtual log centre in the
    plane across the axis (cut at an angle, so a flat face shows long cathedral and straight-grain bands), wobbled
    slowly along the axis; late wood is darker; open pores are fine dark streaks stretched along the axis. Range
    between the finish's dark #3E2718 and light #7A5236 (METHOD 0.8; proven on the 10 cm sample, samples_r5.py)."""
    import numpy as np
    from .wear import fbm3, noise3, hex_srgb
    a = np.asarray(axis, dtype=np.float64)
    a /= np.linalg.norm(a)
    helper = np.array([0.0, 0.0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(helper, a)
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    p = np.asarray(pos_mm, dtype=np.float64)
    s, pu, pv = p @ a, p @ u, p @ v
    # rings: distance from the log centre, the log axis tilted 4 deg to the grain axis (bands run out on a face)
    du = pu - log_centre_mm[0] + s * 0.07
    dv = pv - log_centre_mm[1]
    r = np.sqrt(du * du + dv * dv)
    # rings wander slowly along the grain and unevenly across it (a real board's rings are neither straight nor
    # evenly spaced: a sample with 2.2 cycles of wobble read as stacked planks)
    wob = fbm3(np.stack([pu * 0.2, s * 0.02, pv * 0.2], -1), 6.0, seed) - 0.5
    wid = fbm3(np.stack([pu * 0.05, s * 0.01, pv * 0.05], -1), 4.0, seed + 2) - 0.5
    ph = r / (ring_mm * (1.0 + 0.6 * wid)) + 5.0 * wob
    f = ph - np.floor(ph)
    late = 0.7 * np.clip((f - 0.62) / 0.3, 0, 1) ** 1.5       # late wood: the darker part of each ring
    # pores: short dark streaks along the axis (anisotropic noise: 40 x longer along the grain)
    pq = np.stack([pu / 0.18, s / 7.0, pv / 0.18], -1)
    pore = np.clip((noise3(pq, 1.0, seed + 5) - 0.78) * 6.0, 0, 1)
    # figure: slow light and dark patches (heartwood colour variation)
    fig = fbm3(np.stack([pu, s * 0.25, pv], -1), 14.0, seed + 9)
    dark, light = hex_srgb("#3E2718"), hex_srgb("#7A5236")
    t = np.clip(0.48 + 0.45 * (fig - 0.5) - 0.5 * late - 0.35 * pore, 0, 1)
    return dark[None, :] * (1 - t[:, None]) + light[None, :] * t[:, None]


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luma(h):
    r, g, b = _rgb(h)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def cast(h):
    """Spread between the channels (sRGB 0..255): the colour cast of a near-neutral finish."""
    c = _rgb(h)
    return max(c) - min(c)


def classes(spec):
    """spec: list of dicts with name, finish, optional smooth, albedo (only darker or equal), desc.
    Returns the material classes (name, albedo, metallic, smooth, metal_floor_luma, finish, desc), checked."""
    out = []
    for s in spec:
        if s["finish"] not in FINISHES:
            raise FinishError(f"{s['name']}: unknown finish {s['finish']!r} (drylib.finishes.FINISHES)")
        f = FINISHES[s["finish"]]
        c = dict(name=s["name"], finish=s["finish"], albedo=s.get("albedo", f["albedo"]), metallic=f["metallic"],
                 smooth=s.get("smooth", f["smooth"][0]), desc=s.get("desc", f["note"]),
                 grime=s.get("grime", True))
        if f.get("mottle"):
            c["mottle"] = f["mottle"]      # (luma amplitude, cell mm): the finish's own fine surface pattern
        if f["metallic"]:
            c["metal_floor_luma"] = f["floor"]
        out.append(c)
    check(out)
    return out


def check(cls):
    """The finish rule on a class table: raises FinishError with every fault found."""
    faults = []
    for c in cls:
        f = FINISHES.get(c.get("finish"))
        if f is None:
            faults.append(f"{c['name']}: no finish named (every class names a FINISHES entry)")
            continue
        if luma(c["albedo"]) > luma(f["albedo"]) + 1.0:
            faults.append(f"{c['name']}: albedo {c['albedo']} (luma {luma(c['albedo']):.0f}) is lighter than its "
                          f"finish {c['finish']} {f['albedo']} (luma {luma(f['albedo']):.0f}): readability comes "
                          f"from light, never from a lighter finish")
        if cast(c["albedo"]) > cast(f["albedo"]) + 3 and c["finish"] != "polymer_coloured":
            faults.append(f"{c['name']}: albedo {c['albedo']} has a colour cast ({cast(c['albedo'])}) its finish "
                          f"{c['finish']} does not have ({cast(f['albedo'])})")
        lo, hi = f["smooth"][1], f["smooth"][2]
        if not lo <= c["smooth"] <= hi:
            faults.append(f"{c['name']}: smoothness {c['smooth']} outside {c['finish']} {lo}..{hi}")
        if int(c["metallic"]) != int(f["metallic"]):
            faults.append(f"{c['name']}: metallic {c['metallic']} but {c['finish']} is {f['metallic']}")
    if faults:
        raise FinishError("finish rule:\n  " + "\n  ".join(faults))
    return True
