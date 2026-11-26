using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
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
    // M4.09 recovery suite (GDD 13.1 to 13.8): five alarm probe points in the night as built, the real panel, guard and
    // police live. The player is put at the probe point with that point's kit and access (how he got in is not the
    // probe); the alarm is raised by play; then the bot escapes through real input, sprinting, with part of the take.
    // Each must end Hot or Pursued, never Arrested. The recovery time is from the alarm to driving off.
    public class RecoveryTests
    {
        static readonly Vector3 VanStand = new Vector3(11.2f, 0f, -4.5f);
        static readonly Vector3 FrontDoorOutside = new Vector3(5f, 0f, -0.9f);
        static readonly Vector3 ShowcaseStand = new Vector3(7.6f, 0f, 1.75f);
        static readonly Vector3 BackDoorInside = new Vector3(4.4f, 0f, 13.2f);
        static readonly Vector3 BackDoorOutside = new Vector3(4.4f, 0f, 15.2f);
        static readonly Vector3 StockStand = new Vector3(8.4f, 0f, 10.5f);
        static readonly Vector3 SafeStand = new Vector3(8.3f, 0f, 13.3f);

        Bot bot;
        Inventory inventory;
        HeistState heist;
        AlarmPanel panel;
        Guard guard;
        float alarmAt;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            Session.Begin(LevelPhase.Night);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = Inventory.Of(bot.Player);
            heist = HeistState.Instance;
            panel = AlarmPanel.Instance;
            guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            alarmAt = -1f;
            heist.AlarmRaised += (kind, reason) => { if (alarmAt < 0f) alarmAt = Time.time; };
            yield return null;
            Assert.IsTrue(panel.IsSet, "Control: the panel is set");
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        // 1. Front door forced from the street (Z1, loud): the window piece through its showcase, out the way he came.
        [UnityTest]
        public IEnumerator Front_Door_Forced_Loud()
        {
            Loadout(ToolId.Crowbar);
            yield return GuardAtTheBack();
            Place(FrontDoorOutside, 0f);
            Door front = Door("Front Door");
            yield return Do(bot.Hold(front.leaf, front.Lock.SecondsWith(inventory.Equipped) + 0.1f));
            yield return Do(Open(front));
            AssertAlarm(AlarmKind.Loud, "Z1");
            bot.Input.frame.sprint = true;
            yield return Do(WindowPiece());
            yield return Do(Escape(FrontDoorOutside));
            yield return Done("1 front door forced (loud)");
        }

        // 2. Seen by the showroom camera (silent): in by the back door with the code, so the panel is unset; the camera
        // reports him; nothing on site changes. The piece, then out the back.
        [UnityTest]
        public IEnumerator Seen_By_The_Showroom_Camera_Silent()
        {
            Loadout(ToolId.LockPick);
            yield return GuardAtTheBack();
            Assert.IsTrue(panel.Disarm(panel.code), "Control: unset with the code (the way in is not the probe)");
            Place(new Vector3(4.4f, 0.02f, 6.2f), 180f);
            Door("Staff Door").Lock.Unlock(false, LockOpener.Card);
            yield return Do(bot.WalkTo(new Vector3(7.4f, 0f, 2.2f)));
            float waited = 0f;
            while (alarmAt < 0f && waited < 12f && !Over) { waited += Time.deltaTime; yield return null; }
            AssertAlarm(AlarmKind.Silent, "camera");
            Assert.IsFalse(heist.LockdownEngaged, $"Silent: no lockdown ({heist.Kind} '{heist.AlarmReason}', panel set {panel.IsSet})");
            yield return Do(WindowPiece());
            yield return Do(Escape(FrontDoorOutside));
            yield return Done("2 seen by the showroom camera (silent)");
        }

        // 3. Stockroom door forced from the workshop with the panel set (Z6, loud, lockdown); he is in the stockroom when
        // the door shuts behind him and the maglock holds: the break-glass on the stockroom side lets him out.
        [UnityTest]
        public IEnumerator Stockroom_Forced_Lockdown_Break_Glass_Out()
        {
            Loadout(ToolId.Crowbar);
            yield return GuardAt(new Vector3(1.9f, 0f, 10.75f));
            Door("Workshop Door").Lock.Unlock(false, LockOpener.Card);
            Place(new Vector3(8.35f, 0.02f, 8.6f), 0f);
            Door stockroom = Door("Stockroom Door");
            yield return Do(bot.Hold(stockroom.leaf, stockroom.Lock.SecondsWith(inventory.Equipped) + 0.1f));
            yield return Do(Open(stockroom));
            AssertAlarm(AlarmKind.Loud, "Z6");
            Assert.IsTrue(heist.LockdownEngaged, "Loud with power: lockdown");
            yield return Do(bot.WalkTo(StockStand));
            yield return Do(TakeNearest("watch box"));
            if (stockroom.IsOpen) yield return Do(bot.Interact(stockroom.leaf));
            yield return Do(bot.Wait(0.6f));
            Assert.IsTrue(stockroom.HeldShut, "Control: the shut door is held by its maglock");
            Collider release = GameObject.Find("Level/Security/Alarm/Break Glass Stockroom").GetComponent<Collider>();
            yield return Do(bot.WalkTo(new Vector3(8.7f, 0f, 10.05f)));
            yield return Do(bot.Interact(release));
            Assert.IsFalse(stockroom.HeldShut, "The break-glass releases the maglock from inside");
            yield return Do(Open(stockroom));
            yield return Do(Escape(BackDoorInside, BackDoorOutside));
            yield return Done("3 stockroom forced, lockdown, break-glass out (loud)");
        }

        // 4. Drilling the safe with the panel set (Z7 after 3 s, silent). The gold bar case is in the bag; the drill
        // brings the guard, so he stops once the sensor has felt it and runs for the back door with the gold.
        [UnityTest]
        public IEnumerator Drilling_The_Safe_Silent()
        {
            Loadout(ToolId.Drill);
            yield return GuardAt(new Vector3(5f, 0f, 1.4f));
            foreach (string name in new[] { "Workshop Door", "Stockroom Door", "Strong Room Door" })
            {
                Door door = Door(name);
                door.Lock.Unlock(false, LockOpener.Card);
                door.Open(door.DoorwayCenter - door.transform.forward);
            }

            Place(new Vector3(8.4f, 0.02f, 12.5f), 270f);
            yield return Do(bot.Wait(0.5f));
            yield return Do(TakeNearest("gold bar case"));
            Safe safe = GameObject.Find("Level/Ground/Props/Safe").GetComponent<Safe>();
            yield return Do(bot.WalkTo(SafeStand));
            yield return Do(bot.Hold(safe.GetComponent<Collider>(), EscalationRules.SeismicSeconds + 1f));
            AssertAlarm(AlarmKind.Silent, "safe (Z7 or the strong room camera)");
            yield return Do(Escape(BackDoorInside, BackDoorOutside));
            yield return Done("4 drilling the safe (silent)");
        }

        // 5. Seen by the guard in the corridor with a watch box (loud, chase): he runs for the front door.
        [UnityTest]
        public IEnumerator Seen_By_The_Guard_In_The_Corridor_Chase()
        {
            Loadout(ToolId.LockPick);
            foreach (string name in new[] { "Workshop Door", "Stockroom Door", "Staff Door" })
            {
                Door door = Door(name);
                door.Lock.Unlock(false, LockOpener.Card);
                door.Open(door.DoorwayCenter - door.transform.forward);
            }

            Place(StockStand + Vector3.up * 0.02f, 0f);
            yield return Do(TakeNearest("watch box"));
            NavMeshAgent agent = guard.GetComponent<NavMeshAgent>();
            agent.Warp(new Vector3(4.4f, 0f, 12.4f));
            guard.transform.rotation = Quaternion.Euler(0f, 180f, 0f);
            yield return Do(bot.WalkTo(new Vector3(4.4f, 0f, 7.8f)));
            bot.Player.SetLook(0f, 0f);
            float waited = 0f;
            while (guard.Current != Guard.State.Chase && waited < 8f && !Over) { waited += Time.deltaTime; yield return null; }
            Assert.AreEqual(Guard.State.Chase, guard.Current, "Control: the guard sees him and gives chase");
            AssertAlarm(AlarmKind.Loud, "guard");
            yield return Do(Escape(FrontDoorOutside));
            yield return Done("5 seen by the guard in the corridor (loud, chase)");
        }

        // ---------------------------------------------------------------------------------------------------------

        bool Over => heist.Current == HeistState.Phase.Ended;

        // The probe is played with the guard on another part of his round (he starts the night at the front door):
        // the night runs until his own patrol has taken him to the back half of the shop.
        IEnumerator GuardAtTheBack()
        {
            bot.Player.Teleport(new Vector3(-4f, 0.02f, -5f), 0f);
            for (float t = 0f; t < 120f; t += Time.deltaTime)
            {
                if (guard.Current == Guard.State.Patrol && guard.transform.position.z > 12f) yield break;
                yield return null;
            }

            Assert.Fail("Control: the guard's round never reached the back of the shop");
        }

        IEnumerator GuardAt(Vector3 waypoint)
        {
            NavMeshAgent agent = guard.GetComponent<NavMeshAgent>();
            agent.Warp(waypoint);
            yield return null;
        }

        IEnumerator Do(IEnumerator step)
        {
            var stack = new Stack<IEnumerator>();
            stack.Push(step);
            while (stack.Count > 0)
            {
                if (Over) yield break;
                IEnumerator top = stack.Peek();
                if (!top.MoveNext()) { stack.Pop(); continue; }
                if (top.Current is IEnumerator inner) stack.Push(inner);
                else yield return top.Current;
            }
        }

        void AssertAlarm(AlarmKind kind, string what)
        {
            if (Over) return;
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, $"Control: the {what} alarm was raised by play");
            Assert.AreEqual(kind, heist.Kind, $"Control: the {what} alarm is {kind}");
        }

        // Sprints out through the given points, around the side when he left by the back, and drives off.
        IEnumerator Escape(params Vector3[] through)
        {
            bot.Input.frame.sprint = true;
            foreach (Vector3 point in through) yield return bot.WalkTo(point);
            if (through.Last().z > 14f) yield return bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            yield return bot.WalkTo(VanStand);
            bot.Input.frame.sprint = false;
            yield return bot.Interact(GameObject.Find("Level/Heist/Getaway Van").GetComponent<Collider>());
        }

        IEnumerator Done(string probe)
        {
            yield return null;
            float recovery = alarmAt >= 0f ? Time.time - alarmAt : -1f;
            Debug.Log(string.Format(CultureInfo.InvariantCulture,
                "[DryRun] Recovery | {0} | alarm {1} '{2}' | outcome {3} | take {4:N0} | recovery {5:0.0} s | police stage {6}",
                probe, heist.Kind, heist.AlarmReason, heist.Result, heist.Loot, recovery, heist.Police != null ? heist.Police.Stage : -1));
            Assert.AreNotEqual(RunOutcome.Arrested, heist.Result, $"{probe}: arrested ({heist.Outcome})");
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current, $"{probe}: he never drove off ({bot.Room})");
            Assert.That(heist.Result, Is.EqualTo(RunOutcome.Hot).Or.EqualTo(RunOutcome.Pursued), $"{probe}: {heist.Result}");
            Assert.Greater(heist.Loot, 0, $"{probe}: escaped with nothing");
        }

        void Loadout(params ToolId[] tools) => Assert.IsTrue(inventory.SetLoadout(tools));

        void Place(Vector3 at, float yaw) => bot.Player.Teleport(at, yaw);

        static Door Door(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        IEnumerator Open(Door door)
        {
            if (door.IsOpen || door.HeldShut) yield break;
            yield return bot.Interact(door.leaf);
            yield return bot.Wait(0.3f);
        }

        IEnumerator WindowPiece()
        {
            Door showcase = GameObject.Find("Level/Ground/Props/Window East/Showcase East").GetComponent<Door>();
            yield return bot.WalkTo(ShowcaseStand);
            if (showcase.Lock.IsLocked) yield return bot.Hold(showcase.leaf, showcase.Lock.SecondsWith(inventory.Equipped) + 0.1f);
            if (!showcase.IsOpen) yield return bot.Interact(showcase.leaf);
            yield return bot.Wait(0.5f);
            yield return TakeNearest("display watch");
        }

        // Takes the nearest item with that label; an open door leaf hanging in the way is shut first, as a player would.
        IEnumerator TakeNearest(string label)
        {
            Loot item = Object.FindObjectsByType<Loot>(FindObjectsInactive.Exclude).Where(l => l.label == label)
                .OrderBy(l => Vector3.Distance(l.transform.position, bot.Player.EyePosition)).FirstOrDefault();
            Assert.IsNotNull(item, "No " + label);
            Collider body = item.GetComponent<Collider>();
            bot.LookAt(body.bounds.center);
            yield return null;
            if (Physics.Linecast(bot.Player.EyePosition, body.bounds.center, out RaycastHit hit, Sight.Mask, QueryTriggerInteraction.Collide))
            {
                Door door = hit.collider.GetComponentInParent<Door>();
                if (door != null && door.IsOpen && !door.name.StartsWith("Showcase"))
                {
                    yield return bot.Interact(door.leaf);
                    yield return bot.Wait(0.6f);
                }
            }

            int before = heist.Loot;
            yield return bot.Interact(body);
            if (!Over) Assert.AreEqual(before + item.value, heist.Loot, label + " not taken");
        }
    }
}
