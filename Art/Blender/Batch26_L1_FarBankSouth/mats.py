"""Stand-in materials for Batch26_L1_FarBankSouth (BRIEF 5).

The L1 exterior slots belong to the kit agent (feature/M6-art-l1-kit); until that is merged this batch renders with
stand-ins of the same names, colours sampled from the concept image and views B and D. NEW lists the slots only this
zone needs. Node trees are for the review renders only; the slot name is the contract.
"""

import bpy

from drylib.materials import hex_lin

# slot: albedo sRGB, metallic, smoothness (wet look), kind
KIT = {
    "Brick_RedBrown":     ("#6A4536", 0.0, 0.42, "brick"),
    "Stone_Dressed":      ("#9C9584", 0.0, 0.40, "stone"),
    "Slate_Roof":         ("#46494E", 0.0, 0.62, "slate"),
    "Clay_Ridge":         ("#7E4632", 0.0, 0.45, "plain"),
    "Clay_Pot":           ("#9A5536", 0.0, 0.40, "plain"),
    "Lead_Sheet":         ("#5A5F64", 0.3, 0.45, "plain"),
    "Timber_Painted_Dark": ("#2E3431", 0.0, 0.48, "plain"),
    "Timber_Painted_Light": ("#D6D2C6", 0.0, 0.48, "plain"),
    "Glass_Window":       ("#1C2226", 0.0, 0.94, "glass"),
    "Cast_Iron_Black":    ("#1E1F21", 0.4, 0.50, "plain"),
    "Stone_Flag":         ("#7A746A", 0.0, 0.62, "stone"),
    "Stone_Quay":         ("#6A665C", 0.0, 0.50, "quay"),
    "Concrete_Slab":      ("#8A8882", 0.0, 0.40, "plain"),
    "Foliage_Autumn":     ("#8A5526", 0.0, 0.30, "leaf"),
    "Foliage_Green":      ("#4A5630", 0.0, 0.30, "leaf"),
    "Bark":               ("#463D35", 0.0, 0.30, "plain"),
    "Water_Canal":        ("#141A19", 0.0, 0.96, "water"),
    "Emit_Window_Warm":   ("#FFC27A", 0.0, 0.80, "emit"),
    "Emit_Lamp_Warm":     ("#FFD49A", 0.0, 0.80, "emit"),
}
NEW = {
    "Setts_Gravel":     ("#5C574F", 0.0, 0.55, "stone", "towpath surface: gravel over worn setts, wet"),
    "Grass_Wet":        ("#4A5332", 0.0, 0.35, "leaf", "rough grass and earth: towpath edge, gardens, tree gap"),
    "Paint_Boat_Green": ("#2C4536", 0.0, 0.55, "plain", "narrowboat cabin sides, gloss coach paint"),
    "Paint_Boat_Black": ("#1C1E1F", 0.0, 0.50, "plain", "narrowboat hull and roof edge, bitumen black"),
    "Paint_Boat_Red":   ("#7A2A22", 0.0, 0.55, "plain", "narrowboat rubbing band and cabin coach line"),
    "Brass_Aged":       ("#9C7E45", 1.0, 0.55, "plain", "narrowboat window frames, handrails, tiller arm"),
}
EMIT = {"Emit_Window_Warm": ("#FFB866", 3.0), "Emit_Lamp_Warm": ("#FFD08A", 30.0)}


def _node(nt, kind, **inp):
    n = nt.nodes.new(kind)
    for k, v in inp.items():
        n.inputs[k].default_value = v
    return n


def _mix(nt, a, b, fac):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    s = {k.identifier: k for k in list(n.inputs) + list(n.outputs)}
    for sock, val in (("A_Color", a), ("B_Color", b)):
        if isinstance(val, tuple):
            s[sock].default_value = val
        else:
            nt.links.new(val, s[sock])
    if isinstance(fac, float):
        s["Factor_Float"].default_value = fac
    else:
        nt.links.new(fac, s["Factor_Float"])
    return s["Result_Color"]


def build(name, albedo, metal, smooth, kind):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    base = hex_lin(albedo)
    b.inputs["Base Color"].default_value = base
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = 1.0 - smooth
    m.diffuse_color = base
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    wz = sep.outputs["Z"]
    col = None
    if kind in ("brick", "slate", "stone", "quay"):
        uvm = nt.nodes.new("ShaderNodeUVMap")
        uvm.uv_map = "UVMap"
        mp = _node(nt, "ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (2.0, 2.0, 2.0)      # architecture UVs are 0.5 per metre
        nt.links.new(uvm.outputs["UV"], mp.inputs["Vector"])
        dims = {"brick": (0.225, 0.075, 0.01, 0.6), "slate": (0.4, 0.2, 0.012, 0.5),
                "stone": (0.6, 0.3, 0.008, 0.5), "quay": (0.9, 0.45, 0.015, 0.5)}[kind]
        br = _node(nt, "ShaderNodeTexBrick", Scale=1.0, **{"Mortar Size": dims[2], "Brick Width": dims[0],
                                                             "Row Height": dims[1], "Bias": 0.0})
        br.offset = dims[3]
        nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
        c1 = hex_lin(albedo)
        c2 = tuple(x * 0.72 for x in c1[:3]) + (1.0,)
        mortar = {"brick": hex_lin("#77706A"), "slate": hex_lin("#2E3033"), "stone": hex_lin("#6E685E"),
                  "quay": hex_lin("#4A4840")}[kind]
        br.inputs["Color1"].default_value = c1
        br.inputs["Color2"].default_value = c2
        br.inputs["Mortar"].default_value = mortar
        col = br.outputs["Color"]
        nz = _node(nt, "ShaderNodeTexNoise", Scale=0.35, Detail=4.0)
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position = 0.35
        r.color_ramp.elements[1].position = 0.75
        r.color_ramp.elements[0].color = (0.62, 0.62, 0.6, 1)
        r.color_ramp.elements[1].color = (1.05, 1.02, 1.0, 1)
        nt.links.new(nz.outputs["Fac"], r.inputs["Fac"])
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        s = {k.identifier: k for k in list(mul.inputs) + list(mul.outputs)}
        s["Factor_Float"].default_value = 1.0
        nt.links.new(col, s["A_Color"])
        nt.links.new(r.outputs["Color"], s["B_Color"])
        col = s["Result_Color"]
    elif kind == "leaf":
        # leaf clumps: small cells (voronoi) with dark gaps between them, a broad colour drift, strong bump
        nz = _node(nt, "ShaderNodeTexNoise", Scale=0.8, Detail=4.0)
        nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = tuple(x * 0.6 for x in base[:3]) + (1.0,)
        r.color_ramp.elements[1].color = tuple(min(x * 1.3, 1.0) for x in base[:3]) + (1.0,)
        nt.links.new(nz.outputs["Fac"], r.inputs["Fac"])
        vor = _node(nt, "ShaderNodeTexVoronoi", Scale=7.0)
        nt.links.new(geo.outputs["Position"], vor.inputs["Vector"])
        gaps = nt.nodes.new("ShaderNodeValToRGB")
        gaps.color_ramp.elements[0].position = 0.15
        gaps.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        gaps.color_ramp.elements[1].position = 0.55
        gaps.color_ramp.elements[1].color = (0.18, 0.18, 0.18, 1.0)
        nt.links.new(vor.outputs["Distance"], gaps.inputs["Fac"])
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        s = {k.identifier: k for k in list(mul.inputs) + list(mul.outputs)}
        s["Factor_Float"].default_value = 1.0
        nt.links.new(r.outputs["Color"], s["A_Color"])
        nt.links.new(gaps.outputs["Color"], s["B_Color"])
        col = s["Result_Color"]
        bump = _node(nt, "ShaderNodeBump", Strength=1.0, Distance=0.25)
        nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    elif kind == "water":
        nz = _node(nt, "ShaderNodeTexNoise", Scale=1.5, Detail=3.0)
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        bump = _node(nt, "ShaderNodeBump", Strength=0.08, Distance=0.05)
        nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    elif kind == "glass":
        b.inputs["Specular IOR Level"].default_value = 0.6
    elif kind == "emit":
        hexc, strength = EMIT[name]
        b.inputs["Emission Color"].default_value = hex_lin(hexc)
        b.inputs["Emission Strength"].default_value = strength
        b.inputs["Base Color"].default_value = hex_lin(hexc)
    if col is not None and kind in ("brick", "stone", "quay", "slate"):
        # wet and dark at the waterline (world height), as the brief's images show
        wet = _node(nt, "ShaderNodeMapRange", **{"From Min": -1.2, "From Max": -2.0})
        nt.links.new(wz, wet.inputs["Value"])
        col = _mix(nt, col, tuple(x * 0.45 for x in base[:3]) + (1.0,), wet.outputs["Result"])
    if col is not None:
        nt.links.new(col, b.inputs["Base Color"])
    return m


def build_all():
    mats = {}
    for k, (a, me, s, kind) in KIT.items():
        mats[k] = build(k, a, me, s, kind)
    for k, (a, me, s, kind, _) in NEW.items():
        mats[k] = build(k, a, me, s, kind)
    for k, (a, s) in {"SET_Context": ("#8A8884", 0.3), "SET_Road": ("#3A3B3D", 0.75),
                      "SET_Pave": ("#77736C", 0.6)}.items():
        mats[k] = build(k, a, 0.0, s, "plain")
    return mats


def set_emission(mats, k):
    for name, (hexc, strength) in EMIT.items():
        b = mats[name].node_tree.nodes.get("Principled BSDF")
        b.inputs["Emission Strength"].default_value = strength * k