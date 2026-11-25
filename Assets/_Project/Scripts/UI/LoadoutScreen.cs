using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.UI
{
    // Pre-heist loadout picker for a night without a plan. Freezes the player until "Start". Yields to scripted input at
    // any time; skips itself without a HeistState, outside the night, and when the plan gave the loadout.
    [DefaultExecutionOrder(20)]
    public sealed class LoadoutScreen : MonoBehaviour
    {
        public bool IsOpen { get; private set; }

        FirstPersonController controller;
        Inventory inventory;
        readonly List<ToolId> picked = new List<ToolId>();
        GUIStyle heading;
        GUIStyle body;
        GUIStyle button;

        static readonly Dictionary<ToolId, string> Descriptions = new Dictionary<ToolId, string>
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
            if (!(controller.InputSource is KeyboardMouseInput) || HeistState.Instance == null || inventory == null
                || Session.Phase != LevelPhase.Night || HeistState.Instance.LoadoutFromPlan)
            {
                enabled = false;
                return;
            }

            foreach (ToolDef tool in inventory.Loadout) picked.Add(tool.id);
            IsOpen = true;
            controller.Frozen = true;
            FreeCursor();
        }

        void Update()
        {
            if (!IsOpen) return;

            // A scripted source can take over after Start (tests, replays). It has no use for the panel.
            if (!(controller.InputSource is KeyboardMouseInput))
            {
                Close();
                return;
            }

            // The keyboard source re-locks the cursor on a click; the panel needs it free.
            FreeCursor();
        }

        static void FreeCursor() => KeyboardMouseInput.SetCursorLocked(false);

        void OnGUI()
        {
            if (!IsOpen) return;
            if (heading == null)
            {
                heading = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter, fontSize = 34, fontStyle = FontStyle.Bold };
                body = new GUIStyle(GUI.skin.label) { fontSize = 16, wordWrap = true, alignment = TextAnchor.MiddleLeft };
                button = new GUIStyle(GUI.skin.button) { fontSize = 20 };
            }

            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            float width = Screen.width / scale;
            float height = Screen.height / scale;
            Fill(new Rect(0f, 0f, width, height), new Color(0f, 0f, 0f, 0.85f));

            float left = width * 0.5f - 300f;
            GUI.Label(new Rect(left, 60f, 600f, 50f), "LOADOUT", heading);

            int used = Inventory.SlotsUsed(picked);
            GUI.Label(new Rect(left, 116f, 600f, 28f), $"Slots {used} / {ToolCatalog.SlotBudget}", body);

            float rowY = 150f;
            foreach (ToolDef tool in ToolCatalog.All)
            {
                bool isPicked = picked.Contains(tool.id);
                bool fits = isPicked || used + tool.slots <= ToolCatalog.SlotBudget;
                GUI.enabled = fits;
                string label = (isPicked ? "[x] " : "[  ] ") + tool.name + "  (" + tool.slots + (tool.slots == 1 ? " slot)" : " slots)");
                if (GUI.Button(new Rect(left, rowY, 280f, 44f), label, button))
                {
                    if (isPicked) picked.Remove(tool.id);
                    else picked.Add(tool.id);
                }

                GUI.enabled = true;
                GUI.Label(new Rect(left + 296f, rowY, 304f, 44f), Descriptions[tool.id], body);
                rowY += 56f;
            }

            if (GUI.Button(new Rect(left + 200f, rowY + 24f, 200f, 52f), "Start", button)) Begin();
        }

        // The Start button. Public for automated runs that have no mouse.
        public void Confirm() => Begin();

        void Begin()
        {
            if (!inventory.SetLoadout(picked)) return;
            KeyboardMouseInput.SetCursorLocked(true);
            Close();
        }

        void Close()
        {
            IsOpen = false;
            controller.Frozen = false;
            enabled = false;
        }

        static void Fill(Rect rect, Color color)
        {
            Color previous = GUI.color;
            GUI.color = color;
            GUI.DrawTexture(rect, Texture2D.whiteTexture);
            GUI.color = previous;
        }
    }
}
