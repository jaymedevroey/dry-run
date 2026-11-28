"""Batch 06, architecture kit of L1: shopfront glazing, glazed front door and frame (then stairs, roof hatch and
ladders, light-well grate, trims). Every piece is a nested assembly at a builder transform (docs/ART_PIPELINE.md).

    blender.exe --background --factory-startup --python Art/Blender/Batch06_Architecture/build.py -- --round 1
    options: --no-render, --only <assembly>, --sets-only, --no-sets, --views <comma list of set view names>
Long runs: powershell -File Art/Blender/Batch06_Architecture/run.ps1 -Arguments "--round 1" (detached; build.log).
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

import common as C                       # noqa: E402
from common import A, B, BATCH, REPO, geo   # noqa: E402
from drylib import arch_materials as AM  # noqa: E402
from drylib import export as X           # noqa: E402
from drylib import materials as MAT      # noqa: E402
from drylib import render as R           # noqa: E402
from drylib import review as RV          # noqa: E402
import shopfront                         # noqa: E402
import views as V                        # noqa: E402

OUT_EXPORT = os.path.join(REPO, "Art", "Export", BATCH)


def build_assemblies():
    out = [shopfront.window("West"), shopfront.window("East"), shopfront.door_leaf(), shopfront.door_frame(),
           shopfront.fascia()]
    try:
        import circulation
        out += circulation.build()
    except ImportError:
        pass
    import basement
    out += basement.build()
    try:
        import profiles
        out += profiles.build()
    except ImportError:
        pass
    return out


def r4(v):
    return [round(c, 4) for c in v]


def asm_metrics(asm, fbx, lods, rt):
    u = geo.blender_to_unity
    asm.root.matrix_world = Matrix.Identity(4)
    chosen = A.pose(asm)
    vis = A.meshes(asm)
    mn, mx = A.bounds(vis)
    all_mn, all_mx = A.bounds(A.meshes(asm, visible_only=False))
    parts = []
    cmin = Vector((1e9, 1e9, 1e9))
    cmax = Vector((-1e9, -1e9, -1e9))
    worst_open = 0
    worst_deg = 0
    for p in asm.parts:
        o = p.obj
        t = sum(len(pl.vertices) - 2 for pl in o.data.polygons)
        if p.core_min.x < 1e8:
            corners = [Vector((x, y, z)) for x in (p.core_min.x, p.core_max.x) for y in (p.core_min.y, p.core_max.y)
                       for z in (p.core_min.z, p.core_max.z)]
            for c in corners:
                w = p.root_matrix @ c
                for i in range(3):
                    cmin[i] = min(cmin[i], w[i])
                    cmax[i] = max(cmax[i], w[i])
        worst_open = max(worst_open, p.open_edges)
        worst_deg = max(worst_deg, p.degenerate_faces)
        entry = {"name": o.name, "short": p.short, "parent": p.parent_part.obj.name if p.parent_part else asm.name,
                 "kind": p.kind, "texel_px_per_m": X.TEXEL_PX_PER_M.get(p.kind, 1024), "triangles": t,
                 "slots": list(p.slots), "unknown_slots": [s for s in p.slots if s not in MAT.CLASSES],
                 "pivot_asm_blender": r4(p.root_matrix.translation), "pivot_asm_unity": r4(u(p.root_matrix.translation)),
                 "states": {g: sorted(s) for g, s in p.states.items()} or "base (every state)",
                 "open_edges": p.open_edges, "degenerate_faces": p.degenerate_faces, "role": p.role}
        if p.motion:
            m = dict(p.motion)
            m["axis_unity"] = list(u(m["axis"]))
            entry["motion"] = m
        parts.append(entry)
    state_tris = {}
    for g, (states, default) in asm.groups.items():
        for s in states:
            A.pose(asm, {g: s})
            state_tris[f"{g}={s}"] = A.tris(A.meshes(asm))
    A.pose(asm)
    tri_default = A.tris(vis)
    e = {"role": asm.role, "kind": asm.kind, "budget": asm.budget, "triangles_default": tri_default,
         "triangles_all_parts": A.tris(A.meshes(asm, visible_only=False)), "triangles_by_state": state_tris,
         "within_budget": max([tri_default] + list(state_tris.values())) <= asm.budget,
         "size_unity": r4(u(mx - mn)), "bounds_unity": {"min": r4(u(mn)), "max": r4(u(mx))},
         "bounds_all_parts_unity": {"min": r4(u(all_mn)), "max": r4(u(all_mx))},
         "pivot": "root at the builder transform (placements)", "placements":
             [{"instance": p[0], "unity_position": r4(p[1]), "unity_yaw": p[2], "builder": p[3]} for p in asm.placements],
         "groups": {g: {"states": s, "default": d} for g, (s, d) in asm.groups.items()},
         "parts": parts, "empties": [{"name": em["name"], "parent": em["parent"].obj.name if em["parent"] else asm.name,
                                      "asm_unity": r4(u(em["loc"])), "note": em["note"]} for em in asm.empties],
         "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"), "fbx_roundtrip": rt, "lods": lods,
         "open_edges_max_part": worst_open, "degenerate_faces_max_part": worst_deg,
         "reference": [{k: (r4(v) if isinstance(v, (tuple, list)) else (round(v, 5) if isinstance(v, float) else v))
                        for k, v in r.items()} for r in asm.reference],
         "notes": asm.notes, "integration": asm.integration}
    for r in e["reference"]:
        mv, rv = r["model_m"], r["ref_m"]
        if isinstance(rv, list) and isinstance(mv, (int, float)):
            r["within"] = rv[0] <= mv <= rv[1]
        elif isinstance(rv, (int, float)) and isinstance(mv, (int, float)):
            r["deviation_pct"] = round((mv - rv) / rv * 100, 2)
            r["within_3pct"] = abs(mv - rv) <= 0.03 * rv + 1e-9
    if asm.footprint is not None:
        fmn, fmx = Vector(asm.footprint[0]), Vector(asm.footprint[1])
        dev = max(max(abs(a - b) for a, b in zip(cmin, fmn)), max(abs(a - b) for a, b in zip(cmax, fmx)))
        beyond = max(max(fmn[i] - all_mn[i], all_mx[i] - fmx[i], 0.0) for i in range(3))
        e["footprint"] = {"builder": asm.builder, "unity_min": r4(u(fmn)), "unity_max": r4(u(fmx)),
                          "core_unity": {"min": r4(u(cmin)), "max": r4(u(cmax))},
                          "core_max_deviation_mm": round(dev * 1000, 2), "beyond_footprint_mm": round(beyond * 1000, 1),
                          "match": dev <= geo.FOOTPRINT_TOL}
    else:
        e["footprint"] = {"builder": asm.builder or "none", "match": None}
    return e


def write_set_lighting(out, sets_):
    """Round 2 (review item 9): next to the images, per set shot, the review fills and light scales it was lit with
    (the game key of drylib.level_l1 plus these), its states, its mean log luminance and its ART_BIBLE 5.1 band."""
    lines = ["Set shots of Batch06_Architecture: lighting per image (game key = drylib.level_l1 build_keys and "
             "build_keys_boh; everything below is added for the review only and is not in the level)", ""]
    for k in sorted(sets_):
        v = sets_[k]
        st = v.get("stats", {})
        lines.append(f"{v['file']}: mean log luminance {st.get('mean_log_luminance')} band {v['band_5_1']} "
                     f"in band {v['in_band']}; exposure {v['exposure_stops']} stops")
        lines.append(f"    states: {v.get('states') or 'phase defaults'}")
        lines.append(f"    review fills: {', '.join(v['review_fills']) or 'none'}")
        sc = dict(v["review_light_scale"])
        if v.get("night_street_lamp_scale"):
            sc["night:Street Lamp"] = v["night_street_lamp_scale"]
        lines.append(f"    light scales: {', '.join(f'{a} x {b}' for a, b in sc.items()) or 'none'}")
    open(os.path.join(out, "set_lighting.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    no_render = "--no-render" in argv
    sets_only = "--sets-only" in argv
    no_sets = "--no-sets" in argv
    set_views = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    log(f"=== {BATCH} round {round_no} argv {argv}")
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    materials = MAT.build_all()
    AM.build_details(materials)
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    asms = build_assemblies()
    metrics = {}
    mpath = os.path.join(out, "metrics.json")
    old = json.load(open(mpath, encoding="utf-8")) if os.path.isfile(mpath) else {}
    for a in asms:
        A.realize(a, coll, materials)
        fbx = A.export_nested(a, OUT_EXPORT)
        lods, base = A.export_lods(a, OUT_EXPORT) if a.lods else ([], None)
        rt = A.roundtrip(a, fbx)
        metrics[a.name] = asm_metrics(a, fbx, lods, rt)
        m = metrics[a.name]
        log(f"{a.name}: default {m['triangles_default']} tris (states {m['triangles_by_state']}), budget {a.budget}, "
            f"size {m['size_unity']}, footprint {m['footprint'].get('match')} dev {m['footprint'].get('core_max_deviation_mm')} mm "
            f"beyond {m['footprint'].get('beyond_footprint_mm')} mm, open edges max {m['open_edges_max_part']}, "
            f"degenerate {m['degenerate_faces_max_part']}, roundtrip {rt}, lods {[l['triangles'] for l in lods]}")
        for p in a.parts:
            if "Glass_Laminated" in p.slots or "Glass_Float" in p.slots:
                V.tint_glass_edges(p.obj, materials)
    views = old.get("views", {}) if (only or sets_only) else {}
    extra = {k: v for k, v in old.items() if k not in ("models", "views", "batch", "round", "units")} if (only or sets_only) else {}
    if not no_render:
        device = R.setup_cycles(scene, samples=96)
        log(f"cycles device {device}")
        studio_coll, cove, lights = RV.studio(scene, materials)
        import review_plan
        if not sets_only:
            for a in asms:
                if only and a.name not in only:
                    a.root.matrix_world = Matrix.Translation((0, 0, -200))
                    continue
            for a in asms:
                if only and a.name not in only:
                    continue
                for b in asms:
                    for o in A.meshes(b, visible_only=False):
                        o.hide_render = True
                A.pose(a)
                a.root.matrix_world = Matrix.Identity(4)
                views[a.name] = review_plan.model_views(scene, a, out, log, cove, lights, coll)
                for o in A.meshes(a, visible_only=False):
                    o.hide_render = True
            if not only:
                for b in asms:
                    A.pose(b)
                extra["contact_sheet"] = V.contact_sheet(scene, asms, metrics, out, log, cove, lights, coll)
        if sets_only and "--contact" in argv:
            for b in asms:
                A.pose(b)
            extra["contact_sheet"] = V.contact_sheet(scene, asms, metrics, out, log, cove, lights, coll)
        if not no_sets:
            studio_coll.hide_render = True
            for b in asms:
                A.pose(b)
            import sets
            extra["sets"] = {**extra.get("sets", {}), **sets.render_sets(scene, asms, materials, out, log, set_views)}
            write_set_lighting(out, extra["sets"])
    extra["materials_added"] = {k: v for k, v in AM.ARCH_CLASSES.items()}
    extra["integration_batch"] = getattr(sys.modules.get("review_plan"), "BATCH_INTEGRATION", [])
    for o in scene.objects:
        o.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"), compress=True)
    if only and old.get("models"):
        merged = dict(old["models"])
        merged.update(metrics)
        metrics = merged
    RV.write_metrics(mpath, BATCH, round_no, metrics, views, extra)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


if __name__ == "__main__":
    main()
