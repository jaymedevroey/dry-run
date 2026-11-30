"""Batch 33, level L1 zone "cottages and brick block": the railway cottage B13 and the brick block B14 on Quay Road
(docs/level/L1_block.json; LEVEL_L1 3, 11 and 17.2; boundary X07), built from the L1 building kit
(Tools/blender/drylib/kit_l1.py) at their JSON size, with the openings O45 to O56.

    blender.exe --background --factory-startup --python Art/Blender/Batch33_L1_Cottages/build.py -- --round 1
    options: --no-render, --samples N
Output: Art/Export/Batch33_L1_Cottages/SM_L1_Cottages_RailwayCottage.fbx, SM_L1_Cottages_BrickBlock.fbx and
placement.json; review renders in Builds/art-review/Batch33_L1_Cottages/round<N>/ (not in git).

Both plans are trapezoids: the east walls follow the foot of the viaduct, 0.2 m east per metre north. Each building
is drawn with the kit in the rectangle of its front wall, then every vertex at its east end is slid east along the
ridge by 0.2 m per metre north (`slant`). A slide along x keeps every kit face planar: faces normal to x move whole,
faces that contain the x direction stay in their plane, except the east slope of B14's roof (its ridge runs north to
south and stays straight while its east eaves follow the slant): those faces are split into triangles (`untwist`).
Chimneys are drawn after the slide.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as E          # noqa: E402
from drylib import kit_l1 as K          # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
from drylib import shapes as SH         # noqa: E402

BATCH = "Batch33_L1_Cottages"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
REF = os.path.join(REPO, "docs", "reference", "tutorial-surroundings", "concept_01.png")
N13 = "SM_L1_Cottages_RailwayCottage"
N14 = "SM_L1_Cottages_BrickBlock"
CROP = (1580, 100, 900, 900)            # x, y, w, h in concept_01 pixels: the cottage, the brick block and its roof, the yard's east side
SLANT = 0.2                             # the east walls: x grows 0.2 m per metre north (B13 and B14 footprints)
# eye points, level (x, y, z): eye and target
EYES = {
    "eye_nightstart": ((13.9, 1.65, -2.9), (3.0, 2.3, -0.6)),
    "eye_nightstart_wall": ((13.9, 1.65, -2.9), (17.6, 2.3, -0.6)),
    "eye_yard": ((9.4, 1.65, 0.4), (12.8, 4.6, 5.6)),
    "eye_van": ((8.2, 1.65, -6.6), (15.4, 2.8, 0.8)),
    "eye_above_rear": ((8.0, 11.4, 6.5), (19.0, 6.0, 2.0)),
}
POT_PROFILE = [(0.0, 0.0), (1.0, 0.0), (0.85, 0.78), (0.95, 0.84), (0.95, 1.0), (0.72, 1.0), (0.72, 0.87), (0.0, 0.87)]


def load():
    with open(BLOCK, encoding="utf-8") as fh:
        data = json.load(fh)
    bs = {x["id"]: x for x in data["buildings"]}
    ops = {o["id"]: o for o in data["openings"] if o.get("building") in ("B13", "B14")}
    return data, bs, ops


def centroid(fp):
    return (sum(p[0] for p in fp) / len(fp), sum(p[1] for p in fp) / len(fp))


def slant(m, start, x_from, z_front):
    """Slide every vertex made since index `start` whose x (model frame) is at least x_from east by SLANT per metre
    north of z_front (model frame y)."""
    bm = m.bm
    bm.verts.ensure_lookup_table()
    n = 0
    for i in range(start, len(bm.verts)):
        v = bm.verts[i]
        if v.co.x >= x_from:
            v.co.x += SLANT * (v.co.y - z_front)
            m.core_max.x = max(m.core_max.x, v.co.x)
            n += 1
    return n


def pots(m, x, y, top_z, n, span, r=0.11, h=0.58, heights=None, along="x"):
    """A row of n clay pots along x (or y) on a stack top at top_z (the kit's pot profile, slimmer, so six fit in a
    row)."""
    for i in range(n):
        s = -span / 2 + span * (i + 0.5) / n
        hh = h * (heights[i % len(heights)] if heights else 1.0)
        prof = [(a * r, b * hh) for a, b in POT_PROFILE]
        at = (x + s, y, top_z - 0.01) if along == "x" else (x, y + s, top_z - 0.01)
        SH.lathe(m, prof, "Clay_Pot", segs=10, at=Matrix.Translation(at))


def untwist(m, start, tol=0.002):
    """Split into triangles every face made since vertex index `start` that the slide left out of plane by more than
    tol metres."""
    import bmesh
    bm = m.bm
    bm.verts.ensure_lookup_table()
    bad = []
    for f in bm.faces:
        if len(f.verts) < 4 or all(v.index < start for v in f.verts):
            continue
        f.normal_update()
        c = f.calc_center_median()
        if max(abs((v.co - c).dot(f.normal)) for v in f.verts) > tol:
            bad.append(f)
    if bad:
        bmesh.ops.triangulate(bm, faces=bad)
    bm.verts.index_update()
    return len(bad)


def moss(m, spots, slot="Foliage_Green"):
    """Moss and weed cushions: (x, y, z, w, d, h) boxes, bevelled, sitting at z."""
    for x, y, z, w, d, h in spots:
        m.box((x - w / 2, y - d / 2, z - 0.01), (x + w / 2, y + d / 2, z + h), slot, bevel=min(0.02, h / 3))


def patches(m, rects, slot="Render_Buff", proud=0.006):
    """Cement repairs on brick: thin (u, z0, w, h) panels proud of the facade face y = 0."""
    for u, z0, w, h in rects:
        m.box((u, -proud, z0), (u + w, 0.002, z0 + h), slot)


def screws(m, u, width, sill, head, y=-0.031):
    """Screw heads at the corners and mid-edges of a boarding sheet (kit boarded_opening) on the face y."""
    for uu in (u - 0.02, u + width / 2, u + width + 0.02):
        for zz in (sill - 0.02, head + 0.02):
            m.box((uu - 0.012, y - 0.004, zz - 0.012), (uu + 0.012, y + 0.001, zz + 0.012), "Cast_Iron_Black")


def tie_plate(m, u, z, r=0.10):
    """A cast-iron pattress plate (end of a wall tie)."""
    m.cyl((u, 0.001, z), (u, -0.025, z), r, "Cast_Iron_Black", segs=10)
    m.cyl((u, -0.025, z), (u, -0.05, z), 0.025, "Cast_Iron_Black", segs=6)
# ---------------------------------------------------------------- B13: the railway cottage

def build_b13(b, ops):
    """One house 5.3 m wide (LEVEL_L1 18, decision 22): the west part white painted render over brick, flaking; the
    east part red-brown brick; slate roof at the JSON pitch with a plain verge over a brick gable to the yard (west)
    carrying a small capped stack, and a brick gable at the viaduct (east) carrying the six-pot stack (the concept
    image; the JSON's stone-coped yard gable is not built); front openings O45 to O51 from the JSON."""
    fp = [tuple(p) for p in b["footprint"]]          # SW, SE (front), NE, NW (back)
    sw, se, ne, nw = fp
    piv = centroid(fp)
    L = se[0] - sw[0]                                # 5.3: the front
    D = nw[1] - sw[1]                                # 5.0: front to the brick block's south face
    eaves, ridge = b["eaves"], b["ridge"]
    m = K.new_model(N13, role="L1 B13 railway cottage, Quay Road (zone cottages, Batch33)")
    m.front = Vector((0.0, -1.0, 0.0))
    info = {"pivot_level": [round(piv[0], 4), 0.0, round(piv[1], 4)], "openings": {}, "notes": []}
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    o = {k: K.opening_from_json(v, sw, se) for k, v in ops.items() if v["building"] == "B13"}
    for k, v in o.items():
        info["openings"][k] = {"u": round(v.u, 3), "width": v.width, "sill": v.sill, "head": v.head}
    split = 2.85                                     # render (west) | brick (east), at the middle downpipe
    start = len(m.bm.verts)
    ov = 0.20
    with K.at(m, K.facade_frame(sw, se)):
        # front: brick through, openings cut; a 20 mm render skin over the west part with flaked patches
        K.wall(m, L, eaves, list(o.values()), "brick")
        # flaked render: each patch a cluster of rectangles so its edge is ragged
        flakes = [K.Opening(*r) for r in (
            (2.30, 0.42, 2.66, 2.98), (2.38, 0.22, 2.58, 2.66), (2.55, 0.12, 2.98, 3.10), (2.24, 0.08, 2.74, 2.90),
            (0.12, 0.26, 3.90, 4.40), (0.18, 0.14, 3.80, 3.90), (0.38, 0.06, 4.05, 4.25),
            (1.42, 0.20, 1.05, 1.45), (1.48, 0.10, 0.96, 1.05), (1.38, 0.05, 1.20, 1.36),
            (0.60, 0.40, 2.58, 2.70), (0.75, 0.18, 2.70, 2.80),
            (2.48, 0.30, 4.72, 5.02), (2.40, 0.08, 4.80, 4.95),
            (0.05, 0.26, 0.42, 0.90), (0.12, 0.10, 0.90, 1.02), (0.31, 0.05, 0.55, 0.75))]
        skin = [o[k] for k in ("O45", "O46", "O47", "O48")] + flakes
        with K.at(m, Matrix.Translation((0.0, -0.02, 0.0))):
            K.wall(m, split, eaves, skin, "render_white", t=0.02)
            # flat render surrounds over the upstairs windows (the image: raised plain bands, no stone heads)
            for k in ("O47", "O48"):
                w = o[k]
                m.box((w.u - 0.10, -0.025, w.head), (w.u1 + 0.10, 0.001, w.head + 0.24), "Render_White", bevel=0.006)
                for uu in (w.u - 0.10, w.u1):
                    m.box((uu, -0.018, w.sill), (uu + 0.10, 0.001, w.head), "Render_White", bevel=0.004)
            # O45: boarded over its frame, plywood screwed on
            w = o["O45"]
            K.boarded_opening(m, w.u, w.width, w.sill, w.head, battens=2)
            screws(m, w.u, w.width, w.sill, w.head)
        K.stone_sill(m, o["O45"].u, o["O45"].width, o["O45"].sill)
        # upstairs: two dark sashes in the render, one dimly lit behind a blind in the brick (the half-empty house)
        K.sash_window(m, o["O47"].u, o["O47"].sill, width=o["O47"].width, height=o["O47"].height, lit=False,
                      dress=None, head=None)
        K.sash_window(m, o["O48"].u, o["O48"].sill, width=o["O48"].width, height=o["O48"].height, lit=False,
                      dress="curtain", head=None)
        K.sash_window(m, o["O51"].u, o["O51"].sill, width=o["O51"].width, height=o["O51"].height, lit=True,
                      dress=("blind", 0.62), head="stone", head_depth=0.20)
        # ground floor, brick part: two dark sashes, one bare, one with a half-drawn blind
        K.sash_window(m, o["O49"].u, o["O49"].sill, width=o["O49"].width, height=o["O49"].height, lit=False,
                      dress=None, head="stone", head_depth=0.20)
        K.sash_window(m, o["O50"].u, o["O50"].sill, width=o["O50"].width, height=o["O50"].height, lit=False,
                      dress=("blind", 0.4), head="stone", head_depth=0.20)
        # the door: weathered panelled leaf under a stone hood
        dr = o["O46"]
        K.door_panelled(m, dr.u, dr.width, dr.head, panels=4, surround="stone", knocker=True)
        # plinth either side of the door, string course over the ground floor heads (above the hood)
        K.plinth(m, 0.0, dr.u - 0.20, height=0.38, proj=0.035)
        K.plinth(m, dr.u1 + 0.20, L, height=0.38, proj=0.035)
        K.string_course(m, 0.0, L, 2.36, height=0.17, proj=0.06, returns=(False, False))
        patches(m, [(4.62, 0.52, 0.26, 0.16), (2.98, 2.62, 0.18, 0.12)])
        # roof: plain verge over a brick gable to the yard (the verge stops 0.06 m out, clear of the stair's clear
        # width at x 12.7), brick gable at the viaduct (slid onto the slant), rooflight, rainwater
        rf = K.gable_roof(m, L, D, eaves, ridge, overhang=ov, verge=0.06, ends=("gable", "gable"))
        p = math.radians(rf["pitch_deg"])
        info["pitch_deg"] = round(rf["pitch_deg"], 2)
        e_hi = eaves - ov * math.tan(p) - 0.06 / math.cos(p)
        g = K.gutter(m, -0.06, L + 0.04, e_hi - 0.01, proj=ov - 0.12)
        K.downpipe(m, split, e_hi - 0.02, 0.0, off=0.075, gutter_y=g["outlet_y"])
        K.downpipe(m, L - 0.18, e_hi - 0.02, 0.0, gutter_y=g["outlet_y"])
        K.rooflight(m, D, eaves, ridge, 3.25, 1.35, width=0.55, height=0.80, side="front", length=L)
        # lead flashing where the back slope meets the brick block's south face
        m.box((0.30, D - 0.025, eaves - 0.02), (L, D - 0.004, eaves + 0.24), "Lead_Sheet")
        K.lead_valley(m, (0.30, D - 0.12, eaves + 0.085), (L, D - 0.12, eaves + 0.085), width=0.24)
        # moss: in the gutter, on the eaves course
        gy, tp = g["outlet_y"], math.tan(p)
        moss(m, [(0.9, gy, e_hi - 0.06, 0.30, 0.10, 0.07), (2.2, gy, e_hi - 0.06, 0.18, 0.10, 0.09),
                 (3.9, gy, e_hi - 0.06, 0.40, 0.10, 0.06), (4.8, gy, e_hi - 0.06, 0.22, 0.10, 0.08),
                 (1.6, 0.05, eaves + 0.05 * tp - 0.01, 0.35, 0.16, 0.035),
                 (4.3, 0.10, eaves + 0.10 * tp - 0.01, 0.30, 0.14, 0.03)])
    # west (yard): flat brick from the brick block to the front wall; the fire escape runs up it (keep it flush)
    with K.at(m, K.facade_frame(nw, sw)):
        K.wall(m, D - K.WALL_T, eaves, [], "brick")
    # east (viaduct): drawn square, slid onto the slant below
    with K.at(m, K.facade_frame(se, (se[0], nw[1]))):
        K.wall(m, D - K.WALL_T, eaves, [], "brick", u0=K.WALL_T)
    moved = slant(m, start, se[0] - K.WALL_T - 0.01 - piv[0], sw[1] - piv[1])
    info["slanted_vertices"] = moved
    # chimney on the east gable (image: the stack stands on the gable at the viaduct; JSON x 17.2 moved to 17.7)
    ch = b["roof"]["chimneys"][0]
    cx, cz = 17.70, ch["pos"][1]
    info["notes"].append(f"chimney centre x {cx} (JSON {ch['pos'][0]}): the image puts the stack on the east gable")
    K.chimney(m, cx, cz, ridge - 0.6, ch["top"], width=1.80, depth=0.62, pots=0)
    pots(m, cx, cz, ch["top"], 6, 1.50, r=0.105, h=0.56, heights=(1.0, 1.08, 0.95, 1.0, 1.12, 0.97))
    moss(m, [(cx - 0.5, cz - 0.33, ch["top"] - 0.31, 0.3, 0.06, 0.05)])
    # the yard gable's stack (the image: a short brick stack with a stone cap at the west end of the ridge), flush
    # with the yard face so nothing stands proud over the fire escape
    wx = sw[0] + 0.36
    K.chimney(m, wx, 1.9, ridge - 0.9, ridge + 0.85, width=0.72, depth=0.86, pots=0)
    info["notes"].append(f"yard gable stack at x {wx}, z 1.9, top {ridge + 0.85} (not in the JSON; the image)")
    m.pop()
    return m, info

# ---------------------------------------------------------------- B14: the brick block

def build_b14(b, ops):
    """Three storeys of soot-stained brick behind the cottage: its west face is the yard's east wall (flat and free
    where the fire escape's landing runs, LEVEL_L1 20.2), with the five small sashes O52 to O56. Slate roof with the
    ridge north to south (the concept image; the JSON says east to west): the yard face is an eaves wall with a
    gutter, the slope falling to the yard; plain brick gables north and south; the stack at the JSON x on
    the south end of the yard slope. The south gable shows above the cottage's back slope."""
    fp = [tuple(p) for p in b["footprint"]]          # SW, SE (south face), NE, NW
    sw, se, ne, nw = fp
    piv = centroid(fp)
    L = se[0] - sw[0]                                # 6.3: the south face
    D = nw[1] - sw[1]                                # 7.1
    eaves, ridge = b["eaves"], b["ridge"]
    m = K.new_model(N14, role="L1 B14 brick block behind the cottage, the yard's east wall (zone cottages, Batch33)")
    m.front = Vector((-1.0, 0.0, 0.0))
    info = {"pivot_level": [round(piv[0], 4), 0.0, round(piv[1], 4)], "openings": {}, "notes": []}
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    start = len(m.bm.verts)
    ov = 0.25
    with K.at(m, K.facade_frame(sw, se)):
        K.wall(m, L, eaves, [], "brick")
        patches(m, [(3.4, 7.15, 0.22, 0.14)])
        tie_plate(m, 1.6, 7.25)
        tie_plate(m, 4.6, 7.25)
    with K.at(m, K.facade_frame((se[0], nw[1]), nw)):          # north face (back), drawn square
        K.wall(m, L, eaves, [], "brick")
        patches(m, [(2.0, 1.2, 0.3, 0.18)])
    # west gable: the yard's east wall. Openings from the JSON; nothing proud between the landing (+3.2 m) and
    # 2 m above it where the landing runs (level z 4.8 to 6.0): O52's sill is flush (timber sill only).
    o = {k: K.opening_from_json(v, nw, sw) for k, v in ops.items() if v["building"] == "B14"}
    for k, v in o.items():
        info["openings"][k] = {"u": round(v.u, 3), "width": v.width, "sill": v.sill, "head": v.head}
    with K.at(m, K.facade_frame(nw, sw)):
        K.wall(m, D - 2 * K.WALL_T, eaves, list(o.values()), "brick", u0=K.WALL_T)
        dress = {"O52": None, "O53": "curtain", "O54": None, "O55": ("blind", 0.5), "O56": None}
        for k, w in sorted(o.items()):
            K.sash_window(m, w.u, w.sill, width=w.width, height=w.height, lit=False, dress=dress[k], head="stone",
                          head_depth=0.18, sill_stone=(k != "O52"))
        patches(m, [(0.9, 1.6, 0.24, 0.15), (4.1, 6.9, 0.2, 0.14)])
        tie_plate(m, 1.2, 5.25)
        tie_plate(m, 3.6, 7.05)
        tie_plate(m, 6.2, 7.05)
        # roof over this frame: u = 0 north .. D south, y = 0 yard face .. L east (drawn square, slid below). Eaves
        # to the yard: the gutter hangs at 7.6 m, 3.3 m over the landing's balustrade (4.3 m); its one downpipe
        # runs down the north end (level z 11.15), clear of the landing (z 4.8 to 6.0), the stair and the rear range
        rf = K.gable_roof(m, D, L, eaves, ridge, overhang=ov, verge=0.10, ends=("gable", "gable"))
        p = math.radians(rf["pitch_deg"])
        info["pitch_deg"] = round(rf["pitch_deg"], 2)
        e_hi = eaves - ov * math.tan(p) - 0.06 / math.cos(p)
        g = K.gutter(m, -0.10, D + 0.10, e_hi - 0.01, proj=ov - 0.12)
        K.downpipe(m, 0.35, e_hi - 0.02, 0.0, gutter_y=g["outlet_y"])
        gy, tp = g["outlet_y"], math.tan(p)
        moss(m, [(1.4, gy, e_hi - 0.06, 0.35, 0.10, 0.08), (3.3, gy, e_hi - 0.06, 0.20, 0.10, 0.10),
                 (5.6, gy, e_hi - 0.06, 0.45, 0.10, 0.07),
                 (2.2, 0.08, eaves + 0.08 * tp - 0.01, 0.40, 0.16, 0.035),
                 (4.9, 0.12, eaves + 0.12 * tp - 0.01, 0.30, 0.14, 0.03)])
    with K.at(m, K.facade_frame(se, (se[0], nw[1]))):          # east face at the viaduct, drawn square
        K.wall(m, D - 2 * K.WALL_T, eaves, [], "brick", u0=K.WALL_T)
        g = K.gutter(m, -0.10, D + 0.10, e_hi - 0.01, proj=ov - 0.12)
        K.downpipe(m, 0.45, e_hi - 0.02, 0.0, gutter_y=g["outlet_y"])
    moved = slant(m, start, se[0] - K.WALL_T - 0.01 - piv[0], sw[1] - piv[1])
    info["slanted_vertices"] = moved
    info["untwisted_faces"] = untwist(m, start)
    ch = b["roof"]["chimneys"][0]
    cx, cz = ch["pos"][0], sw[1] + 0.60
    info["notes"].append("roof ridge north-south at x 15.95 (JSON: east-west at z 8.0): the concept image; brick gables "
                         "north and south (plain, no coping)")
    info["notes"].append(f"chimney centre z {cz} (JSON {ch['pos'][1]}): the image puts the stack at the south end of the "
                         "yard slope, against the south gable")
    info["notes"].append("chimney 0.8 x 1.2 m, long side north-south (JSON 0.9 x 0.9): the image's stack shows its "
                         "broad face to the yard, four pots in a row")
    K.chimney(m, cx, cz, eaves - 0.25, ch["top"], width=0.80, depth=1.20, pots=0)
    pots(m, cx, cz, ch["top"], 4, 0.92, r=0.10, h=0.60, heights=(1.0, 1.1, 0.94, 1.04), along="y")
    m.pop()
    return m, info
# ---------------------------------------------------------------- review set (never exported)

def review_set(scene, mats, data):
    """Ground, the other buildings of the JSON as plain prisms to their eaves (the viaduct to its parapet), the van
    V01 and the fire escape's stair and landing (P39, P40) as blocks, so the zone does not float and the yard face can
    be checked against the stair. Blender world = level (x, z) plan, z up."""
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    s = K.new_model("SET_Ground", kind="architecture")
    s.box((-14.0, -11.2, -0.30), (40.0, -3.75, -0.12), "Asphalt")
    s.box((-14.0, -3.75, -0.30), (40.0, -3.60, 0.0), "Granite_Kerb")
    s.box((-14.0, -3.60, -0.30), (40.0, 0.0, 0.0), "Stone_Flag")
    s.box((-14.0, 0.0, -0.30), (40.0, 30.0, -0.005), "Concrete_Slab")
    s.box((-30.0, -16.0, -2.5), (40.0, -11.2, -0.12), "Stone_Flag")
    slots = {"B01": "Stone_Ashlar_Buff", "B02": "Render_Buff", "B03": "Render_Buff", "B05": "Render_White",
             "B15": "Brick_RedBrown"}
    for nb in data["buildings"]:
        if nb["id"] not in ("B01", "B02", "B03", "B04", "B05", "B06", "B07", "B15"):
            continue
        fp = [tuple(p) for p in nb["footprint"]]
        if nb["id"] == "B15":       # the viaduct's stretch beside the zone only (its west foot x = 6.22 + 0.2 (z + 60))
            fp = [(6.22 + 0.2 * (z + 60.0) + dx, z) for z, dx in ((-12.0, 0.0), (-12.0, 9.0), (14.0, 9.0), (14.0, 0.0))]
        area = sum(fp[i][0] * fp[(i + 1) % len(fp)][1] - fp[(i + 1) % len(fp)][0] * fp[i][1] for i in range(len(fp)))
        if area < 0:
            fp = fp[::-1]
        top = nb["roof"].get("parapet_top", nb["eaves"]) if nb["id"] == "B15" else nb["eaves"]
        SH.plate(s, fp, 0.0, top, slots.get(nb["id"], "Brick_RedBrown"))
    s.box((9.5, -5.64, 0.25), (14.5, -3.67, 1.97), "Timber_Painted_Light", bevel=0.08)           # V01 van block
    s.box((9.1, 4.8, 3.10), (12.8, 6.0, 3.20), "Cast_Iron_Black")                               # P40 landing
    s.bar((12.35, 1.0, 0.0), (12.35, 4.8, 3.2), 0.80, 0.06, "Cast_Iron_Black")                  # P39 stair
    obj = K.realize(s, coll, mats)
    obj.location = (0.0, 0.0, 0.0)
    return coll


def concept_camera(scene, cam_json, res_x):
    """The concept image's camera (docs/level/L1_block.json camera) in Blender, as Batch20_L1_Kit/build.py."""
    yaw, pitch = math.radians(cam_json["yaw_deg"]), math.radians(cam_json["pitch_deg"])
    sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)
    f = Vector((sy * cp, cy * cp, -sp))
    r = Vector((cy, -sy, 0.0))
    u = r.cross(f)
    cam = bpy.data.objects.get("ConceptCam")
    if cam is None:
        cam = bpy.data.objects.new("ConceptCam", bpy.data.cameras.new("ConceptCam"))
        scene.collection.objects.link(cam)
    rot = Matrix(((r.x, u.x, -f.x), (r.y, u.y, -f.y), (r.z, u.z, -f.z)))
    p = cam_json["pos"]
    cam.matrix_world = Matrix.Translation((p[0], p[2], p[1])) @ rot.to_4x4()
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = 2 * math.atan(cam_json["height"] / 2 / cam_json["focal_px"])
    cam.data.clip_start, cam.data.clip_end = 1.0, 2000.0
    scene.camera = cam
    scene.render.resolution_x = res_x
    scene.render.resolution_y = round(res_x * cam_json["height"] / cam_json["width"])
    return cam


def lighting(scene, key):
    for o in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)
    coll = scene.collection
    if key == "day":
        R.world(scene, "#B4B8BE", 1.6)
        sun = R.light(scene, coll, "Sun", "SUN", (0, 0, 30), power=0.9, colour="#F2E8DE", angle=25)
        sun.rotation_euler = (math.radians(62), 0.0, math.radians(-110))
        scene.view_settings.exposure = 0.3
    else:
        R.world(scene, "#1A2233", 0.12)
        scene.view_settings.exposure = 2.6
        # review stand-ins for lights other zones own: a street lamp near the van, the underpass lights
        R.light(scene, coll, "StreetLamp", "POINT", (8.0, -3.4, 4.1), power=180.0, colour="#FFC98A", radius=0.1)
        R.light(scene, coll, "Underpass", "POINT", (18.5, -6.0, 3.8), power=60.0, colour="#E8F0FF", radius=0.1)
    return key


def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def _save(px, out):
    h, w = px.shape[:2]
    img = bpy.data.images.new("out", w, h, alpha=False)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = out
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return out


def crop_ref(out):
    x, y, w, h = CROP
    px = _pixels(REF)
    H = px.shape[0]
    return _save(px[H - (y + h):H - y, x:x + w, :].copy(), out)


def side_by_side(left, right, out):
    import numpy as np
    a, b = _pixels(left), _pixels(right)
    h = max(a.shape[0], b.shape[0])
    canvas = np.ones((h, a.shape[1] + b.shape[1] + 8, 4), dtype=np.float32)
    canvas[h - a.shape[0]:, :a.shape[1]] = a
    canvas[h - b.shape[0]:, a.shape[1] + 8:] = b
    return _save(canvas, out)


def render_crop(scene, cam_json, path, log):
    concept_camera(scene, cam_json, cam_json["width"])
    x, y, w, h = CROP
    W, H = cam_json["width"], cam_json["height"]
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x / W, (x + w) / W
    scene.render.border_min_y, scene.render.border_max_y = 1 - (y + h) / H, 1 - y / H
    st = R.render(scene, path, log)
    scene.render.use_border = False
    scene.render.use_crop_to_border = False
    return st


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 32
    no_render = "--no-render" in argv
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    log(f"start {' '.join(argv)}")
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    mats = MAT.build_l1()
    data, bs, ops = load()
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    instances, metrics, total = [], {}, 0
    for bid, fn, name in (("B13", build_b13, N13), ("B14", build_b14, N14)):
        m, info = fn(bs[bid], ops)
        obj = K.realize(m, coll, mats)
        fbx = E.export_fbx(m, export_dir)
        piv = info["pivot_level"]
        met = E.metrics(m, fbx, REPO)
        met["info"] = info
        metrics[name] = met
        total += met["triangles"]
        log(f"{name}: {met['triangles']} tris of {met['budget']}, slots {met['material_slots']}, open edges "
            f"{met['open_edges']}, size {met['bounds_unity']['size']}, info {info}")
        lit = ["Emit_Window_Warm (O51, first floor, behind a blind)"] if bid == "B13" else []
        instances.append({"model": name, "id": bid, "position": piv, "yaw": 0.0, "scale": 1.0, "solid": True,
                          "lit": lit, "openings": sorted(info["openings"])})
        obj.location = (piv[0], piv[2], 0.0)
    log(f"zone total {total} triangles (limit 60000)")
    placement = {"batch": BATCH, "units": "metres, level (Unity) axes: x east, y up, z north; yaw about +y",
                 "boundary": "X07: the facades of both models are its collider (solid)",
                 "instances": instances}
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(placement, fh, indent=2)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump({"zone_triangles": total, "models": metrics}, fh, indent=2)
    if no_render:
        log("done (no render)")
        return
    review_set(scene, mats, data)
    R.setup_cycles(scene, samples=samples, res=(1280, 724))
    cam_json = data["camera"]
    ref = crop_ref(os.path.join(out, "ref_crop.png"))
    ref_full = os.path.join(REPO, "Builds", "art-review", BATCH, "ref", "ref_full.jpg")
    for key in ("day", "night"):
        lighting(scene, key)
        MAT.set_l1_emission(mats, key, scale=0.0 if key == "day" else 0.5)
        p = os.path.join(out, f"concept_crop_{key}.png")
        render_crop(scene, cam_json, p, log)
        side_by_side(p, ref, os.path.join(out, f"sbs_concept_{key}.png"))
        if key == "day":
            concept_camera(scene, cam_json, 1280)
            pf = os.path.join(out, "concept_full_day.png")
            R.render(scene, pf, log)
            if os.path.exists(ref_full):
                side_by_side(pf, ref_full, os.path.join(out, "sbs_concept_full_day.png"))
        for name, (eye, tgt) in EYES.items():
            if key == "night" and name not in ("eye_nightstart", "eye_nightstart_wall", "eye_van"):
                continue
            R.camera(scene, "EyeCam", (eye[0], eye[2], eye[1]), (tgt[0], tgt[2], tgt[1]), fov=R.PLAYER_FOV)
            scene.render.resolution_x, scene.render.resolution_y = 1280, 720
            R.render(scene, os.path.join(out, f"{name}_{key}.png"), log)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, BATCH + ".blend"))
    log("done")


if __name__ == "__main__":
    main()