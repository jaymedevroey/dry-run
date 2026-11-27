"""Reference samples of batch 08b's unique normal maps as Blender reads them, for GearImportTests.

For each bag state: import the exported FBX the way the batch's round trip does (build.roundtrip), compute MikkTSpace
tangents on UV1 'BakeUV' (the map's own tangent space, build._bake_part), pick sample points on the shell and webbing
where the map is strongly tilted, and write per point its UV1, its position and the normal the map gives there, in the
model's Unity axes (Unity (x, y, z) = Blender (x, z, y), Tools/blender/drylib/export.py). The map value is bilinear at
the UV1 point, OpenGL +Y as baked. Unity rebuilds the same normal from its own import and must agree.

  blender --background --factory-startup --python Tools/blender/bag_normal_probe.py -- <out.json> "<state>|<fbx>|<png>" ...
  (a state named info_<x> reports the meshes and their UV1 area per slot only)
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
args = sys.argv[sys.argv.index("--") + 1:]
out_path, jobs = args[0], args[1:]
SAMPLES = 160
MIN_TILT = 0.25      # |xy| of the tangent-space normal: only points where the map bends the surface noticeably


def to_unity(v):
    return [round(v.x, 6), round(v.z, 6), round(v.y, 6)]


def bilinear(px, size, u, v):
    x = u * size - 0.5
    y = v * size - 0.5
    x0, y0 = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - x0, y - y0
    acc = np.zeros(3)
    for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        cx = min(max(x0 + dx, 0), size - 1)
        cy = min(max(y0 + dy, 0), size - 1)
        acc += w * px[cy, cx, :3]
    return acc


result = {"tool": "Tools/blender/bag_normal_probe.py", "blender": bpy.app.version_string,
          "convention": "unity = blender (x, z, y); map: bilinear texel, n = (2r - 1, 2g - 1, 2b - 1), OpenGL +Y; "
                        "frame: N corner normal, T MikkTSpace tangent on BakeUV (Gram-Schmidt on N), B = sign * cross(N, T)",
          "states": {}}
for job in jobs:
    state, fbx, png = job.split("|")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=False)
    bpy.context.view_layer.update()
    img = bpy.data.images.load(png)
    img.colorspace_settings.name = "Non-Color"
    size = img.size[0]
    px = np.array(img.pixels[:], dtype=np.float64).reshape(img.size[1], img.size[0], img.channels)
    rng = random.Random(8)
    st = {"fbx": os.path.relpath(fbx, REPO).replace("\\", "/"), "png": os.path.relpath(png, REPO).replace("\\", "/"), "size_px": size, "meshes": {}, "samples": []}
    mn = Vector((1e9, 1e9, 1e9)); mx = -mn
    for obj in [o for o in bpy.data.objects if o.type == "MESH"]:
        me = obj.data
        for v in me.vertices:
            w = obj.matrix_world @ v.co
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
        info = {"uv_layers": [l.name for l in me.uv_layers], "slots": [m.name.split(".")[0] if m else None for m in me.materials]}
        if "BakeUV" not in me.uv_layers:
            st["meshes"][obj.name] = info
            continue
        me.calc_loop_triangles()
        uv1 = me.uv_layers["BakeUV"].data
        # UV1 area per slot: faces with collapsed UV1 (hardware) read one texel and must not take the map.
        area = {}
        for tri in me.loop_triangles:
            a, b, c = (Vector(uv1[l].uv) for l in tri.loops)
            area[info["slots"][tri.material_index]] = area.get(info["slots"][tri.material_index], 0.0) + abs((b - a).cross(c - a)) / 2
        info["uv1_area_by_slot"] = {k: round(v, 6) for k, v in area.items()}
        st["meshes"][obj.name] = info
        if state.startswith("info_"):
            continue
        me.calc_tangents(uvmap="BakeUV")
        normals = me.corner_normals
        m3 = obj.matrix_world.to_3x3()
        nm = obj.matrix_world.inverted_safe().transposed().to_3x3()
        tris = [t for t in me.loop_triangles if area.get(info["slots"][t.material_index], 0) > 1e-6]
        picked = 0
        tries = 0
        while picked < SAMPLES // 2 and tries < 200000 and tris:
            tries += 1
            tri = tris[rng.randrange(len(tris))]
            a, b, c = (Vector(uv1[l].uv) for l in tri.loops)
            if abs((b - a).cross(c - a)) < 1e-9:
                continue
            r1, r2 = rng.random(), rng.random()
            if r1 + r2 > 1:
                r1, r2 = 1 - r1, 1 - r2
            w = (1 - r1 - r2, r1, r2)
            uv = a * w[0] + b * w[1] + c * w[2]
            t = bilinear(px, size, uv.x, uv.y) * 2 - 1
            if math.hypot(t[0], t[1]) < MIN_TILT:
                continue
            L = [me.loops[l] for l in tri.loops]
            n = sum((nm @ Vector(normals[l].vector) * w[i] for i, l in enumerate(tri.loops)), Vector()).normalized()
            tg = sum((m3 @ Vector(L[i].tangent) * w[i] for i in range(3)), Vector())
            sign = L[0].bitangent_sign
            if any(lp.bitangent_sign != sign for lp in L):
                continue
            tg = (tg - n * n.dot(tg)).normalized()
            bt = sign * n.cross(tg)
            world = (tg * t[0] + bt * t[1] + n * t[2]).normalized()
            pos = obj.matrix_world @ sum((me.vertices[me.loops[l].vertex_index].co * w[i] for i, l in enumerate(tri.loops)), Vector())
            st["samples"].append({"mesh": obj.name, "slot": info["slots"][tri.material_index], "uv1": [round(uv.x, 7), round(uv.y, 7)],
                                  "position": to_unity(pos), "normal": to_unity(n), "tangent": to_unity(tg), "sign": sign,
                                  "map": [round(float(x), 5) for x in t], "mapped_normal": to_unity(world)})
            picked += 1
    st["bounds_unity"] = {"min": to_unity(mn), "max": to_unity(mx)}
    # Map statistics as saved: texels pointing into the surface (z < 0) and far from flat (z < 0.5).
    z = px[:, :, 2] * 2 - 1
    st["map_into_surface_texels"] = int((z < 0).sum())
    st["map_far_from_flat_share"] = round(float((z < 0.5).mean()), 6)
    result["states"][state] = st
    print(f"[probe] {state}: {len(st['samples'])} samples, bounds {st['bounds_unity']}")
with open(out_path, "w", encoding="utf-8", newline="\n") as f:
    json.dump(result, f, indent=1)
print("[probe] written", out_path)
