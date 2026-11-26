using DryRun.Player;
using UnityEngine;

namespace DryRun.Audio
{
    // M6.07 (TDD 8e.2 band 300-399). Every player gets one: it synthesises the placeholder bank once per domain, applies
    // the master volume from GameOptions to AudioListener.volume, and builds the audio rig on a root of its own in the
    // player's scene (pooled noise voices, the alarm, NPC footsteps, the ambience beds), destroyed with the player.
    // Never throws without an audio device: it only sets sources up and calls Play and Stop.
    [PlayerPart(300)]
    public sealed class AudioDirector : MonoBehaviour
    {
        public static AudioDirector Instance { get; private set; }

        // Every Play the audio package has issued this domain, for tests ("no new source plays").
        public static int SourcesStarted { get; private set; }

        // Main-thread milliseconds the first synthesis of the whole bank took (0 once cached).
        public static double SynthesisMilliseconds { get; private set; }

        public GameObject Root { get; private set; }
        public NoiseAudio Noise { get; private set; }
        public AlarmAudio Alarm { get; private set; }
        public NpcFootsteps Npcs { get; private set; }
        public Ambience Ambience { get; private set; }

        static bool synthesised;

        // A batch-mode editor (tests, CI) runs on the owner's PC, which has real output devices: every source the
        // package plays there is muted. Mute leaves clip, position, volume and roll-off as they are, so tests still
        // see what would be heard. A built player or an interactive editor is not muted.
        public static bool MutedHost => Application.isBatchMode;

        // The one place the package starts a source.
        public static void Play(AudioSource source)
        {
            SourcesStarted++;
            if (source == null) return;
            source.mute = MutedHost;
            if (source.clip != null) source.Play();
        }

        void Awake()
        {
            Instance = this;
            if (!synthesised)
            {
                synthesised = true;
                SynthesisMilliseconds = SynthBank.Preload();
                Debug.Log($"[DryRun] Audio: {SynthBank.Keys.Count} in-repo placeholder clips synthesised in {SynthesisMilliseconds:0} ms " +
                          $"(output {AudioSettings.outputSampleRate} Hz, {AudioSettings.GetConfiguration().speakerMode})");
            }

            Root = new GameObject("Audio (in-repo placeholder)");
            if (gameObject.scene.IsValid() && Root.scene != gameObject.scene)
                UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(Root, gameObject.scene);
            Noise = Root.AddComponent<NoiseAudio>();
            Alarm = Root.AddComponent<AlarmAudio>();
            Npcs = Root.AddComponent<NpcFootsteps>();
            Ambience = Root.AddComponent<Ambience>();
            var controller = GetComponent<FirstPersonController>();
            Ambience.listener = controller != null && controller.cameraPivot != null ? controller.cameraPivot : transform;
            AudioBus.Apply();
        }

        void OnEnable() => GameOptions.Changed += AudioBus.Apply;
        void OnDisable() => GameOptions.Changed -= AudioBus.Apply;

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
            if (Root != null) Destroy(Root);
        }
    }
}
