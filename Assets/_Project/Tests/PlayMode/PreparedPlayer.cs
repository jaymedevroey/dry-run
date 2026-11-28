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

        // What an act at a stop (a door, a pick-up) takes on top of the hold a hop plans for it, by stance: the settle of
        // StepTo and the swing of a leaf. It starts from StepTo's own settle (0.3 s standing up again, 0.04 s staying
        // down) and grows with every hop he times against its plan, so later hops plan from what he measured.
        readonly float[] actExtra = { 0.06f, 0.4f };   // [0] at a crouch, [1] on foot

        // How far the execution of a hop may drift from its plan (a frame of reaction, a step of steering) with the
        // camera still not filling: every candidate start is also checked this much early and this much late.
        // At its plan a hop keeps the meter under half; that much early or late, under JitterPeak (0.3 short of the alarm).
        const float HopJitter = 0.2f, JitterPeak = 0.7f;
        static readonly float[] Shifts = { 0f, -HopJitter, HopJitter };

        // The stops of a hop as he plans them: each act held for as long as he has measured acts to take.
        List<Stop> Padded(IEnumerable<Stop> stops, bool crouching) =>
            stops.Select(s => s.act != null ? new Stop(s.at, s.hold + actExtra[crouching ? 0 : 1], s.act) : s).ToList();

        // The pace a load leaves him (GDD 8: a bag takes 12%; the HUD shows it), for a piece he does not carry yet.
        static float PaceAt(float load) => Mathf.Max(0.4f, 1f - 0.12f * load);

        // A hop whose acts take that much longer or shorter than he has timed acts to take: a plan made minutes ahead
        // has to hold either way (the showcase is opened once a night; nothing times it beforehand).
        static readonly float[] ActSlack = { 0f, -0.15f, 0.15f };
        static Stop[] Held(Stop[] stops, float longer) =>
            stops.Select(s => s.act != null ? new Stop(s.at, Mathf.Max(0f, s.hold + longer), s.act) : s).ToArray();

        // How long a hop takes him without any wait, by the plan: the NavMesh path at his pace and the measured acts.
        float HopTime(Vector3 from, IList<Stop> stops, bool crouching)
        {
            float speed = (crouching ? Bot.Player.crouchSpeed : Bot.Player.walkSpeed) * Inventory.Of(Bot.Player).SpeedMultiplier;
            Peak(null, from, Padded(stops, crouching), speed, crouching, 0f, out float duration);
            return duration;
        }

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
            // Where no clear stand is in reach (the stairwell landing), or he is a shuffle inside the sweep (he stopped
            // a step short of his stand), he pulls where he is and the leaf moves him back, as it does any player.
            if (!door.IsOpen && door.OpensTowards(Bot.Player.transform.position) && InSweep(door, Bot.Player.transform.position, 0.2f) &&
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

        static bool InSweep(Door door, Vector3 at, float shuffle = 0f)
        {
            Vector3 p = door.transform.InverseTransformPoint(at);
            return p.z < BodyClear && p.x > -BodyClear && new Vector2(p.x, p.z).magnitude < door.LeafReach + BodyClear - shuffle;
        }

        // Where a player stands to pull a door: the nearest floor clear of the leaf's sweep, beside the latch or straight
        // back from the doorway; null where neither is on the floor. `throughIt`: the stand that makes the shorter walk
        // from where he is to the doorway (a door he walks up to), not the nearest (a door he already stands at).
        // The stand is the walkable point itself: a point 5 cm off the walkable floor is one his body cannot reach, and
        // stepping to it cost him 4 s against the strong room wall (measured 26-11-2026).
        static Vector3? PullStand(Door door, Vector3 from, bool throughIt = false)
        {
            float r = door.LeafReach + BodyClear + 0.05f;
            Vector3? best = null;
            float bestWalk = float.MaxValue;
            foreach (Vector3 local in new[] { new Vector3(r, 0f, -0.35f), new Vector3(0.6f, 0f, -Mathf.Sqrt(r * r - 0.36f)) })
            {
                Vector3 at = door.transform.TransformPoint(local);
                if (!NavMesh.SamplePosition(at, out NavMeshHit hit, 0.15f, NavMesh.AllAreas) || PatrolModel.Flat(hit.position, at) >= 0.1f) continue;
                var stand = new Vector3(hit.position.x, hit.position.y + 0.03f, hit.position.z);
                float walk = PatrolModel.Flat(stand, from) + (throughIt ? PatrolModel.Flat(stand, door.DoorwayCenter) : 0f);
                if (walk >= bestWalk) continue;
                best = stand;
                bestWalk = walk;
            }

            return best;
        }

        // Where he walks to for a door on his way: its pull stand where it opens towards him (he does not walk into
        // the leaf's sweep and step back out of it), otherwise the stand the route names.
        Vector3 StandAt(Door door, Vector3 otherwise) =>
            !door.IsOpen && door.OpensTowards(otherwise) && PullStand(door, Bot.Player.transform.position, true) is Vector3 stand ? stand : otherwise;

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

        // meter0: the HUD meter when he plans (a camera that saw him a moment ago has not let go yet). shift: the camera's
        // clock against his, for the jitter check. peakFrom: a meter still falling from before he sets off is not a peak
        // of this hop; a rise while he waits is. Without a camera it only times the hop.
        float Peak(CameraModel camera, Vector3 from, IList<Stop> stops, float speed, bool crouching, float start, out float duration,
            float meter0 = 0f, float shift = 0f, float peakFrom = float.NegativeInfinity)
        {
            var path = new NavMeshPath();
            float t = start, meter = meter0, peak = 0f;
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
                    bool seen = false;
                    if (camera != null && camera.Sees(p, crouching, t + shift, out float distance))
                    {
                        seen = true;
                        float seconds = Mathf.Lerp(0.4f, 2.5f, Mathf.InverseLerp(2f, camera.Range, distance)) * (crouching ? 1.6f : 1f);
                        meter = Mathf.Min(1f, meter + dt / seconds);
                    }
                    else meter = Mathf.Max(0f, meter - 0.5f * dt);

                    if (seen || t >= peakFrom) peak = Mathf.Max(peak, meter);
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
            float meter0 = Senses.Awareness;
            HopPlan plan = PlanHop(models, from, stops, Now, latest, meter0, Senses.Load);
            if (!plan.Ok)
            {
                Abort($"{label}: no gap in the sweep of {camera} before t={F(latest)} (lowest expected meter: crouched {F(plan.BestCrouched)}, on foot {F(plan.BestOnFoot)}; starts tried: {plan.Seen} seen, {plan.SeenEarlyOrLate} seen if {F(HopJitter)} s early or late, {plan.TooLate} over too late, {plan.Heard} within the guard's earshot)");
                yield break;
            }

            float start = plan.Start, peak = plan.Peak, peakJitter = plan.PeakJitter, duration = plan.Duration;
            bool stance = plan.Crouch;
            Window($"{label}: past {camera} {(stance ? "at a crouch" : "on foot")}, waited {F(start - Now)} s, hop {F(duration)} s, expected meter peak {F(peak)}, {F(peakJitter)} {F(HopJitter)} s early or late (HUD meter {F(meter0)} when planned), {F(latest - start - duration)} s to spare");
            trace = new List<Vector4>();
            foreach (CameraModel model in models)
            {
                float speedUsed = (stance ? Bot.Player.crouchSpeed : Bot.Player.walkSpeed) * Inventory.Of(Bot.Player).SpeedMultiplier;
                var planned = new List<Stop> { new Stop(from, start - Now) };
                planned.AddRange(Padded(stops, stance));
                Peak(model, from, planned, speedUsed, stance, Now, out _, meter0);
            }

            trace = trace.Where(r => r.z >= start).ToList();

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

            // He times his own acts: what the hop took over or under its plan is shared out over its acts, for the next plans.
            int acts = stops.Count(x => x.act != null);
            float overrun = Now - start - duration;
            if (acts > 0 && Mathf.Abs(overrun) > 0.02f)
            {
                int k = stance ? 0 : 1;
                actExtra[k] = Mathf.Max(0.02f, actExtra[k] + overrun / acts);
                Note($"{label}: {F(overrun)} s against the plan in {acts} act(s); an act {(stance ? "at a crouch" : "on foot")} is now planned {F(actExtra[k])} s over its hold");
            }
        }

        sealed class HopPlan
        {
            public float Start = -1f, Duration, Peak = 1f, PeakJitter = 1f, BestCrouched = 9f, BestOnFoot = 9f;
            public int Seen, SeenEarlyOrLate, TooLate, Heard;
            public bool Crouch;
            public bool Ok => Start >= 0f;
            public float End => Start + Duration;
        }

        // The first hop from `from` that sets off at `earliest` or later (he stands there until then): by the plan every
        // camera's meter stays under half, HopJitter early or late under JitterPeak; it is over by `latest`; on foot its
        // footsteps stay out of the guard's earshot (at a crouch it is silent). Of the two stances, the one over first.
        // meter0 is the HUD meter at `earliest`; speedScale slows his pace for a load he does not carry yet.
        HopPlan PlanHop(List<CameraModel> models, Vector3 from, IList<Stop> stops, float earliest, float latest, float meter0, float load,
            float speedScale = 1f)
        {
            var plan = new HopPlan();
            for (float s = earliest; s + 0.5f < latest && !plan.Ok; s += 0.1f)
            {
                foreach (bool crouch in new[] { false, true })
                {
                    float speed = (crouch ? Bot.Player.crouchSpeed : Bot.Player.walkSpeed) * Inventory.Of(Bot.Player).SpeedMultiplier * speedScale;
                    float p = 0f, pj = 0f, d = 0f;
                    // The wait at the start counts too: standing where he is until he sets off.
                    var withWait = new List<Stop> { new Stop(from, s - earliest) };
                    withWait.AddRange(Padded(stops, crouch));
                    foreach (CameraModel model in models)
                    foreach (float shift in Shifts)
                    {
                        float m = Peak(model, from, withWait, speed, crouch, earliest, out float timed, meter0, shift, s);
                        if (shift == 0f)
                        {
                            p = Mathf.Max(p, m);
                            d = timed;
                        }
                        else pj = Mathf.Max(pj, m);
                    }

                    d -= s - earliest;
                    if (crouch) plan.BestCrouched = Mathf.Min(plan.BestCrouched, p);
                    else plan.BestOnFoot = Mathf.Min(plan.BestOnFoot, p);
                    if (p >= 0.5f) plan.Seen++;
                    else if (pj >= JitterPeak) plan.SeenEarlyOrLate++;
                    else if (s + d > latest) plan.TooLate++;
                    if (p >= 0.5f || pj >= JitterPeak || s + d > latest) continue;
                    if (!crouch && !OutOfEarshot(from, stops, s, d, 3.5f + 1.5f * load))
                    {
                        plan.Heard++;
                        continue;
                    }

                    if (plan.Ok && s + d >= plan.End) continue;
                    plan.Start = s;
                    plan.Duration = d;
                    plan.Peak = p;
                    plan.PeakJitter = pj;
                    plan.Crouch = crouch;
                }
            }

            return plan;
        }

        // When the model has the guard out of earshot of a door (GDD 5: 3 m), from `from` on; what Quiet waits for.
        float QuietAt(float from, Vector3 doorway, float radius = 3f)
        {
            float t = from;
            while (Vector3.Distance(Patrol.PositionAt(t), doorway) < radius + 1f && t - from < 30f) t += 0.02f;
            return t;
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
            // The showroom camera turns behind the same glass: its sweep is known from the day, its phase of this night
            // is read from the beam while he stands here anyway.
            CameraModel shop = Cameras.TryGetValue(Showroom, out CameraModel fromTheDay) && fromTheDay.Ready ? fromTheDay : null;
            if (shop != null) shop.ClearSamples();
            while (Now < end && Aborted == null)
            {
                if (shop != null && Senses.CameraAim(Showroom, out float shopYaw, out _)) shop.Sample(Now, shopYaw);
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
                    if (shop != null)
                    {
                        int sightings = shop.Samples;
                        float over = shop.SampledFor;
                        showroomRead = sightings >= 20 && shop.ResyncPhase();
                        Note($"camera {Showroom}: {(showroomRead ? "phase read through the shop window" : "not read from the street")}, {sightings} sightings over {F(over)} s, error {F(shop.FitError)} deg");
                    }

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

            // The two doors on the corridor's east and west side, in passing (the round goes through both).
            yield return Study(DoorNamed("Workshop Door").leaf.bounds.center, 0.7f);
            if (Recon.Instance.Current != Recon.State.Warned) yield return Study(DoorNamed("Office Door").leaf.bounds.center, 0.7f);
            // Up the corridor to the staff room, under the corridor camera, and its board.
            Leg("day: the staff room board");
            yield return Bot.WalkTo(new Vector3(4.3f, 0f, 12.9f));
            Door staffRoomDoor = DoorNamed("Staff Room Door");
            yield return Open(staffRoomDoor);
            yield return Bot.WalkTo(new Vector3(2.2f, 0f, 13.35f));
            yield return Study(Subject("Ground/Props/Notice Board/Rota").Focus, 1f);
            yield return Study(Subject("Security/Alarm/Closing Checklist").Focus, 1f);
            Note($"recon state {Recon.Instance.Current}, rota {(PlayerSenses.GuardRoute() != null ? "read" : "not read")}, checklist {(PlayerSenses.KnowsAlarmCode() ? "read" : "not read")}");

            // Out by the back door, which opens by hand from inside, to the alley: a public place again.
            Leg("day: out by the back door, the alley, the van");
            yield return Bot.WalkTo(new Vector3(3.9f, 0f, 13.0f));
            Transform corridorCamera = GameObject.Find("Level/Security/" + Corridor).GetComponent<SecurityCamera>().head;
            yield return Study(corridorCamera.position, 0.8f);
            Door back = DoorNamed("Back Door");
            yield return Bot.WalkTo(StandAt(back, new Vector3(4.4f, 0f, 13.3f)));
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

        public static readonly Vector3 Vantage = new Vector3(4f, 0f, -2.75f);
        public static readonly Vector3 BackOutside = new Vector3(4.4f, 0f, 14.75f);
        public static readonly Vector3 KeypadStand = new Vector3(4.75f, 0f, 13.3f);
        public static readonly Vector3 UnderCorridorCamera = new Vector3(4.6f, 0f, 13.4f);
        public static readonly Vector3 Stairwell = new Vector3(6.0f, 0f, 13.3f);
        public static readonly Vector3 LiftSpot = new Vector3(4.4f, 0f, 12.25f);
        public static readonly Vector3 StockroomEast = new Vector3(9.1f, 0f, 10.9f);
        public static readonly Vector3 SafeStand = new Vector3(9.5f, 0f, 12.3f);   // the corner under the camera's bracket
        // In front of the open safe's opening, just south of its open leaf (batch 05: the trays are on the middle shelf,
        // the stand is gone), 0.9 m from the strong room camera's bracket: crouched, below its cone. At (8.4, 13.0),
        // 1.2 m out, the camera read him at 0.57 and no way back out of the strong room was left (measured 28-11-2026).
        public static readonly Vector3 TrayStand = new Vector3(8.68f, 0f, 13.12f);
        public static readonly Vector3 FrontOutside = new Vector3(5.0f, 0f, -0.85f);
        public static readonly Vector3 Threshold = new Vector3(4.7f, 0f, -0.6f);
        // East of the doorway, in the shadow of the pier between the door and the east shop window (at z -0.6 the pier
        // hides x 5.19 to 5.90 from the showroom camera), where the leaf, which opens into the street and stands west of
        // the doorway, has swung past. 0.45 m nearer the threshold than the stand at x 6.0 it replaces: the front door
        // took him 2.58 s instead of 2.90 s (measured 26-11-2026).
        public static readonly Vector3 BesideTheDoor = new Vector3(5.55f, 0f, -0.6f);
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

        // The cash box leg: how many laps ahead he plans it, the time its plan must leave over before he comes back up the
        // corridor, the slack each estimate of the plan ahead gets, and the time to open a door at a crouch.
        const int LapsAhead = 6;
        const float FinalSpare = 1f, PlanTolerance = 0.3f, DoorTime = 0.3f;

        // The walk from the workshop door through the stockroom door, timed the first time he makes it.
        float workshopCrossing = 3f;

        // The walk from the back door round the side to the front door, timed on his way to the shop window, and the
        // pace he made it at; the front door (pulled open, the camera read again from the threshold, back beside the
        // doorway), which he cannot rehearse while the panel is set.
        float roundTheSide = 9f, roundAtPace = 1f;
        const float FrontDoorTime = 3.4f;

        // The showroom camera's phase of this night, read through the shop window while he times the guard.
        bool showroomRead;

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

            // 2. Round to the street: the front door's lock too (the window piece goes out that way), then the shop
            //    window, which shows the guard at his second stop.
            Leg("night: picking the front door");
            float roundFrom = Now;
            yield return Bot.WalkTo(RoomVolume.Find("Side Passage").anchor);
            yield return Bot.WalkTo(FrontOutside);
            roundTheSide = Now - roundFrom;
            roundAtPace = Inventory.Of(Bot.Player).SpeedMultiplier;
            yield return StepTo(FrontOutside);
            yield return Bot.Hold(front.leaf, 14.2f);
            Assert.IsFalse(front.IsLocked, "14 s with the pick did not open the front door's lock");

            Leg("night: timing the guard through the shop window");
            yield return Bot.WalkTo(Vantage);
            yield return StepTo(Vantage);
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
            yield return StepTo(KeypadStand);
            Collider keypad = GameObject.Find("Level/Security/Alarm/Keypad").GetComponent<Collider>();
            Bot.LookAt(keypad.bounds.center);
            yield return null;
            Note($"at the keypad: '{Senses.Prompt}'");
            yield return Bot.Interact(keypad);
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
            // The doors he opens on his way stand open when he passes them, whatever they are when he plans.
            Cam(Corridor).OpenLeaves.Add(office.leaf);
            Cam(Corridor).OpenLeaves.Add(workshop.leaf);
            Cam(Showroom).OpenLeaves.Add(front.leaf);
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
            float crossFrom = Now;
            // The stockroom door opens into the workshop: pulled from beside its latch, clear of the leaf (batch 02 refit).
            yield return Bot.WalkTo(new Vector3(9.3f, 0f, 9.0f));
            yield return Open(stockroom);
            yield return Bot.WalkTo(new Vector3(8.35f, 0f, 10.1f));
            yield return Shut(stockroom);
            workshopCrossing = Now - crossFrom;
            Window($"secure wing: in the stockroom {F(floorUntil + 1.2f - Now)} s before the guard comes back up the corridor");

            // 6. The stockroom shelf, then the strong room under its camera.
            Leg("night: the stockroom shelf");
            yield return Bot.WalkTo(new Vector3(7.7f, 0f, 10.5f));
            yield return Take("watch box");
            yield return Take("watch box");

            Leg("night: the strong room camera, the safe");
            Crouch = true;
            // The strong room door opens into the stockroom: pulled from its stand, then the view through the doorway.
            yield return Bot.WalkTo(StandAt(strong, StockroomEast));
            yield return Quiet(strong.DoorwayCenter, "the strong room door");
            yield return Open(strong);
            yield return Bot.WalkTo(StockroomEast);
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
            Leg("night: the stockroom to the workshop door while he walks down to the shop floor");
            // The workshop door opens into the workshop: he waits for it clear of the leaf's sweep (batch 02 refit).
            Vector3 workshopStand = new Vector3(6.7f, 0f, 8.3f);
            // The office door opens into the corridor: coming up from the workshop door he pulls it from across the
            // corridor, straight back from the doorway, not from beside its latch beyond it (0.5 m more to walk).
            Vector3 workshopDoorStand = new Vector3(4.4f, 0f, 8.75f);
            Vector3 officeStand = PullStand(office, workshopDoorStand, true) ?? new Vector3(4.0f, 0f, 11.75f);
            Stop[] toCashBox =
            {
                new Stop(workshopDoorStand, 0.15f, () => Shut(workshop)),
                new Stop(officeStand, 0.25f, () => Open(office)),
                new Stop(new Vector3(2.0f, 0f, 11.3f), 0.15f, () => Take("cash box")),
            };
            Stop[] toBackDoor =
            {
                new Stop(new Vector3(4.2f, 0f, 11.5f), 0.15f, () => Shut(office)),
                new Stop(new Vector3(4.9f, 0f, 12.85f), 0.25f, () => Open(back)),
                new Stop(new Vector3(4.4f, 0f, 15.1f), 0.15f, () => Shut(back)),
            };

            // The cash box and the back door go in one stay of his on the shop floor: from just after he passes the staff
            // door going down (floorOpen) to just before he comes back up (floorClose), past the corridor camera twice.
            // Where the camera's gaps fall in that stay moves from lap to lap (a 9 s sweep against his lap), so he plans
            // the coming laps from his two models and takes the first in which both hops fit with FinalSpare left over,
            // waiting for it in the stockroom, which is not on the round. Planned for one lap only, the leg had 0.2 s to
            // spare on some laps and none on others: a rebuild that moved the lap by two frames turned it red.
            float floorOpen = staffInto + 0.3f, floorClose = staffOut - 1.2f;
            float floorSpan = Patrol.Span(floorOpen, floorClose);
            var corridorModels = new List<CameraModel> { Cam(Corridor) };
            // The window piece is the third crossing of the same lap: round the side at the pace his load leaves him,
            // in by the front door once the guard is back up the corridor, past the showroom camera and out before the
            // cash box is missed. He read that camera through the shop window, so the lap he picks is one in which
            // all three crossings fit; picked on the corridor alone, the lap left the showroom to chance (the last hop
            // found no gap on the level with one-way doors, 26-11-2026).
            Vector3 passage = RoomVolume.Find("Side Passage").anchor;
            Vector3 frontStand = PullStand(front, passage, true) ?? FrontOutside;
            float floorFree = staffOut + 1.6f, floorLength = Patrol.Span(floorFree, staffInto);
            var showroomModels = new List<CameraModel> { Cam(Showroom) };
            Stop[] windowPiece =
            {
                new Stop(new Vector3(5.0f, 0f, 0.9f)),
                new Stop(new Vector3(5.6f, 0f, 2.35f)),
                new Stop(new Vector3(6.75f, 0f, 2.45f), 0.4f, () => WindowPiece(showcase)),
                new Stop(new Vector3(5.0f, 0f, 0.9f)),
                new Stop(new Vector3(5.0f, 0f, -1.2f)),
            };
            int chosen = -1;
            float bestSpare = float.NegativeInfinity, leaveStock = 0f;
            string lapPlans = "";
            for (int k = 0; k < LapsAhead && chosen < 0; k++)
            {
                float leave = Patrol.Next(Now, officeOut + 0.5f) + k * Patrol.Lap;
                float arrive = QuietAt(leave, stockroom.DoorwayCenter) + workshopCrossing + PlanTolerance;
                float goAt = Patrol.Since(arrive, floorOpen) < floorSpan ? arrive : Patrol.Next(arrive, floorOpen);
                float until = Patrol.Next(goAt, staffOut) - 1.2f;
                float earliest = QuietAt(goAt, workshop.DoorwayCenter) + DoorTime + PlanTolerance;
                HopPlan first = PlanHop(corridorModels, workshopStand, toCashBox, earliest, until, 0f, Senses.Load);
                HopPlan second = first.Ok ? PlanHop(corridorModels, toCashBox[toCashBox.Length - 1].at, toBackDoor, first.End + PlanTolerance, until, 0f, Senses.Load + 0.25f, 0.95f) : null;
                float spare = second != null && second.Ok ? until - second.End : float.NegativeInfinity;
                HopPlan third = null;
                if (second != null && second.Ok && showroomRead)
                {
                    // With the cash box on him; the hop has to be there whether the showcase takes him a moment more or less.
                    float missed = Patrol.Next(first.End, officeInto), loaded = Senses.Load + 0.125f;
                    float atFront = second.End + roundTheSide * roundAtPace / PaceAt(loaded) + PlanTolerance;
                    float goIn = Patrol.Since(atFront, floorFree) < floorLength - 10f ? atFront : Patrol.Next(atFront, floorFree);
                    foreach (float longer in ActSlack)
                    {
                        HopPlan held = PlanHop(showroomModels, BesideTheDoor, Held(windowPiece, longer), goIn + FrontDoorTime + PlanTolerance, missed - 4f, 0f, loaded,
                            PaceAt(loaded) / PaceAt(Senses.Load));
                        if (third == null || !held.Ok || (third.Ok && held.End > third.End)) third = held;
                        if (!held.Ok) break;
                    }

                    spare = third.Ok ? Mathf.Min(spare, missed - 4f - third.End) : float.NegativeInfinity;
                }

                lapPlans += $" | lap {k}: out at t={F(leave)}, {(spare > float.NegativeInfinity ? F(spare) + " s to spare" : !first.Ok ? "no gap for the cash box" : !second.Ok ? "no gap for the back door" : "no gap for the window piece")}";
                if (spare > bestSpare)
                {
                    bestSpare = spare;
                    leaveStock = leave;
                }

                if (spare >= FinalSpare) chosen = k;
            }

            Window($"stockroom: the cash box leg planned over {LapsAhead} laps{lapPlans}");
            if (bestSpare < 0f)
            {
                Abort($"no lap in the next {LapsAhead} leaves time for the cash box and the back door in his stay on the shop floor{(showroomRead ? " and for the window piece before the cash box is missed" : "")}");
                yield break;
            }

            Window($"stockroom: waiting {F(leaveStock - Now)} s ({(chosen >= 0 ? "lap " + chosen : "the best lap, under " + F(FinalSpare) + " s")}), {F(bestSpare)} s to spare by the plan");
            yield return Until(leaveStock);
            yield return Quiet(stockroom.DoorwayCenter, "the stockroom door");
            Crouch = false;
            yield return Open(stockroom);
            yield return Bot.WalkTo(new Vector3(8.35f, 0f, 9.0f));
            yield return Shut(stockroom);
            yield return Bot.WalkTo(workshopStand);

            // At the workshop door any moment of his stay on the floor will do that still leaves the two hops their time.
            float need = HopTime(Bot.Player.transform.position, toCashBox, true) + HopTime(toCashBox[toCashBox.Length - 1].at, toBackDoor, true);
            float into = Patrol.Since(Now, floorOpen);
            float go = into <= floorSpan - need ? Now : Patrol.Next(Now, floorOpen);
            float guardInWorkshop = Patrol.Next(Now, workshopInto);
            Window($"workshop: the shop floor is clear for {F(floorSpan)} s of the lap, the cash box and the back door take {F(need)} s of it without a wait; {F(into)} s into it now, going at t={F(go)} ({F(go - Now)} s from now)");
            if (go >= guardInWorkshop - 2f)
            {
                Abort($"missed the shop floor window by {F(into - (floorSpan - need))} s: the next one comes after he walks into the workshop at t={F(guardInWorkshop)}");
                yield break;
            }

            yield return Until(go);
            floorUntil = Patrol.Next(Now, staffOut) - 1.2f;
            yield return Quiet(workshop.DoorwayCenter, "the workshop door");
            yield return Open(workshop);
            Leg("night: the cash box, out by the back door");
            yield return Hop("workshop to the office", corridorCamera, true, floorUntil, toCashBox);
            if (Aborted != null) yield break;
            float missedAt = Patrol.Next(Now, officeInto);
            Window($"cash box: taken at t={F(Now)}; he would miss it at t={F(missedAt)}");
            yield return Hop("office to the back door", corridorCamera, true, floorUntil, toBackDoor);
            if (Aborted != null) yield break;

            Leg("night: round to the front door, the window piece");
            Crouch = false;
            float sprintRadius = 9f + 1.5f * Senses.Load;
            bool sprint = OutOfEarshot(Bot.Player.transform.position, new[] { new Stop(passage), new Stop(frontStand) }, Now, 6f, sprintRadius);
            Note($"round the side {(sprint ? "at a sprint" : "at a walk")} (footsteps {F(sprintRadius)} m)");
            Bot.Input.frame.sprint = sprint;
            float roundStart = Now;
            yield return Bot.WalkTo(passage);
            // The front door opens into the street: he walks up to where he pulls it from, beside its latch.
            yield return Bot.WalkTo(frontStand);
            Bot.Input.frame.sprint = false;
            Note($"round the side in {F(Now - roundStart)} s; the plan had {F(roundTheSide * roundAtPace / PaceAt(Senses.Load))} s");
            // He is off the shop floor from just after he passes the staff door going up until he comes back down.
            float sinceFree = Patrol.Since(Now, floorFree);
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
            Note($"front door: open, the camera read, beside the doorway {F(Now - inAt)} s after going in; the plan had {F(FrontDoorTime)} s");
            yield return Hop("the window piece", showroomCamera, true, missedAt - 4f, windowPiece);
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
    }
}