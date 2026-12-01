using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.Level
{
    // M6 L1 art: the day and night state of the imported Blender art of level L1 (L1ArtImport builds it under L1_Art).
    // Day: overcast, soft, wet late afternoon (the concept). Night: every window and lamp emitter lit, a real light in
    // every street lamp, wall lantern, tunnel light and the lit shop window, dark blue ambient, light fog.
    // The state follows Session.Phase like PhaseLighting (which runs first and keeps the grey-box lights it owns); the
    // runtime setting Override (or the scene's mode) forces one state, for looking at the level against the concept.
    [DefaultExecutionOrder(-890)]
    public sealed class L1ArtLighting : MonoBehaviour
    {
        public enum Mode { FollowPhase, Day, Night }

        // The runtime setting: set before the scene loads (or call Apply) to force a state whatever the phase.
        public static Mode Override = Mode.FollowPhase;

        [Serializable]
        public struct Swap
        {
            public Renderer renderer;
            public Material[] day, night;
        }

        [Serializable]
        public struct Key
        {
            public Color sky, equator, ground;     // trilight ambient
            public float ambientIntensity;
            public Color sunColor;
            public float sunIntensity, sunShadowStrength;
            public Vector3 sunEuler;
            public Color fogColor;
            public float fogStart, fogEnd;
            public Color background;
            public Cubemap reflection;     // the fallback sky the wet ground, glass and water reflect outside every probe
            public float reflectionIntensity;
            public Material skybox;        // the overcast sky (DryRun/L1 Overcast Sky)
            public Texture[] probeTextures;   // one baked cubemap per probe, in probes order
        }

        public Mode mode = Mode.FollowPhase;
        public Key day, night;
        public Light sun;
        public Volume volume;
        public VolumeProfile dayProfile, nightProfile;
        public Swap[] swaps = new Swap[0];
        public GameObject[] nightOnly = new GameObject[0];
        public GameObject[] farBank = new GameObject[0];       // hidden from the concept camera only (LEVEL_L1 2.5)
        public Light[] nightLights = new Light[0];
        public Light[] allDayLights = new Light[0];             // the underpass's lamps: on by day as by night
        public Light[] dayLights = new Light[0];                // the jeweller's shop lights: on while the shop is open
        public Light[] windowSky = new Light[0];                // baked area lights inside the showroom's panes: the day sky (L1Lighting)
        public Volume interiorVolume;                           // the jeweller's inside: its own exposure by day and by night
        public VolumeProfile interiorDayProfile, interiorNightProfile;   // none for day: the volume is off by day

        [Serializable]
        public struct Zone
        {
            public Volume volume;
            public VolumeProfile day, night;
        }

        public Zone[] exposureZones = new Zone[0];             // rooms with their own exposure inside the jeweller (L1Lighting)

        // The jeweller's ceiling fittings cast soft shadows while the camera is inside (or within InsideMargin of) the
        // building; from the street, where only the windows show them, they do not (some 30 shadowed lights otherwise).
        public Light[] interiorShadowLights = new Light[0];
        public Bounds insideBounds;
        const float InsideMargin = 1.5f;
        bool? shadowsOn;
        public Renderer[] hiddenGreybox = new Renderer[0];     // grey-box visuals the art replaces (bookkeeping for re-runs)
        public GameObject[] attached = new GameObject[0];      // art moving parts riding on grey-box door and link pivots
        public ReflectionProbe[] probes = new ReflectionProbe[0];   // street, quay and yard: wet ground and glass reflect them
        public Light[] replacedGreyboxLights = new Light[0];   // grey-box lamp lights an art lamp light stands in for at night

        // The viaduct underpass: the open-sky ambient and the probes reach no further than its mouth (DryRun/L1 Weather
        // Lit fades indirect light with depth past the plane, inside the box); x of params 0: no enclosure.
        public Vector4 enclosureMin, enclosureMax, enclosurePlane, enclosureParams;
        public Vector4 enclosurePlane2;     // a second mouth (the underpass runs through to a street beyond); xyz 0: none

        public bool IsDay { get; private set; }

        public bool ResolveDay()
        {
            Mode m = Override != Mode.FollowPhase ? Override : mode;
            return m == Mode.FollowPhase ? Session.Phase == LevelPhase.Day : m == Mode.Day;
        }

        void Awake() => Apply(ResolveDay());

        void Start() => ApplyCameras();

        void LateUpdate()
        {
            Camera view = Camera.main;
            if (view == null || interiorShadowLights.Length == 0) return;
            Bounds near = insideBounds;
            near.Expand(2f * InsideMargin);
            bool on = near.Contains(view.transform.position);
            if (shadowsOn == on) return;
            shadowsOn = on;
            foreach (Light l in interiorShadowLights)
                if (l != null) l.shadows = on ? LightShadows.Soft : LightShadows.None;
        }

        void OnDestroy()
        {
            if (Application.isPlaying) PhaseLighting.ForcedDay = null;
        }

        public void Apply(bool isDay)
        {
            IsDay = isDay;
            // The baked bounce light (L1Lighting: one probe scenario per state) follows the state.
            if (Application.isPlaying) PhaseLighting.ForcedDay = isDay;
            string scenario = isDay ? PhaseLighting.DayScenario : PhaseLighting.NightScenario;
            ProbeVolumeBakingSet set = ProbeReferenceVolume.instance.currentBakingSet;
            if (set != null && set.HasBakedData(scenario) && ProbeReferenceVolume.instance.lightingScenario != scenario)
                ProbeReferenceVolume.instance.lightingScenario = scenario;
            foreach (Swap s in swaps)
                if (s.renderer != null) s.renderer.sharedMaterials = isDay ? s.day : s.night;
            foreach (GameObject g in nightOnly)
                if (g != null) g.SetActive(!isDay);
            foreach (Light l in nightLights)
                if (l != null) l.enabled = !isDay;
            foreach (Light l in allDayLights)
                if (l != null) l.enabled = true;
            foreach (Light l in dayLights)
                if (l != null) l.enabled = isDay;
            foreach (Light l in windowSky)
                if (l != null) l.enabled = isDay;
            if (interiorVolume != null)
            {
                VolumeProfile inside = isDay ? interiorDayProfile : interiorNightProfile;
                if (inside != null) interiorVolume.sharedProfile = inside;
                interiorVolume.weight = isDay && interiorDayProfile == null ? 0f : 1f;
            }

            foreach (Zone z in exposureZones)
            {
                if (z.volume == null) continue;
                VolumeProfile p = isDay ? z.day : z.night;
                z.volume.sharedProfile = p;
                z.volume.weight = p != null ? 1f : 0f;
            }
            foreach (Light l in replacedGreyboxLights)
                if (l != null) l.enabled = false;

            Key k = isDay ? day : night;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = k.sky * k.ambientIntensity;
            RenderSettings.ambientEquatorColor = k.equator * k.ambientIntensity;
            RenderSettings.ambientGroundColor = k.ground * k.ambientIntensity;
            if (k.reflection != null)
            {
                RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
                RenderSettings.customReflectionTexture = k.reflection;
                RenderSettings.reflectionIntensity = k.reflectionIntensity;
            }

            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = k.fogColor;
            RenderSettings.fogStartDistance = k.fogStart;
            RenderSettings.fogEndDistance = k.fogEnd;
            if (sun != null)
            {
                sun.color = k.sunColor;
                sun.intensity = k.sunIntensity;
                sun.shadowStrength = k.sunShadowStrength;
                sun.transform.rotation = Quaternion.Euler(k.sunEuler);
            }

            if (volume != null) volume.sharedProfile = isDay ? dayProfile : nightProfile;
            RenderSettings.skybox = k.skybox;
            Shader.SetGlobalVector("_L1EnclosureMin", enclosureMin);
            Shader.SetGlobalVector("_L1EnclosureMax", enclosureMax);
            Shader.SetGlobalVector("_L1EnclosurePlane", enclosurePlane);
            Shader.SetGlobalVector("_L1EnclosurePlane2", enclosurePlane2);
            Shader.SetGlobalVector("_L1EnclosureParams", enclosureParams);
            for (int i = 0; i < probes.Length; i++)
                if (probes[i] != null && k.probeTextures != null && i < k.probeTextures.Length && k.probeTextures[i] != null)
                    probes[i].customBakedTexture = k.probeTextures[i];
            ApplyCameras();
        }

        public Color Background => IsDay ? day.background : night.background;
        public Material Sky => IsDay ? day.skybox : night.skybox;

        void ApplyCameras()
        {
            foreach (Camera view in FindObjectsByType<Camera>(FindObjectsInactive.Include))
            {
                if (view.GetComponent<ReflectionProbe>() != null) continue;
                view.clearFlags = Sky != null ? CameraClearFlags.Skybox : CameraClearFlags.SolidColor;
                view.backgroundColor = Background;
            }
        }

        public void ShowFarBank(bool show)
        {
            foreach (GameObject g in farBank)
                if (g != null) g.SetActive(show);
        }
    }
}
