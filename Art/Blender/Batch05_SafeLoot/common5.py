"""Batch05 framework: the nested-model framework of Batch08 (a root empty, Parts with their pivot on the real axis,
empties for interaction and mount points, a 'Wear' vertex colour mask, nested FBX, LOD1 and LOD2), loaded from
Art/Blender/Batch08_ToolsGear/common.py without changing it, plus the few helpers this batch adds.

Model frame (Blender, metres): x across the front (+x to the viewer's right as they face the model), y into the model
(the front faces -y), z up; the origin is the model's pivot (plan centre of its footprint, on its base). Unity reads
Blender (x, y, z) as (x, z, y); the level placement turns the model by a Unity yaw (metrics.json `placements`).
"""

import importlib.util
import math
import os
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

_spec = importlib.util.spec_from_file_location(
    "b08common", os.path.join(REPO, "Art", "Blender", "Batch08_ToolsGear", "common.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

from drylib import export as X          # noqa: E402
from drylib import geo                  # noqa: E402
from drylib import shapes as S          # noqa: E402

Tool, Part, basis, rot, zone, hash01, ramp = C.Tool, C.Part, C.basis, C.rot, C.zone, C.hash01, C.ramp

# Slots (ART_PIPELINE 3). Existing classes, then the classes this batch adds (drylib.materials.LOOT_CLASSES).
SS, PD, PW, GL, WV, FF, GV, AC, RG, TSD = ("Stainless_Brushed", "Plastic_Dark", "Plastic_White", "Glass_Laminated",
                                           "Wood_Veneer", "Fabric_Felt", "Galvanised", "Aluminium_Cast", "Rubber_Grip",
                                           "Tool_Steel_Dark")
PSW, PSI, GP, GC, VEL, PN, PB = ("Paint_Safe_Worn", "Paint_Safe_Interior", "Gold_Polished", "Gold_Cast", "Fabric_Velvet",
                                 "Paper_Banknote", "Paper_Band")

MM = 0.001


def mm(*v):
    return tuple(x * MM for x in v)


def box(p, mn, mx, slot, **kw):
    """A box in the part's current frame (Part.tool_frame pushed by the caller)."""
    return p.box(tuple(mn), tuple(mx), slot, **kw)


def ring_profile(r0, r1, z0, z1, c=0.0):
    """Lathe profile of an annulus r0..r1 from z0 to z1 with an optional chamfer c on the outer top edge (a ring that
    sits on a face: its bottom at z0)."""
    if c <= 0:
        return [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]
    return [(r0, z0), (r1, z0), (r1, z1 - c), (r1 - c, z1), (r0, z1)]


def lathe_ring(m, r0, r1, z0, z1, slot, segs=32, at=None, c=0.0):
    """A closed annular solid about local z (lathe of a closed loop: inner wall, bottom, outer wall, top)."""
    prof = ring_profile(r0, r1, z0, z1, c)
    if at is not None:
        m.push(at)
    rings = []
    for r, z in prof:
        rings.append([m._vert((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z), True)
                      for i in range(segs)])
    n = len(rings)
    sl = m.slot(slot)
    for s in range(n):
        a, b = rings[s], rings[(s + 1) % n]
        for i in range(segs):
            j = (i + 1) % segs
            f = m.bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index = sl
    m.parts += 1
    if at is not None:
        m.pop()


def torus(m, R, r, slot, nu=16, nv=8, at=None, squash=1.0):
    """A closed torus about local z (major radius R, tube radius r; squash < 1 flattens the tube along z)."""
    if at is not None:
        m.push(at)
    rings = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        ring = []
        for k in range(nv):
            b = 2 * math.pi * k / nv
            rr = R + r * math.cos(b)
            ring.append(m._vert((rr * math.cos(a), rr * math.sin(a), r * squash * math.sin(b)), True))
        rings.append(ring)
    sl = m.slot(slot)
    for i in range(nu):
        a, b = rings[i], rings[(i + 1) % nu]
        for k in range(nv):
            j = (k + 1) % nv
            f = m.bm.faces.new((a[k], b[k], b[j], a[j]))
            f.material_index = sl
    m.parts += 1
    if at is not None:
        m.pop()


def ellipsoid(m, c, rx, ry, rz, slot, nu=10, nv=6):
    """A closed UV ellipsoid centred at c (poles on z)."""
    S.tube(m, lambda i, k: (c[0] + rx * math.sin(math.pi * (i + 1) / (nv + 1)) * math.cos(2 * math.pi * k / nu),
                            c[1] + ry * math.sin(math.pi * (i + 1) / (nv + 1)) * math.sin(2 * math.pi * k / nu),
                            c[2] - rz * math.cos(math.pi * (i + 1) / (nv + 1))),
           nu, nv, slot, apex=((c[0], c[1], c[2] - rz), (c[0], c[1], c[2] + rz)))


def brilliant(m, c, d, slot, n=8, at_up=(0, 0, 1)):
    """A round brilliant cut stone of diameter d seated at c with its table facing at_up: table, crown, girdle,
    pavilion to a culet point (n facets round)."""
    up = Vector(at_up).normalized()
    fr = S.axis_frame(Vector(c), Vector(c) + up)
    r = d / 2
    prof = [(0.0, -0.43 * d), (r * 0.98, -0.02 * d), (r, 0.0), (r, 0.02 * d), (r * 0.55, 0.16 * d), (0.0, 0.16 * d)]
    S.lathe(m, prof, slot, segs=n, at=fr)


def clear_frame(point, normal, up=(0, 0, 1)):
    """A frame at point whose +z is normal (for lathes and labels on a face)."""
    nz = Vector(normal).normalized()
    u = Vector(up)
    if abs(u.dot(nz)) > 0.95:
        u = Vector((0, 1, 0))
    x = u.cross(nz).normalized()
    y = nz.cross(x)
    return S.frame(point, x, y)


def boolean_many(m, build_solid, cutters, weld=2e-5):
    """S.boolean with several cutters applied one after another (each a builder of a closed solid in the identity
    frame); faces cut by a cutter take its slot. The result is added to m in its current frame."""
    import bmesh
    import bpy
    a = geo.Model("tmp_bool_a")
    build_solid(a)

    def to_obj(model, tag):
        me = bpy.data.meshes.new(tag)
        model.bm.to_mesh(me)
        for s in model.slots:
            mat = bpy.data.materials.get("__slot__" + s) or bpy.data.materials.new("__slot__" + s)
            me.materials.append(mat)
        ob = bpy.data.objects.new(tag, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    oa = to_obj(a, "tmpA")
    for i, cut in enumerate(cutters):
        b = geo.Model(f"tmp_bool_b{i}")
        cut(b)
        ob = to_obj(b, f"tmpB{i}")
        mod = oa.modifiers.new("Bool", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = ob
        mod.solver = "EXACT"
        try:
            mod.material_mode = "TRANSFER"
        except Exception:
            pass
        with bpy.context.temp_override(object=oa, active_object=oa, selected_objects=[oa]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(me)
        b.bm.free()
    names = [mt.name[len("__slot__"):] for mt in oa.data.materials]
    bm2 = bmesh.new()
    bm2.from_mesh(oa.data)
    bmesh.ops.remove_doubles(bm2, verts=list(bm2.verts), dist=2e-6)
    bmesh.ops.dissolve_degenerate(bm2, edges=list(bm2.edges), dist=weld)
    bm2.verts.ensure_lookup_table()
    bm2.verts.index_update()
    vmap = [m._vert(v.co.copy(), True) for v in bm2.verts]     # _vert applies m's current frame (once)
    for f in bm2.faces:
        try:
            nf = m.bm.faces.new([vmap[v.index] for v in f.verts])
        except ValueError:
            continue
        nf.material_index = m.slot(names[f.material_index] if f.material_index < len(names) else names[0])
    bm2.free()
    me = oa.data
    bpy.data.objects.remove(oa, do_unlink=True)
    bpy.data.meshes.remove(me)
    a.bm.free()
    m.parts += 1


def grid_cuts(part, xs=(), ys=(), zs=()):
    """Cut a part's mesh with axis planes given in tool coordinates (bmesh bisect, nothing removed): the vertices the
    'Wear' vertex colour needs where a big flat face carries a local wear pattern (hands round a dial, a scuffed base)."""
    import bmesh
    inv = part.root_matrix.inverted()
    for axis, vals in ((0, xs), (1, ys), (2, zs)):
        for v in vals:
            co = Vector((0.0, 0.0, 0.0))
            co[axis] = v
            no = Vector((0.0, 0.0, 0.0))
            no[axis] = 1.0
            geom = list(part.bm.verts) + list(part.bm.edges) + list(part.bm.faces)
            bmesh.ops.bisect_plane(part.bm, geom=geom, dist=1e-7, plane_co=inv @ co,
                                   plane_no=(inv.to_3x3() @ no).normalized())
