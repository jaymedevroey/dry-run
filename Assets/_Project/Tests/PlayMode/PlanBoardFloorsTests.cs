using System.Collections;
using System.Collections.Generic;
using System.IO;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using UnityEngine.UIElements;
using static DryRun.Tests.UiKit;

namespace DryRun.Tests
{
    // A small building on three or four storeys, built for the plan board: room volumes on every floor, a stair link
    // between each pair of storeys, an outside stair from the yard to the first floor, a basement window link from the
    // street, a locked door and a camera on every storey, a night guard who goes upstairs, a front door and a getaway.
    // The stairs, the outside stair, the window and the doors are real objects with an IntelSubject, described through
    // IntelSubject.Describe; cameras, the guard, the front door and the getaway are hand-made records (the board reads
    // records only).
    public sealed class FloorsWorld
    {
        public const float Basement = -2.6f, Ground = 0f, First = 3.2f, Second = 6.4f;
        public const string Window = "Level/Links/Basement Window", FireEscape = "Level/Links/Fire Escape";
        public const string GuardId = "Guard/Night", FrontId = "Entry/Front Door", StreetId = "Getaway/Street";

        public readonly GameObject Root;
        public readonly List<RoomVolume> Volumes = new List<RoomVolume>();
        public readonly Intel Intel = new Intel();
        public readonly float[] Floors;
        public readonly Dictionary<string, float> Expected = new Dictionary<string, float>();   // record id: floor of its sheet

        public static string Stairs(float from, float to) => $"Level/Links/Stairs {Name(from)} to {Name(to)}";
        public static string CameraId(float floor) => "Camera/" + Name(floor);
        public static string DoorId(float floor) => "Level/Doors/Door " + Name(floor);

        public static string Name(float floor) =>
            Mathf.Approximately(floor, Basement) ? "Basement" : Mathf.Approximately(floor, Ground) ? "Ground" : Mathf.Approximately(floor, First) ? "First" : "Second";

        public FloorsWorld(bool secondFloor = false)
        {
            Floors = secondFloor ? new[] { Basement, Ground, First, Second } : new[] { Basement, Ground, First };
            Root = new GameObject("Level");

            foreach (float floor in Floors)
            {
                float clear = floor < 0f ? 2.35f : 2.95f;
                Room(Name(floor) + " Hall", floor, 0f, 0f, 6f, 10f, clear);
                Room(floor < 0f ? "Basement Stairs" : Name(floor) + " Stairwell", floor, 6f, 0f, 9f, 5f, clear);
                Room(Name(floor) + " Back Room", floor, 6f, 5f, 12f, 10f, clear);
                Expect(CameraId(floor), floor);
                Intel.Learn(new IntelRecord
                {
                    id = CameraId(floor), kind = IntelKind.Camera, label = "Camera " + Name(floor), position = new Vector3(2f, floor + 2.2f, 9f),
                    path = new[] { new Vector3(1f, floor, 4f), new Vector3(5f, floor, 4f) },
                });
                GameObject door = Thing(DoorId(floor), new Vector3(6f, floor, 7.5f));
                Lock padlock = door.AddComponent<Lock>();
                padlock.tier = 2;
                padlock.keyLevel = 1;
                Subject(door, IntelKind.Door, "Door " + Name(floor), floor);
            }

            // Outside, at ground level: as tall as the old level's outside areas.
            Room("Street", Ground, -6f, -6f, 18f, 0f, 9f);
            Room("Yard", Ground, 12f, 0f, 18f, 10f, 9f);

            for (int i = 0; i + 1 < Floors.Length; i++)
                Link(Stairs(Floors[i], Floors[i + 1]), IntelKind.Door, "Stairs", new Vector3(7.5f, Floors[i], 1f), new Vector3(7.5f, Floors[i + 1], 4f), Floors[i]);
            Link(FireEscape, IntelKind.Entry, "Fire Escape", new Vector3(15f, Ground, 1f), new Vector3(15f, First, 6f), Ground);
            GameObject pane = Link(Window, IntelKind.Entry, "Basement Window", new Vector3(10f, Ground, -0.5f), new Vector3(10f, Basement, 0.8f), Basement);
            pane.transform.position = new Vector3(10f, -1f, 0.1f);
            Lock glass = pane.AddComponent<Lock>();
            glass.glazing = true;

            Hand(new IntelRecord
            {
                id = GuardId, kind = IntelKind.Guard, label = "Night guard", position = new Vector3(3f, Ground, 3f),
                path = new[] { new Vector3(3f, Ground, 3f), new Vector3(7f, Ground, 2f), new Vector3(7f, First, 3.5f), new Vector3(3f, First, 3f) },
            }, Ground);
            Hand(new IntelRecord { id = FrontId, kind = IntelKind.Entry, label = "Front Door", position = new Vector3(3f, Ground, -0.1f), facts = "tier 2" }, Ground);
            Hand(new IntelRecord { id = StreetId, kind = IntelKind.Getaway, label = "Street", position = new Vector3(3f, Ground, -4f), facts = "price 0" }, Ground);

            foreach (IntelSubject subject in Root.GetComponentsInChildren<IntelSubject>(true)) Intel.Learn(subject.Describe(true));
        }

        public StoreyLayout Layout() => StoreyLayout.FromRooms(Volumes);

        public void Destroy() => Object.Destroy(Root);

        void Expect(string id, float floor) => Expected[id] = floor;

        void Hand(IntelRecord record, float floor)
        {
            Intel.Learn(record);
            Expect(record.id, floor);
        }

        void Room(string name, float floor, float x0, float z0, float x1, float z1, float clear)
        {
            var go = new GameObject(name);
            go.transform.SetParent(Root.transform, false);
            go.SetActive(false);
            RoomVolume volume = go.AddComponent<RoomVolume>();
            volume.roomName = name;
            var min = new Vector3(x0, floor - 0.05f, z0);
            var max = new Vector3(x1, floor + clear, z1);
            volume.bounds = new Bounds((min + max) * 0.5f, max - min);
            volume.anchor = new Vector3((x0 + x1) * 0.5f, floor, (z0 + z1) * 0.5f);
            Subject(go, IntelKind.Room, name, floor);
            go.SetActive(true);
            Volumes.Add(volume);
        }

        GameObject Thing(string path, Vector3 at)
        {
            var go = new GameObject(path.Substring(path.LastIndexOf('/') + 1));
            go.transform.SetParent(Root.transform, false);
            go.transform.position = at;
            go.name = path;   // the id; IntelSubject.id is set from it
            return go;
        }

        void Subject(GameObject go, IntelKind kind, string label, float floor)
        {
            IntelSubject subject = go.AddComponent<IntelSubject>();
            subject.id = kind == IntelKind.Room ? "Room/" + label : go.name;
            subject.kind = kind;
            subject.label = label;
            Expect(subject.id, floor);
        }

        GameObject Link(string path, IntelKind kind, string label, Vector3 start, Vector3 end, float floor)
        {
            GameObject go = Thing(path, start);
            TraversalLink link = go.AddComponent<TraversalLink>();
            link.waypoints = new[] { start, end };
            link.opens = new Door[0];
            Subject(go, kind, label, floor);
            return go;
        }
    }

    // M6-planboard-floors: a building with more than two storeys on the plan board. One sheet per storey of the level,
    // bottom up; every record on the sheet of its storey; links, the guard's stairs and the drawn route on both sheets
    // they join; switching by the tabs reaches every sheet; the old level splits exactly as before.
    public sealed class PlanBoardFloorsTests
    {
        FloorsWorld world;
        FirstPersonController player;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return TestWorld.Empty();
            Session.Begin(LevelPhase.Planning);
        }

        [TearDown]
        public void TearDown()
        {
            Time.captureFramerate = 0;
            world?.Destroy();
            world = null;
            if (player != null) Object.Destroy(player.gameObject);
            player = null;
        }

        static readonly BoardStorey[] ThreeSheets = { BoardStorey.Basement, BoardStorey.Ground, BoardStorey.First };

        static BoardStorey SheetAt(StoreyLayout layout, float floor) => layout.Of(floor);

        PlanBoardModel Model(StoreyLayout layout)
        {
            var model = new PlanBoardModel(world.Intel, layout) { Load = _ => { } };
            model.SetBoardRect(new Rect(16f, 96f, 1300f, 840f));
            return model;
        }

        // ---- the split ----

        [Test]
        public void Three_Storeys_Of_Rooms_Make_Three_Sheets_Bottom_Up()
        {
            world = new FloorsWorld();
            StoreyLayout layout = world.Layout();
            CollectionAssert.AreEqual(ThreeSheets, layout.Storeys, layout.Describe());
            Assert.AreEqual("Basement -2.60, Ground 0.00, First 3.20", layout.Describe());
            Assert.IsFalse(layout.Has(BoardStorey.Roof), "no room on a roof: no roof sheet");
            Assert.AreEqual(3.2f, layout.FloorOf(BoardStorey.First), 1e-5f);
        }

        [Test]
        public void Every_Record_Lands_On_The_Sheet_Of_Its_Storey()
        {
            world = new FloorsWorld();
            StoreyLayout layout = world.Layout();
            PlanBoardModel model = Model(layout);
            int placed = 0;
            foreach (IntelRecord record in world.Intel.Records)
            {
                Assert.IsTrue(world.Expected.TryGetValue(record.id, out float floor), "unexpected record " + record.id);
                BoardStorey want = SheetAt(layout, floor);
                Assert.AreEqual(want, model.SheetOf(record), record.id);
                CollectionAssert.Contains(model.On(want), record, record.id + " is listed on its sheet");
                placed++;
            }

            int listed = 0;
            foreach (BoardStorey storey in layout.Storeys) listed += model.On(storey).Count;
            Assert.AreEqual(world.Intel.Count, listed, "every record is on exactly one sheet");
            Assert.AreEqual(world.Intel.Count, placed);

            foreach (float floor in world.Floors)
            {
                BoardStorey sheet = SheetAt(layout, floor);
                IntelRecord door = world.Intel.Get(FloorsWorld.DoorId(floor));
                Assert.AreEqual("tier 2, card level 1", door.facts, "the lock facts are read on every storey");
                Assert.AreEqual(sheet, model.SheetOf(world.Intel.Get(FloorsWorld.CameraId(floor))), "the camera of the " + sheet.Name);
                model.Tab = sheet;
                Vector2 at = model.WorldToBoard(door.position);
                Assert.AreEqual(door.id, model.HitTest(at)?.id, "the door is hit on its own sheet, " + sheet.Name);
            }
        }

        [Test]
        public void Links_Between_Storeys_Show_On_Both_Sheets()
        {
            world = new FloorsWorld();
            StoreyLayout layout = world.Layout();
            PlanBoardModel model = Model(layout);

            var joins = new List<(string id, float a, float b)>
            {
                (FloorsWorld.Stairs(FloorsWorld.Basement, FloorsWorld.Ground), FloorsWorld.Basement, FloorsWorld.Ground),
                (FloorsWorld.Stairs(FloorsWorld.Ground, FloorsWorld.First), FloorsWorld.Ground, FloorsWorld.First),
                (FloorsWorld.FireEscape, FloorsWorld.Ground, FloorsWorld.First),
                (FloorsWorld.Window, FloorsWorld.Ground, FloorsWorld.Basement),
                (FloorsWorld.GuardId, FloorsWorld.Ground, FloorsWorld.First),
            };

            foreach ((string id, float a, float b) in joins)
            {
                IntelRecord record = world.Intel.Get(id);
                Assert.IsNotNull(record, id);
                foreach ((float here, float there) in new[] { (a, b), (b, a) })
                {
                    BoardStorey sheet = SheetAt(layout, here), other = SheetAt(layout, there);
                    LinkEnd end = model.LinksOn(sheet).Find(e => e.Id == id);
                    Assert.AreEqual(id, end.Id, $"{id} has an end on the {sheet.Name} sheet");
                    Assert.AreEqual(other, end.Other, $"{id} on the {sheet.Name} sheet leads to the {other.Name}");
                    Assert.AreEqual(layout.IsAbove(other, sheet), end.Up);
                    Assert.IsTrue(model.ShowsOn(record, sheet), $"{id} is drawn on the {sheet.Name} sheet");
                    Assert.AreEqual(sheet, model.SheetOf(end.Here.y), "the end is on the sheet it is listed for");

                    model.Tab = sheet;
                    Assert.AreEqual(id, model.HitTest(model.WorldToBoard(end.Here))?.id, $"{id} is picked at its end on the {sheet.Name} sheet");
                }
            }

            // The basement stairs do not reach the first floor; the first floor stair does not reach the basement.
            Assert.IsFalse(model.ShowsOn(world.Intel.Get(FloorsWorld.Stairs(FloorsWorld.Basement, FloorsWorld.Ground)), BoardStorey.First));
            Assert.IsFalse(model.ShowsOn(world.Intel.Get(FloorsWorld.Stairs(FloorsWorld.Ground, FloorsWorld.First)), BoardStorey.Basement));
        }

        [Test]
        public void A_Route_Across_Three_Storeys_Is_Drawn_On_All_Three()
        {
            world = new FloorsWorld();
            PlanBoardModel model = Model(world.Layout());
            model.ClearRoute();
            foreach (BoardStorey storey in ThreeSheets)
            {
                model.Tab = storey;
                model.AddRoutePoint(model.WorldToBoard(new Vector3(2f, 0f, 8f)));
                model.AddRoutePoint(model.WorldToBoard(new Vector3(7.5f, 0f, 2.5f)));
            }

            Assert.AreEqual(6, model.Draft.route.Count);
            foreach (BoardStorey storey in ThreeSheets)
            {
                List<int> points = model.RouteOn(storey);
                Assert.AreEqual(2, points.Count, storey.Name);
                foreach (int i in points) Assert.AreEqual(model.FloorOf(storey), model.Draft.route[i].y, 1e-5f, "a point is drawn at the floor of its sheet");
            }

            List<LinkEnd> ground = model.LinksOn(BoardStorey.Ground).FindAll(e => e.Id == PlanBoardModel.RouteId);
            Assert.AreEqual(2, ground.Count, "on the ground floor the route comes up from the basement and goes on up");
            Assert.IsTrue(ground.Exists(e => !e.Up && e.Other == BoardStorey.Basement));
            Assert.IsTrue(ground.Exists(e => e.Up && e.Other == BoardStorey.First));
            Assert.AreEqual(1, model.LinksOn(BoardStorey.Basement).FindAll(e => e.Id == PlanBoardModel.RouteId).Count);
            Assert.AreEqual(1, model.LinksOn(BoardStorey.First).FindAll(e => e.Id == PlanBoardModel.RouteId).Count);

            Assert.AreEqual(BoardStorey.First, model.StepTab(1));
            Assert.AreEqual(BoardStorey.First, model.StepTab(1), "the top sheet stays the top");
            Assert.AreEqual(BoardStorey.Ground, model.StepTab(-1));
            Assert.AreEqual(BoardStorey.Basement, model.StepTab(-1));
            Assert.AreEqual(BoardStorey.Basement, model.StepTab(-1));
        }

        // ---- the screen ----

        IEnumerator OpenBoard(System.Action<Bot, PlanBoard> got)
        {
            Session.Begin(LevelPhase.Planning);
            Session.Intel = world.Intel;
            player = PlayerFactory.Create(new Vector3(3f, 0.02f, -3f), 0f);
            yield return null;
            PlanBoard board = player.GetComponent<PlanBoard>();
            board.Open(world.Layout());
            var bot = new Bot(player, drivesUi: true);
            for (int i = 0; i < 5; i++) yield return null;
            Assert.IsTrue(board.IsOpen, "Control: the board is open");
            got(bot, board);
        }

        // On each sheet the markers of that storey, and only those, plus the far ends of what comes from another sheet.
        static void CheckSheet(PlanBoard board, FloorsWorld world, BoardStorey sheet)
        {
            PlanBoardModel model = board.Model;
            Assert.AreEqual(sheet, model.Tab);
            foreach (float floor in world.Floors)
            {
                bool here = model.Storeys.Of(floor) == sheet;
                VisualElement camera = board.Root.Q("plan-marker:" + FloorsWorld.CameraId(floor));
                VisualElement door = board.Root.Q("plan-marker:" + FloorsWorld.DoorId(floor));
                Assert.AreEqual(here, camera != null, $"camera of the {FloorsWorld.Name(floor)} on the {sheet.Name} sheet");
                Assert.AreEqual(here, door != null, $"door of the {FloorsWorld.Name(floor)} on the {sheet.Name} sheet");
            }

            List<LinkEnd> ends = model.LinksOn(sheet);
            Assert.Greater(ends.Count, 0, "something joins the " + sheet.Name + " to another storey");
            foreach (LinkEnd end in ends)
            {
                VisualElement tag = Find(board.Root, "plan-link:" + end.Key);
                Assert.IsTrue(Displayed(tag), "the tag of " + end.Key + " shows");
                Assert.AreEqual(PlanMap.LinkText(end), ((Label)tag).text);
                if (end.Record != null && model.SheetOf(end.Record) != sheet)
                    Assert.IsNotNull(board.Root.Q("plan-link-marker:" + end.Record.id), end.Record.id + " is marked at its end on the " + sheet.Name);
            }
        }

        [UnityTest]
        public IEnumerator The_Tabs_Reach_Every_Sheet_And_Each_Sheet_Shows_Its_Storey()
        {
            world = new FloorsWorld();
            Bot bot = null;
            PlanBoard board = null;
            yield return OpenBoard((b, p) => { bot = b; board = p; });

            VisualElement row = Find(board.Root, "plan-tabs");
            Assert.AreEqual(3, row.childCount, "one tab per storey");
            var names = new List<string>();
            foreach (VisualElement tab in row.Children()) names.Add(tab.name);
            CollectionAssert.AreEqual(new[] { "plan-tab-Basement", "plan-tab-Ground", "plan-tab-First" }, names, "bottom up, as the M3 board");

            foreach (BoardStorey sheet in new[] { BoardStorey.First, BoardStorey.Basement, BoardStorey.Ground })
            {
                yield return bot.Click("plan-tab-" + sheet.Name);
                yield return null;
                CheckSheet(board, world, sheet);
            }

            // A link's far end selects it from the other sheet.
            yield return bot.Click("plan-tab-First");
            IntelRecord stairs = world.Intel.Get(FloorsWorld.Stairs(FloorsWorld.Ground, FloorsWorld.First));
            Assert.IsTrue(board.Model.PointOn(stairs, BoardStorey.First, out Vector3 top));
            yield return bot.ClickAt(board.Map.PanelPoint(top));
            Assert.AreEqual(stairs.id, board.Model.SelectedId, "a click on the stair's top end on the first floor selects the stair");
        }

        [UnityTest]
        public IEnumerator A_Drawn_Route_Across_Three_Storeys_Shows_On_Every_Sheet()
        {
            world = new FloorsWorld();
            Bot bot = null;
            PlanBoard board = null;
            yield return OpenBoard((b, p) => { bot = b; board = p; });
            board.Model.ClearRoute();
            yield return bot.Click("plan-route-draw");
            Rect bounds = board.Map.worldBound;
            foreach (BoardStorey sheet in ThreeSheets)
            {
                yield return bot.Click("plan-tab-" + sheet.Name);
                yield return bot.ClickAt(bounds.center + new Vector2(-80f, 40f));
                yield return bot.ClickAt(bounds.center + new Vector2(60f, -30f));
            }

            yield return bot.Click("plan-route-draw");
            Assert.AreEqual(6, board.Model.Draft.route.Count, "six presses on three sheets");
            foreach (BoardStorey sheet in ThreeSheets)
            {
                yield return bot.Click("plan-tab-" + sheet.Name);
                yield return null;
                Assert.AreEqual(2, board.Model.RouteOn(sheet).Count, sheet.Name);
                List<LinkEnd> legs = board.Model.LinksOn(sheet).FindAll(e => e.Id == PlanBoardModel.RouteId);
                Assert.AreEqual(sheet == BoardStorey.Ground ? 2 : 1, legs.Count, sheet.Name);
                foreach (LinkEnd leg in legs) Assert.IsTrue(Displayed(Find(board.Root, "plan-link:" + leg.Key)), leg.Key);
            }
        }

        [UnityTest]
        public IEnumerator Four_Storeys_Make_Four_Sheets()
        {
            world = new FloorsWorld(secondFloor: true);
            StoreyLayout layout = world.Layout();
            CollectionAssert.AreEqual(new[] { BoardStorey.Basement, BoardStorey.Ground, BoardStorey.First, BoardStorey.Second }, layout.Storeys);
            Assert.AreEqual("Basement -2.60, Ground 0.00, First 3.20, Second 6.40", layout.Describe());

            Bot bot = null;
            PlanBoard board = null;
            yield return OpenBoard((b, p) => { bot = b; board = p; });
            Assert.AreEqual(4, Find(board.Root, "plan-tabs").childCount);
            foreach (BoardStorey sheet in layout.Storeys)
            {
                yield return bot.Click("plan-tab-" + sheet.Name);
                yield return null;
                CheckSheet(board, world, sheet);
            }

            IntelRecord top = world.Intel.Get(FloorsWorld.Stairs(FloorsWorld.First, FloorsWorld.Second));
            Assert.AreEqual(BoardStorey.First, board.Model.SheetOf(top));
            Assert.IsTrue(board.Model.ShowsOn(top, BoardStorey.Second));
            Assert.IsFalse(board.Model.ShowsOn(world.Intel.Get(FloorsWorld.FireEscape), BoardStorey.Second), "the outside stair stops at the first floor");
        }

        // ---- names and the old level ----

        [Test]
        public void Storeys_Are_Named_From_The_Ground_Floor()
        {
            StoreyLayout deep = StoreyLayout.FromFloors(new[] { 9.6f, -5.2f, 0f, 3.2f, -2.6f, 6.4f });
            var names = new List<string>();
            foreach (BoardStorey storey in deep.Storeys) names.Add(storey.Name);
            CollectionAssert.AreEqual(new[] { "Basement 2", "Basement", "Ground", "First", "Second", "Third" }, names);
            Assert.AreEqual(BoardStorey.Ground, deep.Of(0.4f));
            Assert.AreEqual(BoardStorey.Ground, deep.Of(3.04f), "a ceiling camera belongs to the storey under it");
            Assert.AreEqual(BoardStorey.First, deep.Of(3.06f), "within BelowFloor of a floor is that floor");
            Assert.AreEqual(new BoardStorey(-2), deep.Of(-9f));
            Assert.AreEqual("planboard_basement_2.png", PlanBoardCapture.SheetFile(new BoardStorey(-2)));
            Assert.AreEqual("Basement -2.60, Ground 0.00, Roof 3.20", StoreyLayout.Default.Describe());
        }

        // The M3 rule, as it stood before this package: below -0.3 m the basement, from 3.05 m the roof.
        static BoardStorey OldSheet(IntelRecord record)
        {
            float y = record.kind == IntelKind.Room && PlanBoardModel.IsRoomShape(record)
                ? Mathf.Min(record.path[0].y, record.path[1].y) + 0.1f
                : record.position.y;
            return y < -0.3f ? BoardStorey.Basement : y >= 3.05f ? BoardStorey.Roof : BoardStorey.Ground;
        }

        [UnityTest]
        public IEnumerator The_Old_Level_Has_The_Same_Sheets_And_Every_Record_On_The_Same_One()
        {
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;

            StoreyLayout level = StoreyLayout.FromLevel();
            Assert.IsNotNull(level, "the jeweller has room volumes");
            Assert.AreEqual(StoreyLayout.Default.Describe(), level.Describe(), "the old level is read as the M3 board's three sheets");

            int count = 0;
            var intel = new Intel();
            foreach (IntelSubject subject in Object.FindObjectsByType<IntelSubject>(FindObjectsInactive.Include))
            {
                IntelRecord record = subject.Describe(true);
                intel.Learn(record);
                BoardStorey old = OldSheet(record);
                Assert.AreEqual(old, level.Of(record), record.id + " moved sheet");
                Assert.AreEqual(old, StoreyLayout.Default.Of(record), record.id + " moved sheet on the default layout");
                count++;
            }

            Assert.Greater(count, 50, "Control: the level's subjects were read");
            var model = new PlanBoardModel(intel, level);
            foreach (BoardStorey storey in level.Storeys)
            {
                var want = new List<IntelRecord>();
                foreach (IntelRecord record in intel.Records)
                    if (OldSheet(record) == storey) want.Add(record);
                CollectionAssert.AreEquivalent(want, model.On(storey), storey.Name);
            }
        }
    }

    // Capture tool, not a check: the plan board on the three-storey FloorsWorld, one frame per sheet, with a route over
    // all three storeys and the ground-to-first stair selected. The Screen layer's panel is drawn into a 1920 x 1080
    // render texture (the batch editor shows no screen) and saved to Builds/PlanBoard/planboard_<sheet>.png.
    //   Unity -runTests -testPlatform PlayMode -testFilter DryRun.Tests.PlanBoardFloorsCapture
    [Explicit("Capture tool: run on its own with -testFilter DryRun.Tests.PlanBoardFloorsCapture")]
    public sealed class PlanBoardFloorsCapture
    {
        [UnityTest, Timeout(600000)]
        public IEnumerator Capture()
        {
            Time.captureFramerate = 50;
            yield return TestWorld.Empty();
            var world = new FloorsWorld();
            Session.Begin(LevelPhase.Planning);
            Session.Intel = world.Intel;
            FirstPersonController player = PlayerFactory.Create(new Vector3(3f, 0.02f, -3f), 0f);
            yield return null;
            PlanBoard board = player.GetComponent<PlanBoard>();
            board.Open(world.Layout());
            board.HoverLocked = true;

            PanelSettings settings = UiPanels.Get(UiLayer.Screen);
            var texture = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32);
            string folder = Path.GetFullPath("Builds/PlanBoard");
            Directory.CreateDirectory(folder);
            settings.targetTexture = texture;
            try
            {
                for (int i = 0; i < 10; i++) yield return null;
                PlanBoardModel model = board.Model;
                model.ClearRoute();
                model.AddRoutePoint(new Vector3(10f, 0f, -2f));
                model.AddRoutePoint(new Vector3(10f, FloorsWorld.Basement, 1.5f));
                model.AddRoutePoint(new Vector3(7.5f, FloorsWorld.Basement, 1f));
                model.AddRoutePoint(new Vector3(7.5f, FloorsWorld.Ground, 4f));
                model.AddRoutePoint(new Vector3(7.5f, FloorsWorld.Ground, 1f));
                model.AddRoutePoint(new Vector3(7.5f, FloorsWorld.First, 4f));
                model.AddRoutePoint(new Vector3(3f, FloorsWorld.First, 6f));
                model.ChooseEntry(FloorsWorld.Window);
                model.ChooseGetaway(FloorsWorld.StreetId);
                model.SelectedId = FloorsWorld.Stairs(FloorsWorld.Ground, FloorsWorld.First);
                foreach (BoardStorey storey in model.Storeys.Storeys)
                {
                    model.Tab = storey;
                    for (int i = 0; i < 6; i++) yield return null;
                    Save(texture, Path.Combine(folder, PlanBoardCapture.SheetFile(storey)));
                }

                Debug.Log("[DryRun] Plan board floors capture: " + folder);
            }
            finally
            {
                settings.targetTexture = null;
                Object.Destroy(texture);
                Object.Destroy(player.gameObject);
                world.Destroy();
                Time.captureFramerate = 0;
            }
        }

        static void Save(RenderTexture texture, string path)
        {
            RenderTexture previous = RenderTexture.active;
            RenderTexture.active = texture;
            var image = new Texture2D(texture.width, texture.height, TextureFormat.RGBA32, false);
            image.ReadPixels(new Rect(0, 0, texture.width, texture.height), 0, 0);
            image.Apply();
            RenderTexture.active = previous;
            File.WriteAllBytes(path, image.EncodeToPNG());
            Object.Destroy(image);
        }
    }
}
