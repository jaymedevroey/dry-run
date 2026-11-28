using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using DryRun.Heist;
using DryRun.Level;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DryRun.EditorTools
{
    // Renders floor plans and eye-level views to Builds/Snapshots so a build can be checked without opening the editor.
    public static class LevelSnapshot
    {
        const string Folder = "Builds/Snapshots";
        static Color sky = JewellerBuilder.NightSky;

        [MenuItem("Dry Run/Capture Snapshots")]
        public static void Capture()
        {
            EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
            Directory.CreateDirectory(Folder);
            Transform level = GameObject.Find("Level").transform;
            ApplyPhase(level, LevelPhase.Night);

            // The first render after opening a scene comes out washed out, so one frame is thrown away.
            Shot("warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f);
            File.Delete(Folder + "/warmup.jpg");

            Plan("plan_ground", level, new Vector3(5f, 40f, 5f), 11f, "Ceilings", "Roof");
            Plan("plan_basement", level, new Vector3(6.75f, 40f, 9.5f), 5.5f, "Ceilings", "Roof", "Ground", "Outside", "Doors");
            Plan("plan_roof", level, new Vector3(5f, 40f, 5f), 11f);

            Shot("street", new Vector3(5f, 1.65f, -6.5f), new Vector3(0f, 0f, 0f));
            Shot("showroom", new Vector3(5f, 1.65f, 0.5f), new Vector3(8f, 0f, 0f));
            Shot("corridor", new Vector3(4.4f, 1.65f, 7.3f), new Vector3(5f, 0f, 0f));
            Shot("workshop", new Vector3(5.7f, 1.65f, 7.4f), new Vector3(8f, 60f, 0f));
            Shot("strong_room", new Vector3(7.6f, 1.65f, 11.8f), new Vector3(10f, 50f, 0f));
            Shot("staff_room", new Vector3(3.1f, 1.65f, 13.6f), new Vector3(-12f, -110f, 0f));
            Shot("lock_staff_card", new Vector3(2.0f, 1.65f, 13.6f), new Vector3(30f, 180f, 0f));
            Shot("lock_office_note", new Vector3(2.2f, 1.65f, 11.3f), new Vector3(28f, 270f, 0f));
            Shot("lock_safe", new Vector3(7.6f, 1.65f, 12.3f), new Vector3(20f, 52f, 0f));
            Shot("lock_safe_front", new Vector3(8.2f, 1.65f, 12.1f), new Vector3(25f, 20f, 0f));
            Shot("stairs_down", new Vector3(6f, 1.65f, 13.7f), new Vector3(35f, 180f, 0f));
            Shot("basement_storage", new Vector3(9.5f, -0.95f, 9f), new Vector3(8f, -125f, 0f));
            Shot("basement_utility", new Vector3(7.2f, -0.95f, 10f), new Vector3(0f, 25f, 0f));
            Shot("alley", new Vector3(13.5f, 1.65f, 17f), new Vector3(8f, -100f, 0f));
            Shot("alley_ladder", new Vector3(3.5f, 1.65f, 17f), new Vector3(-12f, -150f, 0f));
            Shot("roof", new Vector3(8.5f, 4.85f, 2f), new Vector3(15f, -35f, 0f));

            // M4.11 security pass and M4.08 escape pass: every room they changed.
            Shot("m4_window_east_street", new Vector3(7.8f, 1.65f, -1.6f), new Vector3(12f, 0f, 0f));
            Shot("m4_window_west_street", new Vector3(2.2f, 1.65f, -1.6f), new Vector3(12f, 0f, 0f));
            Shot("m4_showcase_east", new Vector3(7.4f, 1.65f, 2.8f), new Vector3(20f, 170f, 0f));
            Shot("m4_showroom_front", new Vector3(5f, 1.65f, 5f), new Vector3(8f, 180f, 0f));
            Shot("m4_corridor_keypad", new Vector3(4.7f, 1.65f, 12.2f), new Vector3(8f, -35f, 0f));
            Shot("m4_staff_room_board", new Vector3(2.3f, 1.65f, 12.7f), new Vector3(15f, 0f, 0f));
            Shot("m4_staff_room_hatch", new Vector3(2.4f, 1.4f, 13.4f), new Vector3(-35f, -90f, 0f));
            Shot("m4_office_desk", new Vector3(2.8f, 1.3f, 10.5f), new Vector3(25f, -90f, 0f));
            Shot("m4_consultation_table", new Vector3(3.1f, 1.4f, 7.6f), new Vector3(22f, -60f, 0f));
            Shot("m4_workshop_maglock", new Vector3(8.3f, 1.5f, 7.6f), new Vector3(-15f, 0f, 0f));
            Shot("m4_stockroom_breakglass", new Vector3(7.6f, 1.6f, 11.2f), new Vector3(10f, 140f, 0f));
            Shot("m4_strong_room_safe", new Vector3(7.5f, 1.6f, 12.0f), new Vector3(15f, 60f, 0f));
            Shot("m4_storage_racking_locker", new Vector3(8.8f, -0.95f, 8.8f), new Vector3(12f, -125f, 0f));
            Shot("m4_utility_panel", new Vector3(7.4f, -0.95f, 12.2f), new Vector3(12f, 90f, 0f));
            Shot("m4_utility_window", new Vector3(8.4f, -1.0f, 12.0f), new Vector3(-10f, 15f, 0f));
            Shot("m4_alley_bins", new Vector3(1.5f, 1.65f, 15.5f), new Vector3(12f, -70f, 0f));
            Plan("m4_plan_basement", level, new Vector3(6.75f, 40f, 7.5f), 4.5f, "Ceilings", "Roof", "Ground", "Outside", "Doors");
            Night(level);
            Day(level);
            StandPointViews(level);
            ApplyPhase(level, LevelPhase.Night);
            Debug.Log("[DryRun] Snapshots written to " + Folder);
        }

        // Close-ups of the lit fittings by day and by night (the M6 emissive flag package): a showroom downlight, the
        // security downlight, a batten, the island display strip, the alarm panel's power LED and the front exit sign.
        // Every practical is shown as it shows itself at its first frame with the power on, so the LEDs, which the scene
        // stores on their off material, are lit too. DRYRUN_SNAP_TAG names the set (before, after); Builds/emitters_<tag>.txt
        // lists each fitting's material, its _EMISSION keyword and the brightest pixel over the emitter (sRGB, after post).
        [MenuItem("Dry Run/Capture Emitter Snapshots")]
        public static void CaptureEmitters()
        {
            EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
            Directory.CreateDirectory(Folder);
            Transform level = GameObject.Find("Level").transform;
            string tag = Environment.GetEnvironmentVariable("DRYRUN_SNAP_TAG");
            if (string.IsNullOrEmpty(tag)) tag = "now";
            var targets = new (string name, string part, Vector3 near, Vector3 offset, float fov, bool day, bool night)[]
            {
                ("downlight", "Downlight_Diffuser", new Vector3(5f, 3f, 2f), new Vector3(0f, -1.1f, -0.9f), 40f, true, false),
                ("security_downlight", "DownlightSec_Diffuser", new Vector3(5f, 3f, 3.4f), new Vector3(0f, -1.1f, -0.9f), 40f, false, true),
                ("batten", "Batten_Diffuser", new Vector3(4.4f, 3f, 9f), new Vector3(0f, -1.2f, -0.7f), 50f, true, false),
                ("island_strip", "LEDIsland_Diffuser", new Vector3(5f, 1.26f, 2.83f), new Vector3(0.3f, -0.45f, -0.35f), 60f, true, false),
                ("panel_led", "AlarmPanel_LED_Power", new Vector3(9.7f, -1.2f, 12.1f), new Vector3(-0.45f, 0.05f, -0.12f), 35f, true, true),
                ("exit_sign", "ExitSign_Legend", new Vector3(5f, 2.32f, 0.1f), new Vector3(0.3f, -0.55f, 1.3f), 40f, true, true),
            };

            var report = new List<string> { "# phase\tfitting\trenderer centre size\tmaterial\t_EMISSION\tGI flags\tbrightest sRGB pixel in the middle of the emitter" };
            MethodInfo refresh = typeof(Practical).GetMethod("Refresh", BindingFlags.Instance | BindingFlags.NonPublic);
            LevelPhase kept = Session.Phase;
            // People stand where a close-up camera would: the fittings are shot without them.
            foreach (Civilian person in level.GetComponentsInChildren<Civilian>(true)) person.gameObject.SetActive(false);
            foreach (Guard person in level.GetComponentsInChildren<Guard>(true)) person.gameObject.SetActive(false);
            Shot("warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f);
            File.Delete(Folder + "/warmup.jpg");
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Night })
            {
                bool day = phase == LevelPhase.Day;
                ApplyPhase(level, phase);
                Session.Phase = phase;
                foreach (Practical practical in level.GetComponentsInChildren<Practical>(true)) refresh.Invoke(practical, new object[] { 0f });
                foreach (var t in targets)
                {
                    if (day ? !t.day : !t.night) continue;
                    Renderer emitter = level.GetComponentsInChildren<MeshRenderer>(true)
                        .Where(r => r.name.StartsWith(t.part, StringComparison.Ordinal) && !r.name.Contains("Figure") && !r.name.Contains("LOD1") && !r.name.Contains("LOD2"))
                        .OrderBy(r => (r.bounds.center - t.near).sqrMagnitude).FirstOrDefault();
                    string file = $"emitters_{tag}_{(day ? "day" : "night")}_{t.name}";
                    if (emitter == null) { report.Add($"{phase}\t{t.name}\tnone\t\t\t\t"); continue; }
                    Material m = emitter.sharedMaterials.FirstOrDefault(x => x != null && x.name.StartsWith("M_", StringComparison.Ordinal) && x.HasProperty("_EmissionColor")) ?? emitter.sharedMaterial;
                    Color peak = Close(file, emitter.bounds, t.offset, t.fov);
                    report.Add($"{phase}\t{t.name}\t{emitter.name} {emitter.bounds.center:F2} {emitter.bounds.size:F2}\t{m.name}\t{(m.IsKeywordEnabled("_EMISSION") ? "on" : "off")}\t{m.globalIlluminationFlags}\t{peak.r:F3} {peak.g:F3} {peak.b:F3}");
                }
            }

            Session.Phase = kept;
            File.WriteAllLines($"Builds/emitters_{tag}.txt", report);
            Debug.Log("[DryRun] Emitter snapshots:\n" + string.Join("\n", report));
        }

        // One close-up looking at the emitter's bounds from the offset; returns the brightest pixel inside its screen box.
        static Color Close(string name, Bounds target, Vector3 offset, float fov)
        {
            const int width = 960, height = 540;
            var holder = new GameObject("SnapshotCamera");
            var camera = holder.AddComponent<Camera>();
            camera.transform.SetPositionAndRotation(target.center + offset, Quaternion.LookRotation(-offset));
            camera.fieldOfView = fov;
            camera.nearClipPlane = 0.02f;
            camera.farClipPlane = 200f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = sky;
            CameraRig.Configure(camera);
            var texture = new RenderTexture(width, height, 24);
            camera.targetTexture = texture;
            camera.Render();
            RenderTexture.active = texture;
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply();
            File.WriteAllBytes($"{Folder}/{name}.jpg", image.EncodeToJPG(90));

            Rect box = Rect.MinMaxRect(width, height, 0f, 0f);
            Vector3 c = target.center, e = target.extents;
            for (int i = 0; i < 8; i++)
            {
                Vector3 s = camera.WorldToScreenPoint(c + Vector3.Scale(e, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1)));
                box.xMin = Mathf.Min(box.xMin, s.x); box.yMin = Mathf.Min(box.yMin, s.y);
                box.xMax = Mathf.Max(box.xMax, s.x); box.yMax = Mathf.Max(box.yMax, s.y);
            }

            // The emitter's own pixels: the middle third of its screen box (the box's rim is ceiling, wall or housing).
            Color peak = Color.black;
            float tx = box.width / 3f, ty = box.height / 3f;
            for (int y = Mathf.Clamp((int)(box.yMin + ty), 0, height - 1); y <= Mathf.Clamp((int)(box.yMax - ty), 0, height - 1); y++)
                for (int x = Mathf.Clamp((int)(box.xMin + tx), 0, width - 1); x <= Mathf.Clamp((int)(box.xMax - tx), 0, width - 1); x++)
                {
                    Color p = image.GetPixel(x, y);
                    if (p.r + p.g + p.b > peak.r + peak.g + peak.b) peak = p;
                }

            RenderTexture.active = null;
            camera.targetTexture = null;
            Object.DestroyImmediate(texture);
            Object.DestroyImmediate(image);
            Object.DestroyImmediate(holder);
            return peak;
        }

        // What Session.Phase does at load, done by hand for an edit-mode scene: PhaseGroups switch their objects and
        // PhaseLighting's set is applied (the session package does the runtime side).
        static void ApplyPhase(Transform level, LevelPhase phase)
        {
            foreach (PhaseGroup group in level.GetComponentsInChildren<PhaseGroup>(true))
                group.gameObject.SetActive(group.phase == phase);

            PhaseLighting lighting = level.GetComponentInChildren<PhaseLighting>(true);
            bool day = phase == LevelPhase.Day;
            lighting.ApplyLights(day);
            lighting.ApplyProbes(day);
            foreach (Practical practical in level.GetComponentsInChildren<Practical>(true))
            {
                if (practical.kind != Practical.Kind.Mains) continue;
                bool on = day ? practical.day : practical.night;
                foreach (Light light in practical.lights) if (light != null) light.enabled = on;
                foreach (Renderer emitter in practical.emitters)
                    if (emitter != null && (on ? practical.onMaterial : practical.offMaterial) != null)
                        emitter.sharedMaterial = on ? practical.onMaterial : practical.offMaterial;
            }

            sky = day ? lighting.daySky : lighting.nightSky;
        }

        // The shop open: the customer's view of the showroom, the staff door shut and held open (the tailgate),
        // the rota on the staff room board, each getaway bay, and a plan with the day people at their first stop.
        static void Day(Transform level)
        {
            ApplyPhase(level, LevelPhase.Day);
            Plan("day_plan_ground", level, new Vector3(5f, 40f, 5f), 11f, "Ceilings", "Roof");
            Shot("day_showroom_customer", new Vector3(5f, 1.65f, 0.9f), new Vector3(6f, 0f, 0f));
            Shot("day_showroom_till", new Vector3(3.2f, 1.65f, 2.2f), new Vector3(6f, 45f, 0f));
            Shot("day_staff_door", new Vector3(5.6f, 1.65f, 4.4f), new Vector3(6f, -25f, 0f));

            Transform pivot = level.Find("Doors/Staff Door").GetComponent<Door>().pivot;
            Quaternion shut = pivot.localRotation;
            pivot.localRotation = shut * Quaternion.AngleAxis(-90f, Vector3.up);
            Shot("day_staff_door_open", new Vector3(4.6f, 1.65f, 5.6f), new Vector3(4f, -4f, 0f));
            pivot.localRotation = shut;

            Shot("day_staff_room_rota", new Vector3(2.4f, 1.65f, 12.7f), new Vector3(10f, -5f, 0f));
            Shot("day_getaway_street", new Vector3(5.5f, 1.65f, -7f), new Vector3(14f, 62f, 0f));
            Shot("day_getaway_side_street", new Vector3(10.8f, 1.65f, -7.6f), new Vector3(14f, 0f, 0f));
            Shot("day_getaway_alley", new Vector3(-2f, 1.65f, 15.2f), new Vector3(12f, 80f, 0f));
        }

        // Beams and torch at night. Plans drop the moon so only the lights show; the head and eye views use the
        // watcher's own fov, so the lit disc should touch the top and bottom of the frame.
        static void Night(Transform level)
        {
            Light moon = GameObject.Find("Moon").GetComponent<Light>();
            SecurityCamera[] cameras = level.GetComponentsInChildren<SecurityCamera>();
            Guard guard = level.GetComponentInChildren<Guard>();

            moon.enabled = false;
            foreach (var phase in new[] { ("mid", 0f), ("west", -1f), ("east", 1f) })
            {
                Sweep(cameras, phase.Item2);
                Plan("night_plan_" + phase.Item1, level, new Vector3(5f, 40f, 7f), 8.4f, "Ceilings", "Roof");
            }

            Sweep(cameras, 0f);
            moon.enabled = true;

            foreach (SecurityCamera cam in cameras)
                foreach (float s in new[] { -1f, 1f })
                {
                    Sweep(cameras, s);
                    Shot("night_head_" + cam.name.Replace("Camera ", "").Replace(' ', '_').ToLowerInvariant() + (s < 0 ? "_w" : "_e"),
                        cam.head.position, cam.head.rotation.eulerAngles, 0f, cam.fov);
                }

            Sweep(cameras, 0f);
            Shot("night_head_guard", guard.eye.position, guard.eye.rotation.eulerAngles, 0f, guard.fov);

            Shot("night_showroom", new Vector3(0.9f, 1.65f, 0.9f), new Vector3(-4f, 55f, 0f));
            Shot("night_showroom_east", new Vector3(9.3f, 1.65f, 0.7f), new Vector3(0f, -35f, 0f));
            Shot("night_corridor", new Vector3(4.4f, 1.65f, 7.4f), new Vector3(-6f, 0f, 0f));
            Shot("night_strong_room", new Vector3(8.35f, 1.65f, 11.8f), new Vector3(-8f, 33f, 0f));

            Sweep(cameras, -1f);
            Shot("night_leak_east", new Vector3(11.2f, 1.65f, 3.5f), new Vector3(10f, -90f, 0f));
            Shot("night_leak_north", new Vector3(10.8f, 1.65f, 9f), new Vector3(5f, 0f, 0f));
            Sweep(cameras, 0f);
            guard.transform.SetPositionAndRotation(new Vector3(4.4f, 0f, 10.5f), Quaternion.Euler(0f, 0f, 0f));
            Shot("night_guard_corridor", new Vector3(4.4f, 1.65f, 7.4f), new Vector3(0f, 0f, 0f));
            Shot("night_guard_corridor_back", new Vector3(4.4f, 1.65f, 13.2f), new Vector3(0f, 180f, 0f));
            guard.transform.SetPositionAndRotation(new Vector3(5f, 0f, 1.4f), Quaternion.identity);
            Shot("night_guard_showroom", new Vector3(8.5f, 1.65f, 0.6f), new Vector3(2f, -30f, 0f));
            guard.transform.SetPositionAndRotation(new Vector3(4.4f, 0f, 10.5f), Quaternion.identity);
            Shot("lock_guard_belt", new Vector3(4.4f, 1.5f, 9.3f), new Vector3(12f, 0f, 0f));
            guard.transform.SetPositionAndRotation(new Vector3(5f, 0f, 1.4f), Quaternion.identity);
        }

        // M6.04: every reference view in both phases, with post, and the measures the lighting tests gate on
        // (ART_BIBLE 5.1 mean log luminance after tonemapping; real-time shadow-casting lights in view) to
        // Builds/exposure.txt.
        static void StandPointViews(Transform level)
        {
            StandPoints stands = level.GetComponentInChildren<StandPoints>(true);
            if (stands == null) return;
            var report = new System.Collections.Generic.List<string>();
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Night })
            {
                ApplyPhase(level, phase);
                string tag = phase == LevelPhase.Day ? "day" : "night";
                PhaseLighting pl = level.GetComponentInChildren<PhaseLighting>(true);
                report.Add($"# {tag} sun enabled={pl.sun.enabled} active={pl.sun.isActiveAndEnabled} i={pl.sun.intensity} bake={pl.sun.bakingOutput.lightmapBakeType}/{pl.sun.bakingOutput.mixedLightingMode} isBaked={pl.sun.bakingOutput.isBaked} ambient={RenderSettings.ambientLight} probe={RenderSettings.ambientProbe[0, 0]:F3} scenario={PhaseLighting.LoadedScenario} profile={(pl.ActiveProfile != null ? pl.ActiveProfile.name : "none")}");
                foreach (StandPoints.Point point in stands.points)
                {
                    string name = point.name.Replace(' ', '_').ToLowerInvariant();
                    Shot($"sp_{tag}_{name}", point.eye, point.Rotation.eulerAngles);
                    var holder = new GameObject("ExposureCamera");
                    var camera = holder.AddComponent<Camera>();
                    camera.transform.SetPositionAndRotation(point.eye, point.Rotation);
                    camera.fieldOfView = 75f;
                    camera.nearClipPlane = 0.05f;
                    camera.farClipPlane = 200f;
                    camera.clearFlags = CameraClearFlags.SolidColor;
                    camera.backgroundColor = sky;
                    CameraRig.Configure(camera);
                    StandPoints.Render(camera, 480, 270);
                    float log = StandPoints.MeanLogLuminance(camera, 480, 270);
                    int shadowed = ShadowCasters(camera);
                    report.Add($"{tag}\t{point.name}\t{point.place}\t{(point.litByDay ? "lit" : "dark-by-day")}\t{log:F4}\t{shadowed}");
                    Object.DestroyImmediate(holder);
                }
            }

            File.WriteAllLines("Builds/exposure.txt", report);
        }

        // Real-time shadow-casting lights whose range touches the view (TDD 8e.8); a directional light always does.
        public static int ShadowCasters(Camera camera)
        {
            Plane[] planes = GeometryUtility.CalculateFrustumPlanes(camera);
            int count = 0;
            foreach (Light light in Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude))
            {
                if (!light.isActiveAndEnabled || light.shadows == LightShadows.None || light.lightmapBakeType == LightmapBakeType.Baked) continue;
                if (light.type == LightType.Directional ||
                    GeometryUtility.TestPlanesAABB(planes, new Bounds(light.transform.position, Vector3.one * 2f * light.range))) count++;
            }

            return count;
        }

        static void Sweep(SecurityCamera[] cameras, float s)
        {
            foreach (SecurityCamera cam in cameras)
                cam.head.rotation = Quaternion.Euler(cam.pitch, cam.baseYaw + s * cam.sweep, 0f);
        }

        static void Plan(string name, Transform level, Vector3 position, float size, params string[] hidden)
        {
            foreach (string group in hidden) level.Find(group).gameObject.SetActive(false);
            Shot(name, position, new Vector3(90f, 0f, 0f), size);
            foreach (string group in hidden) level.Find(group).gameObject.SetActive(true);
        }

        static void Shot(string name, Vector3 position, Vector3 euler, float orthographicSize = 0f, float fov = 75f)
        {
            const int width = 1280, height = 720;
            var holder = new GameObject("SnapshotCamera");
            var camera = holder.AddComponent<Camera>();
            camera.transform.SetPositionAndRotation(position, Quaternion.Euler(euler));
            camera.fieldOfView = fov;
            camera.nearClipPlane = 0.05f;
            camera.farClipPlane = 200f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = sky;
            CameraRig.Configure(camera);
            if (orthographicSize > 0f)
            {
                camera.orthographic = true;
                camera.orthographicSize = orthographicSize;
            }

            var target = new RenderTexture(width, height, 24);
            camera.targetTexture = target;
            camera.Render();
            RenderTexture.active = target;
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply();
            File.WriteAllBytes($"{Folder}/{name}.jpg", image.EncodeToJPG(85));

            RenderTexture.active = null;
            camera.targetTexture = null;
            Object.DestroyImmediate(target);
            Object.DestroyImmediate(image);
            Object.DestroyImmediate(holder);
        }
    }
}
