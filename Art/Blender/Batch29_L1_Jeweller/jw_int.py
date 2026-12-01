"""The jeweller's interior architecture on the 30-11 plan (LEVEL_L1 4, 20.5; docs/level/L1_block.json jeweller.floors):
every room of the three floors as modelled surfaces, split by floor for lighting and culling.

    Int_Basement  basement walls (bare brick, damp), floor, the ground floor's slab (the basement's ceiling), the pier
                  under the light shaft of O04
    Int_Ground    the lining of every shell wall, the partitions with their 1.1 x 2.1 m kit openings, floor finishes,
                  the first floor's slab (the ground floor's ceilings), the showroom's beams where the party walls to
                  B04 and B02 stood, skirting, panelled dado, picture rail, cornice, ceiling roses, window and door
                  linings, conduit in the staff rooms
    Int_First     the same upstairs; the office's ceiling rakes under B04's slope
Walls and linings come from one plan grid per floor: every cell between the rooms' inner faces (JSON centre lines
+- 0.1 m) that is not the shells' masonry (J.TW behind the line) is wall, cut by the doors and windows of the JSON;
each face takes the finish of the room it faces. The canted door face's lining is drawn in its own frame.
Level plan coordinates (Blender x, y = level x, z; Blender z = level y), pivot on the level origin."""

import math

from mathutils import Matrix, Vector, noise

from drylib import kit_l1 as K
import jwlib as J
import jw_weather as W

TW, LIN, HW = J.TW, J.LIN, 0.10
FIN = 0.01                                     # floor finish
LEVELS = {"basement": (-2.6, -0.2), "ground": (0.0, 3.0), "first": (3.2, 6.2)}
SLAB_TOP = {"basement": -2.61, "ground": -0.01, "first": 3.19}     # wall fill starts here (under the finish)
LIGHT, DARK, VENEER = "Timber_Painted_Light", "Timber_Painted_Dark", "Wood_Veneer"
CONDUIT = "Paint_Enclosure_Grey"
DOOR_A, DOOR_B = (-1.3, 2.2), (0.0, 0.0)

FINISH = {                      # floor, walls, ceiling, trim set
    "Showroom":        ("Floor_Terrazzo", "Plaster_Int_White", "Plaster_Int_White", "public"),
    "Back Hall":       ("Floor_Vinyl", "Plaster_Int_Staff", "Plaster_Int_Staff", "staff"),
    "Stairwell":       ("Floor_Vinyl", "Plaster_Int_Staff", "Plaster_Int_Staff", None),
    "Strong Room":     ("Concrete_Slab", "Plaster_Int_Staff", "Plaster_Int_Staff", None),
    "Office":          ("Floor_Boards", "Plaster_Int_White", "Plaster_Int_White", "office"),
    "Workshop":        ("Floor_Boards", "Plaster_Int_Staff", "Plaster_Int_Staff", "staff"),
    "Upper Hall":      ("Floor_Boards", "Plaster_Int_White", "Plaster_Int_White", "staff"),
    "Staff Room":      ("Floor_Vinyl", "Plaster_Int_Staff", "Plaster_Int_Staff", "staff"),
    "Cellar":          ("Concrete_Slab", "Brick_RedBrown", "Concrete_Slab", None),
    "Basement Stairs": ("Concrete_Slab", "Brick_RedBrown", "Concrete_Slab", None),
    "Utility":         ("Concrete_Slab", "Brick_RedBrown", "Concrete_Slab", None),
}
FALLBACK = {"basement": "Brick_RedBrown", "ground": "Plaster_Int_Staff", "first": "Plaster_Int_Staff"}

# Shell walls: (a, b) outer face on the JSON line, masonry to the left of a -> b (inwards), y0, y1 (level y).
SHELLS = [
    (DOOR_A, DOOR_B, 0.0, 6.4, "cant"),
    ((0.0, 0.0), (6.0, 0.0), 0.0, 6.4, "B01 south"),
    ((6.0, 0.0), (8.3, 0.0), 0.0, 3.6, "B02 south"),
    ((8.3, 0.0), (8.3, 6.0), 0.0, 3.6, "B02 east"),
    ((6.0, 6.0), (8.3, 6.0), 3.0, 6.4, "B03 south over B02"),
    ((8.3, 6.0), (12.8, 6.0), 0.0, 6.4, "B03 south"),
    ((12.8, 6.0), (12.8, 9.4), 0.0, 6.4, "B03 east"),
    ((12.8, 9.4), (10.8, 9.4), 0.0, 6.4, "B03 north"),
    ((10.8, 9.4), (10.8, 10.4), 0.0, 6.4, "B03 bump east"),
    ((10.8, 10.4), (8.4, 10.4), 0.0, 6.4, "B03 bump north"),
    ((8.4, 10.4), (8.4, 9.4), 0.0, 6.4, "B03 bump west"),
    ((8.4, 9.4), (3.6, 9.4), 0.0, 6.4, "B03 north"),
    ((3.6, 9.4), (3.6, 6.0), 0.0, 6.4, "B03 west"),
    ((3.6, 6.0), (1.0, 6.0), 0.0, 6.4, "B01 north"),
    ((6.0, 0.0), (6.0, 6.0), 3.0, 6.4, "B01 east"),
    ((-1.3, 6.0), (-1.3, 2.2), 0.0, 5.8, "B04 west"),
    ((1.0, 6.0), (-1.3, 6.0), 0.0, 7.2, "B04 north"),
]
SHAFT = (2.82, 4.58, 0.0, 0.30)            # the light shaft's masonry (B01 shell): x0, x1, z0, z1; y -1.28 .. 0.62


# ---------------------------------------------------------------- plan geometry

def pip(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def ccw(pts):
    pts = [tuple(p) for p in pts]
    return pts if J.area2(pts) > 0 else pts[::-1]


def left(d):
    return Vector((-d.y, d.x))


def offset_poly(pts, offs):
    """Offset every edge i (pts[i] -> pts[i+1]) of the CCW polygon pts inwards by offs[i]."""
    n = len(pts)
    P = [Vector(p) for p in pts]
    D = [(P[(i + 1) % n] - P[i]).normalized() for i in range(n)]
    out = []
    for i in range(n):
        a, b = (i - 1) % n, i
        pa, pb = P[i] + left(D[a]) * offs[a], P[i] + left(D[b]) * offs[b]
        cr = D[a].x * D[b].y - D[a].y * D[b].x
        if abs(cr) < 1e-9:
            out.append((pa.x, pa.y))
            if (pa - pb).length > 1e-7:
                out.append((pb.x, pb.y))
            continue
        t = ((pb - pa).x * D[b].y - (pb - pa).y * D[b].x) / cr
        q = pa + D[a] * t
        out.append((q.x, q.y))
    clean = []
    for p in out:
        if not clean or (Vector(p) - Vector(clean[-1])).length > 1e-7:
            clean.append(p)
    if (Vector(clean[0]) - Vector(clean[-1])).length < 1e-7:
        clean.pop()
    return clean


def inset(pts, d=HW):
    return offset_poly(pts, [d] * len(pts))


def shells_at(y):
    return [s for s in SHELLS if s[2] < y < s[3]]


def on_shell(p, q, y):
    """Does the edge p -> q (CCW room polygon, room on its left) run along the inner side of a shell present at y?"""
    m = (Vector(p) + Vector(q)) / 2
    de = (Vector(q) - Vector(p)).normalized()
    for a, b, y0, y1, _ in shells_at(y):
        A, B = Vector(a), Vector(b)
        L = (B - A).length
        d = (B - A) / L
        if abs(d.x * de.y - d.y * de.x) > 1e-6:
            continue
        if left(d).dot(left(de)) < 0.99:
            continue
        rel = m - A
        if abs(rel.x * left(d).x + rel.y * left(d).y) > 1e-5:
            continue
        t = rel.dot(d)
        if -1e-6 < t < L + 1e-6:
            return True
    return False


def split_on_shells(pts, y):
    """Insert shell end points that lie inside the polygon's edges."""
    ends = {tuple(p) for s in shells_at(y) for p in (s[0], s[1])}
    out = []
    n = len(pts)
    for i in range(n):
        p, q = Vector(pts[i]), Vector(pts[(i + 1) % n])
        out.append(tuple(p))
        d = q - p
        L = d.length
        mids = []
        for e in ends:
            r = Vector(e) - p
            t = r.dot(d) / (L * L)
            if 1e-6 < t < 1 - 1e-6 and abs(r.x * d.y - r.y * d.x) / L < 1e-6:
                mids.append((t, e))
        out.extend(e for _, e in sorted(mids))
    return out


def slab_poly(pts, y):
    """A slab's plan: the room's centre-line polygon pulled back to the shells' masonry wherever a shell stands."""
    pts = split_on_shells(ccw(pts), y)
    n = len(pts)
    offs = [TW if on_shell(pts[i], pts[(i + 1) % n], y) else 0.0 for i in range(n)]
    return offset_poly(pts, offs)


def solid(m, pts, y0, y1, bottom, top=None, side=None):
    """A closed prism on the CCW plan polygon pts from y0 to y1 with its own slot per face kind."""
    pts = ccw(pts)
    lo = [m._vert((p[0], p[1], y0), True) for p in pts]
    hi = [m._vert((p[0], p[1], y1), True) for p in pts]
    bi, ti, si = m.slot(bottom), m.slot(top or bottom), m.slot(side or bottom)
    m.bm.faces.new(list(reversed(lo))).material_index = bi
    m.bm.faces.new(hi).material_index = ti
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        m.bm.faces.new((lo[i], lo[j], hi[j], hi[i])).material_index = si
    m.parts += 1


# ---------------------------------------------------------------- the plan

class Plan:
    def __init__(self, data):
        self.data = data
        self.fp = {b["id"]: ccw(b["footprint"]) for b in data["buildings"] if b["id"] in ("B01", "B02", "B03", "B04")}
        self.rooms = {}
        self.doors = {}
        self.windows = {}
        self.stairs = {}
        for f in data["jeweller"]["floors"]:
            if f["id"] not in LEVELS:
                continue
            rs = []
            for r in f["rooms"]:
                poly = r.get("polygon") or [(r["rect"][0], r["rect"][1]), (r["rect"][2], r["rect"][1]),
                                            (r["rect"][2], r["rect"][3]), (r["rect"][0], r["rect"][3])]
                poly = ccw(poly)
                rs.append({"name": r["name"], "poly": poly, "inner": inset(poly), "zone": r["zone"]})
            self.rooms[f["id"]] = rs
            self.doors[f["id"]] = f["doors"]
            self.stairs[f["id"]] = f["stairs"]
        self.ops = {o["id"]: o for o in data["openings"] if o.get("building") in ("B01", "B02", "B03", "B04")}
        n = (Vector(DOOR_B) - Vector(DOOR_A)).normalized()
        self.cant_d = n
        self.cant_n = left(n)
        self.cant_L = (Vector(DOOR_B) - Vector(DOOR_A)).length

    def in_fp(self, x, z, floor="ground"):
        """Inside the jeweller's parts that have this floor (B02, the side passage, is one storey)."""
        return any(pip(x, z, p) for k, p in self.fp.items() if not (floor == "first" and k == "B02"))

    def room_at(self, floor, x, z):
        for r in self.rooms[floor]:
            if pip(x, z, r["inner"]):
                return r
        return None

    def room_near(self, floor, x, z, reach=(0.0, 0.06, 0.15, 0.3)):
        for d in reach:
            for dx, dz in ((0, 0), (d, 0), (-d, 0), (0, d), (0, -d)):
                r = self.room_at(floor, x + dx, z + dz)
                if r:
                    return r
        return None

    def cant_uv(self, x, z):
        r = Vector((x, z)) - Vector(DOOR_A)
        return r.dot(self.cant_d), r.dot(self.cant_n)

    def in_cant_zone(self, x, z):
        u, v = self.cant_uv(x, z)
        return -0.02 <= u <= self.cant_L + 0.02 and v < HW - 1e-6

    def cant_inner(self, u):
        p = Vector(DOOR_A) + self.cant_d * u + self.cant_n * HW
        return p

    def openings(self, floor):
        """Every cut through a wall on this floor: (a, b, y0, y1, name). Doors of the JSON (kit 1.1 x 2.1), the
        exterior openings of the shells (lining cut), O04's shaft mouth."""
        y_f, y_c = LEVELS[floor]
        out = []
        for d in self.doors[floor]:
            if d["name"] == "Front Door":
                continue                                    # on the canted face: its lining is drawn apart
            top = y_f + d["height"]
            if d["name"] == "Canal Door":
                top = y_f + 2.6                             # the fanlight over the leaf
            out.append((tuple(d["a"]), tuple(d["b"]), -99.0, top, d["name"]))
        for k, o in self.ops.items():
            if k in ("O01", "O02", "O05", "O08", "O09", "O11", "O15"):
                continue                                    # doors above, the cant apart, the dormer in the roof
            if k == "O04":
                if floor == "ground":
                    out.append(((2.9, 0.0), (4.5, 0.0), -99.0, 0.62, "O04 shaft"))
                continue
            if o["head"] <= y_f or o["sill"] >= y_c:
                continue
            out.append((tuple(o["a"]), tuple(o["b"]), o["sill"], o["head"], k))
        return out


# ---------------------------------------------------------------- walls from the plan grid

def breakpoints(plan):
    xs, zs = set(), set()
    vals_x, vals_z = set(), set()
    for f, rs in plan.rooms.items():
        for r in rs:
            for x, z in r["poly"]:
                vals_x.add(x)
                vals_z.add(z)
    for s in SHELLS:
        for x, z in (s[0], s[1]):
            vals_x.add(x)
            vals_z.add(z)
    for v in vals_x:
        for d in (-HW, -TW, 0.0, TW, HW):
            xs.add(round(v + d, 5))
    for v in vals_z:
        for d in (-HW, -TW, 0.0, TW, HW):
            zs.add(round(v + d, 5))
    for f in LEVELS:
        for a, b, *_ in plan.openings(f):
            for p in (a, b):
                xs.add(round(p[0], 5))
                zs.add(round(p[1], 5))
    for v in (2.82, 2.9, 4.5, 4.58):
        xs.add(v)
    for v in (0.2, 0.3):
        zs.add(v)
    # where the cant's inner face meets the west (x -1.2) and south (z 0.1) inner faces
    u_w = (-1.2 - plan.cant_inner(0).x) / plan.cant_d.x
    u_s = (HW - plan.cant_inner(0).y) / plan.cant_d.y
    plan.cant_u = (u_w, u_s)
    zs.add(round(plan.cant_inner(u_w).y, 5))
    xs.add(round(plan.cant_inner(u_s).x, 5))
    xs.add(round(J.B04_XS, 5))
    x = -1.3
    while x < J.B04_XS - 0.05:
        xs.add(round(x, 5))
        x += 0.1
    zs.add(2.1)
    return sorted(xs), sorted(zs)


def wall_cells(plan, floor, xs, zs):
    y_f, y_c = LEVELS[floor]
    bot, top = SLAB_TOP[floor], y_c
    ops = plan.openings(floor)
    sh = [s for s in SHELLS if s[2] < top - 1e-3 and s[3] > bot + 1e-3] if floor != "basement" else []
    base_polys = [offset_poly(r["poly"], [-HW] * len(r["poly"])) for r in plan.rooms["basement"]]
    cells = {}
    for i in range(len(xs) - 1):
        cx = (xs[i] + xs[i + 1]) / 2
        for j in range(len(zs) - 1):
            cz = (zs[j] + zs[j + 1]) / 2
            if not plan.in_fp(cx, cz, floor):
                continue
            if floor == "basement":
                if not any(pip(cx, cz, p) for p in base_polys):
                    continue
            elif plan.in_cant_zone(cx, cz):
                continue
            if plan.room_at(floor, cx, cz):
                continue
            shell = False
            for a, b, y0, y1, _ in sh:
                A, B = Vector(a), Vector(b)
                L = (B - A).length
                d = (B - A) / L
                rel = Vector((cx, cz)) - A
                t, v = rel.dot(d), rel.dot(left(d))
                if -1e-6 <= v <= TW + 1e-6 and -1e-6 <= t <= L + 1e-6:
                    shell = True
                    break
            if shell:
                continue
            lo, hi = bot, top
            if floor == "basement" and SHAFT[0] < cx < SHAFT[1] and SHAFT[2] < cz < SHAFT[3]:
                hi = -1.28 if cz > 0.1 else -1.2
            if floor == "first" and xs[i + 1] <= J.B04_XS + 1e-6 and cz > 2.1:
                hi = J.b04_ceil(xs[i + 1])
            ivs = [(lo, hi)]
            for a, b, y0, y1, name in ops:
                A, B = Vector(a), Vector(b)
                L = (B - A).length
                d = (B - A) / L
                rel = Vector((cx, cz)) - A
                t, v = rel.dot(d), rel.dot(left(d))
                if abs(v) <= HW + 1e-6 and 0 < t < L:
                    c0, c1 = max(y0, lo - 1), y1
                    nxt = []
                    for p, q in ivs:
                        if c1 <= p or c0 >= q:
                            nxt.append((p, q))
                            continue
                        if c0 > p:
                            nxt.append((p, c0))
                        if c1 < q:
                            nxt.append((c1, q))
                    ivs = [iv for iv in nxt if iv[1] - iv[0] > 1e-4]
            if ivs:
                cells[(i, j)] = tuple((round(p, 5), round(q, 5)) for p, q in ivs)
    return cells


def merge(cells, ni, nj):
    seen = set()
    rects = []
    for j in range(nj):
        for i in range(ni):
            if (i, j) in seen or (i, j) not in cells:
                continue
            k = cells[(i, j)]
            i1 = i
            while (i1 + 1, j) in cells and (i1 + 1, j) not in seen and cells[(i1 + 1, j)] == k:
                i1 += 1
            j1 = j
            while all((ii, j1 + 1) in cells and (ii, j1 + 1) not in seen and cells[(ii, j1 + 1)] == k
                      for ii in range(i, i1 + 1)):
                j1 += 1
            for ii in range(i, i1 + 1):
                for jj in range(j, j1 + 1):
                    seen.add((ii, jj))
            rects.append((i, i1, j, j1, k))
    return rects


def face_slot(plan, floor, pts):
    votes = {}
    for x, z in pts:
        r = plan.room_near(floor, x, z)
        s = FINISH[r["name"]][1] if r else None
        if s:
            votes[s] = votes.get(s, 0) + 1
    if not votes:
        return FALLBACK[floor]
    return max(votes.items(), key=lambda kv: kv[1])[0]


def build_walls(m, plan, floor, xs, zs):
    cells = wall_cells(plan, floor, xs, zs)
    rects = merge(cells, len(xs) - 1, len(zs) - 1)
    e = 0.006
    for i0, i1, j0, j1, ivs in rects:
        x0, x1, z0, z1 = xs[i0], xs[i1 + 1], zs[j0], zs[j1 + 1]

        def along_x(zz):
            n = max(1, int((x1 - x0) / 0.25))
            return [(x0 + (x1 - x0) * (k + 0.5) / n, zz) for k in range(n)]

        def along_z(xx):
            n = max(1, int((z1 - z0) / 0.25))
            return [(xx, z0 + (z1 - z0) * (k + 0.5) / n) for k in range(n)]

        sl = {"-x": face_slot(plan, floor, along_z(x0 - e)), "+x": face_slot(plan, floor, along_z(x1 + e)),
              "-y": face_slot(plan, floor, along_x(z0 - e)), "+y": face_slot(plan, floor, along_x(z1 + e))}
        mid = [((x0 + x1) / 2, (z0 + z1) / 2)]
        sl["-z"] = sl["+z"] = face_slot(plan, floor, mid)
        for y0, y1 in ivs:
            m.box((x0, z0, y0), (x1, z1, y1), sl["-y"], faces=sl)
    return {"cells": len(cells), "boxes": len(rects)}


def cant_lining(m, plan, floor, o):
    """The lining of the canted door face (its own frame), with O01 + O02 or O05 cut out; upstairs its north end
    stops under the office's raking ceiling."""
    y_f, y_c = LEVELS[floor]
    u_w, u_s = plan.cant_u
    slot = FINISH["Showroom" if floor == "ground" else "Office"][1]
    F = K.facade_frame(DOOR_A, DOOR_B) @ Matrix.Translation((0.0, TW, 0.0))
    bot = SLAB_TOP[floor]
    if floor == "ground":
        d = o["O01"]
        cuts = [K.Opening(d.u, d.width, bot - 1.0, 2.7)]
        spans = [(u_w, u_s, y_c)]
    else:
        w = o["O05"]
        cuts = [K.Opening(w.u, w.width, w.sill, w.head)]
        u_c = (plan.cant_inner(0).y - 2.1) / -plan.cant_d.y
        spans = [(u_w, u_c, J.b04_ceil(plan.cant_inner(u_c).x)), (u_c, u_s, y_c)]
    with K.at(m, F):
        for a, b, top in spans:
            K.wall(m, b - a, top - bot, [c for c in cuts if c.u < b and c.u1 > a], slot, t=LIN, z0=bot, u0=a)
    return spans


# ---------------------------------------------------------------- slabs and finishes

def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


HOLE = (8.5, 7.3, 10.7, 10.3)          # the stairwell's void at the ground and first floors' slabs


def stairwell_slab(y, offsets=True):
    """The slab round the stair void: the landing strip at the doors and strips over the walls."""
    sw = [rect(8.4, 6.0, 10.8, 7.3), rect(8.4, 7.3, 8.5, 10.4), rect(10.7, 7.3, 10.8, 10.4), rect(8.5, 10.3, 10.7, 10.4)]
    return [slab_poly(p, y) if offsets else p for p in sw]


def basement_ceiling(m):
    """The ground floor's structural slab, -0.2 to -0.01, to the shells' outer lines (they stand on it), with the
    stair void and the light shaft left out."""
    pieces = [[(-1.3, 2.2), (0.0, 0.0), (1.0, 0.0), (1.0, 6.0), (-1.3, 6.0)], rect(1.0, 0.0, 2.82, 6.0),
              rect(2.82, 0.3, 4.58, 6.0), rect(4.58, 0.0, 8.3, 6.0), rect(3.6, 6.0, 8.4, 9.4),
              rect(10.8, 6.0, 12.8, 9.4)] + stairwell_slab(0.0, offsets=False)
    for p in pieces:
        solid(m, p, -0.2, SLAB_TOP["ground"], "Concrete_Slab")
    return len(pieces)


def floor_finishes(m, plan, floor):
    y_f = LEVELS[floor][0]
    n = 0
    for r in plan.rooms[floor]:
        slot = FINISH[r["name"]][0]
        if r["name"] == "Stairwell":
            pts = rect(8.5, 6.1, 10.7, 7.3)
        elif r["name"] == "Showroom":
            pts = list(r["inner"])
            k = next(i for i, p in enumerate(pts) if abs(p[1] - HW) < 1e-6 and p[0] > 5.0)
            pts[k:k] = [(SHAFT[0], HW), (SHAFT[0], SHAFT[3]), (SHAFT[1], SHAFT[3]), (SHAFT[1], HW)]
        else:
            pts = r["inner"]
        solid(m, pts, y_f - FIN, y_f, slot, slot, slot)
        n += 1
    for d in plan.doors[floor]:
        if d.get("exterior"):
            continue
        A, B = Vector(d["a"]), Vector(d["b"])
        dd = (B - A).normalized()
        nn = left(dd) * HW
        pts = [tuple(A - nn), tuple(B - nn), tuple(B + nn), tuple(A + nn)]
        # 2 mm proud, under the door kits' sills (Batch02: the steel and security frames' stainless plate is 4 mm, the
        # timber frames' strip 3 mm). At 4 mm it shared the plate's plane and the two fought (walk 01-12: a jagged pale
        # edge across the upper stair door).
        solid(m, pts, y_f - FIN, y_f + 0.002, "Floor_Boards" if floor != "basement" else "Galvanised")
        n += 1
    return n


def ceiling_slab(m, plan, floor, y0, y1):
    """The structure over a floor: per room (its ceiling finish below), pulled back to the shells."""
    n = 0
    for r in plan.rooms[floor]:
        c = FINISH[r["name"]][2]
        name = r["name"]
        if floor == "ground" and name == "Showroom":
            parts = [(slab_poly([(0.0, 0.0), (6.0, 0.0), (6.0, 6.0), (-1.3, 6.0), (-1.3, 2.2)], 3.1), y1),
                     (slab_poly(rect(6.0, 0.0, 8.3, 6.0), 3.1), 3.2)]
        elif floor == "ground" and name == "Stairwell":
            parts = [(p, y1) for p in stairwell_slab(3.1)]
        elif floor == "first" and name == "Office":
            xs, xc = J.B04_XS, plan.cant_inner(0).x + 0.0
            xc = DOOR_A[0] + (DOOR_A[1] - 2.1) / DOOR_A[1] * (DOOR_B[0] - DOOR_A[0])
            pts = slab_poly([(0.0, 0.0), (3.0, 0.0), (3.0, 6.0), (xs, 6.0), (xs, 2.1), (xc, 2.1)], 6.21)
            parts = [(pts, y1)]
        else:
            parts = [(slab_poly(r["poly"], (y0 + y1) / 2), y1)]
        for pts, top in parts:
            solid(m, pts, y0, top, c, "Concrete_Slab", c)
            n += 1
    return n


def raking_ceiling(m, plan):
    """The office's ceiling under B04's slope: a soffit board from the west wall's masonry to where it meets the flat
    ceiling, and the bulkhead lining under the wedge's north wall (the old party wall line, z 2.2)."""
    xs = J.B04_XS
    x0, z0, z1 = -1.3 + TW, 2.1 + LIN, 6.0 - TW
    pts = [(x0, z0, J.b04_ceil(x0)), (xs, z0, 6.2), (xs, z1, 6.2), (x0, z1, J.b04_ceil(x0))]
    J.slab(m, pts, 0.02, "Concrete_Slab", bottom_slot="Plaster_Int_White")
    xc = DOOR_A[0] + (DOOR_A[1] - 2.1) / DOOR_A[1] * (DOOR_B[0] - DOOR_A[0])
    n = 6
    foot = [xc + (xs - xc) * i / n for i in range(n + 1)]
    poly = [(x, J.b04_ceil(x)) for x in foot] + [(xc, 6.2)]
    with K.at(m, J.XZ_FRAME @ Matrix.Translation((0.0, 0.0, -(2.1 + LIN)))):
        J.prism(m, poly, 0.0, LIN, "Plaster_Int_White")
    return {"xs": round(xs, 4), "west_wall_head": round(J.b04_ceil(-1.2), 3)}


def basement_floor(m, plan):
    for r in plan.rooms["basement"]:
        solid(m, r["poly"], -2.8, SLAB_TOP["basement"], "Concrete_Slab")
    return floor_finishes(m, plan, "basement")


# ---------------------------------------------------------------- trims

def edge_cuts(plan, floor, a, b):
    """Openings that pierce the room edge a -> b (the inner face): [(u0, u1, y0, y1)]."""
    A, B = Vector(a), Vector(b)
    L = (B - A).length
    d = (B - A) / L
    out = []
    lst = [(tuple(dr["a"]), tuple(dr["b"]), -99.0, LEVELS[floor][0] + (2.6 if dr["name"] == "Canal Door" else
                                                                        2.7 if dr["name"] == "Front Door" else
                                                                        dr["height"])) for dr in plan.doors[floor]]
    lst += [(a_, b_, y0, y1) for a_, b_, y0, y1, nm in plan.openings(floor) if nm.startswith("O")]
    if floor == "ground":
        o3 = plan.ops["O03"]
        lst.append((tuple(o3["a"]), tuple(o3["b"]), -99.0, o3["head"]))
        o12 = plan.ops["O12"]
        lst.append((tuple(o12["a"]), tuple(o12["b"]), -99.0, o12["head"]))
    if floor == "first":
        lst.append((tuple(plan.ops["O05"]["a"]), tuple(plan.ops["O05"]["b"]), plan.ops["O05"]["sill"],
                    plan.ops["O05"]["head"]))
    for p, q, y0, y1 in lst:
        P, Q = Vector(p), Vector(q)
        dq = (Q - P)
        if dq.length < 1e-6 or abs(dq.normalized().x * d.y - dq.normalized().y * d.x) > 0.01:   # JSON rounding
            continue
        dist = abs((P - A).dot(left(d)))
        if abs(dist - HW) > 0.03:
            continue
        u0, u1 = sorted(((P - A).dot(d), (Q - A).dot(d)))
        if u1 <= 0 or u0 >= L:
            continue
        out.append((max(0.0, u0), min(L, u1), y0, y1))
    return out


def runs(plan, floor, poly, h0, h1):
    """Continuous polylines along the room's inner faces where nothing cuts the band h0..h1."""
    n = len(poly)
    free = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        L = (Vector(b) - Vector(a)).length
        cuts = sorted((u0, u1) for u0, u1, y0, y1 in edge_cuts(plan, floor, a, b) if y0 < h1 and y1 > h0)
        segs, u = [], 0.0
        for u0, u1 in cuts:
            if u0 > u + 1e-4:
                segs.append((u, u0))
            u = max(u, u1)
        if u < L - 1e-4:
            segs.append((u, L))
        free.append((a, b, L, segs))
    chains, cur = [], None
    for i in range(n):
        a, b, L, segs = free[i]
        A, B = Vector(a), Vector(b)
        d = (B - A) / L
        for (u0, u1) in segs:
            p0, p1 = A + d * u0, A + d * u1
            if cur is not None and u0 < 1e-4 and cur["open_end"]:
                cur["pts"].append(tuple(p1))
                cur["nrm"].append(tuple(left(d)))
            else:
                if cur:
                    chains.append(cur)
                cur = {"pts": [tuple(p0), tuple(p1)], "nrm": [tuple(left(d))], "start_free": u0 < 1e-4}
            cur["open_end"] = u1 > L - 1e-4
    if cur:
        chains.append(cur)
    # join the last chain onto the first round the polygon's first vertex
    if len(chains) > 1 and chains[-1]["open_end"] and chains[0]["start_free"]:
        last = chains.pop()
        chains[0]["pts"] = last["pts"][:-1] + chains[0]["pts"]
        chains[0]["nrm"] = last["nrm"] + chains[0]["nrm"]
    elif len(chains) == 1 and chains[0]["open_end"] and chains[0]["start_free"]:
        c = chains[0]                                        # a closed loop: open it mid-edge
        P = [Vector(p) for p in c["pts"]]
        mid = (P[0] + P[1]) / 2
        c["pts"] = [tuple(mid)] + [tuple(p) for p in P[1:]] + [tuple(mid)]
        c["nrm"] = c["nrm"] + [c["nrm"][0]]
    return chains


def sweep(m, plan, floor, poly, prof, slot, h0, h1):
    k = 0
    for c in runs(plan, floor, poly, h0, h1):
        if len(c["pts"]) < 2:
            continue
        pts, nrm = [], []
        for i, p in enumerate(c["pts"]):
            if pts and (Vector(p) - Vector(pts[-1])).length < 0.02:
                continue
            pts.append(p)
            if i > 0:
                nrm.append(c["nrm"][min(i - 1, len(c["nrm"]) - 1)])
        if len(pts) < 2:
            continue
        nrm = nrm[:len(pts) - 1]
        J.mitred(m, pts, nrm, prof, slot)
        k += 1
    return k


def prof_rect(o, z0, z1):
    return [(0.0, z0), (o, z0), (o, z1), (0.0, z1)]


def trims(m, plan, floor, room):
    kind = FINISH[room["name"]][3]
    if not kind:
        return 0
    y = LEVELS[floor][0]
    poly = room["inner"]
    c = LEVELS[floor][1]
    k = 0
    if kind == "public":
        k += sweep(m, plan, floor, poly, [(0, y), (0.022, y), (0.022, y + 0.16), (0.014, y + 0.185),
                                          (0.008, y + 0.2), (0, y + 0.2)], VENEER, y, y + 0.2)
        k += sweep(m, plan, floor, poly, prof_rect(0.010, y + 0.2, y + 0.93), VENEER, y + 0.2, y + 0.93)
        k += sweep(m, plan, floor, poly, [(0, y + 0.925), (0.012, y + 0.925), (0.026, y + 0.94), (0.03, y + 0.96),
                                          (0.022, y + 0.982), (0, y + 0.99)], VENEER, y + 0.92, y + 0.99)
        k += sweep(m, plan, floor, poly, [(0, y + 2.40), (0.016, y + 2.40), (0.022, y + 2.415), (0.016, y + 2.43),
                                          (0, y + 2.432)], LIGHT, y + 2.4, y + 2.44)
        k += sweep(m, plan, floor, poly, [(0, c - 0.095), (0.008, c - 0.095), (0.012, c - 0.082), (0.03, c - 0.07),
                                          (0.05, c - 0.052), (0.068, c - 0.03), (0.082, c - 0.016), (0.095, c - 0.012),
                                          (0.095, c), (0, c)], LIGHT, c - 0.1, c)
        k += panel_stiles(m, plan, floor, poly, y)
    elif kind == "office":
        k += sweep(m, plan, floor, poly, [(0, y), (0.018, y), (0.018, y + 0.13), (0.01, y + 0.15), (0, y + 0.15)],
                   LIGHT, y, y + 0.15)
        # Picture rail (walk 01-12: the 16 mm rail in the wall's own white read as a stray line): a moulded walnut rail
        # 48 mm high and 24 mm proud, in the door architraves' veneer, so it reads as the joinery it is.
        k += sweep(m, plan, floor, poly, [(0, y + 2.25), (0.012, y + 2.25), (0.016, y + 2.256), (0.024, y + 2.266),
                                          (0.024, y + 2.282), (0.018, y + 2.29), (0.020, y + 2.298), (0.012, y + 2.298),
                                          (0.008, y + 2.294), (0, y + 2.294)], VENEER, y + 2.25, y + 2.3)
    elif kind == "staff":
        k += sweep(m, plan, floor, poly, [(0, y), (0.015, y), (0.015, y + 0.09), (0.008, y + 0.1), (0, y + 0.1)],
                   DARK, y, y + 0.1)
    return k


def panel_stiles(m, plan, floor, poly, y):
    """The dado's panels: stiles about every 0.6 m and a bottom and a top rail on the flat panel board."""
    n = 0
    for c in runs(plan, floor, poly, y + 0.2, y + 0.93):
        pts = [Vector(p) for p in c["pts"]]
        for a, b in zip(pts[:-1], pts[1:]):
            L = (b - a).length
            if L < 0.15:
                continue
            with K.at(m, K.facade_frame(tuple(a), tuple(b))):
                m.box((0.03, 0.0, y + 0.2), (L - 0.03, 0.018, y + 0.26), VENEER)
                m.box((0.03, 0.0, y + 0.86), (L - 0.03, 0.018, y + 0.92), VENEER)
                k = max(1, round(L / 0.6))
                for i in range(k + 1):
                    u = 0.03 + (L - 0.09) * i / k
                    m.box((u, 0.0, y + 0.26), (u + 0.03 if i < k else u + 0.03, 0.018, y + 0.86), VENEER)
                n += 1
    return n


# ---------------------------------------------------------------- windows, beams, roses, conduit

def window_lining(m, a, b, o, slot, board=True, arch=0.07):
    """Inside a shell opening (frame of the shell wall, lining face at y 0.1): window board and apron, architrave."""
    with K.at(m, K.facade_frame(a, b)):
        if board:
            m.box((o.u - 0.06, TW - 0.002, o.sill + 0.012), (o.u1 + 0.06, HW + 0.035, o.sill + 0.04), slot,
                  bevel=0.003)
            m.box((o.u - 0.035, HW, o.sill - 0.06), (o.u1 + 0.035, HW + 0.012, o.sill + 0.012), slot)
        z0 = o.sill + 0.04 if board else o.sill
        m.box((o.u - arch, HW, z0), (o.u + 0.008, HW + 0.016, o.head + arch), slot, bevel=0.002)
        m.box((o.u1 - 0.008, HW, z0), (o.u1 + arch, HW + 0.016, o.head + arch), slot, bevel=0.002)
        m.box((o.u + 0.008, HW, o.head - 0.008), (o.u1 - 0.008, HW + 0.016, o.head + arch), slot, bevel=0.002)


def windows(m, plan, floor):
    ops = plan.ops
    out = []
    S = ((0.0, 0.0), (6.0, 0.0))
    Wf = ((-1.3, 6.0), (-1.3, 2.2))
    R3 = ((3.6, 6.0), (12.8, 6.0))
    B2 = ((6.0, 0.0), (8.3, 0.0))
    if floor == "ground":
        o = K.opening_from_json(ops["O12"], *Wf)
        window_lining(m, *Wf, o, VENEER, board=False)
        with K.at(m, K.facade_frame(*Wf)):                  # the stall riser's inner face: a panelled apron
            m.box((o.u - 0.07, HW, 0.0), (o.u1 + 0.07, HW + 0.012, o.sill), VENEER)
            m.box((o.u - 0.07, HW, 0.0), (o.u1 + 0.07, HW + 0.022, 0.16), VENEER, bevel=0.003)
            m.box((o.u - 0.07, HW, o.sill - 0.05), (o.u1 + 0.07, HW + 0.03, o.sill), VENEER, bevel=0.003)
            for k in range(4):
                u = o.u + 0.04 + (o.width - 0.08) * k / 3
                m.box((u - 0.025, HW, 0.16), (u + 0.025, HW + 0.02, o.sill - 0.05), VENEER)
        o = K.opening_from_json(ops["O11"], *Wf)
        window_lining(m, *Wf, K.Opening(o.u, o.width, 0.0, 2.6), VENEER, board=False)
        o = K.opening_from_json(ops["O08"], *B2)
        window_lining(m, *B2, o, VENEER, board=False)
        o = K.opening_from_json(ops["O01"], DOOR_A, DOOR_B)
        window_lining(m, DOOR_A, DOOR_B, K.Opening(o.u, o.width, 0.0, 2.7), VENEER, board=False)
        for k, (a, b) in (("O01", (DOOR_A, DOOR_B)), ("O11", Wf), ("O08", B2)):   # hardwood sills over the lining
            o = K.opening_from_json(ops[k], a, b)
            with K.at(m, K.facade_frame(a, b)):
                m.box((o.u, TW, -FIN), (o.u1, HW, 0.012), "Floor_Boards")
        out += ["O12", "O11", "O08", "O01"]
    else:
        for k in ("O06", "O07"):
            window_lining(m, *S, K.opening_from_json(ops[k], *S), LIGHT)
        for k in ("O13", "O14"):
            window_lining(m, *Wf, K.opening_from_json(ops[k], *Wf), LIGHT)
        window_lining(m, DOOR_A, DOOR_B, K.opening_from_json(ops["O05"], DOOR_A, DOOR_B), LIGHT)
        window_lining(m, *R3, K.opening_from_json(ops["O10"], *R3), LIGHT)
        out += ["O05", "O06", "O07", "O10", "O13", "O14"]
    return out


def beams(m, plan):
    """Where the party walls stood (LEVEL_L1 4.1): cased steel beams 0.25 x 0.3 under the ceiling. Along the wedge's
    north wall (z 2.2) from the canted face to the x 6.0 beam, along x 1.0 (the B04 party wall) bearing on it, and
    along x 6.0 (the B02 party wall, which carries the first floor's east wall) from the shop front to the back."""
    yb, yt = 2.7, 3.0
    zc = 2.2
    za, zb = zc - 0.125, zc + 0.125

    def cant_x(z):
        p0 = plan.cant_inner(0.0)
        return p0.x + (p0.y - z) / -plan.cant_d.y * plan.cant_d.x

    pw = plan.cant_inner(plan.cant_u[0])
    solid(m, [(cant_x(za), za), (5.875, za), (5.875, zb), (-1.2, zb), (-1.2, pw.y)], yb, yt, "Plaster_Int_White")
    solid(m, rect(0.875, zb, 1.125, 5.9), yb, yt, "Plaster_Int_White")
    solid(m, rect(5.875, 0.1, 6.125, 5.9), yb, yt, "Plaster_Int_White")
    return [("z 2.2", round(cant_x(za), 3), 5.875), ("x 1.0", zb, 5.9), ("x 6.0", 0.1, 5.9)]


def rose(m, x, z, y, r=0.22):
    for rr, h in ((r, 0.012), (r * 0.75, 0.025), (r * 0.42, 0.04), (r * 0.18, 0.055)):
        m.cyl((x, z, y - h), (x, z, y), rr, LIGHT, segs=16)


ROSES = {"ground": [(3.5, 3.0), (6.5, 3.1), (-0.15, 4.1)], "first": [(1.2, 3.0)]}


def conduit_run(m, pts, r=0.012):
    for a, b in zip(pts[:-1], pts[1:]):
        m.cyl(a, b, r, CONDUIT, segs=8)
    for p in pts[1:-1]:
        m.box((p[0] - 0.02, p[1] - 0.02, p[2] - 0.02), (p[0] + 0.02, p[1] + 0.02, p[2] + 0.02), CONDUIT)


def conduit(m, plan, floor):
    """Exposed grey conduit in the back-of-house rooms: from a switch box beside every staff-side door jamb straight up
    into a round conduit box on the ceiling, where the wiring enters the ceiling void (walk 01-12: the old run along
    the wall under the ceiling ended in mid-air). The finished rooms (office: 'office' trim) have their wiring
    chased into the plaster and a flush switch plate only."""
    y_f, y_c = LEVELS[floor]
    n = 0
    for d in plan.doors[floor]:
        A, B = Vector(d["a"]), Vector(d["b"])
        dd = (B - A).normalized()
        nn = left(dd)
        for side in (1, -1):
            p = A - dd * 0.18 + nn * side * (HW + 0.014)
            r = plan.room_at(floor, p.x + nn.x * side * 0.05, p.y + nn.y * side * 0.05)
            if not r or r["zone"] not in ("staff", "secure") or r["name"] == "Strong Room":
                continue
            f0 = A - dd * 0.18 + nn * side * HW
            if FINISH[r["name"]][3] == "office":
                c1, c2 = f0 - dd * 0.043, f0 - dd * 0.043 + dd * 0.086 + nn * side * 0.008
                m.box((min(c1.x, c2.x), min(c1.y, c2.y), y_f + 1.157), (max(c1.x, c2.x), max(c1.y, c2.y), y_f + 1.243),
                      "Plastic_White_Aged", bevel=0.002)
                n += 1
                continue
            box_r, box_h = 0.04, 0.045
            centre = A - dd * 0.18 + nn * side * (HW + box_r + 0.002)
            conduit_run(m, [(p.x, p.y, y_f + 1.30), (p.x, p.y, y_c - box_h)])
            m.cyl((centre.x, centre.y, y_c - box_h), (centre.x, centre.y, y_c), box_r, CONDUIT, segs=16)
            m.cyl((centre.x, centre.y, y_c - box_h - 0.004), (centre.x, centre.y, y_c - box_h), box_r * 0.8, CONDUIT,
                  segs=16)
            c1, c2 = f0 - dd * 0.045, f0 - dd * 0.045 + dd * 0.09 + nn * side * 0.035
            m.box((min(c1.x, c2.x), min(c1.y, c2.y), y_f + 1.18), (max(c1.x, c2.x), max(c1.y, c2.y), y_f + 1.30),
                  "Plastic_White_Aged", bevel=0.004)
            n += 1
    return n


# ---------------------------------------------------------------- the models

def build(data, models):
    """models: dict floor -> geo.Model (basement, ground, first). Returns info."""
    plan = Plan(data)
    xs, zs = breakpoints(plan)
    o = {k: K.opening_from_json(plan.ops[k], DOOR_A, DOOR_B) for k in ("O01", "O05")}
    info = {"grid": [len(xs), len(zs)]}
    mb, mg, mf = models["basement"], models["ground"], models["first"]
    info["walls"] = {f: build_walls(models[f], plan, f, xs, zs) for f in ("basement", "ground", "first")}
    info["cant"] = {f: cant_lining(models[f], plan, f, o) for f in ("ground", "first")}
    info["basement_floor"] = basement_floor(mb, plan)
    info["basement_ceiling"] = basement_ceiling(mb)
    info["ground_floor"] = floor_finishes(mg, plan, "ground")
    info["ground_ceiling"] = ceiling_slab(mg, plan, "ground", 3.0, 3.19)
    info["first_floor"] = floor_finishes(mf, plan, "first")
    info["first_ceiling"] = ceiling_slab(mf, plan, "first", 6.2, 6.22)
    info["raking"] = raking_ceiling(mf, plan)
    info["beams"] = beams(mg, plan)
    for f, mm in (("ground", mg), ("first", mf)):
        y = LEVELS[f][1]
        for x, z in ROSES[f]:
            rose(mm, x, z, y)
        info[f + "_trims"] = {r["name"]: trims(mm, plan, f, r) for r in plan.rooms[f]}
        info[f + "_windows"] = windows(mm, plan, f)
        info[f + "_conduit"] = conduit(mm, plan, f)
    info["basement_conduit"] = conduit(mb, plan, "basement")
    damp(mb)
    plan.xs, plan.zs = xs, zs
    return plan, info


def damp(m):
    """Rising damp and grime on the cellar's brick ('Weather' vertex colour, as the exterior brick)."""
    W.grid_cut(m, "Brick_RedBrown", lambda f: abs(f.normal.z) < 0.3, (0.4, 0.4, 0.3))

    def fn(p, n):
        h = p.z + 2.6
        g = max(0.0, 0.9 - h) / 0.9 * (0.7 + 0.3 * noise.noise(Vector((p.x * 2.1, p.y * 2.1, p.z * 2.1))))
        r = 0.25 + 0.2 * max(0.0, noise.noise(Vector((p.x * 0.9 + 4.0, p.y * 0.9, p.z * 1.7))))
        return r, g
    W.paint(m, {"Brick_RedBrown": fn})
