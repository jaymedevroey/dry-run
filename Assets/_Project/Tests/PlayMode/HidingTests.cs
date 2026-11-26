using System.Linq;
using System.Collections;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M4.06 hiding spots (GDD 13.7), on the level's own office desk knee-hole (EscapePass). Its top is 0.72 m, under the
    // crouching capsule, so the player gets in through the spot's hide pose: crouch at the opening, interact, crawl in.
    public class HidingTests
    {
        static readonly Vector3 CorridorSpot = new Vector3(4.4f, 0f, 10.5f);
        const string DeskSpot = "Office Desk Knee-hole";

        readonly GuardWorld w = new GuardWorld();
        HidingSpot spot;
        Vector3 Opening => spot.opening;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return GuardWorld.Load(w);
            spot = HidingSpot.All.FirstOrDefault(s => s.name == DeskSpot);
            Assert.IsNotNull(spot, "The level has no " + DeskSpot);
            Assert.IsTrue(spot.NeedsPose, "The knee-hole is lower than a crouch: it must hold the player in its pose");
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Only_An_Eye_At_The_Opening_Or_A_Check_Sees_A_Hidden_Player()
        {
            yield return Hide();
            FirstPersonController player = w.Bot.Player;
            Assert.IsTrue(spot.Conceals(player), "Control: in the pose in the volume is hidden");
            Assert.AreSame(spot, HidingSpot.Hiding(player));
            Assert.Less(player.EyePosition.y, spot.volume.max.y, "The eye is under the desk top");
            Vector3 held = player.transform.position;
            w.Bot.Input.frame.move = Vector2.up;
            yield return w.Bot.Wait(0.5f);
            w.Bot.Input.frame.move = Vector2.zero;
            Assert.Less(Vector3.Distance(held, player.transform.position), 0.01f, "The pose holds him in place");

            // A low eye 1.4 m out from the opening, with nothing solid between it and the chest under the desk.
            Vector3 chest = player.transform.position + Vector3.up * 0.55f;
            Vector3 far = new Vector3(Opening.x + 1.4f, 0.5f, chest.z);
            Assert.IsFalse(Physics.Linecast(far, chest, Sight.WatcherMask, QueryTriggerInteraction.Ignore), "Control: a clear line from 1.4 m");
            Assert.IsFalse(Sight.CanSee(far, chest - far, 90f, 11f, player, out _), "An eye 1.4 m from the opening sees in");

            Vector3 low = Opening + Vector3.up * 0.6f;
            Assert.IsTrue(Sight.CanSee(low, chest - low, 90f, 11f, player, out _), "An eye at the opening must see in");

            w.Bot.Input.frame.interact = true;
            yield return w.Until(() => player.HiddenIn == null && !player.IsTraversing, 3f, "Interact did not crawl him out");
            Assert.Less(GuardWorld.Flat(player.transform.position, Opening), 0.05f, "He comes out at the opening");
            Assert.IsFalse(spot.Conceals(player), "Out of the spot hides nothing");
            Vector3 standing = new Vector3(Opening.x + 1.4f, 1.6f, Opening.z);
            Assert.IsTrue(Sight.CanSee(standing, player.EyePosition - standing, 90f, 11f, player, out _), "Control: seen once out");
        }

        [UnityTest]
        public IEnumerator Search_Passes_A_Hidden_Player_When_His_Last_Known_Position_Is_Elsewhere()
        {
            yield return Hide();
            // Once he is in, the desk and what stands on it stop blocking lines, so nothing but the concealment rule
            // stands between the guard's eye and the player (the desk alone hides him from a standing eye).
            foreach (string path in new[] { "Level/Ground/Props/Office Desk", "Level/Loot/cash box", "Level/Pickups/Safe Code Note" })
            {
                GameObject thing = GameObject.Find(path);
                Assert.IsNotNull(thing, path);
                foreach (Collider collider in thing.GetComponentsInChildren<Collider>()) collider.enabled = false;
            }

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
            Vector3 atOpening = Opening + new Vector3(0.3f, 0.02f, 0f);
            yield return w.Place(atOpening, 270f);
            w.Bot.Input.frame.crouch = true;
            yield return w.Bot.Wait(0.4f);
            Vector3 stand = new Vector3(4.7f, 0f, 10.75f);
            yield return w.Stage(stand, atOpening);
            Quaternion facing = w.Guard.transform.rotation;
            for (float t = 0f; w.Guard.Current != Guard.State.Chase && t < 4f; t += Time.deltaTime)
            {
                w.Agent.Warp(stand);
                w.Guard.transform.rotation = facing;
                yield return null;
            }

            Assert.AreEqual(Guard.State.Chase, w.Guard.Current, w.Describe("Control: the guard must see the crouched player"));

            // He is held in the office doorway while the player crawls in: he sees him go in.
            w.Bot.LookAt(spot.volume.center);
            yield return null;
            w.Bot.Input.frame.interact = true;
            for (float t = 0f; !spot.Conceals(w.Bot.Player) && t < 3f; t += Time.deltaTime)
            {
                w.Agent.Warp(stand);
                w.Guard.transform.rotation = facing;
                yield return null;
            }

            Assert.IsTrue(spot.Conceals(w.Bot.Player), "Control: the player is hidden");
            Assert.AreEqual(Guard.State.Chase, w.Guard.Current, w.Describe("Caught before he got in"));
            Assert.Less(GuardWorld.Flat(w.Guard.LastKnown.Value, Opening), EscalationRules.HideCheckReach, "Control: he saw him go in");

            yield return w.Until(() => w.Guard.Current == Guard.State.Search, 6f, "Lost contact must start a search");
            float searchStart = Time.time;
            yield return w.Until(() => w.Guard.Current == Guard.State.Chase || w.Heist.Current == HeistState.Phase.Ended, 15f,
                "He did not check the spot and find the player");
            Assert.GreaterOrEqual(Time.time - searchStart, EscalationRules.HideCheckSeconds, "The check takes 1.5 s");
            Assert.Less(GuardWorld.Flat(w.Guard.transform.position, Opening), EscalationRules.HideExposure + 0.3f, "Found from the opening");
            yield return w.Until(() => w.Heist.Current == HeistState.Phase.Ended, 5f, "Found but not arrested");
            Assert.AreEqual(RunOutcome.Arrested, w.Heist.Result);
            Assert.AreEqual("The guard caught you.", w.Heist.Outcome);
        }

        // Crouched at the opening, aim at the space under the desk and interact: he crawls in and lies there.
        IEnumerator Hide()
        {
            yield return w.Place(Opening + new Vector3(0.3f, 0.02f, 0f), 270f);
            w.Bot.Input.frame.crouch = true;
            yield return w.Bot.Wait(0.4f);
            Assert.IsTrue(w.Bot.Player.IsCrouching);
            yield return w.Bot.Interact(spot.GetComponent<Collider>());
            yield return w.Until(() => w.Bot.Player.HiddenIn == spot && !w.Bot.Player.IsTraversing, 4f, "He did not crawl into the spot");
        }
    }
}
