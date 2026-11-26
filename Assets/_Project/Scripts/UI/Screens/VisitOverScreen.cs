using DryRun.Heist;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // The end of the day visit (UI_STYLE_GUIDE 6.5) on UiLayer.Screen: VISIT OVER or THROWN OUT, what happened, and the
    // countdown to the plan board. The texts are those of the M3 day HUD.
    [PlayerPart(111)]
    public sealed class VisitOverScreen : MonoBehaviour
    {
        public bool IsOpen { get; private set; }
        public VisualElement Root { get; private set; }
        public string Title { get; private set; }
        public string Line { get; private set; }

        Label title, line, countdown;

        void Start()
        {
            if (HeistState.Instance == null || Session.Phase != LevelPhase.Day)
            {
                enabled = false;
                return;
            }

            Ui.Document("Visit Over", transform, UiLayer.Screen, out VisualElement root);
            Root = root;
            root.AddToClassList("visit");
            root.pickingMode = PickingMode.Position;
            Ui.Box("dr-scrim", null, root).pickingMode = PickingMode.Ignore;
            VisualElement column = Ui.Box("screen-column visit-column", "visit-column", root);
            title = Ui.Text("dr-display", "", "visit-title", column);
            line = Ui.Text("dr-body visit-line", "", "visit-line", column);
            Ui.Text("dr-body dr-text-2", "Everything you learned is kept.", "visit-kept", column);
            countdown = Ui.Text("dr-mono dr-text-2 visit-countdown", "", "visit-countdown", column);
            Ui.Show(root, false);
        }

        void Update()
        {
            Recon recon = Recon.Instance;
            bool open = Root != null && recon != null && recon.Over;
            if (open != IsOpen)
            {
                IsOpen = open;
                Ui.Show(Root, open);
            }

            if (!open) return;
            bool ejected = recon.Current == Recon.State.Ejected;
            string caught = recon.EjectReason == Recon.EjectedForTheft
                ? "caught you taking a key card; it stays where it was"
                : "caught you where customers do not go";
            Title = ejected ? "THROWN OUT" : "VISIT OVER";
            Line = ejected ? $"{Hud.Witness(recon)} {caught}. Heat {Session.Heat}." : "You left the shop.";
            Ui.Set(title, Title);
            Ui.Set(line, Line);
            HeistState heist = HeistState.Instance;
            bool counting = heist != null && heist.ReconOutcomeTimer > 0f;
            Ui.Show(countdown, counting);
            if (counting) Ui.Set(countdown, $"Plan board in {Mathf.CeilToInt(heist.ReconOutcomeTimer)} s");
        }
    }
}