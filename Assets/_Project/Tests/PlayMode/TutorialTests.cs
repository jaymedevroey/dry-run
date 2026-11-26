using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using DryRun.Tutorial;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6.12 (#146), TUTORIAL_L1 7: L1 as the guided first heist. The acceptance bot (GuidedBot) acts only on what the
    // guidance shows; the controls show that without the guidance, or with a line taken out, it does not finish.
    public class TutorialTests
    {
        readonly List<string> violations = new List<string>();
        readonly List<GuidanceLine> lines = new List<GuidanceLine>();

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            GameOptions.ResetToDefaults();
            Guidance.TableOverride = null;
            violations.Clear();
            lines.Clear();
            Guidance.AnyLineShown += Check;
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            Guidance.AnyLineShown -= Check;
            Guidance.TableOverride = null;
            GameOptions.ResetToDefaults();
            Time.captureFramerate = 0;
        }

        // T3's check, on every line of every test: whatever a line names is in the intel when it is shown.
        void Check(GuidanceLine line)
        {
            lines.Add(line);
            foreach (string id in line.Requires)
                if (!Session.Intel.Knows(id)) violations.Add($"{line.RuleId} names {id} before it is known");
        }

        static IEnumerator LoadDay()
        {
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
        }

        static string Report(GuidedBot bot)
        {
            RunStore store = RunStore.For(Session.Intel);
            string phases = string.Join(", ", bot.PhaseSeconds.Select(p => $"{p.Key} {GuidedBot.F(p.Value)} s"));
            return $"shown: {string.Join(" | ", store.ShownLog)}\nphases: {phases}";
        }

        // T1: the guided loop on route A, from the day visit to the drive-off, everything live.
        [UnityTest, Timeout(900000)]
        public IEnumerator Guided_Bot_Completes_The_Loop_On_Route_A()
        {
            var bot = new GuidedBot();
            yield return LoadDay();
            bot.Attach();
            var log = new GameObject("Tutorial Night Log").AddComponent<NightLog>();
            Object.DontDestroyOnLoad(log.gameObject);
            try
            {
                yield return bot.Play(1500f);
            }
            finally
            {
                Object.Destroy(log.gameObject);
            }
            Debug.Log("[DryRun] Tutorial T1: " + Report(bot));
            if (Guidance.Instance != null) Debug.Log("[DryRun] Tutorial T1 rules: " + Guidance.Instance.Explain());
            foreach (string acted in bot.Acted) Debug.Log("[DryRun] Tutorial T1 acted: " + acted);
            HeistState heist = HeistState.Instance;
            Assert.AreEqual(LevelPhase.Night, Session.Phase, "Reached the night: " + Report(bot));
            Assert.IsNull(bot.Aborted, "The bot gave up: " + bot.Aborted);
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current, "Drove off: " + Report(bot));
            Assert.IsNull(heist.Kind, "No alarm: " + heist.AlarmReason);
            Assert.AreEqual(RunOutcome.Clean, heist.Result, heist.Outcome);
            Assert.AreEqual(55000, heist.Loot, "The full take");
            CollectionAssert.IsEmpty(violations, "T3: lines named only what was known");
        }

        // One guided loop from the day visit, for the controls and T8: what it ended with.
        IEnumerator Loop(GuidedBot bot, float seconds = 1500f)
        {
            yield return LoadDay();
            bot.Attach();
            yield return bot.Play(seconds);
            Debug.Log("[DryRun] Tutorial loop: " + Report(bot));
        }

        static bool Clean() =>
            Session.Phase == LevelPhase.Night && HeistState.Instance != null && HeistState.Instance.Current == HeistState.Phase.Ended &&
            HeistState.Instance.Result == RunOutcome.Clean && HeistState.Instance.Loot == 55000;

        // Control: the same bot with the guidance off acts on nothing, and the loop does not happen.
        [UnityTest, Timeout(300000)]
        public IEnumerator Control_Without_Guidance_The_Guided_Bot_Does_Nothing()
        {
            GameOptions.Guidance = false;
            var bot = new GuidedBot();
            yield return LoadDay();
            bot.Attach();
            Vector3 start = bot.Bot.Player.transform.position;
            yield return bot.Play(300f);
            Assert.AreEqual(LevelPhase.Day, Session.Phase, "Never left the day");
            Assert.AreEqual(0, bot.Acted.Count, "Acted on nothing");
            Assert.Less(Vector3.Distance(start, bot.Bot.Player.transform.position), 0.5f, "Never moved");
            Assert.IsNull(PlayerSenses.GuardRoute(), "Never read the rota");
        }

        // Controls with a line taken out of the table (a wrong table): each is a beat the loop cannot do without.
        // Measured while building it: without D6n the bot still ended up behind the staff door (t=172 s, standing by
        // it when the manager came through), so the tailgate cue is not a control; the staff room line is.
        [UnityTest, Timeout(600000)]
        public IEnumerator Control_Without_The_Staff_Room_Line_The_Loop_Does_Not_Finish()
        {
            Guidance.TableOverride = () => HintTable.L1().Where(r => r.Id != "D7d").ToList();
            var bot = new GuidedBot();
            var errors = new List<string>();
            yield return Safely(Loop(bot), errors);
            Debug.Log($"[DryRun] Tutorial control without D7d: phase {Session.Phase}, rota {(PlayerSenses.GuardRoute() != null ? "read" : "not read")}, errors {string.Join("; ", errors)}, {Report(bot)}");
            Assert.IsFalse(Clean(), "Without D7d the guided bot must not finish clean: " + Report(bot));
            Assert.IsNull(PlayerSenses.GuardRoute(), "It never found the board with the rota");
        }

        [UnityTest, Timeout(600000)]
        public IEnumerator Control_Without_The_Card_Lift_Line_The_Loop_Does_Not_Finish()
        {
            Guidance.TableOverride = () => HintTable.L1().Where(r => r.Id != "N4").ToList();
            var bot = new GuidedBot();
            yield return Loop(bot);
            Assert.AreEqual(LevelPhase.Night, Session.Phase, "Control: the day and the plan still work");
            Assert.IsFalse(Clean(), "Without N4 the guided bot must not finish clean: " + Report(bot));
            Assert.Less(HeistState.Instance.Loot, 8000, "Nothing from the secure wing");
        }

        // The brief's mutation for T1. Reported as measured: the rota and the checklist hang 0.3 m apart, so the look
        // D7r asks for reads both, and D7a is a fallback for a player who reads only the rota.
        [UnityTest, Timeout(600000)]
        public IEnumerator Mutation_Without_D7a_Measured()
        {
            Guidance.TableOverride = () => HintTable.L1().Where(r => r.Id != "D7a").ToList();
            var bot = new GuidedBot();
            yield return Loop(bot);
            Debug.Log($"[DryRun] Tutorial mutation D7a removed: clean {Clean()}, code known {PlayerSenses.KnowsAlarmCode()}, {Report(bot)}");
            Assert.IsTrue(PlayerSenses.KnowsAlarmCode() || !Clean(), "Without the code the night cannot be clean");
        }

        // Steps a coroutine (nested ones included) and records an exception instead of failing the test with it.
        static IEnumerator Safely(IEnumerator root, List<string> errors)
        {
            var stack = new Stack<IEnumerator>();
            stack.Push(root);
            while (stack.Count > 0)
            {
                bool more;
                try
                {
                    more = stack.Peek().MoveNext();
                }
                catch (System.Exception e)
                {
                    errors.Add(e.Message);
                    yield break;
                }

                if (!more)
                {
                    stack.Pop();
                    continue;
                }

                if (stack.Peek().Current is IEnumerator nested) stack.Push(nested);
                else yield return stack.Peek().Current;
            }
        }

        // The #148 expert's whole run (PreparedPlayer: route A without a word of guidance) with the guidance on.
        IEnumerator Expert(List<string> errors, bool dayOnly = false)
        {
            var player = new PreparedPlayer();
            yield return LoadDay();
            yield return Safely(player.DayVisit(), errors);
            if (dayOnly || errors.Count > 0) yield break;
            yield return Safely(player.PlanBoard(), errors);
            float waited = 0f;
            while (!(Session.Phase == LevelPhase.Night && HeistState.Instance != null && GameObject.Find("Level/Security/Guard") != null) && waited < 10f)
            {
                waited += Time.deltaTime;
                yield return null;
            }

            yield return null;
            yield return null;
            yield return Safely(player.Night(), errors);
        }

        // T2: a player ahead of the guidance hears at most one opener per phase.
        [UnityTest, Timeout(900000)]
        public IEnumerator Guidance_Falls_Silent_For_A_Player_Ahead_Of_It()
        {
            var errors = new List<string>();
            yield return Expert(errors);
            RunStore store = RunStore.For(Session.Intel);
            string shown = string.Join(" | ", store.ShownLog);
            Debug.Log($"[DryRun] Tutorial T2 expert: {store.Shown.Count} lines: {shown}; expert run {(errors.Count == 0 ? "finished" : "stopped: " + errors[0])}, take {(HeistState.Instance != null ? HeistState.Instance.Loot : 0)}");
            Assert.LessOrEqual(store.Shown.Count, 3, "At most one opener per phase for the expert: " + shown);
            CollectionAssert.IsEmpty(violations, "T3 over the expert run");
        }

        // T2's mutation: with every stall at 0 the same expert hears more than three lines.
        [UnityTest, Timeout(600000)]
        public IEnumerator Mutation_All_Stalls_Zero_Talks_Over_The_Expert()
        {
            Guidance.TableOverride = () =>
            {
                List<HintRule> rules = HintTable.L1();
                foreach (HintRule rule in rules) rule.Stall = 0f;
                return rules;
            };
            var errors = new List<string>();
            yield return Expert(errors, true);
            RunStore store = RunStore.For(Session.Intel);
            Debug.Log($"[DryRun] Tutorial T2 mutation: {store.Shown.Count} lines over the expert's day: {string.Join(" | ", store.ShownLog)}");
            Assert.Greater(store.Shown.Count, 3, "Stall gating off: the expert hears more than the openers");
        }

        // T3's fixture: a rule that names the safe code note before it is known is caught by the check.
        [UnityTest, Timeout(120000)]
        public IEnumerator No_Line_Names_Anything_Unknown()
        {
            Guidance.TableOverride = () =>
            {
                List<HintRule> rules = HintTable.L1();
                rules.Insert(0, new HintRule
                {
                    Id = "FX", Phase = LevelPhase.Day, Beat = -1, Stall = 0f, DoneOnShow = true,
                    Requires = _ => new[] { "Pickups/Safe Code Note" },
                    Line = _ => "The safe code is on the office desk.",
                });
                return rules;
            };
            yield return LoadDay();
            for (float t = 0f; t < 5f; t += Time.deltaTime) yield return null;
            Assert.IsTrue(lines.Any(l => l.RuleId == "FX"), "The fixture line was shown");
            Assert.IsTrue(violations.Any(v => v.StartsWith("FX")), "The check caught it: " + string.Join("; ", violations));
            Assert.IsFalse(violations.Any(v => !v.StartsWith("FX")), "Only the fixture: " + string.Join("; ", violations));
        }
        // T4: with the option off, 120 s of the day visit and the plan phase show nothing.
        [UnityTest, Timeout(300000)]
        public IEnumerator Guidance_Off_Shows_Nothing()
        {
            GameOptions.Guidance = false;
            yield return LoadDay();
            var bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            for (float t = 0f; t < 120f; t += Time.deltaTime)
            {
                Assert.IsNull(Guidance.Instance != null ? Guidance.Instance.Current : null, "No line by day");
                yield return null;
            }

            Session.Load(LevelPhase.Planning);
            yield return null;
            yield return null;
            for (float t = 0f; t < 60f; t += Time.deltaTime)
            {
                Assert.IsNull(Guidance.Instance != null ? Guidance.Instance.Current : null, "No line on the plan board");
                Assert.IsNull(GuidanceFocus.BoardIntelId, "No board focus");
                yield return null;
            }

            Assert.AreEqual(LevelPhase.Planning, Session.Phase);
            CollectionAssert.IsEmpty(lines, "Zero lines");
            GuidanceLayer layer = Object.FindAnyObjectByType<GuidanceLayer>();
            Assert.IsTrue(layer == null || !layer.Showing, "The layer shows nothing");
        }

        // T5: with a line on screen the player moves freely: the layer is display only.
        [UnityTest, Timeout(120000)]
        public IEnumerator Guidance_Never_Gates_Input()
        {
            yield return LoadDay();
            var player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            var bot = new Bot(player);
            for (float t = 0f; t < 10f && (Guidance.Instance == null || Guidance.Instance.Current == null); t += Time.deltaTime) yield return null;
            Assert.IsNotNull(Guidance.Instance.Current, "A line shows (D0)");
            GuidanceLayer layer = Object.FindAnyObjectByType<GuidanceLayer>();
            Assert.IsNotNull(layer, "The guidance layer exists");
            Assert.IsTrue(layer.Showing, "The line is on screen");
            Vector3 start = player.transform.position;
            player.SetLook(0f, 0f);
            bot.Input.frame.move = Vector2.up;
            for (float t = 0f; t < 1f; t += Time.deltaTime)
            {
                Assert.IsFalse(player.Frozen, "Never frozen");
                yield return null;
            }

            bot.Input.frame.move = Vector2.zero;
            Assert.IsNotNull(Guidance.Instance.Current, "Still showing");
            Assert.GreaterOrEqual(Vector3.Distance(start, player.transform.position), 2f, "Moved 2 m in 1 s with a line showing");
        }

        // T6: a silent alarm changes no line (GDD 13.2); the control proves the check bites.
        [UnityTest, Timeout(120000)]
        public IEnumerator Silent_Alarm_Changes_No_Line()
        {
            yield return SilentAlarmCase(false);
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator Control_A_Rule_On_Silent_Alarms_Changes_The_Line()
        {
            Guidance.TableOverride = () =>
            {
                List<HintRule> rules = HintTable.L1();
                rules.Add(new HintRule { Id = "FXS", Phase = LevelPhase.Night, Beat = 30, Danger = true, When = _ => HeistState.Instance != null && HeistState.Instance.Kind == AlarmKind.Silent, Line = _ => "They know." });
                return rules;
            };
            yield return SilentAlarmCase(true);
        }

        IEnumerator SilentAlarmCase(bool expectChange)
        {
            Session.Begin(LevelPhase.Night);
            Session.Plan = new Plan { entryId = HintTable.BackDoor, getawayId = "Getaway Spots/Street", loadout = new List<ToolId> { ToolId.LockPick } };
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            foreach (IntelSubject subject in IntelSubject.Active)
                if (subject.id == HintTable.BackDoor) Session.Intel.Learn(subject.Describe());
            var bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            for (float t = 0f; t < 10f && (Guidance.Instance == null || Guidance.Instance.Current == null); t += Time.deltaTime) yield return null;
            GuidanceLine before = Guidance.Instance.Current;
            Assert.IsNotNull(before, "A line shows (N0)");
            HeistState.Instance.RaiseAlarm(AlarmKind.Silent, "test: a camera saw you", null);
            Assert.AreEqual(AlarmKind.Silent, HeistState.Instance.Kind);
            bool changed = false;
            for (float t = 0f; t < 5f; t += Time.deltaTime)
            {
                if (Guidance.Instance.Current != before) changed = true;
                yield return null;
            }

            Assert.AreEqual(expectChange, changed, expectChange ? "Control: a rule on silent alarms shows" : "The silent alarm changed nothing for 5 s");
        }
        // T7: the tailgate cue shows only while its three conditions hold, over two cycles of the staff door.
        [UnityTest, Timeout(300000)]
        public IEnumerator Tailgate_Now_Line_Follows_The_World()
        {
            yield return TailgateCase(false);
        }

        [UnityTest, Timeout(300000)]
        public IEnumerator Control_Day_Guard_Facing_The_Door_Means_No_Tailgate_Cue()
        {
            yield return TailgateCase(true);
        }

        IEnumerator TailgateCase(bool guardFacesDoor)
        {
            Guidance.TableOverride = () => HintTable.L1().Where(r => r.Id == "D6n").ToList();
            yield return LoadDay();
            var player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            var bot = new Bot(player);
            foreach (IntelSubject subject in IntelSubject.Active)
                if (subject.id == HintTable.StaffDoor) Session.Intel.Learn(subject.Describe());
            Door door = GameObject.Find("Level/Doors/Staff Door").GetComponent<Door>();
            Civilian dayGuard = Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude).FirstOrDefault(c => c.role == Civilian.Role.Guard);
            yield return bot.WalkTo(new Vector3(5.05f, 0f, 6.0f));
            int opened = 0, cueFrames = 0, wrongFrames = 0;
            bool wasOpen = false;
            float shutFor = 0f;
            for (float t = 0f; t < 400f && opened < 3; t += Time.deltaTime)
            {
                if (guardFacesDoor && dayGuard != null)
                {
                    Vector3 to = door.DoorwayCenter - dayGuard.transform.position;
                    dayGuard.transform.rotation = Quaternion.Euler(0f, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f);
                }

                if (door.IsOpen && !wasOpen) opened++;
                wasOpen = door.IsOpen;
                shutFor = door.IsOpen ? 0f : shutFor + Time.deltaTime;
                bot.LookAt(door.leaf.bounds.center);
                GuidanceLine line = Guidance.Instance.Current;
                if (line != null && line.RuleId == "D6n")
                {
                    cueFrames++;
                    // Withdrawn within one tick once the door is shut.
                    if (shutFor > Guidance.TickSeconds + 0.05f) wrongFrames++;
                }

                yield return null;
            }

            Debug.Log($"[DryRun] Tutorial T7 (guard faces the door {guardFacesDoor}): door opened {opened} times, cue frames {cueFrames}, frames shown with the door shut {wrongFrames}, shown {string.Join(",", RunStore.For(Session.Intel).ShownLog)}");
            Assert.GreaterOrEqual(opened, 2, "Two cycles of the staff door");
            Assert.AreEqual(0, wrongFrames, "Never shown with the door shut");
            if (guardFacesDoor) Assert.AreEqual(0, cueFrames, "Control: the day guard faces the door, no cue");
            else Assert.Greater(cueFrames, 0, "The cue showed");
        }
        // T8: two guided loops give the same line sequence.
        [UnityTest, Timeout(900000)]
        public IEnumerator Guidance_Is_Deterministic()
        {
            var first = new GuidedBot();
            yield return Loop(first);
            List<string> a = RunStore.For(Session.Intel).Shown.ToList();
            var second = new GuidedBot();
            yield return Loop(second);
            List<string> b = RunStore.For(Session.Intel).Shown.ToList();
            Assert.Greater(a.Count, 10, "A real loop");
            CollectionAssert.AreEqual(a, b, $"Same lines: {string.Join(",", a)} / {string.Join(",", b)}");
        }
    }

    // Test-side record for the report (never read by the bot): the guard's state changes and every alarm, with
    // where the player was.
    public sealed class NightLog : MonoBehaviour
    {
        Guard guard;
        Guard.State last;
        HeistState heist;

        void Update()
        {
            if (Session.Phase != LevelPhase.Night) return;
            if (heist != HeistState.Instance && HeistState.Instance != null)
            {
                heist = HeistState.Instance;
                heist.AlarmRaised += (kind, reason) => Log($"ALARM {kind}: {reason}");
                GameObject found = GameObject.Find("Level/Security/Guard");
                guard = found != null ? found.GetComponent<Guard>() : null;
                if (guard != null) last = guard.Current;
            }

            if (guard != null && guard.Current != last)
            {
                last = guard.Current;
                Log($"guard {last} at ({GuidedBot.F(guard.transform.position.x)}, {GuidedBot.F(guard.transform.position.z)})");
            }
        }

        static void Log(string what)
        {
            GameObject player = GameObject.Find("Player");
            Vector3 p = player != null ? player.transform.position : Vector3.zero;
            Debug.Log($"[DryRun] Tutorial night t={GuidedBot.F(Time.timeSinceLevelLoad)}: {what}; player at ({GuidedBot.F(p.x)}, {GuidedBot.F(p.z)})");
        }
    }
}
