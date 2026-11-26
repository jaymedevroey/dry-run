using System;
using System.Collections;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    public class AwarenessTests
    {
        static readonly Vector3 CorridorSpot = new Vector3(4.4f, 0f, 10.5f);
        static readonly Vector3 CorridorByWorkshop = new Vector3(4.4f, 0f, 8.25f);
        static readonly Vector3 ShowroomSpot = new Vector3(3f, 0f, 3f);

        Bot bot;
        Guard guard;
        NavMeshAgent agent;
        HeistState heist;
        WorldState world;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            heist = HeistState.Instance;
            guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            agent = guard.GetComponent<NavMeshAgent>();
            foreach (string name in new[] { "Camera Showroom", "Camera Corridor", "Camera Strong Room" })
                GameObject.Find("Level/Security/" + name).SetActive(false);
            TestWorld.DisarmAlarm();
            yield return null;
            world = WorldState.Ensure();
            Assert.AreEqual(0, world.NoticedCount);
        }

        // Leave an empty scene behind: tests that sort after this class build their own floor at the origin.
        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            Scene level = SceneManager.GetActiveScene();
            SceneManager.SetActiveScene(SceneManager.CreateScene("Awareness Empty"));
            yield return SceneManager.UnloadSceneAsync(level);
        }

        [UnityTest]
        public IEnumerator Open_Door_Is_Noticed_Closed_By_The_Guard_And_Counted_Once()
        {
            Door door = DoorNamed("Workshop Door");
            door.Open(CorridorByWorkshop);
            yield return Stage(CorridorSpot, door.DoorwayCenter);

            yield return Until(() => world.NoticedCount == 1 && guard.Current == Guard.State.Investigate, 2f,
                "Guard did not notice the open Workshop Door");
            yield return Until(() => !door.IsOpen, 20f, "Guard did not close the door he noticed");
            yield return Until(() => guard.Current == Guard.State.Patrol, 15f, "Guard did not return to patrol");

            Assert.AreEqual(1, world.NoticedCount, Describe("One open door must count as one anomaly"));
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
        }

        [UnityTest]
        public IEnumerator Doors_The_Guard_Opens_On_A_Full_Lap_Are_Not_Anomalies()
        {
            bool sawDoorOpen = false;
            float elapsed = 0f;
            while (guard.Laps < 1 && elapsed < 150f)
            {
                elapsed += Time.deltaTime;
                foreach (Transform child in GameObject.Find("Level/Doors").transform)
                    sawDoorOpen |= child.GetComponent<Door>().IsOpen;
                Assert.AreEqual(0, world.NoticedCount, Describe($"Guard flagged his own door at {elapsed:0.0}s"));
                yield return null;
            }

            Assert.GreaterOrEqual(guard.Laps, 1, Describe($"No full lap after {elapsed:0}s"));
            Assert.IsTrue(sawDoorOpen, "The guard never opened a door, so the test proved nothing");
            Assert.AreEqual(0, world.NoticedCount, Describe("Own doors counted as anomalies"));
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
        }

        // Evidence (GDD 13.6): a search from the spot and his pendant, a silent alarm.
        [UnityTest]
        public IEnumerator Missing_Loot_In_View_Is_Evidence_A_Search_And_A_Silent_Report()
        {
            Loot loot = MakeLoot(new Vector3(3f, 0.9f, 5.5f));
            yield return Stage(new Vector3(3f, 0f, 1.4f), loot.transform.position);
            yield return bot.Wait(0.5f);
            Assert.AreEqual(0, world.NoticedCount, Describe("Loot that is still there was flagged"));
            Assert.AreEqual(Guard.State.Patrol, guard.Current);

            loot.gameObject.SetActive(false);
            yield return Until(() => world.NoticedCount == 1 && guard.Current == Guard.State.Search, 2f,
                "Guard did not notice the missing loot");
            AssertSilentReport();
            yield return Until(() => Flat(guard.transform.position, loot.transform.position) <= 1.5f, 15f,
                "Guard did not walk to the empty spot");
            Assert.AreEqual(1, world.NoticedCount);
        }

        [UnityTest]
        public IEnumerator Missing_Loot_On_The_Route_Is_Noticed()
        {
            Loot cash = GameObject.Find("Level/Loot/cash box").GetComponent<Loot>();
            Vector3 spot = cash.transform.position;
            yield return Stage(new Vector3(2.2f, 0f, 10.8f), new Vector3(0.8f, 0f, 10.8f));
            yield return bot.Wait(0.3f);
            Assert.AreEqual(0, world.NoticedCount, Describe("Cash box is still on its shelf"));

            cash.gameObject.SetActive(false);
            yield return Until(() => world.NoticedCount == 1, 2f, "Guard did not notice the cash box missing from the Office shelf");
            Assert.AreEqual(Guard.State.Search, guard.Current, Describe($"Spot {spot}"));
            AssertSilentReport();
        }

        [UnityTest]
        public IEnumerator Forced_Lock_Is_Noticed_But_An_Intact_One_Is_Not()
        {
            Door door = DoorNamed("Workshop Door");
            var latch = door.gameObject.AddComponent<Lock>();
            world.Register(latch);
            yield return Stage(CorridorSpot, door.DoorwayCenter);
            yield return bot.Wait(0.5f);
            Assert.AreEqual(0, world.NoticedCount, Describe("An intact lock was flagged"));
            Assert.AreEqual(Guard.State.Patrol, guard.Current);

            latch.Unlock(true);
            yield return Until(() => world.NoticedCount == 1 && guard.Current == Guard.State.Search, 2f,
                "Guard did not notice the forced lock");
            AssertSilentReport();
            yield return Until(() => Flat(guard.transform.position, door.DoorwayCenter) <= 2.5f, 15f,
                "Guard did not go and look at the door");
        }

        [UnityTest]
        public IEnumerator The_Same_Anomaly_Is_Not_Reported_Twice()
        {
            Loot loot = MakeLoot(new Vector3(3f, 0.9f, 5.5f));
            yield return Stage(new Vector3(3f, 0f, 1.4f), loot.transform.position);
            loot.gameObject.SetActive(false);
            yield return Until(() => world.NoticedCount == 1 && guard.Current == Guard.State.Search, 2f, "Guard did not notice the missing loot");
            Vector3 origin = guard.SearchOrigin;
            yield return bot.Wait(6f);

            yield return Stage(new Vector3(3f, 0f, 1.4f), loot.transform.position);
            yield return bot.Wait(2f);
            Assert.AreEqual(1, world.NoticedCount, Describe("Missing loot was noticed a second time"));
            Assert.AreEqual(Guard.State.Search, guard.Current);
            Assert.Less(Flat(guard.SearchOrigin, origin), 0.1f, Describe("The same spot restarted the search"));
        }

        [UnityTest]
        public IEnumerator A_Door_Opened_Again_After_Being_Closed_Is_Noticed_Again()
        {
            Door door = DoorNamed("Workshop Door");
            door.Open(CorridorByWorkshop);
            yield return Stage(CorridorSpot, door.DoorwayCenter);
            yield return Until(() => world.NoticedCount == 1, 2f, "Guard did not notice the open door");
            yield return Until(() => !door.IsOpen, 20f, "Guard did not close the door");
            yield return Until(() => guard.Current == Guard.State.Patrol, 15f, "Guard did not return to patrol");

            door.Open(CorridorByWorkshop);
            yield return Stage(CorridorSpot, door.DoorwayCenter);
            yield return Until(() => world.NoticedCount == 2, 2f, "Guard did not notice the door being opened again");
        }

        // Weak signs (GDD 13.6): one open door is investigated and shut; the third of the night is reported like evidence.
        [UnityTest]
        public IEnumerator Three_Open_Doors_Are_A_Silent_Report_And_A_Search()
        {
            var doors = new[]
            {
                (DoorNamed("Workshop Door"), CorridorSpot),
                (DoorNamed("Office Door"), new Vector3(4.4f, 0f, 10.75f)),
                (DoorNamed("Staff Room Door"), new Vector3(4.4f, 0f, 12.6f)),
            };

            for (int i = 0; i < doors.Length; i++)
            {
                (Door door, Vector3 stand) = doors[i];
                door.Open(stand);
                yield return Stage(stand, door.DoorwayCenter);
                int expected = i + 1;
                yield return Until(() => world.NoticedCount == expected, 2f, $"Guard did not notice open door {expected}");
                Assert.AreEqual(expected, world.WeakSigns);
                if (i < doors.Length - 1)
                {
                    Assert.AreEqual(Guard.State.Investigate, guard.Current, Describe($"Open door {expected} is a weak sign"));
                    Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, Describe($"Reported after only {expected} open doors"));
                    yield return Until(() => !door.IsOpen, 20f, $"Guard did not shut open door {expected}");
                }
            }

            Assert.AreEqual(Guard.State.Search, guard.Current, Describe("The third open door must start a search"));
            AssertSilentReport();
        }

        [UnityTest]
        public IEnumerator An_Open_Safe_Is_Evidence()
        {
            Safe safe = UnityEngine.Object.FindAnyObjectByType<Safe>();
            Vector3 front = new Vector3(7.6f, 0f, 13.3f);
            yield return Stage(front, safe.transform.position);
            yield return bot.Wait(0.5f);
            Assert.AreEqual(0, world.NoticedCount, Describe("A shut safe was flagged"));

            TestWorld.UnlockAll();
            Assert.IsTrue(safe.IsOpen, "Control: the safe must be open");
            yield return Until(() => world.NoticedCount == 1 && guard.Current == Guard.State.Search, 2f, "Guard did not notice the open safe");
            AssertSilentReport();
        }

        [UnityTest]
        public IEnumerator Anomaly_Behind_A_Closed_Door_Is_Not_Noticed_Until_The_Door_Is_Open()
        {
            Door door = DoorNamed("Workshop Door");
            Loot loot = MakeLoot(new Vector3(8f, 0.9f, 8.25f));
            loot.gameObject.SetActive(false);

            yield return Stage(CorridorByWorkshop, new Vector3(8f, 0f, 8.25f));
            yield return bot.Wait(1.5f);
            Assert.IsFalse(door.IsOpen);
            Assert.AreEqual(0, world.NoticedCount, Describe("Guard noticed loot through a closed door"));
            Assert.AreEqual(Guard.State.Patrol, guard.Current);

            world.MarkAiOpened(door);
            door.Open(CorridorByWorkshop);
            yield return Stage(CorridorByWorkshop, new Vector3(8f, 0f, 8.25f));
            yield return Until(() => world.NoticedCount == 1, 2f, "Control failed: loot behind the open door was not noticed");
        }

        [UnityTest]
        public IEnumerator Anomaly_Outside_The_Cone_Is_Not_Noticed_Until_The_Guard_Turns()
        {
            Loot loot = MakeLoot(new Vector3(3f, 0.9f, 1f));
            loot.gameObject.SetActive(false);

            yield return Stage(ShowroomSpot, new Vector3(3f, 0f, 9f));
            yield return bot.Wait(1.5f);
            Assert.AreEqual(0, world.NoticedCount, Describe("Guard noticed loot behind his back"));
            Assert.AreEqual(Guard.State.Patrol, guard.Current);

            yield return Stage(ShowroomSpot, new Vector3(3f, 0f, 0f));
            yield return Until(() => world.NoticedCount == 1, 2f, "Control failed: loot in front of the guard was not noticed");
        }

        void AssertSilentReport()
        {
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, Describe("Evidence must be reported"));
            Assert.AreEqual(AlarmKind.Silent, heist.Kind, Describe("His pendant is a silent alarm"));
            Assert.AreEqual(WorldState.AlarmReason, heist.AlarmReason);
            Assert.IsTrue(heist.AlarmSource.HasValue);
            Assert.IsFalse(heist.LockdownEngaged);
            Assert.IsTrue(guard.KnowsAlarm, "He knows he pressed his pendant");
        }

        IEnumerator Stage(Vector3 position, Vector3 lookAt)
        {
            Vector3 to = lookAt - position;
            to.y = 0f;
            agent.Warp(position);
            guard.transform.rotation = Quaternion.Euler(0f, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f);
            agent.SetDestination(position);
            yield return null;
        }

        IEnumerator Until(Func<bool> condition, float seconds, string what)
        {
            float elapsed = 0f;
            while (!condition() && elapsed < seconds)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.IsTrue(condition(), Describe($"{what} within {seconds:0}s"));
        }

        string Describe(string message) =>
            $"{message}. Guard {guard.Current} at {guard.transform.position}, noticed {world.NoticedCount}, phase {heist.Current}";

        Loot MakeLoot(Vector3 position)
        {
            var thing = new GameObject("Test Loot");
            thing.transform.position = position;
            var loot = thing.AddComponent<Loot>();
            world.Register(loot);
            return loot;
        }

        static Door DoorNamed(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}
