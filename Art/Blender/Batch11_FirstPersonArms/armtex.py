"""High poly, UVs, cage bake and the texture set of SK_Player_Arms_A (Batch11).

One 2048 atlas for one arm (glove and sleeve); the left arm is the right one mirrored and shares its UVs (Unity's
MikkTSpace tangents carry the mirrored islands' sign). The bake is drylib.bake (weapons method): each low part only
from its own high part, a tight and a wide cage, the inward-texel check on the saved 8-bit map. Fine detail that a
1 mm high poly cannot carry (leather grain, knit, canvas twill, stitches) is added in texture space from each texel's
bind-pose position (armdetail), as a height whose UV gradient becomes a tangent-space normal.
"""

import math
import os

import bmesh
import bpy
import numpy as np

import armdetail as D
import armgeo as G
from drylib import bake as BK

PX = 2048
# round 3 (integrator's ruling after the Unity measure: the glove read pale grey in the level): a black work glove at
# the art bible's floor (ART_BIBLE 3.2, luma 40 for every non-metal): leather #2B2C2E (luma 44), stretch #28292C (41),
# rubber #2A2B2D; the form comes from shape, normal and a wider smoothness contrast (leather 0.40, stretch 0.12)
ALBEDO = {D.LEATHER: "#2B2C2E", D.STRETCH: "#28292C", D.RUBBER: "#2A2B2D", D.SHELL: "#3A4048", D.RIB: "#2C2F35"}
SMOOTH = {D.LEATHER: 0.40, D.STRETCH: 0.12, D.RUBBER: 0.26, D.SHELL: 0.12, D.RIB: 0.08}
GLOVE_PAD = "#292A2D"        # knuckle pad: a step under the palm leather (round 2: #34363A)
GLOVE_WORN = "#404245"       # rubbed leather (round 2: #5A5C5F), the same step over the leather as before
GLOVE_THREAD = "#3A3C3F"     # stitching (round 2: #55585D)
GRAIN = {D.LEATHER: ("grain", 0.05), D.STRETCH: ("knit", 0.06), D.RUBBER: ("grain", 0.02), D.SHELL: ("twill", 0.05),
         D.RIB: ("rib", 0.35)}


def srgb_to_lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def luma8(rgb_srgb):
    return float(255 * (0.2126 * rgb_srgb[0] + 0.7152 * rgb_srgb[1] + 0.0722 * rgb_srgb[2]))


# ---------------------------------------------------------------------------------------------------- high poly

def hand_frame(obj):
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    M = np.array(obj.matrix_world)
    w = co @ M[:3, :3].T + M[:3, 3]
    return (w - np.array(tuple(G.WRIST_BIND))) * 1000.0


def vertex_normals(obj):
    me = obj.data
    n = len(me.vertices)
    nr = np.empty(n * 3)
    me.vertices.foreach_get("normal", nr)
    return nr.reshape(n, 3)


def build_high(cage, name, coll, is_sleeve, level=4, log=print):
    hi = G.subdivided(cage, name, coll, level)
    P = hand_frame(hi)
    N = vertex_normals(hi)
    d, c = D.displacement(P, N, np.full(len(P), is_sleeve))
    co = (P + N * d[:, None]) / 1000.0 + np.array(tuple(G.WRIST_BIND))
    hi.data.vertices.foreach_set("co", co.ravel())
    hi.data.update()
    for g in list(hi.vertex_groups):
        hi.vertex_groups.remove(g)
    mat = bpy.data.materials.get("HighSlot") or bpy.data.materials.new("HighSlot")
    hi.data.materials.append(mat)          # the bake swaps slot materials: the high needs one
    log(f"  high {name}: {len(P)} vertices, displacement {d.min():.2f} to {d.max():.2f} mm")
    return hi, d


# ---------------------------------------------------------------------------------------------------- UVs

def unwrap(objs, angle=58.0, margin_px=10, boost=1.7):
    """One UV space for the right arm's low parts: smart projection, one texel density, packed. No custom normals (the
    mesh is mirrored for the left arm and deforms): smooth shading everywhere."""
    for o in bpy.context.scene.objects:
        o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0, area_weight=0.0, correct_aspect=True,
                             scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    # the glove (objs[0]) is what the view sees from 0.3 m: boost its texel density over the sleeve's
    bpy.ops.object.mode_set(mode="OBJECT")
    uvl = objs[0].data.uv_layers.active.data
    uv = np.empty(len(uvl) * 2)
    uvl.foreach_get("uv", uv)
    uvl.foreach_set("uv", uv * boost)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    m = margin_px / PX
    try:
        bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="ANY", scale=True,
                                merge_overlap=False, margin_method="FRACTION", margin=m, shape_method="CONCAVE")
    except TypeError:
        bpy.ops.uv.pack_islands(rotate=True, margin=m)
    bpy.ops.object.mode_set(mode="OBJECT")


def save_uvs(objs, path):
    data = {}
    for o in objs:
        uv = np.empty(len(o.data.loops) * 2)
        o.data.uv_layers.active.data.foreach_get("uv", uv)
        data[o.name] = uv
    np.savez_compressed(path, **data)


def load_uvs(objs, path):
    data = np.load(path)
    for o in objs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
        o.data.uv_layers.active.data.foreach_set("uv", data[o.name])


# ---------------------------------------------------------------------------------------------------- raster

def raster_attr(objs, px=PX):
    """Per texel: object index (-1 none), bind-pose hand-frame position (mm) and low-poly normal, from the UVs."""
    ids = np.full((px, px), -1, dtype=np.int16)
    pos = np.zeros((px, px, 3), dtype=np.float32)
    nrm = np.zeros((px, px, 3), dtype=np.float32)
    for k, o in enumerate(objs):
        me = o.data
        me.calc_loop_triangles()
        P = hand_frame(o)
        N = vertex_normals(o)
        uvl = me.uv_layers.active.data
        for tri in me.loop_triangles:
            li = tri.loops
            vi = tri.vertices
            t = np.array([uvl[li[0]].uv[:], uvl[li[1]].uv[:], uvl[li[2]].uv[:]]) * px
            x0, y0 = np.floor(t.min(0)).astype(int)
            x1, y1 = np.ceil(t.max(0)).astype(int)
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, px - 1), min(y1, px - 1)
            if x1 < x0 or y1 < y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax, ay), (bx, by), (cx, cy) = t
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-12:
                continue
            l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d
            l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d
            l3 = 1 - l1 - l2
            inside = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
            if not inside.any():
                continue
            yy, xx = np.nonzero(inside)
            yy += y0
            xx += x0
            w = np.stack([l1[inside], l2[inside], l3[inside]], 1)
            pos[yy, xx] = w @ P[list(vi)]
            nrm[yy, xx] = w @ N[list(vi)]
            ids[yy, xx] = k
    ln = np.linalg.norm(nrm, axis=2, keepdims=True)
    nrm /= np.maximum(ln, 1e-9)
    return ids, pos, nrm


def bleed(img, used, n=16):
    """Pad colour out of the islands (n passes of neighbour averaging into empty texels)."""
    out = img.copy()
    m = used.copy()
    for _ in range(n):
        acc = np.zeros_like(out)
        cnt = np.zeros(m.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sm = np.roll(np.roll(m, dy, 0), dx, 1)
            si = np.roll(np.roll(out, dy, 0), dx, 1)
            acc[sm & ~m] += si[sm & ~m]
            cnt[sm & ~m] += 1
        new = (cnt > 0) & ~m
        out[new] = acc[new] / cnt[new][..., None] if out.ndim == 3 else acc[new] / cnt[new]
        m = m | new
    return out


# ---------------------------------------------------------------------------------------------------- noise

def _hash3(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise3(P, cell, seed=0):
    p = P / cell
    i = np.floor(p).astype(np.int64)
    f = p - i
    u = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2])
                out = out + w * _hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out


def fbm(P, cell, seed=0, oct=3):
    s, a, tot = 0.0, 1.0, 0.0
    for k in range(oct):
        s = s + a * noise3(P, cell / (2 ** k), seed + k)
        tot += a
        a *= 0.5
    return s / tot


# ---------------------------------------------------------------------------------------------------- compose

def compose(maps, ids, count, pos, nrm, out_dir, name, log=print):
    used = ids >= 0
    idx = np.nonzero(used)
    P = pos[idx].astype(np.float64)
    N = nrm[idx].astype(np.float64)
    sleeve = ids[idx] == 1
    cls, f = D.classify(P, N, sleeve)
    seams = D.seam_lines(P, N, sleeve, cls, f)
    ao = np.clip(maps["ao"][..., 0][idx], 0, 1)
    edge = np.clip(maps["edge"][..., 0][idx], 0, 1)
    # albedo
    base = np.stack([srgb_to_lin(hex_rgb(ALBEDO[c])) for c in range(5)])[cls]
    var = 1.0 + 0.06 * (fbm(P, 22.0, 11) - 0.5) + 0.04 * (fbm(P, 3.0, 12) - 0.5)
    alb = base * var[:, None]
    sm = np.array([SMOOTH[c] for c in range(5)])[cls]
    # grime in the creases: darker and rougher
    cav = np.clip((0.9 - ao) * 1.6, 0, 1)
    alb *= (1.0 - 0.35 * cav)[:, None]
    sm = sm - 0.06 * cav
    # wear on the leather: fingertips, the palm's pads and the thumb's tip rubbed lighter, smoother, broken up
    leather = cls == D.LEATHER
    tip = np.clip(1 - f["from_tip"] / 14.0, 0, 1) * (f["dorsal"] < 0.35)
    palm = D.band(P[:, 1], 40.0, 34.0, 15.0) * D.band(P[:, 0], -2.0, 30.0, 10.0) * (f["dorsal"] < -0.5) * ~f["on_finger"]
    kp = D.knuckle_pad(P, f) * (~sleeve)
    rub = np.clip(tip + 0.7 * palm + 0.6 * edge * (f["dorsal"] > 0.2) * (1 - kp), 0, 1) * leather
    brk = smooth_noise = fbm(P, 2.5, 21)
    wear = np.clip(rub * (0.55 + 0.9 * (brk - 0.5)), 0, 1)
    worn = srgb_to_lin(hex_rgb(GLOVE_WORN))
    alb = alb * (1 - 0.55 * wear)[:, None] + worn * (0.55 * wear)[:, None]
    sm = sm + 0.14 * wear
    # round 2: the knuckle pad a step darker and less glossy than the palm leather (it read as pale tape): albedo
    # #34363A, smoothness 0.28, no rub on its edge
    padc = srgb_to_lin(hex_rgb(GLOVE_PAD))
    alb = alb * (1 - kp)[:, None] + padc * (var * (1.0 - 0.35 * cav))[:, None] * kp[:, None]
    sm = sm * (1 - kp) + 0.30 * kp
    # light dust on the canvas folds' crests and the knit
    dust = (cls == D.SHELL) * np.clip(edge * 1.5, 0, 1) * 0.25
    alb = alb * (1 - dust)[:, None] + srgb_to_lin(hex_rgb("#6A6A66")) * dust[:, None]
    # stitches: thread a step lighter, in 3 mm dashes
    dash = (np.sin((P[:, 0] + P[:, 1] * 1.13 + P[:, 2] * 0.87) * 2 * math.pi / 3.0) > -0.2)
    st = seams * dash
    glove_t = (cls == D.LEATHER) | (cls == D.STRETCH) | (cls == D.RUBBER)
    thread = np.where(glove_t[:, None], srgb_to_lin(hex_rgb(GLOVE_THREAD)), srgb_to_lin(hex_rgb("#55585D")))
    alb = alb * (1 - 0.6 * st)[:, None] + thread * (0.6 * st)[:, None]
    sm = sm - 0.10 * st * glove_t          # round 3: matte thread on the glove, so the seams read by roughness
    # keep every non-metal inside the art bible's luma 40 to 235 (sRGB)
    srgb = lin_to_srgb(alb)
    L = 255 * (0.2126 * srgb[:, 0] + 0.7152 * srgb[:, 1] + 0.0722 * srgb[:, 2])
    lift = np.clip(40.0 / np.maximum(L, 1e-3), 1.0, 10.0)
    srgb = np.clip(srgb * lift[:, None], 0, 1)
    sm = np.clip(sm, 0.04, 0.6)
    # detail height (mm) in texture space
    h = np.zeros(len(P))
    for c, (kind, amp) in GRAIN.items():
        m = cls == c
        if not m.any():
            continue
        Q = P[m]
        if kind == "grain":
            h[m] = amp * (fbm(Q, 0.55, 31) - 0.5) * 2
        elif kind == "knit":
            h[m] = amp * (np.sin(Q[:, 0] * 2 * math.pi / 0.9) * np.sin(Q[:, 1] * 2 * math.pi / 0.9))
        elif kind == "twill":
            h[m] = amp * np.sin((Q[:, 1] + Q[:, 0] * 0.8 + Q[:, 2] * 0.6) * 2 * math.pi / 1.1)
        elif kind == "rib":
            a = np.arctan2(Q[:, 2] - 1.0, Q[:, 0])
            h[m] = amp * np.sin(a * 92.0)          # 92 ribs round a 230 mm cuff: 2.5 mm pitch
    h += 0.12 * st
    H = np.zeros((PX, PX))
    H[idx] = h
    texel_mm = texel_size_mm(ids, pos)
    gy, gx = np.gradient(H)
    ok = used & np.roll(used, 1, 0) & np.roll(used, -1, 0) & np.roll(used, 1, 1) & np.roll(used, -1, 1)
    gx[~ok] = 0
    gy[~ok] = 0
    dn = np.stack([-gx / texel_mm, -gy / texel_mm, np.ones_like(gx)], -1)
    dn /= np.linalg.norm(dn, axis=2, keepdims=True)
    nb = maps["normal"][..., :3] * 2 - 1
    nb[~used] = (0, 0, 1)
    n = np.stack([nb[..., 0] + dn[..., 0], nb[..., 1] + dn[..., 1], nb[..., 2] * dn[..., 2]], -1)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    # round 2: no texel normal below z 0.3 (saturated rainbow edges on the rib and seam islands)
    low = n[..., 2] < 0.3
    xy = np.linalg.norm(n[..., :2], axis=2)
    k = np.sqrt(1 - 0.3 ** 2) / np.maximum(xy, 1e-9)
    n[low, 0] *= k[low]
    n[low, 1] *= k[low]
    n[low, 2] = 0.3
    rep_low = int(low.sum())
    # images
    bc = np.zeros((PX, PX, 3))
    bc[idx] = srgb
    ms = np.zeros((PX, PX))
    ms[idx] = sm
    aom = np.ones((PX, PX))
    aom[idx] = ao
    bc = bleed(bc, used)
    ms = bleed(ms, used)
    aom = bleed(aom, used)
    nmap = n * 0.5 + 0.5
    nmap = bleed(nmap, used)
    out = {}
    out["BC"] = _save_rgb(bc, os.path.join(out_dir, f"T_{name}_BC.png"), srgb=True)
    out["N"] = _save_rgb(nmap, os.path.join(out_dir, f"T_{name}_N.png"), srgb=False)
    msi = np.zeros((PX, PX, 4))
    msi[..., 3] = ms
    out["MS"] = _save_rgba(msi, os.path.join(out_dir, f"T_{name}_MS.png"))
    out["AO"] = _save_rgb(np.repeat(aom[..., None], 3, 2), os.path.join(out_dir, f"T_{name}_AO.png"), srgb=False)
    stats = {}
    for c in range(5):
        m = cls == c
        if m.any():
            s = srgb[m].mean(0)
            stats[D.CLASS_NAMES[c]] = {"share_pct": round(100 * m.mean(), 1), "albedo_mean_srgb": "#%02X%02X%02X" % tuple(
                int(round(v * 255)) for v in s), "luma_mean": round(luma8(s), 1),
                "luma_min": round(float((255 * (srgb[m] @ np.array([0.2126, 0.7152, 0.0722]))).min()), 1),
                "smoothness_mean": round(float(sm[m].mean()), 3), "metallic": 0.0}
    stats["normal_texels_clamped_to_z_0p3"] = rep_low
    gm = (cls == D.LEATHER) | (cls == D.STRETCH) | (cls == D.RUBBER)
    if gm.any():
        gs = srgb[gm]
        lum = 255 * (gs @ np.array([0.2126, 0.7152, 0.0722]))
        stats["glove_area"] = {"albedo_mean_srgb": "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in gs.mean(0)),
                               "luma_mean": round(float(lum.mean()), 1), "luma_p5": round(float(np.percentile(lum, 5)), 1),
                               "luma_p95": round(float(np.percentile(lum, 95)), 1)}
    log("  composed: " + ", ".join(f"{k} {v['share_pct']}%" for k, v in stats.items() if isinstance(v, dict) and "share_pct" in v))
    return out, stats, nmap


def texel_size_mm(ids, pos):
    """Median mm per texel along u inside the islands."""
    used = ids >= 0
    ok = used & np.roll(used, -1, 1)
    d = np.linalg.norm(np.roll(pos, -1, 1) - pos, axis=2)[ok]
    return float(np.median(d))


def _img(name, px, alpha=False):
    im = bpy.data.images.get(name)
    if im:
        bpy.data.images.remove(im)
    return bpy.data.images.new(name, px, px, alpha=alpha, float_buffer=False)


def _save_rgb(a, path, srgb):
    px = a.shape[0]
    im = _img(os.path.basename(path), px)
    im.colorspace_settings.name = "sRGB" if srgb else "Non-Color"
    rgba = np.concatenate([a, np.ones(a.shape[:2] + (1,))], 2)
    im.pixels.foreach_set(np.ascontiguousarray(rgba, dtype=np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return path


def _save_rgba(a, path):
    px = a.shape[0]
    im = _img(os.path.basename(path), px, alpha=True)
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "STRAIGHT"
    im.pixels.foreach_set(np.ascontiguousarray(a, dtype=np.float32).ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    return path


def material(name, tex_dir, tex_name):
    """Review material: the texture set on a Principled BSDF (roughness = 1 - smoothness from MS alpha)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])

    def tex(kind, cs):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(tex_dir, f"T_{tex_name}_{kind}.png"), check_existing=True)
        t.image.colorspace_settings.name = cs
        return t

    bc = tex("BC", "sRGB")
    nt.links.new(bc.outputs["Color"], b.inputs["Base Color"])
    ms = tex("MS", "Non-Color")
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(ms.outputs["Alpha"], inv.inputs[1])
    nt.links.new(inv.outputs[0], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 0.0
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.space = "TANGENT"
    nm.uv_map = "UVMap"
    n = tex("N", "Non-Color")
    nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Sheen Weight"].default_value = 0.15
    b.inputs["Sheen Roughness"].default_value = 0.4
    return m
