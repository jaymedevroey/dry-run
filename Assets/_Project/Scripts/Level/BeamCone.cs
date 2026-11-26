using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.Level
{
    // M6.04: an additive cone on a spot light (camera beam, torch) so the watcher's view reads in the air, not only
    // where it lands (ART_BIBLE pillar 2). Its shape follows the light's spot angle and range and its colour follows the
    // light's colour every frame (a camera beam turns red when it sees the player, SecurityCamera).
    // Every cone renders with the one shared material asset (SRP Batcher, no per-cone instance or property block); its
    // own colour is written into its mesh's vertex colours (DryRun/BeamCone multiplies them in).
    [DefaultExecutionOrder(100)]   // after SecurityCamera and Guard set the light this frame
    public sealed class BeamCone : MonoBehaviour
    {
        public const string ConeName = "Beam Cone";
        public static Material Template;          // set by the first cone that has one (the level's), used by runtime cones

        public Light source;
        public Material template;
        public float strength = 0.01f;

        public Color Color { get; private set; }
        public bool Visible => cone != null && cone.enabled;
        public MeshRenderer Renderer => cone;

        MeshRenderer cone;
        MeshFilter filter;
        Color[] colours;
        Color written = new Color(-1f, -1f, -1f, -1f);
        float builtAngle = -1f, builtRange = -1f;

        void Awake()
        {
            if (source == null) source = GetComponent<Light>();
            if (template != null) Template = template;
            Material from = template != null ? template : Template;
            if (source == null || source.type != LightType.Spot || from == null)
            {
                enabled = false;
                return;
            }

            Transform child = transform.Find(ConeName);
            if (child == null)
            {
                child = new GameObject(ConeName).transform;
                child.SetParent(transform, false);
            }

            child.gameObject.layer = gameObject.layer;
            filter = child.GetComponent<MeshFilter>();
            if (filter == null) filter = child.gameObject.AddComponent<MeshFilter>();
            cone = child.GetComponent<MeshRenderer>();
            if (cone == null) cone = child.gameObject.AddComponent<MeshRenderer>();
            cone.shadowCastingMode = ShadowCastingMode.Off;
            cone.receiveShadows = false;
            cone.lightProbeUsage = LightProbeUsage.Off;
            cone.reflectionProbeUsage = ReflectionProbeUsage.Off;
            cone.sharedMaterial = from;
        }

        void OnDestroy()
        {
            if (filter != null && filter.sharedMesh != null) Destroy(filter.sharedMesh);
        }

        void Update()
        {
            if (!Mathf.Approximately(builtAngle, source.spotAngle) || !Mathf.Approximately(builtRange, source.range)) Build();
            Color = source.color;
            cone.enabled = source.isActiveAndEnabled;
            Paint(Color * strength * Mathf.Min(source.intensity, 16f));
        }

        // The cone's colour, in its own mesh (written only when it changes).
        void Paint(Color colour)
        {
            if (colour == written) return;
            written = colour;
            for (int i = 0; i < colours.Length; i++) colours[i] = colour;
            filter.sharedMesh.colors = colours;
        }

        void Build()
        {
            builtAngle = source.spotAngle;
            builtRange = source.range;
            if (filter.sharedMesh != null) Destroy(filter.sharedMesh);
            filter.sharedMesh = ConeMesh(builtAngle, builtRange, 32);
            colours = new Color[filter.sharedMesh.vertexCount];
            written = new Color(-1f, -1f, -1f, -1f);
        }

        // An open cone along +z from the apex: one apex vertex per segment so each side has its own normal.
        // uv.y runs 0 at the apex to 1 at the far rim.
        public static Mesh ConeMesh(float angle, float range, int segments)
        {
            float radius = range * Mathf.Tan(angle * 0.5f * Mathf.Deg2Rad);
            var vertices = new Vector3[segments * 3];
            var normals = new Vector3[segments * 3];
            var uv = new Vector2[segments * 3];
            var triangles = new int[segments * 3];
            float slope = radius / range;
            for (int i = 0; i < segments; i++)
            {
                float a0 = i * Mathf.PI * 2f / segments, a1 = (i + 1) * Mathf.PI * 2f / segments, am = (a0 + a1) * 0.5f;
                Vector3 r0 = new Vector3(Mathf.Cos(a0), Mathf.Sin(a0), 0f), r1 = new Vector3(Mathf.Cos(a1), Mathf.Sin(a1), 0f);
                Vector3 rm = new Vector3(Mathf.Cos(am), Mathf.Sin(am), 0f);
                int v = i * 3;
                vertices[v] = Vector3.zero;
                vertices[v + 1] = r0 * radius + Vector3.forward * range;
                vertices[v + 2] = r1 * radius + Vector3.forward * range;
                normals[v] = (rm - Vector3.forward * slope).normalized;
                normals[v + 1] = (r0 - Vector3.forward * slope).normalized;
                normals[v + 2] = (r1 - Vector3.forward * slope).normalized;
                uv[v] = new Vector2(0.5f, 0f);
                uv[v + 1] = new Vector2(0f, 1f);
                uv[v + 2] = new Vector2(1f, 1f);
                triangles[v] = v;
                triangles[v + 1] = v + 2;
                triangles[v + 2] = v + 1;
            }

            var mesh = new Mesh { name = "Beam Cone", vertices = vertices, normals = normals, uv = uv, triangles = triangles };
            mesh.RecalculateBounds();
            return mesh;
        }
    }
}