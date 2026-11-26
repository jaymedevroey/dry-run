using System;
using System.Collections.Generic;
using System.Diagnostics;
using UnityEngine;

namespace DryRun.Audio
{
    // M6.07 in-repo placeholder audio (GDD 14.5, TDD 8e.5). Every clip is synthesised at runtime from SynthPatches:
    // 44.1 kHz mono, deterministic (a private xorshift generator seeded from the key: no UnityEngine.Random or
    // System.Random state is read or advanced), so Hash(key) is the same in every run and every domain.
    // Samples are made once per domain and cached; Clip(key) wraps them in an AudioClip on first use.
    public static class SynthBank
    {
        public const int SampleRate = SynthPatches.SampleRate;

        static readonly Dictionary<string, SynthPatch> patches = new Dictionary<string, SynthPatch>();
        static readonly Dictionary<string, float[]> samples = new Dictionary<string, float[]>();
        static readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
        static readonly List<string> keys = new List<string>();

        static SynthBank()
        {
            foreach (SynthPatch patch in SynthPatches.All)
            {
                patches.Add(patch.key, patch);
                keys.Add(patch.key);
            }
        }

        public static IReadOnlyList<string> Keys => keys;
        public static bool Has(string key) => key != null && patches.ContainsKey(key);
        public static SynthPatch Patch(string key) => patches[key];

        // The synthesised samples of a key (cached; do not modify).
        public static float[] Samples(string key)
        {
            if (samples.TryGetValue(key, out float[] data)) return data;
            data = Generate(patches[key]);
            samples.Add(key, data);
            return data;
        }

        // The clip of a key, named after it. Null for an unknown key or when the audio system refuses the clip.
        public static AudioClip Clip(string key)
        {
            if (!Has(key)) return null;
            if (clips.TryGetValue(key, out AudioClip clip) && clip != null) return clip;
            float[] data = Samples(key);
            try
            {
                clip = AudioClip.Create(key, data.Length, 1, SampleRate, false);
                clip.SetData(data, 0);
                clip.hideFlags = HideFlags.HideAndDontSave;   // survives UnloadUnusedAssets; the bank owns it
            }
            catch (Exception e)
            {
                UnityEngine.Debug.LogWarning($"[DryRun] Audio: clip {key} not created ({e.Message})");
                clip = null;
            }

            clips[key] = clip;
            return clip;
        }

        // FNV-1a over the samples quantised to 16 bits: the determinism check (TDD 8e.5).
        public static uint Hash(string key)
        {
            uint hash = 2166136261u;
            foreach (float s in Samples(key))
            {
                int q = Mathf.RoundToInt(Mathf.Clamp(s, -1f, 1f) * 32767f);
                hash = (hash ^ (uint)(q & 0xFF)) * 16777619u;
                hash = (hash ^ (uint)((q >> 8) & 0xFF)) * 16777619u;
            }

            return hash;
        }

        // Synthesises every key that is not cached yet; returns the milliseconds it took on this thread.
        public static double Preload()
        {
            var watch = Stopwatch.StartNew();
            foreach (string key in keys) Samples(key);
            return watch.Elapsed.TotalMilliseconds;
        }

        // Drops every cached sample and clip (the determinism test regenerates from scratch).
        public static void ClearCache()
        {
            foreach (AudioClip clip in clips.Values)
                if (clip != null) UnityEngine.Object.DestroyImmediate(clip);
            clips.Clear();
            samples.Clear();
        }

        // ------------------------------------------------------------------------------------------------------------
        // Synthesis. Pure: the result depends on the patch alone.

        public static float[] Generate(SynthPatch p)
        {
            var rng = new XorShift(Seed(p.key));
            int n = Mathf.Max(1, Mathf.RoundToInt(p.seconds * SampleRate));
            float[] buffer;
            switch (p.kind)
            {
                case SynthKind.Footstep: buffer = Footstep(p, n, ref rng); break;
                case SynthKind.DoorOpen: buffer = DoorOpen(p, n, ref rng); break;
                case SynthKind.DoorClose: buffer = DoorClose(p, n, ref rng, true); break;
                case SynthKind.Knock: buffer = DoorClose(p, n, ref rng, false); break;
                case SynthKind.PickTicks: buffer = PickTicks(p, n, ref rng); break;
                case SynthKind.CrowbarCrack: buffer = CrowbarCrack(p, n, ref rng); break;
                case SynthKind.DrillLoop: buffer = Looped(p, n, ref rng, DrillLoop); break;
                case SynthKind.CutterScrape: buffer = Looped(p, n, ref rng, CutterScrape); break;
                case SynthKind.GlassSmash: buffer = GlassSmash(p, n, ref rng); break;
                case SynthKind.Beep: buffer = Beep(p, n); break;
                case SynthKind.Siren: buffer = Siren(p, n); break;
                case SynthKind.DialClicks: buffer = DialClicks(p, n, ref rng); break;
                case SynthKind.StreetBed: buffer = Looped(p, n, ref rng, StreetBed); break;
                case SynthKind.BuildingBed: buffer = Looped(p, n, ref rng, BuildingBed); break;
                default: buffer = new float[n]; break;
            }

            Normalise(buffer, p.peak);
            return buffer;
        }

        delegate void Writer(SynthPatch p, float[] buffer, ref XorShift rng);

        // Generates n plus a crossfade tail and folds the tail onto the head, so sample n-1 runs on into sample 0.
        static float[] Looped(SynthPatch p, int n, ref XorShift rng, Writer write)
        {
            int fade = Mathf.Min(n / 4, SampleRate / 50);   // 20 ms
            var raw = new float[n + fade];
            write(p, raw, ref rng);
            var looped = new float[n];
            Array.Copy(raw, looped, n);
            for (int i = 0; i < fade; i++)
            {
                float w = (float)i / fade;
                looped[i] = raw[i] * w + raw[n + i] * (1f - w);
            }

            return looped;
        }

        // Heel and toe bursts of band-limited noise; an optional ring (tile glaze, metal plate modes); optional grit.
        static float[] Footstep(SynthPatch p, int n, ref XorShift rng)
        {
            var b = new float[n];
            float vary = 1f + rng.Range(-0.12f, 0.12f);
            float decay = p.decay * vary;
            float toeAt = 0.055f + rng.Range(0f, 0.03f);
            float toeGain = 0.45f + rng.Range(0f, 0.2f);
            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate;
                b[i] = rng.Noise() * (Burst(t, 0f, decay) + toeGain * Burst(t, toeAt, decay * 0.8f));
            }

            LowPass(b, p.low * vary);
            HighPass(b, p.high);
            if (p.tone > 0f) Ring(b, 0f, p.tone * vary, p.tone2 > 0f ? 0.10f : 0.012f, 0.35f);
            if (p.tone2 > 0f)
            {
                Ring(b, 0f, p.tone2 * vary, 0.06f, 0.2f);
                Ring(b, toeAt, p.tone * vary, 0.08f, 0.2f);
            }

            Grains(b, p.density * p.seconds, 0f, 0.12f, 0.25f, ref rng);
            return b;
        }

        static float[] DoorOpen(SynthPatch p, int n, ref XorShift rng)
        {
            var b = new float[n];
            Click(b, 0f, p.decay, 0.8f, ref rng);
            HighPass(b, p.high);
            var creak = new float[n];
            float phase = 0f, start = 0.08f, end = p.seconds - 0.05f;
            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate;
                if (t < start || t > end) continue;
                float u = (t - start) / (end - start);
                float f = Mathf.Lerp(p.tone, p.tone2, u) * (1f + 0.04f * Mathf.Sin(2f * Mathf.PI * 7f * t));
                phase += 2f * Mathf.PI * f / SampleRate;
                float hump = Mathf.Sin(Mathf.PI * u);
                // Stick-slip: a buzzy tone (soft-clipped harmonics) under a little swish of air.
                creak[i] = hump * (0.25f * (float)Math.Tanh(3f * Mathf.Sin(phase)) + 0.08f * rng.Noise());
            }

            LowPass(creak, p.low * 4f);
            for (int i = 0; i < n; i++) b[i] += creak[i];
            return b;
        }

        static float[] DoorClose(SynthPatch p, int n, ref XorShift rng, bool latch)
        {
            var b = new float[n];
            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate;
                b[i] = rng.Noise() * Burst(t, 0f, p.decay);
            }

            LowPass(b, p.low);
            Ring(b, 0f, p.tone, p.decay * 1.4f, 0.6f);
            if (!latch) return b;
            var click = new float[n];
            Click(click, 0.03f, 0.005f, 0.45f, ref rng);
            HighPass(click, p.high);
            for (int i = 0; i < n; i++) b[i] += click[i];
            return b;
        }

        static float[] PickTicks(SynthPatch p, int n, ref XorShift rng)
        {
            var b = new float[n];
            int ticks = Mathf.Max(1, Mathf.RoundToInt(p.density * p.seconds));
            for (int k = 0; k < ticks; k++)
            {
                float at = (k + rng.Range(0.1f, 0.8f)) * p.seconds / ticks;
                float gain = rng.Range(0.5f, 1f);
                Click(b, at, p.decay, gain, ref rng);
                Ring(b, at, p.tone * rng.Range(0.9f, 1.1f), 0.01f, 0.3f * gain);
            }

            HighPass(b, p.high);
            return b;
        }

        static float[] CrowbarCrack(SynthPatch p, int n, ref XorShift rng)
        {
            var b = new float[n];
            const float crackAt = 0.18f;
            var strain = new float[n];
            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate;
                if (t < crackAt) strain[i] = rng.Noise() * 0.3f * (t / crackAt);
                b[i] = rng.Noise() * Burst(t, crackAt, p.decay);
            }

            LowPass(strain, p.low);
            HighPass(b, p.high);
            for (int i = 0; i < n; i++) b[i] += strain[i];
            Ring(b, crackAt, p.tone, 0.08f, 0.7f);
            // Splinters: grains thinning out after the crack.
            int grains = Mathf.RoundToInt(p.density * 0.3f);
            for (int k = 0; k < grains; k++)
            {
                float at = crackAt + 0.3f * rng.Value() * rng.Value();
                Click(b, at, 0.002f, rng.Range(0.1f, 0.4f), ref rng);
            }

            return b;
        }

        // Motor (tone Hz, harmonics 1..10 at 1/k, amplitude-modulated at tone2 Hz) and grinding band noise pulsed at
        // density Hz. All rates are whole cycles per clip.
        static void DrillLoop(SynthPatch p, float[] b, ref XorShift rng)
        {
            var grind = new float[b.Length];
            for (int i = 0; i < b.Length; i++) grind[i] = rng.Noise();
            LowPass(grind, p.low);
            HighPass(grind, p.high);
            for (int i = 0; i < b.Length; i++)
            {
                float t = (float)i / SampleRate;
                float motor = 0f;
                for (int k = 1; k <= 10; k++) motor += Mathf.Sin(2f * Mathf.PI * p.tone * k * t) / k;
                motor *= 0.35f * (1f + 0.2f * Mathf.Sin(2f * Mathf.PI * p.tone2 * t));
                b[i] = motor + grind[i] * (0.6f + 0.4f * Mathf.Sin(2f * Mathf.PI * p.density * t));
            }
        }

        static void CutterScrape(SynthPatch p, float[] b, ref XorShift rng)
        {
            for (int i = 0; i < b.Length; i++) b[i] = rng.Noise();
            LowPass(b, p.low);
            HighPass(b, p.high);
            for (int i = 0; i < b.Length; i++)
            {
                float t = (float)i / SampleRate;
                b[i] = b[i] * (0.6f + 0.4f * Mathf.Sin(2f * Mathf.PI * p.density * t))
                    + 0.15f * Mathf.Sin(2f * Mathf.PI * p.tone * t) * (0.5f + 0.5f * Mathf.Sin(2f * Mathf.PI * p.tone2 * t));
            }
        }

        static float[] GlassSmash(SynthPatch p, int n, ref XorShift rng)
        {
            var b = new float[n];
            var crunch = new float[n];
            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate;
                b[i] = rng.Noise() * Burst(t, 0f, p.decay);
                crunch[i] = rng.Noise() * 0.5f * Burst(t, 0.005f, 0.15f);
            }

            HighPass(b, p.high);
            LowPass(crunch, p.low);
            for (int i = 0; i < n; i++) b[i] += crunch[i];
            // Tinkles: short decaying partials, thinning out exponentially as the shards settle.
            int count = Mathf.RoundToInt(p.density);
            for (int k = 0; k < count; k++)
            {
                float at = Mathf.Min(p.seconds - 0.1f, -0.35f * Mathf.Log(1f - rng.Value() * 0.98f));
                float f = rng.Range(p.tone, p.tone2);
                Ring(b, at, f, rng.Range(0.02f, 0.06f), rng.Range(0.15f, 0.5f) * Mathf.Exp(-at / 0.6f));
            }

            return b;
        }

        static float[] Beep(SynthPatch p, int n)
        {
            var b = new float[n];
            int on = Mathf.RoundToInt(p.decay * SampleRate), ramp = SampleRate * 3 / 1000;
            for (int i = 0; i < on && i < n; i++)
            {
                float edge = Mathf.Clamp01(Mathf.Min(i, on - 1 - i) / (float)ramp);
                b[i] = edge * Mathf.Sin(2f * Mathf.PI * p.tone * i / SampleRate);
            }

            return b;
        }

        // Square-ish (odd harmonics) tone alternating between tone and tone2 every density seconds, phase-continuous.
        static float[] Siren(SynthPatch p, int n)
        {
            var b = new float[n];
            double phase = 0.0;
            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate;
                float f = Mathf.FloorToInt(t / p.density) % 2 == 0 ? p.tone : p.tone2;
                phase += 2.0 * Math.PI * f / SampleRate;
                b[i] = (float)(Math.Sin(phase) + 0.33 * Math.Sin(3.0 * phase) + 0.2 * Math.Sin(5.0 * phase));
            }

            return b;
        }

        static float[] DialClicks(SynthPatch p, int n, ref XorShift rng)
        {
            var b = new float[n];
            int clicks = Mathf.Max(2, Mathf.RoundToInt(p.density * (p.seconds - 0.2f)));
            for (int k = 0; k < clicks; k++)
            {
                float at = 0.02f + k * (p.seconds - 0.2f) / clicks + rng.Range(0f, 0.015f);
                bool last = k == clicks - 1;
                Click(b, at, p.decay, last ? 1f : 0.6f, ref rng);
                Ring(b, at, last ? p.tone2 : p.tone, last ? 0.03f : 0.006f, last ? 0.5f : 0.25f);
            }

            HighPass(b, p.high * 0.2f);
            return b;
        }

        // Brown-noise rumble below p.low; cars as band noise (p.high..p.tone) under Gaussian swells that wrap around
        // the loop, density cars per second.
        static void StreetBed(SynthPatch p, float[] b, ref XorShift rng)
        {
            int n = b.Length;
            var traffic = new float[n];
            float brown = 0f;
            for (int i = 0; i < n; i++)
            {
                brown = 0.995f * brown + 0.05f * rng.Noise();
                b[i] = brown;
                traffic[i] = rng.Noise();
            }

            LowPass(b, p.low);
            LowPass(traffic, p.tone);
            HighPass(traffic, p.high);
            int cars = Mathf.Max(1, Mathf.RoundToInt(p.density * p.seconds));
            var centres = new float[cars];
            var widths = new float[cars];
            var gains = new float[cars];
            for (int k = 0; k < cars; k++)
            {
                centres[k] = rng.Value() * p.seconds;
                widths[k] = rng.Range(0.8f, 1.8f);
                gains[k] = rng.Range(0.4f, 1f);
            }

            for (int i = 0; i < n; i++)
            {
                float t = (float)i / SampleRate, envelope = 0f;
                for (int k = 0; k < cars; k++)
                {
                    float d = Mathf.Abs(t - centres[k]);
                    d = Mathf.Min(d, p.seconds - d);
                    envelope += gains[k] * Mathf.Exp(-0.5f * d * d / (widths[k] * widths[k]));
                }

                b[i] = 4f * b[i] + traffic[i] * envelope;
            }
        }

        // Mains hum at tone Hz with harmonics 2, 3, 5, 7 (whole cycles per clip) and HVAC hiss at density level.
        static void BuildingBed(SynthPatch p, float[] b, ref XorShift rng)
        {
            var hiss = new float[b.Length];
            for (int i = 0; i < b.Length; i++) hiss[i] = rng.Noise();
            LowPass(hiss, p.low);
            HighPass(hiss, p.high);
            for (int i = 0; i < b.Length; i++)
            {
                float w = 2f * Mathf.PI * p.tone * i / SampleRate;
                float hum = Mathf.Sin(w) + 0.5f * Mathf.Sin(2f * w) + 0.35f * Mathf.Sin(3f * w) + 0.15f * Mathf.Sin(5f * w) + 0.08f * Mathf.Sin(7f * w);
                b[i] = 0.3f * hum + p.density * 2f * hiss[i];
            }
        }

        // ------------------------------------------------------------------------------------------------------------
        // Building blocks

        // A 2 ms attack, then exponential decay with time constant decay; 0 before at.
        static float Burst(float t, float at, float decay)
        {
            if (t < at) return 0f;
            float u = t - at;
            return (1f - Mathf.Exp(-u / 0.002f)) * Mathf.Exp(-u / decay);
        }

        static void Click(float[] b, float at, float decay, float gain, ref XorShift rng)
        {
            int start = Mathf.Max(0, Mathf.RoundToInt(at * SampleRate));
            int length = Mathf.Min(b.Length - start, Mathf.RoundToInt(decay * 8f * SampleRate) + 1);
            for (int i = 0; i < length; i++) b[start + i] += gain * rng.Noise() * Mathf.Exp(-(float)i / SampleRate / decay);
        }

        // A decaying sine partial added from at.
        static void Ring(float[] b, float at, float frequency, float decay, float gain)
        {
            int start = Mathf.Max(0, Mathf.RoundToInt(at * SampleRate));
            int length = Mathf.Min(b.Length - start, Mathf.RoundToInt(decay * 8f * SampleRate) + 1);
            for (int i = 0; i < length; i++)
            {
                float u = (float)i / SampleRate;
                b[start + i] += gain * Mathf.Sin(2f * Mathf.PI * frequency * u) * Mathf.Exp(-u / decay);
            }
        }

        // Sparse noise grains (grit under a sole), fading with the step.
        static void Grains(float[] b, float count, float from, float to, float gain, ref XorShift rng)
        {
            int grains = Mathf.RoundToInt(count);
            for (int k = 0; k < grains; k++)
            {
                float at = rng.Range(from, to);
                Click(b, at, 0.0008f, gain * rng.Value() * Mathf.Exp(-at / 0.08f), ref rng);
            }
        }

        static void LowPass(float[] b, float corner)
        {
            if (corner <= 0f) return;
            float a = 1f - Mathf.Exp(-2f * Mathf.PI * corner / SampleRate), y = 0f;
            for (int i = 0; i < b.Length; i++)
            {
                y += a * (b[i] - y);
                b[i] = y;
            }
        }

        static void HighPass(float[] b, float corner)
        {
            if (corner <= 0f) return;
            float a = 1f - Mathf.Exp(-2f * Mathf.PI * corner / SampleRate), y = 0f;
            for (int i = 0; i < b.Length; i++)
            {
                y += a * (b[i] - y);
                b[i] -= y;
            }
        }

        static void Normalise(float[] b, float peak)
        {
            float max = 0f;
            foreach (float s in b) max = Mathf.Max(max, Mathf.Abs(s));
            if (max <= 1e-9f) return;
            float scale = peak / max;
            for (int i = 0; i < b.Length; i++) b[i] *= scale;
        }

        static uint Seed(string key)
        {
            uint hash = 2166136261u;
            foreach (char c in key) hash = (hash ^ c) * 16777619u;
            return hash == 0u ? 1u : hash;
        }

        // xorshift32: the bank's own generator, so synthesis neither reads nor disturbs the game's Random state.
        struct XorShift
        {
            uint state;

            public XorShift(uint seed) { state = seed == 0u ? 1u : seed; }

            uint Next()
            {
                state ^= state << 13;
                state ^= state >> 17;
                state ^= state << 5;
                return state;
            }

            public float Value() => (Next() >> 8) * (1f / 16777216f);
            public float Noise() => Value() * 2f - 1f;
            public float Range(float min, float max) => min + (max - min) * Value();
        }
    }
}
