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
    // M6-L1 prepared runs (docs/LEVEL_L1.md 14, 20): a prepared player takes the value out of L1 at night without an
    // alarm and without being seen, against the real guard and the real cameras, everything live. The intel such a
    // player has is granted by the fixture (facts set in Session.Intel, the plan's entry, tools and van set directly);
    // L1NightBot walks the route and waits on the guard's room and the cameras' sweeps. Nothing is switched off.
    public class L1PreparedRunTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        static int teardowns;

        L1NightBot running;
        string route;

        // What scouting gives a prepared player of route A (LEVEL_L1 14): the side door and the keypad, the code
        // (closing checklist), the guard's round and card (rota), the showroom and back hall cameras, the safe code note,
        // and the van's bay.
        public static readonly string[] RouteAIntel =
        {
            "Doors/Side Door", "Security/Alarm/Keypad", "Security/Alarm/Day Board/Closing Checklist", "Pickups/Notice Board/Rota",
            "Security/Guard", "Security/Camera Showroom", "Security/Camera Back Hall", "Pickups/Safe Code Note", "Getaway Spots/Yard Mouth",
        };

        IEnumerator LoadScene()
        {
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene("L1");
#endif
            yield return null;
            yield return null;
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            if (running != null && HeistState.Instance != null && HeistState.Instance.Current != HeistState.Phase.Ended)
            {
                Vector3 at = running.Player.transform.position;
                Debug.Log($"[DryRun] L1 prepared {route}: failed at t={L1NightBot.F(Time.timeSinceLevelLoad)} with the bot at {at} in {running.Bot.Room}, guard in {running.Watch.GuardRoom} ({running.Guard.Current})");
                running.Watch.Report(route, Time.timeSinceLevelLoad);
            }

            running = null;
            Time.captureFramerate = 0;
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 prepared " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        // The fixture's grant: the level is loaded once to describe the subjects as they are, then the night is loaded
        // with those records in Session.Intel and the plan set.
        IEnumerator NightGranted(string[] intel, string entry, string getaway, params ToolId[] tools) => NightGranted(intel, new string[0], entry, getaway, tools);

        // unlatched: the traversals whose last barrier the player left unlatched by day (a day preparation, Session.Unlatched).
        IEnumerator NightGranted(string[] intel, string[] unlatched, string entry, string getaway, params ToolId[] tools)
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            yield return LoadScene();
            var records = new List<IntelRecord>();
            foreach (IntelSubject s in Object.FindObjectsByType<IntelSubject>(FindObjectsInactive.Include))
                if (intel.Contains(s.id)) records.Add(s.Describe());
            CollectionAssert.AreEquivalent(intel, records.Select(r => r.id).ToArray(), "Every granted fact names a subject of L1");
            string[] latches = unlatched.Select(path => L1NightBot.At<TraversalLink>(path).barriers.Last().Id).ToArray();

            Session.Begin(LevelPhase.Night);
            foreach (string id in latches) Session.Unlatched.Add(id);
            foreach (IntelRecord r in records) Session.Intel.Learn(r);
            Session.Plan = new Plan { entryId = entry, getawayId = getaway, loadout = tools.ToList() };
            yield return LoadScene();

            HeistState heist = HeistState.Instance;
            Assert.IsNotNull(heist, "No HeistState in L1: rebuild with Dry Run > Rebuild L1");
            Assert.IsTrue(heist.LoadoutFromPlan, "The loadout comes from the plan");
            var player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            Inventory.Of(player).Equip(1);
            AssertEverythingLive();
            running = new L1NightBot();
        }

        static void AssertEverythingLive()
        {
            Guard guard = L1NightBot.At<Guard>("Level/Security/Guard");
            Assert.IsTrue(guard.isActiveAndEnabled, "The night guard is on duty");
            Assert.AreEqual(3, Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude).Count(c => c.isActiveAndEnabled), "Three cameras live");
            Assert.IsTrue(AlarmPanel.Instance != null && AlarmPanel.Instance.IsSet && AlarmPanel.Instance.Powered, "The panel is set and powered");
            Assert.IsTrue(HeistState.Instance.PowerOn, "The power is on");
            Assert.IsNotNull(HeistState.Instance.Police, "The police respond");
        }

        static IEnumerator DriveOff(L1NightBot bot, Vector3 near)
        {
            Getaway van = Object.FindAnyObjectByType<Getaway>();
            Vector3 stand = L1NightBot.StandFor(van, near, null);
            yield return bot.Walk(stand);
            yield return bot.Use(van);
            yield return null;
        }

        void AssertClean(int take)
        {
            HeistState heist = HeistState.Instance;
            running.Watch.Report(route, Time.timeSinceLevelLoad);
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current, "He drove off");
            Assert.IsNull(heist.Kind, "No alarm of either kind all night: " + heist.AlarmReason);
            Assert.AreEqual(0, running.Watch.Alarms.Count, "No alarm: " + string.Join("; ", running.Watch.Alarms));
            Assert.AreEqual(0, running.Watch.GuardAlerts.Count, "The guard never left his round but to repair the power: " + string.Join("; ", running.Watch.GuardAlerts));
            Assert.AreEqual(RunOutcome.Clean, heist.Result, heist.Outcome);
            Assert.AreEqual("CLEAN GETAWAY", Hud.EndTitleFor(heist.Result), "The end screen says clean");
            StringAssert.StartsWith("Clean", Hud.EndTextFor(heist));
            Assert.AreEqual(take, heist.Loot, "The take");
            Debug.Log($"[DryRun] L1 prepared {route}: end screen '{Hud.EndTitleFor(heist.Result)}' '{Hud.EndTextFor(heist)}', take {heist.Loot}");
        }

        // ---------------------------------------------------------------- the strong room

        // From inside the strong room with its door shut: the safe by code, then trays, gold case and watch boxes, each
        // from the nearest stand that reaches it, timed to the strong room camera's sweep.
        static IEnumerator TakeTheStrongRoom(L1NightBot bot, Vector3 home)
        {
            Safe safe = L1NightBot.At<Safe>("Level/Jeweller/Ground/Furniture/Safe");
            Assert.IsTrue(Inventory.Of(bot.Player).KnowsSafeCode, "The safe code is known from the note's intel");
            yield return Reach(bot, safe, home);
            Assert.IsTrue(safe.IsOpen, "The safe opened by code");

            var loot = Object.FindObjectsByType<Loot>(FindObjectsInactive.Exclude)
                .Where(l => RoomVolume.At(l.transform.position)?.roomName == "Strong Room")
                .OrderBy(l => Vector3.Distance(l.transform.position, home)).ToList();
            Assert.AreEqual(6, loot.Count, "Three trays, the gold case and two watch boxes in the strong room");
            foreach (Loot item in loot)
            {
                yield return Reach(bot, item, home);
                Assert.IsFalse(item.gameObject.activeSelf, item.label + " taken");
                bot.Speed = 1.45f * Inventory.Of(bot.Player).SpeedMultiplier;
            }
        }

        static IEnumerator Reach(L1NightBot bot, Component thing, Vector3 home)
        {
            Vector3 stand = L1NightBot.StandFor(thing, home, "Strong Room");
            var legs = new[] { L1NightBot.To(stand, 0.3f), L1NightBot.To(home) };
            yield return bot.Timed(thing.name, legs);
            yield return bot.Walk(stand);
            yield return bot.Use(thing);
            yield return bot.Walk(home);
        }

        // ---------------------------------------------------------------- route A

        static readonly Vector3 SideOutside = new Vector3(7.15f, 0f, -0.75f);
        static readonly Vector3 SideInside = new Vector3(7.4f, 0f, 1.3f);
        static readonly Vector3 KeypadStand = new Vector3(7.75f, 0f, 1.05f);
        static readonly Vector3 StaffSouth = new Vector3(7.5f, 0f, 5.25f);
        static readonly Vector3 StaffNorth = new Vector3(7.3f, 0f, 7.2f);
        static readonly Vector3 HallNorth = new Vector3(7.6f, 0f, 8.6f);
        static readonly Vector3 HallEast = new Vector3(8.0f, 0f, 8.4f);
        static readonly Vector3 StairWest = new Vector3(7.95f, 0f, 6.8f);
        static readonly Vector3 StairEast = new Vector3(9.7f, 0f, 6.6f);
        static readonly Vector3 StrongOutside = new Vector3(10.2f, 0f, 6.75f);
        static readonly Vector3 StrongHome = new Vector3(11.5f, 0f, 6.9f);
        static readonly Vector3 CellarStand = new Vector3(7.4f, -2.6f, 7.4f);
        static readonly Vector3 BasementLanding = new Vector3(9.3f, -2.6f, 6.6f);

        // Night only, route A, the intel granted: side door, showroom, staff door, back hall, stairwell, strong room;
        // the strong room's value, and out the same way to the van at the yard mouth.
        [UnityTest, Timeout(1200000)]
        public IEnumerator Route_A_Night_With_Granted_Intel_Is_Clean()
        {
            route = "route A (night, granted intel)";
            yield return NightGranted(RouteAIntel, "Doors/Side Door", "Getaway Spots/Yard Mouth", ToolId.LockPick);
            yield return RouteANight(running);
            AssertClean(52000);
        }

        static IEnumerator RouteANight(L1NightBot bot)
        {
            Door side = L1NightBot.At<Door>("Level/Doors/Side Door");
            Door staff = L1NightBot.At<Door>("Level/Doors/Staff Door");
            Door stair = L1NightBot.At<Door>("Level/Doors/Stair Door");
            Door basement = L1NightBot.At<Door>("Level/Doors/Basement Stair Door");
            Door strong = L1NightBot.At<Door>("Level/Doors/Strong Room Door");
            Keypad keypad = Object.FindAnyObjectByType<Keypad>();

            // 1. The side door from the yard (14 s; a solid door, nobody sees the yard).
            yield return bot.Walk(SideOutside);
            yield return bot.Pick(side);

            // 2. While he is upstairs: in, the door shut, the code at the keypad inside the 30 s, the staff door picked.
            yield return bot.GuardGoesUp("the side door");
            bot.InWindow("in by the side door", 20f);
            yield return bot.Timed("in by the side door past the showroom camera",
                new[] { L1NightBot.To(SideOutside, 0.6f), L1NightBot.To(SideInside, 0.6f), L1NightBot.To(KeypadStand, 0.3f) }, side);
            yield return bot.Open(side);
            float opened = L1NightBot.Now;
            yield return bot.Walk(SideInside);
            yield return bot.Close(side);
            yield return bot.Walk(KeypadStand);
            yield return bot.Use(keypad);
            Assert.IsFalse(AlarmPanel.Instance.IsSet, "The code unset the panel");
            float entryMargin = EscalationRules.EntryDelaySeconds - (L1NightBot.Now - opened);
            bot.Note($"panel unset {L1NightBot.F(L1NightBot.Now - opened)} s after the side door opened: {L1NightBot.F(entryMargin)} s of the entry delay left");
            yield return bot.Walk(new Vector3(7.9f, 0f, 2.5f));
            yield return bot.Walk(StaffSouth);
            yield return bot.Pick(staff);

            // 3. Through the back hall under its camera's sweep, the stair door, down to the cellar: in this window if
            // it fits, else back out by the side door and in again on his next lap.
            if (bot.WindowLeft < 20f)
            {
                // Out, and in again as soon as he has gone from the showroom into the back hall: by the staff door
                // (out of the showroom camera's sweep) when he goes up.
                bot.Note($"{L1NightBot.F(bot.WindowLeft)} s of his window left: not enough for the back hall and the stairs");
                yield return Retreat(bot, side);
                yield return bot.GuardLeavesShowroom(staff);
                yield return bot.Timed("in again by the side door",
                    new[] { L1NightBot.To(SideOutside, 0.6f), L1NightBot.To(SideInside, 0.6f), L1NightBot.To(new Vector3(7.9f, 0f, 2.5f)) }, side);
                yield return bot.Open(side);
                yield return bot.Walk(SideInside);
                yield return bot.Close(side);
                yield return bot.Walk(new Vector3(7.9f, 0f, 2.5f));
                yield return bot.Walk(StaffSouth);
                yield return bot.GuardGoesUp("the back hall");
            }

            yield return CrossBackHall(bot, staff, stair);
            bot.InWindow("down to the cellar", 3f);
            yield return bot.Walk(BasementLanding);
            yield return bot.Open(basement);
            yield return bot.Walk(CellarStand);
            yield return bot.Close(basement);

            // 4. Next time he is upstairs: up to the strong room door, picked (14 s), in and shut.
            yield return bot.GuardGoesUp("the strong room door");
            bot.InWindow("the strong room door", 22f);
            yield return bot.Walk(new Vector3(7.6f, -2.6f, 6.75f));
            yield return bot.Open(basement);
            yield return bot.Walk(BasementLanding);
            yield return bot.Close(basement);
            yield return bot.Walk(StrongOutside);
            yield return bot.Pick(strong);
            yield return bot.Open(strong);
            yield return bot.Walk(StrongHome);
            yield return bot.Close(strong);
            bot.Note($"in the strong room with its door shut, {L1NightBot.F(bot.WindowLeft)} s before he comes down");

            // 5. The value, when he has gone up again: a taken box is a sign he can find (WorldState), so nothing is
            // taken before the bot leaves. Then out the way he came, and off from the yard mouth.
            yield return bot.GuardGoesUp("the value and the way out");
            bot.InWindow("the value and the way out", 18f);
            yield return TakeTheStrongRoom(bot, StrongHome);
            yield return bot.Open(strong);
            yield return bot.Walk(new Vector3(9.9f, 0f, 6.3f));
            yield return bot.Close(strong);
            yield return bot.Walk(new Vector3(9.1f, 0f, 6.75f));
            yield return bot.Timed("back through the stair door under the back hall camera",
                new[] { L1NightBot.To(new Vector3(9.1f, 0f, 6.75f), 0.6f), L1NightBot.To(new Vector3(7.8f, 0f, 7.5f), 0.6f), L1NightBot.To(HallNorth) }, stair);
            yield return bot.Open(stair);
            yield return bot.Walk(new Vector3(7.8f, 0f, 7.5f));
            yield return bot.Close(stair);
            yield return bot.Walk(HallNorth);
            yield return bot.Timed("back through the staff door under the back hall camera",
                new[] { L1NightBot.To(StaffNorth, 0.6f), L1NightBot.To(new Vector3(7.6f, 0f, 4.9f), 0.6f), L1NightBot.To(new Vector3(7.9f, 0f, 2.5f)) }, staff);
            yield return bot.Walk(StaffNorth);
            yield return bot.Open(staff);
            yield return bot.Walk(new Vector3(7.6f, 0f, 4.9f));
            yield return bot.Close(staff);
            yield return bot.Walk(new Vector3(7.9f, 0f, 2.5f));
            yield return Retreat(bot, side);
            yield return DriveOff(bot, new Vector3(9.5f, 0f, -1.8f));
        }

        // ---------------------------------------------------------------- route A from the day visit

        static Civilian Person(string name) =>
            Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude).FirstOrDefault(c => c.name == name);

        static string RoomOf(Component c) => c != null ? RoomVolume.At(c.transform.position + Vector3.up * 0.5f)?.roomName : null;

        // Looks at the subject from where the bot stands until the Observer has it (its dwell, read from 2.5 m when it
        // has to be read), and fails if it never does.
        static IEnumerator Learn(L1NightBot bot, string id, bool must = true)
        {
            IntelSubject subject = Object.FindObjectsByType<IntelSubject>(FindObjectsInactive.Exclude).FirstOrDefault(s => s.id == id);
            Assert.IsNotNull(subject, "No active subject " + id);
            bot.Bot.Input.frame.move = Vector2.zero;
            IntelRecord want = subject.Describe();
            float t = 0f;
            while (t < 3f)
            {
                IntelRecord got = Session.Intel.Get(id);
                if (got != null && (want.facts == null || got.facts == want.facts)) break;
                bot.Bot.LookAt(subject.Focus);
                t += Time.deltaTime;
                yield return null;
            }

            if (Session.Intel.Get(id) == null)
            {
                if (!must)
                {
                    bool b = Physics.Linecast(bot.Player.EyePosition, subject.Focus, out RaycastHit h, Sight.ThroughGlassMask, QueryTriggerInteraction.Ignore);
                    bot.Note($"{subject.label} not learned from {bot.Player.transform.position}: line {(b ? "blocked by " + h.collider.name + " (" + h.collider.transform.parent?.name + ")" : "clear")}");
                    yield break;
                }

                bool blocked = Physics.Linecast(bot.Player.EyePosition, subject.Focus, out RaycastHit hit, Sight.ThroughGlassMask, QueryTriggerInteraction.Ignore);
                Assert.Fail($"{subject.label} not learned from {bot.Player.transform.position} ({Vector3.Distance(bot.Player.EyePosition, subject.Focus):0.0} m, range {subject.Range:0.0}): line {(blocked ? "blocked by " + hit.collider.name + " (" + hit.collider.transform.parent?.name + ") at " + hit.point : "clear")}");
            }
            bot.Note($"learned {subject.label} in {L1NightBot.F(t)} s from {bot.Bot.Room}");
        }

        static void AssertVisiting(string what) =>
            Assert.AreEqual(Recon.State.Visiting, Recon.Instance.Current, $"{what}: {Recon.Instance.LastWitness} saw the bot");

        // Route A from the day visit: the bot earns by day exactly the facts the night test is granted (RouteAIntel),
        // plans on the plan board through its buttons, and the same night follows without any grant.
        [UnityTest, Timeout(1800000)]
        public IEnumerator Route_A_From_The_Day_Visit_Through_The_Plan_Board_Is_Clean()
        {
            route = "route A (day visit, plan board, night)";
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Day);
            yield return LoadScene();
            Assert.IsNotNull(Recon.Instance, "The day visit");
            var day = new L1NightBot();
            day.Bot.Input.frame.crouch = false;
            float dayStart = L1NightBot.Now;
            L1Layout layout = L1Layout.Find();
            Civilian manager = Person("Manager"), jeweller = Person("Jeweller");
            Assert.IsNotNull(manager, "The manager");
            Assert.IsNotNull(jeweller, "The jeweller");

            // 1. The yard mouth stand: the side door and its lock, the van's bay.
            yield return day.Walk(layout.scouting.First(s => s.name == "Yard mouth, by the bins").position, 60f);
            yield return Learn(day, "Doors/Side Door");
            yield return Learn(day, "Getaway Spots/Yard Mouth");

            // 2. In by the front door as a customer: the keypad by the side door and the showroom camera.
            yield return day.PatientWalk(new Vector3(0.6f, 0f, -1.2f));
            yield return day.PatientWalk(new Vector3(0.3f, 0f, 1.2f));      // past the day guard at his post (0.9, 1.6)
            yield return day.PatientWalk(new Vector3(0.1f, 0f, 2.5f));
            yield return day.PatientWalk(new Vector3(1.5f, 0f, 3.0f));
            yield return day.PatientWalk(new Vector3(7.6f, 0f, 1.4f));
            yield return Learn(day, "Security/Alarm/Keypad");
            yield return Learn(day, "Security/Camera Showroom");

            // 3. Staff only: through the staff door under the back hall camera (its camera seen from the hall's north
            // end, out of its cone), up the stairwell to the staff room: the closing checklist and the rota. The
            // manager is at his desk and the jeweller at his bench, both upstairs facing their work.
            yield return day.WaitUntil(() => RoomOf(manager) == "Office" && RoomOf(jeweller) == "Workshop" && jeweller.Dwelling && manager.Dwelling,
                "the manager at his desk and the jeweller at his bench", 300f);
            yield return day.PatientWalk(StaffSouth);
            day.Bot.Input.frame.crouch = true;
            yield return day.Timed("through the staff door under the back hall camera (day)",
                new[] { L1NightBot.To(new Vector3(7.15f, 0f, 5.6f)), L1NightBot.To(StaffNorth), L1NightBot.To(HallNorth) });
            yield return day.Walk(new Vector3(7.15f, 0f, 5.6f));
            yield return day.Walk(StaffNorth);
            yield return day.Walk(HallNorth);
            // Upright for the look: crouched, the packing bench along the north wall hides the camera.
            day.Bot.Input.frame.crouch = false;
            yield return day.Bot.Wait(0.3f);
            yield return Learn(day, "Security/Camera Back Hall");
            day.Bot.Input.frame.crouch = true;
            yield return day.Bot.Wait(0.3f);
            yield return day.Timed("to the stair door under the back hall camera (day)",
                new[] { L1NightBot.To(HallEast), L1NightBot.To(StairWest), L1NightBot.To(StairEast) });
            yield return day.Walk(HallEast);
            yield return day.Walk(StairWest);
            yield return day.Walk(StairEast);
            day.Bot.Input.frame.crouch = false;
            yield return day.Walk(new Vector3(12.0f, 3.2f, 8.1f));
            yield return Learn(day, "Pickups/Notice Board/Rota");
            yield return Learn(day, "Security/Alarm/Day Board/Closing Checklist");
            Assert.IsNotNull(Session.Intel.Get("Security/Guard"), "The rota reveals the night guard");
            AssertVisiting("the staff room");

            // 4. The office while the manager is on the shop floor: the safe code note on his desk.
            yield return day.WaitUntil(() => RoomOf(manager) == "Showroom" && manager.Dwelling && RoomOf(jeweller) == "Workshop",
                "the manager on the shop floor", 300f);
            yield return day.Walk(new Vector3(1.9f, 3.2f, 2.6f));
            yield return Learn(day, "Pickups/Safe Code Note");
            AssertVisiting("the office");

            // 5. Back down and out through the hall under its camera, while the manager is still on the floor.
            yield return day.Walk(StairEast);
            day.Bot.Input.frame.crouch = true;
            yield return day.Timed("back to the hall's north end under the back hall camera (day)",
                new[] { L1NightBot.To(StairWest), L1NightBot.To(HallEast), L1NightBot.To(HallNorth) });
            yield return day.Walk(StairWest);
            yield return day.Walk(HallEast);
            yield return day.Walk(HallNorth);
            yield return day.Timed("back through the staff door under the back hall camera (day)",
                new[] { L1NightBot.To(StaffNorth), L1NightBot.To(new Vector3(7.15f, 0f, 5.6f)), L1NightBot.To(new Vector3(7.6f, 0f, 4.6f)) });
            yield return day.Walk(StaffNorth);
            yield return day.Walk(new Vector3(7.15f, 0f, 5.6f));
            yield return day.Walk(new Vector3(7.6f, 0f, 4.6f));
            day.Bot.Input.frame.crouch = false;
            AssertVisiting("back among the customers");

            // Exactly the facts the night test is granted, as they are.
            foreach (string id in RouteAIntel)
            {
                IntelRecord got = Session.Intel.Get(id);
                Assert.IsNotNull(got, "Earned by day: " + id);
            }

            day.Note($"the day visit took {L1NightBot.F(L1NightBot.Now - dayStart)} s, {day.Waits.Count} waits, longest {L1NightBot.F(day.LongestWait)} s ({day.LongestWaitWhat}); intel {Session.Intel.Count} records");

            // 6. Leave, and plan on the board: the side door, the yard mouth, a lock pick.
            Recon.Instance.Leave();
            float waited = 0f;
            while (!(Session.Phase == LevelPhase.Planning && GameObject.Find("Player") != null && GameObject.Find("Player").GetComponent<PlanBoard>() != null && GameObject.Find("Player").GetComponent<PlanBoard>().IsOpen))
            {
                Assert.Less(waited += Time.deltaTime, 10f, "The plan board");
                yield return null;
            }

            PlanBoard board = GameObject.Find("Player").GetComponent<PlanBoard>();
            var hand = new Bot(board.GetComponent<FirstPersonController>(), drivesUi: true);
            for (int i = 0; i < 5; i++) yield return null;
            yield return hand.Click("plan-entry:Doors/Side Door");
            yield return hand.Click("plan-getaway:Getaway Spots/Yard Mouth");
            yield return hand.Click("plan-tool-LockPick");
            Assert.IsTrue(board.Model.Has(ToolId.LockPick));
            yield return hand.Click("plan-start");
            waited = 0f;
            while (!(Session.Phase == LevelPhase.Night && HeistState.Instance != null && HeistState.Instance.Current == HeistState.Phase.Stealth && GameObject.Find("Level/Security/Guard") != null))
            {
                Assert.Less(waited += Time.deltaTime, 10f, "The night");
                yield return null;
            }

            yield return null;
            yield return null;
            Assert.AreEqual("Doors/Side Door", Session.Plan.entryId);
            AssertEverythingLive();
            running = new L1NightBot();
            Inventory.Of(running.Player).Equip(1);
            Assert.IsTrue(Inventory.Of(running.Player).KnowsSafeCode, "The safe code from the note read by day");
            yield return RouteANight(running);
            AssertClean(52000);
        }

        // ---------------------------------------------------------------- routes C and B: the card from the repair

        // The strong room's door contact (Z6, forced door) trips on a door last unlocked by a tool while the panel is
        // live, and only the keypad in the showroom unsets the panel: routes that stay out of the showroom open the strong
        // room with the guard's level 2 card. They get it where he stands still with his back to the room: at the fuse
        // box, repairing the power the bot cut (4 s). The bot waits in the corner of the utility by its door, out of his
        // cone on the way in, at the box and on the way out.
        static readonly Vector3 UtilityCorner = new Vector3(3.3f, -2.6f, 3.2f);
        static readonly Vector3 UtilityByDoor = new Vector3(4.95f, -2.6f, 2.8f);
        static readonly Vector3 CellarByUtility = new Vector3(4.95f, -2.6f, 4.45f);
        static readonly Vector3 CellarByStairs = new Vector3(7.7f, -2.6f, 6.75f);

        public static readonly string[] CardIntel =
        {
            "Security/Alarm/Fuse Box", "Security/Alarm/Keypad", "Pickups/Notice Board/Rota", "Security/Guard", "Security/Guard/Belt Card",
            "Pickups/Safe Code Note", "Getaway Spots/Street",
        };

        static IEnumerator CutThePowerAndLiftHisCard(L1NightBot bot)
        {
            FuseBox fuse = Object.FindAnyObjectByType<FuseBox>();
            Vector3 stand = L1NightBot.StandFor(fuse, new Vector3(4.4f, -2.6f, 1.6f), "Utility");
            yield return bot.Walk(stand);
            yield return bot.Use(fuse);
            bot.Bot.Input.frame.crouch = true;
            Assert.IsNull(HeistState.Instance.Kind, "No alarm before the cut: " + HeistState.Instance.AlarmReason);
            Assert.IsFalse(HeistState.Instance.PowerOn, "The power is cut");
            float cut = L1NightBot.Now;
            bot.Note("the power is cut: every zone and camera dead until he repairs it");
            yield return bot.Walk(UtilityCorner);

            Guard guard = bot.Guard;
            Vector3 last = guard.transform.position;
            float still = 0f;
            yield return bot.WaitUntil(() =>
            {
                Vector3 now = guard.transform.position;
                still = (now - last).sqrMagnitude < 1e-6f ? still + Time.deltaTime : 0f;
                last = now;
                return guard.Current == Guard.State.RestorePower && bot.Watch.GuardRoom == "Utility" && still > 0.2f;
            }, "the guard at the fuse box", 40f);
            float arrived = L1NightBot.Now;
            Vector3 forward = guard.transform.forward;
            forward.y = 0f;
            Vector3 behind = guard.transform.position - forward.normalized * 0.9f;
            Assert.IsTrue(UnityEngine.AI.NavMesh.SamplePosition(behind, out UnityEngine.AI.NavMeshHit hit, 0.5f, UnityEngine.AI.NavMesh.AllAreas), "Room behind him");
            bot.Note($"he is at the box {L1NightBot.F(arrived - cut)} s after the cut, facing {forward}; behind him at {hit.position}");
            yield return bot.Walk(hit.position, 5f);
            yield return bot.Use(guard.GetComponentInChildren<Pickpocket>(true));
            Assert.GreaterOrEqual(Inventory.Of(bot.Player).KeyLevel, 2, "His level 2 card lifted");
            bot.Note($"card lifted {L1NightBot.F(L1NightBot.Now - arrived)} s into his {L1NightBot.F(guard.repairTime)} s repair");
            yield return bot.Walk(UtilityCorner, 5f);
            yield return bot.WaitUntil(() => HeistState.Instance.PowerOn && bot.Watch.GuardRoom != "Utility" && bot.Watch.GuardRoom != "Cellar", "the guard to leave the basement", 40f);
        }

        // From the utility to inside the strong room, its door opened by card and shut.
        static IEnumerator UtilityToStrongRoom(L1NightBot bot, Door utility, Door basement, Door strong)
        {
            yield return bot.Walk(UtilityByDoor);
            yield return bot.Open(utility);
            yield return bot.Walk(CellarByUtility);
            yield return bot.Close(utility);
            yield return bot.Walk(CellarByStairs);
            yield return bot.Open(basement);
            yield return bot.Walk(BasementLanding);
            yield return bot.Close(basement);
            yield return bot.Walk(StrongOutside);
            yield return bot.Open(strong);
            Assert.AreEqual(LockOpener.Card, strong.Lock.UnlockedBy, "Opened by card");
            yield return bot.Walk(StrongHome);
            yield return bot.Close(strong);
        }

        static IEnumerator StrongRoomToUtility(L1NightBot bot, Door utility, Door basement, Door strong)
        {
            yield return bot.Open(strong);
            yield return bot.Walk(new Vector3(9.9f, 0f, 6.3f));
            yield return bot.Close(strong);
            yield return bot.Walk(BasementLanding);
            yield return bot.Open(basement);
            yield return bot.Walk(CellarStand);
            yield return bot.Close(basement);
            yield return bot.Walk(CellarByUtility);
            yield return bot.Open(utility);
            yield return bot.Walk(UtilityByDoor);
            yield return bot.Close(utility);
        }

        // Night only, route C, the intel granted and the basement pane left unlatched by day: the grille's padlock, the
        // pane, the utility; the power cut and his card lifted at the box; cellar, basement stairs, the strong room by card;
        // the value, and out the same way to the van in the street.
        [UnityTest, Timeout(1200000)]
        public IEnumerator Route_C_Night_With_Granted_Intel_Is_Clean()
        {
            route = "route C (night, granted intel)";
            string[] intel = CardIntel.Concat(new[] { "Traversals/Basement Window", "Traversals/Basement Window/Basement Pane", "Rooms/Utility" }).ToArray();
            yield return NightGranted(intel, new[] { "Level/Traversals/Basement Window" }, "Traversals/Basement Window", "Getaway Spots/Street", ToolId.LockPick);
            L1NightBot bot = running;
            TraversalLink window = L1NightBot.At<TraversalLink>("Level/Traversals/Basement Window");
            Door utility = L1NightBot.At<Door>("Level/Doors/Utility Door");
            Door basement = L1NightBot.At<Door>("Level/Doors/Basement Stair Door");
            Door strong = L1NightBot.At<Door>("Level/Doors/Strong Room Door");
            Assert.IsFalse(window.barriers.Last().IsLocked, "The pane was left unlatched by day");

            // 1. The grille's padlock (6 s) at the plinth; through the pane into the utility.
            yield return bot.Walk(window.StartPoint);
            yield return bot.Climb(window);
            Assert.AreEqual("Utility", bot.Bot.Room);

            // 2. When he is upstairs: the power cut, his card lifted at the box.
            yield return bot.GuardGoesUp("the fuse box");
            yield return CutThePowerAndLiftHisCard(bot);

            // 3. Next time he is upstairs: the strong room by card; the value the time after, and out.
            yield return bot.GuardGoesUp("the strong room");
            bot.InWindow("the strong room", 14f);
            yield return UtilityToStrongRoom(bot, utility, basement, strong);
            bot.Note($"in the strong room with its door shut, {L1NightBot.F(bot.WindowLeft)} s before he comes down");
            yield return bot.GuardGoesUp("the value and the way out");
            bot.InWindow("the value and the way out", 18f);
            yield return TakeTheStrongRoom(bot, StrongHome);
            yield return StrongRoomToUtility(bot, utility, basement, strong);
            yield return bot.Walk(window.EndPoint);
            yield return bot.Climb(window);
            yield return DriveOff(bot, new Vector3(9.5f, 0f, -3.8f));
            AssertClean(52000);
        }

        // Night only, route B, the intel granted and the stair window left unlatched by day: the gate's padlock, the fire
        // escape, the stair window into the stairwell; down to the utility, the power cut and his card; the strong room by
        // card, the value, and out by the window and the fire escape to the van in the street.
        [UnityTest, Timeout(1200000)]
        public IEnumerator Route_B_Night_With_Granted_Intel_Is_Clean()
        {
            route = "route B (night, granted intel)";
            string[] intel = CardIntel.Concat(new[] { "Traversals/Stair Gate", "Traversals/Stair Window/Sash" }).ToArray();
            yield return NightGranted(intel, new[] { "Level/Traversals/Stair Window" }, "Traversals/Stair Gate", "Getaway Spots/Street", ToolId.LockPick);
            L1NightBot bot = running;
            Door gate = L1NightBot.At<Door>("Level/Traversals/Stair Gate");
            TraversalLink window = L1NightBot.At<TraversalLink>("Level/Traversals/Stair Window");
            Door utility = L1NightBot.At<Door>("Level/Doors/Utility Door");
            Door basement = L1NightBot.At<Door>("Level/Doors/Basement Stair Door");
            Door strong = L1NightBot.At<Door>("Level/Doors/Strong Room Door");
            Vector3 gateOutside = new Vector3(gate.Lock.outsidePoint.x, 0f, gate.Lock.outsidePoint.z);
            Vector3 gateInside = new Vector3(gate.Lock.insidePoint.x, 0f, gate.Lock.insidePoint.z + 0.6f);

            // 1. The gate's padlock (6 s), shut behind; the bot waits at the foot of the fire escape: on its landing he
            // would see it through the stair window's glass as he takes the stairs.
            yield return bot.Walk(gateOutside);
            yield return bot.Pick(gate);
            yield return bot.Open(gate);
            yield return bot.Walk(gateInside);
            yield return bot.Close(gate);

            // 2. When he is upstairs: up the fire escape, in by the window and down the stairwell to the utility, the
            // power cut, his card.
            yield return bot.GuardGoesUp("the stair window");
            bot.InWindow("the fire escape, the stair window and the stairs down", 18f);
            yield return bot.Walk(window.StartPoint);
            yield return bot.Climb(window);
            yield return bot.Walk(BasementLanding);
            yield return bot.Open(basement);
            yield return bot.Walk(CellarStand);
            yield return bot.Close(basement);
            yield return bot.Walk(CellarByUtility);
            yield return bot.Open(utility);
            yield return bot.Walk(UtilityByDoor);
            yield return bot.Close(utility);
            yield return CutThePowerAndLiftHisCard(bot);

            // 3. As C: the strong room by card, the value the next time, then up the stairwell and out by the window.
            yield return bot.GuardGoesUp("the strong room");
            bot.InWindow("the strong room", 14f);
            yield return UtilityToStrongRoom(bot, utility, basement, strong);
            yield return bot.GuardGoesUp("the value and the way out");
            bot.InWindow("the value and the way out", 14f);
            yield return TakeTheStrongRoom(bot, StrongHome);
            yield return bot.Open(strong);
            yield return bot.Walk(new Vector3(9.9f, 0f, 6.3f));
            yield return bot.Close(strong);
            yield return bot.Walk(window.EndPoint);
            yield return bot.Climb(window);
            yield return bot.Walk(gateInside);
            yield return bot.Open(gate);
            yield return bot.Walk(gateOutside);
            yield return DriveOff(bot, new Vector3(11.5f, 0f, -3.5f));
            AssertClean(52000);
        }

        // ---------------------------------------------------------------- route D

        public static readonly string[] RouteDIntel = CardIntel.Concat(new[] { "Doors/Side Door", "Security/Camera Showroom", "Security/Camera Back Hall", "Rooms/Utility", "Getaway Spots/Yard Mouth" }).Where(id => id != "Getaway Spots/Street").ToArray();

        // Night only, route D: the side door opened without the code, the fuse box reached inside the 30 s of the
        // entry route (showroom, staff door picked, back hall, stairwell, cellar, utility), his card lifted at the repair,
        // the strong room by card, the value, and out by the side door to the yard mouth.
        // Finding (01-12-2026), measured with this test un-ignored: the bot reaches the fuse box 28.7 s after the side door
        // opened (upright where no camera reaches; crouched it does not make the 30 s), cuts the power and lifts the card at
        // the repair. The guard repairs 9 to 13 s after any cut, and AlarmPanel.OnPowerBack starts the side door's entry
        // delay again because it was running when the power went: Z2 trips 30 s after the repair (power back t=67.9,
        // 'Z2 Side door: entry delay ran out' t=97.9) while he is still on his way back up the stairs the bot has to take.
        // The strong room by card, the take and the way out by the side door need at least 31 s after the repair even with
        // the stairs free, and nothing in D's intel unsets the panel.
        [UnityTest, Timeout(1200000)]
        [Ignore("Route D cannot be done clean: the guard's repair restarts the side door's 30 s entry delay (AlarmPanel.OnPowerBack) and Z2 trips 30 s later, before the strong room, the take and the side door can be done (measured: power back t=67.9, Z2 at t=97.9)")]
        public IEnumerator Route_D_Night_With_Granted_Intel_Is_Clean()
        {
            route = "route D (night, granted intel)";
            yield return NightGranted(RouteDIntel, "Doors/Side Door", "Getaway Spots/Yard Mouth", ToolId.LockPick);
            L1NightBot bot = running;
            Door side = L1NightBot.At<Door>("Level/Doors/Side Door");
            Door staff = L1NightBot.At<Door>("Level/Doors/Staff Door");
            Door stair = L1NightBot.At<Door>("Level/Doors/Stair Door");
            Door basement = L1NightBot.At<Door>("Level/Doors/Basement Stair Door");
            Door utility = L1NightBot.At<Door>("Level/Doors/Utility Door");
            Door strong = L1NightBot.At<Door>("Level/Doors/Strong Room Door");

            yield return bot.Walk(SideOutside);
            yield return bot.Pick(side);

            // 1. When he is upstairs: in, and to the fuse box inside the entry delay.
            yield return bot.GuardGoesUp("the side door");
            yield return bot.Timed("in by the side door past the showroom camera",
                new[] { L1NightBot.To(SideOutside, 0.6f), L1NightBot.To(SideInside, 0.6f), L1NightBot.To(new Vector3(7.9f, 0f, 2.5f)) }, side);
            yield return bot.Open(side);
            float opened = L1NightBot.Now;
            yield return bot.Walk(SideInside);
            yield return bot.Close(side);
            // Upright where no camera reaches (the showroom's east side, the stairs, the basement): 3.2 m/s, heard
            // 3.5 m away, and he is a floor up.
            bot.Bot.Input.frame.crouch = false;
            yield return bot.Walk(new Vector3(7.9f, 0f, 2.5f));
            yield return bot.Walk(StaffSouth);
            yield return bot.Pick(staff);
            bot.Bot.Input.frame.crouch = true;
            yield return CrossBackHall(bot, staff, stair);
            bot.Bot.Input.frame.crouch = false;
            yield return bot.Walk(BasementLanding);
            yield return bot.Open(basement);
            yield return bot.Walk(CellarStand);
            yield return bot.Close(basement);
            yield return bot.Walk(CellarByUtility);
            yield return bot.Open(utility);
            yield return bot.Walk(UtilityByDoor);
            yield return bot.Close(utility);
            float left = AlarmPanel.Instance.EntryDelayRemaining;
            bot.Note($"at the fuse box {L1NightBot.F(L1NightBot.Now - opened)} s after the side door opened, {L1NightBot.F(left)} s of the entry delay left");
            yield return CutThePowerAndLiftHisCard(bot);
            float back = L1NightBot.Now;
            bot.Note($"the power is back; the entry delay runs again: {L1NightBot.F(AlarmPanel.Instance.EntryDelayRemaining)} s");

            // 2. The strong room by card, the value, and out by the side door before the delay runs out.
            yield return bot.GuardGoesUp("the strong room");
            yield return UtilityToStrongRoom(bot, utility, basement, strong);
            yield return TakeTheStrongRoom(bot, StrongHome);
            yield return bot.Open(strong);
            yield return bot.Walk(new Vector3(9.9f, 0f, 6.3f));
            yield return bot.Close(strong);
            yield return bot.Walk(new Vector3(9.1f, 0f, 6.75f));
            yield return bot.Open(stair);
            yield return bot.Walk(new Vector3(7.8f, 0f, 7.5f));
            yield return bot.Close(stair);
            yield return bot.Walk(StaffNorth);
            yield return bot.Open(staff);
            yield return bot.Walk(new Vector3(7.6f, 0f, 4.9f));
            yield return bot.Close(staff);
            yield return bot.Walk(new Vector3(7.9f, 0f, 2.5f));
            yield return Retreat(bot, side);
            yield return DriveOff(bot, new Vector3(9.5f, 0f, -1.8f));
            bot.Note($"drove off {L1NightBot.F(L1NightBot.Now - back)} s after the power came back");
            AssertClean(52000);
        }

        // From the showroom side of the staff door to the stairwell side of the stair door, both shut behind: in one go
        // when a start keeps the back hall camera's meter at 0.5 or under, else in two, waiting between them at the
        // north end of the hall, which its cone does not reach.
        static IEnumerator CrossBackHall(L1NightBot bot, Door staff, Door stair)
        {
            var first = new[] { L1NightBot.To(new Vector3(7.15f, 0f, 5.3f), 0.6f), L1NightBot.To(StaffNorth, 0.6f) };
            var second = new[] { L1NightBot.To(StairWest, 0.6f), L1NightBot.To(StairEast, 0.6f) };
            float start = bot.Plan("across the back hall in one go", first.Concat(second).ToArray(), new[] { staff, stair }, out float peak);
            bool oneGo = peak <= 0.5f;
            if (oneGo) yield return bot.WaitUntilTime(start, "across the back hall in one go");
            else yield return bot.Timed("through the staff door under the back hall camera", first.Append(L1NightBot.To(HallNorth)).ToArray(), staff);
            yield return bot.Walk(new Vector3(7.15f, 0f, 5.3f));
            yield return bot.Open(staff);
            yield return bot.Walk(StaffNorth);
            yield return bot.Close(staff);
            if (!oneGo)
            {
                yield return bot.Walk(HallNorth);
                yield return bot.Timed("to the stair door under the back hall camera", new[] { L1NightBot.To(HallEast) }.Concat(second).ToArray(), stair);
                yield return bot.Walk(HallEast);
            }

            yield return bot.Walk(StairWest);
            yield return bot.Open(stair);
            yield return bot.Walk(StairEast);
            yield return bot.Close(stair);
        }

        // Out by the side door (open by hand from inside; the panel is unset) and the door shut behind.
        static IEnumerator Retreat(L1NightBot bot, Door side)
        {
            yield return bot.Timed("out by the side door past the showroom camera",
                new[] { L1NightBot.To(SideInside, 0.6f), L1NightBot.To(new Vector3(7.15f, 0f, -1.0f), 0.6f) }, side);
            yield return bot.Walk(SideInside);
            yield return bot.Open(side);
            yield return bot.Walk(new Vector3(7.15f, 0f, -1.0f));
            yield return bot.Close(side);
        }
    }
}
