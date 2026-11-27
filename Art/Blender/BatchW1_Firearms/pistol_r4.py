"""Batch W1 round 4: SM_Weapon_Pistol_A by the high-to-low method (METHOD.md in this folder).

    powershell -File Art\\Blender\\BatchW1_Firearms\\run_r4.ps1 -Stage build      (then bake, export, views)
    py -3 Art\\Blender\\BatchW1_Firearms\\annotate_r4.py                            (dimensions, sheets, comparison)

Stages (each saves a .blend under Builds/tmp_r4 that the next one opens, and a JSON report):
    build    every part twice from its construction (pistol_parts.py): high poly (exact booleans, edge breaks or
             moulded radius, displaced grip texture) and low poly (same bodies, fewer segments)
    bake     one atlas: unwrap, bake per part pair (normal, AO, edge, position, class ID, hit), checks, wear
             composite, maps saved, baked material, LOD1 and LOD2
    export   FBX with parts, LODs and empties; metrics.json part 1
    views    the review set of round 4 (Builds/art-review/BatchW1_Firearms/round4), metrics.json complete

REFERENCE: the class is the compact striker-fired polymer 9 x 19 service pistol with an optics cut (Glock 19 Gen5 MOS
class). Figures fetched on 27-11-2026 (no file saved):
    maker's specification table, eu.glock.com/en/Products/Pistols/G19-Gen5-MOS:
        length overall 185 mm, slide length 174 mm, width overall 34 mm, slide width 25.5 mm, height incl. magazine
        128 mm, sight radius (polymer sights) 157 mm, trigger distance 70 mm, barrel length 102 mm, magazine 15
    9x19 mm Parabellum, en.wikipedia.org/wiki/9x19mm_Parabellum (C.I.P. figures):
        bullet 9.01 mm, neck 9.65 mm, base 9.93 mm, rim 9.96 mm, rim thickness 1.27 mm, case 19.15 mm, overall 29.69 mm
    Picatinny rail, en.wikipedia.org/wiki/Picatinny_rail: slot 5.23 mm wide, 3.00 mm deep, 10.01 mm pitch
        (the class's rail has one cross slot; the 21.2 mm over the flanks is MIL-STD-1913's 0.835 in, from memory)
    grip angle, americanrifleman.org "All In The Grip": 22 degrees for the class (the article does not define the
        line it is measured on). Built 18 degrees on the magazine axis: with the maker's 185 mm overall length (tang
        rearmost), 70 mm trigger distance and 128 mm height a 22 degree backstrap puts the butt 9 mm behind the tang.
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

TMP = os.path.join(REPO, "Builds", "tmp_r4")
REVIEW = os.path.join(REPO, "Builds", "art-review", "BatchW1_Firearms", "round4")
EXPORT = os.path.join(REPO, "Art", "Export", "BatchW1_Firearms", "round4")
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
    "TriggerSafety": dict(build=[P.trigger_safety], finish="moulded", voxel=0.1, pivot=(0, 7.0, -33.4),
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
    for i, fn in enumerate(spec["build"]):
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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "r4_build.blend"), compress=False)
    lo = sum(v["lo"]["triangles"] for k, v in report.items() if k != "Barrel_Threaded")
    log(f"build done: low-poly triangles (default build) {lo}")


def stage_preview(args):
    """Working views of the build (not review output): clay renders of the high and the low poly at rest."""
    from drylib import render as R
    from drylib import fpview as FV
    bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, "r4_build.blend"))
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


STAGES = {"build": stage_build, "preview": stage_preview}


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    stage = argv[0] if argv else "build"
    STAGES[stage](argv[1:])
