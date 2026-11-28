"""High-to-low bake for first-person weapons (W1 round 4 onward; Art/Blender/BatchW1_Firearms/METHOD.md). Additive.

One atlas per weapon: every low-poly part of the weapon shares one UV space and one set of maps. Each low part is
baked only from its own high part (selected to active, one pair at a time), so a slide never bakes the frame under
it and the action can open without baked shadows of the other parts.

Passes (Cycles, emission bakes ignore lighting):
    normal     tangent space (MikkTSpace on the triangulated low poly, as Unity computes it), from a cage: rays
               start `cage_mm` outside the low surface and run `ray_mm` inward
    ao         Ambient Occlusion node with only_local (the part occludes only itself; the low poly and the other
               parts never darken it), distance `ao_mm`
    edge       Bevel node normal against the true normal: convex edge magnitude at `edge_mm`
    pos        object position of the high surface (assembly frame, mm), float: wear rules work in real space
    id         material class of the high surface (one flat emission per class)
    hit        white on the high surface, black clear, no margin: a texel inside an island that stays black had no
               high poly under its ray (unusable)
Checks (numbers go to metrics.json; the build fails above the limits):
    inward_pct     used texels whose normal points into the surface (8-bit blue below 127, tangent z below 0)
    unusable_pct   used texels with no hit, plus texels covered by two islands (overlap)
"""

import math
import os
import time

import bmesh
import bpy
import numpy as np

PX = 2048


# ------------------------------------------------------------------ UVs and low-poly normals

def seam_groups(bm, seam_deg):
    """Faces grouped by the hard edges of the low poly: an edge sharper than seam_deg (or open, or between two
    material slots) is a seam. Returns [(faces, is_disk)]: a group is a disk (V - E + F == 1) when it can be
    flattened as one island without a cut (a flat, a chamfer run, an open strip); bands and closed shells are not."""
    lim = math.radians(seam_deg)
    hard = set()
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) != 2 or lf[0].material_index != lf[1].material_index or e.calc_face_angle(0.0) > lim:
            hard.add(e.index)
    seen, groups = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        grp, stack = [], [f]
        seen.add(f.index)
        while stack:
            g = stack.pop()
            grp.append(g)
            for e in g.edges:
                if e.index in hard:
                    continue
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        vs = {v.index for g in grp for v in g.verts}
        es = {e.index for g in grp for e in g.edges}
        disk = len(vs) - len(es) + len(grp) == 1
        if disk:
            # a disk that wraps round (a chamfer run turning a corner) can fold over itself in a conformal unwrap:
            # only groups whose faces all stay within 60 deg of their mean normal are flattened whole
            mean = sum((g.normal * g.calc_area() for g in grp), grp[0].normal * 0.0)
            if mean.length < 1e-12 or any(g.normal.angle(mean, 0.0) > math.radians(60.0) for g in grp):
                disk = False
        groups.append((grp, disk))
    return groups, hard


def unwrap_seams(objs, seam_deg=50.0, margin_px=6, px=PX, log=None, boost=None, rotate=True):
    """Round 5 atlas (METHOD 0.7): seams placed by rule on every part instead of smart projection. Every hard edge
    of the low poly (over seam_deg, open, or a slot border) is a seam, so each flat, each chamfer run and each
    flank is ONE island (conformal unwrap); groups that are not disks (barrel bands, lathe shells, the grip loft)
    are cut by smart projection inside the group only. One texel density, packed with margin_px. Then hard edges
    = island borders, weighted normals, as unwrap(). Returns the island count."""
    n_disk = n_other = 0
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in objs:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bm = bmesh.from_edit_mesh(o.data)
        bm.faces.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        groups, hard = seam_groups(bm, seam_deg)
        for e in bm.edges:
            e.seam = e.index in hard
        disk = set()
        for grp, is_disk in groups:
            if is_disk:
                disk.update(f.index for f in grp)
                n_disk += 1
            else:
                n_other += 1
        for f in bm.faces:
            f.select = f.index in disk
        bmesh.update_edit_mesh(o.data)
        if disk:
            bpy.ops.uv.unwrap(method="CONFORMAL", margin=0.0)
        for f in bm.faces:
            f.select = f.index not in disk
        bmesh.update_edit_mesh(o.data)
        if len(disk) < len(bm.faces):
            bpy.ops.uv.smart_project(angle_limit=math.radians(seam_deg), island_margin=0.0, area_weight=0.0,
                                     correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    if boost:
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in objs:
            if o.name in boost:
                _boost_faces(o, *boost[o.name], log=log)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=rotate, rotate_method="ANY", scale=True,
                            merge_overlap=False, margin_method="FRACTION", margin=margin_px / px,
                            shape_method="CONCAVE")
    bpy.ops.uv.seams_from_islands(mark_seams=True, mark_sharp=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        harden_from_seams(o)
    if log:
        log(f"  unwrapped by hard-edge seams: {n_disk} disk groups (one island each), {n_other} groups by "
            f"smart projection; margin {margin_px} px")
    return {"disk_groups": n_disk, "smart_groups": n_other, "seam_deg": seam_deg, "margin_px": margin_px}


def unwrap(objs, angle=50.0, margin_px=8, px=PX, log=None, boost=None):
    """One UV space for every object: smart projection (flats and chamfers become islands), islands scaled to one
    texel density, packed with margin_px padding. Then hard edges = island borders sharper than 20 degrees, every other
    edge smooth, weighted normals applied: the shading the bake encodes is the shading the game uses.
    boost: {object name: (predicate(world co), factor)}: faces whose every vertex passes get `factor` times the
    texel density (their islands are scaled before packing; an island must not mix boosted and other faces)."""
    for o in bpy.context.scene.objects:
        o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0, area_weight=0.0,
                             correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    if boost:
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in objs:
            if o.name in boost:
                _boost_faces(o, *boost[o.name], log=log)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
    m = margin_px / px
    try:
        bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="ANY", scale=True,
                                merge_overlap=False, margin_method="FRACTION", margin=m, shape_method="CONCAVE")
    except TypeError:
        bpy.ops.uv.pack_islands(rotate=True, margin=m)
    bpy.ops.uv.seams_from_islands(mark_seams=True, mark_sharp=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in objs:
        harden_from_seams(o)
    if log:
        log("  unwrapped " + ", ".join(o.name for o in objs))


def _boost_faces(obj, pred, factor, log=None):
    """Scale the UVs of the faces whose vertices all pass `pred` by `factor` about their common centre."""
    me = obj.data
    mw = obj.matrix_world
    ok = [all(pred(mw @ me.vertices[v].co) for v in p.vertices) for p in me.polygons]
    uv = me.uv_layers.active.data
    loops = [i for p, k in zip(me.polygons, ok) if k for i in p.loop_indices]
    if not loops:
        return
    cx = sum(uv[i].uv.x for i in loops) / len(loops)
    cy = sum(uv[i].uv.y for i in loops) / len(loops)
    for i in loops:
        uv[i].uv = (cx + (uv[i].uv.x - cx) * factor, cy + (uv[i].uv.y - cy) * factor)
    if log:
        log(f"  texel density x{factor} on {sum(ok)} faces of {obj.name}")


def harden_from_seams(obj, angle=20.0):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    lim = math.radians(angle)
    for e in bm.edges:
        sharp = len(e.link_faces) != 2 or (e.seam and e.calc_face_angle(0.0) > lim)
        e.smooth = not sharp
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(obj.data)
    bm.free()
    mod = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    mod.mode = "FACE_AREA"
    mod.keep_sharp = True
    mod.weight = 50
    with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def texel_density(obj, px=PX):
    me = obj.data
    uv = me.uv_layers.active.data
    a3 = a2 = 0.0
    for p in me.polygons:
        a3 += p.area
        pts = [uv[i].uv for i in p.loop_indices]
        s = 0.0
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            s += pts[i].x * pts[j].y - pts[j].x * pts[i].y
        a2 += abs(s) / 2
    return {"surface_mm2": round(a3 * 1e6, 1), "uv_fraction": round(a2, 4),
            "px_per_m": round(px * math.sqrt(a2 / a3), 0) if a3 > 0 else 0}


# ------------------------------------------------------------------ rasters from the low-poly UVs

def raster(objs, px=PX):
    """Per texel: index of the object whose UV triangle covers its centre (-1: none), and how many triangles of
    different islands cover it (overlap > 1)."""
    ids = np.full((px, px), -1, dtype=np.int16)
    count = np.zeros((px, px), dtype=np.int16)
    for k, o in enumerate(objs):
        me = o.data
        uv = me.uv_layers.active.data
        cover = np.zeros((px, px), dtype=bool)
        for p in me.polygons:
            li = list(p.loop_indices)
            for t in range(1, len(li) - 1):
                tri = np.array([uv[li[0]].uv[:], uv[li[t]].uv[:], uv[li[t + 1]].uv[:]]) * px
                x0, y0 = np.floor(tri.min(0)).astype(int)
                x1, y1 = np.ceil(tri.max(0)).astype(int)
                x0, y0 = max(x0, 0), max(y0, 0)
                x1, y1 = min(x1, px - 1), min(y1, px - 1)
                if x1 < x0 or y1 < y0:
                    continue
                xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
                (ax, ay), (bx, by), (cx, cy) = tri
                d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
                if abs(d) < 1e-12:
                    continue
                l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d
                l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d
                inside = (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)
                sub = cover[y0:y1 + 1, x0:x1 + 1]
                cnt = count[y0:y1 + 1, x0:x1 + 1]
                cnt[inside & sub] += 1          # second triangle of this object on the texel: overlap inside the part
                sub[inside] = True
        ids[cover] = k
        count[cover] += 1
    return ids, count


def dilate(ids, n):
    out = ids.copy()
    for _ in range(n):
        m = out < 0
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.roll(np.roll(out, dy, 0), dx, 1)
            take = m & (sh >= 0)
            out[take] = sh[take]
            m = out < 0
    return out


# ------------------------------------------------------------------ images

def image(name, colour=(0, 0, 0, 1), noncolor=True, float_buffer=False, px=PX):
    im = bpy.data.images.get(name)
    if im:
        bpy.data.images.remove(im)
    im = bpy.data.images.new(name, px, px, alpha=True, float_buffer=float_buffer)
    im.generated_color = colour
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    return im


def pixels(im):
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)


def set_pixels(im, a):
    im.pixels.foreach_set(np.ascontiguousarray(a, dtype=np.float32).ravel())
    im.update()


def save(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return path


def load_png(path, noncolor=True):
    im = bpy.data.images.load(path, check_existing=False)
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    a = pixels(im)
    bpy.data.images.remove(im)
    return a


# ------------------------------------------------------------------ bake

def _emission_material(name, build):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    build(nt, em)
    return m


def bake_materials(ao_mm=4.0, edge_mm=0.6, pos_scale_mm=300.0):
    def ao(nt, em):
        n = nt.nodes.new("ShaderNodeAmbientOcclusion")
        n.only_local = True
        n.samples = 32
        n.inputs["Distance"].default_value = ao_mm * 0.001
        nt.links.new(n.outputs["AO"], em.inputs["Color"])

    def edge(nt, em):
        bv = nt.nodes.new("ShaderNodeBevel")
        bv.samples = 16
        bv.inputs["Radius"].default_value = edge_mm * 0.001
        g = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        nt.links.new(bv.outputs["Normal"], dot.inputs[0])
        nt.links.new(g.outputs["Normal"], dot.inputs[1])
        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "SUBTRACT"
        m1.inputs[0].default_value = 1.0
        nt.links.new(dot.outputs["Value"], m1.inputs[1])
        m2 = nt.nodes.new("ShaderNodeMath")
        m2.operation = "MULTIPLY"
        m2.use_clamp = True
        m2.inputs[1].default_value = 10.0
        nt.links.new(m1.outputs[0], m2.inputs[0])
        nt.links.new(m2.outputs[0], em.inputs["Color"])

    def pos(nt, em):
        g = nt.nodes.new("ShaderNodeNewGeometry")
        vm = nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = "MULTIPLY_ADD"
        k = 1000.0 / pos_scale_mm
        vm.inputs[1].default_value = (k, k, k)
        vm.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(g.outputs["Position"], vm.inputs[0])
        nt.links.new(vm.outputs[0], em.inputs["Color"])

    def white(nt, em):
        em.inputs["Color"].default_value = (1, 1, 1, 1)

    return {"ao": _emission_material("BK_AO", ao), "edge": _emission_material("BK_Edge", edge),
            "pos": _emission_material("BK_Pos", pos), "hit": _emission_material("BK_Hit", white)}


def id_material(index, n_classes):
    v = index / max(n_classes - 1, 1)

    def b(nt, em):
        em.inputs["Color"].default_value = (v, 0.0, 0.0, 1.0)
    return _emission_material(f"BK_ID_{index:02d}", b)


def _swap(obj, mats):
    """Replace every slot's material: mats is one material or a list per slot. Returns the old list."""
    old = [s.material for s in obj.material_slots]
    for i, s in enumerate(obj.material_slots):
        s.material = mats[i] if isinstance(mats, list) else mats
    return old


def _restore(obj, old):
    for s, m in zip(obj.material_slots, old):
        s.material = m


def run(pairs, out_dir, name, classes, cage_mm=0.35, ray_mm=2.5, ao_mm=4.0, edge_mm=0.6, px=PX, log=print,
        samples=None, cages=None, wide_cage_mm=1.5):
    """pairs: list of (low object, high object). classes: ordered list of class names (slot material names on the
    high polys). Bakes every pass into one atlas each; returns dict of numpy maps and the report."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
        scene.cycles.device = "GPU"
    except Exception:
        scene.cycles.device = "CPU"
    samples = samples or {"normal": 16, "normal_wide": 16, "ao": 128, "edge": 64, "pos": 4, "id": 4, "hit": 4}
    lows = [lo for lo, _ in pairs]
    highs = [hi for _, hi in pairs]
    targets = {}
    old_low = {}
    for o in lows:
        m = bpy.data.materials.new("BakeTarget_" + o.name)
        m.use_nodes = True
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.name = "BakeImage"
        m.node_tree.nodes.active = node
        old_low[o.name] = [s.material for s in o.material_slots]
        for s in o.material_slots:
            s.material = m
        if not o.material_slots:
            o.data.materials.append(m)
        targets[o.name] = node
    for o in scene.objects:
        o.hide_render = not (o in highs or o in lows)
    imgs = {"normal": image(name + "_bake_n", (0.5, 0.5, 1.0, 1), True, True, px),
            "normal_wide": image(name + "_bake_nw", (0.5, 0.5, 1.0, 1), True, True, px),
            "ao": image(name + "_bake_ao", (1, 1, 1, 1), True, True, px),
            "edge": image(name + "_bake_edge", (0, 0, 0, 1), True, True, px),
            "pos": image(name + "_bake_pos", (0, 0, 0, 1), True, True, px),
            "id": image(name + "_bake_id", (0, 0, 0, 1), True, True, px),
            "hit": image(name + "_bake_hit", (0, 0, 0, 1), True, True, px)}
    mats = bake_materials(ao_mm, edge_mm)
    id_mats = [id_material(i, len(classes)) for i in range(len(classes))]
    t0 = time.time()
    report = {"cage_mm": cage_mm, "cage_mm_by_part": cages or {}, "ray_mm": ray_mm, "ao_mm": ao_mm, "edge_mm": edge_mm, "px": px, "seconds": {}}
    kinds = ("normal", "normal_wide", "ao", "edge", "pos", "id", "hit") if wide_cage_mm else \
        ("normal", "ao", "edge", "pos", "id", "hit")
    for kind in kinds:
        t = time.time()
        scene.cycles.samples = samples[kind]
        for n in targets.values():
            n.image = imgs[kind]
        swapped = {}
        for H in highs:
            if kind in ("ao", "edge", "pos", "hit"):
                swapped[H.name] = _swap(H, mats[kind])
            elif kind == "id":
                per = []
                for s in H.material_slots:
                    nm = s.material.name if s.material else classes[0]
                    per.append(id_mats[classes.index(nm)] if nm in classes else id_mats[0])
                swapped[H.name] = _swap(H, per)
        # 3 px: under half the 8 px pack gap, so one part's margin never overwrites a neighbour's island (the
        # rest of the padding is filled afterwards from the finished maps)
        margin = 0 if kind == "hit" else 3
        for lo, hi in pairs:
            for q in scene.objects:
                q.select_set(q == lo or q == hi)
                q.hide_render = not (q == lo or q == hi)      # the ray scene of one pair holds only that pair
            bpy.context.view_layer.objects.active = lo
            cm = wide_cage_mm if kind == "normal_wide" else (cages or {}).get(lo.name, cage_mm)
            common = dict(use_selected_to_active=True, cage_extrusion=cm * 0.001,
                          max_ray_distance=(cm + ray_mm) * 0.001, margin=margin, margin_type="EXTEND",
                          use_clear=False)
            if kind in ("normal", "normal_wide"):
                bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", normal_r="POS_X", normal_g="POS_Y",
                                    normal_b="POS_Z", **common)
            else:
                bpy.ops.object.bake(type="EMIT", **common)
        for H in highs:
            if H.name in swapped:
                _restore(H, swapped[H.name])
        report["seconds"][kind] = round(time.time() - t, 1)
        log(f"  baked {kind} in {report['seconds'][kind]} s")
    report["seconds"]["total"] = round(time.time() - t0, 1)
    for o in lows:
        for s, m in zip(o.material_slots, old_low[o.name]):
            s.material = m
    for o in scene.objects:
        o.hide_render = False
    maps = {k: pixels(v) for k, v in imgs.items()}
    for k, v in imgs.items():
        save(v, os.path.join(out_dir, f"raw_{k}.png"))
    return maps, report


# ------------------------------------------------------------------ checks and derived maps

def merge_wide(maps, ids):
    """Two-cage normal map: the tight cage is right in grooves (a wide cage would start past the opposite wall), the
    wide cage is right in concave corners (a tight cage starts inside the high poly's fillet and hits its back). Take
    the tight bake unless it points into the surface and the wide one does not. Returns the count replaced."""
    if "normal_wide" not in maps:
        return 0
    z1 = maps["normal"][..., 2] * 2 - 1
    z2 = maps["normal_wide"][..., 2] * 2 - 1
    take = (ids >= 0) & (z1 < 0.02) & (z2 > z1)
    maps["normal"][take] = maps["normal_wide"][take]
    return int(take.sum())


def flatten_rest(maps, ids, zmin=0.02):
    """Texels that still point into the surface after both cages had no front-facing high poly under either ray: they
    get the low poly's own normal (0.5, 0.5, 1), so nothing renders inverted, and are returned as a mask that
    checks() counts as unusable (they carry no high-poly detail)."""
    z = maps["normal"][..., 2] * 2 - 1
    bad = (ids >= 0) & (z < zmin)
    maps["normal"][bad, 0] = 0.5
    maps["normal"][bad, 1] = 0.5
    maps["normal"][bad, 2] = 1.0
    return bad

def checks(maps, ids, count, normal_png=None, flattened=None):
    """The two bake shares on the used texels (ids >= 0). normal_png: the saved 8-bit normal map (what ships);
    if given its blue channel is checked, otherwise the float bake is."""
    used = ids >= 0
    nu = max(int(used.sum()), 1)
    if normal_png is not None:
        b8 = np.round(normal_png[..., 2] * 255.0)
        inward = used & (b8 < 127)
        z = normal_png[..., 2] * 2 - 1
    else:
        z = maps["normal"][..., 2] * 2 - 1
        inward = used & (z < 0)
    miss = used & (maps["hit"][..., 0] < 0.5)
    overlap = used & (count > 1)
    unusable = miss | overlap
    if flattened is not None:
        unusable = unusable | (used & flattened)
    return {"flattened_texels": int((used & flattened).sum()) if flattened is not None else 0,"used_texels": nu, "used_pct_of_atlas": round(nu / ids.size * 100, 2),
            "inward_texels": int(inward.sum()), "inward_pct": round(inward.sum() / nu * 100, 4),
            "normal_z_below_0p3_pct": round(float((used & (z < 0.3)).sum()) / nu * 100, 3),
            "missed_texels": int(miss.sum()), "overlap_texels": int(overlap.sum()),
            "unusable_pct": round(unusable.sum() / nu * 100, 3)}, inward, unusable


def curvature(maps, ids):
    """0.5 neutral; above: convex edges (edge mask where the part is open), below: cavities (occlusion)."""
    e = np.clip(maps["edge"][..., 0], 0, 1)
    ao = np.clip(maps["ao"][..., 0], 0, 1)
    convex = e * np.clip((ao - 0.6) * 4.0, 0, 1)
    cavity = np.clip((0.85 - ao) * 1.6, 0, 1)
    c = np.clip(0.5 + 0.5 * convex - 0.5 * cavity, 0, 1)
    c[ids < 0] = 0.5
    return c


def class_index(maps, n_classes):
    return np.clip(np.round(maps["id"][..., 0] * (n_classes - 1)), 0, n_classes - 1).astype(np.int16)


def positions_mm(maps, scale_mm=300.0):
    return (maps["pos"][..., :3] - 0.5) * scale_mm
