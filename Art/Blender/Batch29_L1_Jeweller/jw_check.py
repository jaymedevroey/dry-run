"""Scripted checks of the jeweller's shell against docs/level/L1_block.json (ray casts on the built models):
wall faces on the JSON lines (+- 0.1 m), the kit door openings (1.1 x 2.1 m), stair treads and landings at their
heights, floors and ceilings, leaks (rays from inside every room that reach the sky), overlaps between models."""

import math

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import jw_int as I

DIRS = [Vector(d).normalized() for d in [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)]
        if Vector(d).length > 0]


def world_bm(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.normal_update()
    return bm


OWNERS = []


def bvh_of(objs):
    verts, polys = [], []
    OWNERS.clear()
    for o in objs:
        mw = o.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in o.data.vertices]
        OWNERS.append((len(polys), o.name))
        polys += [[base + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(verts, polys), None


def owner(idx):
    name = None
    for start, n in OWNERS:
        if idx >= start:
            name = n
    return name


def P(x, y, z):
    """level (x, y, z) -> Blender."""
    return Vector((x, z, y))


def cast(tree, o, d, dist=60.0):
    loc, nrm, idx, dd = tree.ray_cast(o, d, dist)
    return (dd, nrm) if loc is not None else (None, None)


def walls(tree, plan, out):
    rows, worst = [], 0.0
    for f, (y_f, y_c) in I.LEVELS.items():
        for r in plan.rooms[f]:
            poly = r["inner"]
            n = len(poly)
            for i in range(n):
                a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
                L = (b - a).length
                if L < 0.3:
                    continue
                d = (b - a) / L
                inn = I.left(d)
                cuts = I.edge_cuts(plan, f, poly[i], poly[(i + 1) % n])
                for h, t in [(hh, tt) for hh in (y_f + 1.6, y_c - 0.3) for tt in (0.15, 0.3, 0.5, 0.7, 0.85)]:
                    if f == "first" and r["name"] == "Office" and h > 5.5:
                        continue                         # under the raking ceiling
                    u = t * L
                    out["_n"] = out.get("_n", 0) + 1
                    if any(u0 - 0.05 < u < u1 + 0.05 and y0 < h < y1 for u0, u1, y0, y1 in cuts):
                        continue
                    p = a + d * u + inn * 0.3
                    loc, nrm, idx, hit = tree.ray_cast(P(p.x, h, p.y), Vector((-inn.x, -inn.y, 0.0)), 1.0)
                    if loc is None:
                        rows.append((f, r["name"], i, round(u, 2), "no wall within 0.7 m"))
                        continue
                    who = owner(idx)
                    dev = hit - 0.3
                    if "_Int_Stairs" in who or (f == "basement" and I.SHAFT[0] - 0.05 < p.x < I.SHAFT[1] + 0.05
                                                and p.y < 0.7):
                        out.setdefault("walls_designed", []).append(
                            (f, r["name"], round(u, 2), f"{dev * 1000:+.0f} mm: " +
                             ("stair string" if "Stairs" in who else "pier and pane of the O04 light shaft")))
                        continue
                    worst = max(worst, abs(dev))
                    if abs(dev) > 0.02:
                        rows.append((f, r["name"], i, round(u, 2), f"face {dev * 1000:+.1f} mm off its line"))
    out["walls"] = {"samples": out.pop("_n", 0), "max_dev_mm": round(worst * 1000, 1), "problems": rows}


def doors(tree, plan, out):
    res = []
    for f, (y_f, y_c) in I.LEVELS.items():
        for dr in plan.doors[f]:
            A, B = Vector(dr["a"]), Vector(dr["b"])
            c = (A + B) / 2
            d = (B - A).normalized()
            n = I.left(d)
            side = 1 if plan.room_near(f, *(c + n * 0.35)) else -1
            v = 0.0 if not dr.get("exterior") else 0.094 * side
            q = c + n * v
            ws = []
            for h in (0.1, 1.0, 2.0):
                a1, _ = cast(tree, P(q.x, y_f + h, q.y), Vector((d.x, d.y, 0.0)), 2.0)
                a2, _ = cast(tree, P(q.x, y_f + h, q.y), Vector((-d.x, -d.y, 0.0)), 2.0)
                ws.append(round((a1 or 9) + (a2 or 9), 4))
            up, _ = cast(tree, P(q.x, y_f + 1.0, q.y), Vector((0, 0, 1)), 3.0)
            dn, _ = cast(tree, P(q.x, y_f + 1.0, q.y), Vector((0, 0, -1)), 3.0)
            res.append({"floor": f, "door": dr["name"], "measured_at": "wall line" if v == 0 else "lining (inside)",
                        "width": min(ws), "height": round(1.0 + (up or 9) - 0.0, 4),
                        "floor_under": round(y_f + 1.0 - (dn or 9), 4)})
    out["doors"] = res


def stairs(tree, data, out):
    res = []
    for fl in data["jeweller"]["floors"]:
        for st in fl["stairs"]:
            if "rect" in st:
                x0, z0, x1, z1 = st["rect"]
                hit, _ = cast(tree, P((x0 + x1) / 2, st["y"] + 1.0, (z0 + z1) / 2), Vector((0, 0, -1)), 3.0)
                res.append({"landing": st["name"], "json_y": st["y"], "top": round(st["y"] + 1.0 - (hit or 9), 4)})
                continue
            a, b = st["from"], st["to"]
            low, high = (a, b) if a[1] < b[1] else (b, a)
            rise = high[1] - low[1]
            n = max(2, round(rise / 0.18))
            dev = 0.0
            for k in range(1, n + 1):
                t = (k - 0.5) / n
                x = low[0] + (high[0] - low[0]) * t
                z = low[2] + (high[2] - low[2]) * t
                hit, _ = cast(tree, P(x, high[1] + 1.0, z), Vector((0, 0, -1)), 5.0)
                top = high[1] + 1.0 - (hit or 99)
                dev = max(dev, abs(top - (low[1] + k * rise / n)))
            res.append({"flight": st["name"], "steps": n, "max_tread_dev_mm": round(dev * 1000, 1),
                        "head": [round(v, 3) for v in high], "foot": [round(v, 3) for v in low]})
    out["stairs"] = res


def floors(tree, plan, out):
    res = []
    for f, (y_f, y_c) in I.LEVELS.items():
        for r in plan.rooms[f]:
            x, z = plan_point(r)
            dn, _ = cast(tree, P(x, y_f + 1.0, z), Vector((0, 0, -1)), 3.0)
            up, _ = cast(tree, P(x, y_f + 1.0, z), Vector((0, 0, 1)), 6.0)
            res.append({"floor": f, "room": r["name"], "at": [round(x, 2), round(z, 2)],
                        "floor_y": round(y_f + 1.0 - (dn or 9), 4), "ceiling_y": round(y_f + 1.0 + (up or 9), 4)})
    out["floors"] = res


def plan_point(r):
    xs = [p[0] for p in r["inner"]]
    zs = [p[1] for p in r["inner"]]
    for fx, fz in ((0.5, 0.5), (0.3, 0.3), (0.7, 0.7), (0.3, 0.7), (0.7, 0.3)):
        x, z = min(xs) + (max(xs) - min(xs)) * fx, min(zs) + (max(zs) - min(zs)) * fz
        if I.pip(x, z, r["inner"]):
            return x, z
    return xs[0], zs[0]


def leaks(tree, plan, out, step=0.7):
    rows, n = [], 0
    for f, (y_f, y_c) in I.LEVELS.items():
        for r in plan.rooms[f]:
            xs = [p[0] for p in r["inner"]]
            zs = [p[1] for p in r["inner"]]
            x = min(xs) + 0.25
            while x < max(xs) - 0.2:
                z = min(zs) + 0.25
                while z < max(zs) - 0.2:
                    if I.pip(x, z, r["inner"]):
                        for h in (y_f + 0.3, y_f + 1.6, y_c - 0.35):
                            o = P(x, h, z)
                            for d in DIRS:
                                n += 1
                                hit, _ = cast(tree, o, d, 80.0)
                                if hit is None:
                                    rows.append((f, r["name"], [round(x, 2), round(h, 2), round(z, 2)],
                                                 [round(c, 2) for c in (d.x, d.z, d.y)]))
                    z += step
                x += step
    out["leaks"] = {"rays": n, "escaped": len(rows), "examples": rows[:40]}


def inside(tree, p):
    votes = 0
    for d in (Vector((0, 0, 1)), Vector((0, 0, -1)), Vector((1, 0, 0)), Vector((0, 1, 0))):
        loc, nrm, idx, dist = tree.ray_cast(p, d, 50.0)
        if loc is not None and nrm.dot(d) > 0:
            votes += 1
    return votes >= 3


def overlaps(objs, out):
    data = {}
    for o in objs:
        bm = world_bm(o)
        tree = BVHTree.FromBMesh(bm)
        pts = [(f.calc_center_median() - f.normal * 0.004) for f in bm.faces if f.calc_area() > 4e-4]
        data[o.name] = (tree, pts)
        bm.free()
    res = []
    names = list(data)
    for a in names:
        for b in names:
            if a == b:
                continue
            tb = data[b][0]
            hits = [p for p in data[a][1] if inside(tb, p)]
            if hits:
                res.append({"faces_of": a, "inside": b, "count": len(hits),
                            "examples_level": [[round(p.x, 3), round(p.z, 3), round(p.y, 3)] for p in hits[:6]]})
    out["overlaps"] = res


def run(objs_all, objs_mine, plan, data):
    tree, bm = bvh_of(objs_all)
    out = {}
    walls(tree, plan, out)
    doors(tree, plan, out)
    stairs(tree, data, out)
    floors(tree, plan, out)
    leaks(tree, plan, out)
    overlaps(objs_mine, out)
    return out
