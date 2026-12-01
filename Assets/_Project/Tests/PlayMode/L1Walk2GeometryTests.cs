using System.Collections;
using System.Collections.Generic;
using System.Linq;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace DryRun.Tests
{
    // M6-L1 second walk (01-12), geometry and placement: the canal is seen to run on through the humpback bridge's arch
    // from where a player can stand, the stair door's threshold reads as one, the indoor pot plants are room plants, the
    // office desk's collider and knee-hole are the desk one sees, the lane lamps light the lane, and the far bank has
    // landform. Measured on the built scene with the art (L1_Art) in.
    public class L1Walk2GeometryTests
    {
        const string ScenePath = "Assets/_Project/Scenes/L1.unity";
        const int ProbeLayer = 31, Width = 960, Height = 540;
        static int teardowns;

        readonly List<GameObject> probes = new List<GameObject>();
        Camera view;
        FirstPersonController player;
        RenderTexture target;

        // Eyes a player reaches without admin mode: the quay at the roadworks fence, the quay at the south end of the west
        // arm, the pavement at the roadworks fence (LEVEL_L1 11: the playable polygon ends at z 17.5).
        public static readonly Vector3[] ArchEyes = { new Vector3(-10.3f, 1.65f, 17.0f), new Vector3(-10.3f, 1.65f, 2.0f), new Vector3(-3.4f, 1.77f, 16.8f) };
        static readonly Vector3 ArchCentre = new Vector3(-17.6f, -0.5f, 52.5f);     // B22's arch over the west arm
        const float BridgeBack = 55.5f, ArchTop = 1.0f, WaterY = -2.2f;

        IEnumerator Load(bool day)
        {
            Time.captureFramerate = 50;
            Session.Begin(day ? LevelPhase.Day : LevelPhase.Night);
#if UNITY_EDITOR
            yield return UnityEditor.SceneManagement.EditorSceneManager.LoadSceneAsyncInPlayMode(ScenePath, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene("L1");
#endif
            yield return null;
            yield return null;
            Assert.IsNotNull(GameObject.Find("L1_Art"), "No L1_Art: rebuild with Dry Run > Rebuild L1 (art on)");
            player = Object.FindAnyObjectByType<FirstPersonController>();
            view = player.cameraPivot.GetComponent<Camera>();
        }

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            Time.captureFramerate = 0;
            foreach (GameObject g in probes) if (g != null) Object.Destroy(g);
            probes.Clear();
            if (view != null) view.targetTexture = null;
            if (target != null) Object.Destroy(target);
            Scene l1 = SceneManager.GetSceneByName("L1");
            if (!l1.IsValid() || !l1.isLoaded) yield break;
            Scene empty = SceneManager.CreateScene("After L1 walk 2 geometry " + ++teardowns);
            SceneManager.SetActiveScene(empty);
            yield return SceneManager.UnloadSceneAsync(l1);
        }

        // A collider copy of a renderer's mesh on the probe layer.
        MeshCollider Probe(Renderer r)
        {
            MeshFilter mf = r.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) return null;
            var go = new GameObject("probe " + r.name) { layer = ProbeLayer };
            go.transform.SetPositionAndRotation(r.transform.position, r.transform.rotation);
            go.transform.localScale = r.transform.lossyScale;
            var mc = go.AddComponent<MeshCollider>();
            mc.sharedMesh = mf.sharedMesh;
            probes.Add(go);
            return mc;
        }

        static string MaterialAt(MeshCollider mc, Renderer r, int triangle)
        {
            Mesh mesh = mc.sharedMesh;
            for (int s = 0; s < mesh.subMeshCount; s++)
            {
                var d = mesh.GetSubMesh(s);
                if (triangle * 3 >= d.indexStart && triangle * 3 < d.indexStart + d.indexCount)
                    return s < r.sharedMaterials.Length && r.sharedMaterials[s] != null ? r.sharedMaterials[s].name : "";
            }
            return "";
        }

        static bool Under(Transform t, string prefix)
        {
            for (; t != null; t = t.parent) if (t.name.StartsWith(prefix, System.StringComparison.Ordinal)) return true;
            return false;
        }

        static Renderer ArtRenderer(string prefix) =>
            Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude).FirstOrDefault(r => r.name.StartsWith(prefix, System.StringComparison.Ordinal));
        // ---------------------------------------------------------------- point 1: the canal through the bridge's arch

        // Through the arch, the part of the picture beyond the bridge: water, and above it what stands there. A quay wall
        // that faces the eye there (Batch28's old canal head right behind the bridge; the bend's outer quay wall where the
        // lines of sight meet it) closes the view: under 15 % of what stands above the water, under 6 % within z 75 (the
        // canal's side walls seen at a slant from the pavement are 2 to 4 %; the old canal head filled most of it).

        [UnityTest]
        public IEnumerator Through_The_Bridge_Arch_The_Canal_Runs_On_And_No_Wall_Closes_The_View()
        {
            yield return Load(true);
            player.enabled = false;
            player.GetComponent<CharacterController>().enabled = false;
            target = new RenderTexture(Width, Height, 24, RenderTextureFormat.ARGB32) { antiAliasing = 1 };
            view.targetTexture = target;
            view.fieldOfView = 40f;
            var ids = new ObjectIdBuffer(Width, Height);
            var depth = new float[Width * Height];
            var report = new List<string>();
            try
            {
                foreach (Vector3 eye in ArchEyes)
                {
                    float yaw = Mathf.Atan2(ArchCentre.x - eye.x, ArchCentre.z - eye.z) * Mathf.Rad2Deg;
                    Transform pivot = player.cameraPivot;
                    player.transform.SetPositionAndRotation(eye - (pivot.position - player.transform.position), Quaternion.Euler(0f, yaw, 0f));
                    pivot.localRotation = Quaternion.identity;
                    for (int i = 0; i < 4; i++) yield return null;
                    int[] frame = ids.Render(view, false, null, -1, depth);
                    Matrix4x4 toWorld = view.cameraToWorldMatrix, proj = view.projectionMatrix;
                    Vector3 from = view.transform.position;
                    int opening = 0, water = 0, above = 0, wall = 0, nearWall = 0;
                    var wallNames = new Dictionary<string, int>();
                    // view-space direction with z = -1: depth (distance along the view axis) times it is the point
                    Vector3 Dir(int px) => toWorld.MultiplyVector(new Vector3(((px % Width + 0.5f) / Width * 2f - 1f + proj.m02) / proj.m00,
                        ((px / Width + 0.5f) / Height * 2f - 1f + proj.m12) / proj.m11, -1f));
                    Vector3 At(int px) => from + Dir(px) * depth[px];
                    for (int p = 0; p < frame.Length; p++)
                    {
                        int x = p % Width, y = p / Width;
                        Vector3 dir = Dir(p);
                        if (dir.z <= 0f) continue;
                        // through the arch: the line of sight passes the bridge's middle below the arch's crown
                        float t = (ArchCentre.z - from.z) / dir.z;
                        if (from.y + dir.y * t > ArchTop) continue;
                        int id = frame[p];
                        Vector3 w = id == 0 ? from + dir * 1000f : from + dir * depth[p];
                        if (w.z < BridgeBack) continue;          // the bridge itself, its abutments
                        opening++;
                        string name = id == 0 ? "(sky)" : ids.names[id];
                        if (w.y < WaterY + 0.05f && name.Contains("Water")) { water++; continue; }
                        above++;
                        if (!name.Contains("Stone_Quay") || x + 1 >= Width || y + 1 >= Height) continue;
                        // a wall that faces the eye (within 65 degrees), not a quay wall seen along the canal's side:
                        // the surface's normal from the depth of the pixels beside and above it
                        if (frame[p + 1] != id || frame[p + Width] != id) continue;
                        Vector3 normal = Vector3.Cross(At(p + Width) - w, At(p + 1) - w).normalized;
                        if (Mathf.Abs(Vector3.Dot(normal, dir.normalized)) < 0.42f) continue;
                        wall++;
                        if (w.z < 75f) nearWall++;
                        wallNames.TryGetValue(name, out int n);
                        wallNames[name] = n + 1;
                    }

                    report.Add($"eye {eye}: opening {opening} px, water {water}, above the water {above}, quay wall facing the eye {wall} ({nearWall} within z 75): " +
                               string.Join(", ", wallNames.OrderByDescending(k => k.Value).Take(4).Select(k => $"{k.Key} {k.Value}")));
                    Assert.Greater(opening, 400, $"Control: the arch's opening is in the picture from {eye}");
                    Assert.Greater(water, opening / 5, $"From {eye} the water is not seen to run on past the bridge: {report.Last()}");
                    Assert.Greater(above, opening / 10, $"Control: something stands above the water beyond the arch from {eye}");
                    Assert.Less(wall, above * 0.15f, $"From {eye} a quay wall fills the arch's opening above the water: {report.Last()}");
                    Assert.Less(nearWall, above * 0.06f, $"From {eye} a quay wall stands across the canal right behind the bridge: {report.Last()}");
                }
            }
            finally
            {
                ids.Dispose();
                Debug.Log("[DryRun] arch sight lines\n" + string.Join("\n", report));
            }
        }

        // ---------------------------------------------------------------- point 2: the stair door's threshold

        [UnityTest]
        public IEnumerator The_Stair_Door_Threshold_Is_A_Satin_Plate_With_Rubber_Inserts_Within_The_Opening()
        {
            yield return Load(false);
            Door door = Object.FindObjectsByType<Door>(FindObjectsInactive.Exclude).Single(d => d.name == "Stair Door");
            Renderer frame = door.GetComponentsInChildren<MeshRenderer>().First(r => r.name.StartsWith("SM_Door_Frame_Steel_A", System.StringComparison.Ordinal));
            MeshCollider mc = Probe(frame);
            Physics.SyncTransforms();
            var seen = new HashSet<string>();
            int plate = 0, outside = 0, stainless = 0;
            for (float z = 5.9f; z <= 7.6f; z += 0.01f)
            for (float x = 8.25f; x <= 8.55f; x += 0.01f)
            {
                if (!Physics.Raycast(new Vector3(x, 0.3f, z), Vector3.down, out RaycastHit h, 0.4f, 1 << ProbeLayer)) continue;
                if (h.point.y > 0.02f) continue;                // the stops and linings, not the floor plate
                string m = MaterialAt(mc, frame, h.triangleIndex);
                seen.Add(m);
                plate++;
                if (m.Contains("Stainless")) stainless++;
                if (z < 6.19f || z > 7.31f) outside++;
            }

            Assert.Greater(plate, 300, "Control: the threshold plate is found in the stair doorway");
            // Stainless only on the floor spring's cover plate at the hinge (0.3 x 0.07 m), not on the threshold
            Assert.Less(stainless, plate * 0.12f, $"The threshold is a bright stainless plate (it read as a white strip): {stainless} of {plate} hits, " + string.Join(", ", seen));
            Assert.IsTrue(seen.Any(m => m.Contains("Aluminium")), "No satin aluminium plate: " + string.Join(", ", seen));
            Assert.IsTrue(seen.Any(m => m.Contains("Plastic_Dark")), "No rubber anti-slip inserts: " + string.Join(", ", seen));
            Assert.AreEqual(0, outside, "The threshold runs on past the door's linings");
        }
        // ---------------------------------------------------------------- point 3: the indoor pot plants

        [UnityTest]
        public IEnumerator Indoor_Pot_Plants_Are_Green_Room_Plants_And_No_Outdoor_Shrub_Stands_Indoors()
        {
            yield return Load(true);
            var jeweller = new Bounds(new Vector3(5.75f, 1.2f, 5.2f), new Vector3(14.5f, 8.6f, 10.6f));
            string[] library = Object.FindObjectsByType<Renderer>(FindObjectsInactive.Include)
                .Where(r => r.name.StartsWith("SM_L1_Trees_", System.StringComparison.Ordinal) && jeweller.Contains(r.bounds.center)).Select(r => $"{r.name} at {r.bounds.center}").ToArray();
            Assert.IsEmpty(library, "An outdoor library tree or shrub stands inside the jeweller: " + string.Join("; ", library));
            foreach (string plant in new[] { "SM_L1_Showroom_Plant", "SM_L1_Upper_Office_Plant" })
            {
                Renderer[] rs = Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude).Where(r => Under(r.transform, plant) && r.enabled && r.gameObject.activeInHierarchy && !r.name.Contains("LOD")).ToArray();
                Assert.IsNotEmpty(rs, $"No {plant} in the scene");
                Material[] mats = rs.SelectMany(r => r.sharedMaterials).Where(m => m != null).ToArray();
                Material leaf = mats.FirstOrDefault(m => m.name.Contains("Foliage_Green"));
                Assert.IsNotNull(leaf, $"{plant} has no green leaves: {string.Join(", ", mats.Select(m => m.name).Distinct())}");
                Assert.IsTrue(leaf.name.StartsWith("M_L1_", System.StringComparison.Ordinal), $"{plant}'s leaves have no art material ({leaf.name})");
                Color c = leaf.HasProperty("_BaseColor") ? leaf.GetColor("_BaseColor") : leaf.color;
                Assert.Greater(c.g, c.r, $"{plant}'s leaves are not green ({c})");
                Assert.IsTrue(mats.Any(m => m.name.Contains("Pot") || m.name.Contains("Ceramic")), $"{plant} stands in no pot");
                Bounds b = rs[0].bounds;
                foreach (Renderer r in rs) b.Encapsulate(r.bounds);
                Assert.Less(b.size.y, 1.6f, $"{plant} is not the size of a room plant ({b.size})");
                Assert.Less(Mathf.Max(b.size.x, b.size.z), 0.9f, $"{plant} is not the size of a room plant ({b.size})");
            }
        }

        // ---------------------------------------------------------------- point 4: the office desk

        [UnityTest]
        public IEnumerator Office_Desk_Collider_And_Knee_Hole_Are_The_Desk_One_Sees()
        {
            yield return Load(false);
            Bounds art = Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude)
                .Where(r => Under(r.transform, "SM_L1_Upper_Office_Desk|"))
                .Select(r => r.bounds).Aggregate((a, b) => { a.Encapsulate(b); return a; });
            Collider top = GameObject.Find("Office Desk Top").GetComponent<Collider>();
            Assert.IsNotNull(top, "The office desk has no collider");
            string both = $"collider {top.bounds.min}..{top.bounds.max}, desk {art.min}..{art.max}";
            Assert.AreEqual(art.min.x, top.bounds.min.x, 0.04f, "The desk's collider is not the desk one sees: " + both);
            Assert.AreEqual(art.max.x, top.bounds.max.x, 0.04f, "The desk's collider is not the desk one sees: " + both);
            Assert.AreEqual(art.min.z, top.bounds.min.z, 0.04f, "The desk's collider is not the desk one sees: " + both);
            Assert.AreEqual(art.max.z, top.bounds.max.z, 0.04f, "The desk's collider is not the desk one sees: " + both);
            Assert.AreEqual(art.max.y, top.bounds.max.y, 0.04f, "The desk's collider top is not the desk's top: " + both);
            HidingSpot spot = HidingSpot.All.Single(s => s.name == "Office Desk Knee-hole");
            Bounds v = spot.volume;
            string kh = $"knee-hole {v.min}..{v.max}, desk {art.min}..{art.max}";
            Assert.GreaterOrEqual(v.min.x, art.min.x + 0.4f, "The knee-hole reaches into the pedestal at the desk's west end: " + kh);
            Assert.LessOrEqual(v.max.x, art.max.x, "The knee-hole runs out past the desk's east end: " + kh);
            Assert.GreaterOrEqual(v.min.z, art.min.z, "The knee-hole runs out past the desk's front: " + kh);
            Assert.LessOrEqual(v.max.z, art.max.z + 0.02f, "The knee-hole runs out past the desk's back: " + kh);
            Assert.Greater(v.size.x, 1.0f, "The knee-hole is narrower than the desk's: " + kh);
            Collider[] inside = Physics.OverlapBox(v.center, v.extents - Vector3.one * 0.03f, Quaternion.identity, ~0, QueryTriggerInteraction.Ignore);
            Assert.IsEmpty(inside.Where(c => c.name.StartsWith("Office Desk")).Select(c => c.name), "A desk collider fills the knee-hole");
        }

        // ---------------------------------------------------------------- point 5: the lane lamps

        [UnityTest]
        public IEnumerator Lane_Lamps_Light_The_Lane_At_Night_Unshadowed_On_The_Exterior_Layer()
        {
            yield return Load(false);
            yield return null;
            Renderer[] lamps = Object.FindObjectsByType<MeshRenderer>(FindObjectsInactive.Exclude).Where(r => r.name.StartsWith("SM_L1_Surround_LaneLamp", System.StringComparison.Ordinal)).ToArray();
            Vector3[] feet = lamps.Select(r => new Vector3(r.bounds.center.x, r.bounds.min.y + 0.2f, r.bounds.center.z)).ToArray();
            var columns = new List<Vector3>();
            foreach (Vector3 f in feet) if (!columns.Any(c => (c - f).magnitude < 1f)) columns.Add(f);
            Assert.AreEqual(2, columns.Count, "Control: the lane's two lamp columns");
            Light[] lights = Object.FindObjectsByType<Light>(FindObjectsInactive.Include);
            foreach (Vector3 foot in columns)
            {
                Vector3 lantern = foot + Vector3.up * 3.85f;
                Light l = lights.Where(x => (x.transform.position - lantern).magnitude < 0.4f).OrderBy(x => (x.transform.position - lantern).magnitude).FirstOrDefault();
                Assert.IsNotNull(l, $"The lane lamp at {foot} has no light at its lantern");
                Assert.IsTrue(l.isActiveAndEnabled, $"{l.name} is off at night");
                Assert.AreEqual(LightShadows.None, l.shadows, $"{l.name} casts shadows (the cheap way: none)");
                Assert.AreEqual(1 << 2, l.renderingLayerMask, $"{l.name} is not on the Exterior layer only");
                Assert.GreaterOrEqual(l.range, 6f, $"{l.name} reaches {l.range} m: it lights nothing of the lane");
                Assert.Greater(l.intensity, 1f, $"{l.name} is too faint to light the lane");
            }
        }

        // ---------------------------------------------------------------- point 6: the far bank's landform

        [UnityTest]
        public IEnumerator Far_Bank_Has_Form_A_Bank_Up_From_The_Towpath_Rises_Under_The_Trees_And_A_Dip_At_The_Path()
        {
            yield return Load(true);
            Renderer ground = ArtRenderer("SM_L1_Surround_WestGround");
            Assert.IsNotNull(ground, "No west bank ground");
            Probe(ground);
            Physics.SyncTransforms();
            float H(float x, float z)
            {
                Assert.IsTrue(Physics.Raycast(new Vector3(x, 30f, z), Vector3.down, out RaycastHit h, 60f, 1 << ProbeLayer), $"No west bank ground at ({x}, {z})");
                return h.point.y;
            }

            // A bank: from the towpath wall's top (-0.9) up at least 1.5 m within 5 m, along the arm opposite the quay.
            foreach (float z in new[] { 16f, 22f, 28f, 34f })
                Assert.Greater(H(-32.5f, z) - H(-27.4f, z), 1.5f, $"At z {z} the bank does not rise from the towpath wall ({H(-27.4f, z):0.00} to {H(-32.5f, z):0.00})");
            // Rises under the tree groups (westbank.py MOUNDS): the top stands over the ground round it, 1.6 radii out.
            float Ring(float x, float z, float r) => Enumerable.Range(0, 8).Average(k => H(x + r * Mathf.Cos(k * Mathf.PI / 4f), z + r * Mathf.Sin(k * Mathf.PI / 4f)));
            Assert.Greater(H(-49.5f, 21f) - Ring(-49.5f, 21f, 10.4f), 0.9f, "No rise under the trees west of the green");
            Assert.Greater(H(-41f, 25.5f) - Ring(-41f, 25.5f, 7.2f), 0.4f, "No rise under the trees on the green");
            // The path runs in a dip through the bank's ridge.
            foreach (float z in new[] { 24f, 30f })
            {
                float px = z < 27f ? -34.6f : -35.0f;
                float side = Mathf.Max(H(px + 3.5f, z), H(px - 3.5f, z));
                Assert.Greater(side - H(px, z), 0.4f, $"At z {z} the path does not run in a dip ({H(px, z):0.00} against {side:0.00} beside it)");
            }
        }
    }
}