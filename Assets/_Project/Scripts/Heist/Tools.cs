using System.Collections.Generic;

namespace DryRun.Heist
{
    public enum ToolId { LockPick, Crowbar, Drill, GlassCutter }

    public sealed class ToolDef
    {
        public ToolId id;
        public string name;
        public int slots;
        public float[] secondsPerTier;   // index 1..3; 0 means the tool cannot open that tier
        public float glazingSeconds;     // 0 means it cannot cut glazing
        public float noiseRadius;
        public bool continuousNoise;     // true: emitted every half second while working; false: one burst on completion
        public bool forces;              // true: leaves visible damage (a broken lock, a hole in the glass); false: leaves it intact

        public float SecondsFor(int tier) => tier >= 1 && tier < secondsPerTier.Length ? secondsPerTier[tier] : 0f;
    }

    // GDD section 8. Tune here only.
    public static class ToolCatalog
    {
        public const int SlotBudget = 4;

        static readonly ToolDef[] all =
        {
            new ToolDef { id = ToolId.LockPick, name = "Lock pick", slots = 1, secondsPerTier = new[] { 0f, 6f, 14f, 0f }, noiseRadius = 1f, continuousNoise = true },
            new ToolDef { id = ToolId.Crowbar, name = "Crowbar", slots = 2, secondsPerTier = new[] { 0f, 2f, 5f, 0f }, glazingSeconds = 1.5f, noiseRadius = 12f, forces = true },
            new ToolDef { id = ToolId.Drill, name = "Drill", slots = 3, secondsPerTier = new[] { 0f, 0f, 0f, 45f }, noiseRadius = 10f, continuousNoise = true, forces = true },
            new ToolDef { id = ToolId.GlassCutter, name = "Glass cutter", slots = 1, secondsPerTier = new[] { 0f, 0f, 0f, 0f }, glazingSeconds = 8f, noiseRadius = 2f, continuousNoise = true, forces = true },
        };

        public static IReadOnlyList<ToolDef> All => all;

        public static ToolDef Get(ToolId id)
        {
            foreach (ToolDef tool in all)
                if (tool.id == id) return tool;
            return null;
        }
    }
}
