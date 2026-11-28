"""Batch 04, security devices and light fittings of L1 (docs/ART_PIPELINE.md 5): alarm panel, contacts, glass-break
detectors, PIR heads, cameras, fuse box, bell box; exit signs, downlights, the security downlight, battens, display
LED profiles. Rigged models (drylib.rig): every part the game moves or switches is its own mesh on its own pivot.

    blender.exe --background --factory-startup --python Art/Blender/Batch04_SecurityFittings/build.py -- --round 1
    options: --no-render, --only <name,...>, --sets-only, --studio-only, --views <set view,...>
    detached: powershell -File Art/Blender/Batch04_SecurityFittings/run.ps1 -Arguments "--round 1"

Data from JewellerBuilder (BuildProps 'Fuse Box', AddCamera, DayLights), SecurityPass (ZoneTable, 'Alarm Panel'),
LightingPass (fittings, exit signs, bell box, strobe, Panel LED), Art/Export/level_door_refit.json (batch 02 placements)
and ModelPass (batch 01 placements).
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
sys.path.insert(0, HERE)

import common as C                     # noqa: E402
from common import REPO, RG            # noqa: E402
import alarm                           # noqa: E402
import fittings                        # noqa: E402
import power                           # noqa: E402
from drylib import geo                 # noqa: E402
from drylib import level_l1 as L1      # noqa: E402
from drylib import materials as MAT    # noqa: E402
from drylib import render as R         # noqa: E402
from drylib import review as RV        # noqa: E402

BATCH = "Batch04_SecurityFittings"
EXPOSURE = {"day": 1.42, "night": 3.42}  # the pipeline's fixed exposure (batch 01 round 2)
# Round 2 (review B1): every emitter renders at its game (Unity HDR) strength, materials_added lit.strength, under the
# fixed exposure; where it blooms or clips, that is the information.
EMIT_REVIEW = {"studio": 1.0, "day": 1.0, "night": 1.0}
EMIT_GAIN = {}
BAND = {("public", "day"): (0.16, 0.24), ("public", "night"): (0.04, 0.08), ("staff", "day"): (0.12, 0.20),
        ("staff", "night"): (0.02, 0.05), ("dark", "day"): (0.02, 0.05), ("dark", "night"): (0.02, 0.05),
        ("street", "day"): (0.20, 0.28), ("street", "night"): (0.05, 0.09)}
DETAIL_FOV = 28.0
U = geo.blender_to_unity


def r4(v):
    return [round(float(x), 4) for x in v]


def build_rigs():
    return [alarm.alarm_panel(), power.fuse_box(), power.camera(), alarm.glass_break(), alarm.pir(), alarm.bell_box(),
            alarm.contact_window(), alarm.contact_hatch(), fittings.exit_sign(), fittings.downlight_showroom(),
            fittings.downlight_security(), fittings.batten(), fittings.led_profile_window(), fittings.led_strip_island()]


# ---------------------------------------------------------------- poses and emitters

def set_emit(objs_parts, materials, on):
    """objs_parts: [(object, part)]: switch an emitter part's object to the lit copy of its class (object-level slot,
    so instances sharing a mesh can differ) or back to the unlit class."""
    for o, p in objs_parts:
        if not p.emitter:
            continue
        slot = p.emitter["slot"]
        if not o.material_slots:
            continue
        on = on or bool(p.emitter.get("always_lit"))
        lit = p.emitter.get("lit") or slot
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = materials[lit + "__on" if on else slot]


def head_matrix(yaw, pitch):
    return Matrix.Rotation(-math.radians(yaw), 4, "Z") @ Matrix.Rotation(-math.radians(pitch), 4, "X")


def pose(rig, state, materials, objs=None):
    """Pose the rig's own objects (or an instance's: objs maps part short name -> object) for a state."""
    st = rig.states.get(state, {})
    get = (lambda p: p.obj) if objs is None else (lambda p: objs[p.short])
    for p in rig.parts:
        o = get(p)
        o.matrix_basis = p.rest.copy()
    for name, val in st.get("pose", {}).items():
        p = rig.get(name)
        o = get(p)
        if isinstance(val, tuple):
            o.matrix_basis = p.rest @ head_matrix(*val)
        else:
            o.matrix_basis = p.rest @ Matrix.Rotation(math.radians(val), 4, Vector(p.motion["axis"]))
    emit = st.get("emit", {})
    for p in rig.parts:
        if p.emitter:
            set_emit([(get(p), p)], materials, emit.get(p.short, False))
    bpy.context.view_layer.update()


# ---------------------------------------------------------------- metrics

def measures(rig):
    """Reference measurements from the mesh (core bounds in the model frame) where the part is clean, else the
    authored figure (marked)."""
    def cb(*names):
        boxes = [RG.core_box(rig.get(n)) for n in names]
        boxes = [b for b in boxes if b]
        mn = Vector((min(b[0].x for b in boxes), min(b[0].y for b in boxes), min(b[0].z for b in boxes)))
        mx = Vector((max(b[1].x for b in boxes), max(b[1].y for b in boxes), max(b[1].z for b in boxes)))
        return mx - mn
    m, how = {}, {}
    t = rig.tag
    if t == "AlarmPanel":
        b, l = cb("Body"), cb("Body", "Lid")
        m["body"] = (round(b.x, 4), round(b.z, 4), round(l.y, 4))
        lid = cb("Lid")
        m["lid"] = (round(lid.x, 4), round(lid.z, 4))
        m["battery"] = tuple(round(v, 4) for v in rig.checks["battery"])
        how = {"body": "mesh: Body core (W, H), Body + Lid core (D)", "lid": "mesh: Lid core", "battery": "as authored"}
    elif t == "FuseBox":
        b = cb("Body", "Door")
        m["box"] = (round(b.z, 4), round(b.x, 4), round(b.y, 4))
        m["module"] = rig.checks["module"]
        m["trunking"] = rig.checks["trunking"]
        m["plate"] = rig.checks["plate"]
        how = {"box": "mesh: Body + Door core (H, W, D)", "module": "as authored (layout pitch)",
               "trunking": "as authored", "plate": "as authored"}
    elif t == "Camera":
        h = cb("Head")
        m["length"] = round(h.y, 4)
        m["drop"] = rig.checks["drop"]
        how = {"length": "mesh: Head core along y (housing, rear cap to bezel)", "drop": "as authored (flange to pivot)"}
    elif t in ("GlassBreak",):
        b = cb("Body")
        m["size"] = (round(b.x, 4), round(b.z, 4), round(b.y, 4))
        how = {"size": "mesh: Body core (W, H, D)"}
    elif t == "PIR":
        b = cb("Body")
        m["size"] = (round(b.x, 4), round(b.z, 4), round(b.y, 4))
        how = {"size": "mesh: Body core (W, H, D)"}
    elif t == "BellBox":
        b = cb("Base")
        m["size"] = (round(b.z, 4), round(b.x, 4), round(b.y - 0.002, 4))
        how = {"size": "mesh: Base core (H, W); D to the cover front without the 2 mm legend panel"}
    elif t == "ContactWindow":
        b = cb("Switch")
        m["switch"] = (round(b.z, 4), round(b.x, 4), round(b.y, 4))
        m["gap"] = 0.015
        how = {"switch": "mesh: Switch core (L, W, H)", "gap": "as authored (switch face to magnet face)"}
    elif t == "ContactHatch":
        b = cb("Switch")
        m["switch"] = (round(0.080, 4), round(b.z, 4), round(b.y, 4))
        how = {"switch": "body 80 as authored (the core includes the fixing lugs); H, D from the mesh"}
    elif t == "ExitSign":
        b = cb("Body", "Legend")
        m["size"] = (round(b.x, 4), round(b.z, 4), round(cb("Body").y, 4))
        how = {"size": "mesh: Body core"}
    elif t in ("Downlight", "DownlightSec"):
        b = cb("Body")
        m["size"] = (round(b.x, 4), round(b.z, 4))
        how = {"size": "mesh: Body core"}
    elif t == "Batten":
        b, d = cb("Body"), cb("Diffuser")
        m["body"] = (round(b.y, 4), round(b.x, 4))
        m["depth"] = round(cb("Body", "Diffuser").z, 4)
        m["diffuser"] = (round(d.y, 4), round(d.x, 4))
        how = {"body": "mesh: Body core (L, W)", "depth": "mesh: Body + Diffuser", "diffuser": "mesh (L, W)"}
    elif t == "LEDWindow":
        b = cb("Body", "Diffuser")
        m["section"] = (round(b.y, 4), round(b.z, 4))
        m["length"] = round(cb("Body").x, 4)
        how = {"section": "mesh: profile and diffuser core (W, H)", "length": "mesh (without the end caps)"}
    elif t == "LEDIsland":
        m["length"] = round(cb("Body", "Diffuser").x, 4)
        how = {"length": "mesh"}
    return m, how


def reference_table(rig):
    meas, how = measures(rig)
    out = []
    for r_ in rig.reference:
        e = dict(r_)
        key = e.pop("key")
        mv = meas.get(key)
        e["measured"] = mv
        e["measured_how"] = how.get(key)
        a = r_["ref_m"] if isinstance(r_["ref_m"], (list, tuple)) else [r_["ref_m"]]
        b = mv if isinstance(mv, (list, tuple)) else [mv]
        if mv is not None:
            dev = [round(100 * (bb - aa) / aa, 2) for aa, bb in zip(a, b)]
            e["deviation_pct"] = dev
            e["within_3pct"] = all(abs(d) <= 3.0 for d in dev)
        out.append(e)
    return out


def rig_metrics(rig, fbx, trip, lods):
    RG.reset(rig)
    rig.root.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    ms = RG.meshes(rig, visible_only=False)
    mn, mx = RG.bounds(ms)
    tri = RG.tris(ms)
    budget = 8000 if rig.kind == "hero" else 3000
    parts, slots = [], []
    for p in rig.parts:
        o = p.obj
        e = {"name": o.name, "short": p.short, "parent": p.parent_part.obj.name if p.parent_part else rig.name,
             "role": p.role, "triangles": RG.tris([o]), "slots": list(p.slots), "open_edges": p.open_edges,
             "faces_under_0_01_mm2": p.degenerate_faces, "hidden_at_rest": p.hidden,
             "pivot_unity_local": r4(U(o.matrix_world.translation))}
        if p.motion:
            mo = dict(p.motion)
            if "axis" in mo:
                mo["axis_unity_local"] = r4(U(Vector(mo.pop("axis"))))
            e["motion"] = mo
        if p.emitter:
            e["emitter"] = p.emitter
        cbx = RG.core_box(p)
        if cbx:
            e["core_box_unity"] = {"min": r4(U(cbx[0])), "max": r4(U(cbx[1]))}
        parts.append(e)
        for s in p.slots:
            if s not in slots:
                slots.append(s)
    empties = [{"name": em["name"], "parent": em["parent"].obj.name if em["parent"] else rig.name,
                "unity_local": r4(U(em["obj"].matrix_world.translation)), "note": em["note"]} for em in rig.empties]
    entry = {
        "role": rig.role, "kind": rig.kind, "triangles": tri, "budget": budget, "within_budget": tri <= budget,
        "size_unity": r4(U(mx - mn)), "bounds_unity": {"min": r4(U(mn)), "max": r4(U(mx))},
        "texel_density_px_per_m": 1024, "material_slots": slots,
        "unknown_slots": [s for s in slots if s not in MAT.CLASSES], "reference": reference_table(rig),
        "builder": rig.builder, "parts": parts, "empties": empties,
        "pivot": "root at the placement; see each part's pivot_unity_local (model frame, Unity axes)",
        "placements": rig.placements, "states": {k: {kk: vv for kk, vv in v.items()} for k, v in rig.states.items()},
        "fbx": os.path.relpath(fbx, REPO).replace("\\", "/"), "fbx_round_trip": trip,
        "open_edges": sum(p.open_edges for p in rig.parts),
        "faces_under_0_01_mm2": sum(p.degenerate_faces for p in rig.parts),
        "zero_area_faces": sum(1 for p in rig.parts for f in p.obj.data.polygons if f.area < 1e-12),
        "notes": rig.notes,
        "printed_text": getattr(rig, "printed", []),
    }
    for k in ("optics", "devices", "m7_note"):
        if getattr(rig, k, None) is not None:
            entry[k] = getattr(rig, k)
    if rig.tag == "PIR":
        entry["level"] = "M7 (the level that arms interior motion); not placed in level 1, in no level 1 set view"
    if lods:
        entry["lods"] = [dict(d, fbx=os.path.relpath(d["fbx"], REPO).replace("\\", "/")) for d in lods]
    else:
        entry["lods"] = []
        entry["lod_rule"] = ("one LOD: largest side under 0.3 m (ART_BIBLE 7)" if max(mx - mn) < 0.3 else
                             "one LOD: under 100 triangles, a decimated level would save nothing")
    if rig.footprint is not None:
        fmn, fmx = Vector(rig.footprint[0]), Vector(rig.footprint[1])
        boxes = [RG.core_box(p) for p in rig.parts if not p.hidden]
        boxes = [b for b in boxes if b]
        cmn = Vector((min(b[0].x for b in boxes), min(b[0].y for b in boxes), min(b[0].z for b in boxes)))
        cmx = Vector((max(b[1].x for b in boxes), max(b[1].y for b in boxes), max(b[1].z for b in boxes)))
        dev = max(max(abs(a - b) for a, b in zip(cmn, fmn)), max(abs(a - b) for a, b in zip(cmx, fmx)))
        beyond = max(max(fmn[i] - mn[i], mx[i] - fmx[i], 0.0) for i in range(3))
        entry["footprint"] = {"builder": rig.builder, "unity_min": r4(U(fmn)), "unity_max": r4(U(fmx)),
                              "core_max_deviation_mm": round(dev * 1000, 2), "beyond_footprint_mm": round(beyond * 1000, 2),
                              "match": dev <= geo.FOOTPRINT_TOL}
    else:
        entry["footprint"] = {"builder": rig.builder, "match": None,
                              "note": "no box the model is built in: real dimensions win, see decisions and integration"}
    return entry


# ---------------------------------------------------------------- instances (studio copies and the set)

def instance(rig, coll, name, mw):
    """A copy of the rig's hierarchy sharing its meshes: {short: object}, root."""
    root = bpy.data.objects.new(name, None)
    coll.objects.link(root)
    root.matrix_world = mw
    made = {}
    for p in rig.parts:
        o = bpy.data.objects.new(f"{name}_{p.short}", p.obj.data)
        coll.objects.link(o)
        par = made[p.parent_part.short] if p.parent_part is not None else root
        o.parent = par
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = p.rest.copy()
        o.hide_render = p.hidden
        made[p.short] = o
    bpy.context.view_layer.update()
    return made, root


def placement_matrix(pl):
    return Matrix.Translation(geo.unity_to_blender(pl["unity_position"])) @ \
        Matrix.Rotation(-math.radians(pl["unity_yaw"]), 4, "Z")


def studio_rotation(rig):
    if rig.tag == "Batten":      # long axis (model y) along x, front (-z) to the camera (+y)
        return Matrix(((0, 1, 0, 0), (0, 0, -1, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))
    if rig.front.z < -0.5:
        return Matrix.Rotation(math.radians(90), 4, "X")
    return Matrix.Identity(4)


# ---------------------------------------------------------------- studio views

DETAIL = {
    # tag: [(view name, model point, view direction (model frame), distance, state or None, part the point rides on)]
    "AlarmPanel": [("detail", (0.02, 0.121, 0.10), (-0.35, 1.0, 0.25), 0.45, "rest", None),
                   ("detail_inside", (-0.04, 0.05, -0.02), (-0.75, 1.0, 0.35), 0.62, "open", None),
                   ("detail_top", (-0.06, 0.03, 0.45), (-0.6, 1.0, 0.25), 0.9, "rest", None)],
    "FuseBox": [("detail", (0.20, 0.12, 0.19), (-0.30, 1.0, 0.15), 0.40, "power_cut", None),
                ("detail_on", (0.20, 0.12, 0.19), (-0.30, 1.0, 0.15), 0.40, "open", None),
                ("detail_board", (0.0, 0.10, -0.02), (-0.35, 1.0, 0.10), 0.95, "open", None),
                ("detail_door", (0.0, 0.1402, -0.12), (0.15, -1.0, 0.10), 0.50, "open", "Door"),
                ("detail_handle", (0.245, 0.16, -0.03), (0.35, 1.0, 0.2), 0.45, "rest", None),
                ("detail_top", (0.0, 0.03, 0.62), (-0.55, 1.0, 0.15), 1.1, "rest", None)],
    "Camera": [("detail", (0.0, 0.10, -0.08), (0.45, 1.0, 0.15), 0.55, None, None),
               ("detail_mount", (0.0, 0.0, 0.07), (0.6, 1.0, 0.1), 0.5, None, None),
               ("detail_led", (0.0, 0.07, -0.141), (0.4, 1.0, -0.6), 0.32, "installed", "Head")],
    "GlassBreak": [("detail", (0.0, 0.025, -0.01), (0.3, 1.0, 0.25), 0.28, None, None)],
    "PIR": [("detail", (0.0, 0.07, 0.01), (0.35, 1.0, 0.2), 0.40, None, None),
            ("detail_side", (0.0, 0.06, 0.0), (1.0, 0.35, 0.1), 0.40, None, None)],
    "BellBox": [("detail", (0.0, 0.055, -0.08), (0.3, 1.0, -0.2), 0.55, None, None)],
    "ContactWindow": [("detail", (0.005, 0.01, -0.02), (0.6, 1.0, 0.3), 0.30, None, None)],
    "ContactHatch": [("detail", (0.0, 0.01, 0.01), (0.4, 1.0, -0.3), 0.40, None, None)],
    "ExitSign": [("detail", (0.0, 0.06, 0.0), (0.2, 1.0, 0.1), 0.75, None, None)],
    "Downlight": [("detail", (0.0, 0.0, -0.036), (0.5, 0.3, -1.0), 0.5, "lit", None),
                  ("detail_off", (0.0, 0.0, -0.036), (0.5, 0.3, -1.0), 0.5, "off", None)],
    "DownlightSec": [("detail", (0.0, 0.0, -0.036), (0.5, 0.3, -1.0), 0.6, "lit", None),
                     ("detail_off", (0.0, 0.0, -0.036), (0.5, 0.3, -1.0), 0.6, "off", None)],
    "Batten": [("detail", (0.0, 0.58, -0.05), (0.6, 0.3, -0.7), 0.5, None, None)],
    "LEDWindow": [("detail", (-1.45, 0.0, -0.004), (0.5, 0.6, -0.6), 0.25, None, None)],
    "LEDIsland": [("detail", (-0.95, 0.0, -0.001), (0.5, 0.6, -0.6), 0.18, None, None)],
}


def rest_chain(rig, part):
    """The rest matrix of a part relative to the rig's root (product of the rests up the hierarchy)."""
    m = Matrix.Identity(4)
    p = part
    while p is not None:
        m = p.rest @ m
        p = p.parent_part
    return m


def clay_material():
    m = bpy.data.materials.new("REVIEW_Clay")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = MAT.hex_lin("#B9B6B0")
    b.inputs["Roughness"].default_value = 0.6
    return m


def wire_material():
    m = bpy.data.materials.new("REVIEW_Wire")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = MAT.hex_lin("#C9C6C0")
    b.inputs["Roughness"].default_value = 0.7
    wf = nt.nodes.new("ShaderNodeWireframe")
    wf.use_pixel_size = True
    wf.inputs["Size"].default_value = 1.2
    dark = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dark.inputs["Color"].default_value = MAT.hex_lin("#1E2A38")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(wf.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(b.outputs["BSDF"], mix.inputs[1])
    nt.links.new(dark.outputs["BSDF"], mix.inputs[2])
    out = nt.nodes["Material Output"]
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def place_studio_rig(rig, lift=0.0):
    """Studio rotation, centred on the origin, lowest point at z = lift. Returns (min, max) world."""
    rot = studio_rotation(rig)
    rig.root.matrix_world = rot
    bpy.context.view_layer.update()
    mn, mx = RG.bounds(RG.meshes(rig))
    rig.root.matrix_world = Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, lift - mn.z)) @ rot
    bpy.context.view_layer.update()
    return RG.bounds(RG.meshes(rig))


def show_only(rigs, rig):
    for r_ in rigs:
        for p in r_.parts:
            p.obj.hide_render = (r_ is not rig) or p.hidden


def scale_bar(coll, materials, length, at, height=0.006):
    """Alternating 10-division bar, black and light grey, with its length as a label; lies in the xz plane facing
    +y, left end at `at`."""
    m = geo.Model("REVIEW_ScaleBar", kind="architecture")
    n = 10
    for i in range(n):
        x0 = at[0] + length * i / n
        m.box((x0, at[1], at[2]), (x0 + length / n, at[1] + 0.002, at[2] + height),
              "SET_Label" if i % 2 == 0 else "SET_Backdrop")
    from drylib.export import finish
    finish(m, coll, materials)
    txt = f"{int(round(length * 1000))} mm"
    lab = RV._label(coll, "REVIEW_ScaleBar_Label", txt, (at[0] + length / 2, at[1] + 0.001, at[2] - 0.003),
                    max(0.008, length * 0.12), materials["SET_Label"])
    lab.rotation_euler = (math.radians(90), 0, math.radians(180))
    return [m.obj, lab]


def nice_bar(width):
    for v in (0.02, 0.05, 0.1, 0.2, 0.5, 1.0):
        if v >= width * 0.25:
            return v
    return 1.0


FITTING_TAGS = ("Downlight", "DownlightSec", "Batten", "LEDWindow", "LEDIsland")
STUDIO_DIM = 0.15        # lit / off views of the light fittings: the studio at 15 percent, so the emitter reads


def inner_light(scene, rig, part_obj, front_world, on, name="REVIEW_Inner"):
    """A small point light just under a downlight's source while it is lit (review only: it stands for the source's
    light on its own reflector, which a single emissive disc does not give in Cycles or in Unity)."""
    il = getattr(rig, "inner_light", None)
    o = bpy.data.objects.get(name)
    if il is None:
        if o is not None:
            o.hide_render = True
        return None
    if o is None:
        coll = bpy.data.collections.get("Review") or scene.collection
        o = R.light(scene, coll, name, "POINT", (0, 0, 0), power=il["power"], colour=il["colour"], radius=0.008)
    o.location = part_obj.matrix_world.translation + front_world.normalized() * il["offset"]
    o.hide_render = not on
    return o


DIM_NOW = [1.0]


def place_studio_lights(cove, lights, centre, d, radius):
    """RV._place_studio, then the current dim factor (RV sets the energies each time)."""
    RV._place_studio(cove, lights, centre, d, radius)
    for o in lights:
        o.data.energy *= DIM_NOW[0]


def dim_studio(scene, lights, k):
    DIM_NOW[0] = k
    bg = scene.world.node_tree.nodes.get("Background") if scene.world else None
    if bg is not None:
        if "_w0" not in scene.world:
            scene.world["_w0"] = bg.inputs["Strength"].default_value
        bg.inputs["Strength"].default_value = scene.world["_w0"] * k


PIR_CENTRE_HEIGHT = 2.40    # M7 corner mount (not placed in L1): centre height above the floor for the player view


def installed_centre_height(rig):
    """Height of the model's bounds centre above its storey's floor at its first placement (basement floor -2.6 m,
    ground floor 0)."""
    if not rig.placements:
        return PIR_CENTRE_HEIGHT
    pl = rig.placements[0]
    rig.root.matrix_world = placement_matrix(pl)
    bpy.context.view_layer.update()
    mn, mx = RG.bounds(RG.meshes(rig))
    floor = -2.6 if pl["unity_position"][1] < -0.05 else 0.0
    return (mn.z + mx.z) / 2 - floor


def player_view(scene, rig, out, log, cove, lights):
    """ART_PIPELINE 4 player view: 2.5 m in front of the front face, eye 1.65 m, 75 degree vertical field of view,
    the model at its installed height above the studio floor. Wall devices face the camera; ceiling pieces (front
    down) keep their installed orientation and the camera stands 2.5 m off in plan, looking up."""
    st = "lit" if "lit" in rig.states else "rest"
    pose(rig, st, materials_ref[0])
    h = installed_centre_height(rig)
    down = rig.front.z < -0.5 or rig.tag == "Batten"
    rot = Matrix.Identity(4)
    rig.root.matrix_world = rot
    bpy.context.view_layer.update()
    mn, mx = RG.bounds(RG.meshes(rig))
    rig.root.matrix_world = Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, h - (mn.z + mx.z) / 2)) @ rot
    bpy.context.view_layer.update()
    mn, mx = RG.bounds(RG.meshes(rig))
    centre = (mn + mx) / 2
    f = Vector((0, 1, 0))
    face = Vector((centre.x, centre.y if down else mx.y, centre.z))
    loc = face + f * R.REACH
    loc.z = R.EYE
    cam = R.camera(scene, "Cam", loc, face, fov=R.PLAYER_FOV)
    cam.data.clip_start = 0.01
    place_studio_lights(cove, lights, centre, f, max((mx - mn).length / 2, 0.08))
    front = rig.root.matrix_world.to_3x3() @ Vector(rig.front)
    if getattr(rig, "inner_light", None) is not None:
        inner_light(scene, rig, rig.get("Diffuser").obj, front, st == "lit")
    path = os.path.join(out, f"{rig.name}_close.png")
    v = {"file": os.path.basename(path), "state": st, "installed_centre_height_m": round(h, 3),
         "camera_local": [round(loc.x, 3), round(loc.y, 3), R.EYE], "fov_v_deg": R.PLAYER_FOV,
         "framing": R.framing(scene, cam, RG.meshes(rig)), "stats": R.render(scene, path, log)}
    if getattr(rig, "inner_light", None) is not None:
        inner_light(scene, rig, rig.get("Diffuser").obj, front, False)
    pose(rig, "rest", materials_ref[0])
    place_studio_rig(rig, 0.0)          # back to the studio placement the other views are framed on
    return v


materials_ref = [None]

def studio_views(scene, rig, rigs, materials, out, log, cove, lights, clay, wire):
    views = {}
    materials_ref[0] = materials
    show_only(rigs, rig)
    fitting = rig.tag in FITTING_TAGS

    def state_light(st):
        if getattr(rig, "inner_light", None) is None:
            return
        front = rig.root.matrix_world.to_3x3() @ Vector(rig.front)
        inner_light(scene, rig, rig.get("Diffuser").obj, front, st == "lit")
    aspect = scene.render.resolution_x / scene.render.resolution_y
    pose(rig, "rest", materials)
    # elevation, orthographic, with a scale bar
    lift = 0.05
    mn, mx = place_studio_rig(rig, lift)
    size = mx - mn
    centre = (mn + mx) / 2
    bar_len = nice_bar(size.x)
    coll = bpy.data.collections.get("Review") or bpy.data.collections.new("Review")
    if coll.name not in scene.collection.children:
        scene.collection.children.link(coll)
    bar = scale_bar(coll, materials, bar_len, (mn.x, mx.y + 0.02, lift * 0.35), height=max(0.004, size.x * 0.015))
    scale = max(size.z + lift, size.x / aspect) * 1.25
    cam = R.camera(scene, "Cam", (centre.x, mx.y + 10.0, centre.z), (centre.x, 0.0, centre.z), ortho=scale)
    cam.data.clip_start = 0.01
    place_studio_lights(cove, lights, centre, Vector((0, 1, 0)), max(size.length / 2, 0.08))
    cove.location.z = min(0.0, centre.z - scale)
    path = os.path.join(out, f"{rig.name}_elevation.png")
    views["elevation"] = {"file": os.path.basename(path), "scale_bar_m": bar_len, "ortho_scale_m": round(scale, 3),
                          "stats": R.render(scene, path, log)}
    for o in bar:
        bpy.data.objects.remove(o, do_unlink=True)
    mn, mx = place_studio_rig(rig, 0.0)
    centre = (mn + mx) / 2
    radius = max((mx - mn).length / 2, 0.03) * 0.9

    def three_quarter(tag, az=35.0, el=22.0):
        d = RV._yaw(Vector((0, 1, 0)), az)
        e = math.radians(el)
        dist = R.fit_distance(radius, R.STUDIO_FOV, aspect)
        loc = centre + Vector((d.x * math.cos(e) * dist, d.y * math.cos(e) * dist, math.sin(e) * dist))
        cam = R.camera(scene, "Cam", loc, centre, fov=R.STUDIO_FOV)
        cam.data.clip_start = 0.005
        place_studio_lights(cove, lights, centre, d, radius)
        path = os.path.join(out, f"{rig.name}{tag}_34.png")
        return {"file": os.path.basename(path), "framing": R.framing(scene, cam, RG.meshes(rig)),
                "stats": R.render(scene, path, log)}

    views["three_quarter"] = three_quarter("")
    views["player_2_5m"] = player_view(scene, rig, out, log, cove, lights)
    scene.view_layers[0].material_override = clay
    views["clay"] = three_quarter("_clay")
    scene.view_layers[0].material_override = wire
    views["wire"] = three_quarter("_wire")
    scene.view_layers[0].material_override = None
    # every other state (light fittings: lit and off under the dimmed studio, the pair compared alike)
    if fitting:
        dim_studio(scene, lights, STUDIO_DIM)
    for st in rig.states:
        if st in ("rest", "lit"):
            continue
        pose(rig, st, materials)
        state_light(st)
        views[f"state_{st}"] = three_quarter(f"_{st}", az=40.0 if "open" in st or "cut" in st else 35.0)
        pose(rig, "rest", materials)
    if "lit" in rig.states:
        pose(rig, "lit", materials)
        state_light("lit")
        views["state_lit"] = three_quarter("_lit")
        pose(rig, "off", materials)
        state_light("off")
    if rig.tag == "Camera":
        for tag, yaw in (("_pan_left", -32.0), ("_pan_right", 32.0)):
            rig.get("Head").obj.matrix_basis = rig.get("Head").rest @ head_matrix(yaw, 22.0)
            bpy.context.view_layer.update()
            views["state" + tag] = three_quarter(tag)
        pose(rig, "rest", materials)
    # detail views
    for name, pt, dvec, dist, st, ride in DETAIL.get(rig.tag, []):
        if st is None:
            st = "lit" if "lit" in rig.states else "rest"
        pose(rig, st, materials)
        place_studio_rig(rig, 0.30 if name == "detail_led" else 0.0)     # lifted, so the camera can look up at it
        mw = rig.root.matrix_world
        if ride:
            part = rig.get(ride)
            k = part.obj.matrix_world @ (mw @ rest_chain(rig, part)).inverted()
        else:
            k = Matrix.Identity(4)
        p = k @ (mw @ Vector(pt))
        dv = (k.to_3x3() @ mw.to_3x3() @ Vector(dvec)).normalized()
        loc = p + dv * dist
        if loc.z < 0.03:                      # never under the studio floor
            loc.z = 0.03
        cam = R.camera(scene, "Cam", loc, p, fov=DETAIL_FOV)
        cam.data.clip_start = 0.005
        hd = Vector((dv.x, dv.y, 0))
        place_studio_lights(cove, lights, p, hd.normalized() if hd.length > 0.1 else Vector((0, 1, 0)), 0.2)
        state_light(st)
        path = os.path.join(out, f"{rig.name}_{name}.png")
        views[name] = {"file": os.path.basename(path), "state": st, "distance_m": dist, "fov_v_deg": DETAIL_FOV,
                       "stats": R.render(scene, path, log)}
    pose(rig, "rest", materials)
    state_light("off")
    if fitting:
        dim_studio(scene, lights, 1.0)
    for p in rig.parts:
        p.obj.hide_render = True
    return views


def contact_sheet(scene, rigs, metrics, materials, out, log, cove, lights):
    coll = bpy.data.collections.new("Contact")
    scene.collection.children.link(coll)
    rows = [["SM_Fit_LEDProfile_Window_A"], ["SM_Fit_LEDStrip_Island_A", "SM_Fit_Batten_A"],
            ["SM_Sec_FuseBox_A", "SM_Sec_AlarmPanel_A", "SM_Fit_ExitSign_A", "SM_Sec_BellBox_A", "SM_Sec_Camera_A",
             "SM_Fit_Downlight_Security_A", "SM_Fit_Downlight_A"],
            ["SM_Sec_PIR_A", "SM_Sec_GlassBreak_A", "SM_Sec_Contact_Window_A", "SM_Sec_Contact_HeavyDuty_A"]]
    by = {r_.name: r_ for r_ in rigs}
    for r_ in rigs:
        for p in r_.parts:
            p.obj.hide_render = True
    z = 0.0
    labels, made = [], []
    gap = 0.12
    for row in rows[::-1]:
        x = 0.0
        row_h = 0.0
        items = []
        for name in row:
            r_ = by[name]
            pose(r_, "lit" if "lit" in r_.states else "rest", materials)
            rot = studio_rotation(r_)
            if r_.tag in ("LEDWindow", "LEDIsland"):
                rot = Matrix.Rotation(math.radians(90), 4, "X")
            objs, root = instance(r_, coll, "CS_" + name, rot)
            emitters = [(objs[p.short], p) for p in r_.parts]
            set_emit(emitters, materials, True)
            if r_.tag == "Camera":
                objs["Head"].matrix_basis = r_.get("Head").rest @ head_matrix(-30.0, 0.0)
            bpy.context.view_layer.update()
            ms = [o for o in objs.values() if not o.hide_render]
            mn, mx = RG.bounds(ms)
            root.matrix_world = Matrix.Translation((-x - mx.x, -(mn.y + mx.y) / 2, z - mn.z)) @ rot
            bpy.context.view_layer.update()
            mn, mx = RG.bounds(ms)
            items.append((name, mn, mx))
            made += ms
            x += max((mx.x - mn.x) + gap, 0.40)
            row_h = max(row_h, mx.z - mn.z)
        for name, mn, mx in items:
            s = metrics[name]["size_unity"]
            txt = f"{name}\n{s[0]*1000:.0f} x {s[1]*1000:.0f} x {s[2]*1000:.0f} mm\n{metrics[name]['triangles']} tris"
            lab = RV._label(coll, "CS_L_" + name, txt, ((mn.x + mx.x) / 2, mx.y + 0.05, z - 0.02), 0.028,
                            materials["SET_Label"])
            lab.rotation_euler = (math.radians(90), 0, math.radians(180))
            labels.append(lab)
        z += row_h + 0.20
    bpy.context.view_layer.update()
    pts = []
    for o in made + labels:
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre = (mn + mx) / 2
    aspect = scene.render.resolution_x / scene.render.resolution_y
    scale = max(mx.z - mn.z, (mx.x - mn.x) / aspect) * 1.06
    cam = R.camera(scene, "Cam", (centre.x, mx.y + 20.0, centre.z), (centre.x, 0.0, centre.z), ortho=scale)
    cove.location = (centre.x, mn.y - 0.6, mn.z - 0.06)
    cove.rotation_euler = (0, 0, math.pi)
    key, fill, rim = lights
    for obj, off, pw in ((key, Vector((-2.5, 6, 4)), 1400), (fill, Vector((3.5, 6, 1.5)), 600), (rim, Vector((0, -3, 4)), 500)):
        obj.location = centre + off
        R.look_at(obj, centre)
        obj.data.energy = pw
        obj.data.size = 4.0
    R.world(scene, "#9A9A9A", 0.45)
    path = os.path.join(out, "contact_sheet.png")
    stats = R.render(scene, path, log)
    coll.hide_render = True
    return {"file": "contact_sheet.png", "stats": stats, "ortho_scale_m": round(scale, 3),
            "note": "one orthographic scale for every model; emitters lit; camera head turned 30 degrees"}


# ---------------------------------------------------------------- the review set

B01_ROWS = [("SM_Case_Counter_A", (0.95, 0.0, 3.5), 0.0), ("SM_Case_Counter_A", (9.05, 0.0, 3.5), 180.0),
            ("SM_Case_Island_A", (5.0, 0.0, 3.4), 0.0), ("SM_Case_Tower_A", (7.3, 0.0, 3.7), 0.0),
            ("SM_Counter_Sales_A", (7.3, 0.0, 5.75), 0.0), ("SM_Case_Window_West", (1.7, 0.0, 0.5), 0.0),
            ("SM_Case_Window_East", (8.3, 0.0, 0.5), 0.0), ("SM_Case_Window_Door_A", (2.58, 0.9, 0.875), 0.0),
            ("SM_Case_Window_Door_A", (8.18, 0.9, 0.875), 0.0), ("SM_Grille_Roller_A", (2.025, 1.95, 0.145), 0.0),
            ("SM_Grille_Roller_A", (7.975, 1.95, 0.145), 0.0), ("SM_Table_Consultation_A", (1.75, 0.0, 8.6), 0.0),
            ("SM_Prop_Chair_Consultation_A", (0.7, 0.0, 8.6), 90.0), ("SM_Prop_Chair_Consultation_A", (2.8, 0.0, 8.6), 270.0)]
FRONT_DOOR_CONTACT = ("SM_Door_Contact_A", (5.01, 2.0548, 0.0385), 0.0)


def import_fbx_mesh(path, materials, cache):
    if path in cache:
        return cache[path]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=True)
    new = [o for o in bpy.data.objects if o not in before]
    ms = [o for o in new if o.type == "MESH"]
    data = None
    if ms:
        o = ms[0]
        o.data.transform(o.matrix_basis)
        data = o.data
        for slot in o.material_slots:
            base = slot.material.name.split(".")[0] if slot.material else None
            if base in materials:
                slot.material = materials[base]
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    cache[path] = data
    return data


def build_context(coll, materials, log):
    """Batch 01 at ModelPass's placements, batch 02 at the door refit file's (doors closed), the batch 02 contact
    model at the front door (the front door contact is that product: see decisions). Returns the grille objects."""
    cache, grilles = {}, []
    for name, pos, yaw in B01_ROWS:
        path = os.path.join(REPO, "Art", "Export", "Batch01_ShowroomFitout", name + ".fbx")
        data = import_fbx_mesh(path, materials, cache) if os.path.isfile(path) else None
        if data is None:
            log(f"  context: no {name}")
            continue
        o = bpy.data.objects.new("B01_" + name, data)
        o.matrix_world = Matrix.Translation(geo.unity_to_blender(pos)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z")
        coll.objects.link(o)
        if name == "SM_Grille_Roller_A":
            grilles.append(o)
    refit = json.load(open(os.path.join(REPO, "Art", "Export", "level_door_refit.json"), encoding="utf-8"))
    rows = []
    for d in refit["doors"]:
        for m in d["models"]:
            rows.append((m["model"], m["world_position"], m["world_yaw"]))
        for dv in d.get("devices", []):
            if "model" in dv:
                rows.append((dv["model"], dv["world_position"], dv["world_yaw"]))
    rows.append(FRONT_DOOR_CONTACT)
    for name, pos, yaw in rows:
        folder = "Batch01_ShowroomFitout" if name.endswith("Front_A") else "Batch02_Doors"
        path = os.path.join(REPO, "Art", "Export", folder, name + ".fbx")
        data = import_fbx_mesh(path, materials, cache) if os.path.isfile(path) else None
        if data is None:
            log(f"  context: no {name}")
            continue
        o = bpy.data.objects.new("CTX_" + name, data)
        o.matrix_world = Matrix.Translation(geo.unity_to_blender(pos)) @ Matrix.Rotation(-math.radians(yaw), 4, "Z")
        coll.objects.link(o)
    log(f"  context: {len(B01_ROWS)} batch 01 placements, {len(rows)} batch 02 placements")
    return grilles


def cut_hatch(building, coll, materials):
    """The roof hatch opening through the staff room ceiling slab (JewellerBuilder: lid 1 x 1 at x 0.25..1.25,
    z 12.55..13.55), its lid shut on the roof and the hatch ladder, for the review set only."""
    cut = geo.Model("SET_HatchCut", kind="architecture")
    cut.box(L1.B(0.25, 2.95, 12.55), L1.B(1.25, 3.25, 13.55), "SET_PlasterBack")   # the cut faces: a plastered shaft
    from drylib.export import finish
    finish(cut, coll, materials)
    mod = building.modifiers.new("Hatch", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cut.obj
    with bpy.context.temp_override(object=building, active_object=building, selected_objects=[building]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cut.obj, do_unlink=True)
    m = geo.Model("SET_Hatch", kind="architecture")
    m.box(L1.B(0.23, 3.2, 12.53), L1.B(1.27, 3.26, 13.57), "SET_Prop")
    m.box(L1.B(0.10, 0.0, 12.80), L1.B(0.16, 2.99, 13.30), "SET_Prop")
    for i in range(9):
        y = 0.3 + i * 0.3
        m.box(L1.B(0.16, y, 12.85), L1.B(0.22, y + 0.03, 13.25), "Galvanised")
    finish(m, coll, materials)
    return m.obj


def basement_casement(coll, materials):
    """A context casement in the basement window opening (Window Pane flap 0.96 x 0.76 x 0.04 at z 14, sill -1.1)."""
    from drylib.export import finish
    m = geo.Model("SET_Casement", kind="architecture")
    x0, x1, y0, y1 = 7.85, 8.85, -1.1, -0.3
    for a, b in (((x0, y0, 13.98), (x0 + 0.03, y1, 14.02)), ((x1 - 0.03, y0, 13.98), (x1, y1, 14.02)),
                 ((x0, y0, 13.98), (x1, y0 + 0.04, 14.02)), ((x0, y1 - 0.04, 13.98), (x1, y1, 14.02))):
        m.box(L1.B(*a), L1.B(*b), "SET_PlasterBack")
    finish(m, coll, materials)
    g = geo.Model("SET_CasementGlass", kind="architecture")
    g.box(L1.B(x0 + 0.03, y0 + 0.04, 13.995), L1.B(x1 - 0.03, y1 - 0.04, 14.005), "Glass_Laminated")
    finish(g, coll, materials)
    return [m.obj, g.obj]


def remove_prop_blocks(obj, names):
    """level_l1 shows JewellerBuilder's prop boxes as grey context blocks; the fuse box and the alarm panel are this
    batch's models, so their blocks go (every vertex inside the box, 2 mm margin)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    kill = set()
    for name, mn, mx in L1.PROP_BOXES:
        if name not in names:
            continue
        a, b = Vector(L1.B(*mn)), Vector(L1.B(*mx))
        lo = Vector((min(a.x, b.x), min(a.y, b.y), min(a.z, b.z))) - Vector((0.002, 0.002, 0.002))
        hi = Vector((max(a.x, b.x), max(a.y, b.y), max(a.z, b.z))) + Vector((0.002, 0.002, 0.002))
        for v in bm.verts:
            if all(lo[i] <= v.co[i] <= hi[i] for i in range(3)):
                kill.add(v)
    bmesh.ops.delete(bm, geom=list(kill), context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()


REMOVE_STANDINS = ("Day Spot Fitting", "Display Strip ", "Security Downlight Fitting", "Exit Sign Front", "Exit Sign Back",
                   "Exit Sign Stair", "Batten ")


def beam_cone(coll, name, apex, direction, angle=55.0, length=9.0, colour="#FFF2D1", strength=0.035):
    """The camera beam's cone in the air (LightingPass BeamCone: an additive cone on the spot, its colour the light's):
    an open cone, additive emission fading along its length, review only."""
    bm = bmesh.new()
    n = 32
    r = length * math.tan(math.radians(angle / 2))
    tip = bm.verts.new((0, 0, 0))
    ring = [bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), -length)) for i in range(n)]
    for i in range(n):
        bm.faces.new((tip, ring[(i + 1) % n], ring[i]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    mat = bpy.data.materials.get("REVIEW_BeamCone")
    if mat is None:
        mat = bpy.data.materials.new("REVIEW_BeamCone")
        mat.use_nodes = True
        nt = mat.node_tree
        for nd in list(nt.nodes):
            nt.nodes.remove(nd)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ln = nt.nodes.new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        nt.links.new(tc.outputs["Object"], ln.inputs[0])
        fade = nt.nodes.new("ShaderNodeMapRange")
        fade.inputs["From Min"].default_value = 0.0
        fade.inputs["From Max"].default_value = length
        fade.inputs["To Min"].default_value = 1.0
        fade.inputs["To Max"].default_value = 0.0
        nt.links.new(ln.outputs["Value"], fade.inputs["Value"])
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(lw.outputs["Facing"], inv.inputs[1])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        nt.links.new(fade.outputs["Result"], mul.inputs[0])
        nt.links.new(inv.outputs["Value"], mul.inputs[1])
        k = nt.nodes.new("ShaderNodeMath")
        k.operation = "MULTIPLY"
        k.inputs[1].default_value = strength
        nt.links.new(mul.outputs["Value"], k.inputs[0])
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = MAT.hex_lin(colour)
        nt.links.new(k.outputs["Value"], em.inputs["Strength"])
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        add = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(tr.outputs[0], add.inputs[0])
        nt.links.new(em.outputs[0], add.inputs[1])
        nt.links.new(add.outputs[0], out.inputs["Surface"])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    o.location = apex
    R.look_at(o, Vector(apex) + Vector(direction))
    o.visible_shadow = False
    return o


OUTSIDE_LIGHTS = ("Sun", "Moon", "Street Lamp", "Alley", "Fill Alley")


def room_of(unity_pos, name=""):
    if name.startswith(OUTSIDE_LIGHTS):
        return "Outside"
    x, y, z = unity_pos
    for name, fy, x0, z0, x1, z1, _ in L1.ROOMS:
        if x0 - 0.05 <= x <= x1 + 0.05 and z0 - 0.05 <= z <= z1 + 0.05 and fy - 0.1 <= y <= fy + 3.1:
            return name
    return "Outside"


EVENT_LIGHTS = ("Beam ", "Alarm Strobe", "Player Torch")
MAINS_LIGHTS = ("Security Downlight", "Day Spot", "Display Light", "Batten Light", "Consultation Batten Light")


def build_set(scene, rigs, materials, log):
    coll = bpy.data.collections.new("Set")
    scene.collection.children.link(coll)
    objs, boxes = L1.build_building(coll, materials)
    remove_prop_blocks(objs[2], ("Fuse Box", "Alarm Panel"))
    cut_hatch(objs[0], coll, materials)
    basement_casement(coll, materials)
    grilles = build_context(coll, materials, log)
    day, night = L1.build_keys(scene, materials, [dict(name="West", x0=0.1, x1=3.25), dict(name="East", x0=6.75, x1=9.9)])
    L1.build_keys_boh(scene, day, night)
    removed = 0
    for c in (day, night):
        for o in list(c.objects):
            if o.type == "MESH" and (o.name.startswith(REMOVE_STANDINS) or o.name == "Consultation Batten"):
                bpy.data.objects.remove(o, do_unlink=True)
                removed += 1
    log(f"  set: {removed} stand-in emitters of the keys replaced by this batch's models")
    # the review set's own key: every light of level_l1's keys is grouped by the room it stands in, so each room can
    # be keyed into its ART_BIBLE 5.1 band (calibrate) without changing level_l1 for other batches
    # level_l1 hangs the showroom's night fill 0.6 m under the ceiling, straight under the security downlight: with
    # the power cut that fill (baked in the game, so it stays) painted a glow round the dead fitting. Here it hangs at
    # the room centre 1.5 m up with a wide radius, nearer the even spill of the game's probe bake.
    sf = night.objects.get("Fill Showroom")
    if sf is not None:
        sf.location.z = 1.5
        sf.data.shadow_soft_size = 1.0
    lights = []
    for c in (day, night):
        for o in c.objects:
            if o.type != "LIGHT":
                continue
            lights.append(dict(obj=o, base=o.data.energy, room=room_of(U(o.location), o.name),
                               fill=o.name.startswith(("Fill", "Moon", "Sun")), mains=o.name.startswith(MAINS_LIGHTS)))
    inst = {}
    for r_ in rigs:
        for pl in r_.placements:
            name = "SET_" + pl["instance"].replace(" ", "_")
            made, root = instance(r_, coll, name, placement_matrix(pl))
            if r_.tag == "Camera":
                made["Head"].matrix_basis = r_.get("Head").rest @ head_matrix(pl["base_yaw"], pl["pitch"])
            inst[pl["instance"]] = (r_, made, root, pl)
    bpy.context.view_layer.update()
    # camera beams (night only, as SecurityCamera does): a 55 degree, 9 m spot from Lens_Point and its cone
    beams = {}
    for key, (r_, made, root, pl) in inst.items():
        if r_.tag != "Camera":
            continue
        lens = next(e for e in r_.empties if e["name"] == "Lens_Point")
        mw = made["Head"].matrix_world
        p = mw @ lens["local"].translation
        fwd = (mw.to_3x3() @ Vector((0, 1, 0))).normalized()
        b = R.light(scene, coll, "Beam " + key, "SPOT", p, p + fwd, power=40.0 * L1.NIGHT, colour="#FFF2D1", angle=55,
                    blend=0.2, radius=0.02)
        c = beam_cone(coll, "Beam Cone " + key, p, fwd)
        beams[key] = (b, c)
    strobe = R.light(scene, coll, "Alarm Strobe", "POINT", L1.B(8.5, 2.7, -0.35), power=60.0 * L1.NIGHT, colour="#FF6A00",
                     radius=0.05)
    inner = {}
    for key, (r_, made, root, pl) in inst.items():
        il = getattr(r_, "inner_light", None)
        if il is None:
            continue
        front = root.matrix_world.to_3x3() @ Vector(r_.front)
        o = R.light(scene, coll, "Inner " + key, "POINT", made["Diffuser"].matrix_world.translation +
                    front.normalized() * il["offset"], power=il["power"], colour=il["colour"], radius=0.008)
        inner[key] = o
    return dict(coll=coll, grilles=grilles, day=day, night=night, inst=inst, beams=beams, strobe=strobe, lights=lights,
                inner=inner)


def set_state(S_, materials, phase, flags=(), key=None):
    """Emitters and event lights of every instance for a phase and the view's flags (alarm, tripped, powercut); the
    lights at the review key `key` ({room: factor}) with the power's switching: with the power cut every mains light
    goes off. The room fills stay: in the game they are baked into the Night probe scenario (LightingPass.BuildFills,
    ART_BIBLE 6.1: street spill and standby practicals), which a power cut does not change. Round 2 first switched
    them off too, which crushed every power-cut view to black, a frame the game never shows."""
    power = "powercut" not in flags
    for k_, (r_, made, root, pl) in S_["inst"].items():
        for p in r_.parts:
            if not p.emitter:
                continue
            on = False
            kind = p.emitter.get("practical")
            if p.emitter.get("always_lit") or kind == "ExitSign":
                on = True
            elif r_.tag == "Downlight":
                on = power and phase == "day"
            elif r_.tag == "DownlightSec":
                on = power and phase == "night"
            elif r_.tag in ("Batten", "LEDWindow", "LEDIsland"):
                on = power and phase == "day"
            elif kind in ("PanelLed", "Standby"):
                on = power
            elif kind == "Strobe":
                on = "alarm" in flags and power
            elif r_.tag == "GlassBreak":
                on = "tripped" in flags and k_ == "Glass Break West"
            set_emit([(made[p.short], p)], materials, on)
            if k_ in S_["inner"]:
                S_["inner"][k_].hide_render = not on
    for b, c in S_["beams"].values():
        b.hide_render = c.hide_render = not (phase == "night" and power)
    S_["strobe"].hide_render = not ("alarm" in flags and power)
    S_["day"].hide_render = phase != "day"
    S_["night"].hide_render = phase != "night"
    if phase == "day":
        L1.apply_key(bpy.context.scene, "day", S_["day"], S_["night"])
    else:
        L1.apply_key(bpy.context.scene, "night", S_["day"], S_["night"])
    key = key or {}
    for e in S_["lights"]:
        o = e["obj"]
        o.data.energy = e["base"] * key.get(e["room"], 1.0)
        o.hide_render = e["mains"] and not power
    for g in S_["grilles"]:
        g.location.z = 0.9 + (0.0 if phase == "night" else 1.05)


def torch(scene, coll, cam, target, on):
    t = bpy.data.objects.get("Player Torch")
    if t is None:
        t = R.light(scene, coll, "Player Torch", "SPOT", (0, 0, 0), None, power=9.0 * L1.NIGHT, colour="#FFF4E0", angle=26,
                    blend=0.5, radius=0.015)
    loc = Vector(geo.unity_to_blender(cam)) + Vector((0.12, 0.0, -0.18))
    t.location = loc
    R.look_at(t, geo.unity_to_blender(target))
    t.hide_render = not on
    return t


SW = (9.78, -0.92, 11.5175)          # the main switch in Unity (box front x 9.75, switch 0.12 out from the wall)
VIEWS = [
    # name, band zone, camera (Unity), target (Unity), phases, flags, torch
    ("set_shopfront_scout", "street", (6.2, 1.65, -3.4), (7.4, 2.0, 0.0), ("day", "night"), (), False),
    ("set_shopfront_alarm", "street", (6.2, 1.65, -3.4), (7.4, 2.0, 0.0), ("night",), ("alarm",), False),
    ("set_shopfront_powercut", "street", (6.2, 1.65, -3.4), (7.4, 2.0, 0.0), ("night",), ("powercut",), False),
    ("set_bellbox_scout", "street", (7.7, 1.65, -2.4), (8.5, 2.7, -0.1), ("day", "night"), (), False),
    ("set_bellbox_street", "street", (6.0, 1.65, -8.5), (8.3, 2.6, -0.1), ("day", "night"), (), False),
    ("set_bellbox_street_alarm", "street", (6.0, 1.65, -8.5), (8.3, 2.6, -0.1), ("night",), ("alarm",), False),
    ("set_window_glassbreak", "street", (1.7, 1.65, -1.3), (0.96, 1.62, 0.85), ("day",), (), False),
    ("set_window_glassbreak_close", "street", (1.05, 1.76, -0.35), (0.96, 1.76, 0.85), ("night",), (), False),
    ("set_window_glassbreak_tripped", "street", (1.05, 1.76, -0.35), (0.96, 1.76, 0.85), ("night",), ("tripped", "alarm"), False),
    ("set_showroom_ceiling", "public", (1.6, 1.65, 1.2), (5.5, 2.75, 4.2), ("day", "night"), (), False),
    ("set_glassbreak_from_showroom", "public", (2.4, 1.65, 3.2), (1.0, 1.7, 0.85), ("day",), (), False),
    ("set_showroom_camera", "public", (7.4, 1.65, 4.3), (9.45, 2.55, 6.45), ("day", "night"), (), False),
    ("set_showroom_camera_powercut", "public", (7.4, 1.65, 4.3), (9.45, 2.55, 6.45), ("night",), ("powercut",), False),
    ("set_security_downlight", "public", (3.3, 1.65, 1.9), (5.0, 2.85, 3.4), ("day", "night"), (), False),
    ("set_showroom_powercut", "public", (3.3, 1.65, 1.9), (5.0, 2.85, 3.4), ("night",), ("powercut",), False),
    ("set_window_profile", "street", (2.1, 1.65, -0.45), (1.8, 1.94, 0.27), ("day", "night"), (), False),
    ("set_island_strip", "public", (5.0, 1.65, 1.75), (5.0, 1.22, 2.85), ("day", "night"), (), False),
    ("set_front_door_inside", "public", (5.4, 1.65, 2.6), (5.0, 2.2, 0.1), ("day", "night"), (), False),
    ("set_corridor_north", "staff", (4.45, 1.65, 8.0), (4.6, 2.05, 13.9), ("day", "night"), (), False),
    ("set_corridor_camera_powercut", "staff", (4.45, 1.65, 8.0), (4.6, 2.05, 13.9), ("night",), ("powercut",), False),
    ("set_utility_panel", "dark", (7.5, -0.95, 10.1), (9.9, -1.25, 11.8), ("day", "night"), (), False),
    ("set_utility_torch", "dark", (8.75, -0.95, 11.75), (9.9, -1.15, 11.4), ("night",), ("open",), True),
    ("set_utility_powercut_torch", "dark", (8.75, -0.95, 11.75), (9.9, -1.15, 11.4), ("night",), ("powercut", "open"), True),
    ("set_fusebox_12m_torch", "dark", (8.58, -0.95, 11.45), SW, ("night",), ("open",), True),
    ("set_fusebox_12m_powercut_torch", "dark", (8.58, -0.95, 11.45), SW, ("night",), ("powercut", "open"), True),
    ("set_fusebox_04m_torch", "dark", (9.39, -0.93, 11.43), SW, ("night",), ("open",), True),
    ("set_fusebox_04m_powercut_torch", "dark", (9.39, -0.93, 11.43), SW, ("night",), ("powercut", "open"), True),
    ("set_staffroom_hatch", "staff", (1.9, 1.65, 12.35), (1.15, 3.05, 13.05), ("day", "night"), (), False),
    ("set_basement_window", "dark", (7.8, -0.95, 12.6), (8.8, -0.85, 13.95), ("day", "night"), (), False),
    ("set_basement_window_torch", "dark", (8.2, -0.95, 13.0), (8.84, -0.75, 13.96), ("night",), (), True),
    ("set_staffroom_hatch_torch", "staff", (0.85, 1.65, 12.55), (1.24, 3.15, 13.05), ("night",), (), True),
    ("set_strongroom_camera", "dark", (7.3, 1.65, 11.9), (9.4, 2.45, 13.4), ("day", "night"), (), False),
    ("set_strongroom_camera_powercut", "dark", (7.3, 1.65, 11.9), (9.4, 2.45, 13.4), ("night",), ("powercut",), False),
]

# the state pairs shown side by side (review B1): (sheet, left view, right view, left caption, right caption)
SET_PAIRS = [
    ("pair_power_showroom_night", "set_security_downlight_night", "set_showroom_powercut_night",
     "Night, power on: security downlight lit", "Night, power cut: showroom dark"),
    ("pair_power_fusebox_12m", "set_fusebox_12m_torch_night", "set_fusebox_12m_powercut_torch_night",
     "Fuse box at 1.2 m, torch: switch I (on, vertical)", "Fuse box at 1.2 m, torch: switch O (cut, horizontal)"),
    ("pair_power_fusebox_04m", "set_fusebox_04m_torch_night", "set_fusebox_04m_powercut_torch_night",
     "Fuse box at 0.4 m, torch: switch I (on)", "Fuse box at 0.4 m, torch: switch O (cut)"),
    ("pair_power_utility_panel", "set_utility_torch_night", "set_utility_powercut_torch_night",
     "Utility, torch: panel LED lit, switch I", "Utility, torch: panel LED dark, switch O"),
    ("pair_power_shopfront", "set_shopfront_scout_night", "set_shopfront_powercut_night",
     "Street at night, power on", "Street at night, power cut"),
    ("pair_alarm_shopfront", "set_shopfront_scout_night", "set_shopfront_alarm_night",
     "Armed, quiet", "Triggered: strobe"),
    ("pair_alarm_bellbox_street", "set_bellbox_street_night", "set_bellbox_street_alarm_night",
     "Bell box from across the street: quiet", "Bell box from across the street: sounding"),
    ("pair_alarm_glassbreak", "set_window_glassbreak_close_night", "set_window_glassbreak_tripped_night",
     "Glass-break, normal", "Glass-break, tripped (LED latched)"),
    ("pair_camera_showroom", "set_showroom_camera_night", "set_showroom_camera_powercut_night",
     "Showroom camera live: beam, LED", "Showroom camera dead (power cut)"),
    ("pair_camera_corridor", "set_corridor_north_night", "set_corridor_camera_powercut_night",
     "Corridor camera live", "Corridor camera dead (power cut)"),
    ("pair_camera_strongroom", "set_strongroom_camera_night", "set_strongroom_camera_powercut_night",
     "Strong room camera live", "Strong room camera dead (power cut)"),
    ("pair_light_showroom_ceiling", "set_showroom_ceiling_day", "set_showroom_ceiling_night",
     "Day: showroom spots on", "Night: spots off, security downlight on"),
    ("pair_light_window_profile", "set_window_profile_day", "set_window_profile_night",
     "Window LED profile on (day)", "Off (night)"),
    ("pair_light_island", "set_island_strip_day", "set_island_strip_night", "Island strip on (day)", "Off (night)"),
    ("pair_light_batten_corridor", "set_corridor_north_day", "set_corridor_north_night",
     "Corridor batten on (day)", "Off (night)"),
]
STUDIO_PAIRS = [
    ("pair_studio_downlight", "SM_Fit_Downlight_A_detail_off", "SM_Fit_Downlight_A_detail", "Showroom downlight off", "On"),
    ("pair_studio_downlight_security", "SM_Fit_Downlight_Security_A_detail_off", "SM_Fit_Downlight_Security_A_detail",
     "Security downlight off", "On"),
    ("pair_studio_batten", "SM_Fit_Batten_A_off_34", "SM_Fit_Batten_A_lit_34", "Batten off", "On"),
    ("pair_studio_led_profile", "SM_Fit_LEDProfile_Window_A_off_34", "SM_Fit_LEDProfile_Window_A_lit_34",
     "Window LED profile off", "On"),
    ("pair_studio_led_island", "SM_Fit_LEDStrip_Island_A_off_34", "SM_Fit_LEDStrip_Island_A_lit_34",
     "Island strip off", "On"),
    ("pair_studio_fusebox_switch", "SM_Sec_FuseBox_A_detail_on", "SM_Sec_FuseBox_A_detail",
     "Main switch I: power on (0.4 m)", "Main switch O: power cut (0.4 m)"),
    ("pair_studio_panel", "SM_Sec_AlarmPanel_A_34", "SM_Sec_AlarmPanel_A_power_cut_34", "Panel powered: LED lit",
     "Power cut: LED dark"),
    ("pair_studio_bellbox", "SM_Sec_BellBox_A_34", "SM_Sec_BellBox_A_sounding_34", "Bell box quiet", "Sounding: strobe"),
    ("pair_studio_glassbreak", "SM_Sec_GlassBreak_A_34", "SM_Sec_GlassBreak_A_tripped_34", "Glass-break normal",
     "Tripped: LED"),
    ("pair_studio_camera", "SM_Sec_Camera_A_installed_34", "SM_Sec_Camera_A_power_cut_34", "Camera live: LED lit",
     "Power cut: LED dark"),
]
REWORKED = ["SM_Sec_FuseBox_A", "SM_Sec_AlarmPanel_A", "SM_Sec_GlassBreak_A", "SM_Sec_PIR_A", "SM_Sec_Contact_Window_A",
            "SM_Fit_Downlight_A", "SM_Fit_Downlight_Security_A"]


def _calibrate(scene, S_, materials, out, log, cam, target, zone, ph, flags, room, key, use_torch):
    """Key one room into the middle of its band: quick renders (25 percent, 24 samples), the room's lights scaled
    until the view's mean log luminance is within 8 percent of the band's centre (at most 5 passes, factor 0.05 to
    8). Only the room's own lights move (practicals included: their emitters stay at game strength)."""
    lo, hi = BAND[(zone, ph)]
    tgt = math.sqrt(lo * hi)
    k = key.get(room, 1.0)
    pct, smp = scene.render.resolution_percentage, scene.cycles.samples
    scene.render.resolution_percentage, scene.cycles.samples = 25, 24
    tmp = os.path.join(out, "_calib.png")
    m = None
    for i in range(5):
        key[room] = k
        set_state(S_, materials, ph, flags, key)
        # the room is keyed without the camera beams: in the game the baked fill does not depend on them, and keyed
        # with them a beam's flood drove the room to the 0.05 floor and its power-cut view to black
        for b, c in S_["beams"].values():
            b.hide_render = c.hide_render = True
        torch(scene, S_["coll"], cam, target, use_torch)
        R.camera(scene, "Cam", geo.unity_to_blender(cam), geo.unity_to_blender(target), fov=R.PLAYER_FOV)
        scene.view_settings.exposure = EXPOSURE[ph]
        bpy.ops.render.render(write_still=False)
        bpy.data.images["Render Result"].save_render(tmp)
        m = R.image_stats(tmp)["mean_log_luminance"]
        if abs(math.log(m / tgt)) < 0.08:
            break
        k = max(0.05, min(8.0, k * (tgt / m) ** 1.15))
    scene.render.resolution_percentage, scene.cycles.samples = pct, smp
    for f in (tmp, tmp.replace(".png", ".jpg")):
        if os.path.isfile(f):
            os.remove(f)
    log(f"  key {room} {ph}: x{k:.3f} -> {m:.4f} (band {lo}..{hi})")
    return k


def render_set(scene, rigs, materials, out, log, only=None):
    S_ = build_set(scene, rigs, materials, log)
    results = {}
    fuse = next((v for k, v in S_["inst"].items() if k == "Fuse Box"), None)
    keys = {}
    EVENT_FLAGS = ("alarm", "tripped", "powercut")
    for name, zone, cam, target, phases, flags, use_torch in VIEWS:
        if only and name not in only:
            continue
        room = room_of(cam)
        for ph in phases:
            MAT.set_emit_scale(materials, EMIT_REVIEW[ph], EMIT_GAIN)
            if fuse:
                r_, made, root, pl = fuse
                st = ("power_cut" if "powercut" in flags else "open") if "open" in flags else "rest"
                pose(r_, st, materials, made)
            torch(scene, S_["coll"], cam, target, use_torch)
            # each camera position is keyed once per phase on its plain state (no alarm, trip or power cut; the torch
            # on where the view has it): the lights of the room the camera stands in are scaled into the band. The
            # state views from the same position (alarm, tripped, power cut) reuse that key, so a pair differs only by
            # its state.
            gk = (tuple(cam), tuple(target), ph, use_torch)
            plain = tuple(f for f in flags if f not in EVENT_FLAGS)
            if gk not in keys:
                kd = {}
                _calibrate(scene, S_, materials, out, log, cam, target, zone, ph, plain, room, kd, use_torch)
                keys[gk] = kd
            set_state(S_, materials, ph, flags, keys[gk])
            torch(scene, S_["coll"], cam, target, use_torch)
            R.camera(scene, "Cam", geo.unity_to_blender(cam), geo.unity_to_blender(target), fov=R.PLAYER_FOV)
            scene.view_settings.exposure = EXPOSURE[ph]
            fname = f"{name}_{ph}"
            stats = R.render(scene, os.path.join(out, fname + ".png"), log)
            band = BAND[(zone, ph)]
            m = stats["mean_log_luminance"]
            results[fname] = {"file": fname + ".png", "key": ph, "flags": list(flags), "player_torch": use_torch,
                              "camera_unity": cam, "target_unity": target, "exposure_stops": EXPOSURE[ph],
                              "room": room, "room_key_factor": round(keys[gk].get(room, 1.0), 3),
                              "band_5_1": band, "in_band": band[0] <= m <= band[1], "stats": stats}
    S_["coll"].hide_render = True
    S_["day"].hide_render = S_["night"].hide_render = True
    scene.view_settings.exposure = 0.0
    results["_keys"] = [{"camera_unity": list(k[0]), "phase": k[2], "torch": k[3],
                         "room_factor": {r: round(v, 3) for r, v in d.items()}} for k, d in keys.items()]
    return results


# ---------------------------------------------------------------- side-by-side sheets

def compose(scene, cells, cols, out_path, title, log, cell_w=960):
    """A sheet of images on emissive planes under an orthographic camera, Standard view transform (the pixels as
    rendered), each with its caption below. cells: [(png path, caption)]."""
    saved = (scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure,
             scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples, scene.cycles.use_denoising,
             scene.camera)
    hidden = [c for c in bpy.data.collections if not c.hide_render]
    for c in hidden:
        c.hide_render = True
    coll = bpy.data.collections.new("Sheet")
    scene.collection.children.link(coll)
    made = []
    rows = (len(cells) + cols - 1) // cols
    W_, H_, gap, cap = 1.6, 0.9, 0.04, 0.10
    txt_mat = bpy.data.materials.get("REVIEW_Text") or bpy.data.materials.new("REVIEW_Text")
    txt_mat.use_nodes = True
    tb = txt_mat.node_tree.nodes["Principled BSDF"]
    tb.inputs["Base Color"].default_value = (0, 0, 0, 1)
    tb.inputs["Emission Color"].default_value = (0.85, 0.85, 0.85, 1)
    tb.inputs["Emission Strength"].default_value = 1.0
    for i, (path, caption) in enumerate(cells):
        r_, c_ = divmod(i, cols)
        x = c_ * (W_ + gap)
        z = -r_ * (H_ + cap + gap)
        if path and os.path.isfile(path):
            img = bpy.data.images.load(path, check_existing=False)
            img.colorspace_settings.name = "sRGB"
            mat = bpy.data.materials.new("SHEET_" + os.path.basename(path))
            mat.use_nodes = True
            nt = mat.node_tree
            for nd in list(nt.nodes):
                nt.nodes.remove(nd)
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            em = nt.nodes.new("ShaderNodeEmission")
            o_ = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(tex.outputs["Color"], em.inputs["Color"])
            nt.links.new(em.outputs[0], o_.inputs["Surface"])
            bpy.ops.mesh.primitive_plane_add(size=1.0)
            pl = bpy.context.active_object
            for cl in pl.users_collection:
                cl.objects.unlink(pl)
            coll.objects.link(pl)
            aspect = img.size[0] / max(1, img.size[1])
            pl.scale = (min(W_, H_ * aspect), min(W_, H_ * aspect) / aspect, 1)
            pl.rotation_euler = (math.radians(90), 0, 0)
            pl.location = (x + W_ / 2, 0, z - H_ / 2)
            pl.data.materials.append(mat)
            made.append(pl)
        cu = bpy.data.curves.new("SHEET_cap", "FONT")
        cu.body = caption
        cu.size = 0.045
        cu.align_x = "CENTER"
        to = bpy.data.objects.new("SHEET_cap", cu)
        coll.objects.link(to)
        to.data.materials.append(txt_mat)
        to.rotation_euler = (math.radians(90), 0, 0)
        to.location = (x + W_ / 2, -0.01, z - H_ - 0.065)
        made.append(to)
    cu = bpy.data.curves.new("SHEET_title", "FONT")
    cu.body = title
    cu.size = 0.05
    to = bpy.data.objects.new("SHEET_title", cu)
    coll.objects.link(to)
    to.data.materials.append(txt_mat)
    to.rotation_euler = (math.radians(90), 0, 0)
    to.location = (0.0, -0.01, 0.06)
    total_w = cols * W_ + (cols - 1) * gap
    total_h = rows * (H_ + cap + gap) + 0.12
    fw, fh = total_w * 1.03, total_h * 1.03
    scene.render.resolution_x = int(cell_w * cols * 1.03)
    scene.render.resolution_y = max(200, int(round(scene.render.resolution_x * fh / fw)))
    cam = R.camera(scene, "SheetCam", (total_w / 2, -10.0, 0.12 - total_h / 2), (total_w / 2, 0.0, 0.12 - total_h / 2),
                   ortho=max(fw, fh))
    cam.data.sensor_fit = "AUTO"            # the ortho scale spans the larger side of the frame
    cam.data.ortho_scale = max(fw, fh)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.cycles.samples, scene.cycles.use_denoising = 4, False
    R.world(scene, "#202020", 1.0)
    R.render(scene, out_path, None)
    for o in made + [cam, to]:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(coll)
    for c in hidden:
        c.hide_render = False
    (scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure,
     scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples, scene.cycles.use_denoising,
     scene.camera) = saved
    log(f"sheet {os.path.basename(out_path)}")
    return os.path.basename(out_path)


def make_sheets(scene, out, log):
    made = {}
    prev = os.path.join(os.path.dirname(out), "round1")
    jobs = []
    for name, a, b, ca, cb in SET_PAIRS + STUDIO_PAIRS:
        pa, pb = os.path.join(out, a + ".png"), os.path.join(out, b + ".png")
        if os.path.isfile(pa) and os.path.isfile(pb):
            jobs.append((name, [(pa, ca), (pb, cb)], name, 960))
    for m in REWORKED:
        cells = []
        for v in ("_34", "_detail", "_elevation"):
            cells += [(os.path.join(prev, m + v + ".png"), f"round 1 {v[1:]}"), (os.path.join(out, m + v + ".png"),
                                                                                f"round 2 {v[1:]}")]
        jobs.append(("compare_" + m, cells, f"{m}: round 1 | round 2", 900))
    for name, cells, title, cw in jobs:
        try:
            made[name] = compose(scene, cells, 2, os.path.join(out, name + ".png"), title, log, cell_w=cw)
        except Exception as ex:          # a sheet must never cost the metrics of a run
            log(f"sheet {name} failed: {ex!r}")
    return made


# ---------------------------------------------------------------- decisions and integration

DECISIONS = [
    "Real product dimensions win over the greybox boxes where they differ (alarm panel 320 x 398 x 121 against a 180 x "
    "500 x 400 box, glass-break 50 x 70 x 25 against 120 x 120 x 20, bell box 197 x 325 x 55 against 400 x 350 x 100, "
    "exit box 390 x 192 x 60 against a 500 x 150 x 30 emitter): each model is centred on its box with its back on the "
    "same wall face; integration gives the new box. The fuse box (800 x 600 x 150) and the downlights (the builder's "
    "boxes) fit exactly.",
    "Contacts sit where a reed works: the window and hatch contacts move from the wall and ceiling (80 and 200 mm from "
    "their moving leaves) to the reveal next to the casement and the top of the hatch opening under the lid, each with "
    "its magnet as its own part that rides on the leaf.",
    "The front door contact is batch 02's SM_Door_Contact_A (the installer uses one product line), at the head stop "
    "like the secure doors (door-local 0.53, 2.0548, 0.0385): not rebuilt here, placed in the set and in integration.",
    "Camera: a box camera in a cast housing on an auto-pan scanner, the kind of sweeping camera a shop of this age has. "
    "The head part's pivot is the game's head origin; the knuckle ball sits on it, so the game's pitch and yaw turn "
    "the head as a real tilt and pan would. The lens is 0.10 m ahead of and 0.08 m below the pivot: a Lens_Point "
    "empty marks it for the beam.",
    "PIR (round 2, review ruling): built for the level that arms interior motion (M7) and not placed in level 1 or in "
    "any level 1 set view: a device that looks like a threat and never acts would teach the tutorial player a false "
    "rule (GDD 12, 13.3).",
    "Every emitter the game switches is its own part with one slot (Practical swaps a renderer's sharedMaterial).",
    "Aged classes: detectors, contacts, the bell box and conduit are yellowed ABS (Plastic_White_Aged); the batch 02 "
    "keypad and contacts stay Plastic_White (a later replacement: real installations mix them).",
    "Wear rides in the batch 08 'Wear' vertex colour mask (R chips and scuffs, G polish, B dust), read by DryRun/Wear "
    "Lit: dust on everything that looks up, chips on the enclosure corners, polish at the lid screws, fuse box lock, "
    "the main switch and the door's opening edge, grime runs under the bell box louvres.",
    "The old paint halo (Paint_Wall_Old) is a part of the exit sign only, widened in round 2 to where an older, larger "
    "sign hung (14 mm above, 13 mm to one side): at 2.3 m the 1 mm ring of round 1 was sub-pixel. The panel and fuse "
    "box are on the basement's sealed concrete, which nobody repaints.",
    "LODs keep the hierarchy (export_lods_nested): a door, lid, switch or camera head keeps its pivot and state at a "
    "distance; parts under 60 triangles (LEDs, lenses) are copied whole.",
    "Fine print (under about 5 mm cap height) is ink bars, not glyphs: geometry lettering cost 150 to 600 triangles a "
    "line and would have broken the 3 k budget of the panel and the 8 k of the fuse box. The strings are in each "
    "model's printed_text for a texture in the Unity package; headings (INTRUDER ALARM, ALARM, DISTRIBUTION BOARD, "
    "CIRCUIT CHART, CCTV, 12V 17Ah, MAIN SWITCH) are real glyphs.",
    "Round 2: no cable, conduit or trunking ends in the air on any model: each ends in the slab soffit, a trunking, a "
    "junction box or a grommet into the wall or reveal (review B2).",
    "Round 2 materials: Paint_White_Fitting is merged into Plastic_White; every switched diffuser carries one off "
    "class, Emit_Diffuser, and its emitter names the lit colour (Emit_Warm, Emit_Cool, Emit_Display: materials only); "
    "Plastic_Red is new for the main switch handle. The PIR's Fresnel window is Plastic_White_Aged on a Plastic_White "
    "body (a step darker, no new class).",
    "Round 2 review renders: emitters at their game HDR strength under the fixed exposure (B1); dust in the review "
    "materials is a soft value step under 15 percent with a 0.4 mm grain (materials.soften_dust; the Wear mask and the "
    "Unity shader are unchanged).",
    "Review set only (nothing exported): level_l1's grey prop blocks for the fuse box and the alarm panel are removed "
    "(these models replace them); the light keys are level_l1's as batches 01 and 02 used them, unchanged "
    "(its night fills are point lights 0.6 m under the ceiling: they paint ceiling hot spots the game's probes do not "
    "show); the roof hatch opening is cut into the staff "
    "room ceiling and a context lid, ladder and basement casement are added. The player's torch in the *_torch views "
    "is an assumption (GDD 12 question 2), as in batch 08.",
    "Review set key (round 2, B1 and the 5.1 bands): level_l1's lights are grouped by the room they stand in; each "
    "camera position is keyed once per phase on its plain state, the lights of the room it stands in scaled into the "
    "centre of the band (factor 0.05 to 8, sets._keys and each view's room_key_factor). The state views from the same "
    "position (alarm, tripped, power cut) reuse that key, so a pair differs only by its state; views of one room from "
    "different positions can carry different factors (a framing into a lit ceiling needs less than a wide view). With the power cut "
    "the mains lights go off; the room fills stay, as the game's baked Night probes do (a cut does not rebake them); the street, the moon, the "
    "exit signs and the alley stay. Event lights (camera beams with their cones, the strobe, the torch) are not keyed. "
    "level_l1 itself is unchanged.",
]

INTEGRATION_COMMON = [
    "Import every SM_Sec_* and SM_Fit_* FBX nested (root plus parts, as batch 08's ArtImport); map the slots through a "
    "new MaterialLibrary table: the Batch04 classes of ART_PIPELINE 3 on DryRun/Wear Lit (they carry the Wear mask), "
    "the Emit_* classes on LightingPass's Fittings materials as listed.",
    "Practical: point each emitter part's MeshRenderer at the practical that drove the stand-in (emitters = [part]); "
    "onMaterial = the lit Fittings material, offMaterial = an unlit material of the class's albedo (opal for "
    "diffusers): Fittings.dark (#292929) reads as a black diffuser by day.",
    "No colliders on any model; the builder boxes keep theirs (a stand-in that moves to the model's new box keeps its "
    "collider size: see each model's integration line).",
]


TICKETS = [
    dict(package="Level (JewellerBuilder, SecurityPass, LightingPass)", ruling="review round 1: accept real dimensions",
         ticket="Shrink the stand-in boxes of the alarm panel, glass-break detectors, bell box and exit signs to the "
                "models (each model's integration line gives the box) and move the read points to the models' Focus "
                "empties; the boxes keep their colliders."),
    dict(package="Level (SecurityPass, JewellerBuilder)", ruling="review round 1: contacts in the frames (GDD 14.9 #30)",
         ticket="Move the window and roof hatch contact boxes to the switches (coordinates in the integration lines); "
                "cut the roof hatch opening in the staff room ceiling slab (it is solid; the review set cuts it by a "
                "boolean); the hatch contact's lock-facts read volume goes on its ceiling junction box."),
    dict(package="Level (LightingPass)", ruling="review round 1: no room without a fitting (pillar 1)",
         ticket="Place SM_Fit_Batten_A in the stockroom, strong room, utility, storage and basement stairs as a "
                "fitting with its practical, switched off by day and night by the existing rule; no light added."),
    dict(package="Code (FuseBox.cs, guard repair)", ruling="review round 1: B6",
         ticket="FuseBox.Interact only calls HeistState.SetPower(false): it must also open the Door (0 to 110 degrees) "
                "and turn Main_Switch to -90 (O); the guard's repair must turn Main_Switch back to 0 (I) and shut the "
                "door. Until then the box shows door shut and switch I with the power out."),
    dict(package="Code (Practical, LightingPass)", ruling="review round 1: B5",
         ticket="Exit signs: Practical ExitSign emitters = [Legend] only; Legend_Figure and LED_Charge get their own "
                "always-lit materials outside the practical."),
    dict(package="Gameplay (SecurityCamera)", ruling="review round 1: recommended",
         ticket="Move the beam light and the Sight origin to the camera's Lens_Point (0.13 m from the pivot), so the "
                "beam leaves the lens."),
    dict(package="Batch05_SafeLoot", ruling="review round 1",
         ticket="Build the seismic detector on the safe with the safe (GDD 13.3 Z7, 13.11)."),
]


def integration(rig):
    t = rig.tag
    lines = {
        "AlarmPanel": "Replaces the 'Alarm Panel' box's renderer at (9.9, -1.35, 12.0) yaw -90 (back on the east wall). The "
                      "box can shrink to the model (x 9.779..9.9, y -1.549..-1.151, z 11.8375..12.1625). Move LightingPass "
                      "'Panel LED' into LED_Power (world x 9.777, y -1.2, z 12.1): it now sits 59 mm in front of the lid.",
        "FuseBox": "Replaces 'Fuse Box' at (9.9, -1.1, 11.3) yaw -90: exact box fit (the trunking and the supply run "
                   "0.5 m up to the slab beyond it). Door: 0 to 110 degrees about its hinge. Main_Switch: a quarter "
                   "turn, 0 (I, handle vertical) to -90 (O, horizontal) about the plate normal. FuseBox.Interact must "
                   "open the Door to 110 and turn Main_Switch to -90 when it cuts the power, and the guard's repair "
                   "must turn it back to 0 and shut the door (ticket: today it only calls SetPower(false)).",
        "Camera": "Root at each camera's position (identity rotation): Mount replaces Plate and Stem; Head goes under the "
                  "game's Head transform at local identity and replaces Housing. Beam light and Sight origin: Lens_Point "
                  "(a gameplay change of 0.13 m, optional). LED_Status (5 mm, under the housing near the front, seen from below): Practical Standby.",
        "GlassBreak": "Replaces 'Glass Break West/East' renderers at (0.96 / 9.06, 1.76, 0.85) yaw 180 on the partition's "
                      "street face. LED_Alarm stays dark in L1 (no Practical kind for it: review ruling); the siren "
                      "and strobe carry the event. Check in Unity that the smaller detector still counts as seen "
                      "from the showroom (GDD 13.11).",
        "PIR": "Not in level 1 (review ruling): for the level that arms interior motion (M7). No placement, no "
               "stand-in; LED_WalkTest dark until that level gives it a Practical.",
        "BellBox": "Replaces 'Bell Box' (renderer) and 'Bell Box Strobe' (becomes Lens_Strobe: Practical Strobe emitters "
                   "= [Lens_Strobe]); 'Alarm Strobe' light to Strobe_Point (world 8.5, 2.6875, -0.165), aimed as now.",
        "ContactWindow": "Switch at (8.85, -0.70, 13.9665) yaw -90 on the east reveal; Magnet under "
                         "Traversals/Basement Window/Window Pane (keep its world pose). Move the sensor box to the switch "
                         "(x 8.837..8.85, y -0.73..-0.67, z 13.955..13.978).",
        "ContactHatch": "Switch at (1.25, 3.165, 13.05) yaw -90 on the opening's east reveal, under the lid; Magnet under "
                        "Traversals/Roof Hatch/Hatch Lid. Needs the hatch opening in the staff room ceiling (the level's "
                        "slab is solid there); the junction box hangs on the ceiling at x 1.37.",
        "ExitSign": "Replaces the three exit-sign emitters (renderers only, their lights stay): Practical ExitSign "
                    "emitters = [Legend] ONLY, onMaterial Fittings.green. Practical.Show puts its one onMaterial on "
                    "every listed emitter, so the white pictogram would turn green and vanish: Legend_Figure gets its "
                    "own always-lit white material (Emit_ExitWhite lit, #F4FFF8 x4) and LED_Charge an always-lit "
                    "green (Fittings.green), both assigned directly, outside the practical. Halo: the older paint "
                    "where a larger sign hung; hide it on the front sign if the showroom wall should read fresh.",
        "Downlight": "Replaces the six showroom fitting emitters at y 3.0 (exact fit): Practical Mains (day) emitters = "
                     "[Diffuser] (the 45 mm source up in the reflector), onMaterial Fittings.warm, offMaterial the "
                     "shared Emit_Diffuser off material. The spot light stays at the fitting (60 degrees).",
        "DownlightSec": "Replaces 'Security Downlight Fitting' at (5.0, 3.0, 3.4) (exact fit): Practical Mains (night), "
                        "emitters = [Diffuser], onMaterial Fittings.warm, offMaterial Emit_Diffuser; its spot stays "
                        "(50 degrees).",
        "Batten": "Replaces the seven '<Day Light> Batten' emitters at y 3.0 (long axis along z): Practical Mains (day) "
                  "emitters = [Diffuser], onMaterial Fittings.cool, offMaterial Emit_Diffuser. The junction box stands "
                  "0.7 m north of each centre on the ceiling. Also the fitting for the stockroom, strong room, utility, "
                  "storage and basement stairs, switched off (ticket for LightingPass).",
        "LEDWindow": "Replaces 'Display Strip West/East' at (1.675 / 8.325, 1.95, 0.27) on the pelmet underside: "
                     "emitters = [Diffuser], onMaterial Fittings.display, offMaterial Emit_Diffuser.",
        "LEDIsland": "Replaces 'Display Strip Island': the emitter box lies inside batch 01's solid profile; this strip "
                     "sits on the profile's underside (y 1.2535..1.255).",
    }
    return INTEGRATION_COMMON[:0] + [lines.get(t, "")]


def material_table():
    rows = {}
    for name, spec in MAT.SECURITY_CLASSES.items():
        luma = MAT.albedo_luma(spec["albedo"])
        rows[name] = {"albedo": spec["albedo"], "metallic": spec["metallic"], "smoothness": spec["smooth"],
                      "luma_srgb": luma, "albedo_rule_40_235": 40 <= luma <= 235, "unity": spec["unity"]}
        if name in MAT.EMIT_ON:
            rows[name]["lit"] = {"colour": MAT.EMIT_ON[name][0], "strength": MAT.EMIT_ON[name][1]}
    for name, off in MAT.EMIT_LIT_ONLY.items():
        rows[name] = {"lit_only": True, "off_class": off, "lit": {"colour": MAT.EMIT_ON[name][0],
                                                                  "strength": MAT.EMIT_ON[name][1]},
                      "unity": {"Emit_Warm": "LightingPass Fittings.warm", "Emit_Cool": "LightingPass Fittings.cool",
                                "Emit_Display": "LightingPass Fittings.display"}[name],
                      "note": "a lit material only: no mesh carries it; the diffuser slot is the off class"}
    for old, new in MAT.MERGED_SECURITY_CLASSES.items():
        rows[old] = {"merged_into": new, "note": "review round 1: within 1 luma and 0.05 smoothness of the target"}
    return rows


# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    round_no = int(argv[argv.index("--round") + 1]) if "--round" in argv else 1
    no_render = "--no-render" in argv
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    sets_only = "--sets-only" in argv
    studio_only = "--studio-only" in argv
    view_only = argv[argv.index("--views") + 1].split(",") if "--views" in argv else None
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
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    materials = MAT.build_all()
    MAT.build_tool_details(materials)
    MAT.build_security_details(materials)
    softened = MAT.soften_dust(materials, list(MAT.WEAR_PROFILE) + list(MAT.SECURITY_WEAR))
    log(f"soft dust on {len(softened)} classes")
    coll = bpy.data.collections.new("Models")
    scene.collection.children.link(coll)
    rigs = build_rigs()
    for r_ in rigs:
        RG.realize(r_, coll, materials)
    export_dir = os.path.join(REPO, "Art", "Export", BATCH)
    metrics = {}
    for r_ in rigs:
        RG.reset(r_)
        r_.root.matrix_world = Matrix.Identity(4)
        bpy.context.view_layer.update()
        fbx = RG.export_nested(r_, export_dir)
        trip = RG.roundtrip(r_, fbx, log)
        lods = RG.export_lods_nested(r_, export_dir) if r_.lods else []
        metrics[r_.name] = rig_metrics(r_, fbx, trip, lods)
        metrics[r_.name]["integration"] = integration(r_)
        e = metrics[r_.name]
        log(f"{r_.name}: {e['triangles']} tris of {e['budget']}, size {e['size_unity']}, open edges {e['open_edges']}, "
            f"small {e['faces_under_0_01_mm2']}, zero {e['zero_area_faces']}, refs "
            f"{[(x['what'], x.get('deviation_pct')) for x in e['reference']]}, footprint {e['footprint'].get('match')}, "
            f"lods {[d['triangles'] for d in e['lods']]}, trip {trip['ok']}")
    extra = {"decisions": DECISIONS, "integration": INTEGRATION_COMMON, "materials_added": material_table(),
             "exposure_fixed": EXPOSURE,
             "review_emission_scale": {"value": EMIT_REVIEW, "gain": EMIT_GAIN, "note": "round 2: every emitter at its "
                                       "Unity HDR strength (materials_added lit.strength) under the fixed exposure; "
                                       "where it blooms or clips, that is the information (review B1)"},
             "review_dust": {"classes": softened, "note": "review materials only: dust as a soft value step (at most "
                             "about 15 percent, 0.4 mm grain), materials.soften_dust; the exported Wear mask is the "
                             "same B channel"},
             "tickets": TICKETS,
             "level_status": {"SM_Sec_PIR_A": "M7: not placed in level 1, in no level 1 set view (review ruling)"}}
    views = {}
    if not no_render:
        device = R.setup_cycles(scene, samples=96)
        log(f"cycles device {device}")
        MAT.set_emit_scale(materials, EMIT_REVIEW["studio"], EMIT_GAIN)
        studio_coll, cove, lights = RV.studio(scene, materials)
        clay, wire = clay_material(), wire_material()
        if not sets_only:
            for r_ in rigs:
                if only and r_.name not in only:
                    continue
                studio_coll.hide_render = False
                views[r_.name] = studio_views(scene, r_, rigs, materials, out, log, cove, lights, clay, wire)
            if only is None:
                extra["contact_sheet"] = contact_sheet(scene, rigs, metrics, materials, out, log, cove, lights)
        if not studio_only and only is None:
            studio_coll.hide_render = True
            for r_ in rigs:
                for p in r_.parts:
                    p.obj.hide_render = True
            extra["sets"] = render_set(scene, rigs, materials, out, log, view_only)
        if only is None and not studio_only:
            extra["sheets"] = make_sheets(scene, out, log)
    mpath = os.path.join(out, "metrics.json")
    if os.path.isfile(mpath) and (only or sets_only or studio_only or view_only):
        old = json.load(open(mpath, encoding="utf-8"))
        merged = old.get("views", {})
        merged.update(views)
        views = merged
        for k in ("contact_sheet", "sets", "sheets"):
            if k in old and k not in extra:
                extra[k] = old[k]
            elif k == "sets" and k in old and view_only:
                o2 = old[k]
                o2.update(extra[k])
                extra[k] = o2
    RV.write_metrics(mpath, BATCH, round_no, metrics, views, extra)
    # the Unity package reads the batch's metrics from the export folder (as GearPass does for batch 08)
    import shutil
    shutil.copyfile(mpath, os.path.join(export_dir, "metrics.json"))
    for o in scene.objects:
        o.select_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, BATCH + ".blend"), compress=True)
    log(f"done in {time.time() - t0:.0f} s")
    logf.close()


if __name__ == "__main__":
    main()
