"""Hand shapes and the grip actions of SK_Player_Arms_A (Batch11).

Shapes are (MCP, PIP, DIP) flexion in degrees per finger, positive closing; spread toward the thumb at the MCP; thumb
(CMC flex, CMC spread, MCP, IP). Grip actions place the hand on the tool's handle (grips.place_hand), solve the arm from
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
    "fist":    dict(f={"Index": (88, 102, 62), "Middle": (90, 104, 62), "Ring": (90, 104, 60), "Pinky": (90, 100, 58)},
                    s={"Index": 0, "Middle": 0, "Ring": 0, "Pinky": 0}, t=(38, 28, 38, 32)),
    "pinch":   dict(f={"Index": (38, 52, 24), "Middle": (30, 40, 20), "Ring": (34, 46, 22), "Pinky": (40, 50, 24)},
                    s={"Index": 0, "Middle": 0, "Ring": -2, "Pinky": -4}, t=(30, 30, 22, 20)),
    "pen":     dict(f={"Index": (34, 38, 14), "Middle": (46, 56, 26), "Ring": (64, 74, 34), "Pinky": (70, 78, 36)},
                    s={"Index": 0, "Middle": -2, "Ring": -4, "Pinky": -6}, t=(26, 34, 16, 14)),
    "hook":    dict(f={"Index": (10, 70, 40), "Middle": (10, 74, 40), "Ring": (12, 74, 40), "Pinky": (14, 72, 40)},
                    s={"Index": 0, "Middle": 0, "Ring": 0, "Pinky": 0}, t=(10, 10, 10, 10)),
}


def apply_shape(rots, side, shape, open_by=0.0):
    sh = SHAPES[shape] if isinstance(shape, str) else shape
    for name, f in sh["f"].items():
        f = tuple(max(0.0, a * (1.0 - open_by)) for a in f)
        AR.set_finger(rots, side, name, f, AR.mirror_spread(side, sh["s"].get(name, 0.0)))
    t = sh["t"]
    rots["Thumb_01" + side] = AR.finger_rot(t[0], AR.mirror_spread(side, t[1]))
    rots["Thumb_02" + side] = AR.finger_rot(t[2])
    rots["Thumb_03" + side] = AR.finger_rot(t[3])


def thumb(rots, side, cmc, spread, mcp, ip, roll=0.0):
    rots["Thumb_01" + side] = AR.finger_rot(cmc, AR.mirror_spread(side, spread), AR.mirror_spread(side, roll))
    rots["Thumb_02" + side] = AR.finger_rot(mcp)
    rots["Thumb_03" + side] = AR.finger_rot(ip)
