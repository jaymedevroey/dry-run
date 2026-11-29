using System.Collections;
using System.IO;
using System.Text;
using DryRun.Gear;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // Capture tool for the held view, not a check: the player's own view at 1920 x 1080 (the world camera with its stack)
    // with the arms (TDD 8e.14), by night and by day in the built level at the real targets: each tool at rest facing its
    // target, and in use at 0, 50 and 100 % and after (lock pick and crowbar at the back door's lock and latch edge, drill
    // at the safe, cutter at the basement pane), with the stance camera. Writes Builds/Snapshots/held/*.png,
    // held-capture.txt (per image: the share of the screen the held tool and the arms cover, the tool's box, the HUD zones
    // it touches, its nearest point, the arms' sRGB mean, 10th and 99th percentile, the stance and the work correction)
    // and held-light.txt (the held-view fill and probe, for the Blender renders).
    //   Unity -runTests -testPlatform PlayMode -testFilter DryRun.Tests.HeldGearCapture
    [Explicit("Capture tool: run on its own with -testFilter DryRun.Tests.HeldGearCapture")]
    public class HeldGearCapture
    {
        const int Width = 1920, Height = 1080;
        static readonly float[] DayFills = { 0.2f, 0.5f, 1.0f, 1.5f };
        static readonly ToolId[] Tools = { ToolId.LockPick, ToolId.Crowbar, ToolId.Drill, ToolId.GlassCutter };
        static readonly Vector3 WellStand = new Vector3(7f, 0.02f, 14.6f);
        const string GrateHandle = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";

        string folder;
        readonly StringBuilder log = new StringBuilder();
        Bot bot;
        Inventory inventory;
        Interactor interactor;
        HeldGearView view;
        GearPresenter gear;
        StanceView stance;

        [UnityTest, Timeout(3600000)]
        public IEnumerator Capture()
        {
            folder = Path.GetFullPath("Builds/Snapshots/held");
            Directory.CreateDirectory(folder);
            Time.captureFramerate = 50;
            HeldGearView.Off = false;
            GearPresenter.Off = false;
            log.AppendLine("image | tool covered % | box x0,y0-x1,y1 (px, top-left) | crosshair | prompt | slots | nearest m | tool sRGB mean, p10, p99 | arms covered % | arms sRGB mean, p10, p99 | glove (arms inside the hands' boxes) sRGB mean, p10, p99 | probe | tool in hands | raised | work | progress | stance weight | correction m, deg | world drill, cutter");

            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                string p = phase == LevelPhase.Night ? "night" : "day";
                yield return Load(phase);
                Door back = GameObject.Find("Level/Doors/Back Door").GetComponent<Door>();
                HeldGearView.DoorPoints(back, back.Lock.outsidePoint + Vector3.up * 1.6f, out Vector3 keyway, out Vector3 gap, out Vector3 normal);
                Safe safe = Object.FindAnyObjectByType<Safe>();
                Mount scar = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
                Collider handle = GameObject.Find(GrateHandle).GetComponent<Collider>();

                // Rest, facing each tool's own target.
                foreach (ToolId tool in Tools)
                {
                    inventory.SetLoadout(new[] { tool });
                    if (tool == ToolId.Drill) { Stand(scar.Point + scar.Normal * 1.0f, -scar.Normal); bot.LookAt(scar.Point + Vector3.up * 0.2f); }
                    else if (tool == ToolId.GlassCutter) { bot.Player.Teleport(WellStand, 180f); bot.LookAt(handle.bounds.center + Vector3.up * 0.3f); }
                    else { Stand(keyway + normal * 0.85f, -normal); bot.LookAt(keyway + Vector3.up * 0.25f); }
                    for (int i = 0; i < 40; i++) yield return null;
                    Shot($"{p}-{tool}-rest");
                    // The same without the held-view fill, for the review (Batch11 change 18).
                    view.Fill.enabled = false;
                    Shot($"{p}-{tool}-rest-nofill");
                    view.Fill.enabled = true;
                    // By day at each candidate fill, in the game's own light and exposure (integrator's ruling of 29-11-2026:
                    // day glove mean 30 to 45 sRGB, 10th percentile 15 or more).
                    if (phase == LevelPhase.Day)
                    {
                        foreach (float f in DayFills)
                        {
                            view.Fill.intensity = f;
                            Shot(Inv($"{p}-{tool}-rest-fill{Mathf.RoundToInt(f * 100f):000}"));
                        }

                        view.Fill.intensity = HeldGearView.FillDay;
                    }
                }

                // Empty hands: nothing held (Empty_Rest puts the hands below the frame).
                inventory.SetLoadout(new ToolId[0]);
                Stand(keyway + normal * 0.85f, -normal);
                bot.LookAt(keyway + Vector3.up * 0.25f);
                for (int i = 0; i < 40; i++) yield return null;
                Shot($"{p}-Empty-rest");

                // The day visit allows no tool hold (the shop is open; Recon): work is shot by night only.
                if (phase == LevelPhase.Day) continue;

                yield return Use(ToolId.LockPick, $"{p}-backdoor", () => { Stand(keyway + normal * 0.45f, -normal); bot.LookAt(keyway); });
                yield return Load(phase);   // the pick opened the back door; the scene's objects are new
                back = GameObject.Find("Level/Doors/Back Door").GetComponent<Door>();
                HeldGearView.DoorPoints(back, back.Lock.outsidePoint + Vector3.up * 1.6f, out keyway, out gap, out normal);
                safe = Object.FindAnyObjectByType<Safe>();
                scar = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
                handle = GameObject.Find(GrateHandle).GetComponent<Collider>();
                yield return Use(ToolId.Crowbar, $"{p}-backdoor", () => { Stand(gap + normal * 0.45f, -normal); bot.LookAt(keyway); });
                yield return Use(ToolId.Drill, $"{p}-safe", () => { Stand(scar.Point + scar.Normal * 1.0f, -scar.Normal); bot.LookAt(scar.Point); });
                yield return Use(ToolId.GlassCutter, $"{p}-window", () => { bot.Player.Teleport(WellStand, 180f); bot.LookAt(handle.bounds.center); },
                    () => { if (gear.CutterShown) bot.LookAt(Vector3.Lerp(handle.ClosestPoint(gear.CutMount.Point), handle.bounds.center, 0.15f)); });
                // The same with the well grate lifted (ruling W: the stance camera is no longer stopped by it).
                yield return Load(phase);
                Door grate = GameObject.Find(GrateHandle).GetComponentInParent<Door>();
                if (grate != null) grate.Open(WellStand + Vector3.up * 1.6f);
                for (int i = 0; i < 60; i++) yield return null;
                handle = GameObject.Find(GrateHandle).GetComponent<Collider>();
                Transform pane = GameObject.Find("Level/Traversals/Basement Window").transform;
                yield return Use(ToolId.GlassCutter, $"{p}-window-open", () => { bot.Player.Teleport(WellStand, 180f); bot.LookAt(gear.CutterShown ? gear.CutMount.Point : pane.position); },
                    () => { if (gear.CutterShown) bot.LookAt(gear.CutMount.Point); });
            }

            File.WriteAllText(Path.Combine(folder, "held-capture.txt"), log.ToString());
            File.WriteAllText(Path.Combine(folder, "held-light.txt"), string.Concat(
                Inv($"Held-view fill (HeldGearView): spot light, {HeldGearView.FillAt.x:0.00}, {HeldGearView.FillAt.y:0.00}, {HeldGearView.FillAt.z:0.00} m from the eye (camera space: x right, y up, z forward), aimed forward and 35 deg down\n") +
                Inv($"colour 4000 K (Light.color {HeldGearView.FillColour.r:0.000}, {HeldGearView.FillColour.g:0.000}, {HeldGearView.FillColour.b:0.000}), range {HeldGearView.FillRange} m, spot angle {HeldGearView.FillAngle} deg, no shadows\n") +
                Inv($"intensity (URP) night {HeldGearView.FillNight}, day {HeldGearView.FillDay}; lights only the held layer (rendering layer {HeldGearView.LitLayer})\n") +
                Inv($"Held reflection probe: realtime, box {HeldGearView.ProbeBox.x} x {HeldGearView.ProbeBox.y} x {HeldGearView.ProbeBox.z} m centred {HeldGearView.ProbeCentre.x}, {HeldGearView.ProbeCentre.y}, {HeldGearView.ProbeCentre.z} m from the eye, {HeldGearView.ProbeSize} px cubemap rendered from the eye (custom probe), re-rendered on a room change or every {HeldGearView.ProbeStep} m\n") +
                "Exposure: the phase's volume (ART_BIBLE 6: post exposure day 0.0, night +2.0, ACES)\n"));
            Debug.Log("[DryRun] Held gear capture: " + folder + "\n" + log);
            Time.captureFramerate = 0;
        }

        // Control for the glove's value: at each day rest, where the right hand is, a sphere with the arms' own material
        // (M_Player_Arms_A) and one with a flat dark Lit grey (sRGB 56, the glove's texture mean; smoothness 0.14), each once
        // as the level draws its objects (default layer and rendering layer, shadows received) and once as the held view
        // draws the arms (held layer, rendering layer LitLayer only, no shadows), at fill 0 and 0.2. Writes
        // Builds/Snapshots/held/glove-control.txt (sRGB luma mean, p10, p99 of the sphere's pixels).
        [UnityTest, Timeout(1200000)]
        public IEnumerator Glove_Control()
        {
            folder = Path.GetFullPath("Builds/Snapshots/held");
            Directory.CreateDirectory(folder);
            Time.captureFramerate = 50;
            HeldGearView.Off = false;
            GearPresenter.Off = false;
            var report = new StringBuilder("rest | sphere | drawn as | fill | sRGB mean, p10, p99 (px)\n");
            foreach (LevelPhase phase in new[] { LevelPhase.Day, LevelPhase.Night })
            {
                yield return Load(phase);
                Door back = GameObject.Find("Level/Doors/Back Door").GetComponent<Door>();
                HeldGearView.DoorPoints(back, back.Lock.outsidePoint + Vector3.up * 1.6f, out Vector3 keyway, out Vector3 _, out Vector3 normal);
                Safe safe = Object.FindAnyObjectByType<Safe>();
                Mount scar = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
                Collider handle = GameObject.Find(GrateHandle).GetComponent<Collider>();
                Material arms = null, grey = null;
                foreach (ToolId tool in Tools)
                {
                    inventory.SetLoadout(new[] { tool });
                    if (tool == ToolId.Drill) { Stand(scar.Point + scar.Normal * 1.0f, -scar.Normal); bot.LookAt(scar.Point + Vector3.up * 0.2f); }
                    else if (tool == ToolId.GlassCutter) { bot.Player.Teleport(WellStand, 180f); bot.LookAt(handle.bounds.center + Vector3.up * 0.3f); }
                    else { Stand(keyway + normal * 0.85f, -normal); bot.LookAt(keyway + Vector3.up * 0.25f); }
                    for (int i = 0; i < 40; i++) yield return null;
                    if (arms == null)
                    {
                        arms = view.ArmsRenderers[0].sharedMaterial;
                        grey = new Material(arms.shader) { name = "Control Grey" };
                        grey.SetColor("_BaseColor", new Color(0.22f, 0.22f, 0.22f, 1f));   // sRGB 56
                        grey.SetFloat("_Smoothness", 0.14f);
                        grey.SetFloat("_Metallic", 0f);
                    }

                    Camera cam = bot.Player.cameraPivot.GetComponent<Camera>();
                    Transform hand = ArmsRig.Find(view.Arms, ArmsRig.RightHand);
                    // The hand's place, seen through the world camera's own projection at the same direction from the eye.
                    Vector3 local = cam.transform.InverseTransformPoint(hand.position);
                    Vector3 at = cam.transform.TransformPoint(local.normalized * 0.45f);
                    report.Append(Inv($"{phase}-{tool} | arms glove now | held | {view.Fill.intensity:0.0} | {MeasureArms(cam, Render(cam))}\n"));
                    Transform shown = view.Rig.Find("Held " + tool);
                    view.Arms.gameObject.SetActive(false);
                    if (shown != null) shown.gameObject.SetActive(false);
                    foreach ((string name, Material material) in new[] { ("arms material", arms), ("flat grey 56", grey) })
                        foreach (bool held in new[] { false, true })
                            foreach (float fill in new[] { 0f, 0.2f })
                            {
                                var sphere = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                                Object.Destroy(sphere.GetComponent<Collider>());
                                sphere.transform.position = at;
                                sphere.transform.localScale = Vector3.one * 0.09f;
                                var r = sphere.GetComponent<MeshRenderer>();
                                r.sharedMaterial = material;
                                if (held)
                                {
                                    sphere.layer = HeldGearView.Layer;
                                    r.renderingLayerMask = HeldGearView.LitMask;
                                    r.receiveShadows = false;
                                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                                }

                                view.Fill.enabled = true;
                                view.Fill.intensity = fill;
                                yield return null;
                                Color32[] picture = Render(cam);
                                report.Append(Inv($"{phase}-{tool} | {name} | {(held ? "held" : "level")} | {fill:0.0} | {MeasureObject(cam, picture, sphere)}\n"));
                                Object.Destroy(sphere);
                                yield return null;
                            }

                    view.Arms.gameObject.SetActive(true);
                    if (shown != null) shown.gameObject.SetActive(true);
                    view.Fill.intensity = phase == LevelPhase.Day ? HeldGearView.FillDay : HeldGearView.FillNight;
                }

                Object.Destroy(grey);
            }

            File.WriteAllText(Path.Combine(folder, "glove-control.txt"), report.ToString());
            Debug.Log("[DryRun] Glove control:\n" + report);
            Time.captureFramerate = 0;
        }

        // An object's pixels in a picture: the stack over a flat background with and without it.
        static string MeasureObject(Camera cam, Color32[] picture, GameObject o)
        {
            int mask = cam.cullingMask;
            CameraClearFlags flags = cam.clearFlags;
            Color background = cam.backgroundColor;
            cam.cullingMask = 1 << o.layer;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(1f, 0f, 1f);
            Color32[] with = Render(cam);
            o.SetActive(false);
            Color32[] without = Render(cam);
            o.SetActive(true);
            cam.cullingMask = mask;
            cam.clearFlags = flags;
            cam.backgroundColor = background;
            var luma = new System.Collections.Generic.List<float>();
            for (int i = 0; i < with.Length; i++)
            {
                Color32 a = with[i], b = without[i];
                if (Mathf.Abs(a.r - b.r) + Mathf.Abs(a.g - b.g) + Mathf.Abs(a.b - b.b) < 12) continue;
                Color32 c = picture[i];
                luma.Add(0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b);
            }

            return Tone(luma);
        }

        static string Inv(System.FormattableString f) => System.FormattableString.Invariant(f);

        IEnumerator Load(LevelPhase phase)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = bot.Player.GetComponent<Inventory>();
            interactor = bot.Player.GetComponent<Interactor>();
            view = HeldGearView.Of(bot.Player);
            gear = GearPresenter.Of(bot.Player);
            stance = StanceView.Of(bot.Player);
            GameObject security = GameObject.Find("Level/Security");
            if (security != null) security.SetActive(false);
            for (int i = 0; i < 200; i++) yield return null;   // the eye adaptation settles
        }

        void Stand(Vector3 at, Vector3 facing)
        {
            Assert.IsTrue(Physics.Raycast(at + Vector3.up * 0.8f, Vector3.down, out RaycastHit floor, 4f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore), $"No floor at {at}");
            at.y = floor.point.y + 0.02f;
            bot.Player.Teleport(at, Mathf.Atan2(facing.x, facing.z) * Mathf.Rad2Deg);
        }

        IEnumerator Use(ToolId tool, string place, System.Action stand, System.Action frame = null)
        {
            inventory.SetLoadout(new[] { tool });
            stand();
            for (int i = 0; i < 40; i++) yield return null;
            Shot($"{place}-{tool}-use000-before");
            bot.Input.frame.interactHeld = true;
            yield return null;
            yield return null;
            if (!interactor.IsHolding) Debug.LogWarning($"[DryRun] Held gear capture: no hold for {tool} at {place} (current {interactor.Current})");
            frame?.Invoke();
            for (int i = 0; i < 18; i++) yield return null;   // the tool has reached the work (0.22 s), the view the stance (0.30 s)
            if (!interactor.IsHolding) Debug.LogWarning($"[DryRun] Held gear capture: hold lost for {tool} at {place}");
            Shot($"{place}-{tool}-use000");
            while (interactor.IsHolding && interactor.HoldProgress < 0.5f) yield return null;
            Shot($"{place}-{tool}-use050");
            float last = 0f;
            while (interactor.IsHolding && interactor.HoldProgress >= last && interactor.HoldProgress < 0.995f)
            {
                last = interactor.HoldProgress;
                Component c = interactor.Current as Component;
                Lock l = c != null ? c.GetComponentInParent<Lock>() : null;
                float seconds = l != null ? l.SecondsWith(inventory.Equipped) : 8f;
                if (seconds > 0f && interactor.HoldProgress + 1.5f * Time.deltaTime / seconds >= 1f) break;
                yield return null;
            }

            Shot($"{place}-{tool}-use100");
            bot.Input.frame.interactHeld = false;
            for (int i = 0; i < 30; i++) yield return null;
            Shot($"{place}-{tool}-use-after");
        }

        void Shot(string name)
        {
            Camera cam = bot.Player.cameraPivot.GetComponent<Camera>();
            Color32[] picture = Render(cam);
            var image = new Texture2D(Width, Height, TextureFormat.RGBA32, false);
            image.SetPixels32(picture);
            image.Apply(false);
            File.WriteAllBytes(Path.Combine(folder, name + ".png"), image.EncodeToPNG());
            Object.Destroy(image);
            if (stance != null && stance.HasStance)
                Debug.Log(Inv($"[DryRun] Held gear capture {name}: target {stance.Target:F3}, stance eye {stance.StanceEye:F3}, view {stance.ViewPosition:F3}, clamped {stance.Clamped}, blocked {stance.Blocked}, real eye {bot.Player.EyePosition:F3}"));
            string arms = MeasureArms(cam, picture) + (view.Probe != null ? $" | probe {(view.ProbeRendered ? "rendered" : "none")}" : "");
            log.AppendLine(System.FormattableString.Invariant($"{name} | {Measure(cam)} | {arms}") + System.FormattableString.Invariant($" | {view.InHands?.ToString() ?? "none"} | {view.Raised:0.00} | {view.Work:0.00} | {(interactor.IsHolding ? interactor.HoldProgress : 0f):0.000} | {(stance != null ? stance.Weight : 0f):0.00} | {(view.WorkMeasured ? (view.HeldEndPixel - view.WorkTargetPixel).magnitude : -1f):0.0} px, {(view.WorkMeasured ? (view.WorldPointPixel - view.WorkTargetPixel).magnitude : -1f):0.0} px | {gear.DrillShown}, {gear.CutterShown}"));
        }

        static Vector3[] Corners(Bounds b)
        {
            var c = new Vector3[8];
            for (int k = 0; k < 8; k++) c[k] = b.center + Vector3.Scale(b.extents, new Vector3((k & 1) == 0 ? -1 : 1, (k & 2) == 0 ? -1 : 1, (k & 4) == 0 ? -1 : 1));
            return c;
        }

        static Color32[] Render(Camera cam)
        {
            var target = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            RenderTexture previous = cam.targetTexture, active = RenderTexture.active;
            cam.targetTexture = target;
            cam.Render();
            cam.targetTexture = previous;
            RenderTexture.active = target;
            var read = new Texture2D(Width, Height, TextureFormat.RGBA32, false);
            read.ReadPixels(new Rect(0, 0, Width, Height), 0, 0);
            read.Apply(false);
            RenderTexture.active = active;
            Color32[] pixels = read.GetPixels32();
            Object.Destroy(read);
            target.Release();
            Object.Destroy(target);
            return pixels;
        }

        // The arms' pixels (the stack over a flat background with and without the arms) and their sRGB luma in the shot.
        string MeasureArms(Camera cam, Color32[] picture)
        {
            Transform arms = view.Arms;
            if (arms == null || !arms.gameObject.activeInHierarchy) return "0.00 | -";
            int mask = cam.cullingMask;
            CameraClearFlags flags = cam.clearFlags;
            Color background = cam.backgroundColor;
            cam.cullingMask = 0;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(1f, 0f, 1f);
            Color32[] with = Render(cam);
            arms.gameObject.SetActive(false);
            Color32[] without = Render(cam);
            arms.gameObject.SetActive(true);
            cam.cullingMask = mask;
            cam.clearFlags = flags;
            cam.backgroundColor = background;
            // The glove: the arms' pixels inside the box of each hand's joints (30 px round it), the sleeve left out.
            var hands = new System.Collections.Generic.List<RectInt>();
            foreach (string bone in new[] { ArmsRig.RightHand, ArmsRig.LeftHand })
            {
                Transform hand = ArmsRig.Find(arms, bone);
                if (hand == null) continue;
                float x0 = float.MaxValue, y0 = float.MaxValue, x1 = float.MinValue, y1 = float.MinValue;
                foreach (Transform t in hand.GetComponentsInChildren<Transform>(true))
                {
                    Vector3 v = view.ViewCamera.WorldToViewportPoint(t.position);
                    if (v.z <= 0f) continue;
                    float x = v.x * Width, y = (1f - v.y) * Height;
                    x0 = Mathf.Min(x0, x); x1 = Mathf.Max(x1, x); y0 = Mathf.Min(y0, y); y1 = Mathf.Max(y1, y);
                }

                if (x1 >= x0) hands.Add(new RectInt(Mathf.FloorToInt(x0 - 30f), Mathf.FloorToInt(y0 - 30f), Mathf.CeilToInt(x1 - x0 + 60f), Mathf.CeilToInt(y1 - y0 + 60f)));
            }

            var luma = new System.Collections.Generic.List<float>();
            var glove = new System.Collections.Generic.List<float>();
            for (int i = 0; i < with.Length; i++)
            {
                Color32 a = with[i], b = without[i];
                if (Mathf.Abs(a.r - b.r) + Mathf.Abs(a.g - b.g) + Mathf.Abs(a.b - b.b) < 12) continue;
                Color32 c = picture[i];
                float l = 0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b;
                luma.Add(l);
                var px = new Vector2Int(i % Width, Height - 1 - i / Width);
                foreach (RectInt h in hands)
                    if (h.Contains(px)) { glove.Add(l); break; }
            }

            if (luma.Count == 0) return "0.00 | - | glove -";
            return System.FormattableString.Invariant($"{100f * luma.Count / (Width * Height):0.00} | {Tone(luma)} | glove {Tone(glove)}");
        }

        // Mean, 10th and 99th percentile of sRGB luma values, and their count.
        static string Tone(System.Collections.Generic.List<float> luma)
        {
            if (luma.Count == 0) return "-";
            luma.Sort();
            float mean = 0f;
            foreach (float l in luma) mean += l;
            return System.FormattableString.Invariant($"{mean / luma.Count:0}, {luma[luma.Count / 10]:0}, {luma[luma.Count * 99 / 100]:0} ({luma.Count} px)");
        }

        // The held tool's pixels: the stack rendered over a flat background with and without the tool drawn.
        string Measure(Camera cam)
        {
            Transform shown = view.InHands.HasValue && view.Rig != null ? view.Rig.Find("Held " + view.InHands.Value) : null;
            if (shown == null) return "0.00 | - | no | no | no | - | -";
            int mask = cam.cullingMask;
            CameraClearFlags flags = cam.clearFlags;
            Color background = cam.backgroundColor;
            cam.cullingMask = 0;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(1f, 0f, 1f);
            Color32[] with = Render(cam);
            shown.gameObject.SetActive(false);
            Color32[] without = Render(cam);
            shown.gameObject.SetActive(true);
            cam.cullingMask = mask;
            cam.clearFlags = flags;
            cam.backgroundColor = background;

            int count = 0, x0 = Width, y0 = Height, x1 = -1, y1 = -1;
            var luma = new System.Collections.Generic.List<float>();
            Color32[] picture = Render(cam);
            bool crosshair = false, prompt = false, slots = false;
            for (int i = 0; i < with.Length; i++)
            {
                Color32 a = with[i], b = without[i];
                if (Mathf.Abs(a.r - b.r) + Mathf.Abs(a.g - b.g) + Mathf.Abs(a.b - b.b) < 12) continue;
                count++;
                Color32 seen = picture[i];
                luma.Add(0.2126f * seen.r + 0.7152f * seen.g + 0.0722f * seen.b);
                int x = i % Width, y = Height - 1 - i / Width;
                x0 = Mathf.Min(x0, x); x1 = Mathf.Max(x1, x); y0 = Mathf.Min(y0, y); y1 = Mathf.Max(y1, y);
                if ((x - 960) * (x - 960) + (y - 540) * (y - 540) <= 24 * 24) crosshair = true;
                if (x >= 700 && x <= 1220 && y >= 560 && y <= 665) prompt = true;
                if (x >= 620 && x <= 1300 && y >= 958 && y <= 1010) slots = true;   // four 160 px cells, 8 px gaps, centred at y 984
            }

            // Nearest vertex to the eye inside the view (the near plane is at 0.02 m); a mesh that is not readable counts
            // its box corners instead.
            float nearest = float.MaxValue;
            Camera viewCam = view.ViewCamera;
            foreach (MeshFilter f in shown.GetComponentsInChildren<MeshFilter>())
            {
                if (f.sharedMesh == null || !f.GetComponent<Renderer>().enabled) continue;
                Vector3[] points = f.sharedMesh.isReadable ? f.sharedMesh.vertices : Corners(f.sharedMesh.bounds);
                foreach (Vector3 p in points)
                {
                    Vector3 v = viewCam.WorldToViewportPoint(f.transform.TransformPoint(p));
                    if (v.x < 0f || v.x > 1f || v.y < 0f || v.y > 1f) continue;
                    nearest = Mathf.Min(nearest, v.z);
                }
            }

            if (nearest == float.MaxValue) nearest = -1f;
            string box = count > 0 ? $"{x0},{y0}-{x1},{y1}" : "-";
            string tone = "-";
            if (luma.Count > 0)
            {
                luma.Sort();
                float mean = 0f;
                foreach (float l in luma) mean += l;
                tone = System.FormattableString.Invariant($"{mean / luma.Count:0}, {luma[luma.Count / 10]:0}, {luma[luma.Count * 99 / 100]:0}");
            }

            return System.FormattableString.Invariant($"{100f * count / (Width * Height):0.00} | {box} | {(crosshair ? "YES" : "no")} | {(prompt ? "YES" : "no")} | {(slots ? "YES" : "no")} | {nearest:0.000} | {tone}");
        }
    }
}
