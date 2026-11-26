using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.Feedback
{
    // A chevron pointing away from the screen centre (UI_STYLE_GUIDE 6.9, 8: the level is in the shape, not only the
    // colour). Outline and Suspicious: stroked, the meter fills it from its base at half strength. Search: filled.
    // Alert: filled red (DetectionFeedback pulses it). Colours come from the layer's style sheet (--fb-stroke and
    // --fb-fill per shape class, the tokens with literal fallbacks); Defaults holds the same token values for a panel
    // without the sheet.
    public sealed class ChevronElement : VisualElement
    {
        public const float Width = 48f, Height = 28f;
        const float Line = 2f;
        const float MeterAlpha = 0.5f;

        static readonly Vector2[] Outline =
        {
            new Vector2(Width * 0.5f, Line), new Vector2(Width - Line, Height - Line),
            new Vector2(Width * 0.5f, Height * 0.55f), new Vector2(Line, Height - Line),
        };

        public static readonly string[] Classes = { "fb-outline", "fb-suspicious", "fb-search", "fb-alert" };

        public IndicatorShape Shape { get; private set; } = IndicatorShape.Outline;
        public float Fill { get; private set; }
        public Color Stroke => stroke;
        public Color FillColour => fill;
        public bool Styled { get; private set; }   // the colours came from the style sheet

        Color stroke, fill;
        readonly List<Vector2> clipped = new List<Vector2>();

        public ChevronElement()
        {
            name = "fb-indicator";
            pickingMode = PickingMode.Ignore;
            AddToClassList("fb-indicator");
            AddToClassList(Classes[0]);
            style.position = Position.Absolute;
            style.width = Width;
            style.height = Height;
            Defaults(Shape, out stroke, out fill);
            generateVisualContent += Paint;
            RegisterCallback<CustomStyleResolvedEvent>(OnStyle);
        }

        public void Set(IndicatorShape shape, float meter)
        {
            if (shape != Shape)
            {
                for (int i = 0; i < Classes.Length; i++) EnableInClassList(Classes[i], i == (int)shape);
                Shape = shape;
                Defaults(shape, out stroke, out fill);   // until the sheet resolves for the new class
                Styled = false;
                MarkDirtyRepaint();
            }

            if (Mathf.Abs(meter - Fill) > 0.002f)
            {
                Fill = meter;
                MarkDirtyRepaint();
            }
        }

        void OnStyle(CustomStyleResolvedEvent e)
        {
            Defaults(Shape, out stroke, out fill);
            bool a = FeedbackLayer.ColourFrom(e.customStyle, "--fb-stroke", ref stroke);
            bool b = FeedbackLayer.ColourFrom(e.customStyle, "--fb-fill", ref fill);
            Styled = a && b;
            MarkDirtyRepaint();
        }

        // UI_STYLE_GUIDE 3.1: paper-100 #ECE8DF, warn #F5A524, alert #B3261E, alert-text #FF7A70.
        public static void Defaults(IndicatorShape shape, out Color stroke, out Color fill)
        {
            switch (shape)
            {
                case IndicatorShape.Suspicious:
                case IndicatorShape.Search:
                    stroke = fill = new Color32(0xF5, 0xA5, 0x24, 0xFF);
                    break;
                case IndicatorShape.Alert:
                    stroke = new Color32(0xFF, 0x7A, 0x70, 0xFF);
                    fill = new Color32(0xB3, 0x26, 0x1E, 0xFF);
                    break;
                default:
                    stroke = fill = new Color32(0xEC, 0xE8, 0xDF, 0xFF);
                    break;
            }
        }

        void Paint(MeshGenerationContext context)
        {
            Painter2D painter = context.painter2D;
            bool solid = Shape == IndicatorShape.Search || Shape == IndicatorShape.Alert;
            float amount = solid ? 1f : Mathf.Clamp01(Fill);
            if (amount > 0f)
            {
                // From the base (y = Height - Line) toward the tip (y = Line).
                ClipBelow(Mathf.Lerp(Outline[1].y, Outline[0].y, amount));
                if (clipped.Count >= 3)
                {
                    Color colour = fill;
                    if (!solid) colour.a *= MeterAlpha;
                    painter.fillColor = colour;
                    painter.BeginPath();
                    painter.MoveTo(clipped[0]);
                    for (int i = 1; i < clipped.Count; i++) painter.LineTo(clipped[i]);
                    painter.ClosePath();
                    painter.Fill();
                }
            }

            painter.strokeColor = stroke;
            painter.lineWidth = Line;
            painter.lineJoin = LineJoin.Miter;
            painter.BeginPath();
            painter.MoveTo(Outline[0]);
            for (int i = 1; i < Outline.Length; i++) painter.LineTo(Outline[i]);
            painter.ClosePath();
            painter.Stroke();
        }

        // The chevron cut to the half plane y >= cut (Sutherland-Hodgman against one edge).
        void ClipBelow(float cut)
        {
            clipped.Clear();
            for (int i = 0; i < Outline.Length; i++)
            {
                Vector2 a = Outline[i], b = Outline[(i + 1) % Outline.Length];
                bool aIn = a.y >= cut, bIn = b.y >= cut;
                if (aIn) clipped.Add(a);
                if (aIn != bIn) clipped.Add(Vector2.Lerp(a, b, (cut - a.y) / (b.y - a.y)));
            }
        }
    }
}