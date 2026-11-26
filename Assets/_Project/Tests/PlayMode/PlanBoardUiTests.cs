using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using UnityEngine.UIElements;
using static DryRun.Tests.UiKit;

namespace DryRun.Tests
{
    // M6.08: the plan board played through its UI only (UI_STYLE_GUIDE 6.4, TDD 8e.6): buttons by name, the map by
    // pointer presses, drags and the wheel at reference pixels.
    public sealed class PlanBoardUiTests
    {
        const string BackDoor = "Level/Doors/Back Door";
        const string FrontDoor = "Level/Doors/Front Door";
        const string AlleySpot = "Level/Getaway Spots/Alley";
        const string StreetSpot = "Level/Getaway Spots/Street";
        const string Van = "Level/Heist/Getaway Van";

        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        static IntelSubject Subject(string path)
        {
            GameObject found = GameObject.Find(path);
            Assert.IsNotNull(found, path);
            IntelSubject subject = found.GetComponentInChildren<IntelSubject>(true);
            Assert.IsNotNull(subject, path + " has no IntelSubject");
            return subject;
        }

        static PlanBoard Board() => GameObject.Find("Player") != null ? ThePlayer().GetComponent<PlanBoard>() : null;

        static IEnumerator OpenBoard(Intel intel, System.Action<Bot, PlanBoard> got)
        {
            Session.Begin(LevelPhase.Planning);
            Session.Intel = intel;
            yield return Load(LevelPhase.Planning);
            PlanBoard board = Board();
            Assert.IsTrue(board.IsOpen, "Control: the board opens in the Planning phase");
            var bot = new Bot(board.GetComponent<FirstPersonController>(), drivesUi: true);
            for (int i = 0; i < 5; i++) yield return null;
            got(bot, board);
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }

        // The LoopTests plan, chosen by clicks: back door, the alley bay, a lock pick; Start loads that night.
        [UnityTest]
        public IEnumerator Plan_Chosen_Through_The_Ui_Starts_The_Night_With_That_Plan()
        {
            Session.Begin(LevelPhase.Day);
            yield return Load(LevelPhase.Day);
            string back = Subject(BackDoor).id, front = Subject(FrontDoor).id, alley = Subject(AlleySpot).id, street = Subject(StreetSpot).id;
            foreach (string path in new[] { BackDoor, FrontDoor, AlleySpot, StreetSpot }) Session.Intel.Learn(Subject(path).Describe(true));
            Session.Load(LevelPhase.Planning);
            yield return WaitUntil(() => Session.Phase == LevelPhase.Planning && Board() != null && Board().IsOpen, 5f, "the plan board");
            PlanBoard board = Board();
            var bot = new Bot(board.GetComponent<FirstPersonController>(), drivesUi: true);
            for (int i = 0; i < 5; i++) yield return null;
            PlanBoardModel model = board.Model;

            yield return bot.Click("plan-entry:" + back);
            Assert.AreEqual(back, model.Draft.entryId, "plan-entry:<back door> chooses the back door");
            yield return bot.Click("plan-getaway:" + alley);
            Assert.AreEqual(alley, model.Draft.getawayId);
            Assert.IsTrue(Find(board.Root, "plan-entry:" + back).ClassListContains("is-selected"));
            Assert.IsFalse(Find(board.Root, "plan-entry:" + front).ClassListContains("is-selected"));

            yield return bot.Click("plan-tool-LockPick");
            Assert.IsTrue(model.Has(ToolId.LockPick));
            yield return bot.Click("plan-tool-LockPick");
            Assert.IsFalse(model.Has(ToolId.LockPick), "A second click takes the pick out again");
            yield return bot.Click("plan-tool-LockPick");
            Assert.IsTrue(model.Has(ToolId.LockPick));
            Assert.AreEqual(1900, model.Cost, "Lock pick 400 plus the alley bay 1,500");

            yield return bot.Click("plan-start");
            yield return WaitUntil(() => Session.Phase == LevelPhase.Night && HeistState.Instance != null
                && HeistState.Instance.Current == HeistState.Phase.Stealth && GameObject.Find("Level/Security/Guard") != null, 5f, "the night");
            yield return null;
            yield return null;
            bot = new Bot(ThePlayer());
            yield return null;

            EntryPoint entry = GameObject.Find(BackDoor).GetComponent<EntryPoint>();
            Assert.Less(Flat(entry.spawn, bot.Player.transform.position), 0.3f, "The run starts at the planned entry");
            Assert.AreEqual(1, Inventory.Of(bot.Player).Loadout.Count);
            Assert.AreEqual(ToolId.LockPick, Inventory.Of(bot.Player).Equipped.id);
            Assert.IsFalse(bot.Player.GetComponent<LoadoutScreen>().IsOpen, "The plan replaces the loadout screen");
            GetawaySpot spot = GameObject.Find(AlleySpot).GetComponent<GetawaySpot>();
            Assert.Less(Flat(spot.vanPosition, GameObject.Find(Van).GetComponent<Collider>().bounds.center), 0.1f, "The van waits on the alley bay");
        }

        [UnityTest]
        public IEnumerator Start_Is_Disabled_With_Problems_Listed_While_The_Plan_Is_Invalid()
        {
            Bot bot = null;
            PlanBoard board = null;
            yield return OpenBoard(MakeIntel(withGetaways: false), (b, p) => { bot = b; board = p; });
            yield return bot.Click("plan-entry:" + Front);
            Assert.IsFalse(board.Model.Valid(out _), "Control: no getaway, no plan");

            VisualElement start = Find(board.Root, "plan-start");
            Assert.IsFalse(start.enabledSelf, "Start is disabled on an invalid plan");
            VisualElement problems = Find(board.Root, "plan-problems");
            Assert.IsTrue(Displayed(problems), "The problems are listed");
            Assert.AreEqual(board.Model.Problems.Count, problems.Query(className: "dr-problem").ToList().Count);

            yield return bot.TryClick("plan-start");
            Assert.AreEqual("disabled", UiInput.LastRefusal);
            Assert.AreEqual(LevelPhase.Planning, Session.Phase);
            Assert.IsNull(Session.Plan, "Nothing is stored");
            yield return null;
            Assert.IsTrue(board.IsOpen);
        }

        [UnityTest]
        public IEnumerator Map_Selects_Zooms_About_The_Pointer_And_Pans()
        {
            Bot bot = null;
            PlanBoard board = null;
            yield return OpenBoard(MakeIntel(), (b, p) => { bot = b; board = p; });
            PlanBoardModel model = board.Model;
            PlanMap map = board.Map;
            IntelRecord camera = model.Intel.Get(CameraId);
            Assert.AreEqual(BoardStorey.Ground, model.Tab);

            // Select: a left press on the camera marker.
            Vector2 at = map.PanelPoint(camera.position);
            VisualElement marker = Find(board.Root, "plan-marker:" + CameraId);
            // Layout snaps to physical pixels: at the batch editor's 640 x 480 one is 2.25 reference pixels.
            float pixel = 1080f / Screen.height;
            Assert.Less(Vector2.Distance(marker.worldBound.center, at), pixel + 0.01f, "Control: the marker sits where the camera is drawn");
            yield return bot.ClickAt(at);
            Assert.AreEqual(CameraId, model.SelectedId, "A click on the camera marker selects it");
            Assert.AreEqual("Camera Showroom", ((Label)Find(board.Root, "plan-selected-title")).text);

            // Zoom about the pointer: the world point under it stays put.
            Rect bounds = map.worldBound;
            Vector2 pointer = bounds.center + new Vector2(bounds.width * 0.18f, -bounds.height * 0.12f);
            Vector2 local = map.WorldToLocal(pointer);
            Vector3 held = model.BoardToWorld(local, model.Tab);
            float zoom = model.Zoom;
            yield return bot.Scroll(pointer, 1f);
            Assert.AreEqual(zoom * 1.25f, model.Zoom, 1e-4f, "One notch zooms in by a quarter");
            Assert.Less(Vector2.Distance(model.WorldToBoard(held), local), 1f, "The point under the pointer moves less than 1 px");

            // Pan: a right drag moves the plan with the pointer.
            Vector2 before = model.WorldToBoard(held);
            yield return bot.Drag(pointer, new Vector2(-60f, 40f), 2);
            Vector2 moved = model.WorldToBoard(held) - before;
            Assert.Less(Vector2.Distance(moved, new Vector2(-60f, 40f)), 1f, "A right drag pans the plan by the drag: " + moved);
            Assert.AreEqual(CameraId, model.SelectedId, "A drag does not change the selection");
        }

        [UnityTest]
        public IEnumerator Route_Tool_Adds_Points_And_A_Right_Click_Removes_The_Last()
        {
            Bot bot = null;
            PlanBoard board = null;
            yield return OpenBoard(MakeIntel(), (b, p) => { bot = b; board = p; });
            PlanBoardModel model = board.Model;
            model.ClearRoute();
            yield return bot.Click("plan-route-draw");
            Assert.IsTrue(board.Drawing, "plan-route-draw turns the route tool on");

            Rect bounds = board.Map.worldBound;
            var points = new[]
            {
                bounds.center + new Vector2(-120f, 60f), bounds.center + new Vector2(-20f, 20f), bounds.center + new Vector2(90f, -50f),
            };
            foreach (Vector2 point in points) yield return bot.ClickAt(point);
            Assert.AreEqual(3, model.Draft.route.Count, "Three presses, three points");
            Vector3 last = model.Draft.route[2];
            Assert.Less(Vector2.Distance(board.Map.PanelPoint(last), points[2]), 1f, "The point lands where it was pressed");
            Assert.AreEqual(model.SelectedId, null, "Drawing does not select");

            yield return bot.ClickAt(points[2], 2);
            Assert.AreEqual(2, model.Draft.route.Count, "A right click without a drag removes the last point");

            yield return bot.Click("plan-route-undo");
            Assert.AreEqual(1, model.Draft.route.Count);
            yield return bot.Click("plan-route-draw");
            Assert.IsFalse(board.Drawing);
            yield return bot.ClickAt(points[0]);
            Assert.AreEqual(1, model.Draft.route.Count, "With the tool off a press selects instead");
        }

        // Tabs and view controls by name; the guidance focus rings its record.
        [UnityTest]
        public IEnumerator Tabs_View_Controls_And_The_Guidance_Focus()
        {
            Bot bot = null;
            PlanBoard board = null;
            yield return OpenBoard(MakeIntel(), (b, p) => { bot = b; board = p; });
            PlanBoardModel model = board.Model;
            yield return bot.Click("plan-tab-Basement");
            Assert.AreEqual(BoardStorey.Basement, model.Tab);
            yield return bot.Click("plan-tab-Ground");
            yield return bot.Click("plan-zoom-in");
            Assert.AreEqual(1.25f, model.Zoom, 1e-4f);
            yield return bot.Click("plan-fit");
            Assert.AreEqual(1f, model.Zoom, 1e-4f);

            try
            {
                GuidanceFocus.BoardIntelId = CameraId;
                yield return null;
                yield return null;
                Assert.IsTrue(board.Map.FocusShown, "The guidance focus rings its record");
                GuidanceFocus.BoardIntelId = "Loot/Tray";   // on the ground floor too, but another record
                yield return null;
                Assert.IsTrue(board.Map.FocusShown);
                GuidanceFocus.Clear();
                yield return null;
                Assert.IsFalse(board.Map.FocusShown);
            }
            finally
            {
                GuidanceFocus.Clear();
            }
        }
    }
}