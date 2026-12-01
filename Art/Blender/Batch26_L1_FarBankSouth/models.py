"""Model builders of Batch26_L1_FarBankSouth. Each builder works in level-aligned Blender coordinates
(x = level x east, y = level z north, z = level y up) and pushes a translation so the mesh is stored about its pivot
(plan centre of its footprint, on its base). LEVEL_L1.md 12.1 and docs/level/L1_block.json give every position."""

import math
import random

from mathutils import Matrix, Vector

from drylib import geo
from drylib import shapes as S
import kit as K

BR, ST, SL, RIDGE, POT = "Brick_RedBrown", "Stone_Dressed", "Slate_Roof", "Clay_Ridge", "Clay_Pot"
LEAD, TD, TL, GL, IRON = "Lead_Sheet", "Timber_Painted_Dark", "Timber_Painted_Light", "Glass_Window", "Cast_Iron_Black"
QUAY, FLAG, WATER, LIT, LAMP = "Stone_Quay", "Stone_Flag", "Water_Canal", "Emit_Window_Warm", "Emit_Lamp_Warm"
AUT, GRN, BARK, SETT, GRASS = "Foliage_Autumn", "Foliage_Green", "Bark", "Setts_Gravel", "Grass_Wet"

PREFIX = "SM_L1_FarBankSouth_"


def new(name, pivot, ids, kind="architecture", role="", solid=True, note=""):
    m = geo.Model(PREFIX + name, kind=kind, role=role)
    m.pivot = Vector(pivot)
    m.ids = ids
    m.solid = solid
    m.note = note
    m.instances = [(ids[0], tuple(pivot), 0.0)]
    m.lights = []
    m.lit_windows = 0
    m.push(Matrix.Translation(-m.pivot))
    return m


def inserts(m, frame, rows, rec=0.18, frame_slot=TD, sill=ST, cols=3, prow=3, door_slot=TD, iron=IRON):
    for row in rows:
        for o in row:
            k = o["kind"]
            if k in ("window", "door") and o.get("ring", True):
                K.arch_ring(m, frame, o, BR)
            if k == "window":
                m.lit_windows += 1 if o["lit"] else 0
                K.window(m, frame, o, rec, o.get("frame", frame_slot), LIT if o["lit"] else GL, sill,
                         cols=o.get("cols", cols), rows=o.get("rows", prow))
            elif k == "door":
                K.door(m, frame, o, rec, o.get("leaf", door_slot), iron, leaves=o.get("leaves", 2),
                       ledges=o.get("ledges", 3))


def gable_lines(width, eaves, ridge, apex_u):
    """Half-planes of a gable whose ridge (height ridge) is at u = apex_u, eaves at u = 0 and u = width."""
    return [((ridge - eaves) / apex_u, eaves), (-(ridge - eaves) / (width - apex_u), eaves + (ridge - eaves) * width / (width - apex_u))]


# ---------------------------------------------------------------- B17 east warehouse (and O60)

def east_warehouse():
    m = new("EastWarehouse", (8.9, -33.5, -2.2), ["B17", "O60"], role="East warehouse rising from the water, four "
            "arched loading doors at the waterline (O60), three storeys of small-paned windows, slate roof")
    t, base, eaves, ridge = 0.45, -2.6, 8.5, 11.0
    xe = 12.82
    centres = [6.875, 8.225, 9.575, 10.925]
    lit = {(1, 8.225), (2, 10.925)}
    rows = [[K.op(xe - c - 0.5, xe - c + 0.5, -1.9, 0.35, 0.85, "door") for c in centres]]
    for r, (s, sp, cr) in enumerate([(1.9, 3.15, 3.4), (4.3, 5.55, 5.8), (6.6, 7.7, 7.95)], start=1):
        rows.append([K.op(xe - c - 0.475, xe - c + 0.475, s, sp, cr, "window", lit=(r, c) in lit) for c in centres])
    f = K.wall(m, (xe, -27.0, 0.0), (0, 1, 0), xe - 5.0, base, eaves, rows, t, BR)
    inserts(m, f, rows)
    # west face: a door onto the end of the towpath and one window column near the canal
    wrows = [[K.op(0.8, 1.8, -1.5, 0.4, 0.6, "door", leaves=1)],
             [K.op(0.85, 1.65, 1.9, 3.15, 3.4, "window")], [K.op(0.85, 1.65, 4.3, 5.55, 5.8, "window")],
             [K.op(0.85, 1.65, 6.6, 7.7, 7.95, "window")]]
    f = K.wall(m, (5.0, -27.0, 0.0), (-1, 0, 0), 13.0, base, ridge, wrows, t, BR, gable_lines(13.0, eaves, ridge, 6.5))
    inserts(m, f, wrows)
    # east face on the viaduct line (hidden behind the viaduct) and the south face: plain
    L = math.hypot(2.6, 13.0)
    K.wall(m, (10.22, -40.0, 0.0), (13.0 / L, -2.6 / L), L, base, ridge, [], t, BR, gable_lines(L, eaves, ridge, L / 2))
    K.wall(m, (5.0, -40.0, 0.0), (0, -1, 0), 10.22 - 5.0, base, eaves, [], t, BR)
    # roof
    k = (ridge - eaves) / 6.5
    ov = 0.3
    fn = K.slab(m, [(4.85, -27.0 + ov, eaves - ov * k), (12.82 + 0.06 + 0.15, -27.0 + ov, eaves - ov * k),
                    (11.52 + 0.15, -33.5, ridge), (4.85, -33.5, ridge)], 0.12, SL)
    K.slab(m, [(4.85, -33.5, ridge), (11.52 + 0.15, -33.5, ridge), (10.22 + 0.09, -40.0 - ov, eaves - ov * k),
               (4.85, -40.0 - ov, eaves - ov * k)], 0.12, SL)
    m.cyl((4.85, -33.5, ridge + 0.1), (11.67, -33.5, ridge + 0.1), 0.13, RIDGE, segs=6)
    for x in (5.8, 7.0, 8.2, 9.4, 10.6):
        K.rooflight(m, fn, (x, -29.6, 0.0), 0.6, 0.9, 0.12, LEAD, GL)
    K.chimney(m, 5.8, -33.5, 1.2, 0.8, ridge - 0.6, 12.6, BR, ST, POT, pots=2)
    K.gutter(m, (4.85, -26.62, eaves - ov * k - 0.05), (12.98, -26.62, eaves - ov * k - 0.05), IRON)
    for x in (5.3, 12.5):
        m.cyl((x, -26.9, eaves - ov * k - 0.05), (x, -26.9, -1.85), 0.045, IRON, segs=6)
    # stone string course at the first floor and a plinth band at the waterline
    m.box((5.0, -27.06, 1.35), (12.82, -26.98, 1.5), ST)
    m.box((5.0, -27.1, -2.6), (12.82, -26.98, -1.95), "Stone_Quay")
    m.lamps = [(5.6, -27.0, 0.6), (8.9, -27.0, 0.6), (12.2, -27.0, 0.6)]
    return m


# ---------------------------------------------------------------- B18 link block

def link_block():
    m = new("LinkBlock", (4.3, -33.75, -1.5), ["B18"], role="One-bay link block between the warehouses, mono-pitch roof")
    t, base = 0.35, -1.6
    rows = [[K.op(0.25, 1.15, -1.5, 0.5, 0.72, "door", leaves=1)], [K.op(0.35, 1.05, 2.1, 3.2, 3.42, "window")],
            [K.op(0.35, 1.05, 4.4, 5.5, 5.72, "window")]]
    f = K.wall(m, (5.0, -29.5, 0.0), (0, 1, 0), 1.4, base, 6.6, rows, t, BR)
    inserts(m, f, rows, cols=2)
    K.wall(m, (3.6, -38.0, 0.0), (0, -1, 0), 1.4, base, 8.2, [], t, BR)
    k = 1.6 / 8.5
    fr = K.slab(m, [(3.55, -29.25, 6.6 - 0.25 * k), (5.0, -29.25, 6.6 - 0.25 * k), (5.0, -38.1, 8.2 + 0.1 * k),
                    (3.55, -38.1, 8.2 + 0.1 * k)], 0.12, SL)
    K.rooflight(m, fr, (4.3, -31.5, 7.0), 0.55, 0.8, 0.12, LEAD, GL)
    K.gutter(m, (3.55, -29.2, 6.5), (5.0, -29.2, 6.5), IRON)
    return m

# ---------------------------------------------------------------- B19 gabled warehouse (and O61)

def gabled_warehouse():
    m = new("GabledWarehouse", (1.05, -35.25, -1.5), ["B19", "O61"], role="Gabled warehouse, gable end to the canal: "
            "arched loading door (O61), two arched windows a storey, loft opening, wall lamp")
    t, base, eaves, ridge = 0.45, -1.6, 8.0, 11.0
    xe = 3.6

    def u(x0, x1):
        return xe - x1, xe - x0

    rows = [[K.op(*u(0.1, 2.0), -1.5, 0.7, 1.2, "door"), K.op(*u(2.75, 3.3), -0.2, 0.7, 0.85, "window", cols=2, rows=2)],
            [K.op(*u(-0.7, 0.3), 2.3, 3.6, 3.95, "window"), K.op(*u(1.8, 2.8), 2.3, 3.6, 3.95, "window")],
            [K.op(*u(-0.7, 0.3), 5.0, 6.3, 6.65, "window"), K.op(*u(1.8, 2.8), 5.0, 6.3, 6.65, "window")],
            [K.op(*u(0.45, 1.65), 8.35, 9.35, 9.65, "door", ledges=2)]]
    f = K.wall(m, (xe, -29.5, 0.0), (0, 1, 0), 5.1, base, ridge, rows, t, BR, gable_lines(5.1, eaves, ridge, 2.55))
    inserts(m, f, rows)
    wrows = [[K.op(a, a + 0.8, -0.2, 0.75, 0.9, "window", cols=2) for a in (2.0, 5.3, 8.6)],
             [K.op(a, a + 0.9, 2.3, 3.6, 3.9, "window") for a in (2.0, 5.3, 8.6)],
             [K.op(a, a + 0.9, 5.0, 6.3, 6.6, "window") for a in (2.0, 5.3, 8.6)]]
    f = K.wall(m, (-1.5, -29.5, 0.0), (-1, 0, 0), 11.5, base, eaves, wrows, t, BR)
    inserts(m, f, wrows)
    K.wall(m, (3.6, -41.0, 0.0), (1, 0, 0), 11.5, base, eaves, [], t, BR)
    K.wall(m, (-1.5, -41.0, 0.0), (0, -1, 0), 5.1, base, ridge, [], t, BR, gable_lines(5.1, eaves, ridge, 2.55))
    k = (ridge - eaves) / 2.55
    ov, vg = 0.3, 0.2
    ye, ys = -29.5 + vg, -41.0 - vg
    K.slab(m, [(-1.5 - ov, ye, eaves - ov * k), (-1.5 - ov, ys, eaves - ov * k), (1.05, ys, ridge), (1.05, ye, ridge)],
           0.12, SL)
    K.slab(m, [(1.05, ye, ridge), (1.05, ys, ridge), (3.6 + ov, ys, eaves - ov * k), (3.6 + ov, ye, eaves - ov * k)],
           0.12, SL)
    m.cyl((1.05, ye, ridge + 0.1), (1.05, ys, ridge + 0.1), 0.13, RIDGE, segs=6)
    # barge boards on the canal gable
    for x0, x1 in ((-1.5 - ov, 1.05), (3.6 + ov, 1.05)):
        z0 = eaves - ov * k - 0.12
        m.bar((x0, ye - 0.03, z0), (x1, ye - 0.03, ridge - 0.12), 0.22, 0.04, TD, up=(0, 1, 0))
    for x in (-1.5 - ov + 0.05, 3.6 + ov - 0.05):
        K.gutter(m, (x, ye, eaves - ov * k - 0.05), (x, ys, eaves - ov * k - 0.05), IRON)
    m.cyl((-1.75, -29.75, eaves - ov * k - 0.05), (-1.75, -29.75, -1.45), 0.045, IRON, segs=6)
    m.lamps = [(2.35, -29.5, 1.6)]
    return m


# ---------------------------------------------------------------- B16 far-bank terrace

def terrace():
    m = new("Terrace", (-9.0, -36.2, -0.5), ["B16"], role="Terrace of two two-storey houses, backs to the water: slate "
            "roof, three chimney stacks with clay pots, rooflights, sash windows (two back windows lit)")
    t, base, eaves, ridge = 0.3, -0.6, 5.3, 8.0
    rows = [[], []]
    lit = {("E", 0, 1), ("W", 1, 1)}
    for name, uo in (("E", 0.0), ("W", 5.0)):
        rows[0].append(K.op(uo + 0.6, uo + 1.5, -0.5, 1.55, 1.7, "door", leaves=1, leaf=TD))
        rows[0].append(K.op(uo + 2.6, uo + 3.6, 0.35, 1.5, 1.62, "window", lit=(name, 0, 1) in lit, frame=TL,
                            cols=2, rows=2))
        rows[1].append(K.op(uo + 0.8, uo + 1.7, 2.75, 4.25, 4.37, "window", lit=(name, 1, 0) in lit, frame=TL,
                            cols=2, rows=2))
        rows[1].append(K.op(uo + 2.9, uo + 3.8, 2.75, 4.25, 4.37, "window", lit=(name, 1, 1) in lit, frame=TL,
                            cols=2, rows=2))
    f = K.wall(m, (-4.0, -32.2, 0.0), (0, 1, 0), 10.0, base, eaves, rows, t, BR)
    inserts(m, f, rows, rec=0.12)
    frows = [[], []]
    for uo in (0.0, 5.0):
        frows[0].append(K.op(uo + 0.6, uo + 1.5, -0.5, 1.6, 1.75, "door", leaves=1, frame=TL))
        frows[0].append(K.op(uo + 2.4, uo + 3.8, 0.3, 1.6, 1.72, "window", frame=TL, cols=3, rows=2))
        frows[1].append(K.op(uo + 0.8, uo + 1.7, 2.75, 4.25, 4.37, "window", frame=TL, cols=2, rows=2))
        frows[1].append(K.op(uo + 2.9, uo + 3.8, 2.75, 4.25, 4.37, "window", frame=TL, cols=2, rows=2))
    f = K.wall(m, (-14.0, -40.2, 0.0), (0, -1, 0), 10.0, base, eaves, frows, t, BR)
    inserts(m, f, frows, rec=0.12)
    K.wall(m, (-14.0, -32.2, 0.0), (-1, 0, 0), 8.0, base, ridge, [], t, BR, gable_lines(8.0, eaves, ridge, 4.0))
    K.wall(m, (-4.0, -40.2, 0.0), (1, 0, 0), 8.0, base, ridge, [], t, BR, gable_lines(8.0, eaves, ridge, 4.0))
    k = (ridge - eaves) / 4.0
    ov, vg = 0.25, 0.12
    xw, xe = -14.0 - vg, -4.0 + vg
    fn = K.slab(m, [(xw, -32.2 + ov, eaves - ov * k), (xe, -32.2 + ov, eaves - ov * k), (xe, -36.2, ridge),
                    (xw, -36.2, ridge)], 0.1, SL)
    K.slab(m, [(xw, -36.2, ridge), (xe, -36.2, ridge), (xe, -40.2 - ov, eaves - ov * k), (xw, -40.2 - ov, eaves - ov * k)],
           0.1, SL)
    m.cyl((xw, -36.2, ridge + 0.08), (xe, -36.2, ridge + 0.08), 0.12, RIDGE, segs=6)
    for x in (-12.2, -7.4, -5.6):
        K.rooflight(m, fn, (x, -34.0, 0.0), 0.55, 0.75, 0.1, LEAD, GL)
    K.chimney(m, -13.4, -37.0, 1.2, 0.9, 7.2, 9.6, BR, ST, POT, pots=3)
    K.chimney(m, -9.0, -36.2, 1.4, 0.7, 7.7, 9.6, BR, ST, POT, pots=4)
    K.chimney(m, -11.5, -33.6, 0.6, 0.7, 6.0, 7.2, BR, ST, POT, pots=0)
    for y in (-32.2 + ov + 0.05, -40.2 - ov - 0.05):
        K.gutter(m, (xw, y, eaves - ov * k - 0.05), (xe, y, eaves - ov * k - 0.05), IRON)
    for x in (-13.75, -9.0, -4.25):
        m.cyl((x, -32.1, eaves - ov * k - 0.05), (x, -32.1, -0.45), 0.04, IRON, segs=6)
    return m

# ---------------------------------------------------------------- walls and ground

def ivy(m, x, y, z, w, h, seed, depth=0.12, face=1):
    K.blob(m, (x, y + face * depth * 0.4, z), (w / 2, depth, h / 2), GRN, sub=2, amp=0.3, freq=1.4, seed=seed)


def water_wall():
    m = new("WaterWall", (-9.5, -27.2, -1.5), ["P75"], role="Low brick wall at the water's edge of the towpath, "
            "brick-on-edge coping, ivy")
    m.box((-24.0, -27.375, -1.55), (5.0, -27.025, -0.68), BR, skip=("-z",))
    m.box((-24.0, -27.395, -0.68), (5.0, -27.005, -0.6), BR)
    for i, (x, w) in enumerate(((-21.0, 2.2), (-15.5, 1.6), (-8.0, 2.6), (-1.0, 1.4), (2.6, 1.8))):
        ivy(m, x, -27.0, -1.05, w, 0.8, i * 1.7)
    return m


def garden_walls():
    m = new("GardenWalls", (-9.0, -29.7, -1.5), ["P76"], role="Garden walls of the terrace with two boarded doors, "
            "cross walls between the yards, garden ground and shrubs")
    rows = [[K.op(2.0, 2.9, -1.5, 0.25, 0.25, "door", leaves=1, ledges=3),
             K.op(7.0, 7.9, -1.5, 0.25, 0.25, "door", leaves=1, ledges=3)]]
    f = K.wall(m, (-4.0, -29.55, 0.0), (0, 1, 0), 10.0, -1.6, 0.42, rows, 0.3, BR)
    inserts(m, f, rows, rec=0.1)
    m.box((-14.0, -29.87, 0.42), (-4.0, -29.53, 0.5), BR)
    for x in (-14.0, -9.125, -4.25):
        m.box((x, -32.2, -1.5), (x + 0.25, -29.85, 0.22), BR, skip=("-z",))
        m.box((x - 0.02, -32.2, 0.22), (x + 0.27, -29.85, 0.3), BR)
    m.box((-13.75, -32.2, -1.5), (-4.25, -29.85, -0.5), GRASS, skip=("-z",))
    for i, (x, y, z, r) in enumerate(((-5.2, -31.1, 0.0, (1.1, 0.8, 1.0)), (-7.6, -31.6, -0.1, (0.9, 0.6, 0.9)),
                                      (-10.6, -31.0, 0.1, (1.0, 0.8, 1.1)), (-12.9, -31.4, 0.0, (0.8, 0.7, 1.0)))):
        K.shrub(m, (x, y, -0.5), (r[0], r[1], r[2] * 0.8), random.Random(i), [GRN, AUT] if i % 2 else [GRN], n=4)
    ivy(m, -4.9, -29.55, -0.4, 1.4, 1.5, 11.0)
    ivy(m, -12.6, -29.55, -0.6, 1.8, 1.2, 12.0)
    return m


def gate_wall():
    m = new("GateWall", (-15.75, -29.7, -1.5), ["P77"], role="Gate wall between the corner warehouse and the terrace, "
            "pair of boarded yard gates")
    rows = [[K.op(1.05, 3.45, -1.5, 1.05, 1.05, "door", leaves=2, ledges=3)]]
    f = K.wall(m, (-13.5, -29.5, 0.0), (0, 1, 0), 4.5, -1.6, 1.78, rows, 0.4, BR)
    inserts(m, f, rows, rec=0.12)
    m.box((-18.0, -29.92, 1.78), (-13.5, -29.48, 1.9), BR)
    ivy(m, -17.4, -29.5, 0.6, 1.0, 2.2, 21.0)
    # yard workshop at the back of the yard (closes the view over the gate wall between B20 and the terrace)
    wr = [[K.op(1.2, 2.1, -1.5, 0.6, 0.75, "door", leaves=1), K.op(2.6, 3.4, 0.0, 1.0, 1.12, "window", cols=2)]]
    f = K.wall(m, (-14.0, -38.5, 0.0), (0, 1, 0), 4.0, -1.6, 3.8, wr, 0.3, BR)
    inserts(m, f, wr, rec=0.12)
    K.wall(m, (-18.0, -42.0, 0.0), (0, -1, 0), 4.0, -1.6, 3.8, [], 0.3, BR)
    K.wall(m, (-14.0, -42.0, 0.0), (1, 0, 0), 3.5, -1.6, 5.6, [], 0.3, BR, gable_lines(3.5, 3.8, 5.6, 1.75))
    K.wall(m, (-18.0, -38.5, 0.0), (-1, 0, 0), 3.5, -1.6, 5.6, [], 0.3, BR, gable_lines(3.5, 3.8, 5.6, 1.75))
    kk = 1.8 / 1.75
    K.slab(m, [(-18.1, -38.25, 3.8 - 0.25 * kk), (-13.9, -38.25, 3.8 - 0.25 * kk), (-13.9, -40.25, 5.6),
               (-18.1, -40.25, 5.6)], 0.1, SL)
    K.slab(m, [(-18.1, -40.25, 5.6), (-13.9, -40.25, 5.6), (-13.9, -42.25, 3.8 - 0.25 * kk),
               (-18.1, -42.25, 3.8 - 0.25 * kk)], 0.1, SL)
    m.cyl((-18.1, -40.25, 5.68), (-13.9, -40.25, 5.68), 0.11, RIDGE, segs=6)
    return m


def towpath():
    m = new("Towpath", (-10.8, -28.25, -1.5), ["G18"], role="Towpath of the south far bank: far quay wall above the "
            "water, stone edge, gravel and worn setts, grass at the edges; yard floor behind the gate wall")
    m.box((-26.5, -29.5, -2.6), (5.0, -27.0, -1.55), QUAY, faces={"+z": SETT}, skip=("-z",))
    m.box((-26.5, -27.08, -1.62), (5.0, -26.94, -1.5), QUAY)
    m.box((-26.5, -27.5, -1.55), (5.0, -27.375, -1.49), GRASS)
    m.box((-26.5, -29.5, -1.55), (5.0, -29.32, -1.49), GRASS)
    m.box((-18.0, -42.0, -1.65), (-14.0, -29.9, -1.52), SETT, skip=("-z",))
    return m


# ---------------------------------------------------------------- trees

def gap_trees():
    m = new("GapTrees", (-2.75, -33.5, -1.5), ["P79"], role="Tall tree in rust leaf, half bare, with yellow and green "
            "shrubs under it in the gap between the terrace and the gabled warehouse; garden wall and an evergreen at "
            "the back of the gap")
    rng = random.Random(79)
    m.box((-4.0, -41.0, -1.6), (-1.5, -29.5, -1.35), GRASS, skip=("-z",))
    m.box((-4.0, -41.3, -1.5), (-1.5, -41.0, 1.1), BR, skip=("-z",))
    m.box((-4.02, -41.33, 1.1), (-1.48, -40.97, 1.2), BR)
    tips = K.tree(m, (-2.75, -34.5, -1.4), 12.0, BARK, rng, depth=5, trunk_frac=0.25, r0=0.3, squash=(0.95, 1.0),
                  kids=(2, 3), first=0.4)
    crng = random.Random(5)
    K.crown(m, tips, crng, [AUT, GRN], r=(0.7, 1.05), keep=0.45, lift=0.1)
    for i, (x, y, z) in enumerate(((-2.2, -31.5, 4.2), (-3.3, -33.0, 4.6), (-2.4, -35.5, 4.0), (-3.2, -37.5, 4.8),
                                   (-2.5, -39.0, 4.4), (-2.9, -34.2, 6.0))):
        K.blob(m, (x, y, z), (1.15, 1.4, 1.0), AUT, sub=2, amp=0.45, freq=1.3, seed=70 + i)
    srng = random.Random(51)
    K.shrub(m, (-2.75, -40.0, -1.35), (1.4, 1.0, 3.3), srng, [GRN, GRN, GRN, AUT], n=16)
    for i, (x, y, z) in enumerate(((-3.3, -39.6, 1.6), (-2.2, -39.8, 2.4), (-2.8, -38.6, 3.2), (-3.4, -40.3, 3.0),
                                   (-2.0, -40.4, 1.2), (-2.6, -37.2, 2.0), (-1.9, -40.5, 2.6), (-1.9, -39.2, 3.6))):
        K.blob(m, (x, y, z), (0.9, 0.8, 1.0), GRN if i % 3 else AUT, sub=2, amp=0.45, freq=1.5, seed=90 + i)
    for x, y, z, size, slots in ((-3.1, -37.6, -1.35, (1.0, 1.1, 1.4), [AUT, AUT, GRN]),
                                 (-2.1, -35.8, -1.35, (0.9, 0.9, 1.1), [AUT, GRN]),
                                 (-3.0, -32.8, -1.35, (1.0, 1.0, 1.0), [GRN, AUT, GRN]),
                                 (-2.2, -30.6, -1.35, (0.9, 0.8, 0.75), [GRN])):
        K.shrub(m, (x, y, z), size, srng, slots, n=6)
    return m

def bare_tree():
    m = new("BareTree", (-8.5, -45.0, -0.5), ["P80"], role="Tall bare tree behind the terrace: trunk and branches only",
            solid=True)
    rng = random.Random(80)
    K.tree(m, (-8.5, -45.0, -0.6), 14.0, BARK, rng, depth=6, trunk_frac=0.3, r0=0.32, kids=(2, 3), min_r=0.012,
           first=0.36)
    return m

# ---------------------------------------------------------------- P82 narrowboat (authored along +y, bow forward)

def narrowboat():
    m = new("Narrowboat", (0.0, 0.0, 0.0), ["P82"], kind="prop", role="Narrowboat moored in front of the gardens: "
            "black hull, red band, green cabin with brass-framed lit windows, roof rails, stove pipe, tiller and rudder")
    m.instances = [("P82", (-12.0, -25.8, -2.2), 90.0)]
    hull = [(-0.95, -8.5), (0.95, -8.5), (1.05, -8.25), (1.05, 5.5), (0.62, 7.6), (0.0, 8.5), (-0.62, 7.6),
            (-1.05, 5.5), (-1.05, -8.25)]
    S.plate(m, hull, -0.55, 0.38, "Paint_Boat_Black")
    S.plate(m, [(x * 1.02, y * 1.004) for x, y in hull], 0.38, 0.47, "Paint_Boat_Red")
    S.plate(m, hull, 0.47, 0.5, "Paint_Boat_Black")
    m.box((-0.93, -6.8, 0.5), (0.93, 4.4, 1.42), "Paint_Boat_Green", skip=("-z",))
    m.box((-0.98, -6.85, 1.42), (0.98, 4.45, 1.5), "Paint_Boat_Black")
    m.box((-0.94, -6.8, 1.28), (0.94, 4.4, 1.31), "Paint_Boat_Red")
    for y in (-5.4, -3.7, -2.0, -0.3, 1.4, 3.1):
        for sx in (1, -1):
            x0 = 0.93 * sx
            m.box((min(x0, x0 + 0.02 * sx), y - 0.32, 0.8), (max(x0, x0 + 0.02 * sx), y + 0.32, 1.2), "Brass_Aged")
            m.box((min(x0, x0 + 0.03 * sx), y - 0.26, 0.85), (max(x0, x0 + 0.03 * sx), y + 0.26, 1.15), LIT)
    for y0, y1 in ((4.4, 4.44), (-6.84, -6.8)):
        m.box((-0.42, y0, 0.52), (-0.02, y1, 1.36), TD)
        m.box((0.02, y0, 0.52), (0.42, y1, 1.36), TD)
    m.box((-0.5, 4.44, 0.5), (0.5, 5.4, 0.9), "Paint_Boat_Green")
    for sx in (1, -1):
        x = 0.85 * sx
        m.bar((x, -6.6, 1.6), (x, 4.2, 1.6), 0.035, 0.035, "Brass_Aged", up=(1, 0, 0))
        for y in (-6.4, -4.2, -2.0, 0.2, 2.4, 4.0):
            m.box((x - 0.02, y - 0.02, 1.5), (x + 0.02, y + 0.02, 1.59), "Brass_Aged")
    m.cyl((0.0, 3.0, 1.5), (0.0, 3.0, 2.05), 0.07, "Paint_Boat_Black", segs=8)
    m.cyl((0.0, 3.0, 1.95), (0.0, 3.0, 2.0), 0.078, "Brass_Aged", segs=8)
    m.box((-0.12, -1.0, 1.5), (0.12, -0.6, 1.62), "Brass_Aged")
    m.cyl((0.0, -8.55, 0.2), (0.0, -8.55, 0.95), 0.035, "Paint_Boat_Black", segs=6)
    m.bar((0.0, -8.55, 0.95), (0.0, -8.75, 1.15), 0.05, 0.05, "Paint_Boat_Black", up=(1, 0, 0))
    m.bar((0.0, -8.75, 1.15), (0.0, -7.2, 1.06), 0.04, 0.04, "Brass_Aged", up=(1, 0, 0))
    m.cyl((0.0, -7.3, 1.06), (0.0, -6.95, 1.06), 0.026, TL, segs=6)
    m.box((-0.03, -9.25, -0.55), (0.03, -8.6, 0.15), "Paint_Boat_Black")
    m.cyl((0.0, 8.52, 0.05), (0.0, 8.52, 0.3), 0.12, "Paint_Boat_Black", segs=8)
    m.box((-0.98, -8.6, 0.5), (0.98, -8.35, 0.62), "Brass_Aged")
    return m


# ---------------------------------------------------------------- P84 wall lamp (pivot on the wall, arm along +y)

def wall_lamp(placements):
    m = new("WallLamp", (0.0, 0.0, 0.0), ["P84"], kind="prop", role="Black bracket lantern on the warehouse walls, lit",
            solid=False)
    m.instances = placements
    m.box((-0.06, 0.0, -0.13), (0.06, 0.025, 0.13), IRON)
    m.bar((0.0, 0.02, 0.0), (0.0, 0.31, 0.0), 0.03, 0.03, IRON, up=(1, 0, 0))
    m.bar((0.0, 0.02, -0.11), (0.0, 0.2, 0.0), 0.022, 0.022, IRON, up=(1, 0, 0))
    m.box((-0.085, 0.215, 0.015), (0.085, 0.385, 0.05), IRON)
    m.box((-0.065, 0.235, 0.05), (0.065, 0.365, 0.27), LAMP)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = 0.068 * sx, 0.3 + 0.068 * sy
            m.box((cx - 0.012, cy - 0.012, 0.05), (cx + 0.012, cy + 0.012, 0.27), IRON)
    S.lathe(m, [(0.0, 0.0), (0.125, 0.0), (0.0, 0.11)], IRON, segs=4, phase=math.pi / 4,
            at=Matrix.Translation((0.0, 0.3, 0.27)))
    m.cyl((0.0, 0.3, 0.37), (0.0, 0.3, 0.43), 0.015, IRON, segs=6)
    m.light_offset = (0.0, 0.3, 0.16)
    return m


# ---------------------------------------------------------------- east end: O59, X08, G20, K15

SHEAR = Matrix(((1.0, 0.2, 0.0, 18.22), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
ALONG = S.frame((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))      # plate x = y, plate y = z, extrude along +x


def ccw(poly):
    return poly if K.area(poly) > 0 else list(reversed(poly))


def ring(y0, y1, vs, vc, w, n=14):
    inner = K.arc(y0, y1, vs, vc, n)
    s, h = (y1 - y0) / 2, vc - vs
    r = (s * s + h * h) / (2 * h)
    yc, cz = (y0 + y1) / 2, vc - r
    outer = [(yc + (p[0] - yc) * (r + w) / r, cz + (p[1] - cz) * (r + w) / r) for p in reversed(inner)]
    return ccw(inner + outer)


def voussoirs(m, y0, y1, vs, vc, w, a0, a1, n, slot, gap=0.014):
    """Separate stone voussoirs round a segmental arch (plate x = y, plate y = z, extruded along a)."""
    s, h = (y1 - y0) / 2, vc - vs
    r = (s * s + h * h) / (2 * h)
    yc, cz = (y0 + y1) / 2, vc - r
    t0 = math.atan2(vs - cz, s)
    span = math.pi - 2 * t0
    for i in range(n):
        ta = t0 + span * i / n + gap / r
        tb = t0 + span * (i + 1) / n - gap / r
        ww = w * (1.18 if i == n // 2 else 1.0)
        pts = [(yc + r * math.cos(ta), cz + r * math.sin(ta)), (yc + r * math.cos(tb), cz + r * math.sin(tb)),
               (yc + (r + ww) * math.cos(tb), cz + (r + ww) * math.sin(tb)),
               (yc + (r + ww) * math.cos(ta), cz + (r + ww) * math.sin(ta))]
        S.plate(m, ccw(pts), a0 - (0.02 if i == n // 2 else 0.0), a1, slot, at=ALONG)


def canal_arch():
    m = new("CanalArch", (18.5, -21.1, -2.2), ["O59"], role="Canal arch of the viaduct as seen from the quay: brick "
            "barrel through the viaduct, stone voussoir rings on both faces, quay walls below the springing")
    m.push(SHEAR)
    S.plate(m, ring(-24.6, -17.6, -0.6, 1.2, 0.35), 0.0, 9.0, BR, at=ALONG)
    for a0, a1 in ((-0.06, 0.3), (8.7, 9.06)):
        voussoirs(m, -24.6, -17.6, -0.6, 1.2, 0.5, a0, a1, 17, ST)
    m.box((0.0, -17.6, -2.6), (9.0, -17.1, -0.6), QUAY)
    m.box((0.0, -25.1, -2.6), (9.0, -24.6, -0.6), QUAY)
    m.box((-0.06, -17.66, -0.72), (9.06, -17.1, -0.6), ST)
    m.box((-0.06, -25.1, -0.72), (9.06, -24.54, -0.6), ST)
    m.pop()
    return m


def quay_end():
    m = new("QuayEnd", (14.9, -15.6, -2.2), ["X08"], role="Quay end at the viaduct pier: stone footing of the pier "
            "between the walkway and the canal arch, the walkway's closing slab and the railing's wall flange")
    m.push(SHEAR)
    m.box((-0.3, -17.66, -2.6), (0.0, -13.4, -0.3), QUAY, skip=("-z",))
    m.box((-0.36, -17.66, -0.3), (0.0, -13.4, -0.18), ST)
    m.pop()
    S.plate(m, [(15.14, -15.4), (15.54, -13.4), (15.14, -13.4)], -0.12, 0.0, FLAG)
    m.box((15.0, -15.5, 0.25), (15.08, -15.3, 1.15), IRON)
    return m

def railing(m, p0, p1, step=2.0):
    p0, p1 = Vector(p0), Vector(p1)
    n = max(1, int(round((p1 - p0).length / step)))
    for i in range(n + 1):
        p = p0 + (p1 - p0) * (i / n)
        m.cyl((p.x, p.y, 0.0), (p.x, p.y, 1.08), 0.035, IRON, segs=6)
    for z in (0.5, 1.04):
        m.cyl((p0.x, p0.y, z), (p1.x, p1.y, z), 0.022 if z < 1 else 0.03, IRON, segs=6)


def xe(y):
    return 27.22 + 0.2 * y         # viaduct east face


def canal_beyond():
    m = new("CanalBeyond", (27.0, -21.1, -2.2), ["G20"], role="Canal beyond the viaduct: water, stone quay walls with "
            "copings, flagged quay strips and railings either side")
    # 01-12 walk: beyond the viaduct the canal no longer ends at the terrace's quay wall; it turns south along the
    # terrace's back (a leg x 32.5 to 39.3) and passes out of sight under a road at z -58
    S.plate(m, ccw([(13.3, -24.6), (32.5, -24.6), (32.5, -58.0), (39.3, -58.0), (39.3, -24.6), (40.7, -17.6),
                    (14.7, -17.6)]), -2.25, -2.2, WATER)
    for y0, y1, edge, xend in ((-17.6, -14.6, -17.6, 41.0), (-27.6, -24.6, -24.6, 32.5)):
        xa = xe(y1) - 0.6
        m.box((xa, y0, -2.6), (xend, y1, -0.1), QUAY, skip=("-z",))
        m.box((xa, y0, -0.1), (xend, y1, 0.0), FLAG)
        ry = edge + (0.3 if edge > -20 else -0.3)
        railing(m, (xe(ry) + 0.4, ry), ((40.4 + (ry + 21.1) * 0.2 - 0.6) if xend > 40 else 32.2, ry))
    # the leg's quays: the inner one (west) a flagged strip with its railing, the outer one along the terrace
    m.box((28.8, -58.0, -2.6), (32.5, -27.6, -0.1), QUAY, skip=("-z",))
    m.box((28.8, -58.0, -0.1), (32.5, -27.6, 0.0), FLAG)
    railing(m, (32.2, -27.9), (32.2, -57.6))
    m.box((39.3, -58.0, -2.6), (42.0, -27.6, -0.1), QUAY, skip=("-z",))
    m.box((39.3, -58.0, -0.1), (42.0, -27.6, 0.0), FLAG)
    # copings proud of the quay faces
    m.box((xe(-17.6) - 0.6, -17.68, -0.12), (40.6, -17.4, 0.03), QUAY)
    m.box((xe(-24.6) - 0.6, -24.8, -0.12), (32.68, -24.52, 0.03), QUAY)
    m.box((32.4, -58.0, -0.12), (32.68, -24.6, 0.03), QUAY)
    m.box((39.12, -58.0, -0.12), (39.4, -27.6, 0.03), QUAY)
    # the road over the leg's end: a brick wall with a stone band and a dark arch mouth over the water
    m.box((28.8, -62.0, -2.6), (42.0, -58.0, 1.6), BR)
    m.box((28.9, -58.1, 1.6), (42.1, -57.9, 1.85), ST)
    m.box((28.9, -62.0, 1.85), (42.1, -58.0, 2.6), BR)
    m.box((33.0, -58.02, -2.2), (38.8, -58.01, 0.6), "Paint_Boat_Black")
    for k in range(7):
        a0, a1 = math.pi * k / 7, math.pi * (k + 1) / 7
        xa_, xb_ = 35.9 + 3.3 * math.cos(a0), 35.9 + 3.3 * math.cos(a1)
        ya_, yb_ = -0.4 + 1.2 * math.sin(a0), -0.4 + 1.2 * math.sin(a1)
        m.box((min(xa_, xb_) - 0.15, -58.12, min(ya_, yb_) - 0.1), (max(xa_, xb_) + 0.15, -58.0, max(ya_, yb_) + 0.3), ST)
    return m


def terrace_beyond():
    m = new("TerraceBeyond", (42.0, -21.0, 0.0), ["K15"], role="Quay end wall with a railing and a brick terrace "
            "above it, seen under the canal arch; one ground-floor window lit")
    def xw(y):
        return 39.3 + (y + 24.6) * 0.2
    S.plate(m, [(xw(-27.6), -27.6), (41.5, -27.6), (41.5, -14.6), (xw(-14.6), -14.6)], -2.6, -0.1, QUAY)
    S.plate(m, [(xw(-27.6) - 0.08, -27.6), (41.5, -27.6), (41.5, -14.6), (xw(-14.6) - 0.08, -14.6)], -0.1, 0.03, QUAY)
    railing(m, (xw(-27.4) + 0.3, -27.4), (xw(-14.8) + 0.3, -14.8))
    rows = [[], []]
    for i in range(6):
        uo = i * 5.0
        rows[0].append(K.op(uo + 0.7, uo + 1.6, 0.0, 2.1, 2.25, "door", leaves=1))
        rows[0].append(K.op(uo + 2.6, uo + 4.0, 0.4 if i == 3 else 0.8, 2.1, 2.25, "window", lit=(i == 3), cols=3, rows=2))
        rows[1].append(K.op(uo + 0.9, uo + 1.9, 3.4, 4.9, 5.05, "window"))
        rows[1].append(K.op(uo + 2.9, uo + 3.9, 3.4, 4.9, 5.05, "window"))
    f = K.wall(m, (41.5, -6.0, 0.0), (-1, 0, 0), 30.0, -0.1, 6.0, rows, 0.3, BR)
    inserts(m, f, rows, rec=0.12, frame_slot=TL)
    for y0, y1, nrm in ((-36.0, -6.0, (1, 0, 0)),):
        K.wall(m, (44.0, -36.0, 0.0), nrm, 30.0, -0.1, 9.0, [], 0.3, BR)
    for y, nrm, o in ((-36.0, (0, -1, 0), (41.5, -36.0, 0.0)), (-6.0, (0, 1, 0), (44.0, -6.0, 0.0))):
        K.wall(m, o, nrm, 2.5, -0.1, 9.0, [], 0.3, BR, [(1.2 if nrm[1] < 0 else -1.2, 6.0 if nrm[1] < 0 else 9.0)])
    K.slab(m, [(41.2, -36.1, 5.9), (41.2, -5.9, 5.9), (44.05, -5.9, 9.1), (44.05, -36.1, 9.1)], 0.1, SL)
    for y in (-33.5, -28.5, -23.5, -18.5, -13.5, -8.5):
        K.chimney(m, 43.6, y, 0.6, 1.0, 8.4, 10.2, BR, ST, POT, pots=2, pot_h=0.5)
    K.gutter(m, (41.15, -36.0, 5.85), (41.15, -6.0, 5.85), IRON)
    return m


def build_all(only=None):
    ms = [east_warehouse(), link_block(), gabled_warehouse(), terrace(), water_wall(), garden_walls(), gate_wall(),
          towpath(), gap_trees(), bare_tree(), narrowboat(), canal_arch(), quay_end(), canal_beyond(), terrace_beyond()]
    lamps = []
    for mm in ms:
        for i, p in enumerate(getattr(mm, "lamps", [])):
            lamps.append(("P84", p, 0.0))
    ms.append(wall_lamp(lamps))
    return [mm for mm in ms if not only or mm.name.replace(PREFIX, "") in only]