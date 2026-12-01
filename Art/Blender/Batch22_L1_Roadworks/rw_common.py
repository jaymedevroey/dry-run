"""Batch22 shared data: paths, slots, review materials, the roadworks layout and the ground height field.

Level coordinates (docs/level/L1_block.json): x east, y up, z north, metres. Blender authoring frame (x, y, z) =
level (x, z, y). A level yaw turns local +z towards +x (Unity); in Blender that is a rotation of -yaw about +Z.
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from mathutils import Matrix, Vector, noise   # noqa: E402

BATCH = "Batch22_L1_Roadworks"
ZONE = "Roadworks"
EXPORT = os.path.join(REPO, "Art", "Export", BATCH)
REVIEW = os.path.join(REPO, "Builds", "art-review", BATCH)

with open(os.path.join(REPO, "docs", "level", "L1_block.json"), encoding="utf-8") as fh:
    BLOCK = json.load(fh)
PROPS = {p["id"]: p for p in BLOCK["props"]}
GROUND = {g["id"]: g for g in BLOCK["ground"]}

# Kit slots (stand-ins until feature/M6-art-l1-kit is merged; colour sampled from concept_01)
ASPHALT, KERB, FLAG, CONC, GLASS = "Asphalt", "Granite_Kerb", "Stone_Flag", "Concrete_Slab", "Glass_Window"
# Existing ART_PIPELINE 3 slots
GALV, STAIN, PDARK, RUBBER, STEEL = "Galvanised", "Stainless_Brushed", "Plastic_Dark", "Rubber_Smooth", "Steel_Painted"
# New slots of this batch
MUD, EARTH, WATER = "Mud_Wet", "Spoil_Earth", "Water_Muddy"
YEL, BLK = "Paint_Plant_Yellow", "Paint_Plant_Black"
RED, WHITE, ORANGE = "Plastic_Barrier_Red", "Plastic_Barrier_White", "Mesh_Orange"
TIMBER, FILM, PIPE, SAND = "Timber_Rough", "Film_Wrap", "Plastic_Pipe_Terracotta", "Sand_Bedding"
MESH_CARD = "Galvanised_Mesh"

NEW_SLOTS = {
    MUD:    dict(albedo="#45372A", metallic=0.0, smooth=0.40, kind="mud",
                 what="wet churned mud and sub-base of the works ground; wet patches glossier"),
    EARTH:  dict(albedo="#4A3C2E", metallic=0.0, smooth=0.30, kind="earth",
                 what="dug clay and spoil: trench walls and the spoil heap"),
    WATER:  dict(albedo="#3A352C", metallic=0.0, smooth=0.95, kind="water",
                 what="standing muddy water: puddles, water in the trench bottom"),
    YEL:    dict(albedo="#D29E1E", metallic=0.0, smooth=0.45, kind="plain",
                 what="construction-plant yellow enamel (excavator)"),
    BLK:    dict(albedo="#2C2D2F", metallic=0.0, smooth=0.35, kind="plain",
                 what="black plant paint and steel track: undercarriage, cab frame, cutting edges"),
    RED:    dict(albedo="#B02B26", metallic=0.0, smooth=0.50, kind="plain",
                 what="red HDPE of the water-filled barriers"),
    WHITE:  dict(albedo="#DAD9D1", metallic=0.0, smooth=0.50, kind="plain",
                 what="white HDPE of the water-filled barriers (weathered off-white)"),
    ORANGE: dict(albedo="#D9601E", metallic=0.0, smooth=0.35, kind="plain",
                 what="orange polypropylene barrier mesh, modelled as real strands"),
    TIMBER: dict(albedo="#8A6240", metallic=0.0, smooth=0.20, kind="timber",
                 what="rough sawn site timber: trench sheets and walings, pallets, the road plate"),
    FILM:   dict(albedo="#D7DBD8", metallic=0.0, smooth=0.85, kind="film",
                 what="clear shrink-wrap film round the paver pallets; transparent (alpha about 0.45) in Unity"),
    PIPE:   dict(albedo="#A85A2E", metallic=0.0, smooth=0.45, kind="plain",
                 what="terracotta PVC sewer pipe in the trench bottom"),
    SAND:   dict(albedo="#9C8A66", metallic=0.0, smooth=0.15, kind="earth",
                 what="pipe bedding sand in the trench bottom"),
    MESH_CARD: dict(albedo="#A7ABAE", metallic=1.0, smooth=0.42, kind="plain",
                    what="the fence panels' welded mesh at a distance (LOD1, LOD2): one two-sided card, Galvanised with "
                         "an alpha map of the 4 mm wires, one mesh cell per UV unit; alpha-blended in Unity"),
}
KIT_STANDINS = {
    ASPHALT: dict(albedo="#3D3D3F", metallic=0.0, smooth=0.45, kind="asphalt"),
    KERB:    dict(albedo="#7C7D7E", metallic=0.0, smooth=0.35, kind="plain"),
    FLAG:    dict(albedo="#8E877B", metallic=0.0, smooth=0.40, kind="flag"),
    CONC:    dict(albedo="#8C8A85", metallic=0.0, smooth=0.30, kind="plain"),
    GLASS:   dict(albedo="#16191B", metallic=0.0, smooth=0.95, kind="glass_dark"),
}

def build_materials():
    from drylib import materials as MAT
    mats = {}
    for name in (GALV, STAIN, PDARK, STEEL):
        mats[name] = MAT.build(name, MAT.CLASSES[name])
    mats[RUBBER] = MAT.build(RUBBER, MAT.TOOL_CLASSES[RUBBER])
    for name, spec in list(KIT_STANDINS.items()) + list(NEW_SLOTS.items()):
        mats[name] = _review_material(name, spec)
    return mats


def _review_material(name, spec):
    """Review-render node tree only; Unity maps the slot name (ART_PIPELINE 3)."""
    from drylib import materials as MAT
    m, nt, bsdf, out = MAT._new(name)
    base = MAT.hex_lin(spec["albedo"])
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = spec.get("metallic", 0.0)
    bsdf.inputs["Roughness"].default_value = 1.0 - spec["smooth"]
    m.diffuse_color = base
    kind = spec["kind"]

    def tex(scale, detail=3.0):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        return n

    def ramp(src, c0, c1, p0=0.3, p1=0.7):
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = c0
        r.color_ramp.elements[0].position = p0
        r.color_ramp.elements[1].color = c1
        r.color_ramp.elements[1].position = p1
        nt.links.new(src, r.inputs["Fac"])
        return r

    def maprange(src, a, b, lo, hi):
        r = nt.nodes.new("ShaderNodeMapRange")
        r.inputs["From Min"].default_value = a
        r.inputs["From Max"].default_value = b
        r.inputs["To Min"].default_value = lo
        r.inputs["To Max"].default_value = hi
        nt.links.new(src, r.inputs["Value"])
        return r.outputs["Result"]

    def bump(src, strength, dist):
        b = nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = strength
        b.inputs["Distance"].default_value = dist
        nt.links.new(src, b.inputs["Height"])
        nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])

    sh = MAT._shade
    if kind in ("mud", "earth", "asphalt"):
        big = tex(1.2 if kind == "mud" else 3.0, 4.0)
        fine = tex(60.0 if kind == "asphalt" else 18.0, 6.0)
        r = ramp(big.outputs["Fac"], sh(base, 0.72), sh(base, 1.22))
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        if kind == "mud":
            nt.links.new(maprange(big.outputs["Fac"], 0.42, 0.6, 0.25, 0.75), bsdf.inputs["Roughness"])
            bump(fine.outputs["Fac"], 0.35, 0.02)
        elif kind == "earth":
            bump(fine.outputs["Fac"], 0.6, 0.04)
        else:
            nt.links.new(maprange(big.outputs["Fac"], 0.4, 0.6, 0.3, 0.7), bsdf.inputs["Roughness"])
            bump(fine.outputs["Fac"], 0.15, 0.005)
    elif kind == "flag":
        tc = nt.nodes.new("ShaderNodeTexCoord")
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.inputs["Scale"].default_value = 1.4
        br.inputs["Mortar Size"].default_value = 0.012
        br.inputs["Color1"].default_value = sh(base, 0.9)
        br.inputs["Color2"].default_value = sh(base, 1.1)
        br.inputs["Mortar"].default_value = sh(base, 0.45)
        nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], bsdf.inputs["Base Color"])
    elif kind == "timber":
        wav = nt.nodes.new("ShaderNodeTexWave")
        wav.inputs["Scale"].default_value = 6.0
        wav.inputs["Distortion"].default_value = 8.0
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc.outputs["Object"], wav.inputs["Vector"])
        r = ramp(wav.outputs["Fac"], sh(base, 0.8), sh(base, 1.1))
        nt.links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
    elif kind == "water":
        bsdf.inputs["Roughness"].default_value = 0.03
    elif kind == "glass_dark":
        bsdf.inputs["Roughness"].default_value = 0.04
    elif kind == "film":
        bsdf.inputs["Alpha"].default_value = 0.45
        bsdf.inputs["Roughness"].default_value = 0.1
    return m


def to_b(p):
    """Level (x, y, z) to Blender (x, y, z)."""
    return Vector((p[0], p[2], p[1]))


def local_to_world(pos, yaw, lx, lz):
    t = math.radians(yaw)
    c, s = math.cos(t), math.sin(t)
    return (pos[0] + lx * c + lz * s, pos[2] - lx * s + lz * c)


def world_to_local(pos, yaw, wx, wz):
    t = math.radians(yaw)
    c, s = math.cos(t), math.sin(t)
    dx, dz = wx - pos[0], wz - pos[2]
    return (dx * c - dz * s, dx * s + dz * c)


def frame(origin, angle_deg=0.0, axis="Z"):
    """Blender frame: translate, then turn about an axis (counter-clockwise looking down the axis)."""
    return Matrix.Translation(Vector(origin)) @ Matrix.Rotation(math.radians(angle_deg), 4, axis)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t

# ---------------------------------------------------------------- layout (level coordinates)

EDGE_Z = 17.5                     # barrier line, south edge of G14
COPING_X = -10.75                 # inner edge of the granite coping (G11)
FACADE = [(-0.34, 14.4), (0.58, 22.5), (1.83, 28.75), (2.79, 33.55), (3.83, 38.75), (4.72, 43.2), (5.6, 47.6),
          (6.48, 52.0)]           # house fronts B06 to B12 (x, z)
G14 = GROUND["G14"]["polygon"]


def facade_x(z):
    for (x0, z0), (x1, z1) in zip(FACADE, FACADE[1:]):
        if z <= z1:
            return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
    return FACADE[-1][0]


def east_x(z):
    (x0, z0), (x1, z1) = G14[1], G14[2]
    return x0 + (x1 - x0) * (z - z0) / (z1 - z0)


def neighbour_y(x):
    """Height of the neighbouring ground on z = 17.5: G11 walkway 0, G07/G02 asphalt -0.12, G10 pavement 0."""
    if x < -9.4:
        return 0.0
    if x < -3.8:
        return -0.12
    return 0.0


BARRIER_PITCH, BARRIER_DEPTH = 1.15, 0.45     # 1.2 m over the knuckles, 1.15 m pitch interlocked
ACROSS_X0 = -10.7
QUAY_X = -10.475                  # centre line of the barriers along the quay
QUAY_Z0 = 18.4
FENCE_Z = 18.25                   # mesh fence line behind the barriers and across the pavement
FENCE_ACROSS = [-10.4 + i * (6.95 / 3) for i in range(4)]       # joints, 3 panels to x -3.45
FENCE_PAVE = [-3.45, -1.85, -0.25]                              # joints, 2 orange-mesh panels
TERRACE_OFFSET = 0.75             # terrace fence line west of the house fronts (round 5: clears the full-size P44)
TERRACE_Z0 = 18.75
QUAY_FENCE_X = -9.9
GAP = 0.11                        # gap between panel ends at a joint (the foot's holes 0.15 apart)
FOOT_H = 0.14

EXC = PROPS["P44"]
TRENCH = PROPS["P45"]
SPOIL = PROPS["P46"]
PAL1, PAL2 = PROPS["P47"], PROPS["P48"]
PLATE = PROPS["P49"]


def terrace_joints():
    """Joints of the six 3.5 m panels: chords on the line TERRACE_OFFSET west of the house fronts."""
    def pt(z):
        return (facade_x(z) - TERRACE_OFFSET, z)
    pts = [pt(TERRACE_Z0)]
    z = TERRACE_Z0
    for _ in range(6):
        lo, hi = z, z + 3.6
        for _ in range(50):
            mid = (lo + hi) / 2
            p = pt(mid)
            if math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) < 3.5:
                lo = mid
            else:
                hi = mid
        z = lo
        pts.append(pt(z))
    return pts


def quay_fence_joints():
    return [(QUAY_FENCE_X, QUAY_Z0 + 0.2 + i * 3.5) for i in range(5)]


# ---------------------------------------------------------------- ground height field

PUDDLES = [(-6.0, 20.6, 0.7), (-7.9, 23.6, 0.9), (-6.3, 33.0, 1.1), (-0.3, 20.1, 0.55), (-7.0, 37.0, 1.0),
           (-1.2, 40.5, 0.8), (-4.6, 43.0, 1.2), (1.2, 46.0, 0.7), (-8.0, 29.0, 0.6)]
PUDDLE_DEPTH = 0.045


def _rects():
    """Flatten zones: (pos, yaw, half x, half z, margin, value or None for the base level)."""
    return [(EXC["pos"], EXC["yaw"], 1.25, 1.8, 0.5, None),
            (TRENCH["pos"], TRENCH["yaw"], 0.8, 5.25, 0.6, None),
            (SPOIL["pos"], SPOIL["yaw"], 1.1, 4.5, 0.4, None),
            (PAL1["pos"], PAL1["yaw"], 0.6, 0.5, 0.35, None),
            (PAL2["pos"], PAL2["yaw"], 0.6, 0.5, 0.35, None),
            (PLATE["pos"], PLATE["yaw"], 0.4, 0.7, 0.35, PLATE["pos"][1])]


def _seg_dist(px, pz, a, b):
    ax, az = a
    bx, bz = b
    dx, dz = bx - ax, bz - az
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz)))
    return math.hypot(px - ax - t * dx, pz - az - t * dz)


_TJ = []


def base_level(x, z):
    """The works bed without noise: -0.12 under the barrier band and on the lowered quay walkway, -0.15 inside."""
    return lerp(-0.12, -0.15, smooth((z - 19.2) / 0.6) * smooth((x + 9.0) / 0.6))


def churn(x, z):
    n = 0.045 * noise.noise(Vector((x * 0.45, z * 0.45, 3.1))) + 0.02 * noise.noise(Vector((x * 1.7, z * 1.7, 7.7)))
    n += 0.008 * noise.noise(Vector((x * 6.0, z * 6.0, 1.3)))
    for a, b, gauge, w, depth in (((0.5, 33.5), (-1.6, 50.0), 0.93, 0.25, 0.05),
                                  ((-7.2, 19.8), (-6.4, 50.0), 0.8, 0.16, 0.04)):
        d = _seg_dist(x, z, a, b)
        if abs(d - gauge) < 3 * w:
            n -= depth * math.exp(-((d - gauge) / w) ** 2)
    for px, pz, r in PUDDLES:
        d = math.hypot(x - px, z - pz) / r
        if d < 1.3:
            n -= PUDDLE_DEPTH * (1.0 - smooth((d - 0.55) / 0.75))
    return n


def works_level(x, z):
    base = base_level(x, z)
    west = lerp(0.45, 1.0, smooth((x + 8.6) / 0.6)) * smooth((abs(x - QUAY_FENCE_X) - 0.35) / 0.3)
    y = base + churn(x, z) * smooth((z - 19.4) / 0.8) * west
    for pos, yaw, hx, hz, margin, value in _rects():
        lx, lz = world_to_local(pos, yaw, x, z)
        d = max(abs(lx) - hx, abs(lz) - hz, 0.0)
        if d < margin:
            y = lerp(y, base if value is None else value, 1.0 - smooth(d / margin))
    if not _TJ:
        _TJ.extend(terrace_joints())
    best = min(_seg_dist(x, z, a, b) for a, b in zip(_TJ, _TJ[1:]))
    if best < 0.6:
        y = lerp(y, base, 1.0 - smooth((best - 0.35) / 0.25))
    return y


def height(x, z):
    """Ground level (level y) of G14 at (x, z); z = 17.5 is the edge shared with the streets and the quay."""
    if z <= EDGE_Z + 1e-7:
        return neighbour_y(x)
    if x < COPING_X:
        return 0.0
    d = facade_x(z) - x
    if d < 0.85:
        return 0.0
    w = works_level(x, z)
    if d < 0.95:
        return lerp(w, 0.0, (0.95 - d) / 0.1)
    return w


def puddle_level(px, pz):
    return base_level(px, pz) - 0.012