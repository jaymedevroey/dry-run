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
