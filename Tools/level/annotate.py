"""Inventory picture and inventory document, both written from docs/level/L1_block.json.

  docs/level/L1_inventory_annotated.jpg  the concept image with every visible id drawn on it
  docs/level/L1_INVENTORY.md             the inventory tables (step 1 of the map work)

A label sits at the item's px anchor when it has one, otherwise where the comparison camera puts the item. Runs of
alike items (railing posts, terrace chairs) share one label with their id range.

Usage: python annotate.py [path to concept_01.png]
"""
import json
import os
import sys
from collections import Counter, OrderedDict

from PIL import Image, ImageDraw, ImageFont

import l1cam

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
BLOCK = os.path.join(ROOT, "docs", "level", "L1_block.json")
DEFAULT_IMAGE = r"C:\Users\jayme\source\repos\dry-run\docs\reference\tutorial-surroundings\concept_01.png"
COL = {"B": (0, 230, 255), "O": (255, 240, 0), "P": (255, 160, 40), "V": (255, 90, 90), "G": (120, 255, 120), "X": (255, 255, 255),
       "K": (210, 170, 255)}
TITLE = OrderedDict([("buildings", "Buildings (B)"), ("openings", "Openings (O)"), ("props", "Props and street furniture (P)"),
                     ("vehicles", "Vehicles (V)"), ("ground", "Ground surfaces (G)"), ("boundaries", "Boundaries (X)"),
                     ("backdrop", "Backdrop (K)")])
RUNS = ("railing post", "chair")


def centroid(poly):
    return [sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)]


def anchor(cam, cat, e):
    if e.get("px"):
        return e["px"]
    if e["inferred"] and cat != "buildings":
        return None
    if "view_" in e["source"]:
        return None
    if cat == "buildings":
        c = centroid(e["footprint"])
        if e["roof"].get("ridge"):
            c = centroid(e["roof"]["ridge"])
        p = (c[0], max(e["ridge"], e["eaves"]), c[1])
    elif cat == "openings":
        p = ((e["a"][0] + e["b"][0]) / 2, (e["sill"] + e["head"]) / 2, (e["a"][1] + e["b"][1]) / 2)
    elif cat in ("props", "vehicles"):
        p = (e["pos"][0], e["pos"][1] + max(e["size"][1], 0.0), e["pos"][2])
    elif cat == "ground":
        c = centroid(e["polygon"])
        p = (c[0], e["y"], c[1])
    else:
        return None
    q = l1cam.project(cam, p)
    if not q or not (0 <= q[0] < cam["width"] and 0 <= q[1] < cam["height"]):
        return None
    return [q[0], q[1]]


def labels(block):
    cam = block["camera"]
    out, hidden = [], []
    for cat in TITLE:
        run = None
        for e in block[cat]:
            a = anchor(cam, cat, e)
            if a is None:
                hidden.append(e["id"])
                continue
            if e.get("kind") in RUNS:
                if run and run["kind"] == e["kind"] and (e["kind"] != "chair" or run["group"] == e["where"]):
                    run["last"] = e["id"]
                    continue
                run = {"kind": e["kind"], "first": e["id"], "last": e["id"], "px": a, "group": e["where"]}
                out.append(run)
            else:
                run = None
                out.append({"first": e["id"], "last": e["id"], "px": a})
    return out, hidden


def draw(block, image_path):
    im = Image.open(image_path).convert("RGB")
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("arialbd.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    lab, hidden = labels(block)
    placed = []
    for item in sorted(lab, key=lambda i: (i["px"][1], i["px"][0])):
        text = item["first"] if item["first"] == item["last"] else "%s-%s" % (item["first"], item["last"][1:])
        x, y = item["px"]
        w, h = d.textbbox((0, 0), text, font=font)[2:]
        bx, by = x + 6, y - h / 2
        tries = 0
        while any(abs(bx - px) < (w + pw) / 2 + 3 and abs(by - py) < h + 2 for px, py, pw in placed) and tries < 14:
            by += h + 3 if tries % 2 == 0 else 0
            bx += 0 if tries % 2 == 0 else w * 0.6
            tries += 1
        bx, by = max(1, min(im.size[0] - w - 4, bx)), max(1, min(im.size[1] - h - 4, by))
        placed.append((bx, by, w))
        col = COL[text[0]]
        d.line([(x, y), (bx, by + h / 2)], fill=col, width=1)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col, outline=(0, 0, 0))
        d.rectangle([bx - 2, by - 1, bx + w + 2, by + h + 2], fill=(0, 0, 0))
        d.text((bx, by), text, fill=col, font=font)
    out = os.path.join(ROOT, "docs", "level", "L1_inventory_annotated.jpg")
    im.save(out, quality=86)
    scratch = os.path.join(ROOT, "Builds", "map-scratch", "preview")
    os.makedirs(scratch, exist_ok=True)
    im.resize((1600, 905), Image.LANCZOS).save(os.path.join(scratch, "L1_inventory_annotated_1600.jpg"), quality=88)
    return out, len(lab), hidden


def cell(v):
    return str(v).replace("|", "/").replace("\n", " ") if v not in (None, "") else "-"


def geometry(cat, e):
    if cat == "buildings":
        return "%d storeys, eaves %.1f, ridge %.1f, %s" % (e["storeys"], e["eaves"], e["ridge"], e["roof"]["shape"])
    if cat == "openings":
        return "%s; %.2f wide, sill %.2f, head %.2f" % (e["kind"], e["width"], e["sill"], e["head"])
    if cat in ("props", "vehicles"):
        return "%s; %.2f x %.2f x %.2f at (%.1f, %.1f)" % (e["kind"], e["size"][0], abs(e["size"][1]), e["size"][2], e["pos"][0], e["pos"][2])
    if cat == "ground":
        return e["kind"]
    if cat == "boundaries":
        return e["kind"]
    return "far" if e["size"][0] else ""


def inventory(block, hidden):
    L = ["# L1 inventory: what the concept image shows", "",
         "Step 1 of the map work (`docs/briefs/M6-map-layout.md`). Generated by `Tools/level/annotate.py` from `docs/level/L1_block.json`; do not edit by hand.",
         "Image: `docs/reference/tutorial-surroundings/concept_01.png` (2688 x 1520, on `main`). Picture with the ids: `L1_inventory_annotated.jpg`.", "",
         "Method: the image was read at full resolution in twelve overlapping crops of 1000 x 700 px, then in enlarged crops (2 to 4.6 times) of the",
         "roadworks, the row roofs, the jeweller's front, the yard and its gate, the cafe, the viaduct, the foreground roofs, the railway and the four",
         "vehicles with the quay railing. Every element found is one row below with the same id in the layout data. Sizes in the Size column are the",
         "layout's (metres), not a measurement of the row itself: the derivation is in `docs/LEVEL_L1.md` section 2.", "",
         "Access: `enter` the player goes in or through it, `reach` he walks up to it, `see` he only sees it. Rows marked inferred are not visible in",
         "the image: they are the minimum the image cannot show (interiors, backs, what is behind roofs or behind the camera) and are listed so that",
         "nobody takes them for something seen.", ""]
    counts = OrderedDict((c, len(block[c])) for c in TITLE)
    def view(e):
        return "view_" in e["source"] and "concept_01" not in e["source"]
    L += ["## Counts", "", "| Category | Rows | From views B, C, D | Inferred |", "| --- | ---: | ---: | ---: |"]
    for c, t in TITLE.items():
        L.append("| %s | %d | %d | %d |" % (t, counts[c], sum(1 for e in block[c] if view(e)), sum(1 for e in block[c] if e["inferred"])))
    L.append("| Total | %d | %d | %d |" % (sum(counts.values()), sum(1 for c in TITLE for e in block[c] if view(e)), sum(1 for c in TITLE for e in block[c] if e["inferred"])))
    L += ["", "Rows whose Seen column names a view come from the approved extra references in `docs/reference/tutorial-surroundings-extra/`: the far bank",
          "and the canal ends, which the concept image does not show. They carry no label in the annotated picture."]
    kinds = Counter(e["kind"] for e in block["props"] if not view(e))
    okinds = Counter(e["kind"].split(",")[0] for e in block["openings"] if not view(e))
    chim = [(b["id"], len(b["roof"].get("chimneys", [])), sum(c["pots"] for c in b["roof"].get("chimneys", []))) for b in block["buildings"] if not view(b)]
    bays = sum(len(g.get("bays", [])) for g in block["ground"])
    L += ["", "## Counted in the image", "", "| What | Count in the layout | As seen in the image |", "| --- | ---: | --- |",
          "| Windows (all buildings) | %d | jeweller 3 first-floor, 1 shop window, 1 barred basement window, 1 stair window, 1 transom; lock-up shop 4; cafe 4; terrace house 1: 4; far terrace 13 in six houses; cottages 6; brick block 5 |" % (okinds["window"] + okinds["shop window"]),
          "| Doors | %d | jeweller front (pair), side, fire exit; lock-up shop; cafe; terrace house 1; one cottage door; far terrace doors are drawn too small to count and are folded into six ground-floor fronts |" % (okinds["door"] + okinds["door and window"]),
          "| Chimney stacks | %d | with %d pots; jeweller 2 stacks (4 and 2 pots), lock-up shop 1 (4), cafe 1 (4), terrace 1: 1 (4), far terrace 4 stacks counted, cottages 1 (6), brick block 1 (4), foreground building 3 (3, 4 and a low stack) |" % (sum(c[1] for c in chim), sum(c[2] for c in chim)),
          "| Street lamps on posts | %d | 2, both lit |" % kinds["lamp post"],
          "| Wall and tunnel lamps | %d | front door, side door, fire exit, terrace house 1 doorway, 2 in the underpass |" % kinds["wall lamp"],
          "| Bollards and cycle hoop | %d | 2 single posts and one pair of posts close together (read as a hoop) on the north pavement; 1 bare pole at the viaduct |" % (kinds["bollard"] + kinds["cycle stand"] + kinds["pole"]),
          "| Parking bays | %d | quay side of Quay Road 3 (estate, short hatched gap, hatchback), Canal Side 2 (one empty, saloon), loading bay 1 (van) |" % bays,
          "| Quay railing posts | %d | 13 on the west arm up to the image edge, corner post, 8 on the south arm up to the foreground roof: 22 seen; the layout spaces them 2.3 m and continues to the barriers; three more (S09 to S11, view D) carry the railing on to the viaduct |" % kinds["railing post"],
          "| Air conditioning units | %d | 3: two side by side, one above the left one |" % kinds["condenser"],
          "| Wheelie bins | %d | 2, four-wheeled, green lids |" % kinds["bin 1100 l"],
          "| Terrace tables, chairs, planters | %d, %d, %d | 3 round tables; 10 chairs (3, 4, 3); 3 planters with box hedging |" % (kinds["table"], kinds["chair"], kinds["planter"]),
          "| Vehicles | %d | van, estate, hatchback, small saloon; plus the excavator in the works |" % len(block["vehicles"]),
          "| Service boxes on the side passage | %d | 3 |" % kinds["service box"], ""]
    for cat, title in TITLE.items():
        L += ["## " + title, "", "| Id | What | Where | Material and colour | State | Size and shape (layout, m) | Access | Seen |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for e in block[cat]:
            seen = "inferred" if e["inferred"] else e["source"].replace("_", " ") if "view_" in e["source"] else ("hidden in the picture" if e["id"] in hidden else "yes")
            L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (e["id"], cell(e["name"]), cell(e["where"]), cell(e["material"]), cell(e["state"]),
                                                                  cell(geometry(cat, e)), e["access"], seen))
        notes = [(e["id"], e["note"]) for e in block[cat] if e.get("note")]
        if notes:
            L += ["", "Notes:", ""] + ["- %s: %s" % n for n in notes]
        L.append("")
    L += ["## Weather, light and mood (all of it is content)", "",
          "| Aspect | In the image |", "| --- | --- |",
          "| Time and sky | Late afternoon in autumn, full overcast in layered greys, a paler band low in the east; no sun, no cast shadows |",
          "| Rain | It has just rained: every horizontal surface is wet and mirrors the lit windows; puddles in the paving joints and the road ruts; no falling rain |",
          "| Haze | From about 60 m the town fades to blue-grey; the church and the tree line are silhouettes |",
          "| Lit | Jeweller: showroom, door, window display, three first-floor windows behind blinds, lamp at the door, lamp over the side door, lamp over the fire exit. Cafe and lock-up shop interiors. Two street lamps. Doorway lamp of terrace house 1. Two underpass lights. Everything else is dark |",
          "| Colour | Muted: buff stone, red-brown brick, grey slate, black ironwork, dark green water; the only saturated colours are the yellow excavator, the red and white barriers, the green bin lids and the warm window light |",
          "| People | None |",
          "| Text and signs | None readable; the barriers and bins carry blank labels |", ""]
    with open(os.path.join(ROOT, "docs", "level", "L1_INVENTORY.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L))
    return counts


if __name__ == "__main__":
    with open(BLOCK, encoding="utf-8") as fh:
        block = json.load(fh)
    out, n, hidden = draw(block, sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IMAGE)
    counts = inventory(block, hidden)
    print("wrote", out, "with", n, "labels;", len(hidden), "ids without a label (inferred, hidden or out of frame):", " ".join(hidden))
    print("inventory rows:", dict(counts))
