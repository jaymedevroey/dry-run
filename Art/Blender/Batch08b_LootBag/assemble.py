"""Batch08b: assembling one state of the bag on its simulated shell (see bagparts for the parts)."""

import math

from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import bagparts as BP
import pattern as PT
import surface as SF
from bagparts import FB, FN, NW, PD, TSD, ZC, WEB_T, WEB_W, HY, S_ROOT

ROPE = dict(steps=900, iters=4, dt=1 / 240, bend=1.0, damping=0.985, seg_strap=0.060, seg_handle=0.019,
            strap_length=1.35, handle_free_length=0.46)


def tube_rest(s, y):
    x, z, _, _ = PT.section_point(s)
    return Vector((x, y, z + PT.FLOOR_GAP))


def end_rest(sign, x, z):
    return Vector((x, sign * PT.L / 2, z))


def arange(a, b, step):
    n = max(1, int(round(abs(b - a) / step)))
    return [a + (b - a) * k / n for k in range(n + 1)]


class Layer:
    """Carries rest points to the simulated shell (sf) and lays them on the game shell (low)."""

    def __init__(self, sf, low):
        self.sf = sf
        self.low = low

    def lay(self, p_rest, off):
        q, n = self.sf.map(p_rest)
        if self.low is None:
            return q + n * off, n
        loc, nl, _ = self.low.nearest(q)
        return loc + nl * off, nl

    def path(self, rest_pts, off):
        out = [self.lay(p, off) for p in rest_pts]
        return [o[0] for o in out], [o[1] for o in out]

    def onto(self, q, off):
        if self.low is None:
            loc, n, _ = self.sf.nearest(q)
        else:
            loc, n, _ = self.low.nearest(q)
        return loc + n * off, n


def low_surface(ob):
    if ob is None:
        return None
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    fs = [tuple(p.vertices) for p in ob.data.polygons]
    return SF.Surface(vs, fs, vs)


def edge_rows(state, high):
    """Stitch rows along the shell seams (high only): base seams, shoulder seams, end seams, zip tape."""
    rows = []
    for s0, off in ((PT.S_BASE, 0.004), (PT.P - PT.S_BASE, -0.004), (PT.S_SHOULDER, 0.004),
                    (PT.P - PT.S_SHOULDER, -0.004)):
        rows.append([tube_rest(s0 + off, y) for y in arange(-PT.L / 2 + 0.012, PT.L / 2 - 0.012, 0.006)])
    for sign in (-1, 1):
        y = sign * (PT.L / 2 - 0.006)
        rows.append([tube_rest(s, y) for s in arange(0.0, PT.P, 0.006)])
    if state != "open":
        for s0 in (0.011, PT.P - 0.011):
            rows.append([tube_rest(s0, y) for y in arange(-PT.ZIP_HALF - 0.01, PT.ZIP_HALF + 0.01, 0.006)])
    return rows


def handle_arc(R0, R1, up, length, n):
    """Initial arc of a handle between its roots: half an ellipse bulging along `up` with the given arc length."""
    c = (R0 + R1) / 2
    ax = (R1 - R0) / 2
    a = ax.length
    h = 0.12
    for _ in range(30):
        pts = [c - ax * math.cos(math.pi * k / n) + up * (h * math.sin(math.pi * k / n)) for k in range(n + 1)]
        L = SF.length(pts)
        h *= (length / L) ** 1.3
    return pts


def ups_for(pts, sf, near=0.015, floor_z=0.006, centre=None, prev=None):
    out = []
    for i, p in enumerate(pts):
        loc, n, d = sf.nearest(p)
        if loc is not None and d < near:
            out.append(n)
        elif p.z < floor_z:
            out.append(Vector((0, 0, 1)))
        elif centre is not None:
            out.append((p - centre).normalized())
        else:
            out.append(out[-1] if out else Vector((0, 0, 1)))
    return SF.smooth_ups(out, 2)

def _hash(k, s=1.0):
    x = math.sin(k * 12.9898 * s + 78.233) * 43758.5453
    return x - math.floor(x)


def assemble_sewn(state, pat, co, low_ob, ropes, log, with_high=True):
    """Build the webbing, hardware and (with_high) stitch meshes of one state. co: the simulated (or folded) shell
    in pattern topology; low_ob: the game shell the sewn parts are laid on (None: on the simulated shell, for the
    first budget pass); ropes: cache of solved rope paths (solved once per state)."""
    sf = SF.Surface(pat.verts, pat.faces, co)
    # folded: layers lie within millimetres, so the nearest game-shell point can be on another layer: lay the parts on
    # the simulated surface itself
    low = low_surface(low_ob) if state != "folded" else None
    L = Layer(sf, low)
    web, hard, hi = BP.Mesh("Webbing"), BP.Mesh("Hardware"), BP.Mesh("Stitches")
    atlas = BP.Atlas()
    emp, info = {}, {"stitches": 0}
    cmin = Vector([min(c[i] for c in co) for i in range(3)])
    cmax = Vector([max(c[i] for c in co) for i in range(3)])
    centre = (cmin + cmax) / 2

    def edges(pts, ups, w, t, inset=0.003):
        if not with_high:
            return
        fr = SF.frames_along(pts, ups)
        for sg in (-1, 1):
            row = [p + sd * (sg * (w / 2 - inset)) + up * (t / 2) for p, (tg, sd, up) in zip(pts, fr)]
            info["stitches"] += BP.stitch_row(hi, row, [f[2] for f in fr])

    def tack(pts, ups, k, t, w=0.026, h=0.022):
        if not with_high:
            return
        k = max(1, min(len(pts) - 2, k))
        BP.box_x(hi, pts[k] + ups[k] * (t / 2), pts[k + 1] - pts[k - 1], ups[k], w, h)

    # seam stitch rows on the simulated (high) surface: base, shoulder and end seams, zip tape
    if with_high:
        for row in edge_rows(state, None):
            pr = [sf.map(p, 0.0) for p in row]
            info["stitches"] += BP.stitch_row(hi, [a for a, _ in pr], [b for _, b in pr])
    # harness: two bands round the sides and under the base, the handles' roots at their top ends
    for yh in (-HY, HY):
        if state == "folded":
            ss_h = arange(S_ROOT, PT.P - S_ROOT, 0.015)
        else:   # the game shell's own step up the sides, long steps under the flat base
            ss_h = [s for s in arange(S_ROOT, PT.P - S_ROOT, 0.033) if min(s, PT.P - s) < PT.S_BASE + 0.04]
            ss_h = sorted(set(ss_h + arange(PT.S_BASE + 0.04, PT.P - PT.S_BASE - 0.04, 0.08)))
        rest = [tube_rest(s, yh) for s in ss_h]
        pts, ups = L.path(rest, WEB_T / 2 + 0.0004)
        ups = SF.smooth_ups(ups, 1)
        if state == "folded":
            # only the runs on an outer layer are built: a point is outer when nothing of the pack lies over it
            outer = [sf.bvh_def.ray_cast(p + u * 0.004, u, 0.3)[0] is None for p, u in zip(pts, ups)]
            run, runs = [], []
            for k, ok in enumerate(outer):
                if ok:
                    run.append(k)
                elif run:
                    runs.append(run)
                    run = []
            if run:
                runs.append(run)
            for r_ in runs:
                if len(r_) >= 3:
                    BP.ribbon(web, [pts[k] for k in r_], [ups[k] for k in r_], WEB_W, WEB_T, NW, atlas, sewn=True)
            info.setdefault("folded_harness_outer_share", []).append(round(sum(outer) / len(outer), 3))
            continue
        BP.ribbon(web, pts, ups, WEB_W, WEB_T, NW, atlas, sewn=True)
        edges(pts, ups, WEB_W, WEB_T)
        for k in (2, len(pts) - 3):
            tack(pts, ups, k, WEB_T)
        for sb in (PT.S_BASE, PT.P - PT.S_BASE):           # where the harness crosses the base seam
            kb = min(range(len(ss_h)), key=lambda i: abs(ss_h[i] - sb))
            tack(pts, ups, kb, WEB_T)
    # zip: tape, coil, end covers, double slider
    def closed_zip(y0, y1, sliders=()):
        rest = [tube_rest(0.0, y) for y in arange(y0, y1, 0.040)]
        pts, ups = L.path(rest, 0.0007)
        BP.ribbon(web, pts, ups, 0.030, 0.0012, NW, atlas, sewn=True)
        BP.tube(hard, [p + u * 0.0016 for p, u in zip(pts, ups)], ups, BP.rect(0.0058, 0.0022), ZC)
        if with_high:
            fr = SF.frames_along(pts, ups)
            for sg in (-1, 1):
                row = [p + sd * (sg * 0.011) + up * 0.0006 for p, (tg, sd, up) in zip(pts, fr)]
                info["stitches"] += BP.stitch_row(hi, row, [f[2] for f in fr])
        for yv, d in sliders:
            p, n = L.lay(tube_rest(0.0, yv), 0.0013)
            p2, _ = L.lay(tube_rest(0.0, yv + 0.01), 0.0013)
            BP.slider(hard, BP.frame(p2 - p, n, p), pull_dir=d)

    for sg in ((-1, 1) if state != "open" else ()):     # open: the covers would stand on the mouth rim as shards
        rest = [tube_rest(0.0, sg * y) for y in arange(PT.ZIP_HALF - 0.005, PT.ZIP_HALF + 0.022, 0.009)]
        pts, ups = L.path(rest, 0.0017)
        BP.ribbon(web, pts, ups, 0.036, 0.0030, NW, atlas, sewn=True)
        tack(pts, ups, 2, 0.0030, 0.024, 0.018)
    if state != "open":
        closed_zip(-PT.ZIP_HALF - 0.012, PT.ZIP_HALF + 0.012, sliders=((-0.019, -1.0), (0.019, 1.0)))
        emp["Use_Point"] = L.lay(tube_rest(0.0, 0.0), 0.004)[0]
    else:
        closed_zip(-PT.ZIP_HALF - 0.018, -PT.ZIP_HALF + 0.012, sliders=((-PT.ZIP_HALF, -1.0),))
        closed_zip(PT.ZIP_HALF - 0.012, PT.ZIP_HALF + 0.018, sliders=((PT.ZIP_HALF, 1.0),))
        ns = len(pat.ss)
        rows = [j for j, y in enumerate(pat.ys) if -PT.ZIP_HALF - 1e-6 <= y <= PT.ZIP_HALF + 1e-6]
        rows = rows[::6] if (len(rows) - 1) % 6 == 0 else rows[::6] + [rows[-1]]
        rows = rows[1:-1]          # round 3: the binding stops short of the mouth corners (they were shards)
        dup = dict(zip(pat.mouth_a, pat.mouth_b))
        mids = []
        for side in ("a", "b"):
            out = []
            for j in rows:
                v = pat.grid[j][0]
                vi = dup.get(v, v) if side == "b" else v
                nb = pat.grid[j][1] if side == "a" else pat.grid[j][ns - 1]
                q, n = L.onto(Vector(co[vi]), 0.0)
                o = Vector(co[vi]) - Vector(co[nb])
                o = (o - n * o.dot(n)).normalized()
                out.append((q, n, o))
            nrm = [n for q, n, o in out]
            bind = [q + o * 0.0010 - n * 0.0011 for q, n, o in out]
            BP.ribbon(web, bind, nrm, 0.016, 0.0050, NW, atlas)
            BP.tube(hard, [q + o * 0.0093 - n * 0.0011 for q, n, o in out], nrm, BP.rect(0.0032, 0.0022), ZC)
            if with_high:
                row = [q - o * 0.0045 + n * 0.0014 for q, n, o in out]
                info["stitches"] += BP.stitch_row(hi, row, nrm)
            mids.append(out[len(out) // 2][0])
        emp["Use_Point"] = (mids[0] + mids[1]) / 2
        info["mouth_open_m"] = round((mids[0] - mids[1]).length, 3)
    # end-seam piping (5 mm cord in the seam) round both end panels
    for j in (0, len(pat.ys) - 1):
        ring = [L.onto(Vector(co[pat.grid[j][i]]), 0.0016) for i in range(0, len(pat.ss), 10)]
        BP.tube(web, [r[0] for r in ring], [r[1] for r in ring], BP.circle(0.0025, 5), NW, closed=True)
    # D-ring tabs on the end panels
    dr = {}
    for sg in (-1, 1):
        rest = [end_rest(sg, 0.0, z) for z in arange(0.300, 0.356, 0.008)]
        pts, ups = L.path(rest, 0.0020)
        BP.ribbon(web, pts, ups, 0.038, 0.0036, NW, atlas, sewn=True)
        tack(pts, ups, 3, 0.0036, 0.026, 0.024)
        P, n = L.lay(end_rest(sg, 0.0, 0.362), 0.0040)
        ex = (L.lay(end_rest(sg, 0.012, 0.362), 0)[0] - L.lay(end_rest(sg, -0.012, 0.362), 0)[0]).normalized()
        upv = (L.lay(end_rest(sg, 0.0, 0.372), 0)[0] - L.lay(end_rest(sg, 0.0, 0.350), 0)[0]).normalized()
        d = n * 0.55 + upv * 0.85
        d = (d - ex * d.dot(ex)).normalized()
        z = ex.cross(d)
        mw = Matrix((tuple(ex), tuple(d), tuple(z))).transposed().to_4x4()
        mw.translation = P
        BP.d_ring(hard, mw)
        loop = [P + (d * math.cos(a) + z * math.sin(a)) * 0.0046 for a in [2 * math.pi * k / 6 for k in range(6)]]
        BP.tube(web, loop, [(q - P).normalized() for q in loop], BP.rrect(0.036, 0.0016, 0.0006), NW, closed=True)
        dr[sg] = (P + d * 0.030, d, ex, n)
    return sf, L, web, hard, hi, atlas, emp, info, dr, centre, cmin, cmax

def _rope_init_arc(E0, E1, bulge, length, n):
    return handle_arc(E0, E1, bulge, length, n)


def assemble(state, pat, co, low_ob, ropes, log, with_high=True, carry=None):
    """carry: a hand point (bag frame) the handles are pulled taut to, both loops through the wrap (review only)."""
    sf, L, web, hard, hi, atlas, emp, info, dr, centre, cmin, cmax = assemble_sewn(state, pat, co, low_ob, ropes, log,
                                                                                  with_high)

    def edges(pts, ups, w, t, inset=0.003):
        if not with_high:
            return
        fr = SF.frames_along(pts, ups)
        for sg in (-1, 1):
            row = [p + sd * (sg * (w / 2 - inset)) + up * (t / 2) for p, (tg, sd, up) in zip(pts, fr)]
            info["stitches"] += BP.stitch_row(hi, row, [f[2] for f in fr])

    def tack(pts, ups, k, t, w=0.026, h=0.022):
        if not with_high:
            return
        k = max(1, min(len(pts) - 2, k))
        BP.box_x(hi, pts[k] + ups[k] * (t / 2), pts[k + 1] - pts[k - 1], ups[k], w, h)

    surf = [sf]
    rr = dict(steps=ROPE["steps"], iters=ROPE["iters"], dt=ROPE["dt"], bend=ROPE["bend"], damping=ROPE["damping"])
    # ---- carry handles: two loops, roots on the harness ends; joined at their middles by the grip wrap when closed
    seg = ROPE["seg_handle"]
    nfree = int(round(ROPE["handle_free_length"] / seg))
    chains, pins, roots = [], {}, {}
    for side, s_r in ((1, S_ROOT), (-1, PT.P - S_ROOT)):
        s_lead = s_r + side * 0.030
        Q0, _ = L.lay(tube_rest(s_lead, -HY), WEB_T + 0.0016)
        R0, n0 = L.lay(tube_rest(s_r, -HY), WEB_T + 0.0016)
        Q1, _ = L.lay(tube_rest(s_lead, HY), WEB_T + 0.0016)
        R1, n1 = L.lay(tube_rest(s_r, HY), WEB_T + 0.0016)
        # round 2: the loops start leaning over the top towards the zip, so they fall flat onto it, not into an arch
        mid = (R0 + R1) / 2
        zipdir = L.lay(tube_rest(0.0, 0.0), 0.0)[0] - mid
        zipdir = Vector((zipdir.x, 0.0, 0.0)).normalized() if abs(zipdir.x) > 1e-4 else Vector((-side, 0.0, 0.0))
        rise = zipdir + Vector((0, 0, 0.35))
        if state == "open":                # the flaps lie turned out over the sides: the handles fall outward
            out = mid - centre
            rise = Vector((out.x, 0.0, 0.0)).normalized() + Vector((0, 0, 0.3))
        if carry is not None:
            rise = Vector((0, 0, 1))
        arc = handle_arc(R0, R1, rise.normalized(), ROPE["handle_free_length"], nfree)
        base = sum(len(c) for c in chains)
        chain = [Q0] + arc + [Q1]
        for k, q in ((0, Q0), (1, R0), (len(chain) - 2, R1), (len(chain) - 1, Q1)):
            pins[base + k] = q
        roots[side] = (R0, R1, n0, n1, base, len(chain))
        chains.append(chain)
    key = "handles" if carry is None else "handles_carried"
    if state == "folded" and key not in ropes:
        # folded: each loop lies flat on its own top panel, sewn at the roots, curving towards the zip; it is carried
        # by the folded fabric (mapped from the pattern), not solved as a free rope
        sol = []
        for side, s_r in ((1, S_ROOT), (-1, PT.P - S_ROOT)):
            R0, R1, n0, n1, base, cnt = roots[side]
            pts = []
            for k in range(cnt):
                f = k / (cnt - 1)
                s = s_r - side * 0.105 * math.sin(math.pi * f)
                y = -HY + 2 * HY * f
                pts.append(L.lay(tube_rest(s, y), WEB_T + 0.0016)[0])
            sol += pts
        ropes[key] = sol
    if key not in ropes:
        init = chains[0] + chains[1]
        breaks = (len(chains[0]) - 1,)
        joins = ()
        ma = len(chains[0]) // 2
        mb = len(chains[0]) + len(chains[1]) // 2
        if carry is not None:
            pins = dict(pins)
            pins[ma] = Vector(carry) + Vector((0.004, 0, 0))
            pins[mb] = Vector(carry) - Vector((0.004, 0, 0))
        elif state != "open":
            joins = ((ma, mb, 0.006),)
        ropes[key] = SF.rope(init, pins, surf, WEB_T + 0.0035, joins=joins, breaks=breaks,
                             floor=(-2.0 if carry is not None else 0.0), **rr)
        log(f"  {state}: handles solved ({len(init)} points)")
    sol = ropes[key]
    hp = {}
    for side in (1, -1):
        R0, R1, n0, n1, base, cnt = roots[side]
        pts = sol[base:base + cnt]
        c = (R0 + R1) / 2
        ups = []
        for i, p in enumerate(pts):
            radial = (p - c)
            radial = radial.normalized() if radial.length > 1e-6 else Vector((0, 0, 1))
            w = min(1.0, min(i, cnt - 1 - i) / 4.0)
            nr = n0 if i < cnt / 2 else n1
            ups.append((nr * (1 - w) + radial * w).normalized())
        BP.ribbon(web, pts, ups, WEB_W, 0.0030, NW, atlas, bottom_atlas=True)
        edges(pts, ups, WEB_W, 0.0030)
        tack(pts, ups, 1, 0.0030)
        tack(pts, ups, cnt - 2, 0.0030)
        hp[side] = (pts, ups)
    a_pts, a_ups = hp[1]
    b_pts, b_ups = hp[-1]
    ia, ib = len(a_pts) // 2, len(b_pts) // 2
    # the grip wrap: a soft padded strip (about 2.5 mm) wrapped round both handles, following their curve
    if state not in ("open", "folded"):
        wpts = [(a_pts[ia + k] + b_pts[ib + k]) / 2 for k in range(-3, 4)]
        wups = [(a_ups[ia + k] + b_ups[ib + k]).normalized() for k in range(-3, 4)]
        sec = BP.rrect(0.046, 0.011, 0.0045, 1)
    else:
        wpts = [a_pts[ia + k] for k in range(-3, 4)]
        wups = [a_ups[ia + k] for k in range(-3, 4)]
        sec = BP.rrect(0.044, 0.008, 0.0035, 1)
    c = wpts[3]
    BP.tube(web, wpts, wups, sec, FN)
    up = wups[3]
    if with_high:
        fr = SF.frames_along(wpts, wups)
        hh = max(b for a, b in sec)
        row = [p + f[2] * (hh + 0.0001) for p, f in zip(wpts, fr)]
        info["stitches"] += BP.stitch_row(hi, row, [f[2] for f in fr])
    emp["Grip_R"] = c
    info["handles_apex_above_floor_m"] = round(max(p.z for p in a_pts + b_pts), 3)
    info["handles_above_shell_max_m"] = round(max(sf.nearest(p)[2] for p in a_pts + b_pts), 3)
    # ---- shoulder strap
    if state in ("full", "open"):
        segs = ROPE["seg_strap"]
        ns_ = int(round(ROPE["strap_length"] / segs))
        key = "strap" if carry is None else "strap_carried"
        if key not in ropes:
            # the strap (with its hooks) hangs from the two D-ring apexes; it falls over the +x side
            A0, A1 = dr[-1][0], dr[1][0]
            bulge = Vector((1.0, 0.0, 0.15)) if state == "full" else Vector((1.0, 0.0, 0.10))
            init = handle_arc(A0, A1, bulge.normalized(), ROPE["strap_length"] + 0.15, ns_ + 5)
            pn = {0: A0, len(init) - 1: A1}
            ropes[key] = SF.rope(init, pn, surf, 0.0009 + 0.0035, floor=(-2.0 if carry is not None else 0.0), **rr)
            log(f"  {state}: strap solved ({len(init)} points)")
        sol = ropes[key]
        H = {}
        cut = []
        for sg, seq in ((-1, list(range(len(sol)))), (1, list(range(len(sol) - 1, -1, -1)))):
            A, d, ex, n = dr[sg]
            k = next(i for i in seq if (sol[i] - A).length >= 0.075)
            h = (sol[k] - A).normalized()
            H[sg] = (A, h, ex)
            cut.append(k)
        pts = [H[-1][0] + H[-1][1] * 0.078] + sol[cut[0]:cut[1] + 1] + [H[1][0] + H[1][1] * 0.078]
        pts = SF.resample(pts, segs)
        ups = ups_for(pts, sf, centre=None)
        BP.ribbon(web, pts, ups, 0.038, 0.0018, NW, atlas, bottom_atlas=True)
        edges(pts, ups, 0.038, 0.0018)
        for rng in (range(0, 4), range(len(pts) - 4, len(pts))):
            dp = [pts[i] + ups[i] * 0.0019 for i in rng]
            du = [ups[i] for i in rng]
            BP.ribbon(web, dp, du, 0.038, 0.0018, NW)
            tack(dp, du, 1, 0.0018)
        for sg in (-1, 1):
            A, h, ex = H[sg]
            zz = (ex - h * ex.dot(h)).normalized()
            xx = h.cross(zz)
            mw = Matrix((tuple(xx), tuple(h), tuple(zz))).transposed().to_4x4()
            mw.translation = A
            BP.snap_hook(hard, mw)
        k = 11
        fr = SF.frames_along(pts, ups)
        tg, sd, up = fr[k]
        mw = Matrix((tuple(sd), tuple(tg), tuple(up))).transposed().to_4x4()
        mw.translation = pts[k] + up * 0.0032
        BP.slide_buckle(hard, mw)
        dp = [pts[i] + ups[i] * 0.0021 for i in range(k - 3, k + 6)]
        BP.ribbon(web, dp, [ups[i] for i in range(k - 3, k + 6)], 0.038, 0.0018, NW)
        info["strap_length_m"] = round(SF.length(pts), 3)
    else:
        info.update(folded_strap(co, L, web, hard, hi, atlas, sf, low_ob, info, with_high))
    # ---- a fraying edge: loose threads where the base corner piping has worn through (end_neg, +x base corner)
    nthreads = 0 if state == "folded" else 5
    j0 = 0
    i_s = min(range(len(pat.ss)), key=lambda i: abs(pat.ss[i] - 0.585))
    p0, n0 = L.onto(Vector(co[pat.grid[j0][i_s]]), 0.0026)
    n0_ = n0
    p1, _ = L.onto(Vector(co[pat.grid[j0][i_s + 1]]), 0.0026)
    tg = (p1 - p0).normalized()
    for k in range(nthreads):
        o = (_hash(k) - 0.5) * 0.016
        ln = 0.006 + 0.010 * _hash(k, 3.1)
        curl = (_hash(k, 7.7) - 0.5) * 2.0
        dirv = (n0 * 0.7 + Vector((0, 0, 0.15)) + tg * curl * 0.4).normalized()    # round 3: never under the floor
        side = dirv.cross(tg).normalized()
        pts = [p0 + tg * o + dirv * (ln * f) + side * (0.003 * curl * f * f) for f in (0.0, 0.5, 1.0)]
        BP.tube(web, pts, [side] * 3, BP.circle(0.00035, 3), NW)
    info["fray"] = "5 loose threads, 6 to 16 mm, at the +x base corner piping of the -y end panel"
    R0, R1, n0, n1, _, _ = roots[1]
    info["points"] = {"handle_root": [list(R0), list(n0)], "d_ring": [list(dr[-1][0]), list(dr[-1][3])],
                      "base_corner": [list(p0), list(n0_)], "zip": [list(emp["Use_Point"]), list(L.onto(emp["Use_Point"], 0)[1])]}
    info["ropes"] = dict(ROPE)
    return web, hard, hi, emp, info


def folded_strap(co, L, web, hard, hi, atlas, sf, low_ob, info, with_high):
    """The shoulder strap wrapped once round the middle of the folded pack, the end layered over the start on top,
    the tail laid back along the top with its snap hook; the other hook lies at the start of the wrap."""
    vs = [low_ob.matrix_world @ v.co for v in low_ob.data.vertices] if low_ob is not None else [Vector(c) for c in co]
    fs = [tuple(p.vertices) for p in low_ob.data.polygons] if low_ob is not None else None
    bvh = BVHTree.FromPolygons(vs, fs) if fs else sf.bvh_def
    mn = Vector([min(v[i] for v in vs) for i in range(3)])
    mx = Vector([max(v[i] for v in vs) for i in range(3)])
    x_s = (mn.x + mx.x) / 2 + 0.03
    c = Vector((x_s, (mn.y + mx.y) / 2, (mn.z + mx.z) / 2))
    loop, ups = [], []
    for k in range(0, 30 + 4):
        a = math.radians(90 - k * 12)
        dv = Vector((0.0, math.cos(a), math.sin(a)))
        loc, n, _, _ = bvh.ray_cast(c, dv)
        if loc is None:
            continue
        layer = 1 if k >= 30 else 0
        loop.append(loc + n * (0.0012 + layer * 0.0020))
        ups.append(n)
    BP.ribbon(web, loop, ups, 0.038, 0.0018, NW, atlas, bottom_atlas=True)
    tail, tups = [loop[-1]], [ups[-1]]
    for t in arange(0.02, 0.20, 0.02):
        q = Vector((loop[-1].x + t, loop[-1].y + 0.004 * t, mx.z + 0.05))
        loc, n, _, _ = bvh.ray_cast(q, Vector((0, 0, -1)))
        if loc is not None:
            tail.append(loc + n * 0.0013)
            tups.append(n)
    BP.ribbon(web, tail, tups, 0.038, 0.0018, NW, atlas)
    for p, u, nx in ((loop[1], ups[1], loop[3]), (tail[-1], tups[-1], tail[-3])):
        # the hooks lie flat on the strap, pointing back along it (tucked inside the outline)
        h = (nx - p).normalized()
        h = (h - u * h.dot(u)).normalized()
        xx = h.cross(u)
        mw = Matrix((tuple(xx), tuple(h), tuple(u))).transposed().to_4x4()
        mw.translation = p + u * 0.0045
        BP.snap_hook(hard, mw)
    fr = SF.frames_along(loop, ups)
    k = len(loop) // 2
    tg, sd, up = fr[k]
    mw = Matrix((tuple(sd), tuple(tg), tuple(up))).transposed().to_4x4()
    mw.translation = loop[k] + up * 0.0012
    BP.slide_buckle(hard, mw)
    return {"strap_wrap_x_m": round(x_s, 3), "strap_shown_m": round(SF.length(loop) + SF.length(tail), 3),
            "grip_r": tuple(loop[-3])}