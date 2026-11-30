"""Batch 24 round 7: wheels, lamps, grooves, cabin and fittings (all in the model frame, Meshes)."""

import math

from mathutils import Matrix, Vector

import geom as G

DARK = "Plastic_Dark"
TRIM = "Fabric_Nylon"
METAL = "Aluminium_Cast"
STEEL = "Tool_Steel_Dark"
CHROME = "Stainless_Brushed"


def mat_from(origin, X, Z):
    """Frame with local x along X, z along Z (orthogonalised), y = z cross x."""
    Z = Vector(Z).normalized()
    X = (Vector(X) - Z * Vector(X).dot(Z)).normalized()
    Y = Z.cross(X)
    m = Matrix(((X.x, Y.x, Z.x, origin[0]), (X.y, Y.y, Z.y, origin[1]), (X.z, Y.z, Z.z, origin[2]), (0, 0, 0, 1)))
    return m

# ---------------------------------------------------------------- wheels


def tyre_profile(w):
    R, tw, rr = w["R"], w["tw"], w["rim"]
    h = tw / 2
    side = [(rr + 0.010, 0.80), (rr + 0.028, 0.96), (rr + (R - rr) * 0.45, 1.03), (R - 0.038, 1.0),
            (R - 0.016, 0.93), (R - 0.004, 0.82)]
    tread = [(R, 0.72), (R, 0.50), (R - 0.009, 0.48), (R - 0.009, 0.38), (R, 0.36), (R, 0.02)]
    # make the order a loop: outer half goes bead -> tread centre, the mirrored half tread -> bead
    loop = [(r, f * h) for r, f in side + tread] + [(r, -f * h) for r, f in reversed(side + tread)]
    loop += [(rr + 0.004, -0.78 * h), (rr + 0.004, 0.78 * h)]
    return loop


def wheel(centre, side, w):
    """Tyre, alloy (or steel and cover), hub, nuts and brake disc. Outer face toward +x for side=+1."""
    R, tw, rr = w["R"], w["tw"], w["rim"]
    h = tw / 2
    rot = Matrix.Identity(4) if side > 0 else Matrix.Rotation(math.pi, 4, "Z")
    M = Matrix.Translation(Vector(centre)) @ rot
    out = G.Mesh()
    segs = w.get("segs", 30)
    out.merge(G.lathe(tyre_profile(w), segs, "Tyre_Rubber", mat=M))
    rim_slot = w.get("rim_slot", METAL)
    # barrel with the outer flange
    barrel = [(rr - 0.012, -0.78 * h), (rr + 0.010, -0.78 * h), (rr + 0.010, 0.74 * h), (rr + 0.020, 0.80 * h),
              (rr + 0.019, 0.93 * h), (rr + 0.006, 0.97 * h), (rr - 0.010, 0.92 * h), (rr - 0.016, 0.62 * h)]
    out.merge(G.lathe(barrel, 24, rim_slot, mat=M))
    style = w.get("style", "alloy")
    nsp = w.get("spokes", 10)
    hub_w = 0.42 * h
    r_hub = 0.075
    for k in range(nsp):
        a = 2 * math.pi * k / nsp + (0.0 if style != "twin" else (0.09 if k % 2 else -0.09) - (k % 2) * 0.0)
        out.merge(spoke(M, a, r_hub - 0.01, rr - 0.012, hub_w, 0.88 * h, w, rim_slot))
    hub = [(0.0, hub_w + 0.012), (0.045, hub_w + 0.012), (r_hub, hub_w - 0.002), (r_hub + 0.004, hub_w - 0.03),
           (r_hub, -0.2 * h), (0.0, -0.2 * h)]
    out.merge(G.lathe(hub, 20, rim_slot, mat=M))
    out.merge(G.lathe([(0.0, hub_w + 0.018), (0.028, hub_w + 0.018), (0.031, hub_w + 0.006), (0.0, hub_w + 0.006)],
                      16, DARK, mat=M))
    for k in range(5):
        a = 2 * math.pi * (k + 0.5) / 5
        c = Vector((hub_w + 0.006, 0.048 * math.cos(a), 0.048 * math.sin(a)))
        out.merge(G.cyl(M @ c, M @ (c + Vector((0.016, 0, 0))), 0.0095, CHROME, segs=6))
    if style == "cover":
        # steel wheel behind a vented cover: dark disc behind the spokes
        out.merge(G.lathe([(0.0, 0.30 * h), (rr - 0.012, 0.30 * h), (rr - 0.012, 0.22 * h), (0.0, 0.22 * h)], 32,
                          DARK, mat=M))
    # brake disc (turns with the wheel)
    rd = w.get("disc", 0.15)
    out.merge(G.lathe([(0.07, -0.30 * h), (rd, -0.30 * h), (rd, -0.55 * h), (0.07, -0.55 * h)], 20, STEEL, mat=M))
    return out


def spoke(M, a, r0, r1, w0, w1, w, slot):
    """A spoke from the hub (r0, axial w0) to the rim (r1, axial w1): tapered, with a crown ridge."""
    out = G.Mesh()
    n = 4
    rows = []
    wid0, wid1 = w.get("spoke_w", (0.030, 0.040))
    th = w.get("spoke_t", 0.022)
    ca, sa = math.cos(a), math.sin(a)
    radial = Vector((0, ca, sa))
    tang = Vector((0, -sa, ca))
    axial = Vector((1, 0, 0))
    for i in range(n + 1):
        t = i / n
        r = r0 + (r1 - r0) * t
        wa = w0 + (w1 - w0) * (t ** 0.8)
        hw = (wid0 + (wid1 - wid0) * t) / 2
        c = radial * r + axial * wa
        sec = [(-hw, -th), (hw, -th), (hw, -0.004), (hw * 0.45, 0.0), (-hw * 0.45, 0.0), (-hw, -0.004)]
        rows.append([M @ (c + tang * u + axial * v) for u, v in sec])
    m = G.loft(rows, lambda i, j: slot, closed=True, end0=slot, end1=slot)
    return m.outward()

# ---------------------------------------------------------------- projected features (lamps, grilles)


class Frame2D:
    def __init__(self, origin, d, up=(0, 0, 1)):
        self.o = Vector(origin)
        self.d = Vector(d).normalized()
        self.u = self.d.cross(Vector(up)).normalized()
        self.v = self.u.cross(self.d).normalized()

    def p(self, a, b):
        return self.o + self.u * a + self.v * b

    def mirrored(self):
        f = Frame2D((-self.o.x, self.o.y, self.o.z), (-self.d.x, self.d.y, self.d.z))
        f.u = Vector((-self.u.x, self.u.y, self.u.z))
        f.v = Vector((-self.v.x, self.v.y, self.v.z))
        return f


def project(surf, fr, a, b):
    p = fr.p(a, b)
    loc, n = surf.ray(p + fr.d * 0.6, -fr.d, 1.5)
    if loc is None:
        loc, n = surf.nearest(p)
    return loc, n


def recess(surf, fr, outline, depth, slot):
    hits = [project(surf, fr, a, b)[0] for a, b in outline]
    outer = [hp + fr.d * 0.06 for hp in hits]
    inner = [hp - fr.d * depth for hp in hits]
    return G.prism(inner, outer, slot)


def lens(surf, fr, outline, slot, t=0.004, rings=3, lift=0.0012):
    rows2 = G.section_fill(outline, rings)
    rows = [[project(surf, fr, a, b)[0] for a, b in row] for row in rows2]
    m = G.loft(rows, lambda i, j: slot, closed=True)
    V, F = m.v, m.f
    N = G.vertex_normals(V, F)
    c = len(V) - 1
    if N[c].dot(fr.d) < 0:
        F = [tuple(reversed(f)) for f in F]
        N = [-n for n in N]
    return G.patch_solid(V, N, [(f, slot) for f in F], t, slot_edge=slot, out_off=lift)


def disc(surf, fr, a, b, r, depth, slot, t=0.006):
    hp, n = project(surf, fr, a, b)
    c = hp - fr.d * (depth - 0.004)
    return G.cyl(c, c + fr.d * t, r, slot, segs=16)


def bowl(surf, fr, a, b, r, depth, slot=CHROME):
    hp, n = project(surf, fr, a, b)
    c = hp - fr.d * (depth - 0.002)
    m = G.frame_x(fr.d)
    m.translation = c
    prof = [(r + 0.002, 0.0), (r + 0.026, 0.018), (r + 0.032, 0.018), (r + 0.006, 0.0)]
    return G.lathe(prof, 20, slot, mat=m)


def slats(surf, fr, a0, a1, bs, depth, slot=DARK, w=0.010):
    out = G.Mesh()
    for b in bs:
        p0 = project(surf, fr, a0, b)[0] - fr.d * depth * 0.45
        p1 = project(surf, fr, a1, b)[0] - fr.d * depth * 0.45
        out.merge(G.bar(p0, p1, 0.012, w, slot, up=fr.d, r=0.002))
    return out

def wrap_band(surf, centre, a0, a1, na, zs, off, t, slot):
    """A shell wrapped round the body at the heights zs, from plan angle a0 to a1 (radians, 0 = +y, about the
    vertical through centre (x, y)): rays from outside onto the surface, lifted by off, thickened by t."""
    rows = []
    for z in zs:
        row = []
        for k in range(na + 1):
            a = a0 + (a1 - a0) * k / na
            d = Vector((math.sin(a), math.cos(a), 0.0))
            o = Vector((centre[0], centre[1], z))
            loc, n = surf.ray(o + d * 3.0, -d, 3.5)
            if loc is None:
                loc, n = surf.nearest(o + d * 1.0)
            n = Vector((n.x, n.y, 0.0)).normalized() if abs(n.z) < 0.95 else d
            row.append(loc + n * off)
        rows.append(row)
    m = G.loft(rows, lambda i, j: slot, closed=False)
    V, F = m.v, m.f
    N = G.vertex_normals(V, F)
    mid = len(V) // 2
    if N[mid].dot(Vector((V[mid].x - centre[0], V[mid].y - centre[1], 0))) < 0:
        F = [tuple(reversed(f)) for f in F]
        N = [-n for n in N]
    return G.patch_solid(V, N, [(f, slot) for f in F], t, slot_edge=slot)


def seam(surf, pts, guess, w=0.006):
    P_, N_ = surf.snap_line(pts, guess_dir=guess, step=0.05)
    return G.tube(P_, N_, w, 0.003, 0.0018, DARK)

# ---------------------------------------------------------------- grooves on the hull


def groove(surf, pts, guess, closed=False, w=0.0045, depth=0.006):
    P_, N_ = surf.snap_line(pts + ([pts[0]] if closed else []), guess_dir=guess, step=0.035)
    if closed:
        P_, N_ = P_[:-1], N_[:-1]
    return G.tube(P_, N_, w, depth, 0.03, DARK, closed=closed)


def side_pts(L, side, pts):
    return [Vector((side * 1.5, s - L / 2, z)) for s, z in pts]


def rounded_loop_side(L, side, s0, z0, w, h, r, n=3):
    return [Vector((side * 1.5, s0 + a - L / 2, z0 + b)) for a, b in G.rounded_rect(w, h, r, n)]

# ---------------------------------------------------------------- fittings


def on_surface(surf, p, guess):
    loc, n = surf.ray(Vector(p) + Vector(guess) * 0.6, -Vector(guess), 1.5)
    if loc is None:
        loc, n = surf.nearest(p)
    return loc, n


def handle(surf, L, side, s, z, slot, length=0.17):
    hp, n = on_surface(surf, (side * 1.0, s - L / 2, z), (side, 0, 0))
    m = mat_from(hp + n * 0.013, (0, 1, 0), n)
    out = G.rbox((length / 2, 0.016, 0.011), 0.010, slot, mat=m, m=1)
    m2 = mat_from(hp - n * 0.004, (0, 1, 0), n)
    out.merge(G.rbox((length * 0.36, 0.024, 0.008), 0.007, DARK, mat=m2, m=1))
    return out


def mirror(base, side, slot, big=False):
    """Door mirror: dark base and stalk, painted housing, mirror glass facing back. base: point on the door top."""
    b = Vector(base)
    if big:
        hw, hd, hh = 0.11, 0.06, 0.17
        off = Vector((side * 0.19, -0.05, 0.16))
    else:
        hw, hd, hh = 0.105, 0.055, 0.062
        off = Vector((side * 0.13, -0.035, 0.07))
    c = b + off

    def taper(p):
        f = (p.x * side / hw + 1) / 2
        return Vector((p.x, p.y * (0.75 + 0.25 * f) + 0.012 * (1 - f), p.z * (0.82 + 0.18 * f)))

    out = G.Mesh()
    out.merge(G.rbox((hw, hd, hh), min(hd, hh) * 0.85, slot, mat=Matrix.Translation(c), m=2, flat=1,
                     deform=taper))
    out.merge(G.rbox((hw * 0.86, 0.006, hh * 0.80), 0.01, "Mirror_Glass",
                     mat=Matrix.Translation(c + Vector((0, -hd * 0.93, 0))), m=1))
    out.merge(G.bar(b + Vector((0, 0.0, 0.01)), c + Vector((-side * hw * 0.6, 0.0, -hh * 0.4)), 0.07, 0.035, DARK))
    out.merge(G.rbox((0.04, 0.07, 0.025), 0.012, DARK, mat=Matrix.Translation(b), m=1))
    return out, c, (hw, hd, hh)


GLYPHS = {
    "0": [[(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]],
    "1": [[(0.55, 0), (0.55, 1), (0.25, 0.78)]],
    "2": [[(0, 1), (1, 1), (1, 0.5), (0, 0.5), (0, 0), (1, 0)]],
    "3": [[(0, 1), (1, 1), (1, 0), (0, 0)], [(0.25, 0.5), (1, 0.5)]],
    "5": [[(1, 1), (0, 1), (0, 0.5), (1, 0.5), (1, 0), (0, 0)]],
    "7": [[(0, 1), (1, 1), (0.4, 0)]],
    "A": [[(0, 0), (0.5, 1), (1, 0)], [(0.25, 0.42), (0.75, 0.42)]],
    "D": [[(0, 0), (0, 1), (0.62, 1), (1, 0.72), (1, 0.28), (0.62, 0), (0, 0)]],
    "E": [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, 0.5), (0.75, 0.5)]],
    "H": [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, 0.5), (1, 0.5)]],
    "K": [[(0, 0), (0, 1)], [(1, 1), (0, 0.42)], [(0.32, 0.62), (1, 0)]],
    "N": [[(0, 0), (0, 1), (1, 0), (1, 1)]],
    "R": [[(0, 0), (0, 1), (1, 1), (1, 0.52), (0, 0.52)], [(0.4, 0.52), (1, 0)]],
    "T": [[(0, 1), (1, 1)], [(0.5, 1), (0.5, 0)]],
    "U": [[(0, 1), (0, 0), (1, 0), (1, 1)]],
    "V": [[(0, 1), (0.5, 0), (1, 1)]],
    "Y": [[(0, 1), (0.5, 0.5), (1, 1)], [(0.5, 0.5), (0.5, 0)]],
}


def plate(surf, L, front, x, z, text, slot):
    """UK plate 520 x 111 mm on the bumper, with an invented registration in raised black characters."""
    gy = Vector((0, 1 if front else -1, 0))
    hp, n = on_surface(surf, (x, (L / 2 if front else -L / 2), z), gy)
    n = Vector((0, gy.y, 0)).lerp(n, 0.3).normalized()
    X = Vector((1, 0, 0)) if not front else Vector((-1, 0, 0))
    m = mat_from(hp + n * 0.010, X, n)
    out = G.rbox((0.26, 0.0555, 0.004), 0.004, slot, mat=m, m=1)
    out.merge(G.rbox((0.27, 0.065, 0.006), 0.006, DARK, mat=m @ Matrix.Translation((0, 0, -0.006)), m=1))
    ch, cw, gap, sw = 0.079, 0.050, 0.011, 0.010
    groups = text.split(" ")
    total = sum(len(g) * cw + (len(g) - 1) * gap for g in groups) + 0.033 * (len(groups) - 1)
    a = -total / 2
    for gi, g in enumerate(groups):
        for k, c in enumerate(g):
            for line in GLYPHS.get(c, []):
                for (x0, y0), (x1, y1) in zip(line, line[1:]):
                    p0 = Vector((a + (sw / 2 + x0 * (cw - sw)), -ch / 2 + sw / 2 + y0 * (ch - sw), 0.0052))
                    p1 = Vector((a + (sw / 2 + x1 * (cw - sw)), -ch / 2 + sw / 2 + y1 * (ch - sw), 0.0052))
                    if (p1 - p0).length < 1e-4:
                        continue
                    seg = G.bar(p0, p1, sw, 0.0016, DARK, up=(0, 0, 1), r=0.0)
                    ext = (p1 - p0).normalized() * sw / 2
                    seg = G.bar(p0 - ext, p1 + ext, sw, 0.0016, DARK, up=(0, 0, 1), r=0.0)
                    out.merge(seg.transform(m))
            a += cw + (gap if k < len(g) - 1 else 0.0)
        a += 0.033
    return out


def wiper(gsurf, pts_xy_s, L, lift=0.012):
    """A wiper parked on the glass: pts as (x, s) along the blade; arm from the first point down to the cowl."""
    P_, N_ = [], []
    for x, s in pts_xy_s:
        loc, n = gsurf.ray(Vector((x, s - L / 2, 3.0)), Vector((0, 0, -1)), 5.0)
        if loc is None:
            continue
        P_.append(loc)
        N_.append(n)
    out = G.Mesh()
    if len(P_) < 2:
        return out
    out.merge(G.tube(P_, N_, 0.016, -0.004, 0.022, DARK))
    out.merge(G.tube([P_[0], P_[-1]], [N_[0], N_[-1]], 0.012, -0.020, 0.032, DARK))
    return out

# ---------------------------------------------------------------- cabin


def seat(x, y, zf, w=0.50, depth=0.50, lean=16.0, head=True, slot=TRIM, back_h=0.50):
    out = G.Mesh()
    out.merge(G.rbox((w / 2, depth / 2, 0.07), 0.05, slot, mat=Matrix.Translation((x, y, zf + 0.30)), m=1))
    out.merge(G.rbox((w / 2 * 0.9, depth / 2 * 0.8, 0.12), 0.03, DARK,
                     mat=Matrix.Translation((x, y + 0.02, zf + 0.15)), m=1))
    back = (Matrix.Translation((x, y - depth / 2 + 0.06, zf + 0.34)) @ Matrix.Rotation(math.radians(lean), 4, "X")
            @ Matrix.Translation((0, 0, back_h / 2)))
    out.merge(G.rbox((w / 2 * 0.96, 0.065, back_h / 2), 0.05, slot, mat=back, m=1,
                     deform=lambda p: Vector((p.x, p.y + 0.03 * (p.x / (w / 2)) ** 2, p.z))))
    if head:
        top = back @ Vector((0, 0, back_h / 2))
        hd = Matrix.Translation(top + Vector((0, 0.0, 0.075))) @ Matrix.Rotation(math.radians(lean), 4, "X")
        out.merge(G.rbox((0.13, 0.055, 0.085), 0.045, slot, mat=hd, m=1))
        for sx in (-0.07, 0.07):
            out.merge(G.cyl(top + Vector((sx, 0, -0.04)), top + Vector((sx, 0, 0.06)), 0.007, CHROME, segs=6))
    return out


def bench(y, zf, w, heads, slot=TRIM, lean=22.0, back_h=0.48):
    out = seat(0.0, y, zf, w=w, depth=0.48, lean=lean, head=False, slot=slot, back_h=back_h)
    back = (Matrix.Translation((0, y - 0.24 + 0.06, zf + 0.34)) @ Matrix.Rotation(math.radians(lean), 4, "X")
            @ Matrix.Translation((0, 0, back_h)))
    for hx in heads:
        top = back @ Vector((hx, 0, 0))
        out.merge(G.rbox((0.12, 0.05, 0.075), 0.04, slot, mat=Matrix.Translation(top + Vector((0, -0.01, 0.06))), m=1))
        for sx in (-0.06, 0.06):
            out.merge(G.cyl(top + Vector((hx * 0 + sx, 0, -0.03)), top + Vector((sx, 0, 0.05)), 0.006, CHROME,
                            segs=6))
    return out


def dash(y0, y1, half, zlo, ztop, driver_x, slot=DARK):
    out = G.Mesh()
    cy = (y0 + y1) / 2
    out.merge(G.rbox((half, (y1 - y0) / 2, (ztop - zlo) / 2), 0.06, slot,
                     mat=Matrix.Translation((0, cy, (zlo + ztop) / 2)), m=2, flat=1,
                     deform=lambda p: Vector((p.x, p.y, p.z - 0.05 * max(0.0, -p.y / ((y1 - y0) / 2))
                                              * (p.z > 0)))))
    out.merge(G.rbox((0.17, 0.09, 0.05), 0.04, slot, mat=Matrix.Translation((driver_x, y0 + 0.07, ztop + 0.02)), m=1))
    out.merge(G.rbox((0.11, 0.16, 0.13), 0.04, slot, mat=Matrix.Translation((0, y0 - 0.12, zlo + 0.02)), m=1))
    # steering wheel and column
    c = Vector((driver_x, y0 - 0.20, ztop - 0.10))
    tilt = Matrix.Rotation(math.radians(-62), 4, "X")
    out.merge(G.torus(0.185, 0.016, DARK, Matrix.Translation(c) @ tilt @ frame_z(), segs=20, rsegs=5))
    out.merge(G.cyl(c, c + Vector((0, 0.30, 0.12)), 0.035, DARK, segs=8))
    out.merge(G.rbox((0.06, 0.05, 0.03), 0.02, DARK, mat=Matrix.Translation(c) @ tilt, m=1))
    for a in (0.0, 2.3, -2.3):
        e = c + (tilt @ Vector((0.17 * math.sin(a), 0.0, 0.17 * math.cos(a)) if False else
                 tilt.to_3x3() @ Vector((0.17 * math.sin(a), 0.17 * math.cos(a), 0.0))))
        out.merge(G.bar(c, e, 0.04, 0.012, DARK))
    return out


def frame_z():
    """Lathe axis x -> world z (so a torus built about x lies in the xy plane)."""
    return Matrix.Rotation(math.radians(90), 4, "Y")
