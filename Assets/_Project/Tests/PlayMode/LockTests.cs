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
    public class LockTests
    {
        struct NoiseEvent
        {
            public Vector3 at;
            public float radius;
            public float time;
        }

        sealed class HoldRun
        {
            public float seconds;
            public string prompt;
            public float elapsed;
            public int ticks;
        }

        // GDD section 8, written out here on purpose: tier 1, tier 2, tier 3, glazing.
        static readonly float[][] Seconds =
        {
            new[] { 6f, 14f, 0f, 0f },
            new[] { 2f, 5f, 0f, 1.5f },
            new[] { 0f, 0f, 45f, 0f },
            new[] { 0f, 0f, 0f, 8f },
        };

        static readonly ToolId[] Tools = { ToolId.LockPick, ToolId.Crowbar, ToolId.Drill, ToolId.GlassCutter };
        static readonly Vector3 SafeCentre = new Vector3(2f, 0.6f, -4.3f);
        static readonly Vector3 BehindSpot = new Vector3(-3f, 0f, -5f);
        const string GrateHandle = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";
        static readonly Vector3 WellStand = new Vector3(7f, 0.02f, 14.6f);

        Bot bot;
        Inventory inventory;
        Interactor interactor;
        readonly List<NoiseEvent> noises = new List<NoiseEvent>();

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = bot.Player.GetComponent<Inventory>();
            interactor = bot.Player.GetComponent<Interactor>();
            GameObject.Find("Level/Security").SetActive(false);
            noises.Clear();
            Noise.Emitted += OnNoise;
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            Noise.Emitted -= OnNoise;
            Time.captureFramerate = 0;
        }

        void OnNoise(Vector3 at, float radius) => noises.Add(new NoiseEvent { at = at, radius = radius, time = Time.time });

        // M2.02 lock on a door

        [UnityTest]
        public IEnumerator Locked_Door_Blocks_The_Press_And_The_Bot()
        {
            Door door = OfficeDoor();
            Lock padlock = AddLock(door.gameObject, 1);
            yield return PlaceBeside(door);

            yield return bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen, "A press must not open a locked door");
            Assert.IsTrue(padlock.IsLocked);
            Assert.AreEqual("Locked (tier 1)", interactor.Prompt);
            Assert.AreEqual("Locked (tier 1)", door.Prompt(bot.Player));

            yield return Push(door, 2f);
            Assert.IsFalse(door.IsOpen);
            Assert.Greater(Depth(door, bot.Player.transform.position), 0.1f, "The bot walked through a locked door");

            padlock.Unlock(false);
            yield return PlaceBeside(door);
            yield return Push(door, 1.6f);
            Assert.IsTrue(door.IsOpen, "Control: the same input opens the door once it is unlocked");
            Assert.Less(Depth(door, bot.Player.transform.position), -0.3f, "Control: the bot must get through an unlocked door");
        }

        [UnityTest]
        public IEnumerator Unlocked_Door_Prompts_And_Opens_As_Before()
        {
            Door door = OfficeDoor();
            AddLock(door.gameObject, 1).Unlock(false);
            yield return PlaceBeside(door);

            yield return bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen);
            Assert.AreEqual("Close door", door.Prompt(bot.Player));
        }

        [UnityTest]
        public IEnumerator Tool_Seconds_Per_Tier_Match_The_Catalog_And_Unfit_Tools_Cannot_Hold()
        {
            Door door = OfficeDoor();
            Lock padlock = AddLock(door.gameObject, 1);
            Assert.AreEqual(4, ToolCatalog.All.Count);

            for (int t = 0; t < Tools.Length; t++)
            {
                ToolDef tool = ToolCatalog.Get(Tools[t]);
                Assert.IsTrue(inventory.SetLoadout(new[] { Tools[t] }), tool.name);

                for (int tier = 1; tier <= 3; tier++)
                {
                    padlock.glazing = false;
                    padlock.tier = tier;
                    padlock.Relock();
                    AssertHold(door, tool, Seconds[t][tier - 1], $"{tool.name} tier {tier}");
                }

                padlock.glazing = true;
                padlock.Relock();
                AssertHold(door, tool, Seconds[t][3], $"{tool.name} glazing");

                padlock.Unlock(false);
                Assert.IsFalse(door.CanHold(bot.Player, out _, out _), tool.name + " can work on an unlocked door");
            }

            inventory.SetLoadout(new ToolId[0]);
            padlock.glazing = false;
            padlock.tier = 1;
            padlock.Relock();
            Assert.IsFalse(door.CanHold(bot.Player, out float none, out string nothing), "Nothing equipped must not hold");
            Assert.AreEqual(0f, none);
            Assert.IsNull(nothing);
            yield return null;
        }

        [UnityTest]
        public IEnumerator Lock_Pick_Emits_Repeated_One_Metre_Noise_And_Leaves_The_Lock_Unforced()
        {
            Door door = OfficeDoor();
            Lock padlock = AddLock(door.gameObject, 1);
            inventory.SetLoadout(new[] { ToolId.LockPick });
            yield return PlaceBeside(door);
            noises.Clear();

            var run = new HoldRun();
            yield return Hold(door, run);

            Assert.AreEqual(6f, run.seconds);
            Assert.AreEqual("Hold E: Lock pick (6 s)", run.prompt);
            Assert.AreEqual(6f, run.elapsed, 0.05f);
            Assert.GreaterOrEqual(noises.Count, 11, "Six seconds of picking is a sound every half second");
            Assert.LessOrEqual(noises.Count, 13);
            for (int i = 0; i < noises.Count; i++)
            {
                Assert.AreEqual(1f, noises[i].radius, $"event {i}");
                Assert.Less(Vector3.Distance(noises[i].at, door.DoorwayCenter), 0.01f, "Noise must come from the doorway");
                if (i > 0) Assert.AreEqual(0.5f, noises[i].time - noises[i - 1].time, 0.03f, $"gap before event {i}");
            }

            Assert.IsFalse(padlock.IsLocked);
            Assert.IsFalse(padlock.WasForced, "Picking leaves no damage");
            Assert.IsFalse(door.IsOpen, "Unlocking is not opening");
            yield return bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen);
        }

        [UnityTest]
        public IEnumerator Crowbar_Emits_One_Twelve_Metre_Burst_And_Forces_The_Lock()
        {
            Door door = OfficeDoor();
            Lock padlock = AddLock(door.gameObject, 2);
            inventory.SetLoadout(new[] { ToolId.Crowbar });
            yield return PlaceBeside(door);
            noises.Clear();

            var run = new HoldRun();
            yield return Hold(door, run, completeAtEnd: false);
            Assert.AreEqual(5f, run.seconds);
            Assert.AreEqual("Hold E: Crowbar (5 s)", run.prompt);
            Assert.AreEqual(0, noises.Count, "A crowbar is silent until the lock gives");
            Assert.IsTrue(padlock.IsLocked);

            door.HoldComplete(bot.Player);
            Assert.AreEqual(1, noises.Count);
            Assert.AreEqual(12f, noises[0].radius);
            Assert.Less(Vector3.Distance(noises[0].at, door.DoorwayCenter), 0.01f);
            Assert.IsFalse(padlock.IsLocked);
            Assert.IsTrue(padlock.WasForced);

            yield return bot.Wait(0.3f);
            Assert.AreEqual(1, noises.Count);
        }

        [UnityTest]
        public IEnumerator Hold_Noise_Starts_Again_With_Each_New_Hold()
        {
            Door door = OfficeDoor();
            AddLock(door.gameObject, 1);
            inventory.SetLoadout(new[] { ToolId.LockPick });
            noises.Clear();

            yield return Hold(door, new HoldRun(), until: 0.1f, completeAtEnd: false);
            Assert.AreEqual(1, noises.Count, "The first sound comes as the work starts");
            yield return bot.Wait(0.1f);
            yield return Hold(door, new HoldRun(), until: 0.1f, completeAtEnd: false);
            Assert.AreEqual(2, noises.Count, "A fresh hold starts with a sound, wherever the last one stopped");
        }

        // M2.06 key cards

        [UnityTest]
        public IEnumerator Card_Of_Sufficient_Level_Opens_At_Once_And_Insufficient_Does_Not()
        {
            Door door = OfficeDoor();
            Lock padlock = AddLock(door.gameObject, 2, keyLevel: 2);
            Assert.IsFalse(padlock.OpensWithCard(1));
            Assert.IsTrue(padlock.OpensWithCard(2));
            Assert.IsTrue(padlock.OpensWithCard(3));
            yield return PlaceBeside(door);

            inventory.AddKeyCard(1);
            yield return bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen, "A level 1 card must not open a level 2 lock");
            Assert.IsTrue(padlock.IsLocked);
            Assert.AreEqual("Locked (tier 2)", interactor.Prompt);

            inventory.AddKeyCard(2);
            Assert.AreEqual("Unlock door with key card", door.Prompt(bot.Player));
            yield return bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "A level 2 card opens a level 2 lock in one press");
            Assert.IsFalse(padlock.IsLocked);
            Assert.IsFalse(padlock.WasForced, "A card is not forcing");
        }

        [UnityTest]
        public IEnumerator Higher_Card_Opens_Lower_Tier_But_No_Card_Opens_A_Lock_Without_A_Key_Level()
        {
            Door door = OfficeDoor();
            Lock padlock = AddLock(door.gameObject, 3, keyLevel: 2);
            yield return PlaceBeside(door);
            inventory.AddKeyCard(3);

            yield return bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "A level 3 card opens a tier whose key level is 2");
            Assert.IsFalse(padlock.IsLocked);

            door.Close();
            yield return bot.Wait(0.6f);
            padlock.keyLevel = 0;
            padlock.Relock();
            yield return bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen, "A lock with no key level takes no card");
            Assert.IsTrue(padlock.IsLocked);
        }

        [UnityTest]
        public IEnumerator Key_Card_On_The_Floor_Is_Taken_And_Raises_The_Key_Level()
        {
            GameObject card = Fixture("Test Card", new Vector3(0f, 0.6f, -4.3f), new Vector3(0.3f, 0.1f, 0.3f));
            card.AddComponent<KeyCard>().level = 3;
            yield return Place(new Vector3(0f, 0.02f, -5.4f), 0f);
            Assert.AreEqual(0, inventory.KeyLevel);

            yield return bot.Interact(card.GetComponent<Collider>());

            Assert.AreEqual(3, inventory.KeyLevel);
            Assert.IsFalse(card.activeSelf, "A taken card is gone");
        }

        [UnityTest]
        public IEnumerator Pickpocket_Works_Only_From_Behind_And_Only_Once()
        {
            var owner = new GameObject("Test Mark").transform;
            owner.SetPositionAndRotation(BehindSpot, Quaternion.identity);
            Vector3 belt = BehindSpot + new Vector3(0f, 1f, -0.25f);
            GameObject beltObject = Fixture("Test Belt", belt, Vector3.one * 0.25f);
            beltObject.GetComponent<Collider>().isTrigger = true;
            var pocket = beltObject.AddComponent<Pickpocket>();
            pocket.owner = owner;
            pocket.level = 2;

            yield return Place(BehindSpot + new Vector3(0f, 0.02f, 1.6f), 180f);
            Assert.IsFalse(pocket.FromBehind(bot.Player));
            yield return bot.Interact(pocket.GetComponent<Collider>());
            Assert.IsFalse(pocket.Taken, "Nothing is lifted from the front");
            Assert.AreEqual(0, inventory.KeyLevel);
            Assert.AreEqual("Key card on the belt (get behind)", interactor.Prompt);

            yield return Place(BehindSpot + new Vector3(0f, 0.02f, -1.2f), 0f);
            Assert.IsTrue(pocket.FromBehind(bot.Player));
            Assert.AreEqual("Lift key card (level 2)", pocket.Prompt(bot.Player));
            yield return bot.Interact(pocket.GetComponent<Collider>());
            Assert.IsTrue(pocket.Taken);
            Assert.AreEqual(2, inventory.KeyLevel);
            Assert.IsNull(pocket.Prompt(bot.Player), "An emptied belt offers nothing");

            pocket.level = 3;
            yield return bot.Interact(pocket.GetComponent<Collider>());
            Assert.AreEqual(2, inventory.KeyLevel, "The belt gives its card once");
        }

        [UnityTest]
        public IEnumerator Pickpocketed_Card_Opens_A_Locked_Door()
        {
            Door door = OfficeDoor();
            AddLock(door.gameObject, 2, keyLevel: 2);
            var owner = new GameObject("Test Mark").transform;
            owner.SetPositionAndRotation(BehindSpot, Quaternion.identity);
            GameObject beltObject = Fixture("Test Belt", BehindSpot + new Vector3(0f, 1f, -0.25f), Vector3.one * 0.25f);
            var pocket = beltObject.AddComponent<Pickpocket>();
            pocket.owner = owner;

            yield return Place(BehindSpot + new Vector3(0f, 0.02f, -1.2f), 0f);
            yield return bot.Interact(beltObject.GetComponent<Collider>());
            Assert.AreEqual(2, inventory.KeyLevel);

            yield return PlaceBeside(door);
            yield return bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen);
        }

        // Guards never obey the lock

        [UnityTest]
        public IEnumerator Door_Opened_And_Closed_By_A_Guard_Is_Still_Locked_For_The_Player()
        {
            Door door = OfficeDoor();
            Lock padlock = AddLock(door.gameObject, 1);
            yield return PlaceBeside(door);

            door.Open(door.DoorwayCenter + Vector3.forward);
            yield return bot.Wait(0.6f);
            Assert.IsTrue(door.IsOpen, "A guard's key opens the door whatever the lock says");
            Assert.IsTrue(padlock.IsLocked);
            Assert.IsFalse(padlock.WasForced);

            Assert.IsTrue(door.Close());
            yield return bot.Wait(0.6f);
            Assert.IsFalse(door.IsOpen);
            Assert.IsTrue(padlock.IsLocked, "Closing must not clear or reset the lock");

            yield return bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen, "The player still cannot open it");
            Assert.AreEqual("Locked (tier 1)", interactor.Prompt);
        }

        // M2.03 traversal locks

        [UnityTest]
        public IEnumerator Glazing_Lock_Yields_Only_To_The_Cutter_Or_The_Crowbar()
        {
            TraversalLink window = GameObject.Find("Level/Traversals/Basement Window").GetComponent<TraversalLink>();
            Lock glass = AddLock(window.gameObject, 1, glazing: true);
            TraversalEnd end = GameObject.Find(GrateHandle).GetComponent<TraversalEnd>();
            yield return Place(WellStand, 180f);
            // Batch 06 (GDD 13.11, 13.13 #19): the light-well grate is lifted before the pane below is worked.
            yield return bot.Interact(GameObject.Find(GrateHandle).GetComponent<Collider>());
            yield return bot.Wait(0.5f);

            inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Drill });
            Assert.IsFalse(end.CanHold(bot.Player, out _, out _), "A pick cannot pick glass");
            inventory.Equip(2);
            Assert.IsFalse(end.CanHold(bot.Player, out _, out _), "A drill cannot cut glass");

            inventory.SetLoadout(new[] { ToolId.GlassCutter });
            Assert.IsTrue(end.CanHold(bot.Player, out float cutter, out string cutterPrompt));
            Assert.AreEqual(8f, cutter);
            Assert.AreEqual("Hold E: Glass cutter (8 s)", cutterPrompt);

            inventory.SetLoadout(new[] { ToolId.Crowbar });
            Assert.IsTrue(end.CanHold(bot.Player, out float crowbar, out string crowbarPrompt));
            Assert.AreEqual(1.5f, crowbar);
            Assert.AreEqual("Hold E: Crowbar (1.5 s)", crowbarPrompt);

            inventory.SetLoadout(new[] { ToolId.GlassCutter });
            noises.Clear();
            var run = new HoldRun();
            yield return Hold(end, run);
            Assert.AreEqual(8f, run.elapsed, 0.05f);
            Assert.GreaterOrEqual(noises.Count, 15);
            foreach (NoiseEvent noise in noises) Assert.AreEqual(2f, noise.radius);
            Assert.IsFalse(glass.IsLocked);
            Assert.IsTrue(glass.WasForced, "A hole cut in a pane is damage security can see");
        }

        [UnityTest]
        public IEnumerator Locked_Traversal_Blocks_Then_Works_After_The_Lock_Is_Defeated()
        {
            TraversalLink window = GameObject.Find("Level/Traversals/Basement Window").GetComponent<TraversalLink>();
            Lock glass = AddLock(window.gameObject, 1, glazing: true);
            Collider handle = GameObject.Find(GrateHandle).GetComponent<Collider>();
            TraversalEnd end = handle.GetComponent<TraversalEnd>();
            yield return Place(WellStand, 180f);
            string roomBefore = bot.Room;

            yield return bot.Interact(handle);
            Assert.IsFalse(bot.Player.IsTraversing, "A locked window must not be climbed");
            Assert.AreEqual(roomBefore, bot.Room);
            Assert.AreEqual("Locked (glazing)", interactor.Prompt);
            Assert.AreEqual("Locked (glazing)", end.Prompt(bot.Player));

            inventory.SetLoadout(new[] { ToolId.Crowbar });
            noises.Clear();
            yield return Hold(end, new HoldRun());
            Assert.IsFalse(glass.IsLocked);
            Assert.IsTrue(glass.WasForced);
            Assert.AreEqual(1, noises.Count);
            Assert.AreEqual(12f, noises[0].radius);

            yield return bot.Use(handle);
            Assert.AreEqual("Utility", bot.Room, "After the lock is defeated the window works as before");
        }

        // M2.07 safe

        [UnityTest]
        public IEnumerator Safe_Opens_By_Code_After_Reading_The_Note()
        {
            Safe safe = BuildSafe(out GameObject[] contents);
            GameObject note = Fixture("Test Note", new Vector3(-1f, 0.6f, -4.3f), new Vector3(0.3f, 0.1f, 0.3f));
            note.AddComponent<SafeCodeNote>();
            foreach (GameObject item in contents) Assert.IsFalse(item.activeSelf, "Contents must start hidden");
            yield return Place(SafeStand, 0f);

            yield return bot.Interact(safe.GetComponent<Collider>());
            Assert.IsFalse(safe.IsOpen, "The safe does not open without the code");
            Assert.AreEqual("Safe (needs the code or a drill)", interactor.Prompt);
            Assert.IsFalse(safe.CanHold(bot.Player, out _, out _));

            yield return Place(new Vector3(-1f, 0.02f, -5.4f), 0f);
            yield return bot.Interact(note.GetComponent<Collider>());
            Assert.IsTrue(inventory.KnowsSafeCode);
            Assert.IsFalse(note.activeSelf, "A read note is gone");

            yield return Place(SafeStand, 0f);
            Assert.AreEqual("Enter the safe code", safe.Prompt(bot.Player));
            foreach (GameObject item in contents) Assert.IsFalse(item.activeSelf, "Still shut before the press");
            yield return bot.Interact(safe.GetComponent<Collider>());

            Assert.IsTrue(safe.IsOpen);
            Assert.IsFalse(safe.GetComponent<Lock>().IsLocked);
            Assert.IsFalse(safe.GetComponent<Lock>().WasForced, "The code is not forcing");
            foreach (GameObject item in contents) Assert.IsTrue(item.activeSelf, "Contents must show once open");
            Assert.IsNull(safe.Prompt(bot.Player));
            Assert.IsEmpty(noises.FindAll(n => n.radius != 3.5f && n.radius != 9f), "The code makes no noise");
        }

        [UnityTest]
        [Timeout(300000)]
        public IEnumerator Safe_Opens_By_Drill_In_45_Seconds_With_Continuous_Ten_Metre_Noise()
        {
            Safe safe = BuildSafe(out GameObject[] contents);
            inventory.SetLoadout(new[] { ToolId.Drill });
            yield return Place(SafeStand, 0f);
            noises.Clear();

            var run = new HoldRun();
            yield return Hold(safe, run, completeAtEnd: false);

            Assert.AreEqual(45f, run.seconds);
            Assert.AreEqual("Hold E: Drill (45 s)", run.prompt);
            Assert.AreEqual(45f, run.elapsed, 0.05f);
            Assert.IsFalse(safe.IsOpen, "The safe holds until the drill has run its time");
            foreach (GameObject item in contents) Assert.IsFalse(item.activeSelf);
            Assert.GreaterOrEqual(noises.Count, 89, "45 s of drilling is a sound every half second");
            Assert.LessOrEqual(noises.Count, 91);
            for (int i = 0; i < noises.Count; i++)
            {
                Assert.AreEqual(10f, noises[i].radius, $"event {i}");
                if (i > 0) Assert.AreEqual(0.5f, noises[i].time - noises[i - 1].time, 0.03f, $"gap before event {i}");
            }

            safe.HoldComplete(bot.Player);
            Assert.IsTrue(safe.IsOpen);
            Assert.IsFalse(safe.GetComponent<Lock>().IsLocked);
            Assert.IsTrue(safe.GetComponent<Lock>().WasForced, "Drilling leaves a wrecked lock");
            foreach (GameObject item in contents) Assert.IsTrue(item.activeSelf);
            Assert.IsFalse(safe.CanHold(bot.Player, out _, out _), "An open safe has nothing left to drill");
        }

        [UnityTest]
        public IEnumerator Safe_Cannot_Be_Opened_By_A_Third_Tool()
        {
            Safe safe = BuildSafe(out GameObject[] contents);
            inventory.SetLoadout(new[] { ToolId.Crowbar, ToolId.LockPick, ToolId.GlassCutter });
            yield return Place(SafeStand, 0f);

            for (int slot = 1; slot <= 3; slot++)
            {
                inventory.Equip(slot);
                Assert.IsFalse(safe.CanHold(bot.Player, out float seconds, out string prompt), inventory.Equipped.name);
                Assert.AreEqual(0f, seconds);
                Assert.IsNull(prompt);
                safe.HoldComplete(bot.Player);
                Assert.IsFalse(safe.IsOpen, inventory.Equipped.name + " must not open the safe even when forced through");
                Assert.IsTrue(safe.GetComponent<Lock>().IsLocked);
            }

            foreach (GameObject item in contents) Assert.IsFalse(item.activeSelf);
            Assert.AreEqual(0, noises.FindAll(n => n.radius == 12f).Count, "No crowbar burst from a failed attempt");
        }

        // Helpers

        static Door OfficeDoor() => GameObject.Find("Level/Doors/Office Door").GetComponent<Door>();

        static Lock AddLock(GameObject target, int tier, int keyLevel = 0, bool glazing = false)
        {
            Lock padlock = target.GetComponent<Lock>();
            if (padlock == null) padlock = target.AddComponent<Lock>();
            padlock.tier = tier;
            padlock.keyLevel = keyLevel;
            padlock.glazing = glazing;
            padlock.Relock();
            return padlock;
        }

        static Vector3 SafeStand => new Vector3(SafeCentre.x, 0.02f, SafeCentre.z - 1.1f);

        // Built inactive so Awake runs after the contents are wired up, like a level builder would.
        static Safe BuildSafe(out GameObject[] contents)
        {
            var root = new GameObject("Test Safe");
            root.SetActive(false);
            root.transform.position = SafeCentre;
            root.AddComponent<BoxCollider>().size = new Vector3(0.8f, 1.2f, 0.8f);
            var safe = root.AddComponent<Safe>();
            root.GetComponent<Lock>().tier = 3;
            contents = new GameObject[2];
            for (int i = 0; i < contents.Length; i++)
            {
                contents[i] = new GameObject("Test Cash " + i);
                contents[i].transform.SetParent(root.transform, false);
            }

            safe.contents = contents;
            root.SetActive(true);
            return safe;
        }

        static GameObject Fixture(string name, Vector3 centre, Vector3 size)
        {
            var item = new GameObject(name);
            item.transform.position = centre;
            item.AddComponent<BoxCollider>().size = size;
            return item;
        }

        // Which side of the door the player is on: positive is the side the stand point is on.
        static float Depth(Door door, Vector3 position)
        {
            Vector3 normal = door.transform.forward;
            normal.y = 0f;
            Vector3 offset = position - door.DoorwayCenter;
            offset.y = 0f;
            return Vector3.Dot(offset, -normal);
        }

        IEnumerator PlaceBeside(Door door)
        {
            Vector3 normal = door.transform.forward;
            normal.y = 0f;
            Vector3 at = door.DoorwayCenter - normal.normalized * 1.0f;
            at.y = door.transform.position.y + 0.02f;
            Vector3 to = door.DoorwayCenter - at;
            yield return Place(at, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg);
        }

        IEnumerator Place(Vector3 position, float yaw)
        {
            bot.Player.Teleport(position, yaw);
            yield return bot.Wait(0.2f);
        }

        // Walks straight ahead with interact pressed every frame, the way a player leans on a door.
        IEnumerator Push(Door door, float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                bot.Input.frame.move = Vector2.up;
                bot.Input.frame.interact = !door.IsOpen && !door.IsMoving;
                yield return null;
            }

            bot.Input.frame.move = Vector2.zero;
            yield return null;
        }

        // Holds the way the player package will: a tick per frame for the reported duration, then the completion.
        IEnumerator Hold(IHoldInteractable target, HoldRun run, float until = -1f, bool completeAtEnd = true)
        {
            Assert.IsTrue(target.CanHold(bot.Player, out run.seconds, out run.prompt), "CanHold is false for the equipped tool");
            float end = until > 0f ? until : run.seconds;
            while (run.elapsed < end)
            {
                run.elapsed += Time.deltaTime;
                run.ticks++;
                target.HoldTick(bot.Player, Mathf.Clamp01(run.elapsed / run.seconds));
                yield return null;
            }

            if (completeAtEnd) target.HoldComplete(bot.Player);
        }

        void AssertHold(IHoldInteractable target, ToolDef tool, float expected, string what)
        {
            bool can = target.CanHold(bot.Player, out float seconds, out string prompt);
            Assert.AreEqual(expected > 0f, can, what);
            Assert.AreEqual(expected, seconds, what);
            if (!can) Assert.IsNull(prompt, what);
            else StringAssert.StartsWith("Hold E: " + tool.name + " (", prompt, what);
        }
    }
}
