using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Tests
{
    // M6-start-capture: what happens to a first-time player, read from the game's own state. Records, from the moment
    // the scene loaded (spawn) and from the moment the player first had control (not frozen), the first time any
    // watcher's meter rose, reached 0.4 and reached 1, every guard state change, the day visit's warnings and outcome,
    // the night's alarms and how it ended. Every entry names the observer, the rule and the state change.
    [DefaultExecutionOrder(1000)]
    public sealed class NaiveRecorder : MonoBehaviour
    {
        public float Spawn { get; private set; }
        public float Control { get; private set; } = -1f;
        public float? FirstSeen, Seen04, Seen1, Warned, Alarm, Caught, Ejected;
        public string FirstSeenBy, Seen04By, Seen1By, AlarmBy, CaughtBy, EjectedBy;
        public readonly List<string> Chain = new List<string>();

        FirstPersonController player;
        HeistState heist;
        Recon recon;
        Guard guard;
        Guard.State guardState;
        readonly Dictionary<MonoBehaviour, float> meters = new Dictionary<MonoBehaviour, float>();
        readonly List<MonoBehaviour> watchers = new List<MonoBehaviour>();
        float rescan;
        float nextTrace = 10f;

        public static NaiveRecorder Attach()
        {
            var recorder = new GameObject("Naive Recorder").AddComponent<NaiveRecorder>();
            recorder.Begin();
            return recorder;
        }

        void Begin()
        {
            Spawn = 0f;   // the scene load is the spawn: every clock in the night and the day runs from it
            heist = HeistState.Instance;
            player = heist.Player;
            recon = Recon.Instance;
            GameObject found = GameObject.Find("Level/Security/Guard");
            guard = found != null && found.activeInHierarchy ? found.GetComponent<Guard>() : null;
            if (guard != null) guardState = guard.Current;
            heist.AlarmRaised += (kind, reason) =>
            {
                Alarm ??= Now;
                AlarmBy ??= $"{kind}: {reason}";
                Note($"alarm {kind}: {reason} (source {heist.AlarmSource?.ToString("F1") ?? "none"})");
            };
            heist.RunEnded += () =>
            {
                Note($"night ended: {heist.Result}, \"{heist.Outcome}\"");
                if (heist.Result != RunOutcome.Arrested) return;
                Caught ??= Now;
                CaughtBy ??= heist.Outcome;
            };
            if (recon != null)
                recon.Changed += state =>
                {
                    Note($"day visit {state} (witness {recon.LastWitness ?? "-"}, zone {Recon.ZoneOf(player.transform.position)})");
                    if (state == Recon.State.Warned) Warned ??= Now;
                    if (state != Recon.State.Ejected) return;
                    Ejected ??= Now;
                    EjectedBy ??= recon.LastWitness;
                };
            Note($"spawn at {Flat(player.transform.position)}, yaw {player.Yaw:0}, frozen {player.Frozen}" +
                 (guard != null ? $"; guard {guard.Current} at {Flat(guard.transform.position)}, yaw {guard.transform.eulerAngles.y:0}" : ""));
        }

        float Now => Time.timeSinceLevelLoad - Spawn;

        public bool Over => (heist != null && heist.Current == HeistState.Phase.Ended) || (recon != null && recon.Over);

        void Update()
        {
            if (player == null) return;
            if (Control < 0f && !player.Frozen)
            {
                Control = Now;
                Note("player has control at " + Flat(player.transform.position) +
                     (guard != null ? $"; guard {guard.Current} at {Flat(guard.transform.position)}, {Distance(guard):0.0} m" : ""));
            }

            if (guard != null && Now >= nextTrace)
            {
                nextTrace += 10f;
                Note($"trace: player {Flat(player.transform.position)}, guard {guard.Current} at {Flat(guard.transform.position)} yaw {guard.transform.eulerAngles.y:0}, {Distance(guard):0.0} m, meter {guard.Meter:0.00}");
            }

            rescan -= Time.deltaTime;
            if (rescan <= 0f)
            {
                rescan = 0.5f;
                foreach (MonoBehaviour behaviour in FindObjectsByType<MonoBehaviour>())
                    if (behaviour is IWatcher && !watchers.Contains(behaviour)) watchers.Add(behaviour);
            }

            foreach (MonoBehaviour watcher in watchers)
            {
                if (watcher == null) continue;
                float meter = ((IWatcher)watcher).Meter;
                meters.TryGetValue(watcher, out float before);
                meters[watcher] = meter;
                string who = Who(watcher);
                if (before <= 0f && meter > 0f)
                {
                    Note($"{who} starts to make him out at {Distance(watcher):0.0} m ({Where()})");
                    FirstSeen ??= Now;
                    FirstSeenBy ??= who;
                }

                if (before < 0.4f && meter >= 0.4f)
                {
                    Note($"{who} meter 0.4 at {Distance(watcher):0.0} m");
                    Seen04 ??= Now;
                    Seen04By ??= who;
                }

                if (before < 1f && meter >= 1f)
                {
                    Note($"{who} meter 1.0 at {Distance(watcher):0.0} m");
                    Seen1 ??= Now;
                    Seen1By ??= who;
                }
            }

            if (guard != null && guard.Current != guardState)
            {
                Note($"guard {guardState} -> {guard.Current} at {Flat(guard.transform.position)}, {Distance(guard):0.0} m from him, meter {guard.Meter:0.00}");
                guardState = guard.Current;
            }
        }

        string Where() => $"player at {Flat(player.transform.position)} in {Recon.ZoneOf(player.transform.position)} zone";

        string Who(MonoBehaviour watcher)
        {
            if (watcher is Guard) return "night guard";
            if (watcher is SecurityCamera) return watcher.name;
            if (watcher is Civilian civilian) return $"{civilian.role} {watcher.name}";
            return watcher.GetType().Name + " " + watcher.name;
        }

        float Distance(MonoBehaviour watcher) => Vector3.Distance(Flat3(watcher.transform.position), Flat3(player.transform.position));

        static Vector3 Flat3(Vector3 v) => new Vector3(v.x, 0f, v.z);

        static string Flat(Vector3 v) => string.Format(CultureInfo.InvariantCulture, "({0:0.0}, {1:0.0})", v.x, v.z);

        void Note(string what) => Chain.Add(string.Format(CultureInfo.InvariantCulture, "{0,7:0.00} s  {1}", Now, what));

        static string T(float? t) => t.HasValue ? t.Value.ToString("0.0", CultureInfo.InvariantCulture) : "-";

        public string Summary(string scenario)
        {
            var text = new StringBuilder();
            text.Append(string.Format(CultureInfo.InvariantCulture,
                "[DryRun] Naive | {0} | control {1} | first seen {2} ({3}) | 0.4 {4} ({5}) | 1.0 {6} ({7}) | warned {8} | ejected {9} ({10}) | alarm {11} ({12}) | caught {13} ({14})",
                scenario, T(Control), T(FirstSeen), FirstSeenBy ?? "-", T(Seen04), Seen04By ?? "-", T(Seen1), Seen1By ?? "-",
                T(Warned), T(Ejected), EjectedBy ?? "-", T(Alarm), AlarmBy ?? "-", T(Caught), CaughtBy ?? "-"));
            foreach (string line in Chain) text.Append("\n    ").Append(line);
            return text.ToString();
        }

        // Runs a bot step frame by frame and stops it the moment the run is over (an arrested or ejected player is
        // frozen, and a walk would otherwise fail as stuck).
        public IEnumerator Until(IEnumerator root)
        {
            var stack = new Stack<IEnumerator>();
            stack.Push(root);
            while (stack.Count > 0)
            {
                if (Over) yield break;
                IEnumerator top = stack.Peek();
                if (!top.MoveNext())
                {
                    stack.Pop();
                    continue;
                }

                if (top.Current is IEnumerator nested)
                {
                    stack.Push(nested);
                    continue;
                }

                yield return top.Current;
            }
        }

        // Waits until the run is over or the clock from spawn reaches the given time.
        public IEnumerator Idle(float untilSeconds)
        {
            while (!Over && Now < untilSeconds) yield return null;
        }

        public float Elapsed => Now;
    }
}
