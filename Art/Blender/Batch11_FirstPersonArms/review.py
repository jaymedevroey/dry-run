"""Batch11 review stage: the textured arms in the L1 building under the day and night keys, through the game's held
view, with and without hands; the studio set; the FBX with one action per grip; metrics.json.

The held view (HeldGearView) is a URP overlay camera at 55 degrees stacked on the 75 degree world camera, depth cleared,
so held things are always drawn over the world. Rest frames are rendered the same way: the world pass at 75 degrees
(arms and tools hidden from the camera but still in the light paths), the held pass at 55 degrees with a transparent
film (the building hidden from the camera, still lighting), then the held pass over the world pass. Work frames are
one pass at 75 degrees: the view's field of view goes to the world camera's at work.
"""

import importlib.util
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import actions as A
import armgeo as G
import armrig as AR
import armtex as TX
import grips as GR
import heldtools as HT

EXPOSURE = {"day": 1.42, "night": 3.42}       # the pipeline's fixed exposure per phase (Batch08, batch 01 round 2)
BACK_DOOR_STAND = ((4.85, HT.EYE, 14.025 + 0.85), (0.0, 0.0, -1.0))   # HeldGearCapture: keyway + normal * 0.85
SHOWROOM_STAND = ((4.5, HT.EYE, 2.6), (0.0, 0.0, 1.0))                 # HeldGearCapture: day-showroom rest
TORCH_W = 0.6


def load_b8():
    path = os.path.join(HT.REPO, "Art", "Blender", "Batch08_ToolsGear", "build.py")
    sys.path.insert(0, os.path.dirname(path))
    spec = importlib.util.spec_from_file_location("b8build", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def build_set(scene, mats, log):
    from drylib import level_l1 as L1
    b8 = load_b8()
    set_coll = bpy.data.collections.new("Set")
    scene.collection.children.link(set_coll)
    bobjs, _ = L1.build_building(set_coll, mats, [])
    b8.remove_grate(bobjs)
    day, night = L1.build_keys(scene, mats, [dict(name="West", x0=0.1, x1=3.25), dict(name="East", x0=6.75, x1=9.9)])
    L1.build_keys_boh(scene, day, night)
    stands = b8.build_standins(set_coll, mats)
    b8.glass_edges(stands["STAND_Pane"], mats, axis=1)
    keep = {"STAND_BackDoor", "STAND_Keyway", "STAND_Safe", "STAND_LightWell", "STAND_Pane"}
    for k, o in stands.items():
        o.hide_render = k not in keep
    log(f"set: building and {len(keep)} stand-ins")
    import actions as A
    A.OBSTACLES = {k: stands[k] for k in keep if k in stands}
    torch = bpy.data.lights.new("Player Torch", "SPOT")
    torch.energy = 0.0
    torch.color = (1.0, 0.93, 0.85)
    torch.spot_size = math.radians(38)
    torch.spot_blend = 0.5
    torch.shadow_soft_size = 0.01
    t_obj = bpy.data.objects.new("Player Torch", torch)
    scene.collection.objects.link(t_obj)
    return dict(coll=set_coll, day=day, night=night, torch=t_obj, L1=L1)


def set_key(scene, st, key):
    st["L1"].apply_key(scene, key, st["day"], st["night"])
    scene.view_settings.exposure = EXPOSURE[key]


def set_torch(st, cam, power):
    """Review only: the player's torch from beside the camera (the game has no player torch yet; Batch08's night
    in-use shots made the same assumption)."""
    t = st["torch"]
    t.data.energy = power
    M = cam.blender()
    t.matrix_world = M @ Matrix.Translation((0.14, -0.05, -0.12)) @ Matrix.Rotation(math.radians(90), 4, "X")


def held_objects(arm, mesh, tools):
    out = [mesh]
    for t in tools.values():
        out += [o for o in t.objs.values() if o.type == "MESH"]
    return out


def render_to(scene, path, log):
    scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    log(f"  {os.path.basename(path)} {time.time() - t:.1f} s")


def load_rgba(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)


def save_rgba(a, path):
    h, w = a.shape[:2]
    im = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    im.pixels.foreach_set(np.ascontiguousarray(a, dtype=np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def overlay(world_png, held_png, out_png):
    bg = load_rgba(world_png)
    fg = load_rgba(held_png)
    a = fg[..., 3:4]
    o = bg.copy()
    o[..., :3] = fg[..., :3] * a + bg[..., :3] * (1 - a)
    o[..., 3] = 1
    save_rgba(o, out_png)


def set_visible(objs, camera=True):
    for o in objs:
        o.visible_camera = camera


def fp_frame(scene, st, ctx, mode, key, name, out, arm, mesh, tools, hands, log, cam_obj):
    """One first-person frame: rest = world pass + held pass at 55 degrees; work = one pass at 75 degrees."""
    held = held_objects(arm, mesh, tools)
    set_objs = [o for o in st["coll"].all_objects]
    mesh.hide_render = not hands
    M = ctx.cam.blender()
    path = os.path.join(out, f"{name}_{key}{'' if hands else '_nohands'}.png")
    if mode == "work":
        cam_obj.matrix_world = M @ Matrix.Rotation(math.radians(90), 4, "X")
        cam_obj.data.angle_y = math.radians(HT.WORLD_FOV)
        render_to(scene, path, log)
        return path
    tmp_w = os.path.join(out, "_tmp", f"{name}_{key}_world.png")
    tmp_h = os.path.join(out, "_tmp", f"{name}_{key}_{'h' if hands else 'n'}_held.png")
    os.makedirs(os.path.dirname(tmp_w), exist_ok=True)
    cam_obj.matrix_world = M @ Matrix.Rotation(math.radians(90), 4, "X")
    if not os.path.exists(tmp_w):
        set_visible(held, False)
        cam_obj.data.angle_y = math.radians(HT.WORLD_FOV)
        render_to(scene, tmp_w, log)
        set_visible(held, True)
    set_visible(set_objs, False)
    scene.render.film_transparent = True
    cam_obj.data.angle_y = math.radians(HT.VIEW_FOV)
    render_to(scene, tmp_h, log)
    scene.render.film_transparent = False
    set_visible(set_objs, True)
    overlay(tmp_w, tmp_h, path)
    return path


# ---------------------------------------------------------------------------------------------------- fit numbers

def fit_numbers(ctx, arm, mesh, tools_used, hands_holding):
    """On Blender's own skinned mesh (armature modifier, the pose applied): the deepest arm vertex inside a tool and,
    per holding hand, the gap of each finger segment (mm)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = mesh.evaluated_get(dg).to_mesh()
    M = arm.matrix_world.inverted() @ mesh.matrix_world
    co = np.array([tuple(M @ v.co) for v in me.vertices])
    mesh.evaluated_get(dg).to_mesh_clear()
    surf = GR.ToolSurface([o for t in tools_used for o in t.meshes()], arm)
    skin = GR.Skin(mesh, arm)
    out = {}
    d_all = surf.signed(co)
    out["worst_penetration_mm"] = round(float(max(0.0, -d_all.min())), 2)
    out["vertices_inside_over_0p5mm"] = int((d_all < -0.5).sum())
    obs = getattr(ctx, "obstacles", [])
    if obs:
        d_set = GR.ToolSurface(obs, arm).signed(co)
        out["set_worst_penetration_mm"] = round(float(max(0.0, -d_set.min())), 2)
        out["set_vertices_inside_over_0p5mm"] = int((d_set < -0.5).sum())
        out["set_objects"] = [o.name for o in obs]
    for side in hands_holding:
        segs = {}
        worst_gap = 0.0
        for n in ("Thumb",) + tuple(G.FINGERS):
            for k in range(3):
                idx = skin.verts_of([f"{n}_0{k + 1}{side}"])
                if len(idx) == 0:
                    continue
                g = float(d_all[idx].min())
                segs[f"{n}_0{k + 1}"] = round(g, 2)
        palm = skin.verts_of([f"Hand{side}"])
        segs["Hand"] = round(float(d_all[palm].min()), 2)
        contacts = [v for v in segs.values() if v < 3.0]
        out[side] = {"segment_gap_mm": segs, "segments_within_3mm": len(contacts),
                     "worst_gap_of_holding_segments_mm": round(max([max(0.0, v) for v in contacts] or [0.0]), 2)}
    return out


# ---------------------------------------------------------------------------------------------------- export

def bake_actions(arm, poses):
    """One action per pose, one key at frame 1 on every pose bone (rotation and location)."""
    arm.animation_data_create()
    acts = []
    for name, (rots, locs) in poses.items():
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        AR.apply_pose(arm, rots, locs)
        for pb in arm.pose.bones:
            pb.keyframe_insert("rotation_quaternion", frame=1)
            pb.keyframe_insert("location", frame=1)
        acts.append(act)
    arm.animation_data.action = None
    AR.apply_pose(arm, {}, {})
    return acts


def export_fbx(arm, mesh, path):
    for o in bpy.context.scene.objects:
        o.select_set(o in (arm, mesh))
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
                             apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0, axis_forward="Z", axis_up="Y",
                             bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type="FACE",
                             use_tspace=True, use_triangles=True, add_leaf_bones=False, primary_bone_axis="Y",
                             secondary_bone_axis="X", use_armature_deform_only=False, armature_nodetype="NULL",
                             bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
                             bake_anim_use_all_actions=True, bake_anim_force_startend_keying=True,
                             bake_anim_step=1.0, bake_anim_simplify_factor=0.0, path_mode="STRIP",
                             embed_textures=False, use_metadata=False)
    return path


def round_trip(path, log):
    """Re-import the FBX into an empty scene and count what came back."""
    before_o = set(bpy.data.objects)
    before_a = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=path, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             automatic_bone_orientation=False, use_anim=True)
    new_o = [o for o in bpy.data.objects if o not in before_o]
    new_a = [a for a in bpy.data.actions if a not in before_a]
    arm = next((o for o in new_o if o.type == "ARMATURE"), None)
    me = next((o for o in new_o if o.type == "MESH"), None)
    rep = {"armature": arm is not None, "bones": len(arm.data.bones) if arm else 0,
           "mesh_triangles": sum(len(p.vertices) - 2 for p in me.data.polygons) if me else 0,
           "vertex_groups": len(me.vertex_groups) if me else 0, "actions": sorted(a.name for a in new_a)}
    for o in new_o:
        bpy.data.objects.remove(o, do_unlink=True)
    log("round trip: " + json.dumps(rep)[:600])
    return rep
