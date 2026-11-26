using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEngine;
using UnityEngine.AI;

namespace DryRun.Level
{
    [DefaultExecutionOrder(-200)]
    public sealed class NavMeshHolder : MonoBehaviour
    {
        public NavMeshData data;

        // Stamped by the builder (Editor/LevelFingerprint.cs, M6.11): the bake's fingerprint and a hash of the code that
        // built the level. DeterminismTests reads them back in play.
        public string fingerprint;
        public string builtFrom;

        NavMeshDataInstance instance;

        void OnEnable()
        {
            if (data != null) instance = NavMesh.AddNavMeshData(data);
        }

        void OnDisable() => instance.Remove();

        // Vertex and triangle counts, area and a hash of the triangles with their corners rounded to the millimetre and
        // put in a fixed order, so the same mesh gives the same text whatever order a triangulation lists it in.
        public static string Fingerprint(NavMeshTriangulation mesh)
        {
            var triangles = new List<string>(mesh.indices.Length / 3);
            double area = 0;
            var corners = new string[3];
            for (int i = 0; i + 2 < mesh.indices.Length; i += 3)
            {
                Vector3 a = mesh.vertices[mesh.indices[i]], b = mesh.vertices[mesh.indices[i + 1]], c = mesh.vertices[mesh.indices[i + 2]];
                area += Vector3.Cross(b - a, c - a).magnitude * 0.5;
                corners[0] = Millimetres(a);
                corners[1] = Millimetres(b);
                corners[2] = Millimetres(c);
                Array.Sort(corners, StringComparer.Ordinal);
                int areaType = mesh.areas != null && i / 3 < mesh.areas.Length ? mesh.areas[i / 3] : 0;
                triangles.Add(corners[0] + ";" + corners[1] + ";" + corners[2] + "|" + areaType);
            }

            triangles.Sort(StringComparer.Ordinal);
            ulong hash = 14695981039346656037UL;
            foreach (string triangle in triangles)
            {
                foreach (char ch in triangle)
                {
                    hash ^= ch;
                    hash *= 1099511628211UL;
                }

                hash ^= '\n';
                hash *= 1099511628211UL;
            }

            return $"vertices {mesh.vertices.Length}, triangles {triangles.Count}, area {area.ToString("0.000", CultureInfo.InvariantCulture)} m2, hash {hash:X16}";
        }

        static string Millimetres(Vector3 v) =>
            Mathf.RoundToInt(v.x * 1000f) + "," + Mathf.RoundToInt(v.y * 1000f) + "," + Mathf.RoundToInt(v.z * 1000f);

        // What the level is built and played from: every C# file of the runtime, editor and test assemblies, path and
        // text (line ends ignored), in path order, from the project folder. Read in the editor only (the builder and the
        // tests); a player build has no sources and gets "no sources".
        public static string CodeHash()
        {
            string[] roots = { "Assets/_Project/Scripts", "Assets/_Project/Editor", "Assets/_Project/Tests" };
            if (!roots.All(Directory.Exists)) return "no sources";
            IEnumerable<string> files = roots
                .SelectMany(root => Directory.GetFiles(root, "*.cs", SearchOption.AllDirectories))
                .Select(path => path.Replace('\\', '/'))
                .OrderBy(path => path, StringComparer.Ordinal);
            var all = new StringBuilder();
            foreach (string path in files)
                all.Append(path).Append('\0').Append(File.ReadAllText(path).Replace("\r\n", "\n")).Append('\0');
            using (SHA256 sha = SHA256.Create())
            {
                byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(all.ToString()));
                return BitConverter.ToString(hash, 0, 8).Replace("-", "");
            }
        }
    }
}