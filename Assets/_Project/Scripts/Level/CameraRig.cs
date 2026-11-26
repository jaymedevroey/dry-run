using DryRun.Player;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace DryRun.Level
{
    // M6.04: the player camera's URP data (post on, SMAA High, the PC renderer) and, in the Planning phase of the
    // level, the world camera off behind the opaque plan board (ART_BIBLE 6, TDD 8e.5).
    [PlayerPart(500)]
    public sealed class CameraRig : MonoBehaviour
    {
        public const int RendererIndex = 0;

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
            data.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
            data.antialiasingQuality = AntialiasingQuality.High;
            data.renderShadows = true;
            data.SetRenderer(RendererIndex);
        }
    }
}