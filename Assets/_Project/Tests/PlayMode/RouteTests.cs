using System.Collections;
using System.Collections.Generic;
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
    // M4 rewrite (TDD 8d): the prepared routes A, B and C of GDD 13.12, played from the street through real input with
    // the alarm live and the lock work checked against the tool table the route solver prices (Builds/routes.txt), and
    // the blind crowbar window route, which raises the alarm at the pane and finds the secure wing held. The guard and
    // the cameras are off: these cover locks, alarm and preparation, not stealth.
    public class RouteTests
    {
        const string Ladder = "Level/Traversals/Roof Ladder/Ladder";
        const string LadderTop = "Level/Traversals/Roof Ladder/Ladder Top";
        const string HatchLid = "Level/Traversals/Roof Hatch/Hatch Lid/Pivot/Leaf";
        const string HatchLadder = "Level/Traversals/Roof Hatch/Hatch Ladder";
        const string Grate = "Level/Traversals/Basement Window/Well Grate/Pivot/Leaf";
        const string Showcase = "Level/Ground/Props/Window East/Showcase East";
        const string Checklist = "Security/Alarm/Closing Checklist";
        const string SafeNote = "Pickups/Safe Code Note";

        static readonly Vector3 LadderFoot = new Vector3(1.8f, 0f, 14.7f);
        static readonly Vector3 HatchStand = new Vector3(2f, 3.2f, 13.05f);
        static readonly Vector3 WellStand = new Vector3(7f, 0f, 14.6f);
        static readonly Vector3 SafeStand = new Vector3(8.4f, 0f, 13.0f);   // in front of the safe, clear of its open leaf
        static readonly Vector3 VanStand = new Vector3(11.2f, 0f, -4.5f);
        static readonly Vector3 KeypadStand = new Vector3(4.75f, 0f, 13.3f);
        static readonly Vector3 FuseStand = new Vector3(9.2f, -2.6f, 11.3f);
        static readonly Vector3 ShowcaseStand = new Vector3(7.6f, 0f, 1.75f);
        static readonly Vector3 BehindGuard = new Vector3(4.4f, 0f, 9.1f);

        Bot bot;
        Inventory inventory;
        Interactor interactor;
        HeistState heist;
        AlarmPanel panel;
        float lockSeconds;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            lockSeconds = 0f;
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        // The night with what the day taught (intel records, an unlatched lock), the guard and the cameras switched off.
        IEnumerator Night(string[] learned, string unlatched = null, bool withGuard = false)
        {
            Session.Begin(LevelPhase.Night);
            if (learned.Length > 0)
            {
                SceneManager.LoadScene("Jeweller");
                yield return null;
                yield return null;
                foreach (IntelSubject subject in Object.FindObjectsByType<IntelSubject>(FindObjectsInactive.Include))
                    if (System.Array.IndexOf(learned, subject.id) >= 0) Session.Intel.Learn(subject.Describe());
                Assert.AreEqual(learned.Length, Session.Intel.Count, "Control: every day record found");
            }

            if (unlatched != null) Session.Unlatched.Add(unlatched);
            Session.Load(LevelPhase.Night);
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = Inventory.Of(bot.Player);
            interactor = bot.Player.GetComponent<Interactor>();
            heist = HeistState.Instance;
            panel = AlarmPanel.Instance;
            foreach (SecurityCamera camera in Object.FindObjectsByType<SecurityCamera>()) camera.gameObject.SetActive(false);
            Guard guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            guard.enabled = false;
            guard.GetComponent<NavMeshAgent>().enabled = false;
            if (withGuard) guard.transform.SetPositionAndRotation(new Vector3(4.4f, 0f, 8.0f), Quaternion.Euler(0f, 180f, 0f));
            else guard.gameObject.SetActive(false);
            yield return null;
            Assert.IsNotNull(panel, "The alarm panel");
            Assert.IsTrue(panel.IsSet, "The panel is set at night");
        }

        // A: checklist (code) and safe code note by day; at night pick the back door, the code at the keypad inside the
        // 30 s, pick the secure doors, the safe by code. Everything, and no alarm all night.
        [UnityTest]
        public IEnumerator Route_A_Code_Takes_Everything_Without_An_Alarm()
        {
            yield return Night(new[] { Checklist, SafeNote });
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick }));
            Assert.AreEqual(ToolId.LockPick, inventory.Equipped.id, "SetLoadout equips the first tool");
            Assert.IsTrue(inventory.KnowsSafeCode, "The safe code from the day note");

            yield return AroundTheSide();
            yield return Through("Back Door", "Alley", 14f);
            Door back = DoorAt("Back Door");
            yield return bot.Interact(back.leaf);
            float opened = Time.time;
            Assert.IsTrue(back.IsOpen);
            Assert.Greater(panel.EntryDelayRemaining, 0f, "The entry delay runs");
            yield return bot.WalkTo(KeypadStand);
            yield return bot.Interact(Handle("Level/Security/Alarm/Keypad"));
            Assert.IsFalse(panel.IsSet, "The code from the checklist unset the panel");
            Assert.Less(Time.time - opened, EscalationRules.EntryDelaySeconds, "Inside the entry delay");

            yield return TakeTheSecureWing(6f, 14f);
            yield return Through("Office Door", "Corridor", 6f);
            yield return Take("cash box", new Vector3(1.9f, 0f, 10.8f));
            yield return Through("Staff Door", "Corridor", 6f);
            yield return TakeTheWindowPiece(6f);

            Assert.AreEqual(14f + 6f + 14f + 14f + 6f + 6f + 6f, lockSeconds, 0.001f, "Lock work at the tool table's prices");
            Assert.AreEqual(55000, heist.Loot);
            yield return bot.WalkTo(new Vector3(4.4f, 0f, 13f));
            yield return LeaveInTheVan();
            Assert.AreEqual(RunOutcome.Clean, heist.Result, "Quiet all night: " + heist.AlarmReason);
            Assert.AreEqual(0, ForcedLocks().Count, "A pick and codes leave no damage: " + string.Join(", ", ForcedLocks()));
        }

        // B: the hatch unlatched by day (omitted at closing) and the safe code note; at night in by the hatch, lift the
        // guard's card, the card through every door, the safe by code, out by the hatch. No tool.
        [UnityTest]
        public IEnumerator Route_B_Hatch_Ajar_And_The_Guards_Card_Take_Everything_With_No_Tool()
        {
            yield return Night(new[] { SafeNote }, "Traversals/Roof Hatch", true);
            Assert.IsTrue(inventory.SetLoadout(new ToolId[0]));
            Assert.IsFalse(LockAt("Level/Traversals/Roof Hatch").IsLocked, "Unlatched by day");

            yield return AroundTheSide();
            yield return bot.WalkTo(LadderFoot);
            yield return bot.Use(Handle(Ladder));
            Vector3 ladderHead = bot.Player.transform.position;
            yield return bot.WalkTo(HatchStand);
            yield return bot.Use(Handle(HatchLid));
            Assert.AreEqual("Staff Room", bot.Room);
            Vector3 underHatch = bot.Player.transform.position;
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "The hatch zone was omitted at closing");

            Pickpocket belt = GameObject.Find("Level/Security/Guard").GetComponentInChildren<Pickpocket>();
            yield return bot.WalkTo(BehindGuard);
            yield return bot.Interact(belt.GetComponent<Collider>());
            Assert.AreEqual(2, inventory.KeyLevel, "The guard's card, lifted from behind");
            belt.transform.parent.gameObject.SetActive(false);   // he walks on; his patrol is not what this covers

            yield return TakeTheSecureWing(0f, 0f);
            yield return Take("cash box", new Vector3(1.9f, 0f, 10.8f));
            yield return TakeTheWindowPiece(0f);
            Assert.AreEqual(0f, lockSeconds);
            Assert.AreEqual(55000, heist.Loot);

            yield return bot.WalkTo(underHatch);
            yield return bot.Use(Handle(HatchLadder));
            yield return bot.WalkTo(ladderHead);
            yield return bot.Use(Handle(LadderTop));
            Assert.AreEqual("Alley", bot.Room);
            yield return LeaveInTheVan();
            Assert.AreEqual(RunOutcome.Clean, heist.Result, "Quiet all night: " + heist.AlarmReason);
            Assert.AreEqual(0, ForcedLocks().Count);
        }

        // C: fuse box and BATTERY FAULT by day, the safe code note; at night pick the back door, cut the power inside the
        // 30 s, pick the secure doors and shut them again, the safe by code.
        [UnityTest]
        public IEnumerator Route_C_Power_Cut_Inside_The_Entry_Delay_Takes_Everything()
        {
            yield return Night(new[] { SafeNote });
            Assert.IsFalse(panel.standbyBattery, "Control: no standby battery on L1");
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick }));
            Assert.AreEqual(ToolId.LockPick, inventory.Equipped.id, "SetLoadout equips the first tool");

            yield return AroundTheSide();
            yield return Through("Back Door", "Alley", 14f);
            Door back = DoorAt("Back Door");
            yield return bot.Interact(back.leaf);
            float opened = Time.time;
            yield return bot.WalkTo(FuseStand);
            yield return bot.Interact(Handle("Level/Basement/Props/Fuse Box"));
            Assert.IsFalse(heist.PowerOn);
            Assert.IsFalse(panel.Powered, "No mains and no battery: every zone is dead");
            Assert.Less(Time.time - opened, EscalationRules.EntryDelaySeconds, "The fuse box inside the entry delay");

            yield return TakeTheSecureWing(6f, 14f);

            // Shut the picked secure doors again, so power coming back finds no open zone.
            yield return Shut("Strong Room Door", new Vector3(8.35f, 0f, 10.6f));
            yield return Shut("Stockroom Door", new Vector3(8.35f, 0f, 8.6f));
            yield return Through("Office Door", "Corridor", 6f);
            yield return Take("cash box", new Vector3(1.9f, 0f, 10.8f));
            yield return Through("Staff Door", "Corridor", 6f);
            yield return TakeTheWindowPiece(6f);
            Assert.AreEqual(55000, heist.Loot);
            Assert.IsFalse(DoorAt("Stockroom Door").IsOpen || DoorAt("Strong Room Door").IsOpen);
            yield return bot.WalkTo(new Vector3(4.4f, 0f, 13f));
            yield return LeaveInTheVan();
            Assert.AreEqual(14f + 6f + 14f + 14f + 6f + 6f + 6f, lockSeconds, 0.001f);
            Assert.AreEqual(RunOutcome.Clean, heist.Result, "Quiet all night: " + heist.AlarmReason);
        }

        // Mutation (M4.12 brief): with a standby battery the power cut no longer kills the panel, so route C's back door
        // delay runs out and trips Z2.
        [UnityTest]
        public IEnumerator Mutation_A_Standby_Battery_Breaks_Route_C()
        {
            yield return Night(new[] { SafeNote });
            panel.standbyBattery = true;
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick }));
            yield return AroundTheSide();
            yield return Through("Back Door", "Alley", 14f);
            Door back = DoorAt("Back Door");
            yield return bot.Interact(back.leaf);
            yield return bot.WalkTo(FuseStand);
            yield return bot.Interact(Handle("Level/Basement/Props/Fuse Box"));
            Assert.IsFalse(heist.PowerOn, "Control: the mains are off");
            Assert.IsTrue(panel.Powered, "The battery keeps the panel alive");
            float waited = 0f;
            while (heist.Current == HeistState.Phase.Stealth && waited < EscalationRules.EntryDelaySeconds + 2f) { waited += Time.deltaTime; yield return null; }
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Route C must fail with a battery: the entry delay ran out");
            StringAssert.Contains("Z2", heist.AlarmReason);
            Debug.Log("[DryRun] Mutation: standby battery, route C trips " + heist.AlarmReason);
        }

        // Blind: crowbar through the basement window. The pane opens on Z4, lockdown holds the secure doors, and what is
        // left is the cash box and the window piece (GDD 13.12: 3,000).
        [UnityTest]
        public IEnumerator Crowbar_Window_Route_Alarms_At_The_Pane_And_Finds_The_Secure_Wing_Held()
        {
            yield return Night(new string[0]);
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.Crowbar }));
            Assert.AreEqual(ToolId.Crowbar, inventory.Equipped.id, "SetLoadout equips the first tool");

            yield return AroundTheSide();
            yield return bot.WalkTo(WellStand);
            // Batch 06 (GDD 13.11, 13.13 #19): the light-well grate is lifted before the pane below is worked.
            yield return bot.Interact(Handle(Grate));
            yield return bot.Wait(0.5f);
            yield return Defeat(Handle(Grate), LockAt("Level/Traversals/Basement Window"), 1.5f);
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "Forcing the window lock is not yet opening the pane");
            yield return bot.Use(Handle(Grate));
            Assert.AreEqual("Utility", bot.Room);
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Z4: the pane opened");
            Assert.AreEqual(AlarmKind.Loud, heist.Kind);
            StringAssert.Contains("Z4", heist.AlarmReason);
            Assert.IsTrue(heist.LockdownEngaged, "Loud with power: lockdown");

            yield return Through("Workshop Door", "Corridor", 2f);
            yield return bot.WalkTo(new Vector3(8.35f, 0f, 9.0f));
            Door stockroom = DoorAt("Stockroom Door");
            Assert.IsTrue(stockroom.HeldShut, "The maglock holds the shut stockroom door");
            yield return bot.Interact(stockroom.leaf);
            Assert.AreEqual("Held shut (magnetic lock)", interactor.Prompt);
            Assert.IsNull(interactor.HoldPrompt, "No tool works on a held door");
            Assert.IsFalse(stockroom.IsOpen);
            Assert.IsTrue(DoorAt("Strong Room Door").HeldShut, "The strong room is held");

            yield return Through("Office Door", "Corridor", 2f);
            yield return Take("cash box", new Vector3(1.9f, 0f, 10.8f));
            yield return Through("Staff Door", "Corridor", 2f);
            yield return TakeTheWindowPiece(2f);
            Assert.AreEqual(3000, heist.Loot, "GDD 13.12: the blind window route leaves 3,000");
            Assert.AreEqual(1.5f + 2f + 2f + 2f + 2f, lockSeconds, 0.001f);
            CollectionAssert.IsSubsetOf(new[] { "Basement Window", "Workshop Door", "Office Door", "Staff Door", "Showcase East" }, ForcedLocks());
        }

        // Workshop, stockroom and strong room, with the given seconds for the tier 1 and tier 2 doors (0: by card);
        // the watch boxes, the gold bar case and the trays.
        IEnumerator TakeTheSecureWing(float tier1, float tier2)
        {
            if (tier1 > 0f) yield return Through("Workshop Door", "Corridor", tier1);
            if (tier2 > 0f) yield return Through("Stockroom Door", "Workshop", tier2);
            yield return Take("watch box", new Vector3(8.4f, 0f, 10.5f));
            yield return Take("watch box", new Vector3(8.4f, 0f, 10.5f));
            if (tier2 > 0f) yield return Through("Strong Room Door", "Stockroom", tier2);
            yield return Take("gold bar case", new Vector3(8.4f, 0f, 12.5f));
            Safe safe = GameObject.Find("Level/Ground/Props/Safe").GetComponent<Safe>();
            yield return bot.WalkTo(SafeStand);
            Assert.AreEqual("Strong Room", bot.Room);
            yield return bot.Interact(safe.GetComponent<Collider>());
            Assert.IsTrue(safe.IsOpen, "The safe opens by code");
            foreach (GameObject tray in safe.contents) yield return bot.Interact(tray.GetComponent<Collider>());
        }

        IEnumerator Shut(string name, Vector3 stand)
        {
            Door door = DoorAt(name);
            yield return bot.WalkTo(stand);
            if (door.IsOpen) yield return bot.Interact(door.leaf);
            yield return bot.Wait(0.5f);
            Assert.IsFalse(door.IsOpen, name + " still open");
        }

        IEnumerator TakeTheWindowPiece(float seconds)
        {
            Door showcase = GameObject.Find(Showcase).GetComponent<Door>();
            yield return bot.WalkTo(ShowcaseStand);
            Assert.AreEqual("Showroom", bot.Room);
            if (seconds > 0f) yield return Defeat(showcase.leaf, showcase.Lock, seconds);
            yield return bot.Interact(showcase.leaf);
            yield return bot.Wait(0.5f);
            Assert.IsTrue(showcase.IsOpen, "The showcase opened");
            yield return Take("display watch", ShowcaseStand);
        }

        // Walks to the stand (opening any unlocked door on the way) and takes the nearest active item with that label.
        IEnumerator Take(string label, Vector3 stand)
        {
            yield return bot.WalkTo(stand);
            Loot item = Object.FindObjectsByType<Loot>(FindObjectsInactive.Exclude).Where(l => l.label == label)
                .OrderBy(l => Vector3.Distance(l.transform.position, bot.Player.EyePosition)).FirstOrDefault();
            Assert.IsNotNull(item, "No " + label + " left");
            int before = heist.Loot;

            // An open door leaf can hang between the player and a shelf; a player would shut it, so the bot does too.
            Collider body = item.GetComponent<Collider>();
            bot.LookAt(body.bounds.center);
            yield return null;
            if (Physics.Linecast(bot.Player.EyePosition, body.bounds.center, out RaycastHit hit, Sight.Mask, QueryTriggerInteraction.Collide))
            {
                Door door = hit.collider.GetComponentInParent<Door>();
                if (door != null && door.IsOpen)
                {
                    yield return bot.Interact(door.leaf);
                    yield return bot.Wait(0.6f);
                }
            }

            yield return bot.Interact(body);
            Assert.AreEqual(before + item.value, heist.Loot, $"{label} not taken from {bot.Player.transform.position}: '{interactor.Prompt}'");
        }

        // Helpers

        static Door DoorAt(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        IEnumerator Equip(int slot, ToolId expected)
        {
            bot.Input.frame.equip = slot;
            yield return null;
            yield return null;
            Assert.IsNotNull(inventory.Equipped, $"Slot {slot} is empty");
            Assert.AreEqual(expected, inventory.Equipped.id);
        }

        // Walks up to a locked door from the given room and works the lock with the equipped tool.
        IEnumerator Through(string doorName, string fromRoom, float expectedSeconds)
        {
            Door door = GameObject.Find("Level/Doors/" + doorName).GetComponent<Door>();
            Vector3 stand = Vector3.zero;
            bool found = false;
            foreach (float side in new[] { 1f, -1f })
            {
                Vector3 candidate = door.DoorwayCenter + door.transform.forward * side * 0.9f;
                candidate.y = door.transform.position.y;
                RoomVolume room = RoomVolume.At(candidate + Vector3.up * 0.5f);
                if (room == null || room.roomName != fromRoom) continue;
                stand = candidate;
                found = true;
            }

            Assert.IsTrue(found, $"{doorName} has no side in {fromRoom}");
            yield return bot.WalkTo(stand);
            Assert.AreEqual(fromRoom, bot.Room);
            yield return Defeat(door.leaf, door.Lock, expectedSeconds);
            Assert.IsFalse(door.IsOpen, "Defeating the lock does not open the door by itself");
        }

        // Real hold input on a locked handle: a hold released halfway must not count, a full one must.
        IEnumerator Defeat(Collider handle, Lock target, float expectedSeconds)
        {
            ToolDef tool = inventory.Equipped;
            Assert.IsNotNull(tool, "Nothing equipped");
            Assert.IsTrue(target.IsLocked, handle.name + " should still be locked");

            yield return bot.Interact(handle);
            Assert.IsTrue(target.IsLocked, "A press must not open a locked " + handle.name);
            Assert.AreEqual(target.LockedLabel, interactor.Prompt);
            Assert.AreEqual($"Hold E: {tool.name} ({expectedSeconds.ToString("0.#", System.Globalization.CultureInfo.InvariantCulture)} s)",
                interactor.HoldPrompt);

            yield return bot.Hold(handle, expectedSeconds * 0.5f);
            Assert.IsTrue(target.IsLocked, "A hold released halfway must not open the lock");

            yield return bot.Hold(handle, expectedSeconds + 0.1f);
            Assert.IsFalse(target.IsLocked, $"{tool.name} held for {expectedSeconds} s did not open the lock");
            Assert.AreEqual(tool.forces, target.WasForced);
            lockSeconds += expectedSeconds;
        }

        // Doors are not NavMesh obstacles, so the shortest path between street and alley runs through the locked
        // building. The side passage is named as a waypoint to keep the bot outside.
        IEnumerator AroundTheSide()
        {
            yield return bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            Assert.AreEqual("Side Passage", bot.Room);
        }

        IEnumerator LeaveInTheVan()
        {
            yield return AroundTheSide();
            yield return bot.WalkTo(VanStand);
            yield return bot.Interact(Handle("Level/Heist/Getaway Van"));
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current);
            Assert.IsTrue(heist.Won, heist.Outcome);
        }

        static List<string> ForcedLocks()
        {
            var names = new List<string>();
            foreach (Lock padlock in Object.FindObjectsByType<Lock>(FindObjectsInactive.Include))
                if (padlock.WasForced) names.Add(padlock.name);
            return names;
        }

        static Lock LockAt(string path)
        {
            GameObject holder = GameObject.Find(path);
            Assert.IsNotNull(holder, "Missing " + path);
            Lock padlock = holder.GetComponent<Lock>();
            Assert.IsNotNull(padlock, path + " has no Lock");
            return padlock;
        }

        static Collider Handle(string path)
        {
            GameObject handle = GameObject.Find(path);
            Assert.IsNotNull(handle, "Missing " + path);
            return handle.GetComponent<Collider>();
        }
    }
}
