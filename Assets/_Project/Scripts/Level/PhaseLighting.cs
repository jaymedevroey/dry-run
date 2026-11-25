using UnityEngine;

namespace DryRun.Level
{
    // Day and night look of one scene. The level builder fills in the values; this applies the set for Session.Phase
    // when the scene loads (Planning uses the night set). M3.02.
    public sealed class PhaseLighting : MonoBehaviour
    {
        public Light sun;
        public float daySunIntensity = 1.1f, nightSunIntensity = 0.05f;
        public Color dayAmbient = new Color(0.55f, 0.57f, 0.6f), nightAmbient = new Color(0.08f, 0.09f, 0.12f);
        public Color daySky = new Color(0.62f, 0.68f, 0.74f), nightSky = new Color(0.02f, 0.03f, 0.05f);
        public Light[] dayOnly;      // interior lights that are on while the shop is open
        public Light[] nightOnly;
    }
}
