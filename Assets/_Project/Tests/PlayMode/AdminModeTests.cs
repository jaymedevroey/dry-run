using System.Collections;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // Developer admin mode (Admin, AdminMode): nothing sees or hears the player, nothing ends the run, flight goes
    // through walls, and in L1 the other phase loads with the player where he stood.
    public class AdminModeTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        static int teardowns;

        GameObject floor, wall;
        Bot bot;

        [SetUp]
        public void SetUp()
        {
            Time.captureFramerate = 50;
            Admin.Set(false, false);
            if (AdminMode.Instance == null) new GameObject("Admin Mode").AddComponent<AdminMode>();
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Admin.Set(false, false);
            Time.captureFramerate = 0;
            if (floor != null)
            {
                if (bot != null && bot.Player != null) Object.Destroy(bot.Player.gameObject);
                Object.Destroy(floor);
                Object.Destroy(wall);
            }

            bot = null;
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 admin " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        // A floor, the player at the origin facing +z, and a wall across his way 3 m on.
        IEnumerator Box()
        {
            yield return TestWorld.Empty();
            floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.transform.position = new Vector3(0f, -0.5f, 0f);
            floor.transform.localScale = new Vector3(60f, 1f, 60f);
            wall = GameObject.CreatePrimitive(PrimitiveType.Cube);
            wall.transform.position = new Vector3(0f, 2f, 3f);
            wall.transform.localScale = new Vector3(20f, 4f, 0.3f);
            bot = new Bot(PlayerFactory.Create(new Vector3(0f, 0.02f, 0f), 0f));
            yield return bot.Wait(0.2f);
        }

        IEnumerator LoadL1(LevelPhase phase)
        {
            Session.Begin(phase);
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene("L1");
#endif
            yield return null;
            yield return null;
            Assert.IsNotNull(HeistState.Instance, "No HeistState in L1: rebuild with Dry Run > Rebuild L1");
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
        }

        [UnityTest]
        public IEnumerator Flight_Goes_Through_A_Wall_That_Stops_A_Walk()
        {
            yield return Box();
            bot.Input.frame.move = Vector2.up;
            yield return bot.Wait(2f);
            Assert.Less(bot.Player.transform.position.z, 3f, "Control: the wall stops a walk");

            Admin.Set(true, true);
            yield return bot.Wait(2f);
            Assert.IsTrue(bot.Player.Flying, "AdminMode puts the body in flight");
            Assert.Greater(bot.Player.transform.position.z, 8f, "Flight goes through the wall");

            Admin.Set(false, false);
            bot.Input.frame.move = Vector2.zero;
            yield return bot.Wait(0.5f);
            Assert.IsFalse(bot.Player.Flying, "Flight ends with the mode");
            Assert.IsTrue(bot.Player.IsGrounded, "He stands on the floor again");
        }

        [UnityTest]
        public IEnumerator Flight_Climbs_Where_He_Looks()
        {
            yield return Box();
            Admin.Set(true, true);
            bot.Player.SetLook(0f, -60f);
            bot.Input.frame.move = Vector2.up;
            bot.Input.frame.sprint = true;
            yield return bot.Wait(1f);
            Assert.Greater(bot.Player.transform.position.y, 10f, "Looking up and moving forward climbs, fast with sprint");
        }

        [UnityTest]
        public IEnumerator Nothing_Sees_Or_Hears_The_Player()
        {
            yield return Box();
            Vector3 eye = new Vector3(0f, 1.6f, -5f);
            int reachedGuards = 0, played = 0;
            System.Action<Vector3, float> guards = (_, __) => reachedGuards++;
            System.Action<NoiseEvent> audio = _ => played++;
            Noise.Emitted += guards;
            Noise.Heard += audio;
            try
            {
                Assert.IsTrue(Sight.CanSee(eye, Vector3.forward, 90f, 20f, bot.Player, out _), "Control: seen without the mode");
                Assert.IsTrue(Sight.ClearLine(eye, bot.Player), "Control: within reach without the mode");
                Noise.Emit(Vector3.zero, 5f);
                Assert.AreEqual(1, reachedGuards, "Control: guards hear without the mode");

                Admin.Set(true, false);
                Assert.IsFalse(Sight.CanSee(eye, Vector3.forward, 90f, 20f, bot.Player, out _), "Seen in admin mode");
                Assert.IsFalse(Sight.ClearLine(eye, bot.Player), "Within reach in admin mode");
                Noise.Emit(Vector3.zero, 5f);
                Assert.AreEqual(1, reachedGuards, "Guards heard the player in admin mode");
                Assert.AreEqual(2, played, "His own noise still plays");
            }
            finally
            {
                Noise.Emitted -= guards;
                Noise.Heard -= audio;
            }
        }

        [UnityTest]
        public IEnumerator Night_Has_No_Alarm_And_No_Arrest()
        {
            yield return LoadL1(LevelPhase.Night);
            HeistState heist = HeistState.Instance;
            Admin.Set(true, false);
            heist.RaiseAlarm("test");
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "An alarm started in admin mode");
            heist.Arrest("The guard");
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "An arrest ended the night in admin mode");

            Admin.Set(false, false);
            heist.RaiseAlarm("test");
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Control: the alarm starts without the mode");
            heist.Arrest("The guard");
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current, "Control: the arrest ends the night without the mode");
        }

        [UnityTest]
        public IEnumerator Day_Visit_Is_Not_Ended_By_A_Witness()
        {
            yield return LoadL1(LevelPhase.Day);
            Recon recon = Recon.Instance;
            Assert.IsNotNull(recon, "Control: the day visit has a Recon");
            Admin.Set(true, false);
            recon.ReportSeen(ZoneAccess.Secure, "Staff");
            recon.Eject("Staff", Recon.EjectedForTheft);
            Assert.AreEqual(Recon.State.Visiting, recon.Current, "The visit ended in admin mode");

            Admin.Set(false, false);
            recon.ReportSeen(ZoneAccess.Secure, "Staff");
            Assert.AreEqual(Recon.State.Ejected, recon.Current, "Control: seen in a secure zone ends the visit");
        }

        [UnityTest]
        public IEnumerator F2_Loads_The_Other_Phase_With_Him_Where_He_Stood()
        {
            yield return LoadL1(LevelPhase.Night);
            Admin.Set(true, true);
            yield return null;
            yield return null;
            // In the air above the start: only flight keeps him there.
            Vector3 spot = bot.Player.transform.position + Vector3.up * 6f;
            bot.Player.Teleport(spot, 123f);
            FirstPersonController before = bot.Player;
            L1Walk walk = Object.FindAnyObjectByType<L1Walk>();
            Assert.IsNotNull(walk, "Control: L1 has its walk");
            walk.SwitchPhase();

            float waited = 0f;
            while (before != null && waited < 30f)
            {
                waited += Time.deltaTime;
                yield return null;
            }

            Assert.IsTrue(before == null, "The level did not reload within 30 s");
            for (int i = 0; i < 10; i++) yield return null;
            GameObject found = GameObject.Find("Player");
            Assert.IsNotNull(found, "The day has a player");
            FirstPersonController body = found.GetComponent<FirstPersonController>();
            Assert.AreEqual(LevelPhase.Day, Session.Phase, "F2 at night loads the day");
            Assert.IsTrue(body.Flying, "Flight survives the load");
            Assert.Less(Vector3.Distance(spot, body.transform.position), 0.05f, "He stands where he stood");
            Assert.AreEqual(123f, Mathf.Repeat(body.Yaw, 360f), 0.01f, "He looks where he looked");
        }

        [UnityTest]
        public IEnumerator F2_Changes_Nothing_In_A_Mission_Without_The_Mode()
        {
            yield return LoadL1(LevelPhase.Night);
            FirstPersonController before = bot.Player;
            Object.FindAnyObjectByType<L1Walk>().SwitchPhase();
            for (int i = 0; i < 10; i++) yield return null;
            Assert.AreEqual(LevelPhase.Night, Session.Phase, "F2 changed the phase of a mission");
            Assert.IsTrue(before != null, "F2 reloaded the level of a mission");
        }
    }
}