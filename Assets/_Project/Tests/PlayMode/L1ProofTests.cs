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
    // M6-L1 proof (docs/LEVEL_L1.md 5 to 9, 14): that L1 cannot be entered silently without a fact the player could have
    // scouted, that a careless player is caught for such a fact, and what every scouting stand lets him learn. On the
    // built scene (with the art when it was imported), through the real components and the Bot.
    public class L1ProofTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        static int teardowns;

        Bot bot;
        HeistState heist;

        IEnumerator Load(LevelPhase phase, params string[] unlatched)
        {
            Time.captureFramerate = 50;
            Session.Begin(phase);
            foreach (string id in unlatched) Session.Unlatched.Add(id);
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene("L1");
#endif
            yield return null;
            yield return null;
            heist = HeistState.Instance;
            Assert.IsNotNull(heist, "No HeistState in L1: rebuild with Dry Run > Rebuild L1");
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 proof " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        static T At<T>(string path) where T : Component
        {
            GameObject found = GameObject.Find(path);
            Assert.IsNotNull(found, path);
            T c = found.GetComponent<T>();
            Assert.IsNotNull(c, $"{path} has no {typeof(T).Name}");
            return c;
        }

        static void Off(params string[] paths)
        {
            foreach (string path in paths)
            {
                GameObject g = GameObject.Find(path);
                if (g != null) g.SetActive(false);
            }
        }

        static void CamerasOff()
        {
            foreach (SecurityCamera c in Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude)) c.gameObject.SetActive(false);
        }

        IEnumerator Stand(Vector3 feet, float yaw)
        {
            bot.Player.Teleport(new Vector3(feet.x, feet.y + 0.02f, feet.z), yaw);
            yield return bot.Wait(0.2f);
        }

        IEnumerator Arm(ToolId tool)
        {
            Inventory inventory = Inventory.Of(bot.Player);
            Assert.IsTrue(inventory.SetLoadout(new[] { tool }), "Loadout " + tool);
            inventory.Equip(1);
            yield return null;
        }

        static string Way(L1Layout layout, string name, out Vector3 outside)
        {
            foreach (L1Layout.Way w in layout.waysIn)
                if (w.name == name)
                {
                    outside = w.outside;
                    return w.into;
                }

            Assert.Fail("No way in named " + name);
            outside = Vector3.zero;
            return null;
        }

        // ---------------------------------------------------------------- 2. careless runs (LEVEL_L1 6, 8)

        // The canal door is glazed and in the showroom camera's sweep (the canal window pavement shows the camera through
        // the open-backed display). A player who picks it there for the 14 s of a tier 2 lock is made out through the glass.
        // The guard is off so that the camera is the only watcher.
        [UnityTest]
        public IEnumerator Careless_Canal_Door_Picked_Under_The_Showroom_Camera_Is_Seen_By_It()
        {
            yield return Load(LevelPhase.Night);
            Off("Level/Security/Guard");
            L1Layout layout = L1Layout.Find();
            Way(layout, "Canal Door", out Vector3 outside);
            Door door = At<Door>("Level/Doors/Canal Door");
            SecurityCamera camera = At<SecurityCamera>("Level/Security/Camera Showroom");
            yield return Arm(ToolId.LockPick);
            yield return Stand(outside, 90f);
            float peak = 0f;
            float t = 0f;
            bot.LookAt(door.leaf.bounds.center);
            bot.Input.frame.interactHeld = true;
            while (t < 16f && heist.Kind == null)
            {
                bot.LookAt(door.leaf.bounds.center);
                peak = Mathf.Max(peak, camera.Meter);
                t += Time.deltaTime;
                yield return null;
            }

            bot.Input.frame.interactHeld = false;
            Assert.AreEqual(AlarmKind.Silent, heist.Kind, $"The showroom camera never raised its alarm (peak meter {peak:0.00}, lock {(door.Lock.IsLocked ? "still locked" : "picked")} after {t:0.0} s)");
            Assert.AreEqual(SecurityCamera.Reason, heist.AlarmReason);
            Assert.GreaterOrEqual(peak, 0.99f, "It was the showroom camera");
            Assert.IsNull(Hud.AlarmText(heist), "A silent alarm gives the player no cue");
            Debug.Log($"[DryRun] L1 careless canal door: seen by the showroom camera after {t:0.0} s of picking");

            Object.FindAnyObjectByType<Getaway>().Interact(bot.Player);
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current);
            Assert.AreEqual(RunOutcome.Empty, heist.Result);
            StringAssert.StartsWith("Empty", Hud.EndTextFor(heist));
        }

        // The front door's contact is on Z1, instant (the closing checklist names the front door): opened without the
        // panel unset, it raises the loud alarm the HUD names, the lockdown and the shutter.
        [UnityTest]
        public IEnumerator Careless_Front_Door_Opened_Trips_Its_Z1_Contact()
        {
            yield return Load(LevelPhase.Night);
            Off("Level/Security/Guard");
            CamerasOff();
            Door door = At<Door>("Level/Doors/Front Door");
            door.Lock.Unlock(false, LockOpener.Tool);          // picked: a lock pick on tier 2 takes 14 s
            yield return Stand(door.Lock.outsidePoint - Vector3.up, 45f);
            yield return bot.WalkTo(RoomVolume.Find("Showroom").anchor, 20f);
            Assert.IsTrue(door.IsOpen, "The bot went in by the front door");
            Assert.AreEqual(AlarmKind.Loud, heist.Kind);
            StringAssert.Contains("Z1", heist.AlarmReason);
            StringAssert.Contains("Z1", Hud.AlarmText(heist), "The HUD names the zone");
            Assert.IsTrue(heist.LockdownEngaged, "Lockdown");
            yield return bot.Wait(3.2f);
            Assert.IsTrue(Object.FindAnyObjectByType<Shutter>().IsDown, "The shutter is down");
        }

        // The shop window's glass-break sensor (Z5) is seen from the pavement at the shop window: a crowbar through the
        // laminated pane trips it, the shutter drops in 3 s, and the display watch is only taken if the hand is quicker.
        [UnityTest]
        public IEnumerator Careless_Shop_Window_Smashed_Trips_The_Glass_Break()
        {
            yield return Load(LevelPhase.Night);
            Off("Level/Security/Guard");
            CamerasOff();
            GlassPane pane = At<GlassPane>("Level/Traversals/Shop Window (smash)/Pane");
            yield return Arm(ToolId.Crowbar);
            yield return Stand(new Vector3(2.9f, 0f, -1.1f), 0f);
            yield return bot.Hold(pane.pane, Inventory.Of(bot.Player).Equipped.glazingSeconds + 0.3f);
            Assert.IsTrue(pane.Broken, "The crowbar broke the pane");
            Assert.AreEqual(AlarmKind.Loud, heist.Kind);
            StringAssert.Contains("Z5", heist.AlarmReason);
            StringAssert.Contains("Z5", Hud.AlarmText(heist));
            yield return bot.Wait(3.2f);
            Assert.IsTrue(Object.FindAnyObjectByType<Shutter>().IsDown, "The shutter is down over the display");
        }
        // ---------------------------------------------------------------- 3. no silent entry without a scouted fact

        // For each of the seven ways in: the facts a player must have scouted to go in silently (LEVEL_L1 5 to 7, 14), and
        // what trips when he goes in without them. The guard and the cameras are off: the zone alone is under test.
        public static readonly string[] Ways = { "Front Door", "Canal Door", "Side Door", "Fire Exit", "Stair Gate", "Stair Window", "Basement Window" };

        public static readonly Dictionary<string, string> Facts = new Dictionary<string, string>
        {
            ["Front Door"] = "Z1 contact, instant (closing checklist): silent only once the panel is unset by the code from the checklist, from inside, or the power is cut (fuse box, BATTERY FAULT on the keypad)",
            ["Canal Door"] = "Z1 contact, instant (closing checklist): as the front door",
            ["Side Door"] = "Z2 entry route, 30 s (keypad beside it): silent with the code from the closing checklist, or the fuse box reached inside the 30 s",
            ["Fire Exit"] = "Z3 contact, instant; it relatches, so it cannot be left open by day: silent only with the panel unset or the power cut",
            ["Stair Gate"] = "a padlock with no sensor, but it leads only to the fire exit (Z3) and the stair window (Z4): the gate's fact is one of theirs",
            ["Stair Window"] = "Z4 contact; not checked at closing: unlatched by day it is omitted for the night",
            ["Basement Window"] = "the grille's padlock (no sensor) and the pane's Z4 contact; not checked at closing: the pane unlatched by day is omitted",
        };

        [UnityTest]
        public IEnumerator No_Silent_Entry_Without_The_Scouted_Fact([ValueSource(nameof(Ways))] string way)
        {
            yield return Load(LevelPhase.Night);
            Off("Level/Security/Guard");
            CamerasOff();
            Debug.Log($"[DryRun] L1 way in {way}: {Facts[way]}");
            switch (way)
            {
                case "Front Door":
                case "Canal Door":
                case "Fire Exit":
                {
                    Door door = At<Door>("Level/Doors/" + way);
                    door.Lock.Unlock(true, LockOpener.Tool);
                    door.Open(door.Lock.outsidePoint);
                    yield return null;
                    Assert.AreEqual(AlarmKind.Loud, heist.Kind, way);
                    StringAssert.Contains(way == "Fire Exit" ? "Z3" : "Z1", heist.AlarmReason);
                    break;
                }
                case "Side Door":
                {
                    Door door = At<Door>("Level/Doors/Side Door");
                    door.Lock.Unlock(true, LockOpener.Tool);
                    door.Open(door.Lock.outsidePoint);
                    yield return bot.Wait(29f);
                    Assert.IsNull(heist.Kind, "The entry route gives 30 s");
                    yield return bot.Wait(1.5f);
                    Assert.AreEqual(AlarmKind.Loud, heist.Kind);
                    StringAssert.Contains("Z2", heist.AlarmReason);
                    break;
                }
                case "Stair Gate":
                {
                    Door gate = At<Door>("Level/Traversals/Stair Gate");
                    gate.Lock.Unlock(true, LockOpener.Tool);
                    gate.Open(gate.Lock.outsidePoint);
                    yield return bot.Wait(1f);
                    Assert.IsNull(heist.Kind, "The gate itself is silent");
                    // Up the stair: the fire exit and the stair window are the only ways on, each on its zone.
                    Door exit = At<Door>("Level/Doors/Fire Exit");
                    exit.Lock.Unlock(true, LockOpener.Tool);
                    exit.Open(exit.Lock.outsidePoint);
                    yield return null;
                    Assert.AreEqual(AlarmKind.Loud, heist.Kind, "Through the gate and the fire exit");
                    StringAssert.Contains("Z3", heist.AlarmReason);
                    break;
                }
                case "Stair Window":
                case "Basement Window":
                {
                    TraversalLink link = At<TraversalLink>("Level/Traversals/" + way);
                    foreach (Lock barrier in link.barriers) barrier.Unlock(true, LockOpener.Tool);
                    yield return Stand(link.StartPoint, 0f);
                    yield return bot.Use(link.opens[0].leaf);
                    yield return null;
                    Assert.AreEqual(AlarmKind.Loud, heist.Kind, $"In through the {way} with its pane forced: {heist.AlarmReason}");
                    StringAssert.Contains("Z4", heist.AlarmReason);
                    break;
                }
            }
        }

        // The control for the windows: the fact scouted and used (the latch opened from inside by day, not checked at
        // closing), the same way in at night is silent.
        [UnityTest]
        public IEnumerator Window_Unlatched_By_Day_Lets_The_Night_In_Silently([Values("Stair Window", "Basement Window")] string way)
        {
            yield return Load(LevelPhase.Night);
            string id = At<TraversalLink>("Level/Traversals/" + way).barriers.Last().Id;
            yield return TearDown();
            yield return Load(LevelPhase.Night, id);
            Off("Level/Security/Guard");
            CamerasOff();
            TraversalLink link = At<TraversalLink>("Level/Traversals/" + way);
            Assert.IsFalse(link.barriers.Last().IsLocked, "Left unlatched by day: open at night");
            foreach (Lock barrier in link.barriers.Where(b => b.IsLocked)) barrier.Unlock(false, LockOpener.Tool);   // the grille's padlock, picked
            yield return Stand(link.StartPoint, 0f);
            yield return bot.Use(link.opens[0].leaf);
            yield return bot.Wait(1f);
            Assert.IsNull(heist.Kind, $"In through the {way} with its latch left open by day: {heist.AlarmReason}");
            Assert.AreEqual(link.EndPoint.y < -1f ? "Utility" : "Stairwell", bot.Room);
        }
        // ---------------------------------------------------------------- 4. intel per scouting stand

        // What the player learns from each stand of the JSON by day: standing there, he looks at every subject in its
        // range for as long as the Observer needs (its dwell, plus a margin), one at a time; a subject counts when its
        // record (and, for a lock read from 2.5 m, its facts) reaches the intel. The day people walk as they do.
        public static readonly string[] Stands =
        {
            "Bus shelter", "Cafe terrace, south table", "Pavement at the shop window", "Quay railing opposite the shop",
            "Beside the parked van", "Yard mouth, by the bins", "Pavement at the canal window",
        };

        // label of the subject, and whether its lock facts must be read as well
        // The subjects each stand must teach (labels of their IntelSubjects; true: the lock facts read too). What the JSON
        // claims beyond these was measured as not learnable and taken out of its "sees" on 30-11 (LEVEL_L1 8).
        public static readonly Dictionary<string, (string label, bool facts)[]> StandLearns = new Dictionary<string, (string, bool)[]>
        {
            ["Bus shelter"] = new[] { ("Front Door", false), ("Canal Door", false), ("Side Street", false) },
            ["Cafe terrace, south table"] = new[] { ("Canal Door", false), ("Side Street", false) },
            ["Pavement at the shop window"] = new[] { ("display watch", false), ("Glass Break", false), ("Showcase", true), ("Front Door Contact", false),
                ("Basement Window", true), ("Side Door", false) },
            ["Quay railing opposite the shop"] = new[] { ("Street", false), ("Yard Mouth", false), ("Side Street", false) },
            ["Beside the parked van"] = new[] { ("Side Door", false), ("Stair Gate", false), ("Sash", false), ("Bins", false), ("Street", false), ("Yard Mouth", false) },
            ["Yard mouth, by the bins"] = new[] { ("Side Door", true), ("Stair Gate", false), ("Yard Mouth", false) },
            ["Pavement at the canal window"] = new[] { ("Canal Door", true), ("Glass Break Canal", false), ("Camera Showroom", false), ("Side Street", false) },
        };

        IEnumerator LearnFrom(Vector3 stand, List<string> learned, List<string> missed)
        {
            yield return Stand(stand, 0f);
            Vector3 eye = bot.Player.EyePosition;
            foreach (IntelSubject subject in IntelSubject.Active.ToList())
            {
                if (subject == null || subject.kind == IntelKind.Room) continue;
                float distance = Vector3.Distance(eye, subject.Focus);
                if (distance > subject.Range) continue;
                bool before = Session.Intel.Get(subject.id) != null;
                for (float t = 0f; t < 1.0f; t += Time.deltaTime)
                {
                    bot.LookAt(subject.Focus);
                    yield return null;
                }

                IntelRecord record = Session.Intel.Get(subject.id);
                string line = $"{subject.label} ({subject.kind}, {distance:0.0} m){(record != null && record.facts != null ? " with facts" : "")}";
                if (record != null) learned.Add(line);
                else if (record == null)
                {
                    string why = "?";
                    Vector3 e = bot.Player.EyePosition;
                    if (Physics.Linecast(e, subject.Focus, out RaycastHit hit, Sight.ThroughGlassMask, QueryTriggerInteraction.Ignore) && !hit.collider.transform.IsChildOf(subject.transform))
                        why = "blocked by " + Path(hit.collider.transform) + $" at {hit.distance:0.0} m";
                    missed.Add(line + " [" + why + "]");
                }
            }
        }

        static string Path(Transform t)
        {
            string p = t.name;
            for (Transform q = t.parent; q != null; q = q.parent) p = q.name + "/" + p;
            return p;
        }

        [UnityTest]
        public IEnumerator Each_Stand_Teaches_What_The_Json_Says([ValueSource(nameof(Stands))] string name)
        {
            yield return Load(LevelPhase.Day);
            L1Layout layout = L1Layout.Find();
            L1Layout.Stand stand = layout.scouting.First(s => s.name == name);
            Session.Intel = new Intel();
            var learned = new List<string>();
            var missed = new List<string>();
            yield return LearnFrom(stand.position, learned, missed);
            Debug.Log($"[DryRun] L1 stand '{name}' learns: {string.Join("; ", learned)} | in range, not seen: {string.Join("; ", missed)}");
            if (StandLearns.TryGetValue(name, out var expected))
                foreach (var (label, facts) in expected)
                {
                    IntelRecord record = Session.Intel.Records.FirstOrDefault(r => r.label == label);
                    Assert.IsNotNull(record, $"{name}: {label} is not learned (learned: {string.Join("; ", learned)})");
                    if (facts) Assert.IsNotNull(record.facts, $"{name}: {label} is seen, its lock not read");
                }
        }
    }
}