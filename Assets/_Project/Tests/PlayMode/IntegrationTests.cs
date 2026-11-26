using System;
using System.Collections;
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
    // M4 qa wave: the seams between the five packages, played in the level as built with the real panel, sensors,
    // maglocks, guard, posts and car stands. The panel is left set unless a test says otherwise.
    public class IntegrationTests
    {
        static readonly Vector3 StaffRoom = new Vector3(2.4f, 0.02f, 13.3f);

        Bot bot;
        HeistState heist;
        Guard guard;
        AlarmPanel panel;

        IEnumerator LoadNight(int heat = 0)
        {
            Session.Begin(LevelPhase.Night);
            Session.Heat = heat;
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            Bind();
            yield return null;
        }

        void Bind()
        {
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            heist = HeistState.Instance;
            guard = GameObject.Find("Level/Security/Guard").GetComponent<Guard>();
            panel = AlarmPanel.Instance;
        }

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return null;
        }

        [TearDown]
        public void TearDown() => Time.captureFramerate = 0;

        static Sensor SensorNamed(string name) => GameObject.Find("Level/Security/Alarm/" + name).GetComponent<Sensor>();
        static Door DoorNamed(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        IEnumerator Until(Func<bool> condition, float seconds, string what)
        {
            float elapsed = 0f;
            while (!condition() && elapsed < seconds)
            {
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.IsTrue(condition(), $"{what} within {seconds:0.#} s. Guard {guard.Current} at {guard.transform.position}, " +
                $"phase {heist.Current}, alarm {heist.Kind} '{heist.AlarmReason}', outcome '{heist.Outcome}'");
        }

        // GDD 13.2: a loud alarm after a silent one adds the siren and lockdown, and the guard responds to its source.
        [UnityTest]
        public IEnumerator Loud_Alarm_After_A_Silent_One_Reaches_The_Panel_And_The_Guard_With_Its_Source()
        {
            yield return LoadNight();
            Assert.IsTrue(panel.IsSet, "Control: the panel is set at night");
            bot.Player.Teleport(StaffRoom, 0f);
            yield return bot.Wait(0.2f);

            var raised = new System.Collections.Generic.List<(AlarmKind kind, Vector3? source)>();
            heist.AlarmRaised += (kind, reason) => raised.Add((kind, heist.AlarmSource));

            Sensor seismic = SensorNamed("Safe Seismic Detector");
            panel.Report(seismic, seismic.zone + " tripped");
            yield return null;
            Assert.AreEqual(AlarmKind.Silent, heist.Kind, "Z7 is silent");
            Assert.IsFalse(heist.LockdownEngaged, "No lockdown on a silent alarm");
            Assert.IsFalse(panel.Sounding, "No siren on a silent alarm");
            Assert.IsFalse(guard.KnowsAlarm, "The silent alarm does not reach the guard");
            Guard.State before = guard.Current;
            Assert.AreNotEqual(Guard.State.Respond, before);

            Door front = DoorNamed("Front Door");
            Sensor contact = SensorNamed("Front Door Contact");
            front.Open(front.DoorwayCenter + Vector3.forward);
            yield return bot.Wait(0.2f);

            Assert.AreEqual(2, raised.Count, "Both alarms are announced: the silent one and the loud one after it");
            Assert.AreEqual(AlarmKind.Loud, raised[1].kind);
            Assert.IsTrue(raised[1].source.HasValue, "The loud alarm carries its source");
            Assert.Less(Vector3.Distance(raised[1].source.Value, contact.transform.position), 0.01f, "The source is the Z1 contact");
            Assert.AreEqual(AlarmKind.Loud, heist.Kind);
            Assert.IsTrue(heist.LockdownEngaged, "The loud alarm after the silent one commands lockdown");
            Assert.IsTrue(panel.Sounding, "The siren sounds");
            Assert.IsTrue(DoorNamed("Stockroom Door").HeldShut, "The maglocks hold the shut stockroom door");
            Assert.AreEqual(Guard.State.Respond, guard.Current, "The guard responds to the loud alarm");
            Assert.IsTrue(guard.KnowsAlarm);
            NavMeshAgent agent = guard.GetComponent<NavMeshAgent>();
            Assert.Less(GuardWorld.Flat(agent.destination, contact.transform.position), 3f, "He runs to the front door contact");
            Assert.Less(heist.Police.SinceAlarm, 1f, "The police clock runs from the first alarm, not the second");
        }

        // GDD 13.6 and 13.13 #14: a guard who made the player out partly (meter at least 0.4) and lost him for 2 s
        // searches without an alarm, and that search gives up to Patrol: he looks around and lets it go.
        [UnityTest]
        public IEnumerator Partial_Sighting_Lost_Starts_A_Search_Without_An_Alarm_That_Gives_Up_To_Patrol()
        {
            yield return LoadNight();
            foreach (SecurityCamera camera in UnityEngine.Object.FindObjectsByType<SecurityCamera>()) camera.gameObject.SetActive(false);
            NavMeshAgent agent = guard.GetComponent<NavMeshAgent>();
            Vector3 stand = new Vector3(5f, 0f, 2f);
            bot.Player.Teleport(new Vector3(5f, 0.02f, 6.2f), 180f);
            yield return null;
            for (float t = 0f; guard.Meter < 0.4f && t < 3f; t += Time.deltaTime)
            {
                agent.Warp(stand);
                guard.transform.rotation = Quaternion.identity;
                yield return null;
            }

            Assert.GreaterOrEqual(guard.Meter, 0.4f, "Control: the guard half makes him out");
            Assert.Less(guard.Meter, 1f, "Control: not a full sighting");
            bot.Player.Teleport(StaffRoom, 0f);
            yield return Until(() => guard.Current == Guard.State.Search, 6f, "A partial sighting lost for 2 s must start a search");
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current, "No alarm: he thinks he saw something");
            Assert.IsFalse(heist.Kind.HasValue);
            Assert.IsFalse(guard.KnowsAlarm);
            Assert.AreEqual(AlertLevel.Search, heist.Alert, "The ladder shows the search");

            yield return Until(() => guard.Current == Guard.State.Patrol, guard.GiveUpSeconds + 10f, "The search must give up to Patrol");
            Assert.AreEqual(HeistState.Phase.Stealth, heist.Current);
            Assert.AreEqual(AlertLevel.Unaware, heist.Alert, "Below the alarm the ladder falls back with the guard");
        }

        // GDD 13.3 Z6: a picked lock is not a credential. A keyholder opening the door later still opens a door whose lock
        // was last opened by a tool, so the contact reports it; a lock last opened by a card does not.
        [UnityTest]
        public IEnumerator Guard_Opening_A_Secure_Door_The_Player_Picked_Trips_Z6([Values(LockOpener.Tool, LockOpener.Card)] LockOpener lastOpenedBy)
        {
            yield return LoadNight();
            bot.Player.Teleport(StaffRoom, 0f);
            yield return bot.Wait(0.2f);

            Door stockroom = DoorNamed("Stockroom Door");
            Sensor z6 = SensorNamed("Stockroom Door Contact");
            stockroom.Lock.Unlock(false, lastOpenedBy);
            Assert.IsFalse(stockroom.IsOpen, "Control: the door is shut");
            Assert.IsTrue(panel.Live(z6), "Control: Z6 is live");

            NavMeshAgent agent = guard.GetComponent<NavMeshAgent>();
            agent.Warp(new Vector3(8.35f, 0f, 8.2f));
            guard.SearchFrom(new Vector3(8.35f, 0f, 10.5f));
            yield return Until(() => stockroom.IsOpen, 10f, "The guard did not open the stockroom door");
            yield return bot.Wait(0.3f);

            if (lastOpenedBy == LockOpener.Tool)
            {
                Assert.IsTrue(panel.Tripped(z6), "A keyholder opening a door last opened by a tool trips Z6");
                Assert.AreEqual(AlarmKind.Loud, heist.Kind);
                Assert.IsTrue(heist.AlarmReason.StartsWith(z6.zone), heist.AlarmReason);
            }
            else
            {
                Assert.IsFalse(panel.Tripped(z6), "A door last opened by a card is a valid opening");
                Assert.AreNotEqual(AlarmKind.Loud, heist.Kind, "No loud alarm from Z6");
            }
        }

        // GDD 13.8: from heat 1 the closing check covers every opening. The panel's omission rule reads Session.Unlatched
        // and the lid itself, nothing else: a hatch unlatched by day is omitted at heat 0 and armed at heat 1.
        [UnityTest]
        public IEnumerator Heat_One_Closing_Check_Leaves_The_Hatch_Zone_Armed([Values(0, 1)] int heat)
        {
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            yield return null;
            bot.Player.Teleport(new Vector3(0.9f, 0.02f, 13.05f), 270f);
            yield return bot.Wait(0.1f);
            yield return bot.Use(GameObject.Find("Level/Traversals/Roof Hatch/Hatch Ladder").GetComponent<Collider>());
            Assert.IsFalse(GameObject.Find("Level/Traversals/Roof Hatch").GetComponent<Lock>().IsLocked, "Control: unlatched by day");

            Session.Heat = heat;
            Session.Load(LevelPhase.Planning);
            yield return null;
            yield return null;
            Session.Load(LevelPhase.Night);
            yield return null;
            yield return null;
            Bind();
            yield return null;

            Sensor z3 = SensorNamed("Roof Hatch Contact");
            Lock hatch = GameObject.Find("Level/Traversals/Roof Hatch").GetComponent<Lock>();
            Assert.IsTrue(panel.IsSet);
            if (heat == 0)
            {
                Assert.AreEqual(1, Session.Unlatched.Count, "Heat 0: the hatch is not checked at closing");
                Assert.IsTrue(z3.Omitted, "Left ajar: Z3 omitted for the night");
                Assert.IsFalse(hatch.IsLocked);
            }
            else
            {
                Assert.AreEqual(0, Session.Unlatched.Count, "Heat 1: the closing check clears every unlatched opening");
                Assert.IsFalse(z3.Omitted, "Heat 1: Z3 is armed");
                Assert.IsTrue(panel.Live(z3));
                Assert.IsTrue(hatch.IsLocked, "Heat 1: the hatch is latched again");
            }
        }

        // GDD 13.5 stage 3 and 13.7: the keyholder unsets the panel with the code (the siren stops: a real disarm, not the
        // tests' ForceDisarm), the team sweeps and checks every spot, and finds the player in the desk's hide pose.
        [UnityTest]
        public IEnumerator Keyholder_Unsets_The_Panel_And_The_Entry_Team_Finds_The_Player_Under_The_Desk()
        {
            yield return LoadNight();
            guard.gameObject.SetActive(false);
            HidingSpot desk = HidingSpot.All.Single(s => s.name == "Office Desk Knee-hole");
            bot.Player.Teleport(desk.opening + new Vector3(0.3f, 0.02f, 0f), 270f);
            bot.Input.frame.crouch = true;
            yield return bot.Wait(0.4f);
            yield return bot.Interact(desk.GetComponent<Collider>());
            yield return Until(() => bot.Player.HiddenIn == desk && !bot.Player.IsTraversing, 4f, "He did not crawl under the desk");

            DoorNamed("Front Door").Open(new Vector3(5f, 0f, 1f));
            yield return Until(() => panel.Sounding, 1f, "Control: the front door contact sounds the siren");
            PoliceResponse police = heist.Police;
            yield return Until(() => police.KeyholderDone, 300f, "The keyholder did not unset the panel");
            Assert.IsFalse(panel.IsSet, "The keyholder's code unset the panel");
            Assert.IsFalse(panel.Sounding, "The code silences the siren");

            yield return Until(() => heist.Current == HeistState.Phase.Ended, 240f, "The entry team never found him");
            Assert.AreEqual(RunOutcome.Arrested, heist.Result);
            Assert.IsTrue(heist.Outcome.Contains("police"), heist.Outcome);
            Assert.IsTrue(police.Officers.Any(o => o != null && o.Checking == desk), "Arrested by the officer checking the desk");
        }

        // GDD 13.5: an officer arrests at 1.3 m with a clear line. Seeing the player through the west shop window from
        // the pavement, an arm's length away, is not reaching him.
        [UnityTest]
        public IEnumerator Officer_Cannot_Arrest_Through_A_Shop_Window()
        {
            yield return LoadNight();
            guard.gameObject.SetActive(false);
            Vector3 inside = new Vector3(3.8f, 0.02f, 0.45f);
            bot.Player.Teleport(inside, 180f);
            yield return bot.Wait(0.2f);
            heist.RaiseAlarm(AlarmKind.Loud, "test", null);
            PoliceResponse police = heist.Police;
            yield return Until(() => police.Officers.Count > 0, 70f, "Stage 1 did not arrive");

            PoliceOfficer officer = police.Officers.First(o => o.post.name == "Front");
            NavMeshAgent agent = officer.GetComponent<NavMeshAgent>();
            Assert.IsTrue(NavMesh.SamplePosition(new Vector3(3.6f, 0f, -0.45f), out NavMeshHit pavement, 0.5f, NavMesh.AllAreas), "Control: pavement by the glass");
            Quaternion facing = Quaternion.Euler(0f, AgentWalker.YawTo(pavement.position, inside), 0f);
            bool seen = false, close = false;
            for (float t = 0f; t < 4f; t += Time.deltaTime)
            {
                agent.Warp(pavement.position);
                officer.transform.rotation = facing;
                yield return null;
                seen |= officer.SeesPlayer;
                close |= officer.SeesPlayer && Vector3.Distance(officer.transform.position, bot.Player.transform.position) <= EscalationRules.OfficerCatch;
                Assert.AreNotEqual(HeistState.Phase.Ended, heist.Current, "Arrested through the shop window");
            }

            Assert.IsTrue(seen, "Control: the officer sees him through the glass");
            Assert.IsTrue(close, "Control: within arrest distance while seeing him");
            Assert.IsFalse(Sight.ClearLine(officer.eye.position, bot.Player), "Control: the pane is in the way");
        }

        // GDD 13.5: the stage-1 alley officer posts opposite the back door, which is the alley getaway bay. With the van
        // planned there he stands clear of it and keeps the same watch: the back door and the roof ladder foot in view,
        // the light-well grate still the stage-1 gap.
        [UnityTest]
        public IEnumerator Alley_Officer_Stands_Clear_Of_A_Van_On_The_Alley_Bay_And_Keeps_His_Watch()
        {
            yield return LoadNight();
            Transform levelRoot = GameObject.Find("Level").transform;
            GetawaySpot bay = UnityEngine.Object.FindObjectsByType<GetawaySpot>(FindObjectsInactive.Include).Single(s => s.cost == 1500);
            Getaway van = UnityEngine.Object.FindAnyObjectByType<Getaway>();
            Collider body = van.GetComponent<Collider>();
            float lift = van.transform.position.y - body.bounds.min.y;
            van.transform.SetPositionAndRotation(bay.vanPosition + Vector3.up * lift, Quaternion.Euler(0f, bay.vanYaw, 0f));
            Physics.SyncTransforms();

            PolicePost post = PoliceResponse.PostsFor(1).Single(p => p.name == "Alley Back Door");
            Bounds footprint = body.bounds;
            Assert.IsTrue(footprint.Contains(new Vector3(post.position.x, footprint.center.y, post.position.z)), "Control: the post stands on the bay");

            Vector3 stand = PoliceOfficer.StandFor(post);
            Assert.IsFalse(footprint.Contains(new Vector3(stand.x, footprint.center.y, stand.z)), $"He stands in the van at {stand}");
            Assert.IsTrue(NavMesh.SamplePosition(stand, out NavMeshHit onMesh, 0.1f, NavMesh.AllAreas), "The stand is on the NavMesh");

            var probe = new GameObject("Displaced Post").AddComponent<PolicePost>();
            probe.stage = 1;
            probe.role = PolicePost.Role.Perimeter;
            probe.position = stand;
            probe.yaw = post.yaw;
            probe.sweep = post.sweep;
            foreach (EscapeAudit.Exit exit in EscapeAudit.Exits(levelRoot))
            {
                bool covered = EscapeAudit.Covers(probe, exit.point);
                if (exit.gate == "Back Door" || exit.gate == "Roof Hatch") Assert.IsTrue(covered, exit.gate + " unwatched from the stand by the van");
                if (exit.gate == "Basement Window") Assert.IsFalse(covered, "The stage-1 gap at the light-well grate must stay open");
            }

            UnityEngine.Object.Destroy(probe.gameObject);

            // Played: the officer walks to that stand.
            bot.Player.Teleport(StaffRoom, 0f);
            heist.RaiseAlarm(AlarmKind.Loud, "test", null);
            PoliceOfficer officer = null;
            yield return Until(() => (officer = heist.Police.Officers.FirstOrDefault(o => o != null && o.post == post)) != null &&
                officer.Current == PoliceOfficer.State.Watch, 130f, "The alley officer did not reach his stand");
            Assert.Less(GuardWorld.Flat(officer.transform.position, stand), 0.3f, "He stands where the rule puts him");
        }
    }
}
