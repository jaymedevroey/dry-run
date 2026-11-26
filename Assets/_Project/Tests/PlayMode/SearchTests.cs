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
    // The level at night for the guard suites (search, hiding, glass): doors unlocked, safe shut, alarm panel unset,
    // the cameras switched off unless a test turns one back on.
    public sealed class GuardWorld
    {
        public static readonly string[] Cameras = { "Camera Showroom", "Camera Corridor", "Camera Strong Room" };

        public Bot Bot;
        public Guard Guard;
        public NavMeshAgent Agent;
        public HeistState Heist;

        public static IEnumerator Load(GuardWorld world, int heat = 0)
        {
            Session.Begin(LevelPhase.Night);
            Session.Heat = heat;
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            TestWorld.UnlockAll(false);
            TestWorld.DisarmAlarm();
            world.Bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            world.Heist = HeistState.Instance;
            world.Guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            world.Agent = world.Guard.GetComponent<NavMeshAgent>();
            foreach (string name in Cameras) Camera(name).gameObject.SetActive(false);
            yield return null;
        }

        public static SecurityCamera Camera(string name)
        {
            foreach (SecurityCamera camera in UnityEngine.Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Include))
                if (camera.name == name) return camera;
            Assert.Fail("No camera " + name);
            return null;
        }

        public static Door DoorNamed(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        // The guard put down at a spot facing a point, his walk stopped there.
        public IEnumerator Stage(Vector3 position, Vector3 lookAt)
        {
            Vector3 to = lookAt - position;
            to.y = 0f;
            Agent.Warp(position);
            Guard.transform.rotation = Quaternion.Euler(0f, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f);
            Agent.SetDestination(position);
            yield return null;
        }

        public IEnumerator Place(Vector3 position, float yaw)
        {
            Bot.Player.Teleport(position, yaw);
            yield return Bot.Wait(0.1f);
        }

        public IEnumerator Until(Func<bool> condition, float seconds, string what)
        {
            float elapsed = 0f;
            while (!condition() && elapsed < seconds)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.IsTrue(condition(), Describe($"{what} within {seconds:0.#}s"));
        }

        public string Describe(string message) =>
            $"{message}. Guard {Guard.Current} at {Guard.transform.position}, meter {Guard.Meter:0.00}, LKP {Guard.LastKnown}, " +
            $"phase {Heist.Current}, alarm {Heist.Kind} '{Heist.AlarmReason}'";

        public static Vector3 Anchor(string room)
        {
            RoomVolume volume = RoomVolume.Find(room);
            Assert.IsNotNull(volume, "No room " + room);
            return volume.anchor;
        }

        public static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }

    // M4.02 search (GDD 13.6): no omniscience, the sweep by the room graph, give-up, post, respond, vigilance.
    public class SearchTests
    {
        static readonly Vector3 CorridorSpot = new Vector3(4.4f, 0f, 10.5f);
        static readonly Vector3 Alley = new Vector3(4.4f, 0.02f, 16.5f);

        readonly GuardWorld w = new GuardWorld();

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return GuardWorld.Load(w);
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Chase_Runs_To_The_Last_Known_Position_Not_To_The_Player()
        {
            yield return w.Place(new Vector3(5f, 0.02f, 5f), 180f);
            yield return w.Stage(new Vector3(5f, 0f, 2f), new Vector3(5f, 0f, 5f));
            yield return w.Until(() => w.Guard.Current == Guard.State.Chase, 3f, "Control: the guard must see and chase the player");
            Assert.AreEqual(AlarmKind.Loud, w.Heist.Kind, w.Describe("Sight is a loud alarm"));
            Vector3 lastSeen = w.Bot.Player.transform.position;

            // Out of his sight in one step: the office, behind two closed doors and the corridor wall.
            Vector3 hidden = new Vector3(1.7f, 0.02f, 11.3f);
            w.Bot.Player.Teleport(hidden, 0f);
            yield return null;

            float closestToOld = float.MaxValue, closestDestination = float.MaxValue;
            bool searched = false;
            for (float t = 0f; t < 5f; t += Time.deltaTime)
            {
                yield return null;
                closestToOld = Mathf.Min(closestToOld, GuardWorld.Flat(w.Guard.transform.position, lastSeen));
                if (w.Agent.hasPath) closestDestination = Mathf.Min(closestDestination, GuardWorld.Flat(w.Agent.destination, hidden));
                Assert.IsTrue(w.Guard.LastKnown.HasValue);
                Assert.Less(Vector3.Distance(w.Guard.LastKnown.Value, lastSeen), 0.6f, w.Describe("The LKP moved without a sighting"));
                searched |= w.Guard.Current == Guard.State.Search;
            }

            Assert.Less(closestToOld, 1.5f, w.Describe("The guard did not run to where he last saw the player"));
            Assert.Greater(closestDestination, 4f, w.Describe("The guard steered towards the player he cannot see"));
            Assert.IsTrue(searched, w.Describe("2 s without sight must turn the chase into a search"));
            Assert.Less(GuardWorld.Flat(w.Guard.SearchOrigin, lastSeen), 0.6f, w.Describe("The search must start at the LKP"));
            Assert.AreEqual(HeistState.Phase.Alarm, w.Heist.Current);
        }

        [UnityTest]
        public IEnumerator Search_Sweeps_The_Origin_Room_And_The_Three_Nearest_Then_Patrols()
        {
            yield return w.Place(Alley, 0f);
            Assert.IsFalse(w.Guard.Vigilant, "Heat 0: the guard starts the night not vigilant");
            Assert.AreEqual(EscalationRules.SearchGiveUpSeconds, w.Guard.GiveUpSeconds);
            w.Guard.SearchFrom(CorridorSpot);
            Assert.AreEqual(Guard.State.Search, w.Guard.Current);
            CollectionAssert.AreEqual(new[] { "Corridor", "Showroom", "Workshop", "Office" }, w.Guard.SearchRooms,
                "LKP room plus the 3 nearest by the room graph, inside the building");

            string[] rooms = { "Corridor", "Showroom", "Workshop", "Office" };
            var reached = new float[rooms.Length];
            for (int i = 0; i < reached.Length; i++) reached[i] = -1f;
            float elapsed = 0f;
            while (w.Guard.Current == Guard.State.Search && elapsed < 70f)
            {
                elapsed += Time.deltaTime;
                for (int i = 0; i < rooms.Length; i++)
                    if (reached[i] < 0f && GuardWorld.Flat(w.Guard.transform.position, GuardWorld.Anchor(rooms[i])) < 0.6f &&
                        (i == 0 || reached[i - 1] >= 0f))
                        reached[i] = elapsed;
                Assert.AreEqual(Guard.State.Search, w.Guard.Current);
                yield return null;
            }

            for (int i = 0; i < rooms.Length; i++) Assert.GreaterOrEqual(reached[i], 0f, w.Describe($"Anchor of {rooms[i]} not reached in order"));
            for (int i = 1; i < rooms.Length; i++)
                Assert.GreaterOrEqual(reached[i] - reached[i - 1], EscalationRules.SearchLookSeconds,
                    $"Less than the 4 s look-around at {rooms[i - 1]}");
            Assert.Less(elapsed, EscalationRules.SearchGiveUpSeconds, w.Describe("The sweep took longer than the give-up"));
            Assert.AreEqual(Guard.State.Patrol, w.Guard.Current, w.Describe("No alarm known: back to patrol"));
            Assert.IsTrue(w.Guard.Vigilant, "Vigilant after any search");
            Assert.AreEqual(EscalationRules.SearchGiveUpSecondsVigilant, w.Guard.GiveUpSeconds);
            Assert.AreEqual(HeistState.Phase.Stealth, w.Heist.Current);
            Debug.Log($"[DryRun] Search sweep: anchors at {string.Join(", ", reached)} s, patrol at {elapsed:0.0} s");
        }

        [UnityTest]
        public IEnumerator Search_Gives_Up_At_The_Timer_Even_With_Rooms_Left()
        {
            yield return w.Place(Alley, 0f);
            w.Guard.searchGiveUp = 10f;
            w.Guard.SearchFrom(CorridorSpot);
            float elapsed = 0f;
            bool office = false;
            while (w.Guard.Current == Guard.State.Search && elapsed < 20f)
            {
                elapsed += Time.deltaTime;
                office |= GuardWorld.Flat(w.Guard.transform.position, GuardWorld.Anchor("Office")) < 0.6f;
                yield return null;
            }

            Assert.AreEqual(Guard.State.Patrol, w.Guard.Current, w.Describe("Still searching past the give-up time"));
            Assert.AreEqual(10f, elapsed, 0.1f, "Gave up at the wrong time");
            Assert.IsFalse(office, "Control: the sweep must not have finished before the timer");
        }

        [UnityTest]
        public IEnumerator Search_During_A_Known_Alarm_Ends_At_The_Front_Door_Post()
        {
            yield return w.Place(new Vector3(5f, 0.02f, 5f), 180f);
            yield return w.Stage(new Vector3(5f, 0f, 2f), new Vector3(5f, 0f, 5f));
            yield return w.Until(() => w.Guard.Current == Guard.State.Chase, 3f, "Control: the guard must see the player");
            w.Bot.Player.Teleport(Alley, 0f);
            yield return w.Until(() => w.Guard.Current == Guard.State.Search, 4f, "Lost contact must start a search");
            Assert.AreEqual(3.2f, w.Agent.speed, 0.01f, "Search in a known alarm runs at 3.2 m/s");
            yield return w.Until(() => w.Guard.Current == Guard.State.Post, EscalationRules.SearchGiveUpSeconds + 1f,
                "The search must end in the post during an alarm");
            yield return w.Until(() => GuardWorld.Flat(w.Guard.transform.position, EscalationRules.L1GuardPost) < 0.5f, 15f,
                "The guard did not reach his post inside the front door");
            yield return w.Bot.Wait(1.5f);
            Assert.AreEqual(Guard.State.Post, w.Guard.Current);
            Assert.Less(Mathf.Abs(Mathf.DeltaAngle(w.Guard.transform.eulerAngles.y, 180f)), 5f, "At the post he faces the street");
        }

        [UnityTest]
        public IEnumerator Loud_Alarm_With_A_Source_Sends_The_Guard_There_At_Respond_Speed()
        {
            yield return w.Place(Alley, 0f);
            Vector3 source = new Vector3(4.4f, 0f, 12.2f);
            w.Heist.RaiseAlarm(AlarmKind.Loud, "test sensor", source);
            yield return null;
            Assert.AreEqual(Guard.State.Respond, w.Guard.Current, w.Describe("A loud alarm with a source"));
            Assert.AreEqual(EscalationRules.RespondSpeed, w.Agent.speed, 0.01f);
            Assert.IsTrue(w.Guard.KnowsAlarm);
            yield return w.Until(() => w.Guard.Current != Guard.State.Respond, 30f, "The guard never arrived at the source");
            Assert.AreEqual(Guard.State.Search, w.Guard.Current, w.Describe("Arrived with nothing seen: search"));
            Assert.Less(GuardWorld.Flat(w.Guard.transform.position, source), 1f, w.Describe("He searched from somewhere else"));
            Assert.Less(GuardWorld.Flat(w.Guard.SearchOrigin, source), 0.6f);
        }

        [UnityTest]
        public IEnumerator Loud_Alarm_Without_A_Source_Starts_A_Search_Where_He_Is()
        {
            yield return w.Place(Alley, 0f);
            yield return w.Bot.Wait(1f);
            Vector3 at = w.Guard.transform.position;
            w.Heist.RaiseAlarm(AlarmKind.Loud, "test", null);
            yield return null;
            Assert.AreEqual(Guard.State.Search, w.Guard.Current, w.Describe("A loud alarm without a source"));
            Assert.Less(GuardWorld.Flat(w.Guard.SearchOrigin, at), 0.6f);
        }

        [UnityTest]
        public IEnumerator Silent_Alarm_Does_Not_Reach_The_Guard()
        {
            yield return w.Place(Alley, 0f);
            yield return w.Bot.Wait(0.5f);
            w.Heist.RaiseAlarm(AlarmKind.Silent, "test silent", new Vector3(4.4f, 0f, 12.2f));
            Assert.AreEqual(HeistState.Phase.Alarm, w.Heist.Current, "Control: the silent alarm must be accepted");
            for (float t = 0f; t < 10f; t += Time.deltaTime)
            {
                yield return null;
                Assert.AreEqual(Guard.State.Patrol, w.Guard.Current, w.Describe($"Patrol changed at {t:0.0}s"));
                Assert.AreEqual(w.Guard.patrolSpeed, w.Agent.speed, 0.01f, "Patrol pace changed");
                Assert.IsFalse(w.Guard.KnowsAlarm);
            }

            bool onRoute = false;
            foreach (Vector3 point in w.Guard.route) onRoute |= GuardWorld.Flat(point, w.Agent.destination) < 0.3f;
            Assert.IsTrue(onRoute, w.Describe("He left his route"));
        }

        [UnityTest]
        public IEnumerator Heat_Two_Starts_The_Guard_Vigilant_And_He_Sees_Faster()
        {
            float normal = 0f;
            yield return DetectionTime(t => normal = t);
            Assert.IsFalse(w.Guard.Vigilant);

            yield return GuardWorld.Load(w, EscalationRules.HeatVigilantGuard);
            Assert.IsTrue(w.Guard.Vigilant, "Heat 2: the guard starts vigilant");
            Assert.AreEqual(EscalationRules.SearchGiveUpSecondsVigilant, w.Guard.GiveUpSeconds);
            float vigilant = 0f;
            yield return DetectionTime(t => vigilant = t);

            Debug.Log($"[DryRun] Detection up the corridor at 6 m: {normal:0.00} s normal, {vigilant:0.00} s vigilant");
            Assert.AreEqual(normal * EscalationRules.VigilantDetectionScale, vigilant, normal * 0.08f,
                "Vigilant detection must take 0.75 of the time");
        }

        // A standing player 6 m up the corridor from a guard who is held where he stands: seconds until the meter is full.
        IEnumerator DetectionTime(Action<float> result)
        {
            Vector3 stand = new Vector3(4.4f, 0f, 7.6f);
            yield return w.Stage(stand, stand + Vector3.back);
            yield return w.Place(new Vector3(4.4f, 0.02f, 13.6f), 180f);
            Assert.AreEqual(0f, w.Guard.Meter, "Control: the guard must not see the player before he turns");
            float elapsed = 0f;
            while (w.Guard.Meter < 1f && elapsed < 5f)
            {
                w.Agent.Warp(stand);
                w.Guard.transform.rotation = Quaternion.identity;
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.GreaterOrEqual(w.Guard.Meter, 1f, w.Describe("The guard never saw the player"));
            result(elapsed);
        }
    }
}
