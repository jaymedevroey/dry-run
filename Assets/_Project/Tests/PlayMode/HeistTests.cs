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
    public class HeistTests
    {
        static readonly string[] Cameras = { "Camera Showroom", "Camera Corridor", "Camera Strong Room" };

        // Four metres down the middle of the showroom camera's sweep, and the same for the strong room camera.
        static readonly Vector3 ShowroomCone = new Vector3(6.67f, 0.02f, 3.67f);
        static readonly Vector3 StrongRoomCone = new Vector3(8.3f, 0.02f, 12.4f);
        // In front of the open safe in the strong room camera's cone: since batch 05 the trays lie on the safe's middle shelf,
        // reached through its door only (from StrongRoomCone its side wall is in the way).
        static readonly Vector3 SafeFront = new Vector3(8.3f, 0.02f, 12.95f);
        static readonly Vector3 VanStand = new Vector3(11.2f, 0.02f, -4.5f);
        static readonly Vector3 UtilityStand = new Vector3(9f, -2.58f, 11.3f);

        Bot bot;
        HeistState heist;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            TestWorld.UnlockAll();
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            heist = HeistState.Instance;
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        // The scene starts on the keyboard source, so the loadout screen opens before a test can swap the input in.
        [UnityTest]
        public IEnumerator Loadout_Screen_Holds_The_Keyboard_Player_And_Yields_To_Scripted_Input()
        {
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            var player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            var screen = player.GetComponent<LoadoutScreen>();
            Assert.IsTrue(screen.IsOpen, "Control: the loadout screen must open for the keyboard source");
            Assert.IsTrue(player.Frozen, "The player must not move behind the loadout screen");

            var scripted = new Bot(player);
            yield return null;
            Assert.IsFalse(screen.IsOpen, "A scripted source must close the loadout screen");
            Assert.IsFalse(player.Frozen);

            Vector3 start = player.transform.position;
            scripted.Input.frame.move = Vector2.up;
            yield return scripted.Wait(0.5f);
            Assert.Greater(Vector3.Distance(start, player.transform.position), 0.5f, "The player must move once the screen is gone");
        }

        [UnityTest]
        public IEnumerator Scene_Is_Wired_For_The_Heist()
        {
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
            // M4: the police are the stage clock on the HeistState object, not a timer (GDD 13.5).
            PoliceResponse police = heist.GetComponent<PoliceResponse>();
            Assert.IsNotNull(police, "PoliceResponse must sit on the HeistState object at night");
            Assert.AreSame(police, heist.Police);
            Assert.AreEqual(0, police.Stage, "No officers before an alarm");
            Assert.AreEqual(55000, heist.lootTotal, "GDD 13.11: L1 take is 53,500 + the 1,500 window piece = 55,000");
            Assert.AreEqual(8, LootItems().Count);
            Assert.IsNotNull(LootItems().Find(l => l.label == "display watch" && l.value == 1500), "The window display watch");
            int sum = 0;
            foreach (Loot loot in LootItems()) sum += loot.value;
            Assert.AreEqual(heist.lootTotal, sum);
            Assert.AreEqual(3, Cameras.Length);
            foreach (string name in Cameras) Assert.IsNotNull(Camera(name), name);
            Assert.IsNotNull(GameObject.Find("Level/Security/Guard"));
            Assert.IsNotNull(GameObject.Find("Level/Heist/Getaway Van").GetComponent<Getaway>());
            Assert.IsNotNull(GameObject.Find("Level/Basement/Props/Fuse Box").GetComponent<FuseBox>());
            Assert.IsTrue(heist.PowerOn);
            yield return null;
        }

        // M1.04 cameras

        [UnityTest]
        public IEnumerator Camera_Detects_Player_In_Its_Sweep_And_Raises_The_Alarm()
        {
            DisableGuard();
            SecurityCamera camera = Camera("Camera Showroom");
            yield return Place(new Vector3(5f, 0.02f, -3f), 0f);
            Assert.AreEqual(0f, camera.Meter);
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);

            yield return Place(ShowroomCone, 0f);
            yield return WaitUntil(() => heist.Current != HeistState.Phase.Stealth, camera.period, "the alarm");

            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current);
            Assert.AreEqual("A camera saw you.", heist.AlarmReason);
            Assert.AreEqual(AlarmKind.Silent, heist.Kind, "Remotely monitored CCTV: a silent alarm (GDD 13.2)");
            Assert.IsTrue(heist.AlarmSource.HasValue);
            Assert.Less(Vector3.Distance(heist.AlarmSource.Value, camera.head.position), 0.01f, "The source is the camera head");
            Assert.IsFalse(heist.LockdownEngaged, "A silent alarm never locks down");
            Assert.GreaterOrEqual(camera.Meter, 0.99f);
            foreach (string name in new[] { "Camera Corridor", "Camera Strong Room" })
                Assert.AreEqual(0f, Camera(name).Meter, name + " saw a player it has no line to");
        }

        [UnityTest]
        public IEnumerator Camera_Does_Not_See_Beyond_Its_Range()
        {
            DisableGuard();
            SecurityCamera camera = Camera("Camera Showroom");
            Vector3 far = new Vector3(0.6f, 0.02f, 0.6f);

            float closest = 0f;
            yield return AssertUnseen(camera, far, 45f, a => closest = a);
            Assert.Greater(Vector3.Distance(camera.head.position, far + Vector3.up * 0.95f), camera.range,
                "Test position must be out of range");
            Assert.Less(closest, camera.fov * 0.5f, "The sweep must point at the position, so range is the only thing hiding it");

            yield return AssertSeenAt(camera, ShowroomCone);
        }

        [UnityTest]
        public IEnumerator Camera_Does_Not_See_Behind_Itself()
        {
            DisableGuard();
            SecurityCamera camera = Camera("Camera Showroom");
            Vector3 behind = new Vector3(9.6f, 0.02f, 6.6f);

            float closest = 0f;
            yield return AssertUnseen(camera, behind, 45f, a => closest = a);
            Assert.Greater(closest, camera.fov * 0.5f, "Position must stay outside the cone for the whole sweep");

            yield return AssertSeenAt(camera, ShowroomCone);
        }

        [UnityTest]
        public IEnumerator Camera_Does_Not_See_Through_Walls()
        {
            DisableGuard();
            SecurityCamera camera = Camera("Camera Corridor");
            Vector3 hidden = new Vector3(5.6f, 0.02f, 9.2f);

            float closest = 0f;
            yield return AssertUnseen(camera, hidden, 0f, a => closest = a);
            Assert.Less(closest, camera.fov * 0.5f, "The sweep must point at the position, so the wall is the only thing hiding it");

            // Take the wall away and the same position is seen.
            Vector3 chest = hidden + Vector3.up * 0.95f;
            int removed = 0;
            while (Physics.Linecast(camera.head.position, chest, out RaycastHit hit, Sight.WatcherMask, QueryTriggerInteraction.Ignore))
            {
                Assert.Less(removed, 4, "Too many obstacles in the way");
                hit.collider.enabled = false;
                removed++;
            }

            Assert.Greater(removed, 0, "There must have been a wall in the way");
            yield return WaitUntil(() => heist.Current != HeistState.Phase.Stealth, camera.period * 2f, "the alarm without the wall");
            Assert.AreEqual("A camera saw you.", heist.AlarmReason);
        }

        // M1.05 heist state

        [UnityTest]
        public IEnumerator Alarm_Starts_The_Police_Stages_And_Only_An_Arrest_Ends_The_Run()
        {
            DisableGuard();
            PoliceFixture.EnsurePosts();
            PoliceResponse police = heist.Police;
            Assert.IsNotNull(police, "GDD 13.5: the night has a PoliceResponse on the HeistState object");
            yield return Place(ShowroomCone, 0f);
            yield return WaitUntil(() => heist.Current == HeistState.Phase.Alarm, 12f, "the alarm");
            Assert.Less(police.SinceAlarm, 0.5f, "The camera's alarm starts the police clock");
            Assert.That(police.PoliceTimer, Is.InRange(59f, 60f), "Seconds to the first car");
            yield return Place(new Vector3(2.4f, 0.02f, 13.3f), 0f);

            yield return WaitUntil(() => police.SinceAlarm >= 46f, 50f, "46 s after the alarm");
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "GDD 13.13 #7: no timer ends the run (the M1 45 s)");
            Assert.AreEqual(0, police.Stage);

            yield return WaitUntil(() => police.Stage == 1, 15f, "police stage 1");
            Assert.That(police.SinceAlarm, Is.InRange(60f, 60.05f), "Stage 1 at 60 s");
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Stage 1 arriving does not end the run");

            PolicePost post = PoliceFixture.FrontPost();
            PoliceOfficer officer = null;
            yield return WaitUntil(() => (officer = PoliceFixture.OfficerAt(post)) != null &&
                officer.Current == PoliceOfficer.State.Watch, 60f, "the front officer at his post");
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current);

            // The player walks out of the front door into the officer's view: only now does the night end.
            yield return Place(new Vector3(5f, 0.02f, -0.6f), 180f);
            yield return WaitUntil(() => heist.Current == HeistState.Phase.Ended, 10f, "the arrest");
            Assert.IsFalse(heist.Won);
            StringAssert.Contains("police", heist.Outcome);
            Assert.IsTrue(bot.Player.Frozen);
        }

        [UnityTest]
        public IEnumerator Extraction_During_The_Alarm_Still_Wins()
        {
            DisableGuard();
            yield return Place(SafeFront, 90f);
            Loot tray = LootItems()[0];
            yield return bot.Interact(tray.GetComponent<Collider>());
            Assert.AreEqual(12000, heist.Loot);

            yield return WaitUntil(() => heist.Current == HeistState.Phase.Alarm, 12f, "the alarm");
            Assert.AreEqual(0, Session.Heat, "Control: heat is added when the night ends, not at the alarm");
            yield return Place(VanStand, 0f);
            yield return bot.Interact(Van());

            Assert.AreEqual(HeistState.Phase.Ended, heist.Current);
            Assert.IsTrue(heist.Won, "GDD 13.8: any take is a win, also after an alarm");
            Assert.IsFalse(heist.Failed);
            Assert.AreEqual(RunOutcome.Hot, heist.Result, "Drove off with a take after an alarm, before Police 1");
            Assert.AreEqual(EscalationRules.HeatAlarm, heist.HeatGained);
            Assert.AreEqual(1, Session.Heat);
        }

        // M1.06 objectives

        [UnityTest]
        public IEnumerator Taking_Every_Item_Sums_To_The_Loot_Total()
        {
            DisableSecurity();
            List<Loot> items = LootItems();
            Assert.AreEqual(8, items.Count);
            int expected = 0;

            foreach (Loot item in items)
            {
                Collider collider = item.GetComponent<Collider>();
                if (item.label == "display watch")
                {
                    // M4.11: the window piece is reached from the showroom through its showcase (unlocked in SetUp).
                    Door showcase = GameObject.Find("Level/Ground/Props/Window East/Showcase East").GetComponent<Door>();
                    yield return bot.WalkTo(ShowcaseStand);
                    Assert.AreEqual("Showroom", bot.Room);
                    yield return bot.Interact(showcase.leaf);
                    yield return bot.Wait(0.5f);
                    Assert.IsTrue(showcase.IsOpen, "The bot opened the showcase");
                }
                else
                {
                    yield return bot.WalkTo(Stand(collider));
                    Assert.AreEqual(expected, heist.Loot);
                    yield return CloseDoorInTheWay(collider);
                }

                yield return bot.Interact(collider);
                expected += item.value;

                Assert.AreEqual(expected, heist.Loot, $"Taking {item.label} did not add {item.value}; player at {bot.Player.transform.position} in {bot.Room}, aiming at '{bot.Player.GetComponent<Interactor>().Prompt}'");
                Assert.IsFalse(item.gameObject.activeInHierarchy, item.label + " is still there after being taken");
            }

            Assert.AreEqual(heist.lootTotal, heist.Loot);
            Assert.AreEqual(55000, heist.Loot);
            foreach (Loot item in items) Assert.IsFalse(item.gameObject.activeSelf);
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
        }

        static readonly Vector3 ShowcaseStand = new Vector3(7.6f, 0f, 1.75f);

        [UnityTest]
        public IEnumerator Taken_Item_Cannot_Be_Taken_Twice()
        {
            DisableSecurity();
            yield return Place(SafeFront, 90f);
            Loot tray = LootItems()[0];
            Collider collider = tray.GetComponent<Collider>();
            yield return bot.Interact(collider);
            Assert.AreEqual(12000, heist.Loot);

            bot.Input.frame.interact = true;
            yield return bot.Wait(0.2f);
            Assert.AreEqual(12000, heist.Loot, "Interacting with the empty spot must not pay out again");
        }

        [UnityTest]
        public IEnumerator Van_With_Loot_Wins()
        {
            DisableSecurity();
            yield return Place(SafeFront, 90f);
            yield return bot.Interact(LootItems()[0].GetComponent<Collider>());
            yield return Place(VanStand, 0f);
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);

            yield return bot.Interact(Van());

            Assert.AreEqual(HeistState.Phase.Ended, heist.Current);
            Assert.IsTrue(heist.Won);
            Assert.AreEqual(RunOutcome.Clean, heist.Result, "No alarm all night");
            Assert.AreEqual(0, heist.HeatGained);
            Assert.AreEqual(0, Session.Heat);
            StringAssert.Contains("€12,000", heist.Outcome);
            StringAssert.Contains("€" + heist.lootTotal.ToString("N0", System.Globalization.CultureInfo.InvariantCulture), heist.Outcome);
            Assert.IsTrue(bot.Player.Frozen);
        }

        // M4 (TDD 8d): leaving empty-handed was a failure; now it is Empty, neither a win nor a failure.
        [UnityTest]
        public IEnumerator Van_Without_Loot_Is_Empty_Neither_A_Win_Nor_A_Failure()
        {
            DisableSecurity();
            yield return Place(VanStand, 0f);

            yield return bot.Interact(Van());

            Assert.AreEqual(HeistState.Phase.Ended, heist.Current);
            Assert.AreEqual(RunOutcome.Empty, heist.Result);
            Assert.IsFalse(heist.Won, "Nothing taken is not a win");
            Assert.IsFalse(heist.Failed, "Only an arrest is a failure");
            Assert.AreEqual(0, heist.HeatGained, "Empty with no alarm costs what Clean costs");
            StringAssert.Contains("empty-handed", heist.Outcome);
        }

        // M1.07 power grid

        [UnityTest]
        public IEnumerator Cutting_The_Power_Blinds_The_Cameras()
        {
            DisableGuard();
            foreach (string name in Cameras) Assert.IsTrue(Camera(name).beam.enabled, name + " beam must be on while powered");

            yield return CutPower();

            Assert.IsFalse(heist.PowerOn);
            foreach (string name in Cameras) Assert.IsFalse(Camera(name).beam.enabled, name + " beam must be off without power");

            // A dead camera stops wherever its sweep was, which depends on the global clock.
            // Aim it at the spot so the missing power is the only reason it sees nothing.
            SecurityCamera camera = Camera("Camera Showroom");
            camera.head.LookAt(ShowroomCone + Vector3.up * 0.95f);
            float closest = 0f;
            yield return AssertUnseen(camera, ShowroomCone, 0f, a => closest = a);
            Assert.Less(closest, camera.fov * 0.5f, "The dead camera must be aimed at the player");

            heist.SetPower(true);
            yield return null;
            Assert.IsTrue(camera.beam.enabled);
            yield return WaitUntil(() => heist.Current == HeistState.Phase.Alarm, camera.period, "the alarm once the power is back");
            Assert.AreEqual("A camera saw you.", heist.AlarmReason);
        }

        [UnityTest]
        public IEnumerator Guard_Restores_The_Power_And_The_Cameras_Work_Again()
        {
            Guard guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            yield return bot.Wait(0.5f);
            Assert.AreEqual(Guard.State.Patrol, guard.Current);

            yield return CutPower();
            Assert.IsFalse(heist.PowerOn);
            Assert.AreEqual(Guard.State.RestorePower, guard.Current, "The guard must react to the power cut");

            // Out of the guard's way, but standing in a camera cone.
            yield return Place(StrongRoomCone, 270f);

            float elapsed = 0f;
            while (!heist.PowerOn)
            {
                Assert.Less(elapsed, 120f, $"The guard never restored the power; state {guard.Current} at {guard.transform.position}");
                Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "Nobody should have seen the player during the outage: " + heist.AlarmReason);
                foreach (string name in Cameras)
                {
                    Assert.AreEqual(0f, Camera(name).Meter, name);
                    Assert.IsFalse(Camera(name).beam.enabled, name);
                }

                elapsed += Time.deltaTime;
                yield return null;
            }

            Vector3 at = guard.transform.position;
            Vector3 stand = heist.fuseBoxStand;
            Assert.Less(Vector3.Distance(new Vector3(at.x, 0f, at.z), new Vector3(stand.x, 0f, stand.z)), 2.5f,
                "Power came back but the guard was not at the fuse box: " + at);
            Assert.Less(Mathf.Abs(at.y - stand.y), 1f, "Guard repaired from the wrong floor: " + at);
            Assert.GreaterOrEqual(elapsed, guard.repairTime, "The repair must take time");
            Assert.AreEqual(Guard.State.Patrol, guard.Current, "The guard goes back to patrol after the repair");

            yield return null;
            foreach (string name in Cameras) Assert.IsTrue(Camera(name).beam.enabled, name);
            yield return WaitUntil(() => heist.Current == HeistState.Phase.Alarm, 20f, "a camera to see the player again");
            Assert.AreEqual("A camera saw you.", heist.AlarmReason);
        }

        // Run end and restart

        [UnityTest]
        public IEnumerator Player_Is_Frozen_After_The_Run_Ends()
        {
            DisableSecurity();
            FirstPersonController player = bot.Player;

            yield return Place(VanStand, 270f);
            Vector3 before = player.transform.position;
            bot.Input.frame.move = Vector2.up;
            yield return bot.Wait(0.5f);
            bot.Input.frame.move = Vector2.zero;
            Assert.Greater(Vector3.Distance(before, player.transform.position), 0.5f, "Control: the player must move before the run ends");

            yield return Place(VanStand, 0f);
            yield return bot.Interact(Van());
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current);

            player.SetLook(270f, 0f);
            Vector3 frozenAt = player.transform.position;
            float yaw = player.Yaw;
            bot.Input.frame.move = Vector2.up;
            bot.Input.frame.look = new Vector2(40f, 0f);
            bot.Input.frame.crouch = true;
            yield return bot.Wait(1f);

            Assert.IsTrue(player.Frozen);
            Assert.Less(Vector3.Distance(frozenAt, player.transform.position), 0.01f, "A finished run must not let the player move");
            Assert.AreEqual(yaw, player.Yaw, 0.001f, "A finished run must not let the player look around");
            Assert.IsFalse(player.IsCrouching);
            Assert.IsNull(player.GetComponent<Interactor>().Current);
        }

        [UnityTest]
        public IEnumerator Restart_Reloads_The_Level_Into_Stealth_With_The_Loot_Back()
        {
            // The strong room camera raises the night's alarm, so the night ends Hot and the retry carries heat 1.
            DisableGuard();
            int items = LootItems().Count;
            yield return Place(SafeFront, 90f);
            yield return bot.Interact(LootItems()[0].GetComponent<Collider>());
            yield return bot.Interact(LootItems()[1].GetComponent<Collider>());
            Assert.AreEqual(24000, heist.Loot);
            yield return WaitUntil(() => heist.Current == HeistState.Phase.Alarm, 12f, "the camera's alarm");
            heist.SetPower(false);
            yield return Place(VanStand, 0f);
            yield return bot.Interact(Van());
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current);
            Assert.AreEqual(RunOutcome.Hot, heist.Result);
            Assert.AreEqual(1, Session.Heat);

            HeistState old = heist;
            yield return bot.Wait(0.5f);
            Assert.AreSame(old, HeistState.Instance, "The run must not restart on its own");

            bot.Input.frame.restart = true;
            yield return WaitUntil(() => old == null, 3f, "the scene to reload");
            yield return null;
            yield return null;

            heist = HeistState.Instance;
            Assert.AreNotSame(old, heist);
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
            Assert.AreEqual(0, heist.Loot);
            Assert.IsFalse(heist.Won);
            Assert.AreEqual(RunOutcome.None, heist.Result);
            Assert.IsNull(heist.Kind, "The new night has no alarm yet");
            Assert.AreEqual(AlertLevel.Unaware, heist.Alert);
            Assert.AreEqual(1, Session.Heat, "GDD 13.8: a retry is another night at the same shop; heat carries over");
            Assert.AreEqual(1, heist.HeatAtStart);
            Assert.IsTrue(heist.PowerOn);
            Assert.AreEqual(items, LootItems().Count);
            TestWorld.UnlockAll();
            foreach (Loot item in LootItems()) Assert.IsTrue(item.gameObject.activeInHierarchy, item.label + " did not come back");

            FirstPersonController player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            Assert.Less(Vector3.Distance(player.transform.position, JewellerSpawn), 0.5f);

            // A restart goes back to the loadout, so the only freeze left is the screen's own.
            Assert.IsTrue(player.GetComponent<LoadoutScreen>().IsOpen, "A restart must return to the loadout screen");
            var fresh = new Bot(player);
            yield return null;
            Assert.IsFalse(player.Frozen, "The freeze of the ended run must not survive the restart");
        }

        static readonly Vector3 JewellerSpawn = new Vector3(5f, 0.02f, -3f);

        // Helpers

        static SecurityCamera Camera(string name)
        {
            GameObject camera = GameObject.Find("Level/Security/" + name);
            Assert.IsNotNull(camera, "Missing " + name);
            return camera.GetComponent<SecurityCamera>();
        }

        static List<Loot> LootItems()
        {
            var items = new List<Loot>();
            foreach (Transform child in GameObject.Find("Level/Loot").transform) items.Add(child.GetComponent<Loot>());
            return items;
        }

        static Collider Van() => GameObject.Find("Level/Heist/Getaway Van").GetComponent<Collider>();

        static Vector3 Stand(Collider loot)
        {
            Vector3 centre = loot.bounds.center;
            return centre.x < 2f ? new Vector3(1.9f, 0f, centre.z) : new Vector3(8.4f, 0f, centre.z);
        }

        // An open door leaf can hang between the player and a shelf; a player would shut it, so the bot does too.
        IEnumerator CloseDoorInTheWay(Collider target)
        {
            if (!Physics.Linecast(bot.Player.EyePosition, target.bounds.center, out RaycastHit hit, Sight.Mask,
                    QueryTriggerInteraction.Collide)) yield break;
            Door door = hit.collider.GetComponentInParent<Door>();
            if (door == null || !door.IsOpen) yield break;
            Assert.IsTrue(door.Close(), "Could not close " + door.name);
            yield return bot.Wait(1f);
        }

        static void DisableGuard() => GameObject.Find("Level/Security/Guard").SetActive(false);

        static void DisableSecurity() => GameObject.Find("Level/Security").SetActive(false);

        IEnumerator Place(Vector3 position, float yaw)
        {
            bot.Player.Teleport(position, yaw);
            yield return bot.Wait(0.2f);
        }

        IEnumerator CutPower()
        {
            Collider box = GameObject.Find("Level/Basement/Props/Fuse Box").GetComponent<Collider>();
            yield return Place(UtilityStand, 90f);
            yield return bot.Interact(box);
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

        // Stands at a spot for one full sweep and checks nothing noticed; reports the smallest angle between
        // the view axis and the player, so the caller can tell which rule kept the player hidden.
        IEnumerator AssertUnseen(SecurityCamera camera, Vector3 position, float yaw, Action<float> closest)
        {
            bot.Player.Teleport(position, yaw);
            float angle = 180f;
            float peak = 0f;
            for (float t = 0f; t < camera.period + 1f; t += Time.deltaTime)
            {
                yield return null;
                peak = Mathf.Max(peak, camera.Meter, heist.Awareness);
                Vector3 chest = bot.Player.transform.position + Vector3.up * 0.95f;
                angle = Mathf.Min(angle, Vector3.Angle(camera.head.forward, chest - camera.head.position));
                Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "Alarm raised: " + heist.AlarmReason);
            }

            Assert.AreEqual(0f, peak, $"{camera.name} noticed a player at {position}");
            closest(angle);
        }

        IEnumerator AssertSeenAt(SecurityCamera camera, Vector3 position)
        {
            yield return Place(position, 0f);
            yield return WaitUntil(() => heist.Current == HeistState.Phase.Alarm, camera.period * 2f, "a camera to see the player");
            Assert.AreEqual("A camera saw you.", heist.AlarmReason);
        }
    }
}
