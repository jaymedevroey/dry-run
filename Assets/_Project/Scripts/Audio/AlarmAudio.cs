using DryRun.Heist;
using UnityEngine;

namespace DryRun.Audio
{
    // M6.07, GDD 13.2 and 13.3. The siren sounds exactly while AlarmPanel.Sounding (a loud alarm with power: it stops
    // with the power, and a silent alarm never starts it). The keypad beeps at the keypad, once a second, while the entry
    // delay runs and the keypad has power. Neither is a Noise event: guards are told by the panel, not by ear.
    // The siren comes from the panel's internal sounder at the keypad (L1 has no bell box object yet).
    public sealed class AlarmAudio : MonoBehaviour
    {
        public const float SirenFullWithin = 10f, SirenRadius = 60f;
        public const float BeepFullWithin = 1f, BeepRadius = 15f;

        public AudioSource Siren { get; private set; }
        public AudioSource Beep { get; private set; }

        // What the package commanded (true between its Play and Stop), independent of an audio device.
        public bool SirenOn { get; private set; }
        public bool BeepOn { get; private set; }

        AlarmPanel boundPanel;

        void Awake()
        {
            Siren = Make("Siren", "alarm.siren", SirenRadius, SirenFullWithin);
            Beep = Make("Keypad Beep", "alarm.keypad", BeepRadius, BeepFullWithin);
        }

        AudioSource Make(string name, string key, float radius, float fullWithin)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            AudioSource source = go.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.loop = true;
            source.clip = SynthBank.Clip(key);
            NoiseAudio.Spatialise(source, radius, fullWithin);
            return source;
        }

        void Update()
        {
            AlarmPanel panel = AlarmPanel.Instance;
            if (panel != boundPanel) Bind(panel);
            Siren.volume = Beep.volume = AudioBus.Volume(Bus.Sfx);
            Set(Siren, panel != null && panel.Sounding, SirenOn, on => SirenOn = on);
            Set(Beep, panel != null && panel.Powered && panel.EntryDelayRemaining > 0f, BeepOn, on => BeepOn = on);
        }

        void OnDisable()
        {
            if (SirenOn) Siren.Stop();
            if (BeepOn) Beep.Stop();
            SirenOn = BeepOn = false;
        }

        // Both sources sit at the panel's keypad (the panel object itself when it has none).
        void Bind(AlarmPanel panel)
        {
            boundPanel = panel;
            if (panel == null) return;
            Vector3 at = panel.transform.position;
            foreach (Keypad keypad in FindObjectsByType<Keypad>(FindObjectsInactive.Exclude))
                if (keypad.panel == panel || keypad.panel == null)
                {
                    at = keypad.transform.position;
                    break;
                }

            Siren.transform.position = at;
            Beep.transform.position = at;
        }

        static void Set(AudioSource source, bool wanted, bool on, System.Action<bool> store)
        {
            if (wanted == on) return;
            if (wanted) AudioDirector.Play(source);
            else source.Stop();
            store(wanted);
        }
    }
}
