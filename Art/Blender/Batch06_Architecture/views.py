"""Review views for Batch06: elevations with a scale bar, three-quarter views, states, clay and wire, details,
contact sheet, set shots in the L1 building. Review only; nothing here is exported."""

import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

from common import A, B, REPO, geo
from drylib import level_l1 as L1
from drylib import materials as MAT
from drylib import render as R
from drylib import review as RV

DETAIL_FOV = 40.0


def set_mat(name, hexc, rough=0.6, **kw):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, bsdf, out = MAT._new(name)
    bsdf.inputs["Base Color"].default_value = MAT.hex_lin(hexc)
    bsdf.inputs["Roughness"].default_value = rough
    for k, v in kw.items():
        bsdf.inputs[k].default_value = v
    return m


def clay_materials():
    clay = set_mat("SET_Clay", "#9A9894", 0.65)
    wire = bpy.data.materials.get("SET_ClayWire")
    if wire is None:
        wire, nt, bsdf, out = MAT._new("SET_ClayWire")
        bsdf.inputs["Base Color"].default_value = MAT.hex_lin("#9A9894")
        bsdf.inputs["Roughness"].default_value = 0.65
        wf = nt.nodes.new("ShaderNodeWireframe")
        wf.use_pixel_size = True
        wf.inputs["Size"].default_value = 1.0
        dark = nt.nodes.new("ShaderNodeBsdfDiffuse")
        dark.inputs["Color"].default_value = MAT.hex_lin("#1E2A36")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(wf.outputs["Fac"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(dark.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return clay, wire


class Override:
    """Swap every non-glass slot of the given objects for one material (clay), and restore."""

    def __init__(self, objs, mat, keep=("Glass_Laminated", "Glass_Float", "Glass_Crazed")):
        self.saved = []
        for o in objs:
            for i, s in enumerate(o.material_slots):
                if s.material is not None and s.material.name.split(".")[0] in keep:
                    continue
                self.saved.append((o, i, s.material))
                s.material = mat

    def restore(self):
        for o, i, m in self.saved:
            o.material_slots[i].material = m


def glass_edge_materials(materials):
    if "SET_GlassEdge" not in materials:
        m = set_mat("SET_GlassEdge", "#8FC2A8", 0.08, **{"Transmission Weight": 0.55})
        materials["SET_GlassEdge"] = m
    return materials["SET_GlassEdge"]


def tint_glass_edges(obj, materials):
    """Review only: faces of a glass part whose normal lies in the pane plane (the edges) take the ART_BIBLE 4 edge
    tint, so a pane, a hole and a cut read by their edges; in Unity M_Glass does this."""
    edge = glass_edge_materials(materials)
    me = obj.data
    gl = [i for i, m in enumerate(me.materials) if m is not None and m.name in ("Glass_Laminated", "Glass_Float")]
    if not gl:
        return
    if edge.name not in [m.name for m in me.materials]:
        me.materials.append(edge)
    idx = [m.name for m in me.materials].index(edge.name)
    for p in me.polygons:
        if p.material_index in gl and abs(p.normal.y) < 0.5:
            p.material_index = idx


def scale_bar(coll, origin, length=1.0, along=(1, 0, 0), up=(0, 0, 1), h=0.025, materials=None, name="ScaleBar",
              label="1 m"):
    """A black and white bar in 0.1 m segments with a label, standing in the plane along/up."""
    blk = set_mat("SET_BarBlack", "#151515", 0.8)
    wht = set_mat("SET_BarWhite", "#EDEDED", 0.8)
    a, u = Vector(along).normalized(), Vector(up).normalized()
    n = a.cross(u)
    objs = []
    seg = length / 10
    for i in range(10):
        bm = bmesh.new()
        p0 = Vector(origin) + a * seg * i
        vs = [bm.verts.new(p0 + a * dx + u * dz + n * dn) for dn in (0, 0.004) for dx, dz in ((0, 0), (seg, 0), (seg, h), (0, h))]
        for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            bm.faces.new([vs[k] for k in f])
        me = bpy.data.meshes.new(f"{name}_{i}")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(blk if i % 2 == 0 else wht)
        o = bpy.data.objects.new(f"{name}_{i}", me)
        coll.objects.link(o)
        objs.append(o)
    cu = bpy.data.curves.new(name + "_t", "FONT")
    cu.body = label
    cu.size = h * 2.2
    cu.align_x = "LEFT"
    cu.materials.append(blk)
    t = bpy.data.objects.new(name + "_t", cu)
    m = Matrix(((a.x, u.x, -n.x, 0), (a.y, u.y, -n.y, 0), (a.z, u.z, -n.z, 0), (0, 0, 0, 1)))
    t.matrix_world = Matrix.Translation(Vector(origin) + a * (length + 0.03) + u * 0.0) @ m
    coll.objects.link(t)
    objs.append(t)
    return objs


def asm_bounds(asm):
    return A.bounds(A.meshes(asm))


def frame_view(scene, asm, out, name, d, el_deg, log, cove, lights, fov=R.STUDIO_FOV, target=None, radius=None,
               dist=None):
    mn, mx = asm_bounds(asm)
    centre = (mn + mx) / 2 if target is None else Vector(target)
    radius = radius or (mx - mn).length / 2
    aspect = scene.render.resolution_x / scene.render.resolution_y
    dist = dist or R.fit_distance(radius, fov, aspect)
    d = Vector((d[0], d[1], 0)).normalized()
    e = math.radians(el_deg)
    loc = centre + Vector((d.x * math.cos(e) * dist, d.y * math.cos(e) * dist, math.sin(e) * dist))
    cam = R.camera(scene, "Cam", loc, centre, fov=fov)
    cam.data.clip_start = 0.005
    RV._place_studio(cove, lights, centre, d, max(radius, 0.4))
    path = os.path.join(out, name + ".png")
    st = R.render(scene, path, log)
    return {"file": name + ".png", "stats": st, "camera": [round(c, 3) for c in loc], "fov": fov}


def elevation(scene, asm, out, name, face, log, cove, lights, coll):
    """Orthographic elevation of one face with a 1 m scale bar at the model's foot."""
    mn, mx = asm_bounds(asm)
    centre = (mn + mx) / 2
    f = Vector(face).normalized()
    along = Vector((1, 0, 0)) if abs(f.y) > 0.5 else Vector((0, 1, 0))
    if f.dot(Vector((0, 1, 0))) > 0.5 or f.dot(Vector((-1, 0, 0))) > 0.5:
        along = -along
    w = abs((mx - mn).dot(along))
    h = mx.z - mn.z
    bar_len = 1.0 if w > 1.3 else (0.5 if w > 0.6 else 0.2)
    origin = Vector((centre.x, centre.y, max(mn.z, 0.0) + 0.002)) - along * (w / 2) + f * ((abs((mx - mn).dot(f)) / 2) + 0.03)
    bars = scale_bar(coll, origin, bar_len, along=along, label=f"{bar_len:g} m")
    aspect = scene.render.resolution_x / scene.render.resolution_y
    scale = max(h + 0.3, (w + 0.4) / aspect) * 1.08
    loc = centre + f * 20.0 + Vector((0, 0, -0.05))
    cam = R.camera(scene, "Cam", loc, centre + Vector((0, 0, -0.05)), ortho=scale)
    RV._place_studio(cove, lights, centre, Vector((f.x, f.y, 0)).normalized(), max(w, h) / 2)
    path = os.path.join(out, name + ".png")
    st = R.render(scene, path, log)
    for o in bars:
        bpy.data.objects.remove(o, do_unlink=True)
    cam.data.type = "PERSP"
    return {"file": name + ".png", "stats": st, "scale_bar_m": bar_len, "ortho_scale_m": round(scale, 3)}


def detail(scene, asm, out, name, point, direction, dist, log, cove, lights, fov=DETAIL_FOV):
    p = asm.root.matrix_world @ Vector(point)
    d = (asm.root.matrix_world.to_3x3() @ Vector(direction)).normalized()
    loc = p + d * dist
    cam = R.camera(scene, "Cam", loc, p, fov=fov)
    cam.data.clip_start = 0.003
    hd = Vector((d.x, d.y, 0))
    RV._place_studio(cove, lights, p, hd.normalized() if hd.length > 0.1 else Vector((0, -1, 0)), 0.3)
    path = os.path.join(out, name + ".png")
    st = R.render(scene, path, log)
    return {"file": name + ".png", "stats": st, "distance_m": dist, "fov_v_deg": fov, "point_asm": [round(c, 4) for c in point]}


def label(coll, name, text, loc, size, mat):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "TOP"
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    o.location = loc
    o.rotation_euler = (math.radians(90), 0, 0)
    coll.objects.link(o)
    return o


def contact_sheet(scene, asms, metrics, out, log, cove, lights, coll):
    """Every assembly in its default state, street (front) face to the camera, in rows at one scale, with name, size
    (Unity x, y, z) and triangles; orthographic, so every model is at the same scale."""
    lab = set_mat("SET_LabelLight", "#F2F2F2", 0.9, **{"Emission Color": (1, 1, 1, 1), "Emission Strength": 1.2})
    limit = 10.5
    info = []
    for a in asms:
        A.pose(a)
        yaw = math.atan2(-1.0, 0.0) - math.atan2(a.front.y, a.front.x)
        a.root.matrix_world = Matrix.Rotation(yaw, 4, "Z")
        bpy.context.view_layer.update()
        mn, mx = asm_bounds(a)
        info.append((a, yaw, mn, mx))
    rows, cur, wsum = [], [], 0.0
    for it in info:
        w = it[3].x - it[2].x
        if cur and wsum + w > limit:
            rows.append(cur)
            cur, wsum = [], 0.0
        cur.append(it)
        wsum += max(w + 0.5, 1.2)
    if cur:
        rows.append(cur)
    labels, placed = [], []
    top = 0.0
    for row in rows:
        rh = max(it[3].z - it[2].z for it in row)
        base = top - rh
        x = 0.0
        for a, yaw, mn, mx in row:
            w = mx.x - mn.x
            off = Vector((x - mn.x, -mn.y, base - mn.z))
            a.root.matrix_world = Matrix.Translation(off) @ Matrix.Rotation(yaw, 4, "Z")
            mt = metrics[a.name]
            sz = mt["size_unity"]
            txt = f"{a.name[3:]}\n{sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f} m\n{mt['triangles_default']} tris"
            labels.append(label(coll, a.name + "_lbl", txt, (x + w / 2, -2.0, base - 0.06), 0.15, lab))
            placed.append(a)
            x += max(w + 0.5, 1.2)
        top = base - 0.75
    bpy.context.view_layer.update()
    objs = [o for a in placed for o in A.meshes(a)]
    mn, mx = A.bounds(objs)
    lmn = min(mn.z, top + 0.1)
    centre = Vector(((mn.x + mx.x) / 2, 0, (lmn + mx.z) / 2))
    aspect = scene.render.resolution_x / scene.render.resolution_y
    scale = max(mx.z - lmn + 0.2, (mx.x - mn.x + 0.4) / aspect) * 1.05
    cam = R.camera(scene, "Cam", centre + Vector((0, -30, 0)), centre, ortho=scale)
    cove.location = (centre.x, 2.5, lmn - 0.2)
    cove.rotation_euler = (0, 0, 0)
    key, fill, rim = lights
    for o, offv, pw in ((key, Vector((-4, -9, 6)), 2600), (fill, Vector((7, -8, 2)), 900), (rim, Vector((0, 8, 6)), 1200)):
        o.location = centre + offv
        R.look_at(o, centre)
        o.data.energy = pw
        o.data.size = 6.0
    path = os.path.join(out, "contact_sheet.png")
    st = R.render(scene, path, log)
    cam.data.type = "PERSP"
    for o in labels:
        bpy.data.objects.remove(o, do_unlink=True)
    return {"file": "contact_sheet.png", "stats": st, "ortho_scale_m": round(scale, 3)}
