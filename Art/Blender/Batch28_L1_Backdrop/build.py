"""Batch 28, M6 art for level L1: the backdrop on the land side (K01 to K12, X09).

Everything behind and beyond the block that the player sees but never reaches, no collision: the backdrop ground out
to the haze, the back gardens and outbuildings behind the block (X09, K07, K08), the near row continuing Canal Side,
the terraced streets beyond (K09), trees (K02 to K06), the church (K01), the railway on its embankment (K10) and the
wooded horizon (K11). Sky (K12) is not modelled: its colours are reported for Unity's sky and fog.

    blender.exe --background --factory-startup --python Art/Blender/Batch28_L1_Backdrop/build.py -- --round 1
    options: --no-render, --views name,name (concept, concept_night, pano_*, look_*), --samples N
"""

import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

import bmesh                       # noqa: E402
import bpy                         # noqa: E402
from mathutils import Vector       # noqa: E402

import lib as L                    # noqa: E402
import parts as PT                 # noqa: E402
import world as W                  # noqa: E402
from drylib import render as R     # noqa: E402

BATCH = "Batch28_L1_Backdrop"
EXPORT = os.path.join(REPO, "Art", "Export", BATCH)
LOG = []


def log(msg):
    LOG.append(msg)
    print(msg, flush=True)


def nm(n):
    return f"SM_L1_Backdrop_{n}"


TREES_ROUND1 = {   # round 1 blob trees, no longer built: every tree is a Batch35 library model (W.tree_list)
    "Tree_Oak": ("K02", lambda m: PT.broadleaf(m, 2, 17.0, 22.0, 0.55, ["Foliage_Autumn", "Foliage_Autumn", "Foliage_Autumn_Yellow"],
                                               branches=6, extra_blobs=3, bare=0.3, subdiv=2)),
    "Tree_K04": ("K04", lambda m: PT.broadleaf(m, 4, 14.0, 14.0, 0.4, ["Foliage_Autumn_Rust", "Foliage_Autumn_Rust", "Foliage_Autumn"],
                                               branches=5, extra_blobs=2, bare=0.15, subdiv=2)),
    "Tree_K05": ("K05", lambda m: PT.broadleaf(m, 6, 14.0, 13.0, 0.38, ["Foliage_Autumn_Yellow", "Foliage_Autumn"],
                                               branches=5, extra_blobs=2, bare=0.1, subdiv=2)),
    "Tree_Rust": ("K09", lambda m: PT.broadleaf(m, 16, 12.0, 10.0, 0.32, ["Foliage_Autumn_Rust", "Foliage_Autumn"],
                                                branches=5, extra_blobs=1, twig_blobs=False)),
    "Tree_Yellow": ("K09", lambda m: PT.broadleaf(m, 18, 12.0, 10.0, 0.32, ["Foliage_Autumn_Yellow", "Foliage_Autumn"],
                                                  branches=5, extra_blobs=1, twig_blobs=False)),
    "Tree_Tall": ("K09", lambda m: PT.broadleaf(m, 20, 15.0, 11.0, 0.38, ["Foliage_Autumn", "Foliage_Green", "Foliage_Autumn_Yellow"],
                                                branches=5, extra_blobs=2, twig_blobs=False)),
    "Tree_Scrub": ("K06", lambda m: PT.broadleaf(m, 8, 10.0, 8.0, 0.25, ["Foliage_Green", "Foliage_Autumn_Yellow", "Foliage_Green"],
                                                 branches=4, extra_blobs=1, twig_blobs=False, subdiv=2)),
    "Tree_Belt": ("K06", lambda m: PT.broadleaf(m, 22, 13.0, 10.0, 0.32, ["Foliage_Autumn", "Foliage_Green", "Foliage_Autumn_Yellow"],
                                                branches=4, extra_blobs=1, twig_blobs=False, subdiv=2)),
    "Tree_Far": ("K09", lambda m: PT.broadleaf(m, 10, 10.0, 8.5, 0.27, ["Foliage_Autumn", "Foliage_Green"],
                                               branches=3, extra_blobs=1, twig_blobs=False)),
    "Tree_Bare": ("K03", lambda m: PT.bare_tree(m, 12, 15.0, 0.42)),
    "Bush_Ivy": ("K10", lambda m: PT.bush(m, 14, ["Foliage_Green", "Foliage_Green", "Foliage_Autumn"])),
}


def build_models():
    houses = W.terraces()
    trees = W.tree_list(houses) + W.hedge_list()
    lamps = W.lamp_list()
    log(f"layout: {len(houses)} terrace houses, {len(trees)} library trees, shrubs and hedges, {len(lamps)} lamps")
    M = {}

    def mk(name, ids, fn, *a, **kw):
        t0 = time.time()
        m = L.Mesh(nm(name), ids=ids, **kw)
        fn(m, *a)
        M[name] = m
        log(f"  {m.name}: {m.tri_count()} tris before triangulation ({time.time() - t0:.1f} s)")
        return m

    mk("Terrain", ["K11", "K09", "X09"], PT.terrain, role="backdrop ground out to the haze")
    mk("Embankment", ["K10"], PT.embankment, role="earth bank under the tracks, boundary wall of the back lane")
    mk("EmbankmentCover", ["K10"], PT.embankment_cover, role="continuous ivy and bramble carpet on both slopes")
    mk("Railway", ["K10"], lambda m: PT.track(m, 10.0, PT.EMB_S[1]), role="ballast, sleepers, rails, wires, fence")
    mk("Railway_Viaduct", ["K10"], lambda m: PT.track(m, W.S_MIN, 10.0, fence=False),
       role="the same over the viaduct (B15): drop it if B15 carries its own track")
    mk("Streets", ["K09", "X09"], PT.streets, role="Canal Side north, the terraced streets, the back lane, canal head wall")
    lit = L.Mesh(nm("LitWindows"), ids=["K09", "X09"], night_only=True, role="lit windows, night only")
    M["LitWindows"] = lit
    t = mk("Terraces", ["K09"], lambda m: M.__setitem__("_recs", PT.far_houses(m, houses, lit)),
           role="the terraced streets beyond: silhouettes with correct roofs")
    mk("NearRow", ["K09", "X09"], lambda m: PT.near_row(m, lit), role="three houses continuing B12's row")
    mk("Backs", ["X09", "K07"], PT.backs, role="back gardens, outshots, walls, sheds, hedges")
    mk("Outbuilding", ["K08"], PT.outbuilding, role="brick outbuilding in the gardens")
    mk("Church", ["K01"], PT.church, role="church with spire")
    mk("Horizon", ["K11"], PT.horizon, role="wooded horizon, three bands")
    log(f"  {lit.name}: {lit.tri_count()} tris")
    inst = {}
    M["_lib"] = trees
    mk("StreetLamp", ["K09"], PT.lamp, role="street lamp instance")
    mk("OLE_Mast", ["K10"], PT.mast, role="overhead-line mast instance")
    mk("Signal", ["K10"], PT.signal, role="signal instance")
    for lp in lamps:
        inst.setdefault("StreetLamp", []).append(("K09", (lp["x"], lp["y"], lp["z"]), round(lp["yaw"], 1), 1.0))
    for s in PT.MAST_S:
        x, z = W.P(s, PT.MAST_T)
        inst.setdefault("OLE_Mast", []).append(("K10", (x, W.CREST_Y, z), round(W.heading_deg(s), 2), 1.0))
    for s, t in PT.SIGNALS:
        x, z = W.P(s, t)
        inst.setdefault("Signal", []).append(("K10", (x, W.CREST_Y, z), round(W.heading_deg(s), 2), 1.0))
    for key, rows in inst.items():
        M[key].instances = rows
    return M

# ---------------------------------------------------------------- export, placement, metrics

def export_all(M, mats):
    os.makedirs(EXPORT, exist_ok=True)
    coll = bpy.data.collections.new("Export")
    bpy.context.scene.collection.children.link(coll)
    recs = M.pop("_recs")
    lib_rows = M.pop("_lib")
    placement, metrics, total = [], {}, 0
    cat = json.load(open(os.path.join(REPO, "Art", "Export", W.LIB_BATCH, "catalogue.json"), encoding="utf-8"))
    tri = {}
    for c in cat["models"]:
        tri[c["model"]] = c["triangles"]
        tri[c["far_model"]] = c["far_triangles"]
    lib_count = {}
    for tr in lib_rows:
        placement.append(dict(model=tr["model"], id=tr["id"], batch=W.LIB_BATCH,
                              fbx=f"Art/Export/{W.LIB_BATCH}/{tr['model']}.fbx",
                              position=[round(tr["x"], 3), round(tr["y"], 3), round(tr["z"], 3)],
                              yaw=round(tr["yaw"], 1), scale=round(tr["scale"], 3), solid=False, night_only=False))
        lib_count[tr["model"]] = lib_count.get(tr["model"], 0) + 1
        total += tri[tr["model"]]
    for k, n in sorted(lib_count.items()):
        metrics[k] = dict(role="Batch35 library model placed by this batch", instances=n,
                          triangles=tri[k], triangles_placed=tri[k] * n, fbx=f"Art/Export/{W.LIB_BATCH}/{k}.fbx")
    for key, m in M.items():
        if not m.bm.faces:
            log(f"  {m.name}: empty, skipped")
            continue
        L.finish(m, coll, mats)
        if key == "Terraces":
            n = PT.fix_facade_uvs(m.obj, m, recs)
            log(f"  facade UVs set per house on {n} faces")
        path = L.EX.export_fbx(m, EXPORT)
        tris = L.EX.triangles(m.obj)
        rows = m.instances
        total += tris * len(rows)
        vs = [v.co for v in m.obj.data.vertices]
        mn = [min(v[i] for v in vs) for i in range(3)]
        mx = [max(v[i] for v in vs) for i in range(3)]
        metrics[m.name] = dict(role=m.role, ids=m.ids, triangles=tris, instances=len(rows),
                               triangles_placed=tris * len(rows), material_slots=list(m.slots),
                               size_unity=[round(mx[0] - mn[0], 2), round(mx[2] - mn[2], 2), round(mx[1] - mn[1], 2)],
                               pivot="plan centre of the bounds on their base" if m.recentre else "authored origin (trunk foot, post foot, mast foot)",
                               open_edges=m.open_edges, degenerate_faces=m.degenerate_faces,
                               night_only=m.night_only, fbx=os.path.relpath(path, REPO).replace("\\", "/"))
        for kid, pos, yaw, sc in rows:
            placement.append(dict(model=m.name, id=kid, position=[round(p, 3) for p in pos], yaw=yaw, scale=sc,
                                  solid=False, night_only=m.night_only))
    doc = dict(
        batch=BATCH, zone="Backdrop (land side): K01 to K12, X09",
        frame="level coordinates of docs/level/L1_block.json: x east, y up, z north, metres; yaw about +y (0 along +z, 90 along +x)",
        collision="none: the backdrop is seen, never reached (LEVEL_L1 12)",
        notes=["Rows with a 'batch' field are Batch35 library trees, shrubs and hedges placed as they stand (no swap): "
               "import the FBX named in 'fbx'; near models within 60 m of the block, _Far models beyond",
               "SM_L1_Backdrop_LitWindows is night only: enable it with the night lighting, hide it by day",
               "Emit_Signal_* are lit day and night; Emit_Window_Warm and Emit_Lamp_Warm only at night",
               "SM_L1_Backdrop_Railway_Viaduct carries the track over the viaduct (B15): drop it if B15's model has its own",
               "the ground falls away north-east of the railway (to -48 m, 700 m from the concept camera): Unity's "
               "fog should be at full strength by 600 m, and the sky's ground colour equal to its horizon colour"],
        instances=placement)
    with open(os.path.join(EXPORT, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    with open(os.path.join(EXPORT, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(batch=BATCH, triangles_total_placed=total, budget=200000, slots={k: v for k, v in L.SLOTS.items()},
                       models=metrics), fh, indent=1)
    log(f"exported {len(metrics)} models, {len(placement)} placements, {total} triangles placed (budget 200000)")
    return coll


# ---------------------------------------------------------------- review scene

def place(coll, M):
    """instances of every model at its placements (merged pieces at their pivot)"""
    scene_coll = bpy.data.collections.new("Placed")
    bpy.context.scene.collection.children.link(scene_coll)
    for key, m in M.items():
        if m.obj is None:
            continue
        for i, (kid, pos, yaw, sc) in enumerate(m.instances):
            o = bpy.data.objects.new(f"{m.name}.{i:03d}", m.obj.data)
            o.location = L.B(pos)
            o.rotation_euler = (0.0, 0.0, -math.radians(yaw))
            o.scale = (sc, sc, sc)
            scene_coll.objects.link(o)
            if m.night_only:
                o["night_only"] = True
    coll.hide_render = True
    for o in coll.objects:
        o.hide_render = True
    bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
    return scene_coll


def context(mode):
    """the level's own buildings and ground as plain volumes (occluders), and the neighbouring zones' backdrop"""
    me = bpy.data.meshes.new("Context")
    bm = bmesh.new()
    cm = {k: L.context_material(f"CTX_{k}_{mode}", c, mode) for k, c in
          (("wall", "#9C958A"), ("roof", "#5A5C60"), ("ground", "#6E6A63"), ("water", "#2C3133"), ("works", "#6A5D4C"),
           ("far", "#7E776C"), ("trees", "#4A5040"))}
    keys = list(cm)
    for k in keys:
        me.materials.append(cm[k])

    def poly(pts, y, mat):
        vs = [bm.verts.new(L.B((p[0], y, p[1]))) for p in pts]
        f = bm.faces.new(vs)
        f.material_index = keys.index(mat)
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()

    def prism(fp, y0, y1, mat, roof=None):
        lo = [bm.verts.new(L.B((p[0], y0, p[1]))) for p in fp]
        hi = [bm.verts.new(L.B((p[0], y1, p[1]))) for p in fp]
        n = len(fp)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = keys.index(mat)
        if roof is None:
            bm.faces.new(hi).material_index = keys.index(mat)
        else:
            pts = [L.B((p[0], y1, p[1])) for p in fp] + [L.B(r) for r in roof]
            vs = [bm.verts.new(p) for p in pts]
            res = bmesh.ops.convex_hull(bm, input=vs)
            for g in res["geom"]:
                if isinstance(g, bmesh.types.BMFace):
                    g.material_index = keys.index("roof")

    for b in W.BLOCK["buildings"]:
        fp = [tuple(p) for p in b["footprint"]]
        y0, ev, rg = b.get("base_y", 0.0), b["eaves"], b["ridge"]
        if b["id"] == "B15":
            prism(fp, -2.4, 6.6, "wall")
            continue
        roof = None
        if rg > ev + 0.05:
            r = b["roof"].get("ridge")
            if r:
                roof = [(r[0][0], rg, r[0][1]), (r[1][0], rg, r[1][1])]
            else:
                cx = sum(p[0] for p in fp) / len(fp)
                cz = sum(p[1] for p in fp) / len(fp)
                roof = [(cx, rg, cz)]
        prism(fp, y0 - 0.3, ev, "wall" if not b["id"] in ("B16", "B17", "B18", "B19", "B20", "B21", "B22") else "far", roof)
        for c in b["roof"].get("chimneys", []):
            x, z = c["pos"]
            sx, sz = c["size"][0] / 2, c["size"][2] / 2
            prism([(x - sx, z - sz), (x + sx, z - sz), (x + sx, z + sz), (x - sx, z + sz)], ev, c["top"], "wall")
    poly(W.PLAY, 0.0, "ground")
    poly(W.G14, -0.15, "works")
    poly([(-24.0, -27.0), (-11.2, -27.0), (-11.2, 58.0), (-24.0, 58.0)], -2.2, "water")
    poly([(-24.0, -27.0), (40.0, -27.0), (40.0, -15.6), (-24.0, -15.6)], -2.2, "water")
    poly([(-200.0, -60.0), (-24.0, -60.0), (-24.0, 58.0), (-200.0, 58.0)], -1.5, "far")
    poly([(-24.0, -120.0), (15.0, -120.0), (15.0, -27.0), (-24.0, -27.0)], -1.5, "far")
    prism([(26.0, -28.0), (30.0, -28.0), (30.0, 16.0), (26.0, 16.0)], -0.2, 6.0, "wall")             # K14
    prism([(40.0, -36.0), (44.0, -36.0), (44.0, -6.0), (40.0, -6.0)], -2.2, 9.0, "far")              # K15
    prism([(-65.0, 58.4), (-11.2, 58.4), (-11.2, 66.0), (-65.0, 66.0)], -0.2, 12.0, "trees")         # K13 (west half)
    prism([(-11.0, 17.4), (0.0, 17.4), (0.0, 17.6), (-11.0, 17.6)], 0.0, 1.0, "works")              # X01 water barriers (the mesh above is see-through)
    prism([(-1.0, 31.0), (2.0, 31.0), (2.0, 36.0), (-1.0, 36.0)], 0.0, 2.8, "works")                 # excavator
    bm.normal_update()
    bm.to_mesh(me)
    o = bpy.data.objects.new("Context", me)
    bpy.context.scene.collection.objects.link(o)
    return o

# ---------------------------------------------------------------- sky (K12, review only), cameras, views

SKY = {"zenith": "#A1A2A7", "upper": "#A9AAAE", "horizon": "#BDBCBE", "band_east": "#DCD2CB", "cloud_dark": "#8D8887",
       "haze_far": "#878789", "haze_mid": "#7A7A77"}
SKY_NIGHT = {"zenith": "#0B0D12", "horizon": "#1A1D24", "glow_east": "#2A2420"}


def world(mode):
    w = bpy.data.worlds.new("W_" + mode)
    bpy.context.scene.world = w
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
    fac = L._math(nt, "ADD", L._math(nt, "MULTIPLY", sep.outputs["Z"], 0.5), 0.5)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    if mode == "day":
        stops = [(0.40, "#5E5E5C"), (0.5, SKY["horizon"]), (0.54, "#B8B7B9"), (0.68, SKY["upper"]), (1.0, SKY["zenith"])]
    else:
        stops = [(0.40, "#08090B"), (0.5, SKY_NIGHT["horizon"]), (0.62, "#12151B"), (1.0, SKY_NIGHT["zenith"])]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], L.lin(stops[0][1])
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], L.lin(stops[-1][1])
    for p, c in stops[1:-1]:
        e = cr.elements.new(p)
        e.color = L.lin(c)
    nt.links.new(fac, ramp.inputs["Fac"])
    band = L._math(nt, "MULTIPLY", L._math(nt, "MULTIPLY", L._math(nt, "GREATER_THAN", sep.outputs["Z"], -0.01),
                                            L._math(nt, "SUBTRACT", 1.0, L._math(nt, "DIVIDE", sep.outputs["Z"], 0.16), clamp=True)),
                   L._math(nt, "MULTIPLY", sep.outputs["X"], 1.4, clamp=True))
    col = L._mix(nt, ramp.outputs["Color"], L.lin(SKY["band_east"] if mode == "day" else SKY_NIGHT["glow_east"]),
                 L._math(nt, "MULTIPLY", band, 0.75))
    nt.links.new(col, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def cam_basic(name):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.context.scene.collection.objects.link(cam)
    cam.data.clip_start = 0.05
    cam.data.clip_end = 2000.0
    bpy.context.scene.camera = cam
    return cam


def direction(yaw, pitch):
    """level yaw (0 north, 90 east) and pitch (positive down) to a Blender vector"""
    y, p = math.radians(yaw), math.radians(pitch)
    return L.B((math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)))


def cam_concept():
    c = W.BLOCK["camera"]
    cam = cam_basic("CAM_concept")
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.angle = 2 * math.atan(c["width"] / 2 / c["focal_px"])
    cam.location = L.B(c["pos"])
    R.look_at(cam, cam.location + direction(c["yaw_deg"], c["pitch_deg"]))
    return 1280, int(round(1280 * c["height"] / c["width"]))


def cam_persp(eye, yaw, pitch, vfov=60.0):
    cam = cam_basic("CAM_persp")
    cam.data.type = "PERSP"
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = math.radians(vfov)
    cam.location = L.B(eye)
    R.look_at(cam, cam.location + direction(yaw, pitch))
    return 1280, 720


def cam_pano(eye, yaw=0.0, lon=(-110.0, 110.0), lat=(-8.0, 32.0)):
    cam = cam_basic("CAM_pano")
    cam.data.type = "PANO"
    cam.data.panorama_type = "EQUIRECTANGULAR"
    cam.data.longitude_min, cam.data.longitude_max = math.radians(lon[0]), math.radians(lon[1])
    cam.data.latitude_min, cam.data.latitude_max = math.radians(lat[0]), math.radians(lat[1])
    cam.location = L.B(eye)
    R.look_at(cam, cam.location + direction(yaw, 0.0))
    w = 1280
    return w, int(round(w * (lat[1] - lat[0]) / (lon[1] - lon[0])))


EYES = {
    "E1_roadworks_barrier": (-6.0, 1.65, 16.6),
    "E2_cafe_terrace": (-2.5, 1.65, 7.9),
    "E3_yard_mouth": (8.9, 1.65, -0.6),
    "E4_beside_the_van": (11.0, 1.65, -3.0),
    "E5_quay_opposite_shop": (2.9, 1.65, -14.6),
    "E6_bus_shelter": (-9.7, 1.65, -5.2),
    "E7_quay_north_corner": (-10.4, 1.65, 16.8),
    "F1_fire_escape_landing": (11.7, 4.9, 5.4),
    "J1_office_window_O05": (-0.69, 4.85, 1.07),
    "J2_workshop_window_O07": (5.0, 4.85, -0.15),
    "X_overview": (-22.0, 30.0, -30.0),
}

LOOKS = {
    "look_E1_north": ("E1_roadworks_barrier", 8.0, -3.0),
    "look_E5_northeast": ("E5_quay_opposite_shop", 45.0, -9.0),
    "look_E2_north": ("E2_cafe_terrace", 2.0, -4.0),
    "look_F1_north": ("F1_fire_escape_landing", 20.0, -6.0),
    "look_J1_northwest": ("J1_office_window_O05", -45.0, -2.0),
    "look_E7_northeast": ("E7_quay_north_corner", 35.0, -4.0),
    "overview": ("X_overview", 28.0, 7.0),
}

# ---------------------------------------------------------------- self checks (closed view, grounding)

def checks(out, placed):
    """closed view: from every eye point, level rays at 0 and +0.5 degrees on bearings -110..+110 must hit something
    within 460 m (no gap to an empty horizon, no terrain edge); grounding: every placed instance has ground under it"""
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    res = {"closed_view": {}, "grounding": {}}
    for name, eye in EYES.items():
        if name.startswith("X_"):
            continue
        o = L.B(eye)
        miss, kinds = [], {}
        for b in range(-110, 111, 2):
            for el in (0.0, 0.5):
                hit, loc, nrm, idx, obj, mat = sc.ray_cast(dg, o, direction(b, -el), distance=460.0)
                if not hit:
                    miss.append((b, el))
                elif el == 0.0:
                    k = "level (context)" if obj.name == "Context" else obj.name.split(".")[0].replace("SM_L1_Backdrop_", "")
                    kinds[k] = kinds.get(k, 0) + 1
        res["closed_view"][name] = dict(rays=222, missed=miss, hit_by=kinds)
        log(f"  closed view {name}: {222 - len(miss)}/222 rays hit; level rays end on {kinds}")
    bad = []
    n = 0
    for o in placed.objects:
        base = o.name.split(".")[0]
        if base.endswith(("Terrain", "Embankment", "Railway", "Railway_Viaduct", "Streets", "Terraces", "NearRow", "Backs",
                          "Outbuilding", "Church", "Horizon", "LitWindows")):
            continue
        n += 1
        p0 = o.location + Vector((0.9, 0.0, 1.5))
        p = p0.copy()
        gap = None
        for _ in range(8):
            hit, loc, nrm, idx, obj, mat = sc.ray_cast(dg, p, Vector((0, 0, -1)), distance=4.0)
            if not hit:
                break
            if obj.original.name == o.name:
                p = loc + Vector((0, 0, -0.01))
                continue
            gap = (p0.z - loc.z) - 1.5
            break
        if gap is None or gap > 1.0 or gap < -1.2:
            bad.append((o.name, None if gap is None else round(gap, 2)))
    res["grounding"] = dict(instances=n, not_grounded=bad)
    log(f"  grounding: {n - len(bad)}/{n} instances have ground under them; off: {bad[:12]}")
    with open(os.path.join(out, "checks.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)

def set_mode(mode, mats_by_mode, ctx_by_mode, placed):
    swap = mats_by_mode[mode]
    for me in bpy.data.meshes:
        if me.name == "Context":
            for i, m in enumerate(me.materials):
                base = m.name.rsplit("_", 1)[0]
                me.materials[i] = ctx_by_mode[mode][base]
            continue
        for i, m in enumerate(me.materials):
            key = m.name.split("__")[0]
            if key in swap:
                me.materials[i] = swap[key]
    for o in placed.objects:
        if o.get("night_only"):
            o.hide_render = mode != "night"
    world(mode)
    sc = bpy.context.scene
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0 if mode == "day" else 0.4


def render_view(name, out, samples):
    sc = bpy.context.scene
    sc.cycles.samples = samples
    path = os.path.join(out, name + ".png")
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    log(f"  render {name}: {time.time() - t0:.1f} s")
    return path


def views_list():
    v = [("concept", "day"), ("concept_night", "night")]
    v += [("pano_" + k, "day") for k in EYES if not k.startswith("X_")]
    v += [(k, "day") for k in LOOKS]
    v += [("look_E1_north_night", "night"), ("look_E7_northeast_night", "night"), ("overview_night", "night")]
    return v


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    rnd = 1
    no_render = "--no-render" in argv
    only = None
    samples = 48
    for i, a in enumerate(argv):
        if a == "--round":
            rnd = int(argv[i + 1])
        if a == "--views":
            only = set(argv[i + 1].split(","))
        if a == "--samples":
            samples = int(argv[i + 1])
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{rnd}")
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.scale_length = 1.0
    mats = {"day": {k: L.build_material(k, v, "day") for k, v in L.SLOTS.items()}}
    M = build_models()
    coll = export_all(M, mats["day"])
    mats["night"] = {k: L.build_material(k + "__night", v, "night") for k, v in L.SLOTS.items()}
    with open(os.path.join(out, "build.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(LOG))
    if no_render:
        log(f"done in {time.time() - t0:.1f} s (no render)")
        return
    placed = place(coll, M)
    ctx_by_mode = {}
    for mode in ("day", "night"):
        ctx = context(mode)
        ctx_by_mode[mode] = {m.name.rsplit("_", 1)[0]: m for m in ctx.data.materials}
        if mode == "night":
            bpy.data.objects.remove(ctx)
    checks(out, placed)
    R.setup_cycles(sc, samples=samples, res=(1280, 720))
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.adaptive_threshold = 0.04
    mode_now = None
    for name, mode in views_list():
        if only and name not in only:
            continue
        if mode != mode_now:
            set_mode(mode, mats, ctx_by_mode, placed)
            mode_now = mode
        if name.startswith("concept"):
            res = cam_concept()
        elif name.startswith("pano_"):
            res = cam_pano(EYES[name[5:]])
        else:
            key = name.replace("_night", "")
            eye, yaw, pitch = LOOKS[key]
            res = cam_persp(EYES[eye], yaw, pitch)
        sc.render.resolution_x, sc.render.resolution_y = res
        render_view(name, out, samples)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"))
    with open(os.path.join(out, "build.log"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(LOG))
    log(f"done in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()