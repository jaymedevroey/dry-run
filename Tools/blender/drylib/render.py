"""Review render rig: Cycles on the GPU, studio views, contact sheet, set keys, image statistics."""

import math
import os
import time

import bpy
from mathutils import Euler, Vector

from .materials import hex_lin

STUDIO_FOV = 28.0       # vertical, degrees: product view
PLAYER_FOV = 75.0       # vertical, Unity camera (GDD 3, ART_BIBLE 7)
EYE = 1.65
REACH = 2.5


def setup_cycles(scene, samples=96, res=(1920, 1080)):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    device = "CPU"
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == kind]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == kind
                device = kind
                break
        except Exception:
            continue
    scene.cycles.device = "GPU" if device != "CPU" else "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPTIX" if device == "OPTIX" else "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 12
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 12
    scene.cycles.transparent_max_bounces = 16
    scene.cycles.volume_bounces = 0
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.blur_glossy = 1.0
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "ACES 1.3"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8"
    return device


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(scene, name, loc, target, fov=STUDIO_FOV, ortho=None):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        scene.collection.objects.link(cam)
    cam.data.sensor_fit = "VERTICAL"
    cam.data.clip_start = 0.02
    cam.data.clip_end = 200
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.angle_y = math.radians(fov)
    cam.location = Vector(loc)
    look_at(cam, target)
    scene.camera = cam
    return cam


def light(scene, coll, name, kind, loc, target=None, power=100.0, colour="#FFFFFF", size=0.5, angle=None, blend=0.3,
          radius=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = power
    data.color = hex_lin(colour)[:3]
    if kind == "AREA":
        data.size = size
    if kind == "SPOT":
        data.spot_size = math.radians(angle or 60)
        data.spot_blend = blend
        data.shadow_soft_size = radius if radius is not None else 0.05
    if kind == "POINT":
        data.shadow_soft_size = radius if radius is not None else 0.05
    if kind == "SUN":
        data.angle = math.radians(angle or 2.0)
    obj = bpy.data.objects.new(name, data)
    coll.objects.link(obj)
    obj.location = Vector(loc)
    if target is not None:
        look_at(obj, target)
    return obj


def world(scene, colour, strength):
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get("Background")
    if bg is None:
        bg = w.node_tree.nodes.new("ShaderNodeBackground")
        out = w.node_tree.nodes.get("World Output") or w.node_tree.nodes.new("ShaderNodeOutputWorld")
        w.node_tree.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bg.inputs["Color"].default_value = hex_lin(colour)
    bg.inputs["Strength"].default_value = strength


def world_bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx, pts


def framing(scene, cam, objs):
    """Screen extent (0..1) of the objects' bounding boxes: proof that a view shows the whole model."""
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    _, _, pts = world_bounds(objs)
    xs, ys = [], []
    for p in pts:
        c = world_to_camera_view(scene, cam, p)
        xs.append(c.x)
        ys.append(c.y)
    return {"x": [round(min(xs), 3), round(max(xs), 3)], "y": [round(min(ys), 3), round(max(ys), 3)],
            "inside": min(xs) >= 0 and max(xs) <= 1 and min(ys) >= 0 and max(ys) <= 1}


def fit_distance(radius, fov_v, aspect):
    fov_h = 2 * math.atan(math.tan(math.radians(fov_v) / 2) * aspect)
    half = min(math.radians(fov_v), fov_h) / 2
    return radius / math.sin(half) * 1.04


def image_stats(path):
    """Mean log luminance (linear, after the view transform), clipped and crushed fractions."""
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "Non-Color"     # raw display values; linearised below
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    raw = px.reshape(-1, 4)[::7, :3]
    px = np.where(raw <= 0.04045, raw / 12.92, ((raw + 0.055) / 1.055) ** 2.4)
    lum = 0.2126 * px[:, 0] + 0.7152 * px[:, 1] + 0.0722 * px[:, 2]
    return {
        "mean_log_luminance": round(float(np.exp(np.mean(np.log(lum + 1e-4)))), 4),
        "mean_luminance": round(float(lum.mean()), 4),
        "clipped": round(float((raw.max(axis=1) > 0.995).mean()), 4),
        "crushed": round(float((lum < 0.002).mean()), 4),
    }


def save_jpg(scene, png_path):
    """A JPG copy (quality 90, at most 1920 px wide) next to the PNG."""
    img = bpy.data.images.load(png_path, check_existing=False)
    jpg = os.path.splitext(png_path)[0] + ".jpg"
    if img.size[0] > 1920:
        img.scale(1920, int(img.size[1] * 1920 / img.size[0]))
    settings = scene.render.image_settings
    vs = scene.view_settings
    old = (settings.file_format, settings.quality, settings.color_mode, vs.view_transform, vs.exposure, vs.look)
    settings.file_format = "JPEG"
    settings.quality = 90
    settings.color_mode = "RGB"
    # The PNG is already display-referred: write it back through the identity view, not ACES and the exposure again.
    vs.view_transform, vs.exposure, vs.look = "Standard", 0.0, "None"
    img.save_render(jpg, scene=scene)
    settings.file_format, settings.quality, settings.color_mode, vs.view_transform, vs.exposure, vs.look = old
    bpy.data.images.remove(img)
    return jpg


def render(scene, path, log=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    seconds = round(time.time() - t, 1)
    save_jpg(scene, path)
    stats = image_stats(path)
    stats["seconds"] = seconds
    if log:
        log(f"rendered {os.path.basename(path)} in {seconds} s {stats}")
    return stats


def calibrate(scene, path, target, log=None, passes=4):
    """Exposure for a set key: fixed lights, exposure set so the view's mean log luminance hits the band centre
    (ART_BIBLE 5.1), measured on quarter-size probes. Returns the exposure in stops."""
    res = (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples)
    scene.render.resolution_percentage = 25
    scene.cycles.samples = 24
    for _ in range(passes):
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        m = image_stats(path)["mean_log_luminance"]
        step = max(-3.0, min(3.0, math.log2(target / max(m, 1e-4)) * 0.9))
        scene.view_settings.exposure = max(-8.0, min(8.0, scene.view_settings.exposure + step))
        if log:
            log(f"  probe {os.path.basename(path)}: mean log lum {m}, exposure now {scene.view_settings.exposure:.2f}")
    scene.render.resolution_percentage = 100
    scene.cycles.samples = res[2]
    try:
        os.remove(path)
    except OSError:
        pass
    return round(scene.view_settings.exposure, 2)
