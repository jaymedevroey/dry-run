using UnityEngine;

namespace DryRun.UI
{
    // The colour tokens of UI_STYLE_GUIDE 3.1 for code that paints (Painter2D on the plan board). Same values as
    // UI/Theme/Tokens.uss; UiTests checks both against the guide.
    public static class Tokens
    {
        public static readonly Color Ink950 = Hex(0x0B0D10);
        public static readonly Color Ink900 = Hex(0x14171C);
        public static readonly Color Ink800 = Hex(0x1E232A);
        public static readonly Color Ink700 = Hex(0x2A313A);
        public static readonly Color Ink600 = Hex(0x3A424D);
        public static readonly Color Paper100 = Hex(0xECE8DF);
        public static readonly Color Paper300 = Hex(0xC9C4B8);
        public static readonly Color Paper500 = Hex(0x9A968C);
        public static readonly Color Disabled = Hex(0x7A828C);
        public static readonly Color Brass = Hex(0xD9B36C);
        public static readonly Color Alert = Hex(0xB3261E);
        public static readonly Color AlertText = Hex(0xFF7A70);
        public static readonly Color Warn = Hex(0xF5A524);
        public static readonly Color Info = Hex(0x4CA8E0);

        public static readonly Color BoardPaper = Hex(0xE8E4DA);
        public static readonly Color BoardGrid = new Color(30f / 255f, 35f / 255f, 40f / 255f, 0.08f);
        public static readonly Color BoardGridMajor = new Color(30f / 255f, 35f / 255f, 40f / 255f, 0.16f);
        public static readonly Color BoardInk = Hex(0x1E2328);
        public static readonly Color BoardGraphite = Hex(0x5A6068);
        public static readonly Color BoardRed = Hex(0xB23A2E);
        public static readonly Color BoardBlue = Hex(0x2F5D8A);
        public static readonly Color BoardOchre = Hex(0x8A5D0F);
        public static readonly Color BoardRoute = Hex(0x233A5E);
        public static readonly Color BoardSelect = Hex(0xD9B36C);

        public static Color Hex(uint rgb, float alpha = 1f) =>
            new Color(((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f, alpha);

        public static Color WithAlpha(Color color, float alpha) => new Color(color.r, color.g, color.b, alpha);
    }
}