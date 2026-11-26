using DryRun.Heist;
using DryRun.Player;
using UnityEngine;
using UnityEngine.UIElements;

namespace DryRun.Feedback
{
    // GDD 14.4 "Noise the player made" (UI_STYLE_GUIDE 6.9): a ring centred 64 px under the crosshair whose diameter is
    // 8 px per metre of the noise's radius (12 m = 96 px), paper-300, fading out over 600 ms. Only the player's own
    // noises (NoiseEvent.ByPlayer) with a radius above 0: a crouched step without load emits nothing (GDD 5;
    // FirstPersonController returns before Noise.Emit), and a radius of 0 never shows a ring.
    [PlayerPart(220)]
    [DefaultExecutionOrder(FeedbackLayer.ExecutionOrder + 20)]
    public sealed class NoiseRing : MonoBehaviour
    {
        public const float PixelsPerMetre = 8f;
        public const float Below = 64f;
        public const float FadeSeconds = 0.6f;
        public const float LineWidth = 2f;

        // The noise the ring on screen shows; null when no ring is showing.
        public NoiseEvent? Last { get; private set; }
        // Diameter in reference pixels of the ring on screen; 0 when none.
        public float Diameter { get; private set; }
        public VisualElement Ring { get; private set; }

        FeedbackLayer layer;
        NoiseEvent? pending;
        float age;

        void OnEnable() => Noise.Heard += OnHeard;
        void OnDisable() => Noise.Heard -= OnHeard;

        void Start()
        {
            layer = FeedbackLayer.On(this);
            if (layer == null)
            {
                enabled = false;
                return;
            }

            VisualElement centre = FeedbackLayer.Centre("fb-noise");
            Ring = new VisualElement { name = "fb-ring", pickingMode = PickingMode.Ignore };
            Ring.AddToClassList("fb-ring");
            Ring.style.position = Position.Absolute;
            Ring.style.display = DisplayStyle.None;
            Ring.style.borderTopWidth = Ring.style.borderBottomWidth = LineWidth;
            Ring.style.borderLeftWidth = Ring.style.borderRightWidth = LineWidth;
            centre.Add(Ring);
            layer.Root.Add(centre);
        }

        void OnHeard(NoiseEvent e)
        {
            if (!e.ByPlayer || e.Radius <= 0f) return;
            // The largest of a frame wins (a burst and a footstep together).
            if (!pending.HasValue || e.Radius > pending.Value.Radius) pending = e;
        }

        void Update()
        {
            using (FeedbackLayer.Marker.Auto())
            {
                if (!layer.Visible)
                {
                    pending = null;
                    Hide();
                    return;
                }

                if (pending.HasValue)
                {
                    Show(pending.Value);
                    pending = null;
                }
                else if (Last.HasValue)
                {
                    age += Time.deltaTime;
                    if (age >= FadeSeconds) Hide();
                    else Ring.style.opacity = 1f - age / FadeSeconds;
                }
            }
        }

        void Show(NoiseEvent e)
        {
            Last = e;
            age = 0f;
            Diameter = e.Radius * PixelsPerMetre;
            float half = Diameter * 0.5f;
            Ring.style.display = DisplayStyle.Flex;
            Ring.style.opacity = 1f;
            Ring.style.width = Diameter;
            Ring.style.height = Diameter;
            Ring.style.left = -half;
            Ring.style.top = Below - half;
            Ring.style.borderTopLeftRadius = Ring.style.borderTopRightRadius = half;
            Ring.style.borderBottomLeftRadius = Ring.style.borderBottomRightRadius = half;
        }

        void Hide()
        {
            Last = null;
            Diameter = 0f;
            age = 0f;
            if (Ring != null) Ring.style.display = DisplayStyle.None;
        }
    }
}