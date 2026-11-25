using System;
using System.Collections.Generic;
using UnityEngine;

namespace DryRun.Heist
{
    // What the player decided at the plan board. The night run is set up from this and from nothing else.
    [Serializable]
    public sealed class Plan
    {
        public string entryId;                                   // id of a known Entry record
        public string getawayId;                                 // id of a known Getaway record
        public List<ToolId> loadout = new List<ToolId>();
        public List<Vector3> route = new List<Vector3>();        // drawn on the board, in world space
    }

    // GDD section 12. Tune here only. A stub until the economy lands in M5.
    public static class PlanRules
    {
        public const int Budget = 4000;

        public static int ToolCost(ToolId id)
        {
            switch (id)
            {
                case ToolId.LockPick: return 400;
                case ToolId.Crowbar: return 300;
                case ToolId.GlassCutter: return 600;
                case ToolId.Drill: return 2200;
                default: return 0;
            }
        }

        // getawayCost comes from the chosen GetawaySpot; the Getaway record carries it in its facts.
        public static int Cost(Plan plan, int getawayCost)
        {
            int cost = getawayCost;
            foreach (ToolId id in plan.loadout) cost += ToolCost(id);
            return cost;
        }
    }
}
