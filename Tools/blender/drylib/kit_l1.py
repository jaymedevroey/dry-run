"""L1 building kit (Batch20_L1_Kit; LEVEL_L1 17.1): parametric facade, roof and fitting pieces shared by every building
of the block, so the block has one brick, one slate, one window.

Every function draws real parts into a geo.Model (one render mesh per model) in the model's current frame and returns
a small dict (`slots` used, plus what the caller may need: emitters, opening, frames). Realize the model with
`realize(m, collection, materials)` (export.finish) and export it with export.export_fbx.

Frames
    Facade frame: u (local x) runs along the wall, z up, the wall's OUTER face lies in y = 0 and the wall extends into
    +y (inwards). Seen from outside, u runs from left to right. `facade_frame(a, b)` gives that frame for a wall whose
    outer face runs from plan point a (left end seen from outside) to b; plan points are level (x, z) = Blender (x, y).
    Push it with `with at(m, facade_frame(a, b)):` and draw in u, y, z. Roof pieces use the same frame: their ridge
    runs along u, the front slope rises from y = 0 (the front wall's outer face) to y = depth / 2.
    `roof_slope_frame` gives the plane of a slope (x along the eaves, y up the slope, z out of the roof) for rooflights.

Rules
    Seen from 2 to 15 m at eye height: frames, reveals, sills, glazing bars, mouldings and pots are geometry; brick
    courses, slate courses, joints, soot and moss are material (materials.L1_CLASSES, materials.build_l1).
    Openings are cut by `wall` with real reveals: the frame of every window and door sits REVEAL (0.10 m) behind the
    outer face. Dressings (heads, sills, quoins, string courses) stand at least 10 mm proud, so no face is coplanar
    with the wall. Lit variants put Emit_Window_Warm (or Emit_Lamp_Warm) on the glowing part only.

Slots (materials.L1_CLASSES): Brick_RedBrown, Render_Buff, Render_White, Stone_Ashlar_Buff, Stone_Dressed, Slate_Roof,
Clay_Ridge, Clay_Pot, Lead_Sheet, Timber_Painted_Dark, Timber_Painted_Light, Glass_Window, Cast_Iron_Black,
Boarding_Ply, Emit_Window_Warm, Emit_Lamp_Warm; from earlier batches: Fabric_Felt (curtains), Stainless_Brushed
(door pulls).
"""

import math
from contextlib import contextmanager
from dataclasses import dataclass

from mathutils import Matrix, Vector

from . import geo
from . import shapes as SH

WALL_T = 0.30           # masonry wall thickness (outer face at y = 0)
REVEAL = 0.10           # depth of every window and door frame behind the outer face
FRAME_D = 0.08          # box frame depth (sash and casement frames)
WALL_SLOT = {"brick": "Brick_RedBrown", "render_buff": "Render_Buff", "render_white": "Render_White",
             "ashlar": "Stone_Ashlar_Buff", "stone": "Stone_Dressed", "quay": "Stone_Quay"}
SASH = {"S": (0.75, 1.20), "M": (0.90, 1.40), "L": (1.05, 1.80)}     # sash 2 over 2: width, height of the opening
KIT_SLOTS = ("Brick_RedBrown", "Render_Buff", "Render_White", "Stone_Ashlar_Buff", "Stone_Dressed", "Slate_Roof",
             "Clay_Ridge", "Clay_Pot", "Lead_Sheet", "Timber_Painted_Dark", "Timber_Painted_Light", "Glass_Window",
             "Cast_Iron_Black", "Boarding_Ply", "Emit_Window_Warm", "Emit_Lamp_Warm", "Fabric_Felt",
             "Stainless_Brushed")
STONE = "Stone_Dressed"
DARK = "Timber_Painted_Dark"
LIGHT = "Timber_Painted_Light"
GLASS = "Glass_Window"
IRON = "Cast_Iron_Black"
SLATE = "Slate_Roof"
GLOW = "Emit_Window_Warm"


# ---------------------------------------------------------------- frames and openings

@dataclass
class Opening:
    """A hole in a facade, in facade coordinates: u (left edge), width, sill and head (z)."""
    u: float
    width: float
    sill: float
    head: float
    kind: str = "window"
    id: str = ""

    @property
    def u1(self):
        return self.u + self.width

    @property
    def height(self):
        return self.head - self.sill


def new_model(name, role="", kind="architecture"):
    """A geo.Model for kit pieces: kind 'architecture' (UVs at 512 px/m, export.BUDGET['architecture'])."""
    return geo.Model(name, kind=kind, role=role)


def facade_frame(a, b, z=0.0):
    """Frame of a facade whose outer face runs from plan point a to b (a on the left seen from outside):
    x along a -> b, y inwards (to the left of a -> b in plan), z up; origin at a, height z."""
    d = Vector((b[0] - a[0], b[1] - a[1], 0.0)).normalized()
    y = Vector((-d.y, d.x, 0.0))
    return Matrix(((d.x, y.x, 0.0, a[0]), (d.y, y.y, 0.0, a[1]), (0.0, 0.0, 1.0, z), (0.0, 0.0, 0.0, 1.0)))


def u_along(a, b, p):
    """Distance of plan point p along the facade a -> b (its u coordinate)."""
    d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
    return (Vector((p[0] - a[0], p[1] - a[1]))).dot(d)


def opening_from_json(o, a, b):
    """An L1_block.json opening (a, b, sill, head, width) as an Opening on the facade a -> b, centred on its a-b mid
    point with the JSON width."""
    ua, ub = u_along(a, b, o["a"]), u_along(a, b, o["b"])
    w = float(o.get("width") or abs(ub - ua))
    mid = (ua + ub) / 2
    return Opening(mid - w / 2, w, float(o["sill"]), float(o["head"]), o.get("kind", ""), o.get("id", ""))


@contextmanager
def at(m, matrix):
    """Draw the block's parts in `matrix` (relative to the current frame)."""
    m.push(matrix)
    try:
        yield m
    finally:
        m.pop()


def _yz_frame(x0=0.0):
    """Frame for a 2D outline drawn in (y, z) and extruded along x (shapes.plate: plate x -> y, y -> z, z -> x)."""
    return Matrix(((0, 0, 1, x0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def realize(m, collection, materials):
    """UVs, normals and the Blender object (export.finish)."""
    from . import export
    return export.finish(m, collection, materials)

# ---------------------------------------------------------------- walls and dressings

def wall(m, length, height, openings=(), material="brick", t=WALL_T, z0=0.0, u0=0.0, skip=()):
    """A solid wall from u0 to u0 + length, z0 to z0 + height, outer face at y = 0, thickness t, with rectangular
    openings (Opening, or (u, width, sill, head) tuples) cut through it: the jambs, heads and sill beds of the cut are
    the reveals. material: brick, render_buff, render_white, ashlar, stone, quay, or a slot name.
    skip: box faces to leave out ('+y' for a wall whose inside is never seen, '-z' on the ground)."""
    slot = WALL_SLOT.get(material, material)
    ops = [o if isinstance(o, Opening) else Opening(*o) for o in openings]
    u1, z1 = u0 + length, z0 + height
    us, zs = {u0, u1}, {z0, z1}
    for o in ops:
        for v in (o.u, o.u1):
            if u0 < v < u1:
                us.add(round(v, 5))
        for v in (o.sill, o.head):
            if z0 < v < z1:
                zs.add(round(v, 5))
    us, zs = sorted(us), sorted(zs)

    def solid(uc, zc):
        return not any(o.u < uc < o.u1 and o.sill < zc < o.head for o in ops)

    for i in range(len(zs) - 1):
        za, zb = zs[i], zs[i + 1]
        zc = (za + zb) / 2
        run = None
        for j in range(len(us) - 1):
            ua, ub = us[j], us[j + 1]
            if solid((ua + ub) / 2, zc):
                run = (run[0], ub) if run else (ua, ub)
            elif run:
                m.box((run[0], 0.0, za), (run[1], t, zb), slot, skip=skip)
                run = None
        if run:
            m.box((run[0], 0.0, za), (run[1], t, zb), slot, skip=skip)
    return {"slots": [slot], "openings": ops}


def gable_wall(m, depth, eaves_z, ridge_z, material="brick", t=WALL_T, u=0.0, inward=True):
    """The triangle of a gable end wall above the eaves: a wall plane at u (thickness t into +u when inward, else
    into -u), running across the building from y = 0 to y = depth, rising from eaves_z to ridge_z at depth / 2."""
    slot = WALL_SLOT.get(material, material)
    tri = [(0.0, eaves_z), (depth, eaves_z), (depth / 2, ridge_z)]
    x0 = u if inward else u - t
    SH.plate(m, tri, 0.0, t, slot, at=_yz_frame(x0))
    return {"slots": [slot]}


def plinth(m, u0, u1, height=0.35, proj=0.03, slot=STONE):
    """A stone plinth band along the foot of a wall, proj proud of the face."""
    m.box((u0, -proj, 0.0), (u1, 0.02, height), slot, bevel=0.008)
    return {"slots": [slot]}


def quoins(m, u, z0, z1, side="left", course=0.30, long=0.45, short=0.25, proud=0.025, joint=0.01, wrap=True,
           slot=STONE):
    """Raised quoins at the corner u (side 'left': the wall runs on to +u; 'right': it ends at u), alternating long
    and short, proud of both faces; wrap: the blocks turn the corner onto the return wall (the plane u, into +y)."""
    n = int((z1 - z0 + 1e-6) // course)
    for i in range(n):
        za = z0 + i * course
        zb = za + course - joint
        lf, lr = (long, short) if i % 2 == 0 else (short, long)
        if side == "left":
            m.box((u - proud, -proud, za), (u + lf, 0.02, zb), slot, bevel=0.008)
            if wrap:
                m.box((u - proud, 0.02, za), (u + 0.02, lr, zb), slot, bevel=0.008)
        else:
            m.box((u - lf, -proud, za), (u + proud, 0.02, zb), slot, bevel=0.008)
            if wrap:
                m.box((u - 0.02, 0.02, za), (u + proud, lr, zb), slot, bevel=0.008)
    return {"slots": [slot], "courses": n}


def string_course(m, u0, u1, z, height=0.22, proj=0.08, returns=(True, True), slot=STONE):
    """A moulded string course (bed mould, corona, weathering) from z to z + height, proj proud; returns: run the
    moulding past the ends by its projection so it reads as turning the corner."""
    e0 = proj if returns[0] else 0.0
    e1 = proj if returns[1] else 0.0
    for (a, b, p) in ((0.0, 0.35, 0.5), (0.35, 0.85, 1.0), (0.85, 1.0, 0.65)):
        k = p * proj
        m.box((u0 - e0 * p, -k, z + a * height), (u1 + e1 * p, 0.02, z + b * height), slot, bevel=0.006)
    return {"slots": [slot]}


def cornice(m, u0, u1, z, height=0.50, proj=0.40, gutter=True, returns=(True, True), slot=STONE):
    """A stone cornice at the wall head (its bottom at z): frieze band, bed mould, corona, cymatium, and on top a
    stone gutter (a front lip and a lead-lined channel) when gutter is True. Returns its top height as 'top'."""
    e0 = 1.0 if returns[0] else 0.0
    e1 = 1.0 if returns[1] else 0.0
    for a, b, p in ((0.0, 0.18, 0.12), (0.18, 0.32, 0.45), (0.32, 0.66, 1.0), (0.66, 0.78, 0.85)):
        k = p * proj
        m.box((u0 - e0 * k, -k, z + a * height), (u1 + e1 * k, 0.03, z + b * height), slot, bevel=0.008)
    top = z + height
    k = 0.85 * proj
    if gutter:
        m.box((u0 - e0 * k, -k, z + 0.78 * height), (u1 + e1 * k, -k + 0.09, top), slot, bevel=0.008)
        m.box((u0 - e0 * k, -k + 0.09, z + 0.78 * height), (u1 + e1 * k, 0.03, z + 0.80 * height), "Lead_Sheet")
        return {"slots": [slot, "Lead_Sheet"], "top": top}
    m.box((u0 - e0 * k, -k, z + 0.78 * height), (u1 + e1 * k, 0.03, top), slot, bevel=0.008)
    return {"slots": [slot], "top": top}


def stone_head(m, u, width, head, depth=0.22, ears=0.10, keystone=False, slot=STONE):
    """A stone lintel over an opening u..u+width whose soffit is at `head`, ears past each jamb, optional keystone."""
    m.box((u - ears, -0.015, head - 0.01), (u + width + ears, REVEAL, head + depth), slot, bevel=0.008)
    if keystone:
        c = u + width / 2
        m.box((c - 0.09, -0.04, head - 0.03), (c + 0.09, 0.0, head + depth + 0.06), slot, bevel=0.008)
    return {"slots": [slot]}


def stone_sill(m, u, width, sill, proj=0.06, depth=0.09, ears=0.07, slot=STONE):
    """A projecting stone sill under an opening u..u+width: its top 12 mm above `sill` (the cut's bed), running back
    to the frame at REVEAL."""
    m.box((u - ears, -proj, sill - depth), (u + width + ears, REVEAL + 0.01, sill + 0.012), slot, bevel=0.01)
    return {"slots": [slot]}


def architrave(m, u, width, sill, head, band=0.15, proud=0.04, keystone=True, sill_proj=0.08, slot=STONE):
    """The jeweller's window surround: a raised band round the opening, a keystone and a projecting sill."""
    m.box((u - band, -proud, sill), (u - 0.002, 0.02, head + band), slot, bevel=0.008)
    m.box((u + width + 0.002, -proud, sill), (u + width + band, 0.02, head + band), slot, bevel=0.008)
    m.box((u - 0.002, -proud, head + 0.002), (u + width + 0.002, 0.02, head + band), slot, bevel=0.008)
    if keystone:
        c = u + width / 2
        m.box((c - 0.08, -proud - 0.025, head - 0.04), (c + 0.08, -proud + 0.01, head + band + 0.05), slot,
              bevel=0.008)
    stone_sill(m, u - band + 0.07, width + 2 * band - 0.14, sill, proj=sill_proj, slot=slot)
    return {"slots": [slot]}

# ---------------------------------------------------------------- windows

def _room(m, u, width, sill, head, lit, dress, y0, depth=0.45):
    """What is seen through a window: lit, a warm glowing room box (Emit_Window_Warm) with a blind (light slats over
    the top `dress` fraction) or curtains (two dark drapes); dark, an unlit back panel and drapes."""
    yb = y0 + depth
    s = GLOW if lit else DARK
    # a shallow room box (back, both sides, ceiling) so the glow fills the opening from oblique views too
    m.box((u, yb, sill), (u + width, yb + 0.02, head), s, core=False)
    m.box((u + 0.002, y0 + 0.01, sill), (u + 0.022, yb, head), s, core=False)
    m.box((u + width - 0.022, y0 + 0.01, sill), (u + width - 0.002, yb, head), s, core=False)
    m.box((u + 0.022, y0 + 0.01, head - 0.022), (u + width - 0.022, yb, head - 0.002), s, core=False)
    if dress is None:
        return
    kind, frac = dress if isinstance(dress, tuple) else (dress, 0.45)
    if kind == "roller":
        # a roller blind drawn down over the top `frac`: one sheet (walk 2: the venetian slats, 25 mm on a 40 mm
        # pitch, are under a pixel from about 30 m and shimmered over the room behind them on the far house fronts)
        zlow = head - frac * (head - sill)
        m.box((u + 0.01, y0 + 0.03, zlow), (u + width - 0.01, y0 + 0.036, head - 0.01), LIGHT, core=False)
        return
    if kind == "blind":
        z = head
        zlow = head - frac * (head - sill)
        while z > zlow:
            m.box((u + 0.01, y0 + 0.03, z - 0.035), (u + width - 0.01, y0 + 0.04, z - 0.01), LIGHT, core=False)
            z -= 0.04
    else:
        dw = min(0.25, width * 0.28)
        for x0 in (u + 0.005, u + width - dw - 0.005):
            for k in range(3):
                xa = x0 + k * dw / 3
                yy = y0 + 0.05 + (0.025 if k % 2 else 0.0)
                m.box((xa, yy, sill + 0.05), (xa + dw / 3, yy + 0.02, head - 0.02), "Fabric_Felt", core=False)


def _sash(m, x0, x1, z0, z1, y0, y1, bars=1, bottom=0.05, top=0.05, stile=0.045, bar=0.018):
    """One sash: stiles, rails, `bars` vertical glazing bars, one glass sheet."""
    m.box((x0, y0, z0), (x0 + stile, y1, z1), LIGHT, bevel=0.003)
    m.box((x1 - stile, y0, z0), (x1, y1, z1), LIGHT, bevel=0.003)
    m.box((x0 + stile, y0, z1 - top), (x1 - stile, y1, z1), LIGHT, bevel=0.003)
    m.box((x0 + stile, y0, z0), (x1 - stile, y1, z0 + bottom), LIGHT, bevel=0.003)
    for i in range(bars):
        c = x0 + (x1 - x0) * (i + 1) / (bars + 1)
        m.box((c - bar / 2, y0 + 0.004, z0 + bottom), (c + bar / 2, y1 - 0.004, z1 - top), LIGHT)
    ym = (y0 + y1) / 2
    m.box((x0 + stile - 0.005, ym - 0.002, z0 + bottom - 0.005), (x1 - stile + 0.005, ym + 0.002, z1 - top + 0.005),
          GLASS)


def sash_window(m, u, sill, size="M", width=None, height=None, lit=False, dress="blind", head="stone",
                keystone=False, sill_stone=True, reveal=REVEAL, head_depth=0.22):
    """A sash window 2 over 2 in the opening u..u+width, sill..sill+height (size S, M or L from SASH, or explicit
    width and height): box frame at `reveal` behind the face, upper sash outside the lower one, a meeting rail, one
    glazing bar per sash, glass; a stone head ('stone', or None; head_depth high: keep its top below the eaves' slates) and a stone sill; behind it a room panel, lit
    (Emit_Window_Warm) or dark, with dress 'blind', 'curtain', ('blind', fraction), ('roller', fraction) or None.
    Returns its Opening."""
    w, h = SASH[size] if width is None else (width, height)
    o = Opening(u, w, sill, sill + h, "window, sash 2 over 2")
    y0, y1 = reveal, reveal + FRAME_D
    z0, z1 = sill + 0.012, sill + h - 0.004
    x0, x1 = u + 0.004, u + w - 0.004
    m.box((x0, y0, z0), (x0 + 0.06, y1, z1), LIGHT, bevel=0.004)                 # jambs (pulley stiles and linings)
    m.box((x1 - 0.06, y0, z0), (x1, y1, z1), LIGHT, bevel=0.004)
    m.box((x0 + 0.06, y0, z1 - 0.06), (x1 - 0.06, y1, z1), LIGHT, bevel=0.004)    # head
    m.box((x0 + 0.06, y0 - 0.03, z0), (x1 - 0.06, y1, z0 + 0.05), LIGHT, bevel=0.004)   # timber sill
    sx0, sx1, sz0, sz1 = x0 + 0.06, x1 - 0.06, z0 + 0.05, z1 - 0.06
    zm = (sz0 + sz1) / 2
    _sash(m, sx0, sx1, zm - 0.018, sz1, y0 + 0.006, y0 + 0.040, bottom=0.036)                # upper, outer
    _sash(m, sx0, sx1, sz0, zm + 0.018, y0 + 0.042, y0 + 0.076, bottom=0.07, top=0.036)      # lower, inner
    _room(m, u, w, sill, sill + h, lit, dress, y1)
    if head == "stone":
        stone_head(m, u, w, sill + h, depth=head_depth, keystone=keystone)
    if sill_stone:
        stone_sill(m, u, w, sill)
    return {"slots": _slots(m), "opening": o, "lit": lit}


def casement_window(m, u, sill, width=0.60, height=0.90, lights=2, lit=False, dress=None, head="stone",
                    sill_stone=True, reveal=REVEAL):
    """A small timber casement (1 or 2 leaves, each with one horizontal bar) in the opening u..u+width,
    sill..sill+height, frame at `reveal`; stone head and sill; room panel behind as sash_window."""
    o = Opening(u, width, sill, sill + height, "window, casement")
    y0, y1 = reveal, reveal + 0.07
    z0, z1 = sill + 0.012, sill + height - 0.004
    x0, x1 = u + 0.004, u + width - 0.004
    fw = 0.05
    m.box((x0, y0, z0), (x0 + fw, y1, z1), LIGHT, bevel=0.003)
    m.box((x1 - fw, y0, z0), (x1, y1, z1), LIGHT, bevel=0.003)
    m.box((x0 + fw, y0, z1 - fw), (x1 - fw, y1, z1), LIGHT, bevel=0.003)
    m.box((x0 + fw, y0 - 0.02, z0), (x1 - fw, y1, z0 + fw), LIGHT, bevel=0.003)
    lw = (x1 - x0 - 2 * fw) / lights
    for i in range(lights):
        a = x0 + fw + i * lw
        _sash(m, a + 0.003, a + lw - 0.003, z0 + fw + 0.003, z1 - fw - 0.003, y0 + 0.01, y0 + 0.05, bars=0,
              bottom=0.045, top=0.04, stile=0.04)
        zc = (z0 + z1) / 2
        m.box((a + 0.04, y0 + 0.014, zc - 0.009), (a + lw - 0.04, y0 + 0.046, zc + 0.009), LIGHT)
    _room(m, u, width, sill, sill + height, lit, dress, y1)
    if head == "stone":
        stone_head(m, u, width, sill + height, depth=0.18, ears=0.08)
    if sill_stone:
        stone_sill(m, u, width, sill)
    return {"slots": _slots(m), "opening": o, "lit": lit}


def _slots(m):
    return list(m.slots)


def roof_slope_frame(depth, eaves_z, ridge_z, side="front", length=0.0):
    """The plane of one slope of a gable roof drawn by gable_roof (same depth, eaves_z, ridge_z): origin on the roof's
    top surface above the wall face (y = 0, front; y = depth, back) at u = 0 (front) or u = length (back); x runs
    along the eaves, y up the slope, z out of the roof. Returns (Matrix, slope length to the ridge, pitch radians)."""
    half = depth / 2
    p = math.atan2(ridge_z - eaves_z, half)
    c, s = math.cos(p), math.sin(p)
    if side == "front":
        mat = Matrix(((1, 0, 0, 0), (0, c, -s, 0), (0, s, c, eaves_z), (0, 0, 0, 1)))
    else:
        mat = Matrix(((-1, 0, 0, length), (0, -c, s, depth), (0, s, c, eaves_z), (0, 0, 0, 1)))
    return mat, half / c, p


def dormer(m, u, depth, eaves_z, ridge_z, width=1.10, height=1.25, setback=0.35, lit=False, dress="blind",
           side="front", length=0.0):
    """A dormer on a slope of a gable_roof (same depth, eaves_z, ridge_z): its face `setback` up the slope from the
    eaves line at u..u+width (u along the slope frame's x), a two-light casement in a dark timber face, slate-hung
    cheeks back to the roof, a small slate gable roof with a clay ridge, and a lead apron."""
    mat, _, p = roof_slope_frame(depth, eaves_z, ridge_z, side, length)
    tp = math.tan(p)
    run = height / tp                                   # where the dormer's top meets the slope (horizontal run)
    with at(m, mat @ Matrix.Rotation(-p, 4, "X")):      # back to a level frame on the slope's eaves line
        y = setback * math.cos(p)
        zb = setback * math.sin(p)
        ch = 0.08
        # cheeks: triangles from the face back to the slope, slate hung
        for x0 in (u, u + width - ch):
            tri = [(y, zb - 0.02), (y + run + 0.02, zb + height), (y, zb + height)]
            SH.plate(m, tri, 0.0, ch, SLATE, at=_yz_frame(x0))
        # face: timber posts and head round a casement
        m.box((u, y - 0.04, zb - 0.02), (u + ch, y + 0.04, zb + height), DARK)
        m.box((u + width - ch, y - 0.04, zb - 0.02), (u + width, y + 0.04, zb + height), DARK)
        m.box((u + ch, y - 0.04, zb + height - 0.14), (u + width - ch, y + 0.04, zb + height), DARK)
        m.box((u - 0.02, y - 0.12, zb - 0.06), (u + width + 0.02, y + 0.04, zb + 0.03), "Lead_Sheet")   # apron
        with at(m, Matrix.Translation((0.0, y - 0.04 - REVEAL + 0.02, 0.0))):
            casement_window(m, u + ch, zb + 0.03, width - 2 * ch, height - 0.17 - 0.03, lights=2, lit=lit,
                            dress=dress, head=None, sill_stone=False)
        # roof: two slate slopes over the cheeks, ridge running back into the main roof
        rise = width * 0.35
        top = zb + height
        x_c = u + width / 2
        for sgn in (-1, 1):
            xa, xb = (u - 0.10, x_c) if sgn < 0 else (x_c, u + width + 0.10)
            za, zb_ = (top - 0.03, top + rise) if sgn < 0 else (top + rise, top - 0.03)
            p0 = Vector((xa, y - 0.15, za + 0.03))
            p1 = Vector((xb, y - 0.15, zb_ + 0.03))
            d = (p1 - p0)
            ln = d.length
            ang = math.atan2(d.z, d.x)
            m.push(Matrix.Translation(p0) @ Matrix.Rotation(-ang, 4, "Y"))
            m.box((0.0, 0.0, -0.05), (ln, run + 0.40, 0.0), SLATE)
            m.pop()
        m.cyl((x_c, y - 0.17, top + rise + 0.02), (x_c, y + run + 0.2, top + rise + 0.02), 0.07, "Clay_Ridge", segs=8)
        # the dormer's front gable: a dark timber triangle over the head, under the two slopes
        tri = [(u, top - 0.02), (u + width, top - 0.02), (x_c, top + rise - 0.02)]
        SH.plate(m, tri, 0.0, 0.08, DARK, at=Matrix(((1, 0, 0, 0), (0, 0, -1, y + 0.04), (0, 1, 0, 0), (0, 0, 0, 1))))
    return {"slots": _slots(m), "lit": lit}


def rooflight(m, depth, eaves_z, ridge_z, u, up, width=0.55, height=0.80, side="front", length=0.0):
    """A cast-iron rooflight lying on a slope of a gable_roof: its lower edge `up` metres up the slope at
    u..u+width (slope frame x), a raised frame and glass."""
    mat, _, _ = roof_slope_frame(depth, eaves_z, ridge_z, side, length)
    with at(m, mat):
        m.box((u, up, -0.01), (u + width, up + height, 0.06), IRON, bevel=0.004)
        m.box((u + 0.04, up + 0.04, 0.06), (u + width - 0.04, up + height - 0.04, 0.066), GLASS)
        m.box((u + width / 2 - 0.01, up + 0.04, 0.06), (u + width / 2 + 0.01, up + height - 0.04, 0.072), IRON)
    return {"slots": _slots(m)}

# ---------------------------------------------------------------- shopfront and doors

def shopfront(m, u, width, sill, head, fascia=0.50, pilaster=0.28, mullions=2, transom=0.40, cornice_h=0.20,
              lit=False, dress=None, slot=DARK):
    """A timber shopfront round the opening u..u+width, sill..head (the glass): panelled stall riser below the sill,
    pilasters with consoles each side, fascia over the head, a moulded cornice with a lead top, a window frame
    with `mullions` mullions and a transom light `transom` below the head, large panes; a room panel behind (lit:
    Emit_Window_Warm). The pilasters stand outside u..u+width (the caller leaves pilaster width of wall each side)."""
    o = Opening(u, width, sill, head, "shop window")
    pw = pilaster
    top = head + fascia
    # stall riser: a frame and two sunk panels in front of the wall below the sill
    m.box((u, -0.07, 0.0), (u + width, 0.02, sill), slot, bevel=0.004)
    for i in range(2):
        a = u + 0.12 + i * (width - 0.12) / 2
        b = a + (width - 0.12) / 2 - 0.12
        m.box((a, -0.085, 0.14), (b, -0.06, sill - 0.12), slot, bevel=0.004)
    # pilasters with bases and consoles
    for x0 in (u - pw, u + width):
        m.box((x0, -0.10, 0.0), (x0 + pw, 0.02, top), slot, bevel=0.005)
        m.box((x0 - 0.02, -0.13, 0.0), (x0 + pw + 0.02, 0.02, 0.25), slot, bevel=0.005)
        m.box((x0 + 0.03, -0.20, head - 0.05), (x0 + pw - 0.03, -0.09, top + 0.02), slot, bevel=0.005)
    # fascia and cornice
    m.box((u, -0.12, head), (u + width, 0.02, top), slot, bevel=0.005)
    m.box((u - pw - 0.08, -0.26, top), (u + width + pw + 0.08, 0.02, top + cornice_h * 0.5), slot, bevel=0.006)
    m.box((u - pw - 0.12, -0.32, top + cornice_h * 0.5), (u + width + pw + 0.12, 0.02, top + cornice_h), slot,
          bevel=0.006)
    m.box((u - pw - 0.12, -0.32, top + cornice_h), (u + width + pw + 0.12, 0.02, top + cornice_h + 0.012),
          "Lead_Sheet")
    # window frame: sill board, head, posts, mullions, transom, glass
    y0, y1 = 0.02, 0.12
    m.box((u, y0 - 0.06, sill), (u + width, y1, sill + 0.08), slot, bevel=0.004)
    m.box((u, y0, head - 0.07), (u + width, y1, head), slot)
    m.box((u, y0, sill), (u + 0.08, y1, head), slot)
    m.box((u + width - 0.08, y0, sill), (u + width, y1, head), slot)
    zt = head - transom
    m.box((u + 0.08, y0 - 0.01, zt - 0.06), (u + width - 0.08, y1, zt), slot, bevel=0.003)
    pane = (width - 0.16) / (mullions + 1)
    for i in range(mullions):
        c = u + 0.08 + pane * (i + 1)
        m.box((c - 0.03, y0, sill + 0.08), (c + 0.03, y1, zt - 0.06), slot, bevel=0.003)
    for i in range(mullions + 1):                       # transom lights over each pane
        c = u + 0.08 + pane * (i + 1)
        if i < mullions:
            m.box((c - 0.02, y0, zt), (c + 0.02, y1, head - 0.07), slot)
    m.box((u + 0.07, 0.068, sill + 0.075), (u + width - 0.07, 0.074, head - 0.065), GLASS)
    _room(m, u, width, sill, head, lit, dress, y1, depth=0.9)
    return {"slots": _slots(m), "opening": o, "lit": lit}


def _door_frame(m, u, width, height, reveal, slot):
    m.box((u + 0.004, reveal, 0.0), (u + 0.074, reveal + 0.10, height - 0.004), slot, bevel=0.003)
    m.box((u + width - 0.074, reveal, 0.0), (u + width - 0.004, reveal + 0.10, height - 0.004), slot, bevel=0.003)
    m.box((u + 0.074, reveal, height - 0.074), (u + width - 0.074, reveal + 0.10, height - 0.004), slot, bevel=0.003)


def _leaf(m, x0, x1, z0, z1, y0, glass_from=None, panels=0, slot=DARK, stile=0.10, rail=0.11, bottom=0.22):
    """A leaf 45 mm thick at y0: glazed above glass_from (height), raised panels below (or `panels` panels if not
    glazed)."""
    y1 = y0 + 0.045
    m.box((x0, y0, z0), (x0 + stile, y1, z1), slot, bevel=0.003)
    m.box((x1 - stile, y0, z0), (x1, y1, z1), slot, bevel=0.003)
    m.box((x0 + stile, y0, z1 - rail), (x1 - stile, y1, z1), slot, bevel=0.003)
    m.box((x0 + stile, y0, z0), (x1 - stile, y1, z0 + bottom), slot, bevel=0.003)
    if glass_from is not None:
        g = z0 + glass_from
        m.box((x0 + stile, y0, g - rail), (x1 - stile, y1, g), slot, bevel=0.003)          # lock rail
        m.box((x0 + stile, y0 + 0.006, z0 + bottom), (x1 - stile, y1 - 0.006, g - rail), slot)   # panel infill
        m.box((x0 + stile - 0.005, y0 + 0.02, g - 0.005), (x1 - stile + 0.005, y0 + 0.025, z1 - rail + 0.005), GLASS)
        m.box((x0 + stile + 0.02, y0 - 0.008, z0 + bottom + 0.05), (x1 - stile - 0.02, y0 + 0.01, g - rail - 0.05),
              slot, bevel=0.004)
    else:
        n = max(panels, 1)
        m.box((x0 + stile, y0 + 0.008, z0 + bottom), (x1 - stile, y1 - 0.008, z1 - rail), slot)
        cols = 2 if n >= 4 else 1
        rows = n // cols
        pw = (x1 - x0 - 2 * stile - (cols - 1) * 0.09) / cols
        ph = (z1 - z0 - bottom - rail - (rows - 1) * 0.10) / rows
        for r in range(rows):
            for c in range(cols):
                a = x0 + stile + c * (pw + 0.09)
                b = z0 + bottom + r * (ph + 0.10)
                m.box((a + 0.03, y0 - 0.008, b + 0.03), (a + pw - 0.03, y0 + 0.01, b + ph - 0.03), slot, bevel=0.006)
        if cols == 2:
            m.box((x0 + stile, y0 + 0.002, z0 + bottom), ((x0 + x1) / 2 + 0.045, y1 - 0.002, z1 - rail), slot)


def door_panelled(m, u, width=1.0, height=2.1, panels=4, fanlight=0.0, surround="stone", knocker=True,
                  reveal=REVEAL, slot=DARK):
    """A panelled house door (4 or 6 raised panels) in the opening u..u+width, 0..height (+ fanlight above the
    leaf, glazed), frame at `reveal`; surround 'stone' (a moulded stone architrave with a hood) or None; a stone step."""
    leaf_top = height - fanlight
    _door_frame(m, u, width, height, reveal, slot)
    _leaf(m, u + 0.074, u + width - 0.074, 0.02, leaf_top - 0.074 if fanlight == 0 else leaf_top, reveal + 0.03,
          panels=panels, slot=slot)
    if fanlight > 0:
        m.box((u + 0.074, reveal, leaf_top), (u + width - 0.074, reveal + 0.10, leaf_top + 0.06), slot)
        m.box((u + 0.074, reveal + 0.045, leaf_top + 0.06), (u + width - 0.074, reveal + 0.05, height - 0.074), GLASS)
    if knocker:
        m.cyl((u + width - 0.18, reveal + 0.03, 1.0), (u + width - 0.18, reveal - 0.03, 1.0), 0.025, IRON, segs=8)
        m.box((u + width / 2 - 0.13, reveal + 0.02, 0.95), (u + width / 2 + 0.13, reveal + 0.032, 1.0), IRON)
    m.box((u - 0.10, -0.25, -0.02), (u + width + 0.10, reveal + 0.03, 0.14), STONE, bevel=0.01)       # step
    if surround == "stone":
        b = 0.18
        m.box((u - b, -0.04, 0.14), (u - 0.002, 0.02, height + 0.002), STONE, bevel=0.008)
        m.box((u + width + 0.002, -0.04, 0.14), (u + width + b, 0.02, height + 0.002), STONE, bevel=0.008)
        m.box((u - b, -0.04, height + 0.002), (u + width + b, 0.02, height + 0.24), STONE, bevel=0.008)
        m.box((u - b - 0.08, -0.16, height + 0.24), (u + width + b + 0.08, 0.02, height + 0.34), STONE, bevel=0.01)
    return {"slots": _slots(m), "opening": Opening(u, width, 0.0, height, "door, panelled")}


def door_shop(m, u, width=1.0, height=2.1, transom=0.0, reveal=REVEAL, slot=DARK):
    """A part-glazed shop door (glass above 0.95 m, a raised panel below, a pull bar) in the opening u..u+width,
    0..height (+ a transom light of that height inside it)."""
    leaf_top = height - transom
    _door_frame(m, u, width, height, reveal, slot)
    _leaf(m, u + 0.074, u + width - 0.074, 0.02, leaf_top - (0.074 if transom == 0 else 0.0), reveal + 0.03,
          glass_from=0.95, slot=slot)
    if transom > 0:
        m.box((u + 0.074, reveal, leaf_top), (u + width - 0.074, reveal + 0.10, leaf_top + 0.06), slot)
        m.box((u + 0.074, reveal + 0.045, leaf_top + 0.06), (u + width - 0.074, reveal + 0.05, height - 0.074), GLASS)
    x = u + width - 0.074 - 0.16
    m.cyl((x, reveal + 0.03, 0.85), (x, reveal + 0.03, 1.25), 0.012, "Stainless_Brushed", segs=8)
    m.box((u - 0.05, -0.20, -0.02), (u + width + 0.05, reveal + 0.03, 0.06), STONE, bevel=0.008)
    return {"slots": _slots(m), "opening": Opening(u, width, 0.0, height, "door, part-glazed")}


def door_glazed_pair(m, u, width=1.1, height=2.1, transom=0.45, reveal=REVEAL, slot=DARK, pulls="Stainless_Brushed"):
    """The jeweller's door: a pair of fully glazed leaves (bottom rail 0.2 m) with long pull handles, under a glazed
    transom light; the opening is u..u+width, 0..height + transom."""
    top = height + transom
    _door_frame(m, u, width, top, reveal, slot)
    m.box((u + 0.074, reveal, height), (u + width - 0.074, reveal + 0.10, height + 0.07), slot, bevel=0.003)
    m.box((u + 0.074, reveal + 0.045, height + 0.07), (u + width - 0.074, reveal + 0.05, top - 0.074), GLASS)
    mid = u + width / 2
    for x0, x1, hx in ((u + 0.074, mid - 0.002, mid - 0.09), (mid + 0.002, u + width - 0.074, mid + 0.09)):
        y0 = reveal + 0.03
        y1 = y0 + 0.045
        m.box((x0, y0, 0.02), (x0 + 0.07, y1, height), slot, bevel=0.003)
        m.box((x1 - 0.07, y0, 0.02), (x1, y1, height), slot, bevel=0.003)
        m.box((x0 + 0.07, y0, height - 0.08), (x1 - 0.07, y1, height), slot, bevel=0.003)
        m.box((x0 + 0.07, y0, 0.02), (x1 - 0.07, y1, 0.22), slot, bevel=0.003)
        m.box((x0 + 0.065, y0 + 0.02, 0.215), (x1 - 0.065, y0 + 0.025, height - 0.075), GLASS)
        m.cyl((hx, y0 - 0.05, 0.75), (hx, y0 - 0.05, 1.35), 0.014, pulls, segs=8)
        for z in (0.80, 1.30):
            m.cyl((hx, y0 - 0.05, z), (hx, y0 + 0.002, z), 0.008, pulls, segs=6)
    return {"slots": _slots(m), "opening": Opening(u, width, 0.0, top, "door, glazed pair")}


def boarded_opening(m, u, width, sill, head, battens=2, slot="Boarding_Ply"):
    """An opening closed with plywood: a sheet fixed over the face, 50 mm past each side, and horizontal battens."""
    m.box((u - 0.05, -0.03, sill - 0.05), (u + width + 0.05, -0.012, head + 0.05), slot, bevel=0.003)
    for i in range(battens):
        z = sill + (head - sill) * (i + 1) / (battens + 1)
        m.box((u - 0.03, -0.055, z - 0.04), (u + width + 0.03, -0.03, z + 0.04), slot, bevel=0.003)
    return {"slots": _slots(m), "opening": Opening(u, width, sill, head, "boarded")}


def wall_lamp(m, u, z, lit=False, arm=0.32):
    """A cast-iron bracket lamp on the face at u, lantern bottom at z: a wall plate, a scrolled arm (a bar), a
    four-sided lantern whose glass is Emit_Lamp_Warm (the glowing part), a cap."""
    m.box((u - 0.06, -0.02, z + 0.25), (u + 0.06, 0.01, z + 0.50), IRON, bevel=0.004)
    m.bar((u, -0.01, z + 0.45), (u, -arm, z + 0.45), 0.025, 0.02, IRON)
    m.bar((u, -0.01, z + 0.30), (u, -arm * 0.6, z + 0.45), 0.02, 0.015, IRON)
    c = -arm
    m.box((u - 0.10, c - 0.10, z), (u + 0.10, c + 0.10, z + 0.03), IRON)
    m.box((u - 0.085, c - 0.085, z + 0.03), (u + 0.085, c + 0.085, z + 0.30), "Emit_Lamp_Warm")
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((u + sx * 0.095 - 0.01, c + sy * 0.095 - 0.01, z + 0.03), (u + sx * 0.095 + 0.01,
                  c + sy * 0.095 + 0.01, z + 0.30), IRON)
    SH.lathe(m, [(0.14, z + 0.30), (0.14, z + 0.33), (0.0, z + 0.45)], IRON, segs=4, phase=math.pi / 4,
             at=Matrix.Translation((u, c, 0.0)))
    return {"slots": _slots(m), "emitter": "Emit_Lamp_Warm", "lit": lit}

# ---------------------------------------------------------------- roofs

def _tiles(m, p0, p1, r=0.11, slot="Clay_Ridge", sink=0.035):
    """Half-round clay ridge or hip tiles from p0 to p1 (a cylinder sunk `sink` into the roof), with a joint ring
    every 0.45 m."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0)
    ln = d.length
    n = max(1, int(ln / 0.45))
    down = Vector((0, 0, -sink))
    m.cyl(p0 + down, p1 + down, r, slot, segs=10)
    for i in range(1, n):
        q = p0 + d * (i / n) + down
        m.cyl(q - d.normalized() * 0.015, q + d.normalized() * 0.015, r + 0.008, slot, segs=10)


def gable_roof(m, length, depth, eaves_z, ridge_z, overhang=0.20, verge=0.08, t=0.06, ridge=True,
               ends=("plain", "plain"), wall_material="brick", wall_t=WALL_T, soffit=True):
    """A slate gable roof over u = 0..length, y = 0..depth (front wall face y = 0, back y = depth), ridge along u at
    y = depth / 2 and ridge_z, the slope's top surface at eaves_z above each wall face, `overhang` past the walls
    and `verge` past the ends; slates are material. ridge: clay ridge tiles. ends: per end (u = 0, u = length)
    'plain' (abuts a neighbour), 'gable' (a gable wall of wall_material fills the triangle) or 'coped' (the gable
    wall rises 0.25 m above the slates under a stone coping, and the slates stop at it). Returns the pitch."""
    half = depth / 2
    p = math.atan2(ridge_z - eaves_z, half)
    tp, cp = math.tan(p), math.cos(p)
    e_hi = eaves_z - overhang * tp
    tv = t / cp
    outline = [(-overhang, e_hi - tv), (half, ridge_z - tv), (depth + overhang, e_hi - tv),
               (depth + overhang, e_hi), (half, ridge_z), (-overhang, e_hi)]
    x0 = 0.0 if ends[0] == "coped" else -verge
    x1 = length if ends[1] == "coped" else length + verge
    SH.plate(m, outline, 0.0, x1 - x0, SLATE, at=_yz_frame(x0))
    if soffit and overhang > 0.05:
        for ya, yb in ((-overhang, 0.0), (depth, depth + overhang)):
            m.box((x0, ya, e_hi - tv - 0.03), (x1, yb, e_hi - tv), DARK)
    if ridge:
        _tiles(m, (x0, half, ridge_z), (x1, half, ridge_z))
    for i, kind in enumerate(ends):
        if kind == "plain":
            continue
        u = 0.0 if i == 0 else length
        inward = i == 0
        if kind == "gable":     # under the slates: the triangle stops 5 mm below the sheet's underside
            gable_wall(m, depth, eaves_z - tv - 0.005, ridge_z - tv - 0.005, wall_material, wall_t, u, inward)
        else:
            coped_gable(m, depth, eaves_z, ridge_z, u, inward, wall_material, wall_t)
    return {"slots": _slots(m), "pitch_deg": math.degrees(p)}


def coped_gable(m, depth, eaves_z, ridge_z, u, inward=True, material="brick", t=WALL_T, rise=0.25, coping=0.42):
    """A gable wall rising `rise` above the slates, with stone kneelers at the eaves and a stone coping along both
    rakes: the wall plane at u (thickness t into +u when inward)."""
    slot = WALL_SLOT.get(material, material)
    half = depth / 2
    p = math.atan2(ridge_z - eaves_z, half)
    rv = rise / math.cos(p)
    tri = [(0.0, eaves_z), (depth, eaves_z), (depth, eaves_z + rv), (half, ridge_z + rv), (0.0, eaves_z + rv)]
    x0 = u if inward else u - t
    SH.plate(m, tri, 0.0, t, slot, at=_yz_frame(x0))
    xc = x0 + t / 2
    for y0, z0, y1, z1 in ((0.0, eaves_z + rv, half, ridge_z + rv), (depth, eaves_z + rv, half, ridge_z + rv)):
        m.bar((xc, y0, z0 + 0.04), (xc, y1, z1 + 0.04), coping, 0.08, STONE, bevel=0.008)
    for y in (0.0, depth):
        m.box((xc - coping / 2, y - 0.08 if y == 0 else y - 0.30, eaves_z - 0.10),
              (xc + coping / 2, y + 0.30 if y == 0 else y + 0.08, eaves_z + rv + 0.08), STONE, bevel=0.008)
    return {"slots": _slots(m)}


def hip_roof(m, length, depth, eaves_z, ridge_z, overhang=0.20, ends=("hip", "hip"), ridge=True, soffit=DARK):
    """A slate roof over u = 0..length, y = 0..depth with a hip at each end marked 'hip' (equal pitch all round,
    a gable end otherwise: a vertical end face of slate, to be covered by a gable_wall), clay ridge and hip tiles.
    A solid wedge: its underside is the soffit (slot `soffit`). Returns the pitch."""
    half = depth / 2
    p = math.atan2(ridge_z - eaves_z, half)
    tp = math.tan(p)
    ez = eaves_z - overhang * tp
    o = overhang
    run = half + o
    xa = -o + run if ends[0] == "hip" else -o
    xb = length + o - run if ends[1] == "hip" else length + o
    if xb < xa:
        xa = xb = (length) / 2
    vs = [m._vert(c, True) for c in ((-o, -o, ez), (length + o, -o, ez), (length + o, depth + o, ez),
                                     (-o, depth + o, ez), (xa, half, ridge_z), (xb, half, ridge_z))]
    faces = [((0, 1, 5, 4), SLATE), ((2, 3, 4, 5), SLATE), ((3, 2, 1, 0), soffit)]
    faces.append(((3, 0, 4), SLATE))
    faces.append(((1, 2, 5), SLATE))
    for idx, slot in faces:
        f = m.bm.faces.new([vs[i] for i in idx])
        f.material_index = m.slot(slot)
    m.parts += 1
    if ridge and xb - xa > 0.05:
        _tiles(m, (xa, half, ridge_z), (xb, half, ridge_z))
    for i, kind in enumerate(ends):
        if kind != "hip":
            continue
        r = (xa, half, ridge_z) if i == 0 else (xb, half, ridge_z)
        for c in (((-o, -o, ez), (-o, depth + o, ez)) if i == 0 else ((length + o, -o, ez), (length + o, depth + o, ez))):
            _tiles(m, c, r, r=0.09, sink=0.03)
    return {"slots": _slots(m), "pitch_deg": math.degrees(p)}


def lead_valley(m, p0, p1, width=0.35, t=0.012):
    """A lead valley (or flashing) strip from p0 to p1 lying on the roof, `width` across."""
    m.bar(p0, p1, width, t, "Lead_Sheet")
    return {"slots": _slots(m)}


# ---------------------------------------------------------------- chimneys and rainwater

def chimney(m, x, y, base_z, top_z, width=1.20, depth=0.60, pots=4, material="brick", pot_h=0.60, pot_r=0.13):
    """A brick chimney stack centred at (x, y) from base_z (start it inside the roof) to top_z (the top of its stone
    flaunching), two oversailing brick courses, and 2, 3, 4 or 6 clay pots (6: two rows of 3) on top; pots run along
    the longer side."""
    slot = WALL_SLOT.get(material, material)
    w2, d2 = width / 2, depth / 2
    m.box((x - w2, y - d2, base_z), (x + w2, y + d2, top_z - 0.30), slot)
    m.box((x - w2 - 0.05, y - d2 - 0.05, top_z - 0.30), (x + w2 + 0.05, y + d2 + 0.05, top_z - 0.22), slot)
    m.box((x - w2, y - d2, top_z - 0.22), (x + w2, y + d2, top_z - 0.15), slot)
    m.box((x - w2 - 0.05, y - d2 - 0.05, top_z - 0.15), (x + w2 + 0.05, y + d2 + 0.05, top_z - 0.07), slot)
    m.box((x - w2 + 0.02, y - d2 + 0.02, top_z - 0.07), (x + w2 - 0.02, y + d2 - 0.02, top_z), STONE, bevel=0.02)
    along_x = width >= depth
    rows = 2 if pots == 6 else 1
    per = pots // rows
    span = (width if along_x else depth) - 0.3
    prof = [(0.0, 0.0), (pot_r, 0.0), (pot_r * 0.85, pot_h * 0.78), (pot_r * 0.95, pot_h * 0.84),
            (pot_r * 0.95, pot_h), (pot_r * 0.72, pot_h), (pot_r * 0.72, pot_h - 0.08), (0.0, pot_h - 0.08)]
    for r in range(rows):
        off = 0.0 if rows == 1 else (-0.14 if r == 0 else 0.14)
        for i in range(per):
            s = -span / 2 + span * (i + 0.5) / per
            px, py = (x + s, y + off) if along_x else (x + off, y + s)
            SH.lathe(m, prof, "Clay_Pot", segs=10, at=Matrix.Translation((px, py, top_z - 0.01)))
    return {"slots": _slots(m), "pots": pots}


def gutter(m, u0, u1, z, proj=0.0, size=0.115, t=0.006):
    """A cast-iron gutter (a U section `size` square) along the eaves from u0 to u1, its top at z, hung in front of
    y = -proj (the eaves line)."""
    y1 = -proj
    y0 = y1 - size
    outline = [(y0, z - size), (y1, z - size), (y1, z), (y1 - t, z), (y1 - t, z - size + t), (y0 + t, z - size + t),
               (y0 + t, z), (y0 - 0.008, z), (y0 - 0.008, z - 0.012), (y0, z - 0.012)]
    SH.plate(m, outline, 0.0, u1 - u0, IRON, at=_yz_frame(u0))
    for x in (u0, u1):
        m.box((x - 0.004 if x == u0 else x - 0.004, y0, z - size), (x + 0.004, y1, z - 0.01), IRON)
    return {"slots": _slots(m), "outlet_y": (y0 + y1) / 2}


def downpipe(m, u, z_top, z_bot=0.0, off=0.05, r=0.038, gutter_y=None, shoe=True):
    """A cast-iron downpipe at u, `off` clear of the face, from z_bot to z_top: pipe, ears every 1.8 m, a shoe at
    the foot and, when gutter_y is given, an offset bend up to the gutter outlet at that y."""
    y = -off - r
    top = z_top if gutter_y is None else z_top - 0.30
    m.cyl((u, y, z_bot + (0.12 if shoe else 0.0)), (u, y, top), r, IRON, segs=10)
    k = 1
    while z_bot + 1.8 * k < top - 0.1:
        z = z_bot + 1.8 * k
        m.box((u - r - 0.03, y - 0.012, z - 0.04), (u + r + 0.03, 0.01, z + 0.04), IRON)
        k += 1
    if shoe:
        m.cyl((u, y, z_bot + 0.13), (u, y - 0.10, z_bot + 0.03), r, IRON, segs=10)
    if gutter_y is not None:
        m.cyl((u, y, top - 0.02), (u, gutter_y, z_top - 0.12), r, IRON, segs=10)
        m.cyl((u, gutter_y, z_top - 0.14), (u, gutter_y, z_top - 0.10), r * 0.8, IRON, segs=10)
    return {"slots": _slots(m)}