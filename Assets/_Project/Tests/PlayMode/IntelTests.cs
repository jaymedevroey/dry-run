using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M3.04: what the player learns by looking, played through real input in a world built for the test.
    // Plan (x east, z north, floor at 0): rooms West (x -10..0) and East (x 0..10); Camera A in the open in West;
    // Camera B in East behind a 3 m wall at z 3; a locked door in West; a code note that reveals an inactive night
    // guard; an entry door, a getaway spot, a safe with loot inside, loose loot, a key card and a fuse box far south.
    public class IntelTests
    {
        const float Dwell = 0.6f;

        Transform level;
        Bot bot;
        Observer observer;
        GameObject wall;
        readonly List<string> problems = new List<string>();

        static readonly Vector3 CameraA = new Vector3(-6f, 2.5f, 6f);
        static readonly Vector3 CameraB = new Vector3(5f, 2.5f, 6f);
        static readonly Vector3 DoorHinge = new Vector3(-3.55f, 0f, -6f);
        static readonly Vector3 NotePosition = new Vector3(-8f, 0.8f, -8f);
        static readonly Vector3[] GuardRoute = { new Vector3(-8f, 0f, 8f), new Vector3(8f, 0f, 8f), new Vector3(8f, 0f, -8f) };

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            yield return TestWorld.Empty();
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Day);
            problems.Clear();
            level = BuildWorld(out wall);
            IntelPlacement.Apply(level, problems);

            // The code note stands in for the rota here: it reveals the guard (the pass leaves reveals to the level).
            Subject("Pickups/Code Note").reveals = new[] { Subject("Security/Guard") };
            bot = new Bot(PlayerFactory.Create(new Vector3(0f, 0.02f, -20f), 180f));
            observer = bot.Player.GetComponent<Observer>();
            yield return null;
            Session.Begin(LevelPhase.Day);
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            Time.captureFramerate = 0;
            Object.Destroy(bot.Player.gameObject);
            Object.Destroy(level.gameObject);
        }

        [UnityTest]
        public IEnumerator Pass_Places_A_Subject_On_Everything_The_Design_Lists()
        {
            Assert.IsEmpty(problems, string.Join("\n", problems));
            var expected = new Dictionary<string, IntelKind>
            {
                { "Rooms/West", IntelKind.Room }, { "Rooms/East", IntelKind.Room },
                { "Security/Camera A", IntelKind.Camera }, { "Security/Camera B", IntelKind.Camera },
                { "Security/Guard", IntelKind.Guard }, { "Security/Guard/Belt Card", IntelKind.KeyCard },
                { "Doors/Locked Door", IntelKind.Door }, { "Doors/Entry Door", IntelKind.Entry },
                { "Traversals/Hatch", IntelKind.Entry }, { "Entries/Side Gate", IntelKind.Entry },
                { "Props/Safe", IntelKind.Safe }, { "Loot/cash box", IntelKind.Loot }, { "Loot/cash box #2", IntelKind.Loot },
                { "Pickups/Key Card", IntelKind.KeyCard }, { "Pickups/Code Note", IntelKind.Note },
                { "Props/Fuse Box", IntelKind.FuseBox }, { "Getaway/Side Street", IntelKind.Getaway },
                { "Pickups/Rota", IntelKind.Note },
            };

            IntelSubject[] subjects = level.GetComponentsInChildren<IntelSubject>(true);
            var actual = subjects.ToDictionary(s => s.id, s => s.kind);
            CollectionAssert.AreEquivalent(expected.Keys, actual.Keys, "Subject ids: " + string.Join(", ", actual.Keys));
            foreach (var pair in expected) Assert.AreEqual(pair.Value, actual[pair.Key], pair.Key);

            Assert.IsNull(level.Find("Doors/Open Door").GetComponent<IntelSubject>(), "An unlocked door without an entry is nothing to learn");
            Assert.IsNull(level.Find("Loot/jewellery tray").GetComponent<IntelSubject>(), "Loot in a shut safe is not a subject of its own");
            Assert.AreEqual("pre-placed rota", level.Find("Pickups/Rota").GetComponent<IntelSubject>().label,
                "A subject the level placed itself must be kept, not replaced");
            Assert.AreEqual(1, level.Find("Pickups/Rota").GetComponents<IntelSubject>().Length, "Second subject added");
            Assert.IsTrue(level.Find("Pickups/Code Note").GetComponent<IntelSubject>().closeOnly, "The note is read from 2.5 m");

            IntelRecord getaway = Subject("Getaway/Side Street").Describe();
            Assert.AreEqual("price 800", getaway.facts);
            Assert.AreEqual(IntelKind.Entry, Subject("Doors/Entry Door").Describe().kind);
            Assert.AreEqual("tier 1, opens by hand from inside", Subject("Doors/Entry Door").Describe().facts);
            Assert.AreEqual("glazing", Subject("Traversals/Hatch").Describe().facts);
            Assert.IsNull(Subject("Entries/Side Gate").Describe().facts, "An entry without a lock has no lock facts");
            Assert.AreEqual("value 1500", Subject("Loot/cash box").Describe().facts);
            Assert.AreEqual("level 2, on a belt", Subject("Security/Guard/Belt Card").Describe().facts);
            Assert.AreEqual(GuardRoute[0], Subject("Security/Guard/Belt Card").Describe().position, "The belt card is placed at its wearer's post");
            Assert.AreEqual("tier 3", Subject("Props/Safe").Describe().facts);
            yield return null;
        }

        [UnityTest]
        public IEnumerator Pass_Reports_Duplicate_Ids_And_A_Focus_Inside_A_Wall()
        {
            var bad = new GameObject("Bad Level").transform;
            Box("Wall", bad, new Vector3(20f, 0f, 20f), new Vector3(22f, 3f, 22f));
            GameObject buried = Box("watch box", bad, new Vector3(20.9f, 1f, 20.9f), new Vector3(21.1f, 1.2f, 21.1f));
            buried.AddComponent<Loot>().label = "watch box";
            for (int i = 0; i < 2; i++)
            {
                GameObject fuse = Box("Fuse " + i, bad, new Vector3(25f + i, 1f, 25f), new Vector3(25.2f + i, 1.5f, 25.1f));
                fuse.AddComponent<FuseBox>();
                var placed = fuse.AddComponent<IntelSubject>();
                placed.id = "same";
                placed.kind = IntelKind.FuseBox;
            }

            var found = new List<string>();
            IntelPlacement.Apply(bad, found);
            Object.Destroy(bad.gameObject);
            Assert.AreEqual(2, found.Count, string.Join("\n", found));
            Assert.IsTrue(found.Any(p => p.Contains("id same")), "Duplicate id not reported:\n" + string.Join("\n", found));
            Assert.IsTrue(found.Any(p => p.Contains("watch box") && p.Contains("inside Wall")), "Buried focus not reported:\n" + string.Join("\n", found));
            yield return null;
        }

        [UnityTest]
        public IEnumerator Camera_Is_Learned_After_The_Dwell_And_Not_Before()
        {
            bot.Player.Teleport(new Vector3(-6f, 0.02f, 0f), 180f);
            yield return bot.Wait(0.1f);
            const string id = "Security/Camera A";

            yield return Watch(CameraA, Dwell - 0.1f);
            Assert.IsFalse(Session.Intel.Knows(id), "Learned before the dwell time");

            bot.Player.SetLook(180f, 0f);
            yield return null;
            yield return Watch(CameraA, Dwell - 0.1f);
            Assert.IsFalse(Session.Intel.Knows(id), "Two glances with a break in between must not add up to one dwell");

            yield return Watch(CameraA, 0.2f);
            Assert.IsTrue(Session.Intel.Knows(id), "Not learned after an unbroken dwell");

            IntelRecord record = Session.Intel.Get(id);
            Assert.IsTrue(record.SameAs(Subject(id).Describe()), "The record must be the subject's own description");
            Assert.AreEqual("West", record.room);
            Assert.AreEqual(2, record.path.Length, "A camera record carries the two ends of its sweep");
            var camera = level.Find("Security/Camera A").GetComponent<SecurityCamera>();
            for (int i = 0; i < 2; i++)
            {
                Assert.AreEqual(0f, record.path[i].y, 0.01f, "Sweep end not on the floor");
                float yaw = Mathf.Atan2(record.path[i].x - CameraA.x, record.path[i].z - CameraA.z) * Mathf.Rad2Deg;
                Assert.AreEqual(Mathf.DeltaAngle(0f, camera.baseYaw + (i == 0 ? -camera.sweep : camera.sweep)), yaw, 0.1f, "Sweep end bearing");
            }
        }

        [UnityTest]
        public IEnumerator A_Wall_In_Between_Learns_Nothing()
        {
            bot.Player.Teleport(new Vector3(5f, 0.02f, -2f), 0f);
            yield return Watch(CameraB, 1.5f);
            Assert.IsFalse(Session.Intel.Knows("Security/Camera B"), "Learned a camera through a wall");

            wall.SetActive(false);
            yield return Watch(CameraB, 1f);
            Assert.IsTrue(Session.Intel.Knows("Security/Camera B"), "Control: without the wall the camera must be learned");
        }

        [UnityTest]
        public IEnumerator Door_Seen_From_Afar_Has_No_Lock_Facts_Until_Read_From_The_Reach()
        {
            const string id = "Doors/Locked Door";
            Vector3 focus = Subject(id).Focus;
            bot.Player.Teleport(new Vector3(focus.x, 0.02f, focus.z + 5f), 180f);
            yield return Watch(focus, 1f);
            IntelRecord far = Session.Intel.Get(id);
            Assert.IsNotNull(far, "The door was not learned from 5 m");
            Assert.IsNull(far.facts, "Lock facts learned from beyond the read range");
            Assert.AreEqual(focus, far.position);

            yield return WalkToward(focus, 2.8f);
            yield return Watch(focus, 1f);
            Assert.IsNull(Session.Intel.Get(id).facts, "Lock facts learned from 2.8 m");

            yield return WalkToward(focus, 2.2f);
            bot.Player.SetLook(0f, 0f);
            yield return null;
            yield return Watch(focus, Dwell - 0.1f);
            Assert.IsNull(Session.Intel.Get(id).facts, "Lock facts read before the dwell time");
            yield return Watch(focus, 0.3f);
            Assert.AreEqual("tier 2, card level 1", Session.Intel.Get(id).facts, "Lock facts not read from 2.2 m");

            // Walking away and glancing back must never take the read facts away again, not even for a new observer
            // (a later visit loads a new player) that has only the store to go by.
            yield return WalkAway(focus, 5f);
            yield return Watch(focus, 1f);
            Assert.AreEqual("tier 2, card level 1", Session.Intel.Get(id).facts, "A later glimpse overwrote the read lock");
            Object.DestroyImmediate(observer);
            observer = bot.Player.gameObject.AddComponent<Observer>();
            yield return Watch(focus, 1f);
            Assert.AreEqual("tier 2, card level 1", Session.Intel.Get(id).facts, "A new visit's glimpse overwrote the read lock");
        }

        [UnityTest]
        public IEnumerator Standing_In_A_Room_Learns_It()
        {
            bot.Player.Teleport(new Vector3(5f, 0.02f, -8f), 180f);
            yield return bot.Wait(Dwell - 0.1f);
            Assert.IsFalse(Session.Intel.Knows("Rooms/East"), "Room learned before the dwell time");
            yield return bot.Wait(0.2f);
            Assert.IsTrue(Session.Intel.Knows("Rooms/East"), "Standing in East did not learn it");
            Assert.IsFalse(Session.Intel.Knows("Rooms/West"), "West learned without being seen or entered");

            // Facing south, strafing west: into West without ever looking at its centre.
            bot.Input.frame.move = Vector2.right;
            yield return WaitUntil(() => bot.Player.transform.position.x < -2f, 6f, "the strafe into West");
            bot.Input.frame.move = Vector2.zero;
            yield return bot.Wait(Dwell + 0.1f);
            IntelRecord west = Session.Intel.Get("Rooms/West");
            Assert.IsNotNull(west, "Standing in West did not learn it");
            Assert.Less((west.path[0] - new Vector3(-10f, -0.05f, -10f)).magnitude, 1e-4f, "Room path must start at its bounds min");
            Assert.Less((west.path[1] - new Vector3(0f, 3f, 10f)).magnitude, 1e-4f, "Room path must end at its bounds max");
        }

        [UnityTest]
        public IEnumerator Reading_The_Note_Reveals_The_Night_Guard_Route()
        {
            Vector3 note = Subject("Pickups/Code Note").Focus;
            bot.Player.Teleport(new Vector3(note.x + 3.2f, 0.02f, note.z), 270f);
            yield return Watch(note, 1f);
            Assert.IsFalse(Session.Intel.Knows("Pickups/Code Note"), "A closeOnly note read from beyond 2.5 m");
            Assert.IsFalse(Session.Intel.Knows("Security/Guard"));

            bot.Player.Teleport(new Vector3(note.x + 1.6f, 0.02f, note.z), 270f);
            yield return Watch(note, Dwell + 0.1f);
            Assert.IsTrue(Session.Intel.Knows("Pickups/Code Note"), "The note was not read from 1.6 m");
            IntelRecord guard = Session.Intel.Get("Security/Guard");
            Assert.IsNotNull(guard, "The note's reveals were not learned");
            Assert.IsFalse(level.Find("Security/Guard").gameObject.activeSelf, "Control: the guard is switched off by day");
            CollectionAssert.AreEqual(GuardRoute, guard.path, "The revealed record must carry the patrol route");
        }

        // Nothing the bot did not look at or stand in is known afterwards.
        [UnityTest]
        public IEnumerator A_Short_Walk_Learns_Exactly_What_Was_Seen()
        {
            bot.Player.Teleport(new Vector3(5f, 0.02f, -8f), 0f);
            yield return WalkToward(new Vector3(3f, 0f, 1f), 0.3f);
            yield return Watch(CameraA, 1f);
            yield return bot.Wait(0.2f);

            var known = Session.Intel.Records.Select(r => r.id).ToList();
            CollectionAssert.AreEquivalent(new[] { "Rooms/East", "Security/Camera A" }, known, "Known: " + string.Join(", ", known));
        }

        // A few hundred subjects in view, every one timed and line-cast each step, and none learned (long dwell).
        [UnityTest]
        public IEnumerator Observer_Allocates_Nothing_Per_Step_With_Three_Hundred_Subjects_In_View()
        {
            var crowd = new GameObject("Crowd").transform;
            crowd.SetParent(level, false);
            for (int i = 0; i < 300; i++)
            {
                var thing = new GameObject("Thing " + i);
                thing.transform.SetParent(crowd, false);
                thing.transform.position = new Vector3(-4.5f + (i % 20) * 0.45f, 0.5f + (i / 20) * 0.15f, 8f);
                var subject = thing.AddComponent<IntelSubject>();
                subject.id = "Crowd/" + i;
                subject.kind = IntelKind.Loot;
                subject.range = 20f;
            }

            bot.Player.Teleport(new Vector3(0f, 0.02f, -4f), 0f);
            yield return bot.Wait(0.1f);
            observer.enabled = false;
            observer.dwell = 1000f;
            for (int i = 0; i < 5; i++) observer.Tick(0.02f);

            // Heap growth over the steps. Control: the counter must see a 64 KB array.
            long control = System.GC.GetTotalMemory(false);
            var probe = new byte[65536];
            control = System.GC.GetTotalMemory(false) - control;
            Assert.GreaterOrEqual(control, probe.Length, "Control: the heap counter does not see allocations");

            var timer = System.Diagnostics.Stopwatch.StartNew();
            long before = System.GC.GetTotalMemory(false);
            for (int i = 0; i < 100; i++) observer.Tick(0.02f);
            long allocated = System.GC.GetTotalMemory(false) - before;
            timer.Stop();

            Assert.LessOrEqual(allocated, 0, $"Observer grew the heap by {allocated} bytes over 100 steps");
            Assert.AreEqual(0, Session.Intel.OfKind(IntelKind.Loot).Count(), "Control: nothing may be learned with this dwell");
            TestContext.WriteLine($"Observer step with {IntelSubject.Active.Count} subjects: {timer.Elapsed.TotalMilliseconds / 100.0:0.000} ms");
            yield return null;
        }

        IntelSubject Subject(string id) =>
            level.GetComponentsInChildren<IntelSubject>(true).FirstOrDefault(s => s.id == id) ??
            throw new AssertionException("No subject " + id);

        IEnumerator Watch(Vector3 point, float seconds)
        {
            bot.Input.frame.move = Vector2.zero;
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                bot.LookAt(point);
                yield return null;
            }
        }

        // Walks straight at the point, looking where it goes, until the eye is within the given distance of it.
        IEnumerator WalkToward(Vector3 point, float distance)
        {
            float elapsed = 0f;
            while (true)
            {
                Vector3 flat = point - bot.Player.transform.position;
                flat.y = 0f;
                float reach = point.y > 0.5f ? Vector3.Distance(bot.Player.EyePosition, point) : flat.magnitude;
                if (reach <= distance) break;
                bot.Player.SetLook(Mathf.Atan2(flat.x, flat.z) * Mathf.Rad2Deg, 0f);
                bot.Input.frame.move = Vector2.up;
                elapsed += Time.deltaTime;
                Assert.Less(elapsed, 10f, $"Never got within {distance} m of {point}");
                yield return null;
            }

            bot.Input.frame.move = Vector2.zero;
            yield return null;
        }

        IEnumerator WalkAway(Vector3 point, float distance)
        {
            float elapsed = 0f;
            while (Vector3.Distance(bot.Player.EyePosition, point) < distance)
            {
                Vector3 away = bot.Player.transform.position - point;
                away.y = 0f;
                bot.Player.SetLook(Mathf.Atan2(away.x, away.z) * Mathf.Rad2Deg, 0f);
                bot.Input.frame.move = Vector2.up;
                elapsed += Time.deltaTime;
                Assert.Less(elapsed, 10f, "Never got away from " + point);
                yield return null;
            }

            bot.Input.frame.move = Vector2.zero;
            yield return null;
        }

        static IEnumerator WaitUntil(System.Func<bool> condition, float timeout, string what)
        {
            float elapsed = 0f;
            while (!condition())
            {
                elapsed += Time.deltaTime;
                Assert.Less(elapsed, timeout, "Timed out waiting for " + what);
                yield return null;
            }
        }

        static Transform BuildWorld(out GameObject wall)
        {
            var root = new GameObject("Level");
            root.SetActive(false);
            Transform t = root.transform;
            Transform rooms = Group("Rooms", t), security = Group("Security", t), doors = Group("Doors", t);
            Transform traversals = Group("Traversals", t), entries = Group("Entries", t), props = Group("Props", t);
            Transform loot = Group("Loot", t), pickups = Group("Pickups", t), getaway = Group("Getaway", t);

            Box("Floor", t, new Vector3(-30f, -1f, -30f), new Vector3(30f, 0f, 30f));
            Room("West", rooms, new Vector3(-10f, -0.05f, -10f), new Vector3(0f, 3f, 10f));
            Room("East", rooms, new Vector3(0f, -0.05f, -10f), new Vector3(10f, 3f, 10f));
            wall = Box("Wall", t, new Vector3(2f, 0f, 3f), new Vector3(8f, 3f, 3.2f));

            Camera("Camera A", security, CameraA, 180f);
            Camera("Camera B", security, CameraB, 180f);

            Lock locked = MakeDoor("Locked Door", doors, DoorHinge).gameObject.AddComponent<Lock>();
            locked.tier = 2;
            locked.keyLevel = 1;
            MakeDoor("Open Door", doors, new Vector3(-3.55f, 0f, -26f));
            Door entryDoor = MakeDoor("Entry Door", doors, new Vector3(-0.55f, 0f, -26f));
            Lock entryLock = entryDoor.gameObject.AddComponent<Lock>();
            entryLock.oneSided = true;
            entryDoor.gameObject.AddComponent<EntryPoint>().spawn = new Vector3(0f, 0f, -27f);

            var hatch = new GameObject("Hatch").AddComponent<TraversalLink>();
            hatch.transform.SetParent(traversals, false);
            hatch.waypoints = new[] { new Vector3(4f, 0f, -26f), new Vector3(6f, 0f, -26f) };
            Door lid = MakeDoor("Lid", hatch.transform, new Vector3(4.45f, 0f, -26f));
            hatch.opens = new[] { lid };
            hatch.gameObject.AddComponent<Lock>().glazing = true;
            hatch.gameObject.AddComponent<EntryPoint>();

            var gate = new GameObject("Side Gate");
            gate.transform.SetParent(entries, false);
            gate.transform.position = new Vector3(8f, 1f, -26f);
            gate.AddComponent<EntryPoint>();

            GameObject safe = Box("Safe", props, new Vector3(-9f, 0f, -26f), new Vector3(-8f, 1.5f, -25f));
            safe.AddComponent<Lock>().tier = 3;
            GameObject tray = Box("jewellery tray", loot, new Vector3(-8.9f, 1.5f, -25.9f), new Vector3(-8.7f, 1.6f, -25.7f));
            tray.AddComponent<Loot>().value = 12000;
            safe.AddComponent<Safe>().contents = new[] { tray };
            for (int i = 0; i < 2; i++)
            {
                GameObject cash = Box("cash box", loot, new Vector3(-6f + i, 0f, -26f), new Vector3(-5.7f + i, 0.2f, -25.7f));
                Loot item = cash.AddComponent<Loot>();
                item.label = "cash box";
                item.value = 1500;
            }

            Box("Key Card", pickups, new Vector3(-3f, 0f, -24f), new Vector3(-2.9f, 0.02f, -23.9f)).AddComponent<KeyCard>().level = 1;
            Box("Fuse Box", props, new Vector3(9.8f, 1f, -24f), new Vector3(9.9f, 1.6f, -23.5f)).AddComponent<FuseBox>();
            var spot = new GameObject("Side Street").AddComponent<GetawaySpot>();
            spot.transform.SetParent(getaway, false);
            spot.transform.position = new Vector3(0f, 0f, -29f);
            spot.cost = 800;

            var guardObject = new GameObject("Guard");
            guardObject.SetActive(false);
            guardObject.transform.SetParent(security, false);
            guardObject.transform.position = GuardRoute[0];
            guardObject.AddComponent<Guard>().route = GuardRoute;
            var belt = new GameObject("Belt Card");
            belt.transform.SetParent(guardObject.transform, false);
            belt.transform.localPosition = new Vector3(0f, 1f, -0.3f);
            belt.AddComponent<SphereCollider>().isTrigger = true;
            belt.AddComponent<Pickpocket>().owner = guardObject.transform;

            GameObject note = Box("Code Note", pickups, NotePosition - new Vector3(0.1f, 0.01f, 0.1f), NotePosition + new Vector3(0.1f, 0.01f, 0.1f));
            note.AddComponent<SafeCodeNote>();
            GameObject rota = Box("Rota", pickups, new Vector3(-9.9f, 1.2f, 9f), new Vector3(-9.85f, 1.6f, 9.4f));
            var rotaSubject = rota.AddComponent<IntelSubject>();
            rotaSubject.kind = IntelKind.Note;
            rotaSubject.label = "pre-placed rota";
            rotaSubject.closeOnly = true;

            root.SetActive(true);
            return t;
        }

        static Transform Group(string name, Transform parent)
        {
            var group = new GameObject(name).transform;
            group.SetParent(parent, false);
            return group;
        }

        static GameObject Box(string name, Transform parent, Vector3 min, Vector3 max)
        {
            GameObject box = GameObject.CreatePrimitive(PrimitiveType.Cube);
            box.name = name;
            box.transform.SetParent(parent, false);
            box.transform.position = (min + max) * 0.5f;
            box.transform.localScale = max - min;
            return box;
        }

        static void Room(string name, Transform parent, Vector3 min, Vector3 max)
        {
            var volume = new GameObject(name).AddComponent<RoomVolume>();
            volume.transform.SetParent(parent, false);
            volume.transform.position = (min + max) * 0.5f;
            volume.roomName = name;
            volume.bounds = new Bounds((min + max) * 0.5f, max - min);
            volume.anchor = new Vector3((min.x + max.x) * 0.5f, 0f, (min.z + max.z) * 0.5f);
        }

        static void Camera(string name, Transform parent, Vector3 position, float yaw)
        {
            var root = new GameObject(name);
            root.transform.SetParent(parent, false);
            root.transform.position = position;
            var head = new GameObject("Head").transform;
            head.SetParent(root.transform, false);
            var camera = root.AddComponent<SecurityCamera>();
            camera.enabled = false;
            camera.head = head;
            camera.baseYaw = yaw;
            camera.pitch = 25f;
            camera.sweep = 30f;
        }

        // A 1.1 x 2.1 m leaf in the x-y plane, hinged at its west edge, like LevelKit.Flap builds them.
        static Door MakeDoor(string name, Transform parent, Vector3 hinge)
        {
            var root = new GameObject(name);
            root.transform.SetParent(parent, false);
            root.transform.position = hinge;
            var pivot = new GameObject("Pivot").transform;
            pivot.SetParent(root.transform, false);
            GameObject leaf = GameObject.CreatePrimitive(PrimitiveType.Cube);
            leaf.name = "Leaf";
            leaf.transform.SetParent(pivot, false);
            leaf.transform.localPosition = new Vector3(0.55f, 1.05f, 0f);
            leaf.transform.localScale = new Vector3(1.1f, 2.1f, 0.05f);
            leaf.AddComponent<Rigidbody>().isKinematic = true;
            var door = root.AddComponent<Door>();
            door.pivot = pivot;
            door.leaf = leaf.GetComponent<Collider>();
            return door;
        }
    }
}
