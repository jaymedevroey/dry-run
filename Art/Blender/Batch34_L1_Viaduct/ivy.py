"""Batch 34: the ivy and bramble cover of the viaduct's west face (SM_L1_Viaduct_Ivy), as one draped mass of leaf cards.

One irregular mass, not a repeat: it rolls over the coping and the embankment top, and hangs down the parapet, the
string course, the piers and the wall, thick in places (down to the quay), thin in others (a fringe), with gaps where
the sooted brick shows. Three layers: a soft dark under-layer sheet just in front of the masonry (slot Ivy_Shade) so the
mass has depth; alpha-cut folded leaf cards on the Batch35 atlases (Foliage_Card_Green for ivy, Foliage_Card_Autumn for
bramble and dying leaves); a few woody stems (Bark) where the cover is thin. Cards and stems are meshed with Batch35's
own mesh code (used, not changed): bent normals, UVs on the 4 x 4 atlas tiles.

Frame: the west facade frame of build.py (u along the face from its north end, y into the wall, z up), placed with the
wall's pivot.
"""

import math
import os
import random
import sys

import bpy
from mathutils import Vector
from mathutils import noise as NOISE

HERE = os.path.dirname(os.path.abspath(__file__))
TREES = os.path.normpath(os.path.join(HERE, "..", "Batch35_L1_Trees"))
if TREES not in sys.path:
    sys.path.append(TREES)

import mesh as TM                      # noqa: E402  (Batch35, used as is)
from grow import Stem                  # noqa: E402

SLOTS = ["Bark", "Foliage_Card_Green", "Foliage_Card_Autumn", "Ivy_Shade"]
BARK, GREEN, AUTUMN, SHADE = 0, 1, 2, 3
G_IVY = [0, 1, 14, 15, 0, 1, 14, 15, 0, 1, 14, 15, 2]   # green atlas: full ivy sprays, rarely a rust-tinged one
G_TRAIL = [3, 12, 13]                           # sparse trailing ivy (strand ends)
A_BRAMBLE = [4, 5, 10, 11, 6]                   # autumn atlas: ovate sprays (bramble, rust and ochre)
EXPORT = os.path.normpath(os.path.join(HERE, "..", "..", "Export", "Batch35_L1_Trees"))


def n1(x, s=0.0):
    return NOISE.noise(Vector((x, s, 0.37 * s + 1.3)))


def n2(x, y, s=0.0):
    return NOISE.noise(Vector((x, y, s)))


class Cover:
    """The mass as functions of u along the face: how far it hangs, how dense and how deep it is."""

    def __init__(self, P):
        self.P = P

    def zmin(self, u):
        """Lowest point the ivy may reach at u: not over an arch opening or its ring, not on the ground."""
        P = self.P
        z = P["ground"](u) + 0.35
        for a in P["arches"]:
            n = P["n_of"](u)
            d = abs(n - a.n0)
            ro = a.r + 0.80
            if d < ro:
                z = max(z, a.hc + math.sqrt(ro * ro - d * d) + 0.05)
            if d < a.hs + 1.0:
                z = max(z, a.spring + 0.5)
        return z

    def drop(self, u):
        """Depth the mass hangs below the coping top: large slow swells, a quicker ripple, a few long curtains."""
        f = 0.5 + 0.5 * n1(u * 0.075, 3.1)
        f = 0.7 * f + 0.3 * (0.5 + 0.5 * n1(u * 0.23, 7.7))
        d = 0.85 + 3.9 * f ** 1.5
        for c, w, extra in self.P["curtains"]:
            d += extra * max(0.0, 1.0 - abs(u - c) / w) ** 0.8
        return d

    def bottom(self, u):
        top = self.P["TOP_Z"]
        return max(self.zmin(u), top - self.drop(u))

    def density(self, u, z):
        b = self.bottom(u)
        t = (z - b) / 0.9
        edge = min(1.0, max(0.0, t)) ** 0.7
        base = 0.74 + 0.30 * n2(u * 0.55, z * 0.55, 11.0)
        hole = n2(u * 0.8, z * 0.9, 23.0)
        if hole < -0.40:
            base *= 0.12
        return max(0.0, min(1.0, base * (0.25 + 0.75 * edge)))

    def depth(self, u, z):
        """How far the leaves stand off the masonry: deep where the mass is thick."""
        return 0.06 + 0.30 * (0.5 + 0.5 * n2(u * 0.35, z * 0.35, 5.0)) * min(1.0, self.drop(u) / 2.5)


def face_y(P, u, z):
    """y of the masonry surface the curtain hangs in front of at (u, z): coping, parapet, string course, pier, wall;
    below a projection the curtain keeps its stand-off and closes in over a metre."""
    pier = any(a - 0.05 < u < b + 0.05 for a, b in P["piers"])
    wall = -P["PIL_PROUD"] if pier else 0.0
    sc = P["STRING_Z"]
    if z >= P["COPING_Z"]:
        return -0.07
    if z >= sc + P["STRING_H"]:
        return 0.0
    proj = -(P["PIL_PROUD"] + 0.16) if pier else -0.16
    if z >= sc:
        return proj
    k = min(1.0, (sc - z) / 1.0)
    return proj + (wall - proj) * k


def card(base, up, nrm, s, tile, fold=0.12):
    return TM.Card(base, up, nrm.cross(up).normalized(), nrm, s, s, tile, fold)


def build(P, M, pivot, collection, materials, seed=3417):
    """P: wall dimensions and helpers from build.py; M: facade frame (Matrix 4x4) with the pivot taken off.
    Returns (object, stats)."""
    rng = random.Random(seed)
    cov = Cover(P)
    R = M.to_3x3()
    out_dir = R @ Vector((0.0, -1.0, 0.0))        # away from the wall, world
    md = TM.MeshData()
    cards = []                                    # (Card in world, mat)
    stems = []
    U0, U1 = P["u_range"]
    TOP = P["TOP_Z"]

    def W(p):
        return M @ Vector(p)

    def Wd(v):
        return (R @ Vector(v)).normalized()

    # ---- the curtain down the face
    step = 0.23
    u = U0
    while u < U1:
        b = cov.bottom(u)
        z = TOP + 0.02
        while z > b - 0.6:
            uu = u + rng.uniform(-0.5, 0.5) * step
            zz = z + rng.uniform(-0.5, 0.5) * step
            tail = zz < b
            dens = cov.density(uu, max(zz, b)) * (0.35 if tail else 1.0)
            if tail and rng.random() > 0.35:
                z -= step
                continue
            if rng.random() < dens:
                y = face_y(P, uu, zz) - 0.02 - cov.depth(uu, zz) * rng.uniform(0.15, 1.0) * (0.4 if tail else 1.0)
                hang = rng.random() < 0.65
                if hang:
                    up = Vector((rng.uniform(-0.45, 0.45), -rng.uniform(0.1, 0.4), -1.0))
                else:
                    up = Vector((rng.uniform(-1.0, 1.0), -rng.uniform(0.1, 0.5), rng.uniform(-0.4, 0.9)))
                nrm = Vector((rng.uniform(-0.35, 0.35), -1.0, rng.uniform(-0.1, 0.4)))
                s = rng.uniform(0.40, 0.62) * (0.8 if tail else 1.0)
                autumn = rng.random() < 0.025
                tile = rng.choice(G_TRAIL if tail else G_IVY) if not autumn else rng.choice(A_BRAMBLE)
                upw = Wd(up)
                base = W((uu, y, zz)) - upw * s * 0.5
                cards.append((card(base, upw, Wd(nrm), s, tile), AUTUMN if autumn else GREEN))
            z -= step
        u += step

    # ---- the roll over the coping and the bramble mass on the embankment top (y 0 to 2.3)
    u = U0
    while u < U1:
        thick = 0.5 + 0.5 * n1(u * 0.11, 41.0)
        y = -0.12
        while y < 2.4:
            yy = y + rng.uniform(-0.12, 0.12)
            uu = u + rng.uniform(-0.15, 0.15)
            if rng.random() < 0.45 + 0.5 * thick:
                if yy < P["PARAPET_T"] + 0.05:
                    zs = TOP
                else:
                    t = (yy - P["PARAPET_T"]) / (2.0 - P["PARAPET_T"])
                    zs = 6.40 + (P["FILL_Z"] - 6.40) * min(1.0, max(0.0, t))
                h = (0.10 + 0.55 * thick * (0.5 + 0.5 * n2(uu * 0.6, yy * 0.8, 9.0))) * rng.uniform(0.3, 1.0)
                bramble = yy > 0.5 and rng.random() < 0.35 + 0.3 * thick
                up = Vector((rng.uniform(-1, 1), rng.uniform(-1.0, 0.6), rng.uniform(0.2, 1.0)))
                if yy < 0.1:
                    up = Vector((rng.uniform(-0.6, 0.6), -1.0, rng.uniform(-0.8, 0.3)))     # spilling over
                nrm = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.7, 0.2), 1.0))
                s = rng.uniform(0.42, 0.68)
                upw = Wd(up)
                base = W((uu, yy, zs + h)) - upw * s * 0.4
                if bramble:
                    cards.append((card(base, upw, Wd(nrm), s, rng.choice(A_BRAMBLE)), AUTUMN))
                else:
                    cards.append((card(base, upw, Wd(nrm), s, rng.choice(G_IVY)), GREEN))
            y += 0.30
        u += 0.30

    # ---- woody stems where the cover is thin or ends in strands
    u = U0 + 0.3
    while u < U1:
        b = cov.bottom(u)
        if rng.random() < 0.55:
            pts = [W((u + rng.uniform(-0.2, 0.2), 0.25, TOP + 0.03)), W((u, -0.10, TOP + 0.02))]
            z = TOP - 0.1
            uu = u
            while z > b - rng.uniform(0.0, 0.5):
                uu += rng.uniform(-0.08, 0.08)
                pts.append(W((uu, face_y(P, uu, z) - 0.03, z)))
                z -= 0.4
            if len(pts) > 3:
                st = Stem(1)
                st.pts = pts
                st.rad = [0.016 - 0.010 * i / (len(pts) - 1) for i in range(len(pts))]
                st.length = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
                stems.append(st)
        u += rng.uniform(1.2, 3.2)
    for st in stems:
        TM.tube(md, st, 3, BARK, close=True)

    # ---- under-layer: a soft dark sheet in front of the masonry wherever the mass is dense
    cell = 0.32
    nu = int((U1 - U0) / cell)
    nz = int(7.0 / cell)
    grid = {}

    def inside(i, k):
        u_ = U0 + i * cell
        z_ = TOP - 0.05 - k * cell
        return z_ > cov.bottom(u_) + 0.35 and cov.density(u_, z_) > 0.42

    def vid(i, k):
        key = (i, k)
        if key not in grid:
            u_ = U0 + i * cell
            z_ = TOP - 0.05 - k * cell
            d = cov.depth(u_, z_)
            y = face_y(P, u_, z_) - 0.015 - d * 0.35 * (0.5 + 0.5 * n2(u_ * 1.3, z_ * 1.3, 17.0))
            nrm = out_dir + Vector((0, 0, 0.25))
            grid[key] = (md.v(W((u_, y, z_)), nrm), (u_ * 0.5, z_ * 0.5))
        return grid[key]

    for i in range(nu):
        for k in range(nz):
            if inside(i, k) and inside(i + 1, k) and inside(i, k + 1) and inside(i + 1, k + 1):
                a, b_, c, d = vid(i, k), vid(i + 1, k), vid(i + 1, k + 1), vid(i, k + 1)
                # facing out of the wall (the face frame's -y): (u, z) winding seen from -y
                md.face((a[0], d[0], c[0], b_[0]), [a[1], d[1], c[1], b_[1]], SHADE)

    # ---- the cards, bent normals leaning off the wall
    for c, mat in cards:
        centre = c.base + c.up * c.h * 0.5 - out_dir * 3.0 - Vector((0, 0, 0.6))
        TM.emit_card(md, c, mat, centre, bend=0.5)
    ob = TM.to_object(md, "SM_L1_Viaduct_Ivy", SLOTS, materials, collection)
    return ob, dict(cards=len(cards), stems=len(stems), triangles=sum(len(f) - 2 for f in md.faces))


def card_material(name, png):
    """Review copy of a Batch35 card slot (alpha-cut atlas, a little translucent), as Batch35/build.py makes it."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(png, check_existing=True)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.8
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    cut = nt.nodes.new("ShaderNodeMath")
    cut.operation = "GREATER_THAN"
    cut.inputs[1].default_value = 0.5
    nt.links.new(tex.outputs["Alpha"], cut.inputs[0])
    nt.links.new(cut.outputs[0], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m["slot"] = name
    return m


def materials_for(mats):
    mats.setdefault("Foliage_Card_Green", card_material("Foliage_Card_Green",
                                                        os.path.join(EXPORT, "T_L1_LeafAtlas_Green.png")))
    mats.setdefault("Foliage_Card_Autumn", card_material("Foliage_Card_Autumn",
                                                         os.path.join(EXPORT, "T_L1_LeafAtlas_Autumn.png")))
    return mats
