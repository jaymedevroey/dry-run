"""Round 3 (integrator rulings v2 of 29-11-2026): the arms as a camera-space viewmodel.

The hand is posed for the frame: the tool is placed where the composition wants it (rest) or where the world has it
(work), the hand takes a library shape (handlib, hand_shapes.json) and goes onto the tool by the shape's grip frame,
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
        if abs(x - 960) < 192 and abs(y - 540) < 216:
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
    cands = []
    for sg in ((1.0, -1.0) if flip else (1.0,)):
        ax = (axis * sg).normalized()
        for r in rolls:
            rf = Matrix.Rotation(math.radians(r), 3, ax) @ ref
            H = hand_matrix(ctx, side, fb, (pt, ax, rf))
            Hr, W = H.to_3x3(), H.translation
            for pr, ex, ul, Qi in qs:
                Fm = Hr @ Qi
                df = Fm.col[1].normalized()
                e = entry(side, W, df, fov)
                c = entry_cost(e, side) + 0.6 * abs(ex - 20) + 0.6 * abs(ul - 5)
                if fov > 60.0:
                    # integrator addition B: at work the elbow (with its sleeve) is outside the frame too
                    E = W - df * 0.265
                    if E.y > 0.02:
                        m = 0.06 / (E.y * math.tan(math.radians(fov) / 2)) * 540.0
                        xe, ye = screen(E, fov)
                        if -m < xe < 1920 + m and -m < ye < 1080 + m:
                            c += 800.0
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


def author(ctx, side, shape, dia, pt, axis, ref, fov, exit_x, slides=(0.0,), flip=False, exit_y=1160.0):
    """Round 3b: the forearm is set, not searched: it runs from the wrist toward the pixel (exit_x, exit_y) on the
    bottom edge and the elbow lies on that pixel's ray, 0.265 m from the wrist. The library shape is then turned about
    the handle (and slid along it) until the wrist joining hand and forearm is inside V3: of the grid's wrists the one
    whose forearm is nearest the set direction (within 6 degrees) and nearest 20 extension, 5 ulnar wins."""
    fb, meas = bind_frame(ctx, side, shape, dia)
    rl = rel(ctx, side).inverted()
    ty = math.tan(math.radians(fov) / 2)
    ray = Vector(((exit_x / 960 - 1) * ty * 16 / 9, 1.0, -(exit_y / 540 - 1) * ty)).normalized()
    qs = []
    for pr in range(-45, 46, 5):
        for ex in range(-5, 33, 3):
            for ul in range(-8, 19, 3):
                qs.append((pr, ex, ul, local_q(side, pr, ex, ul).to_matrix().inverted() @ rl))
    best = None
    for sl in slides:
        for sg in ((1.0, -1.0) if flip else (1.0,)):
            ax = (axis * sg).normalized()
            p0 = pt + axis.normalized() * sl
            for r in range(0, 360, 10):
                rf = Matrix.Rotation(math.radians(r), 3, ax) @ ref
                H = hand_matrix(ctx, side, fb, (p0, ax, rf))
                Hr, W = H.to_3x3(), H.translation
                # elbow on the exit pixel's ray at the forearm's length from the wrist (nearer solution)
                b = ray.dot(W)
                disc = b * b - (W.length_squared - 0.265 ** 2)
                t = (b - math.sqrt(disc)) if disc > 0 else b
                E = ray * max(t, 0.0)
                want = (W - E).normalized()
                for pr, ex, ul, Qi in qs:
                    df = (Hr @ Qi).col[1].normalized()
                    ang = math.degrees(df.angle(want))
                    c = 10.0 * ang + 0.5 * abs(ex - 20) + 0.5 * abs(ul - 5) + 0.1 * abs(pr) + 0.05 * abs(sl * 1000)
                    if best is None or c < best[0]:
                        best = (c, H, pr, ex, ul, r, sg, ang, sl, Hr @ Qi)
    c, H, pr, ex, ul, r, sg, ang, sl, Fm = best
    cu, el = upper_cost(side, H.translation, Fm.col[1].normalized(), Fm.col[0].normalized(), fov)
    HL.apply(ctx.rots, side, shape, dia)
    rep = pose_arm(ctx, side, H, pr, ex, ul, el)
    rep["shape"] = dict(name=shape, diameter_mm=dia, closing=HL.angles(shape, dia)["closing"], grip_measure=round(meas, 2))
    rep["authored"] = dict(exit_px=[exit_x, exit_y], hand_turn_deg=r, slide_mm=round(sl * 1000, 1),
                           forearm_off_set_direction_deg=round(ang, 1), axis_sign=sg)
    ctx.grip_target = getattr(ctx, "grip_target", {})
    ctx.grip_target[side] = (H, pr, ex, ul, fov, el, (axis * sg).normalized())
    return rep

def finish(ctx, side, shape, along=None, limit_mm=20.0):
    """The hand off the tool until no hand vertex is more than 0.5 mm inside: the least move over ten directions (eight
    square to the handle, two along it; `along` first if given); then the forearm entry, the contact digits' gaps."""
    H, pr, ex, ul, fov, el, ax = ctx.grip_target[side]
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side)
    idx = ctx.skin.verts_of([f"Hand{side}"] + [f"{n}_0{k}{side}" for n in HL.FINGERS4 + ("Thumb",) for k in (1, 2, 3)])

    def depth_at(v):
        pose_arm(ctx, side, Matrix.Translation(v) @ H, pr, ex, ul, el)
        return float(fit.depth(ctx.rots, ctx.locs, idx).min())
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
    rep["deepest_hand_vertex_mm"] = round(d, 2)
    pose = ctx.pose()
    W = pose["Hand" + side].translation
    df = (pose["LowerArm" + side].to_3x3() @ Vector((0, 1, 0))).normalized()
    e = entry(side, W, df, fov)
    rep["forearm_entry"] = dict(px=round(e[0]), py=round(e[1]), edge=e[2], crosses_centre_px=round(e[3]), ok=entry_ok(e, side))
    E = pose["LowerArm" + side].translation
    rep["elbow_in_frame"] = bool(E.y > 0.03 and 0 <= screen(E, fov)[0] <= 1920 and 0 <= screen(E, fov)[1] <= 1080)
    rep["elbow_px"] = [round(v) for v in screen(E, fov)] if E.y > 0.03 else None
    rep["elbow_above_bottom_fifth"] = bool(rep["elbow_in_frame"] and screen(E, fov)[1] < 864)
    # integrator addition B: nothing of the upper arm or the open shoulder end in the frame (a 6 cm sleeve radius)
    S = pose["UpperArm" + side].translation
    worst = -1e9
    ty = math.tan(math.radians(fov) / 2)
    for k in range(0, 21):
        q = E + (S - E) * (k / 20.0)
        if q.y > 0.02:
            m = 0.06 / (q.y * ty) * 540.0
            xq, yq = screen(q, fov)
            if min(xq + m, 1920 + m - xq, yq + m, 1080 + m - yq) > 0:
                worst = max(worst, 864.0 - (yq + m))     # visible upper arm above the bottom fifth (px)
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

# ---------------------------------------------------------------------------------------------------- work

STANCE3 = {"LockPick": dict(eye=1.20, dist=0.50, side=0.0, aim_up=0.16),
           "Crowbar": dict(pitch=40.0, out=0.55, hinge=0.30),
           "Drill": dict(out=0.55, sides=(0.35, 0.15, -0.05, -0.25), pitch=30.0),
           "Cutter": dict(dist=0.50, eye=1.30, pitch=40.0)}
# round 3b: where each forearm leaves the frame (px on the bottom edge, 1920 wide)
W3B = {"LockPick": {"_R": 1450, "_L": 470}, "Crowbar": {"_R": 1450, "_L": 470},
       "Drill": {"_R": 1500, "_L": 420}, "Cutter": {"_R": 1450, "_L": 470}}


def stance3(cam, target, normal, posture, eye_over_floor, dist, side_m, side_ref, pitch):
    st = A.stance(cam, target, normal, posture, eye_over_floor, dist, side_m, side_ref, pitch)
    st["eye_height_m"] = round(float(eye_over_floor), 3)
    st["eye_world_y_m"] = round(float(cam.eye[1]), 3)
    return st


def to_arm(ctx, p):
    return ctx.arm.matrix_world.inverted() @ p


def dir_arm(ctx, d):
    return (ctx.arm.matrix_world.inverted().to_3x3() @ d).normalized()


def any_perp(a):
    t = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    return (t - a * t.dot(a)).normalized()


def work(kind, arm, skin, tool, its):
    """Round 3b: the work poses authored: tool where the game has it, each forearm set toward its exit pixel on the
    bottom edge (W3B), the hand turned about (and slid along) its handle until the wrist is inside V3, the stance set
    so the work point sits in the lower middle (STANCE3)."""
    fov = HT.WORLD_FOV
    S = STANCE3[kind]
    X = W3B[kind]
    if kind == "LockPick":
        d = HT.BACK_DOOR
        aim = d["keyway"] + np.array([0.0, S["aim_up"], 0.0])
        cam = HT.Cam.stand_look((d["keyway"][0] + S["side"], d["keyway"][2] + S["dist"]), S["eye"], aim)
        cam.feet_y = S["eye"] - HT.EYE
        ctx = A.start(arm, skin, cam, [tool])
        for k in getattr(tool, "hidden_parts", []):
            tool.objs[k].hide_render = True
        HT.set_items(its, HT.work_pose(tool, its, cam, progress=0.0), cam.blender())
        A.surface(ctx, [it.obj for it in its], ("STAND_BackDoor",))
        ctx.report["stance"] = stance3(cam, d["keyway"], d["normal"], "kneeling", S["eye"], S["dist"], S["side"], "none", None)
        p_it, w_it = its
        g = to_arm(ctx, A.marker_world(p_it, p_it.grip))
        ax = (to_arm(ctx, A.marker_world(p_it, p_it.tip)) - g).normalized()
        author(ctx, "_R", "pen", 4.0, g, ax, any_perp(ax), fov, X["_R"])
        rr = finish(ctx, "_R", "pen")
        rr["holds"] = "pick (Grip_R_HookShort), pen grip"
        wg = to_arm(ctx, A.marker_world(w_it, w_it.grip))
        bend = to_arm(ctx, A.marker_world(w_it, np.array([w_it.grip[0], w_it.grip[1], w_it.tip[2]])))
        leg = (bend - wg).normalized()
        into = dir_arm(ctx, HT.u2b_vec(-d["normal"]))
        push = (into.cross(leg)).normalized()
        author(ctx, "_L", "press", None, wg + (bend - wg) * 0.35, push, leg, fov, X["_L"], flip=True)
        rl = finish(ctx, "_L", "press", along=-into)
        rl["holds"] = "tension tool (Grip_L_BOK), index pad on the long leg, other fingers on the door"
        ctx.socket_items = {"_R": p_it, "_L": w_it}
        F.socket(ctx, "_R", g, ax, ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        F.socket(ctx, "_L", wg, leg, ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_R"], ctx.report["hands"]["_L"] = rr, rl
    elif kind == "Crowbar":
        A.CROWBAR_STAND.update(pitch=S["pitch"], out=S["out"], hinge=S["hinge"])
        cam = A.crowbar_cam()
        ctx = A.start(arm, skin, cam, [tool])
        HT.set_items(its, HT.work_pose(tool, its, cam, progress=0.0), cam.blender())
        A.surface(ctx, tool.meshes(), ("STAND_BackDoor",))
        it = its[0]
        tip = to_arm(ctx, A.marker_world(it, it.tip))
        gr = to_arm(ctx, A.marker_world(it, tool.marker_u("Grip_R")))
        bar = (tip - gr).normalized()
        dia = round(2.0 * A.radius_at(ctx.surf, gr + bar * 0.06), 1)
        # both fists on the far end of the bar, a hand's width apart, overhand; the nearer one to the end by screen side
        ends = {"_R": gr, "_L": gr + bar * 0.115}
        if A.screen_px(gr, fov)[0] < A.screen_px(gr + bar * 0.115, fov)[0]:
            ends = {"_L": gr, "_R": gr + bar * 0.115}
        ctx.socket_items = {"_R": it, "_L": it}
        for side in ("_R", "_L"):
            author(ctx, side, "power", dia, ends[side], bar, Vector((0, 0, 1)), fov, X[side], slides=(0.0, 0.02, -0.02), flip=True)
            rep = finish(ctx, side, "power")
            rep["holds"] = "crowbar far end, power grip, thumb wrapped"
            ctx.report["hands"][side] = rep
            F.socket(ctx, side, ends[side], bar, ctx.pose()["Hand" + side].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["work_transform"] = "the game's: HeldGearView.Model.Work at progress 0 (heldtools.work_pose)"
        ctx.report["stance"] = stance3(cam, HT.BACK_DOOR["gap"], HT.BACK_DOOR["normal"], "standing", HT.EYE,
                                       S["out"], S["hinge"], "hinge", -S["pitch"])
    elif kind == "Drill":
        p, n = HT.SAFE_POINT
        best = None
        for side_m in S["sides"]:
            HT.drill_rig(tool, p, n, 0.0)
            xo = HT.b2u_vec(tool.root.matrix_world.to_3x3() @ HT.u2b_vec([1, 0, 0]))
            xo = xo / np.linalg.norm(xo)
            eye = p + n * S["out"] + xo * side_m
            eye = np.array([eye[0], HT.EYE, eye[2]])
            cam = A.look_pitched(eye, p, S["pitch"])
            ctx = A.start(arm, skin, cam, [tool])
            kc = A.capstan_knob(ctx, tool)[0]
            kx = A.screen_px(to_arm(ctx, kc), fov)[0]
            c = abs(kx - 1250)
            if best is None or c < best[0]:
                best = (c, side_m, cam)
        _, side_m, cam = best
        ctx = A.start(arm, skin, cam, [tool])
        A.surface(ctx, tool.meshes(), ("STAND_Safe",))
        ctx.report["stance"] = stance3(cam, p, n, "standing", HT.EYE, S["out"], side_m, "capstan", -S["pitch"])
        root = tool.root.matrix_world
        kc, spoke, caxis, nsp = A.capstan_knob(ctx, tool)
        k = to_arm(ctx, kc)
        dia = round(2.0 * A.radius_at(ctx.surf, k), 1)
        author(ctx, "_R", "power", dia, k, dir_arm(ctx, spoke), dir_arm(ctx, caxis), fov, X["_R"], flip=True)
        rr = finish(ctx, "_R", "power")
        rr["holds"] = "capstan knob, power grip (palm on the knob, fingers wrapped)"
        zb = (root.to_3x3() @ HT.u2b_vec([0, 0, 1])).normalized()
        gl = to_arm(ctx, root @ HT.u2b_vec(tool.marker_u("Grip_L")))
        author(ctx, "_L", "hook", 30.0, gl, dir_arm(ctx, zb), dir_arm(ctx, root.to_3x3() @ HT.u2b_vec([0, 1, 0])), fov,
               X["_L"], slides=(0.0, 0.02, -0.02), flip=True)
        rl = finish(ctx, "_L", "hook")
        rl["holds"] = "carry bar, hook grip, resting on the drill"
        ctx.socket_items = {"_R": its[0], "_L": its[0]}
        F.socket(ctx, "_R", k, dir_arm(ctx, spoke), ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        F.socket(ctx, "_L", gl, dir_arm(ctx, zb), ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_R"], ctx.report["hands"]["_L"] = rr, rl
    else:
        p, n, rad = HT.PANE_POINT
        stand = p + n * S["dist"]
        well_floor = -1.40
        eye = np.array([stand[0], well_floor + S["eye"], stand[2]])
        cam = A.look_pitched(eye, p, S["pitch"])
        cam.feet_y = well_floor + S["eye"] - HT.EYE
        ctx = A.start(arm, skin, cam, [tool])
        prog = 0.25
        for pr in (0.25, 0.75):
            tool.reset()
            HT.cutter_rig(tool, p, n, rad, pr)
            if to_arm(ctx, tool.objs["Cutter_Head"].matrix_world.translation).x > 0:
                prog = pr
                break
        tool.reset()
        HT.cutter_rig(tool, p, n, rad, prog)
        tool.objs["Cutter_Disc"].hide_render = True
        bpy.context.view_layer.update()
        A.surface(ctx, [o for o in tool.meshes() if not o.name.startswith("Cutter_Disc")], ("STAND_Pane", "STAND_LightWell"))
        ctx.report["stance"] = stance3(cam, p, n, "kneeling", S["eye"], S["dist"], 0.0, "none", -S["pitch"])
        ctx.report["stance"]["note"] = "eye under the well grate: the grate is lifted"
        ctx.report["sweep_progress"] = prog
        root = tool.root.matrix_world
        ydir = (root.to_3x3() @ HT.u2b_vec([0, 1, 0])).normalized()
        head = tool.objs["Cutter_Head"]
        knob = head.matrix_world @ (tool.rest_world["Cutter_Head"].inverted() @ HT.u2b_vec(tool.marker_u("Grip_R")))
        boss = root @ HT.u2b_vec(tool.marker_u("Grip_L"))
        up_pane = (Vector((0, 0, 1)) - ydir * ydir.z).normalized()
        into = dir_arm(ctx, -ydir)
        author(ctx, "_L", "cup", 52.0, to_arm(ctx, boss), into, dir_arm(ctx, up_pane), fov, X["_L"])
        rl = finish(ctx, "_L", "cup", along=-into)
        rl["holds"] = "suction cup knob, palm pressing, fingers relaxed round it"
        author(ctx, "_R", "press", None, to_arm(ctx, knob), into, dir_arm(ctx, up_pane), fov, X["_R"])
        rr = finish(ctx, "_R", "press", along=-into)
        rr["holds"] = "cutter head: index on top of the knob pressing, guiding it round"
        ctx.socket_items = {"_R": its[0], "_L": its[0]}
        F.socket(ctx, "_R", to_arm(ctx, knob), -into, ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        F.socket(ctx, "_L", to_arm(ctx, boss), -into, ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_R"], ctx.report["hands"]["_L"] = rr, rl
    ctx.report["camera"] = A.cam_report(cam, fov)
    return ctx