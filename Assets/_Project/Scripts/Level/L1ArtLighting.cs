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
            public Cubemap reflection;     // the sky the wet ground, glass and water reflect (no skybox in the level)
            public float reflectionIntensity;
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
        public Renderer[] hiddenGreybox = new Renderer[0];     // grey-box visuals the art replaces (bookkeeping for re-runs)
        public GameObject[] attached = new GameObject[0];      // art moving parts riding on grey-box door and link pivots

        public bool IsDay { get; private set; }

        public bool ResolveDay()
        {
            Mode m = Override != Mode.FollowPhase ? Override : mode;
            return m == Mode.FollowPhase ? Session.Phase == LevelPhase.Day : m == Mode.Day;
        }

        void Awake() => Apply(ResolveDay());

        void Start() => ApplyCameras();

        public void Apply(bool isDay)
        {
            IsDay = isDay;
            foreach (Swap s in swaps)
                if (s.renderer != null) s.renderer.sharedMaterials = isDay ? s.day : s.night;
            foreach (GameObject g in nightOnly)
                if (g != null) g.SetActive(!isDay);
            foreach (Light l in nightLights)
                if (l != null) l.enabled = !isDay;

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
            ApplyCameras();
        }

        public Color Background => IsDay ? day.background : night.background;

        void ApplyCameras()
        {
            foreach (Camera view in FindObjectsByType<Camera>(FindObjectsInactive.Include))
            {
                view.clearFlags = CameraClearFlags.SolidColor;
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
