using System.Collections.Generic;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // TDD 8e.6: turns the scripted screen fields of an InputFrame into the pointer events a mouse would send, so a test
    // or a replay operates a screen through the same handlers as the player. A real mouse reaches UI Toolkit directly.
    //   ui        the named element in the open documents, from the highest sorting order down; refused unless it is
    //             displayed, visible, enabled, inside its panel, not covered by a higher layer, and panel.Pick at its
    //             centre returns it or a descendant; then a left pointer down and up at that centre.
    //   uiPoint   panel pixels: the reference pixels of a 1920 x 1080 screen (match height, so a wider or narrower
    //             screen gains or loses width on the right); uiButton presses there (1 left, 2 right, 3 middle),
    //             uiDrag moves by that delta with the button held, uiScroll turns the wheel (positive zooms in).
    // Verified on 26-11-2026 in a batch-mode PlayMode run: a synthesised pointer down and up fires Button.clicked, so the
    // fallback of 8e.6 (calling the action table) is not needed.
    [PlayerPart(100)]
    [DefaultExecutionOrder(10)]
    public sealed class UiInput : MonoBehaviour
    {
        // The last scripted element request: its name and, when refused, why (null: it was clicked).
        public static string LastHandled { get; private set; }
        public static string LastRefusal { get; private set; }
        public static int Requests { get; private set; }

        FirstPersonController controller;

        void Awake()
        {
            controller = GetComponent<FirstPersonController>();
            if (controller == null) enabled = false;
        }

        void Update()
        {
            // The controller reads the source every frame it runs; a disabled controller leaves a stale frame.
            if (!controller.isActiveAndEnabled || controller.InputSource == null) return;
            InputFrame input = controller.LastInput;
            if (!string.IsNullOrEmpty(input.ui)) Activate(input.ui);
            if (input.uiButton != 0) Press(input.uiPoint, input.uiButton, input.uiDrag);
            if (input.uiScroll != 0f) Wheel(input.uiPoint, input.uiScroll);
        }

        // ---- named elements ----

        public static bool Activate(string name)
        {
            Requests++;
            LastHandled = name;
            LastRefusal = null;
            List<UIDocument> documents = Documents();
            VisualElement target = null;
            UIDocument owner = null;
            foreach (UIDocument document in documents)
            {
                VisualElement found = document.rootVisualElement?.Q(name);
                if (found == null) continue;
                target = found;
                owner = document;
                break;
            }

            if (target == null) return Refuse(name, "no element of that name on an open screen");
            string reason = CannotClick(target, owner, documents);
            if (reason != null) return Refuse(name, reason);
            Vector2 centre = target.worldBound.center;
            Send(target.panel, centre, 0, Vector2.zero);
            return true;
        }

        // Null when a player could click the element now; otherwise the reason.
        public static string CannotClick(VisualElement target, UIDocument owner, List<UIDocument> documents)
        {
            if (target.panel == null) return "not on a panel";
            if (owner != null && !owner.isActiveAndEnabled) return "its screen is not active";
            for (VisualElement e = target; e != null; e = e.hierarchy.parent)
            {
                if (e.resolvedStyle.display == DisplayStyle.None) return "not displayed";
                if (e.resolvedStyle.opacity <= 0.01f) return "transparent";
            }

            if (target.resolvedStyle.visibility != Visibility.Visible) return "hidden";
            if (!target.enabledInHierarchy) return "disabled";
            Rect bounds = target.worldBound;
            if (bounds.width <= 0f || bounds.height <= 0f) return "no size";
            Vector2 centre = bounds.center;
            if (!target.panel.visualTree.worldBound.Contains(centre)) return "outside the panel";

            float order = owner != null && owner.panelSettings != null ? owner.panelSettings.sortingOrder : 0f;
            foreach (UIDocument document in documents)
            {
                IPanel panel = document.rootVisualElement?.panel;
                if (panel == null || panel == target.panel || document.panelSettings == null || document.panelSettings.sortingOrder <= order) continue;
                VisualElement over = Hit(panel, centre, documents);
                if (over != null) return $"covered by {Describe(over)} on layer {document.panelSettings.sortingOrder}";
            }

            VisualElement picked = target.panel.Pick(centre);
            if (picked == null) return "nothing picks at its centre";
            if (picked != target && !target.Contains(picked)) return "covered by " + Describe(picked);
            return null;
        }

        static bool Refuse(string name, string reason)
        {
            LastRefusal = reason;
            Debug.Log($"[DryRun] UI refused {name}: {reason}");
            return false;
        }

        static string Describe(VisualElement element) =>
            string.IsNullOrEmpty(element.name) ? element.GetType().Name : element.name;

        // ---- pointer at a point ----

        public static bool Press(Vector2 point, int button, Vector2 drag)
        {
            List<UIDocument> documents = Documents();
            IPanel panel = TopPanelAt(point, documents);
            if (panel == null)
            {
                Debug.Log($"[DryRun] UI pointer at {point}: nothing there");
                return false;
            }

            Send(panel, point, Mathf.Clamp(button, 1, 3) - 1, drag);
            return true;
        }

        public static bool Wheel(Vector2 point, float amount)
        {
            IPanel panel = TopPanelAt(point, Documents());
            if (panel == null) return false;
            var wheel = new Event { type = EventType.ScrollWheel, mousePosition = point, delta = new Vector2(0f, -amount) };
            using (WheelEvent e = WheelEvent.GetPooled(wheel)) panel.visualTree.SendEvent(e);
            return true;
        }

        // Down at the point, a drag in steps when asked, up where it ended. button: 0 left, 1 right, 2 middle.
        static void Send(IPanel panel, Vector2 point, int button, Vector2 drag)
        {
            var down = new Event { type = EventType.MouseDown, mousePosition = point, button = button, clickCount = 1 };
            using (PointerDownEvent e = PointerDownEvent.GetPooled(down)) panel.visualTree.SendEvent(e);

            Vector2 at = point;
            if (drag != Vector2.zero)
            {
                const int steps = 4;
                for (int i = 1; i <= steps; i++)
                {
                    Vector2 next = point + drag * (i / (float)steps);
                    var move = new Event { type = EventType.MouseDrag, mousePosition = next, delta = next - at, button = button };
                    using (PointerMoveEvent e = PointerMoveEvent.GetPooled(move)) panel.visualTree.SendEvent(e);
                    at = next;
                }
            }

            var up = new Event { type = EventType.MouseUp, mousePosition = at, button = button, clickCount = 1 };
            using (PointerUpEvent e = PointerUpEvent.GetPooled(up)) panel.visualTree.SendEvent(e);
        }

        static IPanel TopPanelAt(Vector2 point, List<UIDocument> documents)
        {
            foreach (UIDocument document in documents)
            {
                IPanel panel = document.rootVisualElement?.panel;
                if (panel != null && Hit(panel, point, documents) != null) return panel;
            }

            return null;
        }

        // What a pointer at the point hits on the panel, not counting the document roots (they do not catch it).
        static VisualElement Hit(IPanel panel, Vector2 point, List<UIDocument> documents)
        {
            VisualElement picked = panel.Pick(point);
            if (picked == null || picked == panel.visualTree) return null;
            foreach (UIDocument document in documents)
                if (picked == document.rootVisualElement) return null;
            return picked;
        }

        // The open documents, highest sorting order first.
        public static List<UIDocument> Documents()
        {
            var list = new List<UIDocument>();
            foreach (UIDocument document in FindObjectsByType<UIDocument>(FindObjectsInactive.Exclude))
                if (document.isActiveAndEnabled && document.rootVisualElement != null) list.Add(document);
            list.Sort((a, b) =>
            {
                float sa = a.panelSettings != null ? a.panelSettings.sortingOrder : 0f;
                float sb = b.panelSettings != null ? b.panelSettings.sortingOrder : 0f;
                int byPanel = sb.CompareTo(sa);
                return byPanel != 0 ? byPanel : b.sortingOrder.CompareTo(a.sortingOrder);
            });
            return list;
        }
    }
}