"""Batch29_L1_Jeweller helpers the L1 kit (drylib/kit_l1.py) lacks: closed prisms on plan polygons, sloped roof slabs
on any polygon, mitred mouldings along a plan polyline (the jeweller's canted corner turns 59.4 degrees, the kit's
string course, cornice and plinth return only square), the jeweller's moulded architrave, a sash with putty lines,
venetian blinds and the angled quoin."""

import math

from mathutils import Matrix, Vector

from drylib import kit_l1 as K

T = 0.10            # shell wall: outer face on the JSON line, inner face on the grey-box wall's inner face
LIN = 0.012         # 30-11 interior: plaster lining of the interior models on the inner face of every shell wall
TW = T - LIN        # the shells' masonry: 0.088, so lining face = grey-box inner face (line + 0.1)
STONE, ASHLAR, DARK, LIGHT, GLASS, IRON = ("Stone_Dressed", "Stone_Ashlar_Buff", "Timber_Painted_Dark",
                                            "Timber_Painted_Light", "Glass_Window", "Cast_Iron_Black")
GLOW, LAMP = "Emit_Window_Warm", "Emit_Lamp_Warm"
XZ_FRAME = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # local (x, y, z) -> (x, -z, y)

# B04's mono-pitch slope (JSON B04: eaves 5.8 on the Canal Side face x -1.3, ridge 7.2 on x 1.0; slates 60 mm). The
# office's ceiling under it rakes with the slope (rafters 0.12 deep) until it meets the flat 6.2 m ceiling at B04_XS.
B04_X0, B04_X1, B04_EAVES, B04_TOP, SLATE_T, RAFTER = -1.3, 1.0, 5.8, 7.2, 0.06, 0.12
B04_PITCH = math.atan2(B04_TOP - B04_EAVES, B04_X1 - B04_X0)


def b04_under(x):
    """Underside of B04's slates above plan x."""
    return B04_EAVES + (x - B04_X0) * math.tan(B04_PITCH) - SLATE_T / math.cos(B04_PITCH)


def b04_ceil(x, flat=6.2):
    """The office ceiling under B04: the raking soffit, never above the flat ceiling."""
    return min(flat, b04_under(x) - RAFTER)


B04_XS = B04_X0 + (6.2 + RAFTER + SLATE_T / math.cos(B04_PITCH) - B04_EAVES) / math.tan(B04_PITCH)


def area2(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts))) / 2


def _face(m, vs, slot):
    f = m.bm.faces.new(vs)
    f.material_index = m.slot(slot)
    return f


def prism(m, pts, z0, z1, slot, core=True):
    """A closed vertical prism on the plan polygon pts (current frame), from z0 to z1."""
    pts = [tuple(p[:2]) for p in pts]
    if area2(pts) < 0:
        pts = pts[::-1]
    lo = [m._vert((p[0], p[1], z0), core) for p in pts]
    hi = [m._vert((p[0], p[1], z1), core) for p in pts]
    _face(m, list(reversed(lo)), slot)
    _face(m, hi, slot)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        _face(m, (lo[i], lo[j], hi[j], hi[i]), slot)
    m.parts += 1


def newell(pts):
    n = Vector((0.0, 0.0, 0.0))
    for i in range(len(pts)):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % len(pts)])
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n


def slab(m, pts, dz, slot, core=True, bottom_slot=None):
    """A sheet on the (planar, upward-facing) 3D polygon pts, thickened `dz` straight up: roof slopes. Raising both
    slopes of a hip by the same dz keeps their meeting line a straight hip."""
    pts = [tuple(p) for p in pts]
    if newell(pts).z < 0:
        pts = pts[::-1]
    lo = [m._vert(p, core) for p in pts]
    hi = [m._vert((p[0], p[1], p[2] + dz), core) for p in pts]
    _face(m, list(reversed(lo)), bottom_slot or slot)
    _face(m, hi, slot)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        _face(m, (lo[i], lo[j], hi[j], hi[i]), slot)
    m.parts += 1


def mitred(m, path, normals, profile, slot, core=True):
    """A moulding: the closed section `profile` [(o, z)] (o outward from the wall face, z up) swept along the plan
    polyline `path` with the outward unit normal of every segment in `normals`; true mitres at every bend (the
    section keeps its size on both faces), square caps at both ends."""
    prof = list(profile)
    if area2(prof) < 0:
        prof = prof[::-1]
    P = [Vector((p[0], p[1])) for p in path]
    N = [Vector((n[0], n[1])).normalized() for n in normals]
    miters = []
    for k in range(len(P)):
        if k == 0:
            mv = N[0]
        elif k == len(P) - 1:
            mv = N[-1]
        else:
            a, b = N[k - 1], N[k]
            mv = (a + b) / (1.0 + a.dot(b))
        miters.append(mv)
    rings = [[m._vert((P[k].x + o * miters[k].x, P[k].y + o * miters[k].y, z), core) for (o, z) in prof]
             for k in range(len(P))]
    t0 = (P[1] - P[0]).normalized()
    flip = Vector((t0.y, -t0.x)).dot(N[0]) < 0      # normals on the left of the path: mirrored winding
    n = len(prof)
    for k in range(len(P) - 1):
        for i in range(n):
            j = (i + 1) % n
            q = (rings[k][i], rings[k + 1][i], rings[k + 1][j], rings[k][j])
            _face(m, q[::-1] if flip else q, slot)
    if flip:
        _face(m, list(reversed(rings[0])), slot)
        _face(m, rings[-1], slot)
    else:
        _face(m, rings[0], slot)
        _face(m, list(reversed(rings[-1])), slot)
    m.parts += 1


def seg_normal(a, b):
    """Outward normal of a footprint edge a -> b of an anticlockwise footprint (to the right of a -> b)."""
    d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
    return (d.y, -d.x)


def miter_point(o, na, nb, p):
    """The point `p` out from the corner o of two faces with outward normals na, nb (a true mitre)."""
    na, nb = Vector(na), Vector(nb)
    v = (na + nb) / (1.0 + na.dot(nb))
    return (o[0] + v.x * p, o[1] + v.y * p)


def angled_quoins(m, o, ea, eb, z0, z1, n, long=0.45, short=0.25, proud=0.025, joint=0.01, slot=STONE):
    """Raised quoins on a corner o that is not square (plan, current frame): ea, eb are unit vectors along the two
    faces away from the corner; every course one block turns the corner, long on one face and short on the other,
    alternating, proud of both faces and mitred at the arris."""
    ea, eb = Vector(ea).normalized(), Vector(eb).normalized()
    na = Vector((ea.y, -ea.x))
    if na.dot(eb) > 0:
        na = -na
    nb = Vector((eb.y, -eb.x))
    if nb.dot(ea) > 0:
        nb = -nb
    O = Vector(o)
    mo = Vector(miter_point(o, na, nb, proud))
    mi = Vector(miter_point(o, na, nb, -0.02))
    course = (z1 - z0) / n
    for i in range(n):
        la, lb = (long, short) if i % 2 == 0 else (short, long)
        za, zb = z0 + i * course, z0 + (i + 1) * course - joint
        pts = [O + ea * la + na * proud, mo, O + eb * lb + nb * proud, O + eb * lb - nb * 0.02, mi,
               O + ea * la - na * 0.02]
        prism(m, [(p.x, p.y) for p in pts], za, zb, slot)
    return {"courses": n}


def face_quoins(m, u, z0, z1, n, side, long=0.45, short=0.25, proud=0.025, joint=0.01, slot=STONE):
    """Quoins on one face only (facade frame) where the corner's return is hidden by a neighbour."""
    course = (z1 - z0) / n
    for i in range(n):
        lf = long if i % 2 == 0 else short
        za, zb = z0 + i * course, z0 + (i + 1) * course - joint
        if side == "left":
            m.box((u, -proud, za), (u + lf, 0.02, zb), slot, bevel=0.008)
        else:
            m.box((u - lf, -proud, za), (u, 0.02, zb), slot, bevel=0.008)


def architrave(m, u, width, sill, head, band=0.16, keystone=True, slot=STONE):
    """The jeweller's first-floor surround (facade frame): a raised band in two steps (outer fascia and an inner
    bead), lugs at the head, a tapered keystone, a projecting sill on two small corbels."""
    x0, x1 = u - band, u + width + band
    for (b, p) in ((band, 0.030), (0.035, 0.045)):
        m.box((u - b, -p, sill), (u - 0.002, 0.02, head + b), slot, bevel=0.006)
        m.box((u + width + 0.002, -p, sill), (u + width + b, 0.02, head + b), slot, bevel=0.006)
        m.box((u - 0.002, -p, head + 0.002), (u + width + 0.002, 0.02, head + b), slot, bevel=0.006)
    for x in (x0 - 0.05, x1):                                          # lugs
        m.box((x, -0.030, head + band - 0.12), (x + 0.05, 0.02, head + band), slot, bevel=0.006)
    if keystone:
        c = u + width / 2
        pts = [(c - 0.065, head - 0.03), (c + 0.065, head - 0.03), (c + 0.095, head + band + 0.07),
               (c - 0.095, head + band + 0.07)]
        with K.at(m, XZ_FRAME):
            prism(m, pts, -0.02, 0.075, slot)
    m.box((x0 - 0.04, -0.085, sill - 0.10), (x1 + 0.04, 0.0, sill + 0.004), slot, bevel=0.008)     # sill
    m.box((u, -0.001, sill - 0.012), (u + width, T - 0.012, sill + 0.012), slot)                    # sill bed
    for x in (x0 + 0.02, x1 - 0.13):
        m.box((x, -0.06, sill - 0.24), (x + 0.11, 0.01, sill - 0.10), slot, bevel=0.008)            # corbels
    return {"slots": [slot]}


def _putty(m, x0, x1, z0, z1, y, w=0.011, d=0.006, slot=LIGHT):
    """Putty fillets round a pane on its outer face (y), painted with the sash."""
    m.box((x0, y - d, z0), (x1, y, z0 + w), slot)
    m.box((x0, y - d, z1 - w), (x1, y, z1), slot)
    m.box((x0, y - d, z0 + w), (x0 + w, y, z1 - w), slot)
    m.box((x1 - w, y - d, z0 + w), (x1, y, z1 - w), slot)


def sash(m, x0, x1, z0, z1, y0, y1, bottom=0.05, top=0.045, stile=0.045, bar=0.02, bars=1, horns=False,
         slot=LIGHT, glass=None):
    """One sash: stiles, rails, `bars` vertical glazing bars, its panes (into the model `glass` when given: a pane
    the game can break), putty fillets outside."""
    gm = glass if glass is not None else m
    m.box((x0, y0, z0), (x0 + stile, y1, z1), slot, bevel=0.003)
    m.box((x1 - stile, y0, z0), (x1, y1, z1), slot, bevel=0.003)
    m.box((x0 + stile, y0, z1 - top), (x1 - stile, y1, z1), slot, bevel=0.003)
    m.box((x0 + stile, y0, z0), (x1 - stile, y1, z0 + bottom), slot, bevel=0.003)
    if horns:
        for x in (x0, x1 - stile):
            m.box((x + 0.004, y0 + 0.003, z0 - 0.05), (x + stile - 0.004, y1 - 0.003, z0), slot, bevel=0.003)
    gx0, gx1, gz0, gz1 = x0 + stile, x1 - stile, z0 + bottom, z1 - top
    cuts = [gx0] + [gx0 + (gx1 - gx0) * (i + 1) / (bars + 1) for i in range(bars)] + [gx1]
    ym = y0 + (y1 - y0) * 0.45
    for i in range(1, len(cuts) - 1):
        c = cuts[i]
        m.box((c - bar / 2, y0 + 0.002, gz0), (c + bar / 2, y1 - 0.002, gz1), slot, bevel=0.002)
    for i in range(len(cuts) - 1):
        a = cuts[i] + (bar / 2 if i > 0 else 0.0)
        b = cuts[i + 1] - (bar / 2 if i < len(cuts) - 2 else 0.0)
        gm.box((a - 0.004, ym - 0.002, gz0 - 0.004), (b + 0.004, ym + 0.002, gz1 + 0.004), GLASS)
        _putty(m, a, b, gz0, gz1, ym - 0.002, slot=slot)


def sash_geometry(o, y0=0.015):
    x0, x1, z0, z1 = o.u + 0.004, o.u1 - 0.004, o.sill + 0.012, o.head - 0.004
    sx0, sx1, sz0, sz1 = x0 + 0.055, x1 - 0.055, z0 + 0.03, z1 - 0.055
    zm = (sz0 + sz1) / 2
    return {"x": (x0, x1), "z": (z0, z1), "sx": (sx0, sx1), "sz": (sz0, sz1), "zm": zm,
            "lower": (sx0 + 0.002, sx1 - 0.002, sz0, zm + 0.017), "lower_y": (y0 + 0.040, y0 + 0.068),
            "travel": round(sz1 - (zm + 0.017) - 0.02, 3)}


def sash_window(m, o, y0=0.015, lower_into=None, slot=LIGHT, upper_glass=None):
    """A sash window 2 over 2 inside the 0.10 m shell wall (frame y0 .. y0 + 0.07): box frame with pulley stiles,
    head, sloped timber sill and parting beads, the upper sash outside, the lower sash inside. lower_into: build the
    lower sash into that model (the stair window's sash slides up)."""
    g = sash_geometry(o, y0)
    (x0, x1), (z0, z1), (sx0, sx1), (sz0, sz1), zm = g["x"], g["z"], g["sx"], g["sz"], g["zm"]
    y1 = y0 + 0.07
    m.box((x0, y0, z0), (x0 + 0.055, y1, z1), slot, bevel=0.004)
    m.box((x1 - 0.055, y0, z0), (x1, y1, z1), slot, bevel=0.004)
    m.box((x0 + 0.055, y0, z1 - 0.055), (x1 - 0.055, y1, z1), slot, bevel=0.004)
    m.box((x0 + 0.055, y0 - 0.028, z0), (x1 - 0.055, y1, z0 + 0.03), slot, bevel=0.004)          # sill
    m.box((x0 + 0.055, y0 - 0.034, z0 + 0.012), (x1 - 0.055, y0 - 0.022, z0 + 0.03), slot)          # sill nose
    for x in (x0 + 0.055, x1 - 0.067):                                                                # parting beads
        m.box((x, y0 + 0.031, z0 + 0.03), (x + 0.012, y0 + 0.039, z1 - 0.055), slot)
    sash(m, sx0 + 0.002, sx1 - 0.002, zm - 0.017, sz1, y0 + 0.002, y0 + 0.030, bottom=0.034, horns=True, slot=slot,
         glass=upper_glass)
    t = lower_into if lower_into is not None else m
    sash(t, sx0 + 0.002, sx1 - 0.002, sz0, zm + 0.017, y0 + 0.040, y0 + 0.068, bottom=0.07, top=0.034, slot=slot)
    for x in (sx0 + 0.12, sx1 - 0.14):                                                                # sash lifts
        t.box((x, y0 + 0.068, sz0 + 0.025), (x + 0.02, y0 + 0.076, sz0 + 0.05), "Brass_Aged")
    t.box(((sx0 + sx1) / 2 - 0.03, y0 + 0.05, zm + 0.017), ((sx0 + sx1) / 2 + 0.03, y0 + 0.068, zm + 0.027),
          "Brass_Aged", bevel=0.002)                                                                  # fitch catch
    return g


def blind(m, o, frac, y=0.086, pitch=0.026, slot=GLOW):
    """A venetian blind inside the window (behind the lower sash, in the wall's depth): head rail, slats over the top
    `frac` of the opening (the glowing part when the room is lit), bottom rail, two ladder tapes. Behind the slats the
    room's light in the slats' own slot: a sheet 8 mm back, seen from the street only (no face to the room) (walk 2: the 5 mm gaps on the 26 mm pitch showed the dark
    room plaster, a dark line every 2 pixels from the street, and the lit blinds and the sash bars in front of them
    flashed; closed, overlapping slats flashed more, their down-facing edges striped the blind)."""
    x0, x1 = o.u + 0.07, o.u1 - 0.07
    top = o.head - 0.06
    low = top - frac * (o.head - o.sill - 0.08)
    m.box((x0 - 0.01, y, top), (x1 + 0.01, y + 0.012, top + 0.04), LIGHT)
    z = top - 0.004
    k = 0
    while z - 0.022 > low:
        dy = 0.0015 if k % 2 else 0.0
        m.box((x0, y + 0.002 + dy, z - 0.021), (x1, y + 0.008 + dy, z), slot, core=False)
        z -= pitch
        k += 1
    m.box((x0, y + 0.001, z - 0.024), (x1, y + 0.010, z), LIGHT)
    m.box((x0, y + 0.016, z), (x1, y + 0.018, top - 0.004), slot, skip=("+y",), core=False)
    for x in (x0 + 0.12, x1 - 0.13):
        m.box((x, y + 0.0002, z), (x + 0.012, y + 0.0012, top), "Fabric_Felt", core=False)
    return {"bottom": round(z - 0.024, 3)}


def hinge_knuckles(m, x, y, zs, r=0.009, h=0.10, slot="Stainless_Brushed"):
    for z in zs:
        m.cyl((x, y, z), (x, y, z + h), r, slot, segs=8)


def unity_open_sign(pivot, free, toward):
    """+1 if a positive Unity yaw (clockwise seen from above; x east, z north) swings the free end of a leaf hinged at
    pivot towards the plan direction `toward`, else -1."""
    ex, ez = free[0] - pivot[0], free[1] - pivot[1]
    vx, vz = ez, -ex
    return 1 if vx * toward[0] + vz * toward[1] > 0 else -1
