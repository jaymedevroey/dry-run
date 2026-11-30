"""Batch 27, L1 west far bank (LEVEL_L1 12.1): corner warehouse B20, hoist warehouse B21 (O62), humpback bridge B22
(O58) with its lamp, yard wall P78, tree row P81 with bank and undergrowth, narrowboat P83, wall lamps P84 (four on
these buildings), towpath G19, and K13 beyond the bridge (canal end, hillside, trees, two houses).

    blender.exe --background --factory-startup --python Art/Blender/Batch27_L1_FarBankWest/build.py -- --round 1
    options: --no-render, --views name,name

Writes Art/Export/Batch27_L1_FarBankWest/SM_L1_FarBankWest_*.fbx and placement.json, and the review round to
Builds/art-review/Batch27_L1_FarBankWest/round<N>/ (renders, closed-view ray check, metrics).
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as EX       # noqa: E402
import mats as MT                      # noqa: E402
import models as MD                    # noqa: E402

BATCH = "Batch27_L1_FarBankWest"
EXPORT = os.path.join(REPO, "Art", "Export", BATCH)
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
MINE = {"B20", "B21", "B22", "O58", "O62", "P78", "P81", "P83", "G19", "K13"}
LOG = []


def log(s):
    line = f"[{time.strftime('%H:%M:%S')}] {s}"
    print(line, flush=True)
    LOG.append(line)


def B(p):
    """level (x, y, z) to Blender (x, y, z)."""
    return Vector((p[0], p[2], p[1]))


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


# ---------------------------------------------------------------- models and placements

def build_models():
    ms = {}
    for f in (MD.b20, MD.b21, MD.b22, MD.b22_lamp, MD.p78, MD.p84_lamp, MD.p83, MD.g19, MD.p81_bank,
              MD.p81_undergrowth, MD.tree_low, MD.k13_hillside, MD.k13_canal_end, MD.k13_house):
        m = f()
        ms[m.name] = m
    for k in MD.TREE_SPECS:
        m = MD.tree_model(k)
        ms[m.name] = m
    return ms


def placements():
    Z = MD.ZONE
    P = []
    for n, ids in (("B20_CornerWarehouse", "B20"), ("B21_HoistWarehouse", "B21"), ("B22_HumpbackBridge", "B22"),
                   ("P78_YardWall", "P78"), ("G19_Towpath", "G19"), ("P81_Bank", "P81"),
                   ("P81_Undergrowth", "P81"), ("K13_Hillside", "K13"), ("K13_CanalEnd", "K13")):
        P.append(MD.Placed(Z + n, ids, None))
    P.append(MD.Placed(Z + "B22_Lamp", "B22", MD.bridge_lamp_pos(), 0.0, 1.0, "lamp on the bridge parapet, lit"))
    P.append(MD.Placed(Z + "P83_Narrowboat", "P83", (-22.8, -2.2, 7.0), 0.0, 1.0, "bow south, cabin windows lit"))
    lamps = [((-20.6, 1.4, -29.5), 180.0, "B20 canal face (north)"), ((-26.5, 1.4, -23.75), 270.0, "B20 canal face (east)"),
             ((-26.5, 1.4, -7.6), 270.0, "B21 by the south loading door"), ((-26.5, 1.4, 9.15), 270.0, "B21 by the north loading door")]
    for pos, yaw, note in lamps:
        P.append(MD.Placed(Z + "P84_WallLamp", "P84", pos, yaw, 1.0, note + ", lit"))
    for x, z, key, yaw, s in MD.P81_TREES:
        P.append(MD.Placed(Z + "P81_Tree_" + key, "P81", (x, MD.bank_h(x, z), z), float(yaw), s))
    for i, (x, z, s) in enumerate(MD.K13_TREES):
        P.append(MD.Placed(Z + "K13_TreeLow", "K13", (x, MD.hill_h(x, z), z), float((i * 67) % 360), s))
    for i, (x, z, s) in enumerate(MD.BACK_BELT):
        P.append(MD.Placed(Z + "K13_TreeLow", "P81", (x, MD.bank_h(x, z), z), float((i * 131) % 360), s,
                           "back belt behind the tree row"))
    for x, z, yaw in MD.K13_HOUSES:
        P.append(MD.Placed(Z + "K13_House", "K13", (x, MD.hill_h(x, z), z), yaw, 1.0, "roof among the trees"))
    return P


def instance(model_obj, pl, c):
    o = bpy.data.objects.new(model_obj.name + "@" + pl.id, model_obj.data)
    c.objects.link(o)
    o.location = B(pl.pos)
    o.rotation_euler = (0.0, 0.0, math.radians(-pl.yaw))
    o.scale = (pl.scale,) * 3
    return o


def local_to_world(pl, p):
    phi = math.radians(-pl.yaw)
    x, y, z = p[0] * pl.scale, p[1] * pl.scale, p[2] * pl.scale
    xr, yr = x * math.cos(phi) - y * math.sin(phi), x * math.sin(phi) + y * math.cos(phi)
    b = B(pl.pos)
    return Vector((b.x + xr, b.y + yr, b.z + z))

# ---------------------------------------------------------------- review context (grey-box of the rest of L1)

def _mesh_obj(name, bm, mat, c):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(mat)
    c.objects.link(o)
    return o


def _box_bm(bm, mn, mx):
    vs = [bm.verts.new(v) for v in ((mn[0], mn[1], mn[2]), (mx[0], mn[1], mn[2]), (mx[0], mx[1], mn[2]), (mn[0], mx[1], mn[2]),
                                    (mn[0], mn[1], mx[2]), (mx[0], mn[1], mx[2]), (mx[0], mx[1], mx[2]), (mn[0], mx[1], mx[2]))]
    for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (3, 0, 4, 7), (1, 2, 6, 5)):
        bm.faces.new([vs[i] for i in idx])


def _yaw_box(bm, pos, size, yaw):
    t = math.radians(yaw)
    c, s = math.cos(t), math.sin(t)
    hx, hz = size[0] / 2, size[2] / 2
    fp = [(pos[0] + x * c + z * s, pos[2] - x * s + z * c) for x, z in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
    lo = [bm.verts.new((p[0], p[1], pos[1])) for p in fp]
    hi = [bm.verts.new((p[0], p[1], pos[1] + size[1])) for p in fp]
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(hi)
    bm.faces.new(list(reversed(lo)))


def _contains(pos, size, yaw, pts):
    t = math.radians(yaw)
    c, s = math.cos(t), math.sin(t)
    for p in pts:
        dx, dz = p[0] - pos[0], p[2] - pos[2]
        lx, lz = dx * c - dz * s, dx * s + dz * c
        if abs(lx) <= size[0] / 2 + 0.3 and abs(lz) <= size[2] / 2 + 0.3 and pos[1] - 0.3 <= p[1] <= pos[1] + size[1] + 0.3:
            return True
    return False


def context(mats, keep_out):
    J = json.load(open(BLOCK, encoding="utf-8"))
    c = coll("Context")
    M = {"bld": MT.simple("CTX_Building", "#6E5248", 0.8), "roof": MT.simple("CTX_Roof", "#45484E", 0.6),
         "pave": MT.simple("CTX_Paving", "#6D6A65", 0.35), "road": MT.simple("CTX_Road", "#38393B", 0.3),
         "works": MT.simple("CTX_Works", "#5E5346", 0.8), "prop": MT.simple("CTX_Prop", "#58595B", 0.6),
         "quay": mats["Stone_Quay"], "water": mats["Water_Canal"], "iron": mats["Cast_Iron_Black"]}
    for g in J["ground"]:
        if g["id"] in MINE:
            continue
        bm = bmesh.new()
        pts = g["polygon"]
        clean = []
        for p in pts:
            if not clean or (abs(clean[-1][0] - p[0]) + abs(clean[-1][1] - p[1])) > 1e-4:
                clean.append(p)
        if abs(clean[0][0] - clean[-1][0]) + abs(clean[0][1] - clean[-1][1]) < 1e-4:
            clean.pop()
        vs = [bm.verts.new((p[0], p[1], g.get("y", 0.0))) for p in clean]
        try:
            f = bm.faces.new(vs)
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
        except ValueError:
            bm.free()
            continue
        kind = g.get("kind", "")
        mat = M["water"] if kind == "water" else M["road"] if kind == "road" else M["works"] if kind == "works" else M["pave"]
        _mesh_obj("CTX_" + g["id"], bm, mat, c)
    bm = bmesh.new()
    _box_bm(bm, (-11.5, -15.6, -2.7), (-11.2, 50.0, 0.0))
    _box_bm(bm, (-11.2, -15.6, -2.7), (15.14, -15.3, 0.0))
    _box_bm(bm, (-24.0, -27.3, -2.7), (15.14, -27.0, -1.45))   # far quay of the south arm (south-bank zone)
    _mesh_obj("CTX_QuayWalls", bm, M["quay"], c)
    bm = bmesh.new()
    z = -15.4
    while z < 17.5:
        _box_bm(bm, (-11.05, z - 0.03, 0.0), (-10.99, z + 0.03, 1.1))
        z += 2.0
    _box_bm(bm, (-11.05, -15.4, 1.05), (-10.99, 17.5, 1.1))
    _box_bm(bm, (-11.05, -15.4, 0.55), (-10.99, 17.5, 0.58))
    x = -11.0
    while x < 15.0:
        _box_bm(bm, (x - 0.03, -15.45, 0.0), (x + 0.03, -15.39, 1.1))
        x += 2.0
    _box_bm(bm, (-11.0, -15.45, 1.05), (15.0, -15.39, 1.1))
    _mesh_obj("CTX_Railing", bm, M["iron"], c)
    for b in J["buildings"]:
        if b["id"] in MINE:
            continue
        fp = b["footprint"]
        base = b.get("base_y", 0.0) or 0.0
        eaves = b.get("eaves", 6.0)
        ridge = b.get("ridge", eaves)
        bm = bmesh.new()
        lo = [bm.verts.new((p[0], p[1], base)) for p in fp]
        hi = [bm.verts.new((p[0], p[1], eaves)) for p in fp]
        for i in range(len(fp)):
            j = (i + 1) % len(fp)
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        try:
            bm.faces.new(hi)
            bm.faces.new(list(reversed(lo)))
        except ValueError:
            pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        _mesh_obj("CTX_" + b["id"], bm, M["bld"], c)
        rl = (b.get("roof") or {}).get("ridge") if isinstance(b.get("roof"), dict) else None
        if ridge > eaves + 0.05:
            bm = bmesh.new()
            pts = [bm.verts.new((p[0], p[1], eaves)) for p in fp]
            if rl and len(rl) == 2:
                pts += [bm.verts.new((rl[0][0], rl[0][1], ridge)), bm.verts.new((rl[1][0], rl[1][1], ridge))]
            else:
                cx = sum(p[0] for p in fp) / len(fp)
                cy = sum(p[1] for p in fp) / len(fp)
                pts.append(bm.verts.new((cx, cy, ridge)))
            bmesh.ops.convex_hull(bm, input=pts)
            _mesh_obj("CTX_" + b["id"] + "_roof", bm, M["roof"], c)
    for key in ("props", "vehicles", "backdrop"):
        for p in J.get(key, []):
            if p.get("id") in MINE or "pos" not in p or "size" not in p:
                continue
            if p.get("id") in ("P84",):
                continue
            pos, size, yaw = p["pos"], p["size"], p.get("yaw", 0) or 0
            if len(pos) < 3 or len(size) < 3:
                continue
            if _contains(pos, size, yaw, keep_out):
                continue
            bm = bmesh.new()
            _yaw_box(bm, (pos[0], pos[1], pos[2]), size, yaw)
            # level (x, y, z) -> Blender (x, z, y): the helper wrote (x, z) in plan, y as height
            _mesh_obj("CTX_" + p.get("id", key), bm, M["prop"], c)
    return c

# ---------------------------------------------------------------- light, cameras, renders

VIEWS = {
    # name: eye (level), yaw (0 north, 90 east), pitch (+ looks down), horizontal fov
    "shelter_W":   ((-10.1, 1.65, -7.5), 270.0, 0.0, 75.0),
    "terrace_NW":  ((-2.6, 1.65, 9.5), -19.4, 0.0, 60.0),
    "bend_SW":     ((-10.8, 1.65, -14.8), 227.0, -3.0, 75.0),
    "jeweller5_W": ((-0.3, 5.0, -0.3), 270.0, 6.0, 75.0),
    "viewC":       ((-8.8, 1.65, -9.5), -6.0, 0.0, 72.0),
    "quayN_5m":    ((-10.6, 5.0, 4.0), 300.0, 4.0, 80.0),
    "yardgap_5m_W": ((-8.0, 5.0, -14.0), 265.0, 2.0, 60.0),
}
NIGHT_VIEWS = ("viewC", "shelter_W", "terrace_NW", "bend_SW")


def setup_render(scene, w=1280, h=720, samples=40):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                scene.cycles.device = "GPU"
                break
        except Exception:
            continue
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    for vt in ("AgX", "Filmic", "Standard"):
        try:
            scene.view_settings.view_transform = vt
            break
        except Exception:
            continue
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90


def world(scene, colour, strength, horizon=None):
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    from drylib.materials import hex_lin
    bg.inputs["Strength"].default_value = strength
    if horizon is None:
        bg.inputs["Color"].default_value = hex_lin(colour)
        return
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.5
    r.color_ramp.elements[0].color = hex_lin(horizon)
    r.color_ramp.elements[1].position = 0.75
    r.color_ramp.elements[1].color = hex_lin(colour)
    nt.links.new(sep.outputs["Z"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], bg.inputs["Color"])


def lights(scene, mode, lamp_pts):
    c = coll("Lights")
    for o in list(c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    from drylib.materials import hex_lin
    if mode == "day":
        world(scene, "#8D939C", 1.6, horizon="#B8B4AE")
        d = bpy.data.lights.new("Sun", "SUN")
        d.energy = 1.2
        d.angle = math.radians(25)
        d.color = hex_lin("#FFE9D2")[:3]
        o = bpy.data.objects.new("Sun", d)
        c.objects.link(o)
        o.rotation_euler = (math.radians(70), 0.0, math.radians(-110))
        scene.view_settings.exposure = 0.0
    else:
        world(scene, "#1A2030", 0.06)
        for i, p in enumerate(lamp_pts):
            d = bpy.data.lights.new(f"Lamp{i}", "POINT")
            d.energy = 60.0
            d.shadow_soft_size = 0.1
            d.color = hex_lin("#FFC98A")[:3]
            o = bpy.data.objects.new(f"Lamp{i}", d)
            c.objects.link(o)
            o.location = p
        for i, p in enumerate(((-10.8, 4.0, 0.1), (-9.5, 4.0, 14.5), (-10.8, 4.0, -13.0))):
            d = bpy.data.lights.new(f"Street{i}", "POINT")
            d.energy = 250.0
            d.shadow_soft_size = 0.15
            d.color = hex_lin("#FFD7A8")[:3]
            o = bpy.data.objects.new(f"Street{i}", d)
            c.objects.link(o)
            o.location = B(p)
        scene.view_settings.exposure = 1.6


def camera(scene, eye, yaw, pitch, fov):
    cam = bpy.data.objects.get("Cam")
    if cam is None:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        scene.collection.objects.link(cam)
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.angle = math.radians(fov)
    cam.data.clip_start = 0.05
    cam.data.clip_end = 600
    cam.location = B(eye)
    y, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), -math.sin(p)))
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    return cam


def concept_camera(scene):
    J = json.load(open(BLOCK, encoding="utf-8"))["camera"]
    cam = camera(scene, J["pos"], J["yaw_deg"], J["pitch_deg"], 30)
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36.0
    cam.data.lens = J["focal_px"] / J["width"] * 36.0
    return cam


def render(scene, path):
    scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    log(f"  render {os.path.basename(path)} {time.time() - t:.1f}s")


# ---------------------------------------------------------------- closed-view check

def ray_check(out_dir):
    """From the Canal Side quay walkway at 1.65 m and 5 m: every ray between 14 deg down and level, on every bearing
    from south through west to north-north-east, must hit geometry within 600 m (no sky, no edge of the world)."""
    scene = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [(x, h, z) for x in (-11.0, -10.0, -8.0) for z in (-15.0, -11.0, -7.0, -3.0, 1.0, 5.0, 9.0, 13.0, 17.0)
           for h in (1.65, 5.0)]
    lines = []
    total = 0
    worst = {}
    for p in pts:
        o = B(p)
        esc = []
        for b in range(180, 382, 2):
            yb = math.radians(b % 360)
            for k in range(0, 33):
                e = math.radians(-14.0 + 0.5 * k)
                d = Vector((math.sin(yb) * math.cos(e), math.cos(yb) * math.cos(e), math.sin(e)))
                hit = scene.ray_cast(dg, o, d, distance=600.0)
                if not hit[0]:
                    esc.append((b % 360, round(-14.0 + 0.5 * k, 1)))
        total += len(esc)
        if esc:
            bs = sorted(set(e[0] for e in esc))
            lines.append(f"{p}: {len(esc)} escapes, bearings {bs[:40]}, lowest elevation {min(e[1] for e in esc)}")
            for bb in bs:
                worst[bb] = worst.get(bb, 0) + 1
        else:
            lines.append(f"{p}: closed")
    head = f"closed-view check: {len(pts)} points, bearings 180..20 every 2 deg, elevations -14..+2 every 0.5 deg: {total} escaping rays"
    with open(os.path.join(out_dir, "closed_view_check.txt"), "w") as f:
        f.write(head + "\n" + "\n".join(lines) + "\n")
    log(head)
    for l in lines:
        if "escapes" in l:
            log("  " + l)
    return total

# ---------------------------------------------------------------- main

def r4(v):
    return [round(float(x), 4) for x in v]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only_views = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    os.makedirs(EXPORT, exist_ok=True)
    clear()
    scene = bpy.context.scene
    mats = MT.build_all(uv_scale=2.0)
    log("materials built")
    ms = build_models()
    cm = coll("Models")
    metrics = {}
    for name, m in ms.items():
        bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=0.0002)
        obj = EX.finish(m, cm, mats)
        path = EX.export_fbx(m, EXPORT)
        tris = EX.triangles(obj)
        vs = [v.co for v in obj.data.vertices]
        mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
        metrics[name] = {"ids": m.ids, "kind": m.kind, "triangles": tris, "material_slots": list(m.slots),
                         "bounds_level_local": {"min": r4((mn.x, mn.z, mn.y)), "max": r4((mx.x, mx.z, mx.y))},
                         "open_edges": m.open_edges, "degenerate_faces": m.degenerate_faces,
                         "fbx": os.path.relpath(path, REPO).replace("\\", "/")}
        log(f"{name}: {tris} tris, slots {len(m.slots)}, open edges {m.open_edges}")
    cm.hide_render = True
    for o in cm.objects:
        o.hide_set(True)
        o.hide_render = True
    P = placements()
    cp = coll("Placed")
    lamp_pts = []
    zone_tris = 0
    rows = []
    for pl in P:
        m = ms[pl.model]
        if pl.pos is None:
            pl.pos = m.pivot
        instance(m.obj, pl, cp)
        zone_tris += metrics[pl.model]["triangles"]
        if "P84" in pl.model:
            lamp_pts.append(local_to_world(pl, (0.0, -0.44, -0.2)))
        if "B22_Lamp" in pl.model:
            lamp_pts.append(local_to_world(pl, (0.0, 0.0, 3.2)))
        rows.append({"model": pl.model, "id": pl.id, "position": r4(pl.pos), "yaw": pl.yaw, "scale": pl.scale,
                     "solid": False, "note": pl.note})
    log(f"zone: {len(P)} instances, {zone_tris} triangles placed")
    slots = {}
    for name, spec in MT.SLOTS.items():
        if any(name in metrics[k]["material_slots"] for k in metrics):
            slots[name] = {"albedo": spec[0], "metallic": spec[1], "smoothness": spec[2], "owner": spec[4],
                           "what": spec[5]}
    doc = {
        "batch": BATCH,
        "frame": "level coordinates (Unity): x east, y up, z north, metres; yaw in degrees about +y, 0 = model "
                 "front as authored; FBX per ART_PIPELINE 2 (Blender (x, y, z) = Unity (x, z, y))",
        "layer": "FarBank: no collision anywhere; the player never reaches the far bank (solid false on every row)",
        "emissive": "Emit_Window_Warm on the lit panes only (B20 one, B21 four, the boat's ten cabin windows, one in "
                    "a K13 house); Emit_Lamp_Warm on the lantern glass of the four P84 wall lamps and the bridge lamp",
        "instances": rows,
        "models": {k: {"triangles": v["triangles"], "ids": v["ids"], "fbx": v["fbx"]} for k, v in metrics.items()},
        "zone_triangles": zone_tris,
        "material_slots": slots,
    }
    with open(os.path.join(EXPORT, "placement.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=1)
    keep_out = [v[0] for v in VIEWS.values()] + [(x, 1.65, z) for x in (-11.0, -10.0) for z in range(-15, 18)]
    context(mats, keep_out)
    log("context built")
    ray_check(out)
    if not no_render:
        setup_render(scene)
        views = only_views or list(VIEWS)
        for mode in ("day", "night"):
            lights(scene, mode, lamp_pts)
            MT.set_emission(mats, 1.0 if mode == "day" else 2.0)
            for v in views:
                if mode == "night" and v not in NIGHT_VIEWS:
                    continue
                if v == "concept":
                    concept_camera(scene)
                    scene.render.resolution_x, scene.render.resolution_y = 1280, 724
                else:
                    camera(scene, *VIEWS[v])
                    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
                render(scene, os.path.join(out, f"{v}_{mode}.jpg"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"))
    with open(os.path.join(out, "build.log"), "w") as f:
        f.write("\n".join(LOG) + "\n")
    log("done")


main()