"""Side by side or grid of images, as a JPEG (review only).

    blender --background --factory-startup --python sbs.py -- <out.jpg> <height> <cols|0> <img> [<img> ...]
Every image is scaled to <height>; 6 px white gaps; the result is scaled down to at most 1600 px wide.
"""

import sys

import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
out, H, cols, paths = a[0], int(a[1]), int(a[2]), a[3:]
cols = cols or len(paths)
tiles = []
for p in paths:
    im = bpy.data.images.load(p, check_existing=False)
    w = max(1, round(im.size[0] * H / im.size[1]))
    im.scale(w, H)
    px = np.empty(w * H * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    tiles.append(px.reshape(H, w, 4))
    bpy.data.images.remove(im)
rows = (len(tiles) + cols - 1) // cols
colw = [max(t.shape[1] for t in tiles[c::cols]) for c in range(cols)]
W = sum(colw) + 6 * (cols - 1)
HH = rows * H + 6 * (rows - 1)
canvas = np.ones((HH, W, 4), dtype=np.float32)
for i, t in enumerate(tiles):
    c, r = i % cols, i // cols
    x = sum(colw[:c]) + 6 * c
    y = HH - (r + 1) * H - 6 * r                 # Blender rows run bottom up
    canvas[y:y + H, x:x + t.shape[1]] = t
img = bpy.data.images.new("sbs", W, HH, alpha=False)
img.pixels.foreach_set(canvas.ravel())
if W > 1600:
    img.scale(1600, round(HH * 1600 / W))
img.filepath_raw = out
img.file_format = "JPEG"
bpy.context.scene.render.image_settings.quality = 88
img.save()
print("SBS", out, img.size[0], img.size[1])
