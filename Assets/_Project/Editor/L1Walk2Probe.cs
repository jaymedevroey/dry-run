using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using DryRun.Heist;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M6-L1 second walk round (geometry and placement): a probe of the scene for the six findings, written to
    // Builds/L1/walk2_probe.txt. Sight lines from the quay through the humpback bridge's arch (what the eye lands on,
    // by renderer and sub-mesh material), the floor at the stair door, the office desk's art against its grey-box boxes
    // and hiding volume, the library shrubs inside the jeweller and the lights near the lane to the chapel.
    public static class L1Walk2Probe
    {
        const int ProbeLayer = 31;

        public static readonly (string name, Vector3 eye)[] ArchEyes =
        {
            ("quay_roadworks", new Vector3(-10.3f, 1.65f, 17.0f)),
            ("quay_south", new Vector3(-10.3f, 1.65f, 2.0f)),
            ("pavement_roadworks", new Vector3(-3.4f, 1.77f, 16.8f)),
        };

        [MenuItem("Dry Run/L1 Art/Probe Walk 2")]
        public static void Run()
        {
            if (System.Environment.GetEnvironmentVariable("DRYRUN_WALK_TAG") != null) L1Snapshots.CaptureWalkInterior();
            EditorSceneManager.OpenScene(L1Builder.ScenePath);
            var ci = CultureInfo.InvariantCulture;
            var report = new StringBuilder();
            var owner = new Dictionary<Collider, Renderer>();
            var probes = new List<GameObject>();
            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            {
                if (!r.enabled || !(r is MeshRenderer)) continue;
                Bounds b = r.bounds;
                bool near = b.max.x > -2.5f && b.min.x < 14f && b.max.z > -1f && b.min.z < 11.5f && b.min.y < 8f;
                bool canal = b.max.x > -140f && b.min.x < 10f && b.max.z > 40f && b.min.z < 200f;
                if (!near && !canal) continue;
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
            Physics.queriesHitBackfaces = false;
            int mask = 1 << ProbeLayer;

            string Name(RaycastHit h)
            {
                Renderer r = owner[(Collider)h.collider];
                Mesh mesh = ((MeshCollider)h.collider).sharedMesh;
                string mat = "-";
                int tri = h.triangleIndex * 3;
                for (int s = 0; s < mesh.subMeshCount; s++)
                {
                    var d = mesh.GetSubMesh(s);
                    if (tri >= d.indexStart && tri < d.indexStart + d.indexCount)
                    {
                        Material[] m = r.sharedMaterials;
                        mat = s < m.Length && m[s] != null ? m[s].name : "?";
                        break;
                    }
                }
                string path = r.name;
                for (Transform t = r.transform.parent; t != null && path.Length < 120; t = t.parent) path = t.name + "/" + path;
                return path + " [" + mat + "]";
            }

            // 1. through the arch
            foreach (var e in ArchEyes)
            {
                Vector3 to = new Vector3(-17.6f, -0.5f, 52.5f);
                float yaw0 = Mathf.Atan2(to.x - e.eye.x, to.z - e.eye.z) * Mathf.Rad2Deg;
                report.AppendLine(string.Format(ci, "== arch {0} eye {1} yaw to arch {2:0.0}", e.name, e.eye, yaw0));
                for (float dy = -6f; dy <= 6.01f; dy += 1f)
                for (float down = 0.5f; down <= 6.01f; down += 0.5f)
                {
                    Vector3 dir = Quaternion.Euler(down, yaw0 + dy, 0f) * Vector3.forward;
                    if (!Physics.Raycast(e.eye, dir, out RaycastHit h, 400f, mask)) { report.AppendLine(string.Format(ci, "  yaw {0:+0;-0} down {1:0.0}: nothing", dy, down)); continue; }
                    report.AppendLine(string.Format(ci, "  yaw {0:+0;-0} down {1:0.0}: {2:0.0} m at ({3:0.0}, {4:0.00}, {5:0.0}) n.y {6:0.00} {7}", dy, down, h.distance, h.point.x, h.point.y, h.point.z, h.normal.y, Name(h)));
                }
            }

            // 2. the floor at the stair door
            report.AppendLine("== stair door floor: first hit down from y 0.6, x 7.9..9.0, z 6.0..7.5");
            var agg = new Dictionary<string, (int n, float y0, float y1, float x0, float x1, float z0, float z1)>();
            for (float x = 7.9f; x <= 9.0f; x += 0.025f)
            for (float z = 6.0f; z <= 7.5f; z += 0.025f)
            {
                if (!Physics.Raycast(new Vector3(x, 0.6f, z), Vector3.down, out RaycastHit h, 1.5f, mask)) continue;
                string k = Name(h) + string.Format(ci, " @y{0:0.000}", h.point.y);
                agg.TryGetValue(k, out var a);
                if (a.n == 0) a = (0, 99f, -99f, 99f, -99f, 99f, -99f);
                agg[k] = (a.n + 1, Mathf.Min(a.y0, h.point.y), Mathf.Max(a.y1, h.point.y), Mathf.Min(a.x0, x), Mathf.Max(a.x1, x), Mathf.Min(a.z0, z), Mathf.Max(a.z1, z));
            }
            foreach (var kv in agg.OrderBy(k => k.Value.x0))
                report.AppendLine(string.Format(ci, "  {0,5} x {1:0.000}..{2:0.000} z {3:0.000}..{4:0.000}  {5}", kv.Value.n, kv.Value.x0, kv.Value.x1, kv.Value.z0, kv.Value.z1, kv.Key));

            // 4. the office desk
            report.AppendLine("== office desk");
            foreach (Transform t in Object.FindObjectsByType<Transform>(FindObjectsInactive.Include))
            {
                if (!(t.name.Contains("Office Desk") || t.name.StartsWith("SM_L1_Upper_Office_Desk") || t.name.Contains("Knee"))) continue;
                Collider c = t.GetComponent<Collider>();
                Renderer[] rs = t.GetComponentsInChildren<Renderer>(true);
                Bounds rb = rs.Length > 0 ? rs[0].bounds : new Bounds();
                foreach (Renderer r in rs) rb.Encapsulate(r.bounds);
                HidingSpot hs = t.GetComponent<HidingSpot>();
                report.AppendLine(string.Format(ci, "  {0} pos {1} collider {2} renderers {3}..{4} hiding {5}", t.name, t.position,
                    c != null ? c.bounds.min + ".." + c.bounds.max + (c.enabled ? "" : " (off)") : "-", rb.min, rb.max,
                    hs != null ? hs.volume.min + ".." + hs.volume.max + " opening " + hs.opening : "-"));
                foreach (Collider cc in t.GetComponentsInChildren<Collider>(true))
                    if (cc != c && cc.gameObject.layer != ProbeLayer) report.AppendLine(string.Format(ci, "     child collider {0} {1}..{2}", cc.name, cc.bounds.min, cc.bounds.max));
            }

            // 3. library shrubs indoors
            report.AppendLine("== library trees and shrubs inside x -1.5..13, z 0..10.5");
            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include))
            {
                Vector3 c = r.bounds.center;
                if (c.x < -1.5f || c.x > 13f || c.z < 0f || c.z > 10.5f || c.y < -3f || c.y > 7f) continue;
                if (!(r.name.Contains("Trees_") || r.name.Contains("Plant"))) continue;
                string path = r.name;
                for (Transform t = r.transform.parent; t != null; t = t.parent) path = t.name + "/" + path;
                report.AppendLine(string.Format(ci, "  {0} centre {1} size {2} mats {3}", path, c, r.bounds.size, string.Join(",", r.sharedMaterials.Where(m => m != null).Select(m => m.name))));
            }

            // 5. lights by the lane
            report.AppendLine("== lights x < -28, z 40..70");
            foreach (Light l in Object.FindObjectsByType<Light>(FindObjectsInactive.Include))
            {
                Vector3 p = l.transform.position;
                if (p.x > -28f || p.z < 40f || p.z > 70f) continue;
                report.AppendLine(string.Format(ci, "  {0} at {1} {2} intensity {3} range {4} shadows {5} layer {6}", l.name, p, l.type, l.intensity, l.range, l.shadows, l.renderingLayerMask));
            }

            foreach (GameObject g in probes) Object.DestroyImmediate(g);
            Directory.CreateDirectory("Builds/L1");
            File.WriteAllText("Builds/L1/walk2_probe.txt", report.ToString());
            Debug.Log("[DryRun] L1 walk 2 probe: Builds/L1/walk2_probe.txt");
        }
    }
}