"""Batch 21 materials: stand-ins for the L1 kit slots this zone uses (until feature/M6-art-l1-kit is merged).

Same slot names as the kit (BRIEF 5). Albedos sampled from the concept image (wet, overcast). The node trees exist
only for the review renders (architecture UVs: 0.5 UV per metre, ART_PIPELINE 2): coursing, flag joints and staining are material and vertex colour (`Col`: R wet and
dark, G algae and moss, B soot streak; A 1).
"""

import bpy

from drylib.materials import hex_lin

# slot: albedo (sRGB), metallic, smoothness, what
SLOTS = {
    "Stone_Quay":      ("#857E70", 0.0, 0.40, "quay wall blocks, coursed rubble ashlar, weathered grey-buff"),
    "Stone_Dressed":   ("#958C7C", 0.0, 0.45, "coping stones (dressed granite-sandstone), wet"),
    "Stone_Flag":      ("#867A68", 0.0, 0.50, "sandstone paving flags, wet"),
    "Granite_Kerb":    ("#7A7874", 0.0, 0.45, "granite kerb"),
    "Cast_Iron_Black": ("#232426", 0.0, 0.42, "painted cast iron and black steel (railing, ladder, rings, outlet)"),
    "Water_Canal":     ("#38413B", 0.0, 0.93, "canal water stand-in: dark, still, reflective"),
}


def _n(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _link(nt, a, b):
    nt.links.new(a, b)


def _mix(nt, a, b, fac, blend="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend
    _link(nt, fac, m.inputs[0]) if not isinstance(fac, float) else None
    if isinstance(fac, float):
        m.inputs[0].default_value = fac
    for sock, val in ((6, a), (7, b)):
        if isinstance(val, tuple):
            m.inputs[sock].default_value = val
        else:
            _link(nt, val, m.inputs[sock])
    return m.outputs[2]


def _ramp(nt, fac, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    els = r.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for e, (p, c) in zip(els, stops):
        e.position = p
        e.color = hex_lin(c) if isinstance(c, str) else c
    _link(nt, fac, r.inputs["Fac"])
    return r


def _base(name, albedo, smooth, metallic=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = hex_lin(albedo)
    b.inputs["Roughness"].default_value = 1.0 - smooth
    b.inputs["Metallic"].default_value = metallic
    _link(nt, b.outputs["BSDF"], out.inputs["Surface"])
    m.diffuse_color = hex_lin(albedo)
    return m, nt, b


def _uv(nt, scale=(1, 1, 1)):
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    _link(nt, uv.outputs["UV"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _vcol(nt):
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Col"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    _link(nt, a.outputs["Color"], sep.inputs["Color"])
    return sep


def _bump(nt, b, height, strength, dist=0.01):
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = dist
    _link(nt, height, bp.inputs["Height"])
    _link(nt, bp.outputs["Normal"], b.inputs["Normal"])


def _masonry(name, albedo, smooth, brick, mortar_col, tones, wet_col, algae_col, bump=0.5, puddles=False):
    """Blocks on the export UVs (metres) with mortar joints, per-block tone, grime and the vertex colour stains."""
    m, nt, b = _base(name, albedo, smooth)
    vec = _uv(nt)
    bt = nt.nodes.new("ShaderNodeTexBrick")
    bt.offset = brick.get("offset", 0.5)
    bt.offset_frequency = 2
    bt.squash = brick.get("squash", 1.0)
    bt.squash_frequency = brick.get("squash_freq", 2)
    bt.inputs["Scale"].default_value = 1.0
    bt.inputs["Mortar Size"].default_value = brick["mortar"]
    bt.inputs["Mortar Smooth"].default_value = 0.25
    bt.inputs["Bias"].default_value = 0.0
    bt.inputs["Brick Width"].default_value = brick["w"]
    bt.inputs["Row Height"].default_value = brick["h"]
    bt.inputs["Color1"].default_value = hex_lin(tones[0])
    bt.inputs["Color2"].default_value = hex_lin(tones[1])
    bt.inputs["Mortar"].default_value = hex_lin(mortar_col)
    _link(nt, vec, bt.inputs["Vector"])
    # weathering: large blotches and fine grain
    n1 = _n(nt, "ShaderNodeTexNoise", Scale=1.3, Detail=6.0, Roughness=0.6)
    _link(nt, vec, n1.inputs["Vector"])
    n2 = _n(nt, "ShaderNodeTexNoise", Scale=38.0, Detail=4.0, Roughness=0.7)
    _link(nt, vec, n2.inputs["Vector"])
    blot = _ramp(nt, n1.outputs["Fac"], [(0.38, "#000000"), (0.68, "#FFFFFF")])
    col = _mix(nt, bt.outputs["Color"], _shade(tones[1], 0.78), blot.outputs["Color"], "MIX")
    grain = _ramp(nt, n2.outputs["Fac"], [(0.3, (0.74, 0.74, 0.74, 1)), (0.7, (1.12, 1.12, 1.12, 1))])
    col = _mix(nt, col, grain.outputs["Color"], 1.0, "MULTIPLY")
    sep = _vcol(nt)
    col = _mix(nt, col, hex_lin(algae_col), sep.outputs["Green"], "MIX")
    col = _mix(nt, col, hex_lin(wet_col), sep.outputs["Red"], "MIX")
    soot = _mix(nt, col, hex_lin("#2E2C28"), sep.outputs["Blue"], "MIX")
    _link(nt, soot, b.inputs["Base Color"])
    # roughness: mortar rougher, wet darker parts glossier; puddles on the flags
    rough = _ramp(nt, bt.outputs["Fac"], [(0.0, (1 - smooth, 0, 0, 1)), (1.0, (0.85, 0, 0, 1))])
    r = rough.outputs["Color"]
    if puddles:
        n3 = _n(nt, "ShaderNodeTexNoise", Scale=0.35, Detail=3.0, Roughness=0.5)
        _link(nt, vec, n3.inputs["Vector"])
        pr = _ramp(nt, n3.outputs["Fac"], [(0.52, "#FFFFFF"), (0.60, "#000000")])
        r = _mix(nt, r, (0.06, 0.06, 0.06, 1), pr.outputs["Color"], "MULTIPLY")
        wetd = _ramp(nt, n3.outputs["Fac"], [(0.45, (1, 1, 1, 1)), (0.6, (0.72, 0.72, 0.72, 1))])
        soot2 = _mix(nt, soot, wetd.outputs["Color"], 1.0, "MULTIPLY")
        _link(nt, soot2, b.inputs["Base Color"])
    _link(nt, r, b.inputs["Roughness"])
    h = _mix(nt, bt.outputs["Fac"], n2.outputs["Fac"], 0.25, "MIX")
    inv = nt.nodes.new("ShaderNodeInvert")
    _link(nt, h, inv.inputs["Color"])
    _bump(nt, b, inv.outputs["Color"], bump, 0.006)
    return m


def _shade(h, k):
    c = hex_lin(h)
    return (c[0] * k, c[1] * k, c[2] * k, 1.0)


def build_all():
    mats = {}
    mats["Stone_Quay"] = _masonry("Stone_Quay", SLOTS["Stone_Quay"][0], SLOTS["Stone_Quay"][2],
                                  dict(w=0.25, h=0.12, mortar=0.005, offset=0.5, squash=0.7, squash_freq=3),
                                  "#66625A", ("#978F80", "#857D6D"), "#55534A", "#46522F")
    mats["Stone_Dressed"] = _masonry("Stone_Dressed", SLOTS["Stone_Dressed"][0], SLOTS["Stone_Dressed"][2],
                                     dict(w=20.0, h=20.0, mortar=0.0), "#5A564C", ("#A59D8D", "#978F7F"),
                                     "#6C665A", "#4E5A38", bump=0.25)
    mats["Stone_Flag"] = _masonry("Stone_Flag", SLOTS["Stone_Flag"][0], SLOTS["Stone_Flag"][2],
                                  dict(w=0.26, h=0.21, mortar=0.004, offset=0.37, squash=0.7, squash_freq=3),
                                  "#4A443C", ("#877D6E", "#786F61"), "#5E574B", "#4E5A38", bump=0.35, puddles=True)
    m, nt, b = _base("Granite_Kerb", SLOTS["Granite_Kerb"][0], SLOTS["Granite_Kerb"][2])
    n = _n(nt, "ShaderNodeTexNoise", Scale=180.0, Detail=2.0)
    r = _ramp(nt, n.outputs["Fac"], [(0.35, "#6A6966"), (0.65, "#8A8884")])
    _link(nt, r.outputs["Color"], b.inputs["Base Color"])
    mats["Granite_Kerb"] = m
    m, nt, b = _base("Cast_Iron_Black", SLOTS["Cast_Iron_Black"][0], SLOTS["Cast_Iron_Black"][2])
    n = _n(nt, "ShaderNodeTexNoise", Scale=60.0, Detail=3.0)
    r = _ramp(nt, n.outputs["Fac"], [(0.4, (0.45, 0, 0, 1)), (0.7, (0.68, 0, 0, 1))])
    _link(nt, r.outputs["Color"], b.inputs["Roughness"])
    mats["Cast_Iron_Black"] = m
    m, nt, b = _base("Water_Canal", SLOTS["Water_Canal"][0], SLOTS["Water_Canal"][2])
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Specular IOR Level"].default_value = 0.5
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 2.6, 1.0)
    _link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    w = _n(nt, "ShaderNodeTexNoise", Scale=1.1, Detail=4.0, Roughness=0.55)
    _link(nt, mp.outputs["Vector"], w.inputs["Vector"])
    _bump(nt, b, w.outputs["Fac"], 0.06, 0.05)
    mats["Water_Canal"] = m
    return mats


SET = {
    "SET_Asphalt": "#3A3B3D", "SET_Paving": "#7E7466", "SET_Facade": "#9A8E7A", "SET_Brick": "#7E4F40",
    "SET_Roof": "#45484C", "SET_Car": "#5A5C60", "SET_Dark": "#2A2A2A", "SET_Green": "#4A5638",
    "SET_Mud": "#4A4237", "SET_Glass": "#9AA3A3",
}


def build_set():
    mats = {}
    for k, h in SET.items():
        sm = 0.62 if k in ("SET_Asphalt", "SET_Paving") else (0.8 if k in ("SET_Car", "SET_Glass") else 0.25)
        mats[k] = _base(k, h, sm)[0]
        if k == "SET_Glass":
            mats[k].node_tree.nodes.get("Principled BSDF").inputs["Transmission Weight"].default_value = 0.92
    for k, (h, s) in {"SET_EmitLamp": ("#FFD9A0", 30.0), "SET_EmitWindow": ("#FFC98A", 6.0)}.items():
        m, nt, b = _base(k, h, 0.5)
        b.inputs["Emission Color"].default_value = hex_lin(h)
        b.inputs["Emission Strength"].default_value = s
        mats[k] = m
    return mats


def set_emission(mats, on):
    for k, s in (("SET_EmitLamp", 30.0), ("SET_EmitWindow", 6.0)):
        b = mats[k].node_tree.nodes.get("Principled BSDF")
        b.inputs["Emission Strength"].default_value = s if on else 0.0