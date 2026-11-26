using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.UI
{
    // Pre-heist loadout picker for a night without a plan (UI_STYLE_GUIDE 6.3), on UiLayer.Screen. Freezes the player
    // until "Start". Opens for the keyboard and for a scripted source that drives the screens; yields to any other
    // scripted source at any time (lesson 15). Skips itself without a HeistState, outside the night, and when the plan
    // gave the loadout.
    [DefaultExecutionOrder(20)]
    public sealed class LoadoutScreen : MonoBehaviour
    {
        public bool IsOpen { get; private set; }
        public VisualElement Root { get; private set; }

        FirstPersonController controller;
        Inventory inventory;
        readonly List<ToolId> picked = new List<ToolId>();
        readonly Dictionary<ToolId, Button> chips = new Dictionary<ToolId, Button>();
        readonly Dictionary<ToolId, Label> notes = new Dictionary<ToolId, Label>();
        Label slots;
        VisualElement focusRing;

        public static readonly Dictionary<ToolId, string> Descriptions = new Dictionary<ToolId, string>
        {
            { ToolId.LockPick, "Opens tier 1 and 2 locks, slowly and almost silently." },
            { ToolId.Crowbar, "Forces tier 1 and 2 locks and glazing fast. Very loud, and the damage shows." },
            { ToolId.Drill, "The only way into a tier 3 safe without the code. 45 s of continuous noise." },
            { ToolId.GlassCutter, "Cuts through glazing quietly in 8 s. The hole stays behind." },
        };

        void Start()
        {
            controller = GetComponent<FirstPersonController>();
            inventory = GetComponent<Inventory>();
            // Night only, and only when no plan set the loadout (Session.Plan: the plan board picked it).
            if (controller == null || !InputSources.CanOperateScreens(controller.InputSource) || HeistState.Instance == null
                || inventory == null || Session.Phase != LevelPhase.Night || HeistState.Instance.LoadoutFromPlan)
            {
                enabled = false;
                return;
            }

            foreach (ToolDef tool in inventory.Loadout) picked.Add(tool.id);
            Build();
            IsOpen = true;
            controller.Frozen = true;
            Present();
            Ui.HoldCursor(controller);
        }

        void Update()
        {
            if (!IsOpen) return;

            // A scripted source can take over at any time (tests, replays). Unless it drives the screens, it has no use
            // for the panel.
            if (!InputSources.CanOperateScreens(controller.InputSource))
            {
                Close();
                return;
            }

            Ui.HoldCursor(controller);
            Present();
            Ui.Focus(Root, ref focusRing);
        }

        void Build()
        {
            Ui.Document("Loadout", transform, UiLayer.Screen, out VisualElement root);
            Root = root;
            root.AddToClassList("loadout");
            root.pickingMode = PickingMode.Position;   // a modal screen: the pointer stops here
            Ui.Box("dr-scrim", null, root).pickingMode = PickingMode.Ignore;

            VisualElement column = Ui.Box("loadout-column", "loadout-column", root);
            Ui.Text("dr-title loadout-title", "LOADOUT", "loadout-title", column);
            slots = Ui.Text("dr-mono dr-text-2 loadout-slots", "", "loadout-slots", column);

            VisualElement list = Ui.Box("loadout-list", "loadout-list", column);
            foreach (ToolDef tool in ToolCatalog.All)
            {
                ToolId id = tool.id;
                var chip = Ui.Btn("loadout-tool-" + id, "", "dr-chip loadout-chip", () => Toggle(id), list);
                Ui.Box("dr-check", null, chip);
                Ui.Text("dr-body loadout-chip__name", tool.name, null, chip);
                Ui.Text("dr-mono-s dr-text-2 loadout-chip__slots", tool.slots + (tool.slots == 1 ? " slot" : " slots"), null, chip);
                notes[id] = Ui.Text("dr-body-s dr-text-2 loadout-chip__note", Descriptions[id], null, chip);
                chips[id] = chip;
            }

            Ui.Btn("loadout-start", "Start", "dr-btn dr-btn--primary loadout-start", Begin, column);
        }

        void Toggle(ToolId id)
        {
            if (picked.Remove(id)) { Present(); return; }
            int used = Inventory.SlotsUsed(picked);
            if (used + ToolCatalog.Get(id).slots > ToolCatalog.SlotBudget) return;
            picked.Add(id);
            Present();
        }

        void Present()
        {
            if (Root == null) return;
            int used = Inventory.SlotsUsed(picked);
            Ui.Set(slots, $"Slots {used} / {ToolCatalog.SlotBudget}");
            int left = ToolCatalog.SlotBudget - used;
            foreach (ToolDef tool in ToolCatalog.All)
            {
                bool isPicked = picked.Contains(tool.id);
                bool fits = isPicked || used + tool.slots <= ToolCatalog.SlotBudget;
                Button chip = chips[tool.id];
                chip.EnableInClassList("is-checked", isPicked);
                Ui.Enable(chip, fits);
                Ui.Set(notes[tool.id], fits ? Descriptions[tool.id] : $"Does not fit: {left} {(left == 1 ? "slot" : "slots")} left");
                chip.tooltip = fits ? null : $"Does not fit: {left} {(left == 1 ? "slot" : "slots")} left";
            }
        }

        // The Start button. Public for automated runs that have no mouse.
        public void Confirm() => Begin();

        void Begin()
        {
            if (!inventory.SetLoadout(picked)) return;
            if (controller.InputSource is KeyboardMouseInput) KeyboardMouseInput.SetCursorLocked(true);
            Close();
        }

        void Close()
        {
            IsOpen = false;
            controller.Frozen = false;
            if (Root != null) Ui.Show(Root, false);
            enabled = false;
        }
    }
}