using System;
using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using Object = UnityEngine.Object;

namespace DryRun.Tests
{
    // GDD 13.5 police posts, until the level package places them (EscapePass). Used only when the scene has none.
    public static class PoliceFixture
    {
        public static readonly Vector3 FirstCar = new Vector3(-2f, 0f, -5f);     // patrol car, west on the street
        public static readonly Vector3 SecondCar = new Vector3(16f, 0f, -5f);    // second car, east on the street
        public static readonly Vector3 Van = new Vector3(3f, 0f, -5f);           // van with the keyholder

        public static void EnsurePosts()
        {
            if (Object.FindObjectsByType<PolicePost>(FindObjectsInactive.Include).Length > 0) return;
            var root = new GameObject("Police Posts (test fixture)").transform;
            Add(root, "Post 1 Front", 1, PolicePost.Role.Perimeter, new Vector3(5f, 0f, -2.5f), 0f, 45f, "Front door, shop windows", FirstCar);
            Add(root, "Post 1 Alley", 1, PolicePost.Role.Perimeter, new Vector3(4.4f, 0f, 17.4f), 180f, 45f, "Back door, roof ladder foot", FirstCar);
            Add(root, "Post 2 Side Passage", 2, PolicePost.Role.Perimeter, new Vector3(10.85f, 0f, -0.8f), 0f, 30f, "Side passage", SecondCar);
            Add(root, "Post 2 Alley East", 2, PolicePost.Role.Perimeter, new Vector3(14f, 0f, 16.2f), 270f, 45f, "Light-well grate", SecondCar);
            Add(root, "Post 3 Entry A", 3, PolicePost.Role.Entry, new Vector3(4.2f, 0f, -1.6f), 0f, 45f, "Front door", Van);
            Add(root, "Post 3 Entry B", 3, PolicePost.Role.Entry, new Vector3(5f, 0f, -1.9f), 0f, 45f, "Front door", Van);
            Add(root, "Post 3 Entry C", 3, PolicePost.Role.Entry, new Vector3(5.8f, 0f, -1.6f), 0f, 45f, "Front door", Van);
        }

        static void Add(Transform root, string name, int stage, PolicePost.Role role, Vector3 position, float yaw,
            float sweep, string watches, Vector3 car)
        {
            var post = new GameObject(name).AddComponent<PolicePost>();
            post.transform.SetParent(root, false);
            post.transform.position = position;
            post.stage = stage;
            post.role = role;
            post.position = position;
            post.yaw = yaw;
            post.sweep = sweep;
            post.watches = watches;
            post.carStand = car;
        }

        // The stage-1 perimeter post that watches the back door: the one nearest to it.
        public static PolicePost AlleyPost() => Nearest(1, PolicePost.Role.Perimeter, PoliceTests.BackDoorOutside);

        public static PolicePost FrontPost() => Nearest(1, PolicePost.Role.Perimeter, new Vector3(5f, 0f, -1f));

        static PolicePost Nearest(int stage, PolicePost.Role role, Vector3 to)
        {
            PolicePost best = null;
            foreach (PolicePost post in PoliceResponse.PostsFor(stage))
                if (post.role == role && (best == null ||
                    Vector3.Distance(post.position, to) < Vector3.Distance(best.position, to))) best = post;
            Assert.IsNotNull(best, $"No stage {stage} {role} post");
            return best;
        }

        public static PoliceOfficer OfficerAt(PolicePost post)
        {
            PoliceResponse police = PoliceResponse.Instance;
            foreach (PoliceOfficer officer in police.Officers)
                if (officer != null && officer.post == post) return officer;
            return null;
        }
    }

    // A restraint that always holds: stands in for a maglock in lockdown without the alarm package.
    sealed class HeldRestraint : IDoorRestraint
    {
        public bool Holding => true;
    }

    // M4.05 police response (GDD 13.5).
    public class PoliceTests
    {
        public static readonly Vector3 BackDoorOutside = new Vector3(4.4f, 0.02f, 15.2f);
        static readonly Vector3 StaffRoom = new Vector3(2.4f, 0.02f, 13.3f);
        static readonly Vector3 Utility = new Vector3(8.4f, -2.58f, 12.5f);
        static readonly Vector3 CorridorByBackDoor = new Vector3(4.4f, 0.02f, 12.6f);
        static readonly Vector3 AlleyInSight = new Vector3(1f, 0.02f, 15f);

        Bot bot;
        HeistState heist;
        PoliceResponse police;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            TestWorld.UnlockAll();
            TestWorld.DisarmAlarm();
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            heist = HeistState.Instance;
            police = PoliceResponse.Instance;
            GameObject.Find("Level/Security/Guard").SetActive(false);
            foreach (string name in new[] { "Camera Showroom", "Camera Corridor", "Camera Strong Room" })
                GameObject.Find("Level/Security/" + name).SetActive(false);
            PoliceFixture.EnsurePosts();
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            Time.captureFramerate = 0;
            Session.Heat = 0;
        }

        [UnityTest]
        public IEnumerator Stages_Arrive_At_60_150_240_Seconds_After_The_First_Alarm() =>
            AssertStages(0, new[] { 60f, 150f, 240f });

        [UnityTest]
        public IEnumerator Heat_3_Brings_The_Stages_At_45_112_And_180_Seconds() =>
            AssertStages(3, new[] { 45f, 112.5f, 180f });

        IEnumerator AssertStages(int heat, float[] expected)
        {
            Session.Heat = heat;
            Assert.IsNotNull(police, "Control: the night has a PoliceResponse");
            bot.Player.Teleport(StaffRoom, 0f);
            yield return bot.Wait(0.2f);
            Assert.AreEqual(0, police.Stage);
            Assert.AreEqual(0f, police.PoliceTimer, "No clock before the first alarm");

            heist.RaiseAlarm(AlarmKind.Silent, "test", null);
            var arrived = new float[4];
            var counts = new int[4];
            bool secondAlarm = false;
            var posted = new HashSet<PoliceOfficer>();
            float justBefore = -1f;
            int stageJustBefore = -1;
            while (police.Stage < 3)
            {
                yield return null;
                Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, $"The run ended at {police.SinceAlarm:0.00} s: {heist.Outcome}");
                Assert.Less(police.SinceAlarm, expected[2] + 1f, "Stage 3 never came");
                if (!secondAlarm && police.SinceAlarm >= 30f)
                {
                    secondAlarm = true;
                    float before = police.SinceAlarm;
                    heist.RaiseAlarm(AlarmKind.Loud, "a second alarm", null);
                    yield return null;
                    Assert.Greater(police.SinceAlarm, before, "A later alarm must not restart the clock");
                }

                if (justBefore < 0f && police.SinceAlarm >= expected[0] - 1f)
                {
                    justBefore = police.SinceAlarm;
                    stageJustBefore = police.Stage;
                    Assert.AreEqual(0, police.Officers.Count, $"Officers on scene at {justBefore:0.00} s");
                }

                foreach (PoliceOfficer officer in police.Officers)
                {
                    if (officer.Current == PoliceOfficer.State.Approach || !posted.Add(officer)) continue;
                    Debug.Log($"[DryRun] Heat {heat}: {officer.name} at his post at {police.SinceAlarm:0.0} s, " +
                        $"{officer.transform.position} (post {officer.post.position})");
                    Assert.Less(Flat(officer.transform.position, officer.post.position), 0.5f, $"{officer.name} stopped short of his post");
                }

                for (int stage = 1; stage <= 3; stage++)
                {
                    if (arrived[stage] > 0f || police.Stage < stage) continue;
                    arrived[stage] = police.SinceAlarm;
                    counts[stage] = police.Officers.Count;
                    for (int i = counts[stage - 1]; i < counts[stage]; i++)
                    {
                        PoliceOfficer officer = police.Officers[i];
                        Debug.Log($"[DryRun] {officer.name} gets out at {officer.transform.position}");
                        Assert.Less(Flat(officer.transform.position, Car(officer.post)), 0.6f,
                            $"{officer.name} must get out at his car stand, not at {officer.transform.position}");
                    }
                }
            }

            Assert.AreEqual(0, stageJustBefore, $"Stage at {justBefore:0.00} s");
            int expectedCount = 0;
            for (int stage = 1; stage <= 3; stage++)
            {
                expectedCount += PoliceResponse.PostsFor(stage).Length;
                Debug.Log($"[DryRun] Heat {heat}: police stage {stage} at {arrived[stage]:0.00} s, {counts[stage]} officers");
                Assert.GreaterOrEqual(arrived[stage], expected[stage - 1], $"Stage {stage} early");
                Assert.Less(arrived[stage], expected[stage - 1] + 0.03f, $"Stage {stage} late");
                Assert.AreEqual(expectedCount, counts[stage], $"Officers on scene at stage {stage}");
            }
        }

        static Vector3 Car(PolicePost post) => post.carStand != Vector3.zero ? post.carStand : PoliceFixture.FirstCar;

        [UnityTest]
        public IEnumerator The_Run_Does_Not_End_On_A_Timer()
        {
            police.policeSeconds = 1f;   // the M1 field: an old timer left in would now end the run at once
            bot.Player.Teleport(Utility, 0f);
            yield return bot.Wait(0.2f);
            heist.RaiseAlarm(AlarmKind.Loud, "test", null);
            while (police.SinceAlarm < 245f)
            {
                yield return null;
                Assert.AreEqual(HeistState.Phase.Alarm, heist.Current,
                    $"The run ended at {police.SinceAlarm:0.00} s without an arrest: {heist.Outcome}");
            }

            Assert.AreEqual(3, police.Stage);
            Assert.IsFalse(bot.Player.Frozen);
        }

        [UnityTest]
        public IEnumerator Alley_Officer_Sees_The_Player_At_The_Back_Door_And_Arrests_Him()
        {
            bot.Player.Teleport(CorridorByBackDoor, 0f);
            yield return bot.Wait(0.2f);
            heist.RaiseAlarm(AlarmKind.Loud, "test", null);
            PolicePost post = PoliceFixture.AlleyPost();
            PoliceOfficer officer = null;
            yield return WaitFor(() => (officer = PoliceFixture.OfficerAt(post)) != null &&
                officer.Current == PoliceOfficer.State.Watch, 130f, "the alley officer at his post", null, () => Describe(officer));
            Debug.Log($"[DryRun] Alley officer at his post at {police.SinceAlarm:0.0} s, {officer.transform.position}");
            Assert.Less(Flat(officer.transform.position, post.position), 0.5f, "He stands at his post");
            Assert.IsFalse(police.PlayerSeen, "Control: the player inside is not seen");

            // The player opens the back door and steps out into the alley.
            Door door = GameObject.Find("Level/Doors/Back Door").GetComponent<Door>();
            yield return bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "Control: the bot opened the back door");
            PoliceOfficer.State seenFrom = PoliceOfficer.State.Approach;
            Vector3 seenAt = Vector3.zero;
            float elapsed = 0f;
            while (heist.Current != HeistState.Phase.Ended)
            {
                if (seenAt == Vector3.zero && officer.SeesPlayer)
                {
                    seenAt = bot.Player.transform.position;
                    seenFrom = Flat(officer.transform.position, post.position) < 0.5f ? PoliceOfficer.State.Watch : officer.Current;
                }

                Vector3 to = BackDoorOutside - bot.Player.transform.position;
                to.y = 0f;
                bot.Input.frame.move = to.magnitude > 0.3f ? Vector2.up : Vector2.zero;
                if (to.sqrMagnitude > 0.01f) bot.Player.SetLook(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f);
                elapsed += Time.deltaTime;
                Assert.Less(elapsed, 10f, "The alley officer never arrested the player");
                yield return null;
            }

            Assert.AreEqual(PoliceOfficer.State.Watch, seenFrom, "The officer saw him from his post");
            Debug.Log($"[DryRun] Seen at {seenAt}, arrested after {elapsed:0.00} s");
            Assert.IsFalse(heist.Won);
            StringAssert.Contains("police", heist.Outcome);
            Assert.LessOrEqual(Vector3.Distance(officer.transform.position, bot.Player.transform.position),
                EscalationRules.OfficerCatch + 0.05f);
        }

        [UnityTest]
        public IEnumerator Officer_Goes_Back_To_His_Post_After_4_Seconds_Without_Sight()
        {
            PoliceOfficer officer = null;
            PolicePost post = null;
            yield return AlleyOfficerAtPost(o => officer = o, p => post = p);

            yield return SeenInTheAlleyThenGone(officer);
            Vector3 lkp = officer.Lkp.Value;
            float lost = 0f, closest = float.MaxValue;
            while (officer.Current == PoliceOfficer.State.Pursue)
            {
                Assert.IsFalse(officer.SeesPlayer, "He found the player he lost: he cannot know where he went");
                closest = Mathf.Min(closest, Flat(officer.transform.position, lkp));
                AssertOutside(officer);
                Assert.AreEqual(lkp, officer.Lkp.Value, "The last known position moves only while he sees the player");
                lost += Time.deltaTime;
                Assert.Less(lost, 6f, "He never gave up the chase");
                yield return null;
            }

            Assert.AreEqual(PoliceOfficer.State.Return, officer.Current);
            Assert.That(lost, Is.InRange(EscalationRules.OfficerLoseSeconds - 0.05f, EscalationRules.OfficerLoseSeconds + 0.05f),
                "He gives up after 4 s unseen");
            Assert.Less(closest, 1f, "He ran to where he last saw the player");

            yield return WaitFor(() => officer.Current == PoliceOfficer.State.Watch, 20f, "the officer back at his post",
                () => AssertOutside(officer));
            Assert.Less(Flat(officer.transform.position, post.position), 0.5f);
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Nobody was arrested");
        }

        [UnityTest]
        public IEnumerator PlayerSeen_Is_True_Only_While_An_Officer_Has_The_Line()
        {
            PoliceOfficer officer = null;
            yield return AlleyOfficerAtPost(o => officer = o, _ => { });
            Assert.IsFalse(police.PlayerSeen, "Control: nobody sees the player inside");

            bot.Player.Teleport(AlleyInSight, 0f);
            yield return WaitFor(() => officer.SeesPlayer, PoliceOfficer.SweepPeriod, "the officer to see the player");
            Assert.IsTrue(police.PlayerSeen, "Seen by an officer");

            bot.Player.Teleport(CorridorByBackDoor, 0f);
            yield return null;
            yield return null;
            Assert.AreEqual(PoliceOfficer.State.Pursue, officer.Current, "Control: he still chases");
            Assert.IsFalse(police.PlayerSeen, "Not seen once the line is gone, though he chases");

            for (float t = 0f; t < 2f; t += Time.deltaTime)
            {
                Assert.IsFalse(police.PlayerSeen, "PlayerSeen came back without a line");
                yield return null;
            }
        }

        [UnityTest]
        public IEnumerator Entry_Team_Finds_A_Hidden_Player_By_Checking_The_Spot()
        {
            HidingSpot spot = OfficeCupboard();
            Vector3 inside = new Vector3(2.97f, 0.02f, 11.52f);
            bot.Player.Teleport(inside, 270f);
            yield return bot.Wait(0.2f);
            Assert.IsTrue(spot.volume.Contains(bot.Player.transform.position + Vector3.up * 0.1f), "Control: the player is in the spot");

            heist.RaiseAlarm(AlarmKind.Loud, "test", null);
            yield return WaitFor(() => police.Stage == 3, 250f, "stage 3");
            CollectionAssert.Contains(police.SweepOrder, "Office", "Control: the office is in the sweep");
            float stage3 = police.SinceAlarm;
            float atAnchor = -1f;
            yield return WaitFor(() =>
            {
                foreach (PoliceOfficer officer in police.Officers)
                {
                    if (officer.post.role != PolicePost.Role.Entry) continue;
                    if (officer.Room == "Office" && atAnchor < 0f &&
                        Flat(officer.transform.position, RoomVolume.Find("Office").anchor) < 0.3f)
                    {
                        atAnchor = police.SinceAlarm;
                        Assert.IsFalse(officer.SeesPlayer, "Control: the player cannot be seen from the room anchor");
                    }
                }

                return heist.Current == HeistState.Phase.Ended;
            }, 150f, "the entry team to find the player");

            PoliceOfficer arresting = null;
            foreach (PoliceOfficer officer in police.Officers)
                if (officer.post.role == PolicePost.Role.Entry && officer.Room == "Office") arresting = officer;
            Assert.IsNotNull(arresting, "An entry officer sweeping the office made the arrest");
            Debug.Log($"[DryRun] Stage 3 at {stage3:0.0} s, office anchor at {atAnchor:0.0} s, arrest at {police.SinceAlarm:0.0} s");
            StringAssert.Contains("police", heist.Outcome);
            Assert.Less(Flat(arresting.transform.position, spot.opening), 0.6f,
                $"The arrest came from checking the spot: the officer stood at {arresting.transform.position}");
            Assert.IsTrue(spot.volume.Contains(bot.Player.transform.position + Vector3.up * 0.1f), "The player was still hidden");
        }

        // A tall cupboard in the office's north-east corner whose open side faces the corner gap: from the room anchor
        // and the door the panels hide the player; only from the spot's opening is there a line in. The guards
        // package's concealment rule (Sight) refuses the rest; these panels make the test independent of it.
        static HidingSpot OfficeCupboard()
        {
            var root = new GameObject("Office Cupboard (test fixture)").transform;
            Panel(root, "South", new Vector3(2.5f, 0f, 11.05f), new Vector3(3.4f, 2.1f, 11.15f));
            Panel(root, "West", new Vector3(2.45f, 0f, 11.05f), new Vector3(2.55f, 2.1f, 11.35f));
            Panel(root, "Top", new Vector3(2.45f, 2.1f, 11.05f), new Vector3(3.4f, 2.15f, 11.9f));
            Physics.SyncTransforms();
            var spot = new GameObject("Office Cupboard Spot").AddComponent<HidingSpot>();
            spot.transform.SetParent(root, false);
            spot.stance = HidingSpot.Stance.Stand;
            spot.volume = new Bounds(new Vector3(2.97f, 1f, 11.52f), new Vector3(0.85f, 2f, 0.75f));
            spot.opening = new Vector3(2.15f, 0f, 11.6f);
            spot.room = "Office";
            return spot;
        }

        static void Panel(Transform root, string name, Vector3 min, Vector3 max)
        {
            GameObject panel = GameObject.CreatePrimitive(PrimitiveType.Cube);
            panel.name = name;
            panel.transform.SetParent(root, false);
            panel.transform.position = (min + max) * 0.5f;
            panel.transform.localScale = max - min;
        }

        [UnityTest]
        public IEnumerator Officer_Never_Passes_A_Held_Door()
        {
            PoliceOfficer officer = null;
            PolicePost post = null;
            Door door = GameObject.Find("Level/Doors/Back Door").GetComponent<Door>();
            bot.Player.Teleport(CorridorByBackDoor, 0f);
            yield return AlleyOfficerAtPost(o => officer = o, p => post = p);

            // The back door stands open: the officer sees the player in the corridor and runs for him.
            door.Open(CorridorByBackDoor);
            yield return WaitFor(() => officer.SeesPlayer, PoliceOfficer.SweepPeriod, "the officer to see into the corridor");
            Assert.AreEqual(PoliceOfficer.State.Pursue, officer.Current);
            yield return WaitFor(() => !door.IsMoving, 1f, "the door");
            Assert.IsTrue(door.Close(), "Control: the door closes");
            door.AddRestraint(new HeldRestraint());
            Assert.IsTrue(door.HeldShut, "Control: the door is held shut");

            float elapsed = 0f;
            float closest = float.MaxValue;
            while (elapsed < 8f)
            {
                Assert.IsFalse(door.IsOpen, "The officer opened a held door");
                Assert.Greater(officer.transform.position.z, 14.1f, $"The officer passed the held door: {officer.transform.position}");
                Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Arrested through a held door");
                closest = Mathf.Min(closest, Flat(officer.transform.position, door.DoorwayCenter));
                elapsed += Time.deltaTime;
                yield return null;
            }

            Debug.Log($"[DryRun] Held door: the officer came to {closest:0.00} m of the doorway centre");
            Assert.Less(closest, 1.6f, "Control: he ran to the door");
            Assert.AreNotEqual(PoliceOfficer.State.Pursue, officer.Current, "He gave up at the held door");
        }

        IEnumerator AlleyOfficerAtPost(Action<PoliceOfficer> officerOut, Action<PolicePost> postOut)
        {
            if (Flat(bot.Player.transform.position, CorridorByBackDoor) > 0.5f) bot.Player.Teleport(StaffRoom, 0f);
            yield return bot.Wait(0.2f);
            heist.RaiseAlarm(AlarmKind.Loud, "test", null);
            PolicePost post = PoliceFixture.AlleyPost();
            PoliceOfficer officer = null;
            yield return WaitFor(() => (officer = PoliceFixture.OfficerAt(post)) != null &&
                officer.Current == PoliceOfficer.State.Watch, 130f, "the alley officer at his post", null, () => Describe(officer));
            officerOut(officer);
            postOut(post);
        }

        // The player shows himself in the alley until the officer sees him, then is gone behind the closed back door.
        IEnumerator SeenInTheAlleyThenGone(PoliceOfficer officer)
        {
            bot.Player.Teleport(AlleyInSight, 0f);
            yield return WaitFor(() => officer.SeesPlayer, PoliceOfficer.SweepPeriod, "the officer to see the player");
            Assert.AreEqual(PoliceOfficer.State.Pursue, officer.Current);
            bot.Player.Teleport(CorridorByBackDoor, 0f);
            yield return null;
        }

        static string Describe(PoliceOfficer officer) => officer == null ? "no officer" :
            $"{officer.name} {officer.Current} at {officer.transform.position}, agent path {officer.GetComponent<UnityEngine.AI.NavMeshAgent>().pathStatus}, " +
            $"remaining {officer.GetComponent<UnityEngine.AI.NavMeshAgent>().remainingDistance:0.0}, stopped {officer.GetComponent<UnityEngine.AI.NavMeshAgent>().isStopped}";

        static void AssertOutside(PoliceOfficer officer)
        {
            RoomVolume room = RoomVolume.At(officer.transform.position);
            string name = room != null ? room.roomName : "(none)";
            Assert.AreEqual("Alley", name, $"The officer left the alley for {name}: he cannot know where the player went");
        }

        static IEnumerator WaitFor(Func<bool> done, float timeout, string what, Action each = null, Func<string> state = null)
        {
            float elapsed = 0f;
            while (!done())
            {
                if (elapsed >= timeout) Assert.Fail($"Timed out waiting for {what}" + (state != null ? ": " + state() : ""));
                each?.Invoke();
                elapsed += Time.deltaTime;
                yield return null;
            }
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}
