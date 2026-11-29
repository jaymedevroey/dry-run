"""Hand shapes and the grip actions of SK_Player_Arms_A (Batch11).

Shapes are (MCP, PIP, DIP) flexion in degrees per finger, positive closing; spread toward the thumb at the MCP; thumb
(CMC flex, CMC spread, MCP, IP, optional CMC roll = opposition). Grip actions place the hand on the tool's handle (grips.place_hand), solve the arm from
the body-fixed shoulder and close the fingers that hold onto the surface (grips.Fitter.curl).
"""

import math

from mathutils import Quaternion, Vector

import armrig as AR

SHAPES = {
    "flat":    dict(f={"Index": (0, 0, 0), "Middle": (0, 0, 0), "Ring": (0, 0, 0), "Pinky": (0, 0, 0)},
                    s={"Index": 3, "Middle": 0, "Ring": -3, "Pinky": -7}, t=(0, 0, 0, 0)),
    "relaxed": dict(f={"Index": (14, 22, 10), "Middle": (18, 28, 12), "Ring": (22, 32, 14), "Pinky": (26, 36, 16)},
                    s={"Index": 2, "Middle": 0, "Ring": -2, "Pinky": -5}, t=(8, 5, 12, 10)),
    "fist":    dict(f={"Index": (90, 110, 84), "Middle": (90, 110, 84), "Ring": (90, 108, 80), "Pinky": (90, 104, 76)},
                    s={"Index": 0, "Middle": 0, "Ring": 0, "Pinky": 0}, t=(40, -10, 10, 0, 0)),          # thumb pad over the middle finger's middle phalanx (searched)
    "pinch":   dict(f={"Index": (55, 65, 35), "Middle": (30, 40, 20), "Ring": (34, 46, 22), "Pinky": (40, 50, 24)},
                    s={"Index": 0, "Middle": 0, "Ring": -2, "Pinky": -4}, t=(20, 0, 0, 0, 60)),            # thumb pad on the index pad (searched; roll capped at the contract's 60)
    "pen":     dict(f={"Index": (50, 58, 30), "Middle": (56, 64, 32), "Ring": (66, 76, 36), "Pinky": (72, 80, 38)},
                    s={"Index": 0, "Middle": -2, "Ring": -4, "Pinky": -6}, t=(20, 0, 0, 0, 60)),   # round 2: pads opposed
    "hook":    dict(f={"Index": (10, 70, 40), "Middle": (10, 74, 40), "Ring": (12, 74, 40), "Pinky": (14, 72, 40)},
                    s={"Index": 0, "Middle": 0, "Ring": 0, "Pinky": 0}, t=(10, 10, 10, 10)),
}


def apply_shape(rots, side, shape, open_by=0.0):
    sh = SHAPES[shape] if isinstance(shape, str) else shape
    for name, f in sh["f"].items():
        f = tuple(max(0.0, a * (1.0 - open_by)) for a in f)
        AR.set_finger(rots, side, name, f, AR.mirror_spread(side, sh["s"].get(name, 0.0)))
    t = sh["t"]
    roll = t[4] if len(t) > 4 else 0.0          # opposition (round 2)
    rots["Thumb_Roll" + side] = Quaternion(Vector((0, 1, 0)), math.radians(AR.mirror_spread(side, roll)))
    rots["Thumb_01" + side] = AR.finger_rot(t[0], AR.mirror_spread(side, t[1]))
    rots["Thumb_02" + side] = AR.finger_rot(t[2])
    rots["Thumb_03" + side] = AR.finger_rot(t[3])


def thumb(rots, side, cmc, spread, mcp, ip, roll=0.0):
    rots["Thumb_Roll" + side] = Quaternion(Vector((0, 1, 0)), math.radians(AR.mirror_spread(side, roll)))
    rots["Thumb_01" + side] = AR.finger_rot(cmc, AR.mirror_spread(side, spread))
    rots["Thumb_02" + side] = AR.finger_rot(mcp)
    rots["Thumb_03" + side] = AR.finger_rot(ip)
