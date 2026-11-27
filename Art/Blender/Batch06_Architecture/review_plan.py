"""Which views each assembly gets (studio): elevations, three-quarter views, every state, clay, wire, details."""

import bpy
from mathutils import Matrix, Vector

from common import A, SYS
import shopfront as SF
import views as V

STREET, INSIDE = (0, -1, 0), (0, 1, 0)

# name -> list of (view name, point in assembly coordinates (Blender), direction from the point, distance, state)
DETAILS = {}


def _win_details(side):
    W = SF.OPENINGS[side][1] - SF.OPENINGS[side][0]
    xc = sum(SF.OPENINGS[side]) / 2
    mx = SF.MULLIONS[side] - xc
    X0 = -W / 2 + SF.JOINT
    sgn = 1 if mx > 0 else -1
    tz = SF.TRANSOM_U - SF.SILL_U
    return [
        ("detail_bead_corner_inside", (X0 + SF.SL, SYS["yi"], SF.JOINT + SF.SL), (0.45, 1, 0.55), 0.30, None),
        ("detail_gasket_corner_street", (X0 + SF.SL, SYS["yo"], SF.JOINT + SF.SL), (0.45, -1, 0.5), 0.30, None),
        ("detail_mullion_transom_street", (mx, SYS["yo"], tz + SF.SL / 2), (-0.35 * sgn, -1, 0.25), 0.35, None),
        ("detail_cill_riser", (X0 + 0.3, -0.12, 0.0), (0.4, -1, 0.35), 0.55, None),
        ("detail_smash_hole_street", None, (0.25, -1, 0.15), 0.55, {"Glass": "Broken"}),
    ]


def plan(asm):
    n = asm.name
    if n.startswith("SM_Shopfront_Window_"):
        return dict(elev=[("street", STREET), ("inside", INSIDE)], tq=[("", STREET, 35, 18), ("inside", INSIDE, 35, 18)],
                    details=_win_details(n.split("_")[-1]), state_dist=1.5, state_target="Impact_Point")
    if n == "SM_Door_Leaf_Front_B":
        lw, yo, yi = SF.LW, SYS["yo"], SYS["yi"]
        return dict(elev=[("street", STREET), ("inside", INSIDE)], tq=[("", STREET, 30, 15), ("inside", INSIDE, 30, 15)],
                    details=[
                        ("detail_handle_lock_street", (SF.PULL_X + 0.01, yo - 0.04, SF.LOCK_Z + 0.02), (-0.5, -1, 0.15), 0.30, None),
                        ("detail_thumbturn_pushplate_inside", (lw - 0.04, yi + 0.01, 1.13), (-0.5, 1, 0.1), 0.30, None),
                        ("detail_thumbturn_unlocked", (lw - SF.BACKSET, yi + 0.01, SF.LOCK_Z), (-0.4, 1, 0.2), 0.25, {"Lock": "Unlocked"}),
                        ("detail_lock_edge_bolt", (lw, 0.0, SF.LOCK_Z), (1, -0.5, 0.15), 0.28, {"Lock": "Locked"}),
                        ("detail_letter_plate_street", (lw / 2, yo, SF.MID_C), (0.2, -1, 0.25), 0.40, None),
                        ("detail_letter_cowl_inside", (lw / 2, yi + 0.03, SF.MID_C), (0.45, 1, 0.35), 0.45, None),
                        ("detail_glazing_bead_inside", (SF.STILE, yi, SF.MID_C + SF.MID / 2), (0.4, 1, 0.5), 0.25, None),
                        ("detail_sign_open_street", (lw / 2 - 0.05, 0.04, 1.47), (0.1, -1, 0.05), 0.55, {"Sign": "Open"}),
                        ("detail_sign_closed_street", (lw / 2 - 0.05, 0.04, 1.47), (0.1, -1, 0.05), 0.55, {"Sign": "Closed"}),
                        ("detail_sign_open_1m", (lw / 2 - 0.05, 0.04, 1.47), (0.15, -1, 0.15), 1.0, {"Sign": "Open"}),
                        ("detail_smash_hole_street", None, (0.25, -1, 0.15), 0.55, {"Glass": "Broken"}),
                    ], state_dist=0.9, state_target="Impact_Point")
    if n == "SM_Door_Frame_Front_B":
        return dict(elev=[("street", STREET), ("inside", INSIDE)], tq=[("", STREET, 30, 15), ("inside", INSIDE, 30, 15)],
                    details=[
                        ("detail_pivot_jamb_floor_spring", (0.0, -0.02, 0.02), (0.35, -1, 0.9), 0.40, None),
                        ("detail_pivot_jamb_radius_plan", (-0.01, 0.0, 1.0), (0.2, -0.6, 1.0), 0.22, None),
                        ("detail_keep_lock_jamb", (1.061, 0.0, 1.02), (-1, -0.5, 0.1), 0.30, None),
                        ("detail_threshold_wear", (0.53, 0.0, 0.0), (0.2, -1, 0.9), 0.6, None),
                    ], state_dist=None, state_target=None)
    if n == "SM_Shopfront_Fascia_A":
        return dict(elev=[("street", STREET)], tq=[("", STREET, 25, 12)],
                    details=[("detail_letters", (0.0, -0.06, 0.35), (0.3, -1, 0.1), 0.9, None),
                             ("detail_capping_end", (SF.FX1 - 5.0, -0.06, 0.55), (0.6, -1, 0.3), 0.35, None),
                             ("detail_bellbox_panel", (SF.BELL[0] - 5.0, -0.05, SF.BELL[1] - SF.FY0), (0.0, -1, 0.0), 0.9, None)],
                    state_dist=None, state_target=None)
    try:
        import basement
        p = basement.plan(asm)
        if p:
            return p
    except ImportError:
        pass
    try:
        import circulation
        p = circulation.plan(asm)
        if p:
            return p
    except ImportError:
        pass
    try:
        import profiles
        p = profiles.plan(asm)
        if p:
            return p
    except ImportError:
        pass
    return dict(elev=[("front", tuple(asm.front))], tq=[("", tuple(asm.front), 35, 22)], details=[], state_dist=None,
                state_target=None)


def _empty(asm, name):
    return next((e for e in asm.empties if e["name"] == name), None)


def model_views(scene, asm, out, log, cove, lights, coll):
    pl = plan(asm)
    res = {}
    A.pose(asm)
    asm.root.matrix_world = Matrix.Identity(4)
    mn, _ = A.bounds(A.meshes(asm, visible_only=False))
    if mn.z < 0:                      # stand it on the studio floor (the stall riser hangs 0.6 m under the sill)
        asm.root.matrix_world = Matrix.Translation((0, 0, -mn.z))
    import bpy
    bpy.context.view_layer.update()
    for tag, face in pl["elev"]:
        res[f"elev_{tag}"] = V.elevation(scene, asm, out, f"{asm.name}_elev_{tag}", face, log, cove, lights, coll)
    base_mw = asm.root.matrix_world.copy()

    def lifted(on):
        """Views from below: the model is raised 2.6 m so the camera stays above the studio floor."""
        asm.root.matrix_world = (Matrix.Translation((0, 0, 2.6)) @ base_mw) if on else base_mw
        bpy.context.view_layer.update()

    for tag, d, az, el in pl["tq"]:
        dd = Vector(d)
        dvec = V_yaw(dd, az)
        k = f"{tag}_34" if tag else "34"
        lifted(el < 0)
        res[k] = V.frame_view(scene, asm, out, f"{asm.name}_{k}", dvec, el, log, cove, lights)
        lifted(False)
    clay, wire = V.clay_materials()
    for tag, mat in (("clay", clay), ("wire", wire)):
        ov = V.Override(A.meshes(asm, visible_only=False), mat)
        d = V_yaw(Vector(pl["tq"][0][1]), pl["tq"][0][2])
        lifted(pl["tq"][0][3] < 0)       # round 2: views from below were rendered under the studio floor (black)
        res[tag] = V.frame_view(scene, asm, out, f"{asm.name}_{tag}", d, pl["tq"][0][3], log, cove, lights)
        lifted(False)
        ov.restore()
    # every state of every group, at the state distance round the state target (or the whole model)
    for g, (states, default) in asm.groups.items():
        for s in states:
            A.pose(asm, {g: s})
            e = _empty(asm, pl.get("state_target")) if pl.get("state_target") else None
            tgt = (asm.root.matrix_world @ e["loc"]) if (e and g == "Glass") else None
            dist = pl["state_dist"] if (tgt is not None) else None
            for side, d in (("street", Vector((0.25, -1, 0))), ("inside", Vector((-0.25, 1, 0)))):
                if g != "Glass" and side == "inside":
                    continue
                name = f"{asm.name}_state_{g}_{s}_{side}"
                res[f"state_{g}_{s}_{side}"] = V.frame_view(scene, asm, out, name, d, 8, log, cove, lights,
                                                            fov=40.0 if tgt is not None else 28.0, target=tgt,
                                                            dist=dist)
    A.pose(asm)
    for name, pt, d, dist, state in pl["details"]:
        A.pose(asm, state)
        if pt is None:
            e = _empty(asm, pl.get("state_target"))
            pt = tuple(e["loc"])
        elif isinstance(pt, str):            # a part's pivot as posed (a lever on an open lid)
            pt = tuple(asm.root.matrix_world.inverted() @ asm.get(pt).obj.matrix_world.translation)
        lifted(d[2] < 0)
        res[name] = V.detail(scene, asm, out, f"{asm.name}_{name}", pt, d, dist, log, cove, lights)
        lifted(False)
    A.pose(asm)
    return res


def V_yaw(v, deg):
    import math
    a = math.radians(deg)
    return Vector((v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a), 0)).normalized()


BATCH_INTEGRATION = []
