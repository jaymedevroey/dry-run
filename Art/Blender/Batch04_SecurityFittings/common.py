"""Batch04 helpers: slot names, frames for faces, cables and conduit, screws, labels, wall halos and the wear presets.

Model frame of every device (drylib.rig): the back on the wall (or the ceiling) at the pivot, +y out of the mounting
surface (the device's front, Unity local +z), +z up as installed (for ceiling devices +z points at the ceiling), x the
other way round (seen from the front, the viewer's right is -x). Metres.
"""

import math
import os
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import rig as RG            # noqa: E402
from drylib import shapes as S          # noqa: E402

MM = 0.001

# Slots (ART_PIPELINE 3; the Batch04 classes are in drylib.materials SECURITY_CLASSES).
PEG = "Paint_Enclosure_Grey"
PWA = "Plastic_White_Aged"
PW = "Plastic_White"
PD = "Plastic_Dark"
PG = "Plastic_Green"
PR = "Plastic_Red"
OLD = "Paint_Wall_Old"
PAPER = "Paper_Label"
SY = "Sign_Yellow"
SB = "Sign_Blue"
SS = "Stainless_Brushed"
GV = "Galvanised"
AC = "Aluminium_Cast"
AB = "Anodised_Black"
GL = "Glass_Laminated"
E_WARM, E_COOL, E_DISP = "Emit_Warm", "Emit_Cool", "Emit_Display"   # lit colours only (round 2)
E_DIFF = "Emit_Diffuser"        # the one off material of every switched diffuser; the emitter names its lit class
E_GREEN, E_WHITE, E_RED, E_ORANGE = "Emit_ExitGreen", "Emit_ExitWhite", "Emit_Red", "Emit_Orange"
EMITTERS = (E_DIFF, E_GREEN, E_WHITE, E_RED, E_ORANGE)


def mm(*v):
    return tuple(x * MM for x in v)


def face_frame(origin, n, up=(0, 0, 1)):
    """A frame on a face with outward normal n: local z = n, local y = up (projected), local x = y cross z, so text
    built along local +x reads left to right seen from outside."""
    n = Vector(n).normalized()
    u = Vector(up)
    u = (u - n * u.dot(n)).normalized()
    x = u.cross(n)
    return S.frame(origin, x, u)


def prism_y(m, outline, y0, y1, slot, chamfer=0.0, seg=1, core=True, cx=0.0, cz=0.0):
    """An outline in the wall plane (u to the viewer's right, i.e. -x; v up) extruded from y0 to y1 along +y."""
    at = S.frame((cx, y0, cz), (-1, 0, 0), (0, 0, 1))
    return S.plate(m, outline, 0.0, y1 - y0, slot, chamfer=chamfer, seg=seg, core=core, at=at)


def prism_z(m, outline, z0, z1, slot, chamfer=0.0, seg=1, core=True):
    """An outline in plan (x, y) extruded from z0 to z1."""
    return S.plate(m, outline, z0, z1, slot, chamfer=chamfer, seg=seg, core=core)


def prism_x(m, outline, x0, x1, slot, chamfer=0.0, core=True):
    """An outline in the side plane (u along +y, v up) extruded from x0 to x1."""
    at = S.frame((x0, 0, 0), (0, 1, 0), (0, 0, 1))
    return S.plate(m, outline, 0.0, x1 - x0, slot, chamfer=chamfer, core=core, at=at)


def tube_path(m, path, r, slot, segs=10, caps=(True, True), up=(0, 0, 1), core=False):
    """A round cable, conduit or pipe along a polyline."""
    return S.sweep(m, path, S.circle(r, segs), slot, up=up, caps=caps, core=core)


def smooth_path(pts, n=4):
    """A polyline through pts with each corner replaced by a quadratic arc of n segments (bends, not kinks)."""
    pts = [Vector(p) for p in pts]
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        ra = min((b - a).length * 0.45, 0.04)
        rc = min((c - b).length * 0.45, 0.04)
        p0 = b + (a - b).normalized() * ra
        p2 = b + (c - b).normalized() * rc
        for k in range(n + 1):
            t = k / n
            out.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t ** 2 * p2)
    out.append(pts[-1])
    return out


def screw(m, at, n, r=0.0035, h=0.0015, slot=SS, recess=None, core=False, segs=12):
    """A pan-head screw on a face (normal n) with a cross recess cut as two dark bars just proud of the dome."""
    n = Vector(n).normalized()
    f = face_frame(at, n, up=(0, 0, 1) if abs(n.z) < 0.9 else (0, 1, 0))
    S.lathe(m, [(0.0, 0.0), (r, 0.0), (r, h * 0.45), (r * 0.7, h * 0.9), (0.0, h)], slot, segs=segs, at=f, core=core)
    if recess:
        m.push(f)
        k = r * 0.55
        m.box((-k, -0.00035, h * 0.92), (k, 0.00035, h + 0.00012), recess, core=core)
        m.box((-0.00035, -k, h * 0.92), (0.00035, k, h + 0.00014), recess, core=core)
        m.pop()


def label(m, lines, origin, n, w, slot=PAPER, ink=PD, t=0.0003, up=(0, 0, 1), resolution=3):
    """A printed label of several lines on a face: one strip per line, the strips abutting edge to edge (nothing
    coplanar overlaps). lines: [(text, cap height m)]. Returns the triangle count."""
    n = Vector(n).normalized()
    f = face_frame(origin, n, up)
    heights = [c * 1.75 for _, c in lines]
    total = sum(heights)
    v = total / 2
    count = 0
    for (text, cap), hh in zip(lines, heights):
        v -= hh / 2
        at = f @ Matrix.Translation((0, v, 0))
        count += S.label(m, text, cap / 0.72, slot, ink, w, hh, t, at=at, resolution=resolution, width=w * 0.92)
        v -= hh / 2
    return count


def halo(m, w, h, margin=0.012, t=0.0008, seed=1.0, cx=0.0, cz=0.0, n=44):
    """The older wall paint left round a fitting when the wall was repainted without taking it down: an irregular
    ring 1 mm proud of the wall, outside the fitting's back (so never coplanar with anything), not in the core."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        # superellipse about the back outline plus a wobble, as a brush cut-in leaves it
        ca, sa = math.cos(a), math.sin(a)
        ex = (abs(ca) ** 0.25) * (1 if ca >= 0 else -1)
        ez = (abs(sa) ** 0.25) * (1 if sa >= 0 else -1)
        wob = margin * (0.55 + 0.45 * math.sin(5.0 * a + seed) * math.sin(3.0 * a + 2.1 * seed))
        pts.append(((w / 2 + wob) * ex, (h / 2 + wob) * ez))
    prism_y(m, pts, 0.0, t, OLD, core=False, cx=cx, cz=cz)


def halo_offset(m, w, h, top=0.014, side=0.013, rest=0.0015, t=0.0008, seed=1.0, cx=0.0, cz=0.0):
    """Round 2: the older wall paint where a larger, older fitting hung: 13 to 15 mm beyond this fitting on the top and
    on the viewer's left, 1 to 2 mm elsewhere, with a brush-cut wobble of about 1 mm. Outline in the wall plane (u to
    the viewer's right), 0.8 mm proud of the wall, behind the fitting's back."""
    u0, u1 = -w / 2 - side, w / 2 + rest
    v0, v1 = -h / 2 - rest, h / 2 + top
    pts = []
    edges = [((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))]
    for k, (a, b) in enumerate(edges):
        n = 12
        for i in range(n):
            f = i / n
            x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            wob = 0.0009 * math.sin(7.0 * f * math.pi + seed + k) * (1.0 if 0 < i else 0.0)
            if k in (0, 2):
                y += wob
            else:
                x += wob
            pts.append((x, y))
    prism_y(m, pts, 0.0, t, OLD, core=False, cx=cx, cz=cz)


def grommet(m, at, n, r=0.003, slot="Plastic_Dark", segs=10):
    """A cable entry into a wall or a reveal: a dark rubber grommet ring, 1.5 mm proud, at a hole. The cable ends in
    it (ART_PIPELINE: no cable ends in the air)."""
    f = face_frame(at, n, up=(0, 0, 1) if abs(Vector(n).z) < 0.9 else (0, 1, 0))
    S.lathe(m, [(0.0, 0.0), (r + 0.0018, 0.0), (r + 0.0018, 0.0008), (r + 0.0008, 0.0015), (0.0, 0.0015)], slot,
            segs=segs, at=f, core=False)


def wear_profile(dust=0.85, chips=0.35, part_chips=None, polish=(), streak=None, none=(), dust_floor=0.0):
    """A wear function for drylib.rig.apply_wear. The Unity shader (DryRun/Wear Lit) places chips on arrises by its
    curvature term and spreads dust with its own noise, so the mask is kept even over each part: R (chips) a level per
    part (part_chips overrides), more on convex vertices; B (dust) on what looks up (the most upward face round a
    vertex above 0.8, so a top face and the upper half of its arris carry it and a vertical face does not); G (hand
    polish) and extra dust only on small parts with their own vertices (screws, a lock boss, a handle), never as a
    sphere on a big face, whose few vertices would smear it across the face. streak: callable(p, n) -> extra dust.
    none: parts without wear (emitters)."""
    def fn(part, p, n, conv, up):
        if part in none:
            return (0.0, 0.0, 0.0)
        u = max(0.0, min(1.0, (up - 0.8) / 0.2))
        h = RG.hash01(p * 37.0)
        b = dust * u * (0.8 + 0.2 * h) + dust_floor
        lvl = (part_chips or {}).get(part, chips)
        r = lvl * (0.75 + 0.25 * conv)
        g = 0.0
        for c, rad, amt in polish:
            g = max(g, amt * RG.zone(p, c, rad, 0.6))
        if streak is not None:
            b = max(b, streak(p, n))
        return (r, g, b)
    return fn


def greek(m, f, x0, x1, v, cap, ink=PD, z=0.0, seed=0.0, core=False):
    """Fine print as ink bars (text too small to model, written out in metrics as texture content): one line of
    words between x0 and x1 (local x of frame f) at height v, bars cap * 0.75 high, 0.08 mm proud of z."""
    m.push(f)
    x = x0
    k = 0
    while x < x1 - 0.001:
        wl = (0.25 + 0.75 * RG.hash01((x * 97.0 + seed, v * 13.0, k))) * cap * 5.5
        xe = min(x1, x + wl)
        if xe - x > cap * 0.6:
            m.box((x, v - cap * 0.28, z), (xe, v + cap * 0.28, z + 0.00008), ink, core=core)
        x = xe + cap * 0.9
        k += 1
    m.pop()


def label_block(m, origin, n, w, heading=None, cap=0.006, lines=(), line_cap=0.0025, slot=PAPER, ink=PD, t=0.0003,
                up=(0, 0, 1), resolution=3, seed=0.0):
    """A printed label: a heading in real glyphs (shapes.label) above a strip of fine print as ink bars. lines: the
    fine-print strings (kept for metrics; drawn as bars of their length). Returns the label's printed text."""
    n = Vector(n).normalized()
    f = face_frame(origin, n, up)
    hh = cap * 1.75 if heading else 0.0
    lh = line_cap * 2.0
    bh = lh * len(lines) + (line_cap if lines else 0.0)
    total = hh + bh
    top = total / 2
    if heading:
        at = f @ Matrix.Translation((0, top - hh / 2, 0))
        S.label(m, heading, cap / 0.72, slot, ink, w, hh, t, at=at, resolution=resolution, width=w * 0.92)
    if lines:
        y0, y1 = top - hh - bh, top - hh
        m.push(f)
        m.box((-w / 2, y0, 0.0), (w / 2, y1, t), slot, core=False)
        m.pop()
        for i, text in enumerate(lines):
            v = y1 - line_cap * 0.5 - lh * (i + 0.5)
            span = min(w * 0.92, len(text) * line_cap * 0.62)
            greek(m, f, -span / 2, span / 2, v, line_cap, ink=ink, z=t, seed=seed + i)
    return [heading] + list(lines) if heading else list(lines)
