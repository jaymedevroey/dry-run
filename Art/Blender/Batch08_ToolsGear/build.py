"""Batch 08, tools and gear (L1): everything the player carries and uses in the tutorial heist, as hero props.

    blender.exe --background --factory-startup --python Art/Blender/Batch08_ToolsGear/build.py -- --round 1
    options: --no-render (geometry, FBX, metrics, FBX round trip), --only <model>, --sets-only, --studio-only
    round 3 (the fixes after the round 2 review, no reviewer round):
        ... -- --round 3 --out round3_fixes --fixes          the fix views, layout, contact sheet, two in-use shots
        add --only <model> for one model's fix views

Models (GDD 8 and the code's ToolCatalog / Inventory / KeyCard / Pickpocket / Loot): lock pick set, crowbar, magnetic
safe drill and its bit case, circle glass cutter, key cards level 1 and 2, loot bag (folded, open, full), torch. No
gloves: neither the GDD nor the code gives the player any. No safe-code object: the code is knowledge (Inventory.
KnowsSafeCode); its note is batch 05 / ArtPass paper.

Real references (sources in each model's `reference` in metrics.json; 3 % rule on every sourced figure):
    lock pick         0.025 in (0.635 mm) pick steel; tension tools 0.033 x 0.100 in (LAB, Falle-Safe; M. Blaze)
    crowbar           600 mm, 16 mm hex, 1.12 kg (KRT465002 class hex wrecking bar)
    drill             magnet base 195 x 70 mm, stroke 135 mm, 9,000 N, 18 V (FEIN AJMU 137 PMQW data sheet);
                      8 mm bit 117 / 75 mm (DIN 338)
    bit case          6, 10, 13 mm bits 93, 133, 151 mm (DIN 338)
    glass cutter      65 to 300 mm circles, 2 to 8 mm glass, six-wheel carbide turret (Silverline 101228 data)
    key cards         85.60 x 53.98 x 0.76 mm, r 3.18 mm (ISO/IEC 7810 ID-1)
    bag               711 x 406 x 406 mm, 95 L (The North Face Base Camp Duffel L page)
    torch             134 mm, head 25.4 mm, tube 22.8 mm (Fenix PD35 V3.0 data)
No maker marks or logos are modelled; the makers are named here only as dimension sources.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import common as C                       # noqa: E402
from common import REPO, X, geo, S       # noqa: E402
from drylib import level_l1 as L1        # noqa: E402
from drylib import materials as MAT      # noqa: E402
from drylib import render as R           # noqa: E402
from drylib import review as RV          # noqa: E402
import tools_a                           # noqa: E402
import tools_b                           # noqa: E402
import bag as BAG                        # noqa: E402

BATCH = "Batch08_ToolsGear"
EXPOSURE = {"day": 1.42, "night": 3.42}  # the pipeline's fixed exposure (batch 01 round 2)
DETAIL_FOV = 28.0
U = geo.blender_to_unity


def r4(v):
    return [round(float(x), 4) for x in v]


def build_tools():
    return [tools_a.lock_pick_set(), tools_a.crowbar(), tools_b.drill(), tools_b.drill_bits(), tools_b.glass_cutter(),
            tools_a.key_card_l1(), tools_a.key_card_l2(), BAG.bag("folded"), BAG.bag("open"), BAG.bag("full"),
            tools_a.torch()]


# ---------------------------------------------------------------- poses

def pose(t, state):
    C.reset(t)
    if t.tag == "LockPick":
        if state in ("open", "use"):
            C.move(t.lid, axis=(0, -1, 0), deg=180)
        else:
            C.move(t.slider, translate=t.slider_closed, axis=(0, 0, 1), deg=180)
    elif t.tag == "Bits" and state in ("open", "use"):
        C.move(t.get("Case_Lid"), axis=(-1, 0, 0), deg=110)
    elif t.tag == "Drill" and state in ("fed", "use"):
        C.move(t.get("Carriage"), translate=(0, 0, -0.040))
        C.move(t.get("Chuck"), axis=(0, 0, 1), deg=35)
        C.move(t.get("Magnet_Lever"), axis=(-1, 0, 0), deg=180)
        C.move(t.get("Feed_Handles"), axis=(1, 0, 0), deg=128)
    elif t.tag == "Cutter" and state == "use":
        t.get("Disc").obj.hide_render = False


def place(t, mw):
    t.root.matrix_world = mw
    bpy.context.view_layer.update()


def show(tools, visible):
    for t in tools:
        on = t in visible
        for o in C.descendants(t.root):
            if o.type == "MESH":
                part = next((p for p in t.parts if p.obj is o), None)
                o.hide_render = (not on) or (part is not None and part.hidden and o.hide_render)


def world_point(t, name):
    e = next(e for e in t.empties if e["name"] == name)
    bpy.context.view_layer.update()
    return e["obj"].matrix_world.translation.copy()


def studio_place(t):
    """Rest the tool on the studio floor (its studio rotation, lowest point on z = 0, centred on the origin)."""
    place(t, t.studio.to_4x4())
    mn, mx = C.bounds(C.meshes(t))
    place(t, Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)) @ t.studio.to_4x4())
    return C.bounds(C.meshes(t))


# ---------------------------------------------------------------- studio views

def three_quarter(scene, t, out, log, cove, lights, tag="", az=35.0, el=24.0):
    mn, mx = C.bounds(C.meshes(t))
    centre = (mn + mx) / 2
    radius = max((mx - mn).length / 2, 0.03) * 0.86
    aspect = scene.render.resolution_x / scene.render.resolution_y
    f = Vector((t.front.x, t.front.y, 0))
    if t.studio != Matrix.Identity(3):
        f = t.studio @ Vector(t.front)
        f = Vector((f.x, f.y, 0)) if Vector((f.x, f.y, 0)).length > 1e-3 else Vector((0, -1, 0))
    f.normalize()
    d = RV._yaw(f, az)
    e = math.radians(el)
    dist = R.fit_distance(radius, R.STUDIO_FOV, aspect)
    loc = centre + Vector((d.x * math.cos(e) * dist, d.y * math.cos(e) * dist, math.sin(e) * dist))
    cam = R.camera(scene, "Cam", loc, centre, fov=R.STUDIO_FOV)
    cam.data.clip_start = 0.005
    RV._place_studio(cove, lights, centre, d, radius)
    path = os.path.join(out, f"{t.name}{tag}_34.png")
    entry = {"file": os.path.basename(path), "framing": R.framing(scene, cam, C.meshes(t))}
    entry["stats"] = R.render(scene, path, log)
    return entry


HOLDS = {
    # tag: (grip empty, yaw, pitch, roll, distance, screen offset right/down in degrees, state)
    "LockPick": ("Grip_R_HookShort", -70.0, -8.0, 0.0, 0.42, (8.0, 14.0), "open"),
    "Crowbar": ("Grip_R", -32.0, 12.0, 70.0, 0.48, (12.0, 16.0), "rest"),
    "Drill": ("Grip_L", 155.0, 0.0, 0.0, 0.62, (4.0, 2.0), "rest"),
    "Bits": ("Grip_R", 0.0, 45.0, 0.0, 0.42, (4.0, 18.0), "open"),
    "Cutter": ("Grip_R", 20.0, 0.0, 0.0, 0.50, (6.0, 10.0), "use"),
    "CardL1": ("Grip_R", 10.0, 75.0, 0.0, 0.40, (6.0, 10.0), "rest"),
    "CardL2": ("Grip_R", -10.0, 80.0, 0.0, 0.40, (6.0, 10.0), "rest"),
    "BagFolded": ("Grip_R", 20.0, 30.0, 0.0, 0.50, (6.0, 20.0), "rest"),
    "BagOpen": ("Use_Point", 0.0, 0.0, 0.0, 0.70, (0.0, 40.0), "rest"),
    "BagFull": ("Grip_R", 80.0, 0.0, 0.0, 0.50, (6.0, 24.0), "rest"),
    "Torch": ("Grip_R", -8.0, -6.0, 0.0, 0.50, (12.0, 14.0), "rest"),
}


LOOK_PITCH = -10.0


def hold_point(dist, right, down):
    eye = Vector((0, 0, R.EYE))
    d = Matrix.Rotation(math.radians(LOOK_PITCH - down), 3, "X") @ Matrix.Rotation(math.radians(-right), 3, "Z") @ Vector((0, 1, 0))
    return eye + d * dist


def first_person(scene, t, out, log, cove, lights):
    """Camera at the eye (1.65 m), 75 degree vertical field, looking 10 degrees down; the tool held at its grip about
    0.5 m away, right of and below the view centre (no hands). The pick set is shown as it is used: hook pick in the
    right hand, tension tool in the left, the case put away."""
    grip, yaw, pitch, roll, dist, (right, down), state = HOLDS[t.tag]
    pose(t, state)
    eye = Vector((0, 0, R.EYE))
    look_pitch = LOOK_PITCH
    gp = hold_point(dist, right, down)
    rotm = (Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X") @
            Matrix.Rotation(math.radians(roll), 4, "Y"))
    place(t, rotm)
    g = world_point(t, grip)
    place(t, Matrix.Translation(gp - g) @ rotm)
    hidden = []
    if t.tag == "LockPick":
        pk, bok = t.get("Pick_HookShort"), t.get("Wrench_BOK")
        for p in t.parts:
            if p not in (pk, bok):
                p.obj.hide_render = True
                hidden.append(p)
        # pick held blade-up and pointing forward-left, its profile to the eye; tension tool short leg forward
        rp = Matrix.Rotation(math.radians(-62), 4, "Z") @ Matrix.Rotation(math.radians(14), 4, "X")
        gl = Vector((0, -0.021, 0))
        set_matrix(pk.obj, Matrix.Translation(hold_point(0.36, 7.0, 8.0) - rp.to_3x3() @ gl) @ rp)
        rb = Matrix.Rotation(math.radians(-55), 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "Y")
        set_matrix(bok.obj, Matrix.Translation(hold_point(0.36, -6.0, 12.0) - rb.to_3x3() @ Vector((0, 0, -0.045))) @ rb)
    target = eye + Vector((0, math.cos(math.radians(look_pitch)), math.sin(math.radians(look_pitch))))
    cam = R.camera(scene, "Cam", eye, target, fov=R.PLAYER_FOV)
    cam.data.clip_start = 0.01
    RV._place_studio(cove, lights, gp, Vector((0, -1, 0)), 0.6)
    cove.location.z = 0.0
    path = os.path.join(out, f"{t.name}_fp.png")
    entry = {"file": os.path.basename(path), "grip": grip, "grip_distance_m": round((gp - eye).length, 3),
             "camera": r4(eye), "framing": R.framing(scene, cam, C.meshes(t))}
    entry["stats"] = R.render(scene, path, log)
    for p in hidden:
        p.obj.hide_render = False
    return entry


VM_FOV = 52.0           # viewmodel camera: vertical field of view (design ticket: about 50 to 55 degrees)
VM_DIST = 0.32          # viewmodel hold distance, eye to grip (design ticket: about 0.30 to 0.35 m)


def viewmodel(scene, t, out, log, cove, lights):
    """As a viewmodel camera would hold the tool: grip 0.32 m from the eye, 52 degree vertical field, the same hold
    as the true-size first-person view (no hands)."""
    grip, yaw, pitch, roll, dist, (right, down), state = HOLDS[t.tag]
    pose(t, state)
    eye = Vector((0, 0, R.EYE))
    k = VM_DIST / dist
    gp = hold_point(VM_DIST, right * 0.8, down * 0.8)
    rotm = (Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X") @
            Matrix.Rotation(math.radians(roll), 4, "Y"))
    place(t, rotm)
    g = world_point(t, grip)
    place(t, Matrix.Translation(gp - g) @ rotm)
    hidden = []
    if t.tag == "LockPick":
        pk, bok = t.get("Pick_HookShort"), t.get("Wrench_BOK")
        for p in t.parts:
            if p not in (pk, bok):
                p.obj.hide_render = True
                hidden.append(p)
        rp = Matrix.Rotation(math.radians(-62), 4, "Z") @ Matrix.Rotation(math.radians(14), 4, "X")
        set_matrix(pk.obj, Matrix.Translation(hold_point(0.26, 7.0, 8.0) - rp.to_3x3() @ Vector((0, -0.021, 0))) @ rp)
        rb = Matrix.Rotation(math.radians(-55), 4, "Z") @ Matrix.Rotation(math.radians(-10), 4, "Y")
        set_matrix(bok.obj, Matrix.Translation(hold_point(0.26, -6.0, 12.0) - rb.to_3x3() @ Vector((0, 0, -0.045))) @ rb)
    target = eye + Vector((0, math.cos(math.radians(LOOK_PITCH)), math.sin(math.radians(LOOK_PITCH))))
    cam = R.camera(scene, "Cam", eye, target, fov=VM_FOV)
    cam.data.clip_start = 0.01
    RV._place_studio(cove, lights, gp, Vector((0, -1, 0)), 0.6)
    cove.location.z = 0.0
    path = os.path.join(out, f"{t.name}_vm.png")
    entry = {"file": os.path.basename(path), "grip": grip, "grip_distance_m": round((gp - eye).length, 3),
             "fov_v_deg": VM_FOV, "camera": r4(eye), "framing": R.framing(scene, cam, C.meshes(t))}
    entry["stats"] = R.render(scene, path, log)
    for p in hidden:
        p.obj.hide_render = False
    return entry


DETAIL = {
    # tag: (empty, state, view direction from the point (tool frame after the studio pose), extra name)
    "LockPick": ("Use_Point_HookShort", "open", (0.6, 0.5, 0.8), ""),
    "Crowbar": ("Use_Point", "rest", (0.55, 0.45, 0.70), ""),
    "Drill": ("Use_Point", "rest", (0.8, 0.7, -0.15), ""),
    "Bits": ("Use_Point", "open", (0.2, -0.8, 0.7), ""),
    "Cutter": ("Use_Point", "rest", (0.7, -0.4, 0.45), ""),
    "CardL1": ("Use_Point", "rest", (0.1, -0.35, 1.0), ""),
    "CardL2": ("Use_Point", "rest", (0.1, -0.35, 1.0), ""),
    "BagFolded": ("Grip_R", "rest", (0.5, -0.6, 0.7), ""),
    "BagOpen": ("Use_Point", "rest", (0.2, -0.5, 0.8), ""),
    "BagFull": ("Grip_R", "rest", (0.5, -0.6, 0.6), ""),
    "Torch": ("Use_Point", "rest", (0.4, 0.8, 0.35), ""),
}


def detail(scene, t, out, log, cove, lights, name=None, empty=None, direction=None, dist=0.30, lift=None,
           at_tool=None, state=None):
    """at_tool (round 3): aim at a point given in tool coordinates instead of an empty; state: another pose."""
    emp, state0, dvec, _ = DETAIL[t.tag]
    emp = empty or emp
    dvec = Vector(direction or dvec).normalized()
    pose(t, state or state0)
    studio_place(t)
    if at_tool is not None:
        p = t.root.matrix_world @ Vector(at_tool)
        emp = "tool point " + str([round(c, 4) for c in at_tool])
    else:
        p = world_point(t, emp)
    if lift is not None:
        p = p + Vector((0, 0, lift))
    elif t.tag == "Drill" and at_tool is None:
        p = p + Vector((0, 0, 0.050))
    loc = p + dvec * dist
    cam = R.camera(scene, "Cam", loc, p, fov=DETAIL_FOV)
    cam.data.clip_start = 0.005
    RV._place_studio(cove, lights, p, Vector((dvec.x, dvec.y, 0)).normalized() if Vector((dvec.x, dvec.y, 0)).length > 0.1 else Vector((0, -1, 0)), 0.15)
    path = os.path.join(out, f"{name or t.name + '_detail'}.png")
    entry = {"file": os.path.basename(path), "point": emp, "distance_m": dist, "fov_v_deg": DETAIL_FOV}
    entry["stats"] = R.render(scene, path, log)
    return entry


# ---------------------------------------------------------------- round 3: the fix views

FIX_TAGS = ("Crowbar", "LockPick", "Cutter", "Drill", "Bits", "CardL1", "Torch")
FIX_USE = ["use_crowbar_office_door", "use_lockpick_back_door"]


def fix_views(scene, t, tools, out, log, cove, lights):
    """The views the round 2 review asks to see again, per model (the names of round 2 where the view existed)."""
    show(tools, [t])
    v = {}

    def tq(tag, state, lift=0.0, **kw):
        pose(t, state)
        studio_place(t)
        if lift:
            place(t, Matrix.Translation((0, 0, lift)) @ t.root.matrix_world)
        v["three_quarter" + tag] = three_quarter(scene, t, out, log, cove, lights, tag, **kw)
        place(t, Matrix.Identity(4))

    def dt(key, **kw):
        v[key] = detail(scene, t, out, log, cove, lights, name=f"{t.name}_{key}", **kw)

    if t.tag == "Crowbar":
        tq("", "rest")
        dt("detail")
        dt("detail_claw", empty="Use_Point_Claw", direction=(-0.55, 0.55, 0.62))
        tip = next(e for e in t.empties if e["name"] == "Use_Point")["tool_loc"]
        dt("profile", at_tool=tuple(tip + Vector((0.0, -0.045, 0.006))), direction=(0.08, 0.0, 1.0))
        dt("profile_claw", at_tool=(0.0, -0.005, 0.050), direction=(0.08, 0.0, 1.0))
    elif t.tag == "LockPick":
        tq("_closed", "closed")
        tq("_open", "open")
        dt("detail")
    elif t.tag == "Cutter":
        tq("", "rest")
        # round 3: the disc lay in the plane of the studio floor, so a ray leaving its underside started below the
        # floor and saw the grey void: that was the grey of round 2's disc. Raised 1 mm, the floor shows through it
        tq("_cut", "use", lift=0.001)
        dt("detail")
    elif t.tag == "Drill":
        tq("", "rest")
        dt("detail_plate", at_tool=(0.0356, -0.1175, 0.027), direction=(0.80, -0.25, 0.50), dist=0.22)
        dt("detail_housing", at_tool=(-0.046, -0.111, 0.230), direction=(-0.80, -0.42, 0.35), dist=0.62)
        dt("detail_handle", at_tool=(0.0, -0.111, 0.425), direction=(0.55, -0.70, 0.40), dist=0.30)
        dt("detail_chuck", direction=(0.55, 0.75, -0.40), dist=0.20, lift=0.086)
        dt("detail_controls", empty="Grip_R", direction=(0.9, -0.3, 0.3), dist=0.45)
    elif t.tag == "Bits":
        tq("", "rest")
        dt("detail_lid", at_tool=(0.0, 0.0, 0.026), direction=(0.10, -0.55, 0.83), dist=0.30, state="rest")
        dt("detail")
        dt("detail_etch", at_tool=(-0.054, 0.010, 0.018), direction=(0.05, -0.45, 0.89), dist=0.11)
    elif t.tag in ("CardL1", "Torch"):
        dt("detail")
    C.reset(t)
    place(t, Matrix.Identity(4))
    return v


# ---------------------------------------------------------------- night in-use sets (L1 building, night key)

def B(x, y, z):
    return (x, z, y)


def stand_box(m, mn, mx, slot, **kw):
    m.box(B(*mn), B(*mx), slot, **kw)


def build_standins(coll, materials):
    """Stand-ins of what the tools work on, at their builder positions (Unity coordinates)."""
    objs = {}

    def fin(m):
        X.finish(m, coll, materials)
        objs[m.name] = m.obj
        return m.obj

    SP, SS_, DK, LV = "Steel_Painted", "Stainless_Brushed", "SET_Dark", "SET_DoorLeaf"
    # back door (alley face) with a euro cylinder on the latch side
    m = geo.Model("STAND_BackDoor", kind="architecture")
    stand_box(m, (3.87, 0.01, 13.975), (4.93, 2.07, 14.025), "Steel_Painted_Secure", bevel=0.002)
    for x0, x1 in ((3.85, 3.87), (4.93, 4.95)):
        stand_box(m, (x0, 0.0, 13.90), (x1, 2.10, 14.10), SP)
    stand_box(m, (3.85, 2.07, 13.90), (4.95, 2.10, 14.10), SP)
    cx, cy = 4.85, 0.928
    out_y = lambda z: S.frame(B(cx, cy, z), (-1, 0, 0), (0, 0, 1))     # local z = Blender +y (out of the alley face)
    S.lathe(m, S.chamfered_cyl(0.026, 0.0, 0.008, 0.002), SS_, segs=32, at=out_y(14.025))
    euro = [(0.0085 * math.cos(math.radians(a)), 0.0085 * math.sin(math.radians(a))) for a in range(-60, 241, 15)]
    euro = euro + [(-0.0050, -0.0245), (0.0050, -0.0245)]
    S.plate(m, euro, 0.0, 0.003, SS_, at=out_y(14.033), chamfer=0.0004)
    fin(m)
    k = geo.Model("STAND_Keyway", kind="architecture")
    S.lathe(k, S.chamfered_cyl(0.0058, 0.0, 0.0004, 0.0002), "Galvanised", segs=24, at=out_y(14.036))
    kw = [(-0.0008, -0.0045), (0.0008, -0.0045), (0.0008, -0.0010), (0.0003, 0.0), (0.0008, 0.0012), (0.0008, 0.0045),
          (-0.0008, 0.0045), (-0.0008, 0.0020), (-0.0003, 0.0008), (-0.0008, -0.0004)]
    S.plate(k, kw, 0.0, 0.0002, DK, at=out_y(14.0364))
    fin(k)
    # stockroom door from the workshop side (latch at the east jamb)
    m = geo.Model("STAND_StockroomDoor", kind="architecture")
    stand_box(m, (7.82, 0.01, 9.475), (8.88, 2.07, 9.525), "Steel_Painted_Secure", bevel=0.002)
    for x0, x1 in ((7.80, 7.82), (8.88, 8.90)):
        stand_box(m, (x0, 0.0, 9.40), (x1, 2.10, 9.60), SP)
    stand_box(m, (7.80, 2.07, 9.40), (8.90, 2.10, 9.60), SP)
    fin(m)
    # safe (strong room): body on the builder box, door, dial, handle, hinges
    m = geo.Model("STAND_Safe", kind="architecture")
    stand_box(m, (9.0, 0.0, 12.8), (9.8, 1.6, 13.8), SP, bevel=0.004)
    stand_box(m, (8.990, 0.10, 12.86), (9.001, 1.52, 13.74), SP, bevel=0.003)
    S.lathe(m, [(0.0, 0.0), (0.040, 0.0), (0.040, 0.010), (0.036, 0.014), (0.030, 0.016), (0.0, 0.017)], SS_, segs=40,
            at=S.frame((8.990, 13.10, 1.36), (0, 1, 0), (0, 0, -1)))
    for i in range(50):                                # dial graduations on the dial face (x 8.973)
        a = 2 * math.pi * i / 50
        c = Vector((8.9735, 13.10 + 0.033 * math.cos(a), 1.36 + 0.033 * math.sin(a)))
        m.box(tuple(c + Vector((-0.0003, -0.0006, -0.0006))), tuple(c + Vector((0.0001, 0.0006, 0.0006))), "Plastic_Dark")
    S.lathe(m, S.chamfered_cyl(0.012, 0.0, 0.050, 0.002), SS_, segs=16, at=S.frame((8.990, 13.56, 1.10), (0, 1, 0), (0, 0, -1)))
    for a in (0, 120, 240):
        d = Vector((0, math.cos(math.radians(a)), math.sin(math.radians(a))))
        p0 = Vector((8.945, 13.56, 1.10))
        m.cyl(tuple(p0), tuple(p0 + d * 0.11), 0.008, SS_, segs=10)
    for z in (0.30, 1.30):
        S.lathe(m, S.chamfered_cyl(0.014, 0.0, 0.10, 0.002), SP, segs=16,
                at=S.frame((8.985, 12.865, z - 0.05), (1, 0, 0), (0, 1, 0)))
    fin(m)
    # basement window seen from the light well: pit, frame, sash, 4 mm float pane with the cut hole, handle inside
    m = geo.Model("STAND_LightWell", kind="architecture")
    stand_box(m, (7.6, -1.45, 14.1), (9.1, -1.40, 15.0), "SET_Concrete")
    stand_box(m, (7.5, -1.45, 14.1), (7.6, 0.0, 15.1), "SET_Concrete")
    stand_box(m, (9.1, -1.45, 14.1), (9.2, 0.0, 15.1), "SET_Concrete")
    stand_box(m, (7.5, -1.45, 15.0), (9.2, 0.0, 15.1), "SET_Concrete")
    stand_box(m, (7.85, -1.10, 14.06), (8.85, -1.05, 14.10), SP)
    stand_box(m, (7.85, -0.35, 14.06), (8.85, -0.30, 14.10), SP)
    stand_box(m, (7.85, -1.05, 14.06), (7.90, -0.35, 14.10), SP)
    stand_box(m, (8.80, -1.05, 14.06), (8.85, -0.35, 14.10), SP)
    stand_box(m, (8.37, -1.05, 14.06), (8.41, -0.35, 14.10), SP)         # mullion between fixed light and casement
    stand_box(m, (8.455, -0.75, 14.040), (8.470, -0.62, 14.060), SS_)     # espagnolette handle on the inside face
    stand_box(m, (8.448, -0.70, 14.055), (8.477, -0.67, 14.064), SS_)
    fin(m)
    g = geo.Model("STAND_Pane", kind="architecture")
    hx, hy, hr = HOLE[0], HOLE[1], 0.0898
    at = S.frame((0.0, 14.068, 0.0), (1, 0, 0), (0, 0, 1))          # pane plane: local x = x, local y = height
    at = Matrix(((1, 0, 0, 0), (0, 0, -1, 14.072), (0, 1, 0, 0), (0, 0, 0, 1)))
    pane_with_hole(g, 8.41, 8.80, -1.05, -0.35, hx, hy, hr, 0.004, "Glass_Laminated", at)
    S.plate(g, S.rect(8.37 - 7.90, 0.70, (7.90 + 8.37) / 2, -0.70), 0.0, 0.004, "Glass_Laminated", at=at)
    fin(g)
    # office door reader (level 2, square reader on a white back box, corridor face)
    def reader_b(m):
        stand_box(m, (3.600, 0.930, 11.345), (3.612, 1.095, 11.455), "Plastic_White", bevel=0.002)
        stand_box(m, (3.612, 0.957, 11.357), (3.637, 1.043, 11.443), "Plastic_Dark", bevel=0.003)
        stand_box(m, (3.637, 0.975, 11.372), (3.638, 1.025, 11.428), "Plastic_White")
        S.text(m, "2", 0.020, "Plastic_Dark", depth=0.0003, at=S.frame((3.612, 11.400, 1.070), (0, 1, 0), (0, 0, 1)))
        stand_box(m, (3.637, 1.033, 11.432), (3.6385, 1.039, 11.438), "Card_Print_Red")    # reader LED

    m = geo.Model("STAND_ReaderB", kind="architecture")
    reader_b(m)
    stand_box(m, (3.48, 0.01, 10.22), (3.52, 2.07, 11.28), "Wood_Veneer", bevel=0.002)
    for z0, z1 in ((10.18, 10.22), (11.28, 11.32)):
        stand_box(m, (3.40, 0.0, z0), (3.62, 2.10, z1), "Wood_Veneer")
    fin(m)
    # round 2: the office door with its leaf sprung 8 mm at the latch by the crowbar, splinters at the bite
    MAT.SET["SET_RawWood"] = dict(albedo="#B89A72", smooth=0.25, kind="plain")
    materials["SET_RawWood"] = MAT.build("SET_RawWood", MAT.SET["SET_RawWood"])
    m = geo.Model("STAND_OfficeDoorPry", kind="architecture")
    hinge = Vector((3.52, 10.22, 0.0))
    m.push(Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(-0.43), 4, "Z") @ Matrix.Translation(-hinge))
    stand_box(m, (3.48, 0.01, 10.22), (3.52, 2.07, 11.28), "Wood_Veneer", bevel=0.002)
    # round 3: the leaf's lever handle (1.085 m) and the euro cylinder under it, 60 mm in from the latch edge, so
    # the place reads; they ride with the sprung leaf
    out_x = lambda y, z: S.frame(B(3.52, y, z), (0, 1, 0), (0, 0, 1))        # local z = out of the corridor face
    S.lathe(m, S.chamfered_cyl(0.026, 0.0, 0.008, 0.002), SS_, segs=32, at=out_x(1.085, 11.22))
    m.cyl(B(3.527, 1.085, 11.22), B(3.575, 1.085, 11.22), 0.009, SS_, segs=12)
    m.cyl(B(3.566, 1.085, 11.229), B(3.566, 1.085, 11.095), 0.0095, SS_, segs=12)
    S.lathe(m, S.chamfered_cyl(0.0245, 0.0, 0.007, 0.002), SS_, segs=32, at=out_x(1.013, 11.22))
    S.lathe(m, S.chamfered_cyl(0.0085, 0.007, 0.010, 0.0008), SS_, segs=20, at=out_x(1.013, 11.22))
    stand_box(m, (3.5299, 1.0085, 11.2192), (3.5303, 1.0175, 11.2208), DK)                   # keyway
    m.pop()
    reader_b(m)                                                                # reader B on the wall by the latch
    for z0, z1 in ((10.18, 10.22), (11.285, 11.32)):
        stand_box(m, (3.40, 0.0, z0), (3.62, 2.10, z1), "Wood_Veneer")
    stand_box(m, (3.40, 2.07, 10.18), (3.62, 2.12, 11.32), "Wood_Veneer")
    for k, (dx, dy, dz, sx, sy, sz, a) in enumerate(((0.004, 0.012, 0.000, 0.006, 0.0020, 0.010, 25), (0.009, -0.020, 0.002, 0.004, 0.0015, 0.007, -40),
                                                       (0.002, 0.030, 0.004, 0.005, 0.0015, 0.009, 60), (0.012, 0.003, -0.002, 0.003, 0.0012, 0.006, 10),
                                                       (0.006, -0.035, 0.003, 0.003, 0.0010, 0.005, -70))):
        c = Vector(B(3.525 + dx, 1.0 + dy, 11.283 + dz))
        m.push(Matrix.Translation(c) @ Matrix.Rotation(math.radians(a), 4, "X") @ Matrix.Rotation(math.radians(a * 0.7), 4, "Z"))
        m.box((-sx / 2, -sz / 2, -sy / 2), (sx / 2, sz / 2, sy / 2), "SET_RawWood")
        m.pop()
    stand_box(m, (3.5195, 0.94, 11.281), (3.5225, 1.06, 11.2855), "SET_RawWood")     # crushed arris at the bite
    fin(m)
    # the workshop door from the corridor with its level 1 reader A (Batch02: mullion reader on the wall at the latch)
    m = geo.Model("STAND_WorkshopReaderA", kind="architecture")
    stand_box(m, (5.28, 0.01, 7.74), (5.32, 2.07, 8.78), "Steel_Painted", bevel=0.002)
    for z0, z1 in ((7.70, 7.74), (8.78, 8.82)):
        stand_box(m, (5.24, 0.0, z0), (5.36, 2.10, z1), "Steel_Painted")
    stand_box(m, (5.24, 2.07, 7.70), (5.36, 2.12, 8.82), "Steel_Painted")
    rx, rz = 5.20, 8.876
    stand_box(m, (rx - 0.002, 0.919, rz - 0.024), (rx, 1.081, rz + 0.024), "Stainless_Brushed", bevel=0.0006)
    stand_box(m, (rx - 0.022, 0.925, rz - 0.021), (rx - 0.002, 1.075, rz + 0.021), "Plastic_Dark", bevel=0.004)
    for (y0, z0, y1, z1) in ((0.980, rz - 0.013, 0.9815, rz + 0.013), (1.0135, rz - 0.013, 1.015, rz + 0.013),
                             (0.9815, rz - 0.013, 1.0135, rz - 0.0115), (0.9815, rz + 0.0115, 1.0135, rz + 0.013)):
        stand_box(m, (rx - 0.0224, y0, z0), (rx - 0.022, y1, z1), "Plastic_White")
    stand_box(m, (rx - 0.0236, 1.052, rz - 0.003), (rx - 0.021, 1.058, rz + 0.003), "Card_Print_Green")      # LED
    fin(m)
    # the drill set: a fresh hole with its burr, swarf curling off the bit, chips held by the magnetised door, the strap
    m = geo.Model("STAND_DrillWork", kind="architecture")
    hx, hy, hz = 8.990, 1.32, 13.17
    S.lathe(m, [(0.0040, 0.0), (0.0052, 0.0), (0.0050, 0.0004), (0.0042, 0.0005)], "Stainless_Brushed", segs=24,
            at=S.axis_frame(B(hx, hy, hz), B(hx - 1.0, hy, hz)))
    sw = []
    for i in range(22):
        f = i / 21
        a = f * math.pi * 2 * 2.6
        r = 0.0046 + 0.010 * f
        sw.append(B(hx - 0.0008 - 0.018 * f, hy + r * math.sin(a) - 0.010 * f * f, hz + r * math.cos(a)))
    S.sweep(m, sw, S.rect(0.0020, 0.00025), "Stainless_Brushed", up=(1, 0, 0))
    import random
    rng = random.Random(8)
    for i in range(26):                                # chips: a ring below the hole, clinging to the door
        a = math.radians(rng.uniform(200, 340))
        rr = rng.uniform(0.010, 0.032)
        c = Vector(B(hx - 0.0006, hy + rr * math.sin(a) - 0.006, hz + rr * math.cos(a)))
        m.push(Matrix.Translation(c) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "X"))
        m.box((-0.0004, -0.0018, -0.0004), (0.0004, 0.0018, 0.0004), "Stainless_Brushed")
        m.pop()
    for i in range(30):                                # and the ones that fell, on the floor below
        c = Vector(B(hx - rng.uniform(0.01, 0.12), 0.0004, hz + rng.uniform(-0.06, 0.06)))
        m.push(Matrix.Translation(c) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z"))
        m.box((-0.0018, -0.0004, 0.0), (0.0018, 0.0004, 0.0008), "Stainless_Brushed")
        m.pop()
    # 25 mm ratchet strap through the base's strap eye, round the safe at about 1.03 m
    eye = Vector(B(hx - 0.036, hy - 0.248, hz))
    for side in (1, -1):
        zf = 13.805 if side > 0 else 12.795
        pts = [tuple(eye), B(hx - 0.018, 1.045, hz + side * 0.06), B(hx - 0.004, 1.032, hz + side * 0.25),
               B(hx - 0.003, 1.03, zf - side * 0.02), B(hx + 0.012, 1.03, zf + side * 0.002), B(9.40, 1.03, zf + side * 0.003),
               B(9.79, 1.03, zf + side * 0.003), B(9.805, 1.03, zf - side * 0.02)]
        S.sweep(m, pts, S.rect(0.0016, 0.025), "Nylon_Webbing", up=(0, 0, 1))
    stand_box(m, (8.958, 1.012, 13.52), (8.982, 1.048, 13.60), "Tool_Steel_Dark", bevel=0.003)      # the ratchet
    stand_box(m, (8.952, 1.022, 13.53), (8.960, 1.038, 13.62), "Rubber_Grip", bevel=0.002)
    fin(m)
    # a stand-in L2 reel cord and an L1 lanyard leaving the frame toward the hand (the reel and loop are off frame)
    # office desk note, loot stand-ins for the bag
    m = geo.Model("STAND_Note", kind="architecture")
    stand_box(m, (0.52, 0.7505, 11.22), (0.68, 0.7515, 11.38), "SET_Plaster")
    stand_box(m, (0.55, 0.7515, 11.25), (0.65, 0.7518, 11.27), "Plastic_Dark")
    stand_box(m, (0.55, 0.7515, 11.29), (0.62, 0.7518, 11.30), "Plastic_Dark")
    fin(m)
    m = geo.Model("STAND_Loot", kind="architecture")
    for (mn, mx) in (((-0.08, 0.0, -0.135), (0.08, 0.12, 0.135)), ((0.09, 0.0, -0.15), (0.19, 0.10, 0.15))):
        m.box(mn, mx, "Wood_Veneer", bevel=0.004)
        m.box((mn[0] + 0.01, mx[1], mn[2] + 0.01), (mx[0] - 0.01, mx[1] + 0.004, mx[2] - 0.01), "Fabric_Felt", bevel=0.002)
    fin(m)
    m = geo.Model("STAND_Tray", kind="architecture")
    m.box((-0.08, 0.0, -0.135), (0.08, 0.03, 0.135), "Wood_Veneer", bevel=0.003)
    m.box((-0.07, 0.03, -0.125), (0.07, 0.034, 0.125), "Fabric_Felt", bevel=0.001)
    for i in range(6):
        m.cyl((-0.05 + i * 0.02, 0.034, -0.08), (-0.05 + i * 0.02, 0.040, -0.08), 0.007, "Stainless_Brushed", segs=12)
    fin(m)
    for o in objs.values():
        o.hide_render = True
    return objs


def glass_edges(obj, materials, max_nz=0.5, axis=2):
    """Review only (after the export): the cut edge faces of a glass part get the ART_BIBLE 4 edge tint so a disc
    and a hole read by their edges; in Unity M_Glass does this from the mesh's edge."""
    if "SET_GlassEdge" not in materials:
        MAT.SET["SET_GlassEdge"] = dict(albedo=MAT.GLASS_EDGE, smooth=0.9, kind="plain")
        m = MAT.build("SET_GlassEdge", MAT.SET["SET_GlassEdge"])
        b_ = m.node_tree.nodes["Principled BSDF"]
        b_.inputs["Transmission Weight"].default_value = 0.55
        b_.inputs["Base Color"].default_value = MAT.hex_lin("#8FC2A8")
        materials["SET_GlassEdge"] = m
    if "SET_ClearGlass" not in materials:
        m, nt, b_, out = MAT._new("SET_ClearGlass")
        b_.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        b_.inputs["Transmission Weight"].default_value = 1.0
        b_.inputs["Roughness"].default_value = 0.02
        b_.inputs["IOR"].default_value = 1.52
        lp = nt.nodes.new("ShaderNodeLightPath")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
        nt.links.new(b_.outputs["BSDF"], mix.inputs[1])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        materials["SET_ClearGlass"] = m
    me = obj.data
    for name in ("SET_GlassEdge", "SET_ClearGlass"):
        if name not in [m.name for m in me.materials]:
            me.materials.append(materials[name])
    names = [m.name for m in me.materials]
    idx, clear = names.index("SET_GlassEdge"), names.index("SET_ClearGlass")
    gl = [i for i, m in enumerate(me.materials) if m.name == "Glass_Laminated"]
    for p in me.polygons:
        if p.material_index in gl:
            p.material_index = idx if abs(p.normal[axis]) < max_nz else clear


def pane_with_hole(m, x0, x1, y0, y1, cx, cy, r, t, slot, at, n=48):
    """A flat pane (local x, y; thickness t along +z) with a round hole: a square ring round the hole (circle points
    projected onto the square at the same angles, corners included) and four plates filling the rest."""
    import bmesh as _b
    h = r + 0.025
    m.push(at)
    ring_in, ring_out = [], []
    for i in range(n):
        a = 2 * math.pi * i / n + math.pi / 4
        c, s = math.cos(a), math.sin(a)
        k = h / max(abs(c), abs(s))
        ring_in.append((cx + r * c, cy + r * s))
        ring_out.append((cx + k * c, cy + k * s))
    for z0, z1 in ((0.0, t),):
        vin0 = [m._vert((p[0], p[1], z0), True) for p in ring_in]
        vin1 = [m._vert((p[0], p[1], z1), True) for p in ring_in]
        vo0 = [m._vert((p[0], p[1], z0), True) for p in ring_out]
        vo1 = [m._vert((p[0], p[1], z1), True) for p in ring_out]
        sl = m.slot(slot)
        for i in range(n):
            j = (i + 1) % n
            m.bm.faces.new((vin1[i], vo1[i], vo1[j], vin1[j])).material_index = sl      # top
            m.bm.faces.new((vin0[j], vo0[j], vo0[i], vin0[i])).material_index = sl      # bottom
            m.bm.faces.new((vin0[i], vin1[i], vin1[j], vin0[j])).material_index = sl    # hole wall
    m.pop()
    m.parts += 1
    # the rest of the pane round the square (left, right, below, above)
    for (a0, a1, b0, b1) in ((x0, cx - h, y0, y1), (cx + h, x1, y0, y1), (cx - h, cx + h, y0, cy - h), (cx - h, cx + h, cy + h, y1)):
        if a1 - a0 > 1e-4 and b1 - b0 > 1e-4:
            S.plate(m, S.rect(a1 - a0, b1 - b0, (a0 + a1) / 2, (b0 + b1) / 2), 0.0, t, slot, at=at)


def remove_grate(objs):
    """The light well's grate is lifted for the cutter shot: drop the building's grate faces."""
    import bmesh
    for o in objs:
        if o.name != "SET_Building":
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        kill = [f for f in bm.faces if 7.6 - 1e-4 <= f.calc_center_median().x <= 9.1 + 1e-4 and
                14.1 - 1e-4 <= f.calc_center_median().y <= 15.0 + 1e-4 and f.calc_center_median().z > -0.031]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
        return len(kill)
    return 0


def torch_light(scene, coll, name, t, power, angle=24.0):
    p = world_point(t, "Use_Point")
    mw = t.root.matrix_world
    fwd = (mw.to_3x3() @ Vector((0, 1, 0))).normalized()
    lt = R.light(scene, coll, name, "SPOT", tuple(p + fwd * 0.002), tuple(p + fwd), power=power, colour="#FFF4E0",
                 angle=angle, blend=0.45, radius=0.008)
    return lt


def beam_haze(scene, coll, t, length=1.5, angle=22.0):
    """Review only: a cone of thin haze along the torch beam so the beam reads leaving the lens."""
    p = world_point(t, "Use_Point")
    fwd = (t.root.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.012, radius2=0.012 + length * math.tan(math.radians(angle / 2)),
                                    depth=length, location=(0, 0, 0))
    cone = bpy.context.active_object
    cone.name = "REVIEW_BeamHaze"
    for c in list(cone.users_collection):
        c.objects.unlink(cone)
    coll.objects.link(cone)
    rotq = Vector((0, 0, 1)).rotation_difference(fwd)
    cone.matrix_world = Matrix.Translation(p + fwd * (length / 2 + 0.004)) @ rotq.to_matrix().to_4x4()
    mat = bpy.data.materials.new("REVIEW_Haze")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumeScatter")
    vol.inputs["Density"].default_value = 0.35
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    cone.data.materials.append(mat)
    return cone


def aim(t, grip_name, at_point, fwd, up, offset=None):
    """World matrix for tool t: its +y along fwd, +z near up; the named empty at at_point."""
    f = Vector(fwd).normalized()
    u = Vector(up)
    x = f.cross(u).normalized()
    z = x.cross(f).normalized()
    rotm = Matrix((tuple(x), tuple(f), tuple(z))).transposed().to_4x4()
    place(t, rotm)
    g = world_point(t, grip_name)
    place(t, Matrix.Translation(Vector(at_point) - g) @ rotm)


def set_matrix(obj, mw):
    obj.matrix_world = mw
    bpy.context.view_layer.update()


USE_FOV = 50.0           # in-use shots: a close-up lens on the work (the player's 75 degree view is the _fp images)
HOLE = (8.56, -0.69)      # cut hole centre on the basement casement (Unity x, y), beside its handle
USE = ["use_lockpick_back_door", "use_crowbar_office_door", "use_drill_safe", "use_cutter_basement_window",
       "use_card_l2_office_reader", "use_card_l1_workshop_reader", "use_bag_strong_room", "use_torch_office"]


def render_use(scene, tools, materials, out, log, only=None):
    by = {t.tag: t for t in tools}
    set_coll = bpy.data.collections.new("UseSet")
    scene.collection.children.link(set_coll)
    bobjs, _ = L1.build_building(set_coll, materials, [])
    killed = remove_grate(bobjs)
    log(f"use sets: building built, {killed} grate faces removed for the light well")
    day, night = L1.build_keys(scene, materials, [dict(name="West", x0=0.1, x1=3.25), dict(name="East", x0=6.75, x1=9.9)])
    L1.build_keys_boh(scene, day, night)
    L1.apply_key(scene, "night", day, night)
    stands = build_standins(set_coll, materials)
    glass_edges(stands["STAND_Pane"], materials, axis=1)
    lights = bpy.data.collections.new("UseLights")
    scene.collection.children.link(lights)
    scene.view_settings.exposure = EXPOSURE["night"]
    results = {}

    def shot(name, visible_tools, visible_stands, cam, target, fov=USE_FOV, note="", hide_parts=()):
        if only and name not in only:
            return
        show(tools, visible_tools)
        for hp in hide_parts:
            hp.obj.hide_render = True
        for k, o in stands.items():
            o.hide_render = k not in visible_stands
        c = R.camera(scene, "Cam", B(*cam), B(*target), fov=fov)
        c.data.clip_start = 0.01
        path = os.path.join(out, name + ".png")
        st = R.render(scene, path, log)
        results[name] = {"file": name + ".png", "key": "night (ART_BIBLE 5.2, L1 review keys)", "exposure_stops": EXPOSURE["night"],
                         "camera_unity": cam, "target_unity": target, "fov_v_deg": fov, "note": note, "stats": st}

    def clear_lights():
        for o in list(lights.objects):
            bpy.data.objects.remove(o, do_unlink=True)

    # 1 lock pick in the back door's euro cylinder, from the alley under the flood (re-keyed into the night band by
    # framing more of the dark alley: the key itself is the art bible's)
    t = by["LockPick"]
    pose(t, "use")
    place(t, Matrix.Translation(B(4.52, 0.0, 14.42)) @ Matrix.Rotation(math.radians(200), 4, "Z"))
    pk, bok = t.get("Pick_HookShort"), t.get("Wrench_BOK")
    kp = Vector(B(4.85, 0.928 + 0.0015, 14.024))
    rotp = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.radians(-6), 4, "X")
    use_local = Vector((0, tools_a.PICK_UT, 0.0006))
    set_matrix(pk.obj, Matrix.Translation(kp - (rotp.to_3x3() @ use_local)) @ rotp)
    rotb = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.radians(14), 4, "Y")
    kb = Vector(B(4.85, 0.928 - 0.0042, 14.026))
    set_matrix(bok.obj, Matrix.Translation(kb - (rotb.to_3x3() @ Vector((0, 0.011, 0)))) @ rotb)
    occ = geo.Model("REVIEW_PlayerShadow", kind="architecture")      # the crouching player between the flood and the lock
    stand_box(occ, (4.45, 0.0, 14.20), (5.05, 1.70, 14.52), "SET_Dark")
    X.finish(occ, set_coll, materials)
    occ.obj.visible_camera = False
    occ.obj.visible_glossy = False
    stands["REVIEW_PlayerShadow"] = occ.obj
    # round 3: round 1's close framing (pick and cylinder a third of the frame height) under round 2's light
    shot("use_lockpick_back_door", [t], ["STAND_BackDoor", "STAND_Keyway", "REVIEW_PlayerShadow"], (4.70, 1.07, 14.30), (4.845, 0.925, 14.03),
         fov=32.0, note="hook pick and BOK tension tool in the euro cylinder of the back door (alley face); round 1's "
                        "close framing, round 2's light: the alley flood only, the crouching player's shadow on the lock "
                        "(a shadow-only stand-in for the body), inside the outside night band")
    # 2 crowbar biting in the latch gap of the office door (veneer, no latch-edge guard), levering: bar 30 degrees off
    # the leaf face, leaf sprung 8 mm, splinters at the bite; the player's torch from beside the camera
    t, tt = by["Crowbar"], by["Torch"]
    pose(t, "rest")
    # round 3, re-staged: the bar level at 1.0 m and square to the gap (the blade's 25 mm width upright in it), swung
    # 30 degrees off the leaf in plan with the offset chisel diving into the gap; the camera level with the lock
    tip = Vector(B(3.520, 1.0, 11.288))
    d_in = Vector(B(-math.sin(math.radians(30)), 0.0, math.cos(math.radians(30))))
    aim(t, "Use_Point", tuple(tip), d_in, B(math.cos(math.radians(30)), 0.0, math.sin(math.radians(30))))
    clear_lights()
    R.light(scene, lights, "Torch Beam", "SPOT", B(4.38, 1.45, 10.72), B(3.56, 1.02, 11.24), power=4.0, colour="#FFF4E0",
            angle=32, blend=0.5, radius=0.008)
    shot("use_crowbar_office_door", [t], ["STAND_OfficeDoorPry"], (4.45, 1.04, 10.80), (3.62, 1.03, 11.12), fov=44.0,
         note="chisel in the latch gap of the office door at 1.0 m from the corridor: bar level, square to the gap, "
              "swung 30 degrees off the leaf, leaf edge sprung 8 mm, splinters and a crushed arris at the bite; camera "
              "level with the bar at 1.04 m; the leaf's lever handle and euro cylinder and reader B on the wall in frame (stand-ins); the "
              "office door has no latch-edge guard (the stockroom's guard, Batch02 Secure #2, would stop this); torch "
              "light only")
    # 3 drill on the safe door: point on the lock side 81 mm from the dial; bit fed 40 mm into the plate with swarf,
    # chips on the door and the floor; a 25 mm ratchet strap round the safe through the base's strap eye
    t, tb = by["Drill"], by["Bits"]
    pose(t, "use")
    rd = C.basis((0, -1, 0), (0, 0, 1), (-1, 0, 0)).to_4x4()
    place(t, Matrix.Translation(B(8.990, 1.32, 13.17)) @ rd)
    pose(tb, "use")
    place(tb, Matrix.Translation(B(8.55, 0.0, 13.55)) @ Matrix.Rotation(math.radians(70), 4, "Z"))
    clear_lights()
    R.light(scene, lights, "Torch Beam", "SPOT", B(8.45, 1.55, 13.55), B(8.97, 1.22, 13.17), power=5.0, colour="#FFF4E0",
            angle=42, blend=0.45, radius=0.008)
    shot("use_drill_safe", [t, tb], ["STAND_Safe", "STAND_DrillWork"], (8.42, 1.40, 13.66), (8.93, 1.22, 13.16), fov=50.0,
         note="magnetic base on the safe door below the drill point, bit fed 40 mm into the plate at Unity (y 1.32, "
              "z 13.17): lock side, 81 mm from the dial centre, as a real safe is drilled (level ticket: move "
              "ArtPass.DrillScars there from the face centre, 1.25 m); swarf curling off the bit, chips held by the "
              "magnetised door and on the floor, ratchet strap round the safe through the strap eye; torch light only")
    # 4 glass cutter at the basement window: disc lifted out on the cup and held clear of the hole
    t = by["Cutter"]
    pose(t, "use")
    C.move(t.get("Arm"), axis=(0, 0, 1), deg=-25)
    rc = C.basis((1, 0, 0), (0, 0, -1), (0, 1, 0)).to_4x4()
    place(t, Matrix.Translation(B(HOLE[0] - 0.20, HOLE[1] + 0.06, 14.072 + 0.004 + 0.15)) @
          Matrix.Rotation(math.radians(-20), 4, "X") @ Matrix.Rotation(math.radians(25), 4, "Z") @ rc)
    clear_lights()
    R.light(scene, lights, "Torch Beam", "SPOT", B(8.20, -0.45, 14.75), B(8.50, -0.70, 14.08), power=13.0, colour="#FFF4E0",
            angle=38, blend=0.45, radius=0.008)
    shot("use_cutter_basement_window", [t], ["STAND_LightWell", "STAND_Pane"], (8.28, -0.50, 14.80),
         (8.50, -0.71, 14.10), fov=50.0, note="180 mm disc lifted out on the suction cup and held clear beside the hole; "
                                              "the hole's 4 mm edge and the disc's edge carry the green edge tint; grate "
                                              "lifted off the light well; torch light only")
    # 5 level 2 card at the office door's square reader B, face flat to the card target; the reel cord runs out of frame
    t = by["CardL2"]
    pose(t, "rest")
    rk = C.basis((0, 1, 0), (0, 0, 1), (1, 0, 0))     # card face to the reader (-x), holder clip up
    place(t, rk.to_4x4())
    u = world_point(t, "Use_Point")
    place(t, Matrix.Translation(Vector(B(3.645, 1.0, 11.40)) - u) @ rk.to_4x4())
    clip = t.get("CardHolder").obj.matrix_world @ Vector((0, -0.006, 0))
    cord = geo.Model("STAND_Cord", kind="architecture")
    pts = [tuple(clip)]
    for i in range(1, 9):
        f = i / 8
        pts.append(tuple(Vector(clip) + Vector(B(0.08 * f + 0.10 * f * f, 0.03 * f - 0.25 * f * f, -0.05 * f - 0.18 * f * f))))
    S.sweep(cord, pts, S.circle(0.00045, 6), "Nylon_Webbing", up=(0, 0, 1))
    X.finish(cord, set_coll, materials)
    stands["STAND_Cord"] = cord.obj
    clear_lights()
    R.light(scene, lights, "Torch Beam", "SPOT", B(4.05, 1.25, 10.85), B(3.62, 1.0, 11.40), power=2.0, colour="#FFF4E0",
            angle=26, blend=0.45, radius=0.008)
    shot("use_card_l2_office_reader", [t], ["STAND_ReaderB", "STAND_Cord"], (4.02, 1.28, 11.08), (3.64, 1.0, 11.40), fov=45.0,
         hide_parts=(t.get("Reel"), t.get("Cord")),
         note="the guard's level 2 card in its holder flat to the office door's square reader B; the reel's cord runs "
              "out of frame to the hand (reel off frame); torch light only")
    # 6 level 1 card at the workshop door's slim reader A (corridor face); the lanyard runs out of frame to the hand
    t = by["CardL1"]
    pose(t, "rest")
    rk1 = C.basis((0, -1, 0), (0, 0, 1), (-1, 0, 0))   # card face to the reader (+x is into the wall), slot up
    place(t, rk1.to_4x4())
    u = world_point(t, "Use_Point")
    place(t, Matrix.Translation(Vector(B(5.170, 1.0, 8.876)) - u) @ rk1.to_4x4())
    hk = t.get("Hook").obj.matrix_world @ Vector((0, tools_a.CARD_H / 2 - 0.0065 + 0.040 - 0.006, 0.002))
    lan = geo.Model("STAND_Lanyard", kind="architecture")
    pts, ups = [tuple(hk)], [(1, 0, 0)]
    for i in range(1, 10):
        f = i / 9
        pts.append(tuple(Vector(hk) + Vector(B(-0.10 * f - 0.20 * f * f, 0.10 * f + 0.15 * f * f, -0.03 * f - 0.08 * f * f))))
        ups.append((1, 0, 0))
    S.sweep(lan, pts, S.rect(0.020, 0.0009), "Nylon_Webbing", up=ups)
    X.finish(lan, set_coll, materials)
    stands["STAND_Lanyard"] = lan.obj
    clear_lights()
    R.light(scene, lights, "Torch Beam", "SPOT", B(4.55, 1.30, 8.55), B(5.18, 1.0, 8.88), power=2.0, colour="#FFF4E0",
            angle=26, blend=0.45, radius=0.008)
    shot("use_card_l1_workshop_reader", [t], ["STAND_WorkshopReaderA", "STAND_Lanyard"], (4.62, 1.28, 8.58),
         (5.17, 1.0, 8.88), fov=40.0, hide_parts=(t.get("Lanyard"),), note="the spare level 1 card on its lanyard flat to the workshop door's slim reader "
                                           "A (corridor face, Batch02 SM_Door_Reader_A at the latch, 1.0 m); the "
                                           "lanyard runs out of frame to the hand; torch light only")
    # 7 the open bag in the strong room, a tray going in
    t = by["BagOpen"]
    pose(t, "rest")
    place(t, Matrix.Translation(B(8.15, 0.0, 13.20)) @ Matrix.Rotation(math.radians(-8), 4, "Z"))
    set_matrix(stands["STAND_Loot"], Matrix.Translation(B(8.10, 0.03, 13.18)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(5), 4, "Y"))
    set_matrix(stands["STAND_Tray"], Matrix.Translation(B(8.16, 0.52, 13.25)) @ Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Rotation(math.radians(-20), 4, "Z"))
    clear_lights()
    R.light(scene, lights, "Torch Beam", "SPOT", B(7.62, 1.05, 12.62), B(8.15, 0.12, 13.22), power=7.0, colour="#FFF4E0",
            angle=38, blend=0.45, radius=0.008)
    shot("use_bag_strong_room", [t], ["STAND_Safe", "STAND_Loot", "STAND_Tray"], (7.50, 1.15, 12.70), (8.15, 0.22, 13.20), fov=55.0,
         note="open bag on the strong room floor by the safe, a jewellery tray going in; the lining reads lighter than "
              "the shell; lit by the player's torch (light only)")
    # 8 torch in use in the office: held at 0.4 m; seen from beside the hand so the lit lens and the beam leaving it
    # read (a thin haze in the beam only), beam pool on the desk and the note
    tt = by["Torch"]
    pose(tt, "rest")
    eye = Vector(B(2.25, 1.60, 10.85))
    tgt = Vector(B(0.62, 0.75, 11.30))
    d = (tgt - eye).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized()
    grip = eye + d * 0.40 + side * 0.12 + Vector((0, 0, -0.15))
    aim(tt, "Grip_R", tuple(grip), tgt - grip, (0, 0, 1))
    clear_lights()
    torch_light(scene, lights, "Torch Beam", tt, 3.0, angle=22)
    MAT.set_emission(materials, 6.0)
    haze = beam_haze(scene, set_coll, tt, length=1.6, angle=22)
    lens = world_point(tt, "Use_Point")
    cam_pos = lens + d * 0.26 - side * 0.26 + Vector((0, 0, 0.06))
    cam_tgt = lens + d * 0.10 + side * 0.02
    shot("use_torch_office", [tt], ["STAND_Note"], tuple(geo.blender_to_unity(cam_pos)), tuple(geo.blender_to_unity(cam_tgt)),
         fov=62.0, note="torch held at 0.4 m in the office, seen from beside the hand: the lit lens and the beam leaving "
                        "it (review haze in the cone only), the pool on the desk and the safe code note")
    bpy.data.objects.remove(haze, do_unlink=True)
    MAT.set_emission(materials, 0.0)
    clear_lights()
    for t in tools:
        C.reset(t)
        place(t, Matrix.Identity(4))
    set_coll.hide_render = True
    day.hide_render = night.hide_render = True
    scene.view_settings.exposure = 0.0
    return results


# ---------------------------------------------------------------- loadout layout and contact sheet

def bench_mat(coll, materials):
    MAT.SET["SET_BenchMat"] = dict(albedo="#26282B", smooth=0.22, kind="plain")
    mat = MAT.build("SET_BenchMat", MAT.SET["SET_BenchMat"])
    materials["SET_BenchMat"] = mat
    m = geo.Model("SET_Mat", kind="architecture")
    S.plate(m, S.rounded_rect(1.30, 0.86, 0.02, seg=3), 0.0, 0.004, "SET_BenchMat", chamfer=0.0015)
    X.finish(m, coll, materials)
    return m.obj


LAYOUT = [
    # tag, state, (x, y) on the mat, yaw (degrees) after the studio pose
    ("BagFolded", "rest", (-0.42, 0.19), 0.0),
    ("Drill", "rest", (0.43, 0.19), 160.0),
    ("Crowbar", "rest", (0.0, -0.31), 90.0),
    ("LockPick", "open", (-0.08, 0.20), 0.0),
    ("Bits", "open", (0.16, 0.21), 0.0),
    ("Cutter", "rest", (-0.30, -0.14), 90.0),
    ("CardL1", "rest", (0.10, -0.05), -90.0),
    ("CardL2", "rest", (0.43, -0.10), 10.0),
    ("Torch", "rest", (-0.56, -0.22), 80.0),
]


def layout(scene, tools, materials, out, log, cove, lights):
    by = {t.tag: t for t in tools}
    coll = bpy.data.collections.new("Layout")
    scene.collection.children.link(coll)
    mat = bench_mat(coll, materials)
    used = []
    for tag, state, (x, y), yaw in LAYOUT:
        t = by[tag]
        pose(t, state)
        mn, mx = studio_place(t)
        place(t, Matrix.Translation((x, y, 0.004)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ t.root.matrix_world)
        used.append(t)
    show(tools, used)
    centre = Vector((0, 0, 0.05))
    e = math.radians(58)
    cam = R.camera(scene, "Cam", (0, -1.72 * math.cos(e), 1.72 * math.sin(e) + 0.05), centre, fov=36.0)
    cove.location = (0, 1.4, -0.0005)
    cove.rotation_euler = (0, 0, 0)
    key, fill, rim = lights
    for obj, off, p, size in ((key, Vector((-1.6, -1.8, 2.6)), 330, 2.0), (fill, Vector((2.2, -1.6, 1.6)), 90, 3.0),
                              (rim, Vector((0.5, 2.2, 2.0)), 200, 2.0)):
        obj.location = centre + off
        R.look_at(obj, centre)
        obj.data.energy = p
        obj.data.size = size
    path = os.path.join(out, "loadout_layout.png")
    st = R.render(scene, path, log)
    coll.hide_render = True
    for t in tools:
        C.reset(t)
        place(t, Matrix.Identity(4))
    return {"file": "loadout_layout.png", "stats": st, "items": [r[0] for r in LAYOUT]}


SHEET = [
    ["BagFull", "BagOpen", "BagFolded", "Drill"],
    ["Crowbar", "Cutter", "Torch", "Bits", "LockPick", "CardL1", "CardL2"],
]
SHEET_YAW = {"Crowbar": 90.0, "CardL1": -90.0}


def contact_sheet(scene, tools, metrics, materials, out, log, cove, lights):
    by = {t.tag: t for t in tools}
    coll = bpy.data.collections.new("Contact")
    scene.collection.children.link(coll)
    used, labels = [], []
    y = 0.0
    for row in SHEET:
        x = 0.0
        depth = 0.0
        for tag in row:
            t = by[tag]
            pose(t, "open" if tag in ("LockPick", "Bits") else "rest")
            studio_place(t)
            place(t, Matrix.Rotation(math.radians(SHEET_YAW.get(tag, 0.0)), 4, "Z") @ t.root.matrix_world)
            mn, mx = C.bounds(C.meshes(t))
            place(t, Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, 0)) @ t.root.matrix_world)
            mn, mx = C.bounds(C.meshes(t))
            w = mx.x - mn.x
            place(t, Matrix.Translation((x + w / 2, -y - (mx.y - mn.y) / 2, 0)) @ t.root.matrix_world)
            size = metrics[t.name]["size_unity"]
            txt = f"{t.name}\n{size[0] * 1000:.0f} x {size[1] * 1000:.0f} x {size[2] * 1000:.0f} mm\n{metrics[t.name]['triangles']} tris"
            if STATUS.get(t.name) == PLACEHOLDER:
                txt += "\nin-repo placeholder"
            labels.append(RV._label(coll, t.name + "_label", txt, (x + w / 2, -y - (mx.y - mn.y) - 0.030, 0.001), 0.020,
                                    materials["SET_Label"]))
            used.append(t)
            x += max(w, 0.16) + 0.10
            depth = max(depth, mx.y - mn.y)
        y += depth + 0.20
    show(tools, used)
    bpy.context.view_layer.update()
    objs = [o for t in used for o in C.meshes(t)] + labels
    mn, mx, pts = R.world_bounds(objs)
    centre = (mn + mx) / 2
    e = math.radians(55)
    fwd = Vector((0, math.cos(e), -math.sin(e)))
    up = Vector((0, math.sin(e), math.cos(e)))
    right = Vector((1, 0, 0))
    us = [(p - centre).dot(up) for p in pts]
    rs = [(p - centre).dot(right) for p in pts]
    aspect = scene.render.resolution_x / scene.render.resolution_y
    centre = centre + up * (max(us) + min(us)) / 2 + right * (max(rs) + min(rs)) / 2
    scale = max(max(us) - min(us), (max(rs) - min(rs)) / aspect) * 1.06
    cam = R.camera(scene, "Cam", centre - fwd * 10, centre, ortho=scale)
    cove.location = (centre.x, mx.y + 1.0, 0)
    cove.rotation_euler = (0, 0, 0)
    key, fill, rim = lights
    for obj, off, p in ((key, Vector((-2, -3, 3.5)), 520), (fill, Vector((3, -3, 2)), 160), (rim, Vector((0, 3, 3)), 260)):
        obj.location = centre + off
        R.look_at(obj, centre)
        obj.data.energy = p
        obj.data.size = 4.0
    path = os.path.join(out, "contact_sheet.png")
    st = R.render(scene, path, log)
    cam.data.type = "PERSP"
    coll.hide_render = True
    for t in tools:
        C.reset(t)
        place(t, Matrix.Identity(4))
    return {"file": "contact_sheet.png", "stats": st}


# ---------------------------------------------------------------- metrics

def tool_metrics(t, fbx):
    pose(t, "rest")
    place(t, Matrix.Identity(4))
    ms = C.meshes(t)
    mn, mx = C.bounds(ms)
    size = mx - mn
    parts = []
    for p in t.parts:
        o = p.obj
        pm = o.matrix_world
        e = {"name": o.name, "parent": p.parent_part.obj.name if p.parent_part else t.name, "role": p.role,
             "triangles": C.tris([o]), "slots": list(p.slots), "open_edges": p.open_edges,
             "faces_under_0_01_mm2": p.degenerate_faces, "zero_area_faces": sum(1 for f in o.data.polygons if f.area < 1e-12),
             "hidden_at_rest": p.hidden,
             "pivot_unity": r4(U(pm.translation))}
        if p.motion:
            mo = dict(p.motion)
            if "axis" in mo:
                ax = (pm.to_3x3() @ Vector(mo["axis"])).normalized() if mo["kind"] == "rotate" else \
                     ((p.parent_part.obj.matrix_world.to_3x3() if p.parent_part else Matrix.Identity(3)) @ Vector(mo["axis"])).normalized()
                mo["axis_unity"] = r4(U(ax))
                mo.pop("axis")
            mo["pivot_unity"] = r4(U(pm.translation))
            e["motion"] = mo
        parts.append(e)
    empties = []
    for em in t.empties:
        w = em["obj"].matrix_world.translation
        empties.append({"name": em["name"], "parent": em["parent"].obj.name if em["parent"] else t.name,
                        "unity_local": r4(U(w)), "note": em["note"]})
    tri = C.tris(ms + [p.obj for p in t.parts if p.hidden])
    slots = []
    for p in t.parts:
        for s in p.slots:
            if s not in slots:
                slots.append(s)
    meas = measure(t, mn, mx)
    pose(t, "rest")
    place(t, Matrix.Identity(4))
    refs = []
    for r in t.reference:
        entry = dict(r)
        key = entry.pop("key")
        m = meas.get(key)
        entry["measured"] = m
        if r.get("ref_m") is not None and m is not None:
            a = r["ref_m"] if isinstance(r["ref_m"], (list, tuple)) else [r["ref_m"]]
            b = m if isinstance(m, (list, tuple)) else [m]
            dev = [round(100 * (bb - aa) / aa, 2) for aa, bb in zip(a, b)]
            entry["deviation_pct"] = dev
            if r.get("check") == "min":
                entry["requirement_met"] = all(bb >= aa for aa, bb in zip(a, b))
            else:
                entry["within_3pct"] = all(abs(d) <= 3.0 for d in dev)
        refs.append(entry)
    out = {"role": t.role, "kind": "hero", "triangles": tri, "budget": 8000, "within_budget": tri <= 8000,
           "size_unity": r4(U(size)), "bounds_unity": {"min": r4(U(mn)), "max": r4(U(mx))},
           "texel_density_px_per_m": 1024, "material_slots": slots,
           "unknown_slots": [s for s in slots if s not in MAT.CLASSES], "reference": refs, "parts": parts,
           "empties": empties, "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"),
           "open_edges": sum(p.open_edges for p in t.parts),
           "faces_under_0_01_mm2": sum(p.degenerate_faces for p in t.parts),
           "zero_area_faces": sum(1 for p in t.parts for f in p.obj.data.polygons if f.area < 1e-12),
           "notes": t.notes}
    out["status"] = STATUS[t.name]
    if t.name in ROUND3:
        out["round3_fixes"] = ROUND3[t.name]
    if t.tag == "Crowbar":
        out.update(tools_a.crowbar_numbers(t))
    return out


def measure(t, mn, mx):
    size = mx - mn
    m = {}
    if t.tag == "LockPick":
        pmn, pmx = C.bounds([t.picks[0].obj], inv=t.picks[0].obj.matrix_world.inverted())
        m["pick_l"] = round(pmx.y - pmn.y, 5)
        m["pick_t"] = t.checks["pick_t"]
        m["bok_t"] = t.checks["bok_t"]
        m["bok_w"] = t.checks["bok_w"]
        pose(t, "closed")
        cmn, cmx = C.bounds(C.meshes(t))
        m["case"] = r4((cmx.x - cmn.x, cmx.y - cmn.y, cmx.z - cmn.z))
        smn, smx = C.bounds([t.body.obj, t.lid.obj])
        m["case_shell"] = r4((smx.x - smn.x, smx.y - smn.y, smx.z - smn.z))
        pose(t, "rest")
    elif t.tag == "Crowbar":
        m["length"] = round(size.y, 4)
        m["af"] = t.checks["af"]
        m["mass"] = round(C.volume(C.meshes(t)) * 7850, 3)
    elif t.tag == "Torch":
        m["length"] = round(size.y, 4)
        m["head"] = round(size.x, 4)
        m["tube"] = 0.0228
    elif t.tag == "Drill":
        b = t.get("Base").obj
        bmn, bmx = C.bounds([b])
        m["base"] = (0.195, 0.070)       # housing and pole shoes; screw heads and the strap eye stand off it
        m["stroke"] = 0.135
        m["bit"] = tools_b.DIN338[0.008]
        m["overall"] = r4((size.x, size.y, size.z))
    elif t.tag == "Bits":
        m["bits"] = t.checks["bits"]
    elif t.tag == "Cutter":
        m["range"] = (0.065, 0.300)
        d = t.get("Disc").obj
        dmn, dmx = C.bounds([d])
        m["hole"] = round(dmx.x - dmn.x, 4)
    elif t.tag in ("CardL1", "CardL2"):
        c = t.get("Card").obj
        cmn, cmx = C.bounds([c], inv=c.matrix_world.inverted())
        m["card"] = (round(cmx.x - cmn.x, 5), round(cmx.y - cmn.y, 5), 0.00076)
        m["reel"] = 0.032
    elif t.tag.startswith("Bag"):
        if t.tag != "BagFolded":
            m["size"] = BAG.shape_size(t.shape if t.tag == "BagFull" else BAG.Shape("full"))
            m["volume"] = round(BAG.bag_volume(t), 4)
        else:
            m["size"] = None
            m["volume"] = None
    return m


def roundtrip(t, fbx, log, nested=True):
    """Import the FBX as Unity's axes would and compare the empties, every part's pivot and the mesh bounds with the
    rest pose. nested: the export kept the hierarchy and did not bake the axis conversion."""
    pose(t, "rest")
    place(t, Matrix.Identity(4))
    want_e = {e["name"]: e["obj"].matrix_world.translation.copy() for e in t.empties}
    hidden = [p.obj for p in t.parts if p.hidden]
    want_mn, want_mx = C.bounds(C.meshes(t, visible_only=False))
    want_p = {p.obj.name: p.obj.matrix_world.copy() for p in t.parts}
    want_par = {p.obj.name: (p.parent_part.obj.name if p.parent_part else t.name) for p in t.parts}
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=not nested)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    got_e = {o.name.split(".")[0]: o.matrix_world.translation.copy() for o in new if o.type == "EMPTY"}
    meshes = [o for o in new if o.type == "MESH"]
    gmn, gmx = C.bounds(meshes)
    dev_b = max(max(abs(a - b) for a, b in zip(gmn, want_mn)), max(abs(a - b) for a, b in zip(gmx, want_mx)))
    dev_e = max([(got_e[k] - v).length for k, v in want_e.items() if k in got_e] or [0.0])
    missing = [k for k in want_e if k not in got_e]
    got_p = {o.name.split(".")[0]: o for o in meshes}
    dev_p, dev_r, parents_ok = 0.0, 0.0, True
    for k, mw in want_p.items():
        o = got_p.get(k)
        if o is None:
            missing.append(k)
            continue
        dev_p = max(dev_p, (o.matrix_world.translation - mw.translation).length)
        q = o.matrix_world.to_3x3().normalized() @ mw.to_3x3().normalized().inverted()
        dev_r = max(dev_r, math.degrees(q.to_quaternion().angle))
        par = o.parent.name.split(".")[0] if o.parent else None
        if nested and par != want_par[k]:
            parents_ok = False
    has_wear = all(len(o.data.color_attributes) > 0 for o in meshes)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    res = {"mode": "nested" if nested else "flat", "objects": len(new), "meshes": len(meshes),
           "mesh_bounds_max_dev_mm": round(dev_b * 1000, 3), "empties_max_dev_mm": round(dev_e * 1000, 3),
           "part_pivots_max_dev_mm": round(dev_p * 1000, 3), "part_rotation_max_dev_deg": round(dev_r, 3),
           "hierarchy_kept": parents_ok if nested else False, "wear_vertex_colours": has_wear,
           "missing": missing,
           "ok": dev_b < 0.0005 and dev_e < 0.0005 and dev_p < 0.0005 and dev_r < 0.05 and not missing and
           (parents_ok or not nested)}
    log(f"  fbx round trip {t.name}: {res}")
    return res


def material_table():
    rows = {}
    for name, spec in MAT.TOOL_CLASSES.items():
        luma = MAT.albedo_luma(spec["albedo"])
        rows[name] = {"albedo": spec["albedo"], "metallic": spec["metallic"], "smoothness": spec["smooth"],
                      "luma_srgb": luma, "albedo_rule_40_235": True if spec["metallic"] >= 1.0 else 40 <= luma <= 235,
                      "unity": spec["unity"]}
    return rows


# How the batch ends (docs/art-review/Batch08_ToolsGear.md, round 2) and what round 3 did to each model.
PLACEHOLDER = "in-repo placeholder, rebuild as its own batch"
STATUS = {
    "SM_Tool_LockPick_Set": "small fixes of the round 2 review done (round3_fixes); no reviewer round, shown to Jayme",
    "SM_Tool_Crowbar_A": "small fixes of the round 2 review done (round3_fixes); no reviewer round, shown to Jayme",
    "SM_Tool_GlassCutter_A": "small fixes of the round 2 review done (round3_fixes); no reviewer round, shown to Jayme",
    "SM_Tool_Drill_Mag_A": "approved in round 2; the review's notes carried in round3_fixes",
    "SM_Tool_Drill_Bits_A": "approved in round 2; the review's notes carried in round3_fixes",
    "SM_Tool_KeyCard_L1": "approved in round 2; the review's note carried in round3_fixes (review material only)",
    "SM_Tool_KeyCard_L2": "approved in round 2",
    "SM_Gear_Torch_A": "approved in round 1",
    "SM_Gear_Bag_Folded": PLACEHOLDER,
    "SM_Gear_Bag_Open": PLACEHOLDER,
    "SM_Gear_Bag_Full": PLACEHOLDER,
}
ROUND3 = {
    "SM_Tool_Crowbar_A": [
        "chisel: one straight wedge 48 mm long from the 16 mm bar to a 1.8 mm edge, 25 mm wide at the edge, the ground "
        "bevel its last 12 mm; the width never shrinks toward the bar (no waist); numbers under chisel_* in this entry",
        "claw: the tines taper straight to their tips over the last 30 mm, ends rounded 3 mm in plan; nail slot unchanged",
        "no Stainless_Brushed patches on the bar: bare steel is the wear mask's fourth value (Wear alpha), solid on the "
        "bevel and the tips, fading over 5 to 10 mm into scratches along the bar that end 40 to 60 mm back; chips on the "
        "arrises only; the grime mask in the bend (the mottle) removed",
    ],
    "SM_Tool_LockPick_Set": [
        "each case half is one closed soft shell: panel crowned 2.6 mm above an 8 mm binding, convex side walls (1.2 mm "
        "of belly), 13 mm corners in 8 segments; closed thickness 23 mm (was 30)",
        "coil zip on both tapes: a 2.5 mm bead each (slot Zip_Coil, rib every 1.25 mm along U, UVs along the chain); the "
        "square blocks are gone",
        "the four outer corners rubbed pale (Wear alpha), patches of about 9 mm on both halves",
        "handles: eight real ribs, 0.5 mm deep at a 3 mm pitch, under the thumb; the handle loops moved to the smooth "
        "tail of the handles so the ribs show; Rubber_Grip stipple 0.1 mm at 0.5 mm",
    ],
    "SM_Tool_GlassCutter_A": [
        "suction cup: smooth rubber on its own slot Rubber_Smooth, no stipple, a fifth of the dust mask",
        "knob: 28 segments round, 12 profile rings, 25 mm across",
        "_cut_34 re-shot with the disc 1 mm off the studio floor (review only)",
    ],
    "SM_Tool_Drill_Mag_A": [
        "'18V 9000N' back on the rating plate, printed as glyph faces (16 segments round a curve)",
        "carry handle: a round bar, 8 segments per 90 degree bend, smooth shaded",
        "column housing: a split line up both sides, four screw bosses on the control side",
        "chuck key holes: three real 6 mm blind holes",
        "gearbox: the white pointer and the two white speed marks removed (the pointer is a rib of the knob's finish)",
        "to stay inside 8,000 triangles: no chamfers on the dovetail, the battery rail, the slide plate and gibs, the "
        "brush caps and the spindle nose (hidden or under a millimetre)",
    ],
    "SM_Tool_Drill_Bits_A": [
        "'CARBIDE TIPPED 6-13' back on the lid label, printed as glyph faces",
        "shank sizes etched 2.5 mm high, with their decimal point",
    ],
    "SM_Tool_KeyCard_L1": [
        "wear blotches at half contrast: Card_PVC takes the new 'card' wear profile (review material; the mesh and its "
        "FBX are unchanged). The level 2 card's face uses the same class",
    ],
    "SM_Gear_Torch_A": ["none to the model; its two buttons are Rubber_Grip and take the finer stipple (review material)"],
}
HOW_IT_ENDS = {
    "ready": ["SM_Gear_Torch_A", "SM_Tool_KeyCard_L1", "SM_Tool_KeyCard_L2", "SM_Tool_Drill_Mag_A", "SM_Tool_Drill_Bits_A"],
    "small fixes done in round3_fixes, to Jayme without a reviewer round": ["SM_Tool_Crowbar_A", "SM_Tool_LockPick_Set",
                                                                            "SM_Tool_GlassCutter_A"],
    PLACEHOLDER: ["SM_Gear_Bag_Folded", "SM_Gear_Bag_Open", "SM_Gear_Bag_Full"],
}

DECISIONS = [
    "Tool list from the code, not the brief: ToolCatalog has LockPick, Crowbar, Drill, GlassCutter; Inventory adds key "
    "cards (levels), the safe code (knowledge) and load (bags, Loot.load). Built: those four tools, the drill's bit case, "
    "both key cards, the loot bag in three states, and the torch (ART_PIPELINE batch 8 lists it; the code has no player "
    "torch, GDD 12 question 2 is open). Left out: gloves (nothing in the GDD or code; ruled right, they belong to the "
    "first-person arms), a safe-code object (knowledge; the note is a batch 05 / ArtPass paper prop).",
    "Round 2 (review of round 1, docs/art-review/Batch08_ToolsGear.md): detail and finish reworked on every model but the "
    "approved torch; the concept choices (pick profiles, magnetic drill, compass cutter, key card system, bag size) kept.",
    "A working crew's kit: wear is a vertex colour mask 'Wear' exported with each FBX (R chips and scuffs on struck, "
    "levered and dropped edges, G hand polish where the grips are, B dust and swarf), written per tool from where hands "
    "and work put it; the Unity materials read it over a tiling chip texture, the review materials show it (with a "
    "bevel edge mask standing in for the curvature map). The torch is approved and has no wear (not touched).",
    "Forms from real outlines and sections: the crowbar is one forged sweep (hex, gooseneck, claw lens, chisel wedge) "
    "with the nail slot and the 600 stamp cut by booleans; twist drills from a two-flute section with margins and web; "
    "the bag a shell on a superellipse section with sewn webbing; the pick handles a ribbed rounded section.",
    "Lock pick set: four handled picks (short hook, deep hook, half diamond, city rake) and two tension tools (bottom-of-"
    "keyway L, top-of-keyway flat bar) in a soft zip wallet.",
    "Crowbar: a 600 mm forged hex wrecking bar: forces a door's latch gap and smashes laminated glazing (GlassPane: "
    "crowbar only). The review's V slot ('2 to 3 mm at the tips, opening to 10 mm over 35 mm') is read as a real nail "
    "slot: 10 mm at the tips narrowing to a 2.5 mm throat 35 mm back.",
    "Safe drill: a cordless magnetic drill on its own permanent-magnet base, rack-and-pinion feed, 13 mm keyed chuck, "
    "carbide-tipped 8 mm twist drill, slide-on 18 V pack. In the in-use set it drills on the lock side 81 mm from the dial "
    "(Unity y 1.32, z 13.17), not at ArtPass.DrillScars (face centre, 1.25 m): level ticket to move that point there. A "
    "25 mm ratchet strap round the safe through the base's strap eye is set dressing of the in-use set, not part of the "
    "drill model.",
    "Glass cutter: a compass circle cutter, shown on the basement window's 4 mm float pane: a one-sided circle cut "
    "cannot release a laminated (PVB) pane and GlassPane refuses the cutter there (design ticket from the review: GDD 8 "
    "and the loadout tooltip must say 'not laminated glass', or the panes change). Hole 180 mm beside the casement handle.",
    "Key cards: ISO ID-1 PVC cards told apart by band colour (KeyCard1 green, KeyCard2 red), the numeral, and carrier "
    "(level 1 slot-punched on a lanyard with a breakaway clip; level 2 in a rigid holder on a belt reel). Never colour "
    "alone (UI rule 8). No company name or logo. Print at 16 or more segments per curve.",
    "Loot bag: a 95 L duffel holdall (711 x 406 x 406 mm class); one pattern in three states. The whole L1 take (79.5 L "
    "of loot boxes) fits.",
    "Torch: approved in round 1 and not touched in round 2 apart from its Use_Point note and the material renames the "
    "class rulings force on its slots (Tool_Steel to Stainless_Brushed, Led_Phosphor to Emissive). The optional worn "
    "anodising was not done (instruction: do not touch the torch).",
    "Grips and working ends are empties named Grip_R, Grip_L, Use_Point; in the pick set each carries its part's name "
    "(Grip_R_HookShort, Use_Point_BOK...). Extra empties: Mount_Point (drill magnet face: Unity -y normal), Pivot (cutter "
    "cup centre), Use_Point_Claw (crowbar), Belt_Clip (level 2 reel), Strap_Ring_* (bag D-rings).",
    "Materials, as ruled: kept Paint_Tool_Black (+ Paint_Tool_Black_Worn), Anodised_Black, Aluminium_Cast, Plastic_Mid, "
    "Card_PVC, Rubber_Grip (stipple), Nylon_Webbing (1 mm rib, lifted to charcoal), Fabric_Nylon (0.5 mm basket weave); "
    "Tool_Steel_Dark now a dielectric coating; Tool_Steel merged into Stainless_Brushed, Card_Print_Ink into "
    "Plastic_Dark, Led_Phosphor into the ART_BIBLE 4 Emissive class; Card_Print_Green / _Red map to M_KeyCard1 / 2. New: "
    "Fabric_Ballistic (base panel, a step darker) and Fabric_Lining (a step lighter). Lens and disc use Glass_Laminated.",
    "Print and lettering (cards, rod scale, bit sizes, rating lines) are geometry: raised 0.1 mm or sunk by booleans; "
    "the pipeline has no texture step yet.",
    "FBX: nested hierarchy (each part under the part it rides on) without bake_space_transform: the axis conversion "
    "sits on the root object only. The round trip re-imports every model and checks mesh bounds, empties, part pivots, "
    "rotations and parents: all 11 pass at 0.0 mm, so the flat export of round 1 is gone.",
    "LODs (ART_BIBLE 7) for the models above 0.3 m: crowbar, drill, the three bags and the level 1 card with its "
    "lanyard: <name>_LOD1.fbx (50 %) and _LOD2.fbx (25 %), the visible parts joined in the rest pose and decimated.",
    "Views: _fp keeps the player camera (1.65 m eye, 75 degree vertical field, true size); _vm is a viewmodel camera "
    "proposal (grip 0.32 m from the eye, 52 degree vertical field, the same hold): design ticket, the numbers are not "
    "fixed. _detail views at 0.3 m (0.11 to 0.4 m for the extra details).",
    "Round 3 (the remaining change lists of the round 2 review, no reviewer round): per model under 'round3_fixes' in "
    "its entry, and 'status' says how each model ends. The three bags are not touched: in-repo placeholder, to be "
    "rebuilt as their own batch; their FBX files are those of round 2.",
    "Round 3, open points decided as the real object would be: (1) the lettering on the drill's rating plate and the "
    "bit case label is printed, not raised: glyph faces cut into the plate's own top face, which is what a rating "
    "plate and a label are and what keeps both models inside 8,000 triangles; (2) the drill housing's split is the "
    "plane between its front and rear shell, so the line runs up both sides, and the four bosses sit on the control "
    "side the review looked at; (3) the lock pick wallet's zip stops at the corners by the spine, as a wallet's does; "
    "(4) the crowbar is levered with its offset chisel diving into the latch gap and its flat face on the leaf edge; "
    "(5) the pick handles' ribs sit under thumb and finger and the loops hold the smooth tail.",
    "Night in-use shots: the L1 building with the review night key (ART_BIBLE 5.2 via drylib.level_l1) at the fixed night "
    "exposure +3.42; where a burglar would have no other light the player's torch adds a spot from beside the camera "
    "(the torch is not in the code: these shots assume a design decision not yet made).",
]

INTEGRATION = [
    "FBX per model with its hierarchy kept: root empty (the model name), each part under the part it rides on (as in "
    "metrics.json 'parent'), pivots on the real axes, empties for grips and working ends. Import with the batch 01/02 "
    "axis settings and Unity's 'Bake Axis Conversion' off (the conversion is on the root). Motion axes in metrics.json "
    "are Unity root-local, positive by Unity's left-hand rule.",
    "Vertex colours 'Wear' (R chips, G polish, B dust) on every exported mesh: keep 'Import vertex colours' on. "
    "Round 3: alpha is 1 - 'worn through' (the crowbar's bare steel at both ends, the lock pick wallet's rubbed "
    "corners); it is 1 on every other mesh.",
    "Round 3, new slots: Rubber_Smooth (the glass cutter's suction cup: Rubber_Grip without the stipple normal) and "
    "Zip_Coil (the lock pick wallet's coil chain: a rib normal along U at a 1.25 mm pitch; those faces' UV0 has u in "
    "metres along the chain, not the box projection). Printed lettering (drill plate, bit case label) is faces in "
    "Plastic_Dark or Plastic_White inside the plate's top face: no decal, nothing coplanar.",
    "The three bags are in-repo placeholders (status in each entry): usable from 1.5 m, to be replaced by their own batch.",
    "LOD1 and LOD2 are separate FBX files of one static mesh each: put them in the LODGroup under the model's root.",
    "GlassCutter_A: Disc is hidden in the rest pose; show it when the cut completes and move it with the cup. Cup_Lever "
    "is the vacuum cam (0 holding, 95 released).",
    "KeyCard_L2: Cord scales along its axis with CardHolder's translation (0.02 to 0.60 m).",
    "Bag_Open / Bag_Full / Bag_Folded share one pattern; encumbrance stays in code (Inventory.Load).",
    "Torch: not in ToolCatalog. If the player gets a torch (GDD 12 question 2), Use_Point is the spot light origin, the "
    "beam along Unity +z; the Emissive slot is the LED, on with the torch.",
]


# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    sets_only = "--sets-only" in argv
    studio_only = "--studio-only" in argv
    use_only = argv[argv.index("--use") + 1].split(",") if "--use" in argv else None
    fixes = "--fixes" in argv
    out_name = argv[argv.index("--out") + 1] if "--out" in argv else f"round{round_no}"
    out = os.path.join(REPO, "Builds", "art-review", BATCH, out_name)
    os.makedirs(out, exist_ok=True)
    logf = open(os.path.join(out, "build.log"), "a", encoding="utf-8")
    t0 = time.time()

    def log(msg):
        line = f"[{time.time() - t0:7.1f}s] {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    materials = MAT.build_all()
    MAT.build_tool_details(materials)
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    tools = build_tools()
    # round 3: 'worn through' (the Wear alpha): bare steel in scratches along the crowbar, fabric rubbed pale
    bar = next(t for t in tools if t.tag == "Crowbar")
    MAT.add_worn_through(materials[C.PTBW], "paint", C.crowbar_streaks(tools_a.CB_R, bar.shank + 0.006, tools_a.CB_OFFSET))
    for name in (C.FN, C.NW):
        MAT.add_worn_through(materials[name], "fabric")
    for t in tools:
        C.realize(t, coll, materials)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    metrics, trips = {}, {}
    for t in tools:
        pose(t, "rest")
        place(t, Matrix.Identity(4))
        fbx = C.export_tool(t, export_dir, nested=True)
        trip = roundtrip(t, fbx, log, nested=True)
        if not trip["ok"]:
            log(f"  {t.name}: nested export failed the round trip, falling back to the flat export")
            pose(t, "rest")
            place(t, Matrix.Identity(4))
            fbx = C.export_tool(t, export_dir, nested=False)
            flat = roundtrip(t, fbx, log, nested=False)
            flat["nested_attempt"] = trip
            trip = flat
        trips[t.name] = trip
        pose(t, "rest")
        place(t, Matrix.Identity(4))
        metrics[t.name] = tool_metrics(t, fbx)
        if t.lods:
            metrics[t.name]["lods"] = [dict(d, fbx=os.path.relpath(d["fbx"], REPO).replace("\\", "/"))
                                       for d in C.export_lods(t, export_dir)]
        e = metrics[t.name]
        log(f"{t.name}: {e['triangles']} tris, size {e['size_unity']}, slots {e['material_slots']}, open edges "
            f"{e['open_edges']}, small {e['faces_under_0_01_mm2']}, zero-area {e['zero_area_faces']}, refs "
            f"{[(r['what'], r.get('deviation_pct')) for r in e['reference']]}")
    for t in tools:
        metrics[t.name]["fbx_round_trip"] = trips[t.name]
        metrics[t.name]["fbx_hierarchy"] = trips[t.name]["mode"]
    extra = {"decisions": DECISIONS, "integration": INTEGRATION, "materials_added": material_table(),
             "exposure_fixed": EXPOSURE, "how_the_batch_ends": HOW_IT_ENDS}
    views = {}
    for t in tools:
        if t.tag == "Cutter":
            glass_edges(t.get("Disc").obj, materials)
    if fixes and not no_render:
        device = R.setup_cycles(scene, samples=96)
        log(f"cycles device {device}")
        studio_coll, cove, lights = RV.studio(scene, materials)
        R.world(scene, "#9A9A9A", 0.35)
        for t in tools:
            if t.tag in FIX_TAGS and (only is None or t.name in only):
                views[t.name] = fix_views(scene, t, tools, out, log, cove, lights)
        if only is None:
            extra["contact_sheet"] = contact_sheet(scene, tools, metrics, materials, out, log, cove, lights)
            extra["loadout_layout"] = layout(scene, tools, materials, out, log, cove, lights)
            studio_coll.hide_render = True
            extra["in_use"] = render_use(scene, tools, materials, out, log, use_only or FIX_USE)
    elif not no_render:
        device = R.setup_cycles(scene, samples=96)
        log(f"cycles device {device}")
        studio_coll, cove, lights = RV.studio(scene, materials)
        R.world(scene, "#9A9A9A", 0.35)
        if not sets_only:
            sel = [t for t in tools if only is None or t.name in only]
            for t in sel:
                show(tools, [t])
                v = {}
                states = [("", "rest")]
                if t.tag == "LockPick":
                    states = [("_closed", "closed"), ("_open", "open")]
                if t.tag == "Bits":
                    states = [("", "rest"), ("_open", "open")]
                if t.tag == "Drill":
                    states = [("", "rest"), ("_fed", "fed")]
                if t.tag == "Cutter":
                    states = [("", "rest"), ("_cut", "use")]
                for tag, st in states:
                    pose(t, st)
                    studio_place(t)
                    v["three_quarter" + tag] = three_quarter(scene, t, out, log, cove, lights, tag)
                place(t, Matrix.Identity(4))
                v["first_person"] = first_person(scene, t, out, log, cove, lights)
                v["viewmodel"] = viewmodel(scene, t, out, log, cove, lights)
                v["detail"] = detail(scene, t, out, log, cove, lights)
                if t.tag == "Crowbar":
                    v["detail_claw"] = detail(scene, t, out, log, cove, lights, name=t.name + "_detail_claw",
                                              empty="Use_Point_Claw", direction=(-0.55, 0.55, 0.62))
                if t.tag == "Cutter":
                    v["detail_turret"] = detail(scene, t, out, log, cove, lights, name=t.name + "_detail_turret",
                                                direction=(0.65, -0.55, 0.30), dist=0.11, lift=0.010)
                if t.tag == "Drill":
                    v["detail_chuck"] = detail(scene, t, out, log, cove, lights, name=t.name + "_detail_chuck",
                                               direction=(0.55, 0.75, -0.40), dist=0.20, lift=0.086)
                    v["detail_base"] = detail(scene, t, out, log, cove, lights, name=t.name + "_detail_base",
                                              empty="Mount_Point", direction=(0.75, 0.25, 0.75), dist=0.40, lift=0.03)
                if t.tag == "Drill":
                    v["detail_controls"] = detail(scene, t, out, log, cove, lights, name=t.name + "_detail_controls",
                                                  empty="Grip_R", direction=(0.9, -0.3, 0.3), dist=0.45)
                C.reset(t)
                place(t, Matrix.Identity(4))
                views[t.name] = v
            if only is None:
                extra["contact_sheet"] = contact_sheet(scene, tools, metrics, materials, out, log, cove, lights)
                extra["loadout_layout"] = layout(scene, tools, materials, out, log, cove, lights)
        if only is None and not studio_only:
            studio_coll.hide_render = True
            extra["in_use"] = render_use(scene, tools, materials, out, log, use_only)
    mpath = os.path.join(out, "metrics.json")
    if os.path.isfile(mpath) and (only or sets_only or studio_only or use_only):
        old = json.load(open(mpath, encoding="utf-8"))
        merged = old.get("views", {})
        merged.update(views)
        views = merged
        for k in ("contact_sheet", "loadout_layout", "in_use"):
            if k in old and k not in extra:
                extra[k] = old[k]
        if use_only and "in_use" in old:
            m2 = old["in_use"]
            m2.update(extra["in_use"])
            extra["in_use"] = m2
    RV.write_metrics(mpath, BATCH, round_no, metrics, views, extra)
    for o in scene.objects:
        o.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"), compress=True)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


if __name__ == "__main__":
    main()
