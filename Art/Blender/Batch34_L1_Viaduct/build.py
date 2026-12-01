"""Batch 34, L1 railway viaduct and underpass (LEVEL_L1 3, 11, 12.1; docs/level/L1_block.json): the brick and stone
wall of the railway embankment that closes the level on the east (B15, X05), its skew road arch (O57) with the
underpass behind it (G17, the two tunnel lights P73 and P74, and the dead end where the road bends away), the pier
between the road arch and the canal arch where the quay ends (X08's wall), the canal arch ring, string course,
parapet, coping, the earth top up to the ballast, ivy and scrub, and the road-closed barrier X04.

    blender.exe --background --factory-startup --python Art/Blender/Batch34_L1_Viaduct/build.py -- --round 1
    options: --no-render, --samples N, --only day|night
Output: Art/Export/Batch34_L1_Viaduct/*.fbx and placement.json; review renders in
Builds/art-review/Batch34_L1_Viaduct/round<N>/.

Plan geometry (level x east, z north = Blender x, y; level y up = Blender z): the viaduct's west face runs from
(6.22, -60) to (30.22, 60), 11.3 degrees east of north; the east face 9 m further east along x. Both arches run
along x (G17 and G20 are x-aligned), so their barrels are skew to the face: the JSON width (7.14) is measured along
the face, the barrel's square span is 7.0. Kit pieces (drylib/kit_l1.py): string_course, quoins, facade_frame, at,
realize. Written here because the kit has none: skew segmental arch rings with voussoirs and keystone, imposts,
buttress piers, parapet and coping, the carved mass with its barrels, foliage masses and ivy curtains, the barrier.
"""

import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils import noise as NOISE

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as E          # noqa: E402
from drylib import geo                  # noqa: E402
from drylib import kit_l1 as K          # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
from drylib import shapes as SH         # noqa: E402

sys.path.insert(0, HERE)
import beyond as BY                     # noqa: E402
import ivy as IV                        # noqa: E402

BATCH = "Batch34_L1_Viaduct"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
REF = os.path.join(REPO, "docs", "reference", "tutorial-surroundings", "concept_01.png")
REF_D = os.path.join(REPO, "docs", "reference", "tutorial-surroundings-extra", "view_D_east_end.png")
ZONE_CROP = (1900, 250, 788, 900)            # x, y, w, h in concept_01 pixels: the east end with the viaduct

# ---------------------------------------------------------------- new slots (this zone only)
NEW_CLASSES = {
    "Galvanised_Mesh":  dict(albedo="#A7ABAE", metallic=1.0, smooth=0.42, kind="plain",
                             unity="Batch22's welded-mesh card (LOD1, LOD2 of the far barrier's fence panels)"),
    "Galvanised_Bars":  dict(albedo="#A7ABAE", metallic=1.0, smooth=0.42, kind="plain",
                             unity="M_L1_Galvanised_Bars (new: the guard-rail panels' 18 mm bar infill at a distance, "
                                   "LOD1 and LOD2 of both barriers: one two-sided card, an alpha map of one bar per "
                                   "bar spacing; alpha-blended)"),
    "Emit_Tunnel_Warm": dict(albedo="#E2DED4", metallic=0.0, smooth=0.50, kind="plain",
                             unity="M_Tunnel_Warm (new emitter: opal diffuser of the underpass bulkheads P73, P74 and "
                                   "the light at the underpass end; off: opal; lit #FFE2BC HDR 5)"),
    "Stone_Sooted":     dict(albedo="#9A9286", metallic=0.0, smooth=0.25, kind="dressed",
                             unity="M_Stone_Sooted (new: the viaduct's tooled sandstone, soot-grey: voussoirs, keystones, "
                                   "imposts, quoins, string course, coping; the image's railway stone is far darker than "
                                   "the jeweller's buff Stone_Dressed)"),
    "Ashlar_Sooted":    dict(albedo="#8E897F", metallic=0.0, smooth=0.22, kind="ashlar",
                             unity="M_Ashlar_Sooted (new: soot-grey sandstone ashlar of the viaduct parapet and the "
                                   "underpass walls, 600 x 300 mm blocks; Stone_Ashlar_Buff is the jeweller's clean buff)"),
    "Stain_Lime":       dict(albedo="#8F877D", metallic=0.0, smooth=0.30, kind="plain",
                             unity="M_Stain_Lime (new: lime bloom run from weep holes on brick, 3 mm proud strips)"),
    "Stain_Damp":       dict(albedo="#4F423C", metallic=0.0, smooth=0.55, kind="plain",
                             unity="M_Stain_Damp (new: dark wet run-off streaks under the string course, 3 mm proud)"),
    "Ashlar_Tunnel":    dict(albedo="#5F5A52", metallic=0.0, smooth=0.25, kind="ashlar",
                             unity="M_Ashlar_Tunnel (new, smallfixes: the underpass's stone-faced side walls, "
                                   "Ashlar_Sooted grimed by traffic and seepage, a step darker)"),
    "Soot_Black":       dict(albedo="#2E2A27", metallic=0.0, smooth=0.20, kind="plain",
                             unity="M_Soot_Black (new, smallfixes: soot film along the underpass vault's crown, 4 mm "
                                   "inside the brick; matte warm black)"),
    "Ivy_Shade":        dict(albedo="#262B1C", metallic=0.0, smooth=0.15, kind="plain",
                             unity="M_Ivy_Shade (new, smallfixes: the dark under-layer of the viaduct's ivy, an opaque "
                                   "sheet 2 to 12 cm in front of the masonry behind the leaf cards; deep green-black)"),
    "Paint_Road_White": dict(albedo="#D2D0C8", metallic=0.0, smooth=0.45, kind="plain",
                             unity="same slot as Batch25 (road markings beyond the underpass)"),
}
MAT.CLASSES.update(NEW_CLASSES)
TUNNEL_ON = ("#FFE2BC", 5.0)

# ---------------------------------------------------------------- plan
SLOPE = 0.2                                  # dx / dz of both faces
A_W, B_W = (30.22, 60.0), (6.22, -60.0)      # west face, north end on the left seen from the west
A_E, B_E = (15.22, -60.0), (39.22, 60.0)     # east face, south end on the left seen from the east
FLEN = math.hypot(24.0, 120.0)
KU = FLEN / 120.0                            # face length per metre of level z
T_PERP = 9.0 / KU                            # thickness square to the faces
FOOT = -6.0                                  # smallfixes: deep enough for every terrain and the canal bed
STRING_Z, STRING_H = 5.28, 0.32              # LEVEL_L1 11: 5.6 m to the string course (its top)
PARAPET_Z, COPING_Z, TOP_Z = 5.6, 6.45, 6.6  # B15 parapet_top 6.6
FILL_Z = 6.85                                # earth under the ballast (K10, ballast to 7.0 and above)
PARAPET_T = 0.50
BRICK, STONE, ASHLAR, QUAY = "Brick_RedBrown", "Stone_Sooted", "Ashlar_Sooted", "Stone_Quay"
GREEN, AUTUMN = "Foliage_Green", "Foliage_Autumn"


def xw(n):
    return 6.22 + SLOPE * (n + 60.0)


def xe(n):
    return xw(n) + 9.0


def u_of(n):
    """u along the west face (facade frame from A_W) of level z n."""
    return (60.0 - n) * KU


def n_of(u):
    return 60.0 - u / KU


def ground_h(n):
    """Level y of the ground in front of the west face at level z n (LEVEL_L1 3): pavement 0 north of -3.6,
    carriageway and bays -0.12 to -13.4, quay walkway 0 to -15.6, water -2.2 beyond."""
    if n > -3.6:
        return 0.0
    if n > -13.4:
        return -0.12
    if n > -15.6:
        return 0.0
    return -2.2


class Arch:
    def __init__(self, o, foot):
        self.id = o["id"]
        za, zb = o["a"][1], o["b"][1]
        self.n0 = (za + zb) / 2
        self.hs = abs(za - zb) / 2           # half the square span (the barrel runs along x)
        self.spring, self.head = float(o["spring"]), float(o["head"])
        rise = self.head - self.spring
        self.r = (self.hs ** 2 + rise ** 2) / (2 * rise)
        self.hc = self.head - self.r
        self.phis = math.asin(self.hs / self.r)
        self.foot = foot
        self.width_face = float(o["width"])
        self.u0, self.u1 = u_of(max(za, zb)), u_of(min(za, zb))

    def pt(self, phi, rad):
        return self.n0 + rad * math.sin(phi), self.hc + rad * math.cos(phi)

    def outline(self, segs, bottom):
        """(n, h) outline of the opening, counter-clockwise: bottom, the south jamb up, the arc, the north jamb down."""
        s, n = self.n0 - self.hs, self.n0 + self.hs
        pts = [(s, bottom), (n, bottom), (n, self.spring)]
        for i in range(1, segs):
            phi = self.phis - 2 * self.phis * i / segs
            pts.append(self.pt(phi, self.r))
        pts.append((s, self.spring))
        return pts


# ---------------------------------------------------------------- low-level helpers

def hexa(m, pts, slot, bevel=0.0):
    """A closed six-sided block from 8 points (0-3 one end, 4-7 the other, in the same order); outward winding is
    checked against the block's centre, so any convex block in any frame comes out right."""
    vs = [m._vert(p, True) for p in pts]
    c = Vector((0.0, 0.0, 0.0))
    for v in vs:
        c += v.co
    c /= 8.0
    made = []
    for idx in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        f = m.bm.faces.new([vs[i] for i in idx])
        f.material_index = m.slot(slot)
        f.normal_update()
        if (f.calc_center_median() - c).dot(f.normal) < 0:
            f.normal_flip()
        made.append(f)
    if bevel > 0:
        m._bevel(made, bevel, 1, slot)
    m.parts += 1
    return made


def prism_x(m, outline, x0, x1, slot_fn, cap_slot):
    """Prism of an (n, h) outline (counter-clockwise seen from +x) from level x0 to x1; edge i takes slot_fn(i, a, b)."""
    v0 = [m._vert((x0, n, h), True) for n, h in outline]
    v1 = [m._vert((x1, n, h), True) for n, h in outline]
    k = len(outline)
    f = m.bm.faces.new(list(reversed(v0)))
    f.material_index = m.slot(cap_slot)
    f = m.bm.faces.new(v1)
    f.material_index = m.slot(cap_slot)
    for i in range(k):
        j = (i + 1) % k
        f = m.bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
        f.material_index = m.slot(slot_fn(i, outline[i], outline[j]))
    m.parts += 1


def oriented_face(m, verts, slot, want):
    f = m.bm.faces.new(verts)
    f.material_index = m.slot(slot)
    f.normal_update()
    if f.normal.dot(want) < 0:
        f.normal_flip()
    return f


def carve(m, build_solid, ops):
    """Exact booleans on a solid: ops is [(operation, builder), ...] applied in order (UNION, DIFFERENCE); faces made
    by a cutter take the cutter's slot. The result goes into m in its current frame (shapes.boolean, chained)."""
    a = geo.Model("tmp_carve_a")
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

    oa = to_obj(a, "tmpCarveA")
    tools = []
    for i, (op, build) in enumerate(ops):
        b = geo.Model(f"tmp_carve_b{i}")
        build(b)
        ob = to_obj(b, f"tmpCarveB{i}")
        tools.append(ob)
        mod = oa.modifiers.new(f"Bool{i}", "BOOLEAN")
        mod.operation = op
        mod.object = ob
        mod.solver = "EXACT"
        try:
            mod.material_mode = "TRANSFER"
        except Exception:
            pass
        with bpy.context.temp_override(object=oa, active_object=oa, selected_objects=[oa]):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        b.bm.free()
    names = [mt.name[len("__slot__"):] for mt in oa.data.materials]
    bm2 = bmesh.new()
    bm2.from_mesh(oa.data)
    bmesh.ops.remove_doubles(bm2, verts=list(bm2.verts), dist=2e-6)
    bmesh.ops.dissolve_degenerate(bm2, edges=list(bm2.edges), dist=4e-5)
    bm2.verts.ensure_lookup_table()
    bm2.verts.index_update()
    M = m.stack[-1]
    vmap = [m.bm.verts.new(M @ v.co) for v in bm2.verts]
    for v in vmap:
        for i in range(3):
            m.core_min[i] = min(m.core_min[i], v.co[i])
            m.core_max[i] = max(m.core_max[i], v.co[i])
    for f in bm2.faces:
        try:
            nf = m.bm.faces.new([vmap[v.index] for v in f.verts])
        except ValueError:
            continue
        nf.material_index = m.slot(names[f.material_index] if f.material_index < len(names) else names[0])
    bm2.free()
    for o in [oa] + tools:
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
    a.bm.free()
    m.parts += 1

# ---------------------------------------------------------------- the wall (B15, X05, the pier, both arch rings)

PILASTERS_W = [(62.0, 62.9), (74.3, 75.8), (87.2, 88.7)] + [(c - 0.7, c + 0.7) for c in
                                                            (8.0, 17.0, 26.0, 35.0, 44.0, 53.0, 97.0, 106.0, 115.0)]
PILASTERS_E = [(c - 0.7, c + 0.7) for c in (10.0, 28.0, 46.0, 64.0, 82.0, 100.0, 118.0)]
PIL_PROUD = 0.28


def build_mass(m, road, canal):
    """The embankment's brick body to the string course, carved by the road barrel (to the end wall at END_X and the
    turn north) and the canal barrel (right through). Barrel slots: vault brick, side walls stone-faced (road) or
    quay stone (canal), the underpass end and turn in dark ashlar."""
    def solid(a):
        SH.plate(a, [(6.22, -60.0), (15.22, -60.0), (39.22, 60.0), (30.22, 60.0)], FOOT, STRING_Z, BRICK)

    def road_cut(b):
        ol = road.outline(25, -0.30)
        nseg = len(ol)

        def slot(i, pa, pb):
            if i == 0:
                return "Asphalt"
            if abs(pa[0] - pb[0]) < 1e-6:
                return "Ashlar_Tunnel"
            return BRICK
        prism_x(b, ol, 12.0, 34.0, slot, ASHLAR)     # right through the viaduct (smallfixes: no end wall)

    def canal_cut(b):
        ol = canal.outline(25, -3.0)

        def slot(i, pa, pb):
            if i == 0:
                return QUAY
            if abs(pa[0] - pb[0]) < 1e-6:
                return QUAY
            return BRICK
        prism_x(b, ol, 0.0, 50.0, slot, QUAY)

    carve(m, solid, [("DIFFERENCE", road_cut), ("DIFFERENCE", canal_cut)])


def ring(m, arch, xface, sgn, count=31, depth=0.50, key=0.12, proud=0.045, back=0.45, joint=0.008, header=True):
    """Stone voussoirs of a skew segmental arch on the face x = xface(n): radial joints in the barrel's square
    section, every block extruded along x (sgn +1: the face looks west), the middle one a taller, prouder keystone."""
    step = 2 * arch.phis / count
    g = joint / arch.r / 2
    ri = arch.r - 0.015
    for i in range(count):
        pa = -arch.phis + i * step + g
        pb = -arch.phis + (i + 1) * step - g
        kst = i == count // 2
        re = arch.r + depth + (key if kst else 0.0)
        pr = proud + (0.04 if kst else 0.0)
        pts = []
        for s in (-pr, back):
            for phi, rad in ((pa, ri), (pb, ri), (pb, re), (pa, re)):
                n, h = arch.pt(phi, rad)
                pts.append((xface(n) + sgn * s, n, h))
        hexa(m, pts, STONE)
        if header and not kst:
            # a course of brick headers round the stone ring, a little proud of the spandrel
            pts = []
            for s in (-0.02, 0.25):
                for phi, rad in ((pa - g, re + 0.01), (pb + g, re + 0.01), (pb + g, re + 0.24), (pa - g, re + 0.24)):
                    n, h = arch.pt(phi, rad)
                    pts.append((xface(n) + sgn * s, n, h))
            hexa(m, pts, BRICK)


def impost_and_jambs(m, arch, h_from, course=0.30, imp_h=0.35):
    """Impost blocks at the springing (projecting into the opening and along the face, returning 0.6 m into the
    barrel) and raised quoins on the face below them, both jambs, west face."""
    for nj, out in ((arch.n0 + arch.hs, 1.0), (arch.n0 - arch.hs, -1.0)):
        ni, no = nj - out * 0.07, nj + out * 0.85
        h0, h1 = arch.spring - imp_h, arch.spring
        pts = []
        for h in (h0, h1):
            pts += [(xw(ni) - 0.07, ni, h), (xw(no) - 0.07, no, h), (xw(no) + 0.6, no, h), (xw(ni) + 0.6, ni, h)]
        hexa(m, pts, STONE, bevel=0.01)
        # a thin weathered fillet on the impost
        pts = []
        for h in (h1, h1 + 0.05):
            a, b = nj - out * 0.04, nj + out * 0.80
            pts += [(xw(a) - 0.04, a, h), (xw(b) - 0.04, b, h), (xw(b) + 0.5, b, h), (xw(a) + 0.5, a, h)]
        hexa(m, pts, STONE)
        k = int((h0 - h_from) // course)
        for i in range(k):
            za = h_from + i * course
            zb = za + course - 0.012
            ln = 0.55 if i % 2 == 0 else 0.32
            a, b = nj - out * 0.02, nj + out * ln
            pts = []
            for h in (za, zb):
                pts += [(xw(a) - 0.025, a, h), (xw(b) - 0.025, b, h), (xw(b) + 0.25, b, h), (xw(a) + 0.25, a, h)]
            hexa(m, pts, STONE, bevel=0.008)


def face_dressing(m, pilasters, arches_u, rng, west=True):
    """In a facade frame (u along, y inwards, z up): buttress piers with stone caps and plinths, the string course
    (deeper over the piers), the ashlar parapet and its coping."""
    for u0, u1 in pilasters:
        if any(a - 0.2 < u1 and u0 < b + 0.2 for a, b in arches_u):
            continue
        m.box((u0, -PIL_PROUD, FOOT), (u1, 0.05, STRING_Z), BRICK)
        m.box((u0 - 0.03, -PIL_PROUD - 0.03, FOOT), (u1 + 0.03, 0.03, 0.45), STONE, bevel=0.01)
        m.box((u0 - 0.03, -PIL_PROUD - 0.05, 0.45), (u1 + 0.03, 0.03, 0.55), STONE, bevel=0.01)
        K.string_course(m, u0, u1, STRING_Z, height=STRING_H, proj=PIL_PROUD + 0.16, returns=(True, True), slot=STONE)
        if west:
            # stepped stone weathering where the pier meets the string course
            m.box((u0, -PIL_PROUD - 0.02, STRING_Z - 0.30), (u1, 0.03, STRING_Z), STONE, bevel=0.01)
    K.string_course(m, 0.0, FLEN, STRING_Z, height=STRING_H, proj=0.16, returns=(False, False), slot=STONE)
    m.box((0.0, 0.0, STRING_Z), (FLEN, PARAPET_T, COPING_Z), ASHLAR)
    m.box((0.0, -0.07, COPING_Z), (FLEN, PARAPET_T + 0.07, TOP_Z), STONE, bevel=0.012)


def weeps_and_stains(m, rng, arches):
    """West face, facade frame: iron weep pipes with short lime runs, and damp patches under the string course's drip,
    kept off the arch rings (arches: [(Arch, extrados margin)])."""
    def clear(u, z0, z1, w):
        for arch, extra in arches:
            if arch.u0 - 0.8 - w < u < arch.u1 + 0.8 + w and z0 < arch.head + 0.9 + extra:
                return False
        return True
    weeps = [(71.7, 0.5), (73.3, 0.5), (76.3, 0.5), (78.3, 0.5), (63.2, 0.55), (72.9, 4.05), (77.0, 4.15),
             (81.5, 4.0), (90.0, 3.9), (47.5, 3.8), (93.5, 3.9), (39.0, 3.7), (88.5, 0.0)]
    for u, h in weeps:
        m.cyl((u, 0.06, h), (u, -0.035, h), 0.032, "Cast_Iron_Black", segs=6)
        ln = 0.25 + rng.random() * (0.55 if h > 2 else 0.2)
        m.box((u - 0.04, -0.003, h - ln), (u + 0.04, 0.01, h - 0.035), "Stain_Lime")
        m.box((u - 0.018, -0.003, h - ln * 1.45), (u + 0.018, 0.01, h - ln), "Stain_Lime")
    u = 4.0
    while u < FLEN - 4.0:
        w = 0.5 + rng.random() * 0.9
        ln = 0.3 + rng.random() * 0.6
        z0 = STRING_Z - ln
        if clear(u, z0, STRING_Z, w) and not any(a - 0.1 < u + w / 2 and u - w / 2 < b + 0.1 for a, b in PILASTERS_W):
            m.box((u - w / 2, -0.003, z0), (u + w / 2, 0.01, STRING_Z - 0.005), "Stain_Damp")
            m.box((u - w / 4, -0.003, z0 - ln * 0.6), (u + w / 5, 0.01, z0), "Stain_Damp")
        u += 3.5 + rng.random() * 5.0

def build_wall(road, canal, piv):
    m = K.new_model("SM_L1_Viaduct_Wall", role="L1 B15 railway viaduct and embankment wall (X05, X08 pier), "
                                                "road arch O57 ring, canal arch O59 ring, parapet, earth top")
    rng = random.Random(34)
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    build_mass(m, road, canal)
    ring(m, road, xw, 1.0)
    ring(m, canal, xw, 1.0)
    impost_and_jambs(m, road, -0.12)
    impost_and_jambs(m, canal, -2.2)
    arches_u = [(road.u0, road.u1), (canal.u0, canal.u1)]
    with K.at(m, K.facade_frame(A_W, B_W)):
        face_dressing(m, PILASTERS_W, arches_u, rng, west=True)
        weeps_and_stains(m, rng, [(road, 0.0), (canal, 0.0)])
        # earth top between the parapets, up to the ballast bed (K10 lies on it at 6.85 to 7.15)
        SH.plate(m, [(PARAPET_T - 0.05, STRING_Z), (T_PERP - PARAPET_T + 0.05, STRING_Z),
                     (T_PERP - PARAPET_T + 0.05, 6.40), (T_PERP - 2.0, FILL_Z), (2.0, FILL_Z),
                     (PARAPET_T - 0.05, 6.40)], 0.0, FLEN, GREEN, at=K._yz_frame(0.0))
    ue = lambda n: (n + 60.0) * KU
    e_arch = [(ue(canal.n0 - canal.hs), ue(canal.n0 + canal.hs)), (ue(road.n0 - road.hs), ue(road.n0 + road.hs))]
    with K.at(m, K.facade_frame(A_E, B_E)):
        face_dressing(m, PILASTERS_E, e_arch, rng, west=False)
    ring(m, canal, xe, -1.0, count=19, depth=0.5, key=0.12, header=False)
    ring(m, road, xe, -1.0)                         # the far mouth of the road arch
    m.pop()
    return m

# ---------------------------------------------------------------- underpass floor and its far end (G17, K14 end light)

def lamp_frame(road, x, h):
    """Frame of a bulkhead on the road barrel's north haunch at level x and height h: origin on the vault surface,
    local x along the tunnel, local z out of the vault (towards the barrel's axis), local y up the slope."""
    dh = h - road.hc
    dn = math.sqrt(road.r ** 2 - dh ** 2)
    n = road.n0 + dn
    out = Vector((0.0, -dn, -dh)).normalized()            # into the tunnel, Blender (x, y=n, z=h)
    ax = Vector((1.0, 0.0, 0.0))
    up = out.cross(ax).normalized()
    if up.z < 0:
        up = -up
    rot = Matrix((ax, up, ax.cross(up))).transposed()
    if rot.col[2].dot(out) < 0:
        rot = Matrix((ax, -up, ax.cross(-up))).transposed()
    return Vector((x, n, h)), rot, out


def bulkhead(m, length=0.90, width=0.12, depth=0.15, lit_slot="Emit_Tunnel_Warm"):
    """A linear bulkhead in its own frame: back on z = 0, x along, y across, z out; grey body, opal diffuser."""
    hl, hw = length / 2, width / 2
    m.box((-hl - 0.03, -hw - 0.02, 0.0), (hl + 0.03, hw + 0.02, 0.025), "Paint_Enclosure_Grey", bevel=0.006)
    m.box((-hl, -hw, 0.025), (hl, hw, depth - 0.045), "Paint_Enclosure_Grey", bevel=0.008)
    m.box((-hl + 0.03, -hw + 0.015, depth - 0.045), (hl - 0.03, hw - 0.015, depth), lit_slot, bevel=0.01)
    for sx in (-1, 1):
        m.box((sx * (hl - 0.005) - 0.012, -hw - 0.005, 0.03), (sx * (hl - 0.005) + 0.012, hw + 0.005, depth - 0.02),
              "Paint_Enclosure_Grey")
    # cable gland and conduit to the vault
    m.cyl((-hl - 0.03, 0.0, 0.03), (-hl - 0.25, 0.0, 0.03), 0.012, "Paint_Enclosure_Grey", segs=6)


def build_tunnel_light(road, piv_x, h):
    p, rot, out = lamp_frame(road, piv_x, h)
    m = geo.Model("SM_L1_Viaduct_TunnelLight", kind="prop", role="L1 P73, P74 tunnel bulkhead on the vault haunch")
    m.push(rot.to_4x4())
    bulkhead(m)
    m.pop()
    return m, p, out


def build_underpass(road, piv):
    m = K.new_model("SM_L1_Viaduct_Underpass", role="L1 G17 underpass at full length: floor, footway and kerb, "
                                                     "drainage, soot, lime and damp on the barrel, the conduit")
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    V = __import__("types").SimpleNamespace(**globals())
    BY.underpass_floor(V, m, road)
    BY.tunnel_dressing(V, m, road, random.Random(3420))
    m.pop()
    return m


# ---------------------------------------------------------------- barrier X04

FAR_FRAME = ((28.4, -1.2), (28.4, -11.0))    # the far mouth's barrier line, u = -1.2 - level z, y east


def far_gnd(u):
    n = FAR_FRAME[0][1] - u
    return 0.0 if n > -3.6 or n < -9.6 else -0.12


def build_barrier(road, piv, far=False, lod=0):
    """In a facade frame (street side -y): the boom on its hinge post (south) resting in a fork post (north), 7.0 m
    long, axis at 0.95 m (X04 boom_y), red and white bands; three guard-rail panels under it; a road-closed sign.
    far: the same barrier across the far mouth (west face of the frame towards the tunnel), with mesh fence panels
    closing both footways.
    lod 1 and 2 (the _LOD1 and _LOD2 files, from 4 m in Unity): the guard-rail panels' bar infill as one
    Galvanised_Bars card per panel and the fence panels' mesh as Galvanised_Mesh cards (geo.Model.card). Walk 2: from
    the street the near barrier's 18 mm bars stood over the far one's 12 m behind, both under a pixel, and the two
    grids shimmered through each other (the street stand's third flashing object)."""
    suffix = f"_LOD{lod}" if lod else ""
    if far:
        m = geo.Model("SM_L1_Viaduct_BarrierFar" + suffix, kind="hero", role="L1 barrier and fencing across the far "
                                                                          "mouth of the underpass")
        gnd, frame, hinge_u = far_gnd, K.facade_frame(*FAR_FRAME), 8.7
    else:
        m = geo.Model("SM_L1_Viaduct_Barrier" + suffix, kind="hero", role="L1 X04 underpass barrier")
        gnd, frame, hinge_u = (lambda u: ground_h(n_of(u))), K.facade_frame(A_W, B_W), road.u1 - 0.40
    yb = -0.47
    rest_u = hinge_u - 6.40
    by = 0.95
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    with K.at(m, frame):
        if far:
            BY.heras(m, 0.22, rest_u - 0.12, -0.28, gnd, lod=lod)
            BY.heras(m, hinge_u + 0.30, 9.55, -0.28, gnd, lod=lod)
        # hinge housing
        g = gnd(hinge_u)
        m.box((hinge_u - 0.17, -0.38, g), (hinge_u + 0.17, -0.06, by - 0.10), "Paint_Enclosure_Grey", bevel=0.01)
        m.box((hinge_u - 0.19, -0.40, by - 0.10), (hinge_u + 0.19, -0.04, by - 0.07), "Paint_Enclosure_Grey",
              bevel=0.008)
        m.box((hinge_u - 0.22, -0.42, g), (hinge_u + 0.22, -0.02, g + 0.02), "Steel_Painted")
        m.box((hinge_u - 0.12, -0.385, g + 0.25), (hinge_u + 0.12, -0.375, by - 0.25), "Paint_Enclosure_Grey")
        m.cyl((hinge_u, -0.36, by), (hinge_u, yb - 0.06, by), 0.07, "Steel_Painted", segs=10)
        # boom: 0.5 m bands from the tip, red at the tip
        tip = hinge_u - 7.0 + 0.6
        u = tip
        i = 0
        while u < hinge_u + 0.05:
            ub = min(u + 0.5, hinge_u + 0.05)
            m.box((u, yb - 0.03, by - 0.05), (ub, yb + 0.03, by + 0.05), "Plastic_Red" if i % 2 == 0 else
                  "Plastic_White", bevel=0.006 if ub - u > 0.05 else 0.0)
            u = ub
            i += 1
        m.box((tip - 0.02, yb - 0.035, by - 0.055), (tip, yb + 0.035, by + 0.055), "Plastic_Dark")
        # tail and counterweight
        m.box((hinge_u + 0.05, yb - 0.025, by - 0.04), (hinge_u + 0.42, yb + 0.025, by + 0.04), "Steel_Painted")
        m.box((hinge_u + 0.22, yb - 0.07, by - 0.16), (hinge_u + 0.52, yb + 0.07, by + 0.10), "Steel_Painted",
              bevel=0.01)
        # rest post with fork
        g = gnd(rest_u)
        m.box((rest_u - 0.05, yb - 0.05, g), (rest_u + 0.05, yb + 0.05, by - 0.055), "Paint_Enclosure_Grey",
              bevel=0.006)
        m.box((rest_u - 0.13, yb - 0.13, g), (rest_u + 0.13, yb + 0.13, g + 0.012), "Steel_Painted")
        for s in (-1, 1):
            m.box((rest_u - 0.05, yb + s * 0.035 - 0.006, by - 0.06), (rest_u + 0.05, yb + s * 0.035 + 0.006,
                                                                         by + 0.07), "Paint_Enclosure_Grey")
        m.box((rest_u - 0.06, yb - 0.06, by - 0.07), (rest_u + 0.06, yb + 0.06, by - 0.055), "Plastic_Dark")
        # guard-rail panels (vertical bars), standing on feet on the road and the footway
        yp = -0.28
        span = (hinge_u - 0.30) - (rest_u + 0.15)
        pw = span / 3 - 0.06
        for k in range(3):
            pa = rest_u + 0.15 + k * (pw + 0.06)
            pb = pa + pw
            gl = max(gnd(pa), gnd(pb))
            z0, z1 = gl + 0.10, by - 0.10
            for uu in (pa, pb - 0.035):
                m.box((uu, yp - 0.0175, z0 - 0.04), (uu + 0.035, yp + 0.0175, z1), "Galvanised", bevel=0.004)
                gf = gnd(uu)
                m.box((uu - 0.03, yp - 0.30, gf), (uu + 0.065, yp + 0.30, gf + 0.045), "Plastic_Dark", bevel=0.006)
                m.box((uu - 0.005, yp - 0.02, gf + 0.045), (uu + 0.04, yp + 0.02, z0 - 0.04), "Galvanised")
            m.box((pa + 0.035, yp - 0.015, z1 - 0.035), (pb - 0.035, yp + 0.015, z1), "Galvanised", bevel=0.003)
            m.box((pa + 0.035, yp - 0.015, z0), (pb - 0.035, yp + 0.015, z0 + 0.035), "Galvanised", bevel=0.003)
            nb = int((pw - 0.07) // 0.125)
            if lod:
                # one bar spacing per UV unit, the bars on the integers (the posts at 0 and nb + 1)
                m.card(pa + 0.035, pb - 0.035, z0 + 0.035, z1 - 0.035, yp, "Galvanised_Bars", (pw - 0.07) / (nb + 1),
                       1.0, ov=z0 - 0.5)
            for j in range(1, nb + 1) if not lod else ():
                uu = pa + 0.035 + j * (pw - 0.07) / (nb + 1)
                m.cyl((uu, yp, z0 + 0.035), (uu, yp, z1 - 0.035), 0.009, "Galvanised", segs=6)
            # clip joining this panel to the next
            if k < 2:
                m.box((pb - 0.01, yp - 0.025, z1 - 0.12), (pb + 0.07, yp + 0.025, z1 - 0.08), "Plastic_Dark")
        # road-closed sign on the middle panel, facing the street (no authority's name)
        su = rest_u + 0.15 + 1.5 * (pw + 0.06) - 0.03
        gl = max(gnd(su - 0.5), gnd(su + 0.5))
        zs0, zs1 = gl + 0.30, gl + 0.76
        ys = yp - 0.04
        m.box((su - 0.45, ys - 0.012, zs0), (su + 0.45, ys, zs1), "Plastic_White", bevel=0.003)
        b = 0.035
        for (a0, a1, c0, c1) in ((su - 0.43, su + 0.43, zs1 - 0.02 - b, zs1 - 0.02), (su - 0.43, su + 0.43, zs0 + 0.02,
                                  zs0 + 0.02 + b), (su - 0.43, su - 0.43 + b, zs0 + 0.02, zs1 - 0.02),
                                 (su + 0.43 - b, su + 0.43, zs0 + 0.02, zs1 - 0.02)):
            m.box((a0, ys - 0.014, c0), (a1, ys - 0.012, c1), "Plastic_Red")
        tf = Matrix(((1, 0, 0, su), (0, 0, -1, ys - 0.012), (0, 1, 0, (zs0 + zs1) / 2), (0, 0, 0, 1)))
        SH.text(m, "ROAD\nCLOSED", 0.15, "Plastic_Dark", depth=0.002, at=tf, width=0.66, resolution=2)
        for zc in (zs0 + 0.06, zs1 - 0.06):
            m.box((su - 0.40, yp - 0.04, zc - 0.012), (su - 0.36, yp + 0.02, zc + 0.012), "Plastic_Dark")
            m.box((su + 0.36, yp - 0.04, zc - 0.012), (su + 0.40, yp + 0.02, zc + 0.012), "Plastic_Dark")
    m.pop()
    return m, hinge_u, rest_u

# ---------------------------------------------------------------- ivy and scrub

def clump(m, c, rx, ry, rz, slot, rng, nu=8, nv=4, flat=0.45, amp=0.28):
    """A leaf mass: a lumpy ellipsoid (nu around, nv bands), its underside flattened where it sits."""
    seed = rng.random() * 100.0
    rings = []
    for j in range(1, nv):
        th = math.pi * j / nv
        ring_ = []
        for k in range(nu):
            ph = 2 * math.pi * (k + 0.5 * (j % 2)) / nu
            d = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
            f = 1.0 + amp * NOISE.noise(d * 1.7 + Vector((seed, 0.0, 0.0)))
            p = Vector((c[0] + rx * d.x * f, c[1] + ry * d.y * f, c[2] + rz * d.z * f))
            p.z = max(p.z, c[2] - rz * flat)
            ring_.append(m._vert(p, True))
        rings.append(ring_)
    top = m._vert((c[0], c[1], c[2] + rz * (1.0 + 0.15 * rng.random())), True)
    bot = m._vert((c[0], c[1], c[2] - rz * flat), True)
    centre = m.stack[-1] @ Vector(c)

    def face(vs):
        f = m.bm.faces.new(vs)
        f.material_index = m.slot(slot)
        f.normal_update()
        if (f.calc_center_median() - centre).dot(f.normal) < 0:
            f.normal_flip()
    for k in range(nu):
        k2 = (k + 1) % nu
        face((top, rings[0][k], rings[0][k2]))
        face((bot, rings[-1][k2], rings[-1][k]))
        for j in range(len(rings) - 1):
            face((rings[j][k], rings[j + 1][k], rings[j + 1][k2], rings[j][k2]))
    m.parts += 1


def build_scrub(piv):
    m = K.new_model("SM_L1_Viaduct_Scrub", role="L1 B15 grass, bramble and scrub on the embankment top")
    rng = random.Random(3418)
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    with K.at(m, K.facade_frame(A_W, B_W)):
        u = 0.5
        while u < FLEN - 0.5:
            dense = 36.0 < u < 104.0
            for row, (y0, y1, h0) in enumerate(((0.45, 1.0, 6.50), (1.1, 1.9, 6.70), (2.0, 2.6, 6.86))):
                if not dense and row > 0 and rng.random() < 0.6:
                    continue
                y = y0 + rng.random() * (y1 - y0)
                sx = 0.35 + rng.random() * 0.45
                clump(m, (u + rng.random() * 0.3, y, h0 + rng.random() * 0.08), sx, 0.3 + rng.random() * 0.3,
                      0.18 + rng.random() * (0.30 if dense else 0.18), AUTUMN if rng.random() < 0.10 else GREEN,
                      rng, nu=7, nv=3, flat=0.5, amp=0.25)
            u += (0.55 if dense else 1.6) + rng.random() * (0.35 if dense else 1.4)
        for u in (41.0, 47.0, 52.5, 58.5, 64.0, 69.0, 77.5, 86.0, 93.5, 99.0):
            clump(m, (u + rng.random(), 1.3 + rng.random() * 0.8, 7.0), 0.8 + rng.random() * 0.5, 0.7, 0.55,
                  AUTUMN if rng.random() < 0.35 else GREEN, rng, nu=8, nv=4, amp=0.3)
    m.pop()
    return m

# ---------------------------------------------------------------- review set (never exported)

def review_set(scene, mats, road):
    """Stand-ins for what others own, so the wall does not float: Quay Road, pavement, bays, quay walkway and wall,
    the canal, the cottages B13 and B14, the warehouse B17, the van V01, the railing posts to the pier, a ballast
    strip and the terrace beyond the canal arch."""
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    s = K.new_model("SET_Ground", kind="architecture")
    X0 = -14.0
    SH.plate(s, [(X0, -11.2), (xw(-11.2), -11.2), (xw(-3.6), -3.6), (X0, -3.6)], -0.4, -0.12, "Asphalt")
    SH.plate(s, [(X0, -13.4), (xw(-13.4), -13.4), (xw(-11.2), -11.2), (X0, -11.2)], -0.4, -0.12, "Asphalt")
    SH.plate(s, [(X0, -3.6), (xw(-3.6), -3.6), (xw(12.0), 12.0), (X0, 12.0)], -0.4, 0.0, "Stone_Flag")
    SH.plate(s, [(X0, -15.6), (xw(-15.6), -15.6), (xw(-13.4), -13.4), (X0, -13.4)], -2.4, 0.0, "Stone_Flag",
             side="Stone_Quay")
    s.box((X0, -3.75, -0.12), (xw(-3.6), -3.6, 0.0), "Granite_Kerb")
    s.box((X0, -13.55, -0.12), (xw(-13.5), -13.4, 0.0), "Granite_Kerb")
    SH.plate(s, [(X0, -60.0), (60.0, -60.0), (60.0, -15.6), (X0, -15.6)], -2.8, -2.2, "Water_Canal")
    SH.plate(s, [(5.0, -27.0), (12.82, -27.0), (10.22, -40.0), (5.0, -40.0)], -2.2, 8.5, BRICK)
    SH.plate(s, [(12.8, -0.6), (18.1, -0.6), (19.1, 4.4), (12.8, 4.4)], 0.0, 5.3, "Render_White")
    SH.plate(s, [(12.8, 4.4), (19.1, 4.4), (20.52, 11.5), (12.8, 11.5)], 0.0, 7.8, BRICK)
    s.box((12.9, -0.4, 5.3), (18.0, 2.0, 6.9), "Slate_Roof")
    s.box((40.0, -40.0, -2.2), (46.0, -15.0, 9.0), BRICK)
    s.box((24.0, -27.0, -2.4), (40.0, -24.6, -0.6), "Stone_Quay")
    s.box((24.0, -17.6, -2.4), (40.0, -15.0, -0.6), "Stone_Quay")
    s.box((9.5, -5.64, -0.12), (14.5, -3.67, 1.85), "SET_Prop", bevel=0.08)
    for x in (8.4, 10.65, 12.9, 15.0):
        s.cyl((x, -15.4, 0.0), (x, -15.4, 1.05), 0.05, "Cast_Iron_Black", segs=8)
    for h in (0.55, 1.0):
        s.cyl((6.0, -15.4, h), (15.05, -15.4, h), 0.025, "Cast_Iron_Black", segs=6)
    with K.at(s, K.facade_frame(A_W, B_W)):
        s.box((0.0, 2.1, FILL_Z), (FLEN, 6.7, 7.05), "SET_Dark")
        for y in (2.9, 4.3, 4.6, 6.0):
            s.box((0.0, y, 7.05), (FLEN, y + 0.07, 7.2), "Galvanised")
    K.realize(s, coll, mats)
    return coll


def concept_camera(scene, cam_json, res_x):
    """The concept image's camera (docs/level/L1_block.json camera, as Batch20_L1_Kit/build.py) in Blender."""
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


def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def save_px(px, out):
    img = bpy.data.images.new("tmp_px", px.shape[1], px.shape[0], alpha=False)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = out
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return out


def crop_ref(src, crop, out, step=1):
    x, y, w, h = crop
    px = _pixels(src)
    H = px.shape[0]
    return save_px(px[H - (y + h):H - y, x:x + w, :][::step, ::step].copy(), out)


def side_by_side(left, right, out):
    import numpy as np
    a, b = _pixels(left), _pixels(right)
    h = max(a.shape[0], b.shape[0])
    canvas = np.ones((h, a.shape[1] + b.shape[1] + 8, 4), dtype=np.float32)
    canvas[h - a.shape[0]:, :a.shape[1]] = a
    canvas[h - b.shape[0]:, a.shape[1] + 8:] = b
    return save_px(canvas, out)


def render_crop(scene, cam_json, crop, path, log):
    concept_camera(scene, cam_json, cam_json["width"])
    x, y, w, h = crop
    W, H = cam_json["width"], cam_json["height"]
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x / W, (x + w) / W
    scene.render.border_min_y, scene.render.border_max_y = 1 - (y + h) / H, 1 - y / H
    st = R.render(scene, path, log)
    scene.render.use_border = False
    scene.render.use_crop_to_border = False
    return st


def lighting(scene, key, mats, lamps):
    for o in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)
    b = mats["Emit_Tunnel_Warm"].node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = MAT.hex_lin(TUNNEL_ON[0])
    if key == "day":
        R.world(scene, "#B4B8BE", 1.6)
        sun = R.light(scene, scene.collection, "Sun", "SUN", (0, 0, 30), power=0.9, colour="#F2E8DE", angle=25)
        sun.rotation_euler = (math.radians(62), 0.0, math.radians(-110))
        scene.view_settings.exposure = 0.3
        b.inputs["Emission Strength"].default_value = TUNNEL_ON[1] * 0.6     # the image shows them lit by day
        power = 25.0
    else:
        R.world(scene, "#1A2233", 0.12)
        scene.view_settings.exposure = 2.6
        b.inputs["Emission Strength"].default_value = TUNNEL_ON[1]
        power = 45.0
    for i, p in enumerate(lamps):
        R.light(scene, scene.collection, f"Tunnel{i}", "POINT", p, power=power, colour=TUNNEL_ON[0], radius=0.15)


EYES = {
    "eye_quay_road": ((11.0, 1.65, -7.6), (20.0, 2.3, -6.1)),
    "eye_van": ((12.6, 1.65, -6.5), (17.6, 5.4, -4.6)),
    "eye_quay_end": ((9.0, 1.65, -14.8), (16.0, 2.2, -14.4)),
}

def types_ns(**kw):
    import types
    return types.SimpleNamespace(**kw)


def soften(obj):
    """Leaf masses read as soft lumps, not cut stone: every edge smooth, the weighted custom normals that
    export.finish applies (it keeps edges above 40 degrees sharp) cleared back to smooth vertex normals."""
    me = obj.data
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    if "sharp_edge" in me.attributes:
        me.attributes.remove(me.attributes["sharp_edge"])
    if "sharp_face" in me.attributes:
        me.attributes.remove(me.attributes["sharp_face"])
    me.shade_smooth()
    me.update()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 32
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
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
    for name, spec in NEW_CLASSES.items():
        mats[name] = MAT.build(name, spec)
        MAT._l1_detail(mats[name], name, spec)
    with open(BLOCK, encoding="utf-8") as fh:
        data = json.load(fh)
    ops = {o["id"]: o for o in data["openings"]}
    props = {p["id"]: p for p in data["props"]}
    road, canal = Arch(ops["O57"], -0.30), Arch(ops["O59"], -3.0)
    log(f"road arch r {road.r:.3f} hc {road.hc:.3f} u {road.u0:.2f}-{road.u1:.2f}; canal r {canal.r:.3f} "
        f"hc {canal.hc:.3f} u {canal.u0:.2f}-{canal.u1:.2f}")
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    models, inst, metrics = [], [], {}

    piv_wall = (22.72, 0.0)
    wall = build_wall(road, canal, piv_wall)
    models.append((wall, piv_wall))
    inst.append({"model": wall.name, "id": "B15", "ids": ["B15", "X05", "X08 (the pier's wall)", "O57 (ring)",
                                                          "O59 (ring and barrel)"],
                 "position": [piv_wall[0], 0.0, piv_wall[1]], "yaw": 0.0, "scale": 1.0, "solid": True,
                 "note": "pivot: B15 footprint centroid on level y 0; the mass reaches down to y -6.0 under the "
                         "water and the ground; the road barrel runs right through (no end wall)"})
    inst.append({"model": "SM_L1_Viaduct_Ivy", "id": "B15", "position": [piv_wall[0], 0.0, piv_wall[1]], "yaw": 0.0,
                 "scale": 1.0, "solid": False, "keep": True,
                 "note": "finished ivy and bramble cover of leaf cards on the Batch35 slots Foliage_Card_Green and "
                         "Foliage_Card_Autumn, with Bark stems and the Ivy_Shade under-layer: not a stand-in mass, "
                         "place as is (no library swap); no collision"})
    scrub = build_scrub(piv_wall)
    models.append((scrub, piv_wall))
    inst.append({"model": scrub.name, "id": "B15", "position": [piv_wall[0], 0.0, piv_wall[1]], "yaw": 0.0,
                 "scale": 1.0, "solid": False, "note": "foliage stand-in masses (library swap), no collision"})
    piv_up = (21.5, -6.1)
    up = build_underpass(road, piv_up)
    models.append((up, piv_up))
    inst.append({"model": up.name, "id": "G17", "position": [piv_up[0], 0.0, piv_up[1]], "yaw": 0.0, "scale": 1.0,
                 "solid": False, "note": "behind the barrier: never walked; floor top -0.12, footway 0.0; runs "
                                         "from the west face to the east face"})
    V = __import__("types").SimpleNamespace(**globals())
    piv_by = (37.0, -6.1)
    by_m = BY.build_beyond(V, road, piv_by)
    models.append((by_m, piv_by))
    inst.append({"model": by_m.name, "id": "K14", "position": [piv_by[0], 0.0, piv_by[1]], "yaw": 0.0,
                 "scale": 1.0, "solid": False,
                 "lit": ["Emit_Window_Warm (two windows)"],
                 "note": "replaces K14's dead end: the road beyond the far mouth, yard walls, cross street and two "
                         "house fronts; beyond the far barrier, never walked"})
    piv_bf = (FAR_FRAME[0][0], -6.1)
    barf, _, _ = build_barrier(road, piv_bf, far=True)
    models.append((barf, piv_bf))
    for lod in (1, 2):
        models.append((build_barrier(road, piv_bf, far=True, lod=lod)[0], piv_bf))
    inst.append({"model": barf.name, "id": "K14", "position": [piv_bf[0], 0.0, piv_bf[1]], "yaw": 0.0,
                 "scale": 1.0, "solid": True,
                 "note": "boom barrier, guard-rail panels and mesh fence panels across the far mouth (x 27.9 to "
                         "28.2); out of reach behind X04"})
    lamp = BY.build_lamp()
    models.append((lamp, (BY.LAMP_POS[0], BY.LAMP_POS[1])))
    inst.append({"model": lamp.name, "id": "K14", "position": [BY.LAMP_POS[0], 0.0, BY.LAMP_POS[1]], "yaw": 0.0,
                 "scale": 1.0, "solid": False, "lit": ["Emit_Lamp_Warm (the bowl)"],
                 "note": "street lamp of the cross street beyond the underpass; arm over the carriageway (west)"})
    d = (Vector(B_W) - Vector(A_W)) / FLEN
    nin = Vector((-d.y, d.x))
    uc = (road.u0 + road.u1) / 2
    bp = Vector(A_W) + d * uc - nin * 0.30
    piv_bar = (round(bp.x, 3), round(bp.y, 3))
    bar, hinge_u, rest_u = build_barrier(road, piv_bar)
    models.append((bar, piv_bar))
    for lod in (1, 2):
        models.append((build_barrier(road, piv_bar, lod=lod)[0], piv_bar))
    inst.append({"model": bar.name, "id": "X04", "position": [piv_bar[0], 0.0, piv_bar[1]], "yaw": 0.0,
                 "scale": 1.0, "solid": True,
                 "note": "authored on the barrier line (0.2 to 0.5 m in front of the portal, parallel to the face); "
                         "boom axis 0.95, hinge post south, rest post north"})
    lamps, lights = [], []
    tl, tl_pos = None, []
    tunnel_lights = [("P73", props["P73"]), ("P74", props["P74"]),
                     ("G17", {"pos": [25.5, 3.6, -3.5], "note": "third bulkhead, no inventory id"})]
    for pid, pr in tunnel_lights:
        m_l, p, outv = build_tunnel_light(road, 0.0, pr["pos"][1])
        if tl is None:
            tl = m_l
            models.append((tl, None))
        lp = p + outv * 0.28
        pos = [pr["pos"][0], round(p.z, 3), round(p.y, 3)]
        tl_pos.append(pos)
        inst.append({"model": tl.name, "id": pid, "position": pos, "yaw": 0.0, "scale": 1.0, "solid": False,
                     "lit": ["Emit_Tunnel_Warm"],
                     "note": f"on the vault's north haunch at y {pr['pos'][1]}; JSON z {pr['pos'][2]} lies "
                             f"{abs(pr['pos'][2] - p.y):.2f} m inside the masonry, moved onto the vault surface"})
        lw = (pr["pos"][0], lp.y, lp.z)
        lamps.append(lw)
        lights.append({"id": pid, "position": [round(lw[0], 3), round(lw[2], 3), round(lw[1], 3)],
                       "type": "point", "colour": TUNNEL_ON[0], "range": 9.0, "note": "0.28 m below the diffuser"})
    hx, hz = BY.LAMP_HEAD
    lw = (BY.LAMP_POS[0] + hx, BY.LAMP_POS[1], hz - 0.08)
    lamps.append(lw)
    lights.append({"id": "K14", "position": [round(lw[0], 3), round(lw[2], 3), round(lw[1], 3)], "type": "point",
                   "colour": "#FFD9A0", "range": 12.0, "note": "SM_L1_Viaduct_StreetLamp, below its hood"})

    total = 0
    for m, piv in models:
        obj = K.realize(m, coll, mats)
        if m.name == "SM_L1_Viaduct_Scrub":
            soften(obj)
        fbx = E.export_fbx(m, export_dir)
        met = E.metrics(m, fbx, REPO)
        metrics[m.name] = met
        n_inst = 3 if piv is None else 1
        total += met["triangles"] * n_inst
        log(f"{m.name}: {met['triangles']} tris of {met['budget']} (x{n_inst}), slots {met['material_slots']}, "
            f"open edges {met['open_edges']}, degenerate {met['degenerate_faces']}, size {met['bounds_unity']['size']}")
        if piv is not None:
            obj.location = (piv[0], piv[1], 0.0)
    tl.obj.location = (tl_pos[0][0], tl_pos[0][2], tl_pos[0][1])
    for p in tl_pos[1:]:
        dup = tl.obj.copy()
        coll.objects.link(dup)
        dup.location = (p[0], p[2], p[1])
    # the ivy: leaf cards meshed with Batch35's code, exported as it builds them
    IV.materials_for(mats)
    P = dict(TOP_Z=TOP_Z, COPING_Z=COPING_Z, STRING_Z=STRING_Z, STRING_H=STRING_H, PIL_PROUD=PIL_PROUD,
             PARAPET_T=PARAPET_T, FILL_Z=FILL_Z, arches=[road, canal], n_of=n_of,
             ground=lambda u: ground_h(n_of(u)), u_range=(0.3, FLEN - 0.3),
             piers=[(a, b) for a, b in PILASTERS_W
                    if not any(x - 0.2 < b and a < y + 0.2 for x, y in ((road.u0, road.u1), (canal.u0, canal.u1)))],
             curtains=[(75.0, 4.5, 2.2), (58.0, 5.0, 1.4), (42.0, 6.0, 1.0), (92.0, 4.0, 1.6), (106.0, 5.0, 1.0),
                       (24.0, 6.0, 0.8)])
    Mf = Matrix.Translation((-piv_wall[0], -piv_wall[1], 0.0)) @ K.facade_frame(A_W, B_W)
    ivy_ob, ist = IV.build(P, Mf, piv_wall, coll, mats)
    ivy_m = types_ns(name="SM_L1_Viaduct_Ivy", obj=ivy_ob)
    fbx = E.export_fbx(ivy_m, export_dir)
    ivy_ob.location = (piv_wall[0], piv_wall[1], 0.0)
    metrics["SM_L1_Viaduct_Ivy"] = dict(ist, fbx=os.path.relpath(fbx, REPO).replace("\\", "/"),
                                        material_slots=IV.SLOTS)
    total += ist["triangles"]
    log(f"SM_L1_Viaduct_Ivy: {ist}")
    log(f"total triangles in the zone {total}")
    placement = {"batch": BATCH, "units": "metres, level (Unity) axes: x east, y up, z north; yaw about +y",
                 "instances": inst, "lights": lights,
                 "new_slots": {k: {"albedo": v["albedo"], "metallic": v["metallic"], "smoothness": v["smooth"],
                                   "unity": v["unity"]} for k, v in NEW_CLASSES.items()}}
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(placement, fh, indent=2)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump({"total_triangles": total, "models": metrics}, fh, indent=2)
    if no_render:
        log("done (no render)")
        return
    review_set(scene, mats, road)
    R.setup_cycles(scene, samples=samples, res=(1280, 720))
    cam_json = data["camera"]
    ref = crop_ref(REF, ZONE_CROP, os.path.join(out, "ref_concept_east.png"))
    refd = crop_ref(REF_D, (1250, 380, 1438, 700), os.path.join(out, "ref_viewD.png"), step=2)
    for key in ("day", "night"):
        if only and key != only:
            continue
        lighting(scene, key, mats, lamps)
        p = os.path.join(out, f"concept_crop_{key}.png")
        render_crop(scene, cam_json, ZONE_CROP, p, log)
        side_by_side(p, ref, os.path.join(out, f"sbs_concept_{key}.png"))
        for name, (eye, tgt) in EYES.items():
            if key == "night" and name == "eye_van":
                continue
            R.camera(scene, "EyeCam", (eye[0], eye[2], eye[1]), (tgt[0], tgt[2], tgt[1]), fov=R.PLAYER_FOV)
            scene.render.resolution_x, scene.render.resolution_y = 1280, 720
            pe = os.path.join(out, f"{name}_{key}.png")
            R.render(scene, pe, log)
            if name == "eye_quay_end":
                side_by_side(pe, refd, os.path.join(out, f"sbs_{name}_{key}_viewD.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, BATCH + ".blend"))
    log("done")


if __name__ == "__main__":
    main()