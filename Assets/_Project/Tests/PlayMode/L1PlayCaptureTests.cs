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
        const int Width = 1920, Height = 1080, Settle = 40, MoveFrames = 50;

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
                    foreach (Stand s in stands)
                    {
                        if (s.day != day) continue;
                        view.fieldOfView = s.fov;
                        Vector3 fwd = Quaternion.Euler(0f, s.yaw, 0f) * Vector3.forward;
                        Place(player, s.eye, s.yaw, s.pitch);
                        for (int i = 0; i < Settle; i++) yield return null;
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

                    view.targetTexture = null;
                    UnityEngine.Object.Destroy(rt);
                }
            }
            finally
            {
                if (msaaBefore > 0) CameraRig.SetPipelineMsaa(msaaBefore);
                Time.captureFramerate = 0;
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
