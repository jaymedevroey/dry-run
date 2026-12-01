"""Batch36 far layer: the ground skirt round the whole level, the hill ring that closes every horizon, and the cheap
town and woods on them (K16 to K19). Everything here is far: low poly, no shadows (the models end in _Far), no collision.

Level frame: x east, y up, z north, metres. Blender authoring frame (x, y, z) = level (x, z, y). Models are authored in
world position (pivot 0, 0, 0).

The skirt covers what no other zone covers (layout.hinterland). The ring rises from 392 m to a crest at 410 m round
the full circle, so from the roof (eye 8 m) and from the street the skyline stands at least 2 degrees above eye level
everywhere, inside the player's 450 m far clip.
"""

import math

import arch as A
import layout as LY

CEN = LY.CEN
R_IN, R_CREST, R_MAX = 392.0, 410.0, 420.0
SECTORS = 8


def polar(x, z):
    d = math.hypot(x - CEN[0], z - CEN[1])
    th = math.atan2(x - CEN[0], z - CEN[1])          # 0 north, clockwise
    return d, th


def crest(th):
    return 28.0 + 5.0 * math.sin(2 * th + 1.3) + 3.5 * math.sin(5 * th + 0.4) + 1.5 * math.sin(13 * th + 2.1)


def smooth(e0, e1, v):
    t = min(1.0, max(0.0, (v - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def n01(x, z, a, b, c, d):
    return 0.5 + 0.5 * math.sin(x * a + z * b + 0.7) * math.sin(z * c - x * d + 1.9)


def b28_mask(x, z):
    """0 inside Batch28's land rectangle, rising to 1 forty metres outside it (west of x -165, south of z -62)"""
    dx, dz = max(0.0, -165.0 - x), max(0.0, -62.0 - z)
    return smooth(0.0, 40.0, math.hypot(dx, dz))


def ground(x, z):
    """the skirt and ring surface"""
    d, th = polar(x, z)
    if LY.underlay(x, z):
        return -1.65
    h = LY.BASE_FAR
    h += 0.6 * n01(x, z, 0.031, 0.017, 0.023, 0.011) * smooth(85.0, 140.0, d)
    h += 4.0 * n01(x, z, 0.012, 0.007, 0.009, 0.005) * b28_mask(x, z)
    return h + smooth(R_IN, R_CREST, d) * crest(th)


def sector(x, z):
    _, th = polar(x, z)
    return int(((th % (2 * math.pi)) / (2 * math.pi)) * SECTORS) % SECTORS


def wanted(x, z):
    """a skirt cell: the ring round everything, or the hinterland no other zone covers"""
    d, _ = polar(x, z)
    if d > R_IN - 14.0 or LY.in_canal(x, z):
        return False
    return LY.hinterland(x, z) or LY.underlay(x, z)


def lines(lo, hi, near, step0=3.0, grow=0.10, cap=26.0, required=()):
    out = set()
    p = near[0]
    while p <= near[1]:
        out.add(round(p, 2))
        p += step0
    p = near[1]
    while p < hi:
        p += min(cap, step0 + grow * (p - near[1]))
        out.add(round(min(p, hi), 2))
    p = near[0]
    while p > lo:
        p -= min(cap, step0 + grow * (near[0] - p))
        out.add(round(max(p, lo), 2))
    v = sorted(out)
    for r in required:
        v = [a for a in v if abs(a - r) > 0.8] + [r]
    return sorted(v)


def land(models):
    """the skirt and ring heightfield, one mesh per 45 degree sector"""
    xs = lines(CEN[0] - R_MAX - 2, CEN[0] + R_MAX + 2, (-90.0, 60.0),
               required=(LY.WEST_EDGE, -40.0, -24.0, -11.2, 15.2))
    zs = lines(CEN[1] - R_MAX - 2, CEN[1] + R_MAX + 2, (-60.0, 70.0),
               required=(-62.0, -45.0, -27.0, -15.6, 0.0, 58.0, 64.5))
    verts = [dict() for _ in range(SECTORS)]
    count = 0
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if not wanted(cx, cz):
                continue
            k = sector(cx, cz)
            m = models[k]
            vs = []
            for key in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                if key not in verts[k]:
                    x, z = xs[key[0]], zs[key[1]]
                    verts[k][key] = m._vert((x, z, ground(x, z)), True)
                vs.append(verts[k][key])
            f = m.bm.faces.new(vs)
            f.material_index = m.slot("Grass_Wet")
            count += 1
    # the ring: a polar band round the full circle (a Cartesian grid this far out is too coarse for a 30 m band); below
    # the skirt's edge it runs 0.5 m under the skirt, so the two never fight
    radii = [R_IN - 22.0, R_IN - 8.0, R_IN, R_IN + 4.0, R_IN + 8.0, R_IN + 12.0, R_CREST - 2.0, R_CREST + 2.0, R_CREST + 6.0, R_MAX]
    steps = 360
    ring = {}
    for a in range(steps):
        k = sector(*_at(a + 0.5, steps, radii[0]))
        m = models[k]
        for i in range(len(radii) - 1):
            vs = []
            for key in ((a, i), (a + 1, i), (a + 1, i + 1), (a, i + 1)):
                kk = (key[0] % steps, key[1], k)
                if kk not in ring:
                    x, z = _at(key[0], steps, radii[key[1]])
                    d = radii[key[1]]
                    ring[kk] = m._vert((x, z, ground(x, z) - 0.5 * (1.0 - smooth(R_IN - 2.0, R_IN + 4.0, d))), True)
                vs.append(ring[kk])
            f = m.bm.faces.new(vs)
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
            f.material_index = m.slot("Grass_Wet" if i < 3 else "Grass_Bank")
            count += 1
    return count


def _at(a, steps, r):
    th = 2 * math.pi * a / steps
    return CEN[0] + math.sin(th) * r, CEN[1] + math.cos(th) * r


FOLIAGE = ["Foliage_Green", "Foliage_Autumn_Yellow", "Foliage_Green", "Foliage_Autumn_Rust", "Foliage_Green", "Foliage_Autumn"]


def blob(m, x, z, r, h, slot, seed):
    """a far crown: an icosahedron, its foot on the ground"""
    A.blob(m, (x, z, ground(x, z) + h - r * 0.75), r, slot, seed, squash=0.8, sub=1, rough=0.22)


def treeline(models, rnd):
    """two rows of crowns along the crest"""
    n = 0
    th = 0.0
    while th < 360.0:
        a = math.radians(th)
        for row, (rr, rmin, rmax) in enumerate(((R_CREST - 2.0, 5.5, 9.0), (R_CREST - 10.0, 4.5, 7.5))):
            if row == 1 and rnd.random() < 0.25:
                continue
            R = rr + rnd.uniform(-3.0, 3.0)
            x, z = CEN[0] + math.sin(a) * R, CEN[1] + math.cos(a) * R
            r = rnd.uniform(rmin, rmax)
            blob(models[sector(x, z)], x, z, r, r * rnd.uniform(1.4, 1.9), FOLIAGE[rnd.randrange(len(FOLIAGE))], rnd.randrange(999))
            n += 1
        th += rnd.uniform(0.7, 1.2)
    return n


def house(m, x, z, yaw, w, dep, eaves, ridge, wall, rnd, lit_p=0.12, g=None):
    """a far terrace house: walls, gable roof, a chimney, windows on both long faces (local -v and +v)"""
    g = ground(x, z) if g is None else g
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def P(u, v, y):
        return (x + u * c + v * s, z - u * s + v * c, g + y)

    def poly(pts, slot):
        f = m.bm.faces.new([m._vert(p, True) for p in pts])
        f.material_index = m.slot(slot)
        return f

    hw, hd = w / 2, dep / 2
    base = -0.6
    corners = [(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)]
    for k in range(4):
        (u0, v0), (u1, v1) = corners[k], corners[(k + 1) % 4]
        poly((P(u0, v0, base), P(u1, v1, base), P(u1, v1, eaves), P(u0, v0, eaves)), wall)
    o = 0.25
    poly((P(-hw - o, -hd - o, eaves - 0.1), P(hw + o, -hd - o, eaves - 0.1), P(hw + o, 0.0, ridge), P(-hw - o, 0.0, ridge)), "Slate_Roof")
    poly((P(hw + o, hd + o, eaves - 0.1), P(-hw - o, hd + o, eaves - 0.1), P(-hw - o, 0.0, ridge), P(hw + o, 0.0, ridge)), "Slate_Roof")
    poly((P(hw, -hd, eaves), P(hw, hd, eaves), P(hw, 0.0, ridge)), wall)
    poly((P(-hw, hd, eaves), P(-hw, -hd, eaves), P(-hw, 0.0, ridge)), wall)
    if rnd.random() < 0.8:
        cu = rnd.choice((-1, 1)) * (hw - 0.4)
        a0, a1, b0, b1 = cu - 0.35, cu + 0.35, -0.3, 0.3
        pts = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        for k in range(4):
            (u0, v0), (u1, v1) = pts[k], pts[(k + 1) % 4]
            poly((P(u0, v0, ridge - 0.5), P(u1, v1, ridge - 0.5), P(u1, v1, ridge + 1.1), P(u0, v0, ridge + 1.1)), "Brick_RedBrown")
        poly((P(a0, b0, ridge + 1.1), P(a1, b0, ridge + 1.1), P(a1, b1, ridge + 1.1), P(a0, b1, ridge + 1.1)), "Brick_RedBrown")
    storeys = max(1, int((eaves - 0.4) / 2.7))
    lit = 0
    for side in (-1, 1):
        v = side * (hd + 0.03)
        for fl in range(storeys):
            y0 = 0.9 + fl * 2.7
            for u in (-w * 0.25, w * 0.25):
                on = rnd.random() < lit_p
                lit += on
                a, b = (u - 0.45, u + 0.45) if side < 0 else (u + 0.45, u - 0.45)
                poly((P(a, v, y0), P(b, v, y0), P(b, v, y0 + 1.3), P(a, v, y0 + 1.3)), "Emit_Window_Warm" if on else "Plastic_Dark")
    return lit


def row_of_houses(m, x0, z0, yaw, n, rnd, keep=None, storeys=2, lit_p=0.12):
    """a terrace: n houses of 5 m along local u from (x0, z0); keep(x, z) drops houses outside the wanted area"""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    eaves = 2.9 * storeys + rnd.uniform(-0.2, 0.3)
    ridge = eaves + rnd.uniform(2.2, 3.0)
    wall = "Brick_RedBrown" if rnd.random() < 0.75 else "Render_Buff"
    made, lit = 0, 0
    for i in range(n):
        u = (i - (n - 1) / 2) * 5.0
        x, z = x0 + u * c, z0 - u * s
        if keep is not None and not keep(x, z):
            continue
        lit += house(m, x, z, yaw, 5.02, 8.0, eaves, ridge, wall, rnd, lit_p)
        made += 1
    return made, lit


def town_keep(px, pz):
    return LY.hinterland(px, pz) and not LY.in_canal(px, pz) and polar(px, pz)[0] < R_IN - 8.0


def town(models, rnd):
    """clusters of terrace streets on the skirt where nothing else stands"""
    made, lit, clusters, tries = 0, 0, 0, 0
    while clusters < 34 and tries < 4000:
        tries += 1
        d = rnd.uniform(95.0, 370.0)
        th = rnd.uniform(0.0, 2 * math.pi)
        x, z = CEN[0] + math.sin(th) * d, CEN[1] + math.cos(th) * d
        if not town_keep(x, z):
            continue
        yaw = rnd.choice((0.0, 90.0)) + rnd.uniform(-25.0, 25.0)
        rows = rnd.randint(2, 4)
        clusters += 1
        m = models[sector(x, z)]
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for r in range(rows):
            v = (r - (rows - 1) / 2) * 19.0
            a, b = row_of_houses(m, x + v * s, z + v * c, yaw + (180.0 if r % 2 else 0.0), rnd.randint(6, 14), rnd,
                                 keep=town_keep, storeys=rnd.choice((2, 2, 2, 3)))
            made += a
            lit += b
    return clusters, made, lit


def woods(models, rnd):
    """clumps of crowns on the skirt between the streets"""
    n, clumps, tries = 0, 0, 0
    while clumps < 60 and tries < 6000:
        tries += 1
        d = rnd.uniform(130.0, 385.0)
        th = rnd.uniform(0.0, 2 * math.pi)
        x, z = CEN[0] + math.sin(th) * d, CEN[1] + math.cos(th) * d
        if not LY.hinterland(x, z):
            continue
        clumps += 1
        spread = rnd.uniform(8.0, 22.0)
        for _ in range(rnd.randint(5, 18)):
            px, pz = x + rnd.gauss(0, spread), z + rnd.gauss(0, spread * 0.7)
            if not LY.hinterland(px, pz) or LY.in_canal(px, pz):
                continue
            r = rnd.uniform(3.0, 6.0)
            blob(models[sector(px, pz)], px, pz, r, r * rnd.uniform(1.5, 2.3), FOLIAGE[rnd.randrange(len(FOLIAGE))], rnd.randrange(999))
            n += 1
    return clumps, n
