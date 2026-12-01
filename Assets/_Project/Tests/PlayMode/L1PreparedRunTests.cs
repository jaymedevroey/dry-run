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
        IEnumerator NightGranted(string[] intel, string entry, string getaway, params ToolId[] tools)
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            yield return LoadScene();
            var records = new List<IntelRecord>();
            foreach (IntelSubject s in Object.FindObjectsByType<IntelSubject>(FindObjectsInactive.Include))
                if (intel.Contains(s.id)) records.Add(s.Describe());
            CollectionAssert.AreEquivalent(intel, records.Select(r => r.id).ToArray(), "Every granted fact names a subject of L1");

            Session.Begin(LevelPhase.Night);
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

        IEnumerator DriveOff(L1NightBot bot, Vector3 near)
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
            Assert.AreEqual(RunOutcome.Clean, heist.Result, heist.Outcome);
            Assert.AreEqual("CLEAN GETAWAY", Hud.EndTitleFor(heist.Result), "The end screen says clean");
            StringAssert.StartsWith("Clean", Hud.EndTextFor(heist));
            Assert.AreEqual(take, heist.Loot, "The take");
            Debug.Log($"[DryRun] L1 prepared {route}: end screen '{Hud.EndTitleFor(heist.Result)}' '{Hud.EndTextFor(heist)}', take {heist.Loot}");
        }

        // ---------------------------------------------------------------- the strong room

        // From inside the strong room with its door shut: the safe by code, then trays, gold case and watch boxes, each
        // from the nearest stand that reaches it, timed to the strong room camera's sweep.
        IEnumerator TakeTheStrongRoom(L1NightBot bot, Vector3 home)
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

        IEnumerator Reach(L1NightBot bot, Component thing, Vector3 home)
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
            L1NightBot bot = running;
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
