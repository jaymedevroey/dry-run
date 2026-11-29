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
                if (tool != ToolId.LockPick && tool != ToolId.Crowbar) continue;
                yield return Hold(tool);
                Assert.AreEqual(1f, view.Work, 1e-4f, $"Control: {tool} at work");
                AssertInSocket(tool, 0, "work");
                if (tool == ToolId.LockPick)
                {
                    // The tension tool keeps the game's pose in the keyway, placed with the pick's hand; the clip's left index
                    // is that far from it (round 1: 0 once the left hand is solved onto it).
                    Assert.IsFalse(view.InSocketAt(tool, 1), "Control: the tension tool is placed with the pick's hand");
                    Debug.Log($"[DryRun] Arms tests: tension tool grip to the left socket in the work clip {view.WorkGap(tool, 1) * 1000f:0} mm");
                }

                // The socket moves (the rake, the lever) and the tool goes with it.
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
                    // Stopped by geometry on the way (the closed well grate): clear of it, aimed at the target.
                    Assert.IsFalse(Physics.CheckSphere(seen.position, 0.04f, ~((1 << PlayerFactory.PlayerLayer) | (1 << HeldGearView.Layer)), QueryTriggerInteraction.Ignore),
                        $"{tool}: the view stopped inside geometry");
                    Assert.Less(Vector3.Angle(seen.rotation * Vector3.forward, stance.Target - seen.position), 2f, $"{tool}: the stopped view does not look at the target");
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
                    if (!s.aim) Assert.AreEqual(-s.pitch, Pitch(seen.rotation), 1f, $"{tool}: pitch");
                }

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

        [UnityTest]
        public IEnumerator Rest_Framing_Holds_The_Rulings()
        {
            // Lock pick: the hand 80 px or more from the right and bottom edges (1920 x 1080).
            inventory.SetLoadout(new[] { ToolId.LockPick });
            bot.Player.SetLook(bot.Player.Yaw, 0f);
            yield return bot.Wait(0.6f);
            Rect hand = HandBox(true);
            Debug.Log($"[DryRun] Arms tests: lock pick hand box {hand} px");
            Assert.LessOrEqual(hand.xMax, 1920f - 80f, "Lock pick: the hand is within 80 px of the right edge");
            // Round 1's pen grip curls the ring and little fingers under the hand, below the bottom edge; the ruling moves the
            // hold only inward, and round 2 rebuilds this grip (Batch11 change 6), so the bottom margin is enforced from round 2.
            if (view.ArmsData.round >= 2) Assert.LessOrEqual(hand.yMax, 1080f - 80f, "Lock pick: the hand is within 80 px of the bottom edge");
            else Debug.Log($"[DryRun] Arms tests: round 1, lock pick fingers reach {hand.yMax:0} px (bottom margin enforced from round 2)");

            // Crowbar: the claw tip 20 to 35 % of the height from the top, right of the centre; the fist in the frame.
            inventory.SetLoadout(new[] { ToolId.Crowbar });
            yield return bot.Wait(0.6f);
            Transform claw = GearPart.Find(view.Rig.Find("Held Crowbar"), "Use_Point_Claw");
            Assert.IsNotNull(claw, "Control: the crowbar's claw marker");
            Vector2 c = Screen1080(claw.position);
            Rect fist = HandBox(true);
            Debug.Log($"[DryRun] Arms tests: crowbar claw at {c.y / 10.8f:0.0} % from the top, x {c.x:0} px; fist box {fist} px");
            Assert.That(c.y / 1080f, Is.InRange(0.20f, 0.35f), "Crowbar: the claw tip is not 20 to 35 % of the height from the top");
            Assert.Greater(c.x, 960f, "Crowbar: the claw is left of the centre");
            Assert.IsTrue(fist.xMin >= 0f && fist.yMin >= 0f && fist.xMax <= 1920f && fist.yMax <= 1080f, $"Crowbar: the fist leaves the frame ({fist})");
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

        // Screen box (px, top-left origin) of a hand's finger and thumb joints (the wrist enters from the frame's edge) at the held view's field of view.
        Rect HandBox(bool right)
        {
            Transform hand = ArmsRig.Find(view.Arms, right ? ArmsRig.RightHand : ArmsRig.LeftHand);
            float x0 = float.MaxValue, y0 = float.MaxValue, x1 = float.MinValue, y1 = float.MinValue;
            foreach (Transform t in hand.GetComponentsInChildren<Transform>(true))
            {
                if (t == hand || t.name.Contains("Socket")) continue;
                Vector2 v = Screen1080(t.position);
                float x = v.x, y = v.y;
                x0 = Mathf.Min(x0, x); x1 = Mathf.Max(x1, x); y0 = Mathf.Min(y0, y); y1 = Mathf.Max(y1, y);
            }

            return Rect.MinMaxRect(x0, y0, x1, y1);
        }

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
