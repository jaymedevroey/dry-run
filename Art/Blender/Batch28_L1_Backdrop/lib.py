"""Batch 28 helpers: mesh builder in level coordinates, review materials with distance haze, export.

Level frame (docs/level/L1_block.json): x east, y up, z north, metres. Blender authoring frame: (x, z, y).
"""

import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

from drylib import export as EX


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lin(h, a=1.0):
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (a,)


def B(p):
    """level (x, y, z) -> Blender (x, z, y)"""
    return Vector((p[0], p[2], p[1]))

# ---------------------------------------------------------------- material slots
# kit: stand-ins for the kit agent's slots (feature/M6-art-l1-kit), colours sampled from concept_01.
# new: slots only this zone needs (listed in the report).
SLOTS = {
    "Brick_RedBrown":      dict(albedo="#7A4A3A", smooth=0.22, kind="brick", src="kit"),
    "Render_Buff":         dict(albedo="#A89C86", smooth=0.18, kind="stain", src="kit"),
    "Render_White":        dict(albedo="#C4C0B6", smooth=0.18, kind="stain", src="kit"),
    "Stone_Ashlar_Buff":   dict(albedo="#9A9080", smooth=0.20, kind="ashlar", src="kit"),
    "Stone_Dressed":       dict(albedo="#ABA392", smooth=0.22, kind="stain", src="kit"),
    "Stone_Quay":          dict(albedo="#857D70", smooth=0.30, kind="ashlar", src="kit"),
    "Slate_Roof":          dict(albedo="#4A4D52", smooth=0.45, kind="slate", src="kit"),
    "Clay_Ridge":          dict(albedo="#8A4E3A", smooth=0.30, kind="plain", src="kit"),
    "Clay_Pot":            dict(albedo="#B0623E", smooth=0.28, kind="stain", src="kit"),
    "Lead_Sheet":          dict(albedo="#6C7074", smooth=0.35, kind="plain", src="kit"),
    "Timber_Painted_Dark": dict(albedo="#33383A", smooth=0.40, kind="plain", src="kit"),
    "Glass_Window":        dict(albedo="#2A3034", smooth=0.90, kind="plain", src="kit"),
    "Cast_Iron_Black":     dict(albedo="#2A2B2C", smooth=0.40, kind="plain", src="kit"),
    "Asphalt":             dict(albedo="#45464A", smooth=0.62, kind="wetnoise", src="kit"),
    "Stone_Flag":          dict(albedo="#7E786C", smooth=0.55, kind="wetnoise", src="kit"),
    "Concrete_Slab":       dict(albedo="#85837E", smooth=0.45, kind="wetnoise", src="kit"),
    "Foliage_Autumn":      dict(albedo="#5C5832", smooth=0.25, kind="foliage", src="kit"),
    "Foliage_Green":       dict(albedo="#38432A", smooth=0.30, kind="foliage", src="kit"),
    "Bark":                dict(albedo="#4A4038", smooth=0.20, kind="stain", src="kit"),
    "Emit_Window_Warm":    dict(albedo="#D9B27A", smooth=0.50, kind="emit", emit="#FFC88A", strength=3.0, src="kit"),
    "Emit_Lamp_Warm":      dict(albedo="#E0C59A", smooth=0.50, kind="emit", emit="#FFB467", strength=10.0, src="kit"),
    "Galvanised":          dict(albedo="#8E9294", metallic=1.0, smooth=0.38, kind="plain", src="existing",
                                note="overhead-line masts and cantilevers, lineside fence"),
    "Grass_Wet":           dict(albedo="#4C5236", smooth=0.35, kind="grass", src="new",
                                note="wet rough grass: lawns, verges, fields and the embankment's east slope"),
    "Ground_Earth":        dict(albedo="#4E4438", smooth=0.30, kind="wetnoise", src="new",
                                note="bare wet earth and leaf litter: garden beds, the foot of hedges"),
    "Ballast":             dict(albedo="#4A4541", smooth=0.25, kind="ballast", src="new",
                                note="railway track ballast, grey-brown granite chips, rust-stained"),
    "Track_Sleepers":      dict(albedo="#4C4743", smooth=0.25, kind="sleepers", src="new",
                                note="concrete sleepers in ballast as material: a pale stripe every 0.65 m along the track"),
    "Steel_Rail":          dict(albedo="#5C4A40", metallic=0.7, smooth=0.45, kind="plain", src="new",
                                note="rusty rail web and foot, the running head bright with wet"),
    "Wire_Copper_Aged":    dict(albedo="#4A4642", metallic=1.0, smooth=0.40, kind="plain", src="new",
                                note="overhead contact and catenary wire, darkened copper"),
    "Roof_Felt":           dict(albedo="#2F3133", smooth=0.30, kind="plain", src="new",
                                note="bitumen felt on sheds and flat outshot roofs"),
    "Facade_Brick_Windowed": dict(albedo="#6E4536", smooth=0.25, kind="windowed", src="new",
                                note="far terrace walls: red-brown brick with 2 over 2 sash windows painted in, 2.4 m bays, two storeys"),
    "Facade_Render_Windowed": dict(albedo="#9C9282", smooth=0.22, kind="windowed", src="new",
                                note="as Facade_Brick_Windowed on buff render"),
    "Foliage_Autumn_Rust": dict(albedo="#6A4228", smooth=0.25, kind="foliage", src="new",
                                note="rust-brown autumn crowns (K04, beech, cherry)"),
    "Foliage_Autumn_Yellow": dict(albedo="#7A6A36", smooth=0.25, kind="foliage", src="new",
                                note="yellow-brown autumn crowns (K05, limes, birches)"),
    "Ivy_Carpet":          dict(albedo="#3E4A2A", smooth=0.30, kind="foliage", src="new",
                                note="continuous ivy and bramble carpet on the railway embankment (K10): dark wet green, "
                                     "brown bramble patches; a mesh skin, not a stand-in for library plants"),
    "Bramble_Carpet":      dict(albedo="#564B32", smooth=0.25, kind="foliage", src="new",
                                note="bramble and dead bracken patches in the embankment's ivy carpet (K10): olive-brown"),
    "Emit_Signal_Red":     dict(albedo="#5A1F1C", smooth=0.70, kind="emit", emit="#FF2A1A", strength=4.0, src="new",
                                note="railway signal aspect, red lens: lit day and night"),
    "Emit_Signal_Green":   dict(albedo="#1C4A2E", smooth=0.70, kind="emit", emit="#3DFF9A", strength=4.0, src="new",
                                note="railway signal aspect, green lens: lit day and night"),
}

HAZE = {"day": "#8C8D90", "night": "#1C1E24"}
HAZE_START = 60.0
HAZE_SCALE = {"day": 230.0, "night": 140.0}
HAZE_MAX = 0.93

def _n(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _math(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _mix(nt, a, b, fac, blend="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend
    s = {k.identifier: k for k in list(m.inputs) + list(m.outputs)}
    for sock, v in (("A_Color", a), ("B_Color", b)):
        if isinstance(v, tuple):
            s[sock].default_value = v
        else:
            nt.links.new(v, s[sock])
    if isinstance(fac, (int, float)):
        s["Factor_Float"].default_value = fac
    else:
        nt.links.new(fac, s["Factor_Float"])
    return s["Result_Color"]


def _shade(c, k):
    return tuple(min(1.0, x * k) for x in c[:3]) + (1.0,)


def _uv(nt):
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sep.inputs["Vector"])
    return uv.outputs["UV"], sep.outputs["X"], sep.outputs["Y"]


def build_material(name, spec, mode="day"):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    base = lin(spec["albedo"])
    m.diffuse_color = base
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = 1.0 - spec["smooth"]
    kind = spec["kind"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    col = None
    if kind not in ("plain", "emit"):
        scale = {"foliage": 1.6, "grass": 0.35, "stain": 0.8, "wetnoise": 0.5, "ballast": 3.0}.get(kind, 0.6)
        nz = _n(nt, "ShaderNodeTexNoise", Scale=scale, Detail=6.0, Roughness=0.6)
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        amp = {"foliage": (0.62, 1.3), "grass": (0.7, 1.25), "ballast": (0.8, 1.2)}.get(kind, (0.82, 1.12))
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = _shade(base, amp[0])
        r.color_ramp.elements[0].position = 0.3
        r.color_ramp.elements[1].color = _shade(base, amp[1])
        r.color_ramp.elements[1].position = 0.7
        nt.links.new(nz.outputs["Fac"], r.inputs["Fac"])
        col = r.outputs["Color"]
    if kind in ("brick", "windowed", "ashlar"):
        uvv, u, v = _uv(nt)
        dims = {"ashlar": (0.006, 0.225, 0.075)}.get(kind, (0.003, 0.1125, 0.0375))
        br = _n(nt, "ShaderNodeTexBrick", Scale=1.0, **{"Mortar Size": dims[0], "Brick Width": dims[1], "Row Height": dims[2]})
        nt.links.new(uvv, br.inputs["Vector"])
        br.inputs["Color1"].default_value = (1, 1, 1, 1)
        br.inputs["Color2"].default_value = (0.84, 0.84, 0.84, 1)
        br.inputs["Mortar"].default_value = (1.35, 1.35, 1.3, 1) if kind != "ashlar" else (0.75, 0.75, 0.75, 1)
        col = _mix(nt, col, br.outputs["Color"], 1.0, "MULTIPLY")
        if kind == "windowed":
            fu = _math(nt, "FRACT", _math(nt, "DIVIDE", u, 1.2))
            colw = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", fu, 0.31), _math(nt, "LESS_THAN", fu, 0.69))
            low = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", v, 0.45), _math(nt, "LESS_THAN", v, 1.15))
            up = _math(nt, "MULTIPLY", _math(nt, "GREATER_THAN", v, 1.75), _math(nt, "LESS_THAN", v, 2.40))
            mask = _math(nt, "MULTIPLY", colw, _math(nt, "MAXIMUM", low, up))
            col = _mix(nt, col, lin("#2C3134"), mask)
    if kind == "slate":
        uvv, u, v = _uv(nt)
        rows = _math(nt, "FRACT", _math(nt, "MULTIPLY", v, 8.0))
        line = _math(nt, "LESS_THAN", rows, 0.12)
        col = _mix(nt, col, _shade(base, 0.6), _math(nt, "MULTIPLY", line, 0.7))
    if kind == "sleepers":
        uvv, u, v = _uv(nt)
        st = _math(nt, "FRACT", _math(nt, "DIVIDE", v, 0.325))
        col = _mix(nt, col, lin("#8A8680"), _math(nt, "LESS_THAN", st, 0.4))
    if col is not None:
        nt.links.new(col, bsdf.inputs["Base Color"])
    if kind == "emit":
        strength = spec["strength"] if mode == "night" else (spec["strength"] * 0.35 if "Signal" in name else 0.0)
        bsdf.inputs["Emission Color"].default_value = lin(spec["emit"])
        bsdf.inputs["Emission Strength"].default_value = strength
    if kind == "wetnoise":
        nz2 = _n(nt, "ShaderNodeTexNoise", Scale=0.15, Detail=3.0)
        nt.links.new(tc.outputs["Object"], nz2.inputs["Vector"])
        mr = _n(nt, "ShaderNodeMapRange", **{"From Min": 0.45, "From Max": 0.6, "To Min": 1.0 - spec["smooth"], "To Max": 0.08})
        nt.links.new(nz2.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    # distance haze: stands in for Unity fog in the review renders
    cam = nt.nodes.new("ShaderNodeCameraData")
    d = _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", cam.outputs["View Distance"], HAZE_START), 0.0)
    f = _math(nt, "SUBTRACT", 1.0, _math(nt, "EXPONENT", _math(nt, "DIVIDE", d, -HAZE_SCALE[mode])))
    f = _math(nt, "MINIMUM", f, HAZE_MAX)
    if kind == "emit" and mode == "night":
        f = _math(nt, "MULTIPLY", f, 0.45)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(HAZE[mode])
    em.inputs["Strength"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(f, mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def context_material(name, hexc, mode="day"):
    return build_material(name, dict(albedo=hexc, smooth=0.2, kind="plain"), mode)

# ---------------------------------------------------------------- mesh builder

class Mesh:
    """One export mesh, built in level coordinates."""

    def __init__(self, name, kind="architecture", ids=(), solid=False, night_only=False, role=""):
        self.name = name
        self.kind = kind
        self.ids = list(ids)
        self.solid = solid
        self.night_only = night_only
        self.role = role
        self.bm = bmesh.new()
        self.house = self.bm.faces.layers.int.new("house")
        self.slots = []
        self.obj = None
        self.pivot = (0.0, 0.0, 0.0)
        self.instances = []          # [(id, level position, yaw, scale)]
        self.recentre = True
        self.tag = 0

    def slot(self, s):
        if s not in SLOTS:
            raise KeyError(f"{self.name}: unknown slot {s}")
        if s not in self.slots:
            self.slots.append(s)
        return self.slots.index(s)

    def V(self, p):
        return self.bm.verts.new(B(p))

    def _fix(self, faces):
        vs = {v for f in faces for v in f.verts}
        cen = sum((v.co for v in vs), Vector()) / max(1, len(vs))
        for f in faces:
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - cen) < 0:
                f.normal_flip()
            if self.tag:
                f[self.house] = self.tag

    def poly(self, pts, slot, up=None):
        """one face from level points; up: wanted level normal direction to orient it"""
        vs = [self.V(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.slot(slot)
        f.normal_update()
        if up is not None and f.normal.dot(B(up)) < 0:
            f.normal_flip()
        return f

    def obox(self, cx, cz, y0, y1, hx, hz, yaw, slot, top=None, sides=None, bottom=True):
        """oriented box: half sizes hx (local x) and hz (local z); yaw in degrees about +y (0 along +z, 90 along +x).
        sides order: local -z face, +x face, +z face, -x face"""
        t = math.radians(yaw)
        c, s = math.cos(t), math.sin(t)
        fp = [(cx + lx * c + lz * s, cz - lx * s + lz * c) for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
        return self.prism(fp, y0, y1, slot, top=top, bottom=bottom, sides=sides)

    def prism(self, fp, y0, y1, slot, top=None, bottom=True, sides=None, top_y=None, bot_y=None):
        """vertical prism on a plan polygon fp [(x, z)]; sides: optional slot per edge; top_y/bot_y: per-vertex heights"""
        n = len(fp)
        lo = [self.V((p[0], y0 if bot_y is None else bot_y[i], p[1])) for i, p in enumerate(fp)]
        hi = [self.V((p[0], y1 if top_y is None else top_y[i], p[1])) for i, p in enumerate(fp)]
        faces = []
        for i in range(n):
            j = (i + 1) % n
            f = self.bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
            f.material_index = self.slot(sides[i] if sides else slot)
            faces.append(f)
        f = self.bm.faces.new(hi)
        f.material_index = self.slot(top or slot)
        faces.append(f)
        if bottom:
            f = self.bm.faces.new(list(reversed(lo)))
            f.material_index = self.slot(slot)
            faces.append(f)
        self._fix(faces)
        return faces

    def hull(self, pts, slot_fn):
        """closed convex hull of level points; slot_fn(level normal) -> slot"""
        vs = [self.V(p) for p in pts]
        res = bmesh.ops.convex_hull(self.bm, input=vs, use_existing_faces=False)
        faces = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)]
        for f in faces:
            f.normal_update()
            n = f.normal
            f.material_index = self.slot(slot_fn((n.x, n.z, n.y)))
            if self.tag:
                f[self.house] = self.tag
        loose = [v for v in vs if v.is_valid and not v.link_faces]
        if loose:
            bmesh.ops.delete(self.bm, geom=loose, context="VERTS")
        return faces

    def cyl(self, p0, p1, r, slot, segs=6, caps=True, r1=None):
        p0, p1 = B(p0), B(p1)
        a = p1 - p0
        if a.length < 1e-6:
            return
        a.normalize()
        helper = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
        u = helper.cross(a).normalized()
        v = a.cross(u)
        r1 = r if r1 is None else r1
        ring0, ring1 = [], []
        for i in range(segs):
            t = 2 * math.pi * i / segs
            d = u * math.cos(t) + v * math.sin(t)
            ring0.append(self.bm.verts.new(p0 + d * r))
            ring1.append(self.bm.verts.new(p1 + d * r1))
        m = self.slot(slot)
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            f = self.bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
            f.material_index = m
            faces.append(f)
        if caps:
            for ring in (ring0, ring1):
                f = self.bm.faces.new(ring)
                f.material_index = m
                faces.append(f)
        self._fix(faces)

    def blob(self, c, radii, slot, subdiv=1, seed=0, rough=0.2, flat_bottom=0.45):
        """a foliage mass: icosphere scaled by radii (level x, y, z), jittered, flattened underneath"""
        rnd = random.Random(seed)
        tmp = bmesh.new()
        bmesh.ops.create_icosphere(tmp, subdivisions=subdiv, radius=1.0)
        vmap = {}
        for v in tmp.verts:
            p = v.co
            k = 1.0 + rnd.uniform(-rough, rough)
            x, y, z = p.x * k, p.z * k, p.y * k
            if y < -flat_bottom:
                y = -flat_bottom + (y + flat_bottom) * 0.35
            vmap[v] = self.V((c[0] + x * radii[0], c[1] + y * radii[1], c[2] + z * radii[2]))
        m = self.slot(slot)
        faces = []
        for f in tmp.faces:
            nf = self.bm.faces.new([vmap[v] for v in f.verts])
            nf.material_index = m
            faces.append(nf)
        tmp.free()
        self._fix(faces)

    def tri_count(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)

    def bounds(self):
        xs = [v.co.x for v in self.bm.verts]
        ys = [v.co.y for v in self.bm.verts]
        zs = [v.co.z for v in self.bm.verts]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def finish(mesh, coll, mats):
    """pivot at the plan centre of the bounds on their base (ART_PIPELINE 2) for merged pieces; instance models keep
    their authored origin. Then drylib's triangulation, UVs (architecture 512 px/m), normals and slots."""
    if mesh.recentre:
        (x0, y0, z0), (x1, y1, z1) = mesh.bounds()
        piv = Vector((round((x0 + x1) / 2, 1), round((y0 + y1) / 2, 1), round(z0, 1)))
        for v in mesh.bm.verts:
            v.co -= piv
        mesh.pivot = (piv.x, piv.z, piv.y)
        mesh.instances = [(",".join(mesh.ids), mesh.pivot, 0.0, 1.0)]
    EX.finish(mesh, coll, mats)
    return mesh.obj