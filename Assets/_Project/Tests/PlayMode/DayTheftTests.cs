using System;
using System.Collections;
using DryRun.Heist;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M4.14: taking the staff room's spare key card by day (GDD 13.9).
    public class DayTheftTests
    {
        const string Card = "Level/Pickups/Key Card L1";
        const string Hatch = "Level/Traversals/Roof Hatch";
        const string HatchLadder = "Level/Traversals/Roof Hatch/Hatch Ladder";
        static readonly Vector3 CardStand = new Vector3(2.0f, 0.02f, 13.2f);
        static readonly Vector3 HatchLadderStand = new Vector3(0.9f, 0.02f, 13.05f);

        Bot bot;
        KeyCard card;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            card = GameObject.Find(Card).GetComponent<KeyCard>();
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Card_Taken_Unseen_Is_In_The_Pocket_At_Night_Costs_Heat_And_The_Hatch_Is_Checked()
        {
            Assert.AreEqual(Recon.State.Visiting, Recon.Instance.Current);
            Assert.IsTrue(card.noticedAtClosing, "L1's staff room card is a spare the manager collects");
            string id = card.Id;

            yield return Place(CardStand, 180f);
            Assert.IsNull(AnyWitness(), "Control: nobody who reports sees him in the staff room");
            yield return bot.Interact(card.GetComponent<Collider>());
            Assert.IsTrue(Session.DayCards.Contains(id), "The card is in his pocket");
            Assert.IsFalse(card.gameObject.activeSelf, "The card is gone from the counter");
            Assert.AreEqual(Recon.State.Visiting, Recon.Instance.Current, "Unseen: the visit goes on");
            Assert.AreEqual(0, Session.Heat, "Nothing is missed until closing");

            // The same visit leaves the roof hatch unlatched from inside.
            yield return Place(HatchLadderStand, 270f);
            yield return bot.Use(GameObject.Find(HatchLadder).GetComponent<Collider>());
            Assert.IsFalse(GameObject.Find(Hatch).GetComponent<Lock>().IsLocked, "Control: the hatch is unlatched by day");

            Session.Load(LevelPhase.Planning);
            yield return null;
            yield return null;
            Assert.AreEqual(EscalationRules.HeatDayCardMissing, Session.Heat, "The manager misses the card at closing");
            Assert.AreEqual(0, Session.Unlatched.Count, "Heat 1: the closing check covers the hatch too");

            Session.Load(LevelPhase.Night);
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            yield return null;
            Assert.AreEqual(1, Inventory.Of(bot.Player).KeyLevel, "The card is in his pocket from the start, without a plan");
            Assert.IsFalse(FindCard().gameObject.activeInHierarchy, "The card object is gone at night");
            Assert.IsTrue(GameObject.Find(Hatch).GetComponent<Lock>().IsLocked, "The hatch unlatched that visit is locked at night");
            Assert.AreEqual(1, Session.Heat, "The missing card is counted once");

            // The board can send him back to scout; the card stays gone and is not missed a second time.
            Session.Load(LevelPhase.Planning);
            yield return null;
            Session.Load(LevelPhase.Day);
            yield return null;
            yield return null;
            Assert.IsFalse(FindCard().gameObject.activeInHierarchy, "A taken card is not back on the counter the next day");
            Session.Load(LevelPhase.Planning);
            yield return null;
            yield return null;
            Assert.AreEqual(1, Session.Heat);
        }

        [UnityTest]
        public IEnumerator Card_Nobody_Collects_Costs_No_Heat_And_Leaves_The_Hatch_Ajar()
        {
            card.noticedAtClosing = false;
            yield return Place(CardStand, 180f);
            Assert.IsNull(AnyWitness(), "Control: unseen");
            yield return bot.Interact(card.GetComponent<Collider>());
            Assert.IsTrue(Session.DayCards.Contains(card.Id));
            yield return Place(HatchLadderStand, 270f);
            yield return bot.Use(GameObject.Find(HatchLadder).GetComponent<Collider>());
            string hatchId = GameObject.Find(Hatch).GetComponent<Lock>().Id;

            Session.Load(LevelPhase.Planning);
            yield return null;
            yield return null;
            Assert.AreEqual(0, Session.Heat);
            CollectionAssert.AreEquivalent(new[] { hatchId }, Session.Unlatched, "At heat 0 the hatch is not checked");
        }

        [UnityTest]
        public IEnumerator Card_Taken_In_View_Of_The_Jeweller_Throws_The_Player_Out_And_The_Card_Stays()
        {
            Civilian jeweller = GameObject.Find("Level/Day/People/Jeweller").GetComponent<Civilian>();
            Assert.IsTrue(NavMesh.SamplePosition(new Vector3(0.7f, 0f, 13.5f), out NavMeshHit post, 1f, NavMesh.AllAreas));
            Vector3 to = CardStand - post.position;
            float facing = Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg;
            jeweller.GetComponent<NavMeshAgent>().Warp(post.position);
            jeweller.routine = new[] { new Civilian.Stop { position = post.position, facing = facing, seconds = 600f } };

            yield return Place(CardStand, 180f);
            yield return Until(() => jeweller.InView, 3f, "the jeweller to have the player in view");
            Assert.AreNotEqual(Recon.State.Ejected, Recon.Instance.Current, "Control: not out before the theft");

            yield return bot.Interact(card.GetComponent<Collider>());
            Assert.AreEqual(Recon.State.Ejected, Recon.Instance.Current, "Seen taking it: thrown out at once");
            Assert.AreEqual("Jeweller", Recon.Instance.LastWitness);
            Assert.AreEqual(Recon.EjectedForTheft, Recon.Instance.EjectReason);
            Assert.IsTrue(card.gameObject.activeSelf, "The card stays where it was");
            Assert.AreEqual(0, Session.DayCards.Count);
            Assert.AreEqual(1, Session.Heat, "Thrown out: heat +1");
        }

        static KeyCard FindCard()
        {
            foreach (KeyCard found in UnityEngine.Object.FindObjectsByType<KeyCard>(FindObjectsInactive.Include))
                if (found.name == "Key Card L1") return found;
            Assert.Fail("No Key Card L1 in the scene");
            return null;
        }

        static string AnyWitness()
        {
            foreach (Civilian person in UnityEngine.Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude))
                if (person.role != Civilian.Role.Customer && person.InView) return person.name;
            foreach (SecurityCamera camera in UnityEngine.Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude))
                if (camera.Meter > 0f) return camera.name;
            return null;
        }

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
