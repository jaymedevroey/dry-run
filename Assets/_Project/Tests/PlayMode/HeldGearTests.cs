using System.Collections;
using System.Collections.Generic;
using System.Linq;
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
    // The held view (Scripts/Gear/HeldGearView): the equipped tool in the hands, played through the Bot's scripted input on
    // the built level. Visual only: the full suite run with -no-gear (or -no-held-gear) gives the same results.
    public class HeldGearTests
    {
        static readonly Vector3 WellStand = new Vector3(7f, 0.02f, 14.6f);
        const string GrateHandle = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";

        Bot bot;
        Inventory inventory;
        Interactor interactor;
        GearPresenter gear;
        HeldGearView view;
        bool wasOff, wasGearOff;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            wasOff = HeldGearView.Off;
            wasGearOff = GearPresenter.Off;
            Debug.Log($"[DryRun] Held gear view: off by command line {HeldGearView.OffByCommandLine}, off for the other suites {wasOff}");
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
            GameObject.Find("Level/Security").SetActive(false);
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            HeldGearView.Off = wasOff;
            GearPresenter.Off = wasGearOff;
            Time.captureFramerate = 0;
        }

        GameObject Model(ToolId id) => view.Rig != null ? view.Rig.Find("Held " + id)?.gameObject : null;

        void AssertOnly(ToolId id, string when)
        {
            Assert.AreEqual(id, view.InHands, $"{when}: the hands hold the wrong tool");
            foreach (ToolId other in System.Enum.GetValues(typeof(ToolId)))
            {
                GameObject model = Model(other);
                if (other == id) Assert.IsTrue(model != null && model.activeInHierarchy, $"{when}: {id} is not drawn");
                else Assert.IsFalse(model != null && model.activeInHierarchy, $"{when}: {other} is drawn as well");
            }

            Assert.IsTrue(view.ViewCamera.isActiveAndEnabled, $"{when}: the view camera is off");
        }

        [UnityTest]
        public IEnumerator Each_Slot_Shows_Its_Tool_And_Only_That_Tool()
        {
            Assert.IsNull(view.InHands, "Control: nothing equipped, nothing held");
            inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Crowbar, ToolId.GlassCutter });
            yield return bot.Wait(0.5f);
            AssertOnly(ToolId.LockPick, "Loadout start (slot 1)");
            Assert.AreEqual(1f, view.Raised, 1e-4f, "Raised after its raise");

            ToolId[] slots = { ToolId.LockPick, ToolId.Crowbar, ToolId.GlassCutter };
            foreach (int slot in new[] { 2, 3, 1, 3 })
            {
                bot.Input.frame.equip = slot;
                yield return bot.Wait(0.7f);
                AssertOnly(slots[slot - 1], $"Slot {slot}");
            }

            inventory.SetLoadout(new[] { ToolId.Drill, ToolId.LockPick });
            yield return bot.Wait(0.7f);
            AssertOnly(ToolId.Drill, "Drill loadout, slot 1");
            bot.Input.frame.equip = 2;
            yield return bot.Wait(0.7f);
            AssertOnly(ToolId.LockPick, "Drill loadout, slot 2");
        }

        [UnityTest]
        public IEnumerator Switching_Lowers_Then_Raises_And_Putting_Away_Empties_The_Hands()
        {
            inventory.SetLoadout(new[] { ToolId.LockPick, ToolId.Crowbar });
            yield return bot.Wait(0.5f);
            bot.Input.frame.equip = 2;
            yield return null;
            yield return null;
            Assert.AreEqual(ToolId.LockPick, view.InHands, "The old tool lowers before the new one comes up");
            Assert.Less(view.Raised, 1f, "It is going down");
            float last = view.Raised;
            int frames = 0;
            while (view.InHands == ToolId.LockPick && frames++ < 100)
            {
                Assert.LessOrEqual(view.Raised, last + 1e-5f, "Lowering never goes back up");
                last = view.Raised;
                yield return null;
            }

            Assert.AreEqual(ToolId.Crowbar, view.InHands);
            Assert.LessOrEqual(frames, Mathf.CeilToInt(HeldGearView.LowerSeconds * 50f) + 1, "Lowered within its time");
            Assert.Less(view.Raised, 0.2f, "The new tool starts low");
            yield return bot.Wait(HeldGearView.RaiseSeconds + 0.05f);
            Assert.AreEqual(1f, view.Raised, 1e-4f, "And comes all the way up");

            bot.Input.frame.equip = 2;
            yield return null;
            yield return null;
            Assert.IsNull(inventory.Equipped, "Control: the same slot puts it away");
            Assert.AreEqual(ToolId.Crowbar, view.InHands, "It goes down first");
            yield return bot.Wait(HeldGearView.LowerSeconds + 0.05f);
            Assert.IsNull(view.InHands, "Nothing in the hands");
            Assert.IsFalse(Model(ToolId.Crowbar).activeInHierarchy);
            Assert.IsFalse(view.ViewCamera.enabled, "The view camera stops drawing when the hands are empty");
            Assert.IsTrue(HeldGearView.PostProcessing(bot.Player.cameraPivot.GetComponent<Camera>()),
                "The world camera has its post-processing back");
        }

        // Ruling W: the player's camera draws the tool once, in the hands or as the world rig (the rig is hidden from it
        // while the held tool works), never both and never neither.
        bool SeenOnce(bool rigShown, ToolId id) => (rigShown && !view.WorldRigHidden) ^ (view.InHands == id);

        // Ruling W: the held working end (held camera) and the world's work point (world camera) on the work target's
        // pixel, 12 px (ArmsTests.PixelMatch), in place of the working end at the world point (the tool is drawn in camera
        // space at 55 deg and the stance makes the world agree with the picture).
        void AssertOnTarget(string what)
        {
            Assert.IsTrue(view.WorkMeasured, $"Control: {what}: measured at work");
            Assert.Less((view.HeldEndPixel - view.WorkTargetPixel).magnitude, ArmsTests.PixelMatch, $"{what}: the held working end is {(view.HeldEndPixel - view.WorkTargetPixel).magnitude:0} px from the work target");
            Assert.Less((view.WorldPointPixel - view.WorkTargetPixel).magnitude, ArmsTests.PixelMatch, $"{what}: the world's work point is {(view.WorldPointPixel - view.WorkTargetPixel).magnitude:0} px from the work target");
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator Drill_Goes_To_The_Safe_And_Back_With_No_Frame_In_Both_Or_Neither()
        {
            Safe safe = Object.FindAnyObjectByType<Safe>();
            inventory.SetLoadout(new[] { ToolId.Drill });
            Mount scar = StandAtSafe(safe);
            yield return bot.Wait(0.5f);
            AssertOnly(ToolId.Drill, "Before the hold");
            bot.LookAt(scar.Point);
            yield return null;

            bot.Input.frame.interactHeld = true;
            for (int i = 0; i < 100; i++)
            {
                yield return null;
                Assert.IsTrue(interactor.IsHolding, "Control: the drill hold runs");
                Assert.IsTrue(SeenOnce(gear.DrillShown, ToolId.Drill), $"Frame {i} of the hold: world {gear.DrillShown}, hands {view.InHands}");
                // A yield resumes after Update and before LateUpdate: the presentation seen here is the last frame's, so it follows the hold one frame behind.
                if (i > 0) Assert.IsTrue(gear.DrillShown, $"On the safe from the first presented frame of the hold (frame {i})");
            }

            bot.Input.frame.interactHeld = false;
            for (int i = 0; i < 30; i++)
            {
                yield return null;
                Assert.IsTrue(SeenOnce(gear.DrillShown, ToolId.Drill), $"Frame {i} after release: world {gear.DrillShown}, hands {view.InHands}");
            }

            Assert.IsFalse(gear.DrillShown, "Control: off the safe on release");
            Assert.AreEqual(ToolId.Drill, view.InHands, "Back in the hand");
            Assert.AreEqual(1f, view.Raised, 1e-4f, "And all the way up");
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator Cutter_Goes_To_The_Pane_Stays_Set_Down_And_Comes_Back_When_He_Leaves()
        {
            Collider handle = GameObject.Find(GrateHandle).GetComponent<Collider>();
            inventory.SetLoadout(new[] { ToolId.GlassCutter });
            bot.Player.Teleport(WellStand, 180f);
            yield return bot.Wait(0.5f);
            AssertOnly(ToolId.GlassCutter, "Before the cut");
            bot.LookAt(handle.bounds.center);
            yield return null;

            // Let go once: it comes straight back.
            bot.Input.frame.interactHeld = true;
            for (int i = 0; i < 25; i++)
            {
                yield return null;
                Assert.IsTrue(SeenOnce(gear.CutterShown, ToolId.GlassCutter), $"Hold frame {i}");
            }

            bot.Input.frame.interactHeld = false;
            yield return null;
            Assert.IsTrue(SeenOnce(gear.CutterShown, ToolId.GlassCutter), "Release frame");
            yield return null;   // the release is read by the controller, then the Interactor, then presented
            Assert.IsFalse(gear.CutterShown, "Control: released");
            Assert.AreEqual(ToolId.GlassCutter, view.InHands, "Back in the hand the frame it leaves the pane");

            // Through: it stays set down by the hole, then goes with him.
            bot.Input.frame.interactHeld = true;
            int frames = 0;
            yield return null;
            while (interactor.IsHolding && frames++ < 600)
            {
                Assert.IsTrue(SeenOnce(gear.CutterShown, ToolId.GlassCutter), $"Cut frame {frames}");
                yield return null;
            }

            bot.Input.frame.interactHeld = false;
            for (int i = 0; i < 10; i++)
            {
                Assert.IsTrue(SeenOnce(gear.CutterShown, ToolId.GlassCutter), $"Set-down frame {i}");
                yield return null;
            }

            Assert.AreEqual(GearPresenter.CutState.Done, gear.Cut, "Control: the cutter is set down below the hole");
            Assert.IsNull(view.InHands, "Not in the hands while it lies by the hole");
            bot.Player.Teleport(new Vector3(3f, 0.02f, 15.5f), 0f);
            for (int i = 0; i < 10; i++)
            {
                yield return null;
                Assert.IsTrue(SeenOnce(gear.CutterShown, ToolId.GlassCutter), $"Leaving frame {i}");
            }

            Assert.AreEqual(ToolId.GlassCutter, view.InHands, "He takes it with him");
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator Lock_Pick_Goes_To_The_Keyway_Rakes_With_Progress_And_Comes_Away()
        {
            inventory.SetLoadout(new[] { ToolId.LockPick });
            Door door = StandAtBackDoor(0.45f, out Vector3 keyway, out _);
            yield return bot.Wait(0.5f);
            bot.LookAt(keyway);
            yield return null;
            Assert.AreSame(door, interactor.Current, "Control: aiming at the back door");

            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(0.5f);
            Assert.IsTrue(interactor.IsHolding, "Control: the pick hold runs");
            Assert.AreEqual(1f, view.Work, 1e-4f, "At the lock");
            AssertOnTarget("The pick's tip in the keyway");

            // The rake is a function of the progress: two progress values, two poses; the same progress, the same pose.
            var poses = new List<(float progress, Quaternion rotation)>();
            for (int i = 0; i < 40; i++)
            {
                poses.Add((interactor.HoldProgress, view.Part(ToolId.LockPick, 0).localRotation));
                yield return null;
            }

            float swing = poses.Max(a => poses.Max(b => Quaternion.Angle(a.rotation, b.rotation)));
            Assert.Greater(swing, 3f, "The pick does not rake as the hold runs");

            bot.Input.frame.interactHeld = false;
            yield return bot.Wait(0.4f);
            Assert.AreEqual(0f, view.Work, 1e-4f, "Released: back to rest");

            bot.Input.frame.interactHeld = true;
            float seconds = door.Lock.SecondsWith(inventory.Equipped);
            yield return bot.Wait(seconds + 0.2f);
            Assert.IsFalse(door.Lock.IsLocked, "Control: picked");
            Assert.IsFalse(interactor.IsHolding, "Control: the hold ended");
            bot.Input.frame.interactHeld = false;
            yield return bot.Wait(0.4f);
            Assert.AreEqual(0f, view.Work, 1e-4f, "Done: the tools come away");
            Assert.AreEqual(ToolId.LockPick, view.InHands);
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator Crowbar_Goes_Into_The_Latch_Gap_Levers_With_Progress_And_Comes_Away()
        {
            inventory.SetLoadout(new[] { ToolId.Crowbar });
            Door door = StandAtBackDoor(0.45f, out Vector3 keyway, out Vector3 gap);
            yield return bot.Wait(0.5f);
            bot.LookAt(keyway);   // the leaf by the lock: the gap itself is the frame's
            yield return null;
            Assert.AreSame(door, interactor.Current, "Control: aiming at the back door");

            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(0.4f);
            Assert.IsTrue(interactor.IsHolding, "Control: the crowbar hold runs");
            Assert.AreEqual(1f, view.Work, 1e-4f, "At the door");
            AssertOnTarget("The chisel in the latch gap");

            Transform bar = view.Part(ToolId.Crowbar, 0);
            float p0 = interactor.HoldProgress;
            Vector3 axis0 = view.RenderedRotation(bar.rotation) * Vector3.forward;   // as the (stance) view renders it
            yield return bot.Wait(1.5f);
            float p1 = interactor.HoldProgress;
            Assert.Greater(p1, p0 + 0.2f, "Control: progress");
            Vector3 axis1 = view.RenderedRotation(bar.rotation) * Vector3.forward;
            float levered = Mathf.Abs(Vector3.SignedAngle(Vector3.ProjectOnPlane(axis0, Vector3.up), Vector3.ProjectOnPlane(axis1, Vector3.up), Vector3.up));
            Assert.AreEqual((p1 - p0) * 20f, levered, 2f, "The bar levers with the progress");

            bot.Input.frame.interactHeld = false;
            yield return bot.Wait(0.4f);
            Assert.AreEqual(0f, view.Work, 1e-4f, "Released: back to the side");

            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(door.Lock.SecondsWith(inventory.Equipped) + 0.2f);
            Assert.IsFalse(door.Lock.IsLocked, "Control: forced");
            bot.Input.frame.interactHeld = false;
            yield return bot.Wait(0.4f);
            Assert.AreEqual(0f, view.Work, 1e-4f, "Done: the bar comes away");
        }

        [UnityTest]
        public IEnumerator Nothing_Held_Is_Seen_By_The_World_Cameras_Or_By_Sight()
        {
            inventory.SetLoadout(new[] { ToolId.Crowbar, ToolId.LockPick, ToolId.GlassCutter });
            foreach (int slot in new[] { 1, 2, 3 })
            {
                bot.Input.frame.equip = slot == 1 ? 0 : slot;
                yield return bot.Wait(0.7f);
            }

            inventory.SetLoadout(new[] { ToolId.Drill });
            yield return bot.Wait(0.7f);

            Camera world = bot.Player.cameraPivot.GetComponent<Camera>();
            int heldBit = 1 << HeldGearView.Layer;
            Assert.AreEqual(0, world.cullingMask & heldBit, "The world camera draws the held layer");
            Assert.AreEqual(heldBit, view.ViewCamera.cullingMask, "The view camera draws only the held layer");
            Assert.AreEqual(4, view.Rig.Cast<Transform>().Count(t => t.name.StartsWith("Held ") && System.Enum.TryParse(t.name.Substring(5), out ToolId _)),
                "Control: all four tools were built");
            foreach (Transform t in view.Rig.GetComponentsInChildren<Transform>(true))
                Assert.AreEqual(HeldGearView.Layer, t.gameObject.layer, $"{t.name} is not on the held layer");
            Assert.IsEmpty(view.Rig.GetComponentsInChildren<Collider>(true).Select(c => c.name), "A held part has a collider: sight and reach would see it");
            Assert.IsTrue(view.Renderers.All(r => r.shadowCastingMode == UnityEngine.Rendering.ShadowCastingMode.Off), "A held part casts a shadow");

            // Sight is physics: the eye's ray goes through the hands.
            Assert.IsFalse(Physics.Raycast(bot.Player.EyePosition, bot.Player.cameraPivot.forward - bot.Player.cameraPivot.up * 0.6f, out RaycastHit hit, 0.8f, ~0, QueryTriggerInteraction.Collide)
                && hit.collider.gameObject.layer == HeldGearView.Layer);

            // Another camera at the eye (a snapshot, a test camera) with every layer: the same picture with and without the view.
            var probe = new GameObject("Test Camera").AddComponent<Camera>();
            probe.transform.SetPositionAndRotation(world.transform.position, world.transform.rotation);
            probe.fieldOfView = world.fieldOfView;
            probe.cullingMask = ~0;
            probe.enabled = false;
            Color[] with = StandPoints.Render(probe, 96, 54);
            HeldGearView.Off = true;
            yield return null;
            Color[] without = StandPoints.Render(probe, 96, 54);
            HeldGearView.Off = false;
            Object.Destroy(probe.gameObject);
            float worst = 0f;
            int at = -1, count = 0;
            for (int i = 0; i < with.Length; i++)
            {
                float d = Mathf.Abs(StandPoints.Luminance(with[i]) - StandPoints.Luminance(without[i]));
                if (d > 1e-3f) count++;
                if (d > worst) { worst = d; at = i; }
            }

            Assert.Less(worst, 1e-3f, $"Another camera sees the held tool: {count} pixels differ, the most at x {at % 96}, y {at / 96} (of 96 x 54, from the bottom)");
        }

        [UnityTest]
        public IEnumerator Off_Holds_Nothing_And_Leaves_The_Camera_Alone()
        {
            HeldGearView.Off = true;
            Camera world = bot.Player.cameraPivot.GetComponent<Camera>();
            int stack = HeldGearView.StackCount(world);
            inventory.SetLoadout(new[] { ToolId.Crowbar });
            yield return bot.Wait(0.5f);
            Assert.IsNull(view.InHands);
            Assert.IsNull(view.Rig, "Off builds nothing");
            Assert.AreEqual(stack, HeldGearView.StackCount(world));
            Assert.IsTrue(HeldGearView.PostProcessing(world));
        }

        // ---- Helpers ----

        // Outside the back door (the alley, its keyed side), square to it, `distance` out from the keyway.
        Door StandAtBackDoor(float distance, out Vector3 keyway, out Vector3 gap)
        {
            Door door = GameObject.Find("Level/Doors/Back Door").GetComponent<Door>();
            Assert.IsTrue(door.IsLocked, "Control: the back door is locked");
            Assert.IsTrue(HeldGearView.DoorPoints(door, door.Lock.outsidePoint + Vector3.up * 1.6f, out keyway, out gap, out Vector3 normal));
            Vector3 stand = keyway + normal * distance;
            Assert.IsTrue(Physics.Raycast(stand + Vector3.up * 0.5f, Vector3.down, out RaycastHit floor, 3f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore));
            stand.y = floor.point.y + 0.02f;
            bot.Player.Teleport(stand, Mathf.Atan2(-normal.x, -normal.z) * Mathf.Rad2Deg);
            return door;
        }

        Mount StandAtSafe(Safe safe)
        {
            Mount scar = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
            Vector3 stand = scar.Point + scar.Normal * 1.0f;
            Assert.IsTrue(Physics.Raycast(stand + Vector3.up * 0.5f, Vector3.down, out RaycastHit floor, 3f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore));
            stand.y = floor.point.y + 0.02f;
            bot.Player.Teleport(stand, Mathf.Atan2(-scar.Normal.x, -scar.Normal.z) * Mathf.Rad2Deg);
            return scar;
        }
    }
}
