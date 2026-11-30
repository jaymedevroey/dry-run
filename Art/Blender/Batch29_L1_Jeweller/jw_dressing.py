"""What the street sees behind the jeweller's glass: the O03 window display (stepped plinths, neck busts with
necklaces, ring cones, ring trays, watch pillows, earring stands, a lit back panel, a pelmet with downlights and a
concealed light strip) and the showroom backdrop shell (floor, walls, ceiling with light panels, wall cases, counter
silhouettes) that stands in for the playable interior until that package replaces it. Level plan coordinates
(Blender x, y = level x, z), pivot on the level origin. Glowing parts only on Emit_Window_Warm."""

import math

from mathutils import Matrix, Vector

from drylib import shapes as SH
import jwlib as J

GLOW = "Emit_Window_Warm"
VENEER = "Wood_Veneer"
CREAM = "Plastic_White_Aged"
LINEN = "Fabric_Linen"
VELVET = "Fabric_Velvet"
GOLD = "Gold_Polished"
SILVER = "Stainless_Brushed"
WALL = "Paint_Wall_Old"
GLASS = "Glass_Window"
DARK = "Plastic_Dark"
LABEL = "Paper_Label"
FLOOR = "Floor_Terrazzo"

BUST = [(0.0, 0.0), (0.075, 0.0), (0.075, 0.014), (0.03, 0.03), (0.028, 0.09), (0.10, 0.15), (0.125, 0.21),
        (0.12, 0.25), (0.07, 0.29), (0.042, 0.32), (0.04, 0.44), (0.03, 0.455), (0.0, 0.46)]
BUST_SX, BUST_SY = 1.45, 0.55


def _bust_r(z):
    for (r0, z0), (r1, z1) in zip(BUST[:-1], BUST[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return 0.04


def bust(m, cx, cy, z0, scale=1.0, chains=(("g", 0.31, 0.09),)):
    """A neck bust on a plinth top z0 (flattened lathe), its necklaces draped over the chest: (metal, top z, drop)."""
    at = Matrix.Translation((cx, cy, z0)) @ Matrix.Diagonal((BUST_SX * scale, BUST_SY * scale, scale, 1.0))
    SH.lathe(m, BUST, LINEN, segs=14, at=at)
    for metal, zt, drop in chains:
        slot = GOLD if metal == "g" else SILVER
        pts = []
        for i in range(13):
            t = -1.0 + 2.0 * i / 12
            zr = zt - drop * (1.0 - t * t)
            half = _bust_r(zr) * BUST_SX
            x = cx + scale * 0.92 * _bust_r(zt) * BUST_SX * t if abs(t) > 0.0 else cx
            x = cx + scale * t * min(half, 0.95 * _bust_r(zt) * BUST_SX)
            depth = _bust_r(zr) * BUST_SY * math.sqrt(max(0.0, 1.0 - (abs(t) * 0.9) ** 2))
            pts.append(Vector((x, cy - scale * depth - 0.004, z0 + scale * zr)))
        for a, b in zip(pts[:-1], pts[1:]):
            m.cyl(a, b, 0.0035, slot, segs=6)
        p = pts[6]
        m.cyl((p.x, p.y, p.z - 0.004), (p.x, p.y, p.z - 0.03), 0.009, slot, segs=8)      # pendant
        m.cyl((p.x, p.y - 0.001, p.z - 0.018), (p.x, p.y - 0.008, p.z - 0.018), 0.006, "Glass_Laminated", segs=8)


def ring_cone(m, x, y, z0):
    SH.lathe(m, [(0.0, 0.0), (0.028, 0.0), (0.011, 0.085), (0.0, 0.09)], VELVET, segs=10,
             at=Matrix.Translation((x, y, z0)))
    for zz, r, s in ((0.035, 0.0185, GOLD), (0.06, 0.014, SILVER)):
        m.cyl((x, y, z0 + zz), (x, y, z0 + zz + 0.006), r, s, segs=12)


def ring_tray(m, x, y, z0, w=0.26, d=0.15):
    m.box((x - w / 2, y - d / 2, z0), (x + w / 2, y + d / 2, z0 + 0.03), VELVET, bevel=0.004)
    for i in range(5):
        for k in range(3):
            px = x - w / 2 + 0.035 + i * (w - 0.07) / 4
            py = y - d / 2 + 0.035 + k * (d - 0.07) / 2
            m.cyl((px, py, z0 + 0.03), (px, py, z0 + 0.04), 0.009, GOLD if (i + k) % 2 == 0 else SILVER, segs=8)


def watch_pillow(m, x, y, z0):
    m.box((x - 0.045, y - 0.03, z0), (x + 0.045, y + 0.03, z0 + 0.055), VELVET, bevel=0.012)
    m.box((x - 0.016, y - 0.034, z0 + 0.004), (x + 0.016, y + 0.034, z0 + 0.058), SILVER)
    m.cyl((x, y - 0.034, z0 + 0.03), (x, y - 0.044, z0 + 0.03), 0.021, GOLD, segs=12)
    m.cyl((x, y - 0.044, z0 + 0.03), (x, y - 0.046, z0 + 0.03), 0.017, "Plastic_White", segs=12)


def earring_stand(m, x, y, z0):
    m.cyl((x, y, z0), (x, y, z0 + 0.006), 0.035, SILVER, segs=10)
    m.cyl((x, y, z0 + 0.006), (x, y, z0 + 0.22), 0.004, SILVER, segs=6)
    m.cyl((x - 0.075, y, z0 + 0.215), (x + 0.075, y, z0 + 0.215), 0.004, SILVER, segs=6)
    for k in range(4):
        px = x - 0.06 + k * 0.04
        m.cyl((px, y, z0 + 0.212), (px, y, z0 + 0.17), 0.002, GOLD, segs=4)
        m.cyl((px, y, z0 + 0.17), (px, y, z0 + 0.155), 0.007, GOLD if k % 2 else SILVER, segs=8)


def tag(m, x, y, z0):
    """A folded price card."""
    m.box((x - 0.025, y - 0.004, z0), (x + 0.025, y, z0 + 0.03), LABEL)


def window_display(m, data, o3, mullions):
    """O03 display bay (JSON jeweller.floors.ground.windows[0].display): bed, closed back with three lit panels between
    veneer pilasters on the mullion lines, pelmet with downlights, a concealed strip behind the head, and three
    stepped groups of plinths dressed with jewellery."""
    ground = next(f for f in data["jeweller"]["floors"] if f["id"] == "ground")
    disp = ground["windows"][0]["display"]
    x0 = disp["x0"] if "x0" in disp else min(disp["a"][0], disp["b"][0])        # 30-11 JSON: a, b on the wall line
    x1 = disp["x1"] if "x1" in disp else max(disp["a"][0], disp["b"][0])
    bed, depth = disp["bed_y"], disp["depth"]
    y0 = J.T + 0.012
    yb = J.T + depth
    head = o3.head
    lights = []
    # bed and its cloth
    m.box((x0, y0, 0.0), (x1, yb, bed - 0.015), VENEER, skip=("-z",))
    m.box((x0, y0, bed - 0.015), (x1, yb, bed), LINEN)
    # back: a veneer wall to the head, three lit panels between pilasters on the mullion lines
    m.box((x0 - 0.02, yb, 0.0), (x1 + 0.02, yb + 0.06, head), VENEER, skip=("-z",))
    cuts = [x0 + 0.05] + [c for mx in mullions for c in (mx - 0.05, mx + 0.05)] + [x1 - 0.05]
    for a, b in zip(cuts[0::2], cuts[1::2]):
        # the back panel: linen, washed from a strip at its foot and a trough at its head (a fully emissive panel
        # burns out at the night key)
        m.box((a, yb - 0.012, bed + 0.03), (b, yb - 0.002, head - 0.12), LINEN)
        m.box((a, yb - 0.05, bed), (b, yb - 0.012, bed + 0.03), GLOW)
        m.box((a, yb - 0.05, head - 0.16), (b, yb - 0.012, head - 0.12), GLOW)
    for mx in mullions:
        m.box((mx - 0.05, yb - 0.045, bed), (mx + 0.05, yb, head - 0.04), VENEER, bevel=0.004)
    for xa, xb in ((x0 - 0.02, x0 + 0.05), (x1 - 0.05, x1 + 0.02)):
        m.box((xa, yb - 0.045, bed), (xb, yb, head - 0.04), VENEER, bevel=0.004)
    m.box((x0 - 0.02, yb - 0.05, head - 0.12), (x1 + 0.02, yb, head - 0.04), VENEER, bevel=0.004)
    # pelmet ceiling with two rows of downlights; a concealed strip just behind the head, aimed down and back
    m.box((x0 - 0.02, J.T + 0.002, head - 0.04), (x1 + 0.02, yb, head), WALL)
    m.box((x0 + 0.03, J.T + 0.07, head - 0.046), (x1 - 0.03, yb - 0.07, head - 0.04), GLOW)   # luminous ceiling
    n = 7
    for i in range(n):
        x = x0 + 0.2 + i * (x1 - x0 - 0.4) / (n - 1)
        for y in (0.36, 0.66):
            lights.append((x, y, head - 0.07))
    m.box((x0, J.T + 0.01, head - 0.14), (x1, J.T + 0.06, head - 0.04), DARK)
    m.box((x0 + 0.02, J.T + 0.015, head - 0.145), (x1 - 0.02, J.T + 0.055, head - 0.14), GLOW)
    # three groups, one per light of the window
    span = (x1 - x0)
    groups = [(x0 + span * 0.15, 1.0, "rings"), (x0 + span * 0.5, 1.12, "watches"), (x0 + span * 0.85, 1.0, "rings")]
    steps = [(y0 + 0.02, y0 + 0.27, 0.16), (y0 + 0.27, y0 + 0.50, 0.30), (y0 + 0.50, yb - 0.08, 0.46)]
    for gi, (c, sc, kind) in enumerate(groups):
        w = [0.86, 0.66, 0.42]
        tops = []
        for k, (ya, yb_, h) in enumerate(steps):
            hh = h * (1.08 if gi == 1 else 1.0)
            ztop = bed + hh
            m.box((c - w[k] / 2, ya, bed), (c + w[k] / 2, yb_, ztop), CREAM, bevel=0.006)
            m.box((c - w[k] / 2 - 0.004, ya - 0.004, ztop - 0.018), (c + w[k] / 2 + 0.004, ya + 0.004, ztop),
                  VENEER)
            tops.append(ztop)
        # back step: the bust; middle: cones or watch pillows; front: a ring tray, an earring stand, cards
        yb_mid = (steps[2][0] + steps[2][1]) / 2
        chains = [("g", 0.312, 0.085)] if gi != 1 else [("g", 0.315, 0.06), ("s", 0.305, 0.115)]
        bust(m, c, yb_mid, tops[2], sc, chains)
        ym = (steps[1][0] + steps[1][1]) / 2
        if kind == "rings":
            for dx in (-0.22, 0.22):
                ring_cone(m, c + dx, ym, tops[1])
        else:
            for dx in (-0.22, -0.11, 0.11, 0.22):
                watch_pillow(m, c + dx, ym, tops[1])
        yf = (steps[0][0] + steps[0][1]) / 2
        ring_tray(m, c - 0.17, yf, tops[0])
        earring_stand(m, c + 0.22, yf + 0.03, tops[0])
        tag(m, c + 0.03, steps[0][0] + 0.04, tops[0])
        tag(m, c - 0.12, steps[1][0] + 0.04, tops[1])
    return {"lights": lights, "bay": [x0, x1, y0, yb], "bed": bed}


# ---------------------------------------------------------------- showroom backdrop

def inset(poly, d):
    """Offset a counter-clockwise plan polygon inwards by d (every edge moved d to its left)."""
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        e = (b - a).normalized()
        nrm = Vector((-e.y, e.x))
        lines.append((a + nrm * d, e))
    out = []
    for i in range(n):
        p1, d1 = lines[i - 1]
        p2, d2 = lines[i]
        den = d1.x * d2.y - d1.y * d2.x
        t = ((p2.x - p1.x) * d2.y - (p2.y - p1.y) * d2.x) / den
        out.append((p1.x + d1.x * t, p1.y + d1.y * t))
    return out


def room(m, poly, z0, z1, floor, wall, ceil, open_edges=()):
    """A room seen from inside: floor up, ceiling down, walls facing in; no wall on the edges in open_edges (edge i
    runs from poly[i] to poly[i + 1]): there the shell's own inner face, with its door and window, closes it."""
    lo = [m._vert((p[0], p[1], z0), True) for p in poly]
    hi = [m._vert((p[0], p[1], z1), True) for p in poly]
    J._face(m, lo, floor)
    J._face(m, list(reversed(hi)), ceil)
    n = len(poly)
    for i in range(n):
        if i in open_edges:
            continue
        j = (i + 1) % n
        J._face(m, (lo[i], hi[i], hi[j], lo[j]), wall)
    m.parts += 1


def wall_case(m, a, b, depth, z1=2.25, bays=3):
    """Lit wall cases against the wall from plan a to b (room on the left of a -> b): veneer carcass, cupboard below,
    a glazed case with a lit back and two glass shelves above, a cornice."""
    A, B = Vector(a), Vector(b)
    L = (B - A).length
    e = (B - A) / L
    nrm = Vector((-e.y, e.x))
    fr = Matrix(((e.x, nrm.x, 0, A.x), (e.y, nrm.y, 0, A.y), (0, 0, 1, 0), (0, 0, 0, 1)))
    m.push(fr)
    try:
        m.box((0.0, 0.0, 0.0), (L, depth, 0.88), VENEER, bevel=0.004)
        m.box((0.0, 0.0, 0.88), (L, depth, 0.92), VENEER)
        m.box((0.0, 0.0, z1 - 0.06), (L, depth + 0.03, z1), VENEER, bevel=0.004)
        w = L / bays
        for k in range(bays):
            u0, u1 = k * w, (k + 1) * w
            m.box((u0, 0.0, 0.92), (u0 + 0.04, depth, z1 - 0.06), VENEER)
            ue = u1 - 0.04 if k == bays - 1 else u1
            m.box((u0 + 0.04, 0.0, 0.92), (ue, 0.012, z1 - 0.06), GLOW)                       # lit back
            m.box((u0 + 0.04, 0.012, z1 - 0.12), (ue, depth - 0.03, z1 - 0.06), GLOW)         # light trough
            for zs in (1.32, 1.72):
                m.box((u0 + 0.04, 0.012, zs), (u1, depth - 0.03, zs + 0.01), GLASS)
                for i in range(4):
                    uu = u0 + 0.12 + i * (w - 0.24) / 3
                    m.box((uu - 0.04, 0.1, zs + 0.01), (uu + 0.04, 0.18, zs + 0.06), CREAM if i % 2 else VELVET)
            m.box((u0 + 0.04, depth - 0.012, 0.92), (u1, depth - 0.004, z1 - 0.06), GLASS)
        m.box((L - 0.04, 0.0, 0.92), (L, depth, z1 - 0.06), VENEER)
    finally:
        m.pop()


def counter(m, x0, y0, x1, y1, h=0.95):
    """A showcase counter: veneer base on a dark plinth, a lit tray under a glass top in a veneer rim."""
    m.box((x0 + 0.05, y0 + 0.05, 0.0), (x1 - 0.05, y1 - 0.05, 0.08), DARK)
    m.box((x0, y0, 0.08), (x1, y1, h - 0.17), VENEER, bevel=0.005)
    m.box((x0 + 0.03, y0 + 0.03, h - 0.17), (x1 - 0.03, y1 - 0.03, h - 0.15), GLOW)
    for (a, b) in (((x0, y0, h - 0.17), (x1, y0 + 0.03, h)), ((x0, y1 - 0.03, h - 0.17), (x1, y1, h)),
                   ((x0, y0 + 0.03, h - 0.17), (x0 + 0.03, y1 - 0.03, h)),
                   ((x1 - 0.03, y0 + 0.03, h - 0.17), (x1, y1 - 0.03, h))):
        m.box(a, b, VENEER)
    m.box((x0 + 0.03, y0 + 0.03, h - 0.012), (x1 - 0.03, y1 - 0.03, h - 0.004), GLASS)
    n = max(2, int((x1 - x0) / 0.3)) if (x1 - x0) > (y1 - y0) else max(2, int((y1 - y0) / 0.3))
    for i in range(n):
        t = (i + 0.5) / n
        px = x0 + (x1 - x0) * t if (x1 - x0) > (y1 - y0) else (x0 + x1) / 2
        py = (y0 + y1) / 2 if (x1 - x0) > (y1 - y0) else y0 + (y1 - y0) * t
        m.box((px - 0.07, py - 0.05, h - 0.15), (px + 0.07, py + 0.05, h - 0.13), VELVET if i % 2 else CREAM)


def shop_backdrop(m, footprint):
    """The showroom as seen from the street: a closed inward-facing shell 0.11 m inside B01's walls (veneer floor,
    old-paint walls and ceiling, skirting), four ceiling light panels and a fifth over the door wedge, lit wall cases
    on the north and east walls, the staff door, an L of showcase counters and a tower case by the door."""
    fp = [tuple(p) for p in footprint]
    if J.area2(fp) < 0:
        fp = fp[::-1]
    inner = inset(fp, J.T + 0.01)
    street = [i for i in range(len(fp)) if fp[i] in ((0.0, 0.0), (-1.3, 2.2))]   # the shop-window and door faces
    room(m, inner, 0.0, 3.0, FLOOR, WALL, WALL, open_edges=street)
    lights = []
    for (cx, cy, h) in ((2.3, 2.1, 0.6), (4.5, 2.1, 0.6), (2.3, 4.5, 0.6), (4.5, 4.5, 0.6), (0.15, 1.15, 0.45)):
        m.box((cx - h - 0.03, cy - h - 0.03, 2.975), (cx + h + 0.03, cy + h + 0.03, 2.99), DARK)
        m.box((cx - h, cy - h, 2.97), (cx + h, cy + h, 2.975), GLOW)
        lights.append((cx, cy, 2.9))
    # skirting round the long walls
    m.box((1.12, 5.85, 0.0), (5.88, 5.89, 0.12), VENEER)
    m.box((5.85, 0.12, 0.0), (5.89, 5.85, 0.12), VENEER)
    # wall cases: north wall (facing south) and east wall (facing west), the staff door between the east cases
    wall_case(m, (5.86, 5.89), (1.2, 5.89), 0.45, bays=4)
    wall_case(m, (5.89, 0.3), (5.89, 3.25), 0.42, bays=2)
    wall_case(m, (5.89, 4.65), (5.89, 5.4), 0.42, bays=1)
    wall_case(m, (0.95, 2.09), (-0.72, 2.09), 0.38, bays=2)        # straight ahead through the front door
    m.box((5.86, 3.35, 0.0), (5.89, 4.55, 2.2), "Timber_Painted_Light")
    m.box((5.84, 3.42, 0.0), (5.86, 4.48, 2.12), VENEER)
    m.cyl((5.84, 3.55, 1.02), (5.79, 3.55, 1.02), 0.01, SILVER, segs=8)
    # counters: one across the room, one returning along the east side, a tower case by the door
    counter(m, 1.7, 3.0, 4.3, 3.6)
    counter(m, 4.5, 1.4, 5.1, 3.6)
    m.box((0.25, 0.25, 0.0), (0.75, 0.75, 0.9), VENEER, bevel=0.005)
    m.box((0.27, 0.27, 0.9), (0.73, 0.73, 1.9), GLASS)
    m.box((0.3, 0.3, 0.9), (0.7, 0.7, 0.92), GLOW)
    m.box((0.25, 0.25, 1.9), (0.75, 0.75, 1.98), VENEER, bevel=0.005)
    for zs in (1.25, 1.6):
        m.box((0.3, 0.3, zs), (0.7, 0.7, zs + 0.01), GLASS)
    return {"lights": lights, "inner": [[round(a, 3), round(b, 3)] for a, b in inner]}
