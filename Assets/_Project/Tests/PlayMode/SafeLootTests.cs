using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Art;
using DryRun.Gear;
using DryRun.Heist;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // Batch 05 in the game (docs/art-review/Batch05_SafeLoot.md, "Unity import and level package"): the safe as a body
    // with a door, the trays on its middle shelf, the drill seated on its Mount_Point, the open leaf as a wall, and every
    // piece of loot resting on what it lies on. Played through the Bot's scripted input on the built level, the guard
    // and the alarm switched off (Level/Security), so nothing but the safe decides.
    public class SafeLootTests
    {
        const float Millimetre = 0.001f;
        static readonly Vector3 FrontStand = PreparedPlayer.TrayStand;   // in front of the opening, south of the leaf

        Bot bot;
        Inventory inventory;
        Interactor interactor;
        Safe safe;
        SafeDoor door;
        bool wasOff;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            wasOff = GearPresenter.Off;
            GearPresenter.Off = false;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = bot.Player.GetComponent<Inventory>();
            interactor = bot.Player.GetComponent<Interactor>();
            GameObject.Find("Level/Security").SetActive(false);
            safe = GameObject.Find("Level/Ground/Props/Safe").GetComponent<Safe>();
            door = safe.GetComponent<SafeDoor>();
            Assert.IsNotNull(door, "The safe has no SafeDoor: rebuild the level");
            yield return null;
        }

        [TearDown]
        public void TearDown()
        {
            GearPresenter.Off = wasOff;
            Time.captureFramerate = 0;
        }

        IEnumerator Stand(Vector3 at, Vector3 lookAt)
        {
            Vector3 to = lookAt - at;
            bot.Player.Teleport(at + Vector3.up * 0.02f, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg);
            yield return bot.Wait(0.2f);
        }

        int Take => HeistState.Instance.Loot;

        // ---- Shut ----

        [UnityTest, Timeout(120000)]
        public IEnumerator The_Trays_Cannot_Be_Taken_While_The_Safe_Is_Shut()
        {
            Assert.AreEqual(3, safe.contents.Length, "Control: three trays in the safe");
            foreach (GameObject tray in safe.contents) Assert.IsFalse(tray.activeInHierarchy, "A tray shows in the shut safe");
            yield return Stand(FrontStand, safe.contents[1].transform.position);
            int before = Take;
            foreach (GameObject tray in safe.contents)
            {
                bot.LookAt(tray.GetComponent<Collider>().bounds.center);
                yield return null;
                yield return null;
                Assert.AreSame(safe, interactor.Current, $"Aimed at where {tray.name} lies, the shut safe must be what the eye meets");
                bot.Input.frame.interact = true;
                yield return bot.Wait(0.1f);
            }

            Assert.IsFalse(safe.IsOpen, "Control: no code, no drill");
            Assert.AreEqual(before, Take, "Nothing was taken from a shut safe");

            // Not only because the trays are switched off: shown by force, the shut door still stands between them and him.
            foreach (GameObject tray in safe.contents) tray.SetActive(true);
            Physics.SyncTransforms();
            foreach (GameObject tray in safe.contents)
            {
                bot.LookAt(tray.GetComponent<Collider>().bounds.center);
                yield return null;
                yield return null;
                Assert.AreSame(safe, interactor.Current, $"{tray.name} can be reached through the shut door");
            }
        }

        // ---- Open ----

        [UnityTest, Timeout(120000)]
        public IEnumerator The_Trays_Are_Taken_Through_The_Open_Door_And_Only_Through_It()
        {
            inventory.KnowsSafeCode = true;
            yield return Stand(FrontStand, safe.transform.position);
            yield return bot.Interact(safe.GetComponent<Collider>());
            Assert.IsTrue(safe.IsOpen, "Control: opened by the code");
            yield return bot.Wait(1.5f);
            Assert.IsTrue(door.Opened);
            Assert.AreEqual(1f, door.Swing, 1e-4f, "The door has swung open");

            // From the safe's south side (the corner under the camera's bracket) the side wall is in the way.
            yield return Stand(PreparedPlayer.SafeStand, safe.contents[0].transform.position);
            foreach (GameObject tray in safe.contents)
            {
                bot.LookAt(tray.GetComponent<Collider>().bounds.center);
                yield return null;
                yield return null;
                Assert.IsFalse(interactor.Current is Loot, $"{tray.name} is reached through the safe's side wall");
            }

            yield return Stand(FrontStand, safe.contents[1].transform.position);
            int before = Take;
            foreach (GameObject tray in safe.contents)
            {
                yield return bot.Interact(tray.GetComponent<Collider>());
                Assert.IsFalse(tray.activeSelf, $"{tray.name} was not taken from {FrontStand}");
            }

            Assert.AreEqual(before + 36000, Take, "Three trays of 12,000 (GDD 13.10)");
        }

        // ---- Drill ----

        [UnityTest, Timeout(300000)]
        public IEnumerator The_Drill_Seats_On_The_Safes_Mount_Point_And_Leaves_The_Drilled_Door()
        {
            GearPresenter gear = GearPresenter.Of(bot.Player);
            Assert.IsNotNull(gear);
            Transform scar = GearMounts.Find(safe.transform, GearMounts.SafeDrillScar);
            Transform mount = GearMounts.Find(safe.transform, GearMounts.SafeMountPoint);
            Assert.IsNotNull(scar, "The safe model has no Drill_Scar");
            Assert.IsNotNull(mount, "The safe model has no Mount_Point");
            Assert.Less(Vector3.Distance(scar.position, new Vector3(9f, 1.23f, 13.085f)), Millimetre, "Drill_Scar is not where metrics.json has it");
            Assert.Less(Vector3.Distance(mount.position, new Vector3(9f, 1.0925f, 13.085f)), Millimetre, "Mount_Point is not where metrics.json has it");

            inventory.SetLoadout(new[] { ToolId.Drill });
            Mount point = GearMounts.DrillPoint(safe, FrontStand);
            Assert.Less(Vector3.Distance(point.Point, scar.position), Millimetre, "The drill point is not the model's Drill_Scar");
            Assert.Greater(Vector3.Dot(point.Normal, Vector3.left), 0.9999f, "The drill point's normal is not out of the door (west)");
            yield return Stand(new Vector3(8.0f, 0f, 13.085f), point.Point);
            bot.LookAt(point.Point);
            yield return null;
            Assert.AreSame(safe, interactor.Current, "Control: aiming at the safe");
            bot.Input.frame.interactHeld = true;
            yield return null;
            yield return null;
            Assert.IsTrue(gear.DrillShown, "The drill is on the door while the hold runs");
            Assert.Less(Vector3.Distance(gear.Drill.MountPoint.position, mount.position), 2f * Millimetre,
                $"The drill's Mount_Point {gear.Drill.MountPoint.position:F4} is not on the safe's {mount.position:F4}");
            Assert.Greater(Vector3.Dot(gear.Drill.Root.transform.up, point.Normal), 0.9999f, "The feed axis is not square to the door");

            DamageMarks damage = safe.GetComponent<DamageMarks>();
            Transform face = GearMounts.Find(safe.transform, "Safe_Door_Face");
            Assert.IsTrue(face.gameObject.activeInHierarchy, "The intact face shows before the drill is through");
            Assert.IsTrue(damage.marks.All(m => !m.activeSelf), "Drilled parts before the drill is through");
            while (interactor.IsHolding) yield return null;
            bot.Input.frame.interactHeld = false;
            yield return null;
            Assert.IsTrue(safe.IsOpen, "Control: the drill opened the safe");
            Assert.IsTrue(damage.Shown, "The drilled state shows");
            Assert.IsFalse(face.gameObject.activeInHierarchy, "The intact face is still drawn over the drilled one");
            foreach (string part in new[] { "Safe_Door_Face_Drilled", "Safe_Drill_Damage", "Safe_Drill_Chips_Floor" })
            {
                Transform t = GearMounts.Find(safe.transform, part);
                Assert.IsTrue(t != null && t.gameObject.activeInHierarchy && t.GetComponent<Renderer>().enabled, part + " does not show");
            }
        }
        // ---- The open leaf ----

        [UnityTest, Timeout(120000)]
        public IEnumerator The_Open_Leaf_Stands_Where_The_Model_Swings_And_Blocks_The_Player()
        {
            // metrics.json door_swing: the leaf at 105 degrees lies in x 8.309 to 8.996, z 13.397 to 13.730 with its hardware.
            var leafMin = new Vector3(8.309f, 0.122f, 13.397f);
            var leafMax = new Vector3(8.996f, 1.543f, 13.73f);
            inventory.KnowsSafeCode = true;
            yield return Stand(FrontStand, safe.transform.position);
            yield return bot.Interact(safe.GetComponent<Collider>());
            Assert.IsTrue(safe.IsOpen, "Control: opened by the code");
            yield return bot.Wait(1.5f);

            // The metrics box is sampled on every third vertex every degree (its note), so it is good to a few centimetres:
            // the model's own leaf, turned on its own hinge, lies 26 to 28 mm south of it at 105 degrees.
            Bounds drawn = Union(door.doorPart.GetComponentsInChildren<MeshRenderer>().Where(r => r.enabled && r.gameObject.activeInHierarchy));
            Assert.Less((drawn.min - leafMin).magnitude, 0.035f, $"The model's open door {drawn.min:F3}..{drawn.max:F3} is not where its metrics put it {leafMin:F3}..{leafMax:F3}");
            Assert.Less((drawn.max - leafMax).magnitude, 0.035f, $"The model's open door {drawn.min:F3}..{drawn.max:F3} is not where its metrics put it {leafMin:F3}..{leafMax:F3}");
            Collider leaf = door.leafPivot.GetComponentInChildren<Collider>();
            Assert.IsTrue(leaf != null && leaf.enabled && leaf.gameObject.activeInHierarchy, "The open leaf has no collider");
            Bounds body = leaf.bounds;
            Assert.Greater(body.min.x, leafMin.x - 0.02f, "The leaf collider stands outside the drawn door");
            Assert.Less(body.max.z, leafMax.z + 0.02f, "The leaf collider stands outside the drawn door");
            Assert.Less(body.min.z, 13.42f, "The leaf collider does not cover the drawn door's south edge");

            // He walks at the leaf from in front of the safe for 3 s, always toward the nearest point of its body. The leaf's
            // face runs at a slant (it stands at 105 degrees), so he slides along it; he must never be inside it.
            Vector3 start = new Vector3(8.62f, 0f, 12.95f);
            yield return Stand(start, start + Vector3.forward);
            CharacterController capsule = bot.Player.GetComponent<CharacterController>();
            float nearest = float.MaxValue;
            Vector3 at = start;
            for (int i = 0; i < 150; i++)
            {
                Vector3 p = bot.Player.transform.position + Vector3.up * 0.9f;
                Vector3 to = leaf.ClosestPoint(p) - p;
                to.y = 0f;
                if (to.magnitude < nearest) { nearest = to.magnitude; at = bot.Player.transform.position; }
                bot.Player.SetLook(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f);
                bot.Input.frame.move = Vector2.up;
                yield return null;
            }

            bot.Input.frame.move = Vector2.zero;
            Assert.Greater(nearest, capsule.radius - 0.03f, $"He walked into the open leaf: {nearest:F3} m from it at {at:F3}");
            Assert.Less(nearest, capsule.radius + 0.06f, $"Control: he walked up to the leaf (nearest {nearest:F3} m)");
        }

        // ---- Every piece on its surface ----

        [UnityTest, Timeout(120000)]
        public IEnumerator Every_Loot_Piece_Rests_On_What_It_Lies_On()
        {
            inventory.KnowsSafeCode = true;
            yield return Stand(FrontStand, safe.transform.position);
            yield return bot.Interact(safe.GetComponent<Collider>());
            Assert.IsTrue(safe.IsOpen, "Control: opened by the code");
            yield return bot.Wait(1.5f);
            Physics.SyncTransforms();

            var report = new List<string>();
            Loot[] loot = Object.FindObjectsByType<Loot>(FindObjectsInactive.Include);
            Assert.AreEqual(8, loot.Length, "Control: three trays, two watch boxes, the gold bar case, the cash box, the window watch and nothing else");
            Assert.AreEqual(55000, loot.Sum(l => l.value), "The full take (GDD 13.11)");
            Assert.AreEqual(1f, loot.Sum(l => l.load), 1e-4f, "The full take is one bag (GDD 13.13 #17)");
            foreach (Loot item in loot)
            {
                Assert.IsTrue(item.gameObject.activeInHierarchy, item.label + " is not out (control)");
                Collider box = item.GetComponent<Collider>();
                float surface = SurfaceUnder(box);
                if (float.IsNaN(surface)) { report.Add($"{item.label}: nothing under it"); continue; }
                if (Mathf.Abs(box.bounds.min.y - surface) > 1.5f * Millimetre)
                    report.Add($"{item.label}: pick-up box bottom {box.bounds.min.y:F4}, surface {surface:F4}");
                Renderer[] drawn = item.GetComponentsInChildren<MeshRenderer>().Where(r => r.enabled && !r.name.Contains("_LOD")).ToArray<Renderer>();
                if (drawn.Length == 0) { report.Add($"{item.label}: no model"); continue; }
                float lowest = drawn.Min(r => r.bounds.min.y);
                // The window watch is worn on its cuff (SM_Prop_WatchStand_A): the cuff rests on the bed, the watch on the cuff.
                if (item.label == "display watch")
                {
                    Renderer cuff = GameObject.Find("Level/Ground/Props/Window East/SM_Prop_WatchStand_A")?.GetComponentInChildren<MeshRenderer>();
                    if (cuff == null) { report.Add("display watch: no cuff"); continue; }
                    if (Mathf.Abs(cuff.bounds.min.y - surface) > 1.5f * Millimetre) report.Add($"the cuff: lowest {cuff.bounds.min.y:F4}, bed {surface:F4}");
                    if (lowest < cuff.bounds.min.y) report.Add($"display watch: lowest {lowest:F4} below its cuff's {cuff.bounds.min.y:F4}");
                    continue;
                }

                if (Mathf.Abs(lowest - surface) > 1.5f * Millimetre)
                    report.Add($"{item.label} at {item.transform.position:F3}: model's lowest point {lowest:F4}, surface {surface:F4} ({(lowest - surface) * 1000f:F1} mm)");
            }

            Assert.IsEmpty(report, string.Join("\n", report));
        }

        // The top of the first solid thing under the middle of a box's bottom that is not the box (or its model), or NaN.
        static float SurfaceUnder(Collider box)
        {
            Bounds b = box.bounds;
            Vector3 from = new Vector3(b.center.x, b.min.y + 0.01f, b.center.z);
            foreach (RaycastHit hit in Physics.RaycastAll(from, Vector3.down, 1.5f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore).OrderBy(h => h.distance))
                if (hit.collider != box && hit.collider.GetComponent<Loot>() == null) return hit.point.y;
            return float.NaN;
        }

        static Bounds Union(IEnumerable<Renderer> renderers)
        {
            Bounds b = default;
            bool first = true;
            foreach (Renderer r in renderers)
            {
                if (first) { b = r.bounds; first = false; }
                else b.Encapsulate(r.bounds);
            }

            return b;
        }
    }
}