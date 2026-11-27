"""Batch08b: cloth simulations of the loot bag (Blender's cloth solver, background mode).

    blender -b --factory-startup --python sim.py -- --state full|open|flat [--out DIR] [--preview]

Each state starts from the sewn pattern (pattern.Pattern) with the nominal sewn bag as the cloth's rest shape (a shape
key), so the solver always pulls the panels back to their cut lengths:

    full   the shell starts 6 to 8 percent oversize round collision proxies of the packed level 1 take (pattern.PACK)
           and is drawn onto them by its own tension, gravity and a light internal pressure
    open   the zip is split between its stops; the two top panels start swung 160 degrees out over the shoulder seams;
           gravity, the floor and self-collision do the rest (sides slump and crease, the flaps fall over the sides)
    flat   the closed, empty bag under a plate pressed down to 35 mm (the first step of folding it; build.py folds the
           result in thirds)

The cache (vertex positions at the last frame and the settings) goes to Builds/bag-cache/<state>.npz (not in git).
The solver is deterministic for a given Blender build and these settings; nothing is random.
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
import pattern as PT   # noqa: E402

CACHE = os.path.join(REPO, "Builds", "bag-cache")

# Blender cloth units. Tuned on renders against the behaviour of a coated 1000D nylon duffel (reference for the
# tuning: coated 1000D stands in folds about 10 to 20 mm wide and holds a crease; it does not crumple like foil).
# shrink 0.01: the sewn and stuffed shell is under a little tension, so the take's edges show through it.
COMMON = dict(quality=12, mass=0.50, air_damping=1.0, time_scale=1.0,
              tension_stiffness=40.0, compression_stiffness=80.0, shear_stiffness=20.0, bending_stiffness=60.0,
              tension_damping=8.0, compression_damping=8.0, shear_damping=8.0, bending_damping=1.0,
              collision_distance=0.0020, collision_quality=4, friction=10.0,
              self_distance=0.0025, self_friction=8.0, shrink=0.01, webbing_bending_max=300.0)
STATES = {
    "full": dict(frames=100, split=False, self_collision=False, pressure=True, pressure_force=0.3,
                 grow=(0.86, 40), gravity=-9.81),
    "open": dict(frames=120, split=True, self_collision=True, pressure=False, gravity=-9.81, mouth=(0.170, 0.24, 40),
                 pin_stiffness=0.8, proxy=(0.290, 0.560, 0.150)),
    "fold": dict(frames=110, split=False, self_collision=True, pressure=False, gravity=-9.81, hinge=(1, 35, 45, 80),
                 free_band=0.045, pin_stiffness=1.0),
    "flat": dict(frames=120, split=False, self_collision=True, pressure=False, plate=(0.47, 0.016, 70), gravity=-9.81),
}


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)


def box_obj(name, half, mw, coll):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.transform(Matrix.Diagonal((half[0] * 2, half[1] * 2, half[2] * 2, 1.0)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.matrix_world = mw
    return ob


def collider(ob, outer=0.001, friction=5.0):
    ob.modifiers.new("Collision", "COLLISION")
    c = ob.collision
    c.thickness_outer = outer
    c.cloth_friction = friction
    c.damping = 0.5
    return ob


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def start_shape(pat, state, cfg):
    """Initial vertex positions of the run (the rest shape is always the nominal sewn bag)."""
    vs = [v.copy() for v in pat.verts]
    return vs


def open_pins(ob, pat, cfg):
    """Open run: the two zip edges are pinned (soft, pin_stiffness) to targets that a shape key carries out to a
    rounded mouth of 2 x half_w by 2 x ZIP_HALF at height z over the first `frames` frames, then holds."""
    half_w, z, fr = cfg["mouth"]
    g = ob.vertex_groups.new(name="Mouth")
    idx = list(pat.mouth_a) + list(pat.mouth_b)
    g.add(idx, 1.0, "REPLACE")
    key = ob.shape_key_add(name="Open", from_mix=False)
    side = {v: 1.0 for v in pat.mouth_a}
    side.update({v: -1.0 for v in pat.mouth_b})
    for v in idx:
        y = pat.verts[v].y
        f = max(0.0, 1.0 - (abs(y) / PT.ZIP_HALF) ** 4) ** 0.5
        key.data[v].co = Vector((side[v] * half_w * f, y, z + PT.FLOOR_GAP))
    key.value = 0.0
    key.keyframe_insert("value", frame=1)
    key.value = 1.0
    key.keyframe_insert("value", frame=fr)
    return g.name


def fold_start(pat, out_dir, cfg):
    """Fold run start: the pressed flat bag (flat.npz), turned zip side down so the last third folded over shows the
    zip on top, centred, lowest point on the floor."""
    import fold as FO
    co = np.load(os.path.join(out_dir, "flat.npz"))["co"]
    rest = np.array([tuple(v) for v in pat.verts])
    co, spin = FO.align(rest, co)
    co[:, 2] = co[:, 2].max() - co[:, 2]
    co[:, 0] = -co[:, 0]
    co[:, 2] += 0.001
    cfg["flat_spin_removed_deg"] = round(spin, 2)
    cfg["flat_thickness_m"] = round(float(co[:, 2].max() - co[:, 2].min()), 4)
    return [Vector(c) for c in co]


def fold_hinges(ob, pat, vs, cfg, coll):
    """Fold run: the two end thirds are pinned beyond a free band either side of the fold lines and carried 180
    degrees over the middle by hooks turning about hinge axes across the bag; the free band forms the roll."""
    ys = [v.y for v in vs]
    zs = [v.z for v in vs]
    y0, y1 = min(ys), max(ys)
    T = max(zs) - min(zs)
    a, b = y0 + (y1 - y0) / 3, y1 - (y1 - y0) / 3
    za1 = T + 0.006
    za2 = za1 + T / 2 + 0.004
    band = cfg["free_band"]
    f0, f1, f2, f3 = cfg["hinge"]
    pin = ob.vertex_groups.new(name="Pins")
    for name, at, za, sel, ang, (fa, fb) in (("Hinge_A", a, za1, [k for k, y in enumerate(ys) if y < a - band], -180.0, (f0, f1)),
                                             ("Hinge_B", b, za2, [k for k, y in enumerate(ys) if y > b + band], 180.0, (f2, f3))):
        e = bpy.data.objects.new(name, None)
        coll.objects.link(e)
        e.location = (0.0, at, za)
        e.rotation_euler = (0.0, 0.0, 0.0)
        e.keyframe_insert("rotation_euler", index=0, frame=fa)
        e.rotation_euler = (math.radians(ang), 0.0, 0.0)
        e.keyframe_insert("rotation_euler", index=0, frame=fb)
        bpy.context.view_layer.update()
        h = ob.modifiers.new(name, "HOOK")
        h.object = e
        h.vertex_indices_set(sel)
        h.center = e.location
        h.matrix_inverse = Matrix.Translation(e.location).inverted()
        pin.add(sel, 1.0, "REPLACE")
    cfg["fold_lines_y_m"] = [round(a, 4), round(b, 4)]
    cfg["hinge_heights_m"] = [round(za1, 4), round(za2, 4)]
    return pin.name


def run(state, out_dir=CACHE, preview=False, log=print):
    cfg = dict(COMMON)
    cfg.update(STATES[state])
    clear()
    scene = bpy.context.scene
    scene.gravity = (0.0, 0.0, cfg["gravity"])
    scene.frame_start, scene.frame_end = 1, cfg["frames"]
    scene.render.fps = 24
    coll = scene.collection
    pat = PT.Pattern(split_zip=cfg["split"])
    ob = pat.mesh("BagSim", coll)
    log(f"{state}: pattern {pat.n} vertices, {len(pat.faces)} faces")
    # shape keys: Basis = start, Rest = the cloth's rest shape (the nominal sewn bag; for the fold, the pressed bag)
    ob.shape_key_add(name="Basis")
    rest = ob.shape_key_add(name="Rest", from_mix=False)
    vs = start_shape(pat, state, cfg)
    rest_vs = pat.verts
    if state == "fold":
        vs = fold_start(pat, out_dir, cfg)
        rest_vs = vs
    basis = ob.data.shape_keys.key_blocks["Basis"]
    for k, v in enumerate(vs):
        basis.data[k].co = v
        ob.data.vertices[k].co = v
    for k, v in enumerate(rest_vs):
        rest.data[k].co = v
    # the webbing harness is sewn through the shell: the bands are a stiffer part of the same cloth
    web = ob.vertex_groups.new(name="Webbing")
    wv = [k for k, (kind, s, y) in enumerate(pat.pat) if kind == "tube" and abs(abs(y) - PT.HARNESS_Y) <= 0.020 and
          min(s % PT.P, PT.P - s % PT.P) >= 0.14]
    web.add(wv, 1.0, "REPLACE")
    pin = None
    if state == "open":
        pin = open_pins(ob, pat, cfg)
    if state == "fold":
        pin = fold_hinges(ob, pat, vs, cfg, coll)    # floor
    bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    collider(floor, 0.001, 20.0)
    extra = []
    if state == "full":
        # the take is packed in: the proxies grow from 86 percent (about the bag's centre) to full size by frame 40
        k0, fr = cfg["grow"]
        c = Vector((0.0, 0.0, PT.H / 2 + PT.FLOOR_GAP))
        for i, b in enumerate(PT.loot_boxes()):
            o = collider(box_obj(f"Loot_{i}", b["half"], b["matrix"], coll), 0.001, 2.0)
            loc = b["matrix"].translation.copy()
            for f, k in ((1, k0), (fr, 1.0)):
                o.location = c + (loc - c) * k
                o.scale = (k, k, k)
                o.keyframe_insert("location", frame=f)
                o.keyframe_insert("scale", frame=f)
            extra.append(o)
    if state == "open":
        # a low block in the base (about the cash box and a watch box) gives the bag a floor and some wall
        px, py, pz = cfg["proxy"]
        extra.append(collider(box_obj("Proxy", (px / 2, py / 2, pz / 2), Matrix.Translation((0, 0, PT.FLOOR_GAP + 0.004 + pz / 2)),
                                      coll), 0.001, 5.0))
    if state == "flat":
        z0, z1, fr = cfg["plate"]
        plate = collider(box_obj("Plate", (0.75, 0.75, 0.01), Matrix.Translation((0, 0, z0 + 0.01)), coll), 0.001, 30.0)
        plate.location.z = z0 + 0.01
        plate.keyframe_insert("location", index=2, frame=1)
        plate.location.z = z1 + 0.01
        plate.keyframe_insert("location", index=2, frame=fr)
        for fc in plate.animation_data.action.fcurves if hasattr(plate.animation_data.action, "fcurves") else []:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        extra.append(plate)
    mod = ob.modifiers.new("Cloth", "CLOTH")
    st = mod.settings
    st.quality = cfg["quality"]
    st.mass = cfg["mass"]
    st.air_damping = cfg["air_damping"]
    st.time_scale = cfg["time_scale"]
    st.tension_stiffness = cfg["tension_stiffness"]
    st.compression_stiffness = cfg["compression_stiffness"]
    st.shear_stiffness = cfg["shear_stiffness"]
    st.bending_stiffness = cfg["bending_stiffness"]
    st.tension_damping = cfg["tension_damping"]
    st.compression_damping = cfg["compression_damping"]
    st.shear_damping = cfg["shear_damping"]
    st.bending_damping = cfg["bending_damping"]
    st.rest_shape_key = rest
    st.shrink_min = cfg["shrink"]
    st.vertex_group_bending = "Webbing"
    st.bending_stiffness_max = cfg["webbing_bending_max"]
    if pin is not None:
        st.vertex_group_mass = pin
        st.pin_stiffness = cfg["pin_stiffness"]
    st.use_pressure = cfg["pressure"]
    if cfg["pressure"]:
        st.uniform_pressure_force = cfg["pressure_force"]
    cs = mod.collision_settings
    cs.use_collision = True
    cs.distance_min = cfg["collision_distance"]
    cs.collision_quality = cfg["collision_quality"]
    cs.use_self_collision = cfg["self_collision"]
    cs.self_distance_min = cfg["self_distance"]
    cs.self_friction = cfg["self_friction"]
    mod.point_cache.frame_start = 1
    mod.point_cache.frame_end = cfg["frames"]
    t0 = time.time()
    for f in range(1, cfg["frames"] + 1):
        scene.frame_set(f)
        if f % 10 == 0:
            log(f"{state}: frame {f}/{cfg['frames']} {time.time() - t0:.0f} s")
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.array([tuple(v.co) for v in me.vertices], dtype=np.float64)
    ev.to_mesh_clear()
    os.makedirs(out_dir, exist_ok=True)
    meta = dict(state=state, settings=cfg, blender=bpy.app.version_string, vertices=pat.n, faces=len(pat.faces),
                seconds=round(time.time() - t0, 1), units="Blender cloth units (stiffness per spring, mass per vertex kg)")
    np.savez_compressed(os.path.join(out_dir, f"{state}.npz"), co=co)
    with open(os.path.join(out_dir, f"{state}.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
    mn, mx = co.min(axis=0), co.max(axis=0)
    log(f"{state}: done in {meta['seconds']} s, bounds {np.round(mn, 4)} .. {np.round(mx, 4)}, nan {np.isnan(co).any()}")
    if preview:
        render_preview(ob, co, state, out_dir, extra)
    return co, meta


def render_preview(ob, co, state, out_dir, extra):
    """Quick look for the builder (not review output): the simulated shell in clay from four sides."""
    ob.modifiers.clear()
    ob.shape_key_clear()
    for k, c in enumerate(co):
        ob.data.vertices[k].co = c
    ob.data.update()
    for p in ob.data.polygons:
        p.use_smooth = True
    for e in extra:
        e.hide_render = state != "full" or True
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.device = "GPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scene.render.resolution_x, scene.render.resolution_y = 960, 640
    scene.view_settings.view_transform = "AgX"
    mat = bpy.data.materials.new("Clay")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.35, 0.36, 0.38, 1)
    ob.data.materials.append(mat)
    w = bpy.data.worlds.new("W")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    c = Vector(tuple((co.min(axis=0) + co.max(axis=0)) / 2))
    for tag, d in (("34", (1.0, -1.3, 0.9)), ("end", (0.02, -1.0, 0.25)), ("side", (1.0, 0.02, 0.25)), ("top", (0.01, -0.05, 1.0))):
        dv = Vector(d).normalized()
        cam.location = c + dv * 1.9
        cam.rotation_euler = (-dv).to_track_quat("-Z", "Y").to_euler()
        cam.data.angle = math.radians(35)
        scene.render.filepath = os.path.join(out_dir, f"preview_{state}_{tag}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    state = argv[argv.index("--state") + 1]
    out = argv[argv.index("--out") + 1] if "--out" in argv else CACHE
    if "--frames" in argv:
        STATES[state]["frames"] = int(argv[argv.index("--frames") + 1])
    for a in argv:
        if a.startswith("PT."):            # pattern overrides for tuning runs: PT.L=0.68
            k, v = a[3:].split("=", 1)
            setattr(PT, k, float(v))
            PT.P = 2 * PT.half_perimeter()
            continue
        if "=" in a:                       # tuning overrides: key=value
            k, v = a.split("=", 1)
            d = COMMON if k in COMMON else STATES[state]
            d[k] = (v == "True") if isinstance(d.get(k), bool) else type(d.get(k, 0.0))(v)
    if "--tag" in argv:
        out = os.path.join(out, argv[argv.index("--tag") + 1])
        os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out if os.path.isdir(out) else REPO, f"sim_{state}.log"), "w", encoding="utf-8") if os.path.isdir(out) else None

    def log(m):
        print(m, flush=True)
        if logf:
            logf.write(m + "\n")
            logf.flush()

    run(state, out, preview="--preview" in argv, log=log)