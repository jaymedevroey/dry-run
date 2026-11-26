using System.Collections.Generic;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.Feedback
{
    // GDD 14.4 "Focused interactable" (UI_STYLE_GUIDE 6.9): four 12 px corners, 2 px paper-100, on the screen bounds
    // of Interactor.Current's colliders; brass while Interactor.IsHolding. No outline shader (GDD 14.4).
    [PlayerPart(230)]
    [DefaultExecutionOrder(FeedbackLayer.ExecutionOrder + 30)]
    public sealed class InteractBrackets : MonoBehaviour
    {
        public const float Corner = 12f;
        public const float Line = 2f;
        public const float Pad = 4f;
        public const string HoldingClass = "fb-holding";

        // The focused interactable; null when there is none (or the layer is hidden).
        public Component Target { get; private set; }
        // The box in panel (reference) pixels, origin top-left.
        public Rect Box { get; private set; }
        public VisualElement Frame { get; private set; }

        FeedbackLayer layer;
        Interactor interactor;
        Camera view;
        Component cachedFor;
        readonly List<Collider> colliders = new List<Collider>();
        static readonly Vector3[] Corners = new Vector3[8];

        void Start()
        {
            layer = FeedbackLayer.On(this);
            interactor = GetComponent<Interactor>();
            view = layer != null ? layer.View.GetComponent<Camera>() : null;
            if (layer == null || interactor == null || view == null)
            {
                enabled = false;
                return;
            }

            Frame = new VisualElement { name = "fb-brackets", pickingMode = PickingMode.Ignore };
            Frame.AddToClassList("fb-brackets");
            Frame.style.position = Position.Absolute;
            Frame.style.display = DisplayStyle.None;
            AddCorner("fb-corner-tl", true, true);
            AddCorner("fb-corner-tr", true, false);
            AddCorner("fb-corner-bl", false, true);
            AddCorner("fb-corner-br", false, false);
            layer.Root.Add(Frame);
        }

        void AddCorner(string cls, bool top, bool left)
        {
            var corner = new VisualElement { name = cls, pickingMode = PickingMode.Ignore };
            corner.AddToClassList("fb-corner");
            corner.AddToClassList(cls);
            corner.style.position = Position.Absolute;
            corner.style.width = Corner;
            corner.style.height = Corner;
            if (top) corner.style.top = 0f; else corner.style.bottom = 0f;
            if (left) corner.style.left = 0f; else corner.style.right = 0f;
            if (top) corner.style.borderTopWidth = Line; else corner.style.borderBottomWidth = Line;
            if (left) corner.style.borderLeftWidth = Line; else corner.style.borderRightWidth = Line;
            Frame.Add(corner);
        }

        void Update()
        {
            using (FeedbackLayer.Marker.Auto())
            {
                Target = layer.Visible ? interactor.Current as Component : null;
                if (Target == null || !ScreenBox(Target, out Rect box))
                {
                    Target = null;
                    Frame.style.display = DisplayStyle.None;
                    return;
                }

                Box = box;
                Frame.style.display = DisplayStyle.Flex;
                Frame.style.left = box.xMin;
                Frame.style.top = box.yMin;
                Frame.style.width = box.width;
                Frame.style.height = box.height;
                Frame.EnableInClassList(HoldingClass, interactor.IsHolding);
            }
        }

        // The union of the target's colliders projected to the screen, in panel pixels, clamped to the panel.
        bool ScreenBox(Component target, out Rect box)
        {
            box = default;
            IPanel panel = layer.Root.panel;
            if (panel == null) return false;
            if (target != cachedFor)
            {
                cachedFor = target;
                colliders.Clear();
                target.GetComponentsInChildren(false, colliders);
            }

            float xMin = float.MaxValue, yMin = float.MaxValue, xMax = float.MinValue, yMax = float.MinValue;
            int seen = 0;
            foreach (Collider c in colliders)
            {
                if (c == null || !c.enabled) continue;
                Bounds b = c.bounds;
                Vector3 min = b.min, max = b.max;
                for (int i = 0; i < 8; i++)
                    Corners[i] = new Vector3((i & 1) == 0 ? min.x : max.x, (i & 2) == 0 ? min.y : max.y, (i & 4) == 0 ? min.z : max.z);
                foreach (Vector3 corner in Corners)
                {
                    Vector3 screen = view.WorldToScreenPoint(corner);
                    if (screen.z <= view.nearClipPlane) continue;
                    Vector2 p = RuntimePanelUtils.ScreenToPanel(panel, new Vector2(screen.x, Screen.height - screen.y));
                    xMin = Mathf.Min(xMin, p.x);
                    yMin = Mathf.Min(yMin, p.y);
                    xMax = Mathf.Max(xMax, p.x);
                    yMax = Mathf.Max(yMax, p.y);
                    seen++;
                }
            }

            if (seen == 0) return false;
            Rect bounds = layer.Root.layout;
            if (bounds.width <= 0f || bounds.height <= 0f) bounds = panel.visualTree.layout;
            xMin = Mathf.Max(xMin - Pad, bounds.xMin);
            yMin = Mathf.Max(yMin - Pad, bounds.yMin);
            xMax = Mathf.Min(xMax + Pad, bounds.xMax);
            yMax = Mathf.Min(yMax + Pad, bounds.yMax);
            if (bounds.width > 0f && (xMax - xMin < Corner * 2f || yMax - yMin < Corner * 2f))
            {
                // Keep the four corners apart for a small or clipped target.
                float cx = (xMin + xMax) * 0.5f, cy = (yMin + yMax) * 0.5f;
                xMin = Mathf.Min(xMin, cx - Corner);
                xMax = Mathf.Max(xMax, cx + Corner);
                yMin = Mathf.Min(yMin, cy - Corner);
                yMax = Mathf.Max(yMax, cy + Corner);
            }

            box = Rect.MinMaxRect(xMin, yMin, xMax, yMax);
            return true;
        }
    }
}