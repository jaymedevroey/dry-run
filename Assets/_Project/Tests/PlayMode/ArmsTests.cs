using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Gear;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // The joint-limit guard of the arms import (TDD 8e.14.5): from round 2 a wrist outside metrics.json's joint_limits is a
    // build problem. Proved on the delivered export (passes), on hand-written poses just inside and just outside each limit,
    // and on the delivered export with one wrist bent past its limit.
    public class ArmsJointLimitTests
    {
        const string Metrics = "Art/Export/Batch11_FirstPersonArms/metrics.json";

        static string[] Problems(string json)
        {
            System.Type pass = System.Type.GetType("DryRun.EditorTools.ArmsPass, DryRun.Editor");
            Assert.IsNotNull(pass, "Control: the arms import (editor assembly)");
            return (string[])pass.GetMethod("JointProblems").Invoke(null, new object[] { json });
        }

        static string Pose(int round, string side, string flexion, string deviation) =>
            "{\"round\": " + round + ", \"joint_limits\": {\"wrist\": {\"flexion\": 70.0, \"extension\": 65.0, \"ulnar\": 30.0, \"radial\": 20.0}}, " +
            "\"poses\": {\"Crowbar_Rest\": {\"hands\": {\"notes\": \"x\", \"" + side + "\": {\"wrist_flexion_deg\": " + flexion + ", \"wrist_deviation_deg\": " + deviation + "}}}}}";

        [Test]
        public void A_Wrist_Outside_The_Joint_Limits_Fails_The_Build()
        {
            string delivered = System.IO.File.ReadAllText(Metrics);
            Assert.IsEmpty(Problems(delivered), "The delivered export breaks a joint limit");

            // Signs as the export writes them: flexion negative, ulnar negative on the right and positive on the left.
            Assert.IsEmpty(Problems(Pose(2, "_R", "-69.5", "-29.5")), "Control: a right wrist inside flexion and ulnar");
            Assert.IsEmpty(Problems(Pose(2, "_L", "64.5", "-19.5")), "Control: a left wrist inside extension and radial");
            Assert.IsNotEmpty(Problems(Pose(2, "_R", "-70.5", "0.0")), "Flexion 70.5 over 70 builds");
            Assert.IsNotEmpty(Problems(Pose(2, "_R", "65.5", "0.0")), "Extension 65.5 over 65 builds");
            Assert.IsNotEmpty(Problems(Pose(2, "_R", "0.0", "-30.5")), "Right ulnar 30.5 over 30 builds");
            Assert.IsNotEmpty(Problems(Pose(2, "_R", "0.0", "20.5")), "Right radial 20.5 over 20 builds");
            Assert.IsNotEmpty(Problems(Pose(2, "_L", "0.0", "30.5")), "Left ulnar 30.5 over 30 builds");
            Assert.IsEmpty(Problems(Pose(1, "_R", "-80.0", "0.0")), "Round 1 is reported only, never failed");

            // The delivered export with the crowbar's rest wrist bent 10 deg further (69.1 to 79.1 deg flexion).
            const string wrist = "\"wrist_flexion_deg\": -69.1";
            Assert.IsTrue(delivered.Contains(wrist), "Control: the crowbar rest wrist in the export");
            string[] bad = Problems(delivered.Replace(wrist, "\"wrist_flexion_deg\": -79.1"));
            Assert.IsNotEmpty(bad, "A wrist bent past its limit in the export builds");
            Assert.IsTrue(bad.Any(p => p.Contains("Crowbar_Rest") && p.Contains("flexion 79.1")), "The problem names the pose and the joint: " + string.Join("; ", bad));

            // Whatever the export publishes: a joint_check row outside its own bounds, and a row inside its bounds but
            // outside a joint_limits entry that names its joint (round 3's shoulder flexion), fail; a comfort band reports.
            Assert.IsNotEmpty(Problems(Rows("{\"wrist\": {\"flexion\": 70.0}}", "UpperArm_R shoulder flexion", "101.0", "0.0", "100.0")), "A row outside its own bounds builds");
            Assert.IsEmpty(Problems(Rows("{\"shoulder_flexion\": [0.0, 100.0]}", "UpperArm_R shoulder flexion", "99.0", "0.0", "130.0")), "Control: a row inside a published limit");
            Assert.IsNotEmpty(Problems(Rows("{\"shoulder_flexion\": [0.0, 90.0]}", "UpperArm_R shoulder flexion", "99.0", "0.0", "130.0")), "A row over a published shoulder limit builds");
            Assert.IsEmpty(Problems(Rows("{\"comfort\": {\"shoulder_flexion\": [0.0, 60.0]}}", "UpperArm_R shoulder flexion", "99.0", "0.0", "130.0")), "A comfort band fails the build");
        }

        static string Rows(string limits, string joint, string angle, string low, string high) =>
            "{\"round\": 3, \"joint_limits\": " + limits + ", \"joint_check\": {\"rows\": [{\"action\": \"Crowbar_Work\", \"joint\": \"" + joint +
            "\", \"angle\": " + angle + ", \"low\": " + low + ", \"high\": " + high + "}]}, \"poses\": {}}";
    }

    // The player's first-person arms (TDD 8e.14) on the built level, played through the Bot's scripted input: hands on
    // every held tool at rest and at work, the tool in its socket, nothing of the arms seen by another camera or by sight,
    // the stance camera there and back (also when a hold is cut short), no joint moved by the game, and the rest framing of
    // the rulings.
    public class ArmsTests
    {
        static readonly Vector3 WellStand = new Vector3(7f, 0.02f, 14.6f);
        const string GrateHandle = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";
        static readonly ToolId[] Tools = { ToolId.LockPick, ToolId.Crowbar, ToolId.Drill, ToolId.GlassCutter };

        Bot bot;
        Inventory inventory;
        Interactor interactor;
        GearPresenter gear;
        HeldGearView view;
        StanceView stance;
        Camera world;
        bool wasOff, wasGearOff;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            wasOff = HeldGearView.Off;
            wasGearOff = GearPresenter.Off;
            HeldGearView.Off = false;
            GearPresenter.Off = false;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = bot.Player.GetComponent<Inventory>();
            interactor = bot.Player.GetComponent<Interactor>();
            gear = GearPresenter.Of(bot.Player);
            view = HeldGearView.Of(bot.Player);
            stance = StanceView.Of(bot.Player);
            world = bot.Player.cameraPivot.GetComponent<Camera>();
            GameObject.Find("Level/Security").SetActive(false);
            yield return null;
            Assert.IsNotNull(stance, "Control: the stance view is a player part");
            Assert.IsNotNull(GearKit.Instance != null ? GearKit.Instance.arms : null, "Control: the level's gear kit carries the arms (rebuild the level)");
        }

        [TearDown]
        public void TearDown()
        {
            HeldGearView.Off = wasOff;
            GearPresenter.Off = wasGearOff;
            Time.captureFramerate = 0;
        }

        // ---- Hands ----

        [UnityTest, Timeout(180000)]
        public IEnumerator Every_Tool_Has_Hands_At_Rest_And_At_Work()
        {
            foreach (ToolId tool in Tools)
            {
                inventory.SetLoadout(new[] { tool });
                yield return Stand(tool);
                AssertHands(tool, "rest", false);
                yield return Hold(tool);
                AssertHands(tool, "work", true);
                bot.Input.frame.interactHeld = false;
                yield return bot.Wait(0.5f);
                AssertHands(tool, "back at rest", false);
                yield return Reload();
            }
        }

        [UnityTest, Timeout(180000)]
        public IEnumerator The_Tool_Sits_In_Its_Socket()
        {
            foreach (ToolId tool in Tools)
            {
                inventory.SetLoadout(new[] { tool });
                yield return Stand(tool);
                AssertInSocket(tool, 0, "rest");
                yield return Hold(tool);
                Assert.AreEqual(1f, view.Work, 1e-4f, $"Control: {tool} at work");
                Assert.AreEqual(tool, view.InHands, $"{tool}: at work the tool is in the hands (ruling W)");
                AssertInSocket(tool, 0, "work");
                if (tool == ToolId.LockPick) AssertInSocket(tool, 1, "work");
                for (int i = 0; view.Part(tool, i) != null; i++)
                    Debug.Log($"[DryRun] Arms tests: {tool} part {i}: grip at the export's work transform to the work clip's socket {view.WorkTransformGap(tool, i) * 1000f:0} mm; the transform alone draws the working end at {view.WorkTransformEndPixel(tool, i)} (target {view.ArmsData.For(tool).workPixel})");
                if (tool != ToolId.LockPick && tool != ToolId.Crowbar)
                {
                    // W4: the held drill's carriage and capstan, the held cutter's arm, follow the hold's progress.
                    yield return bot.Wait(0.5f);
                    float progress = interactor.HoldProgress;
                    Assert.Greater(progress, 0f, $"Control: {tool}'s hold progresses");
                    if (tool == ToolId.Drill)
                    {
                        Assert.AreEqual(progress * DrillRig.Stroke, view.HeldDrill.Carriage.Slid, 2e-3f, "The held drill's carriage is fed by the progress");
                        Assert.Greater(view.HeldDrill.Capstan.Turned, 1f, "The held drill's capstan turns with the progress");
                    }
                    else Assert.AreEqual(Mathf.Min(progress * 360f, 360f - progress * 360f), view.HeldCutter.Arm.Turned, 2f, "The held cutter's arm sweeps with the progress");
                    Debug.Log($"[DryRun] Arms tests: {tool} held rig at progress {progress:0.000}: {(tool == ToolId.Drill ? $"carriage {view.HeldDrill.Carriage.Slid * 1000f:0.0} mm, capstan {view.HeldDrill.Capstan.Turned:0.0} deg" : $"arm {view.HeldCutter.Arm.Turned:0.0} deg")}; world rig hidden from the player's camera {view.WorldRigHidden}");
                    Assert.IsTrue(view.WorldRigHidden, $"{tool}: the world rig is not drawn for the player while the held tool works");
                    bot.Input.frame.interactHeld = false;
                    yield return Reload();
                    continue;
                }

                // The interim rake and lever (no _Work_Loop / _Work_Progress clip yet) move the hand, and the tool goes with it.
                Vector3 before = view.Socket(true).position;
                yield return bot.Wait(0.5f);
                Assert.Greater(Vector3.Distance(before, view.Socket(true).position), 1e-4f, $"Control: {tool}'s hand moves while it works");
                AssertInSocket(tool, 0, "work, later");
                bot.Input.frame.interactHeld = false;
                yield return Reload();
            }
        }

        // ---- Not seen ----

        [UnityTest]
        public IEnumerator Nothing_Of_The_Arms_Is_Seen_By_World_Cameras_Or_Sight()
        {
            inventory.SetLoadout(new[] { ToolId.Crowbar });
            yield return bot.Wait(0.7f);
            Assert.IsTrue(view.ArmsShown, "Control: the arms are drawn");
            Assert.IsNotEmpty(view.ArmsRenderers);
            foreach (Transform t in view.Arms.GetComponentsInChildren<Transform>(true))
                Assert.AreEqual(HeldGearView.Layer, t.gameObject.layer, $"{t.name} is not on the held layer");
            Assert.IsEmpty(view.Arms.GetComponentsInChildren<Collider>(true).Select(c => c.name), "An arm has a collider: sight and reach would see it");
            Assert.IsTrue(view.ArmsRenderers.All(r => r.shadowCastingMode == ShadowCastingMode.Off), "An arm casts a shadow");
            Assert.AreEqual(0, world.cullingMask & (1 << HeldGearView.Layer), "The world camera draws the held layer");
            Assert.AreEqual(HeldGearView.LitMask, view.ArmsRenderers.Aggregate(0u, (m, r) => m | r.renderingLayerMask), "The arms take light only on the held rendering layer");

            // Sight is physics: a ray through the hands from the front hits nothing of the player.
            Transform hand = ArmsRig.Find(view.Arms, ArmsRig.RightHand);
            Vector3 front = hand.position + bot.Player.cameraPivot.forward * 2f;
            Assert.IsFalse(Physics.Linecast(front, hand.position, out RaycastHit hit, ~0, QueryTriggerInteraction.Collide) && hit.collider.gameObject.layer == HeldGearView.Layer,
                "A watcher's line to the hand stops on the held layer");

            // Another camera at the eye with every layer: the same picture with and without the arms.
            var probe = new GameObject("Test Camera").AddComponent<Camera>();
            probe.transform.SetPositionAndRotation(world.transform.position, world.transform.rotation);
            probe.fieldOfView = world.fieldOfView;
            probe.cullingMask = ~0;
            probe.enabled = false;
            Color[] with = StandPoints.Render(probe, 96, 54);
            view.Arms.gameObject.SetActive(false);
            Color[] without = StandPoints.Render(probe, 96, 54);
            view.Arms.gameObject.SetActive(true);
            Object.Destroy(probe.gameObject);
            float worst = 0f;
            for (int i = 0; i < with.Length; i++) worst = Mathf.Max(worst, Mathf.Abs(StandPoints.Luminance(with[i]) - StandPoints.Luminance(without[i])));
            Assert.Less(worst, 1e-3f, "Another camera sees the arms");
        }

        // ---- Stance ----

        [UnityTest, Timeout(180000)]
        public IEnumerator The_Stance_Camera_Reaches_Each_Stance_And_Returns()
        {
            foreach (ToolId tool in Tools)
            {
                inventory.SetLoadout(new[] { tool });
                yield return Stand(tool);
                Vector3 eye = bot.Player.EyePosition;
                Pose home = Rendered();
                Assert.Less(Vector3.Distance(home.position, eye), 1e-4f, $"{tool}: before the hold the view is the eye");

                yield return Hold(tool);
                Assert.AreEqual(tool, stance.Tool, $"Control: {tool}'s stance");
                Assert.AreEqual(1f, stance.Weight, 1e-4f, $"{tool}: the stance is reached in {StanceView.InSeconds} s");
                Pose seen = Rendered();
                Assert.Less(Vector3.Distance(bot.Player.EyePosition, eye), 0.02f, $"{tool}: the body's eye moved with the view: sight would see the stance");
                Assert.Less(Vector3.Distance(bot.Player.cameraPivot.position, eye), 0.02f, $"{tool}: the camera pivot is left moved outside the render");
                if (stance.Blocked)
                {
                    // Stopped by geometry on the way (the closed well grate): clear of it, turned so the work point is on
                    // the work target's pixel from there.
                    Assert.IsFalse(Physics.CheckSphere(seen.position, 0.04f, ~((1 << PlayerFactory.PlayerLayer) | (1 << HeldGearView.Layer)), QueryTriggerInteraction.Ignore),
                        $"{tool}: the view stopped inside geometry");
                    Debug.Log($"[DryRun] Arms tests: {tool} stance blocked at {seen.position} (stance {stance.StanceEye})");
                }
                else
                {
                    Assert.Less(Vector3.Distance(seen.position, stance.StanceEye), 0.02f, $"{tool}: the view renders {Vector3.Distance(seen.position, stance.StanceEye):0.000} m off the stance");
                    Assert.Less(Quaternion.Angle(seen.rotation, stance.StanceRotation), 2f, $"{tool}: the view renders turned off the stance");
                    ArmsStance s = view.ArmsData.For(tool).stance;
                    Assert.AreEqual(s.eyeHeight, seen.position.y - Floor(seen.position, stance.Target.y), 0.02f, $"{tool}: eye height over the floor");
                    Vector3 flat = Vector3.ProjectOnPlane(seen.position - stance.Target, Vector3.up);
                    Assert.AreEqual(Mathf.Sqrt(s.distance * s.distance + s.side * s.side), flat.magnitude, 0.02f, $"{tool}: distance from the target in plan");
                }

                // Ruling W: the world camera puts the world's work point on the work target's pixel.
                Vector2 px = StanceView.Pixel(seen.rotation, seen.position, stance.Target, Mathf.Tan(world.fieldOfView * 0.5f * Mathf.Deg2Rad), 16f / 9f);
                Vector2 want = view.ArmsData.For(tool).workPixel;
                Debug.Log($"[DryRun] Arms tests: {tool} stance aim: work point at {px} px, target {want}, {(px - want).magnitude:0.0} px off (solve {stance.AimErrorPx:0.00} px), pitch {Pitch(seen.rotation):0.0} deg");
                Assert.Less((px - want).magnitude, PixelMatch, $"{tool}: the world's work point is {(px - want).magnitude:0} px from the work target");

                bot.Input.frame.interactHeld = false;
                yield return bot.Wait(StanceView.OutSeconds + 0.15f);
                Assert.AreEqual(0f, stance.Weight, 1e-4f, $"{tool}: the view is back");
                Pose back = Rendered();
                Assert.Less(Vector3.Distance(back.position, bot.Player.EyePosition), 1e-4f, $"{tool}: the view renders from the eye again");
                yield return Reload();
            }
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator An_Interrupted_Hold_Restores_The_Camera()
        {
            // Cut short by looking away: the hold ends, the view comes back.
            inventory.SetLoadout(new[] { ToolId.LockPick });
            yield return Stand(ToolId.LockPick);
            yield return Hold(ToolId.LockPick);
            Assert.AreEqual(1f, stance.Weight, 1e-4f, "Control: at the stance");
            bot.Player.SetLook(bot.Player.Yaw + 120f, 0f);
            yield return null;
            yield return null;
            Assert.IsFalse(interactor.IsHolding, "Control: looking away ends the hold");
            yield return bot.Wait(StanceView.OutSeconds + 0.05f);
            Assert.AreEqual(0f, stance.Weight, 1e-4f, "Looked away: the view is not back");
            Assert.Less(Vector3.Distance(Rendered().position, bot.Player.EyePosition), 1e-4f, "Looked away: the view renders off the eye");

            // Cut short by a teleport (caught, a traversal): home at once.
            yield return Stand(ToolId.LockPick);
            yield return Hold(ToolId.LockPick);
            Assert.AreEqual(1f, stance.Weight, 1e-4f, "Control: at the stance again");
            bot.Player.Teleport(new Vector3(4.5f, 0.02f, 2.6f), 0f);
            yield return null;
            yield return null;
            Assert.AreEqual(0f, stance.Weight, 1e-4f, "Teleported: the view did not snap home");
            Assert.Less(Vector3.Distance(Rendered().position, bot.Player.EyePosition), 1e-4f, "Teleported: the view renders off the eye");
            bot.Input.frame.interactHeld = false;
        }

        // ---- Joints ----

        [UnityTest, Timeout(180000)]
        public IEnumerator Unity_Rotates_No_Joint()
        {
            GameObject copy = null;
            try
            {
                foreach (ToolId tool in new[] { ToolId.LockPick, ToolId.Crowbar, ToolId.Drill, ToolId.GlassCutter })
                {
                    ArmsRig data = GearKit.Instance.arms.GetComponent<ArmsRig>();
                    if (copy != null) Object.Destroy(copy);
                    copy = Object.Instantiate(GearKit.Instance.arms, new Vector3(0f, -50f, 0f), Quaternion.identity);
                    ArmsRig reference = copy.GetComponent<ArmsRig>();
                    inventory.SetLoadout(new[] { tool });
                    yield return Stand(tool);
                    bot.Input.frame.move = new Vector2(0.6f, 0.4f);   // bob and sway on: the procedural layer is busy
                    bot.Input.frame.look = new Vector2(6f, -3f);
                    yield return bot.Wait(0.3f);
                    bot.Input.frame.move = Vector2.zero;
                    bot.Input.frame.look = Vector2.zero;
                    yield return null;
                    AssertJoints(reference, data.For(tool).rest, $"{tool} at rest");
                    if (tool != ToolId.LockPick && tool != ToolId.Crowbar) continue;
                    yield return Stand(tool);
                    yield return Hold(tool);
                    AssertJoints(reference, data.For(tool).work, $"{tool} at work");
                    bot.Input.frame.interactHeld = false;
                    yield return Reload();
                }
            }
            finally
            {
                if (copy != null) Object.Destroy(copy);
            }
        }

        // ---- Framing ----

        // Framing (TDD 8e.14.4, integrator's ruling of 29-11-2026), at 1920 x 1080 and at the field of view the held view
        // draws with (55 deg at rest; at work it is the world camera's, the tool meets the world there).
        //   Rest, looking level: the tool's identifying part (below) 40 px or more inside every edge; the gripping hand
        //   readable as a hand holding it (its knuckles and the thumb's middle joint in the frame); wrist and forearm may be
        //   cut by the bottom or right edge; the centre of the screen clear (nothing of the hand or the tool over the
        //   crosshair and the interaction prompt: x 700 to 1220, y 500 to 665 px). A rest the data marks
        //   out_of_frame_when_level must instead be wholly out of the frame (none is, round 3 ruling).
        //   Work, at the stance: fingers, thumb and the working end 40 px or more inside every edge; each forearm enters
        //   from the bottom edge or its own bottom corner (the lowest quarter of its own side's edge).
        public const float EdgeMargin = 40f;
        public static readonly Rect Centre = Rect.MinMaxRect(700f, 500f, 1220f, 665f);

        // The part a player recognises the tool by, as a marker of the held model: the pick's hook, the crowbar's claw, the
        // drill's carry handle (the top of the drill), the cutter's cup.
        static readonly Dictionary<ToolId, string> Identifying = new Dictionary<ToolId, string>
        {
            [ToolId.LockPick] = "Use_Point_HookShort", [ToolId.Crowbar] = "Use_Point_Claw", [ToolId.Drill] = "Grip_L", [ToolId.GlassCutter] = "Use_Point",
        };

        static float Margin(Vector2 px) => Mathf.Min(Mathf.Min(px.x, 1920f - px.x), Mathf.Min(px.y, 1080f - px.y));

        [UnityTest, Timeout(120000)]
        public IEnumerator Rest_Framing_Holds_The_Rulings()
        {
            var failures = new List<string>();
            foreach (ToolId tool in Tools)
            {
                inventory.SetLoadout(new[] { tool });
                bot.Player.SetLook(bot.Player.Yaw, 0f);
                yield return bot.Wait(0.6f);
                Assert.AreEqual(tool, view.InHands, $"Control: {tool} in the hands");
                Assert.AreEqual(HeldGearView.ViewFov, view.ViewCamera.fieldOfView, 0.01f, "Control: the rest is drawn at the held view's field of view");
                bool outOfFrame = view.ArmsData.For(tool).restOutOfFrame;
                Transform marker = GearPart.Find(view.Rig.Find("Held " + tool), Identifying[tool]);
                Assert.IsNotNull(marker, $"Control: {tool}'s {Identifying[tool]}");
                Vector2 id = Screen1080(marker.position);
                List<(string name, Vector2 px)> hand = Fingers(true), parts = Parts(tool), ends = Ends(tool);
                var knuckles = hand.Where(h => h.name.EndsWith("_01_R") && !h.name.StartsWith("Thumb") || h.name == "Thumb_02_R").ToList();
                var outside = knuckles.Where(k => Margin(k.px) < 0f).Select(k => k.name).ToList();
                var inCentre = hand.Concat(parts).Concat(ends).Where(p => Centre.Contains(p.px)).Select(p => p.name).ToList();
                Debug.Log($"[DryRun] Arms tests: {tool} rest: {Identifying[tool]} at {id} ({Margin(id):0} px from the edge), knuckles out of the frame: {(outside.Count > 0 ? string.Join(", ", outside) : "none")}, in the centre: {(inCentre.Count > 0 ? string.Join(", ", inCentre) : "nothing")}, out of frame when level: {outOfFrame}");
                if (outOfFrame)
                {
                    var seen = hand.Concat(parts).Concat(ends).Where(p => Margin(p.px) >= 0f).Select(p => p.name).ToList();
                    if (seen.Count > 0) failures.Add($"{tool}: marked out of frame when level, but {string.Join(", ", seen)} is in the frame");
                    continue;
                }

                if (Margin(id) < EdgeMargin) failures.Add($"{tool}: its {Identifying[tool]} is {Margin(id):0} px from the edge (at least {EdgeMargin:0})");
                if (outside.Count > 0) failures.Add($"{tool}: the gripping hand's {string.Join(", ", outside)} out of the frame");
                if (inCentre.Count > 0) failures.Add($"{tool}: {string.Join(", ", inCentre)} in the centre of the frame");
            }

            Assert.IsEmpty(failures, "Rest framing: " + string.Join("; ", failures));
        }

        [UnityTest, Timeout(180000)]
        public IEnumerator Work_Framing_Holds_The_Rulings()
        {
            var failures = new List<string>();
            foreach (ToolId tool in Tools)
            {
                inventory.SetLoadout(new[] { tool });
                yield return Stand(tool);
                yield return Hold(tool);
                yield return bot.Wait(0.2f);
                Assert.AreEqual(1f, view.Work, 1e-3f, $"Control: {tool} at work");
                var points = Fingers(true).Concat(Fingers(false)).ToList();
                points.AddRange(WorkingEnds(tool));
                float margin = float.MaxValue;
                string nearest = null;
                foreach ((string name, Vector2 px) in points)
                    if (Margin(px) < margin) { margin = Margin(px); nearest = name; }
                Assert.AreEqual(HeldGearView.ViewFov, view.ViewCamera.fieldOfView, 0.01f, $"{tool}: the work frame is drawn at the held view's field of view (ruling W)");
                string entryR = ForearmEntry(true), entryL = ForearmEntry(false);
                string upperR = UpperArmSeen(true), upperL = UpperArmSeen(false);
                Debug.Log($"[DryRun] Arms tests: {tool} work: nearest edge {margin:0} px ({nearest}); forearms enter R {entryR}, L {entryL}; upper arms R {upperR ?? "out"}, L {upperL ?? "out"}");
                if (margin < EdgeMargin) failures.Add($"{tool}: {nearest} is {margin:0} px from the edge (at least {EdgeMargin:0})");
                if (!entryR.StartsWith("ok")) failures.Add($"{tool}: the right forearm {entryR}");
                if (!entryL.StartsWith("ok")) failures.Add($"{tool}: the left forearm {entryL}");
                if (upperR != null) failures.Add($"{tool}: right {upperR}");
                if (upperL != null) failures.Add($"{tool}: left {upperL}");
                bot.Input.frame.interactHeld = false;
                yield return Reload();
            }

            Assert.IsEmpty(failures, "Work framing: " + string.Join("; ", failures));
        }

        // The upper arm, its shoulder end (where the mesh is open) and the clavicle must be out of the frame at work: what is
        // in it, or null.
        string UpperArmSeen(bool right)
        {
            string s = right ? "_R" : "_L";
            foreach (string bone in new[] { "UpperArm" + s, "Clavicle" + s })
            {
                Transform t = ArmsRig.Find(view.Arms, bone);
                if (t == null) continue;
                if (world.transform.InverseTransformPoint(t.position).z <= 0.02f) continue;
                Vector2 px = Screen1080(t.position);
                if (Margin(px) >= 0f) return $"{bone} is in the frame at ({px.x:0}, {px.y:0})";
            }

            return null;
        }

        // Where a forearm (wrist to elbow) crosses the frame's border, going from the wrist toward the elbow: "ok ..." on the
        // bottom edge in its own half (right: x 960 or more) or in its own side's lowest quarter, else what it does.
        string ForearmEntry(bool right)
        {
            Transform hand = ArmsRig.Find(view.Arms, right ? ArmsRig.RightHand : ArmsRig.LeftHand);
            Transform elbow = ArmsRig.Find(view.Arms, right ? "LowerArm_R" : "LowerArm_L");
            Vector3 w = world.transform.InverseTransformPoint(hand.position), e = world.transform.InverseTransformPoint(elbow.position);
            if (e.z < 0.03f) e = w + (e - w) * Mathf.Clamp01((w.z - 0.03f) / Mathf.Max(1e-4f, w.z - e.z));   // cut at the near plane
            Vector2 a = Screen1080(world.transform.TransformPoint(w)), b = Screen1080(world.transform.TransformPoint(e));
            if (Margin(a) < 0f) return $"has its wrist out of the frame at {a}";
            if (Margin(b) >= 0f) return $"does not enter from an edge: the elbow is in the frame at {b}";
            float t = 1f;
            Vector2 d = b - a;
            if (d.x > 0f) t = Mathf.Min(t, (1920f - a.x) / d.x);
            if (d.x < 0f) t = Mathf.Min(t, -a.x / d.x);
            if (d.y > 0f) t = Mathf.Min(t, (1080f - a.y) / d.y);
            if (d.y < 0f) t = Mathf.Min(t, -a.y / d.y);
            Vector2 at = a + d * t;
            bool bottom = at.y >= 1079f && (right ? at.x >= 960f : at.x <= 960f);
            bool corner = at.y >= 1080f * 0.75f && (right ? at.x >= 1919f : at.x <= 1f);
            return (bottom || corner ? "ok at " : "enters from ") + $"({at.x:0}, {at.y:0})";
        }

        // The working end at work as the view renders it: the held part's (pick, crowbar), or the world rig's use point (drill
        // bit, cutter head).
        List<(string, Vector2)> WorkingEnds(ToolId tool)
        {
            // Ruling W: every tool works in the hands; the drill's and the cutter's working end is their Use_Point.
            return new List<(string, Vector2)> { ($"{tool} working end", Rendered1080(view.WorkingEnd(tool, 0))) };
        }

        // ---- Ruling W: the picture and the world agree ----

        public const float PixelMatch = 12f;

        // During a hold the held tool's working end (held camera, 55 deg) and the world's work point (world camera as the
        // view renders it) are both on the work target's pixel, within 12 px, at progress 0 and later in the hold.
        [UnityTest, Timeout(180000)]
        public IEnumerator The_Working_End_And_The_Work_Point_Meet_On_The_Target()
        {
            var failures = new List<string>();
            foreach (ToolId tool in Tools)
            {
                inventory.SetLoadout(new[] { tool });
                yield return Stand(tool);
                yield return Hold(tool);
                yield return bot.Wait(0.2f);
                Assert.IsTrue(view.WorkMeasured, $"Control: {tool} at work, measured");
                Vector2 want = view.WorkTargetPixel;
                Assert.AreEqual(view.ArmsData.For(tool).workPixel, want, $"Control: {tool}'s target is the export's");
                // The test's own projection of the world point agrees with the view's.
                Vector2 mine = RenderedWorld1080(stance.Target);
                Assert.Less((mine - view.WorldPointPixel).magnitude, 1f, $"Control: {tool} world point projection");
                float held = (view.HeldEndPixel - want).magnitude, worldPx = (view.WorldPointPixel - want).magnitude;
                Debug.Log($"[DryRun] Arms tests: {tool} screen match: held end {view.HeldEndPixel} ({held:0.0} px), world point {view.WorldPointPixel} ({worldPx:0.0} px), target {want}, progress {interactor.HoldProgress:0.00}");
                if (held > PixelMatch) failures.Add($"{tool}: the held working end is {held:0} px from the target");
                if (worldPx > PixelMatch) failures.Add($"{tool}: the world's work point is {worldPx:0} px from the target");
                bot.Input.frame.interactHeld = false;
                yield return Reload();
            }

            Assert.IsEmpty(failures, "Screen-space match: " + string.Join("; ", failures));
        }

        // A world point on the 1920 x 1080 frame the world camera renders (the stance's view when it is moved), at its own
        // field of view.
        Vector2 RenderedWorld1080(Vector3 point)
        {
            Pose v = stance != null && stance.Weight > 0f ? new Pose(stance.ViewPosition, stance.ViewRotation) : new Pose(world.transform.position, world.transform.rotation);
            return StanceView.Pixel(v.rotation, v.position, point, Mathf.Tan(world.fieldOfView * 0.5f * Mathf.Deg2Rad), 16f / 9f);
        }

        // A world point on the 1920 x 1080 frame the view renders (the stance's view when it is moved).
        Vector2 Rendered1080(Vector3 point)
        {
            Pose v = stance != null && stance.Weight > 0f ? new Pose(stance.ViewPosition, stance.ViewRotation) : new Pose(world.transform.position, world.transform.rotation);
            Vector3 c = Quaternion.Inverse(v.rotation) * (point - v.position);
            float half = Mathf.Tan(view.ViewCamera.fieldOfView * 0.5f * Mathf.Deg2Rad);
            float x = c.x / c.z / (half * 16f / 9f), y = c.y / c.z / half;
            return new Vector2((x * 0.5f + 0.5f) * 1920f, (0.5f - y * 0.5f) * 1080f);
        }

        // The hand's finger and thumb joints and their tips (the last joint carried on by 0.8 of its phalanx), in px.
        List<(string name, Vector2 px)> Fingers(bool right)
        {
            Transform hand = ArmsRig.Find(view.Arms, right ? ArmsRig.RightHand : ArmsRig.LeftHand);
            var points = new List<(string, Vector2)>();
            foreach (Transform t in hand.GetComponentsInChildren<Transform>(true))
            {
                if (t == hand || t.name.Contains("Socket") || t.name.Contains("Roll")) continue;
                points.Add((t.name, Screen1080(t.position)));
                if (t.name.EndsWith("_03" + (right ? "_R" : "_L")) && t.parent != null)
                    points.Add((t.name + " tip", Screen1080(t.position + (t.position - t.parent.position) * 0.8f)));
            }

            return points;
        }

        // The held parts' working ends and use points.
        List<(string name, Vector2 px)> Ends(ToolId tool)
        {
            var points = new List<(string, Vector2)>();
            for (int i = 0; view.Part(tool, i) != null; i++) points.Add(($"{tool} part {i} working end", Screen1080(view.WorkingEnd(tool, i))));
            Transform held = view.Rig.Find("Held " + tool);
            foreach (Transform t in held.GetComponentsInChildren<Transform>(false))
                if (t.name.StartsWith("Use_Point", System.StringComparison.Ordinal)) points.Add((t.name, Screen1080(t.position)));
            return points;
        }

        // Every drawn part of the held tool (its pivot and its mesh's bounds centre).
        List<(string name, Vector2 px)> Parts(ToolId tool)
        {
            var points = new List<(string, Vector2)>();
            Transform held = view.Rig.Find("Held " + tool);
            foreach (Renderer r in held.GetComponentsInChildren<Renderer>(false))
            {
                if (!r.enabled) continue;
                points.Add((r.name, Screen1080(r.transform.position)));
                points.Add((r.name + " centre", Screen1080(r.bounds.center)));
            }

            return points;
        }

        // ---- Helpers ----

        void AssertHands(ToolId tool, string when, bool atWork)
        {
            Assert.IsTrue(view.ArmsShown, $"{tool} {when}: no arms");
            Assert.IsTrue(view.ViewCamera.isActiveAndEnabled, $"{tool} {when}: the view camera is off");
            Assert.IsTrue(view.ArmsRenderers.Any(r => r.enabled && r.gameObject.activeInHierarchy), $"{tool} {when}: no arm renderer drawn");
            if (!atWork) Assert.AreEqual(tool, view.InHands, $"{tool} {when}: the tool is not in the hands");
            // In the frame the view renders: an arm's bounds meet the view frustum (the rig is posed relative to the
            // camera, so outside the render the real camera pose frames it the same way).
            Pose p = new Pose(world.transform.position, world.transform.rotation);
            float fov = view.ViewCamera.fieldOfView;
            Matrix4x4 projection = Matrix4x4.Perspective(fov, 16f / 9f, 0.02f, 3f);
            Matrix4x4 toView = Matrix4x4.Scale(new Vector3(1f, 1f, -1f)) * Matrix4x4.TRS(p.position, p.rotation, Vector3.one).inverse;
            Plane[] planes = GeometryUtility.CalculateFrustumPlanes(projection * toView);
            Assert.IsTrue(view.ArmsRenderers.Any(r => GeometryUtility.TestPlanesAABB(planes, r.bounds)), $"{tool} {when}: the arms are outside the view");
        }

        void AssertInSocket(ToolId tool, int item, string when)
        {
            Transform socket = view.SocketOf(tool, item);
            Assert.IsNotNull(socket, $"{tool} {when}: part {item} has no socket");
            Assert.IsTrue(view.InSocketAt(tool, item), $"Control: {tool} part {item} is held at its socket {when}");
            float d = Vector3.Distance(view.GripOf(tool, item), socket.position);
            Assert.Less(d, 0.001f, $"{tool} {when}: part {item}'s grip is {d * 1000f:0.0} mm from {socket.name}");
        }

        void AssertJoints(ArmsRig reference, AnimationClip clip, string when)
        {
            clip.SampleAnimation(reference.model.gameObject, 0f);
            Transform live = view.ArmsData.model.transform;
            var expected = new Dictionary<string, Transform>();
            foreach (Transform t in reference.model.GetComponentsInChildren<Transform>(true)) expected[PathOf(t, reference.model.transform)] = t;
            int count = 0;
            float worst = 0f;
            string at = null;
            foreach (Transform bone in live.GetComponentsInChildren<Transform>(true))
            {
                if (bone == live || !expected.TryGetValue(PathOf(bone, live), out Transform e)) continue;
                float a = Quaternion.Angle(bone.localRotation, e.localRotation);
                count++;
                if (a > worst) { worst = a; at = bone.name; }
            }

            Assert.Greater(count, 40, $"Control: {when}: the skeleton is compared");
            Assert.Less(worst, 0.5f, $"{when}: {at} is turned {worst:0.00} deg off its clip pose");
            Transform baseLive = live.parent, baseRef = reference.model.transform.parent;
            Assert.Less(Quaternion.Angle(baseLive.localRotation, baseRef.localRotation), 0.01f, $"{when}: the model's frame was turned");
        }

        // A point of the view rig on a 1920 x 1080 frame at the held view's field of view (px, top-left origin), whatever the
        // test window's aspect.
        Vector2 Screen1080(Vector3 point)
        {
            Vector3 v = world.transform.InverseTransformPoint(point);
            float half = Mathf.Tan(view.ViewCamera.fieldOfView * 0.5f * Mathf.Deg2Rad);
            float x = v.x / v.z / (half * 16f / 9f), y = v.y / v.z / half;
            return new Vector2((x * 0.5f + 0.5f) * 1920f, (0.5f - y * 0.5f) * 1080f);
        }

        static string PathOf(Transform t, Transform root) => t == root ? "" : PathOf(t.parent, root) + "/" + t.name;

        // The pose the world camera renders from: recorded during a render of the world camera with its stack.
        Pose Rendered()
        {
            var seen = new Pose(Vector3.zero, Quaternion.identity);
            bool got = false;
            void Record(ScriptableRenderContext context, Camera camera)
            {
                if (camera != world || got) return;
                seen = new Pose(camera.transform.position, camera.transform.rotation);
                got = true;
            }

            RenderPipelineManager.beginCameraRendering += Record;
            try { StandPoints.Render(world, 32, 18); }
            finally { RenderPipelineManager.beginCameraRendering -= Record; }
            Assert.IsTrue(got, "Control: the world camera rendered");
            return seen;
        }

        static float Floor(Vector3 above, float targetY)
        {
            Physics.Raycast(new Vector3(above.x, targetY + 0.3f, above.z), Vector3.down, out RaycastHit hit, 3f, ~((1 << PlayerFactory.PlayerLayer) | (1 << HeldGearView.Layer)), QueryTriggerInteraction.Ignore);
            return hit.point.y;
        }

        static float Pitch(Quaternion rotation)
        {
            Vector3 f = rotation * Vector3.forward;
            return Mathf.Atan2(-f.y, new Vector2(f.x, f.z).magnitude) * Mathf.Rad2Deg;
        }

        IEnumerator Reload()
        {
            bot.Input.frame.interactHeld = false;
            yield return SetUp();
        }

        // In front of the tool's target as a player would come to it, aimed at it.
        IEnumerator Stand(ToolId tool)
        {
            if (tool == ToolId.Drill)
            {
                Safe safe = Object.FindAnyObjectByType<Safe>();
                Mount scar = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
                Teleport(scar.Point + scar.Normal * 1.0f, -scar.Normal);
                yield return null;
                bot.LookAt(scar.Point);
            }
            else if (tool == ToolId.GlassCutter)
            {
                bot.Player.Teleport(WellStand, 180f);
                yield return null;
                bot.LookAt(GameObject.Find(GrateHandle).GetComponent<Collider>().bounds.center);
            }
            else
            {
                Door door = GameObject.Find("Level/Doors/Back Door").GetComponent<Door>();
                HeldGearView.DoorPoints(door, door.Lock.outsidePoint + Vector3.up * 1.6f, out Vector3 keyway, out Vector3 gap, out Vector3 normal);
                Teleport((tool == ToolId.Crowbar ? gap : keyway) + normal * 0.45f, -normal);
                yield return null;
                bot.LookAt(keyway);
            }

            yield return bot.Wait(0.5f);
        }

        // Holds interact until the hold is at work and the stance reached.
        IEnumerator Hold(ToolId tool)
        {
            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(Mathf.Max(StanceView.InSeconds, 0.22f) + 0.15f);
            Assert.IsTrue(interactor.IsHolding, $"Control: the {tool} hold runs (current {interactor.Current})");
        }

        void Teleport(Vector3 at, Vector3 facing)
        {
            Assert.IsTrue(Physics.Raycast(at + Vector3.up * 0.8f, Vector3.down, out RaycastHit floor, 4f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore));
            at.y = floor.point.y + 0.02f;
            bot.Player.Teleport(at, Mathf.Atan2(facing.x, facing.z) * Mathf.Rad2Deg);
        }
    }
}
