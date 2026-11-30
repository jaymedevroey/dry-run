"""Batch42 helpers: plan data from docs/level/L1_block.json, slot names, the batch's surface classes, part helpers.

Model frame (drylib.rig): metres, +y the model's front (away from the wall it stands or hangs on), +z up, x across.
Pivot: floor pieces at the plan centre of their footprint on the floor; wall pieces on the wall face at floor height
(so every placement's y is the room's floor level); room services models at the room's clear centre on its floor.
Placement: level (x, y, z) and yaw, the model's +y turned to level +z at yaw 0 and to +x at yaw 90 (Unity yaw).
Blender (x, y, z) = level (x, z, y).

The furniture helpers (Frame, bx, grid_cuts, wear_rules, cartons, shelving angles) are copied from
Batch03_BackOfHouse/common3.py and models_b.py (art-b03 worktree, not merged), so this batch does not import another
batch's folder. The Batch03 surface classes are defined here too (drylib.materials_boh is not in this branch): same
names, same values.
"""

import json
import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import geo                  # noqa: E402,F401
from drylib import materials as MAT     # noqa: E402
from drylib import rig as RG            # noqa: E402
from drylib import shapes as S          # noqa: E402
from drylib.materials import _coords, _map, _math, _mix_rgb, _new, hex_lin, add_wear, soften_dust  # noqa: E402

BATCH = "Batch42_L1_BackOfHouse"
MM = 0.001

# ---------------------------------------------------------------- plan (docs/level/L1_block.json, read only)

PLAN = json.load(open(os.path.join(REPO, "docs", "level", "L1_block.json"), encoding="utf-8"))
JEW = PLAN["jeweller"]
FLOORS = {f["id"]: f for f in JEW["floors"]}
WALL_HALF = 0.1


def room(name):
    for f in JEW["floors"]:
        for r in f["rooms"]:
            if r["name"] == name:
                return r, f
    raise KeyError(name)


def clear_rect(name):
    """(x0, z0, x1, z1) between the walls' inner faces, and the floor level."""
    r, f = room(name)
    x0, z0, x1, z1 = r["rect"]
    return (x0 + WALL_HALF, z0 + WALL_HALF, x1 - WALL_HALF, z1 - WALL_HALF), f["y"]


def door(name):
    for f in JEW["floors"]:
        for d in f["doors"]:
            if d["name"] == name:
                return d
    raise KeyError(name)


# ---------------------------------------------------------------- slots

SS, SP, PD, PM, PW, PG, PR, SB = ("Stainless_Brushed", "Steel_Painted", "Plastic_Dark", "Plastic_Mid", "Plastic_White",
                                  "Plastic_Green", "Plastic_Red", "Sign_Blue")
GV, PEG, PAPER, GL, RGRIP, TSD, AS, AC = ("Galvanised", "Paint_Enclosure_Grey", "Paper_Label", "Glass_Laminated",
                                          "Rubber_Grip", "Tool_Steel_Dark", "Aluminium_Sheet", "Aluminium_Cast")
PWA, SY, FF, FN, SAFE = "Plastic_White_Aged", "Sign_Yellow", "Fabric_Felt", "Fabric_Nylon", "Paint_Safe_Worn"
BEECH, MELW, LAM, CORK, CARD, CHIP, PINE, CER = ("Wood_Beech", "Melamine_White", "Laminate_Worktop", "Cork", "Cardboard",
                                                 "Chipboard", "Wood_Pine", "Ceramic_Glazed")
CONC, IRON, TPD, TPL = "Concrete_Slab", "Cast_Iron_Black", "Timber_Painted_Dark", "Timber_Painted_Light"
COP, RED, DUST, WEB = "Copper_Pipe", "Paint_Signal_Red", "Fabric_Dustsheet", "Cobweb"
E_DIFF, E_GREEN, E_RED = "Emit_Diffuser", "Emit_ExitGreen", "Emit_Red"
INK = PD

# Batch03's classes (unmerged branch), same values.
BOH_CLASSES = {
    "Wood_Beech":       dict(albedo="#B48A62", metallic=0.0, smooth=0.40, kind="beech",
                             unity="M_Wood_Beech (Batch03 class, unmerged: lacquered beech; wear mask: rubbed and greyed where hands go)"),
    "Melamine_White":   dict(albedo="#D6D4CB", metallic=0.0, smooth=0.38, kind="plain",
                             unity="M_Melamine_White (Batch03 class: white melamine-faced board, aged off-white)"),
    "Laminate_Worktop": dict(albedo="#7E7B75", metallic=0.0, smooth=0.46, kind="speckle",
                             unity="M_Laminate_Worktop (Batch03 class: grey stone-effect laminate worktop)"),
    "Cork":             dict(albedo="#9A7652", metallic=0.0, smooth=0.10, kind="cork",
                             unity="M_Cork (existing LevelKit key Cork: notice board pin board)"),
    "Cardboard":        dict(albedo="#A68A64", metallic=0.0, smooth=0.14, kind="plain",
                             unity="M_Cardboard (Batch03 class: brown corrugated board)"),
    "Chipboard":        dict(albedo="#B39B78", metallic=0.0, smooth=0.20, kind="chip",
                             unity="M_Chipboard (Batch03 class: raw chipboard decking)"),
    "Wood_Pine":        dict(albedo="#B39366", metallic=0.0, smooth=0.22, kind="pine",
                             unity="M_Wood_Pine (Batch03 class: sawn pine)"),
    "Ceramic_Glazed":   dict(albedo="#DAD6CC", metallic=0.0, smooth=0.85, kind="plain",
                             unity="M_Ceramic_Glazed (Batch03 class: glazed stoneware)"),
}
# New in this batch.
NEW_CLASSES = {
    "Copper_Pipe":      dict(albedo="#B87450", metallic=1.0, smooth=0.50, kind="plain",
                             unity="M_Copper_Pipe (new: tarnished copper water and heating pipe, 15 and 22 mm; "
                                   "Stainless tint #B87450; wear mask: dust on tops)"),
    "Paint_Signal_Red": dict(albedo="#A9302B", metallic=0.0, smooth=0.55, kind="plain",
                             unity="M_Paint_Signal_Red (new: signal red stove enamel of fire extinguisher bodies; "
                                   "Plastic_Red is moulded plastic)"),
    "Fabric_Dustsheet": dict(albedo="#CEC5B0", metallic=0.0, smooth=0.08, kind="plain",
                             unity="M_Fabric_Dustsheet (new: unbleached cotton twill dust sheets and the mop head; "
                                   "M_Fabric_Cloth at this albedo; wear mask: grime at the hems, dust on tops)"),
    "Cobweb":           dict(albedo="#CFCCC4", metallic=0.0, smooth=0.10, kind="plain",
                             unity="M_Cobweb (new: dusty cobweb strands, 0.8 mm closed strands)"),
}
MAT.CLASSES.update(BOH_CLASSES)
MAT.CLASSES.update(NEW_CLASSES)

WEAR_PROFILES = {"Wood_Beech": "grime", "Melamine_White": "grime", "Laminate_Worktop": "grime", "Cardboard": "grime",
                 "Chipboard": "grime", "Wood_Pine": "grime", "Ceramic_Glazed": "plastic", "Cork": "grime",
                 "Fabric_Dustsheet": "grime", "Copper_Pipe": "metal", "Paint_Signal_Red": "paint",
                 "Steel_Painted": "paint", "Concrete_Slab": "grime", "Cast_Iron_Black": "grime",
                 "Timber_Painted_Light": "grime", "Timber_Painted_Dark": "grime", "Plastic_Mid": "plastic",
                 "Galvanised": "metal", "Cobweb": "grime", "Plastic_White": "plastic",
                 "Plastic_Dark": "plastic", "Stainless_Brushed": "metal"}
_ADD_WEAR_OK = set(BOH_CLASSES) | set(NEW_CLASSES) | {"Steel_Painted", "Galvanised", "Plastic_Mid", "Plastic_White",
                                                      "Plastic_Dark", "Stainless_Brushed"}


def _grain(nt, bsdf, c0, c1, along, across, warp=0.0):
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = "UVMap"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uvn.outputs["UV"], sep.inputs["Vector"])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(_math(nt, "MULTIPLY", sep.outputs["X"], along), comb.inputs["X"])
    nt.links.new(_math(nt, "MULTIPLY", sep.outputs["Y"], across), comb.inputs["Y"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.0
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Distortion"].default_value = warp
    nt.links.new(comb.outputs["Vector"], noise.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = hex_lin(c0)
    r.color_ramp.elements[0].position = 0.35
    r.color_ramp.elements[1].color = hex_lin(c1)
    r.color_ramp.elements[1].position = 0.65
    nt.links.new(noise.outputs["Fac"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])


def _speckle(nt, bsdf, base, scale, dark, light, amount=0.5):
    mp = _coords(nt, (1.0, 1.0, 1.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = scale
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    cr = r.color_ramp
    cr.interpolation = "CONSTANT"
    cr.elements[0].color = hex_lin(dark)
    cr.elements[1].position = amount * 0.35
    cr.elements[1].color = hex_lin(base)
    e = cr.elements.new(1.0 - amount * 0.25)
    e.color = hex_lin(light)
    nt.links.new(vor.outputs["Color"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])


def build_class(name, spec):
    m, nt, bsdf, out = _new(name)
    base = hex_lin(spec["albedo"])
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = spec["metallic"]
    bsdf.inputs["Roughness"].default_value = 1.0 - spec["smooth"]
    m.diffuse_color = base
    k = spec["kind"]
    if k == "beech":
        _grain(nt, bsdf, "#A67D57", "#BF976D", 4.0, 700.0, warp=0.4)
    elif k == "pine":
        _grain(nt, bsdf, "#9E7E52", "#C1A174", 2.5, 160.0, warp=1.5)
    elif k == "speckle":
        _speckle(nt, bsdf, spec["albedo"], 700.0, "#5E5B56", "#A19D96", 0.6)
    elif k == "chip":
        _speckle(nt, bsdf, spec["albedo"], 220.0, "#8D7553", "#CBB693", 0.9)
    elif k == "cork":
        _speckle(nt, bsdf, spec["albedo"], 900.0, "#6E5134", "#B08C63", 0.8)
    return m


def add_grime(m):
    """Review wear (Batch03's): R dirt and damp darkening, G hand polish (smoothness), B dust (light, matt)."""
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    att = nt.nodes.new("ShaderNodeAttribute")
    att.attribute_type = "GEOMETRY"
    att.attribute_name = "Wear"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(att.outputs["Color"], sep.inputs["Color"])
    R, G, Bc = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 30.0
    n1.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    patch = _map(nt, n1.outputs["Fac"], 0.3, 0.7, 0.55, 1.0)
    amount = _math(nt, "MULTIPLY", R, patch, clamp=True)
    base = bsdf.inputs["Base Color"]
    src = base.links[0].from_socket if base.is_linked else tuple(base.default_value)
    dark = _mix_rgb(nt, src, hex_lin("#4E463B"), _math(nt, "MULTIPLY", amount, 0.65))
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 2600.0
    nt.links.new(tc.outputs["Object"], fine.inputs["Vector"])
    dust = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", Bc, 0.45), _map(nt, fine.outputs["Fac"], 0.3, 0.7, 0.9, 1.0))
    col = _mix_rgb(nt, dark, hex_lin("#A9A294"), dust)
    nt.links.new(col, bsdf.inputs["Base Color"])
    rv = nt.nodes.new("ShaderNodeValue")
    rv.outputs[0].default_value = bsdf.inputs["Roughness"].default_value
    r1 = _math(nt, "ADD", rv.outputs[0], _math(nt, "MULTIPLY", amount, 0.18))
    r2 = _math(nt, "SUBTRACT", r1, _math(nt, "MULTIPLY", G, 0.25), clamp=True)
    r3 = _math(nt, "ADD", _math(nt, "MULTIPLY", r2, _math(nt, "SUBTRACT", 1.0, dust)), _math(nt, "MULTIPLY", dust, 0.92))
    nt.links.new(r3, bsdf.inputs["Roughness"])
    return m


def build_materials():
    mats = MAT.build_all()
    MAT.build_tool_details(mats)
    MAT.build_security_details(mats)
    MAT.build_loot_details(mats)
    MAT.build_l1(mats)
    for name, spec in list(BOH_CLASSES.items()) + list(NEW_CLASSES.items()):
        mats[name] = build_class(name, spec)
    for name, prof in WEAR_PROFILES.items():
        if name not in mats:
            continue
        if prof == "grime":
            add_grime(mats[name])
        elif name in _ADD_WEAR_OK:
            add_wear(mats[name], prof)
    soften_dust(mats, ["Paint_Enclosure_Grey", "Plastic_Mid", "Plastic_Dark", "Galvanised", "Steel_Painted",
                       "Stainless_Brushed", "Plastic_White", "Copper_Pipe", "Paint_Signal_Red", "Plastic_White_Aged"])
    MAT.set_emit_scale(mats, 0.5)
    return mats


def material_rows(names):
    rows = {}
    for n in names:
        spec = MAT.CLASSES.get(n)
        if spec is None:
            continue
        luma = MAT.albedo_luma(spec["albedo"])
        rows[n] = {"albedo": spec["albedo"], "metallic": spec["metallic"], "smoothness": spec["smooth"],
                   "luma_srgb": luma, "albedo_rule_40_235": True if spec["metallic"] >= 1.0 else 40 <= luma <= 235,
                   "new_in_batch42": n in NEW_CLASSES, "batch03_class": n in BOH_CLASSES,
                   "unity": spec.get("unity", "")}
    return rows


# ---------------------------------------------------------------- part helpers (from Batch03 common3 / models_b)

class Frame:
    """with Frame(part): author the following geometry in model coordinates."""

    def __init__(self, p, extra=None):
        self.p, self.extra = p, extra

    def __enter__(self):
        self.p.model_frame()
        if self.extra is not None:
            self.p.push(self.extra)
        return self.p

    def __exit__(self, *a):
        if self.extra is not None:
            self.p.pop()
        self.p.pop()


def at(x, y, z, deg=0.0):
    return Matrix.Translation(Vector((x, y, z))) @ Matrix.Rotation(math.radians(deg), 4, "Z")


def bx(p, mn, mx, slot, bev=0.0015, skip=(), core=True, faces=None, seg=1):
    mn = list(mn)
    mx = list(mx)
    for i in range(3):
        if mn[i] > mx[i]:
            mn[i], mx[i] = mx[i], mn[i]
    return p.box(tuple(mn), tuple(mx), slot, bevel=bev, skip=skip, core=core, faces=faces, seg=seg)


def knob(p, cx, cz, y_face, d=0.025, h=0.022, slot=SS, segs=10, core=False):
    fr = S.axis_frame(Vector((cx, y_face, cz)), Vector((cx, y_face + 1.0, cz)))
    r = d / 2
    prof = [(0.0, 0.0), (r * 0.45, 0.0), (r * 0.42, h * 0.35), (r * 0.95, h * 0.55), (r, h * 0.75), (r * 0.8, h),
            (0.0, h)]
    S.lathe(p, prof, slot, segs=segs, at=fr, core=core)


def bar_handle(p, cx, cz, y_face, length, slot=SS, d=0.010, stand=0.032, vertical=False, segs=8, core=False):
    r = d / 2
    ext = 0.018
    ax = Vector((0, 0, 1)) if vertical else Vector((1, 0, 0))
    c = Vector((cx, y_face, cz))
    a = c + ax * (length / 2 + ext)
    b = c - ax * (length / 2 + ext)
    yb = y_face + stand
    p.cyl((a.x, yb, a.z), (b.x, yb, b.z), r, slot, segs=segs, core=core)
    for s in (1, -1):
        q = c + ax * (s * length / 2)
        p.cyl((q.x, y_face, q.z), (q.x, yb - r * 0.4, q.z), r * 0.85, slot, segs=segs, core=core)


def grid_cuts(part, xs=(), ys=(), zs=(), min_area=0.01):
    inv = part.root_matrix.inverted()
    for axis, vals in ((0, xs), (1, ys), (2, zs)):
        for v in vals:
            co = Vector((0.0, 0.0, 0.0))
            co[axis] = v
            no = Vector((0.0, 0.0, 0.0))
            no[axis] = 1.0
            faces = [f for f in part.bm.faces if f.calc_area() > min_area]
            if not faces:
                continue
            edges = {e for f in faces for e in f.edges}
            verts = {vv for f in faces for vv in f.verts}
            bmesh.ops.bisect_plane(part.bm, geom=list(verts) + list(edges) + faces, dist=1e-7, plane_co=inv @ co,
                                   plane_no=(inv.to_3x3() @ no).normalized())


def _boxzone(p, mn, mx, soft):
    d = 0.0
    for i in range(3):
        if p[i] < mn[i]:
            d = max(d, mn[i] - p[i])
        elif p[i] > mx[i]:
            d = max(d, p[i] - mx[i])
    if d <= 0.0:
        return 1.0
    return max(0.0, 1.0 - d / max(soft, 1e-6))


def hash01(p, s=1.0):
    x = math.sin(p[0] * 127.1 * s + p[1] * 311.7 * s + p[2] * 74.7 * s) * 43758.5453
    return x - math.floor(x)


def wear_rules(rules, dust_above=None, dust=0.0, dust_parts=None, damp_below=None, damp=0.0):
    """A rig.wear function: rule dict(box=(mn, mx) model coords, soft, r, g, b, edge, face, parts, vary).
    dust_above: tops looking up above this height take `dust` in B. damp_below: everything below this height takes
    `damp` in R (cellar: the dark tide line of rising damp and mop water on feet and bases)."""
    def f(short, p, n, convex, up):
        r = g = b = 0.0
        for rule in rules:
            ps = rule.get("parts")
            if ps and short not in ps:
                continue
            fc = rule.get("face")
            if fc is not None and Vector(fc).dot(n) < 0.4:
                continue
            w = _boxzone(p, rule["box"][0], rule["box"][1], rule.get("soft", 0.03))
            if w <= 0.0:
                continue
            e = rule.get("edge", 0.0)
            k = w * (1.0 - e + e * convex)
            v = rule.get("vary", 0.35)
            k *= (1.0 - v) + v * hash01(p, 3.0)
            r = max(r, rule.get("r", 0.0) * k)
            g = max(g, rule.get("g", 0.0) * k)
            b = max(b, rule.get("b", 0.0) * k)
        if dust_above is not None and up > 0.7 and p[2] >= dust_above and (dust_parts is None or short in dust_parts):
            b = max(b, dust * up * (0.75 + 0.25 * hash01(p, 7.0)))
        if damp_below is not None and p[2] < damp_below:
            r = max(r, damp * (1.0 - max(0.0, p[2]) / damp_below) * (0.7 + 0.3 * hash01(p, 5.0)))
        return (r, g, b)
    return f


def new_rig(name, role, kind="prop", reference=None):
    r = RG.Rig(name, name.replace("SM_L1_Back_", ""), role, kind=kind, reference=reference or [])
    r.lods = True
    r.instances = []          # dict(room, pos (level), yaw, solid, id, note)
    r.keep = []               # hiding volumes etc. the model must not enter (model frame)
    r.lights = []             # suggested lights, model frame
    r.states = {"rest": {}}
    return r


def inst(r, room_name, pos, yaw=0.0, solid=False, id=None, note=""):
    r.instances.append(dict(room=room_name, pos=tuple(pos), yaw=yaw, solid=solid, id=id, note=note))


def light(r, part, offset, kind, colour, intensity, rng, night, switched, note="", spot=None):
    """A suggested light for every instance of r: offset in the model frame; intensity in candela-like Unity units
    (URP point light intensity), range in metres; night: on in the night phase; switched: on a wall switch."""
    r.lights.append(dict(part=part, offset=tuple(offset), kind=kind, colour=colour, intensity=intensity, range=rng,
                         night=night, switched=switched, note=note, spot_angle=spot))


def label(p, text, centre, normal, up, size, w, h, slot=PAPER, ink=INK, t=0.0001):
    n = Vector(normal).normalized()
    u = Vector(up)
    u = (u - n * u.dot(n)).normalized()
    x = u.cross(n)
    fr = S.frame(centre, x, u)
    for _ in range(10):
        try:
            S.label(p, text, size, slot, ink, w, h, t, at=fr, resolution=2, width=w * 0.94, core=False)
            return
        except ValueError as e:
            if "larger than its plate" not in str(e):
                raise
            size *= 0.85
    raise ValueError(f"label '{text}' does not fit {w} x {h}")


def carton(p, x0, y0, z0, x1, y1, z1, slot=CARD, tape=True):
    """A closed corrugated box, two top flaps meeting along x, tape over the seam (Batch03 _carton)."""
    bx(p, (x0, y0, z0), (x1, y1, z1 - 0.004), slot, bev=0.003)
    ym = (y0 + y1) / 2
    bx(p, (x0 + 0.002, y0 + 0.002, z1 - 0.004), (x1 - 0.002, ym - 0.001, z1), slot, bev=0.0)
    bx(p, (x0 + 0.002, ym + 0.001, z1 - 0.004), (x1 - 0.002, y1 - 0.002, z1), slot, bev=0.0)
    if tape:
        bx(p, (x0 - 0.0005, ym - 0.024, z1), (x1 + 0.0005, ym + 0.024, z1 + 0.0004), PM, bev=0.0, core=False)
        for xe in (x0, x1):
            xa, xb = (xe - 0.0004, xe) if xe == x0 else (xe, xe + 0.0004)
            bx(p, (xa, ym - 0.024, z1 - 0.07), (xb, ym + 0.024, z1 + 0.0004), PM, bev=0.0, core=False)


def archive(p, x0, y0, z0, x1, y1, z1):
    bx(p, (x0 + 0.003, y0 + 0.003, z0), (x1 - 0.003, y1 - 0.003, z1 - 0.004), PAPER, bev=0.002)
    bx(p, (x0, y0, z1 - 0.04), (x1, y1, z1), PAPER, bev=0.002)
    xc = (x0 + x1) / 2
    bx(p, (xc - 0.04, y1 - 0.0025, z1 - 0.11), (xc + 0.04, y1 - 0.0015, z1 - 0.085), PD, bev=0.0, core=False)


def angle_upright(p, x, y, sx, sy, z0, z1, slot=GV, a=0.035, t=0.002):
    xa, xb = sorted([x, x + sx * a])
    ya, yb = sorted([y, y + sy * t])
    bx(p, (xa, ya, z0), (xb, yb, z1), slot, bev=0.0005)
    xa, xb = sorted([x, x + sx * t])
    ya, yb = sorted([y + sy * t, y + sy * a])
    bx(p, (xa, ya, z0), (xb, yb, z1), slot, bev=0.0005)


def pipe(p, pts, r, slot, segs=8, joints=True, core=False):
    """A pipe along a polyline of model points, a fitting sleeve at each bend."""
    for a, b in zip(pts[:-1], pts[1:]):
        p.cyl(a, b, r, slot, segs=segs, core=core)
    if joints:
        for q in pts[1:-1]:
            p.cyl((q[0], q[1], q[2] - r * 1.4), (q[0], q[1], q[2] + r * 1.4), r * 1.3, slot, segs=segs, core=core)


def saddles(p, a, b, r, slot=GV, every=0.8):
    """Clip sleeves along a straight run a->b."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    if L < 0.2:
        return
    n = max(1, int(L / every))
    d = (b - a).normalized()
    for i in range(n):
        q = a + d * (L * (i + 0.5) / n)
        p.cyl(q - d * 0.01, q + d * 0.01, r * 1.35, slot, segs=8, core=False)
