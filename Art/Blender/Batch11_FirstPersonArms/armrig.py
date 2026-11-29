"""Skeleton, skinning and posing of SK_Player_Arms_A (Batch11).

Bones (names agreed with the held gear view, PR #167), per side _R / _L:
    Root (camera origin, not deforming) > Clavicle > UpperArm > LowerArm > Hand > Thumb_01..03, Index_01..03,
    Middle_01..03, Ring_01..03, Pinky_01..03; LowerArm > LowerArmTwist (deforming helper beside the hand, not its parent:
    it carries TWIST_SHARE of the hand's roll about the forearm so the cuff and sleeve do not candy-wrap);
    Hand > Grip_<side>_Socket (not deforming; posed per action onto the tool marker it holds).
Bone axes: Y along the bone, Z toward the back of the hand (dorsal) on the arm and fingers, the thumb's nail side on the
thumb. Finger flexion is a rotation about the bone's X axis (negative closes the finger on both sides).
"""

import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import armgeo as G

TWIST_SHARE = 0.75
UPPER_M = 0.30
SIDES = ("_R", "_L")


def hand_to_bind(p_mm, side="_R"):
    v = G.to_bind(p_mm)
    if side == "_L":
        v.x = -v.x
    return v


def bone_specs():
    """(name, head, tail, parent, deform, z_axis, connected) for the right side, bind pose, metres."""
    S, E, W = G.SHOULDER_BIND, G.ELBOW_BIND, G.WRIST_BIND
    up = Vector((0, 0, 1))
    out = [("Clavicle", Vector((0.035, 0.0, -0.205)), S.copy(), "Root", False, Vector((0, 1, 0)), False),
           ("UpperArm", S.copy(), E.copy(), "Clavicle", True, Vector((0, 1, 0)), True),
           ("LowerArm", E.copy(), W.copy(), "UpperArm", True, up, True),
           ("LowerArmTwist", E + (W - E) * 0.55, W.copy(), "LowerArm", True, up, False),
           ("Hand", W.copy(), hand_to_bind(G.FDATA["Middle"]["mcp"]), "LowerArm", True, up, True)]
    for name in G.FINGERS:
        J = G.finger_joints(name)
        for k in range(3):
            out.append((f"{name}_0{k + 1}", hand_to_bind(J[k]), hand_to_bind(J[k + 1]),
                        "Hand" if k == 0 else f"{name}_0{k}", True, up, k > 0))
    T = G.thumb_joints()
    # round 2 (animation contract M6-player-arms-anim 1): the opposition roll is its own joint, Thumb_Roll, between Hand
    # and Thumb_01, on the CMC with Thumb_01's axes (15 mm long, no weights: it only carries Thumb_01 round its axis)
    ax0 = G._norm(T[1] - T[0])
    out.append(("Thumb_Roll", hand_to_bind(T[0]), hand_to_bind(T[0] + ax0 * 15.0), "Hand", False,
                Vector(tuple(G.thumb_nail(ax0))), False))
    for k in range(3):
        ax = G._norm(T[k + 1] - T[k])
        nail = Vector(tuple(G.thumb_nail(ax)))
        out.append((f"Thumb_0{k + 1}", hand_to_bind(T[k]), hand_to_bind(T[k + 1]),
                    "Thumb_Roll" if k == 0 else f"Thumb_0{k}", True, nail, k > 0))
    return out


SOCKET_BIND_MM = (-6.0, 62.0, -34.0)      # palm channel of a closed hand round a 30 mm handle (hand frame)


def build_armature(coll):
    arm = bpy.data.armatures.new("SK_Player_Arms_A_Skeleton")
    ob = bpy.data.objects.new("SK_Player_Arms_A", arm)
    coll.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones
    root = eb.new("Root")
    root.head, root.tail = (0, 0, 0), (0, 0.05, 0)
    root.use_deform = False
    for side in SIDES:
        sx = 1.0 if side == "_R" else -1.0
        for name, h, t, parent, deform, z, conn in bone_specs():
            b = eb.new(name + side)
            b.head = Vector((h.x * sx, h.y, h.z))
            b.tail = Vector((t.x * sx, t.y, t.z))
            b.align_roll(Vector((z.x * sx, z.y, z.z)))
            b.parent = eb[parent if parent == "Root" else parent + side]
            b.use_connect = conn
            b.use_deform = deform
        s = eb.new(f"Grip{side}_Socket")
        sp = hand_to_bind(SOCKET_BIND_MM, side)
        s.head = sp
        s.tail = sp + Vector((-0.04 * sx, 0.015, 0.0))      # along the channel toward the index side
        s.align_roll(Vector((0, 0, 1)))
        s.parent = eb["Hand" + side]
        s.use_deform = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def skin(mesh_obj, arm_obj):
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True
    # normalise to 4 influences (Unity's default skin weights)
    me = mesh_obj.data
    names = {g.index: g.name for g in mesh_obj.vertex_groups}
    for v in me.vertices:
        gs = sorted(((g.weight, g.group) for g in v.groups), reverse=True)
        keep = gs[:4]
        tot = sum(w for w, _ in keep) or 1.0
        for w, gi in gs[4:]:
            mesh_obj.vertex_groups[names[gi]].remove([v.index])
        for w, gi in keep:
            mesh_obj.vertex_groups[names[gi]].add([v.index], w / tot, "REPLACE")
    return mod


# ---------------------------------------------------------------------------------------------------- posing

def rest_mats(arm_obj):
    return {b.name: b.matrix_local.copy() for b in arm_obj.data.bones}


def fk(arm_obj, rots, locs=None, rest=None):
    """Armature-space pose matrices from local rotations (matrix_basis) like Blender: pose = parent_pose @
    parent_rest^-1 @ rest @ basis."""
    rest = rest or rest_mats(arm_obj)
    locs = locs or {}
    out = {}
    for b in arm_obj.data.bones:          # parents come before children in this list
        basis = Matrix.Translation(locs.get(b.name, Vector())) @ rots.get(b.name, Quaternion()).to_matrix().to_4x4()
        if b.parent is None:
            out[b.name] = rest[b.name] @ basis
        else:
            out[b.name] = out[b.parent.name] @ rest[b.parent.name].inverted() @ rest[b.name] @ basis
    return out


def local_from_world(arm_obj, name, world, pose, rest):
    """matrix_basis that gives bone `name` the armature-space matrix `world` under the parent's pose."""
    b = arm_obj.data.bones[name]
    p = b.parent
    base = pose[p.name] @ rest[p.name].inverted() @ rest[name] if p else rest[name]
    return base.inverted() @ world


def apply_pose(arm_obj, rots, locs=None):
    for pb in arm_obj.pose.bones:
        pb.rotation_quaternion = rots.get(pb.name, Quaternion())
        pb.location = (locs or {}).get(pb.name, Vector())
        pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()


def frame(y, z, origin):
    """4x4 with bone axes: Y along y, Z toward z (made square), X = Y x Z."""
    y = Vector(y).normalized()
    z = (Vector(z) - y * Vector(z).dot(y)).normalized()
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = origin
    return m


def solve_arm(arm_obj, side, hand_world, shoulder, pole, rots, locs, rest):
    """Clavicle moved so its tail is the shoulder, two-bone IK to the wrist with the elbow toward `pole`, the forearm a
    hinge (its X = the elbow axis), the hand at `hand_world`, the twist helper TWIST_SHARE of the hand's roll.
    Returns a report: reach, elbow flexion (deg), wrist flexion and deviation (deg), forearm roll (deg)."""
    rep = {}
    cl = "Clavicle" + side
    tail_rest = arm_obj.data.bones[cl].tail_local
    locs[cl] = Vector()
    pose = fk(arm_obj, rots, locs, rest)
    # translation in the clavicle's own frame
    delta_arm = shoulder - (pose[cl] @ Vector((0, arm_obj.data.bones[cl].length, 0)))
    locs[cl] = pose[cl].to_3x3().inverted() @ delta_arm
    pose = fk(arm_obj, rots, locs, rest)
    S = pose["UpperArm" + side].translation.copy()
    Wt = hand_world.translation.copy()
    Lu = arm_obj.data.bones["UpperArm" + side].length
    Lf = arm_obj.data.bones["LowerArm" + side].length
    d = (Wt - S).length
    rep["shoulder_to_wrist_m"] = round(d, 4)
    rep["reach_m"] = round(Lu + Lf, 4)
    reachable = d <= Lu + Lf - 0.002
    rep["reachable"] = reachable
    d = min(d, Lu + Lf - 0.002)
    axis = (Wt - S).normalized()
    a = (Lu * Lu + d * d - Lf * Lf) / (2 * Lu * d)
    a = max(-1.0, min(1.0, a))
    ang = math.acos(a)
    pv = (pole - axis * pole.dot(axis)).normalized()
    elbow = S + (axis * math.cos(ang) + pv * math.sin(ang)) * Lu
    wrist = S + axis * d
    ud = (elbow - S).normalized()
    fd = (wrist - elbow).normalized()
    hinge = ud.cross(fd)
    if hinge.length < 1e-6:
        hinge = pv.cross(axis)
    hinge.normalize()
    rep["elbow_flexion_deg"] = round(math.degrees(ud.angle(fd)), 1)
    # UpperArm: Y = ud, X = hinge (sign as in the bind), Z = X x Y
    def xy_frame(y, x, origin):
        z = x.cross(y).normalized()
        m = Matrix((x, y, z)).transposed().to_4x4()
        m.translation = origin
        return m
    up_w = xy_frame(ud, hinge, S)
    rq = local_from_world(arm_obj, "UpperArm" + side, up_w, pose, rest).to_quaternion()
    rots["UpperArm" + side] = rq
    pose = fk(arm_obj, rots, locs, rest)
    lo_w = xy_frame(fd, hinge, pose["UpperArm" + side] @ Vector((0, Lu, 0)))
    rots["LowerArm" + side] = local_from_world(arm_obj, "LowerArm" + side, lo_w, pose, rest).to_quaternion()
    pose = fk(arm_obj, rots, locs, rest)
    # hand: wanted world rotation, at the wrist the IK reached
    hw = hand_world.copy()
    hw.translation = pose["LowerArm" + side] @ Vector((0, Lf, 0))
    rep["hand_miss_mm"] = round((hw.translation - hand_world.translation).length * 1000, 1)
    hl = local_from_world(arm_obj, "Hand" + side, hw, pose, rest).to_quaternion()
    rots["Hand" + side] = hl
    # swing-twist about the forearm axis (local Y)
    q = hl
    tw = Quaternion((q.w, 0.0, q.y, 0.0))
    if tw.magnitude < 1e-9:
        tw = Quaternion()
    tw.normalize()
    swing = q @ tw.inverted()
    roll = 2 * math.degrees(math.atan2(tw.y, tw.w))
    if roll > 180:
        roll -= 360
    rep["forearm_roll_deg"] = round(roll, 1)
    e = swing.to_euler("XYZ")
    rep["wrist_flexion_deg"] = round(math.degrees(e.x), 1)
    rep["wrist_deviation_deg"] = round(math.degrees(e.z), 1)
    rots["LowerArmTwist" + side] = Quaternion(Vector((0, 1, 0)), math.radians(roll * TWIST_SHARE))
    return rep


# ---------------------------------------------------------------------------------------------------- hand shapes

def finger_rot(flex_deg, spread_deg=0.0, roll_deg=0.0):
    """Local rotation of a finger bone: flexion about -X (closes the finger), spread about Z, roll about Y."""
    return (Quaternion(Vector((0, 0, 1)), math.radians(spread_deg)) @
            Quaternion(Vector((1, 0, 0)), math.radians(-flex_deg)) @
            Quaternion(Vector((0, 1, 0)), math.radians(roll_deg)))


def set_finger(rots, side, name, flex, spread=0.0, roll=0.0):
    """flex: (mcp, pip, dip) degrees; spread at the MCP. The thumb's roll goes to its own joint, Thumb_Roll."""
    if name == "Thumb":
        rots[f"Thumb_Roll{side}"] = Quaternion(Vector((0, 1, 0)), math.radians(roll))
        roll = 0.0
    rots[f"{name}_01{side}"] = finger_rot(flex[0], spread, roll)
    rots[f"{name}_02{side}"] = finger_rot(flex[1])
    rots[f"{name}_03{side}"] = finger_rot(flex[2])


def mirror_spread(side, v):
    return v if side == "_R" else -v
