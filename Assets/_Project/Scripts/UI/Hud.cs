using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.UI
{
    // Placeholder IMGUI overlay: crosshair, prompt, room name, awareness, loot, alarm and the end screen.
    public sealed class Hud : MonoBehaviour
    {
        FirstPersonController controller;
        Interactor interactor;
        Inventory inventory;
        LoadoutScreen loadoutScreen;
        GUIStyle centered;
        GUIStyle corner;
        GUIStyle right;
        GUIStyle title;

        void Awake()
        {
            controller = GetComponent<FirstPersonController>();
            interactor = GetComponent<Interactor>();
            inventory = GetComponent<Inventory>();
            loadoutScreen = GetComponent<LoadoutScreen>();
        }

        void OnGUI()
        {
            if (centered == null)
            {
                centered = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter, fontSize = 20 };
                corner = new GUIStyle(GUI.skin.label) { fontSize = 18 };
                right = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.UpperRight, fontSize = 18 };
                title = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter, fontSize = 44, fontStyle = FontStyle.Bold };
            }

            // Laid out for 1280x720 and scaled to the real height, so 1080p and 720p look the same.
            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            float width = Screen.width / scale;
            float height = Screen.height / scale;
            float x = width * 0.5f;
            float y = height * 0.5f;
            HeistState heist = HeistState.Instance;

            if (heist != null && heist.Current == HeistState.Phase.Ended)
            {
                Fill(new Rect(0f, 0f, width, height), new Color(0f, 0f, 0f, 0.75f));
                GUI.Label(new Rect(0f, y - 110f, width, 60f), heist.Won ? "HEIST COMPLETE" : "HEIST FAILED", title);
                GUI.Label(new Rect(x - 400f, y - 30f, 800f, 64f), heist.Outcome, centered);
                GUI.Label(new Rect(0f, y + 50f, width, 32f), "Press R to try again", centered);
                return;
            }

            if (loadoutScreen != null && loadoutScreen.IsOpen) return;

            GUI.Label(new Rect(x - 20f, y - 16f, 40f, 32f), "+", centered);
            if (!string.IsNullOrEmpty(interactor.Prompt))
                GUI.Label(new Rect(x - 300f, y + 40f, 600f, 32f), "[E] " + interactor.Prompt, centered);

            DrawHold(x, y);
            DrawLoadoutStrip(x, height);

            RoomVolume room = RoomVolume.At(controller.transform.position);
            if (room != null) GUI.Label(new Rect(16f, 12f, 300f, 30f), room.roomName, corner);
            if (heist == null) return;

            string status = "Loot " + HeistState.Money(heist.Loot) + " / " + HeistState.Money(heist.lootTotal);
            if (inventory != null)
            {
                status += "\nLoad " + inventory.Load.ToString("0.#") + " (speed " + Mathf.RoundToInt(inventory.SpeedMultiplier * 100f) + "%)";
                status += inventory.KeyLevel > 0 ? "\nKey card level " + inventory.KeyLevel : "\nNo key card";
            }

            if (!heist.PowerOn) status += "\nPOWER OUT";
            GUI.Label(new Rect(width - 316f, 12f, 300f, 110f), status, right);

            float awareness = heist.Awareness;
            if (awareness > 0.01f && heist.Current == HeistState.Phase.Stealth)
            {
                var bar = new Rect(x - 150f, 20f, 300f, 14f);
                Fill(bar, new Color(0f, 0f, 0f, 0.6f));
                Fill(new Rect(bar.x, bar.y, bar.width * awareness, bar.height), Color.Lerp(Color.yellow, Color.red, awareness));
                GUI.Label(new Rect(x - 150f, 36f, 300f, 28f), "SEEN", centered);
            }

            if (heist.Current == HeistState.Phase.Alarm)
            {
                Fill(new Rect(x - 260f, 14f, 520f, 64f), new Color(0.6f, 0f, 0f, 0.8f));
                GUI.Label(new Rect(x - 260f, 14f, 520f, 34f), $"ALARM - police in {Mathf.CeilToInt(heist.PoliceTimer)} s", centered);
                GUI.Label(new Rect(x - 260f, 44f, 520f, 30f), heist.AlarmReason + " Get to the van.", centered);
            }
        }

        // Hold progress under the crosshair prompt, and how far the work carries. Release or look away to cancel.
        // The interactable owns the whole prompt text ("Hold E: Lock pick (6 s)").
        void DrawHold(float x, float y)
        {
            if (string.IsNullOrEmpty(interactor.HoldPrompt)) return;
            GUI.Label(new Rect(x - 300f, y + 74f, 600f, 30f), interactor.HoldPrompt, centered);
            var bar = new Rect(x - 120f, y + 108f, 240f, 12f);
            Fill(bar, new Color(0f, 0f, 0f, 0.6f));
            if (interactor.IsHolding)
                Fill(new Rect(bar.x, bar.y, bar.width * interactor.HoldProgress, bar.height), new Color(0.95f, 0.8f, 0.2f));

            ToolDef tool = inventory != null ? inventory.Equipped : null;
            if (tool == null) return;
            string reach = tool.noiseRadius.ToString("0", System.Globalization.CultureInfo.InvariantCulture);
            GUI.Label(new Rect(x - 300f, y + 124f, 600f, 26f),
                tool.continuousNoise ? $"Heard within {reach} m while you work" : $"One burst heard within {reach} m when it gives",
                centered);
        }

        // Bottom centre: one cell per loadout slot, the equipped tool highlighted.
        void DrawLoadoutStrip(float x, float height)
        {
            if (inventory == null || inventory.Loadout.Count == 0) return;
            const float cell = 140f;
            const float gap = 6f;
            int count = inventory.Loadout.Count;
            float startX = x - (count * cell + (count - 1) * gap) * 0.5f;
            for (int i = 0; i < count; i++)
            {
                ToolDef tool = inventory.Loadout[i];
                bool equipped = inventory.Equipped == tool;
                var rect = new Rect(startX + i * (cell + gap), height - 64f, cell, 44f);
                Fill(rect, equipped ? new Color(0.95f, 0.8f, 0.2f, 0.85f) : new Color(0f, 0f, 0f, 0.6f));
                var text = new GUIStyle(corner) { alignment = TextAnchor.MiddleCenter, fontSize = 16 };
                text.normal.textColor = equipped ? Color.black : Color.white;
                GUI.Label(rect, (i + 1) + "  " + tool.name, text);
            }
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
