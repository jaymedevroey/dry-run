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
        GUIStyle centered;
        GUIStyle corner;
        GUIStyle right;
        GUIStyle title;

        void Awake()
        {
            controller = GetComponent<FirstPersonController>();
            interactor = GetComponent<Interactor>();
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

            GUI.Label(new Rect(x - 20f, y - 16f, 40f, 32f), "+", centered);
            if (!string.IsNullOrEmpty(interactor.Prompt))
                GUI.Label(new Rect(x - 300f, y + 40f, 600f, 32f), "[E] " + interactor.Prompt, centered);

            RoomVolume room = RoomVolume.At(controller.transform.position);
            if (room != null) GUI.Label(new Rect(16f, 12f, 300f, 30f), room.roomName, corner);
            if (heist == null) return;

            string status = "Loot " + HeistState.Money(heist.Loot) + " / " + HeistState.Money(heist.lootTotal);
            if (!heist.PowerOn) status += "\nPOWER OUT";
            GUI.Label(new Rect(width - 316f, 12f, 300f, 60f), status, right);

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

        static void Fill(Rect rect, Color color)
        {
            Color previous = GUI.color;
            GUI.color = color;
            GUI.DrawTexture(rect, Texture2D.whiteTexture);
            GUI.color = previous;
        }
    }
}
