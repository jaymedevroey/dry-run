"""Batch W1 round 5: SM_Weapon_Pistol_A by the high-to-low method, amended (METHOD.md section 0 in this folder).

    powershell -File Art\\Blender\\BatchW1_Firearms\\run_r5.ps1 -Stages "build,bake,export,views,metrics"
    py -3 Art\\Blender\\BatchW1_Firearms\\annotate_r5.py                            (dimensions, sheets, comparison)

Round 5 against round 4 (review round 4, items 1 to 8 and method changes 1 to 10): finishes from drylib.finishes
(near-black nitride slide and barrel, no lighter than the polymer frame); grip loft through measured section tables,
rounded beavertail, frame shoulders, guard fillet; segment rules on every construction; flat-normal check on every
machined high poly; brighten-only wear; seams by rule; first-person views at the 55 deg viewmodel field with Aim_Eye
0.30 m behind the rear sight, the dark-room aimed view and the 75 deg / 0.40 m pair; occlusion and exposure checks on
every view.

Stages (each saves a .blend under Builds/tmp_r5 that the next one opens, and a JSON report):
    build    every part twice from its construction (pistol_parts.py): high poly (exact booleans, edge breaks or
             moulded radius, displaced grip texture) and low poly (same bodies, fewer segments)
    bake     one atlas: unwrap, bake per part pair (normal, AO, edge, position, class ID, hit), checks, wear
             composite, maps saved, baked material, LOD1 and LOD2
    export   FBX with parts, LODs and empties; metrics.json part 1
    views    the review set of round 5 (Builds/art-review/BatchW1_Firearms/round5), metrics.json complete

REFERENCE: the class is the compact striker-fired polymer 9 x 19 service pistol with an optics cut (Glock 19 Gen5 MOS
class). Figures fetched on 27-11-2026 (no file saved):
    maker's specification table, eu.glock.com/en/Products/Pistols/G19-Gen5-MOS:
        length overall 185 mm, slide length 174 mm, width overall 34 mm, slide width 25.5 mm, height incl. magazine
        128 mm, sight radius (polymer sights) 157 mm, trigger distance 70 mm, barrel length 102 mm, magazine 15
    9x19 mm Parabellum, en.wikipedia.org/wiki/9x19mm_Parabellum (C.I.P. figures):
        bullet 9.01 mm, neck 9.65 mm, base 9.93 mm, rim 9.96 mm, rim thickness 1.27 mm, case 19.15 mm, overall 29.69 mm
    Picatinny rail, en.wikipedia.org/wiki/Picatinny_rail: slot 5.23 mm wide, 3.00 mm deep, 10.01 mm pitch
        (the class's rail has one cross slot; the 21.2 mm over the flanks is MIL-STD-1913's 0.835 in, from memory)
    grip angle, americanrifleman.org "All In The Grip": 22 degrees for the class, 18 for the M1911 (neither that
        article nor gunmagwarehouse.com "Who Cares About Pistol Grip Angle?" defines the line it is measured on).
        Taken as the backstrap line from the bore perpendicular: on the M1911 the flat mainspring housing runs
        with the magazine, so its 18 degrees is both; the class's 4 extra degrees are the backstrap, not the
        magazine. Built: magazine axis 18 degrees, backstrap 22 degrees (pistol_parts.nb), the butt 0.7 mm behind
        the tang.
Not published, built from knowledge of the construction (stated as such in metrics.json): slide height 29.5 mm,
port 30.5 mm, barrel diameter 12.6 / 13.5 mm (front), magazine 22.4 x 32.6 mm, grip 28.6 to 29.8 mm wide.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))
sys.path.insert(0, HERE)

from drylib import hardsurface as HS     # noqa: E402
from drylib import materials as MAT      # noqa: E402
import pistol_parts as P                 # noqa: E402

TMP = os.path.join(REPO, "Builds", "tmp_r5")
REVIEW = os.path.join(REPO, "Builds", "art-review", "BatchW1_Firearms", "round5")
EXPORT = os.path.join(REPO, "Art", "Export", "BatchW1_Firearms", "round5")
TEX = os.path.join(EXPORT, "Textures")
NAME = "SM_Weapon_Pistol_A"
SLOT = "M_Weapon_Pistol_A"
TEX_NAME = "T_Weapon_Pistol_A"


def logger(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    f = open(path, "a", encoding="utf-8")

    def log(msg):
        line = time.strftime("%H:%M:%S ") + str(msg)
        print(line, flush=True)
        f.write(line + "\n")
        f.flush()
    return log


def class_materials():
    """One preview material per class (high-poly slots; the ID bake reads the slot names)."""
    mats = MAT.build_all()
    for c in P.CLASSES:
        m = bpy.data.materials.get(c["name"]) or bpy.data.materials.new(c["name"])
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = MAT.hex_lin(c["albedo"])
        b.inputs["Metallic"].default_value = float(c["metallic"])
        b.inputs["Roughness"].default_value = 1.0 - c["smooth"]
        mats[c["name"]] = m
    return mats


# part: (construction, parent, pivot mm, finish, motion, explode mm, alt, description)
def mm(*a):
    return Vector(a) * 0.001


PARTS = {
    "Frame": dict(build=[P.frame], finish="moulded", pivot=(0, 0, 0), parent=None,
                  desc="Polymer frame: tang and beavertail, grip with the moulded texture, flared well and front cut-out, "
                       "undercut, squared guard, dust cover with the one-slot rail; steel pins and serial plate"),
    "Slide": dict(build=[P.slide, P.rear_sight, P.front_sight, P.rear_plate], finish="machined", pivot=(0, 0, 0),
                  parent="Frame", edge=0.45,
                  motion=dict(type="translate", axis=(0, -1, 0), travel=0.041,
                              note="recoil stroke 41 mm; held open by the slide stop at 38 mm"),
                  explode=(0, 0, 75), desc="Slide: optics cut, rear and front serrations, 30.5 mm port, extractor "
                                           "recess, bull nose, polymer sights with white inserts, rear cover plate"),
    "OpticPlate": dict(build=[P.optic_plate], finish="machined", edge=0.3, pivot=(0, -38.5, 11.75), parent="Slide",
                       explode=(0, 0, 30), desc="Optics cover plate with two screws (removed for a red dot, W2)"),
    "Extractor": dict(build=[P.extractor], finish="machined", edge=0.25, pivot=(12.5, -14.0, 0.4), parent="Slide",
                      motion=dict(type="translate", axis=(1, 0, 0), travel=0.0005,
                                  note="loaded-chamber indicator: stands 0.5 mm further out with a round chambered "
                                       "(the class has no separate striker indicator)"),
                      explode=(0, -20, 28), desc="Extractor (right), doubles as the loaded-chamber indicator"),
    "Barrel": dict(build=[P.barrel], finish="machined", edge=0.35, pivot=(0, 96.0, 0), parent="Frame",
                   motion=dict(type="rotate", axis=(1, 0, 0), travel=1.49, pre=(0, -0.003, 0),
                               note="moves 3 mm back with the slide, then the breech drops 2.5 mm: 1.49 deg about "
                                    "the muzzle lock-up"),
                   explode=(0, 0, 45), desc="Barrel 102 mm: hood, chamber 9.93 x 19.15, lug with cam cut, feed ramp, "
                                            "six-groove bore, recessed crown"),
    "Barrel_Threaded": dict(build=[lambda c: P.barrel(c, threaded=True)], finish="machined", edge=0.35,
                            pivot=(0, 96.0, 0), parent="Frame", alt="threaded",
                            motion=dict(type="rotate", axis=(1, 0, 0), travel=1.49, pre=(0, -0.003, 0), note="as Barrel"),
                            explode=(0, 0, 60), desc="Option barrel: +12 mm, 1/2-28 class thread, shoulder at 102 mm"),
    "RecoilGuide": dict(build=[P.guide_rod], finish="machined", edge=0.2, pivot=(0, 21.6, -10.9), parent="Frame",
                        explode=(0, 0, 17), desc="Captive guide rod"),
    "RecoilSpring": dict(build=[P.recoil_spring], finish="machined", edge=0.15, pivot=(0, 24.6, -10.9), parent="Frame",
                         motion=dict(type="scale", axis=(0, 1, 0), travel=0.5,
                                     note="compresses from 74.9 to 37.4 mm with the slide at 38 mm (scale along Y "
                                          "about its rear end)"),
                         explode=(0, 0, 30), desc="Flat-wire recoil spring and front cup"),
    "Trigger": dict(build=[P.trigger], finish="moulded", voxel=0.12, pivot=(0, P.TRIGGER_PIN[0], P.TRIGGER_PIN[1]),
                    parent="Frame", motion=dict(type="rotate", axis=(1, 0, 0), travel=-24.0,
                                                note="pull: rotates 24 deg about the trigger pin"),
                    explode=(0, 70, -45), desc="Trigger shoe"),
    "TriggerSafety": dict(build=[P.trigger_safety], finish="moulded", voxel=0.1, pivot=P.blade_pivot(),
                          parent="Trigger", motion=dict(type="rotate", axis=(1, 0, 0), travel=-9.0,
                                                        note="the finger presses the blade 9 deg back into the shoe"),
                          explode=(0, 18, 0), desc="Trigger safety blade"),
    "SlideStop": dict(build=[P.slide_stop], finish="machined", edge=0.25, pivot=(0, 9.0, -19.2), parent="Frame",
                      motion=dict(type="rotate", axis=(1, 0, 0), travel=-6.6,
                                  note="thumb lifts the pad: the lug rises 2 mm into the slide notch"),
                      explode=(0, -110, -20), desc="Slide stop lever, both sides (the class has an ambidextrous stop)"),
    "SlideLock": dict(build=[P.slide_lock], finish="machined", edge=0.2, pivot=(0, 27.8, -21.0), parent="Frame",
                      motion=dict(type="translate", axis=(0, 0, -1), travel=0.002,
                                  note="pulled down 2 mm to take the slide off"),
                      explode=(0, -130, -45), desc="Takedown lever (slide lock), both sides"),
    "MagRelease": dict(build=[P.mag_release], finish="moulded", voxel=0.1, pivot=(-12.7, -22.0, -40.0), parent="Frame",
                       motion=dict(type="translate", axis=(1, 0, 0), travel=0.0022, note="pressed 2.2 mm inward"),
                       explode=(0, -75, -50), desc="Magazine release button (left, right-handed shooter's thumb)"),
    "Magazine": dict(build=[P.magazine], finish="moulded", voxel=0.14, pivot=None, parent="Frame",
                     motion=dict(type="translate", axis=None, travel=0.110, note="drops free along the well"),
                     explode=None, desc="15-round magazine: body with steel lips, catch notch, witness holes, floor "
                                        "plate with front lip"),
    "Follower": dict(build=[P.follower], finish="moulded", voxel=0.12, pivot=None, parent="Magazine",
                     motion=dict(type="translate", axis=None, travel=0.068, note="rises to the lips when empty"),
                     explode=None, desc="Follower (at the full-magazine position)"),
    "Rounds": dict(build=[P.rounds], finish="machined", edge=0.1, pivot=None, parent="Magazine",
                   explode=None, desc="Top round, 9 x 19 FMJ (brass case, copper jacket)"),
}


def grip_vec(t, b=0.0):
    y, z = P.G(t, b)
    return Vector((0.0, y, z))


def fill_mag_pivots():
    up = Vector((0, P.SU, P.CU_))
    well = grip_vec(P.T_FRAME_BOTTOM)
    PARTS["Magazine"]["pivot"] = tuple(well)
    PARTS["Magazine"]["motion"]["axis"] = tuple(-up)
    PARTS["Magazine"]["explode"] = tuple(-up * 75.0 + Vector((0, -10, 0)))
    PARTS["Follower"]["pivot"] = tuple(grip_vec(21.0))
    PARTS["Follower"]["motion"]["axis"] = tuple(up)
    PARTS["Follower"]["explode"] = (0, 60, -35)
    PARTS["Rounds"]["pivot"] = (P.ROUND_X, P.ROUND_Y0, P.ROUND_Z)
    PARTS["Rounds"]["explode"] = (0, 50, 22)


fill_mag_pivots()


# ------------------------------------------------------------------ stage build

def make_part(name, spec, lvl, coll, mats, log):
    objs = []
    if lvl == HS.LO:
        # one construction: the pieces of a part are unioned, so the game mesh has no hidden contact faces (a hidden
        # face inside another piece bakes an inverted normal: its cage starts inside the high poly)
        c = HS.Construction(f"{name}.{lvl}", lvl)
        for fn in spec["build"]:
            fn(c)
        objs.append(HS.realise(c, coll, mats, name=f"{name}_{lvl}_0", log=log))
    for i, fn in enumerate(spec["build"] if lvl == HS.HI else []):
        c = HS.Construction(f"{name}.{lvl}.{i}", lvl)
        fn(c)
        objs.append(HS.realise(c, coll, mats, name=f"{name}_{lvl}_{i}", log=log))
    obj = objs[0]
    if len(objs) > 1:
        HS.join_objects(obj, objs[1:])
    obj.name = f"{name}_{lvl}"
    info = {}
    if lvl == HS.HI:
        if spec["finish"] == "machined":
            info = HS.finish_machined(obj, spec.get("edge", 0.45), 3, 30.0, log)
        else:
            info = HS.finish_moulded(obj, spec.get("voxel", 0.2), iterations=4, factor=0.5)
        if name == "Frame":
            info["displace"] = HS.displace(obj, P.frame_displace)
            HS.assign_slots(obj, P.frame_slot, mats)
            c = HS.Construction("Frame.inlays", lvl)
            P.frame_inlays(c)
            inl = HS.realise(c, coll, mats, name="Frame_inlays", log=log)
            HS.finish_machined(inl, 0.1, 2, 30.0, log)
            HS.join_objects(obj, [inl])
            obj.name = f"{name}_{lvl}"
        elif spec["finish"] == "moulded":
            slot = spec["build"][0].__name__
            cls = {"trigger": P.PF, "trigger_safety": P.PF, "mag_release": P.PF, "magazine": P.PM,
                   "follower": P.FO}.get(slot, P.PF)
            HS.assign_slots(obj, lambda c_, n_: [cls] * len(c_), mats)
            if slot == "magazine":
                # the witness-hole brass discs are after-geometry and were remeshed with the body: re-mark them
                def mag_cls(cen, nr):
                    import numpy as np
                    t, b = P.grip_coords(cen)
                    out = []
                    for k in range(len(cen)):
                        hole = abs(cen[k, 0]) < 1.4 and b[k] < -P.MAG_HD + 1.35 and b[k] > -P.MAG_HD + 1.0 and \
                            min(abs(t[k] - tt) for tt in (25.4, 49.9, 74.4)) < 1.4
                        out.append(P.BR if hole else P.PM)
                    return out
                HS.assign_slots(obj, mag_cls, mats)
    else:
        info = HS.finish_low(obj)
    info["faults"] = HS.faults(obj)
    info["triangles"] = HS.tri_count(obj)
    return obj, info


def stage_build(args):
    log = logger(os.path.join(TMP, "build.log"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.scale_length = 1.0
    mats = class_materials()
    coll_hi = bpy.data.collections.new("HI")
    coll_lo = bpy.data.collections.new("LO")
    scene.collection.children.link(coll_hi)
    scene.collection.children.link(coll_lo)
    only = args[0].split(",") if args else None
    report = {}
    for name, spec in PARTS.items():
        if only and name not in only:
            continue
        for lvl, coll in ((HS.HI, coll_hi), (HS.LO, coll_lo)):
            t = time.time()
            obj, info = make_part(name, spec, lvl, coll, mats, log)
            if obj.users_collection[0] is not coll:
                for cc in obj.users_collection:
                    cc.objects.unlink(obj)
                coll.objects.link(obj)
            HS.set_pivot(obj, mm(*spec["pivot"]))
            info["seconds"] = round(time.time() - t, 1)
            report.setdefault(name, {})[lvl] = info
            log(f"{name} {lvl}: {json.dumps(info)}")
    os.makedirs(TMP, exist_ok=True)
    json.dump(report, open(os.path.join(TMP, "build.json"), "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "r5_build.blend"), compress=False)
    lo = sum(v["lo"]["triangles"] for k, v in report.items() if k != "Barrel_Threaded")
    log(f"build done: low-poly triangles (default build) {lo}")


# ------------------------------------------------------------------ stage bake

def wear_rules():
    import numpy as np

    def sm(e0, e1, x):
        t = np.clip((x - e0) / (e1 - e0), 0, 1)
        return t * t * (3 - 2 * t)

    def holster(pos, pn):
        x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
        w = np.zeros(len(pos))
        # round 5: no rub over the whole slide (round 4's 0.25 everywhere lifted the slide's median above the frame)
        w = np.where(pn == "Slide", 0.6 * sm(10.0, 95.0, y) * (np.abs(x) > 11.5), w)
        w = np.where(pn == "Frame", 0.55 * (y > 30.0) + 0.35 * (z < -50.0) * (y > -10.0), w)
        hood = (z > 8.0) & (y < 31.0)
        # round 5: the barrel's front rubs lightly and evenly (round 4's 0.7 with breakup read as a wrinkled surface)
        w = np.where((pn == "Barrel") | (pn == "Barrel_Threaded"), 0.6 * hood + 0.3 * (y > 91.0), w)
        w = np.where(pn == "Magazine", 0.4 * (z < -95.0), w)
        return w

    def edge_region(pos, pn):
        # round 5 (review item 3): a little more on the slide edges, serration ridges and rail edges
        x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
        w = np.full(len(pos), 0.6)
        serr = ((y < -40.0) | (y > 63.0)) & (np.abs(x) > 11.5)
        w = np.where(pn == "Slide", 0.6 + 0.4 * sm(40.0, 100.0, y) + 0.3 * (y < -55.0) + 0.35 * serr, w)
        w = np.where(pn == "Frame", 0.55 + 0.4 * ((y > 36.0) & (z < -26.0)), w)
        w = np.where(np.isin(pn, ["Barrel", "Barrel_Threaded", "SlideStop", "SlideLock", "Rounds"]), 1.0, w)
        # the crown: no broken edge wear on the muzzle face and its outer radius (it read as chips in round 4); its
        # brightness is the polished ring of bare steel (class Steel_Bare) in the recess
        w = np.where(np.isin(pn, ["Barrel", "Barrel_Threaded"]) & (y > 100.5), 0.0, w)
        # nor on the slide's muzzle opening and guide-rod hole (a broken ring there read as chips too)
        holes = (y > 97.0) & ((np.hypot(x, z) < 8.5) | (np.hypot(x, z + 10.9) < 4.2))
        w = np.where((pn == "Slide") & holes, 0.0, w)
        w = np.where(pn == "Magazine", 0.9, w)
        w = np.where(np.isin(pn, ["Trigger", "TriggerSafety", "MagRelease"]), 0.45, w)
        return w

    def scratch_region(pos, pn):
        y = pos[:, 1]
        w = np.zeros(len(pos))
        w = np.where(pn == "Slide", 1.0 * (np.abs(pos[:, 0]) > 11.0), w)       # flanks only (draw direction)
        w = np.where(pn == "Frame", 0.5 * (y > 30.0), w)
        w = np.where(pn == "Magazine", 0.7, w)
        return w

    return {"holster": holster, "edge_region": edge_region, "scratch_region": scratch_region}


def bleed(arr, used, n=16):
    """Fill the texels outside the islands from their neighbours (n passes): padding that mips safely."""
    import numpy as np
    a = arr.copy()
    have = used.copy()
    for _ in range(n):
        acc = np.zeros_like(a)
        cnt = np.zeros(have.shape, dtype=np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh_a = np.roll(np.roll(a, dy, 0), dx, 1)
            sh_h = np.roll(np.roll(have, dy, 0), dx, 1)
            acc[sh_h] += sh_a[sh_h]
            cnt[sh_h] += 1
        new = (~have) & (cnt > 0)
        a[new] = acc[new] / cnt[new][:, None] if a.ndim == 3 else acc[new] / cnt[new]
        have = have | new
    return a


def baked_material(path_of):
    m = bpy.data.materials.get(SLOT) or bpy.data.materials.new(SLOT)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])

    def tex(key, noncolor):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path_of(key), check_existing=False)
        if noncolor:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    bc = tex("BC", False)
    ao = tex("AO", True)
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    nt.links.new(bc.outputs["Color"], mul.inputs["A"])
    nt.links.new(ao.outputs["Color"], mul.inputs["B"])
    nt.links.new(mul.outputs["Result"], b.inputs["Base Color"])
    ms = tex("MS", True)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(ms.outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs[0], b.inputs["Metallic"])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(ms.outputs["Alpha"], inv.inputs[1])
    nt.links.new(inv.outputs[0], b.inputs["Roughness"])
    nm = tex("N", True)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(nm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    return m


def stage_bake(args):
    import numpy as np
    from drylib import bake as BK
    from drylib import wear as WR
    log = logger(os.path.join(TMP, "bake.log"))
    bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, "r5_build.blend"))
    names = list(PARTS.keys())
    lows = [bpy.data.objects[f"{n}_lo"] for n in names]
    highs = [bpy.data.objects[f"{n}_hi"] for n in names]
    t0 = time.time()
    # sights: 3x the texel density (the white U and dot are 0.95 mm features read at 0.4 m for hours)
    sight = lambda co: co.z > (P.SLIDE_TOP + 0.2) * 0.001
    # crown: the muzzle face, its radius and the recessed cone at 3x (round 5: at 1x the 0.65 mm face was three
    # texels wide and its edge read as a dotted, chipped ring at inspect distance)
    crown = lambda co: co.y > 0.1004
    crown_t = lambda co: co.y > 0.1124
    uvinfo = BK.unwrap_seams(lows, seam_deg=60.0, margin_px=4, log=log,
                             boost={"Slide_lo": (sight, 3.0), "Barrel_lo": (crown, 3.0),
                                    "Barrel_Threaded_lo": (crown_t, 3.0)})
    rep = {"texture_px": BK.PX, "texel_density": {n: BK.texel_density(o) for n, o in zip(names, lows)},
           "unwrap": uvinfo}
    log("texel density " + json.dumps(rep["texel_density"]))
    npz = os.path.join(TMP, "bake", "maps.npz")
    if "--reuse" in args and os.path.exists(npz):
        maps = dict(np.load(npz))
        brep = json.load(open(os.path.join(TMP, "bake", "bake_run.json")))
        log("reused the bake maps of the last run")
    else:
        # cage per part: above the largest gap between low and high (a fillet in a concave corner stands
        # r (1 / sin(a / 2) - 1) proud of the low's sharp corner), below half the narrowest groove (serrations 1.7 mm)
        cages = {f"{n}_lo": 0.6 for n in names}
        cages["Slide_lo"] = 0.35
        maps, brep = BK.run(list(zip(lows, highs)), os.path.join(TMP, "bake"), "r5", P.CLASS_NAMES, cage_mm=0.35,
                            ray_mm=2.5, ao_mm=4.0, edge_mm=0.6, log=log, cages=cages)
        np.savez(npz, **maps)
        json.dump(brep, open(os.path.join(TMP, "bake", "bake_run.json"), "w"))
    rep["bake"] = brep
    ids, count = BK.raster(lows)
    used = ids >= 0
    rep["atlas_used_pct"] = round(float(used.mean() * 100), 2)
    rep["normal_texels_from_wide_cage"] = BK.merge_wide(maps, ids)
    z_before = maps["normal"][..., 2] * 2 - 1
    pre = (ids >= 0) & (z_before < 0.02)
    rep["inward_before_flatten_by_part"] = {n: int((pre & (ids == k)).sum()) for k, n in enumerate(names)
                                            if (pre & (ids == k)).any()}
    flat = BK.flatten_rest(maps, ids)
    # ---- maps: normal (bled), ao, curvature
    n_map = bleed(maps["normal"][..., :3], used, 12)
    nimg = BK.image(TEX_NAME + "_N", (0.5, 0.5, 1, 1), True)
    BK.set_pixels(nimg, np.dstack([n_map, np.ones(used.shape)]))
    BK.save(nimg, os.path.join(TEX, TEX_NAME + "_N.png"))
    n_png = BK.load_png(os.path.join(TEX, TEX_NAME + "_N.png"))
    chk, inward, unusable = BK.checks(maps, ids, count, normal_png=n_png, flattened=flat)
    rep["checks"] = chk
    rep["checks"]["limits"] = {"inward_texels_max": 0, "unusable_pct_max": 3.0}
    rep["checks"]["pass"] = bool(chk["inward_texels"] == 0 and chk["unusable_pct"] <= 3.0)
    rep["checks"]["inward_by_part"] = {n: int((inward & (ids == k)).sum()) for k, n in enumerate(names)
                                       if (inward & (ids == k)).any()}
    rep["checks"]["unusable_by_part"] = {n: int((unusable & (ids == k)).sum()) for k, n in enumerate(names)
                                         if (unusable & (ids == k)).any()}
    log("by part " + json.dumps([rep["checks"]["inward_by_part"], rep["checks"]["unusable_by_part"]]))
    pmm = BK.positions_mm(maps)
    for k, n in enumerate(names):
        m_ = inward & (ids == k)
        if m_.sum() > 50:
            q = pmm[m_]
            nz = maps["normal"][m_][:, :3] * 2 - 1
            log(f"  inward {n}: n={int(m_.sum())} pos min {np.round(q.min(0), 1).tolist()} max "
                f"{np.round(q.max(0), 1).tolist()} median {np.round(np.median(q, 0), 1).tolist()} "
                f"normal median {np.round(np.median(nz, 0), 2).tolist()}")
    log("checks " + json.dumps(chk))
    for k_, m_ in (("inward", inward), ("unusable", unusable)):
        dbg = np.zeros(used.shape + (4,), dtype=np.float32)
        dbg[..., 3] = 1
        dbg[used] = (0.25, 0.25, 0.25, 1)
        dbg[m_] = (1, 0, 0, 1)
        im = BK.image("dbg_" + k_, noncolor=True)
        BK.set_pixels(im, dbg)
        BK.save(im, os.path.join(TMP, "bake", f"check_{k_}.png"))
    ao = np.clip(maps["ao"][..., 0], 0, 1)
    ao_out = bleed(np.where(used, ao, 1.0)[..., None], used, 12)[..., 0]
    curv = BK.curvature(maps, ids)
    # ---- material composite on the used texels (and a padding ring)
    pad = BK.dilate(ids, 10)
    sel = pad >= 0
    cls = BK.class_index(maps, len(P.CLASS_NAMES))
    pos = BK.positions_mm(maps)
    pnames = names
    bc_f, met_f, smo_f, stats = WR.compose(cls[sel], pad[sel], pos[sel], ao[sel],
                                           np.clip(maps["edge"][..., 0], 0, 1)[sel], used[sel], P.CLASSES, pnames,
                                           wear_rules())
    rep["materials"] = stats
    H, W = used.shape
    bc = np.zeros((H, W, 3))
    bc[:] = WR.hex_srgb("#35373A")
    bc[sel] = bc_f
    met = np.zeros((H, W))
    met[sel] = met_f
    smo = np.full((H, W), 0.34)
    smo[sel] = smo_f
    bc = bleed(bc, sel, 6)
    out = {}
    im = BK.image(TEX_NAME + "_BC", noncolor=False)
    BK.set_pixels(im, np.dstack([bc, np.ones((H, W))]))      # byte image: pixels are the sRGB values
    out["BC"] = BK.save(im, os.path.join(TEX, TEX_NAME + "_BC.png"))
    ms = np.zeros((H, W, 4))
    ms[..., 0] = met
    ms[..., 3] = smo
    im = BK.image(TEX_NAME + "_MS")
    BK.set_pixels(im, ms)
    out["MS"] = BK.save(im, os.path.join(TEX, TEX_NAME + "_MS.png"))
    im = BK.image(TEX_NAME + "_AO")
    BK.set_pixels(im, np.dstack([ao_out, ao_out, ao_out, np.ones((H, W))]))
    out["AO"] = BK.save(im, os.path.join(TEX, TEX_NAME + "_AO.png"))
    im = BK.image(TEX_NAME + "_Curvature")
    BK.set_pixels(im, np.dstack([curv, curv, curv, np.ones((H, W))]))
    out["Curvature"] = BK.save(im, os.path.join(TEX, TEX_NAME + "_Curvature.png"))
    out["N"] = os.path.join(TEX, TEX_NAME + "_N.png")
    rep["maps"] = {k_: os.path.relpath(v, REPO).replace("\\", "/") for k_, v in out.items()}
    # ---- baked material on the low poly, LODs
    mat = baked_material(lambda k_: out[k_])
    for o in lows:
        o.data.materials.clear()
        o.data.materials.append(mat)
    lodc = bpy.data.collections.new("LOD")
    bpy.context.scene.collection.children.link(lodc)
    lods = {}
    for n, o in zip(names, lows):
        ls = []
        for i, r in enumerate((0.5, 0.25)):
            l = HS.decimate_copy(o, r, f"{n}_LOD{i + 1}", lodc)
            ls.append(HS.tri_count(l))
        lods[n] = [HS.tri_count(o)] + ls
    rep["lod_triangles"] = lods
    rep["seconds"] = round(time.time() - t0, 1)
    json.dump(rep, open(os.path.join(TMP, "bake.json"), "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "r5_baked.blend"), compress=False)
    log(f"bake done in {rep['seconds']} s; checks pass: {rep['checks']['pass']}")


# ------------------------------------------------------------------ assembly, export and views

PUBLISHED = {
    # figure: (published value mm, source)
    "length_overall": (185.0, "maker's table (eu.glock.com G19 Gen5 MOS)"),
    "slide_length": (174.0, "maker's table"),
    "width_overall": (34.0, "maker's table"),
    "slide_width": (25.5, "maker's table"),
    "height_incl_magazine": (128.0, "maker's table"),
    "sight_radius_polymer": (157.0, "maker's table"),
    "trigger_distance": (70.0, "maker's table"),
    "barrel_length": (102.0, "maker's table"),
    "magazine_capacity": (15, "maker's table"),
    "grip_angle_deg": (22.0, "American Rifleman, 'All In The Grip' (line not defined; taken as the backstrap)"),
    "cartridge_overall": (29.69, "Wikipedia 9x19mm Parabellum (C.I.P.)"),
    "case_length": (19.15, "Wikipedia 9x19mm Parabellum"),
    "bullet_diameter": (9.01, "Wikipedia 9x19mm Parabellum"),
    "case_base_diameter": (9.93, "Wikipedia 9x19mm Parabellum"),
    "rim_diameter": (9.96, "Wikipedia 9x19mm Parabellum"),
    "rail_slot_width": (5.23, "Wikipedia Picatinny rail"),
    "rail_width_over_flanks": (21.2, "MIL-STD-1913 0.835 in, from memory (not in the fetched page)"),
}


def assemble(log):
    """Weapon assembly from the baked low-poly parts (r5_baked.blend), with LOD children and the named empties."""
    from drylib.weapon import Weapon
    A = Weapon("PST", NAME, "Pistol", "Handgun", {k: v[0] for k, v in PUBLISHED.items()})
    for n, spec in PARTS.items():
        o = bpy.data.objects[f"{n}_lo"]
        mot = dict(spec["motion"]) if spec.get("motion") else None
        p = A.add(n, o, parent=spec["parent"], pivot=mm(*spec["pivot"]), motion=mot, alt=spec.get("alt"),
                  desc=spec["desc"], explode=mm(*spec["explode"]) if spec.get("explode") else (0, 0, 0))
        if n == "Barrel":
            p.replaced_by = "threaded"
        p.lods = [bpy.data.objects[f"{n}_LOD{i}"] for i in (1, 2)]
        p.high = bpy.data.objects[f"{n}_hi"]
    up = Vector((0, P.SU, P.CU_))
    fwd = Vector((0, P.CU_, -P.SU))
    A.empty("Mount_Muzzle", mm(0, 102.0, 0), parent="Barrel_Threaded",
            info="Thread shoulder of the threaded barrel (y 102 mm); 1/2-28 class thread, 12.7 major, 12 mm long ahead")
    A.empty("Mount_Optic", mm(0, -38.5, 11.7), parent="Slide",
            info="Floor of the optics cut: 37 x 17.9 mm, 2.3 deep; plate screw holes at y -51 and -26 mm on the centre line")
    A.empty("Mount_UnderRail", mm(0, sum(P.RAIL_SLOT_Y) / 2, -33.6), parent="Frame", up=(0, 0, -1),
            info="Rail face at the cross slot centre: flanks 21.2 mm, slot 5.2 mm wide (y 64.0 to 69.2), rail y 36 to "
                 "98.5 mm; a light's recoil lug seats against the slot's rear face (y 64.0)")
    A.empty("Mount_Magazine", grip_vec(P.T_FRAME_BOTTOM) * 0.001, parent="Frame", fwd=tuple(fwd), up=tuple(up),
            info="Well mouth on the grip axis (18 deg); a magazine's origin sits here, its +up along the well")
    A.empty("Serial_Field", mm(0, 42.25, -33.62), parent="Frame", up=(0, 0, -1),
            info="Steel serial plate under the dust cover, 9 x 7.5 mm: the game decals a generated serial here")
    A.empty("Grip_R", grip_vec(40.0, -8.0) * 0.001, parent="Frame", fwd=tuple(fwd), up=tuple(up),
            info="Firing hand palm centre on the grip axis")
    A.empty("Grip_L", (Vector((-0.022, 0, 0)) + grip_vec(34.0, 2.0) * 0.001), parent="Frame", fwd=tuple(fwd),
            up=tuple(up), info="Support hand, left side, over the firing hand's fingers")
    A.empty("Aim_Eye", mm(0, -64.5 - EYE_DIST_M * 1000.0, P.SIGHT_TOP), parent=None,
            info="Eye on the sight line (rear blade tops = front post top, z 20 mm), 300 mm behind the rear sight "
                 "(METHOD 0.1: 55 deg viewmodel field)")
    coll = bpy.data.collections.get("ASM") or bpy.data.collections.new("ASM")
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    A.build(coll)
    for p in A.parts.values():
        for l in p.lods:
            l.parent = p.obj
            l.matrix_parent_inverse = Matrix.Identity(4)
            l.location = (0, 0, 0)
            l.hide_render = True
    return A


OPEN = {"Slide": 38.0 / 41.0, "SlideStop": 1.0, "Barrel": 1.0, "Barrel_Threaded": 1.0, "RecoilSpring": 1.0}


def ray_hit(objs, origin_mm, d):
    best = None
    for o in objs:
        inv = o.matrix_world.inverted()
        ok, loc, nr, fi = o.ray_cast(inv @ (Vector(origin_mm) * 0.001), inv.to_3x3() @ Vector(d))
        if ok:
            w = o.matrix_world @ loc
            dist = (w - Vector(origin_mm) * 0.001).length
            if best is None or dist < best[0]:
                best = (dist, w * 1000)
    return best[1] if best else None


def measure(A):
    A.pose()
    A.configure(())
    mn, mx = A.bounds()
    sl = A.parts["Slide"].obj
    vs = [sl.matrix_world @ v.co for v in sl.data.vertices]
    body = [v for v in vs if v.z < 0.0139]
    bar = A.parts["Barrel"].obj
    bv = [bar.matrix_world @ v.co for v in bar.data.vertices]
    F = A.parts["Frame"].obj
    T = [A.parts["Trigger"].obj, A.parts["TriggerSafety"].obj]
    back40 = ray_hit([F], (0, -200, -40), (0, 1, 0))
    trig = ray_hit(T, (0, 30, -40), (0, -1, 0))
    f1, f2 = ray_hit([F], (0, 60, -64), (0, -1, 0)), ray_hit([F], (0, 60, -85), (0, -1, 0))
    b1, b2 = ray_hit([F], (0, -200, -50), (0, 1, 0)), ray_hit([F], (0, -200, -85), (0, 1, 0))
    built = {
        "length_overall": (mx.y - mn.y) * 1000, "height_incl_magazine": (mx.z - mn.z) * 1000,
        "width_overall": (mx.x - mn.x) * 1000,
        "slide_length": (max(v.y for v in vs) - min(v.y for v in vs)) * 1000,
        "slide_width": (max(v.x for v in body) - min(v.x for v in body)) * 1000,
        "barrel_length": max(v.y for v in bv) * 1000,
        "sight_radius_polymer": sum(P.FRONT_SIGHT_Y) / 2 - sum(P.REAR_SIGHT_Y) / 2,
        "trigger_distance": (trig.y - back40.y) if (trig and back40) else None,
        "magazine_capacity": 15,
        "grip_angle_deg": math.degrees(math.atan2(b1.y - b2.y, b1.z - b2.z)) if (b1 and b2) else None,
        "cartridge_overall": 29.69, "case_length": 19.15, "bullet_diameter": 9.01, "case_base_diameter": 9.93,
        "rim_diameter": 9.96, "rail_slot_width": P.RAIL_SLOT_Y[1] - P.RAIL_SLOT_Y[0],
        "rail_width_over_flanks": 21.2,
    }
    how = {"length_overall": "bounds, default build at rest", "height_incl_magazine": "bounds (sight tops to floor plate)",
           "width_overall": "bounds (slide stop wings)", "slide_length": "slide mesh", "slide_width": "slide mesh below "
           "the sights", "barrel_length": "breech face (y 0) to the muzzle face", "sight_radius_polymer": "centre of "
           "the rear notch to the centre of the front post (construction)", "trigger_distance": "ray at z -40 mm: "
           "backstrap to the trigger face", "grip_angle_deg": "backstrap rays at z -50 and -85 mm (above the floor plate), "
           "from the bore perpendicular", "front_strap_angle_deg": "front strap rays at z -64 and -85 mm"}
    out = {}
    for k, (pub, src) in PUBLISHED.items():
        b = built.get(k)
        out[k] = {"published": pub, "source": src, "built": round(b, 2) if b is not None else None,
                  "deviation_pct": round((b - pub) / pub * 100, 2) if b is not None else None,
                  "measured_by": how.get(k, "construction value")}
    out["_trigger_points"] = {"back_y": round(back40.y, 2) if back40 else None,
                               "trigger_y": round(trig.y, 2) if trig else None, "z": -40.0}
    out["_bounds_mm"] = {"min": [round(v * 1000, 2) for v in mn], "max": [round(v * 1000, 2) for v in mx]}
    out["front_strap_angle_deg"] = {"built": round(math.degrees(math.atan2(f1.y - f2.y, f1.z - f2.z)), 2)
                                    if (f1 and f2) else None, "measured_by": how["front_strap_angle_deg"]}
    out["magazine_axis_deg"] = {"built": P.RAKE, "measured_by": "construction value (well and magazine axis)"}
    out["_not_published_built_from_construction"] = {
        "slide_height_mm": P.SLIDE_TOP - P.SLIDE_BOT, "ejection_port_length_mm": P.PORT_Y[1] - P.PORT_Y[0],
        "barrel_od_mm": [12.6, 13.5], "bore_mm": 9.0, "chamber_mm": [9.94, 19.15],
        "magazine_section_mm": [P.MAG_HW * 2, P.MAG_HD * 2], "grip_width_mm": [28.6, 29.8],
        "rear_notch_mm": 4.0, "front_post_width_mm": 3.3, "front_dot_mm": 1.6, "serration_pitch_mm": 3.2,
        "grip_texture": "square pyramids 1.05 mm pitch, 0.22 mm high (displacement)",
        "edge_breaks_mm": {n: s.get("edge") for n, s in PARTS.items() if s["finish"] == "machined"},
        "moulded_radius": {n: s.get("voxel", 0.2) for n, s in PARTS.items() if s["finish"] == "moulded"}}
    return out


def stage_export(args):
    log = logger(os.path.join(TMP, "export.log"))
    bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, "r5_baked.blend"))
    A = assemble(log)
    for c in ("HI",):
        for o in bpy.data.collections[c].objects:
            o.hide_render = True
    path = A.export_fbx(EXPORT)
    for p in A.parts.values():
        for l in p.lods:
            l.hide_render = True
    rep = {"fbx": os.path.relpath(path, REPO).replace("\\", "/"), "bytes": os.path.getsize(path),
           "dimensions": measure(A)}
    json.dump(rep, open(os.path.join(TMP, "export.json"), "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "r5_asm.blend"), compress=False)
    log("export done " + json.dumps(rep))


FRAMING = {
    # METHOD 0.1 (integrator ruling 28-11-2026): weapons use the held tools' separate viewmodel field
    "viewmodel_fov_vertical_deg": 55.0,
    "eye_behind_rear_sight_m": 0.30,
    "world_fov_vertical_deg": 75.0,          # PlayerFactory.cs camera.fieldOfView: stays
    "comparison": {"fov_vertical_deg": 75.0, "eye_behind_rear_sight_m": 0.40, "note": "round 4 framing, kept for "
                                                                                       "comparison only"},
}
EYE_DIST_M = FRAMING["eye_behind_rear_sight_m"]
FOV_VM = FRAMING["viewmodel_fov_vertical_deg"]
FOV_GAME = FOV_VM                          # name kept for stage_metrics
FOV_75 = FRAMING["comparison"]["fov_vertical_deg"]
EYE_75 = FRAMING["comparison"]["eye_behind_rear_sight_m"]
FOV_DETAIL = 20.0                          # round 1 review point 3: same eye, 20 degree vertical field
# hip: the pistol low right in the 55 deg view (dx, dy, dz in m from the aimed position, yaw, pitch, roll deg)
HIP = (0.060, 0.035, -0.072, 5.0, 2.0, -8.0)
HIP_75 = (0.085, 0.02, -0.080, 4.0, 3.0, -6.0)


def raking(scene, A, path, log, L, side, cove):
    """Grip panel under a grazing side light only (review r4 item 2: is the right panel's ribbed look lighting or
    the map?): camera square to the panel, one long thin light skimming the surface from ahead and above."""
    from drylib import render as R
    s = 1 if side == "right" else -1
    tgt = Vector(P.G(36.0, -3.0)) * 0.001
    tgt = Vector((s * 0.012, tgt.x, tgt.y))
    old = {k: v.hide_render for k, v in L.items()}
    for v in L.values():
        v.hide_render = True
    cam = R.camera(scene, "Cam", tgt + Vector((s * 0.35, 0, 0)), tgt, fov=14.0)
    coll = bpy.data.collections.get("Raking") or bpy.data.collections.new("Raking")
    if coll.name not in scene.collection.children:
        scene.collection.children.link(coll)
    lt = bpy.data.objects.get("Raking light") or R.light(scene, coll, "Raking light", "AREA", (0, 0, 0), power=40,
                                                        size=0.3)
    lt.data.shape = "RECTANGLE"
    lt.data.size, lt.data.size_y = 0.30, 0.02
    lt.location = tgt + Vector((s * 0.03, 0.25, 0.20))
    R.look_at(lt, tgt)
    lt.hide_render = False
    RR.place_cove(cove, tgt, Vector((s, 0, 0)), -0.4, back=0.8)
    st = R.render(scene, path, log)
    lt.hide_render = True
    for k, v in old.items():
        L[k].hide_render = v
    return {"file": os.path.basename(path), "stats": st, "light": "one 0.30 x 0.02 m strip 0.25 m ahead, 0.20 m "
                                                                  "above, grazing the panel"}


def stage_views(args):
    """The round 5 review set (METHOD 0.1 and 0.10). Every image: PNG plus JPG (render.render); every render is
    followed by its checks (exposure on the gun's pixels, occlusion of a close view's subject); the camera of every
    orthographic view goes to views.json so annotate_r5.py can draw the published dimensions at the right scale."""
    global RR
    from drylib import render as R
    from drylib import review as RV
    from drylib import rig_review as RR
    from drylib import fpview as FV
    log = logger(os.path.join(REVIEW, "build.log"))
    bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, "r5_asm.blend"))
    scene = bpy.context.scene
    only = args[0].split(",") if args and not args[0].startswith("-") else None
    A = assemble_from_blend()
    mats = MAT.build_all()          # the SET_ materials of the review set (not saved with the model)
    mats.update({m.name: m for m in bpy.data.materials})
    R.setup_cycles(scene, samples=96)
    R.world(scene, "#9C9FA4", 0.9)
    for o in bpy.data.collections["HI"].objects:
        o.hide_render = True
    cove_coll, cove, _lights = RV.studio(scene, mats)
    for l in _lights:
        l.hide_render = True
    L = RR.lights_for(scene, cove_coll)
    views = {}
    out = lambda n: os.path.join(REVIEW, f"{NAME}_{n}.png")
    parts = lambda *names: (lambda: [A.parts[n].obj for n in names])
    gun = lambda: [p.obj for p in A.parts.values()] + [p.high for p in A.parts.values()]
    FV.install_checks(os.path.join(TMP, "masks"), gun, log)

    def want(n):
        return only is None or n in only

    def cam_info():
        c = scene.camera
        return {"loc_mm": [round(v * 1000, 3) for v in c.location], "ortho_m": c.data.ortho_scale
                if c.data.type == "ORTHO" else None, "fov_deg": round(math.degrees(c.data.angle_y), 2),
                "rot": [round(v, 5) for v in c.rotation_euler], "res": [scene.render.resolution_x,
                                                                     scene.render.resolution_y]}
    A.pose()
    A.configure(())
    for side in ("right", "left"):
        if want(side):
            # the title is drawn by annotate_r5.py in the image corner (round 4: it collided with the dimensions);
            # a blank label keeps the head room above the gun for the dimension lines
            v = RR.elevation(scene, A, side, out(side), log, mats, cove, L, label=" ")
            v["camera"] = cam_info()
            views[side] = v
    mn, mx = A.bounds()
    ctr = (mn + mx) / 2
    for name, loc, up in (("top", (ctr.x, ctr.y, 1.0), None), ("rear", (ctr.x, -1.0, ctr.z), None),
                          ("front", (ctr.x, 1.0, ctr.z), None)):
        if want(name):
            ortho = 0.15 if name != "top" else 0.215
            cam = R.camera(scene, "Cam", loc, ctr, ortho=ortho)
            if name == "top":
                # round 5: the gun lies along the frame, muzzle right, whole (round 4 showed 67 mm of it)
                cam.rotation_euler = (0, 0, math.pi / 2)
            d = Vector(loc) - ctr
            d.z = 0
            dd = d.normalized() if d.length > 1e-6 else Vector((1, 0, 0))
            RR.place_cove(cove, ctr, dd, mn.z - 0.5, back=1.2)
            RR.place_lights(L, ctr, dd if name != "top" else Vector((1, 0, 0)))
            if name == "top":
                # the overhead strip sits in the mirror direction of every flat seen from above: off for this view
                # (round 4: the slide top read silver, review item 7)
                L["W Top"].hide_render = True
            st = R.render(scene, out(name), log)
            L["W Top"].hide_render = False
            views[name] = {"file": os.path.basename(out(name)), "stats": st, "camera": cam_info()}
    if want("34"):
        views["34"] = RR.three_quarter(scene, A, out("34"), log, cove, L, yaw=35.0, elev=18.0)
    if want("34_back"):
        views["34_back"] = RR.three_quarter(scene, A, out("34_back"), log, cove, L, yaw=212.0, elev=22.0)
    # first person from Aim_Eye: the 55 deg viewmodel framing, the dark room, and the round 4 pair for comparison
    eye = Vector((0.0, -0.6, 0.0))
    aim = next(e for e in A.empties if e["name"] == "Aim_Eye")["loc"]
    aim75 = aim + Vector((0.0, -(EYE_75 - EYE_DIST_M), 0.0))
    hide = [cove] + list(L.values())
    fpx = {"eye_behind_rear_sight_m": EYE_DIST_M, "viewmodel": True}
    fpx75 = {"eye_behind_rear_sight_m": EYE_75, "viewmodel": False, "note": "round 4 framing, comparison only"}
    if want("fp_hip"):
        views["fp_hip"] = FV.first_person(scene, A, out("fp_hip"), log, eye, aim, FOV_VM, hide=hide, hip=HIP,
                                          materials=mats, extra=fpx)
    if want("fp_aim"):
        views["fp_aim"] = FV.first_person(scene, A, out("fp_aim"), log, eye, aim, FOV_VM, hide=hide,
                                          materials=mats, extra=fpx)
    if want("fp_aim_detail"):
        views["fp_aim_detail"] = FV.first_person(scene, A, out("fp_aim_detail"), log, eye, aim, FOV_DETAIL, hide=hide,
                                                 materials=mats, extra=fpx)
    if want("fp_aim_night"):
        views["fp_aim_night"] = FV.first_person(scene, A, out("fp_aim_night"), log, eye, aim, FOV_VM, hide=hide,
                                                materials=mats, extra=dict(fpx, night="room lights off, one 4000 K "
                                                                                      "light at the chest"),
                                                night=True)
    if want("fp_aim_night_detail"):
        views["fp_aim_night_detail"] = FV.first_person(scene, A, out("fp_aim_night_detail"), log, eye, aim,
                                                       FOV_DETAIL, hide=hide, materials=mats, night=True,
                                                       extra=dict(fpx, night="as fp_aim_night, 20 deg field"))
    if want("fp_hip_75"):
        views["fp_hip_75"] = FV.first_person(scene, A, out("fp_hip_75"), log, eye, aim75, FOV_75, hide=hide,
                                             hip=HIP_75, materials=mats, extra=fpx75)
    if want("fp_aim_75"):
        views["fp_aim_75"] = FV.first_person(scene, A, out("fp_aim_75"), log, eye, aim75, FOV_75, hide=hide,
                                             materials=mats, extra=fpx75)
    # action open
    A.pose(OPEN)
    if want("action_open"):
        views["action_open"] = RR.detail(scene, A, out("action_open"), log, cove, L, target=(0.004, 0.0, -0.002),
                                         view=(1.0, -0.12, 0.42), width=0.16, fov=24.0)
    if want("action_open_front"):
        FV.Checks.subject = parts("Barrel")
        views["action_open_front"] = RR.detail(scene, A, out("action_open_front"), log, cove, L,
                                               target=(0.0, 0.07, -0.004), view=(0.32, 1.0, 0.22), width=0.075,
                                               fov=24.0)
    if want("action_open_port"):
        FV.Checks.subject = parts("Rounds")
        views["action_open_port"] = RR.detail(scene, A, out("action_open_port"), log, cove, L,
                                              target=(0.006, -0.018, 0.0), view=(0.85, -0.25, 0.6), width=0.07,
                                              fov=24.0)
    A.pose()
    if want("magazine_out"):
        A.pose({"Magazine": 1.0, "MagRelease": 1.0})
        views["magazine_out"] = RR.three_quarter(scene, A, out("magazine_out"), log, cove, L, yaw=35.0, elev=14.0)
        A.pose()
    if want("magazine_top"):
        # round 5: the magazine drawn clear of the grip (out of the well, then 70 mm to the shooter's right, as a hand
        # holds it), seen from above the lips: the mouth, follower and top round unobstructed (review r4 item 7)
        A.pose({"Magazine": 1.0})
        mag = A.parts["Magazine"].obj
        mag.location = mag.location + Vector((0.070, 0.0, -0.015))
        bpy.context.view_layer.update()
        vs = [mag.matrix_world @ v.co for v in mag.data.vertices]
        top = Vector((sum(v.x for v in vs) / len(vs), sum(v.y for v in vs) / len(vs), max(v.z for v in vs)))
        # strict occlusion: the top round in the mouth is what this view is for (90 % of it front-most)
        FV.Checks.subject, FV.Checks.close = parts("Rounds"), True
        views["magazine_top"] = RR.detail(scene, A, out("magazine_top"), log, cove, L,
                                          target=tuple(top + Vector((0, 0.004, -0.006))), view=(0.6, -0.55, 0.75),
                                          width=0.085, fov=24.0)
        A.pose()
    if want("muzzle"):
        FV.Checks.subject = parts("Barrel")
        views["muzzle"] = RR.detail(scene, A, out("muzzle"), log, cove, L, target=(0.0, 0.1, -0.004),
                                    view=(0.28, 1.0, 0.16), width=0.06, fov=24.0)
    if want("threaded"):
        A.configure(("threaded",))
        FV.Checks.subject = parts("Barrel_Threaded")
        views["threaded"] = RR.detail(scene, A, out("threaded"), log, cove, L, target=(0.0, 0.104, -0.004),
                                      view=(0.6, 1.0, 0.3), width=0.07, fov=24.0)
        A.configure(())
    if want("trigger"):
        FV.Checks.subject = parts("TriggerSafety")
        views["trigger"] = RR.detail(scene, A, out("trigger"), log, cove, L, target=(0.0, 0.004, -0.040),
                                     view=(1.0, 0.0, 0.05), width=0.06, fov=24.0)
    for side in ("right", "left"):
        if want(f"grip_{side}_raking"):
            views[f"grip_{side}_raking"] = raking(scene, A, out(f"grip_{side}_raking"), log, L, side, cove)
    if want("exploded"):
        names = {n: n for n in PARTS}
        views["exploded"] = RR.exploded(scene, A, out("exploded"), log, mats, cove, L, names)
    if want("silhouette"):
        views["silhouette"] = RR.silhouette(scene, A, out("silhouette"), log, cove, L, mats)
    objs = [p.obj for p in A.parts.values()]
    if want("wireframe"):
        old = FV.override_material(objs, FV.wire_material())
        views["wireframe"] = RR.elevation(scene, A, "right", out("wireframe"), log, mats, cove, L,
                                          label="low poly (LOD0)")
        views["wireframe_34"] = RR.three_quarter(scene, A, out("wireframe_34"), log, cove, L, yaw=35.0, elev=18.0)
        FV.restore_material(objs, old)
    if want("clay_high"):
        # high poly in clay and the textured low poly from one camera (annotate_r5.py puts them side by side)
        highs = [p.high for p in A.parts.values() if p.alt is None]
        for o in objs:
            o.visible_camera = o.visible_shadow = False      # kept for the framing (bounds), not seen
        for h in highs:
            h.hide_render = False
        old = FV.override_material(highs, FV.clay_material())
        views["clay_high"] = RR.three_quarter(scene, A, out("clay_high"), log, cove, L, yaw=35.0, elev=18.0)
        # the flats of the high poly from the side, grazing light: the diamond shading of round 4 must be gone
        views["clay_high_right"] = RR.elevation(scene, A, "right", out("clay_high_right"), log, mats, cove, L,
                                                label=" ")
        FV.restore_material(highs, old)
        for h in highs:
            h.hide_render = True
        for o in objs:
            o.visible_camera = o.visible_shadow = True
        A.configure(())
        views["textured_low"] = RR.three_quarter(scene, A, out("textured_low"), log, cove, L, yaw=35.0, elev=18.0)
    prev = {}
    vp = os.path.join(REVIEW, "views.json")
    if os.path.exists(vp):
        prev = json.load(open(vp))
    prev.update(views)
    json.dump(prev, open(vp, "w"), indent=1, default=str)
    log("views done: " + ", ".join(views))



def assemble_from_blend():
    """Rebuild the Weapon bookkeeping over the objects saved in r5_asm.blend (already parented)."""
    from drylib.weapon import Weapon, WPart
    A = Weapon("PST", NAME, "Pistol", "Handgun", {})
    A.root = bpy.data.objects["PST.root"]
    for n, spec in PARTS.items():
        o = bpy.data.objects[f"{n}_lo"]
        mot = dict(spec["motion"]) if spec.get("motion") else None
        p = A.add(n, o, parent=spec["parent"], pivot=mm(*spec["pivot"]), motion=mot, alt=spec.get("alt"),
                  desc=spec["desc"], explode=mm(*spec["explode"]) if spec.get("explode") else (0, 0, 0))
        if n == "Barrel":
            p.replaced_by = "threaded"
        p.rest = o.location.copy()
        p.lods = [bpy.data.objects[f"{n}_LOD{i}"] for i in (1, 2)]
        p.high = bpy.data.objects[f"{n}_hi"]
        p.tris = HS.tri_count(o)
    for o in bpy.data.objects:
        if o.name.startswith("PST.") and o.type == "EMPTY" and o.name != "PST.root":
            A.empties.append(dict(name=o.name[4:], loc=o.matrix_world.translation.copy(), parent=None,
                                  fwd=Vector((0, 1, 0)), up=Vector((0, 0, 1)), info="", obj=o))
    return A


def stage_metrics(args):
    """metrics.json of round 5 from the stage reports and the assembled model."""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, "r5_asm.blend"))
    A = assemble_from_blend()
    J = lambda n: json.load(open(os.path.join(TMP, n)))
    build, bake, exp = J("build.json"), J("bake.json"), J("export.json")
    views = json.load(open(os.path.join(REVIEW, "views.json"))) if os.path.exists(os.path.join(REVIEW, "views.json")) else {}
    dims = exp["dimensions"]
    tris = {f"LOD{l}": A.triangles(lod=l) for l in (0, 1, 2)}
    tris_thr = {f"LOD{l}": A.triangles(alts=("threaded",), lod=l) for l in (0, 1, 2)}
    parts = {}
    for n, p in A.parts.items():
        spec = PARTS[n]
        parts[n] = {"description": spec["desc"], "parent": spec["parent"], "option": spec.get("alt"),
                    "pivot_mm": [round(v, 2) for v in spec["pivot"]], "motion": spec.get("motion"),
                    "triangles_lod": bake["lod_triangles"][n],
                    "high_poly": {k: v for k, v in build[n]["hi"].items() if k != "faults"},
                    "low_poly_faults": HS.faults(p.obj), "high_poly_faults": build[n]["hi"]["faults"],
                    "texel_density": bake["texel_density"][n]}
    mounts = {}
    for e in A.empties:
        o = e["obj"]
        w = o.matrix_world
        mounts[e["name"]] = {"parent": o.parent.name if o.parent else None,
                             "position_mm": [round(v * 1000, 2) for v in w.translation],
                             "forward": [round(v, 4) for v in (w.to_3x3() @ Vector((0, 1, 0)))],
                             "up": [round(v, 4) for v in (w.to_3x3() @ Vector((0, 0, 1)))]}
    info = {"Mount_Muzzle": "threaded barrel shoulder at y 102; 1/2-28 class thread 12.7 major, 12 mm long; the "
                            "standard barrel has no muzzle mount (GDD 15.5)",
            "Mount_Optic": "optics cut floor 37.0 x 17.9 mm, 2.3 deep, screw holes on the centre line at y -51 and "
                           "-26 mm (plate removed for a red dot, W2)",
            "Mount_UnderRail": "rail face, flanks 21.2 mm, one cross slot 5.2 x 3.0 mm at y 64.0 to 69.2 mm, rail "
                               "from y 36 to 98.5",
            "Mount_Magazine": "well mouth on the 18 deg grip axis", "Serial_Field": "serial plate 9 x 7.5 mm",
            "Grip_R": "firing palm", "Grip_L": "support palm (left)",
            "Aim_Eye": "sight line z 20 mm, 300 mm behind the rear sight (55 deg viewmodel field)"}
    for k, v in info.items():
        if k in mounts:
            mounts[k]["seat"] = info[k]
    checks = {k: v.get("stats", {}).get("checks") if isinstance(v, dict) else None for k, v in views.items()}
    flat = {n: {k: build[n]["hi"].get(k) for k in ("flat_normal_before_deg", "flat_normal_check", "planar_regions")}
            for n in build if "flat_normal_check" in build[n]["hi"]}
    m = {"batch": "BatchW1_Firearms", "round": 5, "model": NAME, "units": "mm unless named",
         "class": "compact striker-fired polymer-framed 9 x 19 service pistol with an optics cut (Glock 19 Gen5 "
                  "MOS class); generic markings only",
         "method": "Art/Blender/BatchW1_Firearms/METHOD.md", "fbx": exp["fbx"],
         "dimensions": dims, "bounds_mm": dims.get("_bounds_mm"),
         "triangles": {"budget_lod0": 8000, "default_build": tris, "threaded_barrel_build": tris_thr,
                       "lod_rule": "ART_BIBLE 7: LOD1 50 %, LOD2 25 %"},
         "textures": {"size_px": bake["texture_px"], "maps": bake["maps"], "material_slot": SLOT,
                      "texel_density_px_per_m": bake["texel_density"]["Slide"]["px_per_m"],
                      "atlas_used_pct": bake["atlas_used_pct"],
                      "normal_texels_from_wide_cage": bake.get("normal_texels_from_wide_cage")},
         "bake": bake["bake"], "bake_checks": bake["checks"], "materials": bake["materials"],
         "classes": P.CLASSES, "parts": parts, "mounts": mounts,
         "first_person": dict(FRAMING, detail_fov_vertical_deg=FOV_DETAIL, hip_offset=HIP, hip_offset_75=HIP_75,
                               why="METHOD 0.1 / review r4 question 4, adopted by the integrator 28-11-2026: weapons "
                                   "use the held tools' separate 55 deg viewmodel field, handgun eye 0.30 m behind "
                                   "the rear sight; the world camera stays 75"),
         "method_rules": {
             "finishes": "drylib.finishes (every class from a named finish, checked at build time)",
             "segment_rule": {"min_segments": "24 for circles of 8 mm or more, 16 below",
                              "sagitta_mm": {"low": HS.SAGITTA_MM, "high": HS.SAGITTA_HI_MM},
                              "result": "build passed (a violation raises SegmentRuleError)"},
             "flat_normal_check": {"limit_deg": HS.FLAT_NORMAL_TOL_DEG, "per_part": flat},
             "wear_rule": bake["materials"].get("_wear_rule"),
             "unwrap": bake.get("unwrap"),
             "grip_sections": {"high": len(P.GRIP_T_HI), "low": len(P.GRIP_T_LO), "width_table": P.GRIP_HW,
                               "palm_swell": P.SWELL_B, "front_strap": P.SWELL_F,
                               "flare_back_front": [P.FLARE_B, P.FLARE_F],
                               "lower_corner_radius_side_back": [P.ROUND_SIDE, P.ROUND_BACK]},
             "view_checks": checks},
         "open_state": OPEN, "views": views}
    json.dump(m, open(os.path.join(REVIEW, "metrics.json"), "w"), indent=1, default=str)
    print("metrics written")


def stage_preview(args):
    """Working views of the build (not review output): clay renders of the high and the low poly at rest."""
    from drylib import render as R
    from drylib import fpview as FV
    bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, "r5_build.blend"))
    scene = bpy.context.scene
    R.setup_cycles(scene, samples=24, res=(1600, 900))
    R.world(scene, "#8A8C90", 0.6)
    coll = bpy.data.collections.new("PV")
    scene.collection.children.link(coll)
    k = R.light(scene, coll, "K", "AREA", (0.4, -0.3, 0.6), target=(0, 0, 0), power=60, size=0.6)
    f = R.light(scene, coll, "F", "AREA", (-0.5, 0.2, 0.3), target=(0, 0, 0), power=25, size=0.8)
    clay = FV.clay_material()
    which = args[0] if args else "HI,LO"
    views = args[1].split(",") if len(args) > 1 else ["right", "left", "34", "top", "rear", "front", "open"]
    for cname in which.split(","):
        objs = [o for o in bpy.data.collections[cname].objects if o.type == "MESH" and "Threaded" not in o.name]
        for c2 in ("HI", "LO"):
            for o in bpy.data.collections[c2].objects:
                o.hide_render = c2 != cname or "Threaded" in o.name
        FV.override_material(objs, clay)
        for v in views:
            st = {}
            if v == "open":
                for o in objs:
                    if o.name.startswith("Slide") or o.name.startswith("OpticPlate") or o.name.startswith("Extractor"):
                        st[o.name] = o.location.copy()
                        o.location.y -= 0.038
            ctr = Vector((0, 0.01, -0.045))
            if v in ("right", "open"):
                R.camera(scene, "Cam", (0.6, 0.01, -0.045), ctr, ortho=0.15)
            elif v == "left":
                R.camera(scene, "Cam", (-0.6, 0.01, -0.045), ctr, ortho=0.15)
            elif v == "top":
                cam = R.camera(scene, "Cam", (0, 0.01, 0.6), (0, 0.01, -0.045), ortho=0.1)
                cam.rotation_euler = (0, 0, 0)
            elif v == "rear":
                R.camera(scene, "Cam", (0, -0.6, -0.04), (0, 0, -0.04), ortho=0.15)
            elif v == "front":
                R.camera(scene, "Cam", (0, 0.6, -0.04), (0, 0, -0.04), ortho=0.15)
            else:
                R.camera(scene, "Cam", (0.33, 0.30, 0.16), ctr, fov=24)
            R.render(scene, os.path.join(TMP, "preview", f"{cname}_{v}.png"))
            for n_, loc in st.items():
                bpy.data.objects[n_].location = loc


STAGES = {"build": stage_build, "preview": stage_preview, "bake": stage_bake, "export": stage_export,
          "views": stage_views, "metrics": stage_metrics}


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    stage = argv[0] if argv else "build"
    STAGES[stage](argv[1:])
