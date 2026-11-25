using UnityEngine;

namespace DryRun.UI
{
    // IMGUI drawing primitives for the plan board: filled rects, lines at any angle, discs and rings. Lines are drawn
    // as a rotated strip on top of the current GUI.matrix, so they follow the board's 1280 x 720 scaling.
    public static class BoardDraw
    {
        static Texture2D disc;
        static Texture2D ring;

        // While set, everything drawn here is cut to this rect (the plan area): fills are intersected, lines are
        // clipped, discs and rings outside it are skipped.
        public static Rect? Clip;

        public static bool Shows(Vector2 point) => !Clip.HasValue || Clip.Value.Contains(point);

        public static Texture2D Disc => disc != null ? disc : (disc = Circle(64, 0f));
        public static Texture2D Ring => ring != null ? ring : (ring = Circle(64, 0.72f));

        public static void Fill(Rect rect, Color color)
        {
            if (Clip.HasValue)
            {
                Rect c = Clip.Value;
                rect = Rect.MinMaxRect(Mathf.Max(rect.xMin, c.xMin), Mathf.Max(rect.yMin, c.yMin), Mathf.Min(rect.xMax, c.xMax), Mathf.Min(rect.yMax, c.yMax));
                if (rect.width <= 0f || rect.height <= 0f) return;
            }

            Paint(rect, Texture2D.whiteTexture, color);
        }

        public static void Draw(Rect rect, Texture texture, Color color)
        {
            if (!Shows(rect.center)) return;
            Paint(rect, texture, color);
        }

        static void Paint(Rect rect, Texture texture, Color color)
        {
            Color previous = GUI.color;
            GUI.color = color;
            GUI.DrawTexture(rect, texture);
            GUI.color = previous;
        }

        public static void Line(Vector2 a, Vector2 b, float width, Color color)
        {
            if (Clip.HasValue && !ClipSegment(Clip.Value, ref a, ref b)) return;
            Vector2 d = b - a;
            float length = d.magnitude;
            if (length < 0.01f) return;
            Matrix4x4 saved = GUI.matrix;
            GUI.matrix = saved * Matrix4x4.TRS(a, Quaternion.Euler(0f, 0f, Mathf.Atan2(d.y, d.x) * Mathf.Rad2Deg), Vector3.one);
            Paint(new Rect(0f, -width * 0.5f, length, width), Texture2D.whiteTexture, color);
            GUI.matrix = saved;
        }

        // Liang-Barsky: cuts the segment to the rect; false when nothing of it is inside.
        static bool ClipSegment(Rect r, ref Vector2 a, ref Vector2 b)
        {
            float t0 = 0f, t1 = 1f;
            Vector2 d = b - a;
            float[] p = { -d.x, d.x, -d.y, d.y };
            float[] q = { a.x - r.xMin, r.xMax - a.x, a.y - r.yMin, r.yMax - a.y };
            for (int i = 0; i < 4; i++)
            {
                if (Mathf.Approximately(p[i], 0f))
                {
                    if (q[i] < 0f) return false;
                    continue;
                }

                float t = q[i] / p[i];
                if (p[i] < 0f) t0 = Mathf.Max(t0, t);
                else t1 = Mathf.Min(t1, t);
                if (t0 > t1) return false;
            }

            Vector2 start = a + d * t0;
            b = a + d * t1;
            a = start;
            return true;
        }

        public static void Dashed(Vector2 a, Vector2 b, float width, float dash, Color color)
        {
            float length = Vector2.Distance(a, b);
            if (length < 0.01f) return;
            Vector2 step = (b - a) / length;
            for (float at = 0f; at < length; at += dash * 2f)
                Line(a + step * at, a + step * Mathf.Min(length, at + dash), width, color);
        }

        public static void Outline(Rect rect, float width, Color color)
        {
            Fill(new Rect(rect.x, rect.y, rect.width, width), color);
            Fill(new Rect(rect.x, rect.yMax - width, rect.width, width), color);
            Fill(new Rect(rect.x, rect.y, width, rect.height), color);
            Fill(new Rect(rect.xMax - width, rect.y, width, rect.height), color);
        }

        public static void Dot(Vector2 centre, float radius, Color color) =>
            Draw(new Rect(centre.x - radius, centre.y - radius, radius * 2f, radius * 2f), Disc, color);

        public static void Circle(Vector2 centre, float radius, Color color) =>
            Draw(new Rect(centre.x - radius, centre.y - radius, radius * 2f, radius * 2f), Ring, color);

        // An arrow head pointing from a to b, at b.
        public static void Arrow(Vector2 a, Vector2 b, float size, float width, Color color)
        {
            Vector2 d = (b - a).normalized;
            Vector2 n = new Vector2(-d.y, d.x);
            Line(b, b - d * size + n * size * 0.6f, width, color);
            Line(b, b - d * size - n * size * 0.6f, width, color);
        }

        static Texture2D Circle(int size, float inner)
        {
            var texture = new Texture2D(size, size, TextureFormat.RGBA32, false) { hideFlags = HideFlags.HideAndDontSave, filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            float r = size * 0.5f;
            var pixels = new Color32[size * size];
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                {
                    float d = Vector2.Distance(new Vector2(x + 0.5f, y + 0.5f), new Vector2(r, r)) / r;
                    float outer = Mathf.Clamp01((1f - d) * r);
                    float hole = inner > 0f ? Mathf.Clamp01((d - inner) * r) : 1f;
                    pixels[y * size + x] = new Color32(255, 255, 255, (byte)(255f * outer * hole));
                }

            texture.SetPixels32(pixels);
            texture.Apply();
            return texture;
        }
    }
}
