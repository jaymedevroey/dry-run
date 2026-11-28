using System;
using System.Collections;
using DryRun.Heist;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M4.07: how a night ends and what it costs (GDD 13.8).
    public class OutcomeTests
    {
        const string Hatch = "Level/Traversals/Roof Hatch";
        const string HatchLadder = "Level/Traversals/Roof Hatch/Hatch Ladder";
        static readonly Vector3 StrongRoomCone = new Vector3(8.3f, 0.02f, 12.4f);
        // In front of the open safe in the strong room camera's cone: since batch 05 the trays lie on the safe's middle shelf,
        // reached through its door only (from StrongRoomCone its side wall is in the way).
        static readonly Vector3 SafeFront = new Vector3(8.3f, 0.02f, 12.95f);
        static readonly Vector3 VanStand = new Vector3(11.2f, 0.02f, -4.5f);

        Bot bot;
        HeistState heist;

        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        IEnumerator Night(int heat = 0)
        {
            Session.Begin(LevelPhase.Night);
            Session.Heat = heat;
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            yield return Attach();
        }

        IEnumerator Attach()
        {
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            heist = HeistState.Instance;
            yield return null;
        }

        // The table, row by row, with the heat each row adds. The police rows read PoliceResponse.Stage and
        // PlayerSeen at the moment of driving off; HeistState passes them in exactly as here.
        [Test]
        public void Every_Row_Of_The_Outcome_Table_Gives_The_GDD_Outcome_And_Heat()
        {
            var rows = new (int take, bool alarm, int stage, bool seen, bool arrest, RunOutcome outcome, int heat)[]
            {
                (5000, false, 0, false, false, RunOutcome.Clean, 0),
                (5000, true, 0, false, false, RunOutcome.Hot, 1),
                (5000, true, 1, false, false, RunOutcome.Pursued, 2),
                (5000, true, 3, false, false, RunOutcome.Pursued, 2),
                (5000, true, 2, true, false, RunOutcome.Identified, 3),
                (0, false, 0, false, false, RunOutcome.Empty, 0),
                (0, true, 0, false, false, RunOutcome.Empty, 1),
                (0, true, 1, false, false, RunOutcome.Empty, 2),
                (0, true, 1, true, false, RunOutcome.Empty, 3),
                (5000, true, 2, true, true, RunOutcome.Arrested, 3),
                (0, false, 0, false, true, RunOutcome.Arrested, 3),
            };

            foreach (var row in rows)
            {
                string label = $"take {row.take}, alarm {row.alarm}, stage {row.stage}, seen {row.seen}, arrest {row.arrest}";
                Assert.AreEqual(row.outcome, HeistState.OutcomeFor(row.take, row.alarm, row.stage, row.seen, row.arrest), label);
                Assert.AreEqual(row.heat, EscalationRules.HeatFor(row.alarm, row.stage > 0, row.seen, row.arrest), label);
            }
        }

        [UnityTest]
        public IEnumerator Driving_Off_With_A_Partial_Take_Is_A_Win_And_Shows_Take_And_Heat()
        {
            yield return Night();
            GameObject.Find("Level/Security").SetActive(false);
            TestWorld.UnlockAll();
            yield return Place(SafeFront, 90f);
            yield return bot.Interact(Tray());
            Assert.Greater(heist.Loot, 0);
            Assert.Less(heist.Loot, heist.lootTotal, "Control: a partial take");

            yield return Place(VanStand, 0f);
            yield return bot.Interact(Van());
            yield return null;

            Assert.AreEqual(RunOutcome.Clean, heist.Result);
            Assert.IsTrue(heist.Won, "Any take is a win");
            Assert.IsFalse(heist.Failed);
            Hud hud = bot.Player.GetComponent<Hud>();
            Assert.AreEqual("CLEAN GETAWAY", hud.EndTitle);
            StringAssert.Contains("Clean", hud.EndText);
            StringAssert.Contains("Take €12,000 of " + HeistState.Money(heist.lootTotal), hud.EndText);
            StringAssert.Contains("Heat +0, now 0 of 5", hud.EndText);
        }

        [UnityTest]
        public IEnumerator Arrest_Is_The_Only_Failure_And_Costs_Three_Heat_Up_To_The_Cap()
        {
            yield return Night(heat: 1);
            GameObject.Find("Level/Security").SetActive(false);
            TestWorld.UnlockAll();
            yield return Place(SafeFront, 90f);
            yield return bot.Interact(Tray());
            Assert.Greater(heist.Loot, 0, "Control: he carries a take when caught");

            heist.Arrest("An officer");
            yield return null;
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current);
            Assert.AreEqual(RunOutcome.Arrested, heist.Result);
            Assert.IsTrue(heist.Failed);
            Assert.IsFalse(heist.Won, "Caught with a take is not a win");
            Assert.AreEqual(3, heist.HeatGained);
            Assert.AreEqual(4, Session.Heat);
            Assert.IsTrue(bot.Player.Frozen);
            Hud hud = bot.Player.GetComponent<Hud>();
            Assert.AreEqual("ARRESTED", hud.EndTitle);
            StringAssert.Contains("An officer caught you.", hud.EndText);
            StringAssert.Contains("Take €0 of", hud.EndText);
            StringAssert.Contains("Heat +3, now 4 of 5", hud.EndText);

            heist.Leave();
            Assert.AreEqual(RunOutcome.Arrested, heist.Result, "Nothing changes once the night is over");

            yield return Night(heat: 4);
            heist.Arrest("The guard");
            Assert.AreEqual(5, Session.Heat, "Heat is capped at 5");
            Assert.AreEqual(1, heist.HeatGained, "What the cap left of the +3");
        }

        [UnityTest]
        public IEnumerator Empty_After_An_Alarm_Costs_The_Hot_Row_And_Is_Not_A_Failure()
        {
            yield return Night();
            GameObject.Find("Level/Security/Guard").SetActive(false);
            yield return Place(StrongRoomCone, 90f);
            yield return Until(() => heist.Current == HeistState.Phase.Alarm, 12f, "the strong room camera's alarm");
            yield return Place(VanStand, 0f);
            yield return bot.Interact(Van());

            Assert.AreEqual(RunOutcome.Empty, heist.Result);
            Assert.IsFalse(heist.Won);
            Assert.IsFalse(heist.Failed, "Empty is not a failure");
            Assert.AreEqual(EscalationRules.HeatAlarm, heist.HeatGained, "As the row it would be with a take: Hot");
        }

        // GDD 13.8: heat 1 at night start means the closing check covers every opening. A retry is another night at the
        // same shop, so the hatch left ajar by day is shut again after a Hot night.
        [UnityTest]
        public IEnumerator Retry_After_A_Hot_Night_Starts_At_Heat_One_With_The_Unlatched_Hatch_Closed_Again()
        {
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            yield return Attach();
            GameObject.Find("Level/Day").SetActive(false);
            foreach (SecurityCamera camera in UnityEngine.Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude))
                camera.gameObject.SetActive(false);

            bot.Player.Teleport(new Vector3(0.9f, 0.02f, 13.05f), 270f);
            yield return bot.Wait(0.2f);
            yield return bot.Use(GameObject.Find(HatchLadder).GetComponent<Collider>());
            Assert.IsFalse(GameObject.Find(Hatch).GetComponent<Lock>().IsLocked, "Control: the hatch is unlatched by day");

            Session.Load(LevelPhase.Planning);
            yield return null;
            yield return null;
            Session.Load(LevelPhase.Night);
            yield return null;
            yield return null;
            yield return Attach();
            Assert.AreEqual(0, Session.Heat);
            Assert.IsFalse(GameObject.Find(Hatch).GetComponent<Lock>().IsLocked, "Control: at heat 0 the hatch stays ajar for the first night");

            GameObject.Find("Level/Security/Guard").SetActive(false);
            TestWorld.UnlockAll();
            yield return Place(SafeFront, 90f);
            yield return bot.Interact(Tray());
            yield return Until(() => heist.Current == HeistState.Phase.Alarm, 12f, "the strong room camera's alarm");
            yield return Place(VanStand, 0f);
            yield return bot.Interact(Van());
            Assert.AreEqual(RunOutcome.Hot, heist.Result);
            Assert.AreEqual(1, Session.Heat);

            HeistState old = heist;
            bot.Input.frame.restart = true;
            yield return Until(() => old == null, 3f, "the retry");
            yield return null;
            yield return null;
            yield return Attach();

            Assert.AreEqual(LevelPhase.Night, Session.Phase);
            Assert.AreEqual(1, Session.Heat, "The retry keeps the heat");
            Assert.AreEqual(0, Session.Unlatched.Count);
            Lock hatch = GameObject.Find(Hatch).GetComponent<Lock>();
            Assert.IsTrue(hatch.IsLocked, "At heat 1 staff check every opening: the hatch is shut again");
            Assert.IsFalse(hatch.WasForced);
        }

        static Collider Tray() => GameObject.Find("Level/Loot").transform.GetChild(0).GetComponent<Collider>();

        static Collider Van() => GameObject.Find("Level/Heist/Getaway Van").GetComponent<Collider>();

        IEnumerator Place(Vector3 position, float yaw)
        {
            bot.Player.Teleport(position, yaw);
            yield return bot.Wait(0.2f);
        }

        static IEnumerator Until(Func<bool> done, float timeout, string what)
        {
            float elapsed = 0f;
            while (!done())
            {
                Assert.Less(elapsed, timeout, "Timed out waiting for " + what);
                elapsed += Time.deltaTime;
                yield return null;
            }
        }
    }
}
