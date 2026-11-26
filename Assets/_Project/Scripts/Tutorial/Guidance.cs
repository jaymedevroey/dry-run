using System;
using System.Collections.Generic;
using System.Globalization;
using DryRun.Heist;
using DryRun.Player;
using DryRun.UI;
using UnityEngine;

namespace DryRun.Tutorial
{
    // M6.12 (TUTORIAL_L1 3.2, TDD 8e.5): the director. Every 0.25 s of game time it captures the WorldView, keeps the
    // stall clock, marks goals met (sticky, and every earlier beat of the phase with them) and picks at most one line:
    // danger rules first, then the lowest beat, then table order. It shows a line for at least 6 s, keeps 15 s between
    // two ordinary lines and fires a rule at most twice. It never moves the player, opens anything or gates input:
    // it publishes Current, Shown and LineShown, and GuidanceFocus.BoardIntelId while the plan board is up.
    [PlayerPart(400)]
    public sealed class Guidance : MonoBehaviour
    {
        public const float TickSeconds = 0.25f, DisplaySeconds = 6f, CooldownSeconds = 15f;

        public static Guidance Instance { get; private set; }

        // Tests: a rule table to use instead of HintTable.L1 (a mutation or a fixture). Null: the real table.
        public static Func<List<HintRule>> TableOverride;

        public GuidanceLine Current { get; private set; }
        public IReadOnlyList<string> Shown => store != null ? store.Shown : (IReadOnlyList<string>)Array.Empty<string>();
        public RunStore Store => store;
        public event Action<GuidanceLine> LineShown;
        public static event Action<GuidanceLine> AnyLineShown;   // tests: every line of every phase, across scene loads

        List<HintRule> rules;
        readonly WorldMemory memory = new WorldMemory();
        readonly Dictionary<string, bool> armed = new Dictionary<string, bool>();
        RunStore store;
        GuidanceLayer layer;
        FirstPersonController player;
        LoadoutScreen loadout;
        float tick, lastProgressAt, lastLineAt = float.NegativeInfinity;
        long lastSignature;
        bool started;
        HintRule currentRule;

        void Start()
        {
            player = GetComponent<FirstPersonController>();
            bool world = Session.Phase == LevelPhase.Day ? Recon.Instance != null
                : Session.Phase == LevelPhase.Night ? HeistState.Instance != null && HeistState.Instance.Player == player
                : GetComponent<PlanBoard>() != null;
            bool level = GameObject.Find("Level") != null;
            if (player == null || !world || !level)
            {
                if (level) Debug.Log($"[DryRun] Guidance: off in {Session.Phase} (player {player != null}, world {world}, level {level})");
                enabled = false;
                return;
            }

            rules = TableOverride != null ? TableOverride() : HintTable.L1();
            Debug.Log($"[DryRun] Guidance: on in {Session.Phase}, {rules.Count} rules");
            memory.Bind(player);
            loadout = GetComponent<LoadoutScreen>();
            layer = GuidanceLayer.Create(transform);
            started = true;
        }

        void OnEnable()
        {
            if (Instance == null || !Instance.isActiveAndEnabled) Instance = this;
        }

        void OnDisable()
        {
            if (Instance == this) Instance = null;
            memory.Release();
            if (Session.Phase == LevelPhase.Planning) GuidanceFocus.BoardIntelId = null;
        }

        void Update()
        {
            if (!started) return;
            if (Instance == null) Instance = this;
            if (!GameOptions.Guidance)
            {
                // Off: nothing shows and nothing runs (T4).
                Current = null;
                currentRule = null;
                if (Session.Phase == LevelPhase.Planning) GuidanceFocus.BoardIntelId = null;
                layer?.Show(null, false);
                return;
            }

            if (store == null || !ReferenceEquals(store, RunStore.For(Session.Intel)))
            {
                store = RunStore.For(Session.Intel);
                memory.Watch(Session.Intel);
                lastProgressAt = store.Clock;
                lastSignature = 0;
                armed.Clear();
            }

            store.Clock += Time.deltaTime;
            tick += Time.deltaTime;
            if (tick >= TickSeconds - 1e-4f)
            {
                tick -= TickSeconds;
                Evaluate();
            }

            layer?.Show(Current, Visible());
        }

        // The layer hides while a modal state is up (TDD 8e.5), but stays over the plan board.
        bool Visible()
        {
            if (Current == null || Time.timeScale == 0f) return false;
            if (HeistState.Instance != null && HeistState.Instance.Current == HeistState.Phase.Ended) return false;
            if (Recon.Instance != null && Recon.Instance.Over) return false;
            if (loadout != null && loadout.IsOpen) return false;
            return true;
        }
        void Evaluate()
        {
            float now = store.Clock;
            WorldView view = WorldView.Capture(memory, store, now);
            LevelPhase phase = view.Phase;
            Count(view);

            long signature = view.Progress();
            if (signature != lastSignature)
            {
                lastSignature = signature;
                lastProgressAt = now;
                store.LastProgressAt = now;
            }

            float stalled = now - lastProgressAt;

            // Goals met: sticky, and a met goal settles every earlier beat of the phase.
            for (int i = 0; i < rules.Count; i++)
            {
                HintRule rule = rules[i];
                if (rule.Phase != phase || rule.Danger || store.Done.Contains(rule.Id) || !Applies(rule)) continue;
                if (!rule.Done(view)) continue;
                store.Done.Add(rule.Id);
                if (rule.Settles)
                    foreach (HintRule earlier in rules)
                        if (earlier.Phase == phase && !earlier.Danger && earlier.Beat < rule.Beat) store.Done.Add(earlier.Id);
            }

            // The line on screen: withdrawn when its goal is met, when a timed cue no longer holds, or after 6 s.
            if (Current != null)
            {
                bool done = currentRule != null && !currentRule.DoneOnShow && (currentRule.Danger ? currentRule.Done(view) : store.Done.Contains(currentRule.Id));
                bool cueGone = currentRule != null && currentRule.Transient && !currentRule.When(view);
                if (done || cueGone || now - Current.ShownAt >= DisplaySeconds) Clear();
            }

            // Danger first: preempts any line, and while one holds no ordinary line is chosen.
            bool danger = false;
            HintRule pick = null;
            foreach (HintRule rule in rules)
            {
                if (rule.Phase != phase || !rule.Danger || !Applies(rule)) continue;
                bool holds = rule.When(view);
                if (!holds)
                {
                    armed[rule.Id] = true;
                    continue;
                }

                danger = true;
                bool ready = !armed.TryGetValue(rule.Id, out bool a) || a;
                if (ready && Fires(rule) < rule.MaxRepeats && (pick == null || rule.Beat < pick.Beat)) pick = rule;
            }

            if (pick != null && (currentRule == null || currentRule.Id != pick.Id))
            {
                armed[pick.Id] = false;
                Show(pick, view);
                return;
            }

            if (danger) return;
            if (Current != null) return;                                  // at least 6 s per line
            if (view.Holding) return;                                     // he is working a lock or the safe
            bool lastDone = lastRuleId != null && store.Done.Contains(lastRuleId);
            if (now - lastLineAt < CooldownSeconds && !lastDone) return;  // 15 s between two lines, unless he did it

            foreach (HintRule rule in rules)
            {
                if (rule.Phase != phase || rule.Danger || !Applies(rule) || store.Done.Contains(rule.Id)) continue;
                int fires = Fires(rule);
                if (fires >= rule.MaxRepeats) continue;
                if (fires > 0 && (stalled < 2f * rule.Stall || now - store.FirstShown[rule.Id] < 2f * rule.Stall)) continue;
                if (stalled < rule.Stall || !rule.When(view)) continue;
                if (pick == null || rule.Beat < pick.Beat) pick = rule;
            }

            if (pick != null) Show(pick, view);
        }

        string lastRuleId;


        bool Applies(HintRule rule) => rule.Route == HintRoute.Any || rule.Route == store.Route;

        int Fires(HintRule rule) => store.Fires.TryGetValue(rule.Id, out int n) ? n : 0;

        void Count(WorldView view)
        {
            if (view.Phase == LevelPhase.Day)
            {
                if (view.Zone != DryRun.Level.ZoneAccess.Public) store.VisitedStaff = true;
                if (view.Room == "Showroom")
                {
                    store.VisitedShowroom = true;
                    store.ShowroomSeconds += TickSeconds;
                }

                // TUTORIAL_L1 4.1: route C once he knows the power way and not the code.
                if (store.Route == HintRoute.A && HintTable.BatteryFault(view) && HintTable.FuseBox(view) != null && !HintTable.KnowsCode(view))
                    store.Route = HintRoute.C;
            }

            if (view.Phase == LevelPhase.Night && view.Room == "Street" && view.Speed < 0.3f && view.Unlocked(HintTable.Entry(view)))
                store.WatchSeconds += TickSeconds;
        }

        void Show(HintRule rule, WorldView view)
        {
            var line = new GuidanceLine
            {
                RuleId = rule.Id,
                Text = rule.Line != null ? rule.Line(view) : "",
                Requires = rule.Requires != null ? rule.Requires(view) ?? Array.Empty<string>() : Array.Empty<string>(),
                Action = rule.Action != null ? rule.Action(view) : default,
                ShownAt = store.Clock,
                Focus = rule.Focus != null ? rule.Focus(view) : null,
                Danger = rule.Danger,
            };
            Current = line;
            currentRule = rule;
            store.Fires[rule.Id] = Fires(rule) + 1;
            if (!store.FirstShown.ContainsKey(rule.Id)) store.FirstShown[rule.Id] = store.Clock;
            store.Shown.Add(rule.Id);
            string at = Time.timeSinceLevelLoad.ToString("0.00", CultureInfo.InvariantCulture);
            store.ShownLog.Add($"{view.Phase} t={at} {rule.Id}");
            if (!rule.Danger)
            {
                lastLineAt = store.Clock;
                lastRuleId = rule.Id;
            }

            if (rule.DoneOnShow) store.Done.Add(rule.Id);
            if (view.Phase == LevelPhase.Planning) GuidanceFocus.BoardIntelId = line.Focus;
            Debug.Log($"[DryRun] Guidance: {view.Phase} t={at} {rule.Id} \"{line.Text}\" -> {line.Action}");
            LineShown?.Invoke(line);
            AnyLineShown?.Invoke(line);
        }

        // For reports and failing tests: each rule of the phase with its state now.
        public string Explain()
        {
            if (!started || store == null) return "(guidance not running)";
            WorldView view = WorldView.Capture(memory, store, store.Clock);
            var parts = new List<string>();
            foreach (HintRule rule in rules)
            {
                if (rule.Phase != view.Phase) continue;
                parts.Add($"{rule.Id}: when {rule.When(view)}, done {store.Done.Contains(rule.Id)}/{rule.Done(view)}, fired {Fires(rule)}, applies {Applies(rule)}");
            }

            string facts = $"belt card {HintTable.BeltCard(view) != null}, off his round {HintTable.OffHisRound(view)}, code {HintTable.KnowsCode(view)}, key {view.KeyLevel}, cards {string.Join("/", System.Linq.Enumerable.Select(view.OfKind(IntelKind.KeyCard), r => r.id + ":" + r.facts))}";
            return $"stalled {store.Clock - lastProgressAt:0.0} s, current {Current?.RuleId ?? "none"}, room {view.Room}, {facts}; " + string.Join("; ", parts);
        }

        void Clear()
        {
            Current = null;
            currentRule = null;
        }
    }
}