"""Round 3 sheets (Pillow): python sheets3.py shapes <dir> <out.jpg> | grid <out.jpg> <cols> <w> <label=path>..."""
import glob
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont


def font(n=18):
    try:
        return ImageFont.truetype("arial.ttf", n)
    except OSError:
        return ImageFont.load_default()


def grid(items, cols, w, out, title=None):
    ims = []
    for label, p in items:
        im = Image.open(p).convert("RGB")
        h = int(im.height * w / im.width)
        ims.append((label, im.resize((w, h))))
    h = max(im.height for _, im in ims)
    rows = (len(ims) + cols - 1) // cols
    top = 40 if title else 0
    sheet = Image.new("RGB", (cols * w, rows * h + top), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    if title:
        d.text((10, 10), title, fill=(235, 235, 235), font=font(20))
    for i, (label, im) in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * h + top
        sheet.paste(im, (x, y))
        if label:
            tw = d.textlength(label, font=font())
            d.rectangle([x, y, x + tw + 10, y + 26], fill=(0, 0, 0))
            d.text((x + 5, y + 3), label, fill=(255, 220, 90), font=font())
    sheet.save(out, quality=88)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "shapes":
        d, out = sys.argv[2], sys.argv[3]
        rows = json.load(open(os.path.join(d, "shapes.json")))
        items = []
        for r in rows:
            for vn in ("thumb", "palm", "back"):
                p = os.path.join(d, f"shape_{r['i']}_{r['name']}_{vn}.png")
                items.append((f"{r['label']} - {vn}" + (f" ({r['meas']})" if r['meas'] and vn == 'thumb' else ""), p))
        grid(items, 3, 640, out, sys.argv[4] if len(sys.argv) > 4 else None)
    else:
        out, cols, w = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
        items = [tuple(a.split("=", 1)) if "=" in a else ("", a) for a in sys.argv[5:]]
        grid(items, cols, w, out)