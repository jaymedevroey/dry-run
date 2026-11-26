"""Batch W1, firearms (GDD 15.2, docs/briefs/M7-art-batches.md row W1). Each weapon is an assembly of separate moving
parts on their real axes (drylib/rig.py), with the mount points of GDD 15.5 as named empties, hand and eye empties for
the first-person viewmodel (GDD 15.13), one FBX per weapon.

    blender.exe --background --factory-startup --python Art/Blender/BatchW1_Firearms/build.py -- --round 1
    options: --no-render (geometry, FBX, metrics), --only <key>[,<key>] (PST, RPL, REV, SHG, SMG, RFL, OCS, CEW, HMR),
             --views <list> (right,left,34,fp_hip,fp_aim,open,exploded,sheet,bench)

Frame of every weapon (Blender): origin on the bore axis at the breech face (the rear of the chamber; for the revolver
the rear face of the cylinder's chamber in line with the barrel; for the non-firearms see their docstrings), +Y towards
the muzzle, +Z up, +X the shooter's right. Unity: +Z forward, +Y up, +X right. Every part's origin is its pivot.

Reference figures: each weapon is built to the published specification of one real example of its class, quoted from
memory (no document or image was fetched in this session); the figures, the example and the 3 percent check are in
REFERENCES below and in metrics.json. Nothing of the example's marks, logos, names or serial formats is modelled:
markings are generic (calibre only).
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
from drylib import review as RV         # noqa: E402
from drylib import rig                  # noqa: E402
from drylib import rig_review as RR     # noqa: E402
from drylib.rig import arc, circle, rrect  # noqa: E402

BATCH = "BatchW1_Firearms"
SB, PB, PT, BR, RB, NW = ("Steel_Blued", "Polymer_Black", "Polymer_Black_Textured", "Brass_Cartridge", "Rubber_Black",
                          "Nylon_Webbing")
WN, SX, PW, SS = "Wood_Walnut_Oiled", "Steel_Bare", "Plastic_White", "Stainless_Brushed"
RAKE = 22.0
VM_FOV = 54.0       # review viewmodel framing (vertical); with each weapon's vm_eye. The design still has to fix both


def V(*a):
    return Vector(a) * 0.001


def rot_x(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def tr(*a):
    return Matrix.Translation(Vector(a))


def pic_rail(part, y0, y1, z0, h=4.5, down=False, pitch=10.0, first=None, width=21.2, x=0.0, side=None):
    """A MIL-STD-1913 style rail section (21.2 mm over the flanks, 15.7 mm face, 5.23 mm cross slots at `pitch`)
    from y0 to y1 standing on z0 (or hanging under it when down). side 'r' or 'l' turns it to face +X or -X."""
    hw, fw = width / 2, 7.83
    prof = [(-8.0, 0), (8.0, 0), (8.0, h - 3.4), (hw, h - 1.8), (fw, h), (-fw, h), (-hw, h - 1.8), (-8.0, h - 3.4)]
    if h < 3.6:
        prof = [(-hw, 0), (hw, 0), (hw, h - 1.2), (fw, h), (-fw, h), (-hw, h - 1.2)]
    sgn = -1 if down else 1

    def place(m):
        if side == "r":
            m.push(tr(x, 0, z0) @ Matrix.Rotation(math.radians(-90), 4, "Y"))
        elif side == "l":
            m.push(tr(x, 0, z0) @ Matrix.Rotation(math.radians(90), 4, "Y"))
        else:
            m.push(tr(x, 0, z0))

    place(part)
    part.prism([(u, sgn * v) for u, v in prof], y0, y1, SB if side else part.rail_slot, plane="xz", bevel=0.3)
    part.pop()
    c = part.cutter()
    place(c)
    yy = first if first is not None else y0 + (y1 - y0 - math.floor((y1 - y0 - 6) / pitch) * pitch) / 2
    while yy + 5.23 <= y1 - 2.0:
        zz = (h - 3.0, h + 1.0)
        c.box((-12.0, yy, min(sgn * zz[0], sgn * zz[1])), (12.0, yy + 5.23, max(sgn * zz[0], sgn * zz[1])), SB)
        yy += pitch
    c.pop()


# =================================================================================================== compact pistol

def build_pistol():
    """Compact 9 x 19 pistol, striker fired, polymer frame, 15-round double-stack magazine, optics-cut slide.

    Reference: Glock 19 (Gen 5 MOS), maker's specification from memory: overall length 185 mm, height 128 mm
    (rear sight top to magazine floor), width 34 mm (over the slide stop), barrel 102 mm, slide 174 mm long and
    25.5 mm wide, sight radius 153 mm, rake 22 deg. Generic construction of the class; none of its marks.
    """
    A = rig.Assembly("PST", "SM_Weapon_Pistol_A", "Pistol", "Handgun", dict(
        example="Glock 19 Gen 5 MOS (compact striker-fired 9 x 19)", length_mm=185.0, height_mm=128.0,
        barrel_mm=102.0, width_mm=34.0, other="slide 174 x 25.5 mm, sight radius 153 mm, grip rake 22 deg"))
    A.breech_y = 0.0
    # ---------------------------------------------------------------- frame (polymer)
    f = A.part("Frame", desc="Polymer frame: one outline from the tang through the backstrap, grip and front strap to "
               "the dust cover; rail cut in; guard moulded on").mm()
    f.rail_slot = PB
    outline = [(92, -17), (-79, -17), (-81.5, -19.5), (-80.5, -23.0), (-77.5, -25.0), (-72, -26.5), (-66, -29.5),
               (-61.5, -34), (-60.5, -42), (-63.5, -55), (-67, -70), (-70.5, -85), (-72.5, -95), (-71.5, -100.5),
               (-67.5, -102.6), (-36, -104.6), (-32.0, -102.8), (-29, -95), (-24, -80), (-19.5, -66), (-15.5, -55),
               (-13.0, -49.0), (-10.0, -44.0), (-5.0, -36.0), (2.0, -31.6), (38, -31.6), (41, -33), (88, -33),
               (91.6, -30.6), (92, -24)]

    def fw(y, z):
        if z > -31.0:
            return 12.6 if y < -66.0 else 13.2
        t = min(1.0, (-31.0 - z) / 9.0)
        w = 13.2 + t * 2.0
        w += 0.9 * math.exp(-((z + 68.0) / 13.0) ** 2) * (1.0 if y < -45.0 else 0.4)
        if z < -94.0:
            w -= 0.08 * (-94.0 - z)
        return w

    f.body(outline, 13.2, PB, width=fw, bevel=3.2, seg=2, smooth=2, keep=(0, 1),
           paint=lambda y, z, x: PT if z < -41.0 and y < -8.0 else None)
    # trigger guard: squared front, 11 x 6 mm polymer section, moulded into the frame at both ends
    f.body([(-14.5, -47.0), (-11.5, -54.0), (-6.0, -58.6), (38.5, -58.6), (43.2, -55.0), (43.2, -31.0),
            (37.6, -31.0), (37.6, -49.4), (35.0, -52.6), (-3.0, -52.6), (-8.0, -49.5), (-9.5, -46.0)],
           5.6, PB, bevel=1.8, seg=3, smooth=1)
    c = f.cutter()
    c.push(tr(0, -55.0, -101.3) @ rot_x(-RAKE))
    c.box((-11.6, -16.4, -15.0), (11.6, 16.4, 112.0), PB)                   # magazine well, open into the slide
    c.box((-12.6, -17.4, -15.0), (12.6, 17.4, 1.2), PB)                     # flared mouth
    c.pop()
    c.rod((-20, -27.6, -106.5), (20, -27.6, -106.5), 6.5, PB, segs=16)     # front cut-out at the well mouth
    for sx in (-1, 1):                                                      # rail: side grooves in the dust cover
        c.box((11.7 if sx > 0 else -16.0, 50.0, -30.3), (16.0 if sx > 0 else -11.7, 90.0, -28.7), PB)
    c.box((-16.0, 66.0, -36.0), (16.0, 71.2, -31.0), PB)                    # one cross slot
    # takedown lever (both sides), pins, generic serial field
    for sx in (-1, 1):
        f.after.prism(rrect(33.0, -25.2, 40.5, -20.6, 1.4, 2), sx * 13.15 if sx > 0 else -14.1,
                      14.1 if sx > 0 else -13.15, SB, bevel=0.3)
        for (y, z) in ((20.0, -27.5), (31.5, -26.5)):
            p0, p1 = (sx * 13.1, y, z), (sx * 13.55, y, z)
            f.after.rod(p0 if sx > 0 else p1, p1 if sx > 0 else p0, 1.15, SB, segs=10)
    f.after.text("No 26-0417", 2.2, (13.25, 64.0, -24.0), (0, 1, 0), (0, 0, 1), 0.1, PB)
    # ---------------------------------------------------------------- slide (steel)
    sl = A.part("Slide", parent="Frame", pivot=V(0, 0, 0), desc="Slide: optics cut, rear and front serrations, "
                "ejection port, extractor, sights", motion=dict(type="translate", axis=(0, -1, 0), travel=0.041,
                note="full recoil stroke 41 mm (clears the 29.7 mm cartridge in the magazine); held open by the slide "
                     "stop at 38 mm"),
                explode=V(0, 0, 95)).mm()
    sec = [(-12.75, -16.6), (-12.3, -17.0), (12.3, -17.0), (12.75, -16.6), (12.75, 10.3), (9.05, 14.0),
           (-9.05, 14.0), (-12.75, 10.3)]
    sl.prism(sec, -71.0, 103.0, SB, plane="xz", bevel=0.7)
    # rear sight (U notch, white outline) and front post (white dot)
    sl.prism([(-58.0, 13.6), (-58.0, 18.2), (-59.5, 20.0), (-66.6, 20.0), (-66.6, 13.6)], -5.6, 5.6, SB, bevel=0.4)
    sl.prism([(92.3, 13.6), (92.3, 19.0), (91.4, 20.0), (88.2, 20.0), (87.6, 13.6)], -1.7, 1.7, SB, bevel=0.25)
    c = sl.cutter()
    c.box((-9.8, 0.0, -18.0), (9.8, 95.0, 9.5), SB)                       # barrel and spring channel
    c.box((-9.8, -66.0, -18.0), (9.8, 0.5, -8.6), SB)                     # under the breech face: passes the magazine
    c.rod((0, 94.0, 0), (0, 104.0, 0), 6.95, SB, segs=20)                 # muzzle opening
    c.rod((0, 94.0, -11.6), (0, 104.0, -11.6), 3.25, SB, segs=12)         # guide rod opening
    c.box((-3.2, -1.0, -0.6), (14.0, 39.0, 16.0), SB)                     # ejection port
    for i in range(8):                                                    # rear serrations
        y = -66.6 + i * 3.3
        for s in (-1, 1):
            c.box((11.85 if s > 0 else -14.0, y, -14.4), (14.0 if s > 0 else -11.85, y + 1.65, 9.6), SB)
    for i in range(5):                                                    # front serrations
        y = 61.0 + i * 3.3
        for s in (-1, 1):
            c.box((11.95 if s > 0 else -14.0, y, -14.4), (14.0 if s > 0 else -11.95, y + 1.65, 9.6), SB)
    c.box((-8.9, -55.8, 12.0), (8.9, -18.2, 16.0), SB)                    # optics pocket, 2 mm deep
    c.box((-1.7, -67.0, 17.8), (1.7, -57.5, 21.0), SB)                    # rear notch
    c.rod((0, -71.5, -2.0), (0, -60.0, -2.0), 1.6, SB, segs=10)           # indicator bore
    for sx in (-1, 1):                                                    # nose: sides taper, lower edge chamfered
        c.prism([(sx * 13.5, 90.0), (sx * 13.5, 104.0), (sx * 11.3, 104.0)], -20.0, 20.0, SB, plane="xy")
    c.prism([(94.0, -17.5), (104.0, -17.5), (104.0, -11.0)], -20.0, 20.0, SB)
    # extractor (right), rear cover plate, generic calibre marking (left)
    sl.after.box((12.75, -15.5, -1.8), (13.15, 1.5, 3.6), SB, bevel=0.15)
    sl.after.box((-6.6, -71.45, -13.4), (6.6, -70.95, 6.2), PB, bevel=0.2)
    sl.after.text("9x19", 3.2, (-12.76, 30.0, -6.0), (0, -1, 0), (0, 0, 1), 0.12, SB)
    # sight inserts: white dot on the front post, white U round the rear notch
    sl.after.rod((0, 87.45, 17.6), (0, 87.62, 17.6), 1.0, PW, segs=12)
    sl.after.sweep([(-2.65, 19.8), (-2.65, 17.7)] + arc((0, 17.7), 2.65, 180, 360, 6)[1:] + [(2.65, 19.8)],
                   0.25, 0.75, PW, plane="xz", depth=-66.72)
    # optics cover plate (removed for a red dot, W2) and the striker indicator
    op = A.part("OpticPlate", parent="Slide", pivot=V(0, -37.0, 12.0), desc="Optics cover plate, 2 screws",
                explode=V(0, 0, 32)).mm()
    op.box((-8.7, -55.5, 12.0), (8.7, -18.5, 13.95), SB, bevel=0.35)
    for y in (-50.0, -24.0):
        op.rod((0, y, 13.9), (0, y, 14.35), 2.3, SB, segs=8, chamfer=0.2)
    c = op.cutter()
    for y in (-50.0, -24.0):
        c.prism(circle((0, y), 0.85, 6), 13.9 + 0.0, 14.6, SB, plane="xy")
    si = A.part("StrikerIndicator", parent="Slide", pivot=V(0, -71.0, -2.0), desc="Striker status indicator",
                motion=dict(type="translate", axis=(0, 1, 0), travel=0.0012, note="stands 1.2 mm proud when cocked "
                            "(rest), flush when the striker is down"), explode=V(0, -15, 22)).mm()
    si.rod((0, -72.2, -2.0), (0, -66.0, -2.0), 1.45, SX, segs=10, chamfer=0.25)
    # ---------------------------------------------------------------- barrel (standard and threaded)
    for alt in (None, "threaded"):
        name = "Barrel" if alt is None else "Barrel_Threaded"
        b = A.part(name, parent="Frame", pivot=V(0, 98.0, 0), alt=alt,
                   desc="Barrel: hood, locking lug, chamber, 102 mm" + (", 1/2-28 style thread +12 mm" if alt else ""),
                   motion=dict(type="rotate", axis=(1, 0, 0), travel=1.46,
                               note="unlocks by tilting the breech 2.5 mm down about the muzzle end after 3 mm with "
                                    "the slide"), explode=V(0, 0, 50 if alt is None else 75)).mm()
        b.box((-8.2, 0.4, -8.9), (8.2, 29.0, 9.2), SB, bevel=0.5)
        b.box((-5.0, 6.0, -15.0), (5.0, 24.0, -8.0), SB, bevel=0.5)
        b.tube((0, 28.0, 0), (0, 102.0, 0), 6.8, 0.0, SB, segs=16, chamfer=0.5)
        if alt:
            b.tube((0, 102.0, 0), (0, 103.6, 0), 6.8, 0.0, SB, segs=16, chamfer=0.3)
            prof = [(0, 103.6), (6.0, 103.6)]
            y = 103.6
            while y < 114.4:
                prof += [(6.25, y + 0.3), (5.75, y + 0.9)]
                y += 1.27
            prof += [(5.9, 115.4), (0, 115.4)]
            b.lathe(prof, (0, 0, 0), (0, 1, 0), SB, segs=10)
        c = b.cutter()
        top = 115.6 if alt else 102.2
        c.rod((0, -1.0, 0), (0, top, 0), 4.5, SX, segs=16)
        c.rod((0, -1.0, 0), (0, 19.0, 0), 4.95, SX, segs=16)
        c.lathe([(0, top - 1.3), (4.5, top - 1.3), (5.7, top + 0.1), (0, top + 0.1)], (0, 0, 0), (0, 1, 0), SX, segs=16)
        c.prism([(-1.0, -6.0), (8.0, -6.0), (2.0, 1.0)], -3.2, 3.2, SX)    # feed ramp
        if alt is None:
            b.replaced_by = "threaded"
    A.empty("Mount_Muzzle", V(0, 103.6, 0), parent="Barrel_Threaded",
            info="Thread shoulder of the threaded barrel: a muzzle device's rear face seats here; thread 12 mm ahead")
    # ---------------------------------------------------------------- recoil spring and guide rod
    rs = A.part("RecoilSpring", parent="Frame", pivot=V(0, 24.0, -11.6), desc="Captive recoil spring on its guide rod",
                motion=dict(type="translate", axis=(0, -1, 0), travel=0.0, note="static; the spring compresses "
                            "60 mm with the slide (not modelled as a shape change)"), explode=V(0, 0, 26)).mm()
    rs.lathe([(0, 22.5), (4.6, 22.5), (4.6, 25.5), (1.9, 26.0), (1.9, 97.0), (0, 97.4)], (0, 0, -11.6), (0, 1, 0), SB,
             segs=8)
    prof = [(2.3, 26.0)] + [(3.9 if k % 2 else 3.2, 27.0 + k * 5.0) for k in range(14)] + [(2.3, 95.0)]
    rs.lathe(prof, (0, 0, -11.6), (0, 1, 0), SB, segs=8)     # hidden inside the slide: kept under 400 triangles
    # ---------------------------------------------------------------- trigger, slide stop, magazine release
    tg = A.part("Trigger", parent="Frame", pivot=V(0, 6.0, -29.0), desc="Trigger with blade safety",
                motion=dict(type="rotate", axis=(1, 0, 0), travel=-12.0, note="pull: blade foot 6 mm back"),
                explode=V(0, 140, -50)).mm()
    tg.box((-3.0, 4.0, -31.0), (3.0, 14.0, -27.0), PB, bevel=0.5)
    tg.sweep([(12.2, -30.5), (14.4, -36.0), (14.9, -41.5), (14.2, -46.5), (12.4, -50.5)], 6.4, 5.0, PB, bevel=0.8)
    tg.sweep([(16.6, -36.5), (17.4, -41.5), (16.8, -45.5)], 2.2, 1.6, PB)
    ss = A.part("SlideStop", parent="Frame", pivot=V(-13.9, 3.0, -21.0), desc="Slide stop lever (left)",
                motion=dict(type="rotate", axis=(1, 0, 0), travel=6.0, note="up into the slide notch to hold it open"),
                explode=V(0, 150, 6)).mm()
    ss.prism([(0.0, -19.4), (14.0, -19.4), (17.5, -18.6), (18.0, -21.4), (14.5, -23.2), (0.0, -22.4)], -15.2, -13.2, SB,
             bevel=0.35)
    mr = A.part("MagRelease", parent="Frame", pivot=V(-15.4, -7.0, -41.5), desc="Magazine release button (left), 10 x 7 mm, 1.5 mm proud",
                motion=dict(type="translate", axis=(1, 0, 0), travel=0.0022, note="pressed 2.2 mm inward"),
                explode=V(0, 168, 0)).mm()
    mr.prism(rrect(-12.0, -45.0, -2.0, -38.0, 2.0, 3), -16.9, -13.0, PB, bevel=0.5)
    # ---------------------------------------------------------------- magazine (15 rounds)
    mg = A.part("Magazine", parent="Frame", pivot=V(0, -55.0, -101.3), desc="15-round magazine: body, witness "
                "holes, floor plate, top round", motion=dict(type="translate", axis=(0, -math.sin(math.radians(RAKE)),
                                                         -math.cos(math.radians(RAKE))), travel=0.105,
                                                         note="drops free along the well"),
                explode=V(0, -32, -64)).mm()
    mg.push(tr(0, -55.0, -101.3) @ rot_x(-RAKE))
    mg.box((-10.7, -15.6, -2.0), (10.7, 15.6, 90.0), PB, bevel=0.8)
    mg.prism([(-15.6, 90.0), (15.6, 90.0), (13.0, 93.6), (-14.0, 93.6)], -10.7, 10.7, PB, bevel=0.6)   # feed lips
    c = mg.cutter()
    c.push(tr(0, -55.0, -101.3) @ rot_x(-RAKE))
    c.box((-6.4, -14.0, 88.0), (6.4, 14.0, 98.0), PB)                     # mouth between the lips
    holes = []
    for k, n in enumerate((5, 10, 15)):
        zz = 82.0 - (n - 1) * 4.7
        for s in (-1, 1):
            c.rod((s * 9.0, -9.0, zz), (s * 11.6, -9.0, zz), 1.55, PB, segs=8)
            holes.append((s, zz))
    c.pop()
    mg.pop()
    # floor plate: follows the frame's bottom line, finger lip at the front
    bot = [(-75.5, -98.6), (-33.5, -104.4), (-30.7, -104.0), (-30.1, -106.2), (-33.7, -108.4), (-76.9, -102.7),
           (-77.9, -100.5)]
    mg.prism(bot, -12.4, 12.4, PB, bevel=0.9)
    # top round (brass case, jacketed bullet) between the feed lips
    mg.push(tr(0, -55.0, -101.3) @ rot_x(-RAKE) @ tr(0, 0, 95.5) @ rot_x(RAKE + 3.0))
    mg.rod((0, -15.0, 0), (0, 4.0, 0), 4.92, BR, segs=10, chamfer=0.3)
    mg.lathe([(0, 4.0), (4.5, 4.0), (4.4, 7.5), (3.4, 10.8), (1.6, 12.4), (0, 12.6)], (0, 0, 0), (0, 1, 0), BR, segs=10)
    mg.pop()
    A.empty("Mount_Magazine", V(0, -55.0, -101.3), parent="Frame", fwd=(0, math.cos(math.radians(RAKE)),
            -math.sin(math.radians(RAKE))), up=(0, math.sin(math.radians(RAKE)), math.cos(math.radians(RAKE))),
            info="Magazine well mouth on the grip axis; a magazine's origin sits here, its +up along the well")
    A.empty("Mount_Optic", V(0, -37.0, 12.0), parent="Slide",
            info="Floor of the optics pocket (38 x 17.6 mm, 2 mm deep), screw holes at y -50 and -24 mm")
    A.empty("Mount_UnderRail", V(0, 69.5, -36.4), parent="Frame", up=(0, 0, -1),
            info="Face of the accessory rail (21.2 mm over the flanks, cross slots at 10 mm), centre of its length")
    # hands and eye
    up = (0, math.sin(math.radians(RAKE)), math.cos(math.radians(RAKE)))
    A.empty("Grip_R", V(0, -39.1, -62.0), parent="Frame", up=up, info="Firing hand: palm centre on the grip axis")
    A.empty("Grip_L", V(-22.0, -31.5, -72.0), parent="Frame", up=up, info="Support hand: palm over the firing hand's "
            "fingers, left side")
    A.empty("Aim_Eye", V(0, -66.0 - 400.0, 20.0), parent=None, info="Eye on the sight line (rear blade tops = front "
            "post top, z 20 mm; the front dot sits in the white U), 400 mm behind the rear sight")
    A.eye = V(0, -466.0, 20.0)
    A.vm_eye = V(0, -66.0 - 240.0, 20.0)
    A.hip = (0.085, 0.03, -0.085, 6.0, 3.0, -8.0)
    A.open_state = {"Slide": 38.0 / 41.0, "SlideStop": 1.0, "Barrel": 1.0, "Barrel_Threaded": 1.0}
    A.open_view = dict(target=V(4, -22, -2), view=(0.75, 0.2, 0.9))
    A.names = {"Frame": "frame", "Slide": "slide", "OpticPlate": "optic plate", "StrikerIndicator": "striker ind.",
               "Barrel": "barrel", "Barrel_Threaded": "threaded barrel (option)", "RecoilSpring": "recoil spring",
               "Trigger": "trigger", "SlideStop": "slide stop", "MagRelease": "mag release", "Magazine": "magazine (15)"}
    return A


# =================================================================================================== snub revolver

def build_revolver():
    """Snub revolver .38 Special, five shots, small frame, exposed hammer, 1-7/8 in barrel, rubber boot grip.

    Reference: Smith & Wesson Model 36 / J-frame class, maker's specification from memory: overall length 160 mm
    (6.3 in), height 108 mm (4.25 in), width 33 mm (1.3 in, the cylinder), barrel 47.6 mm (1.875 in, cylinder face to
    muzzle), cylinder 33.3 mm across and 40.4 mm long, five chambers. Generic construction of the class; none of its
    marks. Origin: bore axis on the recoil shield face (the rear face of the chamber in line with the barrel).
    """
    A = rig.Assembly("REV", "SM_Weapon_Revolver_A", "Revolver", "Handgun", dict(
        example="Smith & Wesson Model 36 class (small-frame .38 Special, 1-7/8 in barrel)", length_mm=160.0,
        height_mm=108.0, barrel_mm=47.6, width_mm=33.0,
        other="cylinder 33.3 mm across x 40.4 mm, 5 chambers on a 21.6 mm bolt circle; barrel measured from the "
              "cylinder's front face"))
    CZ, CR, CF = -10.8, 16.65, 41.9            # cylinder axis height, radius, front face
    A.breech_y = CF / 1000.0
    f = A.part("Frame", desc="Small frame from one outline: rounded top strap flowing into the hammer hump, slim "
               "front post, round recoil shield, frame cut round the cylinder").mm()
    f.rail_slot = SB
    outline = [(55.5, 12.4), (57.0, 8.0), (57.0, -12.0), (55.0, -18.5), (49.0, -22.5), (43.5, -24.5), (40.0, -29.0),
               (30.0, -31.4), (10.0, -31.4), (2.0, -31.0), (-4.0, -33.5), (-9.0, -38.0), (-14.0, -45.0),
               (-26.0, -45.0), (-29.5, -30.0), (-26.5, -17.0), (-20.5, -6.0), (-14.5, 3.0), (-8.5, 9.5), (-2.0, 12.6)]

    def fw(y, z):
        if y > 42.0:
            return 9.0
        if z > 6.0 and y > -1.0:
            return 7.0
        if z < -36.0:
            return 6.5
        return 8.6

    f.body(outline, 8.6, SB, width=fw, bevel=2.2, seg=2, smooth=1)
    f.lathe([(0, -3.5), (CR + 0.5, -3.5), (CR + 0.5, -0.8), (CR, 0.0), (0, 0.0)], (0, 0, CZ), (0, 1, 0), SB, segs=24)
    f.body([(-11.0, -40.0), (-10.0, -47.0), (-4.0, -55.5), (8.0, -57.5), (17.0, -53.0), (20.0, -44.0),
            (19.5, -31.0), (14.5, -31.0), (14.8, -43.0), (12.5, -50.0), (7.0, -52.5), (-1.5, -51.0), (-5.5, -45.0),
            (-6.5, -39.0)], 3.8, SB, bevel=1.4, seg=2, smooth=2)                      # trigger guard, moulded in
    c = f.cutter()
    c.box((-20.0, 0.4, -27.7), (20.0, 42.3, 7.0), SB)                          # cylinder window
    c.box((-1.4, -9.0, 11.2), (1.4, 41.0, 14.0), SB)                           # rear sight groove in the strap
    c.box((-3.3, -32.0, -12.0), (3.3, -4.0, 16.0), SB)                         # hammer slot
    c.box((-4.0, -10.0, -38.0), (4.0, 14.0, -26.0), SB)                        # trigger slot
    c.rod((0, -6.0, 0), (0, 1.0, 0), 1.3, SB, segs=8)                          # firing pin hole
    for (y, z) in ((-18.0, -22.0), (24.0, -26.5)):                             # side plate screws (right)
        f.after.lathe([(0, 8.45), (2.6, 8.45), (2.4, 9.0), (0, 9.2)], (0, y, z), (1, 0, 0), SB, segs=12)
    f.after.text("No 38-1192", 2.0, (8.65, 18.0, -29.6), (0, 1, 0), (0, 0, 1), 0.1, SB, resolution=2)
    # barrel: tapered, ramp front sight level with the strap, ejector rod lug, crowned
    b = A.part("Barrel", parent="Frame", pivot=V(0, CF, 0), desc="Barrel 47.6 mm: ramp front sight, ejector lug",
               explode=V(0, 45, 40)).mm()
    b.lathe([(0, 42.2), (6.6, 42.2), (6.6, 57.0), (7.7, 57.0), (7.4, 87.0), (6.9, 89.5), (0, 89.5)], (0, 0, 0),
            (0, 1, 0), SB, segs=20)
    b.prism([(64.0, 6.0), (85.5, 12.6), (88.6, 12.6), (89.2, 6.0)], -1.6, 1.6, SB, bevel=0.3)
    b.body([(62.0, -4.0), (79.0, -4.0), (79.5, -9.0), (77.0, -14.8), (66.0, -14.8), (62.0, -10.0)], 4.2, SB,
           bevel=1.2, seg=2, smooth=1)
    c = b.cutter()
    c.rod((0, 41.0, 0), (0, 90.5, 0), 4.5, SX, segs=16)
    c.lathe([(0, 88.0), (4.5, 88.0), (5.7, 89.7), (0, 89.7)], (0, 0, 0), (0, 1, 0), SX, segs=16)
    c.rod((0, 60.0, CZ), (0, 71.0, CZ), 1.8, SB, segs=10)
    for k in range(6):                                                         # serrations on the ramp
        y = 70.0 + k * 2.6
        c.box((-2.0, y, 6.0 + (y - 64.0) * 0.3 - 0.4), (2.0, y + 1.0, 14.0), SB)
    # crane (swings the cylinder out to the left on its pivot under the cylinder)
    CX, CPZ = -3.5, -26.0
    cr = A.part("Crane", parent="Frame", pivot=V(CX, 50.0, CPZ), desc="Crane (yoke) on its pivot rod",
                motion=dict(type="rotate", axis=(0, 1, 0), travel=-80.0, note="swings out to the left"),
                explode=V(0, 95, -48)).mm()
    cr.rod((CX, 42.2, CPZ), (CX, 56.5, CPZ), 3.9, SB, segs=12, chamfer=0.4)
    cr.prism([(-5.6, CZ + 2.0), (5.6, CZ + 2.0), (CX + 5.0, CPZ - 1.0), (CX - 5.0, CPZ - 1.0)], 42.2, 50.0, SB,
             plane="xz", bevel=0.8)
    cr.rod((0, 42.0, CZ), (0, 47.0, CZ), 4.6, SB, segs=14, chamfer=0.4)
    # cylinder: five chambers, flutes, stop notches, ejector recess
    cy = A.part("Cylinder", parent="Crane", pivot=V(0, 20.0, CZ), desc="Cylinder, 5 chambers, fluted",
                motion=dict(type="rotate", axis=(0, 1, 0), travel=72.0, note="indexes one chamber per trigger pull "
                            "(72 deg)"), explode=V(0, 0, 0)).mm()
    cy.lathe([(2.6, 1.45), (CR - 0.6, 1.45), (CR, 2.05), (CR, CF - 2.2), (CR - 1.6, CF), (2.6, CF)], (0, 0, CZ),
             (0, 1, 0), SB, segs=30, phase=math.radians(36))
    c = cy.cutter()
    for k in range(5):
        a = math.radians(90 + 72 * k)
        cx, cz = 10.8 * math.cos(a), CZ + 10.8 * math.sin(a)
        c.rod((cx, 0.0, cz), (cx, CF + 1.0, cz), 4.85, SB, segs=10)
        fa = a + math.radians(36)
        fx, fz = 18.9 * math.cos(fa), CZ + 18.9 * math.sin(fa)
        c.lathe([(0, 9.0), (2.4, 9.5), (3.6, 11.5), (3.6, 31.0), (2.4, 33.0), (0, 33.5)], (fx, 0, fz), (0, 1, 0), SB,
                segs=8)                                                         # flute
        nx, nz = (CR + 0.2) * math.cos(a), CZ + (CR + 0.2) * math.sin(a)
        c.push(tr(nx, 0, nz) @ Matrix.Rotation(a - math.pi / 2, 4, "Y").inverted())
        c.box((-1.6, 8.0, -1.0), (1.6, 12.5, 1.0), SB)                          # stop notch
        c.pop()
    c.prism(circle((0, CZ), 8.6, 10, math.radians(18)), 0.5, 3.2, SB, plane="xz")   # star recess
    # ejector: rod through the cylinder, knurled head under the barrel, star plate
    ej = A.part("Ejector", parent="Cylinder", pivot=V(0, 1.5, CZ), desc="Ejector rod and star",
                motion=dict(type="translate", axis=(0, -1, 0), travel=0.0127, note="pushed back 12.7 mm with the "
                            "cylinder out: lifts the five cases"), explode=V(0, 0, -36)).mm()
    star = []
    for k in range(5):
        a0 = math.radians(90 + 72 * k + 36)
        star += [(8.2 * math.cos(a0 - 0.32), CZ + 8.2 * math.sin(a0 - 0.32)), (8.2 * math.cos(a0 + 0.32),
                 CZ + 8.2 * math.sin(a0 + 0.32)), (4.0 * math.cos(a0 + 0.63), CZ + 4.0 * math.sin(a0 + 0.63))]
    ej.prism(star, 1.0, 3.0, SB, plane="xz", bevel=0.2)
    ej.rod((0, 2.0, CZ), (0, 58.0, CZ), 2.35, SB, segs=10)
    ej.lathe([(0, 57.5), (3.3, 57.5), (3.5, 58.5), (3.5, 62.0), (1.6, 62.6), (1.6, 66.0), (0, 66.2)], (0, 0, CZ),
             (0, 1, 0), SB, segs=12)                                     # knurled head, tip into the barrel lug
    c = ej.cutter()
    for k in range(12):                                                        # knurled head
        a = 2 * math.pi * k / 12
        c.push(tr(0, 0, CZ) @ Matrix.Rotation(a, 4, "Y"))
        c.box((-0.4, 58.6, 3.1), (0.4, 61.6, 4.0), SB)
        c.pop()
    rd = A.part("Rounds", parent="Ejector", pivot=V(0, 1.5, CZ), desc="Five .38 Special cartridges (lead round "
                "nose); move out with the ejector", explode=V(0, -50, 0), union=False).mm()
    for k in range(5):
        a = math.radians(90 + 72 * k)
        cx, cz = 10.8 * math.cos(a), CZ + 10.8 * math.sin(a)
        rd.lathe([(0, 0.05), (5.55, 0.05), (5.6, 0.3), (5.6, 1.35), (4.75, 1.45), (4.75, 29.4), (4.45, 29.4),
                  (4.45, 33.0), (3.6, 36.5), (2.0, 38.6), (0, 39.1)], (cx, 0, cz), (0, 1, 0), BR, segs=8)
        rd.after.lathe([(0, -0.05), (2.2, -0.05), (2.2, 0.05), (0, 0.05)], (cx, 0, cz), (0, 1, 0), SX, segs=8)
    # hammer (exposed spur), trigger, cylinder latch
    hm = A.part("Hammer", parent="Frame", pivot=V(0, -14.0, -7.0), desc="Hammer with spur and firing pin",
                motion=dict(type="rotate", axis=(1, 0, 0), travel=52.0, note="cocked: spur back 52 deg (single "
                            "action); double action carries it through on the pull"), explode=V(0, -30, 32)).mm()
    hm.body([(-4.0, -12.0), (-3.6, 7.0), (-6.5, 10.8), (-11.5, 12.2), (-17.0, 12.2), (-22.0, 10.6), (-26.5, 7.0),
             (-27.4, 4.0), (-24.0, 5.0), (-19.5, 6.8), (-15.0, 5.6), (-14.5, -10.0), (-11.0, -14.0)], 3.1, SB,
            bevel=0.9, seg=2, smooth=1)                                       # spur 15 mm, curved down over the grip
    hm.rod((0, -4.2, 0), (0, -1.2, 0), 1.0, SX, segs=8)
    c = hm.cutter()
    for k in range(5):                                                         # spur checkering
        y = -24.0 + k * 2.2
        c.box((-4.0, y, 11.4), (4.0, y + 0.9, 16.0), SB)
    tg = A.part("Trigger", parent="Frame", pivot=V(0, 0.0, -30.0), desc="Trigger, smooth double-action face",
                motion=dict(type="rotate", axis=(1, 0, 0), travel=-18.0, note="double-action pull"),
                explode=V(0, 20, -80)).mm()
    tg.box((-3.4, -3.0, -31.0), (3.4, 5.0, -27.0), SB, bevel=0.4)
    tg.sweep([(3.2, -30.5), (5.4, -36.0), (5.6, -41.0), (4.2, -46.0), (1.5, -49.5)], 7.0, 5.2, SB, bevel=0.9)
    lt = A.part("CylinderLatch", parent="Frame", pivot=V(-9.4, -7.0, -7.0), desc="Cylinder release latch (left)",
                motion=dict(type="translate", axis=(0, 1, 0), travel=0.004, note="pushed forward 4 mm to free the "
                            "crane"), explode=V(0, 40, 75)).mm()
    lt.prism(rrect(-14.0, -11.0, -1.0, -3.5, 2.5, 3), -11.2, -8.6, SB, bevel=0.5)
    c = lt.cutter()
    for k in range(5):
        c.box((-12.0, -12.0 + k * 2.6, -12.0), (-10.7, -11.0 + k * 2.6, -2.0), SB)
    # rubber boot grip with finger grooves
    g = A.part("Grip", parent="Frame", pivot=V(0, -30.0, -40.0), desc="Rubber boot grip, finger grooves",
               explode=V(0, -45, -30)).mm()
    gp = [(-8.5, -30.0), (-7.5, -37.0), (-10.5, -44.0), (-9.0, -50.0), (-12.5, -57.0), (-11.0, -63.0), (-14.5, -70.0),
          (-13.5, -77.0), (-17.0, -85.0), (-22.0, -92.5), (-30.0, -94.8), (-50.0, -94.2), (-62.0, -91.0),
          (-68.5, -84.0), (-69.5, -74.0), (-64.0, -56.0), (-52.0, -38.0), (-38.0, -20.0), (-28.0, -8.0),
          (-21.0, -2.5), (-15.5, -4.0), (-12.0, -14.0), (-10.0, -24.0)]

    def gw(y, z):
        return 11.5 + 3.4 * math.exp(-((z + 62.0) / 26.0) ** 2) + (0.8 if z < -80 else 0.0)

    g.body(gp, 14.0, RB, width=gw, bevel=4.0, seg=2, smooth=1)
    A.empty("Mount_Magazine", V(0, 0.2, CZ), parent="Cylinder", fwd=(0, 1, 0), up=(0, 0, 1),
            info="Speedloader seat: the cylinder's rear face on its axis; a speedloader's rounds enter along +forward")
    up = (0, math.sin(math.radians(20)), math.cos(math.radians(20)))
    A.empty("Grip_R", V(0, -40.0, -60.0), parent="Frame", up=up, info="Firing hand: palm centre on the grip")
    A.empty("Grip_L", V(-24.0, -34.0, -68.0), parent="Frame", up=up, info="Support hand over the firing hand")
    A.empty("Aim_Eye", V(0, -409.0, 12.6), info="Eye on the sight line (groove edges on the strap top = blade top, "
            "z 12.6 mm), 400 mm behind the rear end of the top-strap groove")
    A.eye = V(0, -409.0, 12.6)
    A.vm_eye = V(0, -249.0, 12.6)
    A.hip = (0.085, 0.03, -0.085, 6.0, 3.0, -8.0)
    A.open_state = {"Crane": 1.0, "Ejector": 1.0}
    A.open_view = dict(target=V(-22, 10, -18), view=(-0.55, -0.7, 0.45))
    A.names = {"Frame": "frame", "Barrel": "barrel", "Crane": "crane", "Cylinder": "cylinder", "Ejector":
               "ejector rod + star", "Rounds": "rounds (5)", "Hammer": "hammer", "Trigger": "trigger",
               "CylinderLatch": "cylinder latch", "Grip": "rubber grip"}
    return A


# =================================================================================================== replica

def build_replica():
    """Blank-firing replica pistol, 9 mm P.A.K., blowback, hammer fired, 7-round single-stack magazine. The barrel
    is blocked by a hardened insert and a cross pin (the legal state); W2's converted barrel replaces it.

    Reference: Walther PPK/S class (the shape most blank replicas of this size copy), maker's specification from
    memory: overall length 155 mm, height 109 mm, width 25 mm (slide 22.5), barrel 83 mm, 7 rounds (.380), fixed
    barrel with the recoil spring round it. Generic construction; none of its marks.
    """
    A = rig.Assembly("RPL", "SM_Weapon_Replica_A", "Replica", "Replica", dict(
        example="Walther PPK/S class blank replica (9 mm P.A.K.)", length_mm=155.0, height_mm=109.0, barrel_mm=83.0,
        width_mm=25.0, other="slide 150 x 22.5 mm, fixed barrel, spring round the barrel, grip rake 12 deg"))
    A.breech_y = 0.0
    RK = 12.0
    f = A.part("Frame", desc="Frame (zinc alloy, black) with wrap-around textured grip and thumb rest").mm()
    f.prism([(76, -13.6), (-61, -13.6), (-64.5, -16.0), (-64.0, -20.0), (-60.0, -23.5), (-56.0, -30.0),
             (-14.0, -30.0), (-9.0, -22.0), (40.0, -22.0), (40.0, -24.5), (73.0, -24.5), (76.0, -21.0)], -10.4, 10.4,
            SB, bevel=0.8)
    gp = [(-60.5, -24.0), (-58.0, -30.0), (-62.0, -48.0), (-66.0, -66.0), (-68.5, -80.0), (-68.0, -85.5),
          (-64.0, -87.0), (-31.0, -88.2), (-27.0, -86.0), (-23.0, -66.0), (-19.0, -46.0), (-17.5, -36.0),
          (-18.0, -30.0), (-30.0, -25.0), (-48.0, -23.0)]
    f.prism(gp, -12.5, 12.5, PT, bevel=3.0, seg=2)
    f.prism([(-60.0, -36.0), (-62.0, -50.0), (-40.0, -52.0), (-34.0, -38.0)], -14.4, -10.0, PT, bevel=2.2, seg=2)
    f.sweep([(-17.6, -46.0), (-14.0, -52.0)] + arc((12.0, -38.0), 16.8, 236, 360, 9)[1:] + [(28.8, -30.0),
            (29.0, -24.0)], 8.6, 4.2, SB, bevel=0.9)
    c = f.cutter()
    c.prism([(-9.0, -24.0), (-13.5, -44.0), (-10.0, -49.0)] + arc((12.0, -38.0), 12.6, 236, 360, 8)[2:] +
            [(24.6, -24.0)], -20, 20, SB)
    c.push(tr(0, -46.0, -86.0) @ rot_x(-RK))
    c.box((-7.4, -15.6, -6.0), (7.4, 15.6, 120.0), SB)
    c.pop()
    f.after.text("9 mm P.A.K.", 2.6, (10.42, 36.0, -18.4), (0, 1, 0), (0, 0, 1), 0.12, SB)
    # slide: rounded top, integral sights, fine rear serrations, ejection port
    sl = A.part("Slide", parent="Frame", pivot=V(0, 0, 0), desc="Slide: rounded top, integral sights, ejection port",
                motion=dict(type="translate", axis=(0, -1, 0), travel=0.030, note="blowback stroke 30 mm; held "
                            "open by the follower on an empty magazine (no external slide stop on the class)"),
                explode=V(0, 0, 70)).mm()
    sl.prism(rrect(-11.25, -13.6, 11.25, 11.0, (0.6, 0.6, 8.5, 8.5), 5), -66.0, 84.0, SB, plane="xz", bevel=0.6)
    sl.prism([(75.5, 10.0), (76.5, 13.2), (81.0, 13.2), (82.0, 10.0)], -1.3, 1.3, SB, bevel=0.25)
    sl.prism([(-56.5, 9.5), (-57.5, 13.8), (-63.5, 13.8), (-63.5, 9.5)], -5.0, 5.0, SB, bevel=0.35)
    c = sl.cutter()
    c.box((-8.2, 0.0, -15.0), (8.2, 77.0, 7.6), SB)
    c.box((-8.2, -58.0, -15.0), (8.2, 0.5, -7.2), SB)
    c.rod((0, 76.0, 0), (0, 85.0, 0), 7.6, SB, segs=20)
    c.box((2.0, -1.0, -1.0), (13.0, 26.0, 13.0), SB)
    c.box((-1.4, -64.0, 12.0), (1.4, -56.0, 15.0), SB)
    c.rod((0, -67.0, 0), (0, -60.0, 0), 1.2, SB, segs=8)
    for i in range(10):
        y = -62.0 + i * 2.4
        for sx in (-1, 1):
            c.box((10.45 if sx > 0 else -12.0, y, -12.0), (12.0 if sx > 0 else -10.45, y + 1.2, 3.0), SB)
    sl.after.text("9 mm P.A.K.", 2.4, (-11.27, 30.0, 0.0), (0, -1, 0), (0, 0, 1), 0.12, SB)
    sl.after.rod((0, 75.55, 11.8), (0, 75.7, 11.8), 0.7, PW, segs=10)
    # safety / decocking lever on the slide (left)
    sf = A.part("Safety", parent="Slide", pivot=V(-11.25, -48.0, 3.0), desc="Safety and decocking lever (left)",
                motion=dict(type="rotate", axis=(1, 0, 0), travel=60.0, note="down 60 deg: safe and drops the "
                            "hammer"), explode=V(-0, -40, 18)).mm()
    sf.lathe([(0, -11.2), (5.0, -11.2), (5.0, -12.6), (4.2, -13.3), (0, -13.3)], (0, -48.0, 3.0), (1, 0, 0), SB,
             segs=16)
    sf.prism([(-48.0, 0.0), (-48.0, 6.5), (-57.5, 9.0), (-59.0, 6.0)], -13.1, -11.2, SB, bevel=0.4)
    # fixed barrel with the blocking insert, and the spring round it
    for alt in (None,):
        b = A.part("Barrel", parent="Frame", pivot=V(0, 0, 0), desc="Fixed barrel, blocked: hardened insert and "
                   "cross pin 9 to 13 mm from the muzzle (W2's converted barrel replaces this part)",
                   explode=V(0, 0, 38)).mm()
        b.box((-6.4, 0.3, -7.0), (6.4, 14.0, 7.0), SB, bevel=0.5)
        b.tube((0, 10.0, 0), (0, 83.0, 0), 6.0, 0.0, SB, segs=20, chamfer=0.5)
        b.box((-4.0, 4.0, -14.0), (4.0, 40.0, -6.0), SB, bevel=0.4)
        c = b.cutter()
        c.rod((0, -1.0, 0), (0, 12.0, 0), 4.9, SX, segs=16)
        c.rod((0, 70.0, 0), (0, 84.0, 0), 4.5, SX, segs=16)
        c.lathe([(0, 81.6), (4.5, 81.6), (5.4, 83.2), (0, 83.2)], (0, 0, 0), (0, 1, 0), SX, segs=16)
        c.rod((1.9, 64.0, 0.8), (1.9, 71.0, 0.8), 1.3, SX, segs=8)
        b.after.rod((-4.6, 73.5, 0), (4.6, 73.5, 0), 1.25, SX, segs=8)
    A.empty("Mount_Barrel", V(0, 0, 0), parent="Frame", info="Breech face on the bore axis: the barrel part's origin; "
            "W2's converted barrel replaces the blocked one here")
    rs = A.part("RecoilSpring", parent="Frame", pivot=V(0, 14.0, 0), desc="Recoil spring round the barrel",
                explode=V(0, 0, 18)).mm()
    prof = [(6.3, 14.0)]
    for k in range(15):
        y = 14.5 + k * 4.0
        prof += [(6.6, y), (7.3, y + 1.0), (7.3, y + 2.0), (6.6, y + 3.0)]
    prof += [(6.3, 74.5)]
    rs.lathe(prof, (0, 0, 0), (0, 1, 0), SB, segs=14)
    hm = A.part("Hammer", parent="Frame", pivot=V(0, -60.0, -9.0), desc="Hammer, rounded spur",
                motion=dict(type="rotate", axis=(1, 0, 0), travel=50.0, note="cocked back 50 deg"),
                explode=V(0, -30, 30)).mm()
    hm.prism([(-58.0, -12.0), (-57.5, 6.0), (-61.0, 9.6), (-66.0, 11.0), (-70.8, 9.6), (-71.0, 5.5), (-67.0, 2.0),
              (-63.5, -10.0)], -3.2, 3.2, SB, bevel=0.6)
    c = hm.cutter()
    c.rod((-5, -66.0, 6.6), (5, -66.0, 6.6), 1.8, SB, segs=10)
    tg = A.part("Trigger", parent="Frame", pivot=V(0, 14.0, -24.0), desc="Trigger", explode=V(0, 105, -40),
                motion=dict(type="rotate", axis=(1, 0, 0), travel=-15.0, note="double-action pull")).mm()
    tg.box((-2.8, 12.0, -26.0), (2.8, 18.0, -22.0), SB, bevel=0.4)
    tg.sweep([(17.0, -25.0), (19.2, -31.0), (19.4, -37.0), (18.0, -42.0), (15.5, -45.5)], 6.0, 4.6, SB, bevel=0.8)
    mr = A.part("MagRelease", parent="Frame", pivot=V(-12.8, -14.0, -35.0), desc="Magazine release button (left)",
                motion=dict(type="translate", axis=(1, 0, 0), travel=0.002, note="pressed 2 mm"),
                explode=V(0, 115, 0)).mm()
    mr.lathe([(0, -10.0), (4.0, -10.0), (4.0, -13.4), (3.4, -14.0), (0, -14.0)], (0, -14.0, -35.0), (1, 0, 0), SB,
             segs=14)
    mg = A.part("Magazine", parent="Frame", pivot=V(0, -46.0, -86.0), desc="7-round single-stack magazine with "
                "finger rest", motion=dict(type="translate", axis=(0, -math.sin(math.radians(RK)),
                                                            -math.cos(math.radians(RK))), travel=0.09,
                                       note="drops along the well"), explode=V(0, -15, -55)).mm()
    mg.push(tr(0, -46.0, -86.0) @ rot_x(-RK))
    mg.box((-6.6, -15.0, -1.0), (6.6, 15.0, 72.0), SB, bevel=0.5)
    mg.prism([(-15.0, 72.0), (15.0, 72.0), (12.0, 75.0), (-13.0, 75.0)], -6.6, 6.6, SB, bevel=0.4)
    c = mg.cutter()
    c.push(tr(0, -46.0, -86.0) @ rot_x(-RK))
    c.box((-4.0, -13.0, 70.0), (4.0, 13.0, 80.0), SB)
    for n in (3, 5, 7):
        zz = 66.0 - (n - 1) * 8.6
        c.rod((5.6, -6.0, zz), (8.0, -6.0, zz), 1.7, SB, segs=10)
        c.rod((-8.0, -6.0, zz), (-5.6, -6.0, zz), 1.7, SB, segs=10)
    c.pop()
    mg.after.push(tr(0, -46.0, -86.0) @ rot_x(-RK))
    for n in (3, 5, 7):
        zz = 66.0 - (n - 1) * 8.6
        mg.after.rod((5.5, -6.0, zz), (5.8, -6.0, zz), 1.6, BR, segs=10)
        mg.after.rod((-5.8, -6.0, zz), (-5.5, -6.0, zz), 1.6, BR, segs=10)
    mg.after.pop()
    mg.pop()
    mg.prism([(-68.6, -86.4), (-30.0, -88.6), (-27.0, -88.4), (-24.5, -90.0), (-27.0, -95.0), (-31.0, -96.4),
              (-38.0, -95.4), (-44.0, -91.6), (-66.0, -90.6), (-69.4, -88.6)], -8.8, 8.8, PB, bevel=1.4, seg=2)
    mg.push(tr(0, -46.0, -86.0) @ rot_x(-RK) @ tr(0, 0, 76.6) @ rot_x(RK + 3.0))
    mg.rod((0, -14.0, 0), (0, 2.5, 0), 4.7, BR, segs=12, chamfer=0.3)
    mg.lathe([(0, 2.5), (4.5, 2.5), (4.3, 6.0), (2.6, 9.4), (0, 10.2)], (0, 0, 0), (0, 1, 0), BR, segs=12)
    mg.pop()
    A.empty("Mount_Magazine", V(0, -46.0, -86.0), parent="Frame", fwd=(0, math.cos(math.radians(RK)),
            -math.sin(math.radians(RK))), up=(0, math.sin(math.radians(RK)), math.cos(math.radians(RK))),
            info="Magazine well mouth on the grip axis")
    up = (0, math.sin(math.radians(RK)), math.cos(math.radians(RK)))
    A.empty("Grip_R", V(0, -43.0, -58.0), parent="Frame", up=up, info="Firing hand: palm centre on the grip")
    A.empty("Grip_L", V(-22.0, -36.0, -66.0), parent="Frame", up=up, info="Support hand over the firing hand")
    A.empty("Aim_Eye", V(0, -463.5, 12.0), info="Eye on the sight line (notch floor = blade top, z 12 mm), 400 mm "
            "behind the rear sight")
    A.eye = V(0, -463.5, 12.0)
    A.hip = (0.125, -0.06, -0.15, 5.0, 2.0, -8.0)
    A.open_state = {"Slide": 1.0}
    A.open_view = dict(target=V(3, -14, 0), view=(0.75, 0.2, 0.9))
    A.names = {"Frame": "frame + grip", "Slide": "slide", "Safety": "safety / decocker", "Barrel": "barrel (blocked)",
               "RecoilSpring": "recoil spring", "Hammer": "hammer", "Trigger": "trigger", "MagRelease": "mag release",
               "Magazine": "magazine (7)"}
    return A


# =================================================================================================== sawn-off pump

def build_shotgun():
    """Sawn-off pump shotgun, 12 gauge: an old hunting pump cut down. Barrel sawn to 30 cm (bright steel at the cut,
    a 3.5 mm brass bead refitted 8 mm behind it), magazine tube cut flush (3 + 1 of 70 mm shells), walnut stock sawn
    behind the wrist and rasped to a pistol grip, the saw marks left on the cut face. Options (group 'full'): the 51 cm
    barrel with its bead, the full-length magazine tube and the full walnut stock with a rubber pad.

    Reference: Remington 870 class (steel receiver, twin action bars), maker's figures from memory: full gun with a
    20 in (508 mm) barrel 1029 mm (40.5 in) overall, receiver 37 mm wide. The short build's 612 mm is derived from
    those figures (receiver and grip behind the breech face 312 mm + the 300 mm barrel), not a factory figure. Height
    has no reliable figure from memory and is not checked. Pump stroke 85 mm.
    """
    A = rig.Assembly("SHG", "SM_Weapon_Shotgun_A", "Shotgun", "Shotgun", dict(
        example="Remington 870 class pump, cut down (short-build length derived from the full 870 figures)",
        length_mm=612.0, barrel_mm=300.0, full_length_mm=1029.0, full_barrel_mm=510.0,
        other="receiver 37 mm wide (the pump is 45); height not checked (no reliable figure); stroke 85 mm"))
    A.breech_y = 0.0
    MZ = -27.0
    r = A.part("Receiver", desc="Steel receiver: rounded top, rear taper into the wrist, ejection port, loading port "
               "and shell latch underneath, trigger plate, guard").mm()
    r.rail_slot = SB
    r.body([(27, 16), (-186, 16), (-198, 11), (-205, 2), (-206, -14), (-202, -28), (-194, -36), (-120, -40),
            (27, -40)], 18.5, SB, bevel=5.0, seg=2, smooth=1, keep=(0, 8))
    r.body([(-36, -38), (-128, -38), (-134, -44), (-128, -53), (-40, -53), (-35, -46)], 12.5, SB, bevel=2.0, seg=2,
           smooth=1)
    r.body([(-112, -50), (-114, -60), (-108, -72), (-94, -79), (-78, -79), (-66, -72), (-62, -60), (-63, -50),
            (-68, -50), (-68, -60), (-72, -69), (-80, -74), (-92, -74), (-102, -69), (-107, -60), (-106, -50)],
           5.5, SB, bevel=1.5, seg=2, smooth=2)
    c = r.cutter()
    c.box((6.0, -88.0, -10.0), (25.0, 6.0, 13.0), SB)                             # ejection port (right)
    c.box((-15.0, -196.0, -36.0), (15.0, 2.0, 12.0), SB)                          # bolt way, shell way
    c.box((-11.5, -62.0, -47.0), (11.5, 2.0, -30.0), SB)                          # loading port (underside)
    c.rod((0, 24.0, MZ), (0, 30.0, MZ), 11.2, SB, segs=16)
    r.after.box((-11.4, -56.0, -38.0), (-9.2, -8.0, -35.6), SX, bevel=0.3)         # shell latch (left)
    for (y, z) in ((-62.0, -45.5), (-110.0, -45.5)):                              # trigger plate pins
        r.after.rod((-12.6, y, z), (12.6, y, z), 2.0, SX, segs=8)
    r.after.text("12 GA", 4.0, (-18.6, -40.0, -2.0), (0, -1, 0), (0, 0, 1), 0.15, SB)
    r.after.text("No 12-7730", 2.4, (18.6, -150.0, -30.0), (0, 1, 0), (0, 0, 1), 0.1, SB)
    # barrels
    for alt, L in ((None, 300.0), ("full", 510.0)):
        b = A.part("Barrel" if alt is None else "Barrel_Full", parent="Receiver", pivot=V(0, 0, 0), alt=alt,
                   desc=("Barrel sawn to 300 mm, cut bright, bead refitted" if alt is None else
                         "Full 510 mm barrel, bead, barrel ring"), explode=V(0, 0, 80 if alt is None else 140)).mm()
        b.tube((0, 0.0, 0), (0, 40.0, 0), 13.5, 0.0, SB, segs=24, chamfer=0.8)         # barrel extension
        b.tube((0, 40.0, 0), (0, L, 0), 11.0, 0.0, SB, segs=24, chamfer=0.3 if alt else 0.0)
        b.box((-6.0, 26.0, -26.0), (6.0, 40.0, -10.0), SB, bevel=0.6)                # hanger lug onto the tube
        b.lathe([(0, 0), (1.75, 0.6), (1.75, 2.6), (0, 3.4)], (0, L - 8.0, 10.8), (0, 0, 1), BR, segs=10)
        c = b.cutter()
        c.rod((0, -1.0, 0), (0, L + 1.0, 0), 9.3, SX, segs=20)
        c.rod((0, -2.0, 0), (0, 2.0, 0), 10.6, SX, segs=20)                          # chamber mouth, bright
        if alt is None:
            c.box((-15.0, L - 0.05, -15.0), (15.0, L + 2.0, 15.0), SX)               # the fresh saw cut
            b.replaced_by = "full"
        else:
            b.body([(455.0, 12.0), (470.0, 12.0), (470.0, -38.5), (455.0, -38.5)], 6.5, SB, bevel=1.0, seg=2, smooth=0)
    A.empty("Mount_Barrel", V(0, 0, 0), parent="Receiver", info="Breech face on the bore axis: barrel parts' origin")
    for alt, end in ((None, 288.0), ("full", 488.0)):
        mt = A.part("MagTube" if alt is None else "MagTube_Full", parent="Receiver", pivot=V(0, 27.0, MZ), alt=alt,
                    desc="Magazine tube, " + ("cut flush (3 shells)" if alt is None else "full length (4 shells)")
                    + "; knurled cap", explode=V(0, 0, -60)).mm()
        mt.tube((0, 27.0, MZ), (0, end, MZ), 11.0, 0.0, SB, segs=20)
        mt.lathe([(0, end), (12.2, end), (12.6, end + 2), (12.6, end + 9), (11.4, end + 11), (0, end + 11)],
                 (0, 0, MZ), (0, 1, 0), SB, segs=20)
        c = mt.cutter()
        for k in range(16):
            a = 2 * math.pi * k / 16
            c.push(tr(0, 0, MZ) @ Matrix.Rotation(a, 4, "Y"))
            c.box((-0.6, end + 2.5, 11.8), (0.6, end + 8.5, 13.0), SB)
            c.pop()
        if alt is None:
            mt.replaced_by = "full"
    A.empty("Mount_TubeClamp", V(0, 279.0, MZ - 11.0), parent="MagTube", up=(0, 0, -1),
            info="Light clamp seat on the cut tube, 18 mm wide clamp (270 to 288): 8 mm clear of the pump's front at "
                 "rest (262), 93 mm with the pump back; the tube cap starts at 288")
    A.empty("Mount_TubeClamp_Full", V(0, 430.0, MZ - 11.0), parent="MagTube_Full", up=(0, 0, -1),
            info="Light clamp seat for the full build (421 to 439), clear of the pump (262) and the barrel ring (455)")
    # pump (135 mm fore-end with action bars), bolt, carrier with a shell
    pm = A.part("Pump", parent="Receiver", pivot=V(0, 127.0, MZ), desc="Walnut fore-end, 135 mm, on its slide "
                "sleeve with twin action bars", motion=dict(type="translate", axis=(0, -1, 0), travel=0.085,
                                                            note="pump stroke 85 mm; carries the bolt"),
                explode=V(0, 0, -115)).mm()
    pr = [(0, 127.0), (13.5, 127.0), (14.0, 128.0)]
    for k in range(7):
        y0 = 132.0 + k * 17.0
        pr += [(21.0, y0), (22.5, y0 + 2.5), (22.5, y0 + 12.5), (21.0, y0 + 15.0), (20.2, y0 + 17.0)]
    pr += [(21.5, 253.0), (18.0, 260.0), (14.0, 262.0), (0, 262.0)]
    pm.lathe(pr, (0, 0, MZ), (0, 1, 0), WN, segs=20)
    c = pm.cutter()
    c.rod((0, 120.0, MZ), (0, 270.0, MZ), 11.2, WN, segs=20)
    for sx in (-1, 1):
        pm.box((sx * 9.0 - 1.2, 22.0, MZ + 6.0), (sx * 9.0 + 1.2, 133.0, MZ + 11.0), SB, bevel=0.3)
    pm.tube((0, 123.0, MZ), (0, 133.0, MZ), 12.6, 11.1, SB, segs=20)
    bo = A.part("Bolt", parent="Receiver", pivot=V(0, 0, 0), desc="Bolt: face with extractor claw and firing pin "
                "hole", motion=dict(type="translate", axis=(0, -1, 0), travel=0.085, note="moves with the pump"),
                explode=V(0, -150, 40)).mm()
    bo.box((-11.0, -82.0, -9.5), (11.0, 0.0, 10.5), SB, bevel=0.8)
    bo.box((-12.5, -82.0, -26.0), (12.5, -20.0, -9.5), SB, bevel=0.6)
    bo.after.box((9.2, -6.0, -2.5), (11.8, 0.8, 5.5), SX, bevel=0.3)              # extractor claw (right)
    bo.after.lathe([(0, 0.0), (10.6, 0.0), (10.6, 0.2), (0, 0.2)], (0, -0.1, 0), (0, 1, 0), SX, segs=20)
    c = bo.cutter()
    c.rod((0, -3.0, 0), (0, 1.0, 0), 1.4, SB, segs=8)
    ca = A.part("Carrier", parent="Receiver", pivot=V(0, -90.0, -32.0), desc="Carrier (lifter) with a shell on it",
                motion=dict(type="rotate", axis=(1, 0, 0), travel=17.0, note="lifts the shell to the chamber line "
                            "as the pump comes back"), explode=V(0, -120, -75)).mm()
    ca.body([(-90.0, -36.0), (-14.0, -36.0), (-12.0, -33.0), (-90.0, -33.0)], 10.5, SB, bevel=0.6, seg=1, smooth=0)
    for sx in (-1, 1):
        ca.box((sx * 10.5 - (1.5 if sx > 0 else 0), -86.0, -34.0), (sx * 10.5 + (0 if sx > 0 else 1.5), -20.0, -24.0),
               SB, bevel=0.4)
    ca.lathe([(0, -84.0), (11.2, -84.0), (11.2, -82.8), (10.3, -82.6), (10.3, -14.5), (9.6, -14.0), (0, -14.0)],
             (0, 0, -22.6), (0, 1, 0), "Plastic_Dark", segs=16)
    ca.lathe([(10.32, -84.0), (11.25, -84.0), (11.25, -71.0), (10.32, -71.0)], (0, 0, -22.6), (0, 1, 0), BR, segs=16)
    # trigger, safety, action release
    tg = A.part("Trigger", parent="Receiver", pivot=V(0, -78.0, -46.0), desc="Trigger", explode=V(0, 40, -150),
                motion=dict(type="rotate", axis=(1, 0, 0), travel=-12.0, note="pull")).mm()
    tg.body([(-82.0, -47.0), (-74.0, -47.0), (-72.5, -55.0), (-73.0, -63.0), (-75.5, -69.0), (-79.0, -68.0),
             (-77.0, -62.0), (-77.0, -55.0), (-81.0, -51.0)], 3.4, SB, bevel=0.8, seg=2, smooth=1)
    sf = A.part("Safety", parent="Receiver", pivot=V(0, -118.0, -45.0), desc="Cross-bolt safety behind the guard",
                motion=dict(type="translate", axis=(1, 0, 0), travel=0.004, note="pushed right: safe"),
                explode=V(0, 150, -150)).mm()
    sf.rod((-14.5, -118.0, -45.0), (14.5, -118.0, -45.0), 3.3, SB, segs=12, chamfer=0.5)
    ar = A.part("ActionRelease", parent="Receiver", pivot=V(-12.5, -58.0, -45.0), desc="Action release lever "
                "(left, front of the guard)", motion=dict(type="rotate", axis=(1, 0, 0), travel=12.0,
                                                           note="pressed up to unlock the pump"),
                explode=V(0, 100, -150)).mm()
    ar.body([(-58.0, -42.0), (-44.0, -46.0), (-42.0, -50.0), (-58.0, -49.0)], 1.0, SB, bevel=0.3, seg=1, smooth=0)
    # sawn stock: rasped pistol grip, angled cut face with saw marks; full stock option
    g = A.part("Grip", parent="Receiver", pivot=V(0, -205.0, -12.0), desc="Walnut stock sawn behind the wrist and "
               "rasped to a pistol grip; saw marks on the angled cut", explode=V(0, -70, 0)).mm()
    g.body([(-203, 10), (-226, 4), (-262, -4), (-300, -10), (-309, -20), (-302, -48), (-292, -62), (-276, -72),
            (-258, -73), (-244, -64), (-230, -50), (-216, -42), (-203, -38)], 18.0, WN,
           width=lambda y, z: 18.0 - max(0.0, (-215.0 - y)) * 0.045, bevel=6.0, seg=2, smooth=2)
    c = g.cutter()
    yl = lambda z: -301.0 - (z - 25.0) * 0.0917
    c.prism([(-301.0, 25.0), (-360.0, 25.0), (-360.0, -95.0), (-290.0, -95.0)], -30.0, 30.0, WN)
    for k in range(14):
        z = 8.0 - k * 5.5
        c.box((-30.0, yl(z) - 0.45, z), (30.0, yl(z) + 1.0, z + 0.9), WN)
    g.replaced_by = "full"
    fs = A.part("Stock_Full", parent="Receiver", pivot=V(0, -205.0, -12.0), alt="full", desc="Full walnut stock "
                "with rubber butt pad", explode=V(0, -45, 0)).mm()
    fs.body([(-203.0, 10.0), (-260.0, 1.0), (-400.0, -18.0), (-498.0, -24.0), (-498.0, -128.0), (-470.0, -124.0),
             (-330.0, -72.0), (-270.0, -78.0), (-252.0, -76.0), (-236.0, -62.0), (-218.0, -45.0), (-203.0, -38.0)],
            18.0, WN, bevel=6.0, seg=2, smooth=1, keep=(3, 4))
    fs.body([(-498.0, -23.0), (-519.0, -23.0), (-519.0, -130.0), (-498.0, -129.0)], 19.0, RB, bevel=3.0, seg=2,
            smooth=0)
    A.empty("Mount_Stock", V(0, -205.0, -12.0), parent="Receiver", info="Receiver rear face: stock parts' origin")
    A.empty("Mount_Magazine", V(-18.5, -95.0, -2.0), parent="Receiver", fwd=(0, 1, 0), up=(-1, 0, 0),
            info="Left receiver wall, side-saddle seat (its back plate centre)")
    A.empty("Grip_R", V(0, -262.0, -48.0), parent="Receiver", up=(0, 0.45, 0.89), info="Firing hand on the sawn grip")
    A.empty("Grip_L", V(0, 200.0, MZ - 10.0), parent="Pump", up=(0, 0, 1), info="Support hand round the pump")
    A.empty("Aim_Eye", V(0, -535.0, 17.1), info="Eye on the line from the bead top over the receiver's rear edge "
            "(the bead sits on that edge), 330 mm behind the receiver")
    A.eye = V(0, -535.0, 17.1)
    A.vm_eye = V(0, -470.0, 16.9)
    A.hip = (0.10, 0.02, -0.11, 3.0, 2.0, -5.0)
    A.open_state = {"Pump": 1.0, "Bolt": 1.0, "Carrier": 1.0}
    A.open_view = dict(target=V(12, -40, -2), view=(1.0, 0.1, 0.55))
    A.names = {"Receiver": "receiver", "Barrel": "barrel, sawn 300", "MagTube": "magazine tube", "Pump": "pump",
               "Bolt": "bolt", "Carrier": "carrier + shell", "Trigger": "trigger", "Safety": "safety",
               "ActionRelease": "action release", "Grip": "sawn stock"}
    return A


# =================================================================================================== less-lethal, tool

def build_spray():
    """Pepper spray, OC stream, 50 ml: aluminium canister, actuator with a flip-top safety. Origin at the nozzle
    exit; +Y the stream.

    Reference: a 50 ml OC stream canister of the common police/civil class, from memory: diameter 35 mm, overall
    height 125 mm (can 100 mm + actuator). Approximate figures; class only, no maker.
    """
    A = rig.Assembly("OCS", "SM_Weapon_PepperSpray_A", "PepperSpray", "Less-lethal", dict(
        example="50 ml OC stream canister (common class)", height_mm=125.0, width_mm=35.0,
        other="approximate figures from memory; height and diameter checked"))
    cz0 = -120.0
    cn = A.part("Canister", pivot=V(0, -8.0, cz0), desc="50 ml aluminium canister, painted, with a label band").mm()
    cn.lathe([(0, 0), (15.6, 0), (17.5, 2.5), (17.5, 104.0), (15.0, 110.0), (6.0, 113.5), (6.0, 115.0), (0, 115.0)],
             (0, -8.0, cz0), (0, 0, 1), "Steel_Painted", segs=28)
    cn.lathe([(17.4, 24.0), (17.7, 24.0), (17.7, 84.0), (17.4, 84.0)], (0, -8.0, cz0), (0, 0, 1), PW, segs=28)
    cn.text("OC", 9.0, (0, -8.0 + 17.7, cz0 + 54.0), (-1, 0, 0), (0, 0, 1), 0.2, "Steel_Painted")
    ac = A.part("Actuator", parent="Canister", pivot=V(0, -8.0, cz0 + 115.0), desc="Actuator (press button)",
                motion=dict(type="translate", axis=(0, 0, -1), travel=0.0025, note="pressed 2.5 mm"),
                explode=V(0, 0, 20)).mm()
    ac.lathe([(0, 0), (18.0, 0), (18.0, 6.0), (16.0, 9.0), (0, 9.0)], (0, -8.0, cz0 + 112.0), (0, 0, 1), PB, segs=24)
    ac.box((-9.0, -22.0, -8.0), (9.0, 0.0, -1.0), PB, bevel=1.5)
    ac.rod((0, -1.0, -4.5), (0, 0.6, -4.5), 2.4, PB, segs=12)
    c = ac.cutter()
    c.rod((0, -3.0, -4.5), (0, 1.0, -4.5), 0.7, PB, segs=8)
    c.box((-7.0, -20.0, -2.0), (7.0, -6.0, 1.0), PB)
    fl = A.part("SafetyCap", parent="Actuator", pivot=V(0, -26.0, -1.0), desc="Flip-top safety",
                motion=dict(type="rotate", axis=(1, 0, 0), travel=-115.0, note="flipped back to arm"),
                explode=V(0, -20, 20)).mm()
    fl.box((-10.0, -26.0, -1.0), (10.0, 2.0, 2.5), PB, bevel=1.0)
    fl.box((-10.0, -0.5, -9.0), (10.0, 2.0, 2.5), PB, bevel=0.8)
    A.empty("Grip_R", V(0, -8.0, -55.0), parent="Canister", info="Hand round the canister, thumb on the actuator")
    A.empty("Aim_Eye", V(0, -400.0, 40.0), info="Point-shooting eye line (no sights, no aimed mode in GDD 15.2)")
    A.eye = V(0, -400.0, 40.0)
    A.hip = (0.12, -0.05, -0.15, 3.0, 0.0, -5.0)
    A.open_state = {"SafetyCap": 1.0, "Actuator": 1.0}
    A.open_view = dict(target=V(0, -10, -8), view=(0.7, 0.4, 0.6), width=0.12)
    A.names = {"Canister": "canister 50 ml", "Actuator": "actuator", "SafetyCap": "flip-top safety"}
    return A


def build_cew():
    """Conducted-energy weapon, cartridge type, two probes. Black civilian-market body (police issue is yellow).
    Origin at the upper probe bay's exit; +Y the probe line.

    Reference: TASER X26 class, maker's figures from memory: length 153 mm, height 81 mm, width 33 mm, cartridge
    front with two probe bays 8 deg apart (probes not modelled until W3's spent cartridge).
    """
    A = rig.Assembly("CEW", "SM_Weapon_CEW_A", "CEW", "Less-lethal", dict(
        example="TASER X26 class (cartridge CEW)", length_mm=153.0, height_mm=81.0, width_mm=33.0))
    b = A.part("Body", desc="Body: grip, trigger guard, safety switch, laser and light window").mm()
    b.prism([(-6.0, 9.0), (-116.0, 9.0), (-122.0, 4.0), (-122.0, -18.0), (-140.0, -58.0), (-140.0, -66.0),
             (-132.0, -71.0), (-108.0, -71.0), (-100.0, -62.0), (-90.0, -24.0), (-6.0, -24.0)], -14.5, 14.5, PB,
            bevel=2.4, seg=2)
    b.prism([(-108.0, -24.0), (-131.0, -62.0), (-108.0, -68.0), (-92.0, -26.0)], -16.5, 16.5, PT, bevel=2.5, seg=2)
    b.sweep([(-92.0, -38.0), (-86.0, -46.0), (-70.0, -48.0), (-62.0, -40.0), (-60.0, -25.0)], 9.0, 4.0, PB, bevel=1.0)
    c = b.cutter()
    c.prism([(-90.0, -26.0), (-85.0, -42.5), (-70.0, -44.0), (-64.5, -38.0), (-64.0, -26.0)], -20, 20, PB)
    c.box((-10.0, -6.5, -20.0), (10.0, 1.0, 6.0), PB)                           # cartridge bay
    b.after.box((-5.0, -6.05, 1.5), (5.0, -5.9, 6.0), "Glass_Laminated")         # laser / light window
    b.after.text("CAUTION", 3.0, (14.6, -60.0, -8.0), (0, 1, 0), (0, 0, 1), 0.12, PB)
    ca = A.part("Cartridge", parent="Body", pivot=V(0, -30.0, -7.0), desc="Cartridge: two probe bays, blast doors",
                motion=dict(type="translate", axis=(0, 1, 0), travel=0.040, note="released forward to change"),
                explode=V(0, 50, 0)).mm()
    ca.box((-13.6, -34.0, -22.0), (13.6, 13.0, 8.0), PB, bevel=1.6)
    ca.box((-14.6, -36.0, -23.0), (14.6, -30.0, 9.0), PB, bevel=0.8)
    c = ca.cutter()
    for z in (0.0, -14.0):
        c.rod((0, 8.0, z), (0, 14.0, z), 3.6, PB, segs=14)
    for z in (0.0, -14.0):
        ca.after.lathe([(0, 0), (3.6, 0), (3.6, 0.6), (0, 0.6)], (0, 8.6, z), (0, 1, 0), BR, segs=14)
    ca.after.box((-14.0, -10.0, 8.0), (14.0, 4.0, 8.2), PW)
    tg = A.part("Trigger", parent="Body", pivot=V(0, -70.0, -24.0), desc="Trigger", explode=V(0, 30, -40),
                motion=dict(type="rotate", axis=(1, 0, 0), travel=-10.0, note="pull: one 5 s cycle")).mm()
    tg.sweep([(-69.0, -25.0), (-70.5, -31.0), (-70.0, -37.0), (-72.5, -41.0)], 6.0, 4.4, PB, bevel=0.8)
    sw = A.part("SafetySwitch", parent="Body", pivot=V(0, -112.0, 9.0), desc="Safety switch (ambidextrous)",
                motion=dict(type="rotate", axis=(1, 0, 0), travel=-30.0, note="up: armed"),
                explode=V(0, -20, 25)).mm()
    sw.box((-17.0, -116.0, 3.0), (17.0, -106.0, 8.0), PB, bevel=1.0)
    A.empty("Mount_Magazine", V(0, -30.0, -7.0), parent="Body", info="Cartridge bay: a cartridge's origin")
    A.empty("Grip_R", V(0, -114.0, -46.0), parent="Body", up=(0, 0.45, 0.89), info="Firing hand on the grip")
    A.empty("Grip_L", V(-24.0, -108.0, -54.0), parent="Body", up=(0, 0.45, 0.89), info="Support hand")
    A.empty("Aim_Eye", V(0, -520.0, 12.0), info="Over the top sight line, 400 mm behind the body")
    A.eye = V(0, -520.0, 12.0)
    A.hip = (0.125, -0.06, -0.15, 5.0, 2.0, -8.0)
    A.open_state = {"Cartridge": 1.0, "SafetySwitch": 1.0}
    A.open_view = dict(target=V(0, 0, -6), view=(0.6, 0.7, 0.4), width=0.2)
    A.names = {"Body": "body", "Cartridge": "cartridge", "Trigger": "trigger", "SafetySwitch": "safety switch"}
    return A


def build_hammer():
    """Club (lump) hammer, 1.25 kg: forged head with ground faces and chamfers, fibreglass shaft, rubber grip.
    Origin at the butt of the handle; +Z up the handle, +Y the striking face.

    Reference: 1.25 kg club hammer (common European pattern), from memory: overall length 280 mm, head 118 mm long
    with 40 mm square faces. Head volume here 0.158 l = 1.24 kg of steel.
    """
    A = rig.Assembly("HMR", "SM_Weapon_ClubHammer_A", "ClubHammer", "Tool (force)", dict(
        example="1.25 kg club hammer, common European pattern", height_mm=280.0, length_mm=118.0, width_mm=40.0,
        other="here 'length' is the head (along the blow) and 'height' the overall length"))
    hd = A.part("Head", pivot=V(0, 0, 255.0), desc="Forged head, ground striking faces").mm()
    hd.push(tr(0, 0, 255.0))
    hd.prism([(-59.0, -14.0), (-59.0, 14.0), (-53.0, 20.0), (53.0, 20.0), (59.0, 14.0), (59.0, -14.0), (53.0, -20.0),
              (-53.0, -20.0)], -20.0, 20.0, SB, plane="yz", bevel=1.5)
    hd.pop()
    hd.after.push(tr(0, 0, 255.0))
    for sy in (-1, 1):
        hd.after.box((-17.0, sy * 59.0 - (0.4 if sy > 0 else 0.0), -17.0),
                     (17.0, sy * 59.0 + (0.0 if sy > 0 else 0.4), 17.0), SX, bevel=0.6)
    hd.after.pop()
    c = hd.cutter()
    c.push(tr(0, 0, 255.0))
    for sx in (-1, 1):
        c.prism([(sx * 20.5, -59.5), (sx * 20.5, -48.0), (sx * 15.0, -59.5)], -30, 30, SB, plane="xy")
        c.prism([(sx * 20.5, 59.5), (sx * 20.5, 48.0), (sx * 15.0, 59.5)], -30, 30, SB, plane="xy")
    c.pop()
    hd.after.text("1250 g", 6.0, (20.05, 0.0, 255.0), (0, 1, 0), (0, 0, 1), 0.2, SB)
    hn = A.part("Handle", parent="Head", pivot=V(0, 0, 0), desc="Fibreglass shaft with moulded rubber grip").mm()
    hn.lathe([(0, 0), (15.5, 0), (17.0, 4.0), (17.0, 14.0), (15.0, 22.0), (16.5, 60.0), (16.5, 112.0), (14.0, 130.0),
              (0, 130.0)], (0, 0, 0), (0, 0, 1), RB, segs=20)
    hn.prism(rrect(-12.0, -16.0, 12.0, 16.0, 6.0, 3), 125.0, 274.0, PB, plane="xy", bevel=0.8)
    A.empty("Grip_R", V(0, 0, 70.0), parent="Handle", fwd=(0, 1, 0), up=(0, 0, 1), info="Hand round the grip")
    A.open_state = {}
    A.names = {"Head": "head 1.25 kg", "Handle": "handle"}
    return A


# =================================================================================================== batch views

def contact_sheet(scene, asms, metrics, out, log, materials, cove, L):
    """Every weapon's right elevation side by side at one scale (orthographic), with name and overall length."""
    coll = RR._coll(scene, "Sheet")
    placed, labels = [], []
    x, y, row_h = 0.0, 0.0, 0.0
    for a in asms:
        a.configure(())
        a.pose()
        mn, mx = a.bounds()
        w, h = mx.y - mn.y, mx.z - mn.z
        if x > 0 and x + w > 1.25:
            x, y = 0.0, y - row_h - 0.16
            row_h = 0.0
        a.root.matrix_world = Matrix.Translation((0, x - mn.y, y - mx.z))
        placed.append(a)
        m = metrics[a.name]["measured"]
        size = max(m.get("length_mm", 0), m.get("height_mm", 0))
        t = RR.text_obj(coll, f"sheet_{a.key}", f"{a.name}\n{size:.0f} mm overall", 0.022, materials, align="LEFT",
                        valign="TOP")
        RR.face_camera(t, (0, 1, 0), (0, 0, 1), (0.3, x, y - h - 0.02))
        labels.append(t)
        x += w + 0.16
        row_h = max(row_h, h + 0.08)
        for o in a.objects():
            o.hide_render = False
    bar = RR.scale_bar(coll, materials, Vector((0.3, 0.0, y - row_h - 0.05)), (0, 1, 0), (0, 0, 1), name="sheet_bar")
    bpy.context.view_layer.update()
    pts = []
    for a in placed:
        mn, mx = a.bounds()
        pts += [mn, mx]
    pts += [Vector((0, 0, y - row_h - 0.08))]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) / 2
    aspect = scene.render.resolution_x / scene.render.resolution_y
    mx.y += 0.12
    scale = max(mx.z - mn.z, (mx.y - mn.y) / aspect) * 1.1
    R.camera(scene, "Cam", (3.0, c.y, c.z), (0, c.y, c.z), ortho=scale)
    RR.place_cove(cove, c, Vector((1, 0, 0)), mn.z - 0.5, back=1.2)
    RR.place_lights(L, c, Vector((1, 0, 0)), dist=2.5, k=2.0)
    st = R.render(scene, os.path.join(out, "contact_sheet.png"), log)
    for a in placed:
        a.root.matrix_world = Matrix.Identity(4)
        for o in a.objects(include_alt=True):
            o.hide_render = True
    for o in labels + bar:
        o.hide_render = True
    return {"file": "contact_sheet.png", "stats": st, "scale": "one orthographic scale for all (100 mm bar)"}


def bench(scene, asms, out, log, materials, cove, L):
    """All weapons laid on their left side on a dark rubber mat, seen from above at a bench angle."""
    coll = RR._coll(scene, "Bench")
    mat = rig.Solid("BenchMat")
    mat.box((-0.5, -0.36, -0.012), (0.5, 0.42, 0.0), RB, bevel=0.003)
    mobj = rig._to_object(mat, coll, materials, "BenchMat")
    order = sorted(asms, key=lambda a: -metrics_len(a))
    big = [a for a in order if metrics_len(a) > 0.4]
    small = [a for a in order if metrics_len(a) <= 0.4]
    yrow = 0.36
    for a in big:
        a.configure(())
        a.pose()
        mn, mx = a.bounds()
        rot = Matrix.Rotation(math.radians(-90), 4, "Y") if a.key != "HMR" else Matrix.Rotation(math.radians(-90), 4, "X")
        a.root.matrix_world = Matrix.Translation((-(mn.y + mx.y) / 2 * 0 - 0.0, yrow, 0.0)) @ Matrix.Rotation(
            math.radians(-90), 4, "Z") @ rot
        bpy.context.view_layer.update()
        bmn, bmx = a.bounds()
        a.root.matrix_world = Matrix.Translation((-(bmn.x + bmx.x) / 2, -(bmn.y + bmx.y) / 2 + yrow, -bmn.z)) @ \
            a.root.matrix_world
        yrow -= (bmx.y - bmn.y) + 0.05
        for o in a.objects():
            o.hide_render = False
    x = -0.46
    for a in small:
        a.configure(())
        a.pose()
        rot = Matrix.Rotation(math.radians(-90), 4, "Y") if a.key != "HMR" else Matrix.Rotation(math.radians(-90), 4, "X")
        a.root.matrix_world = Matrix.Rotation(math.radians(-90), 4, "Z") @ rot
        bpy.context.view_layer.update()
        bmn, bmx = a.bounds()
        a.root.matrix_world = Matrix.Translation((x - bmn.x, yrow - bmx.y, -bmn.z)) @ a.root.matrix_world
        x += (bmx.x - bmn.x) + 0.05
        for o in a.objects():
            o.hide_render = False
    bpy.context.view_layer.update()
    R.camera(scene, "Cam", (0.0, -0.72, 0.86), (0.0, 0.03, 0.0), fov=46.0)
    RR.place_cove(cove, Vector((0, 0, 0)), Vector((0, -1, 0)), -0.02, back=1.4)
    RR.place_lights(L, Vector((0, 0, 0)), Vector((0, -1, 0)), dist=1.4, k=0.4)
    R.world(scene, "#9A9A9A", 0.12)
    st = R.render(scene, os.path.join(out, "loadout_bench.png"), log)
    R.world(scene, "#9A9A9A", RR.WORLD_STRENGTH)
    for a in asms:
        a.root.matrix_world = Matrix.Identity(4)
        for o in a.objects(include_alt=True):
            o.hide_render = True
    mobj.hide_render = True
    return {"file": "loadout_bench.png", "stats": st}


def metrics_len(a):
    a.configure(())
    a.pose()
    mn, mx = a.bounds()
    return max(mx.y - mn.y, mx.z - mn.z)


BUILDERS = [("PST", build_pistol), ("RPL", build_replica), ("REV", build_revolver), ("SHG", build_shotgun),
            ("OCS", build_spray), ("CEW", build_cew), ("HMR", build_hammer)]


# =================================================================================================== metrics

def u3(v):
    return [round(v.x, 4), round(v.z, 4), round(v.y, 4)]


def measure(asm):
    asm.configure(())
    asm.pose()
    mn, mx = asm.bounds()
    size = (mx - mn) * 1000
    ref = asm.reference
    barrel = None
    bar = asm.parts.get("Barrel")
    if bar is not None and getattr(asm, "breech_y", None) is not None:
        ys = [(bar.obj.matrix_world @ v.co).y for v in bar.obj.data.vertices]
        barrel = (max(ys) - asm.breech_y) * 1000
    got = {"length_mm": round(size.y, 1), "height_mm": round(size.z, 1), "width_mm": round(size.x, 1)}
    if barrel is not None:
        got["barrel_mm"] = round(barrel, 1)
    checks = {}
    for k, v in got.items():
        if ref.get(k):
            dev = (v - ref[k]) / ref[k] * 100
            checks[k] = {"reference": ref[k], "model": v, "deviation_pct": round(dev, 2),
                         "within_3pct": abs(dev) <= 3.0 if k != "width_mm" else None}
    return got, checks


def asm_metrics(asm):
    got, checks = measure(asm)
    ref = asm.reference
    if ref.get("full_length_mm"):
        asm.configure(("full",))
        asm.pose()
        mn, mx = asm.bounds()
        bf = asm.parts["Barrel_Full"]
        ys = [(bf.obj.matrix_world @ v.co).y for v in bf.obj.data.vertices]
        for k, v, r in (("full_length_mm", (mx.y - mn.y) * 1000, ref["full_length_mm"]),
                        ("full_barrel_mm", (max(ys) - asm.breech_y) * 1000, ref["full_barrel_mm"])):
            got[k] = round(v, 1)
            checks[k] = {"reference": r, "model": round(v, 1), "deviation_pct": round((v - r) / r * 100, 2),
                         "within_3pct": abs((v - r) / r * 100) <= 3.0}
        asm.configure(())
    parts = {}
    for p in asm.parts.values():
        parts[p.part] = {
            "description": p.desc, "parent": p.parent or asm.name, "option": p.alt,
            "pivot_unity_m": u3(p.pivot), "triangles": p.tris, "material_slots": p.slots_used,
            "motion": None if not p.motion else {
                "type": p.motion["type"], "axis_unity": [p.motion["axis"][0], p.motion["axis"][2], p.motion["axis"][1]],
                "travel": p.motion["travel"], "unit": "m" if p.motion["type"] == "translate" else "deg",
                "note": p.motion.get("note", "")},
            "degenerate_faces": p.degenerate_faces, "open_edges": p.open_edges,
            "nonmanifold_edges": p.nonmanifold_edges}
    empties = {}
    for e in asm.empties:
        empties[e["name"]] = {"parent": e["parent"] or asm.name, "position_unity_m": u3(e["loc"]),
                              "forward_unity": u3(e["fwd"]), "up_unity": u3(e["up"]), "info": e["info"]}
    default_tris = asm.triangles(())
    alts = sorted({p.alt for p in asm.parts.values() if p.alt})
    slots = sorted({s for p in asm.parts.values() for s in p.slots_used})
    return {
        "weapon_id": asm.weapon_id, "class": asm.klass, "reference": asm.reference, "measured": got,
        "reference_check": checks,
        "triangles_default_build": default_tris, "budget": rig.budget("hero"), "within_budget": default_tris <= 8000,
        "triangles_with_options": {a: asm.triangles((a,)) for a in alts},
        "parts": parts, "mounts": {k: v for k, v in empties.items() if k.startswith("Mount_")},
        "hands_and_eye": {k: v for k, v in empties.items() if not k.startswith("Mount_")},
        "material_slots": slots, "unknown_slots": [s for s in slots if s not in MAT.CLASSES],
        "action_open_state": getattr(asm, "open_state", {}), "notes": asm.notes,
        "fbx": f"Art/Export/{BATCH}/{asm.name}.fbx"}


# =================================================================================================== main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    views = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 128
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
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
    coll = bpy.data.collections.new("Weapons")
    scene.collection.children.link(coll)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    asms, metrics = [], {}
    for key, fn in BUILDERS:
        if only and key not in only:
            continue
        a = fn()
        a.build(coll, materials, log)
        path = a.export_fbx(export_dir)
        e = asm_metrics(a)
        metrics[a.name] = e
        asms.append(a)
        log(f"{a.name}: {e['triangles_default_build']} tris (options {e['triangles_with_options']}), measured "
            f"{e['measured']}, check {[(k, v['deviation_pct']) for k, v in e['reference_check'].items()]}, "
            f"degenerate {[(k, p['degenerate_faces']) for k, p in e['parts'].items() if p['degenerate_faces']]}, open edges "
            f"{sum(p['open_edges'] for p in e['parts'].values())}, fbx {os.path.basename(path)}")
    views_out = {}
    if not no_render:
        device = R.setup_cycles(scene, samples=samples)
        log(f"cycles device {device}")
        _, cove, _ = RV.studio(scene, materials)
        R.world(scene, "#9A9A9A", RR.WORLD_STRENGTH)
        for o in bpy.data.collections["Studio"].objects:
            if o.type == "LIGHT":
                o.data.energy = 0.0
        L = RR.lights_for(scene, bpy.data.collections["Studio"])
        for a in asms:
            for b in asms:
                for o in b.objects(include_alt=True):
                    o.hide_render = True
            a.configure(())
            a.pose()
            v = {}
            want = lambda k: views is None or k in views
            length = metrics[a.name]["measured"]["length_mm"]
            lab = f"{a.name}   overall length {length:.0f} mm"
            if want("right"):
                v["right"] = RR.elevation(scene, a, "right", os.path.join(out, f"{a.name}_right.png"), log, materials,
                                          cove, L, label=lab)
            if want("left"):
                v["left"] = RR.elevation(scene, a, "left", os.path.join(out, f"{a.name}_left.png"), log, materials,
                                         cove, L, label=lab)
            if want("34"):
                v["three_quarter"] = RR.three_quarter(scene, a, os.path.join(out, f"{a.name}_34.png"), log, cove, L)
            vm = getattr(a, "vm_eye", None) or getattr(a, "eye", None)
            if vm is not None:
                if want("fp_aim") and a.key != "HMR":
                    v["fp_aim"] = RR.first_person(scene, a, os.path.join(out, f"{a.name}_fp_aim.png"), log, cove, L, vm,
                                                  fov=VM_FOV, materials=materials)
                if want("fp_aim") and a.key != "HMR":
                    v["fp_aim_detail"] = RR.first_person(scene, a, os.path.join(out, f"{a.name}_fp_aim_detail.png"),
                                                         log, cove, L, vm, fov=20.0, materials=materials)
                if want("fp_hip"):
                    v["fp_hip"] = RR.first_person(scene, a, os.path.join(out, f"{a.name}_fp_hip.png"), log, cove, L,
                                                  vm, hip=a.hip, fov=VM_FOV, materials=materials)
            if want("silhouette"):
                v["silhouette"] = RR.silhouette(scene, a, os.path.join(out, f"{a.name}_silhouette.png"), log, cove, L,
                                                materials)
            if want("open") and getattr(a, "open_state", None):
                a.pose(a.open_state)
                ov = a.open_view
                v["action_open"] = RR.detail(scene, a, os.path.join(out, f"{a.name}_action_open.png"), log, cove, L,
                                             ov["target"], ov["view"], width=ov.get("width", 0.25))
                a.pose()
            if want("exploded"):
                v["exploded"] = RR.exploded(scene, a, os.path.join(out, f"{a.name}_exploded.png"), log, materials,
                                            cove, L, a.names)
            views_out[a.name] = v
            for o in a.objects(include_alt=True):
                o.hide_render = True
        if only is None and (views is None or "sheet" in views):
            views_out["_batch"] = {"contact_sheet": contact_sheet(scene, asms, metrics, out, log, materials, cove, L)}
        if only is None and (views is None or "bench" in views):
            views_out.setdefault("_batch", {})["bench"] = bench(scene, asms, out, log, materials, cove, L)
    blend = os.path.join(HERE, BATCH + ".blend")
    for o in scene.objects:
        o.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    mpath = os.path.join(out, "metrics.json")
    old = json.load(open(mpath, encoding="utf-8")) if os.path.isfile(mpath) else {}
    data = {"batch": BATCH, "round": round_no, "units": "Unity axes (x right, y up, z forward); metres unless named",
            "weapons": dict(old.get("weapons", {}), **metrics),
            "views": dict(old.get("views", {}), **views_out)}
    for k, v in old.items():
        if k not in data:
            data[k] = v
    data["decisions"] = DECISIONS
    with open(mpath, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


DECISIONS = [
    "Scope of round 1: seven of the nine GDD 15.2 weapons. The compact SMG and the folding-stock rifle are the next "
    "round (depth over count); none of the L1 staff, guards or police carry them (GDD 15.9, 15.15).",
    "Weapon frame: origin on the bore axis at the breech face, +Y muzzle, +Z up, +X right; every part's origin is its "
    "pivot; rest pose = action closed, hammer down, everything home.",
    "Option parts (threaded pistol barrel; shotgun full barrel and full stock) ship in the same FBX as siblings of the "
    "part they replace; metrics give triangles with each option fitted.",
    "Mount points beyond the five names: Mount_Barrel (replica, shotgun: barrel swaps of GDD 15.5), Mount_Stock "
    "(shotgun), Mount_TubeClamp (shotgun: the light fits by clamp on the magazine tube, GDD 15.5).",
    "Aim_Eye 400 mm behind the rear sight on handguns (a real two-hand hold is 500 to 600 mm; 400 mm is the brief's "
    "first-person distance at the 75 deg field of view). The sawn-off has no bead (it went with the cut): eye on the "
    "receiver line.",
    "Pistol slide travel 41 mm (clears the 29.7 mm cartridge), held open at 38 mm; barrel unlocks by a 1.46 deg tilt.",
    "Replica: PPK/S-class shape (what most 9 mm P.A.K. replicas copy); no external slide stop on that class (the "
    "follower holds the slide); barrel blocked by an insert and a visible cross pin; slide and frame in Steel_Blued "
    "standing for black-finished zinc alloy.",
    "Revolver: crane swings out 80 deg to the left about an axis 16 mm below-left of the cylinder axis; ejector stroke "
    "12.7 mm carries the five rounds; cylinder indexes 72 deg.",
    "Shotgun: a 30 cm barrel with a flush-cut tube holds 3 + 1 of 70 mm shells, not the 4 + 1 of GDD 15.2; the model "
    "keeps the tube flush with the muzzle (open point for the design).",
    "Materials: Polymer_Black uses the brief's #1F2124 (sRGB luma 33), below the art bible's non-metal floor of 40; "
    "kept as specified, flagged for the art lead. Added beyond the brief: Polymer_Black_Textured (grip texture), "
    "Wood_Walnut_Oiled (shotgun furniture, an old hunting pump), Steel_Bare (saw cut, ground faces, bores).",
    "CEW body black (civil-market unit; police issue is yellow); pepper spray can in Steel_Painted with a white "
    "label band.",
    "Markings are generic calibre or weight only (9x19, 9 mm P.A.K., 12 GA, 1250 g, OC, CAUTION); no maker marks, "
    "logos or serial numbers.",
]

if __name__ == "__main__":
    main()
