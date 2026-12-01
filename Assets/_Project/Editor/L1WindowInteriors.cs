using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DryRun.Level;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.EditorTools
{
    // M6 L1 polish: a believable room behind every window of the buildings the player never enters. The zone models'
    // glass had nothing behind it (an open shell: the eye went through the house into the empty world behind) or a flat
    // emitter card (a burnt cream panel at night). Each pane of glass gets a quad 4 cm behind it in DryRun/L1 Window
    // Interior (a parallax room: walls, floor, ceiling, a doorway, a counter or table, a lamp, blinds or curtains). A pane
    // with one of the model's warm window emitters behind it is a lit room (at night), its quad on the emitter card (the
    // model's dressing in front of the card stays in view); the others are lit by chance.
    // Shopfronts on the ground floor (wide panes low down) are shop or cafe rooms. One mesh per placed model, under
    // L1_Art/<zone>/WindowInteriors; the day and the night material swap with the rest of the art (L1ArtLighting).
    public static class L1WindowInteriors
    {
        public const string Shader = "DryRun/L1 Window Interior";
        public const string GroupName = "WindowInteriors";
        public const string MeshFolder = L1ArtImport.MaterialFolder + "/Interiors";
        const float Behind = 0.04f;

        // Zones whose buildings are seen, never entered (LEVEL_L1: access "see").
        static readonly HashSet<string> Zones = new HashSet<string> { "cafe", "terrace", "cottages", "farbank-south", "farbank-west", "backdrop", "surroundings", "yard", "viaduct", "quay" };

        // Seen, never entered: a seen-only zone, and not a part of the jeweller (its plan of 30-11 took over the lock-up
        // shop B04, whose windows now look into real rooms).
        public static bool SeenOnly(string zone, string id) => Zones.Contains(zone) && !JewellerParts.Contains(id);

        static HashSet<string> jewellerParts;
        static HashSet<string> JewellerParts => jewellerParts ??= new HashSet<string>(
            L1Json.Parse(File.ReadAllText(L1Layout.SourcePath))["jeweller"]["parts"].Items.Select(p => p.S));

        static Material day, night;

        public static bool IsGlass(Material m) => m != null && m.name.Contains("Glass") && !m.name.Contains("Car");
        static bool IsWindowEmitter(Material m) => m != null && m.name.Contains("Emit_Window");

        public struct Pane
        {
            public Vector3 centre, normal, right, up;
            public float width, height, bottom;
        }

        // The glass faces of one renderer as panes: triangles clustered by facing, plane and proximity.
        public static List<Pane> Panes(MeshRenderer r, Vector3 buildingCentre)
        {
            var result = new List<Pane>();
            MeshFilter f = r.GetComponent<MeshFilter>();
            if (f == null || f.sharedMesh == null) return result;
            Mesh mesh = f.sharedMesh;
            Material[] mats = r.sharedMaterials;
            Vector3[] v = mesh.vertices;
            Matrix4x4 m = r.transform.localToWorldMatrix;
            var tris = new List<(Vector3 a, Vector3 b, Vector3 c, Vector3 centre, Vector3 n)>();
            for (int s = 0; s < Mathf.Min(mats.Length, mesh.subMeshCount); s++)
            {
                if (!IsGlass(mats[s])) continue;
                int[] t = mesh.GetTriangles(s);
                for (int i = 0; i < t.Length; i += 3)
                {
                    Vector3 a = m.MultiplyPoint3x4(v[t[i]]), b = m.MultiplyPoint3x4(v[t[i + 1]]), c = m.MultiplyPoint3x4(v[t[i + 2]]);
                    Vector3 cr = Vector3.Cross(b - a, c - a);
                    if (cr.sqrMagnitude < 1e-8f) continue;
                    tris.Add((a, b, c, (a + b + c) / 3f, cr.normalized));
                }
            }

            var clusters = new List<List<int>>();
            for (int k = 0; k < tris.Count; k++)
            {
                List<int> home = null;
                foreach (List<int> cl in clusters)
                {
                    var h = tris[cl[0]];
                    if (Mathf.Abs(Vector3.Dot(h.n, tris[k].n)) < 0.97f || Mathf.Abs(Vector3.Dot(tris[k].centre - h.centre, h.n)) > 0.06f) continue;
                    // the same window: a vertex within 0.12 m of one of the cluster's (glazing bars are thinner)
                    if (cl.Any(j => Near(tris[j], tris[k]))) { home = cl; break; }
                }

                if (home == null) clusters.Add(home = new List<int>());
                home.Add(k);
            }

            foreach (List<int> cl in clusters)
            {
                Vector3 n = tris[cl[0]].n;
                if (Mathf.Abs(n.y) > 0.4f) continue;                   // roof lights and flat glass
                n = new Vector3(n.x, 0f, n.z).normalized;
                // outward: a single-sided pane faces out (its triangles agree); a pane modelled as a thin box (both
                // faces) faces away from the building's middle (wrong on an L's inner corner, hence the vote first)
                int with = cl.Count(j => Vector3.Dot(tris[j].n, n) > 0.9f), against = cl.Count(j => Vector3.Dot(tris[j].n, n) < -0.9f);
                Vector3 c0 = tris[cl[0]].centre;
                Vector3 toCentre = new Vector3(buildingCentre.x - c0.x, 0f, buildingCentre.z - c0.z);
                if (with > 2 * against) { }
                else if (against > 2 * with) n = -n;
                else if (Vector3.Dot(n, toCentre) > 0f) n = -n;
                Vector3 right = Vector3.Cross(Vector3.up, n).normalized;
                float x0 = float.MaxValue, x1 = float.MinValue, y0 = float.MaxValue, y1 = float.MinValue, depth = 0f;
                foreach (int j in cl)
                foreach (Vector3 p in new[] { tris[j].a, tris[j].b, tris[j].c })
                {
                    float x = Vector3.Dot(p, right);
                    x0 = Mathf.Min(x0, x); x1 = Mathf.Max(x1, x);
                    y0 = Mathf.Min(y0, p.y); y1 = Mathf.Max(y1, p.y);
                    depth += Vector3.Dot(p, n);
                }

                depth /= cl.Count * 3;
                float w = x1 - x0, h = y1 - y0;
                if (w < 0.25f || h < 0.25f) continue;                 // a fanlight sliver or a lamp lens
                Vector3 centre = right * ((x0 + x1) * 0.5f) + Vector3.up * ((y0 + y1) * 0.5f) + n * depth;
                result.Add(new Pane { centre = centre, normal = n, right = right, up = Vector3.up, width = w, height = h, bottom = y0 });
            }

            return result;
        }

        static bool Near((Vector3 a, Vector3 b, Vector3 c, Vector3 centre, Vector3 n) x, (Vector3 a, Vector3 b, Vector3 c, Vector3 centre, Vector3 n) y)
        {
            const float d2 = 0.12f * 0.12f;
            foreach (Vector3 p in new[] { x.a, x.b, x.c })
            foreach (Vector3 q in new[] { y.a, y.b, y.c })
                if ((p - q).sqrMagnitude < d2) return true;
            return false;
        }

        // Window emitters of the model, as world triangle centres.
        static List<(Vector3 a, Vector3 b, Vector3 c, Vector3 centre)> Emitters(GameObject model)
        {
            var list = new List<(Vector3 a, Vector3 b, Vector3 c, Vector3 centre)>();
            foreach (MeshRenderer r in model.GetComponentsInChildren<MeshRenderer>(true))
            {
                MeshFilter f = r.GetComponent<MeshFilter>();
                if (f == null || f.sharedMesh == null) continue;
                Material[] mats = r.sharedMaterials;
                Mesh mesh = f.sharedMesh;
                Vector3[] v = null;
                for (int s = 0; s < Mathf.Min(mats.Length, mesh.subMeshCount); s++)
                {
                    if (!IsWindowEmitter(mats[s])) continue;
                    v ??= mesh.vertices;
                    int[] t = mesh.GetTriangles(s);
                    Matrix4x4 m = r.transform.localToWorldMatrix;
                    for (int i = 0; i < t.Length; i += 3)
                    {
                        Vector3 a = m.MultiplyPoint3x4(v[t[i]]), b = m.MultiplyPoint3x4(v[t[i + 1]]), c = m.MultiplyPoint3x4(v[t[i + 2]]);
                        list.Add((a, b, c, (a + b + c) / 3f));
                    }
                }
            }

            return list;
        }

        static Material Mat(bool isNight)
        {
            string path = $"{L1ArtImport.MaterialFolder}/M_L1_WindowInterior_{(isNight ? "Night" : "Day")}.mat";
            Shader shader = UnityEngine.Shader.Find(Shader);
            if (shader == null) throw new InvalidOperationException("No shader " + Shader);
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                m = new Material(shader);
                AssetDatabase.CreateAsset(m, path);
            }

            m.shader = shader;
            m.SetFloat("_Depth", 4f);
            m.SetColor("_WallColor", new Color(0.52f, 0.46f, 0.39f));
            m.SetColor("_FloorColor", new Color(0.24f, 0.18f, 0.13f));
            m.SetColor("_CeilingColor", new Color(0.6f, 0.56f, 0.5f));
            m.SetColor("_BlindColor", new Color(0.55f, 0.47f, 0.37f));
            if (isNight)
            {
                // a dim warm room: well under the burnt cream of the old emitter cards (look at it through the post's
                // exposure of +1.1 and bloom threshold 1)
                m.SetColor("_LampColor", new Color(1f, 0.7f, 0.42f));
                m.SetFloat("_LampIntensity", 0.9f);
                m.SetFloat("_LitChance", 0.3f);
                m.SetColor("_Ambient", new Color(0.012f, 0.014f, 0.02f));
                m.SetFloat("_Exposure", 1f);
            }
            else
            {
                // by day a room reads dark from the street: what light there is comes in at the window
                m.SetColor("_LampColor", new Color(1f, 0.82f, 0.62f));
                m.SetFloat("_LampIntensity", 0.12f);
                m.SetFloat("_LitChance", 0.15f);
                m.SetColor("_Ambient", new Color(0.45f, 0.45f, 0.44f));
                m.SetFloat("_Exposure", 1f);
            }

            m.enableInstancing = false;
            EditorUtility.SetDirty(m);
            return m;
        }

        public static int Build(IEnumerable<(string zone, GameObject go)> placed, List<L1ArtLighting.Swap> swaps, List<string> report)
        {
            jewellerParts = null;
            day = Mat(false);
            night = Mat(true);
            AssetDatabase.DeleteAsset(MeshFolder);           // no stale room of a model that lost its interiors
            Directory.CreateDirectory(MeshFolder);
            AssetDatabase.Refresh();
            int panes = 0, models = 0, litPanes = 0;
            foreach (var (zone, go) in placed)
            {
                if (!SeenOnly(zone, go.name.Split('|')[1])) continue;
                MeshRenderer[] glass = go.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.sharedMaterials.Any(IsGlass)).ToArray();
                if (glass.Length == 0) continue;
                Bounds b = new Bounds(go.transform.position, Vector3.zero);
                bool any = false;
                foreach (Renderer r in go.GetComponentsInChildren<Renderer>(true))
                {
                    if (!any) { b = r.bounds; any = true; }
                    else b.Encapsulate(r.bounds);
                }

                var emitters = Emitters(go);
                var cardsDone = new HashSet<string>();
                var verts = new List<Vector3>();
                var normals = new List<Vector3>();
                var tangents = new List<Vector4>();
                var uv0 = new List<Vector2>();
                var uv1 = new List<Vector2>();
                var uv2 = new List<Vector4>();
                var idx = new List<int>();
                Transform t = go.transform;
                foreach (MeshRenderer r in glass)
                foreach (Pane p in Panes(r, b.center))
                {
                    // lit: one of the model's window emitter cards behind the pane (within its outline, up to 4 m in). The
                    // room then starts at the card, 3 cm in front of it: the model's own dressing between the glass and
                    // the card (shelves, pendants, tables) stays in front of the room, the flat card goes behind it.
                    var card = emitters.Where(e =>
                    {
                        Vector3 d = e.centre - p.centre;
                        float into = -Vector3.Dot(d, p.normal);
                        return into > -0.05f && into < 4f && Mathf.Abs(Vector3.Dot(d, p.right)) < p.width * 0.5f + 0.3f && Mathf.Abs(d.y) < p.height * 0.5f + 0.3f;
                    }).ToList();
                    bool lit = card.Count > 0;
                    float depthIn = Behind, width = p.width, height = p.height;
                    Vector3 centre = p.centre;
                    if (lit)
                    {
                        float x0 = float.MaxValue, x1 = float.MinValue, y0 = float.MaxValue, y1 = float.MinValue, into = 0f;
                        foreach (var e in card)
                        {
                            into += -Vector3.Dot(e.centre - p.centre, p.normal);
                            foreach (Vector3 q in new[] { e.a, e.b, e.c })
                            {
                                float x = Vector3.Dot(q - p.centre, p.right), y = q.y - p.centre.y;
                                x0 = Mathf.Min(x0, x); x1 = Mathf.Max(x1, x); y0 = Mathf.Min(y0, y); y1 = Mathf.Max(y1, y);
                            }
                        }

                        into /= card.Count;
                        // the room covers the card and at least the pane
                        x0 = Mathf.Min(x0, -p.width * 0.5f); x1 = Mathf.Max(x1, p.width * 0.5f);
                        y0 = Mathf.Min(y0, -p.height * 0.5f); y1 = Mathf.Max(y1, p.height * 0.5f);
                        depthIn = Mathf.Max(Behind, into - 0.03f);
                        width = x1 - x0;
                        height = y1 - y0;
                        centre = p.centre + p.right * ((x0 + x1) * 0.5f) + Vector3.up * ((y0 + y1) * 0.5f);
                        string key = $"{Mathf.RoundToInt(centre.x * 10)},{Mathf.RoundToInt(centre.y * 10)},{Mathf.RoundToInt(centre.z * 10)},{Mathf.RoundToInt(depthIn * 10)}";
                        if (!cardsDone.Add(key)) continue;                   // two panes in front of one card: one room
                    }

                    float ground = b.min.y;
                    float bottom = centre.y - height * 0.5f;
                    bool shop = p.bottom - ground < 1.2f && p.width > 1.4f;
                    float kind = shop ? (zone == "cafe" && go.name.Contains("Cafe") ? 2f : 1f) : 0f;
                    float sill = shop ? Mathf.Clamp(bottom - ground, 0.1f, 0.9f) : 0.85f;
                    float seed = Mathf.Abs(Mathf.Round(p.centre.x * 13.1f + p.centre.y * 7.3f + p.centre.z * 3.7f)) % 997f;
                    Vector3 c = centre - p.normal * depthIn;
                    int baseIndex = verts.Count;
                    for (int k = 0; k < 4; k++)
                    {
                        float x = k == 1 || k == 2 ? 1f : 0f, y = k >= 2 ? 1f : 0f;
                        Vector3 w = c + p.right * ((x - 0.5f) * width) + p.up * ((y - 0.5f) * height);
                        verts.Add(t.InverseTransformPoint(w));
                        normals.Add(t.InverseTransformDirection(p.normal));
                        Vector3 tr = t.InverseTransformDirection(p.right);
                        tangents.Add(new Vector4(tr.x, tr.y, tr.z, 1f));
                        uv0.Add(new Vector2(x, y));
                        uv1.Add(new Vector2(width, height));
                        uv2.Add(new Vector4(seed, lit ? 1f : 0f, kind, sill));
                    }

                    // facing the street (outward normal): clockwise seen from the front (right runs to the viewer's left)
                    idx.AddRange(new[] { baseIndex, baseIndex + 1, baseIndex + 2, baseIndex, baseIndex + 2, baseIndex + 3 });
                    panes++;
                    if (lit) litPanes++;
                }

                if (verts.Count == 0) continue;
                var mesh = new Mesh { name = "Interiors_" + go.name.Replace('|', '_') };
                mesh.SetVertices(verts);
                mesh.SetNormals(normals);
                mesh.SetTangents(tangents);
                mesh.SetUVs(0, uv0);
                mesh.SetUVs(1, uv1);
                mesh.SetUVs(2, uv2);
                mesh.SetTriangles(idx, 0);
                mesh.RecalculateBounds();
                string path = $"{MeshFolder}/{mesh.name}.asset";
                AssetDatabase.DeleteAsset(path);
                AssetDatabase.CreateAsset(mesh, path);

                var holder = new GameObject(GroupName);
                holder.transform.SetParent(t, false);
                holder.AddComponent<MeshFilter>().sharedMesh = mesh;
                var mr = holder.AddComponent<MeshRenderer>();
                mr.sharedMaterial = night;
                mr.shadowCastingMode = ShadowCastingMode.Off;
                mr.receiveShadows = false;
                holder.isStatic = true;
                swaps.Add(new L1ArtLighting.Swap { renderer = mr, day = new[] { day }, night = new[] { night } });
                models++;
            }

            report.Add($"window interiors: {panes} panes in {models} models ({litPanes} lit by the model's own window emitters)");
            return panes;
        }
    }
}
