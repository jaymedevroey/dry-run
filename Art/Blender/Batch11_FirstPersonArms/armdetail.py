"""Glove and sleeve detail (Batch11): where every material is, and the forms the high poly adds to the limit surface.

Everything here is a function of a point in the bind pose's hand frame (mm) and its normal, so one definition drives
both the high-poly displacement (forms of a millimetre and more) and the texture pass (classes, seams, stitches, grain,
knit), and the two always agree.

Glove (a mechanic's glove: Mechanix-type construction as sold, no brand): synthetic leather palm that wraps the
fingertips and the thumb's palm side; stretch back; a padded synthetic-leather strip over the knuckles; fourchette-type
side seams on every finger; elastic shirred wrist; hook-and-loop strap over the back of the cuff with a moulded rubber
pull tab. Sleeve: work jacket shell (cotton canvas), knit rib cuff sewn inside the sleeve end, underarm seam.
"""

import math

import numpy as np

import armgeo as G

LEATHER, STRETCH, RUBBER, SHELL, RIB = range(5)
CLASS_NAMES = ["Glove_Leather_Synthetic", "Glove_Stretch", "Glove_Rubber_Tab", "Sleeve_Canvas", "Sleeve_Rib_Knit"]


def _segments():
    """Finger and thumb bone segments (a, b, dorsal axis, name, index) in the hand frame."""
    segs = []
    for name in G.FINGERS:
        J = G.finger_joints(name)
        _, x, y, z = G.finger_frame(name)
        for k in range(3):
            segs.append((J[k], J[k + 1], z, name, k))
    T = G.thumb_joints()
    for k in range(3):
        ax = G._norm(T[k + 1] - T[k])
        segs.append((T[k], T[k + 1], G.thumb_nail(ax), "Thumb", k))
    return segs


SEGS = _segments()


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def band(x, c, half, soft):
    """1 inside |x - c| < half, falling to 0 over `soft`."""
    return 1.0 - smooth(half, half + soft, np.abs(x - c))


def fields(P, N, is_sleeve):
    """Per point: dict of fields used by the class map and the details."""
    n = len(P)
    f = {}
    # nearest finger or thumb segment
    best = np.full(n, 1e9)
    seg_i = np.full(n, -1)
    s_along = np.zeros(n)
    for i, (a, b, z, name, k) in enumerate(SEGS):
        ab = b - a
        L = np.linalg.norm(ab)
        t = np.clip(((P - a) @ ab) / (L * L), 0, 1)
        q = a + np.outer(t, ab)
        d = np.linalg.norm(P - q, axis=1)
        take = d < best
        best[take] = d[take]
        seg_i[take] = i
        s_along[take] = (t * L)[take]
    f["seg"] = seg_i
    f["seg_d"] = best
    f["s"] = s_along
    on_finger = (best < 17.0) & (P[:, 1] > 60.0)
    # thumb: within its tube radius
    thumb = np.array([SEGS[i][3] == "Thumb" if i >= 0 else False for i in seg_i])
    on_finger |= thumb & (best < 20.0)
    f["on_finger"] = on_finger & ~is_sleeve
    f["thumb"] = thumb & f["on_finger"]
    dors = np.zeros((n, 3))
    dors[:, 2] = 1.0
    for i, (a, b, z, name, k) in enumerate(SEGS):
        m = (seg_i == i) & f["on_finger"]
        dors[m] = z
    f["dorsal"] = np.einsum("ij,ij->i", N, dors)          # +1 on the back, -1 on the palm side
    # distal segment and how far from the fingertip
    is_distal = np.array([SEGS[i][4] == 2 if i >= 0 else False for i in seg_i]) & f["on_finger"]
    seglen = np.array([np.linalg.norm(SEGS[i][1] - SEGS[i][0]) if i >= 0 else 1.0 for i in seg_i])
    f["from_tip"] = np.where(is_distal, seglen - s_along, 99.0)
    f["joint_s"] = s_along               # distance from the segment's proximal joint
    f["seglen"] = seglen
    # distance to the nearest PIP joint (the knuckle pads on the back of the fingers)
    pip = np.full(n, 1e9)
    for name in G.FINGERS:
        J = G.finger_joints(name)
        pip = np.minimum(pip, np.linalg.norm(P - J[1], axis=1))
    f["pip_d"] = pip
    # the thumb's base: along the metacarpal (segment 0 of the thumb)
    th0 = np.array([SEGS[i][3] == "Thumb" and SEGS[i][4] == 0 if i >= 0 else False for i in seg_i])
    f["thumb_base_s"] = np.where(th0, s_along, -99.0)
    return f


def palm_patch(P, f):
    """The leather reinforcement over the palm: from the heel of the hand to below the knuckles, inside the sides."""
    x, y = P[:, 0], P[:, 1]
    return (band(y, 46.0, 36.0, 2.0) * band(x, -3.0, 33.0, 2.0) * smooth(-0.35, -0.55, -f["dorsal"] * -1)
            * (f["dorsal"] < -0.35) * ~f["on_finger"])


def classify(P, N, is_sleeve):
    f = fields(P, N, is_sleeve)
    c = np.full(len(P), STRETCH, dtype=np.int16)
    y = P[:, 1]
    palmar = f["dorsal"] < -0.05
    c[palmar & (y > -14.0)] = LEATHER
    # fingertip caps: the palm's leather over the tips (dorsal side, last 9 mm)
    c[f["on_finger"] & (f["from_tip"] < 9.0)] = LEATHER
    # the thumb's leather wraps its palm side and its tip
    c[f["thumb"] & (f["dorsal"] < 0.25)] = LEATHER
    # knuckle pad
    kp = knuckle_pad(P, f)
    c[kp > 0.5] = LEATHER
    # cuff strap (leather) and its rubber tab
    st, tab = strap(P)
    c[(st > 0.5) & ~is_sleeve] = LEATHER
    c[(tab > 0.5) & ~is_sleeve] = RUBBER
    c[is_sleeve] = SHELL
    c[is_sleeve & (y > G.RIB_END_Y - 1.0) & (y < -30.0) & (np.abs(P[:, 2]) < 60)] = RIB
    return c, f


def knuckle_pad(P, f):
    """A padded strip over the four knuckles: 20 mm tall, following the knuckle line, rounded ends."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    yc = np.interp(x, [-44, -29, -9.5, 9.5, 27, 40], [80, 82, 86, 83, 76, 70])
    # round 2: one padded strip with rounded edges (soft falloff 4 mm, was 1.5 mm: read as tape)
    m = band(y, yc, 7.5, 4.0) * band(x, -3.0, 36.0, 5.0) * smooth(0.25, 0.45, f["dorsal"]) * (z > 2)
    return m * (~f["thumb"])


def strap(P):
    """The hook-and-loop strap over the back of the cuff (25 mm wide, y -32 to -57) and its tab on the little-finger
    side (18 mm, beyond the strap's end)."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ang = np.degrees(np.arctan2(z, x))       # 90 = straight up (dorsal), 0 = little-finger side
    st = band(y, -44.5, 12.5, 1.0) * smooth(-35.0, -32.0, ang) * (1 - smooth(165.0, 168.0, ang))
    tab = band(y, -44.5, 9.0, 1.2) * band(ang, -18.0, 15.0, 3.0)
    return st, tab


def displacement(P, N, is_sleeve):
    """High-poly displacement (mm, along the normal)."""
    c, f = classify(P, N, is_sleeve)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    d = np.zeros(len(P))
    g = ~is_sleeve
    # knuckle pad: 2.2 mm foam under leather, one strip with soft segment grooves between the knuckles (round 2: no
    # sunk hard outline)
    kp = knuckle_pad(P, f)
    d += 2.2 * kp * g
    for qx in (-20.0, -0.5, 18.5):
        d -= 0.7 * kp * band(x, qx, 0.8, 2.2) * g
    # knuckle pads on the back of each finger over the PIP joint, 1.3 mm
    d += 1.3 * (1 - smooth(5.5, 8.0, f["pip_d"])) * (f["dorsal"] > 0.45) * f["on_finger"] * g
    # side welts where palm meets back on fingers and hand sides (fourchette seams): a 1.6 mm wide, 0.9 mm bead
    side = band(f["dorsal"], 0.0, 0.06, 0.07)
    d += 0.9 * side * g * (y > -12)
    # palm patch: 1.0 mm leather panel with a sunk stitched edge
    pp_ = palm_patch(P, f)
    d += 1.0 * pp_ * g
    d -= 0.5 * (pp_ > 0.05) * (pp_ < 0.6) * g
    # thumb base: a seam ring round the thumb where it is set into the palm
    d -= 0.7 * band(f["thumb_base_s"], 20.0, 0.6, 0.9) * g
    # fingertip cap seam on the back of each fingertip
    d -= 0.45 * band(f["from_tip"], 9.0, 0.5, 0.6) * (f["dorsal"] > 0.1) * g
    # joint creases: palm side one groove at each joint, back three soft wrinkles
    js = f["joint_s"]
    near_joint = f["on_finger"] & g
    palm = f["dorsal"] < -0.2
    for s0 in (0.0,):
        d -= 0.55 * band(js, s0 + 1.5, 0.5, 1.0) * palm * near_joint
    d -= 0.55 * band(f["seglen"] - js, 1.5, 0.5, 1.0) * palm * near_joint
    back = f["dorsal"] > 0.3
    for k, off in enumerate((-4.0, 0.0, 4.0)):
        d -= 0.3 * band(js, 3.0 + off, 0.4, 0.9) * back * near_joint * (f["seg"] >= 0)
    # stretch back: the fabric bunches across the back of the hand above the wrist
    d += 0.35 * np.sin(y * 2 * math.pi / 6.0 + np.sin(x * 0.15) * 1.5) * band(y, 8.0, 10.0, 6.0) * (f["dorsal"] > 0.5) * g
    # elastic shirred wrist: fine ripples round the wrist
    ang = np.arctan2(z, x)
    d += 0.35 * np.sin(ang * 34.0) * band(y, -15.0, 4.0, 2.0) * g
    # cuff strap 1.6 mm, tab 2.6 mm, rounded edges
    st, tab = strap(P)
    d += (1.6 * st + 1.0 * tab) * g
    # ---- sleeve
    s = is_sleeve
    # rib cuff gathers
    d += 0.5 * np.sin(ang * 14.0 + 0.7) * band(y, -62.0, 22.0, 6.0) * s
    # round 2 (no row of parallel rings): bunching just above the rib cuff, broken round the arm, and three diagonal
    # twist folds along the forearm, 3 mm or less on the outer forearm
    rng = np.random.default_rng(3)
    ph = rng.uniform(0, 2 * math.pi, 4)
    bunch = np.zeros(len(P))
    for k, y0 in enumerate((-97.0, -106.0, -116.0)):
        yk = y0 + 3.0 * np.sin(ang * 2 + ph[k])
        bunch += np.exp(-((y - yk) / 2.6) ** 2) * (0.6 + 0.4 * np.sin(ang * 3 + ph[k + 1]))
    d += 2.4 * bunch * s * smooth(-90.0, -94.0, y)
    for k, (y0, pitch, sgn) in enumerate(((-140.0, 22.0, 1.0), (-170.0, 26.0, -1.0), (-205.0, 24.0, 1.0))):
        u = y - y0 - sgn * pitch * (ang / math.pi)
        arc = band(ang, sgn * 0.6, 1.5, 0.6)             # each fold runs part way round, not a full ring
        d += 2.6 * np.exp(-(u / 4.5) ** 2) * arc * s * (1 - smooth(-225.0, -240.0, y))
    d -= 0.8 * band(y, -128.0, 30.0, 10.0) * s * (np.cos(ang - math.pi / 2) > 0.5)       # canvas sags between folds
    # the crook of the elbow: folds across the inside of the bend
    E = np.array([0.0, -G.FOREARM_MM, 0.0])
    rel = P - E
    crook = s * (rel[:, 1] > -60) * (rel[:, 2] > -20) * (N[:, 1] * 0.7 + N[:, 2] * 0.7 > 0.3)
    r = np.linalg.norm(rel[:, 1:], axis=1)
    d += 2.4 * np.sin(np.arctan2(rel[:, 2], rel[:, 1]) * 9.0) * crook * smooth(30, 60, r)
    # underarm seam (palmar side of the forearm, the little-finger half) and the shell/rib seam
    d += 0.6 * band(np.degrees(ang), -110.0, 0.8, 0.8) * s * (y < -92)
    d += 0.7 * band(y, G.RIB_END_Y - 3.0, 0.8, 0.8) * s
    return d, c


def seam_lines(P, N, is_sleeve, c, f):
    """Texture pass: distance-like masks of the seams (1 on the stitch line), for stitches and thread colour."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    g = ~is_sleeve
    lines = []
    # side welts: stitches 1.2 mm off the welt on both sides
    for o in (-0.09, 0.09):
        lines.append(band(f["dorsal"], o, 0.012, 0.012) * g * (y > -12))
    kp = knuckle_pad(P, f)
    lines.append(band(kp, 0.35, 0.05, 0.05) * g)
    lines.append(band(f["from_tip"], 10.2, 0.25, 0.3) * (f["dorsal"] > 0.1) * g)
    pp_ = palm_patch(P, f)
    lines.append(band(pp_, 0.75, 0.06, 0.06) * g)
    lines.append(band(f["thumb_base_s"], 21.6, 0.3, 0.3) * g)
    ang = np.degrees(np.arctan2(z, x))
    lines.append(band(y, -11.0, 0.3, 0.3) * g)                     # glove body to elastic wrist
    st, tab = strap(P)
    lines.append(band(st, 0.35, 0.06, 0.06) * g)
    lines.append(band(ang, -110.0 + 1.6, 0.25, 0.3) * is_sleeve * (y < -92))
    lines.append(band(y, G.RIB_END_Y - 4.5, 0.3, 0.3) * is_sleeve)
    return np.clip(np.max(np.stack(lines), axis=0), 0, 1)
