using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // A small night world for the alarm suites: a floor, the mission state, the player, the panel, and whatever doors,
    // sensors and devices a test asks for. Every object goes in one list so TearDown removes all of it.
    public sealed class AlarmRig
    {
        public Bot Bot;
        public HeistState Heist;
        public AlarmPanel Panel;
        public Inventory Inventory;
        public Interactor Interactor;
        readonly List<GameObject> made = new List<GameObject>();

        public FirstPersonController Player => Bot.Player;

        public IEnumerator Build(LevelPhase phase = LevelPhase.Night, bool battery = false)
        {
            yield return TestWorld.Empty();
            Session.Begin(phase);
            Time.captureFramerate = 50;

            GameObject floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.name = "Floor";
            floor.transform.position = new Vector3(0f, -0.5f, 0f);
            floor.transform.localScale = new Vector3(40f, 1f, 40f);
            made.Add(floor);

            Heist = new GameObject("HeistState").AddComponent<HeistState>();
            made.Add(Heist.gameObject);

            Bot = new Bot(PlayerFactory.Create(new Vector3(0f, 0.02f, -1.2f), 0f));
            made.Add(Bot.Player.gameObject);
            Inventory = Bot.Player.GetComponent<Inventory>();
            Interactor = Bot.Player.GetComponent<Interactor>();

            var panelObject = new GameObject("Alarm Panel");
            panelObject.SetActive(false);
            Panel = panelObject.AddComponent<AlarmPanel>();
            Panel.standbyBattery = battery;
            panelObject.SetActive(true);
            made.Add(panelObject);
        }

        // Lets Start run on everything built so far (the panel sets at night start).
        public IEnumerator Settle()
        {
            yield return null;
            yield return null;
        }

        public void TearDown()
        {
            Time.captureFramerate = 0;
            for (int i = made.Count - 1; i >= 0; i--)
                if (made[i] != null) Object.DestroyImmediate(made[i]);
            made.Clear();
            Session.Begin(LevelPhase.Night);
        }

        public GameObject Track(GameObject go)
        {
            made.Add(go);
            return go;
        }

        // A hinged door in the plane z = position.z, frame forward +z, 1 m wide. Built inactive so a lock can be added
        // and configured before Awake; call Finish to activate.
        public Door Door(string name, Vector3 position, Transform parent = null)
        {
            var root = new GameObject(name);
            root.SetActive(false);
            if (parent != null) root.transform.SetParent(parent, false);
            root.transform.position = position;
            if (parent == null) made.Add(root);

            var pivot = new GameObject("Pivot").transform;
            pivot.SetParent(root.transform, false);
            pivot.localPosition = new Vector3(-0.5f, 0f, 0f);

            GameObject leaf = GameObject.CreatePrimitive(PrimitiveType.Cube);
            leaf.name = "Leaf";
            leaf.transform.SetParent(pivot, false);
            leaf.transform.localPosition = new Vector3(0.5f, 1.05f, 0f);
            leaf.transform.localScale = new Vector3(1f, 2.1f, 0.05f);

            Door door = root.AddComponent<Door>();
            door.pivot = pivot;
            door.leaf = leaf.GetComponent<Collider>();
            return door;
        }

        public static Lock AddLock(Component on, int tier, int keyLevel = 0)
        {
            Lock padlock = on.gameObject.AddComponent<Lock>();
            padlock.tier = tier;
            padlock.keyLevel = keyLevel;
            return padlock;
        }

        public static T Finish<T>(T component) where T : Component
        {
            component.gameObject.SetActive(true);
            return component;
        }

        public Sensor Sensor(string zone, SensorKind kind, Vector3 position, AlarmKind alarm = AlarmKind.Loud)
        {
            var go = new GameObject("Sensor " + zone);
            go.SetActive(false);
            go.transform.position = position;
            Sensor sensor = go.AddComponent<Sensor>();
            sensor.zone = zone;
            sensor.kind = kind;
            sensor.alarm = alarm;
            made.Add(go);
            return sensor;
        }

        public GameObject Box(string name, Vector3 centre, Vector3 size)
        {
            GameObject box = GameObject.CreatePrimitive(PrimitiveType.Cube);
            box.name = name;
            box.transform.position = centre;
            box.transform.localScale = size;
            made.Add(box);
            return box;
        }

        // Walks by input in a straight line on the flat floor.
        public IEnumerator WalkTo(Vector3 target, float timeout = 10f)
        {
            float elapsed = 0f;
            while (true)
            {
                Vector3 to = target - Player.transform.position;
                to.y = 0f;
                if (to.magnitude < 0.3f) break;
                Player.SetLook(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f);
                Bot.Input.frame.move = Vector2.up;
                elapsed += Time.deltaTime;
                Assert.Less(elapsed, timeout, $"Walk to {target} took too long, at {Player.transform.position}");
                yield return null;
            }

            Bot.Input.frame.move = Vector2.zero;
            yield return null;
        }

        public IEnumerator WaitUntil(System.Func<bool> condition, float timeout, string what)
        {
            float elapsed = 0f;
            while (!condition())
            {
                elapsed += Time.deltaTime;
                Assert.Less(elapsed, timeout, "Timed out waiting for " + what);
                yield return null;
            }
        }

        public bool Alarmed => Heist.Current == HeistState.Phase.Alarm;
    }

    public class AlarmTests
    {
        AlarmRig rig;
        static readonly Vector3 Frame = new Vector3(0f, 2.3f, 0f);

        [TearDown]
        public void TearDown() => rig?.TearDown();

        IEnumerator Build(LevelPhase phase = LevelPhase.Night, bool battery = false)
        {
            rig = new AlarmRig();
            yield return rig.Build(phase, battery);
        }

        Sensor ContactOn(Door door, string zone, bool entryRoute = false)
        {
            Sensor sensor = rig.Sensor(zone, SensorKind.Contact, door.transform.position + Frame);
            sensor.door = door;
            sensor.entryRoute = entryRoute;
            return AlarmRig.Finish(sensor);
        }

        // M4.10: Contact

        [UnityTest]
        public IEnumerator Opening_An_Armed_Contact_Door_Raises_A_Loud_Alarm_At_The_Zone()
        {
            yield return Build();
            Door door = AlarmRig.Finish(rig.Door("Front Door", Vector3.zero));
            Sensor sensor = ContactOn(door, "Z1 Front door");
            yield return rig.Settle();
            Assert.IsTrue(rig.Panel.IsSet, "The panel sets at night start");
            Assert.IsFalse(sensor.Omitted, "Control: a shut door is armed");
            Assert.IsFalse(rig.Alarmed);

            yield return rig.Bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "Control: the player opened the door");
            Assert.IsTrue(rig.Alarmed, "An armed contact must trip when the leaf opens");
            Assert.AreEqual(AlarmKind.Loud, rig.Heist.Kind);
            Assert.IsTrue(rig.Heist.AlarmSource.HasValue);
            Assert.Less(Vector3.Distance(sensor.transform.position, rig.Heist.AlarmSource.Value), 0.001f, "The alarm comes from the zone");
            StringAssert.Contains("Z1 Front door", rig.Heist.AlarmReason);
            Assert.IsTrue(rig.Panel.Tripped(sensor));
            Assert.IsTrue(rig.Panel.Sounding, "A loud alarm with power sounds the siren");
            Assert.IsTrue(rig.Heist.LockdownEngaged, "A loud alarm with power commands lockdown");
        }

        [UnityTest]
        public IEnumerator An_Unset_Panel_Lets_The_Same_Door_Open_In_Silence()
        {
            yield return Build();
            Door door = AlarmRig.Finish(rig.Door("Front Door", Vector3.zero));
            ContactOn(door, "Z1 Front door");
            yield return rig.Settle();
            Assert.IsTrue(rig.Panel.IsSet, "Control: set at night start");
            rig.Panel.ForceDisarm();

            yield return rig.Bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "Control: the player opened the door");
            yield return rig.Bot.Wait(1f);
            Assert.IsFalse(rig.Alarmed, "An unset panel must not raise an alarm");
            Assert.IsFalse(rig.Heist.LockdownEngaged);
            Assert.IsFalse(rig.Panel.Sounding);
        }

        [UnityTest]
        public IEnumerator The_Panel_Is_Only_Set_At_Night([Values(LevelPhase.Day, LevelPhase.Planning)] LevelPhase phase)
        {
            yield return Build(phase);
            Door door = AlarmRig.Finish(rig.Door("Front Door", Vector3.zero));
            Sensor sensor = ContactOn(door, "Z1 Front door");
            yield return rig.Settle();
            Assert.IsFalse(rig.Panel.IsSet, phase + ": the shop is open, the panel is unset");
            door.Open(rig.Player.transform.position);
            yield return null;
            Assert.IsFalse(rig.Panel.Tripped(sensor), phase + ": nothing trips while unset");
            Assert.AreEqual(-1f, rig.Panel.EntryDelayRemaining);
        }

        // M4.10: entry route

        Keypad MakeKeypad(Vector3 at)
        {
            GameObject box = rig.Box("Keypad", at, new Vector3(0.15f, 0.2f, 0.05f));
            Keypad keypad = box.AddComponent<Keypad>();
            keypad.panel = rig.Panel;
            return keypad;
        }

        static readonly Vector3 KeypadAt = new Vector3(3f, 1.4f, -3.2f);
        static readonly Vector3 KeypadStand = new Vector3(3f, 0.02f, -2.3f);

        [UnityTest]
        public IEnumerator Entry_Route_Waits_30_Seconds_And_The_Code_At_The_Keypad_Unsets_It()
        {
            yield return Build();
            Door door = AlarmRig.Finish(rig.Door("Back Door", Vector3.zero));
            Sensor sensor = ContactOn(door, "Z2 Back door", entryRoute: true);
            Keypad keypad = MakeKeypad(KeypadAt);
            rig.Inventory.KnowsAlarmCode = true;
            yield return rig.Settle();

            yield return rig.Bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen);
            Assert.IsFalse(rig.Alarmed, "The entry route does not trip at once");
            Assert.Greater(rig.Panel.EntryDelayRemaining, 29.5f, "The entry delay starts at 30 s");
            Assert.LessOrEqual(rig.Panel.EntryDelayRemaining, 30f);

            yield return rig.WalkTo(KeypadStand);
            rig.Bot.LookAt(KeypadAt);
            yield return null;
            Assert.AreEqual("Enter the alarm code", rig.Interactor.Prompt);
            yield return rig.Bot.Interact(keypad.GetComponent<Collider>());
            Assert.IsFalse(rig.Panel.IsSet, "The code unsets the panel");
            Assert.AreEqual(-1f, rig.Panel.EntryDelayRemaining, "The code stops the entry delay");

            yield return rig.Bot.Wait(31f);
            Assert.IsFalse(rig.Alarmed, "Code entered inside the delay: no alarm");
            Assert.IsFalse(rig.Panel.Tripped(sensor));
            Assert.IsFalse(rig.Heist.LockdownEngaged, "The code is silent");
        }

        [UnityTest]
        public IEnumerator Entry_Route_Without_The_Code_Trips_At_30_Seconds()
        {
            yield return Build();
            Door door = AlarmRig.Finish(rig.Door("Back Door", Vector3.zero));
            Sensor sensor = ContactOn(door, "Z2 Back door", entryRoute: true);
            Keypad keypad = MakeKeypad(KeypadAt);
            yield return rig.Settle();

            yield return rig.Bot.Interact(door.leaf);
            float opened = Time.time;
            yield return rig.WalkTo(KeypadStand);
            rig.Bot.LookAt(KeypadAt);
            yield return null;
            Assert.AreEqual("Alarm keypad (needs the code)", rig.Interactor.Prompt);
            yield return rig.Bot.Interact(keypad.GetComponent<Collider>());
            Assert.IsTrue(rig.Panel.IsSet, "Without the code the keypad does nothing");

            yield return rig.WaitUntil(() => Time.time - opened >= 29.5f, 40f, "29.5 s");
            Assert.IsFalse(rig.Alarmed, "No alarm inside the entry delay");
            Assert.Greater(rig.Panel.EntryDelayRemaining, 0f);
            yield return rig.WaitUntil(() => rig.Alarmed, 1f, "the alarm at 30 s");
            Assert.AreEqual(30f, Time.time - opened, 0.1f, "The entry delay is 30 s");
            Assert.AreEqual(AlarmKind.Loud, rig.Heist.Kind);
            Assert.IsTrue(rig.Panel.Tripped(sensor));
            Assert.AreEqual(-1f, rig.Panel.EntryDelayRemaining);
        }

        [UnityTest]
        public IEnumerator The_Checklist_Read_At_Night_Or_Known_From_The_Day_Gives_The_Code()
        {
            yield return Build();
            GameObject board = rig.Box("Checklist", new Vector3(0f, 1.4f, 0.6f), new Vector3(0.3f, 0.4f, 0.02f));
            AlarmCodeNote note = board.AddComponent<AlarmCodeNote>();
            var subject = board.AddComponent<IntelSubject>();
            subject.id = "Note/Closing Checklist";
            subject.kind = IntelKind.Note;
            Keypad keypad = MakeKeypad(KeypadAt);
            yield return rig.Settle();

            Assert.IsFalse(Keypad.KnowsCode(rig.Player), "Control: nothing known yet");
            Assert.AreEqual("Alarm keypad (needs the code)", keypad.Prompt(rig.Player));

            yield return rig.Bot.Interact(board.GetComponent<Collider>());
            Assert.IsTrue(rig.Inventory.KnowsAlarmCode, "Reading the checklist at night teaches the code");
            Assert.AreEqual("Enter the alarm code", keypad.Prompt(rig.Player));

            rig.Inventory.KnowsAlarmCode = false;
            Assert.IsFalse(Keypad.KnowsCode(rig.Player));
            Session.Intel.Learn(new IntelRecord { id = subject.id, kind = IntelKind.Note, label = "Closing checklist" });
            Assert.IsTrue(Keypad.KnowsCode(rig.Player), "The checklist read by day gives the code at night");
            keypad.Interact(rig.Player);
            Assert.IsFalse(rig.Panel.IsSet);
            Assert.IsFalse(rig.Alarmed);
            Assert.IsFalse(rig.Panel.Disarm("0000"), "A wrong code does nothing");
        }

        // M4.10: omission at set

        [UnityTest]
        public IEnumerator An_Opening_Left_Ajar_Or_Open_At_Closing_Is_Omitted_And_A_Shut_Neighbour_Trips()
        {
            yield return Build();

            // The L1 shape of a hatch: the lock on a traversal link, the lid a door under it.
            var hatchObject = new GameObject("Roof Hatch");
            hatchObject.SetActive(false);
            rig.Track(hatchObject);
            TraversalLink hatch = hatchObject.AddComponent<TraversalLink>();
            hatch.waypoints = new[] { new Vector3(-3f, 0f, -1f), new Vector3(-3f, 0f, 1f) };
            Lock hatchLock = AlarmRig.AddLock(hatch, 1);
            hatchLock.oneSided = true;
            Door lid = rig.Door("Hatch Lid", new Vector3(-3f, 0f, 0f), hatchObject.transform);
            hatch.opens = new[] { lid };
            Session.Unlatched.Add(hatchLock.Id);
            hatchObject.SetActive(true);
            lid.gameObject.SetActive(true);
            Assert.IsFalse(hatchLock.IsLocked, "Control: an unlatched hatch is unlocked at night");

            Door propped = AlarmRig.Finish(rig.Door("Propped Door", new Vector3(3f, 0f, 0f)));
            propped.Open(new Vector3(3f, 0f, -1f));
            Door shut = AlarmRig.Finish(rig.Door("Shut Door", Vector3.zero));

            Sensor hatchZone = ContactOn(lid, "Z3 Roof hatch");
            Sensor proppedZone = ContactOn(propped, "Z4 Basement window");
            Sensor shutZone = ContactOn(shut, "Z1 Front door");
            yield return rig.Settle();

            Assert.IsTrue(rig.Panel.IsSet);
            Assert.IsTrue(hatchZone.Omitted, "Unlatched by day: omitted at set");
            Assert.IsTrue(proppedZone.Omitted, "Open at set: omitted");
            Assert.IsFalse(shutZone.Omitted, "Control: a shut, locked opening is armed");

            lid.Open(new Vector3(-3f, 0f, -1f));
            Assert.IsTrue(propped.Close(), "Control: the propped door closes");
            yield return rig.Bot.Wait(0.5f);
            propped.Open(new Vector3(3f, 0f, -1f));
            yield return rig.Bot.Wait(0.5f);
            Assert.IsFalse(rig.Alarmed, "An omitted zone stays silent all night");

            yield return rig.Bot.Interact(shut.leaf);
            Assert.IsTrue(rig.Alarmed, "The shut neighbour still trips");
            StringAssert.Contains("Z1", rig.Heist.AlarmReason);
        }

        // M4.10: Z6 forced door

        [UnityTest]
        public IEnumerator A_Secure_Door_Opened_By_Card_Or_Keyholder_Is_Silent_And_Picked_It_Is_Loud()
        {
            yield return Build();
            Door door = rig.Door("Stockroom Door", Vector3.zero);
            Lock padlock = AlarmRig.AddLock(door, 1, keyLevel: 2);
            AlarmRig.Finish(door);
            Sensor sensor = rig.Sensor("Z6 Secure doors", SensorKind.ForcedDoor, Frame);
            sensor.door = door;
            AlarmRig.Finish(sensor);
            yield return rig.Settle();
            Assert.IsTrue(padlock.IsLocked);

            // The keyholder: the guard opens it locked, with his key.
            door.Open(new Vector3(0f, 0f, 1.5f));
            yield return rig.Bot.Wait(0.6f);
            Assert.IsFalse(rig.Alarmed, "A keyholder is a valid opening");
            Assert.IsTrue(door.Close());
            yield return rig.Bot.Wait(0.6f);

            // A card of its level.
            rig.Inventory.AddKeyCard(2);
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen, "Control: the card opened it");
            Assert.AreEqual(LockOpener.Card, padlock.UnlockedBy);
            yield return rig.Bot.Wait(0.6f);
            Assert.IsFalse(rig.Alarmed, "A card is a valid opening");
            Assert.IsTrue(door.Close());
            yield return rig.Bot.Wait(0.6f);

            // Picked: a pick is not a credential.
            padlock.Relock();
            rig.Inventory.SetLoadout(new[] { ToolId.LockPick });
            yield return rig.Bot.Hold(door.leaf, 6.3f);
            Assert.IsFalse(padlock.IsLocked, "Control: the pick defeated the lock");
            Assert.AreEqual(LockOpener.Tool, padlock.UnlockedBy);
            Assert.IsFalse(rig.Alarmed, "Picking alone opens nothing");
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsTrue(door.IsOpen);
            Assert.IsTrue(rig.Alarmed, "Opening a picked secure door trips the access contact");
            Assert.AreEqual(AlarmKind.Loud, rig.Heist.Kind);
        }

        // M4.10: Z7 seismic, M4.03 silent

        [UnityTest]
        public IEnumerator Drilling_A_Seismic_Safe_Raises_A_Silent_Alarm_After_3_Seconds_Not_At_2_5()
        {
            yield return Build();
            var safeObject = new GameObject("Safe");
            safeObject.SetActive(false);
            rig.Track(safeObject);
            safeObject.transform.position = new Vector3(0f, 0.6f, 0.4f);
            safeObject.AddComponent<BoxCollider>().size = new Vector3(0.8f, 1.2f, 0.6f);
            Safe safe = safeObject.AddComponent<Safe>();
            safe.GetComponent<Lock>().tier = 3;
            safeObject.SetActive(true);
            Sensor sensor = rig.Sensor("Z7 Safe", SensorKind.Seismic, safeObject.transform.position, AlarmKind.Silent);
            sensor.safe = safe;
            AlarmRig.Finish(sensor);
            rig.Inventory.SetLoadout(new[] { ToolId.Drill });
            yield return rig.Settle();

            yield return rig.Bot.Hold(safeObject.GetComponent<Collider>(), 2.5f);
            Assert.Greater(sensor.SeismicSeconds, 2.3f, "Control: the drill worked about 2.5 s");
            Assert.LessOrEqual(sensor.SeismicSeconds, 2.56f);
            yield return rig.Bot.Wait(0.5f);
            Assert.IsFalse(rig.Alarmed, "2.5 s of drilling is under the seismic threshold");

            yield return rig.Bot.Hold(safeObject.GetComponent<Collider>(), 0.7f);
            Assert.GreaterOrEqual(sensor.SeismicSeconds, 3f - 1e-3f, "Drilling counts in total across holds");
            Assert.IsTrue(rig.Alarmed, "3 s of drilling in total trips the seismic sensor");
            Assert.AreEqual(AlarmKind.Silent, rig.Heist.Kind, "The seismic zone is silent");
            Assert.IsFalse(safe.IsOpen, "Control: the safe is still shut");
        }

        [UnityTest]
        public IEnumerator A_Silent_Alarm_Gives_No_Cue_And_No_Lockdown()
        {
            yield return Build();
            var pendant = new GameObject("Pendant");
            rig.Track(pendant);
            pendant.transform.position = new Vector3(4f, 1.2f, 4f);
            PanicButton button = pendant.AddComponent<PanicButton>();
            Door door = rig.Door("Stockroom Door", new Vector3(0f, 0f, 2f));
            Maglock maglock = door.gameObject.AddComponent<Maglock>();
            maglock.door = door;
            AlarmRig.Finish(door);
            yield return rig.Settle();
            Assert.IsTrue(rig.Panel.IsSet);

            button.Press("The guard found a forced lock");
            yield return rig.Bot.Wait(1f);
            Assert.IsTrue(rig.Alarmed, "Control: the pendant raised an alarm");
            Assert.AreEqual(AlarmKind.Silent, rig.Heist.Kind);
            Assert.AreEqual("The guard found a forced lock", rig.Heist.AlarmReason);
            Assert.AreEqual(pendant.transform.position, rig.Heist.AlarmSource.Value);
            Assert.IsFalse(rig.Heist.LockdownEngaged, "A silent alarm must not command lockdown");
            Assert.IsFalse(maglock.Holding);
            Assert.IsFalse(rig.Panel.Sounding, "A silent alarm sounds nothing");
            Assert.AreEqual(-1f, rig.Panel.EntryDelayRemaining, "Nothing for the HUD to show");
            Assert.IsTrue(rig.Panel.IsSet, "The panel itself is unchanged");
            Assert.IsFalse(rig.Player.Frozen);
        }

        [UnityTest]
        public IEnumerator The_Pendant_Works_With_The_Panel_Unset_And_Unpowered()
        {
            yield return Build();
            var pendant = new GameObject("Pendant");
            rig.Track(pendant);
            PanicButton button = pendant.AddComponent<PanicButton>();
            yield return rig.Settle();
            rig.Panel.ForceDisarm();
            rig.Heist.SetPower(false);
            Assert.IsFalse(rig.Panel.Powered);

            button.Press("pendant");
            Assert.IsTrue(rig.Alarmed, "The pendant signals by radio, whatever the panel");
            Assert.AreEqual(AlarmKind.Silent, rig.Heist.Kind);
            rig.Heist.SetPower(true);
            yield return rig.Bot.Wait(0.5f);
            Assert.IsFalse(rig.Heist.LockdownEngaged, "Power back after a silent alarm commands nothing");
        }

        // M4.10: power

        [UnityTest]
        public IEnumerator Without_Power_Zones_Are_Dead_And_An_Open_One_Trips_1_Second_After_Power_Returns()
        {
            yield return Build();
            Door left = AlarmRig.Finish(rig.Door("Front Door", Vector3.zero));
            Door right = AlarmRig.Finish(rig.Door("Basement Window", new Vector3(3f, 0f, 0f)));
            Sensor leftZone = ContactOn(left, "Z1 Front door");
            Sensor rightZone = ContactOn(right, "Z4 Basement window");
            yield return rig.Settle();

            rig.Heist.SetPower(false);
            Assert.IsFalse(rig.Panel.Powered, "Control: no standby battery");
            yield return rig.Bot.Interact(left.leaf);
            Assert.IsTrue(left.IsOpen);
            right.Open(new Vector3(3f, 0f, -1f));
            yield return rig.Bot.Wait(1f);
            Assert.IsTrue(right.Close(), "Opened and shut again during the outage");
            yield return rig.Bot.Wait(2f);
            Assert.IsFalse(rig.Alarmed, "A dead panel raises nothing");
            Assert.IsFalse(leftZone.Omitted, "The outage does not omit the zone");

            rig.Heist.SetPower(true);
            float back = Time.time;
            Assert.IsTrue(rig.Panel.IsSet, "Power back: the panel resumes set");
            yield return rig.WaitUntil(() => Time.time - back >= 0.8f, 2f, "0.8 s");
            Assert.IsFalse(rig.Alarmed, "The open zone waits 1 s");
            yield return rig.WaitUntil(() => rig.Alarmed, 1f, "the resume trip");
            Assert.AreEqual(1f, Time.time - back, 0.06f);
            Assert.IsTrue(rig.Panel.Tripped(leftZone), "The zone standing open tripped");
            Assert.IsFalse(rig.Panel.Tripped(rightZone), "A zone shut again before the power came back does not");
            Assert.IsTrue(rig.Heist.LockdownEngaged, "Loud with power: lockdown");
        }

        [UnityTest]
        public IEnumerator Without_Power_The_Entry_Delay_Pauses_And_Restarts_When_Power_Returns()
        {
            yield return Build();
            Door door = AlarmRig.Finish(rig.Door("Back Door", Vector3.zero));
            ContactOn(door, "Z2 Back door", entryRoute: true);
            yield return rig.Settle();

            yield return rig.Bot.Interact(door.leaf);
            yield return rig.Bot.Wait(10f);
            float left = rig.Panel.EntryDelayRemaining;
            Assert.AreEqual(20f, left, 0.2f, "Control: ten seconds of the delay used");

            rig.Heist.SetPower(false);
            yield return rig.Bot.Wait(25f);
            Assert.AreEqual(left, rig.Panel.EntryDelayRemaining, 0.05f, "The delay stands still without power");
            Assert.IsFalse(rig.Alarmed);

            rig.Heist.SetPower(true);
            yield return null;
            Assert.Greater(rig.Panel.EntryDelayRemaining, 29.9f, "Power back restarts the full entry delay");
            yield return rig.Bot.Wait(29f);
            Assert.IsFalse(rig.Alarmed);
            yield return rig.WaitUntil(() => rig.Alarmed, 2f, "the entry delay after the restart");
        }

        [UnityTest]
        public IEnumerator A_Panel_With_A_Working_Battery_Ignores_The_Power_Cut()
        {
            yield return Build(battery: true);
            Door door = AlarmRig.Finish(rig.Door("Front Door", Vector3.zero));
            ContactOn(door, "Z1 Front door");
            yield return rig.Settle();

            rig.Heist.SetPower(false);
            Assert.IsTrue(rig.Panel.Powered, "On its standby battery");
            yield return rig.Bot.Interact(door.leaf);
            Assert.IsTrue(rig.Alarmed, "A battery-backed panel still trips without mains");
            Assert.IsTrue(rig.Panel.Sounding, "The sounder runs on the battery too");
        }

        // M4.10: glass

        [UnityTest]
        public IEnumerator Smashing_A_Pane_With_The_Crowbar_Fires_The_Glass_Break_Zone_And_The_Cutter_Cannot()
        {
            yield return Build();
            GameObject glass = rig.Box("Shop Window", new Vector3(0f, 1.4f, 0f), new Vector3(2f, 1.6f, 0.02f));
            GlassPane pane = glass.AddComponent<GlassPane>();
            pane.pane = glass.GetComponent<Collider>();
            GameObject piece = rig.Box("Display Piece", new Vector3(0f, 1.4f, 0.6f), new Vector3(0.2f, 0.2f, 0.2f));
            piece.AddComponent<FakeHold>();
            Sensor sensor = rig.Sensor("Z5 Shop windows", SensorKind.GlassBreak, new Vector3(0f, 2.6f, 0.5f));
            sensor.pane = pane;
            AlarmRig.Finish(sensor);
            var noises = new List<float>();
            System.Action<Vector3, float> listen = (at, radius) => noises.Add(radius);
            Noise.Emitted += listen;
            yield return rig.Settle();

            try
            {
                rig.Inventory.SetLoadout(new[] { ToolId.GlassCutter });
                rig.Bot.LookAt(piece.transform.position);
                yield return null;
                Assert.AreSame(pane, rig.Interactor.Current, "Control: the pane is in front of the piece");
                Assert.IsFalse(pane.CanHold(rig.Player, out _, out _), "A glass cutter cannot cut laminated glass");
                yield return rig.Bot.Hold(pane.pane, 9f);
                Assert.IsFalse(pane.Broken, "Nine seconds with the cutter leave the pane whole");
                Assert.IsFalse(rig.Alarmed);

                rig.Inventory.SetLoadout(new[] { ToolId.Crowbar });
                Assert.IsTrue(pane.CanHold(rig.Player, out float seconds, out string prompt));
                Assert.AreEqual(1.5f, seconds, "The crowbar's glazing seconds");
                Assert.AreEqual("Hold E: Crowbar (1.5 s)", prompt);
                noises.Clear();
                yield return rig.Bot.Hold(pane.pane, 1.7f);
                Assert.IsTrue(pane.Broken, "The crowbar smashes the pane");
                Assert.IsFalse(pane.pane.enabled, "A smashed pane stops blocking reach");
                Assert.AreEqual(new List<float> { 12f }, noises, "One 12 m burst as it gives");
                Assert.IsTrue(rig.Alarmed, "The glass-break zone trips");
                Assert.AreEqual(AlarmKind.Loud, rig.Heist.Kind);
                Assert.IsTrue(rig.Panel.Tripped(sensor));

                rig.Bot.LookAt(piece.transform.position);
                yield return null;
                yield return null;
                Assert.IsInstanceOf<FakeHold>(rig.Interactor.Current, "Through the hole the display piece is in reach");
            }
            finally
            {
                Noise.Emitted -= listen;
            }
        }
    }
}
