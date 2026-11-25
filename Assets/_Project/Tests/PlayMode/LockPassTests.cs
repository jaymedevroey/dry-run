using System.Collections;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M2.09: the L1 lock pass as built, and the pickups that go with it, played through real input.
    public class LockPassTests
    {
        static readonly (string path, int tier, int keyLevel, bool glazing)[] Locked =
        {
            ("Level/Doors/Front Door", 2, 0, false),
            ("Level/Doors/Back Door", 2, 0, false),
            ("Level/Traversals/Roof Hatch", 1, 0, false),
            ("Level/Traversals/Basement Window", 1, 0, true),
            ("Level/Doors/Staff Door", 1, 1, false),
            ("Level/Doors/Office Door", 1, 0, false),
            ("Level/Doors/Workshop Door", 1, 1, false),
            ("Level/Doors/Stockroom Door", 2, 2, false),
            ("Level/Doors/Strong Room Door", 2, 2, false),
            ("Level/Ground/Props/Safe", 3, 0, false),
        };

        static readonly string[] Open =
        {
            "Level/Doors/Stair Door", "Level/Doors/Staff Room Door", "Level/Doors/Consultation Door", "Level/Doors/Utility Door",
        };

        Bot bot;
        Guard guard;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            TestWorld.UnlockAll(false);
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            guard.enabled = false;
            guard.GetComponent<NavMeshAgent>().enabled = false;
            foreach (string name in new[] { "Camera Showroom", "Camera Corridor", "Camera Strong Room" })
                GameObject.Find("Level/Security/" + name).SetActive(false);
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Lock_Pass_Matches_The_Design_Table()
        {
            foreach (var row in Locked)
            {
                GameObject holder = GameObject.Find(row.path);
                Assert.IsNotNull(holder, "Missing " + row.path);
                Lock padlock = holder.GetComponent<Lock>();
                Assert.IsNotNull(padlock, row.path + " has no Lock");
                Assert.AreEqual(row.tier, padlock.tier, row.path + " tier");
                Assert.AreEqual(row.keyLevel, padlock.keyLevel, row.path + " keyLevel");
                Assert.AreEqual(row.glazing, padlock.glazing, row.path + " glazing");
            }

            foreach (string path in Open)
            {
                GameObject holder = GameObject.Find(path);
                Assert.IsNotNull(holder, "Missing " + path);
                Assert.IsNull(holder.GetComponent<Lock>(), path + " must stay unlocked");
            }

            yield return null;
        }

        [UnityTest]
        public IEnumerator Key_Card_And_Code_Note_Are_Taken_Through_Input()
        {
            Inventory inventory = Inventory.Of(bot.Player);
            Assert.AreEqual(0, inventory.KeyLevel);
            Assert.IsFalse(inventory.KnowsSafeCode);

            bot.Player.Teleport(new Vector3(2f, 0.02f, 13.4f), 180f);
            yield return bot.Wait(0.2f);
            Collider card = GameObject.Find("Level/Pickups/Key Card L1").GetComponent<Collider>();
            yield return bot.Interact(card);
            Assert.AreEqual(1, inventory.KeyLevel, "The kitchen card is level 1");
            Assert.IsFalse(card.gameObject.activeSelf);

            bot.Player.Teleport(new Vector3(2.2f, 0.02f, 11.3f), 270f);
            yield return bot.Wait(0.2f);
            Collider note = GameObject.Find("Level/Pickups/Safe Code Note").GetComponent<Collider>();
            yield return bot.Interact(note);
            Assert.IsTrue(inventory.KnowsSafeCode, "Reading the note on the office desk teaches the code");
        }

        [UnityTest]
        public IEnumerator Safe_Contents_Appear_Only_When_The_Safe_Opens_With_The_Code()
        {
            Safe safe = GameObject.Find("Level/Ground/Props/Safe").GetComponent<Safe>();
            Assert.AreEqual(3, safe.contents.Length);
            foreach (GameObject tray in safe.contents)
            {
                Assert.IsFalse(tray.activeSelf, tray.name + " must be hidden while the safe is shut");
                Assert.AreEqual(12000, tray.GetComponent<Loot>().value);
            }

            bot.Player.Teleport(new Vector3(8.3f, 0.02f, 13.3f), 90f);
            yield return bot.Wait(0.2f);
            yield return bot.Interact(safe.GetComponent<Collider>());
            Assert.IsFalse(safe.IsOpen, "Without the code, interacting must not open it");

            Inventory.Of(bot.Player).KnowsSafeCode = true;
            yield return bot.Interact(safe.GetComponent<Collider>());
            Assert.IsTrue(safe.IsOpen);
            Assert.IsFalse(safe.GetComponent<Lock>().WasForced, "The code opens it cleanly");
            foreach (GameObject tray in safe.contents) Assert.IsTrue(tray.activeSelf, tray.name + " must be visible once open");

            yield return bot.Interact(safe.contents[1].GetComponent<Collider>());
            Assert.AreEqual(12000, HeistState.Instance.Loot);
        }

        [UnityTest]
        public IEnumerator Level_Two_Card_Lifts_Only_From_Behind_The_Guard()
        {
            Pickpocket belt = guard.GetComponentInChildren<Pickpocket>();
            Assert.IsNotNull(belt);
            Assert.AreEqual(2, belt.level);
            Assert.AreSame(guard.transform, belt.owner);
            Assert.AreEqual(0, belt.gameObject.layer, "The belt trigger must be on the Default layer");
            Assert.AreEqual(PlayerFactory.PlayerLayer, guard.gameObject.layer);
            Assert.IsTrue(belt.GetComponent<Collider>().isTrigger);

            guard.transform.SetPositionAndRotation(new Vector3(4.4f, 0f, 10.5f), Quaternion.identity);
            Inventory inventory = Inventory.Of(bot.Player);

            bot.Player.Teleport(new Vector3(4.4f, 0.02f, 11.7f), 180f);
            yield return bot.Wait(0.2f);
            yield return bot.Interact(belt.GetComponent<Collider>());
            Assert.AreEqual(0, inventory.KeyLevel, "From the front the card cannot be lifted");
            Assert.IsFalse(belt.Taken);

            bot.Player.Teleport(new Vector3(4.4f, 0.02f, 9.4f), 0f);
            yield return bot.Wait(0.2f);
            yield return bot.Interact(belt.GetComponent<Collider>());
            Assert.IsTrue(belt.Taken);
            Assert.AreEqual(2, inventory.KeyLevel);
        }
    }
}
