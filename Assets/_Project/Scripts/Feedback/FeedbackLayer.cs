using DryRun.Heist;
using DryRun.Player;
using DryRun.UI;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.Feedback
{
    // M6.09 (GDD 14.4, UI_STYLE_GUIDE 6.9): the feedback layer. One UI Toolkit document on UiLayer.Feedback that the
    // four signals (DetectionFeedback, NoiseRing, InteractBrackets, AlarmEdge) draw into. Owns visibility: the layer
    // hides while a modal screen is up (TDD 8e.5) and does not exist in the Planning phase. It never touches input:
    // every element ignores picking and nothing here freezes the player (lesson 15).
    [PlayerPart(200)]
    [DefaultExecutionOrder(ExecutionOrder)]
    public sealed class FeedbackLayer : MonoBehaviour
    {
        // After every gameplay script (guards, cameras, the controller, Interactor at 10), so a signal follows its
        // state in the same frame.
        public const int ExecutionOrder = 1000;
        public const string StyleResource = "Feedback/FeedbackLayer";   // Assets/_Project/Feedback/Resources/
        public const string RootName = "feedback-root";

        // Main-thread cost of the layer's scripts (all five parts); read by FeedbackTests.
        public const string MarkerName = "DryRun.Feedback";
        public static readonly ProfilerMarker Marker = new ProfilerMarker(MarkerName);

        public UIDocument Document { get; private set; }
        public VisualElement Root { get; private set; }
        public bool Visible { get; private set; }
        public FirstPersonController Player { get; private set; }
        public Transform View => Player != null ? Player.cameraPivot : null;
        public HeistState Heist { get; private set; }

        LoadoutScreen loadout;

        void Start()
        {
            Player = GetComponent<FirstPersonController>();
            Heist = HeistState.Instance;
            // An empty test world, a player without a camera, or the plan board: no layer (TDD 8e.2 part rules).
            if (Player == null || Player.cameraPivot == null || Heist == null || Session.Phase == LevelPhase.Planning)
            {
                enabled = false;
                return;
            }

            loadout = GetComponent<LoadoutScreen>();
            Document = UiPanels.Create("Feedback", transform, UiLayer.Feedback);
            Root = Document.rootVisualElement;
            var style = Resources.Load<StyleSheet>(StyleResource);
            if (style != null) Root.styleSheets.Add(style);
            Root.pickingMode = PickingMode.Ignore;
            // The document root is a plain flex child of the panel, as tall as its content: make it the whole screen.
            Fill(Root);

            var layer = new VisualElement { name = RootName, pickingMode = PickingMode.Ignore };
            layer.AddToClassList("fb-root");
            Fill(layer);
            Root.Add(layer);
            Root = layer;
            Refresh();
        }

        void Update()
        {
            using (Marker.Auto()) Refresh();
        }

        void Refresh()
        {
            Visible = ShouldShow();
            Root.style.display = Visible ? DisplayStyle.Flex : DisplayStyle.None;
        }

        // TDD 8e.5 "Another layer knows a modal screen is up".
        bool ShouldShow()
        {
            if (Session.Phase == LevelPhase.Planning || Heist == null) return false;
            if (Heist.Current == HeistState.Phase.Ended) return false;
            if (Recon.Instance != null && Recon.Instance.Over) return false;
            if (Time.timeScale <= 0f) return false;
            return loadout == null || !loadout.IsOpen;
        }

        // Absolute and full-size, set inline so the geometry never depends on a style sheet being present.
        public static void Fill(VisualElement element)
        {
            element.style.position = Position.Absolute;
            element.style.left = 0f;
            element.style.top = 0f;
            element.style.right = 0f;
            element.style.bottom = 0f;
        }

        // A zero-size anchor at the screen centre; children are placed in reference pixels from it.
        public static VisualElement Centre(string name)
        {
            var centre = new VisualElement { name = name, pickingMode = PickingMode.Ignore };
            centre.style.position = Position.Absolute;
            centre.style.left = Length.Percent(50f);
            centre.style.top = Length.Percent(50f);
            centre.style.width = 0f;
            centre.style.height = 0f;
            return centre;
        }

        // The part that owns a signal finds the layer on the same player; null when the layer is off.
        public static FeedbackLayer On(Component part)
        {
            var layer = part.GetComponent<FeedbackLayer>();
            return layer != null && layer.enabled && layer.Root != null ? layer : null;
        }

        public static bool ColourFrom(ICustomStyle style, string property, ref Color colour)
        {
            if (!style.TryGetValue(new CustomStyleProperty<Color>(property), out Color value)) return false;
            colour = value;
            return true;
        }
    }
}