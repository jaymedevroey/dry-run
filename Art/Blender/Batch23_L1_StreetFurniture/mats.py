"""Batch 23 materials: stand-ins for kit slots and this zone's new slots, plus review-only context materials.

Kit slots (Cast_Iron_Black, Timber_Painted_Dark, Emit_Lamp_Warm) belong to feature/M6-art-l1-kit, which builds them in
drylib/materials.py. Until the kit is merged this batch builds a stand-in under the same name, colour sampled from
concept_01. Timber_Hardwood is new and used by this zone only. CTX_* materials dress the review set and are never
exported.
"""

import bpy

from drylib import materials as MAT

# Kit slots: stand-ins under the kit's names (the kit's values win once it is merged).
STANDIN = {
    "Cast_Iron_Black":     dict(albedo="#2C2D2F", metallic=0.0, smooth=0.50, kind="plain",
                                unity="kit slot (stand-in): black painted cast iron and steel; lamp posts, bollards, bin bands, cycle hoop"),
    "Timber_Painted_Dark": dict(albedo="#3A3C3B", metallic=0.0, smooth=0.40, kind="plain",
                                unity="kit slot (stand-in): dark painted timber; the litter bin's slats"),
    "Emit_Lamp_Warm":      dict(albedo="#E6DCC4", metallic=0.0, smooth=0.60, kind="plain",
                                unity="kit slot (stand-in): street and wall lamp glass, frosted; lit street-light #FFC58A x4"),
}
# New slot of this zone.
NEW = {
    "Timber_Hardwood":     dict(albedo="#6E4A34", metallic=0.0, smooth=0.38, kind="wood",
                                unity="new M_Timber_Hardwood: oiled tropical hardwood slats of the bus shelter bench, weathered red-brown; straight grain along the slat"),
}
LAMP_LIT = ("#FFC58A", 4.0)       # ART_BIBLE 3.1 street-light, HDR 4 (ART_BIBLE 4 Emissive 2 to 6)

CTX = {
    "CTX_Asphalt":  ("#3C3D3F", 0.72),
    "CTX_Flag":     ("#8E8A83", 0.62),
    "CTX_Kerb":     ("#9A968F", 0.55),
    "CTX_Quay":     ("#8A8276", 0.35),
    "CTX_Mud":      ("#5A4B3C", 0.30),
    "CTX_Water":    ("#1C2321", 0.96),
    "CTX_Brick":    ("#7E4A3A", 0.20),
    "CTX_Stone":    ("#B3A386", 0.25),
    "CTX_Render":   ("#CFC8BA", 0.25),
    "CTX_Slate":    ("#4A4E53", 0.45),
    "CTX_Window":   ("#24282B", 0.85),
    "CTX_Car":      ("#55585D", 0.80),
    "CTX_Prop":     ("#6E6B66", 0.30),
    "CTX_Foliage":  ("#5B5A34", 0.20),
    "CTX_Rail":     ("#2C2D2F", 0.50),
}


def _wet(m, smooth):
    """Wet ground for the review renders: smooth with rougher patches (puddles where the noise is low)."""
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.35
    n.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.42
    mr.inputs["From Max"].default_value = 0.6
    mr.inputs["To Min"].default_value = 0.04
    mr.inputs["To Max"].default_value = 1.0 - smooth + 0.12
    nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])


def build(materials):
    for name, spec in list(STANDIN.items()) + list(NEW.items()):
        if name not in MAT.CLASSES:
            MAT.CLASSES[name] = spec
            materials[name] = MAT.build(name, spec)
    for name, (hexc, smooth) in CTX.items():
        materials[name] = MAT.build(name, dict(albedo=hexc, smooth=smooth, kind="plain"))
        if name in ("CTX_Asphalt", "CTX_Flag", "CTX_Kerb", "CTX_Quay"):
            _wet(materials[name], smooth)
    lit = MAT.emissive("CTX_WindowLit", "#FFD9A0", 0.0)
    materials["CTX_WindowLit"] = lit
    lamp = materials["Emit_Lamp_Warm"]
    nt = lamp.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = MAT.hex_lin(LAMP_LIT[0])
    b.inputs["Emission Strength"].default_value = LAMP_LIT[1]
    # Review only: shadow rays pass the frosted panes, so the light inside the lantern leaves through the glass and
    # the cast iron tray and canopy shade the ground under it and the sky above it, as a real lantern does.
    out = nt.nodes["Material Output"]
    lp = nt.nodes.new("ShaderNodeLightPath")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = MAT.hex_lin("#FFE9CC")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(b.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return materials


def set_lamp(materials, strength):
    materials["Emit_Lamp_Warm"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength


def set_windows(materials, strength):
    materials["CTX_WindowLit"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = strength


def table():
    out = {}
    for name, spec in list(STANDIN.items()) + list(NEW.items()):
        out[name] = {"albedo_srgb": spec["albedo"], "metallic": spec["metallic"], "smoothness": spec["smooth"],
                     "status": "kit stand-in" if name in STANDIN else "new", "what": spec["unity"]}
    out["Emit_Lamp_Warm"]["lit"] = {"colour": LAMP_LIT[0], "hdr_strength": LAMP_LIT[1]}
    return out