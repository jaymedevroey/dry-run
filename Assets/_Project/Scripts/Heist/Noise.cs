using System;
using UnityEngine;

namespace DryRun.Heist
{
    public enum NoiseSource { Unknown, Footstep, Door, Tool, Glass, Voice, Alarm }

    public readonly struct NoiseEvent
    {
        public readonly Vector3 Position;
        public readonly float Radius;
        public readonly NoiseSource Source;
        public readonly UnityEngine.Object Emitter;   // the component that made it, or null
        public readonly bool ByPlayer;                // every M4 emitter is the player's act

        public NoiseEvent(Vector3 position, float radius, NoiseSource source, UnityEngine.Object emitter, bool byPlayer)
        {
            Position = position;
            Radius = radius;
            Source = source;
            Emitter = emitter;
            ByPlayer = byPlayer;
        }
    }

    public static class Noise
    {
        public static event Action<Vector3, float> Emitted;   // unchanged: guards listen
        public static event Action<NoiseEvent> Heard;          // audio and feedback listen

        public static void Emit(Vector3 position, float radius) =>
            Emit(new NoiseEvent(position, radius, NoiseSource.Unknown, null, true));

        // Raises Emitted, then Heard.
        public static void Emit(in NoiseEvent e)
        {
            // Admin mode: the player's own noise still plays and shows, but no guard hears it.
            if (!(Admin.On && e.ByPlayer)) Emitted?.Invoke(e.Position, e.Radius);
            Heard?.Invoke(e);
        }
    }
}
