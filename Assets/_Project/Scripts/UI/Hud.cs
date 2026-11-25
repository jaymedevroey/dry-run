using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.UI
{
    // Placeholder IMGUI overlay: crosshair, interact prompt and current room name.
    public sealed class Hud : MonoBehaviour
    {
        FirstPersonController controller;
        Interactor interactor;
        GUIStyle centered;
        GUIStyle corner;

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
            }

            float x = Screen.width * 0.5f;
            float y = Screen.height * 0.5f;
            GUI.Label(new Rect(x - 20f, y - 16f, 40f, 32f), "+", centered);

            if (!string.IsNullOrEmpty(interactor.Prompt))
                GUI.Label(new Rect(x - 250f, y + 40f, 500f, 32f), "[E] " + interactor.Prompt, centered);

            RoomVolume room = RoomVolume.At(controller.transform.position);
            if (room != null) GUI.Label(new Rect(16f, 12f, 500f, 30f), room.roomName, corner);
        }
    }
}
