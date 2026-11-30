"""Batch 25, L1 streets (docs/LEVEL_L1.md 17.2 zone "Streets"): the ground the player walks on, G01 to G10 of
docs/level/L1_block.json: the carriageways of Quay Road and Canal Side and the junction at the canal bend, the parking
bays, the quay-side strips, the loading bay, the north and terrace pavements with their granite kerbs and the dropped
kerb at the corner; iron gullies and manhole covers; road markings and asphalt patches as thin geometry.

    blender.exe --background --factory-startup --python Art/Blender/Batch25_L1_Streets/build.py -- --round 1
    options: --no-render, --views <name,...>, --samples <n>

Geometry and fields: streets.py. Exports: Art/Export/Batch25_L1_Streets (one FBX per model, placement.json,
metrics.json). Review renders: Builds/art-review/Batch25_L1_Streets/round<N>/ with a context set of grey blocks
(buildings, quay, vehicles) from the same JSON; the context is never exported.
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

import streets as S                    # noqa: E402
from drylib import export as EX        # noqa: E402
from drylib import geo                 # noqa: E402
from drylib import render as R         # noqa: E402
from drylib.materials import hex_lin   # noqa: E402

BATCH = "Batch25_L1_Streets"
EXPORT = os.path.join(REPO, "Art", "Export", BATCH)
BLOCK = json.load(open(os.path.join(REPO, "docs", "level", "L1_block.json"), encoding="utf-8"))
GROUND = {g["id"]: g for g in BLOCK["ground"]}
UV_PER_M = 0.5               # architecture, 512 px/m on a 1024 texture (ART_PIPELINE 2)

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return args[args.index(name) + 1] if name in args else default


ROUND = int(arg("--round", "1"))
OUT = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{ROUND}")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "build.log"), "w", encoding="utf-8")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print(msg)
    LOG.write(msg + "\n")
    LOG.flush()


# ---------------------------------------------------------------- materials (review node trees; the slot is the contract)
# Kit stand-ins (feature/M6-art-l1-kit owns these names), and the new slots of this batch.
SLOTS = {
    "Asphalt":           dict(albedo="#44413D", smooth=0.25, kind="asphalt", kit=True),
    "Stone_Flag":        dict(albedo="#706453", smooth=0.30, kind="flag", kit=True),
    "Granite_Kerb":      dict(albedo="#77746F", smooth=0.40, kind="granite", kit=True),
    "Cast_Iron_Black":   dict(albedo="#2B2B2C", smooth=0.45, kind="iron", kit=True, metallic=0.4),
    "Concrete_Slab":     dict(albedo="#6E6C68", smooth=0.25, kind="plain", kit=True),
    "Asphalt_Patch":     dict(albedo="#2A2928", smooth=0.32, kind="asphalt", kit=False),
    "Bitumen_Seal":      dict(albedo="#252423", smooth=0.45, kind="plain", kit=False),
    "Paint_Road_White":  dict(albedo="#D2D0C8", smooth=0.45, kind="paint", kit=False),
    "Paint_Road_Yellow": dict(albedo="#D2A93C", smooth=0.45, kind="paint", kit=False),
}
SETS = {
    "SET_Stone": "#A39275", "SET_Render": "#B9AE98", "SET_Brick": "#7E4E3E", "SET_Slate": "#3E4248",
    "SET_Flag": "#7C705E", "SET_Concrete": "#7A7874", "SET_Mud": "#4A3D30", "SET_Car": "#3A3C40", "SET_Van": "#B9BBBD",
    "SET_Silver": "#9C9EA0", "SET_Iron": "#222324", "SET_QuayWall": "#6B6457", "SET_Shutter": "#7C7F82",
    "SET_Frame": "#2C2D2F",
}


def _n(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _math(nt, op, a, b, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _mix(nt, a, b, fac):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    for sock, v in ((6, a), (7, b), (0, fac)):
        if isinstance(v, (int, float)):
            n.inputs[sock].default_value = v
        elif isinstance(v, (tuple, list)):
            n.inputs[sock].default_value = v
        else:
            nt.links.new(v, n.inputs[sock])
    return n.outputs[2]


def _lerp(nt, a, b, t):
    # a + (b - a) * t
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return _math(nt, "ADD", _math(nt, "MULTIPLY", t, b - a), a)
    return _math(nt, "ADD", a, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", b, a), t))


def _range(nt, v, f0, f1):
    n = _n(nt, "ShaderNodeMapRange")
    n.inputs["From Min"].default_value = f0
    n.inputs["From Max"].default_value = f1
    n.clamp = True
    nt.links.new(v, n.inputs["Value"])
    return n.outputs[0]


def make_material(name, spec):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    kind = spec["kind"]
    base = hex_lin(spec["albedo"])
    m.diffuse_color = base
    bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
    coord = _n(nt, "ShaderNodeUVMap")
    coord.uv_map = "UVMap"
    uvm = _n(nt, "ShaderNodeVectorMath")
    uvm.operation = "SCALE"
    uvm.inputs["Scale"].default_value = 1.0 / UV_PER_M if kind != "iron" else 1.0
    nt.links.new(coord.outputs["UV"], uvm.inputs[0])
    vec = uvm.outputs[0]                          # metres on the ground
    obj = _n(nt, "ShaderNodeTexCoord").outputs["Object"]
    rough0 = 1.0 - spec["smooth"]
    col = None
    height = None
    if kind in ("asphalt",):
        fine = _n(nt, "ShaderNodeTexNoise", Scale=180.0, Detail=2.0, Roughness=0.6)
        nt.links.new(vec, fine.inputs["Vector"])
        mot = _n(nt, "ShaderNodeTexNoise", Scale=0.6, Detail=4.0, Roughness=0.6)
        nt.links.new(vec, mot.inputs["Vector"])
        vor = _n(nt, "ShaderNodeTexVoronoi", Scale=260.0)
        nt.links.new(vec, vor.inputs["Vector"])
        light = _range(nt, vor.outputs["Distance"], 0.0, 0.25)
        c0 = _mix(nt, [x * 0.75 for x in base[:3]] + [1.0], [x * 1.5 for x in base[:3]] + [1.0], _range(nt, fine.outputs["Fac"], 0.3, 0.7))
        c1 = _mix(nt, c0, [x * 0.72 for x in base[:3]] + [1.0], _range(nt, mot.outputs["Fac"], 0.4, 0.66))
        big = _n(nt, "ShaderNodeTexNoise", Scale=0.15, Detail=2.0, Roughness=0.5)
        nt.links.new(vec, big.inputs["Vector"])
        c1 = _mix(nt, c1, [x * 1.25 for x in base[:3]] + [1.0], _range(nt, big.outputs["Fac"], 0.5, 0.7))
        col = _mix(nt, [x * 1.6 for x in base[:3]] + [1.0], c1, light)
        mid = _n(nt, "ShaderNodeTexNoise", Scale=2.5, Detail=3.0, Roughness=0.5)
        nt.links.new(vec, mid.inputs["Vector"])
        height = _math(nt, "ADD", _math(nt, "ADD", fine.outputs["Fac"], vor.outputs["Distance"]), _math(nt, "MULTIPLY", mid.outputs["Fac"], 0.6))
        hstr = 0.4
    elif kind == "flag":
        br = _n(nt, "ShaderNodeTexBrick", Scale=1.0, **{"Mortar Size": 0.008, "Mortar Smooth": 0.3, "Bias": 0.0,
                                                         "Brick Width": 0.78, "Row Height": 0.55})
        br.offset = 0.41
        br.offset_frequency = 2
        br.squash = 0.72
        br.squash_frequency = 3
        br.inputs["Color1"].default_value = hex_lin(spec["albedo"])
        br.inputs["Color2"].default_value = hex_lin("#5C5246")
        br.inputs["Mortar"].default_value = hex_lin("#3E362E")
        nt.links.new(vec, br.inputs["Vector"])
        grain = _n(nt, "ShaderNodeTexNoise", Scale=9.0, Detail=6.0, Roughness=0.65)
        nt.links.new(vec, grain.inputs["Vector"])
        col = _mix(nt, br.outputs["Color"], hex_lin("#877A66"), _math(nt, "MULTIPLY", _range(nt, grain.outputs["Fac"], 0.45, 0.75), 0.5))
        joint = _math(nt, "SUBTRACT", 1.0, br.outputs["Fac"])
        height = _math(nt, "ADD", _math(nt, "MULTIPLY", grain.outputs["Fac"], 0.3), _math(nt, "MULTIPLY", joint, 0.7))
        hstr = 0.5
    elif kind == "granite":
        vor = _n(nt, "ShaderNodeTexVoronoi", Scale=140.0)
        nt.links.new(obj, vor.inputs["Vector"])
        col = _mix(nt, hex_lin("#5E5B57"), hex_lin("#9A9792"), vor.outputs["Distance"])
        height = vor.outputs["Distance"]
        hstr = 0.15
    elif kind == "paint":
        col = hex_lin(spec["albedo"])
        hstr = 0.0
    else:
        col = hex_lin(spec["albedo"])
        hstr = 0.0
    # wetness and dirt from the vertex colour mask (R wet, G dirt or paint wear)
    attr = _n(nt, "ShaderNodeAttribute")
    attr.attribute_name = "Wet"
    sep = _n(nt, "ShaderNodeSeparateColor")
    nt.links.new(attr.outputs["Color"], sep.inputs[0])
    wet, g = sep.outputs[0], sep.outputs[1]
    if kind in ("iron", "plain") and name in ("Cast_Iron_Black", "Concrete_Slab"):
        wet = _math(nt, "ADD", _math(nt, "MULTIPLY", wet, 0.0), 0.55)
    if kind == "paint":
        wn = _n(nt, "ShaderNodeTexNoise", Scale=6.0, Detail=8.0, Roughness=0.7)
        nt.links.new(vec, wn.inputs["Vector"])
        worn = _range(nt, _math(nt, "SUBTRACT", _math(nt, "ADD", g, _math(nt, "MULTIPLY", wn.outputs["Fac"], 0.8)), 0.4), 0.2, 0.75)
        col = _mix(nt, col, hex_lin("#4A4846"), worn)
    elif kind in ("asphalt", "flag"):
        col = _mix(nt, col, hex_lin("#4E3F2E"), _math(nt, "MULTIPLY", g, 0.85))
    damp = _range(nt, wet, 0.0, 0.6)
    pud = _range(nt, wet, 0.8, 0.95)
    col = _mix(nt, col, hex_lin("#000000"), _math(nt, "MULTIPLY", damp, 0.3 if kind == "asphalt" else 0.4))
    col = _mix(nt, col, hex_lin("#000000"), _math(nt, "MULTIPLY", pud, 0.15))
    if not isinstance(col, (tuple, list)):
        nt.links.new(col, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = col
    if kind in ("asphalt", "flag"):
        rn = _n(nt, "ShaderNodeTexNoise", Scale=0.9, Detail=4.0, Roughness=0.6)
        nt.links.new(vec, rn.inputs["Vector"])
        rd = _math(nt, "ADD", _math(nt, "MULTIPLY", _range(nt, rn.outputs["Fac"], 0.38, 0.68), 0.26), 0.04)
    else:
        rd = 0.12 if kind == "paint" else 0.2
    r1 = _lerp(nt, rough0, rd, damp)
    r2 = _lerp(nt, r1, 0.01, pud)
    nt.links.new(r2, bsdf.inputs["Roughness"])
    if height is not None and hstr > 0:
        bump = _n(nt, "ShaderNodeBump", Distance=0.004)
        nt.links.new(height, bump.inputs["Height"])
        flat = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, pud), _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", damp, 0.5)))
        nt.links.new(_math(nt, "MULTIPLY", flat, hstr), bump.inputs["Strength"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def set_material(name, hexc, rough=0.7, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hex_lin(hexc)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = hex_lin(emit)
        b.inputs["Emission Strength"].default_value = strength
    return m

# ---------------------------------------------------------------- ground and decal meshes
def pivot_of(polys, y):
    xs = [p[0] for poly in polys for p in poly]
    zs = [p[1] for poly in polys for p in poly]
    return (round((min(xs) + max(xs)) / 2, 1), y, round((min(zs) + max(zs)) / 2, 1))


def finish_bm(bm, name, slot_of, pivot, uv_along_z, colour_of, coll, mats):
    """UVs (top faces: world metres x UV_PER_M, u along the kerb; other faces: box projection), the Wet colour mask,
    smoothing (sharp above 40 degrees), pivot, materials. Returns the object (at the origin, ready for export)."""
    part = bm.faces.layers.int.get("part")
    uv = bm.loops.layers.uv.new("UVMap")
    col = bm.verts.layers.float_color.new("Wet")
    for v in bm.verts:
        r, g = colour_of(v.co.x, v.co.y)
        v[col] = (r, g, 0.0, 1.0)
    bm.normal_update()
    slots = []
    for f in bm.faces:
        s = slot_of(f, f[part] if part else S.PART_TOP)
        if s not in slots:
            slots.append(s)
        f.material_index = slots.index(s)
        n = f.normal
        top = n.z > 0.7
        for loop in f.loops:
            c = loop.vert.co
            if top:
                u, w = (c.y, -c.x) if uv_along_z else (c.x, c.y)
            else:
                ax = max(range(3), key=lambda i: abs(n[i]))
                if ax == 0:
                    u, w = c.y * (1 if n.x > 0 else -1), c.z
                elif ax == 1:
                    u, w = c.x * (-1 if n.y > 0 else 1), c.z
                else:
                    u, w = c.x, c.y * (1 if n.z > 0 else -1)
            loop[uv].uv = (u * UV_PER_M, w * UV_PER_M)
    sharp = math.radians(40.0)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < sharp
    for f in bm.faces:
        f.smooth = True
    off = Vector((pivot[0], pivot[2], pivot[1]))
    for v in bm.verts:
        v.co -= off
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if mesh.color_attributes.get("Wet"):
        mesh.color_attributes.active_color = mesh.color_attributes["Wet"]
        mesh.color_attributes.render_color_index = mesh.color_attributes.active_color_index
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    for s in slots:
        mesh.materials.append(mats[s])
    return obj


def ground_holes(gid):
    poly = S.POLYS[gid]
    out = []
    for kind, x, z, yaw, (ha, hc) in S.covers():
        if kind == "Gully" and S.inside((x, z), poly):
            out.append(S.rect_corners(x, z, yaw, ha, hc))
    return out


def build_ground(gid, coll, mats):
    pav = gid in S.PAVEMENT
    hf = S.pav_h if pav else S.road_h
    bm = S.build_surface(S.POLYS[gid], hf, lambda x, z, h: S.SKIRT, holes=ground_holes(gid))
    stones = S.add_kerbs(bm, gid) if pav else 0
    top_slot = "Stone_Flag" if pav else "Asphalt"

    def slot_of(f, part):
        return "Granite_Kerb" if part == S.PART_KERB else top_slot

    def colour_of(x, z):
        if pav:
            return S.wet_pav(x, z), 0.0
        return S.wet_road(x, z), S.dirt_road(x, z)

    y = GROUND[gid]["y"]
    pivot = pivot_of([S.POLYS[gid]], y)
    name = f"SM_L1_Streets_{gid}_{S.NAMES[gid]}"
    obj = finish_bm(bm, name, slot_of, pivot, gid in S.UV_ALONG_Z, colour_of, coll, mats)
    return obj, pivot, stones


def merge(dst, src, slot_index):
    part_d = dst.faces.layers.int.get("part") or dst.faces.layers.int.new("part")
    vmap = {v: dst.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        nf = dst.faces.new([vmap[v] for v in f.verts])
        nf[part_d] = slot_index


def build_decals(name, items, coll, mats, colour_of):
    """Thin solids following the road surface (markings 4.5 mm, seals 3.5 mm, patches 2.5 mm proud); no underside,
    they lie on the asphalt. The 'part' layer here carries the slot index."""
    bm = bmesh.new()
    slots = []
    for slot, poly in items:
        if slot not in slots:
            slots.append(slot)
        off = S.LAYER[slot]
        xs = {round(p[0], 4) for p in poly}
        zs = {round(p[1], 4) for p in poly}
        piece = S.build_surface(poly, lambda x, z, o=off: S.road_h(x, z) + o, lambda x, z, h: S.road_h(x, z) - 0.002,
                                extra_x=xs, extra_z=zs)
        merge(bm, piece, slots.index(slot))
        piece.free()
    polys = [p for _, p in items]
    pivot = pivot_of(polys, -0.12)

    def slot_of(f, part):
        return slots[part]

    return finish_bm(bm, name, slot_of, pivot, False, colour_of, coll, mats), pivot


# ---------------------------------------------------------------- covers (drylib Model, pivot on the road surface)
def gully():
    """Kerb gully: cast-iron frame and grate (8 bars across, one spine) over a pit 0.3 m deep. Long side along x.
    Pivot: centre of the grate top, on the road surface; the ground mesh has the 0.52 x 0.38 m hole for it."""
    m = geo.Model("SM_L1_Streets_Gully", kind="prop", role="kerb gully grating")
    ha, hc = S.GULLY_HALF[0] - 0.001, S.GULLY_HALF[1] - 0.001
    rw = 0.045
    I = "Cast_Iron_Black"
    m.box((-ha, -hc, -0.06), (ha, -hc + rw, 0.004), I, bevel=0.0015)
    m.box((-ha, hc - rw, -0.06), (ha, hc, 0.004), I, bevel=0.0015)
    m.box((-ha, -hc + rw, -0.06), (-ha + rw, hc - rw, 0.004), I, bevel=0.0015)
    m.box((ha - rw, -hc + rw, -0.06), (ha, hc - rw, 0.004), I, bevel=0.0015)
    ia, ic = ha - rw, hc - rw
    n = 8
    pitch = 2 * ia / n
    for i in range(n):
        x = -ia + pitch * (i + 0.5)
        m.box((x - 0.011, -ic, -0.038), (x + 0.011, ic, 0.002), I, bevel=0.001)
    m.box((-ia, -0.012, -0.05), (ia, 0.012, -0.004), I)
    t = 0.02
    P = "Concrete_Slab"
    m.box((-ia, -ic, -0.30), (ia, -ic + t, -0.06), P, skip=("+z",))
    m.box((-ia, ic - t, -0.30), (ia, ic, -0.06), P, skip=("+z",))
    m.box((-ia, -ic + t, -0.30), (-ia + t, ic - t, -0.06), P, skip=("+z",))
    m.box((ia - t, -ic + t, -0.30), (ia, ic - t, -0.06), P, skip=("+z",))
    m.box((-ia + t, -ic + t, -0.32), (ia - t, ic - t, -0.30), P)
    return m


def manhole():
    """Square manhole cover 600 mm clear in a 750 mm frame, 6 mm proud of the road; a raised rim and a 9 x 9 grid of
    studs on the plate. Pivot: plate centre on the road surface."""
    m = geo.Model("SM_L1_Streets_Manhole", kind="prop", role="manhole cover and frame")
    I = "Cast_Iron_Black"
    h, w = S.MANHOLE_HALF[0], 0.065
    m.box((-h, -h, -0.08), (h, -h + w, 0.006), I, bevel=0.002)
    m.box((-h, h - w, -0.08), (h, h, 0.006), I, bevel=0.002)
    m.box((-h, -h + w, -0.08), (-h + w, h - w, 0.006), I, bevel=0.002)
    m.box((h - w, -h + w, -0.08), (h, h - w, 0.006), I, bevel=0.002)
    p = h - w - 0.002
    m.box((-p, -p, -0.04), (p, p, 0.004), I, bevel=0.0015)
    r = 0.018
    e = p - 0.004
    for a, b in (((-e, -e), (e, -p + r)), ((-e, p - r), (e, e)), ((-e, -p + r), (-p + r, p - r)), ((p - r, -p + r), (e, p - r))):
        m.box((a[0], a[1], 0.004), (b[0], b[1], 0.0065), I, skip=("-z",))
    k = 9
    span = 2 * (p - r - 0.02)
    for i in range(k):
        for j in range(k):
            x = -span / 2 + span * (i + 0.5) / k
            y = -span / 2 + span * (j + 0.5) / k
            m.box((x - 0.014, y - 0.014, 0.004), (x + 0.014, y + 0.014, 0.0065), I, skip=("-z",))
    return m

# ---------------------------------------------------------------- export, placement, metrics
def export_obj(obj):
    os.makedirs(EXPORT, exist_ok=True)
    path = os.path.join(EXPORT, obj.name + ".fbx")
    for o in bpy.context.scene.objects:
        o.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # As drylib.export.export_fbx, plus the vertex colour mask written linear (no sRGB conversion of the mask values).
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
        axis_forward="Z", axis_up="Y", bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True, use_triangles=False,
        colors_type="LINEAR", prioritize_active_color=True,
        use_custom_props=False, add_leaf_bones=False, bake_anim=False, path_mode="STRIP",
        embed_textures=False, use_metadata=False)
    return path


def mesh_metrics(obj, pivot, fbx, extra=None):
    me = obj.data
    vs = [v.co for v in me.vertices]
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    bm = bmesh.new()
    bm.from_mesh(me)
    open_edges = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    bm.free()
    wet = []
    attr = me.color_attributes.get("Wet")
    if attr:
        wet = [d.color[0] for d in attr.data]
    mn = [min(v[i] for v in vs) for i in range(3)]
    mx = [max(v[i] for v in vs) for i in range(3)]
    u = geo.blender_to_unity
    e = {
        "triangles": tris, "vertices": len(vs), "material_slots": [m.name for m in me.materials],
        "kit_stand_in_slots": [m.name for m in me.materials if SLOTS.get(m.name, {}).get("kit")],
        "new_slots": [m.name for m in me.materials if m.name in SLOTS and not SLOTS[m.name]["kit"]],
        "pivot_unity": list(pivot),
        "bounds_unity_local": {"min": [round(x, 4) for x in u(mn)], "max": [round(x, 4) for x in u(mx)]},
        "open_edges": open_edges,
        "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"),
    }
    if wet:
        e["wet_mask"] = {"channel": "R of vertex colour 'Wet'", "mean": round(sum(wet) / len(wet), 3),
                         "standing_water_fraction": round(sum(1 for w in wet if w >= 0.9) / len(wet), 3)}
    if extra:
        e.update(extra)
    return e


def edge_heights(gid, obj, pivot):
    """Heights of the top vertices on the pinned edges (kerbs, neighbours): the seam check."""
    pav = gid in S.PAVEMENT
    segs = S._pav_edges() + S.KERB_BACK_SEGS if pav else S.ALL_KERBS + S.PIN_SEGS
    hs = []
    for v in obj.data.vertices:
        x, z, y = v.co.x + pivot[0], v.co.y + pivot[2], v.co.z + pivot[1]
        if y < -0.3:
            continue
        if S.min_dist((x, z), segs) < 1e-3:
            hs.append(y)
    return {"pinned_edge_y_min": round(min(hs), 4), "pinned_edge_y_max": round(max(hs), 4), "count": len(hs)} if hs else {}


def ground_id_at(x, z):
    for gid, poly in S.POLYS.items():
        if S.inside((x, z), poly):
            return gid
    return None


# ---------------------------------------------------------------- review set (never exported)
def prism(bm, poly, y0, y1, mat_index=0):
    pts = S.ccw(poly)
    lo = [bm.verts.new((x, z, y0)) for x, z in pts]
    hi = [bm.verts.new((x, z, y1)) for x, z in pts]
    fs = [bm.faces.new(hi), bm.faces.new(list(reversed(lo)))]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        fs.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    for f in fs:
        f.material_index = mat_index
    return fs


def set_object(name, coll, mats, build):
    bm = bmesh.new()
    names = []

    def idx(m):
        if m not in names:
            names.append(m)
        return names.index(m)

    build(bm, idx)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    for m in names:
        mesh.materials.append(mats[m])
    return obj


def box_yaw(bm, pos, size, yaw, mi, y0=None):
    hx, hz = size[0] / 2, size[2] / 2
    poly = S.rect_corners(pos[0], pos[2], yaw, hx, hz)
    base = pos[1] if y0 is None else y0
    prism(bm, poly, base, pos[1] + size[1], mi)


def cylinder(bm, x, z, y0, y1, r, mi, seg=10):
    poly = [(x + r * math.cos(2 * math.pi * i / seg), z + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    prism(bm, poly, y0, y1, mi)


def bar(bm, a, b, y, r, mi):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    nx, nz = -dz / L * r, dx / L * r
    prism(bm, [(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)], y - r, y + r, mi)


def build_set(coll, mats):
    def facade_mat(b):
        t = b.get("material", "").lower()
        if "brick" in t and "render" not in t.split("brick")[0]:
            return "SET_Brick"
        if "render" in t:
            return "SET_Render"
        return "SET_Stone"

    def buildings(bm, idx):
        for b in BLOCK["buildings"]:
            if b["id"] in ("B17", "B18", "B19", "B20", "B21", "B22"):     # far bank: outside the concept frame, would hide it
                continue
            prism(bm, b["footprint"], b.get("base_y", 0.0), b["eaves"], idx(facade_mat(b)))
            ridge = b.get("ridge", b["eaves"])
            if ridge > b["eaves"] + 0.2:
                # a low slate lid so the block reads as roofed (context only)
                prism(bm, b["footprint"], b["eaves"], b["eaves"] + 0.25, idx("SET_Slate"))

    def ground(bm, idx):
        for gid, mat in (("G11", "SET_Flag"), ("G12", "SET_Flag"), ("G13", "SET_Concrete"), ("G14", "SET_Mud"),
                         ("G17", "SET_Concrete"), ("G18", "SET_Mud"), ("G19", "SET_Mud")):
            g = GROUND[gid]
            prism(bm, g["polygon"], g["y"] - 0.35, g["y"], idx(mat))
        for gid in ("G15", "G16", "G20"):
            g = GROUND[gid]
            prism(bm, g["polygon"], g["y"] - 0.05, g["y"], idx("SET_Water"))

        # quay wall faces: a 0.3 m slab outside the coping line from the coping down to the water
        prism(bm, [(-11.5, -15.9), (-11.2, -15.9), (-11.2, 50.0), (-11.5, 50.0)], -2.25, 0.0, idx("SET_QuayWall"))
        prism(bm, [(-11.5, -15.9), (15.14, -15.9), (15.14, -15.6), (-11.5, -15.6)], -2.25, 0.0, idx("SET_QuayWall"))
        prism(bm, [(-80, -90), (80, -90), (80, 120), (-80, 120)], -2.6, -2.5, idx("SET_Mud"))

    def furniture(bm, idx):
        for p in BLOCK["props"]:
            pid, pos, size, yaw = p["id"], p["pos"], p["size"], p.get("yaw", 0)
            n = int(pid[1:])
            if pid in ("P01", "P02"):
                cylinder(bm, pos[0], pos[2], 0.0, 3.7, 0.07, idx("SET_Iron"))
                box_yaw(bm, (pos[0], 3.7, pos[2]), (0.32, 0.45, 0.32), 0, idx("SET_Lantern"))
            elif 50 <= n <= 72 or 85 <= n <= 87:
                cylinder(bm, pos[0], pos[2], 0.0, 1.1, 0.04, idx("SET_Iron"), 8)
            elif pid == "P07":
                for dx in (-0.6, 0.6):
                    for dz in (-2.5, 2.5):
                        cylinder(bm, pos[0] + dx, pos[2] + dz, 0.0, 2.3, 0.04, idx("SET_Iron"), 6)
                box_yaw(bm, (pos[0], 2.25, pos[2]), (1.4, 0.08, 5.2), 0, idx("SET_Frame"))
            elif pid in ("P10", "P11", "P13", "P09"):
                cylinder(bm, pos[0], pos[2], 0.0, size[1], max(size[0], 0.06) / 2, idx("SET_Iron"), 8)
            elif 27 <= n <= 30 or pid in ("P37", "P38", "P14", "P18", "P23"):
                box_yaw(bm, pos, size, yaw, idx("SET_Frame" if n < 37 else "SET_Car"))
        r = BLOCK["streets"]["quay"]["railing"]
        for a, b in zip(r[:-1], r[1:]):
            bar(bm, a, b, 1.08, 0.025, idx("SET_Iron"))
            bar(bm, a, b, 0.55, 0.012, idx("SET_Iron"))
        for v in BLOCK["vehicles"]:
            pos, size, yaw = v["pos"], v["size"], v.get("yaw", 0)
            mat = {"V01": "SET_Van", "V03": "SET_Silver"}.get(v["id"], "SET_Car")
            body = (pos[0], pos[1] + 0.3, pos[2])
            box_yaw(bm, body, (size[0], size[1] * 0.55 - 0.3, size[2]), yaw, idx(mat))
            top = (pos[0], pos[1] + size[1] * 0.55, pos[2])
            k = 1.0 if v["id"] == "V01" else 0.6
            box_yaw(bm, top, (size[0] * 0.9, size[1] * 0.45, size[2] * k), yaw, idx("SET_Glass" if v["id"] != "V01" else mat))
            for sx in (-0.35, 0.35):
                for sz in (-0.32, 0.32):
                    a = math.radians(yaw)
                    lx, lz = sx * size[0], sz * size[2]
                    wx = pos[0] + lx * math.cos(a) + lz * math.sin(a)
                    wz = pos[2] - lx * math.sin(a) + lz * math.cos(a)
                    cylinder(bm, wx, wz, pos[1], pos[1] + 0.62, 0.31, idx("SET_Tyre"), 10)

    def windows(bm, idx):
        fp = {b["id"]: b["footprint"] for b in BLOCK["buildings"]}
        for o in BLOCK["openings"]:
            if "lit" not in o.get("state", "") or o["building"] not in fp or o["sill"] > 6 or o.get("width", 0) > 5:
                continue
            a, b = o["a"], o["b"]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dz)
            nx, nz = -dz / L, dx / L
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if S.inside((mid[0] + nx * 0.3, mid[1] + nz * 0.3), fp[o["building"]]):
                nx, nz = -nx, -nz
            off = 0.12 if o["building"] in ("B01", "B02", "B03") else 0.02
            head = o["head"]
            if o["id"] == "O03":
                head = 2.18
                poly = [(a[0] + nx * off, a[1] + nz * off), (b[0] + nx * off, b[1] + nz * off),
                        (b[0] + nx * (off + 0.12), b[1] + nz * (off + 0.12)), (a[0] + nx * (off + 0.12), a[1] + nz * (off + 0.12))]
                prism(bm, poly, 2.18, 2.9, idx("SET_Shutter"))
            poly = [(a[0] + nx * off, a[1] + nz * off), (b[0] + nx * off, b[1] + nz * off),
                    (b[0] + nx * (off + 0.01), b[1] + nz * (off + 0.01)), (a[0] + nx * (off + 0.01), a[1] + nz * (off + 0.01))]
            prism(bm, poly, o["sill"], head, idx("SET_Window"))

    objs = [set_object("SET_Buildings", coll, mats, buildings), set_object("SET_Ground", coll, mats, ground),
            set_object("SET_Furniture", coll, mats, furniture), set_object("SET_Windows", coll, mats, windows)]
    return objs

# ---------------------------------------------------------------- cameras, keys, renders
CONCEPT = BLOCK["camera"]
# Eye points (1.65 m): the day start on the quay looking along Quay Road to the viaduct; the corner in front of the shop
# window looking down at the pavement and across the junction; the cafe terrace looking south along Canal Side; and
# at night from Quay Road looking at the shop corner so the warm window light runs across the wet mask.
EYES = {
    "eye_start": ((-9.7, 1.65, -4.0), 94.0, 8.0),
    "eye_corner": ((1.6, 1.65, -1.0), 232.0, 24.0),
    "eye_terrace": ((-2.6, 1.65, 14.9), 196.0, 18.0),
    "detail_corner": ((-0.6, 1.3, -6.2), 300.0, 22.0),
    "eye_shop": ((-3.4, 1.65, -9.0), 30.0, 9.0),
}
VIEWS = [("concept", "day"), ("eye_start", "day"), ("eye_corner", "day"), ("eye_terrace", "day"), ("detail_corner", "day"),
         ("eye_shop", "night"), ("concept", "night")]


def unity_camera(scene, name, pos, yaw, pitch, hfov=None, vfov=None):
    y, p = math.radians(yaw), math.radians(pitch)
    f = (math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p))
    loc = Vector((pos[0], pos[2], pos[1]))
    target = loc + Vector((f[0], f[2], f[1]))
    cam = R.camera(scene, name, loc, target, fov=vfov or R.PLAYER_FOV)
    if hfov:
        cam.data.sensor_fit = "HORIZONTAL"
        cam.data.angle_x = math.radians(hfov)
    cam.data.clip_end = 600
    return cam


def build_keys(scene, mats):
    day = bpy.data.collections.new("Key_Day")
    night = bpy.data.collections.new("Key_Night")
    scene.collection.children.link(day)
    scene.collection.children.link(night)
    # night: the shop window (O03) as a warm area light facing the street, the two quay lamps, the door lamp
    R.light(scene, night, "Shop Window", "AREA", (2.9, -0.25, 1.6), (2.9, -3.0, 0.4), power=70.0, colour="#FFC98E", size=4.0)
    R.light(scene, night, "Shop Door", "AREA", (-0.55, 0.65, 1.3), (-2.0, -0.4, 0.4), power=90.0, colour="#FFC98E", size=1.0)
    for p in BLOCK["props"]:
        if p["id"] in ("P01", "P02"):
            R.light(scene, night, "Lamp " + p["id"], "POINT", (p["pos"][0], p["pos"][2], 3.95), power=260.0,
                    colour="#FFB872", radius=0.12)
        if p["id"] == "P03":
            R.light(scene, night, "Wall Lamp", "POINT", (p["pos"][0] - 0.2, p["pos"][2] - 0.2, 2.5), power=25.0,
                    colour="#FFC27E", radius=0.05)
    return day, night


def apply_key(scene, key, day, night, mats):
    day.hide_render = key != "day"
    night.hide_render = key != "night"
    win = mats["SET_Window"].node_tree.nodes["Principled BSDF"]
    lan = mats["SET_Lantern"].node_tree.nodes["Principled BSDF"]
    if key == "day":
        R.world(scene, "#A7B0BA", 1.6)
        win.inputs["Emission Strength"].default_value = 2.5
        lan.inputs["Emission Strength"].default_value = 0.0
    else:
        R.world(scene, "#1B2232", 0.06)
        win.inputs["Emission Strength"].default_value = 14.0
        lan.inputs["Emission Strength"].default_value = 30.0


def sky_gradient(scene):
    """Overcast sky, a little lighter at the horizon (review only)."""
    w = scene.world
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = hex_lin("#D2D5D9")
    ramp.color_ramp.elements[1].position = 0.9
    ramp.color_ramp.elements[1].color = hex_lin("#8E98A4")
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    cl = nt.nodes.new("ShaderNodeTexNoise")
    cl.inputs["Scale"].default_value = 3.0
    cl.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Generated"], cl.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.55
    nt.links.new(ramp.outputs["Color"], mix.inputs[6])
    nt.links.new(cl.outputs["Fac"], mix.inputs[7])
    out = nt.nodes.new("ShaderNodeMath")
    gain = nt.nodes.new("ShaderNodeMix")
    gain.data_type = "RGBA"
    gain.blend_type = "MIX"
    gain.inputs[0].default_value = 1.0
    nt.links.new(mix.outputs[2], gain.inputs[7])
    nt.nodes.remove(out)
    ramp.name = "Sky Ramp"
    gain.name = "Sky Out"
    return gain


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    scene = bpy.context.scene
    exp = bpy.data.collections.new("Export")
    st = bpy.data.collections.new("Set")
    scene.collection.children.link(exp)
    scene.collection.children.link(st)
    mats = {k: make_material(k, v) for k, v in SLOTS.items()}
    for k, v in SETS.items():
        mats[k] = set_material(k, v, 0.6 if k not in ("SET_Car", "SET_Van", "SET_Silver") else 0.25)
    mats["SET_Water"] = set_material("SET_Water", "#1A211F", 0.03)
    mats["SET_Glass"] = set_material("SET_Glass", "#22272C", 0.05)
    mats["SET_Tyre"] = set_material("SET_Tyre", "#1A1A1A", 0.6)
    mats["SET_Window"] = set_material("SET_Window", "#3A3026", 0.3, emit="#FFC78A", strength=2.5)
    mats["SET_Lantern"] = set_material("SET_Lantern", "#DDD6C8", 0.3, emit="#FFC27A", strength=0.0)

    models, instances = {}, []
    for gid in S.POLYS:
        obj, pivot, stones = build_ground(gid, exp, mats)
        fbx = export_obj(obj)
        obj.location = (pivot[0], pivot[2], pivot[1])
        top = sum(pl.area for pl in obj.data.polygons if pl.normal.z > 0.5 and obj.data.materials[pl.material_index].name != "Granite_Kerb")
        want = abs(S.signed_area(S.POLYS[gid])) - sum(abs(S.signed_area(h)) for h in ground_holes(gid))
        extra = {"id": gid, "kerb_stones": stones, "seams": edge_heights(gid, obj, pivot),
                 "top_area_m2": round(top, 3), "polygon_area_less_holes_m2": round(want, 3)}
        models[obj.name] = mesh_metrics(obj, pivot, fbx, extra)
        instances.append({"model": obj.name, "id": gid, "position": list(pivot), "yaw": 0.0, "scale": [1, 1, 1],
                          "solid": False, "walkable": True})
        log(f"{obj.name}: {models[obj.name]['triangles']} tris, {stones} kerb stones, seams {extra['seams']}")
    for name, items, colour in (
            ("SM_L1_Streets_Markings", S.markings(), lambda x, z: (S.wet_road(x, z), S.paint_wear(x, z))),
            ("SM_L1_Streets_Patches", S.patches(), lambda x, z: (S.wet_road(x, z), S.dirt_road(x, z)))):
        obj, pivot = build_decals(name, items, exp, mats, colour)
        fbx = export_obj(obj)
        obj.location = (pivot[0], pivot[2], pivot[1])
        ids = sorted({ground_id_at(sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)) or "?"
                      for _, poly in items})
        models[obj.name] = mesh_metrics(obj, pivot, fbx, {"ids": ids, "pieces": len(items),
                                                          "method": "thin geometry on the road surface, no second UV"})
        instances.append({"model": obj.name, "id": ",".join(ids), "position": list(pivot), "yaw": 0.0,
                          "scale": [1, 1, 1], "solid": False, "walkable": True})
        log(f"{name}: {models[name]['triangles']} tris, {len(items)} pieces")
    for model in (gully(), manhole()):
        EX.finish(model, exp, mats)
        fbx = EX.export_fbx(model, EXPORT)
        kind = model.name.split("_")[-1]
        for i, (k, x, z, yaw, _) in enumerate(c for c in S.covers() if c[0] == kind):
            y = round(S.road_h(x, z), 4)
            instances.append({"model": model.name, "id": ground_id_at(x, z), "instance": f"{kind} {i + 1:02d}",
                              "position": [x, y, z], "yaw": float(yaw), "scale": [1, 1, 1], "solid": False,
                              "walkable": True})
            model.placements.append((f"{kind} {i + 1:02d}", (x, y, z), yaw, "streets.py " + kind.upper() + "S"))
            if i == 0:
                o = model.obj
            else:
                o = model.obj.copy()
                exp.objects.link(o)
            o.location = (x, z, y)
            o.rotation_euler = (0, 0, math.radians(-yaw))
        models[model.name] = EX.metrics(model, fbx, REPO)
        log(f"{model.name}: {models[model.name]['triangles']} tris")
    placement = {
        "batch": BATCH, "units": "metres, degrees",
        "axes": "Unity: x east, y up, z north; position is the model pivot in level coordinates; yaw about +y",
        "vertex_colour": "colour attribute 'Wet' (FBX vertex colour, linear): R wetness 0 dry .. 1 standing water; "
                         "G dirt (ground) or paint wear (markings); B unused; A 1",
        "uv": "UV0 world-locked, 0.5 UV per metre on top faces (u along the kerb: x for Quay Road ids, z for Canal Side "
              "ids); box projection elsewhere. No second UV: markings and patches are thin geometry.",
        "instances": instances,
    }
    with open(os.path.join(EXPORT, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(placement, fh, indent=1)
    with open(os.path.join(EXPORT, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump({"batch": BATCH, "round": ROUND, "models": models}, fh, indent=1)
    log(f"exported {len(models)} models, {len(instances)} instances in {time.time() - t0:.1f} s")
    if "--no-render" in args:
        return

    build_set(st, mats)
    day, night = build_keys(scene, mats)
    samples = int(arg("--samples", "48"))
    R.setup_cycles(scene, samples=samples, res=(1280, 720))
    scene.cycles.max_bounces = 6
    scene.render.use_persistent_data = True
    only = arg("--views")
    exposure = {"day": float(arg("--exp-day", "1.0")), "night": float(arg("--exp-night", "2.0"))}
    for view, key in VIEWS:
        tag = f"{view}_{key}"
        if only and tag not in only.split(","):
            continue
        apply_key(scene, key, day, night, mats)
        nt = scene.world.node_tree
        bg = nt.nodes["Background"]
        for l in list(bg.inputs["Color"].links):
            nt.links.remove(l)
        if key == "day":
            sky = nt.nodes.get("Sky Out")
            if sky is None:
                sky = sky_gradient(scene)
            nt.links.new(sky.outputs[2], bg.inputs["Color"])
        if view == "concept":
            hfov = 2 * math.degrees(math.atan(CONCEPT["width"] / 2 / CONCEPT["focal_px"]))
            unity_camera(scene, "Cam " + view, CONCEPT["pos"], CONCEPT["yaw_deg"], CONCEPT["pitch_deg"], hfov=hfov)
            scene.render.resolution_x, scene.render.resolution_y = 1280, 724
        else:
            pos, yaw, pitch = EYES[view]
            unity_camera(scene, "Cam " + view, pos, yaw, pitch)
            scene.render.resolution_x, scene.render.resolution_y = 1280, 720
        scene.view_settings.exposure = exposure[key]
        R.render(scene, os.path.join(OUT, tag + ".png"), log)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"))
    log(f"done in {time.time() - t0:.1f} s")


main()
LOG.close()