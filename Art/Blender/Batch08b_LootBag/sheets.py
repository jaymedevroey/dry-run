"""Batch08b: 'round 1 | round 2' sheets per state (Pillow, run with a system Python after the build):

    python Art/Blender/Batch08b_LootBag/sheets.py 1 2

Left: the three-quarter view of round <a>, right: round <b>, the same view, labelled. PNG and JPG in round<b>.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ROOT = os.path.join(REPO, "Builds", "art-review", "Batch08b_LootBag")
NAMES = {"full": "SM_Gear_Bag_Full", "open": "SM_Gear_Bag_Open", "folded": "SM_Gear_Bag_Folded"}


def font(size):
    for f in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main(a, b, states=None):
    out = os.path.join(ROOT, f"round{b}")
    for st, name in NAMES.items():
        if states and st not in states:
            continue
        ims = [Image.open(os.path.join(ROOT, f"round{r}", f"{name}_34.png")).convert("RGB") for r in (a, b)]
        w, h = ims[0].size
        sheet = Image.new("RGB", (w * 2 + 20, h + 90), (24, 24, 24))
        d = ImageDraw.Draw(sheet)
        for k, (im, r) in enumerate(zip(ims, (a, b))):
            sheet.paste(im, (k * (w + 20), 90))
            d.text((k * (w + 20) + 20, 20), f"round {r}  {name}_34", fill=(235, 235, 235), font=font(44))
        p = os.path.join(out, f"round{a}_round{b}_{st}.png")
        sheet.save(p)
        sm = sheet.resize((1920, int(1920 * sheet.height / sheet.width)))
        sm.save(os.path.splitext(p)[0] + ".jpg", quality=90)
        print(p)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3].split(",") if len(sys.argv) > 3 else None)