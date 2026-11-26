using DryRun.Heist;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // The end of the night (UI_STYLE_GUIDE 6.6) on UiLayer.Screen: title, outcome, take and heat from Hud's kept text,
    // and two buttons that do what R and P do (HeistState reads those keys itself, so they still work).
    [PlayerPart(110)]
    [DefaultExecutionOrder(40)]
    public sealed class EndScreen : MonoBehaviour
    {
        public bool IsOpen { get; private set; }
        public VisualElement Root { get; private set; }

        FirstPersonController controller;
        Label title, outcome, take, heat;
        VisualElement focusRing;

        void Start()
        {
            controller = GetComponent<FirstPersonController>();
            if (HeistState.Instance == null || Session.Phase != LevelPhase.Night)
            {
                enabled = false;
                return;
            }

            Build();
        }

        void Build()
        {
            Ui.Document("End Screen", transform, UiLayer.Screen, out VisualElement root);
            Root = root;
            root.AddToClassList("end");
            root.pickingMode = PickingMode.Position;
            Ui.Box("dr-scrim", null, root).pickingMode = PickingMode.Ignore;
            VisualElement column = Ui.Box("screen-column end-column", "end-column", root);
            title = Ui.Text("dr-display", "", "end-title", column);
            outcome = Ui.Text("dr-heading end-outcome", "", "end-outcome", column);
            VisualElement facts = Ui.Box("end-facts", "end-facts", column);
            take = Fact(facts, "Take", "end-take");
            heat = Fact(facts, "Heat", "end-heat");
            VisualElement buttons = Ui.Box("end-buttons", "end-buttons", column);
            Ui.Btn("end-retry", "Try the night again", "dr-btn dr-btn--primary", () => Reload(LevelPhase.Night), buttons);
            Ui.Btn("end-plan", "Back to the plan board", "dr-btn", () => Reload(LevelPhase.Planning), buttons);
            Ui.Text("dr-caption dr-text-3 end-keys", "R tries the night again, P opens the plan board. Heat stays.", "end-keys", column);
            Ui.Show(root, false);
        }

        static Label Fact(VisualElement parent, string key, string name)
        {
            VisualElement row = Ui.Box("end-fact", name + "-row", parent);
            Ui.Text("dr-body dr-text-2 end-fact__key", key, null, row);
            return Ui.Text("dr-mono end-fact__value", "", name, row);
        }

        void Update()
        {
            HeistState heist = HeistState.Instance;
            bool open = Root != null && heist != null && heist.Current == HeistState.Phase.Ended && heist.enabled;
            if (open != IsOpen)
            {
                IsOpen = open;
                Ui.Show(Root, open);
            }

            if (!open) return;
            Ui.HoldCursor(controller);
            Ui.Set(title, Hud.EndTitleFor(heist.Result));
            title.EnableInClassList("dr-text-alert", heist.Result == RunOutcome.Arrested);
            string[] lines = Hud.EndTextFor(heist).Split('\n');
            Ui.Set(outcome, lines.Length > 0 ? lines[0] : "");
            Ui.Set(take, lines.Length > 1 ? Strip(lines[1], "Take ") : "");
            Ui.Set(heat, lines.Length > 2 ? Strip(lines[2], "Heat ") : "");
            Ui.Focus(Root, ref focusRing);
        }

        static string Strip(string line, string prefix) => line.StartsWith(prefix) ? line.Substring(prefix.Length) : line;

        // As HeistState does for R and P: the run is over, load the phase. Heat and the plan carry over.
        void Reload(LevelPhase phase)
        {
            HeistState heist = HeistState.Instance;
            if (heist == null || heist.Current != HeistState.Phase.Ended || !heist.enabled) return;
            heist.enabled = false;
            Session.Load(phase);
        }
    }
}