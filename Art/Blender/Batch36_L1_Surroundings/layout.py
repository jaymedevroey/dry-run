"""Batch36 layout: what the other zones already cover, the canal corridors, and the hinterland that is left to the skirt.

Level frame: x east, y up, z north, metres. Coverage of the other zones (LEVEL_L1 12, 12.1):
- Batch28 (backdrop) covers its land: x >= -165, z >= -62, within 432 m of (2, 0), except its holes, of which the
  far-bank holes (west of the west arm below z 58, south of the south arm west of x 15.2) are only partly filled;
- Batch27 (west far bank) covers the west bank from the towpath to WEST_EDGE, and the warehouses B20, B21;
- Batch26 (south far bank) covers the south bank from the towpath to z -45;
- Batch21 (quay and canal) and this batch cover the water.
"""

import math

CEN = (2.0, 0.0)
BASE_FAR = -0.3
WEST_EDGE = -80.0        # west end of the west bank ground (Batch36 westbank.py)


def in_land(x, z):
    return z >= -62.0 and x >= -165.0 and math.hypot(x - CEN[0], z - CEN[1]) <= 432.0


def in_rect(x, z, x0, x1, z0, z1):
    return x0 <= x <= x1 and z0 <= z <= z1


# the canal north of the bridge: full width round a 60 m bend to the west, then a short straight run to a road
# (Batch36 canal.py builds it); angles from east towards north
CURVE_C = (-77.6, 66.0)        # the bend starts 11 m past the bridge: through its arch the water is seen to run on, then turn
CURVE_R = (53.6, 66.4)
CURVE_END = 78.0
RUN_LEN = 16.0


def curve_polar(x, z):
    dx, dz = x - CURVE_C[0], z - CURVE_C[1]
    return math.hypot(dx, dz), math.degrees(math.atan2(dz, dx))


def in_run(x, z, margin_in=3.5, margin_out=0.5):
    th = math.radians(CURVE_END)
    rm = (CURVE_R[0] + CURVE_R[1]) / 2
    sx, sz = CURVE_C[0] + rm * math.cos(th), CURVE_C[1] + rm * math.sin(th)
    ux, uz = -math.sin(th), math.cos(th)
    nx, nz = -uz, ux                         # towards the inside of the bend
    u = (x - sx) * ux + (z - sz) * uz
    v = (x - sx) * nx + (z - sz) * nz
    half = (CURVE_R[1] - CURVE_R[0]) / 2
    return -0.5 <= u <= RUN_LEN + 1.0 and -half - margin_out <= v <= half + margin_in


def in_curve(x, z, margin_in=3.5, margin_out=0.5):
    r, th = curve_polar(x, z)
    return z >= CURVE_C[1] and -2.0 <= th <= CURVE_END + 0.5 and CURVE_R[0] - margin_in <= r <= CURVE_R[1] + margin_out


def in_canal(x, z):
    if in_rect(x, z, -24.0, -11.2, -27.0, CURVE_C[1]):  # west arm to the bend's start
        return True
    if in_rect(x, z, -24.0, 15.2, -27.0, -15.6):        # south arm
        return True
    return in_curve(x, z) or in_run(x, z)

def covered_far(x, z):
    """the parts of Batch28's far-bank holes that a near zone fills"""
    return (in_rect(x, z, WEST_EDGE, -24.0, 0.0, 64.5) or in_rect(x, z, -40.0, -24.0, -45.0, 0.0)
            or in_rect(x, z, -24.0, 15.2, -45.0, -27.0))


def underlay(x, z):
    """the near far-bank cores whose ground has slits (the gap trees between the south warehouses and the terrace,
    behind the warehouses B20 and B21): the skirt runs on under them, below every surface there (-1.65)"""
    return in_rect(x, z, -40.0, -24.0, -45.0, 0.0) or in_rect(x, z, -24.0, 15.2, -45.0, -27.0)


def hinterland(x, z):
    """ground no other zone covers"""
    if not in_land(x, z):
        return True
    farzone = (x < -11.2 and z < 58.0) or (x < 15.2 and z < -15.6)
    if not farzone:
        return False
    return not covered_far(x, z) and not in_canal(x, z)
