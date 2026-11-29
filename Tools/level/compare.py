"""Lays the game's picture from the L1 comparison camera beside the concept image.

Usage:
  python Tools/level/compare.py [GAME] [--concept PATH] [--out DIR] [--points] [--panel-width 1344]

GAME defaults to Builds/Compare/game.png (written by CompareCamera.Capture); DIR defaults to the folder of GAME.
Writes to DIR:
  side_by_side.jpg  image left, game right, same size, a thin gutter, small labels
  blend_50.jpg      the two pictures at 50 per cent, full size
  difference.jpg    edges of the concept image in cyan and of the game picture in orange on black; where the two
                    agree the strokes turn white, where they part a volume is misplaced
  flicker.gif       image and game, one second each, at most 1344 px wide
  points.txt        with --points: the legend of the numbered points
With --points the named fit and check points of docs/level/L1_overlay.txt are drawn on both pictures (lime: fit,
magenta: check) in side_by_side.jpg, blend_50.jpg and flicker.gif. The point is where the image has it; a ring on the
game picture that does not sit on the same feature is the offset of that feature in the game.
Needs Pillow only.
"""
import argparse
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OVERLAY_TXT = os.path.join(ROOT, "docs", "level", "L1_overlay.txt")
DEFAULT_CONCEPT = r"C:\Users\jayme\source\repos\dry-run\docs\reference\tutorial-surroundings\concept_01.png"
DEFAULT_GAME = os.path.join(ROOT, "Builds", "Compare", "game.png")
GUTTER = 16
LINE = re.compile(r"^(fit|check)\s+(.+?)\s+image \(\s*(-?\d+),\s*(-?\d+)\) layout \(\s*(-?[\d.]+),\s*(-?[\d.]+)\)")
POINT_COLOUR = {"fit": (60, 255, 60), "check": (255, 60, 255)}


def font(size):
    for name in ("consola.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def read_points(path=OVERLAY_TXT):
    pts = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            m = LINE.match(line)
            if m:
                pts.append({"group": m.group(1), "name": m.group(2), "px": (int(m.group(3)), int(m.group(4)))})
    return pts


def draw_points(im, pts):
    out = im.copy()
    d = ImageDraw.Draw(out)
    f = font(max(14, im.size[0] // 120))
    r = max(9, im.size[0] // 260)
    for i, p in enumerate(pts, 1):
        x, y = p["px"]
        col = POINT_COLOUR[p["group"]]
        d.ellipse([x - r - 1, y - r - 1, x + r + 1, y + r + 1], outline=(0, 0, 0), width=4)
        d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=2)
        d.text((x + r + 3, y - r - 2), str(i), fill=col, font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    return out


def label(im, text):
    d = ImageDraw.Draw(im)
    f = font(max(14, im.size[0] // 70))
    box = d.textbbox((0, 0), text, font=f)
    w, h = box[2] - box[0] + 16, box[3] - box[1] + 12
    d.rectangle([0, 0, w, h], fill=(0, 0, 0))
    d.text((8, 4 - box[1]), text, fill=(255, 255, 255), font=f)


def edges(im, blur=2.2, keep=0.035):
    """Binary edge map: the strongest `keep` fraction of the gradient, specks removed, thickened one pixel."""
    g = im.convert("L").filter(ImageFilter.GaussianBlur(blur)).filter(ImageFilter.FIND_EDGES)
    hist = g.histogram()
    total, cut, acc = sum(hist), 255, 0
    for level in range(255, -1, -1):
        acc += hist[level]
        if acc >= total * keep:
            cut = level
            break
    return g.point(lambda v: 255 if v >= max(cut, 8) else 0).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(3))


def difference(concept, game):
    a, b = edges(concept), edges(game)
    black = Image.new("RGB", concept.size, (0, 0, 0))
    out = Image.composite(Image.new("RGB", concept.size, (255, 140, 0)), black, b)
    out = Image.composite(Image.new("RGB", concept.size, (0, 255, 255)), out, a)
    both = ImageChops.multiply(a, b)
    return Image.composite(Image.new("RGB", concept.size, (255, 255, 255)), out, both)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("game", nargs="?", default=DEFAULT_GAME)
    ap.add_argument("--concept", default=DEFAULT_CONCEPT)
    ap.add_argument("--out")
    ap.add_argument("--points", action="store_true")
    ap.add_argument("--panel-width", type=int, default=1344, help="width of each panel of side_by_side.jpg")
    ap.add_argument("--names", default="CONCEPT IMAGE,GAME", help="the two labels, comma separated")
    args = ap.parse_args()

    out = args.out or os.path.dirname(os.path.abspath(args.game))
    os.makedirs(out, exist_ok=True)
    concept = Image.open(args.concept).convert("RGB")
    game = Image.open(args.game).convert("RGB")
    if game.size != concept.size:
        print("note: game picture is %dx%d, resized to the concept image's %dx%d" % (game.size + concept.size))
        game = game.resize(concept.size, Image.LANCZOS)
    left_name, right_name = (args.names.split(",") + ["GAME"])[:2]

    c_show, g_show = concept, game
    if args.points:
        pts = read_points()
        c_show, g_show = draw_points(concept, pts), draw_points(game, pts)
        with open(os.path.join(out, "points.txt"), "w", encoding="utf-8", newline="\n") as fh:
            for i, p in enumerate(pts, 1):
                fh.write("%2d %-5s %-46s image (%d, %d)\n" % (i, p["group"], p["name"], p["px"][0], p["px"][1]))

    pw = min(args.panel_width, concept.size[0])
    ph = round(concept.size[1] * pw / concept.size[0])
    left, right = c_show.resize((pw, ph), Image.LANCZOS), g_show.resize((pw, ph), Image.LANCZOS)
    label(left, left_name)
    label(right, right_name)
    sheet = Image.new("RGB", (pw * 2 + GUTTER, ph), (255, 255, 255))
    sheet.paste(left, (0, 0))
    sheet.paste(right, (pw + GUTTER, 0))
    sheet.save(os.path.join(out, "side_by_side.jpg"), quality=90)

    Image.blend(c_show, g_show, 0.5).save(os.path.join(out, "blend_50.jpg"), quality=90)
    difference(concept, game).save(os.path.join(out, "difference.jpg"), quality=92)

    fw = min(1344, concept.size[0])
    fh = round(concept.size[1] * fw / concept.size[0])
    frames = []
    for im, name in ((c_show, left_name), (g_show, right_name)):
        fr = im.resize((fw, fh), Image.LANCZOS)
        label(fr, name)
        frames.append(fr.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
    frames[0].save(os.path.join(out, "flicker.gif"), save_all=True, append_images=frames[1:], duration=[1000, 1000], loop=0)

    for name in ("side_by_side.jpg", "blend_50.jpg", "difference.jpg", "flicker.gif") + (("points.txt",) if args.points else ()):
        print("wrote", os.path.join(out, name))


if __name__ == "__main__":
    sys.exit(main())
