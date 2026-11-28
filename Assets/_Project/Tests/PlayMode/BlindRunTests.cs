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
    // M4.12 blind-run gate (GDD 13.12): no intel, no plan, the level's default start on the street and its default van,
    // the night as built with the guard, the cameras, the panel and the police all live. The bot plays the naive lines a
    // first-time player takes: the nearest target first, the fastest tool on each lock, a held door skipped, and away to
    // the van when everything reachable is taken or police stage 1 is less than the walk to the van plus 10 s away.
    // A take counts only if he drives off. Each run must stay under the cap: 25% of the level's value.
    public class BlindRunTests
    {
        const int LevelValue = 55000;
        const int Cap = LevelValue / 4;   // 13,750
        static readonly Vector3 VanStand = EscapingPlayer.VanStand;
        static readonly Vector3 StreetAtWindow = new Vector3(7.8f, 0f, -0.5f);
        static readonly Vector3 FrontDoorOutside = new Vector3(5f, 0f, -0.9f);
        static readonly Vector3 ShowcaseStand = new Vector3(7.6f, 0f, 1.75f);
        static readonly Vector3 KeypadStand = new Vector3(4.75f, 0f, 13.3f);
        static readonly Vector3 ChecklistStand = new Vector3(2.35f, 0f, 13.2f);
        static readonly Vector3 OfficeStand = new Vector3(1.9f, 0f, 10.8f);
        static readonly Vector3 StockStand = new Vector3(8.4f, 0f, 10.5f);
        static readonly Vector3 StrongStand = new Vector3(8.4f, 0f, 12.5f);
        static readonly Vector3 SafeStand = new Vector3(8.4f, 0f, 13.0f);   // in front of the safe, clear of its open leaf
        static readonly Vector3 FuseStand = new Vector3(9.2f, -2.6f, 11.3f);

        Bot bot;
        Inventory inventory;
        Interactor interactor;
        HeistState heist;
        AlarmPanel panel;
        EscapingPlayer esc;
        bool leave;
        string firstAlarm;
        float nightStart;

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
            interactor = bot.Player.GetComponent<Interactor>();
            heist = HeistState.Instance;
            panel = AlarmPanel.Instance;
            esc = new EscapingPlayer(bot, heist);
            leave = false;
            firstAlarm = null;
            nightStart = Time.time;
            heist.AlarmRaised += (kind, reason) => firstAlarm ??= $"{kind} at {Time.time - nightStart:0} s, {reason}";
            yield return null;
            Assert.IsTrue(panel.IsSet, "Control: the panel is set");
            Assert.IsTrue(GameObject.Find("Level/Security/Guard").activeInHierarchy, "Control: the night guard is on duty");
        }

        // Guard on duty: the night as built, the gate (held to the cap). Off duty: what the building alone gives a blind
        // player who keeps out of the guard's way by luck (the alarm layer only, as the estimates of GDD 13.12 are made),
        // reported as the upper bound. Cameras, panel and police run in both.
        void Duty(bool guardOnDuty)
        {
            onDuty = guardOnDuty;
            if (guardOnDuty) return;
            GameObject guard = GameObject.Find("Level/Security/Guard");
            guard.GetComponent<Guard>().enabled = false;
            guard.GetComponent<NavMeshAgent>().enabled = false;
            guard.SetActive(false);
        }

        static string DutyName(bool onDuty) => onDuty ? "guard on duty" : "guard off duty";

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        // ---------------------------------------------------------------------------------------------------------
        // The runs

        [UnityTest]
        public IEnumerator Smash_And_Grab_From_The_Street_With_A_Crowbar([Values(true, false)] bool guard)
        {
            Duty(guard);
            Loadout(ToolId.Crowbar);
            yield return Do(bot.WalkTo(StreetAtWindow));
            GlassPane pane = GameObject.Find("Level/Security/Alarm/Shop Window East").GetComponent<GlassPane>();
            yield return Do(bot.Hold(pane.pane, ToolCatalog.Get(ToolId.Crowbar).glazingSeconds + 0.1f));
            yield return Do(TakeNearest("display watch"));
            yield return Finish("Smash and grab from the street, crowbar, " + DutyName(guard));
        }

        [UnityTest]
        public IEnumerator Front_Door([Values(ToolId.Crowbar, ToolId.LockPick)] ToolId tool, [Values(true, false)] bool guard)
        {
            Duty(guard);
            Loadout(tool);
            esc.CameIn = EscapingPlayer.Way.Front;
            yield return Do(bot.WalkTo(FrontDoorOutside));
            yield return Do(Defeat(Door("Front Door")));
            yield return Do(Open(Door("Front Door")));
            yield return Do(WindowPiece());
            yield return Do(Through("Staff Door", "Showroom"));
            yield return Do(Office());
            yield return Do(SecureWing());
            yield return Finish($"Front door, {ToolCatalog.Get(tool).name.ToLowerInvariant()}, {DutyName(guard)}");
        }

        [UnityTest]
        public IEnumerator Back_Door_With_A_Crowbar([Values(true, false)] bool guard)
        {
            Duty(guard);
            Loadout(ToolId.Crowbar);
            yield return Do(BackDoorIn());
            yield return Do(Office());
            yield return Do(SecureWing());
            yield return Do(Through("Staff Door", "Corridor"));
            yield return Do(WindowPiece());
            yield return Finish("Back door, crowbar (GDD 13.12 worst case), " + DutyName(guard));
        }

        // GDD 13.12's luckiest line: down the stairs and the fuse box found inside the 30 s.
        [UnityTest]
        public IEnumerator Back_Door_With_A_Crowbar_Finds_The_Fuse_Box_Blind([Values(true, false)] bool guard)
        {
            Duty(guard);
            Loadout(ToolId.Crowbar);
            yield return Do(BackDoorIn());
            yield return Do(bot.WalkTo(FuseStand));
            yield return Do(bot.Interact(GameObject.Find("Level/Basement/Props/Fuse Box").GetComponent<Collider>()));
            if (!Over && !esc.Fleeing) Assert.IsFalse(heist.PowerOn, "Control: the power is off");
            yield return Do(SecureWing());
            yield return Do(Office());
            yield return Do(Through("Staff Door", "Corridor"));
            yield return Do(WindowPiece());
            yield return Finish("Back door, crowbar, fuse box blind inside 30 s, " + DutyName(guard));
        }

        // The luckiest reasonable blind line now that the checklist is day only (GDD 13.3): in by the back door, the
        // nearest target first, and the safe code note on the office desk read at night (GDD 13.10 Access).
        [UnityTest]
        public IEnumerator Back_Door_Reads_The_Safe_Code_Note_At_Night([Values(ToolId.LockPick, ToolId.Crowbar)] ToolId tool, [Values(true, false)] bool guard)
        {
            Duty(guard);
            Loadout(tool);
            yield return Do(BackDoorIn());
            yield return Do(Office(readNote: true));
            yield return Do(SecureWing());
            yield return Do(Through("Staff Door", "Corridor"));
            yield return Do(WindowPiece());
            yield return Finish($"Back door, {ToolCatalog.Get(tool).name.ToLowerInvariant()}, safe code note read at night, {DutyName(guard)}");
        }

        // Mutation (M4.12 brief): the secure doors unarmed (Z6 gone). The building's bound (guard off duty) must then go
        // over the cap, or the cap is not what holds the secure wing.
        [UnityTest]
        public IEnumerator Mutation_Unarmed_Z6_Takes_The_Back_Door_Crowbar_Run_Over_The_Cap()
        {
            Duty(false);
            foreach (string contact in new[] { "Stockroom Door Contact", "Strong Room Door Contact" })
                GameObject.Find("Level/Security/Alarm/" + contact).SetActive(false);
            Loadout(ToolId.Crowbar);
            yield return Do(BackDoorIn());
            yield return Do(Office());
            yield return Do(SecureWing());
            yield return Do(Through("Staff Door", "Corridor"));
            yield return Do(WindowPiece());
            yield return esc.Run(esc.GetAway());
            int take = heist.Won ? heist.Loot : 0;
            Debug.Log($"[DryRun] Mutation: Z6 unarmed, back door crowbar, guard off duty: take {take:N0} ({heist.Result})");
            Assert.Greater(take, Cap, $"With Z6 unarmed the back door crowbar run took {take:N0}: the cap does not see the mutation");
        }

        // ---------------------------------------------------------------------------------------------------------
        // Lines

        IEnumerator BackDoorIn()
        {
            esc.CameIn = EscapingPlayer.Way.Back;
            yield return bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            yield return Through("Back Door", "Alley");
            yield return Open(Door("Back Door"));
            yield return bot.WalkTo(new Vector3(4.4f, 0f, 13.2f));
        }

        IEnumerator Office(bool readNote = false)
        {
            if (Due()) yield break;
            yield return Through("Office Door", "Corridor");
            if (Door("Office Door").Lock.IsLocked) yield break;
            if (readNote)
            {
                yield return bot.WalkTo(OfficeStand);
                SafeCodeNote note = Object.FindAnyObjectByType<SafeCodeNote>();
                if (note != null) yield return bot.Interact(note.GetComponent<Collider>());
            }

            yield return TakeAt("cash box", OfficeStand);
        }

        IEnumerator SecureWing()
        {
            if (Due()) yield break;
            yield return Through("Workshop Door", "Corridor");
            if (!Passable("Workshop Door")) yield break;
            yield return Through("Stockroom Door", "Workshop");
            if (!Passable("Stockroom Door")) yield break;
            yield return TakeAt("watch box", StockStand);
            yield return TakeAt("watch box", StockStand);
            if (Due()) { yield return Egress(); yield break; }
            yield return Through("Strong Room Door", "Stockroom");
            if (!Passable("Strong Room Door")) { yield return Egress(); yield break; }
            yield return TakeAt("gold bar case", StrongStand);
            if (Due()) { yield return Egress(); yield break; }
            Safe safe = GameObject.Find("Level/Ground/Props/Safe").GetComponent<Safe>();
            yield return bot.WalkTo(SafeStand);
            if (inventory.KnowsSafeCode) yield return bot.Interact(safe.GetComponent<Collider>());
            else if (Slot(ToolId.Drill) > 0)
            {
                yield return EquipSlot(Slot(ToolId.Drill));
                yield return bot.Hold(safe.GetComponent<Collider>(), 45.2f);
            }

            if (safe.IsOpen)
                foreach (GameObject tray in safe.contents)
                    if (tray != null && tray.activeInHierarchy && !Due()) yield return bot.Interact(tray.GetComponent<Collider>());
            yield return Do(esc.Egress());
        }

        // Out of the secure wing past a maglock that holds a shut door: its green break-glass (GDD 13.4).
        IEnumerator Egress()
        {
            foreach ((string room, string door, string glass) in new[]
                     {
                         ("Strong Room", "Strong Room Door", "Break Glass Strong Room"),
                         ("Stockroom", "Stockroom Door", "Break Glass Stockroom"),
                     })
            {
                if (bot.Room != room || !Door(door).HeldShut) continue;
                Collider release = GameObject.Find("Level/Security/Alarm/" + glass).GetComponent<Collider>();
                Vector3 stand = release.bounds.center + new Vector3(-0.35f, 0f, 0.45f);
                stand.y = 0f;
                yield return bot.WalkTo(stand);
                yield return bot.Interact(release);
                yield return Open(Door(door));
            }
        }

        IEnumerator WindowPiece()
        {
            if (Due()) yield break;
            Door showcase = GameObject.Find("Level/Ground/Props/Window East/Showcase East").GetComponent<Door>();
            yield return bot.WalkTo(ShowcaseStand);
            if (showcase.Lock.IsLocked) yield return Defeat(showcase);
            if (showcase.Lock.IsLocked) yield break;
            if (!showcase.IsOpen) yield return bot.Interact(showcase.leaf);
            yield return bot.Wait(0.5f);
            yield return TakeNearest("display watch");
        }

        // ---------------------------------------------------------------------------------------------------------
        // Steps

        bool Over => esc.Over;

        // Every step goes through the escaping player: it breaks off on a threat he perceives.
        IEnumerator Do(IEnumerator step) => esc.Do(step);

        // GDD 13.12 leave rule: police stage 1 nearer than the walk to the van plus 10 s, counted from an alarm the player
        // hears (the siren). A silent alarm he cannot know about.
        bool Due()
        {
            if (leave || Over || esc.Fleeing) return true;
            PoliceResponse police = heist.Police;
            if (police == null || !police.Alarmed || !esc.HearsAlarm) return false;
            float left = EscalationRules.StageSeconds(1, Session.Heat) - police.SinceAlarm;
            leave = left < WalkToVanSeconds() + 10f;
            return leave;
        }

        float WalkToVanSeconds()
        {
            var path = new NavMeshPath();
            if (!NavMesh.SamplePosition(bot.Player.transform.position, out NavMeshHit here, 1f, NavMesh.AllAreas)) return 30f;
            NavMesh.CalculatePath(here.position, VanStand, NavMesh.AllAreas, path);
            float length = 0f;
            for (int i = 1; i < path.corners.Length; i++) length += Vector3.Distance(path.corners[i - 1], path.corners[i]);
            return length / (bot.Player.walkSpeed * inventory.SpeedMultiplier);
        }

        // Out the way he came and drive off; then the take is recorded and held to the cap.
        bool onDuty = true;

        IEnumerator Finish(string run)
        {
            yield return esc.Run(esc.GetAway());

            int carried = heist.Loot;
            int take = heist.Won ? heist.Loot : 0;
            string alarm = firstAlarm ?? "none";
            Debug.Log(string.Format(CultureInfo.InvariantCulture,
                "[DryRun] Blind run | {0} | alarm: {1} | fled: {6} | outcome {2} | carried {3:N0} | take {4:N0} | share {5:0.0}%",
                run, alarm, heist.Result, carried, take, 100f * take / LevelValue,
                esc.Fleeing ? $"{esc.FledFrom} at {esc.FledAt - nightStart:0} s" : "no"));
            Assert.AreEqual(HeistState.Phase.Ended, heist.Current, $"{run}: the night did not end ({bot.Room})");
            // The gate is the building fully live (integrator decision, M4 qa wave). Guard off duty is the upper bound:
            // reported, not asserted.
            if (onDuty) Assert.Less(take, Cap, $"{run} drove off with {take:N0}, over the blind cap of {Cap:N0} (GDD 13.12)");
        }

        void Loadout(params ToolId[] tools) => Assert.IsTrue(inventory.SetLoadout(tools), "Loadout " + string.Join(", ", tools));

        int Slot(ToolId id)
        {
            for (int i = 0; i < inventory.Loadout.Count; i++) if (inventory.Loadout[i].id == id) return i + 1;
            return 0;
        }

        IEnumerator EquipSlot(int slot)
        {
            if (inventory.Equipped == inventory.Loadout[slot - 1]) yield break;
            bot.Input.frame.equip = slot;
            yield return null;
            yield return null;
        }

        static Door Door(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        bool Passable(string name)
        {
            Door door = Door(name);
            return !door.HeldShut && !door.Lock.IsLocked;
        }

        // Walks up to a door from a room and, if it is locked and not held, works it with the fastest tool carried.
        IEnumerator Through(string doorName, string fromRoom)
        {
            if (Due()) yield break;
            Door door = Door(doorName);
            Vector3 stand = Vector3.zero;
            foreach (float side in new[] { 1f, -1f })
            {
                Vector3 candidate = door.DoorwayCenter + door.transform.forward * side * 0.9f;
                candidate.y = door.transform.position.y;
                RoomVolume room = RoomVolume.At(candidate + Vector3.up * 0.5f);
                if (room != null && room.roomName == fromRoom) stand = candidate;
            }

            Assert.AreNotEqual(Vector3.zero, stand, $"{doorName} has no side in {fromRoom}");
            yield return bot.WalkTo(stand);
            if (door.HeldShut || door.Lock == null || !door.Lock.IsLocked) yield break;
            if (door.Lock.OpensWithCard(inventory.KeyLevel)) yield break;
            yield return Defeat(door);
        }

        IEnumerator Defeat(Door door)
        {
            int best = 0;
            float seconds = float.MaxValue;
            for (int i = 0; i < inventory.Loadout.Count; i++)
            {
                float s = door.Lock.SecondsWith(inventory.Loadout[i]);
                if (s > 0f && s < seconds) { seconds = s; best = i + 1; }
            }

            if (best == 0 || door.HeldShut) yield break;
            yield return EquipSlot(best);
            // Batch 06: the front door's leaf is mostly glass, and a crowbar aimed at the glass smashes it (GlassPane) instead
            // of forcing the lock. A player forcing a door puts the tool to its lock edge: the lock stile where there is one.
            Collider grip = System.Array.Find(door.leafParts, c => c != null && c.name == "Stile Lock") ?? door.leaf;
            yield return bot.Hold(grip, seconds + 0.1f);
        }

        IEnumerator Open(Door door)
        {
            if (door.IsOpen || door.HeldShut) yield break;
            yield return bot.Interact(door.leaf);
            yield return bot.Wait(0.3f);
        }

        IEnumerator TakeAt(string label, Vector3 stand)
        {
            if (Due()) yield break;
            yield return bot.WalkTo(stand);
            yield return TakeNearest(label);
        }

        IEnumerator TakeNearest(string label)
        {
            Loot item = Object.FindObjectsByType<Loot>(FindObjectsInactive.Exclude).Where(l => l.label == label)
                .OrderBy(l => Vector3.Distance(l.transform.position, bot.Player.EyePosition)).FirstOrDefault();
            if (item == null) yield break;
            Collider body = item.GetComponent<Collider>();
            bot.LookAt(body.bounds.center);
            yield return null;
            if (Physics.Linecast(bot.Player.EyePosition, body.bounds.center, out RaycastHit hit, Sight.Mask, QueryTriggerInteraction.Collide))
            {
                Door door = hit.collider.GetComponentInParent<Door>();
                if (door != null && door.IsOpen && door.leaf != null && !door.name.StartsWith("Showcase"))
                {
                    yield return bot.Interact(door.leaf);
                    yield return bot.Wait(0.6f);
                }
            }

            bot.LookAt(body.bounds.center);
            yield return null;
            if (interactor.Current is Loot) yield return bot.Interact(body);
        }
    }
}
