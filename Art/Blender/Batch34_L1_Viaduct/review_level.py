"""Batch 34 and 23 review: the whole level through Batch40's assemble.py, unchanged, with these additions (the same as
Batch28's whole_level.py, plus one for this batch):

1. placement rows that name a Batch35 library model (FBX SM_L1_Trees_*) import from Art/Export/Batch35_L1_Trees;
2. library models placed directly, and SM_L1_Viaduct_Ivy (finished leaf-card cover on the library's Foliage_Card
   slots, not a stand-in mass), are left alone by place_trees: the assembly and the Unity import should do the same;
3. the haze does not light the cut-out parts of leaf cards; more transparent bounces for stacked cards.

Blend: Builds/art-review/Batch34_L1_Viaduct/assembly/assembly.blend. Renders: Builds/art-review/<--outbatch>/round<N>/.
  blender --background --factory-startup --python review_level.py -- --stage build
  blender --background <blend> --python review_level.py -- --stage render --outbatch Batch34_L1_Viaduct --round 5 --views a,b [--night]
  blender --background <blend> --python review_level.py -- --stage probe
"""

import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(REPO, "Art", "Blender", "Batch40_L1_Assembly", "assemble.py")

code = open(SRC, encoding="utf-8").read()
code = re.sub(r"\nmain\(\)\s*$", "\n", code)
ns = {"__file__": SRC, "__name__": "assemble_batch34"}
exec(compile(code, SRC, "exec"), ns)

ns["OUT"] = os.path.join(REPO, "Builds", "art-review", "Batch34_L1_Viaduct", "assembly")
ns["BLEND"] = os.path.join(ns["OUT"], "assembly.blend")
LIB = os.path.join(REPO, "Art", "Export", "Batch35_L1_Trees")
argv = ns["argv"]
arg = ns["arg"]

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
ns["TREE_KEEP"] = tuple(ns["TREE_KEEP"]) + ("SM_L1_Trees_", "SM_L1_Viaduct_Ivy")
_haze = ns["haze"]


def haze(key):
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
    import bpy
    dev = _setup(res_x, samples)
    bpy.context.scene.cycles.transparent_max_bounces = 48
    return dev


ns["setup_render"] = setup_render
# lights of the models this round adds (level offset from the pivot, watts, radius)
ns["LAMP_LIGHTS"].update({
    "SM_L1_Viaduct_StreetLamp": ((-0.78, 5.22, 0.0), 120.0, 0.12),
})
EYE = 1.65
ns["VIEWS"].update({
    # viaduct: the underpass from the near mouth (eye on the carriageway, y -0.12), along the quay, the south foot
    "vu_mouth": ("eye", (13.6, EYE - 0.12, -6.4), 90.0, 1.5, None),
    "vu_mouth_n": ("look", (14.2, EYE, -2.2), (40.0, 2.4, -7.0), None, None),
    "vu_quay": ("eye", (2.9, EYE, -14.6), 72.0, 6.0, None),
    "vu_quay_far": ("eye", (-10.2, EYE, -15.0), 97.0, 2.0, None),
    "vu_south_foot": ("look", (-12.0, -1.5 + EYE, -27.5), (11.0, -1.0, -58.0), None, None),
    "vu_south_end": ("look", (-14.0, 5.0, -78.0), (10.0, 0.0, -58.0), None, None),
    "vu_south_end2": ("look", (30.0, 4.0, -80.0), (12.0, 0.0, -58.0), None, None),
    "vu_top_east": ("look", (36.0, 70.0, -22.0), (36.0, 0.0, -8.0), None, None),
    "vu_beyond_probe": ("eye", (30.5, EYE - 0.12, -6.4), 90.0, 1.5, None),
    "vu_concept_crop": ("concept", None, None, None, None),
    "vu_air_east": ("look", (10.0, 22.0, -30.0), (34.0, 0.0, -4.0), None, None),
    # furniture: the shelter from the pavement and the road, from inside; the pieces at 1.5 m
    "fs_shelter_pave": ("look", (-9.7, EYE, -2.6), (-10.2, 1.1, -7.6), None, None),
    "fs_shelter_road": ("look", (-6.6, EYE, -10.9), (-10.2, 1.2, -7.4), None, None),
    "fs_shelter_inside": ("look", (-10.45, EYE, -8.9), (-3.0, 1.2, -4.0), None, None),
    "fs_lamp": ("look", (-9.2, 1.5, -1.4), (-10.8, 2.6, 0.1), None, None),
    "fs_bin": ("look", (-9.0, 1.5, -4.4), (-10.3, 0.6, -3.3), None, None),
    "fs_bollards": ("look", (0.3, 1.5, -5.2), (1.4, 0.3, -3.1), None, None),
    "fs_sign": ("look", (14.6, 1.5, -4.4), (16.3, 1.3, -3.0), None, None),
    "fs_bench": ("look", (-9.3, 1.5, -9.6), (-10.4, 0.4, -8.0), None, None),
})


def probe():
    """The ground along both faces of the viaduct: rays down 0.4 m outside each face every metre."""
    import bpy
    from mathutils import Vector
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    rows = []
    for side, x0, sgn in (("west", 6.22, -1.0), ("east", 15.22, 1.0)):
        for i in range(0, 121):
            n = -60.0 + i
            x = x0 + 0.2 * (n + 60.0) + sgn * 0.4
            o = Vector((x, n, 30.0))
            hits = []
            for _ in range(10):
                hit, loc, nrm, idx, ob, mtx = sc.ray_cast(dg, o, Vector((0, 0, -1)), distance=80.0)
                if not hit:
                    break
                hits.append((round(loc.z, 2), ob.get("zone", ob.name), ob.get("model", "")))
                o = loc - Vector((0, 0, 0.01))
            rows.append(dict(side=side, n=n, x=round(x, 2), hits=hits))
    path = os.path.join(REPO, "Builds", "art-review", "Batch34_L1_Viaduct", "probe_foot.json")
    json.dump(rows, open(path, "w"), indent=0)
    print("probe ->", path)


def main():
    import bpy  # noqa: F401
    stage = arg("--stage", "build")
    os.makedirs(ns["OUT"], exist_ok=True)
    ns["LOGF"] = open(os.path.join(ns["OUT"], "assemble.log"), "a", encoding="utf-8")
    if stage == "build":
        zones = arg("--zones")
        ns["stage_build"](zones.split(",") if zones else ns["DEFAULT_ZONES"])
    elif stage == "render":
        ns["OUT"] = os.path.join(REPO, "Builds", "art-review", arg("--outbatch", "Batch34_L1_Viaduct"))
        key = "night" if "--night" in argv else "day"
        ns["stage_render"](arg("--views").split(","), key, int(arg("--samples", "32")))
    elif stage == "probe":
        probe()


main()
