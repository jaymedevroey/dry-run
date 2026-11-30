"""Checks on docs/level/L1_block.json. Exit code 1 when any check fails.

  1 schema      required blocks, id pattern and uniqueness, finite numbers
  2 footprints  no two building footprints overlap (touching is fine)
  3 rooms       rooms of one floor do not overlap; corridors keep 1.8 m; every room is reached from the street
  4 doors       every door is a door-kit opening (1.1 x 2.1 m) and lies on a wall of both rooms it joins
  5 inventory   every id in docs/level/L1_INVENTORY.md has a layout entry and the reverse
  6 boundary    closed polygon, a barrier of at least 0.35 m (the step limit) on every segment, no self-crossing;
                everything a player reaches outdoors lies inside it
  7 night start outside every camera cone and every guard sightline (also checked for every entry spawn)
  8 observable  every security asset is seen by the rules of docs/LEVEL_JEWELLER.md "Observability"
                (legitimate, door open, trespass) or is listed as an open point
  9 far bank    every id taken from the extra views has geometry and lies outside the playable boundary; from every
                scouting stand and both starts a level line at eye height (1.65 m) is stopped in all 360 directions,
                within 150 m, by a building, a wall, trees or a backdrop volume (the road arch is looked through, into
                the underpass); the far edges of both canal arms are bounded all the way (no open water)
 10 showroom    (30-11 enlargement) the showroom has at least showroom_floor.area_min_m2 of clear floor, and along every
                walking loop of showroom_floor the clear aisle to the walls' inner faces, the furniture and the window
                display beds is at least showroom_floor.aisle_min wide

Sight in 7 and 8: a line from the eye to the target, blocked by walls (0.2 m, floor to floor), floor slabs and other
buildings; glass and doors that stand open let it through. Vehicles and props never block (the cautious side for 7).

Usage: python validate.py
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
BLOCK = os.environ.get("L1_BLOCK") or os.path.join(ROOT, "docs", "level", "L1_block.json")
INVENTORY = os.path.join(ROOT, "docs", "level", "L1_INVENTORY.md")
EPS = 0.02
fails, notes = [], []


def fail(check, msg):
    fails.append("%s: %s" % (check, msg))


# ---------------------------------------------------------------- geometry
def seg_cross(p, q, a, b):
    """Parameters (t on pq, u on ab) of the crossing, or None."""
    rx, rz, sx, sz = q[0] - p[0], q[1] - p[1], b[0] - a[0], b[1] - a[1]
    den = rx * sz - rz * sx
    if abs(den) < 1e-12:
        return None
    t = ((a[0] - p[0]) * sz - (a[1] - p[1]) * sx) / den
    u = ((a[0] - p[0]) * rz - (a[1] - p[1]) * rx) / den
    return t, u


def inside(pt, poly):
    c = False
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a[1] > pt[1]) != (b[1] > pt[1]) and pt[0] < a[0] + (pt[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            c = not c
    return c


def dist_seg(pt, a, b):
    dx, dz = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dz * dz
    t = 0 if l2 == 0 else max(0, min(1, ((pt[0] - a[0]) * dx + (pt[1] - a[1]) * dz) / l2))
    return math.hypot(pt[0] - a[0] - t * dx, pt[1] - a[1] - t * dz)


def dist_poly(pt, poly):
    return min(dist_seg(pt, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))


def strictly_inside(pt, poly):
    return inside(pt, poly) and dist_poly(pt, poly) > EPS


def polys_overlap(a, b):
    for i in range(len(a)):
        for j in range(len(b)):
            r = seg_cross(a[i], a[(i + 1) % len(a)], b[j], b[(j + 1) % len(b)])
            if r and EPS < r[0] * math.dist(a[i], a[(i + 1) % len(a)]) < math.dist(a[i], a[(i + 1) % len(a)]) - EPS \
                    and EPS < r[1] * math.dist(b[j], b[(j + 1) % len(b)]) < math.dist(b[j], b[(j + 1) % len(b)]) - EPS:
                return True
    def probe(p, q):
        pts = list(p) + [[(p[i][0] + p[(i + 1) % len(p)][0]) / 2, (p[i][1] + p[(i + 1) % len(p)][1]) / 2] for i in range(len(p))]
        pts.append([sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)])
        return any(strictly_inside(v, q) and strictly_inside_or_vertex(v, p) for v in pts)
    return probe(a, b) or probe(b, a)


def strictly_inside_or_vertex(pt, poly):
    return inside(pt, poly) or dist_poly(pt, poly) <= EPS


def rect_poly(r):
    return [[r[0], r[1]], [r[2], r[1]], [r[2], r[3]], [r[0], r[3]]]


def room_poly(room):
    return room.get("polygon") or rect_poly(room["rect"])


# ---------------------------------------------------------------- load
with open(BLOCK, encoding="utf-8") as fh:
    L = json.load(fh)
J = L["jeweller"]
CATS = {"buildings": "B", "openings": "O", "props": "P", "vehicles": "V", "ground": "G", "boundaries": "X", "backdrop": "K"}

# 1 schema
for key in ("meta", "scale", "camera", "streets", "ground", "buildings", "openings", "props", "vehicles", "boundaries", "backdrop",
            "jeweller", "entries", "scouting", "getaway", "starts", "boundary", "backdrop_ring"):
    if key not in L:
        fail("schema", "missing block " + key)
ids = {}
for cat, pre in CATS.items():
    for e in L[cat]:
        if not re.fullmatch(pre + r"\d\d", e["id"]):
            fail("schema", "bad id %s in %s" % (e["id"], cat))
        if e["id"] in ids:
            fail("schema", "duplicate id " + e["id"])
        ids[e["id"]] = e
        for k in ("name", "material", "state", "access", "where", "inferred", "source"):
            if k not in e:
                fail("schema", "%s lacks %s" % (e["id"], k))
        if e.get("access") not in ("reach", "enter", "see"):
            fail("schema", "%s access %r" % (e["id"], e.get("access")))


def walk(v, path):
    if isinstance(v, float) and not math.isfinite(v):
        fail("schema", "non-finite number at " + path)
    elif isinstance(v, dict):
        for k, x in v.items():
            walk(x, path + "/" + k)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            walk(x, "%s[%d]" % (path, i))


walk(L, "")
for o in L["openings"]:
    if o["building"] not in ids:
        fail("schema", "%s on unknown building %s" % (o["id"], o["building"]))
    if not o["head"] > o["sill"]:
        fail("schema", "%s head below sill" % o["id"])
for k in ("pos", "yaw_deg", "pitch_deg", "focal_px", "fit_points", "check_points"):
    if k not in L["camera"]:
        fail("schema", "camera lacks " + k)

# 2 footprints
B = L["buildings"]
for i in range(len(B)):
    for j in range(i + 1, len(B)):
        if polys_overlap(B[i]["footprint"], B[j]["footprint"]):
            fail("footprints", "%s %s overlaps %s %s" % (B[i]["id"], B[i]["name"], B[j]["id"], B[j]["name"]))

# 3 rooms, 4 doors
floors = {f["id"]: f for f in J["floors"]}
rooms = {}
for f in J["floors"]:
    rs = f["rooms"]
    for i in range(len(rs)):
        rooms.setdefault(rs[i]["name"], []).append((f, rs[i]))
        for j in range(i + 1, len(rs)):
            if polys_overlap(room_poly(rs[i]), room_poly(rs[j])):
                fail("rooms", "%s overlaps %s on the %s floor" % (rs[i]["name"], rs[j]["name"], f["id"]))
        if rs[i]["zone"] not in ("public", "staff", "secure"):
            fail("rooms", "%s zone %r" % (rs[i]["name"], rs[i]["zone"]))
        r = rs[i]["rect"]
        if any(w in rs[i]["name"] for w in ("Corridor", "Hall", "Passage", "Landing")) and min(r[2] - r[0], r[3] - r[1]) - 0.2 < 1.8 - 1e-9:
            fail("rooms", "%s is narrower than the 1.8 m corridor minimum" % rs[i]["name"])
    for bid in J["parts"]:
        pass
OUTSIDE = ("Street", "Yard", "Fire Escape")
graph = {}


def link(a, b):
    graph.setdefault(a, set()).add(b)
    graph.setdefault(b, set()).add(a)


doors = {}
for f in J["floors"]:
    for d in f["doors"]:
        doors[d["name"]] = (f, d)
        if abs(d["width"] - 1.1) > 1e-6 or abs(d["height"] - 2.1) > 1e-6:
            fail("doors", "%s is %.2f x %.2f, not the 1.1 x 2.1 kit opening" % (d["name"], d["width"], d["height"]))
        for side in (d["from"], d["to"]):
            if side in OUTSIDE:
                continue
            here = [r for ff, r in rooms.get(side, []) if ff is f]
            if not here:
                fail("doors", "%s joins %s, which is not a room of the %s floor" % (d["name"], side, f["id"]))
            elif max(dist_poly(d["a"], room_poly(here[0])), dist_poly(d["b"], room_poly(here[0]))) > EPS:
                fail("doors", "%s does not lie on a wall of %s" % (d["name"], side))
        link(d["from"], d["to"])
for t in J["traversals"]:
    if t["kind"] != "reach only":
        link(t["from"], t["to"])
for k in J["links"]:
    link(k["from"], k["to"])
seen, todo = {"Street"}, ["Street"]
while todo:
    for n in graph.get(todo.pop(), ()):
        if n not in seen:
            seen.add(n)
            todo.append(n)
for name in rooms:
    if name not in seen:
        fail("rooms", "%s is not reached from the street" % name)
zoned = set(sum(J["zones"].values(), []))
for name in list(rooms) + list(OUTSIDE):
    if name not in zoned:
        fail("rooms", "%s has no zone" % name)

# 5 inventory
if os.path.exists(INVENTORY):
    with open(INVENTORY, encoding="utf-8") as fh:
        inv = set(re.findall(r"^\| ([BOPVGXK]\d\d) \|", fh.read(), re.M))
    for i in sorted(set(ids) - inv):
        fail("inventory", "%s is in the layout, not in the inventory" % i)
    for i in sorted(inv - set(ids)):
        fail("inventory", "%s is in the inventory, not in the layout" % i)
    notes.append("inventory: %d ids in both" % len(inv & set(ids)))
else:
    fail("inventory", "docs/level/L1_INVENTORY.md not found")

# 6 boundary
S = L["boundary"]["segments"]
poly = [s["from"] for s in S]
for i, s in enumerate(S):
    nxt = S[(i + 1) % len(S)]
    if math.dist(s["to"], nxt["from"]) > 1e-6:
        fail("boundary", "gap after segment %d (%s)" % (i, s["barrier"]))
    if math.dist(s["from"], s["to"]) < 0.05:
        fail("boundary", "segment %d has no length" % i)
    if not s["barrier"] or s["height"] < 0.35:
        fail("boundary", "segment %d (%s) has no barrier above the 0.3 m step" % (i, s["barrier"]))
    if not s["own_building"] and s["boundary_id"] not in ids:
        fail("boundary", "segment %d names unknown boundary %s" % (i, s["boundary_id"]))
for i in range(len(S)):
    for j in range(i + 2, len(S)):
        if i == 0 and j == len(S) - 1:
            continue
        r = seg_cross(S[i]["from"], S[i]["to"], S[j]["from"], S[j]["to"])
        if r and 1e-6 < r[0] < 1 - 1e-6 and 1e-6 < r[1] < 1 - 1e-6:
            fail("boundary", "segments %d and %d cross" % (i, j))
used = {s["boundary_id"] for s in S if s["boundary_id"]}
for x in L["boundaries"]:
    if x["id"] not in used and x["kind"] != "wall":
        fail("boundary", "%s %s is on no segment" % (x["id"], x["name"]))
outdoor = [(p["id"] + " " + p["name"], [p["pos"][0], p["pos"][2]]) for p in L["props"] + L["vehicles"] if p["access"] in ("reach", "enter")]
outdoor += [("getaway " + g["name"], g["van_centre"]) for g in L["getaway"]]
outdoor += [("scouting stand " + g["name"], [g["pos"][0], g["pos"][2]]) for g in L["scouting"]]
outdoor += [("entry spawn " + g["name"], [g["spawn"][0], g["spawn"][2]]) for g in L["entries"]]
outdoor += [("start " + k, [v["pos"][0], v["pos"][2]]) for k, v in L["starts"].items()]
outdoor += [("police post " + g["name"], [g["pos"][0], g["pos"][2]]) for g in J["police"]["posts"]]
outdoor += [("police car " + g["name"], [g["pos"][0], g["pos"][2]]) for g in J["police"]["cars"]]
for name, pt in outdoor:
    if not inside(pt, poly) and dist_poly(pt, poly) > 0.05:
        fail("boundary", "%s at (%.1f, %.1f) is outside the playable boundary" % (name, pt[0], pt[1]))
notes.append("boundary: %d segments, perimeter %.0f m, %d outdoor points inside" % (len(S), sum(math.dist(s["from"], s["to"]) for s in S), len(outdoor)))

# ---------------------------------------------------------------- sight
SLAB = 0.2
walls, slabs = [], []          # walls: (a, b, y0, y1); slabs: (polygon, y)
part = {b["id"]: b for b in B if b["id"] in J["parts"]}
for f in J["floors"]:
    top = f["y"] + f["clear"] + SLAB if f["id"] != "basement" else 0.0
    for r in f["rooms"]:
        p = room_poly(r)
        for i in range(len(p)):
            walls.append((p[i], p[(i + 1) % len(p)], f["y"], top))
for b in B:
    if b["id"] in part:
        tops = [b["eaves"] - 0.1] + ([3.1] if b["storeys"] > 1 else []) + [-0.1]
        slabs += [(b["footprint"], y) for y in tops]
    else:
        p = b["footprint"]
        for i in range(len(p)):
            walls.append((p[i], p[(i + 1) % len(p)], b["base_y"], b["eaves"]))
glass = []                     # (a, b, sill, head)
for o in L["openings"]:
    if o["building"] in part and ("window" in o["kind"] or "glazed" in o["kind"]) and "barred" not in o["kind"]:
        glass.append((o["a"], o["b"], o["sill"], o["head"]))
disp = [w["display"] for w in floors["ground"]["windows"] if "display" in w]
blocks = [(d["a"], d["b"], 0.0, 3.0) for d in disp if d.get("back", True)]      # a closed-back display behind a shop window


def door_portals(open_names):
    out = []
    for name in open_names:
        f, d = doors[name]
        out.append((d["a"], d["b"], d["y"], d["y"] + d["height"]))
    return out


def clear(eye, tgt, portals):
    ex, ez, tx, tz = eye[0], eye[2], tgt[0], tgt[2]
    for a, b, y0, y1 in walls:
        r = seg_cross((ex, ez), (tx, tz), a, b)
        if not r or not (1e-4 < r[0] < 1 - 1e-4) or not (-1e-6 <= r[1] <= 1 + 1e-6):
            continue
        h = eye[1] + r[0] * (tgt[1] - eye[1])
        if not (y0 <= h <= y1):
            continue
        x = (ex + r[0] * (tx - ex), ez + r[0] * (tz - ez))
        ok = False
        for pa, pb, sill, head in portals:
            if sill <= h <= head and dist_seg(x, pa, pb) < 0.12:
                ok = True
                break
        if ok:
            for pa, pb, y0b, y1b in blocks:
                if dist_seg(x, pa, pb) < 0.12:
                    ok = False
        if not ok:
            return False
    if abs(tgt[1] - eye[1]) > 1e-6:
        for p, y in slabs:
            t = (y - eye[1]) / (tgt[1] - eye[1])
            if 1e-4 < t < 1 - 1e-4 and inside((ex + t * (tx - ex), ez + t * (tz - ez)), p):
                return False
    return True


def bearing(frm, to):
    return math.degrees(math.atan2(to[0] - frm[0], to[2] - frm[2])) % 360


# 7 night start and entry spawns
G = J["guard"]
samples = []
wp = G["night_route"]
for i, w in enumerate(wp):
    n = wp[(i + 1) % len(wp)]
    samples.append(w["pos"])
    if abs(w["pos"][1] - n["pos"][1]) < 1e-6:
        steps = int(math.dist(w["pos"], n["pos"]) / 0.5)
        for k in range(1, steps):
            samples.append([w["pos"][j] + (n["pos"][j] - w["pos"][j]) * k / steps for j in range(3)])
for name in G["legs_through"]:
    f, d = doors[name]
    samples.append([(d["a"][0] + d["b"][0]) / 2, d["y"], (d["a"][1] + d["b"][1]) / 2])
night_portals = glass + door_portals(J["glazed_doors"]) + door_portals([n for n in G["legs_through"]])
starts = [("night start", L["starts"]["night"]["pos"])] + [("entry spawn " + e["name"], e["spawn"]) for e in L["entries"]]
for name, pos in starts:
    seen_by = []
    for tgt_h in (0.95, 1.65):
        tgt = (pos[0], pos[1] + tgt_h, pos[2])
        for sp in samples:
            eye = (sp[0], sp[1] + G["sight"]["eye"], sp[2])
            if math.dist(eye, tgt) <= G["sight"]["range"] and clear(eye, tgt, night_portals):
                seen_by.append("guard at (%.1f, %.1f, %.1f)" % tuple(sp))
        for c in J["security"]["cameras"]:
            eye = tuple(c["pos"])
            off = abs((bearing(eye, tgt) - c["yaw"] + 180) % 360 - 180)
            if math.dist(eye, tgt) <= c["range"] and off <= c["sweep"] + c["fov"] / 2 and clear(eye, tgt, night_portals):
                seen_by.append("camera " + c["name"])
    nearest = min(math.dist((sp[0], sp[2]), (pos[0], pos[2])) for sp in samples)
    if seen_by:
        fail("night start", "%s at (%.1f, %.1f) is seen by %s" % (name, pos[0], pos[2], ", ".join(sorted(set(seen_by))[:4])))
    else:
        notes.append("%s (%.1f, %.1f): unseen from %d guard samples and %d cameras; nearest guard sample %.1f m" %
                     (name, pos[0], pos[2], len(samples), len(J["security"]["cameras"]), nearest))

# 8 observability
SEC = J["security"]
assets = []                    # (name, point, range)
for c in SEC["cameras"]:
    assets.append(("Camera " + c["name"], c["pos"], 12))
for name, (f, d) in doors.items():
    assets.append((name, [(d["a"][0] + d["b"][0]) / 2, d["y"] + 1.2, (d["a"][1] + d["b"][1]) / 2], 12))
for t in J["traversals"]:
    assets.append((t["name"] + " (link)", [t["start"][0], t["start"][1] + 0.6, t["start"][2]], 12))
assets.append(("Fuse Box", SEC["fuse_box"]["pos"], 8))
assets.append(("Alarm Panel", SEC["alarm"]["panel"]["pos"], 4))
assets.append(("Alarm Keypad", SEC["alarm"]["keypad"]["pos"], 2.5))
assets.append(("Closing Checklist", SEC["alarm"]["checklist"]["pos"], 2.5))
assets.append(("Bell Box", SEC["alarm"]["bell_box"]["pos"], 12))
for z in SEC["alarm"]["zones"]:
    if z["pos"]:
        assets.append((z["device"], z["pos"], 4))
assets.append(("Safe", [SEC["safe"]["pos"][0], 0.8, SEC["safe"]["pos"][2] - 0.35], 10))
for m in SEC["maglocks"]:
    assets.append(("Break Glass " + m["egress_side"], m["break_glass"], 4))
for k in SEC["key_cards"]:
    if k["pos"]:
        assets.append((k["name"], k["pos"], 6))
for n in SEC["notes"]:
    assets.append((n["name"], n["pos"], 2.5))
for g in L["getaway"]:
    assets.append(("Getaway " + g["name"], [g["van_centre"][0], 1.0, g["van_centre"][1]], 30))
stands = {"public": [], "staff": [], "secure": []}
for f in J["floors"]:
    for r in f["rooms"]:
        x0, z0, x1, z1 = r["rect"]
        x = x0 + 0.5
        while x <= x1 - 0.5 + 1e-9:
            z = z0 + 0.5
            while z <= z1 - 0.5 + 1e-9:
                stands[r["zone"]].append((r["name"], (x, f["y"] + 1.65, z)))
                z += 0.5
            x += 0.5
x = -11.0
while x <= 17.0:
    z = -15.0
    while z <= 17.0:
        if strictly_inside((x, z), poly) and not any(inside((x, z), b["footprint"]) for b in B):
            stands["public"].append(("Street", (x, 1.65, z)))
        z += 1.0
    x += 1.0
for sc in L["scouting"]:
    stands["public"].append((sc["name"], (sc["pos"][0], 1.65, sc["pos"][2])))
shut = glass + door_portals(J["glazed_doors"])
opened = glass + door_portals(sorted(set(J["glazed_doors"]) | set(J["day_open_doors"])))


def best(point, rng, zone_list, portals):
    found = None
    for zone in zone_list:
        for room, eye in stands[zone]:
            d = math.dist(eye, point)
            if d <= rng and (found is None or d < found[0]) and clear(eye, tuple(point), portals):
                found = (d, room, eye)
    return found


rows = []
open_text = " ".join(p["asset"] for p in J["open_points"])
for name, point, rng in assets:
    r = best(point, rng, ["public"], shut)
    cls = "legitimate"
    if not r:
        r, cls = best(point, rng, ["public"], opened), "legitimate, door open"
    if not r:
        r, cls = best(point, rng, ["staff"], opened), "trespass, staff"
    if not r:
        r, cls = best(point, rng, ["secure"], opened), "trespass, secure"
    if not r:
        cls = "not seen"
        if name not in open_text:
            fail("observable", "%s is seen from nowhere within %.1f m and is not an open point" % (name, rng))
    elif name.startswith("Getaway") and cls != "legitimate":
        fail("observable", "%s is not seen legitimately" % name)
    rows.append((name, cls, "%s (%.1f, %.1f) at %.1f m" % (r[1], r[2][0], r[2][2], r[0]) if r else "-"))

# 9 far bank and closure of the view
EYE = 1.65
far_ids = L["far_bank"]["ids"]
for cat in CATS:
    for e in L[cat]:
        if "view_" in e["source"] and e["id"] not in far_ids:
            fail("far bank", "%s is from a view but not listed in far_bank.ids" % e["id"])
for i in far_ids:
    e = ids.get(i)
    if e is None:
        fail("far bank", "%s is listed in far_bank.ids and has no layout entry" % i)
        continue
    pts = e.get("footprint") or e.get("polygon") or ([e["a"], e["b"]] if "a" in e else [[e["pos"][0], e["pos"][2]]] if "pos" in e else None)
    if pts is None:
        if i[0] != "X":
            fail("far bank", "%s has no geometry" % i)
        continue
    if e["access"] != "see":
        continue
    for p in pts:
        if strictly_inside(p, poly):
            fail("far bank", "%s %s reaches inside the playable boundary at (%.1f, %.1f)" % (i, e["name"], p[0], p[1]))
            break
volumes = []                   # (edges, label, arch barrels)
for b in B:
    top = max(b["eaves"], b["roof"].get("top", b["eaves"]))
    if b["base_y"] <= EYE <= top:
        fp = b["footprint"]
        barrels = []
        for o in L["openings"]:
            if o["building"] == b["id"] and o["kind"] == "arch" and o["sill"] <= EYE < o["head"] and b["id"] != "B22":
                barrels.append((o["a"], o["b"], [o["a"][0] + 9.0, o["a"][1]], [o["b"][0] + 9.0, o["b"][1]]))
        volumes.append(([(fp[k], fp[(k + 1) % len(fp)]) for k in range(len(fp))], b["id"], barrels))
for p in L["props"]:
    if p["kind"] in ("wall", "tree") and p["pos"][1] <= EYE <= p["pos"][1] + p["size"][1]:
        hx, hz = p["size"][0] / 2, p["size"][2] / 2
        c = [[p["pos"][0] - hx, p["pos"][2] - hz], [p["pos"][0] + hx, p["pos"][2] - hz], [p["pos"][0] + hx, p["pos"][2] + hz], [p["pos"][0] - hx, p["pos"][2] + hz]]
        volumes.append(([(c[k], c[(k + 1) % 4]) for k in range(4)], p["id"], []))
for k in L["backdrop"]:
    if k["size"][0] and k["size"][1] >= EYE and k["size"][0] < 400:
        hx, hz = k["size"][0] / 2, k["size"][2] / 2
        c = [[k["pos"][0] - hx, k["pos"][2] - hz], [k["pos"][0] + hx, k["pos"][2] - hz], [k["pos"][0] + hx, k["pos"][2] + hz], [k["pos"][0] - hx, k["pos"][2] + hz]]
        volumes.append(([(c[j], c[(j + 1) % 4]) for j in range(4)], k["id"], []))
views = [("scouting stand " + g["name"], g["pos"]) for g in L["scouting"]] + [("start " + k, v["pos"]) for k, v in L["starts"].items()]
closers, far_dist, open_dirs = {}, 0.0, 0
for name, pos in views:
    o = (pos[0], pos[2])
    gaps = []
    for deg in range(360):
        a = math.radians(deg)
        tip = (o[0] + math.sin(a) * 150.0, o[1] + math.cos(a) * 150.0)
        best = None
        for edges, label, barrels in volumes:
            through = False
            for a0, b0, a1, b1 in barrels:
                r0, r1 = seg_cross(o, tip, a0, b0), seg_cross(o, tip, a1, b1)
                if r0 and r1 and 0 < r0[0] < 1 and 0 <= r0[1] <= 1 and 0 < r1[0] < 1 and 0 <= r1[1] <= 1:
                    through = True
            if through:
                continue
            for p, q in edges:
                r = seg_cross(o, tip, p, q)
                if r and 1e-6 < r[0] < 1 and -1e-9 <= r[1] <= 1 + 1e-9 and (best is None or r[0] < best[0]):
                    best = (r[0], label)
        if best is None:
            gaps.append(deg)
        else:
            closers[best[1]] = closers.get(best[1], 0) + 1
            far_dist = max(far_dist, best[0] * 150.0)
    if gaps:
        open_dirs += len(gaps)
        fail("far bank", "%s at (%.1f, %.1f): no closing geometry at eye height towards bearing(s) %s" %
             (name, o[0], o[1], ", ".join(str(g) for g in gaps[:12]) + (" ..." if len(gaps) > 12 else "")))
notes.append("view closure: %d view points x 360 bearings, %d open; farthest closing surface %.0f m; closed by %s" %
             (len(views), open_dirs, far_dist, ", ".join("%s %d" % kv for kv in sorted(closers.items(), key=lambda kv: -kv[1])[:14])))
bank = [b["footprint"] for b in B] + [g["polygon"] for g in L["ground"] if g["kind"] != "water"] + [L["streets"]["quay"]["coping_outer"]]
open_water = 0
for g in L["ground"]:
    if g["kind"] == "water" and "view_" not in g["source"]:
        pg = g["polygon"]
        for k in range(len(pg)):
            p, q = pg[k], pg[(k + 1) % len(pg)]
            n = max(1, int(math.dist(p, q)))
            for j in range(n + 1):
                pt = (p[0] + (q[0] - p[0]) * j / n, p[1] + (q[1] - p[1]) * j / n)
                near = min(min(dist_seg(pt, bp[m], bp[(m + 1) % len(bp)]) for m in range(len(bp) - (1 if bp is bank[-1] else 0))) for bp in bank)
                other = min([dist_poly(pt, h["polygon"]) for h in L["ground"] if h["kind"] == "water" and h is not g] or [99])
                if near > 3.5 and other > 0.5:
                    open_water += 1
                    if open_water <= 6:
                        fail("far bank", "%s %s: open water edge at (%.1f, %.1f), nothing bounds it within 3.5 m" % (g["id"], g["name"], pt[0], pt[1]))
notes.append("canal edges: %d open points on the water polygons of both arms; far-bank ids %d" % (open_water, len(far_ids)))

# 10 showroom (30-11 enlargement)
def dist_rect(pt, r):
    dx = max(r[0] - pt[0], 0.0, pt[0] - r[2])
    dz = max(r[1] - pt[1], 0.0, pt[1] - r[3])
    return math.hypot(dx, dz)


SF = J.get("showroom_floor")
if SF:
    show = [r for r in floors["ground"]["rooms"] if r["name"] == "Showroom"][0]
    if show["clear"]["area_m2"] < SF["area_min_m2"] - 1e-9:
        fail("showroom", "Showroom has %.1f m2 of clear floor, the minimum is %.1f" % (show["clear"]["area_m2"], SF["area_min_m2"]))
    sp = room_poly(show)
    obstacles = [f["rect"] for f in J.get("furniture", []) if f["room"] == "Showroom"]
    for w in floors["ground"]["windows"]:
        if "display" not in w:
            continue
        d = w["display"]
        a, b = d["a"], d["b"]
        ln = math.dist(a, b)
        n = (-(b[1] - a[1]) / ln, (b[0] - a[0]) / ln)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if not inside((mid[0] + n[0] * 0.5, mid[1] + n[1] * 0.5), sp):
            n = (-n[0], -n[1])
        pts = [a, b, (a[0] + n[0] * (0.1 + d["depth"]), a[1] + n[1] * (0.1 + d["depth"])), (b[0] + n[0] * (0.1 + d["depth"]), b[1] + n[1] * (0.1 + d["depth"]))]
        obstacles.append([min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)])
    narrowest = None
    for loop in SF["loops"]:
        lp = loop["points"]
        for k in range(len(lp)):
            p, q = lp[k], lp[(k + 1) % len(lp)]
            n = max(1, int(math.dist(p, q) / 0.05))
            for j in range(n + 1):
                pt = (p[0] + (q[0] - p[0]) * j / n, p[1] + (q[1] - p[1]) * j / n)
                if not inside(pt, sp):
                    fail("showroom", "loop %s leaves the showroom at (%.2f, %.2f)" % (loop["name"], pt[0], pt[1]))
                    continue
                c = min([dist_poly(pt, sp) - 0.1] + [dist_rect(pt, r) for r in obstacles])
                if narrowest is None or c < narrowest[0]:
                    narrowest = (c, loop["name"], pt)
    if narrowest and 2 * narrowest[0] < SF["aisle_min"] - 1e-6:
        fail("showroom", "loop %s: aisle %.2f m at (%.2f, %.2f), the minimum is %.2f" % (narrowest[1], 2 * narrowest[0], narrowest[2][0], narrowest[2][1], SF["aisle_min"]))
    if narrowest:
        notes.append("showroom: %.1f m2 clear (minimum %.0f); %d furniture pieces and %d display beds; narrowest loop aisle %.2f m at (%.2f, %.2f) on '%s'" %
                     (show["clear"]["area_m2"], SF["area_min_m2"], len(obstacles) - len([w for w in floors["ground"]["windows"] if "display" in w]),
                      len([w for w in floors["ground"]["windows"] if "display" in w]), 2 * narrowest[0], narrowest[2][0], narrowest[2][1], narrowest[1]))

print("L1 layout checks: %s" % os.path.relpath(BLOCK, ROOT))
print("ids: " + ", ".join("%s %d" % (c, len(L[c])) for c in CATS))
for n in notes:
    print("  " + n)
print("observability (%d assets; stands: %d public, %d staff, %d secure):" % (len(assets), len(stands["public"]), len(stands["staff"]), len(stands["secure"])))
for name, cls, where in rows:
    print("  %-34s %-24s %s" % (name, cls, where))
print("open points: " + "; ".join(p["asset"] for p in J["open_points"]))
if fails:
    print("FAILED: %d problem(s)" % len(fails))
    for f in fails:
        print("  " + f)
    sys.exit(1)
print("OK: %d checks passed" % (10 if SF else 9))
