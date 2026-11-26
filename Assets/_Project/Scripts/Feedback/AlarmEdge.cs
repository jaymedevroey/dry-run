using DryRun.Heist;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.Feedback
{
    // GDD 14.4 "Loud alarm" (UI_STYLE_GUIDE 6.9): a 24 px alert gradient at 25% along the screen edges, pulsing 1 Hz,
    // while AlarmPanel.Instance.Sounding (a loud alarm with the panel powered and not silenced). A silent alarm never
    // sounds the panel, so it never shows here (GDD 13.2).
    [PlayerPart(240)]
    [DefaultExecutionOrder(FeedbackLayer.ExecutionOrder + 40)]
    public sealed class AlarmEdge : MonoBehaviour
    {
        public const float PulseHz = 1f;
        public const string PulsingClass = "fb-edge--pulsing";

        public bool Pulsing { get; private set; }
        public EdgeElement Edge { get; private set; }

        FeedbackLayer layer;
        float clock;

        void Start()
        {
            layer = FeedbackLayer.On(this);
            if (layer == null)
            {
                enabled = false;
                return;
            }

            Edge = new EdgeElement();
            layer.Root.Add(Edge);
        }

        void Update()
        {
            using (FeedbackLayer.Marker.Auto())
            {
                AlarmPanel panel = AlarmPanel.Instance;
                bool pulsing = layer.Visible && panel != null && panel.Sounding;
                if (pulsing && !Pulsing) clock = 0f;
                Pulsing = pulsing;
                Edge.EnableInClassList(PulsingClass, pulsing);
                Edge.style.display = pulsing ? DisplayStyle.Flex : DisplayStyle.None;
                if (!pulsing) return;

                clock += Time.deltaTime;
                Edge.style.opacity = 0.3f + 0.7f * (0.5f + 0.5f * Mathf.Cos(clock * PulseHz * 2f * Mathf.PI));
            }
        }
    }

    // Four gradient bands drawn as one mesh: the colour at its alpha on the screen edge, fading to nothing 24 px in.
    public sealed class EdgeElement : VisualElement
    {
        public const float Band = 24f;
        public const float Alpha = 0.25f;

        Color colour = new Color32(0xB3, 0x26, 0x1E, 0xFF);   // --dr-alert

        public EdgeElement()
        {
            name = "fb-edge";
            pickingMode = PickingMode.Ignore;
            AddToClassList("fb-edge");
            FeedbackLayer.Fill(this);
            style.display = DisplayStyle.None;
            generateVisualContent += Paint;
            RegisterCallback<CustomStyleResolvedEvent>(e =>
            {
                FeedbackLayer.ColourFrom(e.customStyle, "--fb-edge", ref colour);
                MarkDirtyRepaint();
            });
            RegisterCallback<GeometryChangedEvent>(_ => MarkDirtyRepaint());
        }

        void Paint(MeshGenerationContext context)
        {
            Rect r = contentRect;
            if (r.width <= 0f || r.height <= 0f) return;
            Color outer = colour;
            outer.a *= Alpha;
            Color inner = outer;
            inner.a = 0f;

            MeshWriteData mesh = context.Allocate(16, 24);
            float w = r.width, h = r.height, b = Mathf.Min(Band, w * 0.5f, h * 0.5f);
            Quad(mesh, 0, new Vector2(0f, 0f), new Vector2(w, 0f), new Vector2(w, b), new Vector2(0f, b), outer, outer, inner, inner);
            Quad(mesh, 4, new Vector2(0f, h - b), new Vector2(w, h - b), new Vector2(w, h), new Vector2(0f, h), inner, inner, outer, outer);
            Quad(mesh, 8, new Vector2(0f, 0f), new Vector2(b, 0f), new Vector2(b, h), new Vector2(0f, h), outer, inner, inner, outer);
            Quad(mesh, 12, new Vector2(w - b, 0f), new Vector2(w, 0f), new Vector2(w, h), new Vector2(w - b, h), inner, outer, outer, inner);
        }

        // Corners clockwise from the top left; two clockwise triangles.
        static void Quad(MeshWriteData mesh, ushort first, Vector2 a, Vector2 b, Vector2 c, Vector2 d,
            Color ca, Color cb, Color cc, Color cd)
        {
            mesh.SetNextVertex(new Vertex { position = new Vector3(a.x, a.y, Vertex.nearZ), tint = ca });
            mesh.SetNextVertex(new Vertex { position = new Vector3(b.x, b.y, Vertex.nearZ), tint = cb });
            mesh.SetNextVertex(new Vertex { position = new Vector3(c.x, c.y, Vertex.nearZ), tint = cc });
            mesh.SetNextVertex(new Vertex { position = new Vector3(d.x, d.y, Vertex.nearZ), tint = cd });
            mesh.SetNextIndex(first);
            mesh.SetNextIndex((ushort)(first + 1));
            mesh.SetNextIndex((ushort)(first + 2));
            mesh.SetNextIndex(first);
            mesh.SetNextIndex((ushort)(first + 2));
            mesh.SetNextIndex((ushort)(first + 3));
        }
    }
}