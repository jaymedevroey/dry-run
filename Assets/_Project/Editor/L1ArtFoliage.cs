using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace DryRun.EditorTools
{
    // L1 art import, stand-in foliage. Every L1 zone dressed its trees, hedges, shrubs and ivy with blob stand-ins (Bark and
    // Foliage_* faces); Batch40_L1_Assembly/assemble.py takes those faces out and plants Batch35 library trees in their
    // place. Here the same split happens at model import: the stand-in faces are removed from the imported mesh (a part
    // that is nothing else loses its renderer) and grouped into masses (islands whose footprints touch), written to
    // Library/L1Art/<model>.json in the model's own frame. L1ArtImport plants the library trees from them per instance.
    public sealed class L1ArtFoliagePostprocessor : AssetPostprocessor
    {
        public override uint GetVersion() => 4;     // 4: the indoor pot plants keep their leaves

        void OnPostprocessModel(GameObject root)
        {
            if (!assetPath.StartsWith(L1ArtImport.ArtFolder + "/", StringComparison.Ordinal)) return;
            if (assetPath.Contains("/" + L1ArtImport.TreeBatch + "/")) return;
            string model = Path.GetFileNameWithoutExtension(assetPath);
            if (L1ArtImport.KeepsFoliage(model))
            {
                L1ArtFoliage.Write(model, null);
                return;
            }

            L1ArtFoliage.Write(model, L1ArtFoliage.Strip(root));
        }
    }

    public static class L1ArtFoliage
    {
        public const string CacheFolder = "Library/L1Art";
        const float Weld = 0.001f, CellSize = 0.5f;

        [Serializable]
        public class Cell
        {
            public Vector3 c;        // the highest face centre in the cell
            public Vector3 n;        // area-weighted normal
            public float a, y0, y1;  // area, lowest and highest vertex
            public bool up;          // a face that does not look down (n.y > -0.2)
        }

        [Serializable]
        public class Mass
        {
            public Vector3 lo, hi;
            public bool bark, hasBase;
            public Vector2 barkBase;     // level (x, z) of the trunk's foot
            public List<Cell> cells = new List<Cell>();
        }

        [Serializable]
        public class Doc
        {
            public string model;
            public List<Mass> masses = new List<Mass>();
        }

        public static bool IsFoliageSlot(string slot) => slot == "Bark" || slot.StartsWith("Foliage", StringComparison.Ordinal);

        public static string CachePath(string model) => $"{CacheFolder}/{model}.json";

        public static void Write(string model, Doc doc)
        {
            string path = CachePath(model);
            if (doc == null || doc.masses.Count == 0)
            {
                if (File.Exists(path)) File.Delete(path);
                return;
            }

            Directory.CreateDirectory(CacheFolder);
            doc.model = model;
            File.WriteAllText(path, JsonUtility.ToJson(doc));
        }

        public static Doc Read(string model)
        {
            string path = CachePath(model);
            return File.Exists(path) ? JsonUtility.FromJson<Doc>(File.ReadAllText(path)) : null;
        }

        struct Face
        {
            public Vector3 c, n;
            public float a;
            public bool bark;
            public Vector3 v0, v1, v2;
        }

        // Removes the stand-in faces from every part of an imported model; returns their masses in the model's frame.
        public static Doc Strip(GameObject root)
        {
            var faces = new List<Face>();
            var keys = new List<Vector3Int[]>();
            foreach (MeshRenderer r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                MeshFilter f = r.GetComponent<MeshFilter>();
                Mesh mesh = f != null ? f.sharedMesh : null;
                if (mesh == null) continue;
                Material[] mats = r.sharedMaterials;
                var fol = new List<int>();
                for (int i = 0; i < mats.Length && i < mesh.subMeshCount; i++)
                    if (mats[i] != null && IsFoliageSlot(L1ArtImport.SlotOf(mats[i].name))) fol.Add(i);
                if (fol.Count == 0) continue;

                Vector3[] v = mesh.vertices;
                Matrix4x4 m = root.transform.worldToLocalMatrix * f.transform.localToWorldMatrix;
                foreach (int i in fol)
                {
                    bool bark = L1ArtImport.SlotOf(mats[i].name) == "Bark";
                    int[] t = mesh.GetTriangles(i);
                    for (int k = 0; k + 2 < t.Length; k += 3)
                    {
                        Vector3 a = m.MultiplyPoint3x4(v[t[k]]), b = m.MultiplyPoint3x4(v[t[k + 1]]), c = m.MultiplyPoint3x4(v[t[k + 2]]);
                        Vector3 cross = Vector3.Cross(b - a, c - a);
                        float area = cross.magnitude * 0.5f;
                        faces.Add(new Face { c = (a + b + c) / 3f, n = area > 1e-9f ? cross.normalized : Vector3.up, a = area, bark = bark, v0 = a, v1 = b, v2 = c });
                        keys.Add(new[] { Key(a), Key(b), Key(c) });
                    }
                }

                var keep = new List<int>();
                for (int i = 0; i < mesh.subMeshCount; i++) if (!fol.Contains(i)) keep.Add(i);
                if (keep.Count == 0)
                {
                    UnityEngine.Object.DestroyImmediate(r);
                    UnityEngine.Object.DestroyImmediate(f);
                    continue;
                }

                var tris = new List<int[]>();
                var kept = new List<Material>();
                foreach (int i in keep)
                {
                    tris.Add(mesh.GetTriangles(i));
                    kept.Add(i < mats.Length ? mats[i] : null);
                }

                mesh.subMeshCount = tris.Count;
                for (int j = 0; j < tris.Count; j++) mesh.SetTriangles(tris[j], j, false);
                mesh.RecalculateBounds();
                r.sharedMaterials = kept.ToArray();
            }

            return faces.Count == 0 ? null : Masses(faces, keys);
        }

        static Vector3Int Key(Vector3 p) => new Vector3Int(Mathf.RoundToInt(p.x / Weld), Mathf.RoundToInt(p.y / Weld), Mathf.RoundToInt(p.z / Weld));

        static int Root(int[] par, int i)
        {
            while (par[i] != i)
            {
                par[i] = par[par[i]];
                i = par[i];
            }

            return i;
        }

        // Islands by shared (welded) vertices; a trunk island and its crown islands are one mass when their footprints
        // touch and both are under 25 m across (assemble.py _masses).
        static Doc Masses(List<Face> faces, List<Vector3Int[]> keys)
        {
            int n = faces.Count;
            var par = new int[n];
            for (int i = 0; i < n; i++) par[i] = i;
            var first = new Dictionary<Vector3Int, int>();
            for (int i = 0; i < n; i++)
                foreach (Vector3Int k in keys[i])
                {
                    if (first.TryGetValue(k, out int j)) par[Root(par, i)] = Root(par, j);
                    else first[k] = i;
                }

            var islands = new Dictionary<int, List<int>>();
            for (int i = 0; i < n; i++)
            {
                int r = Root(par, i);
                if (!islands.TryGetValue(r, out var list)) islands[r] = list = new List<int>();
                list.Add(i);
            }

            var isl = new List<List<int>>(islands.Values);
            var lo = new Vector3[isl.Count];
            var hi = new Vector3[isl.Count];
            for (int i = 0; i < isl.Count; i++) Box(faces, isl[i], out lo[i], out hi[i]);
            var gp = new int[isl.Count];
            for (int i = 0; i < gp.Length; i++) gp[i] = i;
            var small = new bool[isl.Count];
            for (int i = 0; i < isl.Count; i++) small[i] = Mathf.Min(hi[i].x - lo[i].x, hi[i].z - lo[i].z) < 25f;
            var order = new List<int>();
            for (int i = 0; i < isl.Count; i++) order.Add(i);
            order.Sort((a, b) => lo[a].x.CompareTo(lo[b].x));
            for (int ai = 0; ai < order.Count; ai++)
            {
                int i = order[ai];
                for (int bi = ai + 1; bi < order.Count; bi++)
                {
                    int j = order[bi];
                    if (lo[j].x > hi[i].x) break;
                    if (small[i] && small[j] && lo[i].z <= hi[j].z && lo[j].z <= hi[i].z) gp[Root(gp, j)] = Root(gp, i);
                }
            }

            var groups = new SortedDictionary<int, List<int>>();
            for (int i = 0; i < isl.Count; i++)
            {
                int r = Root(gp, i);
                if (!groups.TryGetValue(r, out var list)) groups[r] = list = new List<int>();
                list.AddRange(isl[i]);
            }

            var doc = new Doc();
            foreach (List<int> g in groups.Values)
            {
                g.Sort();
                var mass = new Mass();
                Box(faces, g, out mass.lo, out mass.hi);
                var barkV = new List<Vector3>();
                var cells = new Dictionary<Vector3Int, Cell>();
                var order3 = new List<Vector3Int>();
                foreach (int i in g)
                {
                    Face f = faces[i];
                    if (f.bark)
                    {
                        mass.bark = true;
                        barkV.Add(f.v0);
                        barkV.Add(f.v1);
                        barkV.Add(f.v2);
                    }

                    var k = new Vector3Int(Mathf.FloorToInt(f.c.x / CellSize), Mathf.FloorToInt(f.c.y / CellSize), Mathf.FloorToInt(f.c.z / CellSize));
                    float y0 = Mathf.Min(f.v0.y, Mathf.Min(f.v1.y, f.v2.y)), y1 = Mathf.Max(f.v0.y, Mathf.Max(f.v1.y, f.v2.y));
                    if (!cells.TryGetValue(k, out Cell c))
                    {
                        cells[k] = c = new Cell { c = f.c, n = Vector3.zero, a = 0f, y0 = y0, y1 = y1, up = false };
                        order3.Add(k);
                    }

                    if (f.c.y > c.c.y) c.c = f.c;
                    c.n += f.n * f.a;
                    c.a += f.a;
                    c.y0 = Mathf.Min(c.y0, y0);
                    c.y1 = Mathf.Max(c.y1, y1);
                    c.up |= f.n.y > -0.2f;
                }

                foreach (Vector3Int k in order3)
                {
                    Cell c = cells[k];
                    c.n = c.n.sqrMagnitude > 1e-12f ? c.n.normalized : Vector3.up;
                    mass.cells.Add(c);
                }

                if (barkV.Count > 0)
                {
                    float zb = float.MaxValue;
                    foreach (Vector3 v in barkV) zb = Mathf.Min(zb, v.y);
                    Vector2 sum = Vector2.zero;
                    int count = 0;
                    foreach (Vector3 v in barkV)
                        if (v.y < zb + 0.6f)
                        {
                            sum += new Vector2(v.x, v.z);
                            count++;
                        }

                    mass.hasBase = true;
                    mass.barkBase = sum / Mathf.Max(1, count);
                }

                doc.masses.Add(mass);
            }

            return doc;
        }

        static void Box(List<Face> faces, List<int> idx, out Vector3 lo, out Vector3 hi)
        {
            lo = Vector3.one * float.MaxValue;
            hi = Vector3.one * float.MinValue;
            foreach (int i in idx)
            {
                Face f = faces[i];
                lo = Vector3.Min(lo, Vector3.Min(f.v0, Vector3.Min(f.v1, f.v2)));
                hi = Vector3.Max(hi, Vector3.Max(f.v0, Vector3.Max(f.v1, f.v2)));
            }
        }
    }
}
