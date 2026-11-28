using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using DryRun.Art;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // Batch 04 in the level (docs/art-review/Batch04_SecurityFittings.md, round 2): the devices and fittings show the
    // state the game keeps. The power cut, the alarm and the dead camera are played through the Bot; the scene is the
    // rebuilt level.
    public class SecurityArtTests
    {
        static readonly Vector3 UtilityStand = new Vector3(9f, -2.58f, 11.3f);
        static readonly Vector3 FrontDoorStreet = new Vector3(5.3f, 0.02f, -1.3f);
        static readonly string[] Cameras = { "Camera Showroom", "Camera Corridor", "Camera Strong Room" };

        Bot bot;
        HeistState heist;

        [SetUp]
        public void SetUp() => Time.captureFramerate = 50;

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        IEnumerator Load(LevelPhase phase)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            heist = HeistState.Instance;
            yield return null;
            yield return null;
        }

        static Transform Level() => GameObject.Find("Level").transform;

        static void DisableGuard() => GameObject.Find("Level/Security/Guard").SetActive(false);

        IEnumerator Place(Vector3 position, float yaw)
        {
            bot.Player.Teleport(position, yaw);
            yield return bot.Wait(0.2f);
        }

        IEnumerator CutPower()
        {
            Collider box = GameObject.Find("Level/Basement/Props/Fuse Box").GetComponent<Collider>();
            yield return Place(UtilityStand, 90f);
            yield return bot.Interact(box);
            Assert.IsFalse(heist.PowerOn, "Control: interacting with the fuse box cuts the power");
        }

        // The practicals that switch a batch 04 model's emitter parts (every emitter of theirs is a model part).
        static List<Practical> ModelPracticals(params Practical.Kind[] kinds) =>
            UnityEngine.Object.FindObjectsByType<Practical>(FindObjectsInactive.Exclude)
                .Where(p => kinds.Contains(p.kind) && p.emitters != null && p.emitters.Length > 0 && p.emitters.All(IsModelPart)).ToList();

        static bool IsModelPart(Renderer r)
        {
            for (Transform t = r != null ? r.transform : null; t != null; t = t.parent)
                if (t.name.StartsWith("SM_Sec_", StringComparison.Ordinal) || t.name.StartsWith("SM_Fit_", StringComparison.Ordinal)) return true;
            return r != null && (r.name.StartsWith("Camera_", StringComparison.Ordinal));
        }

        static bool Shows(Renderer r, Material m) => m != null && r.sharedMaterials.Contains(m);

        static void AssertShowsLit(Practical p, bool lit, string why)
        {
            Material want = lit ? p.onMaterial : p.offMaterial;
            foreach (Renderer r in p.emitters)
                Assert.IsTrue(Shows(r, want), $"{p.name}: {r.name} shows {string.Join(",", r.sharedMaterials.Select(m => m != null ? m.name : "null"))}, want {(lit ? "lit" : "off")} {want.name} ({why})");
        }

        static FuseBoxPose Pose()
        {
            FuseBoxPose pose = GameObject.Find("Level/Basement/Props/Fuse Box").GetComponent<FuseBoxPose>();
            Assert.IsNotNull(pose, "The fuse box has no FuseBoxPose");
            Assert.AreEqual(3, pose.switches.Length, "Control: the main switch of LOD0, LOD1 and LOD2");
            return pose;
        }

        // The angle each part stands turned from its rest pose, for every LOD.
        static void AssertPose(FuseBoxPose pose, float door, float main, string why)
        {
            Assert.AreEqual(door, pose.DoorAngle, 0.5f, "door angle: " + why);
            Assert.AreEqual(main, pose.SwitchAngle, 0.5f, "switch angle: " + why);
            for (int i = 0; i < pose.doors.Length; i++)
                Assert.AreEqual(Mathf.Abs(door), Quaternion.Angle(pose.doorRest[i], pose.doors[i].localRotation), 0.5f, pose.doors[i].name + ": " + why);
            for (int i = 0; i < pose.switches.Length; i++)
                Assert.AreEqual(Mathf.Abs(main), Quaternion.Angle(pose.switchRest[i], pose.switches[i].localRotation), 0.5f, pose.switches[i].name + ": " + why);
        }

        static IEnumerator WaitUntil(Func<bool> done, float timeout, string what)
        {
            float elapsed = 0f;
            while (!done())
            {
                Assert.Less(elapsed, timeout, "Timed out waiting for " + what);
                elapsed += Time.deltaTime;
                yield return null;
            }
        }

        [UnityTest]
        public IEnumerator Cutting_The_Power_Turns_The_Switch_And_Darkens_Every_Mains_Fitting_And_The_Panel_Led()
        {
            yield return Load(LevelPhase.Night);
            DisableGuard();
            FuseBoxPose pose = Pose();
            List<Practical> mains = ModelPracticals(Practical.Kind.Mains);
            Assert.AreEqual(17, mains.Count, "Control: 6 downlights, the security downlight, 7 battens, 2 window profiles and the island strip");
            Practical panelLed = ModelPracticals(Practical.Kind.PanelLed).Single();
            Assert.AreEqual(3, panelLed.emitters.Length, "Control: the panel LED of each LOD");

            // Night with the power on: only the security downlight of the mains fittings is lit; switch at I, door shut.
            AssertPose(pose, 0f, 0f, "power on");
            foreach (Practical p in mains) AssertShowsLit(p, p.name == "Security Downlight Fitting", "night, power on");
            AssertShowsLit(panelLed, true, "power on");

            yield return CutPower();
            yield return bot.Wait(1.5f);
            AssertPose(pose, FuseBoxPose.DoorOpen, FuseBoxPose.SwitchCut, "after the cut: door open, switch at O");
            foreach (Practical p in mains) AssertShowsLit(p, false, "power cut");
            AssertShowsLit(panelLed, false, "power cut");
            Practical security = mains.Single(p => p.name == "Security Downlight Fitting");
            Assert.IsFalse(security.lights.Any(l => l.enabled), "The security downlight's spot goes out with its fitting");
        }

        [UnityTest]
        public IEnumerator The_Guards_Repair_Turns_The_Switch_Back_Shuts_The_Door_And_Relights_The_Fittings()
        {
            yield return Load(LevelPhase.Night);
            Guard guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            FuseBoxPose pose = Pose();
            Practical security = ModelPracticals(Practical.Kind.Mains).Single(p => p.name == "Security Downlight Fitting");
            Practical panelLed = ModelPracticals(Practical.Kind.PanelLed).Single();

            yield return CutPower();
            Assert.AreEqual(Guard.State.RestorePower, guard.Current, "Control: the guard goes to the fuse box");
            // Out of his way and out of every camera: the street, east of the shop front.
            yield return Place(new Vector3(12f, 0.02f, -5f), 0f);
            yield return WaitUntil(() => pose.SwitchAngle <= FuseBoxPose.SwitchCut + 0.5f, 3f, "the switch to reach O");
            yield return WaitUntil(() => heist.PowerOn, 150f, "the guard's repair");
            yield return bot.Wait(1.5f);
            AssertPose(pose, 0f, 0f, "after the repair: switch at I, door shut");
            AssertShowsLit(security, true, "after the repair");
            Assert.IsTrue(security.lights.All(l => l.enabled), "The security downlight's spot is back");
            AssertShowsLit(panelLed, true, "after the repair");
        }

        [UnityTest]
        public IEnumerator By_Day_The_Shop_Fittings_Are_Lit_And_The_Security_Downlight_Is_Not()
        {
            yield return Load(LevelPhase.Day);
            List<Practical> mains = ModelPracticals(Practical.Kind.Mains);
            Assert.AreEqual(17, mains.Count, "Control: the seventeen mains fittings");
            foreach (Practical p in mains) AssertShowsLit(p, p.name != "Security Downlight Fitting", "day, power on");
            AssertPose(Pose(), 0f, 0f, "day: the box is shut");
        }

        [UnityTest]
        public IEnumerator The_Bell_Box_Strobe_Follows_The_Alarm()
        {
            yield return Load(LevelPhase.Night);
            DisableGuard();
            TestWorld.UnlockAll();
            Practical strobe = ModelPracticals(Practical.Kind.Strobe).Single();
            Assert.AreEqual(3, strobe.emitters.Length, "Control: the strobe lens of each LOD");
            for (int i = 0; i < 25; i++)
            {
                yield return null;
                AssertShowsLit(strobe, false, "no alarm");
            }

            // The front door opened from the street trips Z1 (instant, loud).
            Door front = GameObject.Find("Level/Doors/Front Door").GetComponent<Door>();
            yield return Place(FrontDoorStreet, 0f);
            yield return bot.Interact(front.leaf);
            yield return WaitUntil(() => AlarmPanel.Instance.Sounding, 2f, "the loud alarm");
            bool lit = false, dark = false;
            for (int i = 0; i < 50; i++)
            {
                yield return null;
                bool on = strobe.emitters.All(r => Shows(r, strobe.onMaterial));
                bool off = strobe.emitters.All(r => Shows(r, strobe.offMaterial));
                Assert.IsTrue(on || off, "Every LOD's lens shows the same phase");
                Assert.AreEqual(strobe.Lit, on, "The lens shows the strobe's phase");
                lit |= on;
                dark |= lit && off;
            }

            Assert.IsTrue(lit && dark, "The lens flashes while the alarm sounds");
        }
        [UnityTest]
        public IEnumerator A_Dead_Camera_Shows_No_Status_Led()
        {
            yield return Load(LevelPhase.Night);
            DisableGuard();
            List<Practical> leds = ModelPracticals(Practical.Kind.CameraLed);
            Assert.AreEqual(3, leds.Count, "Control: one status LED per camera");
            foreach (Practical p in leds)
            {
                Assert.IsNotNull(p.securityCamera, p.name + ": no camera");
                Assert.AreEqual(3, p.emitters.Length, "Control: the LED of each LOD");
                AssertShowsLit(p, true, "live camera");
                foreach (Renderer r in p.emitters)
                    Assert.IsTrue(r.transform.IsChildOf(p.securityCamera.head), $"{r.name} does not turn with {p.securityCamera.name}'s head");
            }

            // A camera switched off is dead: only its own LED goes out.
            SecurityCamera off = leds[0].securityCamera;
            off.enabled = false;
            yield return null;
            yield return null;
            foreach (Practical p in leds) AssertShowsLit(p, p.securityCamera != off, "one camera disabled");
            off.enabled = true;
            yield return null;
            yield return null;
            AssertShowsLit(leds[0], true, "the camera back on");

            // The power cut kills every camera: beam off, LED dark.
            yield return CutPower();
            yield return null;
            foreach (Practical p in leds)
            {
                Assert.IsFalse(p.securityCamera.beam.enabled, "Control: the dead camera's beam is off");
                AssertShowsLit(p, false, "power cut");
            }
        }

        // How each model meets its support (model space, Unity axes as metrics.json gives them): the point on its mounting
        // face and the outward normal into the wall, ceiling or reveal. Written out on purpose.
        static readonly Dictionary<string, (Vector3 point, Vector3 normal)> Mounts = new Dictionary<string, (Vector3, Vector3)>
        {
            ["SM_Sec_FuseBox_A"] = (Vector3.zero, Vector3.back),
            ["SM_Sec_AlarmPanel_A"] = (Vector3.zero, Vector3.back),
            ["SM_Sec_Camera_A"] = (new Vector3(0f, 0.3f, 0f), Vector3.up),
            ["SM_Sec_GlassBreak_A"] = (Vector3.zero, Vector3.back),
            ["SM_Sec_BellBox_A"] = (Vector3.zero, Vector3.back),
            ["SM_Sec_Contact_Window_A"] = (Vector3.zero, Vector3.back),
            ["SM_Sec_Contact_HeavyDuty_A"] = (Vector3.zero, Vector3.back),
            ["SM_Fit_ExitSign_A"] = (Vector3.zero, Vector3.back),
            ["SM_Fit_Downlight_A"] = (Vector3.zero, Vector3.up),
            ["SM_Fit_Downlight_Security_A"] = (Vector3.zero, Vector3.up),
            ["SM_Fit_Batten_A"] = (Vector3.zero, Vector3.up),
            ["SM_Fit_LEDProfile_Window_A"] = (Vector3.zero, Vector3.up),
            ["SM_Fit_LEDStrip_Island_A"] = (Vector3.zero, Vector3.up),
        };

        const float Gap = 0.004f;   // a support within 4 mm behind the mounting face; nothing solid 4 mm in front of it

        // A fitting that lives inside a piece of furniture: the island strip hangs under the case's top profile, behind
        // its glass. The furniture's gameplay box (JewellerBuilder's "Display Island") encloses the whole case, so the
        // space in front of the strip is inside that box by design. For these the box is not an obstruction: the strip
        // must lie inside it, and anything else in front of its face is still a fault.
        static readonly Dictionary<string, string> Hosts = new Dictionary<string, string>
        {
            ["SM_Fit_LEDStrip_Island_A"] = "Display Island",
        };

        // What holds a model up: a collider of the building (not the device's own stand-in, which keeps its collider with
        // no renderer), or, where the support is another model with no collider (the island strip under batch 01's
        // profile), that model's mesh.
        static bool Solid(Vector3 p, Transform model, bool meshesToo, string host = null)
        {
            foreach (Collider c in Physics.OverlapSphere(p, 0.0015f, ~0, QueryTriggerInteraction.Ignore))
            {
                if (host != null && c.name == host) continue;
                if (c.GetComponent<MeshRenderer>() == null && c.bounds.size.magnitude < 1.2f && (c.bounds.center - model.position).magnitude < 0.6f) continue;
                if (c.transform.IsChildOf(model)) continue;
                return true;
            }

            if (!meshesToo) return false;
            foreach (MeshRenderer r in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude))
            {
                if (r.transform.IsChildOf(model) || !r.name.StartsWith("SM_", StringComparison.Ordinal)) continue;
                Bounds b = r.bounds;
                b.Expand(0.001f);
                if (b.Contains(p)) return true;
            }

            return false;
        }

        static bool InsideHost(Vector3 p, string host)
        {
            foreach (Collider c in Physics.OverlapSphere(p, 0.0015f, ~0, QueryTriggerInteraction.Ignore))
                if (c.name == host) return true;
            return false;
        }

        [UnityTest]
        public IEnumerator Every_Device_And_Fitting_Sits_On_Its_Wall_Or_Ceiling()
        {
            yield return Load(LevelPhase.Night);
            Physics.SyncTransforms();
            int checkedModels = 0;
            var faults = new List<string>();
            foreach (Transform t in Level().GetComponentsInChildren<Transform>(true))
            {
                if (!Mounts.TryGetValue(t.name, out var mount) || t.Find(t.name) == null || t.parent.name == t.name) continue;
                checkedModels++;
                Vector3 face = t.TransformPoint(mount.point), normal = t.TransformDirection(mount.normal);
                Hosts.TryGetValue(t.name, out string host);
                bool behind = Solid(face + normal * Gap, t, true, host);
                bool inFront = Solid(face - normal * Gap, t, false, host);
                if (host != null && !InsideHost(face, host)) faults.Add($"{t.name} at {t.position:F4} is not inside its host {host}: face at {face:F4}");
                if (!behind) faults.Add($"{t.name} at {t.position:F4} floats: nothing within {Gap * 1000f:0} mm behind its face at {face:F4} (towards {normal:F2})");
                if (inFront) faults.Add($"{t.name} at {t.position:F4} sinks: solid {Gap * 1000f:0} mm in front of its face at {face:F4}");
            }

            Assert.AreEqual(30, checkedModels, "Control: 1 fuse box, 1 panel, 3 cameras, 2 glass-breaks, 1 bell box, 2 contacts, 3 exit signs, 7 downlights, 7 battens, 2 profiles, 1 strip");
            Assert.IsEmpty(faults, string.Join("\n", faults));
        }

        static Material ArtMaterial(string name)
        {
            Type t = Type.GetType("DryRun.EditorTools.MaterialLibrary, DryRun.Editor");
            Assert.IsNotNull(t, "Editor type MaterialLibrary not found");
            var m = (Material)t.GetMethod("Load", BindingFlags.Public | BindingFlags.Static).Invoke(null, new object[] { name });
            Assert.IsNotNull(m, "No art material M_" + name);
            return m;
        }

        // The wear ruling (review round 2): the batch 04 classes take dust as a tint, the light paint classes also darken
        // where polished; every material batch 08 and 08b shipped keeps both at 0, so it renders as before.
        [Test]
        public void Wear_Ruling_Opts_In_Only_The_Batch_04_Classes()
        {
            foreach (string light in new[] { "Paint_Enclosure_Grey", "Plastic_White_Aged" })
            {
                Material m = ArtMaterial(light);
                Assert.AreEqual(1f, m.GetFloat("_WearDustTint"), light);
                Assert.AreEqual(0.1f, m.GetFloat("_WearPolishDarken"), 1e-4f, light);
            }

            foreach (string other in new[] { "Plastic_Red", "Sign_Yellow" })
            {
                Assert.AreEqual(1f, ArtMaterial(other).GetFloat("_WearDustTint"), other);
                Assert.AreEqual(0f, ArtMaterial(other).GetFloat("_WearPolishDarken"), other);
            }

            foreach (string batch08 in new[] { "Gear_Stainless_Brushed", "Gear_Plastic_Dark", "Gear_Plastic_White", "Tool_Steel_Dark", "Paint_Tool_Black_Worn",
                         "Rubber_Grip", "Fabric_Nylon", "Fabric_Ballistic", "Nylon_Webbing", "Card_PVC" })
            {
                Material m = ArtMaterial(batch08);
                Assert.AreEqual("DryRun/Wear Lit", m.shader.name, batch08);
                Assert.AreEqual(0f, m.GetFloat("_WearDustTint"), batch08 + " must keep the batch 08 dust");
                Assert.AreEqual(0f, m.GetFloat("_WearPolishDarken"), batch08 + " must keep the batch 08 polish");
            }
        }

        // Review B5 and round 2: only the legend is on the exit sign's practical; the running man stays white and the
        // charge LED green, both always lit; the legend's emission keeps its face green under the night exposure.
        [UnityTest]
        public IEnumerator Exit_Signs_Keep_A_Green_Legend_And_A_White_Figure()
        {
            yield return Load(LevelPhase.Night);
            yield return CutPower();
            yield return null;
            List<Practical> signs = ModelPracticals(Practical.Kind.ExitSign);
            Assert.AreEqual(3, signs.Count, "Control: front, back and stair door");
            foreach (Practical p in signs)
            {
                Assert.IsTrue(p.Lit, p.name + " is battery-backed");
                Assert.IsTrue(p.emitters.All(r => r.name.StartsWith("ExitSign_Legend", StringComparison.Ordinal) && !r.name.Contains("Figure")),
                    p.name + ": only the legend is on the practical");
                AssertShowsLit(p, true, "power cut");
                Color e = p.onMaterial.GetColor("_EmissionColor");
                Assert.Greater(e.g, 2.5f * e.r, p.name + ": the legend emits green");
                Assert.Less(e.g * 4f, 6f, p.name + ": legend emission x4 (night +2 stops) under the clip the review saw at x4");
                Assert.IsTrue(p.transform.parent.GetComponentsInChildren<Transform>().Any(t => t.name == "SM_Fit_ExitSign_A"), "Control: the sign's model");
            }

            foreach (Renderer figure in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude).Where(r => r.name.StartsWith("ExitSign_Legend_Figure", StringComparison.Ordinal)))
            {
                Material m = figure.sharedMaterial;
                Color e = m.GetColor("_EmissionColor");
                Assert.IsTrue(m.IsKeywordEnabled("_EMISSION") && e.r > 0.5f && Mathf.Abs(e.r - e.g) < 0.3f * e.g, figure.name + ": a white lit figure");
            }
        }
    }
}