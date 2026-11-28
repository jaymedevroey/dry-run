"""SM_Weapon_Pistol_A, rounds 4 and 5: the parts as constructions (drylib.hardsurface), one function per real part.

Class copied: compact, striker-fired, polymer-framed 9 x 19 mm service pistol with an optics cut (the class of the
Glock 19 Gen5 MOS). Generic markings only: no maker's name, logo, model name or serial format.

Frame (mm): origin on the bore axis at the breech face, +Y to the muzzle, +Z up, +X the shooter's right. Every
construction function takes a hardsurface.Construction `c` and writes the part's bodies, cutters and inlays; c.hi
decides what only the high poly carries. Figures and their sources are in pistol_r5.py's docstring (REFERENCE).

Round 5 (METHOD.md section 0): material classes from the shared finish table (drylib.finishes); every circle and
curve sampled by the level's segment rule (c.seg, c.arcn, c.fair, rr); the grip a loft through 30 (high) and 22 (low)
sections from the section tables below (palm swell, curved front strap, flared well, rounded lower corners); the
beavertail a rounded tang with a concave underside, U-shaped in plan; frame shoulders under the slide; the curved
step from the dust cover into the guard; the trigger shoe at the class's width with the safety blade proud of it.
"""

import math

from mathutils import Vector

from drylib import finishes as FIN
from drylib.hardsurface import loft, helix
from drylib.rig import arc, rrect

# ------------------------------------------------------------------ material classes (high-poly slots = ID map)
PF, PG, SS, SBR, SM, SX, PW, BR, CU, PM, FO, SP, MK = (
    "Polymer_Frame", "Polymer_Grip", "Steel_Slide", "Steel_Barrel", "Steel_Small", "Steel_Bare", "Paint_White",
    "Brass_Case", "Copper_Jacket", "Polymer_Mag", "Polymer_Follower", "Steel_Spring", "Steel_Marking")
CLASSES = FIN.classes([
    dict(name=PF, finish="polymer", desc="glass-filled nylon frame, sights, trigger"),
    dict(name=PG, finish="polymer_textured", desc="moulded grip texture zone of the frame"),
    dict(name=SS, finish="nitride_black", desc="slide, nitrided black steel (near-black, neutral, satin)"),
    dict(name=SBR, finish="nitride_black", smooth=0.40,
         desc="barrel, the same nitride as the slide; bright only where it rubs (wear: hood top, lugs, crown ring)"),
    dict(name=SM, finish="black_oxide", desc="small steel parts: controls, pins, extractor, plate, guide rod, serial plate"),
    dict(name=SX, finish="steel_bare", grime=False, desc="bare steel on purpose: the crown's polished ring, feed ramp"),
    dict(name=PW, finish="paint_white", desc="white sight inserts"),
    dict(name=BR, finish="brass", desc="cartridge brass"),
    dict(name=CU, finish="copper", desc="copper bullet jacket"),
    dict(name=PM, finish="polymer", smooth=0.30, desc="magazine body and floor plate (polymer over steel)"),
    dict(name=FO, finish="polymer_coloured", desc="magazine follower (the class's orange polymer)"),
    dict(name=SP, finish="black_oxide", smooth=0.50, desc="recoil spring wire"),
    dict(name=MK, finish="marking", desc="laser-etched markings"),
])
CLASS_NAMES = [c["name"] for c in CLASSES]

# ------------------------------------------------------------------ key dimensions (mm)
SLIDE_Y0, SLIDE_Y1 = -71.0, 103.0          # slide 174 long
SLIDE_HW = 12.75                           # slide 25.5 wide
SLIDE_TOP, SLIDE_BOT = 14.0, -15.5
SIGHT_TOP = 20.0                           # rear blade tops = front post top (equal height sight picture)
REAR_SIGHT_Y = (-69.2, -59.8)              # rear sight body; notch centre at -64.5
FRONT_SIGHT_Y = (89.5, 95.5)               # front post; centre 92.5 -> sight radius 157
FRAME_HW = 12.55
PORT_Y = (-1.0, 31.0)                      # ejection port 32 long (round 3 ruling: 28 to 32)
RAKE = 18.0                                # grip (magazine) axis from the bore perpendicular, as built
SU, CU_ = math.sin(math.radians(RAKE)), math.cos(math.radians(RAKE))
A0 = Vector((-58.0, -101.6))               # (y, z) of the grip axis at t = 0 (floor plate bottom plane)
N_FRONT, N_BACK = 19.0, -24.5              # front strap offset; N_BACK: mean backstrap offset (texture zone)
NB_BOT, NB_TOP = -27.8, -23.0              # backstrap line offset at t 5.5 and t 74: 18 + atan(4.8 / 68.5) = 22 deg
BACKSTRAP_DEG = RAKE + math.degrees(math.atan2(NB_TOP - NB_BOT, 74.0 - 5.5))
T_FRAME_BOTTOM = 5.5                       # frame bottom plane (magazine floor plate below)
MAG_HW, MAG_HD = 11.2, 16.3                # magazine body half width and half depth
TRIGGER_PIN = (9.0, -25.0)
TRIGGER_SHIFT = -2.45                      # round 5: shoe 6.0 wide (was 3.6), path moved back so its face stays
TRIGGER_SHOE_W = 6.0                       # where the published 70 mm trigger distance puts it
BLADE_AHEAD = 2.1                          # safety blade centre ahead of the shoe centre: 1.0 mm proud of its face
ROUND_Z = -13.6                            # top round axis (its top clears the slide's breech block at -8.6)
ROUND_Y0 = -35.0                           # top round rim face (29.69 long, tip at -5.31, under the feed ramp)
ROUND_X = 1.4                              # double stack: top round on the right lip


def _sm(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _bump(x):
    return math.cos(math.pi * x / 2) ** 2 if abs(x) < 1 else 0.0


def table(tab, t):
    """Cubic Hermite (Catmull-Rom tangents) through a measured table [(t, value)]: smooth rails for a loft."""
    ts, vs = [a for a, _ in tab], [b for _, b in tab]
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    i = max(k for k in range(len(ts) - 1) if ts[k] <= t)

    def m(k):
        if k <= 0:
            return (vs[1] - vs[0]) / (ts[1] - ts[0])
        if k >= len(ts) - 1:
            return (vs[-1] - vs[-2]) / (ts[-1] - ts[-2])
        return (vs[k + 1] - vs[k - 1]) / (ts[k + 1] - ts[k - 1])
    h = ts[i + 1] - ts[i]
    s = (t - ts[i]) / h
    return ((2 * s ** 3 - 3 * s ** 2 + 1) * vs[i] + (s ** 3 - 2 * s ** 2 + s) * h * m(i)
            + (-2 * s ** 3 + 3 * s ** 2) * vs[i + 1] + (s ** 3 - s ** 2) * h * m(i + 1))


def nb_line(t):
    """Backstrap LINE offset from the magazine axis: raked 4 deg more than the magazine (the published 22 deg grip
    angle, taken on the backstrap; the magazine axis stays at 18 deg)."""
    return NB_BOT + (NB_TOP - NB_BOT) * (t - 5.5) / (74.0 - 5.5)


nb = nb_line                                 # round 4 name (texture zone, mounts)


def rr(c, u0, v0, u1, v1, r):
    """rrect with its points on the corner arcs and the corner segments from the level's sagitta rule."""
    rs = r if isinstance(r, (tuple, list)) else (r, r, r, r)
    n = max([c.arcn(x) for x in rs if x > 0] or [1])
    return rrect(u0, v0, u1, v1, r, n)


def G(t, b):
    """(y, z) of grip-axis coordinates: t along the axis (up), b across it (forward)."""
    return (A0.x + t * SU + b * CU_, A0.y + t * CU_ - b * SU)


def g3(x, t, b):
    y, z = G(t, b)
    return (x, y, z)


def grip_section(c, t, hw, nb_, nf, rb, rf, n):
    """Rounded-rectangle section with its points ON the corner arcs (n segments per corner): a low-poly section built
    this way never cuts a corner by more than r (1 - cos(half step)), so the bake cage still encloses the high poly."""
    pts = rrect(-hw, nb_, hw, nf, (rb, rb, rf, rf), n)
    return [g3(a, t, b) for a, b in pts]


def mirror_pts(pts):
    return [(-p[0], p[1]) for p in reversed(pts)]


# =================================================================================================== slide

def slide(c):
    S = c.S
    sec = [(-SLIDE_HW, SLIDE_BOT), (SLIDE_HW, SLIDE_BOT), (SLIDE_HW, 11.9), (10.65, SLIDE_TOP), (-10.65, SLIDE_TOP),
           (-SLIDE_HW, 11.9)]
    S.prism(sec, SLIDE_Y0, SLIDE_Y1, SS, plane="xz")
    k = c.cut()
    k.box((-9.65, -0.5, -16.5), (9.65, 100.0, 9.7), SS)                    # barrel and spring channel
    k.box((-9.65, -66.5, -16.5), (9.65, 0.5, -8.6), SS)                    # breech block underside: over the magazine
    k.rod((0, 98.0, 0), (0, 104.0, 0), 6.95, SS, segs=c.n(72, 32))         # muzzle opening
    k.rod((0, 98.0, -10.9), (0, 104.0, -10.9), 2.6, SS, segs=c.n(40, 24))  # guide rod hole: round (review r4 item 3)
    k.prism([(13.5, 91.0), (13.5, 104.0), (11.15, 104.0)], -20.0, 20.0, SS, plane="xy")   # nose taper, right
    k.prism([(-13.5, 91.0), (-11.15, 104.0), (-13.5, 104.0)], -20.0, 20.0, SS, plane="xy")  # nose taper, left
    k.prism([(95.0, -16.5), (104.0, -16.5), (104.0, -10.0)], -20.0, 20.0, SS)  # bull nose, lower front
    k.prism([(100.6, 14.6), (104.0, 14.6), (104.0, 12.3)], -20.0, 20.0, SS)    # top front edge
    # ejection port: top and right flank, rounded corners on the top
    k.prism(rr(c, -4.2, PORT_Y[0], 14.0, PORT_Y[1], (1.6, 0.0, 0.0, 1.6)), -3.2, 16.0, SS, plane="xy")
    # serrations: 9 rear, 6 front, both flanks, V-section 1.7 wide, 0.9 deep
    for y0 in [-68.8 + i * 3.2 for i in range(9)] + [65.0 + i * 3.2 for i in range(6)]:
        g = [(13.2, y0), (13.2, y0 + 1.7), (11.85, y0 + 1.2), (11.85, y0 + 0.5)]
        k.prism(g, -14.3, 11.4, SS, plane="xy")
        k.prism(mirror_pts(g), -14.3, 11.4, SS, plane="xy")
    # optics cut (plate pocket), 2.3 deep, and the plate's screw holes
    k.prism(rr(c, -8.95, -57.0, 8.95, -20.0, 1.2), 11.7, 15.0, SS, plane="xy")
    if c.hi:
        for y in (-51.0, -26.0):
            k.rod((0, y, 7.0), (0, y, 12.0), 1.3, SS, segs=16)
    # rear sight dovetail slot, cover-plate recess in the rear face, extractor recess, slide-stop notch (left)
    if c.hi:
        # seats of the separate pieces: in the low poly the pieces are unioned instead (no hidden contact faces)
        k.box((-14.0, REAR_SIGHT_Y[0] - 0.05, 12.4), (14.0, REAR_SIGHT_Y[1] + 0.05, 14.6), SS)
        k.prism(rr(c, -6.9, -13.8, 6.9, 6.4, (1.0, 1.0, 3.0, 3.0)), SLIDE_Y0 - 1.0, SLIDE_Y0 + 0.6, SS, plane="xz")
    k.box((11.9, -15.0, -2.6), (13.6, 2.5, 3.4), SS)
    k.box((-13.6, 26.5, -16.5), (-11.4, 33.0, -13.8), SS)
    if c.hi:
        c.after.text("9x19", 2.6, (-SLIDE_HW + 0.01, 16.0, -6.5), (0, -1, 0), (0, 0, 1), 0.05, MK)


def rear_sight(c):
    S = c.S
    y0, y1 = REAR_SIGHT_Y
    prof = [(y0, 12.45), (y1, 12.45), (y1, 14.0), (y1 - 0.8, 15.2), (y1 - 2.8, 19.2), (y1 - 3.6, SIGHT_TOP),
            (y0 + 0.8, SIGHT_TOP), (y0, SIGHT_TOP - 0.8)]
    S.prism(prof, -5.6, 5.6, PF)
    k = c.cut()
    notch = [(-2.0, 21.5), (-2.0, 18.6)] + arc((0.0, 18.6), 2.0, 180, 360, c.arcn(2.0, 180.0))[1:] + [(2.0, 21.5)]
    k.prism(notch, y0 - 1.0, y1 + 1.0, PF, plane="xz")
    if c.hi:
        # white U outline on the rear face, 0.6 wide, 0.4 outside the notch edge, 0.12 proud
        outer = [(-3.3, 19.7), (-3.3, 18.6)] + arc((0.0, 18.6), 3.3, 180, 360, 24)[1:] + [(3.3, 19.7)]
        inner = [(2.35, 19.7), (2.35, 18.6)] + arc((0.0, 18.6), 2.35, 360, 180, 24)[1:] + [(-2.35, 19.7)]
        c.after.prism(outer + inner, y0 - 0.12, y0 + 0.05, PW, plane="xz")


def front_sight(c):
    S = c.S
    y0, y1 = FRONT_SIGHT_Y
    S.prism(c.fair([(y0, 13.0), (y1, 13.0), (y1, 14.4), (y1 - 1.3, 18.8), (y1 - 2.1, SIGHT_TOP), (y0, SIGHT_TOP)]),
            -1.65, 1.65, PF)
    S.prism([(y0 - 0.4, 13.0), (y1 + 0.4, 13.0), (y1 + 0.4, 14.8), (y0 - 0.4, 14.8)], -2.6, 2.6, PF)
    if c.hi:
        c.after.rod((0, y0 - 0.12, 18.3), (0, y0 + 0.05, 18.3), 0.95, PW, segs=20)


def rear_plate(c):
    c.S.prism(rr(c, -6.75, -13.65, 6.75, 6.25, (0.8, 0.8, 2.8, 2.8)), SLIDE_Y0 - 0.3, SLIDE_Y0 + 0.55, PF,
              plane="xz")


def extractor(c):
    c.S.prism(rr(c, -14.8, -2.4, 2.3, 3.2, 0.8), 11.95, 13.05, SM)


def optic_plate(c):
    c.S.prism(rr(c, -8.85, -56.9, 8.85, -20.1, 1.1), 11.75, 13.95, SM, plane="xy")
    # two screw heads, 0.25 proud of the plate top (round 4 showed one mark: the heads were 0.03 proud)
    for y in (-51.0, -26.0):
        c.S.rod((0, y, 13.6), (0, y, 14.2), 2.2, SM, segs=c.seg(4.4))
    if c.hi:
        k = c.cut()
        for y in (-51.0, -26.0):
            k.prism([(math.cos(a) * 0.9, y + math.sin(a) * 0.9) for a in
                     [i * math.pi / 3 for i in range(6)]], 13.7, 14.5, SM, plane="xy")


# =================================================================================================== barrel

def barrel(c, threaded=False):
    S = c.S
    S.box((-8.45, 0.0, -6.0), (8.45, 31.0, 9.55), SBR)                     # hood: fills the port at rest
    S.rod((0, 0.0, 0), (0, 31.0, 0), 6.9, SBR, segs=c.seg(13.8))           # chamber body
    S.prism([(6.0, -6.0), (25.0, -6.0), (25.0, -11.0), (21.0, -14.8), (9.0, -14.8), (6.0, -10.5)], -4.8, 4.8, SBR)
    front = 102.0
    prof = [(0, 30.7), (6.3, 30.7), (6.3, 90.5), (6.75, 92.0), (6.75, front - 0.4), (6.35, front), (0, front)]
    if threaded:
        prof = prof[:-2] + [(6.75, front), (6.35, front), (6.35, front + 0.3)]
        y = front + 0.3
        if c.hi:
            while y < front + 11.4:
                prof += [(6.35, y), (5.95, y + 0.63)]
                y += 1.27
        prof += [(6.35, front + 11.6), (6.0, front + 12.0), (0, front + 12.0)]
    S.lathe(prof, (0, 0, 0), (0, 1, 0), SBR, segs=c.n(72, 28))
    tip = front + (12.0 if threaded else 0.0)
    k = c.cut()
    k.rod((0, -1.0, 0), (0, tip + 1.0, 0), 4.5, SBR, segs=c.n(64, 24))       # bore
    k.lathe([(0, -1.0), (4.97, -1.0), (4.97, 19.15), (4.5, 21.0), (0, 21.0)], (0, 0, 0), (0, 1, 0), SBR,
            segs=c.n(64, 24))                                                 # chamber 9.93 x 19.15
    # recessed crown: one clean cone, bare polished steel (SX), no rifling notches in it (review r4 item 3)
    k.lathe([(0, tip - 1.4), (4.5, tip - 1.4), (5.7, tip + 0.05), (0, tip + 0.05)], (0, 0, 0), (0, 1, 0), SX,
            segs=c.n(64, 24))
    k.prism([(-1.0, -5.4), (4.2, -5.4), (1.6, -2.6), (-1.0, -2.6)], -3.4, 3.4, SX)   # feed ramp (inside the hood)
    k.prism([(8.5, -15.5), (14.5, -11.0), (17.0, -11.0), (17.0, -15.5)], -6.0, 6.0, SBR)   # cam cut in the lug
    if c.hi:
        for i in range(6):                                                    # six lands and grooves
            a = math.radians(i * 60.0)
            ca, sa = math.cos(a), math.sin(a)
            q = [(4.3, -0.55), (4.85, -0.55), (4.85, 0.55), (4.3, 0.55)]
            # the grooves stop 0.4 mm short of the crown cone: the crown reads as one clean ring
            k.prism([(u * ca - v * sa, u * sa + v * ca) for u, v in q], 30.0, tip - 1.8, SBR, plane="xz")


# =================================================================================================== recoil system

def guide_rod(c):
    c.S.lathe([(0, 21.6), (4.8, 21.6), (4.8, 24.6), (2.6, 25.0), (1.9, 25.6), (1.9, 96.0), (2.25, 96.4),
               (2.25, 99.6), (0, 99.6)], (0, 0, -10.9), (0, 1, 0), SM, segs=c.seg(9.6))


def recoil_spring(c):
    L = 99.5 - 24.6
    if c.hi:
        helix(c.S, (0, 24.8, -10.9), (0, 1, 0), 4.05, 3.1, L - 0.4, 0.9, 1.3, SP, segs=36)
        c.S.lathe([(3.0, 96.5), (4.7, 96.5), (4.7, 99.5), (3.0, 99.5)], (0, 0, -10.9), (0, 1, 0), SM, segs=c.seg(9.4))
        # bake core: the guide rod seen between the coils (rays through a gap land on it, not on the coil's back)
        c.S.rod((0, 24.8, -10.9), (0, 99.0, -10.9), 2.4, SM, segs=c.seg(4.8))
    else:
        c.S.lathe([(0, 24.6), (4.75, 24.6), (4.75, 99.5), (0, 99.5)], (0, 0, -10.9), (0, 1, 0), SP, segs=c.seg(9.5))


# =================================================================================================== frame

# Section tables of the grip (round 5, METHOD 0.3). t: along the 18 deg magazine axis from the floor-plate bottom
# plane; values in mm. Not published: from the construction of the class (grip 28.6 to 30.4 wide over the flare,
# about 46 deep, palm swell about 1 mm on the backstrap, front strap convex about 1 mm without finger grooves).
GRIP_HW = [(5.5, 15.2), (8.0, 15.15), (11.0, 14.6), (16.0, 14.35), (26.0, 14.45), (36.0, 14.65), (46.0, 14.5),
           (54.0, 14.0), (60.0, 13.3), (66.0, 12.85), (74.0, 12.55)]
SWELL_B = (38.0, 20.0, 1.1)                  # palm swell on the backstrap: centre t, half width, height
SWELL_F = (35.0, 27.0, 0.9)                  # front strap curve: centre t, half width, height
FLARE_B, FLARE_F = 0.8, 1.1                  # flared well, outside: back and front, over t 5.5 to 12
ROUND_SIDE, ROUND_BACK = 1.0, 3.5            # rounded lower grip corners: radius at the sides and front, at the back
GRIP_RB, GRIP_RF = 11.0, 8.5                 # section corner radii, back and front


def _inset(t, r):
    d = t - T_FRAME_BOTTOM
    return r - math.sqrt(max(0.0, r * r - (r - d) ** 2)) if d < r else 0.0


def grip_hw(t):
    return table(GRIP_HW, t) - _inset(t, ROUND_SIDE)


def grip_nb(t):
    c, w, h = SWELL_B
    return nb_line(t) - h * _bump((t - c) / w) - FLARE_B * (1 - _sm(5.5, 12.0, t)) + _inset(t, ROUND_BACK)


def grip_nf(t):
    c, w, h = SWELL_F
    return N_FRONT + h * _bump((t - c) / w) + FLARE_F * (1 - _sm(5.5, 12.0, t)) - _inset(t, ROUND_SIDE)


GRIP_T_HI = [5.5, 5.52, 5.6, 5.72, 5.9, 6.1, 6.35, 6.65, 7.0, 7.45, 8.0, 8.6, 9.0, 9.8, 11.0, 12.5, 14.5, 17.0, 20.0,
             23.5, 27.0, 30.5, 34.0, 37.5, 41.0, 44.5, 48.0, 51.5, 55.0, 58.5, 62.0, 65.5, 69.0, 72.0, 74.0]
GRIP_T_LO = [5.5, 5.6, 5.8, 6.1, 6.5, 7.0, 7.7, 8.5, 9.0, 10.5, 17.0, 22.0, 28.0, 34.0, 40.0, 46.0, 52.0,
             57.0, 62.0, 66.0, 74.0]

# Side outline of the frame above the grip: dust cover, the tang and its beavertail (rounded tip, concave underside
# flowing into the backstrap), the undercut behind the guard. Control points, faired per level (HS.fair).
UPPER = [(36.0, -15.5), (-71.0, -15.5), (-74.5, -15.75), (-77.4, -16.6), (-79.6, -17.9), (-81.0, -19.5),
         (-81.6, -21.2), (-81.2, -22.7), (-80.0, -23.8), (-77.5, -24.6), (-74.5, -25.3), (-71.5, -26.2),
         (-68.6, -27.6), (-66.1, -29.5), (-64.1, -31.9), (-62.7, -34.4), (-62.0, -36.6), (-61.0, -39.0),
         (-55.0, -48.0), (-25.0, -50.0), (-19.6, -44.0), (-17.8, -40.5), (-15.2, -37.0), (-11.8, -34.4),
         (-8.0, -33.6), (36.0, -33.6)]
GUARD = [(-22.0, -33.0), (-21.0, -45.0), (-21.6, -49.0), (-19.4, -53.0), (-15.6, -56.2), (-11.0, -58.2),
         (-6.0, -59.0), (33.2, -59.0), (35.6, -58.4), (36.8, -56.6), (37.0, -54.5), (37.0, -33.0), (32.4, -33.0),
         (32.4, -52.6), (31.8, -54.0), (30.4, -54.4), (0.0, -54.4), (-6.2, -53.7), (-10.8, -51.4), (-13.8, -47.6),
         (-15.0, -43.0), (-14.7, -38.6), (-12.6, -35.2), (-8.0, -33.0)]
RAIL = [(-FRAME_HW, -15.5), (FRAME_HW, -15.5), (FRAME_HW, -27.0), (12.0, -27.6), (10.0, -27.6), (10.0, -29.4),
        (10.6, -30.0), (10.6, -32.6), (9.6, -33.6), (-9.6, -33.6), (-10.6, -32.6), (-10.6, -30.0), (-10.0, -29.4),
        (-10.0, -27.6), (-12.0, -27.6), (-FRAME_HW, -27.0)]
RAIL_Y = (36.0, 98.5)
RAIL_SLOT_Y = (64.0, 69.2)
PIN_TRIGGER = TRIGGER_PIN
PIN_HOUSING = (-64.0, -22.5)
SLIDE_LOCK_Y = (24.2, 31.4)
MAG_RELEASE = (-27.0, -43.5, -17.0, -36.5)    # y0, z0, y1, z1 of the button face
TANG_Y0, TANG_TIP = -71.0, -81.7             # tang plan: full width at the slide's rear face, U-shaped to the tip
SHOULDER_R = 1.6                             # frame shoulders under the slide: round on the top outer edges
GUARD_FILLET_R = 5.0                         # curved step from the dust cover down into the guard front


def well_section(c, t, e, n):
    return grip_section(c, t, MAG_HW + e, -MAG_HD - e, MAG_HD + e, 3.0 + e, 5.5 + e, n)


def mag_section(c, t, e=0.0, n=None):
    return grip_section(c, t, MAG_HW + e, -MAG_HD - e, MAG_HD + e, 3.0 + e, 5.5 + e, n or c.arcn(5.5 + e))


def tang_hw(y):
    """Half width of the tang in plan: a superellipse from the full frame width at TANG_Y0 to the tip."""
    d = (TANG_Y0 - y) / (TANG_Y0 - TANG_TIP)
    if d <= 0:
        return FRAME_HW
    if d >= 1:
        return 0.0
    return FRAME_HW * (1 - d ** 2.4) ** (1 / 2.4)


def frame(c):
    S = c.S
    S.prism(c.fair(UPPER), -FRAME_HW, FRAME_HW, PF)
    S.prism(RAIL, RAIL_Y[0], RAIL_Y[1], PF, plane="xz")
    S.prism(c.fair(GUARD), -4.9, 4.9, PF)
    # curved step from the dust cover into the guard front (a fillet body as wide as the guard)
    r = GUARD_FILLET_R
    fil = [(37.0, -33.6)] + arc((37.0 + r, -33.6 - r), r, 90, 180, c.arcn(r))
    S.prism(fil, -4.9, 4.9, PF)
    ts = GRIP_T_HI if c.hi else GRIP_T_LO
    n = c.arcn(GRIP_RB)
    loft(S, [grip_section(c, t, grip_hw(t), grip_nb(t), grip_nf(t), GRIP_RB, GRIP_RF, n) for t in ts], PF)
    k = c.cut()
    # magazine well with the flared mouth (a smooth flare over the bottom 5 mm)
    nw = c.arcn(5.5 + 2.4)
    loft(k, [well_section(c, t, e, nw) for t, e in ((-3.0, 2.4), (5.5, 1.6), (6.5, 1.2), (7.5, 0.85), (8.5, 0.62),
                                                   (9.5, 0.5), (11.0, 0.45), (112.0, 0.45))], PF)
    k.rod((-20.0,) + G(3.5, N_FRONT + 2.5), (20.0,) + G(3.5, N_FRONT + 2.5), 6.0, PF, segs=c.seg(12.0))
    # tang in plan: U-shaped (round 4: a pointed wedge)
    ns = c.n(40, 20)
    sup = []
    for i in range(ns + 1):
        th = math.radians(90.0 * i / ns)
        sup.append((FRAME_HW * math.cos(th) ** (2 / 2.4), TANG_Y0 - (TANG_Y0 - TANG_TIP) * math.sin(th) ** (2 / 2.4)))
    for s in (1, -1):
        outline = [(s * x, y) for x, y in sup] + [(s * 20.0, TANG_TIP - 2.0), (s * 20.0, TANG_Y0 + 0.5),
                                                  (s * FRAME_HW, TANG_Y0 + 0.5)]
        k.prism(outline if s > 0 else list(reversed(outline)), -40.0, -14.0, PF, plane="xy")
    # frame shoulders: a round on the top outer edges under the slide (round 4: square flat panels)
    rs = SHOULDER_R
    for s in (1, -1):
        q = [(s * (FRAME_HW + 1.0), -15.5 + 1.0), (s * (FRAME_HW + 1.0), -15.5 - rs)]
        q += [(s * (FRAME_HW - rs + rs * math.cos(math.radians(a))), -15.5 - rs + rs * math.sin(math.radians(a)))
              for a in [90.0 * i / c.arcn(rs) for i in range(c.arcn(rs) + 1)]]
        q += [(s * (FRAME_HW - rs), -15.5 + 1.0)]
        k.prism(q if s > 0 else list(reversed(q)), TANG_Y0, RAIL_Y[1] + 1.0, PF, plane="xz")
    # dust cover front corners and lower front edge
    k.prism([(12.8, 95.6), (12.8, 98.8), (9.4, 98.8)], -40.0, -14.0, PF, plane="xy")
    k.prism([(-12.8, 95.6), (-9.4, 98.8), (-12.8, 98.8)], -40.0, -14.0, PF, plane="xy")
    k.prism([(96.2, -34.2), (98.8, -34.2), (98.8, -31.2)], -14.0, 14.0, PF)
    # rail cross slot, guide rod channel, trigger slot, slide lock slot, magazine release recess
    k.box((-11.5, RAIL_SLOT_Y[0], -34.5), (11.5, RAIL_SLOT_Y[1], -30.0), PF)
    k.box((-5.2, 18.0, -16.8), (5.2, 99.5, -15.0), PF)
    k.box((-3.4, -5.6, -37.0), (3.4, 16.0, -24.0), PF)
    k.box((-5.4, -16.0, -19.5), (5.4, -1.5, -14.0), PF)                     # feed cut ahead of the well (top round nose)
    for s in (-1, 1):                                                       # takedown lever recesses, both sides
        xa, xb = (FRAME_HW - 0.6, FRAME_HW + 1.0) if s > 0 else (-FRAME_HW - 1.0, -FRAME_HW + 0.6)
        k.box((xa, SLIDE_LOCK_Y[0] - 0.2, -22.7), (xb, SLIDE_LOCK_Y[1] + 0.2, -19.3), PF)
    k.box((-13.5, 26.0, -22.2), (13.5, 29.6, -19.8), PF)                     # cross shaft hole
    y0, z0, y1, z1 = MAG_RELEASE
    k.prism(rr(c, y0 - 0.4, z0 - 0.4, y1 + 0.4, z1 + 0.4, 2.4), -16.0, -11.4, PF)
    if c.hi:
        for z in (-38.5, -42.5, -46.5, -50.5):                               # guard front grooves
            k.box((-6.0, 36.6, z - 0.6), (6.0, 37.6, z + 0.6), PF)
        for (py, pz) in (PIN_TRIGGER, PIN_HOUSING):                           # pin outlines (flush pins)
            for s in (-1, 1):
                x0, x1 = (FRAME_HW - 0.12, FRAME_HW + 1.0) if s > 0 else (-FRAME_HW - 1.0, -FRAME_HW + 0.12)
                k.lathe([(1.5, x0), (1.68, x0), (1.68, x1), (1.5, x1)], (0, py, pz), (1, 0, 0), PF, segs=24)
        k.box((-4.7, 38.3, -34.2), (4.7, 46.2, -33.45), PF)                   # serial plate seat


def frame_inlays(c):
    """High-poly steel inlays on the moulded frame (not remeshed): pin ends and the serial plate."""
    for (py, pz) in (PIN_TRIGGER, PIN_HOUSING):
        for s in (-1, 1):
            x0, x1 = (FRAME_HW - 1.0, FRAME_HW + 0.02) if s > 0 else (-FRAME_HW - 0.02, -FRAME_HW + 1.0)
            c.S.rod((x0, py, pz), (x1, py, pz), 1.45, SM, segs=24)
    c.S.box((-4.5, 38.5, -33.62), (4.5, 46.0, -33.5), SM)


def frame_slot(centres, normals):
    """Material class per face of the remeshed frame: grip texture zone, pin ends, everything else frame."""
    out = []
    w = grip_zone(centres, normals)
    for i in range(len(centres)):
        out.append(PG if w[i] > 0.5 else PF)
    return out


def _smooth(e0, e1, x):
    import numpy as np
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def grip_coords(p):
    dy, dz = p[:, 1] - A0.x, p[:, 2] - A0.y
    t = dy * SU + dz * CU_
    b = dy * CU_ - dz * SU
    return t, b


def grip_zone(p, nrm):
    """0..1: where the moulded texture is (grip sides, front and back straps between the flare and the top of the
    grip), with 2.5 mm fades (round 4: 1.5 mm fades left a lighter band at the top of the right panel); none in the
    magazine release recess."""
    import numpy as np
    t, b = grip_coords(p)
    w = _smooth(9.0, 11.5, t) * (1 - _smooth(59.5, 62.0, t))
    w *= (b < N_FRONT + 2.5) & (b > NB_BOT - 2.5)
    rel = (p[:, 0] < 0) & (p[:, 1] > MAG_RELEASE[0] - 5) & (p[:, 1] < MAG_RELEASE[2] + 4) & \
          (p[:, 2] > MAG_RELEASE[1] - 4) & (p[:, 2] < MAG_RELEASE[3] + 4)
    w = np.where(rel, 0.0, w)
    return w


def frame_displace(p, nrm):
    """Heights (mm) along the normal: square pyramids, 1.05 mm pitch, 0.22 mm high (the class's moulded grip
    texture), on sides and straps by a triplanar blend; a 0.05 mm parting line on the centre plane elsewhere."""
    import numpy as np
    P, H = 1.05, 0.22
    t, b = grip_coords(p)
    ax = np.abs(nrm[:, 0]) ** 4
    nn = np.abs(nrm[:, 1] * CU_ - nrm[:, 2] * SU) ** 4
    tot = ax + nn + 1e-6

    def pyr(a, c):
        fa = np.abs(np.mod(a / P, 1.0) - 0.5)
        fc = np.abs(np.mod(c / P, 1.0) - 0.5)
        return np.minimum(1 - 2 * np.maximum(fa, fc), 0.85)

    h = H * (pyr(t, b) * ax + pyr(t, p[:, 0]) * nn) / tot
    zone = grip_zone(p, nrm)
    h = h * zone
    side = np.abs(nrm[:, 0]) < 0.35
    line = 0.05 * np.exp(-(p[:, 0] / 0.16) ** 2) * side * (1 - zone)
    return h + line


# =================================================================================================== controls

TRIGGER_PATH = [(5.4, -24.5), (5.6, -30.0), (5.4, -35.0), (4.6, -40.0), (3.0, -44.5), (1.2, -47.5)]


def trigger_path(c, ahead=0.0):
    return c.fair([(y + TRIGGER_SHIFT + ahead, z) for y, z in TRIGGER_PATH], closed=False)


def trigger(c):
    c.S.sweep(trigger_path(c), 6.4, TRIGGER_SHOE_W, PF, plane="yz")
    c.S.box((-3.0, 5.0 + TRIGGER_SHIFT, -29.5), (3.0, 12.4, -23.0), PF)
    c.S.rod((-3.0, TRIGGER_PIN[0], TRIGGER_PIN[1]), (3.0, TRIGGER_PIN[0], TRIGGER_PIN[1]), 2.2, PF, segs=c.seg(4.4))
    k = c.cut()
    k.box((-0.8, -9.0, -47.5), (0.8, 13.0, -33.5), PF)                        # safety blade slot


BLADE_TOP_Z = -33.5


def _path_y_at(path, z):
    for (y0, z0), (y1, z1) in zip(path, path[1:]):
        if (z0 - z) * (z1 - z) <= 0 and z0 != z1:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return path[0][0]


def trigger_safety(c):
    """The safety blade: the shoe's path moved BLADE_AHEAD forward, from z -33.5 down, so its face stands 1 mm proud
    of the shoe's face and shows in side view (round 4: hidden in a thin shoe)."""
    full = trigger_path(c, BLADE_AHEAD)
    top = (_path_y_at(full, BLADE_TOP_Z), BLADE_TOP_Z)
    c.S.sweep([top] + [p for p in full if p[1] < BLADE_TOP_Z - 0.05], 1.3, 3.8, PF, plane="yz")


def blade_pivot():
    class _C:
        def fair(self, pts, closed=True):
            return pts
    return (0.0, _path_y_at(trigger_path(_C(), BLADE_AHEAD), BLADE_TOP_Z), BLADE_TOP_Z)


def slide_stop(c):
    for s in (-1, 1):
        x_in, x_out = (FRAME_HW - 0.05, FRAME_HW + 1.75)
        xa, xb = (x_in, x_out) if s > 0 else (-x_out, -x_in)
        c.S.prism([(9.5, -18.0), (9.5, -20.4), (-4.5, -20.4), (-9.0, -21.6), (-13.6, -21.4), (-15.0, -20.0),
                   (-14.4, -17.6), (-11.0, -16.8), (-4.5, -17.6)], xa, xb, SM)
        wa, wb = (x_out - 0.3, 16.8) if s > 0 else (-16.8, -x_out + 0.3)
        c.S.prism([(-6.0, -20.6), (-13.8, -21.4), (-14.4, -18.4), (-6.0, -17.8)], wa, wb, SM)
        if c.hi:
            k = c.cut()
            for i in range(4):
                y = -13.0 + i * 1.7
                k.box((15.9 if s > 0 else -17.5, y, -22.0), (17.5 if s > 0 else -15.9, y + 0.7, -17.0), SM)
    c.S.box((-14.0, -6.0, -17.6), (-12.0, -1.5, -15.6), SM)                  # stop lug (left, into the slide notch)
    c.S.box((-FRAME_HW, 7.0, -19.8), (FRAME_HW, 9.4, -18.2), SM)             # cross shaft


def slide_lock(c):
    for s in (-1, 1):
        xa, xb = (FRAME_HW - 0.2, FRAME_HW + 1.0) if s > 0 else (-FRAME_HW - 1.0, -FRAME_HW + 0.2)
        c.S.prism(rr(c, SLIDE_LOCK_Y[0], -22.5, SLIDE_LOCK_Y[1], -19.5, 0.8), xa, xb, SM)
        if c.hi:
            k = c.cut()
            for i in range(5):
                y = SLIDE_LOCK_Y[0] + 1.0 + i * 1.25
                k.box((FRAME_HW + 0.75 if s > 0 else -FRAME_HW - 1.5, y, -23.0),
                      (FRAME_HW + 1.5 if s > 0 else -FRAME_HW - 0.75, y + 0.55, -19.0), SM)
    c.S.box((-FRAME_HW, 26.2, -22.0), (FRAME_HW, 29.4, -20.0), SM)


def mag_release(c):
    y0, z0, y1, z1 = MAG_RELEASE
    c.S.prism(rr(c, y0, z0, y1, z1, 2.2), -14.2, -11.0, PF)
    if c.hi:
        k = c.cut()
        for i in range(3):
            y = y0 + 3.0 + i * 2.0
            k.box((-15.0, y, z0 - 1.0), (-13.95, y + 0.6, z1 + 1.0), PF)


# =================================================================================================== magazine

T_MAG_TOP = 112.0
MAG_LIP_Z = -9.2


def magazine(c):
    S = c.S
    n = c.arcn(6.0)
    loft(S, [mag_section(c, 4.6, 0.0, n), mag_section(c, T_MAG_TOP, 0.0, n)], PM)
    fp = []
    for t, f, e in ((-0.5, 18.4, -0.6), (0.2, 19.0, 0.0), (3.0, 19.0, 0.0), (3.6, 17.6, 0.0), (5.5, 17.1, -0.3)):
        fp.append(grip_section(c, t, 12.4 + e, -17.6 - e, f + e, 3.5, 6.0, n))
    loft(S, fp, PM)
    k = c.cut()
    k.box((-20.0, -120.0, MAG_LIP_Z), (20.0, 60.0, 40.0), PM)                  # top cut parallel to the bore
    k.box((-3.6, -60.0, MAG_LIP_Z - 3.2), (3.6, 20.0, 0.0), PM)               # feed lip opening
    for s in (-1, 1):                                                           # lip shoulders
        k.prism([(s * 12.0, MAG_LIP_Z - 4.5), (s * 12.0, MAG_LIP_Z + 1.0), (s * 6.2, MAG_LIP_Z + 1.0)],
                -60.0, 20.0, PM, plane="xz")
    # follower cavity (the stack space is the magazine's inside, open at the lips)
    ni = c.arcn(4.5)
    loft(k, [grip_section(c, 8.0, MAG_HW - 1.0, -MAG_HD + 1.0, MAG_HD - 1.0, 2.0, 4.5, ni),
             grip_section(c, T_MAG_TOP + 2, MAG_HW - 1.0, -MAG_HD + 1.0, MAG_HD - 1.0, 2.0, 4.5, ni)], PM)
    # catch notch on the front spine, witness holes (brass behind them) on the back
    y_a, z_a = G(60.0, MAG_HD - 1.3)
    y_b, z_b = G(65.0, MAG_HD + 1.0)
    k.box((-3.0, min(y_a, y_b), min(z_a, z_b)), (3.0, max(y_a, y_b), max(z_a, z_b)), PM)
    for t in (25.4, 49.9, 74.4):
        k.rod(g3(0, t, -MAG_HD - 1.0), g3(0, t, -MAG_HD + 1.2), 1.4, PM, segs=c.seg(2.8))
        if c.hi:
            c.after.rod(g3(0, t, -MAG_HD + 1.15), g3(0, t, -MAG_HD + 1.3), 1.45, BR, segs=20)


def follower(c):
    n = c.arcn(4.2)
    t0 = 21.0
    rings = [grip_section(c, t0, MAG_HW - 1.2, -MAG_HD + 1.2, MAG_HD - 1.2, 1.8, 4.2, n),
             grip_section(c, t0 + 6.5, MAG_HW - 1.2, -MAG_HD + 1.2, MAG_HD - 1.2, 1.8, 4.2, n)]
    loft(c.S, rings, FO)


def cartridge(c, x, y0, z):
    """9 x 19: rim 9.96, base 9.93, neck 9.65, case 19.15, bullet 9.01, overall 29.69 (sources in pistol_r5.py)."""
    seg = c.seg(9.96)
    # the extractor groove only on the high poly (the normal map carries it; the case is seen in the port and the
    # magazine mouth, never in profile): keeps the threaded-barrel build inside the 8,000 budget
    case = ([(0, 0), (4.98, 0), (4.98, 1.27), (4.1, 1.27), (4.1, 2.0), (4.965, 2.6), (4.93, 15.0), (4.825, 19.15),
             (4.505, 19.15), (0, 19.15)] if c.hi else
            [(0, 0), (4.98, 0), (4.98, 1.27), (4.93, 15.0), (4.825, 19.15), (4.505, 19.15), (0, 19.15)])
    c.S.lathe(case, (x, y0, z), (0, 1, 0), BR, segs=seg)
    ogive = c.fair([(4.505, 21.4), (4.3, 24.4), (3.6, 26.9), (2.45, 28.8), (1.1, 29.6), (0, 29.69)], closed=False)
    c.S.lathe([(0, 18.6), (4.505, 18.6)] + ogive, (x, y0, z), (0, 1, 0), CU, segs=seg)
    if c.hi:
        k = c.cut()
        k.rod((x, y0 - 0.5, z), (x, y0 + 0.25, z), 1.6, BR, segs=20)           # primer pocket ring
        c.after.rod((x, y0 + 0.2, z), (x, y0 + 0.3, z), 1.55, BR, segs=20)


def rounds(c):
    cartridge(c, ROUND_X, ROUND_Y0, ROUND_Z)
