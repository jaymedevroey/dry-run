using System;
using System.Collections.Generic;

namespace DryRun.Audio
{
    // How SynthBank builds a clip. One generator per kind; the patch fields mean what each generator's comment says.
    public enum SynthKind
    {
        Footstep, DoorOpen, DoorClose, Knock, PickTicks, CrowbarCrack, DrillLoop, CutterScrape, GlassSmash, Beep, Siren,
        DialClicks, StreetBed, BuildingBed
    }

    // One clip's synthesis parameters. Everything a later pass tunes by ear lives here, nowhere in SynthBank.
    [Serializable]
    public struct SynthPatch
    {
        public string key;        // the clip key (SynthBank.Clip, AudioClip.name)
        public SynthKind kind;
        public string imitates;   // what it stands in for, for the slice report
        public float seconds;     // clip length
        public float peak;        // the clip is normalised to this peak (full scale 1); kept low on purpose
        public float low;         // low-pass corner, Hz (0: none)
        public float high;        // high-pass corner, Hz (0: none)
        public float tone;        // a pitch, Hz (kind-specific)
        public float tone2;       // a second pitch, Hz (kind-specific)
        public float decay;       // main envelope time constant, s
        public float density;     // events per second (ticks, grains, tinkles, cars) or a mix level (kind-specific)
        public bool loop;         // made seamless and played looped
    }

    // M6.07 in-repo placeholder (rule 5, GDD 14.5): synthesised in code, deterministic, never presented as final.
    // Nobody has listened to these yet: the values below are first guesses from the physics of each sound, to be tuned
    // by ear, and every one is replaced by an outside recording when the owner allows outside files (ART_BIBLE 10).
    // Peaks are conservative so a first run on the owner's speakers is not loud (with the bus gains of AudioBus).
    public static class SynthPatches
    {
        public const int SampleRate = 44100;
        public const int FootstepVariations = 4;

        public static readonly IReadOnlyList<SynthPatch> All = Build();

        public static string StepKey(Surface surface, int variation) =>
            "step." + SurfaceMap.Name(surface) + "." + variation;

        static SynthPatch[] Build()
        {
            var list = new List<SynthPatch>();

            // Footsteps: heel and toe noise bursts through a band (low, high), decay per surface; tone/tone2 a ring
            // (tile: a glaze click; metal: two plate modes); density: grit grains per second (paving, concrete).
            Steps(list, Surface.Tile, "hard heel on ceramic tile", low: 6500f, high: 450f, decay: 0.020f, tone: 2600f, tone2: 0f, grit: 0f, peak: 0.50f);
            Steps(list, Surface.Vinyl, "rubber sole on sheet vinyl", low: 1800f, high: 120f, decay: 0.032f, tone: 0f, tone2: 0f, grit: 0f, peak: 0.38f);
            Steps(list, Surface.Concrete, "shoe on bare concrete", low: 2600f, high: 90f, decay: 0.028f, tone: 0f, tone2: 0f, grit: 60f, peak: 0.45f);
            Steps(list, Surface.Paving, "shoe on wet paving slabs", low: 3600f, high: 140f, decay: 0.030f, tone: 0f, tone2: 0f, grit: 120f, peak: 0.45f);
            Steps(list, Surface.Metal, "shoe on steel tread or rung", low: 5000f, high: 200f, decay: 0.026f, tone: 410f, tone2: 1130f, grit: 0f, peak: 0.50f);

            // Doors. Open: latch click (high), then a creak gliding tone -> tone2 Hz over the swing. Close: thud (low)
            // with a 70 Hz body, latch click after 30 ms.
            list.Add(new SynthPatch { key = "door.open", kind = SynthKind.DoorOpen, imitates = "latch and hinge creak of a timber door", seconds = 0.85f, peak = 0.45f, low = 500f, high = 2500f, tone = 170f, tone2 = 240f, decay = 0.006f });
            list.Add(new SynthPatch { key = "door.close", kind = SynthKind.DoorClose, imitates = "timber door shutting on its latch", seconds = 0.55f, peak = 0.50f, low = 260f, high = 2500f, tone = 70f, decay = 0.07f });
            list.Add(new SynthPatch { key = "misc.knock", kind = SynthKind.Knock, imitates = "a dull knock (a noise of unknown source)", seconds = 0.30f, peak = 0.40f, low = 400f, tone = 110f, decay = 0.05f });

            // Tools, each one clip per Noise event. Continuous tools emit every LockHold.NoiseInterval (0.5 s), so their
            // clips are 0.5 s long and join into a continuous sound while the work goes on.
            list.Add(new SynthPatch { key = "tool.pick", kind = SynthKind.PickTicks, imitates = "tension wrench and pick ticking in a pin tumbler", seconds = 0.5f, peak = 0.30f, high = 3000f, tone = 3300f, decay = 0.004f, density = 7f });
            list.Add(new SynthPatch { key = "tool.crowbar", kind = SynthKind.CrowbarCrack, imitates = "a door frame giving under a crowbar", seconds = 0.75f, peak = 0.60f, low = 900f, high = 300f, tone = 90f, decay = 0.045f, density = 70f });
            list.Add(new SynthPatch { key = "tool.drill", kind = SynthKind.DrillLoop, imitates = "a cordless drill biting hardened steel", seconds = 0.5f, peak = 0.45f, low = 5200f, high = 1400f, tone = 180f, tone2 = 36f, density = 18f, loop = true });
            list.Add(new SynthPatch { key = "tool.cutter", kind = SynthKind.CutterScrape, imitates = "a carbide glass cutter scoring a pane", seconds = 0.5f, peak = 0.30f, low = 7000f, high = 2500f, tone = 2800f, tone2 = 6f, density = 4f, loop = true });
            list.Add(new SynthPatch { key = "glass.smash", kind = SynthKind.GlassSmash, imitates = "a laminated shop pane smashed with a crowbar", seconds = 1.4f, peak = 0.60f, low = 3000f, high = 500f, tone = 2500f, tone2 = 7500f, decay = 0.03f, density = 50f });

            // Alarm. Beep: tone Hz for decay seconds once per clip (looped: 1 Hz). Siren: a two-tone sounder, tone and
            // tone2 alternating every density seconds; integer cycles per clip so the loop is seamless.
            list.Add(new SynthPatch { key = "alarm.keypad", kind = SynthKind.Beep, imitates = "alarm keypad entry-delay beep (GDD 13.3)", seconds = 1.0f, peak = 0.30f, tone = 2000f, decay = 0.08f, loop = true });
            list.Add(new SynthPatch { key = "alarm.siren", kind = SynthKind.Siren, imitates = "two-tone intruder alarm sounder", seconds = 2.0f, peak = 0.45f, tone = 800f, tone2 = 970f, density = 0.25f, loop = true });
            list.Add(new SynthPatch { key = "safe.dial", kind = SynthKind.DialClicks, imitates = "a combination dial turning through its wheels", seconds = 0.8f, peak = 0.30f, high = 2500f, tone = 1800f, tone2 = 600f, decay = 0.002f, density = 8f });

            // Ambience beds, looped. Street: brown-noise rumble below low Hz, plus density cars per second passing as
            // band noise (high..tone Hz). Building: mains hum at tone Hz and harmonics, plus HVAC hiss at density level.
            list.Add(new SynthPatch { key = "amb.street.day", kind = SynthKind.StreetBed, imitates = "a town street by day: rumble and steady traffic", seconds = 8f, peak = 0.45f, low = 150f, high = 120f, tone = 900f, density = 0.65f, loop = true });
            list.Add(new SynthPatch { key = "amb.street.night", kind = SynthKind.StreetBed, imitates = "the same street at night: low rumble, a car now and then", seconds = 8f, peak = 0.25f, low = 120f, high = 120f, tone = 800f, density = 0.13f, loop = true });
            list.Add(new SynthPatch { key = "amb.building.day", kind = SynthKind.BuildingBed, imitates = "shop interior by day: 50 Hz hum and HVAC", seconds = 4f, peak = 0.30f, low = 1800f, high = 200f, tone = 50f, density = 0.30f, loop = true });
            list.Add(new SynthPatch { key = "amb.building.night", kind = SynthKind.BuildingBed, imitates = "the closed shop at night: fridge-quiet mains hum, HVAC off", seconds = 4f, peak = 0.16f, low = 1800f, high = 200f, tone = 50f, density = 0f, loop = true });

            return list.ToArray();
        }

        static void Steps(List<SynthPatch> list, Surface surface, string imitates, float low, float high, float decay,
            float tone, float tone2, float grit, float peak)
        {
            for (int i = 0; i < FootstepVariations; i++)
                list.Add(new SynthPatch
                {
                    key = StepKey(surface, i), kind = SynthKind.Footstep, imitates = imitates + ", variation " + i,
                    seconds = tone2 > 0f ? 0.34f : 0.24f, peak = peak, low = low, high = high, tone = tone, tone2 = tone2,
                    decay = decay, density = grit,
                });
        }
    }
}
