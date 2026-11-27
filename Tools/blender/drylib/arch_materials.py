"""Architecture classes (added for Batch06_Architecture; new module: it only adds keys to materials.CLASSES and builds
review detail on them, nothing existing changes).

Each new slot either maps to a material the level already has (the builder keys Stairs and Roof_Membrane, the
ArtPass trim variants Skirting_Front, Skirting_Back and Cornice), or is a new variant with the reason given in
`unity`. Albedo luma stays inside sRGB 40..235 (ART_BIBLE 3.2).
"""

from . import materials as MAT

ARCH_CLASSES = {
    # New variants (Unity material to be made by the import package).
    "Powder_Coat_Anthracite": dict(albedo="#3B4045", metallic=0.0, smooth=0.55, kind="plain",
        unity="M_Powder_Coat_Anthracite (new variant, exterior zone: polyester powder coat RAL 7016 class on the aluminium "
              "shopfront and door; semi-gloss, smoother than the satin door paint; wear mask: weathering dirt B, chips R to "
              "bare aluminium #A6A9AC)"),
    "Stone_Granite": dict(albedo="#3A3936", metallic=0.0, smooth=0.80, kind="plain",
        unity="M_Stone_Granite (new: polished dark granite stall riser and cill; no stone class exists in ART_BIBLE 4; "
              "speckle 1 to 4 mm feldspar #5A5853 and quartz #6E6C66, dirt B at the foot)"),
    "Glass_Crazed": dict(albedo="#D3DCD8", metallic=0.0, smooth=0.40, kind="plain",
        unity="M_Glass_Crazed (new: the fracture lines of a cracked or smashed laminated pane; transparent, alpha 0.55, "
              "scatters white; M_Glass cannot show a fracture, the clear class has no albedo)"),
    # Existing level materials (no new Unity material).
    "Concrete_Stair": dict(albedo="#959390", metallic=0.0, smooth=0.38, kind="plain",
        unity="Builder key Stairs (MaterialLibrary: Concrete 0.38): the stair flight replaces the builder's step boxes"),
    "Roof_Membrane": dict(albedo="#4A4A4C", metallic=0.0, smooth=0.25, kind="plain",
        unity="Variant Roof_Membrane (MaterialLibrary: Asphalt 0.25), the roof's own finish: the hatch upstand flashing"),
    "Skirting_Front": dict(albedo="#CFC9BC", metallic=0.0, smooth=0.45, kind="plain",
        unity="Variant Skirting_Front (MaterialLibrary: Paint tint CFC9BC), front-of-house painted timber trims"),
    "Skirting_Back": dict(albedo="#4A4C4E", metallic=0.0, smooth=0.35, kind="plain",
        unity="Variant Skirting_Back (MaterialLibrary: Plastic tint 4A4C4E), back-of-house PVC cove skirting"),
    "Cornice": dict(albedo="#E3DFD5", metallic=0.0, smooth=0.30, kind="plain",
        unity="Variant Cornice (MaterialLibrary: Paint tint E3DFD5), painted plaster cornice"),
}

# Wear profiles for the review nodes (materials.add_wear): which look the Wear mask gives each slot.
ARCH_WEAR = {
    "Powder_Coat_Anthracite": "paint", "Stone_Granite": "plastic", "Concrete_Stair": "plastic",
    "Roof_Membrane": "plastic", "Skirting_Front": "paint", "Skirting_Back": "plastic", "Cornice": "plastic",
    "Stainless_Brushed": "metal", "Galvanised": "metal", "Aluminium_Cast": "metal", "Rubber_Smooth": "plastic",
    "Rubber_Grip": "plastic", "Plastic_Mid": "plastic", "Plastic_Dark": "plastic", "Plastic_White": "plastic",
    "Steel_Painted_Worn": "paint",
}


def register():
    for k, v in ARCH_CLASSES.items():
        MAT.CLASSES.setdefault(k, v)


def build_details(mats):
    """Review only: granite speckle, then the wear mask on every slot this batch uses."""
    import bpy
    g = mats.get("Stone_Granite")
    if g is not None:
        nt = g.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        mp = MAT._coords(nt, (1.0, 1.0, 1.0))
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 380.0
        nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
        r = nt.nodes.new("ShaderNodeValToRGB")
        cr = r.color_ramp
        cr.interpolation = "CONSTANT"
        cr.elements[0].color = MAT.hex_lin("#2C2B29")
        cr.elements[1].position = 0.35
        cr.elements[1].color = MAT.hex_lin("#3A3936")
        e = cr.elements.new(0.78)
        e.color = MAT.hex_lin("#5A5853")
        e = cr.elements.new(0.93)
        e.color = MAT.hex_lin("#6E6C66")
        nt.links.new(vor.outputs["Color"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    c = mats.get("Glass_Crazed")
    if c is not None:
        b = c.node_tree.nodes["Principled BSDF"]
        b.inputs["Transmission Weight"].default_value = 0.35
        b.inputs["Alpha"].default_value = 0.85
    cs = mats.get("Concrete_Stair")
    if cs is not None:
        nt = cs.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        mp = MAT._coords(nt, (1.0, 1.0, 1.0))
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 18.0
        n.inputs["Detail"].default_value = 8.0
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        r = MAT._ramp(nt, n.outputs["Fac"], MAT.hex_lin("#8C8A86"), MAT.hex_lin("#9E9B95"))
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    for name, profile in ARCH_WEAR.items():
        if name in mats and not mats[name].get("_b06_wear"):
            MAT.add_wear(mats[name], profile)
            mats[name]["_b06_wear"] = True
    return mats
