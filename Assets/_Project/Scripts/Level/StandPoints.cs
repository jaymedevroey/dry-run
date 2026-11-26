using System;
using UnityEngine;

namespace DryRun.Level
{
    // M6.04: the reference views of the level (ART_BIBLE 5.1, TDD 8e.8): one per room plus the street, the side
    // passage, the alley and the roof, eye 1.65 m above the floor, facing the room centre. The lighting tests measure
    // exposure from them; the perf capture stands at them.
    public sealed class StandPoints : MonoBehaviour
    {
        public const float EyeHeight = 1.65f;

        // place: "street", "showroom" (front of house) or "back" (back of house), the ART_BIBLE 5.1 rows.
        // litByDay: false for the rooms whose lights stay off while the shop is open (stockroom, strong room,
        // stairs, basement); they are measured against the dark band in both phases.
        [Serializable]
        public struct Point
        {
            public string name;
            public string place;
            public bool litByDay;
            public Vector3 eye;
            public float yaw, pitch;
            public Quaternion Rotation => Quaternion.Euler(pitch, yaw, 0f);
        }

        public Point[] points;

        public static StandPoints Find() => FindAnyObjectByType<StandPoints>();

        // Renders the camera into a linear half-float target and returns the pixels (post and tonemapping applied when
        // the camera has them on). The camera's own target is restored.
        public static Color[] Render(Camera camera, int width, int height)
        {
            var descriptor = new RenderTextureDescriptor(width, height, RenderTextureFormat.ARGBHalf, 24) { sRGB = false, msaaSamples = 1 };
            RenderTexture target = RenderTexture.GetTemporary(descriptor);
            RenderTexture previous = camera.targetTexture;
            RenderTexture active = RenderTexture.active;
            camera.targetTexture = target;
            camera.Render();
            camera.targetTexture = previous;

            RenderTexture.active = target;
            var image = new Texture2D(width, height, TextureFormat.RGBAHalf, false, true);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply(false);
            RenderTexture.active = active;
            Color[] pixels = image.GetPixels();
            DestroyImmediate(image);
            RenderTexture.ReleaseTemporary(target);
            return pixels;
        }

        public static float Luminance(Color c) => 0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b;

        // Geometric mean of the pixel luminance (exp of the mean log), the ART_BIBLE 5.1 measure.
        public static float MeanLogLuminance(Color[] pixels)
        {
            double sum = 0;
            foreach (Color c in pixels) sum += Math.Log(Math.Max(Luminance(c), 1e-4f));
            return (float)Math.Exp(sum / Math.Max(1, pixels.Length));
        }

        public static float MeanLogLuminance(Camera camera, int width = 480, int height = 270) =>
            MeanLogLuminance(Render(camera, width, height));
    }
}