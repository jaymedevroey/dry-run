using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6 L1 polish: pictures of the L1 scene from where a player stands, taken in play mode through the player's own
    // camera (CameraRig, post, anti-aliasing with its history, animated shaders), at 50 frames a second. Not part of the
    // suite: run it by name with -testFilter DryRun.Tests.L1PlayCaptureTests. The stands are lines of
    // Builds/L1/play_stands.txt: name;day|night;x;eyeY;z;yaw;pitch;fov;move metres;frames kept (comma list, optional).
    // A stand with a move walks the camera forward that far over 50 frames and keeps the frames listed (default the last).
    // DRYRUN_CAP_STANDS names another stand file. DRYRUN_CAP_TAG prefixes the files in Builds/L1/play; DRYRUN_AA (none, fxaa, smaa, taa, msaa4, msaa4smaa) overrides
    // the camera's anti-aliasing for a comparison.
    [Explicit("Capture harness, run by name")]
    public class L1PlayCaptureTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        const string StandsPath = "Builds/L1/play_stands.txt";
        const string OutFolder = "Builds/L1/play";
        const int Settle = 40, MoveFrames = 50;
        // DRYRUN_CAP_SIZE=WxH: another picture size (the shape of a player's window), default 1920x1080.
        static int Width => Size(0, 1920);
        static int Height => Size(1, 1080);

        static int Size(int i, int fallback)
        {
            string[] p = Environment.GetEnvironmentVariable("DRYRUN_CAP_SIZE")?.Split('x');
            return p != null && p.Length == 2 && int.TryParse(p[i], out int v) && v > 0 ? v : fallback;
        }

        struct Stand
        {
            public string name;
            public bool day;
            public Vector3 eye;
            public float yaw, pitch, fov, move;
            public int[] keep;
        }

        static List<Stand> ReadStands()
        {
            var list = new List<Stand>();
            foreach (string raw in File.ReadAllLines(Environment.GetEnvironmentVariable("DRYRUN_CAP_STANDS") ?? StandsPath))
            {
                string line = raw.Trim();
                if (line.Length == 0 || line.StartsWith("#", StringComparison.Ordinal)) continue;
                string[] f = line.Split(';');
                float F(int i) => float.Parse(f[i], CultureInfo.InvariantCulture);
                var s = new Stand
                {
                    name = f[0], day = f[1] == "day", eye = new Vector3(F(2), F(3), F(4)), yaw = F(5), pitch = F(6), fov = F(7), move = F(8),
                };
                if (f.Length > 9 && f[9].Length > 0) s.keep = Array.ConvertAll(f[9].Split(','), int.Parse);
                list.Add(s);
            }

            return list;
        }

        [UnityTest]
        public IEnumerator Capture_Stands()
        {
            string standsFile = Environment.GetEnvironmentVariable("DRYRUN_CAP_STANDS") ?? StandsPath;
            if (!File.Exists(standsFile)) Assert.Ignore($"No stand file {standsFile}: nothing to capture");
            List<Stand> stands = ReadStands();
            string tag = Environment.GetEnvironmentVariable("DRYRUN_CAP_TAG") ?? "cap";
            string aa = Environment.GetEnvironmentVariable("DRYRUN_AA") ?? "";
            Directory.CreateDirectory(OutFolder);
            int msaaBefore = -1;
            Time.captureFramerate = 50;
#if UNITY_EDITOR
            bool timingStats = UnityEditor.PlayerSettings.enableFrameTimingStats;
            UnityEditor.PlayerSettings.enableFrameTimingStats = true;
#endif
            try
            {
                foreach (bool day in new[] { false, true })
                {
                    if (!stands.Exists(s => s.day == day)) continue;
                    Session.Begin(day ? LevelPhase.Day : LevelPhase.Night);
#if UNITY_EDITOR
                    yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#endif
                    yield return null;
                    yield return null;
                    FirstPersonController player = UnityEngine.Object.FindAnyObjectByType<FirstPersonController>();
                    Assert.IsNotNull(player);
                    Camera view = player.cameraPivot.GetComponent<Camera>();
                    player.enabled = false;
                    var cc = player.GetComponent<CharacterController>();
                    if (cc != null) cc.enabled = false;
                    if (aa.Length > 0)
                    {
                        int was = CameraRig.SetAntialiasing(view, aa);
                        if (msaaBefore < 0) msaaBefore = was;
                    }
                    var rt = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32) { antiAliasing = 1 };
                    view.targetTexture = rt;
                    string offList = Environment.GetEnvironmentVariable("DRYRUN_CAP_OFF") ?? "";
                    var off = new HashSet<string>(offList.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries));
                    RenderProbe.SwitchOff(view, off);
                    // DRYRUN_CAP_PEOPLE=0: the staff, customers and guard out of the picture (renderers only), for lighting comparisons.
                    if (Environment.GetEnvironmentVariable("DRYRUN_CAP_PEOPLE") == "0")
                    {
                        foreach (var c in UnityEngine.Object.FindObjectsByType<DryRun.Heist.Civilian>(FindObjectsInactive.Include))
                            foreach (Renderer r in c.GetComponentsInChildren<Renderer>(true)) r.enabled = false;
                        foreach (var g in UnityEngine.Object.FindObjectsByType<DryRun.Heist.Guard>(FindObjectsInactive.Include))
                            foreach (Renderer r in g.GetComponentsInChildren<Renderer>(true)) r.enabled = false;
                    }
                    foreach (Stand s in stands)
                    {
                        if (s.day != day) continue;
                        view.fieldOfView = s.fov;
                        Vector3 fwd = Quaternion.Euler(0f, s.yaw, 0f) * Vector3.forward;
                        Place(player, s.eye, s.yaw, s.pitch);
                        // Frame and GPU time over the last 20 settle frames (FrameTimingManager), what is in view.
                        var cpu = new List<double>();
                        var gpu = new List<double>();
                        var timings = new FrameTiming[1];
                        using (var gpuRecorder = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Render, "GPU Frame Time"))
                        using (var mainRecorder = Unity.Profiling.ProfilerRecorder.StartNew(Unity.Profiling.ProfilerCategory.Internal, "Main Thread"))
                            for (int i = 0; i < Settle; i++)
                            {
                                yield return null;
                                if (i < Settle - 20) continue;
                                FrameTimingManager.CaptureFrameTimings();
                                if (FrameTimingManager.GetLatestTimings(1, timings) > 0 && timings[0].gpuFrameTime > 0)
                                {
                                    cpu.Add(timings[0].cpuFrameTime);
                                    gpu.Add(timings[0].gpuFrameTime);
                                }
                                else
                                {
                                    if (mainRecorder.Valid && mainRecorder.LastValue > 0) cpu.Add(mainRecorder.LastValue / 1e6);
                                    if (gpuRecorder.Valid && gpuRecorder.LastValue > 0) gpu.Add(gpuRecorder.LastValue / 1e6);
                                }
                            }

                        File.AppendAllText($"{OutFolder}/stats.csv", string.Format(CultureInfo.InvariantCulture, "{0};{1};{2};cpu {3:F2} ms;gpu {4:F2} ms;tris {5};shadowed lights {6};probes {7};off {8}\n",
                            tag, s.name, day ? "day" : "night", Median(cpu), Median(gpu), RenderProbe.TrianglesInView(view), RenderProbe.ShadowedLightsInView(view), RenderProbe.ProbeState(), offList));

                        File.WriteAllLines($"{OutFolder}/refl_{s.name}_{(day ? "day" : "night")}.txt", RenderProbe.ReflectionState(s.eye + fwd * 6f - Vector3.up * 1.6f));
                        File.WriteAllLines($"{OutFolder}/tris_{s.name}_{(day ? "day" : "night")}.txt",
                            RenderProbe.Heaviest.GetRange(0, Math.Min(15, RenderProbe.Heaviest.Count)).ConvertAll(h => $"{h.tris} {h.name}"));

                        // A static stand (move below 0) keeps -move frames from one place: the frame-to-frame difference
                        // is the flicker alone (TAA jitter, noise, dithering), written to flicker.csv.
                        if (s.move < 0f)
                        {
                            int count = Mathf.RoundToInt(-s.move);
                            Color32[] previous = null;
                            var diffs = new List<double>();
                            var sparkles = new List<double>();
                            for (int i = 0; i < count; i++)
                            {
                                yield return null;
                                Color32[] now = Pixels(rt);
                                if (previous != null)
                                {
                                    double sum = 0; int big = 0;
                                    for (int p = 0; p < now.Length; p++)
                                    {
                                        int d = Math.Abs(Luma(now[p]) - Luma(previous[p]));
                                        sum += d;
                                        if (d > 6) big++;
                                    }
                                    diffs.Add(sum / now.Length);
                                    sparkles.Add(100.0 * big / now.Length);
                                    if (i == count - 1)
                                    {
                                        // where it flickers: the last frame pair's difference, ten times
                                        var heat = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
                                        var px = new Color32[now.Length];
                                        for (int p = 0; p < now.Length; p++)
                                        {
                                            byte v = (byte)Math.Min(255, 10 * Math.Abs(Luma(now[p]) - Luma(previous[p])));
                                            px[p] = new Color32(v, v, v, 255);
                                        }
                                        heat.SetPixels32(px);
                                        heat.Apply();
                                        File.WriteAllBytes($"{OutFolder}/{tag}_{s.name}_{(day ? "day" : "night")}_flicker.png", heat.EncodeToPNG());
                                        UnityEngine.Object.Destroy(heat);
                                    }
                                }
                                previous = now;
                                if (i == count - 1) Save(rt, $"{OutFolder}/{tag}_{s.name}_{(day ? "day" : "night")}.png");
                            }

                            File.AppendAllText($"{OutFolder}/flicker.csv", string.Format(CultureInfo.InvariantCulture, "{0};{1};{2};mean diff {3:F3};pixels over 6 {4:F3} %;off {5}\n",
                                tag, s.name, day ? "day" : "night", Average(diffs), Average(sparkles), offList));
                            continue;
                        }

                        int frames = s.move > 0f ? MoveFrames : 0;
                        int[] keep = s.keep ?? new[] { frames };
                        for (int i = 0; i <= frames; i++)
                        {
                            if (frames > 0) Place(player, s.eye + fwd * (s.move * i / frames), s.yaw, s.pitch);
                            yield return null;     // the frame placed above has rendered (no end of frame in batch mode)
                            if (Array.IndexOf(keep, i) < 0) continue;
                            string suffix = frames > 0 ? $"_f{i:00}" : "";
                            Save(rt, $"{OutFolder}/{tag}_{s.name}_{(day ? "day" : "night")}{suffix}.png");
                        }
                    }

                    RenderProbe.Restore();
                    view.targetTexture = null;
                    UnityEngine.Object.Destroy(rt);
                }
            }
            finally
            {
                if (msaaBefore > 0) CameraRig.SetPipelineMsaa(msaaBefore);
                Time.captureFramerate = 0;
#if UNITY_EDITOR
                UnityEditor.PlayerSettings.enableFrameTimingStats = timingStats;
#endif
            }

            Scene empty = SceneManager.CreateScene("After L1 capture");
            SceneManager.SetActiveScene(empty);
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (l1.IsValid() && l1.isLoaded) yield return SceneManager.UnloadSceneAsync(l1);
        }

        static void Place(FirstPersonController player, Vector3 eye, float yaw, float pitch)
        {
            Transform pivot = player.cameraPivot;
            player.transform.SetPositionAndRotation(eye - (pivot.position - player.transform.position), Quaternion.Euler(0f, yaw, 0f));
            pivot.localRotation = Quaternion.Euler(pitch, 0f, 0f);
        }

        static int Luma(Color32 c) => (c.r * 54 + c.g * 183 + c.b * 19) >> 8;

        static double Median(List<double> v)
        {
            if (v.Count == 0) return -1;
            v.Sort();
            return v[v.Count / 2];
        }

        static double Average(List<double> v)
        {
            if (v.Count == 0) return -1;
            double s = 0;
            foreach (double x in v) s += x;
            return s / v.Count;
        }

        static Color32[] Pixels(RenderTexture rt)
        {
            RenderTexture before = RenderTexture.active;
            RenderTexture.active = rt;
            var image = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            image.Apply();
            RenderTexture.active = before;
            Color32[] pixels = image.GetPixels32();
            UnityEngine.Object.Destroy(image);
            return pixels;
        }

        static void Save(RenderTexture rt, string path)
        {
            RenderTexture before = RenderTexture.active;
            RenderTexture.active = rt;
            var image = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            image.Apply();
            RenderTexture.active = before;
            File.WriteAllBytes(path, image.EncodeToPNG());
            UnityEngine.Object.Destroy(image);
        }
    }
}
