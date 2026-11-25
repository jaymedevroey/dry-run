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
    // M3.05 plan board and M3.07 planning budget: PlanRules, the board's model on hand-made intel, and the board
    // component in the level by phase.
    public class PlanTests
    {
        const string Front = "Entry/Front Door";
        const string Roof = "Entry/Roof Hatch";
        const string Street = "Getaway/Street";
        const string Alley = "Getaway/Alley";
        const string Showroom = "Room/Showroom";
        const string Camera = "Camera/Showroom";
        const string Guard = "Guard/Night";
        const string Safe = "Safe/Strong Room";
        const string Fuse = "FuseBox/Utility";

        readonly List<LevelPhase> requested = new List<LevelPhase>();

        [SetUp]
        public void SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Planning);
            requested.Clear();
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        static IntelRecord Record(string id, IntelKind kind, string label, Vector3 at, string facts = null, Vector3[] path = null) =>
            new IntelRecord { id = id, kind = kind, label = label, position = at, facts = facts, path = path };

        // A small building on three storeys, written by hand: what the intel package would have learned.
        static Intel MakeIntel()
        {
            var intel = new Intel();
            intel.Learn(Record(Showroom, IntelKind.Room, "Showroom", new Vector3(5f, 0f, 3.5f), null,
                new[] { new Vector3(0f, -0.05f, 0f), new Vector3(10f, 2.9f, 7f) }));
            intel.Learn(Record("Room/Office", IntelKind.Room, "Office", new Vector3(1.75f, 0f, 10.75f), null,
                new[] { new Vector3(0f, -0.05f, 9.5f), new Vector3(3.5f, 2.9f, 12f) }));
            intel.Learn(Record("Room/Storage", IntelKind.Room, "Storage", new Vector3(6.75f, -2.6f, 7.25f), null,
                new[] { new Vector3(3.5f, -2.65f, 5f), new Vector3(10f, -0.1f, 9.5f) }));
            intel.Learn(Record("Room/Roof", IntelKind.Room, "Roof", new Vector3(5f, 3.2f, 7f), null,
                new[] { new Vector3(0f, 3.1f, 0f), new Vector3(10f, 9f, 14f) }));
            intel.Learn(Record(Front, IntelKind.Entry, "Front Door", new Vector3(5f, 0f, -0.3f), "tier 2, opens by hand from inside"));
            intel.Learn(Record(Roof, IntelKind.Entry, "Roof Hatch", new Vector3(2f, 3.2f, 13f), "tier 1"));
            intel.Learn(Record("Door/Office", IntelKind.Door, "Office Door", new Vector3(3.5f, 0f, 10.7f), "tier 1, card level 2"));
            intel.Learn(Record(Camera, IntelKind.Camera, "Camera Showroom", new Vector3(9.5f, 2.7f, 6.5f), null,
                new[] { new Vector3(4f, 0f, 4f), new Vector3(8f, 0f, 1f) }));
            intel.Learn(Record(Guard, IntelKind.Guard, "Night guard", new Vector3(5f, 0f, 1.4f), null,
                new[] { new Vector3(5f, 0f, 1.4f), new Vector3(2.6f, 0f, 5.9f), new Vector3(4.4f, 0f, 10.5f) }));
            intel.Learn(Record("Loot/Tray", IntelKind.Loot, "jewellery tray", new Vector3(8.9f, 1f, 13f), "€12,000"));
            intel.Learn(Record(Safe, IntelKind.Safe, "Safe", new Vector3(9f, 0.5f, 13f)));
            intel.Learn(Record(Fuse, IntelKind.FuseBox, "Fuse box", new Vector3(9.8f, -1.1f, 11.3f)));
            intel.Learn(Record(Street, IntelKind.Getaway, "Street", new Vector3(13.5f, 0f, -4.5f), "price 0"));
            intel.Learn(Record(Alley, IntelKind.Getaway, "Alley", new Vector3(3f, 0f, 16.4f), "price 1,500"));
            return intel;
        }

        static Plan PlanWith(string entry, string getaway, params ToolId[] tools) =>
            new Plan { entryId = entry, getawayId = getaway, loadout = new List<ToolId>(tools) };

        static string Problem(Plan plan, Intel intel)
        {
            Assert.IsFalse(PlanRules.Valid(plan, intel, out string problem), "the plan should be refused");
            Assert.IsFalse(string.IsNullOrEmpty(problem), "a refused plan says why");
            return problem;
        }

        PlanBoardModel Model(Intel intel)
        {
            var model = new PlanBoardModel(intel) { Load = phase => requested.Add(phase) };
            model.SetBoardRect(new Rect(16f, 96f, 840f, 560f));
            return model;
        }

        // ---- PlanRules ----

        [Test]
        public void A_Complete_Plan_Within_Budget_Is_Valid()
        {
            Assert.IsTrue(PlanRules.Valid(PlanWith(Front, Alley, ToolId.LockPick, ToolId.GlassCutter), MakeIntel(), out string problem), problem);
            Assert.IsNull(problem);
        }

        [Test]
        public void No_Entry_Is_Refused() => StringAssert.Contains("entry", Problem(PlanWith(null, Street), MakeIntel()));

        [Test]
        public void No_Getaway_Is_Refused() => StringAssert.Contains("getaway", Problem(PlanWith(Front, ""), MakeIntel()));

        [Test]
        public void Unknown_Ids_Are_Refused()
        {
            Intel intel = MakeIntel();
            StringAssert.Contains("not in your intel", Problem(PlanWith("Entry/Back Door", Street), intel));
            StringAssert.Contains("not in your intel", Problem(PlanWith(Front, "Getaway/Side street"), intel));
        }

        [Test]
        public void Ids_Of_The_Wrong_Kind_Are_Refused()
        {
            Intel intel = MakeIntel();
            Assert.AreEqual("Street is not an entry.", Problem(PlanWith(Street, Alley), intel));
            Assert.AreEqual("Office Door is not a getaway spot.", Problem(PlanWith(Front, "Door/Office"), intel));
        }

        [Test]
        public void A_Loadout_Over_Four_Slots_Is_Refused()
        {
            Assert.AreEqual("The loadout takes 5 slots; you can carry 4.", Problem(PlanWith(Front, Street, ToolId.Drill, ToolId.Crowbar), MakeIntel()));
            Assert.IsTrue(PlanRules.Valid(PlanWith(Front, Street, ToolId.Drill, ToolId.LockPick), MakeIntel(), out string problem), problem);
        }

        [Test]
        public void The_Same_Tool_Twice_Is_Refused() =>
            Assert.AreEqual("Lock pick is in the loadout twice.", Problem(PlanWith(Front, Street, ToolId.LockPick, ToolId.LockPick), MakeIntel()));

        [Test]
        public void The_Budget_Cap_Holds_At_The_Exact_Boundary()
        {
            Intel intel = MakeIntel();
            intel.Learn(Record("Getaway/Exact", IntelKind.Getaway, "Exact", Vector3.zero, "price 1,800"));
            intel.Learn(Record("Getaway/Over", IntelKind.Getaway, "Over", Vector3.zero, "price 1,801"));

            Plan exact = PlanWith(Front, "Getaway/Exact", ToolId.Drill);
            Assert.AreEqual(PlanRules.Budget, PlanRules.Cost(exact, intel));
            Assert.IsTrue(PlanRules.Valid(exact, intel, out string problem), problem);

            Plan over = PlanWith(Front, "Getaway/Over", ToolId.Drill);
            Assert.AreEqual(PlanRules.Budget + 1, PlanRules.Cost(over, intel));
            Assert.AreEqual("The plan costs €4,001: €1 over the €4,000 budget.", Problem(over, intel));
        }

        [Test]
        public void Gdd_Prices_Add_Up()
        {
            Intel intel = MakeIntel();
            Assert.AreEqual(400, PlanRules.ToolCost(ToolId.LockPick));
            Assert.AreEqual(300, PlanRules.ToolCost(ToolId.Crowbar));
            Assert.AreEqual(600, PlanRules.ToolCost(ToolId.GlassCutter));
            Assert.AreEqual(2200, PlanRules.ToolCost(ToolId.Drill));
            Assert.AreEqual(1500 + 400 + 600, PlanRules.Cost(PlanWith(Front, Alley, ToolId.LockPick, ToolId.GlassCutter), intel));
            Assert.AreEqual(300, PlanRules.Cost(PlanWith(Front, Street, ToolId.Crowbar), intel));
        }

        [TestCase("price 0", 0)]
        [TestCase("price 800", 800)]
        [TestCase("price 1,500", 1500)]
        [TestCase("hidden from the street, price: €2,250", 2250)]
        [TestCase("Price 1500, two minutes to the ring road", 1500)]
        public void Getaway_Price_Parses(string facts, int expected)
        {
            Assert.IsTrue(PlanRules.TryGetawayCost(Record("g", IntelKind.Getaway, "g", Vector3.zero, facts), out int cost));
            Assert.AreEqual(expected, cost);
        }

        [TestCase(null)]
        [TestCase("")]
        [TestCase("1,500")]
        [TestCase("price unknown")]
        public void Getaway_Without_A_Readable_Price_Is_Refused(string facts)
        {
            IntelRecord record = Record("Getaway/Odd", IntelKind.Getaway, "Odd", Vector3.zero, facts);
            Assert.IsFalse(PlanRules.TryGetawayCost(record, out _));
            Intel intel = MakeIntel();
            intel.Learn(record);
            Assert.AreEqual("The price of Odd is not known.", Problem(PlanWith(Front, "Getaway/Odd"), intel));
        }

        // ---- the model ----

        [UnityTest]
        public IEnumerator The_Model_Works_From_Records_Alone_With_No_Level_Loaded()
        {
            yield return TestWorld.Empty();
            Session.Begin(LevelPhase.Planning);
            Assert.AreEqual(0, RoomVolume.All.Count, "a level is still loaded");
            Assert.IsNull(Object.FindAnyObjectByType<IntelSubject>(FindObjectsInactive.Include));

            Intel intel = MakeIntel();
            PlanBoardModel model = Model(intel);
            CollectionAssert.AreEquivalent(new[] { "Room/Storage", Fuse }, Ids(model.On(BoardStorey.Basement)));
            CollectionAssert.AreEquivalent(new[] { "Room/Roof", Roof }, Ids(model.On(BoardStorey.Roof)));
            CollectionAssert.AreEquivalent(new[]
            {
                Showroom, "Room/Office", Front, "Door/Office", Camera, Guard, "Loot/Tray", Safe, Street, Alley,
            }, Ids(model.On(BoardStorey.Ground)));
            Assert.AreEqual(intel.Count, model.On(BoardStorey.Basement).Count + model.On(BoardStorey.Ground).Count + model.On(BoardStorey.Roof).Count);
        }

        [Test]
        public void Nothing_Known_Means_An_Empty_Board()
        {
            PlanBoardModel model = Model(new Intel());
            foreach (BoardStorey storey in new[] { BoardStorey.Basement, BoardStorey.Ground, BoardStorey.Roof })
                Assert.AreEqual(0, model.On(storey).Count);
            Assert.IsNull(model.HitTest(model.BoardRect.center));
            Assert.IsFalse(model.Valid(out _));
        }

        [Test]
        public void The_Board_Extent_Comes_From_Known_Records_Only()
        {
            var intel = new Intel();
            intel.Learn(Record("Room/Office", IntelKind.Room, "Office", Vector3.zero, null,
                new[] { new Vector3(0f, -0.05f, 9.5f), new Vector3(3.5f, 2.9f, 12f) }));
            Rect small = Model(intel).WorldRect;
            intel.Learn(Record(Street, IntelKind.Getaway, "Street", new Vector3(13.5f, 0f, -4.5f), "price 0"));
            PlanBoardModel model = Model(intel);
            Assert.Greater(model.WorldRect.width, small.width);
            Assert.LessOrEqual(model.WorldRect.xMin, 0f - PlanBoardModel.Margin + 1e-3f);
            Assert.GreaterOrEqual(model.WorldRect.xMax, 13.5f + PlanBoardModel.Margin - 1e-3f);
        }

        [Test]
        public void World_To_Board_Round_Trips_And_Keeps_Plan_Orientation()
        {
            Intel intel = MakeIntel();
            PlanBoardModel model = Model(intel);
            foreach (IntelRecord record in intel.Records)
            {
                Vector2 p = model.WorldToBoard(record.position);
                Assert.IsTrue(model.BoardRect.Contains(p), record.id + " is drawn off the board at " + p);
                BoardStorey storey = PlanBoardModel.StoreyOf(record);
                Vector3 back = model.BoardToWorld(p, storey);
                Assert.AreEqual(record.position.x, back.x, 1e-3f, record.id);
                Assert.AreEqual(record.position.z, back.z, 1e-3f, record.id);
                Assert.AreEqual(PlanBoardModel.FloorHeight(storey), back.y, 1e-5f);
            }

            Vector2 origin = model.WorldToBoard(Vector3.zero);
            Vector2 east = model.WorldToBoard(Vector3.right);
            Vector2 north = model.WorldToBoard(Vector3.forward);
            Assert.AreEqual(model.PixelsPerMetre, east.x - origin.x, 1e-3f, "+x runs right");
            Assert.AreEqual(model.PixelsPerMetre, origin.y - north.y, 1e-3f, "+z runs up the board, at the same scale");
            Assert.AreEqual(0f, east.y - origin.y, 1e-4f);
        }

        [Test]
        public void Zoom_Keeps_The_Point_Under_The_Pointer_And_Still_Round_Trips()
        {
            Intel intel = MakeIntel();
            PlanBoardModel model = Model(intel);
            float fit = model.PixelsPerMetre;
            Vector3 safe = intel.Get(Safe).position;
            Vector2 at = model.WorldToBoard(safe);

            model.ZoomAt(at, 2f);
            Assert.AreEqual(2f, model.Zoom, 1e-4f);
            Assert.AreEqual(fit * 2f, model.PixelsPerMetre, 1e-3f);
            Vector2 after = model.WorldToBoard(safe);
            Assert.AreEqual(at.x, after.x, 1e-2f, "the safe stays under the pointer");
            Assert.AreEqual(at.y, after.y, 1e-2f);
            Assert.AreEqual(Safe, model.HitTest(after)?.id);

            Vector3 back = model.BoardToWorld(model.WorldToBoard(new Vector3(3f, 0f, 4f)), BoardStorey.Ground);
            Assert.AreEqual(3f, back.x, 1e-3f);
            Assert.AreEqual(4f, back.z, 1e-3f);

            model.PanBy(new Vector2(40f, 0f));
            Assert.AreEqual(after.x + 40f, model.WorldToBoard(safe).x, 1e-2f, "a drag moves the plan with the pointer");

            model.ZoomAt(at, 100f);
            Assert.AreEqual(PlanBoardModel.MaxZoom, model.Zoom, 1e-4f);
            model.ZoomAt(at, 0.001f);
            Assert.AreEqual(1f, model.Zoom, 1e-4f, "never smaller than everything known");
            model.FitAll();
            foreach (IntelRecord record in intel.Records) Assert.IsTrue(model.BoardRect.Contains(model.WorldToBoard(record.position)), record.id);
        }

        [Test]
        public void Hit_Testing_Finds_Markers_Routes_And_Rooms_On_The_Current_Tab()
        {
            Intel intel = MakeIntel();
            PlanBoardModel model = Model(intel);
            model.Tab = BoardStorey.Ground;

            Vector2 safe = model.WorldToBoard(intel.Get(Safe).position);
            Assert.AreEqual(Safe, model.HitTest(safe)?.id);
            Assert.AreEqual(Safe, model.HitTest(safe + new Vector2(PlanBoardModel.MarkerRadius - 1f, 0f))?.id);
            Assert.AreNotEqual(Safe, model.HitTest(safe + new Vector2(PlanBoardModel.MarkerRadius + 2f, 0f))?.id);

            IntelRecord guard = intel.Get(Guard);
            Vector2 alongRoute = Vector2.Lerp(model.WorldToBoard(guard.path[1]), model.WorldToBoard(guard.path[2]), 0.5f);
            Assert.AreEqual(Guard, model.HitTest(alongRoute)?.id, "the guard is hit anywhere along his route");

            Vector2 inShowroom = model.WorldToBoard(new Vector3(2f, 0f, 2f));
            Assert.AreEqual(Showroom, model.HitTest(inShowroom)?.id, "a point inside an outline hits the room");
            Assert.AreEqual(Showroom, model.Click(inShowroom)?.id);
            Assert.AreEqual(Showroom, model.SelectedId);
            Assert.IsNull(model.Click(model.WorldToBoard(new Vector3(-1f, 0f, 15f))), "empty board selects nothing");
            Assert.IsNull(model.SelectedId);

            Vector2 fuse = model.WorldToBoard(intel.Get(Fuse).position);
            Assert.AreNotEqual(Fuse, model.HitTest(fuse)?.id, "a basement marker is not hit on the ground tab");
            model.Tab = BoardStorey.Basement;
            Assert.AreEqual(Fuse, model.HitTest(fuse)?.id);
        }

        [Test]
        public void Choices_Accept_Only_Known_Records_Of_The_Right_Kind()
        {
            PlanBoardModel model = Model(MakeIntel());
            Assert.IsFalse(model.ChooseEntry("Entry/Back Door"));
            Assert.IsFalse(model.ChooseEntry(Street));
            Assert.IsNull(model.Draft.entryId);
            Assert.IsTrue(model.ChooseEntry(Roof));
            Assert.IsFalse(model.ChooseGetaway(Front));
            Assert.IsTrue(model.ChooseGetaway(Alley));
            Assert.AreEqual(Roof, model.Draft.entryId);
            Assert.AreEqual(Alley, model.Draft.getawayId);
        }

        [Test]
        public void The_Loadout_Toggle_Refuses_A_Tool_That_Does_Not_Fit()
        {
            PlanBoardModel model = Model(MakeIntel());
            Assert.IsTrue(model.ToggleTool(ToolId.Drill));
            Assert.IsTrue(model.ToggleTool(ToolId.LockPick));
            Assert.AreEqual(4, model.SlotsUsed);
            Assert.IsFalse(model.Fits(ToolId.GlassCutter));
            Assert.IsFalse(model.ToggleTool(ToolId.GlassCutter));
            CollectionAssert.AreEqual(new[] { ToolId.Drill, ToolId.LockPick }, model.Draft.loadout);
            Assert.IsTrue(model.ToggleTool(ToolId.LockPick), "toggling a picked tool takes it out");
            CollectionAssert.AreEqual(new[] { ToolId.Drill }, model.Draft.loadout);
        }

        [Test]
        public void Running_Cost_And_What_Is_Left()
        {
            PlanBoardModel model = Model(MakeIntel());
            Assert.AreEqual(0, model.Cost);
            model.ChooseGetaway(Alley);
            model.ToggleTool(ToolId.Drill);
            Assert.AreEqual(3700, model.Cost);
            Assert.AreEqual(300, model.Left);
            model.ToggleTool(ToolId.LockPick);
            Assert.AreEqual(-100, model.Left);
            model.ChooseEntry(Front);
            Assert.AreEqual(new List<string> { "The plan costs €4,100: €100 over the €4,000 budget." }, model.Problems);
        }

        [Test]
        public void The_Route_Is_Drawn_In_World_Space_On_The_Tab_Floor()
        {
            PlanBoardModel model = Model(MakeIntel());
            model.Tab = BoardStorey.Roof;
            Vector3 roofPoint = model.AddRoutePoint(model.WorldToBoard(new Vector3(4f, 0f, 8f)));
            Assert.AreEqual(new Vector3(4f, 3.2f, 8f).x, roofPoint.x, 1e-3f);
            Assert.AreEqual(3.2f, roofPoint.y, 1e-5f);
            Assert.AreEqual(8f, roofPoint.z, 1e-3f);
            model.Tab = BoardStorey.Ground;
            model.AddRoutePoint(model.WorldToBoard(new Vector3(2f, 0f, 2f)));
            Assert.AreEqual(2, model.Draft.route.Count);
            Assert.AreEqual(0f, model.Draft.route[1].y, 1e-5f);
            Assert.IsTrue(model.RemoveLastRoutePoint());
            Assert.AreEqual(1, model.Draft.route.Count);
            Assert.AreEqual(roofPoint, model.Draft.route[0]);
            model.ClearRoute();
            Assert.AreEqual(0, model.Draft.route.Count);
            Assert.IsFalse(model.RemoveLastRoutePoint());
        }

        [Test]
        public void Start_Stores_The_Plan_And_Requests_The_Night()
        {
            Intel intel = MakeIntel();
            PlanBoardModel model = Model(intel);
            model.ChooseEntry(Front);
            model.ChooseGetaway(Alley);
            model.ToggleTool(ToolId.LockPick);
            model.AddRoutePoint(new Vector3(5f, 0f, -1f));

            Assert.IsTrue(model.Start());
            CollectionAssert.AreEqual(new[] { LevelPhase.Night }, requested);
            Assert.IsNotNull(Session.Plan);
            Assert.AreNotSame(model.Draft, Session.Plan, "the stored plan is a copy, not the draft being edited");
            Assert.AreEqual(Front, Session.Plan.entryId);
            Assert.AreEqual(Alley, Session.Plan.getawayId);
            CollectionAssert.AreEqual(new[] { ToolId.LockPick }, Session.Plan.loadout);
            CollectionAssert.AreEqual(new[] { new Vector3(5f, 0f, -1f) }, Session.Plan.route);
        }

        [Test]
        public void An_Invalid_Plan_Cannot_Be_Started_Through_The_Model()
        {
            PlanBoardModel model = Model(MakeIntel());
            Assert.IsFalse(model.Start(), "no entry, no getaway");
            model.ChooseEntry(Front);
            model.ChooseGetaway(Alley);
            model.ToggleTool(ToolId.Drill);
            model.ToggleTool(ToolId.LockPick);
            Assert.AreEqual(4100, model.Cost);
            Assert.IsFalse(model.Start(), "over budget");
            Assert.IsEmpty(requested);
            Assert.IsNull(Session.Plan);
        }

        [Test]
        public void Scout_Again_Requests_The_Day_And_Keeps_The_Draft()
        {
            Intel intel = MakeIntel();
            PlanBoardModel model = Model(intel);
            model.ChooseEntry(Roof);
            model.ToggleTool(ToolId.GlassCutter);
            model.AddRoutePoint(new Vector3(1f, 3.2f, 1f));
            model.ScoutAgain();
            CollectionAssert.AreEqual(new[] { LevelPhase.Day }, requested);
            Assert.IsNull(Session.Plan, "scouting stores nothing for the night");

            PlanBoardModel reopened = Model(intel);
            Assert.AreEqual(Roof, reopened.Draft.entryId);
            CollectionAssert.AreEqual(new[] { ToolId.GlassCutter }, reopened.Draft.loadout);
            CollectionAssert.AreEqual(new[] { new Vector3(1f, 3.2f, 1f) }, reopened.Draft.route);
        }

        [Test]
        public void Reopening_After_A_Night_Shows_The_Previous_Plan()
        {
            Intel intel = MakeIntel();
            PlanBoardModel model = Model(intel);
            model.ChooseEntry(Front);
            model.ChooseGetaway(Street);
            model.ToggleTool(ToolId.Crowbar);
            Assert.IsTrue(model.Start());
            Assert.AreEqual(Front, Model(intel).Draft.entryId);

            // Only the stored plan survives (a board that never ran in this process): it is shown for editing.
            Plan stored = Session.Plan;
            Session.Begin(LevelPhase.Planning);
            Session.Intel = intel = MakeIntel();
            Session.Plan = stored;
            PlanBoardModel fresh = Model(intel);
            Assert.AreEqual(Street, fresh.Draft.getawayId);
            CollectionAssert.AreEqual(new[] { ToolId.Crowbar }, fresh.Draft.loadout);
            Assert.AreNotSame(stored, fresh.Draft);
        }

        [Test]
        public void A_New_Run_Starts_With_An_Empty_Draft()
        {
            Intel intel = MakeIntel();
            Model(intel).ChooseEntry(Front);
            Assert.AreEqual(Front, Model(intel).Draft.entryId);
            Session.Begin(LevelPhase.Planning);
            PlanBoardModel next = Model(MakeIntel());
            Assert.IsNull(next.Draft.entryId);
            Assert.IsEmpty(next.Draft.loadout);
        }

        // ---- the board in the level ----

        [UnityTest]
        public IEnumerator The_Board_Opens_In_The_Planning_Phase_And_Starts_The_Night()
        {
            Session.Begin(LevelPhase.Planning);
            Intel intel = MakeIntel();
            Session.Intel = intel;
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;

            var board = GameObject.Find("Player").GetComponent<PlanBoard>();
            var player = board.GetComponent<FirstPersonController>();
            Assert.IsTrue(board.IsOpen);
            Assert.IsTrue(player.Frozen, "the player does not walk around behind the board");
            Assert.IsFalse(board.GetComponent<LoadoutScreen>().enabled, "the loadout picker is part of the board in this phase");
            Assert.AreSame(intel, board.Model.Intel);

            board.Model.Load = phase => requested.Add(phase);
            board.Model.ChooseEntry(Front);
            board.Model.ChooseGetaway(Street);
            Assert.IsTrue(board.Model.Start());
            CollectionAssert.AreEqual(new[] { LevelPhase.Night }, requested);
            Assert.AreEqual(Front, Session.Plan.entryId);
        }

        [UnityTest]
        public IEnumerator The_Board_Stays_Closed_In_The_Day_And_The_Night([Values(LevelPhase.Day, LevelPhase.Night)] LevelPhase phase)
        {
            Session.Begin(phase);
            Session.Intel = MakeIntel();
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;

            var board = GameObject.Find("Player").GetComponent<PlanBoard>();
            Assert.IsFalse(board.IsOpen);
            Assert.IsFalse(board.enabled);
            Assert.IsNull(board.Model);
        }

        static List<string> Ids(IEnumerable<IntelRecord> records)
        {
            var ids = new List<string>();
            foreach (IntelRecord record in records) ids.Add(record.id);
            return ids;
        }
    }
}
