using System;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // Small builders for the screens, which build their trees in code on the tokens and components of the theme.
    public static class Ui
    {
        // A UIDocument on the layer with one full-screen root (.dr-root) that does not catch the pointer itself.
        public static UIDocument Document(string name, Transform parent, int layer, out VisualElement root)
        {
            UIDocument document = UiPanels.Create(name, parent, layer);
            VisualElement top = document.rootVisualElement;
            top.pickingMode = PickingMode.Ignore;
            top.style.position = Position.Absolute;
            top.style.left = 0f;
            top.style.top = 0f;
            top.style.right = 0f;
            top.style.bottom = 0f;
            root = new VisualElement { name = name.ToLowerInvariant().Replace(' ', '-'), pickingMode = PickingMode.Ignore };
            root.AddToClassList("dr-root");
            Fill(root);
            top.Add(root);
            return document;
        }

        public static void Fill(VisualElement element)
        {
            element.style.position = Position.Absolute;
            element.style.left = 0f;
            element.style.top = 0f;
            element.style.right = 0f;
            element.style.bottom = 0f;
        }

        public static VisualElement Box(string classes = null, string name = null, VisualElement parent = null)
        {
            var box = new VisualElement { name = name };
            AddClasses(box, classes);
            parent?.Add(box);
            return box;
        }

        public static Label Text(string classes, string text = "", string name = null, VisualElement parent = null)
        {
            var label = new Label(text) { name = name, enableRichText = false };
            AddClasses(label, classes);
            parent?.Add(label);
            return label;
        }

        public static Button Btn(string name, string text, string classes, Action onClick, VisualElement parent = null)
        {
            var button = new Button(onClick) { name = name, text = text };
            AddClasses(button, classes);
            parent?.Add(button);
            return button;
        }

        public static void AddClasses(VisualElement element, string classes)
        {
            if (string.IsNullOrEmpty(classes)) return;
            foreach (string c in classes.Split(' '))
                if (c.Length > 0) element.AddToClassList(c);
        }

        public static void Show(VisualElement element, bool on)
        {
            DisplayStyle wanted = on ? DisplayStyle.Flex : DisplayStyle.None;
            if (element.style.display.keyword != StyleKeyword.Undefined || element.style.display.value != wanted)
                element.style.display = wanted;
        }

        public static bool Shown(VisualElement element) => element.style.display.value != DisplayStyle.None;

        public static void Set(Label label, string text)
        {
            text ??= "";
            if (label.text != text) label.text = text;
        }

        public static void Set(Button button, string text)
        {
            text ??= "";
            if (button.text != text) button.text = text;
        }

        public static void Enable(VisualElement element, bool on)
        {
            if (element.enabledSelf != on) element.SetEnabled(on);
        }

        // A modifier class that fades in: added the frame after the element is first asked to show, so the USS
        // transition runs from the hidden style. Called every frame by the presenter; counts frames, not real time.
        public static void Reveal(VisualElement element, bool on, string shown = "is-shown")
        {
            if (!on)
            {
                element.RemoveFromClassList(shown);
                element.userData = null;
                return;
            }

            if (element.ClassListContains(shown)) return;
            if (element.userData is int frame)
            {
                if (Time.frameCount > frame) element.AddToClassList(shown);
            }
            else element.userData = Time.frameCount;
        }

        // Screens hold the cursor free while they are open; the keyboard source no longer locks it on a click.
        public static void HoldCursor(FirstPersonController controller)
        {
            if (controller == null || controller.InputSource is KeyboardMouseInput) KeyboardMouseInput.HoldCursorFree();
        }

        // GuidanceFocus.ScreenElement: a brass ring around the named element of this screen, pulsing at 1 Hz.
        public static void Focus(VisualElement root, ref VisualElement ring)
        {
            string name = GuidanceFocus.ScreenElement;
            VisualElement target = string.IsNullOrEmpty(name) || root.panel == null ? null : root.Q(name);
            if (target == null || target.resolvedStyle.display == DisplayStyle.None)
            {
                if (ring != null) Show(ring, false);
                return;
            }

            if (ring == null)
            {
                ring = Box("dr-focus-ring", "focus-ring");
                ring.pickingMode = PickingMode.Ignore;
                root.Add(ring);
            }

            Show(ring, true);
            Rect bounds = root.WorldToLocal(target.worldBound);
            ring.style.left = bounds.x - 4f;
            ring.style.top = bounds.y - 4f;
            ring.style.width = bounds.width + 8f;
            ring.style.height = bounds.height + 8f;
            ring.style.opacity = 0.55f + 0.45f * Mathf.Cos(Time.unscaledTime * Mathf.PI * 2f);
        }
    }
}