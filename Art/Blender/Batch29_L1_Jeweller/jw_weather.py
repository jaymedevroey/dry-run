"""Weathering of the jeweller in the kit's vertex colour 'Weather' (drylib materials, L1 kit weathering: R adds soot
and grime, G adds moss, algae and damp; read by the ashlar, brick and slate classes). The outer faces of the ashlar
and the slate slopes are first cut into a fine grid (bisect planes) so the colour can carry streaks under every sill,
the band under the cornice, the damp plinth and moss patches; every other face gets (0, 0, 0)."""

import math

import bmesh
from mathutils import Vector, noise

ASHLAR, SLATE, BRICK = "Stone_Ashlar_Buff", "Slate_Roof", "Brick_RedBrown"


def _clamp(v):
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def _enc(v):
    """The byte colour layer stores sRGB and the shader's attribute node reads it back linear: store the sRGB code of
    the wanted value so the material sees R and G as written here."""
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def grid_cut(m, slot, select, step=(0.3, 0.3, 0.3)):
    """Cut the faces of `slot` that pass `select(face)` with planes x, y and z every step (model coordinates)."""
    if slot not in m.slots:
        return 0
    bm = m.bm
    idx = m.slots.index(slot)

    def geom():
        fs = [f for f in bm.faces if f.material_index == idx and select(f)]
        es = {e for f in fs for e in f.edges}
        vs = {v for f in fs for v in f.verts}
        return fs, list(es) + list(vs) + fs

    fs, _ = geom()
    if not fs:
        return 0
    lo = Vector((min(v.co[i] for f in fs for v in f.verts) for i in range(3)))
    hi = Vector((max(v.co[i] for f in fs for v in f.verts) for i in range(3)))
    cuts = 0
    for axis in range(3):
        s = step[axis]
        k = math.floor(lo[axis] / s) + 1
        while k * s < hi[axis] - 1e-4:
            co = Vector((0.0, 0.0, 0.0))
            co[axis] = k * s + 0.0007 * axis
            no = Vector((0.0, 0.0, 0.0))
            no[axis] = 1.0
            _, g = geom()
            bmesh.ops.bisect_plane(bm, geom=g, dist=1e-5, plane_co=co, plane_no=no)
            cuts += 1
            k += 1
    bm.faces.ensure_lookup_table()
    return cuts


def paint(m, fn_by_slot):
    """Write the 'Weather' loop colour: fn(position, face normal) -> (R, G) for the listed slots, 0 elsewhere."""
    bm = m.bm
    lay = bm.loops.layers.color.get("Weather") or bm.loops.layers.color.new("Weather")
    fns = {m.slots.index(s): fn for s, fn in fn_by_slot.items() if s in m.slots}
    for f in bm.faces:
        fn = fns.get(f.material_index)
        n = f.normal.copy()
        for lp in f.loops:
            if fn is None:
                lp[lay] = (0.0, 0.0, 0.0, 1.0)
            else:
                r, g = fn(lp.vert.co, n)
                lp[lay] = (_enc(_clamp(r)), _enc(_clamp(g)), 0.0, 1.0)


def outer_faces(footprint):
    def sel(f):
        n = f.normal
        if abs(n.z) > 0.3:
            return False
        c = f.calc_center_median()
        return not point_in_poly(c.x + n.x * 0.06, c.y + n.y * 0.06, footprint)
    return sel


def ashlar_fn(drips, downpipes=(), base=0.14):
    """drips: (plan a, plan b, edge z, reach) under which soot runs down (sills, hoods); downpipes: plan points."""
    def fn(p, n):
        x, y, z = p
        nz = noise.noise(Vector((x * 1.7, y * 1.7, z * 1.7)))
        r = base + 0.12 * nz
        g = 0.0
        for a, b, ze, reach in drips:
            if z >= ze or ze - z > reach:
                continue
            ab = Vector((b[0] - a[0], b[1] - a[1]))
            L = ab.length
            ap = Vector((x - a[0], y - a[1]))
            t = ap.dot(ab) / (L * L)
            if t < -0.03 or t > 1.03:
                continue
            perp = abs(ap.x * ab.y - ap.y * ab.x) / L
            if perp > 0.4:
                continue
            u = t * L
            f = (1.0 - (ze - z) / reach) ** 1.3
            stripes = 0.55 + 0.45 * math.sin(u * 21.0 + 3.0 * noise.noise(Vector((u * 2.0, ze, 0.3))))
            r += 0.85 * f * stripes
            if ze - z < 0.25:
                g += 0.35 * max(0.0, noise.noise(Vector((u * 6.0, z * 6.0, 1.7))))
        u = x + y                                        # along either street face
        run = noise.noise(Vector((u * 3.3, z * 0.35, 5.1)))
        if run > 0.15:
            r += 0.45 * (run - 0.15) * (0.4 + 0.6 * min(1.0, z / 6.0))   # rain run-off, heavier higher up
        if z > 4.9:
            r += 0.5 * min(1.0, (z - 4.9) / 1.0)
        if 2.9 < z < 3.5:
            r += 0.22 * (z - 2.9) / 0.6
        damp = max(0.0, (0.9 - z) / 0.9)
        r += 0.22 * damp
        g += 0.8 * damp * (0.6 + 0.4 * noise.noise(Vector((x * 3.0, y * 3.0, z * 3.0))))
        moss = noise.noise(Vector((x * 4.3 + 11.0, y * 4.3, z * 4.3)))
        if moss > 0.35 and z < 1.4:
            g += (moss - 0.35) * 2.2
        for dx, dy in downpipes:
            d = math.hypot(x - dx, y - dy)
            if d < 0.45:
                r += 0.35 * (1.0 - d / 0.45)
                if z < 2.0:
                    g += 0.45 * (1.0 - d / 0.45)
        if n.y > 0.5 or n.x < -0.5:          # the backs, never washed by rain from the street side
            r += 0.12
        return r, g
    return fn


def slate_fn(eaves, ridge):
    def fn(p, n):
        x, y, z = p
        low = _clamp((ridge - z) / (ridge - eaves))
        north = max(0.0, n.y)
        patch = noise.noise(Vector((x * 2.4, y * 2.4, z * 2.4)))
        g = 0.3 * low + 0.45 * north + 1.0 * max(0.0, patch) + (0.4 if z < eaves + 0.4 else 0.0)
        return 0.0, g
    return fn


def brick_fn(top):
    def fn(p, n):
        return 0.25 + 0.5 * _clamp((p.z - (top - 1.6)) / 1.6), 0.0
    return fn
