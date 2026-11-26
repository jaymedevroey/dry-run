using System.Collections;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    public class LockdownTests
    {
        AlarmRig rig;

        [TearDown]
        public void TearDown() => rig?.TearDown();

        IEnumerator Build()
        {
            rig = new AlarmRig();
            yield return rig.Build();
        }

        // A secure door in the plane z = 0 with a card lock and a maglock. The player starts on the egress side (z < 0).
        (Door door, Lock padlock, Maglock maglock) SecureDoor(bool locked = true)
        {
            Door door = rig.Door("Strong Room Door", Vector3.zero);
            Lock padlock = AlarmRig.AddLock(door, 1, keyLevel: 2);
            padlock.startsLocked = locked;
            Maglock maglock = door.gameObject.AddComponent<Maglock>();
            maglock.door = door;
            AlarmRig.Finish(door);
            return (door, padlock, maglock);
        }

        void LoudAlarm() => rig.Heist.RaiseAlarm(AlarmKind.Loud, "test loud alarm", new Vector3(5f, 1f, 5f));

        [UnityTest]
        public IEnumerator A_Held_Maglock_Refuses_Hand_Card_And_Tool_And_Fails_Open_Without_Power()
        {
            yield return Build();
            var (door, padlock, maglock) = SecureDoor(locked: false);
            yield return rig.Settle();
            Assert.IsFalse(maglock.Holding, "Control: no lockdown, no hold");

            LoudAlarm();
            yield return null;
            Assert.IsTrue(rig.Heist.LockdownEngaged, "A loud alarm with power commands lockdown");
            Assert.IsTrue(maglock.Holding);
            Assert.IsTrue(door.HeldShut);

            // Hand: the lock is open, the magnet is not.
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen, "A held door does not open by hand");
            Assert.AreEqual("Held shut (magnetic lock)", rig.Interactor.Prompt);

            // Card.
            padlock.Relock();
            rig.Inventory.AddKeyCard(2);
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen, "A card does not open a held door");
            Assert.IsTrue(padlock.IsLocked, "The reader did not even release the lock");

            // Tool.
            rig.Inventory.SetLoadout(new[] { ToolId.Crowbar });
            Assert.IsFalse(door.CanHold(rig.Player, out _, out _), "A tool cannot work a held door");
            yield return rig.Bot.Hold(door.leaf, 2.5f);
            Assert.IsTrue(padlock.IsLocked, "Control: the crowbar did nothing");

            // Power cut: fail-safe.
            rig.Heist.SetPower(false);
            Assert.IsFalse(maglock.Holding, "Without power the maglock fails open at once");
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "With the magnet dead, the card opens the door");
            yield return rig.Bot.Wait(0.5f);
            Assert.IsTrue(door.Close());
            yield return rig.Bot.Wait(0.5f);

            // Power back during lockdown: it holds again.
            rig.Heist.SetPower(true);
            Assert.IsTrue(maglock.Holding, "Power back during lockdown: the maglock holds again");
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen);
        }

        [UnityTest]
        public IEnumerator An_Open_Door_Stays_Passable_Until_It_Is_Shut()
        {
            yield return Build();
            var (door, _, maglock) = SecureDoor(locked: false);
            yield return rig.Settle();
            door.Open(rig.Player.transform.position);
            LoudAlarm();
            yield return null;
            Assert.IsTrue(rig.Heist.LockdownEngaged);
            Assert.IsFalse(maglock.Holding, "An open door is not held");
            Assert.IsFalse(door.HeldShut);
            yield return rig.Bot.Wait(0.5f);
            Assert.IsTrue(door.Close());
            Assert.IsTrue(maglock.Holding, "Held the moment it shuts");
            yield return rig.Bot.Wait(0.5f);
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen);
        }

        [UnityTest]
        public IEnumerator A_Loud_Alarm_Without_Power_Locks_Down_When_Power_Returns()
        {
            yield return Build();
            var (_, _, maglock) = SecureDoor();
            yield return rig.Settle();

            rig.Heist.SetPower(false);
            LoudAlarm();
            yield return rig.Bot.Wait(1f);
            Assert.IsTrue(rig.Alarmed, "Control: the loud alarm was raised");
            Assert.IsFalse(rig.Heist.LockdownEngaged, "No power: the panel cannot command lockdown");
            Assert.IsFalse(rig.Panel.Sounding, "No power: no siren");

            rig.Heist.SetPower(true);
            yield return null;
            yield return null;
            Assert.IsTrue(rig.Heist.LockdownEngaged, "Power back during a loud alarm: lockdown");
            Assert.IsTrue(maglock.Holding);
            Assert.IsTrue(rig.Panel.Sounding);
        }

        [UnityTest]
        public IEnumerator Break_Glass_On_The_Egress_Side_Frees_The_Door_And_The_Far_Side_Has_None()
        {
            yield return Build();
            var (door, padlock, maglock) = SecureDoor(locked: false);
            GameObject unit = rig.Box("Break Glass", new Vector3(0.8f, 1.2f, -0.1f), new Vector3(0.1f, 0.1f, 0.04f));
            BreakGlass breakGlass = unit.AddComponent<BreakGlass>();
            breakGlass.maglock = maglock;
            yield return rig.Settle();
            Assert.IsNull(breakGlass.Prompt(rig.Player), "No prompt while nothing is held");

            LoudAlarm();
            yield return null;
            Assert.IsTrue(maglock.Holding);

            // The far side: the device is on the other face of the wall.
            rig.Player.Teleport(new Vector3(0.3f, 0.02f, 1.0f), 180f);
            yield return null;
            yield return null;
            Assert.IsFalse(breakGlass.OnMountedSide(rig.Player.transform.position), "Control: the player is on the far side");
            Assert.IsNull(breakGlass.Prompt(rig.Player), "Nothing to press from the far side");
            breakGlass.Interact(rig.Player);
            Assert.IsFalse(maglock.Released, "The far side cannot release the maglock");
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsFalse(door.IsOpen, "Still held from the far side");

            // The egress side.
            rig.Player.Teleport(new Vector3(0.3f, 0.02f, -1.0f), 0f);
            yield return null;
            yield return null;
            rig.Bot.LookAt(unit.transform.position);
            yield return null;
            Assert.AreEqual("Break the glass (door release)", rig.Interactor.Prompt);
            yield return rig.Bot.Interact(unit.GetComponent<Collider>());
            Assert.IsTrue(maglock.Released, "The break-glass releases the maglock");
            Assert.IsFalse(maglock.Holding);
            Assert.IsNull(breakGlass.Prompt(rig.Player), "Released: no prompt");
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "The door opens by hand from the egress side");
            Assert.IsTrue(rig.Heist.LockdownEngaged, "Lockdown itself goes on");
            yield return rig.Bot.Wait(0.5f);
            Assert.IsTrue(door.Close());
            Assert.IsFalse(maglock.Holding, "Released for the rest of the run");
        }

        Shutter Grille(out GameObject leaf)
        {
            var root = new GameObject("Grille");
            root.SetActive(false);
            rig.Track(root);
            root.transform.position = new Vector3(0f, 0f, 0.3f);
            leaf = GameObject.CreatePrimitive(PrimitiveType.Cube);
            leaf.name = "Grille Leaf";
            leaf.transform.SetParent(root.transform, false);
            leaf.transform.localScale = new Vector3(2f, 1.6f, 0.04f);
            Shutter shutter = root.AddComponent<Shutter>();
            shutter.leaf = leaf.transform;
            shutter.upPosition = new Vector3(0f, 3.4f, 0f);
            shutter.downPosition = new Vector3(0f, 1.4f, 0f);
            root.SetActive(true);
            return shutter;
        }

        [UnityTest]
        public IEnumerator The_Grille_Drops_In_3_Seconds_And_Blocks_Reach()
        {
            yield return Build();
            Shutter shutter = Grille(out GameObject leaf);
            GameObject piece = rig.Box("Display Piece", new Vector3(0f, 1.4f, 0.9f), new Vector3(0.2f, 0.2f, 0.2f));
            piece.AddComponent<FakeHold>();
            yield return rig.Settle();
            rig.Bot.LookAt(piece.transform.position);
            yield return null;
            Assert.IsInstanceOf<FakeHold>(rig.Interactor.Current, "Control: the piece is in reach while the grille is up");
            Assert.AreEqual(0f, shutter.Progress);

            LoudAlarm();
            float start = Time.time;
            yield return rig.WaitUntil(() => Time.time - start >= 1.5f, 3f, "1.5 s");
            Assert.AreEqual(0.5f, shutter.Progress, 0.03f, "Half way after 1.5 s");
            Assert.IsFalse(shutter.IsDown);
            yield return rig.WaitUntil(() => shutter.IsDown, 2f, "the grille down");
            Assert.AreEqual(3f, Time.time - start, 0.06f, "The grille drops in 3 s");
            Assert.Less(Vector3.Distance(leaf.transform.localPosition, shutter.downPosition), 0.001f);

            rig.Bot.LookAt(piece.transform.position);
            yield return null;
            yield return null;
            Assert.IsNull(rig.Interactor.Current, "The grille is between the hand and the piece");
        }

        [UnityTest]
        public IEnumerator The_Grille_Stops_Where_It_Is_Without_Power()
        {
            yield return Build();
            Shutter shutter = Grille(out _);
            yield return rig.Settle();

            LoudAlarm();
            yield return rig.Bot.Wait(1f);
            float reached = shutter.Progress;
            Assert.AreEqual(1f / 3f, reached, 0.03f, "Control: a third of the way after 1 s");

            rig.Heist.SetPower(false);
            yield return rig.Bot.Wait(4f);
            Assert.AreEqual(reached, shutter.Progress, 0.001f, "Without power the grille stays where it is");
            Assert.IsFalse(shutter.IsDown);

            rig.Heist.SetPower(true);
            yield return rig.WaitUntil(() => shutter.IsDown, 2.5f, "the grille down after power returns");
        }
    }
}
