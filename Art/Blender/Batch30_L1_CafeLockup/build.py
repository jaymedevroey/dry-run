"""Batch 30, L1 zone: the cafe (B05) and the lock-up shop (B04) on Canal Side, with their openings O11 to O20 and the
cafe terrace P14 to P30 (three tables, ten bistro chairs, three planters, the awning). Buildings from the L1 kit
(drylib/kit_l1.py); pieces the kit lacks (mono-pitch slope, fascia runs over doors, shop interiors, terrace furniture,
awning) are drawn here. Rendered by day and night from the concept image's camera beside the reference crop and from
the zone's eye points.

    blender.exe --background --factory-startup --python Art/Blender/Batch30_L1_CafeLockup/build.py -- --round 1
    options: --no-render, --samples N, --only-concept
Output: Art/Export/Batch30_L1_CafeLockup/SM_L1_CafeLockup_*.fbx and placement.json; review renders in
Builds/art-review/Batch30_L1_CafeLockup/round<N>/.
"""

import json
import math
import os
import random
import sys
import time
from contextlib import contextmanager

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

BATCH = "Batch30_L1_CafeLockup"
ZONE = "CafeLockup"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
REF = os.path.join(REPO, "docs", "reference", "tutorial-surroundings", "concept_01.png")
CROP = (560, 300, 600, 760)             # x, y, w, h in concept_01 pixels: the cafe, the lock-up shop, the terrace

DARK, LIGHT, IRON, GLASS, GLOW, LAMP = (K.DARK, K.LIGHT, K.IRON, K.GLASS, K.GLOW, "Emit_Lamp_Warm")
WOOD = "Wood_Veneer"

# New slots of this zone only (BRIEF 5): albedo sampled by eye from concept_01 and lifted like the kit's.
ZONE_SLOTS = {
    "Fabric_Canvas_Taupe": dict(albedo="#8A7E70", metallic=0.0, smooth=0.30, kind="fabric",
                                unity="M_Fabric_Canvas_Taupe (new: acrylic awning canvas, taupe, wet: a touch glossier than dry cloth)"),
    "Rattan_Woven":        dict(albedo="#A8885E", metallic=0.0, smooth=0.32, kind="fabric",
                                unity="M_Rattan_Woven (new: rattan cane and woven seat of the bistro chairs, honey tan)"),
    "Zinc_Weathered":      dict(albedo="#5C6062", metallic=0.0, smooth=0.35, kind="plain",
                                unity="M_Zinc_Weathered (new: dark patinated zinc of the planter troughs; dielectric, the patina is the surface)"),
}


def load():
    with open(BLOCK, encoding="utf-8") as fh:
        data = json.load(fh)
    b = {x["id"]: x for x in data["buildings"]}
    ops = {o["id"]: o for o in data["openings"] if o.get("building") in ("B04", "B05")}
    props = {p["id"]: p for p in data["props"]}
    return data, b, ops, props


@contextmanager
def no_room():
    """The kit's shopfront draws a flat 0.9 m room panel; these shops get a real interior instead (built below)."""
    keep = K._room
    K._room = lambda *a, **k: None
    try:
        yield
    finally:
        K._room = keep


def centroid(fp):
    return (sum(p[0] for p in fp) / len(fp), sum(p[1] for p in fp) / len(fp))


def vlen(a, b):
    return (Vector(b) - Vector(a)).length


def eaves_line(eaves, overhang=0.18, pitch=0.0, t=0.06):
    """Top of the slates' underside at the eaves edge (the gutter hangs just under it), as kit B06."""
    return eaves - overhang * math.tan(pitch) - t / math.cos(pitch)


def solid_grid(m, P, off, slot, core=True):
    """A thin solid from a grid of face points P[i][j] (Vectors): the other face is P + off (the sheet's thickness);
    four side strips close it. Normals are set outward by direction checks."""
    ni, nj = len(P), len(P[0])
    off = Vector(off)
    top = [[m._vert(P[i][j], core) for j in range(nj)] for i in range(ni)]
    bot = [[m._vert(P[i][j] + off, core) for j in range(nj)] for i in range(ni)]
    sl = m.slot(slot)
    cen = sum((P[i][j] for i in range(ni) for j in range(nj)), Vector()) / (ni * nj)

    def face(vs, want):
        f = m.bm.faces.new(vs)
        f.material_index = sl
        f.normal_update()
        if f.normal.dot(want) < 0:
            f.normal_flip()

    for i in range(ni - 1):
        for j in range(nj - 1):
            face((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]), -off)
            face((bot[i][j], bot[i + 1][j], bot[i + 1][j + 1], bot[i][j + 1]), off)
    for i in range(ni - 1):
        for j in (0, nj - 1):
            mid = (P[i][j] + P[i + 1][j]) / 2
            face((top[i][j], top[i + 1][j], bot[i + 1][j], bot[i][j]), mid - cen)
    for j in range(nj - 1):
        for i in (0, ni - 1):
            mid = (P[i][j] + P[i][j + 1]) / 2
            face((top[i][j], top[i][j + 1], bot[i][j + 1], bot[i][j]), mid - cen)
    m.parts += 1


def smooth_path(pts, k):
    """Catmull-Rom through pts with k segments per span (bent cane)."""
    P = [Vector(p) for p in pts]
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for s in range(k):
            t = s / k
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    out.append(P[-1])
    return [tuple(v) for v in out]


def loop_tube(m, pts, r, slot, segs=6):
    """A closed tube along a closed polyline (rattan rims, stretchers)."""
    path = list(pts) + [pts[0], pts[1]]
    SH.sweep(m, path, SH.circle(r, segs), slot, caps=(True, True))


# ---------------------------------------------------------------- pieces the kit lacks

def pilaster(m, x0, pw, head, top, slot=DARK):
    """A shopfront pilaster with base and console, as the kit shopfront draws them (for runs over doors)."""
    m.box((x0, -0.10, 0.0), (x0 + pw, 0.02, top), slot, bevel=0.005)
    m.box((x0 - 0.02, -0.13, 0.0), (x0 + pw + 0.02, 0.02, 0.25), slot, bevel=0.005)
    m.box((x0 + 0.03, -0.20, head - 0.05), (x0 + pw - 0.03, -0.09, top + 0.02), slot, bevel=0.005)


def fascia_run(m, f0, f1, c0, c1, head, fascia=0.50, cornice_h=0.20, slot=DARK):
    """A fascia board f0..f1 and its cornice c0..c1 at the kit shopfront's section, continuing it over a door."""
    top = head + fascia
    m.box((f0, -0.12, head), (f1, 0.02, top), slot, bevel=0.005)
    m.box((c0, -0.26, top), (c1, 0.02, top + cornice_h * 0.5), slot, bevel=0.006)
    m.box((c0, -0.32, top + cornice_h * 0.5), (c1, 0.02, top + cornice_h), slot, bevel=0.006)
    m.box((c0, -0.32, top + cornice_h), (c1, 0.02, top + cornice_h + 0.012), "Lead_Sheet")


def mono_roof(m, length, run, eaves_z, top_z, overhang=0.18, verge=(0.05, 0.0), t=0.06):
    """A mono-pitch slate slope over u = 0..length from the front wall face (y = 0, slate top at eaves_z) to y = run
    (top_z), `overhang` past the front, `verge` past each end; a lead flashing strip along its top edge, where it
    runs into the roof behind. Returns the pitch (radians)."""
    p = math.atan2(top_z - eaves_z, run)
    tp, cp = math.tan(p), math.cos(p)
    e_hi = eaves_z - overhang * tp
    tv = t / cp
    outline = [(-overhang, e_hi - tv), (run, top_z - tv), (run, top_z), (-overhang, e_hi)]
    x0, x1 = -verge[0], length + verge[1]
    SH.plate(m, outline, 0.0, x1 - x0, K.SLATE, at=K._yz_frame(x0))
    m.box((x0, -overhang, e_hi - tv - 0.03), (x1, 0.0, e_hi - tv), DARK)                     # soffit
    m.bar((x0, run - 0.16, top_z - 0.16 * tp + 0.004), (x1, run - 0.16, top_z - 0.16 * tp + 0.004), 0.30, 0.012,
          "Lead_Sheet", up=(0, -math.sin(p), math.cos(p)))
    return p

# ---------------------------------------------------------------- interiors (seen through the shop glass)

def pendant(m, u, y, z_ceil, z_low):
    m.cyl((u, y, z_low + 0.16), (u, y, z_ceil), 0.006, IRON, segs=6)
    SH.lathe(m, [(0.0, z_low + 0.06), (0.15, z_low), (0.17, z_low + 0.01), (0.16, z_low + 0.04),
                 (0.05, z_low + 0.17), (0.04, z_low + 0.20), (0.0, z_low + 0.20)], IRON, segs=12,
             at=Matrix.Translation((u, y, 0.0)))
    SH.lathe(m, [(0.0, z_low - 0.02), (0.05, z_low + 0.02), (0.05, z_low + 0.08), (0.0, z_low + 0.12)], LAMP, segs=10,
             at=Matrix.Translation((u, y, 0.0)))


def cafe_table(m, u, y, r=0.30, h=0.74):
    SH.lathe(m, SH.chamfered_cyl(r, h - 0.03, h, 0.006), WOOD, segs=20, at=Matrix.Translation((u, y, 0.0)))
    SH.lathe(m, [(0.0, 0.0), (0.20, 0.0), (0.20, 0.02), (0.05, 0.06), (0.03, 0.09), (0.03, h - 0.04),
                 (0.06, h - 0.03), (0.0, h - 0.03)], IRON, segs=10, at=Matrix.Translation((u, y, 0.0)))


def cafe_chair(m, u, y, facing):
    """A plain dark bentwood-style chair as a silhouette behind the glass: seat, four legs, back."""
    c, s = math.cos(facing), math.sin(facing)
    mat = Matrix(((c, -s, 0, u), (s, c, 0, y), (0, 0, 1, 0), (0, 0, 0, 1)))
    with K.at(m, mat):
        m.box((-0.20, -0.20, 0.43), (0.20, 0.20, 0.47), WOOD, bevel=0.01)
        for x in (-0.17, 0.15):
            for yy in (-0.17, 0.15):
                m.box((x, yy, 0.0), (x + 0.025, yy + 0.025, 0.43), DARK)
        m.box((-0.18, -0.20, 0.47), (-0.15, -0.17, 0.88), DARK)
        m.box((0.15, -0.20, 0.47), (0.18, -0.17, 0.88), DARK)
        m.box((-0.18, -0.205, 0.70), (0.18, -0.175, 0.86), WOOD, bevel=0.008)


def room_shell(m, u0, u1, y0, y1, z_ceil, wall=GLOW, floor=WOOD):
    """Floor, back wall, side walls and ceiling of a shallow shop interior. The walls and ceiling are the lit room
    (Emit_Window_Warm): in Unity only the emitter glows, so the furniture stands dark against a warm room."""
    m.box((u0, y0, -0.02), (u1, y1, 0.05), floor, core=False)
    m.box((u0, y1, 0.05), (u1, y1 + 0.03, z_ceil), wall, core=False)
    m.box((u0, y0, 0.05), (u0 + 0.03, y1, z_ceil), wall, core=False)
    m.box((u1 - 0.03, y0, 0.05), (u1, y1, z_ceil), wall, core=False)
    m.box((u0, y0, z_ceil), (u1, y1 + 0.03, z_ceil + 0.03), wall, core=False)


def cafe_interior(m, u0, u1, y0, y1, z_ceil, rng):
    """Behind the cafe glass: counter and back shelves at the north end (by the door), tables laid along the window,
    a menu board, pendant lamps over the window tables (their bulbs are Emit_Lamp_Warm)."""
    room_shell(m, u0, u1, y0, y1, z_ceil)
    m.box((u0 + 0.03, y1 - 0.025, 0.05), (u1 - 0.03, y1, 1.05), DARK, core=False)          # panelled dado
    m.box((u0 + 0.03, y1 - 0.045, 1.02), (u1 - 0.03, y1, 1.07), WOOD, core=False)
    # counter with a timber top, a coffee machine and a cake dome
    cu0, cu1, cy0, cy1 = u0 + 0.55, u0 + 3.0, y1 - 1.05, y1 - 0.50
    m.box((cu0, cy0, 0.05), (cu1, cy1, 1.02), DARK, bevel=0.006)
    m.box((cu0 - 0.03, cy0 - 0.04, 1.02), (cu1 + 0.03, cy1 + 0.02, 1.06), WOOD, bevel=0.004)
    for k in range(4):                                   # panelled counter front
        a = cu0 + 0.08 + k * (cu1 - cu0 - 0.08) / 4
        m.box((a, cy0 - 0.015, 0.18), (a + (cu1 - cu0 - 0.08) / 4 - 0.08, cy0 + 0.01, 0.90), DARK, bevel=0.004)
    m.box((cu1 - 0.75, cy0 + 0.08, 1.06), (cu1 - 0.20, cy1 - 0.05, 1.50), "Stainless_Brushed", bevel=0.01)
    SH.lathe(m, [(0.0, 1.06), (0.17, 1.06), (0.17, 1.08), (0.15, 1.10), (0.15, 1.22), (0.10, 1.32), (0.0, 1.35)],
             GLASS, segs=14, at=Matrix.Translation((cu0 + 0.45, (cy0 + cy1) / 2, 0.0)))
    # back shelves with jars and cups
    for z in (1.40, 1.75, 2.10):
        m.box((cu0, y1 - 0.28, z - 0.03), (cu1, y1, z), WOOD, core=False)
        x = cu0 + 0.08
        while x < cu1 - 0.12:
            h = rng.uniform(0.10, 0.24)
            r = rng.uniform(0.035, 0.06)
            slot = rng.choice(("Clay_Pot", GLASS, "Plastic_White", GLASS))
            SH.lathe(m, [(0.0, z), (r, z), (r, z + h), (0.0, z + h)], slot, segs=8,
                     at=Matrix.Translation((x + r, y1 - 0.14, 0.0)), core=False)
            x += 2 * r + rng.uniform(0.03, 0.12)
    # menu board on the back wall over the seating
    m.box((cu1 + 0.9, y1 - 0.04, 1.30), (cu1 + 2.6, y1, 2.25), DARK, bevel=0.01, core=False)
    m.box((cu1 + 0.96, y1 - 0.05, 1.36), (cu1 + 2.54, y1 - 0.04, 2.19), "Plastic_Dark", core=False)
    # tables along the window and two at the back, chairs, pendants over the window tables
    span = u1 - u0
    front = [(u0 + span * f, y0 + 0.75 + (0.15 if i % 2 else 0.0)) for i, f in enumerate((0.42, 0.58, 0.74, 0.90))]
    back = [(u0 + span * 0.55, y1 - 0.85), (u0 + span * 0.80, y1 - 0.80)]
    for (u, y) in front + back:
        cafe_table(m, u, y)
        cafe_chair(m, u - 0.48, y + 0.05, math.radians(-90))
        cafe_chair(m, u + 0.48, y - 0.05, math.radians(90))
    for (u, y) in front:
        pendant(m, u, y, z_ceil, 2.05)
    for (u, y) in back:
        pendant(m, u, y, z_ceil, 2.15)


def lockup_interior(m, u0, u1, y0, y1, z_ceil, rng):
    """Behind the lock-up shop's window: two low tables of goods (boxes, jars, a lamp), a shelf on the back wall."""
    room_shell(m, u0, u1, y0, y1, z_ceil)
    for a, b in ((u0 + 0.25, u0 + 1.15), (u0 + 1.30, u0 + 2.10)):
        m.box((a, y0 + 0.35, 0.48), (b, y0 + 0.95, 0.53), WOOD, bevel=0.005)
        for x in (a + 0.03, b - 0.07):
            for y in (y0 + 0.38, y0 + 0.88):
                m.box((x, y, 0.05), (x + 0.04, y + 0.04, 0.48), DARK)
        x = a + 0.05
        while x < b - 0.12:
            w = rng.uniform(0.10, 0.22)
            if rng.random() < 0.5:
                m.box((x, y0 + 0.45 + rng.uniform(0, 0.15), 0.53), (x + w, y0 + 0.62 + rng.uniform(0, 0.2),
                      0.53 + rng.uniform(0.06, 0.20)), rng.choice(("Boarding_Ply", "Clay_Pot", "Fabric_Felt")),
                      bevel=0.004)
            else:
                r = w / 2.5
                SH.lathe(m, [(0.0, 0.53), (r, 0.53), (r * 0.8, 0.53 + w), (r * 0.4, 0.53 + w * 1.3), (0.0, 0.53 + w * 1.3)],
                         rng.choice(("Clay_Pot", GLASS)), segs=10, at=Matrix.Translation((x + r, y0 + 0.70, 0.0)))
            x += w + rng.uniform(0.04, 0.10)
    # a table lamp: dark stem and a glowing shade
    SH.lathe(m, [(0.0, 0.53), (0.08, 0.53), (0.02, 0.56), (0.015, 0.85), (0.0, 0.85)], DARK, segs=10,
             at=Matrix.Translation((u0 + 1.95, y0 + 0.75, 0.0)))
    SH.lathe(m, [(0.0, 0.80), (0.14, 0.80), (0.09, 1.00), (0.0, 1.00)], LAMP, segs=12,
             at=Matrix.Translation((u0 + 1.95, y0 + 0.75, 0.0)))
    for z in (1.5, 1.9):
        m.box((u0 + 0.1, y1 - 0.25, z - 0.03), (u1 - 0.1, y1, z), WOOD, core=False)
        x = u0 + 0.15
        while x < u1 - 0.3:
            w = rng.uniform(0.12, 0.25)
            m.box((x, y1 - 0.22, z), (x + w, y1 - 0.04, z + rng.uniform(0.10, 0.30)),
                  rng.choice(("Boarding_Ply", "Fabric_Felt", "Clay_Pot")), core=False)
            x += w + rng.uniform(0.04, 0.15)

# ---------------------------------------------------------------- B04, the lock-up shop

# Chimney tops as the concept image draws them (JSON 8.4 and 8.2): the image's stacks stand about 0.5 to 1 m
# above the slates, the JSON tops would put them 30 to 40 px higher in the concept view.
CHIMNEY_TOP = {"B04": 7.75, "B05": 7.75}
# The image shows no cafe stack at the JSON place (1.2, 8.6); moved along the ridge to its south end, where the lock-up
# shop's stack hides it from the concept camera (the stack at the north end of the cafe ridge is B06's).
CAFE_CHIMNEY = (0.98, 6.75)
GF = 3.30           # top of the shopfront cornices: the dark timber ground storey of both fronts


def record(info, o):
    for k, v in o.items():
        info["openings"][k] = {"u": round(v.u, 3), "width": v.width, "sill": v.sill, "head": v.head}


def build_b04(b, ops, rng):
    """Lock-up shop: a 3.8 m brick front over a dark timber shopfront (four-pane window lit, part-glazed door), two
    sashes, a slate mono-pitch slope (the west slope of the corner roof) with a dormer, chimney at the cafe end."""
    fp = [tuple(p) for p in b["footprint"]]           # SW front, NW front, NE back, SE back
    sw, nw, ne, se = fp
    piv = centroid(fp)
    eaves, top = b["eaves"], b["ridge"]
    m = K.new_model(f"SM_L1_{ZONE}_LockupShop", role="L1 B04 lock-up shop: brick front, dark shopfront, dormer")
    m.front = Vector((-1.0, 0.0, 0.0))
    info = {"pivot_level": [round(piv[0], 4), 0.0, round(piv[1], 4)], "openings": {}}
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    a, c = nw, sw                                       # seen from Canal Side the north end is on the left
    flen, run = vlen(a, c), vlen(nw, ne)
    o = {k: K.opening_from_json(v, a, c) for k, v in ops.items() if v["building"] == "B04"}
    record(info, o)
    win, door = o["O12"], o["O11"]
    pw = 0.16                                           # slim pilasters: the door stands 0.2 m from the window
    door_op = K.Opening(door.u, door.width, 0.0, 2.6)    # leaf to the JSON head 2.1, a transom light up to the fascia
    with K.at(m, K.facade_frame(a, c)):
        K.wall(m, flen, GF, [win, door_op], DARK)
        K.wall(m, flen, eaves - GF, [o["O13"], o["O14"]], "brick", z0=GF)
        with no_room():
            K.shopfront(m, win.u, win.width, win.sill, win.head, fascia=0.50, pilaster=pw, mullions=3,
                        transom=0.40, lit=True)
        K.door_shop(m, door.u, door.width, 2.6, transom=0.5)
        fascia_run(m, win.u1 + pw, door.u1 + 0.02, win.u1 + pw + 0.08, door.u1 + 0.06, win.head)
        for k in ("O13", "O14"):
            w = o[k]
            K.sash_window(m, w.u, w.sill, width=w.width, height=w.height, lit=False, dress=("blind", 0.4),
                          head="stone")
        p = mono_roof(m, flen, run, eaves, top, overhang=0.18, verge=(0.05, 0.0))
        info["pitch_deg"] = round(math.degrees(p), 2)
        e_hi = eaves_line(eaves, 0.18, p)
        g = K.gutter(m, -0.05, flen, e_hi - 0.01, proj=0.06)
        K.downpipe(m, flen - 0.06, e_hi - 0.02, 0.0, gutter_y=g["outlet_y"])
        # dormer O15: its face set back so the casement sill sits at the JSON 6.3 m
        d = o["O15"]
        sb = (d.sill - 0.03 - eaves) / math.sin(p)
        dw = 1.10
        uc = d.u + d.width / 2
        K.dormer(m, uc - dw / 2, 2 * run, eaves, top, width=dw, height=1.20, setback=sb, lit=False,
                 dress=("blind", 0.5))
        info["dormer_setback"] = round(sb, 3)
        # the north side above the cafe's lower roof: brick up to the slates
        tv = 0.06 / math.cos(p)
        out = [(K.WALL_T, 4.9), (run, 4.9), (run, top - tv - 0.005), (K.WALL_T, eaves + K.WALL_T * math.tan(p) - tv - 0.005)]
        SH.plate(m, out, 0.0, 0.25, "Brick_RedBrown", at=K._yz_frame(0.0))
        lockup_interior(m, 0.30, flen - 0.10, K.WALL_T, run - 0.33, 3.0, rng)
    ch = b["roof"]["chimneys"][0]
    K.chimney(m, ch["pos"][0], ch["pos"][1], eaves - 0.2, CHIMNEY_TOP["B04"], width=ch["size"][0], depth=ch["size"][2],
              pots=ch["pots"])
    m.pop()
    return m, info


# ---------------------------------------------------------------- B05, the cafe

CAFE_NAME = "TOWPATH CAFE"      # invented


def build_b05(b, ops, rng):
    """Cafe: white painted upper floor with three sashes over a dark grey shopfront (five tall lit panes, glazed door,
    one fascia with the cafe's name), a shallow lit interior, slate gable roof with a rooflight and a chimney on the
    ridge; party walls and the plain rendered back with its own gutter."""
    fp = [tuple(p) for p in b["footprint"]]           # SW front, NW front, NE back, SE back
    sw, nw, ne, se = fp
    piv = centroid(fp)
    eaves, ridge = b["eaves"], b["ridge"]
    m = K.new_model(f"SM_L1_{ZONE}_Cafe", role="L1 B05 cafe: rendered upper floor, lit shopfront and interior")
    m.front = Vector((-1.0, 0.0, 0.0))
    info = {"pivot_level": [round(piv[0], 4), 0.0, round(piv[1], 4)], "openings": {}}
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    a, c = nw, sw
    flen = vlen(a, c)
    o = {k: K.opening_from_json(v, a, c) for k, v in ops.items() if v["building"] == "B05"}
    record(info, o)
    glaz, door = o["O16"], o["O17"]
    pw = 0.28
    door_op = K.Opening(door.u, door.width, 0.0, 2.6)
    depth = (vlen(sw, se) + vlen(nw, ne)) / 2
    info["roof_depth"] = round(depth, 3)
    with K.at(m, K.facade_frame(a, c)):
        K.wall(m, flen, GF, [glaz, door_op], DARK)
        K.wall(m, flen, eaves - GF, [o["O18"], o["O19"], o["O20"]], "render_white", z0=GF)
        with no_room():
            K.shopfront(m, glaz.u, glaz.width, glaz.sill, glaz.head, fascia=0.50, pilaster=pw, mullions=4,
                        transom=0.45, lit=True)
        K.door_shop(m, door.u, door.width, 2.6, transom=0.5)
        pilaster(m, 0.10, 0.26, glaz.head, glaz.head + 0.5)
        fascia_run(m, 0.10, glaz.u - pw, 0.03, glaz.u - pw - 0.08, glaz.head)
        uc = glaz.u + glaz.width / 2
        SH.text(m, CAFE_NAME, 0.20, LIGHT, depth=0.012, width=glaz.width - 1.6,
                at=Matrix(((1, 0, 0, uc), (0, 0, -1, -0.12), (0, 1, 0, glaz.head + 0.155), (0, 0, 0, 1))))
        for k, dress in (("O18", "curtain"), ("O19", ("blind", 0.35)), ("O20", "curtain")):
            w = o[k]
            K.sash_window(m, w.u, w.sill, width=w.width, height=w.height, lit=False, dress=dress, head=None)
        rf = K.gable_roof(m, flen, depth, eaves, ridge, overhang=0.18, verge=0.0, ends=("gable", "gable"),
                          wall_material="render_white")
        p = math.radians(rf["pitch_deg"])
        info["pitch_deg"] = round(rf["pitch_deg"], 2)
        e_hi = eaves_line(eaves, 0.18, p)
        g = K.gutter(m, 0.0, flen, e_hi - 0.01, proj=0.06)
        K.downpipe(m, flen - 0.16, e_hi - 0.02, 0.0, gutter_y=g["outlet_y"])
        K.rooflight(m, depth, eaves, ridge, flen * 0.42, 0.85, width=0.60, height=0.85)
        cafe_interior(m, 0.35, flen - 0.35, K.WALL_T, 3.35, 3.0, rng)
    # back (east): left seen from outside is the south corner; the rear range B03 stands against its south 3.6 m
    with K.at(m, K.facade_frame(se, ne)):
        blen = vlen(se, ne)
        back_ops = [K.Opening(4.2, 0.9, 0.0, 2.1), K.Opening(5.8, 0.75, 0.9, 2.1), K.Opening(4.3, 0.75, 3.5, 4.7),
                    K.Opening(6.0, 0.75, 3.5, 4.7)]
        K.wall(m, blen, eaves, back_ops, "render_buff")
        K.door_panelled(m, 4.2, 0.9, 2.1, panels=4, surround=None, knocker=False)
        for w in back_ops[1:]:
            K.sash_window(m, w.u, w.sill, width=w.width, height=w.height, lit=False, dress="curtain", head=None)
        gb = K.gutter(m, 0.0, blen, e_hi - 0.01, proj=0.06)
        K.downpipe(m, blen - 0.25, e_hi - 0.02, 0.0, gutter_y=gb["outlet_y"])
    for a_, b_ in ((sw, se), (ne, nw)):                  # party walls against B04 and the jeweller, and B06
        ln = vlen(a_, b_)
        with K.at(m, K.facade_frame(a_, b_)):
            K.wall(m, ln - 2 * K.WALL_T, eaves, [], "render_white", u0=K.WALL_T)
    ch = b["roof"]["chimneys"][0]
    cx, cz = CAFE_CHIMNEY
    K.chimney(m, cx, cz, ridge - 0.6, CHIMNEY_TOP["B05"], width=ch["size"][0], depth=ch["size"][2],
              pots=ch["pots"])
    m.pop()
    info["party_clip"] = clip_to_jeweller(m, piv, sw, se, eaves, ridge)
    return m, info


# The jeweller's party lines with the cafe (LEVEL_L1 3, 4.1): its north wall on z 6.0 (B04 and B01, the cafe's south
# footprint edge) and B03's west wall on x 3.6 up to z 9.4 (where the rear range ends; the cafe's back is beside it).
JEWELLER_NORTH_Z, B03_WEST_X, B03_NORTH_Z = 6.0, 3.6, 9.4


def clip_to_jeweller(m, piv, sw, se, eaves, ridge):
    """The roof and the gable are drawn square to the front, which is 6.5 degrees off the party line z 6.0: at the back
    the south gable, its verge and its eaves stood up to 0.5 m inside the jeweller, a gable of render with barge boards
    through the office ceiling (walk 01-12). Everything south of the jeweller's north wall and east of B03's west wall
    (below z 9.4) is cut away; the cut through the slates on z 6.0 is closed by the party wall's own upstand, a render
    plate in the plane of the line with the roof's profile, so no section shows above the jeweller's eaves."""
    import bmesh
    bm = m.bm
    oy = JEWELLER_NORTH_Z - piv[1]
    ox = B03_WEST_X - piv[0]
    oz = B03_NORTH_Z - piv[1]
    n0 = len(bm.faces)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0.0, oy, 0.0), plane_no=(0.0, 1.0, 0.0), clear_inner=True)
    for co, no in (((ox, 0.0, 0.0), (1.0, 0.0, 0.0)), ((0.0, oz, 0.0), (0.0, 1.0, 0.0))):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=co, plane_no=no)
    kill = [f for f in bm.faces if f.calc_center_median().x > ox + 1e-5 and f.calc_center_median().y < oz - 1e-5]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    # the party wall's upstand under the slates on z 6.0, 60 mm thick on the cafe's side
    x0, x1 = sw[0] - piv[0], se[0] - piv[0]
    xr = 0.9 - piv[0]                                   # the ridge's south end (JSON B05 roof ridge)
    prof = [(x0, eaves - 0.25), (x1, eaves - 0.25), (x1, eaves), (xr, ridge), (x0, eaves)]
    lo = [m._vert((x, oy, z), True) for x, z in prof]
    hi = [m._vert((x, oy + 0.06, z), True) for x, z in prof]
    slot = m.slot(K.WALL_SLOT["render_white"])
    cap = [bm.faces.new(lo), bm.faces.new(list(reversed(hi)))]
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        cap.append(bm.faces.new((lo[j], lo[i], hi[i], hi[j])))
    for f in cap:
        f.material_index = slot
    bmesh.ops.recalc_face_normals(bm, faces=cap)
    bm.normal_update()
    return {"faces_before": n0, "faces_after": len(bm.faces), "cut_z": JEWELLER_NORTH_Z,
            "cut_x_below_z": [B03_WEST_X, B03_NORTH_Z]}

# ---------------------------------------------------------------- terrace furniture (props, pivot on the base centre)

RATTAN = "Rattan_Woven"


def build_table():
    """Terrace table: round stone top 0.70 m on a cast-iron pedestal and foot, 0.74 m high, a bottle vase with a
    sprig. Front: +z (Unity), yaw from the JSON."""
    m = K.new_model(f"SM_L1_{ZONE}_TerraceTable", role="L1 P14 P18 P23 terrace table", kind="prop")
    SH.lathe(m, SH.chamfered_cyl(0.35, 0.71, 0.74, 0.008), K.STONE, segs=28)
    SH.lathe(m, [(0.0, 0.0), (0.24, 0.0), (0.24, 0.015), (0.20, 0.03), (0.07, 0.07), (0.04, 0.11), (0.032, 0.14),
                 (0.032, 0.62), (0.05, 0.66), (0.12, 0.695), (0.12, 0.71), (0.0, 0.71)], IRON, segs=14)
    at = Matrix.Translation((0.11, 0.07, 0.0))
    SH.lathe(m, [(0.0, 0.74), (0.032, 0.74), (0.034, 0.81), (0.014, 0.865), (0.014, 0.89), (0.0, 0.89)], GLASS,
             segs=10, at=at)
    m.cyl((0.11, 0.07, 0.87), (0.10, 0.06, 0.99), 0.003, "Foliage_Green", segs=4)
    m.cyl((0.11, 0.07, 0.87), (0.13, 0.09, 0.96), 0.003, "Foliage_Green", segs=4)
    for q in ((0.10, 0.06, 0.985), (0.13, 0.09, 0.955), (0.095, 0.07, 0.95)):
        m.box((q[0] - 0.012, q[1] - 0.004, q[2] - 0.02), (q[0] + 0.012, q[1] + 0.004, q[2] + 0.01), "Foliage_Green")
    return m


def build_chair():
    """Rattan bistro chair: bent cane legs, seat rim and stretcher ring, woven seat, cane hoop back with a woven
    panel; 0.50 x 0.85 m. Its front (the sitter's knees) is +z in Unity (Blender +y)."""
    m = K.new_model(f"SM_L1_{ZONE}_BistroChair", role="L1 P15 to P26 terrace chairs", kind="prop")
    zs = 0.45
    seat = SH.rounded_rect(0.42, 0.40, 0.09, seg=3, cy=0.01)
    SH.plate(m, SH.rounded_rect(0.40, 0.38, 0.08, seg=3, cy=0.01), zs - 0.025, zs + 0.005, RATTAN)
    loop_tube(m, [(x, y, zs) for x, y in seat], 0.017, RATTAN)
    tops = [(-0.18, 0.17), (0.18, 0.17), (0.17, -0.15), (-0.17, -0.15)]
    feet = [(-0.215, 0.215), (0.215, 0.215), (0.205, -0.205), (-0.205, -0.205)]
    for (tx, ty), (fx, fy) in zip(tops, feet):
        m.cyl((fx, fy, 0.0), (tx, ty, zs - 0.01), 0.015, RATTAN, segs=8)
    ring = []
    k = (zs - 0.18) / zs
    for (tx, ty), (fx, fy) in zip(tops, feet):
        ring.append((fx + (tx - fx) * (1 - k), fy + (ty - fy) * (1 - k), 0.18))
    loop_tube(m, ring, 0.010, RATTAN)
    hoop = [(-0.17, -0.15, zs), (-0.19, -0.19, 0.60), (-0.18, -0.225, 0.74), (-0.12, -0.245, 0.82),
            (0.0, -0.25, 0.85), (0.12, -0.245, 0.82), (0.18, -0.225, 0.74), (0.19, -0.19, 0.60), (0.17, -0.15, zs)]
    SH.sweep(m, smooth_path(hoop, 4), SH.circle(0.017, 8), RATTAN, up=(0, 1, 0))
    P = []
    for i in range(7):
        x = -0.15 + 0.30 * i / 6
        row = []
        for z in (0.56, 0.67, 0.78):
            y = -0.205 - 0.025 * (1 - (x / 0.16) ** 2) - (z - 0.56) * 0.18
            row.append(Vector((x, y, z)))
        P.append(row)
    solid_grid(m, P, (0.0, -0.012, 0.0), RATTAN)
    return m


def build_planter(rng):
    """Planter module 1.2 m: dark zinc trough 0.50 x 0.55 m with a rolled rim and feet, clipped box hedging to
    0.95 m. Instanced on P27 to P29 with its length (Unity z) scaled to the JSON length."""
    m = K.new_model(f"SM_L1_{ZONE}_Planter", role="L1 P27 P28 P29 terrace planters", kind="prop")
    L, W, H = 1.2, 0.5, 0.55
    m.box((-W / 2 + 0.01, -L / 2 + 0.01, 0.03), (W / 2 - 0.01, L / 2 - 0.01, H - 0.035), "Zinc_Weathered", bevel=0.004)
    m.box((-W / 2, -L / 2, H - 0.045), (W / 2, L / 2, H), "Zinc_Weathered", bevel=0.006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((sx * 0.19 - 0.035, sy * 0.54 - 0.035, 0.0), (sx * 0.19 + 0.035, sy * 0.54 + 0.035, 0.03),
                  "Zinc_Weathered")
    m.box((-W / 2 + 0.02, -L / 2 + 0.02, H - 0.03), (W / 2 - 0.02, L / 2 - 0.02, H - 0.012), "Bark")   # soil
    m.box((-0.205, -0.555, H - 0.03), (0.205, 0.555, 0.84), "Foliage_Green", bevel=0.07, seg=2)
    for i in range(14):
        y = -0.50 + 1.00 * i / 13 + rng.uniform(-0.03, 0.03)
        sx, sy, sz = rng.uniform(0.09, 0.15), rng.uniform(0.12, 0.20), rng.uniform(0.12, 0.20)
        x = rng.choice((-1, 1)) * rng.uniform(0.04, 0.10)
        z = 0.95 - sz / 2 - rng.uniform(0.0, 0.03)
        m.box((x - sx, max(-0.59, y - sy / 2), z - sz / 2), (x + sx, min(0.59, y + sy / 2), z + sz / 2),
              "Foliage_Green", bevel=0.05, seg=2)
    return m


# ---------------------------------------------------------------- the awning (P30)

def build_awning(length, z_mount, proj=1.95, back=0.21):
    """Folding-arm awning over the cafe window: a cassette on the fascia cornice, the canvas sagging a little between
    the roller and the front bar, a scalloped valance down to 2.10 m, two folding arms. Local frame: Blender +y along
    the facade (north), -x out from the wall face (x = 0), z up; the pivot is on the wall face at the ground."""
    m = K.new_model(f"SM_L1_{ZONE}_Awning", role="L1 P30 cafe awning", kind="prop")
    half = length / 2
    zr, zf = z_mount + 0.10, 2.36                      # roller and front bar heights
    # cassette under the shopfront cornice, clear of the pilaster consoles, on three brackets to the fascia
    m.box((-back - 0.20, -half, z_mount), (-back, half, z_mount + 0.17), IRON, bevel=0.01)
    for s in (-1, 1):
        m.box((-back - 0.215, s * half - (0.02 if s > 0 else 0.0), z_mount - 0.01),
              (-back + 0.005, s * half + (0.0 if s > 0 else 0.02), z_mount + 0.175), IRON)
    for s in (-0.5, 0.0, 0.5):
        m.box((-back - 0.002, s * half - 0.05, z_mount + 0.02), (-0.118, s * half + 0.05, z_mount + 0.15), IRON)
    # canvas: a grid from the roller (o 0.38) to the front bar (o proj), sagging between them and between the arms
    no, ns = 8, 17
    P = []
    for i in range(ns):
        s = -half + 0.01 + (length - 0.02) * i / (ns - 1)
        row = []
        for j in range(no):
            t = j / (no - 1)
            o = back + 0.17 + (proj - back - 0.17) * t
            lat = 0.5 + 0.5 * math.cos(math.pi * s / (half * 0.98))     # most sag mid-way between the arms
            sag = math.sin(math.pi * t) * (0.035 + 0.035 * lat)
            row.append(Vector((-o, s, zr + (zf + 0.05 - zr) * t - sag)))
        P.append(row)
    solid_grid(m, P, (0.0, 0.0, -0.006), "Fabric_Canvas_Taupe")
    # front bar
    m.box((-proj - 0.06, -half, zf - 0.07), (-proj + 0.04, half, zf + 0.05), IRON, bevel=0.008)
    # valance: scalloped bottom edge, hanging from the bar's face to 2.10 m
    xo = -proj - 0.062
    outline = [(-half, zf + 0.04)]
    sc = 0.30
    n = int(length / sc)
    w = length / n
    outline.append((-half, 2.14))
    for k in range(n):
        s0 = -half + k * w
        for q in range(1, 7):
            a = math.pi * q / 6
            outline.append((s0 + w * q / 6, 2.14 - 0.04 * math.sin(a)))
    outline += [(half, zf + 0.04)]
    SH.plate(m, outline, -0.005, 0.0, "Fabric_Canvas_Taupe",
             at=Matrix(((0, 0, 1, xo), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    # two folding arms under the canvas: shoulder on the cassette, elbow, front bar
    for s in (-1, 1):
        sh = Vector((-back - 0.16, s * (half - 0.45), z_mount - 0.02))
        el = Vector((-1.05, s * (half - 1.00), 2.56))
        fr = Vector((-proj + 0.02, s * (half - 0.45), zf - 0.03))
        m.box((sh.x - 0.03, sh.y - 0.06, sh.z - 0.10), (sh.x + 0.03, sh.y + 0.06, sh.z + 0.02), IRON, bevel=0.004)
        m.bar(sh, el, 0.045, 0.030, IRON, bevel=0.004)
        m.bar(el, fr, 0.040, 0.028, IRON, bevel=0.004)
        m.cyl(el + Vector((0, 0, -0.03)), el + Vector((0, 0, 0.03)), 0.035, IRON, segs=10)
    return m

# ---------------------------------------------------------------- review set (never exported)

def ccw(fp):
    area = sum(fp[i][0] * fp[(i + 1) % len(fp)][1] - fp[(i + 1) % len(fp)][0] * fp[i][1] for i in range(len(fp)))
    return fp if area > 0 else fp[::-1]


def review_set(scene, mats, data):
    """Ground (pavements, kerbs, carriageways, quay walk, canal) and stand-ins for the neighbours: the jeweller B01 to
    B03, the terrace row B06 to B12 with gable roofs, the cottage and the brick block, so the zone does not float."""
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    s = K.new_model("SET_Ground", kind="architecture")
    s.box((-40.0, -60.0, -2.4), (60.0, 80.0, -2.2), "Water_Canal")
    s.box((-11.2, -15.6, -2.2), (60.0, 80.0, -0.12), "Stone_Quay")
    s.box((-11.2, -15.6, -0.12), (-9.4, 70.0, 0.0), "Stone_Flag")
    s.box((-9.4, -15.6, -0.12), (40.0, -13.4, 0.0), "Stone_Flag")
    s.box((-9.4, -13.4, -0.30), (40.0, 70.0, -0.12), "Asphalt")
    s.box((-3.8, -3.6, -0.30), (40.0, 70.0, 0.0), "Stone_Flag")
    s.box((-3.95, -3.6, -0.30), (-3.8, 70.0, 0.0), "Granite_Kerb")
    s.box((-3.95, -3.75, -0.30), (40.0, -3.6, 0.0), "Granite_Kerb")
    for i in range(30):                                   # quay railing
        z = -15.4 + i * 2.3
        s.cyl((-11.0, z, 0.0), (-11.0, z, 1.1), 0.03, "Cast_Iron_Black", segs=6)
    s.box((-11.02, -15.4, 1.05), (-10.98, 52.0, 1.1), "Cast_Iron_Black")
    s.cyl((-10.8, 0.1, 0.0), (-10.8, 0.1, 3.8), 0.07, "Cast_Iron_Black", segs=8)
    s.box((-10.98, -0.08, 3.6), (-10.62, 0.28, 4.1), "Emit_Lamp_Warm")
    s.cyl((-9.5, 14.5, 0.0), (-9.5, 14.5, 3.8), 0.07, "Cast_Iron_Black", segs=8)
    s.box((-9.68, 14.32, 3.6), (-9.32, 14.68, 4.1), "Emit_Lamp_Warm")
    blds = {x["id"]: x for x in data["buildings"]}
    walls = {"B01": "Stone_Ashlar_Buff", "B02": "Render_Buff", "B03": "Render_Buff", "B06": "Brick_RedBrown",
             "B07": "Brick_RedBrown", "B08": "Stone_Ashlar_Buff", "B09": "Render_White", "B10": "Brick_RedBrown",
             "B11": "Render_White", "B12": "Brick_RedBrown", "B13": "Render_White", "B14": "Brick_RedBrown"}
    for bid, slot in walls.items():
        nb = blds[bid]
        fp = [tuple(p) for p in nb["footprint"]]
        SH.plate(s, ccw(fp), 0.0, nb["eaves"], slot)
        if bid in ("B06", "B07", "B08", "B09", "B10", "B11", "B12"):
            sw, nw, ne, se = fp
            depth = (vlen(sw, se) + vlen(nw, ne)) / 2
            with K.at(s, K.facade_frame(nw, sw)):
                K.gable_roof(s, vlen(nw, sw), depth, nb["eaves"], nb["ridge"], overhang=0.18, verge=0.0,
                             ends=("plain", "plain"), ridge=True)
        if bid == "B01":
            with K.at(s, K.facade_frame((0.0, 0.0), (6.0, 0.0))):
                K.hip_roof(s, 6.0, 6.0, nb["eaves"], nb["ridge"], overhang=0.25)
        if bid in ("B13", "B14"):
            sw = fp[0]
            with K.at(s, K.facade_frame(fp[0], fp[1])):
                K.gable_roof(s, vlen(fp[0], fp[1]), vlen(fp[1], fp[2]), nb["eaves"], nb["ridge"], overhang=0.2,
                             ends=("plain", "plain"))
    obj = K.realize(s, coll, mats)
    return coll


def concept_camera(scene, cam_json, res_x):
    """The concept image's camera (L1_block.json camera) in Blender, as in Batch20_L1_Kit/build.py."""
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
        scene.view_settings.exposure = 2.0
        for i, (x, y, z, pw) in enumerate(((-10.6, 0.1, 3.7, 120.0), (-9.3, 14.5, 3.7, 120.0))):
            R.light(scene, coll, f"Street{i}", "POINT", (x, y, z), power=pw, colour="#FFC98A", radius=0.1)


def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def crop_ref(out):
    import numpy as np
    img = bpy.data.images.load(REF, check_existing=False)
    x, y, w, h = CROP
    W, H = img.size
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(H, W, 4)[H - (y + h):H - y, x:x + w, :].copy()
    bpy.data.images.remove(img)
    o = bpy.data.images.new("ref_crop", w, h, alpha=False)
    o.pixels.foreach_set(px.ravel())
    o.filepath_raw = out
    o.file_format = "PNG"
    o.save()
    bpy.data.images.remove(o)
    return out


def side_by_side(left, right, out):
    import numpy as np
    a, b = _pixels(left), _pixels(right)
    h = max(a.shape[0], b.shape[0])
    canvas = np.ones((h, a.shape[1] + b.shape[1] + 8, 4), dtype=np.float32)
    canvas[h - a.shape[0]:, :a.shape[1]] = a
    canvas[h - b.shape[0]:, a.shape[1] + 8:] = b
    img = bpy.data.images.new("sbs", canvas.shape[1], h, alpha=False)
    img.pixels.foreach_set(canvas.ravel())
    img.filepath_raw = out
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return out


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


# level (x, y, z) eye and target; seated eye 1.2 m at the south table, standing 1.65 m elsewhere
EYES = {
    "seat_door": ((-2.55, 1.2, 7.75), (-0.65, 1.25, 1.1)),
    "seat_cafe": ((-2.55, 1.2, 7.75), (-0.95, 1.45, 10.3)),
    "lockup_pavement": ((-3.2, 1.65, 2.4), (-1.0, 2.5, 7.0)),
    "bus_shelter": ((-9.7, 1.65, -5.2), (-0.8, 2.8, 7.0)),
}
NIGHT_EYES = ("seat_door", "seat_cafe", "bus_shelter")

# ---------------------------------------------------------------- main

def zone_materials(mats):
    for name, spec in ZONE_SLOTS.items():
        MAT.CLASSES[name] = spec                   # runtime only: metrics() checks slot names against CLASSES
        mats[name] = MAT.build(name, spec)
    return mats


def facade_point(a, b, u):
    d = (Vector(b) - Vector(a)).normalized()
    return Vector(a) + d * u


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 32
    no_render = "--no-render" in argv
    only_concept = "--only-concept" in argv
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
    mats = zone_materials(MAT.build_l1())
    data, blds, ops, props = load()
    rng = random.Random(30)
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    instances, metrics = [], {}

    def finish(m, inst, extra=None):
        obj = K.realize(m, coll, mats)
        fbx = E.export_fbx(m, export_dir)
        for i in inst:
            m.placements.append((i["id"], i["position"], i["yaw"], i.get("builder", "L1_block.json")))
        met = E.metrics(m, fbx, REPO)
        if extra:
            met["info"] = extra
        metrics[m.name] = met
        log(f"{m.name}: {met['triangles']} tris of {met['budget']}, slots {met['material_slots']}, open edges "
            f"{met['open_edges']}, unknown {met['unknown_slots']}, size {met['bounds_unity']['size']}")
        objs = [obj]
        for k, i in enumerate(inst):
            o = obj if k == 0 else obj.copy()
            if k:
                coll.objects.link(o)
                objs.append(o)
            p = i["position"]
            o.location = (p[0], p[2], p[1])
            o.rotation_euler = (0.0, 0.0, -math.radians(i["yaw"]))
            sc = i["scale"]
            o.scale = (sc[0], sc[2], sc[1]) if isinstance(sc, list) else (sc, sc, sc)
            row = {"model": m.name, "id": i["id"], "position": [round(v, 4) for v in p], "yaw": round(i["yaw"], 3),
                   "scale": sc, "solid": i["solid"]}
            if i.get("lit"):
                row["lit"] = i["lit"]
            instances.append(row)
        return objs

    # buildings. 30-11: the lock-up shop B04 is the jeweller's (LEVEL_L1 4.1); its model moved to Batch29_L1_Jeweller
    # (SM_L1_Jeweller_B04_Shell). build_b04 still runs, unexported, only so the random stream reaches the cafe as
    # before and the cafe rebuilds unchanged.
    build_b04(blds["B04"], ops, rng)
    m5, info5 = build_b05(blds["B05"], ops, rng)
    finish(m5, [{"id": "B05", "position": info5["pivot_level"], "yaw": 0.0, "scale": 1.0, "solid": True,
                 "lit": ["Emit_Window_Warm (cafe interior behind O16, O17)", "Emit_Lamp_Warm (pendant bulbs)"],
                 "builder": "L1_block.json B05 footprint centroid"}], info5)
    # terrace furniture on the JSON prop positions
    tables = [k for k, v in props.items() if v.get("kind") == "table" and k in [f"P{i}" for i in range(14, 31)]]
    chairs = [k for k, v in props.items() if v.get("kind") == "chair" and k in [f"P{i}" for i in range(14, 31)]]
    planters = [k for k, v in props.items() if v.get("kind") == "planter" and k in [f"P{i}" for i in range(14, 31)]]
    finish(build_table(), [{"id": k, "position": props[k]["pos"], "yaw": props[k]["yaw"], "scale": 1.0, "solid": True}
                           for k in tables])
    finish(build_chair(), [{"id": k, "position": props[k]["pos"], "yaw": props[k]["yaw"], "scale": 1.0, "solid": True}
                           for k in chairs])
    finish(build_planter(rng), [{"id": k, "position": props[k]["pos"], "yaw": props[k]["yaw"],
                                 "scale": [1.0, 1.0, round(props[k]["size"][2] / 1.2, 4)], "solid": True}
                                for k in planters])
    # awning: on the cafe front over the glazing, centred where the JSON P30 centre projects onto the facade
    b5 = blds["B05"]
    sw, nw = tuple(b5["footprint"][0]), tuple(b5["footprint"][1])
    pa = props["P30"]
    uc = K.u_along(nw, sw, (pa["pos"][0], pa["pos"][2]))
    length = pa["size"][2]
    piv = facade_point(nw, sw, uc)
    yaw = math.degrees(math.atan2(nw[0] - sw[0], nw[1] - sw[1]))
    z_mount = 2.6 + 0.50 - 0.185                         # under the shopfront cornice, on the fascia
    aw = build_awning(length, z_mount)
    finish(aw, [{"id": "P30", "position": [round(piv.x, 4), 0.0, round(piv.y, 4)], "yaw": yaw, "scale": 1.0,
                 "solid": False, "builder": "P30 centre projected onto the B05 facade; yaw = the facade's bearing"}],
           {"u_centre_on_front": round(uc, 3), "length": length, "mount_z": z_mount, "projection": 1.95,
            "valance_bottom": 2.10})
    placement = {"batch": BATCH, "units": "metres, level (Unity) axes: x east, y up, z north; yaw about +y (degrees);"
                 " scale a number or [x, y, z] in the model's own Unity axes",
                 "instances": instances}
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(placement, fh, indent=2)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)
    if no_render:
        log("done (no render)")
        return
    review_set(scene, mats, data)
    R.setup_cycles(scene, samples=samples, res=(1280, 724))
    cam_json = data["camera"]
    ref = crop_ref(os.path.join(out, "ref_zone.png"))
    for key in ("day", "night"):
        lighting(scene, key)
        MAT.set_l1_emission(mats, key, scale=0.12 if key == "day" else 0.28)
        p = os.path.join(out, f"concept_crop_{key}.png")
        render_crop(scene, cam_json, p, log)
        side_by_side(p, ref, os.path.join(out, f"sbs_concept_{key}.png"))
        if only_concept:
            continue
        if key == "day":
            concept_camera(scene, cam_json, 1280)
            R.render(scene, os.path.join(out, f"concept_full_{key}.png"), log)
        for name, (eye, tgt) in EYES.items():
            if key == "night" and name not in NIGHT_EYES:
                continue
            R.camera(scene, "EyeCam", (eye[0], eye[2], eye[1]), (tgt[0], tgt[2], tgt[1]), fov=R.PLAYER_FOV)
            scene.render.resolution_x, scene.render.resolution_y = 1280, 720
            R.render(scene, os.path.join(out, f"eye_{name}_{key}.png"), log)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, BATCH + ".blend"))
    log("done")


if __name__ == "__main__":
    main()