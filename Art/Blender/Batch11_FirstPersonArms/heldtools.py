"""The batch 08 tools as the game holds them (Batch11 review renders and grip fitting).

The rest and work transforms are a port of HeldGearView.Model (Rest, Work, Item.Place) and of GearRigs (DrillRig,
CutterRig) as merged on feature/M6-slice (PR #167, 5ddf439): computed in Unity coordinates with Unity's own conventions
(LookRotation: z = forward, x = up x forward), then carried to Blender by the pipeline's mapping P (Unity x, y, z =
Blender x, z, y), which conjugates every rotation: M_blender = P R P.
"""

import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
EXPORT8 = os.path.join(REPO, "Art", "Export", "Batch08_ToolsGear")
P = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])

VIEW_FOV = 55.0          # HeldGearView.ViewFov (rest)
WORLD_FOV = 75.0         # PlayerFactory camera.fieldOfView (work: the view goes to it)
EYE = 1.65
CROUCH_EYE = 0.95
SHOULDER_H = 1.42        # HeldGearView: player.position + up * 1.42 + right * 0.19
SHOULDER_X = 0.19
REACH = 0.75


def nrm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def look_rotation(f, u):
    z = nrm(f)
    x = nrm(np.cross(u, z))
    y = np.cross(z, x)
    return np.column_stack([x, y, z])


def angle_axis(deg, axis):
    a = nrm(axis)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def u2b(R, t):
    M = Matrix((P @ R @ P).tolist()).to_4x4()
    M.translation = Vector((t[0], t[2], t[1]))
    return M


def b2u_vec(v):
    return np.array([v[0], v[2], v[1]], float)


def u2b_vec(v):
    return Vector((v[0], v[2], v[1]))


# ---------------------------------------------------------------------------------------------------- import

def import_tool(name, coll, materials):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(EXPORT8, name + ".fbx"), use_manual_orientation=True,
                             axis_forward="Z", axis_up="Y", global_scale=1.0, bake_space_transform=False)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        if o.type == "MESH":
            for s in o.material_slots:
                if s.material is None:
                    continue
                base = s.material.name.split(".")[0]
                if base in materials:
                    s.material = materials[base]
    by = {o.name.split(".")[0]: o for o in new}
    root = by[name]
    bpy.context.view_layer.update()
    return Tool(name, root, by)


def _depth(o):
    d = 0
    while o.parent is not None:
        o = o.parent
        d += 1
    return d


class Tool:
    def __init__(self, name, root, objs):
        self.name, self.root, self.objs = name, root, objs
        root.matrix_world = Matrix()
        bpy.context.view_layer.update()
        self.rest_world = {k: o.matrix_world.copy() for k, o in objs.items()}

    def reset(self):
        """Every part back to its export pose with the root at the origin (rigs turn and slide parts)."""
        self.root.matrix_world = Matrix()
        bpy.context.view_layer.update()
        order = sorted(self.objs.items(), key=lambda kv: _depth(kv[1]))
        for k, o in order:
            if o is not self.root:
                o.matrix_world = self.rest_world[k]
                bpy.context.view_layer.update()

    def marker_u(self, name):
        """Marker position in the tool root's Unity space."""
        return b2u_vec(self.rest_world[name].translation)

    def meshes(self):
        return [o for o in self.objs.values() if o.type == "MESH" and not o.hide_render]

    def show(self, on):
        for o in self.objs.values():
            o.hide_render = not on
        if "Cutter_Disc" in self.objs:
            self.objs["Cutter_Disc"].hide_render = True

    def detach(self, part):
        o = self.objs[part]
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
        return o


# ---------------------------------------------------------------------------------------------------- items

class Item:
    """HeldGearView.Item: an object, where it is held (Grip) and its working end (Tip) in its own (Unity) space."""

    def __init__(self, obj, grip, tip, frame, rest_frame=None):
        self.obj, self.grip, self.tip = obj, np.asarray(grip, float), np.asarray(tip, float)
        self.frame = frame
        self.rest_frame = rest_frame if rest_frame is not None else frame

    def place(self, anchor, at, d, up, rest=False):
        R = look_rotation(d, up) @ (self.rest_frame if rest else self.frame).T
        return R, np.asarray(at, float) - R @ anchor


def _local_u(obj, rest_world_obj, p_u_root):
    """A point given in the tool root's Unity space, in `obj`'s own Unity space (at the export pose)."""
    pb = rest_world_obj.inverted() @ u2b_vec(p_u_root)
    return b2u_vec(pb)


ROD_GRIP = np.array([0.0, 0.03, 0.175])    # HeldGearView.Model.RodGrip (cutter space); proposed marker Grip_Carry


def items(tool):
    n = tool.name
    if n == "SM_Tool_LockPick_Set":
        pick = tool.detach("LockPick_Pick_HookShort")
        wr = tool.detach("LockPick_Wrench_BOK")
        rw = tool.rest_world
        pg = _local_u(pick, rw["LockPick_Pick_HookShort"], tool.marker_u("Grip_R_HookShort"))
        pt = _local_u(pick, rw["LockPick_Pick_HookShort"], tool.marker_u("Use_Point_HookShort"))
        it_p = Item(pick, pg, pt, look_rotation(pt - pg, [0, 1, 0]))
        wg = _local_u(wr, rw["LockPick_Wrench_BOK"], tool.marker_u("Grip_L_BOK"))
        wt = _local_u(wr, rw["LockPick_Wrench_BOK"], tool.marker_u("Use_Point_BOK"))
        bend = np.array([wg[0], wg[1], wt[2]])
        it_w = Item(wr, wg, wt, look_rotation(nrm(wt - bend), [0, 1, 0]), look_rotation(nrm(bend - wg), nrm(wt - bend)))
        # the wallet and the other picks stay packed and are not drawn (HeldGearView destroys the instance)
        for k, o in tool.objs.items():
            if o not in (pick, wr) and o.type == "MESH":
                o.hide_render = True
        tool.hidden_parts = [k for k, o in tool.objs.items() if o not in (pick, wr) and o.type == "MESH"]
        return [it_p, it_w]
    if n == "SM_Tool_Crowbar_A":
        g, t = tool.marker_u("Grip_L"), tool.marker_u("Use_Point")
        return [Item(tool.root, g, t, look_rotation(t - g, [0, 1, 0]))]
    if n == "SM_Tool_Drill_Mag_A":
        g = tool.marker_u("Grip_L")
        return [Item(tool.root, g, g + np.array([0, 0, 0.1]), look_rotation([0, 0, 1], [0, 1, 0]))]
    g = ROD_GRIP
    return [Item(tool.root, g, g + np.array([0, 0, -0.1]), look_rotation([0, 0, -1], [0, 1, 0]))]


REST = {  # HeldGearView.Model.Rest: (at, dir, up) in camera space at the view field of view
    ("SM_Tool_LockPick_Set", 0): ((0.135, -0.13, 0.3), (-0.3, 0.42, 1.0), (0.3, 1.0, 0.0)),
    ("SM_Tool_LockPick_Set", 1): ((0.124, -0.142, 0.296), (-0.26, 0.38, 1.0), (-1.0, 0.3, 0.0)),
    ("SM_Tool_Crowbar_A", 0): ((0.26, -0.39, 0.4), (0.1, -1.0, 0.3), (-1.0, 0.0, -0.2)),
    ("SM_Tool_Drill_Mag_A", 0): ((0.26, -0.2, 0.46), (-0.25, -0.05, 1.0), (0.05, 1.0, 0.1)),
    ("SM_Tool_GlassCutter_A", 0): ((0.185, -0.15, 0.32), (-0.18, 0.12, 1.0), (0.05, 1.0, 0.0)),
}


# Proposed rests (Batch11), as ruled after review round 1: lock pick as proposed in round 1; crowbar leaned about 25
# degrees away from the camera and 15 degrees outward (claw in the upper third right of centre, fist in frame); drill
# the game's own rest (a heavy carry by the refitted handle); cutter carried by the knob and head (the knob goes to
# `at`), 0.03 m left of the round 1 proposal.
REST_PROPOSED = {
    ("SM_Tool_LockPick_Set", 0): ((0.115, -0.085, 0.3), (-0.32, 0.45, 1.0), (0.3, 1.0, 0.0)),
    ("SM_Tool_LockPick_Set", 1): ((0.104, -0.097, 0.296), (-0.28, 0.41, 1.0), (-1.0, 0.3, 0.0)),
    ("SM_Tool_Crowbar_A", 0): ((0.2, -0.15, 0.42), (-0.27, -0.88, -0.42), (-1.0, 0.0, 0.6)),
    # drill: the contract's `at` and `up` (3), the drill turned a quarter round about its up so the carry bar runs
    # across the hand. DISAGREES with the contract's `dir` (-0.25, -0.05, 1.0), reported: with the bar running forward
    # along the forearm, no hold with four fingers under the bar keeps the wrist inside its limits from the body-fixed
    # shoulder (three attempts, session 2: palm turned under the bar 45.6 mm inside the top plate; palm over the bar,
    # wrist 71.7 flexion and 36.4 ulnar; free turn scored on depth, the fingers on the column instead of the bar)
    ("SM_Tool_Drill_Mag_A", 0): ((0.26, -0.2, 0.46), (1.0, -0.05, 0.25), (0.05, 1.0, 0.1)),
    ("SM_Tool_GlassCutter_A", 0): ((0.12, -0.115, 0.30), (-0.32, 0.10, 1.0), (0.05, 1.0, 0.0)),
}


def crowbar_work_proposed(tool, its, cam, end_h=1.05, ang_deg=30.0):
    """Proposed crowbar work placement (round 2 ruling): the chisel 12 mm into the latch gap as HeldGearView puts it,
    the bar 30 degrees off the door plane (HeldGearView's angle at progress 0) with its end toward the hinge side (the jamb as the fulcrum; HeldGearView
    lays it the other way, over the frame and the wall, where a player standing at the ruled stance cannot reach it),
    the end (Grip_R) raised to `end_h` (waist height) so a standing player's fists reach it. Returns the camera-space
    (R, t) of the bar."""
    d = BACK_DOOR
    up = np.array([0.0, 1.0, 0.0])
    into = -d["normal"]
    s = door_side()
    a = math.radians(ang_deg)
    dr_h = nrm(into * math.sin(a) + s * math.cos(a))
    it = its[0]
    L = float(np.linalg.norm(it.tip - tool.marker_u("Grip_R")))
    tip_w = d["gap"] + into * 0.012
    tilt = math.asin(max(-0.9, min(0.9, (end_h - tip_w[1]) / L)))
    dr = nrm(dr_h * math.cos(tilt) - up * math.sin(tilt))
    R, t = it.place(it.tip, cam.to_cam(tip_w), cam.dir_to_cam(dr), cam.dir_to_cam(up))
    return [(R, t)]


def rest_pose(tool, its, rest_override=None):
    """Camera-space (R, t) per item at rest (HeldGearView: Rest, then Place(Grip, at, dir, up, rest: true))."""
    out = []
    for i, it in enumerate(its):
        at, d, up = (rest_override or REST)[(tool.name, i)]
        out.append(it.place(it.grip, at, nrm(d), np.asarray(up, float), rest=True))
    return out


# ---------------------------------------------------------------------------------------------------- the world

class Cam:
    """A Unity camera: eye (world), rotation LookRotation(forward, up)."""

    def __init__(self, eye, forward):
        self.eye = np.asarray(eye, float)
        self.R = look_rotation(forward, [0, 1, 0])

    @staticmethod
    def stand_look(feet_xz, eye_h, target):
        eye = np.array([feet_xz[0], eye_h, feet_xz[1]])
        return Cam(eye, nrm(np.asarray(target, float) - eye))

    def to_cam(self, p):
        return self.R.T @ (np.asarray(p, float) - self.eye)

    def dir_to_cam(self, d):
        return self.R.T @ np.asarray(d, float)

    def blender(self):
        return u2b(self.R, self.eye)

    def shoulder(self, side=1.0):
        """The body-fixed shoulder (HeldGearView: player.position + up 1.42 + right 0.19) in camera space."""
        f = self.R[:, 2].copy()
        f[1] = 0.0
        f = nrm(f)
        right = np.cross([0, 1, 0], f)
        feet = self.eye - np.array([0, self.eye[1] - self.feet_y, 0])
        return self.to_cam(feet + np.array([0, SHOULDER_H, 0]) + right * SHOULDER_X * side)

    feet_y = 0.0


# Back door (Batch08 STAND_BackDoor): leaf 3.87 to 4.93 x, alley face at z 14.025, latch on the +x edge; the stand-in's
# euro cylinder is at 0.928 m (the game's HeldGearView.KeywayHeight is 0.98; the stand-in is used as built).
BACK_DOOR = dict(keyway=np.array([4.85, 0.928, 14.025]), gap=np.array([4.934, 0.948, 14.0 + 0.025 * 0.4]),
                 normal=np.array([0.0, 0.0, 1.0]))
# round 2: the animation contract's targets (M6-player-arms-anim 3): the keyway at 0.98 m, 60 mm in from the leaf's
# free edge (x 4.93), the latch gap worked at 1.0 m. The stand-in's cylinder is moved to it (move_keyway).
KEYWAY_STANDIN = BACK_DOOR["keyway"].copy()
BACK_DOOR["keyway"] = np.array([4.87, 0.98, 14.025])
BACK_DOOR["gap"] = np.array([4.934, 1.0, 14.0 + 0.025 * 0.4])


def move_keyway(stands):
    """Move the back door stand-in's euro cylinder and keyway from batch 08's 0.928 m to the contract's keyway."""
    d = BACK_DOOR["keyway"] - KEYWAY_STANDIN
    db = Vector((d[0], d[2], d[1]))
    c = u2b_vec(KEYWAY_STANDIN)
    door = stands.get("STAND_BackDoor")
    if door is not None:
        me = door.data
        M, Mi = door.matrix_world, door.matrix_world.inverted()
        for v in me.vertices:
            w = M @ v.co
            if (Vector((w.x, 0, w.z)) - Vector((c.x, 0, c.z))).length < 0.032 and w.y > c.y - 0.001:
                v.co = Mi @ (w + db)
        me.update()
    k = stands.get("STAND_Keyway")
    if k is not None:
        k.matrix_world = Matrix.Translation(db) @ k.matrix_world
    bpy.context.view_layer.update()
SAFE_POINT = (np.array([8.990, 1.32, 13.17]), np.array([-1.0, 0.0, 0.0]))     # Batch08 drill point, the lock side
PANE_POINT = (np.array([8.56, -0.69, 14.072 + 0.002]), np.array([0.0, 0.0, 1.0]), 0.0898)


def door_side():
    d = BACK_DOOR
    g = d["gap"] - d["keyway"]
    n = d["normal"]
    s = g - n * np.dot(g, n)
    s = s - np.array([0, 1.0, 0]) * s[1]
    return nrm(s)


def work_pose(tool, its, cam, progress=0.5, phase=0.0):
    """HeldGearView.Model.Work at w = 1 for the lock pick and the crowbar (camera space)."""
    d = BACK_DOOR
    point_w = d["keyway"] if tool.name == "SM_Tool_LockPick_Set" else d["gap"]
    point = cam.to_cam(point_w)
    n = cam.dir_to_cam(d["normal"])
    frame_side = cam.dir_to_cam(door_side())
    cam_up = cam.dir_to_cam([0, 1, 0])
    shoulder = cam.shoulder()
    if np.linalg.norm(point - shoulder) > REACH:
        point = shoulder + nrm(point - shoulder) * REACH
    into = -n
    across = nrm(np.cross(n, cam_up))
    up = nrm(np.cross(across, n))
    out = []
    for i, it in enumerate(its):
        if tool.name == "SM_Tool_LockPick_Set" and i == 0:
            dr = nrm(into * 1.0 - across * 0.22 + up * 0.12)
            axis = nrm(np.cross(dr, up))
            dr = angle_axis(math.sin(phase) * 6.0, axis) @ dr
            tip = point + into * (0.018 + 0.004 * math.sin(phase * 2))
            out.append(it.place(it.tip, tip, dr, up))
        elif tool.name == "SM_Tool_LockPick_Set":
            tip = point + into * 0.006 - up * 0.0035
            u2 = angle_axis(-progress * 10.0, into) @ up
            out.append(it.place(it.tip, tip, into, u2))
        else:
            s = frame_side - cam_up * np.dot(frame_side, cam_up)
            s = nrm(s) if np.linalg.norm(s) > 1e-2 else across
            flat_into = nrm(into - cam_up * np.dot(into, cam_up))
            ang = math.radians(30.0 + progress * 20.0)
            dr = nrm(flat_into * math.sin(ang) - s * math.cos(ang))
            tip = point + into * 0.012
            out.append(it.place(it.tip, tip, dr, cam_up))
    return out


def drill_rig(tool, point, normal, progress=0.5):
    """DrillRig.Place and DrillRig.Pose in the world (Unity), applied to the Blender objects. Returns the root (R, t)."""
    up = np.array([0, 1.0, 0]) - normal * np.dot([0, 1.0, 0], normal)
    R = look_rotation(nrm(up), normal)
    tool.root.matrix_world = u2b(R, point)
    bpy.context.view_layer.update()
    stroke, capstan = 0.135, 430.0
    _slide(tool, "Drill_Carriage", np.array([0, -1.0, 0]), progress * stroke)
    _turn(tool, "Drill_Feed_Handles", np.array([1.0, 0, 0]), progress * capstan)
    _turn(tool, "Drill_Magnet_Lever", np.array([-1.0, 0, 0]), 180.0)
    return R, point


def cutter_rig(tool, point, normal, radius, progress=0.5):
    up = np.array([0, 1.0, 0]) - normal * np.dot([0, 1.0, 0], normal)
    R = look_rotation(nrm(up), normal)
    tool.root.matrix_world = u2b(R, point)
    bpy.context.view_layer.update()
    _slide(tool, "Cutter_Head", np.array([0, 0, 1.0]), radius - 0.09)
    _turn(tool, "Cutter_Arm", np.array([0, 1.0, 0]), progress * 360.0)
    return R, point


def _slide(tool, part, axis_root_u, metres):
    o = tool.objs.get(part)
    if o is None:
        return
    root = tool.root.matrix_world
    d = root.to_3x3() @ u2b_vec(axis_root_u)
    mw = o.matrix_world.copy()
    mw.translation += d * metres
    o.matrix_world = mw
    bpy.context.view_layer.update()


def _turn(tool, part, axis_root_u, deg):
    """GearPart.Turn: Unity AngleAxis(deg) about the root axis through the part's pivot; P conjugation flips the sense."""
    o = tool.objs.get(part)
    if o is None:
        return
    root = tool.root.matrix_world
    a = (root.to_3x3() @ u2b_vec(axis_root_u)).normalized()
    piv = o.matrix_world.translation.copy()
    rot = Matrix.Rotation(math.radians(-deg), 4, a)
    o.matrix_world = Matrix.Translation(piv) @ rot @ Matrix.Translation(-piv) @ o.matrix_world
    bpy.context.view_layer.update()


def set_items(its, poses, rig_world):
    """Place each item at its camera-space pose under the camera rig's Blender world matrix."""
    for it, (R, t) in zip(its, poses):
        it.obj.matrix_world = rig_world @ u2b(R, t)
    bpy.context.view_layer.update()
