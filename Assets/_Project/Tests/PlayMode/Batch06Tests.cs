using System.Collections;
using System.Collections.Generic;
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
    // Batch 06 in the game (docs/art-review/Batch06_Architecture_UnityImport.md): the glazed front door lets sight through
    // its panes and not its frame; laminated glass (the door's pane and the shop windows) refuses the glass cutter and
    // cracks, then smashes, under the crowbar; the basement window's annealed pane is the cutter's one target and is cut
    // only once the light-well grate is lifted; a cut hole is noticed; the hatch rests ajar when unlatched; the door sign
    // follows the shop's hours. The player acts through the Bot's scripted input on the built level.
    public class Batch06Tests
    {
        const string FrontDoor = "Level/Doors/Front Door";
        const string UpperPane = FrontDoor + "/Pivot/Upper Pane";
        const string Grate = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";
        const string WindowLink = "Level/Traversals/Basement Window";
        static readonly Vector3 Street = new Vector3(5.0f, 0.02f, -1.4f);
        static readonly Vector3 WellStand = new Vector3(7f, 0.02f, 14.6f);

        Bot bot;
        Inventory inventory;
        Interactor interactor;
        readonly List<NoiseEvent> noises = new List<NoiseEvent>();

        IEnumerator Load(LevelPhase phase)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = bot.Player.GetComponent<Inventory>();
            interactor = bot.Player.GetComponent<Interactor>();
            Transform guard = GameObject.Find("Level/Security")?.transform.Find("Guard");
            if (guard != null) guard.gameObject.SetActive(false);
            yield return null;
        }

        [SetUp]
        public void SetUp()
        {
            Time.captureFramerate = 50;
            noises.Clear();
            Noise.Heard += noises.Add;
        }

        [TearDown]
        public void TearDown()
        {
            Noise.Heard -= noises.Add;
            Time.captureFramerate = 0;
        }

        static T Find<T>(string path) where T : Component
        {
            GameObject go = GameObject.Find(path);
            Assert.IsNotNull(go, path + " not found: rebuild the level");
            T c = go.GetComponent<T>();
            Assert.IsNotNull(c, path + " has no " + typeof(T).Name);
            return c;
        }

        IEnumerator Stand(Vector3 at, Vector3 lookAt)
        {
            Vector3 to = lookAt - at;
            bot.Player.Teleport(at, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg);
            yield return bot.Wait(0.2f);
            bot.LookAt(lookAt);
            yield return null;
            yield return null;
        }

        // ---- B1: sight through the front door's glass ----

        [UnityTest, Timeout(120000)]
        public IEnumerator Watchers_See_Through_The_Front_Door_Panes_But_Not_Its_Frame()
        {
            yield return Load(LevelPhase.Night);
            Door door = Find<Door>(FrontDoor);
            Assert.AreEqual(Sight.GlassLayer, door.leaf.gameObject.layer, "The leaf box must be glass to a watcher's eye");
            Assert.AreEqual(6, door.leafParts.Length, "Two stiles, three rails and the upper pane");
            Transform pivot = door.pivot;
            Vector3 inside = new Vector3(5.0f, 1.2f, 4f);
            // Through the upper pane, the lower pane, the hinge stile, the lock stile and the lock rail, from the pavement.
            Vector3 Through(float x, float y) => pivot.TransformPoint(new Vector3(x, y, 0f));
            Vector3 From(Vector3 at) => at + (at - inside).normalized * 2.5f;
            foreach ((string what, Vector3 at, bool seen) in new[]
            {
                ("upper pane", Through(0.5f, 1.4f), true), ("lower pane", Through(0.5f, 0.45f), true),
                ("hinge stile", Through(0.045f, 1.4f), false), ("lock stile", Through(1.015f, 1.4f), false),
                ("lock rail", Through(0.5f, 0.8f), false), ("top rail", Through(0.5f, 2.02f), false),
            })
            {
                Vector3 eye = From(at), target = at + (inside - at).normalized * 0.5f;
                bool watcher = !Physics.Linecast(eye, target, Sight.WatcherMask, QueryTriggerInteraction.Ignore);
                bool scout = !Physics.Linecast(eye, target, Sight.ThroughGlassMask, QueryTriggerInteraction.Ignore);
                bool body = !Physics.Linecast(eye, target, Sight.Mask, QueryTriggerInteraction.Ignore);
                Assert.AreEqual(seen, watcher, $"A guard's or camera's eye through the {what}");
                Assert.AreEqual(seen, scout, $"The scouting player's view through the {what}");
                Assert.IsFalse(body, $"The {what} must still stop a hand, a body and a sound");
            }

            // A guard in the showroom sees a player on the pavement through the glass; with the leaf opaque he would not.
            yield return Stand(Street, new Vector3(5f, 1.2f, 0f));
            Vector3 guardEye = new Vector3(5.0f, 1.65f, 3.5f);
            Assert.IsTrue(Sight.CanSee(guardEye, Vector3.back, 90f, 12f, bot.Player, out _), "A guard sees the player through the door's glass");
            door.leaf.gameObject.layer = 0;
            Physics.SyncTransforms();
            bool throughSolidLeaf = Sight.CanSee(guardEye, Vector3.back, 30f, 12f, bot.Player, out _);
            door.leaf.gameObject.layer = Sight.GlassLayer;
            Assert.IsFalse(throughSolidLeaf, "Control: a solid leaf hides him (the shop windows are out of this 30 degree cone)");
        }

        // ---- B1, B5: laminated glass refuses the cutter, cracks and smashes under the crowbar ----

        [UnityTest, Timeout(120000)]
        public IEnumerator The_Cutter_Is_Refused_On_The_Front_Door_And_The_Shop_Windows()
        {
            yield return Load(LevelPhase.Night);
            Door door = Find<Door>(FrontDoor);
            GlassPane doorPane = Find<GlassPane>(UpperPane);
            GlassPane window = Find<GlassPane>("Level/Security/Alarm/Shop Window West");
            inventory.SetLoadout(new[] { ToolId.GlassCutter });
            Assert.AreEqual(ToolId.GlassCutter, inventory.Equipped.id);

            foreach ((Vector3 stand, Collider target, string what) in new[]
            {
                (Street, doorPane.pane, "the front door's pane"),
                (Street, door.leafParts[1], "the front door's lock stile"),
                (new Vector3(2.3f, 0.02f, -1.4f), window.pane, "the west shop window"),
            })
            {
                yield return Stand(stand, target.bounds.center);
                Assert.IsNull(interactor.HoldPrompt, $"No cutter hold offered on {what}");
                yield return bot.Hold(target, 9f);
            }

            Assert.IsTrue(door.IsLocked, "The front door is still locked");
            Assert.IsFalse(door.Lock.WasForced);
            Assert.IsFalse(doorPane.Cracked || doorPane.Broken, "The door's laminated pane is untouched");
            Assert.IsFalse(window.Cracked || window.Broken, "The shop window is untouched");
            Assert.IsFalse(GlassPane.Cuts(inventory.Equipped, false), "The rule: the cutter does not cut laminated glass");
            Assert.IsTrue(GlassPane.Cuts(inventory.Equipped, true), "The rule: the cutter cuts annealed glass");
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator The_Front_Door_Pane_Cracks_Then_Smashes_Under_The_Crowbar_And_Z5_Hears_It()
        {
            yield return Load(LevelPhase.Night);
            Door door = Find<Door>(FrontDoor);
            GlassPane pane = Find<GlassPane>(UpperPane);
            PaneStates states = Find<PaneStates>(FrontDoor + "/Pivot/SM_Door_Leaf_Front_B");
            Sensor west = Find<Sensor>("Level/Security/Alarm/Glass Break West");
            inventory.SetLoadout(new[] { ToolId.Crowbar });
            yield return Stand(Street, pane.pane.bounds.center);
            Assert.AreEqual(PaneStates.State.Intact, states.Shown);
            Assert.AreEqual("Hold E: Crowbar (1.5 s)", interactor.HoldPrompt);

            yield return bot.Hold(pane.pane, 0.9f);
            Assert.IsTrue(pane.Cracked, "Past half the hold the laminated pane cracks");
            Assert.IsFalse(pane.Broken);
            Assert.AreEqual(PaneStates.State.Cracked, states.Shown, "The cracked pane shows its crazing");
            Assert.IsFalse(west.IsOpen, "A crack does not trip the acoustic detector");

            noises.Clear();
            yield return bot.Hold(pane.pane, 1.7f);
            Assert.IsTrue(pane.Broken, "The crowbar smashes the door's pane");
            Assert.AreEqual(PaneStates.State.Broken, states.Shown);
            Assert.IsTrue(noises.Exists(n => n.Source == NoiseSource.Glass && n.Radius >= 12f), "Smashing is loud (12 m)");
            Assert.IsTrue(west.IsOpen, "Z5's west detector hears the door's pane break");
            Assert.IsTrue(door.IsLocked && !door.IsOpen, "No reach-through: the door stays shut and locked");
            Assert.IsTrue(WorldState.Ensure().TryNotice(new Vector3(5f, 1.65f, 3f), Vector3.back, 90f, 10f, out WorldState.Anomaly a),
                "A guard in the showroom notices the smashed pane");
            Assert.AreEqual(WorldState.Kind.SmashedPane, a.kind);
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator A_Shop_Window_Shows_Intact_Cracked_And_Broken()
        {
            yield return Load(LevelPhase.Night);
            GlassPane pane = Find<GlassPane>("Level/Security/Alarm/Shop Window East");
            PaneStates states = Find<PaneStates>("Level/Security/Alarm/SM_Shopfront_Window_East");
            inventory.SetLoadout(new[] { ToolId.Crowbar });
            yield return Stand(new Vector3(7.7f, 0.02f, -1.3f), pane.pane.bounds.center);
            Assert.AreEqual(PaneStates.State.Intact, states.Shown);
            Assert.IsTrue(states.intact.activeSelf && !states.cracked.activeSelf && !states.broken.activeSelf);
            yield return bot.Hold(pane.pane, 0.9f);
            Assert.AreEqual(PaneStates.State.Cracked, states.Shown);
            Assert.IsTrue(!states.intact.activeSelf && states.cracked.activeSelf && !states.broken.activeSelf);
            yield return bot.Hold(pane.pane, 1.7f);
            Assert.AreEqual(PaneStates.State.Broken, states.Shown);
            Assert.IsTrue(!states.intact.activeSelf && !states.cracked.activeSelf && states.broken.activeSelf);
        }

        // ---- B2, B3: the grate first, then the annealed pane ----

        [UnityTest, Timeout(120000)]
        public IEnumerator The_Basement_Pane_Is_Cut_Only_After_The_Grate_Is_Lifted()
        {
            yield return Load(LevelPhase.Night);
            TraversalLink link = Find<TraversalLink>(WindowLink);
            Collider grate = GameObject.Find(Grate).GetComponent<Collider>();
            WindowStates states = Find<WindowStates>(WindowLink + "/SM_Window_Basement_A");
            Assert.AreSame(link.gate, grate.GetComponentInParent<Door>(), "The grate is the link's gate");
            Assert.IsFalse(link.Lock.laminated, "The basement pane is annealed float glass");
            inventory.SetLoadout(new[] { ToolId.GlassCutter });
            yield return Stand(WellStand, grate.bounds.center);
            Assert.AreEqual("Lift grate", interactor.Prompt);
            Assert.IsNull(interactor.HoldPrompt, "No cut through a shut grate");
            yield return bot.Hold(grate, 9f);
            Assert.IsTrue(link.Lock.IsLocked, "Nothing cut through 31 mm bars");
            Assert.IsTrue(link.GateShut);

            noises.Clear();
            yield return bot.Interact(grate);
            yield return bot.Wait(0.5f);
            Assert.IsTrue(link.gate.IsOpen, "The grate lifts by hand");
            Assert.IsFalse(bot.Player.IsTraversing, "Lifting the grate is all the first act does");
            Assert.IsTrue(noises.Exists(n => n.Source == NoiseSource.Door && n.Radius <= 3.01f), "Lifting it makes a small noise");
            Assert.IsTrue(link.Lock.IsLocked);

            bot.LookAt(grate.bounds.center);
            yield return null;
            yield return null;
            Assert.AreEqual("Hold E: Glass cutter (8 s)", interactor.HoldPrompt);
            yield return bot.Hold(grate, 8.3f);
            Assert.IsFalse(link.Lock.IsLocked, "Cut once the grate is up");
            Assert.IsTrue(link.Lock.WasForced, "A cut hole is damage");
            Assert.AreEqual(ToolId.GlassCutter, link.Lock.LastTool);
            Assert.AreEqual(WindowStates.State.Cut, states.Shown, "The pane shows the cut hole");
            Assert.IsTrue(states.cut.activeInHierarchy && !states.intact.activeInHierarchy);
        }

        [UnityTest, Timeout(120000)]
        public IEnumerator A_Cut_Hole_In_The_Basement_Window_Is_Noticed()
        {
            yield return Load(LevelPhase.Night);
            TraversalLink link = Find<TraversalLink>(WindowLink);
            Vector3 eye = new Vector3(8.35f, -2.6f + 1.65f, 12.0f);
            WorldState world = WorldState.Ensure();
            yield return bot.Wait(0.6f);
            Assert.IsFalse(world.TryNotice(eye, Vector3.forward, 90f, 10f, out _), "Control: nothing to notice before the cut");

            inventory.SetLoadout(new[] { ToolId.GlassCutter });
            Collider grate = GameObject.Find(Grate).GetComponent<Collider>();
            yield return Stand(WellStand, grate.bounds.center);
            yield return bot.Interact(grate);
            yield return bot.Wait(0.5f);
            yield return bot.Hold(grate, 8.3f);
            Assert.IsTrue(link.Lock.WasForced, "Control: cut");
            yield return bot.Wait(0.6f);
            Assert.IsTrue(world.TryNotice(eye, Vector3.forward, 90f, 10f, out WorldState.Anomaly a), "A guard in the utility sees the cut hole");
            Assert.AreEqual(WorldState.Kind.ForcedLock, a.kind);
            Assert.Less(Mathf.Abs(a.point.z - 14f), 0.3f, "What he sees is the pane, not the grate in the alley");
        }

        // ---- B4: the roof hatch ----

        [UnityTest, Timeout(120000)]
        public IEnumerator The_Roof_Hatch_Rests_Ajar_When_Unlatched_And_Opens_On_Its_Upstand()
        {
            yield return Load(LevelPhase.Night);
            Door lid = Find<Door>("Level/Traversals/Roof Hatch/Hatch Lid");
            HatchStates states = Find<HatchStates>("Level/Traversals/Roof Hatch/SM_Roof_Hatch_A");
            LockParts levers = states.GetComponent<LockParts>();
            Lock latch = Find<Lock>("Level/Traversals/Roof Hatch");
            Assert.AreEqual(1, latch.tier, "A tier 1 euro cylinder");
            Assert.Greater(lid.transform.position.y, 3.5f, "The lid hinges on the upstand, not the roof slab");
            Assert.IsNotNull(GameObject.Find("Level/Traversals/Roof Hatch/Hatch Upstand")?.GetComponent<Collider>(), "The upstand is solid on the roof");
            yield return null;
            Assert.IsTrue(latch.IsLocked);
            Assert.AreEqual(0f, states.ShownAngle, "Latched: shut");
            Assert.IsTrue(levers.ShowsLocked);

            latch.Unlock(false, LockOpener.Hand);
            yield return null;
            yield return null;
            Assert.AreEqual(8f, states.ShownAngle, 0.01f, "Unlatched: it rests ajar on its struts");
            Assert.IsFalse(levers.ShowsLocked, "The roof-side lever shows the latch released");
            Assert.IsFalse(lid.IsOpen, "Ajar is a look, not an open lid: its contact is not moved");

            lid.Open(lid.transform.position + Vector3.up);
            yield return bot.Wait(0.6f);
            Assert.AreEqual(0f, states.ShownAngle, "Opened by its Door, the lid follows the Door alone");
            Assert.Greater(Quaternion.Angle(Quaternion.identity, lid.pivot.localRotation), 80f);

            latch.Relock();
            lid.Close();
            yield return bot.Wait(0.6f);
            Assert.AreEqual(0f, states.ShownAngle);
            Assert.IsTrue(levers.ShowsLocked);
        }

        // ---- The sign ----

        [UnityTest, Timeout(120000)]
        public IEnumerator The_Door_Sign_Reads_Open_By_Day_And_Closed_By_Night()
        {
            yield return Load(LevelPhase.Day);
            PhaseSign sign = Find<PhaseSign>(FrontDoor + "/Pivot/SM_Door_Leaf_Front_B");
            yield return null;
            Assert.IsTrue(sign.ShowsOpen, "By day the sign reads OPEN");
            Quaternion day = sign.sign.rotation;

            yield return Load(LevelPhase.Night);
            sign = Find<PhaseSign>(FrontDoor + "/Pivot/SM_Door_Leaf_Front_B");
            yield return null;
            Assert.IsFalse(sign.ShowsOpen, "By night it reads CLOSED");
            Quaternion night = sign.sign.rotation;
            Assert.AreEqual(180f, Quaternion.Angle(day, night), 0.5f, "Turned half round on its cord");
            // The part's own axes are Blender's: take the direction that is up in the day pose and follow it.
            Vector3 upInPart = Quaternion.Inverse(day) * Vector3.up;
            Assert.Greater(Vector3.Dot(night * upInPart, Vector3.up), 0.99f, "It turns about the vertical cord, not upside down");
            Vector3 cord = sign.sign.TransformDirection(sign.axis);
            Assert.Greater(Mathf.Abs(Vector3.Dot(cord.normalized, Vector3.up)), 0.99f, "The turn axis is the cord");
        }
    }
}
