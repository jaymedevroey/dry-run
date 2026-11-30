"""P44 excavator: a generic 8 t tracked midi excavator, no maker's name. Parked, boom and stick lowered, bucket on the
ground at the front, dozer blade down. Medium detail (seen from 5 to 25 m), at most 20 000 triangles.

Model frame (Blender): x right, y forward (the boom, level local +z), z up; pivot at the plan centre of the JSON box
(2.5 x 6.5 m) on the ground. The slew centre sits 1.8 m behind the pivot so the tail and the bucket both fit the box.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import rw_common as C
from drylib import geo
from drylib import shapes as S

SC = -1.8            # slew centre (y)
BX = 0.19            # boom, stick and bucket centre line (x)
YZX = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # local (u, v, w) -> world (w, u, v)


def ccw(outline):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]))
    return outline if a > 0 else list(reversed(outline))


def side_plate(m, outline_rz, x0, x1, slot, side=None, chamfer=0.0):
    """Outline in (forward from the slew centre, height), extruded across x."""
    m.push(Matrix.Translation((0, SC, 0)) @ YZX)
    S.plate(m, ccw(outline_rz), x0, x1, slot, side=side, chamfer=chamfer)
    m.pop()


def P(r, z, x=BX):
    return Vector((x, SC + r, z))


def ram(m, a, b, rb, rr, frac=0.55):
    a, b = Vector(a), Vector(b)
    mid = a + (b - a) * frac
    m.cyl(a, mid, rb, C.YEL, segs=12)
    m.cyl(mid - (b - a).normalized() * 0.02, mid, rb * 1.12, C.YEL, segs=12)       # gland
    m.cyl(mid, b, rr, C.STAIN, segs=10)
    for p in (a, b):
        m.cyl(p - Vector((0.06, 0, 0)), p + Vector((0.06, 0, 0)), rb * 0.95, C.BLK, segs=10)


def track(m, sx):
    xc = sx * 0.925
    x0, x1 = xc - 0.225, xc + 0.225
    R, th = 0.32, 0.07
    yf, yr = SC + 1.13, SC - 1.13
    pts = []                                                     # (y, z, ny, nz) on the outer surface
    for i in range(8):
        pts.append((yr + (yf - yr) * i / 8, 0.0, 0.0, -1.0))
    for i in range(9):
        a = math.radians(-90 + 180 * i / 8)
        pts.append((yf + R * math.cos(a), R + R * math.sin(a), math.cos(a), math.sin(a)))
    for i in range(1, 8):
        pts.append((yf + (yr - yf) * i / 8, 2 * R, 0.0, 1.0))
    for i in range(9):
        a = math.radians(90 + 180 * i / 8)
        pts.append((yr + R * math.cos(a), R + R * math.sin(a), math.cos(a), math.sin(a)))
    pts = pts[:-1]
    rings = []
    for y, z, ny, nz in pts:
        o = (y, z)
        i = (y - ny * th, z - nz * th)
        rings.append([m._vert((x0, *o), True), m._vert((x1, *o), True), m._vert((x1, *i), True), m._vert((x0, *i), True)])
    n = len(rings)
    for k in range(n):
        a, b = rings[k], rings[(k + 1) % n]
        for q in range(4):
            r = (q + 1) % 4
            m.bm.faces.new((a[q], a[r], b[r], b[q])).material_index = m.slot(C.BLK)
    m.parts += 1
    # grouser shoes every 0.17 m along the loop
    seg = []
    for k in range(n):
        p0, p1 = pts[k], pts[(k + 1) % n]
        seg.append((p0, p1, math.hypot(p1[0] - p0[0], p1[1] - p0[1])))
    total = sum(s[2] for s in seg)
    count = int(total / 0.17)
    for c in range(count):
        d = c * total / count
        for p0, p1, L in seg:
            if d <= L:
                f = d / L
                y, z = p0[0] + (p1[0] - p0[0]) * f, p0[1] + (p1[1] - p0[1]) * f
                ny, nz = p0[2] + (p1[2] - p0[2]) * f, p0[3] + (p1[3] - p0[3]) * f
                nl = math.hypot(ny, nz)
                ny, nz = ny / nl, nz / nl
                t = Vector((0, -nz, ny))
                nn = Vector((0, ny, nz))
                M = Matrix(((1, t.x, nn.x, 0), (0, t.y, nn.y, y), (0, t.z, nn.z, z), (0, 0, 0, 1)))
                if M.to_3x3().determinant() < 0:
                    M = Matrix(((1, -t.x, nn.x, 0), (0, -t.y, nn.y, y), (0, -t.z, nn.z, z), (0, 0, 0, 1)))
                m.push(M)
                m.box((x0 - 0.005, -0.018, -0.004), (x1 + 0.005, 0.018, 0.028), C.MUD if z < 0.25 else C.BLK)
                m.pop()
                break
            d -= L
    # frame, rollers, idler, sprocket, final drive
    m.box((xc - 0.19, yr, 0.12), (xc + 0.19, yf, 0.5), C.BLK, bevel=0.01)
    for i in range(4):
        y = yr + 0.35 + (yf - yr - 0.7) * i / 3
        m.cyl((x0 + 0.02, y, 0.155), (x1 - 0.02, y, 0.155), 0.085, C.BLK, segs=10)
    m.cyl((x0 + 0.03, yf, R), (x1 - 0.03, yf, R), R - th - 0.004, C.BLK, segs=14)
    m.cyl((x0 + 0.03, yr, R), (x1 - 0.03, yr, R), R - th - 0.004, C.BLK, segs=10)
    inner = x0 if sx > 0 else x1
    m.cyl((inner, yr, R), (inner - sx * 0.13, yr, R), 0.2, C.BLK, segs=12)
    m.cyl((inner - sx * 0.13, yr, R), (inner - sx * 0.17, yr, R), 0.14, C.BLK, segs=12)

def blade(m):
    yb = 0.02
    front = [(0.02, 0.0), (0.0, 0.08), (-0.04, 0.2), (-0.04, 0.3), (0.0, 0.4), (0.02, 0.44)]
    back = [(y - 0.06, z) for y, z in reversed(front)]
    out = [(y + yb, z) for y, z in front + back]
    m.push(YZX)
    S.plate(m, ccw(out), -1.15, 1.15, C.YEL)
    m.pop()
    m.box((-1.15, yb - 0.05, 0.0), (1.15, yb + 0.03, 0.05), C.MUD)                    # cutting edge, muddy
    for sx in (-1, 1):
        m.box((sx * 1.15 - (0.04 if sx > 0 else 0), yb - 0.12, 0.02), (sx * 1.15 + (0.0 if sx > 0 else 0.04), yb + 0.02, 0.44), C.YEL)
        m.bar((sx * 0.7, yb - 0.05, 0.22), (sx * 0.7, SC + 0.65, 0.36), 0.12, 0.14, C.YEL, up=(1, 0, 0))
    ram(m, (0.0, SC + 0.75, 0.48), (0.0, yb - 0.08, 0.3), 0.055, 0.032)


def house(m):
    o = [(1.15, 0.0), (1.15, 0.85), (1.05, 0.95), (-1.05, 0.95), (-1.15, 0.85), (-1.15, 0.0)]
    for i in range(1, 12):
        a = math.radians(180 + 180 * i / 12)
        o.append((1.15 * math.cos(a), 1.15 * math.sin(a)))
    o = [(x, y + SC) for x, y in o]
    S.plate(m, ccw(o), 0.66, 1.42, C.YEL, chamfer=0.025)
    m.cyl((0, SC, 0.5), (0, SC, 0.66), 0.8, C.BLK, segs=20)                        # slew ring
    m.box((-0.7, SC - 0.6, 0.2), (0.7, SC + 0.6, 0.5), C.BLK)                       # car body
    hood = [(0.05, 0.25), (0.05, -1.04)]
    for i in range(10):
        a = math.radians(-87 + 82 * i / 9)
        hood.append((1.08 * math.cos(a), 1.08 * math.sin(a)))
    hood.append((1.08, 0.25))
    S.plate(m, ccw([(x, y + SC) for x, y in hood]), 1.42, 1.74, C.YEL, chamfer=0.035)
    for i in range(6):                                                              # bonnet vents
        y = SC - 0.75 + 0.14 * i
        m.box((0.3, y, 1.74), (0.9, y + 0.07, 1.75), C.PDARK)
    for i in range(5):                                                              # side grille
        z = 0.82 + 0.1 * i
        m.box((1.148, SC - 0.55, z), (1.16, SC + 0.25, z + 0.05), C.PDARK)
    m.cyl((0.78, SC - 0.25, 1.74), (0.78, SC - 0.25, 2.18), 0.042, C.BLK, segs=10)  # exhaust
    m.cyl((0.78, SC - 0.25, 2.18), (0.78, SC - 0.17, 2.24), 0.042, C.BLK, segs=10)
    m.box((0.35, SC + 0.3, 1.42), (1.12, SC + 0.93, 1.64), C.YEL, bevel=0.02)        # tank and toolbox
    m.box((0.95, SC + 0.4, 1.64), (1.02, SC + 0.47, 1.68), C.PDARK)                 # filler cap
    for x in (0.4, 1.05):                                                           # handrail on the bonnet
        m.cyl((x, SC - 0.6, 1.74), (x, SC - 0.6, 1.86), 0.014, C.YEL, segs=6)
    m.cyl((0.4, SC - 0.6, 1.86), (1.05, SC - 0.6, 1.86), 0.014, C.YEL, segs=6)
    m.box((-0.05, SC + 0.88, 0.62), (0.43, SC + 1.32, 1.36), C.YEL, bevel=0.02)     # swing bracket
    # counterweight lifting eyes
    for x in (-0.45, 0.45):
        m.cyl((x - 0.03, SC - 1.08, 1.47), (x + 0.03, SC - 1.08, 1.47), 0.045, C.YEL, segs=8)


def cab(m):
    x0, x1 = -1.12, -0.18
    y0, y1 = SC - 0.6, SC + 0.92
    zb, zt = 1.42, 2.68
    m.box((x0, y0, zb), (x1, y1, 1.56), C.YEL)
    p = 0.055
    for xa, ya in ((x0, y1 - p), (x1 - p, y1 - p), (x0, y0), (x1 - p, y0), (x0, SC + 0.12), (x1 - p, SC + 0.12)):
        m.box((xa, ya, 1.56), (xa + p, ya + p, zt), C.YEL)
    for (a0, a1) in (((x0, y0), (x1, y0 + p)), ((x0, y1 - p), (x1, y1)), ((x0, y0), (x0 + p, y1)), ((x1 - p, y0), (x1, y1))):
        m.box((a0[0], a0[1], zt - 0.06), (a1[0], a1[1], zt), C.YEL)
    m.box((x0 - 0.03, y0 - 0.04, zt), (x1 + 0.03, y1 + 0.05, zt + 0.07), C.YEL, bevel=0.015)   # roof
    g = 0.012
    m.box((x0 + p, y1 - 0.03 - g, 1.56), (x1 - p, y1 - 0.03, zt - 0.06), C.GLASS)               # front
    m.box((x0 + p, y0 + 0.02, 1.56), (x1 - p, y0 + 0.02 + g, zt - 0.06), C.GLASS)                # rear
    for xa in (x0 + 0.02, x1 - 0.02 - g):
        m.box((xa, y0 + p, 1.56), (xa + g, SC + 0.12, zt - 0.06), C.GLASS)
        m.box((xa, SC + 0.12 + p, 1.56), (xa + g, y1 - p, zt - 0.06), C.GLASS)
    # interior: seat, consoles, joysticks (seen dimly through the glass)
    m.box((-0.85, SC - 0.45, 1.56), (-0.45, SC - 0.05, 1.9), C.PDARK, bevel=0.02)
    m.box((-0.85, SC - 0.5, 1.9), (-0.45, SC - 0.38, 2.35), C.PDARK, bevel=0.02)
    for x in (-1.0, -0.3):
        m.box((x - 0.07, SC - 0.35, 1.56), (x + 0.07, SC + 0.15, 1.88), C.PDARK)
        m.cyl((x, SC, 1.88), (x, SC + 0.03, 2.05), 0.014, C.PDARK, segs=6)
    m.bar((-0.62, y1 - 0.06, 1.9), (-0.42, y1 - 0.06, 2.45), 0.02, 0.012, C.PDARK, up=(0, 1, 0))  # wiper
    m.box((x0 - 0.02, SC + 0.6, 1.95), (x0, SC + 0.72, 1.98), C.BLK)                   # door handle
    m.cyl((x0 + 0.03, y1 + 0.01, 1.7), (x0 + 0.03, y1 + 0.01, 2.4), 0.015, C.YEL, segs=6)  # grab handle
    m.cyl((x0 + 0.02, y1 - 0.03, 2.3), (-1.2, y1 + 0.12, 2.36), 0.01, C.BLK, segs=6)  # mirror
    m.box((-1.24, y1 + 0.1, 2.22), (-1.18, y1 + 0.14, 2.42), C.BLK)
    for x in (-0.95, -0.38):                                                          # work lamps (off)
        m.box((x - 0.06, y1 - 0.05, zt + 0.07), (x + 0.06, y1 + 0.03, zt + 0.15), C.BLK)
        m.box((x - 0.05, y1 + 0.03, zt + 0.08), (x + 0.05, y1 + 0.035, zt + 0.14), C.PDARK)
    for x in (-0.9, -0.4):                                                            # step
        pass
    m.box((-1.15, SC + 0.6, 0.8), (-1.12, SC + 0.85, 0.84), C.BLK)


def front_end(m):
    """Boom, stick, bucket, rams and hoses in the plane x = BX."""
    def sec(h, w):
        return [(-h / 2, -w / 2), (h / 2, -w / 2), (h / 2, w / 2), (-h / 2, w / 2)]
    B0, K, B1 = P(1.05, 1.15), P(1.95, 2.55), P(3.05, 2.45)
    S.sweep(m, [B0, K, B1], [sec(0.36, 0.3), sec(0.46, 0.32), sec(0.34, 0.28)], C.YEL, up=(1, 0, 0))
    for p in (B0, B1):
        m.cyl(p - Vector((0.2, 0, 0)), p + Vector((0.2, 0, 0)), 0.07, C.BLK, segs=10)
    T, S1 = P(2.95, 2.72), P(3.55, 0.62)
    S.sweep(m, [T, P(3.03, 2.45), S1], [sec(0.34, 0.22), sec(0.3, 0.22), sec(0.22, 0.2)], C.YEL, up=(1, 0, 0))
    bucket = [(3.42, 0.68), (3.28, 0.45), (3.27, 0.22), (3.36, 0.06), (3.55, 0.0), (4.0, 0.0), (3.97, 0.1),
              (3.80, 0.42), (3.62, 0.66)]
    side_plate(m, bucket, BX - 0.32, BX + 0.32, C.YEL, side=C.MUD)
    for sx in (-1, 1):
        side_plate(m, bucket[:1] + bucket[4:], BX + sx * 0.32, BX + sx * 0.34, C.YEL)
    m.cyl(S1 - Vector((0.26, 0, 0)), S1 + Vector((0.26, 0, 0)), 0.065, C.BLK, segs=10)
    for i in range(5):                                                                # teeth
        x = BX - 0.26 + 0.13 * i
        m.box((x - 0.03, SC + 3.96, 0.0), (x + 0.03, SC + 4.05, 0.05), C.MUD)
    ram(m, P(1.0, 0.85), P(1.62, 1.95), 0.07, 0.042, 0.6)                             # boom ram
    ram(m, P(1.6, 2.58), P(2.88, 2.78), 0.06, 0.038, 0.6)                             # arm ram
    ram(m, P(3.08, 2.6), P(3.45, 0.98), 0.055, 0.034, 0.55)                           # bucket ram
    m.bar(P(3.45, 0.98, BX - 0.08), P(3.62, 0.62, BX - 0.08), 0.08, 0.025, C.BLK, up=(1, 0, 0))
    m.bar(P(3.45, 0.98, BX + 0.08), P(3.62, 0.62, BX + 0.08), 0.08, 0.025, C.BLK, up=(1, 0, 0))
    m.bar(P(3.45, 0.98, BX), P(3.5, 0.82, BX), 0.06, 0.18, C.BLK, up=(1, 0, 0))
    circ = [(0.017 * math.cos(2 * math.pi * k / 8), 0.017 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
    for dx in (-0.07, 0.07):
        path = [P(0.95, 1.4, BX + dx), P(1.3, 1.75, BX + dx), P(1.95, 2.8, BX + dx), P(2.85, 2.68, BX + dx),
                P(3.0, 2.5, BX + dx)]
        S.sweep(m, path, circ, C.BLK, up=(1, 0, 0))


def excavator(p):
    m = geo.Model(f"SM_L1_{C.ZONE}_Excavator", "plant", footprint=((-1.25, -3.25, 0.0), (1.25, 3.25, 2.9)),
                  builder=f"{p['id']} size {p['size']}", role=f"{p['id']} {p['name']}")
    for sx in (-1, 1):
        track(m, sx)
    blade(m)
    house(m)
    cab(m)
    front_end(m)
    bmesh.ops.recalc_face_normals(m.bm, faces=list(m.bm.faces))
    m.front = Vector((0, 1, 0))
    return m