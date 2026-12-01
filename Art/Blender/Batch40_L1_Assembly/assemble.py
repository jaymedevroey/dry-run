"""Batch40_L1_Assembly: the whole of level L1 in one Blender scene, from every zone's exported FBX and placement.json.

Run (background only):
  blender --background --factory-startup --python assemble.py -- --stage build [--zones quay,streets,...]
  blender --background <Builds/.../assembly.blend> --python assemble.py -- --stage render --views concept,e_railing [--night]
  blender --background <Builds/.../assembly.blend> --python assemble.py -- --stage check

Stages: build (import, one material set, settle doubles, Batch35 library trees in place of every zone's stand-in
foliage, save assembly.blend in Builds), render (day and night key, wet review pass, haze from 150 m, review cameras;
--round N writes to round<N>), check (closed-view rays, things standing on no ground, cross-zone intersections).
Zones are rows of ZONES; a zone that is not pushed yet is left out with --zones, or stands as a placeholder box.
Level axes x east, y up, z north; Blender (x, y, z) = level (x, z, y); a level yaw is a Blender rotation of -yaw.
"""

import ast
import json
import math
import os
import re
import sys
import time
import types

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import materials as MAT  # noqa: E402

BATCH = "Batch40_L1_Assembly"
BL = os.path.join(REPO, "Art", "Blender")
EX = os.path.join(REPO, "Art", "Export")
OUT = os.path.join(REPO, "Builds", "art-review", BATCH)
BLEND = os.path.join(OUT, "assembly.blend")
BLOCK = json.load(open(os.path.join(REPO, "docs", "level", "L1_block.json"), encoding="utf-8"))

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def B(p):
    """level (x, y, z) -> Blender (x, z, y)"""
    return Vector((p[0], p[2], p[1]))


LOGF = None


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    if LOGF:
        LOGF.write(s + "\n")
        LOGF.flush()


# ---------------------------------------------------------------- zone registry
# batch: folder under Art/Blender and Art/Export. reader: placement.json layout. mats: how the zone's own (non-kit)
# slots are built. farbank: on the FarBank layer (hidden from the concept camera, LEVEL_L1 2.5).
ZONES = {
    "quay":          dict(batch="Batch21_L1_QuayCanal", mats=None),
    "roadworks":     dict(batch="Batch22_L1_Roadworks", mats="roadworks"),
    "furniture":     dict(batch="Batch23_L1_StreetFurniture", mats="furniture"),
    "vehicles":      dict(batch="Batch24_L1_Vehicles", mats="vehicles"),
    "streets":       dict(batch="Batch25_L1_Streets", mats="streets"),
    "farbank-south": dict(batch="Batch26_L1_FarBankSouth", mats="farbank-south", farbank=True),
    "farbank-west":  dict(batch="Batch27_L1_FarBankWest", mats="farbank-west", farbank=True),
    "backdrop":      dict(batch="Batch28_L1_Backdrop", mats="backdrop"),
    "jeweller":      dict(batch="Batch29_L1_Jeweller", mats=None),
    "cafe":          dict(batch="Batch30_L1_CafeLockup", mats="cafe"),
    "terrace":       dict(batch="Batch31_L1_TerraceRow", mats=None),
    "yard":          dict(batch="Batch32_L1_Yard", mats="yard"),
    "cottages":      dict(batch="Batch33_L1_Cottages", mats=None),
    "viaduct":       dict(batch="Batch34_L1_Viaduct", mats="viaduct"),
    "trees":         dict(batch="Batch35_L1_Trees", mats=None),
}
DEFAULT_ZONES = ["quay", "roadworks", "furniture", "vehicles", "streets", "farbank-south", "farbank-west", "backdrop",
                 "jeweller", "cafe", "terrace", "yard", "cottages", "viaduct"]

# Zones not built yet: plain volumes at their JSON size so the block has no hole (removed when the zone is listed).
PLACEHOLDERS = {
    "jeweller": [("B01", "Stone_Ashlar_Buff"), ("B02", "Render_Buff"), ("B03", "Render_Buff")],
}

# Doubles and collisions between zones, settled in the assembly only (the zones are not edited). Each row: zone,
# model, instance id or None for every instance, action, why. Actions: skip (not placed), cut (faces inside the
# level boxes removed from this assembly's copy of the mesh).
SETTLE = []


# ---------------------------------------------------------------- placement readers
def _vec3(v):
    return [float(v[0]), float(v[1]), float(v[2])]


def _scale(s):
    if isinstance(s, (int, float)):
        return [float(s)] * 3
    return [float(x) for x in s]


def read_generic(batch, pos_key="position", yaw_key="yaw"):
    d = json.load(open(os.path.join(EX, batch, "placement.json"), encoding="utf-8"))
    rows = []
    for i in d["instances"]:
        iid = i.get("id") or i.get("inventory_id") or (i.get("ids") or [None])[0] or i.get("instance")
        rows.append(dict(model=i["model"], id=str(iid), pos=_vec3(i[pos_key]), yaw=float(i.get(yaw_key, 0.0)),
                         scale=_scale(i.get("scale", 1.0)), night_only=bool(i.get("night_only", False)),
                         layer=i.get("layer")))
    return rows


def read_vehicles(batch):
    return read_generic(batch, pos_key="position_unity", yaw_key="yaw_deg")


READERS = {"vehicles": read_vehicles}


def read_zone(zone):
    z = ZONES[zone]
    return READERS.get(zone, read_generic)(z["batch"])


def zone_ready(zone):
    return os.path.exists(os.path.join(EX, ZONES[zone]["batch"], "placement.json"))

# ---------------------------------------------------------------- materials: one set for the whole scene, by slot name
def load_module(batch, fname, guarded=True):
    """Import a zone's python file as a module of its own. guarded=False: the file runs main() at the top level, so
    only imports, definitions and plain assignments are executed (no top-level calls, no open())."""
    d = os.path.join(BL, batch)
    siblings = {os.path.splitext(f)[0] for f in os.listdir(d) if f.endswith(".py")}
    for k in list(sys.modules):
        if k in siblings:
            del sys.modules[k]
    path = os.path.join(d, fname)
    tree = ast.parse(open(path, encoding="utf-8").read(), path)
    if not guarded:
        def keep(n):
            if isinstance(n, ast.Expr):
                return False
            if isinstance(n, ast.If):
                return False
            if isinstance(n, (ast.Assign, ast.AnnAssign)):
                for c in ast.walk(n):
                    if isinstance(c, ast.Call) and getattr(c.func, "id", "") == "open" and not (
                            isinstance(n, ast.Assign) and any(getattr(t, "id", "").isupper() and "BLOCK" in t.id
                                                              for t in n.targets)):
                        return False
            return True
        tree.body = [n for n in tree.body if keep(n)]
    mod = types.ModuleType("zone_" + batch + "_" + os.path.splitext(fname)[0])
    mod.__file__ = path
    sys.path.insert(0, d)
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        exec(compile(tree, path, "exec"), mod.__dict__)
    finally:
        sys.argv = saved
        sys.path.remove(d)
    return mod


def _strip_haze(m):
    """Batch 28 bakes a distance haze into its review materials; the assembly has one haze of its own."""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def zone_materials(key):
    """The zone's own material builder, as its build script calls it. Returns {slot: material}."""
    if key == "roadworks":
        return load_module("Batch22_L1_Roadworks", "rw_common.py").build_materials()
    if key == "furniture":
        # the kit now owns Emit_Lamp_Warm, so the zone builder no longer makes its stand-in: hand it a scratch copy
        lamp = MAT.build("SCRATCH_Emit_Lamp_Warm", MAT.CLASSES["Emit_Lamp_Warm"])
        zm = load_module("Batch23_L1_StreetFurniture", "mats.py").build({"Emit_Lamp_Warm": lamp})
        zm.pop("Emit_Lamp_Warm", None)
        bpy.data.materials.remove(lamp)
        return zm
    if key == "vehicles":
        mats = load_module("Batch24_L1_Vehicles", "build.py").build_materials()
        return {k: v for k, v in mats.items() if not k.endswith("__on")}
    if key == "streets":
        mod = load_module("Batch25_L1_Streets", "build.py", guarded=False)
        return {n: mod.make_material(n, s) for n, s in mod.SLOTS.items()}
    if key == "farbank-south":
        return load_module("Batch26_L1_FarBankSouth", "mats.py").build_all()
    if key == "farbank-west":
        return load_module("Batch27_L1_FarBankWest", "mats.py").build_all()
    if key == "backdrop":
        lib = load_module("Batch28_L1_Backdrop", "lib.py")
        return {n: _strip_haze(lib.build_material(n, s, "day")) for n, s in lib.SLOTS.items()}
    if key == "cafe":
        return load_module("Batch30_L1_CafeLockup", "build.py").zone_materials({})
    if key == "yard":
        y = load_module("Batch32_L1_Yard", "yardlib.py")
        return y.ensure_slots({}, list(y.SLOTS))
    if key == "viaduct":
        v = load_module("Batch34_L1_Viaduct", "build.py")
        out = {}
        for n, s in v.NEW_CLASSES.items():
            out[n] = MAT.build(n, s)
            MAT._l1_detail(out[n], n, s)
        return out
    return {}


def slot_of(name):
    return re.sub(r"\.\d{3}$", "", name)


def build_material_set(zones, used):
    """Kit slots from drylib build_l1 (they replace every zone's stand-in); a zone's new slots from that zone's own
    definitions (first zone in registry order wins a name two zones define). used: {slot: [zones]} from the FBX."""
    kit = MAT.build_l1()
    final, source = {}, {}
    for s in used:
        if s in kit:
            final[s], source[s] = kit[s], "kit"
    for z in zones:
        key = ZONES[z]["mats"]
        need = [s for s in used if s not in final and z in used[s]]
        if not key or not need:
            continue
        try:
            zm = zone_materials(key)
        except Exception as e:                           # report, keep the FBX material
            log(f"materials {z}: builder failed: {e!r}")
            continue
        for s in need:
            if s in zm:
                final[s], source[s] = zm[s], z
    for s in used:
        if s not in final:
            # a slot no builder defines (for example a drylib tool class): drylib spec if it has one
            for v in vars(MAT).values():
                if isinstance(v, dict) and isinstance(v.get(s), dict) and "albedo" in v[s]:
                    final[s], source[s] = MAT.build(s, v[s]), "drylib"
                    break
    return final, source


# night and day strength of every emitter slot (review renders; Unity reads the slot name)
EMIT_DAY = {"Emit_Window_Warm": 0.9, "Emit_Lamp_Warm": 1.2, "Emit_Signal_Red": 3.0, "Emit_Signal_Green": 3.0,
            "Emit_Tunnel_Warm": 3.0}
EMIT_NIGHT = {"Emit_Window_Warm": 3.0, "Emit_Lamp_Warm": 6.0, "Emit_Signal_Red": 4.0, "Emit_Signal_Green": 4.0,
              "Emit_Tunnel_Warm": 5.0, "Emit_Car_Head": 0.0, "Emit_Car_Tail": 0.0, "Emit_Car_Indicator": 0.0}
EMIT_COLOUR = {"Emit_Window_Warm": "#FFC98A", "Emit_Lamp_Warm": "#FFD9A0", "Emit_Tunnel_Warm": "#FFD8A8",
               "Emit_Signal_Red": "#FF2A1A", "Emit_Signal_Green": "#3DFF9A"}


def set_emission(mode):
    table = EMIT_NIGHT if mode == "night" else EMIT_DAY
    for m in bpy.data.materials:
        s = m.get("slot")
        if not s or not s.startswith("Emit_") or not m.node_tree:
            continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                col = n.inputs["Emission Color"].default_value
                if s in EMIT_COLOUR and max(col[0], col[1], col[2]) < 0.05:
                    n.inputs["Emission Color"].default_value = MAT.hex_lin(EMIT_COLOUR[s])
                n.inputs["Emission Strength"].default_value = table.get(s, 0.0)
            elif n.type == "EMISSION":
                n.inputs["Strength"].default_value = table.get(s, 0.0)

# ---------------------------------------------------------------- build: import every model once, place instances
def import_model(fbx):
    """Import one FBX in the authoring frame; returns [(mesh, local matrix)] with the axis conversion baked in."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=False)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    parts = []
    for o in new:
        if o.type == "MESH":
            me = o.data.copy()
            me.transform(o.matrix_world)
            me.name = os.path.splitext(os.path.basename(fbx))[0] + ("" if len(parts) == 0 else f"_{len(parts)}")
            parts.append(me)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    return parts


def level_matrix(pos, yaw, scale):
    s = Matrix.Diagonal((scale[0], scale[2], scale[1], 1.0))
    return Matrix.Translation(B(pos)) @ Matrix.Rotation(math.radians(-yaw), 4, "Z") @ s


def settle_rule(zone, model, iid):
    for r in SETTLE:
        if r[0] == zone and r[1] == model and (r[2] is None or r[2] == iid):
            return r
    return None


def cut_mesh(me, mw, boxes):
    """Delete the faces whose centre lies inside any level box (lo, hi) from this assembly's copy of the mesh."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    inv = [(B(lo), B(hi)) for lo, hi in boxes]
    dead = []
    for f in bm.faces:
        c = mw @ f.calc_center_median()
        for lo, hi in inv:
            if all(min(lo[i], hi[i]) <= c[i] <= max(lo[i], hi[i]) for i in range(3)):
                dead.append(f)
                break
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bm.to_mesh(me)
    bm.free()
    return len(dead)


def placeholder_meshes(zone, coll, mats):
    bys = {b["id"]: b for b in BLOCK["buildings"]}
    import bmesh
    for bid, slot in PLACEHOLDERS.get(zone, []):
        b = bys[bid]
        bm = bmesh.new()
        top = b["eaves"]
        vs = [bm.verts.new((x, z, 0.0)) for x, z in b["footprint"]]
        f = bm.faces.new(vs)
        if f.normal.z > 0:
            f.normal_flip()
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, top))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"PLACEHOLDER_{bid}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mats[slot])
        ob = bpy.data.objects.new(f"PLACEHOLDER_{zone}_{bid}", me)
        ob["zone"], ob["model"], ob["iid"] = zone, "placeholder", bid
        coll.objects.link(ob)
    return len(PLACEHOLDERS.get(zone, []))


def stage_build(zones):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    lib, used, rows = {}, {}, {}
    for z in zones:
        if not zone_ready(z):
            log(f"zone {z}: no placement.json, left out")
            continue
        rows[z] = read_zone(z)
        for r in rows[z]:
            key = (z, r["model"])
            if key in lib:
                continue
            fbx = os.path.join(EX, ZONES[z]["batch"], r["model"] + ".fbx")
            lib[key] = import_model(fbx)
            for me in lib[key]:
                for m in me.materials:
                    if m:
                        used.setdefault(slot_of(m.name), set()).add(z)
    final, source = build_material_set(zones, used)
    for s, m in final.items():
        m["slot"] = s
    missing = sorted(s for s in used if s not in final)
    log("materials: " + ", ".join(f"{s}<{source[s]}>" for s in sorted(final)))
    log("materials kept from the FBX (no definition found): " + ", ".join(missing))
    for key, parts in lib.items():
        for me in parts:
            for i, m in enumerate(me.materials):
                if m is None:
                    continue
                s = slot_of(m.name)
                if s in final:
                    me.materials[i] = final[s]
                else:
                    m["slot"] = s
    counts, settled = {}, []
    for z in zones:
        if z not in rows:
            continue
        coll = bpy.data.collections.new("Z_" + z)
        scene.collection.children.link(coll)
        n = 0
        for k, r in enumerate(rows[z]):
            rule = settle_rule(z, r["model"], r["id"])
            if rule and rule[3] == "skip":
                settled.append(f"{z} {r['model']} {r['id']}: skipped ({rule[4]})")
                continue
            mw = level_matrix(r["pos"], r["yaw"], r["scale"])
            for j, me in enumerate(lib[(z, r["model"])]):
                if rule and rule[3] == "cut":
                    me = me.copy()
                    nd = cut_mesh(me, mw, rule[5])
                    settled.append(f"{z} {r['model']} {r['id']}: {nd} faces cut ({rule[4]})")
                ob = bpy.data.objects.new(f"{z}|{r['model']}|{r['id']}|{k}" + (f"|{j}" if j else ""), me)
                ob.matrix_world = mw
                ob["zone"], ob["model"], ob["iid"] = z, r["model"], r["id"]
                ob["night_only"] = r["night_only"]
                ob["farbank"] = bool(ZONES[z].get("farbank")) or r.get("layer") == "FarBank"
                coll.objects.link(ob)
            n += 1
        counts[z] = n
    kitm = MAT.build_l1()
    for z, items in PLACEHOLDERS.items():
        if z in rows:
            continue
        coll = bpy.data.collections.new("PH_" + z)
        scene.collection.children.link(coll)
        pm = {s: final.get(s) or kitm[s] for _, s in items}
        for s, m in pm.items():
            m["slot"] = s
        counts["placeholder " + z] = placeholder_meshes(z, coll, pm)
    if "--no-trees" not in argv:
        counts.update(place_trees(final))
    for c, n in counts.items():
        log(f"instances {c}: {n}")
    for s in settled:
        log("settled: " + s)
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    json.dump(dict(counts=counts, settled=settled, sources=source, missing=missing),
              open(os.path.join(OUT, "build_report.json"), "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    log("saved", BLEND)

# ---------------------------------------------------------------- trees: library models for every stand-in mass
# Every zone dressed its trees, hedges, shrubs and ivy with blob stand-ins (Bark and Foliage_* faces). The assembly
# takes those faces out (the whole object when it is nothing else, else the faces from this assembly's copy of the mesh)
# and puts Batch35 library models in their place: same kind, height and position; near model within NEAR_M of the
# block, the _Far model beyond. The zones are not edited.
TREES = "Batch35_L1_Trees"
NEAR_M = 60.0
BLOCK_CENTRE = (3.0, 3.0)                       # level (x, z) of the middle of the jeweller's block
TREE_KEEP = ("Backdrop_Horizon", "CafeLockup_Planter", "CafeLockup_TerraceTable",
             "Showroom_Plant", "Office_Plant")   # far silhouette; potted plants (the indoor ones: L1ArtImport TreeKeep)
TREE_HINTS = [("Oak", ["Oak_Large_Autumn"]), ("Bare", ["Bare_Large_A", "Bare_Large_B"]),
              ("Tall", ["RowTree_Tall_A", "RowTree_Tall_B", "RowTree_Tall_C"]),
              ("P81_Tree", ["RowTree_Tall_A", "RowTree_Tall_B", "RowTree_Tall_C"]),
              ("Yellow", ["Autumn_Medium_B", "Garden_Small_B"]), ("Rust", ["Autumn_Medium_A"]),
              ("K05", ["Autumn_Medium_B", "Autumn_Medium_C"]), ("K04", ["Autumn_Medium_A"]),
              ("Scrub", ["Autumn_Medium_C", "Garden_Small_A"]), ("Belt", ["Autumn_Medium_A", "Autumn_Medium_B",
                                                                       "Autumn_Medium_C"])]
# stand-ins that are a belt or a carpet of plants (several library models); every other one with a trunk is one tree
SCATTER_SRC = ("Belt", "Undergrowth", "GapTrees", "Embankment", "Backs", "Viaduct_Scrub", "Bush", "Wall", "Cottages")
COVER_ONLY = ("Embankment", "Wall", "Cottages", "Backs", "Undergrowth", "Viaduct_Scrub", "Bush")
KIND_MODELS = {
    "tree": ["Autumn_Medium_A", "Autumn_Medium_B", "Autumn_Medium_C"],
    "small": ["Garden_Small_A", "Garden_Small_B"],
    "shrub": ["Shrub_A", "Shrub_B", "Shrub_C"],
    "hedge": ["Hedge_Section"],
    "ivy": ["Ivy_Patch"],
}


def _h(*a):
    """Stable pseudo-random number in [0, 1) from any values (no random module: the build must repeat)."""
    s = repr(a).encode()
    x = 2166136261
    for c in s:
        x = ((x ^ c) * 16777619) & 0xFFFFFFFF
    return x / 4294967296.0


def leaf_material(slot, png, smooth):
    m = bpy.data.materials.new(slot)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png, check_existing=True)
    tex.interpolation = "Closest" if False else "Linear"
    cut = nt.nodes.new("ShaderNodeMath")
    cut.operation, cut.inputs[1].default_value = "GREATER_THAN", 0.5
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], cut.inputs[0])
    nt.links.new(cut.outputs[0], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 1.0 - smooth
    # thin leaves let some light through (review only; Unity uses the slot's own two-sided foliage shader)
    try:
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
        bsdf.inputs["Transmission Weight"].default_value = 0.0
    except KeyError:
        pass
    m.use_backface_culling = False
    m["slot"] = slot
    return m


def _is_fol(m):
    if m is None:
        return False
    s = m.get("slot") or slot_of(m.name)
    return s == "Bark" or s.startswith("Foliage")


def _masses(ob):
    """World-space stand-in faces of one object, grouped into masses (islands whose footprints touch)."""
    import bmesh
    me, mw = ob.data, ob.matrix_world
    fol = {i for i, m in enumerate(me.materials) if _is_fol(m)}
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    faces = [f for f in bm.faces if f.material_index in fol]
    rot = mw.to_3x3()
    data = {}
    for f in faces:
        bark = (me.materials[f.material_index].get("slot") or slot_of(me.materials[f.material_index].name)) == "Bark"
        n = (rot @ f.normal).normalized()
        vs = [mw @ v.co for v in f.verts]
        data[f.index] = (mw @ f.calc_center_median(), n, f.calc_area(), bark, vs)
    # islands by shared vertices
    seen, islands = set(), []
    for f in faces:
        if f.index in seen:
            continue
        stack, isl = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            isl.append(g.index)
            for v in g.verts:
                for h in v.link_faces:
                    if h.material_index in fol and h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        islands.append(isl)
    bm.free()

    def box(isl):
        vs = [v for i in isl for v in data[i][4]]
        return (Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
                Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))))
    boxes = [box(isl) for isl in islands]
    par = list(range(len(islands)))

    def root(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    small = [min(hi.x - lo.x, hi.y - lo.y) < 25 for lo, hi in boxes]
    order = sorted(range(len(boxes)), key=lambda i: boxes[i][0].x)
    for a_i, i in enumerate(order):    # a trunk island and its crown islands make one mass (footprints touch)
        lo, hi = boxes[i]
        for j in order[a_i + 1:]:
            lo2, hi2 = boxes[j]
            if lo2.x > hi.x:
                break
            if small[i] and small[j] and lo.y <= hi2.y and lo2.y <= hi.y:
                par[root(j)] = root(i)
    groups = {}
    for i, isl in enumerate(islands):
        groups.setdefault(root(i), []).extend(isl)
    out = []
    for isl in groups.values():
        lo, hi = box(isl)
        out.append(dict(faces=[data[i] for i in isl], lo=lo, hi=hi, bark=any(data[i][3] for i in isl)))
    return out, fol


def _ground(x, y, top, ref, slope=False):
    """Height of the ground under (x, y): of every upward face the ray down meets (roofs, walls, terrain), the one
    nearest the stand-in's own base ref, so a tree beside a house is not set on its roof. ref if nothing is met."""
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    o = Vector((x, y, top + 0.5))
    hits = []
    for _ in range(12):
        hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o, Vector((0, 0, -1)), distance=120.0)
        if not hit:
            break
        if ob.get("zone") != "trees" and nrm.z >= (0.1 if slope else 0.3):
            hits.append(loc.z)
        o = loc - Vector((0, 0, 0.01))
    if not hits:
        return ref
    g = min(hits, key=lambda z: abs(z - ref) + (0.0 if z <= ref + 0.5 else 2.0))
    if slope and ref - g > 1.0:
        return ref - 0.1                 # cover authored on a bank or a wall top: keep it where its zone set it
    return g


def _thin(pts, spacing):
    keep = []
    for p in sorted(pts, key=lambda q: (round(q[0].x / spacing), round(q[0].y / spacing), -q[0].z)):
        if all((p[0].xy - k[0].xy).length >= spacing for k in keep):
            keep.append(p)
    return keep


def _kind(src, m):
    """tree / small / shrub / hedge / ivy for one stand-in mass."""
    lo, hi = m["lo"], m["hi"]
    h = hi.z - lo.z
    w, d = max(hi.x - lo.x, hi.y - lo.y), min(hi.x - lo.x, hi.y - lo.y)
    if "Ivy" in src and "Bush" not in src:
        return "ivy"
    nz = sum(abs(f[1].z) * f[2] for f in m["faces"]) / max(1e-6, sum(f[2] for f in m["faces"]))
    if not m["bark"] and d < 0.7 and h > 0.8 and nz < 0.45:
        return "ivy"
    if not m["bark"] and any(k in src for k in COVER_ONLY):
        return "shrub"             # green cover on a slope or a wall: never a tree, however tall the mass
    if m["bark"] and h > 6.0:
        return "tree"
    if h > 6.0 and "Scrub" not in src and "Undergrowth" not in src:
        return "tree"
    if h > 3.2:
        return "small"
    if ("Backs" in src or "Garden" in src) and w / max(d, 0.3) > 2.5 and h > 1.0:
        return "hedge"
    return "shrub"


def place_trees(final):
    cat = json.load(open(os.path.join(EX, TREES, "catalogue.json"), encoding="utf-8"))
    models = {m["name"]: m for m in cat["models"]}
    bark = final.get("Bark") or MAT.build_l1()["Bark"]
    leaf = {"Foliage_Card_Autumn": leaf_material("Foliage_Card_Autumn", os.path.join(EX, TREES, "T_L1_LeafAtlas_Autumn.png"),
                                                 0.18),
            "Foliage_Card_Green": leaf_material("Foliage_Card_Green", os.path.join(EX, TREES, "T_L1_LeafAtlas_Green.png"),
                                                0.22)}
    lib = {}

    def mesh_of(name, far):
        key = name + ("_Far" if far else "")
        if key not in lib:
            parts = import_model(os.path.join(EX, TREES, "SM_L1_Trees_" + key + ".fbx"))
            for me in parts:
                for i, m in enumerate(me.materials):
                    s = slot_of(m.name) if m else ""
                    if s == "Bark":
                        me.materials[i] = bark
                    elif s in leaf:
                        me.materials[i] = leaf[s]
            lib[key] = parts
        return lib[key]

    def pick(kind, src, iid, salt):
        cands = None
        if kind in ("tree", "small"):
            for hint, names in TREE_HINTS:
                if hint in src:
                    cands = names
                    break
            if cands is None:
                toks = set(re.split(r"[ ,]+", iid or ""))
                cands = [n for n in KIND_MODELS[kind] if toks & set(models[n]["level_ids"])] or KIND_MODELS[kind]
            if kind == "small":
                cands = [n for n in cands if models[n]["height_m"] < 13.5] or KIND_MODELS["small"]
        elif kind == "shrub" and ("Viaduct" in src or "Embankment" in src or "Bush" in src):
            cands = ["Shrub_A", "Shrub_B"]     # bramble and ivy cover on the railway: low, dense, no tall scrub
        else:
            cands = KIND_MODELS[kind]
        return cands[int(_h(src, iid, salt) * len(cands)) % len(cands)]

    # 1. collect the stand-in masses and take them out of the scene
    jobs, removed, cut = [], 0, 0
    for ob in list(bpy.data.objects):
        if ob.type != "MESH" or not ob.get("zone") or ob.get("zone") == "trees":
            continue
        src = ob.get("model", "")
        if any(k in src for k in TREE_KEEP):
            continue
        if not any(_is_fol(m) for m in ob.data.materials):
            continue
        masses, fol = _masses(ob)
        for m in masses:
            jobs.append((src, ob.get("iid"), bool(ob.get("farbank")), m))
        if all(p.material_index in fol for p in ob.data.polygons):
            bpy.data.objects.remove(ob, do_unlink=True)
            removed += 1
        else:
            import bmesh
            me = ob.data.copy()
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in fol], context="FACES")
            bm.to_mesh(me)
            bm.free()
            ob.data = me
            cut += 1
    log(f"trees: {len(jobs)} stand-in masses from {removed} removed and {cut} cut objects")
    # 2. one library model (or a row or scatter of them) per mass
    coll = bpy.data.collections.new("Z_trees")
    bpy.context.scene.collection.children.link(coll)
    plan = []
    summary = {}
    for src, iid, farbank, m in jobs:
        kind = _kind(src, m)
        summary.setdefault(src, {}).setdefault(kind, 0)
        summary[src][kind] += 1
        lo, hi = m["lo"], m["hi"]
        name0 = pick(kind, src, iid, (round(lo.x), round(lo.y)))
        mod = models[name0]
        cw = mod["crown_width_m"]
        if kind == "ivy":
            pts = _thin([(f[0], f[1]) for f in m["faces"]], 2.6)
            for c, _ in pts:
                near = [f for f in m["faces"] if (f[0] - c).length < 2.0]
                n = sum((f[1] * f[2] for f in near), Vector()).xy
                if n.length < 1e-4:
                    n = Vector((0.0, -1.0))
                n.normalize()
                zs = [v.z for f in near for v in f[4]]
                foot, top = min(zs), max(zs)
                rot = math.atan2(n.x, -n.y)       # the patch faces -y: turn it to face out along n
                if "Viaduct_Ivy" in src:
                    # ivy over the parapet, hanging down the face: pivot at the front edge of the wall top
                    plan.append((src, iid, farbank, "Ivy_Hanging", Vector((c.x, c.y, top - 0.3)), rot, (0.85, 1.0, 1.0)))
                    continue
                sz = max(0.5, min(1.4, (top - foot) / mod["height_m"]))
                plan.append((src, iid, farbank, name0, Vector((c.x, c.y, foot)), rot, (1.0, 1.0, sz)))
            continue
        if kind == "hedge":
            ax = 0 if hi.x - lo.x >= hi.y - lo.y else 1
            length = hi[ax] - lo[ax]
            n = max(1, round(length / 3.0))
            sx = length / (3.0 * n)
            cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
            g = _ground(cx, cy, hi.z, lo.z)
            sz = max(0.4, min(1.3, (hi.z - g) / mod["height_m"]))
            for k in range(n):
                t = lo[ax] + (k + 0.5) * length / n
                p = Vector((t, cy, g)) if ax == 0 else Vector((cx, t, g))
                plan.append((src, iid, farbank, name0, p, 0.0 if ax == 0 else math.pi / 2, (sx, 1.0, sz)))
            continue
        span = max(hi.x - lo.x, hi.y - lo.y)
        single = m["bark"] and not any(k in src for k in SCATTER_SRC)
        scatter = any(k in src for k in SCATTER_SRC)
        if kind in ("tree", "small") and (single or span <= max((0.8 if scatter else 1.25) * cw, 4.0)):
            barkv = [v for f in m["faces"] if f[3] for v in f[4]]
            if barkv:
                zb = min(v.z for v in barkv)
                base = [v for v in barkv if v.z < zb + 0.6]
                cx, cy = sum(v.x for v in base) / len(base), sum(v.y for v in base) / len(base)
            else:
                cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
            pts = [(Vector((cx, cy, hi.z)), None)]
        else:
            # GapTrees closes the sky gap between the far-bank houses (view B): planted tighter so no sky shows through
            spacing = max(1.4, cw * (0.4 if "GapTrees" in src else 0.65 if kind in ("tree", "small") else 0.9))
            pts = _thin([(f[0], f[1]) for f in m["faces"] if f[1].z > -0.2], spacing)
            pts = [(Vector((c.x, c.y, max([f[0].z for f in m["faces"] if (f[0].xy - c.xy).length < spacing]
                                          + [c.z]))), None) for c, _ in pts]
        for k, (c, _) in enumerate(pts):
            name = name0 if k == 0 else pick(kind, src, iid, (round(c.x), round(c.y)))
            mod = models[name]
            cover = any(k in src for k in COVER_ONLY)
            base = min([f[0].z for f in m["faces"] if (f[0].xy - c.xy).length < 2.5] + [c.z]) if cover else lo.z
            g = _ground(c.x, c.y, c.z, base, slope=cover)
            hgt = c.z - g
            s = max(0.55, min(1.35, hgt / mod["height_m"])) if hgt > 0.3 else 1.0
            plan.append((src, iid, farbank, name, Vector((c.x, c.y, g)), _h(src, k, c.x) * 2 * math.pi, (s, s, s)))
    for src, ks in sorted(summary.items()):
        n = sum(1 for r in plan if r[0] == src)
        log(f"trees: {src}: masses {ks} -> {n} library instances")
    counts = {}
    for k, (src, iid, farbank, name, p, rot, s) in enumerate(plan):
        far = math.hypot(p.x - BLOCK_CENTRE[0], p.y - BLOCK_CENTRE[1]) > NEAR_M
        mw = Matrix.Translation(p) @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
        for j, me in enumerate(mesh_of(name, far)):
            ob = bpy.data.objects.new(f"trees|{name}{'_Far' if far else ''}|{iid}|{k}" + (f"|{j}" if j else ""), me)
            ob.matrix_world = mw
            ob["zone"], ob["model"], ob["iid"] = "trees", "SM_L1_Trees_" + name + ("_Far" if far else ""), str(iid)
            ob["replaces"] = src
            ob["night_only"] = False
            ob["farbank"] = farbank
            coll.objects.link(ob)
        key = "trees " + name + ("_Far" if far else "")
        counts[key] = counts.get(key, 0) + 1
    return counts


# ---------------------------------------------------------------- render: one lighting set-up for all views
KEYS = {
    # overcast late afternoon: soft, low contrast, a slightly warm horizon; haze starts beyond 150 m (the concept camera is 85 m from the jeweller)
    "day": dict(zenith="#7A8089", horizon="#B9B7B2", ground="#45464A", sky=1.3, sun="#F4E8D8", sun_power=0.9,
                sun_elev=14.0, sun_azim=250.0, sun_angle=40.0, haze="#B3AEA6", haze_start=150.0, haze_scale=520.0,
                haze_max=0.6, exposure=0.0, clouds=0.75),
    # night: dark blue ambient, every emitter on, a lamp light in every street and wall lamp
    "night": dict(zenith="#111A2E", horizon="#28324A", ground="#0A0B0E", sky=1.5, sun="#9DB0D8", sun_power=0.12,
                  sun_elev=35.0, sun_azim=150.0, sun_angle=2.0, haze="#141A26", haze_start=150.0, haze_scale=400.0,
                  haze_max=0.75, exposure=1.0, clouds=0.5),
}


def _hl(h):
    return MAT.hex_lin(h)


def world(key):
    k = KEYS[key]
    w = bpy.data.worlds.get("L1_World") or bpy.data.worlds.new("L1_World")
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.44, _hl(k["ground"])
    cr.elements[1].position, cr.elements[1].color = 0.75, _hl(k["zenith"])
    e = cr.elements.new(0.5)
    e.color = _hl(k["horizon"])
    e2 = cr.elements.new(0.56)
    e2.color = _hl(k["haze"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    # overcast cloud deck: darker and lighter patches above the horizon only
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.4
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.62
    sq = nt.nodes.new("ShaderNodeVectorMath")
    sq.operation = "MULTIPLY"
    sq.inputs[1].default_value = (1.0, 1.0, 4.0)
    nt.links.new(tc.outputs["Generated"], sq.inputs[0])
    nt.links.new(sq.outputs["Vector"], nz.inputs["Vector"])
    cm = nt.nodes.new("ShaderNodeMapRange")
    cm.inputs["From Min"].default_value, cm.inputs["From Max"].default_value = 0.38, 0.72
    nt.links.new(nz.outputs["Fac"], cm.inputs["Value"])
    up = nt.nodes.new("ShaderNodeMapRange")
    up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = 0.02, 0.25
    nt.links.new(sep.outputs["Z"], up.inputs["Value"])
    fm = nt.nodes.new("ShaderNodeMath")
    fm.operation = "MULTIPLY"
    nt.links.new(cm.outputs["Result"], fm.inputs[0])
    nt.links.new(up.outputs["Result"], fm.inputs[1])
    fm2 = nt.nodes.new("ShaderNodeMath")
    fm2.operation, fm2.inputs[1].default_value = "MULTIPLY", k.get("clouds", 0.0)
    nt.links.new(fm.outputs[0], fm2.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    nt.links.new(fm2.outputs[0], mix.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix.inputs[6])
    mix.inputs[7].default_value = (0.62, 0.63, 0.66, 1.0)
    nt.links.new(mix.outputs[2], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = k["sky"]
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bpy.context.scene.world = w
    sun = bpy.data.objects.get("L1_Sun")
    if sun is None:
        sun = bpy.data.objects.new("L1_Sun", bpy.data.lights.new("L1_Sun", "SUN"))
        bpy.context.scene.collection.objects.link(sun)
    sun.data.energy = k["sun_power"]
    sun.data.color = _hl(k["sun"])[:3]
    sun.data.angle = math.radians(k["sun_angle"])
    el, az = math.radians(k["sun_elev"]), math.radians(k["sun_azim"])
    d = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.view_settings.exposure = k["exposure"]


WET_SLOTS = {"Asphalt", "Asphalt_Patch", "Bitumen_Seal", "Stone_Flag", "Granite_Kerb", "Concrete_Slab", "Stone_Quay",
             "Setts_Gravel", "Gravel_Towpath", "Paint_Road_White", "Paint_Road_Yellow", "Slate_Roof", "Mud_Wet"}
WET_TAG = "L1_Wet"


def wet():
    """Review only: the concept is wet; ground and roof slots get darker, glossier, with puddle patches. Unity's
    materials are the slots' own; this pass only changes the assembly's review copies."""
    for m in bpy.data.materials:
        if m.get("slot") not in WET_SLOTS or not m.node_tree or m.node_tree.nodes.get(WET_TAG):
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.name = WET_TAG
        nz.inputs["Scale"].default_value = 0.22
        nz.inputs["Detail"].default_value = 5.0
        nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        roof = m["slot"] == "Slate_Roof"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.42, 0.58
        mr.inputs["To Min"].default_value = 0.55 if roof else 0.12
        mr.inputs["To Max"].default_value = 0.75 if roof else 0.6
        nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        r = bsdf.inputs["Roughness"]
        if r.is_linked:
            nt.links.new(r.links[0].from_socket, mul.inputs[0])
        else:
            mul.inputs[0].default_value = r.default_value
        nt.links.new(mr.outputs["Result"], mul.inputs[1])
        nt.links.new(mul.outputs[0], r)
        c = bsdf.inputs["Base Color"]
        dk = nt.nodes.new("ShaderNodeMix")
        dk.data_type, dk.blend_type = "RGBA", "MULTIPLY"
        dk.inputs[0].default_value = 1.0
        if c.is_linked:
            nt.links.new(c.links[0].from_socket, dk.inputs[6])
        else:
            dk.inputs[6].default_value = c.default_value
        dk.inputs[7].default_value = (0.8, 0.8, 0.8, 1.0)
        nt.links.new(dk.outputs[2], c)


HAZE_TAG = "L1_Haze"


def haze(key):
    """One distance haze for every material: mixes towards the haze colour beyond haze_start (Unity fog stand-in)."""
    k = KEYS[key]
    for m in bpy.data.materials:
        nt = m.node_tree
        if nt is None:
            continue
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
        if out is None or not out.inputs["Surface"].is_linked:
            continue
        mix = nt.nodes.get(HAZE_TAG)
        if mix is None:
            src = out.inputs["Surface"].links[0].from_socket
            cam = nt.nodes.new("ShaderNodeCameraData")
            sub = nt.nodes.new("ShaderNodeMath")
            sub.operation, sub.inputs[1].default_value, sub.use_clamp = "SUBTRACT", k["haze_start"], False
            mx = nt.nodes.new("ShaderNodeMath")
            mx.operation, mx.inputs[1].default_value = "MAXIMUM", 0.0
            dv = nt.nodes.new("ShaderNodeMath")
            dv.operation, dv.name = "DIVIDE", HAZE_TAG + "_scale"
            ex = nt.nodes.new("ShaderNodeMath")
            ex.operation = "EXPONENT"
            om = nt.nodes.new("ShaderNodeMath")
            om.operation, om.inputs[0].default_value = "SUBTRACT", 1.0
            mn = nt.nodes.new("ShaderNodeMath")
            mn.operation, mn.name = "MINIMUM", HAZE_TAG + "_max"
            em = nt.nodes.new("ShaderNodeEmission")
            em.name = HAZE_TAG + "_col"
            mix = nt.nodes.new("ShaderNodeMixShader")
            mix.name = HAZE_TAG
            nt.links.new(cam.outputs["View Distance"], sub.inputs[0])
            nt.links.new(sub.outputs[0], mx.inputs[0])
            nt.links.new(mx.outputs[0], dv.inputs[0])
            nt.links.new(dv.outputs[0], ex.inputs[0])
            nt.links.new(ex.outputs[0], om.inputs[1])
            nt.links.new(om.outputs[0], mn.inputs[0])
            nt.links.new(mn.outputs[0], mix.inputs["Fac"])
            nt.links.new(src, mix.inputs[1])
            nt.links.new(em.outputs["Emission"], mix.inputs[2])
            nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        nt.nodes[HAZE_TAG + "_scale"].inputs[1].default_value = -k["haze_scale"]
        nt.nodes[HAZE_TAG + "_max"].inputs[1].default_value = k["haze_max"]
        nt.nodes[HAZE_TAG + "_col"].inputs["Color"].default_value = _hl(k["haze"])
        nt.nodes[HAZE_TAG + "_col"].inputs["Strength"].default_value = k["sky"]


LAMP_LIGHTS = {   # model: (level offset of the light from the pivot, watts, radius)
    "SM_L1_Furniture_StreetLamp": ((0.0, 3.75, 0.0), 120.0, 0.12),
    "SM_L1_TerraceRow_WallLamp": ((-0.2, -0.2, 0.0), 25.0, 0.05),
    "SM_L1_Viaduct_TunnelLight": ((0.0, -0.1, 0.0), 40.0, 0.2),
    "SM_L1_FarBankSouth_WallLamp": ((0.0, 0.1, 0.25), 25.0, 0.05),
    "SM_L1_FarBankWest_P84_WallLamp": ((0.0, 0.0, -0.3), 25.0, 0.05),
    "SM_L1_FarBankWest_B22_Lamp": ((0.0, 3.4, 0.0), 60.0, 0.1),
    "SM_L1_Jeweller_P03_WallLantern": ((0.0, -0.1, 0.2), 30.0, 0.05),
    "SM_L1_Jeweller_Bulkhead": ((0.0, -0.12, 0.0), 15.0, 0.05),
}


def night_lights(on):
    coll = bpy.data.collections.get("NightLights")
    if coll is None:
        coll = bpy.data.collections.new("NightLights")
        bpy.context.scene.collection.children.link(coll)
        for ob in list(bpy.data.objects):
            spec = LAMP_LIGHTS.get(ob.get("model", ""))
            if not spec or ob.get("lampdone"):
                continue
            ob["lampdone"] = True
            off, w, r = spec
            ld = bpy.data.lights.new("L_" + ob.name, "POINT")
            ld.energy, ld.shadow_soft_size = w, r
            ld.color = _hl("#FFC88A")[:3]
            lo = bpy.data.objects.new("L_" + ob.name, ld)
            lo.location = ob.matrix_world @ B(off)
            coll.objects.link(lo)
    coll.hide_render = not on


def setup_render(res_x, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    dev = "CPU"
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                dev = kind
                break
        except Exception:
            continue
    sc.cycles.device = "GPU" if dev != "CPU" else "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPTIX" if dev == "OPTIX" else "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 6
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 1.0
    sc.render.resolution_x = res_x
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Base Contrast"
    except Exception:
        pass
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    return dev


def cam_from(name, pos, fwd, angle_y, res_x, res_y, clip=0.05):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.context.scene.collection.objects.link(cam)
    f = fwd.normalized()
    r = f.cross(Vector((0, 0, 1))).normalized()
    u = r.cross(f)
    rot = Matrix(((r.x, u.x, -f.x), (r.y, u.y, -f.y), (r.z, u.z, -f.z)))
    cam.matrix_world = Matrix.Translation(pos) @ rot.to_4x4()
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = angle_y
    cam.data.clip_start, cam.data.clip_end = clip, 3000.0
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res_x, res_y
    return cam


def fwd_yaw(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)))


EYE = 1.65
PLAYER_FOV_V = 60.0
HIGH = (3.0, 12.8, 3.0)        # 5 m above the jeweller's ridge (7.8), over the middle of the corner block
VIEWS = {
    # name: (kind, level position, yaw, pitch, reference crop)
    "concept":        ("concept", None, None, None, "concept_01_1600.jpg"),
    "e_daystart":     ("eye", (-9.7, EYE, -4.0), 62.0, 2.0, None),
    "e_nightstart":   ("eye", (13.9, EYE, -2.9), 285.0, 2.0, None),
    "e_shopwindow_B": ("eye", (2.9, EYE, -1.2), 180.0, 3.0, "view_B_1600.jpg"),
    "e_shelter_C":    ("eye", (-9.7, EYE, -5.2), 356.0, 3.0, "view_C_1600.jpg"),
    "e_quayend_D":    ("eye", (-1.0, EYE, -14.4), 80.0, 3.0, "view_D_1600.jpg"),
    "e_cafe":         ("eye", (-2.5, EYE, 7.9), 165.0, 0.0, None),
    "e_railing":      ("eye", (2.9, EYE, -14.6), 8.0, 6.0, None),
    "high_N":         ("high", HIGH, 0.0, -12.0, None),
    "high_E":         ("high", HIGH, 90.0, -12.0, None),
    "high_S":         ("high", HIGH, 180.0, -12.0, None),
    "high_W":         ("high", HIGH, 270.0, -12.0, None),
    # the review set of the whole (round 2 on): front door from across Quay Road, along the canal to the viaduct,
    # across the water from the shop window, and over the block from above the jeweller's corner
    "ground_front":   ("look", (-8.9, EYE, -14.5), (-0.45, 1.9, 0.75), None, None),
    "ground_quay":    ("eye", (-10.2, EYE, -15.0), 97.0, 2.0, None),
    "ground_far":     ("eye", (2.9, EYE, -1.2), 180.0, 3.0, "view_B_1600.jpg"),
    "high_corner":    ("high", (-1.5, 6.4 + 5.0, -1.5), 32.0, -9.0, None),
}
NIGHT_SET = ["concept", "e_nightstart", "e_shopwindow_B", "e_shelter_C", "e_quayend_D", "e_railing"]
REVIEW_SET = ["concept", "ground_front", "ground_quay", "ground_far", "high_corner"]


def set_view(name):
    kind, pos, yaw, pitch, _ = VIEWS[name]
    farbank_hidden = kind == "concept"
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        hide = bool(ob.get("night_only")) and bpy.context.scene.get("key") != "night"
        if farbank_hidden and ob.get("farbank") and ob.get("model") != "SM_L1_FarBankSouth_Terrace":
            hide = True
        ob.hide_render = hide
    if kind == "concept":
        c = BLOCK["camera"]
        y, p = math.radians(c["yaw_deg"]), math.radians(c["pitch_deg"])
        f = Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), -math.sin(p)))
        res_x = 1280
        return cam_from("Cam", B(c["pos"]), f, 2 * math.atan(c["height"] / 2 / c["focal_px"]), res_x,
                        round(res_x * c["height"] / c["width"]), clip=1.0)
    if kind == "look":
        return cam_from("Cam", B(pos), B(yaw) - B(pos), math.radians(PLAYER_FOV_V), 1280, 720)
    if kind == "high":
        return cam_from("Cam", B(pos), fwd_yaw(yaw, pitch), math.radians(62.0), 1280, 720)
    return cam_from("Cam", B(pos), fwd_yaw(yaw, pitch), math.radians(PLAYER_FOV_V), 1280, 720)


def stage_render(views, key, samples):
    sc = bpy.context.scene
    sc["key"] = key
    dev = setup_render(1280, samples)
    world(key)
    wet()
    haze(key)
    set_emission(key)
    night_lights(key == "night")
    out = os.path.join(OUT, "round" + arg("--round", "1"))
    os.makedirs(out, exist_ok=True)
    for v in views:
        set_view(v)
        t = time.time()
        sc.render.filepath = os.path.join(out, f"{v}_{key}.jpg")
        bpy.ops.render.render(write_still=True)
        log(f"render {v} {key} on {dev}: {time.time() - t:.0f} s")

# ---------------------------------------------------------------- check: closed views, floating, intersections
def point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        (x1, z1), (x2, z2) = poly[i], poly[(i + 1) % n]
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1:
            inside = not inside
    return inside


def ranges(bs, step=2):
    out, run = [], []
    for b in sorted(bs):
        if run and b - run[-1] > step:
            out.append(run)
            run = []
        run.append(b)
    if run:
        out.append(run)
    if len(out) > 1 and out[0][0] == 0 and out[-1][-1] == 360 - step:
        out[0] = out[-1] + out[0]
        out.pop()
    return ", ".join(f"{r[0]}" if len(r) == 1 else f"{r[0]}-{r[-1]}" for r in out)


def stage_check():
    sc = bpy.context.scene
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            ob.hide_render = ob.hide_viewport = bool(ob.get("night_only"))
    dg = bpy.context.evaluated_depsgraph_get()
    rep = []
    poly = [s["from"] for s in BLOCK["boundary"]["segments"]]
    pts = []
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    x = min(xs) + 1.0
    while x < max(xs):
        z = min(zs) + 1.0
        while z < max(zs):
            if point_in_poly(x, z, poly):
                pts.append(("eye", (x, EYE, z)))
            z += 3.0
        x += 3.0
    # 5 m at the jeweller's first-floor windows, just outside each window (door face and shop-window face)
    for p in [(1.7, 5.0, -0.4), (4.3, 5.0, -0.4), (-1.0, 5.0, 1.0), (7.15, 5.0, -0.4)]:
        pts.append(("window", p))
    escapes = {}
    for kind, p in pts:
        o = B(p)
        for el in range(-3, 3):
            for b in range(0, 360, 2):
                d = fwd_yaw(b, el)
                hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o, d, distance=3000.0)
                if not hit:
                    escapes.setdefault((kind, p), {}).setdefault(el, []).append(b)
    rep.append(f"## Closed-view rays: {len(pts)} points ({sum(1 for k, _ in pts if k == 'eye')} at eye height on a 3 m "
               f"grid inside boundary.segments, 4 at 5 m before the jeweller's first-floor windows), bearings every "
               f"2 degrees, elevation -3 to +2 degrees")
    allb = {}
    for (kind, p), els in sorted(escapes.items()):
        for el, bs in sorted(els.items()):
            rep.append(f"- {kind} ({p[0]:.1f}, {p[1]:.2f}, {p[2]:.1f}) elevation {el:+d}: open at bearings {ranges(bs)}")
            for b in bs:
                allb.setdefault(el, set()).add(b)
    if not escapes:
        rep.append("- no ray leaves the scene")
    for el, bs in sorted(allb.items()):
        rep.append(f"- union, elevation {el:+d}: {ranges(bs)}")
    # things that stand on no ground: lowest vertices of every placed model, a ray down from each
    rep.append("\n## Standing on no ground (gap under the lowest vertices > 0.15 m)")
    skip_models = ("Terrain", "Horizon", "Embankment", "Streets", "Water", "CanalBed", "Hillside", "Bank", "Ivy",
                   "Scrub", "LitWindows", "Railway", "WallLamp", "TunnelLight", "Lamp_", "Ladder", "MooringRing",
                   "Signal", "Mast", "RailRun", "Undergrowth", "Wall_", "Awning", "Padlock", "Fan", "Lid", "Gate")
    seen = set()
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.get("model") or ob.get("night_only"):
            continue
        m = ob["model"]
        if any(s in m for s in skip_models):
            continue
        mw = ob.matrix_world
        vs = [mw @ v.co for v in ob.data.vertices]
        if not vs:
            continue
        zmin = min(v.z for v in vs)
        low = [v for v in vs if v.z < zmin + 0.03]
        low = low[:: max(1, len(low) // 12)]
        gaps = []
        for v in low:
            # from 0.3 m above the vertex, so a foot sunk into a paving slab finds the slab's top, not its underside;
            # the object's own faces and other parts of the same instance are passed through
            o, g = v + Vector((0, 0, 0.3)), None
            for _ in range(8):
                hit, loc, nrm, idx, hob, mtx = sc.ray_cast(dg, o, Vector((0, 0, -1)), distance=50.0)
                if not hit:
                    break
                if hob.name == ob.name or hob.name.split("|")[:4] == ob.name.split("|")[:4] or nrm.z < 0.2:
                    o = loc - Vector((0, 0, 0.002))
                    continue
                g = loc.z
                break
            gaps.append((g, v))
        bad = [(g, v) for g, v in gaps if g is None or v.z - g > 0.15]
        if len(bad) >= max(1, len(gaps) // 2):
            key = (ob.get("zone"), m, ob.get("iid"))
            if key in seen:
                continue
            seen.add(key)
            g = [v.z - h for h, v in bad if h is not None]
            v0 = bad[0][1]
            rep.append(f"- {ob['zone']} {m} {ob['iid']} at level ({v0.x:.1f}, {zmin:.2f}, {v0.y:.1f}): "
                       f"{len(bad)}/{len(gaps)} low points float, gap "
                       + (f"{min(g):.2f} to {max(g):.2f} m" if g else "nothing below"))
    # intersections between zones: triangle overlap of every pair of instances from different zones whose boxes meet
    rep.append("\n## Cross-zone intersections (triangle pairs; boxes overlapping)")
    obs = [o for o in bpy.data.objects if o.type == "MESH" and o.get("zone")]
    big = ("Terrain", "Horizon", "Streets", "LitWindows", "Terraces", "CanalBed")
    info = []
    for o in obs:
        if any(s in o["model"] for s in big):
            continue
        cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
        hi = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
        info.append((o, lo, hi))
    bvh = {}

    def tree(o):
        if o.name not in bvh:
            me = o.data
            vs = [o.matrix_world @ v.co for v in me.vertices]
            bvh[o.name] = BVHTree.FromPolygons(vs, [p.vertices[:] for p in me.polygons])
        return bvh[o.name]
    hits = []
    for i in range(len(info)):
        a, alo, ahi = info[i]
        for j in range(i + 1, len(info)):
            b, blo, bhi = info[j]
            if a["zone"] == b["zone"]:
                continue
            if any(ahi[k] < blo[k] or bhi[k] < alo[k] for k in range(3)):
                continue
            n = len(tree(a).overlap(tree(b)))
            if n:
                lo = Vector([max(alo[k], blo[k]) for k in range(3)])
                hi = Vector([min(ahi[k], bhi[k]) for k in range(3)])
                hits.append((n, a, b, lo, hi))
    hits.sort(key=lambda h: -h[0])
    for n, a, b, lo, hi in hits:
        rep.append(f"- {n:5d}  {a['zone']} {a['model']} {a['iid']}  x  {b['zone']} {b['model']} {b['iid']}  in level "
                   f"x {lo.x:.1f}..{hi.x:.1f}, y {lo.z:.1f}..{hi.z:.1f}, z {lo.y:.1f}..{hi.y:.1f}")
    path = os.path.join(OUT, "round" + arg("--round", "1"), "checks.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(rep) + "\n")
    log(f"checks: {len(escapes)} points with open bearings, {len(seen)} floating, {len(hits)} intersections -> {path}")


def main():
    global LOGF
    os.makedirs(OUT, exist_ok=True)
    LOGF = open(os.path.join(OUT, "assemble.log"), "a", encoding="utf-8")
    stage = arg("--stage", "build")
    log(f"== {BATCH} {stage} {time.strftime('%Y-%m-%d %H:%M:%S')}")
    if stage == "build":
        zones = arg("--zones")
        zones = zones.split(",") if zones else DEFAULT_ZONES
        stage_build(zones)
    elif stage == "render":
        views = arg("--views")
        key = "night" if "--night" in argv else "day"
        views = views.split(",") if views else REVIEW_SET
        stage_render(views, key, int(arg("--samples", "48")))
    elif stage == "check":
        stage_check()


main()