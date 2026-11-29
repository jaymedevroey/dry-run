using System;
using System.IO;
using DryRun.EditorTools;
using NUnit.Framework;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.Tests
{
    // Self-check of the comparison camera's maths, no level needed: cubes at known world points are rendered through
    // CompareCamera's conversion and must land where Tools/level/l1cam.py puts the same points
    // (Tools/level/compare_fixture.json, made by Tools/level/make_compare_fixture.py).
    public class CompareCameraTests
    {
        const float TolerancePx = 2f;

        [Serializable]
        class FixturePoint
        {
            public string name;
            public float[] world;
            public float[] px;
        }

        [Serializable]
        class Fixture
        {
            public CompareCamera.Pose camera;
            public FixturePoint[] points;
        }

        static Fixture LoadFixture() =>
            JsonUtility.FromJson<Fixture>(File.ReadAllText(Path.Combine(CompareCamera.RepoRoot, "Tools/level/compare_fixture.json")));

        [Test]
        public void BlockCameraLoadsAsTheFittedOne()
        {
            CompareCamera.Pose pose = CompareCamera.LoadPose(Path.Combine(CompareCamera.RepoRoot, CompareCamera.BlockPath));
            Assert.AreEqual(2688, pose.width);
            Assert.AreEqual(1520, pose.height);
            Assert.AreEqual(13.94f, CompareCamera.VerticalFov(pose), 0.02f);
            Assert.AreEqual(24.39f, CompareCamera.HorizontalFov(pose), 0.02f);
            Assert.AreEqual(0f, CompareCamera.Rotation(pose).eulerAngles.z, 1e-3f);
        }

        [Test]
        public void ForwardVectorMatchesTheMathsOfL1Cam()
        {
            var pose = new CompareCamera.Pose { pos = new float[3], yaw_deg = 90f, pitch_deg = 0f, focal_px = 1000f, cx = 500f, cy = 500f, width = 1000, height = 1000 };
            Vector3 east = CompareCamera.Rotation(pose) * Vector3.forward;
            Assert.AreEqual(1f, east.x, 1e-5f);
            pose.yaw_deg = 0f;
            pose.pitch_deg = 30f;
            Vector3 down = CompareCamera.Rotation(pose) * Vector3.forward;
            Assert.AreEqual(Mathf.Cos(30f * Mathf.Deg2Rad), down.z, 1e-5f);
            Assert.AreEqual(-Mathf.Sin(30f * Mathf.Deg2Rad), down.y, 1e-5f);
        }

        [Test]
        public void ProjectionMatchesPythonWithinTwoPixels()
        {
            Fixture fixture = LoadFixture();
            CompareCamera.Pose pose = fixture.camera;
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var holder = new GameObject("CompareTestCamera");
            Camera camera = holder.AddComponent<Camera>();
            CompareCamera.Apply(camera, pose);
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Color.black;
            camera.allowHDR = false;
            camera.allowMSAA = false;

            Shader shader = Shader.Find("Universal Render Pipeline/Unlit");
            Assert.IsNotNull(shader, "URP Unlit shader not found");
            var material = new Material(shader);
            material.SetColor("_BaseColor", Color.white);
            material.color = Color.white;

            var cubes = new GameObject[fixture.points.Length];
            for (int i = 0; i < cubes.Length; i++)
            {
                cubes[i] = GameObject.CreatePrimitive(PrimitiveType.Cube);
                cubes[i].transform.position = new Vector3(fixture.points[i].world[0], fixture.points[i].world[1], fixture.points[i].world[2]);
                cubes[i].transform.localScale = Vector3.one * 0.5f;
                cubes[i].GetComponent<Renderer>().sharedMaterial = material;
            }

            Texture2D image = CompareCamera.Render(camera, pose.width, pose.height, true);
            Color32[] pixels = image.GetPixels32();
            var report = new System.Text.StringBuilder();
            float worst = 0f;
            for (int i = 0; i < cubes.Length; i++)
            {
                FixturePoint p = fixture.points[i];
                Vector2 rendered = Centroid(pixels, pose.width, pose.height, p.px[0], p.px[1], 60);
                Assert.IsFalse(float.IsNaN(rendered.x), $"{p.name}: no cube found near the expected pixel ({p.px[0]:F1}, {p.px[1]:F1})");
                Vector2 projected = MatrixProject(camera, cubes[i].transform.position, pose.width, pose.height);
                float renderError = Vector2.Distance(rendered, new Vector2(p.px[0], p.px[1]));
                float matrixError = Vector2.Distance(projected, new Vector2(p.px[0], p.px[1]));
                worst = Mathf.Max(worst, renderError, matrixError);
                report.AppendLine($"{p.name}: python ({p.px[0]:F2}, {p.px[1]:F2}) rendered ({rendered.x:F2}, {rendered.y:F2}) err {renderError:F2} px, matrix err {matrixError:F2} px");
            }

            Debug.Log("[DryRun] CompareCamera self-check\n" + report);
            foreach (GameObject cube in cubes) UnityEngine.Object.DestroyImmediate(cube);
            UnityEngine.Object.DestroyImmediate(holder);
            UnityEngine.Object.DestroyImmediate(material);
            UnityEngine.Object.DestroyImmediate(image);
            Assert.LessOrEqual(worst, TolerancePx, "worst error " + worst.ToString("F2") + " px\n" + report);
        }

        // The camera's own matrices (Camera.WorldToScreenPoint would use the editor's window size, not the target's).
        static Vector2 MatrixProject(Camera camera, Vector3 world, int width, int height)
        {
            Vector4 clip = camera.projectionMatrix * camera.worldToCameraMatrix * new Vector4(world.x, world.y, world.z, 1f);
            return new Vector2((clip.x / clip.w * 0.5f + 0.5f) * width, (1f - (clip.y / clip.w * 0.5f + 0.5f)) * height);
        }

        // Luminance-weighted centroid in image pixels (origin top left, continuous) of the bright blob around (x, y).
        static Vector2 Centroid(Color32[] pixels, int width, int height, float x, float y, int half)
        {
            double sum = 0, sx = 0, sy = 0;
            int x0 = Mathf.Max(0, (int)x - half), x1 = Mathf.Min(width - 1, (int)x + half);
            int y0 = Mathf.Max(0, (int)y - half), y1 = Mathf.Min(height - 1, (int)y + half);
            for (int iy = y0; iy <= y1; iy++)
                for (int ix = x0; ix <= x1; ix++)
                {
                    Color32 c = pixels[(height - 1 - iy) * width + ix];
                    double w = (c.r + c.g + c.b) / (3.0 * 255.0);
                    if (w < 0.02) continue;
                    sum += w;
                    sx += w * (ix + 0.5);
                    sy += w * (iy + 0.5);
                }

            return sum < 1.0 ? new Vector2(float.NaN, float.NaN) : new Vector2((float)(sx / sum), (float)(sy / sum));
        }
    }
}
