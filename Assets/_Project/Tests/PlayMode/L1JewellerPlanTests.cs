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
    // M6-L1 jeweller plan (30-11 enlargement, docs/LEVEL_L1.md 4 and 20.5): the showroom is big enough to walk round, its
    // aisles take two bodies side by side, it has no narrow dead ends, every door can be walked through, and the value
    // is reached by two routes that share nothing before the stairwell. Measured on the built grey-box (colliders,
    // NavMesh, the Bot through real input), against the rules L1Builder copies from docs/level/L1_block.json.
    public class L1JewellerPlanTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        const float Cell = 0.1f;
        static int teardowns;
        static readonly int Mask = ~(1 << PlayerFactory.PlayerLayer);

        Bot bot;
        L1Layout layout;

        IEnumerator Load()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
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
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 plan " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        [UnityTest]
        public IEnumerator Showroom_Has_At_Least_50_m2_Of_Clear_Floor()
        {
            yield return Load();
            Assert.GreaterOrEqual(layout.showroomAreaMin, 50f, "LEVEL_L1 4: the showroom has at least 50 m2 of floor");
            // Every 0.1 m cell of showroom floor with no wall above it; furniture and display beds stand on floor, so they count.
            int cells = ShowroomFloor().Count(p => !Physics.OverlapBox(p + Vector3.up * 1.5f, new Vector3(Cell, 0.1f, Cell) * 0.45f, Quaternion.identity, Mask,
                QueryTriggerInteraction.Ignore).Any(c => !IsFitOut(c)));
            float area = cells * Cell * Cell;
            Assert.GreaterOrEqual(area, layout.showroomAreaMin, $"Showroom clear floor {area:0.0} m2");
            Assert.Less(area, 60f, $"Showroom clear floor {area:0.0} m2: more than the plan's 53 m2, the walls are missing");
        }

        [UnityTest]
        public IEnumerator Showroom_Walking_Loops_Keep_Aisles_Of_1_4_m()
        {
            yield return Load();
            Assert.IsNotEmpty(layout.showroomLoops, "No walking loop in the layout");
            Assert.GreaterOrEqual(layout.aisleMin, 1.4f, "LEVEL_L1 4: aisles of 1.4 m (the player and a guard side by side)");
            float r = layout.aisleMin * 0.5f - 0.01f;
            // Control: the sweep feels the furniture.
            Vector3 island = GameObject.Find("Level/Jeweller/Ground/Furniture/Display Island").GetComponent<Collider>().bounds.center;
            Assert.IsTrue(Body(new Vector3(island.x, 0f, island.z), r), "The sweep does not see the display island");

            foreach (L1Layout.Loop loop in layout.showroomLoops)
            {
                Assert.GreaterOrEqual(loop.points.Length, 3, loop.name);
                for (int i = 0; i < loop.points.Length; i++)
                {
                    Vector2 a = loop.points[i], b = loop.points[(i + 1) % loop.points.Length];
                    int n = Mathf.CeilToInt((b - a).magnitude / 0.05f);
                    for (int k = 0; k <= n; k++)
                    {
                        Vector2 p = Vector2.Lerp(a, b, (float)k / n);
                        Vector3 feet = new Vector3(p.x, 0f, p.y);
                        Assert.AreEqual("Showroom", RoomVolume.At(feet + Vector3.up * 0.1f)?.roomName, $"{loop.name}: ({p.x:0.00}, {p.y:0.00}) is not in the showroom");
                        Assert.IsFalse(Body(feet, r), $"{loop.name}: the aisle at ({p.x:0.00}, {p.y:0.00}) is narrower than {layout.aisleMin} m ({Blocker(feet, r)})");
                    }

                    // The player's NavMesh (agent 0.35 m) walks the leg straight.
                    Assert.IsTrue(NavMesh.SamplePosition(new Vector3(a.x, 0f, a.y), out NavMeshHit from, 0.2f, NavMesh.AllAreas), $"{loop.name}: ({a.x}, {a.y}) is off the NavMesh");
                    Assert.IsTrue(NavMesh.SamplePosition(new Vector3(b.x, 0f, b.y), out NavMeshHit to, 0.2f, NavMesh.AllAreas), $"{loop.name}: ({b.x}, {b.y}) is off the NavMesh");
                    var path = new NavMeshPath();
                    NavMesh.CalculatePath(from.position, to.position, NavMesh.AllAreas, path);
                    Assert.AreEqual(NavMeshPathStatus.PathComplete, path.status, $"{loop.name}: no path from {a} to {b}");
                    float length = 0f;
                    for (int c = 1; c < path.corners.Length; c++) length += (path.corners[c] - path.corners[c - 1]).magnitude;
                    Assert.Less(length, (b - a).magnitude * 1.05f + 0.1f, $"{loop.name}: the leg from {a} to {b} is not walked straight ({length:0.00} m)");
                }
            }
        }

        [UnityTest]
        public IEnumerator Showroom_Has_No_Dead_End_Narrower_Than_1_2_m()
        {
            yield return Load();
            Assert.GreaterOrEqual(layout.pocketMin, 1.2f, "LEVEL_L1 4: no pocket narrower than 1.2 m");
            List<Vector3> floor = ShowroomFloor();
            List<Vector2> narrow = Narrow(floor, out int stand);
            Assert.Greater(stand, 2000, "Too few places to stand: the showroom is not built");
            Assert.IsEmpty(narrow, $"{narrow.Count} places in a pocket narrower than {layout.pocketMin} m, first at " +
                                   string.Join(", ", narrow.Take(5).Select(p => $"({p.x:0.00}, {p.y:0.00})")));

            // Control: a pocket 1.0 m wide and 1.5 m deep, built on the open floor by the front door, is found.
            var walls = new List<GameObject>();
            foreach (var (min, max) in new[] { (new Vector3(0.3f, 0f, 0.95f), new Vector3(1.5f, 2f, 1.05f)),
                                               (new Vector3(0.3f, 0f, 0.95f), new Vector3(0.4f, 2f, 2.55f)),
                                               (new Vector3(1.4f, 0f, 0.95f), new Vector3(1.5f, 2f, 2.55f)) })
            {
                GameObject w = GameObject.CreatePrimitive(PrimitiveType.Cube);
                w.transform.position = (min + max) * 0.5f;
                w.transform.localScale = max - min;
                walls.Add(w);
            }

            Physics.SyncTransforms();
            List<Vector2> control = Narrow(floor.Where(p => p.x > -0.5f && p.x < 2.5f && p.z > 0.5f && p.z < 3.5f).ToList(), out _);
            foreach (GameObject w in walls) Object.Destroy(w);
            Assert.IsTrue(control.Any(p => p.x > 0.4f && p.x < 1.4f && p.y > 1.05f && p.y < 2.0f), "The control pocket (1.0 m wide) was not found");
        }

        // Where the player (0.35 m) can stand but no body of the pocket width fits close by, he stands in something
        // narrower than that width. A room's corners pass (a 1.2 m body reaches them within (0.6 - 0.35) * sqrt 2).
        List<Vector2> Narrow(List<Vector3> floor, out int stand)
        {
            const float player = 0.35f;
            float body = layout.pocketMin * 0.5f - 0.01f;
            var doors = Object.FindObjectsByType<Door>(FindObjectsInactive.Exclude).Select(d => d.DoorwayCenter).Where(d => Mathf.Abs(d.y - 1f) < 1.5f).ToList();
            var at = new List<Vector2>();
            var wide = new List<Vector2>();
            foreach (Vector3 p in floor)
            {
                if (doors.Any(d => Flat(d, p) < 0.7f)) continue;          // a doorway is narrow by nature
                if (!Body(p, player)) at.Add(new Vector2(p.x, p.z));
                if (!Body(p, body)) wide.Add(new Vector2(p.x, p.z));
            }

            stand = at.Count;
            float reach = (body - player) * 1.4143f + Cell;
            return at.Where(p => wide.All(w => (w - p).sqrMagnitude > reach * reach)).ToList();
        }

        [UnityTest]
        public IEnumerator Every_Door_Is_Walked_Through_Both_Ways_When_Unlocked()
        {
            yield return Load();
            TestWorld.UnlockAll(false);
            // The jeweller's doors; the stair gate opens onto the fire escape's ramp and is walked by L1ShellTests.
            var doors = new List<Door>(GameObject.Find("Level/Doors").GetComponentsInChildren<Door>());
            Assert.AreEqual(13, doors.Count, "13 doors (LEVEL_L1 7, 30-11)");
            foreach (Door door in doors)
            {
                Vector3? a = Stand(door, 1f), b = Stand(door, -1f);
                Assert.IsTrue(a.HasValue && b.HasValue, $"{door.name}: no free place to stand on both sides ({Why(door, 1f)} | {Why(door, -1f)})");
                string roomA = RoomVolume.At(a.Value + Vector3.up * 0.1f)?.roomName, roomB = RoomVolume.At(b.Value + Vector3.up * 0.1f)?.roomName;
                bot.Player.Teleport(a.Value + Vector3.up * 0.02f, 0f);
                yield return bot.Wait(0.2f);
                yield return bot.WalkTo(b.Value, 20f);
                Assert.Less(Flat(bot.Player.transform.position, b.Value), 0.4f, $"{door.name}: did not get through from {roomA}");
                Assert.AreEqual(roomB, bot.Room, $"{door.name}: through from {roomA}");
                Assert.IsTrue(door.IsOpen, $"{door.name}: walked through without opening it");
                door.Close();
                yield return bot.Wait(0.6f);
                yield return bot.WalkTo(a.Value, 20f);
                Assert.Less(Flat(bot.Player.transform.position, a.Value), 0.4f, $"{door.name}: did not get back through from {roomB}");
                Assert.AreEqual(roomA, bot.Room, $"{door.name}: back through from {roomB}");
                door.Close();
                yield return bot.Wait(0.6f);
            }
        }

        [UnityTest]
        public IEnumerator The_Value_Is_Reached_By_Routes_That_Share_Nothing_Before_The_Stairwell()
        {
            yield return Load();
            TestWorld.UnlockAll(false);
            Vector3 vault = RoomVolume.Find("Strong Room").anchor;

            // A: the side door, across the showroom, the staff door, the back hall, the stair door.
            var a = new HashSet<string>();
            L1Layout.Way side = layout.waysIn.First(w => w.name == "Side Door");
            bot.Player.Teleport(side.outside + Vector3.up * 0.02f, 0f);
            yield return bot.Wait(0.2f);
            yield return Track(bot.WalkTo(vault, 60f), a);
            Assert.AreEqual("Strong Room", bot.Room, "Route A ends in the strong room");

            // B: the basement window (grille and pane gone), the utility, the cellar, up the basement stairs.
            var b = new HashSet<string>();
            TraversalLink grille = GameObject.Find("Level/Traversals/Basement Window").GetComponent<TraversalLink>();
            foreach (Lock barrier in grille.barriers) barrier.Unlock(false);
            bot.Player.Teleport(grille.StartPoint + Vector3.up * 0.02f, 0f);
            yield return bot.Wait(0.2f);
            yield return bot.Use(grille.opens[0].leaf);
            Assert.AreEqual("Utility", bot.Room, "Route B starts in the utility");
            yield return Track(bot.WalkTo(vault, 60f), b);
            Assert.AreEqual("Strong Room", bot.Room, "Route B ends in the strong room");

            // C: the stair window from the fire escape landing, down the stairwell.
            var c = new HashSet<string>();
            TraversalLink sash = GameObject.Find("Level/Traversals/Stair Window").GetComponent<TraversalLink>();
            foreach (Lock barrier in sash.barriers) barrier.Unlock(false);
            bot.Player.Teleport(sash.StartPoint + Vector3.up * 0.02f, 0f);
            yield return bot.Wait(0.2f);
            yield return bot.Use(sash.opens[0].leaf);
            yield return Track(bot.WalkTo(vault, 60f), c);
            Assert.AreEqual("Strong Room", bot.Room, "Route C ends in the strong room");

            var last = new HashSet<string> { "Stairwell", "Strong Room", "(none)" };
            CollectionAssert.IsSupersetOf(a, new[] { "Showroom", "Back Hall" }, "Route A: " + string.Join(", ", a));
            CollectionAssert.IsSupersetOf(b, new[] { "Utility", "Cellar", "Basement Stairs" }, "Route B: " + string.Join(", ", b));
            var shared = a.Intersect(b).Where(r => !last.Contains(r)).ToList();
            Assert.IsEmpty(shared, "Routes A and B share rooms before the stairwell: " + string.Join(", ", shared));
            shared = c.Intersect(a.Union(b)).Where(r => !last.Contains(r)).ToList();
            Assert.IsEmpty(shared, "Route C shares rooms with A or B before the stairwell: " + string.Join(", ", shared));
        }

        IEnumerator Track(IEnumerator walk, HashSet<string> rooms)
        {
            while (walk.MoveNext())
            {
                rooms.Add(bot.Room);
                yield return walk.Current;
            }

            rooms.Add(bot.Room);
        }

        // Floor points of the showroom on a 0.1 m grid: inside a showroom volume, with the ground floor under them.
        static List<Vector3> ShowroomFloor()
        {
            var volumes = RoomVolume.All.Where(v => v.roomName == "Showroom").ToList();
            Assert.IsNotEmpty(volumes, "No showroom volume");
            Bounds all = volumes[0].bounds;
            foreach (RoomVolume v in volumes) all.Encapsulate(v.bounds);
            var points = new List<Vector3>();
            for (float x = all.min.x + Cell * 0.5f; x < all.max.x; x += Cell)
            for (float z = all.min.z + Cell * 0.5f; z < all.max.z; z += Cell)
            {
                var p = new Vector3(x, 0f, z);
                if (RoomVolume.At(p + Vector3.up * 0.5f)?.roomName != "Showroom") continue;
                if (!Physics.Raycast(p + Vector3.up * 0.6f, Vector3.down, out RaycastHit hit, 0.8f, Mask, QueryTriggerInteraction.Ignore) || Mathf.Abs(hit.point.y) > 0.05f) continue;
                points.Add(p);
            }

            return points;
        }

        static bool IsFitOut(Collider c)
        {
            Transform parent = c.transform.parent;
            return parent != null && (parent.name == "Furniture" || parent.name.EndsWith("Display"));
        }

        // A standing body of radius r at feet p, 1.8 m tall, clear of the floor.
        static bool Body(Vector3 p, float r) =>
            Physics.CheckCapsule(p + Vector3.up * (r + 0.05f), p + Vector3.up * Mathf.Max(r + 0.05f, 1.8f - r), r, Mask, QueryTriggerInteraction.Ignore);

        static string Blocker(Vector3 p, float r)
        {
            Collider[] hits = Physics.OverlapCapsule(p + Vector3.up * (r + 0.05f), p + Vector3.up * Mathf.Max(r + 0.05f, 1.8f - r), r, Mask, QueryTriggerInteraction.Ignore);
            return string.Join(", ", hits.Select(h => h.transform.parent != null ? h.transform.parent.name + "/" + h.name : h.name));
        }

        static Vector3? Stand(Door door, float side)
        {
            // In front of the doorway, or a little to one side of it (the fire escape's handrail ends in front of the fire exit).
            foreach (float d in new[] { 1.0f, 1.3f, 0.8f, 0.65f, 1.6f })
            foreach (float along in new[] { 0f, -0.35f, 0.35f })
            {
                Vector3 p = door.DoorwayCenter + door.transform.forward * (side * d) + door.transform.right * along;
                p.y = door.transform.position.y;
                if (Body(p, 0.32f)) continue;
                if (!NavMesh.SamplePosition(p, out NavMeshHit hit, 0.3f, NavMesh.AllAreas)) continue;
                return hit.position;
            }

            return null;
        }

        static string Why(Door door, float side)
        {
            var notes = new List<string>();
            foreach (float d in new[] { 1.0f, 0.65f })
            {
                Vector3 p = door.DoorwayCenter + door.transform.forward * (side * d);
                p.y = door.transform.position.y;
                bool nav = NavMesh.SamplePosition(p, out NavMeshHit hit, 0.3f, NavMesh.AllAreas);
                notes.Add($"{p}: {(Body(p, 0.32f) ? "blocked by " + Blocker(p, 0.32f) : "free")}, {(nav ? "on" : "off")} the NavMesh");
            }

            return string.Join("; ", notes);
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}