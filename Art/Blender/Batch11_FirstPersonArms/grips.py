"""Grip fitting (Batch11): the hand placed on the handle, the arm solved from the shoulder, each finger curled until
it touches the tool's surface and no further.

Skinning is evaluated here in numpy (linear blend skinning of the low mesh with its own weights, as Unity skins it);
the tool is a BVH of its posed triangles. Signed distance: nearest point on the tool, negative when the arm vertex lies
behind that face (inside). A finger closes by its three joints together (rates MCP 1, PIP 1.15, DIP 0.85 per step);
when a segment touches, the joints from the knuckle up to that segment stop and the joints beyond it keep closing
(the way a hand wraps a handle). Step 1 degree, then a bisection on the last step to 0.05 degree.
"""

import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

import armgeo as G
import armrig as AR

TOUCH_MM = 0.25          # a segment deeper than this is inside the tool
FINGER_MAX = {"mcp": 90.0, "pip": 105.0, "dip": 80.0}       # fp.FINGER_LIMITS (round 2, contract)
THUMB_MAX = (50.0, 55.0, 80.0)                                 # fp.THUMB_LIMITS: CMC flexion, MCP, IP


class Skin:
    def __init__(self, mesh_obj, arm_obj):
        self.arm = arm_obj
        me = mesh_obj.data
        n = len(me.vertices)
        mw = arm_obj.matrix_world.inverted() @ mesh_obj.matrix_world
        co = np.empty(n * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(n, 3)
        R = np.array(mw.to_3x3())
        t = np.array(mw.translation)
        self.v0 = co @ R.T + t
        self.bones = [b.name for b in arm_obj.data.bones]
        bi = {b: i for i, b in enumerate(self.bones)}
        gi = {g.index: bi.get(g.name, -1) for g in mesh_obj.vertex_groups}
        W = np.zeros((n, len(self.bones)))
        for v in me.vertices:
            for g in v.groups:
                j = gi.get(g.group, -1)
                if j >= 0:
                    W[v.index, j] += g.weight
        s = W.sum(1, keepdims=True)
        s[s == 0] = 1
        self.W = W / s
        self.rest = AR.rest_mats(arm_obj)
        self.restinv = {k: v.inverted() for k, v in self.rest.items()}
        self.dominant = np.array([self.bones[i] for i in self.W.argmax(1)])

    def deform(self, pose, idx=None):
        v = self.v0 if idx is None else self.v0[idx]
        W = self.W if idx is None else self.W[idx]
        out = np.zeros_like(v)
        used = np.where(W.sum(0) > 0)[0]
        for j in used:
            S = np.array(pose[self.bones[j]] @ self.restinv[self.bones[j]])
            out += W[:, j:j + 1] * (v @ S[:3, :3].T + S[:3, 3])
        return out

    def verts_of(self, bone_names):
        return np.where(np.isin(self.dominant, list(bone_names)))[0]


class ToolSurface:
    def __init__(self, objs, arm_obj):
        inv = arm_obj.matrix_world.inverted()
        verts, polys = [], []
        self.owner = []
        for o in objs:
            dg = bpy.context.evaluated_depsgraph_get()
            oe = o.evaluated_get(dg)
            me = oe.to_mesh()
            M = inv @ o.matrix_world
            base = len(verts)
            verts.extend([M @ v.co for v in me.vertices])
            polys.extend([[base + i for i in p.vertices] for p in me.polygons])
            self.owner.extend([o.name] * len(me.polygons))
            oe.to_mesh_clear()
        self.bvh = BVHTree.FromPolygons(verts, polys)
        self.n = len(polys)

    def touching(self, pts):
        """Names of the tool parts nearest the deepest point."""
        best, name = 1e9, ""
        for p in pts:
            loc, nor, idx, dist = self.bvh.find_nearest(Vector(p), 0.08)
            if loc is None:
                continue
            s = dist if (Vector(p) - loc).dot(nor) >= 0 else -dist
            if s < best:
                best, name = s, self.owner[idx]
        return name, round(best * 1000, 2)

    RAYS = (Vector((0.577, 0.577, 0.577)), Vector((-0.267, 0.802, -0.535)), Vector((0.802, -0.535, 0.267)))

    def inside_parity(self, p):
        """Inside by ray parity: hits along three fixed rays, inside when at least two are odd (closed tool solids)."""
        odd = 0
        for r in self.RAYS:
            n, o = 0, Vector(p)
            for _ in range(64):
                loc, nor, idx, dist = self.bvh.ray_cast(o, r, 2.0)
                if loc is None:
                    break
                n += 1
                o = loc + r * 1e-5
            odd += n % 2
        return odd >= 2

    def signed(self, pts):
        """Signed distance (mm, negative inside). Near a face the face normal decides; deeper than 2 mm the nearest-face
        normal can point the wrong way on thin parts (a 48.8 mm 'inside' reading on the cutter's 5.5 mm rod, round 1),
        so an inside reading there is confirmed by ray parity."""
        out = np.full(len(pts), 1e3)
        for i, p in enumerate(pts):
            loc, nor, idx, dist = self.bvh.find_nearest(Vector(p), 0.08)
            if loc is None:
                continue
            s = (Vector(p) - loc).dot(nor)
            inside = s < 0
            if inside and dist > 0.002:
                inside = self.inside_parity(p)
            out[i] = -dist if inside else dist
        return out * 1000.0          # mm


def hand_pt(p_mm, side):
    return AR.hand_to_bind(p_mm, side)


def hand_dir(d, side):
    v = Vector(d).normalized()
    if side == "_L":
        v.x = -v.x
    return v


def frame3(a, b):
    a = a.normalized()
    b = (b - a * b.dot(a)).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


def place_hand(arm, side, g_mm, d_hand, z_hand, target_pt, target_dir, dorsal_hint, rest):
    """Pose matrix of the Hand bone such that the hand-frame point g_mm lands on target_pt, the hand-frame direction
    d_hand on target_dir and the hand's back (z_hand) as near dorsal_hint as the axis allows."""
    A = frame3(hand_dir(d_hand, side), hand_dir(z_hand, side))
    B = frame3(Vector(target_dir), Vector(dorsal_hint))
    R = (B @ A.transposed()).to_4x4()
    g = hand_pt(g_mm, side)
    S = Matrix.Translation(Vector(target_pt)) @ R @ Matrix.Translation(-g)
    return S @ rest["Hand" + side]


class Fitter:
    def __init__(self, arm, skin, surf, side):
        self.arm, self.skin, self.surf, self.side = arm, skin, surf, side
        self.rest = skin.rest

    def pose(self, rots, locs):
        return AR.fk(self.arm, rots, locs, self.rest)

    def seg_verts(self, name, k):
        return self.skin.verts_of([f"{name}_0{k + 1}{self.side}"])

    def depth(self, rots, locs, idx):
        if len(idx) == 0:
            return np.array([1e3])
        return self.surf.signed(self.skin.deform(self.pose(rots, locs), idx))

    def curl(self, rots, locs, name, start=(0, 0, 0), rates=(1.0, 1.15, 0.85), maxes=None, spread=0.0, roll=0.0,
             thumb=False):
        """Close one finger onto the tool. Returns the final (mcp, pip, dip) and the touch of each segment (mm)."""
        maxes = maxes or ((THUMB_MAX) if thumb else (FINGER_MAX["mcp"], FINGER_MAX["pip"], FINGER_MAX["dip"]))
        segs = [self.seg_verts(name, k) for k in range(3)]
        ang = list(start)
        active = [True, True, True]

        def setr(a):
            AR.set_finger(rots, self.side, name, a, spread, roll)

        def worst(a):
            setr(a)
            return [float(self.depth(rots, locs, s).min()) for s in segs]

        setr(ang)
        d0 = worst(ang)
        opened = 0
        lows = (-10.0, 0.0, 0.0) if thumb else (-20.0, 0.0, 0.0)     # no bending backwards (round 2)
        while min(d0) < -TOUCH_MM and opened < 20:      # open the finger until it is out of the tool
            ang = [max(lo, a * 0.8 - 1.0) for a, lo in zip(ang, lows)]
            opened += 1
            d0 = worst(ang)
        if min(d0) < -TOUCH_MM:
            return ang, d0, "inside even when open"
        # wrap joint by joint, knuckle first: each joint closes (the joints beyond it following at a third of its
        # rate) until a segment it carries touches, then the next joint takes over
        for j in range(3):
            def trial_at(step):
                t = list(ang)
                t[j] = min(maxes[j], ang[j] + step)
                for jj in range(j + 1, 3):
                    t[jj] = min(maxes[jj] * 0.6, ang[jj] + step * 0.35)
                if not thumb:                      # the fingertip joint follows the middle joint (round 2)
                    t[2] = min(t[2], t[1] * 0.85 + 8.0)
                return t
            step = 0.0
            while ang[j] + step < maxes[j]:
                d = worst(trial_at(step + 1.0))
                if min(d[j:]) < -TOUCH_MM:
                    lo, hi = step, step + 1.0
                    for _ in range(8):
                        m = (lo + hi) / 2
                        if min(worst(trial_at(m))[j:]) < -TOUCH_MM:
                            hi = m
                        else:
                            lo = m
                    step = lo
                    break
                step += 1.0
            ang = trial_at(step)
        d = worst(ang)
        self.last_touch = [self.surf.touching(self.skin.deform(self.pose(rots, locs), s)) for s in segs]
        return ang, d, "ok"
        for _ in range(240):
            if not any(active):
                break
            trial = [min(maxes[j], ang[j] + rates[j] * 1.0) if active[j] else ang[j] for j in range(3)]
            for j in range(3):
                if active[j] and trial[j] >= maxes[j]:
                    active[j] = False
            d = worst(trial)
            hit = [k for k in range(3) if d[k] < -TOUCH_MM]
            if hit:
                k = max(hit)
                lo, hi = 0.0, 1.0
                for _ in range(10):        # bisection on this step
                    m = (lo + hi) / 2
                    tm = [ang[j] + (trial[j] - ang[j]) * m for j in range(3)]
                    if min(worst(tm)[kk] for kk in hit) < -TOUCH_MM:
                        hi = m
                    else:
                        lo = m
                ang = [ang[j] + (trial[j] - ang[j]) * lo for j in range(3)]
                for j in range(k + 1):
                    active[j] = False
                continue
            ang = trial
        d = worst(ang)
        return ang, d, "ok"


def backoff(fitter, rots, locs, hand_pose_fn, idx, step_mm=0.5, max_mm=40.0, along=None):
    """Move the hand along `along` (armature space, away from the tool) until the palm (idx) is out of the tool,
    then report the gap. hand_pose_fn(offset_vector) re-solves the arm for that hand offset."""
    off = 0.0
    while off <= max_mm:
        hand_pose_fn(along * (off / 1000.0))
        d = fitter.depth(rots, locs, idx).min()
        if d >= -TOUCH_MM:
            return off, float(d)
        off += step_mm
    return off, float(d)
