"""Surface classes of Batch03_BackOfHouse (new module; materials.py is not changed).

Importing this module adds BOH_CLASSES to materials.CLASSES at run time, so export metrics and the slot check see them.
`build_boh(mats)` builds the review node trees of the new classes and puts the wear mask on them and on the existing
classes this batch uses; call it after materials.build_all(), build_tool_details() and build_security_details().
Non-metals keep their albedo luma inside sRGB 40 to 235 (ART_BIBLE 3.2). Review shaders only: in Unity every slot maps
to the material named in `unity`.
"""

from drylib import materials as MAT
from drylib.materials import _coords, _map, _math, _mix_rgb, _new, _shade, hex_lin, add_wear, soften_dust

BOH_CLASSES = {
    "Wood_Beech":       dict(albedo="#B48A62", metallic=0.0, smooth=0.40, kind="beech",
                             unity="M_Wood_Beech (new: lacquered beech, solid on the jeweller's bench, beech-effect melamine on the office desk; back-of-house, lighter and plainer than the showroom's walnut Wood_Veneer; wear mask: rubbed and greyed where hands go)"),
    "Melamine_White":   dict(albedo="#D6D4CB", metallic=0.0, smooth=0.38, kind="plain",
                             unity="M_Melamine_White (new: white melamine-faced chipboard of the staff-room base unit, slightly aged off-white; wear mask: grime and scuffs)"),
    "Laminate_Worktop": dict(albedo="#7E7B75", metallic=0.0, smooth=0.46, kind="speckle",
                             unity="M_Laminate_Worktop (new: grey stone-effect high-pressure laminate worktop with a fine speckle)"),
    "Cork":             dict(albedo="#9A7652", metallic=0.0, smooth=0.10, kind="cork",
                             unity="M_Cork (existing LevelKit key Cork: the notice board's pin board)"),
    "Cardboard":        dict(albedo="#A68A64", metallic=0.0, smooth=0.14, kind="plain",
                             unity="M_Cardboard (new: brown corrugated board of shipping and archive boxes)"),
    "Chipboard":        dict(albedo="#B39B78", metallic=0.0, smooth=0.20, kind="chip",
                             unity="M_Chipboard (new: raw 18 mm chipboard decking of the longspan racking, flecked)"),
    "Wood_Pine":        dict(albedo="#B39366", metallic=0.0, smooth=0.22, kind="pine",
                             unity="M_Wood_Pine (new: sawn pine of the packing crate, rough, with a coarse grain)"),
    "Ceramic_Glazed":   dict(albedo="#DAD6CC", metallic=0.0, smooth=0.85, kind="plain",
                             unity="M_Ceramic_Glazed (new: glazed stoneware mugs; Plastic_White is too matt for a glaze)"),
}
MAT.CLASSES.update(BOH_CLASSES)

# Wear profile per slot for the review renders (the vertex mask is on every part; a slot without a profile ignores it).
BOH_WEAR = {"Wood_Beech": "grime", "Melamine_White": "grime", "Laminate_Worktop": "grime", "Cardboard": "fabric",
            "Chipboard": "grime", "Wood_Pine": "grime", "Ceramic_Glazed": "plastic", "Cork": "grime"}
REUSED_WEAR = {"Steel_Painted": "paint", "Plastic_Dark": None, "Plastic_Mid": None, "Galvanised": None,
               "Paint_Enclosure_Grey": None, "Stainless_Brushed": None, "Plastic_White": None}


def _grain(nt, bsdf, base, c0, c1, along, across, warp=0.0, knots=False):
    """Fine straight grain along the export UVs' U (metres along each face), as the batch 05 review veneer."""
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
    col = r.outputs["Color"]
    if knots:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 3.0
        nt.links.new(uvn.outputs["UV"], vor.inputs["Vector"])
        k = _map(nt, vor.outputs["Distance"], 0.05, 0.015)
        col = _mix_rgb(nt, col, hex_lin("#7A5A3A"), _math(nt, "MULTIPLY", k, 0.8))
    nt.links.new(col, bsdf.inputs["Base Color"])
    return col


def _speckle(nt, bsdf, base, scale, dark, light, amount=0.5):
    mp = _coords(nt, (1.0, 1.0, 1.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = scale
    vor.inputs["Randomness"].default_value = 1.0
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
    return vor


def build_class(name, spec):
    m, nt, bsdf, out = _new(name)
    base = hex_lin(spec["albedo"])
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = spec["metallic"]
    bsdf.inputs["Roughness"].default_value = 1.0 - spec["smooth"]
    m.diffuse_color = base
    k = spec["kind"]
    if k == "beech":
        _grain(nt, bsdf, base, "#A67D57", "#BF976D", 4.0, 700.0, warp=0.4)
    elif k == "pine":
        _grain(nt, bsdf, base, "#9E7E52", "#C1A174", 2.5, 160.0, warp=1.5, knots=True)
    elif k == "speckle":
        _speckle(nt, bsdf, spec["albedo"], 700.0, "#5E5B56", "#A19D96", 0.6)
    elif k == "chip":
        _speckle(nt, bsdf, spec["albedo"], 220.0, "#8D7553", "#CBB693", 0.9)
    elif k == "cork":
        vor = _speckle(nt, bsdf, spec["albedo"], 900.0, "#6E5134", "#B08C63", 0.8)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.35
        bump.inputs["Distance"].default_value = 0.0004
        nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def add_grime(m):
    """Review wear for wood, melamine, laminate and board (the vertex mask: R scuffs and rubbed edges, G hand polish,
    B dust): where hands and feet go the surface goes darker and duller with grease and dirt, the lacquer rubbed matt on
    the arrises; polish (G) is a smoothness change only; dust (B) a soft light step (as soften_dust)."""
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
    n1.inputs["Scale"].default_value = 60.0
    n1.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    patch = _map(nt, n1.outputs["Fac"], 0.3, 0.7, 0.55, 1.0)
    amount = _math(nt, "MULTIPLY", R, patch, clamp=True)
    base = bsdf.inputs["Base Color"]
    src = base.links[0].from_socket if base.is_linked else tuple(base.default_value)
    dark = _mix_rgb(nt, src, hex_lin("#5B5043"), _math(nt, "MULTIPLY", amount, 0.6))
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 2600.0
    nt.links.new(tc.outputs["Object"], fine.inputs["Vector"])
    dust = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", Bc, 0.35), _map(nt, fine.outputs["Fac"], 0.3, 0.7, 0.9, 1.0))
    col = _mix_rgb(nt, dark, hex_lin("#A9A294"), dust)
    nt.links.new(col, bsdf.inputs["Base Color"])
    rv = nt.nodes.new("ShaderNodeValue")
    rv.outputs[0].default_value = bsdf.inputs["Roughness"].default_value
    r1 = _math(nt, "ADD", rv.outputs[0], _math(nt, "MULTIPLY", amount, 0.18))
    r2 = _math(nt, "SUBTRACT", r1, _math(nt, "MULTIPLY", G, 0.25), clamp=True)
    r3 = _math(nt, "ADD", _math(nt, "MULTIPLY", r2, _math(nt, "SUBTRACT", 1.0, dust)), _math(nt, "MULTIPLY", dust, 0.92))
    nt.links.new(r3, bsdf.inputs["Roughness"])
    return m


def build_boh(mats):
    for name, spec in BOH_CLASSES.items():
        mats[name] = build_class(name, spec)
    for name, prof in BOH_WEAR.items():
        if prof == "grime":
            add_grime(mats[name])
        else:
            add_wear(mats[name], prof)
    # Existing classes this batch puts a wear mask on that have none in the review library yet.
    for name, prof in REUSED_WEAR.items():
        if prof and name in mats:
            add_wear(mats[name], prof)
    soften_dust(mats, ["Paint_Enclosure_Grey", "Plastic_Mid", "Plastic_Dark", "Galvanised", "Steel_Painted",
                       "Ceramic_Glazed", "Stainless_Brushed", "Plastic_White"])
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
                   "new_in_batch03": n in BOH_CLASSES, "unity": spec.get("unity", "")}
    return rows


# ---------------------------------------------------------------- Batch43_L1_UpperFloor (added; Batch03's classes above
# are copied unchanged from drylib/materials_boh.py of the art-b03 worktree, which is not merged yet)
# Brass_Aged is Batch29_L1_Jeweller's class (same name and values, defined in that batch's build.py).
B43_CLASSES = {
    "Leather_Brown":     dict(albedo="#5C3D2B", metallic=0.0, smooth=0.48, kind="plain",
                              unity="M_Leather_Brown (new: aged brown hide of the manager's chair, the visitor chair's seat and the club armchair; wear mask: rubbed lighter and smoother on arms and seat fronts)"),
    "Leather_Green":     dict(albedo="#35503F", metallic=0.0, smooth=0.40, kind="plain",
                              unity="M_Leather_Green (new: the tooled green leather inlay of the pedestal desk top)"),
    "Fabric_Rug":        dict(albedo="#7A3B31", metallic=0.0, smooth=0.06, kind="fabric",
                              unity="M_Fabric_Rug (new: madder-red wool pile of the office rug and the hall runner's field; the border is Fabric_Felt)"),
    "Paint_White_Gloss": dict(albedo="#DAD6CB", metallic=0.0, smooth=0.55, kind="plain",
                              unity="M_Paint_White_Gloss (new: old white gloss on steel and timber: radiators, the first-aid box lid, the coat rail; wear mask: chips)"),
    "Brass_Aged":        dict(albedo="#9C8052", metallic=1.0, smooth=0.55, kind="plain",
                              unity="M_Brass_Aged (Batch29_L1_Jeweller's class: aged lacquered brass; here the desk lamp, coat stand hooks, picture frames' hangers, the drinks tray)"),
    "Glass_Green_Shade": dict(albedo="#2F5E40", metallic=0.0, smooth=0.90, kind="plain",
                              unity="M_Glass_Green_Shade (new: cased green glass of the desk lamp's shade, opaque, white inside)"),
    "Glass_Clear":       dict(albedo="#C9D3D0", metallic=0.0, smooth=0.94, kind="glass",
                              unity="M_Glass (existing key Glass, as Glass_Window): picture glass, drinking glasses, the decanter, the microwave window"),
    "Paper_Rota":        dict(albedo="#E9E5D8", metallic=0.0, smooth=0.12, kind="plain", texture="T_L1_Upper_Rota_BC.png",
                              unity="M_Paper_Rota (new, ART_BIBLE 4 Paper: the night rota sheet; base colour T_L1_Upper_Rota_BC on UV0 0..1 over the sheet's front)"),
    "Paper_Checklist":   dict(albedo="#E9E5D8", metallic=0.0, smooth=0.12, kind="plain", texture="T_L1_Upper_Checklist_BC.png",
                              unity="M_Paper_Checklist (new, ART_BIBLE 4 Paper: the closing checklist; T_L1_Upper_Checklist_BC on UV0 0..1)"),
    "Paper_SafeNote":    dict(albedo="#EFE3A6", metallic=0.0, smooth=0.12, kind="plain", texture="T_L1_Upper_SafeNote_BC.png",
                              unity="M_Paper_SafeNote (new, ART_BIBLE 4 Paper: the safe code note, a pale yellow index card; T_L1_Upper_SafeNote_BC on UV0 0..1)"),
    "Paper_Photo":       dict(albedo="#8A8478", metallic=0.0, smooth=0.35, kind="plain", texture="T_L1_Upper_Photos_BC.png",
                              unity="M_Paper_Photo (new: the framed photographs and the trade certificate; T_L1_Upper_Photos_BC, an atlas of four prints on UV0 quarters)"),
    "Book_Cloth":        dict(albedo="#5B4A3C", metallic=0.0, smooth=0.25, kind="plain",
                              unity="M_Book_Cloth (new: cloth and card spines of catalogues, ledgers and box files; per-spine tone from the Wear vertex colour is not used: spines take Book_Cloth, Sign_Blue, Plastic_Red, Cardboard, Paper_Label)"),
}
MAT.CLASSES.update(B43_CLASSES)
B43_WEAR = {"Leather_Brown": "grime", "Leather_Green": "grime", "Fabric_Rug": "fabric", "Paint_White_Gloss": "paint",
            "Book_Cloth": "grime"}


def build_b43(mats, texdir=None):
    """Review node trees of the Batch43 classes (after build_boh). Card classes show their generated texture."""
    import os
    import bpy
    for name, spec in B43_CLASSES.items():
        mats[name] = MAT.build(name, spec) if spec["kind"] in ("fabric", "glass") else build_class(name, spec)
        tex = spec.get("texture")
        if tex and texdir and os.path.isfile(os.path.join(texdir, tex)):
            nt = mats[name].node_tree
            b = nt.nodes["Principled BSDF"]
            uvn = nt.nodes.new("ShaderNodeUVMap")
            uvn.uv_map = "UVMap"
            im = nt.nodes.new("ShaderNodeTexImage")
            im.image = bpy.data.images.load(os.path.join(texdir, tex), check_existing=True)
            nt.links.new(uvn.outputs["UV"], im.inputs["Vector"])
            nt.links.new(im.outputs["Color"], b.inputs["Base Color"])
    for name, prof in B43_WEAR.items():
        if prof == "grime":
            add_grime(mats[name])
        else:
            add_wear(mats[name], prof)
    return mats
