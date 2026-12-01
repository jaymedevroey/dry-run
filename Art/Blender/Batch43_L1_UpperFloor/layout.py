"""Batch43 layout: every instance of the first-floor fit-out in level coordinates (x east, y up, z north; yaw about
+y, clockwise seen from above, 0 = the model's front faces north), the reused models of other batches, the lights,
and the routes and door zones the clearance check tests. Positions of gameplay items come from docs/level/L1_block.json
(read at build time, never typed here)."""

import math

F = 3.2                 # first floor level
C = F + 3.0             # ceiling
DESK_X, DESK_Z = 1.975, 1.61     # the office desk's pivot (its front, the knee-hole, faces north)

# reused models: (batch, fbx stem)
REUSE = {
    "SM_Loot_CashBox_A": "Batch05_SafeLoot",
    "SM_Tool_KeyCard_L1": "Batch08_ToolsGear",
    "SM_Fit_Batten_A": "Batch04_SecurityFittings",
    "SM_Fit_ExitSign_A": "Batch04_SecurityFittings",
    "SM_L1_Jeweller_Bulkhead": "Batch29_L1_Jeweller",
}


def canted_inner(t, off=0.1):
    """A point at fraction t along the canted office wall (centre line (0, 0) -> (-1.3, 2.2)), off metres into the
    room, and the yaw that faces into the room."""
    ax, az, bx, bz = 0.0, 0.0, -1.3, 2.2
    L = math.hypot(bx - ax, bz - az)
    nx, nz = (bz - az) / L, -(bx - ax) / L          # (0.861, 0.509): into the room
    x, z = ax + (bx - ax) * t + nx * off, az + (bz - az) * t + nz * off
    return x, z, round(math.degrees(math.atan2(nx, nz)), 2)


def instances(J):
    """J: the parsed L1_block.json. Returns a list of instance dicts."""
    jw = J["jeweller"]
    loot = {l["name"]: l for l in jw["loot"]}
    notes = {n["name"]: n for n in jw["security"]["notes"]}
    cards = {c["name"]: c for c in jw["security"]["key_cards"]}
    checklist = jw["security"]["alarm"]["checklist"]
    hide = {h["name"]: h for h in jw["hiding"]}
    I = []

    def add(model, room, x, y, z, yaw=0.0, **kw):
        d = dict(model=model, room=room, position=[round(x, 4), round(y, 4), round(z, 4)], yaw=yaw, scale=1.0)
        d.update(kw)
        I.append(d)

    # ---------------- office
    # Desk 1.15 m off the window wall (was 0.76 m): room in front of it for the visitor's chair (walk 01-12: the chairs
    # stood at the desk's end and askew). The cash box, the code note and the knee-hole's mouth moved with it (JSON).
    dx, dz = DESK_X, DESK_Z
    add("Office_Desk", "Office", dx, F, dz, 0, id=hide["Office Desk Knee-hole"]["name"],
        hiding=dict(stance="crouch", json_opening=hide["Office Desk Knee-hole"]["opening"]))
    add("Office_DeskKit", "Office", dx, F, dz, 0)
    cb = loot["Cash box"]
    add("SM_Loot_CashBox_A", "Office", *cb["pos"], 0, id="Cash box", loot_value=cb["value"])
    sn = notes["Safe code note"]
    add("Intel_SafeNote", "Office", sn["pos"][0], sn["pos"][1] + 0.0005, sn["pos"][2], 180, id="Safe code note",
        note="lies on the leather inlay (0.5 mm above the JSON's 0.74 m desk top); reads for a person north of the "
             "desk")
    add("Office_DeskLamp", "Office", dx + 0.70, F + 0.7405, dz - 0.22, 0)
    # x: in the knee-hole's west part, so the mouth east of it (JSON opening x 2.5) keeps the NavMesh's 0.7 m body clear
    # of the chair and the east wall. z: its seat front 6 cm off the desk's front and clear of the hook-up's grey-box
    # desk box (8 cm deeper than the model), so the import gives the chair its own collider instead of taking that box.
    add("Office_Chair_Manager", "Office", 1.76, F, dz + 0.83, 180,
        note="behind the desk, at the monitor, pushed in to the desk's edge in the knee-hole's west part; the "
             "knee-hole's mouth (JSON opening x 2.5) stays free east of it")
    add("Office_Chair_Visitor", "Office", 1.9, F, dz - 0.86, 0, note="in front of the desk, facing the manager")
    add("Office_Rug", "Office", 1.55, F, dz + 0.04, 0)
    add("Office_FilingCabinet", "Office", -0.385, F, 5.59, 180)
    add("Office_FilingCabinet", "Office", 0.085, F, 5.59, 180)
    add("Office_Bookcase", "Office", 1.35, F, 5.725, 180)
    add("Office_CoatStand", "Office", 2.6, F, 5.72, 180)
    add("Office_Sideboard", "Office", -0.975, F, 3.2, 90)
    add("Office_Armchair", "Office", -0.5, F, 4.85, 120)
    add("Office_SideTable", "Office", -0.95, F, 4.12, 0)
    add("Office_Frame_Photo", "Office", 2.9, F + 1.55, 2.55, 270)
    add("Office_Frame_Canal", "Office", 2.9, F + 1.6, 3.15, 270)
    add("Office_WallClock", "Office", 2.9, F + 2.15, 3.75, 270)
    add("Office_Frame_Certificate", "Office", -1.2, F + 1.55, 4.15, 90)
    add("Radiator", "Office", 1.725, F, 0.1, 0, note="under O06")
    x, z, yaw = canted_inner(0.44)
    add("Radiator", "Office", x, F, z, yaw, note="under O05 on the canted wall")
    add("Pendant", "Office", 1.3, C, 2.4, 0, light_key="pendant")
    add("Pendant", "Office", -0.2, C, 4.2, 0, light_key="pendant")
    add("Socket_Double", "Office", 2.9, F + 0.3, dz + 0.03, 270, note="desk cables")
    add("Socket_Double", "Office", -1.2, F + 0.3, 4.3, 90)
    add("Office_WasteBin", "Office", 2.62, F, 0.5, 0, note="in the corner in front of the desk, clear of the knee-hole")
    add("Office_Plant", "Office", -0.9, F, 5.62, 0)
    add("Office_Frame_Photo", "Office", -0.15, F + 1.75, 5.9, 180, note="over the filing cabinets")

    # ---------------- workshop
    bx_, bz_ = 4.2, 0.425
    add("Workshop_Bench", "Workshop", bx_, F, bz_, 0)
    add("Workshop_BenchKit", "Workshop", bx_, F, bz_, 0)
    add("Workshop_BenchLamp", "Workshop", bx_ + 0.72, F + 0.9, bz_ - 0.31, 0)
    add("Workshop_FlexShaftStand", "Workshop", 5.15, F, 0.40, 0)
    add("Workshop_Stool", "Workshop", 4.2, F, 1.05, 0)
    add("Workshop_PartsDrawers", "Workshop", 3.325, F, 1.35, 90)
    add("Workshop_PolishingUnit", "Workshop", 3.325, F, 2.45, 90)
    add("Workshop_SideBench", "Workshop", 5.675, F, 0.9, 270)
    add("Workshop_EnvelopeBoard", "Workshop", 5.9, F + 1.5, 0.95, 270)
    add("Workshop_Bin", "Workshop", 3.3, F, 0.75, 0)
    add("Office_WallClock", "Workshop", 3.65, F + 2.2, 3.5, 180, note="over the bench room door, inside")
    add("SM_Fit_Batten_A", "Workshop", 4.5, C, 1.8, 0, light_key="batten")
    add("Socket_Double", "Workshop", 5.15, F + 0.3, 0.1, 0)
    add("Socket_Double", "Workshop", 5.9, F + 1.05, 0.5, 270)
    add("Socket_Double", "Workshop", 3.1, F + 0.3, 2.95, 90)

    # ---------------- upper hall
    add("Hall_Runner", "Upper Hall", 4.5, F, 5.15, 0)
    add("Hall_Runner", "Upper Hall", 6.55, F, 7.65, 90)
    add("Radiator", "Upper Hall", 5.9, F, 5.0, 270)
    add("Hall_FirstAid", "Upper Hall", 7.9, F + 1.45, 9.3, 180)
    add("Hall_Extinguisher", "Upper Hall", 8.3, F, 8.2, 270)
    add("Hall_Cupboard", "Upper Hall", 4.25, F, 9.075, 180)
    add("Hall_Printer", "Upper Hall", 5.6, F, 9.075, 180)
    add("Office_Frame_Canal", "Upper Hall", 3.7, F + 1.6, 7.6, 90, note="a print on the hall's west wall")
    add("Office_Frame_Photo", "Upper Hall", 5.9, F + 1.6, 4.0, 270, note="over the radiator end, arm east wall")
    add("Socket_Double", "Upper Hall", 5.95, F + 0.3, 9.3, 180)
    add("Pendant", "Upper Hall", 4.5, C, 5.0, 0, light_key="pendant")
    add("Pendant", "Upper Hall", 6.3, C, 7.7, 0, light_key="pendant")
    add("SM_Fit_ExitSign_A", "Upper Hall", 8.3, C - 0.675, 6.75, 270, light_key="exit", note="over the Upper Stair Door")

    # ---------------- stairwell (walls only: the stair is the shell package's)
    add("SM_L1_Jeweller_Bulkhead", "Stairwell", 8.85, F + 2.35, 6.17, 0, light_key="bulkhead",
        note="maintained night light on the south wall west of O10 (the dim glow in O10)")
    add("SM_Fit_ExitSign_A", "Stairwell", 10.7, C - 0.675, 6.75, 270, light_key="exit",
        note="over the Staff Room Door, stair side")

    # ---------------- staff room
    add("Staff_Counter", "Staff Room", 12.49, F, 6.85, 270)
    add("Staff_WallCupboard", "Staff Room", 12.55, F + 1.45, 6.85, 270)
    add("Staff_Microwave", "Staff Room", 12.505, F + 0.916, 6.345, 270)
    add("Staff_Kettle", "Staff Room", 12.49, F + 0.916, 7.12, 270)
    kc = cards["Key card L1"] if "Key card L1" in cards else cards["Key Card L1"]
    add("SM_Tool_KeyCard_L1", "Staff Room", *kc["pos"], 0, id=kc["name"])
    add("Staff_Table", "Staff Room", 11.15, F, 8.55, 90)
    add("Staff_Chair", "Staff Room", 11.15, F, 7.95, 0)
    add("Staff_Chair", "Staff Room", 11.15, F, 9.08, 180)
    add("Staff_Lockers", "Staff Room", 12.165, F, 9.01, 180, id=hide["Staff Locker"]["name"],
        hiding=dict(stance="stand", json_opening=hide["Staff Locker"]["opening"], door="Door_07"))
    add("Staff_NoticeBoard", "Staff Room", 12.7, F + 1.15, 8.1, 270)
    ro = notes["Rota"]
    add("Intel_Rota", "Staff Room", *ro["pos"], 270, id="Rota")
    add("Intel_Checklist", "Staff Room", *checklist["pos"], 270, id="Closing Checklist")
    add("Staff_CoatHooks", "Staff Room", 11.25, F, 9.3, 180)
    add("Staff_PedalBin", "Staff Room", 11.06, F, 8.55, 90)
    add("SM_Fit_Batten_A", "Staff Room", 11.8, C, 7.7, 0, light_key="batten")
    add("SM_Fit_ExitSign_A", "Staff Room", 11.7, C - 0.675, 6.1, 0, light_key="exit", note="over the Fire Exit")
    add("Socket_Double", "Staff Room", 12.7, F + 1.12, 6.55, 270)
    add("Socket_Double", "Staff Room", 12.7, F + 1.12, 7.35, 270)
    return I


# Lights of the reused fittings (local Unity offsets from the instance) and of the pendant (from the rig)
REUSED_LIGHTS = {
    "batten": dict(local=(0.0, -0.06, 0.0), type="point", colour="#F4F7FF", intensity_lm=2400, range=5.0, night=False,
                   why="fluorescent batten, switched off at closing"),
    "exit": dict(local=(0.0, 0.05, 0.05), type="point", colour="#3DDC84", intensity_lm=4, range=1.5, night=True,
                 why="maintained exit sign, always lit"),
    "bulkhead": dict(local=(0.0, -0.12, 0.0), type="point", colour="#FFE6C2", intensity_lm=60, range=3.0,
                     night=True, why="maintained night light on the landing (the guard's route): the dim light in O10"),
}

# Routes the clearance check sweeps (level x, z polylines; the end points are where a person stands)
ROUTES = [
    ("Office: door to the guard's office stop", [(3.0, 4.85), (1.3, 3.0)]),
    ("Office: guard stop to the knee-hole's mouth", [(1.3, 3.0), (2.5, 2.9)]),
    ("Office: door to the bookcase and filing cabinets", [(3.0, 4.85), (1.2, 4.85), (0.0, 4.6)]),
    ("Workshop: door to the jeweller's place", [(4.75, 3.6), (4.65, 1.5)]),
    ("Upper Hall: stair door, guard round, office door", [(8.4, 6.75), (6.0, 7.7), (4.5, 4.8), (3.0, 4.85)]),
    ("Upper Hall: guard round north", [(4.5, 4.8), (4.5, 8.2), (8.4, 6.75)]),
    ("Upper Hall: workshop door", [(4.5, 4.8), (4.75, 3.6)]),
    ("Stairwell landing: stair door to staff room door", [(8.4, 6.75), (10.8, 6.75)]),
    ("Staff Room: door to the fire exit", [(10.8, 6.75), (11.7, 6.0)]),
    ("Staff Room: door to the counter, board and locker", [(10.8, 6.75), (11.75, 7.2), (11.85, 8.45)]),
]
