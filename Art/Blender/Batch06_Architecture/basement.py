"""The basement window under the light-well grate (round 2, ruling 4): an old painted steel bottom-hung window in the
utility's north wall, single glazed with annealed float glass in putty, the only pane on the property the glass cutter
can cut (GlassPane: laminated refuses it; LEVEL_JEWELLER lock table: the Basement Window link, glazing, cutter 8 s or
crowbar 1.5 s, both leave visible damage).

Fiction: the 1930s basement kept its steel window (a fixed frame and a bottom-hung vent filling the opening), painted
many times over; the vent opens inwards over the utility on a cam fastener at the top rail. The light well is the
shop's own, under its grate.

Sources: annealed float 4 to 6 mm in old single-glazed steel windows (trade practice, estimate); the batch 08 cutter's
disc, 179.6 mm (Art/Export/Batch08_ToolsGear/metrics.json, `hole cut here`: 180 mm, for a hand to the fastener).
"""

import math

from mathutils import Vector

from common import A, GC, PD, PM, SP, SPW, SS, glass_pane, circle_rim, plate_at

GF = "Glass_Float"
X0, X1, Y0, Y1 = 7.85, 8.85, -1.1, -0.3          # JewellerBuilder Opening 'Basement Window' (storey 0, sill 1.5, head 2.3)
WALL = 14.0                                      # wall line (wall 13.9..14.1); the light well to the north
HINGE = (8.35, -1.08, 14.0)                      # builder Window Pane flap hinge (axis x, opens 90 into the utility)
SASH = (7.87, 8.83, -1.08, -0.32)                # builder leaf box 0.96 x 0.76 x 0.04 at z 13.98..14.02
GZ0, GZ1 = 14.004, 14.010                        # 6 mm annealed float, set against the vent's inner rebate
CUT_C = (8.35, -0.52)                            # cut hole centre: 0.1 m under the fastener on the top rail
CUT_R = 0.0905                                   # batch 08 disc 179.6 mm + the wheel's score line
FROST_R = CUT_R + 0.006
BREAK_C = (8.33, -0.70)


def _b(xu, yu, zu):
    """Unity to window assembly coordinates (root at the builder's hinge)."""
    return (xu - HINGE[0], zu - HINGE[2], yu - HINGE[1])


def shard_rim(bounds, centre, seed, n=26):
    """Annealed glass under a crowbar falls out: what stays is a ring of long shards in the putty. The hole's rim runs
    out to 12 to 30 mm from the glass edge between shards and in to 45 to 75 percent of the way where a shard's tip
    points at the blow; counter-clockwise, every point inside the pane."""
    import random
    rnd = random.Random(seed)
    x0, x1, z0, z1 = bounds
    cx, cz = centre
    pts = []
    for k in range(n):
        a = 2 * math.pi * (k + rnd.uniform(-0.2, 0.2)) / n
        c, s_ = math.cos(a), math.sin(a)
        tx = ((x1 if c > 0 else x0) - cx) / c if abs(c) > 1e-6 else 9.0
        tz = ((z1 if s_ > 0 else z0) - cz) / s_ if abs(s_) > 1e-6 else 9.0
        edge = min(tx, tz)
        if k % 3 == 1:
            r = edge * rnd.uniform(0.45, 0.75)          # a shard's tip
        else:
            r = edge - rnd.uniform(0.012, 0.03)         # the root between shards
        pts.append((cx + r * c, cz + r * s_))
    return pts


def window():
    asm = A.Assembly("SM_Window_Basement_A", "WinB",
                     role="Basement window in the light well: painted steel fixed frame with a stop on the well side, "
                          "a bottom-hung steel vent opening into the utility on a cam fastener, 6 mm annealed float "
                          "glass in putty (Intact, Cut: the cutter's 180 mm disc out beside the fastener, Broken: "
                          "crowbar), vent Closed, Ajar (off its seal) or Open; contact positions for batch 04",
                     kind="hero", budget=8000,
                     footprint=(_b(X0, Y0, 13.98), _b(X1, Y1, 14.04)),
                     builder="JewellerBuilder Opening 'Basement Window' (x 7.85..8.85, y -1.1..-0.3, wall z 14) and "
                             "Traversals/Basement Window/Window Pane (hinge (8.35, -1.08, 14), leaf 0.96 x 0.76 x 0.04, "
                             "axis x, 90 deg into the utility)")
    asm.placements = [("Window Pane", HINGE, 0.0, "Traversals/Basement Window/Window Pane root; render of the opening")]
    fr = asm.part("Frame", kind="architecture", note="fixed steel frame 20 mm in the reveal, 60 mm deep, with a 20 mm "
                                                     "stop on the well side the vent closes against")
    fr.frame()
    for mn, mx in (((X0, Y0, 13.98), (X0 + 0.02, Y1, 14.04)), ((X1 - 0.02, Y0, 13.98), (X1, Y1, 14.04)),
                   ((X0 + 0.02, Y0, 13.98), (X1 - 0.02, Y0 + 0.02, 14.04)), ((X0 + 0.02, Y1 - 0.02, 13.98), (X1 - 0.02, Y1, 14.04))):
        fr.box(_b(*mn), _b(*mx), SPW, bevel=0.0012)
    for mn, mx in (((X0 + 0.02, Y0 + 0.02, 14.02), (X0 + 0.04, Y1 - 0.02, 14.04)), ((X1 - 0.04, Y0 + 0.02, 14.02), (X1 - 0.02, Y1 - 0.02, 14.04)),
                   ((X0 + 0.04, Y0 + 0.02, 14.02), (X1 - 0.04, Y0 + 0.04, 14.04)), ((X0 + 0.04, Y1 - 0.04, 14.02), (X1 - 0.04, Y1 - 0.02, 14.04))):
        fr.box(_b(*mn), _b(*mx), SPW, bevel=0.001, core=False)
    # the fastener's keep on the head, utility side
    fr.box(_b(8.33, Y1 - 0.02, 13.972), _b(8.37, Y1 - 0.008, 13.98), SS, core=False)
    fr.pop()
    sash = asm.part("Vent", loc=(0, 0, 0), kind="architecture",
                    motion=dict(kind="rotate", axis=(1, 0, 0), range=(0, 90), unit="deg"),
                    note="bottom-hung steel vent, 30 mm sightline: closed against the frame's stop, opens into the utility")
    sash.frame()
    sx0, sx1, sy0, sy1 = SASH
    bite = 0.012
    for mn, mx in (((sx0, sy0, 13.98), (sx0 + 0.03, sy1, GZ0)), ((sx1 - 0.03, sy0, 13.98), (sx1, sy1, GZ0)),
                   ((sx0 + 0.03, sy0, 13.98), (sx1 - 0.03, sy0 + 0.03, GZ0)), ((sx0 + 0.03, sy1 - 0.03, 13.98), (sx1 - 0.03, sy1, GZ0))):
        sash.box(_b(*mn), _b(*mx), SPW, bevel=0.001)
    for mn, mx in (((sx0, sy0, GZ0), (sx0 + 0.018, sy1, 14.019)), ((sx1 - 0.018, sy0, GZ0), (sx1, sy1, 14.019)),
                   ((sx0 + 0.018, sy0, GZ0), (sx1 - 0.018, sy0 + 0.018, 14.019)), ((sx0 + 0.018, sy1 - 0.018, GZ0), (sx1 - 0.018, sy1, 14.019))):
        sash.box(_b(*mn), _b(*mx), SPW, bevel=0.0008)
    # putty fillets on the well side, painted over with the vent
    gx0, gx1, gy0, gy1 = sx0 + 0.018, sx1 - 0.018, sy0 + 0.018, sy1 - 0.018
    for (a0, a1, b0, b1) in ((gx0, gx0 + 0.012, gy0, gy1), (gx1 - 0.012, gx1, gy0, gy1), (gx0 + 0.012, gx1 - 0.012, gy0, gy0 + 0.012),
                             (gx0 + 0.012, gx1 - 0.012, gy1 - 0.012, gy1)):
        sash.box(_b(a0, b0, GZ1), _b(a1, b1, 14.016), SP, bevel=0.002, core=False)
    sash.pop()
    asm.group("Glass", ["Intact", "Cut", "Broken"], "Intact")
    gx0g, gx1g, gy0g, gy1g = gx0 - 0.0, gx1, gy0, gy1      # glass edge under the putty (bite 18 mm into the vent)
    gs = dict(gl0=GZ0 - HINGE[2], gl1=GZ1 - HINGE[2])
    bx = (gx0g - HINGE[0], gx1g - HINGE[0], gy0g - HINGE[1], gy1g - HINGE[1])
    cut_c = (CUT_C[0] - HINGE[0], CUT_C[1] - HINGE[1])
    brk_c = (BREAK_C[0] - HINGE[0], BREAK_C[1] - HINGE[1])
    for name in ("Intact", "Cut", "Broken"):
        g = asm.part(f"Glass_{name}", parent=sash, kind="architecture", states={"Glass": {name}},
                     note={"Intact": "6 mm annealed float glass in putty",
                           "Cut": "the cutter's disc out: a 181 mm round hole with a 6 mm scored, frosted ring, 100 mm "
                                  "under the fastener (a hand reaches it)",
                           "Broken": "crowbar: annealed glass falls out, a ring of long shards left in the putty, "
                                     "splinters on the sill"}[name])
        g.frame()
        if name == "Intact":
            glass_pane(g, *bx, slot=GF, s=gs)
        elif name == "Cut":
            glass_pane(g, *bx, slot=GF, s=gs, centre=cut_c, rim=circle_rim(cut_c, CUT_R, 64), frost=FROST_R,
                       rim_slot=GF)
        else:
            rim = shard_rim(bx, brk_c, seed=8)
            glass_pane(g, *bx, slot=GF, s=gs, centre=brk_c, rim=rim, rim_slot=GF)
        g.pop()
    sp = asm.part("Splinters", kind="architecture", states={"Glass": {"Broken"}},
                  note="splinters of the broken pane on the utility side of the sill")
    sp.frame()
    import random
    rnd = random.Random(4)
    for k in range(9):
        cx = rnd.uniform(7.95, 8.75)
        cz = rnd.uniform(13.925, 13.95)
        cy = Y0
        L = rnd.uniform(0.015, 0.03)
        w = rnd.uniform(0.008, 0.018)
        a = rnd.uniform(0, math.pi)
        u = Vector((math.cos(a), math.sin(a), 0))
        v = Vector((-math.sin(a), math.cos(a), 0))
        plate_at(sp, [(0, 0), (L, 0), (L * rnd.uniform(0.2, 0.6), w)], 0.0, 0.004, GF,
                 _b(cx, cy, cz), u, v, core=False)
    sp.pop()
    lt = asm.part("Fastener", parent=sash, loc=Vector(_b(8.35, SASH[3] - 0.015, 13.98)), kind="hero",
                  motion=dict(kind="rotate", axis=(0, 1, 0), range=(0, 90), unit="deg"),
                  note="cam fastener on the vent's top rail, utility side: horizontal = fastened into the keep on the "
                       "frame head, turned 90 degrees = released")
    lt.frame()
    c = _b(8.35, SASH[3] - 0.015, 13.98)
    lt.cyl(c, (c[0], c[1] - 0.008, c[2]), 0.012, SS, segs=16, core=False)
    lt.box((c[0] - 0.012, c[1] - 0.016, c[2] - 0.006), (c[0] + 0.075, c[1] - 0.008, c[2] + 0.006), SS, bevel=0.002,
           core=False)
    lt.pop()
    asm.group("Vent", ["Closed", "Ajar", "Open"], "Closed")
    asm.poses[("Vent", "Ajar")] = lambda a: (A.move(a.get("Vent"), axis=(1, 0, 0), deg=5),
                                             A.move(a.get("Fastener"), axis=(0, 1, 0), deg=90))
    asm.poses[("Vent", "Open")] = lambda a: (A.move(a.get("Vent"), axis=(1, 0, 0), deg=90),
                                             A.move(a.get("Fastener"), axis=(0, 1, 0), deg=90))
    asm.empty("Cut_Centre", _b(CUT_C[0], CUT_C[1], GZ1), parent=None,
              note="the cutter's Pivot (cup centre) on the pane's well face for the Cut state; the disc it lifts "
                   "out is batch 08's Cutter_Disc (179.6 mm)")
    asm.empty("Contact_Reed", _b(X1 - 0.01, -0.70, 13.98),
              note="batch 04: surface reed on the frame's east jamb, utility face (SecurityPass 'Basement Window "
                   "Contact' moves here from (8.87..8.95, -0.85..-0.75, 13.87..13.9) on the wall)")
    asm.empty("Contact_Magnet", Vector(_b(SASH[1] - 0.015, -0.70, 13.98)), parent=sash,
              note="batch 04: the contact magnet on the vent's east stile, opposite the reed")
    asm.reference += [
        dict(what="cut hole diameter", model_m=2 * CUT_R, ref_m=0.1796, source="batch 08 Cutter_Disc (metrics.json): "
             "179.6 mm, plus the wheel's score line"),
        dict(what="glass thickness (annealed float)", model_m=GZ1 - GZ0, ref_m=(0.004, 0.006),
             source="old single-glazed steel windows: 4 to 6 mm float (estimate, not looked up)"),
        dict(what="vent within the builder leaf box", model_m=round(SASH[1] - SASH[0], 3), ref_m=0.96,
             source="Window Pane leaf 0.96 x 0.76 x 0.04"),
    ]
    asm.notes += [
        "Glass_Float maps to M_Glass (same clear class); the slot name records that this pane is annealed and cuttable.",
        f"Cut hole centre {math.hypot(0, SASH[3] - 0.015 - CUT_C[1]) * 1000:.0f} mm under the fastener; its rim "
        f"{(SASH[3] - 0.015 - CUT_C[1] - CUT_R) * 1000:.0f} mm from it: a hand through the hole turns it.",
    ]
    asm.integration += [
        "Render of Traversals/Basement Window/Window Pane: root at the flap's hinge (8.35, -1.08, 14), yaw 0; the "
        "Vent part is the flap's leaf (rotates about Unity x, opening into the utility, 0 to 90 deg); Frame and "
        "Splinters stay with the root. The builder's opening x 7.85..8.85, y -1.1..-0.3 is met by the frame within "
        "0 mm; the vent fills the leaf box x 7.87..8.83, y -1.08..-0.32, z 13.98..14.02 (frame stop to 14.04).",
        "Glass states: GlassPane-like rules for annealed glass (the cutter cuts it: Glass_Cut, 8 s, a hole left; the "
        "crowbar breaks it: Glass_Broken). The pane is reached only with the grate open (ruling 2). Vent Ajar (5 deg, "
        "fastener released) is GDD 13.3's window left off its seal by day.",
        "Contacts: Contact_Reed on the frame and Contact_Magnet on the vent (east jamb, utility face).",
    ]
    asm.front = Vector((0, 1, 0))
    asm.sides = [("utility", Vector((0, -1, 0)))]

    def wear(part, pt, n, conv):
        x, y, z = pt
        r = g = b = 0.0
        if part in ("Frame", "Vent"):
            b = 0.55 if y > 0.0 else 0.25          # the well side: damp dirt, leaves
            if conv > 0.3:
                r = 0.45                           # chipped old paint on every arris
            if z < 0.06:
                b = max(b, 0.8)
        elif part == "Fastener":
            g = 0.7
        return (r, g, b)
    asm.wear = wear
    return asm


def build():
    return [window()]


def plan(asm):
    if asm.name != "SM_Window_Basement_A":
        return None
    return dict(elev=[("well", (0, 1, 0)), ("utility", (0, -1, 0))], tq=[("", (0.6, 1, 0), 30, 20), ("utility", (-0.6, -1, 0), 30, 10)],
                details=[("detail_fastener_utility", _b(8.35, -0.335, 13.97), (0.3, -1, -0.3), 0.30, None),
                         ("detail_cut_hole_well", _b(CUT_C[0], CUT_C[1], GZ1), (0.3, 1, 0.4), 0.45, {"Glass": "Cut"}),
                         ("detail_broken_well", _b(BREAK_C[0], BREAK_C[1], GZ1), (0.3, 1, 0.4), 0.7, {"Glass": "Broken"}),
                         ("detail_vent_ajar", _b(8.6, -0.33, 14.0), (0.7, -1, 0.5), 0.45, {"Vent": "Ajar"})],
                state_dist=None, state_target=None)
