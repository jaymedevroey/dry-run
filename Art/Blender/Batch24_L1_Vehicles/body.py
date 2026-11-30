"""Batch 24 round 7: the painted body as two smooth parametric surfaces.

Hull: everything below the waistline (bonnet, wings, doors, sills, bumpers, boot). A section at each station s
(metres from the rear end) runs from the floor centre out under the sill, up the side and over the deck to the centre
line: floor, wheel-well wall and top (the wheel housing, so the arches are clean circles cut by construction),
rocker tuck, the side (tuck under, a slight lean, a crisp shoulder crease by a softplus kink), a filleted top edge and
the crowned deck. In the cabin the deck becomes a tub (door tops, inner trim, floor) so the interior is open behind
the glass. The ends close as superellipse caps (rounded in plan, blunt in side view), or flat on the van's tail.
Every profile is a monotone cubic over a few keys, so the shell has no lumps; the shoulder line, sill and arch lips are
deliberate geometry. Shut lines are cut later as real grooves (exact boolean, build in specs.make).

Greenhouse: a second surface standing on the waistline, a section per station from the belt up the tumblehome side,
round the roof rail and over the crowned roof. Windscreen and back light are the stations where its height rises
from and falls to the waist. Faces are sorted into glass (5 mm thick), black frit and seals, and painted pillars and
roof (a 22 mm shell, trimmed inside), so the cabin reads through real glass.
"""

import math

from mathutils import Vector

import geom as G
from geom import Prof, P, clamp, sstep, softplus

PAINT_LABELS = ("side", "fil")


class Hull:
    def __init__(self, sp):
        self.sp = sp
        h = sp["hull"]
        self.h = h
        self.L = sp["L"]
        self.Wh = P(h["Wh"])
        self.zs = P(h["zs"])
        self.zb = P(h["zb"])
        self.zd = P(h["zd"])
        self.rf = P(h["rf"])
        self.tub = P(h.get("tub", 0.0))
        self.ztub = P(h.get("ztub", 0.40))
        self.R = sp["wheel"]["R"]
        self.Ra = self.R + h.get("arch_gap", 0.04)
        self.axles = list(sp["axles"])
        self.cr = h.get("cap_r")
        self.cf = h.get("cap_f")
        self.s0r = self.cr["L"] if self.cr else 0.0
        self.s0f = self.L - self.cf["L"]

    # ---- side and section

    def arch(self, s):
        z = -1.0
        for sa in self.axles:
            d = s - sa
            if abs(d) <= self.Ra:
                z = max(z, self.R + math.sqrt(max(self.Ra * self.Ra - d * d, 0.0)))
        return z

    def well_f(self, s):
        d = min(abs(s - sa) for sa in self.axles) - self.Ra
        return 1.0 - sstep(0.02, 0.22, d)

    def side_y(self, s, z):
        h = self.h
        W = self.Wh(s)
        zm, zsill = h["z_mid"], h["z_sill"]
        if z < zm:
            y = W - h["tuck"] * ((zm - z) / (zm - zsill)) ** 2
        else:
            y = W - h["lean"] * ((z - zm) / 0.5) ** 2
        e = h.get("eps", 0.008)
        y -= h["crease_k"] * e * softplus((z - self.zs(s)) / e)
        lc = h.get("lower_crease")
        if lc:
            zc, k = lc
            y -= k * e * softplus((zc - z) / e) * (1 if z < zc + 0.05 else 0)
        return y

    def section(self, s, no_well=False):
        h = self.h
        zf, zsill = h["z_floor"], h["z_sill"]
        zb, zd, r = self.zb(s), self.zd(s), self.rf(s)
        zfix = min(h["z_fix"], zb - r - 0.10)
        zl = min(max(zsill, self.arch(s)), zfix - 0.02)
        y = lambda z: self.side_y(s, z)
        yw = self.Wh(s) - h.get("well", 0.30)
        ys0 = y(zl)
        flat = [(0.0, zf), (ys0 * 0.80, zf), (ys0 * 0.93, zf + (zl - zf) * 0.55), (ys0 - 0.015, zl)]
        well = [(0.0, zf), (yw, zf), (yw, zl), (ys0 - 0.015, zl)]
        wf = 0.0 if no_well else self.well_f(s)
        pts = [(G.lerp(a[0], b[0], wf), G.lerp(a[1], b[1], wf)) for a, b in zip(flat, well)]
        lab = ["under", "under", "well", "welltop"]
        nlo = h.get("n_lo", 4)
        for k in range(nlo):
            z = zl + (zfix - zl) * k / nlo
            pts.append((y(z), z))
            lab.append("tuck" if k == 0 else "side")
        ztop = zb - r
        span = ztop - zfix
        fc = clamp((self.zs(s) - zfix) / span, 0.15, 0.85)
        e = 0.009 / span
        for f in (0.0, fc * 0.55, fc - 1.6 * e, fc, fc + 1.6 * e, fc + (1 - fc) * 0.5, 1.0):
            z = zfix + span * f
            pts.append((y(z), z))
            lab.append("side")
        yc = y(zb)
        A = Vector((y(ztop), ztop))
        C = Vector((yc, zb))
        deck = lambda yy: zd - (zd - zb) * (yy / yc) ** 2
        B = Vector((yc - r, deck(yc - r)))
        for k in range(1, 5):
            t = k / 5
            q = A * (1 - t) ** 2 + C * (2 * t * (1 - t)) + B * t * t
            pts.append((q.x, q.y))
            lab.append("fil")
        us = (0.0, 0.03, 0.07, 0.14, 0.30, 0.50, 0.75, 1.0)
        dk = [((yc - r) * (1 - u), deck((yc - r) * (1 - u))) for u in us]
        c = clamp(self.tub(s))
        if c > 0:
            zt = self.ztub(s)
            tb = [(B.x, B.y), (B.x - 0.035, zb - 0.002), (yc - 0.085, zb - 0.006), (yc - 0.10, zb - 0.05),
                  (yc - 0.12, zt + 0.12), (yc - 0.17, zt), ((yc - 0.17) * 0.5, zt), (0.0, zt)]
            dk = [(G.lerp(a[0], b[0], c), G.lerp(a[1], b[1], c)) for a, b in zip(dk, tb)]
        for k, p in enumerate(dk):
            pts.append(p)
            lab.append("fil" if k == 0 else "deck")
        return dict(pts=pts, lab=lab, yc=yc, zb=zb, c=c, s=s)

    # ---- ends

    def cap_section(self, front, phi):
        cap = self.cf if front else self.cr
        s0 = self.s0f if front else self.s0r
        base = self.section(s0, no_well=True)
        e = 2.0 / cap["ny"]
        cs, sn = max(math.cos(phi), 0.0), max(math.sin(phi), 0.0)
        sy = cs ** e
        ext = sn ** e
        sz = cs ** (2.0 / cap["nz"])
        zc = cap["zc"]
        s = s0 + ext * cap["L"] if front else s0 - ext * cap["L"]
        pts = [(y * sy, zc + (z - zc) * sz) for y, z in base["pts"]]
        rake = cap.get("rake", 0.0)
        sgn = 1.0 if front else -1.0
        ps = [s0 + sgn * ext * cap["L"] * (1.0 - rake * clamp((z - zc) / 0.30)) for y, z in pts]
        return dict(pts=pts, ps=ps, lab=base["lab"], yc=base["yc"] * sy, zb=zc + (base["zb"] - zc) * sz, c=0.0,
                    s=s, cap=True)

    def at(self, s):
        if self.cf and s > self.s0f:
            t = clamp((s - self.s0f) / self.cf["L"], 0.0, 1.0)
            return self.cap_section(True, math.asin(clamp(t ** (self.cf["ny"] / 2.0))))
        if self.cr and s < self.s0r:
            t = clamp((self.s0r - s) / self.cr["L"], 0.0, 1.0)
            return self.cap_section(False, math.asin(clamp(t ** (self.cr["ny"] / 2.0))))
        return self.section(s)

    def stations(self):
        h = self.h
        out = []
        N = h.get("cap_n", 8)
        if self.cr:
            for k in range(N, 0, -1):
                out.append(self.cap_section(False, math.pi / 2 * k / N))
        ss = set()
        a, b = self.s0r, self.s0f
        n = max(2, int(math.ceil((b - a) / h.get("step", 0.15))))
        for k in range(n + 1):
            ss.add(round(a + (b - a) * k / n, 5))
        for sa in self.axles:
            for k in range(11):
                ss.add(round(sa + self.Ra * math.cos(math.pi * k / 10), 5))
            ss.add(round(sa + self.Ra + 0.004, 5))
            ss.add(round(sa - self.Ra - 0.004, 5))
        for x in h.get("breaks", ()):
            ss.add(round(x, 5))
        keep = []
        for x in sorted(ss):
            if x < a - 1e-6 or x > b + 1e-6:
                continue
            if keep and x - keep[-1] < 0.0025:
                continue
            keep.append(x)
        out += [self.section(x) for x in keep]
        if self.cf:
            for k in range(1, N + 1):
                out.append(self.cap_section(True, math.pi / 2 * k / N))
        return out

    def build(self, slot_fn):
        """Closed hull Mesh; slot_fn(label, s_mid, y_mid, z_mid, c_mid) -> slot."""
        st = self.stations()
        L = self.L
        rows = []
        for d in st:
            R = d["pts"]
            n = len(R)
            ps = d.get("ps") or [d["s"]] * n
            loop = [(y, ps[i] - L / 2, z) for i, (y, z) in enumerate(R)]
            loop += [(-R[i][0], ps[i] - L / 2, R[i][1]) for i in range(n - 2, 0, -1)]
            rows.append(loop)
        n = len(st[0]["pts"])
        lab = st[len(st) // 2]["lab"]

        def band(j):
            return j if j < n - 1 else 2 * n - 3 - j

        def fn(i, j):
            b = band(j)
            a0, a1 = rows[i][j], rows[i][(j + 1) % len(rows[i])]
            b0, b1 = rows[i + 1][j], rows[i + 1][(j + 1) % len(rows[i])]
            mid = [(a0[k] + a1[k] + b0[k] + b1[k]) / 4 for k in range(3)]
            s_mid = mid[1] + L / 2
            c = (st[i]["c"] + st[i + 1]["c"]) / 2
            return slot_fn(lab[b + 1], s_mid, abs(mid[0]), mid[2], c)

        flat_r = None if self.cr else "Plastic_Dark"
        flat_f = None if self.cf else "Plastic_Dark"
        m = G.loft(rows, fn, closed=True, end0=flat_r, end1=flat_f)
        self.st = st
        return m.outward()


def lerp(a, b, t):
    return a + (b - a) * t


class House:
    """The greenhouse surface; g = sp['house']."""

    SIDE_F = (0.0, 0.15, 0.45, 0.75, 0.95, 1.0)
    ROOF_U = (0.0, 0.06, 0.35, 0.68, 1.0)

    def __init__(self, sp, hull):
        self.sp = sp
        self.hull = hull
        g = sp["house"]
        self.g = g
        self.sr, self.sf = g["s_r"], g["s_f"]
        self.roof = P(g["roof"])
        self.crown = P(g.get("crown", 0.03))
        self.tumble = P(g.get("tumble", 22.0))
        self.rr = P(g.get("rr", 0.06))
        self.bow = P(g.get("bow", 0.012))
        self.inset = g.get("inset", 0.03)
        self.sink = g.get("sink", 0.03)

    def section(self, s):
        hs = self.hull.at(s)
        zg0 = hs["zb"] - self.sink
        W0 = hs["yc"] - self.inset
        zt = self.roof(s)
        cr = min(self.crown(s), 0.3 * max(zt - zg0, 0.0))
        h = max(zt - cr - zg0, 0.004)
        ta = math.tan(math.radians(self.tumble(s)))
        bow = self.bow(s)

        def ys(z):
            f = (z - zg0) / h
            return W0 - ta * (z - zg0) + bow * 4 * f * (1 - f)

        rr = min(self.rr(s), 0.45 * h)
        ztop = zg0 + h
        pts = [(ys(zg0 + (ztop - rr - zg0) * f), zg0 + (ztop - rr - zg0) * f) for f in self.SIDE_F]
        A = Vector(pts[-1])
        C = Vector((ys(ztop), ztop))
        y2 = C.x
        roofz = lambda y: zt - cr * (y / y2) ** 2
        B = Vector((y2 - rr, roofz(y2 - rr)))
        for k in range(1, 4):
            t = k / 4
            q = A * (1 - t) ** 2 + C * (2 * t * (1 - t)) + B * t * t
            pts.append((q.x, q.y))
        for u in self.ROOF_U:
            y = (y2 - rr) * (1 - u)
            pts.append((y, roofz(y)))
        return dict(pts=pts, W0=W0, zg0=zg0, s=s, h=h)

    def stations(self):
        g = self.g
        ss = set()
        a, b = self.sr, self.sf
        n = max(2, int(math.ceil((b - a) / g.get("step", 0.075))))
        for k in range(n + 1):
            ss.add(round(a + (b - a) * k / n, 5))
        for lo, hi, step in g.get("dense", ()):
            k = max(1, int(math.ceil((hi - lo) / step)))
            for i in range(k + 1):
                ss.add(round(lo + (hi - lo) * i / k, 5))
        fr = g.get("frit", 0.028)
        for w in g["windows"]:
            for x in (w[0], w[1], w[0] + fr, w[1] - fr):
                ss.add(round(x, 5))
            if len(w) > 2 and w[2].get("sail"):
                ss.add(round(w[1] - w[2]["sail"], 5))
        for x in (g["s_rf"], g["s_rf"] + fr, g.get("s_rr", -9), g.get("s_rr", -9) - fr):
            ss.add(round(x, 5))
        for x in g.get("breaks", ()):
            ss.add(round(x, 5))
        keep = []
        for x in sorted(ss):
            if x < a - 1e-6 or x > b + 1e-6:
                continue
            if keep and x - keep[-1] < 0.004:
                continue
            keep.append(x)
        return keep

    def classify(self, s, band, right):
        """'glass', 'frit', 'paint', 'black', 'door' for a face at station s, half-band index, side."""
        g = self.g
        fr = g.get("frit", 0.028)
        nside = len(self.SIDE_F) - 1
        nfil = 4
        s_rf, s_rr = g["s_rf"], g.get("s_rr", -9.0)
        door = g.get("door")
        if door and right and door[0] < s < door[1] and band < door[2]:
            return "door"
        if band >= nside + nfil:
            rb = band - nside - nfil
            if s > s_rf:
                return "frit" if (rb == 0 or s < s_rf + fr) else "glass"
            if s < s_rr and g.get("rear_glass", True):
                return "frit" if (rb == 0 or s > s_rr - fr) else "glass"
            return "paint"
        if band >= nside:
            return g.get("rail", "paint")
        for w in g["windows"]:
            if w[0] < s < w[1]:
                opt = w[2] if len(w) > 2 else {}
                if opt.get("sail") and s > w[1] - opt["sail"] and band <= opt.get("sail_bands", 1):
                    return "black"
                if band == nside - 1 or s < w[0] + fr or s > w[1] - fr:
                    return "frit"
                return "glass"
        for p in g.get("pillars", ()):
            if p[0] < s < p[1]:
                return p[2]
        return "paint"

    def build(self):
        """Returns dict of Mesh lists: glass, body, door; plus the outer surface Mesh (for projections)."""
        L = self.hull.L
        st = [self.section(s) for s in self.stations()]
        n = len(st[0]["pts"])
        rows = []
        for d in st:
            R = d["pts"]
            loop = [(-R[i][0], d["s"] - L / 2, R[i][1]) for i in range(n - 1)]
            loop.append((R[n - 1][0] * 0.0, d["s"] - L / 2, R[n - 1][1]))
            loop += [(R[i][0], d["s"] - L / 2, R[i][1]) for i in range(n - 2, -1, -1)]
            rows.append(loop)
        cls = {}

        def fn(i, j):
            right = j >= n - 1
            b = j if j < n - 1 else 2 * n - 3 - j
            s_mid = (st[i]["s"] + st[i + 1]["s"]) / 2
            return self.classify(s_mid, b, right)

        surf = G.loft(rows, fn, closed=False)
        # orientation: the roof centre normal must point up
        mid = len(rows) // 2
        k = n - 1
        V = surf.v
        Nv = G.vertex_normals(V, surf.f)
        probe = min(range(len(V)), key=lambda i: (V[i] - Vector(rows[mid][k])).length)
        if Nv[probe].z < 0:
            surf.flip()
            Nv = [-x for x in Nv]
        self.surf = surf
        self.st = st
        return surf, Nv


def house_parts(house, paint, trim_slot, black="Plastic_Dark", glass_t=0.005, shell_t=0.022):
    surf, N = house.build()
    V = surf.v
    glass, body, door = [], [], []
    for f, c in zip(surf.f, surf.s):
        if c == "glass":
            glass.append((f, "Glass_Car_Tint"))
        elif c == "frit":
            glass.append((f, black))
        elif c == "door":
            door.append((f, paint))
        else:
            body.append((f, paint if c == "paint" else black))
    out = {"glass": G.patch_solid(V, N, glass, glass_t, slot_edge=black) if glass else None,
           "body": G.patch_solid(V, N, body, shell_t, slot_in=trim_slot, slot_edge=black) if body else None,
           "door": G.patch_solid(V, N, door, 0.035, slot_in="Steel_Painted", slot_edge=black) if door else None}
    return out, surf
