using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M6 L1 polish: where a player's sight line through a window reaches emptiness. Every visible renderer of the scene
    // gets a temporary mesh collider on a layer of its own (nothing is saved); rays go from eye points on both streets, the
    // quay and inside the jeweller (every floor) through sample points on every glass face of the buildings. A ray that
    // reaches the glass unobstructed and then meets nothing within MaxDepth behind it, or meets a different building or
    // the outside (another placed model or the ground more than Room metres behind the pane), is a leak: the view through
    // the window shows the world behind the house. Builds/L1/view_check.txt lists leaks by model and pane.
    public static class L1ViewCheck
    {
        public const string ReportPath = "Builds/L1/view_check.txt";
        const int Layer = 30;
        const float MaxDepth = 40f, Room = 7f, Reach = 38f, Eye = 1.65f;

        public struct Pane
        {
            public string model, renderer;
            public Vector3 centre, normal;
            public int samples, seen, leaks;
            public string example;
        }

        // Eye points a player reaches: the pavements and carriageways of both streets, the junction, the quay walkways,
        // the cafe terrace, the yard, the loading bay, and the jeweller's rooms on its three floors.
        public static List<Vector3> EyePoints()
        {
            var e = new List<Vector3>();
            for (float x = -8f; x <= 16f; x += 2f)
            {
                e.Add(new Vector3(x, Eye, -2.0f));      // north pavement, Quay Road
                e.Add(new Vector3(x, Eye, -7.4f));      // Quay Road carriageway
                e.Add(new Vector3(x, Eye, -12.4f));     // bays / quay strip
                e.Add(new Vector3(x, Eye, -14.4f));     // quay walkway, south arm
            }

            for (float z = -3f; z <= 17f; z += 2f)
            {
                e.Add(new Vector3(-5.6f, Eye, z));      // Canal Side carriageway
                e.Add(new Vector3(-8.4f, Eye, z));      // west bays / strip
                e.Add(new Vector3(-10.3f, Eye, z));     // quay walkway, west arm
                e.Add(new Vector3(-2.8f, Eye, z));      // east pavement (cafe terrace)
            }

            e.Add(new Vector3(10.5f, Eye, 3f));
            e.Add(new Vector3(10.0f, Eye, 0f));
            e.Add(new Vector3(13.9f, Eye, -2.9f));
            e.Add(new Vector3(12.3f, 3.2f + Eye, 4.6f));
            foreach (float y in new[] { -2.6f + Eye, Eye, 3.2f + Eye })
            foreach (Vector2 p in new[] { new Vector2(1.0f, 2.0f), new Vector2(3.0f, 3.5f), new Vector2(4.5f, 1.5f), new Vector2(7.0f, 7.5f), new Vector2(9.5f, 8.0f), new Vector2(11.8f, 8.0f), new Vector2(4.5f, 8.0f) })
                e.Add(new Vector3(p.x, y, p.y));
            return e;
        }

        [MenuItem("Dry Run/L1 Art/Check Views Through Windows")]
        public static void Run()
        {
            EditorSceneManager.OpenScene(L1Builder.ScenePath, OpenSceneMode.Single);
            List<Pane> panes = Check(EyePoints());
            Write(panes);
        }

        public static void Write(List<Pane> panes)
        {
            var lines = new List<string> { $"panes {panes.Count}, seen {panes.Count(p => p.seen > 0)}, leaking {panes.Count(p => p.leaks > 0)} ({panes.Sum(p => p.leaks)} of {panes.Sum(p => p.seen)} seen rays)" };
            foreach (Pane p in panes.Where(p => p.leaks > 0).OrderByDescending(p => p.leaks))
                lines.Add(string.Format(CultureInfo.InvariantCulture, "LEAK {0} leaks/{1} seen  {2} [{3}] at ({4:0.00}, {5:0.00}, {6:0.00}) n ({7:0.0}, {8:0.0}, {9:0.0}) e.g. {10}",
                    p.leaks, p.seen, p.model, p.renderer, p.centre.x, p.centre.y, p.centre.z, p.normal.x, p.normal.y, p.normal.z, p.example));
            Directory.CreateDirectory(Path.GetDirectoryName(ReportPath));
            File.WriteAllLines(ReportPath, lines);
            Debug.Log("[DryRun] L1 view check: " + lines[0]);
        }

        static string Owner(Transform t)
        {
            for (Transform c = t; c != null; c = c.parent)
                if (c.name.Contains("|")) return c.name;
            return t.root.name == "Level" ? "Level/" + t.name : t.root.name + "/" + t.name;
        }

        static bool IsGlass(Material m) => m != null && m.name.Contains("Glass") && !m.name.Contains("Car");

        // Panes are clustered per renderer by plane and proximity (a window's lights together).
        public static List<Pane> Check(List<Vector3> eyes)
        {
            var temp = new List<GameObject>();
            var glassOf = new Dictionary<Collider, Renderer>();
            var ownerOf = new Dictionary<Collider, string>();
            var glassRenderers = new List<(Renderer r, MeshFilter f, int[] subs)>();
            try
            {
                foreach (MeshRenderer r in Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude))
                {
                    if (!r.enabled || r.GetComponent<ReflectionProbe>() != null) continue;
                    // DRYRUN_VC_NO_INTERIORS=1: as if the window interiors were not there (the state before them)
                    if (r.name == L1WindowInteriors.GroupName && System.Environment.GetEnvironmentVariable("DRYRUN_VC_NO_INTERIORS") == "1") continue;
                    MeshFilter f = r.GetComponent<MeshFilter>();
                    if (f == null || f.sharedMesh == null) continue;
                    string owner = Owner(r.transform);
                    // see-through on purpose: the bus shelter, the vehicles' glass, the excavator's cab
                    if (owner.StartsWith("SM_L1_Vehicles", System.StringComparison.Ordinal)) continue;
                    bool clear = owner.StartsWith("SM_L1_Furniture", System.StringComparison.Ordinal) || owner.StartsWith("SM_L1_Roadworks", System.StringComparison.Ordinal);
                    Material[] mats = r.sharedMaterials;
                    var glassSubs = Enumerable.Range(0, Mathf.Min(mats.Length, f.sharedMesh.subMeshCount)).Where(i => IsGlass(mats[i])).ToArray();
                    // a physics ray meets each collider once: glass and the rest of a mesh get colliders of their own,
                    // so the walls behind a pane of the same model are still met
                    var opaqueSubs = Enumerable.Range(0, f.sharedMesh.subMeshCount).Where(i => !glassSubs.Contains(i)).ToArray();
                    foreach (bool glassPart in new[] { false, true })
                    {
                        int[] subs = glassPart ? glassSubs : opaqueSubs;
                        if (subs.Length == 0) continue;
                        var go = new GameObject("ViewCheckCollider") { layer = Layer, hideFlags = HideFlags.DontSave };
                        go.transform.SetParent(r.transform, false);
                        var part = new Mesh { hideFlags = HideFlags.DontSave, indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
                        part.vertices = f.sharedMesh.vertices;
                        part.triangles = subs.SelectMany(s => f.sharedMesh.GetTriangles(s)).ToArray();
                        var mc = go.AddComponent<MeshCollider>();
                        mc.sharedMesh = part;
                        temp.Add(go);
                        ownerOf[mc] = owner;
                        if (glassPart) glassOf[mc] = r;
                    }

                    if (glassSubs.Length > 0 && !clear) glassRenderers.Add((r, f, glassSubs));
                }

                Physics.SyncTransforms();
                var panes = new List<Pane>();
                int mask = 1 << Layer;
                foreach (var (r, f, subs) in glassRenderers)
                {
                    // the panes as the window interiors see them (L1WindowInteriors.Panes): vertical glass, by window
                    Transform model = r.transform;
                    while (model.parent != null && !model.name.Contains("|")) model = model.parent;
                    Bounds mb = r.bounds;
                    foreach (Renderer x in model.GetComponentsInChildren<Renderer>()) mb.Encapsulate(x.bounds);
                    foreach (L1WindowInteriors.Pane wp in L1WindowInteriors.Panes((MeshRenderer)r, mb.center))
                    {
                        var pane = new Pane { model = Owner(r.transform), renderer = r.name, centre = wp.centre, normal = wp.normal };
                        var samples = new List<Vector3>();
                        foreach (float u in new[] { -0.3f, 0f, 0.3f })
                        foreach (float w in new[] { -0.3f, 0f, 0.3f })
                            samples.Add(wp.centre + wp.right * (u * wp.width) + wp.up * (w * wp.height));
                        foreach (Vector3 eye in eyes)
                        foreach (Vector3 p in samples)
                        {
                            Vector3 d = p - eye;
                            float dist = d.magnitude;
                            if (dist < 0.3f || dist > Reach) continue;
                            d /= dist;
                            RaycastHit[] hits = Physics.RaycastAll(eye, d, dist + MaxDepth, mask, QueryTriggerInteraction.Ignore);
                            System.Array.Sort(hits, (x, y) => x.distance.CompareTo(y.distance));
                            pane.samples++;
                            // something opaque before the pane: not seen from here
                            bool blocked = false, reached = false;
                            int k = 0;
                            for (; k < hits.Length; k++)
                            {
                                bool glass = glassOf.ContainsKey(hits[k].collider);
                                if (hits[k].distance < dist - 0.03f)
                                {
                                    if (!glass) { blocked = true; break; }
                                    continue;
                                }

                                reached = true;
                                break;
                            }

                            if (blocked || !reached) continue;
                            pane.seen++;
                            string behind = null;
                            float depth = MaxDepth;
                            for (; k < hits.Length; k++)
                            {
                                if (hits[k].distance <= dist + 0.03f || glassOf.ContainsKey(hits[k].collider)) continue;
                                behind = ownerOf[hits[k].collider];
                                depth = hits[k].distance - dist;
                                break;
                            }

                            bool leak = behind == null || (depth > Room && behind != pane.model);
                            if (!leak) continue;
                            pane.leaks++;
                            if (pane.example == null)
                                pane.example = string.Format(CultureInfo.InvariantCulture, "eye ({0:0.0},{1:0.0},{2:0.0}) -> {3} at {4:0.0} m behind", eye.x, eye.y, eye.z, behind ?? "nothing", depth);
                        }

                        panes.Add(pane);
                    }
                }

                return panes;
            }
            finally
            {
                foreach (GameObject g in temp) Object.DestroyImmediate(g);
            }
        }
    }
}
