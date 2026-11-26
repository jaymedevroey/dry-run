using UnityEngine;

namespace DryRun.Audio
{
    public enum Bus { Master, Sfx, Ambience, Ui }

    // M6.07, GDD 14.5 and 14.9 #16: code-side buses until an AudioMixer asset comes with the outside audio. Master is
    // GameOptions.MasterVolume and drives AudioListener.volume; the others scale every source the audio package
    // plays on them. In-repo placeholder mix: conservative gains, because nobody has heard it yet and the first run
    // will be on the owner's speakers.
    public static class AudioBus
    {
        static readonly float[] gains = { 1f, 0.6f, 0.3f, 0.5f };   // Master (unused: options), Sfx, Ambience, Ui

        public static float Volume(Bus bus) => bus == Bus.Master ? GameOptions.MasterVolume : gains[(int)bus];

        // Master goes through GameOptions (its owner); the others are clamped to 0..1.
        public static void SetVolume(Bus bus, float volume)
        {
            if (bus == Bus.Master) GameOptions.MasterVolume = volume;
            else gains[(int)bus] = Mathf.Clamp01(volume);
        }

        public static void Apply() => AudioListener.volume = Volume(Bus.Master);
    }
}
