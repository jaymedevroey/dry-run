"""Blind before/after pair for the asset phase.

Usage:
  python Tools/level/blind_pair.py BEFORE AFTER [--out DIR] [--seed N] [--quality 92]
  python Tools/level/blind_pair.py --reveal [DIR]

BEFORE and AFTER are two pictures of the same view (same pixel size). Writes DIR/X.jpg and DIR/Y.jpg in random order,
both re-encoded the same way from raw pixels (identical size, format and quality; no EXIF, ICC profile, comment or
text chunk, no trace of the file names), and DIR/key.json saying which is which. DIR defaults to Builds/Compare/blind.
Give the judge X.jpg and Y.jpg only, never the key. --reveal prints the key of DIR.
Needs Pillow only.
"""
import argparse
import hashlib
import json
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
DEFAULT_DIR = os.path.join(ROOT, "Builds", "Compare", "blind")


def clean(path, size, dest, quality):
    im = Image.open(path).convert("RGB")
    if im.size != size:
        raise SystemExit("%s is %dx%d, expected %dx%d: the pictures must show the same view at the same size" % ((path,) + im.size + size))
    fresh = Image.new("RGB", im.size)
    fresh.putdata(list(im.getdata()))
    fresh.save(dest, "JPEG", quality=quality, subsampling=0, optimize=False, progressive=False)


def reveal(folder):
    with open(os.path.join(folder, "key.json"), encoding="utf-8") as fh:
        key = json.load(fh)
    print(json.dumps(key, indent=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("before", nargs="?")
    ap.add_argument("after", nargs="?")
    ap.add_argument("--out", default=DEFAULT_DIR)
    ap.add_argument("--seed", type=int, help="fixed seed for tests; by default the order comes from the operating system")
    ap.add_argument("--quality", type=int, default=92)
    ap.add_argument("--reveal", nargs="?", const=True, metavar="DIR", help="print the key of DIR (default: --out) and exit")
    args = ap.parse_args()

    if args.reveal:
        reveal(args.out if args.reveal is True else args.reveal)
        return 0
    if not args.before or not args.after:
        ap.error("give BEFORE and AFTER, or --reveal")

    os.makedirs(args.out, exist_ok=True)
    size = Image.open(args.before).size
    rng = random.Random(args.seed) if args.seed is not None else random.SystemRandom()
    after_is_x = rng.random() < 0.5
    sources = {"X": args.after if after_is_x else args.before, "Y": args.before if after_is_x else args.after}
    key = {"X": "after" if after_is_x else "before", "Y": "before" if after_is_x else "after",
           "before": os.path.abspath(args.before), "after": os.path.abspath(args.after), "size": list(size), "sha256": {}}
    for name, src in sources.items():
        dest = os.path.join(args.out, name + ".jpg")
        clean(src, size, dest, args.quality)
        with open(dest, "rb") as fh:
            key["sha256"][name] = hashlib.sha256(fh.read()).hexdigest()
    with open(os.path.join(args.out, "key.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(key, fh, indent=2)
        fh.write("\n")
    print("wrote %s and %s (%dx%d); the key is in %s: do not give it to the judge" %
          (os.path.join(args.out, "X.jpg"), os.path.join(args.out, "Y.jpg"), size[0], size[1], os.path.join(args.out, "key.json")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
