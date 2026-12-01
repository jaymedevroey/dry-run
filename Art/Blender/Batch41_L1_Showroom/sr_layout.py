"""Batch 41 layout: every instance of the showroom fit-out in level coordinates (x east, y up, z north; yaw about +y,
clockwise seen from above), the suggested lights, and what stays on at night. Positions follow
docs/level/L1_block.json (jeweller.furniture, floors.ground, loot) and LEVEL_L1 4.3; see the notes per group."""

B01 = ("Batch01_ShowroomFitout", "Art/Export/Batch01_ShowroomFitout/")
B04 = ("Batch04_SecurityFittings", "Art/Export/Batch04_SecurityFittings/")
B05 = ("Batch05_SafeLoot", "Art/Export/Batch05_SafeLoot/")
P = "SM_L1_Showroom_"
FRONT_YAW = 239.5        # faces the room from the canted door face (normal bearing 59.5)
ROOM = "Showroom"

# Showroom furniture of the JSON -> the instance that fills it
JSON_FIT = {"Display Island": P + "Case_Island", "Sales Counter": P + "Counter_Sales", "Wall Case": P + "Case_Wall",
            "Tower Case": P + "Case_Tall", "Watch Case": P + "Case_Tall", "Consultation Desk": P + "Desk_Consultation"}

# The north wall run (walk of 01-12), one system (sr_models MODULE): from the canal display's room edge eastward the
# consultation desk (one module), a tall case (half), the wall case (two modules) with the wall cabinet over it, a tall
# case (half). All 0.6 m deep on one front line (z 5.3); the run ends at x 3.6, clear of both loops' 1.38 m body.
RUN_Z = 5.6
DESK_X = (-0.8, 0.3)
TALL_W_X = (0.3, 0.85)
WALL_X = (0.85, 3.05)
TALL_E_X = (3.05, 3.6)


def mid(r):
    return round((r[0] + r[1]) / 2, 4)


def _i(model, pos, yaw=0.0, solid=False, ident=None, reuse=None, scale=1.0, **kw):
    d = {"model": model, "id": ident or ROOM, "room": ROOM, "position": [round(v, 4) for v in pos], "yaw": yaw,
         "scale": scale, "solid": solid}
    if reuse:
        d["batch"] = reuse[0]
        d["fbx"] = reuse[1] + model + ".fbx"
    d.update(kw)
    return d


def furniture():
    out = [
        _i(P + "Case_Island", (3.5, 0, 3.0), 0, True, "Display Island", json="jeweller.furniture 'Display Island'"),
        _i(P + "Case_Wall", (mid(WALL_X), 0, RUN_Z), 0, True, "Wall Case", json="jeweller.furniture 'Wall Case'"),
        _i(P + "Case_WallUpper", (mid(WALL_X), 1.35, 5.9), 0, False, "Wall Case",
           note="wall-hung over the Wall Case: the same 2.2 m and module joint, 1.35 to the 2.1 m top line; pivot on "
                "the wall face"),
        _i(P + "Case_Tall", (mid(TALL_W_X), 0, RUN_Z), 0, True, "Tower Case", json="jeweller.furniture 'Tower Case'",
           note="the run's west tall case: busts and earrings"),
        _i(P + "Case_Tall", (mid(TALL_E_X), 0, RUN_Z), 0, True, "Watch Case", json="jeweller.furniture 'Watch Case'",
           note="the run's east tall case: watches"),
        _i(P + "Desk_Consultation", (mid(DESK_X), 0, RUN_Z), 0, True, "Consultation Desk",
           json="jeweller.furniture 'Consultation Desk'",
           note="fitted at the west end of the run, out of both doors' walking lines; no hiding spot (GDD 13.7)"),
        _i(P + "Counter_Sales", (6.5, 0, 3.1), 0, True, "Sales Counter", json="jeweller.furniture 'Sales Counter'"),
        _i(P + "O12_Display", (-1.0, 0, 4.55), 0, True, "O12",
           json="jeweller.floors.ground.windows 'Canal window' display", note="open back: reached from the showroom"),
        _i("SM_Prop_Chair_Consultation_A", (0.06, 0, 5.24), 0, True, "Customer Chair", B01,
           note="tucked under the consultation desk, in its knee hole (x -0.4..0.28)"),
        _i("SM_Case_Window_Door_A", (4.45, 0.9, 0.98), 0, False, "Showcase", B01,
           json="jeweller.security.showcase", note="access door on the showroom face of Batch29's O03 display back "
           "(face at z 0.96); hinge at x 4.45, leaf to -x; card level 1"),
        _i("SM_Prop_WatchStand_A", (3.4, 0.9, 0.5), 0, False, "Display watch stand", B05,
           note="the cuff the display watch sits on; stays when the watch is taken"),
        _i("SM_Loot_Watch_Display_A", (3.4, 0.9, 0.5), 0, False, "Display watch", B05, loot="Display watch",
           note="JSON loot pos (3.4, 0.94, 0.5) is the watch's centre; the model's pivot is the bed (0.9)"),
    ]
    return out


def dressing():
    cs = (6.5, 0, 3.1)
    out = [
        _i(P + "Till", (6.58, 0.95, 2.25), 270, False, "Sales Counter", note="faces the staff (east)"),
        _i(P + "SalesCounter_Dressing", cs, 0, False, "Sales Counter",
           note="authored in the counter's frame: same pivot and yaw as the counter",
           printed_text=["counter sign: REPAIRS", "ledger: ruled lines"]),
        _i(P + "StepStool", (6.55, 0.118, 2.86), 90, False, "Sales Counter", note="in the counter's north staff bay"),
        _i(P + "WasteBin", (6.55, 0.118, 2.3), 0, False, "Sales Counter", note="in the counter's south staff bay"),
        _i(P + "WallClock", (7.15, 2.45, 5.9), 0, False, note="north wall over the staff door"),
        _i(P + "Mirror", (5.75, 1.15, 0.1), 180, False, note="south pier between the shop window and the side door"),
        _i(P + "Radiator", (5.75, 0, 0.1), 180, False, note="under the mirror; 0.1 m deep, outside the loop body"),
        # walk 2: the pair hung at x 3.88 and 4.32, the first half behind the watch case (x 3.6) seen from the room;
        # now clear of it from the island and the wall run's eye, side by side on the free wall east of the run
        _i(P + "Certificate", (4.25, 1.55, 5.9), 0, False, printed_text=["CERTIFICATE", "Canal Street Guild of Goldsmiths, member"]),
        _i(P + "Certificate", (4.7, 1.55, 5.9), 0, False, printed_text=["CERTIFICATE", "Diploma in Watch Repair, A. Hale"]),
        _i(P + "Certificate", (-0.6, 1.3, 5.9), 0, False, printed_text=["CERTIFICATE", "Registered Valuer"]),
        _i(P + "Sign_Hanging", (6.5, 3.0, 3.1), 90, False, printed_text=["WATCH REPAIRS - VALUATIONS (both faces)"],
           note="bottom at 2.05 m, over the counter only"),
        _i(P + "DoorMat", (-0.05, 0, 1.07), FRONT_YAW, False, "Front Door"),
        _i(P + "DoorMat", (-0.8, 0, 2.9), 270, False, "Canal Door"),
        _i(P + "DoorMat", (7.15, 0, 0.5), 180, False, "Side Door"),
        _i(P + "Plant", (7.95, 0, 0.35), 0, True, note="south-east corner, outside the side door's swing and the loop"),
        _i(P + "OverDoorHeater", (-0.394, 2.75, 0.866), FRONT_YAW, False, "Front Door",
           note="on the canted wall over the transom (head 2.7)"),
        _i(P + "BrollyStand", (-0.78, 0, 1.77), 0, True, "Front Door", note="against the canted wall north of the door"),
        _i(P + "Pendant", (-0.17, 3.0, 5.55), 0, False, "Consultation Desk"),
        _i(P + "O03_BackFacing", (2.44, 0, 0.96), 0, False, "O03",
           note="fixed to the showroom face of Batch29's display back (z 0.96), west of the showcase door; 34 mm "
                "deep at most, the island loop's body starts at z 1.01",
           printed_text=["FINE JEWELLERY & WATCHES (gilt, geometry)"]),
    ]
    return out


DOWNLIGHTS = [(1.4, 5.1), (2.5, 5.1), (4.1, 5.0), (2.7, 3.0), (4.3, 3.0), (6.5, 2.6), (6.5, 3.7), (1.3, 1.9),
              (5.3, 1.3), (7.5, 1.2), (7.5, 4.9), (5.3, 4.6), (0.2, 2.1), (0.4, 3.9), (0.8, 5.1)]
O12_DOWN = [(-0.95, 4.0), (-0.95, 5.1)]
SECURITY = (3.5, 3.0)


def fittings():
    out = []
    for k, (x, z) in enumerate(DOWNLIGHTS):
        out.append(_i("SM_Fit_Downlight_A", (x, 3.0, z), 0, False, f"Downlight {k + 1}", B04))
    for k, (x, z) in enumerate(O12_DOWN):
        out.append(_i("SM_Fit_Downlight_A", (x, 3.0, z), 0, False, f"O12 Downlight {k + 1}", B04, night=True))
    out.append(_i("SM_Fit_Downlight_Security_A", (SECURITY[0], 3.0, SECURITY[1]), 0, False, "Security Downlight", B04,
                  night=True))
    return out


def lights():
    L = []

    def spot(name, pos, colour, intensity, rng, angle, day, night, fitting, inner=None):
        L.append({"name": name, "type": "spot", "position": list(pos), "rotation_euler_unity": [90, 0, 0],
                  "colour": colour, "intensity": intensity, "range": rng, "spot_angle": angle,
                  "inner_spot_angle": inner or round(angle * 0.66), "day": day, "night": night, "fitting": fitting})

    def point(name, pos, colour, intensity, rng, day, night, fitting):
        L.append({"name": name, "type": "point", "position": list(pos), "colour": colour, "intensity": intensity,
                  "range": rng, "day": day, "night": night, "fitting": fitting})

    for k, (x, z) in enumerate(DOWNLIGHTS):
        spot(f"Showroom Downlight {k + 1}", (x, 2.97, z), "#FFF1DC", 3.0, 4.5, 60, True, False, f"Downlight {k + 1}", 40)
    for k, (x, z) in enumerate(O12_DOWN):
        spot(f"O12 Display Downlight {k + 1}", (x, 2.97, z), "#FFE6C2", 2.5, 3.5, 45, True, True, f"O12 Downlight {k + 1}")
    spot("Security Downlight", (SECURITY[0], 2.96, SECURITY[1]), "#FFE6C2", 8.0, 6.0, 50, True, True,
         "Security Downlight")
    for name, pts, fit in (("Island Case", [(3.0, 0.8, 3.0), (4.0, 0.8, 3.0)], "Display Island"),
                           ("Wall Case", [(1.4, 0.8, 5.6), (2.5, 0.8, 5.6)], "Wall Case"),
                           ("Upper Wall Case", [(1.4, 1.9, 5.75), (2.5, 1.9, 5.75)], "Wall Case"),
                           ("Watch Case", [(mid(TALL_E_X), 1.55, 5.6)], "Watch Case"),
                           ("Sales Counter Case", [(6.5, 0.8, 3.65)], "Sales Counter"),
                           ("Tower Case", [(mid(TALL_W_X), 1.55, 5.6)], "Tower Case")):
        for k, p in enumerate(pts):
            point(f"{name} LED {k + 1}", p, "#FFF6E8", 0.6, 0.8, True, False, fit)
    for k, z in enumerate((3.95, 4.55, 5.15)):
        point(f"O12 Display LED {k + 1}", (-1.12, 0.75, z), "#FFF6E8", 0.6, 0.9, True, True, "O12")
    point("Consultation Pendant", (-0.17, 1.55, 5.55), "#FFE9C8", 1.5, 2.5, True, False, "Consultation Desk")
    return L


NIGHT = {
    "rule": "By night the shop is closed: only the window displays and the security downlight stay on; every other "
            "light and emitter in this file is day-only (switched by the mains practical with the day lights).",
    "on_at_night": ["Security Downlight (SM_Fit_Downlight_Security_A over the island)",
                    "O12 Display LED 1..3 (the Emit_Diffuser strip of SM_L1_Showroom_O12_Display)",
                    "O12 Display Downlight 1..2",
                    "O03 window display: Batch29 SM_L1_Jeweller_O03_WindowDisplay and its 14 spots (Batch29 placement)"],
    "day_only": ["Showroom Downlight 1..15", "case LEDs (island, wall, upper wall, watch, sales counter, tower)",
                 "Consultation Pendant", "Till customer display (Emit_Red standby: may stay lit, it is a standby LED)"],
}

REFERENCES = [
    {"model": "SM_L1_Jeweller_O03_WindowDisplay", "batch": "Batch29_L1_Jeweller",
     "fbx": "Art/Export/Batch29_L1_Jeweller/SM_L1_Jeweller_O03_WindowDisplay.fbx", "position": [0, 0, 0], "yaw": 0,
     "placed_by": "Batch29_L1_Jeweller/placement.json (do not place twice)",
     "note": "reused as the O03 closed-back display: stocked (busts, ring cones, trays, watch pillows, earrings) and "
             "lit by Batch29; this batch adds the showcase door on its showroom face and the loot watch on its bed"}]


def stock():
    """(model, x, y, z, yaw, scale, case)"""
    S = []

    def add(model, x, y, z, yaw=0.0, scale=1.0, case=""):
        S.append((P + "Stock_" + model, x, y, z, yaw, scale, case))

    def tickets(case, y, pts, yaw=0.0):
        for x, z in pts:
            add("PriceTicket", x, y, z, yaw, 1.0, case)

    d = 0.632
    # island (customers south, staff north): three rows per bay, packed as a working jeweller's counter
    rows = [("RingTray", 2.63, 2.66), ("RingTray", 2.965, 2.66), ("RingTray", 3.30, 2.66),
            ("WatchTray", 3.69, 2.66), ("WatchTray", 4.035, 2.66), ("WatchTray", 4.38, 2.66),
            ("ChainPad", 2.58, 2.93), ("ChainPad", 2.84, 2.93), ("ChainPad", 3.10, 2.93), ("ChainPad", 3.36, 2.93),
            ("RingTray", 3.69, 2.93), ("RingTray", 4.035, 2.93), ("RingTray", 4.38, 2.93),
            ("EarringStand", 2.6, 3.26), ("RingBox", 2.8, 3.26), ("RingBox", 2.92, 3.28), ("BangleStand", 3.14, 3.26),
            ("RingCones", 3.39, 3.26), ("PendantBar", 3.65, 3.27), ("RingCones", 3.88, 3.26),
            ("EarringStand", 4.13, 3.27), ("ChainPad", 4.42, 3.25)]
    for m, x, z in rows:
        add(m, x, d, z, 0, 1, "Display Island")
    tickets("Display Island", d, [(2.63, 2.555), (3.30, 2.555), (3.69, 2.555), (4.38, 2.555), (2.84, 2.85),
                                   (4.035, 2.85), (3.14, 3.16), (3.88, 3.17)])
    # wall case (x 0.85..3.05, deck 0.632; customers south): two rows per module
    rows = [("RingTray", 1.07, 5.45), ("RingTray", 1.40, 5.45), ("RingTray", 1.73, 5.45),
            ("WatchTray", 2.17, 5.45), ("WatchTray", 2.50, 5.45), ("WatchTray", 2.83, 5.45),
            ("ChainPad", 1.0, 5.74), ("ChainPad", 1.25, 5.74), ("ChainPad", 1.5, 5.74), ("EarringStand", 1.76, 5.75),
            ("BangleStand", 2.12, 5.75), ("RingCones", 2.38, 5.74), ("PendantBar", 2.62, 5.75),
            ("EarringStand", 2.84, 5.75), ("RingBox", 2.98, 5.74)]
    for m, x, z in rows:
        add(m, x, d, z, 0, 1, "Wall Case")
    tickets("Wall Case", d, [(1.07, 5.355), (1.73, 5.355), (2.17, 5.355), (2.83, 5.355), (1.25, 5.66)])
    # wall cabinet (floor 1.41, shelf 1.728 on the 1.72 line)
    for m, x, y, z, s in (("Bust", 1.15, 1.41, 5.77, 0.45), ("Bust", 1.65, 1.41, 5.77, 0.45),
                          ("EarringStand", 2.25, 1.41, 5.76, 1), ("Bust", 2.75, 1.41, 5.77, 0.45),
                          ("RingBox", 1.1, 1.728, 5.75, 1), ("RingBox", 1.35, 1.728, 5.75, 1),
                          ("PendantBar", 1.7, 1.728, 5.76, 1), ("BangleStand", 2.25, 1.728, 5.76, 1),
                          ("RingCones", 2.75, 1.728, 5.75, 1)):
        add(m, x, y, z, 0, s, "Wall Case (upper)")
    tickets("Wall Case (upper)", 1.728, [(2.0, 5.68), (2.95, 5.68)])
    # tall cases (deck 0.632, shelves 0.958, 1.358, 1.728)
    xw, xe = mid(TALL_W_X), mid(TALL_E_X)
    for m, x, y, z, s in (("RingCones", xw - 0.1, 0.632, 5.5, 1), ("EarringStand", xw + 0.1, 0.632, 5.55, 1),
                          ("Bust", xw, 0.958, 5.62, 0.45), ("Bust", xw, 1.358, 5.62, 0.45),
                          ("PendantBar", xw - 0.08, 1.728, 5.62, 1), ("RingBox", xw + 0.12, 1.728, 5.55, 1)):
        add(m, x, y, z, 0, s, "Tower Case")
    tickets("Tower Case", 0.632, [(xw, 5.38)])
    for m, x, y, z, yw in (("WatchTray", xe, 0.632, 5.45, 0), ("WatchPillow", xe - 0.12, 0.632, 5.7, 0),
                           ("WatchPillow", xe + 0.12, 0.632, 5.7, 0),
                           ("WatchPillow", xe - 0.14, 0.958, 5.55, 0), ("WatchPillow", xe, 0.958, 5.55, 0),
                           ("WatchPillow", xe + 0.14, 0.958, 5.55, 0), ("WatchTray", xe, 1.358, 5.55, 0),
                           ("WatchPillow", xe - 0.1, 1.728, 5.55, 0), ("WatchPillow", xe + 0.1, 1.728, 5.55, 0)):
        add(m, x, y, z, yw, 1, "Watch Case")
    tickets("Watch Case", 0.632, [(xe - 0.1, 5.36), (xe + 0.1, 5.36)])
    # sales counter showcase (north section, customers west)
    for m, x, z in (("RingTray", 6.33, 3.33), ("RingTray", 6.33, 3.65), ("RingTray", 6.33, 3.97),
                    ("ChainPad", 6.53, 3.28), ("ChainPad", 6.53, 3.5), ("ChainPad", 6.53, 3.72),
                    ("ChainPad", 6.53, 3.94), ("RingBox", 6.7, 3.3), ("RingBox", 6.7, 3.55), ("RingBox", 6.7, 3.8),
                    ("RingBox", 6.7, 4.05)):
        add(m, x, d, z, 90, 1, "Sales Counter")
    tickets("Sales Counter", d, [(6.24, 3.33), (6.24, 3.97)], 90)
    # O12 (faces the street, west): busts on the risers, pieces on the blocks, boxes on the bed
    for yc, blocks in ((3.95, ("WatchPillow", "RingCones")), (4.55, ("WatchPillow", "WatchPillow")),
                       (5.15, ("BangleStand", "WatchPillow"))):
        add("Bust", -1.0, 0.9, yc, 90, 0.85, "O12")
        for dz, mname in zip((-0.17, 0.17), blocks):
            add(mname, -0.99, 0.72, yc + dz, 90, 1, "O12")
    for z in (4.25, 4.85):
        add("RingBox", -1.12, 0.6, z, 90, 1, "O12")
        add("ChainPad", -0.88, 0.6, z, 90, 1, "O12")
    for z in (3.7, 5.4):
        add("EarringStand", -0.88, 0.6, z, 90, 1, "O12")
    tickets("O12", 0.6, [(-1.15, 3.78), (-1.15, 4.12), (-1.15, 4.72), (-1.15, 5.32)], 90)
    return S
