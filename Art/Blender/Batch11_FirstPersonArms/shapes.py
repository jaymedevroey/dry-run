"""Round 3: the hand-shape library sheet (stage shapes). Each shape of hand_shapes.json on the right hand at its bind,
with a stand-in of the handle it takes at the diameter it is used at, rendered close up from three sides (thumb side,
palm, back three-quarter) in clay, and its grip measures logged (inscribed radius against the bar, pad gap)."""

import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

import armrig as AR
import grips as GR
import handlib as HL

# (shape, diameter mm, label): the diameters the actions use (crowbar 25, drill carry bar 30, capstan knob, cutter knob)
SHEET = [("relaxed", None, "relaxed (every free finger)"), ("power", 25.0, "power grip, 25 mm bar (crowbar)"),
         ("power", 30.0, "power grip, 30 mm (cutter head)"), ("hook", 30.0, "hook grip, 30 mm carry bar (drill)"),
         ("pen", 4.0, "pen grip (lock pick)"), ("cup", 52.0, "cup / palm press, 52 mm knob (cutter, suction cup)"),
         ("flat", None, "flat support"), ("press", None, "index press (tension tool)"),
         ("knob", 30.0, "knob, 30 mm ball (capstan spoke knob, suction cup knob)")]


def proxy(name, kind, frame, size_mm, mat):
    pt, ax, up, m = frame
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    if kind == "bar":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=size_mm / 2000.0, radius2=size_mm / 2000.0,
                              depth=0.16)
    elif kind == "rod":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.0015, radius2=0.0015, depth=0.12)
    elif kind == "ball":
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=size_mm / 2000.0)
    elif kind == "knob":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=size_mm / 2000.0, radius2=size_mm / 2000.0,
                              depth=0.03)
        bmesh.ops.translate(bm, vec=(0, 0, -0.015), verts=bm.verts)
    else:
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.06, 0.06, 0.004), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0, 0, -0.002), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    # the proxy's local +Z along the grip axis (bar, rod) or along the palm normal (knob, plate: local -Z into the palm)
    z = ax if kind in ("bar", "rod") else -ax
    y = up - z * up.dot(z)
    zz = z.normalized()
    yy = y.normalized()
    xx = yy.cross(zz)
    o.matrix_world = Matrix((xx, yy, zz)).transposed().to_4x4()
    o.matrix_world.translation = pt
    return o


def stage_shapes(out, B):
    scene = B.setup_scene(int(B.arg("--samples", 24)), (640, 480))
    c_out = B.coll("Arms")
    parts = B.build_arms()
    arm, mesh = B.assemble(parts, c_out)
    for o in list(B.coll("ArmsWork").objects):
        o.hide_render = True
    mesh.data.materials.clear()
    mesh.data.materials.append(B.clay_mat("Clay", (0.30, 0.31, 0.33)))
    pmat = B.clay_mat("ProxyClay", (0.55, 0.42, 0.25))
    skin = GR.Skin(mesh, arm)
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.44, 0.47, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    scene.world = w
    for nm, rot, e in (("Key", (40, -30, 25), 3.0), ("Rim", (-60, 20, 160), 1.5)):
        sun = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "SUN"))
        sun.data.energy = e
        sun.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(sun)

    class C:
        pass
    ctx = C()
    ctx.arm, ctx.skin, ctx.rest = arm, skin, skin.rest
    ctx.rots, ctx.locs = {}, {}
    ctx.pose = lambda: AR.fk(arm, ctx.rots, ctx.locs, ctx.rest)
    if B.arg("--thumbgrid"):
        return thumb_grid(out, B, scene, arm, ctx)
    if B.arg("--calib"):
        for nm in ("power", "hook"):
            for k in range(11):
                ctx.rots = {}
                HL.apply(ctx.rots, "_R", nm, None, k / 10.0)
                r = HL.bar_frame_bind(skin, arm, ctx.rots, "_R", nm, None)[3]
                B.log(f"CALIB {nm} closing {k / 10.0:.1f}: inscribed radius {r:.2f} mm")
        return
    only = B.arg("--only")
    rows = []
    for i, (name, dia, label) in enumerate(SHEET):
        if only and name not in only.split(","):
            continue
        ctx.rots = {}
        a = HL.apply(ctx.rots, "_R", name, dia)
        AR.apply_pose(arm, ctx.rots, ctx.locs)
        if B.arg("--solve-thumbs"):
            if name == "pen":
                idx_, th, info = solve_pen(ctx, "_R", B)
                info["index"] = idx_
            else:
                tg, nm_ = thumb_target(ctx, "_R", name, a)
                th, info = solve_thumb(ctx, "_R", name, tg, nm_)
            B.log(f"THUMB {name} {dia}: {th} {info}")
            AR.apply_pose(arm, ctx.rots, ctx.locs)
        fr = HL.grip_frame(ctx, "_R", name, dia)
        kind = {"power": "bar", "hook": "bar", "pen": "rod", "cup": "knob", "flat": "plate", "press": "plate", "knob": "ball"}.get(name)
        px = proxy(f"P{i}", kind, fr, dia or 0.0, pmat) if kind else None
        meas = ""
        if name in ("power", "hook"):
            meas = f"inscribed radius {fr[3]:.1f} mm against the bar's {dia / 2:.1f}"
        elif name == "pen":
            meas = f"pad gap {fr[3]:.1f} mm"
        elif name == "knob":
            meas = f"pads {fr[3]:.1f} mm off the ball (mean)"
        B.log(f"SHAPE {name} {dia}: closing {a['closing']}, {meas}, angles {a}")
        rows.append(dict(i=i, name=name, dia=dia, label=label, meas=meas, angles=a))
        c = arm.matrix_world @ AR.hand_to_bind((-8.0, 75.0, -15.0), "_R")
        for vn, off in (("thumb", Vector((-0.30, 0.05, 0.04))), ("palm", Vector((0.04, 0.10, -0.30))),
                        ("back", Vector((-0.17, 0.22, 0.17)))):
            loc = c + off
            d = c - loc
            mw = Matrix.Translation(loc) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
            B.camera(scene, "Cam", mw, 30.0, 0.01)
            B.render(scene, os.path.join(out, f"shape_{i}_{name}_{vn}.png"))
        if px is not None:
            bpy.data.objects.remove(px, do_unlink=True)
    import json
    with open(os.path.join(out, "shapes.json"), "w") as f:
        json.dump(rows, f, indent=1)

def thumb_grid(out, B, scene, arm, ctx):
    """Development: the thumb over its CMC flexion, abduction and opposition roll (fingers relaxed), seen from the
    fingertips and from the palm, to learn what each angle does to this rig's thumb."""
    import itertools
    for i, (roll, fl, ab) in enumerate(itertools.product((0, 30, 60), (0, 25, 50), (-15, 15, 40))):
        ctx.rots = {}
        HL.apply(ctx.rots, "_R", "relaxed")
        HL.apply  # keep
        from mathutils import Quaternion
        ctx.rots["Thumb_Roll_R"] = Quaternion(Vector((0, 1, 0)), math.radians(roll))
        ctx.rots["Thumb_01_R"] = AR.finger_rot(fl, ab)
        ctx.rots["Thumb_02_R"] = AR.finger_rot(20)
        ctx.rots["Thumb_03_R"] = AR.finger_rot(15)
        AR.apply_pose(arm, ctx.rots, ctx.locs)
        c = arm.matrix_world @ AR.hand_to_bind((-8.0, 75.0, -15.0), "_R")
        for vn, off in (("tips", Vector((-0.02, 0.32, 0.0))), ("palm", Vector((0.04, 0.10, -0.30)))):
            loc = c + off
            mw = Matrix.Translation(loc) @ (c - loc).to_track_quat("-Z", "Y").to_matrix().to_4x4()
            B.camera(scene, "Cam", mw, 30.0, 0.01)
            B.render(scene, os.path.join(out, f"thumb_r{roll}_f{fl}_a{ab}_{vn}.png"))

THUMB_RANGE = [(0.0, 50.0), (-15.0, 45.0), (0.0, 55.0), (0.0, 80.0), (0.0, 60.0)]   # cmc, abd, mcp, ip, roll


def thumb_target(ctx, side, name, table):
    """Where the thumb pad goes in a shape (bind space, metres) and the direction its pad should face."""
    import numpy as np
    pose = ctx.pose()

    def seg(b, frac=0.5):
        m = pose[f"{b}{side}"]
        L = ctx.arm.data.bones[f"{b}{side}"].length
        return (m.translation + (m.to_3x3() @ Vector((0, 1, 0))) * L * frac, m.to_3x3() @ Vector((1, 0, 0)),
                (m.to_3x3() @ Vector((0, 0, 1))).normalized())
    if name == "power":
        a, ax, az = seg("Index_02", 0.55)
        b, bx, bz = seg("Middle_02", 0.45)
        c = (a + b) * 0.5
        z = (az + bz).normalized()
        return c + z * 0.0135, -z
    if name == "pen":
        pi, iy, iz = HL.pad_frame_bind(ctx.skin, ctx.arm, ctx.rots, side, "press")[:3]
        return pi + iz * 0.004, -iz
    if name in ("relaxed", "hook", "press"):
        a, ax, az = seg("Index_01", 0.8 if name != "hook" else 0.55)
        r = GR.hand_dir((-1, 0, 0), side)
        return a + r * (0.0125 if name != "hook" else 0.017) - Vector((0, 0, 0.004)), -r
    if name == "knob":
        # round 3c: the thumb pad across a 30 mm ball from the index and middle pads
        pi_ = [HL._pad(ctx.skin, ctx.arm, pose, side, n, 0.55) for n in ("Index", "Middle")]
        c = sum((p - z * 0.015 for p, y, z in pi_), Vector()) / 2.0
        m = sum((p for p, y, z in pi_), Vector()) / 2.0
        t = c + (c - m).normalized() * 0.015
        return t, (c - t).normalized()
    if name == "cup":
        pt = HL.palm_frame_bind(ctx.skin, ctx.arm, ctx.rots, side)[0]
        r = GR.hand_dir((-1, 0.3, 0), side).normalized()
        return pt + r * 0.030 + Vector((0, 0, -0.016)), -r
    pt = HL.palm_frame_bind(ctx.skin, ctx.arm, ctx.rots, side)[0]
    return pt + GR.hand_dir((-0.62, 0.35, 0), side) * 0.070 + Vector((0, 0, 0.006)), Vector((0, 0, -1))


def solve_thumb(ctx, side, name, target, normal):
    """Thumb angles that put the pad on `target` facing `normal`, inside 75 % of each range, the thumb clear of the
    fingers (coordinate descent from three starts). Development aid: the result is written into hand_shapes.json."""
    import numpy as np
    from mathutils import Quaternion
    from mathutils.kdtree import KDTree
    pose0 = ctx.pose()
    other = ctx.skin.verts_of([f"Hand{side}"] + [f"{n}_0{k}{side}" for n in HL.FINGERS4 for k in (1, 2, 3)])
    P = ctx.skin.deform(pose0, other)
    kd = KDTree(len(P))
    for i, p in enumerate(P):
        kd.insert(Vector(p), i)
    kd.balance()
    tv = ctx.skin.verts_of([f"Thumb_0{k}{side}" for k in (1, 2, 3)])
    t3 = ctx.skin.verts_of([f"Thumb_03{side}"])
    lim = [(lo, lo + 0.75 * (hi - lo)) if i < 4 else (lo, hi * 0.75) for i, (lo, hi) in enumerate(THUMB_RANGE)]

    def setp(x):
        ctx.rots["Thumb_Roll" + side] = Quaternion(Vector((0, 1, 0)), math.radians(AR.mirror_spread(side, x[4])))
        ctx.rots["Thumb_01" + side] = AR.finger_rot(x[0], AR.mirror_spread(side, x[1]))
        ctx.rots["Thumb_02" + side] = AR.finger_rot(x[2])
        ctx.rots["Thumb_03" + side] = AR.finger_rot(x[3])

    def cost(x):
        setp(x)
        pose = ctx.pose()
        m = pose["Thumb_03" + side]
        L = ctx.arm.data.bones["Thumb_03" + side].length
        y = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        z = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
        c = m.translation + y * L * 0.55
        V = ctx.skin.deform(pose, t3)
        rel = V - np.array(c)
        sel = np.abs(rel @ np.array(y)) < L * 0.25
        k = np.argmin(np.where(sel, rel @ np.array(z), 1e9))
        pad = Vector(V[k])
        e = (pad - target).length * 1000.0
        ang = math.degrees((-z).angle(normal))
        W = ctx.skin.deform(pose, tv)
        pen = 0.0
        for w in W[::2]:
            co, i, dist = kd.find(Vector(w))
            if dist < 0.001:
                pen += (0.001 - dist) * 1000.0
        return e + 0.08 * ang + 2.0 * pen, e, ang, pen, pad
    best = None
    for start in ([20, 10, 20, 15, 30], [35, -5, 35, 25, 50], [10, 30, 10, 10, 15]):
        x = list(start)
        c = cost(x)[0]
        for step in (8.0, 4.0, 2.0, 1.0):
            improved = True
            while improved:
                improved = False
                for i in range(5):
                    for sgn in (1, -1):
                        y = list(x)
                        y[i] = max(lim[i][0], min(lim[i][1], y[i] + sgn * step))
                        cy = cost(y)[0]
                        if cy < c - 1e-6:
                            x, c, improved = y, cy, True
        if best is None or c < best[0]:
            best = (c, x)
    c, x = best
    full = cost(x)
    setp(x)
    return [round(v, 1) for v in x], dict(pad_error_mm=round(full[1], 1), facing_error_deg=round(full[2], 1),
                                          clearance_penalty=round(full[3], 1))

def solve_pen(ctx, side, B):
    """Pen grip: index and thumb pads meeting round a 4 mm handle; the index's three angles searched on a grid (the
    pad must come back to where the thumb reaches), the thumb solved for each."""
    best = None
    a = HL.angles("pen")
    for m_ in (40, 48, 56):
        for p_ in (30, 40, 50):
            for d_ in (10, 20):
                AR.set_finger(ctx.rots, side, "Index", (m_, p_, d_), AR.mirror_spread(side, a["spread"]["Index"]))
                tg, nm_ = thumb_target(ctx, side, "pen", None)
                th, info = solve_thumb(ctx, side, "pen", tg, nm_)
                c = info["pad_error_mm"] + 0.08 * info["facing_error_deg"] + info["clearance_penalty"]
                B.log(f"  pen index {(m_, p_, d_)} thumb {th} {info}")
                if best is None or c < best[0]:
                    best = (c, (m_, p_, d_), th, info)
    c, idx, th, info = best
    AR.set_finger(ctx.rots, side, "Index", idx, AR.mirror_spread(side, a["spread"]["Index"]))
    return idx, th, info