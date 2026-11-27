"""Skirting and cornice kit, one assembly per room type and trim: modular lengths (2.0, 1.0, 0.5, 0.1 m), an internal
corner, an external corner and an end stop, each a part with its own pivot (the wall line at the piece's start, on the
floor for skirtings, on the ceiling line for cornices). Sections at the ArtPass trim sizes (skirting 100 x 18, cornice
80 x 25): front of house a painted timber torus skirting and a plaster cove-and-bead cornice, their arrises rounded
by decades of paint; back of house a PVC sit-on cove skirting (preformed corners and end caps, as sold) and a plain
plaster quadrant cove. The basement has no trims (concrete, as ArtPass lays them: ground floor only).

Piece frame (Blender): the wall face is the plane y = 0 with the room on -y, x along the wall, z up; a length runs
x 0..L. Corners: internal, the second wall is the plane x = 0 with the room on +x; external, the plane x = 0 with the
room on -x. Lengths are pure extrusions: the Unity package may scale a length along x for a run's remainder (UVs are in
metres along x, so scale the UV with it) or combine 2.0, 1.0, 0.5 and 0.1 m.
"""

import math

from mathutils import Vector

from common import A, CO, SKB, SKF, S

MM = 0.001


def _arc(c, r, a0, a1, n):
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)))
            for k in range(n + 1)]


def sec_skirting_front():
    """Torus skirting 100 x 18 (d from the wall, h up), arrises rounded by paint build-up."""
    p = [(0, 0), (9.0, 0), (10.0, 1.2), (10.0, 61.0)]
    p += _arc((10.0, 70.0), 9.0, -90, 90, 10)[1:]
    p += [(9.2, 81.0), (8.0, 84.0), (6.8, 88.0), (6.2, 92.0), (6.0, 96.5), (5.2, 99.2), (4.0, 100.0), (0, 100.0)]
    return [(d * MM, h * MM) for d, h in p]


def sec_skirting_back():
    """PVC sit-on cove skirting 100 high: a feathered toe, 20 mm cove, 4 mm face, rounded top lip."""
    p = [(0, 0), (24.5, 0), (25.0, 0.8)]
    p += [(4.0 + 21.0 * (1 - math.sin(math.radians(a))), 0.8 + 19.2 * (1 - math.cos(math.radians(a)))) for a in range(10, 91, 10)]
    p += [(4.0, 96.0), (4.6, 97.5), (4.2, 99.4), (3.0, 100.0), (0, 100.0)]
    return [(d * MM, h * MM) for d, h in p]


def sec_cornice_front():
    """Plaster cove and bead, 80 down the wall, 25 along the ceiling (h measured down from the ceiling, negative)."""
    p = [(0, 0), (25.0, 0), (25.0, -2.5)]
    p += [(25.0 - 19.0 * math.sin(math.radians(a)), -(64.0 - 61.5 * math.cos(math.radians(a)))) for a in range(10, 91, 10)]
    p += [(6.5, -65.5), (8.0, -68.0), (8.3, -70.5), (7.6, -73.0), (6.0, -75.0), (4.5, -77.0), (4.0, -80.0), (0, -80.0)]
    return [(d * MM, h * MM) for d, h in p]


def sec_cornice_back():
    """Plain quadrant cove 80 x 25 with a 2 mm fillet at each edge."""
    p = [(0, 0), (25.0, 0), (25.0, -2.0)]
    p += [(23.0 - 21.0 * math.sin(math.radians(a)), -(78.0 - 76.0 * math.cos(math.radians(a)))) for a in range(10, 91, 10)]
    p += [(2.0, -80.0), (0, -80.0)]
    return [(d * MM, h * MM) for d, h in p]


def sec_wall_angle():
    """Suspended-ceiling wall angle 24 x 19 x 0.6 mm (round 2, ruling 6): the tile grid's perimeter trim, its 24 mm
    flange carrying the tiles at the ceiling line, the 19 mm leg screwed to the wall."""
    p = [(0, 0), (24.0, 0), (24.0, -0.6), (0.6, -0.6), (0.6, -19.0), (0, -19.0)]
    return [(d * MM, h * MM) for d, h in p]


def loft(part, path, normals, sec, slot, caps=True):
    """Section (d, h) placed at each path vertex as P + N * d + z * h (N carries the mitre scale at corners)."""
    rings = []
    for P, N in zip(path, normals):
        rings.append([part._vert((P[0] + N[0] * d, P[1] + N[1] * d, h), False) for d, h in sec])
    n = len(sec)
    sl = part.slot(slot)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            part.bm.faces.new((a[k], a[j], b[j], b[k])).material_index = sl
    if caps:
        part.bm.faces.new(list(reversed(rings[0]))).material_index = sl
        part.bm.faces.new(rings[-1]).material_index = sl
    part.parts += 1
    return rings


def family(name, tag, sec, slot, role, kind, cap_slot=None, ceiling=False):
    asm = A.Assembly(name, tag, role=role, kind="prop", budget=3000)
    asm.lods = False                         # ART_BIBLE 7: wall modules and the box kit take no LOD
    x = 0.0
    pieces = []
    for L in (2.0, 1.0, 0.5, 0.1):
        p = asm.part(f"Length_{int(L * 1000):04d}", loc=(x, 0, 0), kind="architecture", note=f"straight length {L} m")
        p.frame()
        loft(p, [(x, 0), (x + L, 0)], [(0, -1), (0, -1)], sec, slot)
        p.pop()
        pieces.append(p)
        x += L + 0.25
    # internal corner: legs of 0.1 m on both walls, mitred
    p = asm.part("Corner_Internal", loc=(x, 0, 0), kind="architecture", note="internal corner, two 100 mm legs, mitred")
    p.frame()
    loft(p, [(x + 0.1, 0), (x, 0), (x, -0.1)], [(0, -1), (1, -1), (1, 0)], sec, slot)
    p.pop()
    x += 0.35
    p = asm.part("Corner_External", loc=(x + 0.1, 0, 0), kind="architecture", note="external corner, two 100 mm legs, mitred")
    p.frame()
    loft(p, [(x + 0.1, -0.1 - 0.0) if False else (x + 0.2, 0), (x + 0.1, 0), (x + 0.1, 0.1)], [(0, -1), (-1, -1), (-1, 0)], sec, slot)
    p.pop()
    x += 0.45
    p = asm.part("End_Stop", loc=(x, 0, 0), kind="architecture",
                 note="100 mm length with its end stopped: a square cut, painted round" if cap_slot is None else
                      "100 mm length with a moulded PVC end cap over its end")
    p.frame()
    loft(p, [(x, 0), (x + 0.1, 0)], [(0, -1), (0, -1)], sec, slot)
    if cap_slot is not None:
        big = [(d + 0.001 if d > 0 else 0.0, h + (0.001 if h > 0.05 else (-0.001 if (not ceiling and h <= 0.0005) else 0.0)))
               for d, h in sec]
        loft(p, [(x - 0.003, 0), (x, 0)], [(0, -1), (0, -1)], [(d, max(h, 0.0)) if not ceiling else (d, h) for d, h in big], cap_slot)
    p.pop()
    asm.empty("Pivot_Note", (0, 0, 0), note="each part's pivot: the wall line at the piece's start (x 0 of the part), on "
              "the floor (skirting) or the ceiling line (cornice)")
    asm.front = Vector((0, -1, 0))
    asm.integration += [
        f"Replaces ArtPass '{'Cornice' if ceiling else 'Skirting'}' strips of the {kind} rooms: lay lengths along each "
        "run, a corner piece where two runs meet (internal or external by the wall's turn), an end stop where a run "
        "ends at an opening or a prop; the pieces sit with their pivot on the wall line, room side -y of the part "
        "(rotate the part so its -y faces the room).",
        "ArtPass sizes kept: skirting 100 high, 18 deep (the torus reaches 19 mm); cornice 80 down the wall, 25 along the "
        "ceiling. Material slot is the ArtPass variant itself (no new Unity material).",
    ]

    def wear(part, pt, n, conv):
        x_, y, z = pt
        r = g = b = 0.0
        if not ceiling:
            if z < 0.02 and conv > 0.2:
                r = 0.5                      # feet and the mop at the toe
            if n.z > 0.6 and z > 0.07:
                b = 0.6                      # dust on the top
            if conv > 0.4 and z > 0.05:
                r = max(r, 0.2)              # chipped paint on the torus
        else:
            if n.z > 0.5:
                b = 0.4
        return (r, g, b)
    asm.wear = wear
    return asm


def build():
    return [
        family("SM_Trim_Skirting_Front_A", "SkF", sec_skirting_front(), SKF,
               "Front-of-house skirting: painted timber torus 100 x 18, paint build-up on every arris", "front-of-house"),
        family("SM_Trim_Skirting_Back_A", "SkB", sec_skirting_back(), SKB,
               "Back-of-house skirting: PVC sit-on cove 100 high, preformed corners, moulded end caps", "back-of-house",
               cap_slot=SKB),
        family("SM_Trim_Cornice_Front_A", "CoF", sec_cornice_front(), CO,
               "Front-of-house cornice: plaster cove and bead 80 x 25", "front-of-house", ceiling=True),
        family("SM_Trim_Cornice_Back_A", "CoB", sec_cornice_back(), CO,
               "Back-of-house cornice: plain plaster quadrant cove 80 x 25 (approved model, not laid in L1: the "
               "tile-grid rooms take SM_Trim_WallAngle_A)", "back-of-house", ceiling=True),
        wall_angle(),
    ]


def wall_angle():
    a = family("SM_Trim_WallAngle_A", "WaA", sec_wall_angle(), CO,
               "Wall angle of the 600 grid tile ceiling: white painted steel L 24 x 19 x 0.6, lengths, mitred corners "
               "and a square end", "tile-grid", ceiling=True)
    a.integration = [
        "Laid instead of SM_Trim_Cornice_Back_A in every room with the mineral-fibre tile ceiling (MaterialLibrary "
        "Ceiling = CeilingTile): lengths along each wall at the ceiling line, internal and external corners, a "
        "square end at an opening; pivot on the wall line at the ceiling, room on the part's -y.",
        "Slot Cornice (the ArtPass paint variant, #E3DFD5): factory white is close enough at 24 mm; no new material.",
    ]
    a.reference += [dict(what="wall angle flange x leg", model_m=0.024, ref_m=0.024,
                         source="24 x 19 mm wall angle for a 24 mm exposed T grid (reviewer's figure; common trade size)")]
    return a


def plan(asm):
    if not asm.name.startswith("SM_Trim_"):
        return None
    ceiling = "Cornice" in asm.name or "WallAngle" in asm.name
    z = (-0.01 if "WallAngle" in asm.name else -0.04) if ceiling else 0.05
    return dict(elev=[("front", (0, -1, 0))], tq=[("", (0.3, -1, 0), 30, -10 if ceiling else 25)],
                details=[("detail_pieces", (A_x(asm, "Corner_Internal") + 0.45, -0.05, z), (0.35, -1, 0.35 if not ceiling else -0.3), 1.9, None),
                         ("detail_section_end", (0.0, -0.01, z), (-1, -0.6, 0.2 if not ceiling else -0.2), 0.22, None),
                         ("detail_corner_internal", (A_x(asm, "Corner_Internal"), -0.01, z), (0.6, -1, 0.5 if not ceiling else -0.5), 0.3, None),
                         ("detail_corner_external", (A_x(asm, "Corner_External"), -0.01, z), (-0.8, -1, 0.5 if not ceiling else -0.5), 0.3, None)],
                state_dist=None, state_target=None)


def A_x(asm, short):
    return asm.get(short).loc.x
