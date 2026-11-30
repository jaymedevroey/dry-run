"""Batch43 helpers (copied from Batch03_BackOfHouse/common3.py, art-b03 worktree, bb495eb): slot names, furniture parts (panels, drawers, doors, handles), the wear rule factory, mesh cuts.

Model frame (drylib.rig): metres, origin = the pivot (plan centre of the builder box, on its base), +y the model's front
(away from the wall it stands against), +z up, x across (seen from the front, the viewer's right is -x). Unity reads
Blender (x, y, z) as (x, z, y); the level placement turns the model by a Unity yaw (metrics.json `placements`).
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))
sys.path.insert(0, HERE)

from drylib import geo                  # noqa: E402
from drylib import rig as RG            # noqa: E402
from drylib import shapes as S          # noqa: E402
import mat43 as MB                      # noqa: E402,F401  (registers the batch's classes)

MM = 0.001

# Slots (ART_PIPELINE 3). Existing classes first, then this batch's (drylib.materials_boh.BOH_CLASSES).
SS, SP, PD, PM, PW, PG, PR, SB = ("Stainless_Brushed", "Steel_Painted", "Plastic_Dark", "Plastic_Mid", "Plastic_White",
                                  "Plastic_Green", "Plastic_Red", "Sign_Blue")
GV, PEG, PAPER, GL, RGRIP, TSD, AS, AC = ("Galvanised", "Paint_Enclosure_Grey", "Paper_Label", "Glass_Laminated",
                                          "Rubber_Grip", "Tool_Steel_Dark", "Aluminium_Sheet", "Aluminium_Cast")
FF, CPVC, ERED = "Fabric_Felt", "Card_PVC", "Emit_Red"
BEECH, MELW, LAM, CORK, CARD, CHIP, PINE, CER = ("Wood_Beech", "Melamine_White", "Laminate_Worktop", "Cork", "Cardboard",
                                                 "Chipboard", "Wood_Pine", "Ceramic_Glazed")
INK = PD   # print ink on paper and card is the Plastic_Dark class (batch 05 banknote precedent)


def mm(*v):
    return tuple(x * MM for x in v)


def rotz(deg):
    return Matrix.Rotation(math.radians(deg), 3, "Z")


class Frame:
    """with Frame(part): author the following geometry in model coordinates."""

    def __init__(self, p, extra=None):
        self.p, self.extra = p, extra

    def __enter__(self):
        self.p.model_frame()
        if self.extra is not None:
            self.p.push(self.extra)
        return self.p

    def __exit__(self, *a):
        if self.extra is not None:
            self.p.pop()
        self.p.pop()


def at(x, y, z, deg=0.0):
    """A frame at (x, y, z) turned deg about z (for geometry authored round its own centre)."""
    return Matrix.Translation(Vector((x, y, z))) @ Matrix.Rotation(math.radians(deg), 4, "Z")


def bx(p, mn, mx, slot, bev=0.0015, skip=(), core=True, faces=None, seg=1):
    return p.box(tuple(mn), tuple(mx), slot, bevel=bev, skip=skip, core=core, faces=faces, seg=seg)


def bar_handle(p, cx, cz, y_face, length, slot=SS, d=0.010, stand=0.032, vertical=False, segs=8, core=False):
    """A D bar handle on a front at y_face: a round bar of diameter d on two posts `stand` proud of the face; centres
    `length` apart (128 mm, 160 mm), horizontal unless vertical."""
    r = d / 2
    ext = 0.018
    ax = Vector((0, 0, 1)) if vertical else Vector((1, 0, 0))
    c = Vector((cx, y_face, cz))
    a = c + ax * (length / 2 + ext)
    b = c - ax * (length / 2 + ext)
    yb = y_face + stand
    p.cyl((a.x, yb, a.z), (b.x, yb, b.z), r, slot, segs=segs, core=core)
    for s in (1, -1):
        q = c + ax * (s * length / 2)
        p.cyl((q.x, y_face, q.z), (q.x, yb - r * 0.4, q.z), r * 0.85, slot, segs=segs, core=core)


def knob(p, cx, cz, y_face, d=0.025, h=0.022, slot=None, segs=10, core=False):
    """A turned round knob on a front (y_face), axis along +y."""
    fr = S.axis_frame(Vector((cx, y_face, cz)), Vector((cx, y_face + 1.0, cz)))
    r = d / 2
    prof = [(0.0, 0.0), (r * 0.45, 0.0), (r * 0.42, h * 0.35), (r * 0.95, h * 0.55), (r, h * 0.75), (r * 0.8, h),
            (0.0, h)]
    S.lathe(p, prof, slot or BEECH, segs=segs, at=fr, core=core)


def drawer(rig, name, parent, x0, x1, z0, z1, y_front, depth, slot, travel, pull=None, t=0.018, box_slot=None,
           note="", box_h=None, inner_w=None, front_bev=0.0015, lining=None):
    """A drawer: front panel (x0..x1, z0..z1, back face at y_front - t ... front face at y_front) and its box behind
    (sides, back, bottom), as one part whose pivot is the closed front's bottom centre (the runner end); it slides
    along +y by up to `travel`."""
    piv = ((x0 + x1) / 2, y_front, z0)
    p = rig.part(name, loc=piv, motion=dict(kind="translate", axis=(0, 1, 0), range_m=[0.0, travel],
                                            note="runner: slides out along the model's +y"), note=note)
    bs = box_slot or slot
    with Frame(p):
        bx(p, (x0, y_front - t, z0), (x1, y_front, z1), slot, bev=front_bev)
        w = inner_w if inner_w is not None else (x1 - x0) - 0.06
        hb = box_h if box_h is not None else (z1 - z0) - 0.03
        xa, xb = (x0 + x1) / 2 - w / 2, (x0 + x1) / 2 + w / 2
        yb0 = y_front - t - depth
        zb0 = z0 + 0.012
        th = 0.012
        bx(p, (xa, yb0, zb0), (xa + th, y_front - t, zb0 + hb), bs, bev=0.0)
        bx(p, (xb - th, yb0, zb0), (xb, y_front - t, zb0 + hb), bs, bev=0.0)
        bx(p, (xa + th, yb0, zb0), (xb - th, yb0 + th, zb0 + hb), bs, bev=0.0)
        bx(p, (xa + th, yb0 + th, zb0), (xb - th, y_front - t, zb0 + 0.008), lining or bs, bev=0.0)
        if pull is not None:
            pull(p, (x0 + x1) / 2, (z0 + z1) / 2, y_front)
    return p


def door(rig, name, hinge_x, y_back, z0, width, max_deg=105.0, note="", parent=None):
    """A hinged door leaf part: hinge on the vertical line x = hinge_x at the leaf's back face (y_back); the leaf runs
    `width` towards the model's centre. The pivot is on the hinge axis at the leaf's bottom; it turns about +z.
    Returns (part, (xa, xb), open angle in degrees about +z)."""
    sign = -1.0 if hinge_x > 0 else 1.0
    deg = -max_deg if hinge_x > 0 else max_deg      # the free edge swings out to +y
    p = rig.part(name, loc=(hinge_x, y_back, z0), parent=parent,
                 motion=dict(kind="rotate", axis=(0, 0, 1), range_deg=sorted([0.0, deg]),
                             note=f"hinge axis on the leaf's {'+x' if hinge_x > 0 else '-x'} edge; opening turns the "
                                  "free edge out to the model's +y"), note=note)
    xa, xb = sorted([hinge_x, hinge_x + sign * width])
    return p, (xa, xb), deg


def grid_cuts(part, xs=(), ys=(), zs=(), min_area=0.01):
    """Cut the big faces (area over min_area, m2) of a part with axis planes in model coordinates (bisect, nothing
    removed): vertices where a big flat face carries a local wear zone (the vertex mask is interpolated between
    vertices). Small faces are left alone, so the cut costs triangles only where it is needed."""
    inv = part.root_matrix.inverted()
    for axis, vals in ((0, xs), (1, ys), (2, zs)):
        for v in vals:
            co = Vector((0.0, 0.0, 0.0))
            co[axis] = v
            no = Vector((0.0, 0.0, 0.0))
            no[axis] = 1.0
            faces = [f for f in part.bm.faces if f.calc_area() > min_area]
            if not faces:
                continue
            edges = {e for f in faces for e in f.edges}
            verts = {vv for f in faces for vv in f.verts}
            bmesh.ops.bisect_plane(part.bm, geom=list(verts) + list(edges) + faces, dist=1e-7, plane_co=inv @ co,
                                   plane_no=(inv.to_3x3() @ no).normalized())


def _boxzone(p, mn, mx, soft):
    d = 0.0
    for i in range(3):
        if p[i] < mn[i]:
            d = max(d, mn[i] - p[i])
        elif p[i] > mx[i]:
            d = max(d, p[i] - mx[i])
    if d <= 0.0:
        return 1.0
    return max(0.0, 1.0 - d / max(soft, 1e-6))


def hash01(p, s=1.0):
    x = math.sin(p[0] * 127.1 * s + p[1] * 311.7 * s + p[2] * 74.7 * s) * 43758.5453
    return x - math.floor(x)


def wear_rules(rules, dust_above=None, dust=0.0, dust_parts=None):
    """A rig.wear function from rules: each rule dict(box=(mn, mx) model coords, soft=metres of fall-off, r=, g=, b=,
    edge=0..1 (how much of the amount needs a convex arris), face=(nx, ny, nz) (only faces looking that way),
    parts=set of part names or None, vary=0..1 (per-vertex variation)). dust_above: tops looking up above this height
    take `dust` in B (parts in dust_parts, or every part)."""
    def f(short, p, n, convex, up):
        r = g = b = 0.0
        for rule in rules:
            ps = rule.get("parts")
            if ps and short not in ps:
                continue
            fc = rule.get("face")
            if fc is not None and Vector(fc).dot(n) < 0.4:
                continue
            w = _boxzone(p, rule["box"][0], rule["box"][1], rule.get("soft", 0.03))
            if w <= 0.0:
                continue
            e = rule.get("edge", 0.0)
            k = w * (1.0 - e + e * convex)
            v = rule.get("vary", 0.35)
            k *= (1.0 - v) + v * hash01(p, 3.0)
            r = max(r, rule.get("r", 0.0) * k)
            g = max(g, rule.get("g", 0.0) * k)
            b = max(b, rule.get("b", 0.0) * k)
        if dust_above is not None and up > 0.7 and p[2] >= dust_above and (dust_parts is None or short in dust_parts):
            b = max(b, dust * up)
        return (r, g, b)
    return f
