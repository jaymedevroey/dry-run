using System.Collections;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M4.15 glass (GDD 13.6): guards and cameras see through the shop windows; walls, doors and grilles still block.
    public class GlassSightTests
    {
        // On the pavement outside the east shop window, in the showroom camera's sweep through the pane.
        static readonly Vector3 Pavement = new Vector3(8.2f, 0.02f, -0.6f);

        readonly GuardWorld w = new GuardWorld();

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return GuardWorld.Load(w);
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Showroom_Camera_Sees_The_Street_Through_The_East_Window_And_Raises_A_Silent_Alarm()
        {
            w.Guard.gameObject.SetActive(false);
            SecurityCamera camera = GuardWorld.Camera("Camera Showroom");
            camera.gameObject.SetActive(true);
            yield return w.Place(Pavement, 0f);
            AssertGlassIsTheOnlyThingBetween(camera.head.position, w.Bot.Player);

            float elapsed = 0f;
            while (w.Heist.Current == HeistState.Phase.Stealth && elapsed < camera.period * 2f)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.AreEqual(HeistState.Phase.Alarm, w.Heist.Current, "The camera never saw the player through the window");
            Assert.AreEqual(SecurityCamera.Reason, w.Heist.AlarmReason);
            Assert.AreEqual(AlarmKind.Silent, w.Heist.Kind);
            Assert.Less(Vector3.Distance(w.Heist.AlarmSource.Value, camera.head.position), 0.01f);
            Assert.IsFalse(w.Heist.LockdownEngaged);
        }

        [UnityTest]
        public IEnumerator Guard_Sees_The_Street_Through_The_East_Window_And_Raises_A_Loud_Alarm()
        {
            yield return w.Place(new Vector3(7.7f, 0.02f, -0.8f), 0f);
            Vector3 stand = new Vector3(7.9f, 0f, 2.6f);
            yield return w.Stage(stand, new Vector3(7.7f, 0f, -0.8f));
            AssertGlassIsTheOnlyThingBetween(w.Guard.eye.position, w.Bot.Player);

            yield return w.Until(() => w.Heist.Current != HeistState.Phase.Stealth, 4f, "The guard never saw the player through the window");
            Assert.AreEqual(Guard.SawYou, w.Heist.AlarmReason);
            Assert.AreEqual(AlarmKind.Loud, w.Heist.Kind);
            Assert.AreEqual(Guard.State.Chase, w.Guard.Current);
        }

        // Close enough to grab, but the pane is between them: no arrest through the glass.
        [UnityTest]
        public IEnumerator Guard_Cannot_Arrest_Through_The_Glass()
        {
            FirstPersonController player = w.Bot.Player;
            yield return w.Place(new Vector3(7.7f, 0.02f, -0.45f), 0f);
            Vector3 eye = new Vector3(7.7f, 1.6f, 0.45f);
            Assert.IsTrue(Physics.Linecast(eye, player.EyePosition, Sight.Mask, QueryTriggerInteraction.Ignore), "Control: the pane is between them");
            Assert.IsFalse(Sight.ClearLine(eye, player), "A line through glass is not a clear line for an arrest");
            Assert.IsTrue(Sight.CanSee(eye, Vector3.back, 90f, 11f, player, out _), "Control: he does see the player");
            Vector3 inside = new Vector3(7.7f, 1.6f, 1.3f);
            yield return w.Place(new Vector3(7.7f, 0.02f, 0.5f), 0f);
            Assert.IsTrue(Sight.ClearLine(inside, player), "Control: with nothing between them the line is clear");
        }

        [UnityTest]
        public IEnumerator A_Grille_Or_A_Shut_Door_Still_Blocks_Sight()
        {
            FirstPersonController player = w.Bot.Player;
            SecurityCamera camera = GuardWorld.Camera("Camera Showroom");
            yield return w.Place(Pavement, 0f);
            Vector3 chest = player.transform.position + Vector3.up * 0.95f;
            Vector3 head = camera.head.position;
            Assert.IsTrue(Sight.CanSee(head, chest - head, camera.fov, camera.range, player, out _), "Control: seen through the pane");

            // A stand-in for the lowered grille (the Shutter is the alarm package's): solid, on the default layer,
            // between the pane and the display bed.
            GameObject grille = GameObject.CreatePrimitive(PrimitiveType.Cube);
            grille.name = "Test Grille";
            grille.transform.position = new Vector3(7.7f, 1.55f, 0.2f);
            grille.transform.localScale = new Vector3(3f, 1.9f, 0.04f);
            Physics.SyncTransforms();
            Assert.IsFalse(Sight.CanSee(head, chest - head, camera.fov, camera.range, player, out _), "Seen through the grille");
            Object.Destroy(grille);
            yield return null;

            Door staff = GuardWorld.DoorNamed("Staff Door");
            Assert.IsFalse(staff.IsOpen);
            yield return w.Place(new Vector3(4.4f, 0.02f, 8.6f), 0f);
            Vector3 eye = new Vector3(4.4f, 1.6f, 5.6f);
            Assert.IsFalse(Sight.CanSee(eye, Vector3.forward, 90f, 11f, player, out _), "Seen through the shut staff door");
            staff.Open(eye);
            yield return w.Until(() => !staff.IsMoving, 2f, "The staff door did not open");
            Assert.IsTrue(Sight.CanSee(eye, Vector3.forward, 90f, 11f, player, out _), "Control: the open doorway is seen through");
        }

        static void AssertGlassIsTheOnlyThingBetween(Vector3 eye, FirstPersonController player)
        {
            Vector3 chest = player.transform.position + Vector3.up * (player.IsCrouching ? 0.55f : 0.95f);
            Assert.IsTrue(Physics.Linecast(eye, chest, out RaycastHit hit, Sight.Mask, QueryTriggerInteraction.Ignore),
                "Control: something must stand between the watcher and the player");
            Assert.AreEqual(Sight.GlassLayer, hit.collider.gameObject.layer, $"The first thing in the way is {hit.collider.name}, not glass");
            Assert.IsFalse(Physics.Linecast(eye, chest, Sight.Mask & ~(1 << Sight.GlassLayer), QueryTriggerInteraction.Ignore),
                "Something besides the glass blocks the line");
        }
    }
}
