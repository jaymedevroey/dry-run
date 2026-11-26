using System.Collections.Generic;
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

        // Day preparations: ids of the locks the player left unlatched on his last visit and nobody locks at closing.
        public static readonly HashSet<string> Unlatched = new HashSet<string>();

        // M4 contract (M4.14, escalation package): ids of key cards the player took by day. They are in his pocket at
        // night; staff notice the ones marked noticedAtClosing at closing (GDD 13.9).
        public static readonly HashSet<string> DayCards = new HashSet<string>();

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
            Unlatched.Clear();
            DayCards.Clear();
        }

        // Loads the level in the given phase. Intel, plan and heat carry over.
        public static void Load(LevelPhase phase)
        {
            if (Phase == LevelPhase.Day && phase != LevelPhase.Day) NoteDayPreparations();
            Phase = phase;
            SceneManager.LoadScene(Level);
        }

        // The shop closes: staff lock the doors they use, nobody checks a hatch or a window latch. A mechanical lock
        // the player opened from inside by day therefore stays open at night unless it is checked at closing.
        // The last visit is the one that counts.
        static void NoteDayPreparations()
        {
            Unlatched.Clear();
            foreach (Lock padlock in Object.FindObjectsByType<Lock>(FindObjectsInactive.Include))
                if (padlock.oneSided && !padlock.openByDay && !padlock.checkedAtClosing && !padlock.IsLocked && !padlock.WasForced)
                    Unlatched.Add(padlock.Id);
        }
    }
}
