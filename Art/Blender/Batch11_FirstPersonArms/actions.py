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
# round 2: a free hand hangs (arm nearly straight, elbow down at the side), out of every frame
LOWERED_L = Vector((-0.24, 0.12, -0.72))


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


OBSTACLES = {}           # stand-in objects by name (STAND_BackDoor, STAND_Safe, ...), set by the build stage


def surface(ctx, objs, obstacles=()):
    """The fitted surface: the tool's meshes plus the stand-ins it works on (round 2: a hand must not grip the door
    frame or sink into the glass either)."""
    obs = [OBSTACLES[k] for k in obstacles if k in OBSTACLES]
    ctx.obstacles = obs
    ctx.surf = GR.ToolSurface(list(objs) + obs, ctx.arm)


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
    # round 2: the hand turns about the pick's axis for a natural wrist and forearm inside the joint limits. Session 2:
    # the pick may also lie at a slightly different angle in the hand (a pen is not held at one fixed angle: up to 20
    # degrees in the palm plane, 10 across it, about the pads); the smallest change that keeps every joint inside its
    # range wins (LockPick_Rest needed 83 degrees of pronation at the one fixed angle)
    h0 = (dorsal_hint - d * dorsal_hint.dot(d)).normalized()
    side_ax = up_rest.cross(pen_dir).normalized()
    best_pen = None
    for yaw, pitch in ((0, 0), (10, 0), (-10, 0), (0, 10), (0, -10), (10, 10), (-10, 10), (10, -10), (-10, -10),
                       (20, 0), (-20, 0), (20, 10), (-20, 10), (20, -10), (-20, -10)):
        pd = (Matrix.Rotation(math.radians(yaw), 3, up_rest) @ Matrix.Rotation(math.radians(pitch), 3, side_ax)
              @ pen_dir).normalized()
        hint, turned, rows = search_roll(ctx, side, d, h0, lambda h: F.place(ctx, side, c, pd, up_rest, g, d, h)[0],
                                         span=180, step=10, pref=0.1)
        rep = ctx.solve(side, F.place(ctx, side, c, pd, up_rest, g, d, hint)[0])
        over = rep["wrist_over_limit_deg"] + rep["elbow_placement_excess_cm"]
        cost = wrist_cost(rep) + 2.0 * (abs(yaw) + abs(pitch))
        if best_pen is None or (over, cost) < best_pen[0]:
            best_pen = ((over, cost), pd, hint, turned, yaw, pitch)
        if over == 0.0:
            break
    _, pen_dir, dorsal_hint, turned, yaw, pitch = best_pen
    H, S = F.place(ctx, side, c, pen_dir, up_rest, g, d, dorsal_hint)
    rep = ctx.solve(side, H)
    rep["roll_search_deg"] = turned
    rep["pen_angle_in_hand_deg"] = {"palm_plane": yaw, "across": pitch}
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side)
    fingers = {}
    for n, frac in (("Index", 0.55), ("Middle", 0.7)):
        st = tuple(a * frac for a in PO.SHAPES["pen"]["f"][n])
        # session 2: closing no further than 1.3 times the pen shape: a finger that misses the handle stays in the pen
        # shape instead of closing into a fist (round 2's lock pick rest ended as a fist round the pick)
        mx = tuple(min(lim, 1.3 * a) for a, lim in zip(PO.SHAPES["pen"]["f"][n], (90.0, 105.0, 80.0)))
        ang, dd, s_ = fit.curl(ctx.rots, ctx.locs, n, start=st, maxes=mx,
                               spread=AR.mirror_spread(side, PO.SHAPES["pen"]["s"][n]))
        fingers[n] = dict(angles=[round(a, 1) for a in ang], touch_mm=[round(x, 2) for x in dd], state=s_)
    # round 2: the thumb pad onto the handle opposite the index pad, solved over its opposition roll (fp.thumb_contact)
    fingers["Thumb"] = F.thumb_contact(ctx, side, fit, start=(0.0, 0.0, 0.0), spreads=(-15.0, 0.0, 15.0),
                                       rolls=(30.0, 45.0, 60.0))
    rep["fingers"] = fingers
    pose = ctx.pose()
    back = pose["Hand" + side].to_3x3() @ Vector((0, 0, 1))
    F.socket(ctx, side, g, d, back)
    return rep


LOOSE = dict(f={"Index": (8, 14, 8), "Middle": (35, 45, 22), "Ring": (40, 50, 24), "Pinky": (45, 55, 26)}, s={},
             t=(10, 25, 5, 5))


def tension_finger(ctx, side, item, push):
    """Round 2: the index pad on the tension tool's long leg pressing toward `push` (armature space); the hand free to
    turn about the pad's normal (search_roll, the wrist within the hard limits, the door in the fitted surface) so the
    forearm comes in from the side; the other fingers loosely curled, closing only until they touch."""
    PO.apply_shape(ctx.rots, side, LOOSE)
    keep, clav = F.hand_rest_with_shape(ctx, side)
    ip, iy, iz = F.finger_pad(ctx, side, "Index", 0.6)
    for k, v in keep.items():
        ctx.rots[k] = v if v is not None else Quaternion()
    ctx.locs["Clavicle" + side] = clav if clav is not None else Vector()
    g = to_arm(ctx, marker_world(item, item.grip))
    bend = np.array([item.grip[0], item.grip[1], item.tip[2]])
    b = to_arm(ctx, marker_world(item, bend))
    leg = (b - g).normalized()
    tgt = g - push * 0.0012
    probe = ctx.skin.verts_of([f"Hand{side}"] + [f"{n}_0{k}{side}" for n in ("Middle", "Ring", "Pinky", "Thumb")
                                                 for k in (1, 2, 3)])
    leg_dir, turned, rows = search_roll(ctx, side, push.normalized(), leg,
                                        lambda dv: F.place(ctx, side, ip, iy, iz, tgt, dv, -push)[0],
                                        span=180, step=10, pref=0.3, probe=probe)
    H, S = F.place(ctx, side, ip, iy, iz, tgt, leg_dir, -push)
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side)
    idx = ctx.skin.verts_of([f"Index_03{side}", f"Index_02{side}"])
    off = 0.0
    for _ in range(60):
        rep = ctx.solve(side, Matrix.Translation(-push * off / 1000.0) @ H)
        if fit.depth(ctx.rots, ctx.locs, idx).min() >= -GR.TOUCH_MM:
            break
        off += 0.25
    rep["pad_backoff_mm"] = off
    rep["roll_search_deg"] = turned
    rep["pad_gap_mm"] = round(float(fit.depth(ctx.rots, ctx.locs, ctx.skin.verts_of([f"Index_03{side}"])).min()), 2)
    fingers = {}
    for n in ("Middle", "Ring", "Pinky"):
        ang, dd, s_ = fit.curl(ctx.rots, ctx.locs, n, start=(0.0, 0.0, 0.0), maxes=LOOSE["f"][n])
        fingers[n] = dict(angles=[round(a, 1) for a in ang], touch_mm=[round(x, 2) for x in dd], state=s_)
    th = fit.depth(ctx.rots, ctx.locs, ctx.skin.verts_of([f"Thumb_0{k}{side}" for k in (1, 2, 3)])).min()
    if th < -GR.TOUCH_MM:
        ang, dd, s_ = F.clear_thumb(ctx, side, fit)
        fingers["Thumb"] = dict(angles=ang, touch_mm=[round(x, 2) for x in dd], state=s_)
    rep["fingers"] = fingers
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
        cam = HT.Cam.stand_look((d["keyway"][0], d["keyway"][2] + LOCK_STAND), LOCK_EYE, d["keyway"])
        cam.feet_y = LOCK_EYE - HT.EYE
        ctx = start(arm, skin, cam, [tool])
        ctx.report["stand"] = f"crouched (eye {LOCK_EYE} m) {LOCK_STAND} m off the door, looking at the keyway (contract 3)"
        HT.set_items(its, HT.work_pose(tool, its, cam), cam.blender())
    for k in getattr(tool, "hidden_parts", []):
        tool.objs[k].hide_render = True
    ctx.socket_items = {"_R": its[0], "_L": its[1]}
    # the fingers close on the pick; at rest HeldGearView lays the tension tool along the same fingers, so it is
    # left out of the fit (its overlap with the hand is reported by the fit numbers)
    surface(ctx, [its[0].obj] if mode == "rest" else [it.obj for it in its], () if mode == "rest" else ("STAND_BackDoor",))
    if mode == "work":
        ctx.report["stance"] = stance(cam, HT.BACK_DOOR["keyway"], HT.BACK_DOOR["normal"], "crouched", LOCK_EYE, LOCK_STAND,
                                      0.0, "none", None)
    ctx.report["camera"] = cam_report(cam, HT.VIEW_FOV if mode == "rest" else HT.WORLD_FOV)
    hint = Vector((0.55, -0.1, 0.85)).normalized() if mode == "rest" else Vector((0.7, 0.3, 0.6)).normalized()
    ctx.report["hands"]["_R"] = pen_grip(ctx, "_R", its[0], dorsal_hint=hint)
    if mode == "rest":
        ctx.report["hands"]["_L"] = F.lower_hand(ctx, "_L", LOWERED_L)
        ctx.report["hands"]["_L"]["holds"] = "nothing (lowered, out of frame)"
    else:
        it = its[1]
        g = to_arm(ctx, marker_world(it, it.grip))
        bend = np.array([it.grip[0], it.grip[1], it.tip[2]])
        b = to_arm(ctx, marker_world(it, bend))
        leg = (b - g).normalized()
        into = dir_to_arm(ctx, HT.u2b_vec(-d["normal"]))
        push = -(into.cross(leg)).normalized()
        # round 2: the pad may press the leg from either side (the plug turns the other way); the side whose hand
        # stays inside the joint limits with the least strain is kept
        best = None
        for sgn in (1.0, -1.0):
            keep_r, keep_l = dict(ctx.rots), dict(ctx.locs)
            rep_l = tension_finger(ctx, "_L", it, push * sgn)
            c = wrist_cost(rep_l)
            if best is None or c < best[0]:
                best = (c, sgn, rep_l, dict(ctx.rots), dict(ctx.locs))
            ctx.rots, ctx.locs = keep_r, keep_l
        c, sgn, rep_l, r_, l_ = best
        ctx.rots, ctx.locs = r_, l_
        rep_l["press_side"] = "as HeldGearView" if sgn > 0 else "reversed (plug turned the other way)"
        ctx.report["hands"]["_L"] = rep_l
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
    # session 2: plus 0.3 per degree the elbow is swung off its natural line (down, a little out and back): Jayme's
    # round 1 verdict was arms bent at impossible angles, and a swung elbow is how the solver bought a straight wrist
    c += 0.3 * abs(rep.get("elbow_swing_deg", 0.0)) + 2.0 * (rep.get("elbow_wide_cm", 0.0) + rep.get("elbow_high_cm", 0.0))
    return (c + (0.0 if rep["reachable"] else 1e5) + 1e4 * rep.get("wrist_over_limit_deg", 0.0)
            + 1e5 * rep.get("elbow_placement_excess_cm", 0.0))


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
    probe = ctx.skin.verts_of([f"Hand{side}", f"LowerArmTwist{side}", f"LowerArm{side}"] +
                              [f"{n}_0{k}{side}" for n in FINGERS4 + ("Thumb",) for k in (1, 2, 3)])
    hint0 = (dorsal_hint - axis * dorsal_hint.dot(axis)).normalized()
    dorsal_hint, turned, rows = search_roll(ctx, side, axis.normalized(), hint0,
                                            lambda h: F.place(ctx, side, rp, rd, rz, pt, axis, h)[0],
                                            span=span, pref=pref, probe=probe)
    rep, fit = F.hold_channel(ctx, side, ch, radius_mm, pt, axis, dorsal_hint, slide_mm)
    rep["roll_search_deg"] = turned
    rep["roll_table"] = rows
    PO.apply_shape(ctx.rots, side, "relaxed")
    th = dict(start=(10, 10, 10), spread=25.0, maxes=(50, 55, 80)) if thumb else None
    rep["fingers"] = F.close_fingers(ctx, side, fit, FINGERS4, start_frac=0.3, thumb=th)
    # a finger that is inside the tool even when open (a knob too near the housing) is tucked into the palm instead,
    # if that puts it less deep (round 2)
    for n in FINGERS4:
        f_ = rep["fingers"][n]
        if f_["state"] != "inside even when open":
            continue
        seg = ctx.skin.verts_of([f"{n}_0{k}{side}" for k in (1, 2, 3)])
        before = float(fit.depth(ctx.rots, ctx.locs, seg).min())
        keep = (ctx.rots[f"{n}_01{side}"], ctx.rots[f"{n}_02{side}"], ctx.rots[f"{n}_03{side}"])
        AR.set_finger(ctx.rots, side, n, (90.0, 100.0, 75.0))
        after = float(fit.depth(ctx.rots, ctx.locs, seg).min())
        if after > before:
            f_["state"] = f"tucked into the palm (was {before:.1f} mm inside, now {after:.1f})"
            f_["angles"] = [90.0, 100.0, 75.0]
        else:
            ctx.rots[f"{n}_01{side}"], ctx.rots[f"{n}_02{side}"], ctx.rots[f"{n}_03{side}"] = keep
    return rep


def crowbar(arm, skin, tool, its, mode, rest_override=None):
    it = its[0]
    if mode == "rest":
        cam = level_cam()
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.rest_pose(tool, its, rest_override), cam.blender())
    else:
        # round 2 (integrator ruling): standing beside the door, the bar's end raised to waist height (proposed work
        # placement, heldtools.crowbar_work_proposed), the camera pitched down at the bite
        cam = crowbar_cam()
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.crowbar_work_proposed(tool, its, cam), cam.blender())
        ctx.report["stand"] = (f"standing (eye {HT.EYE} m), {CROWBAR_STAND['out']} m off the door face, "
                               f"{CROWBAR_STAND['hinge']} m to the hinge side of the latch gap, pitched "
                               f"{CROWBAR_STAND['pitch']} degrees down toward the bite")
        ctx.report["work_transform"] = "proposed: heldtools.crowbar_work_proposed (bar end at 1.05 m)"
    ctx.socket_items = {"_R": its[0], "_L": its[0]}
    surface(ctx, tool.meshes(), ("STAND_BackDoor",) if mode == "work" else ())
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
        ctx.report["hands"]["_L"] = F.lower_hand(ctx, "_L", LOWERED_L)
        ctx.report["hands"]["_L"]["holds"] = "nothing (lowered, out of frame)"
        claw = to_arm(ctx, marker_world(it, tool.marker_u("Use_Point_Claw")))
        ctx.report["claw_screen_px"] = screen_px(claw, HT.VIEW_FOV)
    else:
        # session 2: the bar's angle off the door plane and its end height are the builder's (the contract fixes the
        # stance and the end at 1.0 to 1.1 m): the first of these placements whose two fists keep every joint in range,
        # reach their grips and keep the elbows off the body's centre line wins (30 degrees and 1.05 m first)
        tried = []
        for ang, end_h in ((30.0, 1.05), (40.0, 1.05), (30.0, 1.0), (40.0, 1.0), (50.0, 1.05), (50.0, 1.0),
                           (20.0, 1.05), (20.0, 1.0), (40.0, 1.1), (30.0, 1.1)):
            ctx.rots, ctx.locs = {}, {}
            ctx.report["hands"] = {}
            HT.set_items(its, HT.crowbar_work_proposed(tool, its, cam, end_h=end_h, ang_deg=ang), cam.blender())
            bpy.context.view_layer.update()
            surface(ctx, tool.meshes(), ("STAND_BackDoor",))
            tip = to_arm(ctx, marker_world(it, it.tip))
            gl = to_arm(ctx, marker_world(it, tool.marker_u("Grip_L")))
            gr = to_arm(ctx, marker_world(it, tool.marker_u("Grip_R")))
            bar = (tip - gr).normalized()
            r = radius_at(ctx.surf, gl)
            bad = crowbar_work_hands(ctx, it, gl, gr, bar, r)
            tried.append({"bar_angle_off_door_deg": ang, "end_height_m": end_h, "over": round(bad, 2)})
            if bad == 0.0:
                break
        ctx.report["work_transform"] = (f"proposed: heldtools.crowbar_work_proposed, bar {ang:.0f} degrees off the door "
                                        f"plane, end at {end_h} m")
        ctx.report["work_transform_search"] = tried
        ctx.report["stance"] = stance(cam, HT.BACK_DOOR["gap"], HT.BACK_DOOR["normal"], "standing", HT.EYE,
                                      CROWBAR_STAND["out"], CROWBAR_STAND["hinge"], "hinge", -CROWBAR_STAND["pitch"])
    return ctx


def crowbar_work_hands(ctx, it, gl, gr, bar, r):
    """Both fists on the bar at work; returns the degrees and cm still over a limit plus the mm short of a grip."""
    end_side = "_R" if gr.x > 0 else "_L"
    mid_side = "_L" if end_side == "_R" else "_R"
    up = Vector((0, 0, 1))
    bad = 0.0
    for side, pt, mk in ((end_side, gr, "Grip_R"), (mid_side, gl, "Grip_L")):
        sx = 1.0 if side == "_R" else -1.0
        # both thumb directions tried per hand (over- and underhand); kept: every joint in range, then the least wrist
        # strain plus 0.3 per degree the elbow is swung off its natural line (round 2's fixed choice put both hands
        # underhand, the left forearm at 84.9 of 85 degrees supination, its elbow across the body and the right
        # elbow 0.28 m forward at chest height)
        best = None
        for thumb_to, ax in (("claw", -bar), ("chisel", bar)):
            keep_r, keep_l = dict(ctx.rots), dict(ctx.locs)
            rp = fist_on(ctx, side, pt, ax, (up * 0.8 + Vector((0.3 * sx, -0.3, 0))).normalized(), r)
            over = rp["wrist_over_limit_deg"] + rp["elbow_placement_excess_cm"] + max(0.0, rp.get("hand_miss_mm", 0.0) - 1.0)
            c = (over, wrist_cost(rp) + 0.3 * abs(rp.get("elbow_swing_deg", 0)))
            if best is None or c < best[0]:
                best = (c, rp, dict(ctx.rots), dict(ctx.locs), thumb_to)
            ctx.rots, ctx.locs = keep_r, keep_l
        c, rp, ctx.rots, ctx.locs, thumb_to = best
        bad += c[0]
        ctx.report["hands"][side] = rp
        ctx.report["hands"][side]["holds"] = (f"crowbar {'end' if mk == 'Grip_R' else 'mid shank'} ({mk}), fist, thumb "
                                              f"toward the {thumb_to}")
        F.socket(ctx, side, pt, bar, ctx.pose()["Hand" + side].to_3x3() @ Vector((0, 0, 1)))
    ctx.report["sockets"] = {f"Grip{end_side}_Socket": "Grip_R", f"Grip{mid_side}_Socket": "Grip_L"}
    return bad

CROWBAR_STAND = dict(out=0.50, hinge=0.30, pitch=30.0)


def look_pitched(eye, target, pitch_deg):
    """A camera at `eye` turned (yaw) toward `target`, pitched `pitch_deg` down."""
    h = np.asarray(target, float) - eye
    h[1] = 0.0
    h = h / np.linalg.norm(h)
    a = math.radians(pitch_deg)
    return HT.Cam(eye, h * math.cos(a) - np.array([0.0, 1.0, 0.0]) * math.sin(a))


def crowbar_cam():
    d = HT.BACK_DOOR
    s, n = HT.door_side(), d["normal"]
    eye = d["gap"] - s * CROWBAR_STAND["hinge"] + n * CROWBAR_STAND["out"]
    eye = np.array([eye[0], HT.EYE, eye[2]])
    return look_pitched(eye, d["gap"], CROWBAR_STAND["pitch"])


def stance(cam, target, normal, posture, eye_h, dist, side, side_ref, pitch):
    """The stance the work clip was solved from (contract 3) and the target in that camera's space."""
    t = np.asarray(target, float)
    rel = cam.eye - t
    f = cam.R[:, 2]
    return {"posture": posture, "eye_height_m": eye_h, "distance_m": dist, "side_m": side, "side_ref": side_ref,
            "pitch_deg": pitch,
            "target_unity_cam": {"point": [round(float(x), 4) for x in cam.to_cam(t)],
                                 "normal": [round(float(x), 4) for x in cam.dir_to_cam(normal)]},
            "target_unity": [round(float(x), 4) for x in t], "eye_unity": [round(float(x), 4) for x in cam.eye],
            "eye_minus_target_unity": [round(float(x), 4) for x in rel],
            "eye_world_y_m": round(float(cam.eye[1]), 3), "horizontal_distance_m": round(float(math.hypot(rel[0], rel[2])), 3),
            "pitch_deg": round(math.degrees(math.asin(max(-1.0, min(1.0, f[1])))), 1),
            "yaw_deg": round(math.degrees(math.atan2(f[0], f[2])), 1)}


def screen_px(p_arm, fov, res=(1920, 1080)):
    """Pixel position of an armature-space point (+X right, +Y forward, +Z up) in a camera of vertical field `fov`."""
    ty = math.tan(math.radians(fov) / 2)
    x = p_arm.x / (p_arm.y * ty * res[0] / res[1])
    y = p_arm.z / (p_arm.y * ty)
    return [round((x + 1) * res[0] / 2, 1), round((1 - y) * res[1] / 2, 1)]


# ---------------------------------------------------------------------------------------------------- drill

LOCK_STAND = 0.40
LOCK_EYE = 0.975
DRILL_STAND = dict(out=0.60, side=0.20, pitch=20.0)


def capstan_knob(ctx, tool, which=None):
    """Centre of a capstan knob (`which`: index among the spokes; None: the one pointing out toward the player), the
    spoke's direction, the capstan's axis (world) and the number of spokes."""
    root = tool.root.matrix_world
    cap = tool.objs["Drill_Feed_Handles"]
    hub = cap.matrix_world.translation
    caxis = (root.to_3x3() @ HT.u2b_vec([1, 0, 0])).normalized()
    M = cap.matrix_world
    pts = [M @ v.co for v in cap.data.vertices]
    far = max(((p - hub) - caxis * (p - hub).dot(caxis)).length for p in pts)
    knobs = [p for p in pts if ((p - hub) - caxis * (p - hub).dot(caxis)).length > far - 0.012]
    groups = []
    for p in knobs:
        for g in groups:
            if (g[0] - p).length < 0.03:
                g.append(p)
                break
        else:
            groups.append([p])
    sh = ctx.arm.matrix_world @ ctx.shoulder("_R")
    centres = [sum(g, Vector()) / len(g) for g in groups]
    # round 2: the knob whose spoke points out of the door toward the player (the fingers then wrap it clear of the
    # carriage; the knob nearest the shoulder put two fingers 11 mm into the carriage), the shoulder distance second
    out = (root.to_3x3() @ HT.u2b_vec([0, 1, 0])).normalized()
    if which is not None:
        knob = centres[which % len(centres)]
    else:
        knob = max(centres, key=lambda c: ((c - hub) - caxis * (c - hub).dot(caxis)).normalized().dot(out)
                   - 0.5 * (c - sh).length)
    spoke = ((knob - hub) - caxis * (knob - hub).dot(caxis)).normalized()
    # the knob's centre: the middle of its vertices within 15 mm of the spoke's end
    near = [p for p in pts if (p - knob).length < 0.02]
    kc = sum(near, Vector()) / len(near)
    return kc, spoke, caxis, len(groups)


DRILL_REST_SPAN = 180


def drill(arm, skin, tool, its, mode, rest_override=None):
    it = its[0]
    if mode == "rest":
        cam = level_cam()
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.rest_pose(tool, its, rest_override), cam.blender())
    else:
        # round 2 (integrator ruling): standing 0.60 m off the safe door, 0.20 m to the capstan side of the drill
        # axis, pitched 20 degrees down at the drill point, so the bit and its entry read along the drill's side
        p, n = HT.SAFE_POINT
        HT.drill_rig(tool, p, n, 0.5)
        xo = HT.b2u_vec(tool.root.matrix_world.to_3x3() @ HT.u2b_vec([1, 0, 0]))
        xo = xo / np.linalg.norm(xo)
        eye = p + n * DRILL_STAND["out"] + xo * DRILL_STAND["side"]
        eye = np.array([eye[0], HT.EYE, eye[2]])
        cam = look_pitched(eye, p, DRILL_STAND["pitch"])
        ctx = start(arm, skin, cam, [tool])
        ctx.report["stand"] = (f"standing {DRILL_STAND['out']} m off the safe door, {DRILL_STAND['side']} m to the "
                               f"capstan side of the drill axis, pitched {DRILL_STAND['pitch']} degrees down")
        ctx.report["stance"] = stance(cam, p, n, "standing", HT.EYE, DRILL_STAND["out"], DRILL_STAND["side"], "capstan",
                                      -DRILL_STAND["pitch"])
    ctx.socket_items = {"_R": its[0], "_L": its[0]}
    surface(ctx, tool.meshes(), ("STAND_Safe",) if mode == "work" else ())
    ctx.report["camera"] = cam_report(cam, HT.VIEW_FOV if mode == "rest" else HT.WORLD_FOV)
    root = tool.root.matrix_world
    fwd = (root.to_3x3() @ HT.u2b_vec([0, 0, 1])).normalized()
    upd = (root.to_3x3() @ HT.u2b_vec([0, 1, 0])).normalized()
    gl_w = root @ HT.u2b_vec(tool.marker_u("Grip_L"))
    gl = to_arm(ctx, gl_w)              # the carry handle's bar along the drill's z, Grip_L on its axis
    axa = dir_to_arm(ctx, fwd)
    r = radius_at(ctx.surf, gl)
    ctx.report["hands"]["notes"] = f"carry handle radius {r:.1f} mm at its centre"
    if mode == "rest":
        # round 2: hook grip, the palm over the bar and four fingers under it (the batch 08 handle refitted to take
        # a gloved hand: 110 mm inside, 35 mm clearance)
        # round 2: a suitcase carry: the palm over the refitted 30 mm bar, four fingers round it, the forearm level
        # behind (the drill turned so its bar runs across the hand, REST_PROPOSED)
        # session 2: the palm stays over the bar (the hand's turn about the bar within 60 degrees of palm down; at 180
        # the search turned the palm up under the bar and the palm ended 45.6 mm inside the top plate), and the depth
        # of the hand in the drill is scored with the wrist (100 per mm), as on the drill's capstan
        hand_v = ctx.skin.verts_of(["Hand_R"] + [f"{n}_0{k}_R" for n in FINGERS4 + ("Thumb",) for k in (1, 2, 3)])
        best = None
        for ch in (F.CH_HOOK, F.CH_POWER):
            for ax_sign in (-1.0, 1.0):
                keep_r, keep_l = dict(ctx.rots), dict(ctx.locs)
                rp = fist_on(ctx, "_R", gl, axa * ax_sign, dir_to_arm(ctx, upd), r, ch=ch, thumb=True, span=DRILL_REST_SPAN, pref=0.1)
                fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, "_R")
                depth = max(0.0, -float(fit.depth(ctx.rots, ctx.locs, hand_v).min()))
                rp["hand_depth_in_tool_mm"] = round(depth, 2)
                c = (rp["wrist_over_limit_deg"] + rp["elbow_placement_excess_cm"] + max(0.0, depth - 3.0), 100.0 * depth + wrist_cost(rp))
                if best is None or c < best[0]:
                    best = (c, rp, dict(ctx.rots), dict(ctx.locs), "hook" if ch is F.CH_HOOK else "power")
                ctx.rots, ctx.locs = keep_r, keep_l
        c, rp, ctx.rots, ctx.locs, kind = best
        rp["grip_kind"] = kind
        ctx.report["hands"]["_R"] = rp
        ctx.report["hands"]["_R"]["holds"] = "carry handle (Grip_L), hook: palm over the bar, four fingers round it"
        F.socket(ctx, "_R", gl, axa, ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_L"] = F.lower_hand(ctx, "_L", LOWERED_L)
        ctx.report["hands"]["_L"]["holds"] = "nothing (lowered, out of frame)"
    else:
        # left: steadying the column (round 1 ruling: what an operator does), palm on its outer face
        xo = (root.to_3x3() @ HT.u2b_vec([1, 0, 0])).normalized()
        zo = (root.to_3x3() @ HT.u2b_vec([0, 0, 1])).normalized()
        steady = root @ HT.u2b_vec([-0.056, 0.335, -0.095])
        ctx.report["hands"]["_L"] = palm_press(ctx, "_L", to_arm(ctx, steady), dir_to_arm(ctx, -xo), dir_to_arm(ctx, zo),
                                               span=50)
        ctx.report["hands"]["_L"]["holds"] = "drill column: palm on its outer face, fingers over its upper edge, steadying the drill"
        F.socket(ctx, "_L", gl, axa, ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        # right: round 2, a fist round the capstan knob (a person turns the capstan by the knob, not the 2.8 mm spoke)
        # every knob and both grips tried; kept: the least depth of the hand in the drill, then the wrist
        hand_v = ctx.skin.verts_of(["Hand_R"] + [f"{n}_0{k}_R" for n in FINGERS4 + ("Thumb",) for k in (1, 2, 3)])
        best = None
        nsp = capstan_knob(ctx, tool)[3]
        for which in range(nsp):
            kc, spoke, caxis, _ = capstan_knob(ctx, tool, which)
            kr = radius_at(ctx.surf, to_arm(ctx, kc))
            for ch, nm in ((F.CH_HOOK, "hook"), (F.CH_POWER, "fist")):
                keep_r, keep_l = dict(ctx.rots), dict(ctx.locs)
                rp = fist_on(ctx, "_R", to_arm(ctx, kc), dir_to_arm(ctx, spoke), dir_to_arm(ctx, caxis), kr, ch=ch,
                             span=180, pref=0.1)
                fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, "_R")
                depth = max(0.0, -float(fit.depth(ctx.rots, ctx.locs, hand_v).min()))
                c = 100.0 * depth + wrist_cost(rp)
                if best is None or c < best[0]:
                    best = (c, rp, dict(ctx.rots), dict(ctx.locs), which, nm, kc, spoke, kr, depth)
                ctx.rots, ctx.locs = keep_r, keep_l
        c, rp, ctx.rots, ctx.locs, which, nm, kc, spoke, kr, depth = best
        ctx.report["hands"]["notes"] += f"; {nsp} capstan spokes, knob radius {kr:.1f} mm, knob {which}, {nm}"
        ctx.report["hands"]["_R"] = rp
        ctx.report["hands"]["_R"]["holds"] = f"capstan knob {which}, {nm} round it (pulling the capstan round)"
        F.socket(ctx, "_R", to_arm(ctx, kc), dir_to_arm(ctx, spoke), ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
    return ctx


# ---------------------------------------------------------------------------------------------------- cutter

def palm_press(ctx, side, pt, normal, fingers_dir, names=FINGERS4, maxes=None, span=180, pref=0.2):
    """Palm centre on a knob or boss, the palm facing `-normal`, fingers toward fingers_dir, then the fingers close."""
    PO.apply_shape(ctx.rots, side, "relaxed")
    rp = AR.hand_to_bind((-6.0, 55.0, -19.0), side)
    hy, hz = GR.hand_dir((0, 1, 0), side), GR.hand_dir((0, 0, 1), side)
    fd0 = (fingers_dir - normal * fingers_dir.dot(normal)).normalized()
    # session 2: a palm flat on a pane or a knob faced straight at it needs about 90 degrees of pronation (the
    # Cutter_Work hands stood at 94 and 90 against the 80 limit). A hand cups a knob or a boss with the palm turned a
    # little about the fingers' line, thumb side off the surface; the least turn (10 degree steps to 40) that keeps
    # every joint in range wins, and the fingers still close onto the surface
    n0 = normal.normalized()
    best_t = None
    for tilt in (0, 10, -10, 20, -20, 30, -30, 40, -40):
        def frame(fd, tilt=tilt):
            return Matrix.Rotation(math.radians(tilt), 3, fd) @ n0
        fd_t, turned, rows = search_roll(ctx, side, n0, fd0,
                                         lambda fd: F.place(ctx, side, rp, hy, hz, pt, fd, frame(fd))[0],
                                         span=span, pref=pref)
        rep = ctx.solve(side, F.place(ctx, side, rp, hy, hz, pt, fd_t, frame(fd_t))[0])
        over = rep["wrist_over_limit_deg"] + rep["elbow_placement_excess_cm"]
        key = (over, wrist_cost(rep) + 0.5 * abs(tilt))
        if best_t is None or key < best_t[0]:
            best_t = (key, fd_t, frame(fd_t), turned, tilt)
    _, fingers_dir, normal, turned, tilt = best_t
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
    rep["palm_tilt_deg"] = tilt
    rep["fingers"] = F.close_fingers(ctx, side, fit, names, start_frac=0.2, maxes=maxes,
                                     thumb=dict(start=(10, 10, 10), maxes=(45, 50, 60)))
    return rep


def cutter(arm, skin, tool, its, mode, rest_override=None, work_stand=0.40):
    it = its[0]
    if mode == "rest":
        cam = level_cam()
        ctx = start(arm, skin, cam, [tool])
        if rest_override is None:
            HT.set_items(its, HT.rest_pose(tool, its), cam.blender())
        else:
            # round 2 (integrator ruling): the proposed rest carries the cutter by its head and knob; the tool is
            # placed by the knob (Grip_R) with the proposed transform, in the rod item's orientation
            kn = tool.marker_u("Grip_R")
            item_k = HT.Item(tool.root, kn, kn + np.array([0.0, 0.0, -0.1]), its[0].frame)
            at, dr, up = rest_override[(tool.name, 0)]
            HT.set_items([item_k], [item_k.place(item_k.grip, at, HT.nrm(dr), np.asarray(up, float), rest=True)],
                         cam.blender())
    else:
        p, n, rad = HT.PANE_POINT
        stand = p + n * work_stand
        well_floor = -1.40         # Batch08 STAND_LightWell pit floor (Unity y): crouched in the well
        eye_k = 0.95                # contract 3: crouched, eye 0.95 m over the well floor
        cam = HT.Cam.stand_look((stand[0], stand[2]), well_floor + eye_k, p)
        cam.feet_y = well_floor + eye_k - HT.EYE
        ctx = start(arm, skin, cam, [tool])
        # the sweep frame: the head a quarter turn round, on the right of the cup (the right hand's side)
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
        ctx.report["stance"] = stance(cam, p, n, "crouched", eye_k, work_stand, 0.0, "none", -30.0)
    tool.objs["Cutter_Disc"].hide_render = True
    ctx.socket_items = {"_R": its[0], "_L": its[0]}
    surface(ctx, [o for o in tool.meshes() if not o.name.startswith("Cutter_Disc")],
            ("STAND_Pane", "STAND_LightWell") if mode == "work" else ())
    ctx.report["camera"] = cam_report(cam, HT.VIEW_FOV if mode == "rest" else HT.WORLD_FOV)
    root = tool.root.matrix_world
    ydir = (root.to_3x3() @ HT.u2b_vec([0, 1, 0])).normalized()
    cup = root.translation.copy()
    head = tool.objs["Cutter_Head"]
    knob = head.matrix_world @ (tool.rest_world["Cutter_Head"].inverted() @ HT.u2b_vec(tool.marker_u("Grip_R")))
    if mode == "rest":
        # round 2: a loose power grip round the head under the mushroom knob (the head's vertical axis across the
        # palm), the rod and cup forward; the rod pinch of round 1 could not carry the head and cup 200 mm out
        hc = head.matrix_world @ (tool.rest_world["Cutter_Head"].inverted() @ HT.u2b_vec(
            tool.marker_u("Grip_R") - np.array([0.0, 0.024, 0.0])))
        r = radius_at(ctx.surf, to_arm(ctx, hc))
        ctx.report["hands"]["notes"] = f"head radius {r:.1f} mm under the knob"
        ctx.report["hands"]["_R"] = fist_on(ctx, "_R", to_arm(ctx, hc), dir_to_arm(ctx, ydir),
                                            Vector((0.8, -0.2, 0.3)).normalized(), r)
        ctx.report["hands"]["_R"]["holds"] = "cutter head under the knob, loose power grip, rod and cup forward"
        F.socket(ctx, "_R", to_arm(ctx, hc), dir_to_arm(ctx, ydir), ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["hands"]["_L"] = F.lower_hand(ctx, "_L", LOWERED_L)
        ctx.report["hands"]["_L"]["holds"] = "nothing (lowered, out of frame)"
    else:
        # round 2: the fingers start pointing up the pane (they pointed at the cup, sideways, and the elbow rose)
        up_pane = Vector((0, 0, 1)) - ydir * ydir.z
        up_pane = up_pane.normalized()
        ctx.report["hands"]["_R"] = palm_press(ctx, "_R", to_arm(ctx, knob), dir_to_arm(ctx, ydir),
                                               dir_to_arm(ctx, up_pane), span=180, pref=0.05)
        ctx.report["hands"]["_R"]["holds"] = "mushroom knob (Grip_R, moves with the head), palm on top, sweeping the head round"
        F.socket(ctx, "_R", to_arm(ctx, knob), dir_to_arm(ctx, -ydir), ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        # left, round 2: the palm pressing the cup's boss and lever, the fingers curled over the cup's skirt on the far
        # side from the head, the thumb on the glass (the pane and the well are in the fitted surface)
        head_dir = (head.matrix_world.translation - cup)
        head_dir = (head_dir - ydir * head_dir.dot(ydir)).normalized()
        palm_pt = cup + ydir * 0.047 - head_dir * 0.025
        ctx.report["hands"]["_L"] = palm_press(ctx, "_L", to_arm(ctx, palm_pt), dir_to_arm(ctx, ydir),
                                               dir_to_arm(ctx, up_pane), span=180, pref=0.05)
        ctx.report["hands"]["_L"]["holds"] = "suction cup: palm on the boss and lever, fingers over the skirt, thumb on the glass"
        boss = root @ HT.u2b_vec(tool.marker_u("Grip_L"))
        F.socket(ctx, "_L", to_arm(ctx, boss), dir_to_arm(ctx, -ydir), ctx.pose()["Hand_L"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["camera"]["stand_m_from_pane"] = work_stand
    return ctx


def empty(arm, skin):
    cam = level_cam()
    ctx = start(arm, skin, cam, [])
    ctx.report["camera"] = cam_report(cam, HT.VIEW_FOV)
    for side, x in (("_R", 1.0), ("_L", -1.0)):
        ctx.report["hands"][side] = F.lower_hand(ctx, side, Vector((LOWERED_L.x * -x, LOWERED_L.y, LOWERED_L.z)))
        ctx.report["hands"][side]["holds"] = "nothing"
    return ctx
