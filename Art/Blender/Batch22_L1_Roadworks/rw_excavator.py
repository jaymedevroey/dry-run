"""P44 excavator: a generic full-size (about 14 t) tracked excavator, no maker's name, posed as concept_01 shows it:
tracks on the JSON yaw, upper body slewed towards the trench, boom raised to about 4.8 m, stick reaching down, bucket
resting on the timber road plate P49 at the trench edge. Medium detail (seen from 5 to 25 m), at most 12 000 triangles.
The JSON box (2.5 x 2.9 x 6.5 m) was a grey-box placeholder; the integrator ruled that the image wins (round 5).

Model frame (Blender): x right, y forward (the tracks' front, level local +z), z up; pivot at the slew centre on the
ground (the JSON position). The upper body turns about +Z by the slew angle so its boom points at the plate.
"""

import math

import bmesh
from mathutils import Matrix, Vector

import rw_common as C
from drylib import geo
from drylib import shapes as S

BX = 0.02            # boom, stick and bucket centre line (x, slew frame)
YZX = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # local (u, v, w) -> world (w, u, v)
TRACK_L, TRACK_R, TRACK_TH = 3.6, 0.42, 0.09
GAUGE, SHOE = 1.9, 0.5


def ccw(outline):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]))
    return outline if a > 0 else list(reversed(outline))


def side_plate(m, outline_rz, x0, x1, slot, side=None, chamfer=0.0):
    """Outline in (forward from the slew centre, height), extruded across x (slew frame)."""
    m.push(YZX)
    S.plate(m, ccw(outline_rz), x0, x1, slot, side=side, chamfer=chamfer)
    m.pop()


def P(r, z, x=BX):
    return Vector((x, r, z))


def ram(m, a, b, rb, rr, frac=0.55):
    a, b = Vector(a), Vector(b)
    mid = a + (b - a) * frac
    m.cyl(a, mid, rb, C.YEL, segs=12)
    m.cyl(mid - (b - a).normalized() * 0.03, mid, rb * 1.12, C.YEL, segs=12)
    m.cyl(mid, b, rr, C.STAIN, segs=10)
    for p in (a, b):
        m.cyl(p - Vector((0.08, 0, 0)), p + Vector((0.08, 0, 0)), rb * 0.95, C.BLK, segs=10)


def track(m, sx):
    xc = sx * GAUGE / 2
    x0, x1 = xc - SHOE / 2, xc + SHOE / 2
    R, th = TRACK_R, TRACK_TH
    yf, yr = TRACK_L / 2 - R, -TRACK_L / 2 + R
    pts = []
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
    seg = []
    for k in range(n):
        p0, p1 = pts[k], pts[(k + 1) % n]
        seg.append((p0, p1, math.hypot(p1[0] - p0[0], p1[1] - p0[1])))
    total = sum(s[2] for s in seg)
    count = int(total / 0.2)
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
                m.box((x0 - 0.005, -0.02, -0.004), (x1 + 0.005, 0.02, 0.035), C.MUD if z < 0.3 else C.BLK)
                m.pop()
                break
            d -= L
    m.box((xc - 0.22, yr, 0.16), (xc + 0.22, yf, 0.66), C.BLK, bevel=0.012)
    for i in range(5):
        y = yr + 0.4 + (yf - yr - 0.8) * i / 4
        m.cyl((x0 + 0.03, y, 0.2), (x1 - 0.03, y, 0.2), 0.105, C.BLK, segs=10)
    for y in (yf - 0.6, yr + 0.6):                                                  # carrier rollers
        m.cyl((xc - 0.1, y, 2 * R - th - 0.07), (xc + 0.1, y, 2 * R - th - 0.07), 0.07, C.BLK, segs=8)
    m.cyl((x0 + 0.03, yf, R), (x1 - 0.03, yf, R), R - th - 0.004, C.BLK, segs=16)
    m.cyl((x0 + 0.03, yr, R), (x1 - 0.03, yr, R), R - th - 0.004, C.BLK, segs=12)
    inner = x0 if sx > 0 else x1
    m.cyl((inner, yr, R), (inner - sx * 0.16, yr, R), 0.26, C.BLK, segs=14)
    m.cyl((inner - sx * 0.16, yr, R), (inner - sx * 0.2, yr, R), 0.18, C.BLK, segs=12)
    m.cyl((x1 if sx > 0 else x0, yf, R), (x1 + sx * 0.03 if sx > 0 else x0 - 0.03, yf, R), 0.12, C.BLK, segs=10)

FRONT, TAIL, HW = 1.35, 1.25, 1.2    # short-radius tail: it stays inside the track width, clear of the fence     # upper body: front edge, tail swing radius, half width
DECK0, DECK1 = 0.98, 1.3              # deck slab on the slew ring


def house(m):
    yt = -math.sqrt(TAIL ** 2 - HW ** 2)
    o = [(HW, yt), (HW, FRONT - 0.1), (HW - 0.1, FRONT), (-HW + 0.1, FRONT), (-HW, FRONT - 0.1), (-HW, yt)]
    a0 = math.atan2(yt, -HW)
    a1 = math.atan2(yt, HW)
    for i in range(1, 12):
        a = a0 + (a1 - a0) * i / 12
        o.append((TAIL * math.cos(a), TAIL * math.sin(a)))
    S.plate(m, ccw(o), DECK0, DECK1, C.YEL, chamfer=0.03)
    # counterweight: a heavy rounded block filling the tail arc, standing to 2.3 m
    cw = [((TAIL - 0.03) * math.cos(math.radians(a)), (TAIL - 0.03) * math.sin(math.radians(a)) - 0.05)
          for a in range(190, 351, 10)]
    S.plate(m, ccw(cw), DECK1, 2.3, C.YEL, chamfer=0.06)
    m.box((0.0, -0.75, DECK1), (0.95, -0.15, 2.18), C.YEL, bevel=0.04)               # engine bay
    for i in range(7):                                                                # bonnet vents
        y = -0.7 + 0.08 * i
        m.box((0.15, y, 2.18), (0.85, y + 0.04, 2.19), C.PDARK)
    for i in range(6):                                                                # side grille, right
        z = 1.42 + 0.11 * i
        m.box((0.94, -0.65, z), (0.955, -0.25, z + 0.055), C.PDARK)
    m.box((0.3, -0.2, DECK1), (HW - 0.02, FRONT - 0.05, 2.05), C.YEL, bevel=0.03)   # tank and toolbox
    m.box((0.9, 0.2, 2.05), (1.0, 0.3, 2.1), C.PDARK)
    m.cyl((0.75, -0.4, 2.18), (0.75, -0.4, 2.7), 0.055, C.BLK, segs=10)               # exhaust
    m.cyl((0.75, -0.4, 2.7), (0.75, -0.3, 2.76), 0.055, C.BLK, segs=10)
    for x in (0.35, 1.15):                                                            # handrail on the right
        m.cyl((x, 0.9, 2.05), (x, 0.9, 2.35), 0.016, C.YEL, segs=6)
        m.cyl((x, -0.3, 2.18), (x, -0.3, 2.4), 0.016, C.YEL, segs=6)
    m.cyl((0.35, 0.9, 2.35), (1.15, 0.9, 2.35), 0.016, C.YEL, segs=6)
    m.cyl((1.15, -0.3, 2.4), (1.15, 0.9, 2.35), 0.016, C.YEL, segs=6)
    m.box((-0.27, FRONT - 0.35, 0.95), (0.31, FRONT + 0.12, 1.85), C.YEL, bevel=0.03)  # boom foot bracket
    m.box((HW - 0.02, -0.4, 1.1), (HW + 0.02, 0.4, 1.2), C.BLK)                         # step


def cab(m):
    x0, x1 = -HW + 0.02, -0.3
    y0, y1 = -0.18, FRONT - 0.02
    zb, zt = DECK1, 2.92
    p = 0.06
    for xa, ya in ((x0, y1 - p), (x1 - p, y1 - p), (x0, y0), (x1 - p, y0), (x0, 0.55), (x1 - p, 0.55)):
        m.box((xa, ya, zb), (xa + p, ya + p, zt), C.YEL)
    for (a0, a1) in (((x0, y0), (x1, y0 + p)), ((x0, y1 - p), (x1, y1)), ((x0, y0), (x0 + p, y1)), ((x1 - p, y0), (x1, y1))):
        m.box((a0[0], a0[1], zt - 0.07), (a1[0], a1[1], zt), C.YEL)
        m.box((a0[0], a0[1], zb), (a1[0], a1[1], zb + 0.12), C.YEL)
    m.box((x0 - 0.03, y0 - 0.05, zt), (x1 + 0.03, y1 + 0.06, zt + 0.08), C.YEL, bevel=0.02)     # roof
    m.box((x0 - 0.02, y0 + 0.05, zt + 0.08), (x1 + 0.02, y0 + 0.5, zt + 0.1), C.BLK)           # roof hatch frame
    g = 0.012
    m.box((x0 + p, y1 - 0.035 - g, zb + 0.12), (x1 - p, y1 - 0.035, zt - 0.07), C.GLASS)
    m.box((x0 + p, y0 + 0.025, zb + 0.12), (x1 - p, y0 + 0.025 + g, zt - 0.07), C.GLASS)
    for xa in (x0 + 0.025, x1 - 0.025 - g):
        m.box((xa, y0 + p, zb + 0.12), (xa + g, 0.55, zt - 0.07), C.GLASS)
        m.box((xa, 0.55 + p, zb + 0.12), (xa + g, y1 - p, zt - 0.07), C.GLASS)
    m.box((-0.95, -0.05, zb + 0.12), (-0.5, 0.4, 1.75), C.PDARK, bevel=0.02)                   # seat
    m.box((-0.95, -0.12, 1.75), (-0.5, 0.0, 2.3), C.PDARK, bevel=0.02)
    for x in (-1.08, -0.42):
        m.box((x - 0.07, 0.0, zb + 0.12), (x + 0.07, 0.5, 1.72), C.PDARK)
        m.cyl((x, 0.35, 1.72), (x, 0.38, 1.9), 0.016, C.PDARK, segs=6)
    m.bar((-0.85, y1 - 0.07, 1.8), (-0.6, y1 - 0.07, 2.5), 0.025, 0.012, C.PDARK, up=(0, 1, 0))  # wiper
    m.box((x0 - 0.025, 0.85, 1.85), (x0, 0.98, 1.88), C.BLK)                                    # door handle
    m.cyl((x0 + 0.03, y1 + 0.01, 1.5), (x0 + 0.03, y1 + 0.01, 2.4), 0.017, C.YEL, segs=6)
    m.cyl((x0 + 0.02, y1 - 0.03, 2.4), (x0 - 0.12, y1 + 0.15, 2.46), 0.012, C.BLK, segs=6)     # mirror
    m.box((x0 - 0.16, y1 + 0.13, 2.3), (x0 - 0.09, y1 + 0.17, 2.52), C.BLK)
    for x in (-1.0, -0.45):                                                                    # work lamps (off)
        m.box((x - 0.07, y1 - 0.06, zt + 0.08), (x + 0.07, y1 + 0.03, zt + 0.17), C.BLK)
        m.box((x - 0.06, y1 + 0.03, zt + 0.09), (x + 0.06, y1 + 0.036, zt + 0.16), C.PDARK)

def front_end(m, reach, rest):
    """Boom raised to about 4.8 m, stick hanging down, bucket on the plate: reach = bucket centre from the slew
    centre, rest = height of the plate top in the model frame."""
    d = reach - 4.25

    def sec(h, w):
        return [(-h / 2, -w / 2), (h / 2, -w / 2), (h / 2, w / 2), (-h / 2, w / 2)]

    B0, K, B1 = P(1.1, 1.55), P(2.55 + d / 2, 4.42), P(3.84 + d, 4.05)
    S.sweep(m, [B0, P(1.75, 3.2), K, B1], [sec(0.55, 0.46), sec(0.66, 0.48), sec(0.7, 0.5), sec(0.5, 0.42)], C.YEL,
            up=(1, 0, 0))
    for p in (B0, B1):
        m.cyl(p - Vector((0.3, 0, 0)), p + Vector((0.3, 0, 0)), 0.09, C.BLK, segs=12)
    T, S1 = P(3.72 + d, 4.6), P(4.24 + d, 1.4 + rest)
    S.sweep(m, [T, P(3.84 + d, 4.05), S1], [sec(0.52, 0.36), sec(0.48, 0.36), sec(0.32, 0.32)], C.YEL, up=(1, 0, 0))
    b = [(4.05, 1.45), (3.8, 1.02), (3.78, 0.55), (3.95, 0.12), (4.25, 0.0), (4.68, 0.0), (4.72, 0.22), (4.66, 0.75),
         (4.5, 1.28)]
    bucket = [(r + d, z + rest) for r, z in b]
    side_plate(m, bucket, BX - 0.5, BX + 0.5, C.YEL, side=C.MUD)
    for sx in (-1, 1):
        side_plate(m, bucket[:1] + bucket[4:], BX + sx * 0.5 - (0.0 if sx > 0 else 0.025), BX + sx * 0.5 + (0.025 if sx > 0 else 0.0), C.YEL)
    m.cyl(S1 - Vector((0.42, 0, 0)), S1 + Vector((0.42, 0, 0)), 0.08, C.BLK, segs=12)
    for i in range(6):                                                                # teeth
        x = BX - 0.42 + 0.168 * i
        m.box((x - 0.04, 4.64 + d, rest), (x + 0.04, 4.8 + d, rest + 0.07), C.MUD)
    for sx in (-1, 1):
        ram(m, P(0.95, 1.2, sx * 0.3), P(2.0, 3.35, sx * 0.3), 0.085, 0.05, 0.6)     # boom rams
    ram(m, P(2.05, 4.68), P(3.62 + d, 4.82), 0.08, 0.05, 0.6)                          # arm ram
    ram(m, P(3.98 + d, 4.42), P(4.42 + d, 1.95 + rest), 0.07, 0.042, 0.55)            # bucket ram
    L = P(4.42 + d, 1.95 + rest)
    for dx in (-0.12, 0.12):
        m.bar(L + Vector((dx, 0, 0)), P(4.42 + d, 1.28 + rest, BX + dx), 0.1, 0.03, C.BLK, up=(1, 0, 0))
        m.bar(L + Vector((dx, 0, 0)), P(4.18 + d, 1.62 + rest, BX + dx), 0.09, 0.03, C.BLK, up=(1, 0, 0))
    circ = [(0.022 * math.cos(2 * math.pi * k / 8), 0.022 * math.sin(2 * math.pi * k / 8)) for k in range(8)]
    for dx in (-0.1, 0.1):
        path = [P(0.9, 1.7, BX + dx), P(1.45, 2.85, BX + dx), P(2.55 + d / 2, 4.8, BX + dx), P(3.6 + d, 4.62, BX + dx),
                P(3.9 + d, 4.3, BX + dx)]
        S.sweep(m, path, circ, C.BLK, up=(1, 0, 0))


def bucket_point(slew, reach):
    """Level (x, z) of the bucket centre for a slew (Blender degrees) and reach."""
    a = math.radians(slew)
    lx, lz = -math.sin(a) * reach, math.cos(a) * reach
    return C.local_to_world(C.EXC["pos"], C.EXC["yaw"], lx, lz)


def rest_height(x, z):
    """Height the bucket rests on, in the model frame: the plate top where the 1 m bucket overlaps P49, else ground."""
    pl = C.PLATE
    lx, lz = C.world_to_local(pl["pos"], pl["yaw"], x, z)
    top = pl["pos"][1] + pl["size"][1] if abs(lx) < 0.4 + 0.45 and abs(lz) < 0.7 + 0.3 else C.height(x, z)
    return top - C.EXC["pos"][1]


def clearance(m):
    """Distance of the machine below 2.3 m from the terrace fence line (level metres)."""
    tj = C.terrace_joints()
    e = C.EXC
    M = Matrix.Translation(C.to_b(e["pos"])) @ Matrix.Rotation(-math.radians(e["yaw"]), 4, "Z")
    best = 9.0
    for v in m.bm.verts:
        if v.co.z < 2.3:
            w = M @ v.co
            best = min(best, min(C._seg_dist(w.x, w.y, a, b) for a, b in zip(tj, tj[1:])))
    return best


TARGET = (-3.0, 32.3)   # bucket just past the trench's north end wall, as the image has it beside the trench


def build(p, slew, reach):
    m = geo.Model(f"SM_L1_{C.ZONE}_Excavator", "plant", footprint=None,
                  builder=f"{p['id']} JSON box {p['size']} (grey-box placeholder; image wins, round 5)",
                  role=f"{p['id']} {p['name']}")
    for sx in (-1, 1):
        track(m, sx)
    m.box((-0.85, -0.85, 0.3), (0.85, 0.85, 0.82), C.BLK)                            # car body
    m.cyl((0, 0, 0.82), (0, 0, DECK0), 1.0, C.BLK, segs=24)                           # slew ring
    m.push(Matrix.Rotation(math.radians(slew), 4, "Z"))
    house(m)
    cab(m)
    rest = rest_height(*bucket_point(slew, reach))
    front_end(m, reach, rest)
    m.pop()
    return m, rest


def excavator(p):
    """Slew the upper body so the bucket rests by the trench's north end (TARGET), as far as the terrace fence allows."""
    e, pl = C.EXC, C.PLATE
    lx, lz = C.world_to_local(e["pos"], e["yaw"], *TARGET)
    target, reach = math.degrees(math.atan2(-lx, lz)), math.hypot(lx, lz)
    slew = target
    while True:
        m, rest = build(p, slew, reach)
        gap = clearance(m)
        if gap >= 0.12 or abs(slew) < 0.01:
            break
        m.bm.free()
        slew = slew + 1.0 if slew < 0 else slew - 1.0
        if abs(slew) < 1.0:
            slew = 0.0
    bx, bz = bucket_point(slew, reach)
    m.notes.append(f"slew {slew:.1f} deg (Blender, about +Z; target bearing needs {target:.1f}); bucket centre at level "
                   f"({bx:.2f}, {bz:.2f}), reach {reach:.2f} m, resting {rest:.2f} m above the track base; "
                   f"clearance to the terrace fence line {gap:.2f} m")
    bmesh.ops.recalc_face_normals(m.bm, faces=list(m.bm.faces))
    m.front = Vector((0, 1, 0))
    return m