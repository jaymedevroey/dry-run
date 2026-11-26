using DryRun.UI;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.Tutorial
{
    // M6.12 (UI_STYLE_GUIDE 6.8): Oskar's line, bottom centre, over everything but the pause layer. Display only: it
    // never touches the cursor, the player's Frozen flag or input. Styles come from Tutorial/Resources/Tutorial/
    // Guidance.uss (var(--token, hex) fallbacks, so it renders before the theme merges); built in code.
    public sealed class GuidanceLayer : MonoBehaviour
    {
        public const string RootName = "guidance", SpeakerName = "guidance-speaker", TextName = "guidance-line";

        UIDocument document;
        VisualElement root;
        Label speaker, text;
        GuidanceLine shown;

        public bool Showing { get; private set; }
        public string Text => text != null ? text.text : null;

        public static GuidanceLayer Create(Transform parent)
        {
            UIDocument document = UiPanels.Create("Guidance", parent, UiLayer.Guidance);
            var layer = document.gameObject.AddComponent<GuidanceLayer>();
            layer.document = document;
            layer.Build();
            return layer;
        }

        void Build()
        {
            VisualElement top = document.rootVisualElement;
            if (top == null) return;
            var sheet = Resources.Load<StyleSheet>("Tutorial/Guidance");
            if (sheet != null) top.styleSheets.Add(sheet);
            top.pickingMode = PickingMode.Ignore;

            root = new VisualElement { name = RootName, pickingMode = PickingMode.Ignore };
            root.AddToClassList("dr-guidance");
            speaker = new Label("OSKAR") { name = SpeakerName, pickingMode = PickingMode.Ignore };
            speaker.AddToClassList("dr-label");
            speaker.AddToClassList("dr-guidance__speaker");
            text = new Label { name = TextName, pickingMode = PickingMode.Ignore };
            text.AddToClassList("dr-quote");
            text.AddToClassList("dr-guidance__line");
            root.Add(speaker);
            root.Add(text);
            if (sheet == null)
            {
                // The sheet is missing (a stripped build): the same layout inline.
                root.style.position = Position.Absolute;
                root.style.left = 0;
                root.style.right = 0;
                root.style.bottom = 160;
                root.style.alignItems = Align.Center;
                speaker.style.color = new Color(0.851f, 0.702f, 0.424f);
                text.style.color = new Color(0.925f, 0.910f, 0.875f);
                text.style.maxWidth = 900;
                text.style.whiteSpace = WhiteSpace.Normal;
                text.style.unityFontStyleAndWeight = FontStyle.Italic;
                text.style.fontSize = 18;
            }

            top.Add(root);
            root.style.display = DisplayStyle.None;
        }

        public void Show(GuidanceLine line, bool visible)
        {
            if (root == null) return;
            bool on = line != null && visible;
            if (line != shown)
            {
                shown = line;
                if (line != null)
                {
                    speaker.text = (line.Speaker ?? GuidanceLine.Oskar).ToUpperInvariant();
                    text.text = "\u201C" + line.Text + "\u201D";
                }
            }

            if (on != Showing)
            {
                Showing = on;
                root.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;
            }
        }
    }
}