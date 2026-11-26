using System;
using System.Collections;
using System.Collections.Generic;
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
    // M3.03 in the loaded Jeweller by day: its real doors, lock table and baked NavMesh. The level places no people and
    // no zones yet, so each test makes its own civilians, sets RoomVolume.access and adds the Recon itself. The night
    // guard and the cameras are switched off: they are not under test and would raise the night alarm.
    public class CivilianTests
    {
        static readonly Vector3 ShowroomByStaffDoor = new Vector3(4.4f, 0f, 5.0f);
        static readonly Vector3 ShowroomWest = new Vector3(2.5f, 0f, 1.5f);
        static readonly Vector3 ShowroomEast = new Vector3(7.5f, 0f, 1.5f);
        static readonly Vector3 ShowroomByConsultation = new Vector3(2.2f, 0f, 4.8f);   // more than 1.6 m from the doorway
        static readonly Vector3 Consultation = new Vector3(2.9f, 0f, 8.0f);
        static readonly Vector3 CorridorSouth = new Vector3(4.4f, 0f, 8.8f);
        static readonly Vector3 CorridorNorth = new Vector3(4.4f, 0f, 12.6f);
        static readonly Vector3 StaffRoom = new Vector3(2.4f, 0f, 13.3f);
        static readonly Vector3 StockroomEast = new Vector3(9.4f, 0f, 11.0f);
        static readonly Vector3 StockroomWest = new Vector3(8.0f, 0f, 10.2f);

        Bot bot;
        Recon recon;
        readonly List<Recon.State> changes = new List<Recon.State>();

        [UnitySetUp]
        public IEnumerator SetUp()
        {
            Time.captureFramerate = 50;
            yield return LoadDay();
        }

        // Leave an empty scene behind, the way AwarenessTests does, for suites that build their own floor.
        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            Scene level = SceneManager.GetActiveScene();
            SceneManager.SetActiveScene(SceneManager.CreateScene("Civilian Empty"));
            yield return SceneManager.UnloadSceneAsync(level);
        }

        IEnumerator LoadDay()
        {
            Session.Begin(LevelPhase.Day);
            SceneManager.LoadScene("Jeweller");
            yield return null;
            yield return null;
            GameObject security = GameObject.Find("Level/Security");
            if (security != null)
                foreach (Transform child in security.transform) child.gameObject.SetActive(false);

            Zone("Showroom", ZoneAccess.Public);
            Zone("Consultation", ZoneAccess.Public);
            Zone("Corridor", ZoneAccess.Staff);
            Zone("Staff Room", ZoneAccess.Staff);
            Zone("Workshop", ZoneAccess.Staff);
            Zone("Stockroom", ZoneAccess.Secure);
            Zone("Strong Room", ZoneAccess.Secure);

            bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            recon = null;
            changes.Clear();
            yield return Place(ShowroomWest, 0f);
        }

        // ---- Routines and doors ------------------------------------------------------------------------------------

        [UnityTest]
        public IEnumerator Routine_Is_Walked_In_Order_With_Its_Dwell_Times_And_Repeats()
        {
            Civilian.Stop[] stops = { At(ShowroomWest, 90f, 2f), At(ShowroomEast, 270f, 1f), At(ShowroomByStaffDoor, 0f, 1.5f) };
            Civilian customer = Make("Customer", Civilian.Role.Customer, ShowroomEast + Vector3.left * 1.5f, stops);

            var arrivals = new List<(int stop, float time)>();
            var departures = new List<(int stop, float time, float yaw)>();
            customer.ReachedStop += i => arrivals.Add((i, Now));
            float elapsed = 0f, fastest = 0f;
            bool wasDwelling = false;
            int dwellingStop = -1;
            NavMeshAgent agent = customer.GetComponent<NavMeshAgent>();
            while (arrivals.Count < 5 && elapsed < 60f)
            {
                if (wasDwelling && !customer.Dwelling) departures.Add((dwellingStop, Now, customer.transform.eulerAngles.y));
                if (customer.Dwelling && !wasDwelling)
                    Assert.Less(Flat(customer.transform.position, stops[customer.StopIndex].position), 0.3f,
                        $"Dwelling at stop {customer.StopIndex} but standing at {customer.transform.position}");
                wasDwelling = customer.Dwelling;
                dwellingStop = customer.StopIndex;
                fastest = Mathf.Max(fastest, agent.velocity.magnitude);
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.AreEqual(new[] { 0, 1, 2, 0, 1 }, arrivals.ConvertAll(a => a.stop).ToArray(), "Stops out of order");
            Assert.AreEqual(1, customer.Laps, "One full round, then the routine starts again");
            Assert.AreEqual(0, customer.Skipped);
            Assert.GreaterOrEqual(departures.Count, 4);
            for (int i = 0; i < 4; i++)
            {
                (int stop, float time, float yaw) d = departures[i];
                Assert.AreEqual(arrivals[i].stop, d.stop);
                Assert.AreEqual(stops[d.stop].seconds, d.time - arrivals[i].time, 0.05f, $"Dwell at stop {d.stop}");
                Assert.Less(Mathf.Abs(Mathf.DeltaAngle(d.yaw, stops[d.stop].facing)), 2f, $"Facing at stop {d.stop} when leaving");
            }

            Assert.LessOrEqual(fastest, customer.strollSpeed + 0.05f, "A customer strolls");
            Assert.Greater(fastest, customer.strollSpeed - 0.1f, "The customer never got up to walking pace");
        }

        [UnityTest]
        public IEnumerator Civilian_Opens_A_Door_On_His_Way_And_Closes_It_Behind_Him()
        {
            Door door = DoorNamed("Consultation Door");
            Assert.IsFalse(door.IsOpen);
            Assert.IsFalse(door.IsLocked, "The consultation room is public: its door has no lock");

            Civilian customer = Make("Customer", Civilian.Role.Customer, ShowroomByConsultation,
                At(ShowroomByConsultation, 0f, 0.5f), At(Consultation, 90f, 2f));

            int opened = 0;
            bool wasOpen = false, reachedInside = false;
            float elapsed = 0f;
            while (elapsed < 40f && (customer.Laps < 1 || customer.StopIndex != 0 || !customer.Dwelling || door.IsOpen || door.IsMoving))
            {
                if (door.IsOpen && !wasOpen) opened++;
                wasOpen = door.IsOpen;
                if (customer.StopIndex == 1 && customer.Dwelling)
                {
                    reachedInside = true;
                    Assert.AreEqual("Consultation", RoomAt(customer.transform.position));
                    Assert.IsFalse(door.IsOpen, "Door left open behind him while he stands in the consultation room");
                }

                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.IsTrue(reachedInside, $"Never reached the consultation room, at {customer.transform.position}");
            Assert.AreEqual(2, opened, "He opens the door on the way in and again on the way out");
            Assert.IsFalse(door.IsOpen, "Closed again behind him on the way back");
            Assert.AreEqual("Showroom", RoomAt(customer.transform.position));
        }

        [UnityTest]
        public IEnumerator Staff_Pass_A_Card_Door_And_Close_It_Locked_Behind_Them()
        {
            Door door = DoorNamed("Staff Door");
            Assert.IsTrue(door.IsLocked, "Staff Door must be a locked card door by day");
            Assert.Greater(door.Lock.keyLevel, 0);

            Civilian staff = Make("Staff", Civilian.Role.Staff, ShowroomByStaffDoor,
                At(ShowroomByStaffDoor, 0f, 0.5f), At(CorridorNorth, 180f, 60f));

            bool sawOpen = false;
            yield return Until(() =>
            {
                sawOpen |= door.IsOpen;
                return staff.StopIndex == 1 && staff.Dwelling;
            }, 20f, () => $"Staff never reached the corridor, at {staff.transform.position}");

            Assert.AreEqual("Corridor", RoomAt(staff.transform.position));
            Assert.IsTrue(sawOpen);
            yield return Until(() => !door.IsOpen && !door.IsMoving, 3f, () => "Staff Door not closed behind him");
            Assert.IsTrue(door.IsLocked, "A card door that closes is locked again");
            Assert.AreEqual(0, staff.Skipped);
        }

        [UnityTest]
        public IEnumerator Customer_Never_Goes_Through_A_Locked_Door()
        {
            Door door = DoorNamed("Staff Door");
            Assert.IsTrue(door.IsLocked);

            Civilian customer = Make("Customer", Civilian.Role.Customer, ShowroomByStaffDoor,
                At(ShowroomByStaffDoor, 0f, 0.5f), At(CorridorNorth, 180f, 2f), At(ShowroomEast, 270f, 2f));

            float elapsed = 0f;
            int reachedEast = 0;
            customer.ReachedStop += i => { if (i == 2) reachedEast++; };
            while (elapsed < 25f)
            {
                Assert.IsFalse(door.IsOpen, "The customer opened the Staff Door");
                Assert.AreNotEqual("Corridor", RoomAt(customer.transform.position), "The customer got into the corridor");
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.GreaterOrEqual(customer.Skipped, 2, "The corridor stop is given up every round");
            Assert.GreaterOrEqual(reachedEast, 2, "He goes on to the next stop he can reach");
            Assert.IsTrue(door.IsLocked);
        }

        // The tailgate: a door the player cannot open stands open behind a member of staff for as long as he walks
        // through it, and he follows.
        [UnityTest]
        public IEnumerator Player_Tailgates_Staff_Through_A_Card_Door_He_Cannot_Open()
        {
            Door door = DoorNamed("Staff Door");
            Assert.IsTrue(door.IsLocked);
            Assert.IsFalse(door.Lock.OpensWithCard(Inventory.Of(bot.Player).KeyLevel), "The player must not carry a card here");

            Civilian staff = Make("Staff", Civilian.Role.Staff, ShowroomByStaffDoor + Vector3.forward * 0.2f,
                At(ShowroomByStaffDoor + Vector3.forward * 0.2f, 0f, 1f), At(CorridorNorth, 180f, 60f));
            yield return Place(new Vector3(3.6f, 0f, 4.4f), 0f);

            yield return Until(() => door.IsOpen, 10f, () => "Staff never opened the Staff Door");
            float openedAt = Now;
            // The staff door opens into the showroom (batch 02 refit): she pulls it from a step back and lets it swing
            // round before she walks. A tailgater follows her through, so the bot sets off once she is in the doorway.
            yield return Until(() => Mathf.Abs(door.transform.InverseTransformPoint(staff.transform.position).z) < 0.4f, 6f,
                () => "Staff never walked through the open Staff Door");
            yield return bot.WalkTo(CorridorSouth, 10f);
            Assert.AreEqual("Corridor", bot.Room, "The bot did not get through behind the staff member");

            yield return Until(() => !door.IsOpen && !door.IsMoving, 5f, () => "Staff Door stayed open after the tailgate");
            Debug.Log($"[DryRun] Tailgate window: the Staff Door stood open {Now - openedAt:0.00} s behind the staff member");
            Assert.IsTrue(door.IsLocked, "The tailgate must not leave the door unlocked");
        }

        [UnityTest]
        public IEnumerator Too_Late_Behind_Staff_The_Card_Door_Stays_Shut()
        {
            Door door = DoorNamed("Staff Door");
            Civilian staff = Make("Staff", Civilian.Role.Staff, ShowroomByStaffDoor,
                At(ShowroomByStaffDoor, 0f, 0.5f), At(CorridorNorth, 180f, 60f));

            float openedAt = -1f, closedAt = -1f;
            yield return Until(() =>
            {
                if (door.IsOpen && openedAt < 0f) openedAt = Now;
                if (openedAt >= 0f && !door.IsOpen && !door.IsMoving) closedAt = Now;
                return closedAt >= 0f;
            }, 15f, () => "Staff never opened and closed the Staff Door");
            Debug.Log($"[DryRun] Tailgate window with nobody following: {closedAt - openedAt:0.00} s open plus the 0.35 s swing shut");
            Assert.Less(closedAt - openedAt, 4f, "A card door must not stand open for long behind staff");

            yield return bot.WalkTo(ShowroomByStaffDoor + Vector3.forward * 0.6f);
            yield return bot.Interact(door.leaf);
            yield return bot.Wait(1f);
            Assert.IsFalse(door.IsOpen, "The player opened a card door without a card");
            Assert.IsTrue(door.IsLocked);
            Assert.AreEqual("Showroom", bot.Room);
        }

        // ---- Perception and the recon ruleset ------------------------------------------------------------------

        [UnityTest]
        public IEnumerator Staff_Zone_Warns_Back_In_Public_Visits_And_Seen_Again_Ejects()
        {
            AddRecon();
            DoorNamed("Staff Door").Lock.Unlock(false);   // propped for this test, so the player can walk in and out
            Civilian staff = Make("Staff Anna", Civilian.Role.Staff, CorridorNorth, At(CorridorNorth, 180f, 600f));
            yield return Place(ShowroomByStaffDoor, 0f);
            Assert.Contains(staff, HeistState.Instance.Watchers, "Staff feed the HUD's awareness meter");

            yield return bot.WalkTo(CorridorSouth);
            yield return Until(() => recon.Current == Recon.State.Warned, 4f, () => $"No warning; meter {staff.Meter:0.00}");
            Assert.AreEqual("Staff Anna", recon.LastWitness);
            Assert.AreEqual(1f, HeistState.Instance.Awareness, 1e-4f);
            Assert.AreEqual(0, Session.Heat);

            yield return bot.WalkTo(ShowroomByStaffDoor);
            Assert.AreEqual(Recon.State.Visiting, recon.Current, "Back among the customers in time");
            yield return bot.Wait(2.5f);
            Assert.AreEqual(Recon.State.Visiting, recon.Current);
            Assert.AreEqual(0f, staff.Meter, "In public nothing builds, and the meter has drained");

            yield return bot.WalkTo(CorridorSouth);
            yield return Until(() => recon.Current == Recon.State.Ejected, 4f, () => $"Not thrown out; meter {staff.Meter:0.00}");
            Assert.AreEqual(new[] { Recon.State.Warned, Recon.State.Visiting, Recon.State.Ejected }, changes.ToArray());
            Assert.AreEqual(1, Session.Heat);
        }

        [UnityTest]
        public IEnumerator Warned_Staff_Stops_And_Faces_The_Player_While_He_Is_In_View()
        {
            AddRecon();
            Vector3 next = OnMesh(new Vector3(4.4f, 0f, 9.8f));
            Civilian staff = Make("Staff Anna", Civilian.Role.Staff, CorridorNorth,
                At(CorridorNorth, 180f, 0.2f), At(next, 90f, 3f));
            yield return bot.Wait(0.5f);
            Assert.IsFalse(staff.Dwelling, "He must be on his way when he sees the player");
            yield return Place(new Vector3(4.0f, 0f, 8.0f), 0f);

            yield return Until(() => recon.Current == Recon.State.Warned, 4f, () => $"No warning; meter {staff.Meter:0.00}");
            Vector3 warnedAt = staff.transform.position;
            Assert.Greater(Flat(warnedAt, next), 0.5f, "Warned too late: he was already at his next stop");
            yield return bot.Wait(0.2f);
            Vector3 heldAt = staff.transform.position;
            Assert.Less(Flat(heldAt, warnedAt), 0.15f, "He must stop within a step of the warning");
            for (float t = 0f; t < 5f; t += Time.deltaTime)
            {
                Assert.AreEqual(Recon.State.Warned, recon.Current);
                Assert.Less(Flat(staff.transform.position, heldAt), 0.05f, $"The witness walked on at {t:0.00} s");
                yield return null;
            }

            Assert.IsTrue(staff.Confronting);
            Assert.IsFalse(staff.Dwelling);
            Vector3 toPlayer = bot.Player.transform.position - staff.transform.position;
            toPlayer.y = 0f;
            Assert.Less(Vector3.Angle(staff.transform.forward, toPlayer), 3f, "He keeps facing the player");

            yield return Place(ShowroomWest, 0f);
            Assert.AreEqual(Recon.State.Visiting, recon.Current);
            yield return Until(() => staff.StopIndex == 1 && staff.Dwelling, 10f,
                () => $"Did not go back to his routine, at {staff.transform.position}");
            Assert.IsFalse(staff.Confronting);
        }

        [UnityTest]
        public IEnumerator Secure_Zone_Ejects_At_Once([Values(Civilian.Role.Staff, Civilian.Role.Guard)] Civilian.Role role)
        {
            AddRecon();
            Make("Witness", role, StockroomEast, At(StockroomEast, 250f, 600f));
            yield return bot.Wait(0.5f);
            yield return Place(StockroomWest, 70f);
            Assert.AreEqual(ZoneAccess.Secure, Recon.ZoneOf(bot.Player.transform.position));

            yield return Until(() => recon.Over, 3f, () => "Not thrown out of the stockroom");
            Assert.AreEqual(new[] { Recon.State.Ejected }, changes.ToArray(), "Secure: out at once, no warning");
            Assert.AreEqual(1, Session.Heat);
        }

        [UnityTest]
        public IEnumerator Customer_Seeing_The_Player_Anywhere_Reports_Nothing()
        {
            AddRecon();
            Civilian customer = Make("Customer", Civilian.Role.Customer, CorridorNorth, At(CorridorNorth, 180f, 600f));
            yield return bot.Wait(0.5f);
            Assert.IsFalse(HeistState.Instance.Watchers.Contains(customer), "Customers are not watchers");
            yield return Place(CorridorSouth, 0f);
            Assert.IsTrue(CouldSee(customer), "The customer must have the player in view, or this proves nothing");
            yield return bot.Wait(5f);

            customer.GetComponent<NavMeshAgent>().Warp(OnMesh(StockroomEast));
            customer.routine = new[] { At(StockroomEast, 250f, 600f) };
            yield return Place(StockroomWest, 70f);
            yield return bot.Wait(0.5f);
            Assert.IsTrue(CouldSee(customer), "The customer must see the player in the stockroom");
            yield return bot.Wait(4.5f);

            Assert.AreEqual(Recon.State.Visiting, recon.Current);
            Assert.IsEmpty(changes);
            Assert.AreEqual(0f, customer.Meter);
        }

        [UnityTest]
        public IEnumerator Staff_With_His_Back_To_The_Player_Reports_Nothing()
        {
            AddRecon();
            Civilian staff = Make("Staff", Civilian.Role.Staff, CorridorNorth, At(CorridorNorth, 0f, 600f));
            yield return bot.Wait(0.5f);
            yield return Place(CorridorSouth, 0f);

            for (float t = 0f; t < 5f; t += Time.deltaTime)
            {
                Assert.IsTrue(Sight.CanSee(staff.eye.position, staff.eye.forward, 360f, staff.range, bot.Player, out _),
                    "In range with a clear line: only the cone may keep him unseen");
                Assert.IsFalse(staff.InView);
                yield return null;
            }

            Assert.AreEqual(Recon.State.Visiting, recon.Current);
            Assert.IsEmpty(changes);
            Assert.AreEqual(0f, staff.Meter);
        }

        [UnityTest]
        public IEnumerator Nothing_Builds_Up_In_A_Public_Zone()
        {
            AddRecon();
            Civilian staff = Make("Staff", Civilian.Role.Staff, ShowroomEast, At(ShowroomEast, 270f, 600f));
            yield return bot.Wait(0.5f);
            yield return Place(ShowroomWest, 90f);

            for (float t = 0f; t < 5f; t += Time.deltaTime)
            {
                Assert.AreEqual(0f, staff.Meter, $"Meter built in the showroom at {t:0.00} s");
                yield return null;
            }

            Assert.IsTrue(staff.InView, "He must see the player, or this proves nothing");
            Assert.AreEqual(Recon.State.Visiting, recon.Current);
            Assert.IsEmpty(changes);
        }

        [UnityTest]
        public IEnumerator When_The_Visit_Is_Over_Nobody_Reports()
        {
            AddRecon();
            Civilian staff = Make("Staff", Civilian.Role.Staff, StockroomEast, At(StockroomEast, 250f, 600f));
            recon.Leave();
            yield return bot.Wait(0.5f);
            yield return Place(StockroomWest, 70f);
            yield return bot.Wait(3f);

            Assert.AreEqual(new[] { Recon.State.Left }, changes.ToArray());
            Assert.AreEqual(0, Session.Heat);
            Assert.AreEqual(0f, staff.Meter);
            Assert.IsFalse(staff.Confronting);
        }

        [UnityTest]
        public IEnumerator Without_A_Recon_Civilians_Walk_And_Watch_Nobody()
        {
            // By day the mission state creates a Recon; a night or planning scene has none. Take it away to get that case.
            if (Recon.Instance != null) UnityEngine.Object.DestroyImmediate(Recon.Instance);
            Assert.IsNull(Recon.Instance, "This test needs a scene without a Recon");
            Civilian staff = Make("Staff", Civilian.Role.Staff, CorridorNorth,
                At(CorridorNorth, 180f, 3f), At(StaffRoom, 0f, 1f));
            yield return bot.Wait(0.5f);
            yield return Place(CorridorSouth, 0f);

            float elapsed = 0f;
            while (staff.Laps < 1 && elapsed < 30f)
            {
                Assert.AreEqual(0f, staff.Meter);
                Assert.AreEqual(0f, HeistState.Instance.Awareness);
                elapsed += Time.deltaTime;
                yield return null;
            }

            Assert.AreEqual(1, staff.Laps, "The routine goes on without a Recon");
            Assert.AreEqual(HeistState.Phase.Stealth, HeistState.Instance.Current);
        }

        // ---- Determinism ---------------------------------------------------------------------------------------

        [UnityTest]
        public IEnumerator Same_Start_Gives_The_Same_Positions_At_The_Same_Time()
        {
            var first = new List<Vector3>();
            var second = new List<Vector3>();
            var slow = new List<Vector3>();
            yield return Record(first, 50);
            yield return LoadDay();
            yield return Record(second, 50);
            yield return LoadDay();
            yield return Record(slow, 25);
            Time.captureFramerate = 50;

            float worstSame = 0f, worstSlow = 0f;
            for (int i = 0; i < first.Count; i++)
            {
                worstSame = Mathf.Max(worstSame, Vector3.Distance(first[i], second[i]));
                worstSlow = Mathf.Max(worstSlow, Vector3.Distance(first[i], slow[i]));
            }

            Debug.Log($"[DryRun] Routine determinism over {first.Count} samples: same rate {worstSame:0.0000} m, 50 vs 25 fps {worstSlow:0.000} m");
            Assert.AreEqual(first.Count, second.Count);
            Assert.Less(worstSame, 1e-4f, "Two runs from the same start must match");
            Assert.Less(worstSlow, 0.25f, "Half the frame rate must give the same walk within a quarter metre");
        }

        IEnumerator Record(List<Vector3> samples, int fps)
        {
            Time.captureFramerate = fps;
            Civilian customer = Make("Customer", Civilian.Role.Customer, ShowroomByConsultation,
                At(ShowroomByConsultation, 0f, 0.5f), At(Consultation, 90f, 1.5f), At(ShowroomEast, 200f, 1f), At(ShowroomWest, 30f, 0.7f));
            float clock = 0f, next = 0.5f;
            while (clock < 24f)
            {
                yield return null;
                clock += Time.deltaTime;
                if (clock + 1e-4f < next) continue;
                samples.Add(customer.transform.position);
                next += 0.5f;
            }
        }

        // ---- Helpers -------------------------------------------------------------------------------------------

        static float Now => Time.time;

        void AddRecon()
        {
            recon = new GameObject("Recon").AddComponent<Recon>();
            recon.Changed += changes.Add;
        }

        static Civilian Make(string name, Civilian.Role role, Vector3 position, params Civilian.Stop[] routine)
        {
            Civilian civilian = CivilianFactory.Create(name, null, OnMesh(position), role, null);
            civilian.transform.rotation = Quaternion.Euler(0f, routine[0].facing, 0f);
            civilian.routine = routine;
            return civilian;
        }

        static Civilian.Stop At(Vector3 position, float facing, float seconds) =>
            new Civilian.Stop { position = OnMesh(position), facing = facing, seconds = seconds };

        static Vector3 OnMesh(Vector3 position)
        {
            Assert.IsTrue(NavMesh.SamplePosition(position, out NavMeshHit hit, 0.5f, NavMesh.AllAreas), $"{position} is off the NavMesh");
            return hit.position;
        }

        bool CouldSee(Civilian civilian) =>
            Sight.CanSee(civilian.eye.position, civilian.eye.forward, civilian.fov, civilian.range, bot.Player, out _);

        static void Zone(string room, ZoneAccess access)
        {
            RoomVolume volume = RoomVolume.Find(room);
            Assert.IsNotNull(volume, $"No room volume {room}");
            volume.access = access;
        }

        static Door DoorNamed(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        static string RoomAt(Vector3 feet)
        {
            RoomVolume room = RoomVolume.At(feet);
            return room != null ? room.roomName : "(none)";
        }

        IEnumerator Place(Vector3 position, float yaw)
        {
            bot.Player.Teleport(position + Vector3.up * 0.02f, yaw);
            yield return bot.Wait(0.1f);
        }

        static IEnumerator Until(Func<bool> done, float seconds, Func<string> failure)
        {
            for (float t = 0f; !done(); t += Time.deltaTime)
            {
                if (t > seconds) Assert.Fail(failure());
                yield return null;
            }
        }

        static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
}
