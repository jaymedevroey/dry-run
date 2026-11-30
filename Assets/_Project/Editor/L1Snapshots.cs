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
    public static class L1Snapshots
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
