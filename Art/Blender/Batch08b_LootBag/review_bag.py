"""Batch08b review renders (ART_PIPELINE 4): studio views per state, details at 0.3 m, the lit inside of the open bag,
the full bag beside the take it holds, in-use shots in the L1 set at the night and day keys, the folded bag in the
loadout layout, viewmodel views, clay and wireframe of the game mesh, and 'batch 08 scripted | batch 08b simulated'
per state. Every PNG gets a JPG copy (drylib.render.render)."""

import importlib.util
import math
import os

import bpy
from mathutils import Matrix, Vector

from drylib import geo
from drylib import level_l1 as L1
from drylib import materials as MAT
from drylib import render as R
from drylib import review as RV
import common as C08
import pattern as PT

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
EXPOSURE = {"day": 1.42, "night": 3.42}       # the pipeline's fixed exposure (batch 01 round 2)
DETAIL_FOV = 28.0
VM_FOV = 52.0
B = L1.B


def _b08():
    spec = importlib.util.spec_from_file_location("b08build", os.path.join(REPO, "Art", "Blender", "Batch08_ToolsGear", "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def meshes(bag):
    return [bag.objs[k] for k in ("shell", "webbing", "hardware")]


def show(bags, visible):
    for b in bags.values():
        for o in meshes(b):
            o.hide_render = b not in visible


def place(bag, mw):
    bag.root.matrix_world = mw
    bpy.context.view_layer.update()


def bounds(bag):
    return C08.bounds(meshes(bag))


def floor_place(bag, yaw=0.0, at=(0.0, 0.0)):
    place(bag, Matrix.Rotation(math.radians(yaw), 4, "Z"))
    mn, mx = bounds(bag)
    place(bag, Matrix.Translation((at[0] - (mn.x + mx.x) / 2, at[1] - (mn.y + mx.y) / 2, -mn.z)) @ bag.root.matrix_world)


def empty_pos(bag, name):
    bpy.context.view_layer.update()
    return next(e["obj"] for e in bag.empties if e["name"] == name).matrix_world.translation.copy()


def review_materials(bags, materials, log):
    """Per bag: copies of the fabric classes with the baked normal map on UV1 under the class weave (review only;
    the FBX keeps the class slots)."""
    for st, bag in bags.items():
        img = bpy.data.images.load(os.path.join(REPO, bag.info["texture"]["file"]), check_existing=True)
        img.colorspace_settings.name = "Non-Color"
        for o in meshes(bag):
            me = o.data
            for i, m in enumerate(me.materials):
                if m is None or m.name not in ("Fabric_Nylon", "Fabric_Ballistic", "Nylon_Webbing"):
                    continue
                c = m.copy()
                c.name = f"{m.name}__{st}"
                nt = c.node_tree
                bsdf = nt.nodes["Principled BSDF"]
                link = next((l for l in nt.links if l.to_socket == bsdf.inputs["Normal"]), None)
                tex = nt.nodes.new("ShaderNodeTexImage")
                tex.image = img
                uvn = nt.nodes.new("ShaderNodeUVMap")
                uvn.uv_map = "BakeUV"
                nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
                nm = nt.nodes.new("ShaderNodeNormalMap")
                nm.uv_map = "BakeUV"
                nt.links.new(tex.outputs["Color"], nm.inputs["Color"])
                if link is not None and link.from_node.type == "BUMP":
                    nt.links.new(nm.outputs["Normal"], link.from_node.inputs["Normal"])
                else:
                    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
                me.materials[i] = c
    log("review materials: baked normal maps on the fabric classes")


def studio_shot(scene, cove, lights, objs, path, d, el, fov=R.STUDIO_FOV, fill=0.86, centre=None, ortho=None):
    mn, mx, _ = R.world_bounds(objs)
    c = centre if centre is not None else (mn + mx) / 2
    radius = max((mx - mn).length / 2, 0.03) * fill
    aspect = scene.render.resolution_x / scene.render.resolution_y
    d = Vector((d[0], d[1], 0)).normalized()
    e = math.radians(el)
    dist = R.fit_distance(radius, fov, aspect)
    loc = c + Vector((d.x * math.cos(e) * dist, d.y * math.cos(e) * dist, math.sin(e) * dist))
    if ortho:
        loc = c + (loc - c).normalized() * 5.0
    cam = R.camera(scene, "Cam", loc, c, fov=fov, ortho=ortho)
    cam.data.clip_start = 0.005
    RV._place_studio(cove, lights, c, d if d.length > 0 else Vector((0, -1, 0)), radius)
    entry = {"file": os.path.basename(path), "framing": R.framing(scene, cam, objs)}
    entry["stats"] = R.render(scene, path, None)
    return entry


VIEWS = [("34", (0.57, -0.82), 24.0), ("side", (1.0, 0.0), 6.0), ("end", (0.0, -1.0), 6.0), ("top", (0.0, -0.02), 89.0)]


def state_views(scene, bags, bag, out, log, cove, lights):
    show(bags, [bag])
    floor_place(bag)
    v = {}
    for tag, d, el in VIEWS:
        p = os.path.join(out, f"{bag.name}_{tag}.png")
        if tag == "top":
            mn, mx = bounds(bag)
            c = (mn + mx) / 2
            sz = max(mx.x - mn.x, (mx.y - mn.y) * scene.render.resolution_y / scene.render.resolution_x) * 1.15
            cam = R.camera(scene, "Cam", c + Vector((0, -0.001, 3.0)), c, ortho=sz)
            cam.rotation_euler = (0, 0, 0)
            RV._place_studio(cove, lights, c, Vector((0, -1, 0)), (mx - mn).length / 2)
            v[tag] = {"file": os.path.basename(p), "ortho_m": round(sz, 3), "framing": R.framing(scene, cam, meshes(bag)),
                      "stats": R.render(scene, p, None)}
            bpy.data.objects["Cam"].data.type = "PERSP"
        else:
            v[tag] = studio_shot(scene, cove, lights, meshes(bag), p, d, el)
        log(f"  {v[tag]['file']}: {v[tag]['stats']}, inside {v[tag]['framing']['inside']}")
    return v


def detail_shot(scene, bag, name, point, normal, out, log, cove, lights, side=(0.5, -0.6, 0.0), frame_m=0.30):
    p, n = Vector(point), Vector(normal).normalized()
    d = (n * 1.0 + Vector(side) * 0.8 + Vector((0, 0, 0.35))).normalized()
    if d.z < 0.30:                        # never from under the floor
        d = Vector((d.x, d.y, 0.0)).normalized() * 0.954 + Vector((0, 0, 0.30))
    dist = frame_m / 2 / math.tan(math.radians(DETAIL_FOV / 2))
    cam = R.camera(scene, "Cam", p + d * dist, p, fov=DETAIL_FOV)
    cam.data.clip_start = 0.005
    dh = Vector((d.x, d.y, 0))
    RV._place_studio(cove, lights, p, dh.normalized() if dh.length > 0.1 else Vector((0, -1, 0)), 0.2)
    path = os.path.join(out, f"{bag.name}_detail_{name}.png")
    e = {"file": os.path.basename(path), "frame_height_m": frame_m, "distance_m": round(dist, 3), "fov_v_deg": DETAIL_FOV}
    e["stats"] = R.render(scene, path, None)
    log(f"  {e['file']}: {e['stats']}")
    return e

def details(scene, bags, out, log, cove, lights):
    bag = bags["full"]
    show(bags, [bag])
    floor_place(bag)
    mw = bag.root.matrix_world
    pts = bag.info["points"]
    v = {}
    for name, side in (("zip", (0.45, -0.75, 0.2)), ("handle_root", (0.2, -0.9, 0.0)), ("d_ring", (0.7, 0.0, 0.0)),
                       ("base_corner", (0.3, -0.8, 0.0))):
        p, n = pts[name]
        v["detail_" + name] = detail_shot(scene, bag, name, mw @ Vector(p), mw.to_3x3() @ Vector(n), out, log, cove,
                                          lights, side=side)
    return v


def inside_open(scene, bags, out, log, cove, lights, coll):
    """The open bag from above its mouth with a soft light into it, so the lining and seams read."""
    bag = bags["open"]
    show(bags, [bag])
    floor_place(bag)
    u = empty_pos(bag, "Use_Point")
    # round 2: along the opening, from above one end of the mouth: binding, zip tape, lining and the bag's floor
    cam = R.camera(scene, "Cam", u + Vector((0.05, -0.55, 0.42)), u + Vector((0.0, 0.05, -0.10)), fov=45.0)
    RV._place_studio(cove, lights, u, Vector((0.3, -1, 0)).normalized(), 0.4)
    lt = R.light(scene, coll, "Inside Fill", "AREA", tuple(u + Vector((-0.10, -0.25, 0.60))), tuple(u), power=28.0,
                 colour="#FFF4E8", size=0.35)
    path = os.path.join(out, f"{bag.name}_inside.png")
    e = {"file": os.path.basename(path), "note": "studio key plus a soft 0.35 m area light 0.65 m above the mouth "
                                                 "(review light, as a torch held over the bag)",
         "framing": R.framing(scene, cam, meshes(bag))}
    e["stats"] = R.render(scene, path, None)
    bpy.data.objects.remove(lt, do_unlink=True)
    log(f"  {e['file']}: {e['stats']}")
    return {"inside": e}


def loot_models(coll, materials):
    """The packed take (pattern.PACK) as simple review stand-ins: veneer boxes with felt tops (trays, watch boxes),
    a dark case (gold bars), a painted steel box (cash)."""
    objs = []
    for i, b in enumerate(PT.loot_boxes()):
        m = geo.Model(f"REVIEW_Loot_{i}", kind="architecture")
        hx, hy, hz = b["half"]
        slot = {"jewellery tray": "Wood_Veneer", "watch box": "Wood_Veneer", "gold bar case": "Plastic_Dark",
                "cash box": "Steel_Painted"}[b["name"]]
        m.box((-hx, -hy, -hz), (hx, hy, hz), slot, bevel=0.003)
        if b["name"] in ("jewellery tray", "watch box"):
            m.box((-hx + 0.008, -hy + 0.008, hz), (hx - 0.008, hy - 0.008, hz + 0.003), "Fabric_Felt", bevel=0.001)
        from drylib import export as X
        X.finish(m, coll, materials)
        m.obj.matrix_world = b["matrix"]
        objs.append(m.obj)
    return objs


def beside_take(scene, bags, out, log, cove, lights, coll, materials):
    bag = bags["full"]
    show(bags, [bag])
    floor_place(bag)
    loot = loot_models(coll, materials)
    off = Matrix.Translation((0.62, 0.0, 0.0))
    for o in loot:
        o.matrix_world = off @ o.matrix_world
    path = os.path.join(out, f"{bag.name}_with_take.png")
    e = studio_shot(scene, cove, lights, meshes(bag) + loot, path, (0.35, -0.94), 22.0)
    e["note"] = "left: the full bag; right: the seven pieces it holds, packed as in the cloth run (78.6 L)"
    for o in loot:
        o.hide_render = True
    log(f"  {e['file']}: {e['stats']}")
    return {"with_take": e}, loot


def contact_sheet(scene, bags, metrics, out, log, cove, lights, coll, materials):
    show(bags, list(bags.values()))
    x = 0.0
    labels = []
    for st in ("full", "open", "folded"):
        bag = bags[st]
        floor_place(bag)
        mn, mx = bounds(bag)
        w = mx.x - mn.x
        place(bag, Matrix.Translation((x + w / 2, 0, 0)) @ bag.root.matrix_world)
        mn, mx = bounds(bag)
        size = metrics[bag.name]["size_unity"]
        txt = f"{bag.name}\n{size[0] * 1000:.0f} x {size[1] * 1000:.0f} x {size[2] * 1000:.0f} mm\n{metrics[bag.name]['triangles']} tris"
        labels.append(RV._label(coll, bag.name + "_label", txt, ((mn.x + mx.x) / 2, mn.y - 0.06, 0.001), 0.028, materials["SET_Label"]))
        x = mx.x + 0.18
    bar = geo.Model("REVIEW_ScaleBar", kind="architecture")
    bar.box((0.0, -0.006, 0.0), (0.100, 0.006, 0.004), "Plastic_White")
    bar.box((0.0, -0.010, 0.0), (0.002, 0.010, 0.006), "Plastic_Dark")
    bar.box((0.098, -0.010, 0.0), (0.100, 0.010, 0.006), "Plastic_Dark")
    from drylib import export as X
    X.finish(bar, coll, materials)
    allm = [o for b in bags.values() for o in meshes(b)]
    mn, mx, _ = R.world_bounds(allm)
    bar.obj.location = (mn.x, mn.y - 0.24, 0.0)
    labels.append(RV._label(coll, "bar_label", "100 mm", (mn.x + 0.05, mn.y - 0.26, 0.001), 0.024, materials["SET_Label"]))
    objs = allm + labels + [bar.obj]
    bmn, bmx, pts = R.world_bounds(objs)
    centre = (bmn + bmx) / 2
    e = math.radians(35)
    fwd = Vector((0, math.cos(e), -math.sin(e)))
    up = Vector((0, math.sin(e), math.cos(e)))
    us = [(p - centre).dot(up) for p in pts]
    rs = [(p - centre).dot(Vector((1, 0, 0))) for p in pts]
    aspect = scene.render.resolution_x / scene.render.resolution_y
    centre = centre + up * (max(us) + min(us)) / 2 + Vector((1, 0, 0)) * (max(rs) + min(rs)) / 2
    scale = max(max(us) - min(us), (max(rs) - min(rs)) / aspect) * 1.08
    cam = R.camera(scene, "Cam", centre - fwd * 10, centre, ortho=scale)
    cove.location = (centre.x, bmx.y + 1.0, 0)
    cove.rotation_euler = (0, 0, 0)
    key, fill, rim = lights
    for obj, offv, pw in ((key, Vector((-2, -3, 3.5)), 520), (fill, Vector((3, -3, 2)), 160), (rim, Vector((0, 3, 3)), 260)):
        obj.location = centre + offv
        R.look_at(obj, centre)
        obj.data.energy = pw
        obj.data.size = 4.0
    path = os.path.join(out, "contact_sheet.png")
    st_ = R.render(scene, path, None)
    cam.data.type = "PERSP"
    for o in labels + [bar.obj]:
        o.hide_render = True
    log(f"  contact_sheet: {st_}")
    return {"contact_sheet": {"file": "contact_sheet.png", "ortho_m": round(scale, 3), "scale_bar_mm": 100, "stats": st_}}

def clay_wire(scene, bags, bag, out, log, cove, lights, coll):
    show(bags, [bag])
    floor_place(bag)
    clay = bpy.data.materials.get("REVIEW_Clay")
    if clay is None:
        clay = bpy.data.materials.new("REVIEW_Clay")
        clay.use_nodes = True
        b = clay.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = MAT.hex_lin("#8A8C90")
        b.inputs["Roughness"].default_value = 0.6
        dark = bpy.data.materials.new("REVIEW_Wire")
        dark.use_nodes = True
        dark.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = MAT.hex_lin("#1E2A3A")
    dark = bpy.data.materials["REVIEW_Wire"]
    saved = {o: list(o.data.materials) for o in meshes(bag)}
    for o in meshes(bag):
        for i in range(len(o.data.materials)):
            o.data.materials[i] = clay
    v = {}
    v["clay"] = studio_shot(scene, cove, lights, meshes(bag), os.path.join(out, f"{bag.name}_clay.png"), (0.57, -0.82), 24.0)
    wires = []
    for o in meshes(bag):
        w = o.copy()
        w.data = o.data.copy()
        coll.objects.link(w)
        w.data.materials.clear()
        w.data.materials.append(dark)
        for p in w.data.polygons:
            p.material_index = 0
        mod = w.modifiers.new("Wire", "WIREFRAME")
        mod.thickness = 0.0009
        mod.use_replace = True
        mod.use_even_offset = False       # round 3: even offset shot spikes out of near-degenerate corners (the 'stray line')
        wires.append(w)
    v["wire"] = studio_shot(scene, cove, lights, meshes(bag), os.path.join(out, f"{bag.name}_wire.png"), (0.57, -0.82), 24.0)
    for w in wires:
        bpy.data.objects.remove(w, do_unlink=True)
    for o, mats in saved.items():
        for i, m in enumerate(mats):
            o.data.materials[i] = m
    log(f"  {bag.name} clay and wire: {v['clay']['stats']}, {v['wire']['stats']}")
    return v


def viewmodel(scene, bags, bag, out, log, cove, lights):
    """First-person view at the viewmodel lens (52 degrees), eye 1.65 m: the full bag carried at the right hip,
    the open bag on the floor in front, the folded bag held in front of the chest; the view is turned until the
    whole bag is in frame (framing.inside)."""
    show(bags, [bag])
    eye = Vector((0, 0, R.EYE))
    if bag.state == "full":
        place(bag, Matrix.Identity(4))
        g = empty_pos(bag, "Grip_R")
        place(bag, Matrix.Translation(Vector((0.26, 0.12, 0.80)) - g))
    elif bag.state == "open":
        floor_place(bag, yaw=90.0, at=(0.0, 0.62))
    else:
        place(bag, Matrix.Rotation(math.radians(-90), 4, "Z"))
        g = empty_pos(bag, "Grip_R")
        place(bag, Matrix.Translation(Vector((0.14, 0.38, 1.18)) - g) @ bag.root.matrix_world)
    mn, mx = bounds(bag)
    c = (mn + mx) / 2
    fwd = Vector((0, math.cos(math.radians(-30)), math.sin(math.radians(-30))))
    for k in (0.65, 0.8, 0.9, 1.0):
        d = (fwd.lerp((c - eye).normalized(), k)).normalized()
        cam = R.camera(scene, "Cam", eye, eye + d, fov=VM_FOV)
        cam.data.clip_start = 0.01
        fr = R.framing(scene, cam, meshes(bag))
        if fr["inside"]:
            break
    RV._place_studio(cove, lights, c, Vector((0, -1, 0)), 0.6)
    cove.location.z = 0.0
    path = os.path.join(out, f"{bag.name}_vm.png")
    e = {"file": os.path.basename(path), "fov_v_deg": VM_FOV, "camera": [0, 0, R.EYE], "framing": fr,
         "turn_toward_bag": k}
    e["stats"] = R.render(scene, path, None)
    log(f"  {e['file']}: inside {fr['inside']}, {e['stats']}")
    floor_place(bag)
    return {"vm": e}


def compare(scene, bags, bag, materials, out, log, cove, lights, coll):
    """Batch 08's scripted bag (its exported FBX) and this batch's, side by side under the same light and lens."""
    fbx = os.path.join(REPO, "Art", "Export", "Batch08_ToolsGear", bag.name + ".fbx")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=fbx, use_manual_orientation=True, axis_forward="Z", axis_up="Y",
                             global_scale=1.0, bake_space_transform=False)
    new = [o for o in bpy.data.objects if o not in before]
    olds = [o for o in new if o.type == "MESH"]
    for o in olds:
        for i, m in enumerate(o.data.materials):
            if m is not None and m.name.split(".")[0] in materials:
                o.data.materials[i] = materials[m.name.split(".")[0]]
    root = next(o for o in new if o.parent is None)
    show(bags, [bag])
    floor_place(bag)
    bpy.context.view_layer.update()
    omn, omx = C08.bounds(olds)
    mn, mx = bounds(bag)
    gap = 0.16
    wo, wn = omx.x - omn.x, mx.x - mn.x
    root.matrix_world = Matrix.Translation((-(wo + gap) / 2 - (omn.x + omx.x) / 2, -(omn.y + omx.y) / 2, -omn.z)) @ root.matrix_world
    place(bag, Matrix.Translation(((wn + gap) / 2, 0, 0)) @ bag.root.matrix_world)
    bpy.context.view_layer.update()
    omn, omx = C08.bounds(olds)
    mn, mx = bounds(bag)
    labs = [RV._label(coll, "cmp_a", "batch 08 scripted", ((omn.x + omx.x) / 2, min(omn.y, mn.y) - 0.05, 0.001), 0.03,
                      materials["SET_Label"]),
            RV._label(coll, "cmp_b", "batch 08b simulated", ((mn.x + mx.x) / 2, min(omn.y, mn.y) - 0.05, 0.001), 0.03,
                      materials["SET_Label"])]
    path = os.path.join(out, f"compare_{bag.state}.png")
    e = studio_shot(scene, cove, lights, olds + meshes(bag) + labs, path, (0.30, -0.95), 24.0, fill=0.80)
    e["left"] = os.path.relpath(fbx, REPO).replace("\\", "/")
    for o in new + labs:
        bpy.data.objects.remove(o, do_unlink=True)
    floor_place(bag)
    log(f"  {e['file']}: {e['stats']}")
    return {"compare": e}

def mannequin(coll, materials, foot, facing_deg, hand_lateral=0.27, hand_h=0.80):
    """Review stand-in for the player's body (ART_BIBLE: characters are capsule mannequins until Batch10): legs,
    torso, head and the right arm down to the hand that carries the bag. foot: Blender (x, y); facing: yaw of the
    forward direction (degrees from +y)."""
    from drylib import export as X
    m = geo.Model("REVIEW_Mannequin", kind="architecture")
    rot = Matrix.Rotation(math.radians(facing_deg), 4, "Z")
    m.push(Matrix.Translation((foot[0], foot[1], 0.0)) @ rot)
    for sx in (-0.10, 0.10):
        m.cyl((sx, 0, 0.0), (sx, 0, 0.86), 0.075, "SET_Dark", segs=10)
    m.cyl((0, 0, 0.84), (0, 0, 1.46), 0.17, "SET_Dark", segs=14)
    m.cyl((0, 0, 1.50), (0, 0, 1.76), 0.10, "SET_Dark", segs=12)
    m.cyl((0.21, 0, 1.40), (hand_lateral, 0.02, hand_h + 0.05), 0.045, "SET_Dark", segs=8)
    m.cyl((-0.21, 0, 1.40), (-0.25, -0.02, 0.86), 0.045, "SET_Dark", segs=8)
    m.pop()
    X.finish(m, coll, materials)
    hand = (Matrix.Translation((foot[0], foot[1], 0.0)) @ rot) @ Vector((hand_lateral, 0.02, hand_h))
    return m.obj, hand


def in_use(scene, bags, materials, out, log, coll):
    b08 = _b08()
    set_coll = bpy.data.collections.new("UseSet")
    scene.collection.children.link(set_coll)
    bobjs, _ = L1.build_building(set_coll, materials, [])
    b08.remove_grate(bobjs)
    day, night = L1.build_keys(scene, materials, [dict(name="West", x0=0.1, x1=3.25), dict(name="East", x0=6.75, x1=9.9)])
    L1.build_keys_boh(scene, day, night)
    stands = b08.build_standins(set_coll, materials)
    lights = bpy.data.collections.new("UseLights")
    scene.collection.children.link(lights)
    full = bags["full"]
    res = {}
    man, hand = mannequin(set_coll, materials, B(8.25, 0, 12.15)[:2], 180.0)
    man.hide_render = True

    def clear():
        for o in list(lights.objects):
            bpy.data.objects.remove(o, do_unlink=True)

    def shot(name, key, cam, target, fov, note, visible_stands=(), man_on=False):
        L1.apply_key(scene, key, day, night)
        scene.view_settings.exposure = EXPOSURE[key]
        for k, o in stands.items():
            o.hide_render = k not in visible_stands
        man.hide_render = not man_on
        c = R.camera(scene, "Cam", B(*cam), B(*target), fov=fov)
        c.data.clip_start = 0.01
        path = os.path.join(out, name + ".png")
        st = R.render(scene, path, None)
        res[name] = {"file": name + ".png", "key": f"{key} (ART_BIBLE 5.2 / 5.3, L1 review keys)",
                     "exposure_stops": EXPOSURE[key], "camera_unity": cam, "target_unity": target, "fov_v_deg": fov,
                     "note": note, "stats": st}
        log(f"  {name}: {st}")

    show(bags, [full])
    # 1 set down by the safe
    floor_place(full, yaw=75.0, at=B(8.45, 0, 13.10)[:2])
    for key in ("night", "day"):
        clear()
        if key == "night":
            R.light(scene, lights, "Torch Beam", "SPOT", B(7.75, 1.55, 11.80), B(8.45, 0.20, 13.10), power=8.0,
                    colour="#FFF4E8", angle=42, blend=0.45, radius=0.008)
            note = "full bag set down by the safe in the strong room; the player's torch from beside the camera"
        else:
            R.light(scene, lights, "Batten Light Strong Room", "AREA", B(8.35, 2.93, 12.75), B(8.35, 0, 12.75),
                    power=L1.BOH_DAY * 2.0, colour="#F4F7FF", size=1.2)
            note = "full bag set down by the safe; the strong room batten switched on (by day it is off until staff go in; review light keyed as the workshop batten)"
        shot(f"use_bag_by_safe_{key}", key, (7.65, 1.45, 11.72), (8.50, 0.30, 13.12), 55.0, note, ("STAND_Safe",))
    # 2 carried at the right hip by the handles, pulled taut through the grip wrap to the hand (review variant of the
    # webbing, build.carried_variant); seen from the carrier's eye looking down at the hip; the capsule is hidden
    for k in ("webbing", "hardware"):
        full.objs[k].hide_render = True
        full.objs["carried_" + k].hide_render = False
    hand_l = Vector(full.info["carried_hand_point_m"])
    foot = Vector(B(8.25, 0, 12.15))
    hand_w = Vector((foot.x - 0.24, foot.y, 0.88))             # right hand of a carrier facing -y (Unity -z)
    place(full, Matrix.Translation(hand_w - hand_l))
    eye = Vector((foot.x, foot.y - 0.08, 1.65))
    cam_u = (eye.x, eye.z, eye.y)
    mn, mx = bounds(full)
    tgt = (mn + mx) / 2 + Vector((0.0, 0.0, 0.10))
    tgt_u = (tgt.x, tgt.z, tgt.y)
    for key in ("night", "day"):
        clear()
        if key == "night":
            power = 2.5
            for _ in range(3):
                clear()
                R.light(scene, lights, "Torch Beam", "SPOT", tuple(eye + Vector((0.05, -0.05, -0.1))), tuple(tgt),
                        power=power, colour="#FFF4E8", angle=55, blend=0.5, radius=0.008)
                shot("use_bag_carried_night", key, cam_u, tgt_u, 62.0,
                     "full bag carried at the right hip, hanging from the hand by its handles (taut through the grip "
                     "wrap; review variant of the webbing); from the carrier's eye at 1.65 m, the player's torch",
                     ("STAND_Safe",), False)
                m = res["use_bag_carried_night"]["stats"]["mean_log_luminance"]
                if 0.025 <= m <= 0.045:
                    break
                power *= max(0.25, min(4.0, 0.035 / max(m, 1e-4)))
            res["use_bag_carried_night"]["torch_power_w"] = round(power, 3)
        else:
            R.light(scene, lights, "Batten Light Strong Room", "AREA", B(8.35, 2.93, 12.75), B(8.35, 0, 12.75),
                    power=L1.BOH_DAY * 2.0, colour="#F4F7FF", size=1.2)
            shot("use_bag_carried_day", key, cam_u, tgt_u, 62.0, "the same carry under the strong room batten",
                 ("STAND_Safe",), False)
    for k in ("webbing", "hardware"):
        full.objs[k].hide_render = False
        full.objs["carried_" + k].hide_render = True
    floor_place(full)
    # 3 the open bag beside the safe, a jewellery tray going in at its Use_Point
    ob_ = bags["open"]
    show(bags, [ob_])
    floor_place(ob_, yaw=80.0, at=B(8.40, 0, 13.05)[:2])
    u = empty_pos(ob_, "Use_Point")
    tray = stands.get("STAND_Tray")
    if tray is not None:
        tray.matrix_world = (Matrix.Translation(u + Vector((0.02, -0.04, 0.16))) @ Matrix.Rotation(math.radians(90), 4, "X")
                             @ Matrix.Rotation(math.radians(-35), 4, "Y"))
    for key in ("night", "day"):
        clear()
        if key == "night":
            R.light(scene, lights, "Torch Beam", "SPOT", B(7.75, 1.55, 11.80), B(8.40, 0.15, 13.05), power=8.0,
                    colour="#FFF4E8", angle=42, blend=0.45, radius=0.008)
        else:
            R.light(scene, lights, "Batten Light Strong Room", "AREA", B(8.35, 2.93, 12.75), B(8.35, 0, 12.75),
                    power=L1.BOH_DAY * 2.0, colour="#F4F7FF", size=1.2)
        shot(f"use_bag_open_by_safe_{key}", key, (7.60, 1.45, 11.80), (8.40, 0.20, 13.05), 52.0,
             "the open bag on the strong room floor by the safe, a jewellery tray (stand-in) going in at its Use_Point",
             ("STAND_Safe", "STAND_Tray"))
    # 4 round 3: the rolled bag where the level could show it, on the strong room floor, at 0.6 m and 1.2 m
    fb = bags["folded"]
    show(bags, [fb])
    floor_place(fb, yaw=25.0, at=B(7.95, 0, 12.55)[:2])
    mn, mx = bounds(fb)
    c = (mn + mx) / 2
    for dist, key in ((0.6, "day"), (1.2, "day"), (1.2, "night")):
        clear()
        d = Vector((0.55, -0.62, 0.0)).normalized()
        cam = c + d * (dist * math.cos(math.radians(38))) + Vector((0, 0, dist * math.sin(math.radians(38))))
        if key == "night":
            R.light(scene, lights, "Torch Beam", "SPOT", tuple(cam + Vector((0.05, 0.0, 0.25))), tuple(c), power=4.0,
                    colour="#FFF4E8", angle=40, blend=0.45, radius=0.008)
        else:
            R.light(scene, lights, "Batten Light Strong Room", "AREA", B(8.35, 2.93, 12.75), B(8.35, 0, 12.75),
                    power=L1.BOH_DAY * 2.0, colour="#F4F7FF", size=1.2)
        shot(f"use_bag_rolled_{dist:.1f}m_{key}", key, (cam.x, cam.z, cam.y), (c.x, c.z, c.y), 50.0,
             f"the rolled bag on the strong room floor, camera {dist:.1f} m from it, 38 degrees down")
    show(bags, [full])
    clear()
    set_coll.hide_render = True
    day.hide_render = night.hide_render = True
    lights.hide_render = True
    scene.view_settings.exposure = 0.0
    floor_place(full)
    return res, b08


def loadout(scene, bags, materials, out, log, cove, lights, coll, b08):
    """Batch 08's loadout layout (its approved tools as they stand) with this batch's folded bag in the bag's place."""
    tools = []
    for t in b08.build_tools():
        if t.tag.startswith("Bag"):
            continue
        C08.realize(t, coll, materials)
        tools.append(t)
    fb = bags["folded"]
    fb.studio = Matrix.Identity(3)
    tools.append(fb)
    show(bags, [fb])
    e = b08.layout(scene, tools, materials, out, None if False else (lambda m: log("  " + m)), cove, lights)
    for t in tools:
        if t is not fb:
            for o in C08.descendants(t.root):
                o.hide_render = True
    floor_place(fb)
    log(f"  loadout_layout: {e['stats']}")
    return {"loadout_layout": e}


def render_all(scene, bags, materials, metrics, out, log, only=None):
    device = R.setup_cycles(scene, samples=96)
    log(f"cycles device {device}")
    studio_coll, cove, lights = RV.studio(scene, materials)
    R.world(scene, "#9A9A9A", 0.35)
    review_materials(bags, materials, log)
    coll = bpy.data.collections.new("Review")
    scene.collection.children.link(coll)
    views = {}

    def want(k):
        return only is None or k in only

    for st in ("full", "open", "folded"):
        bag = bags[st]
        v = {}
        if want("views"):
            v.update(state_views(scene, bags, bag, out, log, cove, lights))
        if want("vm"):
            v.update(viewmodel(scene, bags, bag, out, log, cove, lights))
        if want("clay"):
            v.update(clay_wire(scene, bags, bag, out, log, cove, lights, coll))
        if want("compare"):
            v.update(compare(scene, bags, bag, materials, out, log, cove, lights, coll))
        views[bag.name] = v
    if want("details"):
        views[bags["full"].name].update(details(scene, bags, out, log, cove, lights))
    if want("inside"):
        views[bags["open"].name].update(inside_open(scene, bags, out, log, cove, lights, coll))
    if want("take"):
        e, _ = beside_take(scene, bags, out, log, cove, lights, coll, materials)
        views[bags["full"].name].update(e)
    if want("contact"):
        views["contact_sheet"] = contact_sheet(scene, bags, metrics, out, log, cove, lights, coll, materials)["contact_sheet"]
    b08 = None
    if want("use"):
        studio_coll.hide_render = True
        res, b08 = in_use(scene, bags, materials, out, log, coll)
        views["in_use"] = res
        studio_coll.hide_render = False
        R.world(scene, "#9A9A9A", 0.35)
    if want("loadout"):
        views["loadout_layout"] = loadout(scene, bags, materials, out, log, cove, lights, coll, b08 or _b08())["loadout_layout"]
    return views