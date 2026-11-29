"""Round 3 (integrator rulings v2 of 29-11-2026): the arms as a camera-space viewmodel.

The hand is posed for the frame: the tool is placed where the composition wants it (rest) or by its screen target
(work, round 3c), the hand takes a library shape (handlib, hand_shapes.json) and goes onto the tool by the shape's grip frame,
and the forearm follows from the hand by the wrist and forearm angles alone: for every turn of the hand about the
handle and every wrist and twist inside V3, the forearm's line is projected into the frame and the pose whose forearm
enters from the bottom edge or the bottom corner of its own side, with the wrist nearest the functional position
(20 extension, 5 ulnar), wins. Elbow and shoulder anchor are where that forearm puts them (V1). No finger is solved:
the shape is the shape, and the hand is backed off the tool until it is at most 0.5 mm inside."""

import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

import actions as A
import armrig as AR
import fp as F
import grips as GR
import handlib as HL
import heldtools as HT

V3 = dict(ext=35.0, flex=10.0, ulnar=20.0, radial=10.0, twist=50.0, elbow=(30.0, 130.0), pen_mm=1.0)
ELBOW_DEG = 100.0
GRID = dict(pron=range(-40, 41, 10), ext=range(-5, 31, 5), uln=range(-10, 16, 5), roll=range(0, 360, 10))


def lengths(ctx, side):
    return ctx.arm.data.bones["UpperArm" + side].length, ctx.arm.data.bones["LowerArm" + side].length


def local_q(side, pron, ext, uln):
    sx = 1.0 if side == "_R" else -1.0
    tw = Quaternion(Vector((0, 1, 0)), math.radians(sx * (90.0 - pron)))
    dv = -uln if side == "_R" else uln
    sw = Euler((math.radians(ext), 0.0, math.radians(dv)), "XYZ").to_quaternion()
    return sw @ tw


def rel(ctx, side):
    return ctx.rest["LowerArm" + side].to_3x3().inverted() @ ctx.rest["Hand" + side].to_3x3()


def screen(p, fov):
    ty = math.tan(math.radians(fov) / 2)
    return ((p.x / (p.y * ty * 16 / 9)) + 1) * 960, (1 - p.z / (p.y * ty)) * 540


def entry(side, W, df, fov):
    """Where the forearm (wrist back toward the elbow and on) leaves the frame: (px, py, edge, crosses_centre_px)."""
    sx = 1.0 if side == "_R" else -1.0
    last = None
    cross = 0.0
    for k in range(1, 121):
        p = W - df * (k * 0.006)
        if p.y < 0.03:
            return (last[0], last[1], "near", cross) if last else (960, 1080, "near", cross)
        x, y = screen(p, fov)
        if x < 0 or x > 1920 or y < 0 or y > 1080:
            if y > 1080:
                edge = "bottom"
            elif y < 0:
                edge = "top"
            elif (x > 1920) == (sx > 0):
                edge = "own" if y > 540 else "own_high"
            else:
                edge = "other"
            return x, y, edge, cross
        if not MODE["work"] and abs(x - 960) < 192 and abs(y - 540) < 216:
            cross = max(cross, 1.0)          # the visible forearm passes over the centre of the frame
        last = (x, y)
    return last[0], last[1], "inside", cross


def entry_ok(e, side="_R"):
    sx = 1.0 if side == "_R" else -1.0
    return (e[2] == "bottom" or (e[2] == "own" and e[1] >= 810)) and e[3] <= 0 and (e[0] - 960) * sx > 0


def entry_cost(e, side):
    x, y, edge, cross = e
    sx = 1.0 if side == "_R" else -1.0
    c = 0.0
    if edge in ("top", "other", "own_high", "inside"):
        c += 1000.0
    if edge == "near":
        c += 300.0
    if cross > 0:
        c += 400.0
    if (x - 960) * sx <= 0:
        c += 500.0
    corner = (1920.0 if sx > 0 else 0.0, 1080.0)
    if MODE["work"]:
        # round 3c: at work the forearm rises from the bottom edge (its own half), not along a side edge
        corner = (1500.0 if sx > 0 else 420.0, 1080.0)
        if edge == "own":
            c += 300.0
    return c + 0.04 * math.hypot(min(max(x, -400), 2320) - corner[0], min(max(y, 0), 1500) - corner[1])


def hand_matrix(ctx, side, frame_b, target):
    c, a, u = frame_b
    pt, at, ut = target
    R = (GR.frame3(at, ut) @ GR.frame3(a, u).transposed()).to_4x4()
    return Matrix.Translation(pt) @ R @ Matrix.Translation(-c) @ ctx.rest["Hand" + side]


def bind_frame(ctx, side, shape, dia):
    rots = {}
    HL.apply(rots, side, shape, dia)
    if shape in ("power", "hook"):
        c, a, u, m = HL.bar_frame_bind(ctx.skin, ctx.arm, rots, side, shape, dia)
    elif shape in ("pen", "press"):
        c, a, u, m = HL.pad_frame_bind(ctx.skin, ctx.arm, rots, side, shape)
        if shape == "press":
            a, u = u, a
    else:
        c, a, u = HL.palm_frame_bind(ctx.skin, ctx.arm, rots, side)
        m = 0.0
    return (c, a, u), m


def pose_arm(ctx, side, H, pron, ext, uln, elbow=ELBOW_DEG):
    Lu, Lf = lengths(ctx, side)
    Fm = H.to_3x3() @ local_q(side, pron, ext, uln).to_matrix().inverted() @ rel(ctx, side).inverted()
    hinge, df = Fm.col[0].normalized(), Fm.col[1].normalized()
    n = hinge.cross(df)
    e = math.radians(elbow)
    du = (df * math.cos(e) - n * math.sin(e)).normalized()
    W = H.translation.copy()
    E = W - df * Lf
    S = E - du * Lu
    rep = AR.solve_arm(ctx.arm, side, H, S, (E - S), ctx.rots, ctx.locs, ctx.rest)
    pro, sup = F.forearm_parts(rep, side)
    rep["forearm_pronation_deg"], rep["forearm_supination_deg"] = round(pro, 1), round(sup, 1)
    rep["shoulder_anchor_cam"] = [round(v, 3) for v in S]
    rep["elbow_cam"] = [round(v, 3) for v in E]
    rep["wrist_authored"] = dict(pronation=pron, extension=ext, ulnar=uln, elbow=elbow)
    return rep

def upper_cost(side, W, df, hinge, fov):
    """Best elbow flexion for a forearm: the upper arm (elbow to shoulder anchor, a 6 cm thick sleeve) out of the frame,
    the anchor behind, below and to the side of the eye. Returns (cost, elbow_deg)."""
    sx = 1.0 if side == "_R" else -1.0
    n = hinge.cross(df)
    ty = math.tan(math.radians(fov) / 2)
    best = None
    for el in (40.0, 60.0, 80.0, 100.0, 120.0):
        e = math.radians(el)
        du = (df * math.cos(e) - n * math.sin(e)).normalized()
        E = W - df * 0.265
        c = 0.0
        for k in range(0, 11):
            p = E - du * (0.03 * k)
            if p.y > 0.02:
                m = 0.07 / (p.y * ty) * 540.0
                x, y = screen(p, fov)
                if -m < x < 1920 + m and -m < y < 1080 + m:
                    c += 80.0
        S = E - du * 0.30
        c += 2000.0 * (max(0.0, S.z + 0.12) + max(0.0, S.y - 0.05) + max(0.0, 0.05 - S.x * sx))
        c += 0.1 * abs(el - 80.0)
        if best is None or c < best[0]:
            best = (c, el)
    return best

def search(ctx, side, shape, dia, pt, axis, ref, fov, rolls=GRID["roll"], flip=False, prefer_pron=None):
    """The hand onto (pt, axis, ref) over its free turn about the axis, every wrist and twist of the grid; scored on
    the forearm's entry, the wrist's distance from 20 extension and 5 ulnar, then (best 80) the upper arm out of frame."""
    fb, meas = bind_frame(ctx, side, shape, dia)
    rl = rel(ctx, side).inverted()
    qs = []
    for pr in GRID["pron"]:
        for ex in GRID["ext"]:
            if ex < -V3["flex"]:
                continue
            for ul in GRID["uln"]:
                if ul > V3["ulnar"] or -ul > V3["radial"]:
                    continue
                qs.append((pr, ex, ul, local_q(side, pr, ex, ul).to_matrix().inverted() @ rl))
    plane = getattr(ctx, "work_plane", None) if MODE["work"] else None
    loc = None
    if plane is not None:
        # round 3c (W4): the hand's own points in its frame, to keep the shaped fingers in front of the work surface
        HL.apply(ctx.rots, side, shape, dia)
        H0 = hand_matrix(ctx, side, fb, (pt, axis.normalized(), ref))
        pose_arm(ctx, side, H0, 0, 20, 5)
        hidx = ctx.skin.verts_of([f"Hand{side}"] + [f"{m}_0{k}{side}" for m in HL.FINGERS4 + ("Thumb",) for k in (1, 2, 3)])
        Pp = np.asarray(ctx.skin.deform(ctx.pose(), hidx))[::6]
        Hi = np.array(H0.inverted())
        loc = (Hi[:3, :3] @ Pp.T).T + Hi[:3, 3]
        pp, pn = np.array(tuple(plane[0])), np.array(tuple(plane[1]))
    cands = []
    for sg in ((1.0, -1.0) if flip else (1.0,)):
        ax = (axis * sg).normalized()
        for r in rolls:
            rf = Matrix.Rotation(math.radians(r), 3, ax) @ ref
            H = hand_matrix(ctx, side, fb, (pt, ax, rf))
            Hr, W = H.to_3x3(), H.translation
            pc = 0.0
            if loc is not None:
                Hn = np.array(H)
                wp = (Hn[:3, :3] @ loc.T).T + Hn[:3, 3]
                pc = 40000.0 * max(0.0, -float(((wp - pp) @ pn).min()))
            for pr, ex, ul, Qi in qs:
                Fm = Hr @ Qi
                df = Fm.col[1].normalized()
                e = entry(side, W, df, fov)
                c = entry_cost(e, side) + 0.6 * abs(ex - 20) + 0.6 * abs(ul - 5) + pc
                if MODE["work"]:
                    # integrator addition B: at work the elbow (with its sleeve) is outside the frame too
                    E = W - df * 0.265
                    if E.y > 0.02:
                        m = 0.06 / (E.y * math.tan(math.radians(fov) / 2)) * 540.0
                        xe, ye = screen(E, fov)
                        if -m < xe < 1920 + m and -m < ye < 1080 + m:
                            c += 800.0
                    # round 3c: the forearm rises from below, not along the view: the elbow at least 0.18 m ahead of the eye
                    c += 10000.0 * max(0.0, 0.18 - E.y)
                    if E.y > 0.05:
                        # and steeply: a forearm lying level across the frame reads as a long arm from the side
                        c += 0.3 * max(0.0, abs(screen(E, fov)[0] - screen(W, fov)[0]) - 500.0)
                    else:
                        c += 1000.0
                c += 0.3 * abs(pr - prefer_pron) if prefer_pron is not None else 0.12 * abs(pr)
                cands.append((c, H, pr, ex, ul, r, sg, e, Fm.col[0].normalized(), df))
    cands.sort(key=lambda t: t[0])
    best = None
    for c, H, pr, ex, ul, r, sg, e, hinge, df in cands[:500]:
        cu, el = upper_cost(side, H.translation, df, hinge, fov)
        if best is None or c + cu < best[0]:
            best = (c + cu, H, pr, ex, ul, r, sg, e, el)
    c, H, pr, ex, ul, r, sg, e, el = best
    HL.apply(ctx.rots, side, shape, dia)
    rep = pose_arm(ctx, side, H, pr, ex, ul, el)
    rep["shape"] = dict(name=shape, diameter_mm=dia, closing=HL.angles(shape, dia)["closing"], grip_measure=round(meas, 2))
    rep["hand_turn_about_handle_deg"] = r
    rep["axis_sign"] = sg
    rep["score"] = round(c, 1)
    ctx.grip_target = getattr(ctx, "grip_target", {})
    ctx.grip_target[side] = (H, pr, ex, ul, fov, el, (axis * sg).normalized())
    return rep


def grip_best(ctx, side, shape, dia, pt, axis, ref, fov, slides, flip=False, along=None, slide_dir=None):
    """Round 3c: search and finish at a few slides of the grip point along the handle; the one with the least
    penetration and the contact digits nearest the tool wins."""
    best = None
    best_shape = {}
    for sl in slides:
        s0 = search(ctx, side, shape, dia, pt + (slide_dir if slide_dir is not None else axis).normalized() * sl, axis, ref, fov,
                    flip=flip)
        rep = finish(ctx, side, shape, along=along)
        gaps = list(rep["contact_gap_mm"].values())
        sc = 10.0 * max(0.0, -rep["deepest_hand_vertex_mm"] - 0.5) + sum(max(0.0, g - 4.0) for g in gaps) + \
            sum(10.0 * max(0.0, -g - 0.9) for g in gaps) + 0.1 * s0["score"] + \
            200.0 * max(0.0, -rep["deepest_hand_vertex_mm"] - 0.95) + sum(200.0 * max(0.0, g - 4.9) for g in gaps)
        best_shape[sl] = s0["shape"]
        if best is None or sc < best[0]:
            best = (sc, dict(ctx.rots), dict(ctx.locs), rep, dict(ctx.grip_target), sl)
    sc, ctx.rots, ctx.locs, rep, ctx.grip_target, sl = best
    rep["slide_mm"] = round(sl * 1000.0, 1)
    rep["shape"] = best_shape[sl]
    return rep


def finish(ctx, side, shape, along=None, limit_mm=20.0):
    """The hand off the tool until no hand vertex is more than 0.5 mm inside: the least move over ten directions (eight
    square to the handle, two along it; `along` first if given); then the forearm entry, the contact digits' gaps."""
    H, pr, ex, ul, fov, el, ax = ctx.grip_target[side]
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side)
    idx = ctx.skin.verts_of([f"Hand{side}"] + [f"{n}_0{k}{side}" for n in HL.FINGERS4 + ("Thumb",) for k in (1, 2, 3)])

    plane = getattr(ctx, "work_plane", None)

    def depth_at(v):
        pose_arm(ctx, side, Matrix.Translation(v) @ H, pr, ex, ul, el)
        dm = float(fit.depth(ctx.rots, ctx.locs, idx).min())
        if plane is not None:
            # round 3c (W4): no finger beyond the work surface's plane
            pts = np.asarray(ctx.skin.deform(ctx.pose(), idx))
            dm = min(dm, float(((pts - np.array(tuple(plane[0]))) @ np.array(tuple(plane[1]))).min()) * 1000.0)
        return dm
    d0 = depth_at(Vector())
    best = (0.0, Vector(), d0)
    if d0 < -0.5:
        p0 = any_perp(ax)
        dirs = ([along.normalized()] if along is not None else []) + \
            [Matrix.Rotation(math.radians(a), 3, ax) @ p0 for a in range(0, 360, 45)] + [ax, -ax]
        best = None
        for dv in dirs:
            off = 0.5
            while off <= limit_mm:
                v = dv * off / 1000.0
                d = depth_at(v)
                if d >= -0.5:
                    if best is None or off < best[0] or best[2] < -0.5:
                        best = (off, v, d)
                    break
                if best is None or (best[2] < -0.5 and d > best[2]):
                    best = (off, v, d)
                off += 0.5 if off < 4 else 1.0
    off, v, d = best
    rep = pose_arm(ctx, side, Matrix.Translation(v) @ H, pr, ex, ul, el)
    rep["backed_off_mm"] = round(off, 1)
    dd_ = fit.depth(ctx.rots, ctx.locs, idx)
    rep["deepest_bone"] = str(ctx.skin.dominant[idx[int(np.argmin(dd_))]])
    rep["deepest_hand_vertex_mm"] = round(d, 2)
    pose = ctx.pose()
    W = pose["Hand" + side].translation
    df = (pose["LowerArm" + side].to_3x3() @ Vector((0, 1, 0))).normalized()
    e = entry(side, W, df, fov)
    rep["wrist_px"] = [round(v) for v in screen(W, fov)] if W.y > 0.03 else None
    rep["forearm_entry"] = dict(px=round(e[0]), py=round(e[1]), edge=e[2], crosses_centre_px=round(e[3]), ok=entry_ok(e, side))
    E = pose["LowerArm" + side].translation
    rep["elbow_in_frame"] = bool(E.y > 0.03 and 0 <= screen(E, fov)[0] <= 1920 and 0 <= screen(E, fov)[1] <= 1080)
    rep["elbow_px"] = [round(v) for v in screen(E, fov)] if E.y > 0.03 else None
    rep["elbow_above_bottom_fifth"] = bool(rep["elbow_in_frame"] and screen(E, fov)[1] < 864)
    # integrator addition B: nothing of the upper arm or the open shoulder end in the frame (a 6 cm sleeve radius)
    S = pose["UpperArm" + side].translation
    worst = -1e9
    inside = -1e9
    ty = math.tan(math.radians(fov) / 2)
    for k in range(0, 21):
        q = E + (S - E) * (k / 20.0)
        if q.y > 0.02:
            m = 0.06 / (q.y * ty) * 540.0
            xq, yq = screen(q, fov)
            inside = max(inside, min(xq + m, 1920 + m - xq, yq + m, 1080 + m - yq))
            if min(xq + m, 1920 + m - xq, yq + m, 1080 + m - yq) > 0:
                worst = max(worst, 864.0 - (yq + m))     # visible upper arm above the bottom fifth (px)
    rep["upper_arm_inside_px"] = round(inside, 1) if inside > -1e9 else None
    rep["upper_arm_in_frame_px"] = round(worst, 1) if worst > -1e9 else None
    rep["upper_arm_in_frame"] = bool(worst > 0)
    out = {}
    for n in HL.angles(shape)["contact"]:
        segs = [f"{n}_02{side}", f"{n}_03{side}"]
        out[n] = round(float(fit.depth(ctx.rots, ctx.locs, ctx.skin.verts_of(segs)).min()), 2)
    rep["contact_gap_mm"] = out
    return rep

def local_frame(tool, it, which):
    """(object, point, axis, ref) of a tool's handle in the object's own Blender coordinates."""
    if which == "pick":
        return it.obj, HT.u2b_vec(it.grip), HT.u2b_vec(it.tip - it.grip), HT.u2b_vec(it.frame[:, 1])
    if which == "tension":
        bend = np.array([it.grip[0], it.grip[1], it.tip[2]])
        return it.obj, HT.u2b_vec(it.grip), HT.u2b_vec(bend - it.grip), HT.u2b_vec(it.tip - bend)
    rw = tool.rest_world
    if which == "crowbar":
        g, end, use, claw = (rw[k].translation for k in ("Grip_L", "Grip_R", "Use_Point", "Use_Point_Claw"))
        return tool.root, g, (end - use), (claw - end)
    if which == "drill":
        return tool.root, rw["Grip_L"].translation, Vector((0, 1, 0)), Vector((0, 0, 1))
    hc = HT.u2b_vec(tool.marker_u("Grip_R") - np.array([0.0, 0.024, 0.0]))
    return tool.root, hc, Vector((0, 0, 1)), Vector((-hc.x, -hc.y, 0.0))


def place_tool(ctx, obj, p, a, r, pt, at, rt):
    M = ctx.arm.matrix_world
    HL.attach(obj, p, a, r, M @ pt, M.to_3x3() @ at, M.to_3x3() @ rt)
    bpy.context.view_layer.update()


def unity_rest(ctx, tool, its):
    """Each item as HeldGearView.Place(Grip, at, dir, up, rest: true) places it, Unity camera space."""
    Mi = ctx.arm.matrix_world.inverted()
    out = {}
    for i, it in enumerate(its):
        Mb = Mi @ it.obj.matrix_world
        Ru = HT.P @ np.array(Mb.to_3x3()) @ HT.P
        L = Ru @ it.rest_frame
        at = HT.b2u_vec(Mb @ HT.u2b_vec(it.grip))
        out[f"{tool.name}[{i}]"] = {"at": [round(float(v), 4) for v in at], "dir": [round(float(v), 4) for v in L[:, 2]],
                                    "up": [round(float(v), 4) for v in L[:, 1]]}
    return out


def cam_pt(px, py, depth, fov=HT.VIEW_FOV):
    ty = math.tan(math.radians(fov) / 2)
    return Vector(((px / 960 - 1) * ty * 16 / 9 * depth, depth, -(py / 540 - 1) * ty * depth))


# Rest composition (V5): the grip point by pixel and depth, the handle's axis and reference (camera space)
REST3 = {
    "LockPick": dict(px=1470, py=880, depth=0.31, axis=(-0.42, 0.55, 0.72), ref=(0.3, 0.2, 0.0), shape="pen", dia=4.0),
    "Crowbar": dict(px=1520, py=930, depth=0.42, axis=(-0.10, 0.30, 0.95), ref=(1.0, 0.0, 0.0), shape="power", dia=None),
    "Drill": dict(px=1560, py=955, depth=0.46, axis=(-0.95, 0.30, 0.08), ref=(0.0, 0.0, 1.0), shape="hook", dia=30.0),
    "Cutter": dict(px=1500, py=935, depth=0.38, axis=(0.12, 0.10, 0.98), ref=(-0.45, 0.88, -0.10), shape="power", dia=None),
}
HOLDS = {"LockPick": "pick and tension tool together, pen grip", "Crowbar": "crowbar at the balance point, power grip, claw up",
         "Drill": "carry bar, hook grip, the drill hanging", "Cutter": "cutter head under the knob, power grip, cup forward"}


def rest(kind, arm, skin, tool, its):
    spec = REST3[kind]
    cam = A.level_cam()
    ctx = A.start(arm, skin, cam, [tool])
    for k in getattr(tool, "hidden_parts", []):
        tool.objs[k].hide_render = True
    if "Cutter_Disc" in tool.objs:
        tool.objs["Cutter_Disc"].hide_render = True
    which = {"LockPick": "pick", "Crowbar": "crowbar", "Drill": "drill", "Cutter": "cutter"}[kind]
    obj, p, a, r = local_frame(tool, its[0], which)
    pt = cam_pt(spec["px"], spec["py"], spec["depth"])
    at, rt = Vector(spec["axis"]).normalized(), Vector(spec["ref"])
    place_tool(ctx, obj, p, a, r, pt, at, rt)
    if kind == "LockPick":
        o2, p2, a2, r2 = local_frame(tool, its[1], "tension")
        down = (Vector((0, 0, -1)) - at * (-at.z)).normalized()
        place_tool(ctx, o2, p2, a2, r2, pt + down * 0.004 - at * 0.012, at, down)
    A.surface(ctx, [its[0].obj, its[1].obj] if kind == "LockPick" else tool.meshes())
    # round 3b: bar grips on these non-round handles close for 3 mm more than the nearest-surface diameter
    dia = spec["dia"] if spec["dia"] is not None else round(2.0 * A.radius_at(ctx.surf, pt) + 3.0, 1)
    ctx.report["camera"] = A.cam_report(cam, HT.VIEW_FOV)
    best = None
    for shape in ((spec["shape"], "power") if kind == "Drill" else (spec["shape"],)):
        sd = dia if shape == spec["shape"] else round(2.0 * A.radius_at(ctx.surf, pt) + 4.0, 1)
        search(ctx, "_R", shape, sd, pt, at, rt, HT.VIEW_FOV)
        rep = finish(ctx, "_R", shape)
        if best is None or rep["deepest_hand_vertex_mm"] > best[0]:
            best = (rep["deepest_hand_vertex_mm"], shape, sd, dict(ctx.rots), dict(ctx.locs), rep, dict(ctx.grip_target))
    _, shape, sd, ctx.rots, ctx.locs, rep, ctx.grip_target = best
    rep["holds"] = HOLDS[kind]
    ctx.report["hands"]["_R"] = rep
    ctx.socket_items = {"_R": its[0], "_L": its[0]}
    F.socket(ctx, "_R", pt, at, ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
    ctx.report["hands"]["_L"] = F.lower_hand(ctx, "_L", A.LOWERED_L)
    ctx.report["hands"]["_L"]["holds"] = "nothing (lowered, out of frame)"
    ctx.report["rest_transform_unity_cam"] = unity_rest(ctx, tool, its)
    ctx.report["composition"] = dict(grip_px=[spec["px"], spec["py"]], depth_m=spec["depth"])
    return ctx

# ---------------------------------------------------------------------------------------------------- work (round 3c)

# Ruling W (round 3c): a work pose is a camera-space pose at the held view's 55 degrees, built the way rest() builds a
# rest: the tool by composition, the library shapes on it, the forearms up from the bottom. The working end sits on a
# screen target (px, py of 1920 x 1080) at a forward depth (m). The view's turn to the work surface is authored: yaw
# (+: the view turned right of the surface's inward normal, the eye left of it) and pitch (down). The review camera is
# derived from the stand-in's work point by that target, so the stand-in world is a backdrop only.
WORK3 = {
    "LockPick": dict(px=960, py=600, depth=0.42, yaw=-10.0, pitch=18.0, out=(0.25, -0.18), tension_tilt=35.0, press_at=0.95),
    "Crowbar": dict(px=830, py=560, depth=0.55, yaw=40.0, pitch=20.0, bar=(20.0, 15.0), hands=(0.10, 0.25), bar_extra_mm={"_R": 8.0, "_L": 13.0}),
    "Drill": dict(px=820, py=545, depth=0.55, yaw=70.0, pitch=30.0, housing=(0.12, 0.16, 0.20), face_up=0.3),
    "Cutter": dict(px=840, py=640, depth=0.52, yaw=-20.0, pitch=25.0, head_deg=0.0, cup_dia=110.0),
}
FLOOR = {"LockPick": 0.0, "Crowbar": 0.0, "Drill": 0.0, "Cutter": -1.40}
WHAT = {"LockPick": "pick tip / keyway", "Crowbar": "chisel bite / latch gap",
        "Drill": "bit tip / drill point on the safe door", "Cutter": "suction cup centre / pane point"}
NOTE = {"LockPick": "Back door, facing the keyway.", "Crowbar": "Back door, at the latch edge.",
        "Drill": "Strong room, at the safe door's lock side; the drill on its magnet base.",
        "Cutter": "In the light well: the grate must be lifted (the eye is below it)."}
MODE = {"work": False}


def to_arm(ctx, p):
    return ctx.arm.matrix_world.inverted() @ p


def dir_arm(ctx, d):
    return (ctx.arm.matrix_world.inverted().to_3x3() @ d).normalized()


def any_perp(a):
    t = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    return (t - a * t.dot(a)).normalized()


def work_cam(P, n, spec, yaw_sign=1.0):
    """The camera whose cam_pt(px, py, depth) is the world work point P, turned (yaw, pitch) from the surface normal n."""
    P, n = np.asarray(P, float), np.asarray(n, float)
    h = -np.array([n[0], 0.0, n[2]])
    h = h / np.linalg.norm(h)
    yw, p = math.radians(spec["yaw"] * yaw_sign), math.radians(spec["pitch"])
    h = np.array([h[0] * math.cos(yw) + h[2] * math.sin(yw), 0.0, -h[0] * math.sin(yw) + h[2] * math.cos(yw)])
    f = h * math.cos(p) - np.array([0.0, 1.0, 0.0]) * math.sin(p)
    cam = HT.Cam(np.zeros(3), f)
    d = cam_pt(spec["px"], spec["py"], spec["depth"])
    cam.eye = P - cam.R @ np.array([d.x, d.z, d.y])
    return cam


def wpt(ctx, p_u):
    return to_arm(ctx, HT.u2b_vec(p_u))


def wdir(ctx, d_u):
    return dir_arm(ctx, HT.u2b_vec(d_u))


def in_plane(v, n):
    return (v - n * v.dot(n)).normalized()


def unity_obj(ctx, obj):
    Mb = ctx.arm.matrix_world.inverted() @ obj.matrix_world
    Ru = HT.P @ np.array(Mb.to_3x3()) @ HT.P
    return {"origin": [round(float(v), 4) for v in HT.b2u_vec(Mb.translation)],
            "dir": [round(float(v), 4) for v in Ru[:, 2] / np.linalg.norm(Ru[:, 2])],
            "up": [round(float(v), 4) for v in Ru[:, 1] / np.linalg.norm(Ru[:, 1])]}


def beyond_plane(ctx, side, P, n):
    """mm the hand (glove and fingers) reaches past the work surface's plane (P, n outward, armature space)."""
    idx = ctx.skin.verts_of([f"Hand{side}"] + [f"{m}_0{k}{side}" for m in HL.FINGERS4 + ("Thumb",) for k in (1, 2, 3)])
    pts = np.asarray(ctx.skin.deform(ctx.pose(), idx))
    d = (pts - np.array(tuple(P))) @ np.array(tuple(n))
    return round(float(max(0.0, -d.min()) * 1000.0), 1)


def work_report(ctx, kind, cam, P_u, n_u, spec, tool, its):
    Pa, na = wpt(ctx, P_u), wdir(ctx, n_u)
    for s in ("_R", "_L"):
        r = ctx.report["hands"].get(s)
        if isinstance(r, dict) and "holds" in r and not r["holds"].startswith("nothing"):
            r["beyond_work_surface_mm"] = beyond_plane(ctx, s, Pa, na)
    f = cam.R[:, 2]
    ctx.report["work_target"] = {"screen_px": [spec["px"], spec["py"]], "depth_m": spec["depth"], "what": WHAT[kind],
                                 "eye_distance_m": round(float(Pa.length), 3),
                                 "point_unity_cam": [round(float(v), 4) for v in HT.b2u_vec(Pa)],
                                 "surface_normal_unity_cam": [round(float(v), 4) for v in HT.b2u_vec(na)]}
    ctx.report["fov_deg"] = HT.VIEW_FOV
    rel = cam.eye - np.asarray(P_u, float)
    nu = np.asarray(n_u, float)
    nh = np.array([nu[0], 0.0, nu[2]]) / math.hypot(nu[0], nu[2])
    rt = np.cross([0.0, 1.0, 0.0], -nh)
    eh = float(cam.eye[1] - FLOOR[kind])
    ctx.report["stance_hint"] = {"eye_height_m": round(eh, 3),
                                 "pitch_deg": round(math.degrees(math.asin(max(-1.0, min(1.0, f[1])))), 1),
                                 "distance_m": round(float(rel @ nh), 3), "side_m": round(float(rel @ rt), 3),
                                 "note": NOTE[kind] + (" Kneel or crouch: the eye is under 1.3 m." if eh < 1.3 else ""),
                                 "floor_world_y_m": FLOOR[kind], "eye_unity_world": [round(float(v), 4) for v in cam.eye]}
    # one {at, dir, up} per tool part, the order and form of the rest's rest_transform_unity_cam (HeldGearView.Place)
    ctx.report["work_transform_unity_cam"] = [dict(part=k, **v) for k, v in unity_rest(ctx, tool, its).items()]
    if kind in ("Drill", "Cutter"):
        ctx.report["work_root_unity_cam"] = unity_obj(ctx, tool.root)
    ctx.report["camera"] = A.cam_report(cam, HT.VIEW_FOV)


def work(kind, arm, skin, tool, its):
    """Round 3c (ruling W): the work pose in camera space at 55 degrees, the working end on WORK3's screen target."""
    MODE["work"] = True
    try:
        return _work(kind, arm, skin, tool, its, HT.VIEW_FOV, WORK3[kind])
    finally:
        MODE["work"] = False


def _work(kind, arm, skin, tool, its, fov, spec):
    import os, json, sys
    if "--w3" in sys.argv:
        f = os.path.join(HT.REPO, "Builds", "arms-scratch", "w3.json")
        if os.path.exists(f):
            spec = dict(spec, **json.load(open(f)).get(kind, {}))
    up_w = Vector((0, 0, 1))
    if kind == "LockPick":
        d = HT.BACK_DOOR
        P, n = d["keyway"], d["normal"]
        cam = work_cam(P, n, spec)
        ctx = A.start(arm, skin, cam, [tool])
        for k in getattr(tool, "hidden_parts", []):
            tool.objs[k].hide_render = True
        Pa, na = wpt(ctx, P), wdir(ctx, n)
        up = in_plane(dir_arm(ctx, up_w), na)
        right = in_plane(Vector((1, 0, 0)), na)
        p_it, w_it = its
        out = (na + right * spec["out"][0] + up * spec["out"][1]).normalized()
        place_tool(ctx, p_it.obj, HT.u2b_vec(p_it.tip), HT.u2b_vec(p_it.tip - p_it.grip), HT.u2b_vec(p_it.frame[:, 1]),
                   Pa - na * 0.012 + up * 0.002, -out, up)
        bend = np.array([w_it.grip[0], w_it.grip[1], w_it.tip[2]])
        ll = in_plane(-right - up * 0.8, na)
        # the wrench's long arm rises off the door face (spec tension_tilt), the short leg in the keyway's bottom
        tt = math.radians(spec.get("tension_tilt", 25.0))
        place_tool(ctx, w_it.obj, HT.u2b_vec(w_it.tip), HT.u2b_vec(w_it.tip - bend), HT.u2b_vec(w_it.grip - bend),
                   Pa - na * 0.006 - up * 0.003, -(na * math.cos(tt) - ll * math.sin(tt)), ll * math.cos(tt) + na * math.sin(tt))
        A.surface(ctx, [it.obj for it in its], ("STAND_BackDoor",))
        ctx.work_plane = (wpt(ctx, P), wdir(ctx, n))
        g = to_arm(ctx, A.marker_world(p_it, p_it.grip))
        ax = (to_arm(ctx, A.marker_world(p_it, p_it.tip)) - g).normalized()
        search(ctx, "_R", "pen", 4.0, g, ax, any_perp(ax), fov)
        rr = finish(ctx, "_R", "pen")
        rr["holds"] = "pick (Grip_R_HookShort), pen grip"
        wg = to_arm(ctx, A.marker_world(w_it, w_it.grip))
        wb = to_arm(ctx, A.marker_world(w_it, bend))
        leg = (wb - wg).normalized()
        push = (-na).cross(leg).normalized()
        lg = (wb - wg).length
        rl = grip_best(ctx, "_L", "press", None, wg + (wb - wg) * spec.get("press_at", 0.35), push, leg, fov,
                       [lg * f for f in (0.0, -0.2, -0.4)], flip=True, along=na, slide_dir=leg)
        rl["holds"] = "tension tool (Grip_L_BOK), index pad on the long leg"
        ctx.socket_items = {"_R": p_it, "_L": w_it}
        F.socket(ctx, "_R", g, ax, ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        F.socket(ctx, "_L", wg, leg, ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_R"], ctx.report["hands"]["_L"] = rr, rl
    elif kind == "Crowbar":
        d = HT.BACK_DOOR
        P, n = d["gap"], d["normal"]
        cam = work_cam(P, n, spec)
        ctx = A.start(arm, skin, cam, [tool])
        Pa, na = wpt(ctx, P), wdir(ctx, n)
        up = in_plane(dir_arm(ctx, up_w), na)
        right = in_plane(Vector((1, 0, 0)), na)
        a, b = (math.radians(v) for v in spec["bar"])
        bar = (na * math.cos(a) + right * math.sin(a)).normalized()
        bar = (bar * math.cos(b) - up * math.sin(b)).normalized()
        it = its[0]
        rw = tool.rest_world
        use, end, claw = (rw[k].translation for k in ("Use_Point", "Grip_R", "Use_Point_Claw"))
        tip = Pa - na * 0.01
        place_tool(ctx, tool.root, use, end - use, claw - end, tip, bar, up)
        A.surface(ctx, tool.meshes(), ("STAND_BackDoor",))
        ctx.work_plane = (wpt(ctx, P), wdir(ctx, n))
        L = (end - use).length
        h1, h2 = spec["hands"]
        ends = {"_R": tip + bar * (L - h1), "_L": tip + bar * (L - h2)}
        ctx.socket_items = {"_R": it, "_L": it}
        for side in ("_R", "_L"):
            # the hex bar: the fist closes for 3 mm more than the inscribed diameter (as the rests' non-round handles)
            dia = round(2.0 * A.radius_at(ctx.surf, ends[side]) + spec.get("bar_extra_mm", {}).get(side, 6.0), 1)
            rep = grip_best(ctx, side, "power", dia, ends[side], bar, up, fov, (0.0, 0.015, -0.015, 0.03, -0.03), flip=True)
            rep["holds"] = "crowbar near end, power grip overhand"
            ctx.report["hands"][side] = rep
            F.socket(ctx, side, ends[side], -bar, ctx.pose()["Hand" + side].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["bar_length_m"] = round(L, 3)
        ctx.report["grips_from_chisel_m"] = {"_R": round(L - h1, 3), "_L": round(L - h2, 3)}
    elif kind == "Drill":
        P, n = HT.SAFE_POINT
        HT.drill_rig(tool, P, n, 0.0)
        best = None
        for sg in (1.0, -1.0):
            cam = work_cam(P, n, spec, sg)
            ctx = A.start(arm, skin, cam, [tool])
            kx = A.screen_px(to_arm(ctx, A.capstan_knob(ctx, tool)[0]), fov)[0]
            if best is None or kx > best[0]:
                best = (kx, sg, cam)
        _, sg, cam = best
        ctx = A.start(arm, skin, cam, [tool])
        A.surface(ctx, tool.meshes(), ("STAND_Safe",))
        ctx.work_plane = (wpt(ctx, P), wdir(ctx, n))
        root = tool.root.matrix_world
        kc, spoke, caxis, nsp = A.capstan_knob(ctx, tool)
        # the fist round the spoke at its knob; every spoke of the capstan is tried (the one clear of the body wins)
        br = None
        for wh, shp in [(w_, s_) for w_ in range(nsp) for s_ in ("power", "hook")]:
            kc_, spoke_, caxis_, _ = A.capstan_knob(ctx, tool, wh)
            k_ = to_arm(ctx, kc_)
            sp = dir_arm(ctx, spoke_)
            ks = k_ - sp * spec.get("spoke_in", 0.03)
            dia = round(2.0 * max(A.radius_at(ctx.surf, k_ - sp * (s_ / 200.0)) for s_ in range(0, 11)) + 3.0, 1)
            r_ = grip_best(ctx, "_R", shp, dia, ks, sp, dir_arm(ctx, caxis_), fov, (0.02, 0.0, -0.015, -0.03), flip=True)
            gaps = list(r_["contact_gap_mm"].values())
            sc_ = 10.0 * max(0.0, -r_["deepest_hand_vertex_mm"] - 0.5) + sum(max(0.0, g - 4.0) for g in gaps) + \
                (20.0 if shp != "power" else 0.0) + 0.05 * max(0.0, (r_["wrist_px"] or [0, 2000])[1] - 950.0)
            if br is None or sc_ < br[0]:
                br = (sc_, dict(ctx.rots), dict(ctx.locs), r_, dict(ctx.grip_target), wh, k_, sp)
        _, ctx.rots, ctx.locs, rr, ctx.grip_target, wh, k, spv = br
        spoke = ctx.arm.matrix_world.to_3x3() @ spv
        rr["spoke"] = wh
        rr["holds"] = "capstan spoke at its knob, power grip"
        zb = (root.to_3x3() @ HT.u2b_vec([0, 0, 1])).normalized()
        gl = to_arm(ctx, root @ HT.u2b_vec(tool.marker_u("Grip_L")))
        # the left hand flat on the motor housing's top, behind the chuck
        upa = dir_arm(ctx, up_w)
        body = wdir(ctx, n)
        best_l = None
        for s_ in spec.get("housing", (0.16, 0.20, 0.24)):
            a_ = wpt(ctx, np.asarray(P) + np.asarray(n) * s_)
            # the palm on the housing's face toward the eye (spec face_up: how much of the top it takes)
            dv = (-a_ - body * (-a_).dot(body)).normalized()
            dv = (dv + upa * spec.get("face_up", 0.5)).normalized()
            q = a_ + dv * 0.12
            hit, nor, _, _ = ctx.surf.bvh.ray_cast(q, -dv)
            if hit is not None and (best_l is None or (hit - q).length < best_l[0]):
                best_l = ((hit - q).length, hit, s_, dv)
        hl = best_l[1]
        rl = grip_best(ctx, "_L", "flat", None, hl, -best_l[3], body, fov, (0.0,))
        rl["holds"] = f"motor housing top, flat hand steadying the drill ({best_l[2]:.2f} m behind the bit)"
        ctx.socket_items = {"_R": its[0], "_L": its[0]}
        F.socket(ctx, "_R", k, dir_arm(ctx, spoke), ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        F.socket(ctx, "_L", hl, body, ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_R"], ctx.report["hands"]["_L"] = rr, rl
        ctx.report["grip_px"] = {"_R": A.screen_px(k, fov), "_L": A.screen_px(hl, fov)}
        spec = dict(spec, yaw=spec["yaw"] * sg)
    else:
        P, n, rad = HT.PANE_POINT
        cam = work_cam(P, n, spec)
        ctx = A.start(arm, skin, cam, [tool])
        # the head where the frame wants it: at the screen angle spec["head_deg"] round the cup (0 right, -90 down)
        prog, bd = 0.0, None
        c0 = A.screen_px(wpt(ctx, P), fov)
        for k_ in range(40):
            pr = k_ / 40.0
            tool.reset()
            HT.cutter_rig(tool, P, n, rad, pr)
            hp = A.screen_px(to_arm(ctx, tool.objs["Cutter_Head"].matrix_world.translation), fov)
            ang = math.degrees(math.atan2(-(hp[1] - c0[1]), hp[0] - c0[0]))
            dd = abs((ang - spec.get("head_deg", -30.0) + 180.0) % 360.0 - 180.0)
            if bd is None or dd < bd:
                prog, bd = pr, dd
        tool.reset()
        HT.cutter_rig(tool, P, n, rad, prog)
        tool.objs["Cutter_Disc"].hide_render = True
        bpy.context.view_layer.update()
        A.surface(ctx, [o for o in tool.meshes() if not o.name.startswith("Cutter_Disc")], ("STAND_Pane", "STAND_LightWell"))
        ctx.work_plane = (wpt(ctx, P), wdir(ctx, n))
        root = tool.root.matrix_world
        ydir = (root.to_3x3() @ HT.u2b_vec([0, 1, 0])).normalized()
        head = tool.objs["Cutter_Head"]
        knob = head.matrix_world @ (tool.rest_world["Cutter_Head"].inverted() @ HT.u2b_vec(tool.marker_u("Grip_R")))
        boss = root @ HT.u2b_vec(tool.marker_u("Grip_L"))
        up_pane = (Vector((0, 0, 1)) - ydir * ydir.z).normalized()
        into = dir_arm(ctx, -ydir)
        # the cup hand tilted about the pane's up (spec cup_tilts) so the open fingers clear the glass
        bl = None
        for tl in spec.get("cup_tilts", (0.0, 20.0, -20.0, 35.0, -35.0)):
            ax_ = Matrix.Rotation(math.radians(tl), 3, dir_arm(ctx, up_pane)) @ into
            s0 = search(ctx, "_L", "cup", spec.get("cup_dia", 90.0), to_arm(ctx, boss), ax_, dir_arm(ctx, up_pane), fov)
            r_ = finish(ctx, "_L", "cup", along=-into, limit_mm=30.0)
            sc_ = 30.0 * max(0.0, -r_["deepest_hand_vertex_mm"] - 0.5) + r_["backed_off_mm"] + 0.1 * s0["score"]
            if bl is None or sc_ < bl[0]:
                bl = (sc_, dict(ctx.rots), dict(ctx.locs), r_, dict(ctx.grip_target), tl)
        _, ctx.rots, ctx.locs, rl, ctx.grip_target, tl = bl
        rl["cup_tilt_deg"] = tl
        rl["holds"] = "suction cup knob, palm pressing"
        rr = grip_best(ctx, "_R", "pen", 4.0, to_arm(ctx, knob), into, dir_arm(ctx, up_pane), fov,
                       (0.0, -0.006, -0.012), flip=True, along=-into)
        rr["holds"] = "cutter head knob, pen grip, index on its top, guiding it round"
        ctx.socket_items = {"_R": its[0], "_L": its[0]}
        F.socket(ctx, "_R", to_arm(ctx, knob), -into, ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        F.socket(ctx, "_L", to_arm(ctx, boss), -into, ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_R"], ctx.report["hands"]["_L"] = rr, rl
        ctx.report["sweep_progress"] = prog
        ctx.report["grip_px"] = {"_R": A.screen_px(to_arm(ctx, knob), fov), "_L": A.screen_px(to_arm(ctx, boss), fov)}
    work_report(ctx, kind, cam, P, n, spec, tool, its)
    return ctx
