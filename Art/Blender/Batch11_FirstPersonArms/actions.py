"""The grip actions (Batch11): one solver per action. Each returns a solved Ctx with the tools placed.

Cameras: rest views from a level eye (the held view is camera-relative; the body-fixed shoulder is then at 0.19 m to
the side and 0.23 m below the eye); work views from the stands of HeldGearCapture (lock pick 0.45 m off the keyway,
crowbar 0.45 m off the latch gap, both looking at the keyway) or, where those cannot be reached, the proposed stand.
"""

import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import armrig as AR
import fp as F
import grips as GR
import heldtools as HT
import poses as PO

FINGERS4 = ("Index", "Middle", "Ring", "Pinky")


REST_STAND = None        # (eye, forward) in the level for the rest views; None: the origin


def level_cam():
    if REST_STAND is not None:
        return HT.Cam(np.array(REST_STAND[0], float), np.array(REST_STAND[1], float))
    return HT.Cam(np.array([0.0, HT.EYE, 0.0]), np.array([0.0, 0.0, 1.0]))


def axis_at(objs, pt, radius=0.035, hint=None):
    """Principal axis of the tool's vertices within `radius` of pt (world), signed along `hint`."""
    P = []
    for o in objs:
        M = o.matrix_world
        for v in o.data.vertices:
            w = M @ v.co
            if (w - pt).length < radius:
                P.append(tuple(w))
    P = np.array(P)
    c = P.mean(0)
    u, s, vt = np.linalg.svd(P - c)
    a = Vector(tuple(vt[0]))
    if hint is not None and a.dot(hint) < 0:
        a = -a
    return a, Vector(tuple(c))


def radius_at(surf, pt_arm):
    loc, nor, idx, dist = surf.bvh.find_nearest(pt_arm)
    return dist * 1000.0


def to_arm(ctx, p_world):
    return ctx.arm.matrix_world.inverted() @ p_world


def dir_to_arm(ctx, d_world):
    return (ctx.arm.matrix_world.inverted().to_3x3() @ d_world).normalized()


def start(arm, skin, cam, tools_shown):
    ctx = F.Ctx(arm, skin, cam)
    arm.matrix_world = cam.blender()
    for t in tools_shown:
        t.show(True)
    bpy.context.view_layer.update()
    return ctx


def surface(ctx, objs):
    ctx.surf = GR.ToolSurface(objs, ctx.arm)


def marker_world(item, p_u):
    return item.obj.matrix_world @ HT.u2b_vec(p_u)


# ---------------------------------------------------------------------------------------------------- lock pick

def pen_grip(ctx, side, item, other_items=(), dorsal_hint=None):
    """The pick held like a pen: index pad and thumb pad on the handle at its grip, the middle finger under it."""
    PO.apply_shape(ctx.rots, side, "pen")
    keep, clav = F.hand_rest_with_shape(ctx, side)
    ip, iy, iz = F.finger_pad(ctx, side, "Index")
    tp, ty, tz = F.finger_pad(ctx, side, "Thumb")
    web = AR.hand_to_bind((-40.0, 78.0, -4.0), side)
    c = (ip + tp) * 0.5
    pen_dir = (c - web).normalized()
    up_rest = GR.hand_dir((0, 0, 1), side)
    for k, v in keep.items():
        ctx.rots[k] = v if v is not None else Quaternion()
    ctx.locs["Clavicle" + side] = clav if clav is not None else Vector()
    g_w = marker_world(item, item.grip)
    t_w = marker_world(item, item.tip)
    g = to_arm(ctx, g_w)
    d = (to_arm(ctx, t_w) - g).normalized()
    H, S = F.place(ctx, side, c, pen_dir, up_rest, g, d, dorsal_hint)
    rep = ctx.solve(side, H)
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side)
    fingers = {}
    for n, frac in (("Index", 0.55), ("Middle", 0.7)):
        st = tuple(a * frac for a in PO.SHAPES["pen"]["f"][n])
        ang, dd, s_ = fit.curl(ctx.rots, ctx.locs, n, start=st, spread=AR.mirror_spread(side, PO.SHAPES["pen"]["s"][n]))
        fingers[n] = dict(angles=[round(a, 1) for a in ang], touch_mm=[round(x, 2) for x in dd], state=s_)
    t = PO.SHAPES["pen"]["t"]
    ang, dd, s_ = fit.curl(ctx.rots, ctx.locs, "Thumb", start=(0.0, 0.0, 0.0), thumb=True,
                           spread=AR.mirror_spread(side, t[1]), rates=(0.7, 1.0, 1.0))
    fingers["Thumb"] = dict(angles=[round(a, 1) for a in ang], touch_mm=[round(x, 2) for x in dd], state=s_)
    rep["fingers"] = fingers
    pose = ctx.pose()
    back = pose["Hand" + side].to_3x3() @ Vector((0, 0, 1))
    F.socket(ctx, side, g, d, back)
    return rep


def tension_finger(ctx, side, item, push):
    """The index pad pressing the tension tool's long leg toward `push` (armature space), the others closed."""
    PO.apply_shape(ctx.rots, side, dict(f={"Index": (8, 14, 8), "Middle": (70, 85, 50), "Ring": (78, 90, 52),
                                           "Pinky": (82, 90, 52)}, s={}, t=(30, 20, 25, 20)))
    keep, clav = F.hand_rest_with_shape(ctx, side)
    ip, iy, iz = F.finger_pad(ctx, side, "Index", 0.6)
    for k, v in keep.items():
        ctx.rots[k] = v if v is not None else Quaternion()
    ctx.locs["Clavicle" + side] = clav if clav is not None else Vector()
    g = to_arm(ctx, marker_world(item, item.grip))
    bend = np.array([item.grip[0], item.grip[1], item.tip[2]])
    b = to_arm(ctx, marker_world(item, bend))
    leg = (b - g).normalized()
    H, S = F.place(ctx, side, ip, iy, iz, g - push * 0.0012, leg, -push)
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side)
    idx = ctx.skin.verts_of([f"Index_03{side}", f"Index_02{side}"])
    off = 0.0
    for _ in range(60):
        rep = ctx.solve(side, Matrix.Translation(-push * off / 1000.0) @ H)
        if fit.depth(ctx.rots, ctx.locs, idx).min() >= -GR.TOUCH_MM:
            break
        off += 0.25
    rep["pad_backoff_mm"] = off
    rep["pad_gap_mm"] = round(float(fit.depth(ctx.rots, ctx.locs, ctx.skin.verts_of([f"Index_03{side}"])).min()), 2)
    pose = ctx.pose()
    F.socket(ctx, side, g, (b - g), pose["Hand" + side].to_3x3() @ Vector((0, 0, 1)))
    return rep


def lockpick(arm, skin, tool, its, mode, rest_override=None):
    if mode == "rest":
        cam = level_cam()
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.rest_pose(tool, its, rest_override), cam.blender())
    else:
        # proposed stand: crouched 0.40 m off the door, looking at the keyway. Standing at the capture's 0.45 m the
        # wrist is 0.68 m from the shoulder (an arm reaches 0.565 m); standing at 0.30 m the view looks 65 degrees
        # down and the shoulders and upper arms fill the bottom of the frame (round 0 working views)
        d = HT.BACK_DOOR
        cam = HT.Cam.stand_look((d["keyway"][0], d["keyway"][2] + LOCK_STAND), HT.CROUCH_EYE, d["keyway"])
        cam.feet_y = HT.CROUCH_EYE - HT.EYE
        ctx = start(arm, skin, cam, [tool])
        ctx.report["stand"] = f"proposed: crouched (eye {HT.CROUCH_EYE} m) {LOCK_STAND} m off the door, looking at the keyway"
        HT.set_items(its, HT.work_pose(tool, its, cam), cam.blender())
    for k in getattr(tool, "hidden_parts", []):
        tool.objs[k].hide_render = True
    # the fingers close on the pick; at rest HeldGearView lays the tension tool along the same fingers, so it is
    # left out of the fit (its overlap with the hand is reported by the fit numbers)
    surface(ctx, [its[0].obj] if mode == "rest" else [it.obj for it in its])
    ctx.report["camera"] = cam_report(cam, HT.VIEW_FOV if mode == "rest" else HT.WORLD_FOV)
    hint = Vector((0.55, -0.1, 0.85)).normalized() if mode == "rest" else Vector((0.7, 0.3, 0.6)).normalized()
    ctx.report["hands"]["_R"] = pen_grip(ctx, "_R", its[0], dorsal_hint=hint)
    if mode == "rest":
        ctx.report["hands"]["_L"] = F.lower_hand(ctx, "_L", Vector((-0.22, 0.30, -0.34)))
        ctx.report["hands"]["_L"]["holds"] = "nothing (lowered, out of frame)"
    else:
        it = its[1]
        g = to_arm(ctx, marker_world(it, it.grip))
        bend = np.array([it.grip[0], it.grip[1], it.tip[2]])
        b = to_arm(ctx, marker_world(it, bend))
        leg = (b - g).normalized()
        into = dir_to_arm(ctx, HT.u2b_vec(-d["normal"]))
        push = -(into.cross(leg)).normalized()
        ctx.report["hands"]["_L"] = tension_finger(ctx, "_L", it, push)
    ctx.report["hands"]["_R"]["holds"] = "pick (Grip_R_HookShort), pen grip"
    if mode == "rest":
        ctx.report["hands"]["_R"]["holds"] += "; tension tool in the same fingers (HeldGearView rest)"
    else:
        ctx.report["hands"]["_L"]["holds"] = "tension tool (Grip_L_BOK), index pad on the long leg"
    return ctx


def cam_report(cam, fov):
    f = cam.R[:, 2]
    return {"eye_unity": [round(float(x), 4) for x in cam.eye], "forward_unity": [round(float(x), 4) for x in f],
            "pitch_deg": round(math.degrees(math.asin(max(-1, min(1, f[1])))), 1), "fov_v_deg": fov,
            "near_m": 0.02, "shoulder_cam_R": [round(float(x), 3) for x in cam.shoulder(1.0)]}


# ---------------------------------------------------------------------------------------------------- crowbar

WRIST = dict(flex=55.0, dev=25.0, roll=95.0)      # comfortable limits (deg): flexion/extension, deviation, forearm roll


def wrist_cost(rep):
    f, d, r = abs(rep["wrist_flexion_deg"]), abs(rep["wrist_deviation_deg"]), abs(rep["forearm_roll_deg"])
    c = (max(0.0, f - WRIST["flex"]) ** 2 + 3.0 * max(0.0, d - WRIST["dev"]) ** 2 + max(0.0, r - WRIST["roll"]) ** 2
         + 0.05 * f + 0.2 * d + 0.01 * r)
    return c + (0.0 if rep["reachable"] else 1e5)


def search_roll(ctx, side, axis, start, make_H, span=180, step=10, pref=0.4, probe=None):
    """The hand's free turn about `axis` (a round handle, a knob): every `step` degrees within +-span of `start`, the
    arm solved and the wrist scored (wrist_cost, plus `pref` per degree away from `start`, plus 60 per mm the probe
    vertices are inside the tool beyond 0.5 mm: in practice a constraint); returns the best direction and the table."""
    best, rows = None, []
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side) if probe is not None else None
    for a in range(-span, span + 1, step):
        if span == 180 and a == 180:
            continue
        h = (Matrix.Rotation(math.radians(a), 3, axis) @ start).normalized()
        rep = ctx.solve(side, make_H(h))
        c = wrist_cost(rep) + pref * abs(a)
        if fit is not None:
            c += 60.0 * max(0.0, -float(fit.depth(ctx.rots, ctx.locs, probe).min()) - 0.5)
        rows.append((a, round(c, 1), rep["wrist_flexion_deg"], rep["wrist_deviation_deg"], rep["forearm_roll_deg"]))
        if best is None or c < best[0]:
            best = (c, h, a)
    return best[1], best[2], rows


def fist_on(ctx, side, pt, axis, dorsal_hint, radius_mm, shape="fist", thumb=True, slide_mm=0.0, ch=None, span=180,
            pref=0.4):
    ch = ch or F.CH_POWER
    g = list(ch["g"])
    g[2] -= radius_mm
    rp = AR.hand_to_bind(tuple(g), side)
    rd, rz = GR.hand_dir(ch["d"], side), GR.hand_dir(F.HAND_Z, side)
    PO.apply_shape(ctx.rots, side, "flat")
    # the probe: palm and every finger segment, flat (a flat finger inside the tool cannot close round the handle)
    probe = ctx.skin.verts_of([f"Hand{side}"] + [f"{n}_0{k}{side}" for n in FINGERS4 + ("Thumb",) for k in (1, 2, 3)])
    hint0 = (dorsal_hint - axis * dorsal_hint.dot(axis)).normalized()
    dorsal_hint, turned, rows = search_roll(ctx, side, axis.normalized(), hint0,
                                            lambda h: F.place(ctx, side, rp, rd, rz, pt, axis, h)[0],
                                            span=span, pref=pref, probe=probe)
    rep, fit = F.hold_channel(ctx, side, ch, radius_mm, pt, axis, dorsal_hint, slide_mm)
    rep["roll_search_deg"] = turned
    rep["roll_table"] = rows
    PO.apply_shape(ctx.rots, side, "relaxed")
    th = dict(start=(10, 10, 10), spread=25.0, maxes=(50, 60, 70)) if thumb else None
    rep["fingers"] = F.close_fingers(ctx, side, fit, FINGERS4, start_frac=0.3, thumb=th)
    return rep


def crowbar(arm, skin, tool, its, mode, rest_override=None):
    it = its[0]
    if mode == "rest":
        cam = level_cam()
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.rest_pose(tool, its, rest_override), cam.blender())
    else:
        # the capture's stand (standing, 0.45 m off the latch gap) puts the bar's end 0.5 m to one side and out of
        # reach; the stand is searched instead (crowbar_stand) and reported
        cam, why = crowbar_stand(tool, its)
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.work_pose(tool, its, cam), cam.blender())
        ctx.report["stand"] = why
    surface(ctx, tool.meshes())
    ctx.report["camera"] = cam_report(cam, HT.VIEW_FOV if mode == "rest" else HT.WORLD_FOV)
    tip = to_arm(ctx, marker_world(it, it.tip))
    gl = to_arm(ctx, marker_world(it, tool.marker_u("Grip_L")))
    gr = to_arm(ctx, marker_world(it, tool.marker_u("Grip_R")))
    bar = (tip - gr).normalized()
    r = radius_at(ctx.surf, gl)
    if mode == "rest":
        ctx.report["hands"]["_R"] = fist_on(ctx, "_R", gl, -bar, Vector((0.8, 0.3, 0.2)), r)
        ctx.report["hands"]["_R"]["holds"] = "crowbar at the balance point (Grip_L), fist, thumb toward the claw"
        F.socket(ctx, "_R", gl, bar, ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_L"] = F.lower_hand(ctx, "_L", Vector((-0.22, 0.30, -0.34)))
        ctx.report["hands"]["_L"]["holds"] = "nothing (lowered, out of frame)"
    else:
        # the bar runs to the frame side of the door: the hand on that side takes the end (Grip_R), the other the
        # mid shank (Grip_L), both thumbs toward the chisel, knuckles up
        end_side = "_R" if gr.x > 0 else "_L"
        mid_side = "_L" if end_side == "_R" else "_R"
        up = Vector((0, 0, 1))
        for side, pt, mk in ((end_side, gr, "Grip_R"), (mid_side, gl, "Grip_L")):
            sx = 1.0 if side == "_R" else -1.0
            ctx.report["hands"][side] = fist_on(ctx, side, pt, bar, (up * 0.8 + Vector((0.3 * sx, -0.3, 0))).normalized(), r)
            ctx.report["hands"][side]["holds"] = f"crowbar {'end' if mk == 'Grip_R' else 'mid shank'} ({mk}), fist, thumb toward the chisel"
            F.socket(ctx, side, pt, bar, ctx.pose()["Hand" + side].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["sockets"] = {f"Grip{end_side}_Socket": "Grip_R", f"Grip{mid_side}_Socket": "Grip_L"}
    return ctx


def _frame_ok(cam, pts, fov=HT.WORLD_FOV, aspect=16.0 / 9.0, margin=0.82):
    """All points in front of the camera and inside `margin` of the frame; returns the normalised screen points."""
    ty = math.tan(math.radians(fov) / 2)
    out = []
    for p in pts:
        q = cam.to_cam(p)
        if q[2] < 0.12:
            return None
        sx, sy = q[0] / (q[2] * ty * aspect), q[1] / (q[2] * ty)
        if abs(sx) > margin or abs(sy) > margin:
            return None
        out.append(np.array([sx, sy]))
    return out


def crowbar_stand(tool, its):
    """The crowbar's work stand: the bar is where HeldGearView puts it (camera-independent unless the reach clamp acts);
    over a grid of feet positions, both eye heights and three aim points, keep the stands where each shoulder reaches
    its grip with 3 cm to spare, the hands do not cross and the chisel, the claw and both hands are in the 75 degree
    frame; prefer standing, then the longest bar on screen."""
    d = HT.BACK_DOOR
    cam0 = HT.Cam.stand_look((d["gap"][0], d["gap"][2] + 0.45), HT.EYE, d["keyway"])
    R0, t0 = HT.work_pose(tool, its, cam0)[0]

    def w(p_u):
        return cam0.R @ (R0 @ np.asarray(p_u, float) + t0) + cam0.eye

    gR, gL = w(tool.marker_u("Grip_R")), w(tool.marker_u("Grip_L"))
    tip, claw = w(its[0].tip), w(tool.marker_u("Use_Point_Claw"))
    reach = 0.565 - 0.03
    best = None
    n = d["normal"]
    for eye_h, stance in ((HT.EYE, "standing"), (HT.CROUCH_EYE, "crouched")):
        for fx in np.arange(-0.9, 0.91, 0.05):
            for fz in np.arange(0.30, 0.95, 0.05):
                feet = np.array([d["gap"][0] + fx, 0.0, d["gap"][2]]) + n * fz
                for aim_k in (0.0, 0.35, 0.7):
                    aim = tip * (1 - aim_k) + (gR + gL) * 0.5 * aim_k
                    cam = HT.Cam.stand_look((feet[0], feet[2]), eye_h, aim)
                    cam.feet_y = eye_h - HT.EYE
                    sR = cam.R @ cam.shoulder(1.0) + cam.eye
                    sL = cam.R @ cam.shoulder(-1.0) + cam.eye
                    dR, dL = np.linalg.norm(gR - sR), np.linalg.norm(gL - sL)
                    if dR > reach or dL > reach or dR < 0.28 or dL < 0.28:
                        continue
                    # the nearer hand as far from the eye as the reach allows: close in, the end hand's forearm filled
                    # the middle of the frame (round 1 first render)
                    near = min(np.linalg.norm(gR - cam.eye), np.linalg.norm(gL - cam.eye))
                    scr = _frame_ok(cam, [tip, claw, gR, gL])
                    if scr is None or scr[2][0] < scr[3][0] + 0.08:
                        continue
                    score = (1.0 if stance == "standing" else 0.0) + np.linalg.norm(scr[0] - scr[2]) \
                        + 0.5 * min(reach - dR, reach - dL) + 4.0 * near
                    if best is None or score > best[0]:
                        best = (score, cam, stance, fx, fz, aim_k, dR, dL, near)
    if best is None:
        raise RuntimeError("no crowbar stand found")
    score, cam, stance, fx, fz, aim_k, dR, dL, near = best
    why = (f"searched: {stance} (eye {cam.eye[1]:.2f} m), feet {fz:.2f} m out from the door and {abs(fx):.2f} m to the "
           f"{'frame' if fx * HT.door_side()[0] > 0 else 'keyway'} side of the latch gap, looking {aim_k:.2f} of the way "
           f"from the chisel to the hands, nearer hand {near:.2f} m from the eye; shoulder to grip R {dR:.3f} m, L {dL:.3f} m (arm 0.565 m)")
    return cam, why


# ---------------------------------------------------------------------------------------------------- drill

LOCK_STAND = 0.40


def drill(arm, skin, tool, its, mode, rest_override=None, work_stand=0.68):
    it = its[0]
    if mode == "rest":
        cam = level_cam()
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.rest_pose(tool, its, rest_override), cam.blender())
    else:
        # standing 0.68 m off the safe door, looking at the middle of the drill (0.22 m out, 0.06 m under the drill
        # point): the drill stands 0.45 m out of the door, so from 0.62 m looking at the drill point its carry handle
        # and the left hand were under the frame's bottom edge (round 0 working views)
        p, n = HT.SAFE_POINT
        stand = p + n * work_stand
        aim = p + n * 0.22 - np.array([0.0, 0.06, 0.0])
        cam = HT.Cam.stand_look((stand[0], stand[2]), HT.EYE, aim)
        ctx = start(arm, skin, cam, [tool])
        HT.drill_rig(tool, p, n, 0.5)
        ctx.report["stand"] = f"standing {work_stand} m off the safe door, looking at the middle of the drill"
    surface(ctx, tool.meshes())
    ctx.report["camera"] = cam_report(cam, HT.VIEW_FOV if mode == "rest" else HT.WORLD_FOV)
    root = tool.root.matrix_world
    fwd = (root.to_3x3() @ HT.u2b_vec([0, 0, 1])).normalized()
    upd = (root.to_3x3() @ HT.u2b_vec([0, 1, 0])).normalized()
    gl_w = root @ HT.u2b_vec(tool.marker_u("Grip_L"))
    gl = to_arm(ctx, gl_w)              # the carry handle: a 20 mm bar along the drill's z, Grip_L on its axis
    axa = dir_to_arm(ctx, fwd)
    r = radius_at(ctx.surf, gl)
    ctx.report["hands"]["notes"] = f"carry handle radius {r:.1f} mm at its centre"
    if mode == "rest":
        # fingers over the handle toward the drill's -x side: the capstan spokes stand on its +x side
        ctx.report["hands"]["_R"] = fist_on(ctx, "_R", gl, -axa, dir_to_arm(ctx, upd), r, ch=F.CH_HOOK, thumb=True)
        ctx.report["hands"]["_R"]["holds"] = "carry handle (Grip_L), hook grip from the side away from the capstan, the drill hanging"
        F.socket(ctx, "_R", gl, axa, ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_L"] = F.lower_hand(ctx, "_L", Vector((-0.22, 0.30, -0.34)))
        ctx.report["hands"]["_L"]["holds"] = "nothing (lowered, out of frame)"
    else:
        # left on the carry handle (vertical on the door), right on a feed spoke
        # the carry handle cannot be gripped here: its bar is 54 mm long between the corner radii with a 25 mm gap
        # over the column, and from the left shoulder every turn of a fist or hook grip round it (36 tried) put flat
        # fingers 40 mm into the column. The left hand steadies the drill instead, as an operator does while the other
        # hand turns the capstan: the palm on the column's outer (-x) face, the fingers over its upper edge
        xo = (root.to_3x3() @ HT.u2b_vec([1, 0, 0])).normalized()
        zo = (root.to_3x3() @ HT.u2b_vec([0, 0, 1])).normalized()
        steady = root @ HT.u2b_vec([-0.056, 0.335, -0.095])
        ctx.report["hands"]["_L"] = palm_press(ctx, "_L", to_arm(ctx, steady), dir_to_arm(ctx, -xo), dir_to_arm(ctx, zo),
                                               span=50)
        ctx.report["hands"]["_L"]["holds"] = ("drill column (not the carry handle): palm on its outer face, fingers over "
                                             "its upper edge, steadying the drill")
        F.socket(ctx, "_L", gl, axa, ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        cap = tool.objs["Drill_Feed_Handles"]
        hub = cap.matrix_world.translation
        caxis = (root.to_3x3() @ HT.u2b_vec([1, 0, 0])).normalized()
        # spoke ends: the farthest vertices of the capstan from its axis, clustered by angle
        best = None
        M = cap.matrix_world
        pts = [M @ v.co for v in cap.data.vertices]
        far = max(((p - hub) - caxis * (p - hub).dot(caxis)).length for p in pts)
        knobs = []
        for p in pts:
            q = (p - hub) - caxis * (p - hub).dot(caxis)
            if q.length > far - 0.012:
                knobs.append(p)
        groups = []
        for p in knobs:
            for g in groups:
                if (g[0] - p).length < 0.03:
                    g.append(p)
                    break
            else:
                groups.append([p])
        cams = ctx.arm.matrix_world
        sh = cams @ ctx.shoulder("_R")
        centres = [sum(g, Vector()) / len(g) for g in groups]
        knob = min(centres, key=lambda c: (c - sh).length)
        spoke = ((knob - hub) - caxis * (knob - hub).dot(caxis)).normalized()
        # a fist round the spoke just inside its knob, the hand turned about the spoke for the most natural wrist
        # (the palm on the knob's end bent the wrist 77 degrees)
        grip = knob - spoke * 0.024
        kr = radius_at(ctx.surf, to_arm(ctx, grip))
        ctx.report["hands"]["notes"] += f"; {len(groups)} capstan spokes, spoke radius at the grip {kr:.1f} mm"
        ctx.report["hands"]["_R"] = fist_on(ctx, "_R", to_arm(ctx, grip), dir_to_arm(ctx, -spoke),
                                            dir_to_arm(ctx, caxis), kr)
        ctx.report["hands"]["_R"]["holds"] = "feed spoke (the one nearest the shoulder), fist round it under the knob"
        F.socket(ctx, "_R", to_arm(ctx, grip), dir_to_arm(ctx, spoke), ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["camera"]["stand_m_from_door"] = work_stand
    return ctx


# ---------------------------------------------------------------------------------------------------- cutter

def palm_press(ctx, side, pt, normal, fingers_dir, names=FINGERS4, maxes=None, span=180, pref=0.2):
    """Palm centre on a knob or boss, the palm facing `-normal`, fingers toward fingers_dir, then the fingers close."""
    PO.apply_shape(ctx.rots, side, "relaxed")
    rp = AR.hand_to_bind((-6.0, 55.0, -19.0), side)
    hy, hz = GR.hand_dir((0, 1, 0), side), GR.hand_dir((0, 0, 1), side)
    fd0 = (fingers_dir - normal * fingers_dir.dot(normal)).normalized()
    fingers_dir, turned, rows = search_roll(ctx, side, normal.normalized(), fd0,
                                            lambda fd: F.place(ctx, side, rp, hy, hz, pt, fd, normal)[0],
                                            span=span, pref=pref)
    H, S = F.place(ctx, side, rp, hy, hz, pt, fingers_dir, normal)
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side)
    palm = ctx.skin.verts_of([f"Hand{side}"])
    off = 0.0
    for _ in range(100):
        rep = ctx.solve(side, Matrix.Translation(normal * off / 1000.0) @ H)
        if fit.depth(ctx.rots, ctx.locs, palm).min() >= -GR.TOUCH_MM:
            break
        off += 0.5
    rep["palm_backoff_mm"] = off
    rep["roll_search_deg"] = turned
    rep["fingers"] = F.close_fingers(ctx, side, fit, names, start_frac=0.2, maxes=maxes,
                                     thumb=dict(start=(10, 10, 10), spread=20.0, maxes=(45, 50, 60)))
    return rep


def cutter(arm, skin, tool, its, mode, rest_override=None, work_stand=0.40):
    it = its[0]
    if mode == "rest":
        cam = level_cam()
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.rest_pose(tool, its, rest_override), cam.blender())
    else:
        p, n, rad = HT.PANE_POINT
        stand = p + n * work_stand
        well_floor = -1.40         # Batch08 STAND_LightWell pit floor (Unity y): crouched in the well
        cam = HT.Cam.stand_look((stand[0], stand[2]), well_floor + HT.CROUCH_EYE, p)
        cam.feet_y = well_floor + HT.CROUCH_EYE - HT.EYE
        ctx = start(arm, skin, cam, [tool])
        # the sweep frame: the head a quarter turn round, on the right of the cup (the right hand's side); at half a
        # turn it is under the cup and the right arm crossed under the left (round 0 working views)
        prog = None
        for pr in (0.25, 0.75):
            tool.reset()
            HT.cutter_rig(tool, p, n, rad, pr)
            k = to_arm(ctx, tool.objs["Cutter_Head"].matrix_world.translation)
            if k.x > 0:
                prog = pr
                break
        tool.reset()
        HT.cutter_rig(tool, p, n, rad, prog if prog is not None else 0.25)
        ctx.report["sweep_progress"] = prog
        ctx.report["stand"] = f"crouched in the light well, {work_stand} m off the pane, looking at the cup"
    tool.objs["Cutter_Disc"].hide_render = True
    surface(ctx, [o for o in tool.meshes() if not o.name.startswith("Cutter_Disc")])
    ctx.report["camera"] = cam_report(cam, HT.VIEW_FOV if mode == "rest" else HT.WORLD_FOV)
    root = tool.root.matrix_world
    ydir = (root.to_3x3() @ HT.u2b_vec([0, 1, 0])).normalized()
    zdir = (root.to_3x3() @ HT.u2b_vec([0, 0, 1])).normalized()
    cup = root.translation.copy()
    if mode == "rest":
        # the rod's axis at z 0.175 (HeldGearView.RodGrip's station): centre of the arm's vertices in that slice
        inv = root.inverted()
        sl = []
        for arm_o in tool.meshes():
            for v in arm_o.data.vertices:
                w = arm_o.matrix_world @ v.co
                u = HT.b2u_vec(inv @ w)
                if 0.14 < u[2] < 0.215:          # only the rod lies behind the head (its end rings carry the vertices)
                    sl.append(u)
        sl = np.array(sl)
        ctx.report["rod_slice_vertices"] = len(sl)
        if len(sl) == 0:
            allu = np.array([HT.b2u_vec(inv @ (o.matrix_world @ v.co)) for o in tool.meshes() for v in o.data.vertices])
            raise RuntimeError(f"no rod vertices; meshes {[o.name for o in tool.meshes()]} u range {allu.min(0)} {allu.max(0)}")
        rod_u = np.array([0.5 * (sl[:, 0].min() + sl[:, 0].max()), 0.5 * (sl[:, 1].min() + sl[:, 1].max()), HT.ROD_GRIP[2]])
        ctx.report["proposed_marker_Grip_Carry_unity_local"] = [round(float(x), 4) for x in rod_u]
        ctx.report["rod_section_mm"] = [round(float(sl[:, 0].max() - sl[:, 0].min()) * 1000, 1),
                                         round(float(sl[:, 1].max() - sl[:, 1].min()) * 1000, 1)]
        rod_w = root @ HT.u2b_vec(rod_u)
        g = to_arm(ctx, rod_w)
        r = radius_at(ctx.surf, g)
        ctx.report["hands"]["notes"] = f"rod radius {r:.1f} mm at the proposed Grip_Carry"
        # rod pinch: the rod between the thumb pad and the index and middle pads, like a pen pointing the cup forward,
        # the hand coming in from the lower right under the tool (a fist round it hid the tool: round 0 working view)
        rod_item = HT.Item(tool.root, rod_u, rod_u + np.array([0.0, 0.0, -0.1]), np.eye(3))
        ctx.report["hands"]["_R"] = pen_grip(ctx, "_R", rod_item, dorsal_hint=Vector((0.75, -0.2, 0.6)).normalized())
        ctx.report["hands"]["_R"]["holds"] = "rod behind the head (proposed Grip_Carry), rod pinch: thumb and two finger pads, cup forward"
        # carried one-handed by the rod (as HeldGearView holds it); the left hand under the cup crossed the view
        # end-on as a sleeve stump (round 1 working view), so it stays lowered until the work
        ctx.report["hands"]["_L"] = F.lower_hand(ctx, "_L", Vector((-0.22, 0.30, -0.34)))
        ctx.report["hands"]["_L"]["holds"] = "nothing (lowered, out of frame)"
    else:
        head = tool.objs["Cutter_Head"]
        knob = head.matrix_world @ (tool.rest_world["Cutter_Head"].inverted() @ HT.u2b_vec(tool.marker_u("Grip_R")))
        ctx.report["hands"]["_R"] = palm_press(ctx, "_R", to_arm(ctx, knob), dir_to_arm(ctx, ydir),
                                               dir_to_arm(ctx, (cup - knob - ydir * (cup - knob).dot(ydir)).normalized()))
        ctx.report["hands"]["_R"]["holds"] = "mushroom knob (Grip_R, moves with the head), palm on top, sweeping the head round"
        F.socket(ctx, "_R", to_arm(ctx, knob), dir_to_arm(ctx, -ydir), ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        # left: the palm flat on the glass beside the cup, on the side away from the head, the fingers over the cup's
        # skirt pressing it down (the boss carries the arm's pivot, so a hand on top of it would stop the sweep)
        head_dir = (tool.objs["Cutter_Head"].matrix_world.translation - cup)
        head_dir = (head_dir - ydir * head_dir.dot(ydir)).normalized()
        palm_pt = cup - head_dir * 0.075 + ydir * 0.004
        # finger flexion capped: the glass is not part of the fitted surface, so a free finger must not curl into it
        ctx.report["hands"]["_L"] = palm_press(ctx, "_L", to_arm(ctx, palm_pt), dir_to_arm(ctx, ydir),
                                               dir_to_arm(ctx, head_dir), maxes=(22.0, 30.0, 18.0),
                                               span=60)
        ctx.report["hands"]["_L"]["holds"] = "suction cup: palm on the glass beside it, fingers over its skirt, holding the pivot down"
        boss = root @ HT.u2b_vec(tool.marker_u("Grip_L"))
        F.socket(ctx, "_L", to_arm(ctx, boss), dir_to_arm(ctx, -ydir), ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["camera"]["stand_m_from_pane"] = work_stand
    return ctx


def empty(arm, skin):
    cam = level_cam()
    ctx = start(arm, skin, cam, [])
    ctx.report["camera"] = cam_report(cam, HT.VIEW_FOV)
    for side, x in (("_R", 0.20), ("_L", -0.20)):
        ctx.report["hands"][side] = F.lower_hand(ctx, side, Vector((x, 0.32, -0.30)))
        ctx.report["hands"][side]["holds"] = "nothing"
    return ctx
