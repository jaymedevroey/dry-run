using System.Collections;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    public class JewellerTests
    {
        static readonly string[] Interior =
        {
            "Showroom", "Consultation", "Office", "Staff Room", "Corridor", "Workshop", "Stairwell",
            "Stockroom", "Strong Room", "Basement Stairs", "Storage", "Utility",
        };

        const string Ladder = "Level/Traversals/Roof Ladder/Ladder";
        const string LadderTop = "Level/Traversals/Roof Ladder/Ladder Top";
        const string HatchLid = "Level/Traversals/Roof Hatch/Hatch Lid/Pivot/Leaf";
        const string HatchLadder = "Level/Traversals/Roof Hatch/Hatch Ladder";
        const string Grate = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";
        const string Crate = "Level/Basement/Window Crate";

        static readonly Vector3 LadderFoot = new Vector3(1.8f, 0f, 14.7f);
        static readonly Vector3 HatchStand = new Vector3(2f, 3.2f, 13.05f);
        static readonly Vector3 WellStand = new Vector3(7f, 0f, 14.6f);

        Bot bot;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            TestWorld.UnlockAll();
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            GameObject.Find("Level/Security").SetActive(false);
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Scene_Has_Every_Room()
        {
            foreach (string name in Interior) Assert.IsNotNull(RoomVolume.Find(name), name);
            foreach (string name in new[] { "Street", "Side Passage", "Alley", "Roof", "Light Well" })
                Assert.IsNotNull(RoomVolume.Find(name), name);
            Assert.AreEqual("Street", bot.Room);
            yield return null;
        }

        [UnityTest]
        public IEnumerator Front_Door_Reaches_Every_Room()
        {
            yield return bot.WalkTo(new Vector3(5f, 0f, 1.2f));
            Assert.AreEqual("Showroom", bot.Room);
            yield return Tour();
            AssertDoorsOpenedExcept("Back Door");
        }

        [UnityTest]
        public IEnumerator Back_Door_Reaches_Every_Room()
        {
            yield return Place(new Vector3(4.4f, 0.02f, 16f), 180f);
            Assert.AreEqual("Alley", bot.Room);
            yield return bot.WalkTo(new Vector3(4.4f, 0f, 13f));
            Assert.AreEqual("Corridor", bot.Room);
            yield return Tour();
            AssertDoorsOpenedExcept("Front Door");
        }

        [UnityTest]
        public IEnumerator Roof_Hatch_Reaches_Every_Room()
        {
            yield return Place(new Vector3(1.8f, 0.02f, 15.6f), 180f);
            yield return bot.WalkTo(LadderFoot);
            yield return bot.Use(Handle(Ladder));
            Assert.AreEqual("Roof", bot.Room);
            yield return bot.WalkTo(HatchStand);
            yield return bot.Use(Handle(HatchLid));
            Assert.AreEqual("Staff Room", bot.Room);
            yield return Tour();
            AssertDoorsOpenedExcept("Front Door", "Back Door");
        }

        [UnityTest]
        public IEnumerator Basement_Window_Reaches_Every_Room()
        {
            yield return Place(new Vector3(7f, 0.02f, 15.8f), 180f);
            yield return bot.WalkTo(WellStand);
            // Batch 06 (GDD 13.11, 13.13 #19): the light-well grate is lifted before the pane below is worked.
            yield return bot.Interact(Handle(Grate));
            yield return bot.Wait(0.5f);
            yield return bot.Use(Handle(Grate));
            Assert.AreEqual("Utility", bot.Room);
            yield return Tour();
            AssertDoorsOpenedExcept("Front Door", "Back Door");
        }

        [UnityTest]
        public IEnumerator Traversals_Work_In_Both_Directions()
        {
            yield return Place(new Vector3(8.35f, -2.58f, 12.6f), 0f);
            Assert.AreEqual("Utility", bot.Room);
            yield return bot.Use(Handle(Crate));
            Assert.AreEqual("Alley", bot.Room);

            yield return bot.WalkTo(LadderFoot);
            yield return bot.Use(Handle(Ladder));
            Assert.AreEqual("Roof", bot.Room);
            yield return bot.Use(Handle(LadderTop));
            Assert.AreEqual("Alley", bot.Room);

            yield return bot.Use(Handle(Ladder));
            yield return bot.WalkTo(HatchStand);
            yield return bot.Use(Handle(HatchLid));
            Assert.AreEqual("Staff Room", bot.Room);
            yield return bot.Use(Handle(HatchLadder));
            Assert.AreEqual("Roof", bot.Room);
        }

        [UnityTest]
        public IEnumerator Stairs_Are_Smooth_Both_Ways()
        {
            Vector3 landing = RoomVolume.Find("Stairwell").anchor;
            Vector3 cellar = new Vector3(6f, -2.6f, 8.5f);
            yield return Place(landing + Vector3.up * 0.02f, 180f);

            bot.Frames = bot.AirborneFrames = 0;
            yield return bot.WalkTo(cellar, 10f);
            Assert.AreEqual("Storage", bot.Room);
            Assert.Less(bot.AirborneFrames, bot.Frames * 0.05f, "Player bounced while walking down the stairs");

            bot.Frames = bot.AirborneFrames = 0;
            yield return bot.WalkTo(landing, 10f);
            Assert.AreEqual("Stairwell", bot.Room);
            Assert.Less(bot.AirborneFrames, bot.Frames * 0.05f, "Player bounced while walking up the stairs");
        }

        [UnityTest]
        public IEnumerator Door_Refuses_To_Close_On_The_Player()
        {
            Door door = GameObject.Find("Level/Doors/Front Door").GetComponent<Door>();
            door.Open(bot.Player.transform.position);
            yield return bot.Wait(0.6f);
            Assert.IsTrue(door.IsOpen);
            Assert.IsTrue(door.leaf.isTrigger, "An open leaf must not block movement");

            yield return Place(new Vector3(5f, 0.02f, 0f), 0f);
            Assert.IsFalse(door.Close(), "Door closed on a player standing in the doorway");

            yield return Place(new Vector3(5f, 0.02f, 2f), 0f);
            Assert.IsTrue(door.Close());
            yield return bot.Wait(0.6f);
            Assert.IsFalse(door.leaf.isTrigger, "A closed leaf must be solid");
        }

        IEnumerator Tour()
        {
            foreach (string name in Interior)
            {
                yield return bot.WalkTo(RoomVolume.Find(name).anchor);
                Assert.AreEqual(name, bot.Room, $"Walked to the {name} anchor but ended up elsewhere");
            }
        }

        // The bot can only have toured the building by opening each door it met along the way.
        static void AssertDoorsOpenedExcept(params string[] untouched)
        {
            foreach (Transform child in GameObject.Find("Level/Doors").transform)
            {
                bool expected = System.Array.IndexOf(untouched, child.name) < 0;
                Assert.AreEqual(expected, child.GetComponent<Door>().IsOpen,
                    child.name + (expected ? " was never opened" : " was opened but is not on any route"));
            }
        }

        IEnumerator Place(Vector3 position, float yaw)
        {
            bot.Player.Teleport(position, yaw);
            yield return bot.Wait(0.2f);
        }

        static Collider Handle(string path)
        {
            GameObject handle = GameObject.Find(path);
            Assert.IsNotNull(handle, "Missing " + path);
            return handle.GetComponent<Collider>();
        }
    }
}
