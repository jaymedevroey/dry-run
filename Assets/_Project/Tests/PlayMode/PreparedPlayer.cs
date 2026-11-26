using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using DryRun.UI;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Tests
{
    // M4.16 (#148): a player who prepares, played through real input. By day he walks in as a customer, tailgates the
    // manager into the staff corridor and reads the rota and the closing checklist; on the plan board he picks the
    // back door, a lock pick and a getaway bay; at night he times the guard and the cameras from what he scouted and
    // what he sees, lifts the guard's card and takes everything without an alarm.
    //
    // Decisions come from PlayerSenses (intel and perception) and from the models he builds from them (PatrolModel,
    // CameraModel). He reads the scene directly only for his legs and hands: NavMesh paths, the colliders of the doors,
    // handles and loot he aims at (things in front of him), the room his feet are in, and the HUD prompt.
    public sealed class PreparedPlayer
    {
        public const string Corridor = "Camera Corridor", StrongRoom = "Camera Strong Room", Showroom = "Camera Showroom";

        public Bot Bot { get; private set; }
        public PlayerSenses Senses { get; private set; }
        public PatrolModel Patrol { get; private set; }
        public readonly Dictionary<string, CameraModel> Cameras = new Dictionary<string, CameraModel>();
        public readonly List<string> Timeline = new List<string>();
        public readonly List<string> Windows = new List<string>();
        public string Aborted { get; private set; }
        public float PeakAwareness { get; private set; }
        public string PeakAwarenessAt { get; private set; }

        // Mutation hooks for the control tests: what the day leaves out.
        public bool SkipRota, SkipChecklist;

        string legName;
        float legStart;
        string where = "start";

        public static float Now => Time.timeSinceLevelLoad;

        public void Attach()
        {
            Bot = new Bot(GameObject.Find("Player").GetComponent<FirstPersonController>());
            Senses = new PlayerSenses(Bot);
        }

        public void Note(string line)
        {
            string entry = $"{Session.Phase} t={F(Now)} {line}";
            Timeline.Add(entry);
            Debug.Log("[DryRun] Prepared: " + entry);
        }

        void Leg(string name)
        {
            if (legName != null) Note($"leg done: {legName}, {F(Now - legStart)} s");
            legName = name;
            legStart = Now;
            where = name;
            if (name != null) Note("leg: " + name);
        }

        void Window(string text)
        {
            Windows.Add(text);
            Note("window: " + text);
        }

        bool Abort(string reason)
        {
            if (Aborted == null) Aborted = reason;
            Note("ABORT: " + reason);
            Bot.Input.frame.move = Vector2.zero;
            Bot.Input.frame.interactHeld = false;
            return false;
        }

        public static string F(float v) => v.ToString("0.00", CultureInfo.InvariantCulture);
        static string V(Vector3 v) => $"({F(v.x)}, {F(v.z)})";

        bool Crouch
        {
            set => Bot.Input.frame.crouch = value;
        }

        // Every frame he spends: the HUD meter is watched, the night ends him.
        IEnumerator Frame()
        {
            float awareness = Senses.Awareness;
            if (awareness > PeakAwareness)
            {
                PeakAwareness = awareness;
                PeakAwarenessAt = where;
            }

            yield return null;
        }

        IEnumerator Until(float time)
        {
            while (Now < time && Aborted == null) yield return Frame();
        }

        IEnumerator Wait(float seconds) => Until(Now + seconds);

        static Door DoorNamed(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        IEnumerator Open(Door door)
        {
            if (!door.IsOpen)
            {
                Bot.LookAt(door.leaf.bounds.center);
                yield return Bot.Interact(door.leaf);
                yield return Bot.Wait(0.4f);
            }

            Assert.IsTrue(door.IsOpen, $"{door.name} did not open for him at {V(Bot.Player.transform.position)}: '{Senses.Prompt}'");
        }

        IEnumerator Shut(Door door)
        {
            if (door.IsOpen)
            {
                yield return Bot.Interact(door.leaf);
                yield return Bot.Wait(0.45f);
            }

            Assert.IsFalse(door.IsOpen, $"{door.name} did not shut");
        }

        // Looks at a thing for as long as a player studies it.
        IEnumerator Study(Vector3 focus, float seconds)
        {
            for (float t = 0f; t < seconds; t += Time.deltaTime)
            {
                Bot.LookAt(focus);
                yield return null;
            }
        }

        static IntelSubject Subject(string path)
        {
            GameObject found = GameObject.Find("Level/" + path);
            Assert.IsNotNull(found, "Missing Level/" + path);
            return found.GetComponent<IntelSubject>();
        }

        // Takes the nearest active item with that label in reach, the way RouteTests does.
        IEnumerator Take(string label)
        {
            Loot item = UnityEngine.Object.FindObjectsByType<Loot>(FindObjectsInactive.Exclude).Where(l => l.label == label)
                .OrderBy(l => Vector3.Distance(l.transform.position, Bot.Player.EyePosition)).FirstOrDefault();
            Assert.IsNotNull(item, "No " + label + " left");
            int before = Senses.Take;
            yield return Bot.Interact(item.GetComponent<Collider>());
            Assert.AreEqual(before + item.value, Senses.Take, $"{label} not taken from {V(Bot.Player.transform.position)}: '{Senses.Prompt}'");
            Note($"took {label}, take {Senses.Take}, load {F(Senses.Load)}");
        }
        // ---- Cameras: watched, fitted, and timed ------------------------------------------------------------------

        CameraModel Cam(string name)
        {
            if (Cameras.TryGetValue(name, out CameraModel model)) return model;
            model = new CameraModel(name);
            Senses.CameraCone(name, out model.Head, out model.Fov, out model.Range);
            bool known = model.FromIntel(PlayerSenses.Record("Security/" + name));
            Note($"camera {name}: {(known ? "sweep ends from the day" : "not scouted by day")}, lit cone {F(model.Fov)} deg, {F(model.Range)} m");
            Cameras[name] = model;
            return model;
        }

        // Watches a camera's aim (head or lit footprint) for up to `seconds`, then fits its sweep.
        IEnumerator WatchCamera(string name, float seconds, float enough = 10f)
        {
            CameraModel model = null;
            float end = Now + seconds;
            while (Now < end && Aborted == null)
            {
                if (Senses.CameraAim(name, out float yaw, out float pitch))
                {
                    if (model == null)
                    {
                        model = Cam(name);
                        if (model.Amp <= 0f)
                        {
                            model.Base = yaw;
                            model.Pitch = pitch;
                        }
                    }

                    model.Sample(Now, yaw);
                    if (model.SampledFor >= enough) break;
                }

                yield return Frame();
            }

            if (model == null || !model.Fit())
            {
                Abort($"could not read the sweep of {name} ({(model != null ? model.Samples : 0)} sightings)");
                yield break;
            }

            Note($"camera {name}: period {F(model.Period)} s from {model.Samples} sightings over {F(model.SampledFor)} s, fit error {F(model.FitError)} deg");
        }

        // A short look at a camera whose period is known: its phase again (the sweep restarts when the shop reopens).
        IEnumerator Resync(string name, float seconds)
        {
            CameraModel model = Cam(name);
            model.ClearSamples();
            float end = Now + seconds;
            while (Now < end && Aborted == null)
            {
                if (Senses.CameraAim(name, out float yaw, out _)) model.Sample(Now, yaw);
                yield return Frame();
            }

            if (!model.ResyncPhase())
            {
                Abort($"lost the phase of {name} ({model.Samples} sightings)");
                yield break;
            }

            Note($"camera {name}: phase read again from {model.Samples} sightings, error {F(model.FitError)} deg");
        }

        public struct Stop
        {
            public Vector3 at;
            public float hold;
            public Func<IEnumerator> act;

            public Stop(Vector3 at, float hold = 0f, Func<IEnumerator> act = null)
            {
                this.at = at;
                this.hold = hold;
                this.act = act;
            }
        }

        // The camera meter he expects along a hop that starts at `start`.
        float Peak(CameraModel camera, Vector3 from, IList<Stop> stops, float speed, bool crouching, float start, out float duration)
        {
            var path = new NavMeshPath();
            float t = start, meter = 0f, peak = 0f;
            const float dt = 0.04f;
            Vector3 here = from;
            foreach (Stop stop in stops)
            {
                var corners = new List<Vector3> { here };
                if (NavMesh.SamplePosition(here, out NavMeshHit a, 1f, NavMesh.AllAreas) &&
                    NavMesh.SamplePosition(stop.at, out NavMeshHit b, 1f, NavMesh.AllAreas) &&
                    NavMesh.CalculatePath(a.position, b.position, NavMesh.AllAreas, path) && path.status == NavMeshPathStatus.PathComplete)
                    corners = new List<Vector3>(path.corners);
                else corners.Add(stop.at);
                var points = new List<Vector3>();
                for (int k = 1; k < corners.Count; k++)
                {
                    float length = Vector3.Distance(corners[k - 1], corners[k]);
                    int steps = Mathf.Max(1, Mathf.CeilToInt(length / (speed * dt)));
                    for (int s = 0; s < steps; s++) points.Add(Vector3.Lerp(corners[k - 1], corners[k], (float)s / steps));
                }

                int holdSteps = Mathf.CeilToInt(stop.hold / dt);
                for (int h = 0; h < holdSteps; h++) points.Add(corners[corners.Count - 1]);
                foreach (Vector3 p in points)
                {
                    if (camera.Sees(p, crouching, t, out float distance))
                    {
                        float seconds = Mathf.Lerp(0.4f, 2.5f, Mathf.InverseLerp(2f, camera.Range, distance)) * (crouching ? 1.6f : 1f);
                        meter = Mathf.Min(1f, meter + dt / seconds);
                    }
                    else meter = Mathf.Max(0f, meter - 0.5f * dt);

                    peak = Mathf.Max(peak, meter);
                    t += dt;
                }

                here = stop.at;
            }

            duration = t - start;
            return peak;
        }

        // Waits for the camera to leave a hop's way, then makes the hop. `latest`: the hop must be over by then.
        IEnumerator Hop(string label, string[] cameras, bool crouching, float latest, params Stop[] stops)
        {
            if (Aborted != null) yield break;
            var models = cameras.Select(Cam).ToList();
            string camera = string.Join(" and ", cameras);
            float speed = (crouching ? Bot.Player.crouchSpeed : Bot.Player.walkSpeed) * Inventory.Of(Bot.Player).SpeedMultiplier * 0.8f;
            Vector3 from = Bot.Player.transform.position;
            float start = -1f, peak = 1f, duration = 0f;
            for (float s = Now; s + 0.5f < latest; s += 0.1f)
            {
                peak = 0f;
                foreach (CameraModel model in models) peak = Mathf.Max(peak, Peak(model, from, stops, speed, crouching, s, out duration));
                if (peak < 0.45f && s + duration <= latest)
                {
                    start = s;
                    break;
                }
            }

            if (start < 0f)
            {
                Abort($"{label}: no gap in the sweep of {camera} before t={F(latest)}");
                yield break;
            }

            Window($"{label}: past {camera}, waited {F(start - Now)} s, hop {F(duration)} s, expected meter peak {F(peak)}, {F(latest - start - duration)} s to spare");
            yield return Until(start);
            Crouch = crouching;
            yield return null;
            foreach (Stop stop in stops)
            {
                yield return Bot.WalkTo(stop.at);
                if (stop.act != null) yield return stop.act();
                if (Aborted != null) yield break;
            }
        }
        // ---- The guard: watched from outside, then predicted -------------------------------------------------------

        // Stands where the shop window shows part of the round and times the guard: two departures from the same
        // waypoint one lap apart, the dwell before the second, and his walking pace.
        public IEnumerator WatchPatrol(float timeout)
        {
            Vector3[] route = PlayerSenses.GuardRoute();
            if (route == null)
            {
                Abort("the night guard's round is unknown (no rota read by day): nothing to time the building by");
                yield break;
            }

            Patrol = new PatrolModel(route);
            var trail = new List<(float t, Vector3 p)>();
            bool stopped = false;
            float stoppedAt = -1f, firstSeen = -1f;
            int stoppedIndex = -1;
            var departures = new List<(int index, float t, float dwell)>();
            var paces = new List<float>();
            float end = Now + timeout;
            while (Now < end && Aborted == null)
            {
                if (Senses.SeesGuard(out Vector3 feet, out _))
                {
                    if (firstSeen < 0f) firstSeen = Now;
                    if (trail.Count > 0 && Now - trail[trail.Count - 1].t > 0.1f) trail.Clear();
                    trail.Add((Now, feet));
                    while (trail.Count > 2 && Now - trail[0].t > 0.3f) trail.RemoveAt(0);
                    if (trail.Count > 1 && Now - trail[0].t >= 0.25f)
                    {
                        float v = PatrolModel.Flat(trail[0].p, feet) / (Now - trail[0].t);
                        if (!stopped && v < 0.08f)
                        {
                            stopped = true;
                            stoppedAt = Now;
                            int near = Patrol.Nearest(feet);
                            stoppedIndex = PatrolModel.Flat(feet, route[near]) < 0.6f ? near : -1;
                        }
                        else if (stopped && v > 0.3f)
                        {
                            stopped = false;
                            if (stoppedIndex >= 0 && stoppedAt > firstSeen + 0.1f)
                            {
                                departures.Add((stoppedIndex, Now, Now - stoppedAt));
                                Note($"saw the guard leave rota point {stoppedIndex} after {F(Now - stoppedAt)} s");
                            }
                        }
                        else if (!stopped && v > 0.8f) paces.Add(v);
                    }
                }
                else trail.Clear();

                for (int i = 0; i < departures.Count; i++)
                for (int j = i + 1; j < departures.Count; j++)
                {
                    if (departures[i].index != departures[j].index) continue;
                    float lap = departures[j].t - departures[i].t;
                    paces.Sort();
                    float pace = paces.Count > 0 ? paces[paces.Count / 2] : 1.4f;
                    Patrol.Calibrate(departures[j].index, departures[j].t, lap, departures[j].dwell, pace);
                    Note($"guard timed: lap {F(lap)} s, dwell {F(departures[j].dwell)} s, pace {F(pace)} m/s");
                    yield break;
                }

                yield return Frame();
            }

            if (Aborted == null) Abort("never timed the guard from the street");
        }

        // How close the model has the guard to a point at a time, with a wall in between halving it like noise.
        float Earshot(Vector3 point, float time)
        {
            Vector3 guard = Patrol.PositionAt(time);
            float distance = Vector3.Distance(guard, point);
            bool muffled = Physics.Linecast(guard + Vector3.up * 1.5f, point + Vector3.up * 0.5f, Sight.Mask, QueryTriggerInteraction.Ignore);
            return muffled ? distance / 0.6f : distance;
        }

        // Waits until a door at `doorway` can be worked without the guard hearing it (GDD 5: 3 m, x0.6 through walls).
        IEnumerator Quiet(Vector3 doorway, string what, float radius = 3f)
        {
            float start = Now;
            while (Earshot(doorway, Now) < radius + 0.5f && Now - start < 30f && Aborted == null) yield return Frame();
            if (Now - start > 0.05f) Note($"waited {F(Now - start)} s for the guard to be out of earshot of {what}");
        }

        // ---- Day ---------------------------------------------------------------------------------------------------

        public IEnumerator DayVisit()
        {
            Attach();
            Leg("day: the shop front and the showroom");
            yield return Bot.WalkTo(new Vector3(5f, 0f, -1.2f));
            yield return Study(GameObject.Find("Level/Doors/Front Door").GetComponent<Door>().leaf.bounds.center, 0.8f);
            yield return Bot.WalkTo(new Vector3(5f, 0f, 1.6f));
            yield return Bot.WalkTo(new Vector3(4.6f, 0f, 4.6f));

            // The showroom camera from the floor: a customer may look at it as long as he likes.
            Transform showroomCamera = GameObject.Find("Level/Security/" + Showroom).GetComponent<SecurityCamera>().head;
            float lookUntil = Now + 1f;
            while (Now < lookUntil) { Bot.LookAt(showroomCamera.position); yield return null; }
            Cam(Showroom);
            yield return WatchCamera(Showroom, 12f, 10f);
            if (Aborted != null) yield break;

            // The tailgate: the manager comes out of the staff door on his way to the floor; behind his back, through.
            Leg("day: tailgating the manager into the staff corridor");
            Door staffDoor = DoorNamed("Staff Door");
            Civilian manager = GameObject.Find("Level/Day/People/Manager").GetComponent<Civilian>();
            yield return Bot.WalkTo(new Vector3(5.05f, 0f, 6.5f));
            yield return Study(staffDoor.leaf.bounds.center, 0.8f);
            float opened = -1f;
            float giveUp = Now + 200f;
            while (Now < giveUp)
            {
                Bot.LookAt(staffDoor.leaf.bounds.center);
                if (staffDoor.IsOpen && opened < 0f) opened = Now;
                Vector3 m = manager.transform.position;
                if (opened > 0f && staffDoor.IsOpen && m.z < staffDoor.DoorwayCenter.z - 0.55f) break;
                yield return null;
            }

            Assert.Greater(opened, 0f, "The manager never came out through the staff door");
            Note($"the staff door opened for the manager at t={F(opened)}; through behind him");
            yield return Bot.WalkTo(new Vector3(4.4f, 0f, 7.9f));
            Assert.AreEqual("Corridor", Bot.Room, "Did not get through behind the manager");
            Window($"day tailgate: through {F(Now - opened)} s after the staff door opened for the manager");

            // Up the corridor to the staff room, under the corridor camera, and its board.
            Leg("day: the staff room board");
            yield return Bot.WalkTo(new Vector3(4.3f, 0f, 12.9f));
            Door staffRoomDoor = DoorNamed("Staff Room Door");
            yield return Open(staffRoomDoor);
            yield return Bot.WalkTo(new Vector3(2.2f, 0f, 13.35f));
            if (!SkipRota) yield return Study(Subject("Ground/Props/Notice Board/Rota").Focus, 1f);
            if (!SkipChecklist) yield return Study(Subject("Security/Alarm/Closing Checklist").Focus, 1f);
            Note($"recon state {Recon.Instance.Current}, rota {(PlayerSenses.GuardRoute() != null ? "read" : "not read")}, checklist {(PlayerSenses.KnowsAlarmCode() ? "read" : "not read")}");

            // Out by the back door, which opens by hand from inside, to the alley: a public place again.
            Leg("day: out by the back door, the alley, the van");
            yield return Bot.WalkTo(new Vector3(3.9f, 0f, 13.0f));
            Transform corridorCamera = GameObject.Find("Level/Security/" + Corridor).GetComponent<SecurityCamera>().head;
            yield return Study(corridorCamera.position, 0.8f);
            Door back = DoorNamed("Back Door");
            yield return Bot.WalkTo(new Vector3(4.4f, 0f, 13.3f));
            yield return Open(back);
            yield return Bot.WalkTo(new Vector3(4.4f, 0f, 15.4f));
            yield return Study(back.leaf.bounds.center, 0.8f);
            yield return Study(Subject("Getaway Spots/Alley").Focus, 0.8f);
            yield return Bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            yield return Bot.WalkTo(new Vector3(10.4f, 0f, -1.6f));
            yield return Study(Subject("Getaway Spots/Street").Focus, 0.8f);
            yield return Bot.WalkTo(new Vector3(11.2f, 0f, -4.5f));
            yield return Bot.Interact(GameObject.Find("Level/Heist/Getaway Van").GetComponent<Collider>());
            Assert.AreEqual(Recon.State.Left, Recon.Instance.Current, "He left the visit himself");
            Leg(null);
        }

        // The plan board: the back door, a lock pick, the van on the street.
        public IEnumerator PlanBoard()
        {
            float until = Now + 15f;
            while (Now < until && !(Session.Phase == LevelPhase.Planning && Board() != null && Board().IsOpen)) yield return null;
            Assert.IsTrue(Session.Phase == LevelPhase.Planning && Board() != null && Board().IsOpen, "The plan board did not open");
            PlanBoardModel model = Board().Model;
            Assert.IsTrue(model.ChooseEntry(Subject("Doors/Back Door").id), "The back door is not on the board");
            Assert.IsTrue(model.ChooseGetaway(Subject("Getaway Spots/Street").id), "The street bay is not on the board");
            Assert.IsTrue(model.ToggleTool(ToolId.LockPick));
            Assert.IsTrue(model.Valid(out string problem), problem);
            Note($"plan: back door, lock pick, van on the street; cost {model.Cost}");
            Assert.IsTrue(model.Start());
        }

        static PlanBoard Board()
        {
            GameObject player = GameObject.Find("Player");
            return player != null ? player.GetComponent<PlanBoard>() : null;
        }
        // ---- Night -------------------------------------------------------------------------------------------------

        public static readonly Vector3 Vantage = new Vector3(4f, 0f, -2.5f);
        public static readonly Vector3 BackOutside = new Vector3(4.4f, 0f, 14.75f);
        public static readonly Vector3 KeypadStand = new Vector3(4.75f, 0f, 13.3f);
        public static readonly Vector3 UnderCorridorCamera = new Vector3(4.6f, 0f, 13.4f);
        public static readonly Vector3 Stairwell = new Vector3(6.0f, 0f, 13.3f);
        public static readonly Vector3 LiftSpot = new Vector3(4.4f, 0f, 12.25f);
        public static readonly Vector3 StockroomEast = new Vector3(9.1f, 0f, 10.9f);
        public static readonly Vector3 SafeStand = new Vector3(8.35f, 0f, 13.35f);
        public static readonly Vector3 VanStand = new Vector3(11.2f, 0f, -4.5f);

        static string RoomOf(Vector3 p)
        {
            RoomVolume volume = RoomVolume.At(p + Vector3.up * 0.5f);
            return volume != null ? volume.roomName : null;
        }

        // The lap offsets at which the round passes a known door into and out of a room.
        (float into, float outOf) DoorPasses(string door, string room)
        {
            IntelRecord record = PlayerSenses.Record("Doors/" + door);
            Assert.IsNotNull(record, door + " was never seen");
            float into = -1f, outOf = -1f;
            int n = Patrol.Route.Length;
            foreach ((int leg, float offset) in Patrol.Passes(record.position))
            {
                if (RoomOf(Patrol.Route[(leg + 1) % n]) == room) into = offset;
                else if (RoomOf(Patrol.Route[leg]) == room) outOf = offset;
            }

            Assert.IsTrue(into >= 0f && outOf >= 0f, $"The rota's round does not pass {door} into and out of {room}");
            return (into, outOf);
        }

        int RouteIndexIn(string room)
        {
            for (int i = 0; i < Patrol.Route.Length; i++)
                if (RoomOf(Patrol.Route[i]) == room) return i;
            Assert.Fail("No rota point in " + room);
            return -1;
        }

        public IEnumerator Night()
        {
            Attach();
            Note($"night: at {V(Bot.Player.transform.position)} in {Bot.Room}, {Inventory.Of(Bot.Player).Loadout.Count} tool(s)");
            if (!PlayerSenses.KnowsAlarmCode())
            {
                Abort("no alarm code: the back door's 30 s entry delay would end in a loud alarm");
                yield break;
            }

            if (PlayerSenses.GuardRoute() == null)
            {
                Abort("no rota: the guard's round is unknown, so no window in the building can be timed");
                yield break;
            }

            Door back = DoorNamed("Back Door"), stair = DoorNamed("Stair Door"), office = DoorNamed("Office Door");
            Door workshop = DoorNamed("Workshop Door"), stockroom = DoorNamed("Stockroom Door"), strong = DoorNamed("Strong Room Door");
            Door staff = DoorNamed("Staff Door"), front = DoorNamed("Front Door");
            Door showcase = GameObject.Find("Level/Ground/Props/Window East/Showcase East").GetComponent<Door>();

            // 1. The back door's lock, from the alley: 14 s with the pick, 1 m of noise.
            Leg("night: picking the back door");
            yield return Bot.WalkTo(BackOutside);
            yield return Bot.Hold(back.leaf, 14.2f);
            Assert.IsFalse(back.IsLocked, "14 s with the pick did not open the back door's lock");

            // 2. Round to the street: the shop window shows the guard at his second stop.
            Leg("night: timing the guard through the shop window");
            yield return Bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            yield return Bot.WalkTo(Vantage);
            Bot.LookAt(PlayerSenses.GuardRoute()[1] + Vector3.up * 1.2f);
            yield return WatchPatrol(150f);
            if (Aborted != null) yield break;

            (float staffInto, float staffOut) = DoorPasses("Staff Door", "Showroom");
            (float officeInto, float officeOut) = DoorPasses("Office Door", "Office");
            (float workshopInto, float workshopOut) = DoorPasses("Workshop Door", "Workshop");
            int officeStop = RouteIndexIn("Office");
            Note($"round: through the staff door to the floor at lap {F(staffInto)}, back at {F(staffOut)}; office {F(officeInto)} to {F(officeOut)}; workshop {F(workshopInto)} to {F(workshopOut)} (lap {F(Patrol.Lap)})");

            // 3. In while he is on the shop floor: the back door, the code inside the delay, the corridor camera read
            //    from under its bracket, and into the stairwell before he comes back up the corridor.
            Leg("night: in by the back door, the code, the stairwell");
            float entry = Patrol.Next(Now + 12f, staffInto + 2.5f);
            float upTheCorridor = Patrol.Next(entry, staffOut);
            Window($"entry: the guard is on the shop floor from lap {F(staffInto)} to {F(staffOut)}; in at t={F(entry)}, he comes back up at t={F(upTheCorridor)}");
            yield return Bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            yield return Bot.WalkTo(BackOutside);
            yield return Until(entry);
            yield return Open(back);
            float opened = Now;
            yield return Bot.WalkTo(new Vector3(4.4f, 0f, 13.35f));
            yield return Shut(back);
            Assert.IsTrue(Senses.KeypadBeeping, "The keypad beeps: the entry delay runs");
            yield return Bot.WalkTo(KeypadStand);
            yield return Bot.Interact(GameObject.Find("Level/Security/Alarm/Keypad").GetComponent<Collider>());
            Assert.IsFalse(Senses.KeypadBeeping, "The code from the checklist stopped the keypad");
            Window($"entry delay: code in {F(Now - opened)} s of {F(EscalationRules.EntryDelaySeconds)}");
            yield return Bot.WalkTo(UnderCorridorCamera);
            yield return WatchCamera(Corridor, Mathf.Max(2f, upTheCorridor - Now - 5f), 10f);
            if (Aborted != null) yield break;
            yield return Open(stair);
            yield return Bot.WalkTo(Stairwell);
            yield return Shut(stair);
            Window($"stairwell: hidden {F(upTheCorridor - Now)} s before the guard comes back up the corridor");

            // 4. Out when he is in his office (the door shut behind him), down under the corridor camera's bracket,
            //    and the card off his belt as he walks away down the corridor.
            Leg("night: the stairwell to the lift spot");
            float out1 = Patrol.Next(Now, officeInto + 1.2f);
            float officeLeave = Patrol.Next(out1, officeOut);
            Window($"lift setup: out of the stairwell at t={F(out1)}, {F(officeLeave - out1)} s before he comes out of the office");
            yield return Until(out1);
            yield return Quiet(stair.DoorwayCenter, "the stair door");
            yield return Open(stair);
            Crouch = true;
            yield return Bot.WalkTo(new Vector3(4.6f, 0f, 12.45f));
            yield return Shut(stair);
            yield return Bot.WalkTo(LiftSpot);
            Bot.LookAt(new Vector3(4.2f, 1f, 9.5f));
            Note($"at the lift spot, {F(officeLeave - Now)} s before he is due out of the office");

            Leg("night: lifting the guard's card");
            float seenAt = -1f, lifted = -1f, reach = 0f;
            float giveUp = officeLeave + 10f;
            while (Now < giveUp && Aborted == null)
            {
                Bot.Input.frame.move = Vector2.zero;
                if (Senses.SeesGuard(out Vector3 guard, out _))
                {
                    if (seenAt < 0f) seenAt = Now;
                    Collider card = Senses.BeltCard();
                    if (card != null)
                    {
                        Bot.LookAt(card.bounds.center);
                        yield return null;
                        if (Senses.Prompt != null && Senses.Prompt.StartsWith("Lift key card"))
                        {
                            reach = Vector3.Distance(Bot.Player.EyePosition, card.bounds.center);
                            Bot.Input.frame.interact = true;
                            yield return null;
                            yield return null;
                            if (Senses.KeyLevel >= 2)
                            {
                                lifted = Now;
                                break;
                            }
                        }

                        // He walks away down the corridor: keep up at a crouch, from behind, while under the bracket.
                        Vector3 me = Bot.Player.transform.position;
                        if (PatrolModel.Flat(guard, me) > 2.3f && me.z > 11.2f && guard.z < me.z)
                        {
                            Vector3 to = guard - me;
                            Bot.Player.SetLook(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, Bot.Player.Pitch);
                            Bot.Input.frame.move = Vector2.up;
                        }
                    }
                }

                yield return Frame();
            }

            Bot.Input.frame.move = Vector2.zero;
            if (lifted < 0f)
            {
                Abort($"the guard's card was never in reach from behind (first seen at t={F(seenAt)})");
                yield break;
            }

            Window($"card lift: {F(lifted - seenAt)} s after he came into sight, from {F(reach)} m behind him, {F(lifted - officeLeave)} s after he was due out of the office");
            // 5. He is on his way to the shop floor: the office for the safe code note, then the secure wing by card.
            Leg("night: the office (safe code note), the workshop, the stockroom");
            float floorUntil = Patrol.Next(Now, staffOut) - 1.2f;
            string[] corridorCamera = { Corridor };
            yield return Quiet(office.DoorwayCenter, "the office door");
            yield return Hop("to the office", corridorCamera, true, floorUntil,
                new Stop(new Vector3(4.0f, 0f, 11.35f), 0.8f, () => Open(office)),
                new Stop(new Vector3(2.3f, 0f, 11.0f)));
            if (Aborted != null) yield break;
            yield return Bot.Interact(GameObject.Find("Level/Pickups/Safe Code Note").GetComponent<Collider>());
            Assert.IsTrue(Inventory.Of(Bot.Player).KnowsSafeCode, "Read the safe code note");
            yield return Quiet(workshop.DoorwayCenter, "the workshop door");
            yield return Hop("office to the workshop", corridorCamera, true, floorUntil,
                new Stop(new Vector3(4.0f, 0f, 11.35f), 0.8f, () => Shut(office)),
                new Stop(new Vector3(4.6f, 0f, 8.6f), 0.8f, () => Open(workshop)),
                new Stop(new Vector3(6.3f, 0f, 8.3f)));
            if (Aborted != null) yield break;
            yield return Shut(workshop);
            Crouch = false;
            yield return Quiet(stockroom.DoorwayCenter, "the stockroom door");
            yield return Bot.WalkTo(new Vector3(8.35f, 0f, 9.0f));
            yield return Open(stockroom);
            yield return Bot.WalkTo(new Vector3(8.35f, 0f, 10.1f));
            yield return Shut(stockroom);
            Window($"secure wing: in the stockroom {F(floorUntil + 1.2f - Now)} s before the guard comes back up the corridor");

            // 6. The stockroom shelf, then the strong room under its camera.
            Leg("night: the stockroom shelf");
            yield return Bot.WalkTo(new Vector3(7.7f, 0f, 10.5f));
            yield return Take("watch box");
            yield return Take("watch box");

            Leg("night: the strong room camera, the safe");
            Crouch = true;
            yield return Bot.WalkTo(StockroomEast);
            yield return Quiet(strong.DoorwayCenter, "the strong room door");
            yield return Open(strong);
            yield return WatchCamera(StrongRoom, 30f, 12f);
            if (Aborted != null) yield break;
            string[] strongCamera = { StrongRoom };
            Safe safe = GameObject.Find("Level/Ground/Props/Safe").GetComponent<Safe>();
            yield return Hop("to the safe under the strong room camera", strongCamera, true, Now + 30f,
                new Stop(new Vector3(8.45f, 0f, 11.45f)),
                new Stop(SafeStand, 4.5f, () => SafeWork(safe)));
            if (Aborted != null) yield break;
            yield return Hop("back out of the strong room", strongCamera, true, Now + 30f,
                new Stop(new Vector3(8.45f, 0f, 11.45f)),
                new Stop(StockroomEast, 0.8f, () => Shut(strong)));
            if (Aborted != null) yield break;

            // 7. The last two pieces lie where the guard looks every lap: the cash box (his office stop) and the window
            //    piece (the shop floor). Both go in one run, out by the front door before he can miss either.
            Leg("night: waiting in the stockroom for the guard to go down to the shop floor");
            float go = Patrol.Next(Now, staffInto + 1.0f);
            Window($"stockroom: waiting {F(go - Now)} s for the guard to pass the staff door to the shop floor");
            yield return Until(go);
            floorUntil = Patrol.Next(Now, staffOut) - 1.2f;
            Crouch = false;
            yield return Open(stockroom);
            yield return Bot.WalkTo(new Vector3(8.35f, 0f, 9.0f));
            yield return Shut(stockroom);
            yield return Bot.WalkTo(new Vector3(6.3f, 0f, 8.3f));
            yield return Quiet(workshop.DoorwayCenter, "the workshop door");
            yield return Open(workshop);
            yield return Hop("workshop to the office", corridorCamera, true, floorUntil,
                new Stop(new Vector3(4.6f, 0f, 8.6f), 0.8f, () => Shut(workshop)),
                new Stop(new Vector3(4.0f, 0f, 11.35f), 0.8f, () => Open(office)),
                new Stop(new Vector3(2.0f, 0f, 11.3f), 0.8f, () => Take("cash box")));
            if (Aborted != null) yield break;
            yield return Shut(office);
            float missedAt = Patrol.Next(Now, officeInto);
            float floorAgain = Patrol.Next(Now, staffInto);
            float leaveOffice = Patrol.Next(Now, workshopInto + 1.2f);
            float workshopLeave = Patrol.Next(leaveOffice, workshopOut) - 0.8f;
            Window($"office: the cash box is gone; he will miss it at t={F(missedAt)}; out while he is in the workshop, t={F(leaveOffice)} to {F(workshopLeave)}");
            Crouch = true;
            yield return Until(leaveOffice);

            Leg("night: the office to the shop floor");
            yield return Hop("office to the staff door", corridorCamera, true, workshopLeave,
                new Stop(new Vector3(2.7f, 0f, 10.85f), 0.5f, () => Open(office)),
                new Stop(new Vector3(4.0f, 0f, 11.4f), 0.8f, () => Shut(office)),
                new Stop(new Vector3(4.4f, 0f, 7.75f), 0.8f, () => Open(staff)),
                new Stop(new Vector3(4.4f, 0f, 6.45f), 0.6f, () => Shut(staff)));
            if (Aborted != null) yield break;
            yield return Resync(Showroom, 1.0f);
            if (Aborted != null) yield break;
            string[] showroomCamera = { Showroom };
            yield return Hop("the shop floor to the window piece and out", showroomCamera, true, Mathf.Min(missedAt, floorAgain) - 6f,
                new Stop(new Vector3(3.6f, 0f, 4.4f)),
                new Stop(new Vector3(3.5f, 0f, 2.55f)),
                new Stop(new Vector3(6.75f, 0f, 2.45f), 1.6f, () => WindowPiece(showcase)),
                new Stop(new Vector3(5.0f, 0f, 1.0f), 0.6f, () => Open(front)),
                new Stop(new Vector3(5.0f, 0f, -1.2f)));
            if (Aborted != null) yield break;

            Leg("night: to the van");
            Crouch = false;
            yield return Bot.WalkTo(VanStand);
            Window($"getaway: driving off with {Senses.Take} at t={F(Now)}, {F(missedAt - Now)} s before the guard would miss the cash box");
            yield return Bot.Interact(GameObject.Find("Level/Heist/Getaway Van").GetComponent<Collider>());
            Leg(null);
        }

        IEnumerator SafeWork(Safe safe)
        {
            yield return Bot.Interact(safe.GetComponent<Collider>());
            Assert.IsTrue(safe.IsOpen, "The safe opens by the code: " + Senses.Prompt);
            for (int i = 0; i < 3; i++) yield return Take("jewellery tray");
            yield return Take("gold bar case");
        }

        IEnumerator WindowPiece(Door showcase)
        {
            yield return Open(showcase);
            yield return Take("display watch");
        }
    }
}