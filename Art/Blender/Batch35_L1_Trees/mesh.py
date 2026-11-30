"""Meshing of batch 35: stems to tapering tubes (Bark), sprays to folded alpha-cut cards, the far versions, and the
Blender object with UVs and custom normals.

Normals: tubes carry their analytic radial normals; cards carry bent normals (a blend of the card normal and the
direction from the crown centre), so a crown shades as one volume while its cards stay see-through. Both are written
as custom split normals and exported in the FBX.
"""

import math
from collections import Counter, defaultdict

import bpy
from mathutils import Vector

import atlas as A
from grow import UP, perp, rand_unit, rotate, outward

SLOT_BARK = "Bark"


class MeshData:
    def __init__(self):
        self.co = []
        self.nrm = []
        self.faces = []
        self.fmat = []
        self.fuv = []

    def v(self, co, n):
        self.co.append(Vector(co))
        self.nrm.append(Vector(n).normalized() if Vector(n).length > 1e-9 else Vector((0, 0, 1)))
        return len(self.co) - 1

    def face(self, idx, uvs, mat):
        self.faces.append(tuple(idx))
        self.fuv.append(list(uvs))
        self.fmat.append(mat)

    def tris(self):
        return sum(len(f) - 2 for f in self.faces)


def frames(pts):
    """Parallel-transport frames (tangent, normal) along a polyline."""
    n = len(pts)
    tans = []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        t = (b - a)
        tans.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    nr = perp(tans[0])
    out = []
    for i in range(n):
        t = tans[i]
        nr = (nr - t * nr.dot(t))
        if nr.length < 1e-6:
            nr = perp(t)
        nr.normalize()
        out.append((t, nr))
    return out


def tube(md, stem, sides, mat=0, flare=None, every=1, close=True, v_scale=0.5):
    pts = stem.pts[::every]
    rad = stem.rad[::every]
    if (len(stem.pts) - 1) % every:
        pts.append(stem.pts[-1])
        rad.append(stem.rad[-1])
    if len(pts) < 2:
        return
    fr = frames(pts)
    circ = 2 * math.pi * max(rad[0], 0.01)
    wraps = max(1, int(round(circ / 1.2)))
    rings = []
    vacc = 0.0
    vs = []
    for i, (p, r) in enumerate(zip(pts, rad)):
        if i:
            vacc += (pts[i] - pts[i - 1]).length
        t, nr = fr[i]
        bn = t.cross(nr)
        ring = []
        for j in range(sides + 1):
            a = 2 * math.pi * (j % sides) / sides
            dirv = nr * math.cos(a) + bn * math.sin(a)
            rr = r
            if flare is not None:
                rr = r * flare(p.z, a)
            ring.append(md.v(p + dirv * rr, dirv))
        rings.append(ring)
        vs.append(vacc * v_scale)
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for j in range(sides):
            u0 = wraps * j / sides
            u1 = wraps * (j + 1) / sides
            md.face((a[j], a[j + 1], b[j + 1], b[j]), [(u0, vs[i]), (u1, vs[i]), (u1, vs[i + 1]), (u0, vs[i + 1])],
                    mat)
    if close:
        t, _ = fr[-1]
        tipv = md.v(pts[-1] + t * max(rad[-1] * 1.5, 0.004), t)
        last = rings[-1]
        for j in range(sides):
            u0 = wraps * j / sides
            u1 = wraps * (j + 1) / sides
            md.face((last[j], last[j + 1], tipv), [(u0, vs[-1]), (u1, vs[-1]), ((u0 + u1) / 2, vs[-1] + 0.02)], mat)


def flare_fn(P, rng):
    T = P["trunk"]
    amp = T.get("flare", 0.5)
    lobes = T.get("lobes", 5)
    ph = rng.uniform(0, 6.28)

    def f(z, a):
        z = max(0.0, z)
        e = math.exp(-z / T.get("flare_h", 0.45))
        lobe = max(0.0, math.cos(lobes * a + ph + 0.4 * math.sin(3 * a))) ** 1.5
        return 1.0 + amp * e * (0.35 + 0.65 * lobe)
    return f


class Card:
    __slots__ = ("base", "up", "side", "nrm", "w", "h", "tile", "fold")

    def __init__(self, base, up, side, nrm, w, h, tile, fold):
        self.base, self.up, self.side, self.nrm = base, up, side, nrm
        self.w, self.h, self.tile, self.fold = w, h, tile, fold


def make_card(base, up_dir, w, h, tile, rng, fold=0.18, roll=None):
    up_dir = up_dir.normalized()
    s = perp(up_dir)
    s = rotate(s, up_dir, rng.uniform(0, 2 * math.pi) if roll is None else roll)
    n = up_dir.cross(s).normalized()
    return Card(base, up_dir, s, n, w, h, tile, fold)


def emit_card(md, c, mat, centre, bend=0.65, squash=(1.0, 1.0)):
    """A card folded along its stem line (two quads, four triangles), or flat when fold == 0 (one quad)."""
    hw = c.w * 0.5
    f = c.fold * c.w
    b = c.base
    top = c.up * c.h
    if c.fold > 0:
        cols = [(-hw, 0.0, 0.0), (0.0, f, 0.5), (hw, 0.0, 1.0)]
    else:
        cols = [(-hw, 0.0, 0.0), (hw, 0.0, 1.0)]
    idx_b, idx_t = [], []
    for sx, nz, s in cols:
        for row, lst in ((0, idx_b), (1, idx_t)):
            p = b + c.side * sx + c.nrm * nz + top * row
            rad = p - centre
            rad = Vector((rad.x / squash[0], rad.y / squash[0], rad.z / squash[1]))
            nn = c.nrm if c.nrm.dot(rad) >= 0 else -c.nrm
            n = (rad.normalized() * bend + nn * (1 - bend)) if rad.length > 1e-6 else nn
            lst.append((md.v(p, n), A.tile_uv(c.tile, s, row)))
    # winding: the front face looks out of the crown, so a two-sided material sees the outward (lit) side
    mid = b + top * 0.5 - centre
    outward_front = c.side.cross(c.up).dot(mid) >= 0
    for k in range(len(cols) - 1):
        (b0, ub0), (b1, ub1) = idx_b[k], idx_b[k + 1]
        (t0, ut0), (t1, ut1) = idx_t[k], idx_t[k + 1]
        if outward_front:
            md.face((b0, b1, t1, t0), [ub0, ub1, ut1, ut0], mat)
        else:
            md.face((t0, t1, b1, b0), [ut0, ut1, ub1, ub0], mat)

def crown_centre(P):
    base = P.get("crown_base", 0.0)
    H = P["height"]
    return Vector((0, 0, base + (H - base) * 0.5)), (max(0.5, P["crown_w"] / 2), max(0.5, (H - base) / 2))


def place_cards(stems, spec, rng, P, tiles_key="tiles"):
    cards = []
    if not spec:
        return cards
    dens = spec.get("density", 1.0) * P.get("card_density", 1.0)
    for st in stems:
        if st.level not in spec["levels"]:
            continue
        if rng.random() > spec.get("frac", 1.0):
            continue
        lo, hi = spec.get("per", (1, 1))
        n = rng.randint(lo, hi)
        x = n * dens
        n = int(x) + (1 if rng.random() < x - int(x) else 0)
        for k in range(max(0, n)):
            t = rng.uniform(*spec.get("along", (0.6, 1.0))) if k else spec.get("along", (0.6, 1.0))[1]
            p, d, r = st.point_at(t)
            if spec.get("shell", 0.0):
                cc, sq = crown_centre(P)
                q = p - cc
                if (Vector((q.x / sq[0], q.y / sq[0], q.z / sq[1]))).length < spec["shell"]:
                    continue
            up = (d + rand_unit(rng) * spec.get("jit", 0.45) + UP * spec.get("up", 0.25)
                  + outward(p) * spec.get("out", 0.3))
            if spec.get("hang", 0.0):
                up = (up.normalized() - UP * spec["hang"])
            if up.length < 1e-4:
                up = UP.copy()
            s = rng.uniform(*spec["size"]) * P.get("card_scale", 1.0)
            tile = rng.choice(spec[tiles_key])
            c = make_card(p - up.normalized() * 0.03 * s, up, s, s, tile, rng, fold=spec.get("fold", 0.18))
            cards.append(c)
    return cards


def build_near(P, stems, env, rng):
    md = MeshData()
    sides = P.get("sides", (12, 7, 5, 3))
    fl = flare_fn(P, rng)
    for st in stems:
        sd = sides[min(st.level, len(sides) - 1)]
        tube(md, st, sd, 0, flare=fl if st.level == 0 else None, close=True)
    cards = place_cards(stems, P.get("leaves"), rng, P)
    cards += place_cards(stems, P.get("twigs"), rng, P)
    centre, sq = crown_centre(P)
    for c in cards:
        emit_card(md, c, 1, centre, bend=P.get("bend", 0.65), squash=sq)
    return md, cards


def build_far(P, stems, cards, rng, budget=590):
    """Same skeleton, reduced: trunk and limbs as low tubes, the near cards merged by voxel into a few large ones."""
    far_level = P.get("far_level", 1)
    centre, sq = crown_centre(P)
    size = max(P["crown_w"], P["height"])
    vox = size / P.get("far_vox", 5.0)
    for attempt in range(12):
        md = MeshData()
        fs = P.get("far_sides", (6, 3, 3))
        far_stems = [st for st in stems if st.level <= far_level and (st.level == 0 or st.length >= size * 0.12)]
        far_stems.sort(key=lambda s: (s.level, -s.length))
        for st in far_stems:
            every = 3 if st.level == 0 else 3
            before = md.tris()
            tube(md, st, fs[min(st.level, len(fs) - 1)], 0, every=every, close=True)
            if md.tris() > budget * 0.55 and st.level > 0:
                break
        wood = md.tris()
        groups = defaultdict(list)
        for c in cards:
            m = c.base + c.up * c.h * 0.5
            groups[(int(math.floor(m.x / vox)), int(math.floor(m.y / vox)), int(math.floor(m.z / vox)))].append(c)
        out = []
        for key, cs in groups.items():
            if len(cs) < P.get("far_min", 2):
                continue
            m = Vector((0, 0, 0))
            u = Vector((0, 0, 0))
            for c in cs:
                m += c.base + c.up * c.h * 0.5
                u += c.up
            m /= len(cs)
            u = (u / len(cs) + UP * 0.3).normalized()
            tile = Counter(c.tile for c in cs).most_common(1)[0][0]
            s = vox * P.get("far_card", 1.35) * min(1.0, 0.55 + 0.08 * len(cs))
            out.append(make_card(m - u * s * 0.5, u, s, s, tile, rng, fold=0.0))
            if len(cs) >= P.get("far_cross", 6):
                out.append(make_card(m - u * s * 0.5, u, s, s, tile, rng, fold=0.0,
                                     roll=None))
        tris = wood + 2 * len(out)
        if tris <= budget:
            for c in out:
                emit_card(md, c, 1, centre, bend=P.get("bend", 0.65), squash=sq)
            return md
        vox *= 1.12
    keep = max(0, (budget - wood) // 2)
    for c in out[:keep]:
        emit_card(md, c, 1, centre, bend=P.get("bend", 0.65), squash=sq)
    return md


def to_object(md, name, slots, materials, collection):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(c) for c in md.co], [], md.faces)
    me.update()
    uvl = me.uv_layers.new(name="UVMap")
    k = 0
    flat = []
    for f, uvs in zip(md.faces, md.fuv):
        flat.extend(uvs)
    for i, loop_uv in enumerate(uvl.data):
        loop_uv.uv = flat[i]
    for poly, m in zip(me.polygons, md.fmat):
        poly.material_index = m
        poly.use_smooth = True
    loop_normals = []
    for poly in me.polygons:
        for li in poly.loop_indices:
            loop_normals.append(tuple(md.nrm[me.loops[li].vertex_index]))
    me.normals_split_custom_set(loop_normals)
    for s in slots:
        me.materials.append(materials[s])
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    return ob