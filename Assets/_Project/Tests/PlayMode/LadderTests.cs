using System;
using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M4.01: the alert ladder (GDD 13.1) and the alarm kinds as the HUD shows them (13.2).
    public class LadderTests
    {
        static readonly string[] Cameras = { "Camera Showroom", "Camera Corridor", "Camera Strong Room" };
        static readonly Vector3 Street = new Vector3(5f, 0.02f, -3f);
        static readonly Vector3 SafeFront = new Vector3(8.4f, 0f, 13.2f);
        static readonly Vector3 BackDoor = new Vector3(4.4f, 0f, 14.2f);

        Bot bot;
        HeistState heist;
        Hud hud;
        Guard guard;
        readonly List<string> trace = new List<string>();
        AlertLevel last;
        float clock;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            TestWorld.DisarmAlarm();
            foreach (string name in Cameras) GameObject.Find("Level/Security/" + name).SetActive(false);
            var player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            bot = new Bot(player);
            hud = player.GetComponent<Hud>();
            heist = HeistState.Instance;
            guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            trace.Clear();
            clock = 0f;
            last = heist.Alert;
            trace.Add($"0.00 {last}");
            yield return null;
            bot.Player.Teleport(Street, 0f);
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Ladder_Walks_Up_From_Unaware_And_Never_Falls_After_The_Alarm()
        {
            Assert.AreEqual(AlertLevel.Unaware, heist.Alert, "Mission start");
            yield return Frames(0.5f);
            Assert.AreEqual(Guard.State.Patrol, guard.Current, "Control: the guard patrols");
            Assert.AreEqual(AlertLevel.Unaware, heist.Alert);

            // Suspicious: a noise draws the guard; the player is out in the street and unseen.
            Noise.Emit(new Vector3(8.5f, 0f, 3f), 9f);
            yield return null;
            Record();
            Assert.AreEqual(Guard.State.Investigate, guard.Current, "Control: the noise is investigated");
            Assert.AreEqual(AlertLevel.Suspicious, heist.Alert);

            // Below Alarm the ladder follows the guard back down.
            yield return Until(() => guard.Current != Guard.State.Investigate, 30f, "the guard to give up");
            Assert.AreEqual(Guard.State.Patrol, guard.Current);
            Assert.AreEqual(AlertLevel.Unaware, heist.Alert, "Suspicious falls back to Unaware once nobody investigates");
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);

            // The guard is taken out of the rest of the test, so how he answers an alarm (the guards package) cannot
            // decide what this test measures: the alarm side of the ladder.
            guard.gameObject.SetActive(false);
            yield return Frames(0.2f);

            // Alarm: a silent signal (the safe's seismic sensor reports to the ARC).
            heist.RaiseAlarm(AlarmKind.Silent, "Seismic sensor on the safe", SafeFront);
            Record();
            Assert.AreEqual(AlertLevel.Alarm, heist.Alert);
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current);
            Assert.IsFalse(heist.LockdownEngaged, "A silent alarm goes to Alarm without lockdown");
            yield return Frames(1f);
            Assert.AreEqual(AlertLevel.Alarm, heist.Alert);

            // Lockdown: a loud alarm after the silent one, with the panel powered (the panel commands lockdown).
            heist.RaiseAlarm(AlarmKind.Loud, "Back door opened", BackDoor);
            heist.SetLockdown(true);
            Record();
            Assert.AreEqual(AlertLevel.Lockdown, heist.Alert);

            // The lockdown output drops (power cut: maglocks fail open); the ladder does not fall back.
            heist.SetLockdown(false);
            yield return Frames(2f);
            Assert.AreEqual(AlertLevel.Lockdown, heist.Alert, "From Alarm on the ladder only rises");
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current);

            Debug.Log("[DryRun] Ladder trace (s level): " + string.Join(" | ", trace));
        }

        // The ladder rule itself, for every rung and every input that could pull it down. Police 1..3 come from
        // PoliceResponse.Stage, which the police package drives; this checks how HeistState combines them.
        [Test]
        public void Ladder_Rule_Combines_Guards_Alarm_Lockdown_And_Police_And_Never_Falls_After_The_Alarm()
        {
            AlertLevel level = AlertLevel.Unaware;
            AlertLevel Step(AlertLevel guards, bool alarmed, bool lockdown, int stage) =>
                level = HeistState.NextAlert(level, guards, alarmed, lockdown, stage);

            Assert.AreEqual(AlertLevel.Suspicious, Step(AlertLevel.Suspicious, false, false, 0));
            Assert.AreEqual(AlertLevel.Unaware, Step(AlertLevel.Unaware, false, false, 0), "Suspicious falls back");
            Assert.AreEqual(AlertLevel.Search, Step(AlertLevel.Search, false, false, 0));
            Assert.AreEqual(AlertLevel.Suspicious, Step(AlertLevel.Suspicious, false, false, 0), "Search falls back");
            Assert.AreEqual(AlertLevel.Alarm, Step(AlertLevel.Unaware, true, false, 0), "Any alarm");
            Assert.AreEqual(AlertLevel.Alarm, Step(AlertLevel.Search, true, false, 0), "A searching guard is below Alarm");
            Assert.AreEqual(AlertLevel.Lockdown, Step(AlertLevel.Unaware, true, true, 0));
            Assert.AreEqual(AlertLevel.Lockdown, Step(AlertLevel.Unaware, true, false, 0), "Lockdown released: no fall");
            Assert.AreEqual(AlertLevel.Police1, Step(AlertLevel.Unaware, true, false, 1));
            Assert.AreEqual(AlertLevel.Police2, Step(AlertLevel.Unaware, true, true, 2));
            Assert.AreEqual(AlertLevel.Police3, Step(AlertLevel.Unaware, true, false, 3));
            Assert.AreEqual(AlertLevel.Police3, Step(AlertLevel.Unaware, true, false, 0), "Police are not recalled");

            level = AlertLevel.Unaware;
            Assert.AreEqual(AlertLevel.Police1, Step(AlertLevel.Unaware, true, false, 1), "A silent alarm reaches Police 1 without lockdown");
            Assert.AreEqual(AlertLevel.Police1, Step(AlertLevel.Unaware, true, true, 1), "Lockdown is below Police 1");

            Assert.AreEqual(AlertLevel.Suspicious, HeistState.GuardSays(Guard.State.Investigate));
            Assert.AreEqual(AlertLevel.Search, HeistState.GuardSays(Guard.State.Search));
            Assert.AreEqual(AlertLevel.Search, HeistState.GuardSays(Guard.State.Respond));
            Assert.AreEqual(AlertLevel.Search, HeistState.GuardSays(Guard.State.Chase));
            Assert.AreEqual(AlertLevel.Unaware, HeistState.GuardSays(Guard.State.Patrol));
            Assert.AreEqual(AlertLevel.Unaware, HeistState.GuardSays(Guard.State.RestorePower));
            Assert.AreEqual(AlertLevel.Unaware, HeistState.GuardSays(Guard.State.Post));
        }

        [UnityTest]
        public IEnumerator Silent_Alarm_Shows_Nothing_And_A_Later_Loud_One_Shows_The_Alarm()
        {
            guard.gameObject.SetActive(false);
            var raised = new List<AlarmKind>();
            heist.AlarmRaised += (kind, reason) => raised.Add(kind);
            yield return Frames(0.5f);
            string before = HudState();
            Assert.IsNull(hud.AlarmLine, "Control: no alarm line before any alarm");

            heist.RaiseAlarm(AlarmKind.Silent, "Seismic sensor on the safe", SafeFront);
            yield return Frames(0.5f);
            Assert.AreEqual(AlarmKind.Silent, heist.Kind);
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Control: the alarm is raised");
            Assert.AreEqual(before, HudState(), "A silent alarm must not change anything on the HUD");
            Assert.IsNull(hud.AlarmLine);

            heist.RaiseAlarm(AlarmKind.Silent, "Panic pendant", null);
            Assert.AreEqual(1, raised.Count, "A second silent alarm adds nothing");
            Assert.AreEqual("Seismic sensor on the safe", heist.AlarmReason);

            heist.RaiseAlarm(AlarmKind.Loud, "Back door opened", BackDoor);
            yield return null;
            yield return null;
            Assert.AreEqual(AlarmKind.Loud, heist.Kind, "A loud alarm after a silent one turns it loud");
            Assert.AreEqual(new[] { AlarmKind.Silent, AlarmKind.Loud }, raised.ToArray(), "The loud one is announced again");
            Assert.AreEqual(BackDoor, heist.AlarmSource);
            Assert.IsNotNull(hud.AlarmLine, "A loud alarm is on the HUD");
            StringAssert.StartsWith("ALARM", hud.AlarmLine);
            StringAssert.Contains("Back door opened", hud.AlarmLine);
            StringAssert.DoesNotContain("police", hud.AlarmLine.ToLowerInvariant(), "No police countdown on the HUD");

            heist.RaiseAlarm(AlarmKind.Loud, "Glass broken", null);
            heist.RaiseAlarm(AlarmKind.Silent, "Panic pendant", null);
            Assert.AreEqual(2, raised.Count, "Later alarms of the same or a lower kind add nothing");
            Assert.AreEqual("Back door opened", heist.AlarmReason);
        }

        [UnityTest]
        public IEnumerator Loud_Alarm_First_Is_Loud_And_Announced_Once()
        {
            guard.gameObject.SetActive(false);
            int raised = 0;
            heist.AlarmRaised += (kind, reason) => raised++;
            heist.RaiseAlarm("The guard saw you.");
            yield return null;
            yield return null;
            Assert.AreEqual(AlarmKind.Loud, heist.Kind, "The old overload is loud");
            Assert.AreEqual(1, raised);
            StringAssert.Contains("The guard saw you.", hud.AlarmLine);
            heist.RaiseAlarm(AlarmKind.Loud, "Door contact", null);
            Assert.AreEqual(1, raised);
        }

        // GDD 13.3: during the back door's entry delay the keypad beeps; the HUD writes it out. The delay itself is
        // the alarm package's (AlarmPanel.EntryDelayRemaining); this checks the line the HUD derives from it.
        [Test]
        public void Keypad_Line_Shows_While_The_Entry_Delay_Runs()
        {
            Assert.AreEqual("The keypad is beeping", Hud.KeypadText(29.5f));
            Assert.AreEqual("The keypad is beeping", Hud.KeypadText(0.01f));
            Assert.IsNull(Hud.KeypadText(0f));
            Assert.IsNull(Hud.KeypadText(-1f), "No entry delay running");
        }

        string HudState() => $"{hud.AlarmLine}|{hud.KeypadLine}|{hud.EndTitle}|{hud.EndText}|{heist.Awareness:0.000}|{heist.Kind != AlarmKind.Loud}";

        void Record()
        {
            AlertLevel now = heist.Alert;
            if (now == last) return;
            trace.Add(clock.ToString("0.00", System.Globalization.CultureInfo.InvariantCulture) + " " + now);
            last = now;
        }

        IEnumerator Frames(float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                yield return null;
                clock += Time.deltaTime;
                Record();
            }
        }

        IEnumerator Until(Func<bool> done, float timeout, string what)
        {
            float elapsed = 0f;
            while (!done())
            {
                Assert.Less(elapsed, timeout, "Timed out waiting for " + what);
                elapsed += Time.deltaTime;
                clock += Time.deltaTime;
                yield return null;
                Record();
            }
        }
    }
}
