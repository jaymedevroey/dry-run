using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using DryRun.Tutorial;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6-start-capture: the defects behind "you get captured straight away" (docs/briefs/M6-start-capture-findings.md),
    // each with a test that failed on the base (13e79e7) and passes with the fix.
    public class StartCaptureTests
    {
        static readonly Vector3 TillFront = new Vector3(6.4f, 0f, 4.3f);   // showroom, public, under the showroom camera

        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        static SecurityCamera Camera(string name) => GameObject.Find("Level/Security/" + name).GetComponent<SecurityCamera>();

        static bool Sees(SecurityCamera camera, FirstPersonController player) =>
            Sight.CanSee(camera.head.position, camera.head.forward, camera.fov, camera.range, player, out _);

        // F1. GDD 12: in a public zone a customer is seen by nothing. The camera's meter built up there all the same, so a
        // player who had browsed in its view crossed into a staff zone with a full meter and was warned in the same
        // frame, without the time to detect (GDD 4). Measured on the base: the showroom camera's meter at 1.0 every 9 s
        // while a player waits by the staff door.
        [UnityTest]
        public IEnumerator Camera_By_Day_Builds_Nothing_In_A_Public_Zone_And_Takes_Its_Time_When_He_Crosses_Into_A_Staff_One()
        {
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene(Session.Level);
            yield return null;
            yield return null;
            GameObject.Find("Level/Day").SetActive(false);   // no staff: the camera is the only witness
            var bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            bot.Player.Teleport(TillFront, 180f);
            yield return null;
            SecurityCamera camera = Camera("Camera Showroom");
            RoomVolume showroom = RoomVolume.Find("Showroom");
            Assert.AreEqual(ZoneAccess.Public, Recon.ZoneOf(bot.Player.transform.position), "Control: he stands in a public zone");

            float seenFor = 0f, highest = 0f;
            for (float t = 0f; t < 12f; t += Time.deltaTime)
            {
                if (Sees(camera, bot.Player)) seenFor += Time.deltaTime;
                highest = Mathf.Max(highest, camera.Meter);
                yield return null;
            }

            Assert.Greater(seenFor, 1f, "Control: the camera had him in view for more than its time to detect");
            Assert.AreEqual(Recon.State.Visiting, Recon.Instance.Current);

            // The zone he stands in turns staff while the camera sees him: from here it may make him out, in its time.
            while (!Sees(camera, bot.Player)) yield return null;
            showroom.access = ZoneAccess.Staff;
            float warnedAfter = -1f;
            for (float t = 0f; t < 15f && warnedAfter < 0f; t += Time.deltaTime)
            {
                yield return null;
                if (Recon.Instance.Current == Recon.State.Warned) warnedAfter = t;
            }

            showroom.access = ZoneAccess.Public;
            Debug.Log($"[DryRun] Start capture F1: camera meter in the public zone at most {highest:0.00}; warned {warnedAfter:0.00} s after the zone turned staff");
            Assert.AreEqual(0f, highest, $"The showroom camera's meter rose to {highest:0.00} on a customer in a public zone (warned {warnedAfter:0.00} s after crossing)");
            Assert.GreaterOrEqual(warnedAfter, 0f, "Control: in a staff zone the camera still reports him");
            Assert.GreaterOrEqual(warnedAfter, 0.38f, $"Warned {warnedAfter:0.00} s after crossing into the staff zone: under the shortest time to detect (0.4 s)");
        }

        // F2. TUTORIAL_L1 N0. The line said "Pick the back door" whatever the plan, and that the opening starts the
        // keypad's count. A short day knows only the front door, so the board starts the night there: the line named a
        // door he had not seen, its ring pointed at the front door, and the front door alarms the moment it opens
        // (Z1, its contact read with the lock). Opened at once, the back door showed him to the guard on the other side
        // (findings, run N-b2: caught 1.0 s after it opened). The line names the planned entry and says to leave it shut.
        [UnityTest]
        public IEnumerator Night_Entry_Line_Names_The_Planned_Entry_And_Says_To_Leave_It_Shut([Values(HintTable.FrontDoor, HintTable.BackDoor)] string entry)
        {
            Session.Begin(LevelPhase.Night);
            Session.Plan = new Plan { entryId = entry, getawayId = "Getaway Spots/Street", loadout = new List<ToolId> { ToolId.LockPick } };
            SceneManager.LoadScene(Session.Level);
            yield return null;
            yield return null;
            foreach (IntelSubject subject in IntelSubject.Active)
                if (subject.id == entry || subject.id == "Getaway Spots/Street") Session.Intel.Learn(subject.Describe(true));
            var bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            GuidanceLine line = null;
            for (float t = 0f; t < 10f && line == null; t += Time.deltaTime)
            {
                yield return null;
                if (Guidance.Instance != null && Guidance.Instance.Current != null && Guidance.Instance.Current.RuleId == "N0")
                    line = Guidance.Instance.Current;
            }

            Assert.IsNotNull(line, "N0 shows at the entry");
            Assert.IsFalse(bot.Player.Frozen);
            StringAssert.Contains("leave it shut", line.Text, "N0 tells him to pick the entry and leave it shut");
            if (entry == HintTable.FrontDoor)
            {
                StringAssert.DoesNotContain("back door", line.Text, "N0 names a door the plan does not use (and he may not know)");
                StringAssert.Contains("front door", line.Text);
                StringAssert.Contains("the alarm goes", line.Text, "The front door's contact was read: opening it alarms at once");
                StringAssert.DoesNotContain("keypad", line.Text, "The front door has no entry delay");
            }
            else StringAssert.Contains("back door", line.Text);
        }
    }
}
