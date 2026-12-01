"""Mesh finishing (UVs, normals), FBX export for Unity, and the per-model metrics report."""

import math
import os

import bmesh
import bpy
from mathutils import Vector

from . import geo
from .materials import CLASSES

# UV units per metre. Props in reach read at 1024 px/m (ART_BIBLE 7); on a 1024 texture that is 1 UV per metre.
TEXEL_PX_PER_M = {"prop": 1024, "hero": 1024, "architecture": 512}
TEXTURE_PX = 1024
SHARP_ANGLE = 40.0
BUDGET = {"prop": 3000, "hero": 8000}
# Added for Batch20_L1_Kit: a whole building or facade model assembled from kit pieces (ART_BIBLE 7 gives 200 per
# wall module; a terrace house is about 60 modules and fittings).
BUDGET["architecture"] = 24000


def finish(model, collection, materials):
    bm = model.bm
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        # Cylinder caps: triangulated here so the FBX carries tangents (Unity normal maps) for every face.
        bmesh.ops.triangulate(bm, faces=ngons, quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.normal_update()
    sharp = math.radians(SHARP_ANGLE)
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < sharp
    for f in bm.faces:
        f.smooth = True
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    scale = TEXEL_PX_PER_M.get(model.kind, 1024) / TEXTURE_PX
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for loop in f.loops:
            c = loop.vert.co
            if ax == 0:
                u, v = c.y * (1 if n.x > 0 else -1), c.z
            elif ax == 1:
                u, v = c.x * (-1 if n.y > 0 else 1), c.z
            else:
                u, v = c.x, c.y * (1 if n.z > 0 else -1)
            loop[uv].uv = (u * scale, v * scale)
    cards = getattr(model, "card_uv", None)
    if cards:
        # geo.Model.card: a card's own UVs (one cell of its alpha map per unit) in place of the metre projection
        for f in bm.faces:
            if all(loop.vert in cards for loop in f.loops):
                for loop in f.loops:
                    loop[uv].uv = cards[loop.vert]
    small = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
    boundary = sum(1 for e in bm.edges if len(e.link_faces) < 2)
    mesh = bpy.data.meshes.new(model.name)
    bm.to_mesh(mesh)
    obj = bpy.data.objects.new(model.name, mesh)
    collection.objects.link(obj)
    for s in model.slots:
        mesh.materials.append(materials[s])
    mod = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    mod.mode = "FACE_AREA"
    mod.keep_sharp = True
    mod.weight = 50
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    model.obj = obj
    model.degenerate_faces = small
    model.open_edges = boundary
    return obj


def triangles(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def export_fbx(model, folder):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, model.name + ".fbx")
    for o in bpy.context.scene.objects:
        o.select_set(False)
    model.obj.select_set(True)
    bpy.context.view_layer.objects.active = model.obj
    # Blender +Y -> FBX +Z, +Z -> +Y, X -> -X; Unity mirrors X on import, so Unity (x, y, z) = Blender (x, z, y).
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", global_scale=1.0,
        axis_forward="Z", axis_up="Y", bake_space_transform=True,
        use_mesh_modifiers=True, mesh_smooth_type="OFF", use_tspace=True, use_triangles=False,
        use_custom_props=False, add_leaf_bones=False, bake_anim=False, path_mode="STRIP",
        embed_textures=False, use_metadata=False)
    return path


def _r(v, n=4):
    return [round(x, n) for x in v]


def metrics(model, fbx_path, repo_root):
    obj = model.obj
    vs = [v.co for v in obj.data.vertices]
    mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    size = mx - mn
    cmin, cmax = model.core_bounds()
    tris = triangles(obj)
    budget = BUDGET[model.kind]
    u = geo.blender_to_unity
    entry = {
        "role": model.role,
        "kind": model.kind,
        "triangles": tris,
        "budget": budget,
        "within_budget": tris <= budget,
        "material_slots": list(model.slots),
        "unknown_slots": [s for s in model.slots if s not in CLASSES],
        "bounds_unity": {"min": _r(u(mn)), "max": _r(u(mx)), "size": _r(u(size))},
        "pivot": "local origin; placed at the builder transform listed under placements",
        "placements": [{"instance": p[0], "unity_position": _r(p[1]), "unity_yaw": p[2], "builder": p[3]}
                       for p in model.placements],
        "grid": {
            "extents_on_grid": all(geo.on_grid(s) for s in size),
            "extents_off_grid_axes": [ax for ax, s in zip("xyz", u(size)) if not geo.on_grid(s)],
            "pivot_on_grid": all(all(geo.on_grid(c) for c in p[1]) for p in model.placements) if model.placements else None,
        },
        "fbx": os.path.relpath(fbx_path, repo_root).replace("\\", "/"),
        "degenerate_faces": model.degenerate_faces,
        "open_edges": model.open_edges,
        "parts": model.parts,
        "notes": model.notes,
    }
    if model.footprint is not None:
        fmn, fmx = Vector(model.footprint[0]), Vector(model.footprint[1])
        core_dev = max(max(abs(a - b) for a, b in zip(cmin, fmn)), max(abs(a - b) for a, b in zip(cmax, fmx)))
        outside = max(max(fmn[i] - mn[i], mx[i] - fmx[i], 0.0) for i in range(3))
        entry["footprint"] = {
            "builder": model.builder,
            "unity_min": _r(u(fmn)), "unity_max": _r(u(fmx)), "unity_size": _r(u(fmx - fmn)),
            "core_bounds_unity": {"min": _r(u(cmin)), "max": _r(u(cmax))},
            "core_max_deviation_mm": round(core_dev * 1000, 2),
            "beyond_footprint_mm": round(outside * 1000, 2),
            "match": core_dev <= geo.FOOTPRINT_TOL,
        }
    else:
        entry["footprint"] = {"builder": model.builder or "none: render only, no builder box", "match": None}
    return entry
