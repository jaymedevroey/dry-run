using DryRun.Player;
using UnityEngine;

namespace DryRun.Heist
{
    // One sight rule for everything that watches: inside the cone, in range, and nothing opaque in between.
    // Guards, cameras and officers see through glass (shop windows, the basement pane; GDD 13.6, M4.15); walls, doors,
    // grilles and props still block. A player hidden in a HidingSpot is seen only by an eye at its opening (GDD 13.7).
    public static class Sight
    {
        // Everything solid except the player: walls, doors, props and glass. Physical lines use it (reach, a clear line
        // for an arrest, door probes, muffled noise): glass stops a hand and dulls a sound.
        public const int Mask = ~(1 << PlayerFactory.PlayerLayer);

        // Glass panes sit on their own layer. Watchers and the scouting player look through them.
        public const int GlassLayer = 8;
        public const int ThroughGlassMask = Mask & ~(1 << GlassLayer);

        // What blocks a watcher's eye: Mask without the glass layer.
        public const int WatcherMask = ThroughGlassMask;

        public static bool CanSee(Vector3 eye, Vector3 forward, float fov, float range,
            FirstPersonController target, out float distance)
        {
            Vector3 chest = Chest(target);
            distance = Vector3.Distance(eye, chest);
            if (distance > range || Admin.On) return false;   // admin mode: nothing sees the player
            HidingSpot spot = HidingSpot.Hiding(target);
            if (spot != null && !spot.ExposedTo(eye)) return false;
            return Visible(eye, forward, fov, chest) || Visible(eye, forward, fov, target.EyePosition);
        }

        // The same cone, range and line-of-sight rule for a point in the world (a door, a shelf, a lock).
        public static bool CanSeePoint(Vector3 eye, Vector3 forward, float fov, float range, Vector3 point) =>
            Vector3.Distance(eye, point) <= range && Visible(eye, forward, fov, point);

        // Nothing solid, glass included, between the eye and the player's chest or head: close enough to grab means
        // this line, not sight through a window. A player found in a hiding spot is within reach of an eye at its
        // opening: the searcher reaches in under the desk or the cloth (GDD 13.7).
        public static bool ClearLine(Vector3 eye, FirstPersonController target)
        {
            if (Admin.On) return false;   // admin mode: nobody gets hold of the player
            HidingSpot found = HidingSpot.FoundIn(target);
            if (found != null && found.AtOpening(eye)) return true;
            return !Physics.Linecast(eye, Chest(target), Mask, QueryTriggerInteraction.Ignore) ||
                   !Physics.Linecast(eye, target.EyePosition, Mask, QueryTriggerInteraction.Ignore);
        }

        // Close up you are spotted almost at once; at the edge of the range it takes seconds. Crouching buys time.
        // timeScale multiplies the time to detect (a vigilant guard: EscalationRules.VigilantDetectionScale).
        public static float Advance(float meter, bool visible, float distance, float range, bool crouching, float timeScale = 1f)
        {
            if (!visible) return Mathf.Max(0f, meter - 0.5f * Time.deltaTime);
            float seconds = Mathf.Lerp(0.4f, 2.5f, Mathf.InverseLerp(2f, range, distance)) * (crouching ? 1.6f : 1f) * timeScale;
            return Mathf.Min(1f, meter + Time.deltaTime / seconds);
        }

        static Vector3 Chest(FirstPersonController target) =>
            target.transform.position + Vector3.up * (target.IsCrouching ? 0.55f : 0.95f);

        static bool Visible(Vector3 eye, Vector3 forward, float fov, Vector3 point) =>
            Vector3.Angle(forward, point - eye) <= fov * 0.5f &&
            !Physics.Linecast(eye, point, WatcherMask, QueryTriggerInteraction.Ignore);
    }
}
