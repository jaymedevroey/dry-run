using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6.11 (#79): the same code gives the same play. The suite used to be green or red depending on the rebuild of the
    // level: the bake was the same every time, but the guard's lap moved by frames with the order in which the engine
    // updated the doors and the guard, which followed the scene's random file ids. These tests fail when play depends on
    // that order again, when the NavMesh in play is not the one the builder fingerprinted, or when a rebuild of the same
    // code gives another NavMesh or another round.
    public class DeterminismTests
    {
        const string RecordPath = "Builds/determinism.txt";
        const float SameFrame = 0.005f;   // half a frame at the tests' 50 fps

        UnityAction<Scene, LoadSceneMode> staging;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            if (staging != null) SceneManager.sceneLoaded -= staging;
            staging = null;
            Time.captureFramerate = 0;
        }

        [UnityTest]
        public IEnumerator The_NavMesh_In_Play_Is_The_One_The_Builder_Fingerprinted()
        {
            yield return LoadNight(null);
            NavMeshHolder holder = UnityEngine.Object.FindObjectsByType<NavMeshHolder>(FindObjectsInactive.Include).Single();
            Assert.IsFalse(string.IsNullOrEmpty(holder.fingerprint), "The builder stamped no NavMesh fingerprint: rebuild the level");
            string inPlay = NavMeshHolder.Fingerprint(NavMesh.CalculateTriangulation());
            Debug.Log($"[DryRun] Determinism: navmesh in play {inPlay}");
            Assert.AreEqual(holder.fingerprint, inPlay, "The NavMesh in play is not the one the builder baked");
        }

        // A night with nobody in the building, loaded twice: the guard leaves every rota point at the same frame.
        [UnityTest, Timeout(600000)]
        public IEnumerator The_Guards_Round_Is_The_Same_To_The_Frame_In_Two_Loads()
        {
            List<(int point, float arrived, float left)> first = null, second = null;
            yield return Round(null, r => first = r);
            yield return Round(null, r => second = r);
            Report("two loads", first);
            AssertSame(first, second, "a second load of the same scene");
        }

        // The defect itself: the order in which the engine wakes the doors and the guard (in a build, the scene's file
        // ids) must not move his round. One load wakes the guard before every door, the other every door before him.
        [UnityTest, Timeout(600000)]
        public IEnumerator The_Guards_Round_Does_Not_Depend_On_The_Order_The_Doors_And_The_Guard_Wake_In()
        {
            List<(int point, float arrived, float left)> guardFirst = null, doorsFirst = null;
            yield return Round(() => Rewake(true), r => guardFirst = r);
            yield return Round(() => Rewake(false), r => doorsFirst = r);
            Report("guard woken first", guardFirst);
            Report("doors woken first", doorsFirst);
            AssertSame(guardFirst, doorsFirst, "the doors woken before the guard instead of after him");
        }

        // Across rebuilds: the record of the last run in this folder. When the code is the same as then, the NavMesh and
        // the round must be too, however often the level was rebuilt in between. A first run, or a run after a code
        // change, only records.
        [UnityTest, Timeout(600000)]
        public IEnumerator Rebuilds_Of_The_Same_Code_Give_The_Same_NavMesh_And_The_Same_Round()
        {
            List<(int point, float arrived, float left)> round = null;
            yield return Round(null, r => round = r);
            NavMeshHolder holder = UnityEngine.Object.FindObjectsByType<NavMeshHolder>(FindObjectsInactive.Include).Single();
            Assert.IsFalse(string.IsNullOrEmpty(holder.builtFrom), "The builder stamped no code hash: rebuild the level");
            string code = NavMeshHolder.CodeHash();
            string times = string.Join(" ", round.Select(r => $"{r.point}:{F(r.arrived)}-{F(r.left)}"));
            string[] previous = File.Exists(RecordPath) ? File.ReadAllLines(RecordPath) : new string[0];
            string Field(string key) => previous.Where(l => l.StartsWith(key + " ")).Select(l => l.Substring(key.Length + 1)).FirstOrDefault();
            Report("this build", round);
            if (Field("code") == code)
            {
                Debug.Log($"[DryRun] Determinism: same code as the last run here ({code}, level built from {holder.builtFrom}), NavMesh and round compared");
                Assert.AreEqual(Field("navmesh"), holder.fingerprint, "A rebuild of the same code baked another NavMesh");
                Assert.AreEqual(Field("round"), times, "A rebuild of the same code gave the guard another round");
                yield break;
            }

            Directory.CreateDirectory(Path.GetDirectoryName(RecordPath));
            File.WriteAllLines(RecordPath, new[] { "code " + code, "navmesh " + holder.fingerprint, "round " + times });
            Debug.Log($"[DryRun] Determinism: code {code} (level built from {holder.builtFrom}) not run here before ({Field("code") ?? "no record"}): NavMesh and round recorded");
        }

        // ---- Shared -------------------------------------------------------------------------------------------------

        IEnumerator LoadNight(Action stage)
        {
            if (staging != null) SceneManager.sceneLoaded -= staging;
            staging = null;
            if (stage != null)
            {
                staging = (scene, mode) =>
                {
                    if (scene.name == Session.Level) stage();
                };
                SceneManager.sceneLoaded += staging;
            }

            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene(Session.Level);
            yield return null;
            if (staging != null) SceneManager.sceneLoaded -= staging;
            staging = null;
            yield return null;
        }

        // Every rota point he comes within 0.35 m of, with the first and the last time he was there, from the load, for
        // two laps from his first departure from rota point 0 (a point he only passes on his way counts too). The player
        // stands in the street, idle; cameras and panel as built.
        IEnumerator Round(Action stage, Action<List<(int, float, float)>> done)
        {
            yield return LoadNight(stage);
            var bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            // Batch 06: the front door is glazed, and the street spawn (5, -3) is in his view through it from the shop floor
            // (measured: he made a player standing there out at t = 44.8 s and chased). The round is measured with the
            // player in the alley, behind solid walls, so "nobody in the building" is also "nobody in sight".
            bot.Player.Teleport(new Vector3(2f, 0.02f, 17f), 0f);
            Guard guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            Vector3[] route = guard.route;
            var stops = new List<(int, float, float)>();
            int at = -1;
            float arrived = 0f, last = 0f;
            while (stops.Count(s => s.Item1 == 0) < 3)
            {
                Assert.Less(Time.timeSinceLevelLoad, 300f, $"The guard stopped at only {stops.Count} rota points in 300 s");
                Assert.AreEqual(Guard.State.Patrol, guard.Current, "Nobody is in the building: he only patrols");
                Vector3 p = guard.transform.position;
                int near = -1;
                for (int i = 0; i < route.Length; i++)
                    if (Flat(p, route[i]) < 0.35f) near = i;
                float now = Time.timeSinceLevelLoad;
                if (near >= 0)
                {
                    if (near != at)
                    {
                        if (at >= 0) stops.Add((at, arrived, last));
                        at = near;
                        arrived = now;
                    }

                    last = now;
                }
                else if (at >= 0)
                {
                    stops.Add((at, arrived, last));
                    at = -1;
                }

                yield return null;
            }

            Assert.AreEqual(0f, HeistState.Instance.Awareness, "Nobody saw the player in the street");
            bot.Input.frame = default;
            int first = stops.FindIndex(s => s.Item1 == 0);
            done(stops.Skip(first).Take(stops.Count - first - 1).ToList());
        }

        // Switches every door and the guard off and on again, the guard first or last: the engine updates scripts of the
        // same execution order in the order they were switched on.
        static void Rewake(bool guardFirst)
        {
            var doors = UnityEngine.Object.FindObjectsByType<Door>(FindObjectsInactive.Exclude)
                .OrderBy(d => PathOf(d.transform), StringComparer.Ordinal).ToList();
            var guards = UnityEngine.Object.FindObjectsByType<Guard>(FindObjectsInactive.Exclude).ToList();
            var order = new List<Behaviour>();
            if (guardFirst) order.AddRange(guards);
            order.AddRange(doors);
            if (!guardFirst) order.AddRange(guards);
            foreach (Behaviour b in order.Where(b => b.enabled)) b.enabled = false;
            foreach (Behaviour b in order) b.enabled = true;
        }

        static string PathOf(Transform t) => t.parent == null ? t.name : PathOf(t.parent) + "/" + t.name;

        static void AssertSame(List<(int point, float arrived, float left)> a, List<(int point, float arrived, float left)> b, string what)
        {
            Assert.AreEqual(a.Count, b.Count, "Rota stops counted");
            for (int i = 0; i < a.Count; i++)
            {
                Assert.AreEqual(a[i].point, b[i].point, $"Stop {i}: another rota point with {what}");
                Assert.AreEqual(a[i].arrived, b[i].arrived, SameFrame, $"Stop {i} (rota point {a[i].point}): he arrived at another frame with {what}");
                Assert.AreEqual(a[i].left, b[i].left, SameFrame, $"Stop {i} (rota point {a[i].point}): he left at another frame with {what}");
            }
        }

        static void Report(string what, List<(int point, float arrived, float left)> round)
        {
            int n = round.FindIndex(1, r => r.point == round[0].point);
            float lap = round[n].left - round[0].left;
            float dwell = round.Where(r => r.left - r.arrived > 1f).Average(r => r.left - r.arrived);
            Debug.Log($"[DryRun] Determinism: {what}: lap {F(lap)} s, dwell {F(dwell)} s, left rota point {round[0].point} at {F(round[0].left)} and {F(round[n].left)} s");
        }

        static string F(float v) => v.ToString("0.00", CultureInfo.InvariantCulture);

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}