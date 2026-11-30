"""Batch 31, L1 terrace row on Canal Side (B06 to B12, openings O21 to O44, wall lamp P06, boundary X06): seven
terrace houses, each its own model built from the L1 kit (Tools/blender/drylib/kit_l1.py), with the wall lamp of house
1's doorway as a separate prop. B06 is taken over from the kit's proof (Batch20_L1_Kit/build.py) and improved.

    blender.exe --background --factory-startup --python Art/Blender/Batch31_L1_TerraceRow/build.py -- --round 1
    options: --no-render, --samples N, --only day|night
Output: Art/Export/Batch31_L1_TerraceRow/SM_L1_TerraceRow_*.fbx and placement.json; review renders in
Builds/art-review/Batch31_L1_TerraceRow/round<N>/.

Facade frames here are sheared: x along the front from the north corner to the south corner, y along the mean of the
two party walls scaled so that y = 1 is one metre square to the front. The JSON footprints are parallelograms (the
party walls are not square to the street), so walls, roofs and chimneys built in this frame meet the footprint's back
corners exactly; the kit draws in it as in any facade frame.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))

from drylib import export as E          # noqa: E402
from drylib import kit_l1 as K          # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
from drylib import shapes as SH         # noqa: E402

BATCH = "Batch31_L1_TerraceRow"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
REF = os.path.join(REPO, "docs", "reference", "tutorial-surroundings", "concept_01.png")
ZONE_CROP = (0, 180, 780, 720)          # x, y, w, h in concept_01 pixels: the terrace row and the cafe's edge
DARK, STONE, LEAD, IRON = K.DARK, K.STONE, "Lead_Sheet", K.IRON
OVERHANG = 0.20
SLATE_T = 0.06
LIT = {"O22", "O35", "O40"}             # night: house 1's shop (JSON 'dim') and two curtained rooms up the row
MIN_HEAD_BAND = 0.60                    # wall left between a first-floor window head and the eaves (image)

# Per house, what the image shows (JSON wins on footprint, eaves, ridge and opening positions along the facade).
# wall: kit wall material; heads: stone heads over windows; door: which end of the ground-floor span holds the door
# (N or S); chimneys: party-wall stacks this model builds, at its north (u = 0) or south (u = length) end, with pots
# and top; dormers / rooflights: (u from the north end, side); back: rear openings.
HOUSES = {
    "B06": dict(name="SM_L1_TerraceRow_House1", wall="brick", heads=True, plinth=False, shop="O22",
                chimneys=[("N", 4, 7.80), ("S", 4, 8.00)], dormers=[], rooflights=[(0.35, "back", 0.9)],
                dress={"O23": "curtain", "O24": ("blind", 0.35), "O25": "curtain"},
                back=[("sash", 1.4, 0.9), ("sash", 5.6, 0.9), ("door", 3.0, 0.95), ("case", 5.9, 0.8)]),
    "B07": dict(name="SM_L1_TerraceRow_House2", wall="brick", heads=True, plinth=False, shop="O26",
                chimneys=[], dormers=[(4.40, "front")], rooflights=[(1.40, "front", 1.1)],
                dress={"O27": ("blind", 0.5), "O28": None, "O29": "curtain"},
                back=[("sash", 1.6, 0.8), ("case", 4.3, 0.7)]),
    "B08": dict(name="SM_L1_TerraceRow_House3", wall="ashlar", heads=True, plinth=True, door="N",
                chimneys=[("N", 6, 7.20)], dormers=[], rooflights=[(1.2, "front", 1.0), (2.7, "front", 1.0)],
                dress={"O31": "curtain", "O32": ("blind", 0.3)},
                back=[("sash", 1.3, 0.8), ("case", 3.3, 0.7)]),
    "B09": dict(name="SM_L1_TerraceRow_House4", wall="render_buff", heads=False, plinth=True, door="S",
                chimneys=[("N", 4, 6.90)], dormers=[(1.10, "front")], rooflights=[],
                dress={"O34": "curtain", "O35": "curtain"},
                back=[("sash", 1.5, 0.8), ("case", 3.6, 0.7)]),
    "B10": dict(name="SM_L1_TerraceRow_House5", wall="brick", heads=True, plinth=False, door="N",
                chimneys=[], dormers=[], rooflights=[(1.5, "back", 0.9)],
                dress={"O37": ("blind", 0.4), "O38": None},
                back=[("sash", 1.2, 0.8)]),
    "B11": dict(name="SM_L1_TerraceRow_House6", wall="render_white", heads=False, plinth=True, door="S",
                chimneys=[("N", 4, 6.60)], dormers=[], rooflights=[],
                dress={"O40": "curtain", "O41": ("blind", 0.5)},
                back=[("sash", 1.2, 0.8)]),
    "B12": dict(name="SM_L1_TerraceRow_House7", wall="brick", heads=True, plinth=False, door="N",
                chimneys=[("N", 4, 6.50)], dormers=[(2.30, "front")], rooflights=[],
                dress={"O43": None, "O44": "curtain"},
                back=[("sash", 1.2, 0.8)]),
}
LAMP_NAME = "SM_L1_TerraceRow_WallLamp"
EYES = {   # level (x, y, z) eye and target
    "eye_pavement": ((-2.9, 1.65, 13.0), (3.5, 3.4, 45.0)),
    "eye_shelter": ((-10.2, 1.65, -7.6), (2.0, 3.6, 26.0)),
    "eye_above_corner": ((-0.4, 11.4, -0.4), (9.0, 4.0, 30.0)),
    "eye_rear_check": ((14.0, 8.0, 14.0), (3.0, 4.5, 32.0)),
}


def load():
    with open(BLOCK, encoding="utf-8") as fh:
        data = json.load(fh)
    return data


def v2(p):
    return Vector((p[0], p[1]))


def sheared_frame(a, c, back_a, back_c):
    """Frame at a: x along a -> c (unit), y along the mean side wall (a -> back_a, c -> back_c) scaled so y = 1 is
    one metre square to the front, z up. Returns (matrix, length, depth square to the front)."""
    d = (v2(c) - v2(a)).normalized()
    n = Vector((-d.y, d.x))                                   # inward (facade_frame's y)
    s = ((v2(back_a) - v2(a)) + (v2(back_c) - v2(c))) / 2
    depth = s.dot(n)
    y = s / depth
    mat = Matrix(((d.x, y.x, 0.0, a[0]), (d.y, y.y, 0.0, a[1]), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    return mat, (v2(c) - v2(a)).length, depth


def yz_frame(x0=0.0):
    return Matrix(((0, 0, 1, x0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def eaves_line(eaves, ridge, depth, oh=OVERHANG, t=SLATE_T):
    """(pitch, z of the slates' underside at the outer edge of the overhang)."""
    p = math.atan2(ridge - eaves, depth / 2)
    return p, eaves - oh * math.tan(p) - t / math.cos(p)


def canted_fascia(m, u0, u1, zt, oh=OVERHANG, drop=0.16, cant=0.07, t=0.03):
    """Batch piece (the kit has none): a canted timber fascia along the eaves, its top under the slates' edge at y =
    -oh, z = zt, leaning out so its foot sits `cant` further in; a soffit board closes it back to the wall."""
    outline = [(-oh + cant, zt - drop), (-oh + cant + t, zt - drop), (-oh + t, zt + 0.005), (-oh - 0.005, zt + 0.005)]
    SH.plate(m, outline, 0.0, u1 - u0, DARK, at=yz_frame(u0))
    m.box((u0, -oh + cant + t - 0.005, zt - drop), (u1, 0.0, zt - drop + 0.02), DARK)
    return {"top": zt}


def rake_flashing(m, u, depth, eaves, ridge):
    """Batch piece: lead flashing up both rakes of a roof at u, where it meets the next house's higher gable wall."""
    p = math.atan2(ridge - eaves, depth / 2)
    lift = 0.008
    for y0 in (-OVERHANG * 0.6, depth + OVERHANG * 0.6):
        z0 = eaves - OVERHANG * 0.6 * math.tan(p)
        m.bar((u, y0, z0 + lift), (u, depth / 2, ridge + lift), 0.24, 0.012, LEAD)


def ground_split(o, door_side, door_w=1.0, win_w=1.15):
    """A JSON 'door and window' span as a door opening and a window opening at its two ends."""
    if door_side == "N":
        return K.Opening(o.u, door_w, 0.0, o.head, "door"), K.Opening(o.u1 - win_w, win_w, 0.75, o.head, "window")
    return K.Opening(o.u1 - door_w, door_w, 0.0, o.head, "door"), K.Opening(o.u, win_w, 0.75, o.head, "window")


def shop_with_door(m, o, lit, door_w=0.95, pw=0.22, fascia=0.34, cornice_h=0.16, sill=0.55):
    """B07's dark shopfront filling the JSON span o (sill 0, head 2.3): a part-glazed shop door at the north end
    under the same fascia, a pilaster between door and window, the kit shopfront over the rest."""
    head = o.head
    K.door_shop(m, o.u, door_w, head, transom=0.32)
    K.shopfront(m, o.u + door_w + pw, o.width - door_w - pw, sill, head, fascia=fascia, pilaster=pw, mullions=1,
                transom=0.36, cornice_h=cornice_h, lit=lit, dress=None)
    top = head + fascia
    m.box((o.u + door_w, 0.0, 0.0), (o.u + door_w + pw, K.WALL_T, head), DARK)            # fills the cut behind
    m.box((o.u - pw, -0.10, 0.0), (o.u, 0.02, top), DARK, bevel=0.005)                       # north pilaster
    m.box((o.u - pw - 0.02, -0.13, 0.0), (o.u + 0.02, 0.02, 0.25), DARK, bevel=0.005)
    m.box((o.u - pw + 0.03, -0.20, head - 0.05), (o.u - 0.03, -0.09, top + 0.02), DARK, bevel=0.005)
    m.box((o.u, -0.12, head), (o.u + door_w + pw, 0.02, top), DARK, bevel=0.005)            # fascia over the door
    x0, x1 = o.u - pw - 0.12, o.u + door_w + 0.02
    m.box((x0 + 0.04, -0.26, top), (x1, 0.02, top + cornice_h * 0.5), DARK, bevel=0.006)
    m.box((x0, -0.32, top + cornice_h * 0.5), (x1, 0.02, top + cornice_h), DARK, bevel=0.006)
    m.box((x0, -0.32, top + cornice_h), (x1, 0.02, top + cornice_h + 0.012), LEAD)


def parapet_gable(m, depth, eaves, ridge, material, rise=0.32, t=K.WALL_T):
    """Batch piece: the north party wall carried up through the roof as a plain parapet (image: brick upstands
    between the stepped roofs, no stone copings), capped with a course of the same material a little proud."""
    slot = K.WALL_SLOT.get(material, material)
    half = depth / 2
    p = math.atan2(ridge - eaves, half)
    rv = rise / math.cos(p)
    e0 = eaves - OVERHANG * math.tan(p)
    outline = [(-OVERHANG, e0 - 0.25), (depth + OVERHANG, e0 - 0.25), (depth + OVERHANG, e0 + rv),
               (half, ridge + rv), (-OVERHANG, e0 + rv)]
    SH.plate(m, outline, 0.0, t, slot, at=yz_frame(0.0))
    for y0 in (-OVERHANG - 0.02, depth + OVERHANG + 0.02):
        z0 = e0 + rv - 0.02 * math.tan(p)
        m.bar((t / 2, y0, z0 + 0.035), (t / 2, half, ridge + rv + 0.035), t + 0.06, 0.07, slot)


def fascia_run(m, u0, u1, head, fascia, cornice_h):
    """Batch piece: the shop's fascia and cornice carried on over the house door (image: one band across house 1),
    with a small console at the free end."""
    top = head + fascia
    m.box((u0, -0.12, head), (u1, 0.02, top), DARK, bevel=0.005)
    m.box((u0, -0.26, top), (u1, 0.02, top + cornice_h * 0.5), DARK, bevel=0.006)
    m.box((u0 - 0.04, -0.32, top + cornice_h * 0.5), (u1, 0.02, top + cornice_h), DARK, bevel=0.006)
    m.box((u0 - 0.04, -0.32, top + cornice_h), (u1, 0.02, top + cornice_h + 0.012), LEAD)
    m.box((u0, -0.20, head - 0.16), (u0 + 0.09, -0.11, top + 0.02), DARK, bevel=0.005)


def plinth_runs(m, length, doors, height=0.32):
    """Stone plinth along the front, broken at the door openings."""
    cuts = sorted((d.u - 0.20, d.u1 + 0.20) for d in doors)
    a = 0.0
    for c0, c1 in cuts + [(length, length)]:
        if c0 - a > 0.1:
            K.plinth(m, a, c0, height=height)
        a = max(a, c1)


def build_house(hid, b, ops, spec, notes):
    fp = [tuple(p) for p in b["footprint"]]          # SW front, NW front, NE back, SE back
    sw, nw, ne, se = fp
    piv = (sum(p[0] for p in fp) / 4, sum(p[1] for p in fp) / 4)
    eaves, ridge = b["eaves"], b["ridge"]
    m = K.new_model(spec["name"], role=f"L1 {hid} {b['name']}")
    m.front = Vector((-1.0, 0.0, 0.0))
    wall = spec["wall"]
    wslot = K.WALL_SLOT.get(wall, wall)
    info = {"pivot_level": [round(piv[0], 4), 0.0, round(piv[1], 4)], "openings": {}}
    m.push(Matrix.Translation((-piv[0], -piv[1], 0.0)))
    S, flen, depth = sheared_frame(nw, sw, ne, se)
    info["front_length"], info["depth"] = round(flen, 3), round(depth, 3)
    o = {k: K.opening_from_json(v, nw, sw) for k, v in ops.items()}
    cuts, ground, firsts, doors = [], [], [], []
    for k in sorted(o):
        v = o[k]
        if v.kind == "door and window":
            dr, wn = ground_split(v, spec["door"])
            cuts += [dr, wn]
            doors.append(dr)
            ground += [("door", k, dr), ("gwin", k, wn)]
        elif v.kind.startswith("window") and v.sill > 1.5:
            if eaves - v.head < MIN_HEAD_BAND:
                dz = v.head - (eaves - MIN_HEAD_BAND)
                notes.append(f"{k}: sill {v.sill} -> {round(v.sill - dz, 2)}, head {v.head} -> "
                             f"{round(v.head - dz, 2)} (image: a band of wall under the eaves)")
                v = K.Opening(v.u, v.width, round(v.sill - dz, 3), round(v.head - dz, 3), v.kind, k)
            firsts.append((k, v))
            cuts.append(v)
        elif k == spec.get("shop"):
            cuts.append(v)
            ground.append(("shop", k, v))
        elif v.kind.startswith("door"):
            cuts.append(v)
            doors.append(v)
            ground.append(("door", k, v))
        else:
            raise ValueError(f"{k}: unexpected opening kind {v.kind}")
    for k, v in o.items():
        info["openings"][k] = {"u": round(v.u, 3), "width": v.width, "sill": v.sill, "head": v.head}
    with K.at(m, S):
        K.wall(m, flen, eaves, cuts, wall)
        if spec["plinth"]:
            plinth_runs(m, flen, doors)
        for kind, k, v in ground:
            lit = k in LIT
            if kind == "shop" and hid == "B06":
                K.shopfront(m, v.u, v.width, v.sill, v.head, fascia=0.32, pilaster=0.26, mullions=2,
                            transom=0.42, cornice_h=0.16, lit=lit, dress=("blind", 0.55))
                fascia_run(m, 0.24, v.u - 0.26, v.head, 0.32, 0.16)
            elif kind == "shop":
                shop_with_door(m, v, lit)
            elif kind == "door":
                fan = 0.0 if hid == "B06" else 0.32
                K.door_panelled(m, v.u, v.width, v.head, panels=4 if hid in ("B06", "B10", "B12") else 6,
                                fanlight=fan, surround="stone" if spec["heads"] or hid == "B06" else None)
            else:
                K.sash_window(m, v.u, v.sill, width=v.width, height=v.height, lit=lit,
                              dress=spec["dress"].get(k + "g", "blind"), head="stone" if spec["heads"] else None)
        for k, v in firsts:
            K.sash_window(m, v.u, v.sill, width=v.width, height=v.height, lit=k in LIT,
                          dress=spec["dress"].get(k, "blind"), head="stone" if spec["heads"] else None,
                          head_depth=min(0.22, eaves - SLATE_T - 0.30 - v.head))
        # party walls (interior; half thickness each, the neighbour builds the other half), B12's north end whole
        for u0, u1 in ((0.0, 0.30 if hid == "B12" else 0.15), (flen - 0.15, flen)):
            m.box((u0, K.WALL_T, 0.0), (u1, depth - K.WALL_T, eaves), wslot, skip=("-z",))
        fz = min(v.sill for _, v in firsts) - 0.55          # first floor: closes the house so no window sees the shop glow
        m.box((0.15, 1.10, fz), (flen - 0.15, depth - 1.10, fz + 0.05), DARK, core=False)
        rf = K.gable_roof(m, flen, depth, eaves, ridge, overhang=OVERHANG, verge=0.0, t=SLATE_T,
                          ends=("plain", "plain"), wall_material=wall)
        parapet_gable(m, depth, eaves, ridge, "brick")        # party walls are brick in every house (image)
        info["pitch_deg"] = round(rf["pitch_deg"], 2)
        p, zt = eaves_line(eaves, ridge, depth)
        canted_fascia(m, 0.0, flen, zt)
        g = K.gutter(m, 0.0, flen, zt - 0.015, proj=OVERHANG + 0.005)
        K.downpipe(m, 0.14, zt - 0.03, 0.0, gutter_y=g["outlet_y"])
        rake_flashing(m, flen - 0.10, depth, eaves, ridge)
        for end, pots, top in spec["chimneys"]:
            K.chimney(m, 0.0 if end == "N" else flen, depth / 2, eaves, top, width=0.60, depth=1.15, pots=pots)
        for u, side in spec["dormers"]:
            K.dormer(m, u, depth, eaves, ridge, width=1.0, height=0.95, setback=0.40, lit=False, dress="curtain",
                     side=side, length=flen)
        for u, side, up in spec["rooflights"]:
            K.rooflight(m, depth, eaves, ridge, u, up, side=side, length=flen)
        # back wall: its frame turns round at the south-east corner (u from the south end, seen from the yard)
        with K.at(m, Matrix.Translation((flen, depth, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z")):
            bcuts, bdraw = [], []
            s1 = round(eaves - 1.95, 2)
            for kind, u, w in spec["back"]:
                if kind == "sash":
                    op = K.Opening(u, w, s1, s1 + 1.25, "window")
                elif kind == "case":
                    op = K.Opening(u, w, 0.95, 1.95, "window")
                else:
                    op = K.Opening(u, w, 0.0, 2.05, "door")
                bcuts.append(op)
                bdraw.append((kind, op))
            K.wall(m, flen, eaves, bcuts, wall)
            for kind, op in bdraw:
                if kind == "sash":
                    K.sash_window(m, op.u, op.sill, width=op.width, height=op.height, dress="blind",
                                  head="stone" if spec["heads"] else None)
                elif kind == "case":
                    K.casement_window(m, op.u, op.sill, op.width, op.height, lights=2, dress=None,
                                      head="stone" if spec["heads"] else None)
                else:
                    K.door_panelled(m, op.u, op.width, op.head, panels=4, surround=None, knocker=False)
            canted_fascia(m, 0.0, flen, zt)
            g = K.gutter(m, 0.0, flen, zt - 0.015, proj=OVERHANG + 0.005)
            K.downpipe(m, flen - 0.14, zt - 0.03, 0.0, gutter_y=g["outlet_y"])
    m.pop()
    return m, info


def build_lamp(b06, prop):
    """P06, the wall lamp at house 1's doorway: the kit's bracket lantern on B06's front face; pivot at the JSON
    position (on the face), built in level orientation (placement yaw 0)."""
    fp = [tuple(p) for p in b06["footprint"]]
    sw, nw = fp[0], fp[1]
    px, py, pz = prop["pos"]
    m = K.new_model(LAMP_NAME, role="L1 P06 wall lamp, terrace house 1 doorway", kind="prop")
    m.front = Vector((-1.0, 0.0, 0.0))
    m.push(Matrix.Translation((-px, -pz, -py)))
    u = K.u_along(nw, sw, (px, pz))
    with K.at(m, K.facade_frame(nw, sw)):
        K.wall_lamp(m, u, py - 0.44, lit=True, arm=0.30)   # hangs under the fascia (image)
    m.pop()
    return m, {"pivot_level": [px, py, pz], "u_on_B06": round(u, 3)}

# ---------------------------------------------------------------- review set (never exported)

def _ccw(fp):
    area = sum(fp[i][0] * fp[(i + 1) % len(fp)][1] - fp[(i + 1) % len(fp)][0] * fp[i][1] for i in range(len(fp)))
    return fp if area > 0 else fp[::-1]


def review_set(scene, mats, data):
    """Road, pavement along the row, the yards behind, the canal west of the quay, and every other building of the
    JSON as a plain prism (the cafe B05 white, others concrete grey) so the row does not float. Blender world =
    level (x, z) plan, z up."""
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    s = K.new_model("SET_Ground", kind="architecture")
    s.box((-11.2, -40.0, -0.14), (60.0, 90.0, -0.12), "Asphalt")
    s.box((-60.0, -40.0, -1.6), (-11.2, 90.0, -1.5), "Water_Canal")
    s.box((-11.4, -40.0, -1.6), (-11.2, 90.0, 0.0), "Stone_Quay")
    s.box((-11.2, -40.0, -0.12), (-9.2, 90.0, 0.0), "Stone_Flag")              # quay pavement
    fronts = [(-0.34, 14.4)]
    for bid in ("B06", "B07", "B08", "B09", "B10", "B11", "B12"):
        fronts.append(tuple(next(x for x in data["buildings"] if x["id"] == bid)["footprint"][1]))
    pav = [(p[0] - 3.2, p[1]) for p in fronts][::-1] + fronts
    pav = [(-3.4, 2.0), (-1.3, 2.0), (-1.3, 6.0)] + fronts + [(fronts[-1][0] - 3.2, fronts[-1][1])] + \
        [(p[0] - 3.2, p[1]) for p in fronts[::-1]]
    SH.plate(s, _ccw(pav), -0.12, 0.0, "Stone_Flag")
    backs = []
    for bid in ("B06", "B07", "B08", "B09", "B10", "B11", "B12"):
        fp = next(x for x in data["buildings"] if x["id"] == bid)["footprint"]
        backs.append(tuple(fp[3]))
        backs.append(tuple(fp[2]))
    yard = backs + [(backs[-1][0] + 9.0, backs[-1][1]), (backs[0][0] + 9.0, backs[0][1])]
    SH.plate(s, _ccw(yard), -0.12, 0.02, "Concrete_Slab")
    mine = set(HOUSES)
    for nb in data["buildings"]:
        if nb["id"] in mine or not nb.get("footprint") or len(nb["footprint"]) < 3:
            continue
        fp = _ccw([tuple(p) for p in nb["footprint"]])
        base = float(nb.get("base_y", 0.0) or 0.0)
        top = base + float(nb.get("eaves") or 5.0)
        try:
            SH.plate(s, fp, base, top, "Render_White" if nb["id"] == "B05" else "Concrete_Slab")
        except Exception:
            continue
    K.realize(s, coll, mats)
    return coll


def concept_camera(scene, cam_json, res_x):
    """The concept image's camera (JSON camera) in Blender: Unity (x, y, z) -> Blender (x, z, y)."""
    yaw, pitch = math.radians(cam_json["yaw_deg"]), math.radians(cam_json["pitch_deg"])
    sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)
    f = Vector((sy * cp, cy * cp, -sp))
    r = Vector((cy, -sy, 0.0))
    u = r.cross(f)
    cam = bpy.data.objects.get("ConceptCam")
    if cam is None:
        cam = bpy.data.objects.new("ConceptCam", bpy.data.cameras.new("ConceptCam"))
        scene.collection.objects.link(cam)
    rot = Matrix(((r.x, u.x, -f.x), (r.y, u.y, -f.y), (r.z, u.z, -f.z)))
    p = cam_json["pos"]
    cam.matrix_world = Matrix.Translation((p[0], p[2], p[1])) @ rot.to_4x4()
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle_y = 2 * math.atan(cam_json["height"] / 2 / cam_json["focal_px"])
    cam.data.clip_start, cam.data.clip_end = 1.0, 2000.0
    scene.camera = cam
    scene.render.resolution_x = res_x
    scene.render.resolution_y = round(res_x * cam_json["height"] / cam_json["width"])
    return cam


def lighting(scene, key, lamp_pos=None):
    for o in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(o, do_unlink=True)
    if key == "day":
        R.world(scene, "#B4B8BE", 1.6)
        sun = R.light(scene, scene.collection, "Sun", "SUN", (0, 0, 30), power=0.9, colour="#F2E8DE", angle=25)
        sun.rotation_euler = (math.radians(62), 0.0, math.radians(-110))
        scene.view_settings.exposure = 0.3
    else:
        R.world(scene, "#1A2233", 0.12)
        scene.view_settings.exposure = 2.6
        if lamp_pos is not None:
            R.light(scene, scene.collection, "LampLight", "POINT", lamp_pos, power=40.0, colour="#FFC98A",
                    radius=0.08)


def _pixels(path):
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def _save(arr, out):
    img = bpy.data.images.new("tmp_out", arr.shape[1], arr.shape[0], alpha=False)
    img.pixels.foreach_set(arr.ravel())
    img.filepath_raw = out
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return out


def crop_ref(out, box):
    x, y, w, h = box
    px = _pixels(REF)
    H = px.shape[0]
    return _save(px[H - (y + h):H - y, x:x + w, :].copy(), out)


def side_by_side(left, right, out):
    import numpy as np
    a, b = _pixels(left), _pixels(right)
    h = max(a.shape[0], b.shape[0])
    canvas = np.ones((h, a.shape[1] + b.shape[1] + 8, 4), dtype=np.float32)
    canvas[h - a.shape[0]:, :a.shape[1]] = a
    canvas[h - b.shape[0]:, a.shape[1] + 8:] = b
    return _save(canvas, out)


def render_crop(scene, cam_json, path, box, log):
    concept_camera(scene, cam_json, cam_json["width"])
    x, y, w, h = box
    W, H = cam_json["width"], cam_json["height"]
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x, scene.render.border_max_x = x / W, (x + w) / W
    scene.render.border_min_y, scene.render.border_max_y = 1 - (y + h) / H, 1 - y / H
    st = R.render(scene, path, log)
    scene.render.use_border = False
    scene.render.use_crop_to_border = False
    return st


def eye_render(scene, name, eye, tgt, path, log):
    R.camera(scene, "EyeCam", (eye[0], eye[2], eye[1]), (tgt[0], tgt[2], tgt[1]), fov=R.PLAYER_FOV)
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    return R.render(scene, path, log)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 32
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    no_render = "--no-render" in argv
    out = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    log(f"start {' '.join(argv)}")
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    mats = MAT.build_l1()
    data = load()
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    instances, metrics, notes, total = [], {}, [], 0
    for hid, spec in HOUSES.items():
        b = next(x for x in data["buildings"] if x["id"] == hid)
        ops = {o["id"]: o for o in data["openings"] if o.get("building") == hid}
        m, info = build_house(hid, b, ops, spec, notes)
        obj = K.realize(m, coll, mats)
        fbx = E.export_fbx(m, export_dir)
        met = E.metrics(m, fbx, REPO)
        met["house"] = info
        metrics[m.name] = met
        total += met["triangles"]
        piv = info["pivot_level"]
        obj.location = (piv[0], piv[2], 0.0)
        lit = [f"Emit_Window_Warm ({k})" for k in sorted(LIT) if k in ops]
        inst = {"model": m.name, "id": hid, "position": piv, "yaw": 0.0, "scale": 1.0, "solid": True}
        if hid == "B06":
            inst["also"] = ["X06 (facade collider of the unbroken terrace)"]
        if lit:
            inst["lit"] = lit
        instances.append(inst)
        log(f"{m.name}: {met['triangles']} tris of {met['budget']}, slots {met['material_slots']}, open edges "
            f"{met['open_edges']}, size {met['bounds_unity']['size']}, info {info}")
    prop = next(x for x in data["props"] if x["id"] == "P06")
    b06 = next(x for x in data["buildings"] if x["id"] == "B06")
    lm, linfo = build_lamp(b06, prop)
    lobj = K.realize(lm, coll, mats)
    fbx = E.export_fbx(lm, export_dir)
    met = E.metrics(lm, fbx, REPO)
    metrics[lm.name] = met
    total += met["triangles"]
    lp = linfo["pivot_level"]
    lobj.location = (lp[0], lp[2], lp[1])
    instances.append({"model": lm.name, "id": "P06", "position": lp, "yaw": 0.0, "scale": 1.0, "solid": False,
                      "lit": ["Emit_Lamp_Warm (lantern glass)"],
                      "note": "geometry already faces Canal Side (JSON yaw 264); pivot on B06's front face"})
    log(f"{lm.name}: {met['triangles']} tris, {linfo}")
    log(f"zone total {total} triangles (limit 90000); image-led changes: {notes}")
    placement = {"batch": BATCH, "units": "metres, level (Unity) axes: x east, y up, z north; yaw about +y",
                 "boundary": "X06: the seven fronts are continuous, doors shut; collide with the house models",
                 "instances": instances}
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(placement, fh, indent=2)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump({"total_triangles": total, "notes": notes, "models": metrics}, fh, indent=2)
    if no_render:
        log("done (no render)")
        return
    review_set(scene, mats, data)
    R.setup_cycles(scene, samples=samples, res=(1280, 724))
    cam_json = data["camera"]
    ref = crop_ref(os.path.join(out, "ref_zone.png"), ZONE_CROP)
    lamp_world = (lp[0] - 0.30 * 0.99, lp[2], lp[1] - 0.25)
    for key in ("day", "night"):
        if only and key != only:
            continue
        lighting(scene, key, lamp_world)
        MAT.set_l1_emission(mats, key, scale=0.15 if key == "day" else 0.5)
        p = os.path.join(out, f"concept_crop_{key}.png")
        render_crop(scene, cam_json, p, ZONE_CROP, log)
        side_by_side(p, ref, os.path.join(out, f"sbs_concept_{key}.png"))
        R.save_jpg(scene, os.path.join(out, f"sbs_concept_{key}.png"))
        if key == "day":
            concept_camera(scene, cam_json, 1280)
            R.render(scene, os.path.join(out, f"concept_full_{key}.png"), log)
        for name, (eye, tgt) in EYES.items():
            if key == "night" and name in ("eye_above_corner", "eye_rear_check"):
                continue
            eye_render(scene, name, eye, tgt, os.path.join(out, f"{name}_{key}.png"), log)
    log("done")


if __name__ == "__main__":
    main()