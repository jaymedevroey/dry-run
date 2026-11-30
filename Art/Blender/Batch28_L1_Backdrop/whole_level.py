"""Batch 28 review: the whole level through Batch40's assemble.py, unchanged, with two additions that the assembly
needs for this batch's placement.json (and should take over itself):

1. a placement row may name a Batch35 library model (field `batch`, FBX `SM_L1_Trees_*`): it is imported from
   Art/Export/Batch35_L1_Trees, with the library's leaf materials;
2. library models placed directly are not stand-ins: place_trees leaves them alone (no swap step).

Output goes to Builds/art-review/Batch28_L1_Backdrop/assembly (not Batch40's folder). Same stages and arguments:
  blender --background --factory-startup --python whole_level.py -- --stage build
  blender --background <Builds/art-review/Batch28_L1_Backdrop/assembly/assembly.blend> --python whole_level.py -- --stage render --round N [--night]
"""

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(REPO, "Art", "Blender", "Batch40_L1_Assembly", "assemble.py")

code = open(SRC, encoding="utf-8").read()
code = re.sub(r"\nmain\(\)\s*$", "\n", code)
ns = {"__file__": SRC, "__name__": "assemble_batch28"}
exec(compile(code, SRC, "exec"), ns)

ns["OUT"] = os.path.join(REPO, "Builds", "art-review", "Batch28_L1_Backdrop", "assembly")
ns["BLEND"] = os.path.join(ns["OUT"], "assembly.blend")
LIB = os.path.join(REPO, "Art", "Export", "Batch35_L1_Trees")

_import = ns["import_model"]


def import_model(fbx):
    if not os.path.exists(fbx) and os.path.basename(fbx).startswith("SM_L1_Trees_"):
        fbx = os.path.join(LIB, os.path.basename(fbx))
    return _import(fbx)


ns["import_model"] = import_model

_mset = ns["build_material_set"]


def build_material_set(zones, used):
    final, source = _mset(zones, used)
    for s, png, sm in (("Foliage_Card_Autumn", "T_L1_LeafAtlas_Autumn.png", 0.18),
                       ("Foliage_Card_Green", "T_L1_LeafAtlas_Green.png", 0.22)):
        if s in used:
            final[s], source[s] = ns["leaf_material"](s, os.path.join(LIB, png), sm), "Batch35 (direct placement)"
    return final, source


ns["build_material_set"] = build_material_set
ns["TREE_KEEP"] = tuple(ns["TREE_KEEP"]) + ("SM_L1_Trees_",)

_haze = ns["haze"]


def haze(key):
    """3. the haze mix must not light the cut-out parts of leaf cards (alpha 0): without this every library tree beyond
    150 m renders as a pale glowing blob"""
    import bpy
    _haze(key)
    tag = ns["HAZE_TAG"]
    for m in bpy.data.materials:
        nt = m.node_tree
        if nt is None or nt.nodes.get(tag) is None or nt.nodes.get(tag + "_alpha") is not None:
            continue
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None or not bsdf.inputs["Alpha"].is_linked:
            continue
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation, mul.name = "MULTIPLY", tag + "_alpha"
        nt.links.new(nt.nodes[tag + "_max"].outputs[0], mul.inputs[0])
        nt.links.new(bsdf.inputs["Alpha"].links[0].from_socket, mul.inputs[1])
        nt.links.new(mul.outputs[0], nt.nodes[tag].inputs["Fac"])


ns["haze"] = haze

_setup = ns["setup_render"]


def setup_render(res_x, samples):
    """4. the library's _Far trees stack many leaf cards: 8 transparent bounces leave their crowns black"""
    import bpy
    dev = _setup(res_x, samples)
    bpy.context.scene.cycles.transparent_max_bounces = 48
    return dev


ns["setup_render"] = setup_render

_c = ns["BLOCK"]["camera"]
ns["VIEWS"].update({
    # review only: the concept camera's position with a wide lens, and the backdrop from the air
    "concept_wide": ("high", tuple(_c["pos"]), _c["yaw_deg"], -8.0, None),
    "air_ne": ("high", (-120.0, 140.0, -160.0), 38.0, -24.0, None),
    # round 3 acceptance views: where a player can stand
    "landing": ("eye", (11.0, 3.2 + 1.65, 4.6), 40.0, 18.0, None),          # fire-escape landing P40, north-east, up
    "upstairs_north": ("eye", (7.0, 4.85, 11.6), 18.0, 2.0, None),          # first-floor height over the yard behind
    "street_north": ("eye", (-6.6, 1.65, 12.0), 4.0, 2.0, None),            # Canal Side, past the roadworks
    "tunnel": ("eye", (6.0, 1.65, -6.2), 92.0, 1.0, None),                  # through the viaduct underpass
    "quay_west": ("eye", (-10.4, 1.65, -14.6), 356.0, 1.0, None),           # along the canal's west arm to the bridge
})
for _k in ("L", "M", "R"):
    ns["VIEWS"]["concept_top" + _k] = ("concept", None, None, None, None)
_set_view = ns["set_view"]


def set_view(name):
    """concept_topL / M / R: the concept camera zoomed 3x on the left / middle / right of the top third of its frame"""
    cam = _set_view(name)
    cam.data.shift_x = cam.data.shift_y = 0.0
    if name.startswith("concept_top"):
        c = ns["BLOCK"]["camera"]
        import math
        cam.data.angle_y = 2 * math.atan(c["height"] / 6 / c["focal_px"])
        # vertical sensor fit: shift is measured in frame heights
        cam.data.shift_x = {"L": -1.0, "M": 0.0, "R": 1.0}[name[-1]] * c["width"] / c["height"]
        cam.data.shift_y = 1.0
    return cam


ns["set_view"] = set_view
os.makedirs(ns["OUT"], exist_ok=True)
ns["main"]()
