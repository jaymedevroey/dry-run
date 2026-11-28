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

def fist_on(ctx, side, pt, axis, dorsal_hint, radius_mm, shape="fist", thumb=True, slide_mm=0.0, ch=None):
    rep, fit = F.hold_channel(ctx, side, ch or F.CH_POWER, radius_mm, pt, axis, dorsal_hint, slide_mm)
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
        # proposed stand: standing at the bar's end on the frame side, 0.30 m back from the claw, looking at the
        # latch gap (the capture's stand, 0.45 m off the gap, put the end 0.5 m to one side and out of reach)
        d = HT.BACK_DOOR
        cam0 = HT.Cam.stand_look((d["gap"][0], d["gap"][2] + 0.45), HT.EYE, d["keyway"])
        R0, t0 = HT.work_pose(tool, its, cam0)[0]
        claw_w = cam0.R @ (R0 @ tool.marker_u("Grip_R") + t0) + cam0.eye
        feet = claw_w + d["normal"] * 0.36 + HT.door_side() * 0.08
        aim = d["gap"] * 0.6 + claw_w * 0.4           # between the bite and the hands
        cam = HT.Cam.stand_look((feet[0], feet[2]), HT.CROUCH_EYE, aim)
        cam.feet_y = HT.CROUCH_EYE - HT.EYE
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.work_pose(tool, its, cam), cam.blender())
        ctx.report["stand"] = ("proposed: crouched, 0.36 m out and 0.08 m to the frame side of the bar's end, looking "
                               "between the latch gap and the hands")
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


# ---------------------------------------------------------------------------------------------------- drill

LOCK_STAND = 0.40


def drill(arm, skin, tool, its, mode, rest_override=None, work_stand=0.62):
    it = its[0]
    if mode == "rest":
        cam = level_cam()
        ctx = start(arm, skin, cam, [tool])
        HT.set_items(its, HT.rest_pose(tool, its, rest_override), cam.blender())
    else:
        p, n = HT.SAFE_POINT
        stand = p + n * work_stand
        cam = HT.Cam.stand_look((stand[0], stand[2]), HT.EYE, p)
        ctx = start(arm, skin, cam, [tool])
        HT.drill_rig(tool, p, n, 0.5)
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
        side_out = Vector((-1, 0, 0))
        ctx.report["hands"]["_L"] = fist_on(ctx, "_L", gl, axa, (side_out * 0.8 + Vector((0, -0.6, 0))).normalized(), r)
        ctx.report["hands"]["_L"]["holds"] = "carry handle (Grip_L), fist, pushing the drill to the door"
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
        ctx.report["hands"]["notes"] += f"; {len(groups)} capstan spokes"
        # the palm on the knob's end, the fingers round the knob and the spoke: the way a capstan is pulled round
        tangent = caxis.cross(spoke).normalized()
        ctx.report["hands"]["_R"] = palm_press(ctx, "_R", to_arm(ctx, knob), dir_to_arm(ctx, spoke),
                                               dir_to_arm(ctx, caxis))
        ctx.report["hands"]["_R"]["holds"] = "feed spoke knob (the spoke nearest the shoulder), palm on its end, fingers round it"
        F.socket(ctx, "_R", to_arm(ctx, knob), dir_to_arm(ctx, -spoke), ctx.pose()["Hand_R"].to_3x3() @ Vector((0, 0, 1)))
        ctx.report["camera"]["stand_m_from_door"] = work_stand
    return ctx


# ---------------------------------------------------------------------------------------------------- cutter

def palm_press(ctx, side, pt, normal, fingers_dir, names=FINGERS4):
    """Palm centre on a knob or boss, the palm facing `-normal`, fingers toward fingers_dir, then the fingers close."""
    PO.apply_shape(ctx.rots, side, "relaxed")
    rp = AR.hand_to_bind((-6.0, 55.0, -19.0), side)
    H, S = F.place(ctx, side, rp, GR.hand_dir((0, 1, 0), side), GR.hand_dir((0, 0, 1), side), pt, fingers_dir, normal)
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side)
    palm = ctx.skin.verts_of([f"Hand{side}"])
    off = 0.0
    for _ in range(100):
        rep = ctx.solve(side, Matrix.Translation(normal * off / 1000.0) @ H)
        if fit.depth(ctx.rots, ctx.locs, palm).min() >= -GR.TOUCH_MM:
            break
        off += 0.5
    rep["palm_backoff_mm"] = off
    rep["fingers"] = F.close_fingers(ctx, side, fit, names, start_frac=0.2,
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
        HT.cutter_rig(tool, p, n, rad, 0.5)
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
        boss = root @ HT.u2b_vec(tool.marker_u("Grip_L"))
        r = radius_at(ctx.surf, to_arm(ctx, boss))
        ctx.report["hands"]["_L"] = fist_on(ctx, "_L", to_arm(ctx, boss), dir_to_arm(ctx, ydir),
                                            dir_to_arm(ctx, Vector((-1, 0, 0.6))), r)
        ctx.report["hands"]["_L"]["holds"] = f"cup boss (Grip_L, radius {r:.1f} mm), fist round it, holding the pivot on the glass"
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
