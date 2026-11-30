"""Batch 41, L1 showroom fit-out (30-11 plan: B01 + B04 + B02 in one 9.4 x 5.8 m room). Cases, counters, the O12
open-backed display, stock, dressing and light fittings, reusing Batch01 (tower, table, chairs, showcase door),
Batch04 (downlights), Batch05 (display watch and its stand) and Batch29 (the O03 display).

    blender.exe --background --factory-startup --python Art/Blender/Batch41_L1_Showroom/build.py -- --round 1
    options: --no-render (models, FBX, placement.json and the check only), --samples N, --views a,b,c, --key day|night
Output: Art/Export/Batch41_L1_Showroom/*.fbx, placement.json; review in Builds/art-review/Batch41_L1_Showroom/round<N>/.
The review room (walls, floor, ceiling) is plain boxes from the JSON: the shell artist's surfaces come later.
"""

import json
import math
import os
import re
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))
sys.path.insert(0, HERE)

from drylib import export as X          # noqa: E402
from drylib import geo                  # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
import sr_models as SM                  # noqa: E402
import sr_layout as LY                  # noqa: E402
import jwlib as J                       # noqa: E402  (Batch29: prism on a plan polygon)

BATCH = "Batch41_L1_Showroom"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
EXPORT = os.path.join(REPO, "Art", "Export")
BODY = 1.38
LEAF_UNDERCUT = 0.010


def lvl2b(p):
    return Vector((p[0], p[2], p[1]))


def yaw_rot(yaw):
    return -math.radians(yaw)


# ---------------------------------------------------------------- materials

def build_materials():
    mats = MAT.build_l1()
    for pool in (SM.NEW_SLOTS, SM.BORROWED):
        for k, spec in pool.items():
            if k not in mats:
                mats[k] = MAT.build(k, spec)
    return mats


def ensure(mats, slots):
    pools = [SM.NEW_SLOTS, SM.BORROWED] + [v for v in vars(MAT).values() if isinstance(v, dict) and v and
                                           all(isinstance(x, dict) and "albedo" in x for x in v.values())]
    for s in slots:
        if s in mats:
            continue
        spec = next((p[s] for p in pools if s in p), None)
        if spec is None:
            raise KeyError(f"no class for slot {s}")
        mats[s] = MAT.build(s, spec)


def set_emit(mat, hexc, strength):
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = MAT.hex_lin(hexc)
    b.inputs["Emission Strength"].default_value = strength


# ---------------------------------------------------------------- reused models

def import_fbx(rel, mats, coll):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(REPO, rel), axis_forward="Z", axis_up="Y", bake_space_transform=True)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in o.users_collection:
            c.objects.unlink(o)
        coll.objects.link(o)
        if o.type == "MESH":
            for s in o.material_slots:
                if s.material is None:
                    continue
                base = re.sub(r"\.\d+$", "", s.material.name)
                ensure(mats, [base])
                s.material = mats[base]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return new, (mn, mx)


# ---------------------------------------------------------------- check against the JSON

def plan_rect(bounds, inst):
    mn, mx = bounds
    a = yaw_rot(inst["yaw"])
    s = inst.get("scale", 1.0)
    c, si = math.cos(a), math.sin(a)
    px, pz = inst["position"][0], inst["position"][2]
    xs, zs = [], []
    for x in (mn.x * s, mx.x * s):
        for y in (mn.y * s, mx.y * s):
            xs.append(px + x * c - y * si)
            zs.append(pz + x * si + y * c)
    return (min(xs), min(zs), max(xs), max(zs))


def rect_gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dz = max(a[1] - b[3], b[1] - a[3])
    if dx < 0 and dz < 0:
        return max(dx, dz)
    return math.hypot(max(dx, 0), max(dz, 0))


def run_check(data, insts, bounds, extra_solids):
    ground = next(f for f in data["jeweller"]["floors"] if f["id"] == "ground")
    out = {"body_m": BODY, "furniture_fit": [], "loops": [], "aisles": [], "door_swings": [], "pass": True}
    solids = [(i["id"] + " / " + i["model"], plan_rect(bounds[i["model"]], i)) for i in insts if i.get("solid")]
    solids += extra_solids
    # 1. JSON furniture: the model inside the outline, no taller
    for f in data["jeweller"]["furniture"]:
        inst = next(i for i in insts if i["model"] == LY.JSON_FIT[f["name"]] and i["id"] == f["name"])
        r = plan_rect(bounds[inst["model"]], inst)
        x0, z0, x1, z1 = f["rect"]
        over = max(x0 - r[0], z0 - r[1], r[2] - x1, r[3] - z1, 0.0)
        h = bounds[inst["model"]][1].z * inst.get("scale", 1.0)
        # Batch01's consultation table carries a 5 mm felt pad above its 0.75 m builder top (render-only dressing)
        tol = 0.0055 if inst["model"] == "SM_Table_Consultation_A" else 1e-4
        ok = over <= 0.0015 and h <= f["height"] + tol
        out["furniture_fit"].append({"piece": f["name"], "model": inst["model"], "json_rect": f["rect"],
                                     "model_rect": [round(v, 3) for v in r], "beyond_mm": round(over * 1000, 1),
                                     "height": round(h, 3), "json_height": f["height"], "ok": ok})
        out["pass"] &= ok
    # 2. the 1.38 m body swept along both loops (square, axis-aligned)
    clear = (-1.2, 0.1, 8.2, 5.9)
    half = BODY / 2
    for loop in data["jeweller"]["showroom_floor"]["loops"]:
        pts = loop["points"] + [loop["points"][0]]
        worst = (9.0, None, None)
        for a, b in zip(pts[:-1], pts[1:]):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.05))
            for k in range(n + 1):
                t = k / n
                p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                body = (p[0] - half, p[1] - half, p[0] + half, p[1] + half)
                wall = min(body[0] - clear[0], body[1] - clear[1], clear[2] - body[2], clear[3] - body[3])
                if wall < worst[0]:
                    worst = (wall, "room wall", p)
                for name, r in solids:
                    g = rect_gap(body, r)
                    if g < worst[0]:
                        worst = (g, name, p)
        ok = worst[0] >= -1e-6
        out["loops"].append({"loop": loop["name"], "min_gap_m": round(worst[0], 3), "nearest": worst[1],
                             "at": [round(v, 2) for v in worst[2]], "ok": ok})
        out["pass"] &= ok
        # 3. aisle widths across each leg (perpendicular casts to the nearest solid or wall)
        for a, b in zip(pts[:-1], pts[1:]):
            horiz = abs(b[1] - a[1]) < 1e-6
            lo, hi = (clear[1], clear[3]) if horiz else (clear[0], clear[2])
            best = (99.0, None)
            n = max(1, int(abs((b[0] - a[0]) if horiz else (b[1] - a[1])) / 0.05))
            for k in range(1, n):
                t = k / n
                p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                along, across = (p[0], p[1]) if horiz else (p[1], p[0])
                low, high = lo, hi
                for name, r in solids:
                    ra0, ra1, rc0, rc1 = (r[0], r[2], r[1], r[3]) if horiz else (r[1], r[3], r[0], r[2])
                    if ra0 < along < ra1:
                        if rc1 <= across:
                            low = max(low, rc1)
                        elif rc0 >= across:
                            high = min(high, rc0)
                        else:
                            low = high = across
                w = high - low
                if w < best[0]:
                    best = (w, [round(v, 2) for v in p])
            ok = best[0] >= 1.4 - 1e-6
            out["aisles"].append({"loop": loop["name"], "leg": [a, b], "min_width_m": round(best[0], 3),
                                  "at": best[1], "ok": ok})
            out["pass"] &= ok
    # 4. door swings: the leaf's quarter circle (1.1 m) into the showroom clear of every solid
    for d in ground["doors"]:
        if "Showroom" not in (d["from"], d["to"]):
            continue
        A, B = Vector(d["a"]), Vector(d["b"])
        h = d["hinge_at"]
        if "south" in h:
            hinge, other = (A, B) if A.y <= B.y else (B, A)
        else:
            hinge, other = (A, B) if A.x <= B.x else (B, A)
        closed = (other - hinge).normalized()
        nrm = Vector((-closed.y, closed.x))
        room_c = Vector((3.5, 3.0))
        if (room_c - hinge).dot(nrm) < 0:
            nrm = -nrm
        if d["opens_into"] != "Showroom":
            continue
        hinge = hinge + nrm * 0.1
        worst = 9.0
        who = None
        for ri in range(1, 23):
            rr = ri * 0.05
            for ai in range(0, 19):
                ang = math.radians(90 * ai / 18)
                v = closed * math.cos(ang) + nrm * math.sin(ang)
                p = hinge + v * rr
                for name, r in solids:
                    g = rect_gap((p.x, p.y, p.x, p.y), r)
                    if g < worst:
                        worst, who = g, name
        ok = worst > 0.0
        out["door_swings"].append({"door": d["name"], "hinge": [round(hinge.x, 2), round(hinge.y, 2)],
                                   "min_gap_m": round(worst, 3), "nearest": who, "ok": ok})
        out["pass"] &= ok
    out["mats"] = {"thickness_m": 0.006, "leaf_undercut_assumed_m": LEAF_UNDERCUT, "ok": 0.006 < LEAF_UNDERCUT}
    return out


# ---------------------------------------------------------------- review room

def wall_seg(m, a, b, ops, h=3.2, t=0.2):
    a, b = Vector(a), Vector(b)
    d = (b - a)
    L = d.length
    d.normalize()
    n = Vector((-d.y, d.x))
    m.push(Matrix(((d.x, n.x, 0, a.x), (d.y, n.y, 0, a.y), (0, 0, 1, 0), (0, 0, 0, 1))))
    cuts = sorted(ops)
    u = 0.0
    for (u0, u1, s, hd) in cuts:
        if u0 > u + 1e-4:
            m.box((u, -t / 2, 0), (u0, t / 2, h), "SET_Plaster")
        if s > 0:
            m.box((u0, -t / 2, 0), (u1, t / 2, s), "SET_Plaster")
        m.box((u0, -t / 2, hd), (u1, t / 2, h), "SET_Plaster")
        u = u1
    if u < L - 1e-4:
        m.box((u, -t / 2, 0), (L, t / 2, h), "SET_Plaster")
    m.pop()


def review_room(coll, mats, data):
    m = geo.Model("REVIEW_Room", kind="architecture")
    poly = [(-1.3, 2.2), (0.0, 0.0), (8.3, 0.0), (8.3, 6.0), (-1.3, 6.0)]
    can_a = Vector((-1.3, 2.2))
    ub = (Vector((-0.76, 1.29)) - can_a).length
    ua = (Vector((-0.2, 0.34)) - can_a).length
    wall_seg(m, (-1.3, 2.2), (0.0, 0.0), [(ub, ua, 0.0, 2.7)])
    wall_seg(m, (-0.1, 0.0), (8.4, 0.0), [(0.95, 5.05, 1.0, 2.9), (6.7, 7.8, 0.0, 2.1)])
    wall_seg(m, (8.3, -0.1), (8.3, 6.1), [])
    wall_seg(m, (8.4, 6.0), (-1.4, 6.0), [(8.4 - 7.7, 8.4 - 6.6, 0.0, 2.1)])
    wall_seg(m, (-1.3, 6.1), (-1.3, 2.2), [(6.1 - 5.6, 6.1 - 3.5, 0.6, 2.6), (6.1 - 3.45, 6.1 - 2.35, 0.0, 2.1)])
    J.prism(m, poly, -0.2, 0.0, "SET_Terrazzo")
    J.prism(m, poly, 3.0, 3.2, "SET_Ceiling")
    m.box((-14, -14, -0.4), (22, 18, -0.2), "SET_Paving")
    m.box((-14, -14, -0.2), (22, -0.1, -0.02), "SET_Paving")         # pavement south of the shop
    m.box((-14, -0.1, -0.2), (-1.4, 18, -0.02), "SET_Paving")         # pavement west (Canal Side)
    # glass in the two shop windows
    m.box((0.95, -0.006, 1.0), (5.05, 0.006, 2.9), "Glass_Window")
    m.box((-1.306, 3.5, 0.6), (-1.294, 5.6, 2.6), "Glass_Window")
    # far facades across both streets, so the street views have something behind them
    m.box((-14, -12.5, 0), (22, -12.0, 9), "SET_Brick")
    m.box((-12.5, -12, 0), (-12.0, 18, 9), "SET_Brick")
    ensure(mats, m.slots)
    X.finish(m, coll, mats)
    return m.obj


VIEWS = {
    # name: (eye, target) level coordinates; eye height 1.65 unless a close view
    "from_front_door": ((0.05, 1.65, 1.15), (6.0, 1.0, 3.8)),
    "from_canal_door": ((-0.75, 1.65, 2.9), (7.5, 0.9, 2.6)),
    "from_side_door": ((7.15, 1.65, 0.7), (1.0, 0.9, 4.4)),
    "from_staff_door": ((7.15, 1.65, 5.3), (0.5, 0.9, 1.4)),
    "loop1_south_east": ((1.5, 1.65, 1.7), (5.4, 1.0, 1.9)),
    "loop1_north_west": ((5.4, 1.65, 4.4), (0.5, 1.0, 4.4)),
    "loop2_east_north": ((7.5, 1.65, 1.3), (7.3, 1.0, 5.6)),
    "loop2_north_west": ((7.5, 1.65, 5.05), (4.0, 0.9, 5.0)),
    "case_island": ((3.5, 1.65, 2.1), (3.5, 0.6, 3.0)),
    "case_wall": ((2.3, 1.65, 4.75), (2.3, 1.0, 5.75)),
    "case_watch": ((4.1, 1.65, 4.85), (4.1, 1.1, 5.7)),
    "case_tower": ((0.8, 1.65, 4.8), (0.8, 1.05, 5.65)),
    "case_counter": ((5.5, 1.65, 3.6), (6.5, 0.7, 3.7)),
    "case_o12_inside": ((-0.1, 1.65, 4.2), (-1.0, 0.8, 4.5)),
    "case_o03_back": ((3.2, 1.65, 1.8), (3.4, 1.0, 0.9)),
    "counter_staff": ((7.6, 1.65, 2.2), (6.4, 0.9, 3.0)),
    "consultation": ((1.4, 1.65, 3.8), (-0.3, 0.7, 5.4)),
    "street_o12": ((-3.6, 1.65, 4.55), (-1.0, 1.0, 4.55)),
    "street_o03": ((2.9, 1.65, -2.2), (2.9, 1.2, 0.6)),
    "close_island": ((3.15, 1.25, 2.05), (3.35, 0.62, 2.95)),
    "counter_customer": ((5.1, 1.65, 2.3), (6.6, 0.85, 3.2)),
}
NIGHT_VIEWS = ["from_front_door", "from_canal_door", "from_side_door", "from_staff_door", "loop1_south_east",
               "loop2_east_north", "street_o12", "street_o03", "case_island"]
FINAL = {"showroom_from_front_door_day": ("from_front_door", "day"),
         "showroom_from_canal_door_day": ("from_canal_door", "day"),
         "showroom_counter_day": ("counter_customer", "day"), "showroom_case_close": ("close_island", "day"),
         "showroom_night": ("from_front_door", "night"), "showroom_window_o12_street_night": ("street_o12", "night")}


def build_lights(scene, coll, lights, key):
    for o in list(coll.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for L in lights:
        if not L[key]:
            continue
        p = lvl2b(L["position"])
        if L["type"] == "spot":
            w = {3.0: 30.0, 8.0: 70.0, 2.5: 25.0}.get(L["intensity"], L["intensity"] * 10)
            R.light(scene, coll, L["name"], "SPOT", p, target=(p.x, p.y, 0.0), power=w, colour=L["colour"],
                    angle=L["spot_angle"], blend=0.35, radius=0.04)
        else:
            R.light(scene, coll, L["name"], "POINT", p, power=L["intensity"] * 6, colour=L["colour"], radius=0.02)
    # Batch29's O03 display spots (its placement): on day and night
    for k, x in enumerate([1.5, 1.9667, 2.4333, 2.9, 3.3667, 3.8333, 4.3]):
        for z in (0.36, 0.66):
            p = lvl2b((x, 2.83, z))
            R.light(scene, coll, f"O03 spot {k}{z}", "SPOT", p, target=(p.x, p.y, 0.0), power=7.0, colour="#FFD6A0",
                    angle=40, blend=0.4, radius=0.02)
    if key == "day":
        R.world(scene, "#9EADBD", 1.0)
        # overcast sun: very soft (30 degree disc), low, from the south-west, so the street faces are lit
        R.light(scene, coll, "overcast sun", "SUN", lvl2b((-20.0, 25.0, -30.0)), target=(0, 0, 0), power=1.6,
                colour="#F3EDE2", angle=30)
        for name, loc, tgt, size, power in (("sky O03", (2.95, 1.9, -0.6), (2.95, 1.8, 2.0), (4.1, 1.9), 900),
                                            ("sky O12", (-1.9, 1.6, 4.55), (1.0, 1.4, 4.55), (2.1, 2.0), 500),
                                            ("sky door", (-1.0, 1.2, 0.3), (1.0, 1.0, 2.0), (1.1, 2.1), 250),
                                            ("sky canal", (-1.9, 1.1, 2.9), (1.0, 1.0, 2.9), (1.1, 2.1), 250)):
            o = R.light(scene, coll, name, "AREA", lvl2b(loc), target=lvl2b(tgt), power=power, colour="#DCE3EC")
            o.data.shape = "RECTANGLE"
            o.data.size, o.data.size_y = size
    else:
        R.world(scene, "#1A2030", 0.12)      # stands in for the baked night fill (LightingPass NightFill)
        R.light(scene, coll, "street lamp", "POINT", lvl2b((-3.0, 5.0, -7.2)), power=120, colour="#FFC58A", radius=0.2)
        R.light(scene, coll, "street lamp 2", "POINT", lvl2b((-4.5, 5.0, 8.0)), power=100, colour="#FFC58A", radius=0.2)


def set_key(mats, key):
    set_emit(mats["Emit_Diffuser"], "#FFF6E8", 5.0 if key == "day" else 0.0)
    set_emit(mats["Emit_Night"], "#FFF6E8", 5.0)
    if "Emit_Red" in mats:
        set_emit(mats["Emit_Red"], "#FF3B2F", 3.0)
    MAT.set_l1_emission(mats, key, scale=0.3 if key == "day" else 1.0)


# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 32
    views_only = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    key_only = argv[argv.index("--key") + 1] if "--key" in argv else None
    no_render = "--no-render" in argv
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    log(f"start {' '.join(argv)}")
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    with open(BLOCK, encoding="utf-8") as fh:
        data = json.load(fh)
    mats = build_materials()
    models = SM.all_models()
    for m in models:
        ensure(mats, m.slots)
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    export_dir = os.path.join(EXPORT, BATCH)
    os.makedirs(export_dir, exist_ok=True)
    metrics, objs, bounds = {}, {}, {}
    for m in models:
        X.finish(m, coll, mats)
        path = X.export_fbx(m, export_dir)
        e = X.metrics(m, path, REPO)
        metrics[m.name] = e
        objs[m.name] = m.obj
        vs = [v.co for v in m.obj.data.vertices]
        bounds[m.name] = (Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
                          Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))))
        log(f"{m.name}: {e['triangles']} tris / {e['budget']}, slots {e['material_slots']}, open edges "
            f"{e['open_edges']}, size {e['bounds_unity']['size']}, footprint {e['footprint'].get('match')} "
            f"(dev {e['footprint'].get('core_max_deviation_mm')} mm)")
    # reused models: one hidden collection each
    insts = LY.furniture() + LY.dressing() + LY.fittings()
    stock = LY.stock()
    reused = {}
    for i in insts:
        if "fbx" in i and i["model"] not in reused:
            rc = bpy.data.collections.new("R_" + i["model"])
            scene.collection.children.link(rc)
            objs_r, b = import_fbx(i["fbx"], mats, rc)
            reused[i["model"]] = rc
            bounds[i["model"]] = b
            scene.collection.children.unlink(rc)      # kept only as an instance source
    ref = LY.REFERENCES[0]
    o3c = bpy.data.collections.new("R_" + ref["model"])
    scene.collection.children.link(o3c)
    _, o3b = import_fbx(ref["fbx"], mats, o3c)
    o3_rect = (o3b[0].x, o3b[0].y, o3b[1].x, o3b[1].y)
    # check
    check = run_check(data, insts, bounds, [("O03 window display (Batch29)", o3_rect)])
    log(f"check pass={check['pass']}")
    for k in ("furniture_fit", "loops", "aisles", "door_swings"):
        for row in check[k]:
            log(f"  {k}: {row}")
    # placement.json
    stock_insts = [{"model": s[0], "id": s[6], "room": LY.ROOM, "position": [round(s[1], 4), round(s[2], 4),
                    round(s[3], 4)], "yaw": s[4], "scale": s[5], "solid": False} for s in stock]
    counts = {}
    for i in insts + stock_insts:
        counts[i["model"]] = counts.get(i["model"], 0) + 1
    placement = {
        "batch": BATCH,
        "units": "metres, level (Unity) axes: x east, y up, z north; yaw about +y, positive clockwise seen from above",
        "note": "Own models: pivot at the plan centre of the base (wall-hung: on the wall face; ceiling-hung: on the "
                "ceiling), authored in level orientation; front -z at yaw 0 for free-standing dressing. Reused "
                "models name their batch and fbx. Emissive: every glowing part is on the slot Emit_Diffuser (lit "
                "class Emit_Display for case strips and the pendant); the till's display is Emit_Red standby.",
        "new_slots": SM.NEW_SLOTS,
        "borrowed_slots": {k: v["unity"] for k, v in SM.BORROWED.items()},
        "instances": insts,
        "stock": stock_insts,
        "references": LY.REFERENCES,
        "lights": LY.lights(),
        "night": LY.NIGHT,
        "instance_counts": counts,
        "models": {k: {"triangles": v["triangles"], "budget": v["budget"], "slots": v["material_slots"],
                       "size_unity": v["bounds_unity"]["size"], "footprint_match": v["footprint"].get("match")}
                   for k, v in metrics.items()},
        "check": check,
    }
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(placement, fh, indent=2)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2, default=str)
    if no_render:
        log("done (no render)")
        return
    # ---- review set
    mats["Emit_Night"] = mats["Emit_Diffuser"].copy()
    mats["Emit_Night"].name = "Emit_Night"
    set_coll = bpy.data.collections.new("Set")
    scene.collection.children.link(set_coll)
    coll.hide_render = True
    review_room(set_coll, mats, data)
    # O03 display: show the referenced collection
    o3c.hide_render = False
    for i in insts + stock_insts:
        name = i["model"]
        p, yaw, s = lvl2b(i["position"]), yaw_rot(i["yaw"]), i.get("scale", 1.0)
        if name in reused:
            o = bpy.data.objects.new("I_" + name, None)
            o.instance_type = "COLLECTION"
            o.instance_collection = reused[name]
        else:
            o = objs[name].copy()
        o.location = p
        o.rotation_euler = (0, 0, yaw)
        o.scale = (s, s, s)
        set_coll.objects.link(o)
    # night-on emitters: O12 strip, the security downlight's diffuser
    for s in objs[SM.PRE + "O12_Display"].material_slots:
        if s.material and s.material.name == "Emit_Diffuser":
            s.material = mats["Emit_Night"]
    for o in reused["SM_Fit_Downlight_Security_A"].objects:
        for s in getattr(o, "material_slots", []):
            if s.material and s.material.name == "Emit_Diffuser":
                s.material = mats["Emit_Night"]
    # tower trim override (suggested in placement): brass in the review as in the game
    tower = reused["SM_Case_Tower_A"].objects[0]
    for s in tower.material_slots:
        if s.material and s.material.name == "Stainless_Brushed":
            s.material = mats["Brass_Aged"]
    R.setup_cycles(scene, samples=samples, res=(1280, 720))
    scene.cycles.use_adaptive_sampling = True
    lcoll = bpy.data.collections.new("Lights")
    scene.collection.children.link(lcoll)
    lights = LY.lights()
    exposure = {}
    shots = []
    for key in ("day", "night"):
        if key_only and key != key_only:
            continue
        names = list(VIEWS) if key == "day" else NIGHT_VIEWS
        for v in names:
            if views_only and v not in views_only:
                continue
            shots.append((v, key))
    for key in ("day", "night"):
        ks = [s for s in shots if s[1] == key]
        if not ks:
            continue
        build_lights(scene, lcoll, lights, key)
        set_key(mats, key)
        eye, tgt = VIEWS["from_front_door"]
        R.camera(scene, "Cam", lvl2b(eye), lvl2b(tgt), fov=R.PLAYER_FOV)
        scene.view_settings.exposure = 0.0
        if key == "day":
            exposure[key] = R.calibrate(scene, os.path.join(out, "_probe.png"), 0.20, log)
        else:
            # ART_BIBLE 5 / Batch01: night = the day exposure + 2 stops (fixed, not re-calibrated to a brightness)
            if "day" not in exposure:
                build_lights(scene, lcoll, lights, "day")
                set_key(mats, "day")
                exposure["day"] = R.calibrate(scene, os.path.join(out, "_probe.png"), 0.20, log)
                build_lights(scene, lcoll, lights, "night")
                set_key(mats, "night")
            exposure[key] = round(exposure["day"] + 2.0, 2)
        for v, _ in ks:
            eye, tgt = VIEWS[v]
            R.camera(scene, "Cam", lvl2b(eye), lvl2b(tgt), fov=R.PLAYER_FOV)
            street = v.startswith("street")
            # the window "sky" panels stand in for daylight entering the room; from the pavement they would light
            # the facade and the camera, and the street is brighter than the room: one stop down outside by day
            for o in lcoll.objects:
                if o.name.startswith("sky"):
                    o.hide_render = street
            scene.view_settings.exposure = exposure[key]
            R.render(scene, os.path.join(out, f"{v}_{key}.png"), log)
    with open(os.path.join(out, "exposure.json"), "w") as fh:
        json.dump(exposure, fh)
    log("done")


if __name__ == "__main__":
    main()
