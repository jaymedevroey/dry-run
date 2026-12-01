using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6 L1 render pass: the measures behind Jayme's first walk of L1 (small things flash, the canal turns grey one step
    // up the kerb). Not part of the suite: run by name with -testFilter DryRun.Tests.L1RenderMeasureTests. Frames come
    // from the player's own camera (CameraRig: post, TAA with its history, animated shaders) at 50 frames a second into a
    // 1920 x 1080 target; the people are taken out of the picture (their renderers), nothing else is switched off.
    //
    // Flicker_Map: stands of Builds/L1/measure_stands.txt (DRYRUN_MEASURE_STANDS names another file), lines
    //   name;day|night;x;eyeY;z;yaw;pitch;fov;still|pan|walk|rise;rate (deg/s, m/s);frames
    // A pixel flashes in frame t when the same object lies under it in t-1, t and t+1 (ObjectIdBuffer, so an edge passing
    // over it does not count) and its luma stands out of both neighbours by more than 16 (and, the bright flashes, 40)
    // of 255, up or down. Per stand: the flashing pixels per million pixel-frames (water left out: it moves on purpose) and
    // the old sparkle measure (share of pixels changing by more than 6 between frames, still stands only); per object
    // (renderer and material): its pixels, flashes, rate and largest jump; a heat map, a frame pair and their difference.
    // DRYRUN_MEASURE_TAG prefixes the output in Builds/L1/measure; DRYRUN_CAP_OFF switches passes off (RenderProbe).
    //
    // Kerb_Sweep: the canal water's mean luma (its pixels by object id) as the eye crosses the kerb between the road and
    // the quay walkway in 5 cm steps along several lines, and from higher eyes (first floor, fly mode), with the state of
    // the planar reflection at each step; Builds/L1/measure/<tag>_kerb.csv and the pictures at both ends of each line.
    [Explicit("Measuring harness, run by name")]
    public class L1RenderMeasureTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        const string StandsPath = "Builds/L1/measure_stands.txt";
        const string OutFolder = "Builds/L1/measure";
        const int Width = 1920, Height = 1080, Settle = 30;
        const int Low = 16, High = 40;

        struct Stand
        {
            public string name, mode;
            public bool day;
            public Vector3 eye;
            public float yaw, pitch, fov, rate;
            public int frames;
        }

        static string Tag => Environment.GetEnvironmentVariable("DRYRUN_MEASURE_TAG") ?? "m";
        static string F(FormattableString s) => FormattableString.Invariant(s);

        static List<Stand> ReadStands(string file)
        {
            var list = new List<Stand>();
            foreach (string raw in File.ReadAllLines(file))
            {
                string line = raw.Trim();
                if (line.Length == 0 || line.StartsWith("#", StringComparison.Ordinal)) continue;
                string[] f = line.Split(';');
                float N(int i) => float.Parse(f[i], CultureInfo.InvariantCulture);
                list.Add(new Stand
                {
                    name = f[0], day = f[1] == "day", eye = new Vector3(N(2), N(3), N(4)), yaw = N(5), pitch = N(6), fov = N(7),
                    mode = f[8], rate = N(9), frames = int.Parse(f[10], CultureInfo.InvariantCulture),
                });
            }
            return list;
        }

        Camera view;
        FirstPersonController player;
        RenderTexture frameTarget;
        HashSet<Renderer> water;

        IEnumerator Load(bool day)
        {
            Time.captureFramerate = 50;
            L1ArtLighting.Override = L1ArtLighting.Mode.FollowPhase;
            Session.Begin(day ? LevelPhase.Day : LevelPhase.Night);
            Admin.Set(true, false);     // the day visit does not throw the eye out of the staff rooms (as Jayme walked it)
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#endif
            yield return null;
            yield return null;
            player = UnityEngine.Object.FindAnyObjectByType<FirstPersonController>();
            Assert.IsNotNull(player);
            view = player.cameraPivot.GetComponent<Camera>();
            player.enabled = false;
            var cc = player.GetComponent<CharacterController>();
            if (cc != null) cc.enabled = false;
            // their lights too (walk 2: a guard's torch, still on with the guard hidden, swept the back hall's coats and
            // wall during the pan at a place that changed with the build's navmesh: pan_backhall read 7 or 114)
            foreach (var c in UnityEngine.Object.FindObjectsByType<DryRun.Heist.Civilian>(FindObjectsInactive.Include))
            {
                foreach (Renderer r in c.GetComponentsInChildren<Renderer>(true)) r.enabled = false;
                foreach (Light l in c.GetComponentsInChildren<Light>(true)) l.enabled = false;
            }
            foreach (var g in UnityEngine.Object.FindObjectsByType<DryRun.Heist.Guard>(FindObjectsInactive.Include))
            {
                foreach (Renderer r in g.GetComponentsInChildren<Renderer>(true)) r.enabled = false;
                foreach (Light l in g.GetComponentsInChildren<Light>(true)) l.enabled = false;
            }
            frameTarget = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32) { antiAliasing = 1 };
            view.targetTexture = frameTarget;
            string offList = Environment.GetEnvironmentVariable("DRYRUN_CAP_OFF") ?? "";
            RenderProbe.SwitchOff(view, new HashSet<string>(offList.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries)));
            // walk 2, the canal's night flashes: DRYRUN_PLANAR_SCALE sets the planar reflection's resolution (0.5 is the
            // game's), DRYRUN_LAMPS_OFF=1 switches every point and spot light off (the lamps' light and their pools)
            string scale = Environment.GetEnvironmentVariable("DRYRUN_PLANAR_SCALE");
            if (!string.IsNullOrEmpty(scale))
                foreach (L1PlanarReflection p in UnityEngine.Object.FindObjectsByType<L1PlanarReflection>(FindObjectsInactive.Include))
                    p.resolutionScale = float.Parse(scale, CultureInfo.InvariantCulture);
            if (Environment.GetEnvironmentVariable("DRYRUN_LAMPS_OFF") == "1")
                foreach (Light l in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Include))
                    if (l.type != LightType.Directional) l.enabled = false;
            // DRYRUN_HIDE: renderers with a material whose name contains one of these (comma list) are switched off
            string hide = Environment.GetEnvironmentVariable("DRYRUN_HIDE");
            if (!string.IsNullOrEmpty(hide))
            {
                string[] keys = hide.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
                foreach (Renderer r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include))
                    if (r.sharedMaterials.Any(m => m != null && keys.Any(k => m.name.Contains(k)))) r.enabled = false;
            }
            water = new HashSet<Renderer>();
            foreach (L1PlanarReflection p in UnityEngine.Object.FindObjectsByType<L1PlanarReflection>(FindObjectsInactive.Include))
                foreach (Renderer r in p.water) if (r != null) water.Add(r);
            foreach (Renderer r in UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include))
                if (r.sharedMaterials.Any(m => m != null && m.name.Contains("Water"))) water.Add(r);
        }

        IEnumerator Unload()
        {
            Admin.Set(false, false);
            RenderProbe.Restore();
            if (view != null) view.targetTexture = null;
            if (frameTarget != null) UnityEngine.Object.Destroy(frameTarget);
            Scene empty = SceneManager.CreateScene("After L1 measure " + Time.frameCount);
            SceneManager.SetActiveScene(empty);
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (l1.IsValid() && l1.isLoaded) yield return SceneManager.UnloadSceneAsync(l1);
        }

        void Place(Vector3 eye, float yaw, float pitch)
        {
            Transform pivot = player.cameraPivot;
            player.transform.SetPositionAndRotation(eye - (pivot.position - player.transform.position), Quaternion.Euler(0f, yaw, 0f));
            pivot.localRotation = Quaternion.Euler(pitch, 0f, 0f);
        }

        void Pose(Stand s, float t)
        {
            Vector3 fwd = Quaternion.Euler(0f, s.yaw, 0f) * Vector3.forward;
            switch (s.mode)
            {
                case "pan": Place(s.eye, s.yaw + s.rate * t, s.pitch); break;
                case "walk": Place(s.eye + fwd * (s.rate * t), s.yaw, s.pitch); break;
                case "rise": Place(s.eye + Vector3.up * (s.rate * t), s.yaw, s.pitch); break;
                default: Place(s.eye, s.yaw, s.pitch); break;
            }
        }

        static Color32[] Pixels(RenderTexture rt, Texture2D into)
        {
            RenderTexture before = RenderTexture.active;
            RenderTexture.active = rt;
            into.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            into.Apply();
            RenderTexture.active = before;
            return into.GetPixels32();
        }

        static int Luma(Color32 c) => (c.r * 54 + c.g * 183 + c.b * 19) >> 8;

        static void Jpeg(Color32[] px, string path)
        {
            var image = new Texture2D(Width, Height, TextureFormat.RGB24, false);
            image.SetPixels32(px);
            image.Apply();
            File.WriteAllBytes(path, image.EncodeToJPG(92));
            UnityEngine.Object.Destroy(image);
        }

        // A frame's camera, to find a pixel's surface point in another frame (the flicker of a moving camera is the change
        // of the same surface point, not of the same pixel: an edge or a texture sliding past a pixel is not a flash).
        readonly struct Cam
        {
            readonly Matrix4x4 toWorld, toCamera, projection;

            public Cam(Camera c)
            {
                toWorld = c.cameraToWorldMatrix;
                toCamera = c.worldToCameraMatrix;
                projection = c.projectionMatrix;
            }

            // The luma of pixel p (at distance d) of this frame where it lies in frame o, bilinear; false where o shows
            // another object there or something nearer (it was hidden) or it is off o's picture. inside: all four texels
            // of the bilinear sample show the object (walk 2: on a moving camera the sample of a pixel at an object's
            // edge mixed in the neighbour's luma, and every high-contrast silhouette counted as flashing; the strict
            // counts take only such samples, the plain counts stay as they were for comparison).
            public bool Reproject(int p, float d, Cam o, int[] oIds, float[] oDepth, int[] oLuma, int id, out float luma, out bool inside)
            {
                luma = 0f;
                inside = false;
                int x = p % Width, y = p / Width;
                float nx = (x + 0.5f) / Width * 2f - 1f, ny = (y + 0.5f) / Height * 2f - 1f;
                var v = new Vector3((nx + projection.m02) * d / projection.m00, (ny + projection.m12) * d / projection.m11, -d);
                Vector3 w = toWorld.MultiplyPoint3x4(v);
                Vector3 u = o.toCamera.MultiplyPoint3x4(w);
                float od = -u.z;
                if (od < 0.05f) return false;
                float ox = ((o.projection.m00 * u.x + o.projection.m02 * u.z) / od + 1f) * 0.5f * Width - 0.5f;
                float oy = ((o.projection.m11 * u.y + o.projection.m12 * u.z) / od + 1f) * 0.5f * Height - 0.5f;
                if (ox < 0f || oy < 0f || ox > Width - 1.001f || oy > Height - 1.001f) return false;
                int q = Mathf.RoundToInt(oy) * Width + Mathf.RoundToInt(ox);
                if (oIds[q] != id || Mathf.Abs(oDepth[q] - od) > 0.02f * od + 0.01f) return false;
                int x0 = (int)ox, y0 = (int)oy;
                float fx = ox - x0, fy = oy - y0;
                int i = y0 * Width + x0;
                inside = oIds[i] == id && oIds[i + 1] == id && oIds[i + Width] == id && oIds[i + Width + 1] == id;
                luma = Mathf.Lerp(Mathf.Lerp(oLuma[i], oLuma[i + 1], fx), Mathf.Lerp(oLuma[i + Width], oLuma[i + Width + 1], fx), fy);
                return true;
            }
        }

        class ObjectStat
        {
            public long px, low, high, pxS, lowS, highS;
            public int maxJump;
        }

        [UnityTest, Timeout(3600000)]
        public IEnumerator Flicker_Map()
        {
            string file = Environment.GetEnvironmentVariable("DRYRUN_MEASURE_STANDS") ?? StandsPath;
            if (!File.Exists(file)) Assert.Ignore($"No stand file {file}");
            List<Stand> stands = ReadStands(file);
            Directory.CreateDirectory(OutFolder);
            string tag = Tag;
            var read = new Texture2D(Width, Height, TextureFormat.RGB24, false);
            foreach (bool day in new[] { true, false })
            {
                if (!stands.Exists(s => s.day == day)) continue;
                yield return Load(day);
                var idBuffer = new ObjectIdBuffer(Width, Height);
                try
                {
                    foreach (Stand s in stands)
                    {
                        if (s.day != day) continue;
                        string when = day ? "day" : "night";
                        view.fieldOfView = s.fov;
                        Pose(s, 0f);
                        for (int i = 0; i < Settle; i++) yield return null;
                        bool still = s.mode == "still";
                        int n = Width * Height;
                        var luma = new int[3][];
                        var ids = new int[3][];
                        var depth = new float[3][];
                        var cams = new Cam[3];
                        var colour = new Color32[3][];
                        int[] fixedIds = null, front = null;
                        var heat = new int[n];
                        var stats = new Dictionary<int, ObjectStat>();
                        long evaluated = 0, lowAll = 0, highAll = 0, sparkle = 0, sparklePairs = 0, evaluatedS = 0, lowS = 0, highS = 0;
                        Color32[] pairA = null, pairB = null;
                        int pairAt = s.frames / 2;
                        for (int f = 0; f < s.frames; f++)
                        {
                            Pose(s, f / 50f);
                            yield return null;
                            Color32[] now = Pixels(frameTarget, read);
                            int slot = f % 3;
                            luma[slot] ??= new int[n];
                            for (int p = 0; p < n; p++) luma[slot][p] = Luma(now[p]);
                            colour[slot] = now;
                            if (still)
                            {
                                if (fixedIds == null)
                                {
                                    fixedIds = idBuffer.Render(view, false, null, -1, depth[0] = new float[n]);
                                    depth[1] = depth[2] = depth[0];
                                    front = idBuffer.Render(view, true);
                                    ObjectIdBuffer.Save(fixedIds, Width, Height, $"{OutFolder}/{tag}_{s.name}_{when}_ids.jpg");
                                }
                                ids[slot] = fixedIds;
                            }
                            else ids[slot] = idBuffer.Render(view, false, ids[slot], -1, depth[slot] ??= new float[n]);
                            cams[slot] = new Cam(view);

                            if (f == pairAt) pairA = now;
                            if (f == pairAt + 1) pairB = now;
                            if (f >= 1 && still)
                            {
                                int[] a = luma[(f - 1) % 3], b = luma[slot];
                                long big = 0;
                                for (int p = 0; p < n; p++) if (Math.Abs(a[p] - b[p]) > 6) big++;
                                sparkle += big;
                                sparklePairs++;
                            }
                            if (f < 2) continue;
                            int s0 = (f - 2) % 3, s1 = (f - 1) % 3;
                            int[] l1 = luma[s1], i1 = ids[s1];
                            float[] d1 = depth[s1];
                            for (int p = 0; p < n; p++)
                            {
                                int id = i1[p];
                                // the same surface point in the frames before and after (still: the same pixel)
                                float a, b;
                                bool inA = true, inB = true;
                                if (still)
                                {
                                    a = luma[s0][p];
                                    b = luma[slot][p];
                                }
                                else if (id == 0 || !cams[s1].Reproject(p, d1[p], cams[s0], ids[s0], depth[s0], luma[s0], id, out a, out inA)
                                         || !cams[s1].Reproject(p, d1[p], cams[slot], ids[slot], depth[slot], luma[slot], id, out b, out inB))
                                    continue;
                                if (!stats.TryGetValue(id, out ObjectStat st)) stats[id] = st = new ObjectStat();
                                bool strict = inA && inB;
                                st.px++;
                                if (strict) st.pxS++;
                                int up = (int)Math.Min(l1[p] - a, l1[p] - b);
                                int down = (int)Math.Min(a - l1[p], b - l1[p]);
                                int jump = Math.Max(up, down);
                                if (jump <= Low) continue;
                                st.low++;
                                heat[p]++;
                                if (jump > st.maxJump) st.maxJump = jump;
                                if (jump > High) st.high++;
                                if (strict)
                                {
                                    st.lowS++;
                                    if (jump > High) st.highS++;
                                }
                            }
                        }

                        bool Water(int id) => id > 0 && water.Contains(idBuffer.owners[id]);
                        foreach (KeyValuePair<int, ObjectStat> kv in stats)
                        {
                            if (Water(kv.Key)) continue;
                            evaluated += kv.Value.px;
                            lowAll += kv.Value.low;
                            highAll += kv.Value.high;
                            evaluatedS += kv.Value.pxS;
                            lowS += kv.Value.lowS;
                            highS += kv.Value.highS;
                        }
                        long waterPx = stats.Where(kv => Water(kv.Key)).Sum(kv => kv.Value.px), waterLow = stats.Where(kv => Water(kv.Key)).Sum(kv => kv.Value.low);
                        double perM(long x, long of) => of > 0 ? 1e6 * x / of : 0;
                        File.AppendAllText($"{OutFolder}/flicker_stands.csv", F($"{tag};{s.name};{when};{s.mode} {s.rate};{s.frames};flash16 {perM(lowAll, evaluated):0} per Mpx-frame;flash40 {perM(highAll, evaluated):0} per Mpx-frame;sparkle {(sparklePairs > 0 ? 100.0 * sparkle / (sparklePairs * (double)n) : -1):0.000} %;water flash16 {perM(waterLow, waterPx):0};strict16 {perM(lowS, evaluatedS):0};strict40 {perM(highS, evaluatedS):0}\n"));

                        var rows = stats.Where(kv => kv.Key > 0 && !Water(kv.Key) && kv.Value.low > 0)
                            .OrderByDescending(kv => kv.Value.low).Take(25).ToList();
                        var lines = new List<string>();
                        int rank = 0;
                        foreach (KeyValuePair<int, ObjectStat> kv in rows)
                        {
                            ObjectStat st = kv.Value;
                            Renderer owner = idBuffer.owners[kv.Key];
                            // what is in front of the object's flashing pixels (glass), on a still stand
                            string glass = "";
                            if (front != null)
                            {
                                var over = new Dictionary<int, int>();
                                for (int p = 0; p < n; p++)
                                    if (heat[p] > 0 && fixedIds[p] == kv.Key && front[p] != kv.Key && idBuffer.IsTransparent(front[p]))
                                        over[front[p]] = over.TryGetValue(front[p], out int c) ? c + 1 : 1;
                                if (over.Count > 0)
                                {
                                    KeyValuePair<int, int> top = over.OrderByDescending(o => o.Value).First();
                                    glass = F($"behind {idBuffer.names[top.Key]} ({top.Value} px)");
                                }
                            }
                            // what lies under its flashing pixels with the object hidden (a coplanar partner shows here)
                            string under = "";
                            if (still && rank < 10)
                            {
                                int[] below = idBuffer.Render(view, false, null, kv.Key);
                                var count = new Dictionary<int, int>();
                                for (int p = 0; p < n; p++)
                                    if (heat[p] > 0 && fixedIds[p] == kv.Key)
                                        count[below[p]] = count.TryGetValue(below[p], out int c) ? c + 1 : 1;
                                if (count.Count > 0)
                                {
                                    KeyValuePair<int, int> top = count.OrderByDescending(o => o.Value).First();
                                    under = F($"under it {idBuffer.names[top.Key]} ({top.Value} px)");
                                }
                            }
                            lines.Add(F($"{tag};{s.name};{when};{++rank};{idBuffer.names[kv.Key]};{owner.transform.position.x:0.00} {owner.bounds.center.y:0.00} {owner.bounds.center.z:0.00};size {owner.bounds.size.magnitude:0.00};px-frames {st.px};flash16 {st.low};flash40 {st.high};rate16 {1000.0 * st.low / Math.Max(1, st.px):0.0} per k;max {st.maxJump};{glass};{under};{owner.transform.parent?.name};strict16 {st.lowS};strict40 {st.highS}"));
                        }
                        File.AppendAllLines($"{OutFolder}/flicker_objects.csv", lines);

                        // heat map: the last frame dimmed, flashing pixels in red by count; the frame pair and its difference
                        Color32[] last = colour[(s.frames - 1) % 3];
                        int peak = Math.Max(1, heat.Max());
                        var hp = new Color32[n];
                        for (int p = 0; p < n; p++)
                        {
                            Color32 c = last[p];
                            if (heat[p] > 0)
                            {
                                byte v = (byte)(120 + 135 * Math.Min(1.0, heat[p] / (double)Math.Min(peak, 6)));
                                hp[p] = new Color32(v, 0, 0, 255);
                            }
                            else hp[p] = new Color32((byte)(c.r / 3), (byte)(c.g / 3), (byte)(c.b / 3), 255);
                        }
                        Jpeg(hp, $"{OutFolder}/{tag}_{s.name}_{when}_heat.jpg");
                        if (pairA != null && pairB != null)
                        {
                            Jpeg(pairA, $"{OutFolder}/{tag}_{s.name}_{when}_a.jpg");
                            Jpeg(pairB, $"{OutFolder}/{tag}_{s.name}_{when}_b.jpg");
                            var d = new Color32[n];
                            for (int p = 0; p < n; p++)
                            {
                                byte v = (byte)Math.Min(255, 8 * Math.Abs(Luma(pairA[p]) - Luma(pairB[p])));
                                d[p] = new Color32(v, v, v, 255);
                            }
                            Jpeg(d, $"{OutFolder}/{tag}_{s.name}_{when}_diff.jpg");
                        }
                    }
                }
                finally
                {
                    idBuffer.Dispose();
                }
                yield return Unload();
            }
            UnityEngine.Object.Destroy(read);
        }

        // One kerb line: from a road point to a quay point in 5 cm steps, the eye 1.65 m above the ground hit straight
        // below it, looking along yaw and pitch.
        struct Line
        {
            public string name;
            public Vector2 from, to;
            public float yaw, pitch;
        }

        static readonly Line[] KerbLines =
        {
            // west arm: road (x -8.4) over the kerb at x -9.4 onto the quay walkway, to the coping (x -11.0)
            new Line { name = "west_z-6_lookW", from = new Vector2(-8.4f, -6f), to = new Vector2(-10.6f, -6f), yaw = 270f, pitch = 15f },
            new Line { name = "west_z-6_lookN", from = new Vector2(-8.4f, -6f), to = new Vector2(-10.6f, -6f), yaw = 345f, pitch = 8f },
            new Line { name = "west_z4_lookN", from = new Vector2(-8.4f, 4f), to = new Vector2(-10.6f, 4f), yaw = 345f, pitch = 8f },
            new Line { name = "west_z12_lookN", from = new Vector2(-8.4f, 12f), to = new Vector2(-10.6f, 12f), yaw = 350f, pitch = 8f },
            new Line { name = "west_z16_lookN", from = new Vector2(-8.4f, 16f), to = new Vector2(-10.6f, 16f), yaw = 350f, pitch = 10f },
            new Line { name = "west_z12_lookS", from = new Vector2(-8.4f, 12f), to = new Vector2(-10.6f, 12f), yaw = 190f, pitch = 8f },
            // south arm: road (z -12.4) over the kerb at z -13.4 onto the walkway, to the coping (z -15.4)
            new Line { name = "south_x0_lookS", from = new Vector2(0f, -12.4f), to = new Vector2(0f, -15.0f), yaw = 180f, pitch = 15f },
            new Line { name = "south_x8_lookW", from = new Vector2(8f, -12.4f), to = new Vector2(8f, -15.0f), yaw = 250f, pitch = 8f },
        };

        // Higher eyes: the canal window, the first floor, fly mode over the quay.
        static readonly (string name, Vector3 eye, float yaw, float pitch)[] HighEyes =
        {
            ("canal_window", new Vector3(-0.4f, 1.65f, 4.55f), 270f, 3f),
            ("first_floor_office", new Vector3(-0.5f, 4.85f, 4.0f), 270f, 15f),
            ("quay_down", new Vector3(-10.6f, 1.65f, 0f), 270f, 70f),
            ("fly_30m_low", new Vector3(-2f, 30f, 10f), 240f, 15f),
            ("fly_8m", new Vector3(-8.5f, 8f, 0f), 270f, 35f),
            ("fly_15m", new Vector3(-6f, 15f, 5f), 250f, 45f),
            ("fly_30m", new Vector3(-2f, 30f, 10f), 240f, 50f),
            ("fly_60m", new Vector3(5f, 60f, 20f), 235f, 55f),
            ("fly_100m", new Vector3(10f, 100f, 30f), 235f, 60f),
        };

        float GroundAt(Vector2 xz)
        {
            var hits = Physics.RaycastAll(new Vector3(xz.x, 6f, xz.y), Vector3.down, 12f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            float best = float.NegativeInfinity;
            foreach (RaycastHit h in hits)
                if (h.collider.GetComponentInParent<FirstPersonController>() == null && h.point.y < 0.25f && h.point.y > best) best = h.point.y;
            return float.IsNegativeInfinity(best) ? 0f : best;
        }

        [UnityTest, Timeout(3600000)]
        public IEnumerator Kerb_Sweep()
        {
            Directory.CreateDirectory(OutFolder);
            string tag = Tag;
            string csv = $"{OutFolder}/{tag}_kerb.csv";
            File.WriteAllText(csv, "tag;when;line;step;x;ground;eyeY;z;water px;water luma;planar;sight lines;rect;seen\n");
            var read = new Texture2D(Width, Height, TextureFormat.RGB24, false);
            foreach (bool day in new[] { true, false })
            {
                yield return Load(day);
                string when = day ? "day" : "night";
                L1PlanarReflection planar = UnityEngine.Object.FindAnyObjectByType<L1PlanarReflection>();
                var idBuffer = new ObjectIdBuffer(Width, Height);
                view.fieldOfView = 60f;
                try
                {
                    var samples = new List<(string line, int step, Vector3 eye, float yaw, float pitch)>();
                    foreach (Line line in KerbLines)
                    {
                        int steps = Mathf.RoundToInt(Vector2.Distance(line.from, line.to) / 0.05f);
                        for (int i = 0; i <= steps; i++)
                        {
                            Vector2 xz = Vector2.Lerp(line.from, line.to, i / (float)steps);
                            samples.Add((line.name, i, new Vector3(xz.x, GroundAt(xz) + 1.65f, xz.y), line.yaw, line.pitch));
                        }
                    }
                    foreach (var h in HighEyes) samples.Add((h.name, 0, h.eye, h.yaw, h.pitch));
                    // DRYRUN_KERB_ONLY: only the lines whose name contains it
                    string only = Environment.GetEnvironmentVariable("DRYRUN_KERB_ONLY");
                    if (!string.IsNullOrEmpty(only)) samples.RemoveAll(x => !x.line.Contains(only));

                    string previous = null;
                    for (int k = 0; k < samples.Count; k++)
                    {
                        var s = samples[k];
                        Place(s.eye, s.yaw, s.pitch);
                        int settle = s.line != previous ? Settle : 6;
                        previous = s.line;
                        for (int i = 0; i < settle; i++) yield return null;
                        Color32[] px = Pixels(frameTarget, read);
                        int[] ids = idBuffer.Render(view, false);
                        long sum = 0, count = 0, skySum = 0, skyCount = 0;
                        for (int p = 0; p < px.Length; p++)
                        {
                            int id = ids[p];
                            if (id == 0) { skySum += Luma(px[p]); skyCount++; continue; }
                            if (!water.Contains(idBuffer.owners[id])) continue;
                            sum += Luma(px[p]);
                            count++;
                        }
                        Rect r = planar != null ? planar.ScreenRect : default;
                        File.AppendAllText(csv, F($"{tag};{when};{s.line};{s.step};{s.eye.x:0.00};{s.eye.y - 1.65f:0.000};{s.eye.y:0.000};{s.eye.z:0.00};{count};{(count > 0 ? sum / (double)count : -1):0.0};{(planar != null && planar.Rendering ? 1 : 0)};{(planar != null ? planar.sightLines : -1)};{r.xMin:0.000} {r.yMin:0.000} {r.width:0.000} {r.height:0.000};{(planar != null && planar.Seen != null ? planar.Seen.name : "-")};sky {(skyCount > 0 ? skySum / (double)skyCount : -1):0.0}\n"));
                        bool lastOfLine = k + 1 == samples.Count || samples[k + 1].line != s.line;
                        if (s.step == 0 || lastOfLine)
                        {
                            string end = s.step == 0 ? "start" : "end";
                            Jpeg(px, $"{OutFolder}/{tag}_kerb_{when}_{s.line}_{end}.jpg");
                            // the reflection camera's own picture (alpha in the red channel of a second strip)
                            if (planar != null && planar.Rendering && planar.Target != null)
                            {
                                RenderTexture rt = planar.Target;
                                var half = new Texture2D(rt.width, rt.height, TextureFormat.RGBAHalf, false, true);
                                RenderTexture.active = rt;
                                half.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
                                half.Apply();
                                RenderTexture.active = null;
                                Color[] hp = half.GetPixels();
                                var outp = new Texture2D(rt.width, rt.height * 2, TextureFormat.RGB24, false);
                                var o = new Color32[rt.width * rt.height * 2];
                                for (int q = 0; q < hp.Length; q++)
                                {
                                    Color c = hp[q];
                                    o[q] = new Color32((byte)(255 * Mathf.Clamp01(Mathf.Pow(Mathf.Max(0f, c.a), 1f))), 0, 0, 255);
                                    o[q + hp.Length] = new Color32((byte)(255 * Mathf.Clamp01(Mathf.Pow(Mathf.Max(0f, c.r), 1f / 2.2f))),
                                        (byte)(255 * Mathf.Clamp01(Mathf.Pow(Mathf.Max(0f, c.g), 1f / 2.2f))), (byte)(255 * Mathf.Clamp01(Mathf.Pow(Mathf.Max(0f, c.b), 1f / 2.2f))), 255);
                                }
                                outp.SetPixels32(o);
                                outp.Apply();
                                File.WriteAllBytes($"{OutFolder}/{tag}_kerb_{when}_{s.line}_{end}_planar.jpg", outp.EncodeToJPG(90));
                                UnityEngine.Object.Destroy(outp);
                                UnityEngine.Object.Destroy(half);
                            }
                        }
                    }
                }
                finally
                {
                    idBuffer.Dispose();
                }
                yield return Unload();
            }
            UnityEngine.Object.Destroy(read);
        }
    }
}
