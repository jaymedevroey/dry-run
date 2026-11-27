"""Batch W1 round 3 (AI base): SM_Weapon_Pistol_A made game-ready from an AI-generated base mesh.

The test (owner's choice, 27-11-2026): an AI-generated mesh of the compact 9 mm pistol (Builds/higgsfield/
pistol_tripo.glb, not in git: one fused mesh, 1.9 M triangles in 293 loose pieces, 4K colour, normal and ORM maps)
made into the game model in Blender by script, to compare with the scripted round 2 pistol in build.py. The method,
its cost and where it broke are in AI_METHOD.md next to this file.

Stages (each one reads the previous stage's .blend under Builds/tmp_r3/, so a stage can be rerun alone):

    blender.exe -b --factory-startup --python Art/Blender/BatchW1_Firearms/ai_pistol.py -- prep
        GLB -> weapon frame of build.py (origin on the bore axis at the breech face, +Y to the muzzle, +Z up, +X the
        shooter's right; mm figures below), fitted to the round 2 reference (185 mm long, 128 mm high), ortho views
        with a 10 mm grid for measuring (Builds/tmp_r3/prep/).
    ... -- low        high poly -> watertight voxel solid -> parts by region -> cutters -> decimated game meshes, UVs
    ... -- bake       base colour, normal, metallic/smoothness and AO from the high poly into one atlas; wear and
                      marking pass on the baked maps
    ... -- assemble   AI parts + scripted internals from build.py, empties, LODs, FBX, metrics.json, review views

Frame and part names are those of build.build_pistol(); every scripted part reused here is built by that function.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))
SOURCE_GLB = os.path.join(REPO, "Builds", "higgsfield", "pistol_tripo.glb")
TMP = os.path.join(REPO, "Builds", "tmp_r3")
PREP_BLEND = os.path.join(TMP, "ai_prep.blend")
LOW_BLEND = os.path.join(TMP, "ai_low.blend")
BAKE_BLEND = os.path.join(TMP, "ai_bake.blend")

# ------------------------------------------------------------------ fit (all mm)
LENGTH_MM = 185.0          # round 2 reference: overall length (Glock 19 class figure, build.py)
HEIGHT_MM = 128.0          # round 2 reference: rear sight top to magazine floor
MUZZLE_Y = 103.0           # front of the muzzle in the weapon frame (round 2 slide front); breech face at 0
LEVEL_START_DEG = -6.0     # first guess of the GLB's pitch; the slide top line fixes the rest
SQUASH_Z0 = -24.0          # below this height (slide bottom, measured on the AI mesh) the frame is scaled in z


def log_to(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fh = open(path, "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()
    return log


def mesh_co(me):
    co = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def set_co(me, co):
    me.vertices.foreach_set("co", co.ravel().astype(np.float32))
    me.update()


def rot_yz(co, deg):
    a = math.radians(deg)
    y, z = co[:, 1].copy(), co[:, 2].copy()
    co[:, 1] = y * math.cos(a) - z * math.sin(a)
    co[:, 2] = y * math.sin(a) + z * math.cos(a)
    return co


def slide_slope(co):
    """Slope (dz/dy) of the slide's top line between the sights, from the 99.5th percentile of z per 5 mm slice."""
    ys, zs = [], []
    for y in np.arange(-45.0, 66.0, 5.0):
        sel = (co[:, 1] >= y) & (co[:, 1] < y + 5.0) & (np.abs(co[:, 0]) < 6.0)
        if sel.sum() > 50:
            ys.append(y + 2.5)
            zs.append(np.percentile(co[sel, 2], 99.5))
    a, b = np.polyfit(ys, zs, 1)
    return a, list(zip(ys, zs))


def import_source(log=print):
    """GLB -> one mesh 'HighPoly' in the weapon frame, fitted (see module docstring). Returns (obj, fit report)."""
    bpy.ops.import_scene.gltf(filepath=SOURCE_GLB)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.context.view_layer.update()
    for o in meshes:
        o.data.transform(o.matrix_world)
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
    for o in [o for o in bpy.context.scene.objects if o.type != "MESH"]:
        bpy.data.objects.remove(o, do_unlink=True)
    H = meshes[0]
    H.name = "HighPoly"
    me = H.data
    co = mesh_co(me)
    n = len(co)
    co[:, 0], co[:, 1] = -co[:, 0], -co[:, 1]          # GLB faces -Y: turn it so the muzzle is +Y
    co -= (co.min(0) + co.max(0)) / 2
    co = rot_yz(co, LEVEL_START_DEG)
    s0 = LENGTH_MM / 1000.0 / (co[:, 1].max() - co[:, 1].min())
    co *= s0 * 1000.0                                     # mm from here on
    level = LEVEL_START_DEG
    for _ in range(3):
        a, _pts = slide_slope(co)
        d = -math.degrees(math.atan(a))
        co = rot_yz(co, d)
        level += d
    a, pts = slide_slope(co)
    s1 = LENGTH_MM / (co[:, 1].max() - co[:, 1].min())
    co *= s1
    ymax = co[:, 1].max()
    ring = co[co[:, 1] > ymax - 1.5]
    bore = ((ring[:, 0].min() + ring[:, 0].max()) / 2, (ring[:, 2].min() + ring[:, 2].max()) / 2)
    co[:, 0] -= bore[0]
    co[:, 2] -= bore[1]
    co[:, 1] += MUZZLE_Y - ymax
    top, bot = co[:, 2].max(), co[:, 2].min()
    h_before = top - bot
    k = (HEIGHT_MM - (top - SQUASH_Z0)) / (SQUASH_Z0 - bot)
    low = co[:, 2] < SQUASH_Z0
    co[low, 2] = SQUASH_Z0 + (co[low, 2] - SQUASH_Z0) * k
    fit = {"source_vertices": n, "level_deg": round(level, 3), "residual_slope_deg": round(math.degrees(math.atan(a)), 4),
           "uniform_scale_to_length": round(s0 * s1 * 1000.0, 6), "bore_offset_mm": [round(v, 2) for v in bore],
           "height_before_squash_mm": round(h_before, 2), "squash_below_z_mm": SQUASH_Z0, "squash_factor_z": round(k, 4),
           "extent_mm": [round(float(v), 2) for v in (co.max(0) - co.min(0))],
           "bounds_mm": [[round(float(v), 2) for v in co.min(0)], [round(float(v), 2) for v in co.max(0)]]}
    set_co(me, co / 1000.0)
    log("fit " + json.dumps(fit))
    return H, fit


# ------------------------------------------------------------------ ortho measuring views

def ortho_views(objs, out, mode, views=("right", "left", "top", "bottom", "front", "back"), centre=(0, 0, 0),
                clay=None, mmpp=0.1, size=(2400, 1800)):
    """Orthographic views at `mmpp` mm per pixel round `centre` (m); views_<mode>.json maps pixels to the frame."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
        scene.cycles.device = "GPU"
    except Exception:
        pass
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "Standard"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("W")
    w = scene.world
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    scene.view_layers[0].material_override = clay
    cam = bpy.data.objects.get("OrthoCam") or bpy.data.objects.new("OrthoCam", bpy.data.cameras.new("OrthoCam"))
    if cam.name not in scene.collection.objects:
        scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.clip_start = 0.001
    sun = bpy.data.objects.get("OrthoSun") or bpy.data.objects.new("OrthoSun", bpy.data.lights.new("OrthoSun", "SUN"))
    if sun.name not in scene.collection.objects:
        scene.collection.objects.link(sun)
    sun.data.energy = 3.0
    c = Vector(centre)
    dirs = {"right": (Vector((1, 0, 0)), Vector((0, 0, 1))), "left": (Vector((-1, 0, 0)), Vector((0, 0, 1))),
            "top": (Vector((0, 0, 1)), Vector((0, 1, 0))), "bottom": (Vector((0, 0, -1)), Vector((0, 1, 0))),
            "front": (Vector((0, 1, 0)), Vector((0, 0, 1))), "back": (Vector((0, -1, 0)), Vector((0, 0, 1)))}
    info = {}
    os.makedirs(out, exist_ok=True)
    for name in views:
        d, up = dirs[name]
        W, Hh = size if name not in ("front", "back") else (size[1] // 2, size[1])
        scene.render.resolution_x, scene.render.resolution_y = W, Hh
        scene.render.resolution_percentage = 100
        cam.data.ortho_scale = max(W, Hh) * mmpp / 1000.0
        z = d.normalized()
        x = up.cross(z).normalized()
        y = z.cross(x)
        loc = c + d * 1.0
        cam.matrix_world = Matrix(((x.x, y.x, z.x, loc.x), (x.y, y.y, z.y, loc.y), (x.z, y.z, z.z, loc.z),
                                   (0, 0, 0, 1)))
        sun.rotation_euler = (d + up * 0.8 + x * 0.4).to_track_quat("Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out, f"{name}_{mode}.png")
        bpy.ops.render.render(write_still=True)
        info[name] = {"centre_mm": [round(v * 1000, 2) for v in c], "right_axis": list(x), "up_axis": list(y),
                      "mm_per_px": mmpp, "size": [W, Hh]}
    json.dump(info, open(os.path.join(out, f"views_{mode}.json"), "w"), indent=1)
    scene.view_layers[0].material_override = None


def clay_material():
    m = bpy.data.materials.get("Clay") or bpy.data.materials.new("Clay")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1)
    b.inputs["Roughness"].default_value = 0.6
    return m


# ------------------------------------------------------------------ stages

def stage_prep(args):
    out = os.path.join(TMP, "prep")
    log = log_to(os.path.join(TMP, "prep.log"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    H, fit = import_source(log)
    os.makedirs(out, exist_ok=True)
    json.dump(fit, open(os.path.join(TMP, "fit.json"), "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=PREP_BLEND, compress=False)
    log("saved " + PREP_BLEND)
    if "--views" in args:
        mn = np.array(fit["bounds_mm"][0])
        mx = np.array(fit["bounds_mm"][1])
        c = tuple(((mn + mx) / 2000.0).tolist())
        ortho_views([H], out, "tex", centre=c)
        ortho_views([H], out, "clay", centre=c, clay=clay_material())
        log("views written to " + out)


def stage_pieces(args):
    """Survey of the GLB's loose pieces: bounds and size of each, and a view with one random colour per piece."""
    out = os.path.join(TMP, "pieces")
    log = log_to(os.path.join(TMP, "pieces.log"))
    bpy.ops.wm.open_mainfile(filepath=PREP_BLEND)
    H = bpy.data.objects["HighPoly"]
    for o in bpy.context.scene.objects:
        o.select_set(o == H)
    bpy.context.view_layer.objects.active = H
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    rows = []
    import random
    random.seed(3)
    for i, o in enumerate(objs):
        co = mesh_co(o.data) * 1000.0
        mn, mx = co.min(0), co.max(0)
        rows.append({"name": o.name, "verts": len(co), "faces": len(o.data.polygons),
                     "min": [round(float(v), 1) for v in mn], "max": [round(float(v), 1) for v in mx],
                     "diag": round(float(np.linalg.norm(mx - mn)), 1)})
        m = bpy.data.materials.new(f"P{i}")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (random.random(), random.random(),
                                                                                    random.random(), 1)
        o.data.materials.clear()
        o.data.materials.append(m)
        o["piece"] = i
    rows.sort(key=lambda r: -r["diag"])
    json.dump(rows, open(os.path.join(TMP, "pieces.json"), "w"), indent=0)
    log(f"{len(rows)} pieces")
    ortho_views(objs, out, "ids", views=("right", "left", "top", "bottom", "front", "back"), centre=(0.0, 0.0105, -0.049))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "ai_pieces.blend"))
    log("done")


def stage_diag(args):
    """Is the GLB's surface closed once its UV-seam splits are welded? Open and non-manifold edges per weld distance."""
    import bmesh
    log = log_to(os.path.join(TMP, "diag.log"))
    bpy.ops.wm.open_mainfile(filepath=PREP_BLEND)
    H = bpy.data.objects["HighPoly"]
    for dist in (1e-7, 2e-5, 1e-4):
        bm = bmesh.new()
        bm.from_mesh(H.data)
        nv = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
        bm.edges.ensure_lookup_table()
        op = sum(1 for e in bm.edges if len(e.link_faces) < 2)
        nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        # components
        seen = set()
        comps = 0
        for v in bm.verts:
            if v.index in seen:
                continue
            comps += 1
            stack = [v]
            seen.add(v.index)
            while stack:
                a = stack.pop()
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b.index not in seen:
                        seen.add(b.index)
                        stack.append(b)
        log(f"weld {dist * 1000:.4f} mm: verts {nv} -> {len(bm.verts)}, open edges {op}, non-manifold {nm}, "
            f"components {comps}")
        bm.free()


STAGES = {"prep": stage_prep, "pieces": stage_pieces, "diag": stage_diag}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if argv and argv[0] in STAGES:
        STAGES[argv[0]](argv[1:])
