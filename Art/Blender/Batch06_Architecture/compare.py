"""Round 1 against round 2 sheets, one per reworked piece (review item 9; Python with Pillow, run after the build):

    python Art/Blender/Batch06_Architecture/compare.py

Each row: the round 1 image on the left, the round 2 image on the right, the same view where it exists; a view that
round 1 did not have is paired with the nearest round 1 view, named on the row."""

import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
R = os.path.join(REPO, "Builds", "art-review", "Batch06_Architecture")
W = "SM_Shopfront_Window_West"
D = "SM_Door_Leaf_Front_B"
SHEETS = {
    "glass_windows": [(f"{W}_state_Glass_Broken_inside", f"{W}_state_Glass_Broken_inside"),
                      (f"{W}_detail_smash_hole_street", f"{W}_detail_smash_hole_street"),
                      ("set_smash_west_night", "set_smash_west_night"),
                      (f"{W}_state_Glass_Cracked_street", f"{W}_state_Glass_Cracked_street")],
    "door_leaf": [(f"{D}_state_Glass_Broken_inside", f"{D}_state_Glass_Broken_inside"),
                  (f"{D}_state_Glass_Cut_inside", f"{D}_state_Glass_Cracked_inside"),
                  (f"{D}_detail_sign_closed_street", f"{D}_detail_sign_closed_street"),
                  ("set_front_door_outside_day", "set_front_door_outside_day")],
    "sign_and_fascia": [("set_shopfront_day", "set_shopfront_day"),
                        ("set_scouting_through_door_day", "set_scouting_through_door_day"),
                        ("set_shopfront_night", "set_shopfront_night")],
    "roof_hatch": [("set_hatch_from_roof_day", "set_hatch_from_roof_ajar_day"),
                   ("SM_Roof_Hatch_A_state_Latch_Locked_street", "SM_Roof_Hatch_A_detail_outside_lever_locked"),
                   ("SM_Roof_Hatch_A_state_Latch_Unlocked_street", "SM_Roof_Hatch_A_detail_outside_lever_unlocked"),
                   ("set_hatch_from_below_day", "set_hatch_from_below_ajar_day")],
    "lightwell_grate": [("SM_LightWell_Grate_A_34", "SM_LightWell_Grate_A_34"),
                        ("SM_LightWell_Grate_A_detail_padlock_through_bars", "SM_LightWell_Grate_A_detail_hasp_padlock"),
                        ("set_grate_from_alley_day", "set_grate_from_alley_day"),
                        ("set_grate_from_alley_night", "set_grate_from_alley_night")],
    "basement_window": [("set_grate_from_alley_day", "set_well_from_above_open_day"),
                        ("set_grate_from_alley_night", "set_well_window_intact_day"),
                        ("SM_LightWell_Grate_A_state_Grate_Open_street", "set_well_window_cut_day"),
                        ("SM_LightWell_Grate_A_state_Grate_Closed_street", "set_well_window_broken_day")],
    "minor_geometry": [("SM_Stair_Basement_A_detail_handrail_return_bottom", "SM_Stair_Basement_A_detail_handrail_return_bottom"),
                       ("set_stairwell_from_landing_day", "set_stairwell_from_landing_day"),
                       ("SM_Ladder_Roof_A_detail_goose_neck", "SM_Ladder_Roof_A_detail_goose_neck"),
                       (f"{D}_detail_sign_open_street", f"{D}_detail_sign_open_street")],
    "review_set": [("SM_Trim_Cornice_Front_A_clay", "SM_Trim_Cornice_Front_A_clay"),
                   ("SM_Trim_Cornice_Back_A_wire", "SM_Trim_Cornice_Back_A_wire"),
                   ("set_roof_ladder_alley_day", "set_roof_ladder_alley_day"),
                   ("set_stairwell_from_basement_day", "set_stairwell_from_basement_day")],
}


def load(folder, name, w):
    for ext in (".png", ".jpg"):
        p = os.path.join(R, folder, name + ext)
        if os.path.isfile(p):
            im = Image.open(p).convert("RGB")
            return im.resize((w, int(im.height * w / im.width)))
    im = Image.new("RGB", (w, int(w * 9 / 16)), (40, 40, 40))
    ImageDraw.Draw(im).text((20, 20), f"missing: {name}", fill=(255, 80, 80))
    return im


def main():
    w = 960
    out = os.path.join(R, "round2")
    for sheet, rows in SHEETS.items():
        h = int(w * 9 / 16)
        img = Image.new("RGB", (2 * w + 30, len(rows) * (h + 34) + 40), (24, 24, 24))
        d = ImageDraw.Draw(img)
        d.text((10, 10), f"Batch06_Architecture {sheet}: round 1 (left) against round 2 (right)", fill=(255, 255, 255))
        for i, (a, b) in enumerate(rows):
            y = 40 + i * (h + 34)
            d.text((10, y + 4), f"round 1: {a}", fill=(255, 210, 90))
            d.text((w + 20, y + 4), f"round 2: {b}", fill=(120, 220, 255))
            img.paste(load("round1", a, w), (10, y + 22))
            img.paste(load("round2", b, w), (w + 20, y + 22))
        p = os.path.join(out, f"compare_{sheet}.png")
        img.save(p)
        img.save(p[:-4] + ".jpg", quality=90)
        print(p, img.size)


if __name__ == "__main__":
    main()
