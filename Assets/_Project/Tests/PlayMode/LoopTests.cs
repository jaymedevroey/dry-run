using System;
using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M3 exit: day intel matches the night, and the plan drives the mission. One run through all three phases with the
    // real systems of every package: the bot scouts by day, the plan board model works from what he saw, and the night
    // starts from that plan.
    public class LoopTests
    {
        const string BackDoor = "Level/Doors/Back Door";
        const string FrontDoor = "Level/Doors/Front Door";
        const string Hatch = "Level/Traversals/Roof Hatch";
        const string HatchLid = "Level/Traversals/Roof Hatch/Hatch Lid/Pivot/Leaf";
        const string HatchLadder = "Level/Traversals/Roof Hatch/Hatch Ladder";
        const string Ladder = "Level/Traversals/Roof Ladder/Ladder";
        const string AlleySpot = "Level/Getaway Spots/Alley";
        const string StreetSpot = "Level/Getaway Spots/Street";
        const string Van = "Level/Heist/Getaway Van";

        static readonly Vector3 VanStand = new Vector3(11.2f, 0f, -4.5f);
        static readonly Vector3 BackDoorStand = new Vector3(4.4f, 0f, 15.3f);
        static readonly Vector3 LadderFoot = new Vector3(1.8f, 0f, 14.7f);
        static readonly Vector3 HatchStand = new Vector3(2f, 3.2f, 13.05f);

        Bot bot;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(Player());
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Scouted_By_Day_Planned_On_The_Board_And_Started_From_The_Plan_At_Night()
        {
            Assert.AreEqual(Recon.State.Visiting, Recon.Instance.Current);
            Assert.IsFalse(Subject(FrontDoor).GetComponent<Lock>().IsLocked, "The shop is open by day");

            // From the pavement: the showroom through the shop window, and the front door. M4.11 closed the window
            // displays' backs, so the showroom shows through the glass beside the east display.
            bot.Player.Teleport(new Vector3(7.05f, 0.02f, -1.5f), 0f);
            yield return Study(RoomSubject("Showroom"), 1.2f);
            Assert.IsTrue(Session.Intel.Knows(RoomSubject("Showroom").id), "The showroom is seen through the shop window");
            Assert.AreEqual("Street", bot.Room, "He never went in");

            // Round the side to the alley: read the back door's lock from close by, and look at the alley bay.
            yield return bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            yield return bot.WalkTo(BackDoorStand);
            yield return Study(Subject(BackDoor), 1.2f);
            IntelRecord door = Session.Intel.Get(Subject(BackDoor).id);
            Assert.IsNotNull(door, "The back door was looked at from 1.3 m");
            Assert.AreEqual(IntelKind.Entry, door.kind);
            StringAssert.Contains("tier 2", door.facts);
            StringAssert.Contains("opens by hand from inside", door.facts);
            yield return Study(Subject(AlleySpot), 1.2f);
            Assert.IsTrue(Session.Intel.Knows(Subject(AlleySpot).id));

            // What he did not see is not there.
            foreach (string unseen in new[] { "Level/Ground/Props/Safe", "Level/Security/Camera Strong Room", "Level/Security/Guard", Hatch })
                Assert.IsFalse(Session.Intel.Knows(Subject(unseen).id), unseen + " was never in view");
            Assert.AreEqual(Recon.State.Visiting, Recon.Instance.Current, "Street, side passage and alley are public");

            // Leave by the van: the visit ends and the plan board opens.
            yield return bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            yield return bot.WalkTo(VanStand);
            yield return bot.Interact(GameObject.Find(Van).GetComponent<Collider>());
            Assert.AreEqual(Recon.State.Left, Recon.Instance.Current);
            yield return WaitUntil(() => Session.Phase == LevelPhase.Planning && Board() != null && Board().IsOpen, 10f, "the plan board");

            PlanBoardModel model = Board().Model;
            string backDoorId = Subject(BackDoor).id, alleyId = Subject(AlleySpot).id;
            Assert.IsFalse(model.ChooseEntry(Subject(Hatch).id), "An entry he never saw cannot be planned");
            Assert.IsFalse(model.Valid(out string problem), "No entry, no getaway: " + problem);
            Assert.IsFalse(model.Start());
            Assert.AreEqual(LevelPhase.Planning, Session.Phase);

            Assert.IsTrue(model.ChooseEntry(backDoorId));
            Assert.IsTrue(model.ChooseGetaway(alleyId));
            Assert.IsTrue(model.ToggleTool(ToolId.LockPick));
            Assert.AreEqual(1900, model.Cost, "Lock pick 400 plus the alley bay 1,500");
            Assert.IsTrue(model.Valid(out problem), problem);
            Assert.IsTrue(model.Start());

            yield return WaitUntil(() => Session.Phase == LevelPhase.Night && HeistState.Instance != null
                && HeistState.Instance.Current == HeistState.Phase.Stealth && GameObject.Find("Level/Security/Guard") != null, 5f, "the night");
            yield return null;
            yield return null;
            bot = new Bot(Player());
            yield return null;

            // The night is the plan: start outside the back door, lock pick in hand, van on the alley bay.
            EntryPoint entry = GameObject.Find(BackDoor).GetComponent<EntryPoint>();
            Assert.Less(Flat(entry.spawn, bot.Player.transform.position), 0.3f, "The run starts at the planned entry");
            Assert.AreEqual("Alley", bot.Room);
            Inventory inventory = Inventory.Of(bot.Player);
            Assert.AreEqual(1, inventory.Loadout.Count);
            Assert.AreEqual(ToolId.LockPick, inventory.Equipped.id);
            Assert.IsFalse(bot.Player.GetComponent<LoadoutScreen>().IsOpen, "The plan replaces the loadout screen");
            Assert.IsFalse(bot.Player.Frozen);
            GetawaySpot spot = GameObject.Find(AlleySpot).GetComponent<GetawaySpot>();
            Assert.Less(Flat(spot.vanPosition, GameObject.Find(Van).GetComponent<Collider>().bounds.center), 0.1f, "The van waits on the alley bay");
            Assert.IsNull(GameObject.Find("Level/Day"), "The day people are gone at night");

            // And the day's intel is the night's truth: the lock he read is the lock he now picks.
            Assert.IsTrue(Session.Intel.Get(backDoorId).SameAs(Subject(BackDoor).Describe(true)), "The back door changed between day and night");
            Door back = GameObject.Find(BackDoor).GetComponent<Door>();
            Assert.IsTrue(back.IsLocked);
            yield return bot.WalkTo(new Vector3(back.DoorwayCenter.x, 0f, back.DoorwayCenter.z + 0.9f));
            yield return bot.Hold(back.leaf, 14.2f);
            Assert.IsFalse(back.IsLocked, "14 s with the planned lock pick opens the tier 2 back door");
            Assert.IsFalse(back.Lock.WasForced);
        }

        [UnityTest]
        public IEnumerator Standing_Still_Is_Not_Scouting()
        {
            // At the spawn, facing the shop: the front door is in view, nothing else an entry or a getaway needs.
            yield return bot.Wait(1.5f);
            var entries = new List<string>();
            foreach (IntelRecord record in Session.Intel.OfKind(IntelKind.Entry)) entries.Add(record.label);
            CollectionAssert.AreEquivalent(new[] { "Front Door" }, entries);
            Assert.IsFalse(Session.Intel.OfKind(IntelKind.Getaway).GetEnumerator().MoveNext(), "No getaway spot is in view from the spawn");
            Assert.IsNull(Session.Intel.Get(Subject(FrontDoor).id).facts, "From 3 m the lock cannot be read");

            var model = new PlanBoardModel(Session.Intel) { Load = phase => Assert.Fail("A plan without a getaway must not start") };
            Assert.IsTrue(model.ChooseEntry(Subject(FrontDoor).id));
            Assert.IsFalse(model.Start());
        }

        // M3.10: what is unlatched by day stays open at night, unless staff check it at closing.
        [UnityTest]
        public IEnumerator Hatch_Unlatched_By_Day_Is_Open_At_Night_And_The_Back_Door_Is_Locked_Again()
        {
            // Nobody and nothing to see him: this is about the latches.
            GameObject.Find("Level/Day").SetActive(false);
            foreach (SecurityCamera camera in UnityEngine.Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude))
                camera.gameObject.SetActive(false);
            Lock hatch = GameObject.Find(Hatch).GetComponent<Lock>();
            Door back = GameObject.Find(BackDoor).GetComponent<Door>();
            Assert.IsTrue(hatch.IsLocked);
            Assert.IsTrue(back.IsLocked);
            Assert.IsFalse(hatch.checkedAtClosing);
            Assert.IsTrue(back.Lock.checkedAtClosing);

            // From inside, by hand: the back door from the corridor, the hatch from the staff room ladder.
            bot.Player.Teleport(new Vector3(back.DoorwayCenter.x, 0.02f, back.DoorwayCenter.z - 0.9f), 0f);
            yield return bot.Wait(0.2f);
            yield return bot.Interact(back.leaf);
            Assert.IsFalse(back.IsLocked, "The back door opens by hand from the corridor");

            bot.Player.Teleport(new Vector3(0.9f, 0.02f, 13.05f), 270f);
            yield return bot.Wait(0.2f);
            yield return bot.Use(GameObject.Find(HatchLadder).GetComponent<Collider>());
            Assert.AreEqual("Roof", bot.Room);
            Assert.IsFalse(hatch.IsLocked);

            Session.Load(LevelPhase.Planning);
            yield return null;
            yield return null;
            CollectionAssert.AreEquivalent(new[] { hatch.Id }, Session.Unlatched, "Only the hatch stays unlatched after closing");

            Session.Load(LevelPhase.Night);
            yield return null;
            yield return null;
            bot = new Bot(Player());
            yield return null;
            Assert.IsFalse(GameObject.Find(Hatch).GetComponent<Lock>().IsLocked, "The hatch he unlatched by day is open at night");
            Assert.IsFalse(GameObject.Find(Hatch).GetComponent<Lock>().WasForced);
            Assert.IsTrue(GameObject.Find(BackDoor).GetComponent<Lock>().IsLocked, "Staff locked the back door when they left");
            Assert.IsTrue(GameObject.Find(FrontDoor).GetComponent<Lock>().IsLocked);

            // The prepared way in costs no tool and no time.
            bot.Player.Teleport(new Vector3(1.8f, 0.02f, 15.6f), 180f);
            yield return bot.Wait(0.2f);
            yield return bot.WalkTo(LadderFoot);
            yield return bot.Use(GameObject.Find(Ladder).GetComponent<Collider>());
            yield return bot.WalkTo(HatchStand);
            yield return bot.Use(GameObject.Find(HatchLid).GetComponent<Collider>());
            Assert.AreEqual("Staff Room", bot.Room, "In through the hatch with empty hands");

            // A fresh run forgets it.
            Session.Begin(LevelPhase.Night);
            Assert.AreEqual(0, Session.Unlatched.Count);
        }

        // Helpers

        static FirstPersonController Player() => GameObject.Find("Player").GetComponent<FirstPersonController>();

        static PlanBoard Board()
        {
            GameObject player = GameObject.Find("Player");
            return player != null ? player.GetComponent<PlanBoard>() : null;
        }

        static IntelSubject Subject(string path, bool optional = false)
        {
            GameObject holder = Find(path);
            if (holder == null && optional) return null;
            Assert.IsNotNull(holder, "Missing " + path);
            IntelSubject subject = holder.GetComponent<IntelSubject>();
            if (subject == null && optional) return null;
            Assert.IsNotNull(subject, path + " has no IntelSubject");
            return subject;
        }

        // GameObject.Find skips inactive objects; the night guard is one by day.
        static GameObject Find(string path)
        {
            GameObject found = GameObject.Find(path);
            if (found != null) return found;
            int cut = path.IndexOf('/');
            GameObject root = GameObject.Find(path.Substring(0, cut));
            Transform child = root != null ? root.transform.Find(path.Substring(cut + 1)) : null;
            return child != null ? child.gameObject : null;
        }

        static IntelSubject RoomSubject(string room)
        {
            IntelSubject subject = RoomVolume.Find(room).GetComponent<IntelSubject>();
            Assert.IsNotNull(subject, room + " has no IntelSubject");
            return subject;
        }

        // Looks at the subject for the given time, the way a player studies something.
        IEnumerator Study(IntelSubject subject, float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                bot.LookAt(subject.Focus);
                yield return null;
            }
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }

        static IEnumerator WaitUntil(Func<bool> done, float timeout, string what)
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
