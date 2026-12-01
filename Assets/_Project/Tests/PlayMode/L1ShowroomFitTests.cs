using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6-L1 walk of 01-12 (docs/LEVEL_L1.md 4.3): the showroom is fitted by one shopfitter. Every case and counter has a
    // length of whole modules (1.1 m) or half modules, one counter height, the wall units one depth and one front line,
    // the tall cases and the wall cabinet one top line, and the wall cabinet the width of the counter under it; the
    // consultation desk stands in the wall run, and a 1.2 m body walks from each street door into the room unhindered.
    // Measured on the built scene: the grey-box fit-out boxes (the collision the JSON gives) and the placed art.
    public class L1ShowroomFitTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        const string FurniturePath = "Level/Jeweller/Ground/Furniture/";
        const float Module = 1.1f, CounterHeight = 0.95f, TopLine = 2.1f, WallDepth = 0.6f, Tol = 0.006f;
        static readonly string[] Counters = { "Display Island", "Sales Counter", "Wall Case" };
        static readonly string[] Talls = { "Tower Case", "Watch Case" };
        static readonly string[] WallRun = { "Consultation Desk", "Tower Case", "Wall Case", "Watch Case" };
        static int teardowns;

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
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 showroom fit " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        static Bounds Box(string name)
        {
            GameObject go = GameObject.Find(FurniturePath + name);
            Assert.IsNotNull(go, $"No fit-out box {name}: rebuild L1");
            Collider c = go.GetComponent<Collider>();
            Assert.IsNotNull(c, $"{name} has no collision");
            return c.bounds;
        }

        static bool Whole(float length, float unit) => Mathf.Abs(length / unit - Mathf.Round(length / unit)) * unit < Tol;

        [UnityTest]
        public IEnumerator Cases_Share_Module_Widths_Counter_Height_Depth_And_Top_Line()
        {
            yield return Load();
            foreach (string name in Counters.Concat(Talls).Concat(new[] { "Consultation Desk" }))
            {
                Bounds b = Box(name);
                float length = name == "Sales Counter" ? b.size.z : b.size.x;     // along its run (the sales counter runs north)
                Assert.IsTrue(Whole(length, Module * 0.5f), $"{name}: {length:0.000} m long, not whole half modules of {Module} m");
            }

            foreach (string name in Counters)
                Assert.AreEqual(CounterHeight, Box(name).max.y, Tol, $"{name}: counter height");
            foreach (string name in Talls)
                Assert.AreEqual(TopLine, Box(name).max.y, Tol, $"{name}: the tall cases' top line");

            // The north wall run: one depth, one front line, end to end without a gap.
            List<Bounds> run = WallRun.Select(Box).OrderBy(b => b.min.x).ToList();
            float front = run[0].min.z;
            for (int i = 0; i < run.Count; i++)
            {
                Assert.AreEqual(WallDepth, run[i].size.z, Tol, $"{WallRun[i]}: wall unit depth");
                Assert.AreEqual(front, run[i].min.z, Tol, "The wall run's units share one front line");
                if (i > 0) Assert.AreEqual(run[i - 1].max.x, run[i].min.x, Tol, "The wall run has no gap between its units");
            }
        }

        [UnityTest]
        public IEnumerator Wall_Cabinet_Lines_Up_With_The_Counter_Under_It()
        {
            yield return Load();
            var art = Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            Assert.IsNotNull(art, "No L1_Art: rebuild L1");
            Transform showroom = art.transform.Find("showroom");
            Assert.IsNotNull(showroom, "No showroom zone under L1_Art");

            Bounds Art(string model, string id)
            {
                Transform t = showroom.Cast<Transform>().FirstOrDefault(c => c.name.StartsWith(model + "|" + id + "|"));
                Assert.IsNotNull(t, $"No {model} for {id} in the showroom art");
                Renderer[] rs = t.GetComponentsInChildren<Renderer>();
                Bounds b = rs[0].bounds;
                foreach (Renderer r in rs) b.Encapsulate(r.bounds);
                return b;
            }

            Bounds counter = Box("Wall Case");
            Bounds upper = Art("SM_L1_Showroom_Case_WallUpper", "Wall Case");
            Assert.AreEqual(counter.min.x, upper.min.x, 0.01f, "The wall cabinet starts where the wall case starts");
            Assert.AreEqual(counter.max.x, upper.max.x, 0.01f, "The wall cabinet ends where the wall case ends");
            Assert.AreEqual(TopLine, upper.max.y, 0.01f, "The wall cabinet ends on the top line");
            foreach (string id in Talls)
                Assert.AreEqual(TopLine, Art("SM_L1_Showroom_Case_Tall", id).max.y, 0.01f, $"{id}: the art ends on the top line");
            Assert.AreEqual(CounterHeight, Art("SM_L1_Showroom_Case_Wall", "Wall Case").max.y, 0.01f, "Wall case art at counter height");
            Assert.AreEqual(CounterHeight, Art("SM_L1_Showroom_Case_Island", "Display Island").max.y, 0.01f, "Island art at counter height");
            Assert.AreEqual(CounterHeight, Art("SM_L1_Showroom_Counter_Sales", "Sales Counter").max.y, 0.01f, "Sales counter art at counter height");
            Assert.IsFalse(showroom.Cast<Transform>().Any(c => c.name.StartsWith("SM_Table_Consultation_A|")), "No loose consultation table on the floor");
        }

        [UnityTest]
        public IEnumerator A_1_2_m_Body_Walks_From_Each_Street_Door_Into_The_Room()
        {
            yield return Load();
            const float width = 1.2f;
            int mask = ~(1 << PlayerFactory.PlayerLayer);
            // From 1 m inside each doorway to the middle of the island loop's west leg (LEVEL_L1 4.3): the walking line
            // into the room, past the window display's back on one side and the desk and the canal display on the other.
            foreach (var (door, to) in new[] { ("Front Door", new Vector3(1.5f, 0f, 2.9f)), ("Canal Door", new Vector3(1.5f, 0f, 2.9f)) })
            {
                Door d = GameObject.Find("Level/Doors/" + door)?.GetComponent<Door>();
                Assert.IsNotNull(d, $"No {door}");
                Vector3 c = d.DoorwayCenter;
                c.y = 0f;
                Vector3 inward = d.transform.forward;
                inward.y = 0f;
                inward.Normalize();
                if (RoomVolume.At(c + inward * 1f + Vector3.up * 0.1f)?.roomName != "Showroom") inward = -inward;
                Vector3 from = c + inward * 1f;
                Assert.AreEqual("Showroom", RoomVolume.At(from + Vector3.up * 0.1f)?.roomName, $"{door}: 1 m inside is not the showroom");
                float r = width * 0.5f - 0.01f;
                int n = Mathf.CeilToInt(Vector3.Distance(from, to) / 0.05f);
                for (int k = 0; k <= n; k++)
                {
                    Vector3 p = Vector3.Lerp(from, to, (float)k / n);
                    Collider[] hits = Physics.OverlapCapsule(p + Vector3.up * (r + 0.05f), p + Vector3.up * 1.8f, r, mask, QueryTriggerInteraction.Ignore);
                    Assert.IsEmpty(hits, $"{door}: narrower than {width} m at ({p.x:0.00}, {p.z:0.00}): " +
                                         string.Join(", ", hits.Select(h => (h.transform.parent != null ? h.transform.parent.name + "/" : "") + h.name)));
                }
            }

            // Control: a box in the walking line is found.
            GameObject block = GameObject.CreatePrimitive(PrimitiveType.Cube);
            block.transform.position = new Vector3(1.2f, 0.5f, 2.0f);
            Physics.SyncTransforms();
            bool seen = Physics.OverlapCapsule(new Vector3(1.2f, 0.64f, 2.0f), new Vector3(1.2f, 1.8f, 2.0f), 0.59f, mask, QueryTriggerInteraction.Ignore).Length > 0;
            Object.Destroy(block);
            Assert.IsTrue(seen, "The sweep does not see a box in the walking line");
        }
    }
}
