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

        public Plan Copy() => new Plan
        {
            entryId = entryId,
            getawayId = getawayId,
            loadout = new List<ToolId>(loadout ?? new List<ToolId>()),
            route = new List<Vector3>(route ?? new List<Vector3>()),
        };
    }

    // GDD section 12. Tune here only. A stub until the economy lands in M5.
    public static class PlanRules
    {
        public const int Budget = 4000;
        public const string PriceWord = "price";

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

        // The total for a plan against what the player knows: the tools plus the price of the chosen getaway spot,
        // or nothing for the spot while none is chosen or its price is unreadable.
        public static int Cost(Plan plan, Intel intel)
        {
            if (plan == null) return 0;
            IntelRecord getaway = intel != null ? intel.Get(plan.getawayId) : null;
            int price = getaway != null && getaway.kind == IntelKind.Getaway && TryGetawayCost(getaway, out int read) ? read : 0;
            return plan.loadout != null ? Cost(plan, price) : price;
        }

        // The parse rule for a Getaway record: its facts hold the word "price" followed by the amount in whole euros,
        // digits with optional thousands commas and an optional euro sign, e.g. "price 1,500" or "price: €0".
        // Anything else around it is ignored. No price word, or no digits after it: the price is not known.
        public static bool TryGetawayCost(IntelRecord getaway, out int cost)
        {
            cost = 0;
            string facts = getaway != null ? getaway.facts : null;
            if (string.IsNullOrEmpty(facts)) return false;
            int at = facts.IndexOf(PriceWord, StringComparison.OrdinalIgnoreCase);
            if (at < 0) return false;
            int i = at + PriceWord.Length;
            while (i < facts.Length && (facts[i] == ' ' || facts[i] == ':' || facts[i] == '€')) i++;
            bool any = false;
            long value = 0;
            for (; i < facts.Length; i++)
            {
                char c = facts[i];
                if (c >= '0' && c <= '9')
                {
                    value = value * 10 + (c - '0');
                    any = true;
                    if (value > int.MaxValue) return false;
                }
                else if (c == ',' && any && i + 1 < facts.Length && char.IsDigit(facts[i + 1])) continue;
                else break;
            }

            if (!any) return false;
            cost = (int)value;
            return true;
        }

        // Every reason the plan cannot be started, in the order the board lists them. Empty: the plan is valid.
        public static List<string> Problems(Plan plan, Intel intel)
        {
            var problems = new List<string>();
            if (plan == null)
            {
                problems.Add("There is no plan.");
                return problems;
            }

            CheckChoice(plan.entryId, IntelKind.Entry, intel, "Pick an entry: the night starts outside it.", "an entry", problems);
            IntelRecord getaway = CheckChoice(plan.getawayId, IntelKind.Getaway, intel, "Pick a getaway spot: the van waits there.",
                "a getaway spot", problems);
            if (getaway != null && !TryGetawayCost(getaway, out _)) problems.Add($"The price of {getaway.label} is not known.");

            List<ToolId> loadout = plan.loadout ?? new List<ToolId>();
            var seen = new HashSet<ToolId>();
            int slots = 0;
            foreach (ToolId id in loadout)
            {
                ToolDef tool = ToolCatalog.Get(id);
                if (tool == null)
                {
                    problems.Add($"{id} is not a tool you can take.");
                    continue;
                }

                if (!seen.Add(id)) problems.Add($"{tool.name} is in the loadout twice.");
                slots += tool.slots;
            }

            if (slots > ToolCatalog.SlotBudget) problems.Add($"The loadout takes {slots} slots; you can carry {ToolCatalog.SlotBudget}.");

            int cost = Cost(plan, intel);
            if (cost > Budget)
                problems.Add($"The plan costs {HeistState.Money(cost)}: {HeistState.Money(cost - Budget)} over the {HeistState.Money(Budget)} budget.");
            return problems;
        }

        public static bool Valid(Plan plan, Intel intel, out string problem)
        {
            List<string> problems = Problems(plan, intel);
            problem = problems.Count > 0 ? problems[0] : null;
            return problems.Count == 0;
        }

        static IntelRecord CheckChoice(string id, IntelKind kind, Intel intel, string missing, string what, List<string> problems)
        {
            if (string.IsNullOrEmpty(id))
            {
                problems.Add(missing);
                return null;
            }

            IntelRecord record = intel != null ? intel.Get(id) : null;
            if (record == null)
            {
                problems.Add($"The chosen {what.Substring(what.IndexOf(' ') + 1)} is not in your intel: you have not seen it.");
                return null;
            }

            if (record.kind != kind)
            {
                problems.Add($"{record.label} is not {what}.");
                return null;
            }

            return record;
        }
    }
}
