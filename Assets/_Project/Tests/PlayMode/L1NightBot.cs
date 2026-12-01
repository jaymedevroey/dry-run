using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;

namespace DryRun.Tests
{
    // The smallest prepared player for L1's night: it walks a fixed route crouched, and it may wait. What it waits on is
    // the real world as the old bot read it: the guard's room (his round is on the rota) and each camera's sweep, which
    // runs from the scene load (SecurityCamera), so where a cone will be is known ahead. It never switches anything off.
    // Every wait, the time and the tightest margins go to the log and to the report.
    public sealed class L1NightBot
    {
        // The guard's lap measured on L1 (2026-12-01): 62.6 s; from entering the upper hall at the top of the stairs to
        // entering the stairwell again on his way down, 26.6 s.
        public const float UpWindow = 26.6f;
        public float Speed = 1.45f;                  // planned crouched speed: 1.6 m/s less turning (less with a load)

        public readonly Bot Bot;
        public readonly FirstPersonController Player;
        public readonly Guard Guard;
        public readonly SecurityCamera[] Cameras;
        public readonly L1RunWatch Watch;
        public readonly List<string> Waits = new List<string>();
        public float LongestWait;
        public string LongestWaitWhat;

        public L1NightBot()
        {
            Player = GameObject.Find("Player").GetComponent<FirstPersonController>();
            Bot = new Bot(Player);
            // By day there is no night guard and no watch: the bot walks, looks and times the cameras.
            GameObject guard = GameObject.Find("Level/Security/Guard");
            Guard = guard != null ? guard.GetComponent<Guard>() : null;
            Cameras = UnityEngine.Object.FindObjectsByType<SecurityCamera>(FindObjectsInactive.Exclude);
            if (Guard != null) Watch = L1RunWatch.Begin(this);
            Bot.Input.frame.crouch = true;
        }

        public static float Now => Time.timeSinceLevelLoad;
        public static string F(float v) => v.ToString("0.0", CultureInfo.InvariantCulture);

        public static T At<T>(string path) where T : Component
        {
            GameObject found = GameObject.Find(path);
            Assert.IsNotNull(found, path);
            T c = found.GetComponent<T>();
            Assert.IsNotNull(c, $"{path} has no {typeof(T).Name}");
            return c;
        }

        public void Note(string line) => Debug.Log($"[DryRun] L1 night bot: t={F(Now)} {line}");

        // ---- waiting ----------------------------------------------------------------------------------------------

        public IEnumerator WaitUntil(Func<bool> condition, string what, float max = 150f)
        {
            float start = Now;
            while (!condition())
            {
                Assert.Less(Now - start, max, $"Waited more than {max} s for {what}");
                if (Session.Phase == LevelPhase.Night)
                    Assert.IsNull(HeistState.Instance.Kind, "Alarm while waiting for " + what + ": " + HeistState.Instance.AlarmReason);
                else if (Recon.Instance != null)
                    Assert.AreEqual(Recon.State.Visiting, Recon.Instance.Current, $"The day visit while waiting for {what}: {Recon.Instance.LastWitness}");
                yield return null;
            }

            Record(what, Now - start);
        }

        public IEnumerator WaitUntilTime(float time, string what)
        {
            float start = Now;
            while (Now < time) yield return null;
            Record(what, Now - start);
        }

        void Record(string what, float seconds)
        {
            if (seconds < 0.05f) return;
            Waits.Add($"{what} {F(seconds)} s");
            Note($"waited {F(seconds)} s for {what}");
            if (seconds > LongestWait)
            {
                LongestWait = seconds;
                LongestWaitWhat = what;
            }
        }

        // The guard has just come up the stairs into the upper hall: the ground floor and the stairwell are free of him
        // for the next UpWindow seconds.
        public IEnumerator GuardGoesUp(string what) =>
            WaitUntil(() => Watch.GuardRoom == "Upper Hall" && Watch.CameUpAt >= 0f && Now - Watch.CameUpAt < 1f,
                "the guard to go upstairs (" + what + ")");

        // The guard has just gone from the showroom into the back hall and shut the staff door behind him: the
        // showroom is free of him until he comes down again.
        public IEnumerator GuardLeavesShowroom(Door staff) =>
            WaitUntil(() => Watch.GuardRoom == "Back Hall" && Watch.IntoHallAt >= 0f && Now - Watch.IntoHallAt < 3f && !staff.IsOpen && !staff.IsMoving,
                "the guard to leave the showroom");

        public float WindowLeft => Watch.CameUpAt < 0f ? 0f : Watch.CameUpAt + UpWindow - Now;

        public void InWindow(string what, float needed)
        {
            Note($"{what}: {F(WindowLeft)} s of the guard's upstairs window left, {F(needed)} s needed");
            Assert.Greater(WindowLeft, needed, $"{what}: the guard's upstairs window is too short");
        }

        // ---- moving and acting ----------------------------------------------------------------------------------

        public IEnumerator Walk(Vector3 to, float timeout = 40f) => Bot.WalkTo(to, timeout);

        // By day the shop floor is full of people who stop where they like: a step blocked by one of them is waited out
        // (a second at a time, sidestepping) instead of failing the walk.
        public IEnumerator PatientWalk(Vector3 target, float timeout = 90f)
        {
            Assert.IsTrue(UnityEngine.AI.NavMesh.SamplePosition(target, out UnityEngine.AI.NavMeshHit goal, 1f, UnityEngine.AI.NavMesh.AllAreas), $"Target {target} is not on the NavMesh");
            var path = new UnityEngine.AI.NavMeshPath();
            float start = Now, anchorTime = Now;
            Vector3 anchor = Player.transform.position;
            int side = 1;
            while (true)
            {
                Vector3 p = Player.transform.position;
                Vector3 flat = goal.position - p;
                flat.y = 0f;
                if (flat.magnitude < 0.3f && Mathf.Abs(p.y - goal.position.y) < 0.6f) break;
                Assert.Less(Now - start, timeout, $"Patient walk to {target} took too long, at {p} in {Bot.Room}");
                UnityEngine.AI.NavMesh.SamplePosition(p, out UnityEngine.AI.NavMeshHit here, 1f, UnityEngine.AI.NavMesh.AllAreas);
                UnityEngine.AI.NavMesh.CalculatePath(here.position, goal.position, UnityEngine.AI.NavMesh.AllAreas, path);
                Vector3 aim = path.corners.Length > 1 ? path.corners[1] : goal.position;
                Vector3 to = aim - p;
                to.y = 0f;
                float yaw = Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg;
                if (Now - anchorTime > 1.5f)
                {
                    if ((p - anchor).magnitude < 0.25f)
                    {
                        // Blocked: step aside for a moment, then try again.
                        Player.SetLook(yaw + 90f * side, 0f);
                        Bot.Input.frame.move = Vector2.up;
                        for (float s = 0f; s < 0.4f; s += Time.deltaTime) yield return null;
                        Bot.Input.frame.move = Vector2.zero;
                        for (float s = 0f; s < 1f; s += Time.deltaTime) yield return null;
                        side = -side;
                    }

                    anchor = Player.transform.position;
                    anchorTime = Now;
                    continue;
                }

                if (Physics.Linecast(p + Vector3.up, aim + Vector3.up, out RaycastHit hit, ~(1 << PlayerFactory.PlayerLayer), QueryTriggerInteraction.Ignore) && hit.distance < 1.6f)
                {
                    Door door = hit.collider.GetComponentInParent<Door>();
                    if (door != null && !door.IsOpen && !door.IsMoving)
                    {
                        Bot.LookAt(door.leaf.bounds.center);
                        Bot.Input.frame.interact = true;
                        yield return null;
                        continue;
                    }
                }

                Player.SetLook(yaw, 0f);
                Bot.Input.frame.move = Vector2.up;
                yield return null;
            }

            Bot.Input.frame.move = Vector2.zero;
            yield return null;
        }

        public IEnumerator Walk(IList<Leg> legs)
        {
            foreach (Leg leg in legs)
            {
                yield return Bot.WalkTo(leg.To, 40f);
                if (leg.Stay > 0f) yield return Bot.Wait(leg.Stay);
            }
        }

        public IEnumerator Open(Door door)
        {
            Assert.IsFalse(door.IsLocked && !door.Lock.OpensWithCard(Inventory.Of(Player).KeyLevel), door.name + " is still locked");
            if (door.IsOpen) yield break;
            yield return Bot.Interact(door.leaf);
            yield return Bot.Wait(0.45f);
            Assert.IsTrue(door.IsOpen, $"{door.name} did not open from {Player.transform.position}");
        }

        public IEnumerator Close(Door door)
        {
            if (!door.IsOpen) yield break;
            yield return Bot.Interact(door.leaf);
            yield return Bot.Wait(0.45f);
            Assert.IsFalse(door.IsOpen, $"{door.name} did not close from {Player.transform.position}");
        }

        public IEnumerator Pick(Door door)
        {
            float seconds = door.Lock.SecondsWith(Inventory.Of(Player).Equipped) + 0.3f;
            Assert.Greater(seconds, 0.3f, door.name + ": the lock pick cannot open it");
            float start = Now;
            yield return Bot.Hold(door.leaf, seconds);
            Assert.IsFalse(door.IsLocked, door.name + " was not picked");
            Note($"picked {door.name} in {F(Now - start)} s");
        }

        // Aims at the thing and presses interact; fails unless that thing is what the bot aims at.
        public IEnumerator Use(Component thing)
        {
            Collider handle = thing.GetComponentInChildren<Collider>(true);
            Bot.Input.frame.move = Vector2.zero;
            yield return null;
            Bot.LookAt(handle.bounds.center);
            yield return null;
            Assert.IsTrue(Aims(thing), $"Aiming at {thing.name} from {Player.transform.position} finds {Current()}");
            Bot.Input.frame.interact = true;
            yield return null;
            yield return null;
        }

        string Current()
        {
            var c = Player.GetComponent<Interactor>().Current as Component;
            return c != null ? c.name : "nothing";
        }

        bool Aims(Component thing)
        {
            var current = Player.GetComponent<Interactor>().Current as Component;
            return current != null && (current.transform == thing.transform || current.transform.IsChildOf(thing.transform) ||
                                       thing.transform.IsChildOf(current.transform));
        }

        // Through a traversal (a window, a grille): from the end nearest the bot, its padlock picked first if it holds.
        public IEnumerator Climb(TraversalLink link)
        {
            TraversalEnd end = null;
            foreach (TraversalEnd e in UnityEngine.Object.FindObjectsByType<TraversalEnd>(FindObjectsInactive.Exclude))
                if (e.link == link && (end == null || Vector3.Distance(e.transform.position, Player.transform.position) < Vector3.Distance(end.transform.position, Player.transform.position)))
                    end = e;
            Assert.IsNotNull(end, "No end of " + link.name);
            Collider handle = end.GetComponentInChildren<Collider>(true);
            Lock barrier = link.BarrierFacing(Player.transform.position);
            if (barrier != null && barrier.IsLocked && !barrier.OpensFromInside(Player.transform.position))
            {
                float seconds = barrier.SecondsWith(Inventory.Of(Player).Equipped) + 0.3f;
                Assert.Greater(seconds, 0.3f, barrier.Id + ": the lock pick cannot open it");
                yield return Bot.Hold(handle, seconds);
                Assert.IsFalse(barrier.IsLocked, barrier.Id + " was not picked");
                Note($"picked {barrier.Id}");
            }

            float start = Now;
            yield return Bot.Use(handle);
            Note($"through {link.name} in {F(Now - start)} s, now in {Bot.Room}");
        }

        // A crouched stand in the room from which the interact ray reaches the thing, nearest to the given point.
        public static Vector3 StandFor(Component thing, Vector3 near, string room)
        {
            Collider handle = thing.GetComponentInChildren<Collider>(true);
            Vector3 aim = handle.bounds.center;
            var mask = ~(1 << PlayerFactory.PlayerLayer);
            Vector3 best = Vector3.positiveInfinity;
            float bestD = float.MaxValue;
            for (float x = -2.2f; x <= 2.2f; x += 0.1f)
            for (float z = -2.2f; z <= 2.2f; z += 0.1f)
            {
                Vector3 feet = new Vector3(aim.x + x, near.y, aim.z + z);
                if (room != null && RoomVolume.At(feet + Vector3.up * 0.3f)?.roomName != room) continue;
                if (!UnityEngine.AI.NavMesh.SamplePosition(feet, out UnityEngine.AI.NavMeshHit hit, 0.3f, UnityEngine.AI.NavMesh.AllAreas)) continue;
                if (Mathf.Abs(hit.position.x - feet.x) > 0.06f || Mathf.Abs(hit.position.z - feet.z) > 0.06f) continue;
                Vector3 eye = hit.position + Vector3.up * 0.95f;
                if (Vector3.Distance(eye, aim) > 2.3f) continue;
                if (Physics.CheckCapsule(hit.position + Vector3.up * 0.35f, hit.position + Vector3.up * 0.8f, 0.3f, mask, QueryTriggerInteraction.Ignore)) continue;
                if (!Physics.Raycast(eye, aim - eye, out RaycastHit ray, 2.5f, mask, QueryTriggerInteraction.Collide)) continue;
                Transform got = ray.collider.transform;
                if (!(got == thing.transform || got.IsChildOf(thing.transform))) continue;
                float d = Vector3.Distance(hit.position, near);
                if (d < bestD) { bestD = d; best = hit.position; }
            }

            Assert.Less(bestD, float.MaxValue, $"No stand in {room} reaches {thing.name}");
            return best;
        }

        // ---- the cameras ahead -----------------------------------------------------------------------------------

        public readonly struct Leg
        {
            public readonly Vector3 To;
            public readonly float Stay;
            public Leg(Vector3 to, float stay = 0f) { To = to; Stay = stay; }
        }

        public static Leg To(Vector3 p, float stay = 0f) => new Leg(p, stay);
        public static Leg To(float x, float y, float z, float stay = 0f) => new Leg(new Vector3(x, y, z), stay);

        static bool Sees(SecurityCamera camera, Vector3 feet, float time, out float distance)
        {
            float yaw = camera.baseYaw + Mathf.Sin(time * 2f * Mathf.PI / camera.period) * camera.sweep;
            Vector3 forward = Quaternion.Euler(camera.pitch, yaw, 0f) * Vector3.forward;
            Vector3 chest = feet + Vector3.up * 0.55f;
            distance = Vector3.Distance(camera.head.position, chest);
            return Sight.CanSeePoint(camera.head.position, forward, camera.fov, camera.range, chest) ||
                   Sight.CanSeePoint(camera.head.position, forward, camera.fov, camera.range, feet + Vector3.up * 0.95f);
        }

        // The highest meter any camera would reach if the bot stayed where it is until the start and then walked the
        // legs crouched, with the given doors open. A point counts as seen if a cone is on it a quarter second either side.
        public float Peak(Vector3 from, IList<Leg> legs, float start, Door[] open, out string who)
        {
            var colliders = new List<Collider>();
            foreach (Door d in open)
                if (d != null && !d.IsOpen && d.leaf.enabled) { colliders.Add(d.leaf); d.leaf.enabled = false; }
            try
            {
                float peak = 0f;
                who = null;
                if (!HeistState.Instance.PowerOn) return 0f;
                foreach (SecurityCamera camera in Cameras)
                {
                    const float dt = 0.05f;
                    float meter = camera.Meter, t = start;
                    Vector3 p = from;
                    for (float w = Now; w < start; w += dt) meter = Step(camera, p, w, meter, dt);
                    foreach (Leg leg in legs)
                    {
                        while ((p - leg.To).sqrMagnitude > 1e-4f)
                        {
                            p = Vector3.MoveTowards(p, leg.To, Speed * dt);
                            meter = Step(camera, p, t, meter, dt);
                            t += dt;
                            if (meter > peak) { peak = meter; who = camera.name; }
                        }

                        for (float s = 0f; s < leg.Stay; s += dt)
                        {
                            meter = Step(camera, p, t, meter, dt);
                            t += dt;
                            if (meter > peak) { peak = meter; who = camera.name; }
                        }
                    }
                }

                return peak;
            }
            finally
            {
                foreach (Collider c in colliders) c.enabled = true;
            }
        }

        static float Step(SecurityCamera camera, Vector3 p, float t, float meter, float dt)
        {
            float distance;
            bool seen = Sees(camera, p, t - 0.25f, out distance) || Sees(camera, p, t, out distance) || Sees(camera, p, t + 0.25f, out distance);
            if (!seen) return Mathf.Max(0f, meter - 0.5f * dt);
            float fill = Mathf.Lerp(0.4f, 2.5f, Mathf.InverseLerp(2f, camera.range, distance)) * 1.6f;
            return Mathf.Min(1f, meter + dt / fill);
        }

        public float Duration(Vector3 from, IList<Leg> legs)
        {
            float d = 0f;
            Vector3 p = from;
            foreach (Leg leg in legs)
            {
                d += Vector3.Distance(p, leg.To) / Speed + leg.Stay;
                p = leg.To;
            }

            return d;
        }

        // Waits for the first start, within the next camera period and a half, at which no camera's meter would pass
        // 0.3; failing that, for the start with the lowest peak.
        public IEnumerator Timed(string what, IList<Leg> legs, params Door[] open)
        {
            float start = Plan(what, legs, open, out _);
            yield return WaitUntilTime(start, what);
        }

        public float Plan(string what, IList<Leg> legs, Door[] open, out float best)
        {
            Vector3 from = Player.transform.position;
            best = float.MaxValue;
            float bestStart = Now;
            string bestWho = null;
            for (float s = Now + 0.1f; s < Now + 14f; s += 0.1f)
            {
                float peak = Peak(from, legs, s, open, out string who);
                if (peak < best - 1e-3f) { best = peak; bestStart = s; bestWho = who; }
                if (peak <= 0.3f) break;
            }

            Note($"{what}: planned start in {F(bestStart - Now)} s, {F(Duration(from, legs))} s long, predicted peak meter {best:0.00} ({bestWho ?? "no camera"})");
            return bestStart;
        }
    }

    // Test-side record of the night: every alarm, the guard's rooms, the peak of every watcher's meter, the tightest
    // margins. The bot reads only GuardRoom and CameUpAt: the guard's room, as a player sees him go.
    public sealed class L1RunWatch : MonoBehaviour
    {
        public readonly List<string> Alarms = new List<string>();
        public string GuardRoom;
        public float CameUpAt = -1f;
        public float IntoHallAt = -1f;
        public string StairsFrom;
        public readonly List<string> GuardAlerts = new List<string>();
        public readonly Dictionary<string, float> Peaks = new Dictionary<string, float>();
        public readonly Dictionary<string, string> PeakWhere = new Dictionary<string, string>();
        public float CameraMarginSeconds = float.MaxValue;
        public string CameraMarginWhere;
        public float GuardClosest = float.MaxValue;
        public string GuardClosestWhere;
        L1NightBot bot;
        Guard.State lastState;

        public static L1RunWatch Begin(L1NightBot bot)
        {
            var watch = new GameObject("L1 Run Watch").AddComponent<L1RunWatch>();
            watch.bot = bot;
            HeistState.Instance.AlarmRaised += (kind, reason) =>
            {
                watch.Alarms.Add($"t={L1NightBot.F(Time.timeSinceLevelLoad)} {kind}: {reason}");
                Transform eye = bot.Guard.eye != null ? bot.Guard.eye : bot.Guard.transform;
                Debug.Log($"[DryRun] L1 night watch: ALARM {reason}; guard eye {eye.position} forward {eye.forward} state {bot.Guard.Current}");
                foreach (Door d in FindObjectsByType<Door>(FindObjectsInactive.Exclude))
                    if (d.IsOpen) Debug.Log($"[DryRun] L1 night watch: open door {d.name}");
                foreach (Lock l in FindObjectsByType<Lock>(FindObjectsInactive.Exclude))
                    if (l.WasForced) Debug.Log($"[DryRun] L1 night watch: forced lock {l.Id}");
                foreach (Loot loot in FindObjectsByType<Loot>(FindObjectsInactive.Include))
                {
                    if (loot.gameObject.activeInHierarchy) continue;
                    Vector3 anchor = loot.transform.position + Vector3.up * 0.1f;
                    bool blocked = Physics.Linecast(eye.position, anchor, out RaycastHit hit, Sight.WatcherMask, QueryTriggerInteraction.Ignore);
                    Debug.Log($"[DryRun] L1 night watch: taken {loot.label} at {loot.transform.position}: line from the guard's eye {(blocked ? "blocked by " + hit.collider.name + " at " + hit.point : "CLEAR")}");
                }
            };
            watch.GuardRoom = RoomVolume.At(bot.Guard.transform.position + Vector3.up * 0.5f)?.roomName;
            foreach (Door door in FindObjectsByType<Door>(FindObjectsInactive.Exclude))
                door.Changed += (d, open) =>
                {
                    float guardTo = Vector3.Distance(bot.Guard.transform.position, d.DoorwayCenter);
                    float botTo = Vector3.Distance(bot.Player.transform.position, d.DoorwayCenter);
                    Debug.Log($"[DryRun] L1 night watch: t={L1NightBot.F(Time.timeSinceLevelLoad)} {d.name} {(open ? "opens" : "closes")} (guard {L1NightBot.F(guardTo)} m, {bot.Guard.Current}; bot {L1NightBot.F(botTo)} m)");
                };
            return watch;
        }

        void Update()
        {
            if (bot == null || HeistState.Instance == null || HeistState.Instance.Current == HeistState.Phase.Ended) return;
            Vector3 me = bot.Player.transform.position;
            string where = $"t={L1NightBot.F(Time.timeSinceLevelLoad)} at ({L1NightBot.F(me.x)}, {L1NightBot.F(me.y)}, {L1NightBot.F(me.z)}) in {bot.Bot.Room}";

            string room = RoomVolume.At(bot.Guard.transform.position + Vector3.up * 0.5f)?.roomName;
            if (room != GuardRoom)
            {
                // His round: up from the back hall. Back from a repair in the basement he goes up and on to wherever
                // his round had got to, which may be straight down again: that is no window.
                if (room == "Stairwell") StairsFrom = GuardRoom;
                if (room == "Upper Hall" && GuardRoom == "Stairwell" && StairsFrom == "Back Hall") CameUpAt = Time.timeSinceLevelLoad;
                if (room == "Back Hall" && GuardRoom == "Showroom") IntoHallAt = Time.timeSinceLevelLoad;
                Debug.Log($"[DryRun] L1 night watch: t={L1NightBot.F(Time.timeSinceLevelLoad)} guard {GuardRoom} -> {room} ({bot.Guard.Current}); bot in {bot.Bot.Room}");
                GuardRoom = room;
            }

            if (bot.Guard.Current != lastState)
            {
                Debug.Log($"[DryRun] L1 night watch: t={L1NightBot.F(Time.timeSinceLevelLoad)} guard {lastState} -> {bot.Guard.Current} at {bot.Guard.transform.position}");
                if (bot.Guard.Current != Guard.State.Patrol && bot.Guard.Current != Guard.State.RestorePower)
                    GuardAlerts.Add($"t={L1NightBot.F(Time.timeSinceLevelLoad)} {bot.Guard.Current} at {bot.Guard.transform.position}");
                lastState = bot.Guard.Current;
            }

            Peak("Guard", bot.Guard.Meter, where);
            foreach (SecurityCamera camera in bot.Cameras)
            {
                Peak(camera.name, camera.Meter, where);
                if (camera.Meter <= 0f) continue;
                Vector3 chest = me + Vector3.up * (bot.Player.IsCrouching ? 0.55f : 0.95f);
                float d = Vector3.Distance(camera.head.position, chest);
                float fill = Mathf.Lerp(0.4f, 2.5f, Mathf.InverseLerp(2f, camera.range, d)) * (bot.Player.IsCrouching ? 1.6f : 1f);
                float margin = (1f - camera.Meter) * fill;
                if (margin < CameraMarginSeconds)
                {
                    CameraMarginSeconds = margin;
                    CameraMarginWhere = $"{camera.name} {where}";
                }
            }

            // The guard: the closest he came with nothing solid between his eye and the bot.
            Vector3 eye = bot.Guard.eye != null ? bot.Guard.eye.position : bot.Guard.transform.position + Vector3.up * 1.6f;
            Vector3 chestNow = me + Vector3.up * 0.55f;
            float gd = Vector3.Distance(eye, chestNow);
            if (gd < GuardClosest && !Physics.Linecast(eye, chestNow, Sight.WatcherMask, QueryTriggerInteraction.Ignore))
            {
                GuardClosest = gd;
                GuardClosestWhere = $"{where}, guard in {room}";
            }
        }

        void Peak(string who, float meter, string where)
        {
            if (Peaks.TryGetValue(who, out float known) && known >= meter) return;
            Peaks[who] = meter;
            PeakWhere[who] = where;
        }

        public void Report(string route, float total)
        {
            var lines = new List<string>
            {
                $"{route}: total {L1NightBot.F(total)} s, {bot.Waits.Count} waits, longest {L1NightBot.F(bot.LongestWait)} s ({bot.LongestWaitWhat})",
                $"{route}: tightest camera margin {(CameraMarginSeconds == float.MaxValue ? "never in a cone" : CameraMarginSeconds.ToString("0.00", CultureInfo.InvariantCulture) + " s (" + CameraMarginWhere + ")")}",
                $"{route}: guard closest clear line {(GuardClosest == float.MaxValue ? "never" : L1NightBot.F(GuardClosest) + " m (" + GuardClosestWhere + ")")}",
            };
            foreach (var pair in Peaks) lines.Add($"{route}: peak meter {pair.Key} {pair.Value:0.00} {PeakWhere[pair.Key]}");
            foreach (string a in Alarms) lines.Add($"{route}: ALARM {a}");
            foreach (string w in bot.Waits) lines.Add($"{route}: wait {w}");
            foreach (string line in lines) Debug.Log("[DryRun] L1 prepared " + line);
        }
    }
}
