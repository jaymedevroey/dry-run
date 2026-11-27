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
SQUASH_Z0 = -24.0          # below this height (under the dust cover, measured on the AI mesh) the frame is scaled in z
MIRROR_X = True            # the generator put the ejection port on the left: mirrored so it ejects right (AI_METHOD.md)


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
    if MIRROR_X:
        co[:, 0] = -co[:, 0]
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
    if MIRROR_X:
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.update()
    fit["mirrored_x"] = MIRROR_X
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


# ------------------------------------------------------------------ stage low: parts, cutters, game meshes

Z_SB = -13.2               # slide / frame split plane (slide bottom on the AI mesh)
Y_SF = 95.6                # slide front face; ahead of it the muzzle ring (goes to the barrel)
GRIP_RAKE = 8.0            # magazine well axis from the vertical (AI grip, after the fit)
WELL_BASE = (-56.0, -103.6)  # (y, z) of the well mouth centre: floor plate top on the grip axis
Z_FLOOR = -103.6           # floor plate / grip split

# regions: (name, yz polygon in mm, x range in mm). The frame is what none of them takes.
REGIONS = {
    "Slide": ([(-68.6, Z_SB), (Y_SF, Z_SB), (Y_SF, 30.0), (-57.6, 30.0), (-60.6, 10.0)], (-30.0, 30.0)),
    "Hammer": ([(-76.0, Z_SB), (-61.8, Z_SB), (-61.8, 11.0), (-76.0, 11.0)], (-4.6, 4.6)),
    "Ring": ([(Y_SF, -11.0), (130.0, -11.0), (130.0, 11.0), (Y_SF, 11.0)], (-12.0, 12.0)),
    "Trigger": ([(-9.0, -30.5), (3.0, -30.5), (3.0, -35.0), (5.0, -45.0), (10.5, -52.0), (10.5, -54.8), (3.0, -54.8),
                 (-2.8, -46.0), (-7.5, -36.5), (-9.0, -33.0)], (-4.2, 4.2)),
    "FloorPlate": ([(-100.0, -140.0), (-15.0, -140.0), (-15.0, Z_FLOOR), (-100.0, Z_FLOOR)], (-30.0, 30.0)),
}
# triangle targets of the decimated AI parts before their cutters (budget split in AI_METHOD.md)
VOXEL_MM = 0.15            # remesh voxel of each extracted part (the high poly keeps the fine detail for the bake)
TARGET_TRIS = {"Slide": 1750, "Frame": 2350, "Hammer": 150, "Ring": 380, "Trigger": 160, "FloorPlate": 170}


def dummy_materials():
    m = bpy.data.materials.get("Region") or bpy.data.materials.new("Region")
    return {"X": m}


def region_solid(name, pts, xr, coll):
    from drylib import rig
    s = rig.Solid("R_" + name).mm()
    s.prism(pts, xr[0], xr[1], "X", plane="yz")
    return rig._to_object(s, coll, dummy_materials(), "R_" + name)


def solid_object(name, fn, coll):
    """A cutter or helper solid built by fn(rig.Solid in mm)."""
    from drylib import rig
    s = rig.Solid(name).mm()
    fn(s)
    return rig._to_object(s, coll, dummy_materials(), name)


def apply_boolean(obj, other, op, solvers=("MANIFOLD", "EXACT"), log=print):
    """obj = obj (op) other, evaluated and applied; tries the solvers in order until the result has faces."""
    n0 = len(obj.data.polygons)
    for solver in solvers:
        mod = obj.modifiers.new("B", "BOOLEAN")
        mod.operation = op
        mod.operand_type = "OBJECT"
        mod.object = other
        try:
            mod.solver = solver
        except TypeError:
            obj.modifiers.remove(mod)
            continue
        if solver == "EXACT":
            mod.use_self = False
            mod.use_hole_tolerant = True
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        new = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        obj.modifiers.remove(mod)
        ok = len(new.polygons) > 0 and (len(new.polygons) != n0 or (op == "DIFFERENCE" and solver == "MANIFOLD"))
        if ok and op == "INTERSECT":
            co = np.empty(len(new.vertices) * 3)
            new.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            oc = np.array([other.matrix_world @ v.co for v in other.data.vertices])
            ok = bool(np.all(co.min(0) >= oc.min(0) - 1e-4) and np.all(co.max(0) <= oc.max(0) + 1e-4))
        if ok:
            old = obj.data
            mats = list(old.materials)
            obj.data = new
            if not new.materials:
                for m in mats:
                    new.materials.append(m)
            bpy.data.meshes.remove(old)
            return solver
        bpy.data.meshes.remove(new)
        log(f"  boolean {op} {obj.name} x {other.name}: {solver} gave no valid result")
    raise RuntimeError(f"boolean {op} failed on {obj.name}")


def copy_obj(src, name, coll):
    o = src.copy()
    o.data = src.data.copy()
    o.name = name
    o.data.name = name
    coll.objects.link(o)
    return o


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def remesh(obj, voxel_mm):
    """Voxel remesh: a watertight surface whatever the boolean left (slivers, holes, doubled faces)."""
    mod = obj.modifiers.new("R", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel_mm / 1000.0
    mod.adaptivity = 0.0
    mod.use_smooth_shade = False
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return tri_count(obj)


def decimate_to(obj, target):
    n = tri_count(obj)
    if n <= target:
        return n
    mod = obj.modifiers.new("D", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = target / n
    mod.use_collapse_triangulate = True
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return tri_count(obj)


def mesh_faults(obj):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    r = {"triangles": sum(len(f.verts) - 2 for f in bm.faces),
         "degenerate_faces": sum(1 for f in bm.faces if f.calc_area() < 1e-10),
         "open_edges": sum(1 for e in bm.edges if len(e.link_faces) < 2),
         "nonmanifold_edges": sum(1 for e in bm.edges if len(e.link_faces) > 2)}
    seen, comps = set(), 0
    for v in bm.verts:
        if v.index in seen:
            continue
        comps += 1
        st = [v]
        seen.add(v.index)
        while st:
            a = st.pop()
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index)
                    st.append(b)
    r["components"] = comps
    bm.free()
    return r


def clean_mesh(obj, weld=1e-6, fill=False):
    """Weld, drop degenerate faces and loose bits, close small holes (fill), triangulate."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=weld)
    bad = [f for f in bm.faces if f.calc_area() < 1e-12]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context="FACES_ONLY")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    if fill:
        wire = [e for e in bm.edges if not e.link_faces]
        if wire:
            bmesh.ops.delete(bm, geom=wire, context="EDGES")
        edges = [e for e in bm.edges if len(e.link_faces) == 1]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()


def repair(obj, passes=4):
    """After decimation: collapse slivers under 0.01 mm, cut away faces on non-manifold edges, fill the holes that
    leaves, until the part is closed (or the passes run out; what is left is reported)."""
    import bmesh
    for _ in range(passes):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
        slivers = [f for f in bm.faces if f.calc_area() < 1e-10]
        if slivers:
            short = list({min(f.edges, key=lambda e: e.calc_length()) for f in slivers})
            bmesh.ops.collapse(bm, edges=short, uvs=True)
        bad = {f for f in bm.faces if f.calc_area() < 1e-10}
        for e in bm.edges:
            if len(e.link_faces) > 2:
                bad |= set(sorted(e.link_faces, key=lambda f: f.calc_area())[:len(e.link_faces) - 2])
        if bad:
            bmesh.ops.delete(bm, geom=list(bad), context="FACES_ONLY")
        wire = [e for e in bm.edges if not e.link_faces]
        if wire:
            bmesh.ops.delete(bm, geom=wire, context="EDGES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        edges = [e for e in bm.edges if len(e.link_faces) == 1]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        done = (not any(len(e.link_faces) != 2 for e in bm.edges)) and not any(f.calc_area() < 1e-10 for f in bm.faces)
        bm.normal_update()
        bm.to_mesh(obj.data)
        bm.free()
        if done:
            break


def drop_small_components(obj, min_diag_mm=2.5, log=print):
    """Remove disconnected bits whose bounding diagonal is under min_diag_mm (shards left by a cut)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    seen = set()
    kill = []
    for v in bm.verts:
        if v.index in seen:
            continue
        comp = [v]
        seen.add(v.index)
        i = 0
        while i < len(comp):
            for e in comp[i].link_edges:
                b = e.other_vert(comp[i])
                if b.index not in seen:
                    seen.add(b.index)
                    comp.append(b)
            i += 1
        co = np.array([q.co[:] for q in comp])
        if np.linalg.norm(co.max(0) - co.min(0)) * 1000.0 < min_diag_mm:
            kill += comp
    if kill:
        bmesh.ops.delete(bm, geom=kill, context="VERTS")
        bm.to_mesh(obj.data)
    bm.free()
    if kill:
        log(f"  {obj.name}: dropped {len(kill)} vertices in small loose bits")
    return len(kill)


def snap_plane(obj, axis, value_mm, tol_mm=0.5):
    """Put vertices within tol of a split plane exactly on it, so two parts cut by that plane and decimated apart
    still meet without a see-through slit."""
    co = mesh_co(obj.data) * 1000.0
    sel = np.abs(co[:, axis] - value_mm) < tol_mm
    co[sel, axis] = value_mm
    set_co(obj.data, co / 1000.0)
    return int(sel.sum())


def grip_axis(W, log):
    """Magazine well from the AI grip itself: centre line, rake and the largest box that keeps 4 mm walls, from the
    grip's mid-plane front and back lines and its width, in 5 mm slices from 8 mm above the floor plate to the
    guard."""
    co = mesh_co(W.data) * 1000.0
    mid = co[np.abs(co[:, 0]) < 2.0]
    zs, ys, depth = [], [], []
    for z in np.arange(Z_FLOOR + 8.0, -58.0, 5.0):
        s = mid[(mid[:, 2] >= z) & (mid[:, 2] < z + 5.0) & (mid[:, 1] < -20.0) & (mid[:, 1] > -100.0)]
        if len(s) < 20:
            continue
        back, front = s[:, 1].min(), s[:, 1].max()
        zs.append(z + 2.5)
        ys.append((back + front) / 2)
        depth.append(front - back)
    a, b = np.polyfit(zs, ys, 1)
    rake = math.degrees(math.atan(a))
    half_d = float(min(depth)) / 2 * math.cos(math.radians(rake)) - 4.0
    widths = []
    for z, yc in zip(zs, ys):
        s = co[(co[:, 2] >= z - 2.5) & (co[:, 2] < z + 2.5) & (np.abs(co[:, 1] - yc) < 3.0)]
        if len(s):
            widths.append(min(-s[:, 0].min(), s[:, 0].max()))
    half_w = float(min(widths)) - 3.5
    g = {"rake_deg": round(rake, 2), "base_y_mm": round(float(a * Z_FLOOR + b), 2), "base_z_mm": Z_FLOOR,
         "half_depth_mm": round(min(half_d, 15.8), 2), "half_width_mm": round(min(half_w, 10.8), 2),
         "slices": [[round(z, 1), round(y, 1), round(d, 1)] for z, y, d in zip(zs, ys, depth)],
         "min_half_width_mm": round(float(min(widths)), 2)}
    fp = co[co[:, 2] < Z_FLOOR]
    g["floor_plate"] = {"y0": round(float(fp[:, 1].min()), 2), "y1": round(float(fp[:, 1].max()), 2),
                        "z0": round(float(fp[:, 2].min()), 2), "hx": round(float(np.abs(fp[:, 0]).max()) - 0.3, 2)}
    log("grip axis " + json.dumps(g))
    json.dump(g, open(os.path.join(TMP, "grip.json"), "w"), indent=1)
    return g


def plane_mode(vals, step=0.05):
    """Most common value (histogram mode): a flat face dominates the vertex positions of its region."""
    h, e = np.histogram(vals, bins=np.arange(vals.min(), vals.max() + step, step))
    i = int(h.argmax())
    return float((e[i] + e[i + 1]) / 2)


def measure_planes(co):
    """The machined flats of the AI mesh (mm): slide flanks and top, frame flanks along the dust cover."""
    def sel(y0, y1, z0, z1, xs):
        m = (co[:, 1] > y0) & (co[:, 1] < y1) & (co[:, 2] > z0) & (co[:, 2] < z1)
        return co[m & (co[:, 0] > 6.0), 0] if xs > 0 else co[m & (co[:, 0] < -6.0), 0]
    p = {"slide_r": plane_mode(sel(30, 80, -8, 5, 1)), "slide_l": plane_mode(sel(30, 80, -8, 5, -1)),
         "frame_r": plane_mode(sel(45, 90, -27, -16, 1)), "frame_l": plane_mode(sel(45, 90, -27, -16, -1)),
         "frame_rear_r": plane_mode(sel(-40, -6, -29, -15, 1)), "frame_rear_l": plane_mode(sel(-40, -6, -29, -15, -1))}
    m = (co[:, 1] > 30) & (co[:, 1] < 78) & (np.abs(co[:, 0]) < 5.0) & (co[:, 2] > 5.0)
    p["slide_top"] = plane_mode(co[m, 2])
    return {k: round(v, 3) for k, v in p.items()}


def snap_flats(co, P, tol=0.6, serr_tol=1.4):
    """Dents out of the machined flats: vertices within tol of a measured flat go onto it (the serration band of
    the slide flanks takes a larger tolerance so the melted AI grooves fill flat; script cuts new ones). Returns the
    count moved per flat."""
    y, z = co[:, 1], co[:, 2]
    n = {}
    serr = (y > -54.0) & (y < -22.0)
    slide = (y > -62.0) & (y < Y_SF) & (z > Z_SB + 0.6) & (z < 8.8)
    for k in ("slide_r", "slide_l"):
        t = np.where(serr, serr_tol, tol)
        m = slide & (np.abs(co[:, 0] - P[k]) < t)
        co[m, 0] = P[k]
        n[k] = int(m.sum())
    m = (y > -40.0) & (y < 82.0) & (np.abs(co[:, 0]) < 7.5) & (np.abs(z - P["slide_top"]) < 0.5)
    co[m, 2] = P["slide_top"]
    n["slide_top"] = int(m.sum())
    frame = (y > -22.0) & (y < Y_SF + 1.0) & (z > -29.5) & (z < Z_SB - 0.6)
    for k in ("frame_r", "frame_l"):
        m = frame & (np.abs(co[:, 0] - P[k]) < tol)
        co[m, 0] = P[k]
        n[k] = int(m.sum())
    return n


def cleanup_cuts(P):
    """Melted AI small parts removed before the split (rebuilt by script in the assemble stage): sights, the
    slide's decocker levers, the frame's slide stop, takedown lever and pins, the lever hanging off the front
    strap."""
    T = P["slide_top"]
    return [
        ("sight_rear", lambda s: s.box((-11.5, -57.0, T + 0.25), (11.5, -38.5, 30.0), "X")),
        ("sight_front", lambda s: s.box((-6.0, 79.0, T + 0.25), (6.0, 94.5, 30.0), "X")),
        ("decocker_r", lambda s: s.box((P["slide_r"] + 0.3, -60.0, -9.0), (30.0, -37.0, 18.0), "X")),
        ("decocker_l", lambda s: s.box((-30.0, -60.0, -9.0), (P["slide_l"] - 0.3, -37.0, 18.0), "X")),
        ("levers_r", lambda s: s.box((P["frame_rear_r"] + 0.3, -44.0, -29.0), (30.0, -5.0, Z_SB - 0.1), "X")),
        ("levers_l", lambda s: s.box((-30.0, -44.0, -29.0), (P["frame_rear_l"] - 0.3, -5.0, Z_SB - 0.1), "X")),
        ("levers_fr", lambda s: s.box((P["frame_r"] + 0.3, -5.0, -29.0), (30.0, 33.0, Z_SB - 0.1), "X")),
        ("levers_fl", lambda s: s.box((-30.0, -5.0, -29.0), (P["frame_l"] - 0.3, 33.0, Z_SB - 0.1), "X")),
        ("front_strap", lambda s: s.prism([(-32.2, -59.5), (-15.0, -59.5), (-15.0, -104.0), (-35.6, -104.0)],
                                          -30.0, 30.0, "X", plane="yz")),
    ]


def serration_cuts(P):
    """Rear slide serrations as cut geometry: 9 grooves 1.4 mm wide, 0.7 mm deep, 3.1 mm pitch, both flanks."""
    out = []
    for i in range(9):
        y = -51.0 + i * 3.1
        out.append((f"serr_r{i}", lambda s, y=y: s.box((P["slide_r"] - 0.7, y, -10.0), (P["slide_r"] + 3.0, y + 1.4, 7.0),
                                                     "X")))
        out.append((f"serr_l{i}", lambda s, y=y: s.box((P["slide_l"] - 3.0, y, -10.0), (P["slide_l"] + 0.7, y + 1.4, 7.0),
                                                     "X")))
    return out


def load_grip():
    g = json.load(open(os.path.join(TMP, "grip.json")))
    return g


def weld_highpoly(H, log):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(H.data)
    n = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bm.to_mesh(H.data)
    bm.free()
    log(f"high poly welded at 0.0001 mm: {n} -> {len(H.data.vertices)} vertices")


def level_sights(H, log):
    """Raise the front post so its top is level with the rear sight's blade tops (round 1 review item 2)."""
    co = mesh_co(H.data) * 1000.0
    rear = co[(co[:, 1] > -52.0) & (co[:, 1] < -40.0) & (np.abs(co[:, 0]) < 7.0), 2].max()
    fsel = (co[:, 1] > 80.0) & (np.abs(co[:, 0]) < 4.0)
    front = co[fsel, 2].max()
    slide_top = np.percentile(co[(co[:, 1] > 60.0) & (co[:, 1] < 78.0) & (np.abs(co[:, 0]) < 4.0), 2], 99.5)
    d = rear - front
    base = slide_top + 0.3
    sel = (co[:, 1] > 78.0) & (co[:, 1] < 94.0) & (np.abs(co[:, 0]) < 6.0) & (co[:, 2] > base)
    w = np.clip((co[sel, 2] - base) / 1.0, 0.0, 1.0)
    co[sel, 2] += d * w
    set_co(H.data, co / 1000.0)
    r = {"rear_sight_top_mm": round(float(rear), 2), "front_post_top_before_mm": round(float(front), 2),
         "raised_mm": round(float(d), 2), "slide_top_front_mm": round(float(slide_top), 2)}
    log("sights " + json.dumps(r))
    return r


def stage_low(args):
    log = log_to(os.path.join(TMP, "low.log"))
    bpy.ops.wm.open_mainfile(filepath=PREP_BLEND)
    scene = bpy.context.scene
    H = bpy.data.objects["HighPoly"]
    weld_highpoly(H, log)
    report = {"highpoly": mesh_faults(H)}
    log("high poly " + json.dumps(report["highpoly"]))
    report["sights"] = level_sights(H, log)
    work_coll = bpy.data.collections.new("Work")
    scene.collection.children.link(work_coll)
    low_coll = bpy.data.collections.new("Low")
    scene.collection.children.link(low_coll)
    W = copy_obj(H, "Work", work_coll)
    n = decimate_to(W, 300000)
    nr = remesh(W, VOXEL_MM)
    drop_small_components(W, log=log)
    report["work"] = mesh_faults(W)
    log(f"work mesh decimated to {n}, remeshed at {VOXEL_MM} mm to {nr}: " + json.dumps(report["work"]))
    G = grip_axis(W, log)
    report["grip"] = G
    # ---- hard-surface clean-up of the high-resolution solid: true flats, melted small parts removed
    co = mesh_co(W.data) * 1000.0
    P = measure_planes(co)
    report["planes_mm"] = P
    report["cleanup_vertices_snapped_highres"] = snap_flats(co, P)
    report["cleanup_vertices_total_highres"] = len(co)
    set_co(W.data, co / 1000.0)
    json.dump(P, open(os.path.join(TMP, "planes.json"), "w"), indent=1)
    log(f"flats {P}, snapped {report['cleanup_vertices_snapped_highres']} of {len(co)} vertices")
    for name, fn in cleanup_cuts(P):
        c = solid_object("Clean_" + name, fn, work_coll)
        n0 = tri_count(W)
        s = apply_boolean(W, c, "DIFFERENCE", log=log)
        log(f"  clean-up cut {name} ({s}): {n0} -> {tri_count(W)} tris")
    drop_small_components(W, log=log)
    serr = solid_object("Serrations", lambda s: [fn(s) for _, fn in serration_cuts(P)], work_coll)
    bake_coll = bpy.data.collections.new("Bake")
    scene.collection.children.link(bake_coll)
    BS = copy_obj(W, "BakeSource", bake_coll)
    apply_boolean(BS, serr, "DIFFERENCE", log=log)
    BS.data.materials.clear()
    report["bake_source"] = {"triangles": tri_count(BS)}
    regions = {k: region_solid(k, p, xr, work_coll) for k, (p, xr) in REGIONS.items()}
    parts = {}
    for k in ("Slide", "Hammer", "Ring", "Trigger", "FloorPlate"):
        o = copy_obj(W, "AI_" + k, low_coll)
        s = apply_boolean(o, regions[k], "INTERSECT", log=log)
        if k == "Slide":
            apply_boolean(o, regions["Hammer"], "DIFFERENCE", log=log)
        parts[k] = o
        log(f"{k}: intersect ({s}) -> {tri_count(o)} tris")
    F = copy_obj(W, "AI_Frame", low_coll)
    for k in ("Slide", "Hammer", "Ring", "Trigger", "FloorPlate"):
        s = apply_boolean(F, regions[k], "DIFFERENCE", log=log)
    parts["Frame"] = F
    log(f"Frame: {tri_count(F)} tris")
    # cutters (mm, weapon frame)
    rk = math.radians(G["rake_deg"])
    hw, hd = G["half_width_mm"], G["half_depth_mm"]

    slide_cuts = [
        lambda s: s.box((-8.6, 0.0, Z_SB - 1.0), (8.6, Y_SF - 6.0, 7.3), "X"),          # barrel and spring channel
        lambda s: s.box((-10.8, -66.0, Z_SB - 1.0), (10.8, 0.5, -8.5), "X"),            # over the magazine and hammer
        lambda s: s.box((-4.8, -80.0, Z_SB - 1.0), (4.8, -60.0, -4.0), "X"),            # hammer slot
        lambda s: s.box((-10.0, 0.5, -2.0), (12.6, 24.5, 20.0), "X"),                   # ejection port opened
        lambda s: s.rod((0, Y_SF - 10.0, 0), (0, Y_SF + 2.0, 0), 6.3, "X", segs=20),    # muzzle bore of the slide
        lambda s: s.rod((0, Y_SF - 10.0, -9.6), (0, Y_SF + 2.0, -9.6), 2.6, "X", segs=12),  # guide rod hole
        lambda s: s.box((-8.9, -41.0, 8.4), (8.9, -3.4, 20.0), "X"),                    # optics pocket
    ]

    def frame_cut(s):
        s.push(Matrix.Translation(Vector((0, G["base_y_mm"], G["base_z_mm"]))) @ Matrix.Rotation(-rk, 4, "X"))
        s.box((-hw, -hd, -8.0), (hw, hd, 100.0), "X")                                 # magazine well
        s.pop()

    cut_slide = [solid_object(f"Cut_Slide{i}", fn, work_coll) for i, fn in enumerate(slide_cuts)]
    cut_frame = [solid_object("Cut_Frame", frame_cut, work_coll)]
    report["parts"] = {}
    for k, o in parts.items():
        before = tri_count(o)
        drop_small_components(o, log=log)
        for c in {"Slide": cut_slide, "Frame": cut_frame}.get(k, []):
            s = apply_boolean(o, c, "DIFFERENCE", log=log)
            log(f"  {k} - {c.name} ({s}): {tri_count(o)} tris")
        drop_small_components(o, log=log)
        cut = mesh_faults(o)
        decimate_to(o, TARGET_TRIS[k])
        snapped = {}
        if k in ("Slide", "Frame", "Hammer"):
            snapped["z_slide"] = snap_plane(o, 2, Z_SB)
        if k in ("Frame", "FloorPlate"):
            snapped["z_floor"] = snap_plane(o, 2, Z_FLOOR)
        if k in ("Slide", "Ring", "Frame"):
            snapped["y_front"] = snap_plane(o, 1, Y_SF)
        lco = mesh_co(o.data) * 1000.0
        snapped["flats"] = snap_flats(lco, P, tol=0.8)
        set_co(o.data, lco / 1000.0)
        log(f"  {k}: vertices snapped to split planes and flats {snapped}")
        dc = mesh_faults(o)
        clean_mesh(o, fill=True)
        drop_small_components(o, log=log)
        repair(o)
        f = mesh_faults(o)
        f["triangles_after_region_cut"] = before
        f["faults_after_region_cut"] = cut
        f["faults_after_decimation"] = dc
        report["parts"][k] = f
        log(f"{k}: " + json.dumps(f))
    report["low_vertices_total"] = {k: len(o.data.vertices) for k, o in parts.items()}
    for o in list(work_coll.objects):
        if o.name != "Work":
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(W, do_unlink=True)
    json.dump(report, open(os.path.join(TMP, "low.json"), "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=LOW_BLEND, compress=False)
    log("saved " + LOW_BLEND)
    if "--views" in args:
        H.hide_render = True
        import random
        random.seed(5)
        for k, o in parts.items():
            m = bpy.data.materials.new("V_" + k)
            m.use_nodes = True
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
                random.uniform(0.2, 0.9), random.uniform(0.2, 0.9), random.uniform(0.2, 0.9), 1)
            o.data.materials.clear()
            o.data.materials.append(m)
        ortho_views(list(parts.values()), os.path.join(TMP, "low"), "parts", centre=(0.0, 0.0105, -0.049))
        log("views done")


# ------------------------------------------------------------------ stage bake: UVs, maps from the high poly

TEX_PX = 2048
TEX_DIR = os.path.join(REPO, "Art", "Export", "BatchW1_Firearms", "round3_ai", "Textures")
TEX_NAME = "T_Weapon_Pistol_A"
AI_PARTS = ("Slide", "Frame", "Hammer", "Trigger")   # muzzle ring and floor plate are rebuilt by script
METAL_PARTS = ("Slide", "Hammer", "Ring", "Trigger")     # blued steel; the frame and floor plate are coated
BARE_STEEL = (0.604, 0.616, 0.631)                          # #9A9DA1, Steel_Bare (round 1 review ruling)
SCUFF_COAT = (0.353, 0.369, 0.388)                          # #5A5E63, coating worn through to grey
MIN_NONMETAL_SRGB = 40.0 / 255.0                            # ART_BIBLE 3.2
CAGE_M, RAY_M = 0.002, 0.006                                # bake cage 2 mm: the 2-3 k decimation cuts chords up to ~1.5 mm inside
UV_ANGLE = 72.0                                             # smart-project angle: fewer, larger islands


def unwrap(parts, log):
    for o in bpy.context.scene.objects:
        o.select_set(o in parts)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(UV_ANGLE), island_margin=0.0015, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    try:
        bpy.ops.uv.pack_islands(shape_method="CONCAVE", rotate=True, margin_method="SCALED", margin=0.003)
    except TypeError:
        bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
    bpy.ops.object.mode_set(mode="OBJECT")


def texel_density(obj, px):
    me = obj.data
    uv = me.uv_layers.active.data
    a3 = 0.0
    a2 = 0.0
    for p in me.polygons:
        a3 += p.area
        pts = [uv[i].uv for i in p.loop_indices]
        s = 0.0
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            s += pts[i].x * pts[j].y - pts[j].x * pts[i].y
        a2 += abs(s) / 2
    return {"surface_mm2": round(a3 * 1e6, 1), "uv_fraction": round(a2, 4),
            "px_per_m": round(px * math.sqrt(a2 / a3), 0) if a3 > 0 else 0}


def new_image(name, colour, noncolor, alpha=False, float_buffer=False):
    im = bpy.data.images.get(name)
    if im:
        bpy.data.images.remove(im)
    im = bpy.data.images.new(name, TEX_PX, TEX_PX, alpha=alpha, float_buffer=float_buffer)
    im.generated_color = colour
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    return im


def source_of(nt, node, socket):
    s = node.inputs.get(socket)
    if s is None or not s.is_linked:
        return None
    return s.links[0].from_socket


def high_emission(H, mode):
    """Re-wire the high poly's material so its Emission carries one map: 'bc' (base colour), 'orm' (occlusion,
    roughness, metallic), 'edge' (convex-edge mask from a 0.6 mm bevel normal against the true normal)."""
    mat = H.data.materials[0]
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if "_orig_surface" not in mat:
        mat["_orig_surface"] = bsdf.name
    for n in [n for n in nt.nodes if n.name.startswith("BK_")]:
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.name = "BK_Emission"
    em.inputs["Strength"].default_value = 1.0
    if mode == "bc":
        src = source_of(nt, bsdf, "Base Color")
        if src is not None:
            nt.links.new(src, em.inputs["Color"])
        else:
            em.inputs["Color"].default_value = bsdf.inputs["Base Color"].default_value
    elif mode == "orm":
        cc = nt.nodes.new("ShaderNodeCombineColor")
        cc.name = "BK_Combine"
        occ = None
        for n in nt.nodes:
            for s in n.inputs:
                if s.name.lower().startswith("occlusion") and s.is_linked:
                    occ = s.links[0].from_socket
        if occ is not None:
            nt.links.new(occ, cc.inputs[0])
        else:
            cc.inputs[0].default_value = 1.0
        for i, name in ((1, "Roughness"), (2, "Metallic")):
            src = source_of(nt, bsdf, name)
            if src is not None:
                nt.links.new(src, cc.inputs[i])
            else:
                cc.inputs[i].default_value = bsdf.inputs[name].default_value
        nt.links.new(cc.outputs[0], em.inputs["Color"])
    elif mode == "pos":
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        geo.name = "BK_Geo"
        vm = nt.nodes.new("ShaderNodeVectorMath")
        vm.name = "BK_Scale"
        vm.operation = "MULTIPLY_ADD"
        vm.inputs[1].default_value = (1 / 0.3, 1 / 0.3, 1 / 0.3)
        vm.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(geo.outputs["Position"], vm.inputs[0])
        nt.links.new(vm.outputs[0], em.inputs["Color"])
    elif mode == "edge":
        bv = nt.nodes.new("ShaderNodeBevel")
        bv.name = "BK_Bevel"
        bv.samples = 16
        bv.inputs["Radius"].default_value = 0.0006
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        geo.name = "BK_Geo"
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.name = "BK_Dot"
        dot.operation = "DOT_PRODUCT"
        nt.links.new(bv.outputs["Normal"], dot.inputs[0])
        nt.links.new(geo.outputs["Normal"], dot.inputs[1])
        m1 = nt.nodes.new("ShaderNodeMath")
        m1.name = "BK_M1"
        m1.operation = "SUBTRACT"
        m1.inputs[0].default_value = 1.0
        nt.links.new(dot.outputs["Value"], m1.inputs[1])
        m2 = nt.nodes.new("ShaderNodeMath")
        m2.name = "BK_M2"
        m2.operation = "MULTIPLY"
        m2.use_clamp = True
        m2.inputs[1].default_value = 12.0
        nt.links.new(m1.outputs[0], m2.inputs[0])
        cc = nt.nodes.new("ShaderNodeCombineColor")
        cc.name = "BK_Combine"
        for i in range(3):
            nt.links.new(m2.outputs[0], cc.inputs[i])
        nt.links.new(cc.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])


def high_restore(H):
    mat = H.data.materials[0]
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for n in [n for n in nt.nodes if n.name.startswith("BK_")]:
        nt.nodes.remove(n)
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])


def bake_target_materials(parts):
    mats = {}
    for o in parts:
        m = bpy.data.materials.new("BakeTarget_" + o.name)
        m.use_nodes = True
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.name = "BakeImage"
        m.node_tree.nodes.active = node
        o.data.materials.clear()
        o.data.materials.append(m)
        mats[o.name] = node
    return mats


def bake_pass(H, parts, nodes, image, kind, log, samples):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    for n in nodes.values():
        n.image = image
    for i, o in enumerate(parts):
        for q in scene.objects:
            q.select_set(q == o or q == H)
        bpy.context.view_layer.objects.active = o
        t = time.time()
        if kind == "NORMAL":
            bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", use_selected_to_active=True,
                                cage_extrusion=CAGE_M, max_ray_distance=RAY_M, margin=6, margin_type="EXTEND",
                                use_clear=False)
        elif kind == "AO":
            bpy.ops.object.bake(type="AO", use_selected_to_active=True, cage_extrusion=CAGE_M,
                                max_ray_distance=RAY_M, margin=6, margin_type="EXTEND", use_clear=False)
        else:
            bpy.ops.object.bake(type="EMIT", use_selected_to_active=True, cage_extrusion=CAGE_M,
                                max_ray_distance=RAY_M, margin=6, margin_type="EXTEND", use_clear=False)
        log(f"  baked {image.name} on {o.name} in {time.time() - t:.1f} s")


def raster_ids(parts):
    """Part index per texel (-1 outside every island) from the UV triangles."""
    ids = np.full((TEX_PX, TEX_PX), -1, dtype=np.int16)
    for k, o in enumerate(parts):
        me = o.data
        uv = me.uv_layers.active.data
        for p in me.polygons:
            li = list(p.loop_indices)
            for t in range(1, len(li) - 1):
                tri = np.array([uv[li[0]].uv[:], uv[li[t]].uv[:], uv[li[t + 1]].uv[:]]) * TEX_PX
                x0, y0 = np.floor(tri.min(0)).astype(int)
                x1, y1 = np.ceil(tri.max(0)).astype(int)
                x0, y0 = max(x0, 0), max(y0, 0)
                x1, y1 = min(x1, TEX_PX - 1), min(y1, TEX_PX - 1)
                if x1 < x0 or y1 < y0:
                    continue
                xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                (ax, ay), (bx, by), (cx, cy) = tri
                d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
                if abs(d) < 1e-12:
                    continue
                l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d
                l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d
                inside = (l1 >= -0.02) & (l2 >= -0.02) & (l1 + l2 <= 1.02)
                sub = ids[y0:y1 + 1, x0:x1 + 1]
                sub[inside] = k
    return ids


def dilate_ids(ids, n):
    out = ids.copy()
    for _ in range(n):
        m = out < 0
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(out, dy, 0), dx, 1)
            take = m & (sh >= 0)
            out[take] = sh[take]
            m = out < 0
    return out


def value_noise(shape, cells, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((cells + 1, cells + 1))
    ys = np.linspace(0, cells, shape[0], endpoint=False)
    xs = np.linspace(0, cells, shape[1], endpoint=False)
    yi, xi = np.floor(ys).astype(int), np.floor(xs).astype(int)
    fy, fx = ys - yi, xs - xi
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[yi][:, xi]
    b = g[yi][:, xi + 1]
    c = g[yi + 1][:, xi]
    d = g[yi + 1][:, xi + 1]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def px_get(im, ch=4):
    a = np.empty(TEX_PX * TEX_PX * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(TEX_PX, TEX_PX, 4)


def px_set(im, a):
    im.pixels.foreach_set(np.ascontiguousarray(a, dtype=np.float32).ravel())
    im.update()


def luma(c):
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def stage_bake(args):
    log = log_to(os.path.join(TMP, "bake.log"))
    bpy.ops.wm.open_mainfile(filepath=LOW_BLEND)
    scene = bpy.context.scene
    H = bpy.data.objects["HighPoly"]
    parts = [bpy.data.objects["AI_" + k] for k in AI_PARTS]
    faults = {}
    for o in parts:
        repair(o)
        faults[o.name[3:]] = mesh_faults(o)
    log("game mesh faults " + json.dumps(faults))
    unwrap(parts, log)
    report = {"game_mesh_faults": faults, "texture_px": TEX_PX, "texel_density": {o.name[3:]: texel_density(o, TEX_PX) for o in parts}}
    log("texel density " + json.dumps(report["texel_density"]))
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
        scene.cycles.device = "GPU"
    except Exception:
        scene.cycles.device = "CPU"
    nodes = bake_target_materials(parts)
    BS = bpy.data.objects["BakeSource"]
    bsm = bpy.data.materials.new("BS_Plain")
    bsm.use_nodes = True
    BS.data.materials.clear()
    BS.data.materials.append(bsm)
    imgs = {"bc": new_image("bake_bc", (1.0, 0.0, 1.0, 1), False),
            "n": new_image("bake_n", (0.5, 0.5, 1.0, 1), True),
            "orm": new_image("bake_orm", (1.0, 0.5, 0.0, 1), True),
            "edge": new_image("bake_edge", (0.0, 0.0, 0.0, 1), True),
            "ao": new_image("bake_ao", (1.0, 1.0, 1.0, 1), True),
            "pos": new_image("bake_pos", (0.0, 0.0, 0.0, 1), True, float_buffer=True)}
    t0 = time.time()
    # shape maps from the cleaned solid (geometry normals only: the AI normal map carries the dents), colour and
    # metal/roughness from the AI high poly and its textures
    bake_pass(BS, parts, nodes, imgs["n"], "NORMAL", log, 16)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("BakeWorld")
    scene.world.light_settings.distance = 0.008       # 8 mm: contact shadow at weapon scale
    bake_pass(BS, parts, nodes, imgs["ao"], "AO", log, 64)
    high_emission(BS, "edge")
    bake_pass(BS, parts, nodes, imgs["edge"], "EMIT", log, 32)
    high_emission(BS, "pos")
    bake_pass(BS, parts, nodes, imgs["pos"], "EMIT", log, 1)
    high_restore(BS)
    for mode, samples in (("bc", 8), ("orm", 8)):
        high_emission(H, mode)
        bake_pass(H, parts, nodes, imgs[mode], "EMIT", log, samples)
    high_restore(H)
    report["bake_seconds"] = round(time.time() - t0, 1)
    # ---- wear, albedo floor, marks: post-process of the baked maps
    ids_raw = raster_ids(parts)
    ids = dilate_ids(ids_raw, 6)
    bc, orm, edge = px_get(imgs["bc"]), px_get(imgs["orm"]), px_get(imgs["edge"])
    miss = (bc[..., 0] > 0.97) & (bc[..., 1] < 0.03) & (bc[..., 2] > 0.97)
    report["bc_texels_without_ai_surface_pct"] = round(float((miss & (ids_raw >= 0)).sum() / max((ids_raw >= 0).sum(), 1) * 100), 2)
    bc[miss, :3] = (0.105, 0.11, 0.12)                       # faces the AI mesh never had (split planes, cuts)
    orm[miss, 1] = 0.55
    orm[miss, 2] = 0.6
    # colour left behind by AI parts the clean-up removed or rebuilt (melted serrations, levers): those areas take
    # the part's median colour, metal and roughness with a little noise, found by the baked position map
    pos = (px_get(imgs["pos"])[..., :3] - 0.5) * 300.0
    nz = value_noise((TEX_PX, TEX_PX), 160, 21)
    flat_zones = (("Slide", 10.5, (-55.0, -21.0), (-12.0, 9.5)), ("Slide", 11.0, (-60.0, -37.0), (-9.0, 16.0)),
                  ("Frame", 8.5, (-44.0, 33.0), (-29.0, Z_SB)))
    flattened = {}
    for k, o in enumerate(parts):
        pm = (ids_raw == k) & ~miss
        if not pm.any():
            continue
        med_c = np.median(bc[pm, :3], axis=0)
        med_r, med_m = float(np.median(orm[pm, 1])), float(np.median(orm[pm, 2]))
        zone = np.zeros_like(pm)
        for name, xmin, (y0, y1), (z0, z1) in flat_zones:
            if name == o.name[3:]:
                zone |= ((ids == k) & (np.abs(pos[..., 0]) > xmin) & (pos[..., 1] > y0) & (pos[..., 1] < y1)
                         & (pos[..., 2] > z0) & (pos[..., 2] < z1))
        if zone.any():
            bc[zone, :3] = med_c[None, :] * (0.92 + 0.16 * nz[zone])[:, None]
            orm[zone, 1] = med_r
            orm[zone, 2] = med_m
            flattened[o.name[3:]] = int(zone.sum())
    report["bc_texels_flattened_after_rebuild"] = flattened
    # handling wear at the back of the slide and on the hammer: the face the shooter looks at gets a lighter, rubbed
    # steel (#6E7279) so it separates from the hammer and the grip in the aimed view
    rear = np.isin(ids, [k for k, o in enumerate(parts) if o.name[3:] in ("Slide", "Hammer")]) & (pos[..., 1] < -58.0)
    rub = (0.45 + 0.25 * nz)[rear]
    bc[rear, :3] = bc[rear, :3] * (1 - rub[:, None]) + np.array((0.43, 0.45, 0.48)) * rub[:, None]
    orm[rear, 1] = np.minimum(orm[rear, 1], 0.36)
    report["bc_texels_rubbed_slide_rear"] = int(rear.sum())
    rough, metal = orm[..., 1], orm[..., 2]
    ao = px_get(imgs["ao"])[..., 0]
    report["ao_source"] = ("baked from the high poly (Cycles AO, 8 mm distance): the GLB's ORM red channel is not wired "
                           "to anything by the glTF importer" if orm[..., 0].min() > 0.99 else "baked from the high poly")
    stats = {}
    for k, o in enumerate(parts):
        m = ids == k
        if m.any():
            stats[o.name[3:]] = {"albedo_luma_srgb_median": round(float(np.median(luma(bc[m]))) * 255, 1),
                                 "metallic_mean": round(float(metal[m].mean()), 3),
                                 "smoothness_mean": round(float(1 - rough[m].mean()), 3)}
    report["ai_maps_as_baked"] = stats
    n1 = value_noise((TEX_PX, TEX_PX), 96, 11)
    n2 = value_noise((TEX_PX, TEX_PX), 400, 12)
    breakup = np.clip((0.6 * n1 + 0.4 * n2 - 0.30) * 3.0, 0.0, 1.0)
    e = np.clip((edge[..., 0] - 0.06) * 3.0, 0.0, 1.0)
    wear = e * breakup * np.clip((ao - 0.55) * 3.0, 0.0, 1.0)
    metal_ids = [k for k, o in enumerate(parts) if o.name[3:] in METAL_PARTS]
    is_metal = np.isin(ids, metal_ids)
    is_coat = (ids >= 0) & ~is_metal
    w_m = (wear * 0.9)[..., None] * is_metal[..., None]
    bc[..., :3] = bc[..., :3] * (1 - w_m) + np.array(BARE_STEEL) * w_m
    metal = np.where(is_metal, metal * (1 - w_m[..., 0]) + w_m[..., 0], metal)
    rough = np.where(is_metal, rough * (1 - w_m[..., 0]) + 0.38 * w_m[..., 0], rough)
    w_c = (wear * 0.55)[..., None] * is_coat[..., None]
    bc[..., :3] = bc[..., :3] * (1 - w_c) + np.array(SCUFF_COAT) * w_c
    rough = np.where(is_coat, np.clip(rough - 0.25 * w_c[..., 0], 0.05, 1.0), rough)
    # albedo floor for non-metals (ART_BIBLE 3.2): lift dark texels to luma 40 keeping the hue
    L = luma(bc[..., :3])
    low = (metal < 0.5) & (L < MIN_NONMETAL_SRGB) & (ids >= 0)
    gain = np.where(low, MIN_NONMETAL_SRGB / np.maximum(L, 1e-3), 1.0)
    gain = np.minimum(gain, 4.0)
    bc[..., :3] = np.clip(bc[..., :3] * gain[..., None], 0.0, 1.0)
    still = (metal < 0.5) & (luma(bc[..., :3]) < MIN_NONMETAL_SRGB - 1e-3) & (ids >= 0)
    bc[still, :3] = np.maximum(bc[still, :3], MIN_NONMETAL_SRGB)
    report["wear"] = {"texels_worn_metal_pct": round(float((w_m[..., 0] > 0.2).sum() / max(is_metal.sum(), 1) * 100), 2),
                      "texels_worn_coat_pct": round(float((w_c[..., 0] > 0.2).sum() / max(is_coat.sum(), 1) * 100), 2),
                      "nonmetal_texels_lifted_to_luma40_pct": round(float(low.sum() / max((ids >= 0).sum(), 1) * 100), 2)}
    after = {}
    for k, o in enumerate(parts):
        m = ids == k
        if m.any():
            after[o.name[3:]] = {"albedo_luma_srgb_median": round(float(np.median(luma(bc[m]))) * 255, 1),
                                 "metallic_mean": round(float(metal[m].mean()), 3),
                                 "smoothness_mean": round(float(1 - rough[m].mean()), 3)}
    report["maps_final"] = after
    os.makedirs(TEX_DIR, exist_ok=True)
    out_bc = new_image(TEX_NAME + "_BC", (0, 0, 0, 1), False)
    px_set(out_bc, bc)
    out_n = new_image(TEX_NAME + "_N", (0.5, 0.5, 1, 1), True)
    px_set(out_n, px_get(imgs["n"]))
    ms = np.zeros((TEX_PX, TEX_PX, 4), dtype=np.float32)
    ms[..., 0] = metal
    ms[..., 3] = 1.0 - rough
    out_ms = new_image(TEX_NAME + "_MS", (0, 0, 0, 1), True, alpha=True)
    px_set(out_ms, ms)
    aoi = np.stack([ao, ao, ao, np.ones_like(ao)], -1)
    out_ao = new_image(TEX_NAME + "_AO", (1, 1, 1, 1), True)
    px_set(out_ao, aoi)
    for im in (out_bc, out_n, out_ms, out_ao):
        im.filepath_raw = os.path.join(TEX_DIR, im.name + ".png")
        im.file_format = "PNG"
        im.save()
    # debug copies of the raw bakes
    for k, im in imgs.items():
        im.filepath_raw = os.path.join(TMP, "bake_raw_" + k + ".png")
        im.file_format = "PNG"
        im.save()
    idv = np.zeros((TEX_PX, TEX_PX, 4), dtype=np.float32)
    idv[..., 3] = 1
    for k in range(len(parts)):
        idv[ids == k, :3] = [((k * 53) % 255) / 255, ((k * 97 + 60) % 255) / 255, ((k * 31 + 120) % 255) / 255]
    dbg = new_image("bake_ids", (0, 0, 0, 1), True)
    px_set(dbg, idv)
    dbg.filepath_raw = os.path.join(TMP, "bake_ids.png")
    dbg.file_format = "PNG"
    dbg.save()
    for o in parts:
        o.data.materials.clear()
    json.dump(report, open(os.path.join(TMP, "bake.json"), "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=BAKE_BLEND, compress=False)
    log("bake done " + json.dumps(report))


# ------------------------------------------------------------------ stage assemble: the game model

EXPORT_DIR = os.path.join(REPO, "Art", "Export", "BatchW1_Firearms", "round3_ai")
REVIEW_DIR = os.path.join(REPO, "Builds", "art-review", "BatchW1_Firearms", "round3_ai")
BAKED_SLOT = "Baked_Weapon_Pistol_A"   # one material over the AI parts' shared atlas (T_Weapon_Pistol_A_*)
RAKE_UP = None
SLIDE_TRAVEL = 0.041
REAR_SIGHT_Y = -48.0
SIGHT_TOP_Z = 14.8
LOD_RATIOS = (0.5, 0.25)            # ART_BIBLE 7: LOD1 50 %, LOD2 25 % of LOD0


def baked_material():
    m = bpy.data.materials.get(BAKED_SLOT)
    if m:
        return m
    m = bpy.data.materials.new(BAKED_SLOT)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def tex(map_, noncolor):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(TEX_DIR, f"{TEX_NAME}_{map_}.png"), check_existing=True)
        if noncolor:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    bc = tex("BC", False)
    nt.links.new(bc.outputs["Color"], b.inputs["Base Color"])
    ms = tex("MS", True)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(ms.outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs[0], b.inputs["Metallic"])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(ms.outputs["Alpha"], inv.inputs[1])
    nt.links.new(inv.outputs[0], b.inputs["Roughness"])
    nm = tex("N", True)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(nm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    return m


def surface_x(obj, y, z, side):
    """x (mm) of obj's surface at (y, z) seen from side +1 (right) or -1 (left), by a ray from outside."""
    org = Vector((side * 0.1, y / 1000.0, z / 1000.0))
    hit, loc, nrm, _ = obj.ray_cast(obj.matrix_world.inverted() @ org, Vector((-side, 0, 0)))
    return loc.x * 1000.0 if hit else None


def add_marking(obj, text, size, y, z, side, materials, coll):
    """Generic marking (no maker, no model, no real serial format), 0.12 mm proud of obj's flank in Steel_Bare."""
    from drylib import rig
    x = surface_x(obj, y, z, side)
    if x is None:
        return None
    s = rig.Solid("Mark_" + text).mm()
    right = (0, 1, 0) if side > 0 else (0, -1, 0)
    s.text(text, size, (x - side * 0.05, y, z), right, (0, 0, 1), 0.12, "Steel_Bare", resolution=1)
    t = rig._to_object(s, coll, materials, "Mark_" + text)
    with bpy.context.temp_override(active_object=obj, selected_editable_objects=[obj, t], object=obj,
                                   selected_objects=[obj, t]):
        bpy.ops.object.join()
    return x


def join_solid(obj, name, build, materials, coll):
    """A scripted rig.Solid (mm, weapon frame) joined into an AI part object; keeps its own class slots."""
    from drylib import rig
    s = rig.Solid(name).mm()
    build(s)
    t = rig._to_object(s, coll, materials, name)
    n = tri_count(t)
    area = sum(p.area for p in t.data.polygons)
    with bpy.context.temp_override(active_object=obj, selected_editable_objects=[obj, t], object=obj,
                                   selected_objects=[obj, t]):
        bpy.ops.object.join()
    return n, area


def add_features(ai, P, materials, coll, log):
    """Clean scripted parts on the AI shape where the AI's were melted (removed in the low stage): sights with a
    readable notch, post and white inserts; decocker levers; slide stop, takedown lever and pins; grip screws."""
    SB, PW, SX = "Steel_Blued", "Plastic_White", "Steel_Bare"
    T = P["slide_top"]
    top = SIGHT_TOP_Z
    Sr, Sl, Fr, Fl = P["slide_r"], P["slide_l"], P["frame_r"], P["frame_l"]
    out = {}

    def rear_sight(s):
        s.box((-8.6, -54.0, T - 0.6), (8.6, -43.4, T + 2.0), SB, bevel=0.4)
        for sx in (-1, 1):
            a, b = sorted((sx * 1.7, sx * 8.6))
            s.prism([(-54.0, T + 1.9), (-43.4, T + 1.9), (-43.4, T + 3.4), (-47.0, top), (-54.0, top)], a, b, SB,
                    bevel=0.3)
            a, b = sorted((sx * 1.7, sx * 2.5))
            s.box((a, -54.2, T + 2.0), (b, -53.95, top - 0.25), PW)                      # white U, rear face
        s.box((-2.5, -54.2, T + 2.0), (2.5, -53.95, T + 2.7), PW)

    def front_sight(s):
        s.prism([(84.0, T - 0.4), (91.0, T - 0.4), (91.0, top - 1.6), (89.4, top), (84.0, top)], -1.6, 1.6, SB,
                bevel=0.25)
        s.rod((0, 83.8, top - 1.5), (0, 84.05, top - 1.5), 0.95, PW, segs=12)          # white dot, rear face

    def decockers(s):
        for sx, S in ((1, Sr), (-1, Sl)):
            p0, p1 = (S - 0.3, S + 2.4) if sx > 0 else (S - 2.4, S + 0.3)
            s.rod((p0, -48.5, 3.0), (p1, -48.5, 3.0), 5.0, SB, segs=14)
            a, b = sorted((S - sx * 0.2, S + sx * 2.0))
            s.prism([(-51.5, 6.0), (-45.5, 6.0), (-46.8, 11.6), (-53.4, 11.6)], a, b, SB, bevel=0.4)

    def frame_parts(s):
        Rr, Rl = P.get("frame_rear_r", Fr), P.get("frame_rear_l", Fl)
        s.prism([(-36.0, -19.6), (-6.0, -19.6), (-1.0, -17.8), (-2.6, -15.0), (-36.0, -15.3)], Rr - 0.3, Rr + 1.7, SB,
                bevel=0.35)
        s.prism([(-40.0, -21.4), (-33.0, -21.4), (-33.0, -15.0), (-40.0, -15.0)], Rr - 0.3, Rr + 2.6, SB, bevel=0.6)
        s.rod((Rr - 0.3, -2.0, -17.3), (Rr + 2.2, -2.0, -17.3), 1.7, SB, segs=8)
        s.rod((Fl - 1.8, 12.0, -21.5), (Fl + 0.3, 12.0, -21.5), 3.0, SB, segs=12)
        s.prism([(10.6, -23.5), (13.4, -23.5), (15.6, -27.6), (12.6, -27.6)], Fl - 1.6, Fl + 0.3, SB, bevel=0.3)
        for (y, z, r, l) in ((24.0, -24.5, Fr, Fl), (-14.0, -25.0, Rr, Rl)):
            s.rod((r - 0.3, y, z), (r + 0.5, y, z), 1.25, SX, segs=8)
            s.rod((l - 0.5, y, z), (l + 0.3, y, z), 1.25, SX, segs=8)

    def grip_screws(s):
        for (y, z) in ((-49.0, -72.0),):
            for side in (1, -1):
                x = surface_x(ai["Frame"], y, z, side)
                if x is None:
                    continue
                p0, p1 = (x - 0.4, x + 0.9) if side > 0 else (x - 0.9, x + 0.4)
                s.rod((p0, y, z), (p1, y, z), 2.6, SB, segs=10)

    for name, obj, fn in (("rear_sight", "Slide", rear_sight), ("front_sight", "Slide", front_sight),
                          ("decockers", "Slide", decockers), ("frame_controls", "Frame", frame_parts),
                          ("grip_screws", "Frame", grip_screws)):
        n, area = join_solid(ai[obj], "F_" + name, fn, materials, coll)
        out[name] = {"part": obj, "triangles": n, "area_mm2": round(area * 1e6, 1)}
    log("scripted features " + json.dumps(out))
    return out


def lod_copies(p, coll):
    """LOD1 and LOD2 of a part as children named <Part>_LOD1, _LOD2 (same pivot, same UVs and slots)."""
    out = []
    for i, r in enumerate(LOD_RATIOS, 1):
        o = p.obj.copy()
        o.data = p.obj.data.copy()
        o.name = f"{p.asm.key}.{p.part}_LOD{i}"
        coll.objects.link(o)
        for m in list(o.modifiers):
            o.modifiers.remove(m)
        mod = o.modifiers.new("D", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = r
        mod.use_collapse_triangulate = True
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        o.parent = p.obj
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.location = (0, 0, 0)
        o.rotation_euler = (0, 0, 0)
        o.hide_render = True
        out.append(o)
    p.lods = out
    return out


def finish_ai_part(p, obj, coll):
    """An AI mesh as a rig.Part: shading as finish_part (sharp over 40 deg, weighted normals), origin on the pivot."""
    import bmesh
    from drylib.export import SHARP_ANGLE
    obj.name = p.name
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    sharp = math.radians(SHARP_ANGLE)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < sharp
    for f in bm.faces:
        f.smooth = True
    p.degenerate_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    p.open_edges = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    p.nonmanifold_edges = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bm.transform(Matrix.Translation(-p.pivot))
    bm.to_mesh(obj.data)
    bm.free()
    mod = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    mod.mode = "FACE_AREA"
    mod.keep_sharp = True
    mod.weight = 50
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    p.obj = obj
    p.tris = tri_count(obj)
    p.slots_used = sorted({obj.data.materials[q.material_index].name for q in obj.data.polygons
                           if q.material_index < len(obj.data.materials)})
    return obj


def build_hybrid(materials, coll, log):
    """The assembly: AI outer parts (from the bake stage) and scripted internals, on build.py's frame."""
    from drylib import rig
    from drylib.rig import circle
    import build as B
    SB, PB, BR, SX = "Steel_Blued", "Polymer_Black", "Brass_Cartridge", "Steel_Bare"
    V = B.V
    G = load_grip()
    P = json.load(open(os.path.join(TMP, "planes.json")))
    T = P["slide_top"]
    rk = math.radians(G["rake_deg"])
    WB = (G["base_y_mm"], G["base_z_mm"])
    up = (0, math.sin(rk), math.cos(rk))
    A = rig.Assembly("PST3", "SM_Weapon_Pistol_A", "Pistol", "Handgun", dict(
        example="Glock 19 Gen 5 MOS (compact striker-fired 9 x 19), the round 2 reference; outer shape from the AI base "
                "mesh (a hammer-fired DA/SA service pistol), fitted to those figures",
        length_mm=185.0, height_mm=128.0, barrel_mm=102.0, width_mm=34.0,
        other="slide 164 x 25 mm (AI), sight radius 135 mm (AI), grip rake 8 deg (AI)"))
    A.breech_y = 0.0
    ai = {k: bpy.data.objects["AI_" + k] for k in AI_PARTS}
    bm_ = baked_material()
    for o in ai.values():
        o.data.materials.clear()
        o.data.materials.append(bm_)
    add_marking(ai["Slide"], "9x19", 3.0, 40.0, -6.5, -1, materials, coll)
    add_marking(ai["Frame"], "No 26-0417", 2.2, 60.0, -21.5, 1, materials, coll)
    rebuilt = add_features(ai, P, materials, coll, log)
    specs = {
        "Frame": dict(parent=None, pivot=V(0, 0, 0), desc="AI frame: dust cover with rail, guard, grip with panels, "
                      "tang; magazine well cut by script", explode=V(0, 0, 0)),
        "Slide": dict(parent="Frame", pivot=V(0, 0, 0), desc="AI slide: sights, serrations, decocker levers; barrel "
                      "channel, ejection port, muzzle and guide rod holes, optics pocket cut by script",
                      motion=dict(type="translate", axis=(0, -1, 0), travel=SLIDE_TRAVEL,
                                  note="full recoil stroke 41 mm; held open by the slide stop at 38 mm"),
                      explode=V(0, 0, 70)),
        "Hammer": dict(parent="Frame", pivot=V(0, -65.5, -16.0), desc="AI hammer (ring spur)",
                       motion=dict(type="rotate", axis=(1, 0, 0), travel=72.0,
                                   note="cocked back 72 deg by the slide; rest is the AI's down position"),
                       explode=V(0, -40, 40)),
        "Trigger": dict(parent="Frame", pivot=V(0, -2.0, -31.0), desc="AI trigger",
                        motion=dict(type="rotate", axis=(1, 0, 0), travel=-12.0, note="pull: blade foot 5 mm back"),
                        explode=V(0, 150, -40)),
    }
    for k, s in specs.items():
        p = A.part(k, **s)
        finish_ai_part(p, ai[k], coll)
    # ---- barrel: AI muzzle ring + scripted hood, lug, tube, bore (standard and threaded)
    for alt in (None, "threaded"):
        name = "Barrel" if alt is None else "Barrel_Threaded"
        b = A.part(name, parent="Frame", pivot=V(0, 92.0, 0), alt=alt,
                   desc="Barrel: AI muzzle ring, scripted hood, lug, chamber and tube, 103 mm" +
                        (", 1/2-28 style thread +12 mm" if alt else ""),
                   motion=dict(type="rotate", axis=(1, 0, 0), travel=1.56,
                               note="unlocks by tilting the breech 2.5 mm down about the muzzle end"),
                   explode=V(0, 0, 40 if alt is None else 58)).mm()
        b.lathe([(4.6, Y_SF - 0.4), (8.2, Y_SF - 0.4), (8.2, 101.4), (7.5, 102.6), (6.6, 103.0), (5.1, 103.0),
                 (4.6, 102.5)], (0, 0, 0), (0, 1, 0), SB, segs=20)              # muzzle ring rebuilt (true round)
        b.box((-7.4, 0.4, -6.8), (7.4, 24.2, 6.9), SB, bevel=0.5)
        b.box((-4.5, 6.0, -12.4), (4.5, 22.0, -6.0), SB, bevel=0.5)
        b.tube((0, 23.6, 0), (0, Y_SF + 0.6, 0), 6.0, 0.0, SB, segs=16, chamfer=0.4)
        if alt:
            prof = [(0, 102.6), (5.6, 102.6)]
            y = 103.0
            while y < 114.4:
                prof += [(5.85, y + 0.5), (5.35, y + 1.5)]
                y += 2.0
            prof += [(5.5, 115.4), (0, 115.4)]
            b.lathe(prof, (0, 0, 0), (0, 1, 0), SB, segs=10)
        c = b.cutter()
        top = 115.6 if alt else Y_SF + 1.0
        c.rod((0, -1.0, 0), (0, top, 0), 4.5, SX, segs=16)
        c.rod((0, -1.0, 0), (0, 19.0, 0), 4.95, SX, segs=16)
        c.prism([(-1.0, -6.0), (8.0, -6.0), (2.0, 1.0)], -3.2, 3.2, SX)    # feed ramp
        if alt is None:
            b.replaced_by = "threaded"
    A.empty("Mount_Muzzle", V(0, 103.0, 0), parent="Barrel_Threaded",
            info="Front face of the muzzle ring on the threaded barrel: a muzzle device's rear face seats here; "
                 "thread 12 mm ahead")
    rs = A.part("RecoilSpring", parent="Frame", pivot=V(0, 24.0, -9.6), desc="Captive recoil spring on its guide rod",
                motion=dict(type="translate", axis=(0, -1, 0), travel=0.0, note="static; compresses with the slide "
                            "(not modelled as a shape change)"), explode=V(0, 0, 22)).mm()
    rs.lathe([(0, 22.5), (3.6, 22.5), (3.6, 25.5), (1.9, 26.0), (1.9, Y_SF + 0.4), (0, Y_SF + 0.6)], (0, 0, -9.6),
             (0, 1, 0), SB, segs=8)
    prof = [(2.2, 26.0)] + [(3.2 if k % 2 else 2.6, 27.0 + k * 5.0) for k in range(12)] + [(2.2, 87.5)]
    rs.lathe(prof, (0, 0, -9.6), (0, 1, 0), SB, segs=8)
    op = A.part("OpticPlate", parent="Slide", pivot=V(0, -22.2, 8.4), desc="Optics cover plate, 2 screws (scripted)",
                explode=V(0, 0, 28)).mm()
    op.box((-8.7, -40.8, 8.4), (8.7, -3.6, 10.3), SB, bevel=0.35)
    for y in (-35.0, -9.5):
        op.rod((0, y, 10.25), (0, y, 10.6), 2.3, SB, segs=8, chamfer=0.2)
    c = op.cutter()
    for y in (-35.0, -9.5):
        c.prism(circle((0, y), 0.85, 6), 10.25, 10.9, SB, plane="xy")
    # ---- magazine: AI floor plate + scripted body, lips, top round
    wb = Vector((0, WB[0], WB[1]))
    mg = A.part("Magazine", parent="Frame", pivot=V(0, WB[0], WB[1]),
                desc="15-round magazine, scripted: base plate on the AI plate's outline, body, witness holes, "
                     "feed lips, top round",
                motion=dict(type="translate", axis=(0, -math.sin(rk), -math.cos(rk)), travel=0.105,
                            note="drops free along the well"), explode=V(0, -30, -60)).mm()
    fp = G["floor_plate"]
    mg.prism([(fp["y0"] + 0.6, Z_FLOOR - 0.1), (fp["y1"] - 0.3, Z_FLOOR - 0.1), (fp["y1"], Z_FLOOR - 2.6),
              (fp["y1"] - 2.4, fp["z0"] + 1.6), (fp["y1"] - 6.0, fp["z0"]), (fp["y0"] + 2.0, fp["z0"] + 0.8),
              (fp["y0"], fp["z0"] + 3.0)], -fp["hx"], fp["hx"], SB, bevel=0.9, seg=1)
    bw, bd = G["half_width_mm"] - 0.3, G["half_depth_mm"] - 0.4
    mg.push(Matrix.Translation(wb) @ Matrix.Rotation(-rk, 4, "X"))
    mg.box((-bw, -bd, -1.0), (bw, bd, 86.5), SB, bevel=0.8)
    mg.prism([(-bd, 86.5), (bd, 86.5), (bd - 2.6, 90.0), (-bd + 1.6, 90.0)], -bw, bw, SB, bevel=0.6)
    c = mg.cutter()
    c.push(Matrix.Translation(wb) @ Matrix.Rotation(-rk, 4, "X"))
    c.box((-bw + 4.0, -bd + 1.6, 84.5), (bw - 4.0, bd - 1.6, 95.0), PB)
    for n in (5, 10, 15):
        zz = 78.0 - (n - 1) * 4.7
        for s in (-1, 1):
            c.rod((s * (bw - 1.5), -8.0, zz), (s * (bw + 1.0), -8.0, zz), 1.55, PB, segs=8)
    c.pop()
    mg.pop()
    mg.push(Matrix.Translation(wb) @ Matrix.Rotation(-rk, 4, "X") @ Matrix.Translation(Vector((0, 0, 90.5)))
            @ Matrix.Rotation(rk + math.radians(3.0), 4, "X"))
    mg.rod((0, -15.0, 0), (0, 4.0, 0), 4.92, BR, segs=10, chamfer=0.3)
    mg.lathe([(0, 4.0), (4.5, 4.0), (4.4, 7.5), (3.4, 10.8), (1.6, 12.4), (0, 12.6)], (0, 0, 0), (0, 1, 0), BR, segs=10)
    mg.pop()
    # ---- empties
    A.empty("Mount_Magazine", V(0, WB[0], WB[1]), parent="Frame", fwd=(0, math.cos(rk), -math.sin(rk)),
            up=up, info="Magazine well mouth on the grip axis; a magazine's origin sits here, its +up along the well")
    A.empty("Mount_Optic", V(0, -22.2, 8.4), parent="Slide",
            info="Floor of the optics pocket (37.6 x 17.8 mm, 2 mm deep), screw holes at y -35 and -9.5 mm")
    A.empty("Mount_UnderRail", V(0, 72.0, -29.8), parent="Frame", up=(0, 0, -1),
            info="Face of the AI accessory rail under the dust cover, centre of its slotted length")
    A.empty("Grip_R", V(0, WB[0] + (WB[1] + 62.0) * -math.tan(rk), -62.0), parent="Frame", up=up,
            info="Firing hand: palm centre on the grip axis")
    A.empty("Grip_L", V(-22.0, WB[0] + (WB[1] + 72.0) * -math.tan(rk) + 6.0, -72.0), parent="Frame", up=up,
            info="Support hand: palm over the firing hand's fingers, left side")
    A.empty("Aim_Eye", V(0, REAR_SIGHT_Y - 400.0, SIGHT_TOP_Z), parent=None,
            info="Eye on the sight line (rear blade tops = front post top, z 14.8 mm after the post was raised "
                 "0.78 mm), 400 mm behind the rear sight")
    A.eye = V(0, REAR_SIGHT_Y - 400.0, SIGHT_TOP_Z)
    A.vm_eye = V(0, REAR_SIGHT_Y - 240.0, SIGHT_TOP_Z)
    A.hip = (0.085, 0.03, -0.085, 6.0, 3.0, -8.0)
    A.open_state = {"Slide": 38.0 / 41.0, "Hammer": 1.0, "Barrel": 1.0, "Barrel_Threaded": 1.0}
    A.open_view = dict(target=V(4, -10, -2), view=(0.75, 0.2, 0.9))
    A.names = {"Frame": "frame (AI + script)", "Slide": "slide (AI + script)", "Hammer": "hammer (AI)",
               "Trigger": "trigger (AI)", "OpticPlate": "optic plate", "Barrel": "barrel",
               "Barrel_Threaded": "threaded barrel", "RecoilSpring": "recoil spring", "Magazine": "magazine"}
    A.rebuilt = rebuilt
    # ---- build: AI parts already finished; scripted ones through rig.finish_part; magazine gets the AI plate
    A.root = bpy.data.objects.new(f"{A.key}.root", None)
    A.root.empty_display_size = 0.05
    coll.objects.link(A.root)
    for p in A._ordered():
        if getattr(p, "obj", None) is None:
            rig.finish_part(p, coll, materials, log)
            extra = None
            if extra is not None:
                co = mesh_co(extra.data) * 1000
                log(f"  join {extra.name} into {p.part}: extra world {co.min(0).round(1)}..{co.max(0).round(1)}, "
                    f"matrix {list(extra.matrix_world.translation)}, target {list(p.obj.matrix_world.translation)}")
                extra.data.transform(Matrix.Translation(-p.pivot))
                with bpy.context.temp_override(active_object=p.obj, selected_editable_objects=[p.obj, extra],
                                               object=p.obj, selected_objects=[p.obj, extra]):
                    bpy.ops.object.join()
                f = mesh_faults(p.obj)
                p.tris = f["triangles"]
                p.open_edges, p.nonmanifold_edges = f["open_edges"], f["nonmanifold_edges"]
                p.degenerate_faces = f["degenerate_faces"]
                p.slots_used = sorted({p.obj.data.materials[q.material_index].name for q in p.obj.data.polygons})
        obj = p.obj
        parent = A.parts[p.parent].obj if p.parent else A.root
        ppivot = A.parts[p.parent].pivot if p.parent else Vector((0, 0, 0))
        obj.parent = parent
        obj.location = p.pivot - ppivot
        p.rest = obj.location.copy()
    for e in A.empties:
        ob = bpy.data.objects.new(f"{A.key}.{e['name']}", None)
        ob.empty_display_type = "ARROWS"
        ob.empty_display_size = 0.015
        coll.objects.link(ob)
        par = A.parts[e["parent"]] if e["parent"] else None
        ob.parent = par.obj if par else A.root
        ob.location = e["loc"] - (par.pivot if par else Vector((0, 0, 0)))
        ob.rotation_euler = rig._basis(e["fwd"], e["up"]).to_euler()
        e["obj"] = ob
    return A


def export_fbx(A, folder):
    """build.py's FBX rule plus the LOD children (<Part>_LOD1, _LOD2 under each part)."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, A.name + ".fbx")
    pairs = [(A.root, A.name)] + [(p.obj, p.part) for p in A.parts.values()] + \
            [(l, f"{p.part}_LOD{i}") for p in A.parts.values() for i, l in enumerate(getattr(p, "lods", []), 1)] + \
            [(e["obj"], e["name"]) for e in A.empties]
    renamed = []
    for ob, new in pairs:
        clash = bpy.data.objects.get(new)
        if clash is not None and clash is not ob:
            renamed.append((clash, clash.name))
            clash.name = clash.name + ".hold"
        renamed.append((ob, ob.name))
        ob.name = new
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for ob, _ in pairs:
        ob.hide_set(False)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = A.root
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
        axis_forward="Z", axis_up="Y", bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True, use_triangles=False,
        use_custom_props=False, add_leaf_bones=False, bake_anim=False, path_mode="STRIP",
        embed_textures=False, use_metadata=False)
    for ob, old in reversed(renamed):
        ob.name = old
    for ob, _ in pairs:
        ob.select_set(False)
    return path


def wire_material():
    m = bpy.data.materials.get("WIRE_Clay") or bpy.data.materials.new("WIRE_Clay")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    clay = nt.nodes.new("ShaderNodeBsdfPrincipled")
    clay.inputs["Base Color"].default_value = (0.55, 0.56, 0.58, 1)
    clay.inputs["Roughness"].default_value = 0.6
    line = nt.nodes.new("ShaderNodeEmission")
    line.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1)
    line.inputs["Strength"].default_value = 0.0
    wf = nt.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(wf.outputs[0], mix.inputs[0])
    nt.links.new(clay.outputs[0], mix.inputs[1])
    nt.links.new(line.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def stage_assemble(args):
    import build as B
    from drylib import materials as MAT
    from drylib import render as R
    from drylib import review as RV
    from drylib import rig
    from drylib import rig_review as RR
    no_render = "--no-render" in args
    views = args[args.index("--views") + 1].split(",") if "--views" in args else None
    samples = int(args[args.index("--samples") + 1]) if "--samples" in args else 128
    os.makedirs(REVIEW_DIR, exist_ok=True)
    log = log_to(os.path.join(REVIEW_DIR, "build.log"))
    bpy.ops.wm.open_mainfile(filepath=BAKE_BLEND)
    scene = bpy.context.scene
    H = bpy.data.objects.get("HighPoly")
    if H is not None:
        me = H.data
        bpy.data.objects.remove(H, do_unlink=True)
        bpy.data.meshes.remove(me)
    for nm in ("AI_Ring", "AI_FloorPlate", "BakeSource"):
        o = bpy.data.objects.get(nm)
        if o is not None:
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.meshes.remove(me)
    for c in list(bpy.data.collections):
        if c.name in ("Work",):
            bpy.data.collections.remove(c)
    materials = MAT.build_all()
    coll = bpy.data.collections.new("Weapons")
    scene.collection.children.link(coll)
    for o in [bpy.data.objects["AI_" + k] for k in AI_PARTS]:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    A = build_hybrid(materials, coll, log)
    A.configure(())
    A.pose()
    for p in A.parts.values():
        vs = [p.obj.matrix_world @ v.co for v in p.obj.data.vertices]
        log(f"  {p.part}: y {min(q.y for q in vs) * 1000:.1f}..{max(q.y for q in vs) * 1000:.1f}, z "
            f"{min(q.z for q in vs) * 1000:.1f}..{max(q.z for q in vs) * 1000:.1f}, x {min(q.x for q in vs) * 1000:.1f}.."
            f"{max(q.x for q in vs) * 1000:.1f}, hidden {p.obj.hide_render}")
    lod_tris = {1: 0, 2: 0}
    for p in A.parts.values():
        lod_copies(p, coll)
    path = export_fbx(A, EXPORT_DIR)
    m = B.asm_metrics(A)
    m["fbx"] = os.path.relpath(path, REPO).replace("\\", "/")
    for i in (1, 2):
        m[f"triangles_lod{i}_default_build"] = sum(tri_count(p.lods[i - 1]) for p in A.parts.values()
                                                   if p.alt is None)
    m["lods"] = {p.part: [p.tris] + [tri_count(l) for l in p.lods] for p in A.parts.values()}
    m["lod_convention"] = ("each part object is LOD0 and the pivot the code moves; its children <Part>_LOD1 and "
                           "<Part>_LOD2 share pivot, UVs and slots (50 and 25 percent, ART_BIBLE 7)")
    share = {}
    for p in A.parts.values():
        if p.alt is not None:
            continue
        me = p.obj.data
        a_ai = sum(q.area for q in me.polygons if me.materials[q.material_index].name == BAKED_SLOT) * 1e6
        a_all = sum(q.area for q in me.polygons) * 1e6
        t_ai = sum(len(q.vertices) - 2 for q in me.polygons if me.materials[q.material_index].name == BAKED_SLOT)
        share[p.part] = {"ai_surface_mm2": round(a_ai, 1), "scripted_surface_mm2": round(a_all - a_ai, 1),
                         "ai_triangles": t_ai, "scripted_triangles": p.tris - t_ai}
    tot = {k: sum(v[k] for v in share.values()) for k in ("ai_surface_mm2", "scripted_surface_mm2", "ai_triangles",
                                                          "scripted_triangles")}
    outer = ["Frame", "Slide", "Hammer", "Trigger"]
    o_ai = sum(share[k]["ai_surface_mm2"] for k in outer)
    o_sc = sum(share[k]["scripted_surface_mm2"] for k in outer)
    lowrep = json.load(open(os.path.join(TMP, "low.json"))) if os.path.isfile(os.path.join(TMP, "low.json")) else {}
    sn = lowrep.get("cleanup_vertices_snapped_highres", {})
    m["ai_share"] = {
        "per_part": share, "total": tot,
        "ai_surface_pct_all_parts": round(tot["ai_surface_mm2"] / (tot["ai_surface_mm2"] + tot["scripted_surface_mm2"]) * 100, 1),
        "ai_surface_pct_outer_parts": round(o_ai / (o_ai + o_sc) * 100, 1),
        "highres_vertices_snapped_to_flats": sum(sn.values()),
        "highres_vertices_total": lowrep.get("cleanup_vertices_total_highres"),
        "scripted_features": getattr(A, "rebuilt", {}),
        "note": ("AI surface = faces carrying the baked AI atlas (decimated AI shape, its flats snapped true, its colour "
                 "baked); scripted = class-material geometry built by script (internals, sights, levers, pins, screws, "
                 "muzzle ring, magazine, markings). Cut faces made by script cutters on AI parts (port walls, "
                 "channel, well, serrations) count as AI surface here because they carry the atlas.")}
    log("AI share " + json.dumps({k: v for k, v in m["ai_share"].items() if k != "per_part"}))
    m["source"] = {"ai_parts": ["Frame (outer shape, grip, guard, dust cover)", "Slide (outer shape)", "Hammer",
                                "Trigger"],
                   "scripted_parts": ["Barrel incl. muzzle ring", "Barrel_Threaded", "RecoilSpring", "OpticPlate",
                                      "Magazine incl. base plate", "rear and front sights with white inserts",
                                      "decocker levers", "slide stop", "takedown lever", "pins", "grip screws",
                                      "serrations (cut)", "markings 9x19 and No 26-0417"],
                   "not_separate": ["slide stop and takedown lever are scripted but static (joined to the frame); "
                                    "the magazine release stays moulded into the AI frame"]}
    for name, f in (("fit", "fit.json"), ("low", "low.json"), ("bake", "bake.json")):
        fp = os.path.join(TMP, f)
        if os.path.isfile(fp):
            m["ai_" + name] = json.load(open(fp))
    m["baked_textures"] = {mp: f"Art/Export/BatchW1_Firearms/round3_ai/Textures/{TEX_NAME}_{mp}.png"
                           for mp in ("BC", "N", "MS", "AO")}
    m["baked_slot"] = BAKED_SLOT
    log(f"{A.name}: LOD0 {m['triangles_default_build']} tris, LOD1 {m['triangles_lod1_default_build']}, LOD2 "
        f"{m['triangles_lod2_default_build']}, measured {m['measured']}, check "
        f"{[(k, v['deviation_pct']) for k, v in m['reference_check'].items()]}")
    log("parts " + json.dumps({k: (p['triangles'], p['open_edges'], p['nonmanifold_edges'], p['degenerate_faces'])
                               for k, p in m['parts'].items()}))
    views_out = {}
    if not no_render:
        device = R.setup_cycles(scene, samples=samples)
        log(f"cycles device {device}")
        _, cove, _ = RV.studio(scene, materials)
        R.world(scene, "#9A9A9A", RR.WORLD_STRENGTH)
        for o in bpy.data.collections["Studio"].objects:
            if o.type == "LIGHT":
                o.data.energy = 0.0
        L = RR.lights_for(scene, bpy.data.collections["Studio"])
        out = REVIEW_DIR
        a = A
        a.configure(())
        a.pose()
        want = lambda k: views is None or k in views
        v = {}
        length = m["measured"]["length_mm"]
        lab = f"{a.name} (AI base, game-ready)   overall length {length:.0f} mm"
        if want("right"):
            v["right"] = RR.elevation(scene, a, "right", os.path.join(out, f"{a.name}_right.png"), log, materials, cove,
                                      L, label=lab)
        if want("left"):
            v["left"] = RR.elevation(scene, a, "left", os.path.join(out, f"{a.name}_left.png"), log, materials, cove, L,
                                     label=lab)
        if want("34"):
            v["three_quarter"] = RR.three_quarter(scene, a, os.path.join(out, f"{a.name}_34.png"), log, cove, L)
        if want("fp_aim"):
            v["fp_aim"] = RR.first_person(scene, a, os.path.join(out, f"{a.name}_fp_aim.png"), log, cove, L, a.vm_eye,
                                          fov=B.VM_FOV, materials=materials)
            v["fp_aim_detail"] = RR.first_person(scene, a, os.path.join(out, f"{a.name}_fp_aim_detail.png"), log, cove,
                                                 L, a.vm_eye, fov=20.0, materials=materials)
        if want("fp_hip"):
            v["fp_hip"] = RR.first_person(scene, a, os.path.join(out, f"{a.name}_fp_hip.png"), log, cove, L, a.vm_eye,
                                          hip=a.hip, fov=B.VM_FOV, materials=materials)
        if want("silhouette"):
            v["silhouette"] = RR.silhouette(scene, a, os.path.join(out, f"{a.name}_silhouette.png"), log, cove, L,
                                            materials)
        if want("open"):
            a.pose(a.open_state)
            ov = a.open_view
            v["action_open"] = RR.detail(scene, a, os.path.join(out, f"{a.name}_action_open.png"), log, cove, L,
                                         ov["target"], ov["view"], width=0.25)
            v["action_open_front"] = RR.detail(scene, a, os.path.join(out, f"{a.name}_action_open_front.png"), log,
                                               cove, L, V3(30, 60, 0), (0.55, 0.75, 0.35), width=0.16)
            a.pose({"Magazine": 0.55})
            v["magazine_out"] = RR.detail(scene, a, os.path.join(out, f"{a.name}_magazine_out.png"), log, cove, L,
                                          V3(0, -62, -128), (0.8, 0.15, -0.3), width=0.2)
            a.pose()
            v["muzzle"] = RR.detail(scene, a, os.path.join(out, f"{a.name}_muzzle.png"), log, cove, L,
                                    V3(0, 100, -8), (0.25, 1.0, 0.15), width=0.08)
        if want("exploded"):
            v["exploded"] = RR.exploded(scene, a, os.path.join(out, f"{a.name}_exploded.png"), log, materials, cove, L,
                                        a.names)
        if want("wire"):
            vl = scene.view_layers[0]
            vl.material_override = wire_material()
            cove.hide_render = True
            v["wireframe"] = RR.elevation(scene, a, "right", os.path.join(out, f"{a.name}_wireframe.png"), log,
                                          materials, cove, L, label=f"{a.name} game mesh LOD0, "
                                          f"{m['triangles_default_build']} triangles")
            v["wireframe_34"] = RR.three_quarter(scene, a, os.path.join(out, f"{a.name}_wireframe_34.png"), log, cove, L)
            vl.material_override = None
            cove.hide_render = False
        if want("compare"):
            v["compare"] = compare_sheet(scene, a, materials, cove, L, log, B, RR, R)
        m["views"] = v
    blend = os.path.join(TMP, "ai_assembled.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    mpath = os.path.join(REVIEW_DIR, "metrics.json")
    old = json.load(open(mpath, encoding="utf-8")) if os.path.isfile(mpath) else {}
    if no_render and "views" in old.get("weapons", {}).get(A.name, {}):
        m["views"] = old["weapons"][A.name]["views"]
    elif views is not None:
        m["views"] = dict(old.get("weapons", {}).get(A.name, {}).get("views", {}), **m.get("views", {}))
    data = {"batch": "BatchW1_Firearms", "round": "3_ai", "units": "Unity axes (x right, y up, z forward); metres unless "
            "named", "method": "AI base mesh made game-ready (Art/Blender/BatchW1_Firearms/ai_pistol.py, AI_METHOD.md)",
            "weapons": {A.name: m}}
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    log("done")


def V3(*a):
    return Vector(a) * 0.001


def compare_sheet(scene, a, materials, cove, L, log, B, RR, R):
    """Right elevations of the scripted round 2 pistol (build.py) and this model in one orthographic frame: same
    scale by construction, one 100 mm bar, a label over each."""
    coll = bpy.data.collections.new("Compare")
    scene.collection.children.link(coll)
    S = B.build_pistol()
    S.key = "PSTR2"
    S.build(coll, materials, log)
    S.configure(())
    S.pose()
    gap = 0.075
    mn_a, mx_a = a.bounds()
    mn_s, mx_s = S.bounds()
    off = (mn_a.y - gap) - mx_s.y
    S.root.location = (0, off, 0)
    bpy.context.view_layer.update()
    mn_s, mx_s = S.bounds()
    lo = Vector((min(mn_a.x, mn_s.x), mn_s.y, min(mn_a.z, mn_s.z)))
    hi = Vector((max(mx_a.x, mx_s.x), mx_a.y, max(mx_a.z, mx_s.z)))
    annot = []
    ts = 0.0095
    right, up = Vector((0, 1, 0)), Vector((0, 0, 1))
    xs = hi.x + 0.01
    for txt, y0 in (("scripted, round 2", mn_s.y), ("AI base, game-ready (round 3)", mn_a.y)):
        t = RR.text_obj(coll, "cmp_" + txt[:6], txt, ts, materials, align="LEFT", valign="BOTTOM")
        RR.face_camera(t, right, up, Vector((xs, y0, hi.z + ts * 1.2)))
        annot.append(t)
    annot += RR.scale_bar(coll, materials, Vector((xs, lo.y, lo.z - 0.03)), right, up, name="cmp_bar")
    aspect = scene.render.resolution_x / scene.render.resolution_y
    top = hi.z + ts * 3.0
    bot = lo.z - 0.055
    scale = max(top - bot, (hi.y - lo.y) / aspect) * 1.08
    cy, cz = (lo.y + hi.y) / 2, (top + bot) / 2
    R.camera(scene, "Cam", (3.0, cy, cz), (0, cy, cz), ortho=scale)
    centre = Vector((0, cy, cz))
    RR.place_cove(cove, centre, Vector((1, 0, 0)), lo.z - 0.5, back=1.2)
    RR.place_lights(L, centre, Vector((1, 0, 0)))
    path = os.path.join(REVIEW_DIR, "compare_scripted_r2_vs_ai.png")
    st = R.render(scene, path, log)
    for o in annot:
        o.hide_render = True
    for o in S.objects(include_alt=True):
        o.hide_render = True
    return {"file": os.path.basename(path), "stats": st, "ortho_height_m": round(scale, 4)}


STAGES = {"prep": stage_prep, "pieces": stage_pieces, "diag": stage_diag, "low": stage_low, "bake": stage_bake,
          "assemble": stage_assemble}

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if argv and argv[0] in STAGES:
        STAGES[argv[0]](argv[1:])
