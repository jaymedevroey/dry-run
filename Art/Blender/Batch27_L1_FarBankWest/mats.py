"""Batch27 materials: stand-ins for the L1 kit slots (drylib/materials.py on feature/M6-art-l1-kit owns them) and the
few slots only the west far bank needs. The slot name is the contract; these node trees exist for the review renders.

Albedos are sampled from view_C and view_B (overcast, wet) and kept inside ART_BIBLE 3.2 where it has a row.
"""

import bpy

from drylib.materials import _new, hex_lin

# name: albedo (sRGB), metallic, smoothness, review kind, owner ("kit" stand-in or "new" for this batch), note
SLOTS = {
    "Brick_RedBrown":      ("#7E4B3C", 0.0, 0.20, "brick",   "kit", "red-brown stock brick, soot-dark, mortar #9C9488"),
    "Stone_Dressed":       ("#9C9483", 0.0, 0.25, "stone",   "kit", "sills, copings, arch ring, string course"),
    "Slate_Roof":          ("#474B52", 0.0, 0.45, "slate",   "kit", "Welsh slate, wet"),
    "Clay_Ridge":          ("#7A4434", 0.0, 0.30, "plain",   "kit", "ridge and hip tiles"),
    "Clay_Pot":            ("#8E553E", 0.0, 0.25, "plain",   "kit", "chimney pots"),
    "Lead_Sheet":          ("#5F6366", 0.0, 0.35, "plain",   "kit", "flashings, rooflight kerbs"),
    "Timber_Painted_Dark": ("#3D4842", 0.0, 0.35, "boards",  "kit", "loading doors, hoist beams, gates (grey-green)"),
    "Glass_Window":        ("#1C2124", 0.0, 0.90, "glass",   "kit", "dark window glass"),
    "Cast_Iron_Black":     ("#25272A", 0.0, 0.45, "plain",   "kit", "gutters, downpipes, lamps, rails, hull"),
    "Stone_Quay":          ("#6A665E", 0.0, 0.30, "stone",   "kit", "quay wall and towpath edge blocks"),
    "Foliage_Autumn":      ("#7E6430", 0.0, 0.20, "foliage", "kit", "rust and olive autumn foliage"),
    "Foliage_Green":       ("#46532F", 0.0, 0.20, "foliage", "kit", "ivy, undergrowth"),
    "Bark":                ("#4A423A", 0.0, 0.15, "bark",    "kit", "trunks and branches"),
    "Water_Canal":         ("#1E2421", 0.0, 0.92, "water",   "kit", "canal water"),
    "Emit_Window_Warm":    ("#E8B878", 0.0, 0.60, "emit",    "kit", "lit window"),
    "Emit_Lamp_Warm":      ("#FFD9A0", 0.0, 0.60, "emit",    "kit", "street and wall lamps"),
    "Paint_Boat_Green":    ("#33503F", 0.0, 0.50, "plain",   "new", "narrowboat cabin sides, enamel"),
    "Paint_Boat_Maroon":   ("#6A2C2A", 0.0, 0.50, "plain",   "new", "narrowboat trim, window frames, coachlines"),
    "Canvas_Cover":        ("#4B4A40", 0.0, 0.15, "plain",   "new", "tarpaulin over the well deck"),
    "Gravel_Towpath":      ("#6C675D", 0.0, 0.30, "gravel",  "new", "towpath gravel with worn setts, wet, leaves"),
    "Grass_Bank":          ("#4C5436", 0.0, 0.15, "foliage", "new", "rough grass and earth of the banks and the hillside"),
}

EMIT_STRENGTH = {"Emit_Window_Warm": 2.2, "Emit_Lamp_Warm": 8.0}


def _tex_uvm(nt, scale=2.0):
    """Export UVs (metres x 0.5 for architecture, x 1 for props) scaled back towards metres."""
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = "UVMap"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(uvn.outputs["UV"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _obj(nt, s=1.0):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (s, s, s)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt, vec, scale, detail=3.0):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _mix(nt, a, b, fac):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    sock = lambda ident: next(k for k in list(n.inputs) + list(n.outputs) if k.identifier == ident)
    for ident, v in (("A_Color", a), ("B_Color", b)):
        if isinstance(v, tuple):
            sock(ident).default_value = v
        else:
            nt.links.new(v, sock(ident))
    if isinstance(fac, float):
        sock("Factor_Float").default_value = fac
    else:
        nt.links.new(fac, sock("Factor_Float"))
    return sock("Result_Color")


def _ramp(nt, fac, p0, p1):
    r = nt.nodes.new("ShaderNodeMapRange")
    r.inputs["From Min"].default_value = p0
    r.inputs["From Max"].default_value = p1
    nt.links.new(fac, r.inputs["Value"])
    return r.outputs["Result"]


def _shade(c, k):
    return (c[0] * k, c[1] * k, c[2] * k, 1.0)


def build_one(name, spec, uv_scale):
    albedo, metallic, smooth, kind = spec[:4]
    m, nt, bsdf, out = _new(name)
    base = hex_lin(albedo)
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = 1.0 - smooth
    m.diffuse_color = base
    col = None
    if kind == "brick":
        v = _tex_uvm(nt, uv_scale)
        b = nt.nodes.new("ShaderNodeTexBrick")
        b.offset = 0.5
        b.inputs["Scale"].default_value = 1.0
        b.inputs["Mortar Size"].default_value = 0.010
        b.inputs["Brick Width"].default_value = 0.225
        b.inputs["Row Height"].default_value = 0.075
        b.inputs["Color1"].default_value = _shade(base, 1.12)
        b.inputs["Color2"].default_value = _shade(base, 0.82)
        b.inputs["Mortar"].default_value = hex_lin("#8E877C")
        b.inputs["Bias"].default_value = 0.0
        nt.links.new(v, b.inputs["Vector"])
        soot = _ramp(nt, _noise(nt, _obj(nt, 0.35), 1.0, 4.0), 0.35, 0.75)
        col = _mix(nt, b.outputs["Color"], _shade(base, 0.62), soot)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = 0.004
        nt.links.new(b.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif kind == "slate":
        v = _tex_uvm(nt, uv_scale)
        w = nt.nodes.new("ShaderNodeTexWave")
        w.wave_type = "BANDS"
        w.bands_direction = "Y"
        w.wave_profile = "SAW"
        w.inputs["Scale"].default_value = 12.0
        w.inputs["Distortion"].default_value = 0.0
        nt.links.new(v, w.inputs["Vector"])
        moss = _ramp(nt, _noise(nt, _obj(nt, 1.0), 0.6, 3.0), 0.55, 0.8)
        c1 = _mix(nt, _shade(base, 1.08), _shade(base, 0.8), _ramp(nt, w.outputs["Fac"], 0.75, 1.0))
        col = _mix(nt, c1, hex_lin("#4E5236"), moss)
    elif kind in ("stone", "gravel", "bark", "foliage", "boards"):
        sc = {"stone": 3.0, "gravel": 9.0, "bark": 4.0, "foliage": 2.0, "boards": 6.0}[kind]
        k0, k1 = {"stone": (0.85, 1.12), "gravel": (0.8, 1.15), "bark": (0.75, 1.2), "foliage": (0.7, 1.3),
                  "boards": (0.85, 1.1)}[kind]
        f = _noise(nt, _obj(nt, 1.0), sc, 4.0)
        col = _mix(nt, _shade(base, k0), _shade(base, k1), _ramp(nt, f, 0.3, 0.7))
        if kind == "foliage":
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.7
            vor = nt.nodes.new("ShaderNodeTexVoronoi")
            vor.inputs["Scale"].default_value = 7.0
            nt.links.new(_obj(nt, 1.0), vor.inputs["Vector"])
            nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            col = _mix(nt, col, _shade(base, 0.55), _ramp(nt, vor.outputs["Distance"], 0.25, 0.6))
    elif kind == "water":
        bsdf.inputs["Roughness"].default_value = 0.04
        f = _noise(nt, _obj(nt, 1.0), 0.8, 2.0)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.04
        nt.links.new(_noise(nt, _obj(nt, 1.0), 3.0, 2.0), bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif kind == "glass":
        bsdf.inputs["Roughness"].default_value = 0.08
    elif kind == "emit":
        bsdf.inputs["Emission Color"].default_value = base
        bsdf.inputs["Emission Strength"].default_value = EMIT_STRENGTH.get(name, 4.0)
    if col is not None:
        nt.links.new(col, bsdf.inputs["Base Color"])
    return m


def build_all(uv_scale=2.0):
    return {name: build_one(name, spec, uv_scale) for name, spec in SLOTS.items()}


def set_emission(mats, k):
    for name, base in EMIT_STRENGTH.items():
        mats[name].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = base * k


def simple(name, hexc, rough=0.6, emit=None):
    m, nt, bsdf, out = _new(name)
    bsdf.inputs["Base Color"].default_value = hex_lin(hexc)
    bsdf.inputs["Roughness"].default_value = rough
    m.diffuse_color = hex_lin(hexc)
    if emit:
        bsdf.inputs["Emission Color"].default_value = hex_lin(hexc)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m