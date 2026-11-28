"""METHOD 0.8: the two techniques the long guns need, proven on 10 cm samples before a builder depends on them.

    powershell -File Art\\Blender\\BatchW1_Firearms\\run_r5.ps1 -Script samples_r5.py -Stages "walnut,sheet"

walnut   a 100 x 42 x 30 mm walnut block like a fore-end's end: grain along the block's axis (drylib.finishes
         walnut_albedo in the BC map), oiled smoothness with the grain, a 20 lines-per-inch diamond checkering panel by
         displacement of the dense high poly (pyramids 1.27 mm pitch, 0.4 mm deep, a border groove), baked to a low
         poly with the weapon bake (drylib.bake) and the weapon wear (drylib.wear)
sheet    a 100 x 60 mm stamped steel panel like a receiver side: thickness 1.0 mm from its cross-section profile, one
         pressed rib (3.2 mm high, 9 mm wide, running out at both ends as a pressing does: a loft through 25 sections),
         two dome-head rivets with their tails, parkerised (drylib.finishes), baked and worn the same way

Every stage writes Builds/art-review/BatchW1_Firearms/round5/sample_<name>_{34,close,clay}.png (+ JPG) and
Builds/tmp_r5/sample_<name>.json (triangles, bake checks, atlas). Nothing here is committed as an asset.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))
sys.path.insert(0, HERE)

from drylib import hardsurface as HS     # noqa: E402
from drylib import finishes as FIN       # noqa: E402
from drylib import materials as MAT      # noqa: E402
from drylib.rig import arc, rrect        # noqa: E402

TMP = os.path.join(REPO, "Builds", "tmp_r5", "samples")
REVIEW = os.path.join(REPO, "Builds", "art-review", "BatchW1_Firearms", "round5")
PXS = 1024                                # one 1024 sheet per sample: 10 cm at about 6,000 px/m


def logger(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    f = open(path, "a", encoding="utf-8")

    def log(msg):
        line = time.strftime("%H:%M:%S ") + str(msg)
        print(line, flush=True)
        f.write(line + "\n")
        f.flush()
    return log


def class_materials(classes):
    mats = MAT.build_all()
    for c in classes:
        m = bpy.data.materials.get(c["name"]) or bpy.data.materials.new(c["name"])
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = MAT.hex_lin(c["albedo"])
        b.inputs["Metallic"].default_value = float(c["metallic"])
        b.inputs["Roughness"].default_value = 1.0 - c["smooth"]
        mats[c["name"]] = m
    return mats


class Sample:
    """The minimum of a weapon assembly the review views need (bounds, objects)."""

    def __init__(self, objs):
        self.objs = objs
        self.parts = {}

    def objects(self, include_alt=False, alts=()):
        return self.objs

    def bounds(self, alts=(), skip=()):
        vs = [o.matrix_world @ Vector(c) for o in self.objs for c in o.bound_box]
        return (Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
                Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))))


# ================================================================================================ walnut block

WAL, WAL_C = "Walnut_Oiled", "Walnut_Checkered"
WAL_CLASSES = FIN.classes([dict(name=WAL, finish="walnut_oiled", desc="oiled walnut, grain along Y"),
                           dict(name=WAL_C, finish="walnut_oiled", smooth=0.38, desc="checkered panel (cut, oil in "
                                                                                     "the grooves: rougher)")])
BLOCK = (42.0, 100.0, 30.0)               # x, y (grain axis), z
CHK_Y = (-30.0, 30.0)                     # checkering panel on the top face
CHK_X = 15.0                              # half width of the panel
CHK_PITCH, CHK_DEPTH = 1.27, 0.40         # 20 lines per inch, real checkering depth


def walnut_block(c):
    w, l, h = BLOCK
    c.S.prism(rrect(-w / 2, -h / 2, w / 2, h / 2, 5.0, c.arcn(5.0)), -l / 2, l / 2, WAL, plane="xz")


def checkering(p, nrm):
    """Heights (mm) on the top face inside the panel: pyramids between two line sets at +-30 deg to the grain, a
    0.5 mm border groove round the panel; zero elsewhere."""
    import numpy as np
    x, y = p[:, 0], p[:, 1]
    top = nrm[:, 2] > 0.9
    inside = (np.abs(x) < CHK_X) & (y > CHK_Y[0]) & (y < CHK_Y[1]) & top
    a = math.radians(30.0)
    u = x * math.cos(a) + y * math.sin(a)
    v = -x * math.cos(a) + y * math.sin(a)
    fu = np.abs(np.mod(u / CHK_PITCH, 1.0) - 0.5) * 2
    fv = np.abs(np.mod(v / CHK_PITCH, 1.0) - 0.5) * 2
    pyr = np.minimum(fu, fv)                       # 1 at a pyramid top, 0 in the cut lines
    h = -CHK_DEPTH * (1 - pyr) * inside
    # border groove: 0.6 mm wide, 0.5 deep, just outside the panel
    dx = np.abs(np.abs(x) - (CHK_X + 0.8))
    dy = np.minimum(np.abs(y - (CHK_Y[0] - 0.8)), np.abs(y - (CHK_Y[1] + 0.8)))
    inb = (np.abs(x) < CHK_X + 1.2) & (y > CHK_Y[0] - 1.2) & (y < CHK_Y[1] + 1.2) & top
    border = ((dx < 0.3) & (y > CHK_Y[0] - 1.1) & (y < CHK_Y[1] + 1.1)) | ((dy < 0.3) & (np.abs(x) < CHK_X + 1.1))
    h = h - 0.5 * (border & inb & ~inside)
    return h


def walnut_slots(cen, nrm):
    import numpy as np
    inside = (np.abs(cen[:, 0]) < CHK_X + 1.2) & (cen[:, 1] > CHK_Y[0] - 1.2) & (cen[:, 1] < CHK_Y[1] + 1.2) & \
        (nrm[:, 2] > 0.5)
    return [WAL_C if k else WAL for k in inside]


# ================================================================================================ stamped sheet

PARK, RIV = "Steel_Parkerised", "Steel_Rivet"
SHEET_CLASSES = FIN.classes([dict(name=PARK, finish="parkerised", desc="stamped 1.0 mm steel, phosphated"),
                             dict(name=RIV, finish="parkerised", smooth=0.26, desc="rivet heads, phosphated")])
SHEET = (60.0, 100.0)                     # x (across the rib), y (along it)
T = 1.0                                   # sheet thickness
RIB_W, RIB_H = 9.0, 3.2                   # pressed rib: width at the base, height
RIB_RUN = 14.0                            # length over which the rib runs out at each end
RIVETS = ((-19.0, -32.0), (-19.0, 32.0))  # (x, y) of the two rivets, on the flat beside the rib


def sheet_profile(c, rib_h):
    """Closed cross-section (x, z) of the sheet at one station: the top surface (flat, then the pressed rib: a raised
    cosine RIB_W + 4 mm wide at its foot, height rib_h) and the same line offset by the thickness along its normal
    (a pressing keeps the sheet's thickness). Same point count at every station (the loft needs it)."""
    w = SHEET[0] / 2
    R = RIB_W / 2 + 2.0
    n = c.n(40, 16)
    top = [(-w, 0.0)] + [(-R + 2 * R * i / n, rib_h * (0.5 + 0.5 * math.cos(math.pi * (-R + 2 * R * i / n) / R)))
                         for i in range(n + 1)] + [(w, 0.0)]
    bot = []
    for i in range(len(top)):
        a, b = top[max(i - 1, 0)], top[min(i + 1, len(top) - 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tx, tz)
        bot.append((top[i][0] + tz / L * T, top[i][1] - tx / L * T))
    return top + bot[::-1]


def stamped_sheet(c):
    L = SHEET[1]
    m = c.n(24, 12)                                  # stations in each run-out, where the rib rises
    run = [-L / 2 + RIB_RUN * i / m for i in range(m + 1)]
    mid = [-L / 2 + RIB_RUN + (L - 2 * RIB_RUN) * i / 4 for i in range(1, 4)]
    ys = run + mid + [-y for y in reversed(run)]
    rings = []
    for y in ys:
        e = min(y + L / 2, L / 2 - y)
        k = 0.5 - 0.5 * math.cos(math.pi * min(e / RIB_RUN, 1.0))      # rib runs out at both ends
        prof = sheet_profile(c, RIB_H * k)
        rings.append([(x, y, z) for x, z in prof])
    # rings must have equal counts: the flat station uses the same number of points
    HS.loft(c.S, rings, PARK)
    for (x, y) in RIVETS:
        na = 2 * c.arcn(2.6)
        dome = [(2.6 * math.cos(math.radians(90.0 * i / na)), 1.1 * math.sin(math.radians(90.0 * i / na)))
                for i in range(na + 1)]
        prof = [(0.0, -0.05), (2.6, -0.05)] + dome[:-1] + [(0.0, 1.1)]
        c.S.lathe(prof, (x, y, 0.0), (0, 0, 1), RIV, segs=c.seg(5.2))
        c.S.lathe([(0.0, -T - 0.9), (1.9, -T - 0.9), (2.0, -T - 0.6), (2.0, -T + 0.05), (0.0, -T + 0.05)],
                  (x, y, 0.0), (0, 0, 1), RIV, segs=c.seg(4.0))


# ================================================================================================ bake and views

def build_pair(name, fn, finish, classes, mats, log, edge=0.3, moulded=None, displace=None, slots=None):
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    out = {}
    for lvl in (HS.HI, HS.LO):
        c = HS.Construction(f"{name}.{lvl}", lvl)
        fn(c)
        o = HS.realise(c, coll, mats, name=f"{name}_{lvl}", log=log)
        if lvl == HS.HI:
            if moulded:
                info = HS.finish_moulded(o, moulded, iterations=2, factor=0.3)
                if displace:
                    info["displace"] = HS.displace(o, displace)
                if slots:
                    HS.assign_slots(o, slots, mats)
            else:
                info = HS.finish_machined(o, edge, 3, 30.0, log)
        else:
            info = HS.finish_low(o)
        info["triangles"] = HS.tri_count(o)
        out[lvl] = (o, info)
        log(f"{name} {lvl}: {json.dumps({k: v for k, v in info.items() if k != 'faults'})}")
    return out


def bake_sample(name, lo, hi, classes, rules, log, albedo_fn=None):
    import numpy as np
    from drylib import bake as BK
    from drylib import wear as WR
    names = [c["name"] for c in classes]
    uv = BK.unwrap_seams([lo], seam_deg=60.0, margin_px=4, px=PXS, log=log)
    maps, brep = BK.run([(lo, hi)], os.path.join(TMP, name), name, names, cage_mm=0.6, ray_mm=2.5, ao_mm=4.0,
                        edge_mm=0.6, px=PXS, log=log)
    ids, count = BK.raster([lo], PXS)
    used = ids >= 0
    BK.merge_wide(maps, ids)
    flat = BK.flatten_rest(maps, ids)
    import pistol_r5 as PR
    n_map = PR.bleed(maps["normal"][..., :3], used, 12)
    tex = os.path.join(TMP, name)
    nimg = BK.image(f"T_{name}_N", (0.5, 0.5, 1, 1), True, px=PXS)
    BK.set_pixels(nimg, np.dstack([n_map, np.ones(used.shape)]))
    BK.save(nimg, os.path.join(tex, f"T_{name}_N.png"))
    chk, inward, unusable = BK.checks(maps, ids, count, normal_png=BK.load_png(os.path.join(tex, f"T_{name}_N.png")),
                                      flattened=flat)
    ao = np.clip(maps["ao"][..., 0], 0, 1)
    pad = BK.dilate(ids, 10)
    sel = pad >= 0
    cls = BK.class_index(maps, len(names))
    pos = BK.positions_mm(maps)
    bc_f, met_f, smo_f, stats = WR.compose(cls[sel], pad[sel], pos[sel], ao[sel],
                                           np.clip(maps["edge"][..., 0], 0, 1)[sel], used[sel], classes, [name], rules)
    if albedo_fn is not None:
        # wood: the grain carries the colour; the wear layers' relative change (grime, edge scuffs) is kept on top
        base = np.stack([WR.hex_srgb(c["albedo"]) for c in classes])[cls[sel]]
        ratio = np.clip(WR.srgb_to_lin(bc_f) / np.maximum(WR.srgb_to_lin(base), 1e-4), 0.3, 2.0)
        grain = albedo_fn(pos[sel])
        bc_f = WR.lin_to_srgb(WR.srgb_to_lin(grain) * ratio)
        # oiled: smoother along the late-wood bands' pores less (open pores hold less oil): a small grain-linked wander
        smo_f = np.clip(smo_f + 0.06 * (WR.luma(grain) - 0.3), 0.05, 0.92)
    H = W = PXS
    bc = np.zeros((H, W, 3))
    bc[sel] = bc_f
    bc = PR.bleed(bc, sel, 6)
    met = np.zeros((H, W))
    met[sel] = met_f
    smo = np.full((H, W), 0.4)
    smo[sel] = smo_f
    out = {}
    im = BK.image(f"T_{name}_BC", noncolor=False, px=PXS)
    BK.set_pixels(im, np.dstack([bc, np.ones((H, W))]))
    out["BC"] = BK.save(im, os.path.join(tex, f"T_{name}_BC.png"))
    ms = np.zeros((H, W, 4))
    ms[..., 0], ms[..., 3] = met, smo
    im = BK.image(f"T_{name}_MS", px=PXS)
    BK.set_pixels(im, ms)
    out["MS"] = BK.save(im, os.path.join(tex, f"T_{name}_MS.png"))
    aoo = PR.bleed(np.where(used, ao, 1.0)[..., None], used, 12)[..., 0]
    im = BK.image(f"T_{name}_AO", px=PXS)
    BK.set_pixels(im, np.dstack([aoo, aoo, aoo, np.ones((H, W))]))
    out["AO"] = BK.save(im, os.path.join(tex, f"T_{name}_AO.png"))
    out["N"] = os.path.join(tex, f"T_{name}_N.png")
    PR.SLOT = f"M_{name}"
    m = PR.baked_material(lambda k: out[k])
    lo.data.materials.clear()
    lo.data.materials.append(m)
    return {"unwrap": uv, "atlas_used_pct": round(float(used.mean() * 100), 2), "checks": chk,
            "texel_density": BK.texel_density(lo, PXS), "materials": stats, "bake": brep}


def views(name, lo, hi, log):
    from drylib import render as R
    from drylib import review as RV
    from drylib import rig_review as RR
    from drylib import fpview as FV
    scene = bpy.context.scene
    mats = MAT.build_all()
    R.setup_cycles(scene, samples=96)
    R.world(scene, "#9C9FA4", 0.9)
    cove_coll, cove, lights = RV.studio(scene, mats)
    for l in lights:
        l.hide_render = True
    L = RR.lights_for(scene, cove_coll)
    hi.hide_render = True
    # stood on edge, the worked face to the camera side as a receiver flank or a fore-end side is in the hand (laid
    # flat, every studio light falls straight on it and a dark finish renders near white)
    for o in (lo, hi):
        o.rotation_euler = (0.0, math.pi / 2, 0.0)
    bpy.context.view_layer.update()
    A = Sample([lo])
    FV.install_checks(os.path.join(TMP, "masks"), lambda: [lo, hi], log)
    out = lambda v: os.path.join(REVIEW, f"sample_{name}_{v}.png")
    res = {"34": RR.three_quarter(scene, A, out("34"), log, cove, L, yaw=35.0, elev=15.0)}
    mn, mx = A.bounds()
    tgt = Vector((mx.x - 0.002, (mn.y + mx.y) / 2 + 0.01, (mn.z + mx.z) / 2))
    res["close"] = RR.detail(scene, A, out("close"), log, cove, L, target=tuple(tgt), view=(1.0, -0.55, 0.3),
                             width=0.045, fov=24.0)
    hi.hide_render = False
    lo.hide_render = True
    old = FV.override_material([hi], FV.clay_material())
    A.objs = [hi]
    res["clay"] = RR.three_quarter(scene, A, out("clay"), log, cove, L, yaw=35.0, elev=15.0)
    FV.restore_material([hi], old)
    return res


def stage(kind):
    log = logger(os.path.join(TMP, f"{kind}.log"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if kind == "walnut":
        classes = WAL_CLASSES
        mats = class_materials(classes)
        pair = build_pair("Sample_Walnut", walnut_block, "walnut_oiled", classes, mats, log, moulded=0.09,
                          displace=checkering, slots=walnut_slots)
        albedo = lambda p: FIN.walnut_albedo(p, axis=(0, 1, 0))
    else:
        classes = SHEET_CLASSES
        mats = class_materials(classes)
        pair = build_pair("Sample_Sheet", stamped_sheet, "parkerised", classes, mats, log, edge=0.25)
        albedo = None
    (hi, hinfo), (lo, linfo) = pair[HS.HI], pair[HS.LO]
    import numpy as np

    def zero(pos, pn):
        return np.zeros(len(pos))

    def edge_region(pos, pn):
        return np.full(len(pos), 0.9)
    rules = {"holster": zero, "edge_region": edge_region, "scratch_region": zero}
    rep = {"high": {k: v for k, v in hinfo.items() if k != "faults"}, "low_triangles": linfo["triangles"]}
    rep.update(bake_sample(kind, lo, hi, classes, rules, log, albedo))
    rep["views"] = views(kind, lo, hi, log)
    json.dump(rep, open(os.path.join(REPO, "Builds", "tmp_r5", f"sample_{kind}.json"), "w"), indent=1, default=str)
    log(f"{kind} done: low {linfo['triangles']} triangles, checks {rep['checks']}, atlas {rep['atlas_used_pct']} %")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    stage(argv[0] if argv else "walnut")
