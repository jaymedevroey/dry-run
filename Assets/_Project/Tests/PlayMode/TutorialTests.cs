using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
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
