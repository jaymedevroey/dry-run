"""Batch06 helpers: paths, slots, glazing members, panes with holes, fracture patterns."""

import math
import os
import random
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import arch_materials as AM   # noqa: E402
from drylib import assembly as A          # noqa: E402
from drylib import geo                    # noqa: E402
from drylib import shapes as S            # noqa: E402

AM.register()

BATCH = "Batch06_Architecture"
PC, ST, GL, GC = "Powder_Coat_Anthracite", "Stone_Granite", "Glass_Laminated", "Glass_Crazed"
SS, GV, AL, RS, RG = "Stainless_Brushed", "Galvanised", "Aluminium_Cast", "Rubber_Smooth", "Rubber_Grip"
PM, PD, PW, SP, SPW = "Plastic_Mid", "Plastic_Dark", "Plastic_White", "Steel_Painted", "Steel_Painted_Worn"
CS, RM, SKF, SKB, CO = "Concrete_Stair", "Roof_Membrane", "Skirting_Front", "Skirting_Back", "Cornice"
MM = 0.001


def B(x, y, z):
    """Unity (x, y, z) to Blender (x, z, y)."""
    return (x, z, y)


# ---------------------------------------------------------------- the glazing system section (metres, y = depth)
# Street face y = -0.025, inside face y = +0.025 (system depth 50 mm, the builder's leaf depth). Glass 15 mm on the
# street side of the centre (EN 356 P6B laminated, 15 mm), held by an outer fixed lip and an inner clip-on bead (beads
# inside: a security pane cannot be unbeaded from the street), EPDM wedge gaskets both faces.
SYS = dict(yo=-0.025, lip=-0.017, gl0=-0.013, gl1=0.002, bead0=0.006, yi=0.025, pocket=0.018, g_in=0.0048, g_vis=0.002)
GLASS_T = SYS["gl1"] - SYS["gl0"]


def mbox(p, ori, a0, a1, c0, c1, y0, y1, slot, bevel=0.0, core=True, skip=()):
    if a1 - a0 < 1e-5 or c1 - c0 < 1e-5 or y1 - y0 < 1e-5:
        return
    if ori == "v":
        p.box((c0, y0, a0), (c1, y1, a1), slot, bevel=bevel, core=core, skip=skip)
    else:
        p.box((a0, y0, c0), (a1, y1, c1), slot, bevel=bevel, core=core, skip=skip)


def member(p, ori, a0, a1, c0, c1, glaze, back=None, slot=PC, s=SYS, bevel=0.0008, front_skip=()):
    """A glazing member: along a0..a1, across c0..c1 (sightline), glaze: {side: [(ga0, ga1), ...]} where side +1
    means the glass is on the c1 side, -1 on the c0 side, and each range is a run of bead and gasket."""
    back = s["yi"] if back is None else back
    pocket = s["pocket"]
    mbox(p, ori, a0, a1, c0, c1, s["yo"], s["lip"], slot, bevel)
    cc0 = c0 + (pocket if -1 in glaze else 0.0)
    cc1 = c1 - (pocket if 1 in glaze else 0.0)
    mbox(p, ori, a0, a1, cc0, cc1, s["lip"], min(back, s["yi"]), slot, bevel)
    if back > s["yi"] + 1e-6:
        mbox(p, ori, a0, a1, c0, c1, s["yi"], back, slot, bevel)
    for side, runs in glaze.items():
        edge = c1 if side > 0 else c0
        b0, b1 = (edge - pocket, edge) if side > 0 else (edge, edge + pocket)
        g0, g1 = (edge - s["g_in"], edge + s["g_vis"]) if side > 0 else (edge - s["g_vis"], edge + s["g_in"])
        for ga0, ga1 in runs:
            mbox(p, ori, ga0, ga1, b0, b1, s["bead0"], s["yi"], slot, 0.0015)
            mbox(p, ori, ga0, ga1, g0, g1, s["lip"], s["gl0"], RS)
            mbox(p, ori, ga0, ga1, g0, g1, s["gl1"], s["bead0"], RS)


# ---------------------------------------------------------------- panes (in the pane plane: u = x, v = z)

def pane_frame():
    """Plate frame: plate-local (u, v, w) -> assembly (x, z, -y), so S.plate's w runs towards the street."""
    return Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def pane(p, x0, x1, z0, z1, slot=GL, s=SYS, chamfer=0.0007):
    p.box((x0, s["gl0"], z0), (x1, s["gl1"], z1), slot, bevel=chamfer)


def pane_with_hole(p, x0, x1, z0, z1, rim, centre, slot=GL, s=SYS, margin=0.03):
    """A pane with a hole whose rim is a star-shaped polygon [(x, z), ...] round centre (counter-clockwise seen from
    the street, -y): a ring from the rim to a square round it, and four plates for the rest."""
    cx, cz = centre
    h = max(math.hypot(x - cx, z - cz) for x, z in rim) + margin
    y0, y1 = s["gl0"], s["gl1"]
    outer = []
    for x, z in rim:
        a = math.atan2(z - cz, x - cx)
        c, sn = math.cos(a), math.sin(a)
        k = h / max(abs(c), abs(sn))
        outer.append((cx + k * c, cz + k * sn))
    # the rim carries points at the four diagonal angles (jagged_rim, circle_rim), so the ring meets the plates
    pts_in, pts_out = list(rim), outer
    m = p
    sl = m.slot(slot)
    vi0 = [m._vert((x, y0, z), True) for x, z in pts_in]
    vi1 = [m._vert((x, y1, z), True) for x, z in pts_in]
    vo0 = [m._vert((x, y0, z), True) for x, z in pts_out]
    vo1 = [m._vert((x, y1, z), True) for x, z in pts_out]
    N = len(pts_in)
    for i in range(N):
        j = (i + 1) % N
        m.bm.faces.new((vi0[i], vi0[j], vo0[j], vo0[i])).material_index = sl      # street face (-y)
        m.bm.faces.new((vi1[j], vi1[i], vo1[i], vo1[j])).material_index = sl      # inside face (+y)
        m.bm.faces.new((vi0[j], vi0[i], vi1[i], vi1[j])).material_index = sl      # hole wall
    m.parts += 1
    for (a0, a1, b0, b1) in ((x0, cx - h, z0, z1), (cx + h, x1, z0, z1), (cx - h, cx + h, z0, cz - h),
                             (cx - h, cx + h, cz + h, z1)):
        if a1 - a0 > 1e-4 and b1 - b0 > 1e-4:
            p.box((a0, y0, b0), (a1, y1, b1), slot)


def jagged_rim(centre, r, n, seed, spread=0.35):
    rnd = random.Random(seed)
    cx, cz = centre
    angs = [2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / n for i in range(n)]
    angs = [a % (2 * math.pi) for a in angs]
    for d in (0.25, 0.75, 1.25, 1.75):
        angs = [a for a in angs if abs(a - d * math.pi) > 0.08]
    angs = sorted(angs + [d * math.pi for d in (0.25, 0.75, 1.25, 1.75)])
    out = []
    for a in angs:
        rr = r * (1.0 - spread / 2 + spread * rnd.random())
        out.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    return out


def circle_rim(centre, r, n=48):
    """n a multiple of 4; the first point at 45 degrees, so the diagonals are rim points."""
    ph = math.pi / 4
    return [(centre[0] + r * math.cos(ph + 2 * math.pi * i / n), centre[1] + r * math.sin(ph + 2 * math.pi * i / n))
            for i in range(n)]


def fracture(p, centre, bounds, seed, radials=14, rings=(0.04, 0.09, 0.16), reach=(0.25, 0.9), r0=0.0, faces=("out",),
             width=0.0008, s=SYS, slot=GC):
    """Crazing of a laminated pane round an impact point: radial cracks that wander and branch, spider-web rings
    between neighbouring radials. Strips 0.8 mm wide, 0.25 mm thick, straddling the pane face (no coplanar face).
    Returns the segment count."""
    rnd = random.Random(seed)
    cx, cz = centre
    x0, x1, z0, z1 = bounds
    angs = sorted(2 * math.pi * (i + rnd.uniform(-0.35, 0.35)) / radials for i in range(radials))
    polylines = []
    radial_pts = []
    for a in angs:
        L = rnd.uniform(*reach)
        pts = []
        steps = 9
        ang = a
        for k in range(steps + 1):
            r = r0 + (L - r0) * (k / steps) ** 1.15
            ang += rnd.uniform(-0.09, 0.09)
            x, z = cx + r * math.cos(ang), cz + r * math.sin(ang)
            x = min(max(x, x0 + 0.002), x1 - 0.002)
            z = min(max(z, z0 + 0.002), z1 - 0.002)
            pts.append((x, z))
        polylines.append(pts)
        radial_pts.append((a, L))
        if rnd.random() < 0.45:           # a branch from the middle third
            k0 = rnd.randint(3, 5)
            bx_, bz_ = pts[k0]
            ba = a + rnd.choice((-1, 1)) * rnd.uniform(0.3, 0.6)
            bl = rnd.uniform(0.08, 0.25)
            br = [(bx_, bz_)]
            for k in range(1, 5):
                br.append((min(max(bx_ + bl * k / 4 * math.cos(ba), x0 + 0.002), x1 - 0.002),
                           min(max(bz_ + bl * k / 4 * math.sin(ba), z0 + 0.002), z1 - 0.002)))
            polylines.append(br)
    for rr in rings:
        ring = []
        for (a, L) in radial_pts:
            if L > rr:
                rj = rr * rnd.uniform(0.85, 1.15)
                ring.append((min(max(cx + rj * math.cos(a), x0 + 0.002), x1 - 0.002),
                             min(max(cz + rj * math.sin(a), z0 + 0.002), z1 - 0.002)))
            else:
                if len(ring) > 1:
                    polylines.append(ring)
                ring = []
        if len(ring) > 1:
            if len(ring) == len(radial_pts):
                ring.append(ring[0])
            polylines.append(ring)
    n = 0
    t = 0.00025
    for face in faces:
        yc = s["gl0"] if face == "out" else s["gl1"]
        up = (0, 1, 0)
        for pl in polylines:
            for (ax, az), (bx_, bz_) in zip(pl, pl[1:]):
                if math.hypot(bx_ - ax, bz_ - az) < 0.002:
                    continue
                p.bar((ax, yc, az), (bx_, yc, bz_), width, t, slot, up=up, core=False)
                n += 1
    return n


def plate_at(p, outline, w0, w1, slot, origin, u, v, chamfer=0.0, core=True):
    """S.plate in a frame at origin with plate axes u, v (w = u x v)."""
    u = Vector(u).normalized()
    v = Vector(v).normalized()
    w = u.cross(v)
    m = Matrix(((u.x, v.x, w.x, origin[0]), (u.y, v.y, w.y, origin[1]), (u.z, v.z, w.z, origin[2]), (0, 0, 0, 1)))
    return S.plate(p, outline, w0, w1, slot, chamfer=chamfer, at=m, core=core)


def text_at(p, body, size, slot, origin, u, v, depth=0.0006, align="CENTER", width=None):
    u = Vector(u).normalized()
    v = Vector(v).normalized()
    w = u.cross(v)
    m = Matrix(((u.x, v.x, w.x, origin[0]), (u.y, v.y, w.y, origin[1]), (u.z, v.z, w.z, origin[2]), (0, 0, 0, 1)))
    return S.text(p, body, size, slot, depth=depth, at=m, align=align, width=width, core=False)
