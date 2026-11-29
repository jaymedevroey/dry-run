using System;
using System.IO;
using DryRun.Level;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DryRun.EditorTools
{
    // M6 L1 comparison instrument: renders the level from the fixed camera of the concept image so the game's picture
    // can be laid beside the image (Tools/level/compare.py).
    //
    //   Unity.exe -quit -batchmode -executeMethod DryRun.EditorTools.CompareCamera.Capture
    //             [-compareScene <asset path>] [-compareOut <folder>] [-compareShowFarBank] [-comparePhase day|night|none] [-compareSkybox]
    //
    // Camera convention, derived from Tools/level/l1cam.py and the camera block of docs/level/L1_block.json (the only
    // place the numbers live; nothing is typed again here):
    //   Handedness: Unity's own, left-handed: x east, y up, z north, metres. l1cam.py uses the same axes.
    //   Yaw: degrees about +y, 0 looks along +z (north), 90 along +x (east).
    //   Pitch: positive looks down, exactly Unity's euler x. Forward = (sin yaw cos pitch, -sin pitch, cos yaw cos pitch),
    //          right = (cos yaw, 0, -sin yaw): this is Quaternion.Euler(pitch, yaw, 0). Roll is 0.
    //   Field of view: the JSON gives a focal length in pixels, so the vertical field of view in degrees (what
    //          Camera.fieldOfView takes) is 2 atan((height / 2) / focal_px), 13.94 for the L1 camera.
    //   Principal point: at the image centre (cx = width / 2, cy = height / 2); anything else is refused, because it
    //          would need a lens shift that the layout agent did not fit.
    //   Pixels: origin top left, continuous coordinates, pixel i covers [i, i + 1], as in l1cam.project.
    public static class CompareCamera
    {
        public const string DefaultScene = "Assets/_Project/Scenes/L1.unity";
        public const string DefaultOut = "Builds/Compare";
        public const string BlockPath = "docs/level/L1_block.json";
        public const string FarBankPath = "Backdrop/FarBank";
        public const string LevelRoot = "Level";

        [Serializable]
        public class Pose
        {
            public float[] pos;
            public float yaw_deg;
            public float pitch_deg;
            public float focal_px;
            public float cx;
            public float cy;
            public int width;
            public int height;
        }

        [Serializable]
        class Root
        {
            public Pose camera;
        }

        [Serializable]
        class Report
        {
            public string scene;
            public string block;
            public string phase;
            public string far_bank;
            public string unity;
            public float[] position;
            public float[] euler;
            public float vertical_fov_deg;
            public float horizontal_fov_deg;
            public float focal_px;
            public int width;
            public int height;
            public Pose pose;
        }

        public static string RepoRoot => Directory.GetParent(Application.dataPath).FullName;

        public static Pose LoadPose(string jsonPath)
        {
            Pose pose = JsonUtility.FromJson<Root>(File.ReadAllText(jsonPath)).camera;
            if (pose == null || pose.pos == null || pose.pos.Length != 3 || pose.focal_px <= 0f || pose.width <= 0 || pose.height <= 0)
                throw new InvalidDataException("No usable camera block in " + jsonPath);
            if (Mathf.Abs(pose.cx - pose.width / 2f) > 0.5f || Mathf.Abs(pose.cy - pose.height / 2f) > 0.5f)
                throw new NotSupportedException("The principal point is not at the image centre; a lens shift is not implemented.");
            return pose;
        }

        public static Vector3 Position(Pose pose) => new Vector3(pose.pos[0], pose.pos[1], pose.pos[2]);

        public static Quaternion Rotation(Pose pose) => Quaternion.Euler(pose.pitch_deg, pose.yaw_deg, 0f);

        public static float VerticalFov(Pose pose) => 2f * Mathf.Atan(pose.height / 2f / pose.focal_px) * Mathf.Rad2Deg;

        public static float HorizontalFov(Pose pose) => 2f * Mathf.Atan(pose.width / 2f / pose.focal_px) * Mathf.Rad2Deg;

        public static void Apply(Camera camera, Pose pose)
        {
            camera.transform.SetPositionAndRotation(Position(pose), Rotation(pose));
            camera.orthographic = false;
            camera.usePhysicalProperties = false;
            camera.fieldOfView = VerticalFov(pose);
            camera.aspect = pose.width / (float)pose.height;
            camera.nearClipPlane = 1f;
            camera.farClipPlane = 1500f;
        }

        // Renders the camera into a width x height texture. The first render after a scene opens comes out washed out
        // (LevelSnapshot), so one frame is thrown away first when asked.
        public static Texture2D Render(Camera camera, int width, int height, bool warmup, RenderTextureFormat format = RenderTextureFormat.ARGB32)
        {
            var target = new RenderTexture(width, height, 24, format);
            RenderTexture previousActive = RenderTexture.active;
            RenderTexture previousTarget = camera.targetTexture;
            camera.targetTexture = target;
            if (warmup) camera.Render();
            camera.Render();
            RenderTexture.active = target;
            var image = new Texture2D(width, height, TextureFormat.RGB24, false);
            image.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            image.Apply();
            RenderTexture.active = previousActive;
            camera.targetTexture = previousTarget;
            UnityEngine.Object.DestroyImmediate(target);
            return image;
        }

        [MenuItem("Dry Run/Capture L1 Comparison Picture")]
        public static void Capture()
        {
            string scenePath = Arg("-compareScene", DefaultScene);
            string outFolder = Arg("-compareOut", DefaultOut);
            bool showFarBank = Flag("-compareShowFarBank");
            string phase = Arg("-comparePhase", "night").ToLowerInvariant();
            if (!File.Exists(Path.Combine(RepoRoot, scenePath)))
                throw new FileNotFoundException("Scene not found: " + scenePath);

            // A shader that is still compiling in the background renders as the magenta error shader.
            ShaderUtil.allowAsyncCompilation = false;
            Pose pose = LoadPose(Path.Combine(RepoRoot, BlockPath));
            Scene scene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            Directory.CreateDirectory(outFolder);

            Transform level = FindLevel(scene);
            PhaseLighting lighting = null;
            if (level != null && phase != "none")
                lighting = ApplyPhase(level, phase == "day" ? LevelPhase.Day : LevelPhase.Night);

            string farBank = SetFarBank(level, showFarBank);

            var holder = new GameObject("CompareCamera");
            Camera camera = holder.AddComponent<Camera>();
            Apply(camera, pose);
            if (Flag("-compareSkybox") && RenderSettings.skybox != null)
                camera.clearFlags = CameraClearFlags.Skybox;
            else
            {
                camera.clearFlags = CameraClearFlags.SolidColor;
                camera.backgroundColor = lighting != null ? (phase == "day" ? lighting.daySky : lighting.nightSky) : new Color(0.45f, 0.5f, 0.55f);
            }

            CameraRig.Configure(camera);
            Texture2D image = Render(camera, pose.width, pose.height, true);
            File.WriteAllBytes(Path.Combine(outFolder, "game.png"), image.EncodeToPNG());

            var report = new Report
            {
                scene = scenePath,
                block = BlockPath,
                phase = lighting != null ? phase : "none",
                far_bank = farBank,
                unity = Application.unityVersion,
                position = pose.pos,
                euler = new[] { pose.pitch_deg, pose.yaw_deg, 0f },
                vertical_fov_deg = camera.fieldOfView,
                horizontal_fov_deg = HorizontalFov(pose),
                focal_px = pose.focal_px,
                width = pose.width,
                height = pose.height,
                pose = pose
            };
            File.WriteAllText(Path.Combine(outFolder, "camera.json"), JsonUtility.ToJson(report, true));

            UnityEngine.Object.DestroyImmediate(image);
            UnityEngine.Object.DestroyImmediate(holder);
            Debug.Log($"[DryRun] Comparison picture written to {outFolder}/game.png (scene {scenePath}, phase {report.phase}, far bank {farBank})");
        }

        static Transform FindLevel(Scene scene)
        {
            foreach (GameObject root in scene.GetRootGameObjects())
                if (root.name == LevelRoot) return root.transform;
            return null;
        }

        // Contract with the level builder: every far-bank object sits under Level/Backdrop/FarBank. A missing root is a
        // warning, not an error.
        static string SetFarBank(Transform level, bool show)
        {
            Transform far = level != null ? level.Find(FarBankPath) : null;
            if (far == null)
            {
                Debug.LogWarning($"[DryRun] {LevelRoot}/{FarBankPath} not found; nothing is hidden or shown for the far bank.");
                return "missing";
            }

            far.gameObject.SetActive(show);
            return show ? "shown" : "hidden";
        }

        // What LevelSnapshot.ApplyPhase does for an edit-mode scene (that method is private): PhaseGroups switch their
        // objects, PhaseLighting's lights and probes and the mains practicals are set for the phase.
        static PhaseLighting ApplyPhase(Transform level, LevelPhase phase)
        {
            foreach (PhaseGroup group in level.GetComponentsInChildren<PhaseGroup>(true))
                group.gameObject.SetActive(group.phase == phase);

            PhaseLighting lighting = level.GetComponentInChildren<PhaseLighting>(true);
            bool day = phase == LevelPhase.Day;
            if (lighting != null)
            {
                lighting.ApplyLights(day);
                lighting.ApplyProbes(day);
            }

            foreach (Practical practical in level.GetComponentsInChildren<Practical>(true))
            {
                if (practical.kind != Practical.Kind.Mains) continue;
                bool on = day ? practical.day : practical.night;
                foreach (Light light in practical.lights) if (light != null) light.enabled = on;
                foreach (Renderer emitter in practical.emitters)
                    if (emitter != null && (on ? practical.onMaterial : practical.offMaterial) != null)
                        emitter.sharedMaterial = on ? practical.onMaterial : practical.offMaterial;
            }

            return lighting;
        }

        static string Arg(string name, string fallback)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
                if (args[i] == name) return args[i + 1];
            return fallback;
        }

        static bool Flag(string name) => Array.IndexOf(Environment.GetCommandLineArgs(), name) >= 0;
    }
}
