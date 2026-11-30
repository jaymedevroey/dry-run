"""Batch43 model kit: the rig factory, paper and pin helpers (copied from Batch03 models_a.py), and a few small
building blocks the upper-floor models share (books, cords, boxes, wall plates)."""

import math

from mathutils import Matrix, Vector

from common43 import (AS, BEECH, CARD, CER, CORK, ERED, FF, GL, INK, LAM, MELW, PAPER, PD, PEG, PG, PM, PR, PW, RG, S,
                      SB, SP, SS, Frame, at, bar_handle, bx, door, drawer, grid_cuts, knob, wear_rules)

PRE = "SM_L1_Upper_"
WALNUT, LEATHER, LEATHER_G, RUG, WHITE, BRASS, GSHADE, GLASS, BOOK = (
    "Wood_Veneer", "Leather_Brown", "Leather_Green", "Fabric_Rug", "Paint_White_Gloss", "Brass_Aged",
    "Glass_Green_Shade", "Glass_Clear", "Book_Cloth")
LAMP = "Emit_Lamp_Warm"          # L1 kit emitter: lamp glass (lit #FFD9A0 x6)
NYLON = "Fabric_Nylon"


def rig(name, tag, role, kind="prop", lods=True):
    r = RG.Rig(PRE + name, tag, role, kind=kind)
    r.lods = lods
    r.light = None                 # dict(local=(x, y, z) model frame, type, colour, intensity, range, angle, night)
    r.solid = True
    r.floor_item = False           # a flat floor covering (rug, runner): never an obstacle
    r.card = None                  # part short name whose front face takes UV 0..1 (textured paper)
    r.states = {"rest": {}}
    return r


def wear_default(r, rules=(), dust_top=None, dust=0.5):
    r.wear = wear_rules(list(rules), dust_above=dust_top, dust=dust)


# ---------------------------------------------------------------- paper (Batch03 models_a)

def paper(p, cx, cz, w, h, rot, y0, t=0.0003, slot=PAPER):
    """A sheet on a vertical board face at y0 (facing +y): centre (cx, cz), turned rot degrees in the board plane."""
    fr = S.frame((cx, y0, cz), (-math.cos(math.radians(rot)), 0, math.sin(math.radians(rot))),
                 (math.sin(math.radians(rot)), 0, math.cos(math.radians(rot))))
    p.push(fr)
    bx(p, (-w / 2, -h / 2, 0.0), (w / 2, h / 2, t), slot, bev=0.0)
    p.pop()
    return fr


def ink_lines(p, fr, u0, u1, v0, n, pitch, t0, w=0.0012, ragged=True, slot=INK):
    p.push(fr)
    for i in range(n):
        v = v0 - i * pitch
        end = u1 - (0.25 * (u1 - u0) * ((i * 7) % 5) / 4 if ragged else 0.0)
        bx(p, (u0, v - w / 2, t0), (end, v + w / 2, t0 + 0.0001), slot, bev=0.0)
    p.pop()


def label(p, fr, text, u, v, size, t0, w, h, slot=PAPER, ink=INK):
    S.label(p, text, size, slot, ink, w, h, 0.0001, at=fr @ Matrix.Translation((u, v, t0)), resolution=2)


def pin(p, fr, u, v, t0, slot):
    q = fr @ Vector((u, v, t0))
    S.lathe(p, [(0.0, 0.0), (0.0046, 0.0), (0.0030, 0.004), (0.0028, 0.009), (0.0045, 0.0105), (0.0, 0.0122)], slot,
            segs=6, at=Matrix.Translation(q) @ fr.to_3x3().to_4x4(), core=False)


# ---------------------------------------------------------------- small blocks

def hsh(i, k=0):
    x = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
    return x - math.floor(x)


def cord(p, pts, r=0.003, slot=PD, segs=6):
    """A flex or cable along a polyline (open ends capped)."""
    S.sweep(p, pts, S.circle(r, segs), slot, core=False)


def books(p, x0, x1, y_back, depth_max, z0, h_max, seed, slots, lean_end=True, gap=0.0, core=False):
    """A shelf run of books from x0 to x1 standing on z0 against y_back (spines face +y). Returns the x reached."""
    x = x0
    i = 0
    while True:
        t = 0.018 + 0.03 * hsh(seed + i, 1)
        if x + t > x1 - 0.002:
            break
        h = h_max * (0.72 + 0.28 * hsh(seed + i, 2))
        d = depth_max * (0.75 + 0.25 * hsh(seed + i, 3))
        sl = slots[int(hsh(seed + i, 4) * len(slots)) % len(slots)]
        bx(p, (x, y_back, z0), (x + t, y_back + d, z0 + h), sl, bev=0.0012, core=core)
        if hsh(seed + i, 5) > 0.55:      # a band on the spine (title label)
            bx(p, (x + 0.002, y_back + d, z0 + h * 0.62), (x + t - 0.002, y_back + d + 0.0004, z0 + h * 0.72), PAPER,
               bev=0.0, core=core)
        x += t + gap
        i += 1
    if lean_end and x1 - x > 0.06:
        t = 0.025
        h = h_max * 0.85
        p.push(Matrix.Translation((x + 0.005, y_back, z0)) @ Matrix.Rotation(math.radians(-18), 4, "Y"))
        bx(p, (0.0, 0.0, 0.0), (t, depth_max * 0.85, h), slots[(seed * 3) % len(slots)], bev=0.0012, core=core)
        p.pop()
    return x


def box_file(p, x0, y0, z0, w, d, h, slot, core=False):
    """A lever-arch box file standing on its end, spine to +y with a finger hole and a label."""
    bx(p, (x0, y0, z0), (x0 + w, y0 + d, z0 + h), slot, bev=0.002, core=core)
    xc = x0 + w / 2
    p.cyl((xc, y0 + d - 0.004, z0 + 0.06), (xc, y0 + d + 0.0005, z0 + 0.06), 0.012, PD, segs=10, core=False)
    bx(p, (x0 + 0.008, y0 + d, z0 + h * 0.55), (x0 + w - 0.008, y0 + d + 0.0004, z0 + h * 0.85), PAPER, bev=0.0,
       core=False)


def socket_plate(p, cx, cz, y_wall, double=True):
    """A white double switched socket on a wall face at y_wall (front +y)."""
    w = 0.146 if double else 0.086
    bx(p, (cx - w / 2, y_wall, cz - 0.043), (cx + w / 2, y_wall + 0.009, cz + 0.043), PW, bev=0.002, core=False)
    for s in ((-1, 1) if double else (0,)):
        xc = cx + s * 0.036
        for dx, dz, ww, hh in ((-0.0115, 0.004, 0.004, 0.008), (0.0115, 0.004, 0.004, 0.008), (0.0, -0.012, 0.005, 0.009)):
            p.box((xc + dx - ww / 2, y_wall + 0.009, cz + dz - hh / 2), (xc + dx + ww / 2, y_wall + 0.0094,
                  cz + dz + hh / 2), PD, core=False)
        bx(p, (xc + 0.018, y_wall + 0.009, cz + 0.014), (xc + 0.028, y_wall + 0.013, cz + 0.026), PW, bev=0.001,
           core=False)


def card_front(p, w, h, t, slot):
    """A card w x h (x across, z up) of thickness t, back at y = 0, front at y = t; build.py maps the front to UV 0..1."""
    bx(p, (-w / 2, 0.0, -h / 2), (w / 2, t, h / 2), slot, bev=0.0)
