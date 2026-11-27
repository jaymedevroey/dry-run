using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.EditorTools
{
    // Batch 08b's unique normal maps (UV1) as Unity uses them, against Blender's reading of the same files
    // (Tools/blender/bag_normal_probe.py, written to ProbePath). For each bag state with a map:
    //   import:  the map is a normal map, linear, green as baked; the model's meshes carry UV1 and its tangents (ArtImport);
    //   decode:  the imported (compressed) texture read back through the GPU against the PNG's own bytes at the samples;
    //   frame:   at each Blender sample point, found in Unity by its UV1 (the atlas has no overlaps) and checked by its
    //            position, the normal the shader builds (interpolated normal, UV1 tangent from TEXCOORD3, B = w cross(N, T),
    //            the bilinear map value, OpenGL +Y) against Blender's MikkTSpace normal; the same with the green flipped and
    //            with UV0's tangents as controls that the samples tell the conventions apart;
    //   slots:   every submesh of the presenter prefab that has UV1 area takes the bag variant with this state's map, every
    //            other keeps its class; mapped faces without area sit on the map's flat corner.
    // GearImportTests calls Run by reflection and asserts on Problems; Lines is the measured report.
    public static class BagNormalCheck
    {
        public const string ProbePath = LevelKit.Root + "/Tests/PlayMode/Data/BagNormalProbe.json";
        public static readonly string[] States = { "Full", "Open" };
        public const float MaxMedianDeg = 2f, MaxP95Deg = 6f, MinFlippedMedianDeg = 6f;

        public static List<string> Problems = new List<string>();
        public static List<string> Lines = new List<string>();

        public static void Run()
        {
            Problems = new List<string>();
            Lines = new List<string>();
            cache.Clear();
            var root = (Dictionary<string, object>)DoorRefit.Json.Parse(File.ReadAllText(ProbePath));
            var states = (Dictionary<string, object>)root["states"];
            foreach (string state in States)
            {
                if (!states.TryGetValue(state, out object st)) { Problems.Add($"{state}: no probe in {ProbePath}"); continue; }
                Check(state, (Dictionary<string, object>)st);
            }
        }

        static float F(object o) => (float)(double)o;
        static List<object> L(object o) => (List<object>)o;
        static Vector3 V3(object o) { List<object> l = L(o); return new Vector3(F(l[0]), F(l[1]), F(l[2])); }
        static Vector2 V2(object o) { List<object> l = L(o); return new Vector2(F(l[0]), F(l[1])); }

        static void Check(string state, Dictionary<string, object> st)
        {
            string model = "SM_Gear_Bag_" + state;
            string modelPath = GearPass.AssetPathOf(model);
            string mapPath = ArtImport.UniqueNormalMap(modelPath);
            if (mapPath == null) { Problems.Add($"{model}: no unique normal map beside {modelPath}"); return; }

            // Import settings.
            var importer = (TextureImporter)AssetImporter.GetAtPath(mapPath);
            if (importer.textureType != TextureImporterType.NormalMap) Problems.Add($"{mapPath}: imported as {importer.textureType}");
            if (importer.sRGBTexture) Problems.Add($"{mapPath}: sRGB");
            if (importer.flipGreenChannel) Problems.Add($"{mapPath}: green flipped on import");
            if (importer.convertToNormalmap) Problems.Add($"{mapPath}: converted from a height map");
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(mapPath);
            Lines.Add($"{state}: {mapPath} {texture.width}x{texture.height} {texture.format}, mips {texture.mipmapCount}, wrap {texture.wrapMode}, aniso {texture.anisoLevel}");

            // The PNG's own bytes (as Blender wrote them) and the imported texture read back through the GPU.
            var png = new Texture2D(2, 2, TextureFormat.RGBA32, false, true);
            png.LoadImage(File.ReadAllBytes(mapPath));
            int size = png.width;
            Color32[] raw = png.GetPixels32();
            UnityEngine.Object.DestroyImmediate(png);
            Color[] gpu = ReadBack(texture);
            int inwardPng = 0, inwardGpu = 0;
            for (int i = 0; i < raw.Length; i++)
            {
                if (raw[i].b < 128) inwardPng++;
                Vector2 xy = UnpackXY(gpu[i]);
                if (xy.sqrMagnitude > 1.0001f) inwardGpu++;
            }

            Lines.Add($"{state}: texels pointing into the surface: PNG {inwardPng} (blue < 128), imported {inwardGpu} (|xy| > 1; " +
                      $"{texture.format} keeps x and y only and the shader rebuilds z >= 0)");
            if (inwardPng > 0) Problems.Add($"{mapPath}: {inwardPng} texels point into the surface");

            // The model's meshes in its root space.
            GameObject asset = GearPass.Load(model);
            Transform top = asset.transform;
            var meshes = new Dictionary<string, (Mesh mesh, Matrix4x4 m)>();
            foreach (MeshFilter f in asset.GetComponentsInChildren<MeshFilter>(true))
                meshes[f.name] = (f.sharedMesh, top.worldToLocalMatrix * f.transform.localToWorldMatrix);

            var angles = new List<float>();
            var flipped = new List<float>();
            var uv0Frame = new List<float>();
            var geometric = new List<float>();
            var decode = new List<float>();
            int unmatched = 0;
            foreach (object o in L(st["samples"]))
            {
                var s = (Dictionary<string, object>)o;
                string name = (string)s["mesh"];
                if (!meshes.TryGetValue(name, out var entry)) { Problems.Add($"{model}: no mesh {name}"); unmatched++; continue; }
                Vector2 uv = V2(s["uv1"]);
                if (!Locate(entry.mesh, uv, out int[] tri, out Vector3 w, out Data d)) { unmatched++; continue; }
                Matrix4x4 m = entry.m;
                Matrix4x4 nm = m.inverse.transpose;
                Vector3 p = m.MultiplyPoint3x4(d.pos[tri[0]] * w.x + d.pos[tri[1]] * w.y + d.pos[tri[2]] * w.z);
                if ((p - V3(s["position"])).magnitude > 0.001f) { unmatched++; continue; }
                Vector3 n = nm.MultiplyVector(d.nrm[tri[0]] * w.x + d.nrm[tri[1]] * w.y + d.nrm[tri[2]] * w.z).normalized;
                float sign = m.determinant < 0f ? -1f : 1f;
                Vector4 t4 = d.bake[tri[0]];
                if (d.bake[tri[1]].w * t4.w < 0f || d.bake[tri[2]].w * t4.w < 0f) { unmatched++; continue; }
                Vector3 t = m.MultiplyVector((Vector3)d.bake[tri[0]] * w.x + (Vector3)d.bake[tri[1]] * w.y + (Vector3)d.bake[tri[2]] * w.z);
                Vector3 t0 = m.MultiplyVector((Vector3)d.tan[tri[0]] * w.x + (Vector3)d.tan[tri[1]] * w.y + (Vector3)d.tan[tri[2]] * w.z);
                Vector3 ts = Bilinear(raw, size, uv);
                Vector3 want = V3(s["mapped_normal"]);
                angles.Add(Vector3.Angle(Mapped(n, t, t4.w * sign, ts), want));
                flipped.Add(Vector3.Angle(Mapped(n, t, t4.w * sign, new Vector3(ts.x, -ts.y, ts.z)), want));
                uv0Frame.Add(Vector3.Angle(Mapped(n, t0, d.tan[tri[0]].w * sign, ts), want));
                geometric.Add(Vector3.Angle(n, V3(s["normal"])));
                Vector2 gxy = UnpackXY(Nearest(gpu, size, uv));
                Vector3 g = new Vector3(gxy.x, gxy.y, Mathf.Sqrt(Mathf.Max(0f, 1f - gxy.sqrMagnitude)));
                decode.Add(Vector3.Angle(g, Nearest(raw, size, uv)));
            }

            Lines.Add($"{state}: {angles.Count} of {L(st["samples"]).Count} Blender samples matched by UV1 and position (within 1 mm), {unmatched} not");
            Lines.Add($"{state}: shader frame vs Blender: {Stats(angles)}");
            Lines.Add($"{state}: control, green flipped: {Stats(flipped)}");
            Lines.Add($"{state}: control, UV0 tangents: {Stats(uv0Frame)}");
            Lines.Add($"{state}: interpolated normal vs Blender's corner normal: {Stats(geometric)}");
            Lines.Add($"{state}: imported texture vs PNG at the samples (compression): {Stats(decode)}");
            if (angles.Count < L(st["samples"]).Count * 0.9f) Problems.Add($"{model}: only {angles.Count} samples matched");
            if (angles.Count > 0)
            {
                if (Pct(angles, 0.5f) > MaxMedianDeg || Pct(angles, 0.95f) > MaxP95Deg) Problems.Add($"{model}: the UV1 frame disagrees with Blender: {Stats(angles)}");
                if (Pct(flipped, 0.5f) < MinFlippedMedianDeg) Problems.Add($"{model}: control: the samples do not tell the green convention apart ({Stats(flipped)})");
            }

            Slots(state, model, mapPath);
        }

        static Vector3 Mapped(Vector3 n, Vector3 t, float w, Vector3 ts)
        {
            Vector3 tt = t - n * Vector3.Dot(t, n);
            tt = tt.sqrMagnitude > 1e-12f ? tt.normalized : Vector3.zero;
            Vector3 b = (w > 0f ? 1f : -1f) * Vector3.Cross(n, tt);
            return (ts.x * tt + ts.y * b + ts.z * n).normalized;
        }

        // The submeshes of the presenter prefab (Generated/Gear) and their materials against their UV1 area.
        static void Slots(string state, string model, string mapPath)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{GearPass.KitFolder}/{model}.prefab");
            if (prefab == null) { Problems.Add($"{model}: no presenter prefab (rebuild the level)"); return; }
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(mapPath);
            Color32[] raw = null;
            int size = 0;
            int mapped = 0, plain = 0;
            foreach (MeshRenderer r in prefab.GetComponentsInChildren<MeshRenderer>(true))
            {
                Mesh mesh = r.GetComponent<MeshFilter>().sharedMesh;
                Data d = Read(mesh);
                Material[] mats = r.sharedMaterials;
                for (int sub = 0; sub < mesh.subMeshCount && sub < mats.Length; sub++)
                {
                    int[] idx = d.tris[sub];
                    float area = 0f;
                    var off = new List<Vector2>();
                    for (int i = 0; i < idx.Length; i += 3)
                    {
                        Vector2 a = d.uv1[idx[i]], b = d.uv1[idx[i + 1]], c = d.uv1[idx[i + 2]];
                        float ar = Mathf.Abs((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)) / 2f;
                        area += ar;
                        if (ar < 1e-10f) off.Add(a);
                    }

                    Material m = mats[sub];
                    bool hasMap = m != null && m.IsKeywordEnabled("_BAGNORMALMAP");
                    string slot = m != null ? m.name : "(none)";
                    if (hasMap && m.GetTexture("_BagNormalMap") != texture) Problems.Add($"{model}/{r.name}: {slot} carries another map");
                    if (area > 1e-6f && !hasMap) Problems.Add($"{model}/{r.name}: submesh {sub} ({slot}) has UV1 area {area:F4} but no unique map");
                    if (hasMap) mapped++; else plain++;
                    if (hasMap && off.Count > 0)
                    {
                        if (raw == null)
                        {
                            var png = new Texture2D(2, 2, TextureFormat.RGBA32, false, true);
                            png.LoadImage(File.ReadAllBytes(mapPath));
                            size = png.width;
                            raw = png.GetPixels32();
                            UnityEngine.Object.DestroyImmediate(png);
                        }

                        float worst = off.Max(uv => Vector3.Angle(Nearest(raw, size, uv), Vector3.forward));
                        if (worst > 1f) Problems.Add($"{model}/{r.name}: {slot} has faces without UV1 area that read a bent texel ({worst:F1} deg)");
                    }
                }
            }

            Lines.Add($"{state}: presenter prefab: {mapped} submeshes with the unique map, {plain} without");
            if (mapped == 0) Problems.Add($"{model}: no submesh carries the unique map");
        }

        sealed class Data
        {
            public Vector3[] pos, nrm;
            public Vector4[] tan, bake;
            public Vector2[] uv1;
            public int[][] tris;
        }

        static readonly Dictionary<Mesh, Data> cache = new Dictionary<Mesh, Data>();

        static Data Read(Mesh mesh)
        {
            if (cache.TryGetValue(mesh, out Data d) && d != null) return d;
            using (Mesh.MeshDataArray array = Mesh.AcquireReadOnlyMeshData(mesh))
            {
                Mesh.MeshData md = array[0];
                int n = md.vertexCount;
                d = new Data();
                using (var v3 = new Unity.Collections.NativeArray<Vector3>(n, Unity.Collections.Allocator.Temp))
                {
                    md.GetVertices(v3); d.pos = v3.ToArray();
                    md.GetNormals(v3); d.nrm = v3.ToArray();
                }

                using (var v4 = new Unity.Collections.NativeArray<Vector4>(n, Unity.Collections.Allocator.Temp))
                {
                    md.GetTangents(v4); d.tan = v4.ToArray();
                    if (md.HasVertexAttribute(VertexAttribute.TexCoord3)) { md.GetUVs(ArtImport.BakeTangentChannel, v4); d.bake = v4.ToArray(); }
                    else d.bake = new Vector4[n];
                }

                using (var v2 = new Unity.Collections.NativeArray<Vector2>(n, Unity.Collections.Allocator.Temp))
                {
                    md.GetUVs(1, v2); d.uv1 = v2.ToArray();
                }

                d.tris = new int[md.subMeshCount][];
                for (int s = 0; s < md.subMeshCount; s++)
                {
                    SubMeshDescriptor desc = md.GetSubMesh(s);
                    using (var ix = new Unity.Collections.NativeArray<int>(desc.indexCount, Unity.Collections.Allocator.Temp))
                    {
                        md.GetIndices(ix, s);
                        d.tris[s] = ix.ToArray();
                    }
                }
            }

            cache[mesh] = d;
            return d;
        }

        // The triangle whose UV1 contains uv (degenerate ones skipped) and the point's barycentric weights.
        static bool Locate(Mesh mesh, Vector2 uv, out int[] tri, out Vector3 w, out Data d)
        {
            d = Read(mesh);
            tri = null;
            w = default;
            float best = float.MaxValue;
            foreach (int[] idx in d.tris)
                for (int i = 0; i < idx.Length; i += 3)
                {
                    Vector2 a = d.uv1[idx[i]], b = d.uv1[idx[i + 1]], c = d.uv1[idx[i + 2]];
                    float den = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y);
                    if (Mathf.Abs(den) < 1e-12f) continue;
                    float l1 = ((b.y - c.y) * (uv.x - c.x) + (c.x - b.x) * (uv.y - c.y)) / den;
                    float l2 = ((c.y - a.y) * (uv.x - c.x) + (a.x - c.x) * (uv.y - c.y)) / den;
                    float l3 = 1f - l1 - l2;
                    float outside = -Mathf.Min(0f, Mathf.Min(l1, Mathf.Min(l2, l3)));
                    if (outside < best)
                    {
                        best = outside;
                        tri = new[] { idx[i], idx[i + 1], idx[i + 2] };
                        w = new Vector3(l1, l2, l3);
                    }
                }

            return tri != null && best < 1e-4f;
        }

        // Unity's UnpackNormalRGorAG: x from a * r (BC5 has a = 1, DXT5nm r = 1), y from g.
        static Vector2 UnpackXY(Color c) => new Vector2(c.a * c.r * 2f - 1f, c.g * 2f - 1f);

        static Vector3 Texel(Color32 c) => new Vector3(c.r / 255f * 2f - 1f, c.g / 255f * 2f - 1f, c.b / 255f * 2f - 1f);

        static Vector3 Nearest(Color32[] raw, int size, Vector2 uv)
        {
            int x = Mathf.Clamp((int)(uv.x * size), 0, size - 1), y = Mathf.Clamp((int)(uv.y * size), 0, size - 1);
            return Texel(raw[y * size + x]).normalized;
        }

        static Color Nearest(Color[] px, int size, Vector2 uv)
        {
            int x = Mathf.Clamp((int)(uv.x * size), 0, size - 1), y = Mathf.Clamp((int)(uv.y * size), 0, size - 1);
            return px[y * size + x];
        }

        // As the probe: bilinear on texel centres, clamped at the edges, raw (2c - 1), not normalised.
        static Vector3 Bilinear(Color32[] raw, int size, Vector2 uv)
        {
            float x = uv.x * size - 0.5f, y = uv.y * size - 0.5f;
            int x0 = Mathf.FloorToInt(x), y0 = Mathf.FloorToInt(y);
            float fx = x - x0, fy = y - y0;
            Vector3 acc = Vector3.zero;
            foreach ((int dx, int dy, float w) in new[] { (0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy) })
            {
                int cx = Mathf.Clamp(x0 + dx, 0, size - 1), cy = Mathf.Clamp(y0 + dy, 0, size - 1);
                acc += w * Texel(raw[cy * size + cx]);
            }

            return acc;
        }

        static Color[] ReadBack(Texture2D texture)
        {
            var rt = RenderTexture.GetTemporary(texture.width, texture.height, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
            Graphics.Blit(texture, rt);
            RenderTexture previous = RenderTexture.active;
            RenderTexture.active = rt;
            var read = new Texture2D(texture.width, texture.height, TextureFormat.RGBA32, false, true);
            read.ReadPixels(new Rect(0, 0, texture.width, texture.height), 0, 0);
            read.Apply();
            RenderTexture.active = previous;
            RenderTexture.ReleaseTemporary(rt);
            Color[] px = read.GetPixels();
            UnityEngine.Object.DestroyImmediate(read);
            return px;
        }

        static float Pct(List<float> v, float q)
        {
            if (v.Count == 0) return float.NaN;
            var s = v.OrderBy(x => x).ToList();
            return s[Mathf.Clamp(Mathf.RoundToInt(q * (s.Count - 1)), 0, s.Count - 1)];
        }

        static string Stats(List<float> v) => v.Count == 0 ? "no samples" :
            string.Format(CultureInfo.InvariantCulture, "median {0:F2} deg, 95th {1:F2}, max {2:F2} (n {3})", Pct(v, 0.5f), Pct(v, 0.95f), v.Max(), v.Count);
    }
}
