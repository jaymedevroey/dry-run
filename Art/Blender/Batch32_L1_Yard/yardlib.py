"""Batch 32 helpers: parts placed in level coordinates, the batch's own slots, and the review-only wet material.

Level axes: x east, y up, z north (metres). Blender authoring axes: (x, y, z) = level (x, z, y). L() converts.
"""

import math

from mathutils import Matrix, Vector

from drylib import geo
from drylib import materials as MAT
from drylib import shapes as SH


def L(x, y, z):
    """Level (x, y, z) to Blender (x, z, y)."""
    return (x, z, y)


# Slots this zone needs that no class or kit slot covers (albedo sampled from concept_01 under its overcast key).
SLOTS = {
    "Paint_Condenser_White": dict(albedo="#D3D2CA", metallic=0.0, smooth=0.40, kind="plain",
                                  unity="M_Paint_Condenser_White (new: powder-coated white steel casing of outdoor air "
                                        "conditioning units, a little chalked and dirty)"),
    "Plastic_Bin_Green": dict(albedo="#3F5A3B", metallic=0.0, smooth=0.38, kind="plain",
                              unity="M_Plastic_Bin_Green (new: HDPE of a council wheelie bin, dark green, scuffed)"),
    "Plastic_Bin_Grey": dict(albedo="#434649", metallic=0.0, smooth=0.38, kind="plain",
                             unity="M_Plastic_Bin_Grey (new: HDPE of a wheelie bin, dark grey, scuffed)"),
    "Timber_Pallet": dict(albedo="#8A7457", metallic=0.0, smooth=0.15, kind="plain",
                          unity="M_Timber_Pallet (new: rough sawn softwood of a pallet, weathered grey-brown)"),
    "Cardboard_Wet": dict(albedo="#7D6A50", metallic=0.0, smooth=0.18, kind="plain",
                          unity="M_Cardboard_Wet (new: corrugated board soaked dark)"),
    "Fabric_Sack": dict(albedo="#9A968A", metallic=0.0, smooth=0.20, kind="plain",
                        unity="M_Fabric_Sack (new: woven polypropylene rubble sack, dirty off-white)"),
    "Plastic_Bucket_Yellow": dict(albedo="#B8922E", metallic=0.0, smooth=0.45, kind="plain",
                                  unity="M_Plastic_Bucket_Yellow (new: yellow polypropylene of a mop bucket, faded)"),
}


def ensure_slots(mats, names):
    """Every slot in names as a material: kit and class slots from drylib, the rest from SLOTS."""
    for n in names:
        if n in mats:
            continue
        spec = SLOTS.get(n)
        if spec is None:
            for v in vars(MAT).values():
                if isinstance(v, dict) and isinstance(v.get(n), dict) and "albedo" in v[n]:
                    spec = v[n]
                    break
        if spec is None:
            raise KeyError(f"no slot spec for {n}")
        mats[n] = MAT.build(n, spec)
    return mats


def model(name, pivot, kind="prop", role=""):
    """A Model whose parts are given in level coordinates; its origin (pivot) is the level point `pivot`."""
    m = geo.Model(name, kind=kind, role=role)
    m.pivot = tuple(pivot)
    m.push(Matrix.Translation((-pivot[0], -pivot[2], -pivot[1])))
    return m


def local_model(name, pivot, kind="prop", role=""):
    """A Model built in its own Blender frame (origin = pivot, x east, y north, z up)."""
    m = geo.Model(name, kind=kind, role=role)
    m.pivot = tuple(pivot)
    return m


def lbox(m, x0, x1, y0, y1, z0, z1, slot, bevel=0.0, core=True):
    """Axis box from level ranges x, y (up), z."""
    return m.box((min(x0, x1), min(z0, z1), min(y0, y1)), (max(x0, x1), max(z0, z1), max(y0, y1)), slot, bevel=bevel,
                 core=core)


def lbar(m, p0, p1, w, t, slot, up=(0.0, 0.0, 1.0), bevel=0.0, core=True):
    m.bar(L(*p0), L(*p1), w, t, slot, up=up, bevel=bevel, core=core)


def lcyl(m, p0, p1, r, slot, segs=8, core=True):
    m.cyl(L(*p0), L(*p1), r, slot, segs=segs, core=core)


def area2(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))


def prism_x(m, pts_zy, x0, x1, slot, core=True):
    """Outline in the level (z, y) plane extruded along level x from x0 to x1."""
    pts = list(pts_zy) if area2(pts_zy) > 0 else list(reversed(pts_zy))
    fr = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return SH.plate(m, pts, x0, x1, slot, core=core, at=fr)


def prism_z(m, pts_xy, z0, z1, slot, core=True):
    """Outline in the level (x, y) plane extruded along level z from z0 to z1."""
    pts = list(pts_xy) if area2(pts_xy) > 0 else list(reversed(pts_xy))
    fr = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return SH.plate(m, pts, -z1, -z0, slot, core=core, at=fr)


def fface(m, verts, slot, want):
    """A face whose normal is turned to point along `want` (model frame)."""
    f = m.bm.faces.new(verts)
    f.material_index = m.slot(slot)
    f.normal_update()
    if f.normal.dot(Vector(want)) < 0:
        f.normal_flip()
    return f


def annulus(m, origin, axis, ri, ro, h, slot, segs=24, core=True):
    """A closed ring (washer) from `origin` along `axis` (Blender frame of the model), radii ri to ro, length h."""
    fr = SH.axis_frame(origin, Vector(origin) + Vector(axis))
    m.push(fr)
    rings = []
    for r, z in ((ro, 0.0), (ro, h), (ri, h), (ri, 0.0)):
        rings.append([m._vert((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z), core)
                      for k in range(segs)])
    m.pop()
    ax = Vector(axis).normalized()
    c = Vector(origin)
    for s in range(4):
        a, b = rings[s], rings[(s + 1) % 4]
        for k in range(segs):
            j = (k + 1) % segs
            vs = (a[k], a[j], b[j], b[k])
            mid = sum((v.co for v in vs), Vector()) / 4
            radial = (mid - c) - ax * (mid - c).dot(ax)
            want = {0: radial, 1: ax, 2: -radial, 3: -ax}[s]
            fface(m, vs, slot, want)
    m.parts += 1


def loft_shell(m, outer0, z0, outer1, z1, inner0, inner1, t, slot, centre=(0.0, 0.0), core=True):
    """An open-topped tapered tub: outer outline outer0 at z0 to outer1 at z1, wall and floor thickness t."""
    n = len(outer0)
    cx, cy = centre
    vo0 = [m._vert((x, y, z0), core) for x, y in outer0]
    vo1 = [m._vert((x, y, z1), core) for x, y in outer1]
    vi0 = [m._vert((x, y, z0 + t), core) for x, y in inner0]
    vi1 = [m._vert((x, y, z1), core) for x, y in inner1]
    for i in range(n):
        j = (i + 1) % n
        mx = (outer0[i][0] + outer0[j][0]) / 2 - cx
        my = (outer0[i][1] + outer0[j][1]) / 2 - cy
        fface(m, (vo0[i], vo0[j], vo1[j], vo1[i]), slot, (mx, my, 0.0))
        fface(m, (vi0[i], vi0[j], vi1[j], vi1[i]), slot, (-mx, -my, 0.0))
        fface(m, (vo1[i], vo1[j], vi1[j], vi1[i]), slot, (0.0, 0.0, 1.0))
    fface(m, vo0, slot, (0.0, 0.0, -1.0))
    fface(m, vi0, slot, (0.0, 0.0, 1.0))
    m.parts += 1


def ring_prism(m, outer, inner, z0, z1, slot, centre=(0.0, 0.0), core=True):
    """A closed band between two outlines of equal vertex count, from z0 to z1."""
    n = len(outer)
    cx, cy = centre
    vo0 = [m._vert((x, y, z0), core) for x, y in outer]
    vo1 = [m._vert((x, y, z1), core) for x, y in outer]
    vi0 = [m._vert((x, y, z0), core) for x, y in inner]
    vi1 = [m._vert((x, y, z1), core) for x, y in inner]
    for i in range(n):
        j = (i + 1) % n
        mx = (outer[i][0] + outer[j][0]) / 2 - cx
        my = (outer[i][1] + outer[j][1]) / 2 - cy
        fface(m, (vo0[i], vo0[j], vo1[j], vo1[i]), slot, (mx, my, 0.0))
        fface(m, (vi0[i], vi0[j], vi1[j], vi1[i]), slot, (-mx, -my, 0.0))
        fface(m, (vo1[i], vo1[j], vi1[j], vi1[i]), slot, (0.0, 0.0, 1.0))
        fface(m, (vo0[i], vo0[j], vi0[j], vi0[i]), slot, (0.0, 0.0, -1.0))
    m.parts += 1


def panel_hole(m, x0, x1, z0, z1, cx, cz, r, y0, y1, slot, n=32, core=True):
    """A flat panel in the Blender X-Z plane (y0 front to y1 back) with a round hole of radius r at (cx, cz)."""
    corners = [math.atan2(zz - cz, xx - cx) % (2 * math.pi) for xx, zz in ((x1, z0), (x1, z1), (x0, z1), (x0, z0))]
    angles = sorted(set([2 * math.pi * k / n for k in range(n)] + corners))
    rect, circ = [], []
    for a in angles:
        dx, dz = math.cos(a), math.sin(a)
        s = 1e9
        if dx > 1e-9:
            s = min(s, (x1 - cx) / dx)
        if dx < -1e-9:
            s = min(s, (x0 - cx) / dx)
        if dz > 1e-9:
            s = min(s, (z1 - cz) / dz)
        if dz < -1e-9:
            s = min(s, (z0 - cz) / dz)
        rect.append((cx + dx * s, cz + dz * s))
        circ.append((cx + dx * r, cz + dz * r))
    k = len(angles)
    rf = [m._vert((p[0], y0, p[1]), core) for p in rect]
    rb = [m._vert((p[0], y1, p[1]), core) for p in rect]
    cf = [m._vert((p[0], y0, p[1]), core) for p in circ]
    cb = [m._vert((p[0], y1, p[1]), core) for p in circ]
    for i in range(k):
        j = (i + 1) % k
        fface(m, (rf[i], rf[j], cf[j], cf[i]), slot, (0, -1, 0))
        fface(m, (rb[i], rb[j], cb[j], cb[i]), slot, (0, 1, 0))
        mx = (circ[i][0] + circ[j][0]) / 2 - cx
        mz = (circ[i][1] + circ[j][1]) / 2 - cz
        fface(m, (cf[i], cf[j], cb[j], cb[i]), slot, (-mx, 0, -mz))
        mx = (rect[i][0] + rect[j][0]) / 2 - cx
        mz = (rect[i][1] + rect[j][1]) / 2 - cz
        fface(m, (rf[i], rf[j], rb[j], rb[i]), slot, (mx, 0, mz))
    m.parts += 1


# ---------------------------------------------------------------- review-only material changes (never exported)

def wet_ground_review(mat):
    """Concrete_Slab for the review: the 'Wet' vertex colour (R wet 0 dry to 1 standing water, G dirt) darkens the
    albedo and lowers roughness; above 0.8 it is a mirror puddle. Unity reads the same mask in its own shader."""
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type = "GEOMETRY"
    attr.attribute_name = "Wet"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr.outputs["Color"], sep.inputs["Color"])
    wet, dirt = sep.outputs[0], sep.outputs[1]

    def rng(v, a, c, lo=0.0, hi=1.0):
        n = nt.nodes.new("ShaderNodeMapRange")
        n.clamp = True
        nt.links.new(v, n.inputs["Value"])
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = a, c
        n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = lo, hi
        return n.outputs["Result"]

    def mix(a_sock, a_val, colour, fac, blend="MULTIPLY"):
        n = nt.nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        if a_sock is not None:
            nt.links.new(a_sock, n.inputs[6])
        else:
            n.inputs[6].default_value = a_val
        n.inputs[7].default_value = colour
        nt.links.new(fac, n.inputs[0])
        return n.outputs[2]

    src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
    val = tuple(b.inputs["Base Color"].default_value)
    col = mix(src, val, MAT.hex_lin("#5E5040"), rng(dirt, 0.0, 1.0, 0.0, 0.75))
    col = mix(col, None, (0.30, 0.30, 0.30, 1.0), rng(wet, 0.15, 0.85, 0.0, 1.0))
    nt.links.new(col, b.inputs["Base Color"])
    r0 = b.inputs["Roughness"].default_value
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.clamp = True
    nt.links.new(wet, rough.inputs["Value"])
    rough.inputs["From Min"].default_value, rough.inputs["From Max"].default_value = 0.2, 0.85
    rough.inputs["To Min"].default_value, rough.inputs["To Max"].default_value = r0, 0.03
    nt.links.new(rough.outputs["Result"], b.inputs["Roughness"])


def wet_sheen_review(mat, rough=0.22):
    """Rain-wet painted and plastic surfaces for the review renders: roughness lowered (only when unlinked)."""
    b = mat.node_tree.nodes.get("Principled BSDF")
    if b is not None and not b.inputs["Roughness"].links:
        b.inputs["Roughness"].default_value = min(b.inputs["Roughness"].default_value, rough)