using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEngine.TestTools;
using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using static DryRun.Tests.UiKit;

namespace DryRun.Tests
{
    // Shared by the M6.08 UI suites: loading the level in a phase, finding screen elements, a hand-made intel set.
    public static class UiKit
    {
        public const string Front = "Entry/Front", Roof = "Entry/Roof", Street = "Getaway/Street", Alley = "Getaway/Alley";
        public const string CameraId = "Camera/Showroom", Guard = "Guard/Night";

        public static FirstPersonController ThePlayer() => GameObject.Find("Player").GetComponent<FirstPersonController>();

        public static IEnumerator Load(LevelPhase phase)
        {
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            Assert.AreEqual(phase, Session.Phase);
        }

        public static IEnumerator WaitUntil(Func<bool> condition, float seconds, string what)
        {
            for (float t = 0f; t < seconds && !condition(); t += 0.02f)
                yield return null;
            Assert.IsTrue(condition(), "Timed out waiting for " + what);
        }

        public static VisualElement Find(VisualElement root, string name)
        {
            Assert.IsNotNull(root, "the screen was never built");
            VisualElement element = root.Q(name);
            Assert.IsNotNull(element, $"No element {name} in {root.name}");
            return element;
        }

        public static bool Displayed(VisualElement element)
        {
            for (VisualElement e = element; e != null; e = e.hierarchy.parent)
                if (e.resolvedStyle.display == DisplayStyle.None) return false;
            return true;
        }

        // The centre of an element in reference pixels (panel space): what ClickAt takes.
        public static Vector2 Centre(VisualElement element) => element.worldBound.center;

        static IntelRecord Record(string id, IntelKind kind, string label, Vector3 at, string facts = null, Vector3[] path = null) =>
            new IntelRecord { id = id, kind = kind, label = label, position = at, facts = facts, path = path };

        // A small building on three storeys, written by hand (as PlanTests does).
        public static Intel MakeIntel(bool withGetaways = true)
        {
            var intel = new Intel();
            intel.Learn(Record("Room/Showroom", IntelKind.Room, "Showroom", new Vector3(5f, 0f, 3.5f), null,
                new[] { new Vector3(0f, -0.05f, 0f), new Vector3(10f, 2.9f, 7f) }));
            intel.Learn(Record("Room/Office", IntelKind.Room, "Office", new Vector3(1.75f, 0f, 10.75f), null,
                new[] { new Vector3(0f, -0.05f, 9.5f), new Vector3(3.5f, 2.9f, 12f) }));
            intel.Learn(Record("Room/Storage", IntelKind.Room, "Storage", new Vector3(6.75f, -2.6f, 7.25f), null,
                new[] { new Vector3(3.5f, -2.65f, 5f), new Vector3(10f, -0.1f, 9.5f) }));
            intel.Learn(Record("Room/Roof", IntelKind.Room, "Roof", new Vector3(5f, 3.2f, 7f), null,
                new[] { new Vector3(0f, 3.1f, 0f), new Vector3(10f, 9f, 14f) }));
            intel.Learn(Record(Front, IntelKind.Entry, "Front Door", new Vector3(5f, 0f, -0.3f), "tier 2, opens by hand from inside"));
            intel.Learn(Record(Roof, IntelKind.Entry, "Roof Hatch", new Vector3(2f, 3.2f, 13f), "tier 1"));
            intel.Learn(Record("Door/Office", IntelKind.Door, "Office Door", new Vector3(3.5f, 0f, 10.7f), "tier 1, card level 2"));
            intel.Learn(Record(CameraId, IntelKind.Camera, "Camera Showroom", new Vector3(9.5f, 2.7f, 6.5f), null,
                new[] { new Vector3(4f, 0f, 4f), new Vector3(8f, 0f, 1f) }));
            intel.Learn(Record(Guard, IntelKind.Guard, "Night guard", new Vector3(5f, 0f, 1.4f), null,
                new[] { new Vector3(5f, 0f, 1.4f), new Vector3(2.6f, 0f, 5.9f), new Vector3(4.4f, 0f, 10.5f) }));
            intel.Learn(Record("Loot/Tray", IntelKind.Loot, "jewellery tray", new Vector3(8.9f, 1f, 13f), "\u20AC12,000"));
            intel.Learn(Record("Safe/Strong Room", IntelKind.Safe, "Safe", new Vector3(9f, 0.5f, 13f)));
            intel.Learn(Record("FuseBox/Utility", IntelKind.FuseBox, "Fuse box", new Vector3(9.8f, -1.1f, 11.3f)));
            if (withGetaways)
            {
                intel.Learn(Record(Street, IntelKind.Getaway, "Street", new Vector3(13.5f, 0f, -4.5f), "price 0"));
                intel.Learn(Record(Alley, IntelKind.Getaway, "Alley", new Vector3(3f, 0f, 16.4f), "price 1,500"));
            }

            return intel;
        }

        // Every element's name, display and text under a root: a silent alarm must leave this unchanged.
        public static string Snapshot(VisualElement root)
        {
            var lines = new List<string>();
            void Walk(VisualElement e, string path)
            {
                string here = path + "/" + (string.IsNullOrEmpty(e.name) ? e.GetType().Name : e.name);
                string text = e is TextElement t ? t.text : "";
                lines.Add($"{here}|{e.resolvedStyle.display}|{e.style.display.value}|{text}|{e.ClassListContains("is-shown")}");
                foreach (VisualElement child in e.Children()) Walk(child, here);
            }

            Walk(root, "");
            return string.Join("\n", lines);
        }
    }

    // M6.08: the theme against the style guide, the element names of guide 6, the loadout and end screens through
    // their buttons (TDD 8e.6).
    public sealed class UiTests
    {
        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown()
        {
            Time.captureFramerate = 0;
            Time.timeScale = 1f;
        }

        static string Repo => Path.GetFullPath(Path.Combine(Application.dataPath, ".."));

        // Token name to value from guide 3: backticked values, or the first px / ms figure of a cell.
        static Dictionary<string, string> GuideTokens()
        {
            string guide = File.ReadAllText(Path.Combine(Repo, "docs", "UI_STYLE_GUIDE.md"));
            int from = guide.IndexOf("## 3. Tokens", StringComparison.Ordinal);
            int to = guide.IndexOf("## 4. Layers", StringComparison.Ordinal);
            Assert.Greater(from, 0, "guide section 3");
            string section = guide.Substring(from, to - from);
            var tokens = new Dictionary<string, string>();
            var cell = new Regex(@"`(--dr-[a-z0-9-]+)`\s*\|\s*([^|]+)\|");
            foreach (Match m in cell.Matches(section))
            {
                string raw = m.Groups[2].Value.Trim();
                Match tick = Regex.Match(raw, "`([^`]+)`");
                Match unit = Regex.Match(raw, @"(\d+(?:\.\d+)?)\s*(px|ms)");
                string value = tick.Success ? tick.Groups[1].Value : unit.Success ? unit.Groups[1].Value + unit.Groups[2].Value : raw;
                tokens[m.Groups[1].Value] = value;
            }

            return tokens;
        }

        static Dictionary<string, string> UssTokens()
        {
            string uss = File.ReadAllText(Path.Combine(Application.dataPath, "_Project", "UI", "Theme", "Tokens.uss"));
            var tokens = new Dictionary<string, string>();
            foreach (Match m in Regex.Matches(uss, @"(--dr-[a-z0-9-]+)\s*:\s*([^;]+);")) tokens[m.Groups[1].Value] = m.Groups[2].Value.Trim();
            return tokens;
        }

        static string Normal(string value) => Regex.Replace(value, @"\s+", "").ToUpperInvariant();

        [Test]
        public void Tokens_Uss_Matches_The_Style_Guide_Exactly()
        {
            Dictionary<string, string> guide = GuideTokens();
            Dictionary<string, string> uss = UssTokens();
            Assert.Greater(guide.Count, 40, "Control: the guide's token tables were read");
            var wrong = new List<string>();
            foreach (KeyValuePair<string, string> token in guide)
            {
                if (!uss.TryGetValue(token.Key, out string value)) wrong.Add(token.Key + " missing");
                else if (Normal(value) != Normal(token.Value)) wrong.Add($"{token.Key}: uss {value}, guide {token.Value}");
            }

            // The grid row names one token for two alphas: minor is --dr-board-grid, major the extra one.
            Assert.AreEqual(Normal("rgba(30, 35, 40, 0.16)"), Normal(uss["--dr-board-grid-major"]));
            Assert.IsEmpty(wrong, string.Join("\n", wrong));
        }

        // The colours the painting code uses (Tokens.cs) are the same as the theme's.
        [Test]
        public void Painted_Colours_Match_The_Tokens()
        {
            Dictionary<string, string> uss = UssTokens();
            int compared = 0;
            foreach (System.Reflection.FieldInfo field in typeof(Tokens).GetFields())
            {
                if (field.FieldType != typeof(Color)) continue;
                string token = "--dr-" + Regex.Replace(field.Name, @"(?<=[a-z])(?=[A-Z0-9])", "-").ToLowerInvariant();
                if (token == "--dr-board-grid" || token == "--dr-board-grid-major") continue;
                Assert.IsTrue(uss.ContainsKey(token), field.Name + " has no token " + token);
                Assert.AreEqual(uss[token].TrimStart('#').ToUpperInvariant(), ColorUtility.ToHtmlStringRGB((Color)field.GetValue(null)), field.Name);
                compared++;
            }

            Assert.Greater(compared, 20);
        }

        static float Luminance(Color c)
        {
            float Channel(float v) => v <= 0.03928f ? v / 12.92f : Mathf.Pow((v + 0.055f) / 1.055f, 2.4f);
            return 0.2126f * Channel(c.r) + 0.7152f * Channel(c.g) + 0.0722f * Channel(c.b);
        }

        static float Ratio(string a, string b)
        {
            Dictionary<string, string> uss = UssTokens();
            Assert.IsTrue(ColorUtility.TryParseHtmlString(uss[a], out Color ca), a);
            Assert.IsTrue(ColorUtility.TryParseHtmlString(uss[b], out Color cb), b);
            float la = Luminance(ca), lb = Luminance(cb);
            return (Mathf.Max(la, lb) + 0.05f) / (Mathf.Min(la, lb) + 0.05f);
        }

        // Guide 8: WCAG 2.1 ratios of the pairs the screens use, from the token values in Tokens.uss.
        [Test]
        public void Token_Pairs_Meet_The_Contrast_Targets()
        {
            var pairs = new (string fg, string bg, float target)[]
            {
                ("--dr-paper-100", "--dr-ink-800", 4.5f), ("--dr-paper-300", "--dr-ink-800", 4.5f), ("--dr-paper-500", "--dr-ink-800", 4.5f),
                ("--dr-disabled", "--dr-ink-800", 3f), ("--dr-brass", "--dr-ink-800", 3f), ("--dr-brass-ink", "--dr-brass", 4.5f),
                ("--dr-alert-text", "--dr-ink-800", 4.5f), ("--dr-paper-100", "--dr-alert", 4.5f), ("--dr-warn-ink", "--dr-warn", 4.5f),
                ("--dr-warn", "--dr-ink-800", 3f), ("--dr-info", "--dr-ink-800", 3f),
                ("--dr-board-ink", "--dr-board-paper", 4.5f), ("--dr-board-red", "--dr-board-paper", 4.5f),
                ("--dr-board-blue", "--dr-board-paper", 4.5f), ("--dr-board-ochre", "--dr-board-paper", 4.5f),
                ("--dr-board-graphite", "--dr-board-paper", 4.5f), ("--dr-board-route", "--dr-board-paper", 4.5f),
            };
            var report = new List<string>();
            bool failed = false;
            foreach (var pair in pairs)
            {
                float ratio = Ratio(pair.fg, pair.bg);
                report.Add($"{pair.fg} on {pair.bg}: {ratio:0.00} (target {pair.target})");
                if (ratio < pair.target) failed = true;
            }

            Debug.Log("[DryRun] Contrast:\n" + string.Join("\n", report));
            Assert.IsFalse(failed, string.Join("\n", report));
        }
        // ---- guide 6: every named element exists in its screen ----

        static List<string> GuideNames()
        {
            string guide = File.ReadAllText(Path.Combine(Repo, "docs", "UI_STYLE_GUIDE.md"));
            int from = guide.IndexOf("## 6. Screen inventory", StringComparison.Ordinal);
            int to = guide.IndexOf("## 7.", StringComparison.Ordinal);
            string section = guide.Substring(from, to - from);
            var names = new SortedSet<string>(StringComparer.Ordinal);
            foreach (Match m in Regex.Matches(section, @"(?<![\w.-])((?:loadout|plan|end|pause)-[A-Za-z]+(?:-[A-Za-z]+)*(?:-<ToolId>|:<intel id>)?)"))
                names.Add(m.Groups[1].Value);
            return names.ToList();
        }

        static IEnumerable<string> Expand(string name, IEnumerable<string> entries, IEnumerable<string> getaways)
        {
            if (name.EndsWith("-<ToolId>"))
            {
                foreach (ToolDef tool in ToolCatalog.All) yield return name.Replace("<ToolId>", tool.id.ToString());
            }
            else if (name.EndsWith(":<intel id>"))
            {
                foreach (string id in name.StartsWith("plan-entry") ? entries : getaways) yield return name.Replace("<intel id>", id);
            }
            else yield return name;
        }

        [UnityTest]
        public IEnumerator Every_Element_Named_In_The_Guide_Exists_In_Its_Screen()
        {
            List<string> names = GuideNames();
            Debug.Log("[DryRun] Guide 6 names: " + string.Join(", ", names));
            Assert.Greater(names.Count, 25, "Control: the guide's names were read");
            var entries = new[] { Front, Roof };
            var getaways = new[] { Street, Alley };
            var missing = new List<string>();

            // Loadout and end screen and pause: the night without a plan, the keyboard source at load.
            Session.Begin(LevelPhase.Night);
            yield return Load(LevelPhase.Night);
            FirstPersonController player = ThePlayer();
            var roots = new Dictionary<string, VisualElement>
            {
                { "loadout", player.GetComponent<LoadoutScreen>().Root },
                { "end", player.GetComponent<EndScreen>().Root },
                { "pause", player.GetComponent<PauseScreen>().Root },
            };
            foreach (string name in names)
            {
                string screen = name.Substring(0, name.IndexOf('-'));
                if (!roots.TryGetValue(screen, out VisualElement root)) continue;
                foreach (string n in Expand(name, entries, getaways))
                    if (root == null || root.Q(n) == null) missing.Add(n);
            }

            Session.Begin(LevelPhase.Planning);
            Session.Intel = MakeIntel();
            yield return Load(LevelPhase.Planning);
            VisualElement board = ThePlayer().GetComponent<PlanBoard>().Root;
            foreach (string name in names)
            {
                if (!name.StartsWith("plan-")) continue;
                foreach (string n in Expand(name, entries, getaways))
                    if (board == null || board.Q(n) == null) missing.Add(n);
            }

            Assert.IsEmpty(missing, "Named in UI_STYLE_GUIDE 6 but not on its screen: " + string.Join(", ", missing));
        }

        // ---- loadout (6.3) through its buttons ----

        IEnumerator LoadoutWithDriver(Action<Bot> got)
        {
            Session.Begin(LevelPhase.Night);
            yield return Load(LevelPhase.Night);
            FirstPersonController player = ThePlayer();
            Assert.IsTrue(player.GetComponent<LoadoutScreen>().IsOpen, "Control: the loadout opens for the keyboard source");
            var bot = new Bot(player, drivesUi: true);
            yield return null;
            got(bot);
        }

        [UnityTest]
        public IEnumerator Loadout_Refuses_A_Tool_That_Does_Not_Fit_And_Start_Closes_It()
        {
            Bot bot = null;
            yield return LoadoutWithDriver(b => bot = b);
            var screen = bot.Player.GetComponent<LoadoutScreen>();
            Assert.IsTrue(screen.IsOpen, "A source that drives the screens keeps the loadout open");
            Assert.IsTrue(bot.Player.Frozen);

            // Take everything out, then the lock pick (1) and the crowbar (2): 3 of 4 slots.
            foreach (ToolDef tool in ToolCatalog.All)
                if (Find(screen.Root, "loadout-tool-" + tool.id).ClassListContains("is-checked"))
                    yield return bot.Click("loadout-tool-" + tool.id);
            yield return bot.Click("loadout-tool-LockPick");
            yield return bot.Click("loadout-tool-Crowbar");
            Assert.AreEqual("Slots 3 / 4", ((Label)Find(screen.Root, "loadout-slots")).text);

            yield return bot.TryClick("loadout-tool-Drill");
            Assert.AreEqual("loadout-tool-Drill", UiInput.LastHandled);
            Assert.AreEqual("disabled", UiInput.LastRefusal, "The drill takes 3 slots; 1 is left");
            Assert.IsFalse(Find(screen.Root, "loadout-tool-Drill").ClassListContains("is-checked"), "A refused chip does not toggle");
            Assert.AreEqual("Slots 3 / 4", ((Label)Find(screen.Root, "loadout-slots")).text);

            yield return bot.Click("loadout-start");
            Assert.IsFalse(screen.IsOpen);
            Assert.IsFalse(bot.Player.Frozen, "Start unfreezes the player");
            CollectionAssert.AreEquivalent(new[] { ToolId.LockPick, ToolId.Crowbar }, Inventory.Of(bot.Player).Loadout.Select(t => t.id).ToArray());

            Vector3 start = bot.Player.transform.position;
            bot.Input.frame.move = Vector2.up;
            yield return bot.Wait(0.5f);
            Assert.Greater(Vector3.Distance(start, bot.Player.transform.position), 0.5f, "He walks once the screen is gone");
        }

        // Lesson 15: the loadout opens at scene start and must yield to a plain scripted source at any frame.
        [UnityTest]
        public IEnumerator Loadout_Yields_To_A_Scripted_Source_That_Does_Not_Drive_The_Screens_At_Any_Frame()
        {
            foreach (int frames in new[] { 0, 7, 31 })
            {
                Bot driver = null;
                yield return LoadoutWithDriver(b => driver = b);
                var screen = driver.Player.GetComponent<LoadoutScreen>();
                for (int i = 0; i < frames; i++) yield return null;
                Assert.IsTrue(screen.IsOpen, $"Control: still open after {frames} frames for the driving source");

                var plain = new Bot(driver.Player);
                yield return null;
                Assert.IsFalse(screen.IsOpen, $"A plain scripted source closes the loadout (after {frames} frames)");
                Assert.IsFalse(driver.Player.Frozen);
                Assert.IsFalse(UiKit.Displayed(screen.Root), "Nothing of the screen is left on screen");
            }
        }

        // ---- end screen (6.6) ----

        IEnumerator NightWithoutScreens(Action<Bot> got)
        {
            Bot bot = null;
            yield return LoadoutWithDriver(b => bot = b);
            yield return bot.Click("loadout-start");
            GameObject.Find("Level/Security").SetActive(false);
            got(bot);
        }

        [UnityTest]
        public IEnumerator End_Screen_Retry_Reloads_The_Night_Keeping_Heat_And_Plan_Loads_The_Board()
        {
            Bot bot = null;
            yield return NightWithoutScreens(b => bot = b);
            HeistState heist = HeistState.Instance;
            var end = bot.Player.GetComponent<EndScreen>();
            Assert.IsFalse(end.IsOpen, "Control: no end screen while the night runs");
            heist.Arrest("An officer");
            yield return null;
            yield return null;
            Assert.IsTrue(end.IsOpen);
            Assert.AreEqual("ARRESTED", ((Label)Find(end.Root, "end-title")).text);
            Assert.AreEqual(3, Session.Heat, "Control: the arrest cost three heat");

            yield return bot.Click("end-retry");
            yield return WaitUntil(() => HeistState.Instance != null && HeistState.Instance != heist && HeistState.Instance.Current == HeistState.Phase.Stealth, 5f, "the night again");
            Assert.AreEqual(LevelPhase.Night, Session.Phase);
            Assert.AreEqual(3, Session.Heat, "A retry keeps the heat (GDD 13.8)");

            yield return null;
            bot = new Bot(ThePlayer(), drivesUi: true);
            yield return null;
            yield return bot.Click("loadout-start");
            heist = HeistState.Instance;
            heist.Arrest("An officer");
            yield return null;
            yield return null;
            yield return bot.Click("end-plan");
            yield return WaitUntil(() => Session.Phase == LevelPhase.Planning && GameObject.Find("Player") != null
                && ThePlayer().GetComponent<PlanBoard>().IsOpen, 5f, "the plan board");
        }

        [UnityTest]
        public IEnumerator End_Screen_Keys_R_And_P_Still_Work()
        {
            Bot bot = null;
            yield return NightWithoutScreens(b => bot = b);
            HeistState heist = HeistState.Instance;
            heist.Arrest("An officer");
            yield return null;
            bot.Input.frame.restart = true;
            yield return WaitUntil(() => HeistState.Instance != null && HeistState.Instance != heist, 5f, "R to reload the night");
            Assert.AreEqual(LevelPhase.Night, Session.Phase);

            yield return null;
            yield return null;
            bot = new Bot(ThePlayer());
            yield return null;
            heist = HeistState.Instance;
            heist.Arrest("An officer");
            yield return null;
            bot.Input.frame.plan = true;
            yield return WaitUntil(() => Session.Phase == LevelPhase.Planning && GameObject.Find("Player") != null
                && ThePlayer().GetComponent<PlanBoard>().IsOpen, 5f, "P to open the plan board");
        }
    }
}