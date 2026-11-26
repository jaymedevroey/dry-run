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
    // The window displays have closed backs (M4.11), so the shop is seen from the street only through the 0.5 m of
    // glass beside each display bed (east: x 6.2 to 6.7). The guard cases use that strip. No camera has a line to the
    // street through it within its range, so the camera case uses a fixture pane inside the showroom.
    public class GlassSightTests
    {
        // The east window's clear strip, beside the east display's side panel (x 6.7).
        const float StripX = 6.45f;
        static readonly Vector3 Pavement = new Vector3(StripX, 0.02f, -1.0f);
        static readonly Vector3 GuardInside = new Vector3(StripX, 0f, 2.5f);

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
        public IEnumerator Showroom_Camera_Sees_Through_A_Pane_And_Raises_A_Silent_Alarm()
        {
            w.Guard.gameObject.SetActive(false);
            SecurityCamera camera = GuardWorld.Camera("Camera Showroom");
            yield return w.Place(new Vector3(5.5f, 0.02f, 4.8f), 0f);
            Vector3 head = camera.head.position;
            Vector3 chest = w.Bot.Player.transform.position + Vector3.up * 0.95f;
            Assert.IsFalse(Physics.Linecast(head, chest, Sight.Mask, QueryTriggerInteraction.Ignore), "Control: an open line before the pane");

            // A fixture pane on the glass layer across the line, half way.
            GameObject pane = GameObject.CreatePrimitive(PrimitiveType.Cube);
            pane.name = "Test Pane";
            pane.layer = Sight.GlassLayer;
            pane.transform.position = Vector3.Lerp(head, chest, 0.5f);
            pane.transform.rotation = Quaternion.LookRotation(chest - head);
            pane.transform.localScale = new Vector3(1.6f, 1.6f, 0.02f);
            Physics.SyncTransforms();
            AssertGlassIsTheOnlyThingBetween(head, w.Bot.Player);

            camera.gameObject.SetActive(true);
            float elapsed = 0f;
            while (w.Heist.Current == HeistState.Phase.Stealth && elapsed < camera.period * 2f)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }

            Object.Destroy(pane);
            Assert.AreEqual(HeistState.Phase.Alarm, w.Heist.Current, "The camera never saw the player through the pane");
            Assert.AreEqual(SecurityCamera.Reason, w.Heist.AlarmReason);
            Assert.AreEqual(AlarmKind.Silent, w.Heist.Kind);
            Assert.Less(Vector3.Distance(w.Heist.AlarmSource.Value, camera.head.position), 0.01f);
            Assert.IsFalse(w.Heist.LockdownEngaged);
        }

        [UnityTest]
        public IEnumerator Guard_Sees_The_Street_Through_The_East_Window_And_Raises_A_Loud_Alarm()
        {
            yield return w.Place(Pavement, 0f);
            yield return w.Stage(GuardInside, Pavement);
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
            yield return w.Place(new Vector3(StripX, 0.02f, -0.45f), 0f);
            Vector3 eye = new Vector3(StripX, 1.6f, 0.45f);
            Assert.IsTrue(Physics.Linecast(eye, player.EyePosition, out RaycastHit hit, Sight.Mask, QueryTriggerInteraction.Ignore), "Control: the pane is between them");
            Assert.AreEqual(Sight.GlassLayer, hit.collider.gameObject.layer, $"Control: the first thing in the way is {hit.collider.name}, not glass");
            Assert.IsFalse(Sight.ClearLine(eye, player), "A line through glass is not a clear line for an arrest");
            Assert.IsTrue(Sight.CanSee(eye, Vector3.back, 90f, 11f, player, out _), "Control: he does see the player");
            Vector3 inside = new Vector3(5f, 1.6f, 1.9f);
            yield return w.Place(new Vector3(5f, 0.02f, 1.0f), 0f);
            Assert.IsTrue(Sight.ClearLine(inside, player), "Control: with nothing between them the line is clear");
        }

        [UnityTest]
        public IEnumerator A_Grille_Or_A_Shut_Door_Still_Blocks_Sight()
        {
            FirstPersonController player = w.Bot.Player;
            yield return w.Place(Pavement, 0f);
            Vector3 chest = player.transform.position + Vector3.up * 0.95f;
            Vector3 eye = GuardInside + Vector3.up * 1.6f;
            Assert.IsTrue(Sight.CanSee(eye, chest - eye, 90f, 11f, player, out _), "Control: seen through the pane");

            // A stand-in for a lowered grille (the real grilles cover the display beds, where no watcher looks through):
            // solid, on the default layer like the grille leaf, between the pane and the eye.
            GameObject grille = GameObject.CreatePrimitive(PrimitiveType.Cube);
            grille.name = "Test Grille";
            grille.transform.position = new Vector3(StripX, 1.25f, 0.15f);
            grille.transform.localScale = new Vector3(0.5f, 1.3f, 0.03f);
            Physics.SyncTransforms();
            Assert.IsFalse(Sight.CanSee(eye, chest - eye, 90f, 11f, player, out _), "Seen through the grille");
            Object.Destroy(grille);
            yield return null;

            Door staff = GuardWorld.DoorNamed("Staff Door");
            Assert.IsFalse(staff.IsOpen);
            yield return w.Place(new Vector3(4.4f, 0.02f, 8.6f), 0f);
            Vector3 corridor = new Vector3(4.4f, 1.6f, 5.6f);
            Assert.IsFalse(Sight.CanSee(corridor, Vector3.forward, 90f, 11f, player, out _), "Seen through the shut staff door");
            staff.Open(corridor);
            yield return w.Until(() => !staff.IsMoving, 2f, "The staff door did not open");
            Assert.IsTrue(Sight.CanSee(corridor, Vector3.forward, 90f, 11f, player, out _), "Control: the open doorway is seen through");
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
