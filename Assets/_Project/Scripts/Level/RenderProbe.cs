using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace DryRun.Level
{
    // Measuring tools of the capture harness (L1PlayCaptureTests), kept in the runtime assembly because they reach URP:
    // switching one rendering pass off at a time to find what makes pixels flicker, the frame and GPU time, and what
    // is in view. Nothing in the game calls this.
    public static class RenderProbe
    {
        static Volume overrideVolume;
        static readonly List<(Light light, LightShadows was)> softened = new List<(Light, LightShadows)>();
        static readonly List<(ScriptableRendererFeature feature, bool was)> features = new List<(ScriptableRendererFeature, bool)>();
        static readonly List<Behaviour> disabled = new List<Behaviour>();

        // Passes by name: ssao, taa, sharpen, grain, bloom, softshadows, fog, post, shadows, planar (the canal's planar reflection).
        public static void SwitchOff(Camera camera, ICollection<string> off)
        {
            Restore();
            if (off == null || off.Count == 0) return;
            UniversalAdditionalCameraData data = camera.GetUniversalAdditionalCameraData();
            if (off.Contains("taa")) data.antialiasing = AntialiasingMode.None;
            if (off.Contains("sharpen")) data.taaSettings.contrastAdaptiveSharpening = 0f;
            // TAA variants: blendNN (base blend factor 0.NN), clampNN (variance clamp N.N), sharpNN (sharpening 0.NN), vhigh.
            foreach (string o in off)
            {
                int Num(string p) => int.Parse(o.Substring(p.Length));
                if (o.StartsWith("blend")) data.taaSettings.baseBlendFactor = Num("blend") / 100f;
                else if (o.StartsWith("clamp")) data.taaSettings.varianceClampScale = Num("clamp") / 10f;
                else if (o.StartsWith("sharp")) data.taaSettings.contrastAdaptiveSharpening = Num("sharp") / 100f;
                else if (o == "vhigh") data.taaSettings.quality = TemporalAAQuality.VeryHigh;
            }
            if (off.Contains("post")) data.renderPostProcessing = false;
            if (off.Contains("fog")) RenderSettings.fog = false;
            if (off.Contains("planar"))
                foreach (L1PlanarReflection p in Object.FindObjectsByType<L1PlanarReflection>(FindObjectsInactive.Exclude))
                    if (p.enabled) { disabled.Add(p); p.enabled = false; }
            if (off.Contains("shadows")) data.renderShadows = false;
            if (off.Contains("ssao"))
                foreach (ScriptableRendererFeature f in RendererFeatures())
                    if (f.GetType().Name.Contains("AmbientOcclusion")) { features.Add((f, f.isActive)); f.SetActive(false); }
            if (off.Contains("softshadows"))
                foreach (Light l in Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude))
                    if (l.shadows == LightShadows.Soft) { softened.Add((l, l.shadows)); l.shadows = LightShadows.Hard; }
            if (off.Contains("grain") || off.Contains("bloom"))
            {
                var profile = ScriptableObject.CreateInstance<VolumeProfile>();
                if (off.Contains("grain")) profile.Add<FilmGrain>(true).intensity.Override(0f);
                if (off.Contains("bloom")) profile.Add<Bloom>(true).intensity.Override(0f);
                var go = new GameObject("RenderProbe Override") { hideFlags = HideFlags.DontSave };
                overrideVolume = go.AddComponent<Volume>();
                overrideVolume.isGlobal = true;
                overrideVolume.priority = 10000f;
                overrideVolume.sharedProfile = profile;
            }
        }

        public static void Restore()
        {
            foreach (var (f, was) in features) if (f != null) f.SetActive(was);
            features.Clear();
            foreach (var (l, was) in softened) if (l != null) l.shadows = was;
            softened.Clear();
            foreach (Behaviour b in disabled) if (b != null) b.enabled = true;
            disabled.Clear();
            if (overrideVolume != null) Object.Destroy(overrideVolume.gameObject);
            overrideVolume = null;
        }

        static IEnumerable<ScriptableRendererFeature> RendererFeatures()
        {
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (urp == null) yield break;
            var list = typeof(UniversalRenderPipelineAsset).GetField("m_RendererDataList",
                System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic)?.GetValue(urp) as ScriptableRendererData[];
            if (list == null) yield break;
            foreach (ScriptableRendererData d in list)
                if (d != null)
                    foreach (ScriptableRendererFeature f in d.rendererFeatures)
                        if (f != null) yield return f;
        }

        // The reflection probes and what the renderer nearest a point blends (for the capture harness's notes).
        public static List<string> ReflectionState(Vector3 at)
        {
            var lines = new List<string>();
            foreach (ReflectionProbe p in Object.FindObjectsByType<ReflectionProbe>(FindObjectsInactive.Include))
                lines.Add($"{p.name} enabled {p.isActiveAndEnabled} tex {(p.texture != null ? p.texture.name : "none")} custom {(p.customBakedTexture != null ? p.customBakedTexture.name : "none")} imp {p.importance} bounds {p.bounds}");
            Renderer best = null;
            float d = float.MaxValue;
            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            {
                float x = r.bounds.SqrDistance(at);
                if (x < d && r.bounds.size.magnitude > 4f) { d = x; best = r; }
            }

            if (best != null)
            {
                var list = new List<ReflectionProbeBlendInfo>();
                best.GetClosestReflectionProbes(list);
                lines.Add($"renderer {best.name} usage {best.reflectionProbeUsage} layer mask {best.renderingLayerMask} probes: " + string.Join(", ", list.ConvertAll(b => $"{b.probe.name} {b.weight:0.00}")));
                foreach (Material m in best.sharedMaterials)
                    if (m != null) lines.Add($"  material {m.name} wet {(m.HasProperty("_Wetness") ? m.GetFloat("_Wetness") : -1)} puddle {(m.HasProperty("_PuddleStrength") ? m.GetFloat("_PuddleStrength") : -1)} keywords {string.Join(" ", m.shaderKeywords)}");
            }

            return lines;
        }

        // Which baked probe data is in use: the baking set and its scenario, or none.
        public static string ProbeState()
        {
            ProbeReferenceVolume v = ProbeReferenceVolume.instance;
            return v.currentBakingSet != null ? $"{v.currentBakingSet.name}/{v.lightingScenario}" : "no probe data";
        }

        // The realtime lights that cast shadows and can reach what the camera sees (the directional one counts when on).
        public static int ShadowedLightsInView(Camera camera)
        {
            Plane[] planes = GeometryUtility.CalculateFrustumPlanes(camera);
            int n = 0;
            foreach (Light l in Object.FindObjectsByType<Light>(FindObjectsInactive.Exclude))
            {
                if (!l.isActiveAndEnabled || l.shadows == LightShadows.None || l.intensity <= 0f) continue;
                if (l.lightmapBakeType == LightmapBakeType.Baked) continue;
                if (l.type == LightType.Directional) { n++; continue; }
                if (GeometryUtility.TestPlanesAABB(planes, new Bounds(l.transform.position, Vector3.one * 2f * l.range))) n++;
            }

            return n;
        }

        // Triangles of the visible renderers' meshes (LOD and frustum culling, not occlusion): an upper bound.
        public static List<(string name, long tris)> Heaviest = new List<(string, long)>();

        public static long TrianglesInView(Camera camera)
        {
            Plane[] planes = GeometryUtility.CalculateFrustumPlanes(camera);
            long tris = 0;
            Heaviest.Clear();
            foreach (Renderer r in Object.FindObjectsByType<Renderer>(FindObjectsInactive.Exclude))
            {
                if (!r.enabled || !GeometryUtility.TestPlanesAABB(planes, r.bounds)) continue;
                LODGroup g = r.GetComponentInParent<LODGroup>();
                if (g != null && !LodShown(g, r, camera)) continue;
                MeshFilter mf = r.GetComponent<MeshFilter>();
                Mesh mesh = mf != null ? mf.sharedMesh : r is SkinnedMeshRenderer s ? s.sharedMesh : null;
                if (mesh == null) continue;
                long t = 0;
                // A statically batched renderer points at the whole combined mesh: count only its own sub-meshes.
                int first = r.isPartOfStaticBatch && r is MeshRenderer mr ? mr.subMeshStartIndex : 0;
                int count = r.isPartOfStaticBatch ? r.sharedMaterials.Length : mesh.subMeshCount;
                for (int i = first; i < first + count && i < mesh.subMeshCount; i++) t += (long)mesh.GetIndexCount(i) / 3;
                tris += t;
                Heaviest.Add((r.name + " (" + mesh.name + ")", t));
            }

            Heaviest.Sort((a, b) => b.tris.CompareTo(a.tris));
            return tris;
        }

        public static bool LodShown(LODGroup g, Renderer r, Camera camera)
        {
            LOD[] lods = g.GetLODs();
            float size = g.size * Mathf.Max(Mathf.Abs(g.transform.lossyScale.x), Mathf.Abs(g.transform.lossyScale.y), Mathf.Abs(g.transform.lossyScale.z));
            float distance = Vector3.Distance(camera.transform.position, g.transform.TransformPoint(g.localReferencePoint));
            float height = size / (2f * distance * Mathf.Tan(camera.fieldOfView * 0.5f * Mathf.Deg2Rad)) / QualitySettings.lodBias;
            for (int i = 0; i < lods.Length; i++)
            {
                if (height < lods[i].screenRelativeTransitionHeight && i < lods.Length - 1) continue;
                if (height < lods[i].screenRelativeTransitionHeight) return false;
                return System.Array.IndexOf(lods[i].renderers, r) >= 0;
            }

            return false;
        }
    }
}
