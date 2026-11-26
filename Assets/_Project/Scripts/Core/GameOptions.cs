using System;
using UnityEngine;

namespace DryRun
{
    // M6 contract (TDD 8e.2): the player's options. The ui package binds them and calls Load once at boot.
    public static class GameOptions
    {
        const bool DefaultGuidance = true;
        const float DefaultMasterVolume = 0.8f;
        const float DefaultMouseSensitivity = 0.12f;   // FirstPersonController.lookSensitivity
        const string GuidanceKey = "dr.guidance", VolumeKey = "dr.volume", SensitivityKey = "dr.sensitivity";

        static bool guidance = DefaultGuidance;
        static float masterVolume = DefaultMasterVolume;
        static float mouseSensitivity = DefaultMouseSensitivity;

        public static bool Guidance
        {
            get => guidance;
            set => Apply(value, masterVolume, mouseSensitivity);
        }

        // 0..1; a value outside is clamped.
        public static float MasterVolume
        {
            get => masterVolume;
            set => Apply(guidance, value, mouseSensitivity);
        }

        public static float MouseSensitivity
        {
            get => mouseSensitivity;
            set => Apply(guidance, masterVolume, value);
        }

        // After any setter changed a value (once per call, not when the value was already set).
        public static event Action Changed;

        public static void ResetToDefaults() => Apply(DefaultGuidance, DefaultMasterVolume, DefaultMouseSensitivity);

        // A built player reads the saved options once, before the first scene (the editor and tests keep the defaults).
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Boot()
        {
            if (!Application.isEditor) Load();
        }

        // PlayerPrefs; called once at boot, never when Application.isBatchMode (tests and CI keep the defaults).
        public static void Load()
        {
            if (Application.isBatchMode) return;
            Apply(PlayerPrefs.GetInt(GuidanceKey, guidance ? 1 : 0) != 0,
                PlayerPrefs.GetFloat(VolumeKey, masterVolume),
                PlayerPrefs.GetFloat(SensitivityKey, mouseSensitivity));
        }

        public static void Save()
        {
            PlayerPrefs.SetInt(GuidanceKey, guidance ? 1 : 0);
            PlayerPrefs.SetFloat(VolumeKey, masterVolume);
            PlayerPrefs.SetFloat(SensitivityKey, mouseSensitivity);
            PlayerPrefs.Save();
        }

        static void Apply(bool newGuidance, float newVolume, float newSensitivity)
        {
            newVolume = Mathf.Clamp01(newVolume);
            bool changed = newGuidance != guidance || newVolume != masterVolume || newSensitivity != mouseSensitivity;
            guidance = newGuidance;
            masterVolume = newVolume;
            mouseSensitivity = newSensitivity;
            if (changed) Changed?.Invoke();
        }
    }
}
