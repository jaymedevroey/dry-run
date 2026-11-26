using System;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Audio
{
    // M6.07, GDD 14.5 "audible 1:1": every Noise event plays exactly one pooled AudioSource at the event's position,
    // fully spatial, with a custom roll-off that is full out to FullWithin and falls linearly to silence at the event's
    // radius (maxDistance = radius). What the player hears is what a guard could hear (14.9 #18). The clip follows the
    // source: the floor under a footstep, a door's new state, the tool in the emitter's hands, glass.
    public sealed class NoiseAudio : MonoBehaviour
    {
        public const int PoolSize = 24;
        public const float FullWithin = 0.5f;

        // For tests and the slice report: the event and the source that plays it, raised once per Noise.Heard.
        public static event Action<NoiseEvent, AudioSource> Played;

        readonly AudioSource[] pool = new AudioSource[PoolSize];
        readonly float[] startedAt = new float[PoolSize];
        readonly float[] endsAt = new float[PoolSize];
        readonly Dictionary<Surface, int> nextStep = new Dictionary<Surface, int>();

        // Sources whose clip is still running by the clock (not by AudioSource.isPlaying: there may be no device).
        public int Voices
        {
            get
            {
                int busy = 0;
                for (int i = 0; i < PoolSize; i++)
                    if (endsAt[i] > Time.time) busy++;
                return busy;
            }
        }

        void Awake()
        {
            for (int i = 0; i < PoolSize; i++)
            {
                var go = new GameObject("Noise Voice " + i.ToString("00"));
                go.transform.SetParent(transform, false);
                AudioSource source = go.AddComponent<AudioSource>();
                source.playOnAwake = false;
                pool[i] = source;
                startedAt[i] = float.NegativeInfinity;
                endsAt[i] = float.NegativeInfinity;
            }
        }

        void OnEnable() => Noise.Heard += OnHeard;
        void OnDisable() => Noise.Heard -= OnHeard;

        void OnHeard(NoiseEvent e)
        {
            int slot = Take();
            AudioSource source = pool[slot];
            Spatialise(source, e.Radius, FullWithin);
            source.transform.position = e.Position;
            source.clip = SynthBank.Clip(ClipKey(e));
            source.loop = false;
            source.volume = AudioBus.Volume(Bus.Sfx) * Gain(e);
            float length = source.clip != null ? source.clip.length : 0f;
            startedAt[slot] = Time.time;
            endsAt[slot] = Time.time + length;
            AudioDirector.Play(source);
            Played?.Invoke(e, source);
        }

        // A free voice, or the one that started longest ago when all 24 are busy.
        int Take()
        {
            int oldest = 0;
            for (int i = 0; i < PoolSize; i++)
            {
                if (endsAt[i] <= Time.time) return i;
                if (startedAt[i] < startedAt[oldest]) oldest = i;
            }

            pool[oldest].Stop();
            return oldest;
        }

        string ClipKey(NoiseEvent e)
        {
            switch (e.Source)
            {
                case NoiseSource.Footstep:
                    return Step(SurfaceMap.SurfaceAt(e.Position));
                case NoiseSource.Door:
                    return e.Emitter is Door door && !door.IsOpen ? "door.close" : "door.open";
                case NoiseSource.Tool:
                    return ToolKey(e);
                case NoiseSource.Glass:
                    return "glass.smash";
                default:
                    return "misc.knock";
            }
        }

        // The tool in the emitter's hands (an Inventory: LockHold passes the worker's). Unknown: by the radius.
        static string ToolKey(NoiseEvent e)
        {
            ToolDef tool = e.Emitter is Inventory inventory ? inventory.Equipped : null;
            ToolId id = tool != null ? tool.id : e.Radius >= 8f ? ToolId.Crowbar : ToolId.LockPick;
            switch (id)
            {
                case ToolId.Crowbar: return "tool.crowbar";
                case ToolId.Drill: return "tool.drill";
                case ToolId.GlassCutter: return "tool.cutter";
                default: return "tool.pick";
            }
        }

        // Round-robin through the surface's variations: deterministic, no Random.
        public string Step(Surface surface)
        {
            nextStep.TryGetValue(surface, out int i);
            nextStep[surface] = (i + 1) % SynthPatches.FootstepVariations;
            return SynthPatches.StepKey(surface, i);
        }

        // Stance from the stride radius: sprint (>= 9 m) full, walk (>= 3.5 m) three quarters, a loaded crouch half.
        static float Gain(NoiseEvent e)
        {
            if (e.Source != NoiseSource.Footstep) return 1f;
            return e.Radius >= 9f ? 1f : e.Radius >= 3.5f ? 0.75f : 0.5f;
        }

        // Fully 3D, no Doppler, custom roll-off: 1 out to fullWithin, then linear to 0 at radius (maxDistance).
        public static void Spatialise(AudioSource source, float radius, float fullWithin)
        {
            radius = Mathf.Max(radius, 0.01f);
            source.spatialBlend = 1f;
            source.dopplerLevel = 0f;
            source.spread = 0f;
            source.minDistance = Mathf.Min(fullWithin, radius * 0.5f);
            source.maxDistance = radius;
            source.rolloffMode = AudioRolloffMode.Custom;
            source.SetCustomCurve(AudioSourceCurveType.CustomRolloff, Rolloff(radius, fullWithin));
        }

        // Over distance / maxDistance, as Unity evaluates a custom roll-off.
        public static AnimationCurve Rolloff(float radius, float fullWithin)
        {
            float knee = Mathf.Clamp(fullWithin / Mathf.Max(radius, 0.01f), 0f, 0.9f);
            float slope = -1f / (1f - knee);
            return new AnimationCurve(
                new Keyframe(0f, 1f, 0f, 0f),
                new Keyframe(knee, 1f, 0f, slope),
                new Keyframe(1f, 0f, slope, 0f));
        }
    }
}
