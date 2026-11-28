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
        // oneSided: a mechanical lock, keyed outside and opened by hand inside. Card and code locks hold both ways.
        static readonly (string path, int tier, int keyLevel, bool glazing, bool oneSided)[] Locked =
        {
            ("Level/Doors/Front Door", 2, 0, false, true),
            ("Level/Doors/Back Door", 2, 0, false, true),
            ("Level/Traversals/Roof Hatch", 1, 0, false, true),
            ("Level/Traversals/Basement Window", 1, 0, true, true),
            ("Level/Doors/Staff Door", 1, 1, false, false),
            ("Level/Doors/Office Door", 1, 2, false, false),
            ("Level/Doors/Workshop Door", 1, 1, false, false),
            ("Level/Doors/Stockroom Door", 2, 2, false, false),
            ("Level/Doors/Strong Room Door", 2, 2, false, false),
            ("Level/Ground/Props/Safe", 3, 0, false, false),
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
            Session.Begin(LevelPhase.Night);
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
                Assert.AreEqual(row.oneSided, padlock.oneSided, row.path + " oneSided");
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
        public IEnumerator Mechanical_Door_Opens_By_Hand_From_Inside_And_Stays_Locked_From_Outside()
        {
            Door door = GameObject.Find("Level/Doors/Front Door").GetComponent<Door>();
            Lock padlock = door.GetComponent<Lock>();
            Interactor interactor = bot.Player.GetComponent<Interactor>();
            Inventory inventory = Inventory.Of(bot.Player);
            inventory.SetLoadout(new[] { ToolId.LockPick });
            inventory.Equip(1);
            padlock.Relock();

            bot.Player.Teleport(new Vector3(5f, 0.02f, -1f), 0f);
            yield return bot.Wait(0.2f);
            yield return bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen, "From the street the front door must stay locked");
            Assert.AreEqual("Locked (tier 2)", interactor.Prompt);
            Assert.AreEqual("Hold E: Lock pick (14 s)", interactor.HoldPrompt, "Outside, the lock is work for a tool");

            bot.Player.Teleport(new Vector3(5f, 0.02f, 1f), 180f);
            yield return bot.Wait(0.2f);
            bot.LookAt(door.leaf.bounds.center);
            yield return null;
            yield return null;
            Assert.AreEqual("Unlock door", interactor.Prompt);
            Assert.IsNull(interactor.HoldPrompt, "Inside there is a thumb turn, so no tool is offered");
            yield return bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "From the showroom the front door opens by hand");
            Assert.IsFalse(padlock.IsLocked);
            Assert.IsFalse(padlock.WasForced, "Turning the thumb turn leaves no damage");
        }

        [UnityTest]
        public IEnumerator Card_Door_Stays_Locked_From_Both_Sides()
        {
            Door door = GameObject.Find("Level/Doors/Office Door").GetComponent<Door>();
            Lock padlock = door.GetComponent<Lock>();
            padlock.Relock();
            Vector3 normal = door.transform.forward;

            foreach (float side in new[] { 1f, -1f })
            {
                Vector3 stand = door.DoorwayCenter + normal * side;
                stand.y = 0.02f;
                bot.Player.Teleport(stand, 0f);
                yield return bot.Wait(0.2f);
                yield return bot.Interact(door.leaf);
                Assert.IsFalse(door.IsOpen, $"The office door must stay locked from {bot.Room}");
                Assert.IsTrue(padlock.IsLocked);
            }

            Inventory.Of(bot.Player).AddKeyCard(1);
            yield return bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen, "The kitchen card (level 1) must not open the office");

            Inventory.Of(bot.Player).AddKeyCard(2);
            yield return bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "The guard's card (level 2) opens the office");
        }

        [UnityTest]
        public IEnumerator Hatch_And_Window_Open_By_Hand_From_Inside_Only()
        {
            var hatch = GameObject.Find("Level/Traversals/Roof Hatch").GetComponent<Lock>();
            var window = GameObject.Find("Level/Traversals/Basement Window").GetComponent<Lock>();
            hatch.Relock();
            window.Relock();

            // Outside: the well in the alley, then the roof.
            bot.Player.Teleport(new Vector3(7f, 0.02f, 14.6f), 180f);
            yield return bot.Wait(0.2f);
            // Batch 06 (GDD 13.11, 13.13 #19): the light-well grate is lifted before the pane below is worked.
            yield return bot.Interact(Handle("Level/Traversals/Basement Window/Well Grate/Pivot/Leaf"));
            yield return bot.Wait(0.5f);
            Assert.IsTrue(GameObject.Find("Level/Traversals/Basement Window").GetComponent<TraversalLink>().gate.IsOpen, "Control: the grate is up");
            yield return bot.Interact(Handle("Level/Traversals/Basement Window/Well Grate/Pivot/Leaf"));
            Assert.IsFalse(bot.Player.IsTraversing, "The window must stay locked from the alley");
            Assert.AreEqual("Alley", bot.Room);

            bot.Player.Teleport(new Vector3(2f, 3.22f, 13.05f), 180f);
            yield return bot.Wait(0.2f);
            yield return bot.Interact(Handle("Level/Traversals/Roof Hatch/Hatch Lid/Pivot/Leaf"));
            Assert.IsFalse(bot.Player.IsTraversing, "The hatch must stay locked from the roof");
            Assert.AreEqual("Roof", bot.Room);

            // Inside: the crate under the window, then the ladder under the hatch.
            bot.Player.Teleport(new Vector3(8.35f, -2.58f, 12.6f), 0f);
            yield return bot.Wait(0.2f);
            yield return bot.Use(Handle("Level/Basement/Window Crate"));
            Assert.AreEqual("Alley", bot.Room, "From the utility room the window opens by hand");
            Assert.IsFalse(window.IsLocked);
            Assert.IsFalse(window.WasForced);

            hatch.Unlock(false);
            bot.Player.Teleport(new Vector3(2f, 3.22f, 13.05f), 180f);
            yield return bot.Wait(0.2f);
            yield return bot.Use(Handle("Level/Traversals/Roof Hatch/Hatch Lid/Pivot/Leaf"));
            Assert.AreEqual("Staff Room", bot.Room);
            hatch.Relock();
            yield return bot.Use(Handle("Level/Traversals/Roof Hatch/Hatch Ladder"));
            Assert.AreEqual("Roof", bot.Room, "From the staff room the hatch opens by hand");
            Assert.IsFalse(hatch.IsLocked);
            Assert.IsFalse(hatch.WasForced);
        }

        static Collider Handle(string path)
        {
            GameObject handle = GameObject.Find(path);
            Assert.IsNotNull(handle, "Missing " + path);
            return handle.GetComponent<Collider>();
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
