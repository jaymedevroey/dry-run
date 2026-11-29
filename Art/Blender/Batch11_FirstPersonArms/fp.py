"""First-person grip actions of SK_Player_Arms_A on the batch 08 tools, in the game's held view (Batch11).

Every action is solved in the rig's space (root = the camera: Blender +X right, +Y forward, +Z up = Unity camera x, z, y):
the tools are put where HeldGearView (rest, work) or GearRigs (drill and cutter on their mounts) put them, the hand is
placed on the handle (grips.place_hand from a hand-frame channel or from the pad of a shaped finger), the arm is solved
from the body-fixed shoulder (Cam.shoulder: 1.42 m, 0.19 m to the side, yaw only), the holding fingers are closed onto
the surface (grips.Fitter.curl) and the socket is posed onto the tool marker it holds.
"""

import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import armgeo as G
import armrig as AR
import grips as GR
import heldtools as HT
import poses as PO

POLE = {"_R": Vector((0.45, -0.2, -1.0)).normalized(), "_L": Vector((-0.45, -0.2, -1.0)).normalized()}
HAND_Z = (0.0, 0.0, 1.0)
# Round 2: anatomical ranges as hard limits (degrees). Source: American Academy of Orthopaedic Surgeons, Joint Motion:
# Method of Measuring and Recording (1965), the normal ranges as tabulated by Norkin and White, Measurement of Joint
# Motion (4th ed., 2009): wrist flexion 80, extension 70, radial deviation 20, ulnar deviation 30; forearm pronation
# and supination 80 each from neutral (thumb up); elbow flexion 0 to 150; finger MCP flexion 90, extension 45 active
# (20 here: a gloved working hand), PIP 0 to 100, DIP 0 to 90; thumb CMC flexion 15, extension 20, abduction 70, MCP
# 0 to 50, IP 0 to 80. Set a little inside those (integrator ruling of 29-11: wrist 60 to 70 each way, 20 radial, 30
# ulnar; elbow 0 to 145; MCP spread 15 to 20 and hardly any when flexed).
# Animation contract (M6-player-arms-anim 4, 29-11-2026) against these: where the contract is tighter it wins
# (pronation 80, PIP 105, DIP 80, thumb roll 60, thumb MCP 55); where the published ranges above are tighter they are
# kept (wrist flexion 70 against 75, ulnar 30 against 35, radial 20 against 25; MCP spread 15 against 20; thumb CMC
# abduction 45 against 60).
WRIST_LIMITS = dict(flexion=70.0, extension=65.0, ulnar=30.0, radial=20.0)
FOREARM_LIMITS = dict(pronation=80.0, supination=85.0)     # from neutral (thumb up); the bind pose is palm down
ELBOW_MAX = 145.0
FINGER_LIMITS = {"mcp": (-20.0, 90.0), "pip": (0.0, 105.0), "dip": (0.0, 80.0), "spread": 15.0}
THUMB_LIMITS = {"cmc_flex": (-15.0, 50.0), "cmc_spread": (-20.0, 45.0), "cmc_roll": (0.0, 60.0), "mcp": (0.0, 55.0),
                "ip": (0.0, 80.0)}


def wrist_parts(rep, side):
    """(flexion, extension, ulnar, radial) in degrees from the solve report. Hand bone axes: +X rotation lifts the
    fingers (extension) on both sides; +Z swings the fingers toward the bone's -X, the thumb side on the right hand and
    the little-finger side on the left."""
    fx, dv = rep["wrist_flexion_deg"], rep["wrist_deviation_deg"]
    flex, ext = max(0.0, -fx), max(0.0, fx)
    if side == "_R":
        radial, ulnar = max(0.0, dv), max(0.0, -dv)
    else:
        ulnar, radial = max(0.0, dv), max(0.0, -dv)
    return flex, ext, ulnar, radial


def forearm_parts(rep, side):
    """(pronation, supination) from neutral. The bind forearm is palm down, 90 degrees pronated; +roll about the
    forearm (bone +Y) turns the right palm up (supination) and the left palm down."""
    roll = rep["forearm_roll_deg"] * (1.0 if side == "_R" else -1.0)
    from_neutral = roll - 90.0               # negative: pronated
    return max(0.0, -from_neutral), max(0.0, from_neutral)


def wrist_excess(rep, side):
    flex, ext, ulnar, radial = wrist_parts(rep, side)
    L = WRIST_LIMITS
    pro, sup = forearm_parts(rep, side)
    return (max(0.0, flex - L["flexion"]) + max(0.0, ext - L["extension"]) + max(0.0, ulnar - L["ulnar"])
            + max(0.0, radial - L["radial"]) + max(0.0, pro - FOREARM_LIMITS["pronation"])
            + max(0.0, sup - FOREARM_LIMITS["supination"]) + max(0.0, rep["elbow_flexion_deg"] - ELBOW_MAX))


def elbow_excess(ctx, side):
    """cm the elbow points up (higher than both the shoulder and the wrist: a raised 'chicken wing'), lies inward across
    the body (nearer the body's centre line than 8 cm), or inside the torso (a box under the shoulders, 0.32 m wide,
    from 0.22 m behind the eye to 0.02 m in front of it). Body frame: the camera's pitch taken out."""
    pose = ctx.pose()
    # in the body's frame: the camera's pitch taken out (the body faces the camera's heading, upright)
    pitch = math.asin(max(-1.0, min(1.0, float(ctx.cam.R[1, 2]))))
    Rx = Matrix.Rotation(pitch, 3, "X")
    e = Rx @ pose["LowerArm" + side].translation
    w = Rx @ pose["Hand" + side].translation
    s = Rx @ ctx.shoulder(side)
    sx = 1.0 if side == "_R" else -1.0
    up = max(0.0, e.z - max(s.z, w.z) - 0.03)          # level within 3 cm is not 'up'
    inward = max(0.0, 0.08 - e.x * sx)
    torso = 0.0
    if abs(e.x) < 0.16 and -0.22 < e.y < 0.02 and e.z < s.z:
        torso = min(0.16 - abs(e.x), e.y + 0.22, 0.02 - e.y)
    ctx.elbow_parts = dict(up_cm=round(100 * up, 1), inward_cm=round(100 * inward, 1), torso_cm=round(100 * torso, 1),
                           elbow_body_m=[round(v, 3) for v in e], shoulder_body_m=[round(v, 3) for v in s])
    return 100.0 * (up + inward + torso)


CH_POWER = dict(g=(-5.0, 60.0, -18.0), d=(-1.0, 0.32, 0.0))   # handle across the palm, hypothenar to index base
CH_HOOK = dict(g=(-6.0, 103.0, -11.0), d=(-1.0, 0.05, 0.0))   # handle across the proximal phalanges


def V3(a):
    return Vector((float(a[0]), float(a[1]), float(a[2])))


class Ctx:
    """One solved frame: camera, armature pose, tools, report."""

    def __init__(self, arm, skin, cam):
        self.arm, self.skin, self.cam = arm, skin, cam
        self.rest = skin.rest
        self.rots, self.locs = {}, {}
        self.report = {"hands": {}}
        self.surf = None

    def shoulder(self, side):
        s = self.cam.shoulder(1.0 if side == "_R" else -1.0)
        return HT.u2b_vec(s)

    def pose(self):
        return AR.fk(self.arm, self.rots, self.locs, self.rest)

    def solve(self, side, hand_world):
        """The arm to the hand, the wrist inside WRIST_LIMITS: when the default elbow (POLE) bends the wrist past a limit,
        the elbow swings about the shoulder-to-wrist line (20 degree steps to 100) until it does not; the wrist itself
        is never bent further. The report keeps the swing and any degrees still over a limit (the build check fails on
        those)."""
        sh = self.shoulder(side)
        axis = (hand_world.translation - sh)
        axis = axis.normalized() if axis.length > 1e-6 else Vector((0, 1, 0))
        best = None
        for turn in (0, -15, 15, -30, 30, -45, 45, -60, 60, -80, 80, -100, 100, -120, 120, -140, 140):
            pole = Matrix.Rotation(math.radians(turn), 3, axis) @ POLE[side]
            rep = AR.solve_arm(self.arm, side, hand_world, sh, pole, self.rots, self.locs, self.rest)
            # a raised elbow reads as wrong at once in the frame; a few degrees past the forearm's twist limit does not:
            # 10 per cm of elbow against 1 per degree of joint (round 2 naturalness pass, Cutter_Work)
            ex = wrist_excess(rep, side) + 10.0 * elbow_excess(self, side)
            if best is None or ex < best[0] - 1e-6:
                best = (ex, turn)
            if ex == 0.0:
                break
        ex, turn = best
        pole = Matrix.Rotation(math.radians(turn), 3, axis) @ POLE[side]
        rep = AR.solve_arm(self.arm, side, hand_world, sh, pole, self.rots, self.locs, self.rest)
        rep["elbow_swing_deg"] = turn
        rep["wrist_over_limit_deg"] = round(wrist_excess(rep, side), 1)
        rep["elbow_placement_excess_cm"] = round(elbow_excess(self, side), 1)
        rep["elbow_placement"] = dict(self.elbow_parts)
        # session 2, naturalness (soft, scored by actions.wrist_cost, not a limit): an elbow held out wide (more than
        # 10 cm outside the shoulder) or high (less than 15 cm under it) is a raised 'chicken wing' a person does not
        # keep while working at chest height
        e, s = self.elbow_parts["elbow_body_m"], self.elbow_parts["shoulder_body_m"]
        rep["elbow_wide_cm"] = round(100.0 * max(0.0, abs(e[0]) - abs(s[0]) - 0.10), 1)
        rep["elbow_high_cm"] = round(100.0 * max(0.0, e[2] - (s[2] - 0.15)), 1)
        pro, sup = forearm_parts(rep, side)
        rep["forearm_pronation_deg"], rep["forearm_supination_deg"] = round(pro, 1), round(sup, 1)
        return rep


def rig_world(cam):
    return cam.blender()


def tool_world_to_rig(ctx, mw):
    return rig_world(ctx.cam).inverted() @ mw


def rest_point(ctx, side, g_mm):
    return AR.hand_to_bind(g_mm, side)


def finger_pad(ctx, side, name, frac=0.55):
    """The palmar pad of a finger's distal segment in the current (shape) pose with the hand at rest, armature space,
    and the segment's direction."""
    pose = ctx.pose()
    b = f"{name}_03{side}" if name != "Thumb" else f"Thumb_03{side}"
    m = pose[b]
    head = m.translation
    y = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    z = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
    L = ctx.arm.data.bones[b].length
    idx = ctx.skin.verts_of([b])
    pts = ctx.skin.deform(pose, idx)
    c = head + y * (L * frac)
    # the pad: vertices of the segment on the palmar side near the middle of its length
    rel = pts - np.array(c)
    along = rel @ np.array(y)
    dn = rel @ np.array(z)
    sel = np.abs(along) < L * 0.25
    if sel.sum() == 0:
        sel = np.ones(len(pts), bool)
    k = np.argmin(np.where(sel, dn, 1e9))
    return Vector(pts[k]), y, z


def hand_rest_with_shape(ctx, side):
    """Hand bone at its rest (no rotation) for measuring shape points; restores afterwards."""
    keep = {k: ctx.rots.get(k) for k in ("Hand" + side, "LowerArm" + side, "UpperArm" + side)}
    for k in keep:
        ctx.rots[k] = Quaternion()
    clav = ctx.locs.get("Clavicle" + side)
    ctx.locs["Clavicle" + side] = Vector()
    return keep, clav


def restore(ctx, keep, clav):
    for k, v in keep.items():
        if v is None:
            ctx.rots.pop(k, None)
        else:
            ctx.rots[k] = v
    ctx.locs["Clavicle" + ctx_side(keep)] = clav if clav is not None else Vector()


def ctx_side(keep):
    return "_R" if any(k.endswith("_R") for k in keep) else "_L"


def place(ctx, side, rest_pt, rest_dir, rest_up, tgt_pt, tgt_dir, tgt_up):
    """Hand pose matrix (armature space) taking rest_pt/rest_dir/rest_up (hand at rest) to the target."""
    A = GR.frame3(rest_dir, rest_up)
    B = GR.frame3(tgt_dir, tgt_up)
    R = (B @ A.transposed()).to_4x4()
    S = Matrix.Translation(tgt_pt) @ R @ Matrix.Translation(-rest_pt)
    return S @ ctx.rest["Hand" + side], S


def hold_channel(ctx, side, ch, radius_mm, tgt_pt, tgt_dir, dorsal_hint, slide_mm=0.0):
    """Power or hook grip: the channel line on the handle axis, then the hand backed off until the palm clears."""
    g = list(ch["g"])
    g[2] -= radius_mm
    g[1] += slide_mm
    rp = AR.hand_to_bind(tuple(g), side)
    rd = GR.hand_dir(ch["d"], side)
    rz = GR.hand_dir(HAND_Z, side)
    H, S = place(ctx, side, rp, rd, rz, tgt_pt, tgt_dir, dorsal_hint)
    dors = (S.to_3x3() @ rz).normalized()
    PO.apply_shape(ctx.rots, side, "flat")
    palm_idx = ctx.skin.verts_of([f"Hand{side}", f"Thumb_01{side}"] + [f"{n}_01{side}" for n in G.FINGERS])
    fit = GR.Fitter(ctx.arm, ctx.skin, ctx.surf, side)
    off = 0.0
    for _ in range(80):
        Hn = Matrix.Translation(dors * off / 1000.0) @ H
        ctx.solve(side, Hn)
        d = fit.depth(ctx.rots, ctx.locs, palm_idx).min()
        if d >= -GR.TOUCH_MM:
            break
        off += 0.5
    rep = ctx.solve(side, Matrix.Translation(dors * off / 1000.0) @ H)
    rep["palm_backoff_mm"] = off
    rep["palm_gap_mm"] = round(float(fit.depth(ctx.rots, ctx.locs, palm_idx).min()), 2)
    return rep, fit


def close_fingers(ctx, side, fit, names, start_frac=0.0, shape="relaxed", maxes=None, thumb=None):
    res = {}
    for n in names:
        st = tuple(a * start_frac for a in PO.SHAPES[shape]["f"][n])
        ang, d, st_ = fit.curl(ctx.rots, ctx.locs, n, start=st, maxes=maxes,
                               spread=AR.mirror_spread(side, PO.SHAPES[shape]["s"].get(n, 0.0)))
        res[n] = dict(angles=[round(a, 1) for a in ang], touch_mm=[round(x, 2) for x in d], state=st_,
                      parts=getattr(fit, "last_touch", None))
    if thumb:
        res["Thumb"] = thumb_contact(ctx, side, fit, start=thumb.get("start", (0, 0, 0)), maxes=thumb.get("maxes"),
                                     spreads=thumb.get("spreads", (-10.0, 10.0, 30.0)),
                                     rolls=thumb.get("rolls", (0.0, 15.0, 30.0, 45.0, 60.0)))
    return res


def thumb_contact(ctx, side, fit, start=(0, 0, 0), maxes=None, spreads=(-10.0, 10.0, 30.0),
                  rolls=(0.0, 15.0, 30.0, 45.0, 60.0)):
    """Round 2: the thumb solved to contact like the fingers, over its opposition roll and spread at the CMC: for each
    (roll, spread) the thumb closes joint by joint (Fitter.curl) until a segment touches; the pose whose pad (Thumb_03)
    ends nearest 0.5 mm from the tool wins (less flexion breaks ties). If none closes without starting inside the
    tool, the thumb is cleared (clear_thumb)."""
    best = None
    for ro in rolls:
        for sp in spreads:
            ang, d, st_ = fit.curl(ctx.rots, ctx.locs, "Thumb", start=start, thumb=True, maxes=maxes,
                                   spread=AR.mirror_spread(side, sp), roll=AR.mirror_spread(side, ro))
            if st_ != "ok":
                continue
            cost = abs(max(d[2], 0.0) - 0.5) + 0.3 * max(0.0, min(d[0], d[1]) < -GR.TOUCH_MM) + 0.005 * sum(ang)
            if best is None or cost < best[0]:
                best = (cost, ro, sp, ang, d)
    if best is None:
        ang, d, st_ = clear_thumb(ctx, side, fit)
        return dict(angles=[round(a, 1) for a in ang], touch_mm=[round(x, 2) for x in d], state=st_)
    cost, ro, sp, ang, d = best
    AR.set_finger(ctx.rots, side, "Thumb", ang, AR.mirror_spread(side, sp), AR.mirror_spread(side, ro))
    return dict(angles=[round(a, 1) for a in ang], touch_mm=[round(x, 2) for x in d], state="ok",
                roll_deg=ro, spread_deg=sp)


def clear_thumb(ctx, side, fit):
    """A thumb that is inside the tool even when open: the CMC turned over a grid (flexion -30..50, spread -50..40)
    and the first pose out of the tool nearest the hand's line kept (the thumb then lies along the tool's side)."""
    segs = [ctx.skin.verts_of([f"Thumb_0{k + 1}{side}"]) for k in range(3)]
    ctx.rots["Thumb_Roll" + side] = Quaternion()
    best = None
    for fl in range(-10, 51, 10):          # CMC flexion inside THUMB_LIMITS
        for sp in range(-20, 41, 10):
            for ip in (0.0, 20.0):
                ctx.rots["Thumb_01" + side] = AR.finger_rot(fl, AR.mirror_spread(side, sp))
                ctx.rots["Thumb_02" + side] = AR.finger_rot(ip)
                ctx.rots["Thumb_03" + side] = AR.finger_rot(ip)
                d = [float(fit.depth(ctx.rots, ctx.locs, s).min()) for s in segs]
                worst = min(d)
                key = (0 if worst >= -GR.TOUCH_MM else 1, -worst if worst < -GR.TOUCH_MM else min(d) + 0.02 * abs(sp))
                if best is None or key < best[0]:
                    best = (key, (fl, sp, ip), d)
    fl, sp, ip = best[1]
    ctx.rots["Thumb_01" + side] = AR.finger_rot(fl, AR.mirror_spread(side, sp))
    ctx.rots["Thumb_02" + side] = AR.finger_rot(ip)
    ctx.rots["Thumb_03" + side] = AR.finger_rot(ip)
    st = "cleared" if best[0][0] == 0 else "inside (least depth kept)"
    return [fl, ip, ip], best[2], st


def socket(ctx, side, pt, along, back):
    """Pose Grip<side>_Socket: at pt, bone Y along the handle toward the working end, Z up the back of the hand."""
    name = f"Grip{side}_Socket"
    pose = ctx.pose()
    item = getattr(ctx, "socket_items", {}).get(side)
    if item is not None:
        # round 2 (contract 1): the socket carries the tool's frame: Unity +Z along the hold's `dir`, +Y its `up`
        # (bone Y = dir, bone Z = up in Blender), origin on the marker the hand holds
        Rb = item.obj.matrix_world.to_3x3() @ HT.u2b(item.frame, np.zeros(3)).to_3x3()
        m = (ctx.arm.matrix_world.inverted().to_3x3() @ Rb).to_4x4()
    else:
        y = along.normalized()
        z = (back - y * back.dot(y)).normalized()
        m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    m.translation = pt
    ctx.rots[name] = AR.local_from_world(ctx.arm, name, m, pose, ctx.rest).to_quaternion()
    ctx.locs[name] = AR.local_from_world(ctx.arm, name, m, pose, ctx.rest).translation
    return m


def lower_hand(ctx, side, at, shape="relaxed"):
    """An empty hand lowered toward the bottom edge: relaxed fingers, fingers forward and down; the hand's turn about
    the finger direction chosen (every 15 degrees) for the least strain inside the joint limits (round 2)."""
    PO.apply_shape(ctx.rots, side, shape)
    sx = 1.0 if side == "_R" else -1.0
    tgt = Vector(at)
    d = Vector((-0.05 * sx, 0.25, -0.97)).normalized()   # fingers down, a little forward (a hanging arm)
    up0 = Vector((0.8 * sx, 0.0, 0.3)).normalized()       # back of the hand out
    up0 = (up0 - d * up0.dot(d)).normalized()
    best = None
    for a in range(-90, 91, 15):
        up = Matrix.Rotation(math.radians(a), 3, d) @ up0
        H, S = place(ctx, side, AR.hand_to_bind((0, 0, 0), side), GR.hand_dir((0, 1, 0), side),
                     GR.hand_dir(HAND_Z, side), tgt, d, up)
        rep = ctx.solve(side, H)
        flex, ext, ulnar, radial = wrist_parts(rep, side)
        c = 100.0 * (rep["wrist_over_limit_deg"] + rep["elbow_placement_excess_cm"]) + flex + ext + 2 * (ulnar + radial) \
            + 0.1 * abs(a)
        if best is None or c < best[0]:
            best = (c, H)
    return ctx.solve(side, best[1])
