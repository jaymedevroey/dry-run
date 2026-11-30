"""B01, the jeweller's corner block: the ashlar shell (door face, shop-window face, the walls round the back), its
dressings and every opening's fixed parts; the slate roof with chimneys; the lit blinds. Built in level plan
coordinates (Blender x, y = level x, z), pivot on the level origin (the arris at pavement level)."""

import math

from mathutils import Matrix, Vector

from drylib import kit_l1 as K
import jwlib as J
from jwlib import T, STONE, ASHLAR, DARK, LIGHT, GLASS, IRON

DOOR_A, DOOR_B = (-1.3, 2.2), (0.0, 0.0)          # canted door face, left end seen from outside first
SOUTH_A, SOUTH_B = (0.0, 0.0), (6.0, 0.0)
GALV = "Galvanised"
FRAME_Y = (0.02, 0.10)
GLASS_INTO = {}             # opening id -> model that takes that opening's glass (a pane the game can break)

STRING = [(-0.02, 3.50), (0.035, 3.50), (0.035, 3.54), (0.06, 3.555), (0.085, 3.58), (0.085, 3.665), (0.06, 3.70),
          (0.0, 3.72), (-0.02, 3.72)]
CORNICE = [(-0.02, 5.90), (0.04, 5.90), (0.04, 5.99), (0.08, 5.99), (0.10, 6.02), (0.14, 6.06), (0.30, 6.06),
           (0.30, 6.22), (0.28, 6.235), (0.26, 6.27), (0.26, 6.40), (0.19, 6.40), (0.19, 6.31), (-0.02, 6.31)]
LEAD = [(-0.02, 6.31), (0.19, 6.31), (0.19, 6.322), (-0.02, 6.322)]
PLINTH = [(-0.02, 0.0), (0.05, 0.0), (0.05, 0.48), (0.012, 0.60), (-0.02, 0.60)]


def openings(ops):
    o = {}
    for k in ("O01", "O02", "O05"):
        o[k] = K.opening_from_json(ops[k], DOOR_A, DOOR_B)
    for k in ("O03", "O04", "O06", "O07"):
        o[k] = K.opening_from_json(ops[k], SOUTH_A, SOUTH_B)
    return o


def shop_geometry(o3):
    """Shared numbers of the shop window: guides, frame, the pane and the shutter curtain (facade u = level x)."""
    g = 0.04
    fx0, fx1 = o3.u + g, o3.u1 - g
    return {"g": g, "fx0": fx0, "fx1": fx1, "pane": (fx0 + 0.05, fx1 - 0.05, o3.sill + 0.05, o3.head - 0.05),
            "pane_y": (0.062, 0.074), "curtain_x": (o3.u + 0.012, o3.u1 - 0.012), "curtain_y": (0.006, 0.030)}


def door_face(m, mb, o, info):
    """The canted door face: wall, left-end quoins, the door's stone surround and hood, the timber door frame with
    its transom light (O02), window O05 in its architrave."""
    L = (Vector(DOOR_B) - Vector(DOOR_A)).length
    d, tr, w5 = o["O01"], o["O02"], o["O05"]
    cut = K.Opening(d.u, d.width, 0.0, tr.head, "door + transom", "O01")
    with K.at(m, K.facade_frame(DOOR_A, DOOR_B)):
        K.wall(m, L, 6.30, [cut, w5], "ashlar", t=J.TW)
        J.face_quoins(m, 0.0, 0.6, 5.7, 17, "left")
        b = 0.16
        for (bb, p) in ((b, 0.035), (0.04, 0.05)):
            m.box((d.u - bb, -p, 0.0), (d.u - 0.002, 0.02, tr.head + bb), STONE, bevel=0.006)
            m.box((d.u1 + 0.002, -p, 0.0), (d.u1 + bb, 0.02, tr.head + bb), STONE, bevel=0.006)
            m.box((d.u - 0.002, -p, tr.head + 0.002), (d.u1 + 0.002, 0.02, tr.head + bb), STONE, bevel=0.006)
        for x in (d.u - b - 0.01, d.u1):
            m.box((x, -0.06, 0.0), (x + b + 0.01, 0.02, 0.40), STONE, bevel=0.008)          # plinth blocks
        # fascia over the door at the shutter housing's height (the image's band under the string course),
        # between the quoins, with a small cornice; the door's surround stops under it
        fz0, fz1 = tr.head + b + 0.005, 3.30
        m.box((0.47, -0.03, fz0), (L - 0.47, 0.02, fz1), STONE, bevel=0.006)
        m.box((0.47, -0.045, fz0), (L - 0.47, 0.02, fz0 + 0.04), STONE, bevel=0.004)
        m.box((0.45, -0.07, fz1), (L - 0.45, 0.02, fz1 + 0.05), STONE, bevel=0.006)
        m.box((0.45, -0.05, fz1 + 0.05), (L - 0.45, 0.02, fz1 + 0.08), STONE, bevel=0.004)
        m.box((d.u - 0.02, -0.06, -0.02), (d.u1 + 0.02, J.TW, 0.012), STONE, bevel=0.006)    # threshold
        y0, y1 = FRAME_Y
        for x0, x1 in ((d.u, d.u + 0.05), (d.u1 - 0.05, d.u1)):
            m.box((x0, y0, 0.012), (x1, y1, tr.head), DARK, bevel=0.003)
        m.box((d.u + 0.05, y0, 0.012), (d.u + 0.065, 0.03, 2.095), DARK)                   # outer stops
        m.box((d.u1 - 0.065, y0, 0.012), (d.u1 - 0.05, 0.03, 2.095), DARK)
        m.box((d.u + 0.05, y0, 2.095), (d.u1 - 0.05, y1, 2.17), DARK, bevel=0.003)          # transom bar
        m.box((d.u + 0.05, y0 - 0.012, 2.095), (d.u1 - 0.05, y0, 2.11), DARK)                # weather drip
        m.box((d.u + 0.05, y0, tr.head - 0.05), (d.u1 - 0.05, y1, tr.head), DARK, bevel=0.003)
        gx0, gx1, gz0, gz1 = d.u + 0.05, d.u1 - 0.05, 2.17, tr.head - 0.05
        gm = GLASS_INTO.get("O02")                                                          # O02 transom light
        if gm is None:
            m.box((gx0 - 0.003, 0.058, gz0 - 0.003), (gx1 + 0.003, 0.064, gz1 + 0.003), GLASS)
        else:
            with K.at(gm, K.facade_frame(DOOR_A, DOOR_B)):
                gm.box((gx0 - 0.003, 0.058, gz0 - 0.003), (gx1 + 0.003, 0.064, gz1 + 0.003), GLASS)
        for (a, c) in (((gx0, 0.045, gz0), (gx1, 0.058, gz0 + 0.018)), ((gx0, 0.045, gz1 - 0.018), (gx1, 0.058, gz1)),
                       ((gx0, 0.045, gz0 + 0.018), (gx0 + 0.018, 0.058, gz1 - 0.018)),
                       ((gx1 - 0.018, 0.045, gz0 + 0.018), (gx1, 0.058, gz1 - 0.018))):
            m.box(a, c, DARK)
        info["O01"] = {"u": round(d.u, 4), "width": d.width, "head": d.head}
        info["O02"] = {"u": round(tr.u, 4), "sill": tr.sill, "head": tr.head}
        J.architrave(m, w5.u, w5.width, w5.sill, w5.head)
        J.sash_window(m, w5, slot=DARK)
        info["O05"] = {"u": round(w5.u, 4), "width": w5.width, "sill": w5.sill, "head": w5.head}
    with K.at(mb, K.facade_frame(DOOR_A, DOOR_B)):
        info["O05"]["blind"] = J.blind(mb, w5, 0.75)


def south_face(m, mb, o, info):
    """The shop-window face: wall, SE quoins (turning onto the east face above the side passage), the shop window
    (stone sill, dark frame with two mullions, beads, shutter guides and housing), the basement grille's stone
    surround, light shaft and hinge pins, windows O06 and O07 in their architraves, the downpipe."""
    o3, o4 = o["O03"], o["O04"]
    sg = shop_geometry(o3)
    with K.at(m, K.facade_frame(SOUTH_A, SOUTH_B)):
        K.wall(m, 6.0, 6.30, [o3, o4, o["O06"], o["O07"]], "ashlar", t=J.TW)
        K.quoins(m, 6.0, 0.6, 3.6, side="right", course=0.3, wrap=False)
        K.quoins(m, 6.0, 3.6, 5.7, side="right", course=0.3, wrap=True)
        m.box((o3.u - 0.14, -0.09, o3.sill - 0.10), (o3.u1 + 0.14, 0.0, o3.sill + 0.004), STONE, bevel=0.008)
        m.box((o3.u, -0.001, o3.sill - 0.02), (o3.u1, T - 0.008, o3.sill + 0.01), STONE)
        g, fx0, fx1 = sg["g"], sg["fx0"], sg["fx1"]
        for x0 in (o3.u, o3.u1 - g):                                                       # shutter guides
            m.box((x0, -0.004, o3.sill + 0.01), (x0 + g, 0.0, o3.head), GALV)
            m.box((x0, 0.032, o3.sill + 0.01), (x0 + g, 0.036, o3.head), GALV)
            bx = x0 if x0 < 1 else x0 + g - 0.004
            m.box((bx, 0.0, o3.sill + 0.01), (bx + 0.004, 0.032, o3.head), GALV)
        y0, y1 = 0.036, 0.10
        m.box((fx0, y0, o3.sill + 0.01), (fx0 + 0.06, y1, o3.head), DARK, bevel=0.003)
        m.box((fx1 - 0.06, y0, o3.sill + 0.01), (fx1, y1, o3.head), DARK, bevel=0.003)
        m.box((fx0 + 0.06, y0, o3.head - 0.06), (fx1 - 0.06, y1, o3.head), DARK, bevel=0.003)
        m.box((fx0 + 0.06, y0, o3.sill + 0.01), (fx1 - 0.06, y1, o3.sill + 0.07), DARK, bevel=0.003)
        m.box((fx0 + 0.06, y0 - 0.012, o3.sill + 0.01), (fx1 - 0.06, y0, o3.sill + 0.03), DARK)
        span = fx1 - fx0 - 0.12
        mx = [fx0 + 0.06 + span / 3, fx0 + 0.06 + 2 * span / 3]
        za, zb = o3.sill + 0.07, o3.head - 0.06
        for c in mx:
            m.box((c - 0.03, y0, za), (c + 0.03, 0.062, zb), DARK, bevel=0.003)
            m.box((c - 0.02, 0.074, za), (c + 0.02, 0.092, zb), DARK)
        lights = [(fx0 + 0.06, mx[0] - 0.03), (mx[0] + 0.03, mx[1] - 0.03), (mx[1] + 0.03, fx1 - 0.06)]
        for a, b in lights:
            for (p, q) in (((a, 0.05, za), (b, 0.062, za + 0.02)), ((a, 0.05, zb - 0.02), (b, 0.062, zb)),
                           ((a, 0.05, za + 0.02), (a + 0.02, 0.062, zb - 0.02)),
                           ((b - 0.02, 0.05, za + 0.02), (b, 0.062, zb - 0.02))):
                m.box(p, q, DARK)
        for (p, q) in (((fx0 + 0.06, 0.074, za), (fx1 - 0.06, 0.092, za + 0.02)),
                       ((fx0 + 0.06, 0.074, zb - 0.02), (fx1 - 0.06, 0.092, zb))):
            m.box(p, q, DARK)
        # shutter housing: a shallow box under the string course, its face ribbed like the curtain so the two
        # read as one shutter (as in the image), end plates, the slot lip
        hz0, hz1 = o3.head - 0.02, 3.38
        hp = 0.10
        m.box((o3.u - 0.04, -hp, hz0 + 0.03), (o3.u1 + 0.04, 0.0, hz1), GALV, bevel=0.004)
        m.box((o3.u - 0.04, -hp, hz0), (o3.u1 + 0.04, -hp + 0.03, hz0 + 0.03), GALV, bevel=0.003)
        for x in (o3.u - 0.06, o3.u1 + 0.04):
            m.box((x, -hp - 0.012, hz0 - 0.01), (x + 0.02, 0.0, hz1 + 0.01), GALV, bevel=0.004)
        z = hz0 + 0.06
        while z < hz1 - 0.04:
            m.box((o3.u - 0.04, -hp - 0.006, z), (o3.u1 + 0.04, -hp, z + 0.012), GALV)
            z += 0.075
        info["O03"] = {"u": o3.u, "width": o3.width, "sill": o3.sill, "head": o3.head, "housing": [hz0, hz1],
                       "mullions": [round(c, 3) for c in mx]}
        bnd = 0.12
        m.box((o4.u - bnd, -0.065, 0.0), (o4.u - 0.002, 0.02, o4.head + bnd), STONE, bevel=0.008)
        m.box((o4.u1 + 0.002, -0.065, 0.0), (o4.u1 + bnd, 0.02, o4.head + bnd), STONE, bevel=0.008)
        m.box((o4.u - 0.002, -0.065, o4.head + 0.002), (o4.u1 + 0.002, 0.02, o4.head + bnd), STONE, bevel=0.008)
        m.box((o4.u - 0.002, -0.065, -0.02), (o4.u1 + 0.002, J.TW, o4.sill), STONE, bevel=0.006)
        for z in (o4.sill + 0.07, o4.head - 0.15):
            m.box((o4.u - 0.06, -0.072, z), (o4.u - 0.01, -0.065, z + 0.08), IRON)
            m.cyl((o4.u - 0.025, -0.08, z - 0.01), (o4.u - 0.025, -0.08, z + 0.09), 0.006, IRON, segs=6)
        m.box((o4.u1 + 0.015, -0.072, 0.27), (o4.u1 + 0.07, -0.065, 0.35), IRON)
        m.cyl((o4.u1 + 0.03, -0.072, 0.31), (o4.u1 + 0.03, -0.10, 0.31), 0.006, IRON, segs=6)
        m.cyl((o4.u1 + 0.055, -0.072, 0.31), (o4.u1 + 0.055, -0.10, 0.31), 0.006, IRON, segs=6)
        m.box((o4.u1 + 0.024, -0.106, 0.30), (o4.u1 + 0.061, -0.096, 0.32), IRON)
        m.box((o4.u, 0.0, -1.20), (o4.u1, T, -0.02), "Brick_RedBrown")
        m.box((o4.u - 0.08, T, -1.20), (o4.u, 0.30, o4.head), "Brick_RedBrown")
        m.box((o4.u1, T, -1.20), (o4.u1 + 0.08, 0.30, o4.head), "Brick_RedBrown")
        m.box((o4.u, T, -1.28), (o4.u1, 0.30, -1.20), "Concrete_Slab")
        m.box((o4.u, 0.20, -0.30), (o4.u1, 0.30, o4.head), "Brick_RedBrown")
        m.box((o4.u, 0.20, -1.20), (o4.u1, 0.30, -1.10), "Brick_RedBrown")
        m.box((o4.u - 0.08, T, o4.head), (o4.u1 + 0.08, 0.30, o4.head + 0.05), "Brick_RedBrown")
        info["O04"] = {"u": o4.u, "width": o4.width, "sill": o4.sill, "head": o4.head}
        for k in ("O06", "O07"):
            w = o[k]
            J.architrave(m, w.u, w.width, w.sill, w.head)
            J.sash_window(m, w, slot=DARK)
            info[k] = {"u": w.u, "width": w.width, "sill": w.sill, "head": w.head}
        K.downpipe(m, 6.06, 6.31, 0.0, off=0.06, gutter_y=-0.12)
    with K.at(mb, K.facade_frame(SOUTH_A, SOUTH_B)):
        for k, frac in (("O06", 0.5), ("O07", 0.5)):
            info[k]["blind"] = J.blind(mb, o[k], frac)
    return sg


def back_walls(m):
    """The walls round the back: east face above the side passage (from the first floor's slab, 3.0, up; it stands on
    the showroom's beam since 30-11), the north wall west of the rear range (x 1.0 to 3.6). 30-11: the party walls to
    the lock-up B04 are gone (one showroom, one office); only the wedge's north wall above the office ceiling stays,
    where it closes the roof between B04's slope and the corner roof (its foot follows the raking ceiling)."""
    with K.at(m, K.facade_frame((6.0, 0.0), (6.0, 6.0))):
        K.wall(m, 6.0, 3.4, [], "ashlar", t=J.TW, z0=3.0, skip=("-z",))   # foot on the beam
    with K.at(m, K.facade_frame((6.0, 6.0), (1.0, 6.0))):
        K.wall(m, 2.6, 6.4, [], "ashlar", t=J.TW, u0=2.4)
    # wedge north wall (outer face z 2.2 facing B04, thickness to the south): from the office ceiling to 6.3
    xs = J.B04_XS
    n = 8
    foot = [(-1.3 + (xs + 1.3) * i / n) for i in range(n + 1)]
    pts = [(x, J.b04_ceil(x) + 0.02) for x in foot] + [(1.0, 6.22), (1.0, 6.30), (-1.3, 6.30)]
    with K.at(m, J.XZ_FRAME @ Matrix.Translation((0.0, 0.0, -2.2))):
        J.prism(m, pts, 0.0, J.TW, ASHLAR)


def mouldings(m, o):
    """Plinth, string course and cornice round the canted corner (mitred), the arris quoins."""
    nd, ns, ne = J.seg_normal(DOOR_A, DOOR_B), (0.0, -1.0), (1.0, 0.0)
    L = (Vector(DOOR_B) - Vector(DOOR_A)).length
    dvec = (Vector(DOOR_B) - Vector(DOOR_A)) / L
    d, o4 = o["O01"], o["O04"]
    pa = Vector(DOOR_A) + dvec * (d.u - 0.17)
    pb = Vector(DOOR_A) + dvec * (d.u1 + 0.17)
    J.mitred(m, [DOOR_A, tuple(pa)], [nd], PLINTH, STONE)
    J.mitred(m, [tuple(pb), DOOR_B, (o4.u - 0.122, 0.0)], [nd, ns], PLINTH, STONE)
    J.mitred(m, [(o4.u1 + 0.122, 0.0), (6.0, 0.0)], [ns], PLINTH, STONE)
    J.mitred(m, [DOOR_A, DOOR_B, (6.0, 0.0)], [nd, ns], STRING, STONE)
    path = [DOOR_A, DOOR_B, (6.0, 0.0), (6.0, 0.55)]
    J.mitred(m, path, [nd, ns, ne], CORNICE, STONE)
    J.mitred(m, path, [nd, ns, ne], LEAD, "Lead_Sheet")
    J.angled_quoins(m, DOOR_B, tuple(-dvec), (1.0, 0.0), 0.6, 5.7, 17)


def build_shell(m, mb, data, ops):
    o = openings(ops)
    info = {}
    door_face(m, mb, o, info)
    sg = south_face(m, mb, o, info)
    back_walls(m)
    mouldings(m, o)
    return o, sg, info

# ---------------------------------------------------------------- roof


def _closest(r0, r1, p):
    a, b, q = Vector(r0), Vector(r1), Vector(p)
    d = b - a
    t = max(0.0, min(1.0, (q - a).dot(d) / d.length_squared))
    return a + d * t


def build_roof(m, b):
    """The hipped slate roof exactly on the grey-box's planes (every eaves edge rises to its nearest point on the
    JSON ridge at 7.8 from the walls' line at 6.4), slates 60 mm thick above them, run out 0.12 m over the stone
    gutter on the two street faces; clay ridge and hip tiles, a lead valley, the east gable in ashlar with a stone
    coping, the two chimneys (the east one with its breast on the gable down to the side passage's roof)."""
    fp = [tuple(p) for p in b["footprint"]]
    eaves, rz = b["eaves"], b["ridge"]
    r0, r1 = [tuple(p) for p in b["roof"]["ridge"]]
    dz = 0.06
    n = len(fp)
    ext_edge = {}
    for i in range(n):
        p, q = fp[i], fp[(i + 1) % n]
        ext_edge[i] = 0.12 if (p, q) in ((DOOR_A, DOOR_B), (SOUTH_A, SOUTH_B)) else 0.0
    ext_pt = {}
    for i in range(n):
        c = Vector(fp[i])
        R = _closest(r0, r1, fp[i])
        e_in, e_out = (i - 1) % n, i
        d = max(ext_edge[e_in], ext_edge[e_out])
        if d <= 0.0:
            ext_pt[i] = (c.x, c.y, eaves)
            continue
        v = c - R
        L = v.length
        u = v / L
        perp = max(u.dot(Vector(J.seg_normal(fp[e], fp[(e + 1) % n]))) for e in (e_in, e_out) if ext_edge[e] > 0)
        mv = d / perp
        q = c + u * mv
        ext_pt[i] = (q.x, q.y, eaves - (rz - eaves) * mv / L)
    faces = []
    for i in range(n):
        p, q = fp[i], fp[(i + 1) % n]
        if abs(p[0] - 6.0) < 1e-6 and abs(q[0] - 6.0) < 1e-6:
            continue                                            # the east gable
        Rp, Rq = _closest(r0, r1, p), _closest(r0, r1, q)
        pts = [ext_pt[i], ext_pt[(i + 1) % n], (Rq.x, Rq.y, rz)]
        if (Rp - Rq).length > 1e-6:
            pts.append((Rp.x, Rp.y, rz))
        J.slab(m, pts, dz, "Slate_Roof")
        faces.append(pts)
    apex = (r0[0], r0[1], rz + dz)
    K._tiles(m, apex, (5.15, r0[1], rz + dz))
    for i in range(n):
        if fp[i] in ((0.0, 0.0), (-1.3, 2.2), (1.0, 6.0)):
            e = ext_pt[i]
            K._tiles(m, apex, (e[0], e[1], e[2] + dz))
    K.lead_valley(m, (apex[0], apex[1], apex[2] - 0.035), (1.0, 2.2, eaves + dz - 0.01), width=0.30)
    # east gable: ashlar triangle in the wall's thickness, raking stone copings over the slates' ends
    with K.at(m, Matrix(((0, 0, 1, 5.9), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))):
        J.prism(m, [(0.0, 6.30), (6.0, 6.30), (6.0, eaves), (r0[1], rz), (0.0, eaves)], 0.0, 0.10, ASHLAR)
    zs = ext_pt[1]
    for (a, c) in (((6.0, zs[1], zs[2]), (6.0, 2.25, eaves + (rz - eaves) * 2.25 / 2.6)),
                   ((6.0, 2.95, eaves + (rz - eaves) * (6.0 - 2.95) / 3.4), (6.0, 6.0, eaves))):
        a2 = (5.98, a[1], a[2] + dz + 0.035)
        c2 = (5.98, c[1], c[2] + dz + 0.035)
        m.bar(a2, c2, 0.26, 0.07, STONE, bevel=0.006)
    m.box((5.85, zs[1] - 0.02, zs[2] - 0.05), (6.11, zs[1] + 0.30, zs[2] + dz + 0.06), STONE, bevel=0.006)  # kneeler
    ch = b["roof"]["chimneys"]
    c1, c2 = ch[0], ch[1]
    x, y = c1["pos"]
    w2, d2 = c1["size"][0] / 2, c1["size"][2] / 2
    m.box((6.0, y - d2, 3.6), (x + w2, y + d2, eaves), "Brick_RedBrown")                 # breast on the gable
    m.box((6.0 - 0.02, y - d2 - 0.03, 3.6), (x + w2 + 0.03, y + d2 + 0.03, 3.68), STONE, bevel=0.006)
    m.box((6.0, y - d2 - 0.02, 5.10), (x + w2 + 0.02, y + d2 + 0.02, 5.16), STONE, bevel=0.006)  # weathering
    K.chimney(m, x, y, eaves - 0.1, c1["top"], width=c1["size"][0], depth=c1["size"][2], pots=c1["pots"])
    K.chimney(m, c2["pos"][0], c2["pos"][1], eaves - 0.1, c2["top"], width=c2["size"][0], depth=c2["size"][2],
              pots=c2["pots"])
    # lead flashings where the stacks leave the slates (a collar round each stack at the roof)
    for c, zc in ((c1, rz + dz - 0.02), (c2, eaves + (rz - eaves) * (6.0 - c2["pos"][1]) / 3.4 + dz - 0.05)):
        cx, cy = c["pos"]
        hw, hd = c["size"][0] / 2 + 0.025, c["size"][2] / 2 + 0.025
        m.box((cx - hw, cy - hd, zc - 0.10), (min(cx + hw, 6.0), cy + hd, zc + 0.12), "Lead_Sheet")
    return {"ext": {str(k): [round(c, 3) for c in v] for k, v in ext_pt.items()}, "faces": len(faces)}
