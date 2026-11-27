"""Round 1 against round 2 sheets for Batch05_SafeLoot (Python with Pillow, run after the build):
compare_<group>.png and .jpg in round<N>, each row one view, round 1 left, round 2 right, with the review point."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BASE = os.path.join(REPO, "Builds", "art-review", "Batch05_SafeLoot")
W = 960

GROUPS = {
    "safe": [
        ("SM_Safe_A_detail_dial", "SM_Safe_A_detail_dial", "Safe #1-3: hand wear in the face, no skins; fluted knob"),
        ("SM_Safe_A_detail_handle", "SM_Safe_A_detail_handle", "Safe #5: handle ball and hub 24+ round"),
        ("SM_Safe_A_detail_drilled", "SM_Safe_A_detail_drilled", "Safe #4: bore, bare ring, swarf ribbons, footprint"),
        ("SM_Safe_A_elev", "SM_Safe_A_elev", "Safe #6: chips on the plinth arris, scuffs below 0.15 m"),
        ("set_drill_on_safe_night", "set_drill_bit_entry_night", "Set #1: the bit entering the door (round 1: the gearbox hid it)"),
    ],
    "trays": [
        ("set_trays_on_stand_night", "set_safe_open_night", "Stand dropped: the trays on the safe's middle shelf"),
        ("SM_Loot_Tray_Rings_A_detail_tray", "SM_Loot_Tray_Rings_A_detail_tray", "Rings #1-3: seated in the slits, S1 wood"),
        ("SM_Loot_Tray_Chains_A_detail_tray", "SM_Loot_Tray_Chains_A_detail_tray", "Chains #1-3: soft U, links, pendants on bails"),
        ("SM_Loot_Tray_Earrings_A_detail_tray", "SM_Loot_Tray_Earrings_A_detail_tray", "Earrings #1-2: 5 x 4 cushion grid, brilliants"),
    ],
    "watches": [
        ("SM_Loot_Watch_Display_A_34", "SM_Loot_Watch_Display_A_34", "Watch #1-3: lugs from the case, three-row bracelet, clasp"),
        ("SM_Loot_Watch_Display_A_elev", "SM_Loot_Watch_Display_A_elev", "Watch: elevations"),
        ("SM_Loot_WatchBox_A_detail_open", "SM_Loot_WatchBox_A_detail_open", "Watch box #1-3: cased watches, no split dial, S1"),
        ("SM_Prop_WatchStand_A_34", "SM_Prop_WatchStand_A_34", "Cuff (approved): S2 velvet"),
    ],
    "gold_cash": [
        ("SM_Loot_GoldCase_A_detail_open", "SM_Loot_GoldCase_A_detail_bars", "Gold #1-2: cast bars, stamped figures, 4 of 16 filled (F1)"),
        ("SM_Loot_GoldCase_A_elev", "SM_Loot_GoldCase_A_elev", "Gold #3: sheet aluminium, dented corners"),
        ("SM_Loot_CashBox_A_detail_open", "SM_Loot_CashBox_A_detail_open", "Cash #1-2: paper notes 140 x 77, 1,500 (F2)"),
        ("SM_Loot_CashBox_A_elev", "SM_Loot_CashBox_A_elev", "Cash #4: folded handle, piano hinge, scuffs"),
    ],
    "sets": [
        ("set_strongroom_first_night", "set_strongroom_first_night", "First sight of the safe, night (5.1 band 0.02-0.05)"),
        ("set_safe_open_night", "set_safe_open_night", "Door open at 105, trays on the shelf, night"),
        ("set_gold_case_shelf_night", "set_gold_case_shelf_night", "Gold case on its shelf, game view, night"),
        ("set_watch_boxes_shelf_night", "set_watch_boxes_shelf_night", "Watch boxes, game view, night"),
        ("set_display_watch_window_night", "set_display_watch_window_night", "Display watch from the pavement, night"),
    ],
}


def font(n):
    for f in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def tile(path, label):
    if not os.path.isfile(path):
        im = Image.new("RGB", (W, W * 9 // 16), (60, 60, 60))
        ImageDraw.Draw(im).text((20, 20), "missing: " + os.path.basename(path), fill=(255, 120, 120), font=font(22))
        return im
    im = Image.open(path).convert("RGB")
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 26), fill=(0, 0, 0))
    d.text((8, 3), label, fill=(235, 235, 235), font=font(18))
    return im


def main():
    rnd = int(sys.argv[sys.argv.index("--round") + 1]) if "--round" in sys.argv else 2
    old, new = os.path.join(BASE, f"round{rnd - 1}"), os.path.join(BASE, f"round{rnd}")
    made = []
    for g, rows in GROUPS.items():
        tiles = []
        for a, b, note in rows:
            ta = tile(os.path.join(old, a + ".png"), f"round {rnd - 1}: {a}")
            tb = tile(os.path.join(new, b + ".png"), f"round {rnd}: {b}")
            tiles.append((note, ta, tb))
        hd = 40
        h = sum(hd + max(ta.height, tb.height) for _, ta, tb in tiles)
        sheet = Image.new("RGB", (2 * W + 8, h), (24, 24, 24))
        d = ImageDraw.Draw(sheet)
        y = 0
        for note, ta, tb in tiles:
            d.text((10, y + 8), note, fill=(255, 214, 120), font=font(22))
            y += hd
            sheet.paste(ta, (0, y))
            sheet.paste(tb, (W + 8, y))
            y += max(ta.height, tb.height)
        p = os.path.join(new, f"compare_{g}.png")
        sheet.save(p)
        sheet.convert("RGB").save(p[:-4] + ".jpg", quality=90)
        made.append(p)
    print("\n".join(made))


if __name__ == "__main__":
    main()