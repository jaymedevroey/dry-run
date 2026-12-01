using DryRun.Player;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace DryRun.Level
{
    // M6.04: the player camera's URP data (post on, temporal anti-aliasing, the PC renderer) and, in the Planning phase
    // of the level, the world camera off behind the opaque plan board (ART_BIBLE 6, TDD 8e.5).
    // Anti-aliasing (M6 L1 polish): SMAA High left every thin or sub-pixel feature to crawl as the player moved (roof
    // lines, window bars, overhead wires, kerbs, the roadworks' mesh fencing, which read as a glowing moire grid) and the
    // specular highlights of the wet ground to sparkle: a post filter on one frame cannot rebuild what the frame never
    // sampled. TAA accumulates jittered frames: the crawl and the moire go, edges stay where they are. A light
    // contrast-adaptive sharpening keeps the texture detail TAA's filter softens. Measured on the L1 street stands with
    // the camera walking (Builds/L1/play, crawl.py): frame-to-frame change down by 40 % against SMAA, no ghosting on the
    // wet road (nothing moves in the street but the player; the history is clamped to the frame's neighbourhood).
    [PlayerPart(500)]
    public sealed class CameraRig : MonoBehaviour
    {
        public const int RendererIndex = 0;
        public const float TaaSharpening = 0.15f, TaaBlend = 0.94f;

        public Camera View { get; private set; }

        void Awake()
        {
            View = GetComponentInChildren<Camera>(true);
            if (View == null)
            {
                enabled = false;
                return;
            }

            Configure(View);
        }

        // Only the level has a PhaseLighting; a test world keeps its camera whatever the phase.
        void Start()
        {
            if (View != null && Session.Phase == LevelPhase.Planning && FindAnyObjectByType<PhaseLighting>() != null)
                View.enabled = false;
        }

        public static void Configure(Camera camera)
        {
            camera.allowHDR = true;
            camera.allowMSAA = false;
            UniversalAdditionalCameraData data = camera.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = true;
            Temporal(data, TaaSharpening);
            data.renderShadows = true;
            // Local post volumes stand on the player layer, which every gameplay query leaves out (L1's interior volume).
            data.volumeLayerMask = data.volumeLayerMask | (1 << PlayerFactory.PlayerLayer);
            data.SetRenderer(RendererIndex);
        }

        static void Temporal(UniversalAdditionalCameraData data, float sharpening)
        {
            data.antialiasing = AntialiasingMode.TemporalAntiAliasing;
            data.antialiasingQuality = AntialiasingQuality.High;
            // The L1 lighting pass measured the grain (L1PlayCaptureTests, a still camera, frame-to-frame difference): it was
            // TAA's own jitter, too little averaged (the default takes 10 % of each new frame) and sharpened on top. Very
            // High (bicubic history, better clamp) with 6 % per frame cut the flickering pixels from 0.76 % to 0.2 % on the
            // street by day; SSAO, soft shadows, bloom, fog and film grain changed nothing.
            data.taaSettings.quality = TemporalAAQuality.VeryHigh;
            data.taaSettings.baseBlendFactor = TaaBlend;
            data.taaSettings.contrastAdaptiveSharpening = sharpening;
        }

        // Comparison of anti-aliasing modes (the L1 capture harness): none, fxaa, smaa, taa, taa<sharpening in %>, msaa4,
        // msaa4smaa. MSAA is the pipeline asset's sample count: returns the count it replaced, for the caller to put back.
        public static int SetAntialiasing(Camera camera, string mode)
        {
            UniversalAdditionalCameraData data = camera.GetUniversalAdditionalCameraData();
            bool msaa = mode.StartsWith("msaa", System.StringComparison.Ordinal);
            camera.allowMSAA = msaa;
            int before = SetPipelineMsaa(msaa ? 4 : 1);
            data.antialiasingQuality = AntialiasingQuality.High;
            if (mode.StartsWith("taa", System.StringComparison.Ordinal))
            {
                Temporal(data, mode.Length > 3 ? int.Parse(mode.Substring(3)) / 100f : TaaSharpening);
                return before;
            }

            data.antialiasing = mode == "fxaa" ? AntialiasingMode.FastApproximateAntialiasing
                : mode == "smaa" || mode == "msaa4smaa" ? AntialiasingMode.SubpixelMorphologicalAntiAliasing : AntialiasingMode.None;
            return before;
        }

        public static int SetPipelineMsaa(int samples)
        {
            var urp = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if (urp == null) return 1;
            int before = urp.msaaSampleCount;
            urp.msaaSampleCount = samples;
            return before;
        }
    }
}
