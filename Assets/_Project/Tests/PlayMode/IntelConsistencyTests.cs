using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M3.09: what the day shows is what the night has. And M3.04 on the built jeweller: what the pass placed there,
    // and the two levels of a door read through real play.
    public class IntelConsistencyTests
    {
        Bot bot;

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        [UnityTest]
        public IEnumerator Every_Day_Record_Matches_The_Night()
        {
            Dictionary<string, IntelRecord> day = null, night = null;
            yield return Load(LevelPhase.Day, null, records => day = records);
            yield return Load(LevelPhase.Night, null, records => night = records);

            List<string> mismatches = Compare(day, night);
            Assert.IsEmpty(mismatches, $"{mismatches.Count} of {day.Count} day records differ at night:\n" + string.Join("\n", mismatches));

            // Control: the comparison covers the whole building, not an empty list.
            var kinds = day.Values.Select(r => r.kind).Distinct().ToList();
            foreach (IntelKind kind in new[] { IntelKind.Room, IntelKind.Door, IntelKind.Camera, IntelKind.Guard, IntelKind.Loot,
                         IntelKind.Safe, IntelKind.KeyCard, IntelKind.FuseBox, IntelKind.Note,
                         IntelKind.Sensor, IntelKind.Panel, IntelKind.Maglock, IntelKind.HidingSpot })
                CollectionAssert.Contains(kinds, kind, "No " + kind + " subject in the built level");
            TestContext.WriteLine($"{day.Count} records compared, kinds: {string.Join(", ", kinds)}");
        }

        // The comparison must be able to fail: a camera moved and a lock changed at night are both reported.
        [UnityTest]
        public IEnumerator A_Camera_Moved_And_A_Lock_Changed_At_Night_Are_Reported()
        {
            Dictionary<string, IntelRecord> day = null, night = null;
            yield return Load(LevelPhase.Day, null, records => day = records);
            yield return Load(LevelPhase.Night, () =>
            {
                GameObject.Find("Level/Security/Camera Corridor").transform.position += new Vector3(0.5f, 0f, 0f);
                GameObject.Find("Level/Doors/Office Door").GetComponent<Lock>().keyLevel = 1;
            }, records => night = records);

            List<string> mismatches = Compare(day, night);
            Assert.AreEqual(2, mismatches.Count, string.Join("\n", mismatches));
            Assert.IsTrue(mismatches.Any(m => m.StartsWith("Security/Camera Corridor:")), string.Join("\n", mismatches));
            Assert.IsTrue(mismatches.Any(m => m.StartsWith("Doors/Office Door:") && m.Contains("card level 2") && m.Contains("card level 1")),
                string.Join("\n", mismatches));
        }

        [UnityTest]
        public IEnumerator Built_Level_Has_The_Subjects_The_Design_Lists()
        {
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            var ids = Object.FindObjectsByType<IntelSubject>(FindObjectsInactive.Include).Select(s => s.id).ToList();
            foreach (string id in new[]
                     {
                         "Rooms/Showroom", "Rooms/Strong Room", "Rooms/Street", "Rooms/Roof", "Rooms/Light Well",
                         "Doors/Front Door", "Doors/Back Door", "Doors/Office Door", "Doors/Strong Room Door",
                         "Traversals/Roof Hatch", "Traversals/Basement Window",
                         "Security/Camera Showroom", "Security/Camera Corridor", "Security/Camera Strong Room",
                         "Security/Guard", "Security/Guard/Belt Card",
                         "Loot/gold bar case", "Loot/watch box", "Loot/watch box #2", "Loot/cash box",
                         "Ground/Props/Safe", "Pickups/Key Card L1", "Pickups/Safe Code Note", "Basement/Props/Fuse Box",
                         // M4.11, M4.08
                         "Loot/display watch", "Ground/Props/Window East/Showcase East", "Security/Alarm/Keypad",
                         "Security/Alarm/Closing Checklist", "Security/Alarm/Alarm Panel", "Security/Alarm/Front Door Contact",
                         "Security/Alarm/Safe Seismic Detector", "Doors/Stockroom Door/Maglock", "Hiding Spots/Bins",
                     })
                CollectionAssert.Contains(ids, id, "Missing subject " + id);

            CollectionAssert.DoesNotContain(ids, "Doors/Stair Door", "An unlocked door that is no entry is nothing to learn");
            Assert.IsFalse(ids.Any(id => id.StartsWith("Loot/jewellery tray")), "Loot in a shut safe is not a subject of its own");
            Assert.AreEqual(ids.Count, ids.Distinct().Count(), "Duplicate ids");
            Assert.IsTrue(GameObject.Find("Level/Pickups/Safe Code Note").GetComponent<IntelSubject>().closeOnly);
        }

        // Day, from the street: the front door is known from the spawn without its lock, and read from the reach.
        [UnityTest]
        public IEnumerator Front_Door_Is_Seen_From_The_Street_And_Read_Up_Close()
        {
            yield return LoadQuiet(LevelPhase.Day);
            const string id = "Doors/Front Door";
            var subject = GameObject.Find("Level/Doors/Front Door").GetComponent<IntelSubject>();
            string lockFacts = IntelSubject.LockFacts(subject.GetComponent<Lock>());
            Assert.IsNotNull(lockFacts, "Control: the front door has a lock");

            bot.Player.Teleport(new Vector3(5f, 0.02f, -3.5f), 180f);
            yield return null;
            yield return Watch(bot, subject.Focus, 1f);
            Assert.IsTrue(Session.Intel.Knows(id), "The front door was not learned from the street");
            Assert.IsNull(Session.Intel.Get(id).facts, "Lock facts read from 3.5 m");
            Assert.IsTrue(Session.Intel.Knows("Rooms/Street"), "Standing in the street did not learn it");

            yield return bot.WalkTo(new Vector3(5f, 0f, -1.4f));
            bot.Player.SetLook(180f, 0f);
            yield return null;
            yield return Watch(bot, subject.Focus, 1f);
            Assert.AreEqual(lockFacts, Session.Intel.Get(id).facts, "Lock facts not read from the doorstep");
        }

        // The trays in the shut safe are no subject: standing at the safe teaches the safe, and with the safe open
        // the trays still teach nothing.
        [UnityTest]
        public IEnumerator Loot_In_The_Shut_Safe_Is_Not_Known()
        {
            yield return LoadQuiet(LevelPhase.Night);
            var safe = GameObject.Find("Level/Ground/Props/Safe").GetComponent<Safe>();
            Vector3 trays = safe.contents[1].transform.position;

            bot.Player.Teleport(new Vector3(8f, 0.02f, 12.6f), 90f);
            yield return Watch(bot, safe.transform.position, 1f);
            Assert.IsTrue(Session.Intel.Knows("Ground/Props/Safe"), "The safe was not learned from 1.5 m");
            Assert.AreEqual("tier 3", Session.Intel.Get("Ground/Props/Safe").facts);

            TestWorld.UnlockAll();
            Assert.IsTrue(safe.IsOpen, "Control: the safe must be open now");
            yield return Watch(bot, trays, 1.5f);
            Assert.IsEmpty(Session.Intel.OfKind(IntelKind.Loot).Where(r => r.label == "jewellery tray").ToList(),
                "Safe contents became intel");
            foreach (GameObject tray in safe.contents) Assert.IsNull(tray.GetComponent<IntelSubject>());
        }

        // The level in a phase with the guard and the cameras switched off, so nothing but looking happens.
        // Their objects stay active: their subjects can still be seen.
        IEnumerator LoadQuiet(LevelPhase phase)
        {
            Session.Begin(phase);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            foreach (Guard guard in Object.FindObjectsByType<Guard>())
            {
                guard.enabled = false;
                guard.GetComponent<NavMeshAgent>().enabled = false;
            }

            foreach (SecurityCamera camera in Object.FindObjectsByType<SecurityCamera>()) camera.enabled = false;
            yield return null;
        }

        static IEnumerator Watch(Bot bot, Vector3 point, float seconds)
        {
            bot.Input.frame.move = Vector2.zero;
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                bot.LookAt(point);
                yield return null;
            }
        }

        // Loads the jeweller in a phase (keeping the session, as Session.Load does), optionally changes the world, and
        // takes the truth about every subject, active or not.
        static IEnumerator Load(LevelPhase phase, System.Action change, System.Action<Dictionary<string, IntelRecord>> take)
        {
            if (phase == LevelPhase.Day) Session.Begin(LevelPhase.Day);
            Session.Load(phase);
            yield return null;
            yield return null;
            Assert.AreEqual(phase, Session.Phase);
            change?.Invoke();
            var records = new Dictionary<string, IntelRecord>();
            foreach (IntelSubject subject in Object.FindObjectsByType<IntelSubject>(FindObjectsInactive.Include))
            {
                Assert.IsFalse(records.ContainsKey(subject.id), "Duplicate id " + subject.id);
                records.Add(subject.id, subject.Describe());
            }

            take(records);
        }

        // One line per day record that the night does not have, or has differently.
        static List<string> Compare(Dictionary<string, IntelRecord> day, Dictionary<string, IntelRecord> night)
        {
            var mismatches = new List<string>();
            foreach (IntelRecord seen in day.Values.OrderBy(r => r.id))
            {
                if (!night.TryGetValue(seen.id, out IntelRecord truth)) mismatches.Add($"{seen.id}: missing at night");
                else if (!seen.SameAs(truth)) mismatches.Add($"{seen.id}: day {Format(seen)} | night {Format(truth)}");
            }

            return mismatches;
        }

        static string Format(IntelRecord r)
        {
            string path = r.path == null ? "-" : string.Join(" ", r.path.Select(p => p.ToString("F2")));
            return $"{r.kind} '{r.label}' in {r.room ?? "-"} at {r.position:F2}, facts {r.facts ?? "-"}, path {path}";
        }
    }
}
