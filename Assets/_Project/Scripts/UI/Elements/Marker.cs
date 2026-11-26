using DryRun.Heist;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // One plan board marker (UI_STYLE_GUIDE 6.4): the kind's shape in its ink, drawn with Painter2D, and its glyph.
    // Used on the map and in the legend. Size is the element's own; the shape is centred in it.
    public sealed class Marker : VisualElement
    {
        public const float Size = 22f;

        public IntelKind Kind { get; private set; }
        public bool DrawShape = true;   // false: the map draws this kind to scale itself (doors, the van)
        public float Yaw;        // camera: the direction the triangle points, degrees on the board (0: right, 90: down)
        readonly Label glyph;

        public Marker(IntelKind kind, string name = null)
        {
            this.name = name;
            Kind = kind;
            pickingMode = PickingMode.Ignore;
            AddToClassList("plan-marker");
            style.width = Size;
            style.height = Size;
            glyph = new Label(PlanBoard.GlyphOf(kind)) { pickingMode = PickingMode.Ignore, enableRichText = false };
            glyph.AddToClassList("plan-marker__glyph");
            glyph.AddToClassList("dr-mono-b");
            glyph.style.color = Filled(kind) ? Tokens.BoardPaper : PlanBoard.KindColor(kind);
            Add(glyph);
            generateVisualContent += Draw;
        }

        public void SetGlyph(string text, Color colour)
        {
            glyph.text = text;
            glyph.style.color = colour;
        }

        // Shapes with a filled body carry a paper glyph; outlines carry the glyph in their ink.
        public static bool Filled(IntelKind kind)
        {
            switch (kind)
            {
                case IntelKind.Camera:
                case IntelKind.Guard:
                case IntelKind.Loot:
                case IntelKind.Safe:
                case IntelKind.KeyCard:
                case IntelKind.Maglock:
                    return true;
                default:
                    return false;
            }
        }

        void Draw(MeshGenerationContext context)
        {
            if (!DrawShape) return;
            Painter2D p = context.painter2D;
            Rect r = contentRect;
            Vector2 c = r.center;
            float h = Mathf.Min(r.width, r.height) * 0.5f - 1.5f;
            Color ink = PlanBoard.KindColor(Kind);
            p.lineWidth = 2f;
            p.strokeColor = ink;
            p.fillColor = ink;
            p.lineJoin = LineJoin.Miter;
            switch (Kind)
            {
                case IntelKind.Entry:
                    // Square outline with a notch on the outside face (the bottom edge stands for the outside).
                    Square(p, c, h, false);
                    p.BeginPath();
                    p.MoveTo(new Vector2(c.x - h * 0.45f, c.y + h + 0.5f));
                    p.LineTo(new Vector2(c.x - h * 0.45f, c.y + h + 4f));
                    p.MoveTo(new Vector2(c.x + h * 0.45f, c.y + h + 0.5f));
                    p.LineTo(new Vector2(c.x + h * 0.45f, c.y + h + 4f));
                    p.Stroke();
                    break;
                case IntelKind.Door:
                    // Leaf and swing, the architectural door symbol.
                    p.lineWidth = 1.5f;
                    p.BeginPath();
                    p.MoveTo(new Vector2(c.x - h, c.y + h));
                    p.LineTo(new Vector2(c.x - h, c.y - h));
                    p.Stroke();
                    p.BeginPath();
                    p.Arc(new Vector2(c.x - h, c.y + h), 2f * h, Angle.Degrees(-90f), Angle.Degrees(0f));
                    p.Stroke();
                    break;
                case IntelKind.Camera:
                {
                    float a = Yaw * Mathf.Deg2Rad;
                    Vector2 f = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
                    Vector2 s = new Vector2(-f.y, f.x);
                    p.BeginPath();
                    p.MoveTo(c + f * (h + 1f));
                    p.LineTo(c - f * h * 0.8f + s * h * 0.9f);
                    p.LineTo(c - f * h * 0.8f - s * h * 0.9f);
                    p.ClosePath();
                    p.Fill();
                    break;
                }
                case IntelKind.Guard:
                    Disc(p, c, h * 0.9f, true);
                    break;
                case IntelKind.Sensor:
                case IntelKind.Panel:
                    Disc(p, c, h * 0.9f, false);
                    break;
                case IntelKind.Maglock:
                    p.BeginPath();
                    p.MoveTo(new Vector2(c.x - h, c.y - h * 0.5f));
                    p.LineTo(new Vector2(c.x + h, c.y - h * 0.5f));
                    p.LineTo(new Vector2(c.x + h, c.y + h * 0.5f));
                    p.LineTo(new Vector2(c.x - h, c.y + h * 0.5f));
                    p.ClosePath();
                    p.Fill();
                    break;
                case IntelKind.Loot:
                    p.BeginPath();
                    p.MoveTo(new Vector2(c.x, c.y - h - 1f));
                    p.LineTo(new Vector2(c.x + h + 1f, c.y));
                    p.LineTo(new Vector2(c.x, c.y + h + 1f));
                    p.LineTo(new Vector2(c.x - h - 1f, c.y));
                    p.ClosePath();
                    p.Fill();
                    break;
                case IntelKind.Safe:
                    Square(p, c, h, true);
                    p.strokeColor = Tokens.BoardPaper;
                    p.lineWidth = 1f;
                    p.BeginPath();
                    p.Arc(c, h * 0.78f, Angle.Degrees(0f), Angle.Degrees(360f));
                    p.Stroke();
                    break;
                case IntelKind.KeyCard:
                    p.BeginPath();
                    p.MoveTo(new Vector2(c.x - h, c.y - h * 0.62f));
                    p.LineTo(new Vector2(c.x + h, c.y - h * 0.62f));
                    p.LineTo(new Vector2(c.x + h, c.y + h * 0.62f));
                    p.LineTo(new Vector2(c.x - h, c.y + h * 0.62f));
                    p.ClosePath();
                    p.Fill();
                    break;
                case IntelKind.FuseBox:
                    Square(p, c, h, false);
                    p.lineWidth = 1.5f;
                    p.BeginPath();
                    p.MoveTo(new Vector2(c.x + h * 0.55f, c.y - h * 0.75f));
                    p.LineTo(new Vector2(c.x + h * 0.25f, c.y - h * 0.1f));
                    p.LineTo(new Vector2(c.x + h * 0.7f, c.y - h * 0.1f));
                    p.LineTo(new Vector2(c.x + h * 0.4f, c.y + h * 0.6f));
                    p.Stroke();
                    break;
                case IntelKind.Note:
                    p.BeginPath();
                    p.MoveTo(new Vector2(c.x - h, c.y - h));
                    p.LineTo(new Vector2(c.x + h * 0.35f, c.y - h));
                    p.LineTo(new Vector2(c.x + h, c.y - h * 0.35f));
                    p.LineTo(new Vector2(c.x + h, c.y + h));
                    p.LineTo(new Vector2(c.x - h, c.y + h));
                    p.ClosePath();
                    p.Stroke();
                    p.BeginPath();
                    p.MoveTo(new Vector2(c.x + h * 0.35f, c.y - h));
                    p.LineTo(new Vector2(c.x + h * 0.35f, c.y - h * 0.35f));
                    p.LineTo(new Vector2(c.x + h, c.y - h * 0.35f));
                    p.Stroke();
                    break;
                case IntelKind.Getaway:
                    // Legend size; on the map the van footprint is drawn to scale by PlanMap.
                    p.BeginPath();
                    p.MoveTo(new Vector2(c.x - h, c.y - h * 0.5f));
                    p.LineTo(new Vector2(c.x + h, c.y - h * 0.5f));
                    p.LineTo(new Vector2(c.x + h, c.y + h * 0.5f));
                    p.LineTo(new Vector2(c.x - h, c.y + h * 0.5f));
                    p.ClosePath();
                    p.Stroke();
                    break;
                case IntelKind.HidingSpot:
                    Dotted(p, c, h);
                    break;
                default:
                    Disc(p, c, h * 0.6f, false);
                    break;
            }
        }

        static void Square(Painter2D p, Vector2 c, float h, bool fill)
        {
            p.BeginPath();
            p.MoveTo(new Vector2(c.x - h, c.y - h));
            p.LineTo(new Vector2(c.x + h, c.y - h));
            p.LineTo(new Vector2(c.x + h, c.y + h));
            p.LineTo(new Vector2(c.x - h, c.y + h));
            p.ClosePath();
            if (fill) p.Fill();
            else p.Stroke();
        }

        static void Disc(Painter2D p, Vector2 c, float r, bool fill)
        {
            p.BeginPath();
            p.Arc(c, r, Angle.Degrees(0f), Angle.Degrees(360f));
            p.ClosePath();
            if (fill) p.Fill();
            else p.Stroke();
        }

        static void Dotted(Painter2D p, Vector2 c, float h)
        {
            p.lineWidth = 1.5f;
            for (int i = 0; i < 12; i++)
            {
                float a0 = i * 30f, a1 = a0 + 14f;
                p.BeginPath();
                p.Arc(c, h, Angle.Degrees(a0), Angle.Degrees(a1));
                p.Stroke();
            }
        }
    }
}