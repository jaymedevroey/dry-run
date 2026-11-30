"""Batch 42, L1 back of house fit-out: the ground floor's back hall, stairwell and strong room, the basement stairs,
cellar and utility (docs/LEVEL_L1.md 4 to 7, 9, 14, 15.4, 20; docs/level/L1_block.json).

    blender.exe --background --factory-startup --python Art/Blender/Batch42_L1_BackOfHouse/build.py -- --round 1
    options: --no-render (models, FBX, LODs, placement.json, metrics, clearance check), --views <name,...>,
             --out <folder>
    detached: powershell -File Art\\Blender\\Batch42_L1_BackOfHouse\\run.ps1 -Arguments "--round 1"

Every model is a drylib.rig (root empty at the pivot, one mesh per part, a `Wear` vertex colour), exported as a nested
FBX with LOD1 and LOD2 where it is 0.3 m or larger. Reused models of batches 04 and 05 are only placed
(placement.json names their batch and FBX). The review set is a plain box shell built from the JSON rooms, doors,
the basement pane and the stairs; the shell artist's surfaces come later.
"""

import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import common42 as C                     # noqa: E402
from common42 import BATCH, REPO, RG     # noqa: E402
from drylib import geo                   # noqa: E402
from drylib import render as R           # noqa: E402
import models_fit                        # noqa: E402
import models_furn                       # noqa: E402

EXPORT = os.path.join(REPO, "Art", "Export", BATCH)
EXPOSURE = {"day": 1.5, "night": 3.5}
EYE = 1.65
BUDGET = {"prop": 3000, "hero": 8000}
TRAILER = None


def B(x, y, z):
    return (x, z, y)


def level_matrix(pos, yaw):
    return Matrix.Translation(Vector(B(*pos))) @ Matrix.Rotation(math.radians(-yaw), 4, "Z")


def r4(v):
    return [round(float(x), 4) for x in v]


# ---------------------------------------------------------------- reused models (batches 04, 05)

def reused():
    """(model, batch, level position, yaw, room, solid, id, note)"""
    rows = [
        ("SM_Safe_A", "Batch05_SafeLoot", (11.8, 0.0, 8.95), 0.0, "Strong Room", True, "Safe",
         "JSON safe pos and size; the JSON's yaw 180 ('door facing south') is model yaw 0: SM_Safe_A's door is on its "
         "local -z (its back at local +z 0.315 meets the JSON box's north face, z 9.265)"),
        ("SM_Loot_Tray_Rings_A", "Batch05_SafeLoot", (11.63, 0.843, 8.92), 270.0, "Strong Room", False,
         "Jewellery trays (3)", "middle shelf of the safe; Batch05 tray_positions turned with the safe"),
        ("SM_Loot_Tray_Chains_A", "Batch05_SafeLoot", (11.8, 0.843, 8.92), 270.0, "Strong Room", False,
         "Jewellery trays (3)", "as above"),
        ("SM_Loot_Tray_Earrings_A", "Batch05_SafeLoot", (11.97, 0.843, 8.92), 270.0, "Strong Room", False,
         "Jewellery trays (3)", "as above"),
        ("SM_Loot_GoldCase_A", "Batch05_SafeLoot", (12.5, 0.9, 8.0), 90.0, "Strong Room", False, "Gold bar case",
         "JSON position, on the shelving's 0.9 m board; front to the room"),
        ("SM_Loot_WatchBox_A", "Batch05_SafeLoot", (12.5, 0.9, 6.75), 90.0, "Strong Room", False, "Watch boxes (2)",
         "the JSON gives one point (12.5, 0.9, 7.0) for both boxes: 0.25 m either side of it"),
        ("SM_Loot_WatchBox_A", "Batch05_SafeLoot", (12.5, 0.9, 7.25), 90.0, "Strong Room", False, "Watch boxes (2)",
         "as above"),
        ("SM_Sec_AlarmPanel_A", "Batch04_SecurityFittings", (5.9, -1.35, 2.9), 270.0, "Utility", False,
         "security.alarm.panel", "back on the east wall's face (x 5.9; the JSON's 5.85 is the box centre)"),
        ("SM_Sec_FuseBox_A", "Batch04_SecurityFittings", (5.9, -1.25, 2.2), 270.0, "Utility", False,
         "security.fuse_box", "back on the east wall's face (x 5.9; the JSON's 5.85 is the box centre)"),
        ("SM_Fit_Batten_A", "Batch04_SecurityFittings", (5.0, 3.0, 7.7), 0.0, "Back Hall", False, None, "switched"),
        ("SM_Fit_Batten_A", "Batch04_SecurityFittings", (7.0, 3.0, 7.7), 0.0, "Back Hall", False, None, "switched"),
        ("SM_Fit_Batten_A", "Batch04_SecurityFittings", (11.8, 3.0, 7.7), 0.0, "Strong Room", False, None,
         "switched"),
        ("SM_Fit_Batten_A", "Batch04_SecurityFittings", (4.2, -0.2, 1.8), 0.0, "Utility", False, None, "switched"),
        ("SM_Fit_ExitSign_A", "Batch04_SecurityFittings", (7.15, 2.325, 6.1), 0.0, "Back Hall", False, None,
         "over the staff door, hall side: the way out is through the showroom to the side door"),
    ]
    return rows


REUSED_LIGHTS = {
    "SM_Fit_Batten_A": dict(offset=(0.0, 0.0, -0.09), kind="area", colour="#F4F7FF", intensity=5.0, range=7.0,
                            night=False, switched=True, blender_w=9.0, note="T8 batten, 4500 K; off at night"),
    "SM_Fit_ExitSign_A": dict(offset=(0.0, 0.12, 0.0), kind="point", colour="#3DDC84", intensity=0.3, range=2.0,
                              night=True, switched=False, blender_w=0.05, note="the legend's green glow, always lit"),
}
BLENDER_W = {"SM_L1_Back_Bulkhead_A": 6.0, "SM_L1_Back_EmergencyLight_A": 2.5, "SM_L1_Back_BareBulb_A": 20.0,
             "SM_L1_Back_Boiler_A": 0.004}


def import_fbx(path, mats):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=False)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type != "MESH":
            continue
        me = o.data
        for i, mt in enumerate(me.materials):
            if mt is None:
                continue
            base = mt.name.split(".")[0]
            if base in mats:
                me.materials[i] = mats[base]
        if me.color_attributes:
            me.color_attributes[0].name = "Wear"
    roots = [o for o in new if o.parent is None]
    return roots, new


# ---------------------------------------------------------------- review shell (plain boxes from the JSON)

def shell_rooms():
    out = []
    for name in ("Back Hall", "Strong Room", "Cellar", "Utility"):
        r, f = C.room(name)
        out.append((name, r["rect"], f["y"], f["y"] + f["clear"]))
    out.append(("Stairwell", C.room("Stairwell")[0]["rect"], -2.6, 3.2))
    out.append(("Showroom stub", [3.6, 3.0, 8.4, 6.0], 0.0, 3.0))
    return out


def openings():
    ops = []
    for fl in C.JEW["floors"]:
        for d in fl["doors"]:
            ops.append(dict(a=d["a"], b=d["b"], y0=d["y"], y1=d["y"] + d["height"]))
    w = C.FLOORS["basement"]["windows"][0]["pane"]
    ops.append(dict(a=w["a"], b=w["b"], y0=-2.6 + 1.5, y1=-2.6 + 2.3, pane=True))
    return ops


def build_shell(coll, mats):
    m = geo.Model("SET_Shell", kind="architecture")
    ops = openings()

    def wall(ax, c, a0, a1, y0, y1, slot, t0, t1):
        # a wall along `ax` ('x' or 'z') on line c from a0 to a1, cut by every opening on that line
        cuts = []
        for o in ops:
            (pa, pb) = (o["a"], o["b"])
            if ax == "x" and abs(pa[1] - c) < 0.15 and abs(pb[1] - c) < 0.15:
                lo, hi = sorted([pa[0], pb[0]])
            elif ax == "z" and abs(pa[0] - c) < 0.15 and abs(pb[0] - c) < 0.15:
                lo, hi = sorted([pa[1], pb[1]])
            else:
                continue
            if hi <= a0 or lo >= a1 or o["y1"] <= y0 or o["y0"] >= y1:
                continue
            cuts.append((lo, hi, o["y0"], o["y1"]))
        cuts.sort()
        pos = a0
        segs = []
        for lo, hi, oy0, oy1 in cuts:
            if lo > pos:
                segs.append((pos, lo, y0, y1))
            if oy0 > y0:
                segs.append((lo, hi, y0, oy0))
            if oy1 < y1:
                segs.append((lo, hi, oy1, y1))
            pos = max(pos, hi)
        if pos < a1:
            segs.append((pos, a1, y0, y1))
        for s0, s1, u0, u1 in segs:
            if s1 - s0 < 1e-3 or u1 - u0 < 1e-3:
                continue
            if ax == "x":
                m.box(B(s0, u0, c + t0), B(s1, u1, c + t1), slot)
            else:
                m.box(B(c + t0, u0, s0), B(c + t1, u1, s1), slot)

    # every room builds only its own half of each wall (inner face to the centre line) and basement slabs stop 10 mm
    # under the ground floor's, so no two boxes share a visible face
    for name, (x0, z0, x1, z1), fy, cy in shell_rooms():
        wslot = "SET_Concrete" if fy < -1 else "SET_PlasterBack"
        fslot = "SET_Concrete" if fy < -1 or name == "Strong Room" else "SET_Vinyl"
        if name == "Stairwell":
            wslot = "SET_PlasterBack"
            wy0, wy1 = -2.8, 3.4
        elif fy < -1:
            wy0, wy1 = fy - 0.2, cy + 0.19
        else:
            wy0, wy1 = fy - 0.01, cy + 0.2
        wall("x", z0, x0 - 0.1, x1 + 0.1, wy0, wy1, wslot, 0.0, 0.1)
        wall("x", z1, x0 - 0.1, x1 + 0.1, wy0, wy1, wslot, -0.1, 0.0)
        wall("z", x0, z0 - 0.1, z1 + 0.1, wy0, wy1, wslot, 0.0, 0.1)
        wall("z", x1, z0 - 0.1, z1 + 0.1, wy0, wy1, wslot, -0.1, 0.0)
        if name == "Stairwell":
            m.box(B(x0, -2.8, z0), B(x1, -2.6, z1), "SET_Concrete")
            m.box(B(x0, 3.2, z0), B(x1, 3.4, z1), "SET_Ceiling")
            m.box(B(8.4, -0.2, 6.0), B(10.8, 0.0, 7.3), "SET_Vinyl")
            continue
        if fy < -1:
            m.box(B(x0, fy - 0.2, z0), B(x1, fy, z1), fslot)
            m.box(B(x0, cy, z0), B(x1, cy + 0.19, z1), "SET_Ceiling")
        else:
            if name != "Showroom stub":
                m.box(B(x0, fy - 0.01, z0), B(x1, fy, z1), fslot)
            m.box(B(x0, cy, z0), B(x1, cy + 0.2, z1), "SET_Ceiling")
    # the stairs: dog-legs as stepped boxes, half landings, the spine wall
    for fl in C.JEW["floors"]:
        if fl["id"] not in ("ground", "basement"):
            continue
        for s in fl["stairs"]:
            if "rect" in s:
                x0, z0, x1, z1 = s["rect"]
                m.box(B(x0, s["y"] - 0.2, z0), B(x1, s["y"], z1), "SET_Vinyl")
                continue
            (xa, ya, za), (xb, yb, zb) = s["from"], s["to"]
            n = max(1, int(round(abs(yb - ya) / 0.18)))
            for i in range(n):
                zs0 = za + (zb - za) * i / n
                zs1 = za + (zb - za) * (i + 1) / n
                t = ya + (yb - ya) * (i + 1) / n
                lo, hi = sorted([zs0, zs1])
                m.box(B(xa - s["width"] / 2, t - 0.25, lo), B(xa + s["width"] / 2, t, hi), "SET_Vinyl")
    m.box(B(9.5, -2.6, 7.3), B(9.7, 3.2, 9.2), "SET_PlasterBack")
    # the basement pane: glass on a ledge
    w = C.FLOORS["basement"]["windows"][0]["pane"]
    m.box(B(w["a"][0], -1.1, 0.19), B(w["b"][0], -0.3, 0.21), "Glass_Window")
    m.box(B(w["a"][0], -1.16, 0.1), B(w["b"][0], -1.1, 0.26), "SET_Concrete")
    from drylib import export as X
    X.finish(m, coll, mats)
    return m.obj


# ---------------------------------------------------------------- set assembly

def place_rig_instances(rig, coll):
    rig.root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    parts = [p for p in rig.parts if not p.hidden]
    made = []
    for k, it in enumerate(rig.instances):
        M = level_matrix(it["pos"], it["yaw"])
        for p in parts:
            o = bpy.data.objects.new(f"{rig.name}#{k}_{p.short}", p.obj.data)
            coll.objects.link(o)
            o.matrix_world = M @ p.obj.matrix_world
            for i, s in enumerate(o.material_slots):
                s.link = "OBJECT"
                s.material = p.obj.data.materials[i]
            made.append((o, rig, p, k))
    return made


def set_emitters(made, imported, mats, phase):
    for o, rig, p, k in made:
        em = p.emitter
        if not em:
            continue
        on = em.get("always_lit") or phase == "day" or em.get("night")
        key = (em.get("lit") or em["slot"]) + "__on"
        for s in o.material_slots:
            base = s.material.name.split("__")[0] if s.material else None
            if base == em["slot"] or base == em.get("lit"):
                s.material = mats[key] if (on and key in mats) else mats[em["slot"]]
    for o, model in imported:
        nm = o.name
        for i, s in enumerate(o.material_slots):
            if s.material is None:
                continue
            base = s.material.name.split("__")[0].split(".")[0]
            if base in ("Emit_Diffuser", "Emit_Cool") and model == "SM_Fit_Batten_A":
                s.link = "OBJECT"
                s.material = mats["Emit_Cool__on"] if phase == "day" else mats["Emit_Diffuser"]
            elif base.startswith("Emit_") and base + "__on" in mats and model != "SM_Fit_Batten_A":
                s.link = "OBJECT"
                s.material = mats[base + "__on"]


def add_lights(scene, coll, rigs, phase):
    rows = []
    objs = []
    for rig in rigs:
        for k, it in enumerate(rig.instances):
            M = level_matrix(it["pos"], it["yaw"])
            for li in rig.lights:
                w = M @ Vector(li["offset"])
                lvl = (w.x, w.z, w.y)
                rows.append(dict(name=f"{rig.name}#{k}", model=rig.name, room=it["room"], position=r4(lvl),
                                 kind=li["kind"], colour=li["colour"], unity_intensity=li["intensity"],
                                 range=li["range"], spot_angle=li["spot_angle"], night=li["night"],
                                 switched=li["switched"], note=li["note"]))
                if phase == "night" and not li["night"]:
                    continue
                bw = BLENDER_W.get(rig.name, 0.5)
                if li["kind"] == "spot":
                    tgt = M @ (Vector(li["offset"]) + Vector((0, 1.0, -1.0)))
                    o = R.light(scene, coll, rows[-1]["name"], "SPOT", w, tgt, power=bw * 3, colour=li["colour"],
                                angle=li["spot_angle"] or 100, blend=0.8, radius=0.05)
                else:
                    o = R.light(scene, coll, rows[-1]["name"], "POINT", w, None, power=bw, colour=li["colour"],
                                radius=0.04)
                objs.append(o)
    for (model, batch, pos, yaw, room, solid, id_, note) in reused():
        li = REUSED_LIGHTS.get(model)
        if not li:
            continue
        M = level_matrix(pos, yaw)
        w = M @ Vector(li["offset"])
        rows.append(dict(name=f"{model}@{room}{pos}", model=model, batch=batch, room=room,
                         position=r4((w.x, w.z, w.y)), kind=li["kind"], colour=li["colour"],
                         unity_intensity=li["intensity"], range=li["range"], spot_angle=None, night=li["night"],
                         switched=li["switched"], note=li["note"]))
        if phase == "night" and not li["night"]:
            continue
        if li["kind"] == "area":
            o = R.light(scene, coll, rows[-1]["name"], "AREA", w, None, power=li["blender_w"], colour=li["colour"])
            o.data.shape = "RECTANGLE"
            o.data.size = 0.07
            o.data.size_y = 1.2
        else:
            o = R.light(scene, coll, rows[-1]["name"], "POINT", w, None, power=li["blender_w"], colour=li["colour"],
                        radius=0.05)
        objs.append(o)
    # what comes in through the basement pane: overcast day, or the street lamp at night
    if phase == "day":
        o = R.light(scene, coll, "Pane daylight", "AREA", B(3.7, -0.7, 0.3), B(3.7, -1.8, 2.0), power=4.0,
                    colour="#C9D6E6", size=1.2)
    else:
        o = R.light(scene, coll, "Pane street lamp", "AREA", B(3.7, -0.6, 0.3), B(3.7, -2.0, 2.0), power=0.6,
                    colour="#FFC58A", size=1.0)
    objs.append(o)
    return rows, objs


# ---------------------------------------------------------------- clearance check

def tri_world(objs):
    """Triangle AABBs (level coordinates) of the given mesh objects: arrays x0, x1, y0, y1, z0, z1."""
    chunks = []
    deps = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        me = o.evaluated_get(deps).to_mesh()
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        if n == 0:
            o.evaluated_get(deps).to_mesh_clear()
            continue
        co = np.empty(len(me.vertices) * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        mw = np.array(o.matrix_world)
        co = co @ mw[:3, :3].T + mw[:3, 3]
        tri = np.empty(n * 3, dtype=np.int64)
        me.loop_triangles.foreach_get("vertices", tri)
        p = co[tri.reshape(-1, 3)]
        lx, lz, ly = p[:, :, 0], p[:, :, 1], p[:, :, 2]
        chunks.append(np.stack([lx.min(1), lx.max(1), ly.min(1), ly.max(1), lz.min(1), lz.max(1)], 1))
        o.evaluated_get(deps).to_mesh_clear()
    return np.concatenate(chunks) if chunks else np.zeros((0, 6))


CLEAR = [
    # name, room rect for the wall allowance, floor, rect (x0, z0, x1, z1), axis the route runs along, required width
    ("Back Hall: staff door to stair door", "Back Hall", 0.0, (6.55, 6.1, 8.3, 7.35), "x", 1.2),
    ("Back Hall: across the hall (guard leg, west-end blind spot)", "Back Hall", 0.0, (3.7, 7.3, 8.3, 8.5), "x", 1.2),
    ("Stairwell: ground landing and both door swings", "Stairwell", 0.0, (8.5, 6.1, 10.7, 7.3), "x", 1.2),
    ("Basement Stairs: landing to the cellar door", "Basement Stairs", -2.6, (8.5, 6.1, 10.7, 7.3), "x", 1.2),
    ("Cellar: utility door north", "Cellar", -2.6, (4.35, 3.7, 5.55, 7.35), "z", 1.2),
    ("Cellar: across to the basement stair door (and its leaf's swing)", "Cellar", -2.6, (4.35, 6.0, 8.3, 7.35), "x",
     1.2),
    ("Cellar: approach to the racking hiding spot", "Cellar", -2.6, (4.3, 7.35, 5.7, 8.6), "z", 1.2),
    ("Utility: drop zone under the pane", "Utility", -2.6, (3.1, 0.1, 4.3, 1.35), "z", 1.2),
    ("Utility: pane to door and to the panels", "Utility", -2.6, (4.3, 0.1, 5.5, 3.5), "z", 1.2),
    ("Strong Room: inside the door", "Strong Room", 0.0, (10.9, 6.6, 11.9, 7.4), "z", None),
]
VOLUMES = [
    # name, rect, y0, y1, excluded models
    ("Cellar Racking hiding spot (west bay foot, crouch)", (3.75, 8.62, 5.475, 9.28), -2.58, -1.47, ()),
    ("SM_Safe_A open leaf at 105 degrees (Batch05 door_swing)", (11.245, 7.944, 11.578, 8.631), 0.12, 1.54,
     ("SM_Safe_A",)),
]
WALL_ALLOW = 0.12


def clearance(entries):
    """entries: list of (label, model, objs). Returns per-rect results."""
    data = []
    for label, model, objs in entries:
        a = tri_world(objs)
        if len(a):
            data.append((label, model, a))
    res = []
    for name, room, fy, (x0, z0, x1, z1), axis, need in CLEAR:
        (X0, Z0, X1, Z1), _ = C.clear_rect(room)
        lo, hi = fy + 0.02, fy + 2.0
        viol = []
        blocks = []
        for label, model, a in data:
            m = (a[:, 1] > x0 + 1e-4) & (a[:, 0] < x1 - 1e-4) & (a[:, 5] > z0 + 1e-4) & (a[:, 4] < z1 - 1e-4) & \
                (a[:, 3] > lo) & (a[:, 2] < hi)
            if not m.any():
                continue
            b = a[m]
            hug = np.minimum.reduce([b[:, 1] - X0, X1 - b[:, 0], b[:, 5] - Z0, Z1 - b[:, 4]]) <= WALL_ALLOW
            if (~hug).any():
                bb = b[~hug]
                viol.append(dict(instance=label, triangles=int((~hug).sum()),
                                 box=r4([bb[:, 0].min(), bb[:, 4].min(), bb[:, 1].max(), bb[:, 5].max()])))
            blocks.append(b)
        width = None
        if need is not None:
            B_ = np.concatenate(blocks) if blocks else np.zeros((0, 6))
            if axis == "x":
                samples = np.arange(x0 + 0.15, x1 - 0.15 + 1e-6, 0.05)
                ia, ib, ja, jb, w0, w1 = 0, 1, 4, 5, z0, z1
            else:
                samples = np.arange(z0 + 0.15, z1 - 0.15 + 1e-6, 0.05)
                ia, ib, ja, jb, w0, w1 = 4, 5, 0, 1, x0, x1
            width = 99.0
            for s in samples:
                mm = (B_[:, ia] <= s) & (B_[:, ib] >= s)
                iv = sorted((max(w0, float(t[ja])), min(w1, float(t[jb]))) for t in B_[mm])
                pos, best = w0, 0.0
                for u0, u1 in iv:
                    if u0 > pos:
                        best = max(best, u0 - pos)
                    pos = max(pos, u1)
                best = max(best, w1 - pos)
                width = min(width, best)
            width = round(width, 3)
        res.append(dict(name=name, rect=[x0, z0, x1, z1], floor=fy, band_m=[0.02, 2.0], required_width=need,
                        clear_width=width, ok=(not viol) and (need is None or width >= need - 1e-3),
                        violations=viol))
    for name, (x0, z0, x1, z1), y0, y1, excl in VOLUMES:
        viol = []
        for label, model, a in data:
            if model in excl:
                continue
            m = (a[:, 1] > x0 + 1e-4) & (a[:, 0] < x1 - 1e-4) & (a[:, 5] > z0 + 1e-4) & (a[:, 4] < z1 - 1e-4) & \
                (a[:, 3] > y0) & (a[:, 2] < y1)
            if m.any():
                b = a[m]
                viol.append(dict(instance=label, triangles=int(m.sum()),
                                 box=r4([b[:, 0].min(), b[:, 2].min(), b[:, 4].min(), b[:, 1].max(), b[:, 3].max(),
                                         b[:, 5].max()])))
        res.append(dict(name=name, volume=[x0, y0, z0, x1, y1, z1], ok=not viol, violations=viol))
    return res


# ---------------------------------------------------------------- views

VIEWS = [
    # name, eye (level x, z) and floor, target (level), note
    ("hall_from_staff_door", (7.15, 6.25), 0.0, (4.4, 1.0, 9.0), "back hall from the staff door"),
    ("hall_from_stair_door", (8.2, 6.75), 0.0, (3.8, 1.0, 8.5), "back hall from the stair door"),
    ("hall_far_corner", (3.95, 9.0), 0.0, (8.0, 0.9, 6.4), "back hall from its north-west corner"),
    ("stair_ground", (8.6, 6.4), 0.0, (10.4, 1.5, 9.5), "ground stairwell from the stair door"),
    ("stair_from_strong_door", (10.6, 6.75), 0.0, (8.5, 0.6, 7.6), "ground stairwell from the strong room door"),
    ("strong_from_door", (11.0, 6.75), 0.0, (12.0, 0.9, 8.9), "strong room from its door, the safe in view"),
    ("strong_shelf", (11.35, 7.3), 0.0, (12.5, 0.9, 7.5), "the shelving with the gold bar case and the watch boxes"),
    ("strong_far_corner", (12.1, 8.4), 0.0, (11.0, 0.8, 6.4), "strong room from beside the safe"),
    ("bstairs_from_cellar_door", (8.6, 6.75), -2.6, (10.3, -1.4, 9.3), "basement stairs from the cellar door"),
    ("bstairs_far_corner", (10.3, 6.3), -2.6, (8.6, -1.6, 8.4), "basement stairs from the foot of the flight"),
    ("cellar_from_pane", (3.7, 0.75), -2.6, (5.2, -1.5, 7.5), "from the basement pane drop point, north through the "
                                                               "utility door"),
    ("cellar_from_utility_door", (4.95, 3.85), -2.6, (6.4, -1.7, 9.0), "cellar from the utility door"),
    ("cellar_to_stairs", (4.6, 5.0), -2.6, (8.3, -1.6, 6.8), "cellar toward the basement stair door"),
    ("cellar_from_stair_door", (8.2, 6.75), -2.6, (4.3, -1.8, 5.2), "cellar from the basement stair door"),
    ("cellar_far_corner", (3.9, 3.9), -2.6, (7.6, -1.6, 8.9), "cellar from its south-west corner"),
    ("cellar_racking", (5.0, 7.4), -2.6, (5.0, -2.1, 9.3), "the racking's crouch bay"),
    ("utility_from_pane", (3.7, 0.75), -2.6, (3.6, -1.6, 3.5), "utility from the drop point"),
    ("utility_panels", (4.25, 1.5), -2.6, (5.9, -1.4, 2.6), "the fuse box and alarm panel on the east wall"),
    ("utility_from_door", (4.95, 3.35), -2.6, (3.2, -1.7, 0.4), "utility from its door"),
]


def render_views(scene, out, log, mats, made, imported, rigs, names=None):
    results = {}
    for phase in ("day", "night"):
        set_emitters(made, imported, mats, phase)
        lc = bpy.data.collections.new("Lights_" + phase)
        scene.collection.children.link(lc)
        rows, objs = add_lights(scene, lc, rigs, phase)
        scene.view_settings.exposure = EXPOSURE[phase]
        for name, (ex, ez), fy, tgt, note in VIEWS:
            nm = f"{name}_{phase}"
            if names and name not in names and nm not in names:
                continue
            cam = R.camera(scene, "Cam", B(ex, fy + EYE, ez), B(*tgt), fov=75.0)
            cam.data.clip_start = 0.05
            torch = None
            if phase == "night":
                # the player's torch (Batch03 / Batch05 round 3: one 4 W torch at the right hand)
                torch = R.light(scene, lc, "Player Torch", "SPOT", Vector(B(ex, fy + EYE, ez)) + Vector((0.06, 0.0, -0.12)),
                                B(*tgt), power=4.0, colour="#FFF4E0", angle=40, blend=0.9, radius=0.01)
            st = R.render(scene, os.path.join(out, nm + ".png"), log)
            results[nm] = dict(eye=[ex, fy + EYE, ez], target=list(tgt), note=note, stats=st,
                               player_torch_w=4.0 if torch else 0.0)
            if torch is not None:
                bpy.data.objects.remove(torch, do_unlink=True)
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(lc)
    return results


# ---------------------------------------------------------------- metrics

def model_metrics(rig, fbx):
    objs = RG.meshes(rig)
    mn, mx = RG.bounds(objs)
    tris = RG.tris(objs)
    slots = sorted({m.name.split("__")[0] for o in objs for m in o.data.materials if m})
    open_edges = 0
    for o in objs:
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(o.data)
        open_edges += sum(1 for e in bm.edges if len(e.link_faces) < 2)
        bm.free()
    u = geo.blender_to_unity
    e = dict(role=rig.role, kind=rig.kind, triangles=tris, budget=BUDGET[rig.kind], within_budget=tris <= BUDGET[rig.kind],
             bounds_unity=dict(min=r4(u(mn)), max=r4(u(mx)), size=r4(u(mx - mn))), material_slots=slots,
             unknown_slots=[s for s in slots if s not in C.MAT.CLASSES], open_edges=open_edges,
             parts=[dict(name=p.short, emitter=p.emitter) for p in rig.parts],
             fbx=os.path.relpath(fbx, REPO).replace("\\", "/"), instances=len(rig.instances))
    if getattr(rig, "footprint", None):
        fmn, fmx = Vector(rig.footprint[0]), Vector(rig.footprint[1])
        dev = max(max(abs(a - b) for a, b in zip(mn, fmn)), max(abs(a - b) for a, b in zip(mx, fmx)))
        e["footprint"] = dict(unity_size=r4(u(fmx - fmn)), max_deviation_of_render_bounds_mm=round(dev * 1000, 1))
    return e


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    names = set(argv[argv.index("--views") + 1].split(",")) if "--views" in argv else None
    out = os.path.join(REPO, "Builds", "art-review", BATCH,
                       argv[argv.index("--out") + 1] if "--out" in argv else f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    log(f"build {argv}")
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    mats = C.build_materials()
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    rigs = models_fit.registry_fit() + models_furn.registry_furn()
    for rig in rigs:
        RG.realize(rig, coll, mats)
    os.makedirs(EXPORT, exist_ok=True)
    metrics = {}
    for rig in rigs:
        RG.reset(rig)
        rig.root.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        fbx = RG.export_nested(rig, EXPORT)
        m = model_metrics(rig, fbx)
        if rig.lods and max(m["bounds_unity"]["size"]) >= 0.3:
            m["lods"] = [dict(lod=d["lod"], triangles=d["triangles"], fbx=os.path.relpath(d["fbx"], REPO).replace(
                "\\", "/")) for d in RG.export_lods_nested(rig, EXPORT)]
        else:
            m["lods"] = "one LOD (under 0.3 m, or a wall-hugging services model: ART_BIBLE 7)"
        metrics[rig.name] = m
        log(f"{rig.name}: {m['triangles']}/{m['budget']} tris, size {m['bounds_unity']['size']}, open {m['open_edges']}"
            f", unknown slots {m['unknown_slots']}")
    # ---- set
    for rig in rigs:
        for p in rig.parts:
            p.obj.hide_render = True
            p.obj.hide_viewport = True
    sc = bpy.data.collections.new("Set")
    scene.collection.children.link(sc)
    shell = build_shell(sc, mats)
    made = []
    for rig in rigs:
        made += place_rig_instances(rig, sc)
    imported = []
    entries = []
    for (model, batch, pos, yaw, room, solid, id_, note) in reused():
        path = os.path.join(REPO, "Art", "Export", batch, model + ".fbx")
        roots, new = import_fbx(path, mats)
        for root in roots:
            root.matrix_world = level_matrix(pos, yaw) @ root.matrix_world.copy()
        bpy.context.view_layer.update()
        meshes = [o for o in new if o.type == "MESH" and not o.hide_render]
        for o in meshes:
            imported.append((o, model))
        entries.append((f"{model}@{room}{tuple(pos)}", model, meshes))
    by_inst = {}
    for o, rig, p, k in made:
        by_inst.setdefault((rig.name, k), []).append(o)
    for (name, k), objs in by_inst.items():
        it = next(r for r in rigs if r.name == name).instances[k]
        entries.append((f"{name}#{k}@{it['room']}{tuple(it['pos'])}", name, objs))
    bpy.context.view_layer.update()
    clear = clearance(entries)
    for c in clear:
        log(f"clearance {c['name']}: ok {c['ok']} width {c.get('clear_width')} viol {c['violations']}")
    # ---- placement.json
    inst_rows = []
    for rig in rigs:
        for k, it in enumerate(rig.instances):
            inst_rows.append(dict(model=rig.name, fbx=f"Art/Export/{BATCH}/{rig.name}.fbx", room=it["room"],
                                  position=list(it["pos"]), yaw=it["yaw"], scale=1.0, solid=it["solid"], id=it["id"],
                                  note=it["note"]))
    for (model, batch, pos, yaw, room, solid, id_, note) in reused():
        inst_rows.append(dict(model=model, batch=batch, fbx=f"Art/Export/{batch}/{model}.fbx", room=room,
                              position=list(pos), yaw=yaw, scale=1.0, solid=solid, id=id_, note=note))
    light_rows, objs = add_lights(scene, bpy.data.collections.new("tmp"), rigs, "day")
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    placement = dict(
        batch=BATCH, round=round_no,
        coordinates="level metres: x east, y up, z north (docs/level/L1_block.json); yaw in degrees about +y, a "
                    "model's front (+z in Unity, +y in Blender) faces north at yaw 0 and east at yaw 90. Pivots: floor "
                    "pieces on the floor at their footprint centre, wall pieces on the wall face (at floor level, or at "
                    "the fitting's centre for lights), ceiling pieces on the ceiling, services models at their room's "
                    "clear centre on the floor. Batch04/05 models keep their own frames (their batch's metrics.json).",
        instances=inst_rows, lights=light_rows,
        night=dict(on=[l["name"] for l in light_rows if l["night"]],
                   off=[l["name"] for l in light_rows if not l["night"]],
                   rule="At night only the maintained emergency fittings (stair bulkheads, emergency boxes), the exit "
                        "sign and the boiler's LED give light; battens and the cellar bulb are switched off. With the "
                        "fuse box cut, the switched fittings are dead and the emergency ones stay lit (battery)."),
        hiding=[dict(id="Cellar Racking", room="Cellar", stance="crouch", opening=[5.0, -2.6, 8.6],
                     volume=[3.75, -2.58, 8.62, 5.475, -1.47, 9.28],
                     note="the west bay foot of SM_L1_Back_Racking_A, empty below 1.13 m")],
        clearance=clear)
    json.dump(placement, open(os.path.join(EXPORT, "placement.json"), "w", encoding="utf-8"), indent=1)
    slots = sorted({s for m in metrics.values() for s in m["material_slots"]})
    meta = dict(batch=BATCH, round=round_no, models=metrics, materials=C.material_rows(slots), clearance=clear)
    json.dump(meta, open(os.path.join(EXPORT, "metrics.json"), "w", encoding="utf-8"), indent=1)
    log(f"exported {len(rigs)} models, {len(inst_rows)} instances, {len(light_rows)} lights")
    if not no_render:
        dev = R.setup_cycles(scene, samples=40, res=(1280, 720))
        scene.cycles.max_bounces = 6
        log(f"cycles {dev}")
        R.world(scene, "#20242C", 0.02)
        meta["views"] = render_views(scene, out, log, mats, made, imported, rigs, names)
    json.dump(meta, open(os.path.join(out, "metrics.json"), "w", encoding="utf-8"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"), compress=True)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


if __name__ == "__main__":
    main()
