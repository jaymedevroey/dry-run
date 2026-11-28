using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Text;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6.04 lighting (ART_BIBLE 5 and 6, TDD 8e.5): exposure keyed per phase, no light leaks, the shadow budget, the
    // phase's profile and probe scenario, practicals driven by the alarm, beam cones and the post ranges. Every test
    // loads the generated level (rebuild it after a lighting change).
    public class LightingTests
    {
        const int Width = 480, Height = 270;

        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        // A batch-mode editor renders no game view on its own; one render brings the pipeline (and the probe volume
        // system it starts) up, as the first frame of the player does, before the probe data is read.
        static IEnumerator Load(LevelPhase phase, int settle = 12)
        {
            Session.Begin(phase);
            SceneManager.LoadScene(Session.Level);
            yield return null;
            StandPoints.Render(PlayerCamera(), 64, 36);
            for (int i = 0; i < settle; i++)
            {
                yield return null;
                if (i % 4 == 0) StandPoints.Render(PlayerCamera(), 64, 36);
            }
        }

        static PhaseLighting Lighting() => UnityEngine.Object.FindAnyObjectByType<PhaseLighting>();
        static Transform Level() => GameObject.Find("Level").transform;
        static Camera PlayerCamera() => UnityEngine.Object.FindAnyObjectByType<FirstPersonController>().GetComponentInChildren<Camera>(true);

        static void Pose(Camera camera, StandPoints.Point point) =>
            camera.transform.SetPositionAndRotation(point.eye, point.Rotation);

        // ART_BIBLE 5.1, mean log luminance after tonemapping. Rooms whose lights stay off while the shop is open are held
        // to the dark band (night back of house) in both phases.
        public static (float min, float max) Target(bool day, StandPoints.Point point)
        {
            if (!day || !point.litByDay)
            {
                if (!day && point.place == "street") return (0.05f, 0.09f);
                if (!day && point.place == "showroom") return (0.04f, 0.08f);
                return (0.02f, 0.05f);
            }

            if (point.place == "street") return (0.20f, 0.28f);
            if (point.place == "showroom") return (0.16f, 0.24f);
            return (0.12f, 0.20f);
        }

        [UnityTest]
        public IEnumerator Exposure_Is_Keyed_Per_Phase()
        {
            var misses = new List<string>();
            var report = new StringBuilder();
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Night })
            {
                yield return Load(phase, 40);
                bool day = phase == LevelPhase.Day;
                Unwatched();
                yield return null;   // the beam cones follow their lights in Update
                report.AppendLine($"[DryRun] Exposure {phase}: probe scenario {PhaseLighting.LoadedScenario}");
                StandPoints stands = StandPoints.Find();
                Assert.IsNotNull(stands, "The level has no StandPoints");
                Assert.AreEqual(16, stands.points.Length, "One stand point per room plus street, side passage, alley, roof");
                Camera camera = PlayerCamera();
                foreach (StandPoints.Point point in stands.points)
                {
                    Pose(camera, point);
                    Color[] pixels = StandPoints.Render(camera, Width, Height);
                    float value = StandPoints.MeanLogLuminance(pixels);
                    Save($"{phase}_{point.name}", pixels);
                    (float min, float max) = Target(day, point);
                    report.AppendLine($"[DryRun] Exposure {phase} {point.name}: {value:F4} (target {min:F2}..{max:F2})");
                    if (!day && value < 0.02f) misses.Add($"{phase} {point.name}: {value:F4} is below the 0.02 floor");
                    else if (value < min || value > max) misses.Add($"{phase} {point.name}: {value:F4} outside {min:F2}..{max:F2}");
                }
            }

            Debug.Log(report.ToString());
            Assert.IsEmpty(misses, string.Join("\n", misses));
        }

        // The view as the player sees it (sRGB), to Builds/Exposure, for the lighting review.
        static void Save(string name, Color[] pixels)
        {
            var image = new Texture2D(Width, Height, TextureFormat.RGB24, false);
            var srgb = new Color[pixels.Length];
            for (int i = 0; i < pixels.Length; i++) srgb[i] = pixels[i].gamma;
            image.SetPixels(srgb);
            image.Apply();
            System.IO.Directory.CreateDirectory("Builds/Exposure");
            System.IO.File.WriteAllBytes($"Builds/Exposure/{name.Replace(' ', '_').ToLowerInvariant()}.jpg", image.EncodeToJPG(85));
            UnityEngine.Object.Destroy(image);
        }

        // The key light of the place, not the watchers: camera beams and torches are accents that sweep and walk through
        // the views (ART_BIBLE 5.2), so they are switched off for the exposure reading. The day staff and customers are
        // watchers too and walk through the views (a dark figure in front of a stand point moved a reading by 0.03), so
        // they are taken out as well: the reading is the place, not who happens to stand in it.
        static void Unwatched()
        {
            foreach (SecurityCamera watcher in UnityEngine.Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude))
            {
                watcher.enabled = false;
                if (watcher.beam != null) watcher.beam.enabled = false;
            }

            foreach (Guard guard in UnityEngine.Object.FindObjectsByType<Guard>(FindObjectsInactive.Exclude)) guard.gameObject.SetActive(false);
            foreach (Civilian civilian in UnityEngine.Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude)) civilian.gameObject.SetActive(false);
        }

        // ---- Leaks ----

        static List<string> LeakAudit(Transform level)
        {
            Type pass = Type.GetType("DryRun.EditorTools.LightingPass, DryRun.Editor");
            Assert.IsNotNull(pass, "LightingPass (editor assembly) not found");
            MethodInfo audit = pass.GetMethod("LeakAudit", BindingFlags.Public | BindingFlags.Static);
            Assert.IsNotNull(audit, "LightingPass.LeakAudit(Transform) not found");
            return (List<string>)audit.Invoke(null, new object[] { level });
        }

        [UnityTest]
        public IEnumerator Leak_Audit_Is_Clean()
        {
            yield return Load(LevelPhase.Night);
            List<string> problems = LeakAudit(Level());
            Assert.IsEmpty(problems, string.Join("\n", problems));
        }

        [UnityTest]
        public IEnumerator Leak_Audit_Catches_An_Unshadowed_Light_Through_A_Wall()
        {
            yield return Load(LevelPhase.Night);
            var light = new GameObject("Test Leaking Lamp").AddComponent<Light>();
            light.type = LightType.Point;
            light.range = 1.6f;
            light.shadows = LightShadows.None;
            light.transform.position = new Vector3(1.75f, 1.5f, 11.4f);   // Office; the Staff Room wall is at z 12
            Assert.AreEqual("Office", RoomVolume.At(new Vector3(1.75f, 0.02f, 11.4f))?.roomName, "Control: the lamp is in the office");
            List<string> problems = LeakAudit(Level());
            Assert.IsTrue(problems.Any(p => p.Contains("Test Leaking Lamp")), "The audit did not report the lamp:\n" + string.Join("\n", problems));
        }
        // Pairs of rooms on one storey that share a wall with no opening in it: a view from the dark room, 0.5 m from
        // that wall, looking at it and down at the floor along it.
        static readonly (string dark, string lit, Vector3 eye, float yaw)[] SharedWalls =
        {
            ("Consultation", "Office", new Vector3(1.75f, 1.65f, 9.0f), 0f),
            ("Office", "Consultation", new Vector3(1.75f, 1.65f, 10.0f), 180f),
            ("Office", "Staff Room", new Vector3(2.4f, 1.65f, 11.5f), 0f),
            ("Staff Room", "Office", new Vector3(1.0f, 1.65f, 12.5f), 180f),
            ("Showroom", "Workshop", new Vector3(7.65f, 1.65f, 6.5f), 0f),
            ("Workshop", "Showroom", new Vector3(7.65f, 1.65f, 7.5f), 180f),
            ("Stairwell", "Strong Room", new Vector3(6.2f, 1.65f, 13.3f), 90f),
            ("Strong Room", "Stairwell", new Vector3(7.2f, 1.65f, 11.75f), -90f),
            ("Stockroom", "Stairwell", new Vector3(7.2f, 1.65f, 9.7f), -90f),
            ("Utility", "Basement Stairs", new Vector3(7.2f, -0.95f, 12.0f), -90f),
        };

        [UnityTest]
        public IEnumerator Dark_Room_Stays_Dark_Beside_A_Lit_Room()
        {
            yield return Load(LevelPhase.Night);
            Camera camera = PlayerCamera();
            Component rig = camera.GetComponent("UniversalAdditionalCameraData");
            PropertyInfo post = rig != null ? rig.GetType().GetProperty("renderPostProcessing") : null;
            Assert.IsNotNull(post, "Control: the player camera has URP data");
            post.SetValue(rig, false);
            var misses = new List<string>();
            foreach (var pair in SharedWalls)
            {
                Assert.AreEqual(pair.dark, RoomVolume.At(pair.eye - Vector3.up * 1.63f)?.roomName, "Control: the view stands in " + pair.dark);
                RoomVolume lit = RoomVolume.Find(pair.lit);
                camera.fieldOfView = 90f;
                camera.transform.SetPositionAndRotation(pair.eye, Quaternion.Euler(25f, pair.yaw, 0f));
                Color[] before = StandPoints.Render(camera, Width, Height);

                var lamp = new GameObject("Test Room Light").AddComponent<Light>();
                lamp.type = LightType.Point;
                lamp.shadows = LightShadows.Soft;
                lamp.intensity = 8f;
                lamp.range = 8f;
                lamp.transform.position = lit.anchor + Vector3.up * 1.6f;
                Color[] after = StandPoints.Render(camera, Width, Height);
                // Control: the same lamp on the near side of the wall does change the view.
                lamp.transform.position = pair.eye + Quaternion.Euler(0f, pair.yaw, 0f) * Vector3.back * 0.3f;
                float control = MaxChange(before, StandPoints.Render(camera, Width, Height));
                UnityEngine.Object.DestroyImmediate(lamp.gameObject);
                Assert.Greater(control, 0.05f, $"Control: a lamp in {pair.dark} does not change its own view");

                float worst = MaxChange(before, after);
                Debug.Log($"[DryRun] Leak {pair.lit} -> {pair.dark}: max pixel change {worst:F4}");
                if (worst > 0.01f) misses.Add($"{pair.lit} lit changes the view in {pair.dark} by {worst:F4}");
            }

            camera.fieldOfView = 75f;
            post.SetValue(rig, true);
            Assert.IsEmpty(misses, string.Join("\n", misses));
        }

        static float MaxChange(Color[] before, Color[] after)
        {
            float worst = 0f;
            for (int i = 0; i < before.Length; i++)
                worst = Mathf.Max(worst, Mathf.Abs(after[i].r - before[i].r), Mathf.Max(Mathf.Abs(after[i].g - before[i].g), Mathf.Abs(after[i].b - before[i].b)));
            return worst;
        }

        // ---- Shadow budget ----

        public static int ShadowCastersInView(Camera camera) => ShadowCastersInView(camera, null);

        public static int ShadowCastersInView(Camera camera, List<string> names)
        {
            Plane[] planes = GeometryUtility.CalculateFrustumPlanes(camera);
            int count = 0;
            foreach (Light light in UnityEngine.Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude))
            {
                if (!light.isActiveAndEnabled || light.shadows == LightShadows.None) continue;
                if (light.bakingOutput.isBaked && light.bakingOutput.lightmapBakeType == LightmapBakeType.Baked) continue;
                if (light.type == LightType.Directional ||
                    GeometryUtility.TestPlanesAABB(planes, new Bounds(light.transform.position, Vector3.one * 2f * light.range)))
                {
                    count++;
                    names?.Add(light.name);
                }
            }

            return count;
        }

        [UnityTest]
        public IEnumerator Shadow_Casting_Lights_In_View_At_Most_Six()
        {
            var misses = new List<string>();
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Night })
            {
                yield return Load(phase);
                Camera camera = PlayerCamera();
                foreach (StandPoints.Point point in StandPoints.Find().points)
                {
                    Pose(camera, point);
                    var names = new List<string>();
                    int count = ShadowCastersInView(camera, names);
                    Debug.Log($"[DryRun] Shadow casters {phase} {point.name}: {count} ({string.Join(", ", names)})");
                    if (count > 6) misses.Add($"{phase} {point.name}: {count} shadow-casting lights in view");
                }
            }

            Assert.IsEmpty(misses, string.Join("\n", misses));
        }

        // ---- Phase ----

        static string ProfileName(PhaseLighting lighting)
        {
            var profile = typeof(PhaseLighting).GetProperty("ActiveProfile").GetValue(lighting) as UnityEngine.Object;
            return profile != null ? profile.name : null;
        }

        [UnityTest]
        public IEnumerator Phase_Picks_Profile_Scenario_And_Lights()
        {
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Planning, LevelPhase.Night })
            {
                yield return Load(phase);
                bool day = phase == LevelPhase.Day;
                PhaseLighting lighting = Lighting();
                Assert.AreEqual(day ? "VP_Day" : "VP_Night", ProfileName(lighting), phase + " profile");
                Assert.AreEqual(day ? "Day" : "Night", lighting.Scenario, phase + " scenario");
                Assert.AreEqual(day ? "Day" : "Night", PhaseLighting.LoadedScenario, phase + " probe scenario loaded");
                foreach (Light light in lighting.dayOnly) Assert.AreEqual(day, light.enabled, phase + ": " + light.name);
                foreach (Light light in lighting.nightOnly) Assert.AreEqual(!day, light.enabled, phase + ": " + light.name);
                Practical[] practicals = UnityEngine.Object.FindObjectsByType<Practical>(FindObjectsInactive.Exclude);
                Assert.IsTrue(practicals.Where(p => p.kind == Practical.Kind.ExitSign).All(p => p.Lit), phase + ": exit signs");
                Practical security = practicals.First(p => p.name == "Security Downlight Fitting");
                Assert.AreEqual(!day, security.Lit, phase + ": security downlight");
                Assert.AreEqual(phase != LevelPhase.Planning, PlayerCamera().enabled, phase + ": world camera");
            }
        }
        // ---- Probe data (the bake chain, TDD 8e.12) ----

        static Type CoreType(string name) => Type.GetType("UnityEngine.Rendering." + name + ", Unity.RenderPipelines.Core.Runtime");

        static object ReferenceVolume()
        {
            PropertyInfo instance = CoreType("ProbeReferenceVolume")?.GetProperty("instance", BindingFlags.Static | BindingFlags.Public);
            Assert.IsNotNull(instance, "ProbeReferenceVolume.instance not found");
            return instance.GetValue(null);
        }

        static List<string> ScenarioDataProblems(UnityEngine.Object set, params string[] scenarios)
        {
            Type pass = Type.GetType("DryRun.EditorTools.LightingPass, DryRun.Editor");
            MethodInfo check = pass?.GetMethod("ScenarioDataProblems", BindingFlags.Static | BindingFlags.Public);
            Assert.IsNotNull(check, "LightingPass.ScenarioDataProblems not found");
            return (List<string>)check.Invoke(null, new object[] { set, scenarios });
        }

        // The builder proves both scenarios before it reports success; this holds the generated level to the same check,
        // as the player loads it, and makes the check catch the fault of 28-11-2026: a scenario entry left without files
        // by a probe write the engine swallowed.
        [UnityTest]
        public IEnumerator Probe_Data_Of_Both_Scenarios_Is_On_Disk_And_Loads()
        {
            UnityEngine.Object set = null;
            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                yield return Load(phase);
                object volume = ReferenceVolume();
                set = volume.GetType().GetProperty("currentBakingSet").GetValue(volume) as UnityEngine.Object;
                Assert.IsNotNull(set, phase + ": no baking set loaded");
                Assert.AreEqual(phase == LevelPhase.Day ? "Day" : "Night", PhaseLighting.LoadedScenario, phase + ": probe scenario loaded");
                Assert.IsTrue((bool)volume.GetType().GetMethod("DataHasBeenLoaded").Invoke(volume, null), phase + ": no probe cells loaded");
                List<string> problems = ScenarioDataProblems(set, "Night", "Day");
                Assert.IsEmpty(problems, phase + ":\n" + string.Join("\n", problems));
            }

            // Control: the same set with its Night entry emptied, as the swallowed write leaves it.
            UnityEngine.Object broken = UnityEngine.Object.Instantiate(set);
            try
            {
                Type setType = CoreType("ProbeVolumeBakingSet");
                var entries = setType.GetField("scenarios", BindingFlags.Instance | BindingFlags.NonPublic)?.GetValue(broken) as IDictionary;
                Type info = setType.GetNestedType("PerScenarioDataInfo", BindingFlags.NonPublic | BindingFlags.Public);
                Assert.IsNotNull(entries, "ProbeVolumeBakingSet.scenarios not found");
                Assert.IsNotNull(info, "ProbeVolumeBakingSet.PerScenarioDataInfo not found");
                entries["Night"] = Activator.CreateInstance(info);
                List<string> problems = ScenarioDataProblems(broken, "Night", "Day");
                Assert.IsTrue(problems.Any(p => p.Contains("Night")), "The check missed the emptied Night entry:\n" + string.Join("\n", problems));
                Assert.IsFalse(problems.Any(p => p.Contains("Day")), "The check blamed Day:\n" + string.Join("\n", problems));
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(broken);
            }
        }

        // ---- Practicals ----

        static Practical Find(Practical.Kind kind) =>
            UnityEngine.Object.FindObjectsByType<Practical>(FindObjectsInactive.Exclude).First(p => p.kind == kind);

        static Dictionary<Practical, bool> LightState() =>
            UnityEngine.Object.FindObjectsByType<Practical>(FindObjectsInactive.Exclude).ToDictionary(p => p, p => p.Lit);

        [UnityTest]
        public IEnumerator Practicals_Follow_The_Alarm()
        {
            // Entry delay: the keypad LED blinks at 2 Hz (on 0.25 s, off 0.25 s).
            yield return Load(LevelPhase.Night);
            AlarmPanel panel = AlarmPanel.Instance;
            Assert.IsTrue(panel.IsSet, "Control: the panel is set at night");
            Practical keypad = Find(Practical.Kind.KeypadLed);
            Assert.IsTrue(keypad.Lit, "The keypad LED shows while the panel has power");
            Sensor entry = panel.Zones.First(z => z.entryRoute);
            panel.Report(entry, "test");
            Assert.Greater(panel.EntryDelayRemaining, 0f, "Control: the entry delay runs");
            int toggles = 0;
            bool was = keypad.Lit;
            for (int i = 0; i < 50; i++)
            {
                yield return null;
                if (keypad.Lit != was) toggles++;
                was = keypad.Lit;
            }

            Assert.That(toggles, Is.InRange(3, 5), "Keypad LED toggles in one second of entry delay (2 Hz blink)");

            // A silent alarm changes no light.
            yield return Load(LevelPhase.Night);
            Dictionary<Practical, bool> before = LightState();
            HeistState.Instance.RaiseAlarm(AlarmKind.Silent, "test", null);
            for (int i = 0; i < 30; i++)
            {
                yield return null;
                foreach (var pair in LightState())
                    Assert.AreEqual(before[pair.Key], pair.Value, "A silent alarm changed " + pair.Key.name);
            }

            // A loud alarm with power: the bell box strobe flashes.
            yield return Load(LevelPhase.Night);
            Practical strobe = Find(Practical.Kind.Strobe);
            Assert.IsFalse(strobe.Lit, "Control: the strobe is off before the alarm");
            HeistState.Instance.RaiseAlarm(AlarmKind.Loud, "test", null);
            bool flashed = false, dark = false;
            for (int i = 0; i < 30; i++)
            {
                yield return null;
                flashed |= strobe.Lit && strobe.lights[0].enabled;
                dark |= flashed && !strobe.Lit;
            }

            Assert.IsTrue(AlarmPanel.Instance.Sounding, "Control: the loud alarm sounds");
            Assert.IsTrue(flashed && dark, "The strobe flashes during a loud alarm");

            // Power cut: LEDs and the mains fittings go out; the battery-backed exit signs stay on.
            yield return Load(LevelPhase.Night);
            HeistState.Instance.SetPower(false);
            for (int i = 0; i < 3; i++) yield return null;
            foreach (Practical p in UnityEngine.Object.FindObjectsByType<Practical>(FindObjectsInactive.Exclude))
            {
                if (p.kind == Practical.Kind.ExitSign) Assert.IsTrue(p.Lit && p.lights.All(l => l.enabled), "Exit sign off with the power: " + p.name);
                else if (p.kind != Practical.Kind.PoliceBar) Assert.IsFalse(p.Lit, "Still lit with the power off: " + p.name);
            }
        }

        // ---- Beam cones ----

        [UnityTest]
        public IEnumerator Beam_Cone_Follows_The_Camera_Beam()
        {
            yield return Load(LevelPhase.Night);
            SecurityCamera watcher = UnityEngine.Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude)
                .First(c => c.name.Contains("Corridor"));
            watcher.sweep = 0f;
            yield return null;
            BeamCone cone = watcher.beam.GetComponent<BeamCone>();
            Assert.IsNotNull(cone, "The camera beam has no cone");
            // The first floor point along the beam where the camera sees a standing player's chest and eye.
            Vector3 head = watcher.head.position, forward = watcher.head.forward;
            Vector3 flat = Vector3.ProjectOnPlane(forward, Vector3.up).normalized;
            Vector3? stand = null;
            for (float d = 1f; d < watcher.range && stand == null; d += 0.25f)
            {
                Vector3 feet = new Vector3(head.x, 0.02f, head.z) + flat * d;
                if (Physics.CheckCapsule(feet + Vector3.up * 0.4f, feet + Vector3.up * 1.5f, 0.3f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore)) continue;
                if (Sight.CanSeePoint(head, forward, watcher.fov, watcher.range, feet + Vector3.up * 0.95f) &&
                    Sight.CanSeePoint(head, forward, watcher.fov, watcher.range, feet + Vector3.up * 1.65f)) stand = feet;
            }

            Assert.IsNotNull(stand, "Control: no free floor point in the camera's view");
            UnityEngine.Object.FindAnyObjectByType<FirstPersonController>().Teleport(stand.Value, 0f);

            bool seen = false;
            for (int i = 0; i < 60; i++)
            {
                yield return null;
                Assert.IsTrue(cone.Visible, "The cone shows while the beam is on");
                Assert.AreEqual(watcher.beam.color, cone.Color, "Cone colour differs from the beam in frame " + i);
                seen |= watcher.beam.color.r > 0.9f && watcher.beam.color.g < 0.3f;
            }

            Assert.IsTrue(seen, "Control: the camera never turned red with the player in its beam");
        }
        // ---- Light seal ----

        [UnityTest]
        public IEnumerator Every_Door_Has_A_Sealing_Frame()
        {
            yield return Load(LevelPhase.Night);
            GameObject framesObject = GameObject.Find("Level/Lighting/Door Frames");
            Assert.IsNotNull(framesObject, "No door frames");
            Transform frames = framesObject.transform;
            Door[] doors = GameObject.Find("Level/Doors").GetComponentsInChildren<Door>(true);
            Assert.Greater(doors.Length, 10, "Control: the doorway doors");
            foreach (Door door in doors)
            {
                Transform frame = frames.Find(door.name);
                Assert.IsNotNull(frame, door.name + " has no frame");
                Transform leaf = door.leaf.transform;
                Vector3 c = door.transform.InverseTransformPoint(leaf.position);
                Vector3 s = Quaternion.Inverse(door.transform.rotation) * leaf.rotation * leaf.lossyScale;
                var closed = new Bounds(c, new Vector3(Mathf.Abs(s.x), Mathf.Abs(s.y), Mathf.Abs(s.z)));
                foreach (string name in new[] { "Stop Hinge", "Stop Latch", "Stop Head" })
                {
                    Transform piece = frame.Find(name);
                    Renderer stop = piece != null ? piece.GetComponent<Renderer>() : null;
                    Assert.IsNotNull(stop, $"{door.name}: no {name}");
                    Vector3 a = door.transform.InverseTransformPoint(stop.bounds.min), b = door.transform.InverseTransformPoint(stop.bounds.max);
                    var local = new Bounds();
                    local.SetMinMax(Vector3.Min(a, b), Vector3.Max(a, b));
                    bool against = Mathf.Abs(local.min.z - closed.max.z) < 0.002f || Mathf.Abs(local.max.z - closed.min.z) < 0.002f;
                    Assert.IsTrue(against, $"{door.name}: {name} does not stand against the leaf face");
                    float overlap = name == "Stop Head"
                        ? Mathf.Min(local.max.y, closed.max.y) - Mathf.Max(local.min.y, closed.min.y)
                        : Mathf.Min(local.max.x, closed.max.x) - Mathf.Max(local.min.x, closed.min.x);
                    Assert.GreaterOrEqual(overlap, 0.0145f, $"{door.name}: {name} overlaps the leaf edge by {overlap * 1000f:0} mm");
                    Assert.IsNull(stop.GetComponent<Collider>(), $"{door.name}: {name} must not collide");
                }
            }
        }

        // ---- Post (ART_BIBLE 6; the test assembly reads the URP profile through reflection) ----

        static T Value<T>(object component, string field)
        {
            object parameter = component.GetType().GetField(field, BindingFlags.Public | BindingFlags.Instance)?.GetValue(component);
            Assert.IsNotNull(parameter, $"{component.GetType().Name}.{field} missing");
            return (T)parameter.GetType().GetProperty("value").GetValue(parameter);
        }

        static object Effect(UnityEngine.Object profile, string type)
        {
            var list = (IEnumerable)profile.GetType().GetField("components").GetValue(profile);
            foreach (object component in list)
                if (component.GetType().Name == type) return component;
            Assert.Fail($"{profile.name} has no {type}");
            return null;
        }

        static void InRange(float value, float min, float max, string what) => Assert.That(value, Is.InRange(min, max), what);

        [UnityTest]
        public IEnumerator Post_Values_Within_The_Art_Bible_Ranges()
        {
            yield return Load(LevelPhase.Night);
            PhaseLighting lighting = Lighting();
            foreach (bool day in new[] { true, false })
            {
                var profile = typeof(PhaseLighting).GetField(day ? "dayProfile" : "nightProfile").GetValue(lighting) as UnityEngine.Object;
                Assert.IsNotNull(profile, day ? "No day profile" : "No night profile");
                string p = profile.name;
                Assert.AreEqual("ACES", Value<object>(Effect(profile, "Tonemapping"), "mode").ToString(), p + " tonemapping");
                object colour = Effect(profile, "ColorAdjustments");
                if (day) InRange(Value<float>(colour, "postExposure"), -0.5f, 0.5f, p + " post exposure");
                else InRange(Value<float>(colour, "postExposure"), 1f, 2.5f, p + " post exposure");
                InRange(Value<float>(colour, "contrast"), 0f, 20f, p + " contrast");
                if (!day)
                {
                    InRange(Value<float>(colour, "saturation"), -25f, -10f, p + " saturation");
                    InRange(Value<float>(Effect(profile, "WhiteBalance"), "temperature"), -20f, -5f, p + " temperature");
                }

                InRange(Value<float>(Effect(profile, "Bloom"), "intensity"), 0f, 0.4f, p + " bloom");
                InRange(Value<float>(Effect(profile, "Vignette"), "intensity"), 0f, 0.35f, p + " vignette");
                InRange(Value<float>(Effect(profile, "FilmGrain"), "intensity"), 0f, 0.2f, p + " film grain");
                Assert.AreEqual(0f, Value<float>(Effect(profile, "MotionBlur"), "intensity"), p + " motion blur");
                Assert.AreEqual("Off", Value<object>(Effect(profile, "DepthOfField"), "mode").ToString(), p + " depth of field");
                Assert.AreEqual(0f, Value<float>(Effect(profile, "ChromaticAberration"), "intensity"), p + " chromatic aberration");
                Assert.AreEqual(0f, Value<float>(Effect(profile, "LensDistortion"), "intensity"), p + " lens distortion");
                Assert.AreEqual(0f, Value<float>(Effect(profile, "PaniniProjection"), "distance"), p + " panini");
            }
        }

        // ---- Emissive fittings (the emissive flag, TDD 8e.13) ----

        // The materials LightingPass.Emissive writes (Lighting/Generated), as the editor loads them in a launch after the
        // build: every one with a strength above zero, and the one that is off.
        static readonly string[] Emitting =
        {
            "M_Fitting_Warm", "M_Fitting_Batten", "M_Fitting_Display", "M_Exit_Green", "M_LED_Red", "M_LED_Amber",
            "M_Strobe_Orange", "M_Exit_Legend", "M_Exit_Figure",
        };

        const string NotEmitting = "M_Fitting_Off";

        static Material GeneratedMaterial(string name)
        {
            Type database = AppDomain.CurrentDomain.GetAssemblies().Select(a => a.GetType("UnityEditor.AssetDatabase")).FirstOrDefault(t => t != null);
            Assert.IsNotNull(database, "UnityEditor.AssetDatabase not found");
            MethodInfo load = database.GetMethod("LoadAssetAtPath", new[] { typeof(string), typeof(Type) });
            return load.Invoke(null, new object[] { "Assets/_Project/Lighting/Generated/" + name + ".mat", typeof(Material) }) as Material;
        }

        // URP derives _EMISSION from the global illumination flags whenever it validates a Lit material: EmissiveIsBlack
        // switches the keyword off on the next editor start after a build, and every later launch (tests, player build)
        // rendered dark lenses. The level build and this run are separate launches, so this sees what the player gets.
        [UnityTest]
        public IEnumerator Emissive_Fittings_Keep_Their_Emission_After_A_Restart()
        {
            yield return Load(LevelPhase.Night);
            var misses = new List<string>();
            foreach (string name in Emitting)
            {
                Material m = GeneratedMaterial(name);
                if (m == null) { misses.Add(name + ": not on disk (rebuild the level)"); continue; }
                Color e = m.GetColor("_EmissionColor");
                if (!m.IsKeywordEnabled("_EMISSION")) misses.Add($"{name}: _EMISSION off (GI flags {m.globalIlluminationFlags})");
                if (e.maxColorComponent < 0.1f) misses.Add($"{name}: emission colour {e} is black");
                if ((m.globalIlluminationFlags & MaterialGlobalIlluminationFlags.EmissiveIsBlack) != 0) misses.Add($"{name}: flagged EmissiveIsBlack");
            }

            Material off = GeneratedMaterial(NotEmitting);
            Assert.IsNotNull(off, NotEmitting + " not on disk (rebuild the level)");
            if (off.IsKeywordEnabled("_EMISSION")) misses.Add(NotEmitting + ": _EMISSION on");

            // Control: the lit security downlight shows one of these materials on its diffuser at night.
            Practical security = UnityEngine.Object.FindObjectsByType<Practical>(FindObjectsInactive.Exclude).First(p => p.name == "Security Downlight Fitting");
            Assert.IsTrue(security.Lit, "Control: the security downlight is lit at night");
            Assert.IsTrue(security.emitters.Length > 0 && security.emitters.All(r => r.sharedMaterials.Contains(security.onMaterial)), "Control: its diffusers show the lit material");
            Assert.AreEqual(GeneratedMaterial("M_Fitting_Warm"), security.onMaterial, "Control: the lit material is M_Fitting_Warm");
            Assert.IsEmpty(misses, string.Join("\n", misses));
        }
    }
}
