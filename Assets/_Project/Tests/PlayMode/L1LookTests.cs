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
    // M6 L1 look: the street's vehicles read as vehicles (lit, the right way up at every level of detail); the lighting
    // follow-up: the day sky is the reference world's, the showroom takes the day sky through its panes, the canal mirrors
    // its surroundings through a planar reflection that renders only while the canal is in view, and its water moves.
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

        static readonly Vector3 QuayEye = new Vector3(-10.2f, 1.65f, -15f);

        Camera PlacePlayer(Vector3 eye, float yaw, float pitch)
        {
            FirstPersonController player = Object.FindAnyObjectByType<FirstPersonController>();
            Assert.IsNotNull(player);
            player.enabled = false;
            var cc = player.GetComponent<CharacterController>();
            if (cc != null) cc.enabled = false;
            Transform pivot = player.cameraPivot;
            player.transform.SetPositionAndRotation(eye - (pivot.position - player.transform.position), Quaternion.Euler(0f, yaw, 0f));
            pivot.localRotation = Quaternion.Euler(pitch, 0f, 0f);
            return pivot.GetComponent<Camera>();
        }

        // From the quay the canal mirrors the viaduct and the warehouses: the reflection camera renders a picture with
        // structure in it (not one flat sky colour) at a reduced resolution; with the canal out of the frustum, or in it
        // but behind walls, it does not render at all.
        [UnityTest]
        public IEnumerator Canal_Mirrors_Its_Surroundings_Only_While_In_View()
        {
            yield return Load(LevelPhase.Day);
            L1PlanarReflection planar = art.GetComponent<L1PlanarReflection>();
            Assert.IsNotNull(planar, "L1_Art carries the canal's planar reflection");
            Camera view = PlacePlayer(QuayEye, 97f, 2f);
            for (int i = 0; i < 5; i++) yield return null;
            Assert.IsTrue(planar.Rendering, "the canal is in view from the quay");
            Assert.IsNotNull(planar.ReflectionCamera);
            Assert.IsTrue(planar.ReflectionCamera.enabled);
            Assert.AreEqual(0, planar.ReflectionCamera.cullingMask & (1 << 4 | 1 << PlayerFactory.PlayerLayer), "no water or player in the reflection");
            RenderTexture rt = planar.Target;
            Assert.LessOrEqual(rt.width, view.pixelWidth * 0.5f + 1, "reduced resolution");
            RenderTexture.active = rt;
            var image = new Texture2D(rt.width, rt.height, TextureFormat.RGBAHalf, false, true);
            image.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            image.Apply();
            RenderTexture.active = null;
            Color[] px = image.GetPixels();
            Object.Destroy(image);
            // the picture covers the water's part of the screen: the viaduct, the quay and the warehouses mirrored
            Assert.Less(planar.ScreenRect.width * planar.ScreenRect.height, 0.9f, $"cut down to the water's rectangle {planar.ScreenRect}");
            var lum = new List<float>();
            for (int y = 0; y < rt.height; y++)
                for (int x = 0; x < rt.width; x++)
                {
                    Color c = px[y * rt.width + x];
                    lum.Add(0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b);
                }
            float mean = lum.Average(), sd = Mathf.Sqrt(lum.Select(l => (l - mean) * (l - mean)).Average());
            Debug.Log($"[DryRun] planar reflection {rt.width}x{rt.height}: mean {mean:0.000}, sd {sd:0.000}");
            Assert.Greater(sd, 0.2f * mean, $"the reflection has structure (mean {mean:0.000}, sd {sd:0.000})");

            // in the showroom looking up at its ceiling: no canal surface in the frustum
            view = PlacePlayer(new Vector3(0.05f, 1.65f, 1.15f), 66f, -60f);
            for (int i = 0; i < 3; i++) yield return null;
            Assert.IsFalse(planar.Rendering, $"the canal out of view: no reflection render (main {Camera.main?.name} at {Camera.main?.transform.position} " +
                $"yaw {Camera.main?.transform.eulerAngles.y:0}, player camera {view.name} at {view.transform.position}, {view.pixelWidth}x{view.pixelHeight} fov {view.fieldOfView:0}; sees {planar.Seen?.name} {planar.Seen?.bounds})");
            Assert.IsFalse(planar.ReflectionCamera.enabled);

            // in the cellar looking north: the canal lies in the frustum, behind the cellar's walls and the ground
            view = PlacePlayer(new Vector3(3.7f, -0.95f, 0.75f), 12.5f, 4.5f);
            for (int i = 0; i < 3; i++) yield return null;
            Assert.IsFalse(planar.Rendering, $"the canal behind walls: no reflection render ({planar.sightLines} lines of sight)");
        }

        // M6 L1 render pass: the canal looks the same one kerb up. Jayme saw it mirrored from the road and a flat grey sheet
        // from the pavement: the reflection's lines of sight were cut by the railing's box wall from one height and not
        // the other, and it switched off (L1RenderMeasureTests.Kerb_Sweep, by day the water's mean luma 52 on the road and
        // 13 on the pavement). The eye crosses the kerb in 5 cm steps along two lines, looking at the water and along it:
        // the reflection renders at every step, and the water's mean luma (its pixels by object id) moves by at most 4 of
        // 255 a step and 6 from the last road step to the first pavement step.
        [UnityTest]
        public IEnumerator Canal_Water_Is_Continuous_Across_The_Kerb()
        {
            yield return Load(LevelPhase.Day);
            L1PlanarReflection planar = art.GetComponent<L1PlanarReflection>();
            Assert.IsNotNull(planar);
            Camera view = PlacePlayer(QuayEye, 270f, 15f);
            const int w = 960, h = 540;
            var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32);
            view.targetTexture = rt;
            var water = new HashSet<Renderer>(planar.water.Where(r => r != null));
            var ids = new ObjectIdBuffer(w, h);
            var report = new List<string>();
            var failures = new List<string>();
            try
            {
                foreach (var (z, yaw, pitch) in new[] { (-6f, 270f, 15f), (16f, 350f, 10f) })
                {
                    double previous = -1, lastRoad = -1;
                    for (int i = 0; i <= 12; i++)
                    {
                        float x = -9.1f - 0.05f * i;      // the kerb is at x -9.4: road at y -0.12, walkway at 0
                        float ground = x > -9.4f + 1e-3f ? -0.12f : 0f;
                        view = PlacePlayer(new Vector3(x, ground + 1.65f, z), yaw, pitch);
                        for (int f = 0; f < (i == 0 ? 30 : 6); f++) yield return null;
                        Color32[] px = Pixels(rt);
                        int[] id = ids.Render(view, false);
                        double sum = 0;
                        int n = 0;
                        for (int p = 0; p < px.Length; p++)
                        {
                            if (id[p] == 0 || !water.Contains(ids.owners[id[p]])) continue;
                            sum += px[p].r * 54 + px[p].g * 183 + px[p].b * 19 >> 8;
                            n++;
                        }
                        double luma = n > 0 ? sum / n : -1;
                        report.Add($"z {z} x {x:0.00} eye {ground + 1.65f:0.00}: water {n} px, mean luma {luma:0.0}, reflection {(planar.Rendering ? "on" : "off")}");
                        if (!planar.Rendering) failures.Add($"z {z} x {x:0.00}: the reflection is off with the canal in view");
                        if (n < 2000) failures.Add($"z {z} x {x:0.00}: only {n} water pixels in view");
                        if (previous >= 0 && System.Math.Abs(luma - previous) > 4) failures.Add($"z {z} x {x:0.00}: the water's luma jumps {previous:0.0} -> {luma:0.0}");
                        if (ground < 0f) lastRoad = luma;
                        else if (lastRoad >= 0)
                        {
                            if (System.Math.Abs(luma - lastRoad) > 6) failures.Add($"z {z}: road {lastRoad:0.0} against pavement {luma:0.0} across the kerb");
                            lastRoad = -1;
                        }
                        previous = luma;
                    }
                }
            }
            finally
            {
                ids.Dispose();
                view.targetTexture = null;
                Object.Destroy(rt);
            }
            Debug.Log("[DryRun] canal across the kerb:\n" + string.Join("\n", report));
            Assert.IsEmpty(failures, string.Join("\n", failures) + "\n" + string.Join("\n", report));
        }

        // The canal is calm but not still: over one second the water's pixels change (the ripple scrolls and the
        // reflection wavers with it) far more than the quay wall's, which change only by the anti-aliasing's jitter.
        [UnityTest]
        public IEnumerator Canal_Water_Moves()
        {
            yield return Load(LevelPhase.Day);
            Camera view = PlacePlayer(QuayEye, 97f, 2f);
            var rt = new RenderTexture(960, 540, 24, RenderTextureFormat.ARGB32);
            view.targetTexture = rt;
            for (int i = 0; i < 40; i++) yield return null;
            Color32[] a = Pixels(rt);
            for (int i = 0; i < 50; i++) yield return null;
            Color32[] b = Pixels(rt);
            view.targetTexture = null;
            Object.Destroy(rt);
            // water: right of the railing, below the bridge (rows from the bottom); wall: the warehouse front above it
            double water = Diff(a, b, 960, 0.58f, 0.92f, 0.06f, 0.36f), wall = Diff(a, b, 960, 0.72f, 0.95f, 0.55f, 0.75f);
            Debug.Log($"[DryRun] canal motion over 1 s: water {water:0.00}, wall {wall:0.00} (mean luma change)");
            Assert.Greater(water, 0.8, $"the water moves (water {water:0.00}, wall {wall:0.00})");
            Assert.Greater(water, 2.5 * wall, $"more than the jitter (water {water:0.00}, wall {wall:0.00})");
        }

        static Color32[] Pixels(RenderTexture rt)
        {
            RenderTexture.active = rt;
            var image = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            image.Apply();
            RenderTexture.active = null;
            Color32[] px = image.GetPixels32();
            Object.Destroy(image);
            return px;
        }

        static double Diff(Color32[] a, Color32[] b, int width, float x0, float x1, float y0, float y1)
        {
            int height = a.Length / width;
            double sum = 0;
            int n = 0;
            for (int y = (int)(y0 * height); y < (int)(y1 * height); y++)
                for (int x = (int)(x0 * width); x < (int)(x1 * width); x++)
                {
                    Color32 p = a[y * width + x], q = b[y * width + x];
                    sum += System.Math.Abs((p.r * 54 + p.g * 183 + p.b * 19 >> 8) - (q.r * 54 + q.g * 183 + q.b * 19 >> 8));
                    n++;
                }
            return n > 0 ? sum / n : 0;
        }
    }
}