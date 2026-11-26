using System.Collections;
using System.Collections.Generic;
using System.Linq;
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
    // M4.08, the L1 escape pass on the built jeweller: hiding spots (GDD 13.7), police posts and car stands (13.5), and
    // the ESCAPE audit (two exits by hand per room and lockdown state; every exit watched at stage 2, one open at stage 1).
    public class EscapePassTests
    {
        static readonly (string name, string room, HidingSpot.Stance stance)[] Spots =
        {
            ("Office Desk Knee-hole", "Office", HidingSpot.Stance.Crouch),
            ("Staff Locker", "Storage", HidingSpot.Stance.Stand),
            ("Consultation Table", "Consultation", HidingSpot.Stance.Crouch),
            ("Storage Racking", "Storage", HidingSpot.Stance.Crouch),
            ("Bins", "Alley", HidingSpot.Stance.Crouch),
        };

        static readonly string[] NoHiding = { "Showroom", "Corridor", "Stairwell", "Stockroom", "Strong Room" };

        Bot bot;
        Transform level;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            level = GameObject.Find("Level").transform;
            TestWorld.DisarmAlarm();
            GameObject.Find("Level/Security/Guard").SetActive(false);
            foreach (SecurityCamera camera in Object.FindObjectsByType<SecurityCamera>()) camera.gameObject.SetActive(false);
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Hiding_Spots_Match_The_GDD_Table()
        {
            HidingSpot[] spots = Object.FindObjectsByType<HidingSpot>(FindObjectsInactive.Include);
            Assert.AreEqual(Spots.Length, spots.Length);
            foreach (var row in Spots)
            {
                HidingSpot spot = spots.Single(s => s.name == row.name);
                Assert.AreEqual(row.room, spot.room);
                Assert.AreEqual(row.stance, spot.stance, row.name);
                Vector3 floor = new Vector3(spot.volume.center.x, spot.volume.min.y + 0.05f, spot.volume.center.z);
                Assert.AreEqual(row.room, RoomVolume.At(floor).roomName, row.name + ": the volume is in its room");
                Assert.IsTrue(NavMesh.SamplePosition(spot.opening, out NavMeshHit hit, 0.1f, NavMesh.AllAreas), row.name + ": opening off the NavMesh");
                Assert.AreEqual(row.room, RoomVolume.At(spot.opening).roomName, row.name + ": the opening is in its room");
                Vector3 nearest = spot.volume.ClosestPoint(spot.opening);
                Assert.Less(Vector2.Distance(new Vector2(nearest.x, nearest.z), new Vector2(spot.opening.x, spot.opening.z)), 1.0f,
                    row.name + ": a searcher at the opening is within the 1.0 m exposure of the spot");
                Assert.IsTrue(spot.volume.Contains(floor), "Feet on the floor are inside the volume");
            }

            foreach (HidingSpot spot in spots) CollectionAssert.DoesNotContain(NoHiding, spot.room, "GDD 13.7: no spot in " + spot.room);
            yield return null;
        }

        // The spots a standing or crouching body (the controller's 1.1 m crouch) can get into: walked in through input.
        [UnityTest]
        public IEnumerator Player_Walks_Into_The_Locker_And_Shuts_The_Door()
        {
            HidingSpot spot = Spot("Staff Locker");
            Door door = GameObject.Find("Level/Basement/Props/Staff Locker/Locker Door").GetComponent<Door>();
            bot.Player.Teleport(new Vector3(7f, -2.58f, 7.5f), 180f);
            yield return bot.Wait(0.2f);
            yield return bot.WalkTo(spot.opening);
            yield return bot.Interact(door.leaf);
            yield return bot.Wait(0.5f);
            Assert.IsTrue(door.IsOpen);
            yield return WalkStraight(new Vector3(spot.volume.center.x, 0f, spot.volume.min.z + 0.2f), false, 2f);
            Assert.IsTrue(spot.volume.Contains(bot.Player.transform.position), $"Feet at {bot.Player.transform.position} not in the locker");
            bot.Player.SetLook(0f, 0f);
            yield return null;
            bot.LookAt(door.leaf.bounds.center);
            yield return null;
            bot.Input.frame.interact = true;
            yield return bot.Wait(0.6f);
            Assert.IsFalse(door.IsOpen, "The locker door shuts with the player inside");
            Assert.IsTrue(spot.volume.Contains(bot.Player.transform.position));
        }

        [UnityTest]
        public IEnumerator Crouching_Player_Gets_Under_The_Racking_And_Behind_The_Bins()
        {
            foreach (string name in new[] { "Storage Racking", "Bins" })
            {
                HidingSpot spot = Spot(name);
                bot.Player.Teleport(name == "Bins" ? new Vector3(0f, 0.02f, 16f) : new Vector3(6f, -2.58f, 7.5f), 0f);
                yield return bot.Wait(0.2f);
                yield return bot.WalkTo(spot.opening);
                yield return WalkStraight(new Vector3(spot.volume.center.x, 0f, spot.volume.center.z), true, 4f);
                Assert.IsTrue(bot.Player.IsCrouching);
                Assert.IsTrue(spot.volume.Contains(bot.Player.transform.position), $"{name}: feet at {bot.Player.transform.position} not in {spot.volume}");
                if (name == "Storage Racking")
                {
                    bot.Input.frame.crouch = false;
                    yield return bot.Wait(0.3f);
                    Assert.IsTrue(bot.Player.IsCrouching, name + ": a standing body does not fit under the 1.2 m board");
                    bot.Input.frame.crouch = true;
                }

                yield return WalkStraight(spot.opening, true, 4f);
                bot.Input.frame.crouch = false;
                yield return bot.Wait(0.3f);
            }
        }

        // The desk and the table spots are the real knee-hole and under-cloth spaces: under a top 0.72 m up.
        [UnityTest]
        public IEnumerator Desk_And_Table_Spots_Are_Under_Their_Tops()
        {
            foreach (string name in new[] { "Office Desk Knee-hole", "Consultation Table" })
            {
                HidingSpot spot = Spot(name);
                Vector3 inside = new Vector3(spot.volume.center.x, 0.05f, spot.volume.center.z);
                Assert.IsTrue(Physics.Raycast(inside, Vector3.up, out RaycastHit top, 1f, Sight.Mask, QueryTriggerInteraction.Ignore), name);
                Assert.AreEqual(0.72f, top.point.y, 0.02f, name + ": a top over the volume");
                Assert.AreEqual(0.72f, spot.volume.max.y, 0.01f);
            }

            yield return null;
        }

        [UnityTest]
        public IEnumerator Escape_Audit_Finds_Two_Exits_From_Every_Room_In_Every_State()
        {
            CollectionAssert.IsEmpty(EscapeAudit.Run(level, null));
            List<EscapeAudit.Result> results = EscapeAudit.Reach(level);
            Assert.AreEqual(12 * 3, results.Count, "12 rooms of the building, 3 states");
            foreach (EscapeAudit.Result r in results)
                Assert.GreaterOrEqual(r.exits.Count, EscapeAudit.MinExits, $"{r.room}, {EscapeAudit.Name(r.state)}");
            CollectionAssert.AreEquivalent(new[] { "Front Door", "Back Door", "Roof Hatch", "Basement Window" },
                EscapeAudit.Exits(level).Select(e => e.gate).ToList());
            yield return null;
        }

        [UnityTest]
        public IEnumerator Escape_Audit_Fails_Without_The_Strong_Room_Break_Glass()
        {
            Object.DestroyImmediate(GameObject.Find("Level/Security/Alarm/Break Glass Strong Room"));
            List<string> problems = EscapeAudit.Run(level, null);
            Assert.IsTrue(problems.Any(p => p.StartsWith("Escape: Strong Room has 0 exits by hand in lockdown, powered")), string.Join("\n", problems));
            Assert.IsFalse(problems.Any(p => p.Contains("no lockdown") || p.Contains("no power")), "Only the powered lockdown is affected");
            EscapeAudit.Result strong = EscapeAudit.Reach(level).Single(r => r.room == "Strong Room" && r.state == EscapeAudit.State.LockdownPowered);
            CollectionAssert.IsEmpty(strong.exits);
            yield return null;
        }

        [UnityTest]
        public IEnumerator Escape_Audit_Fails_With_The_Stockroom_Break_Glass_On_The_Wrong_Side()
        {
            Transform glass = GameObject.Find("Level/Security/Alarm/Break Glass Stockroom").transform;
            glass.position += new Vector3(0f, 0f, -0.25f);   // through the wall to the workshop face
            Assert.AreEqual("Workshop", EscapeAudit.RoomAt(level, glass.position));
            List<string> problems = EscapeAudit.Run(level, null);
            Assert.IsTrue(problems.Any(p => p.StartsWith("Escape: Stockroom has 0 exits")), string.Join("\n", problems));
            Assert.IsTrue(problems.Any(p => p.StartsWith("Escape: Strong Room has 0 exits")), string.Join("\n", problems));
            yield return null;
        }

        [UnityTest]
        public IEnumerator Stage_Two_Watches_Every_Exit_And_Stage_One_Leaves_The_Grate()
        {
            List<EscapeAudit.Exit> exits = EscapeAudit.Exits(level);
            PolicePost[] posts = Object.FindObjectsByType<PolicePost>(FindObjectsInactive.Include);
            foreach (EscapeAudit.Exit exit in exits)
            {
                bool one = posts.Any(p => p.stage == 1 && p.role == PolicePost.Role.Perimeter && EscapeAudit.Covers(p, exit.point));
                bool two = posts.Any(p => p.stage <= 2 && p.role == PolicePost.Role.Perimeter && EscapeAudit.Covers(p, exit.point));
                Assert.IsTrue(two, exit.gate + " unwatched at stage 2");
                Assert.AreEqual(exit.gate != "Basement Window", one, exit.gate + " at stage 1 (GDD 13.5: only the light-well grate is open)");
            }

            // Mutations: the alley officer looking all round closes the stage-1 gap; the alley east post gone leaves
            // the grate unwatched at stage 2. The audit reports both.
            PolicePost alley = posts.Single(p => p.name == "Alley Back Door");
            alley.sweep = 180f;
            Assert.IsTrue(EscapeAudit.Run(level, null).Any(p => p.Contains("stage 1 every exit")));
            alley.sweep = 45f;
            Object.DestroyImmediate(posts.Single(p => p.name == "Alley East").gameObject);
            Assert.IsTrue(EscapeAudit.Run(level, null).Any(p => p.Contains("stage 2 no post sees the Basement Window")));
            yield return null;
        }

        [UnityTest]
        public IEnumerator Police_Posts_And_Car_Stands_Are_Placed_Per_Stage()
        {
            PolicePost[] posts = Object.FindObjectsByType<PolicePost>(FindObjectsInactive.Include);
            Assert.AreEqual(2, posts.Count(p => p.stage == 1 && p.role == PolicePost.Role.Perimeter), "Stage 1: 2 officers");
            Assert.AreEqual(2, posts.Count(p => p.stage == 2 && p.role == PolicePost.Role.Perimeter), "Stage 2: +2");
            Assert.AreEqual(3, posts.Count(p => p.stage == 3 && p.role == PolicePost.Role.Entry), "Stage 3: +3 entry team");
            HashSet<string> building = EscapeAudit.Building(level);
            foreach (PolicePost post in posts)
            {
                Assert.IsTrue(NavMesh.SamplePosition(post.position, out _, 0.1f, NavMesh.AllAreas), post.name + " off the NavMesh");
                Assert.AreNotEqual(Vector3.zero, post.carStand, post.name + " has no car stand");
                Assert.IsTrue(NavMesh.SamplePosition(post.carStand, out _, 0.1f, NavMesh.AllAreas), post.name + " car stand off the NavMesh");
                string room = EscapeAudit.RoomAt(level, post.carStand);
                Assert.IsFalse(building.Contains(room), post.name + " gets out inside the shop");
                CollectionAssert.IsEmpty(EscapeAudit.DoorsOnWalk(level, post.carStand, post.position), post.name + ": the walk to the post passes a door");
                if (post.role == PolicePost.Role.Entry)
                    Assert.Less(Vector3.Distance(post.position, GameObject.Find("Level/Doors/Front Door").transform.position), 2.5f);
            }

            Transform cars = GameObject.Find("Level/Police/Cars").transform;
            Assert.AreEqual(3, cars.childCount);
            foreach (GetawaySpot bay in Object.FindObjectsByType<GetawaySpot>(FindObjectsInactive.Include))
                foreach (Transform car in cars)
                    Assert.Greater(Vector3.Distance(car.position, bay.vanPosition), 2.5f, $"{car.name} parks on the {bay.name} bay");
            yield return null;
        }

        // Faces the target and walks with straight input (the NavMesh does not reach inside a spot).
        IEnumerator WalkStraight(Vector3 target, bool crouch, float timeout)
        {
            bot.Input.frame.crouch = crouch;
            float elapsed = 0f;
            while (true)
            {
                Vector3 to = target - bot.Player.transform.position;
                to.y = 0f;
                if (to.magnitude < 0.08f || elapsed > timeout) break;
                bot.Player.SetLook(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f);
                bot.Input.frame.move = Vector2.up;
                elapsed += Time.deltaTime;
                yield return null;
            }

            bot.Input.frame.move = Vector2.zero;
            yield return bot.Wait(0.2f);
        }

        static HidingSpot Spot(string name) =>
            Object.FindObjectsByType<HidingSpot>(FindObjectsInactive.Include).Single(s => s.name == name);
    }
}
