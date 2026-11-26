using System.Collections;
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
    // M6.08: the HUD tree shows exactly the kept text API (UI_STYLE_GUIDE 6.1, 6.2), and a silent alarm changes nothing.
    public sealed class HudTests
    {
        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        static IEnumerator Night(System.Action<Bot, Hud> got)
        {
            Session.Begin(LevelPhase.Night);
            yield return Load(LevelPhase.Night);
            GameObject.Find("Level/Security").SetActive(false);
            var bot = new Bot(ThePlayer());
            bot.Player.GetComponent<Observer>().enabled = false;   // only the test's own acts change the HUD
            for (int i = 0; i < 10; i++) yield return null;
            got(bot, bot.Player.GetComponent<Hud>());
        }

        [UnityTest]
        public IEnumerator Loud_Alarm_Shows_The_Banner_With_The_Alarm_Line()
        {
            Bot bot = null;
            Hud hud = null;
            yield return Night((b, h) => { bot = b; hud = h; });
            Assert.IsTrue(hud.Visible, "Control: the night HUD is on screen");
            VisualElement banner = Find(hud.Root, "hud-alarm");
            Assert.IsFalse(Displayed(banner), "Control: no banner before the alarm");

            HeistState.Instance.RaiseAlarm(AlarmKind.Loud, "Glass broken in the shop window", null);
            yield return null;
            yield return null;
            Assert.AreEqual("ALARM\nGlass broken in the shop window", hud.AlarmLine);
            Assert.IsTrue(Displayed(banner), "The loud alarm is on screen");
            Assert.AreEqual("ALARM", ((Label)Find(hud.Root, "hud-alarm-head")).text);
            Assert.AreEqual("Glass broken in the shop window", ((Label)Find(hud.Root, "hud-alarm-body")).text);
        }

        [UnityTest]
        public IEnumerator Silent_Alarm_Changes_No_Element_Of_The_Hud()
        {
            Bot bot = null;
            Hud hud = null;
            yield return Night((b, h) => { bot = b; hud = h; });
            for (int i = 0; i < 10; i++) yield return null;
            string before = Snapshot(hud.Root);
            Assert.Greater(before.Split('\n').Length, 20, "Control: the HUD tree was read");

            HeistState.Instance.RaiseAlarm(AlarmKind.Silent, "Test sensor", null);
            for (int i = 0; i < 15; i++) yield return null;
            Assert.AreEqual(HeistState.Phase.Alarm, HeistState.Instance.Current, "Control: the silent alarm is raised");
            Assert.AreEqual(AlarmKind.Silent, HeistState.Instance.Kind);
            Assert.IsNull(hud.AlarmLine);
            Assert.AreEqual(before, Snapshot(hud.Root), "A silent alarm must not change the HUD (GDD 13.2)");
        }

        [UnityTest]
        public IEnumerator Day_Warning_Banner_Shows_The_Warning_Line()
        {
            Session.Begin(LevelPhase.Day);
            yield return Load(LevelPhase.Day);
            var bot = new Bot(ThePlayer());
            Hud hud = bot.Player.GetComponent<Hud>();
            RoomVolume staff = null;
            foreach (RoomVolume room in RoomVolume.All)
                if (room.access == ZoneAccess.Staff) { staff = room; break; }
            Assert.IsNotNull(staff, "Control: the level has a staff zone");
            bot.Player.Teleport(staff.anchor + Vector3.up * 0.02f, bot.Player.Yaw);
            yield return null;
            yield return null;
            Recon.Instance.ReportSeen(ZoneAccess.Staff, "Test witness");
            yield return null;
            yield return null;

            Assert.IsNotNull(hud.WarningLine, "Control: a warning is running");
            StringAssert.Contains("Seen by Test witness", hud.WarningLine);
            VisualElement banner = Find(hud.Root, "hud-warning");
            Assert.IsTrue(Displayed(banner));
            Assert.AreEqual(hud.WarningLine,
                ((Label)Find(hud.Root, "hud-warning-head")).text + "\n" + ((Label)Find(hud.Root, "hud-warning-body")).text);
            Assert.AreEqual("STAFF ONLY", ((Label)Find(hud.Root, "hud-zone")).text);
            Assert.IsTrue(Find(hud.Root, "hud-zone").ClassListContains("is-staff"));
        }

        [UnityTest]
        public IEnumerator Toast_Shows_The_Learned_Line_And_Leaves_After_Three_Seconds()
        {
            Session.Begin(LevelPhase.Day);
            yield return Load(LevelPhase.Day);
            var bot = new Bot(ThePlayer());
            bot.Player.GetComponent<Observer>().enabled = false;   // only the test's own record is learned
            Hud hud = bot.Player.GetComponent<Hud>();
            yield return bot.Wait(hud.learnedSeconds + 0.2f);
            VisualElement toast = Find(hud.Root, "hud-toast");
            Assert.IsFalse(toast.ClassListContains("is-shown"), "Control: no toast before anything is learned");

            Session.Intel.Learn(new IntelRecord { id = "Test/Camera", kind = IntelKind.Camera, label = "Test camera", position = Vector3.zero });
            yield return WaitUntil(() => toast.ClassListContains("is-shown"), 1f, "the toast to show");
            Assert.AreEqual("Learned: Test camera", hud.LearnedLine);
            Assert.AreEqual(hud.LearnedLine, ((Label)Find(hud.Root, "hud-toast-text")).text);

            yield return bot.Wait(hud.learnedSeconds + 0.2f);
            Assert.IsNull(hud.LearnedLine);
            Assert.IsFalse(toast.ClassListContains("is-shown"), "The toast leaves after 3 s");
        }

        // The status block reads the run's own numbers, with the money as HeistState writes it.
        [UnityTest]
        public IEnumerator Night_Status_Block_Shows_Loot_And_Power()
        {
            Bot bot = null;
            Hud hud = null;
            yield return Night((b, h) => { bot = b; hud = h; });
            HeistState heist = HeistState.Instance;
            Assert.AreEqual(HeistState.Money(heist.Loot) + " / " + HeistState.Money(heist.lootTotal), ((Label)Find(hud.Root, "hud-loot")).text);
            Assert.IsFalse(Displayed(Find(hud.Root, "hud-power")), "Control: power is on");
        }
    }
}