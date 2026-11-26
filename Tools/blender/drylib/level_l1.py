"""L1 (the jeweller) review set: the showroom and consultation shell as JewellerBuilder builds it, and the day and
night lighting keys of ART_BIBLE 5.2 and 5.3. Review only: nothing here is exported.

Coordinates in this file are Unity world metres (x east, y up, z north), copied from JewellerBuilder.cs,
SecurityPass.cs and LightingPass.cs; `B` converts to the Blender frame.
"""

import math

import bpy
from mathutils import Vector

from . import geo
from .export import finish
from .render import light, world

T = 0.1   # half wall thickness (JewellerBuilder.Half)

# Door hinge roots (level ticket of the batch 02 review, 26-11-2026): JewellerBuilder.BuildDoor puts the hinge axis 20 mm
# from the hinge jamb (a + 0.02), so a 50 mm leaf turning on its centre line cuts 5 mm into the reveal past 53 degrees.
# The art and the level both use this one setting: the root moves this far into the opening (axis 30 mm from the hinge
# jamb, latch gap 10 mm, leaf unchanged at 1.06 m). 0.0 gives the builder's original roots.
HINGE_ROOT_OFFSET = 0.010


def B(x, y, z):
    return (x, z, y)


# Walls along X: (line z, x0, x1, openings (a, b, sill, head)). Walls along Z: (line x, z0, z1, openings).
WALLS_X = [
    (0.0, -T, 10 + T, [(0.8, 3.8, 0.6, 2.5), (4.45, 5.55, 0.0, 2.1), (6.2, 9.2, 0.6, 2.5)]),
    (7.0, -T, 10 + T, [(1.2, 2.3, 0.0, 2.1), (3.85, 4.95, 0.0, 2.1)]),
    (9.5, -T, 3.5 + T, []),
]
WALLS_Z = [
    (0.0, T, 7 - T, []), (0.0, 7 + T, 9.5 - T, []),
    (10.0, T, 7 - T, []),
    (3.5, 7 + T, 9.5 - T, []),
]
WINDOWS = [(0.8, 3.8), (6.2, 9.2)]
INNER_DOORS = [(1.2, 2.3, 7.0), (3.85, 4.95, 7.0)]

# ART_BIBLE 5.3 / JewellerBuilder.BuildLighting: the six showroom downlights (Unity position, relative strength).
DAY_SPOTS = [((1.9, 2.9, 3.5), 12.0), ((8.4, 2.9, 3.5), 12.0), ((3.6, 2.6, 1.9), 2.8), ((6.4, 2.6, 1.9), 2.8),
             ((3.6, 2.6, 5.3), 2.8), ((6.4, 2.6, 5.3), 2.8)]
CONSULT_BATTEN = (1.75, 2.8, 8.25)
SECURITY_DOWNLIGHT = (5.0, 2.94, 3.4)
STREET_LAMPS = [(-3.0, 5.0, -2.6), (5.0, 5.0, -2.6), (13.0, 5.0, -2.6)]


def _wall_x(m, z, x0, x1, openings, outside_brick):
    cuts = sorted(openings)
    cursor = x0
    faces = {"-y": "SET_Brick"} if outside_brick else None
    for a, b, sill, head in cuts:
        if a > cursor:
            m.box(B(cursor, 0, z - T), B(a, 3.0, z + T), "SET_Plaster", faces=faces)
        if sill > 0:
            m.box(B(a, 0, z - T), B(b, sill, z + T), "SET_Plaster", faces=faces)
        m.box(B(a, head, z - T), B(b, 3.0, z + T), "SET_Plaster", faces=faces)
        cursor = b
    if x1 > cursor:
        m.box(B(cursor, 0, z - T), B(x1, 3.0, z + T), "SET_Plaster", faces=faces)


def build_shell(collection, materials):
    m = geo.Model("SET_Shell", kind="architecture")
    m.box(B(0, -0.2, 0), B(10, 0, 7), "SET_Terrazzo", skip=("-z",))
    m.box(B(0, -0.2, 7 + T), B(3.5, 0, 9.5), "SET_Terrazzo", skip=("-z",))
    m.box(B(-8, -0.2, -8), B(18, 0, 0 - T), "SET_Paving", skip=("-z",))
    m.box(B(0, 3.0, 0), B(10, 3.2, 7), "SET_Ceiling", skip=("+z",))
    m.box(B(0, 3.0, 7), B(3.5, 3.2, 9.5), "SET_Ceiling", skip=("+z",))
    for z, x0, x1, ops in WALLS_X:
        _wall_x(m, z, x0, x1, ops, outside_brick=(z == 0.0))
    for x, z0, z1, _ in WALLS_Z:
        m.box(B(x - T, 0, z0), B(x + T, 3.0, z1), "SET_Plaster")
    m.box(B(-T, 3.0, -T), B(10 + T, 4.2, T), "SET_Brick")                        # fascia and parapet over the shop
    m.box(B(-8, 0, -T), B(-T, 7.0, 14), "SET_Brick")                             # neighbour west
    m.box(B(11.6, 0, -T), B(18, 7.0, 14), "SET_Brick")                           # neighbour east
    m.box(B(10 + T, 0, 0), B(11.6, 0.0 + 0.001, 14), "SET_Paving")                # side passage floor
    for a, b, z in INNER_DOORS:
        m.box(B(a + 0.02, 0.01, z - 0.025), B(b - 0.02, 2.07, z + 0.025), "SET_DoorLeaf")
    finish(m, collection, materials)
    g = geo.Model("SET_Glass", kind="architecture")
    for a, b in WINDOWS:
        g.box(B(a, 0.6, -0.02), B(b, 2.5, 0.02), "Glass_Laminated")
    finish(g, collection, materials)
    return [m.obj, g.obj]


def _emitter(collection, name, mn, mx, material):
    e = geo.Model(name, kind="architecture")
    e.box(B(*mn), B(*mx), "EMIT")
    mesh = bpy.data.meshes.new(name)
    e.bm.to_mesh(mesh)
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(material)
    collection.objects.link(obj)
    return obj


def build_keys(scene, materials, displays):
    """Two collections of lights and practicals, `Key_Day` and `Key_Night`; `apply_key` switches them."""
    from .materials import emissive
    day = bpy.data.collections.new("Key_Day")
    night = bpy.data.collections.new("Key_Night")
    scene.collection.children.link(day)
    scene.collection.children.link(night)
    strip = emissive("EMIT_Strip", "#FFF6E8", 6.0)
    batten = emissive("EMIT_Batten", "#F4F7FF", 8.0)
    exit_green = emissive("EMIT_Exit", "#3DDC84", 4.0)
    downlight = emissive("EMIT_Downlight", "#FFE6C2", 1.5)

    for i, (p, strength) in enumerate(DAY_SPOTS):
        light(scene, day, f"Day Spot {i}", "SPOT", B(*p), B(p[0], 0, p[2]), power=12.0 * strength, colour="#FFF1DC",
              angle=60, blend=0.4, radius=0.04)
        _emitter(day, f"Day Spot Fitting {i}", (p[0] - 0.09, 2.96, p[2] - 0.09), (p[0] + 0.09, 2.999, p[2] + 0.09), strip)
    for d in displays:
        x0, x1 = d["x0"], d["x1"]
        _emitter(day, "Display Strip " + d["name"], (x0 + 0.1, 1.93, 0.25), (x1 - 0.1, 1.949, 0.29), strip)
        light(scene, day, "Display Light " + d["name"], "POINT", B((x0 + x1) / 2, 1.75, 0.5), power=8.0, colour="#FFF6E8",
              radius=0.02)
    light(scene, day, "Display Light Island", "POINT", B(5.0, 1.2, 3.4), power=6.0, colour="#FFF6E8", radius=0.02)
    light(scene, day, "Display Light Tower", "POINT", B(7.3, 1.35, 3.7), power=2.0, colour="#FFF6E8", radius=0.02)
    c = CONSULT_BATTEN
    _emitter(day, "Consultation Batten", (c[0] - 0.06, 2.94, c[2] - 0.6), (c[0] + 0.06, 2.999, c[2] + 0.6), batten)
    light(scene, day, "Consultation Batten Light", "AREA", B(c[0], 2.93, c[2]), B(c[0], 0, c[2]), power=60.0,
          colour="#F4F7FF", size=1.2)
    sun_dir = Vector((0.229, -0.629, -0.743))
    light(scene, day, "Sun Overcast", "SUN", (0, 0, 0), sun_dir, power=1.2, colour="#F3EDE2", angle=25)

    s = SECURITY_DOWNLIGHT
    light(scene, night, "Security Downlight", "SPOT", B(*s), B(s[0], 0, s[2]), power=12.0, colour="#FFE6C2", angle=50,
          blend=0.6, radius=0.06)
    _emitter(night, "Security Downlight Fitting", (s[0] - 0.09, 2.96, s[2] - 0.09), (s[0] + 0.09, 2.999, s[2] + 0.09), downlight)
    for i, p in enumerate(STREET_LAMPS):
        light(scene, night, f"Street Lamp {i}", "SPOT", B(*p), B(p[0], 0, p[2] + 0.4), power=1700.0, colour="#FFC58A",
              angle=70, blend=0.7, radius=0.15)
    _emitter(night, "Exit Sign Front", (4.85, 2.32, 0.1), (5.15, 2.44, 0.125), exit_green)
    light(scene, night, "Exit Sign Light", "POINT", B(5.0, 2.38, 0.3), power=1.5, colour="#3DDC84", radius=0.05)
    # Baked fills (LightingPass.FillTable) stand for spill and bounce: no fitting, so never seen in a reflection.
    for name, p, w in (("Fill Showroom", (5.0, 2.4, 3.5), 40.0), ("Fill Consultation", (1.75, 2.4, 8.25), 5.0)):
        f = light(scene, night, name, "POINT", B(*p), power=w, colour="#8FA3CF", radius=0.5)
        f.visible_glossy = False
        f.visible_transmission = False
    light(scene, night, "Moon Fill", "SUN", (0, 0, 0), Vector((0.43, 0.6, -0.79)), power=0.02, colour="#6E86B8", angle=5)
    # Balance (round 2): one exposure per phase for every view (ART_BIBLE 5.1, 6.1), so the rooms are keyed against
    # each other: the showroom spots carry 4 stops more than the round 1 values, the consultation batten 1 stop less,
    # the overcast sky and sun about 2.3 stops more, and the whole night key sits 2 stops under the day exposure.
    for o in day.objects:
        if o.type != "LIGHT":
            continue
        if o.name.startswith("Consultation"):
            o.data.energy *= DAY_CONSULT
        elif o.name.startswith("Sun"):
            o.data.energy *= DAY_SKY
        else:
            o.data.energy *= DAY_SHOWROOM
    for o in night.objects:
        if o.type == "LIGHT":
            o.data.energy *= NIGHT
    exit_green.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value *= NIGHT
    downlight.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value *= NIGHT
    return day, night


DAY_SHOWROOM, DAY_CONSULT, DAY_SKY, NIGHT = 16.0, 0.25, 1.7, 1.6


def apply_key(scene, key, day, night):
    day.hide_render = key != "day"
    night.hide_render = key != "night"
    if key == "day":
        world(scene, "#9EADBD", 1.6 * DAY_SKY)
    else:
        world(scene, "#1A2030", 0.5 * NIGHT)


# ---------------------------------------------------------------- the whole building (Batch02_Doors onward)
# Added for Batch02_Doors: every room of both storeys, the alley and the roof parapet, from JewellerBuilder's room and
# opening tables, with the wall faces finished by the zone they face. The batch 01 functions above are unchanged.

GROUND, BASEMENT = 0.0, -2.6
ROOMS = [
    # name, storey floor y, x0, z0, x1, z1, zone (JewellerBuilder rooms)
    ("Showroom", GROUND, 0.0, 0.0, 10.0, 7.0, "public"),
    ("Consultation", GROUND, 0.0, 7.0, 3.5, 9.5, "public"),
    ("Office", GROUND, 0.0, 9.5, 3.5, 12.0, "staff"),
    ("Staff Room", GROUND, 0.0, 12.0, 3.5, 14.0, "staff"),
    ("Corridor", GROUND, 3.5, 7.0, 5.3, 14.0, "staff"),
    ("Workshop", GROUND, 5.3, 7.0, 10.0, 9.5, "staff"),
    ("Stairwell", GROUND, 5.3, 9.5, 6.7, 14.0, "stair"),
    ("Stockroom", GROUND, 6.7, 9.5, 10.0, 11.5, "secure"),
    ("Strong Room", GROUND, 6.7, 11.5, 10.0, 14.0, "secure"),
    ("Basement Stairs", BASEMENT, 5.3, 9.5, 6.7, 14.0, "basement"),
    ("Storage", BASEMENT, 3.5, 5.0, 10.0, 9.5, "basement"),
    ("Utility", BASEMENT, 6.7, 9.5, 10.0, 14.0, "basement"),
]
# Openings: storey floor y, along x?, line, a, b, sill, head (relative to the storey floor).
OPENINGS = [
    (GROUND, True, 0.0, 4.45, 5.55, 0.0, 2.1), (GROUND, True, 0.0, 0.8, 3.8, 0.6, 2.5), (GROUND, True, 0.0, 6.2, 9.2, 0.6, 2.5),
    (GROUND, True, 7.0, 3.85, 4.95, 0.0, 2.1), (GROUND, True, 7.0, 1.2, 2.3, 0.0, 2.1),
    (GROUND, False, 5.3, 7.7, 8.8, 0.0, 2.1), (GROUND, False, 3.5, 10.2, 11.3, 0.0, 2.1),
    (GROUND, False, 3.5, 12.45, 13.55, 0.0, 2.1), (GROUND, False, 5.3, 12.75, 13.85, 0.0, 2.1),
    (GROUND, True, 14.0, 3.85, 4.95, 0.0, 2.1), (GROUND, True, 9.5, 7.8, 8.9, 0.0, 2.1), (GROUND, True, 11.5, 7.8, 8.9, 0.0, 2.1),
    (BASEMENT, True, 9.5, 5.4, 6.6, 0.0, 9.0), (BASEMENT, True, 9.5, 7.8, 8.9, 0.0, 2.1),
    (BASEMENT, True, 14.0, 7.85, 8.85, 1.5, 2.3),
]
ZONE_WALL = {"public": "SET_Plaster", "staff": "SET_PlasterBack", "stair": "SET_PlasterBack", "secure": "SET_PlasterBack",
             "basement": "SET_Concrete", None: "SET_Brick"}
ZONE_FLOOR = {"public": "SET_Terrazzo", "staff": "SET_Vinyl", "stair": "SET_Vinyl", "secure": "SET_Concrete",
              "basement": "SET_Concrete"}
# JewellerBuilder.BuildProps boxes (Unity min, max) shown as grey context blocks; batch 01's models replace the showroom ones.
PROP_BOXES = [
    ("Kitchen Counter", (1.5, 0.0, 12.1), (2.5, 0.9, 12.7)), ("Workbench", (9.2, 0.0, 7.3), (9.9, 0.9, 9.2)),
    ("Parts Cabinet", (6.6, 0.0, 7.1), (7.6, 1.8, 7.6)), ("Stock Shelves", (6.8, 0.0, 9.9), (7.3, 2.0, 11.1)),
    ("Strong Room Shelves", (6.8, 0.0, 12.0), (7.3, 2.0, 13.6)), ("Safe", (9.0, 0.0, 12.8), (9.8, 1.6, 13.8)),
    ("Safe Tray Stand", (8.8, 0.0, 12.85), (9.0, 0.9, 13.75)), ("Office Desk", (0.4, 0.0, 10.0), (1.2, 0.75, 11.6)),
    ("Storage Crates", (8.5, -2.6, 5.3), (9.5, -1.6, 6.3)), ("Fuse Box", (9.75, -1.5, 11.0), (9.9, -0.7, 11.6)),
    ("Alarm Panel", (9.76, -1.6, 11.8), (9.9, -1.1, 12.2)),
]


def room_at(x, y, z):
    for name, fy, x0, z0, x1, z1, zone in ROOMS:
        if x0 <= x <= x1 and z0 <= z <= z1 and fy - 0.05 <= y <= fy + 3.0:
            return name, zone
    return None, None


def _merge(iv):
    iv = sorted(iv)
    out = []
    for a, b in iv:
        if out and a <= out[-1][1] + 1e-6:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def build_building(collection, materials, boxes=None):
    """All walls, floors, ceilings, the roof parapet, the street, the side passage and the alley. `boxes` collects
    (name, unity min, unity max) of every solid, for clearance checks."""
    boxes = boxes if boxes is not None else []
    m = geo.Model("SET_Building", kind="architecture")

    def add(name, mn, mx, slot, faces=None, skip=()):
        m.box(B(*mn), B(*mx), slot, faces=faces, skip=skip)
        boxes.append((name, mn, mx))

    for fy in (GROUND, BASEMENT):
        top = 3.0 if fy == GROUND else -0.2
        xl, zl = {}, {}
        for _, ry, x0, z0, x1, z1, _ in ROOMS:
            if ry != fy:
                continue
            for z in (z0, z1):
                xl.setdefault(z, []).append((x0, x1))
            for x in (x0, x1):
                zl.setdefault(x, []).append((z0, z1))
        h = top - fy
        for along_x, lines in ((True, xl), (False, zl)):
            for line, iv in lines.items():
                for a0, b0 in _merge(iv):
                    a, b = (a0 - T, b0 + T) if along_x else (a0 + T, b0 - T)
                    cuts = sorted((o[3], o[4], o[5], o[6]) for o in OPENINGS
                                  if o[0] == fy and o[1] == along_x and abs(o[2] - line) < 1e-6 and a <= o[3] < b)
                    segs = []
                    cursor = a
                    for oa, ob, sill, head in cuts:
                        if oa > cursor:
                            segs.append((cursor, oa, 0.0, h))
                        if sill > 0:
                            segs.append((oa, ob, 0.0, sill))
                        if head < h:
                            segs.append((oa, ob, head, h))
                        cursor = ob
                    if b > cursor:
                        segs.append((cursor, b, 0.0, h))
                    for s0, s1, y0, y1 in segs:
                        mid = (s0 + s1) / 2
                        if along_x:
                            lo = room_at(mid, fy + 1, line - 0.15)[1]
                            hi = room_at(mid, fy + 1, line + 0.15)[1]
                            faces = {"-y": ZONE_WALL[lo], "+y": ZONE_WALL[hi]}
                            add("Wall", (s0, fy + y0, line - T), (s1, fy + y1, line + T), ZONE_WALL[lo], faces)
                        else:
                            lo = room_at(line - 0.15, fy + 1, mid)[1]
                            hi = room_at(line + 0.15, fy + 1, mid)[1]
                            faces = {"-x": ZONE_WALL[lo], "+x": ZONE_WALL[hi]}
                            add("Wall", (line - T, fy + y0, s0), (line + T, fy + y1, s1), ZONE_WALL[lo], faces)
    for name, fy, x0, z0, x1, z1, zone in ROOMS:
        if zone == "stair":
            add("Stair Landing", (x0, -0.2, 12.6), (x1, 0.0, z1), "SET_Vinyl", faces={"-z": "SET_Concrete"})
            continue
        if fy == GROUND:
            add("Floor " + name, (x0, -0.2, z0), (x1, 0.0, z1), ZONE_FLOOR[zone], faces={"-z": "SET_Concrete"})
            add("Ceiling " + name, (x0, 3.0, z0), (x1, 3.2, z1), "SET_Ceiling")
        else:
            add("Floor " + name, (x0, fy - 0.2, z0), (x1, fy, z1), ZONE_FLOOR[zone], skip=("-z",))
    # Stair: 14 risers from the basement at z 9.5 to the landing at z 12.6 (JewellerBuilder.BuildStairs).
    going, rise = (12.6 - 9.5) / 14, 2.6 / 14
    for i in range(13):
        add("Step", (5.4, BASEMENT, 12.6 - (i + 1) * going), (6.6, -(i + 1) * rise, 12.6 - i * going), "SET_Concrete")
    # Outside: street, side passage, alley (with the light well under its grate), neighbours, alley wall, parapets.
    add("Street", (-8.0, -0.2, -8.0), (18.0, 0.0, -T), "SET_Paving", skip=("-z",))
    add("Side Passage", (10 + T, -0.2, -T), (11.6, 0.0, 14 + T), "SET_Paving", skip=("-z",))
    for mn, mx in (((-8.0, -0.2, 14 + T), (7.6, 0.0, 18.0)), ((9.1, -0.2, 14 + T), (18.0, 0.0, 18.0)),
                   ((7.6, -0.2, 15.0), (9.1, 0.0, 18.0))):
        add("Alley", mn, mx, "SET_Paving", skip=("-z",))
    add("Light Well Grate", (7.6, -0.03, 14 + T), (9.1, 0.0, 15.0), "SET_Dark")
    add("Neighbour West", (-8.0, 0.0, -T), (-T, 7.0, 18.0), "SET_Brick")
    add("Neighbour East", (11.6, 0.0, -T), (18.0, 7.0, 14 + T), "SET_Brick")
    add("Alley Wall", (-8.0, 0.0, 18.0), (18.0, 3.0, 18.3), "SET_Brick")
    add("Parapet South", (-T, 3.0, -T), (10 + T, 4.2, T), "SET_Brick")
    add("Parapet North", (-T, 3.0, 14 - T), (10 + T, 3.7, 14 + T), "SET_Brick")
    add("Parapet West", (-T, 3.0, T), (T, 3.7, 14 - T), "SET_Brick")
    add("Parapet East", (10 - T, 3.0, T), (10 + T, 3.7, 14 - T), "SET_Brick")
    finish(m, collection, materials)
    g = geo.Model("SET_BuildingGlass", kind="architecture")
    for a, b in WINDOWS:
        g.box(B(a, 0.6, -0.02), B(b, 2.5, 0.02), "Glass_Laminated")
    finish(g, collection, materials)
    p = geo.Model("SET_PropBlocks", kind="architecture")
    for name, mn, mx in PROP_BOXES:
        p.box(B(*mn), B(*mx), "SET_Prop", skip=("-z",))
        boxes.append(("Prop " + name, mn, mx))
    finish(p, collection, materials)
    return [m.obj, g.obj, p.obj], boxes


# Back of house keys (ART_BIBLE 5.2, 5.3, LightingPass.FillTable, JewellerBuilder.DayLights). Review approximation: the
# game bakes these fills into probes; here they are point lights, and the secure and basement values differ from
# FillTable where needed to land their views in the 5.1 band (point lights are not probes); the office batten
# 1.25 against the builder's 1.6 for the same reason (batch 02 round 2). Powers are Blender watts
# keyed once against the fixed exposure of batch 01 (day +1.42, night +3.42): see BOH_* below.
BOH_BATTENS = [("Corridor South", (4.4, 2.8, 8.8), 1.75), ("Corridor North", (4.4, 2.8, 12.2), 1.75),
               ("Office", (1.75, 2.8, 10.75), 1.25), ("Staff Room", (2.4, 2.8, 13.0), 1.9),
               ("Workshop", (7.65, 2.8, 8.25), 2.8), ("Stairwell", (6.0, 2.8, 13.3), 2.6)]
FILLS = {"Office": (0.42, 0.0), "Staff Room": (0.6, 0.0), "Corridor": (0.75, 0.0), "Workshop": (0.85, 0.0),
         "Stairwell": (0.6, 0.0), "Stockroom": (0.8, 1.2), "Strong Room": (0.6, 1.0), "Basement Stairs": (0.06, 0.13),
         "Storage": (0.7, 1.3), "Utility": (0.85, 0.6)}
BOH_DAY, BOH_DAY_FILL, BOH_NIGHT = 9.0, 1.0, 0.73


def build_keys_boh(scene, day, night):
    from .materials import emissive
    batten = emissive("EMIT_BattenBoh", "#F4F7FF", 8.0)
    exit_green = emissive("EMIT_ExitBoh", "#3DDC84", 1.2)
    amber = emissive("EMIT_KeypadLed", "#FFB000", 6.0)
    for name, p, k in BOH_BATTENS:
        _emitter(day, "Batten " + name, (p[0] - 0.06, 2.94, p[2] - 0.6), (p[0] + 0.06, 2.999, p[2] + 0.6), batten)
        light(scene, day, "Batten Light " + name, "AREA", B(p[0], 2.93, p[2]), B(p[0], 0, p[2]), power=BOH_DAY * k,
              colour="#F4F7FF", size=1.2)
    for name, fy, x0, z0, x1, z1, _ in ROOMS:
        if name not in FILLS:
            continue
        n, d = FILLS[name]
        area = (x1 - x0) * (z1 - z0)
        c = ((x0 + x1) / 2, fy + (2.3 if fy == GROUND else 1.7), (z0 + z1) / 2)
        for coll, k, w in ((night, n, BOH_NIGHT * NIGHT), (day, d, BOH_DAY_FILL)):
            if k <= 0:
                continue
            f = light(scene, coll, f"Fill {name}", "POINT", B(*c), power=w * k * area, colour="#8FA3CF" if coll is night else "#F4F7FF",
                      radius=0.5)
            f.visible_glossy = False
            f.visible_transmission = False
    for name, mn, mx, at in (("Back", (4.15, 2.25, 13.87), (4.65, 2.4, 13.9), (4.4, 2.32, 13.45)),
                             ("Stair", (5.17, 2.25, 13.05), (5.2, 2.4, 13.55), (4.75, 2.32, 13.3))):
        for coll in (day, night):
            _emitter(coll, "Exit Sign " + name, mn, mx, exit_green)
        light(scene, night, "Exit Sign Light " + name, "POINT", B(*at), power=0.1 * NIGHT, colour="#3DDC84", radius=0.05)
    for coll in (day, night):
        _emitter(coll, "Keypad LED", (5.12, 1.45, 13.854), (5.14, 1.47, 13.86), amber)
    # The alley flood over the back door (ART_BIBLE 5.2) and the overcast sky over the alley by day.
    light(scene, night, "Alley Flood", "SPOT", B(4.4, 3.4, 14.4), B(4.4, 0, 15.6), power=160.0 * NIGHT, colour="#CFE0FF",
          angle=90, blend=0.6, radius=0.1)
    for x in (0.0, 5.0, 10.0):     # urban sky glow over the alley (LightingPass OutsideFills), no fitting
        f = light(scene, night, "Fill Alley", "POINT", B(x, 4.0, 16.2), power=45.0 * NIGHT, colour="#8FA3CF", radius=1.0)
        f.visible_glossy = False
