"""Batch08b: the loot bag's game mesh and its sewn and hard parts, built on a simulated shell.

Every state is assembled the same way from the same pattern:
    shell      the simulated shell, decimated (collapse) to what the budget leaves after the parts; UV0 = the flat
               pattern in metres (the weave follows each panel's grain), UV1 "BakeUV" = the pattern packed into a
               1.6 m square (the unique normal map, 2048 px: 1280 px/m)
    sewn       harness bands, zip tape and coil (or the bound mouth edges when open), end-seam piping, D-ring tabs:
               defined on the nominal pattern, carried onto the simulated surface (surface.Surface) and laid on the
               game shell (projected onto it with an offset of half their thickness)
    free       carry handles and shoulder strap: webbing solved as ropes (surface.rope) against the simulated shell
    hard       D-rings, snap hooks, zip sliders and pulls, strap slide: modelled, placed by the surface frame
    high only  stitch rows (3 mm stitches, 1.5 mm gaps) and box-X bar tacks, baked into the normal map
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import pattern as PT
import surface as SF

FN, FB, FL, NW, ZC, TSD, PD = ("Fabric_Nylon", "Fabric_Ballistic", "Fabric_Lining", "Nylon_Webbing", "Zip_Coil",
                               "Tool_Steel_Dark", "Plastic_Dark")
ATLAS = 1.6
WEB_W, WEB_T = 0.038, 0.0018
HY = PT.HARNESS_Y
S_ROOT = 0.150
COLLAPSED = (0.9990, 0.9990)          # a neutral corner of the normal map that no island reaches
END_UV = {"end_neg": (0.0, 0.73), "end_pos": (0.43, 0.73)}


class Mesh:
    """bmesh builder with UV0 ("UVMap", metres) and UV1 ("BakeUV", the unique atlas) and material slots."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uv0 = self.bm.loops.layers.uv.new("UVMap")
        self.uv1 = self.bm.loops.layers.uv.new("BakeUV")
        self.slots = []

    def slot(self, s):
        if s not in self.slots:
            self.slots.append(s)
        return self.slots.index(s)

    def v(self, co):
        return self.bm.verts.new(Vector(co))

    def f(self, vs, slot, uv0=None, uv1=None):
        face = self.bm.faces.new(vs)
        face.material_index = self.slot(slot)
        for k, lp in enumerate(face.loops):
            lp[self.uv0].uv = uv0[k] if uv0 else (0.0, 0.0)
            lp[self.uv1].uv = uv1[k] if uv1 else COLLAPSED
        return face

    def tris(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)

    def obj(self, coll, materials, sharp_deg=40.0, recalc=True):
        bm = self.bm
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        ngons = [f for f in bm.faces if len(f.verts) > 4]
        if ngons:
            bmesh.ops.triangulate(bm, faces=ngons)
        bm.normal_update()
        sh = math.radians(sharp_deg)
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < sh
        for f in bm.faces:
            f.smooth = True
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        ob = bpy.data.objects.new(self.name, me)
        coll.objects.link(ob)
        for s in self.slots:
            me.materials.append(materials[s])
        return ob


class Atlas:
    """Shelf packing of the webbing strips into the free part of the UV1 square (metres, 1.6 m square)."""

    def __init__(self):
        self.regions = [[0.86, 0.73, 1.55, 1.16], [0.0, 1.16, 1.55, 1.55]]
        self.cur = [[r[0], r[1], 0.0] for r in self.regions]

    def alloc(self, w, h, pad=0.010):
        for r, c in zip(self.regions, self.cur):
            if w + pad > r[2] - r[0]:
                continue
            if c[0] + w + pad > r[2]:
                c[0], c[1], c[2] = r[0], c[1] + c[2], 0.0
            if c[1] + h + pad > r[3]:
                continue
            at = (c[0] + pad / 2, c[1] + pad / 2)
            c[0] += w + pad
            c[2] = max(c[2], h + pad)
            return at
        return None


def _uv1(at, a, b):
    return ((at[0] + a) / ATLAS, (at[1] + b) / ATLAS) if at is not None else COLLAPSED


def ribbon(m, pts, ups, w, t, slot, atlas=None, bottom_atlas=False, centre=0.0, sewn=False):
    """Flat strip (webbing, tape, binding) of width w and thickness t along pts, its broad faces facing ups.
    centre: shift across the strip. UV0: metres along and across (the rib follows the run). UV1: the top face (and
    optionally the bottom face) packed into the atlas; edges and caps collapsed."""
    pts = [Vector(p) for p in pts]
    if sewn:
        return _sewn_ribbon(m, pts, ups, w, t, slot, atlas)
    fr = SF.frames_along(pts, ups)
    along = [0.0]
    for a, b in zip(pts, pts[1:]):
        along.append(along[-1] + (b - a).length)
    corners = [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)]
    rings = []
    for p, (tg, sd, up) in zip(pts, fr):
        rings.append([m.v(p + sd * (a + centre) + up * b) for a, b in corners])
    total = along[-1]
    top = atlas.alloc(total, w) if atlas is not None else None
    bot = atlas.alloc(total, w) if (atlas is not None and bottom_atlas) else None
    for i in range(len(pts) - 1):
        for k in range(4):
            if sewn and k == 0:            # sewn flat on the shell: no underside (round 2 budget)
                continue
            k2 = (k + 1) % 4
            vs = (rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k])
            ca, cb = corners[k], corners[k2]
            if k in (0, 2):
                uv0 = [(along[i], ca[0]), (along[i], cb[0]), (along[i + 1], cb[0]), (along[i + 1], ca[0])]
                at = top if k == 2 else bot
                uv1 = [_uv1(at, along[i], ca[0] + w / 2), _uv1(at, along[i], cb[0] + w / 2),
                       _uv1(at, along[i + 1], cb[0] + w / 2), _uv1(at, along[i + 1], ca[0] + w / 2)] if at else None
            else:
                uv0 = [(along[i], ca[1]), (along[i], cb[1]), (along[i + 1], cb[1]), (along[i + 1], ca[1])]
                uv1 = None
            m.f(vs, slot, uv0, uv1)
    if not sewn:
        m.f(list(reversed(rings[0])), slot)
        m.f(rings[-1], slot)
    return rings, top


def _sewn_ribbon(m, pts, ups, w, t, slot, atlas):
    """Round 3: webbing sewn flat on the shell as a closed solid at the cost of the open one: the top face and two
    sides that slope to a keel under the strap's centre line (hidden against the shell), square-cut, capped ends."""
    fr = SF.frames_along(pts, ups)
    along = [0.0]
    for a, b in zip(pts, pts[1:]):
        along.append(along[-1] + (b - a).length)
    corners = [(0.0, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)]
    rings = [[m.v(p + sd * a + up * b) for a, b in corners] for p, (tg, sd, up) in zip(pts, fr)]
    top = atlas.alloc(along[-1], w) if atlas is not None else None
    for i in range(len(pts) - 1):
        for k in range(3):
            k2 = (k + 1) % 3
            vs = (rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k])
            ca, cb = corners[k], corners[k2]
            uv0 = [(along[i], ca[0]), (along[i], cb[0]), (along[i + 1], cb[0]), (along[i + 1], ca[0])]
            uv1 = None
            if k == 1 and top is not None:
                uv1 = [_uv1(top, along[i], ca[0] + w / 2), _uv1(top, along[i], cb[0] + w / 2),
                       _uv1(top, along[i + 1], cb[0] + w / 2), _uv1(top, along[i + 1], ca[0] + w / 2)]
            m.f(vs, slot, uv0, uv1)
    m.f(list(reversed(rings[0])), slot)
    m.f(rings[-1], slot)
    return rings, top


def tube(m, pts, ups, section, slot, closed=False, caps=True):
    pts = [Vector(p) for p in pts]
    fr = SF.frames_along(pts + ([pts[0]] if closed else []), list(ups) + ([ups[0]] if closed else []))[:len(pts)]
    n = len(section)
    rings = [[m.v(p + sd * a + up * b) for a, b in section] for p, (tg, sd, up) in zip(pts, fr)]
    per = sum((Vector(section[(k + 1) % n]) - Vector(section[k])).length for k in range(n))
    segs = len(pts) if closed else len(pts) - 1
    a0 = 0.0
    for i in range(segs):
        i2 = (i + 1) % len(pts)
        a1 = a0 + (pts[i2] - pts[i]).length
        for k in range(n):
            k2 = (k + 1) % n
            m.f((rings[i][k], rings[i][k2], rings[i2][k2], rings[i2][k]), slot,
                [(a0, per * k / n), (a0, per * (k + 1) / n), (a1, per * (k + 1) / n), (a1, per * k / n)])
        a0 = a1
    if not closed and caps:
        m.f(list(reversed(rings[0])), slot)
        m.f(rings[-1], slot)
    return rings


def rect(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def circle(r, n, phase=0.0):
    return [(r * math.cos(phase + 2 * math.pi * k / n), r * math.sin(phase + 2 * math.pi * k / n)) for k in range(n)]


def rrect(w, h, r, seg=1):
    out = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        cx, cy = sx * (w / 2 - r), sy * (h / 2 - r)
        for s in range(seg + 1):
            a = math.radians(a0 + 90 * s / seg)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def box(m, mw, half, slot, bevel=0.0):
    """A box in the frame mw (Matrix 4x4) with half sizes; a chamfer of `bevel` on every edge."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.transform(Matrix.Diagonal((half[0] * 2, half[1] * 2, half[2] * 2, 1.0)))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    bm.transform(mw)
    vmap = {v: m.v(v.co) for v in bm.verts}
    for f in bm.faces:
        m.f([vmap[v] for v in f.verts], slot)
    bm.free()


def frame(tg, n, at):
    """4x4 frame: x along tg, z along n (orthogonalised), y = z cross x, origin at."""
    tg = Vector(tg).normalized()
    n = Vector(n)
    n = (n - tg * n.dot(tg)).normalized()
    y = n.cross(tg)
    mw = Matrix((tuple(tg), tuple(y), tuple(n))).transposed().to_4x4()
    mw.translation = Vector(at)
    return mw

# ---------------------------------------------------------------- stitches (high poly only, baked)

def stitch_row(m, pts, ups, length=0.003, gap=0.0015, w=0.0008, h=0.00045):
    """A row of lock stitches along pts (on the surface whose normals are ups): one raised thread box each."""
    pts = [Vector(p) for p in pts]
    ups = [Vector(u) for u in ups]
    seg = [(pts[k + 1] - pts[k]).length for k in range(len(pts) - 1)]
    total = sum(seg)

    def at(sv):
        k, rem = 0, sv
        while k < len(seg) - 1 and rem > seg[k]:
            rem -= seg[k]
            k += 1
        f = min(1.0, rem / max(seg[k], 1e-9))
        return pts[k].lerp(pts[k + 1], f), ups[k].lerp(ups[k + 1], f).normalized()

    s, count = gap, 0
    while s + length < total:
        p0, u0 = at(s)
        p1, _ = at(s + length)
        d = p1 - p0
        if d.length > 1e-6:
            box(m, frame(d, u0, (p0 + p1) / 2 + u0 * (h / 2)), (d.length / 2, w / 2, h / 2), NW)
            count += 1
        s += length + gap
    return count


def box_x(m, c, u, n, w, h):
    """A box-X bar tack (rectangle w x h and both diagonals of dense thread) raised on the surface at c; u is the
    direction of w."""
    c, u, n = Vector(c), Vector(u).normalized(), Vector(n).normalized()
    v = n.cross(u).normalized()
    cs = [c + u * (su * w / 2) + v * (sv * h / 2) for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)):
        d = cs[b] - cs[a]
        box(m, frame(d, n, (cs[a] + cs[b]) / 2 + n * 0.0004), (d.length / 2 + 0.0005, 0.0006, 0.0004), NW)


# ---------------------------------------------------------------- the shell

def shell_mesh(pat, co, name="Shell"):
    """The simulated shell with its pattern UVs and panel materials (pattern topology)."""
    m = Mesh(name)
    vs = [m.v(c) for c in co]
    for k, f in enumerate(pat.faces):
        panel = pat.face_panel[k]
        slot = FB if panel == "base" else FN
        uv0, uv1 = [], []
        pats = [pat.pat[i] for i in f]
        if panel in ("end_pos", "end_neg"):
            # the ring vertices carry tube coordinates; on the end panel every corner takes its (x, z) on the panel
            pats = [(panel, pat.verts[i].x, pat.verts[i].z) for i in f]
        wrap = any(p[0] == "tube" and p[1] > PT.P * 0.75 for p in pats)
        for (kind, a, b) in pats:
            if kind == "tube":
                s = PT.P if (wrap and a < 1e-6) else a
                uv0.append((s, b))
                uv1.append((s / ATLAS, (b + PT.L / 2) / ATLAS))
            else:
                ox, oz = END_UV[kind]
                uv0.append((a + (0.0 if kind == "end_pos" else 1.0), b))
                uv1.append(((ox + a + PT.W / 2) / ATLAS, (oz + b) / ATLAS))
        m.f([vs[i] for i in f], slot, uv0, uv1)
    return m


def shell_object(pat, co, coll, materials, name):
    """Shell object wound as the nominal pattern (outward), smooth shaded."""
    m = shell_mesh(pat, co, name)
    ob = m.obj(coll, materials, sharp_deg=180.0, recalc=False)
    # the pattern faces are wound by Pattern.mesh(); copy that winding
    ref = pat.mesh("__ref", coll)
    flip = [p.index for p, q in zip(ob.data.polygons, ref.data.polygons) if list(p.vertices) != list(q.vertices)]
    bpy.data.objects.remove(ref, do_unlink=True)
    if flip:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in flip], flip_multires=False)
        bm.to_mesh(ob.data)
        bm.free()
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def decimate(ob, target_tris, log=None, keep=()):
    """Collapse decimation to target_tris; vertices in `keep` (the mouth edges) are left where they are."""
    t0 = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    mod = ob.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    if keep:
        vg = ob.vertex_groups.new(name="Decimate")
        vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
        vg.add(list(keep), 0.0, "REPLACE")
        mod.vertex_group = vg.name
        mod.vertex_group_factor = 1.0
    mod.ratio = max(0.01, min(1.0, target_tris / max(1, t0)))
    mod.use_collapse_triangulate = True
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    t1 = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if keep and "Decimate" in ob.vertex_groups:
        ob.vertex_groups.remove(ob.vertex_groups["Decimate"])
    if log:
        log(f"  decimate {ob.name}: {t0} -> {t1} triangles (target {target_tris})")
    return t1


def solidify_inside(ob, t, materials, log=None):
    """Open state: a lining layer t inside the shell (Fabric_Lining, sharing the shell's UVs) and a rim along the
    mouth edges (under the binding), so the shell is a closed solid with the lining facing into the bag."""
    me = ob.data
    names = [mt.name for mt in me.materials]
    for s in (FL, NW):
        if s not in names:
            me.materials.append(materials[s])
            names.append(s)
    fl, nw = names.index(FL), names.index(NW)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    outer = list(bm.faces)
    open_edges = [e for e in bm.edges if len(e.link_faces) == 1]
    def inset(v):
        # where the shell folds sharply (the mouth corners), the vertex normal is no inward direction: keep the lining
        # close there instead of letting it shoot out through the shell (round 3: those were the rim shards)
        fn = [f.normal for f in v.link_faces]
        k = min((fv.dot(v.normal) for fv in fn), default=1.0)
        return v.co - v.normal * (t if k > 0.5 else t * max(0.15, k))

    vmap = {v: bm.verts.new(inset(v)) for v in list(bm.verts)}
    layers = [bm.loops.layers.uv[k] for k in range(len(bm.loops.layers.uv))]
    for f in outer:
        src = list(f.loops)[::-1]
        nf = bm.faces.new([vmap[lp.vert] for lp in src])
        nf.material_index = fl
        nf.smooth = True
        for lp, sl in zip(nf.loops, src):
            for L in layers:
                lp[L].uv = COLLAPSED if L.name == "BakeUV" else sl[L].uv
    rim = 0
    for e in open_edges:
        f0 = e.link_faces[0]
        a, b = e.verts
        order = [lp.vert for lp in f0.loops]
        ia = order.index(a)
        vs = [b, a, vmap[a], vmap[b]] if order[(ia + 1) % len(order)] is b else [a, b, vmap[b], vmap[a]]
        rf = bm.faces.new(vs)
        rf.material_index = nw
        rf.smooth = False
        for lp in rf.loops:
            for L in layers:
                lp[L].uv = COLLAPSED if L.name == "BakeUV" else (0.0, 0.0)
        rim += 1
    for e in bm.edges:
        lf = e.link_faces
        e.smooth = not (len(lf) == 2 and ((lf[0].material_index == nw) != (lf[1].material_index == nw)))
    bm.to_mesh(me)
    bm.free()
    if log:
        log(f"  lining: {len(outer)} faces inside, {rim} rim faces")


# ---------------------------------------------------------------- hard parts

def d_ring(m, mw, w=0.040, depth=0.030, r=0.0022):
    """A welded steel D-ring: straight bar (w) along x, the D bulging along +y, wire radius r; mw places it."""
    pts = [Vector((-w / 2 + w * k / 2, 0.0, 0.0)) for k in range(2)]
    for k in range(9):
        a = math.pi * k / 8
        pts.append(Vector((w / 2 * math.cos(a), depth * math.sin(a), 0.0)))
    pts = [mw @ p for p in pts[:-1]]
    n = mw.to_3x3() @ Vector((0, 0, 1))
    tube(m, pts, [n] * len(pts), circle(r, 4, math.pi / 4), TSD, closed=True)


def snap_hook(m, mw):
    """Swivel snap hook, about 75 x 28 mm: forged hook (hook end at the origin, body along +y, the gate on the -x
    side, sprung against the hook tip), a swivel barrel and a round eye of 12 segments at y = 70 mm; mw places it."""
    n = mw.to_3x3() @ Vector((0, 0, 1))
    body = [(0.0, 0.050, 0.0), (0.0, 0.030, 0.0), (0.001, 0.014, 0.0), (-0.004, 0.004, 0.0), (-0.011, 0.000, 0.0),
            (-0.018, 0.004, 0.0), (-0.020, 0.013, 0.0)]
    tube(m, [mw @ Vector(p) for p in body], [n] * len(body), [(0.0, -0.0025), (0.00425, 0.0), (0.0, 0.0025), (-0.00425, 0.0)], TSD)
    g = [mw @ Vector(p) for p in ((-0.019, 0.014, 0.0), (-0.010, 0.026, 0.0), (-0.002, 0.038, 0.0))]
    tube(m, g, [n] * 3, circle(0.0014, 4), TSD)
    barrel = [mw @ Vector((0.0, y, 0.0)) for y in (0.050, 0.056)]
    tube(m, barrel, [mw.to_3x3() @ Vector((1, 0, 0))] * 2, circle(0.0040, 6), TSD)
    eye = [mw @ Vector((0.011 * math.sin(a), 0.067 - 0.010 * math.cos(a), 0.0)) for a in [2 * math.pi * k / 12 for k in range(12)]]
    tube(m, eye, [n] * 12, circle(0.0021, 3), TSD, closed=True)

def slider(m, mw, pull_dir=1.0):
    """Coil zip slider (#10, 30 x 14 x 9 mm) with its puller and a plastic pull tab; x along the chain."""
    box(m, mw @ Matrix.Translation((0, 0, 0.0040)), (0.0150, 0.0070, 0.0035), TSD, bevel=0.0012)
    box(m, mw @ Matrix.Translation((pull_dir * 0.004, 0, 0.0085)), (0.0070, 0.0028, 0.0013), TSD)
    ring = [mw @ Vector((pull_dir * (0.012 + 0.004 * math.cos(a)), 0.0035 * math.sin(a), 0.0075))
            for a in [2 * math.pi * k / 6 for k in range(6)]]
    n = mw.to_3x3() @ Vector((0, 1, 0))
    tube(m, ring, [n] * 6, circle(0.0009, 3), TSD, closed=True)
    box(m, mw @ Matrix.Translation((pull_dir * 0.034, 0, 0.0035)), (0.017, 0.0055, 0.0016), PD)


def slide_buckle(m, mw, w=0.042):
    """Tri-glide (strap length adjuster) across the strap: two side bars and three cross bars."""
    for y in (-0.008, 0.0, 0.008):
        box(m, mw @ Matrix.Translation((0, y, 0.0)), (w / 2, 0.0015, 0.0018), PD)
    for x in (-w / 2, w / 2):
        box(m, mw @ Matrix.Translation((x, 0, 0.0)), (0.0018, 0.0095, 0.0020), PD)