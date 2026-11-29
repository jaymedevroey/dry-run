using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Text.RegularExpressions;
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
    // M3.02 day and night states of one scene, M3.06 plan to mission parameters.
    public class SessionTests
    {
        static readonly Vector3 LevelSpawn = new Vector3(5f, 0.02f, -3f);
        static readonly Vector3 StrongRoomCone = new Vector3(8.3f, 0.02f, 12.4f);
        static readonly Vector3 ShowroomFloor = new Vector3(5f, 0.02f, 1.5f);
        static readonly Vector3 VanStand = new Vector3(11.2f, 0.02f, -4.5f);
        static readonly Vector3 WatchBoxStand = new Vector3(8.4f, 0.02f, 10.2f);

        const string EntryId = "test/entry";
        const string SpotId = "test/getaway";
        const string NoteId = "test/note";
        static readonly Vector3 EntrySpawn = new Vector3(2f, 0.02f, -4f);
        const float EntryYaw = 90f;
        static readonly Vector3 VanSpot = new Vector3(6f, 0f, -6.5f);
        const float VanYaw = 90f;

        // Staged into every load of the level while set: runs after Awake and OnEnable, before any Start.
        Action staging;

        [SetUp]
        public void SetUp()
        {
            Time.captureFramerate = 50;
            SceneManager.sceneLoaded += OnSceneLoaded;
        }

        [TearDown]
        public void TearDown()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            staging = null;
            Time.captureFramerate = 0;
        }

        void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (scene.name == Session.Level) staging?.Invoke();
        }

        // M3.02 phases

        [UnityTest]
        public IEnumerator Phase_Groups_Exist_In_Their_Own_Phase_Only()
        {
            foreach (LevelPhase loaded in Phases)
            {
                Session.Begin(loaded);
                yield return Load();
                foreach (LevelPhase group in Phases)
                {
                    AwakeProbe.Woken = 0;
                    var root = new GameObject("Group " + group);
                    root.SetActive(false);
                    root.AddComponent<PhaseGroup>().phase = group;
                    var probe = new GameObject("Probe");
                    probe.transform.SetParent(root.transform, false);
                    probe.AddComponent<AwakeProbe>();
                    Assert.AreEqual(0, AwakeProbe.Woken, "Control: nothing woke before the group was switched on");
                    root.SetActive(true);

                    bool expected = group == loaded;
                    Assert.AreEqual(expected, root.activeSelf, $"A {group} group in the {loaded} phase");
                    Assert.AreEqual(expected ? 1 : 0, AwakeProbe.Woken, $"Children of a {group} group must not wake in the {loaded} phase");
                }
            }
        }

        [UnityTest]
        public IEnumerator Recon_Exists_By_Day_Only()
        {
            foreach (LevelPhase phase in Phases)
            {
                Session.Begin(phase);
                yield return Load();
                int count = UnityEngine.Object.FindObjectsByType<Recon>(FindObjectsInactive.Include).Length;
                Assert.AreEqual(phase == LevelPhase.Day ? 1 : 0, count, "Recons in the " + phase + " phase");
                Assert.AreEqual(phase == LevelPhase.Day, Recon.Instance != null);
                if (phase == LevelPhase.Day) Assert.AreEqual(Recon.State.Visiting, Recon.Instance.Current);
            }
        }

        [UnityTest]
        public IEnumerator Day_Has_No_Alarm_And_No_Loadout_Screen()
        {
            Session.Begin(LevelPhase.Day);
            yield return Load();
            FirstPersonController player = Player();
            Assert.IsInstanceOf<KeyboardMouseInput>(player.InputSource, "Control: the scene starts on the keyboard source");
            Assert.IsFalse(player.GetComponent<LoadoutScreen>().IsOpen, "The day visit has no loadout screen");
            Assert.IsFalse(player.Frozen);

            HeistState heist = HeistState.Instance;
            heist.RaiseAlarm("test");
            yield return null;
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "Nothing raises an alarm by day");
            AssertNoPolice(heist);
        }

        [UnityTest]
        public IEnumerator Planning_Runs_Nothing_Of_The_Mission()
        {
            Session.Begin(LevelPhase.Planning);
            staging = StageNightGuard;
            yield return Load();
            FirstPersonController player = Player();
            HeistState heist = HeistState.Instance;
            Assert.IsTrue(player.Frozen, "The player is frozen behind the plan board");
            Assert.IsNull(Recon.Instance);
            Assert.IsFalse(player.GetComponent<LoadoutScreen>().IsOpen);
            Assert.IsFalse(player.GetComponent<Hud>().ShowsGameplay);
            Assert.IsFalse(player.GetComponent<Observer>().enabled, "Nothing is learned at the plan board");

            var bot = new Bot(player);
            player.Teleport(StrongRoomCone, 90f);
            Vector3 start = player.transform.position;
            bot.Input.frame.move = Vector2.up;
            var cameras = UnityEngine.Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude);
            Assert.AreEqual(3, cameras.Length, "Control: the cameras are in the scene");
            float peak = 0f;
            for (float t = 0f; t < cameras[0].period + 1f; t += Time.deltaTime)
            {
                yield return null;
                foreach (SecurityCamera camera in cameras) peak = Mathf.Max(peak, camera.Meter);
            }

            Assert.AreEqual(0f, peak, "No camera watches in the Planning phase");
            Assert.Less(Vector3.Distance(start, player.transform.position), 0.05f, "The player does not move in the Planning phase");
            heist.RaiseAlarm("test");
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
            AssertNoPolice(heist);
        }

        // GDD 13.5: the police exist only at night; by day and at the plan board nothing of them runs.
        static void AssertNoPolice(HeistState heist)
        {
            Assert.IsNull(heist.Police, "No PoliceResponse outside the night");
            Assert.IsNull(UnityEngine.Object.FindAnyObjectByType<PoliceResponse>(FindObjectsInactive.Include));
            Assert.AreEqual(AlertLevel.Unaware, heist.Alert);
        }

        // M3.02 cameras by day

        [UnityTest]
        public IEnumerator Camera_By_Day_Warns_In_A_Staff_Zone()
        {
            yield return StartDay(ZoneAccess.Staff);
            Recon recon = Recon.Instance;
            Hud hud = Player().GetComponent<Hud>();
            yield return WaitUntil(() => recon.Current != Recon.State.Visiting, 20f, "the camera to make the player out");

            Assert.AreEqual(Recon.State.Warned, recon.Current);
            Assert.AreEqual("Camera Strong Room", recon.LastWitness);
            Assert.Greater(recon.WarnTimer, 9f);
            Assert.AreEqual(HeistState.Phase.Stealth, HeistState.Instance.Current, "A camera by day raises no alarm");
            Assert.AreEqual(0, Session.Heat);
            yield return null;
            Assert.AreEqual("Staff only", hud.ZoneLabel);
            StringAssert.Contains("Camera Strong Room", hud.WarningLine);
            StringAssert.Contains(Mathf.CeilToInt(recon.WarnTimer) + " s", hud.WarningLine);
        }

        [UnityTest]
        public IEnumerator Camera_By_Day_Ejects_In_A_Secure_Zone_Adding_Heat_And_The_Board_Loads_With_Intel_Kept()
        {
            yield return StartDay(ZoneAccess.Secure);
            IntelRecord learned = LearnSomething();
            Intel intel = Session.Intel;
            Recon recon = Recon.Instance;
            HeistState day = HeistState.Instance;
            yield return WaitUntil(() => recon.Current != Recon.State.Visiting, 20f, "the camera to make the player out");

            Assert.AreEqual(Recon.State.Ejected, recon.Current, "A secure zone throws the player out at once");
            Assert.AreEqual(1, Session.Heat);
            yield return null;
            Assert.IsTrue(Player().Frozen, "The visit is over");
            Assert.AreEqual("Restricted", Player().GetComponent<Hud>().ZoneLabel);
            Assert.Greater(day.ReconOutcomeTimer, 0f, "The outcome is shown before the board loads");

            yield return WaitUntil(() => HeistState.Instance != null && HeistState.Instance != day, day.reconOutcomeSeconds + 2f, "the plan board");
            yield return null;
            Assert.AreEqual(LevelPhase.Planning, Session.Phase);
            Assert.AreSame(intel, Session.Intel);
            Assert.IsTrue(Session.Intel.Knows(learned.id), "Intel is kept when thrown out");
            Assert.AreEqual(1, Session.Heat);
            Assert.IsNull(Recon.Instance);
            Assert.IsTrue(Player().Frozen);
        }

        [UnityTest]
        public IEnumerator Camera_By_Day_Does_Nothing_In_A_Public_Zone()
        {
            yield return StartDay(ZoneAccess.Public);
            SecurityCamera camera = GameObject.Find("Level/Security/Camera Strong Room").GetComponent<SecurityCamera>();
            // GDD 12: in a public zone he is seen by nothing, so the camera builds no meter on him (M6-start-capture).
            // Control: it had him in view for longer than its time to detect at any range (2.5 s).
            float inView = 0f, highest = 0f;
            for (float t = 0f; t < 20f && inView < 3f; t += Time.deltaTime)
            {
                if (Sight.CanSee(camera.head.position, camera.head.forward, camera.fov, camera.range, Player(), out _)) inView += Time.deltaTime;
                highest = Mathf.Max(highest, camera.Meter);
                yield return null;
            }

            Assert.GreaterOrEqual(inView, 3f, "Control: the camera had the player in view");
            Assert.AreEqual(0f, highest, "The camera built a meter on a player in a public zone");

            Assert.AreEqual(Recon.State.Visiting, Recon.Instance.Current, "Being seen in a public zone is nothing");
            Assert.AreEqual(HeistState.Phase.Stealth, HeistState.Instance.Current);
            Assert.AreEqual(0, Session.Heat);
            Assert.AreEqual("Public", Player().GetComponent<Hud>().ZoneLabel);
            Assert.IsNull(Player().GetComponent<Hud>().WarningLine);
        }

        // M3.02 the customer

        [UnityTest]
        public IEnumerator Loot_Cannot_Be_Taken_By_Day()
        {
            yield return StartDay(ZoneAccess.Public, security: false);
            var bot = new Bot(Player());
            Loot box = FindLoot("watch box", 10.2f);
            bot.Player.Teleport(WatchBoxStand, 270f);
            yield return Wait(0.2f);
            Interactor interactor = bot.Player.GetComponent<Interactor>();
            bot.LookAt(box.GetComponent<Collider>().bounds.center);
            yield return null;
            yield return null;
            Assert.AreSame(box, interactor.Current, "Control: the bot aims at the loot");
            Assert.IsNull(interactor.Prompt, "Loot shows no prompt by day");
            yield return bot.Interact(box.GetComponent<Collider>());

            Assert.IsTrue(box.gameObject.activeSelf, "Loot cannot be taken by day");
            Assert.AreEqual(0, HeistState.Instance.Loot);
            Assert.AreEqual(0f, Inventory.Of(bot.Player).Load);
        }

        [UnityTest]
        public IEnumerator Nothing_But_Doors_Works_For_The_Customer()
        {
            yield return StartDay(ZoneAccess.Public, security: false);
            FirstPersonController player = Player();
            Inventory inventory = Inventory.Of(player);
            HeistState heist = HeistState.Instance;

            var interactables = new List<IInteractable>();
            interactables.AddRange(UnityEngine.Object.FindObjectsByType<Loot>(FindObjectsInactive.Include));
            interactables.AddRange(UnityEngine.Object.FindObjectsByType<KeyCard>(FindObjectsInactive.Include));
            interactables.AddRange(UnityEngine.Object.FindObjectsByType<SafeCodeNote>(FindObjectsInactive.Include));
            interactables.AddRange(UnityEngine.Object.FindObjectsByType<Pickpocket>(FindObjectsInactive.Include));
            interactables.AddRange(UnityEngine.Object.FindObjectsByType<Safe>(FindObjectsInactive.Include));
            interactables.AddRange(UnityEngine.Object.FindObjectsByType<FuseBox>(FindObjectsInactive.Include));
            Assert.GreaterOrEqual(interactables.Count, 12, "Control: loot, cards, the note, the pickpocket, the safe and the fuse box");

            foreach (IInteractable item in interactables)
            {
                Assert.IsNull(item.Prompt(player), item + " shows a prompt by day");
                item.Interact(player);
            }

            foreach (Loot loot in UnityEngine.Object.FindObjectsByType<Loot>(FindObjectsInactive.Include))
                Assert.AreEqual(loot.GetComponentInParent<Safe>() == null && !IsSafeContent(loot), loot.gameObject.activeSelf, loot.name);
            Assert.AreEqual(0, heist.Loot);
            Assert.AreEqual(0, inventory.KeyLevel, "No key card by day");
            Assert.IsFalse(inventory.KnowsSafeCode, "The note is learned by looking, not taken");
            Assert.IsTrue(heist.PowerOn, "The fuse box does nothing by day");
            foreach (Safe safe in UnityEngine.Object.FindObjectsByType<Safe>(FindObjectsInactive.Include))
            {
                Assert.IsFalse(safe.IsOpen);
                inventory.SetLoadout(new[] { ToolId.Drill });
                Assert.IsFalse(safe.CanHold(player, out _, out _), "No drilling by day");
            }

            // Tools do nothing on a locked door; the door itself still works (the front door is open by day).
            inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Crowbar });
            Door locked = null, front = null;
            foreach (Door door in UnityEngine.Object.FindObjectsByType<Door>(FindObjectsInactive.Exclude))
            {
                if (door.Lock == null) continue;
                if (door.Lock.openByDay) front = door;
                else if (door.IsLocked && !door.Lock.glazing && door.Lock.tier <= 2 && !door.Lock.OpensFromInside(OutsideOf(door))) locked = door;
            }

            Assert.IsNotNull(locked, "Control: a locked door");
            player.Teleport(OutsideOf(locked), 0f);
            Assert.IsFalse(locked.CanHold(player, out _, out string holdPrompt), "No lock picking by day: " + holdPrompt);
            Session.Phase = LevelPhase.Night;
            bool atNight = locked.CanHold(player, out _, out _);
            Session.Phase = LevelPhase.Day;
            Assert.IsTrue(atNight, "Control: the same tool on the same door works at night");
            if (front != null)
            {
                Assert.IsFalse(front.IsLocked, "The front door is open by day");
                front.Interact(player);
                Assert.IsTrue(front.IsOpen, "Doors still work by day");
            }

            yield return null;
        }

        [UnityTest]
        public IEnumerator Leaving_By_The_Van_Ends_The_Visit_And_Loads_The_Board_With_Intel_Kept()
        {
            yield return StartDay(ZoneAccess.Public, security: false);
            IntelRecord learned = LearnSomething();
            Intel intel = Session.Intel;
            HeistState day = HeistState.Instance;
            var bot = new Bot(Player());
            bot.Player.Teleport(VanStand, 90f);
            yield return Wait(0.2f);
            yield return bot.Interact(Van());

            Assert.AreEqual(Recon.State.Left, Recon.Instance.Current);
            Assert.IsTrue(bot.Player.Frozen);
            yield return null;
            Assert.AreEqual(LevelPhase.Day, Session.Phase, "The outcome stays on screen for a moment");

            yield return WaitUntil(() => HeistState.Instance != null && HeistState.Instance != day, day.reconOutcomeSeconds + 2f, "the plan board");
            Assert.AreEqual(LevelPhase.Planning, Session.Phase);
            Assert.AreSame(intel, Session.Intel);
            Assert.IsTrue(Session.Intel.Knows(learned.id), "Intel is kept when leaving");
            Assert.AreEqual(0, Session.Heat, "Leaving costs no heat");
        }

        [UnityTest]
        public IEnumerator Van_Reads_Leave_By_Day()
        {
            yield return StartDay(ZoneAccess.Public, security: false);
            var bot = new Bot(Player());
            bot.Player.Teleport(VanStand, 90f);
            yield return Wait(0.2f);
            bot.LookAt(Van().bounds.center);
            yield return null;
            yield return null;
            Assert.AreEqual("Leave", bot.Player.GetComponent<Interactor>().Prompt);
        }

        // M3.02 HUD

        [UnityTest]
        public IEnumerator Hud_Learned_Line_Follows_Session_Intel_Across_Begin_And_Reloads_Without_Leaking()
        {
            Session.Begin(LevelPhase.Day);
            yield return Load();
            Intel first = Session.Intel;
            Hud hud = Player().GetComponent<Hud>();
            Assert.AreSame(first, hud.ListeningTo);
            Assert.AreEqual(1, HudHandlers(first));

            Session.Begin(LevelPhase.Day);
            Intel second = Session.Intel;
            yield return null;
            Assert.AreSame(second, hud.ListeningTo, "The HUD follows a replaced Session.Intel");
            Assert.AreEqual(0, HudHandlers(first), "The old store keeps no HUD handler");
            Assert.AreEqual(1, HudHandlers(second));

            second.Learn(new IntelRecord { id = "test/subject", kind = IntelKind.Camera, label = "Test camera" });
            Assert.AreEqual("Learned: Test camera", hud.LearnedLine);

            for (int i = 0; i < 3; i++)
            {
                HeistState before = HeistState.Instance;
                Session.Load(LevelPhase.Day);
                yield return WaitUntil(() => HeistState.Instance != null && HeistState.Instance != before, 3f, "the reload");
                yield return null;
                Assert.AreEqual(1, HudHandlers(second), "Handlers after reload " + (i + 1));
            }

            hud = Player().GetComponent<Hud>();
            Player().GetComponent<Observer>().enabled = false;   // or the street he stands in is learned mid-test
            Assert.AreSame(second, hud.ListeningTo);
            Assert.IsNull(hud.LearnedLine);
            second.Learn(new IntelRecord { id = "test/other", kind = IntelKind.Loot, label = "Test loot" });
            Assert.AreEqual("Learned: Test loot", hud.LearnedLine);
            yield return Wait(hud.learnedSeconds + 0.2f);
            Assert.IsNull(hud.LearnedLine, "The Learned line is short-lived");
        }

        // M3.06 plan to night

        [UnityTest]
        public IEnumerator Night_From_A_Plan_Spawns_At_The_Entry_With_The_Loadout_And_The_Van_At_The_Spot()
        {
            Session.Begin(LevelPhase.Night);
            Session.Plan = TestPlan();
            staging = StagePlanTargets;
            yield return Load();

            FirstPersonController player = Player();
            Assert.Less(Flat(player.transform.position, EntrySpawn), 0.05f, "The night starts at the planned entry");
            Assert.Greater(Flat(player.transform.position, LevelSpawn), 1f, "Control: not the level spawn");
            Assert.AreEqual(EntryYaw, player.Yaw, 0.01f);

            Assert.AreEqual(Session.Plan.loadout, Ids(Inventory.Of(player)));
            Assert.IsTrue(HeistState.Instance.LoadoutFromPlan);
            Assert.IsInstanceOf<KeyboardMouseInput>(player.InputSource, "Control: the screen would open for the keyboard source");
            Assert.IsFalse(player.GetComponent<LoadoutScreen>().IsOpen, "A plan skips the loadout screen");
            Assert.IsFalse(player.Frozen);

            Collider van = Van();
            Assert.Less(Flat(van.bounds.center, VanSpot), 0.05f, "The van waits at the planned spot");
            Assert.AreEqual(VanSpot.y, van.bounds.min.y, 0.01f, "The van stands on the ground");
            Assert.AreEqual(VanYaw, van.transform.eulerAngles.y, 0.01f);
            Assert.IsFalse(Inventory.Of(player).KnowsSafeCode, "Control: the note was never read");
        }

        [UnityTest]
        public IEnumerator Night_Knows_The_Safe_Code_When_The_Note_Was_Read_By_Day()
        {
            Session.Begin(LevelPhase.Night);
            Session.Plan = TestPlan();
            Session.Intel.Learn(new IntelRecord { id = NoteId, kind = IntelKind.Note, label = "Safe code note" });
            staging = StagePlanTargets;
            yield return Load();

            FirstPersonController player = Player();
            Assert.IsTrue(Inventory.Of(player).KnowsSafeCode, "The code read by day is known at night");
            Safe safe = UnityEngine.Object.FindAnyObjectByType<Safe>(FindObjectsInactive.Include);
            Assert.IsFalse(safe.CanHold(player, out _, out _), "With the code there is nothing to drill");
            safe.Interact(player);
            Assert.IsTrue(safe.IsOpen, "The safe opens with the code, without the note");
        }

        [UnityTest]
        public IEnumerator Plan_Naming_Ids_Not_In_The_Scene_Is_An_Error_And_Falls_Back_To_The_Level()
        {
            Session.Begin(LevelPhase.Night);
            Session.Plan = TestPlan();
            Session.Plan.entryId = "missing/entry";
            Session.Plan.getawayId = "missing/getaway";
            staging = StagePlanTargets;
            Vector3 levelVan = Vector3.zero;
            staging += () => levelVan = Van().bounds.center;
            LogAssert.Expect(LogType.Error, new Regex("entry 'missing/entry'"));
            LogAssert.Expect(LogType.Error, new Regex("getaway spot 'missing/getaway'"));
            yield return Load();

            FirstPersonController player = Player();
            Assert.Less(Flat(player.transform.position, LevelSpawn), 0.05f, "An unknown entry falls back to the level spawn");
            Assert.Less(Vector3.Distance(Van().bounds.center, levelVan), 0.01f, "An unknown spot leaves the van where the level put it");
            Assert.AreEqual(Session.Plan.loadout, Ids(Inventory.Of(player)), "The rest of the plan still applies");
        }

        [UnityTest]
        public IEnumerator End_Screen_P_Goes_To_The_Board_And_R_Retries_The_Night_With_The_Same_Plan()
        {
            Session.Begin(LevelPhase.Night);
            Plan plan = TestPlan();
            Session.Plan = plan;
            staging = StagePlanTargets;
            yield return Load();

            // P on the end screen: the plan board, plan kept.
            HeistState night = HeistState.Instance;
            var bot = new Bot(Player());
            bot.Input.frame.plan = true;
            yield return Wait(0.2f);
            Assert.AreSame(night, HeistState.Instance, "Control: P does nothing while the run goes on");
            night.Leave();
            yield return null;
            bot.Input.frame.plan = true;
            yield return WaitUntil(() => HeistState.Instance != null && HeistState.Instance != night, 3f, "the plan board");
            yield return null;
            Assert.AreEqual(LevelPhase.Planning, Session.Phase);
            Assert.AreSame(plan, Session.Plan);

            // The board starts the night; R on its end screen retries the same plan.
            HeistState board = HeistState.Instance;
            Session.Load(LevelPhase.Night);
            yield return WaitUntil(() => HeistState.Instance != null && HeistState.Instance != board, 3f, "the night");
            yield return null;
            night = HeistState.Instance;
            bot = new Bot(Player());
            Inventory.Of(bot.Player).SetLoadout(new ToolId[0]);
            bot.Player.Teleport(LevelSpawn, 0f);
            night.Fail("test");
            yield return null;
            bot.Input.frame.restart = true;
            yield return WaitUntil(() => HeistState.Instance != null && HeistState.Instance != night, 3f, "the retry");
            yield return null;

            FirstPersonController player = Player();
            Assert.AreEqual(LevelPhase.Night, Session.Phase);
            Assert.AreSame(plan, Session.Plan);
            Assert.AreEqual(HeistState.Phase.Stealth, HeistState.Instance.Current);
            Assert.Less(Flat(player.transform.position, EntrySpawn), 0.05f, "The retry starts at the planned entry again");
            Assert.AreEqual(plan.loadout, Ids(Inventory.Of(player)), "The retry has the planned loadout again");
            Assert.IsFalse(player.GetComponent<LoadoutScreen>().IsOpen);
            Assert.IsFalse(player.Frozen);
        }

        // M3.02 lighting

        [UnityTest]
        public IEnumerator Phase_Lighting_Applies_The_Day_Or_Night_Set_At_Load()
        {
            foreach (LevelPhase phase in Phases)
            {
                Session.Begin(phase);
                PhaseLighting lighting = null;
                staging = () => lighting = StageLighting();
                yield return Load();

                bool day = phase == LevelPhase.Day;
                Assert.AreEqual(day ? lighting.daySunIntensity : lighting.nightSunIntensity, lighting.sun.intensity, 1e-4f, phase.ToString());
                AssertColor(day ? lighting.dayAmbient : lighting.nightAmbient, RenderSettings.ambientLight, "Ambient in the " + phase + " phase");
                AssertColor(day ? lighting.daySky : lighting.nightSky, Player().GetComponentInChildren<Camera>().backgroundColor, "Sky in the " + phase + " phase");
                Assert.AreEqual(day, lighting.dayOnly[0].enabled, "Day-only light in the " + phase + " phase");
                Assert.AreEqual(!day, lighting.nightOnly[0].enabled, "Night-only light in the " + phase + " phase");
                Assert.AreEqual(day ? PhaseLighting.DayScenario : PhaseLighting.NightScenario, lighting.Scenario, "Probe scenario in the " + phase + " phase");
                // The volume types live in the render pipeline assemblies, which this test assembly does not reference.
                object expected = typeof(PhaseLighting).GetField(day ? "dayProfile" : "nightProfile").GetValue(lighting);
                Assert.IsNotNull(expected, "Profile for the " + phase + " phase");
                Assert.AreSame(expected, typeof(PhaseLighting).GetProperty("ActiveProfile").GetValue(lighting), "Post profile in the " + phase + " phase");
            }
        }

        // Helpers

        static readonly LevelPhase[] Phases = { LevelPhase.Day, LevelPhase.Planning, LevelPhase.Night };

        public sealed class AwakeProbe : MonoBehaviour
        {
            public static int Woken;
            void Awake() => Woken++;
        }

        static IEnumerator Load()
        {
            SceneManager.LoadScene(Session.Level);
            yield return null;
            yield return null;
        }

        // A day visit with the player in the strong room camera's cone, the strong room set to the given zone and
        // every other room public; the night guard and the day people out of the way.
        IEnumerator StartDay(ZoneAccess strongRoom, bool security = true)
        {
            Session.Begin(LevelPhase.Day);
            staging = StageNightGuard;
            staging += () =>
            {
                foreach (Civilian civilian in UnityEngine.Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude))
                    civilian.gameObject.SetActive(false);
            };
            yield return Load();
            foreach (RoomVolume room in RoomVolume.All) room.access = ZoneAccess.Public;
            RoomVolume strong = RoomVolume.Find("Strong Room");
            Assert.IsNotNull(strong);
            strong.access = strongRoom;
            if (!security) GameObject.Find("Level/Security").SetActive(false);

            FirstPersonController player = Player();
            player.Teleport(security ? StrongRoomCone : ShowroomFloor, 90f);
            yield return null;
            if (security) Assert.AreSame(strong, RoomVolume.At(player.transform.position), "Control: the player stands in the strong room");
        }

        // What the level package does in M3.08: the night guard lives in the Night phase only.
        static void StageNightGuard()
        {
            GameObject guard = GameObject.Find("Level/Security/Guard");
            if (guard != null && guard.GetComponent<PhaseGroup>() == null) guard.AddComponent<PhaseGroup>().phase = LevelPhase.Night;
        }

        static void StagePlanTargets()
        {
            var entry = new GameObject("Test Entry");
            Subject(entry, EntryId, IntelKind.Entry);
            var point = entry.AddComponent<EntryPoint>();
            point.spawn = EntrySpawn;
            point.yaw = EntryYaw;

            var spot = new GameObject("Test Getaway Spot");
            Subject(spot, SpotId, IntelKind.Getaway);
            var getaway = spot.AddComponent<GetawaySpot>();
            getaway.vanPosition = VanSpot;
            getaway.vanYaw = VanYaw;

            SafeCodeNote note = UnityEngine.Object.FindAnyObjectByType<SafeCodeNote>(FindObjectsInactive.Include);
            Subject(note.gameObject, NoteId, IntelKind.Note);
        }

        static void Subject(GameObject on, string id, IntelKind kind)
        {
            IntelSubject subject = on.GetComponent<IntelSubject>();
            if (subject == null) subject = on.AddComponent<IntelSubject>();
            subject.id = id;
            subject.kind = kind;
            subject.label = on.name;
        }

        static PhaseLighting StageLighting()
        {
            var root = new GameObject("Test Lighting");
            root.SetActive(false);
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.transform.SetParent(root.transform, false);
            var dayLamp = new GameObject("Day Lamp").AddComponent<Light>();
            dayLamp.transform.SetParent(root.transform, false);
            var nightLamp = new GameObject("Night Lamp").AddComponent<Light>();
            nightLamp.transform.SetParent(root.transform, false);
            var lighting = root.AddComponent<PhaseLighting>();
            lighting.sun = sun;
            lighting.daySunIntensity = 1.3f;
            lighting.nightSunIntensity = 0.07f;
            lighting.dayAmbient = new Color(0.5f, 0.6f, 0.7f);
            lighting.nightAmbient = new Color(0.05f, 0.06f, 0.1f);
            lighting.daySky = new Color(0.6f, 0.7f, 0.8f);
            lighting.nightSky = new Color(0.01f, 0.02f, 0.04f);
            lighting.dayOnly = new[] { dayLamp };
            lighting.nightOnly = new[] { nightLamp };
            Type volume = Type.GetType("UnityEngine.Rendering.Volume, Unity.RenderPipelines.Core.Runtime");
            Type profile = Type.GetType("UnityEngine.Rendering.VolumeProfile, Unity.RenderPipelines.Core.Runtime");
            typeof(PhaseLighting).GetField("volume").SetValue(lighting, root.AddComponent(volume));
            typeof(PhaseLighting).GetField("dayProfile").SetValue(lighting, ScriptableObject.CreateInstance(profile));
            typeof(PhaseLighting).GetField("nightProfile").SetValue(lighting, ScriptableObject.CreateInstance(profile));
            root.SetActive(true);
            return lighting;
        }

        static Plan TestPlan() => new Plan
        {
            entryId = EntryId,
            getawayId = SpotId,
            loadout = new List<ToolId> { ToolId.LockPick, ToolId.Crowbar },
        };

        static IntelRecord LearnSomething()
        {
            var record = new IntelRecord { id = "test/learned", kind = IntelKind.Room, label = "Test room" };
            Assert.IsTrue(Session.Intel.Learn(record));
            return record;
        }

        static int HudHandlers(Intel intel)
        {
            FieldInfo field = typeof(Intel).GetField("Learned", BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.IsNotNull(field, "Intel.Learned backing field");
            var handlers = (Delegate)field.GetValue(intel);
            if (handlers == null) return 0;
            int count = 0;
            foreach (Delegate handler in handlers.GetInvocationList())
                if (handler.Target is Hud) count++;
            return count;
        }

        static List<ToolId> Ids(Inventory inventory)
        {
            var ids = new List<ToolId>();
            foreach (ToolDef tool in inventory.Loadout) ids.Add(tool.id);
            return ids;
        }

        static bool IsSafeContent(Loot loot)
        {
            foreach (Safe safe in UnityEngine.Object.FindObjectsByType<Safe>(FindObjectsInactive.Include))
                if (safe.contents != null && Array.IndexOf(safe.contents, loot.gameObject) >= 0) return true;
            return false;
        }

        static Loot FindLoot(string label, float z)
        {
            foreach (Loot loot in UnityEngine.Object.FindObjectsByType<Loot>(FindObjectsInactive.Exclude))
                if (loot.label == label && Mathf.Abs(loot.transform.position.z - z) < 0.3f) return loot;
            Assert.Fail($"No {label} at z {z}");
            return null;
        }

        static Vector3 OutsideOf(Door door)
        {
            Vector3 outside = door.Lock.oneSided ? door.Lock.outsidePoint : door.DoorwayCenter + door.transform.forward;
            outside.y = door.transform.position.y + 0.02f;
            return outside;
        }

        static Collider Van() => UnityEngine.Object.FindAnyObjectByType<Getaway>(FindObjectsInactive.Include).GetComponent<Collider>();

        static FirstPersonController Player() => GameObject.Find("Player").GetComponent<FirstPersonController>();

        static void AssertColor(Color expected, Color actual, string what)
        {
            Assert.Less(Mathf.Abs(expected.r - actual.r) + Mathf.Abs(expected.g - actual.g) + Mathf.Abs(expected.b - actual.b), 0.003f,
                $"{what}: expected {expected}, got {actual}");
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }

        static IEnumerator Wait(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime) yield return null;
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
