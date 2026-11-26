using DryRun.Player;
using UnityEngine;

namespace DryRun.UI
{
    // Applies GameOptions.MouseSensitivity to the controller (TDD 8e.5): at start and whenever the options change.
    [PlayerPart(101)]
    public sealed class OptionsBinding : MonoBehaviour
    {
        FirstPersonController controller;

        void Awake()
        {
            controller = GetComponent<FirstPersonController>();
            if (controller == null) enabled = false;
        }

        void OnEnable()
        {
            GameOptions.Changed += Apply;
            Apply();
        }

        void OnDisable() => GameOptions.Changed -= Apply;

        void Apply()
        {
            if (controller != null) controller.lookSensitivity = GameOptions.MouseSensitivity;
        }
    }
}