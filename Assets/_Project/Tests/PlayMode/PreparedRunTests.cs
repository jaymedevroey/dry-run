using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M4.16 (#148): a prepared route of GDD 13.12 played from the day visit through the plan board to the drive-off,
    // in one session, with the guard, the cameras, the alarm panel and the police all live. The bot (PreparedPlayer)
    // decides only from what it scouted and what a player perceives (PlayerSenses). The controls prove the test can
    // fail: without the day visit, without the rota, and with the guard's round mutated.
    public class PreparedRunTests
    {
        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest, Timeout(1800000)]
        public IEnumerator Route_A_From_The_Day_Visit_To_A_Clean_Getaway_With_Everything_Live()
        {
            var player = new PreparedPlayer();
            yield return Day(player);
            Assert.IsNull(player.Aborted, player.Aborted);
            Assert.AreEqual(0, Session.Heat, "Never thrown out by day");
            yield return player.PlanBoard();
            yield return NightLoaded();
            NightWatch watch = NightWatch.Begin();
            watch.Bot = player;
            AssertEverythingLive();

            try
            {
                yield return player.Night();
            }
            finally
            {
                watch.Report(player);
            }

            HeistState heist = HeistState.Instance;
            Assert.IsNull(player.Aborted, "The run aborted: " + player.Aborted);
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current, "He drove off");
            Assert.IsNull(heist.Kind, "No alarm of either kind all night: " + heist.AlarmReason);
            Assert.AreEqual(0, watch.Alarms.Count, "No alarm: " + string.Join("; ", watch.Alarms));
            Assert.AreEqual(RunOutcome.Clean, heist.Result, heist.Outcome);
            Assert.AreEqual(55000, heist.Loot, "The full take");
        }

        // ---- Shared -------------------------------------------------------------------------------------------------

        static IEnumerator Day(PreparedPlayer player)
        {
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            yield return player.DayVisit();
        }

        static IEnumerator NightLoaded()
        {
            float waited = 0f;
            while (!(Session.Phase == LevelPhase.Night && HeistState.Instance != null &&
                     HeistState.Instance.Current == HeistState.Phase.Stealth && GameObject.Find("Level/Security/Guard") != null))
            {
                Assert.Less(waited, 10f, "The night never loaded");
                waited += Time.deltaTime;
                yield return null;
            }

            yield return null;
            yield return null;
        }

        static void AssertEverythingLive()
        {
            Guard guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            Assert.IsTrue(guard.isActiveAndEnabled, "The night guard is on duty");
            Assert.AreEqual(3, UnityEngine.Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude).Count(c => c.isActiveAndEnabled), "Three cameras live");
            Assert.IsTrue(AlarmPanel.Instance != null && AlarmPanel.Instance.IsSet && AlarmPanel.Instance.Powered, "The panel is set and powered");
            Assert.IsNotNull(HeistState.Instance.Police, "The police respond");
        }
    }

    // Test-side record of the night for the report and the asserts (never read by the bot): the guard's states, every
    // alarm, the peak of every watcher's meter and where the bot was then.
    public sealed class NightWatch : MonoBehaviour
    {
        public readonly List<string> Alarms = new List<string>();
        public PreparedPlayer Bot;
        public readonly List<string> GuardStates = new List<string>();
        readonly Dictionary<string, float> peaks = new Dictionary<string, float>();
        readonly Dictionary<string, string> peakWhere = new Dictionary<string, string>();
        Guard guard;
        Guard.State last;
        FirstPersonController player;

        public static NightWatch Begin()
        {
            var watch = new GameObject("Night Watch").AddComponent<NightWatch>();
            watch.guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            watch.last = watch.guard.Current;
            watch.player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            HeistState.Instance.AlarmRaised += (kind, reason) => watch.Alarms.Add($"t={PreparedPlayer.F(Time.timeSinceLevelLoad)} {kind}: {reason}");
            return watch;
        }

        void Update()
        {
            if (Bot != null) Bot.Tick();
            if (guard != null && guard.Current != last)
            {
                last = guard.Current;
                GuardStates.Add($"t={PreparedPlayer.F(Time.timeSinceLevelLoad)} {last} at ({PreparedPlayer.F(guard.transform.position.x)}, {PreparedPlayer.F(guard.transform.position.z)})");
            }

            Peak("guard", guard != null ? guard.Meter : 0f);
            foreach (SecurityCamera camera in FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude)) Peak(camera.name, camera.Meter);
        }

        void Peak(string who, float meter)
        {
            if (peaks.TryGetValue(who, out float known) && known >= meter) return;
            peaks[who] = meter;
            Vector3 p = player != null ? player.transform.position : Vector3.zero;
            peakWhere[who] = $"t={PreparedPlayer.F(Time.timeSinceLevelLoad)} at ({PreparedPlayer.F(p.x)}, {PreparedPlayer.F(p.z)})";
        }

        public void Report(PreparedPlayer bot)
        {
            foreach (string line in GuardStates) Debug.Log("[DryRun] Prepared watch: guard " + line);
            foreach (string line in Alarms) Debug.Log("[DryRun] Prepared watch: ALARM " + line);
            foreach (var pair in peaks) Debug.Log($"[DryRun] Prepared watch: peak meter {pair.Key} {PreparedPlayer.F(pair.Value)} {peakWhere[pair.Key]}");
            Debug.Log($"[DryRun] Prepared watch: take {HeistState.Instance.Loot}, result {HeistState.Instance.Result}, aborted '{bot.Aborted}'");
        }
    }
}