"""Material library: one Blender material per ART_BIBLE surface class (sections 3.2 and 4).

The slot name is the contract (ART_PIPELINE.md): every exported material slot carries one of the CLASSES keys, and the
Unity side maps that name to an art material. The Blender node trees exist only for the review renders; they follow
the albedo target (sRGB hex, mid of the 3.2 range), metallic and smoothness (roughness = 1 - smoothness) of section 4.
SET_* materials dress the review set (floor, walls, backdrop) and are never exported.
"""

import math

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
# Round 2 rulings (docs/art-review/Batch08_ToolsGear.md): Tool_Steel merged into Stainless_Brushed, Card_Print_Ink into
# Plastic_Dark, Led_Phosphor into the ART_BIBLE 4 Emissive class; Tool_Steel_Dark is a dielectric coating; a worn
# variant of Paint_Tool_Black; a lighter lining and a darker ballistic base for the bag; webbing lifted to charcoal.
TOOL_CLASSES = {
    "Tool_Steel_Dark":  dict(albedo="#5A5D61", metallic=0.0, smooth=0.45, kind="plain",   unity="M_Tool_Steel_Dark (new: black-oxide and carbide coatings, dielectric as Anodised_Black: bit flutes, chuck body, fasteners)"),
    "Paint_Tool_Black": dict(albedo="#35373B", metallic=0.0, smooth=0.48, kind="plain",   unity="M_Paint_Tool_Black (new: powder-coated forged steel, as sold)"),
    "Paint_Tool_Black_Worn": dict(albedo="#35373B", metallic=0.0, smooth=0.48, kind="plain", unity="M_Paint_Tool_Black_Worn (variant: Paint_Tool_Black with the vertex-colour wear mask: R chips to bare steel, G hand polish, B dust)"),
    "Rubber_Grip":      dict(albedo="#303134", metallic=0.0, smooth=0.22, kind="plain",   unity="M_Rubber_Grip (new: thermoplastic and rubber grips, knobs, buttons; stipple normal no higher than 0.1 mm at a 0.5 mm pitch)"),
    "Rubber_Smooth":    dict(albedo="#303134", metallic=0.0, smooth=0.45, kind="plain",   unity="M_Rubber_Smooth (new, round 3: smooth moulded rubber, the glass cutter's suction cup; Rubber_Grip without the stipple)"),
    "Zip_Coil":         dict(albedo="#34363A", metallic=0.0, smooth=0.46, kind="plain",   unity="M_Zip_Coil (new, round 3: nylon coil zip chain; rib normal along U at a 1.25 mm pitch, the mesh's UV0 u runs along the chain)"),
    "Anodised_Black":   dict(albedo="#2F3135", metallic=0.0, smooth=0.58, kind="plain",   unity="M_Anodised_Black (new: hard-anodised aluminium; dielectric, the dye layer carries the colour)"),
    "Aluminium_Cast":   dict(albedo="#A6A9AC", metallic=1.0, smooth=0.40, kind="brushed", unity="M_Aluminium_Cast (new: bare cast and machined aluminium, drill slide and gearbox)"),
    "Plastic_Mid":      dict(albedo="#5E6268", metallic=0.0, smooth=0.42, kind="plain",   unity="M_Plastic_Mid (new: mid-grey glass-filled nylon housings)"),
    "Nylon_Webbing":    dict(albedo="#4A4E54", metallic=0.0, smooth=0.28, kind="fabric",  unity="M_Nylon_Webbing (new: charcoal woven nylon webbing, lanyards, straps, elastic; 1 mm rib normal)"),
    "Fabric_Nylon":     dict(albedo="#3A3D42", metallic=0.0, smooth=0.32, kind="fabric",  unity="M_Fabric_Nylon (new: 1000D coated nylon shell, bag and case bodies; 0.5 mm basket-weave normal)"),
    "Fabric_Ballistic": dict(albedo="#26282B", metallic=0.0, smooth=0.30, kind="fabric",  unity="M_Fabric_Ballistic (new: 840D ballistic nylon base panel, a step darker than the shell; Batch08b round 2: #2C2E32 to #26282B, luma 40, so the base separates from the shell)"),
    "Fabric_Lining":    dict(albedo="#4E535A", metallic=0.0, smooth=0.34, kind="fabric",  unity="M_Fabric_Lining (new: 210D coated lining, a step lighter than the shell so the inside reads at night)"),
    "Card_PVC":         dict(albedo="#E3E1DA", metallic=0.0, smooth=0.70, kind="plain",   unity="M_Card_PVC (new: white gloss PVC card stock)"),
    "Card_Print_Green": dict(albedo="#3F9A5A", metallic=0.0, smooth=0.70, kind="plain",   unity="M_KeyCard1 (existing: MaterialLibrary key KeyCard1, Plastic tint 3F9A5A)"),
    "Card_Print_Red":   dict(albedo="#B0383A", metallic=0.0, smooth=0.70, kind="plain",   unity="M_KeyCard2 (existing: MaterialLibrary key KeyCard2, Plastic tint B0383A)"),
    "Emissive":         dict(albedo="#D6C98E", metallic=0.0, smooth=0.50, kind="plain",   unity="ART_BIBLE 4 Emissive (existing class): LED phosphor, emission off by default, HDR 2 to 6 while the torch is on"),
}
CLASSES.update(TOOL_CLASSES)
MERGED_TOOL_CLASSES = {"Tool_Steel": "Stainless_Brushed", "Card_Print_Ink": "Plastic_Dark", "Led_Phosphor": "Emissive"}

# Wear on the tools rides in a vertex colour attribute "Wear" exported with the FBX (R chips and scuffs, G hand
# polish, B dust and swarf), 0 where a surface is as new. The Unity materials read it as a mask over a tiling chip
# texture; these review nodes show the same thing.
WEAR_PROFILE = {
    "Paint_Tool_Black": "paint", "Paint_Tool_Black_Worn": "paint", "Tool_Steel_Dark": "coat", "Anodised_Black": "coat",
    "Plastic_Mid": "plastic", "Plastic_Dark": "plastic", "Plastic_White": "plastic", "Rubber_Grip": "plastic",
    "Rubber_Smooth": "plastic", "Zip_Coil": "plastic",
    "Stainless_Brushed": "metal", "Aluminium_Cast": "metal", "Galvanised": "metal",
    "Nylon_Webbing": "fabric", "Fabric_Nylon": "fabric", "Fabric_Ballistic": "fabric", "Fabric_Lining": "fabric",
    "Card_PVC": "card", "Card_Print_Green": "plastic", "Card_Print_Red": "plastic",
}


def _sock(n, ident):
    return next(k for k in list(n.inputs) + list(n.outputs) if k.identifier == ident)


def _mix_rgb(nt, a, b, fac):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    for s, v in (("A_Color", a), ("B_Color", b)):
        if isinstance(v, tuple):
            _sock(n, s).default_value = v
        else:
            nt.links.new(v, _sock(n, s))
    nt.links.new(fac, _sock(n, "Factor_Float"))
    return _sock(n, "Result_Color")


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
    return n.outputs["Value"]


def _map(nt, v, f0, f1, t0=0.0, t1=1.0):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.inputs["From Min"].default_value = f0
    n.inputs["From Max"].default_value = f1
    n.inputs["To Min"].default_value = t0
    n.inputs["To Max"].default_value = t1
    nt.links.new(v, n.inputs["Value"])
    return n.outputs["Result"]


def _input_value(nt, sock):
    """The current link into a BSDF input, or its default value as a constant."""
    if sock.is_linked:
        return sock.links[0].from_socket
    return sock.default_value


def add_wear(m, profile):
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
    n1.inputs["Scale"].default_value = 420.0
    n1.inputs["Detail"].default_value = 6.0
    n1.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 900.0
    n2.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    # chips: the mask (R) lowers the threshold the noise has to clear, so heavy wear opens wide patches; on the review
    # renders a bevel-normal edge mask keeps most of them on the arrises (Unity: the curvature map does this)
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 6
    bev.inputs["Radius"].default_value = 0.005
    geo_ = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(bev.outputs["Normal"], dot.inputs[0])
    nt.links.new(geo_.outputs["Normal"], dot.inputs[1])
    edge = _map(nt, dot.outputs["Value"], 0.9995, 0.975)
    zone = _math(nt, "MULTIPLY", R, _math(nt, "ADD", 0.30, _math(nt, "MULTIPLY", edge, 0.70)))
    chips = _map(nt, _math(nt, "ADD", n1.outputs["Fac"], _math(nt, "MULTIPLY", zone, 0.85)), 0.96, 1.02)
    dust = _math(nt, "MULTIPLY", Bc, _map(nt, n2.outputs["Fac"], 0.35, 0.65), clamp=True)
    base = _input_value(nt, bsdf.inputs["Base Color"])
    rough = _input_value(nt, bsdf.inputs["Roughness"])
    metal = bsdf.inputs["Metallic"].default_value
    if isinstance(base, (tuple, list)) or hasattr(base, "__len__") and not hasattr(base, "links"):
        base = tuple(base)
    if not hasattr(rough, "links"):
        rv = nt.nodes.new("ShaderNodeValue")
        rv.outputs[0].default_value = float(rough)
        rough = rv.outputs[0]
    if profile in ("paint", "coat"):
        bare = hex_lin("#8E9195") if profile == "paint" else hex_lin("#9A9DA1")
        col = _mix_rgb(nt, base, bare, chips)
        met = _math(nt, "ADD", metal, chips, clamp=True)
        nt.links.new(met, bsdf.inputs["Metallic"])
        r2 = _math(nt, "ADD", _math(nt, "MULTIPLY", rough, _math(nt, "SUBTRACT", 1.0, chips)), _math(nt, "MULTIPLY", chips, 0.42))
    elif profile == "metal":
        scratch = _map(nt, n2.outputs["Fac"], 0.45, 0.62)
        col = _mix_rgb(nt, base, _shade(hex_lin("#A9ACAF"), 0.82), _math(nt, "MULTIPLY", chips, 0.5))
        r2 = _math(nt, "ADD", rough, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", R, scratch), 0.25))
    elif profile == "fabric":
        col = _mix_rgb(nt, base, _shade(base if isinstance(base, tuple) else hex_lin("#3A3D42"), 1.55), _math(nt, "MULTIPLY", chips, 0.8))
        r2 = _math(nt, "ADD", rough, _math(nt, "MULTIPLY", chips, 0.15))
    elif profile == "card":   # round 3: rubbed card stock at half the contrast of the plastic profile
        col = _mix_rgb(nt, base, _shade(base if isinstance(base, tuple) else hex_lin("#E3E1DA"), 1.6), _math(nt, "MULTIPLY", chips, 0.35))
        r2 = _math(nt, "ADD", rough, _math(nt, "MULTIPLY", chips, 0.1))
    else:   # plastic, rubber, card: scuffs whiten the surface a little
        col = _mix_rgb(nt, base, _shade(base if isinstance(base, tuple) else hex_lin("#5E6268"), 1.6), _math(nt, "MULTIPLY", chips, 0.7))
        r2 = _math(nt, "ADD", rough, _math(nt, "MULTIPLY", chips, 0.2))
    # hand polish (G): smoother; dust and swarf (B): grey-brown, matt
    r3 = _math(nt, "SUBTRACT", r2, _math(nt, "MULTIPLY", G, 0.28), clamp=True)
    r4 = _math(nt, "ADD", _math(nt, "MULTIPLY", r3, _math(nt, "SUBTRACT", 1.0, dust)), _math(nt, "MULTIPLY", dust, 0.92))
    col2 = _mix_rgb(nt, col, hex_lin("#7E786E"), dust)
    nt.links.new(col2, bsdf.inputs["Base Color"])
    nt.links.new(r4, bsdf.inputs["Roughness"])
    return m


def _uv_weave(nt, pitch, strength, rib=False, rib_axis="V"):
    """A basket weave (or a rib) on the export UVs (metres along each face): pitch in metres per thread.
    rib_axis: the UV axis the ribs repeat along ("V" as built for webbing; "U" for a zip coil, round 3)."""
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = "UVMap"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uvn.outputs["UV"], sep.inputs["Vector"])
    k = math.pi / pitch
    su = _math(nt, "SINE", _math(nt, "MULTIPLY", sep.outputs["X"], k))
    sv = _math(nt, "SINE", _math(nt, "MULTIPLY", sep.outputs["Y"], k))
    if rib:
        h = _math(nt, "ABSOLUTE", su if rib_axis == "U" else sv)
    else:
        # basket weave: in alternate cells the warp or the weft is on top (2 x 2 threads per cell)
        cu = _math(nt, "SINE", _math(nt, "MULTIPLY", sep.outputs["X"], k / 4))
        cv = _math(nt, "SINE", _math(nt, "MULTIPLY", sep.outputs["Y"], k / 4))
        sel = _map(nt, _math(nt, "MULTIPLY", cu, cv), -0.05, 0.05)
        a = _math(nt, "ABSOLUTE", su)
        b = _math(nt, "ABSOLUTE", sv)
        h = _math(nt, "ADD", _math(nt, "MULTIPLY", a, sel), _math(nt, "MULTIPLY", b, _math(nt, "SUBTRACT", 1.0, sel)))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = pitch * 0.3
    nt.links.new(h, bump.inputs["Height"])
    return bump


def build_tool_details(mats):
    """Review-only detail on the Batch08 classes: weaves on the fabrics (1000D basket weave 0.5 mm, lining 0.3 mm,
    ballistic 0.7 mm), a 1 mm rib on webbing, a stipple on rubber, the wear mask on every tool class."""
    for name, pitch, rib, sheen in (("Fabric_Nylon", 0.0005, False, 0.10), ("Fabric_Ballistic", 0.0007, False, 0.08),
                                     ("Fabric_Lining", 0.0003, False, 0.12), ("Nylon_Webbing", 0.0010, True, 0.08)):
        m = mats[name]
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        for n in list(nt.nodes):          # drop the generic fabric noise of build()
            if n.type in ("TEX_NOISE", "BUMP", "MAPPING", "TEX_COORD"):
                nt.nodes.remove(n)
        bsdf.inputs["Sheen Weight"].default_value = sheen
        bsdf.inputs["Sheen Roughness"].default_value = 0.35
        bsdf.inputs["Sheen Tint"].default_value = hex_lin("#9AA0A8")
        bump = _uv_weave(nt, pitch, 0.55 if rib else 0.45, rib)
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    m = mats["Rubber_Grip"]
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    mp = _coords(nt, (1.0, 1.0, 1.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 2000.0          # round 3: a 0.5 mm pitch (was 0.7 mm)
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.8
    bump.inputs["Distance"].default_value = 0.0001      # round 3: no higher than 0.1 mm (was 0.3 mm: it read as pumice)
    nt.links.new(_map(nt, vor.outputs["Distance"], 0.0, 0.5, 1.0, 0.0), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # round 3: the zip coil, a rib every 1.25 mm along U (the chain's length on the mesh's own UVs)
    if "Zip_Coil" in mats:
        zc = mats["Zip_Coil"]
        zb = _uv_weave(zc.node_tree, 0.00125, 0.9, rib=True, rib_axis="U")
        zc.node_tree.links.new(zb.outputs["Normal"], zc.node_tree.nodes["Principled BSDF"].inputs["Normal"])
    # emissive: off by default (the torch scenes switch it on)
    em = mats["Emissive"]
    b = em.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = hex_lin("#FFF4E0")
    b.inputs["Emission Strength"].default_value = 0.0
    for name, profile in WEAR_PROFILE.items():
        if name in mats:
            add_wear(mats[name], profile)
    return mats


def add_worn_through(m, profile, streak=None):
    """Review only (added for Batch08 round 3; add_wear is unchanged). The alpha of the 'Wear' vertex colour is
    1 - 'worn through'; alpha 1, the default on every mesh, leaves the surface exactly as add_wear made it.
    paint: the coat is gone to bare steel, solid where the mask is high and thinning into scratches as it falls.
    `streak` is a callable(node_tree) returning a 0..1 value socket, the scratch pattern (a noise stretched along
    the part; an even noise on object coordinates when None). fabric: the weave is rubbed pale."""
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    att = nt.nodes.new("ShaderNodeAttribute")
    att.attribute_type = "GEOMETRY"
    att.attribute_name = "Wear"
    worn = _math(nt, "SUBTRACT", 1.0, att.outputs["Alpha"], clamp=True)
    if streak is not None:
        fac = streak(nt)
    else:
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Detail"].default_value = 2.0
        noise.inputs["Scale"].default_value = 500.0
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        fac = noise.outputs["Fac"]
    base = _input_value(nt, bsdf.inputs["Base Color"])
    if not hasattr(base, "links"):
        base = tuple(base)
    rough = _input_value(nt, bsdf.inputs["Roughness"])
    metal = _input_value(nt, bsdf.inputs["Metallic"])
    for name, val in (("rough", rough), ("metal", metal)):
        if not hasattr(val, "links"):
            rv = nt.nodes.new("ShaderNodeValue")
            rv.outputs[0].default_value = float(val)
            if name == "rough":
                rough = rv.outputs[0]
            else:
                metal = rv.outputs[0]
    if profile == "paint":
        cover = _map(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", worn, 1.5), fac), 1.25, 1.31)
        steel = _mix_rgb(nt, hex_lin("#7E8185"), hex_lin("#A3A6AA"), fac)
        col = _mix_rgb(nt, base, steel, cover)
        nt.links.new(_math(nt, "MAXIMUM", metal, cover), bsdf.inputs["Metallic"])
        bare_rough = _map(nt, fac, 0.3, 0.7, 0.30, 0.50)
        r2 = _math(nt, "ADD", _math(nt, "MULTIPLY", rough, _math(nt, "SUBTRACT", 1.0, cover)),
                   _math(nt, "MULTIPLY", bare_rough, cover))
    else:
        cover = _map(nt, _math(nt, "ADD", _math(nt, "MULTIPLY", worn, 1.3), fac), 1.05, 1.45)
        col = _mix_rgb(nt, base, hex_lin("#7B7F86"), _math(nt, "MULTIPLY", cover, 0.75))
        r2 = _math(nt, "SUBTRACT", rough, _math(nt, "MULTIPLY", cover, 0.10), clamp=True)
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(r2, bsdf.inputs["Roughness"])
    return m


def set_emission(mats, strength):
    mats["Emissive"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength


def albedo_luma(hexc):
    """sRGB luma (0..255) of an albedo hex, for the 40 to 235 rule of ART_BIBLE 3.2."""
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return round(0.2126 * r + 0.7152 * g + 0.0722 * b, 1)


# ---------------------------------------------------------------- Batch04_SecurityFittings (added; nothing above changes)
# Surface classes for the alarm devices, cameras, the fuse box and the light fittings, and one emitter class per light
# colour the game switches (LightingPass Fittings: warm, cool, display, green, red, orange). Every emitter is its own
# part with one slot, because Practical.Show swaps the renderer's sharedMaterial. The albedo of an emitter class is
# what the lens or diffuser looks like unlit; EMIT_ON is its lit colour and strength (ART_BIBLE 4 Emissive: HDR 2 to 6).
SECURITY_CLASSES = {
    "Paint_Enclosure_Grey": dict(albedo="#CBD0CC", metallic=0.0, smooth=0.42, kind="plain",
                                 unity="M_Paint_Enclosure_Grey (new: RAL 7035 powder-coated steel and painted cast aluminium enclosures: alarm panel, fuse box, camera housing; wear mask: chips to bare steel)"),
    "Plastic_White_Aged":   dict(albedo="#D8D2BE", metallic=0.0, smooth=0.40, kind="plain",
                                 unity="M_Plastic_White_Aged (new: ABS and polycarbonate of detectors, contacts, bell box and conduit after 15 years of UV and heat, yellowed from Plastic_White #E2E2DC)"),
    "Plastic_Red":          dict(albedo="#B0383A", metallic=0.0, smooth=0.50, kind="plain",
                                 unity="M_Plastic_Red (new, round 2: safety red of the fuse box's rotary main switch handle; Plastic tint B0383A)"),
    "Paint_Wall_Old":       dict(albedo="#BDB5A4", metallic=0.0, smooth=0.25, kind="plain",
                                 unity="M_Paint_Wall_Old (new: the older, yellower wall paint left round a fitting when the wall was repainted without taking it down; a 1 mm halo part, no wear)"),
    "Paper_Label":          dict(albedo="#E6E2D2", metallic=0.0, smooth=0.15, kind="plain",
                                 unity="M_Paper (existing LevelKit key Paper, aged: circuit chart, breaker labels, installer label; not a wear material)"),
    "Sign_Yellow":          dict(albedo="#E8A90E", metallic=0.0, smooth=0.50, kind="plain",
                                 unity="M_Sign_Yellow (new variant: Plastic tint, ISO 7010 warning yellow, the electrical hazard triangle; sibling of Sign_Blue)"),
    "Emit_Diffuser":        dict(albedo="#E6E4DC", metallic=0.0, smooth=0.50, kind="plain",
                                 unity="M_Diffuser_Off (new, round 2: the one opal off material of every switched diffuser: downlights, batten, LED profiles); lit: Fittings.warm, .cool or .display per the part's emitter 'lit' class"),
    "Emit_ExitGreen":       dict(albedo="#3A9A62", metallic=0.0, smooth=0.60, kind="plain",
                                 unity="LightingPass Fittings.green (Exit Green #3DDC84 x4), always lit (battery-backed)"),
    "Emit_ExitWhite":       dict(albedo="#E8E8E2", metallic=0.0, smooth=0.60, kind="plain",
                                 unity="M_Exit_White (new: the white ISO 7010 pictogram of the exit legend, lit #F4FFF8 x4 with the green)"),
    "Emit_Red":             dict(albedo="#5A1F1C", metallic=0.0, smooth=0.70, kind="plain",
                                 unity="LightingPass Fittings.red (standby-red #FF3B2F) lit / Fittings.dark off: panel, camera and detector LEDs"),
    "Emit_Orange":          dict(albedo="#C46A1C", metallic=0.0, smooth=0.65, kind="plain",
                                 unity="LightingPass Fittings.orange (Strobe Orange #FF6A00 x6) lit / an amber lens off material: bell box strobe"),
}
CLASSES.update(SECURITY_CLASSES)
EMIT_ON = {"Emit_Warm": ("#FFF1DC", 4.0), "Emit_Cool": ("#F4F7FF", 3.0), "Emit_Display": ("#FFF6E8", 3.0),
           "Emit_ExitGreen": ("#3DDC84", 4.0), "Emit_ExitWhite": ("#F4FFF8", 4.0), "Emit_Red": ("#FF3B2F", 6.0),
           "Emit_Orange": ("#FF6A00", 6.0)}
SECURITY_WEAR = {"Paint_Enclosure_Grey": "paint", "Plastic_White_Aged": "plastic", "Sign_Yellow": "plastic",
                 "Plastic_Red": "plastic"}
# Round 2: the lit diffuser colours are materials only (no mesh carries them): every diffuser's slot is Emit_Diffuser
# and its emitter names the lit class. The off albedos were within 3 luma of each other (review round 1).
EMIT_LIT_ONLY = {"Emit_Warm": "Emit_Diffuser", "Emit_Cool": "Emit_Diffuser", "Emit_Display": "Emit_Diffuser"}
# Round 2: classes merged into an existing one (review round 1): exported slots use the target.
MERGED_SECURITY_CLASSES = {"Paint_White_Fitting": "Plastic_White"}


def set_emit_scale(mats, k, gain=None):
    """Review renders only: the lit copies at k x their EMIT_ON strength (x gain[class] where given: a 3 mm LED needs
    more than a sign to read in a render without bloom). EMIT_ON is the Unity HDR value (ART_BIBLE 4); under the
    review exposures (+1.42 day, +3.42 night) it would clip to white, so the renders scale it down."""
    for name, (hexc, strength) in EMIT_ON.items():
        m = mats.get(name + "__on")
        if m is not None:
            g = (gain or {}).get(name, 1.0)
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength * k * g


def build_security_details(mats):
    """Review-only detail on the Batch04 classes: the wear mask on the surface classes and, for every emitter class,
    a lit copy `<class>__on` (the exported slot is the unlit class; scenes switch objects to the copy)."""
    for name, profile in SECURITY_WEAR.items():
        if name in mats:
            add_wear(mats[name], profile)
    for name, (hexc, strength) in EMIT_ON.items():
        base = mats[EMIT_LIT_ONLY.get(name, name)]
        b = base.node_tree.nodes["Principled BSDF"]
        if name not in EMIT_LIT_ONLY:
            b.inputs["Emission Color"].default_value = hex_lin(hexc)
            b.inputs["Emission Strength"].default_value = 0.0
        on = base.copy()
        on.name = name + "__on"
        ob = on.node_tree.nodes["Principled BSDF"]
        ob.inputs["Emission Color"].default_value = hex_lin(hexc)
        ob.inputs["Emission Strength"].default_value = strength
        mats[on.name] = on
    return mats


def soften_dust(mats, names, amount=0.45, colour="#A9A294", grain=2600.0, amount_dark=0.15):
    """Review renders of batch 04 (round 2): dust as a soft value step instead of grains. add_wear mixes the dust
    colour in at the full mask through a 1 mm noise (scale 900) at full contrast, which reads as white pumice grains on
    upward faces at review distances (batch 08 S1). Here the dust colour is a light warm grey mixed in at `amount` of
    the mask (0.15 on dark classes, where a light dust shows more), and the grain is a 0.4 mm noise that varies the dust
    by under 10 percent: at most about 15 percent contrast against the surface. Only the materials named are changed, in the scene that calls it; add_wear itself is
    unchanged (batch 08 relies on it)."""
    dust_lin = hex_lin("#7E786E")
    done = []
    for name in names:
        m = mats.get(name)
        if m is None or not m.use_nodes:
            continue
        nt = m.node_tree
        noise = [n for n in nt.nodes if n.type == "TEX_NOISE" and abs(n.inputs["Scale"].default_value - 900.0) < 1e-3]
        mix = [n for n in nt.nodes if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA"
               and all(abs(a - b) < 1e-4 for a, b in zip(_sock(n, "B_Color").default_value, dust_lin))]
        if not noise or not mix:
            continue
        for n2 in noise:
            for lk in list(n2.outputs["Fac"].links):
                mr = lk.to_node
                if mr.type == "MAP_RANGE" and abs(mr.inputs["From Min"].default_value - 0.35) < 1e-4:
                    fine = nt.nodes.new("ShaderNodeTexNoise")
                    fine.inputs["Scale"].default_value = grain
                    fine.inputs["Detail"].default_value = 2.0
                    src = n2.inputs["Vector"].links[0].from_socket if n2.inputs["Vector"].is_linked else None
                    if src is not None:
                        nt.links.new(src, fine.inputs["Vector"])
                    nt.links.new(fine.outputs["Fac"], mr.inputs["Value"])
                    mr.inputs["From Min"].default_value = 0.3
                    mr.inputs["From Max"].default_value = 0.7
                    mr.inputs["To Min"].default_value = 0.9
                    mr.inputs["To Max"].default_value = 1.0
        spec = CLASSES.get(name)
        dark = spec is not None and albedo_luma(spec["albedo"]) < 100
        for mx in mix:
            _sock(mx, "B_Color").default_value = hex_lin(colour)
            fac = _sock(mx, "Factor_Float")
            if fac.is_linked:
                src = fac.links[0].from_socket
                k = _math(nt, "MULTIPLY", src, amount_dark if dark else amount)
                nt.links.new(k, fac)
        done.append(name)
    return done


# ---------------------------------------------------------------- Batch05_SafeLoot (added; nothing above changes)
# The safe and the loot. Each class has a reason: no existing class carries it (ART_PIPELINE 3 rows).
LOOT_CLASSES = {
    "Paint_Safe_Worn":     dict(albedo="#5A5F66", metallic=0.0, smooth=0.42, kind="plain", unity="M_Paint_Safe_Worn (new: the safe's and the stand's enamel at the light end of the painted steel range of ART_BIBLE 3.2, so the safe is no black slab in its 0.03 room; a wear class: the vertex-colour mask chips it to bare steel, polishes it where hands go, dusts the top; Steel_Painted_Worn's baked door mask does not fit a 1.6 m free-standing body)"),
    "Paint_Safe_Interior": dict(albedo="#A9ADA8", metallic=0.0, smooth=0.40, kind="plain", unity="M_Paint_Safe_Interior (new: light grey interior enamel as safes are finished inside, so the open safe reads by torch light; wear class)"),
    "Gold_Polished":       dict(albedo="#EED39A", metallic=1.0, smooth=0.90, kind="plain", unity="M_Gold_Polished (new: 18 carat yellow gold, polished: rings, chains, earrings, watch bezel and links; paler and less saturated than fine gold, round 2 review value)"),
    "Gold_Cast":           dict(albedo="#F5CC78", metallic=1.0, smooth=0.66, kind="plain", unity="M_Gold_Cast (new: 999.9 fine gold as cast, frosted: the investment bars; deeper yellow than 18 carat and rougher, so bars and jewellery read apart; round 2 review value)"),
    "Fabric_Velvet":       dict(albedo="#3A4250", metallic=0.0, smooth=0.12, kind="fabric", unity="M_Fabric_Cloth (variant: jeweller's velvet, tray inserts and watch pillows, dark blue-grey; the review renders a grazing sheen, URP Lit has none, so in Unity it is the cloth material at this albedo)"),
    "Paper_Banknote":      dict(albedo="#A9B09A", metallic=0.0, smooth=0.14, kind="plain", unity="M_Paper_Banknote (new: ART_BIBLE 4 Paper class, banknote stock; generic currency, no real design; the print is Plastic_Dark ink)"),
    "Aluminium_Sheet":     dict(albedo="#B9BDC1", metallic=1.0, smooth=0.48, kind="plain", unity="M_Aluminium_Sheet (new: smooth rolled aluminium sheet, the gold case's shell and frame; Aluminium_Cast's speckle reads as hammertone on sheet, Stainless_Brushed's grain as speckle on its sides)"),
    "Paper_Band":          dict(albedo="#D6CDB2", metallic=0.0, smooth=0.12, kind="plain", unity="M_Paper_Band (new: ART_BIBLE 4 Paper class, the kraft-white paper strap round a bundle of notes; lighter than the notes so a bundle reads as one)"),
    # Round 3 (review R2b): the temper colours of steel heated by the drill, low saturation, on the inner half of the
    # bare ring round the drilled hole; blue next to the bore (hottest), straw outside it.
    "Steel_Temper_Blue":   dict(albedo="#97A0B2", metallic=1.0, smooth=0.55, kind="plain", unity="M_Steel_Temper_Blue (new: Stainless tint #97A0B2, plain Lit: the blue temper colour of drilled steel, the drilled safe face only)"),
    "Steel_Temper_Straw":  dict(albedo="#BBAE8E", metallic=1.0, smooth=0.55, kind="plain", unity="M_Steel_Temper_Straw (new: Stainless tint #BBAE8E, plain Lit: the straw temper colour of drilled steel, the drilled safe face only)"),
}
CLASSES.update(LOOT_CLASSES)
LOOT_WEAR_PROFILE = {"Paint_Safe_Worn": "paint", "Paint_Safe_Interior": "paint"}


def build_loot_details(mats):
    """Review-only detail on the Batch05 classes, built after build_all() and build_tool_details(): wear on the two
    safe paints, a grazing sheen on velvet, a fine paper tooth on the banknote and band stock."""
    for name, profile in LOOT_WEAR_PROFILE.items():
        if name in mats:
            add_wear(mats[name], profile)
            add_worn_through(mats[name], profile)
    m = mats.get("Fabric_Velvet")
    if m is not None:
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Sheen Weight"].default_value = 1.0
        bsdf.inputs["Sheen Roughness"].default_value = 0.30
        bsdf.inputs["Sheen Tint"].default_value = hex_lin("#8E99AE")
    for name in ("Gold_Polished", "Gold_Cast"):
        m = mats.get(name)
        if m is not None:
            m.node_tree.nodes["Principled BSDF"].inputs["Specular Tint"].default_value = hex_lin(LOOT_CLASSES[name]["albedo"])
    return mats


# ---------------------------------------------------------------- Batch20_L1_Kit (added; nothing above changes)
# The exterior kit of level L1 (BRIEF section 5, LEVEL_L1 17.1). Albedo targets were sampled from
# docs/reference/tutorial-surroundings/concept_01.png (mean of a patch, then lifted by one exposure gain, x2.86 linear,
# that maps the image's white render to albedo luma 200, and checked against the 40 to 235 rule of ART_BIBLE 3.2).
# Wet and dark surfaces (slate, asphalt, water) carry sky reflections in the image, so their albedo is the dry value
# below the reflection. Surface detail (brick courses, slate courses, ashlar and paving joints, soot, moss) is
# procedural colour and bump in build_l1_details(), never geometry. The kit (drylib/kit_l1.py) uses only these slots.
L1_CLASSES = {
    "Stone_Ashlar_Buff":    dict(albedo="#B9A48F", metallic=0.0, smooth=0.22, kind="ashlar",   unity="M_Stone_Ashlar_Buff (new: buff sandstone ashlar of the jeweller's front, 600 x 300 mm blocks on 6 mm joints, soot below the cornice and sills)"),
    "Stone_Dressed":        dict(albedo="#CDBDA8", metallic=0.0, smooth=0.25, kind="dressed",  unity="M_Stone_Dressed (new: tooled stone of heads, sills, copings, quoins, string courses and cornices; lighter than the ashlar, weathered)"),
    "Render_Buff":          dict(albedo="#BCAE98", metallic=0.0, smooth=0.18, kind="render",   unity="M_Render_Buff (new: buff lime render, stained under sills and at the foot, flaking patches)"),
    "Render_White":         dict(albedo="#CEC7BD", metallic=0.0, smooth=0.20, kind="render",   unity="M_Render_White (new: white painted render, dirty grey-white, stained and flaking)"),
    "Brick_RedBrown":       dict(albedo="#765C4F", metallic=0.0, smooth=0.18, kind="brick",    unity="M_Brick_RedBrown (new: red-brown stock brick, Flemish-look stretcher courses 215 x 65 mm on 10 mm mortar joints, brick-to-brick variation, soot)"),
    "Slate_Roof":           dict(albedo="#5E5A56", metallic=0.0, smooth=0.40, kind="slate",    unity="M_Slate_Roof (new: Welsh slate, 250 mm gauge courses parallel to the eaves, staggered joints, moss towards the eaves)"),
    "Clay_Ridge":           dict(albedo="#735044", metallic=0.0, smooth=0.30, kind="clay",     unity="M_Clay_Ridge (new: red clay ridge and hip tiles)"),
    "Clay_Pot":             dict(albedo="#A6654B", metallic=0.0, smooth=0.25, kind="clay",     unity="M_Clay_Pot (new: terracotta chimney pots, sooted at the rim)"),
    "Lead_Sheet":           dict(albedo="#7C8184", metallic=0.0, smooth=0.32, kind="lead",     unity="M_Lead_Sheet (new: weathered lead with white-grey patina: valleys, flashings, dormer cheeks' aprons; dielectric, the patina is the surface)"),
    "Timber_Painted_Dark":  dict(albedo="#3B3F41", metallic=0.0, smooth=0.45, kind="timber",   unity="M_Timber_Painted_Dark (new: charcoal gloss paint on timber: shopfronts, fascias, doors)"),
    "Timber_Painted_Light": dict(albedo="#D9D5CB", metallic=0.0, smooth=0.45, kind="timber",   unity="M_Timber_Painted_Light (new: off-white paint on timber: sash frames, glazing bars, casements)"),
    "Glass_Window":         dict(albedo="#C9D3D0", metallic=0.0, smooth=0.94, kind="glass",    unity="M_Glass_Window (new variant of M_Glass: single float glazing of sashes and shop windows, a little dirt)"),
    "Cast_Iron_Black":      dict(albedo="#2E3031", metallic=0.0, smooth=0.38, kind="iron",     unity="M_Cast_Iron_Black (new: black-painted cast iron: gutters, downpipes, railings, lamp posts; rust bloom at joints)"),
    "Stone_Flag":           dict(albedo="#857B70", metallic=0.0, smooth=0.30, kind="flags",    unity="M_Stone_Flag (new: sandstone paving flags 600 x 450 mm, joints, tone per flag)"),
    "Granite_Kerb":         dict(albedo="#7A797A", metallic=0.0, smooth=0.35, kind="granite",  unity="M_Granite_Kerb (new: grey granite kerb and coping, speckle)"),
    "Stone_Quay":           dict(albedo="#6C655D", metallic=0.0, smooth=0.25, kind="quay",     unity="M_Stone_Quay (new: rock-faced quay wall blocks 500 x 220 mm, green-black run-off streaks from the coping, algae band towards the water)"),
    "Asphalt":              dict(albedo="#55524F", metallic=0.0, smooth=0.30, kind="asphalt",  unity="M_Asphalt (new: worn asphalt, aggregate speckle, patched)"),
    "Concrete_Slab":        dict(albedo="#8F887F", metallic=0.0, smooth=0.28, kind="concrete", unity="M_Concrete_Slab (new: yard slabs 1.2 m on joints, stained)"),
    "Boarding_Ply":         dict(albedo="#A88C68", metallic=0.0, smooth=0.25, kind="ply",      unity="M_Boarding_Ply (new: weathered exterior plywood boarding, grain)"),
    "Foliage_Autumn":       dict(albedo="#8C6A3C", metallic=0.0, smooth=0.20, kind="foliage",  unity="M_Foliage_Autumn (new: autumn leaf mass, ochre to rust)"),
    "Foliage_Green":        dict(albedo="#4F5B36", metallic=0.0, smooth=0.20, kind="foliage",  unity="M_Foliage_Green (new: ivy, hedge and evergreen leaf mass)"),
    "Bark":                 dict(albedo="#4F463E", metallic=0.0, smooth=0.15, kind="bark",     unity="M_Bark (new: tree bark, furrowed)"),
    "Water_Canal":          dict(albedo="#3D3F3A", metallic=0.0, smooth=0.95, kind="water",    unity="M_Water_Canal (new: still canal water, dark olive, ripple normal)"),
    "Emit_Window_Warm":     dict(albedo="#5A5248", metallic=0.0, smooth=0.30, kind="plain",    unity="M_Window_Warm (new emitter: the lit room or blind behind a window; off: a dim warm grey; lit #FFC98A HDR 3)"),
    "Emit_Lamp_Warm":       dict(albedo="#D8CDB8", metallic=0.0, smooth=0.50, kind="plain",    unity="M_Lamp_Warm (new emitter: street and wall lamp glass; off: opal; lit #FFD9A0 HDR 6)"),
}
CLASSES.update(L1_CLASSES)
L1_EMIT_ON = {"Emit_Window_Warm": ("#FFC98A", 3.0), "Emit_Lamp_Warm": ("#FFD9A0", 6.0)}
# Review renders: the emitters' strength by key (the Unity HDR value of L1_EMIT_ON is for the game's exposure).
L1_EMIT_REVIEW = {"day": 0.0, "night": 1.0}


def _node(nt, kind, **inputs):
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def _vec(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeVectorMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs["Vector"] if op not in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Value"]


def _combine(nt, x, y, z=0.0):
    n = nt.nodes.new("ShaderNodeCombineXYZ")
    for i, v in enumerate((x, y, z)):
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs["Vector"]


def surface_coords(nt):
    """Object-space coordinates that follow the surface, for any wall or roof orientation (no UVs needed):
    H runs horizontally along the face, S runs up the face (z on a wall, the slope length on a roof plane), so
    courses stay level on every wall and parallel to the eaves on every roof. Returns (H, S, P, N, Nz)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    P, N = tc.outputs["Object"], tc.outputs["Normal"]
    t = _vec(nt, "NORMALIZE", _vec(nt, "CROSS_PRODUCT", N, (0.0, 0.0, 1.0)))
    H = _vec(nt, "DOT_PRODUCT", P, t)
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(N, sp.inputs["Vector"])
    nz = sp.outputs["Z"]
    sinp = _math(nt, "SQRT", _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", nz, nz)), 0.04))
    pp = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(P, pp.inputs["Vector"])
    S = _math(nt, "DIVIDE", pp.outputs["Z"], sinp)
    return H, S, P, N, nz


def _noise(nt, vec, scale, detail=2.0, rough=0.5):
    n = _node(nt, "ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=rough)
    nt.links.new(vec, n.inputs["Vector"])
    return n.outputs["Fac"]


def _bump(nt, bsdf, height, strength, distance):
    b = _node(nt, "ShaderNodeBump", Strength=strength, Distance=distance)
    nt.links.new(height, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return b


def _blocks(nt, H, S, width, row, mortar, offset=0.5, c1=None, c2=None, mortar_col=None):
    """A Brick texture on surface coordinates in metres: returns (colour, mortar mask)."""
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = offset
    br.offset_frequency = 2
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = width
    br.inputs["Row Height"].default_value = row
    br.inputs["Mortar Size"].default_value = mortar
    br.inputs["Mortar Smooth"].default_value = 0.2
    br.inputs["Bias"].default_value = 0.0
    if c1 is not None:
        br.inputs["Color1"].default_value = c1
    if c2 is not None:
        br.inputs["Color2"].default_value = c2
    if mortar_col is not None:
        br.inputs["Mortar"].default_value = mortar_col
    nt.links.new(_combine(nt, H, S), br.inputs["Vector"])
    return br.outputs["Color"], br.outputs["Fac"]

def _l1_detail(m, name, spec):
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    base = hex_lin(spec["albedo"])
    kind = spec["kind"]
    rough0 = 1.0 - spec["smooth"]
    if kind in ("plain", "glass"):
        return
    if kind in ("brick", "slate", "flags", "quay", "ashlar"):
        return _l1_weathered(m, name, spec)
    H, S, P, N, nz = surface_coords(nt)
    big = _noise(nt, P, 0.45, 3.0, 0.55)       # metre-scale weathering
    mid = _noise(nt, P, 3.0, 3.0, 0.5)
    fine = _noise(nt, P, 40.0, 2.0, 0.5)
    col = base
    rough = None
    height = None
    if kind == "brick":
        col, mortar = _blocks(nt, H, S, 0.225, 0.075, 0.010, c1=_shade(base, 0.80), c2=_shade(base, 1.18),
                              mortar_col=hex_lin("#8F867C"))
        tint = _mix_rgb(nt, col, _shade(base, 0.62), _map(nt, mid, 0.45, 0.75, 0.0, 0.45))
        col = _mix_rgb(nt, tint, hex_lin("#3B3430"), _map(nt, big, 0.5, 0.72, 0.0, 0.55))      # soot
        height = _math(nt, "ADD", _math(nt, "MULTIPLY", mortar, -1.0), _math(nt, "MULTIPLY", fine, 0.15))
        _bump(nt, bsdf, height, 0.55, 0.006)
        rough = _math(nt, "ADD", rough0, _math(nt, "MULTIPLY", mortar, 0.08))
    elif kind == "ashlar":
        col, mortar = _blocks(nt, H, S, 0.60, 0.30, 0.006, c1=_shade(base, 0.93), c2=_shade(base, 1.07),
                              mortar_col=hex_lin("#A89A86"))
        streak = _noise(nt, _combine(nt, _math(nt, "MULTIPLY", H, 6.0), _math(nt, "MULTIPLY", S, 0.4)), 1.0, 4.0, 0.6)
        col = _mix_rgb(nt, col, _shade(base, 0.72), _map(nt, mid, 0.4, 0.8, 0.0, 0.35))
        col = _mix_rgb(nt, col, hex_lin("#5A5048"), _map(nt, streak, 0.52, 0.75, 0.0, 0.5))   # soot streaks
        height = _math(nt, "ADD", _math(nt, "MULTIPLY", mortar, -1.0), _math(nt, "MULTIPLY", fine, 0.25))
        _bump(nt, bsdf, height, 0.45, 0.004)
    elif kind == "dressed":
        col = _mix_rgb(nt, base, _shade(base, 0.74), _map(nt, mid, 0.42, 0.8, 0.0, 0.4))
        col = _mix_rgb(nt, col, hex_lin("#5E554C"), _map(nt, big, 0.55, 0.75, 0.0, 0.35))
        _bump(nt, bsdf, fine, 0.25, 0.002)
    elif kind == "render":
        streak = _noise(nt, _combine(nt, _math(nt, "MULTIPLY", H, 5.0), _math(nt, "MULTIPLY", S, 0.5)), 1.0, 4.0, 0.6)
        flake = _map(nt, _noise(nt, P, 2.5, 5.0, 0.7), 0.72, 0.73)
        col = _mix_rgb(nt, base, _shade(base, 0.78), _map(nt, mid, 0.4, 0.8, 0.0, 0.4))
        col = _mix_rgb(nt, col, hex_lin("#7A7268"), _map(nt, streak, 0.55, 0.8, 0.0, 0.3))
        col = _mix_rgb(nt, col, hex_lin("#A39282"), flake)                               # flaked to the brick
        height = _math(nt, "ADD", _math(nt, "MULTIPLY", flake, -1.0), _math(nt, "MULTIPLY", fine, 0.2))
        _bump(nt, bsdf, height, 0.5, 0.004)
    elif kind == "slate":
        col, joint = _blocks(nt, H, S, 0.30, 0.25, 0.006, c1=_shade(base, 0.80), c2=_shade(base, 1.18),
                             mortar_col=hex_lin("#3A3A3E"))
        frac = _math(nt, "FRACT", _math(nt, "DIVIDE", S, 0.25))
        moss = _math(nt, "MULTIPLY", _map(nt, mid, 0.58, 0.75), _map(nt, big, 0.45, 0.65))
        moss = _math(nt, "MAXIMUM", moss, _map(nt, _noise(nt, P, 7.0, 3.0, 0.6), 0.68, 0.76))
        col = _mix_rgb(nt, col, hex_lin("#4C5233"), _math(nt, "MULTIPLY", moss, 0.8))
        col = _mix_rgb(nt, col, hex_lin("#8E8C86"), _map(nt, big, 0.6, 0.8, 0.0, 0.25))     # lichen bloom
        height = _math(nt, "ADD", _math(nt, "MULTIPLY", frac, 1.0), _math(nt, "MULTIPLY", joint, -0.6))
        _bump(nt, bsdf, height, 0.6, 0.008)
        rough = _math(nt, "ADD", rough0, _math(nt, "MULTIPLY", moss, 0.3))
    elif kind == "clay":
        col = _mix_rgb(nt, base, _shade(base, 0.7), _map(nt, mid, 0.4, 0.8, 0.0, 0.5))
        col = _mix_rgb(nt, col, hex_lin("#3A302C"), _map(nt, big, 0.55, 0.75, 0.0, 0.4))
        _bump(nt, bsdf, fine, 0.2, 0.002)
    elif kind == "lead":
        col = _mix_rgb(nt, base, hex_lin("#A9AEAD"), _map(nt, mid, 0.45, 0.75, 0.0, 0.6))
        _bump(nt, bsdf, mid, 0.2, 0.004)
    elif kind == "timber":
        col = _mix_rgb(nt, base, _shade(base, 0.85), _map(nt, mid, 0.4, 0.8, 0.0, 0.4))
        rough = _math(nt, "ADD", rough0, _math(nt, "MULTIPLY", big, 0.15))
    elif kind == "iron":
        col = _mix_rgb(nt, base, hex_lin("#5B3B2B"), _map(nt, mid, 0.62, 0.75, 0.0, 0.6))
        _bump(nt, bsdf, fine, 0.25, 0.002)
    elif kind == "flags":
        pp = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(P, pp.inputs["Vector"])
        col, joint = _blocks(nt, pp.outputs["X"], pp.outputs["Y"], 0.60, 0.45, 0.008, c1=_shade(base, 0.84),
                             c2=_shade(base, 1.12), mortar_col=hex_lin("#6A625A"))
        col = _mix_rgb(nt, col, _shade(base, 0.6), _map(nt, mid, 0.5, 0.8, 0.0, 0.45))
        height = _math(nt, "ADD", _math(nt, "MULTIPLY", joint, -1.0), _math(nt, "MULTIPLY", fine, 0.2))
        _bump(nt, bsdf, height, 0.5, 0.005)
    elif kind == "granite":
        vor = _node(nt, "ShaderNodeTexVoronoi", Scale=180.0)
        nt.links.new(P, vor.inputs["Vector"])
        col = _mix_rgb(nt, _shade(base, 0.8), _shade(base, 1.25), _map(nt, vor.outputs["Distance"], 0.1, 0.6))
        _bump(nt, bsdf, fine, 0.2, 0.002)
    elif kind == "quay":
        col, joint = _blocks(nt, H, S, 0.90, 0.45, 0.012, c1=_shade(base, 0.86), c2=_shade(base, 1.1),
                             mortar_col=hex_lin("#5C564E"))
        col = _mix_rgb(nt, col, hex_lin("#4C5038"), _map(nt, big, 0.5, 0.75, 0.0, 0.5))
        height = _math(nt, "ADD", _math(nt, "MULTIPLY", joint, -1.0), _math(nt, "MULTIPLY", fine, 0.3))
        _bump(nt, bsdf, height, 0.5, 0.008)
    elif kind == "asphalt":
        col = _mix_rgb(nt, base, _shade(base, 1.35), _map(nt, _noise(nt, P, 300.0, 1.0), 0.6, 0.7))
        col = _mix_rgb(nt, col, _shade(base, 0.72), _map(nt, big, 0.55, 0.6))                # patches
        _bump(nt, bsdf, _noise(nt, P, 300.0, 1.0), 0.25, 0.002)
    elif kind == "concrete":
        pp = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(P, pp.inputs["Vector"])
        col, joint = _blocks(nt, pp.outputs["X"], pp.outputs["Y"], 1.2, 1.2, 0.01, offset=0.0, c1=_shade(base, 0.92),
                             c2=_shade(base, 1.06), mortar_col=hex_lin("#4E4A45"))
        col = _mix_rgb(nt, col, _shade(base, 0.65), _map(nt, mid, 0.5, 0.8, 0.0, 0.5))
        _bump(nt, bsdf, _math(nt, "MULTIPLY", joint, -1.0), 0.4, 0.006)
    elif kind == "ply":
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.inputs["Scale"].default_value = 3.0
        wave.inputs["Distortion"].default_value = 8.0
        wave.inputs["Detail"].default_value = 3.0
        nt.links.new(_combine(nt, S, H), wave.inputs["Vector"])
        col = _mix_rgb(nt, _shade(base, 0.85), _shade(base, 1.08), wave.outputs["Fac"])
        col = _mix_rgb(nt, col, hex_lin("#55504A"), _map(nt, big, 0.5, 0.75, 0.0, 0.5))
    elif kind == "foliage":
        col = _mix_rgb(nt, _shade(base, 0.7), _shade(base, 1.25), _map(nt, _noise(nt, P, 6.0, 4.0, 0.6), 0.3, 0.7))
        _bump(nt, bsdf, _noise(nt, P, 18.0, 3.0, 0.6), 0.8, 0.05)
    elif kind == "bark":
        col = _mix_rgb(nt, _shade(base, 0.7), _shade(base, 1.2), mid)
        _bump(nt, bsdf, _noise(nt, _combine(nt, _math(nt, "MULTIPLY", H, 12.0), S), 2.0, 4.0, 0.6), 0.8, 0.01)
    elif kind == "water":
        _bump(nt, bsdf, _noise(nt, _combine(nt, _vec(nt, "DOT_PRODUCT", P, (1.0, 0.0, 0.0)),
                                            _math(nt, "MULTIPLY", _vec(nt, "DOT_PRODUCT", P, (0.0, 1.0, 0.0)), 3.0)),
                                   1.5, 3.0, 0.5), 0.12, 0.02)
    if not isinstance(col, tuple):
        nt.links.new(col, bsdf.inputs["Base Color"])
    if rough is not None:
        nt.links.new(rough, bsdf.inputs["Roughness"])


def build_l1_details(mats):
    """Review-only detail on the L1 kit classes (after build_all()): coursing, joints, soot and moss as procedural
    colour and bump on surface coordinates; emitter colours for the two Emit_* classes (strength by set_l1_emission)."""
    for name, spec in L1_CLASSES.items():
        if name in mats:
            _l1_detail(mats[name], name, spec)
    for name, (hexc, strength) in L1_EMIT_ON.items():
        b = mats[name].node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = hex_lin(hexc)
        b.inputs["Emission Strength"].default_value = 0.0
    return mats


def set_l1_emission(mats, key="night", scale=None):
    """Review renders: the L1 emitters at L1_EMIT_ON strength x L1_EMIT_REVIEW[key] (or x scale)."""
    k = L1_EMIT_REVIEW.get(key, 1.0) if scale is None else scale
    for name, (hexc, strength) in L1_EMIT_ON.items():
        if name in mats:
            mats[name].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength * k


def build_l1(mats=None):
    """Every class (build_all) plus the L1 kit detail: the one call a zone or building batch needs."""
    mats = mats if mats is not None else build_all()
    for name, spec in L1_CLASSES.items():
        if name not in mats:
            mats[name] = build(name, spec)
    return build_l1_details(mats)


# ---------------------------------------------------------------- L1 kit weathering (integrator follow-up, round 7)
# Brick, slate, flags, quay and ashlar re-sampled from concept_01: per-unit tone variation (a random value per brick,
# slate or flag), soot and run-off below sills and eaves (review renders: Cycles ambient occlusion and vertical
# streaks; Unity: the baked AO and the optional vertex colour), moss and lichen on slates heaviest low on the roof and
# in valleys, flags in courses of two widths with random lengths and dark worn joints, a green algae band on the quay
# towards the water. Optional vertex colour attribute "Weather" on any kit mesh: R adds soot, G adds moss or algae.

def _floor(nt, v):
    return _math(nt, "FLOOR", v)


def _frac(nt, v):
    return _math(nt, "FRACT", v)


def _cellrand(nt, a, b, seed=0.0):
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "3D"
    nt.links.new(_combine(nt, a, b, seed), wn.inputs["Vector"])
    return wn.outputs["Value"]


def _ramp4(nt, fac, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    cr = r.color_ramp
    cr.elements[0].position, cr.elements[0].color = stops[0][0], stops[0][1]
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], stops[-1][1]
    for pos, c in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = c
    nt.links.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]


def _edge01(nt, f, w):
    """0 within w of either end of a 0..1 fraction f, 1 inside (soft)."""
    return _math(nt, "MINIMUM", _map(nt, f, 0.0, w), _map(nt, f, 1.0, 1.0 - w))


def _units(nt, H, S, width, row):
    """Running-bond units on surface coordinates: (row id, unit id, fraction along, fraction up)."""
    r = _floor(nt, _math(nt, "DIVIDE", S, row))
    off = _math(nt, "MULTIPLY", _math(nt, "FLOORED_MODULO", r, 2.0), width / 2)
    xx = _math(nt, "DIVIDE", _math(nt, "ADD", H, off), width)
    return r, _floor(nt, xx), _frac(nt, xx), _frac(nt, _math(nt, "DIVIDE", S, row))


def _weather_attr(nt):
    att = nt.nodes.new("ShaderNodeAttribute")
    att.attribute_type = "GEOMETRY"
    att.attribute_name = "Weather"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(att.outputs["Color"], sep.inputs["Color"])
    return sep.outputs[0], sep.outputs[1]


def _occlusion(nt, dist):
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = dist
    return _math(nt, "SUBTRACT", 1.0, ao.outputs["AO"], clamp=True)      # 0 open, 1 occluded


def _l1_weathered(m, name, spec):
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    base = hex_lin(spec["albedo"])
    kind = spec["kind"]
    H, S, P, N, nz = surface_coords(nt)
    pz = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(P, pz.inputs["Vector"])
    X, Y, Z = pz.outputs["X"], pz.outputs["Y"], pz.outputs["Z"]
    wR, wG = _weather_attr(nt)
    fine = _noise(nt, P, 40.0, 2.0, 0.5)
    big = _noise(nt, P, 0.35, 3.0, 0.55)
    streak = _noise(nt, _combine(nt, _math(nt, "MULTIPLY", H, 3.0), _math(nt, "MULTIPLY", S, 0.22)), 1.0, 4.0, 0.62)
    occ = _occlusion(nt, 0.45)
    rough = None
    if kind == "brick":
        r, c, fx, fy = _units(nt, H, S, 0.225, 0.075)
        t = _cellrand(nt, r, c)
        col = _ramp4(nt, t, [(0.0, hex_lin("#4E3E37")), (0.15, _shade(base, 0.86)), (0.6, base),
                             (0.88, hex_lin("#7E6A5C")), (1.0, hex_lin("#736A64"))])
        inside = _math(nt, "MULTIPLY", _edge01(nt, fx, 0.04), _edge01(nt, fy, 0.12))
        mortar = _math(nt, "SUBTRACT", 1.0, inside)
        col = _mix_rgb(nt, col, hex_lin("#7A7168"), mortar)
        soot = _math(nt, "ADD", _map(nt, streak, 0.5, 0.78, 0.0, 0.55), _math(nt, "MULTIPLY", occ, 1.1))
        soot = _math(nt, "ADD", soot, _math(nt, "ADD", _map(nt, big, 0.55, 0.75, 0.0, 0.3), wR), clamp=True)
        col = _mix_rgb(nt, col, hex_lin("#2B2522"), _math(nt, "MULTIPLY", soot, 0.75))
        _bump(nt, bsdf, _math(nt, "ADD", _math(nt, "MULTIPLY", mortar, -1.0), _math(nt, "MULTIPLY", fine, 0.2)), 0.6, 0.006)
        rough = _math(nt, "ADD", 1.0 - spec["smooth"], _math(nt, "MULTIPLY", mortar, 0.06))
    elif kind == "slate":
        r, c, fx, fy = _units(nt, H, S, 0.30, 0.25)
        t = _cellrand(nt, r, c)
        col = _ramp4(nt, t, [(0.0, hex_lin("#46423F")), (0.25, _shade(base, 0.88)), (0.65, base),
                             (0.9, hex_lin("#6E6962")), (1.0, hex_lin("#5A5658"))])
        joint = _math(nt, "SUBTRACT", 1.0, _edge01(nt, fx, 0.02))
        tail = _map(nt, fy, 0.08, 0.0)                         # the shadowed lower edge of each course
        col = _mix_rgb(nt, col, hex_lin("#26231F"), _math(nt, "MAXIMUM", joint, _math(nt, "MULTIPLY", tail, 0.7)))
        low = _map(nt, Z, 7.8, 4.6, 0.1, 1.0)                  # lower on the roof (eaves) gets more moss
        where = _math(nt, "ADD", _math(nt, "ADD", _math(nt, "MULTIPLY", low, 0.75), _math(nt, "MULTIPLY", occ, 1.6)),
                      wG, clamp=True)
        patch = _map(nt, _noise(nt, P, 2.2, 5.0, 0.65), 0.42, 0.68)
        moss = _math(nt, "MULTIPLY", patch, where, clamp=True)
        moss = _math(nt, "MAXIMUM", moss, _math(nt, "MULTIPLY", tail, _math(nt, "MULTIPLY", patch, 0.6)))
        col = _mix_rgb(nt, col, _mix_rgb(nt, hex_lin("#4E4A2E"), hex_lin("#665E3A"), fine), moss)
        vor = _node(nt, "ShaderNodeTexVoronoi", Scale=14.0)
        nt.links.new(P, vor.inputs["Vector"])
        lichen = _math(nt, "MULTIPLY", _map(nt, vor.outputs["Distance"], 0.18, 0.1), _map(nt, big, 0.4, 0.7))
        col = _mix_rgb(nt, col, hex_lin("#8E8A72"), _math(nt, "MULTIPLY", lichen, 0.7))
        height = _math(nt, "ADD", fy, _math(nt, "MULTIPLY", joint, -0.5))
        _bump(nt, bsdf, _math(nt, "ADD", height, _math(nt, "MULTIPLY", moss, 0.6)), 0.6, 0.008)
        rough = _math(nt, "ADD", 1.0 - spec["smooth"], _math(nt, "MULTIPLY", moss, 0.35))
    elif kind == "flags":
        per = 1.05
        yy = _math(nt, "FLOORED_MODULO", Y, per)
        isb = _math(nt, "GREATER_THAN", yy, 0.6)
        w = _math(nt, "SUBTRACT", 0.6, _math(nt, "MULTIPLY", isb, 0.15))
        yl = _math(nt, "SUBTRACT", yy, _math(nt, "MULTIPLY", isb, 0.6))
        row = _math(nt, "ADD", _math(nt, "MULTIPLY", _floor(nt, _math(nt, "DIVIDE", Y, per)), 2.0), isb)
        L = _math(nt, "ADD", 0.48, _math(nt, "MULTIPLY", _cellrand(nt, row, 3.0), 0.5))
        xx = _math(nt, "DIVIDE", _math(nt, "ADD", X, _math(nt, "MULTIPLY", _cellrand(nt, row, 9.0), 3.0)), L)
        fid = _floor(nt, xx)
        fx = _frac(nt, xx)
        dx = _math(nt, "MULTIPLY", _math(nt, "MINIMUM", fx, _math(nt, "SUBTRACT", 1.0, fx)), L)
        dy = _math(nt, "MINIMUM", yl, _math(nt, "SUBTRACT", w, yl))
        d = _math(nt, "MINIMUM", dx, dy)
        joint = _map(nt, d, 0.008, 0.004)
        t = _cellrand(nt, row, fid, 5.0)
        col = _ramp4(nt, t, [(0.0, _shade(base, 0.8)), (0.3, _shade(base, 0.92)), (0.65, base),
                             (0.9, _shade(base, 1.1)), (1.0, hex_lin("#857C74"))])
        worn = _math(nt, "MULTIPLY", _map(nt, d, 0.0, 0.07, 1.0, 0.0), 0.55)
        col = _mix_rgb(nt, col, hex_lin("#3A332D"), _math(nt, "MAXIMUM", worn, joint))
        col = _mix_rgb(nt, col, _shade(base, 0.6), _map(nt, big, 0.55, 0.8, 0.0, 0.4))
        _bump(nt, bsdf, _math(nt, "ADD", _math(nt, "MULTIPLY", joint, -1.0),
                              _math(nt, "ADD", _math(nt, "MULTIPLY", worn, -0.3), _math(nt, "MULTIPLY", fine, 0.2))),
              0.5, 0.005)
        rough = _math(nt, "SUBTRACT", 1.0 - spec["smooth"], _math(nt, "MULTIPLY", worn, 0.15))
    elif kind in ("quay", "ashlar"):
        wd, rw, jw = (0.50, 0.22, 0.012) if kind == "quay" else (0.60, 0.30, 0.006)
        r, c, fx, fy = _units(nt, H, S, wd, rw)
        t = _cellrand(nt, r, c)
        lo, hi = (0.78, 1.15) if kind == "quay" else (0.88, 1.08)
        col = _ramp4(nt, t, [(0.0, _shade(base, lo)), (0.5, base), (1.0, _shade(base, hi))])
        inside = _math(nt, "MULTIPLY", _edge01(nt, fx, jw / wd), _edge01(nt, fy, jw / rw))
        jcol = hex_lin("#4E483F") if kind == "quay" else hex_lin("#9C8E7B")
        col = _mix_rgb(nt, col, jcol, _math(nt, "SUBTRACT", 1.0, inside))
        stain = _math(nt, "ADD", _map(nt, streak, 0.48, 0.8, 0.0, 0.6), _math(nt, "MULTIPLY", occ, 1.0))
        stain = _math(nt, "ADD", stain, _math(nt, "ADD", _map(nt, big, 0.5, 0.75, 0.0, 0.35), wR), clamp=True)
        col = _mix_rgb(nt, col, hex_lin("#3A332C") if kind == "quay" else hex_lin("#4E453D"),
                       _math(nt, "MULTIPLY", stain, 0.7))
        if kind == "quay":       # algae band: object z below the coping (pavement 0) or the vertex colour G
            band = _math(nt, "MAXIMUM", _map(nt, Z, -0.5, -1.5), wG)
            alg = _math(nt, "MULTIPLY", band, _map(nt, _noise(nt, P, 3.0, 4.0, 0.6), 0.25, 0.6, 0.55, 1.0), clamp=True)
            col = _mix_rgb(nt, col, _mix_rgb(nt, hex_lin("#3E4A2A"), hex_lin("#2C3222"), _map(nt, Z, -1.0, -1.8)), alg)
            runs = _math(nt, "MULTIPLY", _map(nt, streak, 0.55, 0.75), _map(nt, big, 0.3, 0.6, 0.4, 1.0))
            col = _mix_rgb(nt, col, hex_lin("#33392A"), _math(nt, "MULTIPLY", runs, 0.75))     # run-off from the coping
            rough = _math(nt, "SUBTRACT", 1.0 - spec["smooth"], _math(nt, "MULTIPLY", alg, 0.35))
            fine = _math(nt, "ADD", fine, _math(nt, "MULTIPLY", _noise(nt, P, 9.0, 4.0, 0.6), 1.5))   # rock face
        else:                    # splash zone: darker and greener in the bottom 0.6 m
            splash = _math(nt, "MAXIMUM", _map(nt, Z, 0.6, 0.0, 0.0, 0.6), _math(nt, "MULTIPLY", wG, 0.8))
            col = _mix_rgb(nt, col, hex_lin("#5B5540"), _math(nt, "MULTIPLY", splash, _map(nt, fine, 0.3, 0.7, 0.6, 1.0)))
        _bump(nt, bsdf, _math(nt, "ADD", _math(nt, "MULTIPLY", inside, 1.0), _math(nt, "MULTIPLY", fine, 0.3)), 0.45,
              0.006)
    nt.links.new(col, bsdf.inputs["Base Color"])
    if rough is not None:
        nt.links.new(rough, bsdf.inputs["Roughness"])