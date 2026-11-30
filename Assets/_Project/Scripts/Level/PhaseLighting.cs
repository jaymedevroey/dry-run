using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.Level
{
    // Day and night look of one scene. The level builder fills in the values; this applies the set for Session.Phase
    // when the scene loads (Planning uses the night set). M3.02, M6.04: also the post profile, the probe volume
    // scenario and the reflection probe textures (TDD 8e.5 "Lighting follows the phase"). No runtime phase switch.
    [DefaultExecutionOrder(-900)]
    public sealed class PhaseLighting : MonoBehaviour
    {
        public const string DayScenario = "Day", NightScenario = "Night";

        public Light sun;
        public float daySunIntensity = 1.1f, nightSunIntensity = 0.05f;
        public Color dayAmbient = new Color(0.55f, 0.57f, 0.6f), nightAmbient = new Color(0.08f, 0.09f, 0.12f);
        public Color daySky = new Color(0.62f, 0.68f, 0.74f), nightSky = new Color(0.02f, 0.03f, 0.05f);
        public Light[] dayOnly;      // interior lights that are on while the shop is open
        public Light[] nightOnly;

        public Volume volume;                          // the one global post volume
        public VolumeProfile dayProfile, nightProfile;
        public ReflectionProbe[] reflectionProbes;     // one per room, baked per scenario
        public Texture[] dayReflections, nightReflections;

        // A scene that switches its state itself (L1ArtLighting: the dev walk's F2, a forced mode) says so here; the probe
        // scenario then follows that state, not the phase.
        public static bool? ForcedDay;

        public bool IsDay => ForcedDay ?? Session.Phase == LevelPhase.Day;
        public Color Sky => IsDay ? daySky : nightSky;
        public string Scenario => IsDay ? DayScenario : NightScenario;
        public VolumeProfile ActiveProfile => volume != null ? volume.sharedProfile : null;

        // The scenario the adaptive probe volumes show now; null when no baked probe data is loaded (a test world).
        public static string LoadedScenario
        {
            get
            {
                ProbeReferenceVolume probes = ProbeReferenceVolume.instance;
                return probes.currentBakingSet != null ? probes.lightingScenario : null;
            }
        }

        // Lights, ambient and post before anything renders; probe data and cameras once every object is awake (the
        // probe volume's scene data and the player are registered by then).
        void Awake()
        {
            ApplyLights();
            SelectScenarioBeforeLoad();
        }

        // Probe cells load with the scenario the baking set is on when the scene's probe data registers (after this
        // Awake): switching once they are resident does not reliably replace them, so the phase's scenario is chosen
        // first. Each phase is its own scene load, so this is the only switch a run makes.
        void SelectScenarioBeforeLoad()
        {
            ProbeVolumePerSceneData data = FindAnyObjectByType<ProbeVolumePerSceneData>();
            ProbeVolumeBakingSet set = data != null ? data.bakingSet : null;
            if (set == null || !set.HasBakedData(Scenario)) return;
            // Still resident from the previous load: release it so its cells are resolved again for this scenario.
            if (ProbeReferenceVolume.instance.currentBakingSet == set) ProbeReferenceVolume.instance.SetActiveBakingSet(null);

            System.Reflection.MethodInfo select = typeof(ProbeVolumeBakingSet).GetMethod("SetActiveScenario",
                System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic, null, new[] { typeof(string), typeof(bool) }, null);
            select?.Invoke(set, new object[] { Scenario, false });
        }

        void Start()
        {
            ApplyProbes();
            ApplySky();
        }

        // The probe volume registers its scene data during the first frames and may load the baking set with the scenario
        // it was saved with: hold the phase's scenario until the data is in.
        void Update()
        {
            ProbeVolumeBakingSet set = ProbeReferenceVolume.instance.currentBakingSet;
            if (set == null && ProbeReferenceVolume.instance.isInitialized)
            {
                // The scene's probe data registered before the probe system was up: hand it the level's baking set.
                ProbeVolumePerSceneData data = FindAnyObjectByType<ProbeVolumePerSceneData>();
                if (data != null && data.bakingSet != null) ProbeReferenceVolume.instance.SetActiveBakingSet(data.bakingSet);
                set = ProbeReferenceVolume.instance.currentBakingSet;
            }

            if (set != null && ProbeReferenceVolume.instance.lightingScenario != Scenario && set.HasBakedData(Scenario))
                ProbeReferenceVolume.instance.lightingScenario = Scenario;
        }

        public void ApplyLights() => ApplyLights(IsDay);

        public void ApplyLights(bool day)
        {
            if (sun != null) sun.intensity = day ? daySunIntensity : nightSunIntensity;
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = day ? dayAmbient : nightAmbient;
            Switch(dayOnly, day);
            Switch(nightOnly, !day);
            if (volume != null) volume.sharedProfile = day ? dayProfile : nightProfile;
        }

        public void ApplyProbes() => ApplyProbes(IsDay);

        public void ApplyProbes(bool day)
        {
            string scenario = day ? DayScenario : NightScenario;
            ProbeVolumeBakingSet set = ProbeReferenceVolume.instance.currentBakingSet;
            if (set != null && set.HasBakedData(scenario) && ProbeReferenceVolume.instance.lightingScenario != scenario)
                ProbeReferenceVolume.instance.lightingScenario = scenario;

            Texture[] textures = day ? dayReflections : nightReflections;
            if (reflectionProbes == null || textures == null) return;
            for (int i = 0; i < reflectionProbes.Length && i < textures.Length; i++)
                if (reflectionProbes[i] != null && textures[i] != null) reflectionProbes[i].customBakedTexture = textures[i];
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