using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Level;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6 L1 look: the street's vehicles read as vehicles (lit, the right way up at every level of detail); the lighting
    // follow-up: the day sky is the reference world's, the showroom takes the day sky through its panes.
    public class L1LookTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        const int IsolatedLayer = 30;
        static int teardowns;
        L1ArtLighting art;

        IEnumerator Load(LevelPhase phase)
        {
            Time.captureFramerate = 50;
            L1ArtLighting.Override = L1ArtLighting.Mode.FollowPhase;
            Session.Begin(phase);
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene("L1");
#endif
            yield return null;
            L1Quiet.Mission();
            art = Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            Assert.IsNotNull(art, "No L1_Art in the L1 scene: run Dry Run > Rebuild L1");
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 look " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        List<LODGroup> Vehicles() =>
            art.GetComponentsInChildren<LODGroup>(true).Where(g => g.name.StartsWith("SM_L1_Vehicles_")).ToList();

        static Bounds Bounds(IEnumerable<Renderer> renderers)
        {
            Bounds b = default;
            bool first = true;
            foreach (Renderer r in renderers.Where(r => r != null))
            {
                if (first) b = r.bounds; else b.Encapsulate(r.bounds);
                first = false;
            }
            return b;
        }

        // Every level of detail lies along the street on its wheels: longer than tall, under 2.8 m, its foot at the road.
        [UnityTest]
        public IEnumerator Vehicle_Lods_Stand_The_Right_Way_Up()
        {
            yield return Load(LevelPhase.Day);
            List<LODGroup> groups = Vehicles();
            Assert.GreaterOrEqual(groups.Count, 3, "the street's parked cars have LODGroups");
            var wrong = new List<string>();
            foreach (LODGroup g in groups)
            {
                LOD[] lods = g.GetLODs();
                for (int i = 0; i < lods.Length; i++)
                {
                    Bounds b = Bounds(lods[i].renderers);
                    float length = Mathf.Max(b.size.x, b.size.z);
                    if (b.size.y > 2.8f || length < 1.5f * b.size.y || b.min.y > g.transform.position.y + 0.3f)
                        wrong.Add($"{g.name} LOD{i}: {b.size} from {b.min.y:0.00} m up, a vehicle lies along the street");
                }
            }
            Assert.IsEmpty(wrong, string.Join("\n", wrong));
        }

        // By day every vehicle, seen alone from 4 m (LOD1) and 12 m (LOD2) at its side, is lit: its pixels reach at least
        // a quarter of its body paint's own brightness (a dark grey or near-black paint is dark, not unlit: the cars
        // measured 0.35 to 0.5 of their paint once the pose was right, the boxes of the LOD bug read as near black), and it
        // reads wider than tall.
        [UnityTest]
        public IEnumerator Vehicles_Are_Lit_By_Day_At_Every_Lod()
        {
            yield return Load(LevelPhase.Day);
            for (int i = 0; i < 10; i++) yield return null;
            var rt = new RenderTexture(320, 180, 24, RenderTextureFormat.ARGB32);
            var cam = new GameObject("Vehicle check camera").AddComponent<Camera>();
            cam.fieldOfView = 60f;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 100f;
            cam.cullingMask = 1 << IsolatedLayer;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = Color.black;
            cam.targetTexture = rt;
            cam.enabled = false;
            var failures = new List<string>();
            var report = new List<string>();
            foreach (LODGroup g in Vehicles())
            {
                Bounds b = Bounds(g.GetComponentsInChildren<Renderer>(false).Where(r => r.enabled));
                Material paint = g.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials)
                    .FirstOrDefault(m => m != null && m.name.Contains("Paint_Car"));
                Assert.IsNotNull(paint, $"{g.name} has a body paint");
                Color pc = paint.GetColor("_BaseColor");
                double paintLuma = (pc.r * 54 + pc.g * 183 + pc.b * 19) / 256.0 * 255.0;
                var layers = new Dictionary<GameObject, int>();
                foreach (Transform t in g.GetComponentsInChildren<Transform>(true)) { layers[t.gameObject] = t.gameObject.layer; t.gameObject.layer = IsolatedLayer; }
                Vector3 centre = g.transform.position + Vector3.up * 0.8f;
                foreach (float distance in new[] { 4f, 12f })
                {
                    cam.transform.position = centre + g.transform.right * distance + Vector3.up * 0.3f;
                    cam.transform.LookAt(centre);
                    yield return null;
                    cam.Render();
                    RenderTexture.active = rt;
                    var image = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
                    image.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
                    image.Apply();
                    RenderTexture.active = null;
                    Color32[] px = image.GetPixels32();
                    Object.Destroy(image);
                    int covered = 0, minX = int.MaxValue, maxX = -1, minY = int.MaxValue, maxY = -1;
                    double luma = 0;
                    for (int y = 0; y < rt.height; y++)
                        for (int x = 0; x < rt.width; x++)
                        {
                            Color32 c = px[y * rt.width + x];
                            int l = (c.r * 54 + c.g * 183 + c.b * 19) >> 8;
                            if (c.r == 0 && c.g == 0 && c.b == 0) continue;
                            covered++;
                            luma += l;
                            minX = Mathf.Min(minX, x); maxX = Mathf.Max(maxX, x); minY = Mathf.Min(minY, y); maxY = Mathf.Max(maxY, y);
                        }
                    double mean = covered > 0 ? luma / covered : 0;
                    float aspect = covered > 0 ? (maxX - minX + 1f) / (maxY - minY + 1f) : 0f;
                    report.Add($"{g.name} at {distance} m: {covered} px, mean luma {mean:0.0} against paint {paintLuma:0}, aspect {aspect:0.00}");
                    if (covered < 200) failures.Add($"{g.name} at {distance} m: not in view ({covered} px)");
                    else if (mean < 0.25 * paintLuma) failures.Add($"{g.name} at {distance} m: unlit, mean luma {mean:0.0} against paint {paintLuma:0}");
                    else if (aspect < 1.6f) failures.Add($"{g.name} at {distance} m: {aspect:0.00} wide to 1 tall, not a car's side");
                }
                foreach (KeyValuePair<GameObject, int> kv in layers) kv.Key.layer = kv.Value;
            }
            Object.Destroy(cam.gameObject);
            Object.Destroy(rt);
            Debug.Log("[DryRun] vehicles lit by day:\n" + string.Join("\n", report));
            Assert.IsEmpty(failures, string.Join("\n", failures) + "\n" + string.Join("\n", report));
        }

        // The day's sky light is the Blender review world's (zenith, horizon, ground at strength 1.3): with the old, dimmer
        // equator the street by day read as dusk next to the reference.
        [UnityTest]
        public IEnumerator Day_Sky_Light_Is_The_Reference_World()
        {
            yield return Load(LevelPhase.Day);
            float gain = Mathf.Pow(1.3f, 1f / 2.2f);
            void Same(string what, Color actual, string hex)
            {
                ColorUtility.TryParseHtmlString(hex, out Color c);
                Color want = c * gain;
                Assert.That(Mathf.Abs(actual.r - want.r) + Mathf.Abs(actual.g - want.g) + Mathf.Abs(actual.b - want.b), Is.LessThan(0.01f), $"{what}: {actual} against {want}");
            }
            Same("sky", RenderSettings.ambientSkyColor, "#7A8089");
            Same("equator", RenderSettings.ambientEquatorColor, "#B9B7B2");
            Same("ground", RenderSettings.ambientGroundColor, "#45464A");
        }

        // The showroom's panes let the day sky in: a baked rectangle light just inside each pane facing into the room, on
        // the Interior layer only (it cannot reach the pavement), on by day and off at night (the Night scenario has none).
        [UnityTest]
        public IEnumerator Showroom_Takes_The_Day_Sky_Through_Its_Panes()
        {
            yield return Load(LevelPhase.Day);
            Light[] sky = art.windowSky.Where(l => l != null).ToArray();
            Assert.GreaterOrEqual(sky.Length, 2, "the shop window and the canal window at least");
            Bounds room = Object.FindObjectsByType<RoomVolume>(FindObjectsInactive.Include).Where(v => v.roomName == "Showroom")
                .Select(v => v.bounds).OrderByDescending(b => b.size.x * b.size.z).First();
            foreach (Light l in sky)
            {
                Assert.AreEqual(LightType.Rectangle, l.type, l.name);
                Assert.AreEqual(1u << 1, (uint)l.renderingLayerMask, $"{l.name}: Interior layer only");
                Assert.IsTrue(l.enabled, $"{l.name} on by day");
                Vector3 toRoom = room.center - l.transform.position;
                toRoom.y = 0f;
                Assert.Greater(Vector3.Dot(l.transform.forward, toRoom.normalized), 0.3f, $"{l.name} faces into the showroom");
                Assert.Greater(l.areaSize.x * l.areaSize.y, 0.3f, $"{l.name} has its pane's size");
            }
            art.Apply(false);
            Assert.IsTrue(sky.All(l => !l.enabled), "the window sky is off at night");
            art.Apply(true);
            Assert.IsTrue(sky.All(l => l.enabled), "and on again by day");
        }
    }
}
