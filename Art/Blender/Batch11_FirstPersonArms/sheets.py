"""Batch11 review sheets (Python with Pillow, run after the review stage):

    py Art/Blender/Batch11_FirstPersonArms/sheets.py [round] [held_captures_dir]

compare_<tool>_<rest|work>.png: the game's no-hands capture (HeldGearCapture), this round's frame without hands and
with hands (day and night). r<a>_r<b>_<action>.png (round 2 on): the previous round's frame beside this round's, day.
crop_<action>_<key>_<side>.png: each holding hand at 2x (boxes from poses.json). contact_sheet.png: every first-person
frame. drill_handle_before_after.png: the refitted batch 08 drill handle. A JPG copy (quality 90, 1920 px) of every PNG.
"""

import glob
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RND = int(sys.argv[1]) if len(sys.argv) > 1 else 1
OUT = os.path.join(REPO, "Builds", "art-review", "Batch11_FirstPersonArms", f"round{RND}")
PREV = os.path.join(REPO, "Builds", "art-review", "Batch11_FirstPersonArms", f"round{RND - 1}")
HELD = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(REPO), "m6-ui", "Builds", "Snapshots", "held")
TOOLS = {"LockPick": ("LockPick", "backdoor"), "Crowbar": ("Crowbar", "backdoor"), "Drill": ("Drill", "safe"),
         "Cutter": ("GlassCutter", "window")}
PREV_NAME = {"Empty_Rest": "Empty", "LockPick_Rest": "LockPick_RestProposed", "Crowbar_Rest": "Crowbar_RestProposed",
             "Drill_Rest": "Drill_RestProposed", "Cutter_Rest": "Cutter_RestProposed"}
W = 900


def tile(path, label, w=W):
    if path and os.path.exists(path):
        im = Image.open(path).convert("RGB")
        im = im.resize((w, int(w * im.height / im.width)))
    else:
        im = Image.new("RGB", (w, w * 9 // 16), (30, 30, 30))
        label += " (missing)"
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 7 * len(label), 18], fill=(0, 0, 0))
    d.text((4, 3), label, fill=(255, 220, 0))
    return im


def row(tiles, path):
    h = max(t.height for t in tiles)
    sheet = Image.new("RGB", (sum(t.width for t in tiles), h), (20, 20, 20))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0))
        x += t.width
    sheet.save(path)
    print(path)


def main():
    f = lambda n: os.path.join(OUT, n)
    for key, (game, place) in TOOLS.items():
        row([tile(os.path.join(HELD, f"day-showroom-{game}-rest.png"), f"game capture, no hands ({game} rest, day)"),
             tile(f(f"fp_{key}_Rest_day_nohands.png"), f"round {RND}, no hands (ruled rest)"),
             tile(f(f"fp_{key}_Rest_day.png"), f"round {RND}, with arms, day"),
             tile(f(f"fp_{key}_Rest_night.png"), f"round {RND}, with arms, night")], f(f"compare_{key}_rest.png"))
        row([tile(os.path.join(HELD, f"night-{place}-{game}-use050.png"), f"game capture, no hands ({game} use 50%)"),
             tile(f(f"fp_{key}_Work_night_nohands.png"), f"round {RND}, no hands (work)"),
             tile(f(f"fp_{key}_Work_night.png"), f"round {RND}, with arms, night"),
             tile(f(f"fp_{key}_Work_day.png"), f"round {RND}, with arms, day")], f(f"compare_{key}_work.png"))
    poses = json.load(open(f("poses.json")))
    if RND > 1:
        for act in poses["frames"]:
            if act.startswith("_"):
                continue
            prev = PREV_NAME.get(act, act) if RND == 2 else act
            row([tile(os.path.join(PREV, f"fp_{prev}_day.png"), f"round {RND - 1}: {prev} (day)"),
                 tile(f(f"fp_{act}_day.png"), f"round {RND}: {act} (day)"),
                 tile(f(f"outside_{act}.png"), f"round {RND}: {act} from outside", w=W)], f(f"r{RND - 1}_r{RND}_{act}.png"))
    for act, fr in poses["frames"].items():
        if act.startswith("_"):
            continue
        for side, (x0, y0, x1, y1) in fr.get("crops", {}).items():
            for key in ("day", "night"):
                src = f(f"fp_{act}_{key}.png")
                if not os.path.exists(src) or x1 - x0 < 8 or y1 - y0 < 8:
                    continue
                im = Image.open(src).convert("RGB").crop((int(x0), int(y0), int(x1), int(y1)))
                im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
                im.save(f(f"crop_{act}_{key}{side}.png"))
    b = [f(f"drill_handle_before_{v}.png") for v in ("34", "side", "end")]
    a = [f(f"drill_handle_after_{v}.png") for v in ("34", "side", "end")]
    if all(os.path.exists(p) for p in a):
        top = [tile(p, "before: " + os.path.basename(p)[13:-4], w=600) for p in b]
        bot = [tile(p, "after: " + os.path.basename(p)[13:-4], w=600) for p in a]
        sheet = Image.new("RGB", (1800, top[0].height + bot[0].height), (20, 20, 20))
        for i, t in enumerate(top):
            sheet.paste(t, (i * 600, 0))
        for i, t in enumerate(bot):
            sheet.paste(t, (i * 600, top[0].height))
        sheet.save(f("drill_handle_before_after.png"))
    fps = sorted(p for p in glob.glob(f("fp_*.png")) if "nohands" not in p)
    cols, tw = 4, 450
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
    sheet.save(f("contact_sheet.png"))
    for p in glob.glob(f("*.png")):
        im = Image.open(p).convert("RGB")
        if im.width > 1920:
            im = im.resize((1920, int(1920 * im.height / im.width)))
        im.save(p[:-4] + ".jpg", quality=90)


if __name__ == "__main__":
    main()
