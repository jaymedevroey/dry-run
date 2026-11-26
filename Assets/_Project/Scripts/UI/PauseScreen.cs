using DryRun.Heist;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // Pause and options (UI_STYLE_GUIDE 6.7) on UiLayer.Pause. Esc (InputFrame.pause) opens and closes it. Pausing
    // sets Time.timeScale 0 and freezes the player; resuming restores both and relocks the cursor. Not available while
    // the plan board or the loadout screen is open, after the night ended or the visit is over. Opens for the keyboard
    // and for a scripted source that drives the screens; closes for any other scripted source (lesson 15).
    [PlayerPart(120)]
    [DefaultExecutionOrder(15)]
    public sealed class PauseScreen : MonoBehaviour
    {
        public const float SensitivityMin = 0.02f, SensitivityMax = 0.5f;

        public bool IsOpen { get; private set; }
        public VisualElement Root { get; private set; }

        FirstPersonController controller;
        LoadoutScreen loadout;
        PlanBoard board;
        Button guidance, restart, plan;
        Slider volume, sensitivity;
        bool wasFrozen;
        float timeScaleBefore = 1f;
        VisualElement focusRing;

        void Start()
        {
            controller = GetComponent<FirstPersonController>();
            loadout = GetComponent<LoadoutScreen>();
            board = GetComponent<PlanBoard>();
            if (controller == null || HeistState.Instance == null || Session.Phase == LevelPhase.Planning)
            {
                enabled = false;
                return;
            }

            Build();
        }

        void Build()
        {
            Ui.Document("Pause", transform, UiLayer.Pause, out VisualElement root);
            Root = root;
            root.AddToClassList("pause");
            root.pickingMode = PickingMode.Position;
            Ui.Box("dr-scrim", null, root).pickingMode = PickingMode.Ignore;
            VisualElement column = Ui.Box("pause-column", "pause-column", root);
            Ui.Text("dr-title pause-title", "PAUSED", "pause-title", column);
            Ui.Btn("pause-resume", "Resume", "dr-btn dr-btn--primary", Resume, column);
            restart = Ui.Btn("pause-restart", "Restart the night", "dr-btn", () => Leave(LevelPhase.Night), column);
            plan = Ui.Btn("pause-plan", "Plan board", "dr-btn", () => Leave(LevelPhase.Planning), column);

            Ui.Text("dr-section pause-options", "OPTIONS", "pause-options", column);
            VisualElement guidanceRow = Row(column, "Guidance");
            guidance = Ui.Btn("pause-guidance", "", "dr-btn dr-btn--small pause-switch", () => GameOptions.Guidance = !GameOptions.Guidance, guidanceRow);

            volume = new Slider(0f, 1f) { name = "pause-volume" };
            volume.AddToClassList("dr-slider");
            volume.RegisterValueChangedCallback(e => GameOptions.MasterVolume = e.newValue);
            Row(column, "Volume").Add(volume);

            sensitivity = new Slider(SensitivityMin, SensitivityMax) { name = "pause-sensitivity" };
            sensitivity.AddToClassList("dr-slider");
            sensitivity.RegisterValueChangedCallback(e => GameOptions.MouseSensitivity = e.newValue);
            Row(column, "Mouse sensitivity").Add(sensitivity);

            Ui.Btn("pause-quit", "Quit to desktop", "dr-btn dr-btn--danger pause-quit", Quit, column);
            Ui.Show(root, false);
        }

        static VisualElement Row(VisualElement parent, string label)
        {
            VisualElement row = Ui.Box("pause-row", null, parent);
            Ui.Text("dr-body dr-text-2 pause-row__label", label, null, row);
            return row;
        }

        void Update()
        {
            if (Root == null) return;
            InputFrame input = controller.LastInput;
            bool operates = InputSources.CanOperateScreens(controller.InputSource);

            if (IsOpen)
            {
                if (!operates || input.pause)
                {
                    Resume();
                    return;
                }

                Ui.HoldCursor(controller);
                Present();
                Ui.Focus(Root, ref focusRing);
                return;
            }

            if (input.pause && operates && Available()) Open();
        }

        bool Available()
        {
            if (loadout != null && loadout.IsOpen) return false;
            if (board != null && board.IsOpen) return false;
            HeistState heist = HeistState.Instance;
            if (heist == null || heist.Current == HeistState.Phase.Ended) return false;
            Recon recon = Recon.Instance;
            return !(Session.Phase == LevelPhase.Day && recon != null && recon.Over);
        }

        public void Open()
        {
            if (IsOpen || Root == null) return;
            IsOpen = true;
            wasFrozen = controller.Frozen;
            timeScaleBefore = Time.timeScale > 0f ? Time.timeScale : 1f;
            controller.Frozen = true;
            Time.timeScale = 0f;
            bool night = Session.Phase == LevelPhase.Night;
            Ui.Show(restart, night);
            Ui.Show(plan, night);
            Ui.Show(Root, true);
            Present();
            Ui.HoldCursor(controller);
        }

        public void Resume()
        {
            if (!IsOpen) return;
            IsOpen = false;
            Time.timeScale = timeScaleBefore;
            controller.Frozen = wasFrozen;
            Ui.Show(Root, false);
            if (!Application.isBatchMode) GameOptions.Save();
            if (controller.InputSource is KeyboardMouseInput) KeyboardMouseInput.SetCursorLocked(true);
        }

        void Present()
        {
            Ui.Set(guidance, GameOptions.Guidance ? "On" : "Off");
            guidance.EnableInClassList("is-on", GameOptions.Guidance);
            if (!Mathf.Approximately(volume.value, GameOptions.MasterVolume)) volume.SetValueWithoutNotify(GameOptions.MasterVolume);
            if (!Mathf.Approximately(sensitivity.value, GameOptions.MouseSensitivity)) sensitivity.SetValueWithoutNotify(GameOptions.MouseSensitivity);
        }

        // Restart the night or go to the board: time runs again before the scene load.
        void Leave(LevelPhase phase)
        {
            Resume();
            HeistState heist = HeistState.Instance;
            if (heist != null) heist.enabled = false;
            Session.Load(phase);
        }

        void Quit()
        {
            Resume();
            Application.Quit();
        }

        void OnDestroy()
        {
            if (IsOpen) Time.timeScale = timeScaleBefore;
        }
    }
}