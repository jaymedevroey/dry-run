using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // One sight rule for everything that watches: inside the cone, in range, and nothing solid in between.
    public static class Sight
    {
        public const int Mask = ~(1 << PlayerFactory.PlayerLayer);

        // Glass panes sit on their own layer. The player scouting looks through them; guards and cameras do not yet
        // (TDD section 10), so Mask still treats glass as a wall.
        public const int GlassLayer = 8;
        public const int ThroughGlassMask = Mask & ~(1 << GlassLayer);

        public static bool CanSee(Vector3 eye, Vector3 forward, float fov, float range,
            FirstPersonController target, out float distance)
        {
            Vector3 chest = target.transform.position + Vector3.up * (target.IsCrouching ? 0.55f : 0.95f);
            distance = Vector3.Distance(eye, chest);
            if (distance > range) return false;
            return Visible(eye, forward, fov, chest) || Visible(eye, forward, fov, target.EyePosition);
        }

        // The same cone, range and line-of-sight rule for a point in the world (a door, a shelf, a lock).
        public static bool CanSeePoint(Vector3 eye, Vector3 forward, float fov, float range, Vector3 point) =>
            Vector3.Distance(eye, point) <= range && Visible(eye, forward, fov, point);

        // Close up you are spotted almost at once; at the edge of the range it takes seconds. Crouching buys time.
        public static float Advance(float meter, bool visible, float distance, float range, bool crouching)
        {
            if (!visible) return Mathf.Max(0f, meter - 0.5f * Time.deltaTime);
            float seconds = Mathf.Lerp(0.4f, 2.5f, Mathf.InverseLerp(2f, range, distance)) * (crouching ? 1.6f : 1f);
            return Mathf.Min(1f, meter + Time.deltaTime / seconds);
        }

        static bool Visible(Vector3 eye, Vector3 forward, float fov, Vector3 point) =>
            Vector3.Angle(forward, point - eye) <= fov * 0.5f &&
            !Physics.Linecast(eye, point, Mask, QueryTriggerInteraction.Ignore);
    }
}
