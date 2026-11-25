using System;
using UnityEngine;

namespace DryRun.Heist
{
    public static class Noise
    {
        public static event Action<Vector3, float> Emitted;

        public static void Emit(Vector3 position, float radius) => Emitted?.Invoke(position, radius);
    }
}
