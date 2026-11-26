using System.Collections;
using DryRun.Heist;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
using UnityEngine.UIElements;
using static DryRun.Tests.UiKit;

namespace DryRun.Tests
{
    // M6.08: the pause screen (UI_STYLE_GUIDE 6.7): Esc pauses time and the player, Resume restores both, the options
    // bind to GameOptions, and the screen yields to a scripted source that does not drive the screens (lesson 15).
    public sealed class PauseTests
    {
        [SetUp]
        public void SetUp()
        {
            Time.captureFramerate = 50;
            GameOptions.ResetToDefaults();
        }

        [TearDown]
        public void TearDown()
        {
            Time.captureFramerate = 0;
            Time.timeScale = 1f;
            GameOptions.ResetToDefaults();
        }

        // The night without a plan, the loadout closed through its own button.
        static IEnumerator Night(System.Action<Bot> got)
        {
            Session.Begin(LevelPhase.Night);
            yield return Load(LevelPhase.Night);
            var bot = new Bot(ThePlayer(), drivesUi: true);
            yield return null;
            yield return bot.Click("loadout-start");
            GameObject.Find("Level/Security").SetActive(false);
            got(bot);
        }

        [UnityTest]
        public IEnumerator Pause_Stops_Time_And_The_Player_And_Resume_Restores_Both()
        {
            Bot bot = null;
            yield return Night(b => bot = b);
            var pause = bot.Player.GetComponent<PauseScreen>();
            Assert.IsFalse(pause.IsOpen);
            Assert.AreEqual(1f, Time.timeScale, "Control");

            yield return bot.Pause();
            Assert.IsTrue(pause.IsOpen);
            Assert.AreEqual(0f, Time.timeScale, "Pausing stops time");
            Assert.IsTrue(bot.Player.Frozen, "Pausing freezes the player");
            Assert.IsTrue(Displayed(Find(pause.Root, "pause-resume")));
            Assert.IsFalse(bot.Player.GetComponent<Hud>().Visible, "The HUD hides while paused");

            Vector3 at = bot.Player.transform.position;
            bot.Input.frame.move = Vector2.up;
            for (int i = 0; i < 20; i++) yield return null;
            Assert.Less(Vector3.Distance(at, bot.Player.transform.position), 0.01f, "Nothing moves while paused");
            bot.Input.frame.move = Vector2.zero;

            Assert.IsTrue(GameOptions.Guidance, "Control: guidance on by default");
            yield return bot.Click("pause-guidance");
            Assert.IsFalse(GameOptions.Guidance, "pause-guidance toggles GameOptions.Guidance");
            Assert.AreEqual("Off", ((Button)Find(pause.Root, "pause-guidance")).text);
            yield return bot.Click("pause-guidance");
            Assert.IsTrue(GameOptions.Guidance);

            yield return bot.Click("pause-resume");
            Assert.IsFalse(pause.IsOpen);
            Assert.AreEqual(1f, Time.timeScale, "Resume restores time");
            Assert.IsFalse(bot.Player.Frozen, "Resume unfreezes the player");
            bot.Input.frame.move = Vector2.up;
            yield return bot.Wait(0.5f);
            Assert.Greater(Vector3.Distance(at, bot.Player.transform.position), 0.5f, "He walks again");
        }

        [UnityTest]
        public IEnumerator Esc_Again_Resumes_And_Restart_Reloads_The_Night()
        {
            Bot bot = null;
            yield return Night(b => bot = b);
            var pause = bot.Player.GetComponent<PauseScreen>();
            yield return bot.Pause();
            Assert.IsTrue(pause.IsOpen);
            yield return bot.Pause();
            Assert.IsFalse(pause.IsOpen, "Esc closes it again");
            Assert.AreEqual(1f, Time.timeScale);

            yield return bot.Pause();
            HeistState old = HeistState.Instance;
            yield return bot.Click("pause-restart");
            yield return WaitUntil(() => HeistState.Instance != null && HeistState.Instance != old, 5f, "the night to reload");
            Assert.AreEqual(1f, Time.timeScale, "Time runs in the reloaded night");
            Assert.AreEqual(LevelPhase.Night, Session.Phase);
        }

        // Lesson 15: a scripted source without DrivesUi takes over and the screen gives everything back.
        [UnityTest]
        public IEnumerator Pause_Yields_To_A_Scripted_Source_That_Does_Not_Drive_The_Screens()
        {
            Bot bot = null;
            yield return Night(b => bot = b);
            var pause = bot.Player.GetComponent<PauseScreen>();
            yield return bot.Pause();
            Assert.IsTrue(pause.IsOpen, "Control");

            var plain = new Bot(bot.Player);
            yield return null;
            Assert.IsFalse(pause.IsOpen);
            Assert.AreEqual(1f, Time.timeScale, "timeScale is not left at 0");
            Assert.IsFalse(bot.Player.Frozen);

            plain.Input.frame.pause = true;
            yield return null;
            yield return null;
            Assert.IsFalse(pause.IsOpen, "A plain scripted source cannot pause");
        }

        [UnityTest]
        public IEnumerator No_Pause_While_The_Loadout_Is_Open_And_Options_Reach_The_Controller()
        {
            Session.Begin(LevelPhase.Night);
            yield return Load(LevelPhase.Night);
            var bot = new Bot(ThePlayer(), drivesUi: true);
            yield return null;
            Assert.IsTrue(bot.Player.GetComponent<LoadoutScreen>().IsOpen, "Control");
            yield return bot.Pause();
            Assert.IsFalse(bot.Player.GetComponent<PauseScreen>().IsOpen, "Esc does nothing on the loadout screen (guide 6.7)");
            Assert.AreEqual(1f, Time.timeScale);

            GameOptions.MouseSensitivity = 0.3f;
            Assert.AreEqual(0.3f, bot.Player.lookSensitivity, 1e-6f, "MouseSensitivity is applied to the controller");
            var volume = (Slider)Find(bot.Player.GetComponent<PauseScreen>().Root, "pause-volume");
            volume.value = 0.25f;
            Assert.AreEqual(0.25f, GameOptions.MasterVolume, 1e-6f, "The volume slider writes GameOptions");
        }
    }
}