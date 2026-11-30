"""Review set for batch 23: the L1 block as plain volumes from docs/level/L1_block.json (ground, kerbs, quay wall,
water, railing, buildings with roofs and openings, vehicles, other zones' props as boxes, wall and tunnel lamps).
Review only: nothing here is exported. Unity (x, y, z) -> Blender (x, z, y)."""

import math

import bmesh
import bpy
from mathutils import Vector

MINE = {"P01", "P02", "P07", "P08", "P09", "P10", "P11", "P12", "P13"}
GROUND_MAT = {"road": "CTX_Asphalt", "bays": "CTX_Asphalt", "pavement": "CTX_Flag", "yard": "CTX_Flag",
              "works": "CTX_Mud", "water": "CTX_Water"}


def B(p):
    return Vector((p[0], p[2], p[1]))


def _obj(coll, name, bm, mat, src=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    # As Tools/level/overlay.py: parts taken only from views B, C, D stand outside the concept camera's picture.
    ob["hide_concept"] = bool(src) and "view_" in src and "concept_01" not in src
    return ob


def _ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    return poly if a > 0 else list(reversed(poly))


def prism(bm, poly, z0, z1):
    poly = _ccw(poly)
    lo = [bm.verts.new((p[0], p[1], z0)) for p in poly]
    hi = [bm.verts.new((p[0], p[1], z1)) for p in poly]
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))


def box(bm, mn, mx):
    prism(bm, [(mn[0], mn[1]), (mx[0], mn[1]), (mx[0], mx[1]), (mn[0], mx[1])], mn[2], mx[2])


def oriented_box(bm, pos, size, yaw, z0=None):
    """A Unity prop box (pos = base centre, size along x, y, z before yaw) in Blender."""
    t = math.radians(yaw)
    c, s = math.cos(t), math.sin(t)
    hx, hz = size[0] / 2, size[2] / 2
    fp = [(pos[0] + x * c + z * s, pos[2] - x * s + z * c) for x, z in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
    y0 = pos[1] if z0 is None else z0
    prism(bm, fp, y0, pos[1] + size[1])


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return a + ab * t


def build(scene, block, mats):
    coll = bpy.data.collections.new("Context")
    scene.collection.children.link(coll)
    # Ground: slabs 0.3 deep under each polygon's level.
    for g in block["ground"]:
        bm = bmesh.new()
        prism(bm, [tuple(p) for p in g["polygon"]], g["y"] - 0.3, g["y"])
        _obj(coll, "G_" + g["name"], bm, mats[GROUND_MAT.get(g["kind"], "CTX_Flag")])
    # Kerbs: a 0.15 m granite strip along each kerb line, from road level to pavement.
    for k in block["streets"]["kerbs"]:
        line = k["line"]
        for a, b in zip(line[:-1], line[1:]):
            a, b = Vector((a[0], a[1])), Vector((b[0], b[1]))
            d = (b - a)
            if d.length < 1e-3:
                continue
            n = Vector((-d.y, d.x)).normalized() * 0.075
            bm = bmesh.new()
            prism(bm, [tuple(a - n), tuple(b - n), tuple(b + n), tuple(a + n)], -0.3, 0.005)
            _obj(coll, "Kerb", bm, mats["CTX_Kerb"])
    # Quay wall and coping along the outer edge, water below.
    q = block["streets"]["quay"]
    co = q["coping_outer"]
    for a, b in zip(co[:-1], co[1:]):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        n = Vector((-d.y, d.x))
        if n.dot(Vector((0.0, 0.0)) - (a + b) / 2) < 0:
            n = -n                                            # n points inland
        bm = bmesh.new()
        prism(bm, [tuple(a), tuple(b), tuple(b + n * 0.5), tuple(a + n * 0.5)], q["water_y"] - 0.5, -0.02)
        _obj(coll, "QuayWall", bm, mats["CTX_Quay"])
        bm = bmesh.new()
        prism(bm, [tuple(a - n * 0.03), tuple(b - n * 0.03), tuple(b + n * 0.45), tuple(a + n * 0.45)], -0.02, 0.03)
        _obj(coll, "Coping", bm, mats["CTX_Kerb"])
    # Railing: posts from the props, two rails along the railing line.
    rl = q["railing"]
    bm = bmesh.new()
    for a, b in zip(rl[:-1], rl[1:]):
        for h, r in ((q["railing_height"], 0.022), (0.55, 0.012)):
            a3, b3 = Vector((a[0], a[1], h)), Vector((b[0], b[1], h))
            _cyl(bm, a3, b3, r)
    for p in block["props"]:
        if p["kind"] == "railing post":
            _cyl(bm, B((p["pos"][0], 0.0, p["pos"][2])), B((p["pos"][0], q["railing_height"] + 0.04, p["pos"][2])), 0.03)
    _obj(coll, "Railing", bm, mats["CTX_Rail"])
    # Buildings: walls to the eaves, a roof to the ridge, chimneys.
    for b in block["buildings"]:
        fp = [tuple(p) for p in b["footprint"]]
        mat = _wall_mat(b, mats)
        bm = bmesh.new()
        prism(bm, fp, b["base_y"] - 0.5, b["eaves"])
        _obj(coll, "B_" + b["id"], bm, mat, b.get("source"))
        _roof(coll, b, fp, mats)
    # Openings: a dark (or, at night, lit) panel standing 30 mm proud of each side of the wall line.
    for o in block["openings"]:
        a, bb = Vector(o["a"]), Vector(o["b"])
        d = bb - a
        if d.length < 1e-3:
            continue
        n = Vector((-d.y, d.x)).normalized() * 0.13
        lit = "lit" in (o.get("state") or "") and "unlit" not in (o.get("state") or "")
        bm = bmesh.new()
        if o["kind"] == "arch":
            prism(bm, [tuple(a - n), tuple(bb - n), tuple(bb + n), tuple(a + n)], 0.0, o["head"])
        else:
            prism(bm, [tuple(a - n), tuple(bb - n), tuple(bb + n), tuple(a + n)], o["sill"], o["head"])
        ob = _obj(coll, "O_" + o["id"], bm, mats["CTX_WindowLit" if lit else "CTX_Window"], o.get("source"))
        ob["lit"] = lit
    # Vehicles and the other zones' props as boxes.
    for v in block["vehicles"]:
        bm = bmesh.new()
        sz = v["size"]
        oriented_box(bm, (v["pos"][0], v["pos"][1] + 0.25, v["pos"][2]), (sz[0], sz[1] * 0.45, sz[2]), v["yaw"])
        oriented_box(bm, (v["pos"][0], v["pos"][1] + 0.25 + sz[1] * 0.45, v["pos"][2]), (sz[0] * 0.86, sz[1] * 0.5, sz[2] * 0.6), v["yaw"])
        _obj(coll, "V_" + v["id"], bm, mats["CTX_Car"])
    for p in block["props"]:
        if p["id"] in MINE or p["kind"] in ("railing post", "stair") or "wall lamp" in p["kind"] or "light" in p["name"].lower():
            continue
        bm = bmesh.new()
        oriented_box(bm, p["pos"], p["size"], p["yaw"])
        name = p["name"].lower()
        mat = mats["CTX_Foliage"] if ("tree" in name or "planter" in name) else mats["CTX_Prop"]
        _obj(coll, "P_" + p["id"], bm, mat, p.get("source"))
    return coll


def _cyl(bm, p0, p1, r, segs=8):
    a = (p1 - p0)
    a.normalize()
    h = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    u = h.cross(a).normalized()
    v = a.cross(u)
    r0 = [bm.verts.new(p0 + (u * math.cos(2 * math.pi * i / segs) + v * math.sin(2 * math.pi * i / segs)) * r) for i in range(segs)]
    r1 = [bm.verts.new(p1 + (u * math.cos(2 * math.pi * i / segs) + v * math.sin(2 * math.pi * i / segs)) * r) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)


def _wall_mat(b, mats):
    t = (b.get("material") or "").lower() + " " + b["name"].lower()
    if "render" in t or "white" in t or "pale" in t:
        return mats["CTX_Render"]
    if "sandstone" in t or "stone" in t or "ashlar" in t:
        return mats["CTX_Stone"]
    return mats["CTX_Brick"]


def _roof(coll, b, fp, mats):
    roof = b.get("roof") or {}
    ev = b["eaves"]
    bm = bmesh.new()
    if "ridge" in roof and b.get("ridge", ev) > ev:
        r0, r1 = Vector(roof["ridge"][0]), Vector(roof["ridge"][1])
        ring = _ccw(fp)
        eave = [bm.verts.new((p[0], p[1], ev)) for p in ring]
        top = []
        for p in ring:
            q = _seg_dist(Vector(p), r0, r1)
            top.append(bm.verts.new((q.x, q.y, b["ridge"])))
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            try:
                if (top[i].co - top[j].co).length < 1e-4:
                    bm.faces.new((eave[i], eave[j], top[i]))
                else:
                    bm.faces.new((eave[i], eave[j], top[j], top[i]))
            except ValueError:
                pass
    else:
        prism(bm, fp, ev, roof.get("top", ev) + 0.05)
    for ch in roof.get("chimneys", []):
        base = b.get("ridge", ev) - 1.0
        x, z = ch["pos"]
        sx, sz = ch["size"][0] / 2, ch["size"][2] / 2
        box(bm, (x - sx, z - sz, base), (x + sx, z + sz, ch["top"]))
    _obj(coll, "R_" + b["id"], bm, mats["CTX_Slate"], b.get("source"))