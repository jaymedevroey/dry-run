"""Batch 21 geometry: quay wall, coping, walkways, water, canal bed, railing, ladder, mooring ring.

Blender authoring frame: X east, Y north, Z up (level x, z, y). Every architecture model is built in world
coordinates and moved onto its pivot (plan centre of its bounds, on its datum height); instanced models are built
about their own origin. Numbers from docs/level/L1_block.json (streets.quay, ground G11, G12, G15, G16, props P50 to
P72 and P85 to P87, far_bank) and LEVEL_L1.md section 3.
"""

import json
import math
import os
import random

import bmesh
from mathutils import Matrix, Vector

from drylib import geo
from drylib import shapes as S

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
BLOCK = json.load(open(os.path.join(REPO, "docs", "level", "L1_block.json"), encoding="utf-8"))

Q = BLOCK["streets"]["quay"]
WATER_Y = Q["water_y"]                 # -2.2
RAIL_H = Q["railing_height"]           # 1.1
FACE_W = -11.2                         # west arm wall face (x), = coping_outer
FACE_S = -15.6                         # south arm wall face (level z, Blender Y)
END_E = 15.14                          # quay end at the viaduct pier
END_N_COPING = 50.0                    # coping_outer north end
END_N_WALL = 58.0                      # water polygon north end (bridge B22 beyond 50)
BED = -3.7                             # canal bed, 1.5 m of water
COPING_T = 0.30
COPING_W = 0.45                        # G11 material: granite coping 0.45 m wide
NOSING = 0.04                          # the coping overhangs the wall face
KERB_W = 0.15
FAR_W = BLOCK["far_bank"]["far_quay"]["west_arm_x"]      # -24
FAR_S = BLOCK["far_bank"]["far_quay"]["south_arm_z"]     # -27
TOWPATH = BLOCK["far_bank"]["towpath_y"]                 # -1.5
RAIL_TOP = 1.00                        # top rail centre (finial above it to 1.1)
RAIL_MID = 0.50
RAIL_R = 0.020

OUTLETS = [("W", -3.0), ("W", 23.5), ("S", 0.2)]        # wall drainage outlets: arm, position along it
LADDERS = [("W", 4.575), ("S", 4.76)]                    # mid-bay
RINGS = [("W", -9.525), ("W", 6.925), ("W", 13.975), ("S", -2.515), ("S", 7.185)]


def ground(gid):
    return next(g for g in BLOCK["ground"] if g["id"] == gid)


def posts():
    ids = [f"P{i:02d}" for i in list(range(50, 73)) + [85, 86, 87]]
    return [p for p in BLOCK["props"] if p["id"] in ids]


def smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def hash1(i, seed=0):
    return random.Random(i * 7919 + seed * 104729).random()


class Arch(geo.Model):
    """A model built in world coordinates, moved onto `pivot` (Blender frame)."""

    def __init__(self, name, pivot, role, ids):
        super().__init__(name, kind="hero", role=role)
        self.pivot = Vector(pivot)
        self.ids = ids
        self.push(Matrix.Translation(-self.pivot))
        self.colfn = None


def paint(model, fn):
    """Vertex colour layer `Col` from fn(world co) -> (r, g, b)."""
    bm = model.bm
    lay = bm.loops.layers.color.get("Col") or bm.loops.layers.color.new("Col")
    off = getattr(model, "pivot", Vector((0, 0, 0)))
    for f in bm.faces:
        for lp in f.loops:
            r, g, b = fn(lp.vert.co + off) if fn else (0.0, 0.0, 0.0)
            lp[lay] = (r, g, b, 1.0)


# ---------------------------------------------------------------- quay wall

def wall_solid(m, a, b, out, z0, z1, thick, step, rows, slot):
    """A wall whose outer face runs from a to b (2D) facing `out`, gridded for vertex colour; closed solid."""
    a, b, out = Vector(a), Vector(b), Vector(out).normalized()
    L = (b - a).length
    n = max(1, int(round(L / step)))
    hs = [z0] + [h for h in rows if z0 < h < z1] + [z1]
    F = []
    for i in range(n + 1):
        p = a + (b - a) * (i / n)
        F.append([m._vert((p.x, p.y, h), True) for h in hs])
    back = [a - out * thick, b - out * thick]
    B = [[m._vert((q.x, q.y, z0), True), m._vert((q.x, q.y, z1), True)] for q in back]
    s = m.slot(slot)
    faces = []
    nv = len(hs) - 1
    for i in range(n):
        for j in range(nv):
            faces.append(m.bm.faces.new((F[i][j], F[i + 1][j], F[i + 1][j + 1], F[i][j + 1])))
    faces.append(m.bm.faces.new([F[i][nv] for i in range(n + 1)] + [B[1][1], B[0][1]]))
    faces.append(m.bm.faces.new([F[i][0] for i in range(n + 1)] + [B[1][0], B[0][0]]))
    faces.append(m.bm.faces.new([F[0][j] for j in range(nv + 1)] + [B[0][1], B[0][0]]))
    faces.append(m.bm.faces.new([F[n][j] for j in range(nv + 1)] + [B[1][1], B[1][0]]))
    faces.append(m.bm.faces.new((B[0][0], B[1][0], B[1][1], B[0][1])))
    for f in faces:
        f.material_index = s
    bmesh.ops.recalc_face_normals(m.bm, faces=faces)
    m.parts += 1


WALL_ROWS = [-2.55, -2.3, -2.15, -2.0, -1.85, -1.65, -1.4, -1.1, -0.8, -0.55, -0.42]


def wall_colour(arm):
    outlets = [p for a, p in OUTLETS if a == arm]

    def fn(co):
        s = co.y if arm == "W" else co.x
        z = co.z
        wet = 1.0 - smooth(-2.25, -1.55, z)
        algae = smooth(-2.45, -2.15, z) * (1.0 - smooth(-1.9, -1.15, z))
        col = int(math.floor(s / 0.9))
        k = hash1(col, 3 if arm == "W" else 5)
        drip = 0.0
        if k > 0.45:                                    # green run-off under some coping joints
            dx = abs(s - (col * 0.9 + 0.9 * hash1(col, 9)))
            drip = (1.0 - smooth(0.04, 0.22, dx)) * (0.45 + 0.5 * k) * (1.0 - smooth(-2.0, -0.4, z) * 0.35)
        soot = 0.0
        for p in outlets:
            if z < -1.0:
                soot = max(soot, (1.0 - smooth(0.05, 0.25, abs(s - p))) * 0.55)
        tone = 0.12 * hash1(int(math.floor(z / 0.34)) * 131 + col, 7)
        return (min(1.0, wet * 0.85 + tone), min(1.0, max(algae * 0.9, drip)), soot)
    return fn


def outlet(m, p, out):
    """A cast-iron drain outlet in a dressed stone surround, 1.0 m below the coping."""
    p, out = Vector(p), Vector(out)
    side = Vector((-out.y, out.x, 0))
    c = p + Vector((0, 0, -1.0))
    a = c - side * 0.18 + Vector((0, 0, -0.18)) - out * 0.02
    b = c + side * 0.18 + Vector((0, 0, 0.18)) + out * 0.03
    m.box((min(a.x, b.x), min(a.y, b.y), a.z), (max(a.x, b.x), max(a.y, b.y), b.z), "Stone_Dressed", bevel=0.008)
    m.cyl(c + out * 0.02, c + out * 0.13, 0.075, "Cast_Iron_Black", segs=20)
    m.cyl(c + out * 0.13, c + out * 0.145, 0.085, "Cast_Iron_Black", segs=20)      # flange lip
    m.cyl(c + out * 0.144, c + out * 0.147, 0.062, "Cast_Iron_Black", segs=20)         # the bore, dark


def quay_wall(arm):
    if arm == "W":
        a, b, out = (FACE_W, FACE_S), (FACE_W, END_N_WALL), (-1, 0)
        pivot = (FACE_W + 0.3, (FACE_S + END_N_WALL) / 2, 0.0)
        name, ids = "SM_L1_Quay_Wall_West", ["X02"]
    else:
        a, b, out = (FACE_W, FACE_S), (END_E, FACE_S), (0, -1)
        pivot = ((FACE_W + END_E) / 2, FACE_S + 0.3, 0.0)
        name, ids = "SM_L1_Quay_Wall_South", ["X03"]
    m = Arch(name, pivot, f"quay wall, {'west' if arm == 'W' else 'south'} arm, canal bed to the coping bed", ids)
    wall_solid(m, a, b, out, BED - 0.3, -COPING_T, 0.6, 0.45, WALL_ROWS, "Stone_Quay")
    for arm_, s in OUTLETS:
        if arm_ == arm:
            outlet(m, (FACE_W, s, 0.0) if arm == "W" else (s, FACE_S, 0.0), (out[0], out[1], 0))
    m.colfn = wall_colour(arm)
    return m


# ---------------------------------------------------------------- coping

def coping(arm):
    rng = random.Random(21 if arm == "W" else 22)
    if arm == "W":
        pivot = (FACE_W + COPING_W / 2, (FACE_S + END_N_COPING) / 2, 0.0)
        m = Arch("SM_L1_Quay_Coping_West", pivot, "coping course, west arm, with the corner stone", ["X02", "G11"])
        m.box((FACE_W - NOSING, FACE_S - NOSING, -COPING_T), (FACE_W + COPING_W, FACE_S + COPING_W, 0.0),
              "Stone_Dressed", bevel=0.014, seg=2)
        s0, s1 = FACE_S + COPING_W + 0.006, END_N_COPING
    else:
        pivot = ((FACE_W + END_E) / 2, FACE_S + COPING_W / 2, 0.0)
        m = Arch("SM_L1_Quay_Coping_South", pivot, "coping course, south arm", ["X03", "G12"])
        s0, s1 = FACE_W + COPING_W + 0.006, END_E
    tones = []
    s = s0
    while s < s1 - 0.05:
        L = rng.uniform(0.78, 1.12)
        e = min(s + L, s1)
        if s1 - e < 0.4:
            e = s1
        dz = rng.uniform(-0.004, 0.002)
        if arm == "W":
            m.box((FACE_W - NOSING, s, -COPING_T), (FACE_W + COPING_W, e - 0.006, dz), "Stone_Dressed", bevel=0.014, seg=2)
        else:
            m.box((s, FACE_S - NOSING, -COPING_T), (e - 0.006, FACE_S + COPING_W, dz), "Stone_Dressed", bevel=0.014, seg=2)
        tones.append((s, e, rng.random(), rng.random()))
        s = e

    def fn(co):
        v = co.y if arm == "W" else co.x
        for a, b, t, g in tones:
            if a - 0.01 <= v <= b + 0.01:
                end = min(abs(v - a), abs(v - b))
                return (0.15 + 0.3 * t, 0.12 * g + (0.35 if end < 0.03 else 0.0), 0.0)
        return (0.3, 0.1, 0.0)
    m.colfn = fn
    return m

# ---------------------------------------------------------------- walkways

def slab_grid(m, x0, y0, x1, y1, z0, z1, slot, step=1.0):
    """A closed slab with its top face gridded (step) for vertex colour."""
    nx = max(1, int(round((x1 - x0) / step)))
    ny = max(1, int(round((y1 - y0) / step)))
    T = [[m._vert((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z1), True) for j in range(ny + 1)]
         for i in range(nx + 1)]
    Bc = [m._vert(p, True) for p in ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))]
    s = m.slot(slot)
    faces = []
    for i in range(nx):
        for j in range(ny):
            faces.append(m.bm.faces.new((T[i][j], T[i + 1][j], T[i + 1][j + 1], T[i][j + 1])))
    faces.append(m.bm.faces.new([T[i][0] for i in range(nx + 1)] + [Bc[1], Bc[0]]))
    faces.append(m.bm.faces.new([T[i][ny] for i in range(nx + 1)] + [Bc[2], Bc[3]]))
    faces.append(m.bm.faces.new([T[0][j] for j in range(ny + 1)] + [Bc[3], Bc[0]]))
    faces.append(m.bm.faces.new([T[nx][j] for j in range(ny + 1)] + [Bc[2], Bc[1]]))
    faces.append(m.bm.faces.new((Bc[0], Bc[3], Bc[2], Bc[1])))
    for f in faces:
        f.material_index = s
    bmesh.ops.recalc_face_normals(m.bm, faces=faces)
    m.parts += 1


def walk_colour(co):
    k = hash1(int(math.floor(co.x / 0.62)) * 977 + int(math.floor(co.y / 0.46)), 11)
    d = abs(co.x - (FACE_W + COPING_W)) if co.x < -9.0 else abs(co.y - (FACE_S + COPING_W))
    edge = 1.0 - smooth(0.0, 0.5, d)
    return (0.25 * k, 0.3 * edge, 0.0)


def walkway(arm):
    if arm == "W":
        g = ground("G11")
        pivot = (-10.3, 0.95, 0.0)
        m = Arch("SM_L1_Quay_Walkway_West", pivot,
                 "G11 quay walkway, west arm: flags and kerb (the coping is its own model)", ["G11"])
        x0, x1 = FACE_W + COPING_W, -9.4
        slab_grid(m, x0, FACE_S + COPING_W, x1, -13.4, -COPING_T, 0.0, "Stone_Flag")
        slab_grid(m, x0, -13.4, x1 - KERB_W, 17.5, -COPING_T, 0.0, "Stone_Flag")
        m.box((x1 - KERB_W, -13.4, -COPING_T), (x1, 17.5, 0.0), "Granite_Kerb", bevel=0.012)
    else:
        g = ground("G12")
        pivot = (2.87, -14.5, 0.0)
        m = Arch("SM_L1_Quay_Walkway_South", pivot,
                 "G12 quay walkway, south arm: flags and kerb (the coping is its own model)", ["G12"])
        slab_grid(m, -9.4, FACE_S + COPING_W, END_E, -13.4 - KERB_W, -COPING_T, 0.0, "Stone_Flag")
        m.box((-9.4, -13.4 - KERB_W, -COPING_T), (END_E, -13.4, 0.0), "Granite_Kerb", bevel=0.012)
    m.polygon = g["polygon"]
    m.colfn = walk_colour
    return m


# ---------------------------------------------------------------- water, bed, far wall base

def water(arm):
    g = ground("G15" if arm == "W" else "G16")
    xs = [p[0] for p in g["polygon"]]
    zs = [p[1] for p in g["polygon"]]
    x0, x1, y0, y1 = min(xs), max(xs), min(zs), max(zs)
    pivot = ((x0 + x1) / 2, (y0 + y1) / 2, WATER_Y)
    m = Arch("SM_L1_Quay_Water_" + ("West" if arm == "W" else "South"), pivot,
             f"{g['id']} canal water surface at y {WATER_Y} on the JSON polygon; slot Water_Canal", [g["id"]])
    slab_grid(m, x0, y0, x1, y1, WATER_Y - 0.1, WATER_Y, "Water_Canal", step=4.0)
    m.polygon = g["polygon"]
    return m


def canal_bed():
    pivot = ((FAR_W + END_E) / 2, (FAR_S + END_N_WALL) / 2, BED)
    m = Arch("SM_L1_Quay_CanalBed", pivot,
             "canal bed under both arms and the far quay wall base, bed to towpath level", ["G15", "G16"])
    m.box((FAR_W, FAR_S, BED - 0.3), (FACE_W, END_N_WALL + 2.0, BED), "Stone_Quay")
    m.box((FACE_W, FAR_S, BED - 0.3), (END_E + 3.0, FACE_S, BED), "Stone_Quay")
    wall_solid(m, (FAR_W, END_N_WALL + 2.0), (FAR_W, FAR_S), (1, 0), BED - 0.3, TOWPATH, 0.6, 0.9,
               [-2.4, -2.0, -1.8], "Stone_Quay")
    wall_solid(m, (FAR_W, FAR_S), (END_E + 3.0, FAR_S), (0, 1), BED - 0.3, TOWPATH, 0.6, 0.9,
               [-2.4, -2.0, -1.8], "Stone_Quay")

    def fn(co):
        return (1.0 - smooth(-2.2, -1.6, co.z) * 0.6,
                smooth(-2.5, -2.1, co.z) * (1 - smooth(-1.9, -1.5, co.z)) * 0.8, 0.0)
    m.colfn = fn
    return m


# ---------------------------------------------------------------- railing

POST_PROFILE = [
    (0.0, 0.016), (0.046, 0.016), (0.046, 0.040), (0.042, 0.046), (0.042, 0.060), (0.036, 0.066), (0.038, 0.078),
    (0.033, 0.088), (0.030, 0.105), (0.029, 0.140),
    (0.0275, 0.452), (0.031, 0.463), (0.039, 0.476), (0.041, 0.500), (0.039, 0.524), (0.031, 0.537),
    (0.0265, 0.548),
    (0.0250, 0.952), (0.029, 0.963), (0.037, 0.976), (0.039, 1.000), (0.037, 1.024), (0.029, 1.034),
    (0.019, 1.040), (0.016, 1.045), (0.022, 1.049), (0.030, 1.056), (0.034, 1.068), (0.033, 1.079),
    (0.028, 1.089), (0.020, 1.096), (0.010, 1.099), (0.0, 1.100),
]

def rail_post(corner=False):
    name = "SM_L1_Quay_RailPost_Corner" if corner else "SM_L1_Quay_RailPost"
    m = geo.Model(name, kind="prop", footprint=((-0.05, -0.05, 0.0), (0.05, 0.05, RAIL_H)),
                  builder="L1_block.json props size [0.1, 1.1, 0.1]",
                  role="cast-iron railing post: bolted base plate, moulded plinth with ribs, rail bosses, ball finial"
                  + (", the corner at the bend" if corner else ""))
    m.box((-0.05, -0.05, 0.0), (0.05, 0.05, 0.016), "Cast_Iron_Black", bevel=0.003, skip=("-z",))
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * 0.036, sy * 0.036)
            m.cyl((c[0], c[1], 0.016), (c[0], c[1], 0.023), 0.0065, "Cast_Iron_Black", segs=6, phase=math.pi / 6)
            m.cyl((c[0], c[1], 0.023), (c[0], c[1], 0.0275), 0.0038, "Cast_Iron_Black", segs=6)
    prof = list(POST_PROFILE)
    if corner:
        prof = [((min(0.048, r * 1.1) if (z < 0.2 or z > 1.045) else r), z) for r, z in prof]
    S.lathe(m, prof, "Cast_Iron_Black", segs=16)
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2
        d = Vector((math.cos(t), math.sin(t), 0))
        m.bar(d * 0.030 + Vector((0, 0, 0.085)), d * 0.027 + Vector((0, 0, 0.24)), 0.009, 0.008, "Cast_Iron_Black")
    return m


def rail_run(length, tag):
    m = geo.Model(f"SM_L1_Quay_RailRun_{tag}", kind="prop",
                  footprint=((0.0, -RAIL_R, RAIL_MID - RAIL_R), (length, RAIL_R, RAIL_TOP + RAIL_R)),
                  builder=f"one bay between post centres, {length:.3f} m (streets.quay.railing)",
                  role="two round rails of one bay with their joint ferrules; the ends sit in the post bosses")
    for h in (RAIL_MID, RAIL_TOP):
        m.cyl((0.02, 0, h), (length - 0.02, 0, h), RAIL_R, "Cast_Iron_Black", segs=12)
        for x0, x1 in ((0.038, 0.054), (length - 0.054, length - 0.038)):
            m.cyl((x0, 0, h), (x1, 0, h), RAIL_R + 0.004, "Cast_Iron_Black", segs=12)
    return m


def torus(m, centre, axis_u, axis_v, R, r, slot, nu=24, nv=8):
    c, u, v = Vector(centre), Vector(axis_u).normalized(), Vector(axis_v).normalized()
    w = u.cross(v)
    rings = []
    for i in range(nu):
        t = 2 * math.pi * i / nu
        d = u * math.cos(t) + v * math.sin(t)
        rings.append([m._vert(c + d * (R + r * math.cos(p)) + w * (r * math.sin(p)), True)
                      for p in (2 * math.pi * j / nv for j in range(nv))])
    s = m.slot(slot)
    faces = []
    for i in range(nu):
        a, b = rings[i], rings[(i + 1) % nu]
        for j in range(nv):
            k = (j + 1) % nv
            f = m.bm.faces.new((a[j], b[j], b[k], a[k]))
            f.material_index = s
            faces.append(f)
    bmesh.ops.recalc_face_normals(m.bm, faces=faces)
    m.parts += 1


def mooring_ring():
    """Local frame: wall face in the plane y = 0, water towards -y, coping top at z = 0."""
    m = geo.Model("SM_L1_Quay_MooringRing", kind="prop",
                  role="iron mooring ring on an eye bolt and plate, on the wall face under the coping")
    m.box((-0.045, -0.014, -0.52), (0.045, 0.0, -0.43), "Cast_Iron_Black", bevel=0.003, skip=("+y",))
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.cyl((sx * 0.03, -0.014, -0.475 + sz * 0.03), (sx * 0.03, -0.02, -0.475 + sz * 0.03), 0.006,
                  "Cast_Iron_Black", segs=6)
    m.cyl((0, -0.014, -0.475), (0, -0.036, -0.475), 0.010, "Cast_Iron_Black", segs=10)
    torus(m, (0, -0.048, -0.475), (0, 1, 0), (0, 0, 1), 0.017, 0.007, "Cast_Iron_Black", nu=14, nv=6)
    torus(m, (0, -0.062, -0.552), (1, 0, 0), (0, 0, 1), 0.075, 0.011, "Cast_Iron_Black", nu=28, nv=8)
    return m


def ladder():
    """Local frame: wall face in the plane y = 0, water towards -y, coping top at z = 0; centred on x = 0."""
    m = geo.Model("SM_L1_Quay_Ladder", kind="prop", role="black steel quay ladder from the coping into the water")
    off, top, bot = -0.16, 0.0, WATER_Y - 0.8
    for sx in (-0.21, 0.21):
        m.box((sx - 0.006, off - 0.03, bot), (sx + 0.006, off + 0.03, top - 0.02), "Cast_Iron_Black", bevel=0.002)
        m.box((sx - 0.006, off - 0.03, top - 0.02), (sx + 0.006, 0.13, top + 0.012), "Cast_Iron_Black", bevel=0.002)
        m.box((sx - 0.006, 0.10, top - 0.03), (sx + 0.006, 0.13, top - 0.02), "Cast_Iron_Black", bevel=0.002)
        m.box((sx - 0.03, 0.085, top), (sx + 0.03, 0.145, top + 0.006), "Cast_Iron_Black", bevel=0.002, skip=("-z",))
        for z in (-0.75, -1.65, -2.55):
            m.box((sx - 0.006, off + 0.03, z - 0.025), (sx + 0.006, -0.012, z + 0.025), "Cast_Iron_Black", bevel=0.002)
            m.box((sx - 0.04, -0.012, z - 0.045), (sx + 0.04, 0.0, z + 0.045), "Cast_Iron_Black", bevel=0.002,
                  skip=("+y",))
            for bz in (-0.025, 0.025):
                for bx in (-0.026, 0.026):
                    m.cyl((sx + bx, -0.012, z + bz), (sx + bx, -0.018, z + bz), 0.006, "Cast_Iron_Black", segs=6)
    z = -0.32
    while z > bot + 0.1:
        m.cyl((-0.205, off, z), (0.205, off, z), 0.0125, "Cast_Iron_Black", segs=10)
        z -= 0.28
    return m


def bays():
    """Rail runs in railing order: (arm, from id, to id, from pos, length)."""
    ps = {p["id"]: p["pos"] for p in posts()}
    west = ["P50"] + [f"P{i}" for i in range(51, 65)]
    south = ["P50"] + [f"P{i}" for i in range(65, 73)] + ["P85", "P86", "P87"]
    runs = []
    for arm, chain in (("W", west), ("S", south)):
        for a, b in zip(chain, chain[1:]):
            pa, pb = ps[a], ps[b]
            runs.append((arm, a, b, pa, math.hypot(pb[0] - pa[0], pb[2] - pa[2])))
    return runs