"""Batch 29, L1 zone "the jeweller": B01 (corner block), B02 (side passage), B03 (rear range) and, since the 30-11
enlargement, B04 (the former lock-up shop, moved here from Batch30), their openings O01 to O15 (fixed parts in the
shells; leaves, sash, pane, shutter curtain, grille and basement pane as their own models with pivots), the lamps P03
to P05 and the service boxes P34 to P36; and the building's interior architecture on the 30-11 plan: every room of
the basement, ground and first floors (Int_Basement, Int_Ground, Int_First) and the two stairs (Int_Stairs). Built
from the L1 kit (Tools/blender/drylib/kit_l1.py) plus the batch's own pieces (jwlib.py and the jw_*.py modules);
every size and place from docs/level/L1_block.json.

    blender.exe --background --factory-startup --python Art/Blender/Batch29_L1_Jeweller/build.py -- --round 8
    options: --no-render, --samples N, --only day|night, --no-ext (interior views only), --no-int,
             --views a,b (interior views by name), --no-check
Output: Art/Export/Batch29_L1_Jeweller/*.fbx, placement.json; review renders in
Builds/art-review/Batch29_L1_Jeweller/round<N>/.
"""

import json
import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))
sys.path.insert(0, HERE)

from drylib import export as E          # noqa: E402
from drylib import kit_l1 as K          # noqa: E402
from drylib import materials as MAT     # noqa: E402
from drylib import render as R          # noqa: E402
import jwlib as J                       # noqa: E402
import jw_b01 as B1                     # noqa: E402
import jw_b02b03 as B23                 # noqa: E402
import jw_parts as P                    # noqa: E402
import jw_review as RV                  # noqa: E402
import jw_dressing as D                 # noqa: E402
import jw_weather as W                  # noqa: E402
import jw_b04 as B4                     # noqa: E402
import jw_int as INT                    # noqa: E402
import jw_stairs as ST                  # noqa: E402
import jw_check as CHK                  # noqa: E402
import jw_review_int as RI              # noqa: E402

BATCH = "Batch29_L1_Jeweller"
PRE = "SM_L1_Jeweller_"
BLOCK = os.path.join(REPO, "docs", "level", "L1_block.json")
REF_CROP = os.path.join(REPO, "Builds", "art-review", BATCH, "ref", "jeweller_all.jpg")
CROP = (980, 330, 940, 730)
NEW_SLOTS = {
    "Roof_Felt": dict(albedo="#3E3F40", metallic=0.0, smooth=0.35, kind="plain",
                      unity="M_Roof_Felt (new: bitumen roofing felt on the flat roofs, mineral grit, moss and "
                            "standing water patches)"),
    "Brass_Aged": dict(albedo="#9C8052", metallic=1.0, smooth=0.55, kind="plain",
                       unity="M_Brass_Aged (new: door furniture of the jeweller's front door, sash lifts and catches, "
                             "the grille's padlock; aged lacquered brass, rubbed brighter where held)"),
    "Roof_Felt_Mineral": dict(albedo="#6E6C66", metallic=0.0, smooth=0.18, kind="plain",
                              unity="M_Roof_Felt_Mineral (new: mineral-surfaced cap sheet of the flat roofs, grey slate "
                                    "grit, laid in 1 m rolls over Roof_Felt)"),
    "Moss_Roof": dict(albedo="#5B6034", metallic=0.0, smooth=0.12, kind="plain",
                      unity="M_Moss_Roof (new: cushion moss on flat roofs and upstands, olive green, damp)"),
    "Floor_Terrazzo": dict(albedo="#C8C0B1", metallic=0.0, smooth=0.55, kind="plain",
                           unity="M_Floor_Terrazzo (new: polished pale terrazzo of the showroom floor)"),
    "Floor_Vinyl": dict(albedo="#8A8578", metallic=0.0, smooth=0.38, kind="plain",
                        unity="M_Floor_Vinyl (new: worn grey-beige sheet vinyl of the staff rooms, the stair treads "
                              "and landings; scuffed in the walking lines)"),
    "Plaster_Int_White": dict(albedo="#E9E4D8", metallic=0.0, smooth=0.18, kind="plain",
                              unity="M_Plaster_Int_White (new: clean painted interior plaster, walls above the dado and "
                                    "ceilings of the showroom, office and upper hall)"),
    "Plaster_Int_Staff": dict(albedo="#D8D3C4", metallic=0.0, smooth=0.15, kind="plain",
                              unity="M_Plaster_Int_Staff (new: plainer painted plaster, a little scuffed: back hall, "
                                    "strong room, stairwells, workshop, staff room)"),
    "Floor_Boards": dict(albedo="#6E4E33", metallic=0.0, smooth=0.35, kind="plain",
                         unity="M_Floor_Boards (new: timber floorboards, boards along UV u, laid the long way of the "
                               "room: office, workshop, upper hall; hardwood door sills)"),
    "Fabric_Linen": dict(albedo="#D3C7AD", metallic=0.0, smooth=0.20, kind="plain",
                         unity="M_Fabric_Linen (new: ivory linen of the window display's neck busts and bed cloth)"),
}
# Eye points: (eye, target) in level coordinates (x, y, z)
EYES = {
    "eye_frontdoor": ((-2.20, 1.65, -0.20), (-0.48, 1.30, 0.82)),
    "eye_shopwindow": ((2.90, 1.65, -2.00), (2.90, 1.45, 0.5)),
    "eye_yard_sidedoor": ((9.8, 1.65, -1.7), (7.15, 1.2, 0.0)),
    "eye_yard_fireexit": ((10.3, 1.65, 1.2), (11.2, 4.4, 6.0)),
    "eye_quay": ((3.0, 1.65, -15.0), (3.0, 4.2, 2.0)),
}
NIGHT_EYES = ("eye_frontdoor", "eye_shopwindow", "eye_yard_fireexit", "eye_quay")


def lv(p):
    """Blender (x, y, z) -> level (x, y, z)."""
    return [round(p[0], 4), round(p[2], 4), round(p[1], 4)]


def unity_yaw_to_blender(yaw):
    return math.radians(-yaw)


def load():
    with open(BLOCK, encoding="utf-8") as fh:
        data = json.load(fh)
    bs = {b["id"]: b for b in data["buildings"]}
    ops = {o["id"]: o for o in data["openings"] if o.get("building") in ("B01", "B02", "B03", "B04")}
    props = {p["id"]: p for p in data["props"]}
    return data, bs, ops, props


def moving(name, role, pivot):
    m = K.new_model(PRE + name, role=role, kind="prop")
    m.push(Matrix.Translation(-Vector(pivot)))
    return m


def recentre(m):
    """Move a model built in level coordinates so its pivot is the centre of its bounds; returns that centre."""
    vs = list(m.bm.verts)
    lo = Vector([min(v.co[i] for v in vs) for i in range(3)])
    hi = Vector([max(v.co[i] for v in vs) for i in range(3)])
    c = (lo + hi) / 2
    bmesh.ops.translate(m.bm, vec=-c, verts=vs)
    m.core_min -= c
    m.core_max -= c
    return c


# Glass the game breaks or cuts (GDD 13.3): every pane is its own model (role "pane"); the glazed leaves and the
# stair window's sliding sash keep their glass as a child mesh named "Glass" (LEAF_GLASS).
PANES = {"O02": ("O02_FrontDoor_Transom_Pane", "L1 O02 front door transom light, the glass"),
         "O12": ("O12_CanalWindow_Pane", "L1 O12 canal window (the second display), the glass (one sheet behind the "
                                          "mullions and transom bars)"),
         "O11 fanlight": ("O11_CanalDoor_Fanlight_Pane", "L1 O11 Canal Door fanlight, the glass"),
         "O10 upper": ("O10_StairWindow_UpperSash_Pane", "L1 O10 stair window, the fixed upper sash's glass "
                                                          "(both lights)")}
LEAF_GLASS = ("O01_FrontDoor_LeafNorth", "O01_FrontDoor_LeafSouth", "O11_CanalDoor_Leaf",
              "O10_StairWindow_LowerSash")


def build_all(data, bs, ops, props):
    out = {"models": [], "inst": [], "info": {}}

    def add(m, inst):
        out["models"].append(m)
        out["inst"].extend(inst)

    panes = {k: K.new_model(PRE + n, role=r, kind="prop") for k, (n, r) in PANES.items()}
    B1.GLASS_INTO["O02"] = panes["O02"]
    B4.GLASS_INTO["O12"] = panes["O12"]
    B4.GLASS_INTO["O11 fanlight"] = panes["O11 fanlight"]
    out["panes"] = panes

    # ---- shells
    shell = K.new_model(PRE + "B01_Shell", role="L1 B01 jeweller corner block: ashlar shell, dressings, fixed opening parts")
    blinds = K.new_model(PRE + "B01_Blinds_Lit", role="L1 B01 venetian blinds of O05 to O07, slats on Emit_Window_Warm")
    o, sg, info = B1.build_shell(shell, blinds, data, ops)
    out["info"]["B01"] = info
    roof = K.new_model(PRE + "B01_Roof", role="L1 B01 hipped slate roof, east gable, chimneys")
    out["info"]["roof"] = B1.build_roof(roof, bs["B01"])
    out["info"]["weather"] = weather(shell, roof, o, bs["B01"])
    b02 = K.new_model(PRE + "B02_Shell", role="L1 B02 side passage: rendered shell, coping, felt roof, O08 surround and frame")
    out["info"]["B02"] = B23.build_b02(b02, ops)
    b03 = K.new_model(PRE + "B03_Shell", role="L1 B03 rear range: rendered shell, coping, felt roof, O09 frame, O10 frame and upper sash")
    o9, o10 = B23.build_b03(b03, ops)
    origin = [0.0, 0.0, 0.0]
    for m, bid in ((shell, "B01"), (roof, "B01"), (b02, "B02"), (b03, "B03")):
        add(m, [{"model": m.name, "id": bid, "position": origin, "yaw": 0.0, "scale": 1.0, "solid": True,
                 "pivot": "level origin (the arris at pavement level); authored in level coordinates"}])
    add(blinds, [{"model": blinds.name, "id": "O05 O06 O07", "position": origin, "yaw": 0.0, "scale": 1.0,
                  "solid": False, "lit": ["Emit_Window_Warm: the slats (the lit rooms behind the blinds)"],
                  "blinds_down": {k: v for k, v in (("O05", 0.75), ("O06", 0.5), ("O07", 0.5))}}])

    # ---- what is seen through the glass: the O03 window display and the showroom backdrop
    disp = K.new_model(PRE + "O03_WindowDisplay", role="L1 O03 window display: stepped plinths, busts with "
                       "necklaces, ring cones, trays, watch pillows, lit back panels, pelmet downlights")
    di = D.window_display(disp, data, o["O03"], info["O03"]["mullions"])
    add(disp, [{"model": disp.name, "id": "O03", "role": "window_display",
                "json": "jeweller.floors.ground.windows['Shop window'].display", "position": origin, "yaw": 0.0,
                "scale": 1.0, "solid": True, "pivot": "level origin; authored in level coordinates",
                "lit": ["Emit_Window_Warm: the three back panels, the downlight lenses, the concealed strip behind "
                        "the head"],
                "lights_unity": {"type": "spot, down, 40 deg, warm #FFD6A0, range 1.8 m",
                                 "positions": [lv(p) for p in di["lights"]]},
                "note": "reachable after the pane is smashed (Z5); the jewellery is dressing, the loot comes from "
                        "the loot package"}])
    # 30-11: B01_ShopBackdrop is gone, the real interior replaces it.

    # ---- B04, the former lock-up shop (moved from Batch30), and the Canal Door's leaf (O11)
    b04 = K.new_model(PRE + "B04_Shell", role="L1 B04 former lock-up shop, the jeweller's since 30-11: brick front, "
                      "shopfront with the canal window O12 and the Canal Door O11, fascia, sashes, slate slope, dormer")
    o4s, i4 = B4.build_b04(b04, bs["B04"], ops)
    out["info"]["B04"] = i4
    add(b04, [{"model": b04.name, "id": "B04", "position": origin, "yaw": 0.0, "scale": 1.0, "solid": True,
               "pivot": "level origin (the arris at pavement level); authored in level coordinates",
               "openings": "O11 (kit opening 1.1 x 2.1 m, fanlight to 2.6 m), O12 (clear glass, the open-backed "
                           "display behind it is the fit-out's), O13, O14, O15"}])
    F4 = B4.frame()
    d11 = o4s["O11"]
    lx0, lx1 = d11.u + 0.053, d11.u1 - 0.053
    piv, free = F4 @ Vector((lx1, 0.075, 0.0)), F4 @ Vector((lx0, 0.075, 0.0))
    m = moving("O11_CanalDoor_Leaf", "L1 O11 Canal Door, part-glazed timber leaf (the lock-up's shop door)", piv)
    with K.at(m, F4):
        B4.leaf(m, d11)
    add(m, [{"model": m.name, "id": "O11", "json": "door 'Canal Door'", "position": lv(piv), "yaw": 0.0,
             "scale": 1.0, "solid": True, "pivot": "hinge axis (south jamb) at the leaf's inner face, floor level",
             "closed_pose": "as placed",
             "motion": {"type": "hinge", "axis_unity": [0, 1, 0], "opens_into": "Showroom",
                        "open_yaw_deg": 90 * J.unity_open_sign((piv.x, piv.y), (free.x, free.y), (1.0, 0.0))},
             "lock": "thumb turn inside, cylinder outside (the JSON's Canal Door lock)"}])

    # ---- the interior architecture (30-11 plan) and the stairs
    ints = {f: K.new_model(PRE + "Int_" + f.capitalize(),
                           role=f"L1 jeweller interior, {f} floor: walls, linings, floors, ceilings, openings, trims")
            for f in ("basement", "ground", "first")}
    plan, ii = INT.build(data, ints)
    out["info"]["interior"] = ii
    out["plan"] = plan
    rooms = {f: [r["name"] for r in plan.rooms[f]] for f in plan.rooms}
    for f, mm in ints.items():
        add(mm, [{"model": mm.name, "id": f"jeweller {f} floor", "rooms": rooms[f], "role": "interior_shell",
                  "position": origin, "yaw": 0.0, "scale": 1.0, "solid": True,
                  "pivot": "level origin; authored in level coordinates",
                  "json": f"jeweller.floors['{f}']"}])
    stairs = K.new_model(PRE + "Int_Stairs", role="L1 jeweller stairs: main dog-leg (timber) and basement dog-leg "
                         "(concrete), landings, spine walls, handrails, balustrade")
    out["info"]["stairs"] = ST.build(stairs, data)
    add(stairs, [{"model": stairs.name, "id": "jeweller stairs", "rooms": ["Stairwell", "Basement Stairs"],
                  "role": "interior_shell", "position": origin, "yaw": 0.0, "scale": 1.0, "solid": True,
                  "pivot": "level origin; authored in level coordinates",
                  "collision": "the grey-box's ramp colliders carry the walk; steps, landings and rails as drawn"}])

    # ---- O10 stair window lower sash (slides up)
    F3 = K.facade_frame(B23.B03_A, B23.B03_B)
    g = J.sash_geometry(o10)
    x0, x1, z0, z1 = g["lower"]
    yl = g["lower_y"]
    piv = F3 @ Vector(((x0 + x1) / 2, (yl[0] + yl[1]) / 2, z0))
    sash = moving("O10_StairWindow_LowerSash", "L1 O10 stair window, lower sash (slides up)", piv)
    with K.at(b03, F3):
        with K.at(sash, F3):
            with K.at(panes["O10 upper"], F3):
                J.sash_window(b03, o10, lower_into=sash, upper_glass=panes["O10 upper"])
    for key, pm in panes.items():
        c = recentre(pm)
        oid = key.split()[0]
        add(pm, [{"model": pm.name, "id": oid, "role": "pane", "position": lv(c), "yaw": 0.0, "scale": 1.0,
                  "solid": True, "pivot": "centre of the glass",
                  "note": {"O02": "fixed transom light over the front door (B01_Shell keeps its frame)",
                           "O12": "laminated, glass-break sensor (Z5); the frame, mullions and transom stay in "
                                  "B04_Shell",
                           "O11": "fixed fanlight over the Canal Door (B04_Shell keeps its frame)",
                           "O10": "the fixed upper sash's two lights (B03_Shell keeps the sash and its bar); the "
                                  "sliding lower sash's glass is the child 'Glass' of O10_StairWindow_LowerSash"}[oid]}])
    add(sash, [{"model": sash.name, "id": "O10", "json": "traversal 'Stair Window'", "position": lv(piv),
                "yaw": 0.0, "scale": 1.0, "solid": True, "pivot": "bottom rail, centre, mid-thickness",
                "closed_pose": "as placed", "motion": {"type": "slide", "axis_unity": [0, 1, 0],
                                                       "open_m": g["travel"]}}])

    # ---- front door pair (O01), hinged at both jambs, opening into the showroom
    Fd = K.facade_frame(B1.DOOR_A, B1.DOOR_B)
    d = o["O01"]
    inward = (Fd[0][1], Fd[1][1])
    mid = d.u + d.width / 2
    for side, (lx0, lx1), hinge_left in (("North", (d.u + 0.053, mid - 0.002), True),
                                         ("South", (mid + 0.002, d.u1 - 0.053), False)):
        hx, fx = (lx0, lx1) if hinge_left else (lx1, lx0)
        piv = Fd @ Vector((hx, 0.075, 0.0))
        free = Fd @ Vector((fx, 0.075, 0.0))
        m = moving("O01_FrontDoor_Leaf" + side, f"L1 O01 front door, glazed leaf ({side.lower()} jamb)", piv)
        with K.at(m, Fd):
            P.glazed_leaf(m, lx0, lx1, hinge_left, active=not hinge_left, letter=hinge_left)
        sign = J.unity_open_sign((piv.x, piv.y), (free.x, free.y), inward)
        add(m, [{"model": m.name, "id": "O01", "json": "door 'Front Door'", "position": lv(piv), "yaw": 0.0,
                 "scale": 1.0, "solid": True, "pivot": "hinge axis at the leaf's inner face, floor level",
                 "closed_pose": "as placed", "motion": {"type": "hinge", "axis_unity": [0, 1, 0],
                                                        "opens_into": "Showroom", "open_yaw_deg": 90 * sign},
                 "lock": "active leaf (cylinder escutcheon)" if not hinge_left else "passive leaf (letter plate)"}])

    # ---- side door (O08): hinge west, opens in; fire exit (O09): hinge west, opens out
    F2 = K.facade_frame(B23.B02_A, B23.B02_B)
    o8 = K.opening_from_json(ops["O08"], B23.B02_A, B23.B02_B)
    lx0, lx1 = o8.u + 0.053, o8.u1 - 0.053
    piv, free = F2 @ Vector((lx0, 0.08, 0.0)), F2 @ Vector((lx1, 0.08, 0.0))
    m = moving("O08_SideDoor_Leaf", "L1 O08 side door, steel security leaf", piv)
    with K.at(m, F2):
        P.steel_leaf(m, lx0, lx1, 0.017, 2.045, 0.03, 0.08, True, outside="lever")
    add(m, [{"model": m.name, "id": "O08", "json": "door 'Side Door'", "position": lv(piv), "yaw": 0.0,
             "scale": 1.0, "solid": True, "pivot": "hinge axis (west) at the leaf's inner face, floor level",
             "closed_pose": "as placed",
             "motion": {"type": "hinge", "axis_unity": [0, 1, 0], "opens_into": "Showroom",
                        "open_yaw_deg": 90 * J.unity_open_sign((piv.x, piv.y), (free.x, free.y), (0.0, 1.0))}}])
    lx0, lx1 = o9.u + 0.053, o9.u1 - 0.053
    piv, free = F3 @ Vector((lx0, 0.025, o9.sill)), F3 @ Vector((lx1, 0.025, o9.sill))
    m = moving("O09_FireExit_Leaf", "L1 O09 fire exit, steel security leaf", piv)
    with K.at(m, F3):
        P.steel_leaf(m, lx0, lx1, o9.sill + 0.017, o9.head - 0.053, 0.025, 0.075, True, outside="cylinder",
                     hinges_out=True, label=False)
    add(m, [{"model": m.name, "id": "O09", "json": "door 'Fire Exit'", "position": lv(piv), "yaw": 0.0,
             "scale": 1.0, "solid": True, "pivot": "hinge axis (west) at the leaf's outer face, landing level",
             "closed_pose": "as placed",
             "motion": {"type": "hinge", "axis_unity": [0, 1, 0], "opens_into": "Fire Escape",
                        "open_yaw_deg": 90 * J.unity_open_sign((piv.x, piv.y), (free.x, free.y), (0.0, -1.0))}}])

    # ---- shop window pane (one laminated sheet) and the shutter curtain
    px0, px1, pz0, pz1 = sg["pane"]
    py0, py1 = sg["pane_y"]
    piv = Vector(((px0 + px1) / 2, (py0 + py1) / 2, (pz0 + pz1) / 2))
    m = moving("O03_ShopWindow_Pane", "L1 O03 shop window, one laminated pane (smashable)", piv)
    m.box((px0, py0, pz0), (px1, py1, pz1), "Glass_Laminated")
    add(m, [{"model": m.name, "id": "O03", "role": "pane", "json": "traversal 'Shop Window (smash)' Pane",
             "position": lv(piv),
             "yaw": 0.0, "scale": 1.0, "solid": True, "pivot": "centre of the sheet",
             "size_m": [round(px1 - px0, 3), round(pz1 - pz0, 3), round(py1 - py0, 3)]}])
    cx0, cx1 = sg["curtain_x"]
    cy0, cy1 = sg["curtain_y"]
    zb = data["jeweller"]["security"]["shutter"]["day_night_bottom_y"]
    length = o["O03"].head - data["jeweller"]["security"]["shutter"]["down_bottom_y"] + 0.06
    piv = Vector(((cx0 + cx1) / 2, (cy0 + cy1) / 2, zb))
    m = moving("O03_ShutterCurtain", "L1 O03 roller shutter curtain (laths, bottom bar, lock)", piv)
    P.curtain(m, cx0, cx1, cy0, cy1, zb, length)
    add(m, [{"model": m.name, "id": "O03", "json": "jeweller.shutter", "position": lv(piv), "yaw": 0.0,
             "scale": 1.0, "solid": True, "pivot": "bottom of the bottom bar, centre (the Shutter root)",
             "closed_pose": f"bottom at {zb} (day and night); down: translate {round(1.0 - zb, 3)} on Unity y",
             "note": "the curtain runs in the reveal (y 6 to 30 mm behind the face); above the head it is hidden "
                     "inside the wall up to 4.1 m",
             "motion": {"type": "slide", "axis_unity": [0, 1, 0],
                        "down_m": round(data['jeweller']['security']['shutter']['down_bottom_y'] - zb, 3),
                        "drop_s": data["jeweller"]["security"]["shutter"]["drop_s"]}}])

    # ---- basement grille and the pane behind it
    o4 = o["O04"]
    piv = Vector((o4.u - 0.025, -0.08, o4.sill))
    m = moving("O04_BasementGrille", "L1 O04 basement grille, hinged, padlocked", piv)
    P.grille(m, o4)
    free = (o4.u1, -0.08)
    add(m, [{"model": m.name, "id": "O04", "json": "traversal 'Basement Window' (barrier 1: padlock)",
             "position": lv(piv), "yaw": 0.0, "scale": 1.0, "solid": True,
             "pivot": "hinge pins (west), bottom of the grille", "closed_pose": "as placed",
             "motion": {"type": "hinge", "axis_unity": [0, 1, 0], "opens_into": "Street",
                        "open_yaw_deg": 100 * J.unity_open_sign((piv.x, piv.y), free, (0.0, -1.0))},
             "padlock_level": [round(o4.u1 + 0.0425, 3), 0.20, -0.12]}])
    pane = data["jeweller"]["floors"][0]["windows"][0]["pane"]
    c = ((pane["a"][0] + pane["b"][0]) / 2, pane["a"][1] + 0.045, pane["head"])
    m = moving("O04_BasementPane", "L1 O04 pane at the foot of the light shaft", c)
    P.basement_pane(m, pane)
    add(m, [{"model": m.name, "id": "O04", "role": "pane",
             "json": "traversal 'Basement Window' Basement Pane (barrier 2)",
             "position": lv(c), "yaw": 0.0, "scale": 1.0, "solid": True,
             "pivot": "head of the pane, inner face (hinged at its head)", "closed_pose": "as placed",
             "motion": {"type": "hinge", "axis_unity": [1, 0, 0], "open_deg": -90,
                        "note": "negative rotation about Unity +x swings the bottom north, into the utility"}}])

    # ---- props
    lamps = []
    p3 = props["P03"]
    nrm = J.seg_normal(B1.DOOR_A, B1.DOOR_B)
    yaw3 = round((math.degrees(math.atan2(nrm[0], nrm[1])) + 360) % 360, 2)
    m = K.new_model(PRE + "P03_WallLantern", role="L1 P03 swan-neck wall lantern at the front door", kind="prop")
    li = P.lantern(m)
    out["models"].append(m)
    out["inst"].append({"model": m.name, "id": "P03", "position": p3["pos"], "yaw": yaw3, "json_yaw": p3["yaw"],
                        "scale": 1.0, "solid": False, "pivot": "back plate centre, on the wall",
                        "lit": ["Emit_Lamp_Warm: the lantern's glass"],
                        "light_local_unity": [li["light_local"][0], li["light_local"][2], li["light_local"][1]]})
    lamps.append(("P03", p3["pos"], yaw3, li["light_local"]))
    m = K.new_model(PRE + "Bulkhead", role="L1 P04 and P05 bulkhead downlights", kind="prop")
    li = P.bulkhead(m)
    out["models"].append(m)
    for pid in ("P04", "P05"):
        p = props[pid]
        out["inst"].append({"model": m.name, "id": pid, "position": p["pos"], "yaw": p["yaw"], "scale": 1.0,
                            "solid": False, "pivot": "box centre", "lit": ["Emit_Lamp_Warm: the diffuser"],
                            "light_local_unity": [li["light_local"][0], li["light_local"][2],
                                                  li["light_local"][1]]})
        lamps.append((pid, p["pos"], p["yaw"], li["light_local"]))
    for pid, nm, fn in (("P34", "P34_BellBox", P.bell_box), ("P35", "P35_MeterBox", P.meter_box),
                        ("P36", "P36_JunctionBox", P.junction_box)):
        p = props[pid]
        m = K.new_model(PRE + nm, role=f"L1 {pid} {p['name']}", kind="prop")
        sx, sy, sz = p["size"]
        fn(m, sx, sy, sz)
        out["models"].append(m)
        out["inst"].append({"model": m.name, "id": pid, "position": p["pos"], "yaw": p["yaw"], "scale": 1.0,
                            "solid": False, "pivot": "box centre",
                            "lit": ["Emit_Orange: the strobe (alarm only)"] if pid == "P34" else []})
    out["lamps"] = lamps
    return out


def weather(shell, roof, o, b01):
    """The kit's 'Weather' vertex colour on the ashlar (soot under every sill and the cornice, damp plinth, moss),
    the slates (moss low on the slopes and on the north slopes) and the chimney brick (soot at the top)."""
    fp = [tuple(p) for p in b01["footprint"]]
    drips = []
    for key, (a, b) in (("O05", (B1.DOOR_A, B1.DOOR_B)), ("O06", (B1.SOUTH_A, B1.SOUTH_B)),
                        ("O07", (B1.SOUTH_A, B1.SOUTH_B)), ("O03", (B1.SOUTH_A, B1.SOUTH_B))):
        w = o[key]
        A, Bv = Vector(a), Vector(b)
        d = (Bv - A).normalized()
        pad = 0.14 if key == "O03" else 0.12
        p0, p1 = A + d * (w.u - pad), A + d * (w.u1 + pad)
        drips.append(((p0.x, p0.y), (p1.x, p1.y), w.sill - (0.10 if key == "O03" else 0.07),
                      0.9 if key == "O03" else 1.5))
    sel = W.outer_faces(fp)
    n1 = W.grid_cut(shell, W.ASHLAR, sel, (0.3, 0.3, 0.3))
    W.paint(shell, {W.ASHLAR: W.ashlar_fn(drips, downpipes=[(6.06, -0.06)])})
    n2 = W.grid_cut(roof, W.SLATE, lambda f: f.normal.z > 0.3, (0.4, 0.4, 0.25))
    W.paint(roof, {W.SLATE: W.slate_fn(b01["eaves"], b01["ridge"]), W.BRICK: W.brick_fn(9.5),
                   W.ASHLAR: W.ashlar_fn([], base=0.5)})
    return {"ashlar_cuts": n1, "slate_cuts": n2, "drips": len(drips)}


EXTERIOR_SLOTS = ("Render_White", "Render_Buff", "Stone_", "Slate_")


def boards_long_way(m, obj, plan):
    """Floor_Boards (boards along UV u, 0.5 UV per metre): u along the room's longer side (north in the office and
    the workshop, east in the upper hall's main part)."""
    if "Floor_Boards" not in m.slots:
        return 0
    k = m.slots.index("Floor_Boards")
    uv = obj.data.uv_layers["UVMap"].data
    n = 0
    for p in obj.data.polygons:
        if p.material_index != k or p.normal.z < 0.9:
            continue
        r = plan.room_at("first", p.center.x, p.center.y)
        along_z = r is None or r["name"] in ("Office", "Workshop")
        for li in p.loop_indices:
            co = obj.data.vertices[obj.data.loops[li].vertex_index].co
            uv[li].uv = (co.y * 0.5, -co.x * 0.5) if along_z else (co.x * 0.5, co.y * 0.5)
        n += 1
    return n


def slot_audit(models, objs, plan):
    """Faces per slot of the interior models, and the shells' faces seen from inside a room (their centre, nudged
    6 mm along the normal, falls in a room's inner polygon at that floor's height) by slot."""
    import jw_int as I
    out = {"int": {}, "shell_inside": {}, "exterior_slot_faces": []}
    for m in models:
        obj = objs.get(m.name)
        if obj is None:
            continue
        is_int = "_Int_" in m.name
        if not is_int and "_Shell" not in m.name:
            continue
        for p in obj.data.polygons:
            s = m.slots[p.material_index]
            if is_int:
                out["int"].setdefault(m.name[len(PRE):], {})
                out["int"][m.name[len(PRE):]][s] = out["int"][m.name[len(PRE):]].get(s, 0) + 1
                inside = True
            else:
                c, nrm = p.center, p.normal
                q = (c.x + nrm.x * 0.006, c.y + nrm.y * 0.006)
                inside = False
                for f, (y_f, y_c) in I.LEVELS.items():
                    top = J.b04_ceil(q[0]) if f == "first" and q[0] < J.B04_XS and q[1] > 2.1 else y_c
                    if y_f + 0.004 <= c.z + nrm.z * 0.006 <= top - 0.004 and plan.room_at(f, *q):   # faces in the room's air
                        inside = True
                        break
                if not inside:
                    continue
                out["shell_inside"].setdefault(m.name[len(PRE):], {})
                d = out["shell_inside"][m.name[len(PRE):]]
                d[s] = d.get(s, 0) + 1
            if inside and s.startswith(EXTERIOR_SLOTS):
                out["exterior_slot_faces"].append([m.name[len(PRE):], s, [round(v, 3) for v in
                                                                         (p.center.x, p.center.z, p.center.y)]])
    return out


def split_glass(m, obj, coll):
    """Move the glass faces of a leaf into a child mesh object named 'Glass' (same pivot), so the engine can hide
    the broken glass without hiding the leaf."""
    gi = {i for i, s in enumerate(m.slots) if s.startswith("Glass")}
    me_g = obj.data.copy()
    me_g.name = m.name + "_Glass"
    for me, keep_glass in ((me_g, True), (obj.data, False)):
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index in gi) != keep_glass],
                         context="FACES")
        used = sorted({f.material_index for f in bm.faces})
        remap = {o: n for n, o in enumerate(used)}
        for f in bm.faces:
            f.material_index = remap[f.material_index]
        bm.to_mesh(me)
        bm.free()
        mats = [me.materials[i] for i in used]
        me.materials.clear()
        for mt in mats:
            me.materials.append(mt)
    old = bpy.data.objects.get("Glass")
    if old is not None:
        old.name = old.name + "_prev"
    g = bpy.data.objects.new("Glass", me_g)
    coll.objects.link(g)
    g.parent = obj
    g.matrix_parent_inverse = Matrix.Identity(4)
    return g


def export_with_children(obj, children, folder):
    path = os.path.join(folder, obj.name + ".fbx")
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in [obj] + children:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
        axis_forward="Z", axis_up="Y", bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True, use_triangles=False,
        use_custom_props=False, add_leaf_bones=False, bake_anim=False, path_mode="STRIP",
        embed_textures=False, use_metadata=False)
    return path


GLASS_OPENINGS = {"O01+O02": ((-0.2, 0.34), (-0.76, 1.29), 0.0, 2.7), "O11+fanlight": ((-1.3, 2.35), (-1.3, 3.45), 0.0, 2.6),
                  "O12": ((-1.3, 3.5), (-1.3, 5.6), 0.6, 2.6), "O10": ((9.3, 6.0), (10.2, 6.0), 4.2, 5.6)}


def glass_left(objs):
    """Glass faces still inside the shells or interiors at the openings whose glass the game breaks."""
    res = {k: {} for k in GLASS_OPENINGS}
    for o in objs:
        mw = o.matrix_world
        gi = {i for i, mt in enumerate(o.data.materials) if mt and "Glass" in mt.name}
        for p in o.data.polygons:
            if p.material_index not in gi:
                continue
            c = mw @ p.center
            for k, (a, b, y0, y1) in GLASS_OPENINGS.items():
                A, B = Vector(a), Vector(b)
                d = (B - A)
                L = d.length
                d /= L
                r = Vector((c.x, c.y)) - A
                t, v = r.dot(d), abs(r.x * d.y - r.y * d.x)
                if -0.05 <= t <= L + 0.05 and v < 0.2 and y0 - 0.05 <= c.z <= y1 + 0.05:
                    res[k][o.name] = res[k].get(o.name, 0) + 1
    return res


def ensure_slots(mats, models):
    pools = [NEW_SLOTS] + [getattr(MAT, n) for n in ("CLASSES", "TOOL_CLASSES", "SECURITY_CLASSES", "LOOT_CLASSES",
                                                     "SET") if hasattr(MAT, n)]
    pools += [v for v in vars(MAT).values() if isinstance(v, dict) and v and
              all(isinstance(x, dict) and "albedo" in x for x in v.values())]
    for m in models:
        for s in m.slots:
            if s in mats:
                continue
            spec = next((p[s] for p in pools if s in p), None)
            if spec is None:
                raise KeyError(f"no material class for slot {s}")
            mats[s] = MAT.build(s, spec)
            if s.startswith("Emit_"):
                b = mats[s].node_tree.nodes["Principled BSDF"]
                b.inputs["Emission Color"].default_value = MAT.hex_lin("#FF7A1A")
                b.inputs["Emission Strength"].default_value = 0.0
    return mats


def place(obj, inst):
    p = inst["position"]
    obj.location = (p[0], p[2], p[1])
    obj.rotation_euler = (0.0, 0.0, unity_yaw_to_blender(inst["yaw"]))


def lamp_world(pos, yaw, local):
    """World (Blender) position of a lamp's light: local Blender (x, y, z) of the prop rotated by the yaw."""
    phi = unity_yaw_to_blender(yaw)
    v = Matrix.Rotation(phi, 3, "Z") @ Vector(local)
    return (pos[0] + v.x, pos[2] + v.y, pos[1] + v.z)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    samples = int(argv[argv.index("--samples") + 1]) if "--samples" in argv else 32
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    no_render = "--no-render" in argv
    no_ext, no_int, no_check = "--no-ext" in argv, "--no-int" in argv, "--no-check" in argv
    views = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
    out_dir = os.path.join(REPO, "Builds", "art-review", BATCH, f"round{round_no}")
    os.makedirs(out_dir, exist_ok=True)
    logf = open(os.path.join(out_dir, "build.log"), "a", encoding="utf-8")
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
    data, bs, ops, props = load()
    built = build_all(data, bs, ops, props)
    ensure_slots(mats, built["models"])
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    os.makedirs(export_dir, exist_ok=True)
    metrics = {}
    objs = {}
    for m in built["models"]:
        obj = K.realize(m, coll, mats)
        if m.name.endswith("Int_First"):
            boards_long_way(m, obj, built["plan"])
        if m.name[len(PRE):] in LEAF_GLASS:
            child = split_glass(m, obj, coll)
            fbx = export_with_children(obj, [child], export_dir)
            child.name = m.name + "_Glass"           # the FBX names it "Glass"; unique in this scene
        else:
            fbx = E.export_fbx(m, export_dir)
        for inst in built["inst"]:
            if inst["model"] == m.name:
                m.placements.append((inst["id"], inst["position"], inst["yaw"], "placement.json"))
        met = E.metrics(m, fbx, REPO)
        metrics[m.name] = met
        objs[m.name] = obj
        log(f"{m.name}: {met['triangles']} tris / {met['budget']}, slots {met['material_slots']}, "
            f"open edges {met['open_edges']}, size {met['bounds_unity']['size']}")
    for inst in built["inst"]:
        if inst["model"][len(PRE):] in LEAF_GLASS:
            inst["glass_child"] = "Glass"         # child mesh with the leaf's glass, hidden when it breaks
    placement = {"batch": BATCH, "units": "metres, level (Unity) axes: x east, y up, z north; yaw about +y, "
                 "positive clockwise seen from above",
                 "note": "Building models are authored in level coordinates (pivot on the level origin). Moving "
                         "parts are authored in level orientation (yaw 0) with the pivot at their origin; motion "
                         "gives the axis and the signed angle or travel that opens them.",
                 "new_slots": {k: {kk: vv for kk, vv in v.items()} for k, v in NEW_SLOTS.items()},
                 "instances": built["inst"]}
    with open(os.path.join(export_dir, "placement.json"), "w", encoding="utf-8") as fh:
        json.dump(placement, fh, indent=2)
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as fh:
        json.dump({"models": metrics, "info": built["info"]}, fh, indent=2, default=str)
    # place every instance for review (a model used twice gets a linked duplicate)
    used = set()
    for inst in built["inst"]:
        obj = objs[inst["model"]]
        if inst["model"] in used:
            obj = obj.copy()
            coll.objects.link(obj)
        used.add(inst["model"])
        place(obj, inst)
    bpy.context.view_layer.update()
    if not no_check:
        mine = [objs[n] for n in objs if any(k in n for k in ("_Shell", "_Int_", "_Roof"))]
        allo = [o for o in coll.objects if o.type == "MESH"]
        res = CHK.run(allo, mine, built["plan"], data)
        res["glass_left"] = glass_left(mine)
        res["slots"] = slot_audit(built["models"], objs, built["plan"])
        log(f"slots: {json.dumps(res['slots']['int'])}; shells seen from inside: "
            f"{json.dumps(res['slots']['shell_inside'])}; on exterior slots: {len(res['slots']['exterior_slot_faces'])}")
        res["glass_children"] = {o.parent.name: o.name for o in coll.objects if o.parent is not None}
        log(f"glass left in shells/interiors at the breakable openings: {res['glass_left']}")
        with open(os.path.join(out_dir, "check.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
        log(f"check: walls max {res['walls']['max_dev_mm']} mm, {len(res['walls']['problems'])} problems; "
            f"leaks {res['leaks']['escaped']} of {res['leaks']['rays']} rays; overlaps "
            f"{sum(o['count'] for o in res['overlaps'])} faces in {len(res['overlaps'])} pairs")
    if no_render:
        log("done (no render)")
        return
    rcoll = bpy.data.collections.new("Review")
    scene.collection.children.link(rcoll)
    s = K.new_model("REVIEW_Set", kind="architecture")
    RV.ground(s, data)
    RV.neighbours(s, data)
    RV.yard(s, data)
    ensure_slots(mats, [s])
    K.realize(s, rcoll, mats)
    R.setup_cycles(scene, samples=samples, res=(1280, 720))
    lamps = [(pid, lamp_world(pos, yaw, loc)) for pid, pos, yaw, loc in built["lamps"]]
    int_done = []
    for key in ("day", "night"):
        if only and key != only:
            continue
        RV.lights(scene, key, data, lamps)
        MAT.set_l1_emission(mats, key, scale=0.3 if key == "day" else 1.0)     # the assembly's 0.9 and 3.0
        if not no_int:
            RI.lights(scene, key, built["plan"])
            int_done += RI.render_views(scene, key, out_dir, log, only=views)
            for o in [o for o in scene.objects if o.type == "LIGHT" and o.name.startswith("Fill_")]:
                bpy.data.objects.remove(o, do_unlink=True)
        if no_ext:
            continue
        p = os.path.join(out_dir, f"concept_crop_{key}.png")
        RV.render_crop(scene, data["camera"], CROP, p, log)
        RV.side_by_side(p, REF_CROP, os.path.join(out_dir, f"sbs_concept_{key}.jpg"))
        for name, (eye, tgt) in EYES.items():
            if key == "night" and name not in NIGHT_EYES:
                continue
            R.camera(scene, "EyeCam", (eye[0], eye[2], eye[1]), (tgt[0], tgt[2], tgt[1]), fov=R.PLAYER_FOV)
            scene.render.resolution_x, scene.render.resolution_y = 1280, 720
            R.render(scene, os.path.join(out_dir, f"{name}_{key}.png"), log)
    if int_done:
        RI.contact_sheets(int_done, out_dir)
    if "--final" in argv:                                  # the delivery pictures (l1-ref/show, JPEG <= 1600 px)
        import shutil
        show = os.path.normpath(os.path.join(REPO, "..", "..", "dry-run", "Builds", "l1-ref", "show"))
        pairs = dict(RI.FINAL)
        pairs["shell_outside_sbs_concept.jpg"] = "sbs_concept_day"
        for dst, src in pairs.items():
            p = os.path.join(out_dir, src + ".jpg")
            if os.path.exists(p):
                shutil.copyfile(p, os.path.join(show, dst))
                log(f"final: {dst} <- {src}.jpg")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, BATCH + ".blend"))
    log("done")


if __name__ == "__main__":
    main()
