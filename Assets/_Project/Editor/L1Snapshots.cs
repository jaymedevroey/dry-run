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

        static string Shot(string name, Vector3 position, Vector3 euler, float fov = 75f, int width = 1280, int height = 720, float orthographicSize = 0f)
        {
            var holder = new GameObject("SnapshotCamera");
            var camera = holder.AddComponent<Camera>();
            camera.transform.SetPositionAndRotation(position, Quaternion.Euler(euler));
            camera.fieldOfView = fov;
            camera.nearClipPlane = 0.05f;
            camera.farClipPlane = 600f;
            camera.clearFlags = CameraClearFlags.SolidColor;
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
