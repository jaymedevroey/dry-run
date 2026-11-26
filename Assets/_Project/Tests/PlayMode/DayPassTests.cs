using System.Collections;
using System.Collections.Generic;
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
    // M3.08: the L1 day pass. Zones, phase content, day people, entries, getaway spots, the rota, and the night level
    // left as M2 built it.
    public class DayPassTests
    {
        // GDD section 12, zone table. The light well is the level's own choice (behind the shop's grate).
        static readonly Dictionary<string, ZoneAccess> Zones = new Dictionary<string, ZoneAccess>
        {
            { "Street", ZoneAccess.Public }, { "Side Passage", ZoneAccess.Public }, { "Alley", ZoneAccess.Public },
            { "Showroom", ZoneAccess.Public }, { "Consultation", ZoneAccess.Public },
            { "Corridor", ZoneAccess.Staff }, { "Staff Room", ZoneAccess.Staff }, { "Office", ZoneAccess.Staff },
            { "Workshop", ZoneAccess.Staff }, { "Stairwell", ZoneAccess.Staff }, { "Basement Stairs", ZoneAccess.Staff },
            { "Storage", ZoneAccess.Staff }, { "Utility", ZoneAccess.Staff }, { "Roof", ZoneAccess.Staff },
            { "Light Well", ZoneAccess.Staff },
            { "Stockroom", ZoneAccess.Secure }, { "Strong Room", ZoneAccess.Secure },
        };

        // The room of each routine stop, as the people table in JewellerBuilder lays them out.
        static readonly Dictionary<string, (Civilian.Role role, string[] rooms)> People = new Dictionary<string, (Civilian.Role, string[])>
        {
            { "Shop Assistant", (Civilian.Role.Staff, new[] { "Showroom", "Consultation" }) },
            { "Jeweller", (Civilian.Role.Staff, new[] { "Workshop", "Stockroom", "Workshop" }) },
            { "Manager", (Civilian.Role.Staff, new[] { "Office", "Showroom" }) },
            { "Day Guard", (Civilian.Role.Guard, new[] { "Showroom", "Showroom" }) },
            { "Customer A", (Civilian.Role.Customer, new[] { "Showroom", "Showroom", "Showroom", "Showroom" }) },
            { "Customer B", (Civilian.Role.Customer, new[] { "Consultation", "Showroom", "Showroom" }) },
        };

        // Entry, its object, and what the run starts in front of: the door, or the first link of the way in
        // (the roof hatch run starts at the foot of the roof ladder, the window run at the light well grate).
        static readonly Dictionary<string, (string holder, string approach)> Entries = new Dictionary<string, (string, string)>
        {
            { "Front Door", ("Level/Doors/Front Door", null) },
            { "Back Door", ("Level/Doors/Back Door", null) },
            { "Roof Hatch", ("Level/Traversals/Roof Hatch", "Level/Traversals/Roof Ladder") },
            { "Basement Window", ("Level/Traversals/Basement Window", "Level/Traversals/Basement Window") },
        };

        static readonly Dictionary<string, int> GetawayCosts = new Dictionary<string, int>
        {
            { "Street", 0 }, { "Side Street", 800 }, { "Alley", 1500 },
        };

        const string NightGuard = "Security/Guard";
        const string Rota = "Level/Ground/Props/Notice Board/Rota";

        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        static IEnumerator Load(LevelPhase phase)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
        }

        static Transform FindRoot(string name)
        {
            foreach (GameObject root in SceneManager.GetActiveScene().GetRootGameObjects())
                if (root.name == name) return root.transform;
            Assert.Fail("No root object " + name);
            return null;
        }

        [UnityTest]
        public IEnumerator Every_Room_Has_Its_GDD_Zone()
        {
            yield return Load(LevelPhase.Night);
            foreach (var zone in Zones)
            {
                RoomVolume room = RoomVolume.Find(zone.Key);
                Assert.IsNotNull(room, zone.Key);
                Assert.AreEqual(zone.Value, room.access, zone.Key);
            }

            Assert.AreEqual(Zones.Count, RoomVolume.All.Count, "A room volume without a zone row");
        }

        [UnityTest]
        public IEnumerator Day_Has_The_Day_Group_And_No_Night_Guard()
        {
            yield return Load(LevelPhase.Day);
            Transform level = FindRoot("Level");
            Assert.IsTrue(level.Find("Day").gameObject.activeInHierarchy, "Day group inactive by day");
            Assert.IsFalse(level.Find(NightGuard).gameObject.activeInHierarchy, "Night guard active by day");
            Assert.AreEqual(People.Count, Object.FindObjectsByType<Civilian>().Length);
            Assert.AreEqual(0, Object.FindObjectsByType<Guard>().Length);
            AssertSameSecurity(level);
        }

        [UnityTest]
        public IEnumerator Night_Has_The_Night_Guard_And_No_Day_Group()
        {
            yield return Load(LevelPhase.Night);
            Transform level = FindRoot("Level");
            Assert.IsFalse(level.Find("Day").gameObject.activeInHierarchy, "Day group active at night");
            Assert.IsTrue(level.Find(NightGuard).gameObject.activeInHierarchy, "Night guard missing at night");
            Assert.AreEqual(0, Object.FindObjectsByType<Civilian>().Length);
            AssertSameSecurity(level);
        }

        [UnityTest]
        public IEnumerator Planning_Has_Neither()
        {
            yield return Load(LevelPhase.Planning);
            Transform level = FindRoot("Level");
            Assert.IsFalse(level.Find("Day").gameObject.activeInHierarchy, "Day group active while planning");
            Assert.IsFalse(level.Find(NightGuard).gameObject.activeInHierarchy, "Night guard active while planning");
        }

        // What the day shows is what the night has: cameras, locks, loot and pickups are the same objects in both phases.
        static void AssertSameSecurity(Transform level)
        {
            Assert.AreEqual(3, level.Find("Security").GetComponentsInChildren<SecurityCamera>().Length, "cameras");
            Assert.AreEqual(12, level.GetComponentsInChildren<Lock>().Length, "locks (nine doors and links, the safe, two showcases)");
            Assert.AreEqual(8, level.Find("Loot").GetComponentsInChildren<Loot>(true).Length, "loot (with the M4.11 window piece)");
            Assert.AreEqual(1, level.GetComponentsInChildren<KeyCard>().Length, "key card");
            Assert.AreEqual(1, level.GetComponentsInChildren<SafeCodeNote>().Length, "code note");
            Assert.AreEqual(1, level.GetComponentsInChildren<FuseBox>().Length, "fuse box");
            Assert.IsNull(level.Find("Day").GetComponentInChildren<Lock>(true), "a lock that exists only by day");
            Assert.IsNull(level.Find("Day").GetComponentInChildren<Loot>(true), "loot that exists only by day");
        }

        [UnityTest]
        public IEnumerator Front_Door_Opens_By_Day_And_Locks_At_Night()
        {
            yield return Load(LevelPhase.Day);
            Lock front = GameObject.Find("Level/Doors/Front Door").GetComponent<Lock>();
            Assert.IsTrue(front.openByDay);
            Assert.IsFalse(front.IsLocked, "Front door locked by day");
            foreach (Lock other in Object.FindObjectsByType<Lock>())
                if (other != front) Assert.IsTrue(other.IsLocked, other.name + " unlocked by day");

            // A customer walks in from the street through real input.
            var bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            Assert.AreEqual("Street", bot.Room);
            yield return bot.WalkTo(new Vector3(3.2f, 0f, 1.5f));
            Assert.AreEqual("Showroom", bot.Room);
            Assert.IsTrue(GameObject.Find("Level/Doors/Front Door").GetComponent<Door>().IsOpen);

            yield return Load(LevelPhase.Night);
            Assert.IsTrue(GameObject.Find("Level/Doors/Front Door").GetComponent<Lock>().IsLocked, "Front door open at night");
        }

        [UnityTest]
        public IEnumerator Every_Routine_Stop_Is_On_The_NavMesh_In_Its_Room()
        {
            yield return Load(LevelPhase.Day);
            Civilian[] people = Object.FindObjectsByType<Civilian>();
            Assert.AreEqual(People.Count, people.Length);
            foreach (Civilian person in people)
            {
                Assert.IsTrue(People.TryGetValue(person.name, out var expected), "Unexpected person " + person.name);
                Assert.AreEqual(expected.role, person.role, person.name);
                Assert.AreEqual(expected.rooms.Length, person.routine.Length, person.name + " stops");
                Assert.AreEqual(PlayerFactory.PlayerLayer, person.gameObject.layer, person.name + " must be on the player layer");
                Assert.Less(Vector3.Distance(person.transform.position, person.routine[0].position), 0.01f, person.name + " starts at stop 0");
                for (int i = 0; i < person.routine.Length; i++)
                {
                    Vector3 at = person.routine[i].position;
                    Assert.IsTrue(NavMesh.SamplePosition(at, out NavMeshHit hit, 0.3f, NavMesh.AllAreas), $"{person.name} stop {i} off the NavMesh");
                    Assert.Less(new Vector2(hit.position.x - at.x, hit.position.z - at.z).magnitude, 0.1f, $"{person.name} stop {i} off the NavMesh");
                    RoomVolume room = RoomVolume.At(at);
                    Assert.IsNotNull(room, $"{person.name} stop {i} in no room");
                    Assert.AreEqual(expected.rooms[i], room.roomName, $"{person.name} stop {i}");
                    Assert.Greater(person.routine[i].seconds, 0f, $"{person.name} stop {i} has no time");
                }
            }

            // The manager's routine is the tailgate: he crosses the staff door between the office and the floor.
            Civilian manager = System.Array.Find(people, p => p.name == "Manager");
            var path = new NavMeshPath();
            NavMesh.CalculatePath(manager.routine[1].position, manager.routine[0].position, NavMesh.AllAreas, path);
            Assert.AreEqual(NavMeshPathStatus.PathComplete, path.status);
            bool crosses = false;
            for (int c = 1; c < path.corners.Length; c++)
                if (RoomVolume.At(path.corners[c - 1])?.roomName == "Showroom" && RoomVolume.At(path.corners[c])?.access == ZoneAccess.Staff &&
                    Mathf.Abs(Mathf.Lerp(path.corners[c - 1].x, path.corners[c].x,
                        Mathf.InverseLerp(path.corners[c - 1].z, path.corners[c].z, 7f)) - 4.4f) < 0.55f)
                    crosses = true;
            Assert.IsTrue(crosses, "The manager's way back to the office does not go through the staff door");
        }

        [UnityTest]
        public IEnumerator Entries_Start_Outside_Facing_In()
        {
            yield return Load(LevelPhase.Night);
            EntryPoint[] all = Object.FindObjectsByType<EntryPoint>();
            Assert.AreEqual(Entries.Count, all.Length);
            foreach (var entry in Entries)
            {
                GameObject holder = GameObject.Find(entry.Value.holder);
                Assert.IsNotNull(holder, entry.Value.holder);
                EntryPoint point = holder.GetComponent<EntryPoint>();
                Assert.IsNotNull(point, entry.Key + " has no EntryPoint");
                Assert.IsNotNull(holder.GetComponent<Lock>(), entry.Key + " is not a locked entry");

                Assert.IsTrue(NavMesh.SamplePosition(point.spawn, out NavMeshHit hit, 0.3f, NavMesh.AllAreas), entry.Key + " spawn off the NavMesh");
                RoomVolume room = RoomVolume.At(point.spawn);
                Assert.IsNotNull(room, entry.Key);
                CollectionAssert.Contains(new[] { "Street", "Side Passage", "Alley" }, room.roomName, entry.Key + " spawns inside");

                Vector3 target = entry.Value.approach == null ? holder.GetComponent<Door>().DoorwayCenter
                    : GameObject.Find(entry.Value.approach).GetComponent<TraversalLink>().StartPoint;
                Vector3 to = target - point.spawn;
                to.y = 0f;
                Vector3 facing = Quaternion.Euler(0f, point.yaw, 0f) * Vector3.forward;
                Assert.Greater(Vector3.Dot(facing, to.normalized), 0.8f, entry.Key + " spawn does not face the entry");
                Assert.Less(to.magnitude, 2f, entry.Key + " spawn is not at the entry");
            }
        }

        [UnityTest]
        public IEnumerator Getaway_Spots_Are_Marked_Priced_And_Fit_A_Van()
        {
            yield return Load(LevelPhase.Day);
            GetawaySpot[] spots = Object.FindObjectsByType<GetawaySpot>();
            Assert.AreEqual(GetawayCosts.Count, spots.Length,
                "Spots: " + string.Join(", ", System.Array.ConvertAll(spots, s => s.name + " " + s.transform.position)));
            foreach (GetawaySpot spot in spots)
            {
                Assert.IsTrue(GetawayCosts.TryGetValue(spot.name, out int cost), "Unexpected spot " + spot.name);
                Assert.AreEqual(cost, spot.cost, spot.name);
                RoomVolume room = RoomVolume.At(spot.vanPosition);
                Assert.IsNotNull(room, spot.name);
                Assert.AreEqual(ZoneAccess.Public, room.access, spot.name);
                CollectionAssert.Contains(new[] { "Street", "Side Passage", "Alley" }, room.roomName, spot.name);
                Assert.GreaterOrEqual(spot.GetComponentsInChildren<MeshRenderer>().Length, 4, spot.name + " has no marked bay");

                // Room for a 2 x 4 m van, 1.9 m tall: nothing solid but the default van itself.
                Quaternion turn = Quaternion.Euler(0f, spot.vanYaw, 0f);
                foreach (Collider c in Physics.OverlapBox(spot.vanPosition + Vector3.up * 1f, new Vector3(1f, 0.9f, 2f), turn,
                             ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore))
                    Assert.IsNotNull(c.GetComponent<Getaway>(), $"{spot.name}: a van does not fit, {c.name} is in the way");
            }

            Getaway van = Object.FindAnyObjectByType<Getaway>();
            GetawaySpot street = System.Array.Find(spots, s => s.cost == 0);
            Assert.Less(Vector2.Distance(new Vector2(van.transform.position.x, van.transform.position.z),
                new Vector2(street.vanPosition.x, street.vanPosition.z)), 0.01f, "The default van is not on the free street spot");
        }

        [UnityTest]
        public IEnumerator Rota_Is_On_The_Staff_Room_Board()
        {
            yield return Load(LevelPhase.Day);
            GameObject rota = GameObject.Find(Rota);
            Assert.IsNotNull(rota, Rota);
            IntelSubject subject = rota.GetComponent<IntelSubject>();
            Assert.IsNotNull(subject);
            Assert.AreEqual(IntelKind.Note, subject.kind);
            Assert.IsTrue(subject.closeOnly);
            StringAssert.Contains("rota", subject.label.ToLowerInvariant());
            Vector3 feet = subject.Focus;
            feet.y = 0f;
            Assert.AreEqual("Staff Room", RoomVolume.At(feet).roomName);
            Assert.IsNotNull(subject.reveals);

            // Until IntelPass gives the night guard a subject the list is empty; once it does, the rota reveals him.
            Transform guard = FindRoot("Level").Find(NightGuard);
            IntelSubject guardSubject = guard.GetComponent<IntelSubject>();
            if (guardSubject == null) Assert.AreEqual(0, subject.reveals.Length);
            else CollectionAssert.AreEqual(new[] { guardSubject }, subject.reveals);

            // Readable from a stand point in the staff room: within 2.5 m of a 1.65 m eye, nothing in between.
            bool readable = false;
            for (float x = 0.5f; x < 3.2f && !readable; x += 0.25f)
            for (float z = 12.2f; z < 13.8f && !readable; z += 0.25f)
            {
                if (!NavMesh.SamplePosition(new Vector3(x, 0f, z), out NavMeshHit hit, 0.1f, NavMesh.AllAreas)) continue;
                Vector3 eye = hit.position + Vector3.up * 1.65f;
                readable = Vector3.Distance(eye, subject.Focus) <= subject.Range &&
                    !Physics.Linecast(eye, subject.Focus + Vector3.back * 0.02f, Sight.Mask, QueryTriggerInteraction.Ignore);
            }

            Assert.IsTrue(readable, "No stand point in the staff room can read the rota");
        }

        // The night is the level M2 built: same guard, locks, loot, and every room reachable from the street.
        [UnityTest]
        public IEnumerator Night_Is_The_M2_Level()
        {
            yield return Load(LevelPhase.Night);
            Guard guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            Vector3[] route =
            {
                new Vector3(5f, 0f, 1.4f), new Vector3(2.6f, 0f, 5.9f), new Vector3(4.4f, 0f, 10.5f),
                new Vector3(7.6f, 0f, 8.25f), new Vector3(4.4f, 0f, 13f), new Vector3(1.9f, 0f, 10.75f),
            };
            Assert.AreEqual(route.Length, guard.route.Length);
            for (int i = 0; i < route.Length; i++) Assert.Less(Vector3.Distance(route[i], guard.route[i]), 0.001f, "guard waypoint " + i);

            var locks = new Dictionary<string, (int tier, int keyLevel, bool glazing)>
            {
                { "Front Door", (2, 0, false) }, { "Back Door", (2, 0, false) }, { "Roof Hatch", (1, 0, false) },
                { "Basement Window", (1, 0, true) }, { "Staff Door", (1, 1, false) }, { "Office Door", (1, 2, false) },
                { "Workshop Door", (1, 1, false) }, { "Stockroom Door", (2, 2, false) }, { "Strong Room Door", (2, 2, false) },
                { "Safe", (3, 0, false) }, { "Showcase West", (1, 1, false) }, { "Showcase East", (1, 1, false) },
            };
            foreach (Lock padlock in Object.FindObjectsByType<Lock>())
            {
                Assert.IsTrue(locks.TryGetValue(padlock.name, out var row), "Unexpected lock " + padlock.name);
                Assert.AreEqual(row, (padlock.tier, padlock.keyLevel, padlock.glazing), padlock.name);
                Assert.IsTrue(padlock.IsLocked, padlock.name + " open at night");
            }

            Assert.AreEqual(55000, HeistState.Instance.lootTotal, "GDD 13.11: 53,500 plus the 1,500 window piece");

            Assert.IsTrue(NavMesh.SamplePosition(new Vector3(5f, 0.02f, -3f), out NavMeshHit start, 1f, NavMesh.AllAreas));
            var path = new NavMeshPath();
            foreach (RoomVolume room in RoomVolume.All)
            {
                if (room.roomName == "Roof" || room.roomName == "Light Well") continue;
                Assert.IsTrue(NavMesh.SamplePosition(room.anchor, out NavMeshHit end, 1f, NavMesh.AllAreas), room.roomName);
                NavMesh.CalculatePath(start.position, end.position, NavMesh.AllAreas, path);
                Assert.AreEqual(NavMeshPathStatus.PathComplete, path.status, room.roomName + " unreachable");
            }
        }
    }
}
