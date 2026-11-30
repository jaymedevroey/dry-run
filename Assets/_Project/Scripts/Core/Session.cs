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
        // The scene Load loads. A level's HeistState sets it to its own scene when it wakes (M6-L1), so the day visit, the
        // plan board and the night stay in the level they started in; Begin puts back the default for a fresh run.
        public const string DefaultLevel = "Jeweller";
        public static string Level = DefaultLevel;
        public static LevelPhase Phase = LevelPhase.Day;
        public static Intel Intel = new Intel();
        public static Plan Plan;     // null: the night run uses the level's own spawn, van and the loadout screen
        // How hot the shop is on the player (GDD 13.8): raised by being thrown out, a card missed at closing and how a
        // night ended; capped at EscalationRules.HeatCap; kept over a retry (another night at the same shop).
        public static int Heat;

        // Day preparations: ids of the locks the player left unlatched on his last visit and nobody locks at closing.
        public static readonly HashSet<string> Unlatched = new HashSet<string>();

        // M4 contract (M4.14, escalation package): ids of key cards the player took by day. They are in his pocket at
        // night; staff notice the ones marked noticedAtClosing at closing (GDD 13.9).
        public static readonly HashSet<string> DayCards = new HashSet<string>();

        // Day cards already missed at a closing: a card is missed once, not again at every later closing.
        static readonly HashSet<string> MissedCards = new HashSet<string>();

        // A fresh game starts with the day visit, also when the editor enters play mode without a domain reload.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void FreshGame() => Begin(LevelPhase.Day);

        // A fresh run starting in the given phase. Tests call this before they load the level.
        public static void Begin(LevelPhase phase)
        {
            Phase = phase;
            Level = DefaultLevel;
            Intel = new Intel();
            Plan = null;
            Heat = 0;
            Unlatched.Clear();
            DayCards.Clear();
            MissedCards.Clear();
        }

        public static void AddHeat(int amount) => Heat = Mathf.Clamp(Heat + amount, 0, EscalationRules.HeatCap);

        // Loads the level in the given phase. Intel, plan and heat carry over. Every night is preceded by a closing:
        // the one after the day visit, or, for a retry or a later night, the shop closing again at the heat it has now.
        public static void Load(LevelPhase phase)
        {
            if (Phase == LevelPhase.Day && phase != LevelPhase.Day) NoteDayPreparations();
            if (phase == LevelPhase.Night) CheckAtClosing();
            Phase = phase;
            SceneManager.LoadScene(Level);
        }

        // The shop closes. The manager collects the spare cards and misses a taken one (GDD 13.9); staff lock the doors
        // they use, and nobody checks a hatch or a window latch unless the shop is on edge. A mechanical lock the
        // player opened from inside by day therefore stays open at night unless it is checked at closing.
        // The last visit is the one that counts.
        static void NoteDayPreparations()
        {
            foreach (KeyCard card in Object.FindObjectsByType<KeyCard>(FindObjectsInactive.Include))
                if (card.noticedAtClosing && DayCards.Contains(card.Id) && MissedCards.Add(card.Id))
                    AddHeat(EscalationRules.HeatDayCardMissing);

            Unlatched.Clear();
            foreach (Lock padlock in Object.FindObjectsByType<Lock>(FindObjectsInactive.Include))
                if (padlock.oneSided && !padlock.openByDay && !padlock.checkedAtClosing && !padlock.IsLocked && !padlock.WasForced)
                    Unlatched.Add(padlock.Id);
            CheckAtClosing();
        }

        // GDD 13.8: from heat 1 the closing check covers every opening, so nothing unlatched by day survives.
        static void CheckAtClosing()
        {
            if (Heat >= EscalationRules.HeatCheckEverything) Unlatched.Clear();
        }
    }
}
