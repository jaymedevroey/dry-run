using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace DryRun.Level
{
    // M6 L1 lighting follow-up: the canal mirrors the viaduct, the far bank and the quay buildings. URP has no screen-space
    // or ray-traced reflections, and the box-projected probes can only mirror a cube seen from one point (the water showed
    // a uniform grey sky). A planar reflection: a second camera mirrored about the water plane renders the scene into a
    // texture the canal's material samples at the main camera's screen position (DryRun/L1 Weather Lit, _PlanarReflection).
    //
    //  - mirrored view with an oblique near plane at the water, so nothing under the water reaches the reflection;
    //  - the reflection's frustum is cut down to the part of the screen the visible water covers (an off-centre
    //    projection over that rectangle, padded for the ripple's shift): from the street the canal is a thin band, and a
    //    mirror of the whole view cost as much as the view itself; the shader maps the screen into that rectangle;
    //  - the mirror flips the winding: the projection flips x once more, so URP's culling stays as it is, and the shader
    //    reads the texture flipped back left to right;
    //  - a reduced-resolution target (resolutionScale of the main camera's), no post, no anti-aliasing, no shadows, no
    //    depth or opaque texture; a limited layer set (Default only: no player, held gear or UI; the canal's own
    //    surface lies under the oblique near plane and is cut away);
    //  - rendered only while a canal surface is in view of the main camera: its footprint clipped to the frustum, then
    //    lines of sight from the eye to up to 50 points of what is left (walls, the ground and the buildings' colliders
    //    stop them, glass does not: from the cellar or the back of the jeweller the canal is in the frustum but not in
    //    view); off otherwise, and the material falls back to its reflection probe.
    [DefaultExecutionOrder(1000)]
    public sealed class L1PlanarReflection : MonoBehaviour
    {
        public Renderer[] water = new Renderer[0];     // the canal surfaces (visibility and the plane height)
        public float planeY;
        public LayerMask layers = 1;                    // Default only
        [Range(0.25f, 1f)] public float resolutionScale = 0.5f;
        public float farClip = 180f;
        public float clipOffset = 0.02f;
        public float distortion = 0.12f;               // screen offset per unit of the ripple's slope

        static readonly int TexId = Shader.PropertyToID("_L1PlanarReflectionTex");
        static readonly int OnId = Shader.PropertyToID("_L1PlanarReflectionOn");
        static readonly int PlaneId = Shader.PropertyToID("_L1PlanarReflectionPlane");
        static readonly int DistortionId = Shader.PropertyToID("_L1PlanarDistortion");
        static readonly int RectId = Shader.PropertyToID("_L1PlanarReflectionRect");
        const float RectPad = 0.03f;

        Camera reflection;
        Camera source;
        RenderTexture target;
        readonly Plane[] frustum = new Plane[6];

        // True while the reflection camera renders this frame (tests and the cost measurement read it).
        public bool Rendering { get; private set; }
        public Camera ReflectionCamera => reflection;
        public RenderTexture Target => target;
        public Renderer Seen { get; private set; }     // the canal surface that put it in view
        public Rect ScreenRect { get; private set; }   // viewport rectangle of the main camera the reflection covers

        void OnEnable()
        {
            Shader.SetGlobalFloat(OnId, 0f);
            RenderPipelineManager.beginContextRendering += Place;
        }

        void OnDisable()
        {
            RenderPipelineManager.beginContextRendering -= Place;
            Shader.SetGlobalFloat(OnId, 0f);
            Rendering = false;
            if (reflection != null) Destroy(reflection.gameObject);
            if (target != null) { target.Release(); Destroy(target); }
            reflection = null;
            target = null;
        }

        void LateUpdate()
        {
            source = Camera.main;
            Rendering = source != null && source.isActiveAndEnabled && InView(source);
            if (!Rendering)
            {
                if (reflection != null) reflection.enabled = false;
                Shader.SetGlobalFloat(OnId, 0f);
                return;
            }

            Ensure(source);
            reflection.enabled = true;
            Shader.SetGlobalTexture(TexId, target);
            Shader.SetGlobalFloat(OnId, 1f);
            Shader.SetGlobalFloat(PlaneId, planeY);
            Shader.SetGlobalFloat(DistortionId, distortion);
            Shader.SetGlobalVector(RectId, new Vector4(ScreenRect.xMin, ScreenRect.yMin, ScreenRect.width, ScreenRect.height));
        }

        // A canal surface in view, and the eye above the water. Each surface's footprint at the water plane is clipped
        // against the frustum's planes (an AABB test against the planes one by one passes the long canal boxes that lie
        // behind and beside the camera); the clipped footprints give the screen rectangle. Then lines of sight to the
        // water the screen shows (Unoccluded): one clear line is enough. A positive answer holds for HoldFrames frames, so
        // a line of sight that comes and goes at the edge of a wall does not switch the reflection on and off.
        public bool InView(Camera view)
        {
            Seen = null;
            sightLines = 0;
            if (view.transform.position.y <= planeY + clipOffset) return false;
            GeometryUtility.CalculateFrustumPlanes(view, frustum);
            float x0 = 1f, y0 = 1f, x1 = 0f, y1 = 0f;
            inFrustum.Clear();
            foreach (Renderer r in water)
            {
                if (r == null || !r.enabled || !r.gameObject.activeInHierarchy || !FootprintInFrustum(r.bounds)) continue;
                inFrustum.Add(r);
                foreach (Vector3 v in polygon)
                {
                    Vector3 s = view.WorldToViewportPoint(v);
                    x0 = Mathf.Min(x0, s.x); x1 = Mathf.Max(x1, s.x);
                    y0 = Mathf.Min(y0, s.y); y1 = Mathf.Max(y1, s.y);
                }
            }

            x0 = Mathf.Clamp01(x0 - RectPad); y0 = Mathf.Clamp01(y0 - RectPad);
            x1 = Mathf.Clamp01(x1 + RectPad); y1 = Mathf.Clamp01(y1 + RectPad);
            if (inFrustum.Count == 0 || x1 - x0 < 0.02f || y1 - y0 < 0.02f)
            {
                held = 0;
                return false;
            }
            ScreenRect = Rect.MinMaxRect(x0, y0, x1, y1);
            Seen = Unoccluded(view);
            if (Seen != null) held = HoldFrames;
            else if (held > 0) held--;
            return Seen != null || held > 0;
        }

        public const int HoldFrames = 15;
        int held;
        readonly System.Collections.Generic.List<Renderer> inFrustum = new System.Collections.Generic.List<Renderer>(8);

        readonly System.Collections.Generic.List<Vector3> polygon = new System.Collections.Generic.List<Vector3>(16);
        readonly System.Collections.Generic.List<Vector3> clipped = new System.Collections.Generic.List<Vector3>(16);

        bool FootprintInFrustum(Bounds b)
        {
            polygon.Clear();
            polygon.Add(new Vector3(b.min.x, planeY, b.min.z));
            polygon.Add(new Vector3(b.max.x, planeY, b.min.z));
            polygon.Add(new Vector3(b.max.x, planeY, b.max.z));
            polygon.Add(new Vector3(b.min.x, planeY, b.max.z));
            foreach (Plane p in frustum)
            {
                clipped.Clear();
                for (int i = 0; i < polygon.Count; i++)
                {
                    Vector3 a = polygon[i], c = polygon[(i + 1) % polygon.Count];
                    float da = p.GetDistanceToPoint(a), dc = p.GetDistanceToPoint(c);
                    if (da >= 0f) clipped.Add(a);
                    if (da >= 0f != dc >= 0f) clipped.Add(Vector3.Lerp(a, c, da / (da - dc)));
                }
                polygon.Clear();
                polygon.AddRange(clipped);
                if (polygon.Count < 3) return false;
            }
            return true;
        }

        public int sightLines;     // lines of sight cast in the last test (the cost measurement reads it)
        const int GridX = 9, GridY = 7;    // screen points over the water's rectangle
        readonly RaycastHit[] hits = new RaycastHit[8];
        readonly System.Collections.Generic.Dictionary<Collider, bool> seeThrough = new System.Collections.Generic.Dictionary<Collider, bool>();

        // M6 L1 render pass: lines of sight to the water the screen shows, not to a grid over its footprint. Jayme found the
        // canal grey from the road and mirrored from the pavement, one kerb up: from the road every grid point lay behind
        // the quay edge or past the 1.1 m railing's box wall (L1RenderMeasureTests.Kerb_Sweep: off on the road, on from the
        // kerb, the water's mean luma jumping from 52 to 13 by day). Now the targets are where rays through a 9 x 7 grid of
        // the water's screen rectangle meet the water plane inside a canal surface: what the eye could see, near or far.
        Renderer Unoccluded(Camera view)
        {
            Vector3 eye = view.transform.position;
            Rect r = ScreenRect;
            for (int k = 0; k < GridX * GridY; k++)
            {
                // centre first, then outwards (rows nearest the rectangle's middle first)
                int i = k % GridX, j = k / GridX;
                float u = Mathf.Lerp(r.xMin, r.xMax, Order(i, GridX)), v = Mathf.Lerp(r.yMin, r.yMax, Order(j, GridY));
                Ray ray = view.ViewportPointToRay(new Vector3(u, v, 0f));
                if (ray.direction.y >= -1e-4f) continue;
                float t = (planeY - ray.origin.y) / ray.direction.y;
                if (t <= 0f || t > farClip) continue;
                Vector3 p = ray.origin + ray.direction * t;
                foreach (Renderer w in inFrustum)
                {
                    Bounds b = w.bounds;
                    if (p.x < b.min.x || p.x > b.max.x || p.z < b.min.z || p.z > b.max.z) continue;
                    if (Clear(eye, p)) return w;
                    break;
                }
            }
            return null;
        }

        // 0.5, then alternately either side of it towards the edges
        static float Order(int i, int n)
        {
            int step = (i + 1) / 2;
            float off = (i % 2 == 1 ? -step : step) / (float)n;
            return Mathf.Clamp01(0.5f + off);
        }

        bool Clear(Vector3 eye, Vector3 target)
        {
            target.y = planeY + 0.05f;
            Vector3 d = target - eye;
            float length = d.magnitude;
            sightLines++;
            if (length < 0.2f) return true;
            int n = Physics.RaycastNonAlloc(eye, d / length, hits, length - 0.15f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
                if (!SeeThrough(hits[i].collider)) return false;
            return true;
        }

        // Glass does not stop a line (the canal seen through the shelter or the canal window), nor do the open barriers:
        // the boundary's box walls on the railing and fence lines (LEVEL_L1 11: a gameplay wall, the visible barrier stands
        // on it and carries its own collider where it is solid) and the railings' and mesh fences' boxes.
        bool SeeThrough(Collider c)
        {
            if (seeThrough.TryGetValue(c, out bool through)) return through;
            Renderer r = c.GetComponent<Renderer>();
            through = r != null && r.sharedMaterials.Length > 0;
            if (r != null)
                foreach (Material m in r.sharedMaterials)
                    if (m == null || m.renderQueue < 2450) through = false;
            for (Transform t = c.transform; t != null && !through; t = t.parent)
            {
                string n = t.name;
                through = n == "Boundary" || n.Contains("Railing") || n.Contains("MeshPanel") || n.Contains("Mesh panels") || n.Contains("Guard rail");
            }
            seeThrough[c] = through;
            return through;
        }

        void Ensure(Camera view)
        {
            int w = Mathf.Max(64, Mathf.RoundToInt(view.pixelWidth * resolutionScale));
            int h = Mathf.Max(64, Mathf.RoundToInt(view.pixelHeight * resolutionScale));
            if (target == null || target.width != w || target.height != h)
            {
                if (target != null) { target.Release(); Destroy(target); }
                target = new RenderTexture(w, h, 24, RenderTextureFormat.ARGBHalf) { name = "L1 Planar Reflection", antiAliasing = 1, useMipMap = false };
                target.Create();
            }

            if (reflection == null)
            {
                var go = new GameObject("L1 Planar Reflection Camera") { hideFlags = HideFlags.DontSave };
                go.transform.SetParent(transform, false);
                reflection = go.AddComponent<Camera>();
                reflection.enabled = false;
                UniversalAdditionalCameraData data = reflection.GetUniversalAdditionalCameraData();
                data.renderPostProcessing = false;
                data.antialiasing = AntialiasingMode.None;
                data.renderShadows = false;
                data.requiresDepthOption = CameraOverrideOption.Off;
                data.requiresColorOption = CameraOverrideOption.Off;
                data.stopNaN = false;
                data.dithering = false;
                reflection.allowMSAA = false;
                reflection.allowHDR = true;
                reflection.useOcclusionCulling = false;
            }

            reflection.targetTexture = target;
            reflection.cullingMask = layers;
            reflection.depth = view.depth - 1f;      // before the main camera, in the same frame
            // no sky: transparent black, and the water's shader keeps its probe's sky where the alpha is 0, so the sky in the
            // canal is the same with the reflection on or off (off whenever the canal is out of sight), the oblique
            // near plane's skewed far plane cannot cut it away, and the skybox is not drawn twice.
            reflection.clearFlags = CameraClearFlags.SolidColor;
            reflection.backgroundColor = new Color(0f, 0f, 0f, 0f);
            reflection.fieldOfView = view.fieldOfView;
            reflection.nearClipPlane = view.nearClipPlane;
            reflection.farClipPlane = Mathf.Min(farClip, view.farClipPlane);
            reflection.aspect = view.aspect;
        }

        // Just before the frame's cameras render: the mirrored view of the main camera as it is now.
        void Place(ScriptableRenderContext context, System.Collections.Generic.List<Camera> cameras)
        {
            if (!Rendering || reflection == null || source == null) return;
            Matrix4x4 mirror = Mirror(planeY);
            Vector3 eye = source.transform.position;
            reflection.transform.SetPositionAndRotation(mirror.MultiplyPoint(eye),
                Quaternion.LookRotation(mirror.MultiplyVector(source.transform.forward), mirror.MultiplyVector(source.transform.up)));
            reflection.worldToCameraMatrix = source.worldToCameraMatrix * mirror;
            reflection.projectionMatrix = source.projectionMatrix;
            Vector4 clip = CameraSpacePlane(reflection.worldToCameraMatrix, new Vector3(0f, planeY + clipOffset, 0f), Vector3.up);
            // only the water's rectangle of the screen: clip x' = (x - c w) / s maps it onto the whole target
            Rect r = ScreenRect;
            float sx = r.width, sy = r.height, cx = (r.xMin + r.xMax) - 1f, cy = (r.yMin + r.yMax) - 1f;
            Matrix4x4 crop = Matrix4x4.identity;
            crop.m00 = 1f / sx;
            crop.m03 = -cx / sx;
            crop.m11 = 1f / sy;
            crop.m13 = -cy / sy;
            reflection.projectionMatrix = Matrix4x4.Scale(new Vector3(-1f, 1f, 1f)) * crop * reflection.CalculateObliqueMatrix(clip);
        }

        // Reflection about the horizontal plane y = h.
        public static Matrix4x4 Mirror(float h)
        {
            Matrix4x4 m = Matrix4x4.identity;
            m.m11 = -1f;
            m.m13 = 2f * h;
            return m;
        }

        static Vector4 CameraSpacePlane(Matrix4x4 worldToCamera, Vector3 point, Vector3 normal)
        {
            Vector3 p = worldToCamera.MultiplyPoint(point);
            Vector3 n = worldToCamera.MultiplyVector(normal).normalized;
            return new Vector4(n.x, n.y, n.z, -Vector3.Dot(p, n));
        }
    }
}
