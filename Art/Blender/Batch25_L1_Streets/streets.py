"""Batch 25 geometry: the street ground of L1 (G01 to G10), its height field, puddle and wetness fields, kerbs, gully
holes, thin road markings and patches. Level coordinates throughout (x east, z north, y up, metres); the mesh
builders write Blender (x, z, y).

Height model (one field for every mesh, so shared edges meet without cracks):
- carriageways and bays: -0.12 at every kerb and every pinned neighbour edge, rising to a crown of +0.06 at 3.2 m or more
  from them, a 10 mm channel dip 0.15 m out from each kerb, small undulation, puddle hollows up to 8 mm; the last metre
  before the roadworks (G14, y -0.15) falls the 30 mm to meet it;
- pavements: 0 at every building line and neighbour edge and at the kerb back; settled flags (up to 8 mm) and puddle
  hollows (6 mm) inside; the dropped kerb at the corner lowers kerb and pavement by 95 mm over a 1.2 m ramp;
- covers: the field is flattened to the cover's centre height under every gully and manhole (0.1 m margin, 0.3 m blend).

Vertex colour mask (colour attribute "Wet", linear float, exported as the FBX vertex colour):
  R = wetness: 0 dry, about 0.4 damp (the overcast wet street), 1 standing water;
  G = dirt: mud tracked from the roadworks, grit in the channels (ground); paint wear 0 fresh to 1 worn off (markings);
  B = 0 (unused); A = 1.
"""

import math

import bmesh
from mathutils import Vector, noise

ROAD_Y = -0.12
CROWN = 0.06
CROWN_W = 3.2
SKIRT = -0.35
GRID = 0.25
KERB_W = 0.15
DROP = 0.095          # dropped kerb: upstand 120 mm down to 25 mm
ARC_C, ARC_R = (-2.6, -2.4), 1.2


def arc_pts(c, r, a0, a1, n):
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((round(c[0] + r * math.cos(a), 6), round(c[1] + r * math.sin(a), 6)))
    return out


ARC = arc_pts(ARC_C, ARC_R, 180, 270, 12)                  # (-3.8, -2.4) to (-2.6, -3.6)
ARC_BACK = arc_pts(ARC_C, ARC_R - KERB_W, 180, 270, 12)    # kerb back line on the corner

# ---------------------------------------------------------------- polygons (level x, z)
# G01 takes the corner piece between the kerb radius and the JSON chamfer of G09 (no id owns it in the JSON) and leaves
# out the loading bay G08, which the JSON polygon of G01 overlaps.
POLYS = {
    "G01": [(-7.4, -3.6), (-3.8, -3.6)] + ARC + [(9.2, -3.6), (9.2, -5.8), (15.0, -5.8), (15.0, -3.6), (17.5, -3.6),
                                                  (15.98, -11.2), (15.14, -11.2), (-7.4, -11.2)],
    "G02": [(-7.4, -3.6), (-3.8, -3.6), (-3.8, 17.5), (-7.4, 17.5)],
    "G03": [(-9.4, -13.4), (-7.4, -13.4), (-7.4, -3.6), (-9.4, -3.6)],
    "G04": [(-7.4, -11.2), (15.14, -11.2), (15.14, -13.4), (-7.4, -13.4)],
    "G05": [(-9.4, 2.9), (-7.4, 2.9), (-7.4, 13.7), (-9.4, 13.7)],
    "G06": [(-9.4, -3.6), (-7.4, -3.6), (-7.4, 2.9), (-9.4, 2.9)],
    "G07": [(-9.4, 13.7), (-7.4, 13.7), (-7.4, 17.5), (-9.4, 17.5)],
    "G08": [(9.2, -3.6), (15.0, -3.6), (15.0, -5.8), (9.2, -5.8)],
    # Flag areas: the JSON pavement polygons less the 0.15 m kerb band (the kerb stones are their own solids).
    "G09": [(-3.65, 2.2), (-3.65, -2.4)] + ARC_BACK[1:-1] + [(-2.6, -3.45), (17.5, -3.45), (18.1, -0.6), (12.8, -0.6),
                                                            (12.8, 0.0), (0.0, 0.0), (-1.3, 2.2)],
    "G10": [(-3.65, 2.2), (-1.3, 2.2), (-1.3, 6.0), (0.011, 17.5), (-3.65, 17.5)],
}
NAMES = {"G01": "QuayRoad", "G02": "CanalSide", "G03": "Junction", "G04": "QuayBays", "G05": "CanalBays",
         "G06": "QuayStripSouth", "G07": "QuayStripNorth", "G08": "LoadingBay", "G09": "NorthPavement",
         "G10": "TerracePavement"}
PAVEMENT = {"G09", "G10"}
# UV frame per mesh: u runs along the kerb (the flag courses), v across.
UV_ALONG_Z = {"G02", "G05", "G06", "G07", "G10"}

# Kerb runs (front line on the road side, traversed so the pavement lies on the left), owner id per run.
KERB_RUNS = [
    ("G10", [(-3.8, 17.5), (-3.8, 2.2)], 0.915),
    ("G09", [(-3.8, 2.2), (-3.8, -2.4)], 0.915),
    ("G09", ARC, 0.32),
    ("G09", [(-2.6, -3.6), (17.5, -3.6)], 0.915),
]
KERB_SEGS = []
for _, pts, _ in KERB_RUNS:
    KERB_SEGS += list(zip(pts[:-1], pts[1:]))
# Kerbs of the quay walkways (G11, G12 build them); the road falls to them as to its own kerbs.
QUAY_KERB_SEGS = [((-9.4, -13.4), (-9.4, 17.5)), ((-9.4, -13.4), (15.14, -13.4))]
# Road edges pinned at -0.12 against neighbours: underpass G17 and the viaduct pier, and the roadworks edge.
PIN_SEGS = [((15.98, -11.2), (17.5, -3.6)), ((15.14, -13.4), (15.14, -11.2)), ((15.14, -11.2), (15.98, -11.2)),
            ((-9.4, 17.5), (-3.8, 17.5))]
ALL_KERBS = KERB_SEGS + QUAY_KERB_SEGS

# Covers: centre x, z, Unity yaw (long side along x at 0); half sizes along / across
GULLY_HALF = (0.26, 0.19)
MANHOLE_HALF = (0.375, 0.375)
GULLIES = [
    (1.5, -3.8, 0), (8.4, -3.8, 0), (16.2, -3.8, 0),          # north kerb, Quay Road
    (-4.0, -0.6, 90), (-4.0, 7.0, 90), (-4.0, 15.0, 90),      # east kerb, Canal Side
    (-9.2, -6.0, 90), (-9.2, 1.5, 90), (-9.2, 15.2, 90),      # quay kerb, Canal Side
    (-8.0, -13.2, 0), (3.0, -13.2, 0), (11.0, -13.2, 0),      # quay kerb, Quay Road bays
]
MANHOLES = [(4.0, -8.3, 3), (12.5, -6.9, -2), (-6.4, 8.0, 88), (-6.0, -7.2, 15)]


def covers():
    out = []
    for x, z, yaw in GULLIES:
        out.append(("Gully", x, z, yaw, GULLY_HALF))
    for x, z, yaw in MANHOLES:
        out.append(("Manhole", x, z, yaw, MANHOLE_HALF))
    return out

# ---------------------------------------------------------------- small maths

def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def seg_dist(p, a, b):
    ax, az = a
    dx, dz = b[0] - ax, b[1] - az
    L2 = dx * dx + dz * dz
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - az) * dz) / L2))
    qx, qz = ax + t * dx - p[0], az + t * dz - p[1]
    return math.sqrt(qx * qx + qz * qz)


def min_dist(p, segs):
    return min(seg_dist(p, a, b) for a, b in segs)


def inside(p, poly):
    x, z = p
    c = False
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        if (z0 > z) != (z1 > z):
            if x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
                c = not c
    return c


def fbm(x, z, scale, seed=0.0, octaves=3):
    v, amp, f, tot = 0.0, 1.0, scale, 0.0
    for o in range(octaves):
        v += amp * noise.noise(Vector((x * f + seed * 13.1 + o * 7.7, z * f + seed * 5.3, seed * 2.9 + 0.5)),
                               noise_basis="PERLIN_ORIGINAL")
        tot += amp
        amp *= 0.5
        f *= 2.0
    return v / tot


def ellipse(x, z, cx, cz, rx, rz, ang):
    a = math.radians(ang)
    u = (x - cx) * math.cos(a) + (z - cz) * math.sin(a)
    v = -(x - cx) * math.sin(a) + (z - cz) * math.cos(a)
    d = math.sqrt((u / rx) ** 2 + (v / rz) ** 2)
    return 1.0 - smoothstep(0.55, 1.0, d)


# ---------------------------------------------------------------- puddles and wetness
# (cx, cz, rx, rz, degrees): where the image has standing water: along the kerbs, the corner in front of the shop,
# the bays, the junction.
PUDDLES_ROAD = [
    (-4.6, -4.7, 1.5, 0.75, 40), (1.1, -12.75, 1.15, 0.42, 0), (-8.55, 5.3, 0.5, 1.5, 0), (-6.6, -12.75, 0.9, 0.45, 0),
    (11.6, -13.0, 1.3, 0.32, 0), (13.6, -5.35, 1.1, 0.35, 0), (-8.8, -9.0, 0.45, 1.3, 0), (4.6, -3.95, 1.8, 0.3, 0),
    (-4.2, 10.6, 0.33, 1.6, 0), (-2.4, -9.0, 1.4, 0.7, 10), (8.8, -9.6, 0.8, 0.5, -15), (-6.8, 2.0, 0.9, 0.6, 30),
]
PUDDLES_PAV = [
    (2.4, -1.75, 1.9, 0.7, 0), (-0.85, -1.05, 0.9, 0.55, 30), (-2.95, -2.75, 0.6, 0.45, 45), (7.2, -2.7, 0.8, 0.4, 0),
    (-2.6, 5.9, 0.4, 0.9, 0), (14.6, -2.2, 0.9, 0.5, 0), (-2.9, 15.4, 0.5, 0.7, 0),
]
BAYS = [((-7.4, -13.4), (15.14, -11.2)), ((-9.4, 2.9), (-7.4, 13.7)), ((9.2, -5.8), (15.0, -3.6))]


def in_rect(x, z, r):
    return r[0][0] <= x <= r[1][0] and r[0][1] <= z <= r[1][1]


def puddle_road(x, z, dk):
    p = max(ellipse(x, z, *e) for e in PUDDLES_ROAD)
    bay = any(in_rect(x, z, r) for r in BAYS)
    near = 1.0 - smoothstep(0.3, 1.6, dk)
    w = 1.0 if bay else 0.35 + 0.65 * near
    blob = smoothstep(0.24, 0.42, fbm(x, z, 0.33, 1.0)) * w
    chan = (1.0 - smoothstep(0.18, 0.6, dk)) * smoothstep(-0.15, 0.2, fbm(x, z, 0.45, 4.0))
    return max(p, blob, chan)


def puddle_pav(x, z):
    p = max(ellipse(x, z, *e) for e in PUDDLES_PAV)
    blob = smoothstep(0.3, 0.48, fbm(x, z, 0.5, 2.0)) * 0.7
    return max(p, blob)


# ---------------------------------------------------------------- height
def _cover_flatten(x, z, h, base):
    for _, cx, cz, yaw, (ha, hc) in covers():
        a = math.radians(yaw)
        u = (x - cx) * math.cos(a) - (z - cz) * math.sin(a)       # Unity yaw: local x = (cos, -sin) in (x, z)
        v = (x - cx) * math.sin(a) + (z - cz) * math.cos(a)
        d = max(abs(u) - ha - 0.1, abs(v) - hc - 0.1, 0.0)
        if d < 0.3:
            w = 1.0 - smoothstep(0.0, 0.3, d)
            h = h + (base(cx, cz) - h) * w
    return h


def road_base(x, z):
    p = (x, z)
    dkerb = min_dist(p, ALL_KERBS)
    dk = min(dkerb, min_dist(p, PIN_SEGS))
    h = ROAD_Y + CROWN * smoothstep(0.0, CROWN_W, dk)
    h += 0.006 * fbm(x, z, 0.45, 3.0) * smoothstep(0.0, 1.5, dk)
    if dkerb < 0.45:
        h -= 0.010 * math.sin(math.pi * dkerb / 0.45) ** 2
    h -= 0.008 * puddle_road(x, z, dkerb) * smoothstep(0.0, 0.25, dk)
    if x < -3.8 and z > 14.0:                    # roadworks edge G14 at -0.15
        h -= 0.03 * (1.0 - smoothstep(0.0, 1.2, 17.5 - z))
    return h


def road_h(x, z):
    return _cover_flatten(x, z, road_base(x, z), road_base)


def drop_g(x, z):
    """Dropped-kerb factor 0..1 for the kerb nearest (x, z): the whole corner radius and 0.5 m of the straights."""
    best, g = 1e9, 0.0
    for a, b in KERB_SEGS:
        d = seg_dist((x, z), a, b)
        if d < best - 1e-9:
            best = d
            if abs(a[0] - b[0]) < 1e-6 and abs(a[0] + 3.8) < 1e-6:          # east kerb, Canal Side
                g = 1.0 - smoothstep(-1.9, -1.3, z)
            elif abs(a[1] - b[1]) < 1e-6 and abs(a[1] + 3.6) < 1e-6:        # north kerb, Quay Road
                g = 1.0 - smoothstep(-2.1, -1.5, x)
            else:
                g = 1.0
    return g


_PAV_OUTER = []


def _pav_edges():
    if not _PAV_OUTER:
        for gid in ("G09", "G10"):
            poly = POLYS[gid]
            for i in range(len(poly)):
                a, b = poly[i], poly[(i + 1) % len(poly)]
                if abs(a[1] - 2.2) < 1e-6 and abs(b[1] - 2.2) < 1e-6:     # shared G09 / G10 edge: not pinned
                    continue
                _PAV_OUTER.append((a, b))
    return _PAV_OUTER


_KB = [(-3.65, 17.5), (-3.65, -2.4)] + ARC_BACK[1:-1] + [(-2.6, -3.45), (17.5, -3.45)]
KERB_BACK_SEGS = list(zip(_KB[:-1], _KB[1:]))


def pav_h(x, z):
    de = min_dist((x, z), _pav_edges())
    fade = smoothstep(0.0, 0.5, de)
    h = -0.008 * (0.5 + 0.5 * fbm(x, z, 0.9, 5.0)) * fade
    h -= 0.006 * puddle_pav(x, z) * fade
    db = min_dist((x, z), KERB_BACK_SEGS)
    if db < 1.2:
        h -= DROP * drop_g(x, z) * (1.0 - smoothstep(0.0, 1.2, db))
    return h


def kerb_top(x, z):
    return -DROP * drop_g(x, z)


def wet_road(x, z):
    dk = min_dist((x, z), ALL_KERBS)
    p = puddle_road(x, z, dk)
    return max(0.0, min(1.0, 0.42 + 0.08 * fbm(x, z, 1.3, 7.0) + 0.62 * p))


def wet_pav(x, z):
    p = puddle_pav(x, z)
    return max(0.0, min(1.0, 0.38 + 0.1 * fbm(x, z, 1.1, 8.0) + 0.66 * p))


TRACKS = (-8.9, -7.4, -6.1, -4.6)


def dirt_road(x, z):
    g = 0.0
    if x < -3.8 and z > -3.6:
        mud = smoothstep(12.0, 17.5, z) * (0.6 + 0.4 * fbm(x, z, 0.8, 9.0))
        tr = max(math.exp(-((x - t) / 0.22) ** 2) for t in TRACKS) * smoothstep(3.0, 17.0, z) * 0.6
        g = max(mud, tr)
    dk = min_dist((x, z), ALL_KERBS)
    g = max(g, 0.25 * (1.0 - smoothstep(0.0, 0.5, dk)))
    return max(0.0, min(1.0, g))

# ---------------------------------------------------------------- mesh builders (Blender frame: x, z_level, y)
PART_TOP, PART_SKIRT, PART_KERB, PART_HOLE = 1, 0, 2, 3


def _straight_coords():
    xs, zs = set(), set()
    arc = set(ARC) | set(ARC_BACK)
    for poly in POLYS.values():
        for p in poly:
            if p in arc and p not in ((-3.8, -2.4), (-2.6, -3.6)):
                continue
            xs.add(round(p[0], 4))
            zs.add(round(p[1], 4))
    xs.discard(0.011)
    return xs, zs


EXTRA_X, EXTRA_Z = _straight_coords()


def cuts(lo, hi, extra, grid=GRID):
    vals = sorted(v for v in extra if lo + 1e-4 < v < hi - 1e-4)
    out = list(vals)
    for k in range(math.ceil(lo / grid), math.floor(hi / grid) + 1):
        g = k * grid
        if lo + 1e-4 < g < hi - 1e-4 and all(abs(g - v) > 0.06 for v in vals):
            out.append(g)
    return sorted(out)


def signed_area(poly):
    return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                     for i in range(len(poly)))


def rect_corners(cx, cz, yaw, ha, hc):
    a = math.radians(yaw)
    ux, uz = math.cos(a), -math.sin(a)        # local x
    vx, vz = math.sin(a), math.cos(a)         # local z
    return [(cx + ux * su * ha + vx * sv * hc, cz + uz * su * ha + vz * sv * hc)
            for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def build_surface(poly, hfunc, bottom, extra_x=EXTRA_X, extra_z=EXTRA_Z, holes=(), hole_depth=0.06, grid=GRID):
    """A gridded top surface on `poly` (level x, z), displaced by hfunc, with walls down to bottom(x, z, h) on every
    open edge. Holes: corner lists (level x, z) cut out of the surface with walls hole_depth deep.
    Returns the bmesh; face int layer 'part' marks PART_TOP, PART_SKIRT, PART_HOLE."""
    bm = bmesh.new()
    pts = list(poly) if signed_area(poly) > 0 else list(reversed(poly))
    vs = [bm.verts.new((x, z, 0.0)) for x, z in pts]
    bm.faces.new(vs)
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    for c in cuts(min(xs), max(xs), extra_x, grid):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                               plane_co=(c, 0, 0), plane_no=(1, 0, 0))
    for c in cuts(min(zs), max(zs), extra_z, grid):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                               plane_co=(0, c, 0), plane_no=(0, 1, 0))
    for hole in holes:
        hx = [p[0] for p in hole]
        hz = [p[1] for p in hole]
        near = [f for f in bm.faces if any(min(hx) - 0.3 < v.co.x < max(hx) + 0.3 and min(hz) - 0.3 < v.co.y < max(hz) + 0.3
                                           for v in f.verts)]
        for i in range(4):
            a, b = hole[i], hole[(i + 1) % 4]
            nx, nz = -(b[1] - a[1]), b[0] - a[0]
            geom = list({v for f in near for v in f.verts}) + list({e for f in near for e in f.edges}) + near
            res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(a[0], a[1], 0), plane_no=(nx, nz, 0))
            near = [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace)] or near
            near = [f for f in bm.faces if any(min(hx) - 0.3 < v.co.x < max(hx) + 0.3 and min(hz) - 0.3 < v.co.y < max(hz) + 0.3
                                               for v in f.verts)]
        kill = [f for f in bm.faces if inside(tuple(f.calc_center_median().xy), hole)]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    part = bm.faces.layers.int.get("part") or bm.faces.layers.int.new("part")
    for f in bm.faces:
        f[part] = PART_TOP
    for v in bm.verts:
        v.co.z = hfunc(v.co.x, v.co.y)
    boundary = [e for e in bm.edges if len(e.link_faces) == 1]
    low = {}
    bm.verts.index_update()

    def in_hole(p):
        return any(min_dist(p, list(zip(h, h[1:] + h[:1]))) < 1e-3 for h in holes)

    for e in boundary:
        f = e.link_faces[0]
        for loop in f.loops:
            if loop.edge == e:
                a, b = loop.vert, loop.link_loop_next.vert
                break
        mid = ((a.co.x + b.co.x) / 2, (a.co.y + b.co.y) / 2)
        hole_edge = bool(holes) and in_hole(mid)
        for v in (a, b):
            key = (v.index, hole_edge)
            if key not in low:
                z = v.co.z - hole_depth if hole_edge else bottom(v.co.x, v.co.y, v.co.z)
                low[key] = bm.verts.new((v.co.x, v.co.y, z))
        la = low[(a.index, hole_edge)]
        lb = low[(b.index, hole_edge)]
        nf = bm.faces.new((a, la, lb, b))
        nf[part] = PART_HOLE if hole_edge else PART_SKIRT
    bm.verts.index_update()
    return bm


def _run_point(pts, s, arc):
    if arc:
        total = ARC_R * math.pi / 2
        a = math.radians(180 + 90 * s / total)
        return (ARC_C[0] + ARC_R * math.cos(a), ARC_C[1] + ARC_R * math.sin(a)), (-math.sin(a), math.cos(a))
    a, b = pts
    L = math.dist(a, b)
    t = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    return (a[0] + t[0] * s, a[1] + t[1] * s), t


def kerb_profile(top):
    return [(0.0, SKIRT), (0.0, top - 0.02), (0.02, top), (KERB_W, top), (KERB_W, SKIRT)]


def add_kerbs(bm, owner):
    """Granite kerb stones (915 mm, 320 mm on the radius) of the runs `owner` holds, 2.5 mm joints, each a closed solid:
    vertical face, 20 mm chamfer on the arris, 150 mm top."""
    part = bm.faces.layers.int.get("part") or bm.faces.layers.int.new("part")
    stones = 0
    for gid, pts, target in KERB_RUNS:
        if gid != owner:
            continue
        arc = len(pts) > 2
        total = ARC_R * math.pi / 2 if arc else math.dist(pts[0], pts[1])
        n = max(1, round(total / target))
        for i in range(n):
            s0, s1 = total * i / n + 0.00125, total * (i + 1) / n - 0.00125
            m = 3 if arc else max(2, math.ceil((s1 - s0) / 0.3) + 1)
            rings = []
            for k in range(m):
                s = s0 + (s1 - s0) * k / (m - 1)
                p, t = _run_point(pts, s, arc)
                nx, nz = -t[1], t[0]
                top = kerb_top(p[0] + nx * KERB_W, p[1] + nz * KERB_W)
                rings.append([bm.verts.new((p[0] + nx * o, p[1] + nz * o, h)) for o, h in kerb_profile(top)])
            faces = []
            for j in range(m - 1):
                for k in range(5):
                    faces.append(bm.faces.new((rings[j][k], rings[j][(k + 1) % 5], rings[j + 1][(k + 1) % 5],
                                               rings[j + 1][k])))
            faces.append(bm.faces.new(rings[0]))
            faces.append(bm.faces.new(list(reversed(rings[-1]))))
            bmesh.ops.recalc_face_normals(bm, faces=faces)
            res = bmesh.ops.triangulate(bm, faces=[f for f in faces if len(f.verts) > 4])
            for f in faces + res["faces"]:
                if f.is_valid:
                    f[part] = PART_KERB
            stones += 1
    return stones

# ---------------------------------------------------------------- markings and patches (thin geometry on the road)
def strip(a, b, w):
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dz)
    nx, nz = -dz / L * w / 2, dx / L * w / 2
    return [(a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz), (a[0] - nx, a[1] - nz)]


def dashes(a, b, mark, gap, w, phase=0.0):
    L = math.dist(a, b)
    t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    out, s = [], phase
    while s < L - 0.05:
        e = min(s + mark, L)
        out.append(strip((a[0] + t[0] * s, a[1] + t[1] * s), (a[0] + t[0] * e, a[1] + t[1] * e), w))
        s += mark + gap
    return out


def clip(subject, clipper):
    """Sutherland-Hodgman: convex polygon subject clipped by convex polygon clipper (both counter-clockwise)."""
    out = list(subject)
    n = len(clipper)
    for i in range(n):
        a, b = clipper[i], clipper[(i + 1) % n]
        inp, out = out, []
        if not inp:
            break

        def side(p):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                k = sp / (sp - sq)
                out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    return out


def ccw(poly):
    return list(poly) if signed_area(poly) > 0 else list(reversed(poly))


def markings():
    """(slot, polygon) of every road marking: 100 mm lines unless noted."""
    W, Y = "Paint_Road_White", "Paint_Road_Yellow"
    m = []
    # centre lines, broken: 1.5 m marks, 3 m gaps
    m += [(W, p) for p in dashes((-2.6, -7.4), (15.6, -7.4), 1.5, 3.0, 0.1, 0.4)]
    m += [(W, p) for p in dashes((-5.6, -1.2), (-5.6, 17.2), 1.5, 3.0, 0.1, 0.6)]
    # give way at the mouth of Canal Side (southbound half): double broken line, 600 mark, 300 gap, 150 wide
    for z in (-2.15, -2.45):
        m += [(W, p) for p in dashes((-5.55, z), (-3.85, z), 0.6, 0.3, 0.15)]
    # Quay Road bays: edge line, bay ends, hatched short bay
    m.append((W, strip((-6.0, -11.2), (8.3, -11.2), 0.1)))
    for x in (-6.0, -0.3, 2.3, 8.3):
        m.append((W, strip((x, -11.15), (x, -13.3), 0.1)))
    bay = ccw([(-0.25, -11.25), (2.25, -11.25), (2.25, -13.3), (-0.25, -13.3)])
    for k in range(-6, 8):
        x0 = -0.3 + k * 0.55
        st = ccw(strip((x0, -13.4), (x0 + 2.4, -11.0), 0.1))
        c = clip(st, bay)
        if len(c) >= 3 and abs(signed_area(c)) > 0.004:
            m.append((W, c))
    # Canal Side bays
    m.append((W, strip((-7.4, 2.9), (-7.4, 13.7), 0.1)))
    for z in (2.9, 8.3, 13.7):
        m.append((W, strip((-7.45, z), (-9.3, z), 0.1)))
    # loading bay: broken white outline, single yellow line along the kerb
    m += [(W, p) for p in dashes((9.2, -5.75), (15.0, -5.75), 0.6, 0.6, 0.1)]
    for x in (9.25, 14.95):
        m.append((W, strip((x, -5.8), (x, -3.75), 0.1)))
    m.append((Y, strip((9.2, -3.8), (15.0, -3.8), 0.1)))
    return [(s, ccw(p)) for s, p in m]


# (cx, cz, length along x before turning, width, Unity yaw)
PATCHES = [
    (6.2, -9.1, 9.0, 0.7, 0), (4.0, -8.3, 1.5, 1.5, 3), (-6.2, -5.7, 2.3, 1.6, 12), (-5.0, 5.8, 3.0, 1.2, 90),
    (-5.6, 12.1, 3.6, 0.6, 0), (13.0, -7.6, 1.8, 1.2, -8), (5.0, -12.75, 1.0, 0.8, 0), (-1.2, -5.0, 1.3, 0.9, 20),
]


def patches():
    """(slot, polygon): asphalt reinstatements, bitumen seals round them and along the bay joint."""
    out = []
    for cx, cz, L, w, yaw in PATCHES:
        c = rect_corners(cx, cz, yaw, L / 2, w / 2)
        out.append(("Asphalt_Patch", ccw(c)))
        for i in range(4):
            out.append(("Bitumen_Seal", ccw(strip(c[i], c[(i + 1) % 4], 0.035))))
    out.append(("Bitumen_Seal", ccw(strip((-7.3, -11.33), (15.0, -11.33), 0.03))))
    out.append(("Bitumen_Seal", ccw(strip((-7.32, -3.7), (-7.32, 17.4), 0.03))))
    return out


LAYER = {"Asphalt_Patch": 0.0025, "Bitumen_Seal": 0.0035, "Paint_Road_White": 0.0045, "Paint_Road_Yellow": 0.0045}


def paint_wear(x, z):
    w = 0.2 + 0.45 * smoothstep(-0.2, 0.45, fbm(x, z, 1.6, 11.0))
    w += 0.3 * max(math.exp(-((z - t) / 0.35) ** 2) for t in (-5.0, -6.6, -8.2, -9.8))
    return max(0.0, min(1.0, w))