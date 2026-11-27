"""Batch08: the loot bag (a 95 L duffel holdall) as folded, open and full.

Body: a U-shaped tub (both sides, the bottom and the end panels) and two top flaps that meet at the coil zip. The
flaps are the bag's mouth: each turns on a straight hinge along its shoulder seam (the piping), so the mouth opens by
rotating the flaps out over the sides. Section: a superellipse (n = 3) 400 x 400 mm; ends rounded over 70 mm.

Round 2: one pattern on all three states. Every state carries the same parts: the top coil zip with its double
slider and pulls, two 38 mm webbing handles sewn (box-X) to a webbing harness that runs down both sides and under the
base, the grip wrap, end panels with D-rings on webbing tabs, the darker ballistic base panel, piping on the panel
seams, the lighter lining, the shoulder strap with snap hooks. The folded state is that bag folded in thirds and
strapped once round with its own shoulder strap.
"""

import math

from mathutils import Matrix, Vector, noise

import common as C
from common import (FB, FL, FN, NW, PD, PW, RG, S, TS, TSD, Tool, rot)

L, W, H = 0.711, 0.388, 0.400        # duffel L class: 71.1 x 40.6 x 40.6 cm, 95 L (W is net of the side bulges)
RE = 0.070
NSE = 3.0
PHI_R, PHI_L = 40.0, 140.0           # shoulder seams (hinges) of the right and left flap


def _se(phi, a, b):
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    return (a * math.copysign(abs(c) ** (2 / NSE), c), b * math.copysign(abs(s) ** (2 / NSE), s))


def rows():
    """(y, s) along the bag: rounded ends (quarter circle in 5 steps), 8 rows between."""
    out = []
    a = L / 2 - RE
    for i in range(5, 0, -1):
        ps = math.radians(90 * i / 5)
        out.append((-(a + RE * math.sin(ps)), max(0.004, math.cos(ps))))
    for i in range(9):
        out.append((-a + 2 * a * i / 8, 1.0))
    for i in range(1, 6):
        ps = math.radians(90 * i / 5)
        out.append((a + RE * math.sin(ps), max(0.004, math.cos(ps))))
    return out


class Shape:
    # box corners of the full load pressing through the shell: (phi, y, amplitude, radius)
    # (on tub and flap grid vertices, so each reads as a corner: a peak falling to the neighbouring vertices)
    CORNERS = ((325.71, 0.1428, 0.018, 0.070), (350.48, -0.1428, 0.015, 0.070), (214.29, -0.0714, 0.018, 0.070),
               (189.52, 0.1428, 0.014, 0.070), (68.57, 0.0714, 0.014, 0.060))

    def __init__(self, state):
        self.state = state
        self.h = H if state == "full" else 0.355
        self.a = W / 2 * (1.0 if state == "full" else 0.97)

    def point(self, phi, y, s, calm=1.0):
        """calm 0..1 scales the noise and the creases (0 near bound edges: they stay straight and clean)."""
        hc = self.h / 2
        x, z = _se(phi, self.a * s, hc * s)
        z += hc
        p = Vector((x, y, z))
        n = Vector((x, 0, z - hc))
        n = n.normalized() if n.length > 1e-6 else Vector((0, math.copysign(1, y), 0))
        q = Vector((x * 7, y * 7, z * 7))
        calm = calm * (1.0 - 0.8 * max(0.0, -math.sin(math.radians(phi))))     # the base stands flat
        if self.state == "full":
            d = calm * (0.007 * noise.noise(q) + 0.004 * noise.noise(q * 2.3 + Vector((3, 1, 2))))
            for (pp, yy, amp, rad) in self.CORNERS:
                dp = math.radians((phi - pp + 180) % 360 - 180) * 0.2
                dist = math.hypot(dp, y - yy)
                d += amp * max(0.0, 1.0 - dist / rad) ** 1.6
            if 60 < phi < 120:                          # the top settles between the handles
                d -= 0.010 * math.exp(-((phi - 90) / 18) ** 2) * (1 - (2 * y / L) ** 2)
        else:
            d = calm * (0.006 * noise.noise(q * 1.3) + 0.003 * noise.noise(q * 3.1 + Vector((1, 5, 2))))
            if 0 < (phi % 360) < 180:
                d -= 0.018 * math.sin(math.radians(phi % 360)) * s
        crease = 0.0020 * math.sin(math.radians(phi) * 9 + y * 30) * max(0.0, (abs(y) - (L / 2 - RE - 0.05)) / 0.12)
        side = abs(math.cos(math.radians(phi)))
        amp = 0.0030 if self.state == "full" else 0.0045
        crease += amp * side * math.sin(z * 55 + 3.0 * noise.noise(q * 0.8 + Vector((7, 3, 1)))) * \
            (0.5 + 0.5 * noise.noise(q * 0.5 + Vector((2, 9, 4))))
        p += n * (d + crease * calm) * s
        p.z = max(p.z, 0.0)
        return p


def _grid(shape, phis, rws, calm=None):
    return [[shape.point(ph, y, s, 1.0 if calm is None else calm(i, k)) for k, ph in enumerate(phis)]
            for i, (y, s) in enumerate(rws)]


def _out(sh, p):
    """Outward unit normal of the bag section at a surface point (y ignored)."""
    v = Vector((p.x, 0.0, p.z - sh.h / 2))
    return v.normalized() if v.length > 1e-6 else Vector((0, 0, 1))


def box_x(m, c, u, v, w, h, slot, t=0.0003):
    """A box-X bar tack of thread: rectangle and both diagonals, raised t on the surface at c (u along, v across)."""
    c, u, v = Vector(c), Vector(u).normalized(), Vector(v).normalized()
    n = u.cross(v).normalized()
    corners = [c + u * (su * w / 2) + v * (sv * h / 2) + n * t for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)):
        m.bar(tuple(corners[a]), tuple(corners[b]), 0.0008, 0.0005, slot, up=tuple(n))


def snap_hook(m, at, slot=TSD):
    """Snap hook (about 70 x 28 mm): swivel eye, body bent into the hook, a spring gate; `at` places it with the hook
    end at the origin, the body along +y, the hook opening toward -x."""
    m.push(at)
    body = [(0.0, 0.054, 0.0), (0.0, 0.030, 0.0), (0.0, 0.014, 0.0), (-0.004, 0.004, 0.0), (-0.011, 0.000, 0.0),
            (-0.018, 0.004, 0.0), (-0.020, 0.012, 0.0)]
    S.sweep(m, body, S.rounded_rect(0.0055, 0.0090, 0.0020, seg=1), slot, up=(0, 0, 1))
    m.cyl((-0.019, 0.012, 0.0), (-0.004, 0.034, 0.0), 0.0016, slot, segs=6)              # gate
    eye = [(0.012 * math.cos(math.radians(a)), 0.066 + 0.010 * math.sin(math.radians(a)), 0.0) for a in range(-90, 271, 45)]
    S.sweep(m, eye, S.circle(0.0024, 6), slot, up=(0, 0, 1))
    m.pop()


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
    t = Tool(names[state], "Bag" + state.title(), f"Loot bag, {state}: 95 L duffel holdall in coated 1000D nylon with an "
             "840D ballistic base and a lighter lining; top coil zip with a double slider; two 38 mm webbing handles "
             "sewn to a webbing harness round the bag, grip wrap; shoulder strap clipped to D-rings on the end panels. "
             "Encumbrance: one bag (speed x 0.88, stride + 1.5 m) holds the whole L1 take (GDD 8, 13.13 #17)", ref)
    t.lods = True
    if state == "folded":
        return folded(t)
    sh = Shape(state)
    rws = rows()
    nu = 22
    tub_phis = [360 + PHI_R - (360 + PHI_R - PHI_L) * i / (nu - 1) for i in range(nu)]
    body = t.part("Body", note="tub: sides, ballistic base and end panels; 2 mm coated nylon, lighter lining")
    grid = _grid(sh, tub_phis, rws, calm=lambda i, k: min(1.0, k / 3.0, (nu - 1 - k) / 3.0))
    BOOT = 0.075            # ballistic base panel up to 75 mm, piped where it meets the body
    S.shell(body, grid, 0.002, FN, inner_slot=FL, rim_slot=NW,
            slot_fn=lambda i, k: FB if (grid[i][k].z + grid[i + 1][(k + 1) % nu].z) / 2 < BOOT else FN)
    if state == "open":
        # the end panels' upper parts stay with the body when the flaps fold out (the flaps are the straight mouth)
        cap_phis = [PHI_L - (PHI_L - PHI_R) * i / 7 for i in range(8)]
        first = next(i for i, r in enumerate(rws) if r[1] >= 0.9)
        last = max(i for i, r in enumerate(rws) if r[1] >= 0.9)
        for seg in (rws[:first + 1], rws[last:]):
            cg = _grid(sh, cap_phis, seg, calm=lambda i, k: 0.0)
            S.shell(body, cg, 0.002, FN, inner_slot=FL, rim_slot=NW)
    # piping: round the base panel, along both shoulder seams, round both end panels
    pip = S.rect(0.0040, 0.0040)
    for sx_ in (1, -1):
        path = []
        for (yy, ss) in rws:
            if ss < 0.85:
                continue
            best = min(range(0, 181, 2), key=lambda a: abs(sh.point(270 + sx_ * a * 0.5, yy, ss).z - BOOT))
            pb = sh.point(270 + sx_ * best * 0.5, yy, ss)
            path.append(tuple(pb + _out(sh, pb) * 0.0021))
        S.sweep(body, path, pip, NW, up=(0, 0, 1))
    seam_rows = [r for r in rws if r[1] > 0.3]
    for ph in (PHI_R, PHI_L):
        path = [tuple(sh.point(ph, y, s) + _out(sh, sh.point(ph, y, s)) * 0.0021) for (y, s) in seam_rows]
        S.sweep(body, path, pip, NW, up=(0, 0, 1))
    for end in (0, 1):
        y, s = rws[2] if end == 0 else rws[-3]
        y2, s2 = rws[1] if end == 0 else rws[-2]           # outward: away from the next row toward the middle
        y3, s3 = rws[3] if end == 0 else rws[-4]
        path = []
        for ph in tub_phis[::2]:
            p0, p1 = sh.point(ph, y, s), sh.point(ph, y3, s3)
            outw = (sh.point(ph, y2, s2) - p1).normalized()
            path.append(tuple(p0 + (outw + _out(sh, p0)).normalized() * 0.0024))
        S.sweep(body, path, pip, NW, up=(0, 1, 0))
    # webbing harness: two bands from the top of one side, down it, under the base and up the other side
    hy = 0.130
    th_w = 0.0026
    for y in (-hy, hy):
        row = min(rws, key=lambda r: abs(r[0] - y))
        pts, ups = [], []
        phs = [30.0 - 12.0 * i for i in range(0, 18)] + [150.0]
        phs = [p_ for p_ in phs if p_ >= -210.0]
        phs = [30.0 - (30.0 + 210.0) * i / 20 for i in range(21)]
        for ph in phs:
            p = sh.point(ph, y, 1.0)
            n = _out(sh, p)
            pts.append(tuple(p + n * (th_w / 2 + 0.0030)))
            ups.append(tuple(n))
        S.sweep(body, pts, S.rect(0.038, th_w), NW, up=ups)
    # handles: each a loop from the harness top at y = -hy to y = +hy on its side, ends sewn down (box-X)
    loops = []
    for sx in (1, -1):
        ph_end = 30.0 if sx > 0 else 150.0
        loop, ups = [], []
        for i in range(19):
            f = i / 18
            yv = -hy + 2 * hy * f
            base_p = sh.point(ph_end, yv, 1.0)
            n0 = _out(sh, base_p)
            lift = math.sin(math.pi * f)
            if state == "full":
                apex = Vector((sx * 0.050, yv, sh.point(90, yv, 1.0).z + 0.050))
                k = min(1.0, max(0.0, (lift - 0.18) / 0.82)) ** 0.8
                p = base_p.lerp(apex, k) + n0 * (th_w + 0.0008) * (1 - k)
                up = n0.lerp(Vector((sx * 0.25, 0, 1)).normalized(), k).normalized()
            else:
                ph = ph_end - sx * 70.0 * min(1.0, lift * 1.5)
                p = sh.point(ph, yv, 1.0)
                up = _out(sh, p)
                p = p + up * (th_w * 1.5 + 0.0045)
            loop.append(tuple(p))
            ups.append(tuple(up))
        S.sweep(body, loop, S.rect(0.038, th_w), NW, up=ups)
        loops.append((loop, ups))
        for idx in (1, 17):                             # box-X tacks where the loop is sewn to the harness
            c = Vector(loop[idx])
            nrm = Vector(ups[idx])
            u = Vector((0, 1, 0)) - nrm * nrm.y
            v = nrm.cross(u)
            box_x(body, c + nrm * (th_w / 2 + 0.0006), u, v, 0.022, 0.030, FL)
    # grip wrap: round both handles at the top (full) or round the right one (open)
    if state == "full":
        wrap = []
        for i in range(7, 12):
            a, b = Vector(loops[0][0][i]), Vector(loops[1][0][i])
            wrap.append(tuple((a + b) / 2))
        S.sweep(body, wrap, S.rounded_rect(0.120, 0.016, 0.007, seg=2), NW, up=(0, 0, 1))
    else:
        lp, up = loops[0]
        S.sweep(body, lp[7:12], S.rounded_rect(0.050, 0.010, 0.004, seg=2), NW, up=up[7:12])
    # end panels: D-rings on webbing tabs
    rings = []
    for sy in (-1, 1):
        p = Vector((0, sy * (L / 2 + 0.0008), sh.h * 0.62))
        tab = [tuple(p + Vector((0, sy * 0.0016, -0.034))), tuple(p + Vector((0, sy * 0.0020, 0.0))),
               tuple(p + Vector((0, sy * 0.010, 0.010)))]
        S.sweep(body, tab, S.rect(0.0024, 0.026), NW, up=(1, 0, 0))
        box_x(body, p + Vector((0, sy * 0.0025, -0.018)), (0, 0, 1), (sy, 0, 0), 0.020, 0.020, FL)
        ring = [tuple(p + Vector((0.016 * math.cos(math.radians(a)), sy * (0.012 + 0.012 * max(0, math.sin(math.radians(a)))),
                                  0.012))) for a in range(0, 361, 30)]
        S.sweep(body, ring, S.circle(0.0024, 6), TS, up=(0, 0, 1))
        rp = p + Vector((0, sy * 0.024, 0.012))
        rings.append(rp)
        t.empty(f"Strap_Ring_{'Back' if sy < 0 else 'Front'}", tuple(rp), note="D-ring: the strap's snap hook clips here")
    # mouth: two flaps hinged on the shoulder seams; free edges bound with the zip tape, the coil on the zip edge
    fp = 8
    tape = S.rounded_rect(0.014, 0.0035, 0.0015, seg=1)
    for side, (a0, a1, hinge_phi, axis) in (("Right", (PHI_R, 90.0, PHI_R, (0, 1, 0))), ("Left", (90.0, PHI_L, PHI_L, (0, -1, 0)))):
        hp = sh.point(hinge_phi, 0.0, 1.0)
        ang = 0.0 if state == "full" else 212.0
        flap = t.part(f"Flap_{side}", loc=(hp.x, 0.0, hp.z), rot3=Matrix.Rotation(math.radians(ang), 3, Vector(axis)),
                      motion=dict(kind="rotate", axis=axis, travel_deg=[0, 212], note="mouth: 0 closed at the zip (full), "
                                  "212 folded out down the side (open)"))
        flap.push(Matrix.Translation((-hp.x, 0.0, -hp.z)))      # authored closed, about its hinge
        phis = [a1 - (a1 - a0) * i / (fp - 1) for i in range(fp)]
        closed = Shape("full") if state == "full" else Shape("open")
        frows = rws if state == "full" else [r for r in rws if r[1] >= 0.9]
        nf = len(frows)
        zip_k = 0 if side == "Right" else fp - 1

        def calm(i, k, zip_k=zip_k, nf=nf):
            return min(1.0, abs(k - zip_k) / 3.0, i / 2.0, (nf - 1 - i) / 2.0)

        grid = _grid(closed, phis, frows, calm=calm)
        S.shell(flap, grid, 0.002, FN, inner_slot=FL, rim_slot=NW)
        # binding: the zip tape round the free edges (zip edge and both ends), straight and clean
        edge = [row[zip_k] for row in grid]
        inner = [row[1 if side == "Right" else fp - 2] for row in grid]
        r0, rl = list(grid[0]), list(grid[-1])
        start, finish = (r0[::-1], rl) if side == "Right" else (r0, rl[::-1])
        bound = start[2:-1] + edge + finish[1:-2]       # the tape stops short of the hinge (no tails inside the tub)
        if state == "full":                       # closed: only the zip edge shows; its ends run into the end panels
            bound = [p for p, (y, s_) in zip(edge, frows) if s_ >= 0.30]
        ups = [_out(closed, p) for p in bound]
        S.sweep(flap, [tuple(p - u * 0.0010) for p, u in zip(bound, ups)], tape, NW, up=[tuple(u) for u in ups])
        # the coil: a dark bead along the zip edge, its slider spots
        coil = []
        for (y, s), p, q in zip(frows, edge, inner):
            if s < 0.30:
                continue
            d = (p - q).normalized()
            coil.append(tuple(p + d * 0.0016 + _out(closed, p) * 0.0006))
        S.sweep(flap, coil, S.circle(0.0024, 6), PD, up=(0, 0, 1))
        flap.pop()
        if side == "Right":
            right_flap, right_coil = flap, coil
    # zip sliders with pulls: together at the middle (full), parked at the ends (open)
    if state == "full":
        spots = [Vector((0.0, yy, sh.point(90, yy, 1.0).z + 0.004)) for yy in (-0.022, 0.022)]
    else:
        hpr = sh.point(PHI_R, 0.0, 1.0)
        spots = [right_flap.root_matrix @ (Vector(right_coil[i]) - Vector((hpr.x, 0.0, hpr.z))) for i in (0, -1)]
    for k, spot in enumerate(spots):
        r3 = None if state == "full" else Matrix.Rotation(math.radians(212.0), 3, Vector((0, 1, 0)))
        sl = t.part(f"Zip_Slider_{k + 1}", loc=tuple(spot), rot3=r3,
                    motion=dict(kind="path", travel_m=[0.0, 0.62], note="double slider along the zip: together at the "
                                "middle = closed (full); at the ends = open"))
        sgn = (-1 if k == 0 else 1) * (1 if state == "full" else -1)
        sl.box((-0.010, -0.017, -0.004), (0.010, 0.017, 0.005), TSD, bevel=0.002)
        y0, y1 = sorted((sgn * 0.010, sgn * 0.034))
        sl.box((-0.0035, y0, 0.0045), (0.0035, y1, 0.0070), TSD, bevel=0.001)            # pull tab
        S.sweep(sl, [(0.0, sgn * 0.034, 0.0058), (0.0, sgn * 0.048, 0.0040), (0.0, sgn * 0.072, 0.0020)],
                S.rounded_rect(0.009, 0.006, 0.0025, seg=1), RG, up=(0, 0, 1))             # rubber puller
    # shoulder strap: clipped D-ring to D-ring with snap hooks; over the top (full), draped beside the bag (open)
    hook_dirs = []
    if state == "full":
        mids = []
        for (yy, ss) in rws:
            if ss < 0.35:
                continue
            ph = 114 + 5 * math.sin(yy * 9)
            p = sh.point(ph, yy, ss)
            mids.append(tuple(p + _out(sh, p) * 0.0032))
        for k, rp in enumerate(rings):
            d = (Vector(mids[0] if k == 0 else mids[-1]) - rp).normalized()
            hook_dirs.append(d)
        sp = [tuple(rings[0] + hook_dirs[0] * 0.070)] + mids + [tuple(rings[1] + hook_dirs[1] * 0.070)]
        ups = [tuple(_out(sh, Vector(p))) for p in sp]
    else:
        sp = [tuple(rings[0] + Vector((0.020, -0.060, -0.050))), (0.10, -0.47, 0.020), (0.24, -0.38, 0.0016)]
        for i in range(1, 12):
            f = i / 12
            sp.append((0.28 + 0.06 * math.sin(f * 6.0), -0.38 + 0.76 * f, 0.0016))
        sp += [(0.24, 0.38, 0.0016), (0.10, 0.47, 0.020), tuple(rings[1] + Vector((0.020, 0.060, -0.050)))]
        ups = [(0, 0, 1)] * len(sp)
    S.sweep(body, sp, S.rect(0.038, 0.0026), NW, up=ups)
    mid = len(sp) // 2
    S.sweep(body, sp[mid - 3:mid + 4], S.rounded_rect(0.070, 0.012, 0.005, seg=2), NW, up=ups[mid - 3:mid + 4])
    for k, rp in enumerate(rings):
        sy = -1 if k == 0 else 1
        if state == "full":
            fwd = hook_dirs[k]
        else:
            fwd = (Vector(sp[0] if k == 0 else sp[-1]) - rp).normalized()
        side = Vector((1, 0, 0))
        yv = fwd
        xv = side.cross(yv).normalized()
        frame = S.frame(tuple(rp + Vector((0, sy * 0.004, 0))), tuple(xv), tuple(yv))
        snap_hook(body, frame)
    t.empty("Grip_R", tuple(Vector((0.0, 0.0, sh.point(90, 0, 1).z + 0.050)) if state == "full" else
                           Vector(loops[0][0][9])), note="the two handles held together at the grip wrap")
    t.empty("Use_Point", (0.0, 0.0, sh.point(90, 0, 1).z), note="mouth centre: where loot goes in")
    t.shape = sh
    t.rows = rws
    t.front = Vector((0.9, -1, 0))

    def wear(part, p, n, conv):
        r = g = b = 0.0
        if p.z < BOOT + 0.01:
            b = 0.55 * (1.0 - min(1.0, p.z / (BOOT + 0.01)))      # dust on the base panel
            r = 0.55 * conv + 0.25                               # scuffed base
        if abs(abs(p.y) - hy) < 0.03 and p.z > sh.h * 0.55:
            r = max(r, 0.45 * conv)                              # frayed webbing ends at the tacks
        g = 0.6 * C.zone(p, (0, 0, sh.h + 0.04), 0.07, 1.0)      # handles: hand polish
        return (r, g, b)

    t.wear = wear
    return t


def _zfold_centre(Wf, z_layers, rf, n_arc=6):
    """Centreline of a sheet folded in thirds (Z): top layer from the right, left fold, middle layer, right fold,
    bottom layer to the left. Returns points (x, z)."""
    xl, xr = -Wf / 2 + rf * 2.0, Wf / 2 - rf * 2.0
    z1, z2, z3 = z_layers
    pts = [(xr + rf * 0.6, z3)]
    for i in range(4):
        pts.append((xr - (xr - xl) * (i + 1) / 4, z3))
    c = ((z3 + z2) / 2)
    for i in range(1, n_arc):
        a = math.pi / 2 + math.pi * i / n_arc
        pts.append((xl + rf * math.cos(a), c + rf * math.sin(a)))
    for i in range(5):
        pts.append((xl + (xr - xl) * i / 4, z2))
    c = (z2 + z1) / 2
    for i in range(1, n_arc):
        a = math.pi / 2 - math.pi * i / n_arc
        pts.append((xr + rf * math.cos(a), c + rf * math.sin(a)))
    for i in range(5):
        pts.append((xr - (xr - xl) * i / 4 - (rf * 0.6 if i == 4 else 0.0), z1))
    return pts


def _offset_band(cl, half):
    """Closed outline of a band of half-thickness `half` round a centreline, with round end caps."""
    P = [Vector(p) for p in cl]
    n = len(P)
    nrm = []
    for i in range(n):
        a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
        d = (b - a).normalized()
        nrm.append(Vector((-d.y, d.x)))
    left = [P[i] + nrm[i] * half for i in range(n)]
    right = [P[i] - nrm[i] * half for i in range(n)]
    out = left[:]
    d_end = (P[-1] - P[-2]).normalized()
    for k in range(1, 4):
        a = math.pi / 2 - math.pi * k / 4
        out.append(P[-1] + nrm[-1] * (half * math.sin(a)) + d_end * (half * math.cos(a)))
    out += right[::-1]
    d0 = (P[0] - P[1]).normalized()
    for k in range(1, 4):
        a = math.pi / 2 - math.pi * k / 4
        out.append(P[0] - nrm[0] * (half * math.sin(a)) + d0 * (half * math.cos(a)))
    return out


def folded(t):
    """The same duffel emptied, flattened, folded in thirds (a Z: the folds are 15 mm rolls) and strapped once round
    with its own shoulder strap; its snap hooks clipped to the D-rings on the end. The zip line with the double slider
    runs along the top layer, the handles lie on top with the grip wrap, the ballistic base shows on the bottom layer."""
    body = t.part("Body", note="bag folded in thirds into a 360 x 275 x 94 mm pack, strapped")
    Lf, Wf, Hf = 0.360, 0.275, 0.094
    T = 0.0290
    pitch = (Hf - T) / 2
    zl = (T / 2, T / 2 + pitch, T / 2 + 2 * pitch)
    rf = pitch / 2
    cl = _zfold_centre(Wf, zl, rf)
    outline = _offset_band(cl, T / 2)
    area = sum(outline[i].x * outline[(i + 1) % len(outline)].y - outline[(i + 1) % len(outline)].x * outline[i].y
               for i in range(len(outline)))
    if area < 0:
        outline = outline[::-1]
    nu = len(outline)
    ys = [-Lf / 2, -Lf / 2 + 0.005, -Lf / 2 + 0.018] + [-Lf / 2 + 0.018 + (Lf - 0.036) * i / 6 for i in range(1, 6)] + \
         [Lf / 2 - 0.018, Lf / 2 - 0.005, Lf / 2]
    fac = [0.55, 0.85, 1.0] + [1.0] * 5 + [1.0, 0.85, 0.55]
    centres = [Vector(p) for p in cl]

    def nearest_c(q):
        return min(centres, key=lambda c: (c - q).length)

    def point(i, k):
        y = ys[i]
        q = outline[k]
        c = nearest_c(q)
        q2 = c + (q - c) * fac[i]
        x, z = q2.x, q2.y
        x += 0.0020 * noise.noise(Vector((x * 9, y * 9, 1.0)))
        z += 0.0010 * noise.noise(Vector((x * 9, y * 9, 4.0)))
        return Vector((x, y, max(0.0, z)))

    zb = zl[0]
    S.tube(body, point, nu, len(ys), FN,
           slot_fn=lambda i, k: FB if outline[k].y < zb - T * 0.25 else FN, cap_slots=(FN, FN))
    top = Hf
    # zip line along the top layer: tape, coil, the double slider with its pullers near the front end
    zx = 0.045
    for dx in (-0.0085, 0.0085):
        body.box((zx + dx - 0.006, -Lf / 2 + 0.010, top - 0.0003), (zx + dx + 0.006, Lf / 2 - 0.010, top + 0.0012), NW)
    S.sweep(body, [(zx, -Lf / 2 + 0.010, top + 0.0010), (zx, Lf / 2 - 0.010, top + 0.0010)], S.circle(0.0024, 6), PD,
            up=(0, 0, 1))
    for k, yy in enumerate((0.118, 0.152)):
        body.box((zx - 0.010, yy - 0.017, top + 0.0005), (zx + 0.010, yy + 0.017, top + 0.0090), TSD, bevel=0.002)
        sgn = -1 if k == 0 else 1
        S.sweep(body, [(zx, yy + sgn * 0.017, top + 0.0060), (zx + 0.002, yy + sgn * 0.040, top + 0.0040),
                       (zx + 0.006, yy + sgn * 0.058, top + 0.0030)], S.rounded_rect(0.009, 0.006, 0.0025, seg=1), RG, up=(0, 0, 1))
    # harness bands across the top layer and round the left fold, the handles lying flat on top, the grip wrap
    for yy in (-0.105, 0.035):
        pth = [Vector((cl[0][0], cl[0][1] + T / 2 + 0.0013))]
        for c in cl[1:12]:
            cc = Vector(c)
            nr = cc - Vector((cl[min(11, len(cl) - 1)][0], cc.y))
            pth.append(cc)
        band, bups = [], []
        for c in cl[:11]:
            cc = Vector(c)
            q = min(outline, key=lambda o: (o - cc).length + (0.0 if (o - cc).dot(Vector((0.0, 1.0)) if cc.y > zl[2] - 1e-6 else (cc - Vector((cl[4][0], (zl[2] + zl[1]) / 2)))) > 0 else 1.0))
            nn = (q - cc).normalized()
            band.append((q.x + nn.x * 0.0013, yy, q.y + nn.y * 0.0013))
            bups.append((nn.x, 0.0, nn.y))
        S.sweep(body, band, S.rect(0.038, 0.0026), NW, up=bups)
    for sxh in (-0.030, -0.086):
        loop = [(sxh, -0.105, top + 0.0040), (sxh - 0.004, -0.060, top + 0.0058), (sxh - 0.006, -0.035, top + 0.0062),
                (sxh - 0.004, -0.010, top + 0.0058), (sxh, 0.035, top + 0.0040)]
        S.sweep(body, loop, S.rect(0.038, 0.0026), NW, up=(0, 0, 1))
    S.sweep(body, [(-0.060, -0.048, top + 0.0080), (-0.060, -0.022, top + 0.0080)], S.rounded_rect(0.100, 0.012, 0.005, seg=2),
            NW, up=(0, 0, 1))
    for (xx, yy) in ((-0.056, -0.105), (-0.056, 0.035)):
        box_x(body, (xx, yy, top + 0.0026), (1, 0, 0), (0, 1, 0), 0.030, 0.028, FL)
    # the shoulder strap once round the pack, cam buckle on top; its ends run to the D-rings on the front end
    ys_ = -0.010
    hull = S.rounded_rect(Wf + 0.006, Hf + 0.006, 0.026, seg=3, cy=Hf / 2)
    ring = [(q[0], ys_, max(0.0012, q[1])) for q in hull] + [(hull[0][0], ys_, max(0.0012, hull[0][1]))]
    S.sweep(body, ring, S.rect(0.0026, 0.038), NW, up=(0, 1, 0))
    body.box((0.050, ys_ - 0.024, Hf + 0.003), (0.090, ys_ + 0.024, Hf + 0.012), TSD, bevel=0.002)
    rings_at = []
    for k, rx in enumerate((-0.070, 0.070)):
        zr = Hf * 0.16
        tab = [(rx, Lf / 2 - 0.020, zr - 0.018), (rx, Lf / 2 + 0.002, zr), (rx, Lf / 2 + 0.010, zr + 0.008)]
        S.sweep(body, tab, S.rect(0.0024, 0.026), NW, up=(1, 0, 0))
        dr = [(rx + 0.016 * math.cos(math.radians(a)), Lf / 2 + 0.010 + 0.012 * max(0, math.sin(math.radians(a))),
               zr + 0.010) for a in range(0, 361, 30)]
        S.sweep(body, dr, S.circle(0.0024, 6), TS, up=(0, 0, 1))
        rings_at.append(Vector((rx, Lf / 2 + 0.022, zr + 0.010)))
    for k, rp in enumerate(rings_at):
        yv = Vector((0, -0.12, 1)).normalized()
        o = rp + Vector((0, 0.002, 0))
        eye = o + yv * 0.066
        tail = [(rp.x * 0.5, ys_ + 0.02, Hf + 0.0026), (rp.x * 0.8, Lf / 2 - 0.04, Hf + 0.0026),
                (rp.x, Lf / 2 + 0.004, Hf + 0.0012), tuple(eye + Vector((0, 0.004, 0.004)))]
        S.sweep(body, tail, S.rect(0.038, 0.0026), NW, up=(0, -1, 0.3))
        snap_hook(body, S.frame(tuple(o), (1, 0, 0), tuple(yv)))
    t.empty("Grip_R", (-0.058, -0.035, Hf + 0.01), note="the pack carried by its handles")
    t.empty("Use_Point", (0.0, 0.0, Hf), note="none: unfold to use")
    t.front = Vector((0.9, -1, 0))
    t.checks["folded"] = (Wf, Lf, Hf)

    def wear(part, p, n, conv):
        r = 0.35 * conv
        b = 0.45 if p.z < 0.012 else 0.0
        if p.z < 0.012:
            r = max(r, 0.3)
        return (r, 0.3 * C.zone(p, (-0.058, -0.035, Hf), 0.04, 1.0), b)

    t.wear = wear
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
