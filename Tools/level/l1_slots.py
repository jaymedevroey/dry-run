"""Material slot table of the L1 art for the Unity import (Assets/_Project/Editor/L1ArtImport.cs).

Reads the slot classes where the Blender side defines them, without Blender: drylib.materials (the kit and the earlier
batches), every L1 zone's own python files (dict literals of the form NAME: dict(albedo=..., ...)) and the slot notes of
each zone's placement.json. A slot defined twice takes the kit's value first, then the first zone in batch order, as
Batch40_L1_Assembly/assemble.py does. Writes Tools/level/l1_slots.json:

  {"slots": {name: {"albedo": "#RRGGBB", "metallic": m, "smooth": s, "source": where}}}

Run: python Tools/level/l1_slots.py
"""

import ast
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "l1_slots.json")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def const(node):
    try:
        return ast.literal_eval(node)
    except Exception:
        return None


def spec_of(node):
    """{albedo, metallic, smooth} from dict(albedo=...) or {"albedo": ...}, else None."""
    d = {}
    if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "dict":
        for kw in node.keywords:
            if kw.arg:
                d[kw.arg] = const(kw.value)
    elif isinstance(node, ast.Dict):
        for k, v in zip(node.keys, node.values):
            kk = const(k) if k is not None else None
            if isinstance(kk, str):
                d[kk] = const(v)
    elif isinstance(node, ast.Tuple):
        t = const(node)
        if isinstance(t, tuple) and len(t) >= 3 and isinstance(t[0], str) and isinstance(t[1], (int, float)) \
                and isinstance(t[2], (int, float)):
            d = dict(albedo=t[0], metallic=t[1], smooth=t[2])
    else:
        return None
    return norm(d)


def norm(d):
    alb = d.get("albedo") or d.get("base") or d.get("colour") or d.get("color")
    if isinstance(alb, str) and not HEX.match(alb):
        m = re.search(r"#[0-9A-Fa-f]{6}", alb)          # "T_L1_LeafAtlas_Green.png (mean #4A5530)"
        alb = m.group(0) if m else alb
    if isinstance(alb, (list, tuple)) and alb and isinstance(alb[0], str):
        alb = alb[0]
    if not isinstance(alb, str) or not HEX.match(alb):
        return None
    sm = d.get("smooth", d.get("smoothness"))
    if sm is None and isinstance(d.get("rough", d.get("roughness")), (int, float)):
        sm = 1.0 - float(d.get("rough", d.get("roughness")))
    if isinstance(sm, (list, tuple)):
        sm = sm[0]
    me = d.get("metallic", d.get("metal", 0.0))
    try:
        return dict(albedo=alb.upper(), metallic=float(me or 0.0), smooth=float(0.3 if sm is None else sm))
    except (TypeError, ValueError):
        return None


def scan_py(path):
    out = {}
    try:
        tree = ast.parse(open(path, encoding="utf-8").read(), path)
    except Exception:
        return out
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for k, v in zip(node.keys, node.values):
                name = const(k) if k is not None else None
                if isinstance(name, str) and re.match(r"^[A-Z][A-Za-z0-9]*(_[A-Za-z0-9]+)*$", name):
                    s = spec_of(v)
                    if s and name not in out:
                        out[name] = s
    return out


def scan_json(path):
    out = {}
    d = json.load(open(path, encoding="utf-8"))
    for key in ("slots_new", "new_slots", "material_slots", "slots"):
        block = d.get(key)
        if isinstance(block, dict):
            for name, v in block.items():
                if isinstance(v, dict):
                    s = norm(v)
                    if s:
                        out[name] = s
    return out


# One slot name, one material. Where two zones define the same name differently, the zone named here wins over the
# batch order, with the reason:
#   Roof_Felt: Batch28 (backdrop, #2F3133, near black, far roofs) and Batch29 (jeweller, #3E3F40, the block's own flat
#   roofs seen from the fire escape and the high views): the jeweller's, the one the player sees up close.
PREFER = {"Roof_Felt": "Batch29_L1_Jeweller"}


def main():
    slots = {}

    def add(table, source):
        for n, s in table.items():
            if n not in slots or (n in PREFER and source.startswith(PREFER[n] + "/")
                                   and not slots[n]["source"].startswith(PREFER[n] + "/")):
                slots[n] = dict(s, source=source)

    add(scan_py(os.path.join(REPO, "Tools", "blender", "drylib", "materials.py")), "drylib.materials")
    batches = sorted(set(os.path.basename(p) for p in glob.glob(os.path.join(REPO, "Art", "Export", "Batch*_L1_*"))))
    for b in batches:
        for f in sorted(glob.glob(os.path.join(REPO, "Art", "Blender", b, "*.py"))):
            add(scan_py(f), b + "/" + os.path.basename(f))
        pj = os.path.join(REPO, "Art", "Export", b, "placement.json")
        if os.path.exists(pj):
            add(scan_json(pj), b + "/placement.json")
    json.dump(dict(note="generated by Tools/level/l1_slots.py; do not edit", slots=dict(sorted(slots.items()))),
              open(OUT, "w", encoding="utf-8", newline="\n"), indent=1)
    print(f"{len(slots)} slots -> {OUT}")


if __name__ == "__main__":
    main()
