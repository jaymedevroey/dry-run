"""First-person arms, geometry (Batch11). Right arm authored, left arm mirrored.

Organic form by script: a planned-topology control cage (rings placed on a joint skeleton from published hand
dimensions), Catmull-Clark subdivided twice over:
    low  = cage at subdivision level 1 with the vertices on the limit surface: every cage ring is a loop and the
           subdivision adds one loop between each pair, so every finger joint, the wrist and the elbow carry three loops
    high = the same cage at level 4 plus displacement fields (armdetail.py): knuckle pad, palm and finger pads, joint
           creases, sleeve compression folds, the cuff strap
The low lies on the smooth limit surface the high is displaced from, so the cage bake sees only the displacement.

Hand frame (mm): origin at the wrist centre, +Y distal, +Z dorsal, +X to the little finger (right hand palm down: the
thumb is on -X). In the bind pose the hand frame is the rig frame shifted to WRIST_BIND (no rotation).

Dimensions: Greiner, T. M. (1991), Hand anthropometry of U.S. Army personnel, Natick TR-92/011 (DTIC ADA244533),
male means (mm): hand length 194.1, hand breadth (metacarpale) 90.4, palm length 110.5, digit lengths 1 to 5: 69.7,
75.3, 83.8, 79.2, 64.7; PIP breadth digits 2 to 5: 23.0, 22.5, 21.4, 19.2; DIP breadth 20.1, 19.8, 18.5, 17.4; thumb IP
breadth 24.0; wrist breadth 65.8; wrist circumference 174.3. Glove: 1.5 mm added per side (synthetic leather and lining).
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector

MM = 0.001
GLOVE = 1.5

# Bind pose in the rig frame (Blender metres, root at the camera: +Y forward, +Z up, +X right).
SHOULDER_BIND = Vector((0.19, 0.0, -0.23))
ELBOW_BIND = Vector((0.19, 0.0, -0.53))
WRIST_BIND = Vector((0.19, 0.265, -0.53))
FOREARM_MM = 265.0

FINGERS = ("Index", "Middle", "Ring", "Pinky")
# MCP centre (hand frame mm), yaw (deg, + to the little-finger side), phalanx lengths (joint to joint, the last to the
# glove tip), PIP and DIP half breadths with the glove. The lengths split Greiner's crotch-to-tip digit lengths, plus
# the 20 to 24 mm from the MCP centre to the crotch, about 0.46 / 0.29 / 0.25.
FDATA = {
    "Index":  dict(mcp=(-29.0, 87.0, 0.0), yaw=-5.0, L=(45.0, 28.0, 24.5), pip=13.0, dip=11.5),
    "Middle": dict(mcp=(-9.5, 91.0, 1.0), yaw=-1.0, L=(49.0, 31.0, 26.5), pip=12.75, dip=11.4),
    "Ring":   dict(mcp=(9.5, 88.0, -0.5), yaw=4.0, L=(46.5, 29.5, 25.0), pip=12.2, dip=10.75),
    "Pinky":  dict(mcp=(27.0, 80.0, -3.5), yaw=10.0, L=(38.5, 24.5, 21.0), pip=11.1, dip=10.2),
}
# Thumb: CMC, MCP, IP, tip (hand frame mm) and the nail direction before it is made square to the bone.
# Round 2: the chain sits palmar of the index metacarpal (MCP at z -30, was -19) so the pad can oppose the fingers; the
# opposition itself is a roll of Thumb_01 (0 to 70 degrees) solved per grip.
THUMB = dict(cmc=(-23.0, 21.0, -17.0), mcp=(-49.0, 54.0, -30.0), ip=(-63.0, 82.0, -33.0), tip=(-71.0, 107.0, -35.0),
             nail=(-0.80, 0.10, 0.58))


def _comp(n):
    """Cage radius / limit radius of a regular n-gon ring under Catmull-Clark: 6 / (4 + 2 cos(2 pi / n))."""
    return 6.0 / (4.0 + 2.0 * math.cos(2.0 * math.pi / n))


def V(*a):
    return np.array(a, dtype=float)


def _norm(v):
    return v / np.linalg.norm(v)


def finger_frame(name):
    d = FDATA[name]
    yaw = math.radians(d["yaw"])
    y = V(math.sin(yaw), math.cos(yaw), 0.0)
    z = V(0.0, 0.0, 1.0)
    x = np.cross(y, z)
    return V(*d["mcp"]), x, y, z


def finger_joints(name):
    o, x, y, z = finger_frame(name)
    L = FDATA[name]["L"]
    return [o, o + y * L[0], o + y * (L[0] + L[1]), o + y * sum(L)]


def thumb_joints():
    return [V(*THUMB[k]) for k in ("cmc", "mcp", "ip", "tip")]


def thumb_nail(axis):
    n = V(*THUMB["nail"])
    n = n - axis * np.dot(n, axis)
    return _norm(n)


# ---------------------------------------------------------------------------------------------------- cage

class Cage:
    """Vertices (hand frame, mm) with bone weights (bone names without side) and a region tag; quads by index."""

    def __init__(self):
        self.co, self.w, self.tag, self.faces = [], [], [], []

    def v(self, co, weights, tag=""):
        self.co.append(np.array(co, dtype=float))
        self.w.append(dict(weights))
        self.tag.append(tag)
        return len(self.co) - 1

    def quad(self, a, b, c, d):
        self.faces.append((a, b, c, d))

    def band(self, r0, r1):
        n = len(r0)
        for i in range(n):
            j = (i + 1) % n
            self.quad(r0[i], r0[j], r1[j], r1[i])

    def face(self, *ids):
        self.faces.append(tuple(ids))

    def cap(self, ring, centre):
        n = len(ring)
        for i in range(0, n, 2):
            self.quad(ring[i], ring[(i + 1) % n], ring[(i + 2) % n], centre)


# Palm ring order (12): D0..D4 (dorsal, index edge to little edge), S_l, P4..P0, S_i.
def P_IDX(k):
    return 10 - k


S_L, S_I = 5, 11
ROW_Y = [None, 66.0, 44.0, 22.0, 0.0, -20.0, -45.0, -68.0, -88.0]
WRIST_RINGS = {4: (35.0, 22.0, 0.0), 5: (35.0, 23.0, 0.5), 6: (35.5, 24.5, 1.0), 7: (35.5, 25.5, 1.0), 8: (35.0, 25.5, 1.0)}
ROW0 = dict(Dx=[-43.0, -20.0, -0.5, 18.5, 36.0], Dy=[83.0, 86.0, 86.0, 82.0, 74.0], Dz=[11.0, 14.5, 15.5, 14.0, 10.5],
            Px=[-41.0, -20.0, -0.5, 18.0, 35.0], Py=[93.0, 99.0, 98.0, 93.0, 84.0], Pz=[-14.0, -15.5, -15.5, -15.0, -13.0],
            Sl=(40.5, 70.0, -3.0), Si=(-47.5, 78.0, -2.0))
WEB = {1: (-20.0, 110.0, -3.0), 2: (-0.5, 111.0, -3.0), 3: (18.5, 105.0, -3.5)}


def _ellipse_ring(rx, rz, y, dz=0.0):
    return [V(rx * math.cos(math.radians(150 - 30 * i)), y, dz + rz * math.sin(math.radians(150 - 30 * i)))
            for i in range(12)]


def palm_rows():
    """Target (limit) positions of the 12 ring vertices of rows 0 (knuckles) to 8 (cuff end)."""
    rows = {}
    r0 = [None] * 12
    for k in range(5):
        r0[k] = V(ROW0["Dx"][k], ROW0["Dy"][k], ROW0["Dz"][k])
        r0[P_IDX(k)] = V(ROW0["Px"][k], ROW0["Py"][k], ROW0["Pz"][k])
    r0[S_L] = V(*ROW0["Sl"])
    r0[S_I] = V(*ROW0["Si"])
    rows[0] = r0
    for r in range(4, 9):
        rx, rz, dz = WRIST_RINGS[r]
        rows[r] = _ellipse_ring(rx, rz, ROW_Y[r], dz)
    for r in (1, 2, 3):
        t = r / 4.0
        ring = []
        for i in range(12):
            p = r0[i] * (1 - t) + rows[4][i] * t
            p[1] = ROW_Y[r] + (r0[i][1] - 86.0) * (1 - t) * 0.35
            ring.append(p)
        s = math.sin(math.pi * t)
        for k in range(5):           # dorsal arch over the metacarpals
            ring[k][2] += [1.0, 2.5, 3.0, 2.5, 1.0][k] * s
        ring[P_IDX(4)][2] -= 4.5 * math.sin(math.pi * min(1.0, t * 1.3))   # hypothenar
        ring[P_IDX(4)][0] += 1.5
        ring[S_L][0] += 2.0 * s
        ring[P_IDX(3)][2] -= 1.5 * s
        ring[P_IDX(2)][2] += 1.5 * s   # the hollow of the palm
        rows[r] = ring
    return rows


def _fingers_at(k):
    """Fingers on either side of boundary column k (0 = index edge, 4 = little edge)."""
    return [FINGERS[j] for j in (k - 1, k) if 0 <= j <= 3]


def build_right_glove_cage():
    g = Cage()
    rows = palm_rows()
    comp12 = _comp(12)
    ring_ids = {}
    for r in range(9):
        pts = rows[r]
        c = sum(pts) / len(pts)
        ids = []
        for i, p in enumerate(pts):
            q = c + (p - c) * V(comp12, 1.0, comp12)
            if r == 0:
                if i in (S_L, S_I):
                    wt = {"Hand": 0.7, ("Pinky_01" if i == S_L else "Index_01"): 0.3}
                else:
                    k = i if i < 5 else 10 - i
                    fl = _fingers_at(k)
                    wt = {"Hand": 0.55}
                    for f in fl:
                        wt[f + "_01"] = 0.45 / len(fl)
            elif r <= 3:
                wt = {"Hand": 1.0}
            elif r == 4:
                wt = {"Hand": 0.5, "LowerArmTwist": 0.5}
            elif r == 5:
                wt = {"Hand": 0.15, "LowerArmTwist": 0.85}
            else:
                wt = {"LowerArmTwist": 1.0}
            ids.append(g.v(q, wt, "palm" if r < 4 else "cuff"))
        ring_ids[r] = ids
    # palm bands, leaving the thumb hole: ring positions {P1, P0, S_i} x rows {1, 2, 3}
    hole_faces = {(1, P_IDX(1)), (1, P_IDX(0)), (2, P_IDX(1)), (2, P_IDX(0))}
    for r in range(8):
        for i in range(12):
            if (r, i) in hole_faces:
                continue
            j = (i + 1) % 12
            g.quad(ring_ids[r][i], ring_ids[r][j], ring_ids[r + 1][j], ring_ids[r + 1][i])
    g.cap(ring_ids[8], g.v(V(0.0, ROW_Y[8] - 2.0, 1.0), {"LowerArmTwist": 1.0}, "cuff"))
    unused = {ring_ids[2][P_IDX(0)]}
    hole = [ring_ids[1][P_IDX(1)], ring_ids[1][P_IDX(0)], ring_ids[1][S_I], ring_ids[2][S_I], ring_ids[3][S_I],
            ring_ids[3][P_IDX(0)], ring_ids[3][P_IDX(1)], ring_ids[2][P_IDX(1)]]

    # ---- fingers: the 6-vertex port on the palm's front edge, then 8-vertex rings (round 2: 6 carried only a tube).
    # The port-to-ring band has two pentagons (top and bottom edges split in two), the rest quads.
    comp8f = _comp(8)
    angles8 = (135, 90, 45, 0, -45, -90, -135, 180)
    webs = {}
    for k, p in WEB.items():
        a, b = FINGERS[k - 1], FINGERS[k]
        webs[k] = g.v(V(*p), {"Hand": 0.3, a + "_01": 0.35, b + "_01": 0.35}, "web")
    for fi, name in enumerate(FINGERS):
        d = FDATA[name]
        o, x, y, z = finger_frame(name)
        L = d["L"]
        k0, k1 = fi, fi + 1
        port = [ring_ids[0][k0], ring_ids[0][k1], ring_ids[0][S_L] if k1 == 4 else webs[k1],
                ring_ids[0][P_IDX(k1)], ring_ids[0][P_IDX(k0)], ring_ids[0][S_I] if k0 == 0 else webs[k0]]
        pip, dip = d["pip"], d["dip"]
        shaft1 = pip - 0.9            # joints 1.5 to 2 mm wider than the shafts between them
        shaft2 = 0.5 * (pip + dip) - 1.0
        shaft3 = dip - 0.7
        stations = [  # (s from MCP, half width, half depth, dz, dorsal bump mm, weights)
            (0.10 * L[0], pip + 1.6, pip * 0.90, 1.0, 2.6, {"Hand": 0.35, name + "_01": 0.65}),   # metacarpal head
            (0.55 * L[0], shaft1, shaft1 * 0.84, 0.0, 0.0, {name + "_01": 1.0}),
            (L[0], pip + 0.4, pip * 0.84, 0.8, 2.4, {name + "_01": 0.5, name + "_02": 0.5}),
            (L[0] + 0.5 * L[1], shaft2, shaft2 * 0.82, 0.0, 0.0, {name + "_02": 1.0}),
            (L[0] + L[1], dip + 0.3, dip * 0.84, 0.5, 1.5, {name + "_02": 0.5, name + "_03": 0.5}),
            (L[0] + L[1] + 0.45 * L[2], shaft3 + 0.4, shaft3 * 0.86, -0.6, 0.0, {name + "_03": 1.0}),
            (L[0] + L[1] + 0.86 * L[2], dip * 0.93, dip * 0.76, -0.7, 0.0, {name + "_03": 1.0}),
        ]
        prev = None
        for si, (s, rx, rz, dz, bump, wt) in enumerate(stations):
            c = o + y * s + z * dz
            ring = []
            for a in angles8:
                ar = math.radians(a)
                sn = math.sin(ar)
                zz = rz * sn * (0.85 if sn < 0 else 1.0)           # palmar side flattened
                if a == 90:
                    zz += bump                                       # knuckle over the joint
                elif a in (135, 45):
                    zz += bump * 0.35
                ring.append(g.v(c + x * (rx * comp8f * math.cos(ar)) + z * (zz * comp8f), wt, "finger"))
            if prev is None:
                A, B = port, ring
                g.face(A[0], A[1], B[2], B[1], B[0])
                g.face(A[1], A[2], B[3], B[2])
                g.face(A[2], A[3], B[4], B[3])
                g.face(A[3], A[4], B[6], B[5], B[4])
                g.face(A[4], A[5], B[7], B[6])
                g.face(A[5], A[0], B[0], B[7])
            else:
                g.band(prev, ring)
            prev = ring
        # a glove's fingertip is blunter than a finger's: the seam round the tip squares it off
        g.cap(prev, g.v(o + y * (sum(L) + 1.8) - z * 1.0, {name + "_03": 1.0}, "finger"))

    # ---- thumb: 8-vertex rings out of the hole in the thenar
    comp8 = _comp(8)
    Tj = thumb_joints()
    hpts = [g.co[i] for i in hole]
    hc = sum(hpts) / 8.0
    nh = _norm(np.cross(hpts[2] - hpts[6], hpts[0] - hpts[4]))
    if np.dot(nh, hc - V(0.0, 45.0, 0.0)) < 0:
        nh = -nh
    a1 = _norm(Tj[1] - hc)
    n1 = thumb_nail(a1)
    l1 = np.cross(a1, n1)
    ang = [math.atan2(np.dot(p - hc, n1), np.dot(p - hc, l1)) for p in hpts]
    dsum = sum(((ang[(k + 1) % 8] - ang[k] + math.pi) % (2 * math.pi)) - math.pi for k in range(8))
    sgn = 1.0 if dsum > 0 else -1.0
    phis = [ang[0] + sgn * k * math.pi / 4 for k in range(8)]
    tstations = [  # (centre, axis, rl, rn, weights)
        (0.5 * (hc + Tj[1]) + nh * 4.0, a1, 17.0, 15.0, {"Thumb_01": 0.75, "Hand": 0.25}),
        (Tj[1], _norm(Tj[2] - hc), 13.0, 11.5, {"Thumb_01": 0.5, "Thumb_02": 0.5}),
        (Tj[1] + (Tj[2] - Tj[1]) * 0.5, _norm(Tj[2] - Tj[1]), 12.3, 10.6, {"Thumb_02": 1.0}),
        (Tj[2], _norm(Tj[3] - Tj[1]), 13.0, 10.6, {"Thumb_02": 0.5, "Thumb_03": 0.5}),
        (Tj[2] + (Tj[3] - Tj[2]) * 0.45, _norm(Tj[3] - Tj[2]), 12.2, 9.9, {"Thumb_03": 1.0}),
        (Tj[2] + (Tj[3] - Tj[2]) * 0.80, _norm(Tj[3] - Tj[2]), 10.2, 8.2, {"Thumb_03": 1.0}),
    ]
    prev = hole
    for c, ax, rl, rn, wt in tstations:
        n = thumb_nail(ax)
        l = np.cross(ax, n)
        ring = [g.v(c + l * (rl * comp8 * math.cos(phi)) + n * (rn * comp8 * math.sin(phi)), wt, "thumb") for phi in phis]
        g.band(prev, ring)
        prev = ring
    a3 = _norm(Tj[3] - Tj[2])
    g.cap(prev, g.v(Tj[3] + a3 * 3.0 - thumb_nail(a3) * 1.0, {"Thumb_03": 1.0}, "thumb"))
    return g, unused


# ---------------------------------------------------------------------------------------------------- sleeve

ELBOW_RC = 60.0          # radius of the sleeve's centre line round the elbow (mm)
SLEEVE_HEM_Y = -35.0
RIB_END_Y = -90.0


def _fore_weights(y):
    t = min(1.0, max(0.0, (-y) / FOREARM_MM))
    if t < 0.55:
        return {"LowerArmTwist": 1.0 - t / 0.55 * 0.5, "LowerArm": t / 0.55 * 0.5}
    u = min(1.0, (t - 0.55) / 0.35)
    return {"LowerArmTwist": 0.5 - 0.5 * u, "LowerArm": 0.5 + 0.5 * u}


def sleeve_rings():
    """(centre, x axis, z axis, rx, rz, weights, tag) from the hem inside the cuff to the upper-arm stub."""
    out = []
    X = V(1.0, 0.0, 0.0)
    Z = V(0.0, 0.0, 1.0)
    # round 2: the shell tapers about 18 % from the elbow (rx 53) to the cuff (rx 43.5) instead of staying a hose
    for y, rx, rz, tag, dz in ((-48.0, 37.6, 30.6, "hem_in", 1.0), (-36.0, 38.8, 32.0, "hem", 1.0),
                               (-35.0, 40.0, 33.0, "rib", 1.0), (-62.0, 40.2, 33.0, "rib", 1.0),
                               (-89.0, 40.4, 33.5, "rib", 1.0), (-91.5, 43.5, 37.5, "shell", 1.5),
                               (-112.0, 44.0, 38.5, "shell", 1.5), (-150.0, 46.5, 41.0, "shell", 1.0),
                               (-185.0, 49.5, 44.0, "shell", 0.0)):
        out.append((V(0.0, y, dz), X, Z, rx, rz, _fore_weights(y), tag))
    C = V(0.0, -FOREARM_MM + ELBOW_RC, ELBOW_RC)
    for k, (deg, rx, rz) in enumerate(((0.0, 52.0, 46.5), (30.0, 54.0, 49.5), (60.0, 56.0, 52.5), (90.0, 57.0, 54.5))):
        a = math.radians(deg)
        c = C + ELBOW_RC * V(0.0, -math.sin(a), -math.cos(a))
        z_axis = V(0.0, math.sin(a), math.cos(a))
        w = {"LowerArm": 1.0 - a / (math.pi / 2), "UpperArm": a / (math.pi / 2)}
        out.append((c, X, z_axis, rx, rz, w, "shell"))
    E = V(0.0, -FOREARM_MM, 0.0)
    # the upper arm to the shoulder: seen when the view looks down at a lock or a pane
    # round 2: two rings fewer on the upper arm (no first-person frame shows it), paid into the fingers
    for zz, rx, rz in ((130.0, 60.0, 57.5), (250.0, 61.0, 59.5), (285.0, 55.0, 55.0)):
        out.append((E + V(0.0, 0.0, zz), X, V(0.0, 1.0, 0.0), rx, rz, {"UpperArm": 1.0}, "shell"))
    return out


def build_right_sleeve_cage():
    s = Cage()
    comp = _comp(12)
    rings = []
    for c, X, Z, rx, rz, wt, tag in sleeve_rings():
        ids = []
        for i in range(12):
            a = math.radians(150 - 30 * i)
            ids.append(s.v(c + X * (rx * comp * math.cos(a)) + Z * (rz * comp * math.sin(a)), wt, tag))
        rings.append(ids)
    for r in range(len(rings) - 1):
        s.band(rings[r], rings[r + 1])
    last = rings[-1]
    cen = sum(s.co[i] for i in last) / 12.0
    s.cap(last, s.v(cen + V(0.0, -3.0, 2.0), {"UpperArm": 1.0}, "shell"))
    return s


# ---------------------------------------------------------------------------------------------------- objects

def to_bind(p):
    return Vector((p[0] * MM, p[1] * MM, p[2] * MM)) + WRIST_BIND


def cage_object(cage, name, coll, unused=(), side="_R"):
    """Blender object from a Cage in the bind pose (metres) with vertex groups <bone><side>."""
    bm = bmesh.new()
    verts = [bm.verts.new(to_bind(p)) for p in cage.co]
    for f in cage.faces:
        bm.faces.new([verts[i] for i in f])
    for i in unused:
        if not verts[i].link_faces:
            bm.verts.remove(verts[i])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    keep = [i for i in range(len(cage.co)) if i not in unused]
    groups = {}
    for new_i, old_i in enumerate(keep):
        for b, wv in cage.w[old_i].items():
            if wv <= 1e-6:
                continue
            if b not in groups:
                groups[b] = ob.vertex_groups.new(name=b + side)
            groups[b].add([new_i], wv, "REPLACE")
    return ob


def subdivided(src, name, coll, level, limit=True):
    ob = bpy.data.objects.new(name, src.data.copy())     # vertex group names live on the mesh (Blender 3+)
    coll.objects.link(ob)
    mod = ob.modifiers.new("Subd", "SUBSURF")
    mod.levels = level
    mod.render_levels = level
    mod.use_limit_surface = limit
    mod.quality = 4
    mod.uv_smooth = "PRESERVE_BOUNDARIES"
    mod.boundary_smooth = "ALL"
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def mirror_object(src, name, coll):
    """Left from right: x -> -x about the rig's centre plane, faces reversed (UVs ride with their loops), groups _R -> _L."""
    me = src.data.copy()
    me.name = name
    bm = bmesh.new()
    bm.from_mesh(me)
    for v in bm.verts:
        v.co.x = -v.co.x
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    for vg in ob.vertex_groups:
        if vg.name.endswith("_R"):
            vg.name = vg.name[:-2] + "_L"
    return ob
