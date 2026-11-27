"""Batch08b_LootBag: the loot bag rebuilt as simulated soft goods (supersedes the three Batch08 bag models).

    blender -b --factory-startup --python Art/Blender/Batch08b_LootBag/build.py -- --round 1 [--no-render]
    powershell -File Art/Blender/Batch08b_LootBag/run.ps1 -Script build.py -Arguments "--round 1" -Log build

Steps: the cloth runs (sim.py; cached in Builds/bag-cache, rebuilt when missing or with --resim), the folded state
(fold.py), per state the game shell, sewn, free and hard parts (bagparts.py, assemble.py), the wear mask, the normal
bake from the high poly (shell, webbing, stitches), FBX and LODs, metrics.json, the review renders (review_bag.py).

Reference (3 percent rule): a 95 L duffel holdall of the 711 x 406 x 406 mm class (The North Face Base Camp Duffel L
page: 71.12 x 40.64 x 40.64 cm, 95 L, 1000D body); no maker marks are modelled, the maker is named only as the
source of the dimensions.
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(REPO, "Art", "Blender", "Batch08_ToolsGear"))
sys.path.insert(2, os.path.join(REPO, "Tools", "blender"))

from drylib import materials as MAT      # noqa: E402
from drylib import geo                   # noqa: E402
import common as C08                     # noqa: E402
import pattern as PT                     # noqa: E402
import sim as SIM                        # noqa: E402
import fold as FO                        # noqa: E402
import bagparts as BP                    # noqa: E402
import assemble as AS                    # noqa: E402

BATCH = "Batch08b_LootBag"
NAMES = {"full": "SM_Gear_Bag_Full", "open": "SM_Gear_Bag_Open", "folded": "SM_Gear_Bag_Folded"}
STATES = ("full", "open", "folded")
BUDGET = 8000
TEX = 2048
LINING_T = 0.005
WEAR_SEED = 808
FIXED_SHELL_TARGET = {"full": 5104}     # round 2's budget for the full shell (approved; round 3 changes only webbing)
EXPORT = os.path.join(REPO, "Art", "Export", BATCH)
U = geo.blender_to_unity


def r4(v):
    return [round(float(x), 4) for x in v]


def load_cache(state, log, resim=False):
    path = os.path.join(SIM.CACHE, f"{state}.npz")
    if resim or not os.path.isfile(path):
        log(f"cloth run {state} (no cache)")
        SIM.run(state, SIM.CACHE, log=log)
    co = np.load(path)["co"]
    meta = json.load(open(os.path.join(SIM.CACHE, f"{state}.json"), encoding="utf-8"))
    return co, meta


def shell_positions(state, caches, log):
    if state in ("full", "open"):
        co = caches[state][0].copy()
        lift = max(0.0, -float(co[:, 2].min()))
        co[:, 2] += lift                    # the solver lets the base sink up to a few mm into the floor
        return [Vector(c) for c in co], {"lifted_out_of_floor_mm": round(lift * 1000, 1)}
    # round 3: the pressed flat run rolled along a spiral (fold.roll_spiral), the strap drawing it in at the middle
    rest = np.array([tuple(v) for v in PT.Pattern().verts])
    co, info = FO.roll_spiral(rest, caches["flat"][0].copy(), log=log)
    x_s = 0.03
    co = FO.roll_squeeze(co, x_s)
    info["strap_squeeze_mm"] = 6.0
    info["strap_x_m"] = x_s
    info["size_m"] = r4(co.max(axis=0) - co.min(axis=0))
    log(f"  folded pack {info}")
    return [Vector(c) for c in co], info


# ---------------------------------------------------------------- wear (vertex colour 'Wear': R scuffs, G polish,
# B dust, A = 1 - worn through), from the pattern coordinates the shell carries in UV0

def _n(p, s=1.0):
    return 0.5 + 0.5 * noise.noise(Vector(p) * s)


def shell_wear(kind, a, b_, base, world):
    """kind 'tube': a = s round the section from the zip, b_ = y along the bag; kind 'end': a = x, b_ = z on the
    end panel; base: on the ballistic base panel."""
    r = g = b = worn = 0.0
    if kind == "tube" and (base or min(a, PT.P - a) > PT.S_BASE):
        corner = max(0.0, (abs(b_) - (PT.L / 2 - 0.09)) / 0.09)
        d = min(a, PT.P - a)
        edge = max(0.0, 1.0 - abs(d - PT.S_BASE) / 0.05) * 0.6
        b = 0.70 + 0.25 * _n(world, 40)
        r = min(1.0, 0.45 + 0.35 * max(corner, edge) + 0.25 * _n(world, 25))
        worn = 0.75 * corner * (0.5 + 0.5 * _n(world, 60))
    elif kind == "tube":
        d = min(a, PT.P - a)
        b = 0.45 * max(0.0, (d - 0.38) / (PT.S_BASE - 0.38)) * (0.6 + 0.4 * _n(world, 30))
        r = 0.08 + 0.12 * _n(world, 70)
        # where the shoulder strap rides and rubs when the full bag is carried: the +x top panel by the handles
        rub = math.exp(-((d - 0.105) / 0.055) ** 2) * math.exp(-(b_ / 0.13) ** 2) * (1.0 if a < PT.P / 2 else 0.35)
        worn = 0.75 * rub * (0.6 + 0.4 * _n(world, 25))
        g = 0.3 * rub
    else:
        x, z = a, b_
        low = max(0.0, 1.0 - (z - PT.FLOOR_GAP) / 0.08)
        b = 0.15 + 0.6 * low
        r = 0.1 + 0.6 * low * (0.5 + 0.5 * _n(world, 25))
        worn = 0.35 * low * max(0.0, (abs(x) - 0.12) / 0.08)
    return (min(1.0, r), min(1.0, g), min(1.0, b), max(0.0, min(1.0, 1.0 - worn)))


def _pattern_of(uv1):
    """Pattern coordinates back from the BakeUV atlas (bagparts.shell_mesh)."""
    X, Y = uv1[0] * BP.ATLAS, uv1[1] * BP.ATLAS
    if Y < PT.L + 0.005:
        return "tube", X, Y - PT.L / 2
    for kind, (ox, oz) in BP.END_UV.items():
        if ox - 0.005 <= X <= ox + PT.W + 0.005:
            return "end", X - ox - PT.W / 2, Y - oz
    return "end", 0.0, 0.2

def write_wear(ob, kind):
    noise.seed_set(WEAR_SEED)
    me = ob.data
    if "Wear" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["Wear"])
    attr = me.color_attributes.new("Wear", "BYTE_COLOR", "CORNER")
    me.color_attributes.active_color = attr
    try:
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception:
        pass
    uv = me.uv_layers["BakeUV"].data if "BakeUV" in me.uv_layers else me.uv_layers["UVMap"].data
    names = [m.name for m in me.materials]
    mw = ob.matrix_world
    for poly in me.polygons:
        slot = names[poly.material_index] if names else ""
        for li in poly.loop_indices:
            co = mw @ me.vertices[me.loops[li].vertex_index].co
            if kind == "shell":
                if slot == BP.FL:
                    c = (0.05, 0.0, 0.10, 1.0)
                else:
                    kind, a, b_ = _pattern_of(uv[li].uv)
                    c = shell_wear(kind, a, b_, slot == BP.FB, co)
            elif kind == "webbing":
                pol = 0.8 if slot == BP.FN else 0.0       # the grip wrap is polished by hands
                c = (0.15 + 0.25 * _n(co, 60), pol, 0.10 + 0.4 * max(0.0, 0.08 - co.z) / 0.08,
                     0.80 if slot == BP.FN else 1.0)
            else:
                c = (0.45, 0.10, 0.05, 1.0)
            attr.data[li].color = c

# ---------------------------------------------------------------- bake

def plain_material():
    m = bpy.data.materials.get("BAKE_Plain") or bpy.data.materials.new("BAKE_Plain")
    return m


BAKE = dict(cage_extrusion_m=0.003, max_ray_distance_m=0.006, margin_px=8,
            note="rays start 3 mm outside the game mesh and search 6 mm inward: +-3 mm about the game surface, so a "
                 "ray cannot reach another cloth layer; each part is baked against its own high poly only")


BAKE_RAYS = {"folded": (0.0015, 0.003)}    # round 3: +-1.5 mm on the roll's webbing (turns lie 3 mm apart)


def _bake_part(scene, img, target, highs, cage, dist):
    coll = scene.collection
    low = target.copy()
    low.data = target.data.copy()
    coll.objects.link(low)
    low.data.uv_layers.active = low.data.uv_layers["BakeUV"]
    mat = bpy.data.materials.new("BAKE_target")
    mat.use_nodes = True
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    mat.node_tree.nodes.active = node
    low.data.materials.clear()
    low.data.materials.append(mat)
    for p in low.data.polygons:
        p.material_index = 0
    hcopies = []
    for h in highs:
        c = h.copy()
        c.data = h.data.copy()
        coll.objects.link(c)
        c.data.materials.clear()
        c.data.materials.append(plain_material())
        for p in c.data.polygons:
            p.material_index = 0
        hcopies.append(c)
    for o in scene.objects:
        o.select_set(False)
    for c in hcopies:
        c.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", use_selected_to_active=True,
                        cage_extrusion=cage, max_ray_distance=dist,
                        margin=BAKE["margin_px"], use_clear=False, target="IMAGE_TEXTURES")
    for o in hcopies + [low]:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.materials.remove(mat)


def normal_check(px):
    """px: (n, 4) float pixels. Shares of texels whose tangent-space normal points into the surface (blue < 128,
    z < 0) and of texels far from flat (blue < 192, z < 0.5)."""
    z = px[:, 2] * 2.0 - 1.0
    return {"into_surface_share": round(float((z < 0.0).mean()), 6), "far_from_flat_share": round(float((z < 0.5).mean()), 6),
            "texels": int(px.shape[0])}


def fill_inverted(px):
    """In place on (n, 4) pixels: every texel whose tangent normal points into the surface takes the mean of its
    valid 4-neighbours, the hole closing inward pass by pass, so it carries the fold round it instead of reading as a
    flat (pale) patch. Returns (texels filled, passes)."""
    n = np.stack([px[:, 0] * 2 - 1, px[:, 1] * 2 - 1, px[:, 2] * 2 - 1], axis=1).reshape(TEX, TEX, 3)
    bad = n[:, :, 2] < 0.0
    total = int(bad.sum())
    passes = 0
    while bad.any() and passes < 256:
        good = ~bad
        acc = np.zeros_like(n)
        cnt = np.zeros(bad.shape, dtype=np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            g = np.roll(good, (dy, dx), axis=(0, 1))
            acc += np.roll(n, (dy, dx), axis=(0, 1)) * g[:, :, None]
            cnt += g
        take = bad & (cnt > 0)
        v = acc[take] / cnt[take][:, None]
        v[:, 2] = np.maximum(v[:, 2], 0.05)
        v /= np.linalg.norm(v, axis=1)[:, None]
        n[take] = v
        bad &= ~take
        passes += 1
    out = n.reshape(-1, 3)
    px[:, 0], px[:, 1], px[:, 2] = (out[:, 0] + 1) / 2, (out[:, 1] + 1) / 2, (out[:, 2] + 1) / 2
    return total, passes


def bake_normal(scene, name, parts, path, log, cage=None, dist=None):
    """Tangent-space normal map on UV1 ('BakeUV'): each part (game shell, webbing) against its own high poly only,
    into one 2048 image filled flat first. Texels whose normal still points into the surface are counted, set flat
    and counted again; the build fails if any remain."""
    t0 = time.time()
    img = bpy.data.images.new(name, TEX, TEX, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.generated_color = (0.5, 0.5, 1.0, 1.0)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4
    scene.render.bake.margin = BAKE["margin_px"]
    cage = BAKE["cage_extrusion_m"] if cage is None else cage
    dist = BAKE["max_ray_distance_m"] if dist is None else dist
    for target, highs in parts:
        _bake_part(scene, img, target, highs, cage, dist)
    px = np.empty(TEX * TEX * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    before = normal_check(px)
    filled, passes = fill_inverted(px)
    after = normal_check(px)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    res = {"cage_extrusion_m": cage, "max_ray_distance_m": dist, "as_baked": before, "filled_texels": filled, "filled_share": round(filled / px.shape[0], 6),
           "fill_passes": passes, "fill": "round 3: texels pointing into the surface are filled from their valid "
           "neighbours (4-neighbour mean, grown inward pass by pass), not set flat", "as_saved": after}
    log(f"  baked {os.path.basename(path)} ({TEX} px) in {time.time() - t0:.0f} s: {res}")
    if after["into_surface_share"] > 0:
        raise RuntimeError(f"{name}: texels pointing into the surface remain")
    return res

# ---------------------------------------------------------------- one state

class Bag:
    """Shim for Batch08's export_lods and the review code: root empty, mesh children, empties."""

    def __init__(self, state):
        self.state = state
        self.name = NAMES[state]
        self.tag = "Bag" + state.title()
        self.root = None
        self.parts = []
        self.empties = []
        self.studio = Matrix.Identity(3)
        self.front = Vector((0, -1, 0))
        self.info = {}
        self.objs = {}


def mesh_faults(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    open_e = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    small = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
    zero = sum(1 for f in bm.faces if f.calc_area() < 1e-12)
    bm.free()
    return {"open_edges": open_e, "non_manifold_edges": nonman, "faces_under_0_01_mm2": small, "zero_area_faces": zero}


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def build_state(scene, state, caches, materials, coll, log):
    bag = Bag(state)
    pat = PT.Pattern(split_zip=(state == "open"))
    co, finfo = shell_positions(state, caches, log)
    bag.info["fold"] = finfo
    high = BP.shell_object(pat, co, coll, materials, f"{bag.name}__HighShell")
    ropes = {}
    web, hard, hi, emp, info = AS.assemble(state, pat, co, None, ropes, log, with_high=False)
    hw = web.tris() + hard.tris()
    web.bm.free(); hard.bm.free(); hi.bm.free()
    rim_est = 60 if state == "open" else 0
    target = (BUDGET - hw - rim_est - 80) // (2 if state == "open" else 1)
    if state in FIXED_SHELL_TARGET:          # the approved full bag keeps its round 2 game shell exactly
        target = FIXED_SHELL_TARGET[state]
    low, pc, step = game_shell(state, pat, co, target, coll, materials, f"{bag.name}_Shell", log)
    bag.info["game_shell_step_mm"] = round(step * 1000, 1)
    web, hard, hi, emp, info = AS.assemble(state, pat, co, low, ropes, log, with_high=True)
    wob = web.obj(coll, materials)
    wob.name = f"{bag.name}_Webbing"
    hob = hard.obj(coll, materials)
    hob.name = f"{bag.name}_Hardware"
    sob = hi.obj(coll, materials, recalc=False)
    sob.name = f"{bag.name}__HighStitches"
    # round 3: no subdivision on the high shell: it rounded the end seams away from the game shell and baked a band
    for p in low.data.polygons:
        p.use_smooth = True
    tex = os.path.join(EXPORT, f"T_Gear_Bag_{state.title()}_N.png")
    os.makedirs(EXPORT, exist_ok=True)
    cage, dist = BAKE_RAYS.get(state, (None, None))
    # round 3: the rolled bag's shell is not baked: its pressed layers lie millimetres apart, so a bake reads other
    # layers (18 percent inverted at +-1.5 mm); the roll's folds are in the geometry, the map carries the webbing
    parts = [(wob, [wob, sob])] if state == "folded" else [(low, [high]), (wob, [wob, sob])]
    bake = bake_normal(scene, f"T_Gear_Bag_{state.title()}_N", parts, tex, log, cage, dist)
    if state == "open":
        BP.solidify_inside(low, LINING_T, materials, log)
    for o, kind in ((low, "shell"), (wob, "webbing"), (hob, "hardware")):
        write_wear(o, kind)
    # round 3: the body (the shell) rests on the floor, not the lowest stray part; parts that reach under the body
    # (harness, piping and strap where they pass under it) are pressed to the floor; anything more than 10 mm under
    # it is a fault
    zmin = min(v.co.z for v in low.data.vertices)
    for o in (low, wob, hob, high, sob):
        o.data.transform(Matrix.Translation((0, 0, -zmin)))
    under = {}
    for o in (wob, hob):
        zs = [v.co.z for v in o.data.vertices]
        under[o.name] = round(-min(zs) * 1000, 2) if min(zs) < 0 else 0.0
        if min(zs) < -0.010:
            raise RuntimeError(f"{o.name}: a part reaches {-min(zs) * 1000:.1f} mm under the floor (a stray strand?)")
        for v in o.data.vertices:
            if v.co.z < 0.0:
                v.co.z = 0.0
    if abs(min(v.co.z for v in low.data.vertices)) > 1e-6:
        raise RuntimeError(f"{bag.name}: the body does not rest on the floor")
    bag.info["parts_pressed_to_floor_mm"] = under
    for k in list(emp):
        emp[k] = emp[k] + Vector((0, 0, -zmin))
    if "points" in info:
        info["points"] = {k: [[p[0][0], p[0][1], p[0][2] - zmin], p[1]] for k, p in info["points"].items()}
    bag.info["lifted_to_floor_mm"] = round(-zmin * 1000, 2)
    root = bpy.data.objects.new(bag.name, None)
    root.empty_display_size = 0.1
    coll.objects.link(root)
    for o in (low, wob, hob):
        o.parent = root
    for nm, p in emp.items():
        e = bpy.data.objects.new(f"{bag.tag}__{nm}", None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = 0.03
        coll.objects.link(e)
        e.parent = root
        e.location = p
        bag.empties.append({"name": nm, "obj": e})
    high.hide_render = True
    sob.hide_render = True
    bag.root = root
    bag.objs = {"shell": low, "webbing": wob, "hardware": hob, "high": high, "stitches": sob}
    bag.info.update(info)
    bag.info["shell_target_triangles"] = target
    bag.info["texture"] = {"file": os.path.relpath(tex, REPO).replace("\\", "/"), "size_px": [TEX, TEX],
                           "uv": "UV1 'BakeUV' (pattern packed in a 1.6 m square: 1280 px/m)",
                           "content": "tangent-space normal (MikkTSpace, OpenGL +Y as Blender bakes; Unity: import as normal map)"}
    bag.info["bake"] = dict(bake, settings=BAKE)
    bag.info["high_poly_triangles"] = {"shell": tri_count(high), "stitches": tri_count(sob)}
    log(f"{bag.name}: shell {tri_count(low)}, webbing {tri_count(wob)}, hardware {tri_count(hob)} = "
        f"{tri_count(low) + tri_count(wob) + tri_count(hob)} triangles; stitches {info['stitches']}")
    return bag, pat, co, ropes

def carried_variant(bag, pat, co, ropes, coll, materials, log):
    """Review only (not exported): the full bag's handles pulled taut through the grip wrap to a hand point 120 mm
    over the top, the strap hanging free, for the carried shots. The shell keeps the floor shape: a carried shape
    (sag between the handle roots, bulging base) is a design ticket (review round 1, in-use #2)."""
    lift = bag.info.get("lifted_to_floor_mm", 0.0) / 1000.0
    col = [Vector(c) + Vector((0, 0, lift)) for c in co]
    up = next(e["obj"] for e in bag.empties if e["name"] == "Use_Point").location
    hand = Vector((up.x, up.y, up.z + 0.12))
    web, hard, hi, emp, info = AS.assemble("full", pat, col, bag.objs["shell"], ropes, log, with_high=False, carry=hand)
    hi.bm.free()
    w = web.obj(coll, materials)
    w.name = bag.name + "__CarriedWebbing"
    h = hard.obj(coll, materials)
    h.name = bag.name + "__CarriedHardware"
    for o, k in ((w, "webbing"), (h, "hardware")):
        write_wear(o, k)
        o.parent = bag.root
        o.hide_render = True
    bag.objs["carried_webbing"], bag.objs["carried_hardware"] = w, h
    bag.info["carried_hand_point_m"] = r4(hand)


# ---------------------------------------------------------------- export

def bag_meshes(bag):
    return [bag.objs[k] for k in ("shell", "webbing", "hardware")]


def export_bag(bag):
    os.makedirs(EXPORT, exist_ok=True)
    path = os.path.join(EXPORT, bag.name + ".fbx")
    for o in bpy.context.scene.objects:
        o.select_set(False)
    renamed = []
    for e in bag.empties:
        renamed.append((e["obj"], e["obj"].name))
        e["obj"].name = e["name"]
    objs = [bag.root] + bag_meshes(bag) + [e["obj"] for e in bag.empties]
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = bag.root
    C08._fbx(path, bake=False)
    for eo, nm in renamed:
        eo.name = nm
    for o in objs:
        o.select_set(False)
    return path


def roundtrip(bag, fbx, log):
    want_mn, want_mx = C08.bounds(bag_meshes(bag))
    want_e = {e["name"]: e["obj"].matrix_world.translation.copy() for e in bag.empties}
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=False)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == "MESH"]
    gmn, gmx = C08.bounds(meshes)
    got_e = {o.name.split(".")[0]: o.matrix_world.translation.copy() for o in new if o.type == "EMPTY"}
    dev_b = max(max(abs(a - b) for a, b in zip(gmn, want_mn)), max(abs(a - b) for a, b in zip(gmx, want_mx)))
    dev_e = max([(got_e[k] - v).length for k, v in want_e.items() if k in got_e] or [0.0])
    uv_ok = all("BakeUV" in o.data.uv_layers and "UVMap" in o.data.uv_layers for o in meshes)
    wear = all("Wear" in o.data.color_attributes for o in meshes)
    slots = sorted({m.name.split(".")[0] for o in meshes for m in o.data.materials if m})
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    res = {"objects": len(new), "meshes": len(meshes), "mesh_bounds_max_dev_mm": round(dev_b * 1000, 3),
           "empties_max_dev_mm": round(dev_e * 1000, 3), "missing_empties": [k for k in want_e if k not in got_e],
           "uv_layers_kept": uv_ok, "wear_vertex_colours": wear, "material_slots": slots,
           "ok": dev_b < 0.0005 and dev_e < 0.0005 and uv_ok and wear}
    log(f"  fbx round trip {bag.name}: {res}")
    return res


# ---------------------------------------------------------------- metrics

REF_SIZE = (0.711, 0.406, 0.406)
REF_VOLUME = 0.095


def closed_volume(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.transform(ob.matrix_world)
    v = abs(bm.calc_volume(signed=True))
    bm.free()
    return v


def bag_metrics(bag, fbx, lods, trip, sim_meta):
    ms = bag_meshes(bag)
    mn, mx = C08.bounds(ms)
    smn, smx = C08.bounds([bag.objs["shell"]])
    tri = sum(tri_count(o) for o in ms)
    faults = {o.name: mesh_faults(o) for o in ms}
    slots = []
    for o in ms:
        for m in o.data.materials:
            if m and m.name not in slots:
                slots.append(m.name)
    ref = []
    if bag.state == "full":
        meas = (smx.y - smn.y, smx.x - smn.x, smx.z - smn.z)
        dev = [round(100 * (b - a) / a, 2) for a, b in zip(REF_SIZE, meas)]
        ref.append({"what": "length x width x height of the filled shell (handles, strap and hardware excluded)",
                    "ref_m": REF_SIZE, "measured": r4(meas), "deviation_pct": dev,
                    "within_3pct": all(abs(d) <= 3.0 for d in dev),
                    "source": "The North Face Base Camp Duffel L page: 71.12 x 40.64 x 40.64 cm, 95 L; no brand on the model"})
        vol = closed_volume(bag.objs["shell"])
        ref.append({"what": "enclosed volume of the filled game shell", "ref_m3": REF_VOLUME, "measured_m3": round(vol, 4),
                    "deviation_pct": round(100 * (vol - REF_VOLUME) / REF_VOLUME, 1),
                    "note": "derived, not a reference dimension: the shell is measured round the packed take"})
    pat = PT.Pattern()
    ref.append({"what": "pattern as cut (all three states): tube length, end panel width and height", "measured_m":
                [PT.L, PT.W, PT.H], "ref_m": REF_SIZE,
                "deviation_pct": [round(100 * (PT.L - 0.711) / 0.711, 2), round(100 * (PT.W - 0.406) / 0.406, 2),
                                  round(100 * (PT.H - 0.406) / 0.406, 2)],
                "corner_radius_m": PT.RC, "section_perimeter_m": round(PT.P, 4),
                "nominal_sewn_volume_m3": round(_pattern_volume(pat), 4),
                "note": "the tube is cut 645 mm on purpose: loaded, the end panels dome out by about 40 mm each and "
                        "the bag measures the 711 mm class length (first runs cut at 711 mm measured 773 to 778 mm "
                        "loaded, +9 percent). The outside dimensions of the full bag are the reference check; the "
                        "cut is the means"})
    out = {"role": f"Loot bag, {bag.state}: 95 L class duffel holdall in coated 1000D nylon, 840D ballistic base, "
                   "lighter lining; coil zip with a double slider; two 38 mm webbing handles on a harness round the "
                   "bag, grip wrap; shoulder strap with snap hooks on D-rings. Simulated soft goods (Batch08b).",
           "kind": "hero", "triangles": tri, "budget": BUDGET, "within_budget": tri <= BUDGET,
           "triangles_by_part": {o.name: tri_count(o) for o in ms},
           "size_unity": r4(U(mx - mn)), "bounds_unity": {"min": r4(U(mn)), "max": r4(U(mx))},
           "shell_size_unity": r4(U(smx - smn)),
           "material_slots": slots, "unknown_slots": [s for s in slots if s not in MAT.CLASSES],
           "reference": ref, "mesh_faults": faults,
           "open_edges": sum(f["open_edges"] for f in faults.values()),
           "faces_under_0_01_mm2": sum(f["faces_under_0_01_mm2"] for f in faults.values()),
           "zero_area_faces": sum(f["zero_area_faces"] for f in faults.values()),
           "empties": [{"name": e["name"], "unity_local": r4(U(e["obj"].matrix_world.translation))} for e in bag.empties],
           "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"), "fbx_round_trip": trip,
           "lods": lods, "texture": bag.info.get("texture"), "texel_density_px_per_m": {"UV0 tiling classes": 1024,
                                                                                         "UV1 unique normal": 1280},
           "simulation": sim_meta, "assembly": {k: v for k, v in bag.info.items() if k != "texture"},
           "status": "in-repo, round 1 for review"}
    return out


def _pattern_volume(pat):
    ob = pat.mesh("__vol", bpy.context.scene.collection)
    v = closed_volume(ob)
    bpy.data.objects.remove(ob, do_unlink=True)
    return v


def take_table():
    rows = []
    for name, packed, unity, value in PT.LOOT:
        rows.append({"piece": name, "builder_size_unity_m": list(unity), "volume_l": round(unity[0] * unity[1] * unity[2] * 1000, 2),
                     "value": value})
    return {"source": "Assets/_Project/Editor/JewellerBuilder.cs, MakeLoot and AddLoot boxes (three trays, gold bar "
                      "case, two watch boxes, cash box)", "pieces": rows,
            "total_l": round(PT.take_volume() * 1000, 2),
            "note": "the brief's 79.5 L is not reproduced from the builder boxes (78.55 L); the display watch "
                    "(SecurityPass, 300 x 80 x 200 mm trigger box) is not packed: it is one watch, not a box",
            "packing": [{"piece": PT.LOOT[k][0], "centre_m": [cx, cy], "base_z_m": z0, "yaw_deg": yaw}
                        for k, cx, cy, z0, yaw, roll in PT.PACK]}

DECISIONS = [
    "Method: the bag is a sewn pattern (pattern.py) meshed as one welded shell; the cut tube is 645 mm and the end "
    "panels 420 x 406 mm, so that loaded the bag measures the 711 x 406 x 406 mm class outside. The nominal sewn bag "
    "is the cloth's rest shape. One fabric for all runs (sim.COMMON: bending 60, compression 80, mass 0.5, shrink "
    "0.01; the harness bands a stiffer vertex group, bending x5).",
    "Full: the shell closes round collision proxies of the packed L1 take that grow from 86 percent to full size; "
    "pressure 0.3. Approved in round 2 (docs/art-review/Batch08b_LootBag.md); round 3 changes only its webbing "
    "(closed, square-cut) and its normal bake (fill, no subdivision on the high shell).",
    "Open: the bag rests over a 290 x 560 x 150 mm collision block (not exported) with both zip edges softly pinned "
    "(pin stiffness 0.8) to a 340 x 580 mm mouth at 240 mm, opened over 40 frames, self-collision on.",
    "Folded (round 3): the pressed flat run (sim 'flat', plate to 16 mm) with its crumple scaled to 35 percent, both "
    "long edges turned in, rolled along an Archimedean spiral whose turns lie the sheet thickness plus 3 mm apart "
    "(fold.roll_spiral, gap 3 mm, core radius 14 mm): no two layers can meet. The strap is laid once round the roll and draws it in 6 mm. The "
    "round 2 hinge-fold run (sim state 'fold') is kept in sim.py but no longer used.",
    "Game shell: the pattern re-meshed coarser and placed on the simulated surface (build.game_shell); the open bag "
    "has a 5 mm lining layer (Fabric_Lining, no unique map). Webbing sewn to the shell is a closed solid (top face and "
    "two sides sloping to a keel under it, capped ends); free webbing is solved as ropes against the shell.",
    "Normal maps (UV1): each part baked against its own high poly (+-3 mm rays; the rolled bag's webbing +-1.5 mm, "
    "its shell not baked because its layers lie millimetres apart). Texels pointing into the surface are filled from "
    "their valid neighbours, not set flat; the build fails if any remain (assembly.bake).",
    "Materials: no new class. Fabric_Ballistic stepped to #26282B (luma 40) in round 2 so the base separates.",
    "The body (shell) rests on the floor; webbing, piping and strap under it are pressed to the floor, and a part more "
    "than 10 mm under the floor fails the build.",
    "The batch 08 bag FBX files stay in Art/Export/Batch08_ToolsGear until this batch is approved; these replace "
    "them under the same model names.",
]
INTEGRATION = [
    "Same model names as Batch08 (SM_Gear_Bag_Folded, _Open, _Full): the Unity model table needs no new rows; "
    "point the three rows at Art/Export/Batch08b_LootBag once approved.",
    "Each FBX: root empty <name> with three meshes (<name>_Shell, _Webbing, _Hardware) and the empties Grip_R and "
    "Use_Point. UV0 'UVMap' carries the tiling class detail in metres; UV1 'BakeUV' carries the unique normal map "
    "T_Gear_Bag_<State>_N.png (2048, normal map import, MikkTSpace).",
    "Material variants: the bag's Fabric_Nylon, Fabric_Ballistic, Fabric_Lining and Nylon_Webbing slots take a "
    "variant of the class material that adds the bag's normal map on UV1 (detail normal of the class stays on UV0).",
    "Vertex colour 'Wear' (R scuffs, G hand polish, B dust, A = 1 - worn through) as every Batch08 model.",
    "LOD1 and LOD2 are single static meshes (collapse decimation of LOD0 at 50 and 25 percent).",
]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    resim = "--resim" in argv
    only_views = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    caches = {s: load_cache(s, log, resim) for s in ("full", "open", "flat")}
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.frame_set(1)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    materials = MAT.build_all()
    MAT.build_tool_details(materials)
    for name in (BP.FN, BP.NW, BP.FB, BP.FL):
        MAT.add_worn_through(materials[name], "fabric")
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    bags = {}
    for st in STATES:
        log(f"state {st}")
        bag, pat_, co_, ropes_ = build_state(scene, st, caches, materials, coll, log)
        bags[st] = bag
        if st == "full":
            carried_variant(bag, pat_, co_, ropes_, coll, materials, log)
    metrics = {}
    for st in STATES:
        bag = bags[st]
        fbx = export_bag(bag)
        trip = roundtrip(bag, fbx, log)
        lods = [dict(d, fbx=os.path.relpath(d["fbx"], REPO).replace("\\", "/")) for d in C08.export_lods(bag, EXPORT)]
        meta = caches[st][1] if st != "folded" else {"flat_run": caches["flat"][1], "fold": bag.info.get("fold")}
        metrics[bag.name] = bag_metrics(bag, fbx, lods, trip, meta)
        e = metrics[bag.name]
        log(f"{bag.name}: {e['triangles']} tris {e['triangles_by_part']}, size {e['size_unity']}, shell "
            f"{e['shell_size_unity']}, lods {[(d['lod'], d['triangles']) for d in lods]}, open edges {e['open_edges']}, "
            f"small {e['faces_under_0_01_mm2']}, slots {e['material_slots']}")
    extra = {"decisions": DECISIONS, "integration": INTEGRATION, "take": take_table(),
             "supersedes": "Art/Export/Batch08_ToolsGear/SM_Gear_Bag_* (kept until this batch is approved)",
             "reproduce": "Builds/bag-cache is the cloth cache (not in git); --resim reruns the three cloth runs "
                          "from sim.py's settings (deterministic, no random numbers); the wear noise is seeded "
                          f"({WEAR_SEED})"}
    views = {}
    if not no_render:
        import review_bag as RB
        views = RB.render_all(scene, bags, materials, metrics, out, log, only_views)
    mpath = os.path.join(out, "metrics.json")
    if only_views and os.path.isfile(mpath):
        old = json.load(open(mpath, encoding="utf-8")).get("views", {})
        old.update(views)
        views = old
    from drylib import review as RV
    RV.write_metrics(mpath, BATCH, round_no, metrics, views, extra)
    for o in scene.objects:
        o.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"), compress=True)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()



# ---------------------------------------------------------------- the game shell: the pattern re-meshed coarser,
# each vertex placed where its pattern point lies on the simulated shell (clean UVs on the panels' grain)

def _pattern_lookup(pat, co):
    import bisect
    ns = len(pat.ss)
    ss = list(pat.ss) + [PT.P]
    dup = dict(zip(pat.mouth_a, pat.mouth_b))
    ys = pat.ys
    ends = {}
    for side, tris in pat.ends.items():
        ends[side] = [(t, [Vector((pat.verts[v].x, pat.verts[v].z, 0)) for v in t]) for t in tris]
    from mathutils import geometry

    def col(j, i, mouth_b):
        if i < ns:
            return pat.grid[j][i]
        v = pat.grid[j][0]
        return dup.get(v, v) if mouth_b else v

    def at(kind, a, b):
        if kind == "tube":
            s = min(max(a, 0.0), PT.P)
            i = min(max(bisect.bisect_right(ss, s) - 1, 0), len(ss) - 2)
            j = min(max(bisect.bisect_right(ys, b) - 1, 0), len(ys) - 2)
            fs = (s - ss[i]) / max(ss[i + 1] - ss[i], 1e-9)
            fy = (b - ys[j]) / max(ys[j + 1] - ys[j], 1e-9)
            mb = a > PT.P / 2
            v00, v10 = Vector(co[col(j, i, mb)]), Vector(co[col(j, i + 1, mb)])
            v01, v11 = Vector(co[col(j + 1, i, mb)]), Vector(co[col(j + 1, i + 1, mb)])
            return (v00 * (1 - fs) + v10 * fs) * (1 - fy) + (v01 * (1 - fs) + v11 * fs) * fy
        q = Vector((a, b, 0))
        best, bd = None, 1e9
        for t, (p0, p1, p2) in ends[kind]:
            w = geometry.barycentric_transform(q, p0, p1, p2, Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
            d = -min(w.x, w.y, w.z)
            if d < bd:
                best, bd = (t, w), d
                if d <= 0:
                    break
        t, w = best
        w = Vector((max(w.x, 0), max(w.y, 0), max(w.z, 0)))
        w /= max(w.x + w.y + w.z, 1e-9)
        return Vector(co[t[0]]) * w.x + Vector(co[t[1]]) * w.y + Vector(co[t[2]]) * w.z

    return at


def game_shell(state, pat, co, target, coll, materials, name, log):
    area = PT.P * PT.L + 2 * PT.W * PT.H
    step = math.sqrt(2.0 * area / max(target, 500)) * 0.97
    for _ in range(6):
        pc = PT.Pattern(split_zip=(state == "open"), step=step)
        tris = sum(len(f) - 2 for f in pc.faces)
        if tris <= target:
            break
        step *= math.sqrt(tris / target) * 1.01
    at = _pattern_lookup(pat, co)
    cc = [at(*pc.pat[v]) for v in range(pc.n)]
    ob = BP.shell_object(pc, cc, coll, materials, name)
    log(f"  game shell {name}: pattern re-meshed at {step * 1000:.1f} mm, {tris} triangles (target {target})")
    return ob, pc, step


if __name__ == "__main__":
    main()
