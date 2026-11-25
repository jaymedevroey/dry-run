using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.UI
{
    // Placeholder IMGUI overlay, by Session.Phase.
    // Day: crosshair, prompt, room and zone, the warning with its countdown and witness, the outcome of the visit, and a
    //      short "Learned" line for each new piece of intel. Planning: nothing (the plan board owns the screen).
    // Night: crosshair, prompt, room name, awareness, loot, alarm and the end screen.
    public sealed class Hud : MonoBehaviour
    {
        public float learnedSeconds = 3f;

        // What the day HUD shows, kept as text so it can be checked without drawing.
        public string ZoneLabel { get; private set; }
        public string WarningLine { get; private set; }
        public string LearnedLine { get; private set; }
        public bool ShowsGameplay => Session.Phase != LevelPhase.Planning;

        // The intel store the Learned line listens to. Session.Begin replaces Session.Intel; this follows it.
        public Intel ListeningTo { get; private set; }

        float learnedTimer;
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

        void OnEnable() => Listen(Session.Intel);

        void OnDisable() => Listen(null);

        void Update()
        {
            if (ListeningTo != Session.Intel) Listen(Session.Intel);

            if (learnedTimer > 0f)
            {
                learnedTimer -= Time.deltaTime;
                if (learnedTimer <= 0f) LearnedLine = null;
            }

            ZoneLabel = null;
            WarningLine = null;
            if (Session.Phase != LevelPhase.Day) return;

            ZoneLabel = ZoneName(Recon.ZoneOf(controller.transform.position));
            Recon recon = Recon.Instance;
            if (recon != null && recon.Current == Recon.State.Warned)
                WarningLine = $"Staff only. Back to a public area in {Mathf.CeilToInt(recon.WarnTimer)} s\nSeen by {Witness(recon)}";
        }

        void Listen(Intel intel)
        {
            if (ListeningTo == intel) return;
            if (ListeningTo != null) ListeningTo.Learned -= OnLearned;
            ListeningTo = intel;
            if (ListeningTo != null) ListeningTo.Learned += OnLearned;
        }

        void OnLearned(IntelRecord record)
        {
            LearnedLine = "Learned: " + (string.IsNullOrEmpty(record.label) ? record.kind.ToString() : record.label);
            learnedTimer = learnedSeconds;
        }

        public static string ZoneName(ZoneAccess zone)
        {
            switch (zone)
            {
                case ZoneAccess.Staff: return "Staff only";
                case ZoneAccess.Secure: return "Restricted";
                default: return "Public";
            }
        }

        static string Witness(Recon recon) => string.IsNullOrEmpty(recon.LastWitness) ? "someone" : recon.LastWitness;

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
            if (!ShowsGameplay) return;
            if (Session.Phase == LevelPhase.Day)
            {
                DrawDay(heist, x, y, width, height);
                return;
            }

            if (heist != null && heist.Current == HeistState.Phase.Ended)
            {
                Fill(new Rect(0f, 0f, width, height), new Color(0f, 0f, 0f, 0.75f));
                GUI.Label(new Rect(0f, y - 110f, width, 60f), heist.Won ? "HEIST COMPLETE" : "HEIST FAILED", title);
                GUI.Label(new Rect(x - 400f, y - 30f, 800f, 64f), heist.Outcome, centered);
                GUI.Label(new Rect(0f, y + 50f, width, 32f), "R  try the night again with the same plan", centered);
                GUI.Label(new Rect(0f, y + 84f, width, 32f), "P  back to the plan board", centered);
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

            DrawLearned(height);
            if (heist.Current == HeistState.Phase.Alarm)
            {
                Fill(new Rect(x - 260f, 14f, 520f, 64f), new Color(0.6f, 0f, 0f, 0.8f));
                GUI.Label(new Rect(x - 260f, 14f, 520f, 34f), $"ALARM - police in {Mathf.CeilToInt(heist.PoliceTimer)} s", centered);
                GUI.Label(new Rect(x - 260f, 44f, 520f, 30f), heist.AlarmReason + " Get to the van.", centered);
            }
        }

        void DrawDay(HeistState heist, float x, float y, float width, float height)
        {
            Recon recon = Recon.Instance;
            if (recon != null && recon.Over)
            {
                Fill(new Rect(0f, 0f, width, height), new Color(0f, 0f, 0f, 0.75f));
                bool ejected = recon.Current == Recon.State.Ejected;
                GUI.Label(new Rect(0f, y - 110f, width, 60f), ejected ? "THROWN OUT" : "VISIT OVER", title);
                string outcome = ejected
                    ? $"{Witness(recon)} caught you where customers do not go. Heat {Session.Heat}."
                    : "You left the shop.";
                GUI.Label(new Rect(x - 400f, y - 30f, 800f, 64f), outcome + "\nEverything you learned is kept.", centered);
                if (heist != null && heist.ReconOutcomeTimer > 0f)
                    GUI.Label(new Rect(0f, y + 50f, width, 32f), $"Plan board in {Mathf.CeilToInt(heist.ReconOutcomeTimer)} s", centered);
                return;
            }

            GUI.Label(new Rect(x - 20f, y - 16f, 40f, 32f), "+", centered);
            if (!string.IsNullOrEmpty(interactor.Prompt))
                GUI.Label(new Rect(x - 300f, y + 40f, 600f, 32f), "[E] " + interactor.Prompt, centered);

            RoomVolume room = RoomVolume.At(controller.transform.position);
            string place = room != null ? room.roomName + "\n" : "";
            GUI.Label(new Rect(16f, 12f, 300f, 56f), place + ZoneLabel, corner);

            if (heist != null && ZoneLabel != ZoneName(ZoneAccess.Public))
            {
                float awareness = heist.Awareness;
                if (awareness > 0.01f && WarningLine == null)
                {
                    var bar = new Rect(x - 150f, 20f, 300f, 14f);
                    Fill(bar, new Color(0f, 0f, 0f, 0.6f));
                    Fill(new Rect(bar.x, bar.y, bar.width * awareness, bar.height), Color.Lerp(Color.yellow, Color.red, awareness));
                    GUI.Label(new Rect(x - 150f, 36f, 300f, 28f), "SEEN", centered);
                }
            }

            if (WarningLine != null)
            {
                Fill(new Rect(x - 260f, 14f, 520f, 64f), new Color(0.7f, 0.45f, 0f, 0.85f));
                GUI.Label(new Rect(x - 260f, 14f, 520f, 64f), WarningLine, centered);
            }

            DrawLearned(height);
        }

        void DrawLearned(float height)
        {
            if (LearnedLine != null) GUI.Label(new Rect(16f, height - 92f, 500f, 28f), LearnedLine, corner);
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
