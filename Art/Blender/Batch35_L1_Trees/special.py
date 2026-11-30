"""Hedge and ivy of batch 35: the same stems and cards as the trees, grown on a box (hedge) or a wall (ivy).

Hedge_Section: 3.0 m along x, centred on the pivot (base, centre of the section), 2.4 m high, 1.1 m thick. Its
surface noise is periodic in x with a 3 m period, so sections placed end to end at 3.0 m pitch join without a seam.
Ivy_Patch: climbs a wall face. The wall face is the plane y = 0, the wall lies at +y, the ivy at -y; pivot on the
wall face at the foot of the patch, centre of its 3 m width; 4 m high.
Ivy_Hanging: the pivot is on the front edge of the wall top (centre of its 3 m width); the wall top is z = 0 for
y >= 0 and the face is y = 0 below it. The ivy runs 0.35 m back over the top and hangs 2 to 3 m down the face.
"""

import math
import random

from mathutils import Vector, noise

from grow import Stem, rand_unit, UP
from mesh import Card, MeshData, emit_card, make_card, tube

TAU = 2 * math.pi


def card_facing(base, up, nrm, w, h, tile, fold):
    up = up.normalized()
    nrm = (nrm - up * nrm.dot(up)).normalized()
    side = nrm.cross(up).normalized()
    return Card(base, up, side, nrm, w, h, tile, fold)


def polyline_stem(level, pts, r0, r1):
    st = Stem(level)
    st.pts = [Vector(p) for p in pts]
    n = len(pts) - 1
    st.rad = [r0 + (r1 - r0) * i / n for i in range(n + 1)]
    st.length = sum((st.pts[i + 1] - st.pts[i]).length for i in range(n))
    return st


def hedge(seed=91, L=3.0, H=2.4, D=1.1, n_cards=600):
    rng = random.Random(seed)
    stems = []
    for k in range(9):
        x = -L / 2 + L * (k + rng.uniform(0.2, 0.8)) / 9
        y = rng.uniform(-D * 0.25, D * 0.25)
        pts = [Vector((x, y, -0.05))]
        p = pts[0].copy()
        for i in range(5):
            p = p + Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), H * 0.16))
            pts.append(p.copy())
        stems.append(polyline_stem(0, pts, 0.035, 0.012))
        # a few low side shoots so the open base shows wood
        for j in range(2):
            a = rng.uniform(0, TAU)
            b = pts[1 + j]
            e = b + Vector((math.cos(a) * 0.35, math.sin(a) * 0.3, 0.35))
            stems.append(polyline_stem(1, [b, (b + e) / 2 + Vector((0, 0, 0.05)), e], 0.014, 0.005))

    def bulge(x, z, side):
        a = TAU * x / L
        return 0.10 * noise.noise(Vector((math.cos(a) * 1.2, math.sin(a) * 1.2, z * 1.3 + side * 5.0)))

    cards = []
    while len(cards) < n_cards:
        x = rng.uniform(-L / 2, L / 2)
        r = rng.random()
        if r < 0.30:                                  # top, a little crowned
            y = rng.uniform(-D / 2, D / 2)
            z = H - 0.12 * (2 * y / D) ** 2 + bulge(x, y, 2) - rng.uniform(0.0, 0.18)
            n = Vector((0, y / D * 0.6, 1.0))
        elif r < 0.96:                                # long faces, slightly battered, thinner at the base
            s = -1 if r < 0.63 else 1
            z = rng.uniform(0.18, H - 0.1) if rng.random() > 0.08 else rng.uniform(0.0, 0.25)
            batter = 0.06 * (z / H)
            y = s * (D / 2 - batter + bulge(x, z, s) - rng.uniform(0.0, 0.2))
            if z < 0.35:
                y *= 0.8
            n = Vector((0, s, 0.25))
        else:                                         # section ends (hidden inside a neighbour when tiled)
            s = -1 if rng.random() < 0.5 else 1
            x = s * (L / 2 - rng.uniform(0.0, 0.15))
            y = rng.uniform(-D / 2, D / 2)
            z = rng.uniform(0.25, H - 0.1)
            n = Vector((s, 0, 0.2))
        n.normalize()
        # sprays lie along the clipped face: the card faces out, its stem runs up the face with a little lean out
        tang = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2, 1.0)))
        tang = tang - n * tang.dot(n)
        if tang.length < 0.1:
            tang = UP - n * UP.dot(n) if abs(n.z) < 0.9 else Vector((1, 0, 0))
        up = tang.normalized() + n * 0.35
        sz = rng.uniform(0.45, 0.65)
        base = Vector((x, y, z)) - up.normalized() * sz * 0.45
        cards.append(card_facing(base, up, n + rand_unit(rng) * 0.3, sz, sz, rng.choice([4, 5, 6, 7]), 0.12))
    return stems, cards


def wall_cards_from_stems(stems, rng, tiles, per_m, size, hang=False, face=Vector((0, -1, 0))):
    cards = []
    for st in stems:
        n = int(st.length * per_m)
        for k in range(n):
            t = rng.random()
            p, d, r = st.point_at(t)
            if hang:
                up = Vector((rng.uniform(-0.4, 0.4), -0.25, -1.0))
            else:
                up = Vector((rng.uniform(-0.9, 0.9), 0, rng.uniform(-0.3, 1.0)))
                if up.length < 0.2:
                    up = UP.copy()
            up = up.normalized() + face * rng.uniform(0.15, 0.5)
            nrm = face + rand_unit(rng) * 0.35 + UP * 0.2
            s = rng.uniform(*size)
            cards.append(card_facing(p + face * rng.uniform(0.0, 0.06) - up.normalized() * s * 0.05,
                                     up, nrm, s, s, rng.choice(tiles), 0.12))
    return cards


def ivy_patch(seed=93, W=3.0, H=4.0):
    rng = random.Random(seed)
    stems = []

    def mask(x, z):
        """Irregular climbing outline: full low, ragged and narrower high."""
        u = z / H
        half = W / 2 * (1.0 - 0.45 * u ** 1.4) * (1 + 0.25 * noise.noise(Vector((x * 0.9, z * 0.9, 3.3))))
        return abs(x) < half and u < 0.92 + 0.08 * noise.noise(Vector((x * 1.7, 0.0, 7.1)))

    def vine(p, d, length, level):
        pts = [p.copy()]
        q = p.copy()
        steps = max(2, int(length / 0.25))
        for i in range(steps):
            d = (d + Vector((rng.uniform(-0.45, 0.45), 0, rng.uniform(-0.1, 0.35)))).normalized()
            d.y = 0
            d.normalize()
            nq = q + d * 0.25
            nq.y = -0.02 - 0.03 * rng.random()
            if nq.z < 0.02 or not mask(nq.x, nq.z):
                break
            q = nq
            pts.append(q.copy())
        if len(pts) < 2:
            return
        st = polyline_stem(level, pts, 0.028 if level == 0 else 0.012, 0.006)
        stems.append(st)
        if level < 2:
            for k in range(int(st.length * (2.2 if level == 0 else 1.4))):
                t = rng.uniform(0.1, 0.9)
                bp, bd, br = st.point_at(t)
                side = 1 if rng.random() < 0.5 else -1
                nd = Vector((side * rng.uniform(0.6, 1.0), 0, rng.uniform(0.1, 0.8))).normalized()
                vine(bp, nd, rng.uniform(0.5, 1.4) * (1.0 if level == 0 else 0.6), level + 1)

    for k in range(4):
        x = -W * 0.3 + W * 0.6 * (k + rng.uniform(0.2, 0.8)) / 4
        vine(Vector((x, -0.03, 0.0)), Vector((rng.uniform(-0.2, 0.2), 0, 1)).normalized(), H * 1.1, 0)
    cards = wall_cards_from_stems(stems, rng, [0, 1, 14, 15, 0, 1, 14, 15, 2], 9.0, (0.42, 0.62))
    return stems, cards


def ivy_hanging(seed=95, W=3.0, drop=(2.0, 3.0)):
    rng = random.Random(seed)
    stems = []
    n = 11
    for k in range(n):
        x = -W / 2 + W * (k + rng.uniform(0.15, 0.85)) / n
        L = rng.uniform(*drop) * (0.55 + 0.45 * abs(math.sin(k * 1.7 + seed)))
        pts = [Vector((x + rng.uniform(-0.1, 0.1), 0.35, 0.03)), Vector((x, 0.12, 0.06)), Vector((x, -0.04, 0.02))]
        z = 0.0
        xx = x
        while z > -L:
            z -= 0.3
            xx += rng.uniform(-0.07, 0.07)
            out = -0.06 - 0.12 * math.sin(min(1.0, -z / L) * math.pi) * rng.uniform(0.6, 1.0)
            pts.append(Vector((xx, out, z)))
        stems.append(polyline_stem(0, pts, 0.02, 0.006))
    cards = wall_cards_from_stems(stems, rng, [0, 1, 12, 13, 15, 14], 7.5, (0.4, 0.58), hang=True)
    # a mound along the wall top
    for k in range(40):
        x = rng.uniform(-W / 2, W / 2)
        base = Vector((x, rng.uniform(-0.05, 0.3), 0.02))
        up = Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.8, 0.2), 0.6))
        s = rng.uniform(0.38, 0.52)
        cards.append(make_card(base, up, s, s, rng.choice([0, 1, 14]), rng, fold=0.12))
    return stems, cards