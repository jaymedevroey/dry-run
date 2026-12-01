"""Batch22 works props, 5 to 25 m from the player (medium detail, true silhouettes): pallets of pavers, timber road
plate, spoil heap with broken asphalt and kerbs laid aside, the shored trench.

Model frame (Blender): x = the prop's local level x, y = its local level z, z up; pivot at the plan centre on its base
(the trench: top centre at ground level). Placed with the JSON yaw.
"""

import math
import random

import bmesh
from mathutils import Matrix, Vector, noise

import rw_common as C
from drylib import geo
from drylib import shapes as S


def pallet(variant, p):
    """Timber pallet 1.2 x 1.0 x 0.144 m with block pavers in courses, shrink-wrapped over the top, two straps."""
    H = p["size"][1]
    m = geo.Model(f"SM_L1_{C.ZONE}_PalletPavers_{variant}", "prop",
                  footprint=((-0.6, -0.5, 0.0), (0.6, 0.5, H)), builder=f"{p['id']} size {p['size']}",
                  role=f"{p['id']} {p['name']}")
    T = C.TIMBER
    for y in (-0.45, 0.0, 0.45):                                   # bottom boards
        m.box((-0.6, y - 0.05, 0.0), (0.6, y + 0.05, 0.022), T, skip=("-z",))
    for x in (-0.55, 0.0, 0.55):                                   # blocks
        for y in (-0.45, 0.0, 0.45):
            m.box((x - 0.05, y - 0.05, 0.022), (x + 0.05, y + 0.05, 0.1), T)
    for y in (-0.45, 0.0, 0.45):                                   # stringer boards
        m.box((-0.6, y - 0.05, 0.1), (0.6, y + 0.05, 0.122), T)
    for i in range(7):                                             # top deck
        y = -0.45 + 0.15 * i
        m.box((-0.6, y - 0.05, 0.122), (0.6, y + 0.05, 0.144), T)
    top = H - 0.006
    n = 10 if H < 1.05 else 11
    lh = (top - 0.144) / n
    rnd = random.Random(7 + n)
    for i in range(n):
        z0 = 0.144 + i * lh
        ix, iy = rnd.uniform(0.0, 0.008), rnd.uniform(0.0, 0.008)
        m.box((-0.59 + ix, -0.49 + iy, z0 + 0.002), (0.59 - ix, 0.49 - iy, z0 + lh), C.CONC, bevel=0.006)
    zw = 0.144 + 2.5 * lh
    m.box((-0.597, -0.497, zw), (0.597, 0.497, top + 0.004), C.FILM)
    # film tail hanging loose on one corner
    m.bar((0.597, -0.30, zw), (0.597, -0.42, zw - 0.18), 0.12, 0.002, C.FILM, up=(1, 0, 0))
    for x in (-0.3, 0.3):
        m.box((x - 0.008, -0.5, top + 0.004), (x + 0.008, 0.5, top + 0.007), C.PDARK)
        for sy in (-1, 1):
            y0 = sy * 0.5
            m.box((x - 0.008, min(y0, y0 + sy * 0.003), 0.10), (x + 0.008, max(y0, y0 + sy * 0.003), top + 0.007), C.PDARK)
    return m


def road_plate(p):
    """Timber road plate 0.8 x 1.4 x 0.08 m: three thick boards on two cleats, muddy."""
    m = geo.Model(f"SM_L1_{C.ZONE}_RoadPlate", "prop", footprint=((-0.4, -0.7, 0.0), (0.4, 0.7, 0.08)),
                  builder=f"{p['id']} size {p['size']}", role=f"{p['id']} {p['name']}")
    for y in (-0.5, 0.5):
        m.box((-0.38, y - 0.05, 0.0), (0.38, y + 0.05, 0.03), C.TIMBER, skip=("-z",))
    for i, x in enumerate((-0.267, 0.0, 0.267)):
        m.box((x - 0.13, -0.7, 0.03), (x + 0.13, 0.7, 0.08 - 0.004 * (i % 2)), C.TIMBER, bevel=0.004,
              faces={"-y": C.MUD} if i == 1 else None)
    m.box((-0.25, -0.55, 0.075), (0.05, -0.1, 0.081), C.MUD)        # mud smear from the bucket
    return m


BURY = 0.03


def spoil(p):
    """Spoil heap 2.2 x 9.0 m, up to 0.6 m: lumpy mound of dug clay, slabs of broken asphalt, four kerbs laid aside."""
    hx, hy, hmax = 1.1, 4.5, p["size"][1]
    m = geo.Model(f"SM_L1_{C.ZONE}_Spoil", "prop", footprint=((-hx, -hy, 0.0), (hx, hy, hmax)),
                  builder=f"{p['id']} size {p['size']}", role=f"{p['id']} {p['name']}")
    nx, ny = 14, 44
    xs = [-0.55 + 1.35 * i / nx for i in range(nx + 1)]          # the mound sits on the trench side of the strip
    ys = [-hy + 2 * hy * j / ny for j in range(ny + 1)]

    def h(x, y):
        u = (x - 0.12) / 0.67
        v = y / (hy - 0.05)
        r = min(1.0, math.sqrt(u * u + (abs(v) ** 6)))
        bell = 0.5 + 0.5 * math.cos(math.pi * r)
        lump = 0.72 + 0.28 * noise.noise(Vector((x * 1.6, y * 0.9, 4.2)))
        lump += 0.12 * noise.noise(Vector((x * 5, y * 5, 2.2)))
        return max(0.0, hmax * bell * min(1.0, lump))

    # Walk 2: the mound's skirt lay on the ground's own plane (the border at 0, the flanks where the bell runs out at
    # 0) and the mud flashed through it. Every point under 6 cm now runs down into the ground, the border 3 cm under it,
    # as a heap of dug clay settles into the mud it was tipped on.
    def lift(z):
        return z - BURY * (1.0 - min(1.0, z / 0.06))

    grid = [[m._vert((x, y, lift(h(x, y)) if 0 < i < nx and 0 < j < ny else -BURY), True) for i, x in enumerate(xs)]
            for j, y in enumerate(ys)]
    sl = m.slot(C.EARTH)
    for j in range(ny):
        for i in range(nx):
            m.bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])).material_index = sl
    m.parts += 1
    rnd = random.Random(46)
    for k in range(9):                                              # broken asphalt slabs on and against the heap
        cx, cy = rnd.uniform(-0.5, 0.6), rnd.uniform(-3.9, 3.9)
        n = rnd.randint(5, 7)
        r0 = rnd.uniform(0.22, 0.4)
        outline = [(r0 * rnd.uniform(0.6, 1.0) * math.cos(2 * math.pi * i / n),
                    r0 * rnd.uniform(0.6, 1.0) * math.sin(2 * math.pi * i / n)) for i in range(n)]
        z = h(cx, cy) * 0.85
        tilt = Matrix.Rotation(math.radians(rnd.uniform(6, 22)), 4, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)).normalized())
        at = Matrix.Translation((cx, cy, z)) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, "Z") @ tilt
        S.plate(m, outline, -0.05, 0.05, C.ASPHALT, side=C.EARTH, at=at)
    for k in range(4):                                              # kerbs laid aside, west of the heap
        y = -3.2 + 1.0 * k + rnd.uniform(-0.05, 0.05)
        at = Matrix.Translation((-0.85, y, 0.0)) @ Matrix.Rotation(math.radians(rnd.uniform(-4, 4)), 4, "Z")
        m.push(at)
        m.box((-0.0625, -0.4575, 0.0), (0.0625, 0.4575, 0.255), C.KERB, bevel=0.006, skip=("-z",))
        m.pop()
    m.push(Matrix.Translation((-0.86, -2.7, 0.255)) @ Matrix.Rotation(math.radians(3), 4, "Z"))
    m.box((-0.0625, -0.4575, 0.0), (0.0625, 0.4575, 0.255), C.KERB, bevel=0.006)
    m.pop()
    return m

DEPTH = 1.8          # trench floor below the top (P45 size y -1.8)
HW, HL = 0.8, 5.25   # half width and half length of the cut


def trench(p):
    """Shored trench, 1.6 x 10.5 x 1.8 m: timber sheets close-boarded on all four walls standing 0.15 to 0.3 m proud
    of the ground, two levels of walings, galvanised trench props, bedding sand, a terracotta sewer pipe and standing
    water at the low (south) end. The earth walls and floor of the cut are part of the ground G14."""
    m = geo.Model(f"SM_L1_{C.ZONE}_Trench", "prop", footprint=((-HW, -HL, -DEPTH), (HW, HL, 0.3)),
                  builder=f"{p['id']} size {p['size']}", role=f"{p['id']} {p['name']}")
    rnd = random.Random(45)
    T = C.TIMBER
    t, bw = 0.045, 0.225
    xo = HW - 0.008                                              # outer face 8 mm off the earth wall
    n = int((2 * HL - 0.1) / (bw + 0.004))
    for sx in (-1, 1):                                           # long walls
        for i in range(n):
            y0 = -HL + 0.05 + i * (bw + 0.004)
            top = rnd.uniform(0.12, 0.3)
            x0, x1 = sorted((sx * xo, sx * (xo - t)))
            m.box((x0, y0, -DEPTH), (x1, y0 + bw, top), T, skip=("-z",))
    for sy in (-1, 1):                                           # end walls
        for i in range(6):
            x0 = -HW + 0.06 + i * 0.25
            top = rnd.uniform(0.12, 0.28)
            y0, y1 = sorted((sy * (HL - 0.008), sy * (HL - 0.008 - t)))
            m.box((x0, y0, -DEPTH), (min(x0 + 0.245, HW - 0.06), y1, top), T, skip=("-z",))
    xw = xo - t
    for z in (-0.45, -1.35):                                     # walings
        for sx in (-1, 1):
            x0, x1 = sorted((sx * xw, sx * (xw - 0.1)))
            m.box((x0, -HL + 0.1, z - 0.1), (x1, HL - 0.1, z + 0.1), T, bevel=0.004)
    xi = xw - 0.1
    for y in (-4.2, -2.1, 0.0, 2.1, 4.2):                       # trench props: plates, tube, sleeve, pin
        for z in (-0.45, -1.35):
            for sx in (-1, 1):
                x0, x1 = sorted((sx * xi, sx * (xi - 0.012)))
                m.box((x0, y - 0.075, z - 0.075), (x1, y + 0.075, z + 0.075), C.GALV)
            m.cyl((-xi + 0.012, y, z), (xi - 0.012, y, z), 0.03, C.GALV, segs=10)
            m.cyl((-0.15, y, z), (0.25, y, z), 0.038, C.GALV, segs=10)
            m.cyl((0.18, y, z - 0.06), (0.18, y, z + 0.06), 0.008, C.STAIN, segs=6)
    fl = -DEPTH
    m.box((-xi, -HL + 0.06, fl), (xi, HL - 0.06, fl + 0.1), C.SAND, skip=("-z",))      # bedding
    m.cyl((0.12, -HL + 0.1, fl + 0.25), (0.12, HL - 0.1, fl + 0.25), 0.15, C.PIPE, segs=14)
    for y in (-2.5, 0.5, 3.5):                                   # pipe sockets
        m.cyl((0.12, y - 0.09, fl + 0.25), (0.12, y + 0.09, fl + 0.25), 0.172, C.PIPE, segs=14)
    m.box((-xi, -HL + 0.06, fl + 0.1), (xi, -1.2, fl + 0.13), C.WATER)                   # water at the low end
    # a ladder against the south end wall
    for x in (-0.25, 0.15):
        m.bar((x, -HL + 0.12, fl + 0.13), (x, -HL + 0.55, 0.9), 0.06, 0.045, C.TIMBER, up=(1, 0, 0))
    for k in range(7):
        f = (k + 0.7) / 7.5
        y = -HL + 0.12 + 0.43 * f
        z = fl + 0.13 + (0.9 - fl - 0.13) * f
        m.cyl((-0.25, y, z), (0.15, y, z), 0.018, C.TIMBER, segs=6)
    return m

# ---------------------------------------------------------------- ground G14

def _columns_west():
    # Walk 2: the ground no longer carries the quay's coping strip (x -11.2 to -10.75 at level 0): Batch21's coping
    # (SM_L1_Quay_Coping_West) lies there in the same plane and the two flashed through each other. G14 starts at the
    # coping's inner edge.
    xs = [COP1]
    x = -10.6
    while x < -9.55:
        xs.append(x)
        x += 0.3
    xs += [-9.4005, -9.3995]
    x = -9.1
    while x < -3.95:
        xs.append(x)
        x += 0.3
    xs += [-3.8005, -3.7995]
    return xs


COP0, COP1 = C.COPING_X - 0.0005, C.COPING_X + 0.0005


def _row_xs(z, west):
    xf, xe = C.facade_x(z), C.east_x(z)
    a, b = west[-1], xf - 0.95
    east = [a + (b - a) * k / 16 for k in range(1, 17)]
    c = xf - 0.85
    east += [c] + [c + (xe - c) * k / 3 for k in range(1, 4)]
    return west + east


def _rows():
    zs = [C.EDGE_Z, C.EDGE_Z + 0.001]
    z = 17.65
    while z < 49.9:
        zs.append(round(z, 4))
        z += 0.3
    zs.append(50.0)
    return zs


def _slot_for(cx, cz, cy, nz):
    if cx < C.COPING_X:
        return C.KERB
    if abs(nz) < 0.35:
        if cx > -3.8 or cx < -9.4:
            return C.FLAG if cy > -0.08 else C.MUD
        return C.ASPHALT
    if cy > -0.03:
        return C.FLAG
    edge = 19.0 + 0.5 * noise.noise(Vector((cx * 0.8, 1.7, 0.3)))
    if -9.4 < cx < -3.6 and cz < edge:
        return C.ASPHALT
    return C.MUD


def ground(g):
    """G14 as one closed solid: a height field over the polygon (edge z 17.5 at the neighbours' exact levels, the
    coping, the lowered works bed, ruts and puddles, a 0.85 m pavement strip at the house fronts), skirts 0.6 m deep,
    and the trench cut 1.8 m deep with real earth walls (exact boolean). Pivot at the level origin."""
    m = geo.Model(f"SM_L1_{C.ZONE}_Ground", "architecture", footprint=None,
                  builder="G14 polygon " + str([[round(a, 3), round(b, 3)] for a, b in g["polygon"]]),
                  role="G14 roadworks ground")
    west = _columns_west()
    rows = _rows()

    def solid(a):
        grid = []
        for z in rows:
            grid.append([(x, z, C.height(x, z)) for x in _row_xs(z, west)])
        top = [[a._vert((x, z, y), True) for x, z, y in row] for row in grid]
        bot_y = -0.6
        nr, nc = len(top), len(top[0])
        for j in range(nr - 1):
            for i in range(nc - 1):
                vs = (top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i])
                f = a.bm.faces.new(vs)
                f.normal_update()
                c = f.calc_center_median()
                f.material_index = a.slot(_slot_for(c.x, c.y, c.z, f.normal.z))
        ring = ([top[0][i] for i in range(nc)] + [top[j][nc - 1] for j in range(1, nr)] +
                [top[nr - 1][i] for i in range(nc - 2, -1, -1)] + [top[j][0] for j in range(nr - 2, 0, -1)])
        cx = sum(v.co.x for v in ring) / len(ring)
        cy = sum(v.co.y for v in ring) / len(ring)
        bot = []
        for v in ring:
            d = Vector((cx - v.co.x, cy - v.co.y, 0.0))
            d = d.normalized() * 0.05 if d.length > 0 else d
            bot.append(a._vert((v.co.x + d.x, v.co.y + d.y, bot_y), True))
        sk = a.slot(C.MUD)
        for k in range(len(ring)):
            l = (k + 1) % len(ring)
            f = a.bm.faces.new((ring[l], ring[k], bot[k], bot[l]))
            f.material_index = sk
        a.bm.faces.new(bot).material_index = sk
        bmesh.ops.recalc_face_normals(a.bm, faces=list(a.bm.faces))

    tp = C.TRENCH
    yaw = tp["yaw"]
    ty = tp["pos"][1]

    def trench_box(b, hx, hz, y0, y1):
        at = Matrix.Translation((tp["pos"][0], tp["pos"][2], 0.0)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z")
        b.push(at)
        b.box((-hx, -hz, y0), (hx, hz, y1), C.EARTH)
        b.pop()

    tmp = geo.Model("tmp_ground")
    S.boolean(tmp, solid, lambda b: trench_box(b, HW + 0.4, HL + 0.4, ty - DEPTH - 0.3, -0.55), op="UNION")

    def copy(a):
        a.bm.free()
        a.bm = tmp.bm.copy()
        a.slots = list(tmp.slots)

    S.boolean(m, copy, lambda b: trench_box(b, HW, HL, ty - DEPTH, 1.0), op="DIFFERENCE")
    tmp.bm.free()
    # puddles: water discs settled into the bowls of the height field
    for px, pz, r in C.PUDDLES:
        ring = [C.height(px + 0.75 * r * math.cos(k * math.pi / 6), pz + 0.75 * r * math.sin(k * math.pi / 6))
                for k in range(12)]
        lvl = min(ring) - 0.006
        lvl = max(lvl, C.height(px, pz) + 0.012)
        m.cyl((px, pz, lvl - 0.03), (px, pz, lvl), 0.78 * r, C.WATER, segs=18)
    rubble(m)
    xs = [p[0] for p in g["polygon"]]
    zs = [p[1] for p in g["polygon"]]
    m.core_min = Vector((min(xs), min(zs), -0.6))
    m.core_max = Vector((max(xs), max(zs), 0.3))
    return m

def _clear(x, z):
    """True where a loose chunk may lie: off the trench, the props, the fence lines and the puddles."""
    if z < 19.6 or x < -9.3 or C.facade_x(z) - x < 1.6:
        return False
    for pos, yaw, hx, hz, margin, value in C._rects():
        lx, lz = C.world_to_local(pos, yaw, x, z)
        if abs(lx) < hx + 0.3 and abs(lz) < hz + 0.3:
            return False
    for px, pz, r in C.PUDDLES:
        if math.hypot(x - px, z - pz) < r:
            return False
    return True


def rubble(m):
    """Broken asphalt, kerb and paver fragments scattered over the works ground (part of G14)."""
    rnd = random.Random(14)
    placed = 0
    while placed < 48:
        x, z = rnd.uniform(-9.2, 3.0), rnd.uniform(19.6, 49.0)
        if not _clear(x, z):
            continue
        placed += 1
        n = rnd.randint(4, 6)
        r0 = rnd.uniform(0.07, 0.22)
        outline = [(r0 * rnd.uniform(0.55, 1.0) * math.cos(2 * math.pi * i / n),
                    r0 * rnd.uniform(0.55, 1.0) * math.sin(2 * math.pi * i / n)) for i in range(n)]
        th = rnd.uniform(0.035, 0.07)
        y = C.height(x, z)
        tilt = Matrix.Rotation(math.radians(rnd.uniform(0, 14)), 4,
                               Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0.001)).normalized())
        at = Matrix.Translation((x, z, y + th * 0.3)) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, "Z") @ tilt
        slot = C.ASPHALT if rnd.random() < 0.6 else (C.CONC if rnd.random() < 0.6 else C.KERB)
        S.plate(m, outline, -th, 0.0, slot, side=C.EARTH if slot == C.ASPHALT else None, at=at)