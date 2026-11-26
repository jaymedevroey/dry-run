using DryRun.Heist;
using UnityEngine;

namespace DryRun.Tutorial
{
    // M6.12 (TDD 8e.5): what a guidance line asks the player to do, machine-readable for the acceptance bot and the
    // plan board highlight (TUTORIAL_L1 3.3).
    public enum GuidanceVerb { None, LookAround, Go, Study, Tailgate, Leave, Choose, Toggle, Start, Hold, Use, WaitClear, Hide, Run }

    public readonly struct GuidanceAction
    {
        public readonly GuidanceVerb Verb;
        public readonly string IntelId;     // a record in Session.Intel, or null
        public readonly Vector3? Point;     // public knowledge (an outside anchor) or a point derived from a known record
        public readonly ToolId? Tool;

        public GuidanceAction(GuidanceVerb verb, string intelId = null, Vector3? point = null, ToolId? tool = null)
        {
            Verb = verb;
            IntelId = intelId;
            Point = point;
            Tool = tool;
        }

        public override string ToString() =>
            Verb + (IntelId != null ? " " + IntelId : "") + (Point.HasValue ? $" ({Point.Value.x:0.00}, {Point.Value.z:0.00})" : "") + (Tool.HasValue ? " " + Tool.Value : "");
    }

    // One line Oskar says. Published by Guidance.Current; never changed after it is shown.
    public sealed class GuidanceLine
    {
        public const string Oskar = "Oskar";

        public string RuleId;
        public string Speaker = Oskar;
        public string Text;
        public string[] Requires = new string[0];   // the intel ids the text names
        public GuidanceAction Action;
        public float ShownAt;                       // Guidance clock (game seconds since the scene's director started)
        public string Focus;                        // the record the plan board rings, or null
        public bool Danger;
    }
}