"""Batch08: the loot bag (a 95 L duffel holdall) as folded, open and full.

Body: a U-shaped tub (both sides, the bottom and the end panels) and two top flaps that meet at the coil zip. The
flaps are the bag's mouth: each turns on a straight hinge along its shoulder seam (the piping), so the mouth opens by
rotating the flaps out over the sides. Section: a superellipse (n = 3) 400 x 400 mm; ends rounded over 70 mm.
"""

import math

from mathutils import Matrix, Vector, noise

from common import (FN, NW, PD, RG, S, TS, TSD, Tool, rot)

L, W, H = 0.711, 0.388, 0.400        # duffel L class: 71.1 x 40.6 x 40.6 cm, 95 L (W is net of the side bulges)
RE = 0.070
NSE = 3.0
PHI_R, PHI_L = 40.0, 140.0           # shoulder seams (hinges) of the right and left flap


def _se(phi, a, b):
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    return (a * math.copysign(abs(c) ** (2 / NSE), c), b * math.copysign(abs(s) ** (2 / NSE), s))


def rows():
    """(y, s) along the bag: rounded ends (quarter circle in 6 steps), 10 rows between."""
    out = []
    a = L / 2 - RE
    for i in range(6, 0, -1):
        ps = math.radians(90 * i / 6)
        out.append((-(a + RE * math.sin(ps)), max(0.004, math.cos(ps))))
    for i in range(11):
        out.append((-a + 2 * a * i / 10, 1.0))
    for i in range(1, 7):
        ps = math.radians(90 * i / 6)
        out.append((a + RE * math.sin(ps), max(0.004, math.cos(ps))))
    return out


class Shape:
    def __init__(self, state):
        self.state = state
        self.h = H if state == "full" else 0.355
        self.a = W / 2 * (1.0 if state == "full" else 0.97)

    def point(self, phi, y, s):
        hc = self.h / 2
        x, z = _se(phi, self.a * s, hc * s)
        z += hc
        p = Vector((x, y, z))
        n = Vector((x, 0, z - hc))
        n = n.normalized() if n.length > 1e-6 else Vector((0, math.copysign(1, y), 0))
        q = Vector((x * 7, y * 7, z * 7))
        if self.state == "full":
            d = 0.010 * noise.noise(q) + 0.006 * noise.noise(q * 2.3 + Vector((3, 1, 2)))
            for (pp, yy, amp) in ((205, -0.16, 0.012), (330, 0.14, 0.010), (25, -0.05, 0.008), (160, 0.20, 0.009)):
                dp = (phi - pp + 180) % 360 - 180
                d += amp * math.exp(-(dp / 22) ** 2 - ((y - yy) / 0.07) ** 2)
            # the top settles between the handles
            if 60 < phi < 120:
                d -= 0.012 * math.exp(-((phi - 90) / 18) ** 2) * (1 - (2 * y / L) ** 2)
        else:
            d = 0.008 * noise.noise(q * 1.3) + 0.004 * noise.noise(q * 3.1 + Vector((1, 5, 2)))
            # slack: the sides fold in a little under their own weight, creases near the ends
            if 0 < (phi % 360) < 180:
                d -= 0.018 * math.sin(math.radians(phi % 360)) * s
        crease = 0.0025 * math.sin(math.radians(phi) * 9 + y * 30) * max(0.0, (abs(y) - (L / 2 - RE - 0.05)) / 0.12)
        # horizontal wrinkles on the side panels, broken up by noise (stronger on the slack bag)
        side = abs(math.cos(math.radians(phi)))
        amp = 0.0040 if self.state == "full" else 0.0055
        crease += amp * side * math.sin(z * 55 + 3.0 * noise.noise(q * 0.8 + Vector((7, 3, 1)))) * \
            (0.5 + 0.5 * noise.noise(q * 0.5 + Vector((2, 9, 4))))
        p += n * (d + crease) * s
        p.z = max(p.z, 0.0)
        return p


def _grid(shape, phis, rws):
    return [[shape.point(ph, y, s) for ph in phis] for (y, s) in rws]


def bag(state):
    ref = [
        dict(what="length x width x height (full)", ref_m=(0.711, 0.406, 0.406), source="The North Face Base Camp "
             "Duffel L page: 40.64 x 71.12 x 40.64 cm, 95 L, 1000D body, 840D ballistic base; no brand on the model",
             key="size", estimate=False),
        dict(what="volume against the whole L1 take", ref_m=0.0795, source="GDD 13.13 #17: the full take of 55,000 is "
             "one bag. Builder loot boxes: 3 trays, gold bar case, 2 watch boxes, cash box = 79.5 L (requirement: bag volume >= "
             "take)", key="volume", check="min"),
    ]
    names = {"folded": "SM_Gear_Bag_Folded", "open": "SM_Gear_Bag_Open", "full": "SM_Gear_Bag_Full"}
    t = Tool(names[state], "Bag" + state.title(), f"Loot bag, {state}: 95 L duffel holdall in coated 1000D nylon, coil "
             "zip mouth, two webbing carry handles with a grip wrap, shoulder strap on D-rings. Encumbrance: one bag "
             "(speed x 0.88, stride + 1.5 m) holds the whole L1 take (GDD 8, 13.13 #17)", ref)
    if state == "folded":
        return folded(t)
    sh = Shape(state)
    rws = rows()
    nu = 26
    # decreasing angles: (d phi) x (d y) then points out of the bag, as shapes.shell expects
    tub_phis = [360 + PHI_R - (360 + PHI_R - PHI_L) * i / (nu - 1) for i in range(nu)]
    body = t.part("Body", note="tub: sides, base and end panels, 2 mm coated nylon")
    grid = _grid(sh, tub_phis, rws)
    BOOT = 0.075            # ballistic base panel ('boot') up to 75 mm, piped where it meets the body
    S.shell(body, grid, 0.002, FN, slot_fn=lambda i, k: NW if (grid[i][k].z + grid[i + 1][(k + 1) % nu].z) / 2 < BOOT else FN)
    for sx_ in (1, -1):
        path = []
        for (yy, ss) in rws:
            if ss < 0.55:
                continue
            best = min(range(0, 181, 2), key=lambda a: abs(sh.point(270 + sx_ * a * 0.5, yy, ss).z - BOOT))
            path.append(tuple(sh.point(270 + sx_ * best * 0.5, yy, ss) + Vector((sx_ * 0.0008, 0, 0))))
        S.sweep(body, path, S.circle(0.0028, 5), NW, up=(0, 0, 1))
    # piping along the shoulder seams and round both end panels
    seam_rows = [r for r in rws if r[1] > 0.3]
    for ph in (PHI_R, PHI_L):
        path = [tuple(sh.point(ph, y, s) + Vector((0, 0, 0.0005))) for (y, s) in seam_rows]
        S.sweep(body, path, S.circle(0.0030, 5), NW, up=(0, 0, 1))
    for end in (0, 1):
        y, s = rws[2] if end == 0 else rws[-3]
        path = [tuple(sh.point(ph, y, s)) for ph in tub_phis[::2]]
        S.sweep(body, path, S.circle(0.0028, 5), NW, up=(0, 1, 0))
    # handles: sewn bands on the sides and loops over the top
    hy = 0.130
    for sx in (1, -1):
        ph0, ph1 = (-35.0, 28.0) if sx > 0 else (215.0, 152.0)
        for y in (-hy, hy):
            row = min(rws, key=lambda r: abs(r[0] - y))
            pts, ups = [], []
            for i in range(9):
                ph = ph0 + (ph1 - ph0) * i / 8
                p = sh.point(ph, y, 1.0)
                c = Vector((0, y, sh.h / 2))
                n = (p - c)
                n.y = 0
                n.normalize()
                pts.append(tuple(p + n * 0.0012))
                ups.append(tuple(n))
            S.sweep(body, pts, S.rect(0.038, 0.0024, 0, 0), NW, up=ups)
        apex_z = (sh.point(90, 0, 1).z + 0.040) if state == "full" else 0.12
        ax = sx * (0.055 if state == "full" else 0.212)
        start = Vector(sh.point(ph1, -hy, 1.0))
        endp = Vector(sh.point(ph1, hy, 1.0))
        loop = []
        for i in range(17):
            f = i / 16
            yv = -hy + 2 * hy * f
            lift = math.sin(math.pi * f)
            if state == "full":
                xv = start.x + (ax - start.x) * min(1.0, lift * 1.6)
                zv = start.z + (apex_z - start.z) * min(1.0, lift * 1.6)
                zv = max(zv, sh.point(90 - sx * 25 * (1 - abs(2 * f - 1)), yv, 1.0).z + 0.012)
                loop.append((xv, yv, zv))
            else:
                # open: the loop has fallen down the side and lies on it
                ph = ph1 - sx * 62.0 * min(1.0, lift * 1.4)
                p = sh.point(ph, yv, 1.0)
                nrm = Vector((p.x, 0, p.z - sh.h / 2)).normalized()
                loop.append(tuple(p + nrm * 0.0055))
        up = (sx, 0, 0) if state == "open" else (sx * 0.3, 0, 1)
        S.sweep(body, loop, S.rect(0.038, 0.0028), NW, up=up)
        wrap = [loop[i] for i in range(5, 12)]
        S.sweep(body, wrap, S.rounded_rect(0.048, 0.012, 0.005, seg=2), NW, up=up)
    # D-rings on the end panels with their webbing tabs
    for sy in (-1, 1):
        p = Vector((0, sy * (L / 2 - 0.006), sh.h * 0.62))
        tab = [tuple(p + Vector((0, -sy * 0.002, -0.030))), tuple(p + Vector((0, sy * 0.002, 0.0))),
               tuple(p + Vector((0, sy * 0.012, 0.012)))]
        S.sweep(body, tab, S.rect(0.0022, 0.026), NW, up=(1, 0, 0))
        ring = [tuple(p + Vector((0.016 * math.cos(math.radians(a)), sy * (0.014 + 0.012 * max(0, math.sin(math.radians(a)))),
                                  0.012))) for a in range(0, 361, 30)]
        S.sweep(body, ring, S.circle(0.0024, 6), TS, up=(0, 0, 1))
        t.empty(f"Strap_Ring_{'Back' if sy < 0 else 'Front'}", tuple(p + Vector((0, sy * 0.02, 0.012))), note="D-ring")
    # mouth: two flaps on hinges along the shoulder seams
    fp = 8
    for side, (a0, a1, hinge_phi, axis) in (("Right", (PHI_R, 90.0, PHI_R, (0, 1, 0))), ("Left", (90.0, PHI_L, PHI_L, (0, -1, 0)))):
        hp = sh.point(hinge_phi, 0.0, 1.0)
        ang = 0.0 if state == "full" else 212.0
        flap = t.part(f"Flap_{side}", loc=(hp.x, 0.0, hp.z), rot3=Matrix.Rotation(math.radians(ang), 3, Vector(axis)),
                      motion=dict(kind="rotate", axis=axis, travel_deg=[0, 212], note="mouth: 0 closed at the zip (full), "
                                  "212 folded out down the side (open)"))
        flap.push(Matrix.Translation((-hp.x, 0.0, -hp.z)))      # authored closed, about its hinge
        phis = [a1 - (a1 - a0) * i / (fp - 1) for i in range(fp)]
        closed = Shape("full") if state == "full" else Shape("open")
        frows = rws if state == "full" else [r for r in rws if r[1] >= 0.45]     # open: the zip's end runs stay on the body
        grid = _grid(closed, phis, frows)
        if state == "open":       # a slack flap: let its free edge droop when it lies open
            for i, row in enumerate(grid):
                for k, p in enumerate(row):
                    f = 1 - k / (fp - 1) if side == "Right" else k / (fp - 1)
                    row[k] = p + Vector((0, 0, 0.022 * f * f))
        S.shell(flap, grid, 0.002, FN)
        # coil zip tape and teeth along the free edge
        edge = [row[0] if side == "Right" else row[-1] for row in grid]
        inner = [row[1] if side == "Right" else row[-2] for row in grid]
        path = []
        for (y, s), p, q in zip(frows, edge, inner):
            if s < 0.25:
                continue
            d = (q - p).normalized()
            path.append(tuple(p + d * 0.004 + Vector((0, 0, 0.0012))))
        secs = [[(x * (1.0 if i % 2 == 0 else 0.7), yy) for x, yy in S.rect(0.0032, 0.010)] for i in range(len(path))]
        S.sweep(flap, path, secs, PD, up=(0, 0, 1))
        flap.pop()
        if side == "Right":
            right_flap, right_path = flap, path
    # zip sliders: meeting in the middle when closed, parked at the ends when open
    if state == "full":
        spots = [Vector((0.0, yy, sh.point(90, yy, 1.0).z + 0.006)) for yy in (-0.022, 0.022)]
    else:
        hpr = sh.point(PHI_R, 0.0, 1.0)
        spots = [right_flap.root_matrix @ (Vector(right_path[i]) - Vector((hpr.x, 0.0, hpr.z))) for i in (0, -1)]
    for k, spot in enumerate(spots):
        sl = t.part(f"Zip_Slider_{k + 1}", loc=tuple(spot),
                    motion=dict(kind="path", travel_m=[0.0, 0.62], note="double slider along the zip: together at the "
                                "middle = closed (full); at the ends = open"))
        sgn = -1 if k == 0 else 1
        sl.box((-0.009, -0.016, -0.004), (0.009, 0.016, 0.005), TSD, bevel=0.002)
        y0, y1 = sorted((sgn * 0.010, sgn * 0.034))
        sl.box((-0.003, y0, 0.003), (0.003, y1, 0.006), TSD, bevel=0.001)
        y0, y1 = sorted((sgn * 0.032, sgn * 0.062))
        sl.box((-0.0045, y0, 0.002), (0.0045, y1, 0.009), RG, bevel=0.003)
    # shoulder strap: over the top of the full bag, lying beside the open bag
    if state == "full":
        # lying on the bag: from one D-ring up over the end, along the top beside the zip, down to the other
        sp = [(0.0, -L / 2 - 0.016, sh.h * 0.62 + 0.012)]
        for (yy, ss) in rws:
            if ss < 0.35:
                continue
            ph = 112 + 6 * math.sin(yy * 9)
            p = sh.point(ph, yy, ss)
            nrm = Vector((p.x, 0, p.z - sh.h / 2)).normalized()
            sp.append(tuple(p + nrm * 0.0035))
        sp.append((0.0, L / 2 + 0.016, sh.h * 0.62 + 0.012))
    else:
        sp = [(W / 2 + 0.10 + 0.05 * math.sin(i / 24 * 7), -0.42 + 0.84 * i / 24, 0.0015) for i in range(25)]
    if state == "full":
        ups = []
        for p in sp:
            v = Vector((p[0], 0, p[2] - sh.h / 2))
            ups.append(tuple(v.normalized()) if v.length > 0.05 else (0, 0, 1))
        S.sweep(body, sp, S.rect(0.038, 0.0024), NW, up=ups)
    else:
        S.sweep(body, sp, S.rect(0.038, 0.0024), NW, up=(0, 0, 1))
    pad = sp[len(sp) // 2 - 3:len(sp) // 2 + 4]
    if state == "full":
        S.sweep(body, pad, S.rounded_rect(0.070, 0.012, 0.005, seg=2), NW, up=ups[len(sp) // 2 - 3:len(sp) // 2 + 4])
    else:
        S.sweep(body, pad, S.rounded_rect(0.070, 0.012, 0.005, seg=2), NW, up=(0, 0, 1))
    for end in (sp[0], sp[-1]):
        e = Vector(end)
        S.lathe(body, S.chamfered_cyl(0.007, 0.0, 0.040, 0.002), TSD, segs=10,
                at=S.axis_frame(tuple(e), tuple(e + Vector((0, math.copysign(1, -e.y), 0)))))
    t.empty("Grip_R", tuple(Vector((0.0, 0.0, sh.point(90, 0, 1).z + 0.045)) if state == "full" else
                           Vector((0.212, 0.0, 0.12))), note="the two handles held together at the grip wrap")
    t.empty("Use_Point", (0.0, 0.0, sh.point(90, 0, 1).z), note="mouth centre: where loot goes in")
    t.shape = sh
    t.rows = rws
    t.front = Vector((0.9, -1, 0))
    return t


def folded(t):
    """The empty bag folded in three and rolled flat, strapped with its shoulder strap; the handles on top."""
    body = t.part("Body", note="bag folded into a 360 x 270 x 70 mm pack")
    Lf, Wf, Hf = 0.360, 0.270, 0.070
    rws = [(-Lf / 2, 0.70), (-Lf / 2 + 0.006, 0.92)]
    for i in range(1, 15):
        rws.append((-Lf / 2 + 0.012 + (Lf - 0.024) * i / 15, 1.0))
    rws += [(Lf / 2 - 0.006, 0.92), (Lf / 2, 0.70)]
    nu = 24

    def point(i, k):
        y, s = rws[i]
        ph = -360.0 * k / nu
        x, z = _se(ph, Wf / 2 * (0.9 + 0.1 * s), Hf / 2 * s)
        q = Vector((x * 9, y * 9, 0))
        z += Hf / 2 + 0.004 * noise.noise(q)
        x += 0.004 * noise.noise(q + Vector((4, 2, 0)))
        if abs(x) < Wf * 0.18 and z > Hf * 0.6:                 # fold line across the top
            z -= 0.004 * math.cos(x / (Wf * 0.18) * math.pi / 2)
        return Vector((x, y, max(0.0, z)))

    S.tube(body, point, nu, len(rws), FN)
    # the top fold: one more layer of the bag folded over, a little shorter and narrower
    def point2(i, k):
        p = point(i, k)
        return Vector((p.x * 0.86, p.y * 0.92, Hf - 0.010 + p.z * (0.022 / Hf)))
    S.tube(body, point2, nu, len(rws), FN)
    for yy in (-0.10, 0.10):                                   # shoulder strap wrapped twice round
        ring = []
        for k in range(nu + 1):
            p = point(min(range(len(rws)), key=lambda i: abs(rws[i][0] - yy)), k % nu)
            c = Vector((0, p.y, Hf / 2))
            n = (p - c)
            n.y = 0
            n.normalize()
            if p.z > Hf * 0.75 and abs(p.x) < Wf * 0.43:
                p = Vector((p.x, p.y, max(p.z, Hf + 0.012 + 0.0005)))
            ring.append(tuple(Vector((p.x, yy, p.z)) + n * 0.0016))
        S.sweep(body, ring, S.rect(0.0024, 0.038), NW, up=(0, 1, 0))
    tz = Hf + 0.012 + 0.0025
    body.box((-0.026, -0.112, tz), (0.026, -0.088, tz + 0.007), TSD, bevel=0.0015)      # strap buckle
    for sx in (-1, 1):
        top = Hf + 0.012 + 0.0040
        hp = [(sx * 0.075, -0.15, top - 0.001), (sx * 0.06, -0.08, top), (sx * 0.05, 0.0, top + 0.0015),
              (sx * 0.06, 0.08, top), (sx * 0.075, 0.15, top - 0.001)]
        S.sweep(body, hp, S.rect(0.038, 0.0028), NW, up=(0, 0, 1))
    t.empty("Grip_R", (0.0, 0.0, Hf), note="the pack in one hand")
    t.empty("Use_Point", (0.0, 0.0, Hf), note="none: unfold to use")
    t.front = Vector((0.9, -1, 0))
    t.checks["folded"] = (Wf, Lf, Hf)
    return t


def shape_size(sh):
    """Length, width, height of the bag body itself (the shape, without handles, strap or D-rings)."""
    pts = [sh.point(ph, y, s) for (y, s) in rows() for ph in range(0, 360, 5)]
    return (round(max(p.y for p in pts) - min(p.y for p in pts), 4), round(max(p.x for p in pts) - min(p.x for p in pts), 4),
            round(max(p.z for p in pts) - min(p.z for p in pts), 4))


def bag_volume(t):
    """Inside volume of the closed bag shape (shoelace area per row, trapezoids along y)."""
    sh = Shape("full")
    vals = []
    for y, s in t.rows:
        pts = [sh.point(ph, y, s) for ph in range(0, 360, 6)]
        a = 0.0
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            a += p.x * q.z - q.x * p.z
        vals.append((y, abs(a) / 2))
    v = 0.0
    for (y0, a0), (y1, a1) in zip(vals, vals[1:]):
        v += (a0 + a1) / 2 * (y1 - y0)
    return v
