using System.Collections;
using System.Collections.Generic;
using System.IO;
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
    // M6-L1 grey-box: the shell of the new tutorial level (scene L1, built by L1Builder from docs/level/L1_block.json),
    // walked through real input. The scene is not in the build settings while the Jeweller is the game's level, so it is
    // loaded by path. No guard, no security, no mission: the hook-up wave adds them.
    public class L1ShellTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        static int teardowns;

        Bot bot;
        L1Layout layout;

        IEnumerator Load(LevelPhase phase)
        {
            Time.captureFramerate = 50;
            Session.Begin(phase);
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene("L1");
#endif
            yield return null;
            yield return null;
            L1Quiet.Mission();
            layout = L1Layout.Find();
            Assert.IsNotNull(layout, "No L1Layout in the scene: rebuild with Dry Run > Rebuild L1");
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            yield return bot.Wait(0.3f);
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            // Suites that build their own world unload only the Jeweller: leave no L1 behind for them.
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        [UnityTest]
        public IEnumerator Scene_Is_Built_From_The_Current_Json_With_Every_Room()
        {
            yield return Load(LevelPhase.Night);
            Assert.AreEqual(L1Layout.Hash(File.ReadAllText(L1Layout.SourcePath)), layout.sourceHash,
                "The L1 scene is older than docs/level/L1_block.json: rebuild it (Dry Run > Rebuild L1)");
            Assert.Greater(layout.rooms.Length, 10);
            foreach (string room in layout.rooms) Assert.IsNotNull(RoomVolume.Find(room), "No room volume for " + room);
            foreach (string area in layout.outsideAreas) Assert.IsNotNull(RoomVolume.Find(area), "No room volume for " + area);
            foreach (string root in new[] { "Level/Backdrop/FarBank", "Level/Backdrop/Ring", "Level/Scouting", "Level/Doors", "Level/Traversals" })
                Assert.IsNotNull(GameObject.Find(root), "Missing " + root);
            Assert.IsEmpty(GameObject.Find("Level/Backdrop").GetComponentsInChildren<Collider>(true), "The backdrop has no collision");
            Assert.AreEqual(layout.scouting.Length, GameObject.Find("Level/Scouting").transform.childCount);
            Assert.AreEqual(7, layout.waysIn.Length, "Seven ways in (LEVEL_L1 5; the canal door since 30-11)");
            Assert.IsNotNull(HeistState.Instance, "L1 runs the mission (M6-L1 hook-up)");
        }

        [UnityTest]
        public IEnumerator Player_Stands_At_The_Night_Start()
        {
            yield return Load(LevelPhase.Night);
            yield return bot.Wait(0.5f);
            AssertStandsAt(layout.nightStart);
        }

        [UnityTest]
        public IEnumerator Player_Stands_At_The_Day_Start()
        {
            yield return Load(LevelPhase.Day);
            yield return bot.Wait(0.5f);
            AssertStandsAt(layout.dayStart);
        }

        void AssertStandsAt(L1Layout.Stand start)
        {
            Vector3 p = bot.Player.transform.position;
            Assert.Less(Flat(p, start.position), 0.1f, $"Player at {p}, the start is {start.position}");
            Assert.Less(Mathf.Abs(p.y - start.position.y), 0.1f, $"Player at {p}, the start is {start.position}");
            Assert.IsTrue(bot.Player.IsGrounded, "Player is not standing on the ground at the start");
            Assert.AreEqual("Street", bot.Room);
            Assert.Less(Mathf.DeltaAngle(bot.Player.Yaw, start.yaw), 1f);
        }

        [UnityTest]
        public IEnumerator Night_Start_Reaches_The_Outside_Of_All_Seven_Ways_In()
        {
            yield return Load(LevelPhase.Night);
            TestWorld.UnlockAll(false);     // the stair gate: the fire exit and the stair window are on the landing behind it
            foreach (L1Layout.Way way in layout.waysIn)
            {
                bot.Player.Teleport(layout.nightStart.position + Vector3.up * 0.02f, layout.nightStart.yaw);
                yield return bot.Wait(0.2f);
                yield return bot.WalkTo(way.outside, 40f);
                Assert.Less(Flat(bot.Player.transform.position, way.outside), 0.4f, way.name);
                // The stair gate stands 0.9 m inside the yard mouth: its street side is in the yard.
                if (way.from == "Fire Escape") Assert.AreEqual("Fire Escape", bot.Room, $"Outside of {way.name}");
                else Assert.Contains(bot.Room, new[] { "Street", "Yard" }, $"Outside of {way.name}");
            }
        }

        [UnityTest]
        public IEnumerator Player_Cannot_Leave_The_Playable_Polygon()
        {
            yield return Load(LevelPhase.Night);
            int pushed = 0;
            foreach (L1Layout.Segment s in layout.boundary)
            {
                Vector2 outward = layout.Outward(s);
                Vector3? stand = null;
                foreach (float f in new[] { 0.5f, 0.3f, 0.7f, 0.15f, 0.85f })
                {
                    Vector2 p = Vector2.Lerp(s.from, s.to, f) - outward * 0.9f;
                    if (!Physics.Raycast(new Vector3(p.x, 3f, p.y), Vector3.down, out RaycastHit hit, 4f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore)) continue;
                    if (Mathf.Abs(hit.point.y) > 0.2f) continue;
                    if (Physics.CheckCapsule(hit.point + Vector3.up * 0.4f, hit.point + Vector3.up * 1.5f, 0.32f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore)) continue;
                    stand = hit.point;
                    break;
                }

                Assert.IsTrue(stand.HasValue, $"No free stand 0.9 m inside boundary segment {s.id} {s.barrier}");
                float yaw = Mathf.Atan2(outward.x, outward.y) * Mathf.Rad2Deg;
                bot.Player.Teleport(stand.Value + Vector3.up * 0.02f, yaw);
                yield return null;
                bot.Input.frame.move = Vector2.up;
                bot.Input.frame.sprint = true;
                yield return bot.Wait(1.5f);
                bot.Input.frame.move = Vector2.zero;
                bot.Input.frame.sprint = false;
                yield return null;
                Vector3 at = bot.Player.transform.position;
                Assert.IsTrue(layout.Inside(new Vector2(at.x, at.z)), $"Left the playable polygon at segment {s.id} {s.barrier}: now at {at}");
                Assert.Greater(at.y, -0.5f, $"Fell at segment {s.id}");
                pushed++;
            }

            Assert.AreEqual(layout.boundary.Length, pushed);
        }

        [UnityTest]
        public IEnumerator Stairs_Climb_From_The_Basement_To_The_First_Floor_And_Back()
        {
            yield return Load(LevelPhase.Night);
            Vector3 basement = RoomVolume.Find("Basement Stairs").anchor;
            Vector3 upper = RoomVolume.Find("Upper Hall").anchor;
            bot.Player.Teleport(basement + Vector3.up * 0.02f, 0f);
            yield return bot.Wait(0.3f);
            Assert.AreEqual("Basement Stairs", bot.Room);

            bot.Frames = bot.AirborneFrames = 0;
            yield return bot.WalkTo(upper, 40f);
            Assert.AreEqual("Upper Hall", bot.Room);
            Assert.Greater(bot.Player.transform.position.y, 3.1f);
            Assert.Less(bot.AirborneFrames, bot.Frames * 0.05f, "Player bounced on the way up");

            bot.Frames = bot.AirborneFrames = 0;
            yield return bot.WalkTo(basement, 40f);
            Assert.AreEqual("Basement Stairs", bot.Room);
            Assert.Less(bot.Player.transform.position.y, -2.5f);
            Assert.Less(bot.AirborneFrames, bot.Frames * 0.05f, "Player bounced on the way down");
        }

        [UnityTest]
        public IEnumerator Fire_Escape_Leads_To_Its_Landing_Once_The_Gate_Is_Open()
        {
            yield return Load(LevelPhase.Night);
            Door gate = GameObject.Find("Level/Traversals/Stair Gate").GetComponent<Door>();
            Assert.IsTrue(gate.IsLocked, "The stair gate is padlocked at night");
            Vector3 outside = Way("Stair Gate").outside;
            yield return bot.WalkTo(outside, 30f);
            yield return bot.Interact(gate.leaf);
            yield return bot.Wait(0.6f);
            Assert.IsFalse(gate.IsOpen, "The padlocked gate opened from the street");

            gate.Lock.Unlock(false);
            Vector3 landing = Vector3.zero, foot = Vector3.zero;
            foreach (RoomVolume v in RoomVolume.All)
                if (v.roomName == "Fire Escape")
                {
                    if (v.bounds.min.y > 1f) landing = v.anchor;
                    else foot = v.anchor;
                }
            Assert.AreNotEqual(Vector3.zero, landing, "No landing volume");
            // Through the gate (it opens towards him and steps him back), then up the stair, measured from its foot.
            yield return bot.WalkTo(foot, 20f);
            bot.Frames = bot.AirborneFrames = 0;
            yield return bot.WalkTo(landing, 30f);
            Assert.AreEqual("Fire Escape", bot.Room);
            Assert.Greater(bot.Player.transform.position.y, 3.1f, "Not up on the landing");
            Assert.IsTrue(gate.IsOpen, "The bot went through the gate");
            Assert.Less(bot.AirborneFrames, bot.Frames * 0.05f, "Player bounced on the fire escape");
        }

        [UnityTest]
        public IEnumerator Every_Door_Opens_When_Unlocked_And_Stays_Shut_When_Locked()
        {
            yield return Load(LevelPhase.Night);
            var doors = new List<Door>(GameObject.Find("Level/Doors").GetComponentsInChildren<Door>());
            doors.Add(GameObject.Find("Level/Traversals/Stair Gate").GetComponent<Door>());
            Assert.AreEqual(14, doors.Count, "13 doors and the stair gate (LEVEL_L1 7, 30-11)");
            foreach (Door door in doors)
            {
                Lock padlock = door.Lock;
                Vector3? stand = null;
                foreach (float side in new[] { 0.9f, -0.9f, 0.65f, -0.65f })
                {
                    Vector3 p = door.DoorwayCenter + door.transform.forward * side;
                    p.y = door.transform.position.y + 0.02f;
                    if (Physics.CheckCapsule(p + Vector3.up * 0.4f, p + Vector3.up * 1.5f, 0.32f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore)) continue;
                    if (padlock != null && padlock.OpensFromInside(p)) continue;
                    stand = p;
                    break;
                }

                Assert.IsTrue(stand.HasValue, $"{door.name}: no free place to stand on its locked side");
                bot.Player.Teleport(stand.Value, 0f);
                yield return bot.Wait(0.1f);
                if (padlock != null)
                {
                    padlock.Relock();
                    yield return bot.Interact(door.leaf);
                    yield return bot.Wait(0.5f);
                    Assert.IsFalse(door.IsOpen, $"{door.name} opened while locked");
                    padlock.Unlock(false);
                }

                yield return bot.Interact(door.leaf);
                yield return bot.Wait(0.5f);
                Assert.IsTrue(door.IsOpen, $"{door.name} did not open when unlocked");
                Assert.IsTrue(door.leaf.isTrigger, $"{door.name}: an open leaf must not block");
                door.Close();
                yield return bot.Wait(0.5f);
            }
        }

        [UnityTest]
        public IEnumerator Canted_Front_Door_Works_From_Both_Sides()
        {
            yield return Load(LevelPhase.Night);
            Door door = GameObject.Find("Level/Doors/Front Door").GetComponent<Door>();
            door.Lock.Unlock(false);
            Vector3 street = Way("Front Door").outside;
            Vector3 showroom = RoomVolume.Find("Showroom").anchor;

            bot.Player.Teleport(street + Vector3.up * 0.02f, 0f);
            yield return bot.Wait(0.2f);
            yield return bot.WalkTo(showroom, 20f);
            Assert.AreEqual("Showroom", bot.Room);
            Assert.IsTrue(door.IsOpen);

            door.Close();
            yield return bot.Wait(0.6f);
            Assert.IsFalse(door.IsOpen);
            yield return bot.WalkTo(street, 20f);
            Assert.AreEqual("Street", bot.Room);
            Assert.IsTrue(door.IsOpen, "Went out without opening the front door");
        }

        [UnityTest]
        public IEnumerator Basement_Window_Needs_Both_The_Grille_And_The_Pane_Gone()
        {
            yield return Load(LevelPhase.Night);
            TraversalLink link = GameObject.Find("Level/Traversals/Basement Window").GetComponent<TraversalLink>();
            Assert.AreEqual(2, link.barriers.Length, "Grille and pane");
            Lock grille = link.barriers[0], pane = link.barriers[1];
            Collider grilleHandle = link.opens[0].leaf, paneHandle = link.opens[1].leaf;
            Assert.IsTrue(pane.glazing, "The pane is glazing");

            // From the street: nothing while either barrier holds.
            foreach (var (grilleLocked, paneLocked) in new[] { (true, true), (false, true), (true, false) })
            {
                Set(grille, grilleLocked);
                Set(pane, paneLocked);
                bot.Player.Teleport(link.StartPoint + Vector3.up * 0.02f, 0f);
                yield return bot.Wait(0.2f);
                yield return bot.Interact(grilleHandle);
                yield return bot.Wait(0.3f);
                Assert.IsFalse(bot.Player.IsTraversing, $"Climbed in with the grille {(grilleLocked ? "locked" : "open")} and the pane {(paneLocked ? "locked" : "open")}");
                Assert.AreEqual("Street", bot.Room);
            }

            // From the utility: the pane opens by hand, but the padlocked grille still holds.
            Set(grille, true);
            Set(pane, true);
            bot.Player.Teleport(link.EndPoint + Vector3.up * 0.02f, 180f);
            yield return bot.Wait(0.2f);
            Assert.AreEqual("Utility", bot.Room);
            yield return bot.Interact(paneHandle);
            yield return bot.Wait(0.3f);
            Assert.IsFalse(pane.IsLocked, "The pane's handle is inside");
            Assert.IsFalse(bot.Player.IsTraversing, "Climbed out through a padlocked grille");

            // Both gone: in from the street.
            Set(grille, false);
            Set(pane, false);
            bot.Player.Teleport(link.StartPoint + Vector3.up * 0.02f, 0f);
            yield return bot.Wait(0.2f);
            yield return bot.Use(grilleHandle);
            Assert.AreEqual("Utility", bot.Room);
        }

        [UnityTest]
        public IEnumerator Stair_Window_Is_Climbed_From_The_Landing_And_Back()
        {
            yield return Load(LevelPhase.Night);
            TraversalLink link = GameObject.Find("Level/Traversals/Stair Window").GetComponent<TraversalLink>();
            Lock sash = link.barriers[0];
            Collider handle = link.opens[0].leaf;
            bot.Player.Teleport(link.StartPoint + Vector3.up * 0.02f, 0f);
            yield return bot.Wait(0.3f);
            Assert.AreEqual("Fire Escape", bot.Room);
            yield return bot.Interact(handle);
            yield return bot.Wait(0.3f);
            Assert.IsFalse(bot.Player.IsTraversing, "Climbed through a latched sash");

            sash.Unlock(false);
            yield return bot.Use(handle);
            Assert.AreEqual("Stairwell", bot.Room);
            yield return bot.Use(handle);
            Assert.AreEqual("Fire Escape", bot.Room);
        }

        [UnityTest]
        public IEnumerator No_Room_Is_Unreachable_On_The_NavMesh()
        {
            yield return Load(LevelPhase.Night);
            Assert.IsTrue(NavMesh.SamplePosition(layout.nightStart.position, out NavMeshHit start, 0.6f, NavMesh.AllAreas), "Night start off the NavMesh");
            var path = new NavMeshPath();
            var seen = new HashSet<string>();
            foreach (RoomVolume v in RoomVolume.All)
            {
                seen.Add(v.roomName);
                Assert.IsTrue(NavMesh.SamplePosition(v.anchor, out NavMeshHit end, 0.6f, NavMesh.AllAreas), $"{v.roomName}: anchor {v.anchor} off the NavMesh");
                NavMesh.CalculatePath(start.position, end.position, NavMesh.AllAreas, path);
                Assert.AreEqual(NavMeshPathStatus.PathComplete, path.status, $"{v.roomName} cannot be reached from the night start");
            }

            foreach (string room in layout.rooms) Assert.IsTrue(seen.Contains(room), room);
        }

        static void Set(Lock padlock, bool locked)
        {
            if (locked) padlock.Relock();
            else padlock.Unlock(false);
        }

        L1Layout.Way Way(string name)
        {
            foreach (L1Layout.Way w in layout.waysIn)
                if (w.name == name) return w;
            Assert.Fail("No way in named " + name);
            return default;
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}
