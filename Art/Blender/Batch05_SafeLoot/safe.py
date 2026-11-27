"""Batch05: the strong room safe.

The safe is a freestanding EN 1143-1 Grade III value safe of the late 1990s, the grade a small independent high-street
jeweller is insured on (Grade III cover in Europe runs to the order of a few hundred thousand euros of valuables
overnight; the L1 take is the slice of stock the game counts). Single door on two external hinges, a three-sided
bolt mechanism (four round bolts on the lock side, two up, two down) driven by a turning lever handle, welded dead
bolts on the hinge side, one mechanical three-wheel combination lock (EN 1300 class B: Grade III needs only one lock,
and the game opens it by code or drill), a glass relocker and a hardplate in front of the lock case. Body and door are
multi-walled steel filled with armour composite. Two anchor bolts through the cavity floor fix it to the slab.

Dimensions: 1600 x 750 x 630 mm (H x W x D) outside, 1430 x 580 x 380 mm inside, three shelves, external hinges,
handle standing 65 mm off the door, opening angle 180 degrees, two floor anchoring bushes: the published data of a
current Grade III safe of this height (MUELLER EN III-160, 100843.00: mueller-safe.de product page); 1120 kg. No maker
mark is modelled. The builder's `Safe` box (JewellerBuilder.BuildProps: 0.8 x 1.6 x 1.0 m, Unity x 9.0 to 9.8, z 12.8
to 13.8) is wider and deeper than any single-door safe of this height found (600 to 850 mm wide, 560 to 725 mm deep);
the model keeps the real size and stands in the box with its door face on the box's front (x 9.0) and its south side
on the box's south face (z 12.8, where SecurityPass hangs the seismic detector). Level ticket in metrics.json.

Round 2: no tray stand (review ruling); the three trays lie on the middle shelf inside the safe.
"""

import math

from mathutils import Matrix, Vector

import common5 as K
from common5 import (AC, GL, GV, PD, PSI, PSW, PW, FF, RG, SS, TSD, S, Tool, mm)

# ---- outside and inside (model frame: front face on y = -D/2, x across, z up; origin = plan centre on the floor)
W, D, H = 0.750, 0.630, 1.600
YF, YB = -D / 2, D / 2
PLINTH = 0.060
CAV_X, CAV_Y0, CAV_Y1, CAV_Z0, CAV_Z1 = 0.290, -0.195, 0.185, 0.120, 1.545      # 580 x 380 x 1425 inside
# door opening: front zone (the door's front slab) and rear zone (the stepped rear body)
OF_X, OF_Z0, OF_Z1, Y_STEP = 0.318, 0.120, 1.545, -0.255
OR_X, OR_Z0, OR_Z1 = 0.290, 0.149, 1.516
# door (closed, model frame)
DF_X, DF_Z0, DF_Z1 = 0.315, 0.123, 1.542          # front slab, 60 mm
DR_X, DR_Z0, DR_Z1, DR_Y1 = 0.287, 0.151, 1.514, -0.197   # rear body, 58 mm
HINGE = Vector((-0.343, -0.338, 0.0))              # hinge axis (vertical), 23 mm in front of the face
HINGE_Z = (0.300, 1.360)
DIAL = Vector((0.0, YF, 1.200))                    # combination dial centre on the door face
HANDLE = Vector((0.200, YF, 1.000))                # lever handle hub
HOLE = Vector((0.090, YF, 1.230))                  # drill point: lock side, 95 mm from the dial centre
HOLE_D, HOLE_DEPTH = 0.0085, 0.040                 # the 8 mm bit's hole; 6 mm plate, 28 mm fill, 6 mm hardplate
MOUNT_DROP = 0.1375                                # batch 08 drill: Mount_Point 137.5 mm from the bit axis
BOLT_R, BOLT_TRAVEL = 0.014, 0.030
SIDE_BOLTS_Z = (0.330, 0.660, 0.990, 1.320)
TOPBOT_BOLTS_X = (-0.150, 0.150)
BOLT_Y = -0.226
SHELF_Z = (0.470, 0.840, 1.190)
DOOR_SWING_MAX = 105.0
# hand wear on the door face: a smoothness polish round the dial ring and the rose, and short key-bunch scratches
# (arcs 20 to 40 mm, 0.6 mm wide, bare steel) below and right of the dial and right of the rose
SCRATCHES = [(Vector((0.0, 1.2)), 0.060, -15, -45), (Vector((0.0, 1.2)), 0.066, -50, -80), (Vector((0.0, 1.2)), 0.072, -28, -52),
             (Vector((0.0, 1.2)), 0.063, -85, -110), (Vector((0.2, 1.0)), 0.048, 25, -10), (Vector((0.2, 1.0)), 0.056, -20, -50)]                             # opening angle used for the open state (the north wall stops it near 110)
REFERENCE = [
    dict(what="outside height x width x depth", ref_m=[1.600, 0.750, 0.630],
         source="MUELLER EN III-160 (100843.00), EN 1143-1 Grade III: 1600 x 750 x 630 mm outside (mueller-safe.de); "
                "no maker mark on the model", key="outside"),
    dict(what="inside height x width x depth", ref_m=[1.430, 0.580, 0.380], source="same: 1430 x 580 x 380 mm inside",
         key="inside"),
    dict(what="handle projection off the door", ref_m=0.065, source="same: handle protruding 65 mm", key="handle"),
    dict(what="door thickness", ref_m=0.120, source="Wolfgang Guembel Tresorbau, Grade III GEW 3: three-walled door 120 mm",
         key="door"),
    dict(what="drill base on the door (batch 08 drill)", ref_m=[0.195, 0.070],
         source="Art/Export/Batch08_ToolsGear/metrics.json: magnet base 195 x 70 mm, Mount_Point 137.5 mm below the bit",
         key="drill_base"),
]


def _door_local(p):
    return Vector(p) - HINGE


def safe():
    t = Tool("SM_Safe_A", "Safe", "Strong room safe: freestanding EN 1143-1 Grade III value safe of the late 1990s, "
             "single door on two external hinges, three-sided boltwork on a turning lever handle, welded hinge-side "
             "dead bolts, mechanical three-wheel combination lock with a hardplate and a glass relocker, two floor "
             "anchors, three shelves with felt; repainted once, decades of hands and key bunches round the dial and "
             "handle, chipped at the base, dust on top. GDD 8 / LEVEL_JEWELLER: tier 3, code or drill (45 s), Z7 "
             "seismic", REFERENCE)
    body = t.part("Body", note="body: double-walled steel shell, front frame with the stepped door rebate, bolt keeps, "
                               "light interior, three shelves on pegs, felt, two anchor bolts, recessed plinth")
    door = t.part("Door", loc=tuple(HINGE),
                  motion=dict(kind="rotate", axis=(0, 0, 1), travel_deg=[0, -180],
                              note="hinge axis vertical, 23 mm in front of the face at the north (left) edge; 0 shut, "
                                   "negative opens (clockwise seen from above); free in the room to about -110 where "
                                   "the door meets the north wall; the open state is shown at -105"))
    face = t.part("Door_Face", parent=door, loc=(0, 0, 0),
                  note="door front plate as built (the intact state)")
    face_d = t.part("Door_Face_Drilled", parent=door, loc=(0, 0, 0), hidden=True,
                    note="drilled state: the same plate with the 8.5 mm hole through 6 mm plate, 28 mm armour fill and "
                         "the 6 mm hardplate, the relocker glass at the bottom; shown in place of Door_Face once the "
                         "drill has worked (ArtPass.DrillScars)")
    dmg = t.part("Drill_Damage", parent=door, loc=(0, 0, 0), hidden=True,
                 note="drilled state: swarf curls at the hole, chips held by the magnetised door, paint scraped where "
                      "the magnet base sat")
    chips = t.part("Drill_Chips_Floor", loc=(0, 0, 0), hidden=True, note="drilled state: chips on the floor below")
    dl = _door_local(DIAL)
    dial = t.part("Dial", parent=door, loc=tuple(dl),
                  motion=dict(kind="rotate", axis=(0, -1, 0), travel_deg=[-360, 360],
                              note="combination dial, free both ways; 100 graduations, 3.6 degrees each"))
    hl = _door_local(HANDLE)
    handle = t.part("Handle", parent=door, loc=tuple(hl),
                    motion=dict(kind="rotate", axis=(0, 1, 0), travel_deg=[0, 90],
                                note="0 locked (lever to the lock side), 90 unlocked (lever down; clockwise seen "
                                     "from the front); 90 degrees withdraw the bolts 30 mm"))
    side = t.part("Bolts_Side", parent=door, loc=(DR_X - HINGE.x, BOLT_Y - HINGE.y, 0.0),
                  motion=dict(kind="slide", axis=(1, 0, 0), travel_m=[-BOLT_TRAVEL, 0.0],
                              note="four 28 mm round bolts on the lock edge; 0 thrown (as exported, locked), -0.030 "
                                   "withdrawn by the handle"))
    top = t.part("Bolts_Top", parent=door, loc=(-HINGE.x, BOLT_Y - HINGE.y, DR_Z1),
                 motion=dict(kind="slide", axis=(0, 0, 1), travel_m=[-BOLT_TRAVEL, 0.0],
                             note="two bolts up into the head; 0 thrown, -0.030 withdrawn"))
    bot = t.part("Bolts_Bottom", parent=door, loc=(-HINGE.x, BOLT_Y - HINGE.y, DR_Z0),
                 motion=dict(kind="slide", axis=(0, 0, -1), travel_m=[-BOLT_TRAVEL, 0.0],
                             note="two bolts down into the sill; 0 thrown, -0.030 withdrawn"))

    _body(body)
    _door(door)
    _face(face, drilled=False)
    _face(face_d, drilled=True)
    _damage(dmg)
    _floor_chips(chips)
    _dial(dial)
    _handle(handle)
    _bolts(side, top, bot)
    # vertices for the wear mask on the big flat faces: a coarse grid round the dial and the handle, bands at the base

    # ---- empties
    mount = HOLE - Vector((0.0, 0.0, MOUNT_DROP))
    # the drill's own frame on the door: drill x = model +x... its y (base to bit) up, its z out of the door (-y);
    # its Mount_Point (magnet face centre, normal its -z) lands here with the same rotation
    r_drill = K.basis((1, 0, 0), (0, 0, 1), (0, -1, 0))
    t.empty("Mount_Point", tuple(mount), parent=door, rot3=r_drill,
            note="magnetic drill base centre on the door face: align SM_Tool_Drill_Mag_A's Mount_Point to this empty "
                 "(same rotation: drill +y up the door, drill +z out of the face); the bit axis then meets the door at "
                 "Drill_Scar. 195 x 70 mm of flat plate below the drill point, clear of the dial ring and the handle")
    t.empty("Drill_Scar", tuple(HOLE), parent=door, rot3=K.basis((1, 0, 0), (0, 0, 1), (0, -1, 0)),
            note="drill point and scar decal anchor on the door face, its +z the face normal: lock side, 95 mm from the "
                 "dial centre (90 mm towards the bolts, 30 mm up); replaces ArtPass.DrillScars' face-centre point")
    t.empty("Dial_Point", tuple(DIAL + Vector((0, -0.034, 0))), parent=door, note="front of the dial knob (code prompt)")
    t.empty("Handle_Point", tuple(HANDLE + Vector((0.085, -0.065, 0))), parent=handle, note="lever grip")
    t.checks.update(outside=(H, W, D), inside=(CAV_Z1 - CAV_Z0, 2 * CAV_X, CAV_Y1 - CAV_Y0), handle=0.053 + 0.012,
                    door=(DR_Y1 - YF), drill_base=(0.195, 0.070))

    def wear(part, p, n, conv):
        r = g = b = 0.0
        w = 0.0
        dd = (Vector((p.x, p.z)) - Vector((DIAL.x, DIAL.z))).length
        dh = (Vector((p.x, p.z)) - Vector((HANDLE.x, HANDLE.z))).length
        on_face = p.y < YF + 0.001
        if part in ("Body", "Door", "Door_Face", "Door_Face_Drilled"):
            chrome = part == "Door" and on_face and (dd < 0.052 or dh < 0.037)
            r = (0.10 if chrome else 0.30) * conv
            if chrome:
                g = 0.6
            if p.z < 0.15 and conv > 0.2:                    # chips on the plinth and base arrises
                r = max(r, 0.95 * conv)
            if p.z < PLINTH + 0.004 and n.z < 0.5:          # mop and shoe scuffs on the plinth
                r = max(r, 0.5)
                w = 0.25 * conv
            if n.z > 0.85 and p.z > H - 0.003:              # dust on top, thicker towards the back
                b = 0.45 + 0.35 * min(1.0, max(0.0, (p.y + 0.3) / 0.6))
            if part.startswith("Door_Face") and n.y < -0.8 and abs(p.y - YF) < 0.0005:
                # hands: a smoothness-only polish 60 to 80 mm round the dial ring and the rose (no albedo change)
                g = max(K.ramp(dd, [(0.050, 0.6), (0.075, 0.45), (0.095, 0.0)]),
                        K.ramp(dh, [(0.035, 0.6), (0.060, 0.45), (0.088, 0.0)]))
                if part == "Door_Face_Drilled":
                    dho = (Vector((p.x, p.z)) - Vector((HOLE.x, HOLE.z))).length
                    t_ = K.ramp(dho, [(0.010, 1.0), (0.013, 0.0)])     # paint ground off round the bore
                    w = max(w, t_)
                    r = 0.0 if dho < 0.020 else r
                    mz = HOLE.z - MOUNT_DROP                            # magnet base footprint: pressed glossy inside
                    if abs(p.x - HOLE.x) <= 0.0336 and abs(p.z - mz) <= 0.0961:
                        g = max(g, 0.7)
                        r = 0.0
            if part == "Body" and n.y < -0.8 and abs(p.x) > OF_X - 0.004 and abs(p.x) < OF_X + 0.03:
                r = max(r, 0.5 * conv + 0.25)                # the door rubs the frame's arrises
        elif part == "Dial":
            g = 0.95
            r = 0.10 * conv
        elif part == "Handle":
            g = 0.9 * K.zone(p, HANDLE + Vector((0.09, -0.06, 0)), 0.05, 1.0)
            r = 0.10 * conv
        elif part.startswith("Bolts"):
            r = 0.12 * conv
            g = 0.25
        elif part == "Drill_Damage":
            r = 0.3 * conv
        return (r, g, b, w)

    t.wear = wear
    t.lods = True
    t.front = Vector((0, -1, 0))
    t.sides = [("open", Vector((0, -1, 0)))]
    return t


# ---------------------------------------------------------------- body

def _body(p):
    p.tool_frame()
    out = {"-x": PSW, "+x": PSW, "-y": PSW, "+y": PSW, "+z": PSW, "-z": PSW}

    def faces(**kw):
        f = dict(out)
        f.update(kw)
        return f

    # recessed plinth (mop scuffs and chips are on it)
    K.box(p, (-W / 2 + 0.015, YF + 0.015, 0.0), (W / 2 - 0.015, YB - 0.015, PLINTH), PSW, bevel=0.002, skip=("-z",))
    # the shell: one bevelled block with the door rebate, the cavity and the bolt keeps cut out of it (no seams on the
    # outside); cut faces take the cutter's paint: reveal round the door outside, cavity and rebate inside
    def shell(m):
        m.box((-W / 2, YF, PLINTH), (W / 2, YB, H), PSW, bevel=0.004)

    def rebate_front(m):
        m.box((-OF_X, YF - 0.01, OF_Z0), (OF_X, Y_STEP, OF_Z1), PSW)

    def rebate_rear(m):
        m.box((-OR_X, Y_STEP - 0.001, OR_Z0), (OR_X, CAV_Y0 + 0.001, OR_Z1), PSI, faces={"-y": PSW})

    def cavity(m):
        m.box((-CAV_X, CAV_Y0, CAV_Z0), (CAV_X, CAV_Y1, CAV_Z1), PSI)

    def keeps(m):
        for sx in (-1, 1):
            for z in SIDE_BOLTS_Z:
                xi = OR_X * sx
                m.cyl((xi - sx * 0.002, BOLT_Y, z), (xi + sx * 0.030, BOLT_Y, z), BOLT_R + 0.0015, PD, segs=8)
        for zk, sz in ((OR_Z1, 1), (OR_Z0, -1)):
            for x in TOPBOT_BOLTS_X:
                m.cyl((x, BOLT_Y, zk - sz * 0.002), (x, BOLT_Y, zk + sz * 0.032), BOLT_R + 0.0015, PD, segs=8)
    K.boolean_many(p, shell, [rebate_front, rebate_rear, cavity, keeps])
    # shelves: 2 mm sheet folded to a 20 mm front edge, felt on top, four pegs each
    for z in SHELF_Z:
        K.box(p, (-CAV_X + 0.004, CAV_Y0 + 0.012, z - 0.020), (CAV_X - 0.004, CAV_Y1 - 0.006, z), PSI, bevel=0.0015)
        K.box(p, (-CAV_X + 0.010, CAV_Y0 + 0.020, z), (CAV_X - 0.010, CAV_Y1 - 0.012, z + 0.003), FF)
        for x in (-CAV_X, CAV_X - 0.005):
            for y in (CAV_Y0 + 0.04, CAV_Y1 - 0.04):
                K.box(p, (x, y - 0.004, z - 0.030), (x + 0.005, y + 0.004, z - 0.020), SS)
        # the shelf's hanging front lip
        K.box(p, (-CAV_X + 0.004, CAV_Y0 + 0.010, z - 0.022), (CAV_X - 0.004, CAV_Y0 + 0.012, z + 0.0), PSI)
    # floor felt and two anchor bolts through the cavity floor into the slab (M12, washers)
    K.box(p, (-CAV_X + 0.010, CAV_Y0 + 0.020, CAV_Z0), (CAV_X - 0.010, CAV_Y1 - 0.012, CAV_Z0 + 0.003), FF)
    for x in (-0.170, 0.170):
        S.lathe(p, S.chamfered_cyl(0.017, CAV_Z0 + 0.003, CAV_Z0 + 0.006, 0.0008), SS, segs=12, at=Matrix.Translation((x, 0.060, 0)))
        S.plate(p, S.hexagon(0.019), CAV_Z0 + 0.006, CAV_Z0 + 0.014, SS, chamfer=0.0008,
                at=Matrix.Translation((x, 0.060, 0)))
        S.lathe(p, S.chamfered_cyl(0.0058, CAV_Z0 + 0.014, CAV_Z0 + 0.022, 0.0008), SS, segs=8,
                at=Matrix.Translation((x, 0.060, 0)))
    # body hinge leaves and lower knuckles (welded to the body's front left)
    for zc in HINGE_Z:
        K.box(p, (-W / 2 + 0.004, HINGE.y - 0.008, zc - 0.070), (HINGE.x - 0.004, YF, zc), PSW, bevel=0.0015)
        S.lathe(p, S.chamfered_cyl(0.020, zc - 0.075, zc - 0.002, 0.002), PSW, segs=10,
                at=Matrix.Translation((HINGE.x, HINGE.y, 0)))
    p.pop()


# ---------------------------------------------------------------- door

def _door(p):
    """The door's rear body (the stepped part inside the rebate), the inner cover plate, dead bolts, hinge knuckles,
    the rating plate, the dial's fixed index ring and the handle rose. The front slab is Door_Face (two states)."""
    p.tool_frame()
    K.box(p, (-DR_X, Y_STEP, DR_Z0), (DR_X, DR_Y1, DR_Z1), PSW, bevel=0.002,
          faces={"+y": PSI, "-x": PSW, "+x": PSW, "+z": PSW, "-z": PSW, "-y": PSW})
    # inner cover plate (hides the boltwork and the lock case) and its screws
    cx0, cx1, cz0, cz1 = -DR_X + 0.035, DR_X - 0.035, DR_Z0 + 0.035, DR_Z1 - 0.035
    K.box(p, (cx0, DR_Y1, cz0), (cx1, DR_Y1 + 0.003, cz1), PSI, bevel=0.0008)
    for x in (cx0 + 0.015, cx1 - 0.015):
        for z in (cz0 + 0.015, cz1 - 0.015):
            S.lathe(p, [(0.0, 0.0), (0.0055, 0.0), (0.0045, 0.0018), (0.0, 0.0026)], SS, segs=6,
                    at=K.clear_frame(Vector((x, DR_Y1 + 0.003, z)), (0, 1, 0)))
    # rating plate on the inside of the door, top: generic certification text, no maker
    px, pz = 0.0, cz1 - 0.090
    n_lbl = S.label(p, "EN 1143-1 GRADE III", 0.0095, GV, PD, 0.150, 0.020, 0.0008, resolution=1, width=0.130,
                    at=S.frame((px, DR_Y1 + 0.0031, pz + 0.018), (-1, 0, 0), (0, 0, 1)))
    print(f"rating plate label triangles {n_lbl}")
    for x in (-0.068, 0.068):
        for z in (pz + 0.024, pz - 0.010):
            S.lathe(p, [(0.0, 0.0), (0.0022, 0.0), (0.0, 0.0010)], SS, segs=6,
                    at=K.clear_frame(Vector((x, DR_Y1 + 0.0039, z)), (0, 1, 0)))
    # fixed index ring round the dial: 100 mm, chromed, index mark at 12 o'clock and the change index 45 degrees left
    at = K.clear_frame(DIAL, (0, -1, 0))
    K.lathe_ring(p, 0.040, 0.050, 0.0, 0.006, SS, segs=32, at=at, c=0.0015)
    for ang, h in ((90.0, 0.006), (135.0, 0.004)):
        a = math.radians(ang)
        c = Vector((math.cos(a) * 0.045, math.sin(a) * 0.045))
        tri = [(c.x + math.cos(a) * 0.004 - math.sin(a) * 0.0018, c.y + math.sin(a) * 0.004 + math.cos(a) * 0.0018),
               (c.x - math.cos(a) * 0.004, c.y - math.sin(a) * 0.004),
               (c.x + math.cos(a) * 0.004 + math.sin(a) * 0.0018, c.y + math.sin(a) * 0.004 - math.cos(a) * 0.0018)]
        tri = [tri[0], tri[2], tri[1]] if _ccw(tri) < 0 else tri
        S.plate(p, tri, 0.006, 0.0068, PW, at=at)
        _ = h
    # handle rose: 70 mm, chromed
    at = K.clear_frame(HANDLE, (0, -1, 0))
    S.lathe(p, [(0.0, 0.0), (0.035, 0.0), (0.035, 0.004), (0.031, 0.009), (0.020, 0.011), (0.0, 0.011)], SS, segs=24,
            at=at)
    # hinge-side dead bolts: welded, rear-engaging, 20 mm proud of the rear body's edge
    for z in SIDE_BOLTS_Z:
        S.lathe(p, S.chamfered_cyl(BOLT_R, -0.004, 0.020, 0.0025), SS, segs=8,
                at=S.axis_frame((-DR_X, BOLT_Y, z), (-DR_X - 1.0, BOLT_Y, z)))
    # door hinge leaves and upper knuckles, pin caps
    for zc in HINGE_Z:
        K.box(p, (HINGE.x + 0.004, HINGE.y - 0.008, zc + 0.002), (-DF_X + 0.030, YF, zc + 0.072), PSW, bevel=0.0015)
        S.lathe(p, S.chamfered_cyl(0.020, zc + 0.002, zc + 0.075, 0.002), PSW, segs=10,
                at=Matrix.Translation((HINGE.x, HINGE.y, 0)))
        S.lathe(p, [(0.0, zc + 0.075), (0.012, zc + 0.075), (0.012, zc + 0.080), (0.009, zc + 0.083), (0.0, zc + 0.083)],
                SS, segs=10, at=Matrix.Translation((HINGE.x, HINGE.y, 0)))
    p.pop()


def _face(p, drilled):
    """The door's front slab, 60 mm, built so its front face carries the hand wear in its own vertices: a constrained
    triangulation of the face with loops round the dial ring and the rose (the Wear mask's polish), and the key-bunch scratches cut in as thin strips of bare steel; 3 mm chamfer, sides, back.
    drilled: the 8.5 mm bore (1 mm bright chamfer, bare steel round it, 6 mm plate, 28 mm armour fill, 6 mm hardplate,
    the relocker glass at the bottom) and loops for the magnet base's footprint below it."""
    from mathutils.geometry import delaunay_2d_cdt
    p.tool_frame()
    c = 0.003
    u0, u1, v0, v1 = -DF_X + c, DF_X - c, DF_Z0 + c, DF_Z1 - c
    verts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    cons = [(0, 1), (1, 2), (2, 3), (3, 0)]
    polys = {}          # name -> list of closed polygons whose triangles take a slot

    def loop(cx, cz, r, n, phase=0.0, tag=None):
        b0 = len(verts)
        pts = [(cx + r * math.cos(phase + 2 * math.pi * i / n), cz + r * math.sin(phase + 2 * math.pi * i / n)) for i in range(n)]
        verts.extend(pts)
        cons.extend((b0 + i, b0 + (i + 1) % n) for i in range(n))
        if tag:
            polys.setdefault(tag, []).append(pts)
        return b0

    for r_ in (0.0505, 0.080):
        loop(DIAL.x, DIAL.z, r_, 24, phase=0.05)
    for r_ in (0.036, 0.072):
        loop(HANDLE.x, HANDLE.z, r_, 20, phase=0.07)
    for cen, rr, a0, a1 in SCRATCHES:
        n = 4
        inner = [(cen.x + (rr - 0.0003) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                  cen.y + (rr - 0.0003) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        outer = [(cen.x + (rr + 0.0003) * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                  cen.y + (rr + 0.0003) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        strip = inner + list(reversed(outer))
        b0 = len(verts)
        verts.extend(strip)
        cons.extend((b0 + i, b0 + (i + 1) % len(strip)) for i in range(len(strip)))
        polys.setdefault("scratch", []).append(strip)
    hole_r = HOLE_D / 2
    if drilled:
        b_hole = loop(HOLE.x, HOLE.z, hole_r, 16)
        loop(HOLE.x, HOLE.z, hole_r + 0.001, 16, tag="chamfer")
        loop(HOLE.x, HOLE.z, 0.010, 16, phase=0.2)
        loop(HOLE.x, HOLE.z, 0.018, 20, phase=0.1)
        mz = HOLE.z - MOUNT_DROP
        rect = []
        for ins in (0.0, 0.0015, 0.004):
            b0 = len(verts)
            verts.extend([(HOLE.x - 0.035 + ins, mz - 0.0975 + ins), (HOLE.x + 0.035 - ins, mz - 0.0975 + ins),
                          (HOLE.x + 0.035 - ins, mz + 0.0975 - ins), (HOLE.x - 0.035 + ins, mz + 0.0975 - ins)])
            cons.extend((b0 + i, b0 + (i + 1) % 4) for i in range(4))
            rect.append(verts[b0:b0 + 4])
        polys["foot_out"], polys["foot_in"] = [rect[0]], [rect[1]]
    ov, _, faces, orig, _, _ = delaunay_2d_cdt([Vector(v_) for v_ in verts], cons, [], 0, 1e-9)
    where = {}
    for k, origs in enumerate(orig):
        for o in origs:
            where.setdefault(o, k)

    def inside(pt, poly):
        hit = False
        for i in range(len(poly)):
            a_, b_ = poly[i], poly[(i + 1) % len(poly)]
            if (a_[1] > pt[1]) != (b_[1] > pt[1]) and a_[0] + (pt[1] - a_[1]) * (b_[0] - a_[0]) / (b_[1] - a_[1]) > pt[0]:
                hit = not hit
        return hit

    hole_set = set()
    if drilled:
        hole_set = {where[b_hole + i] for i in range(16)}
    fv = []
    for k, v_ in enumerate(ov):
        y = YF + (0.001 if k in hole_set else 0.0)
        fv.append(p._vert((v_.x, y, v_.y), True))
    for f in faces:
        a_, b_, c_ = f
        cen = (ov[a_] + ov[b_] + ov[c_]) / 3
        if cen.x < u0 or cen.x > u1 or cen.y < v0 or cen.y > v1:
            continue
        dh_ = (cen - Vector((HOLE.x, HOLE.z))).length
        if drilled and all(k in hole_set for k in (a_, b_, c_)):
            continue
        if (ov[b_] - ov[a_]).cross(ov[c_] - ov[a_]) < 0:
            b_, c_ = c_, b_
        slot = PSW
        if drilled and dh_ < hole_r + 0.001:
            slot = SS
        elif drilled and dh_ < 0.010:
            slot = SS
        elif any(inside(cen, poly) for poly in polys.get("scratch", [])):
            slot = SS
        elif drilled and inside(cen, polys["foot_out"][0]) and not inside(cen, polys["foot_in"][0]):
            slot = SS                          # the magnet base's rim scraped the paint to steel: a 1.5 mm outline
        # counter-clockwise in (x, z) faces -y, out of the door
        p.bm.faces.new((fv[a_], fv[b_], fv[c_])).material_index = p.slot(slot)
    # chamfer, sides and back: one closed solid with the triangulated face
    F = [fv[where[i]] for i in range(4)]
    Bf = [p._vert((x, YF + c, z), True) for x, z in ((-DF_X, DF_Z0), (DF_X, DF_Z0), (DF_X, DF_Z1), (-DF_X, DF_Z1))]
    Bb = [p._vert((x, Y_STEP, z), True) for x, z in ((-DF_X, DF_Z0), (DF_X, DF_Z0), (DF_X, DF_Z1), (-DF_X, DF_Z1))]
    sl = p.slot(PSW)
    for i in range(4):
        j = (i + 1) % 4
        p.bm.faces.new((F[i], Bf[i], Bf[j], F[j])).material_index = sl
        p.bm.faces.new((Bf[i], Bb[i], Bb[j], Bf[j])).material_index = sl
    p.bm.faces.new((Bb[3], Bb[2], Bb[1], Bb[0])).material_index = sl
    if drilled:
        # the bore: plate (bright), armour fill (dark grey), hardplate (bright), relocker glass at the bottom
        H0 = [fv[where[b_hole + i]] for i in range(16)]
        prev = H0
        for depth, slot in ((0.006, SS), (0.034, TSD), (HOLE_DEPTH, SS)):
            ring_ = [p._vert((HOLE.x + hole_r * math.cos(2 * math.pi * i / 16), YF + depth,
                              HOLE.z + hole_r * math.sin(2 * math.pi * i / 16)), True) for i in range(16)]
            for i in range(16):
                j = (i + 1) % 16
                p.bm.faces.new((prev[i], prev[j], ring_[j], ring_[i])).material_index = p.slot(slot)
            prev = ring_
        p.bm.faces.new(list(prev)).material_index = p.slot(GL)
    p.parts += 1
    p.pop()


def _ccw(pts):
    return sum((pts[(i + 1) % 3][0] - pts[i][0]) * (pts[(i + 1) % 3][1] + pts[i][1]) for i in range(3)) * -1


def _damage(p):
    """Swarf curls and chips at the drill hole (held by the magnetised door), paint scraped where the magnet base sat."""
    import random
    rng = random.Random(5)
    p.tool_frame()
    hx, hy, hz = HOLE
    # two flat helical ribbons of swarf curling out of the hole's lower edge and down the door, beside the bore
    for k, (side_, turns, rad) in enumerate(((1, 1.6, 0.0032), (-1, 1.25, 0.0026))):
        n = int(turns * 12)
        pts, ups = [], []
        start = Vector((hx + side_ * 0.0035, YF - 0.0012, hz - 0.0045))
        axis = Vector((side_ * 0.35, -0.25, -1.0)).normalized()          # the curl's axis: down, out and aside
        ref = axis.cross(Vector((0, 1, 0))).normalized()
        ref2 = axis.cross(ref)
        for i in range(n + 1):
            a = 2 * math.pi * i / 12
            cen = start + axis * (0.0035 * i / 12 * 1.0 + 0.002 * (i / n))
            off = ref * math.cos(a) * rad + ref2 * math.sin(a) * rad
            pts.append(tuple(cen + off - ref * rad))
            ups.append(tuple(-(off.normalized())))
        S.sweep(p, pts, S.rect(0.0015, 0.00018), SS, up=ups)
    # chips clinging round and below the hole
    for i in range(5):
        a = math.radians(rng.uniform(190, 350))
        rr = rng.uniform(0.008, 0.038)
        c = Vector((hx + rr * math.cos(a), YF - 0.0005, hz + rr * math.sin(a) - 0.006))
        p.push(Matrix.Translation(c) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Y"))
        p.box((-0.0018, -0.0004, -0.0004), (0.0018, 0.0004, 0.0004), SS)
        p.pop()
    p.pop()


def _floor_chips(p):
    import random
    rng = random.Random(9)
    p.tool_frame()
    for i in range(4):
        c = Vector((HOLE.x + rng.uniform(-0.07, 0.07), YF - rng.uniform(0.01, 0.16), 0.0))
        p.push(Matrix.Translation(c) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z"))
        p.box((-0.0018, -0.0004, 0.0), (0.0018, 0.0004, 0.0008), SS)
        p.pop()
    p.pop()


# ---------------------------------------------------------------- dial, handle, bolts

def _dial(p):
    """Combination dial in its own frame (origin on the door face at the dial centre, local -y out of the door):
    a black dial 78 mm with 100 graduations and the tens in white, on a chromed fluted knob 52 mm."""
    from mathutils.geometry import delaunay_2d_cdt
    at = K.clear_frame(Vector((0, 0, 0)), (0, -1, 0))
    p.push(at)
    # dial body: skirt 78 mm, 9 mm high; its top ring carries the print (graduations and figures as faces)
    outer, inner, centre = _dial_print(p, 0.0090)
    ring_b = [p._vert((0.0390 * math.cos(2 * math.pi * i / 32), 0.0390 * math.sin(2 * math.pi * i / 32), 0.0005), True)
              for i in range(32)]
    ring_m = [p._vert((0.0390 * math.cos(2 * math.pi * i / 32), 0.0390 * math.sin(2 * math.pi * i / 32), 0.0045), True)
              for i in range(32)]
    sl_d = p.slot(PD)
    for a_, b_ in ((ring_b, ring_m), (ring_m, outer)):
        for i in range(32):
            j = (i + 1) % 32
            p.bm.faces.new((a_[i], a_[j], b_[j], b_[i])).material_index = sl_d
    p.bm.faces.new(list(reversed(ring_b))).material_index = sl_d
    for i in range(32):                        # under the knob: a fan to the centre (covered by the knob's base)
        j = (i + 1) % 32
        p.bm.faces.new((inner[i], inner[j], centre)).material_index = sl_d
    # knob: 20 regular rounded flutes round the grip (80 points round, smooth shaded), domed chromed cap. Round 2
    # follow-up: flat-faced V flutes mirrored the room as a ring of hard black and white teeth at 0.3 m
    flutes = 20
    nsec = 4 * flutes
    sec = []
    for i in range(nsec):                      # scalloped: r follows a cosine, every edge under the smoothing angle
        a = 2 * math.pi * i / nsec
        r = 0.0246 + 0.0011 * math.cos(flutes * a)
        sec.append((r * math.cos(a), r * math.sin(a)))
    z0, z1 = 0.0094, 0.0285
    rings = []
    for z, s_ in ((z0, 1.0), (z1, 1.0)):
        rings.append([p._vert((x * s_, y * s_, z), True) for x, y in sec])
    sl = p.slot(SS)
    for a_, b_ in zip(rings, rings[1:]):
        for i in range(nsec):
            j = (i + 1) % nsec
            p.bm.faces.new((a_[i], a_[j], b_[j], b_[i])).material_index = sl
    p.bm.faces.new(list(reversed(rings[0]))).material_index = sl
    p.bm.faces.new(rings[-1]).material_index = sl
    S.lathe(p, [(0.0, z1), (0.0232, z1), (0.0205, z1 + 0.0024), (0.0, z1 + 0.0037)], SS, segs=32)
    p.pop()


def _dial_print(p, z):
    """100 graduations (every fifth longer) and the figures 0 to 90 in white on the black dial: printed as faces of one
    0.4 mm plate (a constrained triangulation of the outlines), so the print has no relief and nothing is coplanar."""
    import bpy
    from mathutils.geometry import delaunay_2d_cdt
    outlines = []
    r_out, r_in = 0.0372, 0.0250
    for i in range(100):
        a = math.pi / 2 - 2 * math.pi * i / 100
        L = 0.0040 if i % 5 else 0.0060
        w = 0.00045 if i % 5 else 0.0007
        r0, r1 = r_out - L, r_out - 0.0006
        c, s = math.cos(a), math.sin(a)
        tx, ty = -s * w / 2, c * w / 2
        outlines.append([(c * r0 - tx, s * r0 - ty), (c * r1 - tx, s * r1 - ty), (c * r1 + tx, s * r1 + ty),
                         (c * r0 + tx, s * r0 + ty)])
    # figures: font outlines, each placed upright on a ring at r 30 mm
    glyphs = []
    for k in range(10):
        body = str(k * 10)
        cu = bpy.data.curves.new("dial", "FONT")
        cu.body = body
        cu.size = 0.0050
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.resolution_u = 2
        cu.fill_mode = "NONE"
        ob = bpy.data.objects.new("dial", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        a = math.pi / 2 - 2 * math.pi * (k * 10) / 100
        rr = 0.0280
        rot_ = a - math.pi / 2
        cs, sn = math.cos(rot_), math.sin(rot_)
        vs = [(v.co.x, v.co.y) for v in me.vertices]
        if vs:
            mx = (min(x for x, _ in vs) + max(x for x, _ in vs)) / 2
            my = (min(y for _, y in vs) + max(y for _, y in vs)) / 2
            pts = [(rr * math.cos(a) + (x - mx) * cs - (y - my) * sn, rr * math.sin(a) + (x - mx) * sn + (y - my) * cs)
                   for x, y in vs]
            glyphs.append((pts, [tuple(e.vertices) for e in me.edges]))
        ev.to_mesh_clear()
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.curves.remove(cu)
    verts, cons, polys = [], [], []
    for o in outlines:
        b = len(verts)
        verts += o
        cons += [(b, b + 1), (b + 1, b + 2), (b + 2, b + 3), (b + 3, b)]
        polys.append(o)
    gl_edges = []
    for pts, edges in glyphs:
        b = len(verts)
        verts += pts
        cons += [(b + i, b + j) for i, j in edges]
        gl_edges.append([(pts[i], pts[j]) for i, j in edges])
    # outer and inner boundary of the print ring
    n = 32
    b_out = len(verts)
    verts += [(r_out * math.cos(2 * math.pi * i / n), r_out * math.sin(2 * math.pi * i / n)) for i in range(n)]
    cons += [(b_out + i, b_out + (i + 1) % n) for i in range(n)]
    b_in = len(verts)
    verts += [(r_in * math.cos(2 * math.pi * i / n), r_in * math.sin(2 * math.pi * i / n)) for i in range(n)]
    cons += [(b_in + i, b_in + (i + 1) % n) for i in range(n)]
    vv = [Vector(v) for v in verts]
    ov, _, faces, orig, _, _ = delaunay_2d_cdt(vv, cons, [], 0, 1e-8)

    def inside_poly(pt, poly):
        hit = False
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            if (a[1] > pt[1]) != (b[1] > pt[1]) and a[0] + (pt[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) > pt[0]:
                hit = not hit
        return hit

    def inked(pt):
        for poly in polys:
            if inside_poly(pt, poly):
                return True
        for edges in gl_edges:
            hit = False
            for a, b in edges:
                if (a[1] > pt[1]) != (b[1] > pt[1]) and a[0] + (pt[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) > pt[0]:
                    hit = not hit
            if hit:
                return True
        return False

    top = [p._vert((v.x, v.y, z), True) for v in ov]
    for f in faces:
        f = list(f)
        a, b, c = f
        cen = (ov[a] + ov[b] + ov[c]) / 3
        rc = cen.length
        if rc > r_out + 1e-6 or rc < r_in - 1e-6:
            continue
        if (ov[b] - ov[a]).cross(ov[c] - ov[a]) < 0:
            b, c = c, b
        p.bm.faces.new((top[a], top[b], top[c])).material_index = p.slot(PW if inked(cen) else PD)
    # the two boundary loops in input order (the triangulation keeps input vertices; map them through orig_verts)
    where = {}
    for k, origs in enumerate(orig):
        for o in origs:
            where[o] = k
    outer = [top[where[b_out + i]] for i in range(n)]
    inner = [top[where[b_in + i]] for i in range(n)]
    centre = p._vert((0.0, 0.0, z), True)
    p.parts += 1
    return outer, inner, centre


def _handle(p):
    """Turning lever handle in its own frame (origin on the door face at the hub, -y out of the door): chromed hub
    32 mm, lever 120 mm to a 24 mm ball end, 65 mm off the door at its grip."""
    at = K.clear_frame(Vector((0, 0, 0)), (0, -1, 0))
    p.push(at)
    S.lathe(p, [(0.0, 0.0105), (0.016, 0.0105), (0.016, 0.040), (0.0150, 0.0435), (0.0125, 0.0462), (0.0068, 0.0478),
                (0.0, 0.0482)], SS, segs=24)
    p.pop()
    # lever: rectangular-oval section tapering from the hub to the grip, offset out to 65 mm at the ball
    pts = []
    for i in range(7):
        f = i / 6
        pts.append((0.010 + 0.100 * f, -0.036 - 0.018 * f * f, 0.0))
    secs = []
    for i in range(7):
        f = i / 6
        w, h = 0.020 - 0.006 * f, 0.010 - 0.002 * f
        secs.append([(w / 2 * math.cos(2 * math.pi * k / 10), h / 2 * math.sin(2 * math.pi * k / 10)) for k in range(10)])
    S.sweep(p, pts, secs, SS, up=(0, -1, 0))
    K.ellipsoid(p, (0.118, -0.053, 0.0), 0.012, 0.012, 0.012, SS, nu=24, nv=5)


def _bolts(side, top, bot):
    """Round bolts, 28 mm, on their bolt bars: in their parts' frames (origin on the door's rear-body edge at the
    bolt line), thrown 30 mm as exported."""
    for z in SIDE_BOLTS_Z:
        S.lathe(side, S.chamfered_cyl(BOLT_R, -0.050, BOLT_TRAVEL - 0.001, 0.003), SS, segs=8,
                at=S.axis_frame((0, 0, z), (1.0, 0, z)))
    for x in TOPBOT_BOLTS_X:
        S.lathe(top, S.chamfered_cyl(BOLT_R, -0.050, BOLT_TRAVEL - 0.001, 0.003), SS, segs=8,
                at=Matrix.Translation((x, 0, 0)))
        S.lathe(bot, S.chamfered_cyl(BOLT_R, -0.050, BOLT_TRAVEL - 0.001, 0.003), SS, segs=8,
                at=Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.pi, 4, "X"))


# ---------------------------------------------------------------- poses

def pose(t, state):
    """closed (as exported: shut, locked, bolts thrown), open (handle turned, bolts withdrawn, door at -105),
    open_thrown (door open, handle back, bolts thrown: the bolt detail), drilled, drilled_open."""
    C = K.C
    C.reset(t)
    swing = DOOR_SWING_MAX
    if state == "drilled_open_60":              # the review's look at the drilled face: at 105 it faces the wall
        state, swing = "drilled_open", 60
    if state in ("open", "drilled_open"):
        C.move(t.get("Handle"), axis=(0, 1, 0), deg=90)
        C.move(t.get("Bolts_Side"), translate=(-BOLT_TRAVEL, 0, 0))
        C.move(t.get("Bolts_Top"), translate=(0, 0, -BOLT_TRAVEL))
        C.move(t.get("Bolts_Bottom"), translate=(0, 0, BOLT_TRAVEL))
    if state in ("open", "open_thrown", "drilled_open"):
        C.move(t.get("Door"), axis=(0, 0, 1), deg=-swing)
    if state in ("drilled", "drilled_open"):
        t.get("Door_Face").obj.hide_render = True
        for n in ("Door_Face_Drilled", "Drill_Damage", "Drill_Chips_Floor"):
            t.get(n).obj.hide_render = False
    if state == "dial":
        C.move(t.get("Dial"), axis=(0, -1, 0), deg=0)
