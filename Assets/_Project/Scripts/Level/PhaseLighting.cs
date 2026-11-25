using UnityEngine;

namespace DryRun.Level
{
    // Day and night look of one scene. The level builder fills in the values; this applies the set for Session.Phase
    // when the scene loads (Planning uses the night set). M3.02.
    [DefaultExecutionOrder(-900)]
    public sealed class PhaseLighting : MonoBehaviour
    {
        public Light sun;
        public float daySunIntensity = 1.1f, nightSunIntensity = 0.05f;
        public Color dayAmbient = new Color(0.55f, 0.57f, 0.6f), nightAmbient = new Color(0.08f, 0.09f, 0.12f);
        public Color daySky = new Color(0.62f, 0.68f, 0.74f), nightSky = new Color(0.02f, 0.03f, 0.05f);
        public Light[] dayOnly;      // interior lights that are on while the shop is open
        public Light[] nightOnly;

        public bool IsDay => Session.Phase == LevelPhase.Day;
        public Color Sky => IsDay ? daySky : nightSky;

        // Lights and ambient before anything renders; the cameras once they all exist (the player is built by then).
        void Awake() => ApplyLights();

        void Start() => ApplySky();

        public void ApplyLights()
        {
            bool day = IsDay;
            if (sun != null) sun.intensity = day ? daySunIntensity : nightSunIntensity;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = day ? dayAmbient : nightAmbient;
            Switch(dayOnly, day);
            Switch(nightOnly, !day);
        }

        // Every camera in the scene clears to the phase's sky colour.
        public void ApplySky()
        {
            foreach (Camera view in FindObjectsByType<Camera>(FindObjectsInactive.Include))
            {
                view.clearFlags = CameraClearFlags.SolidColor;
                view.backgroundColor = Sky;
            }
        }

        static void Switch(Light[] lights, bool on)
        {
            if (lights == null) return;
            foreach (Light light in lights)
                if (light != null) light.enabled = on;
        }
    }
}
