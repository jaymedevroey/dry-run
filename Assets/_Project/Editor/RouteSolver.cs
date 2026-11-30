using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using DryRun.Heist;

namespace DryRun.EditorTools
{
    // Enumerates ways to reach every loot target against the lock graph.
    // Rooms and the outside are nodes; doors and traversal links are gates with a lock; key cards, the safe code
    // and the guard's card are node contents. A solution is (entry used, tools actually needed, cards and code used),
    // minimal in all three: removing anything from it makes the target unreachable.
    // Failures join the build's problem list; the full report goes to Builds/routes.txt.
    public static class RouteSolver
    {
        public sealed class LockSpec
        {
            public int tier = 1;
            public int keyLevel;
            public bool glazing;
            public bool laminated;    // laminated glazing: only a tool with glazing seconds that forces it (the crowbar)
            public bool codeOpens;
            public string freeFrom;   // one-sided lock: the node it opens from by hand; null holds both ways
        }

        // M4.13: the alarm zone on a gate (GDD 13.3). Contact: instant on opening (Z1, Z3, Z4). EntryDelay: the back
        // door's 30 s (Z2). ForcedDoor: a secure door opened after a tool (Z6). GlassBreak: a smashed pane (Z5).
        public enum Zone { None, Contact, EntryDelay, ForcedDoor, GlassBreak }

        public sealed class Gate
        {
            public string name, a, b;
            public LockSpec lockSpec;
            public bool entry;
            public bool oneWay;       // passable from a to b only (reaching through a smashed pane, into a showcase)
            public Zone zone;
        }

        public enum Origin { Night, Day }

        // Card of a level, the safe code or the alarm code, found in one room or on the guard (any room his route
        // crosses). Day resources (M4.13) are carried in from the visit: room null, held from the start.
        public sealed class Pickup
        {
            public string name, room;
            public bool onGuard;
            public int cardLevel;
            public bool grantsCode;
            public bool grantsAlarmCode;
            public string unlatches;  // a gate left ajar by day: open by hand at night, its zone omitted
            public bool powerRoute;   // battery fault plus the fuse box: the panel dies when the fuse box room is reached
            public Origin origin;
        }

        public sealed class Target
        {
            public string name, room;
            public int value;
            public string containerName;
            public LockSpec container;
            public bool seismic;      // Z7 on the container: drilling it trips a silent alarm
        }

        public sealed class Layout
        {
            public string start;
            public List<Gate> gates = new List<Gate>();
            public List<Pickup> pickups = new List<Pickup>();
            public List<string> guardRooms = new List<string>();
            public List<Target> targets = new List<Target>();
            public string fuseBoxRoom;
            public bool approachChecks;   // M4.13: fail on fewer than MinClasses per target and on a quiet blind full take
            // The level's prepared routes (GDD 13.12): null for the Jeweller's own (PreparedRoutes); L1 names its gates.
            public List<(string name, string entry, ToolId[] kit, Func<Pickup, bool> day)> prepared;
        }

        public sealed class Solution
        {
            public string entry;
            public int tools, resources;
            public float seconds;
            public List<ApproachClass> classes = new List<ApproachClass>();
        }

        public sealed class TargetResult
        {
            public Target target;
            public List<Solution> solutions = new List<Solution>();
            public int Distinct()
            {
                var seen = new HashSet<string>();
                foreach (Solution s in solutions) seen.Add(s.entry + "|" + s.tools);
                return seen.Count;
            }
        }

        public sealed class LoadoutResult
        {
            public int tools, take;
            public float[] seconds;
            public string[] entry;
        }

        public sealed class Analysis
        {
            public List<TargetResult> targets = new List<TargetResult>();
            public List<LoadoutResult> loadouts = new List<LoadoutResult>();
            public List<string> failures = new List<string>();
            public int totalValue;

            // M4.13: classes per target (index as targets), every quiet full take with Night resources only (blind),
            // and the best blind take that reaches the van with the panel never tripped.
            public List<SortedSet<ApproachClass>> classes = new List<SortedSet<ApproachClass>>();
            public List<Dictionary<ApproachClass, Solution>> classExamples = new List<Dictionary<ApproachClass, Solution>>();
            public List<Solution> quietBlindFullTakes = new List<Solution>();
            public List<(string name, Solution quiet)> prepared = new List<(string, Solution)>();
            public int blindReach, blindQuietTake;
        }

        public const int MinClasses = 3;

        const float Never = float.MaxValue;

        sealed class Graph
        {
            public string[] nodes;
            public Dictionary<string, int> index = new Dictionary<string, int>();
            public Gate[] gates;
            public int[] ga, gb, gateBit, gateFree;
            public LockSpec[] gateLock;
            public int start;
            public int[] entries;
            public Pickup[] pickups;
            public bool[][] pickupAt;
            public Target[] targets;
            public int[] targetNode, targetBit;
            public List<int> containerBits = new List<int>();
            public List<int> containerNode = new List<int>();
            public List<LockSpec> containerSpec = new List<LockSpec>();
            public List<bool> containerSeismic = new List<bool>();
            public int[] pickupNode;
            public int fuseBox = -1;
        }

        public static void Run(Layout layout, List<string> problems) => Run(layout, problems, "Builds/routes.txt");

        // M6-L1 proof: L1 writes its report beside its own audit (Builds/L1/routes.txt).
        public static void Run(Layout layout, List<string> problems, string reportPath)
        {
            System.Threading.Thread.CurrentThread.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
            Analysis analysis = Analyse(layout);
            problems.AddRange(analysis.failures);
            Directory.CreateDirectory(Path.GetDirectoryName(reportPath));
            File.WriteAllLines(reportPath, Report(layout, analysis));
        }

        public static Analysis Analyse(Layout layout)
        {
            Graph g = Compile(layout);
            var analysis = new Analysis();
            int toolCount = ToolCatalog.All.Count;
            int resourceCount = g.pickups.Length;
            int subsets = 1 << (toolCount + resourceCount);

            foreach (Target t in g.targets) analysis.totalValue += t.value;
            foreach (Target t in g.targets) analysis.targets.Add(new TargetResult { target = t });

            int[] entryRuns = g.entries.Length > 0 ? g.entries : new[] { -1 };
            foreach (int entry in entryRuns)
            {
                var solved = new bool[subsets][];
                for (int s = 0; s < subsets; s++)
                {
                    int tools = s & ((1 << toolCount) - 1);
                    if (Slots(tools) > ToolCatalog.SlotBudget) continue;
                    solved[s] = Closure(g, entry, tools, s >> toolCount);
                }

                for (int ti = 0; ti < g.targets.Length; ti++)
                for (int s = 0; s < subsets; s++)
                {
                    if (solved[s] == null || !solved[s][ti]) continue;
                    bool minimal = true;
                    if (s != 0)
                        for (int sub = (s - 1) & s; ; sub = (sub - 1) & s)
                        {
                            if (solved[sub] != null && solved[sub][ti]) { minimal = false; break; }
                            if (sub == 0) break;
                        }

                    if (!minimal) continue;
                    float seconds = Cheapest(g, entry, s & ((1 << toolCount) - 1), s >> toolCount)[ti];
                    var solution = new Solution
                    {
                        entry = entry >= 0 ? g.gates[entry].name : "(none)",
                        tools = s & ((1 << toolCount) - 1), resources = s >> toolCount, seconds = seconds,
                    };
                    foreach (ApproachClass c in Enum.GetValues(typeof(ApproachClass)))
                        if (Closure(g, entry, solution.tools, solution.resources, ti, 1 << (int)c)[ti]) solution.classes.Add(c);
                    analysis.targets[ti].solutions.Add(solution);
                }
            }

            foreach (TargetResult r in analysis.targets)
            {
                r.solutions.Sort((p, q) =>
                {
                    int c = string.CompareOrdinal(p.entry, q.entry);
                    return c != 0 ? c : p.tools != q.tools ? p.tools.CompareTo(q.tools) : p.resources.CompareTo(q.resources);
                });

                if (r.Distinct() < 2)
                    analysis.failures.Add($"Route solver: target '{r.target.name}' has {r.Distinct()} solution(s) differing in tool set or entry; need 2");
            }

            // M4.13: approach classes per target (GDD 13.10): a class counts when some entry and loadout, with any
            // resources, reaches the target with its innermost barrier defeated by a method of that class alone.
            // Minimal solutions are not enough: a card is never minimal where the entry's tool opens the door too.
            int everything = (1 << resourceCount) - 1;
            for (int ti = 0; ti < analysis.targets.Count; ti++)
            {
                TargetResult r = analysis.targets[ti];
                var classes = new SortedSet<ApproachClass>();
                var examples = new Dictionary<ApproachClass, Solution>();
                foreach (ApproachClass c in Enum.GetValues(typeof(ApproachClass)))
                    for (int loadout = 0; loadout < (1 << toolCount) && !classes.Contains(c); loadout++)
                    {
                        if (Slots(loadout) > ToolCatalog.SlotBudget) continue;
                        foreach (int entry in entryRuns)
                        {
                            if (!Closure(g, entry, loadout, everything, ti, 1 << (int)c)[ti]) continue;
                            classes.Add(c);
                            examples[c] = new Solution { entry = entry >= 0 ? g.gates[entry].name : "(none)", tools = loadout, resources = everything };
                            break;
                        }
                    }

                analysis.classes.Add(classes);
                analysis.classExamples.Add(examples);
                if (layout.approachChecks && classes.Count < MinClasses)
                    analysis.failures.Add($"Route solver: target '{r.target.name}' yields to {classes.Count} approach class(es) ({string.Join(", ", classes)}); need {MinClasses}");
            }

            // M4.13 blind: night resources only, every entry and loadout. A quiet full take here means the building
            // gives everything to a player who scouted nothing (GDD 13.13 #1).
            int night = ((1 << resourceCount) - 1) & ~DayMask(g);
            for (int loadout = 0; loadout < (1 << toolCount); loadout++)
            {
                if (Slots(loadout) > ToolCatalog.SlotBudget) continue;
                foreach (int entry in g.entries)
                {
                    bool[] reach = Closure(g, entry, loadout, night);
                    bool[] quiet = QuietSolved(g, entry, loadout, night);
                    int reachTake = 0, quietTake = 0;
                    bool all = true;
                    for (int t = 0; t < g.targets.Length; t++)
                    {
                        if (reach[t]) reachTake += g.targets[t].value;
                        if (quiet[t]) quietTake += g.targets[t].value;
                        all &= quiet[t];
                    }

                    analysis.blindReach = Math.Max(analysis.blindReach, reachTake);
                    analysis.blindQuietTake = Math.Max(analysis.blindQuietTake, quietTake);
                    if (!all) continue;
                    int used = night;
                    for (int p = 0; p < resourceCount; p++)
                    {
                        if ((used & (1 << p)) == 0) continue;
                        bool[] without = QuietSolved(g, entry, loadout, used & ~(1 << p));
                        if (Array.TrueForAll(without, x => x)) used &= ~(1 << p);
                    }

                    analysis.quietBlindFullTakes.Add(new Solution { entry = g.gates[entry].name, tools = loadout, resources = used });
                }
            }

            if (layout.approachChecks && analysis.quietBlindFullTakes.Count > 0)
            {
                Solution first = analysis.quietBlindFullTakes[0];
                analysis.failures.Add($"Route solver: {analysis.quietBlindFullTakes.Count} quiet full take(s) with no day resource, e.g. " +
                    $"{first.entry} with {ToolNames(first.tools)} using {ResourceNames(layout, first.resources)}");
            }

            // The prepared routes of GDD 13.12, as the solver sees them: quiet and complete with their day resources.
            foreach ((string name, string entryName, ToolId[] kit, Func<Pickup, bool> day) route in (IEnumerable<(string, string, ToolId[], Func<Pickup, bool>)>)layout.prepared ?? PreparedRoutes)
            {
                int entry = Array.FindIndex(g.gates, x => x.name == route.entryName);
                int kit = 0;
                foreach (ToolId id in route.kit)
                    for (int i = 0; i < ToolCatalog.All.Count; i++)
                        if (ToolCatalog.All[i].id == id) kit |= 1 << i;
                int resources = night;
                for (int p = 0; p < resourceCount; p++) if (g.pickups[p].origin == Origin.Day && route.day(g.pickups[p])) resources |= 1 << p;
                bool[] quiet = entry >= 0 ? QuietSolved(g, entry, kit, resources) : new bool[g.targets.Length];
                analysis.prepared.Add((route.name, Array.TrueForAll(quiet, x => x)
                    ? new Solution { entry = route.entryName, tools = kit, resources = resources } : null));
            }

            for (int tool = 0; tool < toolCount; tool++)
            {
                bool everywhere = analysis.targets.Count > 0;
                foreach (TargetResult r in analysis.targets)
                {
                    if (r.solutions.Count == 0) continue;
                    foreach (Solution s in r.solutions)
                        if ((s.tools & (1 << tool)) == 0) { everywhere = false; break; }
                    if (!everywhere) break;
                }

                bool any = false;
                foreach (TargetResult r in analysis.targets) any |= r.solutions.Count > 0;
                if (everywhere && any)
                    analysis.failures.Add($"Route solver: {ToolCatalog.All[tool].name} is required by every solution of every target (dominant tool)");
            }

            for (int loadout = 0; loadout < (1 << toolCount); loadout++)
            {
                if (Slots(loadout) > ToolCatalog.SlotBudget) continue;
                var result = new LoadoutResult
                {
                    tools = loadout, seconds = new float[g.targets.Length], entry = new string[g.targets.Length],
                };
                for (int i = 0; i < result.seconds.Length; i++) result.seconds[i] = Never;

                foreach (int entry in entryRuns)
                {
                    float[] best = Cheapest(g, entry, loadout, (1 << resourceCount) - 1);
                    for (int ti = 0; ti < best.Length; ti++)
                        if (best[ti] < result.seconds[ti])
                        {
                            result.seconds[ti] = best[ti];
                            result.entry[ti] = entry >= 0 ? g.gates[entry].name : "(none)";
                        }
                }

                for (int ti = 0; ti < g.targets.Length; ti++)
                    if (result.seconds[ti] < Never) result.take += g.targets[ti].value;
                analysis.loadouts.Add(result);
            }

            return analysis;
        }

        // GDD 13.12 A, B, C: entry, kit and the day resources each prepares.
        static readonly (string name, string entry, ToolId[] kit, Func<Pickup, bool> day)[] PreparedRoutes =
        {
            ("A Code", "Back Door", new[] { ToolId.LockPick }, p => p.grantsAlarmCode || p.grantsCode),
            ("B Hatch ajar", "Roof Hatch", new ToolId[0], p => p.unlatches == "Roof Hatch" || p.grantsCode),
            ("C Power", "Back Door", new[] { ToolId.LockPick }, p => p.powerRoute || p.grantsCode),
        };

        static int Slots(int tools)
        {
            int slots = 0;
            for (int i = 0; i < ToolCatalog.All.Count; i++)
                if ((tools & (1 << i)) != 0) slots += ToolCatalog.All[i].slots;
            return slots;
        }

        static Graph Compile(Layout layout)
        {
            var g = new Graph();
            var names = new List<string> { layout.start };
            void Node(string n) { if (!names.Contains(n)) names.Add(n); }
            foreach (Gate gate in layout.gates) { Node(gate.a); Node(gate.b); }
            foreach (Pickup p in layout.pickups) if (p.room != null) Node(p.room);
            foreach (string r in layout.guardRooms) Node(r);
            foreach (Target t in layout.targets) Node(t.room);
            if (layout.fuseBoxRoom != null) Node(layout.fuseBoxRoom);
            g.nodes = names.ToArray();
            for (int i = 0; i < g.nodes.Length; i++) g.index[g.nodes[i]] = i;
            g.start = g.index[layout.start];

            g.gates = layout.gates.ToArray();
            g.ga = new int[g.gates.Length];
            g.gb = new int[g.gates.Length];
            g.gateBit = new int[g.gates.Length];
            g.gateFree = new int[g.gates.Length];
            g.gateLock = new LockSpec[g.gates.Length];
            var entries = new List<int>();
            int bit = 0;
            for (int i = 0; i < g.gates.Length; i++)
            {
                g.ga[i] = g.index[g.gates[i].a];
                g.gb[i] = g.index[g.gates[i].b];
                g.gateLock[i] = g.gates[i].lockSpec;
                g.gateBit[i] = g.gates[i].lockSpec != null ? bit++ : -1;
                g.gateFree[i] = -1;
                string free = g.gates[i].lockSpec?.freeFrom;
                if (free == g.gates[i].a) g.gateFree[i] = g.ga[i];
                else if (free == g.gates[i].b) g.gateFree[i] = g.gb[i];
                else if (free != null)
                    throw new InvalidOperationException($"Route solver: {g.gates[i].name} is free from {free}, which is not one of its sides");
                if (g.gates[i].entry) entries.Add(i);
            }

            g.entries = entries.ToArray();
            g.pickups = layout.pickups.ToArray();
            if (g.pickups.Length > 12) throw new InvalidOperationException("Route solver: more than 12 pickups");
            g.pickupAt = new bool[g.pickups.Length][];
            g.pickupNode = new int[g.pickups.Length];
            for (int p = 0; p < g.pickups.Length; p++)
            {
                g.pickupAt[p] = new bool[g.nodes.Length];
                g.pickupNode[p] = g.start;
                if (g.pickups[p].onGuard) foreach (string r in layout.guardRooms) g.pickupAt[p][g.index[r]] = true;
                else if (g.pickups[p].room != null)
                {
                    g.pickupNode[p] = g.index[g.pickups[p].room];
                    g.pickupAt[p][g.pickupNode[p]] = true;
                }
            }

            if (layout.fuseBoxRoom != null) g.fuseBox = g.index[layout.fuseBoxRoom];

            g.targets = layout.targets.ToArray();
            g.targetNode = new int[g.targets.Length];
            g.targetBit = new int[g.targets.Length];
            var containers = new Dictionary<string, int>();
            for (int i = 0; i < g.targets.Length; i++)
            {
                g.targetNode[i] = g.index[g.targets[i].room];
                g.targetBit[i] = -1;
                if (g.targets[i].container == null) continue;
                if (!containers.TryGetValue(g.targets[i].containerName, out int b))
                {
                    b = bit++;
                    containers[g.targets[i].containerName] = b;
                    g.containerBits.Add(b);
                    g.containerNode.Add(g.targetNode[i]);
                    g.containerSpec.Add(g.targets[i].container);
                    g.containerSeismic.Add(g.targets[i].seismic);
                }

                g.targetBit[i] = b;
            }

            if (bit > 40) throw new InvalidOperationException("Route solver: too many locks");
            return g;
        }

        static float Seconds(LockSpec spec, ToolDef tool)
        {
            if (spec.laminated) return tool.id == ToolId.Crowbar ? tool.glazingSeconds : 0f;
            return spec.glazing ? tool.glazingSeconds : tool.SecondsFor(spec.tier);
        }

        // Approach classes as bits (GDD 13.10).
        const int Force = 1 << (int)ApproachClass.Force, Finesse = 1 << (int)ApproachClass.Finesse,
            Access = 1 << (int)ApproachClass.Access, Preparation = 1 << (int)ApproachClass.Preparation,
            Bypass = 1 << (int)ApproachClass.Bypass, AnyClass = Force | Finesse | Access | Preparation | Bypass;

        struct Held
        {
            public int nightCard, dayCard;
            public bool nightCode, dayCode, alarmCode, dayAlarmCode, power;
            public long unlatched;
        }

        // Cheapest way to open one lock with what is held: a card, the code, the opening left ajar, or the fastest
        // allowed tool, within the allowed classes. A forcing tool is Force, the pick is Finesse, a card or code got at
        // night is Access, anything carried from the day is Preparation.
        static float OpenCost(LockSpec spec, int gate, int tools, Held held, int classes = AnyClass)
        {
            float best = Never;
            if (gate >= 0 && (held.unlatched & (1L << gate)) != 0 && (classes & Preparation) != 0) best = 0f;
            if (spec.keyLevel > 0 && held.nightCard >= spec.keyLevel && (classes & Access) != 0) best = 0f;
            if (spec.keyLevel > 0 && held.dayCard >= spec.keyLevel && (classes & Preparation) != 0) best = 0f;
            if (spec.codeOpens && held.nightCode && (classes & Access) != 0) best = 0f;
            if (spec.codeOpens && held.dayCode && (classes & Preparation) != 0) best = 0f;
            for (int i = 0; i < ToolCatalog.All.Count; i++)
            {
                if ((tools & (1 << i)) == 0) continue;
                ToolDef tool = ToolCatalog.All[i];
                if ((classes & (tool.forces ? Force : Finesse)) == 0) continue;
                float s = Seconds(spec, tool);
                if (s > 0f && s < best) best = s;
            }

            return best;
        }

        static Held HeldOf(Graph g, int collected)
        {
            var held = new Held();
            for (int p = 0; p < g.pickups.Length; p++)
            {
                if ((collected & (1 << p)) == 0) continue;
                Pickup pickup = g.pickups[p];
                bool day = pickup.origin == Origin.Day;
                if (day) held.dayCard = Math.Max(held.dayCard, pickup.cardLevel);
                else held.nightCard = Math.Max(held.nightCard, pickup.cardLevel);
                if (pickup.grantsCode) { if (day) held.dayCode = true; else held.nightCode = true; }
                if (pickup.grantsAlarmCode) { held.alarmCode = true; held.dayAlarmCode |= day; }
                held.power |= pickup.powerRoute;
                if (pickup.unlatches != null)
                    for (int i = 0; i < g.gates.Length; i++)
                        if (g.gates[i].name == pickup.unlatches) held.unlatched |= 1L << i;
            }

            return held;
        }

        // Day resources come in with the player; night pickups are collected where they lie.
        static int Collect(Graph g, int node, int collected, int allowed)
        {
            for (int p = 0; p < g.pickups.Length; p++)
                if ((allowed & (1 << p)) != 0 && (g.pickups[p].room == null && !g.pickups[p].onGuard || g.pickupAt[p][node])) collected |= 1 << p;
            return collected;
        }

        static bool Disabled(Graph g, int gate, int entry) => g.gates[gate].entry && gate != entry;

        // The gates into a target's room, when it has no container: its innermost barrier (GDD 13.10).
        static bool IsBarrier(Graph g, int target, int gate) =>
            target >= 0 && g.targetBit[target] < 0 && g.gateLock[gate] != null &&
            (g.gb[gate] == g.targetNode[target] || !g.gates[gate].oneWay && g.ga[gate] == g.targetNode[target]);

        // Reachability when time does not matter. Opening is monotone, so a fixpoint decides it.
        // barrierTarget/barrierClasses: the target's innermost barrier may only be defeated within those classes.
        // quiet: the panel is live, so a secure door yields only to a card or a hand (Z6), the safe only to its code
        // (Z7) and no pane is smashed (Z5).
        static bool[] Closure(Graph g, int entry, int tools, int allowed, int barrierTarget = -1, int barrierClasses = AnyClass,
            bool quiet = false)
        {
            var reached = new bool[g.nodes.Length];
            var openedContainer = new bool[g.containerBits.Count];
            reached[g.start] = true;
            int collected = Collect(g, g.start, 0, allowed);
            bool changed = true;
            while (changed)
            {
                changed = false;
                Held held = HeldOf(g, collected);
                for (int i = 0; i < g.gates.Length; i++)
                {
                    if (Disabled(g, i, entry)) continue;
                    int from, to;
                    if (reached[g.ga[i]] && !reached[g.gb[i]]) { from = g.ga[i]; to = g.gb[i]; }
                    else if (!g.gates[i].oneWay && reached[g.gb[i]] && !reached[g.ga[i]]) { from = g.gb[i]; to = g.ga[i]; }
                    else continue;

                    if (quiet && g.gates[i].zone == Zone.GlassBreak) continue;
                    bool barrier = IsBarrier(g, barrierTarget, i) && to == g.targetNode[barrierTarget];
                    int classes = barrier ? barrierClasses : AnyClass;
                    if (g.gateLock[i] != null)
                    {
                        bool byHand = g.gateFree[i] == from && (classes & Bypass) != 0;
                        int usable = quiet && g.gates[i].zone == Zone.ForcedDoor ? 0 : tools;
                        if (!byHand && OpenCost(g.gateLock[i], i, usable, held, classes) >= Never) continue;
                    }

                    reached[to] = true;
                    changed = true;
                }

                for (int n = 0; n < reached.Length; n++)
                {
                    if (!reached[n]) continue;
                    int next = Collect(g, n, collected, allowed);
                    if (next != collected) { collected = next; changed = true; }
                }

                held = HeldOf(g, collected);
                for (int c = 0; c < openedContainer.Length; c++)
                {
                    if (openedContainer[c] || !reached[g.containerNode[c]]) continue;
                    bool barrier = barrierTarget >= 0 && g.targetBit[barrierTarget] == g.containerBits[c];
                    int classes = barrier ? barrierClasses : AnyClass;
                    int usable = quiet && g.containerSeismic[c] ? 0 : tools;
                    if (OpenCost(g.containerSpec[c], -1, usable, held, classes) >= Never) continue;
                    openedContainer[c] = true;
                    changed = true;
                }
            }

            var solved = new bool[g.targets.Length];
            for (int t = 0; t < solved.Length; t++)
            {
                bool inside = reached[g.targetNode[t]];
                if (inside && g.targetBit[t] >= 0) inside = openedContainer[g.containerBits.IndexOf(g.targetBit[t])];
                solved[t] = inside;
            }

            return solved;
        }

        // Least lock-defeat seconds from a node to every node, holding the Day resources and nothing found at night.
        static float[] NodeSeconds(Graph g, int entry, int tools, int allowed, int from)
        {
            var dist = new float[g.nodes.Length];
            for (int i = 0; i < dist.Length; i++) dist[i] = Never;
            dist[from] = 0f;
            int dayOnly = 0;
            for (int p = 0; p < g.pickups.Length; p++) if (g.pickups[p].origin == Origin.Day) dayOnly |= 1 << p;
            Held held = HeldOf(g, Collect(g, g.start, 0, allowed & dayOnly));
            var done = new bool[dist.Length];
            for (int round = 0; round < dist.Length; round++)
            {
                int u = -1;
                for (int i = 0; i < dist.Length; i++) if (!done[i] && dist[i] < Never && (u < 0 || dist[i] < dist[u])) u = i;
                if (u < 0) break;
                done[u] = true;
                for (int i = 0; i < g.gates.Length; i++)
                {
                    if (Disabled(g, i, entry)) continue;
                    int v = g.ga[i] == u ? g.gb[i] : !g.gates[i].oneWay && g.gb[i] == u ? g.ga[i] : -1;
                    if (v < 0) continue;
                    float cost = g.gateLock[i] == null || g.gateFree[i] == u ? 0f : OpenCost(g.gateLock[i], i, tools, held);
                    if (cost < Never && dist[u] + cost < dist[v]) dist[v] = dist[u] + cost;
                }
            }

            return dist;
        }

        // M4.13 quiet: the targets taken without tripping a zone (GDD 13.3). The entry must be quiet: an opening left
        // ajar is omitted; the back door's delay is beaten by the code or the power route inside 30 s of lock work from
        // the corridor. The panel is then dead (unset or unpowered) or, entered through an omitted opening, killed later
        // by the code or the power route once their room is reached quietly; a dead panel trips nothing. A live panel
        // leaves only the quiet methods (Closure quiet).
        static bool[] QuietSolved(Graph g, int entry, int tools, int allowed)
        {
            var none = new bool[g.targets.Length];
            if (entry < 0) return none;
            int inside = InsideOf(g, entry);
            Held day = HeldOf(g, Collect(g, g.start, 0, allowed & DayMask(g)));
            int alarmNote = -1;
            for (int p = 0; p < g.pickups.Length; p++)
                if ((allowed & (1 << p)) != 0 && g.pickups[p].grantsAlarmCode && g.pickups[p].origin == Origin.Night) alarmNote = p;
            int fuse = g.fuseBox;

            bool panelDead;
            Zone zone = g.gates[entry].zone;
            if (zone == Zone.EntryDelay)
            {
                float[] within = NodeSeconds(g, entry, tools, allowed, inside);
                bool code = day.dayAlarmCode || alarmNote >= 0 && Within(g, alarmNote, within, EscalationRules.EntryDelaySeconds);
                bool power = day.power && fuse >= 0 && within[fuse] <= EscalationRules.EntryDelaySeconds;
                if (!code && !power) return none;
                panelDead = true;
            }
            else
            {
                if (zone == Zone.Contact && (day.unlatched & (1L << entry)) == 0) return none;
                bool[] reach = QuietReach(g, entry, tools, allowed);
                panelDead = day.dayAlarmCode || alarmNote >= 0 && reach[g.pickupNode[alarmNote]] || day.power && fuse >= 0 && reach[fuse];
            }

            return Closure(g, entry, tools, allowed, quiet: !panelDead);
        }

        static bool Within(Graph g, int pickup, float[] seconds, float limit)
        {
            for (int n = 0; n < seconds.Length; n++) if (g.pickupAt[pickup][n] && seconds[n] <= limit) return true;
            return false;
        }

        // Nodes reached quietly with the panel live (for where the code or the fuse box lies).
        static bool[] QuietReach(Graph g, int entry, int tools, int allowed)
        {
            // A probe target per node would be exact; the closure's reached set is what is needed, so it is rebuilt here.
            var reached = new bool[g.nodes.Length];
            reached[g.start] = true;
            int collected = Collect(g, g.start, 0, allowed);
            bool changed = true;
            while (changed)
            {
                changed = false;
                Held held = HeldOf(g, collected);
                for (int i = 0; i < g.gates.Length; i++)
                {
                    if (Disabled(g, i, entry) || g.gates[i].zone == Zone.GlassBreak) continue;
                    int from, to;
                    if (reached[g.ga[i]] && !reached[g.gb[i]]) { from = g.ga[i]; to = g.gb[i]; }
                    else if (!g.gates[i].oneWay && reached[g.gb[i]] && !reached[g.ga[i]]) { from = g.gb[i]; to = g.ga[i]; }
                    else continue;
                    if (g.gateLock[i] != null && g.gateFree[i] != from &&
                        OpenCost(g.gateLock[i], i, g.gates[i].zone == Zone.ForcedDoor ? 0 : tools, held) >= Never) continue;
                    reached[to] = true;
                    changed = true;
                }

                for (int n = 0; n < reached.Length; n++)
                {
                    if (!reached[n]) continue;
                    int next = Collect(g, n, collected, allowed);
                    if (next != collected) { collected = next; changed = true; }
                }
            }

            return reached;
        }

        static int InsideOf(Graph g, int entry)
        {
            bool[] outside = new bool[g.nodes.Length];
            outside[g.start] = true;
            for (bool changed = true; changed;)
            {
                changed = false;
                for (int i = 0; i < g.gates.Length; i++)
                {
                    if (g.gates[i].entry || g.gates[i].oneWay) continue;
                    if (outside[g.ga[i]] != outside[g.gb[i]]) { outside[g.ga[i]] = outside[g.gb[i]] = true; changed = true; }
                }
            }

            return outside[g.ga[entry]] ? g.gb[entry] : g.ga[entry];
        }

        static int DayMask(Graph g)
        {
            int mask = 0;
            for (int p = 0; p < g.pickups.Length; p++) if (g.pickups[p].origin == Origin.Day) mask |= 1 << p;
            return mask;
        }

        // Dijkstra over (location, pickups held, locks opened); the cost is seconds spent defeating locks.
        static float[] Cheapest(Graph g, int entry, int tools, int allowed)
        {
            var best = new float[g.targets.Length];
            for (int i = 0; i < best.Length; i++) best[i] = Never;

            var dist = new Dictionary<long, float>();
            var queue = new SortedSet<(float, long)>();
            long Key(int node, int collected, long opened) => (long)node | ((long)collected << 6) | (opened << 18);
            void Push(float d, long key)
            {
                if (dist.TryGetValue(key, out float old))
                {
                    if (old <= d) return;
                    queue.Remove((old, key));
                }

                dist[key] = d;
                queue.Add((d, key));
            }

            Push(0f, Key(g.start, Collect(g, g.start, 0, allowed), 0));
            while (queue.Count > 0)
            {
                var top = queue.Min;
                queue.Remove(top);
                float d = top.Item1;
                long key = top.Item2;
                int node = (int)(key & 63);
                int collected = (int)((key >> 6) & 4095);
                long opened = key >> 18;
                Held held = HeldOf(g, collected);

                for (int t = 0; t < g.targets.Length; t++)
                    if (g.targetNode[t] == node && (g.targetBit[t] < 0 || (opened & (1L << g.targetBit[t])) != 0) && d < best[t])
                        best[t] = d;

                for (int i = 0; i < g.gates.Length; i++)
                {
                    if (Disabled(g, i, entry)) continue;
                    int other = g.ga[i] == node ? g.gb[i] : !g.gates[i].oneWay && g.gb[i] == node ? g.ga[i] : -1;
                    if (other < 0) continue;

                    float cost = 0f;
                    long next = opened;
                    if (g.gateBit[i] >= 0 && (opened & (1L << g.gateBit[i])) == 0)
                    {
                        cost = g.gateFree[i] == node ? 0f : OpenCost(g.gateLock[i], i, tools, held);
                        if (cost >= Never) continue;
                        next |= 1L << g.gateBit[i];
                    }

                    Push(d + cost, Key(other, Collect(g, other, collected, allowed), next));
                }

                for (int c = 0; c < g.containerBits.Count; c++)
                {
                    if (g.containerNode[c] != node || (opened & (1L << g.containerBits[c])) != 0) continue;
                    float cost = OpenCost(g.containerSpec[c], -1, tools, held);
                    if (cost < Never) Push(d + cost, Key(node, collected, opened | (1L << g.containerBits[c])));
                }
            }

            return best;
        }

        // State keys assume at most 63 nodes, 12 pickups and 45 locks.
        static string ToolNames(int tools)
        {
            var names = new List<string>();
            for (int i = 0; i < ToolCatalog.All.Count; i++)
                if ((tools & (1 << i)) != 0) names.Add(ToolCatalog.All[i].name);
            return names.Count > 0 ? string.Join(" + ", names) : "none";
        }

        static string ResourceNames(Layout layout, int resources)
        {
            var names = new List<string>();
            for (int i = 0; i < layout.pickups.Count; i++)
                if ((resources & (1 << i)) != 0) names.Add(layout.pickups[i].name);
            return names.Count > 0 ? string.Join(", ", names) : "-";
        }

        static string LockText(LockSpec l)
        {
            if (l == null) return "open";
            string text = l.laminated ? "laminated glazing" : l.glazing ? "glazing" : "tier " + l.tier;
            if (l.keyLevel > 0) text += ", key " + l.keyLevel;
            if (l.codeOpens) text += ", code";
            if (l.freeFrom != null) text += ", opens by hand from " + l.freeFrom;
            return text;
        }

        public static List<string> Report(Layout layout, Analysis analysis)
        {
            var lines = new List<string> { "ROUTE SOLVER" };
            var tools = new List<string>();
            foreach (ToolDef t in ToolCatalog.All) tools.Add($"{t.name} ({t.slots})");
            lines.Add($"  tools: {string.Join(", ", tools)}; slot budget {ToolCatalog.SlotBudget}");
            lines.Add("  a solution is (entry, tools needed, cards and code used), minimal in all three; seconds = least total lock-defeat time");
            lines.Add("");

            lines.Add("LOCK GRAPH (start: " + layout.start + ")");
            foreach (Gate gate in layout.gates)
                lines.Add($"  {gate.name}: {gate.a} - {gate.b} [{LockText(gate.lockSpec)}]{(gate.entry ? " ENTRY" : "")}");
            foreach (Pickup p in layout.pickups)
                lines.Add($"  pickup {p.name}: {(p.onGuard ? "on the guard, any of " + string.Join(", ", layout.guardRooms) : p.room)}");
            lines.Add("");

            lines.Add("TARGETS (total " + analysis.totalValue.ToString("N0") + ")");
            foreach (TargetResult r in analysis.targets)
            {
                var entries = new SortedSet<string>();
                var sets = new SortedSet<string>();
                foreach (Solution s in r.solutions) { entries.Add(s.entry); sets.Add(ToolNames(s.tools)); }
                lines.Add($"  {r.target.name}: {r.target.value:N0} in {r.target.room}{(r.target.container != null ? " (" + r.target.containerName + ": " + LockText(r.target.container) + ")" : "")}");
                lines.Add($"    {r.solutions.Count} minimal solutions, {r.Distinct()} distinct by entry and tool set, {entries.Count} entries, {sets.Count} tool sets");
                foreach (Solution s in r.solutions)
                    lines.Add($"    {s.entry,-16} tools: {ToolNames(s.tools),-24} uses: {ResourceNames(layout, s.resources),-40} {s.seconds,5:0.0} s");
            }

            lines.Add("");
            lines.Add($"APPROACH CLASSES (M4.13, GDD 13.10: the class of the method on the target's innermost barrier; need {MinClasses})");
            for (int ti = 0; ti < analysis.targets.Count && ti < analysis.classes.Count; ti++)
            {
                TargetResult r = analysis.targets[ti];
                lines.Add($"  {r.target.name,-40} {r.target.value,7:N0}  {analysis.classes[ti].Count}: {string.Join(", ", analysis.classes[ti])}");
                foreach (ApproachClass c in analysis.classes[ti])
                {
                    Solution example = analysis.classExamples[ti][c];
                    Solution minimal = r.solutions.Find(x => x.classes.Contains(c));
                    lines.Add($"    {c,-12} e.g. {example.entry} with {ToolNames(example.tools)}" +
                              (minimal != null ? $"; minimal: {minimal.entry} with {ToolNames(minimal.tools)}, using {ResourceNames(layout, minimal.resources)}" : ""));
                }
            }

            lines.Add("");
            lines.Add("BLIND (night resources only, every entry and loadout; quiet = no zone tripped; guard and cameras not modelled)");
            lines.Add($"  best take reachable at all: {analysis.blindReach:N0} of {analysis.totalValue:N0}");
            lines.Add($"  best take reachable quietly: {analysis.blindQuietTake:N0} of {analysis.totalValue:N0}");
            lines.Add($"  quiet full takes with no day resource: {analysis.quietBlindFullTakes.Count}");
            foreach (Solution q in analysis.quietBlindFullTakes)
                lines.Add($"    {q.entry,-16} tools: {ToolNames(q.tools),-24} uses: {ResourceNames(layout, q.resources)}");
            lines.Add("");
            lines.Add("PREPARED (GDD 13.12, day resources of the route plus whatever lies at night)");
            foreach ((string name, Solution quiet) p in analysis.prepared)
                lines.Add($"  {p.name,-14} {(p.quiet != null ? "quiet full take: " + p.quiet.entry + " with " + ToolNames(p.quiet.tools) : "NO quiet full take")}");

            lines.Add("");
            lines.Add("LOADOUTS (resources free; take = targets reachable; seconds = fastest entry)");
            foreach (LoadoutResult l in analysis.loadouts)
            {
                lines.Add($"  [{ToolNames(l.tools)}] take {l.take:N0} of {analysis.totalValue:N0}");
                for (int ti = 0; ti < analysis.targets.Count; ti++)
                    lines.Add(l.seconds[ti] < Never
                        ? $"    {analysis.targets[ti].target.name}: {l.seconds[ti]:0.0} s via {l.entry[ti]}"
                        : $"    {analysis.targets[ti].target.name}: unreachable");
            }

            lines.Add("");
            lines.Add(analysis.failures.Count == 0 ? "CHECKS: clean" : "CHECKS FAILED");
            foreach (string f in analysis.failures) lines.Add("  " + f);
            return lines;
        }

        // Hand-made graphs with known answers. Throws if the solver disagrees.
        public static void SelfTest()
        {
            System.Threading.Thread.CurrentThread.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
            int drill = ToolCatalog.Get(ToolId.Drill).secondsPerTier[3] > 0f ? 45 : 0;
            Expect(drill == 45, "catalog: drill must open tier 3 in 45 s for the self test");

            var one = new Layout { start = "Out" };
            one.gates.Add(new Gate { name = "Door", a = "Out", b = "In", entry = true, lockSpec = new LockSpec { tier = 3 } });
            one.targets.Add(new Target { name = "Loot", room = "In", value = 1 });
            Analysis a = Analyse(one);
            Expect(a.targets[0].Distinct() == 1, $"self test one: expected 1 solution, got {a.targets[0].Distinct()}");
            Expect(a.targets[0].solutions.Count == 1 && a.targets[0].solutions[0].tools == 1 << (int)ToolId.Drill,
                "self test one: the only solution must be the drill");
            Expect(Math.Abs(a.targets[0].solutions[0].seconds - 45f) < 0.01f, "self test one: expected 45 s");
            Expect(a.failures.Count > 0, "self test one: a single-solution target must fail the check");

            var two = new Layout { start = "Out" };
            two.gates.Add(new Gate { name = "Front", a = "Out", b = "In", entry = true, lockSpec = new LockSpec { tier = 3 } });
            two.gates.Add(new Gate { name = "Back", a = "Out", b = "In", entry = true, lockSpec = new LockSpec { tier = 3 } });
            two.targets.Add(new Target { name = "Loot", room = "In", value = 1 });
            a = Analyse(two);
            Expect(a.targets[0].Distinct() == 2, $"self test two: expected 2 solutions, got {a.targets[0].Distinct()}");
            Expect(a.failures.Count == 1 && a.failures[0].Contains("dominant"),
                "self test two: only the drill dominance should fail, got " + string.Join("; ", a.failures));

            var card = new Layout { start = "Out" };
            card.gates.Add(new Gate { name = "Door", a = "Out", b = "In", entry = true, lockSpec = new LockSpec { tier = 3, keyLevel = 1 } });
            card.pickups.Add(new Pickup { name = "Card", room = "Out", cardLevel = 1 });
            card.targets.Add(new Target { name = "Loot", room = "In", value = 1 });
            a = Analyse(card);
            Expect(a.targets[0].Distinct() == 2, $"self test card: expected 2 solutions, got {a.targets[0].Distinct()}");
            Expect(a.failures.Count == 0, "self test card: expected clean, got " + string.Join("; ", a.failures));
            var times = new List<float>();
            foreach (Solution s in a.targets[0].solutions) times.Add(s.seconds);
            times.Sort();
            Expect(times[0] == 0f && Math.Abs(times[1] - 45f) < 0.01f, "self test card: times must be 0 s (card) and 45 s (drill)");
            SelfTestOneSided();
            SelfTestClasses();
        }

        // M4.13: a back door on an entry delay, a card door with a forced-door contact, a seismic safe. The card found
        // at night is Access on the vault door, the pick Finesse, the crowbar Force; the safe yields to the drill (Force)
        // and its code (Access at night, Preparation by day). Blind, a quiet full take needs the alarm code inside the
        // delay; with none there is none, and the alarm code by day makes one.
        static void SelfTestClasses()
        {
            var layout = new Layout { start = "Out", approachChecks = true };
            layout.gates.Add(new Gate { name = "Back", a = "Out", b = "Hall", entry = true, zone = Zone.EntryDelay, lockSpec = new LockSpec { tier = 1 } });
            layout.gates.Add(new Gate { name = "Vault Door", a = "Hall", b = "Vault", zone = Zone.ForcedDoor, lockSpec = new LockSpec { tier = 2, keyLevel = 1 } });
            layout.pickups.Add(new Pickup { name = "Card", room = "Hall", cardLevel = 1 });
            layout.pickups.Add(new Pickup { name = "Code note", room = "Hall", grantsCode = true });
            layout.pickups.Add(new Pickup { name = "Code (day)", grantsCode = true, origin = Origin.Day });
            layout.pickups.Add(new Pickup { name = "Alarm code (day)", grantsAlarmCode = true, origin = Origin.Day });
            layout.targets.Add(new Target { name = "Shelf", room = "Vault", value = 1 });
            layout.targets.Add(new Target { name = "Trays", room = "Vault", value = 1, containerName = "Safe", seismic = true,
                container = new LockSpec { tier = 3, codeOpens = true } });
            Analysis a = Analyse(layout);
            Expect(a.classes[0].SetEquals(new[] { ApproachClass.Force, ApproachClass.Finesse, ApproachClass.Access }),
                "self test classes: shelf behind the card door must be Force, Finesse, Access, got " + string.Join(", ", a.classes[0]));
            Expect(a.classes[1].SetEquals(new[] { ApproachClass.Force, ApproachClass.Access, ApproachClass.Preparation }),
                "self test classes: the safe must be Force, Access, Preparation, got " + string.Join(", ", a.classes[1]));
            Expect(a.quietBlindFullTakes.Count == 0, "self test classes: no alarm code at night, so no quiet blind full take");
            Expect(a.blindReach == 2 && a.blindQuietTake == 0, $"self test classes: blind reach 2 and quiet 0, got {a.blindReach} and {a.blindQuietTake}");

            layout.pickups.Add(new Pickup { name = "Checklist", room = "Hall", grantsAlarmCode = true });
            a = Analyse(layout);
            Expect(a.quietBlindFullTakes.Count > 0 && a.failures.Exists(f => f.Contains("quiet full take")),
                "self test classes: a code readable at night inside the delay must fail the blind check");
        }

        // One-sided locks: free from the named side, a normal lock from the other.
        static void SelfTestOneSided()
        {
            var outward = new Layout { start = "Out" };
            outward.gates.Add(new Gate { name = "Door", a = "Out", b = "In", entry = true, lockSpec = new LockSpec { tier = 3, freeFrom = "Out" } });
            outward.targets.Add(new Target { name = "Loot", room = "In", value = 1 });
            Analysis a = Analyse(outward);
            Expect(a.targets[0].solutions.Count == 1 && a.targets[0].solutions[0].tools == 0 && a.targets[0].solutions[0].seconds == 0f,
                "self test one-sided: a lock approached from its free side must need no tool and no time");

            var inward = new Layout { start = "Out" };
            inward.gates.Add(new Gate { name = "Door", a = "Out", b = "In", entry = true, lockSpec = new LockSpec { tier = 3, freeFrom = "In" } });
            inward.targets.Add(new Target { name = "Loot", room = "In", value = 1 });
            a = Analyse(inward);
            Expect(a.targets[0].solutions.Count == 1 && a.targets[0].solutions[0].tools == 1 << (int)ToolId.Drill &&
                   Math.Abs(a.targets[0].solutions[0].seconds - 45f) < 0.01f,
                "self test one-sided: from its locked side the lock must still cost the drill's 45 s");

            // An interior one-sided door behind a card door: the cage opens by hand from the vault, so the card alone
            // must reach the loot at 0 s and the drill must pay for one lock only, not two.
            var loop = new Layout { start = "Out" };
            loop.gates.Add(new Gate { name = "Front", a = "Out", b = "Hall", entry = true });
            loop.gates.Add(new Gate { name = "Service Door", a = "Hall", b = "Vault", lockSpec = new LockSpec { tier = 3, keyLevel = 1 } });
            loop.gates.Add(new Gate { name = "Cage Door", a = "Vault", b = "Cage", lockSpec = new LockSpec { tier = 3, freeFrom = "Vault" } });
            loop.pickups.Add(new Pickup { name = "Card", room = "Hall", cardLevel = 1 });
            loop.targets.Add(new Target { name = "Loot", room = "Cage", value = 1 });
            a = Analyse(loop);
            var times = new List<float>();
            foreach (Solution s in a.targets[0].solutions) times.Add(s.seconds);
            times.Sort();
            Expect(times.Count == 2 && times[0] == 0f && Math.Abs(times[1] - 45f) < 0.01f,
                "self test one-sided: expected the card route at 0 s and the drill route at 45 s, got " + string.Join(", ", times));
        }

        static void Expect(bool ok, string message)
        {
            if (!ok) throw new InvalidOperationException("RouteSolver.SelfTest: " + message);
        }
    }
}
