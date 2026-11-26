using System;
using UnityEngine;

namespace DryRun.Tutorial
{
    public enum HintRoute { Any, A, C }

    // One guidance rule (TUTORIAL_L1 3.1): when it applies, when its goal is met, how long the player may stall first,
    // what Oskar says and what that asks for. Data: HintTable builds the rules, Guidance runs them.
    public sealed class HintRule
    {
        public string Id;
        public LevelPhase Phase;
        public int Beat;                                 // lower beats are earlier in the phase
        public HintRoute Route = HintRoute.Any;
        public Func<WorldView, bool> When = _ => true;
        public Func<WorldView, bool> Done = _ => false;
        public float Stall;                              // seconds without progress before it may fire
        public bool Danger;
        public bool DoneOnShow;                          // its goal is to have been said once (the phase openers)
        public bool Transient;                           // a timed cue: withdrawn as soon as When stops holding
        public Func<WorldView, string> Line;
        public Func<WorldView, string[]> Requires;       // the intel ids the line names
        public Func<WorldView, string> Focus;            // the plan board ring
        public Func<WorldView, GuidanceAction> Action;
        public int MaxRepeats = 2;
        public bool Settles = true;                      // its goal met marks every earlier beat of the phase done

        public override string ToString() => Id;
    }
}