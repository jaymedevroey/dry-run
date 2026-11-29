"""Round 3 hand-shape library (Batch11): the shapes of hand_shapes.json applied to the rig, and the grip frame each
shape offers its tool. A shape is authored once, by eye, as explicit joint angles; a shape with 'open' and 'closed'
tables adapts to its tool by one closing parameter, the bar or knob diameter (linear between the two). Fingers that
are not in a shape's contact list are always the relaxed curl. The tool follows the hand: grip_frame() gives the
point, axis and reference direction where the tool's handle goes, measured on the skinned glove in the shape."""

import json
import math
import os

import numpy as np
from mathutils import Matrix, Quaternion, Vector

import armgeo as G
import armrig as AR
import grips as GR

HERE = os.path.dirname(os.path.abspath(__file__))
FINGERS4 = ("Index", "Middle", "Ring", "Pinky")
_LIB = None


def lib():
    global _LIB
    if _LIB is None:
        with open(os.path.join(HERE, "hand_shapes.json")) as f:
            _LIB = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    return _LIB


def closing(name, diameter_mm):
    """The closing parameter (0 open, 1 closed) of a shape for a handle of `diameter_mm`."""
    sh = lib()[name]
    if "diameter_mm" not in sh or diameter_mm is None:
        return 1.0
    if "inscribed_radius_mm" in sh:
        # measured once with stage shapes --calib: the fist's largest empty circle at closing 0, 0.1 .. 1; the closing
        # that leaves the bar 0.3 mm of room is interpolated
        R = sh["inscribed_radius_mm"]
        r = diameter_mm / 2.0 + 0.3
        if r >= R[0]:
            return 0.0
        for k in range(len(R) - 1):
            if R[k] >= r >= R[k + 1]:
                return (k + (R[k] - r) / (R[k] - R[k + 1])) / (len(R) - 1)
        return 1.0
    d0, d1 = sh["diameter_mm"]
    return max(0.0, min(1.0, (d0 - diameter_mm) / (d0 - d1)))


def angles(name, diameter_mm=None, c=None):
    """{'fingers': {n: [mcp, pip, dip]}, 'spread': {n: deg}, 'thumb': [cmc, abd, mcp, ip, roll], 'contact': [...]}"""
    sh = lib()[name]
    rel = lib()["relaxed"]
    if "open" in sh:
        c = closing(name, diameter_mm) if c is None else c
        f = {n: [a + c * (b - a) for a, b in zip(sh["open"]["fingers"][n], sh["closed"]["fingers"][n])]
             for n in sh["open"]["fingers"]}
        t = [a + c * (b - a) for a, b in zip(sh["open"]["thumb"], sh["closed"]["thumb"])]
    else:
        f = {n: list(v) for n, v in sh["fingers"].items()}
        t = list(sh["thumb"])
    contact = sh.get("contact", [])
    shaped = sh.get("shaped", contact)        # the digits the shape poses; the rest take the relaxed curl
    for n in FINGERS4:
        if n not in shaped and name != "relaxed":
            f[n] = list(rel["fingers"][n])
    if "Thumb" not in shaped and name != "relaxed" and name not in ("press", "hook", "flat"):
        t = list(rel["thumb"])
    return {"fingers": f, "spread": dict(sh.get("spread", rel["spread"])), "thumb": t, "contact": list(contact),
            "closing": round(closing(name, diameter_mm), 3) if "open" in sh else None}


def apply(rots, side, name, diameter_mm=None, c=None):
    a = angles(name, diameter_mm, c)
    for n in FINGERS4:
        AR.set_finger(rots, side, n, tuple(a["fingers"][n]), AR.mirror_spread(side, a["spread"].get(n, 0.0)))
    cmc, abd, mcp, ip, roll = a["thumb"]
    rots["Thumb_Roll" + side] = Quaternion(Vector((0, 1, 0)), math.radians(AR.mirror_spread(side, roll)))
    rots["Thumb_01" + side] = AR.finger_rot(cmc, AR.mirror_spread(side, abd))
    rots["Thumb_02" + side] = AR.finger_rot(mcp)
    rots["Thumb_03" + side] = AR.finger_rot(ip)
    return a


# ---------------------------------------------------------------------------------------------------- grip frames
# Measured with the hand at its bind (hand frame = rig frame shifted to the wrist) and carried by the hand's pose.

AXIS = {"power": (-1.0, 0.30, 0.0), "hook": (-1.0, 0.05, 0.0)}
NOMINAL = {"power": (-5.0, 62.0, -20.0), "hook": (-6.0, 103.0, -12.0)}


def _hand_only(rots, side):
    r = {k: v for k, v in rots.items() if k.endswith(side) and any(k.startswith(p) for p in FINGERS4 + ("Thumb",))}
    return r


def _bind_points(skin, arm, rots, side, bones):
    pose = AR.fk(arm, _hand_only(rots, side), {}, skin.rest)
    idx = skin.verts_of(bones)
    return skin.deform(pose, idx)


def bar_frame_bind(skin, arm, rots, side, name, diameter_mm):
    """Power and hook: the bar axis is fixed in the hand (across the palm, or across the proximal phalanges); its
    centre is the largest empty circle in the shaped fist round the nominal channel, seen along the axis. Returns
    (centre, axis, up) in bind space and the inscribed radius (mm): less than the bar's radius means the shape is too
    closed for that bar (penetration), more means a gap."""
    best_all = None
    for tilt in ((0.0, 0.0), (0.15, 0.0), (-0.15, 0.0), (0.3, 0.0), (0.0, 0.12), (0.0, -0.12), (0.15, 0.12), (0.15, -0.12)):
        ax0 = Vector(AXIS[name])
        ax0 = Vector((ax0.x, ax0.y + tilt[0], ax0.z + tilt[1]))
        res = _bar_fit(skin, arm, rots, side, name, ax0)
        if best_all is None or res[3] > best_all[3]:
            best_all = res
    return best_all


def _bar_fit(skin, arm, rots, side, name, ax0):
    d = GR.hand_dir(tuple(ax0), side)
    bones = [f"Hand{side}"] + [f"{n}_0{k}{side}" for n in FINGERS4 for k in (1, 2, 3)] + [f"Thumb_01{side}"]
    P = _bind_points(skin, arm, rots, side, bones)
    nom = np.array(AR.hand_to_bind(NOMINAL[name], side))
    dn = np.array(d)
    # in the plane normal to the axis: u (distal-ish) and w (dorsal)
    w = np.array([0.0, 0.0, 1.0])
    u = np.cross(w, dn)
    u /= np.linalg.norm(u)
    w = np.cross(dn, u)
    rel = P - nom
    along = rel @ dn
    sel = np.abs(along) < 0.045
    Q = np.stack([rel[sel] @ u, rel[sel] @ w], 1)
    best = None
    for a in np.arange(-0.018, 0.0181, 0.001):
        for b in np.arange(-0.022, 0.0101, 0.001):
            r = np.sqrt(((Q - [a, b]) ** 2).sum(1)).min()
            if best is None or r > best[0]:
                best = (r, a, b)
    r, a, b = best
    # refine
    for a2 in np.arange(a - 0.001, a + 0.00101, 0.0002):
        for b2 in np.arange(b - 0.001, b + 0.00101, 0.0002):
            r2 = np.sqrt(((Q - [a2, b2]) ** 2).sum(1)).min()
            if r2 > best[0]:
                best = (r2, a2, b2)
    r, a, b = best
    c = nom + u * a + w * b
    return Vector(tuple(c)), d, Vector((0, 0, 1)), r * 1000.0


def pad_frame_bind(skin, arm, rots, side, name):
    """Pen: the handle between the thumb pad and the index pad, running from the web out between them. Press: the
    index pad. Returns (point, axis, up) and the pad gap (mm)."""
    pose = AR.fk(arm, _hand_only(rots, side), {}, skin.rest)

    def pad(n, frac):
        b = f"{n}_03{side}"
        m = pose[b]
        y = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
        z = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
        L = arm.data.bones[b].length
        c = m.translation + y * (L * frac)
        idx = skin.verts_of([b])
        pts = skin.deform(pose, idx)
        rel = pts - np.array(c)
        sel = np.abs(rel @ np.array(y)) < L * 0.25
        k = np.argmin(np.where(sel, rel @ np.array(z), 1e9))
        return Vector(pts[k]), y, z

    ip, iy, iz = pad("Index", 0.55)
    if name == "press":
        return ip, iy, -iz, 0.0
    tp, ty, tz = pad("Thumb", 0.55)
    c = (ip + tp) * 0.5
    web = AR.hand_to_bind((-40.0, 74.0, -6.0), side)
    ax = (c - web).normalized()
    return c, ax, GR.hand_dir((0, 0, 1), side), (ip - tp).length * 1000.0


def _pad(skin, arm, pose, side, n, frac):
    b = f"{n}_03{side}"
    m = pose[b]
    y = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
    z = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
    L = arm.data.bones[b].length
    c = m.translation + y * (L * frac)
    idx = skin.verts_of([b])
    pts = skin.deform(pose, idx)
    rel = pts - np.array(c)
    sel = np.abs(rel @ np.array(y)) < L * 0.25
    k = np.argmin(np.where(sel, rel @ np.array(z), 1e9))
    return Vector(pts[k]), y, z


def knob_frame_bind(skin, arm, rots, side, diameter_mm):
    """Knob (round 3c): a ball held by the thumb, index and middle pads. The ball's centre is the point a radius in
    from each pad (the pad's own inward normal), averaged; the axis runs from that centre out to the palm (a spoke or a
    stem leaves the ball on the fingertips' side, opposite the axis). Returns (centre, axis, up) and the pads' spread
    from the ball's surface (mm, mean absolute)."""
    pose = AR.fk(arm, _hand_only(rots, side), {}, skin.rest)
    r = (diameter_mm or 30.0) / 2000.0
    pads = [_pad(skin, arm, pose, side, n, 0.55) for n in ("Index", "Middle", "Thumb")]
    c = sum((p - z * r for p, y, z in pads), Vector()) / 3.0
    for _ in range(20):
        # least squares: the centre a radius from all three pads
        g = sum((((c - p).length - r) * (c - p).normalized() for p, y, z in pads), Vector())
        c = c - g * 0.5
    palm = Vector(AR.hand_to_bind((-6.0, 58.0, 0.0), side))
    a = (palm - c).normalized()
    u = GR.hand_dir((0, 1, 0), side)
    u = (u - a * u.dot(a)).normalized()
    err = sum(abs((p - c).length - r) for p, y, z in pads) / 3.0
    return c, a, u, err * 1000.0


def palm_frame_bind(skin, arm, rots, side):
    """Cup and flat: the palm's surface point under the middle metacarpal, the palm normal (out of the palm) and the
    fingers' direction."""
    P = _bind_points(skin, arm, rots, side, [f"Hand{side}"])
    c = np.array(AR.hand_to_bind((-6.0, 58.0, 0.0), side))
    sel = np.sqrt(((P[:, :2] - c[:2]) ** 2).sum(1)) < 0.012
    z = P[sel][:, 2].min() if sel.any() else c[2] - 0.019
    return Vector((c[0], c[1], z)), Vector((0, 0, -1)), GR.hand_dir((0, 1, 0), side)


def grip_frame(ctx, side, name, diameter_mm=None):
    """The shape's grip frame in armature space for the hand's current pose: (point, axis, up, measure)."""
    if name in ("power", "hook"):
        c, a, u, m = bar_frame_bind(ctx.skin, ctx.arm, ctx.rots, side, name, diameter_mm)
    elif name in ("pen", "press"):
        c, a, u, m = pad_frame_bind(ctx.skin, ctx.arm, ctx.rots, side, name)
    elif name == "knob":
        c, a, u, m = knob_frame_bind(ctx.skin, ctx.arm, ctx.rots, side, diameter_mm)
    else:
        c, a, u = palm_frame_bind(ctx.skin, ctx.arm, ctx.rots, side)
        m = 0.0
    pose = ctx.pose()
    S = pose["Hand" + side] @ ctx.rest["Hand" + side].inverted()
    R = S.to_3x3()
    return S @ c, (R @ a).normalized(), (R @ u).normalized(), m


def attach(obj, p_loc, a_loc, r_loc, pt, a_w, r_w):
    """Set obj.matrix_world so that its local point p_loc lands on pt, its local axis a_loc on a_w and the local
    reference r_loc (made square to a_loc) toward r_w (made square to a_w). Blender world coordinates."""
    A = GR.frame3(Vector(a_loc), Vector(r_loc))
    B = GR.frame3(Vector(a_w), Vector(r_w))
    R = (B @ A.transposed()).to_4x4()
    obj.matrix_world = Matrix.Translation(Vector(pt)) @ R @ Matrix.Translation(-Vector(p_loc))