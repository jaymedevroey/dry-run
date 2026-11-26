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

using DryRun.Tutorial;

namespace DryRun.Tests
{
    // M6.12 (#146): the acceptance bot of TUTORIAL_L1 7. It acts only on Guidance.Current: when a new line shows, it
    // runs the skill for that line's action (verb and target) to the end, then waits for the next line; with no line
    // it does nothing. A danger line interrupts whatever it is doing.
    //
    // Its skills are a player's craft, copied from the #148 PreparedPlayer (it cannot be edited or reused, its
    // helpers are private): timing the guard from his rota and what it sees (PatrolModel), reading a camera's sweep
    // from its beam (CameraModel), waiting for gaps, walking at a crouch. What to do and when comes from the line;
    // where to stand comes from the action's point or the target record, except the stand points listed in
    // HandsOnly (the report names them). It reads the scene for its legs and hands only: NavMesh paths, the colliders
    // of what the action names, the room its feet are in, the HUD.
    public sealed class GuidedBot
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
            Debug.Log("[DryRun] Guided: " + entry);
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

        // The last few centimetres at a crouch, where a slot of a view is narrow.
        IEnumerator StepTo(Vector3 point, bool stayCrouched = false)
        {
            Crouch = true;
            for (int i = 0; i < 200 && PatrolModel.Flat(Bot.Player.transform.position, point) > 0.03f; i++)
            {
                Vector3 to = point - Bot.Player.transform.position;
                Bot.Player.SetLook(Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg, 0f);
                Bot.Input.frame.move = Vector2.up * Mathf.Clamp01(PatrolModel.Flat(Bot.Player.transform.position, point) / 0.1f);
                yield return null;
            }

            Bot.Input.frame.move = Vector2.zero;
            Crouch = stayCrouched;
            yield return Bot.Wait(stayCrouched ? 0.04f : 0.3f);
        }

        static Door DoorNamed(string name) => GameObject.Find("Level/Doors/" + name).GetComponent<Door>();

        IEnumerator Open(Door door)
        {
            // A door that opens towards him (batch 02: one way, against its stops) is pulled from clear of the leaf.
            // Where no clear stand is in reach (the stairwell landing), he pulls where he is and the leaf moves him back.
            if (!door.IsOpen && door.OpensTowards(Bot.Player.transform.position) && InSweep(door, Bot.Player.transform.position) &&
                PullStand(door, Bot.Player.transform.position) is Vector3 stand && PatrolModel.Flat(stand, Bot.Player.transform.position) < 1.5f)
                yield return StepTo(stand, Bot.Player.IsCrouching);

            if (!door.IsOpen)
            {
                Bot.Input.frame.move = Vector2.zero;
                Bot.LookAt(door.leaf.bounds.center);
                yield return null;
                Transform eye = Bot.Player.cameraPivot;
                if (Physics.Raycast(eye.position, eye.forward, out RaycastHit hit, 3f, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Collide) && hit.collider != door.leaf)
                    Note($"aiming at {door.name} from {V(Bot.Player.transform.position)} the ray meets {hit.collider.name} ({hit.collider.transform.parent?.name}) at {F(hit.distance)} m, trigger {hit.collider.isTrigger}");
                yield return Bot.Interact(door.leaf);
                yield return Bot.Wait(0.1f);
            }

            Assert.IsTrue(door.IsOpen, $"{door.name} did not open for him at {V(Bot.Player.transform.position)}: '{Senses.Prompt}'");
        }

        const float BodyClear = 0.4f;   // the player's radius and a margin

        static bool InSweep(Door door, Vector3 at)
        {
            Vector3 p = door.transform.InverseTransformPoint(at);
            return p.z < BodyClear && p.x > -BodyClear && new Vector2(p.x, p.z).magnitude < door.LeafReach + BodyClear;
        }

        // Where a player stands to pull a door: the nearest floor clear of the leaf's sweep, beside the latch or straight
        // back from the doorway; null where neither is on the floor.
        static Vector3? PullStand(Door door, Vector3 from)
        {
            float r = door.LeafReach + BodyClear + 0.05f;
            Vector3? best = null;
            foreach (Vector3 local in new[] { new Vector3(r, 0f, -0.35f), new Vector3(0.6f, 0f, -Mathf.Sqrt(r * r - 0.36f)) })
            {
                Vector3 at = door.transform.TransformPoint(local);
                if (!NavMesh.SamplePosition(at, out NavMeshHit hit, 0.15f, NavMesh.AllAreas) || PatrolModel.Flat(hit.position, at) >= 0.1f) continue;
                var stand = new Vector3(at.x, hit.position.y + 0.03f, at.z);
                if (best == null || PatrolModel.Flat(stand, from) < PatrolModel.Flat(best.Value, from)) best = stand;
            }

            return best;
        }

        IEnumerator Shut(Door door)
        {
            // Clear of the doorway first: a leaf does not close on someone standing in it.
            Vector3 centre = door.DoorwayCenter, here = Bot.Player.transform.position;
            float side = Mathf.Sign(Vector3.Dot(here - centre, door.transform.forward));
            if (door.IsOpen && PatrolModel.Flat(here, centre) < 0.85f)
            {
                bool crouched = Bot.Player.IsCrouching;
                Vector3 clear = centre + door.transform.forward * side * 0.95f;
                clear.y = here.y;
                yield return StepTo(clear, crouched);
            }

            if (door.IsOpen)
            {
                yield return Bot.Interact(door.leaf);
                yield return Bot.Wait(0.05f);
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
            Loot nearest = UnityEngine.Object.FindObjectsByType<Loot>(FindObjectsInactive.Exclude).Where(l => l.label == label)
                .OrderBy(l => Vector3.Distance(l.transform.position, Bot.Player.EyePosition)).FirstOrDefault();
            Assert.IsNotNull(nearest, "No " + label + " left");
            yield return Take(nearest);
        }

        IEnumerator Take(Loot item)
        {
            string label = item.label;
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
        List<Vector4> trace;
        List<Vector4> hopTrace;

        // Called by the test's per-frame watcher: what the HUD meter shows while a hop runs.
        public void Tick()
        {
            if (hopTrace == null || Bot == null) return;
            Vector3 p = Bot.Player.transform.position;
            hopTrace.Add(new Vector4(p.x, p.z, Now, Senses.Awareness));
        }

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
                    if (trace != null) trace.Add(new Vector4(p.x, p.z, t, meter));
                    t += dt;
                }

                here = stop.at;
            }

            duration = t - start;
            return peak;
        }

        // Waits for the camera to leave a hop's way, then makes the hop, at a crouch or, out of the guard's earshot,
        // on foot (faster past the cone, louder). `latest`: the hop must be over by then.
        IEnumerator Hop(string label, string[] cameras, bool crouching, float latest, params Stop[] stops)
        {
            if (Aborted != null) yield break;
            var models = cameras.Select(Cam).ToList();
            string camera = string.Join(" and ", cameras);
            Vector3 from = Bot.Player.transform.position;
            float start = -1f, peak = 1f, duration = 0f;
            bool stance = crouching;
            float[] bestPeak = { 9f, 9f };
            for (float s = Now; s + 0.5f < latest && start < 0f; s += 0.1f)
            {
                foreach (bool crouch in new[] { false, true })
                {
                    float speed = (crouch ? Bot.Player.crouchSpeed : Bot.Player.walkSpeed) * Inventory.Of(Bot.Player).SpeedMultiplier;
                    float p = 0f, d = 0f;
                    // The wait at the start counts too: standing where he is from now until he sets off.
                    var withWait = new List<Stop> { new Stop(from, s - Now) };
                    withWait.AddRange(stops);
                    foreach (CameraModel model in models) p = Mathf.Max(p, Peak(model, from, withWait, speed, crouch, Now, out d));
                    d -= s - Now;
                    if (p < bestPeak[crouch ? 0 : 1]) bestPeak[crouch ? 0 : 1] = p;
                    if (p >= 0.5f || s + d > latest) continue;
                    if (!crouch && !OutOfEarshot(from, stops, s, d, 3.5f + 1.5f * Senses.Load)) continue;
                    if (start >= 0f && s + d >= start + duration) continue;
                    start = s;
                    peak = p;
                    duration = d;
                    stance = crouch;
                }
            }

            if (start < 0f)
            {
                Abort($"{label}: no gap in the sweep of {camera} before t={F(latest)} (lowest expected meter: crouched {F(bestPeak[0])}, on foot {F(bestPeak[1])})");
                yield break;
            }

            Window($"{label}: past {camera} {(stance ? "at a crouch" : "on foot")}, waited {F(start - Now)} s, hop {F(duration)} s, expected meter peak {F(peak)}, {F(latest - start - duration)} s to spare");
            trace = new List<Vector4>();
            foreach (CameraModel model in models)
            {
                float speedUsed = (stance ? Bot.Player.crouchSpeed : Bot.Player.walkSpeed) * Inventory.Of(Bot.Player).SpeedMultiplier;
                Peak(model, from, stops, speedUsed, stance, start, out _);
            }

            List<Vector4> predicted = trace;
            trace = null;
            yield return Until(start);
            Crouch = stance;
            hopTrace = new List<Vector4>();
            yield return null;
            foreach (Stop stop in stops)
            {
                yield return Bot.WalkTo(stop.at);
                if (stop.act != null) yield return StepTo(stop.at, Bot.Player.IsCrouching);
                Note($"{label}: at {V(Bot.Player.transform.position)} in {Bot.Room}");
                if (stop.act != null) yield return stop.act();
                if (Aborted != null) yield break;
            }

            List<Vector4> real = hopTrace;
            hopTrace = null;
            Vector4 top = real.Count > 0 ? real.OrderByDescending(r => r.w).First() : Vector4.zero;
            Vector4 then = predicted.Count > 0 ? predicted.OrderBy(r => Mathf.Abs(r.z - top.z)).First() : Vector4.zero;
            if (top.w > 0.6f)
            {
                var sb = new System.Text.StringBuilder(label + " trace (t: plan x,z,meter | real x,z,meter):");
                for (float t = start; t <= Now; t += 0.2f)
                {
                    Vector4 a = predicted.Count > 0 ? predicted.OrderBy(r => Mathf.Abs(r.z - t)).First() : Vector4.zero;
                    Vector4 b = real.Count > 0 ? real.OrderBy(r => Mathf.Abs(r.z - t)).First() : Vector4.zero;
                    sb.Append($" | {F(t)}: {F(a.x)},{F(a.y)},{F(a.w)} / {F(b.x)},{F(b.y)},{F(b.w)}");
                }

                Note(sb.ToString());
            }

            Note($"{label}: HUD meter peaked at {F(top.w)} at t={F(top.z)} at ({F(top.x)}, {F(top.y)}); the plan had him at ({F(then.x)}, {F(then.y)}) with {F(then.w)} then; took {F(Now - start)} s against {F(duration)} s planned");
        }

        // Footsteps of `radius` along the hop stay out of the guard's earshot, by the model of his round.
        bool OutOfEarshot(Vector3 from, IList<Stop> stops, float start, float duration, float radius)
        {
            var points = new List<Vector3> { from };
            points.AddRange(stops.Select(s => s.at));
            for (float t = 0f; t <= duration; t += 0.25f)
            {
                float f = duration > 0f ? t / duration : 0f;
                int k = Mathf.Min(points.Count - 2, Mathf.FloorToInt(f * (points.Count - 1)));
                Vector3 p = Vector3.Lerp(points[k], points[k + 1], f * (points.Count - 1) - k);
                if (Earshot(p, start + t) < radius + 0.5f) return false;
            }

            return true;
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
            // A stop is the time he is seen within 0.35 m of a rota point; he left it when next seen outside it.
            int at = -1;
            float arrived = -1f, lastNear = -1f;
            Vector3 lastFeet = Vector3.zero;
            float lastSeen = -1f;
            var departures = new List<(int index, float t, float dwell)>();
            var paces = new List<float>();
            float end = Now + timeout;
            while (Now < end && Aborted == null)
            {
                if (Senses.SeesGuard(out Vector3 feet, out _))
                {
                    int near = Patrol.Nearest(feet);
                    bool atPoint = PatrolModel.Flat(feet, route[near]) < 0.35f;
                    if (atPoint && at != near)
                    {
                        at = near;
                        arrived = Now;
                    }

                    if (atPoint) lastNear = Now;
                    else if (at >= 0)
                    {
                        departures.Add((at, lastNear, lastNear - arrived));
                        Note($"saw the guard leave rota point {at} after {F(lastNear - arrived)} s there");
                        at = -1;
                    }

                    if (lastSeen > 0f && Now - lastSeen < 0.05f && !atPoint)
                    {
                        float v = PatrolModel.Flat(feet, lastFeet) / (Now - lastSeen);
                        if (v > 0.8f) paces.Add(v);
                    }

                    lastFeet = feet;
                    lastSeen = Now;
                }

                for (int i = 0; i < departures.Count; i++)
                for (int j = i + 1; j < departures.Count; j++)
                {
                    if (departures[i].index != departures[j].index) continue;
                    // A stop seen for a moment only (he crossed the view on his way out) says nothing of his dwell there.
                    if (departures[j].dwell < 0.5f) continue;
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
            // A door's own leaf does not muffle it: it is swinging open when the sound is made.
            while (Vector3.Distance(Patrol.PositionAt(Now), doorway) < radius + 1f && Now - start < 30f && Aborted == null) yield return Frame();
            if (Now - start > 0.05f) Note($"waited {F(Now - start)} s for the guard to be out of earshot of {what}");
        }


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

        IEnumerator SafeWork(Safe safe)
        {
            yield return StepTo(SafeStand, true);
            yield return Bot.Interact(safe.GetComponent<Collider>());
            Assert.IsTrue(safe.IsOpen, "The safe opens by the code: " + Senses.Prompt);
            yield return TakeInReach("jewellery tray");
            yield return TakeInReach("gold bar case");
        }

        IEnumerator TakeInReach(string label)
        {
            foreach (Loot item in Left(label).OrderBy(l => Vector3.Distance(l.transform.position, Bot.Player.EyePosition)).ToList())
                if (InReach(item)) yield return Take(item);
        }

        static List<Loot> Left(string label) =>
            UnityEngine.Object.FindObjectsByType<Loot>(FindObjectsInactive.Exclude).Where(l => l.label == label).ToList();

        // Within the 2.5 m reach and in plain view from the eye (the item itself is what the line meets).
        bool InReach(Loot item)
        {
            Vector3 eye = Bot.Player.EyePosition, centre = item.GetComponent<Collider>().bounds.center;
            if (Vector3.Distance(eye, centre) > 2.35f) return false;
            return !Physics.Linecast(eye, centre, out RaycastHit hit, Sight.Mask, QueryTriggerInteraction.Collide) || hit.collider.gameObject == item.gameObject;
        }
        static IEnumerator Seq(params IEnumerator[] steps)
        {
            foreach (IEnumerator step in steps) yield return step;
        }

        IEnumerator WindowPiece(Door showcase)
        {
            yield return Open(showcase);
            yield return Take("display watch");
        }

        // ---- M6.12: acting on the guidance --------------------------------------------------------------------------

        // Stand points the guidance does not give, the bot's hands in the secure wing and at the doors (from #148).
        static readonly Vector3 KeypadStand = PreparedPlayer.KeypadStand, Stairwell = PreparedPlayer.Stairwell;
        static readonly Vector3 StockroomEast = PreparedPlayer.StockroomEast, SafeStand = PreparedPlayer.SafeStand, TrayStand = PreparedPlayer.TrayStand;
        static readonly Vector3 Threshold = PreparedPlayer.Threshold, BesideTheDoor = PreparedPlayer.BesideTheDoor, FrontOutside = PreparedPlayer.FrontOutside;
        static readonly Vector3 VanStand = PreparedPlayer.VanStand;   // the van is the player's own: public knowledge
        public static readonly string[] HandsOnly = { "KeypadStand", "Stairwell", "StockroomEast", "SafeStand", "TrayStand", "Threshold", "BesideTheDoor", "FrontOutside", "VanStand", "the hop waypoints of the secure wing and the last lap" };

        public readonly List<string> Acted = new List<string>();
        public float PlayedSeconds { get; private set; }
        public readonly Dictionary<LevelPhase, float> PhaseSeconds = new Dictionary<LevelPhase, float>();
        GuidanceLine running;
        Door hideDoor;
        Vector3 hideInside, hideOutside;

        void EnsureAttached()
        {
            if (Bot != null && Bot.Player != null) return;
            GameObject found = GameObject.Find("Player");
            if (found == null || found.GetComponent<FirstPersonController>() == null) return;
            Attach();
        }

        // The whole loop, from the day visit to the drive-off (or `timeout` seconds of game time).
        public IEnumerator Play(float timeout)
        {
            GuidanceLine last = null;
            while (PlayedSeconds < timeout)
            {
                if (Session.Phase == LevelPhase.Night && HeistState.Instance != null && HeistState.Instance.Current == HeistState.Phase.Ended) yield break;
                EnsureAttached();
                GuidanceLine line = Guidance.Instance != null && Guidance.Instance.isActiveAndEnabled ? Guidance.Instance.Current : null;
                if (line != null && line != last && (Bot != null || Session.Phase == LevelPhase.Planning))
                {
                    last = line;
                    IEnumerator skill = Skill(line);
                    Acted.Add($"{Session.Phase} t={F(Now)} {line.RuleId}: {line.Action}{(skill == null ? " (nothing to do)" : "")}");
                    Debug.Log("[DryRun] Guided: acting on " + Acted[Acted.Count - 1]);
                    if (skill != null)
                    {
                        running = line;
                        IEnumerator run = Run(skill, line);
                        while (true)
                        {
                            bool more = run.MoveNext();
                            if (!more) break;
                            yield return run.Current;
                            Count();
                        }

                        running = null;
                        if (Bot != null && Bot.Player != null)
                        {
                            Bot.Input.frame.move = Vector2.zero;
                            Bot.Input.frame.interactHeld = false;
                            Bot.Input.frame.sprint = false;
                        }

                        continue;
                    }
                }

                yield return null;
                Count();
            }
        }

        void Count()
        {
            PlayedSeconds += Time.deltaTime;
            PhaseSeconds[Session.Phase] = (PhaseSeconds.TryGetValue(Session.Phase, out float s) ? s : 0f) + Time.deltaTime;
        }

        // Steps a skill (nested IEnumerators included) and stops it when a danger line comes up or the scene goes.
        IEnumerator Run(IEnumerator skill, GuidanceLine line)
        {
            var stack = new Stack<IEnumerator>();
            stack.Push(skill);
            while (stack.Count > 0)
            {
                if (Session.Phase != LevelPhase.Planning && (Bot == null || Bot.Player == null)) yield break;
                GuidanceLine now = Guidance.Instance != null ? Guidance.Instance.Current : null;
                if (!line.Danger && now != null && now != line && now.Danger)
                {
                    Note($"interrupted by {now.RuleId}");
                    yield break;
                }

                IEnumerator top = stack.Peek();
                if (!top.MoveNext())
                {
                    stack.Pop();
                    continue;
                }

                if (top.Current is IEnumerator nested)
                {
                    stack.Push(nested);
                    continue;
                }

                yield return top.Current;
            }
        }

        IEnumerator Skill(GuidanceLine line)
        {
            GuidanceAction a = line.Action;
            bool night = Session.Phase == LevelPhase.Night;
            switch (a.Verb)
            {
                case GuidanceVerb.LookAround: return LookAround(1);
                case GuidanceVerb.Go: return night ? NightGo(a) : GoTo(a, !line.Danger);
                case GuidanceVerb.Study: return night ? WatchTheLap(a) : StudyIt(a);
                case GuidanceVerb.Tailgate: return TailgateThrough(a);
                case GuidanceVerb.Leave: return ToTheVan();
                case GuidanceVerb.Choose: return Board(m => KindOf(a.IntelId) == IntelKind.Entry ? m.ChooseEntry(a.IntelId) : m.ChooseGetaway(a.IntelId));
                case GuidanceVerb.Toggle: return a.Tool.HasValue ? Board(m => m.ToggleTool(a.Tool.Value)) : null;
                case GuidanceVerb.Start: return Board(m => m.Start());
                case GuidanceVerb.Hold: return HoldLock(a);
                case GuidanceVerb.Use: return UseIt(a);
                case GuidanceVerb.Hide: return night && a.IntelId != null ? HideBeyond(a) : GetLow();
                case GuidanceVerb.Run: return ToTheVan(true);
                default: return null;
            }
        }

        static IntelKind? KindOf(string id) => id != null && Session.Intel.Get(id) != null ? Session.Intel.Get(id).kind : (IntelKind?)null;
        // ---- Day and plan skills -------------------------------------------------------------------------------------

        IEnumerator LookAround(int turns)
        {
            Bot.Input.frame.move = Vector2.zero;
            float yaw = Bot.Player.Yaw;
            for (float turned = 0f; turned < 360f * turns; turned += 80f * Time.deltaTime)
            {
                Bot.Player.SetLook(yaw + turned, 5f);
                yield return null;
            }
        }

        static Vector3 OnMesh(Vector3 point, float radius = 3f) =>
            NavMesh.SamplePosition(point, out NavMeshHit hit, radius, NavMesh.AllAreas) ? hit.position : point;

        IEnumerator GoTo(GuidanceAction a, bool look)
        {
            Vector3? target = a.Point;
            if (!target.HasValue && a.IntelId != null && Session.Intel.Get(a.IntelId) != null) target = Session.Intel.Get(a.IntelId).position;
            if (!target.HasValue) yield break;
            // A customer walks public ways: from the street to the alley by the side passage, not through the shop.
            if (Session.Phase == LevelPhase.Day && Recon.ZoneOf(Bot.Player.transform.position) == ZoneAccess.Public &&
                Recon.ZoneOf(target.Value + Vector3.up * 0.1f) == ZoneAccess.Public && CrossesStaffZone(Bot.Player.transform.position, OnMesh(target.Value)))
                yield return Bot.WalkTo(RoomVolume.Find("Side Passage").anchor, 90f);
            yield return Bot.WalkTo(OnMesh(target.Value), 90f);
            if (Session.Phase == LevelPhase.Day && a.IntelId == HintTable.BackDoor && Recon.ZoneOf(Bot.Player.transform.position) != ZoneAccess.Public)
            {
                yield return TryDoors("Staff Room");
                yield break;
            }

            if (look) yield return LookAround(1);
            // Counting the cameras, he watches each one he can see here through a sweep (a customer may look as long as he likes).
            if (look && Session.Phase == LevelPhase.Day && RoomOf(Bot.Player.transform.position) == "Showroom")
                foreach (IntelRecord camera in Session.Intel.OfKind(IntelKind.Camera).ToList())
                {
                    string name = camera.id.Substring(camera.id.LastIndexOf('/') + 1);
                    if (RoomOf(new Vector3(camera.position.x, Bot.Player.transform.position.y, camera.position.z)) != "Showroom" || (Cameras.TryGetValue(name, out CameraModel m) && m.Ready)) continue;
                    Bot.LookAt(camera.position);
                    yield return WatchCamera(name, 12f, 10f);
                }
        }

        // "Find it": tries the doors near him that are not a way out, nearest first, a step through each, until he
        // stands in the room he was sent to find (its record learned).
        IEnumerator TryDoors(string room)
        {
            Vector3 here = Bot.Player.transform.position;
            var doors = UnityEngine.Object.FindObjectsByType<Door>(FindObjectsInactive.Exclude)
                .Where(d => d.leaf != null && !(d.Lock != null && (d.Lock.oneSided || d.IsLocked)) && PatrolModel.Flat(d.DoorwayCenter, here) < 3f)
                .OrderBy(d => PatrolModel.Flat(d.DoorwayCenter, here)).ToList();
            foreach (Door door in doors)
            {
                yield return Open(door);
                yield return Bot.WalkTo(DoorStand(door, 1.0f, false), 10f);
                for (float t = 0f; t < 1f && Session.Intel.OfKind(IntelKind.Room).All(r => r.room != room); t += Time.deltaTime) yield return null;
                if (Session.Intel.OfKind(IntelKind.Room).Any(r => r.room == room)) yield break;
            }
        }

        // Outside, he keeps to public ways: the side passage joins the street and the alley.
        IEnumerator WalkPublic(Vector3 target)
        {
            if (Recon.ZoneOf(Bot.Player.transform.position) == ZoneAccess.Public && Recon.ZoneOf(target + Vector3.up * 0.1f) == ZoneAccess.Public &&
                CrossesStaffZone(Bot.Player.transform.position, target))
                yield return Bot.WalkTo(RoomVolume.Find("Side Passage").anchor, 90f);
            yield return Bot.WalkTo(target, 90f);
        }

        static bool CrossesStaffZone(Vector3 from, Vector3 to)
        {
            var path = new NavMeshPath();
            if (!NavMesh.SamplePosition(from, out NavMeshHit a, 1f, NavMesh.AllAreas) || !NavMesh.CalculatePath(a.position, to, NavMesh.AllAreas, path)) return false;
            for (int k = 1; k < path.corners.Length; k++)
                for (float s = 0f; s <= 1f; s += 0.1f)
                    if (Recon.ZoneOf(Vector3.Lerp(path.corners[k - 1], path.corners[k], s) + Vector3.up * 0.1f) != ZoneAccess.Public) return true;
            return false;
        }

        // A spot `distance` from a known thing, on the player's side of it if there is one (same room), else the nearest.
        Vector3 StandNear(Vector3 thing, float distance)
        {
            Vector3 me = Bot.Player.transform.position;
            string room = RoomOf(me);
            Vector3 best = me;
            float bestScore = float.MaxValue;
            var path = new NavMeshPath();
            for (int i = 0; i < 24; i++)
            {
                float angle = i * 15f * Mathf.Deg2Rad;
                Vector3 p = thing + new Vector3(Mathf.Sin(angle), 0f, Mathf.Cos(angle)) * distance;
                p.y = me.y;
                if (!NavMesh.SamplePosition(p, out NavMeshHit hit, 0.3f, NavMesh.AllAreas)) continue;
                if (!NavMesh.SamplePosition(me, out NavMeshHit from, 1f, NavMesh.AllAreas)) continue;
                if (!NavMesh.CalculatePath(from.position, hit.position, NavMesh.AllAreas, path) || path.status != NavMeshPathStatus.PathComplete) continue;
                float length = 0f;
                for (int k = 1; k < path.corners.Length; k++) length += Vector3.Distance(path.corners[k - 1], path.corners[k]);
                if (RoomOf(hit.position) != room) continue;   // he studies it from where he is, never through a door
                float score = length;
                if (score < bestScore)
                {
                    bestScore = score;
                    best = hit.position;
                }
            }

            return best;
        }

        IEnumerator StudyIt(GuidanceAction a)
        {
            IntelRecord record = a.IntelId != null ? Session.Intel.Get(a.IntelId) : null;
            if (record == null) yield break;
            if (PatrolModel.Flat(Bot.Player.transform.position, record.position) > 1.9f)
                yield return Bot.WalkTo(StandNear(record.position, 1.6f), 90f);
            yield return Study(record.position, 1.5f);
        }

        // Follows staff through the named door: in the moment it stands open with nobody of the staff in the doorway.
        IEnumerator TailgateThrough(GuidanceAction a)
        {
            IntelRecord record = a.IntelId != null ? Session.Intel.Get(a.IntelId) : null;
            Door door = record != null ? DoorNamed(record.id.Substring("Doors/".Length)) : null;
            if (door == null) yield break;
            float giveUp = Now + 30f;
            while (Now < giveUp)
            {
                Bot.LookAt(door.leaf.bounds.center);
                bool clear = true;
                foreach (Civilian person in UnityEngine.Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude))
                    if (person.role != Civilian.Role.Customer && PatrolModel.Flat(person.transform.position, door.DoorwayCenter) < 0.8f) clear = false;
                if (door.IsOpen && clear) break;
                yield return null;
            }

            if (!door.IsOpen) yield break;
            Note($"tailgate: through {door.name} behind the staff");
            yield return Bot.WalkTo(DoorStand(door, 1.0f, false), 20f);
        }

        IEnumerator ToTheVan(bool run = false)
        {
            Crouch = false;
            Bot.Input.frame.sprint = run;
            if (Recon.ZoneOf(Bot.Player.transform.position) == ZoneAccess.Public && CrossesStaffZone(Bot.Player.transform.position, VanStand))
                yield return Bot.WalkTo(RoomVolume.Find("Side Passage").anchor, 90f);
            yield return Bot.WalkTo(VanStand, 120f);
            Bot.Input.frame.sprint = false;
            yield return Bot.Interact(GameObject.Find("Level/Heist/Getaway Van").GetComponent<Collider>());
        }

        IEnumerator GetLow()
        {
            Bot.Input.frame.move = Vector2.zero;
            Crouch = true;
            yield return Bot.Wait(3f);
        }

        // The plan board through its model, as LoopTests and PreparedPlayer drive it until the ui package's Bot.Click
        // lands; the qa wave switches this one method (TDD 8e.3).
        IEnumerator Board(Func<PlanBoardModel, bool> act)
        {
            GameObject found = GameObject.Find("Player");
            PlanBoard board = found != null ? found.GetComponent<PlanBoard>() : null;
            if (board == null || !board.IsOpen) yield break;
            bool ok = act(board.Model);
            Note($"plan board: {(ok ? "done" : "refused")}");
            yield return null;
        }
        // ---- Night skills: the #148 craft, one per line -----------------------------------------------------------------

        // The outside stand of a door: 0.75 m from its doorway on the side the bot is on.
        Vector3 DoorStand(Door door, float distance, bool mySide = true)
        {
            Vector3 centre = door.DoorwayCenter, here = Bot.Player.transform.position;
            float side = Mathf.Sign(Vector3.Dot(here - centre, door.transform.forward));
            if (!mySide) side = -side;
            Vector3 p = centre + door.transform.forward * side * distance;
            p.y = here.y;
            return OnMesh(p, 0.5f);
        }

        // A stand on the side of an exterior door that is a public outside area (or the other side, inside).
        Vector3 OutsideStand(Door door, float distance)
        {
            Vector3 a1 = DoorStand(door, distance), a2 = DoorStand(door, distance, false);
            string r1 = RoomOf(a1);
            return r1 == "Street" || r1 == "Alley" || r1 == "Side Passage" ? a1 : a2;
        }

        Vector3 InsideStand(Door door, float distance)
        {
            Vector3 a1 = DoorStand(door, distance), a2 = DoorStand(door, distance, false);
            string r1 = RoomOf(a1);
            return r1 == "Street" || r1 == "Alley" || r1 == "Side Passage" ? a2 : a1;
        }

        // The guidance's own reading of the intel (HintTable helpers take a WorldView): a view of nothing but the intel.
        static WorldView Probe() => WorldView.Capture(new DryRun.Tutorial.WorldMemory(), RunStore.For(Session.Intel), 0f);

        static Door DoorOfRecord(string id)
        {
            GameObject found = id != null ? GameObject.Find("Level/" + id) : null;
            return found != null ? found.GetComponent<Door>() : null;
        }

        IEnumerator HoldLock(GuidanceAction a)
        {
            Door door = DoorOfRecord(a.IntelId);
            if (door == null || !door.IsLocked) yield break;
            // The lock is worked from outside.
            Vector3 stand = OutsideStand(door, 0.8f);
            yield return WalkPublic(stand);
            yield return StepTo(stand);
            Bot.LookAt(door.leaf.bounds.center);
            yield return null;
            Bot.Input.frame.interactHeld = true;
            for (float t = 0f; t < 25f && door.IsLocked; t += Time.deltaTime) yield return null;
            Bot.Input.frame.interactHeld = false;
            yield return null;
            Note($"{door.name}: {(door.IsLocked ? "still locked" : "picked")}");
        }

        IEnumerator WatchTheLap(GuidanceAction a)
        {
            Vector3[] route = PlayerSenses.GuardRoute();
            if (route == null || !a.Point.HasValue) yield break;
            yield return WalkPublic(OnMesh(a.Point.Value, 0.5f));
            yield return StepTo(a.Point.Value);
            Bot.LookAt(route[1] + Vector3.up * 1.2f);
            yield return WatchPatrol(150f);
        }

        (float staffInto, float staffOut, float officeInto, float officeOut) Round()
        {
            (float staffInto, float staffOut) = DoorPasses("Staff Door", "Showroom");
            (float officeInto, float officeOut) = DoorPasses("Office Door", "Office");
            return (staffInto, staffOut, officeInto, officeOut);
        }

        IEnumerator NightGo(GuidanceAction a)
        {
            IntelRecord record = a.IntelId != null ? Session.Intel.Get(a.IntelId) : null;
            if (record != null && record.kind == IntelKind.Entry && RoomOf(Bot.Player.transform.position) != "Corridor") return GoIn(DoorOfRecord(record.id));
            if (a.IntelId == HintTable.OfficeDoor) return OfficeAndSecureWing();
            return GoTo(a, false);
        }

        // In by the entry while the guard is through the staff door on the shop floor (#148: 2.5 s after he passed).
        IEnumerator GoIn(Door back)
        {
            if (back == null || Patrol == null || !Patrol.Ready || Aborted != null) yield break;
            var round = Round();
            // Past the shop windows only while he is off the shop floor (just after he went back up the corridor).
            if (RoomOf(Bot.Player.transform.position) == "Street")
            {
                float leave = Patrol.Next(Now, round.staffOut + 0.5f);
                Window($"entry: leaving the street at t={F(leave)}, once he is off the shop floor");
                yield return Until(leave);
            }

            float entry = Patrol.Next(Now + 12f, round.staffInto + 2.5f);
            Window($"entry: in at t={F(entry)} while he is on the shop floor");
            yield return Bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            Vector3 outside = OutsideStand(back, 0.75f);
            yield return Bot.WalkTo(outside);
            yield return Until(entry);
            yield return Open(back);
            yield return Bot.WalkTo(InsideStand(back, 0.65f));
            yield return Shut(back);
            // In, he looks round the room he stepped into; then the rest of what the line said: the code, the
            // corridor camera from under its bracket, off his round before he is back up the corridor.
            float yaw = Bot.Player.Yaw;
            for (float turned = 0f; turned < 200f && HintTable.Keypad(Probe()) == null; turned += 90f * Time.deltaTime)
            {
                Bot.Player.SetLook(yaw + turned, 5f);
                yield return null;
            }

            IntelRecord keypad = HintTable.Keypad(Probe());
            if (keypad == null || !PlayerSenses.KnowsAlarmCode()) yield break;
            yield return UseIt(new GuidanceAction(GuidanceVerb.Use, keypad.id));
            Vector3? under = HintTable.UnderBracket(Session.Intel.Get(HintTable.CorridorCamera), 0.4f);
            if (under.HasValue) yield return HideBeyond(new GuidanceAction(GuidanceVerb.Hide, null, under));
        }

        IEnumerator UseIt(GuidanceAction a)
        {
            IntelRecord record = a.IntelId != null ? Session.Intel.Get(a.IntelId) : null;
            if (record == null) yield break;
            switch (record.kind)
            {
                case IntelKind.Panel:
                    yield return Bot.WalkTo(KeypadStand);
                    yield return StepTo(KeypadStand);
                    Collider keypad = GameObject.Find("Level/" + record.id).GetComponent<Collider>();
                    Bot.LookAt(keypad.bounds.center);
                    yield return null;
                    yield return Bot.Interact(keypad);
                    Window($"keypad: '{Senses.Prompt}', beeping {Senses.KeypadBeeping}");
                    // A glance down the corridor he is about to work in: its doors.
                    yield return Study(Bot.Player.EyePosition + Vector3.back * 6f + Vector3.down * 0.4f, 0.8f);
                    yield break;
                case IntelKind.KeyCard:
                case IntelKind.Guard:
                    yield return LiftTheCard(a.Point ?? PreparedPlayer.LiftSpot);
                    yield break;
                case IntelKind.Door:
                    if (record.id == HintTable.StrongRoomDoor) yield return StrongRoomWork();
                    yield break;
                case IntelKind.Loot:
                    yield return LastLap();
                    yield break;
                default:
                    Collider handle = GameObject.Find("Level/" + record.id)?.GetComponent<Collider>();
                    if (handle == null) yield break;
                    yield return Bot.WalkTo(StandNear(record.position, 1.2f));
                    yield return Bot.Interact(handle);
                    yield break;
            }
        }
        // Under the corridor camera's bracket (the line's point), its sweep read, into the stairwell before he is back.
        IEnumerator HideBeyond(GuidanceAction a)
        {
            if (Patrol == null || !Patrol.Ready || Aborted != null) yield break;
            Door back = DoorNamed("Back Door"), stair = DoorNamed("Stair Door"), office = DoorNamed("Office Door");
            Door workshop = DoorNamed("Workshop Door"), stockroom = DoorNamed("Stockroom Door"), strong = DoorNamed("Strong Room Door");
            Door front = DoorNamed("Front Door");
            Door showcase = GameObject.Find("Level/Ground/Props/Window East/Showcase East").GetComponent<Door>();
            var (staffInto, staffOut, officeInto, officeOut) = Round();
            Vector3 under = a.Point ?? PreparedPlayer.UnderCorridorCamera;
            float upTheCorridor = Patrol.Next(Now, staffOut);
            // Off his round: a door near the bracket to a room none of the rota's points is in (not a way out), the one
            // farthest on average from his stops (he must not hear it open when the bot comes out).
            hideDoor = null;
            float best = float.MinValue;
            var roundRooms = new HashSet<string>(PlayerSenses.GuardRoute().Select(p => RoomOf(p)));
            foreach (Door door in UnityEngine.Object.FindObjectsByType<Door>(FindObjectsInactive.Exclude))
            {
                if (door.Lock != null && door.Lock.oneSided) continue;
                float d = PatrolModel.Flat(door.DoorwayCenter, under);
                if (d >= 4f) continue;
                float score = PlayerSenses.GuardRoute().Sum(p => PatrolModel.Flat(p, door.DoorwayCenter));
                Vector3 far = door.DoorwayCenter + door.transform.forward * 0.8f, near = door.DoorwayCenter - door.transform.forward * 0.8f;
                far.y = near.y = Bot.Player.transform.position.y;
                string farRoom = RoomOf(far), nearRoom = RoomOf(near);
                string other = farRoom == "Corridor" ? nearRoom : nearRoom == "Corridor" ? farRoom : null;
                if (other == null || roundRooms.Contains(other) || score <= best) continue;
                best = score;
                hideDoor = door;
                hideInside = OnMesh(farRoom == "Corridor" ? near : far, 0.5f);
                hideOutside = OnMesh(farRoom == "Corridor" ? far : near, 0.5f);
            }

            if (hideDoor == null)
            {
                Abort("no room off his round near the corridor camera");
                yield break;
            }

            Note($"hiding place off his round: behind {hideDoor.name}");
            yield return Bot.WalkTo(OnMesh(under, 0.5f));
            yield return WatchCamera(Corridor, Mathf.Max(2f, upTheCorridor - Now - 5f), 10f);
            if (Aborted != null) yield break;
            yield return Open(hideDoor);
            yield return Bot.WalkTo(hideInside);
            yield return Shut(hideDoor);
            Window($"stairwell: hidden {F(upTheCorridor - Now)} s before the guard comes back up the corridor");
        }

        // Out of the stairwell during his office stop, under the bracket at the line's point, the card from behind.
        IEnumerator LiftTheCard(Vector3 liftSpot)
        {
            if (Patrol == null || !Patrol.Ready || Aborted != null) yield break;
            Door back = DoorNamed("Back Door"), stair = DoorNamed("Stair Door"), office = DoorNamed("Office Door");
            Door workshop = DoorNamed("Workshop Door"), stockroom = DoorNamed("Stockroom Door"), strong = DoorNamed("Strong Room Door");
            Door front = DoorNamed("Front Door");
            Door showcase = GameObject.Find("Level/Ground/Props/Window East/Showcase East").GetComponent<Door>();
            var (staffInto, staffOut, officeInto, officeOut) = Round();
            Leg("night: the stairwell to the lift spot");
            float out1 = Patrol.Next(Now, officeInto + 1.2f);
            float officeLeave = Patrol.Next(out1, officeOut);
            Window($"lift setup: out of the stairwell at t={F(out1)}, {F(officeLeave - out1)} s before he comes out of the office");
            yield return Until(out1);
            yield return Quiet(hideDoor.DoorwayCenter, hideDoor.name);
            yield return Open(hideDoor);
            Crouch = true;
            yield return Bot.WalkTo(hideOutside);
            yield return Shut(hideDoor);
            yield return Bot.WalkTo(OnMesh(liftSpot, 0.5f));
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
        }

        // His office (the safe code note), the workshop and the stockroom by card while he is down on the shop floor.
        IEnumerator OfficeAndSecureWing()
        {
            if (Patrol == null || !Patrol.Ready || Aborted != null) yield break;
            Door back = DoorNamed("Back Door"), stair = DoorNamed("Stair Door"), office = DoorNamed("Office Door");
            Door workshop = DoorNamed("Workshop Door"), stockroom = DoorNamed("Stockroom Door"), strong = DoorNamed("Strong Room Door");
            Door front = DoorNamed("Front Door");
            Door showcase = GameObject.Find("Level/Ground/Props/Window East/Showcase East").GetComponent<Door>();
            var (staffInto, staffOut, officeInto, officeOut) = Round();
            Leg("night: the office (safe code note), the workshop, the stockroom");
            float floorUntil = Patrol.Next(Now, staffOut) - 1.2f;
            string[] corridorCamera = { Corridor };
            yield return Quiet(office.DoorwayCenter, "the office door");
            yield return Hop("to the office", corridorCamera, true, floorUntil,
                new Stop(new Vector3(4.0f, 0f, 11.75f), 0.25f, () => Open(office)),
                new Stop(new Vector3(2.6f, 0f, 10.85f)));
            if (Aborted != null) yield break;
            yield return Bot.Interact(GameObject.Find("Level/Pickups/Safe Code Note").GetComponent<Collider>());
            Note($"read the safe code note from {V(Bot.Player.transform.position)}");
            Assert.IsTrue(Inventory.Of(Bot.Player).KnowsSafeCode, "Read the safe code note");
            yield return Quiet(workshop.DoorwayCenter, "the workshop door");
            yield return Hop("office to the workshop", corridorCamera, true, floorUntil,
                new Stop(new Vector3(4.2f, 0f, 11.5f), 0.15f, () => Shut(office)),
                new Stop(new Vector3(4.6f, 0f, 8.6f), 0.25f, () => Open(workshop)),
                new Stop(new Vector3(6.3f, 0f, 8.3f)));
            if (Aborted != null) yield break;
            yield return Shut(workshop);
            Crouch = false;
            yield return Quiet(stockroom.DoorwayCenter, "the stockroom door");
            // The stockroom door opens into the workshop: pulled from beside its latch, clear of the leaf (batch 02 refit).
            yield return Bot.WalkTo(new Vector3(9.3f, 0f, 9.0f));
            yield return Open(stockroom);
            yield return Bot.WalkTo(new Vector3(8.35f, 0f, 10.1f));
            yield return Shut(stockroom);
            Window($"secure wing: in the stockroom {F(floorUntil + 1.2f - Now)} s before the guard comes back up the corridor");
        }

        // The stockroom shelf, the strong room camera read through its door, the safe and the trays.
        IEnumerator StrongRoomWork()
        {
            if (Patrol == null || !Patrol.Ready || Aborted != null) yield break;
            Door back = DoorNamed("Back Door"), stair = DoorNamed("Stair Door"), office = DoorNamed("Office Door");
            Door workshop = DoorNamed("Workshop Door"), stockroom = DoorNamed("Stockroom Door"), strong = DoorNamed("Strong Room Door");
            Door front = DoorNamed("Front Door");
            Door showcase = GameObject.Find("Level/Ground/Props/Window East/Showcase East").GetComponent<Door>();
            var (staffInto, staffOut, officeInto, officeOut) = Round();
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
                new Stop(new Vector3(8.75f, 0f, 11.45f)),
                new Stop(SafeStand, 0.6f, () => SafeWork(safe)));
            if (Aborted != null) yield break;
            if (Left("jewellery tray").Count > 0)
            {
                yield return Hop("to the trays from the west", strongCamera, true, Now + 30f,
                    new Stop(TrayStand, 0.5f, () => Seq(StepTo(TrayStand, true), TakeInReach("jewellery tray"), TakeInReach("gold bar case"))));
                if (Aborted != null) yield break;
                Assert.AreEqual(0, Left("jewellery tray").Count, "Every tray taken");
            }

            if (Left("gold bar case").Count > 0)
            {
                yield return Hop("to the gold bar case", strongCamera, true, Now + 30f,
                    new Stop(new Vector3(7.75f, 0f, 12.6f), 0.15f, () => Take("gold bar case")));
                if (Aborted != null) yield break;
            }

            yield return Hop("back out of the strong room", strongCamera, true, Now + 30f,
                new Stop(new Vector3(8.75f, 0f, 11.45f)),
                new Stop(StockroomEast, 0.15f, () => Shut(strong)));
            if (Aborted != null) yield break;

            // 7. The last two pieces lie where the guard looks every lap: the cash box (his office stop) and the window
            //    piece (the shop floor). The cash box while he is on the shop floor, out by the back door; the window
            //    piece from the street through the front door once he has gone back up the corridor; then the van.
        }

        // The two pieces on his round, last and in one lap: the cash box, out the back, the window piece, the van.
        IEnumerator LastLap()
        {
            if (Patrol == null || !Patrol.Ready || Aborted != null) yield break;
            Door back = DoorNamed("Back Door"), stair = DoorNamed("Stair Door"), office = DoorNamed("Office Door");
            Door workshop = DoorNamed("Workshop Door"), stockroom = DoorNamed("Stockroom Door"), strong = DoorNamed("Strong Room Door");
            Door front = DoorNamed("Front Door");
            Door showcase = GameObject.Find("Level/Ground/Props/Window East/Showcase East").GetComponent<Door>();
            var (staffInto, staffOut, officeInto, officeOut) = Round();
            Leg("night: the stockroom to the workshop door while he walks down to the shop floor");
            string[] corridorCamera = { Corridor };
            float leaveStock = Patrol.Next(Now, officeOut + 0.5f);
            Window($"stockroom: waiting {F(leaveStock - Now)} s for the guard to leave his office");
            yield return Until(leaveStock);
            yield return Quiet(stockroom.DoorwayCenter, "the stockroom door");
            Crouch = false;
            yield return Open(stockroom);
            yield return Bot.WalkTo(new Vector3(8.35f, 0f, 9.0f));
            yield return Shut(stockroom);
            yield return Bot.WalkTo(new Vector3(6.7f, 0f, 8.3f));
            float go = Patrol.Next(Now, staffInto + 0.3f);
            Window($"workshop: waiting {F(go - Now)} s for the guard to pass the staff door to the shop floor");
            yield return Until(go);
            float floorUntil = Patrol.Next(Now, staffOut) - 1.2f;
            yield return Quiet(workshop.DoorwayCenter, "the workshop door");
            yield return Open(workshop);
            Leg("night: the cash box, out by the back door");
            yield return Hop("workshop to the office", corridorCamera, true, floorUntil,
                new Stop(new Vector3(4.4f, 0f, 8.75f), 0.15f, () => Shut(workshop)),
                new Stop(new Vector3(4.0f, 0f, 11.75f), 0.25f, () => Open(office)),
                new Stop(new Vector3(2.0f, 0f, 11.3f), 0.15f, () => Take("cash box")));
            if (Aborted != null) yield break;
            float missedAt = Patrol.Next(Now, officeInto);
            Window($"cash box: taken at t={F(Now)}; he would miss it at t={F(missedAt)}");
            yield return Hop("office to the back door", corridorCamera, true, floorUntil,
                new Stop(new Vector3(4.2f, 0f, 11.5f), 0.15f, () => Shut(office)),
                new Stop(new Vector3(4.9f, 0f, 12.85f), 0.25f, () => Open(back)),
                new Stop(new Vector3(4.4f, 0f, 15.1f), 0.15f, () => Shut(back)));
            if (Aborted != null) yield break;

            Leg("night: round to the front door, the window piece");
            Crouch = false;
            Vector3 passage = RoomVolume.Find("Side Passage").anchor;
            float sprintRadius = 9f + 1.5f * Senses.Load;
            bool sprint = OutOfEarshot(Bot.Player.transform.position, new[] { new Stop(passage), new Stop(FrontOutside) }, Now, 6f, sprintRadius);
            Note($"round the side {(sprint ? "at a sprint" : "at a walk")} (footsteps {F(sprintRadius)} m)");
            Bot.Input.frame.sprint = sprint;
            yield return Bot.WalkTo(passage);
            yield return Bot.WalkTo(FrontOutside);
            Bot.Input.frame.sprint = false;
            // He is off the shop floor from just after he passes the staff door going up until he comes back down.
            float floorFree = staffOut + 1.6f, floorLength = Patrol.Lap - ((floorFree - staffInto) % Patrol.Lap + Patrol.Lap) % Patrol.Lap;
            float sinceFree = ((Patrol.Phase(Now) - floorFree) % Patrol.Lap + Patrol.Lap) % Patrol.Lap;
            float inAt = sinceFree < floorLength - 10f ? Now : Patrol.Next(Now, floorFree);
            Window($"front door: in at t={F(inAt)}, once he is back up the corridor; {F(missedAt - inAt)} s before he would miss the cash box");
            if (inAt + 10f > missedAt)
            {
                Abort($"no time for the window piece before the cash box is missed (in at t={F(inAt)}, missed at t={F(missedAt)})");
                yield break;
            }

            yield return Until(inAt);
            yield return Open(front);
            yield return StepTo(Threshold);
            yield return Resync(Showroom, 0.4f);
            if (Aborted != null) yield break;
            yield return StepTo(BesideTheDoor);
            string[] showroomCamera = { Showroom };
            yield return Hop("the window piece", showroomCamera, true, missedAt - 4f,
                new Stop(new Vector3(5.0f, 0f, 0.9f)),
                new Stop(new Vector3(5.6f, 0f, 2.35f)),
                new Stop(new Vector3(6.75f, 0f, 2.45f), 0.4f, () => WindowPiece(showcase)),
                new Stop(new Vector3(5.0f, 0f, 0.9f)),
                new Stop(new Vector3(5.0f, 0f, -1.2f)));
            if (Aborted != null) yield break;
            Leg("night: to the van");
            Crouch = false;
            yield return Bot.WalkTo(VanStand);
            Window($"getaway: driving off with {Senses.Take} at t={F(Now)}, {F(missedAt - Now)} s before the guard would miss the cash box");
            yield return Bot.Interact(GameObject.Find("Level/Heist/Getaway Van").GetComponent<Collider>());
            Leg(null);
        }
    }
}
