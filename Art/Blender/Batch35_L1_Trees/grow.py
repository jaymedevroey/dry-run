"""Tree growth and meshing of batch 35 (own code; nothing downloaded).

A tree is grown as a hierarchy of stems (trunk, limbs, branches, twigs). Each stem is a polyline with a radius per
point, grown segment by segment with random curvature and tropism, and its children set along it in a phyllotaxis
spiral at a down angle. A crown envelope (a profile of radius against height, made lumpy by noise) sets the
silhouette of the species: limbs and branches grow towards the envelope and stop at it. Stems become tapering tubes
(slot Bark) with a root flare at the trunk base; leaf sprays and fine-twig sprays are folded alpha-cut cards
(slots Foliage_Card_Autumn or Foliage_Card_Green) taken from the atlases of atlas.py.

Frame: Blender x east, y north, z up, metres; the pivot is the trunk base on the ground (0, 0, 0).
"""

import math
import random

from mathutils import Matrix, Quaternion, Vector, noise

UP = Vector((0.0, 0.0, 1.0))


class Stem:
    __slots__ = ("pts", "rad", "level", "children", "parent", "t_parent", "length")

    def __init__(self, level, parent=None, t_parent=0.0):
        self.pts = []
        self.rad = []
        self.level = level
        self.children = []
        self.parent = parent
        self.t_parent = t_parent
        self.length = 0.0

    def point_at(self, t):
        """Position, direction and radius at fraction t of the length."""
        n = len(self.pts) - 1
        x = max(0.0, min(1.0, t)) * n
        i = min(n - 1, int(x))
        f = x - i
        p = self.pts[i].lerp(self.pts[i + 1], f)
        d = (self.pts[i + 1] - self.pts[i]).normalized()
        r = self.rad[i] + (self.rad[i + 1] - self.rad[i]) * f
        return p, d, r


def perp(d):
    a = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0))
    return d.cross(a).normalized()


def rand_unit(rng):
    while True:
        v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if 0.05 < v.length <= 1.0:
            return v.normalized()


class Envelope:
    """Crown silhouette: horizontal radius against height, lumpy by noise. kind: dome, ovate, column, round, vase."""

    def __init__(self, kind, base, top, radius, lump=0.18, seed=0, squash=1.0, centre=(0.0, 0.0)):
        self.kind = kind
        self.base = base
        self.top = top
        self.R = radius
        self.lump = lump
        self.off = Vector((seed * 7.31 % 50, seed * 3.17 % 50, seed * 1.93 % 50))
        self.squash = squash
        self.cx, self.cy = centre

    def profile(self, u):
        if u <= 0.0 or u >= 1.0:
            return 0.0
        k = self.kind
        if k == "dome":       # broad oak: widest at 0.38, full low skirt
            u0 = 0.38
            if u >= u0:
                return math.sqrt(max(0.0, 1 - ((u - u0) / (1 - u0)) ** 2))
            return math.sqrt(max(0.0, 1 - ((u0 - u) / (u0 + 0.22)) ** 2))
        if k == "ovate":      # ash, lime, sycamore: widest at 0.45, rounded top
            u0 = 0.45
            if u >= u0:
                return math.sqrt(max(0.0, 1 - ((u - u0) / (1 - u0)) ** 2.2))
            return math.sqrt(max(0.0, 1 - ((u0 - u) / (u0 + 0.10)) ** 2))
        if k == "column":     # narrow row trees: an upright spindle
            return math.sin(math.pi * u) ** 0.55 * (1.0 - 0.25 * u)
        if k == "vase":       # upswept: narrow low, widest high
            return math.sin(math.pi * min(1.0, u * 0.85 + 0.08)) ** 0.7 * (0.55 + 0.45 * u)
        return math.sqrt(max(0.0, 1 - (2 * u - 1) ** 2))      # round

    def radius(self, p):
        h = self.top - self.base
        u = (p.z - self.base) / h
        dx, dy = p.x - self.cx, p.y - self.cy
        ang = math.atan2(dy, dx)
        n = noise.noise(Vector((math.cos(ang) * 1.6, math.sin(ang) * 1.6, u * 3.2)) + self.off)
        n2 = noise.noise(Vector((math.cos(ang) * 4.0, math.sin(ang) * 4.0, u * 7.0)) + self.off * 1.7)
        return self.R * self.profile(u) * (1.0 + self.lump * n + self.lump * 0.5 * n2)

    def inside(self, p, scale=1.0):
        r = math.hypot(p.x - self.cx, p.y - self.cy) / self.squash
        return r <= self.radius(p) * scale and self.base <= p.z <= self.top * (1 + (scale - 1) * 0.3)

    def exit_distance(self, p, d, cap):
        """Distance from p along d to where it leaves the envelope (after entering it); cap if it never leaves."""
        step = max(0.15, cap / 60.0)
        entered = self.inside(p)
        s = 0.0
        while s < cap:
            s += step
            q = p + d * s
            ins = self.inside(q)
            if ins:
                entered = True
            elif entered:
                return s
        return cap if entered else 0.0

GOLDEN = math.radians(137.5)


def rotate(v, axis, ang):
    return Quaternion(axis, ang) @ v


def grow_stem(stem, p, d, length, r0, spec, rng, env, P, r_tip=None, base_pts=None):
    """Grow one stem's polyline from p along d. spec: seg_len, curve, up, taper, env (stop at the envelope)."""
    seg_len = spec.get("seg_len", 0.5)
    nseg = max(2, min(spec.get("seg_max", 14), int(math.ceil(length / seg_len))))
    step = length / nseg
    rmin = P.get("rmin", 0.006)
    tip = r_tip if r_tip is not None else max(rmin, r0 * spec.get("tip", 0.15))
    stem.pts = [p.copy()]
    stem.rad = [r0]
    q = p.copy()
    curve = spec.get("curve", 0.15)
    up = spec.get("up", 0.0)
    wobble = Vector((0, 0, 0))
    entered = env.inside(p, 1.04) if (env is not None and spec.get("env")) else False
    distances = base_pts or [step] * nseg
    total = sum(distances)
    acc = 0.0
    for i, s in enumerate(distances):
        acc += s
        t = acc / total
        wobble = (wobble * 0.55 + rand_unit(rng) * curve).copy()
        d = (d + wobble + UP * up * (0.5 + t)).normalized()
        if spec.get("droop", 0.0):
            d = (d - UP * spec["droop"] * t * t).normalized()
        nq = q + d * s
        if nq.z < 0.25 and stem.level > 0:
            d = (d + UP * 0.8).normalized()
            nq = q + d * s
        if spec.get("env") and env is not None:
            if env.inside(nq, 1.04):
                entered = True
            elif entered and i >= 1:
                break
        q = nq
        stem.pts.append(q.copy())
        stem.rad.append(r0 + (tip - r0) * (t ** spec.get("taper", 0.9)))
    if len(stem.pts) < 2:
        stem.pts.append(q + d * step)
        stem.rad.append(tip)
    # the stem may have stopped early: retaper so it still ends thin
    n = len(stem.pts) - 1
    if spec.get("env") and n < len(distances):
        for i in range(n + 1):
            stem.rad[i] = r0 + (tip - r0) * ((i / n) ** spec.get("taper", 0.9))
    stem.length = sum((stem.pts[i + 1] - stem.pts[i]).length for i in range(n))
    return stem


def outward(p):
    h = Vector((p.x, p.y, 0.0))
    return h.normalized() if h.length > 1e-4 else Vector((1, 0, 0))


def child_dir(d_par, az_axis, down):
    return rotate(d_par, az_axis, down).normalized()


def spawn_children(stem, P, rng, env, all_stems):
    lev = stem.level
    if lev >= len(P["levels"]):
        return
    C = P["levels"][lev]
    dens = P.get("density", 1.0) if lev + 1 >= len(P["levels"]) else 1.0
    if "n" in C and lev == 0:
        n = C["n"]
    else:
        n = int(round(C.get("per_m", 4.0) * stem.length * dens))
    n = max(C.get("n_min", 0), n)
    if n <= 0:
        return
    start, end = C.get("start", 0.2), C.get("end", 1.0)
    az = rng.uniform(0, 2 * math.pi)
    ref = perp((stem.pts[-1] - stem.pts[0]).normalized())
    for k in range(n):
        t = start + (end - start) * (k + rng.uniform(0.0, 0.8)) / n
        p, d, r = stem.point_at(t)
        az += GOLDEN + rng.uniform(-0.5, 0.5)
        axis = rotate(perp(d), d, az)
        down = math.radians(C["down"][0] + rng.gauss(0, C["down"][1]))
        down *= 1.0 - C.get("down_tip", 0.0) * t
        cd = child_dir(d, axis, down)
        # limbs bias outward from the tree axis and level out (gravitropism of heavy limbs)
        if C.get("out", 0.0):
            cd = (cd + outward(p) * C["out"]).normalized()
        if C.get("flat", 0.0):
            cd = Vector((cd.x, cd.y, cd.z * (1 - C["flat"]))).normalized()
        if "abs" in C:
            L = rng.uniform(*C["abs"]) * (1.0 - C.get("len_tip", 0.0) * t)
        else:
            L = stem.length * rng.uniform(*C.get("len", (0.5, 0.5))) * (1.0 - C.get("len_tip", 0.0) * t)
        if C.get("env") and env is not None:
            ex = env.exit_distance(p, cd, cap=max(1.0, P["height"] * 1.2))
            L = ex * rng.uniform(*C["env_k"]) if C.get("to_env") else min(L, ex * 1.05)
        if L < C.get("min_len", 0.15):
            continue
        rc = max(P.get("rmin", 0.006), r * C.get("r", 0.6) * rng.uniform(0.85, 1.1) * min(1.0, (L / max(stem.length, 1e-3)) ** 0.35 * 1.3))
        ch = Stem(lev + 1, stem, t)
        grow_stem(ch, p, cd, L, rc, C, rng, env, P)
        stem.children.append(ch)
        all_stems.append(ch)
        spawn_children(ch, P, rng, env, all_stems)


def grow_tree(P):
    rng = random.Random(P["seed"])
    H = P["height"]
    env = Envelope(P["env"], P["crown_base"], H * 0.97 - P.get("top_margin", 0.45), P["crown_w"] / 2.0 - 0.4, P.get("lump", 0.18), P["seed"],
                   P.get("squash", 1.0))
    T = P["trunk"]
    stems = []
    trunks = []
    ns = T.get("stems", 1)
    for s in range(ns):
        if ns == 1:
            base = Vector((0, 0, -0.3))
            d = (UP + rand_unit(rng) * T.get("lean", 0.03)).normalized()
        else:
            a = 2 * math.pi * s / ns + rng.uniform(-0.4, 0.4)
            rr = T.get("spread_r", 0.15) * rng.uniform(0.3, 1.0)
            base = Vector((math.cos(a) * rr, math.sin(a) * rr, -0.1))
            tilt = math.radians(rng.uniform(*T.get("spread", (10, 35))))
            d = (UP * math.cos(tilt) + Vector((math.cos(a), math.sin(a), 0)) * math.sin(tilt)).normalized()
        st = Stem(0)
        L = T["length"] * (rng.uniform(0.75, 1.05) if ns > 1 else 1.0) + 0.3
        # fine segments at the base for the root flare
        dist = []
        acc = 0.0
        for z in (0.3, 0.2, 0.2, 0.25, 0.35, 0.5):
            if acc + z < L * 0.5:
                dist.append(z)
                acc += z
        rest = L - acc
        m = max(2, int(math.ceil(rest / T.get("seg_len", 0.8))))
        dist += [rest / m] * m
        grow_stem(st, base, d, L, T["r"] * (rng.uniform(0.75, 1.0) if ns > 1 else 1.0), T, rng, env, P,
                  r_tip=T["r"] * T.get("tip", 0.12), base_pts=dist)
        stems.append(st)
        trunks.append(st)
    for st in list(trunks):
        S = P.get("split")
        if S and S.get("n", 0) > 0:
            p, d, r = st.point_at(1.0)
            az0 = rng.uniform(0, 2 * math.pi)
            for k in range(S["n"]):
                az = az0 + 2 * math.pi * k / S["n"] + rng.uniform(-0.4, 0.4)
                axis = rotate(perp(d), d, az)
                down = math.radians(S["down"][0] + rng.gauss(0, S["down"][1]))
                cd = child_dir(d, axis, down)
                ex = env.exit_distance(p, cd, cap=H * 1.2)
                L = max(1.0, ex * rng.uniform(*S["env_k"]))
                ch = Stem(1, st, 1.0)
                grow_stem(ch, p, cd, L, r * S.get("r", 0.75) * rng.uniform(0.85, 1.05), P["levels"][0], rng, env, P)
                st.children.append(ch)
                stems.append(ch)
                spawn_children(ch, P, rng, env, stems)
        spawn_children(st, P, rng, env, stems)
    return stems, env, rng