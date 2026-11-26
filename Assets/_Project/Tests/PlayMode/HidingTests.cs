using System.Collections;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M4.06 hiding spots (GDD 13.7). The level package places the L1 spots; these tests place their own crouch spot at
    // the office desk, with the desk's collider off so nothing but the concealment rule stands between the guard's eye
    // and the player.
    public class HidingTests
    {
        static readonly Vector3 CorridorSpot = new Vector3(4.4f, 0f, 10.5f);
        static readonly Vector3 InSpot = new Vector3(0.8f, 0.02f, 10.8f);
        static readonly Vector3 Opening = new Vector3(1.6f, 0f, 10.8f);

        readonly GuardWorld w = new GuardWorld();
        HidingSpot spot;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return GuardWorld.Load(w);
            foreach (string path in new[] { "Level/Ground/Props/Office Desk", "Level/Loot/cash box", "Level/Pickups/Safe Code Note" })
            {
                GameObject thing = GameObject.Find(path);
                Assert.IsNotNull(thing, path);
                foreach (Collider collider in thing.GetComponentsInChildren<Collider>()) collider.enabled = false;
            }

            var host = new GameObject("Test Desk Spot");
            spot = host.AddComponent<HidingSpot>();
            spot.stance = HidingSpot.Stance.Crouch;
            spot.volume = new Bounds(new Vector3(0.8f, 0.4f, 10.8f), new Vector3(0.8f, 0.8f, 1.2f));
            spot.opening = Opening;
            spot.room = "Office";
            yield return null;
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            if (spot != null) Object.Destroy(spot.gameObject);
            yield return null;
        }

        [UnityTest]
        public IEnumerator Only_An_Eye_At_The_Opening_Or_A_Check_Sees_A_Hidden_Player()
        {
            yield return Hide();
            FirstPersonController player = w.Bot.Player;
            Assert.IsTrue(spot.Conceals(player), "Control: crouched in the volume is hidden");
            Assert.AreSame(spot, HidingSpot.Hiding(player));

            Vector3 chest = player.transform.position + Vector3.up * 0.55f;
            Vector3 far = new Vector3(3f, 1.6f, 10.8f);
            Assert.IsFalse(Physics.Linecast(far, chest, Sight.WatcherMask, QueryTriggerInteraction.Ignore), "Control: a clear line from 2 m");
            Assert.IsFalse(Sight.CanSee(far, chest - far, 90f, 11f, player, out _), "A standing eye 1.4 m from the opening sees in");

            Vector3 low = Opening + Vector3.up * 0.6f;
            Assert.IsTrue(Sight.CanSee(low, chest - low, 90f, 11f, player, out _), "An eye at the opening must see in");

            w.Bot.Input.frame.crouch = false;
            yield return w.Bot.Wait(0.5f);
            Assert.IsFalse(player.IsCrouching);
            Assert.IsFalse(spot.Conceals(player), "Standing in a crouch spot hides nothing");
            Assert.IsTrue(Sight.CanSee(far, player.EyePosition - far, 90f, 11f, player, out _));
        }

        [UnityTest]
        public IEnumerator Search_Passes_A_Hidden_Player_When_His_Last_Known_Position_Is_Elsewhere()
        {
            yield return Hide();
            Assert.IsFalse(w.Guard.LastKnown.HasValue);
            w.Guard.SearchFrom(CorridorSpot);
            CollectionAssert.Contains(w.Guard.SearchRooms, "Office", "Control: the office must be in the sweep");

            float closest = float.MaxValue, elapsed = 0f;
            bool exposed = false;
            FirstPersonController player = w.Bot.Player;
            while (w.Guard.Current == Guard.State.Search && elapsed < 70f)
            {
                elapsed += Time.deltaTime;
                Assert.IsTrue(spot.Conceals(player), "The player left the spot");
                Assert.AreEqual(0f, w.Guard.Meter, w.Describe($"Seen in the spot at {elapsed:0.0}s"));
                Vector3 eye = w.Guard.eye.position;
                Vector3 chest = player.transform.position + Vector3.up * 0.55f;
                closest = Mathf.Min(closest, GuardWorld.Flat(eye, chest));
                exposed |= Vector3.Distance(eye, chest) < w.Guard.range && Vector3.Angle(w.Guard.eye.forward, chest - eye) < w.Guard.fov * 0.5f &&
                           !Physics.Linecast(eye, chest, Sight.WatcherMask, QueryTriggerInteraction.Ignore);
                yield return null;
            }

            Assert.IsTrue(exposed, "The player was never in his cone with a clear line, so concealment was not tested");
            Assert.Less(closest, 2f, "He never came close to the desk");
            Assert.AreEqual(Guard.State.Patrol, w.Guard.Current, w.Describe("The search must pass and end"));
            Assert.AreEqual(HeistState.Phase.Stealth, w.Heist.Current);
        }

        [UnityTest]
        public IEnumerator Search_Checks_The_Spot_At_His_Last_Known_Position_And_Finds_The_Player()
        {
            Door office = GuardWorld.DoorNamed("Office Door");
            WorldState.Ensure().MarkAiOpened(office);
            office.Open(new Vector3(4.4f, 0f, 10.75f));
            yield return w.Place(new Vector3(1.3f, 0.02f, 10.8f), 270f);
            w.Bot.Input.frame.crouch = true;
            yield return w.Bot.Wait(0.4f);
            Vector3 stand = new Vector3(4.7f, 0f, 10.75f);
            yield return w.Stage(stand, new Vector3(1.3f, 0f, 10.8f));
            Quaternion facing = w.Guard.transform.rotation;
            for (float t = 0f; w.Guard.Current != Guard.State.Chase && t < 4f; t += Time.deltaTime)
            {
                w.Agent.Warp(stand);
                w.Guard.transform.rotation = facing;
                yield return null;
            }

            Assert.AreEqual(Guard.State.Chase, w.Guard.Current, w.Describe("Control: the guard must see the crouched player"));

            w.Bot.Input.frame.move = Vector2.up;
            yield return w.Until(() => w.Bot.Player.transform.position.x < 0.85f, 2f, "The player did not crawl in");
            w.Bot.Input.frame.move = Vector2.zero;
            Assert.IsTrue(spot.Conceals(w.Bot.Player), "Control: the player is hidden");
            Assert.AreEqual(Guard.State.Chase, w.Guard.Current, w.Describe("Caught before he got in"));
            Assert.Less(GuardWorld.Flat(w.Guard.LastKnown.Value, Opening), EscalationRules.HideCheckReach, "Control: he saw him go in");

            yield return w.Until(() => w.Guard.Current == Guard.State.Search, 6f, "Lost contact must start a search");
            float searchStart = Time.time;
            yield return w.Until(() => w.Guard.Current == Guard.State.Chase, 15f, "He did not check the spot and find the player");
            Assert.GreaterOrEqual(Time.time - searchStart, EscalationRules.HideCheckSeconds, "The check takes 1.5 s");
            Assert.Less(GuardWorld.Flat(w.Guard.transform.position, Opening), EscalationRules.HideExposure, "Found from the opening");
            yield return w.Until(() => w.Heist.Current == HeistState.Phase.Ended, 5f, "Found but not arrested");
            Assert.AreEqual("The guard caught you.", w.Heist.Outcome);
        }

        IEnumerator Hide()
        {
            yield return w.Place(InSpot, 90f);
            w.Bot.Input.frame.crouch = true;
            yield return w.Bot.Wait(0.4f);
            Assert.IsTrue(w.Bot.Player.IsCrouching);
        }
    }
}
