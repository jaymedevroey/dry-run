using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Audio
{
    // M6.07, GDD 14.5: two looped beds per phase, no music (Rififi rule, 14.9). The street bed is busier and louder by
    // day; the building bed is the mains hum (and HVAC by day), so it dies with the power. Indoors (a ceiling over the
    // listener) the street drops and the hum comes up. Nothing in the Planning phase, nothing without a mission.
    public sealed class Ambience : MonoBehaviour
    {
        public const float DayStreet = 1f, NightStreet = 0.7f;      // on top of each clip's own peak (SynthPatches)
        public const float DayBuilding = 1f, NightBuilding = 0.8f;
        public const float StreetIndoors = 0.3f, BuildingOutdoors = 0.1f;
        public const float FadePerSecond = 1.5f;
        public const float CeilingProbe = 8f;

        public static Ambience Instance { get; private set; }

        public AudioSource Street { get; private set; }
        public AudioSource Building { get; private set; }
        public LevelPhase Phase { get; private set; }
        public float StreetGain { get; private set; }
        public float BuildingGain { get; private set; }
        public bool Indoors { get; private set; }

        public Transform listener;   // set by AudioDirector: the player's camera pivot
        static readonly int Mask = Physics.DefaultRaycastLayers & ~(1 << PlayerFactory.PlayerLayer);
        float streetMix = 1f, buildingMix;

        void Start()
        {
            if (Session.Phase == LevelPhase.Planning || HeistState.Instance == null)
            {
                enabled = false;
                return;
            }

            Instance = this;
            Phase = Session.Phase;
            bool day = Phase == LevelPhase.Day;
            StreetGain = day ? DayStreet : NightStreet;
            BuildingGain = day ? DayBuilding : NightBuilding;
            Street = Bed("Street Bed", day ? "amb.street.day" : "amb.street.night");
            Building = Bed("Building Bed", day ? "amb.building.day" : "amb.building.night");
            Indoors = IsIndoors();
            streetMix = Indoors ? StreetIndoors : 1f;
            buildingMix = Indoors ? 1f : BuildingOutdoors;
            Apply();
            AudioDirector.Play(Street);
            AudioDirector.Play(Building);
        }

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        AudioSource Bed(string name, string key)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            AudioSource source = go.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = true;
            source.spatialBlend = 0f;
            source.clip = SynthBank.Clip(key);
            return source;
        }

        void Update()
        {
            Indoors = IsIndoors();
            bool power = HeistState.Instance == null || HeistState.Instance.PowerOn;
            float step = FadePerSecond * Time.deltaTime;
            streetMix = Mathf.MoveTowards(streetMix, Indoors ? StreetIndoors : 1f, step);
            buildingMix = Mathf.MoveTowards(buildingMix, !power ? 0f : Indoors ? 1f : BuildingOutdoors, step);
            Apply();
        }

        void Apply()
        {
            float bus = AudioBus.Volume(Bus.Ambience);
            Street.volume = bus * StreetGain * streetMix;
            Building.volume = bus * BuildingGain * buildingMix;
        }

        bool IsIndoors()
        {
            Vector3 at = listener != null ? listener.position : transform.position;
            return Physics.Raycast(at, Vector3.up, CeilingProbe, Mask, QueryTriggerInteraction.Ignore);
        }
    }
}
