using System.Collections;
using System.Collections.Generic;
using System.Linq;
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
    // M6-start-capture, step 1: a first-time player in the level as built, measured, not asserted. Each run logs one
    // "[DryRun] Naive |" line with the times from spawn and the chain that caught him (NaiveRecorder). The night runs
    // start from a plan as the board makes one (entry, street van, the loadout a rushed board gives); one run goes the
    // whole way from a fresh game as the game starts it (Session.Begin(Day) and the scene, the van, the board, the night).
    public class NaiveStartTests
    {
        const string Front = "Doors/Front Door", Back = "Doors/Back Door", Roof = "Traversals/Roof Hatch", Window = "Traversals/Basement Window";
        const string Street = "Getaway Spots/Street";
        const float NightSeconds = 130f, DaySeconds = 120f;

        Bot bot;
        NaiveRecorder rec;
        HeistState heist;

        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        IEnumerator Night(string entry, bool drivesUi, params ToolId[] tools)
        {
            Session.Begin(LevelPhase.Night);
            if (entry != null)
            {
                // The plan names intel ids: read them off the level as the board would have them.
                SceneManager.LoadScene(Session.Level);
                yield return null;
                string entryId = IdOf(entry), streetId = IdOf(Street);
                Session.Begin(LevelPhase.Night);
                Session.Plan = new Plan { entryId = entryId, getawayId = streetId, loadout = new List<ToolId>(tools) };
            }

            yield return LoadAndAttach(drivesUi);
        }

        IEnumerator LoadAndAttach(bool drivesUi = false)
        {
            SceneManager.LoadScene(Session.Level);
            yield return null;
            heist = HeistState.Instance;
            bot = new Bot(heist.Player, drivesUi);
            rec = NaiveRecorder.Attach();
            yield return null;
        }

        static string IdOf(string path) => GameObject.Find("Level/" + path).GetComponent<IntelSubject>().id;

        void Report(string scenario) => Debug.Log(rec.Summary(scenario));

        static Door Door(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        IEnumerator Walk(params Vector3[] points)
        {
            foreach (Vector3 point in points)
            {
                if (rec.Over) break;
                yield return rec.Until(bot.WalkTo(point, 90f));
            }

            bot.Input.frame.move = Vector2.zero;
        }

        IEnumerator PickAndOpen(Door door)
        {
            Inventory inventory = Inventory.Of(bot.Player);
            float seconds = inventory.Equipped != null ? door.Lock.SecondsWith(inventory.Equipped) : 0f;
            if (door.Lock.IsLocked && seconds > 0f) yield return rec.Until(bot.Hold(door.leaf, seconds + 0.1f));
            if (!door.Lock.IsLocked && !door.IsOpen) yield return rec.Until(bot.Interact(door.leaf));
            yield return rec.Until(bot.Wait(0.6f));
        }

        // ---- night: (a) stand still at every entry the board offers, and at the level default with the loadout screen

        [UnityTest]
        public IEnumerator Night_Stand_Still_At_The_Planned_Entry([Values(Front, Back, Roof, Window)] string entry)
        {
            yield return Night(entry, false, ToolId.LockPick);
            yield return rec.Idle(NightSeconds);
            Report($"night, plan {entry}, stand still");
        }

        // No plan: the level default spawn (street) and the loadout screen, kept open as long as a first-time player
        // reads it, then stand still. The night clock runs from the scene load.
        [UnityTest]
        public IEnumerator Night_Without_A_Plan_Loadout_Screen_Then_Stand_Still([Values(0f, 30f, 60f)] float onScreen)
        {
            yield return Night(null, true);
            var screen = Object.FindAnyObjectByType<LoadoutScreen>();
            Assert.IsTrue(screen != null && screen.IsOpen, "Control: the loadout screen is open");
            yield return rec.Idle(onScreen);
            if (!rec.Over) screen.Confirm();
            yield return rec.Idle(NightSeconds);
            Report($"night, no plan, {onScreen:0} s on the loadout screen, stand still");
        }

        // ---- night: (b) walk in by the nearest door, with the pick the board suggests, and wander

        [UnityTest]
        public IEnumerator Night_Walk_In_By_The_Front_Door([Values(ToolId.LockPick, ToolId.Crowbar)] ToolId tool)
        {
            yield return Night(Front, false, tool);
            yield return PickAndOpen(Door("Front Door"));
            for (int i = 0; i < 6 && !rec.Over; i++)
                yield return Walk(new Vector3(5f, 0f, 2f), new Vector3(2.5f, 0f, 3.5f), new Vector3(8f, 0f, 3.5f), new Vector3(5f, 0f, 5.5f));
            yield return rec.Idle(NightSeconds);
            Report($"night, plan front door, {tool}, walk in and look round the showroom");
        }

        [UnityTest]
        public IEnumerator Night_Walk_In_By_The_Back_Door([Values(ToolId.LockPick, ToolId.Crowbar)] ToolId tool, [Values(0f, 10f)] float lookFirst)
        {
            yield return Night(Back, false, tool);
            Door back = Door("Back Door");
            Inventory inventory = Inventory.Of(bot.Player);
            yield return rec.Until(bot.Hold(back.leaf, back.Lock.SecondsWith(inventory.Equipped) + 0.1f));
            yield return rec.Idle(rec.Elapsed + lookFirst);
            yield return PickAndOpen(back);
            for (int i = 0; i < 6 && !rec.Over; i++)
                yield return Walk(new Vector3(4.4f, 0f, 12.5f), new Vector3(4.4f, 0f, 9.5f));
            yield return rec.Idle(NightSeconds);
            Report($"night, plan back door, {tool}, open {lookFirst:0} s after the lock gives, walk in and up and down the corridor");
        }

        // The exposure window of the back door: unlocked and opened at a given second of the night, he steps in and
        // stands inside it. Caught or not within 10 s, over one guard lap (45.58 s).
        [UnityTest]
        public IEnumerator Night_Back_Door_Opened_At([Values(2f, 6f, 10f, 13f, 14f, 15f, 18f, 22f, 26f, 30f, 34f, 38f, 42f, 46f)] float at)
        {
            yield return Night(Back, false, ToolId.LockPick);
            Door back = Door("Back Door");
            yield return rec.Idle(at);
            back.Lock.Unlock(false);
            yield return PickAndOpen(back);
            yield return Walk(new Vector3(4.4f, 0f, 13.3f));
            yield return rec.Idle(at + 10f);
            Report($"night, back door opened at {at:0} s, one step in");
        }

        // ---- night: (c) walk round the outside of the building

        [UnityTest]
        public IEnumerator Night_Walk_Around_The_Building()
        {
            yield return Night(Front, false, ToolId.LockPick);
            Vector3 side = RoomVolume.Find("Side Passage").anchor, alley = RoomVolume.Find("Alley").anchor;
            Vector3 street = bot.Player.transform.position;
            while (!rec.Over && rec.Elapsed < NightSeconds)
                yield return Walk(new Vector3(8f, 0f, -2f), side, alley, new Vector3(1.8f, 0f, 15.6f), alley, side, street);
            Report("night, plan front door, walk round the outside");
        }

        // ---- night: (d) the night lines taken literally by a player who did not read the code by day:
        // N0 "Pick the back door", N2 "Watch him through the shop window" (the vantage the line points to), N1 "In by
        // the back". He stands at the vantage, upright, looking into the shop.

        [UnityTest]
        public IEnumerator Night_Follows_The_Guidance_Literally()
        {
            yield return Night(Back, false, ToolId.LockPick);
            Door back = Door("Back Door");
            Inventory inventory = Inventory.Of(bot.Player);
            yield return rec.Until(bot.Hold(back.leaf, back.Lock.SecondsWith(inventory.Equipped) + 0.1f));
            Vector3 side = RoomVolume.Find("Side Passage").anchor;
            yield return Walk(side, DryRun.Tutorial.HintTable.WindowVantage);
            bot.LookAt(new Vector3(4f, 1.5f, 3f));
            float watchUntil = rec.Elapsed + 100f;
            yield return rec.Idle(watchUntil);
            yield return Walk(side, new Vector3(4.4f, 0f, 15.2f));
            yield return PickAndOpen(back);
            yield return Walk(new Vector3(4.4f, 0f, 12.5f));
            yield return rec.Idle(rec.Elapsed + 40f);
            Report("night, plan back door, the night lines taken literally (pick, watch from the window vantage, in by the back)");
        }

        // ---- day

        IEnumerator Day()
        {
            Session.Begin(LevelPhase.Day);
            yield return LoadAndAttach();
        }

        [UnityTest]
        public IEnumerator Day_Stand_Still()
        {
            yield return Day();
            yield return rec.Idle(DaySeconds);
            Report("day, stand still at the spawn");
        }

        [UnityTest]
        public IEnumerator Day_Wander_The_Public_Rooms()
        {
            yield return Day();
            while (!rec.Over && rec.Elapsed < DaySeconds)
                yield return Walk(new Vector3(5f, 0f, 1.3f), new Vector3(2.6f, 0f, 5.9f), new Vector3(1.8f, 0f, 8.4f),
                    new Vector3(2.6f, 0f, 5.9f), new Vector3(6.5f, 0f, 4.9f), new Vector3(5f, 0f, 1.3f));
            Report("day, wander the showroom and the consultation room");
        }

        // Into the staff rooms the naive way: through the staff door the moment it opens, whoever is looking.
        [UnityTest]
        public IEnumerator Day_Into_The_Staff_Rooms()
        {
            yield return Day();
            yield return Walk(new Vector3(5f, 0f, 1.5f), new Vector3(3.4f, 0f, 6.3f));
            Door staff = Door("Staff Door");
            while (!rec.Over && !staff.IsOpen && rec.Elapsed < 240f) yield return null;
            yield return Walk(new Vector3(4.4f, 0f, 9f), new Vector3(2.4f, 0f, 13.2f));
            yield return rec.Idle(rec.Elapsed + 30f);
            Report("day, through the staff door when it opens, to the staff room");
        }

        // ---- the whole way from a fresh game: day (look at the shop from the street, leave by the van), the board
        // rushed (the first entry it offers, the street, a pick), the night (stand still, or pick the door and walk in)

        [UnityTest]
        public IEnumerator Fresh_Game_Through_The_Board_To_The_Night([Values(false, true)] bool walkIn)
        {
            yield return Day();
            bot.LookAt(new Vector3(5f, 1.5f, 0f));
            yield return rec.Idle(4f);
            bot.LookAt(new Vector3(8f, 1.5f, 0f));
            yield return rec.Idle(8f);
            Collider van = Object.FindAnyObjectByType<Getaway>().GetComponent<Collider>();
            yield return Walk(EscapingPlayer.VanStand);
            yield return rec.Until(bot.Interact(van));
            Report("fresh game, day: look at the shop, leave by the van");
            Assert.AreEqual(Recon.State.Left, Recon.Instance.Current, "Control: the visit ended by the van");

            HeistState day = HeistState.Instance;
            for (float t = 0f; HeistState.Instance == null || HeistState.Instance == day; t += Time.deltaTime)
            {
                Assert.Less(t, 10f, "The board never loaded");
                yield return null;
            }

            yield return null;
            Assert.AreEqual(LevelPhase.Planning, Session.Phase);
            var board = new PlanBoardModel(Session.Intel);
            List<IntelRecord> entries = board.Known(IntelKind.Entry).ToList();
            Assert.IsNotEmpty(entries, "The day gave no entry");
            Assert.IsTrue(board.ChooseEntry(entries[0].id), "entry " + entries[0].id);
            List<IntelRecord> spots = board.Known(IntelKind.Getaway).ToList();
            Assert.IsNotEmpty(spots, "The day gave no getaway spot");
            Assert.IsTrue(board.ChooseGetaway(spots[0].id), "getaway " + spots[0].id);
            board.ToggleTool(ToolId.LockPick);
            HeistState planning = HeistState.Instance;
            Assert.IsTrue(board.Start(), "The rushed plan starts: " + string.Join("; ", board.Problems));
            for (float t = 0f; HeistState.Instance == null || HeistState.Instance == planning; t += Time.deltaTime)
            {
                Assert.Less(t, 10f, "The night never loaded");
                yield return null;
            }

            heist = HeistState.Instance;
            bot = new Bot(heist.Player);
            rec = NaiveRecorder.Attach();
            yield return null;
            string entryName = entries[0].id;
            bool front = entryName == Door("Front Door").GetComponent<IntelSubject>().id;
            if (walkIn && front)
            {
                yield return PickAndOpen(Door("Front Door"));
                for (int i = 0; i < 6 && !rec.Over; i++)
                    yield return Walk(new Vector3(5f, 0f, 2f), new Vector3(2.5f, 0f, 3.5f), new Vector3(8f, 0f, 3.5f), new Vector3(5f, 0f, 5.5f));
            }

            yield return rec.Idle(NightSeconds);
            Report($"fresh game, board rushed ({entryName} of {entries.Count} known, street, pick), night: {(walkIn ? "pick the door and walk in" : "stand still")}");
        }
    }
}
