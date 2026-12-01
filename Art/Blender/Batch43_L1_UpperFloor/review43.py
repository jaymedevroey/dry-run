"""Batch43 review set: the first floor's walls, floors and ceilings as plain boxes from L1_block.json (centre lines,
0.2 m walls, 3.0 m clear) with the doors and the windows cut, the jeweller's blinds (Batch29) in O05 to O07, a ground
plane far below; day and night light keys; the review views. Review only: nothing here is exported."""

import math

import bpy
import bmesh
from mathutils import Matrix, Vector

from drylib import geo
from drylib import render as R
from drylib import export as X
from drylib.materials import hex_lin

F, CL, T = 3.2, 3.0, 0.2
WINDOWS = ("O05", "O06", "O07", "O10", "O13", "O14")


def B(x, y, z):
    return (x, z, y)


def _mat(name, hexc, rough=0.7):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hex_lin(hexc)
    b.inputs["Roughness"].default_value = rough
    return m


def _edges(room):
    pts = room.get("polygon")
    if not pts:
        x0, z0, x1, z1 = room["rect"]
        pts = [[x0, z0], [x1, z0], [x1, z1], [x0, z1]]
    return pts, [(tuple(pts[i]), tuple(pts[(i + 1) % len(pts)])) for i in range(len(pts))]


def _on_edge(a, b, p, q, tol=0.06):
    """Interval (u0, u1) of the opening p-q along edge a-b, or None."""
    d = Vector((b[0] - a[0], b[1] - a[1]))
    L = d.length
    d.normalize()
    out = []
    for r in (p, q):
        v = Vector((r[0] - a[0], r[1] - a[1]))
        u = v.dot(d)
        off = abs(v.x * d.y - v.y * d.x)
        if off > tol or u < -tol or u > L + tol:
            return None
        out.append(u)
    return min(out), max(out)


def build_shell(J, coll):
    fl = next(f for f in J["jeweller"]["floors"] if abs(f["y"] - F) < 1e-3)
    ops = {o["id"]: o for o in J["openings"]}
    openings = [(tuple(d["a"]), tuple(d["b"]), 0.0, d.get("height", 2.1)) for d in fl["doors"]]
    for k in WINDOWS:
        o = ops[k]
        openings.append((tuple(o["a"]), tuple(o["b"]), o["sill"] - F, o["head"] - F))
    walls = geo.Model("REVIEW_Walls", kind="architecture")
    floor = geo.Model("REVIEW_Floor", kind="architecture")
    ceil = geo.Model("REVIEW_Ceiling", kind="architecture")
    seen = set()
    floor_slot = {"Office": "REVIEW_Carpet", "Upper Hall": "REVIEW_Carpet"}
    for room in fl["rooms"]:
        pts, edges = _edges(room)
        # floor and ceiling slabs from the centre-line polygon (fan from the centroid: the polygons are star-shaped)
        for m, z0, z1, slot in ((floor, F - 0.2, F, floor_slot.get(room["name"], "REVIEW_Vinyl")),
                                (ceil, F + CL, F + CL + 0.2, "REVIEW_Ceiling")):
            bm = bmesh.new()
            bot = [bm.verts.new((p[0], p[1], z0)) for p in pts]
            top = [bm.verts.new((p[0], p[1], z1)) for p in pts]
            bm.faces.new(list(reversed(bot)))
            bm.faces.new(top)
            n = len(pts)
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((bot[i], bot[j], top[j], top[i]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new(room["name"])
            bm.to_mesh(me)
            bm.free()
            tmp = bmesh.new()
            tmp.from_mesh(me)
            idx = m.slot(slot)
            mp = {}
            for v in tmp.verts:
                mp[v] = m.bm.verts.new(v.co)
            for f in tmp.faces:
                nf = m.bm.faces.new([mp[v] for v in f.verts])
                nf.material_index = idx
            tmp.free()
            bpy.data.meshes.remove(me)
        for a, b in edges:
            key = tuple(sorted((a, b)))
            if key in seen:
                continue
            seen.add(key)
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            cuts = []
            for p, q, s, h in openings:
                iv = _on_edge(a, b, p, q)
                if iv:
                    cuts.append((iv[0], iv[1], s, h))
            cuts.sort()
            d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            fr = Matrix(((d[0], -d[1], 0, a[0]), (d[1], d[0], 0, a[1]), (0, 0, 1, F), (0, 0, 0, 1)))
            walls.push(fr)
            u = -T / 2
            for u0, u1, s, h in cuts:
                if u0 - u > 1e-3:
                    walls.box((u, -T / 2, 0.0), (u0, T / 2, CL), "REVIEW_Wall")
                if s > 1e-3:
                    walls.box((u0, -T / 2, 0.0), (u1, T / 2, s), "REVIEW_Wall")
                if h < CL - 1e-3:
                    walls.box((u0, -T / 2, h), (u1, T / 2, CL), "REVIEW_Wall")
                u = u1
            if L + T / 2 - u > 1e-3:
                walls.box((u, -T / 2, 0.0), (L + T / 2, T / 2, CL), "REVIEW_Wall")
            walls.pop()
    g = geo.Model("REVIEW_Ground", kind="architecture")
    g.box((-30, -30, -0.05), (40, 40, 0.0), "REVIEW_Ground")
    g.box((-30, -14, 0.0), (40, -12, 14.0), "REVIEW_Facade")     # the far bank, so a window shows something
    mats = {"REVIEW_Wall": _mat("REVIEW_Wall", "#C9C3B7", 0.85), "REVIEW_Carpet": _mat("REVIEW_Carpet", "#6B655D", 0.95),
            "REVIEW_Vinyl": _mat("REVIEW_Vinyl", "#7C7A72", 0.55), "REVIEW_Ceiling": _mat("REVIEW_Ceiling", "#D9D9D4", 0.9),
            "REVIEW_Ground": _mat("REVIEW_Ground", "#55524F", 0.8), "REVIEW_Facade": _mat("REVIEW_Facade", "#8A7E70", 0.9)}
    objs = []
    for m in (walls, floor, ceil, g):
        objs.append(X.finish(m, coll, mats))
    return objs, openings


def inside_any(J, x, z):
    fl = next(f for f in J["jeweller"]["floors"] if abs(f["y"] - F) < 1e-3)
    for room in fl["rooms"]:
        pts, _ = _edges(room)
        hit = False
        for i in range(len(pts)):
            (x1, z1), (x2, z2) = pts[i], pts[(i + 1) % len(pts)]
            if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1):
                hit = not hit
        if hit:
            return True
    return False


def window_lights(J, coll, scene, key):
    """Day: an overcast area light outside each window looking in; night: a weak warm street spill on the south
    windows and a cold one elsewhere."""
    ops = {o["id"]: o for o in J["openings"]}
    out = []
    for k in WINDOWS:
        o = ops[k]
        a, b = o["a"], o["b"]
        cx, cz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        n = Vector((d.y, -d.x))                 # one side of the wall
        # the outside: the side whose test point lies in no first-floor room
        if inside_any(J, cx + n.x * 0.5, cz + n.y * 0.5):
            n = -n
        y = (o["sill"] + o["head"]) / 2
        w = o.get("width") or 0.9
        h = o["head"] - o["sill"]
        pos = Vector((cx + n.x * 1.4, cz + n.y * 1.4))
        if key == "day":
            l = R.light(scene, coll, "Win_" + k, "AREA", B(pos.x, y, pos.y), B(cx - n.x, y - 0.4, cz - n.y), power=420.0,
                        colour="#DCE4EE", size=max(w, h) * 1.1)
        else:
            warm = k in ("O05", "O06", "O07")
            l = R.light(scene, coll, "Win_" + k, "AREA", B(pos.x, y + 0.6, pos.y), B(cx - n.x, y - 1.0, cz - n.y),
                        power=6.0 if warm else 2.0, colour="#FFC58A" if warm else "#6E86B8", size=max(w, h))
        l.visible_camera = False
        out.append(l)
    return out


# views: name -> (eye level x, y, z), (target), fov, note
EYE = F + 1.65
VIEWS = {
    "office_from_door": ((2.95, EYE, 4.9), (0.3, F + 0.75, 1.6), 75, "Office from its door (hall side)"),
    "office_far_corner": ((-0.85, EYE, 2.45), (2.7, F + 0.9, 5.2), 75, "Office from the canted corner (O05)"),
    "office_ne_from_sw": ((0.1, EYE, 0.55), (1.8, F + 1.0, 5.7), 75, "Office from the south-west, towards the "
                          "bookcase and the door"),
    "office_desk_visitor": ((0.9, EYE, 0.35), (2.0, F + 0.74, 1.6), 70, "The desk from the visitor's side"),
    "office_desk_walk": ((2.75, F + 1.85, 3.15), (1.55, F + 0.35, 1.25), 75, "The desk and both chairs from the "
                         "north-east, as on the walk of 01-12"),
    "office_desk_manager": ((1.95, F + 1.2, 2.5), (1.95, F + 0.78, 1.4), 75, "The desk from the manager's chair "
                            "(seated eye 1.2 m)"),
    "workshop_from_door": ((4.75, EYE, 3.45), (4.2, F + 0.85, 0.3), 75, "Workshop from its door"),
    "workshop_far_corner": ((3.25, EYE, 3.35), (5.6, F + 0.9, 0.4), 75, "Workshop from its north-west corner"),
    "workshop_bench_stool": ((4.2, F + 1.25, 1.15), (4.2, F + 0.86, 0.35), 75, "The bench from the stool (seated "
                             "eye 1.25 m)"),
    "hall_from_office_door": ((3.15, EYE, 4.85), (6.5, F + 1.2, 8.3), 75, "Upper hall from the office door"),
    "hall_from_workshop_door": ((4.75, EYE, 3.75), (4.8, F + 1.0, 9.2), 75, "Upper hall from the workshop door"),
    "hall_from_stair_door": ((8.25, EYE, 6.75), (3.8, F + 1.0, 8.2), 75, "Upper hall from the stair door"),
    "hall_far_corner": ((5.05, EYE, 8.75), (7.6, F + 1.0, 6.2), 75, "Upper hall from its north-west corner"),
    "stair_from_hall_door": ((8.6, EYE, 6.75), (10.6, F + 1.6, 6.3), 75, "Stairwell landing from the hall door"),
    "stair_from_staff_door": ((10.6, EYE, 6.75), (8.8, F + 1.9, 6.2), 75, "Stairwell landing from the staff room "
                              "door (O10 and the night light)"),
    "staff_from_door": ((10.95, EYE, 6.7), (12.4, F + 1.0, 8.7), 75, "Staff room from its door"),
    "staff_from_fire_exit": ((11.7, EYE, 6.2), (11.8, F + 1.0, 9.2), 75, "Staff room from the fire exit"),
    "staff_far_corner": ((11.0, EYE, 9.15), (12.4, F + 1.0, 6.3), 75, "Staff room from its north-west corner"),
    "staff_board": ((11.85, EYE, 8.15), (12.65, F + 1.48, 8.15), 70, "The notice board from 0.8 m"),
    "staff_counter": ((11.65, EYE, 6.85), (12.5, F + 0.92, 6.85), 70, "The counter and the key card from 0.8 m"),
}
NIGHT_VIEWS = set(VIEWS)
