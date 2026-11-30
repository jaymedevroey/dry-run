"""Side-by-side sheets of a review round against the concept image (system Python with Pillow, after build.py).

    python Art/Blender/Batch21_L1_QuayCanal/compare.py <round number> [concept_01.png]
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
REF = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "docs", "reference", "tutorial-surroundings", "concept_01.png")
RD = os.path.join(REPO, "Builds", "art-review", "Batch21_L1_QuayCanal", f"round{sys.argv[1]}")

# concept-image regions (px of the 2688 x 1520 image) for the zone and for each eye view
CROPS = {"zone": (0, 900, 2688, 620), "bend": (900, 1050, 1400, 470), "west": (0, 850, 1100, 670)}
PAIRS = [("concept_day", "zone"), ("concept_night", "zone"), ("quay_east_day", "bend"), ("bend_down_day", "bend"),
         ("bend_down_night", "bend"), ("shelter_bend_day", "west"), ("post_detail_day", "west")]


def sheet(left, right, title, path, h=620):
    a = left.resize((int(left.width * h / left.height), h))
    b = right.resize((int(right.width * h / right.height), h))
    im = Image.new("RGB", (a.width + b.width + 10, h + 28), (20, 20, 20))
    im.paste(a, (0, 28))
    im.paste(b, (a.width + 10, 28))
    ImageDraw.Draw(im).text((6, 8), title, fill=(230, 230, 230))
    im.save(path, quality=90)


def stack(top, bottom, title, path, w=1400):
    a = top.resize((w, int(top.height * w / top.width)))
    b = bottom.resize((w, int(bottom.height * w / bottom.width)))
    im = Image.new("RGB", (w, a.height + b.height + 34), (20, 20, 20))
    im.paste(a, (0, 24))
    im.paste(b, (0, a.height + 34))
    ImageDraw.Draw(im).text((6, 6), title, fill=(230, 230, 230))
    im.save(path, quality=90)


def main():
    ref = Image.open(REF).convert("RGB")
    for view, crop in PAIRS:
        p = os.path.join(RD, view + ".png")
        if not os.path.exists(p):
            continue
        r = Image.open(p).convert("RGB")
        x, y, w, h = CROPS[crop]
        refc = ref.crop((x, y, x + w, y + h))
        if view.startswith("concept"):
            k = r.width / ref.width
            rc = r.crop((int(x * k), int(y * k), int((x + w) * k), int((y + h) * k)))
            sheet(ref.resize(r.size), r, f"{view}: concept image (left) | render (right), full frame",
                  os.path.join(RD, f"sbs_{view}_full.jpg"), h=r.height)
            stack(refc, rc, f"{view}: concept crop {crop} (top) | render, same crop (bottom)",
                  os.path.join(RD, f"sbs_{view}_zone.jpg"))
        else:
            sheet(refc, r, f"{view}: concept crop {crop} (left) | eye view 1.65 m (right)",
                  os.path.join(RD, f"sbs_{view}.jpg"), h=560)
        print("sheet", view)


main()