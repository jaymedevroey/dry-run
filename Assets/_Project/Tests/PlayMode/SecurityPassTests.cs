using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M4.11, the L1 security pass on the built jeweller: the zone table of GDD 13.3, the alarm hardware where 13.3, 13.4
    // and 13.11 put it, the window display watch behind its glass, grille and showcase, the new intel subjects and the
    // lock facts they add. Player moves go through the Bot.
    public class SecurityPassTests
    {
        const string Alarm = "Level/Security/Alarm";
        const string Showcase = "Level/Ground/Props/Window East/Showcase East";
        static readonly Vector3 StreetAtWindow = new Vector3(7.8f, 0f, -0.5f);
        static readonly Vector3 ShowcaseStand = new Vector3(7.6f, 0f, 1.75f);

        // GDD 13.3, written out here independently of the builder's table: zone, device, target, entry route, kind.
        static readonly (string zone, SensorKind kind, string target, bool entryRoute, AlarmKind alarm)[] Zones =
        {
            ("Z1 Front door", SensorKind.Contact, "Front Door", false, AlarmKind.Loud),
            ("Z2 Back door", SensorKind.Contact, "Back Door", true, AlarmKind.Loud),
            ("Z3 Roof hatch", SensorKind.Contact, "Hatch Lid", false, AlarmKind.Loud),
            ("Z4 Basement window", SensorKind.Contact, "Window Pane", false, AlarmKind.Loud),
            ("Z5 Shop windows", SensorKind.GlassBreak, "Shop Window West", false, AlarmKind.Loud),
            ("Z5 Shop windows", SensorKind.GlassBreak, "Shop Window East", false, AlarmKind.Loud),
            ("Z6 Secure doors", SensorKind.ForcedDoor, "Stockroom Door", false, AlarmKind.Loud),
            ("Z6 Secure doors", SensorKind.ForcedDoor, "Strong Room Door", false, AlarmKind.Loud),
            ("Z7 Safe", SensorKind.Seismic, "Safe", false, AlarmKind.Silent),
        };

        Bot bot;
        HeistState heist;
        Inventory inventory;
        Interactor interactor;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return Load(LevelPhase.Night);
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        IEnumerator Load(LevelPhase phase)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            inventory = Inventory.Of(bot.Player);
            interactor = bot.Player.GetComponent<Interactor>();
            heist = HeistState.Instance;
            foreach (SecurityCamera camera in Object.FindObjectsByType<SecurityCamera>()) camera.gameObject.SetActive(false);
            GameObject guard = GameObject.Find("Level/Security/Guard");
            if (guard != null) guard.SetActive(false);
            yield return null;
        }

        static string Target(Sensor s)
        {
            if (s.door != null) return s.door.name;
            if (s.pane != null) return s.pane.name;
            return s.safe != null ? s.safe.name : null;
        }

        [UnityTest]
        public IEnumerator Security_Pass_Matches_The_GDD_Zone_Table()
        {
            Sensor[] sensors = GameObject.Find(Alarm).GetComponentsInChildren<Sensor>(true);
            Assert.AreEqual(Zones.Length, sensors.Length, "One sensor per device: " + string.Join(", ", sensors.Select(s => s.zone + "/" + Target(s))));
            foreach (var row in Zones)
            {
                Sensor sensor = sensors.FirstOrDefault(s => s.zone == row.zone && Target(s) == row.target);
                Assert.IsNotNull(sensor, $"{row.zone}: no sensor on {row.target}");
                Assert.AreEqual(row.kind, sensor.kind, row.zone + " device");
                Assert.AreEqual(row.entryRoute, sensor.entryRoute, row.zone + " mode");
                Assert.AreEqual(row.alarm, sensor.alarm, row.zone + " kind");
            }

            Assert.AreEqual(7, sensors.Select(s => s.zone).Distinct().Count(), "Z1 to Z7 on the panel");
            Assert.IsFalse(sensors.Any(s => s.door != null && s.door.name == "Well Grate"), "The light-well grate has no zone");

            // Z8: the guard's pendant, always active, by radio.
            Transform guard = FindInactive("Level/Security/Guard");
            Assert.IsNotNull(guard.GetComponentInChildren<PanicButton>(true), "Z8: the night guard's panic pendant");
            Assert.AreEqual(1, Object.FindObjectsByType<PanicButton>(FindObjectsInactive.Include).Length, "GDD 13.13 #10: the pendant is the only panic button");
            yield return null;
        }

        [UnityTest]
        public IEnumerator Every_Entry_Has_A_Contact_And_Only_The_Back_Door_Has_An_Entry_Delay()
        {
            Sensor[] sensors = Object.FindObjectsByType<Sensor>(FindObjectsInactive.Include);
            foreach (EntryPoint entry in Object.FindObjectsByType<EntryPoint>(FindObjectsInactive.Include))
            {
                Door door = entry.GetComponent<Door>();
                TraversalLink link = entry.GetComponent<TraversalLink>();
                Sensor contact = sensors.FirstOrDefault(s => s.kind == SensorKind.Contact && s.door != null &&
                    (s.door == door || (link != null && link.opens.Contains(s.door))));
                Assert.IsNotNull(contact, entry.name + " is an armed entry (GDD 13.11): no contact on it");
                Assert.AreEqual(entry.name == "Back Door", contact.entryRoute, entry.name + ": only the back door is the entry route");
            }

            Assert.AreEqual(1, sensors.Count(s => s.entryRoute), "One entry route");
            yield return null;
        }

        [UnityTest]
        public IEnumerator Alarm_Hardware_Sits_Where_The_GDD_Puts_It()
        {
            AlarmPanel panel = GameObject.Find(Alarm + "/Alarm Panel").GetComponent<AlarmPanel>();
            Assert.IsFalse(panel.standbyBattery, "L1: dead standby battery (BATTERY FAULT)");
            Assert.AreEqual("2481", panel.code);
            Assert.AreEqual("Utility", RoomVolume.At(panel.transform.position - Vector3.up * 1.2f).roomName);
            Transform fuse = GameObject.Find("Level/Basement/Props/Fuse Box").transform;
            Assert.Less(Vector3.Distance(panel.transform.position, fuse.position), 1f, "The panel is beside the fuse box");

            Keypad keypad = GameObject.Find(Alarm + "/Keypad").GetComponent<Keypad>();
            Assert.AreSame(panel, keypad.panel);
            Assert.Less(Vector3.Distance(keypad.transform.position, new Vector3(5.08f, 1.4f, 13.88f)), 0.1f, "Keypad on the latch side of the back door (GDD 13.3 put it behind the open leaf)");
            Assert.AreEqual("Corridor", RoomVolume.At(keypad.transform.position - Vector3.up * 1.4f).roomName);

            AlarmCodeNote checklist = FindInactive(Alarm + "/Closing Checklist").GetComponent<AlarmCodeNote>();
            Transform rota = GameObject.Find("Level/Ground/Props/Notice Board/Rota").transform;
            Assert.Less(Vector3.Distance(checklist.transform.position, rota.position), 0.4f, "The checklist hangs beside the rota");
            Assert.AreEqual(rota.position.y, checklist.transform.position.y, 0.05f);
            Assert.IsFalse(checklist.gameObject.activeInHierarchy, "At night the closer has taken the checklist home (GDD 13.3)");

            foreach (var (door, egress) in new[] { ("Stockroom Door", "Stockroom"), ("Strong Room Door", "Strong Room") })
            {
                Maglock maglock = GameObject.Find("Level/Doors/" + door).GetComponent<Maglock>();
                Assert.IsNotNull(maglock, door + " has no maglock on its door object");
                Assert.AreSame(maglock.GetComponent<Door>(), maglock.door);
                BreakGlass glass = Object.FindObjectsByType<BreakGlass>(FindObjectsInactive.Include).Single(b => b.maglock == maglock);
                Assert.IsTrue(glass.transform.IsChildOf(GameObject.Find(Alarm).transform));
                Assert.AreEqual(egress, RoomVolume.At(glass.transform.position - Vector3.up * 1.1f).roomName, door + ": break-glass on the egress side");
            }

            foreach (string side in new[] { "West", "East" })
            {
                GlassPane pane = GameObject.Find(Alarm + "/Shop Window " + side).GetComponent<GlassPane>();
                Assert.IsNotNull(pane.pane);
                Assert.AreEqual(Sight.GlassLayer, pane.gameObject.layer);
                Shutter grille = GameObject.Find(Alarm + "/Grille " + side).GetComponent<Shutter>();
                Vector3 down = grille.leaf.parent.TransformPoint(grille.downPosition);
                Assert.That(down.z, Is.InRange(0.03f, 0.3f), "The grille drops between the glass and the bed");
                Assert.That(down.y, Is.InRange(1.2f, 1.6f), "Down, it spans the bed top to the housing");
                Lock showcase = GameObject.Find($"Level/Ground/Props/Window {side}/Showcase {side}").GetComponent<Lock>();
                Assert.AreEqual((1, 1, false), (showcase.tier, showcase.keyLevel, showcase.glazing), "Showcase lock tier 1, card level 1");
            }

            Assert.AreEqual(55000, heist.lootTotal);
            yield return null;
        }

        // GDD 13.11 smash-and-grab: through whole laminated glass nothing is reached; the crowbar smashes it (Z5, loud),
        // and the piece is taken only inside the 3 s the grille needs to drop.
        [UnityTest]
        public IEnumerator Display_Watch_Is_Not_Reached_From_The_Street_Through_Whole_Glass()
        {
            Loot watch = Watch();
            yield return bot.WalkTo(StreetAtWindow);
            Assert.AreEqual("Street", bot.Room);
            yield return bot.Interact(watch.GetComponent<Collider>());
            Assert.IsInstanceOf<GlassPane>(interactor.Current, "Aiming at the watch from the street meets the glass first");
            Assert.AreEqual(0, heist.Loot, "Reached through whole glass");
            Assert.IsTrue(watch.gameObject.activeSelf);
        }

        [UnityTest]
        public IEnumerator Smashed_Pane_Gives_The_Watch_Only_Before_The_Grille_Is_Down()
        {
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.Crowbar }));
            Assert.IsNotNull(inventory.Equipped, "SetLoadout equips the first tool");
            Loot watch = Watch();
            GlassPane pane = GameObject.Find(Alarm + "/Shop Window East").GetComponent<GlassPane>();
            yield return bot.WalkTo(StreetAtWindow);
            yield return bot.Hold(pane.pane, 1.6f);
            Assert.IsTrue(pane.Broken, "The crowbar smashed the pane");
            Assert.AreEqual(HeistState.Phase.Alarm, heist.Current, "Z5 glass-break");
            Assert.AreEqual(AlarmKind.Loud, heist.Kind);
            yield return bot.Interact(watch.GetComponent<Collider>());
            Assert.AreEqual(1500, heist.Loot, "Smash and grab inside the grille's drop");
        }

        [UnityTest]
        public IEnumerator Grille_Down_Keeps_The_Watch_Behind_A_Smashed_Pane()
        {
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.Crowbar }));
            Assert.IsNotNull(inventory.Equipped, "SetLoadout equips the first tool");
            Loot watch = Watch();
            GlassPane pane = GameObject.Find(Alarm + "/Shop Window East").GetComponent<GlassPane>();
            Shutter grille = GameObject.Find(Alarm + "/Grille East").GetComponent<Shutter>();
            yield return bot.WalkTo(StreetAtWindow);
            yield return bot.Hold(pane.pane, 1.6f);
            Assert.IsTrue(pane.Broken);
            yield return bot.Wait(EscalationRules.GrilleDropSeconds + 0.3f);
            Assert.IsTrue(grille.IsDown, "Lockdown with power drops the grille");
            bot.LookAt(watch.GetComponent<Collider>().bounds.center);
            yield return null;
            Assert.IsNotInstanceOf<Loot>(interactor.Current, "The watch is in reach through the grille");
            bot.Input.frame.interact = true;
            yield return bot.Wait(0.1f);
            Assert.AreEqual(0, heist.Loot, "Reached through the grille");
        }

        // From inside: the showcase lock holds against bare hands and opens with the L1 card (taken by real input) or a pick.
        [UnityTest]
        public IEnumerator Display_Watch_Needs_The_L1_Card_Or_A_Tool_From_Inside()
        {
            TestWorld.DisarmAlarm();
            Door showcase = GameObject.Find(Showcase).GetComponent<Door>();
            Loot watch = Watch();
            bot.Player.Teleport(ShowcaseStand + Vector3.up * 0.02f, 180f);
            yield return bot.Wait(0.2f);
            yield return bot.Interact(watch.GetComponent<Collider>());
            Assert.AreSame(showcase, interactor.Current, "The shut showcase is in front of the watch");
            Assert.AreEqual("Locked (tier 1)", interactor.Prompt);
            Assert.IsFalse(showcase.IsOpen);
            Assert.AreEqual(0, heist.Loot);

            // The kitchen card, taken in the staff room, then back through the staff door with it.
            bot.Player.Teleport(new Vector3(2f, 0.02f, 13.4f), 180f);
            yield return bot.Wait(0.2f);
            yield return bot.Interact(GameObject.Find("Level/Pickups/Key Card L1").GetComponent<Collider>());
            Assert.AreEqual(1, inventory.KeyLevel);
            yield return bot.WalkTo(ShowcaseStand);
            Assert.AreEqual("Showroom", bot.Room);
            yield return bot.Interact(showcase.leaf);
            yield return bot.Wait(0.5f);
            Assert.IsTrue(showcase.IsOpen, "The L1 card opens the showcase");
            Assert.AreEqual(LockOpener.Card, showcase.Lock.UnlockedBy);
            yield return bot.Interact(watch.GetComponent<Collider>());
            Assert.AreEqual(1500, heist.Loot);
        }

        [UnityTest]
        public IEnumerator Lock_Pick_Opens_The_Showcase_In_Six_Seconds()
        {
            TestWorld.DisarmAlarm();
            Assert.IsTrue(inventory.SetLoadout(new[] { ToolId.LockPick }));
            Assert.IsNotNull(inventory.Equipped, "SetLoadout equips the first tool");
            Door showcase = GameObject.Find(Showcase).GetComponent<Door>();
            bot.Player.Teleport(ShowcaseStand + Vector3.up * 0.02f, 180f);
            yield return bot.Wait(0.2f);
            yield return bot.Interact(showcase.leaf);
            Assert.AreEqual("Hold E: Lock pick (6 s)", interactor.HoldPrompt);
            yield return bot.Hold(showcase.leaf, 3f);
            Assert.IsTrue(showcase.IsLocked, "Half a pick does nothing");
            yield return bot.Hold(showcase.leaf, 6.1f);
            Assert.IsFalse(showcase.IsLocked);
            Assert.IsFalse(showcase.Lock.WasForced, "A pick leaves no damage");
            yield return bot.Interact(showcase.leaf);
            yield return bot.Wait(0.5f);
            yield return bot.Interact(Watch().GetComponent<Collider>());
            Assert.AreEqual(1500, heist.Loot);
        }

        [UnityTest]
        public IEnumerator Lock_Facts_Name_The_Contact_And_The_Alarmed_Reader()
        {
            string Facts(string path) => IntelSubject.LockFacts(GameObject.Find(path).GetComponent<Lock>());
            foreach (string path in new[] { "Level/Doors/Front Door", "Level/Doors/Back Door", "Level/Traversals/Roof Hatch", "Level/Traversals/Basement Window" })
                StringAssert.Contains("contact", Facts(path), path);
            foreach (string path in new[] { "Level/Doors/Stockroom Door", "Level/Doors/Strong Room Door" })
                StringAssert.EndsWith("card level 2, card reader, alarmed", Facts(path), path);
            foreach (string path in new[] { "Level/Doors/Staff Door", "Level/Doors/Office Door", "Level/Doors/Workshop Door", Showcase })
            {
                StringAssert.DoesNotContain("alarmed", Facts(path), path + " is not on the panel (GDD 13.3)");
                StringAssert.DoesNotContain("contact", Facts(path), path);
            }

            IntelRecord keypad = GameObject.Find(Alarm + "/Keypad").GetComponent<IntelSubject>().Describe();
            StringAssert.Contains("BATTERY FAULT", keypad.facts);
            StringAssert.Contains("Z7 Safe", keypad.facts);
            IntelRecord checklist = FindInactive(Alarm + "/Closing Checklist").GetComponent<IntelSubject>().Describe();
            Assert.AreEqual("alarm code 2481; checked at closing: front door, back door", checklist.facts);
            Assert.IsTrue(FindInactive(Alarm + "/Closing Checklist").GetComponent<IntelSubject>().closeOnly);
            Assert.IsTrue(GameObject.Find(Alarm + "/Keypad").GetComponent<IntelSubject>().closeOnly);
            IntelRecord magnet = GameObject.Find("Level/Doors/Strong Room Door/Maglock").GetComponent<IntelSubject>().Describe();
            Assert.AreEqual("maglock; green break-glass on the strong room side", magnet.facts);
            yield return null;
        }

        // Every new subject, learned by day by a Bot that walks to the stand the OBSERVABILITY audit names and looks.
        // People and cameras are off and the doors open: this is about what can be seen, not about getting there unseen.
        static readonly (string id, Vector3 stand)[] Stands =
        {
            ("Security/Alarm/Glass Break West", new Vector3(1f, 0f, -0.5f)),
            ("Security/Alarm/Glass Break East", new Vector3(9f, 0f, -0.5f)),
            ("Security/Alarm/Front Door Contact", new Vector3(5f, 0f, 0.5f)),
            ("Ground/Props/Window East/Showcase East", new Vector3(7.75f, 0f, 1.5f)),
            ("Ground/Props/Window West/Showcase West", new Vector3(2.25f, 0f, 1.5f)),
            ("Hiding Spots/Consultation Table", new Vector3(2.75f, 0f, 8.5f)),
            ("Security/Alarm/Keypad", new Vector3(4.75f, 0f, 13.5f)),
            ("Security/Alarm/Back Door Contact", new Vector3(4.5f, 0f, 13.5f)),
            ("Security/Alarm/Closing Checklist", new Vector3(2.25f, 0f, 13.5f)),
            ("Security/Alarm/Roof Hatch Contact", new Vector3(1.25f, 0f, 13f)),
            ("Hiding Spots/Office Desk Knee-hole", new Vector3(1.75f, 0f, 10.5f)),
            ("Doors/Stockroom Door/Maglock", new Vector3(8.25f, 0f, 9f)),
            ("Security/Alarm/Stockroom Door Contact", new Vector3(8.25f, 0f, 10f)),
            ("Doors/Strong Room Door/Maglock", new Vector3(8.25f, 0f, 10.5f)),
            ("Security/Alarm/Strong Room Door Contact", new Vector3(8.25f, 0f, 12f)),
            ("Security/Alarm/Safe Seismic Detector", new Vector3(9.25f, 0f, 12.47f)),
            ("Hiding Spots/Storage Racking", new Vector3(5f, -2.6f, 8f)),
            ("Hiding Spots/Staff Locker", new Vector3(6.5f, -2.6f, 6.25f)),
            ("Security/Alarm/Alarm Panel", new Vector3(9.5f, -2.6f, 12f)),
            ("Security/Alarm/Basement Window Contact", new Vector3(9.25f, -2.6f, 13.5f)),
            ("Hiding Spots/Bins", new Vector3(-1.5f, 0f, 17.5f)),
        };

        [UnityTest]
        public IEnumerator Every_New_Intel_Subject_Is_Learned_From_Its_Audit_Stand()
        {
            yield return Load(LevelPhase.Day);
            GameObject.Find("Level/Day").SetActive(false);
            TestWorld.UnlockAll(false);
            var subjects = Object.FindObjectsByType<IntelSubject>(FindObjectsInactive.Include).ToDictionary(s => s.id);
            var kinds = new[] { IntelKind.Sensor, IntelKind.Panel, IntelKind.Maglock, IntelKind.HidingSpot };
            var expected = subjects.Values.Where(s => kinds.Contains(s.kind) || s.GetComponent<AlarmCodeNote>() != null).Select(s => s.id).ToList();
            CollectionAssert.IsSubsetOf(expected, Stands.Select(s => s.id).ToList(), "A new subject without a stand in this test");
            Assert.AreEqual(19, expected.Count, "9 sensors, panel, keypad, checklist, 2 maglocks, 5 hiding spots");

            foreach (var (id, stand) in Stands)
            {
                Assert.IsTrue(subjects.TryGetValue(id, out IntelSubject subject), "No subject " + id);
                if (stand.z > 14f) yield return bot.WalkTo(new Vector3(4.4f, 0f, 13f));   // out by the back door, not the window
                yield return bot.WalkTo(stand);
                string truth = subject.Describe().facts;
                for (float t = 0f; t < 1.2f && (!Session.Intel.Knows(id) || Session.Intel.Get(id).facts != truth); t += Time.deltaTime)
                {
                    bot.LookAt(subject.Focus);
                    yield return null;
                }

                Assert.IsTrue(Session.Intel.Knows(id), $"{id} not learned from {stand} (focus {subject.Focus}, range {subject.Range})");
                Assert.AreEqual(truth, Session.Intel.Get(id).facts, id + " facts");
            }
        }

        [UnityTest]
        public IEnumerator Plan_Board_Draws_A_Marker_Of_Its_Own_For_Each_New_Kind()
        {
            var glyphs = new HashSet<string>();
            foreach (IntelKind kind in System.Enum.GetValues(typeof(IntelKind)))
            {
                string glyph = PlanBoard.GlyphOf(kind);
                if (glyph != "") Assert.IsTrue(glyphs.Add(glyph), "Glyph used twice: " + glyph);
            }

            foreach (IntelKind kind in new[] { IntelKind.Sensor, IntelKind.Panel, IntelKind.Maglock, IntelKind.HidingSpot })
            {
                Assert.AreNotEqual(kind.ToString(), PlanBoard.KindName(kind), kind + " has no board name");
                Assert.IsNotEmpty(PlanBoard.GlyphOf(kind), kind + " has no glyph");
                Assert.AreNotEqual(PlanBoard.KindColor(IntelKind.Room), PlanBoard.KindColor(kind), kind + " is drawn in the wall colour");
            }

            yield return null;
        }

        // Integration: the night guard's patrol and his walk to the fuse box never open a door on a contact zone.
        [UnityTest]
        public IEnumerator Night_Guard_Never_Opens_An_Armed_Door()
        {
            Guard guard = FindInactive("Level/Security/Guard").GetComponent<Guard>();
            Transform level = GameObject.Find("Level").transform;
            var armed = Object.FindObjectsByType<Sensor>(FindObjectsInactive.Include)
                .Where(s => s.kind == SensorKind.Contact && s.door != null).Select(s => s.door.name).ToList();
            Assert.AreEqual(4, armed.Count);
            int legs = 0;
            for (int i = 0; i < guard.route.Length; i++)
            {
                foreach (Vector3 to in new[] { guard.route[(i + 1) % guard.route.Length], heist.fuseBoxStand })
                {
                    List<string> doors = EscapeAudit.DoorsOnWalk(level, guard.route[i], to);
                    Assert.IsNotNull(doors, $"No walk from {guard.route[i]} to {to}");
                    CollectionAssert.IsEmpty(doors.Intersect(armed).ToList(), $"From {guard.route[i]} to {to} he opens an armed door");
                    legs++;
                }
            }

            // Control: the check sees a perimeter door when a walk does go through one.
            CollectionAssert.Contains(EscapeAudit.DoorsOnWalk(level, new Vector3(4.4f, 0f, 12f), new Vector3(4.4f, 0f, 16f)), "Back Door");
            Assert.AreEqual(12, legs);
            yield return null;
        }

        static Loot Watch() => Object.FindObjectsByType<Loot>(FindObjectsInactive.Include).Single(l => l.label == "display watch");

        static Transform FindInactive(string path)
        {
            string[] parts = path.Split('/');
            Transform t = GameObject.Find(parts[0]).transform;
            for (int i = 1; i < parts.Length && t != null; i++) t = t.Find(parts[i]);
            Assert.IsNotNull(t, "Missing " + path);
            return t;
        }
    }
}
