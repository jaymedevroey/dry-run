using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Renders floor plans and eye-level views to Builds/Snapshots so a build can be checked without opening the editor.
    public static class LevelSnapshot
    {
        const string Folder = "Builds/Snapshots";

        [MenuItem("Dry Run/Capture Snapshots")]
        public static void Capture()
        {
            EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
            Directory.CreateDirectory(Folder);
            Transform level = GameObject.Find("Level").transform;

            // The first render after opening a scene comes out washed out, so one frame is thrown away.
            Shot("warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f);
            File.Delete(Folder + "/warmup.jpg");

            Plan("plan_ground", level, new Vector3(5f, 40f, 5f), 11f, "Ceilings", "Roof");
            Plan("plan_basement", level, new Vector3(6.75f, 40f, 9.5f), 5.5f, "Ceilings", "Roof", "Ground", "Outside", "Doors");
            Plan("plan_roof", level, new Vector3(5f, 40f, 5f), 11f);

            Shot("street", new Vector3(5f, 1.65f, -6.5f), new Vector3(0f, 0f, 0f));
            Shot("showroom", new Vector3(5f, 1.65f, 0.5f), new Vector3(8f, 0f, 0f));
            Shot("corridor", new Vector3(4.4f, 1.65f, 7.3f), new Vector3(5f, 0f, 0f));
            Shot("workshop", new Vector3(5.7f, 1.65f, 7.4f), new Vector3(8f, 60f, 0f));
            Shot("strong_room", new Vector3(7.6f, 1.65f, 11.8f), new Vector3(10f, 50f, 0f));
            Shot("staff_room", new Vector3(3.1f, 1.65f, 13.6f), new Vector3(-12f, -110f, 0f));
            Shot("stairs_down", new Vector3(6f, 1.65f, 13.7f), new Vector3(35f, 180f, 0f));
            Shot("basement_storage", new Vector3(9.5f, -0.95f, 9f), new Vector3(8f, -125f, 0f));
            Shot("basement_utility", new Vector3(7.2f, -0.95f, 10f), new Vector3(0f, 25f, 0f));
            Shot("alley", new Vector3(13.5f, 1.65f, 17f), new Vector3(8f, -100f, 0f));
            Shot("alley_ladder", new Vector3(3.5f, 1.65f, 17f), new Vector3(-12f, -150f, 0f));
            Shot("roof", new Vector3(8.5f, 4.85f, 2f), new Vector3(15f, -35f, 0f));
            Debug.Log("[DryRun] Snapshots written to " + Folder);
        }

        static void Plan(string name, Transform level, Vector3 position, float size, params string[] hidden)
        {
            foreach (string group in hidden) level.Find(group).gameObject.SetActive(false);
            Shot(name, position, new Vector3(90f, 0f, 0f), size);
            foreach (string group in hidden) level.Find(group).gameObject.SetActive(true);
        }

        static void Shot(string name, Vector3 position, Vector3 euler, float orthographicSize = 0f)
        {
            const int width = 1280, height = 720;
            var holder = new GameObject("SnapshotCamera");
            var camera = holder.AddComponent<Camera>();
            camera.transform.SetPositionAndRotation(position, Quaternion.Euler(euler));
            camera.fieldOfView = 75f;
            camera.nearClipPlane = 0.05f;
            camera.farClipPlane = 200f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.62f, 0.68f, 0.74f);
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
            File.WriteAllBytes($"{Folder}/{name}.jpg", image.EncodeToJPG(85));

            RenderTexture.active = null;
            camera.targetTexture = null;
            Object.DestroyImmediate(target);
            Object.DestroyImmediate(image);
            Object.DestroyImmediate(holder);
        }
    }
}
