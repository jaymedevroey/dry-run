using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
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

        // A change to the guard, made in every load of the level (day and night, so the rota stays true). A test that fails
        // inside its coroutine never reaches its own finally, so the hook is taken off in TearDown, or the change leaks
        // into the next test (lesson 12: a 2 s dwell was measured in Route A after the mutation failed).
        UnityEngine.Events.UnityAction<Scene, LoadSceneMode> mutation;
        PreparedPlayer running;
        NightWatch watching;

        void MutateGuard(Action<Guard> change)
        {
            mutation = (scene, mode) =>
            {
                foreach (Guard guard in UnityEngine.Object.FindObjectsByType<Guard>(FindObjectsInactive.Include)) change(guard);
            };
            SceneManager.sceneLoaded += mutation;
        }

        [TearDown]
        public void TearDown()
        {
            if (mutation != null) SceneManager.sceneLoaded -= mutation;
            mutation = null;
            // The same for the record of the night: a failure inside it skips the test's own finally.
            if (watching != null && running != null && !watching.Reported)
            {
                watching.Report(running);
                Vector3 at = running.Bot != null ? running.Bot.Player.transform.position : Vector3.zero;
                HeistState heist = HeistState.Instance;
                Debug.Log($"[DryRun] Prepared watch: the night ended in a failure with the bot at ({PreparedPlayer.F(at.x)}, {PreparedPlayer.F(at.z)}) in {(running.Bot != null ? running.Bot.Room : "?")} at t={PreparedPlayer.F(Time.timeSinceLevelLoad)}; alarm {(heist != null ? heist.Kind?.ToString() ?? "none" : "?")} {(heist != null ? heist.AlarmReason : "")}");
                if (running.Bot != null)
                    foreach (Collider near in Physics.OverlapSphere(at + Vector3.up, 1.2f))
                        Debug.Log($"[DryRun] Prepared watch: near the bot {near.name} ({near.transform.parent?.name}) trigger {near.isTrigger} at ({PreparedPlayer.F(near.bounds.center.x)}, {PreparedPlayer.F(near.bounds.center.z)})");
            }

            watching = null;
            running = null;
            Time.captureFramerate = 0;
        }

        [UnityTest, Timeout(1800000)]
        public IEnumerator Route_A_From_The_Day_Visit_To_A_Clean_Getaway_With_Everything_Live()
        {
            yield return RouteA();
        }

        // The route plans from the lap it measures, not from a lap it was tuned on. With the guard a frame and a half
        // longer or shorter at every rota point (his lap 0.18 s longer or shorter, the spread that rebuilds of the level
        // gave before the execution order was made explicit: 45.76 to 45.94 s) it still finishes clean. A margin probe,
        // not a rule: GDD 13 keeps his 3 s look-around.
        [UnityTest, Timeout(1800000)]
        public IEnumerator Route_A_Plans_From_The_Lap_It_Measures([Values(-0.03f, 0.03f)] float dwellChange)
        {
            MutateGuard(guard => guard.waitAtPoint += dwellChange);
            yield return RouteA();
        }

        IEnumerator RouteA()
        {
            var player = new PreparedPlayer();
            running = player;
            yield return Day(player);
            Assert.IsNull(player.Aborted, player.Aborted);
            Assert.AreEqual(0, Session.Heat, "Never thrown out by day");
            yield return player.PlanBoard();
            yield return NightLoaded();
            NightWatch watch = NightWatch.Begin();
            watch.Bot = player;
            watching = watch;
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

        // Control 1: the same night, the same plan and the same tools, but no day visit. The bot has no code and no
        // round to time, so it refuses; a player who goes in by the back door anyway cannot unset the panel and the
        // night ends in a loud alarm (the entry delay, or the guard on his round first).
        [UnityTest, Timeout(600000)]
        public IEnumerator Control_Without_The_Day_Visit_The_Night_Cannot_Finish_Clean()
        {
            Session.Begin(LevelPhase.Night);
            Session.Plan = new Plan { entryId = "Doors/Back Door", getawayId = "Getaway Spots/Street", loadout = new List<ToolId> { ToolId.LockPick } };
            SceneManager.LoadScene("Jeweller");
            yield return NightLoaded();
            AssertEverythingLive();
            Assert.AreEqual(0, Session.Intel.Count, "Control: nothing scouted");

            var player = new PreparedPlayer();
            yield return player.Night();
            Assert.IsNotNull(player.Aborted, "Without a day visit the prepared run must not start");
            StringAssert.Contains("no alarm code", player.Aborted);

            // Played anyway: the back door picked and opened, the keypad tried without the code.
            Bot bot = player.Bot;
            Door back = GameObject.Find("Level/Doors/Back Door").GetComponent<Door>();
            yield return bot.WalkTo(PreparedPlayer.BackOutside);
            yield return bot.Hold(back.leaf, 14.2f);
            yield return bot.Interact(back.leaf);
            Assert.IsTrue(back.IsOpen);
            yield return bot.WalkTo(PreparedPlayer.KeypadStand);
            yield return bot.Interact(GameObject.Find("Level/Security/Alarm/Keypad").GetComponent<Collider>());
            Assert.IsTrue(AlarmPanel.Instance.IsSet, "No code, no unset");
            float waited = 0f;
            while (HeistState.Instance.Kind == null && waited < EscalationRules.EntryDelaySeconds + 2f)
            {
                waited += Time.deltaTime;
                yield return null;
            }

            Assert.AreEqual(AlarmKind.Loud, HeistState.Instance.Kind, "A loud alarm (the entry delay or the guard): " + HeistState.Instance.AlarmReason);
            Debug.Log("[DryRun] Prepared control: no day visit, back door tried anyway: " + HeistState.Instance.AlarmReason);
        }

        // Control 2: the day visit with the rota taken out of the intel afterwards. The checklist is known, but the guard's round is not: no
        // window in the building can be timed, and the bot aborts before it goes in.
        [UnityTest, Timeout(1800000)]
        public IEnumerator Control_Without_The_Rota_The_Run_Has_To_Abort()
        {
            var player = new PreparedPlayer();
            yield return Day(player);
            Assert.IsNull(player.Aborted, player.Aborted);

            // The rota hangs beside the checklist, so a player who reads one sees the other. The control takes the rota's
            // records (the round and the belt card) out of what the day left.
            var kept = new Intel();
            foreach (IntelRecord record in Session.Intel.Records)
                if (record.kind != IntelKind.Guard && !(record.kind == IntelKind.KeyCard && record.facts != null && record.facts.Contains("on a belt"))) kept.Learn(record);
            Session.Intel = kept;
            Assert.IsNull(PlayerSenses.GuardRoute(), "Control: the rota was not read");
            Assert.IsTrue(PlayerSenses.KnowsAlarmCode(), "Control: the checklist was read");
            yield return player.PlanBoard();
            yield return NightLoaded();
            yield return player.Night();
            Assert.IsNotNull(player.Aborted, "Without the rota the run must not go ahead");
            StringAssert.Contains("rota", player.Aborted);
            Assert.AreNotEqual(HeistState.Phase.Ended, HeistState.Instance.Current, "He never drove off clean");
            Debug.Log("[DryRun] Prepared control: no rota: " + player.Aborted);
        }

        // Control 3 (mutation): the guard's look-around at every rota point cut from 3 s to 2 s, by day and by night (so
        // the rota still tells the truth). His lap is 6 s shorter and the windows the run lives on close: the run fails
        // or has to abort.
        [UnityTest, Timeout(1800000)]
        public IEnumerator Mutation_A_Shorter_Dwell_Closes_The_Windows_And_The_Run_Fails()
        {
            MutateGuard(guard => guard.waitAtPoint = 2f);
            var player = new PreparedPlayer();
            running = player;
            yield return Day(player);
            yield return player.PlanBoard();
            yield return NightLoaded();
            Assert.AreEqual(2f, GameObject.Find("Level/Security/Guard").GetComponent<Guard>().waitAtPoint, "Control: the mutation is on");
            NightWatch watch = NightWatch.Begin();
            watch.Bot = player;
            watching = watch;
            try
            {
                yield return player.Night();
            }
            finally
            {
                watch.Report(player);
            }

            HeistState heist = HeistState.Instance;
            bool clean = player.Aborted == null && heist.Current == HeistState.Phase.Ended && heist.Result == RunOutcome.Clean && heist.Loot == 55000;
            Debug.Log($"[DryRun] Prepared mutation: dwell 2 s, aborted '{player.Aborted}', result {heist.Result}, take {heist.Loot}, alarms {watch.Alarms.Count}");
            Assert.IsFalse(clean, "With the guard's dwell cut to 2 s the prepared run must not finish clean");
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

        public bool Reported { get; private set; }

        public void Report(PreparedPlayer bot)
        {
            if (Reported) return;
            Reported = true;
            foreach (string line in GuardStates) Debug.Log("[DryRun] Prepared watch: guard " + line);
            foreach (string line in Alarms) Debug.Log("[DryRun] Prepared watch: ALARM " + line);
            foreach (var pair in peaks) Debug.Log($"[DryRun] Prepared watch: peak meter {pair.Key} {PreparedPlayer.F(pair.Value)} {peakWhere[pair.Key]}");
            Debug.Log($"[DryRun] Prepared watch: take {HeistState.Instance.Loot}, result {HeistState.Instance.Result}, aborted '{bot.Aborted}'");
        }
    }
}