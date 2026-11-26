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
    # Added for Batch02_Doors round 2.
    "Steel_Painted_Secure": dict(albedo="#5A5F66", metallic=0.0, smooth=0.45, kind="paint", unity="M_Steel_Painted_Secure (new variant: SteelPainted at the light end of 3.2, secure and exterior leaves)"),
    "Sign_Blue":         dict(albedo="#1F4E8C", metallic=0.0, smooth=0.50, kind="plain",   unity="M_Sign_Blue (new variant: Plastic tinted #1F4E8C, mandatory-sign blue)"),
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
        # Back-of-house paint (ART_BIBLE 4 "edge wear on handles"), on object coordinates (model local metres, z up):
        # chips of primer only on arrises (a Cycles bevel-normal edge mask, 2 to 5 mm) at the latch side between 0.8 and
        # 1.3 m and anywhere below 0.3 m; short horizontal scuffs at the feet; a hand-polished zone round the lever
        # that changes smoothness only. Round 2 of batch 02: replaces the cloud-noise blotches.
        def node(kind_, **inputs):
            n = nt.nodes.new(kind_)
            for k, v in inputs.items():
                n.inputs[k].default_value = v
            return n

        def math(op, a, b):
            n = nt.nodes.new("ShaderNodeMath")
            n.operation = op
            for i, v in enumerate((a, b)):
                if isinstance(v, (int, float)):
                    n.inputs[i].default_value = v
                else:
                    nt.links.new(v, n.inputs[i])
            return n.outputs["Value"]

        def ramp(value, f0, f1, t0=0.0, t1=1.0):
            n = node("ShaderNodeMapRange")
            n.inputs["From Min"].default_value = f0
            n.inputs["From Max"].default_value = f1
            n.inputs["To Min"].default_value = t0
            n.inputs["To Max"].default_value = t1
            nt.links.new(value, n.inputs["Value"])
            return n.outputs["Result"]

        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        x, z = sep.outputs["X"], sep.outputs["Z"]
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        bev = node("ShaderNodeBevel")
        bev.samples = 8
        bev.inputs["Radius"].default_value = 0.0035
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        nt.links.new(bev.outputs["Normal"], dot.inputs[0])
        nt.links.new(geo.outputs["Normal"], dot.inputs[1])
        edge = ramp(dot.outputs["Value"], 0.985, 0.9)
        low = ramp(z, 0.3, 0.25)
        hand = math("MULTIPLY", math("MULTIPLY", ramp(z, 0.78, 0.82), ramp(z, 1.32, 1.28)), ramp(x, 0.88, 0.92))
        zone = math("MAXIMUM", low, hand)
        mp = _coords(nt, (1.0, 1.0, 1.0))
        chipn = node("ShaderNodeTexNoise", Scale=140.0, Detail=2.0)
        nt.links.new(mp.outputs["Vector"], chipn.inputs["Vector"])
        chips = math("MULTIPLY", math("MULTIPLY", edge, zone), ramp(chipn.outputs["Fac"], 0.5, 0.56))
        sm = _coords(nt, (10.0, 10.0, 160.0))
        scn = node("ShaderNodeTexNoise", Scale=1.0, Detail=1.0)
        nt.links.new(sm.outputs["Vector"], scn.inputs["Vector"])
        scuff = math("MULTIPLY", ramp(scn.outputs["Fac"], 0.6, 0.66), ramp(z, 0.22, 0.18))
        col = nt.nodes.new("ShaderNodeMix")
        col.data_type = "RGBA"
        sock = lambda n, ident: next(k for k in list(n.inputs) + list(n.outputs) if k.identifier == ident)
        sock(col, "A_Color").default_value = base
        sock(col, "B_Color").default_value = hex_lin("#3E4247")
        nt.links.new(scuff, sock(col, "Factor_Float"))
        col2 = nt.nodes.new("ShaderNodeMix")
        col2.data_type = "RGBA"
        nt.links.new(sock(col, "Result_Color"), sock(col2, "A_Color"))
        sock(col2, "B_Color").default_value = hex_lin("#7C8084")
        nt.links.new(chips, sock(col2, "Factor_Float"))
        nt.links.new(sock(col2, "Result_Color"), bsdf.inputs["Base Color"])
        dx = math("DIVIDE", math("SUBTRACT", x, 1.0), 0.075)
        dz = math("DIVIDE", math("SUBTRACT", z, 1.0), 0.125)
        d = math("ADD", math("MULTIPLY", dx, dx), math("MULTIPLY", dz, dz))
        polish = ramp(d, 1.0, 0.5)
        rough = math("SUBTRACT", 1.0 - spec["smooth"], math("MULTIPLY", polish, 0.25))
        rough = math("ADD", rough, math("MULTIPLY", chips, 0.3))
        nt.links.new(rough, bsdf.inputs["Roughness"])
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


# ---------------------------------------------------------------- Batch08_ToolsGear (added; nothing above changes)
# Hero-prop classes for the player's tools and gear. Non-metals keep their albedo luminance inside sRGB 40 to 235
# (ART_BIBLE 3.2); metals carry their specular colour. Smoothness 0..1 as section 4. build_all() builds these through
# build() with an existing detail kind; build_tool_details() then adds the tool-specific detail of the review renders.
TOOL_CLASSES = {
    "Tool_Steel":       dict(albedo="#A9ACAF", metallic=1.0, smooth=0.62, kind="brushed", unity="M_Tool_Steel (new: ground and polished tool steel, picks, bits, chisel edges)"),
    "Tool_Steel_Dark":  dict(albedo="#5A5D61", metallic=1.0, smooth=0.45, kind="plain",   unity="M_Tool_Steel_Dark (new: black-oxide and carbide steel, chuck body, drill bits' flutes, fasteners)"),
    "Paint_Tool_Black": dict(albedo="#35373B", metallic=0.0, smooth=0.48, kind="paint",   unity="M_Paint_Tool_Black (new: powder-coated forged steel, crowbar shank)"),
    "Rubber_Grip":      dict(albedo="#303134", metallic=0.0, smooth=0.22, kind="plain",   unity="M_Rubber_Grip (new: thermoplastic and rubber grips, suction cup, switch boots)"),
    "Anodised_Black":   dict(albedo="#2F3135", metallic=0.0, smooth=0.58, kind="plain",   unity="M_Anodised_Black (new: hard-anodised aluminium; dielectric, the dye layer carries the colour)"),
    "Aluminium_Cast":   dict(albedo="#A6A9AC", metallic=1.0, smooth=0.40, kind="brushed", unity="M_Aluminium_Cast (new: bare cast and machined aluminium, drill slide and base housing)"),
    "Plastic_Mid":      dict(albedo="#5E6268", metallic=0.0, smooth=0.42, kind="plain",   unity="M_Plastic_Mid (new: mid-grey glass-filled nylon housings)"),
    "Nylon_Webbing":    dict(albedo="#303338", metallic=0.0, smooth=0.28, kind="fabric",  unity="M_Nylon_Webbing (new: woven polypropylene and nylon webbing, lanyards, straps, elastic loops)"),
    "Fabric_Nylon":     dict(albedo="#3A3D42", metallic=0.0, smooth=0.32, kind="fabric",  unity="M_Fabric_Nylon (new: 1000D coated nylon, bag and case bodies)"),
    "Card_PVC":         dict(albedo="#E3E1DA", metallic=0.0, smooth=0.70, kind="plain",   unity="M_Card_PVC (new: white gloss PVC card stock)"),
    "Card_Print_Green": dict(albedo="#3F9A5A", metallic=0.0, smooth=0.70, kind="plain",   unity="M_KeyCard1 (MaterialLibrary key KeyCard1, Plastic tint 3F9A5A)"),
    "Card_Print_Red":   dict(albedo="#B0383A", metallic=0.0, smooth=0.70, kind="plain",   unity="M_KeyCard2 (MaterialLibrary key KeyCard2, Plastic tint B0383A)"),
    "Card_Print_Ink":   dict(albedo="#2B2D31", metallic=0.0, smooth=0.60, kind="plain",   unity="M_Card_Print_Ink (new: black print on cards and labels)"),
    "Led_Phosphor":     dict(albedo="#D6C98E", metallic=0.0, smooth=0.60, kind="plain",   unity="M_Led_Phosphor (new: LED phosphor dome; emissive in Unity only while the torch is on)"),
}
CLASSES.update(TOOL_CLASSES)


def build_tool_details(mats):
    """Review-only detail on the Batch08 classes: weave on webbing and nylon, a fine stipple on rubber."""
    for name in ("Nylon_Webbing", "Fabric_Nylon"):
        m = mats[name]
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Sheen Tint"].default_value = hex_lin("#8A8F96")
        mp = _coords(nt, (1.0, 1.0, 1.0))
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "DIAGONAL"
        wave.inputs["Scale"].default_value = 900.0 if name == "Nylon_Webbing" else 1400.0
        nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.35
        bump.inputs["Distance"].default_value = 0.0003
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    m = mats["Rubber_Grip"]
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    mp = _coords(nt, (1.0, 1.0, 1.0))
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 2500.0
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.2
    bump.inputs["Distance"].default_value = 0.0002
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mats


def albedo_luma(hexc):
    """sRGB luma (0..255) of an albedo hex, for the 40 to 235 rule of ART_BIBLE 3.2."""
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return round(0.2126 * r + 0.7152 * g + 0.0722 * b, 1)
