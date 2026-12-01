using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using DryRun.Level;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M6-L1 walk fixes (interior shell and upper floor): the views of Jayme's first free walk of L1, re-taken from the same
    // cameras before and after each fix, as JPG in Builds/l1-ref/show (walk_interior_<view>_<tag>.jpg, tag from
    // DRYRUN_WALK_TAG, default "after"); and a probe of what stands in the stair void, under the first floor's ceilings and
    // in the strong room, written to Builds/L1/walk_probe.txt.
    public static partial class L1Snapshots
    {
        const float WalkFovV = 75f;     // the player camera (PlayerFactory)

        static readonly (string name, Vector3 from, Vector3 to, bool night, bool day)[] WalkViews =
        {
            // Jayme's shots 1 to 5 (01-12), from the same places as near as the pictures show them
            ("stair_foot", new Vector3(7.75f, 2.2f, 6.45f), new Vector3(9.05f, -0.3f, 8.0f), true, false),
            ("stair_down", new Vector3(9.0f, 1.65f, 6.5f), new Vector3(9.0f, -1.3f, 8.9f), true, true),
            ("stair_top", new Vector3(9.05f, 5.0f, 6.55f), new Vector3(9.35f, 1.0f, 8.4f), true, false),
            ("stair_top_door", new Vector3(9.6f, 5.6f, 7.6f), new Vector3(8.2f, 3.2f, 6.6f), true, false),
            ("stair_threshold", new Vector3(9.2f, 3.9f, 6.75f), new Vector3(8.4f, 3.2f, 6.75f), true, false),
            ("office_gable", new Vector3(1.55f, 4.85f, 2.6f), new Vector3(1.35f, 5.75f, 5.9f), true, true),
            ("office_lines", new Vector3(0.2f, 4.85f, 3.7f), new Vector3(2.9f, 5.05f, 4.3f), true, true),
            ("office_desk", new Vector3(2.75f, 5.05f, 3.15f), new Vector3(1.55f, 3.55f, 1.25f), true, true),
            ("office_visitor", new Vector3(0.6f, 4.85f, 0.45f), new Vector3(2.2f, 3.9f, 1.9f), true, false),
            ("office_west", new Vector3(2.6f, 4.85f, 3.0f), new Vector3(-1.2f, 5.2f, 3.6f), true, false),
            ("workshop", new Vector3(4.6f, 4.85f, 3.3f), new Vector3(4.6f, 4.6f, 0.1f), true, false),
            // the back-of-house conduit beside the door jambs, up to its ceiling box
            ("conduit_workshop", new Vector3(4.4f, 4.6f, 2.0f), new Vector3(4.0f, 5.6f, 3.5f), false, true),
            ("conduit_upperhall", new Vector3(4.4f, 4.6f, 4.9f), new Vector3(3.1f, 5.6f, 4.15f), false, true),
            ("upperhall", new Vector3(8.0f, 4.85f, 8.8f), new Vector3(3.6f, 4.6f, 4.4f), true, false),
            ("staffroom", new Vector3(11.0f, 4.85f, 6.4f), new Vector3(12.6f, 4.6f, 9.1f), true, false),
            ("strongroom_door", new Vector3(8.75f, 1.65f, 6.75f), new Vector3(10.8f, 1.25f, 6.75f), true, true),
            ("strongroom_door_close", new Vector3(9.4f, 1.65f, 6.4f), new Vector3(10.8f, 1.2f, 6.8f), true, true),
            ("strongroom_inside", new Vector3(11.0f, 1.65f, 6.5f), new Vector3(11.8f, 0.7f, 9.1f), true, true),
        };

        [MenuItem("Dry Run/L1 Art/Capture Walk Interior")]
        public static void CaptureWalkInterior()
        {
            EditorSceneManager.OpenScene(L1Builder.ScenePath);
            ShaderUtil.allowAsyncCompilation = false;
            Directory.CreateDirectory(ShowFolder);
            L1ArtLighting art = Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            if (art == null) throw new System.InvalidOperationException("No L1_Art: run Dry Run > L1 Art > Import and Place");
            string tag = System.Environment.GetEnvironmentVariable("DRYRUN_WALK_TAG") ?? "after";
            string only = System.Environment.GetEnvironmentVariable("DRYRUN_WALK_ONLY");
            var people = new[] { "Level/Day", "Level/Security/Guard", "Player" }.Select(GameObject.Find).Where(g => g != null).ToList();
            foreach (GameObject g in people) g.SetActive(false);
            // The doors Jayme had open on his walk: every inside leaf of the jeweller turned to its open angle.
            foreach (Door d in Object.FindObjectsByType<Door>(FindObjectsInactive.Exclude))
                if (d.pivot != null && System.Environment.GetEnvironmentVariable("DRYRUN_WALK_SHUT") != "1" && d.name != "Strong Room Door" && !d.name.Contains("Front") &&
                    !d.name.Contains("Canal") && !d.name.Contains("Side") && !d.name.Contains("Fire"))
                    d.pivot.localRotation = Quaternion.AngleAxis(d.openAngle, d.axis);
            var views = WalkViews.ToList();
            string extra = System.Environment.GetEnvironmentVariable("DRYRUN_WALK_EXTRA");
            if (!string.IsNullOrEmpty(extra))
                foreach (string e in extra.Split(';'))
                {
                    string[] p = e.Split(':');
                    float[] a = p[1].Split(',').Select(s => float.Parse(s, CultureInfo.InvariantCulture)).ToArray();
                    float[] b = p[2].Split(',').Select(s => float.Parse(s, CultureInfo.InvariantCulture)).ToArray();
                    views.Add((p[0], new Vector3(a[0], a[1], a[2]), new Vector3(b[0], b[1], b[2]), true, false));
                }

            var written = new List<string>();
            foreach (bool day in new[] { false, true })
            {
                L1ArtImport.SetState(art, day);
                sky = art.Background;
                skybox = art.Sky != null;
                Shot("warmup", WalkViews[0].from, LookAt(WalkViews[0].from, WalkViews[0].to), WalkFovV, 640, 360);
                File.Delete($"{Folder}/warmup.png");
                foreach (var v in views)
                {
                    if (day ? !v.day : !v.night) continue;
                    if (!string.IsNullOrEmpty(only) && !only.Split(',').Contains(v.name)) continue;
                    string png = Shot("walk_" + v.name, v.from, LookAt(v.from, v.to), WalkFovV, 1920, 890, 0f, 600f);
                    var image = new Texture2D(2, 2);
                    image.LoadImage(File.ReadAllBytes(png));
                    string suffix = v.day && v.night ? (day ? "_day" : "_night") : "";
                    string to = $"{ShowFolder}/walk_interior_{v.name}{suffix}_{tag}.jpg";
                    File.WriteAllBytes(to, image.EncodeToJPG(88));
                    Object.DestroyImmediate(image);
                    File.Delete(png);
                    written.Add(to);
                }
            }

            skybox = false;
            L1ArtImport.SetState(art, false);
            art.mode = L1ArtLighting.Mode.FollowPhase;
            foreach (GameObject g in people) g.SetActive(true);
            Debug.Log($"[DryRun] L1 walk views ({tag}): {written.Count} pictures in {ShowFolder}");
        }

        // ---------------------------------------------------------------- probe

        const int ProbeLayer = 31;

        [MenuItem("Dry Run/L1 Art/Probe Walk Interior")]
        public static void ProbeWalkInterior()
        {
            EditorSceneManager.OpenScene(L1Builder.ScenePath);
            var report = new StringBuilder();
            var ci = CultureInfo.InvariantCulture;
            var probes = new List<GameObject>();
            var owner = new Dictionary<Collider, Renderer>();
            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            {
                if (!r.enabled || !(r is MeshRenderer)) continue;
                Bounds b = r.bounds;
                if (b.max.x < -2f || b.min.x > 13.5f || b.max.z < -0.5f || b.min.z > 11f || b.max.y < -3f || b.min.y > 8f) continue;
                MeshFilter mf = r.GetComponent<MeshFilter>();
                if (mf == null || mf.sharedMesh == null) continue;
                var go = new GameObject("probe");
                go.layer = ProbeLayer;
                go.transform.SetPositionAndRotation(r.transform.position, r.transform.rotation);
                go.transform.localScale = r.transform.lossyScale;
                var mc = go.AddComponent<MeshCollider>();
                mc.sharedMesh = mf.sharedMesh;
                owner[mc] = r;
                probes.Add(go);
            }

            Physics.SyncTransforms();
            Physics.queriesHitBackfaces = true;
            int mask = 1 << ProbeLayer;

            string Name(Collider c)
            {
                Renderer r = owner[c];
                string path = r.name;
                for (Transform t = r.transform.parent; t != null && path.Length < 160; t = t.parent) path = t.name + "/" + path;
                string mat = r.sharedMaterials.Length > 0 && r.sharedMaterials[0] != null ? r.sharedMaterials[0].name : "-";
                return path + " [" + mat + "]";
            }

            void Column(string title, float x0, float x1, float z0, float z1, float yTop, float yBottom, float step)
            {
                report.AppendLine($"== {title}: down from {yTop} to {yBottom}, x {x0}..{x1}, z {z0}..{z1}");
                var agg = new Dictionary<string, (int n, float ymin, float ymax, float xmin, float xmax, float zmin, float zmax)>();
                for (float x = x0; x <= x1 + 1e-4f; x += step)
                for (float z = z0; z <= z1 + 1e-4f; z += step)
                    foreach (RaycastHit h in AllHits(new Vector3(x, yTop, z), yTop - yBottom, mask))
                    {
                        string k = Name(h.collider) + string.Format(ci, " @y{0:0.0}", h.point.y);
                        agg.TryGetValue(k, out var a);
                        if (a.n == 0) a = (0, 99f, -99f, 99f, -99f, 99f, -99f);
                        a = (a.n + 1, Mathf.Min(a.ymin, h.point.y), Mathf.Max(a.ymax, h.point.y), Mathf.Min(a.xmin, x), Mathf.Max(a.xmax, x), Mathf.Min(a.zmin, z), Mathf.Max(a.zmax, z));
                        agg[k] = a;
                    }

                foreach (var kv in agg.OrderBy(k => -k.Value.ymax))
                    report.AppendLine(string.Format(ci, "  {0,5} hits y {1:0.00}..{2:0.00} x {3:0.00}..{4:0.00} z {5:0.00}..{6:0.00}  {7}", kv.Value.n, kv.Value.ymin, kv.Value.ymax, kv.Value.xmin, kv.Value.xmax, kv.Value.zmin, kv.Value.zmax, kv.Key));
            }

            void Ceiling(string title, float x0, float x1, float z0, float z1, float yFrom, float flat, float step)
            {
                report.AppendLine($"== {title}: first hit up from {yFrom}, x {x0}..{x1}, z {z0}..{z1}; hits below {flat}");
                var agg = new Dictionary<string, (int n, float ymin, float ymax, float xmin, float xmax, float zmin, float zmax)>();
                for (float x = x0; x <= x1 + 1e-4f; x += step)
                for (float z = z0; z <= z1 + 1e-4f; z += step)
                {
                    if (!Physics.Raycast(new Vector3(x, yFrom, z), Vector3.up, out RaycastHit h, 6f, mask)) continue;
                    if (h.point.y >= flat) continue;
                    string k = Name(h.collider);
                    agg.TryGetValue(k, out var a);
                    if (a.n == 0) a = (0, 99f, -99f, 99f, -99f, 99f, -99f);
                    a = (a.n + 1, Mathf.Min(a.ymin, h.point.y), Mathf.Max(a.ymax, h.point.y), Mathf.Min(a.xmin, x), Mathf.Max(a.xmax, x), Mathf.Min(a.zmin, z), Mathf.Max(a.zmax, z));
                    agg[k] = a;
                }

                foreach (var kv in agg.OrderBy(k => k.Value.ymin))
                    report.AppendLine(string.Format(ci, "  {0,5} hits y {1:0.00}..{2:0.00} x {3:0.00}..{4:0.00} z {5:0.00}..{6:0.00}  {7}", kv.Value.n, kv.Value.ymin, kv.Value.ymax, kv.Value.xmin, kv.Value.xmax, kv.Value.zmin, kv.Value.zmax, kv.Key));
            }

            IEnumerable<RaycastHit> AllHits(Vector3 from, float length, int m)
            {
                float done = 0f;
                while (done < length && Physics.Raycast(from + Vector3.down * done, Vector3.down, out RaycastHit h, length - done, m, QueryTriggerInteraction.Collide))
                {
                    yield return h;
                    done += h.distance + 0.003f;
                }
            }

            Column("Stairwell void (all storeys)", 8.5f, 10.7f, 7.3f, 10.3f, 7.0f, -2.75f, 0.1f);
            Column("Stairwell south strip", 8.5f, 10.7f, 6.1f, 7.25f, 7.0f, -2.75f, 0.1f);
            Ceiling("Office", -1.15f, 2.85f, 0.15f, 5.85f, 4.6f, 6.15f, 0.1f);
            Ceiling("Workshop", 3.1f, 5.9f, 0.1f, 3.5f, 4.6f, 6.15f, 0.1f);
            Ceiling("Upper Hall", 3.1f, 8.3f, 3.7f, 9.3f, 4.6f, 6.15f, 0.1f);
            Ceiling("Staff Room", 10.9f, 12.7f, 6.1f, 9.3f, 4.6f, 6.15f, 0.1f);
            Ceiling("Stairwell first", 8.5f, 10.7f, 6.1f, 10.3f, 4.6f, 6.15f, 0.1f);

            report.AppendLine("== Strong room renderers (bounds centre in x 10.8..12.9, z 6.0..9.5, y -0.2..3.2)");
            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include))
            {
                Vector3 c = r.bounds.center;
                if (c.x < 10.8f || c.x > 12.9f || c.z < 6.0f || c.z > 9.5f || c.y < -0.2f || c.y > 3.2f) continue;
                string path = r.name;
                for (Transform t = r.transform.parent; t != null; t = t.parent) path = t.name + "/" + path;
                report.AppendLine(string.Format(ci, "  {0} enabled {1} active {2} centre {3} size {4} mat {5}", path, r.enabled, r.gameObject.activeInHierarchy, c, r.bounds.size,
                    string.Join(",", r.sharedMaterials.Where(m => m != null).Select(m => m.name))));
            }

            report.AppendLine("== Lights near the strong room and the stairwell");
            foreach (Light l in Object.FindObjectsByType<Light>(FindObjectsInactive.Include))
            {
                Vector3 p = l.transform.position;
                if (p.x < 8.3f || p.x > 13f || p.z < 5.9f || p.z > 10.5f || p.y > 3.3f) continue;
                report.AppendLine(string.Format(ci, "  {0} at {1} type {2} intensity {3} range {4} enabled {5} active {6} mode {7}", l.name, p, l.type, l.intensity, l.range, l.enabled, l.gameObject.activeInHierarchy, l.lightmapBakeType));
            }

            report.AppendLine("== Office fit-out transforms");
            foreach (Transform t in Object.FindObjectsByType<Transform>(FindObjectsInactive.Include))
                if (t.name.Contains("Office_Chair") || t.name.Contains("Office_Desk") || t.name.Contains("Knee"))
                {
                    string path = t.name;
                    for (Transform p = t.parent; p != null; p = p.parent) path = p.name + "/" + path;
                    Collider col = t.GetComponent<Collider>();
                    Renderer[] rs = t.GetComponentsInChildren<Renderer>(true);
                    Bounds rb = rs.Length > 0 ? rs[0].bounds : new Bounds();
                    foreach (Renderer r in rs) rb.Encapsulate(r.bounds);
                    report.AppendLine(string.Format(ci, "  {0} pos {1} yaw {2:0.0} collider {3} renderers min {4} max {5}", path, t.position, t.eulerAngles.y,
                        col != null ? col.bounds.ToString() : "-", rb.min, rb.max));
                }

            report.AppendLine("== Door kits: signs and readers");
            foreach (Door d in Object.FindObjectsByType<Door>(FindObjectsInactive.Include))
            {
                report.AppendLine(string.Format(ci, "  {0}: root {1} fwd {2} leaf local x {3:0.00} centre {4}", d.name, d.transform.position, d.transform.forward, d.leaf != null ? d.leaf.transform.localPosition.x : 0f, d.DoorwayCenter));
                foreach (Transform t in d.GetComponentsInChildren<Transform>(true))
                    if (t.name.StartsWith("SM_Door_Sign") || t.name.StartsWith("SM_Door_Reader") || t.name.StartsWith("SM_Door_Iron"))
                        report.AppendLine(string.Format(ci, "     {0} at {1} facing {2} lossy {3}", t.name, t.position, t.forward, t.lossyScale));
            }

            foreach (GameObject g in probes) Object.DestroyImmediate(g);
            Directory.CreateDirectory("Builds/L1");
            File.WriteAllText("Builds/L1/walk_probe.txt", report.ToString());
            Debug.Log("[DryRun] L1 walk probe: Builds/L1/walk_probe.txt");
        }
    }
}
