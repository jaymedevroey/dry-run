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
            public bool codeOpens;
            public string freeFrom;   // one-sided lock: the node it opens from by hand; null holds both ways
        }

        public sealed class Gate
        {
            public string name, a, b;
            public LockSpec lockSpec;
            public bool entry;
        }

        // Card of a level, or the safe code, found in one room or on the guard (any room his route crosses).
        public sealed class Pickup
        {
            public string name, room;
            public bool onGuard;
            public int cardLevel;
            public bool grantsCode;
        }

        public sealed class Target
        {
            public string name, room;
            public int value;
            public string containerName;
            public LockSpec container;
        }

        public sealed class Layout
        {
            public string start;
            public List<Gate> gates = new List<Gate>();
            public List<Pickup> pickups = new List<Pickup>();
            public List<string> guardRooms = new List<string>();
            public List<Target> targets = new List<Target>();
        }

        public sealed class Solution
        {
            public string entry;
            public int tools, resources;
            public float seconds;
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
        }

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
        }

        public static void Run(Layout layout, List<string> problems)
        {
            System.Threading.Thread.CurrentThread.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
            Analysis analysis = Analyse(layout);
            problems.AddRange(analysis.failures);
            Directory.CreateDirectory("Builds");
            File.WriteAllLines("Builds/routes.txt", Report(layout, analysis));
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
                    analysis.targets[ti].solutions.Add(new Solution
                    {
                        entry = entry >= 0 ? g.gates[entry].name : "(none)",
                        tools = s & ((1 << toolCount) - 1), resources = s >> toolCount, seconds = seconds,
                    });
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
            g.pickupAt = new bool[g.pickups.Length][];
            for (int p = 0; p < g.pickups.Length; p++)
            {
                g.pickupAt[p] = new bool[g.nodes.Length];
                if (g.pickups[p].onGuard) foreach (string r in layout.guardRooms) g.pickupAt[p][g.index[r]] = true;
                else g.pickupAt[p][g.index[g.pickups[p].room]] = true;
            }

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
                }

                g.targetBit[i] = b;
            }

            if (bit > 40) throw new InvalidOperationException("Route solver: too many locks");
            return g;
        }

        static float Seconds(LockSpec spec, ToolDef tool) => spec.glazing ? tool.glazingSeconds : tool.SecondsFor(spec.tier);

        // Cheapest way to open one lock with what is held: a card, the code, or the fastest allowed tool.
        static float OpenCost(LockSpec spec, int tools, int cardLevel, bool code)
        {
            float best = Never;
            if (spec.keyLevel > 0 && cardLevel >= spec.keyLevel) best = 0f;
            if (spec.codeOpens && code) best = 0f;
            for (int i = 0; i < ToolCatalog.All.Count; i++)
            {
                if ((tools & (1 << i)) == 0) continue;
                float s = Seconds(spec, ToolCatalog.All[i]);
                if (s > 0f && s < best) best = s;
            }

            return best;
        }

        static void Held(Graph g, int collected, out int cardLevel, out bool code)
        {
            cardLevel = 0;
            code = false;
            for (int p = 0; p < g.pickups.Length; p++)
            {
                if ((collected & (1 << p)) == 0) continue;
                if (g.pickups[p].cardLevel > cardLevel) cardLevel = g.pickups[p].cardLevel;
                code |= g.pickups[p].grantsCode;
            }
        }

        static int Collect(Graph g, int node, int collected, int allowed)
        {
            for (int p = 0; p < g.pickups.Length; p++)
                if ((allowed & (1 << p)) != 0 && g.pickupAt[p][node]) collected |= 1 << p;
            return collected;
        }

        static bool Disabled(Graph g, int gate, int entry) => g.gates[gate].entry && gate != entry;

        // Reachability when time does not matter. Opening is monotone, so a fixpoint decides it.
        static bool[] Closure(Graph g, int entry, int tools, int allowed)
        {
            var reached = new bool[g.nodes.Length];
            var openedContainer = new bool[g.containerBits.Count];
            reached[g.start] = true;
            int collected = Collect(g, g.start, 0, allowed);
            bool changed = true;
            while (changed)
            {
                changed = false;
                Held(g, collected, out int card, out bool code);
                for (int i = 0; i < g.gates.Length; i++)
                {
                    if (Disabled(g, i, entry) || reached[g.ga[i]] == reached[g.gb[i]]) continue;
                    bool byHand = g.gateFree[i] >= 0 && reached[g.gateFree[i]];
                    if (g.gateLock[i] != null && !byHand && OpenCost(g.gateLock[i], tools, card, code) >= Never) continue;
                    reached[g.ga[i]] = reached[g.gb[i]] = true;
                    changed = true;
                }

                for (int n = 0; n < reached.Length; n++)
                {
                    if (!reached[n]) continue;
                    int next = Collect(g, n, collected, allowed);
                    if (next != collected) { collected = next; changed = true; }
                }

                for (int c = 0; c < openedContainer.Length; c++)
                    if (!openedContainer[c] && reached[g.containerNode[c]] &&
                        OpenCost(g.containerSpec[c], tools, card, code) < Never)
                    {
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

        // Dijkstra over (location, pickups held, locks opened); the cost is seconds spent defeating locks.
        static float[] Cheapest(Graph g, int entry, int tools, int allowed)
        {
            var best = new float[g.targets.Length];
            for (int i = 0; i < best.Length; i++) best[i] = Never;

            var dist = new Dictionary<long, float>();
            var queue = new SortedSet<(float, long)>();
            long Key(int node, int collected, long opened) => (long)node | ((long)collected << 6) | (opened << 14);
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
                int collected = (int)((key >> 6) & 255);
                long opened = key >> 14;
                Held(g, collected, out int card, out bool code);

                for (int t = 0; t < g.targets.Length; t++)
                    if (g.targetNode[t] == node && (g.targetBit[t] < 0 || (opened & (1L << g.targetBit[t])) != 0) && d < best[t])
                        best[t] = d;

                for (int i = 0; i < g.gates.Length; i++)
                {
                    if (Disabled(g, i, entry)) continue;
                    int other = g.ga[i] == node ? g.gb[i] : g.gb[i] == node ? g.ga[i] : -1;
                    if (other < 0) continue;

                    float cost = 0f;
                    long next = opened;
                    if (g.gateBit[i] >= 0 && (opened & (1L << g.gateBit[i])) == 0)
                    {
                        cost = g.gateFree[i] == node ? 0f : OpenCost(g.gateLock[i], tools, card, code);
                        if (cost >= Never) continue;
                        next |= 1L << g.gateBit[i];
                    }

                    Push(d + cost, Key(other, Collect(g, other, collected, allowed), next));
                }

                for (int c = 0; c < g.containerBits.Count; c++)
                {
                    if (g.containerNode[c] != node || (opened & (1L << g.containerBits[c])) != 0) continue;
                    float cost = OpenCost(g.containerSpec[c], tools, card, code);
                    if (cost < Never) Push(d + cost, Key(node, collected, opened | (1L << g.containerBits[c])));
                }
            }

            return best;
        }

        // State keys assume at most 63 nodes and 8 pickups.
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
            string text = l.glazing ? "glazing" : "tier " + l.tier;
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
