using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M2 integration: solutions from the route solver (Builds/routes.txt) played from the street through real input
    // against the locks as built. Security is off: these cover locks, tools and pickups, not stealth.
    public class RouteTests
    {
        const string Ladder = "Level/Traversals/Roof Ladder/Ladder";
        const string LadderTop = "Level/Traversals/Roof Ladder/Ladder Top";
        const string HatchLid = "Level/Traversals/Roof Hatch/Hatch Lid/Pivot/Leaf";
        const string HatchLadder = "Level/Traversals/Roof Hatch/Hatch Ladder";
        const string Grate = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";
        const string Crate = "Level/Basement/Window Crate";

        static readonly Vector3 LadderFoot = new Vector3(1.8f, 0f, 14.7f);
        static readonly Vector3 HatchStand = new Vector3(2f, 3.2f, 13.05f);
        static readonly Vector3 WellStand = new Vector3(7f, 0f, 14.6f);
        static readonly Vector3 CardStand = new Vector3(2f, 0f, 13.4f);
        static readonly Vector3 NoteStand = new Vector3(2.2f, 0f, 11.3f);
        static readonly Vector3 SafeStand = new Vector3(8.3f, 0f, 13.3f);
        static readonly Vector3 VanStand = new Vector3(11.2f, 0f, -4.5f);

        Bot bot;
        Inventory inventory;
        Interactor interactor;
        HeistState heist;
        float lockSeconds;
        bool working;
        readonly List<float> toolNoises = new List<float>();   // radii heard while a tool is on a lock

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = Inventory.Of(bot.Player);
            interactor = bot.Player.GetComponent<Interactor>();
            heist = HeistState.Instance;
            GameObject.Find("Level/Security").SetActive(false);
            lockSeconds = 0f;
            working = false;
            toolNoises.Clear();
            Noise.Emitted += OnNoise;
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            Noise.Emitted -= OnNoise;
            Time.captureFramerate = 0;
        }

        void OnNoise(Vector3 at, float radius)
        {
            if (working) toolNoises.Add(radius);
        }

        // routes.txt, trays in the safe: Roof Hatch, Lock pick, safe code, 46.0 s.
        [UnityTest]
        public IEnumerator Lock_Pick_Through_The_Roof_Takes_The_Safe_By_Code_And_Leaves_No_Damage()
        {
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick }));
            Assert.AreEqual("Street", bot.Room);

            yield return AroundTheSide();
            yield return bot.WalkTo(LadderFoot);
            yield return bot.Use(Handle(Ladder));
            Assert.AreEqual("Roof", bot.Room);
            Vector3 ladderHead = bot.Player.transform.position;

            yield return bot.WalkTo(HatchStand);
            yield return Defeat(Handle(HatchLid), LockAt("Level/Traversals/Roof Hatch"), 6f);
            yield return bot.Use(Handle(HatchLid));
            Assert.AreEqual("Staff Room", bot.Room);
            Vector3 underHatch = bot.Player.transform.position;

            yield return Through("Office Door", "Corridor", 6f);
            yield return TakeCodeAndCash();
            yield return Through("Workshop Door", "Corridor", 6f);
            yield return Through("Stockroom Door", "Workshop", 14f);
            yield return Through("Strong Room Door", "Stockroom", 14f);
            yield return EmptyTheSafeWithTheCode();

            Assert.AreEqual(46f, lockSeconds, 0.001f, "The solver prices this route at 46.0 s of lock work");
            Assert.AreEqual(37500, heist.Loot);

            yield return bot.WalkTo(underHatch);
            yield return bot.Use(Handle(HatchLadder));
            Assert.AreEqual("Roof", bot.Room);
            yield return bot.WalkTo(ladderHead);
            yield return bot.Use(Handle(LadderTop));
            Assert.AreEqual("Alley", bot.Room);
            yield return LeaveInTheVan();

            Assert.AreEqual(0, ForcedLocks().Count, "A pick and a code leave nothing for security to find: " + string.Join(", ", ForcedLocks()));
            Assert.Greater(toolNoises.Count, 60, "46 s of picking is heard twice a second");
            Assert.IsTrue(toolNoises.TrueForAll(r => r == 1f), "The pick is never heard beyond 1 m");
        }

        // routes.txt, trays in the safe: Basement Window, Crowbar, safe code, 15.5 s.
        [UnityTest]
        public IEnumerator Crowbar_Through_The_Window_Is_Fast_Loud_And_Leaves_Every_Lock_Forced()
        {
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Crowbar }));
            yield return Equip(2, ToolId.Crowbar);

            yield return AroundTheSide();
            yield return bot.WalkTo(WellStand);
            yield return Defeat(Handle(Grate), LockAt("Level/Traversals/Basement Window"), 1.5f);
            yield return bot.Use(Handle(Grate));
            Assert.AreEqual("Utility", bot.Room);
            Vector3 underWindow = bot.Player.transform.position;

            yield return Through("Office Door", "Corridor", 2f);
            yield return TakeCodeAndCash();
            yield return Through("Workshop Door", "Corridor", 2f);
            yield return Through("Stockroom Door", "Workshop", 5f);
            yield return Through("Strong Room Door", "Stockroom", 5f);
            yield return EmptyTheSafeWithTheCode();

            Assert.AreEqual(15.5f, lockSeconds, 0.001f, "The solver prices this route at 15.5 s of lock work");
            Assert.AreEqual(37500, heist.Loot);

            yield return bot.WalkTo(underWindow);
            yield return bot.Use(Handle(Crate));
            Assert.AreEqual("Alley", bot.Room);
            yield return LeaveInTheVan();

            CollectionAssert.AreEquivalent(
                new[] { "Basement Window", "Office Door", "Workshop Door", "Stockroom Door", "Strong Room Door" }, ForcedLocks());
            CollectionAssert.AreEqual(new[] { 12f, 12f, 12f, 12f, 12f }, toolNoises, "One 12 m burst per lock forced and nothing else");
        }

        // The quiet way in and the plain way out: cut the window, take the kitchen card, leave by the front door.
        [UnityTest]
        public IEnumerator Glass_Cutter_And_The_Kitchen_Card_Walk_Out_The_Front_Door_But_The_Pane_Shows()
        {
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.GlassCutter }));
            yield return Equip(2, ToolId.GlassCutter);

            yield return AroundTheSide();
            yield return bot.WalkTo(WellStand);
            yield return Defeat(Handle(Grate), LockAt("Level/Traversals/Basement Window"), 8f);
            yield return bot.Use(Handle(Grate));
            Assert.AreEqual("Utility", bot.Room);

            yield return bot.WalkTo(CardStand);
            Assert.AreEqual("Staff Room", bot.Room);
            yield return bot.Interact(Handle("Level/Pickups/Key Card L1"));
            Assert.AreEqual(1, inventory.KeyLevel);

            // The staff door takes the card; the front door opens by hand from the showroom.
            yield return bot.WalkTo(new Vector3(5f, 0f, 1.2f));
            Assert.AreEqual("Showroom", bot.Room);
            yield return bot.WalkTo(new Vector3(5f, 0f, -2f));
            Assert.AreEqual("Street", bot.Room);

            Lock staff = LockAt("Level/Doors/Staff Door");
            Lock front = LockAt("Level/Doors/Front Door");
            Assert.IsFalse(staff.IsLocked);
            Assert.IsFalse(front.IsLocked);
            Assert.IsTrue(LockAt("Level/Doors/Back Door").IsLocked, "The back door was never touched");
            CollectionAssert.AreEquivalent(new[] { "Basement Window" }, ForcedLocks(), "A cut pane is the only damage on this route");
            Assert.AreEqual(8f, lockSeconds, 0.001f);
            Assert.GreaterOrEqual(toolNoises.Count, 15, "8 s of cutting is heard twice a second");
            Assert.IsTrue(toolNoises.TrueForAll(r => r == 2f), "The cutter is never heard beyond 2 m");
        }

        // Helpers

        IEnumerator Equip(int slot, ToolId expected)
        {
            bot.Input.frame.equip = slot;
            yield return null;
            yield return null;
            Assert.IsNotNull(inventory.Equipped, $"Slot {slot} is empty");
            Assert.AreEqual(expected, inventory.Equipped.id);
        }

        // Walks up to a locked door from the given room and works the lock with the equipped tool.
        IEnumerator Through(string doorName, string fromRoom, float expectedSeconds)
        {
            Door door = GameObject.Find("Level/Doors/" + doorName).GetComponent<Door>();
            Vector3 stand = Vector3.zero;
            bool found = false;
            foreach (float side in new[] { 1f, -1f })
            {
                Vector3 candidate = door.DoorwayCenter + door.transform.forward * side * 0.9f;
                candidate.y = door.transform.position.y;
                RoomVolume room = RoomVolume.At(candidate + Vector3.up * 0.5f);
                if (room == null || room.roomName != fromRoom) continue;
                stand = candidate;
                found = true;
            }

            Assert.IsTrue(found, $"{doorName} has no side in {fromRoom}");
            yield return bot.WalkTo(stand);
            Assert.AreEqual(fromRoom, bot.Room);
            yield return Defeat(door.leaf, door.Lock, expectedSeconds);
            Assert.IsFalse(door.IsOpen, "Defeating the lock does not open the door by itself");
        }

        // Real hold input on a locked handle: a hold released halfway must not count, a full one must.
        IEnumerator Defeat(Collider handle, Lock target, float expectedSeconds)
        {
            ToolDef tool = inventory.Equipped;
            Assert.IsNotNull(tool, "Nothing equipped");
            Assert.IsTrue(target.IsLocked, handle.name + " should still be locked");

            yield return bot.Interact(handle);
            Assert.IsTrue(target.IsLocked, "A press must not open a locked " + handle.name);
            Assert.AreEqual(target.LockedLabel, interactor.Prompt);
            Assert.AreEqual($"Hold E: {tool.name} ({expectedSeconds.ToString("0.#", System.Globalization.CultureInfo.InvariantCulture)} s)",
                interactor.HoldPrompt);

            working = true;
            yield return bot.Hold(handle, expectedSeconds * 0.5f);
            Assert.IsTrue(target.IsLocked, "A hold released halfway must not open the lock");

            yield return bot.Hold(handle, expectedSeconds + 0.1f);
            working = false;
            Assert.IsFalse(target.IsLocked, $"{tool.name} held for {expectedSeconds} s did not open the lock");
            Assert.AreEqual(tool.forces, target.WasForced);
            lockSeconds += expectedSeconds;
        }

        IEnumerator TakeCodeAndCash()
        {
            yield return bot.WalkTo(NoteStand);
            Assert.AreEqual("Office", bot.Room);
            yield return bot.Interact(Handle("Level/Pickups/Safe Code Note"));
            Assert.IsTrue(inventory.KnowsSafeCode);

            Loot cash = null;
            foreach (Loot item in Object.FindObjectsByType<Loot>(FindObjectsInactive.Exclude))
                if (item.label == "cash box") cash = item;
            Assert.IsNotNull(cash, "No cash box in the office");
            yield return bot.Interact(cash.GetComponent<Collider>());
            Assert.AreEqual(1500, heist.Loot);
        }

        IEnumerator EmptyTheSafeWithTheCode()
        {
            Safe safe = GameObject.Find("Level/Ground/Props/Safe").GetComponent<Safe>();
            yield return bot.WalkTo(SafeStand);
            Assert.AreEqual("Strong Room", bot.Room);
            Assert.IsFalse(safe.IsOpen);
            yield return bot.Interact(safe.GetComponent<Collider>());
            Assert.IsTrue(safe.IsOpen, "The code from the office must open the safe");
            foreach (GameObject tray in safe.contents) yield return bot.Interact(tray.GetComponent<Collider>());
        }

        // Doors are not NavMesh obstacles, so the shortest path between street and alley runs through the locked
        // building. The side passage is named as a waypoint to keep the bot outside.
        IEnumerator AroundTheSide()
        {
            yield return bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            Assert.AreEqual("Side Passage", bot.Room);
        }

        IEnumerator LeaveInTheVan()
        {
            yield return AroundTheSide();
            yield return bot.WalkTo(VanStand);
            yield return bot.Interact(Handle("Level/Heist/Getaway Van"));
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current);
            Assert.IsTrue(heist.Won);
        }

        static List<string> ForcedLocks()
        {
            var names = new List<string>();
            foreach (Lock padlock in Object.FindObjectsByType<Lock>(FindObjectsInactive.Include))
                if (padlock.WasForced) names.Add(padlock.name);
            return names;
        }

        static Lock LockAt(string path)
        {
            GameObject holder = GameObject.Find(path);
            Assert.IsNotNull(holder, "Missing " + path);
            Lock padlock = holder.GetComponent<Lock>();
            Assert.IsNotNull(padlock, path + " has no Lock");
            return padlock;
        }

        static Collider Handle(string path)
        {
            GameObject handle = GameObject.Find(path);
            Assert.IsNotNull(handle, "Missing " + path);
            return handle.GetComponent<Collider>();
        }
    }
}
