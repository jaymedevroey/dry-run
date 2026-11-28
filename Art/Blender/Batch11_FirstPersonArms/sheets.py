"""Batch11 review sheets (Python with Pillow, run after the review stage):

    py Art/Blender/Batch11_FirstPersonArms/sheets.py [round] [held_captures_dir]

compare_<tool>_rest.png: the game's no-hands capture (HeldGearCapture, day showroom), this round's frame without hands,
with hands at the game's rest and with hands at the proposed rest. compare_<tool>_work.png: the game's no-hands capture
in use (use050), this round's work frame without and with hands (night). contact_sheet.png: every first-person frame of
the round. A JPG copy (quality 90, 1920 px) of every PNG in the round folder.
"""

import glob
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RND = int(sys.argv[1]) if len(sys.argv) > 1 else 1
OUT = os.path.join(REPO, "Builds", "art-review", "Batch11_FirstPersonArms", f"round{RND}")
HELD = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(REPO), "m6-ui", "Builds", "Snapshots", "held")
TOOLS = {"LockPick": ("LockPick", "backdoor"), "Crowbar": ("Crowbar", "backdoor"), "Drill": ("Drill", "safe"),
         "Cutter": ("GlassCutter", "window")}
W = 900


def tile(path, label):
    if path and os.path.exists(path):
        im = Image.open(path).convert("RGB")
        im = im.resize((W, int(W * im.height / im.width)))
    else:
        im = Image.new("RGB", (W, W * 9 // 16), (30, 30, 30))
        label += " (missing)"
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 7 * len(label), 18], fill=(0, 0, 0))
    d.text((4, 3), label, fill=(255, 220, 0))
    return im


def row(tiles, path):
    h = max(t.height for t in tiles)
    sheet = Image.new("RGB", (W * len(tiles), h), (20, 20, 20))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i * W, 0))
    sheet.save(path)
    print(path)


def main():
    for key, (game, place) in TOOLS.items():
        f = lambda n: os.path.join(OUT, n)
        row([tile(os.path.join(HELD, f"day-showroom-{game}-rest.png"), f"game capture, no hands ({game} rest, day)"),
             tile(f(f"fp_{key}_Rest_day_nohands.png"), "round frame, no hands (game rest)"),
             tile(f(f"fp_{key}_Rest_day.png"), "with arms, game rest"),
             tile(f(f"fp_{key}_RestProposed_day.png"), "with arms, proposed rest")], f(f"compare_{key}_rest.png"))
        row([tile(os.path.join(HELD, f"night-{place}-{game}-use050.png"), f"game capture, no hands ({game} use 50%)"),
             tile(f(f"fp_{key}_Work_night_nohands.png"), "round frame, no hands (work)"),
             tile(f(f"fp_{key}_Work_night.png"), "with arms, work (night)"),
             tile(f(f"fp_{key}_Work_day.png"), "with arms, work (day)")], f(f"compare_{key}_work.png"))
    fps = sorted(p for p in glob.glob(os.path.join(OUT, "fp_*.png")) if "nohands" not in p)
    cols = 4
    tw = 450
    th = tw * 9 // 16
    sheet = Image.new("RGB", (cols * tw, ((len(fps) + cols - 1) // cols) * th), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(fps):
        im = Image.open(p).convert("RGB").resize((tw, th))
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(im, (x, y))
        n = os.path.basename(p)[3:-4]
        d.rectangle([x, y, x + 7 * len(n) + 6, y + 15], fill=(0, 0, 0))
        d.text((x + 3, y + 2), n, fill=(255, 220, 0))
    sheet.save(os.path.join(OUT, "contact_sheet.png"))
    for p in glob.glob(os.path.join(OUT, "*.png")):
        im = Image.open(p).convert("RGB")
        if im.width > 1920:
            im = im.resize((1920, int(1920 * im.height / im.width)))
        im.save(p[:-4] + ".jpg", quality=90)


if __name__ == "__main__":
    main()
