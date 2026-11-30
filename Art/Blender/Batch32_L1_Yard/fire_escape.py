"""Batch 32 models: the fire escape (P39 stair, P40 landing, P41 gate and padlock, P42 cage panel).

Every number of the walkable parts is the JSON's (docs/level/L1_block.json, LEVEL_L1 20.2) and the grey-box
builder's (Assets/_Project/Editor/L1Builder.cs FireEscape, Flight, Gate):
  stair foot (12.3, 0, 1.0), head (12.3, 3.2, 4.8), 17 treads 0.8 m wide (x 11.9 to 12.7), tread i spans
  z 1.0 + i * 3.8/17 and tops at (i + 1) * 3.2/17 (the 17th is level with the landing);
  clear width = the ramp collider, x 11.85 to 12.75 (cage panel face 11.83, its mirror 12.77): nothing here stands in
  it above the treads; stringers, balusters and rails are outside it;
  landing deck x 9.1 to 12.8, z 4.8 to 6.0, top 3.2; balustrade 1.1 m on its south edge (to x 11.83) and west end,
  outside the deck line as the builder's (z 4.76 to 4.80, x 9.06 to 9.10);
  gate between x 11.8 and 12.8 on z 0.9, hinged on the west (cage) post, opening towards the street;
  cage panel on x 11.8 (11.77 to 11.83) from the gate post (z 0.9) to z 3.3, 2.45 m high.
"""

import math

from mathutils import Vector

from yardlib import L, annulus, lbar, lbox, lcyl, model, local_model, prism_x, prism_z
from drylib import shapes as SH

IRON = "Cast_Iron_Black"
RISE = 3.2 / 17
GOING = 3.8 / 17
FOOT_Z, HEAD_Z = 1.0, 4.8
TX0, TX1 = 11.9, 12.7            # treads
CLEAR = (11.85, 12.75)           # ramp collider
CAGE_X = 11.80                   # cage panel centre line (11.77 to 11.83)
WALL_X = 12.8                    # cottage gable / brick block face
LAND = dict(x0=9.1, x1=12.8, z0=4.8, z1=6.0, top=3.2, rail=1.1)
HINGE = (11.845, 0.9)            # gate hinge axis (x, z): on the east face of the 60 mm hanging post


def ramp_y(z):
    """The grey-box ramp's top: the line through the back edges of the tread tops."""
    return (z - FOOT_Z) * 3.2 / 3.8


def nosing_y(z):
    return ramp_y(z) + RISE


# ---------------------------------------------------------------- P39 stair

def tread(m, i):
    z0 = FOOT_Z + GOING * i
    z1 = z0 + GOING
    top = RISE * (i + 1)
    # end plates (hangers) bolted to the stringers' inner faces through cleats
    for xa, xb in ((TX0, TX0 + 0.006), (TX1 - 0.006, TX1)):
        prism_x(m, [(z0 + 0.004, top), (z1 - 0.004, top), (z1 - 0.004, top - 0.05), (z0 + 0.004, top - 0.20)], xa, xb, IRON)
    # cleats from the end plates to the stringer webs (below the tread top, outside the treads)
    lbox(m, CLEAR[0] - 0.005, TX0, top - 0.19, top - 0.13, z0 + 0.03, z0 + 0.10, IRON)
    lbox(m, TX1, CLEAR[1] + 0.005, top - 0.19, top - 0.13, z0 + 0.03, z0 + 0.10, IRON)
    # nosing: a 35 x 40 mm front bar with a chequered top (raised studs)
    lbox(m, TX0 + 0.006, TX1 - 0.006, top - 0.04, top, z0, z0 + 0.035, IRON, bevel=0.002)
    for k in range(9):
        x = TX0 + 0.05 + k * 0.087
        lbox(m, x, x + 0.03, top, top + 0.003, z0 + 0.008, z0 + 0.016, IRON)
    # bearing bars (5 x 30 mm) across the span, 33 mm pitch, and the cross rods on top
    z = z0 + 0.06
    while z < z1 - 0.004:
        lbox(m, TX0 + 0.006, TX1 - 0.006, top - 0.03, top, z - 0.0025, z + 0.0025, IRON)
        z += 0.033
    for k in range(7):
        x = TX0 + 0.06 + k * 0.113
        lbox(m, x - 0.003, x + 0.003, top - 0.008, top - 0.001, z0 + 0.035, z1 - 0.002, IRON)


def stringer(m, xa, xb):
    """Flat steel stringer (12 mm), top 50 mm above the nosing line, 220 mm deep, cut level at the foot plate,
    plumb at the landing trimmer."""
    depth = 0.22 / math.cos(math.atan(3.2 / 3.8))
    top = lambda z: nosing_y(z) + 0.05
    bot = lambda z: top(z) - depth
    zf = FOOT_Z + (depth - RISE - 0.05) * 3.8 / 3.2      # where the bottom edge meets the ground
    pts = [(FOOT_Z, 0.0), (zf, 0.0), (HEAD_Z, bot(HEAD_Z)), (HEAD_Z, top(HEAD_Z)), (FOOT_Z, top(FOOT_Z))]
    prism_x(m, pts, xa, xb, IRON)
    xm = (xa + xb) / 2
    lbox(m, xm - 0.05, xm + 0.05, 0.0, 0.012, FOOT_Z, FOOT_Z + 0.16, IRON, bevel=0.002)
    for dz in (0.03, 0.13):
        lcyl(m, (xm, 0.012, FOOT_Z + dz), (xm, 0.03, FOOT_Z + dz), 0.008, IRON, segs=6)


def rail_line(z):
    return nosing_y(z) + 0.90


def handrail(m, x0, x1, z_from, z_to, balusters_from, xb):
    """Flat-bar handrail (40 x 10, laid flat) 0.9 m above the nosings, 16 mm square balusters one per tread."""
    lbar(m, ((x0 + x1) / 2, rail_line(z_from) - 0.005, z_from), ((x0 + x1) / 2, rail_line(z_to) - 0.005, z_to),
         x1 - x0, 0.010, IRON, bevel=0.0015)
    for i in range(17):
        z = FOOT_Z + GOING * (i + 0.5)
        if z < balusters_from or z > z_to - 0.02:
            continue
        lbox(m, xb[0], xb[1], nosing_y(z) - 0.06, rail_line(z) - 0.01, z - 0.008, z + 0.008, IRON)

def build_stair():
    m = model("SM_L1_Yard_FireEscapeStair", (12.3, 0.0, 2.9), kind="hero",
              role="L1 P39 fire escape stair: stringers, 17 open bar-grating treads, two flat-bar handrails")
    for i in range(17):
        tread(m, i)
    w_str = (CLEAR[0] - 0.017, CLEAR[0] - 0.005)          # 11.833 .. 11.845
    e_str = (CLEAR[1] + 0.005, CLEAR[1] + 0.017)          # 12.755 .. 12.767
    stringer(m, *w_str)
    stringer(m, *e_str)
    for i in (2, 7, 12):                                  # cross ties under the treads
        z = FOOT_Z + GOING * (i + 0.5)
        y = nosing_y(z) - 0.21
        lbox(m, w_str[1], e_str[0], y - 0.05, y, z - 0.03, z + 0.03, IRON)
    # yard-side rail: from where it clears the cage panel's top (2.45 m) to the landing; balusters past the cage (z 3.3)
    z_clear = FOOT_Z + (2.47 - RISE - 0.90) * 3.8 / 3.2
    handrail(m, 11.79, 11.83, z_clear, HEAD_Z, 3.30, (w_str[0] - 0.016, w_str[0]))
    lbox(m, 11.80, 11.82, 2.24, rail_line(z_clear) - 0.01, z_clear, z_clear + 0.016, IRON)
    # wall-side rail: full length, 10 mm off the cottage wall (the JSON leaves 30 mm between the clear width and it)
    handrail(m, 12.75, 12.79, FOOT_Z, HEAD_Z, FOOT_Z, (e_str[1], e_str[1] + 0.016))
    lbox(m, e_str[1], e_str[1] + 0.016, 0.0, rail_line(FOOT_Z), FOOT_Z, FOOT_Z + 0.016, IRON)
    yr = LAND["top"] + LAND["rail"]
    lbar(m, (12.77, rail_line(HEAD_Z) - 0.005, HEAD_Z), (12.77, yr - 0.005, HEAD_Z + 0.12), 0.04, 0.01, IRON)
    lbar(m, (12.77, yr - 0.005, HEAD_Z + 0.12), (12.77, yr - 0.005, HEAD_Z + 0.45), 0.04, 0.01, IRON)
    lbox(m, 12.762, 12.778, LAND["top"], yr - 0.01, HEAD_Z + 0.43, HEAD_Z + 0.446, IRON)
    m.footprint = None
    m.builder = "L1_block.json P39 (run, treads) and L1Builder.FireEscape"
    return m


# ---------------------------------------------------------------- P40 landing

def build_landing():
    x0, x1, z0, z1, top = LAND["x0"], LAND["x1"], LAND["z0"], LAND["z1"], LAND["top"]
    m = model("SM_L1_Yard_FireEscapeLanding", (10.95, 3.2, 5.4), kind="hero",
              role="L1 P40 fire escape landing: grating deck, edge channels, wall brackets, balustrade")
    yb = top - 0.18
    # edge members: front trimmer (south), west trimmer, wall angles at the back (rear range) and east (brick block)
    lbox(m, x0, x1, yb, top, z0, z0 + 0.010, IRON, bevel=0.0015)
    lbox(m, x0, x1, yb, yb + 0.010, z0 + 0.010, z0 + 0.065, IRON)
    lbox(m, x0, x0 + 0.010, yb, top, z0 + 0.010, z1, IRON, bevel=0.0015)
    lbox(m, x0 + 0.010, x0 + 0.065, yb, yb + 0.010, z0 + 0.010, z1 - 0.012, IRON)
    lbox(m, x0 + 0.010, x1, top - 0.040, top - 0.030, z1 - 0.050, z1, IRON)
    lbox(m, x0 + 0.010, x1, top - 0.150, top - 0.040, z1 - 0.010, z1, IRON)
    lbox(m, x1 - 0.050, x1, top - 0.040, top - 0.030, z0 + 0.010, z1 - 0.050, IRON)
    lbox(m, x1 - 0.010, x1, top - 0.150, top - 0.040, z0 + 0.010, z1 - 0.050, IRON)
    # grating: bearing bars (5 x 30 mm, 33 mm pitch) front to back, cross rods every 100 mm
    x = x0 + 0.030
    while x < x1 - 0.012:
        lbox(m, x - 0.0025, x + 0.0025, top - 0.030, top, z0 + 0.010, z1 - 0.010, IRON)
        x += 0.033
    z = z0 + 0.06
    while z < z1 - 0.03:
        lbox(m, x0 + 0.010, x1 - 0.010, top - 0.007, top - 0.001, z - 0.003, z + 0.003, IRON)
        z += 0.10
    # brackets into the rear range wall: cantilever arm under the deck, knee brace, wall plates and bolts
    for bx in (9.35, 10.95, 12.45):
        lbox(m, bx - 0.005, bx + 0.005, yb - 0.12, yb, z0 + 0.010, z1 - 0.012, IRON, bevel=0.001)
        lbox(m, bx - 0.035, bx + 0.035, yb - 0.130, yb - 0.120, z0 + 0.010, z1 - 0.012, IRON)
        lbar(m, (bx, 1.98, z1 - 0.012), (bx, yb - 0.10, z0 + 0.10), 0.060, 0.010, IRON, up=(1.0, 0.0, 0.0))
        for y0, y1 in ((1.88, 2.18), (yb - 0.17, top - 0.16)):
            lbox(m, bx - 0.075, bx + 0.075, y0, y1, z1 - 0.012, z1, IRON, bevel=0.0015)
            for dx in (-0.045, 0.045):
                for yy in (y0 + 0.04, y1 - 0.04):
                    lcyl(m, (bx + dx, yy, z1 - 0.012), (bx + dx, yy, z1 - 0.024), 0.010, IRON, segs=6)
    # balustrade: 50 x 10 standards bolted to the trimmers, flat-bar top rail, bottom rail, 16 mm bars, toe plate
    yr = top + LAND["rail"]
    zs = (z0 - 0.04, z0)
    xs = (x0 - 0.04, x0)
    south_end = 11.83
    for sx in (x0 - 0.02, 10.05, 11.0, south_end - 0.025):
        lbox(m, sx - 0.025, sx + 0.025, yb, yr - 0.01, zs[0] + 0.02, zs[1], IRON, bevel=0.0015)
    for sz in (z0 + 0.6, z1 - 0.03):
        lbox(m, xs[0] + 0.02, xs[1], yb, yr - 0.01, sz - 0.025, sz + 0.025, IRON, bevel=0.0015)
    lbox(m, x0 - 0.045, south_end, yr - 0.01, yr, zs[0] - 0.005, zs[1] + 0.005, IRON, bevel=0.0015)
    lbox(m, xs[0] - 0.005, xs[1] + 0.005, yr - 0.01, yr, z0 + 0.005, z1, IRON, bevel=0.0015)
    lbox(m, x0 - 0.04, south_end, top + 0.10, top + 0.14, zs[0] + 0.012, zs[0] + 0.022, IRON)
    lbox(m, xs[0] + 0.012, xs[0] + 0.022, top + 0.10, top + 0.14, z0 - 0.028, z1, IRON)
    lbox(m, x0 - 0.04, south_end, top, top + 0.10, zs[0] + 0.022, zs[0] + 0.030, IRON)
    lbox(m, xs[0] + 0.022, xs[0] + 0.030, top, top + 0.10, z0 - 0.018, z1, IRON)
    x = x0 + 0.08
    while x < south_end - 0.06:
        lbox(m, x - 0.008, x + 0.008, top + 0.10, yr - 0.01, zs[0] + 0.009, zs[0] + 0.025, IRON)
        x += 0.115
    z = z0 + 0.06
    while z < z1 - 0.06:
        lbox(m, xs[0] + 0.009, xs[0] + 0.025, top + 0.10, yr - 0.01, z - 0.008, z + 0.008, IRON)
        z += 0.115
    m.footprint = None
    m.builder = "L1_block.json P40 and L1Builder.FireEscape (deck, balustrade south and west)"
    return m

# ---------------------------------------------------------------- P42 cage panel with the gate's posts

def spear(m, x, y, z, slot=IRON):
    """A forged spear head on a 16 mm bar: a four-sided point 120 mm high with a collar."""
    SH.lathe(m, [(0.0, 0.0), (0.012, 0.0), (0.012, 0.012), (0.006, 0.02), (0.020, 0.05), (0.0, 0.12)], slot,
             segs=4, phase=math.pi / 4, at=SH.frame(L(x, y, z), (1, 0, 0), (0, 1, 0)))


def build_cage():
    m = model("SM_L1_Yard_StairCage", (11.8, 0.0, 2.1), kind="prop",
              role="L1 P42 stair cage panel: spear-headed bars, the gate's hanging post and the latch post on the wall")
    z0, z1, h = 0.9, 3.3, 2.45
    for pz in (z0, 2.1, z1 - 0.03):
        lbox(m, CAGE_X - 0.03, CAGE_X + 0.03, 0.0, h - 0.06, pz - 0.03, pz + 0.03, IRON, bevel=0.002)
        SH.lathe(m, [(0.0, 0.0), (0.050, 0.0), (0.050, 0.012), (0.0, 0.06)], IRON, segs=4, phase=math.pi / 4,
                 at=SH.frame(L(CAGE_X, h - 0.06, pz), (1, 0, 0), (0, 1, 0)))
        lbox(m, CAGE_X - 0.06, CAGE_X + 0.06, 0.0, 0.008, pz - 0.06, pz + 0.06, IRON, bevel=0.002)
    for y in (0.10, 1.12, 2.22):
        lbox(m, CAGE_X - 0.005, CAGE_X + 0.005, y, y + 0.04, z0 + 0.03, z1 - 0.06, IRON, bevel=0.0015)
    z = z0 + 0.12
    while z < z1 - 0.10:
        lbox(m, CAGE_X - 0.008, CAGE_X + 0.008, 0.05, h - 0.12, z - 0.008, z + 0.008, IRON)
        spear(m, CAGE_X, h - 0.12, z)
        z += 0.12
    # hinge pintles on the hanging post's east face (the leaf's eyes drop over them)
    hx, hz = HINGE
    for y in (0.30, 2.00):
        lbox(m, CAGE_X + 0.03, hx, y - 0.03, y, hz - 0.02, hz + 0.02, IRON)
        lcyl(m, (hx, y - 0.03, hz), (hx, y + 0.07, hz), 0.009, IRON, segs=8)
    # latch post on the brick block wall: 40 mm tube on two wall lugs, a keeper and the hasp's staple
    lbox(m, 12.76, 12.80, 0.0, 2.30, 0.88, 0.92, IRON, bevel=0.002)
    for y in (0.40, 1.90):
        lbox(m, 12.79, WALL_X, y, y + 0.05, 0.86, 0.94, IRON)
    lbox(m, 12.755, 12.76, 1.16, 1.24, 0.905, 0.935, IRON)
    sx, sy = 12.78, 1.055
    lbox(m, sx - 0.004, sx + 0.004, sy - 0.022, sy - 0.014, 0.848, 0.877, IRON)
    lbox(m, sx - 0.004, sx + 0.004, sy + 0.014, sy + 0.022, 0.848, 0.877, IRON)
    lbox(m, sx - 0.004, sx + 0.004, sy - 0.022, sy + 0.022, 0.840, 0.848, IRON)
    lbox(m, sx - 0.02, sx + 0.02, sy - 0.03, sy + 0.03, 0.877, 0.88, IRON)
    m.footprint = None
    m.builder = "L1_block.json P42 (and P41's posts)"
    return m


# ---------------------------------------------------------------- P41 gate leaf

def build_gate():
    hx, hz = HINGE
    m = model("SM_L1_Yard_StairGate", (hx, 0.0, hz), kind="prop",
              role="L1 P41 stair gate leaf: pivot on the hinge axis, opens towards the street (-z)")
    lx0, lx1 = hx + 0.005, 12.75
    zc = hz
    for sx0 in (lx0 + 0.01, lx1 - 0.04):
        lbox(m, sx0, sx0 + 0.04, 0.05, 2.30, zc - 0.02, zc + 0.02, IRON, bevel=0.002)
        SH.lathe(m, [(0.0, 0.0), (0.016, 0.0), (0.016, 0.01), (0.026, 0.05), (0.0, 0.15)], IRON, segs=4,
                 phase=math.pi / 4, at=SH.frame(L(sx0 + 0.02, 2.30, zc), (1, 0, 0), (0, 1, 0)))
    for y in (0.10, 1.10, 2.20):
        lbox(m, lx0 + 0.05, lx1 - 0.04, y, y + 0.04, zc - 0.005, zc + 0.005, IRON, bevel=0.0015)
    x = lx0 + 0.11
    while x < lx1 - 0.08:
        lbox(m, x - 0.008, x + 0.008, 0.06, 2.33, zc - 0.008, zc + 0.008, IRON)
        spear(m, x, 2.33, zc)
        x += 0.12
    lbar(m, (lx0 + 0.06, 0.16, zc), (lx1 - 0.05, 1.08, zc), 0.03, 0.010, IRON, up=(0.0, -1.0, 0.0))
    for y in (0.30, 2.00):
        annulus(m, L(hx, y + 0.005, zc), (0, 0, 1), 0.0095, 0.019, 0.06, IRON, segs=10)
        lbox(m, hx + 0.012, lx0 + 0.02, y + 0.01, y + 0.055, zc - 0.006, zc + 0.006, IRON)
    # hasp: a slotted flap hinged on the latch stile's street face, lying over the staple (slot 12.772 to 12.788)
    hy = 1.055
    zf0, zf1 = zc - 0.024, zc - 0.020
    lbox(m, lx1 - 0.11, lx1 - 0.07, hy - 0.03, hy + 0.03, zf0, zf1, IRON)
    lcyl(m, (lx1 - 0.07, hy - 0.025, zc - 0.026), (lx1 - 0.07, hy + 0.025, zc - 0.026), 0.006, IRON, segs=8)
    lbox(m, lx1 - 0.064, 12.770, hy - 0.016, hy + 0.016, zf0, zf1, IRON)
    lbox(m, 12.790, 12.798, hy - 0.016, hy + 0.016, zf0, zf1, IRON)
    lbox(m, 12.770, 12.790, hy + 0.025, hy + 0.030, zf0, zf1, IRON)
    lbox(m, 12.770, 12.790, hy - 0.030, hy - 0.025, zf0, zf1, IRON)
    lbox(m, 12.770, 12.772, hy - 0.025, hy + 0.025, zf0, zf1, IRON)
    lbox(m, 12.788, 12.790, hy - 0.025, hy + 0.025, zf0, zf1, IRON)
    # stair-side latch: a lift lever on the inside face dropping into the keeper on the latch post
    lbox(m, lx1 - 0.14, lx1 + 0.002, 1.18, 1.20, zc + 0.020, zc + 0.030, IRON, bevel=0.001)
    lcyl(m, (lx1 - 0.14, 1.19, zc + 0.02), (lx1 - 0.14, 1.19, zc + 0.034), 0.008, IRON, segs=8)
    lbox(m, lx1 - 0.20, lx1 - 0.13, 1.17, 1.21, zc + 0.030, zc + 0.036, IRON)
    m.footprint = None
    m.builder = "L1_block.json P41; hinge axis on the hanging post's face, 45 mm east of the JSON end (11.8, 0.9)"
    return m


# ---------------------------------------------------------------- padlock (P41's lock)

PADLOCK_PIVOT = (12.78, 1.055, 0.857)       # level: the shackle's crown, through the staple's eye


def build_padlock():
    m = local_model("SM_L1_Yard_Padlock", PADLOCK_PIVOT, kind="prop",
                    role="L1 P41 padlock (tier 1): laminated steel body, hardened shackle; pivot at the shackle crown")
    for k in range(7):
        z0 = -0.075 + k * 0.006
        m.box((-0.025, -0.012, z0), (0.025, 0.012, z0 + 0.0058), "Galvanised", bevel=0.0008)
    m.box((-0.026, -0.0125, -0.0755), (0.026, 0.0125, -0.0715), "Stainless_Brushed", bevel=0.0006)
    m.box((-0.026, -0.0125, -0.0365), (0.026, 0.0125, -0.0325), "Stainless_Brushed", bevel=0.0006)
    SH.lathe(m, [(0.0, 0.0), (0.008, 0.0), (0.008, 0.0012), (0.0, 0.0012)], "Stainless_Brushed", segs=12,
             at=SH.frame((0.0, 0.0, -0.0767), (1, 0, 0), (0, 1, 0)))
    m.box((-0.0015, -0.005, -0.0770), (0.0015, 0.005, -0.0754), "Plastic_Dark")
    r = 0.0035
    path = [(-0.0145, 0.0, -0.033), (-0.0145, 0.0, -0.006)]
    for k in range(1, 8):
        a = math.pi - math.pi * k / 8
        path.append((0.0145 * math.cos(a), 0.0, -0.006 + 0.0145 * math.sin(a) * 0.75))
    path += [(0.0145, 0.0, -0.006), (0.0145, 0.0, -0.033)]
    sec = [(r * math.cos(2 * math.pi * k / 8), r * math.sin(2 * math.pi * k / 8)) for k in range(8)]
    SH.sweep(m, path, sec, "Stainless_Brushed", up=(0.0, 1.0, 0.0))
    m.footprint = None
    m.builder = "padlock on the staple of SM_L1_Yard_StairCage"
    return m