"""Batch 34: the underpass at its full length and what is seen through it (replaces the dead end K14).

The road barrel runs right through the viaduct (9 m) and out of its east face under a second arch ring. Inside: soot
along the crown, lime runs on the vault, drip streaks and a damp band on the stone-faced walls, a conduit feeding the
bulkheads. Beyond the far mouth the road carries on 8 m between brick yard walls to a cross street, across which the eye
ends on a pair of brick house fronts (two storeys, slate roof, chimneys, sash windows, two lit), in line with the far
bank's terrace beyond the canal arch (Batch26 TerraceBeyond, x 42). A street lamp stands on the far pavement. The far
mouth is closed by a second boom barrier with guard-rail panels and mesh fence panels on both footways.

Level coordinates throughout (x east, z north = Blender x, y; y up = Blender z); every function draws into a model
whose frame the caller has set (the pivot already taken off).
"""

import math
import random

from mathutils import Matrix, Vector

from drylib import kit_l1 as K
from drylib import shapes as SH

XC0, XC1 = 34.0, 40.0          # cross street carriageway, level x
XF = 42.0                      # house fronts (the far bank terrace's front line)
ZS, ZN = -16.0, 7.0            # cross street, south and north ends
N_WN, N_WS = -1.4, -10.9       # street faces of the yard walls along the stub
XW = 32.5                      # back of the cross street's west footway (yard wall line)
WALL_H = 2.4
HOUSES = (-5.2, 4.6)           # z extent of the two houses (north of TerraceBeyond, which ends at about z -5.5)
EAVES, RIDGE, DEPTH = 5.7, 8.5, 5.2
LAMP_POS = (40.55, -0.6)       # street lamp on the east footway
LAMP_HEAD = (-0.78, 5.32)      # lantern centre from the lamp's base: level x offset, height


def _stain_v(m, x0, x1, n, z0, z1, facing, slot):
    """A 3 mm proud stain on a vertical wall plane n (facing +1: the wall faces north)."""
    if facing > 0:
        m.box((x0, n + 0.001, z0), (x1, n + 0.004, z1), slot)
    else:
        m.box((x0, n - 0.004, z0), (x1, n - 0.001, z1), slot)


def _vault_patch(V, m, road, x0, x1, phi0, phi1, slot, inset=0.004, nphi=6):
    """A thin shell on the vault between phi0 and phi1 (0 at the crown), x0 to x1, facing into the tunnel."""
    R = road.r - inset
    pts = []
    for k in range(nphi + 1):
        phi = phi0 + (phi1 - phi0) * k / nphi
        n, h = road.pt(phi, R)
        pts.append((n, h))
    for k in range(nphi):
        (na, ha), (nb, hb) = pts[k], pts[k + 1]
        vs = [m._vert((x0, na, ha), True), m._vert((x1, na, ha), True), m._vert((x1, nb, hb), True),
              m._vert((x0, nb, hb), True)]
        nm, hm = (na + nb) / 2, (ha + hb) / 2
        V.oriented_face(m, vs, slot, Vector((0.0, road.n0 - nm, road.hc - hm)))
    m.parts += 1


def tunnel_dressing(V, m, road, rng):
    """Soot, lime and damp in the barrel; the conduit along the north haunch."""
    s, nn = road.n0 - road.hs, road.n0 + road.hs
    walls = ((s, 1, -0.12), (nn, -1, 0.0))
    for n, facing, floor in walls:
        xa, xb = V.xw(n) + 0.06, V.xe(n) - 0.06
        x = xa
        while x < xb - 0.05:                                  # damp at the foot: abutting strips, a ragged top
            w = min(rng.uniform(0.07, 0.3), xb - x)
            h = 0.12 + 0.35 * (0.5 + 0.5 * math.sin(x * 1.7 + n)) * rng.uniform(0.5, 1.2)
            _stain_v(m, x, x + w, n, floor, floor + h, facing, "Stain_Damp")
            x += w
        x = xa + rng.uniform(0.0, 0.4)
        while x < xb - 0.1:                                   # drips from the springing: thin, tapering, broken
            w = rng.uniform(0.006, 0.03)
            ln = rng.uniform(0.3, 1.9)
            slot = "Stain_Damp" if rng.random() < 0.55 else "Stain_Lime"
            top = road.spring + 0.02
            segs = rng.randint(2, 4)
            for k in range(segs):
                z1 = top - ln * k / segs
                z0 = top - ln * (k + 1) / segs + 0.02 * rng.random()
                ww = w * (1.0 - 0.22 * k)
                xx = x + rng.uniform(-0.004, 0.004)
                _stain_v(m, xx - ww, xx + ww, n + facing * 0.003, max(floor + 0.5, z0), z1, facing, slot)
            x += rng.uniform(0.35, 1.5)
    # soot along the crown: one smooth band that widens towards the mouths
    x0, x1 = V.xw(road.n0) + 0.45, V.xe(road.n0) - 0.45
    steps = int((x1 - x0) / 0.3)
    rows = 7
    grid = []
    for i in range(steps + 1):
        x = x0 + i * (x1 - x0) / steps
        t = abs((x - x0) / (x1 - x0) - 0.5) * 2
        a = (0.16 + 0.12 * t + 0.02 * math.sin(x * 1.1)) * road.phis
        c = 0.05 * math.sin(x * 0.9)
        row = []
        for k in range(rows + 1):
            phi = c + a * (2.0 * k / rows - 1.0)
            nn_, hh = road.pt(phi, road.r - 0.004)
            row.append((m._vert((x, nn_, hh), True), nn_, hh))
        grid.append(row)
    for i in range(steps):
        for k in range(rows):
            q = [grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]]
            nm, hm = q[0][1], q[0][2]
            V.oriented_face(m, [v[0] for v in q], "Soot_Black", Vector((0.0, road.n0 - nm, road.hc - hm)))
    m.parts += 1
    # lime runs along the joints of the haunches
    for k in range(26):
        x = rng.uniform(x0 + 0.2, x1 - 0.2)
        side = rng.choice((-1, 1))
        p0 = side * rng.uniform(0.45, 0.85) * road.phis
        p1 = p0 + side * rng.uniform(0.08, 0.22)
        _vault_patch(V, m, road, x, x + rng.uniform(0.02, 0.05), min(p0, p1), max(p0, p1), "Stain_Lime",
                     inset=0.006, nphi=2)
    # conduit along the north haunch, above the bulkheads, with a drop to each
    hc = 3.92
    nc = road.n0 + math.sqrt(road.r ** 2 - (hc - road.hc) ** 2) - 0.035
    m.cyl((V.xw(nc) + 0.1, nc, hc), (V.xe(nc) - 0.1, nc, hc), 0.022, "Paint_Enclosure_Grey", segs=8)
    xs = [V.xw(nc) + 0.1 + k * 0.9 for k in range(int((V.xe(nc) - V.xw(nc) - 0.2) / 0.9) + 1)]
    for x in xs:                                              # saddle clips
        m.box((x - 0.02, nc - 0.03, hc - 0.03), (x + 0.02, nc + 0.04, hc + 0.03), "Galvanised")


def underpass_floor(V, m, road):
    """G17 at full length: carriageway, north footway and kerb from the west face to the east face; a drainage
    channel with gratings along the south wall."""
    s, nn = road.n0 - road.hs, road.n0 + road.hs
    kerb_n = -3.6
    SH.plate(m, [(V.xw(s), s), (V.xe(s), s), (V.xe(kerb_n), kerb_n), (V.xw(kerb_n), kerb_n)], -0.30, -0.12, "Asphalt")
    k1 = kerb_n + 0.15
    SH.plate(m, [(V.xw(k1), k1), (V.xe(k1), k1), (V.xe(nn), nn), (V.xw(nn), nn)], -0.30, 0.0, "Stone_Flag")
    SH.plate(m, [(V.xw(kerb_n), kerb_n), (V.xe(kerb_n), kerb_n), (V.xe(k1), k1), (V.xw(k1), k1)], -0.30, 0.0,
             "Granite_Kerb")
    xa, xb = V.xw(s) + 0.4, V.xe(s) - 0.4
    for i in range(int((xb - xa) // 1.0)):
        x = xa + i * 1.0
        m.box((x, s + 0.05, -0.125), (x + 0.92, s + 0.33, -0.115), "Cast_Iron_Black")
        for j in range(1, 9):
            m.box((x + 0.1 * j - 0.01, s + 0.07, -0.1155), (x + 0.1 * j + 0.01, s + 0.31, -0.112), "Cast_Iron_Black")


# ---------------------------------------------------------------- beyond the far mouth

def _yard_wall(m, p0, p1, h, rng, piers=True):
    """A brick yard wall 0.33 thick along an axis-aligned line p0 -> p1 (level x, z), stone coping, brick piers."""
    (xa, za), (xb, zb) = p0, p1
    t = 0.33
    if abs(za - zb) < 1e-6:
        lo, hi = (min(xa, xb), za - t / 2), (max(xa, xb), za + t / 2)
    else:
        lo, hi = (xa - t / 2, min(za, zb)), (xa + t / 2, max(za, zb))
    m.box((lo[0], lo[1], -0.30), (hi[0], hi[1], h), "Brick_RedBrown")
    m.box((lo[0] - 0.05, lo[1] - 0.05, h), (hi[0] + 0.05, hi[1] + 0.05, h + 0.10), "Stone_Dressed", bevel=0.01)
    if piers:
        L = max(hi[0] - lo[0], hi[1] - lo[1])
        k = max(1, int(L / 3.2))
        for i in range(k + 1):
            f = i / k
            cx = lo[0] + (hi[0] - lo[0]) * f if hi[0] - lo[0] > hi[1] - lo[1] else (lo[0] + hi[0]) / 2
            cz = lo[1] + (hi[1] - lo[1]) * f if hi[1] - lo[1] >= hi[0] - lo[0] else (lo[1] + hi[1]) / 2
            cx = min(max(cx, lo[0] + 0.23), hi[0] - 0.23) if hi[0] - lo[0] > 0.5 else cx
            cz = min(max(cz, lo[1] + 0.23), hi[1] - 0.23) if hi[1] - lo[1] > 0.5 else cz
            m.box((cx - 0.23, cz - 0.23, -0.30), (cx + 0.23, cz + 0.23, h + 0.18), "Brick_RedBrown")
            m.box((cx - 0.28, cz - 0.28, h + 0.18), (cx + 0.28, cz + 0.28, h + 0.30), "Stone_Dressed", bevel=0.01)


def streets(V, m):
    """The stub of road out of the far mouth, the cross street, footways and kerbs (tops: carriageway -0.12,
    footways 0.0), all from y -0.30."""
    xe = V.xe
    SH.plate(m, [(xe(-9.6), -9.6), (XC0, -9.6), (XC0, -3.6), (xe(-3.6), -3.6)], -0.30, -0.12, "Asphalt")
    SH.plate(m, [(XC0, ZS), (XC1, ZS), (XC1, ZN), (XC0, ZN)], -0.30, -0.12, "Asphalt")
    k = 0.15
    # north side of the stub and the cross street's west footway, north of it
    SH.plate(m, [(xe(-3.6), -3.6), (XC0, -3.6), (XC0, ZN), (XC0 - k, ZN), (XC0 - k, -3.6 + k), (xe(-3.6 + k), -3.6 + k)],
             -0.30, 0.0, "Granite_Kerb")
    SH.plate(m, [(xe(-3.6 + k), -3.6 + k), (XC0 - k, -3.6 + k), (XC0 - k, ZN), (XW, ZN), (XW, N_WN),
                 (xe(N_WN), N_WN)], -0.30, 0.0, "Stone_Flag")
    # south side
    SH.plate(m, [(xe(-9.6 - k), -9.6 - k), (XC0 - k, -9.6 - k), (XC0 - k, ZS), (XC0, ZS), (XC0, -9.6), (xe(-9.6), -9.6)],
             -0.30, 0.0, "Granite_Kerb")
    SH.plate(m, [(xe(N_WS), N_WS), (XW, N_WS), (XW, ZS), (XC0 - k, ZS), (XC0 - k, -9.6 - k), (xe(-9.6 - k), -9.6 - k)],
             -0.30, 0.0, "Stone_Flag")
    # east footway in front of the houses
    SH.plate(m, [(XC1, ZS), (XC1 + k, ZS), (XC1 + k, ZN), (XC1, ZN)], -0.30, 0.0, "Granite_Kerb")
    SH.plate(m, [(XC1 + k, ZS), (XF + 0.05, ZS), (XF + 0.05, ZN), (XC1 + k, ZN)], -0.30, 0.0, "Stone_Flag")
    # road markings: give-way line across the stub's mouth, centre line on the cross street
    for i in range(10):
        za = -9.45 + i * 0.6
        if za + 0.3 > -3.75:
            break
        m.box((XC0 - 0.45, za, -0.12), (XC0 - 0.25, za + 0.30, -0.115), "Paint_Road_White")
    z = ZS + 0.5
    while z < ZN - 1.0:
        m.box((37.0 - 0.05, z, -0.12), (37.0 + 0.05, z + 1.0, -0.115), "Paint_Road_White")
        z += 3.0
    # gully gratings at the kerbs
    for gx, gz in ((XC0 - 0.75, -9.42), (XC1 + 0.02, -1.5), (XC1 + 0.02, -10.0)):
        m.box((gx, gz, -0.125), (gx + 0.5, gz + 0.32, -0.112), "Cast_Iron_Black")


def walls(V, m, rng):
    _yard_wall(m, (V.xe(N_WN - 0.17) + 0.05, N_WN - 0.17), (XW - 0.17, N_WN - 0.17), WALL_H, rng)
    _yard_wall(m, (XW - 0.17, N_WN - 0.34), (XW - 0.17, ZN), WALL_H, rng)
    _yard_wall(m, (V.xe(N_WS + 0.17) + 0.05, N_WS + 0.17), (XW - 0.17, N_WS + 0.17), WALL_H, rng)
    _yard_wall(m, (XW - 0.17, ZS), (XW - 0.17, N_WS + 0.34), WALL_H, rng)
    # the cross street ends at the canal: a parapet wall
    _yard_wall(m, (XW - 0.34, ZS - 0.17), (XF + 0.05, ZS - 0.17), 1.1, rng, piers=False)
    # a pair of yard doors in the north wall's cross-street face
    for z0 in (1.2,):
        m.box((XW - 0.01, z0, 0.0), (XW + 0.004, z0 + 1.6, 2.05), "Timber_Painted_Dark")
        for j in range(1, 8):
            m.box((XW + 0.004, z0 + 0.2 * j - 0.006, 0.05), (XW + 0.012, z0 + 0.2 * j + 0.006, 2.0),
                  "Timber_Painted_Dark")


def houses(V, m, rng):
    """Two brick houses facing west across the cross street (facade frame from their north end)."""
    a, b = (XF, HOUSES[1]), (XF, HOUSES[0])
    L = HOUSES[1] - HOUSES[0]
    half = L / 2
    # set-back brick infill closing the slot to the far bank terrace's north end (sky showed through it)
    m.box((XF + 0.14, HOUSES[0] - 1.4, -0.30), (XF + DEPTH, HOUSES[0] + 0.02, RIDGE - 0.25), "Brick_RedBrown")
    m.box((XF + 0.09, HOUSES[0] - 1.45, RIDGE - 0.25), (XF + DEPTH + 0.05, HOUSES[0] + 0.07, RIDGE - 0.15),
          "Stone_Dressed")
    with K.at(m, K.facade_frame(a, b)):
        ops = []
        lit = {(0, 1), (1, 0), (1, 1)}
        for hno in range(2):
            u0 = hno * half
            door_u = u0 + (0.55 if hno == 0 else half - 1.55)
            win_u = u0 + (half - 1.65 if hno == 0 else 0.55)
            ops.append((door_u, 1.0, 0.0, 2.45))
            ops.append((win_u, 1.05, 0.85, 2.45))
            ups = (u0 + 0.75, u0 + half - 1.75)
            for i, uu in enumerate(ups):
                ops.append((uu, 0.95, 3.45, 4.85))
        K.wall(m, L, EAVES, openings=ops, material="brick", t=0.3, z0=-0.30)
        # side and back walls (closed boxes, seen only over the roofs or not at all)
        m.box((0.0, 0.3, -0.30), (L, DEPTH, EAVES), "Brick_RedBrown")
        K.plinth(m, 0.0, L, height=0.32, proj=0.03)
        for hno in range(2):
            u0 = hno * half
            door_u = u0 + (0.55 if hno == 0 else half - 1.55)
            win_u = u0 + (half - 1.65 if hno == 0 else 0.55)
            K.door_panelled(m, door_u, width=1.0, height=2.45, panels=4, fanlight=0.35, surround=None)
            K.sash_window(m, win_u, 0.85, width=1.05, height=1.60, lit=(hno, 0) in lit, dress="curtain")
            for i, uu in enumerate((u0 + 0.75, u0 + half - 1.75)):
                K.sash_window(m, uu, 3.45, width=0.95, height=1.40, lit=(hno, i + 1) in lit,
                              dress=("roller", 0.4) if i else "curtain")
            # party-wall line: a downpipe between the houses, house number plate
            m.box((u0 + 0.30, -0.012, 2.62), (u0 + 0.46, 0.0, 2.80), "Plastic_White")
        K.gutter(m, -0.05, L + 0.05, EAVES + 0.02, proj=0.20)
        K.downpipe(m, half, EAVES - 0.08, -0.12, off=0.06)
        K.gable_roof(m, L, DEPTH, EAVES, RIDGE, overhang=0.20, ends=("gable", "plain"))
        K.chimney(m, 0.35, DEPTH / 2, RIDGE - 1.0, RIDGE + 1.1, width=0.70, depth=1.3, pots=2)
        K.chimney(m, half, DEPTH / 2, RIDGE - 1.0, RIDGE + 1.0, width=0.80, depth=0.60, pots=4)
        # street name plate on the north house (an invented name)
        su, sz = 1.1, 3.05
        m.box((su - 0.40, -0.02, sz - 0.11), (su + 0.40, 0.0, sz + 0.11), "Plastic_White", bevel=0.004)
        m.box((su - 0.37, -0.022, sz - 0.085), (su + 0.37, -0.020, sz - 0.075), "Plastic_Dark")
        SH.text(m, "COOPERS ROW", 0.075, "Plastic_Dark", depth=0.002, width=0.66, resolution=2,
                at=Matrix(((1, 0, 0, su), (0, 0, -1, -0.022), (0, 1, 0, sz), (0, 0, 0, 1))))


def build_beyond(V, road, piv):
    m = K.new_model("SM_L1_Viaduct_Beyond", role="L1 beyond the underpass (was K14's dead end): road stub between "
                                                  "brick yard walls, cross street, two house fronts")
    rng = random.Random(3419)
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    streets(V, m)
    walls(V, m, rng)
    houses(V, m, rng)
    m.pop()
    return m


def build_lamp():
    """A swan-neck street lamp of a back street: black steel column, cast base, arm over the carriageway (local -x),
    a lantern with an opal bowl (the only emitter). Pivot at the foot."""
    from drylib import geo
    m = geo.Model("SM_L1_Viaduct_StreetLamp", kind="prop", role="L1 street lamp of the cross street beyond the underpass")
    SH.lathe(m, [(0.0, 0.0), (0.16, 0.0), (0.16, 0.06), (0.13, 0.09), (0.12, 0.75), (0.09, 0.82), (0.075, 0.86),
                 (0.0, 0.86)], "Cast_Iron_Black", segs=20)
    SH.lathe(m, [(0.0, 0.85), (0.068, 0.85), (0.052, 4.7), (0.0, 4.7)], "Cast_Iron_Black", segs=16)
    hx, hz = LAMP_HEAD
    path = [(0.0, 0.0, 4.55), (0.0, 0.0, 4.9), (-0.06, 0.0, 5.18), (-0.22, 0.0, 5.42), (-0.42, 0.0, 5.52),
            (-0.62, 0.0, 5.52), (hx, 0.0, 5.47)]
    SH.sweep(m, path, SH.circle(0.032, 10), "Cast_Iron_Black", up=(0, 1, 0))
    # lantern: hood, bowl
    lz = hz
    SH.lathe(m, [(0.0, lz + 0.16), (0.04, lz + 0.16), (0.20, lz + 0.03), (0.21, lz + 0.0), (0.0, lz + 0.0)],
             "Cast_Iron_Black", segs=20, at=Matrix.Translation((hx, 0.0, 0.0)))
    SH.lathe(m, [(0.0, lz - 0.0), (0.185, lz - 0.0), (0.17, lz - 0.08), (0.11, lz - 0.15), (0.0, lz - 0.17)],
             "Emit_Lamp_Warm", segs=20, at=Matrix.Translation((hx, 0.0, 0.0)))
    m.notes.append("light source: below the hood, local Unity (%.2f, %.2f, 0)" % (hx, lz - 0.08))
    return m


def heras(m, u0, u1, yp, gnd, h=2.0, lod=0):
    """Mesh fence panels (galvanised tube frame, welded mesh) on rubber feet from u0 to u1 along a frame's u, at y yp.
    lod > 0: the welded mesh as one Galvanised_Mesh card per panel (geo.Model.card; walk 2, the wire under a pixel
    shimmers from a distance), one mesh cell per UV unit."""
    n = max(1, int(math.ceil((u1 - u0) / 3.45)))
    pw = (u1 - u0) / n
    for k in range(n):
        a, b = u0 + k * pw + 0.03, u0 + (k + 1) * pw - 0.03
        g = max(gnd(a), gnd(b))
        z0, z1 = g + 0.12, g + 0.12 + h
        for uu in (a, b):
            m.cyl((uu, yp, z0), (uu, yp, z1), 0.02, "Galvanised", segs=8)
            gf = gnd(uu)
            m.box((uu - 0.33, yp - 0.10, gf), (uu + 0.33, yp + 0.10, gf + 0.14), "Plastic_Dark", bevel=0.01)
        m.cyl((a, yp, z0), (b, yp, z0), 0.02, "Galvanised", segs=8)
        m.cyl((a, yp, z1), (b, yp, z1), 0.02, "Galvanised", segs=8)
        nv = int((b - a) / 0.10)
        if lod:
            m.card(a, b, z0, z1, yp, "Galvanised_Mesh", (b - a) / nv, 0.30)
            m.box((b - 0.01, yp - 0.03, z1 - 0.25), (b + 0.07, yp + 0.03, z1 - 0.18), "Galvanised")
            continue
        for j in range(1, nv):
            uu = a + j * (b - a) / nv
            m.box((uu - 0.002, yp - 0.002, z0), (uu + 0.002, yp + 0.002, z1), "Galvanised")
        zz = z0 + 0.3
        while zz < z1 - 0.05:
            m.box((a, yp - 0.002, zz - 0.002), (b, yp + 0.002, zz + 0.002), "Galvanised")
            zz += 0.30
        m.box((b - 0.01, yp - 0.03, z1 - 0.25), (b + 0.07, yp + 0.03, z1 - 0.18), "Galvanised")
