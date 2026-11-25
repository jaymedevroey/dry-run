using DryRun.Heist;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DryRun
{
    // Day: the shop is open and the player scouts it as a customer. Planning: the plan board. Night: the heist.
    public enum LevelPhase { Day, Planning, Night }

    // What survives a scene load: which phase to load, what was learned, what was planned.
    public static class Session
    {
        public static string Level = "Jeweller";
        public static LevelPhase Phase = LevelPhase.Day;
        public static Intel Intel = new Intel();
        public static Plan Plan;     // null: the night run uses the level's own spawn, van and the loadout screen
        public static int Heat;      // times thrown out of the shop; what it costs at night is decided in M4

        // A fresh game starts with the day visit, also when the editor enters play mode without a domain reload.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void FreshGame() => Begin(LevelPhase.Day);

        // A fresh run starting in the given phase. Tests call this before they load the level.
        public static void Begin(LevelPhase phase)
        {
            Phase = phase;
            Intel = new Intel();
            Plan = null;
            Heat = 0;
        }

        // Loads the level in the given phase. Intel, plan and heat carry over.
        public static void Load(LevelPhase phase)
        {
            Phase = phase;
            SceneManager.LoadScene(Level);
        }
    }
}
