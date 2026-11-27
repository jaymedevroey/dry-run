"""Before/after sheet of the hard-surface clean-up (ai_pistol.py): rows right elevation, three-quarter and fp_aim
detail; left column the round 3 AI result before the clean-up (round3_ai/before_cleanup/), right column after.

    python ai_before_after.py   (needs Pillow; writes round3_ai/before_after_cleanup.png and .jpg)
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
D = os.path.join(REPO, "Builds", "art-review", "BatchW1_Firearms", "round3_ai")
ROWS = ("right", "34", "fp_aim_detail")
W, H, PAD, HEAD = 960, 540, 12, 70

try:
    font = ImageFont.truetype("arial.ttf", 34)
    small = ImageFont.truetype("arial.ttf", 22)
except OSError:
    font = small = ImageFont.load_default()
sheet = Image.new("RGB", (2 * W + 3 * PAD, HEAD + len(ROWS) * (H + PAD) + PAD), (32, 32, 32))
d = ImageDraw.Draw(sheet)
d.text((PAD, 18), "before clean-up (AI mesh decimated as is)", fill=(235, 235, 235), font=font)
d.text((2 * PAD + W, 18), "after clean-up (flats snapped, small parts rebuilt, re-baked)", fill=(235, 235, 235),
       font=font)
for r, name in enumerate(ROWS):
    for c, folder in enumerate((os.path.join(D, "before_cleanup"), D)):
        p = os.path.join(folder, f"SM_Weapon_Pistol_A_{name}.png")
        x, y = PAD + c * (W + PAD), HEAD + r * (H + PAD)
        if os.path.isfile(p):
            im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
            sheet.paste(im, (x, y))
        d.text((x + 10, y + 8), name, fill=(255, 210, 120), font=small)
out = os.path.join(D, "before_after_cleanup.png")
sheet.save(out)
sheet.save(out[:-4] + ".jpg", quality=90)
print(out, sheet.size)
