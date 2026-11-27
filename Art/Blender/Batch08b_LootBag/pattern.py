"""Batch08b: the loot bag's sewn pattern and its cloth simulations.

The bag is a 95 L duffel holdall cut as real panels (metres, Blender axes: x across the bag, y along it, z up, the
base centre on the floor at the origin):

    section      rounded rectangle 406 x 406 mm, corner radius 60 mm, perimeter 1521 mm (both end panels)
    length       the tube is cut 645 mm; loaded, the end panels dome out to the 711 mm class outside length
    top          two half panels meeting at the coil zip (s = 0), shoulder seam at s = 190 mm (mid corner arc)
    sides        s = 190 to 503 mm each side
    base         one 840D ballistic panel wrapping 80 mm up the sides (s = 503 to 760 mm each side), 645 x 515 mm flat
    ends         two 406 x 406 mm rounded panels, sewn round the tube with piping

s runs round the section from the zip at the top centre (+x side first). The pattern is meshed as one welded shell:
a quad grid on the tube (nodes on every seam line, the zip stops and the harness lines) and a constrained Delaunay
triangulation on each end panel. Every vertex keeps its flat pattern coordinates (UV0 in metres: the weave follows the
panel's grain) and the rest shape is the sewn nominal bag. The cloth solver gives the shape of every state.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector, geometry

L, W, H, RC = 0.645, 0.420, 0.406, 0.060     # as cut: the tube 645 long, the end panels 420 x 406; loaded, the
#                                               end panels dome out to the 711 mm class length and the sides
#                                               hang out to the 406 mm class width (round 2: 406 wide measured 393)
STEP = 0.0125
S_SHOULDER, S_BASE = 0.190, 0.503
ZIP_HALF = 0.290                 # the zip runs y -290 .. +290 mm; past it the top panels are sewn shut
HARNESS_Y = 0.135                # webbing harness bands (handle roots) at y = +-135 mm
FLOOR_GAP = 0.004

# ---------------------------------------------------------------- section


def _section_segments():
    a = W / 2 - RC
    b = H / 2 - RC
    segs = [("line", (0.0, H / 2), (a, H / 2)), ("arc", (a, b), 90.0, 0.0), ("line", (W / 2, b), (W / 2, -b)),
            ("arc", (a, -b), 0.0, -90.0), ("line", (a, -H / 2), (0.0, -H / 2))]
    return segs


def half_perimeter():
    a = W / 2 - RC
    b = H / 2 - RC
    return a + math.pi / 2 * RC + 2 * b + math.pi / 2 * RC + a


P = 2 * half_perimeter()


def section_point(s):
    """(x, z, nx, nz) at arc length s from the zip, going round the +x side first; s in [0, P)."""
    s = s % P
    sign = 1.0
    if s > P / 2:
        s = P - s
        sign = -1.0
    a = W / 2 - RC
    b = H / 2 - RC
    hz = H / 2
    if s <= a:
        return sign * s, hz + H / 2, 0.0, 1.0
    s -= a
    if s <= math.pi / 2 * RC:
        t = s / RC
        x, z = a + RC * math.sin(t), b + RC * math.cos(t)
        return sign * x, z + hz, sign * math.sin(t), math.cos(t)
    s -= math.pi / 2 * RC
    if s <= 2 * b:
        return sign * W / 2, b - s + hz, sign * 1.0, 0.0
    s -= 2 * b
    if s <= math.pi / 2 * RC:
        t = s / RC
        x, z = a + RC * math.cos(t), -b - RC * math.sin(t)
        return sign * x, z + hz, sign * math.cos(t), -math.sin(t)
    s -= math.pi / 2 * RC
    return sign * (a - s), -H / 2 + hz, 0.0, -1.0


def _nodes(a, b, marks, step):
    pts = sorted(set([round(a, 6), round(b, 6)] + [round(m, 6) for m in marks if a < m < b]))
    out = [pts[0]]
    for p0, p1 in zip(pts, pts[1:]):
        n = max(1, round((p1 - p0) / step))
        out += [p0 + (p1 - p0) * k / n for k in range(1, n + 1)]
    return out


def s_nodes(step=STEP):
    a = W / 2 - RC
    marks = [S_SHOULDER, a, a + math.pi / 2 * RC * 0.5, a + math.pi / 2 * RC, S_BASE, P / 2 - a - math.pi / 2 * RC,
             P / 2 - a]
    half = _nodes(0.0, P / 2, marks, step)
    return half + [P - s for s in reversed(half[1:-1])]


def y_nodes(step=STEP):
    return _nodes(-L / 2, L / 2, [-ZIP_HALF, ZIP_HALF, -HARNESS_Y, HARNESS_Y, 0.0], step)


def panel_of(s):
    s = s % P
    d = min(s, P - s)
    if d < S_SHOULDER - 1e-6:
        return "top"
    if d < S_BASE - 1e-6:
        return "side"
    return "base"


# ---------------------------------------------------------------- pattern mesh


class Pattern:
    """The welded pattern mesh. split_zip: the zip is open (the mouth's two edges are separate vertices)."""

    def __init__(self, split_zip=False, step=STEP):
        self.split_zip = split_zip
        self.ss = s_nodes(step)
        self.ys = y_nodes(step)
        self.verts = []          # nominal (rest) positions
        self.pat = []            # (panel, u, v) flat pattern coordinates in metres
        self.faces = []
        self.face_panel = []
        ns, ny = len(self.ss), len(self.ys)
        self.grid = [[None] * ns for _ in range(ny)]
        for j, y in enumerate(self.ys):
            for i, s in enumerate(self.ss):
                x, z, _, _ = section_point(s)
                self.grid[j][i] = self._add((x, y, z + FLOOR_GAP), ("tube", s, y))
        # the mouth: the zip line (i = 0) duplicated for y strictly inside the zip stops
        self.mouth_a, self.mouth_b = [], []
        self.zip_line = [self.grid[j][0] for j in range(ny)]
        dup = {}
        if split_zip:
            for j, y in enumerate(self.ys):
                if -ZIP_HALF + 1e-6 < y < ZIP_HALF - 1e-6:
                    v = self.grid[j][0]
                    dup[j] = self._add(self.verts[v], ("tube", P, y))
                    self.mouth_a.append(v)
                    self.mouth_b.append(dup[j])
        for j in range(ny - 1):
            for i in range(ns):
                i2 = (i + 1) % ns
                a, b, c, d = self.grid[j][i], self.grid[j][i2], self.grid[j + 1][i2], self.grid[j + 1][i]
                if i2 == 0:          # the face closing the loop onto the zip line, from the -x side
                    b = dup.get(j, b)
                    c = dup.get(j + 1, c)
                self.faces.append((a, b, c, d))
                sm = (self.ss[i] + (self.ss[i2] if i2 else P)) / 2
                self.face_panel.append(panel_of(sm))
        # end panels
        self.ends = {}
        for side, j in (("end_neg", 0), ("end_pos", ny - 1)):
            ring = [self.grid[j][i] for i in range(ns)]
            self.ends[side] = self._end_cap(ring, side, self.ys[j], step)
        self.n = len(self.verts)

    def _add(self, co, pat):
        self.verts.append(Vector(co))
        self.pat.append(pat)
        return len(self.verts) - 1

    def _end_cap(self, ring, side, y, step):
        pts2 = [(self.verts[v].x, self.verts[v].z) for v in ring]
        inner = []
        nx = int(W / step) + 2
        for a in range(-nx, nx + 1):
            for b in range(-nx, nx + 1):
                x, z = a * step * 1.0 + (step / 2 if b % 2 else 0.0), H / 2 + FLOOR_GAP + b * step * 0.866
                q = (x, z)
                if not _inside(q, pts2):
                    continue
                if min((x - px) ** 2 + (z - pz) ** 2 for px, pz in pts2) < (0.7 * step) ** 2:
                    continue
                inner.append(q)
        allp = pts2 + inner
        loop = list(range(len(pts2)))
        out = geometry.delaunay_2d_cdt([Vector(p) for p in allp], [], [loop], 1, 1e-7)
        overts, _, ofaces, orig_v = out[0], out[1], out[2], out[3]
        idx = []
        for k, ov in enumerate(overts):
            src = orig_v[k][0] if orig_v[k] else None
            if src is not None and src < len(ring):
                idx.append(ring[src])
            else:
                idx.append(self._add((ov.x, y, ov.y), (side, ov.x, ov.y)))
        tris = []
        for f in ofaces:
            vs = [idx[k] for k in f]
            # orient outward: end_pos faces +y, end_neg faces -y
            a, b, c = (self.verts[v] for v in vs[:3])
            nrm = (b - a).cross(c - a)
            want = 1.0 if side == "end_pos" else -1.0
            if nrm.y * want < 0:
                vs = vs[::-1]
            self.faces.append(tuple(vs))
            self.face_panel.append(side)
            tris.append(tuple(vs))
        return tris

    def uv0(self, v):
        """Flat pattern coordinates in metres (the weave's grain): tube (s, y), ends (x, z)."""
        kind, u, w = self.pat[v]
        return (u, w)

    def mesh(self, name, coll):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        me.update()
        # tube faces wind (s, y): make every normal point out of the bag
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        centre = Vector((0, 0, H / 2 + FLOOR_GAP))
        flip = []
        for f in bm.faces:
            c = f.calc_center_median()
            out = c - centre
            if self.face_panel[f.index] not in ("end_pos", "end_neg"):
                out.y = 0.0
            if f.normal.dot(out) < 0:
                flip.append(f)
        bmesh.ops.reverse_faces(bm, faces=flip)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


def _inside(q, poly):
    x, y = q
    c = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


# ---------------------------------------------------------------- the level 1 take (JewellerBuilder.cs, MakeLoot/AddLoot)

LOOT = [
    # name, size (x, y, z) as packed in the bag, builder size in Unity (x, y, z), value
    ("jewellery tray", (0.27, 0.16, 0.12), (0.16, 0.12, 0.27), 12000),
    ("jewellery tray", (0.27, 0.16, 0.12), (0.16, 0.12, 0.27), 12000),
    ("jewellery tray", (0.27, 0.16, 0.12), (0.16, 0.12, 0.27), 12000),
    ("gold bar case", (0.30, 0.45, 0.10), (0.30, 0.10, 0.45), 8000),
    ("watch box", (0.30, 0.40, 0.15), (0.30, 0.15, 0.40), 4000),
    ("watch box", (0.30, 0.40, 0.15), (0.30, 0.15, 0.40), 4000),
    ("cash box", (0.30, 0.30, 0.15), (0.30, 0.15, 0.30), 1500),
]

# packed by hand: (index into LOOT, centre x, centre y, base z, yaw degrees, roll degrees). Bottom layer: a watch box and
# the cash box; on the watch box the second watch box and on that the gold bar case, which reaches 45 mm over the
# trays; two trays side by side on the cash box, the third across them. Gaps of 1 to 6 mm between pieces; the upper
# pieces sit a degree or two off square. Length of the pack 716 mm, height 400 mm.
PACK = [
    (4, 0.000, -0.153, 0.000, 0.0, 0.0),        # watch box A: y -0.353 .. 0.047, z 0 .. 0.150
    (6, 0.000, 0.203, 0.000, 0.0, 0.0),         # cash box:    y  0.053 .. 0.353, z 0 .. 0.150
    (5, 0.003, -0.152, 0.150, 1.0, 0.0),        # watch box B: y -0.355 .. 0.051, z 0.150 .. 0.300
    (0, -0.088, 0.219, 0.150, 90.0, 0.0),       # tray, 160 across, 270 along: y 0.084 .. 0.354, z 0.150 .. 0.270
    (1, 0.088, 0.219, 0.150, 90.0, 0.0),
    (3, -0.002, -0.130, 0.300, -1.0, 0.0),      # gold bar case: y -0.358 .. 0.098, z 0.300 .. 0.400
    (2, 0.004, 0.186, 0.271, 2.0, 0.0),         # third tray across the two: y 0.106 .. 0.266, z 0.271 .. 0.391
]

def loot_boxes(base_z=FLOOR_GAP + 0.0005):
    """World matrices and half sizes of the packed take (for the collision proxies and the review renders)."""
    out = []
    for k, cx, cy, z0, yaw, roll in PACK:
        name, (sx, sy, sz), unity, value = LOOT[k]
        m = (Matrix.Translation((cx, cy, base_z + z0 + sz / 2)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @
             Matrix.Rotation(math.radians(roll), 4, "Y"))
        out.append(dict(name=name, half=(sx / 2, sy / 2, sz / 2), matrix=m, value=value, unity=unity))
    return out


def take_volume():
    return sum(u[0] * u[1] * u[2] for _, _, u, _ in LOOT)