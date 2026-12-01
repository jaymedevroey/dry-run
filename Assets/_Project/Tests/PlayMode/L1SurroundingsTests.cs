using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using DryRun.Level;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6 L1 walk, surroundings: from every place a player can stand, nothing of the empty world shows. A 360 degree sweep
    // (eight views 45 degrees apart, the player's 60 degree vertical lens and far clip) from the streets, the quay, the
    // yard, the fire escape, the jeweller's windows on both floors and the roof, by day and by night. Each view is drawn
    // twice: once as the player sees it, once with a magenta clear and no sky, where every magenta pixel is a ray that
    // met no geometry. A magenta pixel below the skyline line (2 degrees above eye level: a 10 m roof 230 m away) is a hole into the void: the
    // world ends there (horizon gap, slab edge, end of the ground). Report: Builds/L1/void_sweep.txt.
    // DRYRUN_SWEEP_TAG=<tag>: the views are kept as contact sheets (the void painted magenta over the player's picture),
    // Builds/l1-ref/show/walk_surround_sweep_<stand>_<day|night>_<tag>.jpg.
    public class L1SurroundingsTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        const string ReportPath = "Builds/L1/void_sweep.txt";
        const string ShowFolder = "Builds/l1-ref/show";
        const int W = 640, H = 360, Views = 8;
        const float Fov = 60f, Eye = 1.65f, SkylineDeg = 2.0f;
        // tolerance per view: a handful of pixels through alpha-cut leaf edges against the far sky is not a hole
        const int AllowedPerView = 12;
        static int teardowns;

        public struct Stand
        {
            public string name;
            public Vector3 foot;
            public Stand(string name, float x, float y, float z) { this.name = name; foot = new Vector3(x, y, z); }
        }

        // Where a player stands: both streets, the quay (both arms and its ends), the pavements, the yard and its fire
        // escape, the jeweller's rooms behind the windows of both floors, and the roof.
        public static readonly Stand[] Stands =
        {
            new Stand("quay_west_roadworks", -10.2f, 0f, 16.4f),
            new Stand("quay_west", -10.3f, 0f, 4.0f),
            new Stand("quay_corner", -10.3f, 0f, -14.4f),
            new Stand("quay_opposite_shop", 2.9f, 0f, -14.6f),
            new Stand("quay_east_end", 13.6f, 0f, -14.4f),
            new Stand("canalside_roadworks", -5.6f, 0f, 16.0f),
            new Stand("cafe_terrace", -2.6f, 0f, 9.5f),
            new Stand("pavement_shop_window", 2.9f, 0f, -1.2f),
            new Stand("cottages_van", 13.9f, 0f, -2.9f),
            new Stand("underpass_barrier", 15.4f, 0f, -6.5f),
            new Stand("yard", 10.5f, 0f, 3.0f),
            new Stand("fire_escape", 12.3f, 3.2f, 4.6f),
            new Stand("showroom_shop_window", 2.9f, 0f, 0.8f),
            new Stand("showroom_canal_window", -0.4f, 0f, 3.0f),
            new Stand("office_window", 1.0f, 3.2f, 2.0f),
            new Stand("workshop_window", 4.5f, 3.2f, 0.8f),
            new Stand("staffroom", 11.0f, 3.2f, 6.4f),
            new Stand("roof", 5.0f, 6.4f, 5.0f),
        };

        public struct Result
        {
            public string stand;
            public bool day;
            public int[] voidPerView;
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 surroundings " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        [UnityTest]
        public IEnumerator No_Void_Below_The_Skyline_From_Any_Stand_By_Day() => Sweep(LevelPhase.Day);

        [UnityTest]
        public IEnumerator No_Void_Below_The_Skyline_From_Any_Stand_By_Night() => Sweep(LevelPhase.Night);

        IEnumerator Sweep(LevelPhase phase)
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
            yield return null;
            L1Quiet.Mission();
            Assert.IsNotNull(UnityEngine.Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include), "No L1_Art in the L1 scene");
            L1Walk walk = UnityEngine.Object.FindAnyObjectByType<L1Walk>();
            float far = walk != null ? walk.farClip : 450f;
            bool day = phase == LevelPhase.Day;
            string tag = Environment.GetEnvironmentVariable("DRYRUN_SWEEP_TAG");

            var results = new List<Result>();
            var probe = new GameObject("VoidProbe").AddComponent<Camera>();
            var look = new GameObject("SweepLook").AddComponent<Camera>();
            foreach (Camera c in new[] { probe, look })
            {
                c.enabled = false;
                c.fieldOfView = Fov;
                c.nearClipPlane = 0.05f;
                c.farClipPlane = far;
                c.aspect = (float)W / H;
            }

            probe.clearFlags = CameraClearFlags.SolidColor;
            probe.backgroundColor = Color.magenta;
            CameraRig.Configure(look);
            CameraRig.SetAntialiasing(look, "smaa");
            look.clearFlags = CameraClearFlags.Skybox;
            var rt = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32);
            var read = new Texture2D(W, H, TextureFormat.RGB24, false);
            // the sine of each pixel's elevation above eye level, for a level camera
            float ty = Mathf.Tan(Fov * 0.5f * Mathf.Deg2Rad), tx = ty * W / H;
            var below = new bool[W * H];
            float limit = Mathf.Sin(SkylineDeg * Mathf.Deg2Rad);
            for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++)
            {
                var d = new Vector3(((x + 0.5f) / W * 2f - 1f) * tx, ((y + 0.5f) / H * 2f - 1f) * ty, 1f).normalized;
                below[y * W + x] = d.y < limit;
            }

            try
            {
                string only = Environment.GetEnvironmentVariable("DRYRUN_SWEEP_ONLY");
                foreach (Stand s in Stands)
                {
                    if (!string.IsNullOrEmpty(only) && s.name != only) continue;
                    var r = new Result { stand = s.name, day = day, voidPerView = new int[Views] };
                    Texture2D sheet = tag != null ? new Texture2D(W * 4, H * 2, TextureFormat.RGB24, false) : null;
                    for (int v = 0; v < Views; v++)
                    {
                        Quaternion rot = Quaternion.Euler(0f, v * 360f / Views, 0f);
                        Vector3 eye = s.foot + Vector3.up * Eye;
                        probe.transform.SetPositionAndRotation(eye, rot);
                        Color32[] mask = Render(probe, rt, read);
                        var hole = new bool[mask.Length];
                        int count = 0;
                        for (int p = 0; p < mask.Length; p++)
                        {
                            Color32 c = mask[p];
                            if (c.r > 200 && c.b > 200 && c.g < 60)
                            {
                                hole[p] = below[p];
                                if (below[p]) count++;
                            }
                        }

                        r.voidPerView[v] = count;
                        if (!string.IsNullOrEmpty(only))
                        {
                            // a single stand: its probe pictures (magenta = no geometry) for finding the hole
                            Directory.CreateDirectory(ShowFolder);
                            var pic = new Texture2D(W, H, TextureFormat.RGB24, false);
                            pic.SetPixels32(mask);
                            pic.Apply();
                            File.WriteAllBytes($"{ShowFolder}/probe_{s.name}_{v * 360 / Views:000}.png", pic.EncodeToPNG());
                            UnityEngine.Object.Destroy(pic);
                        }

                        if (sheet == null) continue;
                        look.transform.SetPositionAndRotation(eye, rot);
                        Color32[] seen = Render(look, rt, read);
                        for (int p = 0; p < seen.Length; p++)
                            if (hole[p]) seen[p] = new Color32(255, 0, 255, 255);
                        sheet.SetPixels32((v % 4) * W, (1 - v / 4) * H, W, H, seen);
                    }

                    results.Add(r);
                    if (sheet != null)
                    {
                        Directory.CreateDirectory(ShowFolder);
                        sheet.Apply();
                        File.WriteAllBytes($"{ShowFolder}/walk_surround_sweep_{s.name}_{(day ? "day" : "night")}_{tag}.jpg", sheet.EncodeToJPG(85));
                        UnityEngine.Object.Destroy(sheet);
                    }

                    yield return null;
                }
            }
            finally
            {
                UnityEngine.Object.Destroy(rt);
                UnityEngine.Object.Destroy(read);
                UnityEngine.Object.Destroy(probe.gameObject);
                UnityEngine.Object.Destroy(look.gameObject);
            }

            Write(results, day);
            var failing = results.Where(r => r.voidPerView.Any(n => n > AllowedPerView)).ToList();
            Assert.IsEmpty(failing.Select(r => $"{r.stand}: {string.Join(" ", r.voidPerView)}"),
                $"void below the skyline ({(day ? "day" : "night")}; pixels per view at yaw 0, 45 .. 315 of {W}x{H}; report {ReportPath})");
        }

        static Color32[] Render(Camera camera, RenderTexture rt, Texture2D read)
        {
            camera.targetTexture = rt;
            camera.Render();
            camera.targetTexture = null;
            RenderTexture before = RenderTexture.active;
            RenderTexture.active = rt;
            read.ReadPixels(new Rect(0, 0, W, H), 0, 0);
            read.Apply();
            RenderTexture.active = before;
            return read.GetPixels32();
        }

        static void Write(List<Result> results, bool day)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(ReportPath));
            var lines = new List<string>();
            if (File.Exists(ReportPath))
                lines.AddRange(File.ReadAllLines(ReportPath).Where(l => !l.Contains(day ? ";day;" : ";night;") && !l.StartsWith("#", StringComparison.Ordinal)));
            foreach (Result r in results)
                lines.Add(string.Format(CultureInfo.InvariantCulture, "{0};{1};total {2};per view {3}", r.stand, day ? "day" : "night", r.voidPerView.Sum(), string.Join(" ", r.voidPerView)));
            lines.Insert(0, $"# void pixels below {SkylineDeg} degrees, {W}x{H} per view, {Views} views per stand, eye {Eye} m; stand;phase;total;per view (yaw 0 = north, clockwise)");
            File.WriteAllLines(ReportPath, lines);
        }
    }
}
