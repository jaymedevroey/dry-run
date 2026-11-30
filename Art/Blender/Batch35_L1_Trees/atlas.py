"""Leaf and twig atlases of batch 35, modelled and rendered here (nothing downloaded).

Each atlas is 2048 x 2048, a 4 x 4 grid of 512 px tiles. A tile is one spray seen flat: a twig enters at the bottom
centre of the tile and carries its leaves (or, on the twig tiles, its fine side twigs) upward. The render is albedo
only: every leaf is an emitter of its own colour under the Standard view transform, no light, no shading baked in
(normal-neutral: the cards take their shading from their mesh normals). Transparent pixels get the colour of the
nearest leaf (dilation) so mipmaps of the alpha-cut cards do not fringe.

Tile index i = row * 4 + col, row 0 at the top of the image. Card UVs: see tile_uv().
"""

import math
import random

import bpy
import bmesh
import numpy as np
from mathutils import Vector

GRID = 4
TILE = 2.0              # tile size in render units (one tile = [-1, 1]^2 around its centre)
RES = 2048


def srgb_lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def tile_uv(i, s, t):
    """UV of local tile coordinates s, t in [0, 1] (s left to right, t bottom to top) of tile i."""
    row, col = divmod(i, GRID)
    return ((col + s) / GRID, (GRID - 1 - row + t) / GRID)


def tile_centre(i):
    row, col = divmod(i, GRID)
    return Vector(((col + 0.5) * TILE, (GRID - row - 0.5) * TILE))


def outline(kind, rng, n=28):
    """Leaf outline, petiole at 0, tip at +y, length 1."""
    pts = []
    if kind in ("ovate", "privet", "birch", "laurel"):
        w = {"ovate": 0.30, "privet": 0.26, "birch": 0.36, "laurel": 0.24}[kind]
        p = {"ovate": 0.85, "privet": 0.9, "birch": 0.55, "laurel": 0.95}[kind]
        right = []
        for k in range(1, n):
            t = k / n
            hw = w * math.sin(math.pi * t ** p) ** 0.85
            if kind == "birch":
                hw *= 1.0 + 0.10 * (k % 2)
            right.append((hw, t))
        pts = [(0.0, 0.0)] + right + [(0.0, 1.0)] + [(-x, y) for x, y in reversed(right)]
    elif kind == "oak":
        lobes = rng.choice((4, 5))
        right = []
        for k in range(1, 3 * n):
            t = k / (3 * n)
            env = math.sin(math.pi * min(1.0, t ** 1.25)) ** 0.8
            lobe = abs(math.sin(math.pi * lobes * t + 0.3)) ** 0.55
            hw = 0.36 * env * (0.42 + 0.58 * lobe)
            right.append((hw, t))
        pts = [(0.0, 0.0)] + right + [(0.0, 1.0)] + [(-x, y) for x, y in reversed(right)]
    elif kind in ("ivy", "maple"):
        lob = (0.0, 1.2, -1.2, 2.3, -2.3) if kind == "maple" else (0.0, 1.0, -1.0, 1.95, -1.95)
        sharp = 9.0 if kind == "maple" else 7.0
        c = Vector((0.0, 0.42))
        m = 4 * n
        for k in range(m):
            a = -math.pi + 2 * math.pi * (k + 0.5) / m
            bump = max(math.exp(-sharp * (a - l) ** 2) * (1.0 if l == 0 else 0.85) for l in lob)
            r = (0.30 + 0.30 * bump) if kind == "maple" else (0.36 + 0.24 * bump)
            if abs(abs(a) - math.pi) < 0.35:
                r *= 0.55 + 0.45 * abs(abs(a) - math.pi) / 0.35
            pts.append((c.x + r * math.sin(a), c.y + r * math.cos(a)))
    return pts


class Canvas:
    """Coloured triangles in one bmesh with a colour attribute, rendered by an emission material."""

    def __init__(self):
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.float_color.new("Col")
        self.z = 0.0

    def tri(self, a, b, c, ca, cb, cc, z):
        vs = [self.bm.verts.new((p[0], p[1], z)) for p in (a, b, c)]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return
        for loop, col in zip(f.loops, (ca, cb, cc)):
            loop[self.col] = (col[0], col[1], col[2], 1.0)

    def quad(self, a, b, c, d, col, z):
        self.tri(a, b, c, col, col, col, z)
        self.tri(a, c, d, col, col, col, z)

    def strip(self, path, w0, w1, colour):
        """A tapering ribbon along a 2D polyline (stems, twigs)."""
        n = len(path)
        if n < 2:
            return
        left, right = [], []
        for k, p in enumerate(path):
            a = Vector(path[max(k - 1, 0)])
            b = Vector(path[min(k + 1, n - 1)])
            d = (b - a)
            if d.length < 1e-9:
                d = Vector((0, 1))
            d.normalize()
            nrm = Vector((-d.y, d.x))
            w = (w0 + (w1 - w0) * k / (n - 1)) * 0.5
            left.append(Vector(p) + nrm * w)
            right.append(Vector(p) - nrm * w)
        self.z += 0.0004
        for k in range(n - 1):
            self.quad(tuple(left[k]), tuple(right[k]), tuple(right[k + 1]), tuple(left[k + 1]), colour, self.z)

def shade(c, k):
    return tuple(min(1.0, x * k) for x in c)


def leaf(cv, kind, base, angle, length, width_k, colour, rng, rib=True, edge="#5A3A24"):
    """One leaf at base (2D), pointing at `angle` (radians from +y), foreshortened across by width_k. Fanned from its
    centre so the vertex colours run from the leaf centre to a drier margin and tip."""
    pts = outline(kind, rng)
    ca, sa = math.cos(angle), math.sin(angle)
    ec = srgb_lin(edge)
    out = []
    for x, y in pts:
        x *= width_k
        out.append((base[0] + (x * ca + y * sa) * length, base[1] + (-x * sa + y * ca) * length))
    cx = sum(p[0] for p in out) / len(out)
    cy = sum(p[1] for p in out) / len(out)
    cc = shade(colour, 1.06)
    cols = []
    for x, y in pts:
        dry = 0.22 * rng.random() + (0.22 if y > 0.8 else 0.0)
        cols.append(shade(tuple(colour[i] * (1 - dry) + ec[i] * dry for i in range(3)), 0.92))
    cv.z += 0.0004
    m = len(out)
    for k in range(m):
        cv.tri((cx, cy), out[k], out[(k + 1) % m], cc, cols[k], cols[(k + 1) % m], cv.z)
    if rib:
        tip = (base[0] + sa * length * 0.85, base[1] + ca * length * 0.85)
        cv.strip([base, tip], 0.012 * length / 0.3, 0.004, shade(colour, 0.78))


def jitter_colour(rng, palette):
    return shade(srgb_lin(rng.choice(palette)), 0.88 + 0.24 * rng.random())


def bezier(p0, p1, p2, n=10):
    out = []
    for k in range(n + 1):
        t = k / n
        out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return out


STEM = "#43392F"


def spray(cv, origin, spec, rng):
    """A leafy spray: a twig from the tile bottom with side twigs, leaves on short petioles, alternate."""
    o = Vector(origin)
    kind = spec["leaf"]
    pal = spec["palette"]
    n_leaves = spec["n"]
    L = spec.get("size", 0.30)
    bend = rng.uniform(-0.35, 0.35)
    top = o + Vector((bend, 0.62 + rng.uniform(-0.08, 0.05)))
    main = bezier(tuple(o + Vector((0, -0.97))), tuple(o + Vector((-bend * 0.6, 0.0))), tuple(top), 14)
    stems = [main]
    for k in range(spec.get("sides", 2)):
        t = 0.30 + 0.45 * rng.random()
        i = int(t * (len(main) - 1))
        p = Vector(main[i])
        side = 1 if k % 2 == 0 else -1
        end = p + Vector((side * rng.uniform(0.40, 0.62), rng.uniform(0.30, 0.55)))
        stems.append(bezier(tuple(p), tuple(p + Vector((side * 0.25, 0.30))), tuple(end), 8))
    for k, s in enumerate(stems):
        cv.strip(s, 0.030 if k == 0 else 0.020, 0.008, srgb_lin(STEM))
    spots = []
    for k, s in enumerate(stems):
        m = len(s)
        start = 0.35 if k == 0 else 0.2
        share = 0.45 if k == 0 else 0.55 / max(1, len(stems) - 1)
        if len(stems) == 1:
            share = 1.0
        cnt = max(1, int(round(n_leaves * share)))
        for j in range(cnt):
            t = start + (1 - start) * (j + rng.random() * 0.5) / cnt
            idx = min(m - 2, int(t * (m - 1)))
            p = Vector(s[idx])
            d = Vector(s[idx + 1]) - p
            ang = math.atan2(d.x, d.y)
            side = 1 if j % 2 == 0 else -1
            spots.append((p, ang + side * rng.uniform(0.45, 1.05)))
        d = Vector(s[-1]) - Vector(s[-2])
        spots.append((Vector(s[-1]), math.atan2(d.x, d.y) + rng.uniform(-0.2, 0.2)))
    rng.shuffle(spots)
    for p, ang in spots[:max(n_leaves, 2)]:
        pet = 0.04 + 0.03 * rng.random()
        b = p + Vector((math.sin(ang), math.cos(ang))) * pet
        cv.strip([tuple(p), tuple(b)], 0.010, 0.006, srgb_lin(STEM))
        leaf(cv, kind, tuple(b), ang, L * rng.uniform(0.75, 1.2), rng.uniform(0.45, 1.0),
             jitter_colour(rng, pal), rng, edge=spec.get("edge", "#5A3A24"))


def twig_spray(cv, origin, spec, rng):
    """Bare twigs: a recursive 2D branching from the tile bottom, lighter towards the tips."""
    o = Vector(origin)
    col = srgb_lin(spec.get("colour", "#3F3832"))
    tipc = srgb_lin(spec.get("tip", "#5C5247"))

    def branch(p, ang, length, w, depth):
        n = 6
        pts = [tuple(p)]
        a = ang
        q = Vector(p)
        for k in range(n):
            a += rng.uniform(-0.18, 0.18)
            q = q + Vector((math.sin(a), math.cos(a))) * (length / n)
            pts.append(tuple(q))
        c = col if depth < 2 else tuple(col[i] * 0.5 + tipc[i] * 0.5 for i in range(3))
        cv.strip(pts, w, max(0.007, w * 0.45), c)
        if depth >= spec.get("depth", 3):
            return
        kids = max(2, spec.get("kids", 4) - depth)
        for k in range(kids):
            t = 0.25 + 0.7 * (k + rng.random() * 0.6) / kids
            i = min(n - 1, int(t * n))
            side = 1 if (k + depth) % 2 == 0 else -1
            branch(Vector(pts[i]), a + side * rng.uniform(0.35, 0.75), length * rng.uniform(0.38, 0.6),
                   w * 0.6, depth + 1)

    branch(o + Vector((0, -0.97)), rng.uniform(-0.12, 0.12), 1.6, spec.get("w", 0.040), 0)


PAL = {
    "rust": ["#8F5A30", "#9A6638", "#7E4E2C", "#A56E3A", "#8A5530"],
    "ochre": ["#A88A48", "#B4954E", "#9A7C40", "#C2A258", "#A08040"],
    "olive": ["#6E6C40", "#7A7646", "#646638", "#848048", "#72683E"],
    "dry": ["#7A6040", "#86684A", "#927450"],
    "yellow": ["#BCA04C", "#C8AC56", "#AE9244", "#D0B464"],
    "ivy": ["#3E4A2C", "#485432", "#36422A", "#525E38", "#424E30"],
    "hedge": ["#4E5C32", "#586738", "#46522C", "#606E3C", "#4C5732"],
    "laurel": ["#384A2E", "#405232", "#32422A"],
    "shrub": ["#58643C", "#626C3E", "#4E5A36", "#6E7242"],
}


def mix(*names):
    out = []
    for n in names:
        out += PAL[n]
    return out


TWIG_COL = dict(colour="#665D54", tip="#8A8076")

# Autumn atlas: rows 0 to 2 leaf sprays (full, and sparse ones at 3 and 7), row 3 bare twig sprays.
AUTUMN = [
    dict(t="spray", leaf="oak", palette=mix("olive", "ochre", "dry"), n=22, size=0.33, sides=3),
    dict(t="spray", leaf="oak", palette=mix("ochre", "dry", "rust"), n=20, size=0.33, sides=3),
    dict(t="spray", leaf="oak", palette=mix("olive", "olive", "ochre"), n=22, size=0.33, sides=3),
    dict(t="spray", leaf="oak", palette=mix("ochre", "dry", "olive"), n=6, size=0.33, sides=1),
    dict(t="spray", leaf="ovate", palette=mix("rust", "ochre", "dry"), n=20, size=0.35, sides=3),
    dict(t="spray", leaf="ovate", palette=mix("ochre", "ochre", "yellow"), n=20, size=0.35, sides=3),
    dict(t="spray", leaf="ovate", palette=mix("olive", "ochre", "yellow"), n=20, size=0.35, sides=3),
    dict(t="spray", leaf="ovate", palette=mix("ochre", "rust", "dry"), n=7, size=0.35, sides=1),
    dict(t="spray", leaf="birch", palette=mix("yellow", "ochre"), n=26, size=0.23, sides=4),
    dict(t="spray", leaf="maple", palette=mix("rust", "ochre"), n=13, size=0.38, sides=3),
    dict(t="spray", leaf="ovate", palette=mix("olive", "rust", "ochre", "yellow"), n=24, size=0.31, sides=4),
    dict(t="spray", leaf="ovate", palette=mix("ochre", "dry", "olive"), n=26, size=0.31, sides=4),
    dict(t="twig", depth=3, kids=5, w=0.034, **TWIG_COL),
    dict(t="twig", depth=3, kids=4, w=0.032, **TWIG_COL),
    dict(t="twig", depth=3, kids=5, w=0.034, colour="#6E6457", tip="#908676"),
    dict(t="twig", depth=2, kids=5, w=0.030, **TWIG_COL),
]
AUTUMN_TILES = {
    "oak": [0, 1, 2], "oak_sparse": [3], "rust": [4, 9], "ochre": [5, 11], "olive": [6, 2], "yellow": [8, 5],
    "maple": [9], "mixed": [10, 6], "sparse": [3, 7], "twig": [12, 13, 14, 15],
}

# Green atlas: ivy, hedge, shrub and evergreen sprays.
GREEN = [
    dict(t="spray", leaf="ivy", palette=PAL["ivy"], n=16, size=0.34, edge="#2E3622", sides=3),
    dict(t="spray", leaf="ivy", palette=PAL["ivy"], n=18, size=0.30, edge="#2E3622", sides=4),
    dict(t="spray", leaf="ivy", palette=mix("ivy", "ivy", "rust"), n=15, size=0.32, edge="#3A2A1E", sides=3),
    dict(t="spray", leaf="ivy", palette=PAL["ivy"], n=6, size=0.36, edge="#2E3622", sides=1),
    dict(t="spray", leaf="privet", palette=PAL["hedge"], n=44, size=0.21, sides=5, edge="#3A4424"),
    dict(t="spray", leaf="privet", palette=PAL["hedge"], n=40, size=0.20, sides=5, edge="#3A4424"),
    dict(t="spray", leaf="privet", palette=mix("hedge", "ochre"), n=38, size=0.21, sides=5, edge="#4A4426"),
    dict(t="spray", leaf="privet", palette=mix("hedge", "olive"), n=44, size=0.19, sides=5, edge="#3A4424"),
    dict(t="spray", leaf="ovate", palette=PAL["shrub"], n=20, size=0.32, edge="#3E4628", sides=3),
    dict(t="spray", leaf="ovate", palette=mix("shrub", "yellow"), n=20, size=0.32, edge="#4E4A2A", sides=3),
    dict(t="spray", leaf="laurel", palette=PAL["laurel"], n=16, size=0.40, edge="#2A3622", sides=3),
    dict(t="spray", leaf="ovate", palette=mix("shrub", "ochre", "rust"), n=20, size=0.30, edge="#4A3A24", sides=3),
    dict(t="spray", leaf="ivy", palette=PAL["ivy"], n=10, size=0.30, edge="#2E3622", sides=0),
    dict(t="spray", leaf="ivy", palette=mix("ivy", "olive"), n=10, size=0.30, edge="#2E3622", sides=0),
    dict(t="spray", leaf="ivy", palette=PAL["ivy"], n=22, size=0.30, edge="#2E3622", sides=5),
    dict(t="spray", leaf="ivy", palette=mix("ivy", "hedge"), n=22, size=0.30, edge="#2E3622", sides=5),
]
GREEN_TILES = {
    "ivy": [0, 1, 14, 15], "ivy_rust": [2], "ivy_sparse": [3, 12, 13], "hedge": [4, 5, 6, 7], "shrub": [8, 9, 11],
    "laurel": [10], "ivy_trail": [12, 13],
}


def build_canvas(tiles, seed):
    cv = Canvas()
    for i, spec in enumerate(tiles):
        rng = random.Random(seed * 100 + i)
        c = tile_centre(i)
        cv.tile_index = i
        start = len(cv.bm.verts)
        if spec["t"] == "spray":
            spray(cv, (c.x, c.y), spec, rng)
        else:
            twig_spray(cv, (c.x, c.y), spec, rng)
        cv.bm.verts.ensure_lookup_table()
        # keep the tile's drawing inside its tile: scale about the stem entry so the twig still starts at the bottom
        vs = cv.bm.verts[start:]
        if not vs:
            continue
        x0 = min(v.co.x for v in vs) - c.x
        x1 = max(v.co.x for v in vs) - c.x
        y1 = max(v.co.y for v in vs) - c.y
        k = min(1.0, 0.96 / max(abs(x0), abs(x1), 1e-6), (0.96 + 0.97) / max(y1 + 0.97, 1e-6))
        for v in vs:
            v.co.x = c.x + (v.co.x - c.x) * k
            v.co.y = c.y - 0.97 + (v.co.y - (c.y - 0.97)) * k
    return cv


def render_atlas(tiles, path, seed, samples=16):
    scene = bpy.data.scenes.new("Atlas_" + str(seed))
    cv = build_canvas(tiles, seed)
    me = bpy.data.meshes.new("atlas_canvas")
    cv.bm.to_mesh(me)
    ob = bpy.data.objects.new("atlas_canvas", me)
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("AtlasEmit")
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    nt.links.new(at.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    me.materials.append(mat)
    cam = bpy.data.objects.new("atlas_cam", bpy.data.cameras.new("atlas_cam"))
    scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = GRID * TILE
    cam.location = (GRID * TILE / 2, GRID * TILE / 2, 5.0)
    cam.rotation_euler = (0, 0, 0)
    scene.camera = cam
    scene.world = bpy.data.worlds.new("atlas_world")
    scene.render.engine = "CYCLES"
    scene.cycles.device = bpy.context.scene.cycles.device
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.max_bounces = 0
    scene.cycles.filter_width = 1.0
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = RES
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=scene.name)
    dilate(path)
    return path


def dilate(path, passes=24):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    alpha = a[:, :, 3].copy()
    known = alpha > 0.35
    rgb = a[:, :, :3].copy()
    for _ in range(passes):
        acc = np.zeros_like(rgb)
        cnt = np.zeros((h, w), dtype=np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            k = np.roll(np.roll(known, dy, 0), dx, 1)
            c = np.roll(np.roll(rgb, dy, 0), dx, 1)
            acc += c * k[:, :, None]
            cnt += k
        fill = (~known) & (cnt > 0)
        rgb[fill] = acc[fill] / cnt[fill][:, None]
        known = known | fill
    if (~known).any():
        rgb[~known] = rgb[known].mean(axis=0)
    solid = alpha > 0.35
    a[:, :, :3] = np.where(solid[:, :, None], a[:, :, :3], rgb)
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)