"""Batch 43, L1 first-floor fit-out: office, workshop, upper hall, stairwell (walls only) and staff room.

    blender.exe --background --factory-startup --python Art/Blender/Batch43_L1_UpperFloor/build.py -- --round 1
    options: --no-render, --samples N, --only <view,...>, --key day|night
    detached: powershell -File Art\\Blender\\Batch43_L1_UpperFloor\\run.ps1 -Arguments "--round 1"

Every model is a rig (drylib.rig): root at the pivot, parts with their own pivots (drawers, doors), the Wear vertex
colour, nested FBX plus LOD1 and LOD2 for models of 0.3 m and more (ART_PIPELINE 2). Desk, bench, parts cabinet,
counter, kettle, locker and notice board start from Batch03_BackOfHouse's build code (art-b03 worktree, bb495eb).
Gameplay items (cash box, safe code note, key card, rota, checklist, both hiding spots) stand at the JSON's positions.
Output: Art/Export/Batch43_L1_UpperFloor/ (FBX, textures, placement.json, metrics.json, clearance.json); review renders
in Builds/art-review/Batch43_L1_UpperFloor/round<N>/.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from common43 import REPO, RG, geo          # noqa: E402
from drylib import materials as MAT          # noqa: E402
from drylib import render as R               # noqa: E402
import mat43 as MB                           # noqa: E402
import cards43                               # noqa: E402
import layout as LY                          # noqa: E402
import m_office                              # noqa: E402
import m_workshop                            # noqa: E402
import m_staff                               # noqa: E402
import review43 as RV                        # noqa: E402

BATCH = "Batch43_L1_UpperFloor"
PRE = "SM_L1_Upper_"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
BUDGET = {"prop": 3000, "hero": 8000}
EXPOSURE = {"day": 0.3, "night": 4.5}
LM_PER_W = 17.0          # review lights: lumens to Blender watts (warm sources, by eye against the day key)


def B(x, y, z):
    return (x, z, y)


def unity_matrix(pos, yaw):
    return Matrix.Translation(Vector(B(*pos))) @ Matrix.Rotation(math.radians(-yaw), 4, "Z")


def r4(v):
    return [round(float(x), 4) for x in v]


# ---------------------------------------------------------------- models

def registry():
    return m_office.registry() + m_workshop.registry() + m_staff.registry()


def card_uv(rig):
    if not rig.card:
        return
    short, quad, axis = rig.card
    p = rig.get(short)
    me = p.obj.data
    uvl = me.uv_layers["UVMap"]
    ax = 1 if axis == "y" else 2
    polys = [q for q in me.polygons if q.normal[ax] > 0.9]
    top = max(q.center[ax] for q in polys)
    polys = [q for q in polys if abs(q.center[ax] - top) < 1e-5]
    vs = [me.vertices[i].co for q in polys for i in q.vertices]
    x0, x1 = min(v.x for v in vs), max(v.x for v in vs)
    k = 2 if axis == "y" else 1
    v0, v1 = min(v[k] for v in vs), max(v[k] for v in vs)
    for q in polys:
        for li in q.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u = (x1 - co.x) / (x1 - x0) if axis == "y" else (co.x - x0) / (x1 - x0)
            v = (co[k] - v0) / (v1 - v0)
            if quad is not None:
                u = (quad % 2) * 0.5 + u * 0.5
                v = (1 - quad // 2) * 0.5 + v * 0.5
            uvl.data[li].uv = (u, v)


def rig_metrics(rig, fbx, trip, lods):
    ms = RG.meshes(rig)
    mn, mx = RG.bounds(ms)
    tris = RG.tris(ms)
    slots = sorted({m.name for o in ms for m in o.data.materials if m})
    return {"role": rig.role, "kind": rig.kind, "triangles": tris, "budget": BUDGET[rig.kind],
            "within_budget": tris <= BUDGET[rig.kind], "material_slots": slots,
            "unknown_slots": [s for s in slots if s not in MAT.CLASSES],
            "bounds_model_blender": {"min": r4(mn), "max": r4(mx)},
            "size_unity": r4(geo.blender_to_unity(mx - mn)),
            "open_edges": sum(p.open_edges for p in rig.parts),
            "parts": {p.short: {"pivot_model_blender": r4(p.loc), "motion": p.motion, "emitter": p.emitter,
                                "note": p.role} for p in rig.parts},
            "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"), "fbx_round_trip": trip, "lods": lods,
            "light": rig.light, "solid": rig.solid}


# ---------------------------------------------------------------- footprints and the clearance check

def reused_bounds(name):
    batch = LY.REUSE[name]
    mp = os.path.join(REPO, "Art", "Export", batch, "metrics.json")
    m = json.load(open(mp, encoding="utf-8")) if os.path.isfile(mp) else {}
    e = m.get(name) or m.get("models", {}).get(name)
    if e is None:
        mx = {"SM_L1_Jeweller_Bulkhead": ((-0.12, -0.08, -0.12), (0.12, 0.08, 0.12))}
        a, b = mx.get(name, ((-0.1, -0.1, -0.1), (0.1, 0.1, 0.1)))
        return Vector(a), Vector(b)
    bu = e.get("bounds_unity") or e.get("bounds")
    a, b = bu["min"], bu["max"]
    return Vector(B(*a)), Vector(B(*b))


def footprint(inst, mn, mx):
    """Level (x, z) corners of the instance's model-frame box, and its level y range."""
    M = unity_matrix(inst["position"], inst["yaw"])
    pts = []
    for x, y in ((mn.x, mn.y), (mx.x, mn.y), (mx.x, mx.y), (mn.x, mx.y)):
        w = M @ Vector((x, y, 0.0))
        pts.append((w.x, w.y))
    return pts, (inst["position"][1] + mn.z, inst["position"][1] + mx.z)


def _proj(poly, ax):
    vals = [p[0] * ax[0] + p[1] * ax[1] for p in poly]
    return min(vals), max(vals)


def overlap(p1, p2, eps=0.005):
    """Separating axis test of two convex polygons (level x, z); touching within eps does not count."""
    for poly in (p1, p2):
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            ax = (-(b[1] - a[1]), b[0] - a[0])
            L = math.hypot(*ax) or 1.0
            ax = (ax[0] / L, ax[1] / L)
            a0, a1 = _proj(p1, ax)
            b0, b1 = _proj(p2, ax)
            if a1 <= b0 + eps or b1 <= a0 + eps:
                return False
    return True


def ray_seg(o, d, a, b):
    ex, ez = b[0] - a[0], b[1] - a[1]
    den = d[0] * ez - d[1] * ex
    if abs(den) < 1e-9:
        return None
    t = ((a[0] - o[0]) * ez - (a[1] - o[1]) * ex) / den
    s = ((a[0] - o[0]) * d[1] - (a[1] - o[1]) * d[0]) / den
    if t >= 0 and 0 <= s <= 1:
        return t
    return None


def wall_segments(J):
    """The first floor's wall faces as segments (each centre line offset 0.1 to both sides), door spans removed."""
    fl = next(f for f in J["jeweller"]["floors"] if abs(f["y"] - LY.F) < 1e-3)
    doors = [(tuple(d["a"]), tuple(d["b"])) for d in fl["doors"]]
    segs, seen = [], set()
    for room in fl["rooms"]:
        pts, edges = RV._edges(room)
        for a, b in edges:
            key = tuple(sorted((a, b)))
            if key in seen:
                continue
            seen.add(key)
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            cuts = sorted(iv for iv in (RV._on_edge(a, b, p, q) for p, q in doors) if iv)
            spans, u = [], -0.1
            for u0, u1 in cuts:
                spans.append((u, u0))
                u = u1
            spans.append((u, L + 0.1))
            for u0, u1 in spans:
                if u1 - u0 < 1e-3:
                    continue
                for s in (-0.1, 0.1):
                    n = (-d[1] * s, d[0] * s)
                    segs.append(((a[0] + d[0] * u0 + n[0], a[1] + d[1] * u0 + n[1]),
                                 (a[0] + d[0] * u1 + n[0], a[1] + d[1] * u1 + n[1])))
    return segs, fl


def clearance(J, insts, foot):
    """Door zones, the stair window, the two hiding spots' mouths and the routes (LY.ROUTES, swept every 0.05 m with
    rays across the route against furniture footprints and wall faces)."""
    segs, fl = wall_segments(J)
    res = {"rule": "no footprint (base below 2.1 m, floor coverings excepted) inside a door zone (door width x 1.2 m "
                   "on every side in this package's rooms, the leaf's swing included) or the stair window zone; "
                   "every route at least 1.2 m clear (rays across the route to furniture and walls; samples within "
                   "0.6 m of a door centre skipped, the doors are the 1.1 m kit openings)",
           "doors": [], "routes": [], "hiding": [], "problems": []}
    obstacles = [(i, f) for i, f in foot.items() if not insts[i].get("_floor_item") and f[1][0] < LY.F + 2.1
                 and f[1][1] > LY.F + 0.02]
    mine = {"Office", "Workshop", "Upper Hall", "Stairwell", "Staff Room"}
    zones = []
    for d in fl["doors"]:
        a, b = d["a"], d["b"]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (-t[1], t[0])
        for s in (1, -1):
            c = ((a[0] + b[0]) / 2 + n[0] * s * 0.75, (a[1] + b[1]) / 2 + n[1] * s * 0.75)
            if not RV.inside_any(J, *c):
                continue
            o = (n[0] * s * 0.12, n[1] * s * 0.12)
            e = (n[0] * s * 1.2, n[1] * s * 1.2)
            poly = [(a[0] + o[0], a[1] + o[1]), (b[0] + o[0], b[1] + o[1]), (b[0] + e[0], b[1] + e[1]),
                    (a[0] + e[0], a[1] + e[1])]
            zones.append((f"{d['name']} ({'+' if s > 0 else '-'} side)", poly))
    o10 = next(o for o in J["openings"] if o["id"] == "O10")
    zones.append(("Stair window O10 (inside)", [(o10["a"][0], 6.12), (o10["b"][0], 6.12), (o10["b"][0], 7.3),
                                                (o10["a"][0], 7.3)]))
    for name, poly in zones:
        hits = [insts[i]["model"] + f" #{i}" for i, f in obstacles if overlap(poly, f[0])]
        res["doors"].append({"zone": name, "clear": not hits, "blocked_by": hits})
        if hits:
            res["problems"].append(f"{name}: {hits}")
    # hiding mouths
    kh = next(h for h in J["jeweller"]["hiding"] if h["name"] == "Office Desk Knee-hole")["opening"]
    kx, kz = kh[0], kh[2]
    front = LY.DESK_Z + 0.41                             # the desk's front edge (its pivot plus half its 0.81 m depth)
    for name, poly in ((f"Office Desk Knee-hole: crouch approach at the opening (a 0.6 m body: x {kx - 0.3:.2f}..{kx + 0.3:.2f}, "
                        f"z {front:.2f}..{kz + 0.35:.2f})",
                        [(kx - 0.3, front), (kx + 0.3, front), (kx + 0.3, kz + 0.35), (kx - 0.3, kz + 0.35)]),
                       ("Staff Locker: standing approach in front of locker 07 (x 11.65..12.15, z 8.1..8.62; its "
                        "door face is at z 8.695, the JSON opening z 8.7)",
                        [(11.65, 8.1), (12.15, 8.1), (12.15, 8.62), (11.65, 8.62)])):
        hits = [insts[i]["model"] + f" #{i}" for i, f in obstacles if overlap(poly, f[0])]
        res["hiding"].append({"zone": name, "clear": not hits, "blocked_by": hits})
        if hits:
            res["problems"].append(f"{name}: {hits}")
    door_c = [((d["a"][0] + d["b"][0]) / 2, (d["a"][1] + d["b"][1]) / 2) for d in fl["doors"]]
    obs_edges = []
    for i, f in obstacles:
        poly = f[0]
        for k in range(4):
            obs_edges.append((poly[k], poly[(k + 1) % 4], insts[i]["model"]))
    for name, pl in LY.ROUTES:
        worst = (9.0, None, None)
        for k in range(len(pl) - 1):
            a, b = pl[k], pl[k + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            n = (-t[1], t[0])
            for j in range(int(L / 0.05) + 1):
                p = (a[0] + t[0] * j * 0.05, a[1] + t[1] * j * 0.05)
                if min(math.hypot(p[0] - c[0], p[1] - c[1]) for c in door_c) < 0.6:
                    continue
                w = 0.0
                what = []
                for s in (1, -1):
                    dd = (n[0] * s, n[1] * s)
                    best, by = 3.0, "open"
                    for ea, eb, nm in obs_edges:
                        h = ray_seg(p, dd, ea, eb)
                        if h is not None and h < best:
                            best, by = h, nm
                    for ea, eb in segs:
                        h = ray_seg(p, dd, ea, eb)
                        if h is not None and h < best:
                            best, by = h, "wall"
                    w += best
                    what.append(by)
                if w < worst[0]:
                    worst = (w, p, what)
        ok = worst[0] >= 1.2 - 1e-6
        res["routes"].append({"route": name, "min_clear_m": round(worst[0], 3), "at": r4(worst[1]) if worst[1] else None,
                              "between": worst[2], "ok": ok})
        if not ok:
            res["problems"].append(f"route '{name}' narrows to {worst[0]:.2f} m at {worst[1]} between {worst[2]}")
    return res


# ---------------------------------------------------------------- review scene helpers

def clone(root, coll):
    made = []

    def rec(o, parent):
        c = o.copy()
        coll.objects.link(c)
        c.parent = parent
        made.append((o, c))
        for ch in o.children:
            rec(ch, c)
        return c
    r = rec(root, None)
    return r, made


def import_fbx(path, mats):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=False)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type != "MESH":
            continue
        me = o.data
        for i, mt in enumerate(me.materials):
            if mt is None:
                continue
            base = mt.name.split(".")[0]
            if base in mats:
                me.materials[i] = mats[base]
        if me.color_attributes:
            me.color_attributes[0].name = "Wear"
    return [o for o in new if o.parent is None], new


def lamp_on(mats, k=1.0):
    on = mats.get("Emit_Lamp_Warm__on")
    if on is None:
        on = mats["Emit_Lamp_Warm"].copy()
        on.name = "Emit_Lamp_Warm__on"
        mats[on.name] = on
    b = on.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = MAT.hex_lin("#FFD9A0")
    b.inputs["Emission Strength"].default_value = 6.0 * k
    base = mats["Emit_Lamp_Warm"].node_tree.nodes["Principled BSDF"]
    base.inputs["Emission Strength"].default_value = 0.0
    return on


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 32
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    keys = [argv[argv.index("--key") + 1]] if "--key" in argv else ["day", "night"]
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

    log(f"build {argv}")
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    J = json.load(open(BLOCK, encoding="utf-8"))
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    os.makedirs(export_dir, exist_ok=True)
    cards43.make_all(export_dir, log)
    mats = MAT.build_all()
    MAT.build_tool_details(mats)
    MAT.build_security_details(mats)
    if hasattr(MAT, "build_loot_details"):
        MAT.build_loot_details(mats)
    MAT.build_l1(mats)
    MB.build_boh(mats)
    MB.build_b43(mats, export_dir)
    MAT.set_emit_scale(mats, 0.5)
    on_lamp = lamp_on(mats)
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    rigs = registry()
    by_name = {}
    metrics = {}
    for rig in rigs:
        RG.realize(rig, coll, mats)
        card_uv(rig)
        rig.root.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        fbx = RG.export_nested(rig, export_dir)
        trip = RG.roundtrip(rig, fbx, lambda m: None)
        RG.reset(rig)
        rig.root.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        mn, mx = RG.bounds(RG.meshes(rig))
        size = mx - mn
        lods = "one LOD (under 0.3 m: ART_BIBLE 7)"
        if rig.lods and max(size) >= 0.3:
            lods = [dict(d, fbx=os.path.relpath(d["fbx"], REPO).replace("\\", "/"))
                    for d in RG.export_lods_nested(rig, export_dir)]
        m = rig_metrics(rig, fbx, trip, lods)
        metrics[rig.name] = m
        by_name[rig.name[len(PRE):]] = rig
        rig.bounds = (mn, mx)
        log(f"{rig.name}: {m['triangles']} / {m['budget']} tris, size {m['size_unity']}, open {m['open_edges']}, "
            f"trip {trip['ok']}, slots {len(m['material_slots'])}")
        for o in RG.descendants(rig.root):
            o.hide_render = True
            o.hide_viewport = True
    # ---------------- placement
    insts = LY.instances(J)
    foot = {}
    lights = []
    for i, inst in enumerate(insts):
        name = inst["model"]
        if name in LY.REUSE:
            batch = LY.REUSE[name]
            inst["model_full"] = name
            inst["batch"] = batch
            inst["fbx"] = f"Art/Export/{batch}/{name}.fbx"
            mn, mx = reused_bounds(name)
            inst["solid"] = False
            spec = LY.REUSED_LIGHTS.get(inst.get("light_key"))
            if spec:
                loc = Vector(B(*spec["local"]))
                lights.append((i, spec, loc))
        else:
            rig = by_name[name]
            inst["model_full"] = rig.name
            inst["batch"] = BATCH
            inst["fbx"] = f"Art/Export/{BATCH}/{rig.name}.fbx"
            mn, mx = rig.bounds
            inst["solid"] = bool(rig.solid)
            inst["_floor_item"] = rig.floor_item
            if rig.light:
                lights.append((i, rig.light, Vector(rig.light["local"])))
        foot[i] = footprint(inst, mn, mx)
    clear = clearance(J, insts, foot)
    for p in clear["problems"]:
        log("CLEARANCE: " + p)
    for rt in clear["routes"]:
        log(f"route {rt['route']}: {rt['min_clear_m']} m {'ok' if rt['ok'] else 'NARROW'}")
    light_rows = []
    for i, spec, loc in lights:
        inst = insts[i]
        w = unity_matrix(inst["position"], inst["yaw"]) @ loc
        light_rows.append({"instance": i, "model": inst["model_full"], "room": inst["room"],
                           "position": r4((w.x, w.z, w.y)), "type": spec["type"],
                           "spot_angle_deg": spec.get("angle"), "direction": "down" if spec["type"] == "spot" else None,
                           "colour": spec["colour"], "intensity_lm": spec["intensity_lm"], "range_m": spec["range"],
                           "on_at_night": spec["night"], "on_by_day": True, "why": spec["why"]})
    placement = {
        "batch": BATCH,
        "units": "metres, level (Unity) axes: x east, y up, z north; yaw about +y, clockwise seen from above; yaw 0 = "
                 "the model's front (Blender +y) faces north",
        "pivots": "every model of this batch: root at the plan centre of its base (wall items: the wall face; the "
                  "pendant and the reused battens: the ceiling); the desk kit and bench kit share their furniture's "
                  "transform",
        "new_slots": {k: {kk: vv for kk, vv in v.items()} for k, v in MB.B43_CLASSES.items()},
        "textures": {k: f"Art/Export/{BATCH}/T_L1_Upper_{k}_BC.png" for k in ("Rota", "Checklist", "SafeNote", "Photos")},
        "night": "Lit at night: the office desk lamp and the workshop bench lamp (left on, as the closing checklist "
                 "says: the warm light behind the half-down blinds of O05 to O07), the stairwell night light (the dim "
                 "O10), the three exit signs, the standby LEDs of the monitor and the kettle. Off: the four pendants "
                 "and the two battens. O13 and O14 (the former lock-up's windows) stay dark: no lamp in that half",
        "instances": [{k: v for k, v in inst.items() if not k.startswith("_")} for inst in insts],
        "lights": light_rows,
        "clearance": "clearance.json",
    }
    for inst, f in zip(placement["instances"], [foot[i] for i in range(len(insts))]):
        inst["footprint_level_xz"] = [r4(p) for p in f[0]]
        inst["height_level"] = r4(f[1])
        inst["model"] = inst.pop("model_full")
    json.dump(placement, open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8"), indent=1)
    json.dump(clear, open(os.path.join(export_dir, "clearance.json"), "w", encoding="utf-8"), indent=1)
    json.dump({"batch": BATCH, "round": round_no, "models": metrics,
               "materials": MB.material_rows(sorted({s for m in metrics.values() for s in m["material_slots"]}))},
              open(os.path.join(export_dir, "metrics.json"), "w", encoding="utf-8"), indent=1, default=str)
    over = [n for n, m in metrics.items() if not m["within_budget"]]
    log(f"placement: {len(insts)} instances, {len(light_rows)} lights; over budget: {over}")
    if no_render:
        log("done (no render)")
        return
    # ---------------- review scene
    rcoll = bpy.data.collections.new("Review")
    scene.collection.children.link(rcoll)
    RV.build_shell(J, rcoll)
    blinds = os.path.join(REPO, "Art", "Export", "Batch29_L1_Jeweller", "SM_L1_Jeweller_B01_Blinds_Lit.fbx")
    if os.path.isfile(blinds):
        roots, new = import_fbx(blinds, mats)
        for o in new:
            if o.type == "MESH":
                for i, mt in enumerate(o.data.materials):
                    if mt and mt.name.startswith("Emit_Window_Warm"):
                        o.data.materials[i] = mats["Timber_Painted_Light"]
        for r in roots:
            r.matrix_world = Matrix.Identity(4) @ r.matrix_world
    emitters = []          # (obj, slot index, base name, inst index)
    fixtures = {}
    for i, inst in enumerate(insts):
        M = unity_matrix(inst["position"], inst["yaw"])
        if inst["batch"] != BATCH:
            path = os.path.join(REPO, inst["fbx"])
            roots, new = import_fbx(path, mats)
            for r in roots:
                r.matrix_world = M @ r.matrix_world
            objs = new
        else:
            rig = by_name[inst["model_full"][len(PRE):]]
            root, made = clone(rig.root, rcoll)
            root.matrix_world = M
            objs = [c for _, c in made]
            for o, c in made:
                c.hide_render = False
                c.hide_viewport = False
        for o in objs:
            if o.type != "MESH":
                continue
            for k, mt in enumerate(o.data.materials):
                if mt and mt.name.split("__")[0].startswith("Emit_"):
                    emitters.append((o, k, mt.name.split("__")[0].split(".")[0], i))
        fixtures[i] = objs
    bpy.context.view_layer.update()
    lcoll = bpy.data.collections.new("Lights")
    scene.collection.children.link(lcoll)
    room_lights = []
    for row in light_rows:
        p = row["position"]
        kind = "SPOT" if row["type"] == "spot" else "POINT"
        l = R.light(scene, lcoll, f"L_{row['instance']}", kind, B(*p), B(p[0], p[1] - 1.0, p[2]) if kind == "SPOT" else None,
                    power=row["intensity_lm"] / LM_PER_W, colour=row["colour"], angle=row["spot_angle_deg"] or 90,
                    blend=0.6, radius=0.04)
        room_lights.append((l, row))
    R.setup_cycles(scene, samples=samples, res=(1280, 720))
    scene.cycles.max_bounces = 6

    def set_key(key):
        for l, row in room_lights:
            l.hide_render = not (key == "day" or row["on_at_night"])
        for o, k, base, i in emitters:
            inst = insts[i]
            lk = inst.get("light_key")
            name = inst["model_full"]
            if base == "Emit_Lamp_Warm":
                night_on = lk == "bulkhead" or name.endswith(("DeskLamp", "BenchLamp"))
                on = key == "day" or night_on
                m = on_lamp if on else mats["Emit_Lamp_Warm"]
            elif base == "Emit_Diffuser":
                m = mats["Emit_Cool__on"] if key == "day" else mats["Emit_Diffuser"]
            elif base + "__on" in mats:
                m = mats[base + "__on"]
            else:
                continue
            slot = o.material_slots[k]
            slot.link = "OBJECT"
            slot.material = m
        wl = bpy.data.collections.get("WinLights")
        if wl:
            for ob in list(wl.objects):
                bpy.data.objects.remove(ob, do_unlink=True)
        else:
            wl = bpy.data.collections.new("WinLights")
            scene.collection.children.link(wl)
        RV.window_lights(J, wl, scene, key)
        if key == "day":
            R.world(scene, "#9EADBD", 0.8)
        else:
            R.world(scene, "#0A0D16", 0.15)
        MAT.set_emit_scale(mats, 0.5 if key == "day" else 0.05)
        scene.view_settings.exposure = EXPOSURE[key]

    shots = {}
    for key in keys:
        set_key(key)
        for name, (eye, tgt, fov, note) in RV.VIEWS.items():
            if only and name not in only:
                continue
            if key == "night" and name not in RV.NIGHT_VIEWS:
                continue
            R.camera(scene, "Cam", B(*eye), B(*tgt), fov=fov)
            path = os.path.join(out, f"{name}_{key}.png")
            st = R.render(scene, path, log)
            shots[f"{name}_{key}"] = {"note": note, "eye": eye, "target": tgt, "fov": fov, "stats": st}
    json.dump(shots, open(os.path.join(out, "views.json"), "w", encoding="utf-8"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, BATCH + ".blend"), compress=True)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


if __name__ == "__main__":
    main()
