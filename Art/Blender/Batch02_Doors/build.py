"""Batch 02, doors (L1). Every door of the level except the front door (batch 01) as a door system: three leaf types,
three frame types, four ironmongery sets and the access devices that sit on or beside a door, combined per door the
way a door schedule combines them. Data from JewellerBuilder (openings, BuildDoor, LockTable), LightingPass
(BuildFrames stops), SecurityPass (ZoneTable contacts, MaglockTable, KeypadCentre) and GDD 8, 13.3, 13.4.

    blender.exe --background --factory-startup --python Art/Blender/Batch02_Doors/build.py -- --round 1
    options: --no-render (geometry, FBX, metrics, swing check), --only <model name>, --sets-only, --types-only

Door-local frame (every leaf, frame and set is authored in it): origin on the builder's hinge axis (the Door root) at
floor level; x along the closed leaf from the hinge; y through the leaf, +y the face LightingPass puts the stops on
(so the leaf opens towards -y); z up. Blender x, y, z = Unity local x, z, y. A door along X has yaw 0, a door along Z
(JewellerBuilder rotation Euler(0, -90, 0)) yaw -90.
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as X          # noqa: E402
from drylib import geo                  # noqa: E402
from drylib import level_l1 as L1       # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
from drylib import review as RV         # noqa: E402

BATCH = "Batch02_Doors"
WV, SS, SP, SW, GL, PD, PW, PG = ("Wood_Veneer", "Stainless_Brushed", "Steel_Painted", "Steel_Painted_Worn",
                                  "Glass_Laminated", "Plastic_Dark", "Plastic_White", "Plastic_Green")
SPS, SB, GV = "Steel_Painted_Secure", "Sign_Blue", "Galvanised"

# JewellerBuilder.BuildDoor: opening 1.1 x 2.1, leaf 1.06 x 2.06 x 0.05 centred on the hinge axis, 20 mm from each jamb.
LW, LZ0, LZ1, H = 1.06, 0.01, 2.07, 0.025
HB = 0.0235                       # leaf body face; plates and straps make up the last 1.5 mm to the slab face
BOLT = 0.0075                      # latch tongue, deadbolt and hook bolts: reach from the leaf edge (refit)
XL, ZL, ZC = 1.0, 1.0, 0.928      # lever spindle: 60 mm backset, 1.0 m; euro cylinder 72 mm below (EN 12209 sashlock)
# Refit of 26-11-2026: the Door root sits L1.HINGE_ROOT_OFFSET into the opening (axis 30 mm from the hinge jamb, latch
# gap 10 mm). Everything fixed to the wall is authored that much further from the root; the leaf, the sets on it, the
# floor spring and the top pivot keep their place about the axis.
OFF = L1.HINGE_ROOT_OFFSET
JAMB_H, JAMB_L = -0.02 - OFF, 1.08 - OFF   # the builder's reveal faces in door-local x
JH, JL, HEAD = JAMB_H + 0.0005, JAMB_L - 0.0005, 2.09   # lining faces: 0.5 mm proud of the reveal; head soffit
STOP_IN, STOP_OUT = 0.025, 0.055       # LightingPass stops: against the +y face, 30 mm deep
READER_X, READER_Z = 1.156 - OFF, 1.0  # card readers: on the wall beside the latch architrave, centre 1.0 m
READER_B_X = {k: v - OFF for k, v in {"Steel": 1.1745, "Security": 1.1795, "Timber": 1.1745}.items()}   # 86 mm, 7 mm off


class DModel(geo.Model):
    """geo.Model that also keeps every part's axis-aligned box (model frame) for the swing check."""

    def __init__(self, *a, tag="hardware", **k):
        super().__init__(*a, **k)
        self.boxes = []
        self.tag = tag

    def _keep(self, pts, slot):
        ps = [self.stack[-1] @ Vector(p) for p in pts]
        mn = Vector((min(p.x for p in ps), min(p.y for p in ps), min(p.z for p in ps)))
        mx = Vector((max(p.x for p in ps), max(p.y for p in ps), max(p.z for p in ps)))
        self.boxes.append((mn, mx, slot))

    def box(self, mn, mx, slot, **kw):
        made = super().box(mn, mx, slot, **kw)
        self._keep([(x, y, z) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])], slot)
        return made

    def cyl(self, p0, p1, r, slot, **kw):
        super().cyl(p0, p1, r, slot, **kw)
        a = (Vector(p1) - Vector(p0)).normalized()
        e = [r * math.sqrt(max(0.0, 1 - a[i] ** 2)) for i in range(3)]
        pts = []
        for p in (p0, p1):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        pts.append((p[0] + sx * e[0], p[1] + sy * e[1], p[2] + sz * e[2]))
        self._keep(pts, slot)


def add_text(m, text, size, x, z, y_face, depth, slot, width=None, resolution=6):
    """Raised lettering (Blender's built-in font, extruded): a solid on the plane y = y_face, facing +y."""
    cu = bpy.data.curves.new("txt_" + text, "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = depth / 2
    cu.resolution_u = resolution      # 4: the O is a 16-gon (round 2; 2 read as an octagon at 1 m)
    cu.fill_mode = "BOTH"
    ob = bpy.data.objects.new("txt_" + text, cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    mesh = ev.to_mesh()
    xs = [v.co.x for v in mesh.vertices]
    scale = 1.0
    if width is not None and xs and (max(xs) - min(xs)) > width:
        scale = width / (max(xs) - min(xs))
    mat = m.slot(slot)
    vmap = []
    for v in mesh.vertices:
        # Seen from +y, +x runs to the viewer's left: mirror the font's x so the text reads, and reverse each face.
        p = Vector((x - v.co.x * scale, y_face + depth / 2 + v.co.z, z + v.co.y * scale))
        vmap.append(m.bm.verts.new(m.stack[-1] @ p))
    for poly in mesh.polygons:
        try:
            f = m.bm.faces.new([vmap[i] for i in reversed(poly.vertices)])
            f.material_index = mat
            f.normal_update()
        except ValueError:
            pass
    bmesh.ops.remove_doubles(m.bm, verts=vmap, dist=6e-5)
    live = [v for v in vmap if v.is_valid]
    edges = list({e for v in live for e in v.link_edges})
    bmesh.ops.dissolve_degenerate(m.bm, edges=edges, dist=6e-5)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(cu)
    m.parts += 1


# ---------------------------------------------------------------- leaves (under the Door's Pivot)

LEAF_FOOT = ((0.0, -H, LZ0), (LW, H, LZ1))
LEAF_BUILDER = "JewellerBuilder.BuildDoor: Flap leaf 1.06 x 2.06 x 0.05, centre (0.53, 1.04, 0) from the hinge root"


def pivot_straps(m):
    """Centre-hung pivot set on the builder's hinge axis (the only hanging whose axis lies at mid-thickness of the leaf
    edge): bottom strap on the floor spring's spindle, top strap on the top pivot pin, both let into the leaf."""
    for s in (-1, 1):
        y0, y1 = sorted((s * HB, s * H))
        m.box((0.0, y0, 0.014), (0.12, y1, 0.075), SS, bevel=0.0005)
        m.box((0.0, y0, 2.005), (0.12, y1, 2.066), SS, bevel=0.0005)
    m.box((0.0, -H, LZ0), (0.12, H, 0.014), SS)
    m.box((0.0, -H, 2.066), (0.12, H, LZ1), SS)


def kick_plates(m, top):
    for s in (-1, 1):
        y0, y1 = sorted((s * HB, s * H))
        m.box((0.13, y0, 0.014), (1.03, y1, top), SS, bevel=0.0005)


def leaf_veneer():
    m = DModel("SM_Door_Leaf_Veneer_A", kind="prop", footprint=LEAF_FOOT, builder=LEAF_BUILDER, tag="leaf",
               role="Front-of-house leaf: 50 mm flush door, crown-cut veneer both faces with hardwood lippings, "
                    "stainless kick plates both faces, centre-hung pivot straps")
    m.box((0.0, -HB, 0.014), (LW, HB, 2.066), WV, bevel=0.002)
    pivot_straps(m)
    kick_plates(m, 0.25)
    m.front = Vector((0, -1, 0))
    m.sides = [("stopface", Vector((0, 1, 0)))]
    m.close_target_z = 1.05
    return m


def leaf_steel():
    m = DModel("SM_Door_Leaf_Steel_A", kind="prop", footprint=LEAF_FOOT, builder=LEAF_BUILDER, tag="leaf",
               role="Back-of-house leaf: 50 mm pressed-steel flush door (two skins on a stiffened core, closing "
                    "channels top and bottom), worn paint, tall stainless kick plates both faces, pivot straps")
    m.box((0.0, -HB, 0.02), (LW, HB, 2.06), SW, bevel=0.002)
    # Closing channels: the top and bottom edges of a pressed-steel leaf are folded channels let in 6 mm.
    m.box((0.003, -HB + 0.0015, 0.014), (LW - 0.003, HB - 0.0015, 0.02), SW)
    m.box((0.003, -HB + 0.0015, 2.06), (LW - 0.003, HB - 0.0015, 2.066), SW)
    pivot_straps(m)
    kick_plates(m, 0.30)
    m.front = Vector((0, -1, 0))
    m.sides = [("stopface", Vector((0, 1, 0)))]
    m.close_target_z = 1.05
    return m


def leaf_security():
    m = DModel("SM_Door_Leaf_Security_A", kind="prop", footprint=LEAF_FOOT, builder=LEAF_BUILDER, tag="leaf",
               role="Security leaf: 50 mm steel door sheeted both faces with 3.5 mm galvanised steel plate stepped 15 mm "
                    "in from every edge (1 mm chamfer), one-way security screws at 250 mm, edges painted at the light end "
                    "of 3.2 (#5A5F66), centre-hung pivot straps in the plate's corner cut-outs")
    m.box((0.0, -0.0215, 0.014), (LW, 0.0215, 2.066), SPS, bevel=0.0015)
    for s_ in (-1, 1):
        # Plate 15 mm in from every edge, cut round the pivot straps at the hinge corners.
        y0, y1 = sorted((s_ * 0.0215, s_ * H))
        m.box((0.135, y0, 0.029), (LW - 0.015, y1, 2.051), GV, bevel=0.001)
        m.box((0.015, y0, 0.09), (0.135, y1, 1.99), GV, bevel=0.001)
        m.box((0.0, y0, 0.014), (0.12, y1, 0.075), SS, bevel=0.0005)
        m.box((0.0, y0, 2.005), (0.12, y1, 2.066), SS, bevel=0.0005)
    m.box((0.0, -H, LZ0), (0.12, H, 0.014), SS)
    m.box((0.0, -H, 2.066), (0.12, H, LZ1), SS)
    # Reinforcing frame and kick plate on both faces (walk 01-12: from the stairwell the strong room leaf read as a plain
    # grey door): 60 mm painted steel flats 6 mm proud, a stile at each side, a mid rail and a head rail, clear of the
    # ironmongery and the sign; a brushed stainless kick plate 270 mm high.
    for s_ in (-1, 1):
        def flat(x0, z0, x1, z1, slot=SPS, t=0.006):
            y0, y1 = sorted((s_ * H, s_ * (H + t)))
            m.box((x0, y0, z0), (x1, y1, z1), slot, bevel=0.0012, core=False)
        flat(0.135, 0.30, 0.195, 1.95)
        flat(0.85, 0.30, 0.91, 1.95)
        flat(0.195, 1.89, 0.85, 1.95)
        flat(0.195, 1.05, 0.85, 1.11)
        flat(0.15, 0.03, LW - 0.05, 0.30, SS, t=0.0025)
    keep_out = [(0.0, 0.0, 0.13, 0.09), (0.0, 1.99, 0.13, 2.07), (0.93, 0.80, 1.07, 1.43), (0.70, 1.97, 1.0, 2.07),
                (0.49, 1.99, 0.57, 2.07), (0.30, 1.50, 0.76, 1.70), (0.45, 1.42, 0.61, 1.58)]
    pts = []
    for z in [0.06 + i * (1.96 / 8) for i in range(9)]:
        pts += [(0.035, z), (LW - 0.035, z)]
    for x in (0.28, 0.53, 0.78):
        pts += [(x, 0.05), (x, 2.03)]
    for s_ in (-1, 1):
        for x, z in pts:
            if any(a <= x <= c and b <= z <= d for a, b, c, d in keep_out):
                continue
            m.cyl((x, s_ * H, z), (x, s_ * (H + 0.002), z), 0.0055, SS, segs=8, core=False)
    m.front = Vector((0, -1, 0))
    m.sides = [("stopface", Vector((0, 1, 0)))]
    m.close_target_z = 1.05
    m.notes.append("Screw heads stand 2 mm beyond the slab face (render only).")
    return m


# ---------------------------------------------------------------- ironmongery sets (leaf side, under the Pivot)

def rose(m, s, x, z, r=0.026, depth=0.008):
    m.cyl((x, s * H, z), (x, s * (H + depth), z), r, SS, segs=24, core=False)
    m.cyl((x, s * (H + depth), z), (x, s * (H + depth + 0.0015), z), r - 0.003, SS, segs=24, core=False)
    return s * (H + depth + 0.0015)


def lever(m, s, base=None):
    """Return-to-door lever (19 mm bar, 135 mm grip pointing at the hinge), on a rose or on a backplate face."""
    y0 = base if base is not None else rose(m, s, XL, ZL)
    yg = s * (H + 0.0525)
    m.cyl((XL, y0, ZL), (XL, yg + s * 0.0095, ZL), 0.0095, SS, segs=12, core=False)
    m.cyl((XL + 0.008, yg, ZL), (XL - 0.127, yg, ZL), 0.0095, SS, segs=12, core=False)
    m.cyl((XL - 0.127, yg, ZL), (XL - 0.127, s * (H + 0.024), ZL), 0.0085, SS, segs=12, core=False)


def keyway(m, s, y_face, x, z):
    """Euro profile key slot, dark, 0.5 mm proud of the cylinder face."""
    m.cyl((x, y_face, z + 0.003), (x, y_face + s * 0.0005, z + 0.003), 0.0032, PD, segs=10, core=False)
    y0, y1 = sorted((y_face, y_face + s * 0.0005))
    m.box((x - 0.0012, y0, z - 0.009), (x + 0.0012, y1, z + 0.003), PD, core=False)


def euro_cylinder(m, s, base=None, security=False):
    """Euro cylinder of the sashlock: a 52 mm escutcheon, or a 60 mm anti-drill security escutcheon (12 mm, stepped)."""
    if security:
        y0 = base if base is not None else s * H
        m.cyl((XL, y0, ZC), (XL, y0 + s * 0.008, ZC), 0.03, SS, segs=24, core=False)
        m.cyl((XL, y0 + s * 0.008, ZC), (XL, y0 + s * 0.012, ZC), 0.024, SS, segs=24, core=False)
        face = y0 + s * 0.0125
        m.cyl((XL, y0 + s * 0.012, ZC), (XL, face, ZC), 0.0095, SS, segs=16, core=False)
    else:
        y0 = rose(m, s, XL, ZC) if base is None else base
        face = y0 + s * 0.003
        m.cyl((XL, y0, ZC), (XL, face, ZC), 0.0085, SS, segs=16, core=False)
    keyway(m, s, face, XL, ZC)


def thumb_turn(m, s, base=None):
    y0 = rose(m, s, XL, ZC) if base is None else base
    m.cyl((XL, y0, ZC), (XL, y0 + s * 0.006, ZC), 0.009, SS, segs=12, core=False)
    ya, yb = sorted((y0 + s * 0.006, y0 + s * 0.024))
    m.box((XL - 0.006, ya, ZC - 0.022), (XL + 0.006, yb, ZC + 0.022), SS, bevel=0.003, core=False)


def backplate(m, s):
    """Security lever furniture on a 240 x 50 x 8 mm stainless backplate, through-bolted to the other face."""
    y0, y1 = sorted((s * H, s * (H + 0.008)))
    m.box((XL - 0.025, y0, ZC - 0.065), (XL + 0.025, y1, ZL + 0.105), SS, bevel=0.002, core=False)
    return s * (H + 0.008)


def latch_edge(m, bolts):
    """Forend and bolts on the latch edge (x = 1.06), engaging the keeps on the latch jamb across the 20 mm gap."""
    if "multipoint" in bolts:
        m.box((LW, -0.012, 0.15), (LW + 0.003, 0.012, 1.95), SS, core=False)
        for z in (0.35, 1.75):
            m.box((LW + 0.003, -0.006, z - 0.015), (LW + BOLT, 0.006, z + 0.015), SS, bevel=0.001, core=False)
    else:
        m.box((LW, -0.012, ZC - 0.06), (LW + 0.003, 0.012, ZL + 0.06), SS, core=False)
    # Refit: with a 10 mm latch gap the tongue and bolts stand 7.5 mm off the leaf edge, 0.5 mm short of the keeps.
    m.box((LW + 0.003, -0.0085, ZL - 0.011), (LW + BOLT, 0.0085, ZL + 0.011), SS, bevel=0.0008, core=False)
    if "deadbolt" in bolts:
        m.box((LW + 0.003, -0.007, ZC - 0.0125), (LW + BOLT, 0.007, ZC + 0.0125), SS, bevel=0.0008, core=False)


def iron_model(name, role):
    m = DModel(name, kind="prop", footprint=None, tag="hardware",
               builder="render only: hung on the leaf (under the Door's Pivot), door-local frame; see the door schedule",
               role=role)
    m.front = Vector((0, -1, 0))
    m.sides = [("stopface", Vector((0, 1, 0)))]
    m.close_target_z = 1.0
    return m


def iron_passage():
    m = iron_model("SM_Door_Iron_Passage_A", "Passage set: return-to-door levers on roses both faces, latch only "
                                            "(no lock: opens from both sides, by anyone)")
    for s in (-1, 1):
        lever(m, s)
    latch_edge(m, ("latch",))
    return m


def iron_push():
    m = iron_model("SM_Door_Iron_Push_A", "Non-latching set for the back-of-house doors that never lock (staff room, "
                                         "stair, utility): stainless push plate on the push (+y) face, 300 mm D pull "
                                         "handle on the pull (-y) face; the floor spring holds the door shut, so there "
                                         "is no latch and no lever: nothing on it locks")
    y0, y1 = sorted((H, H + 0.0015))
    m.box((0.93, y0, 0.9), (1.03, y1, 1.2), SS, bevel=0.0006, core=False)
    for z in (0.9, 1.2):
        m.cyl((0.985, -H, z), (0.985, -H - 0.003, z), 0.019, SS, segs=20, core=False)
        m.cyl((0.985, -H - 0.003, z), (0.985, -H - 0.065, z), 0.0095, SS, segs=12, core=False)
    m.cyl((0.985, -H - 0.065, 0.87), (0.985, -H - 0.065, 1.23), 0.0125, SS, segs=16, core=False)
    return m


def iron_card():
    m = iron_model("SM_Door_Iron_Card_A", "Card set: electric sashlock (fail-secure, powered through an electrified "
                                         "top pivot) with levers both faces and a key-override euro cylinder on both "
                                         "faces: card or key from either side")
    for s in (-1, 1):
        lever(m, s)
        euro_cylinder(m, s)
    latch_edge(m, ("latch", "deadbolt"))
    return m


def iron_secure():
    m = iron_model("SM_Door_Iron_Secure_A", "Secure set: three-point electric lock, security levers on backplates and "
                                           "anti-drill escutcheons both faces (card or key from either side), maglock "
                                           "armature and alarm-contact magnet on the secure (+y) face, the armature through-bolt "
                                           "caps and a stainless latch-edge guard on the pull (-y) face")
    for s in (-1, 1):
        b = backplate(m, s)
        lever(m, s, base=b)
        euro_cylinder(m, s, base=b, security=True)
    latch_edge(m, ("latch", "deadbolt", "multipoint"))
    # Maglock armature on the push (+y) face under the magnet, held by a sex bolt whose cap shows on the -y face.
    m.box((0.73, H, 2.0), (0.96, H + 0.0115, 2.042), SS, bevel=0.001, core=False)
    # Through-bolt caps of the armature on the pull face: two 38 mm stainless domes (round 2, review Secure 4).
    for x in (0.79, 0.90):
        m.cyl((x, -H, 2.021), (x, -H - 0.003, 2.021), 0.019, SS, segs=20, core=False)
        m.cyl((x, -H - 0.003, 2.021), (x, -H - 0.0045, 2.021), 0.013, SS, segs=20, core=False)
    # Latch-edge guard (anti-jemmy): stainless angle 40 x 2 mm on the pull face, 100 mm short of the leaf, lapping the
    # latch gap to 4.5 mm off the jamb lining, its return leg on the leaf edge clear of the forend.
    m.box((1.035, -H - 0.002, 0.06), (JL - 0.0045, -H, 2.02), SS, bevel=0.0006, core=False)
    m.box((LW, -H, 0.06), (LW + 0.002, -0.013, 2.02), SS, core=False)
    # Door-contact magnet (pairs with SM_Door_Contact_A under the head stop).
    m.box((0.506, H, 2.028), (0.554, H + 0.012, 2.0415), PW, bevel=0.0015, core=False)
    return m


def iron_exit():
    m = iron_model("SM_Door_Iron_Exit_A", "Exterior set: three-point lock; outside (+y) a fixed pull handle, a euro "
                                         "cylinder in an anti-drill escutcheon and the alarm company's label, no lever "
                                         "(key only); inside (-y) a security lever on a short backplate and a large "
                                         "thumb turn on its own rose below it (opens by hand); weather bar outside, "
                                         "alarm-contact magnet on the top edge")
    y0, y1 = sorted((-H, -(H + 0.008)))
    m.box((XL - 0.025, y0, 0.965), (XL + 0.025, y1, ZL + 0.105), SS, bevel=0.002, core=False)
    lever(m, -1, base=-(H + 0.008))
    # Thumb turn that reads at 2.5 m (round 2, review Exit 1): 52 mm rose, 50 mm wing set horizontal, 30 mm proud.
    yr = rose(m, -1, XL, ZC)
    m.cyl((XL, yr, ZC), (XL, -(H + 0.014), ZC), 0.011, SS, segs=16, core=False)
    m.box((XL - 0.025, -(H + 0.030), ZC - 0.008), (XL + 0.025, -(H + 0.012), ZC + 0.008), SS, bevel=0.004,
          core=False)
    euro_cylinder(m, 1, security=True)
    for z in (1.05, 1.35):
        m.cyl((0.985, H, z), (0.985, H + 0.003, z), 0.019, SS, segs=20, core=False)
        m.cyl((0.985, H + 0.003, z), (0.985, H + 0.065, z), 0.0095, SS, segs=12, core=False)
    m.cyl((0.985, H + 0.065, 1.02), (0.985, H + 0.065, 1.38), 0.0125, SS, segs=16, core=False)
    latch_edge(m, ("latch", "deadbolt", "multipoint"))
    m.box((0.017, H, 0.016), (1.043, H + 0.006, 0.062), SS, bevel=0.001, core=False)
    m.box((0.017, H + 0.006, 0.016), (1.043, H + 0.03, 0.03), SS, bevel=0.002, core=False)
    m.box((0.506, -0.02, LZ1), (0.554, -0.008, LZ1 + 0.006), PW, bevel=0.001, core=False)
    # Alarm company label on the outside face at 1.5 m (round 2, review Exit 2): white vinyl on a 0.5 mm carrier.
    m.box((0.47, H, 1.46), (0.59, H + 0.0005, 1.54), PW, core=False)
    for i, (line, c) in enumerate((("PROTECTED BY", 0.011), ("INTRUDER", 0.016), ("ALARM", 0.016))):
        add_text(m, line, c, 0.53, 1.522 - i * 0.022, H + 0.0005, 0.0003, PD, width=0.105, resolution=2)
    m.sides = [("outside", Vector((0, 1, 0)))]
    return m


# ---------------------------------------------------------------- frames (static, under the Door root)

FRAME_FOOT = ((JAMB_H, STOP_IN, 0.0), (JAMB_L, STOP_OUT, HEAD))
FRAME_BUILDER = ("LightingPass.BuildFrames at the refitted root: Stop Hinge from the hinge jamb, Stop Latch to the latch "
                 "jamb, Stop Head across, 30 mm deep on the leaf's +y face, 15 mm over the leaf (level_door_refit.json)")


def frame_model(kind):
    spec = {
        "Timber": dict(mat=WV, arch_w=0.045, arch_d=0.018, bevel=0.003, sill="strip",
                       role="Front-of-house hardwood frame: veneered linings, moulded architraves both faces, planted "
                            "30 mm stops at the light-seal line, strike, stainless dividing strip, floor spring and top "
                            "pivot"),
        "Steel": dict(mat=SW, arch_w=0.045, arch_d=0.013, bevel=0.0015, sill="plate",
                      role="Back-of-house pressed-steel frame: soffit, returns both faces, formed stops, strike, "
                           "stainless threshold plate, floor spring and top pivot; worn paint"),
        "Security": dict(mat=SP, arch_w=0.05, arch_d=0.02, bevel=0.0015, sill="plate",
                         role="Security frame: 3 mm welded steel with 20 mm returns, formed stops, three flush keeps for "
                              "the three-point lock, anchor bolts through the soffit into the wall, threshold, floor spring "
                              "and top pivot"),
    }[kind]
    mat = spec["mat"]
    m = DModel(f"SM_Door_Frame_{kind}_A", kind="prop", footprint=FRAME_FOOT, builder=FRAME_BUILDER, tag="frame",
               role=spec["role"])
    # Linings (soffit of the opening), 12.5 mm, set 10 mm into the wall reveal and 0.5 mm proud of it.
    m.box((JAMB_H - 0.012, -0.1, 0.0), (JH, 0.1, HEAD), mat, bevel=0.001, skip=("-z",), core=False)
    m.box((JL, -0.1, 0.0), (JAMB_L + 0.012, 0.1, HEAD), mat, bevel=0.001, skip=("-z",), core=False)
    m.box((JAMB_H - 0.012, -0.1, HEAD), (JAMB_L + 0.012, 0.1, 2.102), mat, bevel=0.001, core=False)
    # Architraves (returns) on both wall faces; the head runs over the jambs.
    w, d, bv = spec["arch_w"], spec["arch_d"], spec["bevel"]
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.1, s * (0.1 + d)))
        m.box((JH - w, y0, 0.0), (JH, y1, HEAD), mat, bevel=bv, skip=("-z",), core=False)
        m.box((JL, y0, 0.0), (JL + w, y1, HEAD), mat, bevel=bv, skip=("-z",), core=False)
        m.box((JH - w, y0, HEAD), (JL + w, y1, HEAD + w), mat, bevel=bv, core=False)
    # Stops: exactly LightingPass.BuildFrames (the core of this model).
    m.box((JAMB_H, STOP_IN, 0.0), (0.015, STOP_OUT, 2.055), mat, bevel=0.001, skip=("-z",))
    m.box((1.045, STOP_IN, 0.0), (JAMB_L, STOP_OUT, 2.055), mat, bevel=0.001, skip=("-z",))
    m.box((JAMB_H, STOP_IN, 2.055), (JAMB_L, STOP_OUT, HEAD), mat, bevel=0.001)
    # Keeps on the latch lining face.
    if kind == "Security":
        for z0, z1 in ((0.31, 0.39), (ZC - 0.04, ZL + 0.06), (1.71, 1.79)):
            m.box((JL - 0.0015, -0.012, z0), (JL, 0.012, z1), SS, bevel=0.0005, core=False)
            m.box((JL - 0.0016, -0.008, (z0 + z1) / 2 - 0.016), (JL - 0.0014, 0.008, (z0 + z1) / 2 + 0.016), PD,
                  core=False)
        # Anchor bolts through the soffit: both halves of the latch jamb, the stop half of the hinge jamb, the head.
        for z in (0.3, 1.05, 1.8):
            for y in (-0.065, 0.075):
                m.cyl((JL, y, z), (JL - 0.001, y, z), 0.0065, SS, segs=10, core=False)
            m.cyl((JH, 0.075, z), (JH + 0.001, 0.075, z), 0.0065, SS, segs=10, core=False)
        for x in (0.25, 0.8):
            m.cyl((x, 0.075, HEAD), (x, 0.075, HEAD - 0.001), 0.0065, SS, segs=10, core=False)
    else:
        m.box((JL - 0.0015, -0.012, ZC - 0.045), (JL, 0.012, ZL + 0.06), SS, bevel=0.0005, core=False)
        for z in (ZL, ZC):
            m.box((JL - 0.0016, -0.0075, z - 0.012), (JL - 0.0014, 0.0075, z + 0.012), PD, core=False)
    # Floor: dividing strip (front of house) or threshold plate, floor spring cover, top pivot.
    if spec["sill"] == "strip":
        m.box((JH, -0.012, 0.0), (JL, 0.012, 0.003), SS, bevel=0.0008, skip=("-z",), core=False)
        fz = 0.0
    else:
        # Threshold plate: a satin aluminium plate with chamfered nosings and two black rubber anti-slip inserts along
        # it, ending at the linings. As a bright stainless plate it read as a white strip lying on the floor (walk 2,
        # 01-12, the stair door).
        m.box((JH, -0.1, 0.0), (JL, 0.1, 0.004), "Aluminium_Cast", bevel=0.003, skip=("-z",), core=False)
        for y in (-0.045, 0.045):
            m.box((JH + 0.01, y - 0.009, 0.004), (JL - 0.01, y + 0.009, 0.0048), PD, skip=("-z",), core=False)
        fz = 0.004
    m.box((-0.014, -0.036, fz), (0.29, 0.036, fz + 0.002), SS, bevel=0.0006, skip=("-z",), core=False)
    m.cyl((0, 0, fz + 0.002), (0, 0, LZ0), 0.014, SS, segs=16, caps=(False, True), core=False)
    m.box((-0.016, -0.02, HEAD - 0.006), (0.06, 0.02, HEAD), SS, core=False)
    m.cyl((0, 0, LZ1), (0, 0, HEAD - 0.006), 0.006, SS, segs=8, caps=(True, False), core=False)
    m.front = Vector((0, -1, 0))
    m.sides = [("stopface", Vector((0, 1, 0)))]
    m.close_target_z = 1.05
    m.notes.append("Core = the three stops, which match LightingPass.BuildFrames exactly; linings and architraves "
                   "wrap the builder's reveal and wall faces (render only).")
    return m


# ---------------------------------------------------------------- devices on and beside the door

def reader():
    m = DModel("SM_Door_Reader_A", kind="prop", footprint=None, tag="device",
               builder="render only: JewellerBuilder has no reader object; one per face of every card door, on the wall "
                       "beside the latch architrave, centre 1.0 m (door schedule)",
               role="Mullion proximity card reader: dark polycarbonate body on a stainless tamper plate, white card "
                    "target, LED lens; pivot at the centre of its back on the wall")
    m.box((-0.024, 0.0, -0.081), (0.024, 0.002, 0.081), SS, bevel=0.0006)
    m.box((-0.021, 0.002, -0.075), (0.021, 0.022, 0.075), PD, bevel=0.004, seg=2)
    for (x0, z0, x1, z1) in ((-0.013, -0.02, 0.013, -0.0185), (-0.013, 0.0135, 0.013, 0.015),
                             (-0.013, -0.0185, -0.0115, 0.0135), (0.0115, -0.0185, 0.013, 0.0135)):
        m.box((x0, 0.022, z0), (x1, 0.0224, z1), PW)
    m.cyl((0, 0.021, 0.055), (0, 0.0235, 0.055), 0.0032, GL, segs=12)
    m.front = Vector((0, 1, 0))
    m.close_target_z = 0.0
    return m


def reader_b():
    m = DModel("SM_Door_Reader_B", kind="prop", footprint=None, tag="device",
               builder="render only: one per face of every card level 2 door (office, stockroom, strong room), on the "
                       "wall beside the latch architrave, centre 1.0 m (door schedule)",
               role="Single-gang square proximity reader for the level 2 zone: dark body on a white back box, white card "
                    "target, LED lens, printed zone label '2'; told apart from the level 1 mullion reader by shape")
    m.box((-0.043, 0.0, -0.043), (0.043, 0.008, 0.043), PW, bevel=0.002)
    m.box((-0.04, 0.008, -0.04), (0.04, 0.025, 0.04), PD, bevel=0.005, seg=2)
    for (x0, z0, x1, z1) in ((-0.022, -0.03, 0.006, -0.0285), (-0.022, -0.0035, 0.006, -0.002),
                             (-0.022, -0.0285, -0.0205, -0.0035), (0.0045, -0.0285, 0.006, -0.0035)):
        m.box((x0, 0.025, z0), (x1, 0.0254, z1), PW)
    m.cyl((0.027, 0.024, -0.016), (0.027, 0.0265, -0.016), 0.0032, GL, segs=12)
    m.box((-0.03, 0.025, 0.004), (0.03, 0.0254, 0.034), PW)                        # zone label
    add_text(m, "2", 0.03, 0.0, 0.019, 0.0254, 0.0003, PD)
    m.front = Vector((0, 1, 0))
    m.close_target_z = 0.0
    return m


def maglock():
    m = DModel("SM_Door_Maglock_A", kind="prop", footprint=None, tag="frame",
               builder="render only, door-local (pivot = Door root): replaces SecurityPass MaglockTable 'Maglock' box; "
                       "see integration for the position",
               role="Surface electromagnetic lock (about 500 kg) in a brushed anodised housing with end caps, hung from "
                    "an angle bracket under the head stop on the push (+y, secure) side, face against the armature on "
                    "the leaf; cable in a 20 mm conduit from the hinge end into the frame head; rating label")
    m.box((0.72, 0.0368, 1.997), (0.97, 0.0605, 2.045), SS, bevel=0.002)
    m.box((0.722, 0.0365, 1.999), (0.968, 0.0368, 2.043), PD)
    for x0, x1 in ((0.715, 0.72), (0.97, 0.975)):
        m.box((x0, 0.0368, 1.997), (x1, 0.0605, 2.045), PD, bevel=0.001)
    m.box((0.72, 0.0368, 2.045), (0.97, 0.0605, 2.0498), SS)
    m.box((0.72, 0.0555, 2.0498), (0.97, 0.0605, 2.088), SS, bevel=0.0006)
    m.box((0.83, 0.0605, 2.008), (0.86, 0.061, 2.023), PW)
    m.cyl((0.715, 0.048, 2.03), (0.64, 0.048, 2.03), 0.01, PD, segs=12)
    m.cyl((0.64, 0.048, 2.03), (0.64, 0.048, 2.0548), 0.01, PD, segs=12)
    m.front = Vector((0, 1, 0))
    m.close_target_z = 2.0
    return m


def contact():
    m = DModel("SM_Door_Contact_A", kind="prop", footprint=None, tag="frame",
               builder="render only: replaces the SecurityPass ZoneTable contact boxes of the back door and the two "
                       "secure doors; pivot at the centre of its mounting face",
               role="Surface door contact (reed switch) with screw covers; its magnet is on the leaf (iron set)")
    m.box((-0.03, -0.0115, -0.013), (0.03, 0.0115, 0.0), PW, bevel=0.002, seg=2)
    for x in (-0.022, 0.022):
        m.cyl((x, -0.006, -0.013), (x, -0.006, -0.0135), 0.003, PW, segs=8)
    m.cyl((0.03, 0.004, -0.0065), (0.034, 0.004, -0.0065), 0.0025, PW, segs=8)    # cable entry
    m.front = Vector((0, 1, 0))
    m.close_target_z = -0.006
    return m


def break_glass():
    m = DModel("SM_Device_BreakGlass_A", kind="prop", footprint=((-0.06, 0.0, -0.075), (0.06, 0.03, 0.075)),
               builder="SecurityPass MaglockTable: Break Glass Stockroom / Strong Room box 0.12 x 0.15 x 0.03",
               role="Green emergency door release: resettable element behind a clear hinged cover, door pictogram, "
                    "reset key; pivot at the centre of its back on the wall")
    m.box((-0.06, 0.0, -0.075), (0.06, 0.03, 0.075), PG, bevel=0.004, seg=2)
    m.box((-0.035, 0.03, -0.03), (0.035, 0.0315, 0.04), PW, core=False)       # no bevel: 1.5 mm left none to cut
    for (x0, z0, x1, z1) in ((-0.016, -0.018, 0.016, -0.014), (-0.016, 0.024, 0.016, 0.028),
                             (-0.016, -0.014, -0.012, 0.024), (0.012, -0.014, 0.016, 0.024)):
        m.box((x0, 0.0315, z0), (x1, 0.032, z1), PG, core=False)
    m.box((-0.004, 0.0315, 0.002), (0.008, 0.032, 0.006), PG, core=False)
    m.box((-0.04, 0.0315, -0.034), (0.04, 0.0335, 0.044), GL, core=False)
    m.cyl((0.0, 0.03, -0.055), (0.0, 0.0315, -0.055), 0.004, PD, segs=10, core=False)
    m.front = Vector((0, 1, 0))
    m.close_target_z = 0.0
    m.notes.append("Cover, element and pictogram stand 3.5 mm proud of the builder box face (render only).")
    return m


def keypad():
    m = DModel("SM_Device_Keypad_Alarm_A", kind="prop", footprint=((-0.08, 0.0, -0.08), (0.08, 0.04, 0.08)),
               builder="SecurityPass.KeypadCentre (5.08, 1.4, 13.88): Keypad box 0.16 x 0.16 x 0.04",
               role="Intruder-alarm LCD keypad: white housing on a back box, LCD behind a window, 12 keys and 4 "
                    "function keys on a dark key field, status LED bezel; pivot at the centre of its back on the wall")
    m.box((-0.08, 0.0, -0.08), (0.08, 0.012, 0.08), PW, bevel=0.002)                 # back box
    m.box((-0.077, 0.012, -0.077), (0.077, 0.04, 0.077), PW, bevel=0.005, seg=2)     # housing
    m.box((-0.05, 0.04, 0.022), (0.05, 0.0405, 0.062), PD, core=False)               # LCD field
    m.box((-0.046, 0.0405, 0.026), (0.046, 0.041, 0.058), GL, core=False)            # LCD window
    m.box((-0.05, 0.04, -0.07), (0.05, 0.0405, 0.012), PD, core=False)               # key field
    for r in range(4):
        for c in range(3):
            x, z = -0.03 + c * 0.022, -0.056 + r * 0.017
            m.box((x - 0.008, 0.0405, z - 0.006), (x + 0.008, 0.043, z + 0.006), PW, bevel=0.001, core=False)
    for r in range(4):
        z = -0.056 + r * 0.017
        m.box((0.032, 0.0405, z - 0.006), (0.044, 0.043, z + 0.006), PW, bevel=0.001, core=False)
    m.box((0.036, 0.04, 0.064), (0.064, 0.0405, 0.074), PD, core=False)              # LED bezel (LightingPass LED)
    m.front = Vector((0, 1, 0))
    m.close_target_z = 0.0
    m.notes.append("Keys, LCD and LED bezel stand up to 3 mm proud of the builder box face (render only). The LCD text "
                   "(zone list, BATTERY FAULT) is a printed texture for the Unity package, not geometry.")
    return m


def plate_sign(name, lines, w, h, builder, role, footprint=True, gap=0.008):
    """Engraved brushed-stainless sign system: 3 mm plate on a 3 mm hidden stand-off (6 mm in all, the builder's sign
    box), black-filled capitals 0.4 mm proud; pivot at the centre of its back, front +y. lines: (text, cap height)."""
    fp = ((-w / 2, 0.0, -h / 2), (w / 2, 0.006, h / 2)) if footprint else None
    m = DModel(name, kind="prop", footprint=fp, tag="hardware", builder=builder, role=role)
    m.box((-w / 2, 0.0, -h / 2 + 0.015), (w / 2, 0.003, h / 2 - 0.015), SS)
    m.box((-w / 2, 0.003, -h / 2), (w / 2, 0.006, h / 2), SS, bevel=0.0012)
    pitch = [c * 1.43 + gap for _, c in lines]
    total = sum(pitch) - gap
    z = total / 2
    for text, c in lines:
        add_text(m, text, c / 0.7, 0.0, z - c * 0.715, 0.006, 0.0004, PD, width=w - 0.04, resolution=4 if c >= 0.03 else 3)
        z -= c * 1.43 + gap
    m.front = Vector((0, 1, 0))
    m.close_target_z = 0.0
    return m


def sign_staff_only():
    return plate_sign("SM_Door_Sign_StaffOnly_A", [("STAFF ONLY", 0.03)], 0.3, 0.1,
                      "ArtPass.StaffSign: 'Staff Only Sign' 0.3 x 0.1 x 0.006 on the showroom face of the staff door leaf "
                      "at 1.6 m (replaces it)",
                      "Engraved brushed-stainless door sign, black-filled capitals, on a hidden stand-off")


def sign_secure():
    return plate_sign("SM_Door_Sign_Secure_A", [("SECURE AREA", 0.026), ("AUTHORISED STAFF ONLY", 0.02),
                                                ("ALARMED DOOR", 0.026)], 0.42, 0.16,
                      "render only (no builder box): on the approach face of the stockroom and strong room leaves, "
                      "centre 1.6 m",
                      "Engraved stainless secure-door sign, same system as the Staff Only sign: the approach-face tell "
                      "for 'alarmed' and the secure zone", footprint=False, gap=0.009)


def sign_name(name, text, sub):
    lines = [(text, 0.026)] + ([(sub, 0.014)] if sub else [])
    return plate_sign(name, lines, 0.24, 0.09, "render only (no builder box): on the corridor face of a card door, "
                      "centre 1.6 m", f"Engraved stainless door name plate '{text}', same system as the Staff Only sign",
                      footprint=False, gap=0.007)


def sign_fire_door():
    m = DModel("SM_Door_Sign_FireDoor_A", kind="prop", footprint=None, tag="hardware",
               builder="render only (no builder box): both faces of the stair and utility doors, centre 1.6 m",
               role="Mandatory fire-door sign: 80 mm blue disc, white 'FIRE DOOR / KEEP SHUT', rigid PVC")
    m.cyl((0, 0, 0), (0, 0.0015, 0), 0.04, SB, segs=40)
    for t, z in (("FIRE DOOR", 0.008), ("KEEP SHUT", -0.012)):
        add_text(m, t, 0.0115, 0.0, z, 0.0015, 0.0003, PW, width=0.058, resolution=3)
    m.front = Vector((0, 1, 0))
    m.close_target_z = 0.0
    return m


def batch01_front_models():
    """Batch 01's front door leaf and (refitted) frame, built by its own script, with this batch's part boxes kept for
    the swing check. Not exported here: Batch01_ShowroomFitout/build.py exports them."""
    import importlib.util
    import types
    spec = importlib.util.spec_from_file_location(
        "batch01_build", os.path.join(REPO, "Art", "Blender", "Batch01_ShowroomFitout", "build.py"))
    b1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b1)
    out = []
    for fn, tag in ((b1.front_door_leaf, "leaf"), (b1.front_door_frame, "frame")):
        shim = types.SimpleNamespace(**{k: getattr(geo, k) for k in dir(geo) if not k.startswith("__")})
        shim.Model = lambda *a, _t=tag, **k: DModel(*a, tag=_t, **k)
        b1.geo = shim
        out.append(fn())
    b1.geo = geo
    return out


def build_models():
    return [leaf_veneer(), leaf_steel(), leaf_security(), iron_passage(), iron_push(), iron_card(), iron_secure(), iron_exit(),
            frame_model("Timber"), frame_model("Steel"), frame_model("Security"), reader(), maglock(), contact(),
            break_glass(), keypad(), sign_staff_only(), reader_b(), sign_secure(), sign_fire_door(),
            sign_name("SM_Door_Sign_Workshop_A", "WORKSHOP", "STAFF ONLY"),
            sign_name("SM_Door_Sign_Private_A", "PRIVATE", "OFFICE")]


# ---------------------------------------------------------------- the door schedule (JewellerBuilder data)

# name, storey floor, along X, wall line, opening centre, leaf, iron set, frame, lock (LockTable), faces (-y room, +y room)
DOORS = [
    # Batch 01's front door, refitted with the others (its models come from Batch01_ShowroomFitout/build.py).
    dict(name="Front Door", fy=0.0, along_x=True, line=0.0, centre=5.0, leaf="Front", iron=None, frame="Front",
         lock="Mechanical, key (tier 2); unlocked by day (openByDay)",
         blocks="Outside only: key or tool from the street; thumb turn by hand inside", faces=("Street", "Showroom"),
         alarmed="Yes: Z1 contact, instant", batch01=True),
    dict(name="Staff Door", fy=0.0, along_x=True, line=7.0, centre=4.4, leaf="Veneer", iron="Card", frame="Timber",
         lock="Card, key level 1 (tier 1)", blocks="Both sides: card or tool", faces=("Showroom", "Corridor"),
         alarmed="No (not on the panel, GDD 13.3)", readers=True, signs=(("SM_Door_Sign_StaffOnly_A", -1),)),
    dict(name="Consultation Door", fy=0.0, along_x=True, line=7.0, centre=1.75, leaf="Veneer", iron="Passage",
         frame="Timber", lock="None", blocks="Nothing: always open", faces=("Showroom", "Consultation"), alarmed="No"),
    dict(name="Workshop Door", fy=0.0, along_x=False, line=5.3, centre=8.25, leaf="Steel", iron="Card", frame="Steel",
         lock="Card, key level 1 (tier 1)", blocks="Both sides: card or tool", faces=("Workshop", "Corridor"),
         alarmed="No (not on the panel)", readers=True, signs=(("SM_Door_Sign_Workshop_A", 1),)),
    dict(name="Office Door", fy=0.0, along_x=False, line=3.5, centre=10.75, leaf="Veneer", iron="Card", frame="Timber",
         lock="Card, key level 2 (tier 1)", blocks="Both sides: card or tool", faces=("Corridor", "Office"),
         alarmed="No (not on the panel)", readers=True, signs=(("SM_Door_Sign_Private_A", -1),)),
    dict(name="Staff Room Door", fy=0.0, along_x=False, line=3.5, centre=13.0, leaf="Steel", iron="Push",
         frame="Steel", lock="None", blocks="Nothing: always open", faces=("Staff Room", "Corridor"), alarmed="No",
         rehung=True),
    dict(name="Stair Door", fy=0.0, along_x=False, line=5.3, centre=13.3, leaf="Steel", iron="Push", frame="Steel",
         lock="None", blocks="Nothing: always open", faces=("Stairwell", "Corridor"), alarmed="No",
         signs=(("SM_Door_Sign_FireDoor_A", 1), ("SM_Door_Sign_FireDoor_A", -1))),
    dict(name="Back Door", fy=0.0, along_x=True, line=14.0, centre=4.4, leaf="Security", iron="Exit", frame="Security",
         lock="Mechanical, key (tier 2)", blocks="Outside only: key or tool from the alley; thumb turn by hand inside",
         faces=("Corridor", "Alley"), alarmed="Yes: Z2 contact, entry route 30 s (keypad beside it)", contact=-1,
         keypad=True),
    dict(name="Stockroom Door", fy=0.0, along_x=True, line=9.5, centre=8.35, leaf="Security", iron="Secure",
         frame="Security", lock="Card, key level 2 (tier 2) + maglock in lockdown",
         blocks="Both sides: card or tool; maglock holds both sides, released by the break-glass on the stockroom side",
         faces=("Workshop", "Stockroom"), alarmed="Yes: Z6 access contact (tool-opened), maglock on lockdown",
         readers=True, maglock=True, contact=1, breakglass=(9.06, 1.175, 9.6), signs=(("SM_Door_Sign_Secure_A", -1),)),
    dict(name="Strong Room Door", fy=0.0, along_x=True, line=11.5, centre=8.35, leaf="Security", iron="Secure",
         frame="Security", lock="Card, key level 2 (tier 2) + maglock in lockdown",
         blocks="Both sides: card or tool; maglock holds both sides, released by the break-glass on the strong room side",
         faces=("Stockroom", "Strong Room"), alarmed="Yes: Z6 access contact (tool-opened), maglock on lockdown",
         readers=True, maglock=True, contact=1, breakglass=(9.06, 1.175, 11.6), signs=(("SM_Door_Sign_Secure_A", -1),)),
    dict(name="Utility Door", fy=-2.6, along_x=True, line=9.5, centre=8.35, leaf="Steel", iron="Push", frame="Steel",
         lock="None", blocks="Nothing: always open", faces=("Storage", "Utility"), alarmed="No",
         signs=(("SM_Door_Sign_FireDoor_A", 1), ("SM_Door_Sign_FireDoor_A", -1))),
]
KEYPAD_AT = (5.08, 1.40, 13.90)       # SecurityPass.KeypadCentre on its wall face (z 13.9), facing the corridor

ROT180 = Matrix.Rotation(math.pi, 4, "Z")


def door_hinge(d, offset=None):
    """The Door root in Unity world (position, yaw). JewellerBuilder.BuildDoor puts it at a + 0.02; the refit adds
    L1.HINGE_ROOT_OFFSET. A rehung door (hinge at the far end, yaw turned 180) hangs from b - 0.02 - offset."""
    o = OFF if offset is None else offset
    a, b = d["centre"] - 0.55, d["centre"] + 0.55
    if d.get("rehung"):
        if d["along_x"]:
            return (b - 0.02 - o, d["fy"], d["line"]), 180.0
        return (d["line"], d["fy"], b - 0.02 - o), 90.0
    if d["along_x"]:
        return (a + 0.02 + o, d["fy"], d["line"]), 0.0
    return (d["line"], d["fy"], a + 0.02 + o), -90.0


def door_matrix(d):
    pos, yaw = door_hinge(d)
    return Matrix.Translation(geo.unity_to_blender(pos)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z")


def door_parts(d, models):
    """(model, matrix relative to the Door root, builder parent) for every piece of a door."""
    by = {m.name: m for m in models}
    parts = [(by[f"SM_Door_Leaf_{d['leaf']}_A"], Matrix.Identity(4), "Pivot")]
    if d.get("iron"):
        parts.append((by[f"SM_Door_Iron_{d['iron']}_A"], Matrix.Identity(4), "Pivot"))
    parts.append((by[f"SM_Door_Frame_{d['frame']}_A"], Matrix.Identity(4), "root"))
    for sign, side in d.get("signs", ()):
        mt = Matrix.Translation((0.53, side * H, 1.6))
        parts.append((by[sign], mt if side > 0 else mt @ ROT180, "Pivot"))
    if d.get("readers"):
        model = by["SM_Door_Reader_B" if "level 2" in d["lock"] else "SM_Door_Reader_A"]
        rx = READER_X if model.name.endswith("_A") else READER_B_X[d["frame"]]
        for s in (1, -1):
            mt = Matrix.Translation((rx, s * 0.1, READER_Z))
            parts.append((model, mt if s > 0 else mt @ ROT180, "root (wall)"))
    if d.get("maglock"):
        parts.append((by["SM_Door_Maglock_A"], Matrix.Identity(4), "root"))
    if d.get("contact") == 1:
        parts.append((by["SM_Door_Contact_A"], Matrix.Translation((0.53, 0.0385, 2.0548)), "root"))
    elif d.get("contact") == -1:
        parts.append((by["SM_Door_Contact_A"], Matrix.Translation((0.53, -0.0355, HEAD)) @ ROT180, "root"))
    inv = door_matrix(d).inverted()
    if d.get("keypad"):
        w = Matrix.Translation(geo.unity_to_blender(KEYPAD_AT)) @ ROT180
        parts.append((by["SM_Device_Keypad_Alarm_A"], inv @ w, "Security/Alarm/Keypad (wall)"))
    if d.get("breakglass"):
        w = Matrix.Translation(geo.unity_to_blender(d["breakglass"]))
        parts.append((by["SM_Device_BreakGlass_A"], inv @ w, "Security/Alarm/Break Glass (wall)"))
    return parts


def unity_pose(mw):
    t = mw.to_translation()
    yaw = -math.degrees(mw.to_euler().z)
    yaw = round(((yaw + 180.0) % 360.0) - 180.0, 1)
    return tuple(round(c, 4) for c in geo.blender_to_unity(t)), yaw


def record_placements(models):
    for m in models:
        m.placements = []
    for d in DOORS:
        dm = door_matrix(d)
        for model, local, parent in door_parts(d, models):
            pos, yaw = unity_pose(dm @ local)
            model.placements.append((d["name"], pos, yaw, f"Doors/{d['name']} {parent}"))


# ---------------------------------------------------------------- swing check

def _mesh_points(model, local):
    return [local @ v.co for v in model.obj.data.vertices]


def _aabb(mn, mx, mat):
    pts = [mat @ Vector((x, y, z)) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])]
    return (Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))))


def swing_check(models, building_boxes, step=1.0, tol=0.0003):
    """Turn the leaf and everything hung on it about the hinge axis to the builder's 90 degrees, both ways
    (Door.swingAway opens away from the user), and test it against the frame, the devices, the walls and the props."""
    import numpy as np
    out = {}
    for d in DOORS:
        dm = door_matrix(d)
        inv = dm.inverted()
        mov_v, mov_b, sta_v, sta_b = [], [], [], []
        for model, local, parent in door_parts(d, models):
            moving = parent == "Pivot"
            tag = model.tag if moving else model.name.replace("SM_", "")
            pts = _mesh_points(model, local)
            boxes = [(*_aabb(mn, mx, local), tag) for mn, mx, _ in model.boxes]
            if moving:
                mov_v += [(p, tag) for p in pts]
                mov_b += boxes
            else:
                sta_v += [(p, tag) for p in pts]
                sta_b += boxes
        # The fixed parts of the neighbouring doors (frames, readers, devices) within reach of this leaf.
        h0 = door_hinge(d)[0]
        for d2 in DOORS:
            h2 = door_hinge(d2)[0]
            if d2 is d or abs(h2[1] - h0[1]) > 0.5 or math.hypot(h2[0] - h0[0], h2[2] - h0[2]) > 3.0:
                continue
            rel = inv @ door_matrix(d2)
            for model, local, parent in door_parts(d2, models):
                if parent == "Pivot":
                    continue
                tag = f"{d2['name']}: {model.name.replace('SM_', '')}"
                sta_v += [(p, tag) for p in _mesh_points(model, rel @ local)]
                sta_b += [(*_aabb(mn, mx, rel @ local), tag) for mn, mx, _ in model.boxes]
        hinge = Vector(geo.unity_to_blender(door_hinge(d)[0]))
        for name, umn, umx in building_boxes:
            bmn, bmx = Vector(geo.unity_to_blender(umn)), Vector(geo.unity_to_blender(umx))
            c = (bmn + bmx) / 2
            if (Vector((c.x, c.y, 0)) - Vector((hinge.x, hinge.y, 0))).length > 4.0 and \
                    max(bmx.x - bmn.x, bmx.y - bmn.y) < 3.0:
                continue
            mn, mx = _aabb(bmn, bmx, inv)
            if mx.z < 0.0 or mn.z > 2.2:
                continue
            tag = "wall" if name in ("Wall",) else name.lower()
            sta_b.append((mn, mx, tag))
            sta_v += [(Vector((x, y, z)), tag) for x in (mn.x, mx.x) for y in (mn.y, mx.y)
                      for z in (max(mn.z, 0.0), min(mx.z, 2.2))]
        MV = np.array([[p.x, p.y, p.z] for p, _ in mov_v])
        MT = [t for _, t in mov_v]
        SV = np.array([[p.x, p.y, p.z] for p, _ in sta_v])
        ST = [t for _, t in sta_v]
        SBmn = np.array([[b[0].x, b[0].y, b[0].z] for b in sta_b]) + tol
        SBmx = np.array([[b[1].x, b[1].y, b[1].z] for b in sta_b]) - tol
        SBt = [b[2] for b in sta_b]
        MBmn = np.array([[b[0].x, b[0].y, b[0].z] for b in mov_b]) + tol
        MBmx = np.array([[b[1].x, b[1].y, b[1].z] for b in mov_b]) - tol
        MBt = [b[2] for b in mov_b]

        def hits(theta):
            c, s = math.cos(theta), math.sin(theta)
            Rm = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            found = {}
            V = MV @ Rm.T
            inside = (V[:, None, :] > SBmn[None]) & (V[:, None, :] < SBmx[None])
            ii, jj = np.nonzero(inside.all(axis=2))
            for i, j in zip(ii, jj):
                depth = float(min((V[i] - SBmn[j]).min(), (SBmx[j] - V[i]).min()))
                key = (MT[i], SBt[j])
                found[key] = max(found.get(key, 0.0), depth)
            S = SV @ Rm                      # static points in the turned leaf's frame
            inside = (S[:, None, :] > MBmn[None]) & (S[:, None, :] < MBmx[None])
            ii, jj = np.nonzero(inside.all(axis=2))
            for i, j in zip(ii, jj):
                depth = float(min((S[i] - MBmn[j]).min(), (MBmx[j] - S[i]).min()))
                key = (MBt[j], ST[i])
                found[key] = max(found.get(key, 0.0), depth)
            return found

        angles = [step * k for k in range(int(round(90 / step)) + 1)]
        res = {"hinge_unity": list(door_hinge(d)[0]), "yaw": door_hinge(d)[1], "opens_towards": d["faces"][0],
               "stop_side": d["faces"][1], "forward": [], "reverse": []}
        for direction, sign in (("forward", -1.0), ("reverse", 1.0)):
            for a in angles:
                f = hits(sign * math.radians(a))
                if f:
                    res[direction].append({"angle": a, "hits": [{"moving": k[0], "static": k[1],
                                                                 "depth_mm": round(v * 1000, 1)} for k, v in
                                                                sorted(f.items())]})
        fw = res["forward"]
        hw = [e for e in fw if any(h["moving"] == "hardware" for h in e["hits"])]
        leaf = [e for e in fw if any(h["moving"] == "leaf" for h in e["hits"])]
        res["summary"] = {
            "hardware_clear_to_90": not hw,
            "hardware_first_hit": hw[0] if hw else None,
            "leaf_first_hit_angle": leaf[0]["angle"] if leaf else None,
            "leaf_max_depth_mm": max((h["depth_mm"] for e in leaf for h in e["hits"] if h["moving"] == "leaf"),
                                     default=0.0),
            "leaf_hit_parts": sorted({h["static"] for e in leaf for h in e["hits"] if h["moving"] == "leaf"}),
            "reverse_blocked_at": res["reverse"][0]["angle"] if res["reverse"] else None,
            "reverse_blocked_by": sorted({h["static"] for h in res["reverse"][0]["hits"]}) if res["reverse"] else [],
        }
        # Keep the report short: the first and the last angle with a hit in each direction.
        for direction in ("forward", "reverse"):
            if len(res[direction]) > 2:
                res[direction] = [res[direction][0], res[direction][-1]]
        out[d["name"]] = res
    return out


# ---------------------------------------------------------------- finishing helpers

def grain_along_length(obj):
    """Veneer grain runs along the length of each board (a door face, a jamb, a head): turn the face's UVs so the
    review shader's grain bands follow the longer side. Only this batch's models; the library is unchanged."""
    me = obj.data
    uv = me.uv_layers["UVMap"].data
    for poly in me.polygons:
        mat = obj.material_slots[poly.material_index].material
        if mat is None or mat.name != WV:
            continue
        us = [uv[li].uv[0] for li in poly.loop_indices]
        vs = [uv[li].uv[1] for li in poly.loop_indices]
        if max(vs) - min(vs) > max(us) - min(us):
            for li in poly.loop_indices:
                u, v = uv[li].uv
                uv[li].uv = (v, u)


def projections(m, ref):
    """How far a model reaches beyond a reference box (mm, per direction, Unity axes)."""
    vs = [v.co for v in m.obj.data.vertices]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    rmn, rmx = Vector(ref[0]), Vector(ref[1])
    out = {}
    for i, axis in enumerate("xyz"):
        u = {"x": "x", "y": "z", "z": "y"}[axis]
        out[f"-{u}"] = round(max(0.0, rmn[i] - mn[i]) * 1000, 1)
        out[f"+{u}"] = round(max(0.0, mx[i] - rmx[i]) * 1000, 1)
    return out


def zone_of(room):
    return {"Showroom": "public", "Consultation": "public", "Alley": "outside", "Street": "outside"}.get(
        room, "secure" if room in ("Stockroom", "Strong Room") else "basement" if room in ("Storage", "Utility")
        else "staff")


WALL_MAT = {"public": "SET_Plaster", "staff": "SET_PlasterBack", "secure": "SET_PlasterBack",
            "basement": "SET_Concrete", "outside": "SET_Brick"}
FLOOR_MAT = {"public": "SET_Terrazzo", "staff": "SET_Vinyl", "secure": "SET_Concrete", "basement": "SET_Concrete",
             "outside": "SET_Paving"}


def instance(coll, model, name, mw):
    o = bpy.data.objects.new(name, model.obj.data)
    o.matrix_world = mw
    coll.objects.link(o)
    return o


# ---------------------------------------------------------------- door types: the assembled doors, both faces

TYPES = [("Front", "Front Door"), ("Passage_FOH", "Consultation Door"), ("Card_FOH", "Staff Door"), ("Card_BOH", "Office Door"),
         ("Card_BOH_L1", "Workshop Door"), ("Passage_BOH", "Staff Room Door"), ("Passage_BOH_Fire", "Stair Door"),
         ("Secure", "Stockroom Door"), ("Exit", "Back Door")]
# Refit review (round3_refit): one player view per type, from the face it is approached from.
REFIT_FACE = {"Front": -1, "Passage_FOH": -1, "Card_FOH": -1, "Card_BOH": -1, "Card_BOH_L1": 1, "Passage_BOH": 1,
              "Passage_BOH_Fire": 1, "Secure": -1, "Exit": 1}
DETAIL_FOV = 28.0   # 1 m detail views: the eye 1 m off the face with a 28 degree lens (about 0.5 m of door in frame)
# The four back-of-house security levels, each from the face it is approached from (main session, round 2).
COMPARE = [("Passage", "Staff Room Door", 1), ("Card level 1", "Workshop Door", 1), ("Card level 2", "Office Door", -1),
           ("Secure", "Stockroom Door", -1)]


def wall_stub(d, materials):
    lo, hi = (zone_of(r) for r in d["faces"])
    w = geo.Model("TYPE_Wall_" + d["name"].replace(" ", ""), kind="architecture")
    faces = {"-y": WALL_MAT[lo], "+y": WALL_MAT[hi]}
    for mn, mx in (((-1.2, -0.1, 0.0), (-0.02, 0.1, 2.75)), ((1.08, -0.1, 0.0), (2.1, 0.1, 2.75)),
                   ((-0.02, -0.1, 2.1), (1.08, 0.1, 2.75))):
        w.box(mn, mx, WALL_MAT[lo], faces=faces)
    w.box((-1.2, -2.2, -0.05), (2.1, -0.1, 0.0), FLOOR_MAT[lo], skip=("-z",))
    w.box((-1.2, 0.1, -0.05), (2.1, 2.2, 0.0), FLOOR_MAT[hi], skip=("-z",))
    w.box((-0.02, -0.1, -0.05), (1.08, 0.1, 0.0), FLOOR_MAT[hi], skip=("-z",))
    coll = bpy.data.collections.get("Types") or bpy.data.collections.new("Types")
    X.finish(w, coll, materials)
    return w.obj


def _stub_scene(coll, d, models, materials, tname):
    objs = [wall_stub(d, materials)]
    for model, local, parent in door_parts(d, models):
        objs.append(instance(coll, model, f"TYPE_{tname}_{model.name}", local))
    for o in objs:
        if o.name not in coll.objects:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
    return objs


def _details(d, models):
    """Points of interest for the 1 m detail views (review round 1, batch point 8): every handle set face and device."""
    out = []
    for model, local, parent in door_parts(d, models):
        name = model.name.replace("SM_", "")
        if name.startswith(("Door_Leaf", "Door_Frame")):
            continue
        if name.startswith("Door_Iron"):
            for s_ in (-1, 1):
                out.append((f"{name}_{'m' if s_ < 0 else 'p'}", Vector((XL - 0.03, s_ * H, 0.98)), s_))
            if name in ("Door_Iron_Secure_A", "Door_Iron_Exit_A"):
                out.append((f"{name}_head", Vector((0.7, -H, 2.0)), -1))
            continue
        mn, mx, _ = None, None, None
        pts = [local @ Vector(c) for c in model.obj.bound_box]
        c = sum(pts, Vector()) / len(pts)
        side = 1 if c.y > 0 else -1
        key = f"{name}_{'m' if side < 0 else 'p'}"
        if any(k == key for k, _, _ in out):
            continue
        out.append((key, c, side))
    return out


def render_types(scene, models, materials, out, log, cove, lights, refit=False):
    coll = bpy.data.collections.new("Types")
    scene.collection.children.link(coll)
    for m in models:
        m.obj.hide_render = True
    results = {}
    aspect = scene.render.resolution_x / scene.render.resolution_y
    R.world(scene, "#9A9A9A", 0.35)
    scene.view_settings.exposure = 0.0
    centre = Vector((0.53, 0.0, 1.1))
    for tname, door in TYPES:
        d = next(x for x in DOORS if x["name"] == door)
        objs = _stub_scene(coll, d, models, materials, tname)
        entry = {"door": door, "parts": [p[0].name for p in door_parts(d, models)], "details": {}}
        for s, room in ((-1, d["faces"][0]), (1, d["faces"][1])):
            if refit and s != REFIT_FACE[tname]:
                continue
            slug = room.lower().replace(" ", "")
            f = Vector((0, s, 0))
            dd = Vector((math.sin(math.radians(32)) * (1 if s < 0 else -1), s * math.cos(math.radians(32)), 0))
            dist = R.fit_distance(1.45, R.STUDIO_FOV, aspect)
            e = math.radians(14)
            loc = centre + Vector((dd.x * math.cos(e) * dist, dd.y * math.cos(e) * dist, math.sin(e) * dist))
            name = f"door_{tname}_{slug}"
            if not refit:
                R.camera(scene, "Cam", loc, centre, fov=R.STUDIO_FOV)
                RV._place_studio(cove, lights, centre, dd, 1.5)
                cove.location.z = -0.003
                stats = R.render(scene, os.path.join(out, name + "_34.png"), log)
                entry[f"{slug}_three_quarter"] = {"file": name + "_34.png", "stats": stats}
            loc = Vector((0.53, s * (H + R.REACH), R.EYE))
            R.camera(scene, "Cam", loc, Vector((0.53, s * H, 1.05)), fov=R.PLAYER_FOV)
            RV._place_studio(cove, lights, centre, f, 1.5)
            cove.location.z = -0.003
            stats = R.render(scene, os.path.join(out, name + "_close.png"), log)
            entry[f"{slug}_player_2_5m"] = {"file": name + "_close.png", "camera_door_local": [0.53, round(loc.y, 3), R.EYE],
                                            "stats": stats}
        # 1 m detail views of every handle set face and device in place (eye on the item, 1 m off its face).
        for key, c, s in ([] if refit else _details(d, models)):
            room = d["faces"][0 if s < 0 else 1].lower().replace(" ", "")
            loc = Vector((c.x + 0.12, c.y + s * 1.0, c.z + 0.12))
            R.camera(scene, "Cam", loc, c, fov=DETAIL_FOV)
            RV._place_studio(cove, lights, centre, Vector((0, s, 0)), 1.5)
            cove.location.z = -0.003
            name = f"detail_{tname}_{room}_{key[:-2] if key.endswith(('_m', '_p')) else key}"
            stats = R.render(scene, os.path.join(out, name + ".png"), log)
            entry["details"][name] = {"file": name + ".png", "target_door_local": [round(v, 3) for v in c], "stats": stats}
        for o in objs:
            o.hide_render = True
        results[tname] = entry
    # Security levels side by side: four renders at 2.5 m, eye height, the same light; schedule.py lays them out
    # as compare_levels_BOH.png.
    cmp = []
    for i, (label, door, s) in enumerate(COMPARE):
        d = next(x for x in DOORS if x["name"] == door)
        objs = _stub_scene(coll, d, models, materials, f"cmp{i}")
        loc = Vector((0.53, s * (H + R.REACH), R.EYE))
        R.camera(scene, "Cam", loc, Vector((0.53, s * H, 1.05)), fov=R.PLAYER_FOV)
        RV._place_studio(cove, lights, centre, Vector((0, s, 0)), 1.5)
        cove.location.z = -0.003
        name = f"_compare_{i}"
        stats = R.render(scene, os.path.join(out, name + ".png"), log)
        cmp.append({"label": label, "door": door, "face": d["faces"][0 if s < 0 else 1], "file": name + ".png",
                    "stats": stats})
        for o in objs:
            o.hide_render = True
    results["_compare_levels_BOH"] = cmp
    return results


# ---------------------------------------------------------------- set: the doors where they stand

def import_batch01(coll, materials, log):
    """Batch 01's approved FBX models at their placements (its round 2 metrics), so the showroom reads as itself."""
    folder = os.path.join(REPO, "Art", "Export", "Batch01_ShowroomFitout")
    mpath = os.path.join(REPO, "Builds", "art-review", "Batch01_ShowroomFitout", "round2", "metrics.json")
    if not (os.path.isdir(folder) and os.path.isfile(mpath)):
        log("batch 01 models not found: showroom shown with the shell only")
        return []
    data = json.load(open(mpath, encoding="utf-8"))["models"]
    grilles = []
    for name, entry in data.items():
        path = os.path.join(folder, name + ".fbx")
        if name in ("SM_Door_Leaf_Front_A", "SM_Door_Frame_Front_A") or not os.path.isfile(path):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=path, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                                 global_scale=1.0, bake_space_transform=True)
        new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        if not new:
            continue
        o = new[0]
        o.data.transform(o.matrix_basis)
        o.matrix_basis = Matrix.Identity(4)
        for slot in o.material_slots:
            base = slot.material.name.split(".")[0] if slot.material else None
            if base in materials:
                slot.material = materials[base]
        vs = [v.co for v in o.data.vertices]
        mn = geo.blender_to_unity((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
        dev = max(abs(a - b) for a, b in zip(mn, entry["bounds_unity"]["min"]))
        log(f"  imported {name}: bounds min deviation {dev * 1000:.1f} mm")
        for c in list(o.users_collection):
            c.objects.unlink(o)
        for p in entry["placements"]:
            mw = Matrix.Translation(geo.unity_to_blender(p["unity_position"])) @ \
                Matrix.Rotation(-math.radians(p["unity_yaw"]), 4, "Z")
            inst = bpy.data.objects.new("B01_" + p["instance"], o.data)
            inst.matrix_world = mw
            coll.objects.link(inst)
            if name == "SM_Grille_Roller_A":
                grilles.append(inst)
        bpy.data.objects.remove(o, do_unlink=True)
    return grilles


def build_set(scene, coll, models, materials, log):
    grilles = import_batch01(coll, materials, log)
    for d in DOORS:
        dm = door_matrix(d)
        for model, local, parent in door_parts(d, models):
            instance(coll, model, f"SET_{d['name']}_{model.name}", dm @ local)
    day, night = L1.build_keys(scene, materials, [
        dict(name="West", x0=0.1, x1=3.25), dict(name="East", x0=6.75, x1=9.9)])
    L1.build_keys_boh(scene, day, night)
    return coll, grilles, day, night


EXPOSURE = {"day": 1.42, "night": 3.42}   # batch 01 round 2: day calibrated on set_showroom_day, night = day + 2 stops
BAND = {("public", "day"): (0.16, 0.24), ("public", "night"): (0.04, 0.08), ("staff", "day"): (0.12, 0.20),
        ("staff", "night"): (0.02, 0.05), ("dark", "day"): (0.02, 0.05), ("dark", "night"): (0.02, 0.05),
        ("street", "day"): (0.20, 0.28), ("street", "night"): (0.05, 0.09)}
VIEWS = [
    # name, band zone, camera (Unity), target (Unity), phases
    ("set_staff_door_showroom", "public", (8.6, 1.65, 1.4), (3.4, 0.9, 6.7), ("day", "night")),
    ("set_corridor_south", "staff", (4.05, 1.65, 7.4), (4.5, 1.0, 14.0), ("day", "night")),
    ("set_corridor_back_door", "staff", (3.75, 1.65, 11.6), (4.6, 1.15, 14.0), ("day", "night")),
    ("set_workshop_stockroom_door", "staff", (9.0, 1.65, 7.4), (8.2, 1.05, 9.5), ("day", "night")),
    ("set_stockroom_secure_face", "dark", (9.6, 1.65, 11.3), (8.3, 1.1, 9.5), ("day", "night")),
    ("set_stockroom_strong_room_door", "dark", (9.75, 1.65, 9.75), (8.3, 1.1, 11.5), ("day", "night")),
    ("set_strong_room_secure_face", "dark", (8.2, 1.65, 13.7), (8.35, 1.1, 11.5), ("day", "night")),
    ("set_alley_back_door", "street", (5.6, 1.65, 17.4), (4.3, 1.1, 14.0), ("day", "night")),
    ("set_storage_utility_door", "dark", (7.4, -0.95, 7.0), (8.35, -1.55, 9.5), ("day", "night")),
    ("set_workshop_readers", "staff", (8.4, 1.65, 7.3), (6.7, 1.05, 9.0), ("day",)),
    ("set_office_inside", "staff", (0.6, 1.65, 11.75), (3.5, 1.05, 10.75), ("day",)),
]


def render_set(scene, coll, models, materials, out, log, only_views=None):
    coll.hide_render = False
    coll, grilles, day, night = build_set(scene, coll, models, materials, log)
    results = {}
    log(f"fixed exposure per phase (batch 01): {EXPOSURE}")
    for name, zone, cam, target, phases in VIEWS:
        if only_views and name not in only_views:
            continue
        for key in phases:
            L1.apply_key(scene, key, day, night)
            for g in grilles:
                g.location.z = 0.9 + (0.0 if key == "night" else 1.05)
            R.camera(scene, "Cam", geo.unity_to_blender(cam), geo.unity_to_blender(target), fov=R.PLAYER_FOV)
            scene.view_settings.exposure = EXPOSURE[key]
            fname = f"{name}_{key}"
            stats = R.render(scene, os.path.join(out, fname + ".png"), log)
            band = BAND[(zone, key)]
            m = stats["mean_log_luminance"]
            results[fname] = {"file": fname + ".png", "key": key, "camera_unity": cam, "target_unity": target,
                              "exposure_stops": EXPOSURE[key], "band_5_1": band, "in_band": band[0] <= m <= band[1],
                              "stats": stats}
    coll.hide_render = True
    day.hide_render = night.hide_render = True
    scene.view_settings.exposure = 0.0
    return results


# ---------------------------------------------------------------- schedule, integration, decisions

def schedule(models):
    rows = []
    for d in DOORS:
        pos, yaw = door_hinge(d)
        rows.append({
            "door": d["name"], "hinge_unity": list(pos), "yaw": yaw,
            "type": {"Veneer": "Veneer", "Steel": "Painted steel", "Security": "Secure (sheeted)",
                     "Front": "Shop entrance (batch 01)"}[d["leaf"]] + (f" / {d['iron']}" if d.get("iron") else ""),
            "leaf": f"SM_Door_Leaf_{d['leaf']}_A", "frame": f"SM_Door_Frame_{d['frame']}_A",
            "ironmongery": f"SM_Door_Iron_{d['iron']}_A" if d.get("iron") else "on the leaf (batch 01)",
            "devices": [p[0].name for p in door_parts(d, models)
                        if not p[0].name.startswith(("SM_Door_Leaf", "SM_Door_Iron", "SM_Door_Frame"))],
            "lock": d["lock"], "blocks": d["blocks"], "alarmed": d["alarmed"],
            "face_minus_y": d["faces"][0], "face_plus_y": d["faces"][1],
            "swings_into": d["faces"][0],
            "hinge_side": {0.0: "west end", -90.0: "south end", 90.0: "north end", 180.0: "east end"}[yaw],
            "closer": "floor spring (self-closing)",
        })
    return rows


INTEGRATION = [
    "Refit of 26-11-2026 (applied): Art/Export/level_door_refit.json is what the level package applies: every door's new "
    "hinge root (drylib.level_l1.HINGE_ROOT_OFFSET = 10 mm into the opening), yaw, one-way swing (openAngle 90, "
    "swingAway false, towards local -z), the LightingPass stop boxes, the model placements and every device's world "
    "box. The staff room door is rehung (hinge at the north end, yaw 90, opens into the staff room). The ticket notes "
    "below are from round 2 and are all covered by that file.",
    "Hierarchy per door (Doors/<name>): leaf, iron set and the staff sign under Pivot (they turn with the leaf); frame, "
    "maglock, contact switch and readers under the Door root; keypad and break-glass replace their SecurityPass boxes "
    "at the same transforms. Render-only parts get no collider; the builder's leaf collider and boxes stay the truth.",
    "LightingPass.BuildFrames stops: keep them as shadow casters only (ShadowsOnly) once the frame models render the same "
    "stops, otherwise two coplanar stops flicker (same point as batch 01's front door).",
    "ArtPass.StaffSign: remove the printed 'Staff Only Sign' box when SM_Door_Sign_StaffOnly_A is placed (same place, "
    "coplanar faces otherwise).",
    "SecurityPass 'Maglock' boxes (Unity y 2.12..2.20 on the approach-side wall face) are where no armature can reach: "
    "the model puts the magnet under the head on the leaf's +y (push, secure) side, Unity local (0.72..0.97, 2.0..2.05, "
    "0.037..0.066). Hide the builder box; the Maglock intel subject (read from the workshop) has no real counterpart on "
    "the workshop side: the visible tells there are the reader, the security leaf and the armature's sex-bolt cap.",
    "SecurityPass ZoneTable contact boxes for the back door and the secure doors sit on the wall face 75 to 105 mm from "
    "the leaf, beyond a reed switch's gap: the model mounts the switch on the frame next to its magnet (back door under "
    "the head soffit on the corridor side; secure doors under the head stop on the secure side). Hide the builder boxes.",
    "LightingPass 'Keypad LED' emitter (z 13.854..13.86) stands 6 mm proud of the keypad face (z 13.86): move it to "
    "13.858..13.86 inside the model's LED bezel.",
    "New material slots: Steel_Painted_Worn needs a new art variant M_Steel_Painted_Worn (SteelPainted with the back-of-"
    "house wear mask: chips on arrises, hand polish, foot scuffs); Steel_Painted_Secure a variant at #5A5F66; Sign_Blue a "
    "Plastic tint #1F4E8C; Plastic_White maps to M_Contact, Plastic_Green to M_BreakGlass (both exist).",
    "Level ticket 'hinge roots 10 mm into the opening' (axis 30 mm from the jamb, latch gap 10 mm): the leaves and the "
    "iron sets keep their geometry (same slab about the same axis). Everything fixed to the wall but authored from the "
    "Door root moves -10 mm in local x and must be rebuilt: SM_Door_Frame_Timber_A, _Steel_A, _Security_A (stops, "
    "linings, architraves, strike and keeps, floor spring and top pivot stay on the axis), SM_Door_Maglock_A and the "
    "placements of SM_Door_Contact_A and both readers. With a 10 mm latch gap the latch tongue (14.5 mm), deadbolt "
    "(16 mm) and multipoint bolts (15 mm) of the iron sets reach 4.5 to 6 mm into the latch lining: they shorten to 8 mm, "
    "and the secure latch-edge guard ends at local x 1.065. The swing check then clears the reveal (25 mm half thickness "
    "against 30 mm).",
    "Level ticket 'swingAway off on stopped doors': no model change; the leaves open towards -y as the schedule says.",
    "Level ticket 'SecurityPass boxes to the art positions': the Maglock boxes, the three contact boxes and the keypad "
    "LED move to where SM_Door_Maglock_A, SM_Door_Contact_A and the keypad's LED bezel are; the models need no change.",
    "Level ticket 'staff room door rehung into the staff room' (or hinged at its north end): only placements change: "
    "leaf, frame, passage set and their stop side turn with the new Door root (the passage set is the same both faces).",
    "GDD ticket 'keypad side': no model change; the keypad follows SecurityPass.KeypadCentre.",
]
DECISIONS = [
    "Hanging: centre-hung pivots (top pivot + floor spring) on every leaf: the builder's hinge axis is at mid-thickness "
    "of the leaf edge, and a pivot set is the only real hanging with its axis there (as batch 01's front door).",
    "Every door is self-closing on its floor spring: card doors must relock, the stair and utility doors are fire "
    "doors, and a commercial fit-out closes the rest too.",
    "Swing direction: towards -y, away from the LightingPass stops (the only way a stopped leaf can open).",
    "Card doors: electric sashlock powered through an electrified top pivot (no door loop to animate), key-override "
    "cylinder on both faces: the pick (tool) is plausible from both sides, as the GDD's card rule needs.",
    "Readers on both faces of every card door (reader-in/reader-out), because a card lock holds from both sides.",
    "Secure doors: steel-sheeted leaf on security screws, three-point lock with three visible keeps, security levers on "
    "backplates, anti-drill escutcheons; the builder gives every leaf 50 mm, so 'thicker' reads from the sheeting, the "
    "20 mm frame returns and the furniture, not from the slab.",
    "Maglock and door contacts on the protected side, as an installer fits them; the stockroom and strong room magnets are "
    "on the secure side of each door (push side), the back door contact on the corridor side.",
    "Back door: key and pull handle outside only, thumb turn and lever inside only: the one-sided lock reads on its faces.",
    "No code lock is on any door in L1: the keypad by the back door is the alarm keypad (built here with the door it "
    "serves), not a door lock.",
    "Break-glass units built here with the maglock doors they release (emergency door release is part of a maglocked "
    "door set); batch 04 keeps the other security devices.",
    "Finish by zone: veneer leaf and hardwood frame front of house (consultation, staff door), worn painted steel back "
    "of house, secure and exterior leaves at the light end of painted steel (#5A5F66, a new class so the approved frames "
    "and batch 01 keep #4A4F55); one stainless for all ironmongery.",
    "Security levels read apart at 2.5 m by what a building uses: never-locking doors = no latch at all, push plate and "
    "pull handle (fire-door disc on the fire doors); card level 1 = lever, slim mullion reader, name plate; card level 2 "
    "= the manager's office in a veneered leaf and hardwood frame (offices get the better door), square reader on a "
    "white back box with a '2' zone label, PRIVATE plate; secure = galvanised steel sheeting on security screws, "
    "stainless latch guard, big secure sign, level 2 reader, armature caps. The consultation door keeps the approved "
    "passage levers (front of house, latching).",
    "Name plates (WORKSHOP / STAFF ONLY, PRIVATE / OFFICE) on the corridor faces of the card doors, as the review's batch "
    "point 4 suggests; same engraved system as the Staff Only sign.",
]


# ---------------------------------------------------------------- refit: doors against each other, the level data file

def _moving(d, models):
    pts, boxes = [], []
    for model, local, parent in door_parts(d, models):
        if parent != "Pivot":
            continue
        pts += [local @ v.co for v in model.obj.data.vertices]
        boxes += [_aabb(mn, mx, local) for mn, mx, _ in model.boxes]
    return pts, boxes


def pair_check(models, step=5.0, tol=0.0003):
    """Every two doors whose swings can reach each other, every pair of angles 0..90: the moving parts of one against
    the moving parts of the other (the staff room door against the back door is the case the review found)."""
    import numpy as np
    data = {d["name"]: (d, _moving(d, models)) for d in DOORS}
    out = []
    names = list(data)
    angles = [step * k for k in range(int(round(90 / step)) + 1)]
    for i, na in enumerate(names):
        for nb in names[i + 1:]:
            da, (pa, ba) = data[na]
            db, (pb, bb) = data[nb]
            ha, hb = door_hinge(da)[0], door_hinge(db)[0]
            if abs(ha[1] - hb[1]) > 0.5 or math.hypot(ha[0] - hb[0], ha[2] - hb[2]) > 2.4:
                continue
            worst = 0.0
            PA = np.array([[p.x, p.y, p.z, 1.0] for p in pa])
            PB = np.array([[p.x, p.y, p.z, 1.0] for p in pb])
            for a in angles:
                MA = door_matrix(da) @ Matrix.Rotation(-math.radians(a), 4, "Z")
                for b in angles:
                    MB = door_matrix(db) @ Matrix.Rotation(-math.radians(b), 4, "Z")
                    for P, M1, M2, boxes in ((PA, MA, MB, bb), (PB, MB, MA, ba)):
                        T = np.array(M2.inverted() @ M1)
                        Q = (P @ T.T)[:, :3]
                        for mn, mx in boxes:
                            lo = np.array(mn) + tol
                            hi = np.array(mx) - tol
                            inside = np.all((Q > lo) & (Q < hi), axis=1)
                            if inside.any():
                                q = Q[inside]
                                depth = float(np.minimum(q - lo, hi - q).min(axis=1).max())
                                worst = max(worst, depth)
            out.append({"doors": [na, nb], "angles": "0 to 90 each, every 5 deg", "max_depth_mm": round(worst * 1000, 1),
                        "clear": worst == 0.0})
    return out


def _ulocal(mt):
    t = mt.to_translation()
    yaw = round(-math.degrees(mt.to_euler().z), 1)
    return [round(v, 4) for v in geo.blender_to_unity(t)], ((yaw + 180.0) % 360.0) - 180.0


DEVICE_BUILDER = {
    "SM_Door_Maglock_A": "Doors/{door}/Maglock (SecurityPass.MaglockTable magnet box)",
    "SM_Door_Contact_A": "Level/Security/Alarm/{door} Contact (SecurityPass.ZoneTable box)",
    "SM_Device_Keypad_Alarm_A": "Level/Security/Alarm/Keypad (SecurityPass.KeypadCentre box)",
    "SM_Device_BreakGlass_A": "Level/Security/Alarm/Break Glass {room} (SecurityPass.MaglockTable, unchanged)",
    "SM_Door_Sign_StaffOnly_A": "Staff Only Sign (ArtPass.StaffSign; remove the printed box)",
}


def write_refit_json(models, swing, pairs, path):
    doors = []
    for d in DOORS:
        dm = door_matrix(d)
        pos, yaw = door_hinge(d)
        pos0, yaw0 = door_hinge({**d, "rehung": False}, offset=0.0)
        a, b = d["centre"] - 0.55, d["centre"] + 0.55
        entry = {
            "name": d["name"], "builder_object": f"Level/Doors/{d['name']}",
            "opening": {"storey_floor_y": d["fy"], "wall_along": "x" if d["along_x"] else "z", "wall_line": d["line"],
                        "from": round(a, 4), "to": round(b, 4), "head": 2.1},
            "hinge_root_builder": [round(v, 4) for v in pos0], "yaw_builder": yaw0,
            "hinge_root": [round(v, 4) for v in pos], "yaw": yaw,
            "rehung": bool(d.get("rehung")),
            "leaf_collider": {"center_local": [0.53, 1.04, 0.0], "size": [1.06, 2.06, 0.05], "note": "as BuildDoor"},
            "swing": {"open_angle": 90.0, "swing_away": False, "opens_into": d["faces"][0],
                      "stop_side_room": d["faces"][1],
                      "rule": "Door.Open always targets +openAngle: the leaf turns about the root's up axis from local "
                              "+x towards local -z, away from the stops; it never opens the other way"},
            "stops_local": {"Stop Hinge": {"min": [JAMB_H, 0.0, STOP_IN], "max": [0.015, 2.055, STOP_OUT]},
                            "Stop Latch": {"min": [1.045, 0.0, STOP_IN], "max": [JAMB_L, 2.055, STOP_OUT]},
                            "Stop Head": {"min": [JAMB_H, 2.055, STOP_IN], "max": [JAMB_L, HEAD, STOP_OUT]}},
            "lock": d["lock"], "alarmed": d["alarmed"], "models": [], "devices": [],
            "swing_check": swing[d["name"]]["summary"],
        }
        for model, local, parent in door_parts(d, models):
            lp, ly = _ulocal(local)
            wp, wy = unity_pose(dm @ local)
            rec = {"model": model.name, "parent": "Pivot" if parent == "Pivot" else "root",
                   "local_position": lp, "local_yaw": ly, "world_position": list(wp), "world_yaw": wy}
            if model.name.startswith(("SM_Door_Leaf", "SM_Door_Iron", "SM_Door_Frame")) or parent == "Pivot":
                entry["models"].append(rec)
            if not model.name.startswith(("SM_Door_Leaf", "SM_Door_Iron", "SM_Door_Frame")):
                pts = [geo.blender_to_unity(tuple(dm @ local @ v.co)) for v in model.obj.data.vertices]
                rec["world_min"] = [round(min(p[i] for p in pts), 4) for i in range(3)]
                rec["world_max"] = [round(max(p[i] for p in pts), 4) for i in range(3)]
                room = d["faces"][1]
                rec["builder_object"] = DEVICE_BUILDER.get(model.name, "none: render only, new").format(
                    door=d["name"], room=room)
                entry["devices"].append(rec)
        if d.get("keypad"):
            entry["devices"].append({"name": "Keypad LED", "builder_object": "LightingPass 'Keypad LED' emitter",
                                     "world_min": [5.02, 1.464, 13.859], "world_max": [5.04, 1.474, 13.8595],
                                     "note": "in front of the keypad model's LED bezel (it was 6 mm proud, at x 5.12)"})
        if d["name"] == "Front Door":
            entry["devices"].append({"name": "Front Door Contact", "builder_object": "Level/Security/Alarm/Front Door "
                                     "Contact", "world_min": [4.9, 2.13, 0.1], "world_max": [5.1, 2.19, 0.13],
                                     "note": "unchanged: sits on the refitted head architrave (top 2.13)"})
        doors.append(entry)
    data = {
        "file": "Art/Export/level_door_refit.json, written by Art/Blender/Batch02_Doors/build.py (refit of 26-11-2026)",
        "convention": "Unity world metres: x east, y up, z north. yaw = the Door root's Quaternion.Euler(0, yaw, 0) in "
                      "degrees. Door-local axes as JewellerBuilder.BuildDoor/LevelKit.Flap: origin on the hinge axis at "
                      "floor level, x along the closed leaf from the hinge, y up, z through the leaf; the stops lie on "
                      "the leaf's +z face and the leaf opens towards -z. Models: parent 'Pivot' turns with the leaf, "
                      "'root' is fixed to the Door root; local_position and local_yaw are in the Door root's space. "
                      "Devices give their world bounds; builder_object names the box they replace.",
        "hinge_root_offset": OFF,
        "hinge_root_rule": "hinge_root = BuildDoor's root (a + 0.02 along the wall) moved hinge_root_offset into the "
                           "opening: the axis is 30 mm from the hinge jamb, the latch gap 10 mm; the leaf collider is "
                           "unchanged. LightingPass stops: hinge stop from the hinge jamb, latch stop to the latch jamb "
                           "(stops_local), no longer LeafGap 0.02 on both sides.",
        "staff_room_door": "Rehung into the staff room: hinge root at the north end of its opening (3.5, 0, 13.52), "
                           "yaw 90, opens west into the staff room, stops on the corridor face. Clear of the kitchen "
                           "counter and the back door at every angle (pair_check).",
        "doors": doors,
        "pair_check": pairs,
    }
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=2)


# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    sets_only = "--sets-only" in argv
    types_only = "--types-only" in argv
    views_only = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    refit = "--refit" in argv
    out = os.path.join(REPO, "Builds", "art-review", BATCH, "round3_refit" if refit else f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    materials = MAT.build_all()
    set_coll = bpy.data.collections.new("Set")
    scene.collection.children.link(set_coll)
    _, building_boxes = L1.build_building(set_coll, materials, [])
    set_coll.hide_render = True
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    models = build_models()
    b01 = batch01_front_models()
    all_models = models + b01
    record_placements(all_models)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    metrics = {}
    for m in models:
        X.finish(m, coll, materials)
        if WV in m.slots:
            grain_along_length(m.obj)
        path = X.export_fbx(m, export_dir)
        e = X.metrics(m, path, REPO)
        if m.name.startswith("SM_Door_Iron"):
            e["projection_beyond_leaf_slab_mm"] = projections(m, LEAF_FOOT)
        elif m.footprint is not None:
            e["projection_beyond_footprint_mm"] = projections(m, m.footprint)
        metrics[m.name] = e
        log(f"{m.name}: {e['triangles']} tris, slots {e['material_slots']}, size {e['bounds_unity']['size']}, "
            f"footprint {e['footprint'].get('match')} (core dev {e['footprint'].get('core_max_deviation_mm')} mm), "
            f"open edges {e['open_edges']}, placements {len(e['placements'])}")
    for m in b01:
        X.finish(m, coll, materials)
        m.obj.hide_render = True
    swing = swing_check(all_models, building_boxes)
    for name, r in swing.items():
        log(f"swing {name}: {r['summary']}")
    pairs = pair_check(all_models)
    for p in pairs:
        log(f"pair {p['doors']}: max depth {p['max_depth_mm']} mm")
    write_refit_json(all_models, swing, pairs, os.path.join(REPO, "Art", "Export", "level_door_refit.json"))
    blend = os.path.join(HERE, BATCH + ".blend")
    views, extra = {}, {"integration": INTEGRATION, "decisions": DECISIONS, "door_schedule": schedule(all_models),
                        "swing_check": swing, "pair_check": pairs, "exposure_fixed": EXPOSURE,
                        "hinge_root_offset": OFF}
    if not no_render:
        device = R.setup_cycles(scene, samples=96)
        log(f"cycles device {device}")
        studio_coll, cove, lights = RV.studio(scene, materials)
        if refit:
            extra["door_types"] = render_types(scene, all_models, materials, out, log, cove, lights, refit=True)
        if not sets_only and not types_only and not refit:
            sel = [m for m in models if only is None or m.name == only]
            for m in models:
                m.obj.hide_render = m not in sel
            # Wall- and head-mounted devices are authored on their mounting face, partly below z 0: lift each one
            # onto the studio floor for its own views (the object only; placements use the mesh as authored).
            lifts = {}
            for m in models:
                low = min(v.co.z for v in m.obj.data.vertices)
                if low < 0 or (low > 0.5 and m.tag != "leaf"):
                    lifts[m.name] = (-low, m.close_target_z)
                    m.obj.data.transform(Matrix.Translation((0, 0, -low)))
                    high = max(v.co.z for v in m.obj.data.vertices)
                    m.close_target_z = high / 2
            views = RV.model_views(scene, sel, out, log, cove, lights)
            if only is None:
                extra["contact_sheet"] = RV.contact_sheet(scene, models, metrics, out, log, materials, cove, lights)
            for m in models:
                if m.name in lifts:
                    m.obj.data.transform(Matrix.Translation((0, 0, -lifts[m.name][0])))
                    m.close_target_z = lifts[m.name][1]
        if only is None and not sets_only and not refit:
            extra["door_types"] = render_types(scene, all_models, materials, out, log, cove, lights)
        if only is None and not types_only and not refit:
            studio_coll.hide_render = True
            for m in models:
                m.obj.hide_render = True
            tc = bpy.data.collections.get("Types")
            if tc:
                tc.hide_render = True
            extra["sets"] = render_set(scene, set_coll, all_models, materials, out, log, views_only)
    for o in scene.objects:
        o.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    mpath = os.path.join(out, "metrics.json")
    if os.path.isfile(mpath) and (only or sets_only or types_only or views_only):
        old = json.load(open(mpath, encoding="utf-8"))
        for k in ("views", "sets", "door_types", "contact_sheet"):
            if k in old and k not in extra and not (k == "views" and views):
                extra[k] = old[k]
        if only and views:
            merged = old.get("views", {})
            merged.update(views)
            views = merged
        elif not views:
            views = old.get("views", {})
        if views_only and "sets" in old and "sets" in extra:
            merged = old["sets"]
            merged.update(extra["sets"])
            extra["sets"] = merged
    RV.write_metrics(mpath, BATCH, round_no, metrics, views, extra)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


if __name__ == "__main__":
    main()
