using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.Feedback
{
    // GDD 14.4 rows "a watcher's meter rising", "Guard Investigate", "Guard Search", "Chase or meter 1.0".
    public enum IndicatorShape { Outline, Suspicious, Search, Alert }

    // TDD 8e.5: one entry per watcher the layer shows this frame.
    public struct Indicator
    {
        public Object watcher;
        public float bearing;           // degrees from the player's view direction, clockwise seen from above (right +)
        public float fill;              // the watcher's meter, 0..1
        public IndicatorShape shape;
    }

    // Directional detection indicators (UI_STYLE_GUIDE 6.9): a 48 px chevron per watcher on a 280 px circle around the
    // screen centre at the bearing from the player's camera to the watcher's eye, filling with its meter. Polled every
    // frame from HeistState.Watchers (TDD 8e.5). By day only the ones that report (cameras, staff, the day guard) and
    // only while the player stands in a staff or secure zone: nobody reports a customer in public (GDD 12).
    [PlayerPart(210)]
    [DefaultExecutionOrder(FeedbackLayer.ExecutionOrder + 10)]
    public sealed class DetectionFeedback : MonoBehaviour
    {
        public const float Radius = 280f;
        public const float MinMeter = 0.01f;
        public const float SuspiciousMeter = 0.4f;
        public const float AlertPulseHz = 2f;

        public IReadOnlyList<Indicator> Indicators => indicators;

        readonly List<Indicator> indicators = new List<Indicator>();
        readonly List<ChevronElement> chevrons = new List<ChevronElement>();
        FeedbackLayer layer;
        VisualElement centre;
        float clock;

        void Start()
        {
            layer = FeedbackLayer.On(this);
            if (layer == null)
            {
                enabled = false;
                return;
            }

            centre = FeedbackLayer.Centre("fb-indicators");
            layer.Root.Add(centre);
        }

        void Update()
        {
            using (FeedbackLayer.Marker.Auto())
            {
                clock += Time.deltaTime;
                Collect();
                Draw();
            }
        }

        void Collect()
        {
            indicators.Clear();
            HeistState heist = layer.Heist;
            if (!layer.Visible || heist == null) return;

            Transform view = layer.View;
            bool day = Session.Phase == LevelPhase.Day;
            if (day && Recon.ZoneOf(layer.Player.transform.position) == ZoneAccess.Public) return;

            foreach (IWatcher watcher in heist.Watchers)
            {
                var component = watcher as Component;
                if (component == null || !component.gameObject.activeInHierarchy) continue;

                Guard guard = component as Guard;
                Guard.State? state = guard != null ? guard.Current : (Guard.State?)null;
                float meter = watcher.Meter;
                if (day && !Reports(component)) continue;
                if (meter <= MinMeter && !Active(state)) continue;

                indicators.Add(new Indicator
                {
                    watcher = component,
                    bearing = Bearing(view, EyeOf(component)),
                    fill = Mathf.Clamp01(meter),
                    shape = ShapeFor(meter, state),
                });
            }
        }
        // By day: cameras, staff and the day guard report the player; customers never do (and are not watchers).
        static bool Reports(Component watcher) =>
            watcher is SecurityCamera || (watcher is Civilian civilian && civilian.role != Civilian.Role.Customer);

        // A guard who has left his round for the player shows even with an empty meter: a noise or evidence sent him.
        static bool Active(Guard.State? state) =>
            state == Guard.State.Investigate || state == Guard.State.Search || state == Guard.State.Respond ||
            state == Guard.State.Chase;

        public static IndicatorShape ShapeFor(float meter, Guard.State? state)
        {
            if (meter >= 1f || state == Guard.State.Chase) return IndicatorShape.Alert;
            if (state == Guard.State.Search || state == Guard.State.Respond) return IndicatorShape.Search;
            if (meter >= SuspiciousMeter || state == Guard.State.Investigate) return IndicatorShape.Suspicious;
            return IndicatorShape.Outline;
        }

        public static Vector3 EyeOf(Component watcher)
        {
            switch (watcher)
            {
                case Guard guard when guard.eye != null: return guard.eye.position;
                case SecurityCamera camera when camera.head != null: return camera.head.position;
                case Civilian civilian when civilian.eye != null: return civilian.eye.position;
                default: return watcher.transform.position;
            }
        }

        // Signed yaw from the view's flat forward to the flat direction of the point: 0 ahead, 90 right, -90 left.
        // Looking straight down, the top of the screen (the view's up) counts as ahead.
        public static float Bearing(Transform view, Vector3 point)
        {
            Vector3 forward = view.forward;
            forward.y = 0f;
            if (forward.sqrMagnitude < 1e-6f) forward = new Vector3(view.up.x, 0f, view.up.z);
            Vector3 to = point - view.position;
            to.y = 0f;
            if (to.sqrMagnitude < 1e-8f || forward.sqrMagnitude < 1e-8f) return 0f;
            return Vector3.SignedAngle(forward, to, Vector3.up);
        }

        void Draw()
        {
            while (chevrons.Count < indicators.Count)
            {
                var chevron = new ChevronElement();
                centre.Add(chevron);
                chevrons.Add(chevron);
            }

            for (int i = 0; i < chevrons.Count; i++)
            {
                ChevronElement chevron = chevrons[i];
                if (i >= indicators.Count)
                {
                    chevron.style.display = DisplayStyle.None;
                    continue;
                }

                Indicator indicator = indicators[i];
                float radians = indicator.bearing * Mathf.Deg2Rad;
                chevron.style.display = DisplayStyle.Flex;
                chevron.style.left = Mathf.Sin(radians) * Radius - ChevronElement.Width * 0.5f;
                chevron.style.top = -Mathf.Cos(radians) * Radius - ChevronElement.Height * 0.5f;
                chevron.style.rotate = new Rotate(new Angle(indicator.bearing, AngleUnit.Degree));
                chevron.Set(indicator.shape, indicator.fill);
                // Chase and meter 1.0 pulse at 2 Hz (UI_STYLE_GUIDE 9); the others hold still.
                chevron.style.opacity = indicator.shape == IndicatorShape.Alert
                    ? 0.55f + 0.45f * (0.5f + 0.5f * Mathf.Cos(clock * AlertPulseHz * 2f * Mathf.PI))
                    : 1f;
            }
        }
    }
}
