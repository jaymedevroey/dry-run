using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // The L1 suites of the grey-box (shell, plan, art) walk the level without its opposition: the guard, the cameras, the
    // alarm and the day people are switched off, so a walk through every door does not end the run.
    public static class L1Quiet
    {
        public static void Mission()
        {
            foreach (string path in new[] { "Level/Security", "Level/Day" })
            {
                GameObject group = GameObject.Find(path);
                if (group != null) group.SetActive(false);
            }
        }
    }

    // M6-L1 hook-up (docs/LEVEL_L1.md 5 to 10, 20.6): L1 is a heist. The mission flow (day visit, plan board, night, end),
    // the security, locks, loot and people placed from docs/level/L1_block.json, the alarm, power cut and police sequences,
    // the guard's round, and determinism; on the built scene, through the real components and, where the player acts,
    // the Bot.
    public class L1MissionTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        static int teardowns;

        Bot bot;
        HeistState heist;

        IEnumerator Load(LevelPhase phase)
        {
            Time.captureFramerate = 50;
            Session.Begin(phase);
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene("L1");
#endif
            yield return null;
            yield return null;
            heist = HeistState.Instance;
            Assert.IsNotNull(heist, "No HeistState in L1: rebuild with Dry Run > Rebuild L1");
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 mission " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        static T At<T>(string path) where T : Component
        {
            GameObject found = GameObject.Find(path);
            Assert.IsNotNull(found, path);
            return found.GetComponent<T>();
        }

        static void Off(params string[] paths)
        {
            foreach (string path in paths)
            {
                GameObject g = GameObject.Find(path);
                if (g != null) g.SetActive(false);
            }
        }

        static void CamerasOff()
        {
            foreach (SecurityCamera c in Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude)) c.gameObject.SetActive(false);
        }

        static string RoomAt(Vector3 p) => RoomVolume.At(p)?.roomName;

        IEnumerator Until(System.Func<bool> condition, float timeout, string what)
        {
            float t = 0f;
            while (!condition() && t < timeout)
            {
                t += Time.deltaTime;
                yield return null;
            }

            Assert.IsTrue(condition(), $"{what}: not within {timeout} s");
        }

        // ---------------------------------------------------------------- data

        [UnityTest]
        public IEnumerator Mission_Is_Placed_From_The_Json()
        {
            yield return Load(LevelPhase.Night);
            yield return null;
            Assert.AreEqual("L1", Session.Level, "The next phase must load L1");

            Loot[] loot = Object.FindObjectsByType<Loot>(FindObjectsInactive.Include);
            Assert.AreEqual(8, loot.Length, "3 trays, gold case, 2 watch boxes, cash box, display watch (LEVEL_L1 6)");
            Assert.AreEqual(55000, loot.Sum(l => l.value));
            Assert.AreEqual(55000, heist.lootTotal);
            Safe safe = At<Safe>("Level/Jeweller/Ground/Furniture/Safe");
            Assert.AreEqual(3, safe.contents.Length);
            Assert.AreEqual(3, safe.GetComponent<Lock>().tier);
            Assert.AreEqual("Strong Room", RoomAt(safe.transform.position + Vector3.up * 0.1f));
            Assert.AreEqual("Office", RoomAt(loot.First(l => l.label == "cash box").transform.position));
            Assert.AreEqual("Strong Room", RoomAt(loot.First(l => l.label == "gold bar case").transform.position));

            CollectionAssert.AreEquivalent(new[] { "Camera Showroom", "Camera Back Hall", "Camera Strong Room" },
                Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Include).Select(c => c.name).ToArray());

            Sensor[] sensors = Object.FindObjectsByType<Sensor>(FindObjectsInactive.Include);
            Assert.AreEqual(10, sensors.Length, string.Join(", ", sensors.Select(s => s.name)));
            Assert.AreEqual(7, sensors.Select(s => s.zone).Distinct().Count(), "Zones Z1 to Z7 (Z8 is the pendant)");
            CollectionAssert.AreEqual(new[] { "Side Door Contact" }, sensors.Where(s => s.entryRoute).Select(s => s.name).ToArray());
            Sensor canal = sensors.Single(s => s.name == "Glass Break Canal");
            Assert.AreEqual(SensorKind.GlassBreak, canal.kind);
            Assert.IsNotNull(canal.pane, "Glass Break Canal watches the canal window pane");
            Assert.AreEqual(AlarmKind.Silent, sensors.Single(s => s.kind == SensorKind.Seismic).alarm);
            Assert.AreEqual(SensorKind.ForcedDoor, sensors.Single(s => s.name == "Strong Room Door Contact").kind);
            foreach (Sensor s in sensors.Where(s => s.kind == SensorKind.Contact || s.kind == SensorKind.ForcedDoor))
                Assert.IsNotNull(s.door, s.name);

            AlarmPanel panel = AlarmPanel.Instance;
            Assert.IsNotNull(panel);
            Assert.AreEqual("2481", panel.code);
            Assert.IsFalse(panel.standbyBattery, "BATTERY FAULT: the panel dies with the mains (route D)");
            Assert.IsTrue(panel.IsSet, "The panel is set at night");
            Assert.AreEqual("Utility", RoomAt(panel.transform.position + Vector3.left * 0.3f));
            Assert.AreEqual("Utility", RoomAt(Object.FindAnyObjectByType<FuseBox>().transform.position + Vector3.left * 0.3f));
            Assert.AreEqual("Showroom", RoomAt(Object.FindAnyObjectByType<Keypad>().transform.position + Vector3.left * 0.3f));
            Assert.IsNotNull(At<Maglock>("Level/Doors/Strong Room Door"));
            Assert.AreEqual(1, Object.FindObjectsByType<BreakGlass>(FindObjectsInactive.Include).Length);

            Guard guard = At<Guard>("Level/Security/Guard");
            Assert.AreEqual(7, guard.route.Length);
            Assert.IsTrue(guard.route.Any(p => p.y > 3f), "His round takes both floors");
            Assert.AreEqual(2, guard.GetComponentInChildren<Pickpocket>(true).level);
            Assert.IsNotNull(guard.GetComponentInChildren<PanicButton>(true));

            KeyCard card = Object.FindObjectsByType<KeyCard>(FindObjectsInactive.Include).Single();
            Assert.AreEqual(1, card.level);
            Assert.AreEqual("Staff Room", RoomAt(card.transform.position));
            Assert.AreEqual("Office", RoomAt(Object.FindAnyObjectByType<SafeCodeNote>(FindObjectsInactive.Include).transform.position));

            Assert.AreEqual(5, Object.FindObjectsByType<EntryPoint>(FindObjectsInactive.Include).Length);
            Assert.AreEqual(3, Object.FindObjectsByType<GetawaySpot>(FindObjectsInactive.Include).Length);
            Assert.IsNotNull(Object.FindAnyObjectByType<Getaway>());
            CollectionAssert.AreEquivalent(new[] { "Office", "Staff Room", "Cellar", "Yard" },
                Object.FindObjectsByType<HidingSpot>(FindObjectsInactive.Include).Select(h => h.room).ToArray());
            Assert.AreEqual(7, Object.FindObjectsByType<PolicePost>(FindObjectsInactive.Include).Length);
            Assert.AreEqual("Strong Room Door", RoomGraph.Instance.Via("Stairwell", "Strong Room"));
            Assert.AreEqual(0f, Object.FindAnyObjectByType<Shutter>().Progress, "The shutter stands half raised");
            Assert.IsNotNull(At<Door>("Level/Doors/Front Door").pairPivot, "The front door is a pair");
        }

        // ---------------------------------------------------------------- the flow

        [UnityTest]
        public IEnumerator Day_Visit_Then_Plan_Board_Then_Planned_Night_Stay_In_L1()
        {
            yield return Load(LevelPhase.Day);
            Assert.AreEqual(6, Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude).Length, "Six day people");
            Guard nightGuard = Object.FindObjectsByType<Guard>(FindObjectsInactive.Include).Single();
            Assert.IsFalse(nightGuard.gameObject.activeInHierarchy,
                $"The night guard is not there by day (phase {Session.Phase}, group {nightGuard.GetComponent<PhaseGroup>()?.phase}, self {nightGuard.gameObject.activeSelf})");
            L1Layout layout = L1Layout.Find();
            Assert.Less(Vector3.Distance(bot.Player.transform.position, layout.dayStart.position), 0.5f, "The visit starts at the bus shelter");
            Assert.IsNotNull(Recon.Instance);

            HeistState day = heist;
            Recon.Instance.Leave();
            yield return Until(() => HeistState.Instance != null && HeistState.Instance != day && Session.Phase == LevelPhase.Planning, 10f, "The plan board");
            Assert.AreEqual("L1", SceneManager.GetActiveScene().name);
            yield return null;
            Assert.IsTrue(GameObject.Find("Player").GetComponent<FirstPersonController>().Frozen, "Frozen behind the plan board");

            string side = At<IntelSubject>("Level/Doors/Side Door").id;
            string yard = At<IntelSubject>("Level/Getaway Spots/Yard Mouth").id;
            Session.Plan = new Plan { entryId = side, getawayId = yard, loadout = new List<ToolId> { ToolId.LockPick } };
            HeistState planning = HeistState.Instance;
            Session.Load(LevelPhase.Night);
            yield return Until(() => HeistState.Instance != null && HeistState.Instance != planning, 10f, "The night");
            yield return null;
            yield return null;
            heist = HeistState.Instance;
            var player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            EntryPoint entry = At<EntryPoint>("Level/Doors/Side Door");
            Assert.Less(Vector3.Distance(player.transform.position, entry.spawn), 0.5f, "The night starts at the planned entry");
            Assert.Less(Vector3.Distance(Object.FindAnyObjectByType<Getaway>().transform.position - Vector3.up * Object.FindAnyObjectByType<Getaway>().transform.position.y,
                At<GetawaySpot>("Level/Getaway Spots/Yard Mouth").vanPosition - Vector3.up * At<GetawaySpot>("Level/Getaway Spots/Yard Mouth").vanPosition.y), 0.3f,
                "The van waits on the planned bay");
            Assert.IsTrue(heist.LoadoutFromPlan);

            Object.FindAnyObjectByType<Getaway>().Interact(player);
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current, "Driving off ends the night");
            Assert.AreEqual(RunOutcome.Empty, heist.Result);
        }

        // ---------------------------------------------------------------- locks (LEVEL_L1 7)

        static readonly (string path, int tier, int keyLevel, string byHandFrom, bool checkedAtClosing)[] LockTable =
        {
            ("Level/Doors/Front Door", 2, 0, "Showroom", true),
            ("Level/Doors/Canal Door", 2, 0, "Showroom", true),
            ("Level/Doors/Side Door", 2, 0, "Showroom", true),
            ("Level/Doors/Fire Exit", 2, 0, "Staff Room", true),
            ("Level/Doors/Staff Door", 1, 1, null, false),
            ("Level/Doors/Workshop Door", 1, 1, null, false),
            ("Level/Doors/Office Door", 1, 2, null, false),
            ("Level/Doors/Strong Room Door", 2, 2, null, false),
            ("Level/Traversals/Stair Gate", 1, 0, "Fire Escape", false),
        };

        [UnityTest]
        public IEnumerator Every_Lock_Behaves_By_Its_Type()
        {
            yield return Load(LevelPhase.Night);
            foreach (var row in LockTable)
            {
                Lock l = At<Lock>(row.path);
                Assert.IsNotNull(l, row.path);
                Assert.AreEqual(row.tier, l.tier, row.path);
                Assert.AreEqual(row.keyLevel, l.keyLevel, row.path);
                Assert.IsTrue(l.IsLocked, $"{row.path} is locked at night");
                Assert.AreEqual(row.checkedAtClosing, l.checkedAtClosing, row.path);
                if (row.byHandFrom != null)
                {
                    Assert.IsTrue(l.oneSided, $"{row.path}: a mechanical lock blocks from one side only");
                    Assert.AreEqual(row.byHandFrom, RoomAt(l.insidePoint), $"{row.path}: opens by hand from {row.byHandFrom}");
                    Assert.IsTrue(l.OpensFromInside(l.insidePoint));
                    Assert.IsFalse(l.OpensFromInside(l.outsidePoint));
                    Assert.IsFalse(l.OpensWithCard(3), $"{row.path}: no card opens a mechanical lock");
                }
                else
                {
                    Assert.IsFalse(l.oneSided, $"{row.path}: a card lock holds from both sides");
                    Assert.IsTrue(l.OpensWithCard(row.keyLevel));
                    Assert.IsFalse(l.OpensWithCard(row.keyLevel - 1));
                }
            }

            foreach (string free in new[] { "Stair Door", "Upper Stair Door", "Staff Room Door", "Basement Stair Door", "Utility Door" })
                Assert.IsNull(At<Door>("Level/Doors/" + free).Lock, $"{free}: a fire door on push plates");

            // The windows: glazing, by hand from inside, not checked at closing; the grille's padlock opens from nowhere.
            TraversalLink stair = At<TraversalLink>("Level/Traversals/Stair Window");
            Lock sash = stair.barriers.Single();
            Assert.IsTrue(sash.glazing && sash.oneSided && !sash.checkedAtClosing);
            Assert.AreEqual("Stairwell", RoomAt(sash.insidePoint));
            TraversalLink basement = At<TraversalLink>("Level/Traversals/Basement Window");
            Assert.AreEqual(2, basement.barriers.Length, "Grille, then pane");
            Assert.IsFalse(basement.barriers[0].oneSided, "The grille's padlock is outside: no hand opens it");
            Assert.IsTrue(basement.barriers[1].glazing && basement.barriers[1].oneSided);
            Assert.AreEqual("Utility", RoomAt(basement.barriers[1].insidePoint));

            // Played: the side door by hand from the showroom, never from the street; the staff door by card from both sides.
            L1Quiet.Mission();
            yield return null;
            Door sideDoor = At<Door>("Level/Doors/Side Door");
            yield return Stand(sideDoor.Lock.outsidePoint);
            yield return bot.Interact(sideDoor.leaf);
            yield return bot.Wait(0.5f);
            Assert.IsFalse(sideDoor.IsOpen, "The side door opened from the street by hand");
            yield return Stand(sideDoor.Lock.insidePoint);
            yield return bot.Interact(sideDoor.leaf);
            yield return bot.Wait(0.5f);
            Assert.IsTrue(sideDoor.IsOpen, "The side door did not open by hand from the showroom");
            Assert.AreEqual(LockOpener.Hand, sideDoor.Lock.UnlockedBy);

            Door staff = At<Door>("Level/Doors/Staff Door");
            Vector3 hall = staff.DoorwayCenter + Vector3.forward * 0.8f, floor = staff.DoorwayCenter - Vector3.forward * 0.8f;
            foreach (Vector3 side in new[] { hall, floor })
            {
                yield return Stand(side);
                yield return bot.Interact(staff.leaf);
                yield return bot.Wait(0.5f);
                Assert.IsFalse(staff.IsOpen, $"The staff door opened without a card from {RoomAt(side)}");
            }

            Inventory.Of(bot.Player).AddKeyCard(1);
            yield return bot.Interact(staff.leaf);
            yield return bot.Wait(0.5f);
            Assert.IsTrue(staff.IsOpen, "The staff door did not open to the level 1 card");
            Assert.AreEqual(LockOpener.Card, staff.Lock.UnlockedBy);
        }

        IEnumerator Stand(Vector3 point)
        {
            // Lock points and doorway centres stand about 1 m above their floor.
            Vector3 feet = new Vector3(point.x, point.y - 1f + 0.02f, point.z);
            bot.Player.Teleport(feet, 0f);
            yield return bot.Wait(0.1f);
        }

        [UnityTest]
        public IEnumerator Front_Door_Opens_As_A_Pair()
        {
            yield return Load(LevelPhase.Night);
            L1Quiet.Mission();
            Door door = At<Door>("Level/Doors/Front Door");
            door.Lock.Unlock(false);
            door.Open(door.Lock.outsidePoint);
            yield return bot.Wait(0.8f);
            float a = Mathf.DeltaAngle(0f, door.pivot.localEulerAngles.y), b = Mathf.DeltaAngle(0f, door.pairPivot.localEulerAngles.y);
            Assert.Greater(Mathf.Abs(a), 80f, "The active leaf turned");
            Assert.AreEqual(-a, b, 0.5f, "The second leaf turned the other way on its own hinge");
            Assert.IsTrue(door.leaf.isTrigger && door.pairLeaf.isTrigger, "Open leaves do not block");
            Assert.AreEqual("Showroom", RoomAt(door.leaf.bounds.center));
            Assert.AreEqual("Showroom", RoomAt(door.pairLeaf.bounds.center));
            door.Close();
            yield return bot.Wait(0.8f);
            Assert.IsFalse(door.leaf.isTrigger || door.pairLeaf.isTrigger, "Shut, both leaves block");
        }

        // ---------------------------------------------------------------- alarm, power, police (GDD 13.2 to 13.5)

        [UnityTest]
        public IEnumerator Front_Door_Contact_Raises_A_Loud_Alarm_Lockdown_And_The_Shutter_Drops()
        {
            yield return Load(LevelPhase.Night);
            Off("Level/Security/Guard");
            CamerasOff();
            yield return null;
            Door door = At<Door>("Level/Doors/Front Door");
            door.Lock.Unlock(false);
            door.Open(door.Lock.outsidePoint);
            yield return null;
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current);
            Assert.AreEqual(AlarmKind.Loud, heist.Kind);
            StringAssert.Contains("Z1", heist.AlarmReason);
            Assert.IsTrue(heist.LockdownEngaged, "A loud alarm with power commands lockdown");
            Assert.IsTrue(At<Door>("Level/Doors/Strong Room Door").HeldShut, "The maglock holds the strong room door");
            Shutter shutter = Object.FindAnyObjectByType<Shutter>();
            yield return bot.Wait(3.2f);
            Assert.IsTrue(shutter.IsDown, "The shop window shutter is down in 3 s");
            Assert.IsNotNull(heist.Police);
            Assert.IsTrue(heist.Police.Alarmed, "The police clock runs");
        }

        [UnityTest]
        public IEnumerator Side_Door_Entry_Route_Gives_30_s_And_The_Code_Unsets_The_Panel()
        {
            yield return Load(LevelPhase.Night);
            Off("Level/Security/Guard");
            CamerasOff();
            yield return null;
            AlarmPanel panel = AlarmPanel.Instance;
            Door door = At<Door>("Level/Doors/Side Door");
            door.Lock.Unlock(false);
            door.Open(door.Lock.outsidePoint);
            yield return null;
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "The side door is the entry route: no alarm at once");
            Assert.Greater(panel.EntryDelayRemaining, 29f);
            Assert.LessOrEqual(panel.EntryDelayRemaining, 30f);
            yield return bot.Wait(10f);
            Assert.IsTrue(panel.Disarm("2481"), "The code from the closing checklist");
            Assert.IsFalse(panel.IsSet);
            yield return bot.Wait(25f);
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "Unset in time: no alarm");
            At<Door>("Level/Doors/Front Door").Lock.Unlock(false);
            At<Door>("Level/Doors/Front Door").Open(Vector3.zero);
            yield return null;
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "Unset: the front door contact is dead");
        }

        [UnityTest]
        public IEnumerator Side_Door_Without_The_Code_Alarms_After_30_s()
        {
            yield return Load(LevelPhase.Night);
            Off("Level/Security/Guard");
            CamerasOff();
            yield return null;
            Door door = At<Door>("Level/Doors/Side Door");
            door.Lock.Unlock(false);
            door.Open(door.Lock.outsidePoint);
            yield return bot.Wait(29f);
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
            yield return bot.Wait(1.5f);
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "The entry delay ran out");
            StringAssert.Contains("Z2", heist.AlarmReason);
        }

        // Route D: the power cut inside the side door's 30 s. The panel has no standby battery, so it dies with the mains:
        // the entry delay stands still, every zone and camera is dead, and no lockdown comes.
        [UnityTest]
        public IEnumerator Power_Cut_Inside_The_Entry_Delay_Kills_Zones_And_Cameras()
        {
            yield return Load(LevelPhase.Night);
            Off("Level/Security/Guard");
            yield return null;
            AlarmPanel panel = AlarmPanel.Instance;
            Door side = At<Door>("Level/Doors/Side Door");
            side.Lock.Unlock(false);
            side.Open(side.Lock.outsidePoint);
            yield return bot.Wait(20f);
            Object.FindAnyObjectByType<FuseBox>().Interact(bot.Player);
            Assert.IsFalse(heist.PowerOn);
            Assert.IsFalse(panel.Powered);
            yield return bot.Wait(20f);
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "The delay stood still without power");
            foreach (SecurityCamera c in Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude))
            {
                Assert.AreEqual(0f, c.Meter, c.name);
                Assert.IsFalse(c.beam.enabled, c.name + ": dead without power");
            }

            Door front = At<Door>("Level/Doors/Front Door");
            front.Lock.Unlock(false);
            front.Open(front.Lock.outsidePoint);
            yield return null;
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "The front door contact is dead without power");
            Assert.IsFalse(At<Door>("Level/Doors/Strong Room Door").HeldShut, "No lockdown without power");
        }

        // ---------------------------------------------------------------- the guard (GDD 13.6)

        [UnityTest]
        public IEnumerator Guard_Walks_His_Round_Up_To_The_Office_And_Back()
        {
            yield return Load(LevelPhase.Night);
            CamerasOff();
            Guard guard = At<Guard>("Level/Security/Guard");
            yield return Until(() => guard.transform.position.y > 3f, 90f, $"The guard upstairs (he is {guard.Current} at {guard.transform.position})");
            yield return Until(() => RoomAt(guard.transform.position + Vector3.up * 0.5f) == "Office", 90f, $"The guard in the office ({guard.transform.position})");
            yield return Until(() => guard.Laps >= 1, 120f, $"A full lap ({guard.transform.position})");
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "The player at the night start is never seen");
        }

        // The careless run: straight into the back hall and waiting there, where the rota says the guard passes every lap.
        [UnityTest]
        public IEnumerator Careless_Player_In_The_Back_Hall_Is_Caught_By_The_Guard()
        {
            yield return Load(LevelPhase.Night);
            CamerasOff();
            Guard guard = At<Guard>("Level/Security/Guard");
            bot.Player.Teleport(new Vector3(5.0f, 0.02f, 8.6f), 180f);
            yield return Until(() => heist.Current == HeistState.Phase.Ended, 150f, $"Caught (guard {guard.Current} at {guard.transform.position})");
            Assert.AreEqual(RunOutcome.Arrested, heist.Result);
            StringAssert.Contains("guard", heist.Outcome);
        }

        // ---------------------------------------------------------------- broken glass shows (lesson 17: a hole is visible)

        // The lighting pass: the baked bounce light loads with the phase, and switching the art's state (the dev walk's F2)
        // takes the probe scenario with it, both ways.
        [UnityTest]
        public IEnumerator Baked_Probe_Scenario_Follows_The_State_Both_Ways()
        {
            yield return Load(LevelPhase.Night);
            L1ArtLighting art = UnityEngine.Object.FindAnyObjectByType<L1ArtLighting>();
            if (art == null) Assert.Inconclusive("Built without the art (DRYRUN_L1_NO_ART=1)");
            // The probe system starts with the first rendered frame; a batch-mode run has no screen, so the player's camera
            // renders to a texture here, as the game renders to the screen.
            Camera view = bot.Player.cameraPivot.GetComponent<Camera>();
            var target = new RenderTexture(320, 180, 24);
            view.targetTexture = target;
            for (int i = 0; i < 120 && RenderProbe.ProbeState() == "no probe data"; i++) yield return null;
            if (RenderProbe.ProbeState() == "no probe data") Assert.Inconclusive("Built without the lighting bake (DRYRUN_L1_NO_BAKE=1)");
            StringAssert.EndsWith("/Night", RenderProbe.ProbeState(), "the night phase loads the Night probes");
            art.Apply(true);
            for (int i = 0; i < 5; i++) yield return null;
            StringAssert.EndsWith("/Day", RenderProbe.ProbeState(), "switching to day takes the Day probes (PhaseLighting must not pull it back)");
            art.Apply(false);
            for (int i = 0; i < 5; i++) yield return null;
            StringAssert.EndsWith("/Night", RenderProbe.ProbeState(), "and back to night");
            view.targetTexture = null;
            UnityEngine.Object.Destroy(target);
        }

        // The crowbar through the canal window and the shop window, and a tool through the basement pane: in each opening
        // the art's glass goes with the gameplay pane (GlassPane.art, Lock.glassArt; wired by the L1 art import).
        [UnityTest]
        public IEnumerator Broken_Panes_Leave_No_Art_Glass_In_The_Opening()
        {
            yield return Load(LevelPhase.Night);
            if (GameObject.Find("L1_Art") == null) Assert.Inconclusive("Built without the art (DRYRUN_L1_NO_ART=1)");
            L1Quiet.Mission();
            Inventory inventory = Inventory.Of(bot.Player);
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.Crowbar }));
            inventory.Equip(1);
            foreach (var (path, stand, yaw) in new[]
            {
                ("Level/Traversals/Shop Window (smash)/Pane", new Vector3(2.9f, 0.02f, -1.1f), 0f),
                ("Canal Pane", new Vector3(-2.3f, 0.02f, 4.55f), 90f),
            })
            {
                GlassPane pane = path.Contains("/") ? At<GlassPane>(path) : Object.FindObjectsByType<GlassPane>(FindObjectsInactive.Include).Single(p => p.name == path);
                Assert.IsNotEmpty(pane.art, $"{pane.name}: no art glass is wired to it");
                Assert.IsTrue(pane.art.All(r => r.enabled), $"{pane.name}: its art glass shows while whole");
                bot.Player.Teleport(stand, yaw);
                yield return bot.Wait(0.1f);
                yield return bot.Hold(pane.pane, inventory.Equipped.glazingSeconds + 0.3f);
                Assert.IsTrue(pane.Broken, $"{pane.name} did not break");
                Assert.IsTrue(pane.art.All(r => !r.enabled), $"{pane.name}: art glass still stands in the broken opening");
            }

            TraversalLink basement = At<TraversalLink>("Level/Traversals/Basement Window");
            Lock glazing = basement.barriers[1];
            Assert.IsNotEmpty(glazing.glassArt, "The basement pane has no art glass wired to it");
            glazing.Unlock(true, LockOpener.Tool);
            Assert.IsTrue(glazing.glassArt.All(r => !r.enabled), "Art glass still stands in the broken basement pane");
        }

        // With the art on, no grey-box debug colour shows in the jeweller or on its facades (the interior post volume's box,
        // grown by 0.5 m): every visible renderer there uses an art material, not one of L1Builder's flat L1_* colours.
        // People are left out: the night guard, the day people and the player are still capsules on the player layer.
        [UnityTest]
        public IEnumerator No_Greybox_Colour_Shows_In_The_Jeweller_With_The_Art_On([Values(LevelPhase.Day, LevelPhase.Night)] LevelPhase phase)
        {
            yield return Load(phase);
            if (GameObject.Find("L1_Art") == null) Assert.Inconclusive("Built without the art (DRYRUN_L1_NO_ART=1)");
            GameObject volume = GameObject.Find("L1_Art/InteriorVolume");
            Assert.IsNotNull(volume, "No interior volume: re-run the art import");
            Bounds jeweller = volume.GetComponent<Collider>().bounds;
            jeweller.Expand(1f);
            var debug = new List<string>();
            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            {
                if (!r.enabled || r.gameObject.layer == PlayerFactory.PlayerLayer || !jeweller.Intersects(r.bounds)) continue;
                if (r.GetComponentInParent<FirstPersonController>() != null || r.GetComponentInParent<Guard>() != null || r is ParticleSystemRenderer) continue;
                // The site-wide ground fill under the art's streets (it spans the whole block) is not a jeweller surface.
                if (r.bounds.size.x > 30f || r.bounds.size.z > 30f) continue;
                foreach (Material m in r.sharedMaterials)
                    if (m != null && m.name.StartsWith("L1_", System.StringComparison.Ordinal))
                    {
                        debug.Add($"{Path(r.transform)} ({m.name})");
                        break;
                    }
            }

            Assert.IsEmpty(debug, $"{debug.Count} grey-box renderers show: {string.Join("; ", debug.Take(25))}");
        }

        static string Path(Transform t) => t.parent == null ? t.name : Path(t.parent) + "/" + t.name;

        // The art door frames are narrower (1.0 m clear) than the kit opening: they carry no collider, so the grey-box
        // opening is the way through, for the player capsule (0.3 m) and the guard (agent 0.35 m) alike.
        [UnityTest]
        public IEnumerator Art_Door_Frames_Leave_The_Grey_Box_Opening_Clear()
        {
            yield return Load(LevelPhase.Night);
            L1Quiet.Mission();
            foreach (string name in new[] { "Front Door", "Side Door", "Fire Exit", "Canal Door" })
            {
                Door door = At<Door>("Level/Doors/" + name);
                door.Lock.Unlock(false);
                door.Open(door.Lock.insidePoint);
                yield return bot.Wait(0.6f);
                // The middle of the 1.1 m opening (the front door's active leaf is half of it).
                float hand = door.transform.InverseTransformPoint(door.leaf.transform.position).x < 0f ? -1f : 1f;
                Vector3 centre = door.transform.TransformPoint(new Vector3(hand * 0.53f, 0f, 0f));
                // The agent's body in the opening: 0.7 m wide, 1.7 m high, through the wall's thickness (where a frame stands).
                Quaternion turn = door.transform.rotation;
                Collider[] hits = Physics.OverlapBox(new Vector3(centre.x, door.transform.position.y + 1.0f, centre.z), new Vector3(0.35f, 0.85f, 0.12f), turn,
                    ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore);
                // The grey-box's own jambs are the opening (L1ShellTests walks every door); only art may not narrow it.
                Transform levelRoot = GameObject.Find("Level").transform;
                Collider[] art = hits.Where(h => !h.isTrigger && !h.transform.IsChildOf(levelRoot)).ToArray();
                Assert.IsEmpty(art, $"{name}: the way through is narrowed by art colliders {string.Join(", ", art.Select(h => Path(h.transform)))}");
            }
        }

        // ---------------------------------------------------------------- determinism (lesson 12)

        [UnityTest]
        public IEnumerator Two_Nights_From_The_Same_Start_Run_The_Same()
        {
            var runs = new List<(Vector3 guard, float yaw)>();
            for (int run = 0; run < 2; run++)
            {
                yield return Load(LevelPhase.Night);
                yield return bot.Wait(15f);
                Guard guard = At<Guard>("Level/Security/Guard");
                SecurityCamera camera = At<SecurityCamera>("Level/Security/Camera Showroom");
                runs.Add((guard.transform.position, camera.head.eulerAngles.y));
            }

            Assert.Less(Vector3.Distance(runs[0].guard, runs[1].guard), 0.01f, $"Guard {runs[0].guard} against {runs[1].guard}");
            Assert.AreEqual(runs[0].yaw, runs[1].yaw, 0.01f, "The camera sweep");
        }
    }
}
