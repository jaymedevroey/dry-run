"""Batch 35: one tree and plant library for the whole of level L1 (trees, shrubs, hedge, ivy), near and far versions.

    blender.exe --background --factory-startup --python Art/Blender/Batch35_L1_Trees/build.py -- --round 1
    options: --atlas (re-render the leaf atlases), --no-render, --only Name[,Name], --samples N
Output: Art/Export/Batch35_L1_Trees/SM_L1_Trees_<Name>.fbx and _Far.fbx, T_L1_LeafAtlas_Autumn.png and _Green.png,
catalogue.json; review renders in Builds/art-review/Batch35_L1_Trees/round<N>/.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))
sys.path.insert(0, HERE)

from drylib import export as E          # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402

import atlas as A                       # noqa: E402
import grow as G                        # noqa: E402
import mesh as M                        # noqa: E402
import special as S                     # noqa: E402
from species import ORDER, SPECIES      # noqa: E402

BATCH = "Batch35_L1_Trees"
OUT = os.path.join(REPO, "Art", "Export", BATCH)
ATLAS = {"autumn": os.path.join(OUT, "T_L1_LeafAtlas_Autumn.png"),
         "green": os.path.join(OUT, "T_L1_LeafAtlas_Green.png")}
CARD_SLOT = {"autumn": "Foliage_Card_Autumn", "green": "Foliage_Card_Green"}
PREFIX = "SM_L1_Trees_"

# New slots of this batch (reported; the Unity package maps them to alpha-cut, two-sided foliage materials).
NEW_SLOTS = {
    "Foliage_Card_Autumn": dict(albedo="T_L1_LeafAtlas_Autumn.png (mean #8A6F45)", metallic=0.0, smooth=0.18,
                                note="alpha-cut (cutoff 0.5), two-sided, autumn leaf and bare-twig spray cards"),
    "Foliage_Card_Green": dict(albedo="T_L1_LeafAtlas_Green.png (mean #4A5530)", metallic=0.0, smooth=0.22,
                               note="alpha-cut (cutoff 0.5), two-sided, ivy, hedge and shrub spray cards"),
}


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    a = dict(round=1, atlas=False, render=True, only=None, samples=32)
    i = 0
    while i < len(argv):
        k = argv[i]
        if k == "--round":
            a["round"] = int(argv[i + 1]); i += 1
        elif k == "--atlas":
            a["atlas"] = True
        elif k == "--no-render":
            a["render"] = False
        elif k == "--only":
            a["only"] = argv[i + 1].split(","); i += 1
        elif k == "--samples":
            a["samples"] = int(argv[i + 1]); i += 1
        i += 1
    return a


def card_material(name, png):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png, check_existing=True)
    tex.interpolation = "Linear"
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.8
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(tex.outputs["Color"], tr.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.25
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
    cut = nt.nodes.new("ShaderNodeMath")
    cut.operation = "GREATER_THAN"
    cut.inputs[1].default_value = 0.5
    nt.links.new(tex.outputs["Alpha"], cut.inputs[0])
    tp = nt.nodes.new("ShaderNodeBsdfTransparent")
    m2 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cut.outputs["Value"], m2.inputs["Fac"])
    nt.links.new(tp.outputs["BSDF"], m2.inputs[1])
    nt.links.new(mix.outputs["Shader"], m2.inputs[2])
    nt.links.new(m2.outputs["Shader"], out.inputs["Surface"])
    m.diffuse_color = (0.3, 0.25, 0.15, 1.0)
    return m


def plain_material(name, hexc, rough=0.9):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = MAT.hex_lin(hexc)
    b.inputs["Roughness"].default_value = rough
    return m


class Holder:
    def __init__(self, name, obj):
        self.name, self.obj = name, obj


def fit_tree(P):
    lo, hi = P.get("budget", (12000, 25000))
    P.setdefault("density", 1.0)
    P.setdefault("card_density", 1.0)
    for attempt in range(10):
        stems, env, rng = G.grow_tree(P)
        md, cards = M.build_near(P, stems, env, rng)
        t = md.tris()
        if t > hi:
            P["density"] *= 0.84
            P["card_density"] *= 0.92
            continue
        if t < lo and attempt < 5:
            P["density"] *= 1.15
            P["card_density"] *= 1.05
            continue
        break
    far = M.build_far(P, stems, cards, rng)
    return stems, md, cards, far, rng

SPECIAL = {
    "Hedge_Section": dict(fn=S.hedge, atlas="green", ids=["K07"], budget=2990,
                          use="Garden hedge, 3.0 m section, tiles end to end along x at 3.0 m pitch",
                          pivot="base, centre of the section; length along x", far_vox=0.75, wall=None),
    "Ivy_Patch": dict(fn=S.ivy_patch, atlas="green", ids=["viaduct", "yard walls"], budget=2990,
                      use="Ivy climbing a wall face, 3 x 4 m",
                      pivot="on the wall face (plane y = 0, wall at +y, ivy at -y), foot of the patch, centre",
                      far_vox=0.8, wall=(0, 0, 0)),
    "Ivy_Hanging": dict(fn=S.ivy_hanging, atlas="green", ids=["viaduct", "yard walls"], budget=2990,
                        use="Ivy over a wall top, hanging 2 to 3 m down the face",
                        pivot="front edge of the wall top (top z = 0 for y >= 0, face y = 0), centre of the 3 m width",
                        far_vox=0.8, wall=(0, 0, 3.6)),
}


def build_special(name, spec):
    stems, cards = spec["fn"]()
    rng = G.random.Random(7)
    for attempt in range(8):
        md = M.MeshData()
        for st in stems:
            M.tube(md, st, 4 if st.level == 0 else 3, 0, close=True)
        lo = Vector((min(c.base.x for c in cards), min(c.base.y for c in cards), min(c.base.z for c in cards)))
        hi = Vector((max(c.base.x for c in cards), max(c.base.y for c in cards), max(c.base.z for c in cards)))
        centre = (lo + hi) / 2
        sq = (max(0.5, (hi - lo).x / 2), max(0.5, (hi - lo).z / 2))
        if name != "Hedge_Section":
            centre = centre + Vector((0, 3.0, 0))           # wall plants: normals lean off the wall
        for c in cards:
            M.emit_card(md, c, 1, centre, bend=0.5, squash=sq)
        if md.tris() <= spec["budget"]:
            break
        cards = cards[: int(len(cards) * 0.9)]
    P = dict(far_level=0, far_vox=1.0, crown_w=(hi - lo).x, height=(hi - lo).z, crown_base=lo.z, far_card=1.3,
             far_min=1, bend=0.5)
    P["far_vox"] = max(P["crown_w"], P["height"]) / spec["far_vox"] / 4.0
    P["far_vox"] = max(P["crown_w"], P["height"]) / P["far_vox"]
    far = far_special(name, stems, cards, P, rng, centre, sq)
    return dict(stems=stems, md=md, cards=cards, far=far, P=P)


def far_special(name, stems, cards, P, rng, centre, sq):
    """Wall plants and the hedge: the main stems at 3 sides and the cards merged by voxel, facing like the near ones."""
    vox = P["crown_w"] / 6.0
    for attempt in range(10):
        md = M.MeshData()
        for st in stems:
            if st.level == 0:
                M.tube(md, st, 3, 0, every=2, close=True)
        groups = {}
        for c in cards:
            m = c.base + c.up * c.h * 0.5
            k = (int(math.floor(m.x / vox)), int(math.floor(m.y / vox)), int(math.floor(m.z / vox)))
            groups.setdefault(k, []).append(c)
        out = []
        for k, cs in groups.items():
            m = sum((c.base + c.up * c.h * 0.5 for c in cs), Vector()) / len(cs)
            n = sum((c.nrm if c.nrm.dot(c.base - centre) >= 0 else -c.nrm for c in cs), Vector()).normalized()
            u = sum((c.up for c in cs), Vector()).normalized()
            s = vox * 1.45
            tile = max(set(c.tile for c in cs), key=[c.tile for c in cs].count)
            out.append(S.card_facing(m - u * s * 0.5, u, n, s, s, tile, 0.0))
        if md.tris() + 2 * len(out) <= 590:
            break
        vox *= 1.12
    for c in out:
        M.emit_card(md, c, 1, centre, bend=0.5, squash=sq)
    return md


def measure(obj):
    vs = [v.co for v in obj.data.vertices]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return mn, mx


def trunk_radius(stems, P):
    """Trunk radius at the ground: the stem radius at z = 0 and, with the root flare, the widest radius there."""
    st = stems[0]
    for i in range(len(st.pts) - 1):
        if st.pts[i].z <= 0.0 <= st.pts[i + 1].z:
            f = (0.0 - st.pts[i].z) / max(1e-6, st.pts[i + 1].z - st.pts[i].z)
            r = st.rad[i] + (st.rad[i + 1] - st.rad[i]) * f
            return round(r, 3), round(r * (1.0 + P["trunk"].get("flare", 0.0)), 3)
    return round(st.rad[0], 3), round(st.rad[0], 3)

# ------------------------------------------------------------------------------------------------- review renders

SKY = "#A7A9AC"


def sky_world(scene, colour, cam_strength, light_strength):
    """Overcast review sky: the camera sees the sky at cam_strength, the scene is lit at light_strength. The concept
    paintings lift the shade under a grey sky; this keeps the sky value of the reference while the foliage is lit
    to the reference's values (a review key only, nothing exported)."""
    R.world(scene, colour, cam_strength)
    w = scene.world
    nt = w.node_tree
    bg = nt.nodes["Background"]
    out = [n for n in nt.nodes if n.type == "OUTPUT_WORLD"][0]
    bg2 = nt.nodes.new("ShaderNodeBackground")
    bg2.inputs["Color"].default_value = MAT.hex_lin(colour)
    bg2.inputs["Strength"].default_value = light_strength
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg2.outputs["Background"], mix.inputs[1])
    nt.links.new(bg.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def review_set(scene, mats):
    coll = bpy.data.collections.new("ReviewSet")
    scene.collection.children.link(coll)
    sky_world(scene, SKY, 1.0, 4.2)
    me = bpy.data.meshes.new("Ground")
    s = 400.0
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("Ground", me)
    me.materials.append(plain_material("Review_Ground", "#4B4A3D", 0.95))
    coll.objects.link(g)
    return coll


def wall_box(coll, mats, x0, x1, y0, y1, z0, z1, name="Wall"):
    me = bpy.data.meshes.new(name)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    me.from_pydata(v, [], f)
    me.materials.append(mats["Brick_RedBrown"])
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def eye_camera(scene, D, H, W, eye=1.65, az=0.0, res_h=600, target_x=0.0):
    top = math.atan((H * 1.04 - eye) / max(0.5, D - W * 0.15))
    bot = -math.atan(eye / max(0.5, D - W * 0.5)) - 0.03
    vfov = (top - bot) * 1.08
    pitch = (top + bot) / 2
    hh = math.atan(W * 0.62 / max(0.5, D - W * 0.5))
    aspect = max(0.62, min(1.8, math.tan(hh) / math.tan(vfov / 2)))
    cam_loc = Vector((target_x + math.sin(az) * -D, -math.cos(az) * D, eye))
    tgt = Vector((target_x, 0, eye + D * math.tan(pitch)))
    cam = R.camera(scene, "ReviewCam", cam_loc, tgt, fov=math.degrees(vfov))
    scene.render.resolution_y = res_h
    scene.render.resolution_x = int(res_h * aspect) // 2 * 2
    return cam


def render_to(scene, path):
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def show_only(objs, keep):
    for o in objs:
        o.hide_render = o not in keep


def render_models(scene, built, review, rdir, mats):
    objs = []
    for b in built.values():
        objs += [b["obj"], b["far_obj"]]
    for name, b in built.items():
        H = b["height"]
        W = max(b["width"], 1.0)
        keep = [b["obj"]]
        extra = []
        if name.startswith("Hedge"):
            for dx in (-3.0, 3.0):
                cp = b["obj"].copy()
                cp.location.x = dx
                scene.collection.objects.link(cp)
                extra.append(cp)
            W = 9.0
        if name == "Ivy_Patch":
            extra.append(wall_box(scene.collection, mats, -2.5, 2.5, 0.0, 0.4, 0.0, 4.6, "IvyWall"))
            H, W = 4.8, 5.0
        if name == "Ivy_Hanging":
            extra.append(wall_box(scene.collection, mats, -2.5, 2.5, 0.0, 0.4, 0.0, 3.6, "IvyWall"))
            b["obj"].location.z = 3.6
            H, W = 4.2, 5.0
        show_only(objs, keep + extra)
        dists = (15.0, 40.0) if H > 6.0 else ((6.0, 15.0) if H > 2.5 else (4.0, 10.0))
        if name.startswith("Ivy") or name.startswith("Hedge"):
            dists = (6.0, 15.0)
        cx = b.get("cx", 0.0)
        for D in dists:
            eye_camera(scene, D, H, W, az=0.0, target_x=cx)
            render_to(scene, os.path.join(rdir, f"{name}_d{int(D)}.jpg"))
        # far version beside the near one at the far distance
        b["far_obj"].location = b["obj"].location.copy()
        show_only(objs, [b["far_obj"]] + extra)
        eye_camera(scene, dists[1], H, W, az=0.0, target_x=cx)
        render_to(scene, os.path.join(rdir, f"{name}_far_d{int(dists[1])}.jpg"))
        for e in extra:
            bpy.data.objects.remove(e)
        b["obj"].location.z = 0.0
        b["far_obj"].location.z = 0.0
    show_only(objs, [])


def render_canal_row(scene, built, rdir, mats, samples):
    """The RowTree models along a canal bank, seen as in view_C (left half): from the near towpath, looking north
    along the water with the row on the far bank."""
    coll = bpy.data.collections.new("CanalRow")
    scene.collection.children.link(coll)
    water = bpy.data.meshes.new("Water")
    water.from_pydata([(-14, -20, -1.1), (0, -20, -1.1), (0, 200, -1.1), (-14, 200, -1.1)], [], [(0, 1, 2, 3)])
    water.materials.append(mats["Water_Canal"])
    coll.objects.link(bpy.data.objects.new("Water", water))
    cut = bpy.data.meshes.new("CanalCut")
    cut.from_pydata([(-14, -20, -0.01), (0, -20, -0.01), (0, 200, -0.01), (-14, 200, -0.01)], [], [(0, 1, 2, 3)])
    # the ground plane is at z = 0 everywhere: hide its canal strip under a cut-out made of two banks
    g = bpy.data.objects.get("Ground")
    g.hide_render = True
    for x0, x1, mat in ((-200, -14, "Review_Ground"), (0, 200, "Review_Ground")):
        me = bpy.data.meshes.new("Bank")
        me.from_pydata([(x0, -60, 0), (x1, -60, 0), (x1, 300, 0), (x0, 300, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(bpy.data.materials[mat])
        coll.objects.link(bpy.data.objects.new("Bank", me))
    for x in (-14.0, 0.0):
        me = bpy.data.meshes.new("Quay")
        me.from_pydata([(x, -20, -1.2), (x, 200, -1.2), (x, 200, 0), (x, -20, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(mats["Stone_Quay"])
        coll.objects.link(bpy.data.objects.new("Quay", me))
    rng = G.random.Random(5)
    names = ["RowTree_Tall_A", "RowTree_Tall_B", "RowTree_Tall_C"]
    y = -2.0
    k = 0
    while y < 160:
        nm = names[k % 3] if rng.random() > 0.2 else rng.choice(names)
        src = built[nm]["obj"] if y < 70 else built[nm]["far_obj"]
        cp = src.copy()
        cp.hide_render = False
        cp.location = Vector((-16.5 + rng.uniform(-0.8, 0.8), y, 0))
        cp.rotation_euler.z = rng.uniform(0, 6.28)
        s = rng.uniform(0.9, 1.08)
        cp.scale = (s, s, s)
        coll.objects.link(cp)
        if rng.random() < 0.6 and "Shrub_C" in built:
            sh = built[rng.choice(["Shrub_B", "Shrub_C"])]["obj"].copy()
            sh.hide_render = False
            sh.location = Vector((-15.2, y + rng.uniform(2, 4), 0))
            sh.rotation_euler.z = rng.uniform(0, 6.28)
            coll.objects.link(sh)
        y += rng.uniform(5.5, 7.5)
        k += 1
    cam = R.camera(scene, "ReviewCam", (-1.5, -6.0, 2.2), (-13.0, 22.0, 8.5), fov=56.0)
    scene.render.resolution_x, scene.render.resolution_y = 796, 900
    render_to(scene, os.path.join(rdir, "canal_row.jpg"))
    bpy.data.collections.remove(coll)
    g.hide_render = False

# ------------------------------------------------------------------------------------------------------------- main

def main():
    a = args()
    t0 = time.time()
    rdir = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{a['round']}")
    os.makedirs(rdir, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    R.setup_cycles(scene, a["samples"], (640, 640))
    scene.cycles.transparent_max_bounces = 96
    scene.cycles.max_bounces = 96
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 2
    for key, tiles in (("autumn", A.AUTUMN), ("green", A.GREEN)):
        if a["atlas"] or not os.path.exists(ATLAS[key]):
            A.render_atlas(tiles, ATLAS[key], 1 if key == "autumn" else 2)
    mats = MAT.build_l1()
    for key in ATLAS:
        mats[CARD_SLOT[key]] = card_material(CARD_SLOT[key], ATLAS[key])
    coll = bpy.data.collections.new(BATCH)
    scene.collection.children.link(coll)
    built = {}
    catalogue = []
    names = list(ORDER) + list(SPECIAL)
    if a["only"]:
        names = [n for n in names if n in a["only"]]
    for name in names:
        ts = time.time()
        if name in SPECIES:
            sp = SPECIES[name]
            P = sp["P"]
            stems, md, cards, far, rng = fit_tree(P)
            atlas = P.get("atlas", "autumn")
            ids, use, pivot = sp["ids"], sp["use"], "trunk base on the ground (0, 0, 0)"
            r_base, r_flare = trunk_radius(stems, P)
            budget = P.get("budget", (12000, 25000))[1]
        else:
            sp = SPECIAL[name]
            res = build_special(name, sp)
            stems, md, cards, far, P = res["stems"], res["md"], res["cards"], res["far"], res["P"]
            atlas, ids, use, pivot = sp["atlas"], sp["ids"], sp["use"], sp["pivot"]
            r_base, r_flare = None, None
            budget = sp["budget"]
        slots = [M.SLOT_BARK, CARD_SLOT[atlas]]
        nm = PREFIX + name
        ob = M.to_object(md, nm, slots, mats, coll)
        fob = M.to_object(far, nm + "_Far", slots, mats, coll)
        p1 = E.export_fbx(Holder(nm, ob), OUT)
        p2 = E.export_fbx(Holder(nm + "_Far", fob), OUT)
        mn, mx = measure(ob)
        fmn, fmx = measure(fob)
        entry = dict(
            model=nm, far_model=nm + "_Far", name=name, use=use, level_ids=ids,
            fbx=os.path.relpath(p1, REPO).replace("\\", "/"), far_fbx=os.path.relpath(p2, REPO).replace("\\", "/"),
            height_m=round(mx.z, 2), crown_width_m=round(max(mx.x - mn.x, mx.y - mn.y), 2),
            extent_unity_m=[round(mx.x - mn.x, 2), round(mx.z - mn.z, 2), round(mx.y - mn.y, 2)],
            bounds_unity_min=[round(mn.x, 2), round(mn.z, 2), round(mn.y, 2)],
            bounds_unity_max=[round(mx.x, 2), round(mx.z, 2), round(mx.y, 2)],
            far_extent_unity_m=[round(fmx.x - fmn.x, 2), round(fmx.z - fmn.z, 2), round(fmx.y - fmn.y, 2)],
            trunk_radius_base_m=r_base, trunk_radius_flare_m=r_flare,
            triangles=E.triangles(ob), far_triangles=E.triangles(fob), budget=budget, far_budget=600,
            cards=len(cards), material_slots=slots, pivot=pivot,
            solid="trunk only (capsule of trunk_radius_base_m)" if r_base else False,
        )
        catalogue.append(entry)
        built[name] = dict(obj=ob, far_obj=fob, height=mx.z, width=max(mx.x - mn.x, mx.y - mn.y), cx=(mn.x + mx.x) / 2)
        print(f"[B35] {name}: {entry['triangles']} tris (far {entry['far_triangles']}), h {entry['height_m']} "
              f"w {entry['crown_width_m']} cards {len(cards)} in {time.time() - ts:.1f}s", flush=True)
    cat = dict(batch=BATCH, generated_by="Art/Blender/Batch35_L1_Trees/build.py",
               axes="Unity (x, y, z) = Blender (x, z, y); metres; pivots as listed per model",
               atlases={k: os.path.relpath(v, REPO).replace("\\", "/") for k, v in ATLAS.items()},
               atlas_layout="2048 x 2048, 4 x 4 tiles of 512 px; tile i = row * 4 + col, row 0 at the top",
               new_slots=NEW_SLOTS, slots_from_kit=["Bark"], models=catalogue)
    if not a["only"]:
        with open(os.path.join(OUT, "catalogue.json"), "w", encoding="utf-8") as fh:
            json.dump(cat, fh, indent=1)
    with open(os.path.join(rdir, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(cat, fh, indent=1)
    if a["render"]:
        review = review_set(scene, mats)
        render_models(scene, built, review, rdir, mats)
        if all(n in built for n in ("RowTree_Tall_A", "RowTree_Tall_B", "RowTree_Tall_C")):
            render_canal_row(scene, built, rdir, mats, a["samples"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"))
    print(f"[B35] done in {time.time() - t0:.0f}s", flush=True)


main()