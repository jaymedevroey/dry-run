using System.Collections;
using System.Linq;
using DryRun.Art;
using DryRun.Gear;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // The gear presenter (Scripts/Gear): the drill on the safe, the cutter on the pane and the loot bag shown from the
    // state the systems already keep, played through the Bot's scripted input on the built level. Visual only: its models
    // have no colliders and leave the NavMesh as baked. The full suite run with -no-gear compares the rest.
    public class GearRuntimeTests
    {
        const float Millimetre = 0.001f;
        const string GrateHandle = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";
        static readonly Vector3 WellStand = new Vector3(7f, 0.02f, 14.6f);

        Bot bot;
        Inventory inventory;
        Interactor interactor;
        GearPresenter gear;
        bool wasOff;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            wasOff = GearPresenter.Off;
            // The record of a -no-gear suite run: every other suite ran with the presenter as this says.
            Debug.Log($"[DryRun] Gear presenter: off by command line {GearPresenter.OffByCommandLine}, off for the other suites {wasOff}");
            GearPresenter.Off = false;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = bot.Player.GetComponent<Inventory>();
            interactor = bot.Player.GetComponent<Interactor>();
            gear = GearPresenter.Of(bot.Player);
            GameObject.Find("Level/Security").SetActive(false);
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            GearPresenter.Off = wasOff;
            Time.captureFramerate = 0;
        }

        // ---- Drill ----

        [UnityTest, Timeout(300000)]
        public IEnumerator Drill_Sits_On_The_Safe_At_The_Drill_Point_And_Feeds_With_The_Hold()
        {
            Assert.IsNotNull(gear, "The player has no gear presenter");
            Assert.IsNotNull(Object.FindAnyObjectByType<GearKit>(), "The level has no gear kit: rebuild the level");
            Safe safe = Object.FindAnyObjectByType<Safe>();
            inventory.SetLoadout(new[] { ToolId.Drill });
            Mount scar = StandAtSafe(safe);
            yield return bot.Wait(0.2f);
            Assert.IsFalse(gear.DrillShown, "No drill before the hold");

            bot.LookAt(scar.Point);
            yield return null;
            Assert.AreSame(safe, interactor.Current, "Control: aiming at the safe");
            bot.Input.frame.interactHeld = true;
            yield return null;
            Assert.IsTrue(interactor.IsHolding, "Control: the drill hold runs");
            float p = interactor.HoldProgress;
            yield return null;   // a test resumes after Update: the presenter's LateUpdate of that frame comes next
            Assert.IsTrue(gear.DrillShown, "The drill must be on the safe from the first frame of the hold");
            Assert.IsTrue(gear.BitCaseShown, "The bit case lies open beside it");

            Transform root = gear.Drill.Root.transform;
            Assert.Less(Vector3.Distance(root.position, scar.Point), 2f * Millimetre, "The spindle axis is not on the drill point");
            Assert.Greater(Vector3.Dot(root.up, scar.Normal), 0.9999f, "The feed axis is not square to the door");
            Collider body = safe.GetComponent<Collider>();
            Assert.Less(Vector3.Distance(body.ClosestPoint(root.position), root.position), 2f * Millimetre, "The magnet face is off the door");
            Vector3 mountPoint = gear.Drill.MountPoint.position;
            Assert.Less(Mathf.Abs(Vector3.Dot(mountPoint - scar.Point, scar.Normal)), Millimetre, "Mount_Point is not on the door's face");
            Assert.Less(mountPoint.y, scar.Point.y - 0.1f, "The base hangs below the drill point");

            float floorY = bot.Player.transform.position.y;
            Assert.AreEqual(floorY, gear.BitCase.transform.position.y, 0.03f, "The bit case is not on the floor");
            Renderer lid = GearPart.Find(gear.BitCase.transform, "Bits_Case_Lid").GetComponent<Renderer>();
            Assert.Greater(lid.bounds.max.y - gear.BitCase.transform.position.y, 0.05f, "The bit case's lid is not propped open");
            Assert.Greater(lid.bounds.min.y - gear.BitCase.transform.position.y, -0.002f, "The bit case's lid goes through the floor");

            int checks = 0;
            while (interactor.IsHolding)
            {
                // The presenter posed in the last frame's LateUpdate, from that frame's progress (p).
                if (Time.frameCount % 100 == 0)
                {
                    Assert.AreEqual(p * DrillRig.Stroke, gear.Drill.Carriage.Slid, Millimetre, $"Carriage travel at progress {p:0.000}");
                    Vector3 tip = gear.Drill.UsePoint.position;
                    float depth = Vector3.Dot(scar.Point - tip, scar.Normal);
                    Assert.AreEqual(p * DrillRig.Stroke - 0.0105f, depth, 1.5f * Millimetre, $"Bit tip depth at progress {p:0.000}");
                    Vector3 lateral = Vector3.ProjectOnPlane(tip - scar.Point, scar.Normal);
                    Assert.Less(lateral.magnitude, 2f * Millimetre, "The bit is off the scar point");
                    checks++;
                }

                p = interactor.HoldProgress;
                yield return null;
            }

            bot.Input.frame.interactHeld = false;
            Assert.Greater(checks, 15, "Control: the hold was sampled along the stroke");
            Assert.IsTrue(safe.IsOpen, "Control: the drill opened the safe");
            yield return null;
            Assert.IsFalse(gear.DrillShown, "The drill must come off when the work is done");
            Assert.IsFalse(gear.BitCaseShown);
            Assert.IsTrue(safe.GetComponent<DamageMarks>().Shown, "The scar decal stays");
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator Drill_Comes_Off_On_Release_And_The_Next_Hold_Starts_From_Rest()
        {
            Safe safe = Object.FindAnyObjectByType<Safe>();
            inventory.SetLoadout(new[] { ToolId.Drill });
            Mount scar = StandAtSafe(safe);
            yield return bot.Wait(0.2f);
            bot.LookAt(scar.Point);
            yield return null;
            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(5f);
            Assert.IsTrue(gear.DrillShown);
            Assert.AreEqual(5f / 45f * DrillRig.Stroke, gear.Drill.Carriage.Slid, 2f * Millimetre, "Control: fed 5 s worth");

            bot.Input.frame.interactHeld = false;
            yield return null;
            yield return null;
            Assert.IsFalse(interactor.IsHolding, "Control: released");
            Assert.IsFalse(safe.IsOpen);
            Assert.IsFalse(gear.DrillShown, "The drill comes off when the hold is let go");
            Assert.IsFalse(gear.BitCaseShown);

            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(1f);
            Assert.IsTrue(gear.DrillShown, "A new hold puts it back");
            float expected = interactor.HoldProgress * DrillRig.Stroke;
            Assert.Less(interactor.HoldProgress, 1.1f / 45f, "Control: the game keeps no progress from a released hold");
            Assert.AreEqual(expected, gear.Drill.Carriage.Slid, Millimetre, "The carriage shows the new hold's progress, not the old one");
            bot.Input.frame.interactHeld = false;
            yield return null;
            yield return null;
            Assert.IsFalse(gear.DrillShown);
        }

        // ---- Cutter ----

        [UnityTest, Timeout(120000)]
        public IEnumerator Cutter_Sits_On_The_Pane_Sweeps_With_The_Hold_And_Lifts_The_Disc_Out()
        {
            TraversalLink window = GameObject.Find("Level/Traversals/Basement Window").GetComponent<TraversalLink>();
            Assert.IsTrue(window.Lock.glazing && window.Lock.IsLocked, "Control: the basement window is locked glazing");
            Collider handle = GameObject.Find(GrateHandle).GetComponent<Collider>();
            inventory.SetLoadout(new[] { ToolId.GlassCutter });
            bot.Player.Teleport(WellStand, 180f);
            yield return bot.Wait(0.2f);
            // Batch 06 (GDD 13.11, 13.13 #19): the light-well grate is lifted before the pane below is worked.
            yield return bot.Interact(handle);
            yield return bot.Wait(0.5f);
            Assert.IsTrue(GearMounts.CutPoint(window, bot.Player.EyePosition, out Mount cut), "No cut mark on the window");
            Assert.AreEqual(0.09f, cut.Radius, 2f * Millimetre, "The hole decal's ring is the cutter's 180 mm hole");

            bot.LookAt(handle.bounds.center);
            yield return null;
            bot.Input.frame.interactHeld = true;
            yield return null;
            Assert.IsTrue(interactor.IsHolding, "Control: the cut hold runs");
            float p = interactor.HoldProgress;
            yield return null;
            Assert.AreEqual(GearPresenter.CutState.Cutting, gear.Cut);
            Assert.IsTrue(gear.CutterShown, "The cutter must be on the pane from the first frame");
            Transform root = gear.Cutter.Root.transform;
            Assert.Less(Vector3.Distance(root.position, cut.Point), 2f * Millimetre, "The cup is not on the hole's centre");
            Assert.Greater(Vector3.Dot(root.up, cut.Normal), 0.9999f, "The cup is not flat on the glass");
            Assert.Greater(Vector3.Dot(cut.Normal, bot.Player.EyePosition - cut.Point), 0f, "The cutter is on the far face of the pane");
            Assert.IsFalse(gear.Cutter.DiscShown, "No disc before the cut is through");

            while (interactor.IsHolding)
            {
                Assert.AreEqual(Mathf.Repeat(p * 360f, 360f) > 180f ? 360f - p * 360f : p * 360f, gear.Cutter.Arm.Turned, 0.5f, $"Arm sweep at {p:0.000}");
                Vector3 wheel = gear.Cutter.UsePoint.position;
                Assert.AreEqual(cut.Radius, Vector3.ProjectOnPlane(wheel - cut.Point, cut.Normal).magnitude, 1.5f * Millimetre, "The wheel is off the scored circle");
                Assert.Less(Mathf.Abs(Vector3.Dot(wheel - cut.Point, cut.Normal)), 2f * Millimetre, "The wheel is off the glass");
                p = interactor.HoldProgress;
                yield return null;
            }

            bot.Input.frame.interactHeld = false;
            Assert.IsFalse(window.Lock.IsLocked, "Control: the cut went through");
            yield return null;
            Assert.IsTrue(window.GetComponent<DamageMarks>().Shown, "The cut-hole decal shows");
            Assert.AreEqual(GearPresenter.CutState.Done, gear.Cut, "The disc comes out with the cup");
            Assert.IsTrue(gear.CutterShown);
            Assert.IsTrue(gear.Cutter.DiscShown, "The disc rides on the cup");
            Assert.Greater(Vector3.Dot(root.up, Vector3.up), 0.9999f, "Set down flat");
            Assert.IsTrue(Physics.Raycast(root.position + Vector3.up * 0.05f, Vector3.down, out RaycastHit floor, 0.2f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore),
                "Not set down on a floor");
            Assert.Less(floor.distance - 0.05f, 8f * Millimetre, "The cutter floats above the floor");
            float lowest = gear.Cutter.Root.GetComponentsInChildren<Renderer>().Where(r => r.enabled).Min(r => r.bounds.min.y);
            Assert.AreEqual(floor.point.y + Millimetre, lowest, 0.5f * Millimetre, "The disc must lie 1 mm clear of the floor, not in its plane or under it");

            bot.Player.Teleport(new Vector3(3f, 0.02f, 15.5f), 0f);
            yield return bot.Wait(0.2f);
            Assert.IsFalse(gear.CutterShown, "The cutter goes with the player");
            Assert.AreEqual(GearPresenter.CutState.None, gear.Cut);
            Assert.IsNotNull(gear.LeftDisc, "The disc stays where it was put down");
            Assert.IsTrue(gear.LeftDisc.activeSelf);
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator Cutter_Comes_Off_On_Release_And_Not_On_Glass_It_Cannot_Cut()
        {
            TraversalLink window = GameObject.Find("Level/Traversals/Basement Window").GetComponent<TraversalLink>();
            Collider handle = GameObject.Find(GrateHandle).GetComponent<Collider>();
            inventory.SetLoadout(new[] { ToolId.GlassCutter });
            bot.Player.Teleport(WellStand, 180f);
            yield return bot.Wait(0.2f);
            // Batch 06 (GDD 13.11, 13.13 #19): the light-well grate is lifted before the pane below is worked.
            yield return bot.Interact(handle);
            yield return bot.Wait(0.5f);
            bot.LookAt(handle.bounds.center);
            yield return null;
            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(3f);
            Assert.IsTrue(gear.CutterShown);
            bot.Input.frame.interactHeld = false;
            yield return null;
            yield return null;
            Assert.IsTrue(window.Lock.IsLocked, "Control: a released cut keeps nothing");
            Assert.IsFalse(gear.CutterShown, "The cutter comes off on release");
            Assert.IsFalse(gear.Cutter.DiscShown);
            Assert.AreEqual(GearPresenter.CutState.None, gear.Cut);

            // A shop window is laminated: the game does not let the cutter work on it, so nothing is shown there.
            GameObject security = Object.FindObjectsByType<Transform>(FindObjectsInactive.Include).First(t => t.name == "Security" && t.parent != null && t.parent.name == "Level").gameObject;
            security.SetActive(true);
            GameObject.Find("Level/Security/Guard").SetActive(false);
            GlassPane shop = Object.FindAnyObjectByType<GlassPane>();
            Assert.IsNotNull(shop, "Control: a shop window");
            Collider pane = shop.pane != null ? shop.pane : shop.GetComponent<Collider>();
            Vector3 stand = pane.bounds.center + Vector3.back * 1.2f;
            Assert.IsTrue(Physics.Raycast(stand + Vector3.up, Vector3.down, out RaycastHit street, 4f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore));
            stand.y = street.point.y + 0.02f;
            bot.Player.Teleport(stand, 0f);
            yield return bot.Wait(0.2f);
            bot.LookAt(pane.bounds.center);
            yield return null;
            Assert.AreSame(shop, interactor.Current, "Control: aiming at the shop window");
            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(1f);
            Assert.IsFalse(interactor.IsHolding, "Control: the cutter cannot work on laminated glass");
            Assert.IsFalse(gear.CutterShown, "No cutter on a pane the cutter cannot cut");
            bot.Input.frame.interactHeld = false;
            yield return null;
        }

        // ---- Bag ----

        [UnityTest, Timeout(120000)]
        public IEnumerator Bag_Opens_Beside_The_Player_Fills_With_The_Load_And_Goes_With_Him()
        {
            Safe safe = Object.FindAnyObjectByType<Safe>();
            Mount scar = StandAtSafe(safe);
            yield return bot.Wait(0.2f);
            inventory.KnowsSafeCode = true;
            yield return bot.Interact(safe.GetComponent<Collider>());
            Assert.IsTrue(safe.IsOpen, "Control: opened by the code");
            Assert.AreEqual(GearPresenter.BagState.None, gear.Bag, "No bag before any loot");

            Loot tray = safe.contents[0].GetComponent<Loot>();
            yield return bot.Interact(tray.GetComponent<Collider>());
            Assert.IsFalse(tray.gameObject.activeSelf, "Control: the tray was taken");
            Assert.AreEqual(0.125f, inventory.Load, 1e-4f, "Control: an eighth of a bag");
            Assert.AreEqual(GearPresenter.BagState.Open, gear.Bag, "An open bag goes down where loot is loaded");
            AssertBagOnFloor("open");

            Vector3 spot = gear.BagSpot;
            Loot second = safe.contents[1].GetComponent<Loot>();
            yield return bot.Interact(second.GetComponent<Collider>());
            Assert.AreEqual(GearPresenter.BagState.Open, gear.Bag);
            Assert.AreEqual(spot, gear.BagSpot, "The bag stays where it was put down while he loads");

            inventory.AddLoad(GearPresenter.FullBag - inventory.Load);   // the load of a full bag (eight pieces)
            yield return null;
            yield return null;
            Assert.AreEqual(GearPresenter.BagState.Full, gear.Bag, "A full load is a full bag");
            AssertBagOnFloor("full");

            bot.Player.Teleport(new Vector3(4.4f, 0.02f, 9.5f), 0f);
            yield return bot.Wait(0.2f);
            Assert.AreEqual(GearPresenter.BagState.Carried, gear.Bag, "He carries it on when he moves on");
            Assert.IsNull(gear.BagModel, "A carried bag is not drawn: the player has no body, shadow or reflection");
            // By the models' names: the batch 08 placeholders' parts were BagOpen_* and BagFull_*, batch 08b's are
            // SM_Gear_Bag_<State>_Shell, _Webbing, _Hardware and the LOD meshes.
            Renderer[] drawn = GameObject.Find("Gear (presenter)").GetComponentsInChildren<Renderer>();
            Assert.IsTrue(drawn.Any(r => r.name.StartsWith("SM_Gear_Bag_")) || GameObject.Find("Gear (presenter)").GetComponentsInChildren<Renderer>(true).Any(r => r.name.StartsWith("SM_Gear_Bag_")),
                "Control: the bag models' renderers are found by name");
            Assert.IsFalse(drawn.Any(r => r.name.StartsWith("SM_Gear_Bag_")), "A bag model is still drawn");
        }

        // ---- Visual only ----

        [UnityTest, Timeout(120000)]
        public IEnumerator The_Presenters_Models_Touch_No_Gameplay()
        {
            Safe safe = Object.FindAnyObjectByType<Safe>();
            inventory.SetLoadout(new[] { ToolId.Drill });
            Mount scar = StandAtSafe(safe);
            yield return bot.Wait(0.2f);
            bot.LookAt(scar.Point);
            yield return null;
            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(1f);
            Assert.IsTrue(gear.DrillShown, "Control: the drill is up");

            GameObject holder = GameObject.Find("Gear (presenter)");
            Assert.IsNotNull(holder);
            Assert.IsEmpty(holder.GetComponentsInChildren<Collider>(true), "A presenter model has a collider");
            Assert.IsEmpty(holder.GetComponentsInChildren<NavMeshObstacle>(true));
            Assert.IsEmpty(holder.GetComponentsInChildren<MonoBehaviour>(true), "A presenter model carries behaviour");
            foreach (Transform t in holder.GetComponentsInChildren<Transform>(true))
                Assert.AreEqual(0, t.gameObject.layer, t.name + " is not on the default layer");

            Assert.IsTrue(Physics.Raycast(bot.Player.EyePosition, (scar.Point - bot.Player.EyePosition).normalized, out RaycastHit hit, 3f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Collide));
            Assert.AreSame(safe.gameObject, hit.collider.gameObject, "The drill in front of the door must not catch the interact ray");

            NavMeshHolder nav = Object.FindObjectsByType<NavMeshHolder>(FindObjectsInactive.Include).Single();
            Assert.AreEqual(nav.fingerprint, NavMeshHolder.Fingerprint(NavMesh.CalculateTriangulation()), "The NavMesh moved with the drill up");
            bot.Input.frame.interactHeld = false;
            yield return null;
        }

        [UnityTest]
        public IEnumerator Off_Shows_Nothing()
        {
            GearPresenter.Off = true;
            Safe safe = Object.FindAnyObjectByType<Safe>();
            inventory.SetLoadout(new[] { ToolId.Drill });
            Mount scar = StandAtSafe(safe);
            yield return bot.Wait(0.2f);
            bot.LookAt(scar.Point);
            yield return null;
            bot.Input.frame.interactHeld = true;
            yield return bot.Wait(0.5f);
            Assert.IsTrue(interactor.IsHolding, "Control: the hold runs");
            Assert.IsFalse(gear.DrillShown, "Off: nothing shown");
            Assert.IsNull(GameObject.Find("Gear (presenter)"), "Off: nothing made");
            bot.Input.frame.interactHeld = false;
            yield return null;
        }

        // ---- Helpers ----

        // Stands the player 1.0 m out from the safe's drill point, facing it.
        Mount StandAtSafe(Safe safe)
        {
            Mount scar = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
            Vector3 stand = scar.Point + scar.Normal * 1.0f;
            Assert.IsTrue(Physics.Raycast(stand + Vector3.up * 0.5f, Vector3.down, out RaycastHit floor, 3f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore));
            stand.y = floor.point.y + 0.02f;
            bot.Player.Teleport(stand, Mathf.Atan2(-scar.Normal.x, -scar.Normal.z) * Mathf.Rad2Deg);
            return scar;
        }

        void AssertBagOnFloor(string what)
        {
            GameObject bag = gear.BagModel;
            Assert.IsNotNull(bag, $"No {what} bag model");
            Assert.IsTrue(bag.activeInHierarchy);
            Assert.AreEqual(what == "open" ? "SM_Gear_Bag_Open" : "SM_Gear_Bag_Full", bag.name);
            Vector3 feet = bot.Player.transform.position;
            Assert.AreEqual(feet.y - 0.02f, bag.transform.position.y, 0.03f, $"The {what} bag is not on the floor");
            Vector3 flat = bag.transform.position - feet;
            flat.y = 0f;
            Assert.Less(flat.magnitude, 1.2f, $"The {what} bag is not beside the player");
            Assert.Greater(Vector3.Dot(bag.transform.up, Vector3.up), 0.999f, $"The {what} bag is not upright");
            // Resting on the floor: the lowest point of the drawn meshes (LOD0; the bag is upright, so the world box's
            // bottom is exact) on the floor under the bag, no gap and no sinking (batch 08b's body is at 0 by its build check).
            float lowest = bag.GetComponentsInChildren<MeshRenderer>().Where(r => r.enabled && !r.name.Contains("_LOD")).Min(r => r.bounds.min.y);
            Assert.IsTrue(Physics.Raycast(bag.transform.position + Vector3.up * 0.3f, Vector3.down, out RaycastHit floorHit, 1f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore),
                $"Control: floor under the {what} bag");
            Assert.AreEqual(floorHit.point.y, lowest, 0.0015f, $"The {what} bag's lowest point is {(lowest - floorHit.point.y) * 1000f:F1} mm off the floor");
            // The bag's own box, from its meshes in its own space (nothing here depends on the placeholder's shape).
            var b = new Bounds();
            bool first = true;
            foreach (MeshFilter f in bag.GetComponentsInChildren<MeshFilter>())
            {
                if (f.sharedMesh == null || !f.GetComponent<Renderer>().enabled) continue;
                Bounds m = f.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    Vector3 corner = m.center + Vector3.Scale(m.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                    Vector3 local = bag.transform.InverseTransformPoint(f.transform.TransformPoint(corner));
                    if (first) { b = new Bounds(local, Vector3.zero); first = false; }
                    else b.Encapsulate(local);
                }
            }

            Vector3 half = Vector3.Max(b.extents - new Vector3(0.03f, 0.03f, 0.03f), Vector3.one * 0.01f);
            Vector3 c = bag.transform.TransformPoint(b.center + Vector3.up * 0.03f);
            Collider[] hits = Physics.OverlapBox(c, half, bag.transform.rotation, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore);
            Assert.IsEmpty(hits.Select(h => h.name), $"The {what} bag runs into something");
        }
    }
}
