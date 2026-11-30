"""Batch 24 vehicle specs, round 7 rebuild (docs/level/L1_block.json `vehicles`): V01 panel van, V02 estate,
V03 hatchback, V04 small saloon. Generic 2010s European cars of this batch's own design: no maker's grille pattern,
light signature, badge or name; plates carry invented registrations (DR..), which no real plate uses with a game title.
Sizes are the JSON boxes (width x, height y, length z, Unity), except the van's height (2.5 m high roof, as the image
shows; the JSON's 1.97 m was a grey-box placeholder, integrator ruling).

Model frame: x right, y forward, z up; s = y + L/2 is the distance from the rear end. Every body is built by body.py
(hull and greenhouse surfaces) and finished here: grooves and recesses cut by exact booleans, lamps as lens over
reflector with the bulb area alone on the emitter part, wheels, cabin and fittings.
"""

import math

from mathutils import Matrix, Vector
from mathutils import noise as mnoise

from drylib import rig as RG
import body as BD
import geom as G
import parts as PT

DARK = "Plastic_Dark"
TRIM = "Fabric_Nylon"
CHROME = "Stainless_Brushed"

# ---------------------------------------------------------------- dirt (Wear vertex colour: R chips, B road film)


def make_wear(sp):
    L = sp["L"]
    axles = sp["axles"]

    def wear(short, p, n, convex, up):
        s = p.y + L / 2
        z = p.z
        h = RG.hash01(p, 3.1)
        h2 = 0.5 + 0.5 * mnoise.noise(Vector((p.x * 1.7, p.y * 1.7, p.z * 1.7)))
        if short.startswith("Wheel"):
            r = math.hypot(p.z - sp["wheel"]["R"], 0.0)
            return (0.0, 0.0, 0.35 + 0.35 * h2, 0.0)
        if short in ("Glass",):
            return (0.0, 0.0, G.clamp((0.75 - z) * 0.4) + 0.08 * h2, 0.0)
        b = G.clamp((0.70 - z) / 0.48) ** 1.25 * 0.85
        for sa in axles:
            d = sa - s
            if 0.18 < d < 0.95 and z < 0.80:
                b = max(b, (1 - abs(d - 0.45) / 0.55) * G.clamp((0.85 - z) / 0.5) * 0.9)
        if s < 0.30 and z < 1.3:
            b = max(b, 0.30 * G.clamp((1.3 - z) / 0.8) * (0.6 + 0.4 * h2))
        if up > 0.65:
            b = max(b, 0.06 + 0.08 * h2)
        b *= sp.get("grime", 1.0)
        b = G.clamp(b * (0.75 + 0.5 * h2))
        r = 0.6 if (n.y > 0.4 and z < 0.75 and h > 0.94 and s > L - 0.5) else 0.0
        return (r, 0.0, b, 0.0)
    return wear

# ---------------------------------------------------------------- shared assembly


def hull_slot(sp, hull, house):
    paint = sp["paint"]
    tub_slot = sp.get("tub_slot", lambda s, z: DARK)

    def fn(lab, s, y, z, c):
        if lab in ("under", "well", "welltop", "tuck"):
            if (s < hull.s0r or s > hull.s0f) and z > 0.28:
                return paint
            return DARK
        for (a, b, z0, z1, slot) in sp.get("hull_zones", ()):
            if a < s < b and z0 < z < z1:
                return slot
        if lab == "deck":
            if c > 0.3:
                return tub_slot(s, z)
            for a, b in sp.get("dark_deck", ()):
                if a < s < b:
                    return DARK
            if house.sr + 0.01 < s < house.sf - 0.01:
                hs = hull.at(s)
                if y < hs["yc"] - house.inset - 0.012:
                    return DARK
            return paint
        return paint
    return fn


def grooves(sp, hsurf):
    L = sp["L"]
    out = []
    for g in sp.get("grooves", ()):
        kind = g[0]
        if kind == "side":
            for side in g[2]:
                out.append(PT.groove(hsurf, PT.side_pts(L, side, g[1]), (side, 0, 0)))
        elif kind == "top":
            for side in (1, -1):
                pts = [Vector((side * x, s - L / 2, 1.2)) for s, x in g[1]]
                out.append(PT.groove(hsurf, pts, (0, 0, 1)))
        elif kind == "rear":
            pts = [Vector((x, -L / 2, z)) for x, z in g[1]]
            out.append(PT.groove(hsurf, pts, (0, -1, 0)))
        elif kind == "front":
            pts = [Vector((x, L / 2, z)) for x, z in g[1]]
            out.append(PT.groove(hsurf, pts, (0, 1, 0)))
        elif kind == "flap":
            side, s0, z0, w, h = g[1:6]
            loop = PT.rounded_loop_side(L, side, s0, z0, w, h, 0.03)
            out.append(PT.groove(hsurf, loop, (side, 0, 0), closed=True, w=0.0035))
    return out


def features(sp, hsurf, cutters, body, emit):
    L = sp["L"]
    for f in sp.get("features", ()):
        o = Vector(f["origin"])
        o.y += L / 2 if o.y >= 0 else -L / 2
        fr0 = PT.Frame2D(o, f["d"])
        frames = [fr0, fr0.mirrored()] if f.get("mirror", True) else [fr0]
        for fr in frames:
            cutters.append(PT.recess(hsurf, fr, f["outline"], f["depth"], f["recess"]))
            if f.get("lens"):
                body.append(PT.lens(hsurf, fr, f["outline"], f["lens"]))
            for e in f.get("emit", ()):
                kind = e[0]
                if kind == "disc":
                    _, a, b, r, part, slot = e
                    emit.setdefault(part, []).append(PT.disc(hsurf, fr, a, b, r, f["depth"], slot))
                    body.append(PT.bowl(hsurf, fr, a, b, r, f["depth"], f.get("bowl", CHROME)))
                elif kind == "bar":
                    _, a0, b0, a1, b1, wdt, part, slot = e
                    p0 = PT.project(hsurf, fr, a0, b0)[0] - fr.d * (f["depth"] - 0.006)
                    p1 = PT.project(hsurf, fr, a1, b1)[0] - fr.d * (f["depth"] - 0.006)
                    emit.setdefault(part, []).append(G.bar(p0, p1, wdt, 0.006, slot, up=fr.d, r=0.002))
            if f.get("slats"):
                a0, a1, bs = f["slats"]
                body.append(PT.slats(hsurf, fr, a0, a1, bs, f["depth"]))


def interior(sp, hull):
    L = sp["L"]
    c = sp["cabin"]
    out = G.Mesh()
    zf = c["floor"]
    for x in (c["seat_x"], -c["seat_x"]):
        out.merge(PT.seat(x, c["front_s"] - L / 2, zf, w=c.get("seat_w", 0.50)))
    if c.get("rear_s"):
        out.merge(PT.bench(c["rear_s"] - L / 2, zf + 0.02, c["bench_w"], c.get("heads", (-0.42, 0.42))))
    d0, d1 = c["dash"]
    zb = hull.zb(d0)
    out.merge(PT.dash(d0 - L / 2, d1 - L / 2, hull.side_y(d0, zb) - 0.13, zb - 0.38, zb + c.get("dash_up", 0.03),
                      c["seat_x"]))
    if c.get("shelf"):
        s0, s1, z = c["shelf"]
        w = hull.side_y((s0 + s1) / 2, z) - 0.13
        out.merge(G.rbox((w, (s1 - s0) / 2, 0.008), 0.006, DARK,
                         mat=Matrix.Translation((0, (s0 + s1) / 2 - L / 2, z)), m=1))
    return out


def core_of(meshes):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for m in meshes:
        if m is None or not m.v:
            continue
        a, b = m.bounds()
        for i in range(3):
            mn[i] = min(mn[i], a[i])
            mx[i] = max(mx[i], b[i])
    return mn, mx


EMIT = (("Lamp_Head", "Emit_Car_Head"), ("Lamp_Tail", "Emit_Car_Tail"), ("Lamp_Indicator", "Emit_Car_Indicator"))


def make(sp):
    L, W, H = sp["L"], sp["W"], sp["H"]
    rig = RG.Rig(sp["model"], sp["model"], sp["role"], kind="prop", front=(0, 1, 0))
    rig.spec = sp
    rig.moving = []
    rig.meshes = {}
    rig.cores = {}
    hull = BD.Hull(sp)
    house = BD.House(sp, hull)
    rig.hull, rig.house = hull, house
    hmesh = hull.build(hull_slot(sp, hull, house))
    hsurf = G.Surf(hmesh)
    gparts, gsurf_mesh = BD.house_parts(house, sp["paint"], sp.get("trim", TRIM))
    gsurf = G.Surf(gsurf_mesh)
    rig.hsurf, rig.gsurf = hsurf, gsurf
    cutters = grooves(sp, hsurf)
    body = []
    emit = {}
    features(sp, hsurf, cutters, body, emit)
    hcut = G.boolean(hmesh, cutters, {})
    rig.hull_tris_before = hmesh.tris()
    body_core = [hcut, gparts["body"], gparts["glass"]]
    body += [hcut, gparts["body"]]
    stats = {"hull": hmesh.tris(), "hull_cut": hcut.tris(), "cutters": sum(c.tris() for c in cutters),
             "house_body": gparts["body"].tris() if gparts["body"] else 0,
             "glass": gparts["glass"].tris() if gparts["glass"] else 0,
             "features": sum(m.tris() for m in body[:-2] if m is not None)}
    hb = hcut.bounds()
    stats["hull_bounds"] = [round(x, 3) for x in tuple(hb[0]) + tuple(hb[1])]
    gb = gparts["body"].bounds()
    stats["house_bounds"] = [round(x, 3) for x in tuple(gb[0]) + tuple(gb[1])]
    ib = interior(sp, hull)
    stats["interior"] = ib.tris()
    body.append(ib)
    n0 = sum(m.tris() for m in body if m is not None)
    sp["details"](rig, sp, hull, house, hsurf, gsurf, body, emit)
    stats["details"] = sum(m.tris() for m in body if m is not None) - n0
    rig.stats = stats
    B = rig.part("Body", note="painted shell with grooved shut lines, cabin, lenses, reflectors and fittings (static)")
    rig.meshes["Body"] = G.join([m for m in body if m is not None])
    Gp = rig.part("Glass", parent=B, note="glazing with real thickness and black frit (static, transparent in Unity)")
    rig.meshes["Glass"] = gparts["glass"]
    rig.cores["Glass"] = core_of([gparts["glass"]])
    for name, slot in EMIT:
        P_ = rig.part(name, parent=B, note=f"bulb areas behind the lenses, emitter {slot}, off by default",
                      emitter=dict(slot=slot, state="off by default"))
        rig.meshes[name] = G.join(emit.get(name, []))
        rig.cores[name] = core_of([])
    w = sp["wheel"]
    for sa, tag in ((sp["axles"][1], "F"), (sp["axles"][0], "R")):
        for side in (1, -1):
            c = (side * w["x"], sa - L / 2, w["R"])
            P_ = rig.part(f"Wheel_{tag}{'R' if side > 0 else 'L'}", parent=B, loc=c,
                          note="tyre, wheel, hub and brake disc; pivot on the axle, turns about local x")
            rig.meshes[P_.short] = PT.wheel(c, side, w)
            rig.cores[P_.short] = core_of([rig.meshes[P_.short]])
            rig.moving.append(dict(part=P_.name, kind="spin", axis_model=(1, 0, 0), pivot_model=c))
    for fn in sp.get("late", ()):
        fn(rig, sp, hull, house, gparts, B)
    rig.cores["Body"] = core_of(body_core + rig.__dict__.get("extra_core", []))
    rig.wear = make_wear(sp)
    rig.footprint = ((-W / 2, -L / 2, 0.0), (W / 2, L / 2, H))
    rig.builder = f"docs/level/L1_block.json vehicles {sp['id']} size" + (" (height from the image)"
                                                                          if sp.get("H_note") else "")
    return rig

# ---------------------------------------------------------------- per-car details


def car_details(rig, sp, hull, house, hsurf, gsurf, body, emit):
    L = sp["L"]
    d = sp["fit"]
    paint = sp["paint"]
    for side in (1, -1):
        s = d["mirror_s"]
        hs = hull.at(s)
        base = Vector((side * (hs["yc"] - 0.03), s - L / 2, hs["zb"] + 0.02))
        m, c, hw = PT.mirror(base, side, paint)
        body.append(m)
        rep = c + Vector((side * hw[0] * 0.55, hw[1] * 0.75, -hw[2] * 0.72))
        emit.setdefault("Lamp_Indicator", []).append(
            G.rbox((0.035, 0.012, 0.006), 0.005, "Emit_Car_Indicator", mat=Matrix.Translation(rep), m=1))
        for (hs_, hz) in d["handles"]:
            body.append(PT.handle(hsurf, L, side, hs_, hz, paint))
        # arch lips: a rolled edge round each arch
        for sa in sp["axles"]:
            pts = []
            Ra = hull.Ra
            for k in range(17):
                a = math.pi * k / 16
                pts.append(Vector((side * 1.5, sa + Ra * math.cos(a) - L / 2, hull.R + Ra * math.sin(a) + 0.004)))
            P_, N_ = hsurf.snap_line(pts, guess_dir=(side, 0, 0), step=0.02)
            Rv = [((p - Vector((p.x, sa - L / 2, hull.R)))).normalized() for p in P_]
            m = G.Mesh()
            ring = []
            for p, n, r in zip(P_, N_, Rv):
                q = [p - r * 0.004 - n * 0.006, p + r * 0.030 - n * 0.002, p + r * 0.030 + n * 0.004,
                     p + r * 0.004 + n * 0.009, p - r * 0.004 + n * 0.006]
                ring.append(q)
            m = G.loft(ring, lambda i, j: paint, closed=True, end0=paint, end1=paint).outward()
            body.append(m)
        # brake calipers (static, on the body)
        for sa in sp["axles"]:
            w = sp["wheel"]
            cx = side * (w["x"] - w["tw"] * 0.30)
            a = math.radians(140)
            c = Vector((cx, sa - L / 2 + 0.13 * math.cos(a) * -1, w["R"] + 0.13 * math.sin(a)))
            body.append(G.rbox((0.025, 0.05, 0.035), 0.012, "Steel_Painted", mat=Matrix.Translation(c), m=1))
    # wipers on the windscreen
    for blade in d["wipers"]:
        body.append(PT.wiper(gsurf, blade, L))
    # plates
    body.append(PT.plate(hsurf, L, True, 0.0, d["plate_f"], sp["reg"], "Plastic_White"))
    body.append(PT.plate(hsurf, L, False, 0.0, d["plate_r"], sp["reg"], "Plate_Yellow"))
    # exhaust
    ex = Vector((d.get("exhaust_x", -0.50), -L / 2 + 0.10, 0.26))
    body.append(G.cyl(ex + Vector((0, -0.04, 0)), ex + Vector((0, 0.25, 0)), 0.032, CHROME, segs=14))
    body.append(G.cyl(ex + Vector((0, -0.035, 0)), ex + Vector((0, 0.10, 0)), 0.026, DARK, segs=14))
    # shark-fin aerial
    s_a = d["aerial_s"]
    zr = house.roof(s_a)
    fin = G.rbox((0.03, 0.08, 0.03), 0.028, DARK, mat=Matrix.Translation((0, s_a - L / 2, zr + 0.02)), m=2,
                 deform=lambda p: Vector((p.x * (1 - 0.5 * max(0.0, p.z / 0.03)), p.y + 0.6 * max(0.0, p.z),
                                          p.z * (0.6 + 0.8 * max(0.0, (p.y + 0.08) / 0.16)))))
    body.append(fin)
    # roof spoiler over the tailgate (hatch, estate)
    if d.get("spoiler"):
        s0, s1, half = d["spoiler"]
        z = house.roof(s1)
        body.append(G.rbox((half, (s1 - s0) / 2, 0.022), 0.02, paint,
                           mat=Matrix.Translation((0, (s0 + s1) / 2 - L / 2, z - 0.006)), m=2,
                           deform=lambda p: Vector((p.x, p.y, p.z - 0.05 * max(0.0, -p.y / 0.1)))))
    # high-level brake light
    if d.get("hlbl"):
        s_, z_ = d["hlbl"]
        emit.setdefault("Lamp_Tail", []).append(
            G.rbox((0.12, 0.008, 0.009), 0.006, "Emit_Car_Tail", mat=Matrix.Translation((0, s_ - L / 2, z_)), m=1))
    # roof rails and bars (estate)
    if d.get("rails"):
        xr, s0, s1 = d["rails"]
        for side in (1, -1):
            pts = []
            for k in range(4):
                s = s0 + (s1 - s0) * k / 3
                zr = house.roof(s) - 0.03 * (xr / 0.7) ** 2
                lift = 0.058 if 0 < k < 3 else 0.02
                pts.append(Vector((side * xr, s - L / 2, zr + lift)))
            for a, b in zip(pts, pts[1:]):
                body.append(G.bar(a, b, 0.028, 0.026, "Aluminium_Cast", r=0.01))
            for k in (0, 3):
                body.append(G.rbox((0.018, 0.05, 0.025), 0.012, DARK, mat=Matrix.Translation(pts[k]), m=1))
            rig.extra_core = getattr(rig, "extra_core", []) + [G.Mesh().merge(G.bar(pts[1], pts[2], 0.028, 0.026, DARK))]
        for s in d.get("bars", ()):
            zr = house.roof(s)
            body.append(G.bar((-xr, s - L / 2, zr + 0.075), (xr, s - L / 2, zr + 0.075), 0.03, 0.03, DARK, r=0.012))
            for side in (1, -1):
                body.append(G.rbox((0.03, 0.04, 0.02), 0.012, DARK,
                                   mat=Matrix.Translation((side * xr, s - L / 2, zr + 0.068)), m=1))
    # interior mirror
    s_im = house.g["s_rf"] - 0.10
    z_im = house.roof(s_im) - 0.10
    body.append(G.rbox((0.12, 0.015, 0.035), 0.012, DARK, mat=Matrix.Translation((0, s_im - L / 2, z_im)), m=1))


def car_common_features(fr):
    """Headlamp, indicator, tail lamp, grille and lower intake, from per-car numbers."""
    f = []
    h = fr["head"]
    f.append(dict(origin=h["o"], d=h["d"], outline=h["outline"], depth=0.055, recess=CHROME, lens="Lens_Clear",
                  emit=[("disc", h["bulbs"][0][0], h["bulbs"][0][1], 0.030, "Lamp_Head", "Emit_Car_Head"),
                        ("disc", h["bulbs"][1][0], h["bulbs"][1][1], 0.026, "Lamp_Head", "Emit_Car_Head"),
                        ("disc", h["ind"][0], h["ind"][1], 0.018, "Lamp_Indicator", "Emit_Car_Indicator")]))
    t = fr["tail"]
    f.append(dict(origin=t["o"], d=t["d"], outline=t["outline"], depth=0.04, recess=DARK, lens="Lens_Red",
                  bowl=DARK,
                  emit=[("disc", t["bulbs"][0][0], t["bulbs"][0][1], 0.028, "Lamp_Tail", "Emit_Car_Tail"),
                        ("disc", t["bulbs"][1][0], t["bulbs"][1][1], 0.022, "Lamp_Tail", "Emit_Car_Tail")]))
    for key in ("grille", "intake"):
        g = fr.get(key)
        if g:
            f.append(dict(origin=g["o"], d=g["d"], outline=g["outline"], depth=g.get("depth", 0.04), recess=DARK,
                          mirror=False, slats=g.get("slats")))
    return f


def rr(w, h, r, cx=0.0, cy=0.0, skew=0.0):
    return G.rounded_rect(w, h, r, 3, cx, cy, skew)

# ---------------------------------------------------------------- V02 estate


ESTATE = dict(
    id="V02", model="SM_L1_Vehicles_Estate", role="parked estate with roof rails and bars, dark grey (quay bay west; "
    "the tutorial speaker's car, a scouting stand inside it)",
    L=4.80, W=1.85, H=1.48, paint="Paint_Car_DarkGrey", reg="DR17 RUN",
    axles=(1.02, 3.82), wheel=dict(R=0.318, tw=0.215, rim=0.216, x=0.78, spokes=10, style="twin", rim_slot="Paint_Wheel_Silver"),
    hull=dict(
        Wh=[(0.22, 0.905), (0.8, 0.922), (1.3, 0.925), (3.5, 0.925), (4.0, 0.915), (4.48, 0.895)],
        z_floor=0.17, z_sill=0.25, z_mid=0.52, tuck=0.035, lean=0.022, crease_k=0.55, eps=0.008, z_fix=0.73,
        zs=[(0.22, 0.875), (2.0, 0.85), (3.6, 0.83), (4.48, 0.745)],
        zb=[(0.22, 0.955), (0.9, 0.985), (1.6, 0.985), (3.0, 0.965), (3.45, 0.955), (3.70, 0.915), (4.48, 0.80)],
        zd=[(0.22, 0.975), (0.9, 1.0), (3.0, 0.99), (3.45, 0.98), (3.75, 0.945), (4.48, 0.83)],
        rf=[(0.22, 0.05), (3.4, 0.05), (3.7, 0.03), (4.48, 0.025)],
        tub=[(0.24, 0.0), (0.42, 1.0), (3.18, 1.0), (3.38, 0.0)],
        ztub=[(0.3, 0.56), (1.3, 0.56), (1.6, 0.40)],
        cap_r=dict(L=0.22, ny=3.4, nz=6.0, zc=0.60, rake=0.25), cap_f=dict(L=0.36, ny=2.9, nz=4.5, zc=0.50, rake=0.45),
        breaks=(3.40, 3.50, 3.62, 0.42, 0.24), step=0.19),
    house=dict(
        s_r=0.08, s_f=3.64, s_rf=2.62, s_rr=0.34,
        roof=[(0.08, 0.90), (0.12, 1.10), (0.22, 1.32), (0.34, 1.405), (0.6, 1.425), (1.6, 1.43), (2.4, 1.425),
              (2.62, 1.40), (2.95, 1.25), (3.30, 1.09), (3.64, 0.95)],
        crown=0.03, tumble=22.0, rr=0.065, bow=0.012, inset=0.035, sink=0.03,
        windows=[(2.44, 3.64, dict(sail=0.12)), (1.36, 2.32), (0.48, 1.24)],
        pillars=[(2.32, 2.44, "black"), (1.24, 1.36, "black")],
        dense=[(2.55, 3.64, 0.08), (0.08, 0.40, 0.06)], step=0.15),
    dark_deck=[(3.48, 3.66)],
    grooves=[("side", [(3.40, 0.31), (3.40, 0.975)], (1, -1)), ("side", [(2.38, 0.31), (2.38, 0.995)], (1, -1)),
             ("side", [(1.30, 0.995), (1.30, 0.74), (1.36, 0.62), (1.44, 0.52), (1.47, 0.31)], (1, -1)),
             ("side", [(1.47, 0.31), (3.40, 0.31)], (1, -1)),
             ("top", [(3.58, 0.80), (4.22, 0.76), (4.34, 0.64), (4.39, 0.35), (4.40, 0.0)]),
             ("rear", [(-0.66, 0.965), (-0.66, 0.67), (-0.62, 0.63), (0.62, 0.63), (0.66, 0.67), (0.66, 0.965)]),
             ("front", [(-0.70, 0.565), (0.70, 0.565)]),
             ("flap", 1, 0.66, 0.84, 0.17, 0.12)],
    features=car_common_features(dict(
        head=dict(o=(0.62, 0.15, 0.695), d=(0.38, 1.0, 0.08),
                  outline=[(-0.17, -0.045), (0.12, -0.06), (0.26, -0.035), (0.28, 0.05), (0.12, 0.062),
                           (-0.19, 0.035)], bulbs=[(-0.08, 0.0), (0.05, 0.0)], ind=(0.19, 0.0)),
        tail=dict(o=(0.76, -0.15, 0.83), d=(0.60, -1.0, 0.0),
                  outline=[(-0.15, -0.05), (0.18, -0.055), (0.24, 0.05), (-0.15, 0.06)],
                  bulbs=[(-0.06, 0.0), (0.10, 0.0)]),
        grille=dict(o=(0.0, 0.2, 0.665), d=(0.0, 1.0, 0.12), outline=[(-0.31, 0.048), (0.31, 0.048), (0.26, -0.05), (-0.26, -0.05)], depth=0.04,
                    slats=(-0.28, 0.28, (-0.02, 0.018))),
        intake=dict(o=(0.0, 0.2, 0.33), d=(0.0, 1.0, -0.15), outline=rr(1.0, 0.12, 0.05), depth=0.045,
                    slats=(-0.48, 0.48, (-0.02, 0.025))))),
    fit=dict(mirror_s=3.38, handles=((2.56, 0.865), (1.50, 0.885)), plate_f=0.475, plate_r=0.76,
             wipers=[[(0.68, 3.47), (0.08, 3.53)], [(0.0, 3.48), (-0.62, 3.55)]], aerial_s=0.55,
             spoiler=(0.12, 0.30, 0.56), hlbl=(0.30, 1.40), rails=(0.60, 0.45, 2.55), bars=(0.90, 2.05)),
    cabin=dict(floor=0.40, seat_x=0.38, front_s=2.62, rear_s=1.72, bench_w=1.30, dash=(3.22, 3.58),
               shelf=(0.40, 1.45, 0.985), heads=(-0.45, 0.0, 0.45)),
    details=car_details,
)
ESTATE["fit"]["spoiler"] = (0.29, 0.42, 0.56)

# ---------------------------------------------------------------- V03 hatchback

HATCH = dict(
    id="V03", model="SM_L1_Vehicles_Hatchback", role="parked five-door hatchback, silver (quay bay east)",
    L=4.35, W=1.80, H=1.50, paint="Paint_Car_Silver", reg="DR13 HAT",
    axles=(0.80, 3.45), wheel=dict(R=0.316, tw=0.205, rim=0.203, x=0.7625, spokes=5, spoke_w=(0.05, 0.07), rim_slot="Paint_Wheel_Silver"),
    hull=dict(
        Wh=[(0.18, 0.88), (0.7, 0.897), (1.1, 0.90), (3.1, 0.90), (3.6, 0.892), (4.03, 0.873)],
        z_floor=0.17, z_sill=0.25, z_mid=0.52, tuck=0.035, lean=0.022, crease_k=0.55, eps=0.008, z_fix=0.73,
        zs=[(0.18, 0.885), (1.8, 0.86), (3.2, 0.83), (4.03, 0.75)],
        zb=[(0.18, 0.985), (0.7, 1.005), (1.5, 0.995), (2.6, 0.975), (3.0, 0.96), (3.25, 0.925), (4.03, 0.81)],
        zd=[(0.18, 1.0), (1.5, 1.0), (2.6, 0.99), (3.0, 0.985), (3.30, 0.95), (4.03, 0.84)],
        rf=[(0.18, 0.045), (3.0, 0.05), (3.3, 0.03), (4.03, 0.025)],
        tub=[(0.24, 0.0), (0.40, 1.0), (2.85, 1.0), (3.05, 0.0)],
        ztub=[(0.3, 0.58), (0.9, 0.58), (1.2, 0.40)],
        cap_r=dict(L=0.18, ny=3.4, nz=6.0, zc=0.60, rake=0.25), cap_f=dict(L=0.36, ny=2.9, nz=4.5, zc=0.50, rake=0.45),
        breaks=(3.02, 3.10, 3.20, 0.40, 0.24)),
    house=dict(
        s_r=0.10, s_f=3.22, s_rf=2.30, s_rr=0.47,
        roof=[(0.10, 0.93), (0.15, 1.12), (0.25, 1.30), (0.45, 1.41), (0.80, 1.475), (1.30, 1.50), (1.9, 1.495),
              (2.15, 1.475), (2.30, 1.44), (2.65, 1.25), (2.95, 1.10), (3.22, 0.955)],
        crown=0.03, tumble=22.0, rr=0.065, bow=0.012, inset=0.035, sink=0.03,
        windows=[(2.12, 3.22, dict(sail=0.11)), (1.16, 2.00), (0.76, 1.02)],
        pillars=[(2.00, 2.12, "black"), (1.02, 1.16, "black")],
        dense=[(2.25, 3.22, 0.06), (0.08, 0.45, 0.045)], step=0.11),
    dark_deck=[(3.08, 3.24)],
    grooves=[("side", [(3.03, 0.31), (3.03, 0.965)], (1, -1)), ("side", [(2.06, 0.31), (2.06, 0.985)], (1, -1)),
             ("side", [(1.12, 1.0), (1.12, 0.74), (1.18, 0.62), (1.25, 0.52), (1.28, 0.31)], (1, -1)),
             ("side", [(1.28, 0.31), (3.03, 0.31)], (1, -1)),
             ("top", [(3.16, 0.78), (3.82, 0.74), (3.92, 0.62), (3.97, 0.33), (3.98, 0.0)]),
             ("rear", [(-0.64, 0.995), (-0.64, 0.69), (-0.60, 0.65), (0.60, 0.65), (0.64, 0.69), (0.64, 0.995)]),
             ("front", [(-0.68, 0.565), (0.68, 0.565)]),
             ("flap", 1, 0.52, 0.85, 0.16, 0.115)],
    features=car_common_features(dict(
        head=dict(o=(0.60, 0.15, 0.70), d=(0.38, 1.0, 0.08),
                  outline=[(-0.16, -0.045), (0.10, -0.06), (0.24, -0.035), (0.26, 0.05), (0.10, 0.06),
                           (-0.18, 0.035)], bulbs=[(-0.09, 0.0), (0.04, 0.0)], ind=(0.18, 0.0)),
        tail=dict(o=(0.74, -0.15, 0.86), d=(0.60, -1.0, 0.0),
                  outline=[(-0.13, -0.05), (0.17, -0.06), (0.22, 0.055), (-0.13, 0.06)],
                  bulbs=[(-0.05, 0.0), (0.09, 0.0)]),
        grille=dict(o=(0.0, 0.2, 0.665), d=(0.0, 1.0, 0.12), outline=[(-0.30, 0.045), (0.30, 0.045), (0.25, -0.045), (-0.25, -0.045)], depth=0.04,
                    slats=(-0.27, 0.27, (-0.02, 0.016))),
        intake=dict(o=(0.0, 0.2, 0.33), d=(0.0, 1.0, -0.15), outline=rr(0.96, 0.13, 0.05), depth=0.045,
                    slats=(-0.46, 0.46, (-0.025, 0.025))))),
    fit=dict(mirror_s=2.99, handles=((2.24, 0.875), (1.27, 0.895)), plate_f=0.48, plate_r=0.79,
             wipers=[[(0.66, 3.06), (0.08, 3.12)], [(0.0, 3.07), (-0.60, 3.14)]], aerial_s=0.70,
             spoiler=(0.43, 0.57, 0.55), hlbl=(0.44, 1.405)),
    cabin=dict(floor=0.40, seat_x=0.37, front_s=2.28, rear_s=1.40, bench_w=1.25, dash=(2.86, 3.18),
               shelf=(0.36, 0.95, 1.0), heads=(-0.42, 0.42)),
    details=car_details,
)

# ---------------------------------------------------------------- V04 small saloon

SALOON = dict(
    id="V04", model="SM_L1_Vehicles_Saloon", role="parked small saloon, dark (Canal Side bay north)",
    L=4.45, W=1.75, H=1.45, paint="Paint_Car_Dark", reg="DR11 KEY",
    axles=(0.92, 3.57), wheel=dict(R=0.31, tw=0.195, rim=0.19, x=0.7425, spokes=10, style="twin", rim_slot="Paint_Wheel_Silver",
                                   spoke_w=(0.024, 0.032)),
    hull=dict(
        Wh=[(0.24, 0.858), (0.8, 0.872), (1.2, 0.875), (3.2, 0.875), (3.7, 0.867), (4.13, 0.85)],
        z_floor=0.17, z_sill=0.25, z_mid=0.52, tuck=0.032, lean=0.02, crease_k=0.5, eps=0.008, z_fix=0.72,
        zs=[(0.24, 0.86), (1.8, 0.845), (3.3, 0.82), (4.13, 0.745)],
        zb=[(0.24, 0.955), (0.7, 0.975), (1.4, 0.975), (2.7, 0.96), (3.12, 0.945), (3.32, 0.915), (4.13, 0.80)],
        zd=[(0.24, 0.97), (0.7, 0.995), (1.4, 0.99), (2.7, 0.98), (3.15, 0.97), (3.38, 0.945), (4.13, 0.83)],
        rf=[(0.24, 0.045), (3.1, 0.05), (3.35, 0.03), (4.13, 0.025)],
        tub=[(0.95, 0.0), (1.10, 1.0), (2.95, 1.0), (3.15, 0.0)], ztub=0.40,
        cap_r=dict(L=0.24, ny=3.0, nz=4.5, zc=0.60, rake=0.30), cap_f=dict(L=0.36, ny=2.9, nz=4.5, zc=0.50, rake=0.45),
        breaks=(3.12, 3.20, 3.30, 0.95, 1.10)),
    house=dict(
        s_r=0.66, s_f=3.32, s_rf=2.45, s_rr=1.38,
        roof=[(0.66, 0.95), (0.80, 1.08), (1.05, 1.27), (1.38, 1.41), (1.65, 1.445), (2.15, 1.45), (2.45, 1.415),
              (2.80, 1.22), (3.05, 1.08), (3.32, 0.945)],
        crown=0.03, tumble=23.0, rr=0.065, bow=0.012, inset=0.035, sink=0.03,
        windows=[(2.20, 3.32, dict(sail=0.11)), (1.24, 2.08)],
        pillars=[(2.08, 2.20, "black")],
        dense=[(2.40, 3.32, 0.06), (0.66, 1.45, 0.06)], step=0.11),
    dark_deck=[(3.18, 3.34)],
    grooves=[("side", [(3.14, 0.31), (3.14, 0.955)], (1, -1)), ("side", [(2.14, 0.31), (2.14, 0.975)], (1, -1)),
             ("side", [(1.22, 0.975), (1.22, 0.74), (1.30, 0.6), (1.38, 0.5), (1.40, 0.31)], (1, -1)),
             ("side", [(1.40, 0.31), (3.14, 0.31)], (1, -1)),
             ("top", [(3.26, 0.74), (3.92, 0.70), (4.03, 0.55), (4.07, 0.28), (4.08, 0.0)]),
             ("top", [(0.66, 0.74), (0.20, 0.76)]),
             ("rear", [(-0.70, 0.955), (-0.72, 0.70), (-0.66, 0.64), (0.66, 0.64), (0.72, 0.70), (0.70, 0.955)]),
             ("front", [(-0.66, 0.565), (0.66, 0.565)]),
             ("flap", -1, 0.62, 0.82, 0.16, 0.115)],
    features=car_common_features(dict(
        head=dict(o=(0.58, 0.15, 0.695), d=(0.38, 1.0, 0.08),
                  outline=[(-0.15, -0.045), (0.09, -0.055), (0.22, -0.03), (0.24, 0.05), (0.09, 0.058),
                           (-0.17, 0.035)], bulbs=[(-0.085, 0.0), (0.04, 0.0)], ind=(0.17, 0.0)),
        tail=dict(o=(0.72, -0.15, 0.83), d=(0.60, -1.0, 0.0),
                  outline=[(-0.12, -0.05), (0.15, -0.05), (0.19, 0.055), (-0.12, 0.055)],
                  bulbs=[(-0.04, 0.0), (0.08, 0.0)]),
        grille=dict(o=(0.0, 0.2, 0.63), d=(0.0, 1.0, 0.12), outline=[(-0.28, 0.045), (0.28, 0.045), (0.23, -0.05), (-0.23, -0.05)], depth=0.04,
                    slats=(-0.25, 0.25, (-0.02, 0.016))),
        intake=dict(o=(0.0, 0.2, 0.33), d=(0.0, 1.0, -0.15), outline=rr(0.92, 0.12, 0.05), depth=0.045,
                    slats=(-0.44, 0.44, (-0.02, 0.025))))),
    fit=dict(mirror_s=3.10, handles=((2.32, 0.86), (1.42, 0.875)), plate_f=0.47, plate_r=0.73,
             wipers=[[(0.64, 3.16), (0.08, 3.22)], [(0.0, 3.17), (-0.58, 3.24)]], aerial_s=1.55,
             hlbl=(0.70, 1.0), exhaust_x=-0.48),
    cabin=dict(floor=0.40, seat_x=0.36, front_s=2.42, rear_s=1.66, bench_w=1.22, dash=(2.96, 3.28),
               shelf=(0.80, 1.18, 0.99), heads=(-0.40, 0.40)),
    details=car_details,
)

# ---------------------------------------------------------------- V01 panel van (high roof)

VAN_PAINT = "Paint_Car_White"
VAN_FLOOR = 0.56
VAN_BULKHEAD = 3.10


def van_details(rig, sp, hull, house, hsurf, gsurf, body, emit):
    L = sp["L"]
    paint = sp["paint"]
    yr = -L / 2
    # mirrors, cab door handles, arch flares (black)
    for side in (1, -1):
        s = 4.20
        hs = hull.at(s)
        base = Vector((side * (hs["yc"] - 0.02), s - L / 2, hs["zb"] + 0.05))
        m, c, hw = PT.mirror(base, side, DARK, big=True)
        body.append(m)
        emit.setdefault("Lamp_Indicator", []).append(
            G.rbox((0.012, 0.045, 0.012), 0.008, "Emit_Car_Indicator",
                   mat=Matrix.Translation(Vector((side * 0.993, 4.42 - L / 2, 0.80))), m=1))
        body.append(PT.handle(hsurf, L, side, 3.42, 0.98, DARK, length=0.20))
        for sa in sp["axles"]:
            pts = []
            Ra = hull.Ra
            for k in range(17):
                a = math.pi * k / 16
                pts.append(Vector((side * 1.5, sa + Ra * math.cos(a) - L / 2, hull.R + Ra * math.sin(a) + 0.004)))
            P_, N_ = hsurf.snap_line(pts, guess_dir=(side, 0, 0), step=0.02)
            ring = []
            for p, n in zip(P_, N_):
                r = (p - Vector((p.x, sa - L / 2, hull.R))).normalized()
                ring.append([p - r * 0.004 - n * 0.006, p + r * 0.065 - n * 0.002, p + r * 0.065 + n * 0.008,
                             p + r * 0.004 + n * 0.016, p - r * 0.004 + n * 0.012])
            body.append(G.loft(ring, lambda i, j: DARK, closed=True, end0=DARK, end1=DARK).outward())
        # side rubbing strip along the load area
        x = house.section(1.5)["W0"] - 0.004
        for a, b in (((0.12, 1.90),) if side > 0 else ((0.12, 3.08),)):
            body.append(G.rbox((0.014, (b - a) / 2, 0.05), 0.01, DARK,
                               mat=Matrix.Translation((side * x, (a + b) / 2 - L / 2, 0.98)), m=1))
    for blade in ([(0.70, 4.25), (0.05, 4.29)], [(-0.05, 4.26), (-0.72, 4.30)]):
        body.append(PT.wiper(gsurf, blade, L))
    # front bumper wrapped round the nose, plate on it
    fb = PT.wrap_band(hsurf, (0.0, 4.62 - L / 2), -math.pi / 2, math.pi / 2, 24, (0.30, 0.36, 0.44, 0.52, 0.60),
                      0.028, 0.05, DARK)
    body.append(fb)
    body.append(PT.plate(G.Surf(fb), L, True, 0.0, 0.47, sp["reg"], "Plastic_White"))
    # sliding-door shut line (right) and cab-door seals
    body.append(PT.seam(gsurf, [Vector((1.5, s - L / 2, z)) for s, z in
                                ((1.95, 0.93), (1.95, 2.28), (3.02, 2.28), (3.02, 0.93))], (1, 0, 0)))
    # rear step bumper, plate on it
    bump = G.rbox((0.97, 0.09, 0.11), 0.03, DARK, mat=Matrix.Translation((0, yr - 0.03, 0.40)), m=2, flat=2)
    body.append(bump)
    for k in range(5):
        body.append(G.rbox((0.30, 0.012, 0.004), 0.003, "Aluminium_Cast",
                           mat=Matrix.Translation((0, yr - 0.08 + k * 0.025, 0.513)), m=1))
    body.append(PT.plate(G.Surf(bump), L, False, 0.0, 0.40, sp["reg"], "Plate_Yellow"))
    ex = Vector((-0.62, yr + 0.15, 0.30))
    body.append(G.cyl(ex + Vector((0, -0.05, 0)), ex + Vector((0, 0.3, 0)), 0.03, CHROME, segs=12))
    # bulkhead behind the cab seats
    sec = house.section(VAN_BULKHEAD)["pts"]
    half = [(x * 0.96, z - 0.02) for x, z in sec[:-1]]
    poly = ([(half[0][0], VAN_FLOOR)] + half + [(0.0, sec[-1][1] - 0.03)]
            + [(-x, z) for x, z in reversed(half)] + [(-half[0][0], VAN_FLOOR)])
    yb = VAN_BULKHEAD - L / 2
    body.append(G.prism([Vector((x, yb, z)) for x, z in poly], [Vector((x, yb + 0.03, z)) for x, z in poly],
                        "Steel_Painted"))


def van_late(rig, sp, hull, house, gparts, B):
    L = sp["L"]
    paint = sp["paint"]
    yr = -L / 2
    # sliding door (right): the greenhouse panel of the door opening, pivot on its rear edge at the middle rail
    s_rear = sp["house"]["door"][0]
    pz = 1.40
    x = house.section(s_rear)["W0"]
    D = rig.part("Door_Slide", parent=B, loc=(x, s_rear - L / 2, pz),
                 note="sliding side door, pivot on its middle rail at the rear edge; opens 0.06 m out, then 1.02 m back")
    dm = gparts["door"]
    hp, n = rig.gsurf.ray(Vector((1.5, 2.86 - L / 2, 1.30)), Vector((-1, 0, 0)), 2.0)
    if hp is not None:
        dm.merge(G.rbox((0.11, 0.016, 0.012), 0.01, DARK, mat=PT.mat_from(hp + n * 0.014, (0, 1, 0), n), m=2))
    rig.meshes["Door_Slide"] = dm
    rig.cores["Door_Slide"] = core_of([dm])
    rig.moving.append(dict(part=D.name, kind="slide", pivot_model=(x, s_rear - L / 2, pz),
                           open_offset_model=(0.06, -1.02, 0.0), note="out 0.06 m, then back along the rail"))
    # rail behind the door
    rig.meshes["Body"].merge(G.rbox((0.012, 0.45, 0.014), 0.008, DARK,
                                    mat=Matrix.Translation((x + 0.012, 1.45 - L / 2, 1.42)), m=1))
    # rear frame (pillars and header) and the two rear doors
    sec = house.section(0.0)["pts"]
    outer = [(sec[0][0], VAN_FLOOR + 0.02)] + [tuple(p) for p in sec]
    inner = []
    for i, (px, pz_) in enumerate(outer):
        a = Vector(outer[max(i - 1, 0)])
        b = Vector(outer[min(i + 1, len(outer) - 1)])
        t = (b - a).normalized()
        nrm = Vector((-t.y, t.x))
        if nrm.x > 0 or (abs(nrm.x) < 1e-6 and nrm.y > 0):
            nrm = -nrm
        q = Vector((px, pz_)) + nrm * 0.085
        inner.append((max(q.x, 0.0), q.y))
    inner[0] = (inner[0][0], VAN_FLOOR + 0.02)
    full_o = [(-x_, z_) for x_, z_ in outer] + [(x_, z_) for x_, z_ in reversed(outer[:-1])]
    full_i = [(-x_, z_) for x_, z_ in inner] + [(x_, z_) for x_, z_ in reversed(inner[:-1])]
    ring = full_o + list(reversed(full_i))
    fr = G.prism([Vector((x_, yr, z_)) for x_, z_ in ring], [Vector((x_, yr + 0.06, z_)) for x_, z_ in ring], paint)
    rig.meshes["Body"].merge(fr)
    rig.extra_core = [fr]
    # tail lamps on the pillars
    for side in (1, -1):
        xl = side * (outer[0][0] - 0.042)
        rig.meshes["Body"].merge(G.rbox((0.036, 0.02, 0.21), 0.012, DARK, mat=Matrix.Translation((xl, yr - 0.012, 1.10)),
                                        m=1))
        rig.meshes["Body"].merge(G.rbox((0.030, 0.006, 0.20), 0.006, "Lens_Red",
                                        mat=Matrix.Translation((xl, yr - 0.034, 1.10)), m=1))
        rig.meshes["Lamp_Tail"].merge(G.rbox((0.022, 0.004, 0.06), 0.004, "Emit_Car_Tail",
                                             mat=Matrix.Translation((xl, yr - 0.026, 1.20)), m=1))
        rig.meshes["Lamp_Tail"].merge(G.rbox((0.022, 0.004, 0.05), 0.004, "Emit_Car_Tail",
                                             mat=Matrix.Translation((xl, yr - 0.026, 1.00)), m=1))
        rig.meshes["Lamp_Indicator"].merge(G.rbox((0.022, 0.004, 0.03), 0.004, "Emit_Car_Indicator",
                                                  mat=Matrix.Translation((xl, yr - 0.026, 1.10)), m=1))
    emitters = rig.meshes["Lamp_Tail"]
    emitters.merge(G.rbox((0.15, 0.006, 0.012), 0.005, "Emit_Car_Tail", mat=Matrix.Translation((0, yr + 0.02, 2.44)),
                          m=1))
    door_in = [(x_ - 0.004 if x_ > 0.01 else x_, z_) for x_, z_ in inner]
    t = 0.045
    for side, name in ((1, "Door_Rear_R"), (-1, "Door_Rear_L")):
        half = [(max(x_ - 0.004, 0.0) + 0.003, z_ + (0.004 if i == 0 else -0.004)) for i, (x_, z_) in enumerate(door_in)]
        poly = [(0.003, half[0][1])] + half + [(0.003, half[-1][1])]
        poly = [(side * x_, z_) for x_, z_ in poly]
        xm = max(abs(p[0]) for p in poly)
        xh = side * (xm - 0.02)
        zlo = VAN_FLOOR + 0.02
        Dp = rig.part(name, parent=B, loc=(xh, yr + 0.02, zlo),
                      note="rear door leaf, pivot on its hinge line (outer edge); swings outward up to 180 degrees")
        m = G.prism([Vector((x_, yr - 0.002, z_)) for x_, z_ in poly], [Vector((x_, yr + t, z_)) for x_, z_ in poly],
                    paint)
        m.reslot(lambda s_: s_)
        for z0, z1 in ((0.72, 1.32), (1.46, 2.22)):
            xa, xb = side * 0.07, side * (xm - 0.09)
            m.merge(G.rbox((abs(xb - xa) / 2, 0.006, (z1 - z0) / 2), 0.02, paint,
                           mat=Matrix.Translation(((xa + xb) / 2, yr - 0.004, (z0 + z1) / 2)), m=2))
        for zh in (0.85, 2.05):
            m.merge(G.rbox((0.05, 0.02, 0.03), 0.01, DARK, mat=Matrix.Translation((side * (xm - 0.01), yr - 0.012, zh)),
                           m=1))
            m.merge(G.cyl((side * (xm + 0.01), yr - 0.02, zh - 0.045), (side * (xm + 0.01), yr - 0.02, zh + 0.045),
                          0.012, DARK, segs=8))
        if side > 0:
            m.merge(G.rbox((0.08, 0.016, 0.022), 0.01, DARK, mat=Matrix.Translation((0.13, yr - 0.014, 1.33)), m=2))
        rig.meshes[name] = m
        rig.cores[name] = core_of([G.prism([Vector((x_, yr - 0.002, z_)) for x_, z_ in poly],
                                           [Vector((x_, yr + t, z_)) for x_, z_ in poly], paint)])
        rig.moving.append(dict(part=Dp.name, kind="hinge", pivot_model=(xh, yr + 0.02, zlo), axis_model=(0, 0, 1),
                               open_deg=side * 180.0, note="positive about the model up axis opens the right leaf"))


VAN = dict(
    id="V01", model="SM_L1_Vehicles_PanelVan", role="parked high-roof panel van, white: the crew's van and the "
    "getaway vehicle (loading bay, north kerb)",
    L=5.0, W=1.97, H=2.50, H_note="JSON 1.97 m was a grey-box placeholder; 2.5 m high roof as the concept image shows",
    paint=VAN_PAINT, reg="DR15 VAN", grime=1.25, trim="Steel_Painted",
    axles=(0.80, 4.10), wheel=dict(R=0.343, tw=0.215, rim=0.203, x=0.8375, spokes=8, style="cover",
                                   spoke_w=(0.05, 0.075), rim_slot="Paint_Wheel_Silver", disc=0.16),
    hull=dict(
        Wh=[(0.0, 0.978), (0.3, 0.985), (4.3, 0.985), (4.70, 0.968)],
        z_floor=0.24, z_sill=0.33, z_mid=0.56, tuck=0.03, lean=0.01, crease_k=0.35, eps=0.010, z_fix=0.80,
        well=0.30,
        zs=[(0.0, 0.84), (3.05, 0.84), (3.25, 0.98), (4.68, 0.94)],
        zb=[(0.0, 0.92), (3.05, 0.92), (3.25, 1.10), (4.25, 1.10), (4.45, 1.06), (4.70, 0.97)],
        zd=[(0.0, 0.94), (3.05, 0.94), (3.25, 1.12), (4.30, 1.125), (4.70, 1.005)],
        rf=[(0.0, 0.02), (3.05, 0.02), (3.25, 0.04), (4.30, 0.05), (4.68, 0.05)],
        tub=[(0.0, 1.0), (4.15, 1.0), (4.30, 0.0)],
        ztub=[(0.0, VAN_FLOOR), (3.05, VAN_FLOOR), (3.20, 0.46)],
        cap_r=None, cap_f=dict(L=0.30, ny=2.8, nz=3.5, zc=0.66, rake=0.4), step=0.17,
        breaks=(3.05, 3.25, 4.15, 4.30, 1.95, 3.02)),
    house=dict(
        s_r=0.0, s_f=4.34, s_rf=3.86, s_rr=-9.0, rear_glass=False,
        roof=[(0.0, 2.47), (0.08, 2.50), (3.50, 2.50), (3.66, 2.46), (3.78, 2.34), (3.86, 2.12), (4.05, 1.72),
              (4.34, 1.12)],
        crown=0.02, tumble=[(0.0, 4.0), (3.15, 4.0), (3.35, 9.0), (4.34, 9.0)], rr=[(0.0, 0.09), (3.5, 0.09),
                                                                                    (3.9, 0.06)],
        bow=0.006, inset=0.02, sink=0.03,
        windows=[(3.30, 4.34, dict(sail=0.10))], pillars=[(3.15, 3.30, "paint")],
        door=(1.95, 3.02, 4), breaks=(1.95, 3.02, 3.15),
        dense=[(3.60, 4.34, 0.06), (0.0, 0.1, 0.05)], step=0.12),

    tub_slot=lambda s, z: "Boarding_Ply" if s < VAN_BULKHEAD and z < VAN_FLOOR + 0.02 else DARK,
    grooves=[("side", [(4.30, 1.085), (4.30, 0.74), (4.20, 0.71), (4.05, 0.735), (3.88, 0.73), (3.76, 0.69),
                       (3.70, 0.36), (3.25, 0.36), (3.25, 1.10)], (1, -1)),
             ("top", [(4.34, 0.82), (4.60, 0.80), (4.70, 0.62), (4.74, 0.32), (4.75, 0.0)])],
    features=[
        dict(origin=(0.66, 0.15, 0.82), d=(0.55, 1.0, 0.05), outline=rr(0.40, 0.15, 0.04, skew=0.02), depth=0.06,
             recess=CHROME, lens="Lens_Clear",
             emit=[("disc", -0.08, 0.02, 0.04, "Lamp_Head", "Emit_Car_Head"),
                   ("disc", 0.06, 0.02, 0.032, "Lamp_Head", "Emit_Car_Head"),
                   ("disc", 0.15, -0.05, 0.02, "Lamp_Indicator", "Emit_Car_Indicator")]),
        dict(origin=(0.0, 0.2, 0.78), d=(0.0, 1.0, 0.1), outline=rr(0.86, 0.22, 0.05), depth=0.05, recess=DARK,
             mirror=False, slats=(-0.41, 0.41, (-0.06, 0.0, 0.06))),
    ],
    cabin=dict(floor=0.46, seat_x=0.45, front_s=3.62, dash=(3.98, 4.30), seat_w=0.52, dash_up=0.04),
    details=van_details, late=(van_late,),
)

ALL = (VAN, ESTATE, HATCH, SALOON)
