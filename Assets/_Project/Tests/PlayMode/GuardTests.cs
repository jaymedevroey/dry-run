using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    public class GuardTests
    {
        Bot bot;
        Guard guard;
        HeistState heist;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            TestWorld.UnlockAll(false);
            TestWorld.DisarmAlarm();
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            heist = HeistState.Instance;
            guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            foreach (string name in new[] { "Camera Showroom", "Camera Corridor", "Camera Strong Room" })
                GameObject.Find("Level/Security/" + name).SetActive(false);
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Guard_Walks_A_Full_Patrol_Lap_And_Closes_Doors_Behind_Him()
        {
            float elapsed = 0f;
            while (guard.Laps < 1 && elapsed < 150f)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.GreaterOrEqual(guard.Laps, 1, $"No full lap after {elapsed:0}s; guard is {guard.Current} at {guard.transform.position}");
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
            Assert.AreEqual(0f, heist.Awareness, "Player in the street must stay unseen");

            yield return bot.Wait(4f);
            int open = 0;
            foreach (Transform child in GameObject.Find("Level/Doors").transform)
                if (child.GetComponent<Door>().IsOpen) open++;
            Assert.LessOrEqual(open, 1, "Guard left more than one door open behind him");
        }

        [UnityTest]
        public IEnumerator Player_In_The_Cone_Raises_The_Alarm()
        {
            Vector3 spot = guard.transform.position + guard.transform.forward * 3f + Vector3.up * 0.02f;
            yield return Place(spot, guard.transform.eulerAngles.y + 180f);

            float elapsed = 0f;
            while (heist.Current == HeistState.Phase.Stealth && elapsed < 4f)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, $"Meter {guard.Meter:0.00}, guard {guard.Current}");
            Assert.AreEqual("The guard saw you.", heist.AlarmReason);
            Assert.AreEqual(AlarmKind.Loud, heist.Kind, "Sight is a loud alarm: his pendant to the panel");
            Assert.IsTrue(heist.AlarmSource.HasValue);
            Assert.Less(Flat(heist.AlarmSource.Value, bot.Player.transform.position), 0.5f, "The source is where he saw the player");
            Assert.AreEqual(Guard.State.Chase, guard.Current);
        }

        [UnityTest]
        public IEnumerator Player_Behind_A_Closed_Door_Is_Never_Seen()
        {
            yield return Place(new Vector3(8.5f, 0.02f, 10.6f), 0f);
            Assert.AreEqual("Stockroom", bot.Room);

            float elapsed = 0f, closest = float.MaxValue;
            bool exposed = false;
            while (elapsed < 90f && (elapsed < 15f || closest > 4f || !exposed))
            {
                elapsed += Time.deltaTime;
                closest = Mathf.Min(closest, Vector3.Distance(guard.transform.position, bot.Player.transform.position));
                Vector3 toPlayer = bot.Player.transform.position + Vector3.up - guard.eye.position;
                exposed |= toPlayer.magnitude < guard.range && Vector3.Angle(guard.eye.forward, toPlayer) < guard.fov * 0.5f;
                Assert.AreEqual(0f, heist.Awareness, $"Seen at {elapsed:0.0}s, guard at {guard.transform.position}");
                Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
                yield return null;
            }

            Assert.Less(closest, 4f, "Guard never came near the door, the test proved nothing");
            Assert.IsTrue(exposed, "Player was never inside the guard's cone and range, so occlusion was not tested");
        }

        [UnityTest]
        public IEnumerator Noise_Draws_The_Guard_Who_Then_Returns_To_Patrol()
        {
            yield return bot.Wait(0.5f);
            Assert.AreEqual(Guard.State.Patrol, guard.Current);

            Vector3 source = new Vector3(8.5f, 0f, 3f);
            Noise.Emit(source, 9f);
            yield return null;
            Assert.AreEqual(Guard.State.Investigate, guard.Current);

            float elapsed = 0f;
            float closest = float.MaxValue;
            while (elapsed < 20f && closest > 1.5f)
            {
                elapsed += Time.deltaTime;
                closest = Mathf.Min(closest, Flat(guard.transform.position, source));
                yield return null;
            }

            Assert.LessOrEqual(closest, 1.5f, $"Guard never reached the noise, closest {closest:0.0} m");

            elapsed = 0f;
            while (guard.Current == Guard.State.Investigate && elapsed < 15f)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.AreEqual(Guard.State.Patrol, guard.Current);
        }

        [UnityTest]
        public IEnumerator Noise_Out_Of_Range_Is_Ignored()
        {
            yield return bot.Wait(0.5f);
            Noise.Emit(new Vector3(8.5f, 0f, 12.5f), 3.5f);
            yield return null;
            Assert.AreEqual(Guard.State.Patrol, guard.Current);
        }

        [UnityTest]
        public IEnumerator Sprinting_Makes_Noise_And_Crouching_Does_Not()
        {
            var events = new List<float>();
            void Record(Vector3 position, float radius) => events.Add(radius);
            Noise.Emitted += Record;
            try
            {
                yield return Place(new Vector3(-6f, 0.02f, -4f), 90f);

                bot.Input.frame.move = Vector2.up;
                bot.Input.frame.crouch = true;
                yield return bot.Wait(3f);
                Assert.AreEqual(0, events.Count, "Crouch-walking must be silent");

                bot.Input.frame.crouch = false;
                yield return bot.Wait(0.5f);
                events.Clear();
                bot.Input.frame.sprint = true;
                yield return bot.Wait(2f);
                bot.Input.frame.move = Vector2.zero;
                Assert.GreaterOrEqual(events.Count, 3, "Sprinting for 2 s covers 11 m, about 6 strides");
                Assert.AreEqual(9f, events[0]);
            }
            finally
            {
                Noise.Emitted -= Record;
            }
        }

        // The alarm does not tell him where the player is: he goes to the source, sees the player on the way, chases.
        [UnityTest]
        public IEnumerator Guard_Responds_To_A_Loud_Alarm_Then_Sees_Chases_And_Catches_The_Player()
        {
            yield return Place(new Vector3(8.5f, 0.02f, 5.5f), 0f);
            heist.RaiseAlarm(AlarmKind.Loud, "test sensor", new Vector3(8f, 0f, 4.8f));
            yield return null;
            Assert.AreEqual(Guard.State.Respond, guard.Current);

            float elapsed = 0f;
            bool chased = false;
            while (heist.Current == HeistState.Phase.Alarm && elapsed < 30f)
            {
                elapsed += Time.deltaTime;
                chased |= guard.Current == Guard.State.Chase;
                if (!chased) Assert.Less(guard.Meter, 1f);
                yield return null;
            }

            Assert.IsTrue(chased, "He must have seen and chased the player");
            Assert.AreEqual(Guard.State.Chase, guard.Current);
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current, $"Not caught after {elapsed:0}s, guard at {guard.transform.position}");
            Assert.IsFalse(heist.Won);
            Assert.AreEqual("The guard caught you.", heist.Outcome);
            Assert.Less(Flat(guard.transform.position, bot.Player.transform.position), 1.5f);
        }

        // Before any sighting a loud alarm sends him to the source; the player standing elsewhere is not where he goes.
        [UnityTest]
        public IEnumerator Loud_Alarm_Does_Not_Tell_The_Guard_Where_The_Player_Is()
        {
            yield return Place(new Vector3(1.7f, 0.02f, 13.3f), 0f);
            Vector3 source = new Vector3(4.4f, 0f, 13.2f);
            heist.RaiseAlarm(AlarmKind.Loud, "test sensor", source);
            for (float t = 0f; t < 2.5f; t += Time.deltaTime)
            {
                yield return null;
                Assert.AreEqual(Guard.State.Respond, guard.Current);
                Assert.Less(Flat(guard.GetComponent<UnityEngine.AI.NavMeshAgent>().destination, source), 1f, "He is heading somewhere else");
            }

            Assert.IsFalse(guard.LastKnown.HasValue, "No sighting, no last known position");
        }

        IEnumerator Place(Vector3 position, float yaw)
        {
            bot.Player.Teleport(position, yaw);
            yield return bot.Wait(0.1f);
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}
