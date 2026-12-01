using System;
using DryRun.Player;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace DryRun.Level
{
    // M6-L1: puts the player on the day or night start of the JSON at load (the night start when the plan names no
    // entry; HeistState puts him at the planned entry). Dev keys: F2 switches day and night light where he stands (light
    // only; with a mission it is off, or in admin mode loads the other phase), F3 puts him back on the start of the
    // current phase. In a scene without a
    // HeistState (an older build) it is the plain grey-box walk.
    [DefaultExecutionOrder(-1100)]
    public sealed class L1Walk : MonoBehaviour
    {
        public const string SceneName = "L1";

        public Vector3 dayStart, nightStart;
        public float dayYaw, nightYaw;
        public float farClip = 450f;
        public PhaseLighting lighting;

        bool mission;

        void Awake()
        {
            mission = FindAnyObjectByType<DryRun.Heist.HeistState>(FindObjectsInactive.Include) != null;
            // Without a mission the plan board phase has no meaning: the walk is by day or by night.
            if (!mission && Session.Phase == LevelPhase.Planning) Session.Phase = LevelPhase.Night;
        }

        void Start()
        {
            ApplyFog();
            FirstPersonController player = FindAnyObjectByType<FirstPersonController>();
            if (player == null) return;
            bool planned = Session.Phase == LevelPhase.Night && Session.Plan != null && !string.IsNullOrEmpty(Session.Plan.entryId);
            if (!(mission && planned)) PlaceAtStart(player);
            foreach (Camera view in player.GetComponentsInChildren<Camera>(true)) view.farClipPlane = Mathf.Max(view.farClipPlane, farClip);
        }

        public void PlaceAtStart(FirstPersonController player)
        {
            bool day = Session.Phase == LevelPhase.Day;
            player.Teleport(day ? dayStart : nightStart, day ? dayYaw : nightYaw);
        }

        void Update()
        {
            Keyboard keyboard = Keyboard.current;
            if (keyboard == null) return;
            if (keyboard.f2Key.wasPressedThisFrame) SwitchPhase();
            if (keyboard.f3Key.wasPressedThisFrame)
            {
                FirstPersonController player = FindAnyObjectByType<FirstPersonController>();
                if (player != null) PlaceAtStart(player);
            }
        }

        // Day and night light without a reload: nothing else in the grey-box depends on the phase.
        public void SwitchPhase()
        {
            // With a mission the phase is the mission's (people, guard, alarm): F2 is off, except in admin mode, where it
            // loads the other phase of the level and keeps the player where he stands.
            if (mission)
            {
                if (Admin.On) AdminMode.LoadPhaseInPlace(Session.Phase == LevelPhase.Day ? LevelPhase.Night : LevelPhase.Day);
                return;
            }

            Session.Phase = Session.Phase == LevelPhase.Day ? LevelPhase.Night : LevelPhase.Day;
            if (lighting != null)
            {
                lighting.ApplyLights();
                lighting.ApplySky();
                ApplyFog();
            }
            // The art's own state (materials, lamps, probes, post) follows the phase too, after the grey-box lights.
            L1ArtLighting art = FindAnyObjectByType<L1ArtLighting>();
            if (art != null) art.Apply(art.ResolveDay());
        }

        // The haze takes the phase's sky colour.
        void ApplyFog()
        {
            if (lighting != null) RenderSettings.fogColor = lighting.Sky;
        }
    }

    // M6-L1 dev switch: "-level L1" on the command line starts the game in the L1 grey-box instead of the Jeweller,
    // "-phase day" or "-phase night" picks the light (default: day, as a fresh game). In the editor the Dry Run > Play L1
    // menu items leave the phase in SessionState for one play session. Without either, nothing changes.
    public static class DevLaunch
    {
        public const string EditorPhaseKey = "DryRun.DevLaunch.L1Phase";

        static bool switchScene;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Read()
        {
            switchScene = false;
            string[] args = Environment.GetCommandLineArgs();
            string level = Argument(args, "-level"), phase = Argument(args, "-phase");
#if UNITY_EDITOR
            string editorPhase = UnityEditor.SessionState.GetString(EditorPhaseKey, "");
            UnityEditor.SessionState.EraseString(EditorPhaseKey);
            if (editorPhase.Length > 0) phase = editorPhase;
#endif
            if (phase != null) Session.Begin(string.Equals(phase, "night", StringComparison.OrdinalIgnoreCase) ? LevelPhase.Night : LevelPhase.Day);
            if (string.Equals(level, L1Walk.SceneName, StringComparison.OrdinalIgnoreCase))
            {
                Session.Level = L1Walk.SceneName;
                switchScene = true;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Switch()
        {
            if (!switchScene || SceneManager.GetActiveScene().name == L1Walk.SceneName) return;
            switchScene = false;
            SceneManager.LoadScene(L1Walk.SceneName);
        }

        static string Argument(string[] args, string name)
        {
            for (int i = 0; i < args.Length - 1; i++)
                if (string.Equals(args[i], name, StringComparison.OrdinalIgnoreCase)) return args[i + 1];
            return null;
        }
    }
}
