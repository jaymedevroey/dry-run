"""Material library: one Blender material per ART_BIBLE surface class (sections 3.2 and 4).

The slot name is the contract (ART_PIPELINE.md): every exported material slot carries one of the CLASSES keys, and the
Unity side maps that name to an art material. The Blender node trees exist only for the review renders; they follow
the albedo target (sRGB hex, mid of the 3.2 range), metallic and smoothness (roughness = 1 - smoothness) of section 4.
SET_* materials dress the review set (floor, walls, backdrop) and are never exported.
"""

import bpy

# class: albedo (sRGB, mid of the 3.2 range), metallic, smoothness (mid of the section 4 range), detail kind,
#        Unity material it maps to (Assets/_Project/Materials/Art, MaterialLibrary.cs).
CLASSES = {
    "Wood_Veneer":       dict(albedo="#7A573C", metallic=0.0, smooth=0.52, kind="wood",    unity="M_Prop (key Prop, Veneer)"),
    "Stainless_Brushed": dict(albedo="#B8BBBE", metallic=1.0, smooth=0.62, kind="brushed", unity="M_Grille (key Grille, Stainless)"),
    "Steel_Painted":     dict(albedo="#4A4F55", metallic=0.0, smooth=0.42, kind="paint",   unity="M_Door (key Door, SteelPainted)"),
    "Glass_Laminated":   dict(albedo="#DCEDE6", metallic=0.0, smooth=0.95, kind="glass",   unity="M_Glass (key Glass)"),
    "Fabric_Felt":       dict(albedo="#2E3A4A", metallic=0.0, smooth=0.10, kind="fabric",  unity="M_Fabric_Cloth (variant)"),
    "Galvanised":        dict(albedo="#A7ABAE", metallic=1.0, smooth=0.42, kind="spangle", unity="M_Galvanised_Shelving (variant)"),
    "Plastic_Dark":      dict(albedo="#2E3033", metallic=0.0, smooth=0.45, kind="plain",   unity="M_Device (key Device, Plastic)"),
    # Added for Batch02_Doors (new keys only: no batch 01 model uses them).
    "Steel_Painted_Worn": dict(albedo="#4A4F55", metallic=0.0, smooth=0.38, kind="worn",   unity="M_Steel_Painted_Worn (new variant: SteelPainted, back-of-house wear mask)"),
    "Plastic_White":     dict(albedo="#E2E2DC", metallic=0.0, smooth=0.50, kind="plain",   unity="M_Contact (key Contact, Plastic)"),
    "Plastic_Green":     dict(albedo="#2E9A4E", metallic=0.0, smooth=0.50, kind="plain",   unity="M_BreakGlass (key BreakGlass, Plastic)"),
}

GLASS_EDGE = "#B9D6C9"

SET = {
    "SET_Terrazzo": dict(albedo="#B9B3A8", smooth=0.72, kind="terrazzo"),
    "SET_Plaster":  dict(albedo="#DFDACF", smooth=0.30, kind="plain"),
    "SET_Ceiling":  dict(albedo="#D9D9D4", smooth=0.08, kind="plain"),
    "SET_Brick":    dict(albedo="#8C5544", smooth=0.20, kind="plain"),
    "SET_Paving":   dict(albedo="#97938D", smooth=0.28, kind="plain"),
    "SET_DoorLeaf": dict(albedo="#4A4F55", smooth=0.42, kind="plain"),
    "SET_Backdrop": dict(albedo="#7A7A78", smooth=0.15, kind="plain"),
    "SET_Label":    dict(albedo="#1C1C1C", smooth=0.10, kind="plain"),
    "SET_PlasterBack": dict(albedo="#C7C2B8", smooth=0.28, kind="plain"),
    "SET_Vinyl":    dict(albedo="#7A7A72", smooth=0.45, kind="plain"),
    "SET_Concrete": dict(albedo="#959390", smooth=0.38, kind="plain"),
    "SET_Prop":     dict(albedo="#8E8C88", smooth=0.30, kind="plain"),
    "SET_Dark":     dict(albedo="#2A2A2A", smooth=0.20, kind="plain"),
}


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h, a=1.0):
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (a,)


def _new(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, bsdf, out


def _coords(nt, scale):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp


def _ramp(nt, fac, c0, c1):
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = c0
    r.color_ramp.elements[1].color = c1
    nt.links.new(fac, r.inputs["Fac"])
    return r


def _shade(c, k):
    return (c[0] * k, c[1] * k, c[2] * k, 1.0)


def build(name, spec):
    m, nt, bsdf, out = _new(name)
    base = hex_lin(spec["albedo"])
    kind = spec["kind"]
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = 1.0 - spec["smooth"]
    m.diffuse_color = base
    if kind == "wood":
        # Straight-grain crown-cut veneer: fine parallel bands with a little waviness, inside the 3.2 range
        # (#6B4A32 to #8A6345, kept to its darker half so the lit face does not read honey).
        # On the export UVs (metres along each face), so every face gets its grain running along U.
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = "UVMap"          # the export UV layer (export.finish)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
        nt.links.new(uvn.outputs["UV"], mp.inputs["Vector"])
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Y"
        wave.wave_profile = "SAW"
        wave.inputs["Scale"].default_value = 40.0
        wave.inputs["Distortion"].default_value = 6.0
        wave.inputs["Detail"].default_value = 4.0
        wave.inputs["Detail Scale"].default_value = 1.2
        wave.inputs["Detail Roughness"].default_value = 0.6
        nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = hex_lin("#6B4A32")
        r.color_ramp.elements[0].position = 0.35
        r.color_ramp.elements[1].color = hex_lin("#866041")
        r.color_ramp.elements[1].position = 0.75
        nt.links.new(wave.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    elif kind == "worn":
        # Back-of-house paint (ART_BIBLE 1 pillar 4, 4 "edge wear"): satin paint with scuffs that gather where feet,
        # trolleys and hands touch a door, on object coordinates (model local metres, z up): a kick band below 0.35 m
        # and a hand band at 0.85 to 1.25 m; lighter primer grey where the paint is worn through, darker grime round it.
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        kick = nt.nodes.new("ShaderNodeMapRange")
        kick.inputs["From Min"].default_value = 0.12
        kick.inputs["From Max"].default_value = 0.38
        kick.inputs["To Min"].default_value = 1.0
        kick.inputs["To Max"].default_value = 0.0
        nt.links.new(sep.outputs["Z"], kick.inputs["Value"])
        hand_lo = nt.nodes.new("ShaderNodeMapRange")
        hand_lo.inputs["From Min"].default_value = 0.8
        hand_lo.inputs["From Max"].default_value = 0.95
        nt.links.new(sep.outputs["Z"], hand_lo.inputs["Value"])
        hand_hi = nt.nodes.new("ShaderNodeMapRange")
        hand_hi.inputs["From Min"].default_value = 1.25
        hand_hi.inputs["From Max"].default_value = 1.1
        nt.links.new(sep.outputs["Z"], hand_hi.inputs["Value"])
        hand = nt.nodes.new("ShaderNodeMath")
        hand.operation = "MULTIPLY"
        nt.links.new(hand_lo.outputs["Result"], hand.inputs[0])
        nt.links.new(hand_hi.outputs["Result"], hand.inputs[1])
        latch = nt.nodes.new("ShaderNodeMapRange")     # hands and trolleys mark the latch side, not the hinge
        latch.inputs["From Min"].default_value = 0.72
        latch.inputs["From Max"].default_value = 0.95
        latch.inputs["To Max"].default_value = 0.6
        nt.links.new(sep.outputs["X"], latch.inputs["Value"])
        hand_w = nt.nodes.new("ShaderNodeMath")
        hand_w.operation = "MULTIPLY"
        nt.links.new(hand.outputs["Value"], hand_w.inputs[0])
        nt.links.new(latch.outputs["Result"], hand_w.inputs[1])
        zone = nt.nodes.new("ShaderNodeMath")
        zone.operation = "MAXIMUM"
        nt.links.new(kick.outputs["Result"], zone.inputs[0])
        nt.links.new(hand_w.outputs["Value"], zone.inputs[1])
        mp = _coords(nt, (1.0, 1.0, 1.0))
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 18.0
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.65
        nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
        mask = nt.nodes.new("ShaderNodeMath")
        mask.operation = "MULTIPLY"
        nt.links.new(noise.outputs["Fac"], mask.inputs[0])
        nt.links.new(zone.outputs["Value"], mask.inputs[1])
        scuff = nt.nodes.new("ShaderNodeValToRGB")
        cr = scuff.color_ramp
        cr.elements[0].position = 0.22
        cr.elements[0].color = base
        cr.elements[1].position = 0.42
        cr.elements[1].color = hex_lin("#3A3D41")
        e = cr.elements.new(0.5)
        e.color = hex_lin("#7C8084")
        nt.links.new(mask.outputs["Value"], scuff.inputs["Fac"])
        nt.links.new(scuff.outputs["Color"], bsdf.inputs["Base Color"])
        rough = nt.nodes.new("ShaderNodeMapRange")
        rough.inputs["From Min"].default_value = 0.25
        rough.inputs["From Max"].default_value = 0.5
        rough.inputs["To Min"].default_value = 1.0 - spec["smooth"]
        rough.inputs["To Max"].default_value = 0.8
        nt.links.new(mask.outputs["Value"], rough.inputs["Value"])
        nt.links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    elif kind == "brushed":
        mp = _coords(nt, (1.0, 1.0, 400.0))
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 40.0
        nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 0.32
        mr.inputs["To Max"].default_value = 0.44
        nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        bsdf.inputs["Anisotropic"].default_value = 0.4
    elif kind == "spangle":
        mp = _coords(nt, (1.0, 1.0, 1.0))
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 60.0
        nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
        r = _ramp(nt, vor.outputs["Distance"], _shade(base, 0.86), _shade(base, 1.08))
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    elif kind == "fabric":
        bsdf.inputs["Sheen Weight"].default_value = 0.04
        bsdf.inputs["Sheen Roughness"].default_value = 0.4
        bsdf.inputs["Sheen Tint"].default_value = hex_lin("#7F8C9E")
        mp = _coords(nt, (1.0, 1.0, 1.0))
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 900.0
        nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.25
        bump.inputs["Distance"].default_value = 0.0005
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif kind == "terrazzo":
        mp = _coords(nt, (1.0, 1.0, 1.0))
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 90.0
        vor.inputs["Randomness"].default_value = 1.0
        nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeValToRGB")
        cr = r.color_ramp
        cr.interpolation = "CONSTANT"
        cr.elements[0].color = hex_lin("#7A7368")
        cr.elements[1].position = 0.18
        cr.elements[1].color = base
        e = cr.elements.new(0.86)
        e.color = hex_lin("#E2DCCF")
        nt.links.new(vor.outputs["Color"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    elif kind == "glass":
        bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bsdf.inputs["Transmission Weight"].default_value = 1.0
        bsdf.inputs["IOR"].default_value = 1.52
        bsdf.inputs["Roughness"].default_value = 0.0
        absorb = nt.nodes.new("ShaderNodeVolumeAbsorption")
        absorb.inputs["Color"].default_value = hex_lin(GLASS_EDGE)
        absorb.inputs["Density"].default_value = 2.5
        nt.links.new(absorb.outputs["Volume"], out.inputs["Volume"])
        # Shadow rays pass the glass (caustics are off): a lit case interior instead of a black box.
        lp = nt.nodes.new("ShaderNodeLightPath")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs["Color"].default_value = hex_lin("#F2F8F5")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def emissive(name, hexc, strength):
    m, nt, bsdf, out = _new(name)
    bsdf.inputs["Base Color"].default_value = hex_lin(hexc)
    bsdf.inputs["Emission Color"].default_value = hex_lin(hexc)
    bsdf.inputs["Emission Strength"].default_value = strength
    return m


def build_all():
    mats = {}
    for name, spec in CLASSES.items():
        mats[name] = build(name, spec)
    for name, spec in SET.items():
        mats[name] = build(name, spec)
    return mats
