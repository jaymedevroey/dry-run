using System.Collections.Generic;
using DryRun.Heist;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Tests
{
    // M4.16: what the prepared-run bot works out for itself. A patrol from the rota's route and its own sightings of
    // the guard; a camera sweep from the day's sweep ends and its own readings of the camera's aim. Nothing here
    // reads the scene's guard or camera; positions come from PlayerSenses, geometry from the NavMesh and the walls a
    // player can see.
    public sealed class PatrolModel
    {
        public readonly Vector3[] Route;
        readonly Vector3[][] legPath;     // leg i: route[i] to route[i + 1]
        readonly float[] legLength;

        public float Speed { get; private set; }
        public float Dwell { get; private set; }
        public float Lap { get; private set; }
        public bool Ready => Lap > 0f;

        float anchorTime;                 // a time he set off from route[anchorIndex]
        int anchorIndex;
        float[] walk;                     // seconds per leg, the measured lap's residual shared out evenly
        float[] leaveOffset;              // lap seconds after the anchor at which he leaves route[i]

        public PatrolModel(Vector3[] route)
        {
            Route = route;
            int n = route.Length;
            legPath = new Vector3[n][];
            legLength = new float[n];
            var path = new NavMeshPath();
            for (int i = 0; i < n; i++)
            {
                Vector3 a = Snap(route[i]), b = Snap(route[(i + 1) % n]);
                NavMesh.CalculatePath(a, b, NavMesh.AllAreas, path);
                legPath[i] = path.status == NavMeshPathStatus.PathComplete ? path.corners : new[] { a, b };
                for (int k = 1; k < legPath[i].Length; k++) legLength[i] += Vector3.Distance(legPath[i][k - 1], legPath[i][k]);
            }
        }

        static Vector3 Snap(Vector3 p) => NavMesh.SamplePosition(p, out NavMeshHit hit, 1f, NavMesh.AllAreas) ? hit.position : p;

        public int Nearest(Vector3 point)
        {
            int best = 0;
            for (int i = 1; i < Route.Length; i++)
                if (Flat(point, Route[i]) < Flat(point, Route[best])) best = i;
            return best;
        }

        // From two departures from the same waypoint one lap apart, the dwell seen there and the walking pace seen.
        public void Calibrate(int index, float leftAt, float lap, float dwell, float speed)
        {
            anchorIndex = index;
            anchorTime = leftAt;
            Lap = lap;
            Dwell = dwell;
            Speed = speed;
            int n = Route.Length;
            walk = new float[n];
            float walking = 0f;
            for (int i = 0; i < n; i++) walking += legLength[i] / speed;
            float residual = (lap - n * dwell - walking) / n;
            for (int i = 0; i < n; i++) walk[i] = legLength[i] / speed + residual;
            leaveOffset = new float[n];
            float t = 0f;
            for (int k = 0; k < n; k++)
            {
                int i = (anchorIndex + k) % n;
                leaveOffset[i] = t;
                t += walk[i] + dwell;
            }
        }

        public float LeaveOffset(int i) => leaveOffset[i];
        public float ArriveOffset(int i)
        {
            int previous = (i - 1 + Route.Length) % Route.Length;
            return Mod(leaveOffset[previous] + walk[previous]);
        }

        // Lap seconds after the anchor at which leg i passes closest to the point.
        public float PassOffset(int leg, Vector3 point)
        {
            Closest(leg, point, out float along);
            return Mod(leaveOffset[leg] + walk[leg] * (legLength[leg] > 0f ? along / legLength[leg] : 0f));
        }

        float Closest(int leg, Vector3 point, out float bestAlong)
        {
            Vector3[] corners = legPath[leg];
            float along = 0f, best = float.MaxValue;
            bestAlong = 0f;
            for (int k = 1; k < corners.Length; k++)
            {
                Vector3 a = corners[k - 1], b = corners[k];
                float length = Vector3.Distance(a, b);
                for (float s = 0f; s <= length; s += 0.05f)
                {
                    float d = Flat(Vector3.Lerp(a, b, length > 0f ? s / length : 0f), point);
                    if (d < best) { best = d; bestAlong = along + s; }
                }

                along += length;
            }

            return best;
        }

        // The legs that pass within reach of a point (a doorway), with the offset at which they do.
        public List<(int leg, float offset)> Passes(Vector3 point, float within = 0.8f)
        {
            var result = new List<(int, float)>();
            for (int i = 0; i < Route.Length; i++)
                if (Closest(i, point, out _) <= within) result.Add((i, PassOffset(i, point)));
            return result;
        }

        public float Phase(float time) => Mod(time - anchorTime);

        // The first time from `from` on at which the lap is at `offset`.
        public float Next(float from, float offset) => from + Mod(offset - Phase(from));

        // Where the model has him at a time.
        public Vector3 PositionAt(float time)
        {
            float t = Phase(time);
            int n = Route.Length;
            for (int k = 0; k < n; k++)
            {
                int i = (anchorIndex + k) % n;
                float start = leaveOffset[i];
                if (t >= start && t < start + walk[i]) return AlongLeg(i, (t - start) / walk[i]);
                float leave = k + 1 < n ? leaveOffset[(i + 1) % n] : Lap;
                if (t >= start + walk[i] && t < leave) return Route[(i + 1) % n];
            }

            return Route[anchorIndex];
        }

        Vector3 AlongLeg(int leg, float fraction)
        {
            Vector3[] corners = legPath[leg];
            float target = Mathf.Clamp01(fraction) * legLength[leg], along = 0f;
            for (int k = 1; k < corners.Length; k++)
            {
                float length = Vector3.Distance(corners[k - 1], corners[k]);
                if (along + length >= target) return Vector3.Lerp(corners[k - 1], corners[k], length > 0f ? (target - along) / length : 0f);
                along += length;
            }

            return corners[corners.Length - 1];
        }

        float Mod(float x)
        {
            float r = x % Lap;
            return r < 0f ? r + Lap : r;
        }

        public static float Flat(Vector3 a, Vector3 b)
        {
            a.y = b.y = 0f;
            return Vector3.Distance(a, b);
        }
    }
    public sealed class CameraModel
    {
        public readonly string Name;
        public Vector3 Head;
        public float Fov, Range, Pitch, Base, Amp;
        public float Period { get; private set; }
        public bool Ready => Period > 0f;
        public float FitError { get; private set; }

        float omega, psi, amplitude;
        readonly List<Vector2> samples = new List<Vector2>();
        public int Samples => samples.Count;
        public float SampledFor => samples.Count > 1 ? samples[samples.Count - 1].x - samples[0].x : 0f;

        public CameraModel(string name) => Name = name;

        // Pitch, centre and half-width of the sweep from the day's record (the two floor points the sweep edges reach).
        public bool FromIntel(IntelRecord record)
        {
            if (record == null || record.path == null || record.path.Length < 2) return false;
            float a = Yaw(record.path[0] - Head), b = Yaw(record.path[1] - Head);
            float half = Mathf.DeltaAngle(a, b) * 0.5f;
            Base = a + half;
            Amp = Mathf.Abs(half);
            Vector3 edge = (record.path[0] - Head).normalized;
            Pitch = Mathf.Asin(-edge.y) * Mathf.Rad2Deg;
            return true;
        }

        public void Sample(float time, float yaw) => samples.Add(new Vector2(time, Mathf.DeltaAngle(Base, yaw)));

        // Least squares over the period: yaw - base = a sin(wt) + b cos(wt) + c (c absorbs a centre not read by day).
        public bool Fit(float minPeriod = 5f, float maxPeriod = 14f)
        {
            if (samples.Count < 20) return false;
            float bestError = float.MaxValue;
            for (float period = minPeriod; period <= maxPeriod; period += 0.005f)
            {
                double w = 2.0 * System.Math.PI / period;
                double ss = 0, cc = 0, sc = 0, s1 = 0, c1 = 0, n = samples.Count, ys = 0, yc = 0, y1 = 0;
                foreach (Vector2 s in samples)
                {
                    double sn = System.Math.Sin(w * s.x), cs = System.Math.Cos(w * s.x);
                    ss += sn * sn; cc += cs * cs; sc += sn * cs; s1 += sn; c1 += cs;
                    ys += s.y * sn; yc += s.y * cs; y1 += s.y;
                }

                double det = Det(ss, sc, s1, sc, cc, c1, s1, c1, n);
                if (System.Math.Abs(det) < 1e-9) continue;
                double a = Det(ys, sc, s1, yc, cc, c1, y1, c1, n) / det;
                double b = Det(ss, ys, s1, sc, yc, c1, s1, y1, n) / det;
                double k = Det(ss, sc, ys, sc, cc, yc, s1, c1, y1) / det;
                double error = 0;
                foreach (Vector2 s in samples)
                {
                    double e = s.y - (a * System.Math.Sin(w * s.x) + b * System.Math.Cos(w * s.x) + k);
                    error += e * e;
                }

                error = System.Math.Sqrt(error / samples.Count);
                if (error < bestError)
                {
                    bestError = (float)error;
                    Period = period;
                    omega = (float)w;
                    amplitude = (float)System.Math.Sqrt(a * a + b * b);
                    psi = (float)System.Math.Atan2(b, a);
                    offset = (float)k;
                }
            }

            FitError = bestError;
            return FitError < 2f;
        }

        float offset;

        public void ClearSamples() => samples.Clear();

        // The period, centre and width as fitted before; only the phase from new sightings (a few frames will do).
        public bool ResyncPhase()
        {
            if (!Ready || samples.Count < 3) return false;
            float best = float.MaxValue, bestPsi = psi;
            for (float candidate = 0f; candidate < 2f * Mathf.PI; candidate += 0.002f)
            {
                float error = 0f;
                foreach (Vector2 s in samples)
                {
                    float e = s.y - (offset + amplitude * Mathf.Sin(omega * s.x + candidate));
                    error += e * e;
                }

                if (error < best)
                {
                    best = error;
                    bestPsi = candidate;
                }
            }

            psi = bestPsi;
            FitError = Mathf.Sqrt(best / samples.Count);
            return FitError < 2f;
        }
        static double Det(double a, double b, double c, double d, double e, double f, double g, double h, double i) =>
            a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g);
        public float YawAt(float time) => Base + offset + amplitude * Mathf.Sin(omega * time + psi);

        public Vector3 Forward(float time) => Quaternion.Euler(Pitch, YawAt(time), 0f) * Vector3.forward;

        // The rule a player reads off the beam: inside the lit cone, within its reach, no wall in between.
        public bool Sees(Vector3 feet, bool crouching, float time, out float distance)
        {
            Vector3 chest = feet + Vector3.up * (crouching ? 0.55f : 0.95f);
            Vector3 eye = feet + Vector3.up * (crouching ? 0.95f : 1.65f);
            distance = Vector3.Distance(Head, chest);
            if (distance > Range) return false;
            Vector3 forward = Forward(time);
            return Visible(forward, chest) || Visible(forward, eye);
        }

        bool Visible(Vector3 forward, Vector3 point) =>
            Vector3.Angle(forward, point - Head) <= Fov * 0.5f &&
            !Physics.Linecast(Head, point, Sight.WatcherMask, QueryTriggerInteraction.Ignore);

        // The highest the camera's meter would get (GDD 4: 0.4 s at 2 m to 2.5 s at range, x1.6 crouched, decays
        // 0.5/s) along a walk that starts at `start`, holding still at the end for `hold` seconds.
        public float Exposure(IList<Vector3> path, float speed, bool crouching, float start, float hold = 0f)
        {
            float meter = 0f, peak = 0f, t = start;
            const float dt = 0.04f;
            var points = new List<Vector3>();
            for (int k = 1; k < path.Count; k++)
            {
                float length = Vector3.Distance(path[k - 1], path[k]);
                int steps = Mathf.Max(1, Mathf.CeilToInt(length / (speed * dt)));
                for (int s = 0; s < steps; s++) points.Add(Vector3.Lerp(path[k - 1], path[k], (float)s / steps));
            }

            points.Add(path[path.Count - 1]);
            int holdSteps = Mathf.CeilToInt(hold / dt);
            for (int i = 0; i < points.Count + holdSteps; i++, t += dt)
            {
                Vector3 p = points[Mathf.Min(i, points.Count - 1)];
                if (Sees(p, crouching, t, out float distance))
                {
                    float seconds = Mathf.Lerp(0.4f, 2.5f, Mathf.InverseLerp(2f, Range, distance)) * (crouching ? 1.6f : 1f);
                    meter = Mathf.Min(1f, meter + dt / seconds);
                }
                else meter = Mathf.Max(0f, meter - 0.5f * dt);

                peak = Mathf.Max(peak, meter);
            }

            return peak;
        }

        // The earliest start from `from` within `horizon` seconds whose walk stays under `limit`; -1 when none does.
        public float FirstWindow(IList<Vector3> path, float speed, bool crouching, float from, float horizon, float limit, out float peak, float hold = 0f)
        {
            for (float s = from; s <= from + horizon; s += 0.1f)
            {
                peak = Exposure(path, speed, crouching, s, hold);
                if (peak < limit) return s;
            }

            peak = 1f;
            return -1f;
        }

        static float Yaw(Vector3 v) => Mathf.Atan2(v.x, v.z) * Mathf.Rad2Deg;
    }
}