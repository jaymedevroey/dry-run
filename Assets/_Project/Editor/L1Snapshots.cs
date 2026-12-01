using System.Collections.Generic;
using System.IO;
using System.Linq;
using DryRun.Level;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M6-L1 grey-box pictures, to Builds/L1 (not committed): the comparison camera of the JSON at the concept image's size
    // with Level/Backdrop/FarBank hidden, eye-level views (1.65 m) from every scouting stand and both starts, a plan per
    // floor and one view per room. Everything but the night start is by day light.
    public static partial class L1Snapshots
    {
        const string Folder = "Builds/L1";
        const float Eye = 1.65f;
        static Color sky;

        [MenuItem("Dry Run/Capture L1 Snapshots")]
        public static void Capture()
        {
            EditorSceneManager.OpenScene(L1Builder.ScenePath);
            Directory.CreateDirectory(Folder);
            Transform level = GameObject.Find("Level").transform;
            L1Layout layout = level.GetComponentInChildren<L1Layout>(true);
            PhaseLighting lighting = level.GetComponentInChildren<PhaseLighting>(true);
            L1Json json = L1Json.Parse(File.ReadAllText(L1Layout.SourcePath));
            var written = new List<string>();

            Phase(lighting, true);
            Shot("warmup", new Vector3(0f, 30f, 0f), new Vector3(90f, 0f, 0f), 75f, 640, 360);
            File.Delete($"{Folder}/warmup.png");

            // The comparison camera (LEVEL_L1 2.3): position, yaw and pitch as fitted; vertical field of view from the focal length.
            L1Json cam = json["camera"];
            float vfov = 2f * Mathf.Atan(cam["height"].F * 0.5f / cam["focal_px"].F) * Mathf.Rad2Deg;
            GameObject farBank = level.Find("Backdrop/FarBank").gameObject;
            farBank.SetActive(false);
            written.Add(Shot("compare_farbank_hidden", cam["pos"].V3, new Vector3(cam["pitch_deg"].F, cam["yaw_deg"].F, 0f), vfov, cam["width"].I, cam["height"].I));
            farBank.SetActive(true);
            written.Add(Shot("compare_farbank_shown", cam["pos"].V3, new Vector3(cam["pitch_deg"].F, cam["yaw_deg"].F, 0f), vfov, cam["width"].I, cam["height"].I));

            // The jeweller's corner block: what every stand looks at.
            Vector2 target = Vector2.zero;
            List<Vector2> fp = null;
            foreach (L1Json b in json["buildings"].Items)
                if (b["id"].S == json["jeweller"]["parts"][0].S) fp = b["footprint"].Polygon;
            if (fp != null) target = new Vector2(fp.Average(p => p.x), fp.Average(p => p.y));

            // Each stand looks at the first thing the JSON says it sees, where that is a door; otherwise at the corner block.
            var doors = new Dictionary<string, Vector2>();
            foreach (L1Json f in json["jeweller"]["floors"].Items)
                foreach (L1Json d in f["doors"].Items) doors[d["name"].S] = (d["a"].XZ + d["b"].XZ) * 0.5f;
            foreach (L1Json p in json["scouting"].Items)
            {
                Vector3 eye = p["pos"].V3 + Vector3.up * Eye;
                string first = p["sees"][0].S;
                Vector2 look = target;
                foreach (var door in doors) if (first.StartsWith(door.Key)) look = door.Value;
                written.Add(Shot("stand_" + Slug(p["name"].S), eye, new Vector3(4f, Yaw(eye, look), 0f)));
            }

            written.Add(Shot("start_day", layout.dayStart.position + Vector3.up * Eye, new Vector3(4f, layout.dayStart.yaw, 0f)));
            Phase(lighting, false);
            written.Add(Shot("start_night", layout.nightStart.position + Vector3.up * Eye, new Vector3(4f, layout.nightStart.yaw, 0f)));
            written.Add(Shot("start_night_towards_shop", layout.nightStart.position + Vector3.up * Eye, new Vector3(4f, Yaw(layout.nightStart.position, target), 0f)));
            Phase(lighting, true);

            // Plans: everything above a cut 1.5 m over the floor hidden, looking down.
            Rect block = Bounds(layout.Polygon);
            foreach (L1Json f in json["jeweller"]["floors"].Items)
            {
                if (f["rooms"].Count == 0) continue;
                float y = f["y"].F;
                written.Add(Plan("plan_" + f["id"].S, level, new Vector3(5.5f, y + 30f, 5f), 8.5f, y + 1.5f));
            }

            written.Add(Plan("plan_site", level, new Vector3(block.center.x, 60f, block.center.y), block.height * 0.55f, 99f));

            // One view per room: from its anchor towards the far side of its plan.
            var rooms = new Dictionary<string, List<RoomVolume>>();
            foreach (RoomVolume v in level.GetComponentsInChildren<RoomVolume>(true))
            {
                if (!rooms.TryGetValue(v.roomName, out var list)) rooms[v.roomName] = list = new List<RoomVolume>();
                list.Add(v);
            }

            foreach (var pair in rooms)
            {
                RoomVolume first = pair.Value[0];
                Vector3 eye = first.anchor + Vector3.up * Eye;
                Vector3 far = eye;
                foreach (RoomVolume v in pair.Value)
                    foreach (Vector3 corner in Corners(v.bounds, first.anchor.y))
                        if ((corner - eye).sqrMagnitude > (far - eye).sqrMagnitude) far = corner;
                bool outside = System.Array.IndexOf(layout.outsideAreas, pair.Key) >= 0;
                written.Add(Shot("room_" + Slug(pair.Key), eye, new Vector3(outside ? 4f : 10f, Yaw(eye, new Vector2(far.x, far.z)), 0f), outside ? 75f : 90f));
            }

            Phase(lighting, false);
            File.WriteAllLines($"{Folder}/snapshots.txt", written);
            Debug.Log($"[DryRun] L1 snapshots: {written.Count} pictures in {Folder}");
        }

        // ---------------------------------------------------------------- the 30-11 plan walk
        // Eye-height views of the enlarged jeweller (LEVEL_L1 20.5) by day, 1600 x 900 JPEG, to Builds/L1/planwalk: the
        // showroom from its three doors and its aisle, the former lock-up, the staff route to the strong room and the first
        // floor. The leaves of the doors on the staff route are hidden, as if they stood open.
        public const string PlanWalkFolder = "Builds/L1/planwalk";

        [MenuItem("Dry Run/Capture L1 Plan Walk")]
        public static void CapturePlanWalk()
        {
            EditorSceneManager.OpenScene(L1Builder.ScenePath);
            Directory.CreateDirectory(PlanWalkFolder);
            Transform level = GameObject.Find("Level").transform;
            PhaseLighting lighting = level.GetComponentInChildren<PhaseLighting>(true);
            Phase(lighting, true);
            var open = new[] { "Staff Door", "Stair Door", "Strong Room Door", "Upper Stair Door", "Office Door", "Workshop Door", "Basement Stair Door" };
            var hidden = new List<Renderer>();
            foreach (string d in open)
            {
                Transform door = level.Find("Doors/" + d);
                if (door == null) continue;
                foreach (Renderer r in door.GetComponentsInChildren<Renderer>()) if (r.enabled) { r.enabled = false; hidden.Add(r); }
            }

            const float g = Eye, f = 3.2f + Eye, b = -2.6f + Eye;
            var views = new (string name, Vector3 eye, Vector3 at)[]
            {
                ("showroom_from_front_door", new Vector3(0.3f, g, 1.2f), new Vector3(7.5f, 1.2f, 4.8f)),
                ("showroom_from_side_door", new Vector3(7.2f, g, 0.7f), new Vector3(-0.5f, 1.2f, 4.6f)),
                ("showroom_from_staff_door", new Vector3(7.6f, g, 5.5f), new Vector3(0.0f, 1.0f, 1.0f)),
                ("showroom_east_aisle", new Vector3(5.4f, g, 0.6f), new Vector3(5.4f, 1.0f, 6.0f)),
                ("former_lockup_b04", new Vector3(3.2f, g, 3.9f), new Vector3(-1.3f, 1.2f, 4.2f)),
                ("former_lockup_from_canal_door", new Vector3(-0.8f, g, 2.8f), new Vector3(6.0f, 1.2f, 4.6f)),
                ("staff_route_back_hall", new Vector3(7.15f, g, 4.6f), new Vector3(5.0f, 1.0f, 9.3f)),
                ("staff_route_to_stair_door", new Vector3(4.0f, g, 7.6f), new Vector3(8.4f, 1.2f, 6.75f)),
                ("staff_route_strong_room", new Vector3(9.3f, g, 6.6f), new Vector3(12.6f, 0.8f, 8.6f)),
                ("first_upper_hall", new Vector3(8.0f, f, 8.9f), new Vector3(3.3f, 3.2f + 1.0f, 4.0f)),
                ("first_office", new Vector3(2.7f, f, 5.6f), new Vector3(-0.6f, 3.2f + 1.2f, 1.0f)),
                ("first_office_former_lockup", new Vector3(2.6f, f, 1.0f), new Vector3(-1.2f, 3.2f + 1.2f, 5.4f)),
                ("first_workshop", new Vector3(4.5f, f, 3.4f), new Vector3(4.2f, 3.2f + 1.0f, 0.0f)),
                ("basement_cellar", new Vector3(8.0f, b, 9.0f), new Vector3(4.0f, -2.6f + 0.8f, 4.0f)),
            };

            Shot("warmup", views[0].eye, LookAt(views[0].eye, views[0].at), 70f, 640, 360);
            File.Delete($"{Folder}/warmup.png");
            var written = new List<string>();
            foreach (var v in views)
            {
                string png = Shot("plan_" + v.name, v.eye, LookAt(v.eye, v.at), 70f, 1600, 900);
                var image = new Texture2D(2, 2);
                image.LoadImage(File.ReadAllBytes(png));
                string jpg = $"{PlanWalkFolder}/plan_{v.name}.jpg";
                File.WriteAllBytes(jpg, image.EncodeToJPG(90));
                Object.DestroyImmediate(image);
                File.Delete(png);
                written.Add(jpg);
            }

            foreach (Renderer r in hidden) r.enabled = true;
            Phase(lighting, false);
            File.WriteAllLines($"{PlanWalkFolder}/views.txt", written);
            Debug.Log($"[DryRun] L1 plan walk: {written.Count} pictures in {PlanWalkFolder}");
        }

        // ---------------------------------------------------------------- the art views (L1ArtImport)
        // The review set of Batch40_L1_Assembly (assemble.py VIEWS), by day and by night, 1920 x 1080, to Builds/L1/art:
        // the concept camera (far bank hidden but the terrace that shows in the concept), the front door from across Quay
        // Road, along the canal to the viaduct, across the water from the shop window, over the block from 5 m above the
        // jeweller's corner.
        public const string ArtFolder = "Builds/L1/art";
        const float PlayerFovV = 60f, HighFovV = 62f;

        [MenuItem("Dry Run/L1 Art/Capture Views")]
        public static void CaptureArt()
        {
            EditorSceneManager.OpenScene(L1Builder.ScenePath);
            ShaderUtil.allowAsyncCompilation = false;     // a shader still compiling draws as a placeholder
            Directory.CreateDirectory(ArtFolder);
            Transform level = GameObject.Find("Level").transform;
            L1ArtLighting art = Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            if (art == null) throw new System.InvalidOperationException("No L1_Art: run Dry Run > L1 Art > Import and Place");
            L1Json json = L1Json.Parse(File.ReadAllText(L1Layout.SourcePath));
            L1Json cam = json["camera"];
            float conceptFov = 2f * Mathf.Atan(cam["height"].F * 0.5f / cam["focal_px"].F) * Mathf.Rad2Deg;
            GameObject farBank = level.Find("Backdrop/FarBank").gameObject;
            var written = new List<string>();
            var views = new (string name, Vector3 pos, Vector3 euler, float fov)[]
            {
                ("concept", cam["pos"].V3, new Vector3(cam["pitch_deg"].F, cam["yaw_deg"].F, 0f), conceptFov),
                ("ground_front", new Vector3(-8.9f, Eye, -14.5f), LookAt(new Vector3(-8.9f, Eye, -14.5f), new Vector3(-0.45f, 1.9f, 0.75f)), PlayerFovV),
                ("ground_quay", new Vector3(-10.2f, Eye, -15.0f), new Vector3(-2f, 97f, 0f), PlayerFovV),
                ("ground_far", new Vector3(2.9f, Eye, -1.2f), new Vector3(-3f, 180f, 0f), PlayerFovV),
                ("high_corner", new Vector3(-1.5f, 6.4f + 5f, -1.5f), new Vector3(9f, 32f, 0f), HighFovV),
                // the shop window, eye height 2 m in front of it (the level's focal point)
                ("shopwindow", new Vector3(2.9f, Eye, -2.0f), LookAt(new Vector3(2.9f, Eye, -2.0f), new Vector3(2.9f, 1.45f, 0f)), PlayerFovV),
                // texel scale checks: a brick wall with a door at 3 m (a course is 75 mm, a door about 2 m)
                ("check_cottage", new Vector3(15.7f, Eye, -3.6f), LookAt(new Vector3(15.7f, Eye, -3.6f), new Vector3(15.7f, 1.4f, -0.6f)), PlayerFovV),
                ("check_terrace", new Vector3(-2.6f, Eye, 21f), LookAt(new Vector3(-2.6f, Eye, 21f), new Vector3(1f, 1.4f, 21f)), PlayerFovV),
            };

            foreach (bool day in new[] { true, false })
            {
                L1ArtImport.SetState(art, day);
                sky = art.Background;
                skybox = art.Sky != null;
                Shot("warmup", views[0].pos, views[0].euler, views[0].fov, 640, 360);
                File.Delete($"{Folder}/warmup.png");
                foreach (var v in views)
                {
                    bool concept = v.name == "concept";
                    farBank.SetActive(!concept);
                    art.ShowFarBank(!concept);
                    string file = Shot(v.name, v.pos, v.euler, v.fov, 1920, 1080, 0f, 2000f);
                    string to = $"{ArtFolder}/unity_{v.name}_{(day ? "day" : "night")}.png";
                    File.Copy(file, to, true);
                    File.Delete(file);
                    written.Add(to);
                }

                farBank.SetActive(true);
                art.ShowFarBank(true);
                if (!day) art.Apply(false);      // the night-only objects back as the scene keeps them
            }

            skybox = false;
            L1ArtImport.SetState(art, false);
            art.mode = L1ArtLighting.Mode.FollowPhase;
            File.WriteAllLines($"{ArtFolder}/views.txt", written);
            Debug.Log($"[DryRun] L1 art views: {written.Count} pictures in {ArtFolder}");
        }

        static bool skybox;

        // M6-L1 interior: the jeweller's inside by day and by night from a standing eye, and the street at night into both
        // display windows, as JPG (1600 x 900) in Builds/l1-ref/show; and the triangles in view from the day start (the
        // bus shelter), counted with each LODGroup at the level the player camera would show.
        // DRYRUN_SHOW_FOLDER: another folder (the main checkout's show folder); DRYRUN_SHOW_PREFIX: the file prefix (int).
        static string ShowFolder => System.Environment.GetEnvironmentVariable("DRYRUN_SHOW_FOLDER") ?? "Builds/l1-ref/show";
        static string ShowPrefix => System.Environment.GetEnvironmentVariable("DRYRUN_SHOW_PREFIX") ?? "int";

        [MenuItem("Dry Run/L1 Art/Capture Interior")]
        public static void CaptureInterior()
        {
            EditorSceneManager.OpenScene(L1Builder.ScenePath);
            ShaderUtil.allowAsyncCompilation = false;
            Directory.CreateDirectory(ShowFolder);
            L1ArtLighting art = Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            if (art == null) throw new System.InvalidOperationException("No L1_Art: run Dry Run > L1 Art > Import and Place");
            // The rooms as they are, without the day people and the night guard standing in the view (edit mode does not
            // run their phase groups, so both would show).
            var people = new[] { "Level/Day", "Level/Security/Guard", "Player" }.Select(GameObject.Find).Where(g => g != null).ToList();
            foreach (GameObject g in people) g.SetActive(false);
            const float e0 = Eye, e1 = 3.2f + Eye, eb = -2.6f + Eye;
            (string name, Vector3 from, Vector3 to, bool dayToo)[] views =
            {
                ("showroom_frontdoor", new Vector3(0.3f, e0, 1.7f), new Vector3(6f, 1.1f, 4f), true),
                ("showroom_canaldoor", new Vector3(-0.6f, e0, 3.0f), new Vector3(7f, 1.1f, 2.5f), true),
                ("showroom_staffdoor", new Vector3(7.1f, e0, 5.3f), new Vector3(1.5f, 1.1f, 1.2f), true),
                ("backhall", new Vector3(4.0f, e0, 6.6f), new Vector3(8.3f, 1.0f, 8.6f), true),
                ("strongroom", new Vector3(11.2f, e0, 6.4f), new Vector3(12.1f, 0.7f, 9.2f), true),
                ("stairs", new Vector3(9.6f, e0, 6.5f), new Vector3(9.6f, 2.4f, 10.2f), true),
                ("office", new Vector3(2.7f, e1, 5.4f), new Vector3(0.6f, 3.9f, 1.0f), true),
                ("workshop", new Vector3(4.6f, e1, 3.3f), new Vector3(4.2f, 4.0f, 0.4f), true),
                ("staffroom", new Vector3(11.0f, e1, 6.4f), new Vector3(12.6f, 4.2f, 9.1f), true),
                ("cellar", new Vector3(7.9f, eb, 4.0f), new Vector3(4.2f, -1.9f, 9.1f), true),
                ("street_shopwindow", new Vector3(2.9f, e0, -3.2f), new Vector3(2.9f, 1.3f, 1.0f), false),
                ("street_canalwindow", new Vector3(-4.2f, e0, 4.5f), new Vector3(0.5f, 1.2f, 4.5f), false),
                ("upperhall", new Vector3(8.0f, e1, 8.8f), new Vector3(3.6f, 3.6f, 4.4f), true),
                // the cameras on their gameplay brackets (build_block.py cameras), and the strong room's safe detector
                ("camera_showroom", new Vector3(4.6f, e0, 3.6f), new Vector3(3.0f, 2.6f, 5.75f), true),
                ("camera_backhall", new Vector3(6.4f, e0, 7.2f), new Vector3(3.85f, 2.6f, 9.15f), true),
                ("camera_strongroom", new Vector3(12.3f, e0, 8.9f), new Vector3(11.05f, 2.4f, 6.25f), true),
                ("strongroom_safe", new Vector3(11.3f, 1.5f, 7.4f), new Vector3(11.38f, 0.56f, 9.05f), true),
                // close views by day only, to check the texture sets' scale and direction against known sizes
                ("detail_boards", new Vector3(6.0f, 4.2f, 7.4f), new Vector3(6.0f, 3.2f, 6.7f), true),
                ("detail_terrazzo", new Vector3(3.6f, 0.55f, 2.3f), new Vector3(3.6f, 0f, 2.75f), true),
                ("detail_dado", new Vector3(2.0f, 0.8f, 5.2f), new Vector3(2.0f, 0.6f, 6.0f), true),
                ("detail_case", new Vector3(2.6f, 1.0f, 1.6f), new Vector3(4.0f, 0.5f, 2.6f), true),
                ("detail_wallcase", new Vector3(0.2f, 1.3f, 3.0f), new Vector3(-1.2f, 0.9f, 3.0f), true),
                ("detail_officechair", new Vector3(2.4f, 4.3f, 3.8f), new Vector3(1.4f, 3.6f, 2.4f), true),
                // straight down from a known height (60 degrees vertical, 1600 x 900: 780 px per metre at 1 m)
                ("detail_top_terrazzo", new Vector3(3.6f, 1.0f, 2.6f), new Vector3(3.6f, 0f, 2.65f), true),
                ("detail_top_boards", new Vector3(6.0f, 4.2f, 7.0f), new Vector3(6.0f, 3.2f, 7.05f), true),
                ("detail_top_office", new Vector3(0.9f, 5.9f, 3.0f), new Vector3(0.9f, 3.2f, 3.1f), true),
                ("detail_top_veneer", new Vector3(2.75f, 0.45f, 1.85f), new Vector3(3.6f, 0.45f, 2.4f), true),
                ("detail_canalshopfront", new Vector3(-3.2f, e0, 4.5f), new Vector3(-0.2f, 0.8f, 4.5f), true),
            };

            var written = new List<string>();
            foreach (bool day in new[] { true, false })
            {
                L1ArtImport.SetState(art, day);
                sky = art.Background;
                skybox = art.Sky != null;
                Shot("warmup", views[0].from, LookAt(views[0].from, views[0].to), PlayerFovV, 640, 360);
                File.Delete($"{Folder}/warmup.png");
                foreach (var v in views)
                {
                    if (day && !v.dayToo) continue;
                    if (!day && v.name.StartsWith("detail_", System.StringComparison.Ordinal)) continue;
                    string png = Shot("int_" + v.name, v.from, LookAt(v.from, v.to), PlayerFovV, 1600, 900, 0f, 600f);
                    var image = new Texture2D(2, 2);
                    image.LoadImage(File.ReadAllBytes(png));
                    string to = $"{ShowFolder}/{ShowPrefix}_{v.name}_{(day ? "day" : "night")}.jpg";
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
            written.Add(TrianglesInView(new Vector3(-9.7f, Eye, -4.0f), new Vector3(0f, 55f, 0f), 75f));
            File.WriteAllLines($"{ShowFolder}/views.txt", written);
            Debug.Log($"[DryRun] L1 interior views: {written.Count - 1} pictures in {ShowFolder}");
        }

        // Triangles a 16:9 camera at the stand would draw (frustum test on bounds, no occlusion): each LODGroup at the
        // level its screen height selects, everything else whole. The vehicles and the total, written to triangles.txt.
        static string TrianglesInView(Vector3 at, Vector3 euler, float fov)
        {
            var holder = new GameObject("TriangleCamera");
            var cam = holder.AddComponent<Camera>();
            cam.transform.SetPositionAndRotation(at, Quaternion.Euler(euler));
            cam.fieldOfView = fov;
            cam.aspect = 16f / 9f;
            cam.farClipPlane = 600f;
            Plane[] planes = GeometryUtility.CalculateFrustumPlanes(cam);
            var inLod = new HashSet<Renderer>();
            long total = 0, vehicles = 0;
            var perVehicle = new List<string>();
            foreach (LODGroup g in Object.FindObjectsByType<LODGroup>(FindObjectsInactive.Exclude))
            {
                LOD[] lods = g.GetLODs();
                foreach (LOD l in lods) foreach (Renderer r in l.renderers) if (r != null) inLod.Add(r);
                Vector3 centre = g.transform.TransformPoint(g.localReferencePoint);
                float distance = Vector3.Distance(at, centre);
                float height = g.size * Mathf.Abs(g.transform.lossyScale.y) / (2f * distance * Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad)) * QualitySettings.lodBias;
                int level = -1;
                for (int i = 0; i < lods.Length; i++) if (height >= lods[i].screenRelativeTransitionHeight) { level = i; break; }
                if (level < 0) continue;
                long tris = 0;
                foreach (Renderer r in lods[level].renderers)
                    if (r != null && r.enabled && GeometryUtility.TestPlanesAABB(planes, r.bounds)) tris += Triangles(r);
                total += tris;
                if (g.name.Contains("Vehicles_")) { vehicles += tris; perVehicle.Add($"{g.name.Split('|')[0]} {distance:0.0} m LOD{level + (g.name.Contains("Vehicles_") ? 1 : 0)} {tris}"); }
            }

            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
                if (r.enabled && !inLod.Contains(r) && GeometryUtility.TestPlanesAABB(planes, r.bounds)) total += Triangles(r);
            Object.DestroyImmediate(holder);
            string file = $"{ShowFolder}/triangles.txt";
            File.WriteAllLines(file, new[] { $"stand {at} yaw {euler.y} fov {fov} (bus shelter, the day start); lod bias {QualitySettings.lodBias}",
                $"triangles in view: {total}", $"vehicles: {vehicles}" }.Concat(perVehicle));
            Debug.Log($"[DryRun] L1 triangles in view from the bus shelter: {total}, vehicles {vehicles}");
            return file;
        }

        static long Triangles(Renderer r)
        {
            Mesh m = r.GetComponent<MeshFilter>() != null ? r.GetComponent<MeshFilter>().sharedMesh : (r as SkinnedMeshRenderer)?.sharedMesh;
            if (m == null) return 0;
            long n = 0;
            for (int i = 0; i < m.subMeshCount; i++) n += m.GetIndexCount(i) / 3;
            return n;
        }

        // ---------------------------------------------------------------- vehicles at each LOD (walk-assets, 01-12)
        // Every Batch24 vehicle by day with its LODGroup forced to LOD0, LOD1 and LOD2 in turn, from the review views of
        // Batch24 build.py (front34 and rear34: 2.5 m off the corner along (1, 1.15), eye 1.65, the 50 degree lens), to
        // ShowFolder as <prefix>_veh_<model>_<view>_lod<n>.jpg (1280 x 720), for the side-by-side with the Blender render.
        [MenuItem("Dry Run/L1 Art/Capture Vehicles")]
        public static void CaptureVehicles()
        {
            EditorSceneManager.OpenScene(L1Builder.ScenePath);
            ShaderUtil.allowAsyncCompilation = false;
            Directory.CreateDirectory(ShowFolder);
            L1ArtLighting art = Object.FindAnyObjectByType<L1ArtLighting>(FindObjectsInactive.Include);
            if (art == null) throw new System.InvalidOperationException("No L1_Art: run Dry Run > L1 Art > Import and Place");
            L1ArtImport.SetState(art, true);
            sky = art.Background;
            skybox = art.Sky != null;
            var written = new List<string>();
            var groups = Object.FindObjectsByType<LODGroup>(FindObjectsInactive.Exclude).Where(g => g.name.StartsWith("SM_L1_Vehicles_", System.StringComparison.Ordinal)).OrderBy(g => g.name).ToList();
            foreach (LODGroup g in groups)
            {
                string model = g.name.Split('|')[0].Substring("SM_L1_Vehicles_".Length);
                Transform t = g.transform;
                var b = new Bounds(Vector3.zero, Vector3.zero);
                bool any = false;
                foreach (Renderer r in g.GetLODs()[0].renderers)
                {
                    if (r == null) continue;
                    Mesh m = r.GetComponent<MeshFilter>()?.sharedMesh;
                    if (m == null) continue;
                    foreach (Vector3 c in Corners(m.bounds))
                    {
                        Vector3 p = t.InverseTransformPoint(r.transform.TransformPoint(c));
                        if (!any) { b = new Bounds(p, Vector3.zero); any = true; } else b.Encapsulate(p);
                    }
                }

                float w = b.size.x, l = b.size.z;
                Vector3 d = new Vector3(1f, 0f, 1.15f).normalized;
                var views = new (string name, Vector3 eye, Vector3 at)[]
                {
                    ("front34", new Vector3(w / 2, 0f, l / 2) + d * 2.5f + Vector3.up * 1.65f, new Vector3(0f, 0.62f, l * 0.08f)),
                    ("rear34", new Vector3(-w / 2, 0f, -l / 2) - d * 2.5f + Vector3.up * 1.65f, new Vector3(0f, 0.66f, -l * 0.08f)),
                };
                // The level's LODGroup holds only LOD1 and LOD2 (L1ArtInterior.Lods: LOD0 is never drawn in the game); the
                // renderers of each level are switched here by hand, the group off, and put back as they were.
                LOD[] lods = g.GetLODs();
                var inLods = new HashSet<Renderer>(lods.SelectMany(x => x.renderers).Where(r => r != null));
                Renderer[] all = g.GetComponentsInChildren<Renderer>(true);
                var level = new[] { all.Where(r => !inLods.Contains(r)).ToArray(), lods[lods.Length - 2].renderers, lods[lods.Length - 1].renderers };
                var was = all.ToDictionary(r => r, r => r.enabled);
                g.enabled = false;
                foreach (var v in views)
                    for (int lod = 0; lod < 3; lod++)
                    {
                        foreach (Renderer r in all) r.enabled = System.Array.IndexOf(level[lod], r) >= 0;
                        Vector3 eye = t.TransformPoint(v.eye + Vector3.up * b.min.y), at = t.TransformPoint(v.at + Vector3.up * b.min.y);
                        string png = Shot("veh", eye, LookAt(eye, at), 50f, 1280, 720, 0f, 600f);
                        var image = new Texture2D(2, 2);
                        image.LoadImage(File.ReadAllBytes(png));
                        string to = $"{ShowFolder}/{ShowPrefix}_veh_{model}_{v.name}_lod{lod}.jpg";
                        File.WriteAllBytes(to, image.EncodeToJPG(90));
                        Object.DestroyImmediate(image);
                        File.Delete(png);
                        written.Add(to);
                    }

                foreach (Renderer r in all) r.enabled = was[r];
                g.enabled = true;
            }

            skybox = false;
            L1ArtImport.SetState(art, false);
            art.mode = L1ArtLighting.Mode.FollowPhase;
            File.WriteAllLines($"{ShowFolder}/vehicles.txt", written);
            Debug.Log($"[DryRun] L1 vehicle views: {written.Count} pictures in {ShowFolder}");
        }

        static IEnumerable<Vector3> Corners(Bounds b)
        {
            for (int i = 0; i < 8; i++)
                yield return new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z);
        }
        static Vector3 LookAt(Vector3 from, Vector3 to) => Quaternion.LookRotation(to - from, Vector3.up).eulerAngles;

        static IEnumerable<Vector3> Corners(Bounds b, float y)
        {
            yield return new Vector3(b.min.x + 0.3f, y + Eye, b.min.z + 0.3f);
            yield return new Vector3(b.max.x - 0.3f, y + Eye, b.min.z + 0.3f);
            yield return new Vector3(b.min.x + 0.3f, y + Eye, b.max.z - 0.3f);
            yield return new Vector3(b.max.x - 0.3f, y + Eye, b.max.z - 0.3f);
        }

        static float Yaw(Vector3 from, Vector2 to) => Mathf.Atan2(to.x - from.x, to.y - from.z) * Mathf.Rad2Deg;

        static string Slug(string name)
        {
            var s = new System.Text.StringBuilder();
            foreach (char c in name.ToLowerInvariant()) s.Append(char.IsLetterOrDigit(c) ? c : '_');
            return s.ToString().Trim('_').Replace("__", "_");
        }

        static Rect Bounds(List<Vector2> poly) =>
            Rect.MinMaxRect(poly.Min(p => p.x), poly.Min(p => p.y), poly.Max(p => p.x), poly.Max(p => p.y));

        static void Phase(PhaseLighting lighting, bool day)
        {
            lighting.ApplyLights(day);
            sky = day ? lighting.daySky : lighting.nightSky;
            RenderSettings.fogColor = sky;
        }

        static string Plan(string name, Transform level, Vector3 position, float size, float cut)
        {
            var hidden = new List<Renderer>();
            foreach (Renderer r in level.GetComponentsInChildren<Renderer>())
                if (r.enabled && r.bounds.min.y > cut) { r.enabled = false; hidden.Add(r); }
            bool fog = RenderSettings.fog;
            RenderSettings.fog = false;
            string file = Shot(name, position, new Vector3(90f, 0f, 0f), 75f, 1600, 1600, size);
            RenderSettings.fog = fog;
            foreach (Renderer r in hidden) r.enabled = true;
            return file;
        }

        static string Shot(string name, Vector3 position, Vector3 euler, float fov = 75f, int width = 1280, int height = 720, float orthographicSize = 0f, float far = 600f)
        {
            var holder = new GameObject("SnapshotCamera");
            var camera = holder.AddComponent<Camera>();
            camera.transform.SetPositionAndRotation(position, Quaternion.Euler(euler));
            camera.fieldOfView = fov;
            camera.nearClipPlane = 0.05f;
            camera.farClipPlane = far;
            camera.clearFlags = skybox ? CameraClearFlags.Skybox : CameraClearFlags.SolidColor;
            camera.backgroundColor = sky;
            CameraRig.Configure(camera);
            // TAA builds its picture over frames; an edit-mode Render is one frame with no history (the TAA history only
            // advances with Time.frameCount, which stands still here), so a single TAA frame shows raw jitter aliasing the
            // player never sees. These stills use SMAA, which needs no history; the play-mode harness
            // (L1PlayCaptureTests) is the one that shows the game's own TAA after 40 frames.
            CameraRig.SetAntialiasing(camera, "smaa");
            if (orthographicSize > 0f)
            {
                camera.orthographic = true;
                camera.orthographicSize = orthographicSize;
            }

            var target = new RenderTexture(width, height, 24);
            camera.targetTexture = target;
            camera.Render();
            RenderTexture.active = target;
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply();
            string file = $"{Folder}/{name}.png";
            File.WriteAllBytes(file, image.EncodeToPNG());

            RenderTexture.active = null;
            camera.targetTexture = null;
            Object.DestroyImmediate(target);
            Object.DestroyImmediate(image);
            Object.DestroyImmediate(holder);
            return file;
        }
    }
}
