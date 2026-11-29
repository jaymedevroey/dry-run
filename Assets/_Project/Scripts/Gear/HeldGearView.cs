using System;
using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace DryRun.Gear
{
    // The equipped tool in the player's hands, first person (GDD 8; docs/art-review/Batch08_ToolsGear.md, viewmodel ticket).
    // Presentation only: it reads the equipped tool, the Interactor's hold (target, progress) and the controller's movement
    // after they have updated, and poses the batch 08 models from them. No timer of its own decides anything, no gameplay
    // value changes, and nothing it makes has a collider.
    //
    // Rendering: a URP overlay camera stacked on the player's camera draws only the Held Gear layer, after clearing depth,
    // so a held tool never goes into a wall or a door; the world camera does not draw that layer, and every other camera is
    // refused the held renderers in beginCameraRendering. The tools keep their batch 08 materials and sit at their true
    // world position in front of the eye, so the level's adaptive probe volume and reflection probes light them. Direct
    // light: their renderers answer only rendering layer 7 (LitLayer), and each frame the lights that reach the player's eye
    // unoccluded (one ray each) get that bit added; the world's renderers are on layer 0 and see no change. That stands in
    // for the shadows an overlay camera cannot receive: a held tool is dark under a lamp behind a wall and out of the sun
    // indoors. Post-processing runs once, on the last camera of the stack (the overlay) while it draws.
    //
    // Drill and cutter: from the hand to the world rig the GearPresenter shows (same frame: the presenter's LateUpdate runs
    // first), and back when it hides it. Lock pick and crowbar: their working ends go to the lock being worked and follow
    // the hold's progress. No hands: the code-built gloves read as mittens (see HeldGearArms history); a rigged arm batch
    // binds to the grip markers later.
    [PlayerPart(710), DefaultExecutionOrder(30)]
    public sealed class HeldGearView : MonoBehaviour
    {
        public const int Layer = 27;            // TagManager "Held Gear"
        public const int LitLayer = 7;          // rendering layer: lights that reach the eye this frame
        public const uint LitMask = 1u << LitLayer;
        public const string RigName = "Held Gear Camera";

        public const float RaiseSeconds = 0.28f, LowerSeconds = 0.2f;
        public const float ReturnRaise = 0.8f;  // a tool coming back from the world rig is already nearly up
        public const float Reach = 0.75f;       // shoulder to working end (arm and tool), metres
        // The view camera's own vertical field of view at rest (Batch08 review: 50 to 55 degrees at 0.30 to 0.35 m), going to
        // the world camera's as the tool goes to the work, so a working end in the world is drawn where the world shows it.
        public const float ViewFov = 55f;

        // Off for a whole run with -no-gear (both gear presentations) or -no-held-gear (this one); tests may set it.
        public static bool Off = OffByCommandLine;
        public static bool OffByCommandLine => HasArg("-no-gear") || HasArg("-no-held-gear");

        // The procedural motion (sway, step bob, sprint, crouch): off with -no-view-motion; tests may set it.
        public static bool Motion = !HasArg("-no-view-motion");

        static bool HasArg(string arg) => Array.IndexOf(Environment.GetCommandLineArgs(), arg) >= 0;

        readonly Dictionary<ToolId, Model> models = new Dictionary<ToolId, Model>();
        readonly List<Renderer> renderers = new List<Renderer>();
        FirstPersonController player;
        CharacterController body;
        Inventory inventory;
        Interactor interactor;
        GearPresenter world;
        Camera worldCamera, viewCamera;
        UniversalAdditionalCameraData worldData, viewData;
        Transform rig;
        Model shown;
        bool handedOver, baseHadPost, forcedOff, viewOn;
        float raised, work, lowerWall, lowerPad, sprint, crouch, moving, stepPhase, lastStride;
        int stepCount;
        Vector2 sway;
        List<Light> lights;
        readonly RaycastHit[] hits = new RaycastHit[1];

        // Arms (null without the arms prefab).
        ArmsRig armsData;
        Transform armsRoot, socketR, socketL;
        ArmsAnimator anim;
        readonly List<Renderer> armsRenderers = new List<Renderer>();
        StanceView stance;
        Light fill;
        ReflectionProbe probe;
        Vector3 probeAt;
        RoomVolume probeRoom;
        float clock, breath, landing, fall;
        bool wasGrounded = true;

        // Day 0.5: the lowest of 0, 0.2 and 0.5 at which the drill rest's fist (the darkest day rest) keeps its form; the
        // other day rests are lit by the level itself (HeldGearCapture.Glove_Control, TDD 8e.14.7).
        public const float FillNight = 0.6f, FillDay = 0.5f, FillRange = 1.5f, FillAngle = 80f;
        public static readonly Vector3 FillAt = new Vector3(0f, 0.25f, -0.2f);
        public static readonly Color FillColour = new Color(1f, 0.807f, 0.651f);   // 4000 K

        // The tool drawn in the hands this frame (null: empty hands, or it is in the world rig).
        public ToolId? InHands => shown != null && shown.Root.activeSelf ? shown.Id : (ToolId?)null;
        public float Raised => raised;
        public float Work => work;
        public bool HandedOver => handedOver;
        public Camera ViewCamera => viewCamera;
        public Transform Rig => rig;
        public IReadOnlyList<Renderer> Renderers => renderers;
        // The arms: the root the procedural layer moves, their renderers, the sockets, the clip player.
        public Transform Arms => armsRoot;
        public ArmsRig ArmsData => armsData;
        public bool ArmsShown => armsRoot != null && armsRoot.gameObject.activeInHierarchy;
        public IReadOnlyList<Renderer> ArmsRenderers => armsRenderers;
        public Transform Socket(bool right) => right ? socketR : socketL;
        public Light Fill => fill;
        public ReflectionProbe Probe => probe;
        // Ruling W (TDD 8e.14.3): where the held tool's working end is drawn by the held camera (55 deg), and where the
        // world camera, as the view renders it, draws the world's work point, both in 1920 x 1080 pixels (y down); the work
        // target both must be on. Valid while WorkMeasured.
        public Vector2 HeldEndPixel { get; private set; }
        public Vector2 WorldPointPixel { get; private set; }
        public Vector2 WorkTargetPixel { get; private set; }
        public bool WorkMeasured { get; private set; }
        // The world rigs (drill on the safe, cutter on the pane) hidden from the player's camera this frame: the held tool
        // stands in for them.
        public bool WorldRigHidden => hideWorldRig;
        bool hideWorldRig;
        readonly List<Renderer> worldRigRenderers = new List<Renderer>();
        // The socket an item is bound to now, and the item's grip point for it (world), for tests.
        public Transform SocketOf(ToolId id, int index) =>
            models.TryGetValue(id, out Model m) && m.Binds != null && index < m.Binds.Length ? (work >= 0.5f ? m.Binds[index].WorkSocket : m.Binds[index].RestSocket) : null;
        public Vector3 GripOf(ToolId id, int index)
        {
            if (!models.TryGetValue(id, out Model m) || m.Binds == null || index >= m.Items.Length) return Vector3.zero;
            Item item = m.Items[index];
            return item.T.TransformPoint(work >= 0.5f ? m.Binds[index].WorkGrip : item.Grip);
        }
        // A part placed with the first (the tension tool at work): its grip's distance to its own hand's socket, metres.
        public float WorkGap(ToolId id, int index) { Transform s = SocketOf(id, index); return s != null ? Vector3.Distance(GripOf(id, index), s.position) : 0f; }
        // Metres from a part's grip where the export's work transform puts it to the work clip's socket of its hand: 0 when
        // the clip and the transform were solved together.
        public float WorkTransformGap(ToolId id, int index) =>
            models.TryGetValue(id, out Model m) && m.Binds != null && index < m.Binds.Length ? m.Binds[index].WorkSocketGap : 0f;
        // Where the export's work transform alone draws the part's working end (held camera, 1920 x 1080 px): on the work
        // target when the transform and the target agree, whatever the clip does.
        public Vector2 WorkTransformEndPixel(ToolId id, int index) =>
            models.TryGetValue(id, out Model m) && m.Binds != null && index < m.Binds.Length
                ? StanceView.Pixel(Quaternion.identity, Vector3.zero, m.Binds[index].WorkEnd, Mathf.Tan(ViewFov * 0.5f * Mathf.Deg2Rad), StanceView.ScreenWidth / StanceView.ScreenHeight)
                : Vector2.zero;
        public bool InSocketAt(ToolId id, int index) =>
            models.TryGetValue(id, out Model m) && m.Binds != null && index < m.Binds.Length && (work >= 0.5f ? m.Binds[index].WorkOnSocket : m.Binds[index].RestOnSocket);
        public Transform Part(ToolId id, int index) => models.TryGetValue(id, out Model m) && index < m.Items.Length ? m.Items[index].T : null;
        // The working end of a held part in world space as the view renders it (the pick's tip, the tension tool's short
        // leg, the crowbar's chisel): with the stance camera the view rig moves with the view during the render only.
        public Vector3 WorkingEnd(ToolId id, int index)
        {
            Item item = models.TryGetValue(id, out Model m) && index < m.Items.Length ? m.Items[index] : null;
            return item != null ? RenderedPoint(item.T.TransformPoint(item.End)) : Vector3.zero;
        }

        // The held rigs: the moving parts of the drill and the cutter in the hands, posed by the hold's progress.
        public DrillRig HeldDrill => models.TryGetValue(ToolId.Drill, out Model m) ? m.Drill : null;
        public CutterRig HeldCutter => models.TryGetValue(ToolId.GlassCutter, out Model m) ? m.Cutter : null;

        // A point or a rotation of the view rig as the view renders it (StanceView moves the camera for the render only).
        public Vector3 RenderedPoint(Vector3 world)
        {
            if (worldCamera == null) return world;
            ViewFrame(out Vector3 at, out Quaternion rotation);
            return at + rotation * worldCamera.transform.InverseTransformPoint(world);
        }

        public Quaternion RenderedRotation(Quaternion world)
        {
            if (worldCamera == null) return world;
            ViewFrame(out Vector3 _, out Quaternion rotation);
            return rotation * (Quaternion.Inverse(worldCamera.transform.rotation) * world);
        }

        // The world camera's URP state, for tests (their assembly does not reference URP).
        public static bool PostProcessing(Camera camera) => camera.GetUniversalAdditionalCameraData().renderPostProcessing;
        public static int StackCount(Camera camera) => camera.GetUniversalAdditionalCameraData().cameraStack?.Count ?? 0;

        public static HeldGearView Of(FirstPersonController by) => by != null ? by.GetComponent<HeldGearView>() : null;

        void Awake()
        {
            player = GetComponent<FirstPersonController>();
            body = GetComponent<CharacterController>();
            inventory = GetComponent<Inventory>();
            interactor = GetComponent<Interactor>();
            world = GetComponent<GearPresenter>();
            if (player == null || body == null || inventory == null || interactor == null || player.cameraPivot == null) { enabled = false; return; }
            worldCamera = player.cameraPivot.GetComponent<Camera>();
            if (worldCamera == null) enabled = false;
        }

        void OnEnable() => RenderPipelineManager.beginCameraRendering += OnBeginCamera;

        void OnDisable()
        {
            RenderPipelineManager.beginCameraRendering -= OnBeginCamera;
            Hide();
            WorldRigVisibility(true);
        }

        void OnDestroy()
        {
            ClearLightBits();
            if (worldData != null && viewCamera != null) worldData.cameraStack?.Remove(viewCamera);
            anim?.Dispose();
            if (probeCube != null) probeCube.Release();
            if (rig != null) Destroy(rig.gameObject);
        }

        void LateUpdate()
        {
            if (Off || worldCamera == null || !worldCamera.isActiveAndEnabled)
            {
                Hide();
                return;
            }

            float dt = Time.deltaTime;
            ToolDef equipped = inventory.Equipped;
            GearKit kit = GearKit.Instance;
            Model wanted = equipped != null && kit != null ? Get(equipped.id, kit) : null;
            bool away = player.IsTraversing || player.HiddenIn != null;

            // Switching: the old tool goes down before the new one comes up.
            if (shown != wanted)
            {
                raised = shown == null || handedOver ? 0f : Mathf.MoveTowards(raised, 0f, dt / LowerSeconds);
                if (raised <= 0f)
                {
                    if (shown != null) shown.Root.SetActive(false);
                    shown = wanted;
                    handedOver = false;
                    work = 0f;
                }
            }
            else if (shown != null)
                raised = Mathf.MoveTowards(raised, away ? 0f : 1f, dt / (away ? LowerSeconds : RaiseSeconds));

            if (shown == null)
            {
                Hide();
                return;
            }

            // Without the arms the drill and the cutter go to the world rig the presenter shows, in the same frame, and come
            // back with it. With the arms they stay in the hands (ruling W) and the world rig is hidden from the player's
            // camera while they work (OnBeginCamera).
            bool withArms = armsRoot != null && shown.Binds != null;
            // The cutter set down by the hole after the cut is the world's in either case, until he goes.
            bool setDown = world != null && world.enabled && shown.Id == ToolId.GlassCutter && world.CutterShown && world.Cut == GearPresenter.CutState.Done;
            bool inWorld = setDown || !withArms && world != null && world.enabled && (shown.Id == ToolId.Drill && world.DrillShown || shown.Id == ToolId.GlassCutter && world.CutterShown);
            if (inWorld) handedOver = true;
            else if (handedOver)
            {
                handedOver = false;
                raised = Mathf.Max(raised, ReturnRaise);
            }

            // Handed over and no longer worked (the cutter set down by the hole): the empty hands go down out of the view.
            if (handedOver && !interactor.IsHolding) raised = Mathf.MoveTowards(raised, 0f, dt / LowerSeconds);
            bool visible = raised > 0f || shown == wanted;
            bool drawn = !handedOver && visible;
            bool armsDrawn = armsRoot != null && shown.Binds != null && (handedOver ? raised > 0f : visible);
            if (shown.Root.activeSelf != drawn) shown.Root.SetActive(drawn);
            if (armsRoot != null && armsRoot.gameObject.activeSelf != armsDrawn) armsRoot.gameObject.SetActive(armsDrawn);
            SetView(drawn || armsDrawn);
            if (!drawn && !armsDrawn) { hideWorldRig = false; return; }

            if (withArms) ArmsPose(dt);
            else Pose(dt);
            hideWorldRig = withArms && drawn && work > 0f && interactor.IsHolding && world != null
                && (shown.Id == ToolId.Drill && world.DrillShown || shown.Id == ToolId.GlassCutter && world.CutterShown && world.Cut == GearPresenter.CutState.Cutting);
            UpdateLights();
            UpdateProbe();
        }

        // ---- Models ----

        Model Get(ToolId id, GearKit kit)
        {
            if (models.TryGetValue(id, out Model model)) return model;
            GameObject prefab = kit.HeldTool(id);
            if (prefab == null || !BuildRig()) return null;

            var root = new GameObject("Held " + id) { layer = Layer };
            root.transform.SetParent(rig, false);
            root.SetActive(false);
            GameObject instance = Instantiate(prefab, root.transform);
            instance.name = prefab.name;
            foreach (LODGroup lod in instance.GetComponentsInChildren<LODGroup>(true)) Destroy(lod);
            foreach (Collider c in instance.GetComponentsInChildren<Collider>(true)) Destroy(c);

            model = Model.Build(id, root, instance);
            if (id == ToolId.Drill) model.Drill = new DrillRig(instance);
            if (id == ToolId.GlassCutter) model.Cutter = new CutterRig(instance);
            foreach (Transform t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
            foreach (Renderer r in root.GetComponentsInChildren<Renderer>(true))
            {
                if (!r.enabled) continue;
                r.shadowCastingMode = ShadowCastingMode.Off;
                r.receiveShadows = false;
                r.renderingLayerMask = LitMask;
                r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                r.allowOcclusionWhenDynamic = false;
                r.forceRenderingOff = forcedOff;
                renderers.Add(r);
            }

            models.Add(id, model);
            if (BuildArms(kit)) Bind(model);
            return model;
        }

        bool BuildRig()
        {
            if (viewCamera != null) return true;
            worldData = worldCamera.GetUniversalAdditionalCameraData();
            if (worldData == null || worldData.renderType != CameraRenderType.Base || worldData.cameraStack == null) return false;

            var go = new GameObject(RigName) { layer = Layer };
            rig = go.transform;
            rig.SetParent(worldCamera.transform, false);
            viewCamera = go.AddComponent<Camera>();
            viewCamera.enabled = false;
            viewCamera.cullingMask = 1 << Layer;
            viewCamera.nearClipPlane = 0.02f;
            viewCamera.farClipPlane = 3f;
            viewCamera.useOcclusionCulling = false;
            viewCamera.allowHDR = worldCamera.allowHDR;
            viewCamera.allowMSAA = false;
            viewData = viewCamera.GetUniversalAdditionalCameraData();
            viewData.renderType = CameraRenderType.Overlay;
            viewData.SetRenderer(CameraRig.RendererIndex);
            viewData.renderShadows = false;
            viewData.requiresColorOption = CameraOverrideOption.Off;
            viewData.requiresDepthOption = CameraOverrideOption.Off;
            worldData.cameraStack.Add(viewCamera);
            worldCamera.cullingMask &= ~(1 << Layer);
            return true;
        }

        void SetView(bool on)
        {
            if (viewCamera == null || viewOn == on) return;
            viewOn = on;
            viewCamera.enabled = on;
            if (fill != null)
            {
                fill.enabled = on;
                fill.intensity = Session.Phase == LevelPhase.Day ? FillDay : FillNight;
            }

            if (probe != null)
            {
                probe.enabled = on;
                if (on) { probeRoom = null; probeAt = new Vector3(1e6f, 0f, 0f); }
            }
            // Post once, on the last camera of the stack (URP camera stacking): the overlay while it draws.
            if (on)
            {
                baseHadPost = worldData.renderPostProcessing;
                worldData.renderPostProcessing = false;
                viewData.renderPostProcessing = baseHadPost;
                viewData.antialiasing = worldData.antialiasing;
                viewData.antialiasingQuality = worldData.antialiasingQuality;
            }
            else
            {
                worldData.renderPostProcessing = baseHadPost;
                viewData.renderPostProcessing = false;
                ClearLightBits();
            }
        }

        void Hide()
        {
            if (shown != null && shown.Root != null) shown.Root.SetActive(false);
            if (armsRoot != null) armsRoot.gameObject.SetActive(false);
            shown = null;
            handedOver = false;
            hideWorldRig = WorkMeasured = false;
            raised = work = 0f;
            SetView(false);
        }

        // Every camera but the view camera is refused the held renderers (snapshot tools, test cameras, reflection probes).
        // The player's own camera is refused the world rig the held tool stands in for while it works; every other camera
        // (guards' cameras, snapshots, probes) still sees it.
        void OnBeginCamera(ScriptableRenderContext context, Camera camera)
        {
            WorldRigVisibility(!(hideWorldRig && camera == worldCamera));
            bool mine = camera == viewCamera;
            if (mine == !forcedOff) return;
            forcedOff = !mine;
            foreach (Renderer r in renderers)
                if (r != null) r.forceRenderingOff = forcedOff;
        }

        bool worldRigOff;

        void WorldRigVisibility(bool visible)
        {
            if (world == null || worldRigOff == !visible) return;
            worldRigOff = !visible;
            worldRigRenderers.Clear();
            if (world.Drill != null) worldRigRenderers.AddRange(world.Drill.Root.GetComponentsInChildren<Renderer>(true));
            if (world.Cutter != null) worldRigRenderers.AddRange(world.Cutter.Root.GetComponentsInChildren<Renderer>(true));
            foreach (Renderer r in worldRigRenderers)
                if (r != null) r.forceRenderingOff = !visible;
        }

        // ---- Lights that reach the eye ----

        void UpdateLights()
        {
            if (lights == null)
            {
                lights = new List<Light>(FindObjectsByType<Light>(FindObjectsInactive.Include));
                lights.Remove(fill);   // the held-view fill lights only the held layer, always
            }
            Vector3 eye = player.EyePosition;
            foreach (Light light in lights)
            {
                if (light == null) continue;
                bool reaches = light.isActiveAndEnabled && light.intensity > 0f && Reaches(light, eye);
                SetBit(light, reaches);
            }
        }

        static bool Reaches(Light light, Vector3 eye)
        {
            int mask = WorldMask;
            if (light.type == LightType.Directional)
                return !Physics.Raycast(eye, -light.transform.forward, 80f, mask, QueryTriggerInteraction.Ignore);
            Vector3 from = light.transform.position;
            Vector3 to = eye - from;
            float d = to.magnitude;
            if (d > light.range || d < 1e-3f) return d < 1e-3f;
            if (light.type == LightType.Spot && Vector3.Angle(light.transform.forward, to) > light.spotAngle * 0.5f + 5f) return false;
            Vector3 dir = to / d;
            const float fixture = 0.15f;   // the lamp's own housing does not count
            return d <= fixture + 0.05f || !Physics.Raycast(from + dir * fixture, dir, d - fixture - 0.05f, mask, QueryTriggerInteraction.Ignore);
        }

        static void SetBit(Light light, bool on)
        {
            var data = light.GetComponent<UniversalAdditionalLightData>();
            if (data == null) { if (!on) return; data = light.GetUniversalAdditionalLightData(); }
            uint layers = data.renderingLayers;
            uint want = on ? layers | LitMask : layers & ~LitMask;
            if (want != layers) data.renderingLayers = want;
        }

        void ClearLightBits()
        {
            if (lights == null) return;
            foreach (Light light in lights)
                if (light != null) SetBit(light, false);
        }

        static int WorldMask => ~((1 << PlayerFactory.PlayerLayer) | (1 << Layer));

        // ---- Pose ----

        // The frame the view renders from this frame: the stance camera's while it is moved, else the world camera's.
        void ViewFrame(out Vector3 position, out Quaternion rotation)
        {
            if (stance == null) stance = GetComponent<StanceView>();
            if (stance != null && stance.isActiveAndEnabled && stance.Weight > 0f) { position = stance.ViewPosition; rotation = stance.ViewRotation; }
            else { position = worldCamera.transform.position; rotation = worldCamera.transform.rotation; }
        }

        // The procedural motion (TDD 8e.14.3): sway, step bob, breathing, landing, sprint, crouch, and the raise and the
        // lowering against a wall or at a keypad, as an offset and a turn about where the tool is held. w: the work weight.
        void ProceduralMotion(float dt, float w, out Vector3 offset, out Quaternion turn)
        {
            Transform cam = worldCamera.transform;
            Vector3 velocity = body.velocity;
            float vertical = velocity.y;
            velocity.y = 0f;
            float speed = velocity.magnitude;
            moving = Mathf.MoveTowards(moving, Mathf.Clamp01(speed / player.walkSpeed), dt * 4f);
            float stride = player.StridePhase;
            if (stride < lastStride - 0.5f) stepCount++;
            if (stride != lastStride) stepPhase = stride;
            else if (speed > 0.05f) { stepPhase += speed * dt / 1.6f; if (stepPhase >= 1f) { stepPhase -= 1f; stepCount++; } }
            lastStride = stride;
            InputFrame input = player.LastInput;
            bool sprinting = input.sprint && input.move.y > 0f && !player.IsCrouching && speed > player.walkSpeed * 1.1f;
            sprint = Mathf.MoveTowards(sprint, sprinting ? 1f : 0f, dt * 5f);
            crouch = Mathf.MoveTowards(crouch, player.IsCrouching ? 1f : 0f, dt * 4f);
            Vector2 look = Vector2.ClampMagnitude(input.look, 40f);
            sway = Vector2.Lerp(sway, look, 1f - Mathf.Exp(-10f * dt));

            // Landing: a dip by the speed of the fall, back over about 0.25 s.
            bool grounded = player.IsGrounded;
            if (!grounded) fall = Mathf.Max(fall, -vertical);
            else if (!wasGrounded) { landing = Mathf.Min(LandMax, landing + fall * LandPerSpeed); fall = 0f; }
            wasGrounded = grounded;
            landing = Mathf.MoveTowards(landing, 0f, dt * (landing / 0.25f + 0.002f));
            clock += dt;
            breath = Mathf.Sin(clock * Mathf.PI * 2f / BreathSeconds);

            // Out of the way: right against a wall, or at a keypad.
            float wall = 0f;
            if (Physics.SphereCast(cam.position, 0.07f, cam.forward, out RaycastHit hit, 0.6f, WorldMask, QueryTriggerInteraction.Ignore))
                wall = Mathf.InverseLerp(0.5f, 0.2f, hit.distance);
            lowerWall = Mathf.MoveTowards(lowerWall, wall, dt * 4f);
            lowerPad = Mathf.MoveTowards(lowerPad, interactor.Current is Keypad ? 1f : 0f, dt * 4f);

            float down = Mathf.Max(1f - Smooth(raised), Mathf.Max(lowerWall, lowerPad) * 0.85f * (1f - w));
            float motion = Motion ? 1f - w : 0f;
            float breathing = Motion ? 1f - 0.7f * w : 0f;

            // Bob on the real step: lowest as a foot lands (phase 0), alternating sideways.
            float dip = Mathf.Cos(Mathf.PI * stepPhase);
            float side = Mathf.Sin(Mathf.PI * (stepPhase + (stepCount & 1)));
            float bobAmount = moving * motion * (1f - crouch * 0.5f) * (1f + sprint * 0.8f);
            offset = new Vector3(side * 0.006f, -dip * dip * 0.008f, 0f) * bobAmount;
            offset += new Vector3(-sway.x * 0.0005f, -sway.y * 0.0005f, 0f) * motion;
            offset += new Vector3(0.025f, -0.06f, -0.03f) * sprint * motion;
            offset += new Vector3(-0.012f, -0.025f, -0.035f) * crouch * motion;
            offset += new Vector3(0f, breath * BreathRise * breathing - landing * motion, 0f);
            offset += new Vector3(0.08f, -0.34f, -0.06f) * down;   // down and out to the right, past the slot strip
            turn = Quaternion.Euler(down * 32f + sprint * 16f * motion - sway.y * 0.05f * motion - breath * BreathPitch * breathing,
                -sway.x * 0.08f * motion, -sprint * 12f * motion + side * bobAmount * 1.2f);
        }

        public const float BreathSeconds = 4f, BreathRise = 0.0015f, BreathPitch = 0.25f, LandPerSpeed = 0.004f, LandMax = 0.03f;

        void Pose(float dt)
        {
            ViewFrame(out Vector3 viewAt, out Quaternion viewRotation);
            Matrix4x4 toView = Matrix4x4.TRS(viewAt, viewRotation, Vector3.one).inverse;
            Transform cam = worldCamera.transform;

            // Work: the hold the Interactor keeps, on a target this tool reaches with its working end.
            bool holding = interactor.IsHolding && (shown.Id == ToolId.LockPick || shown.Id == ToolId.Crowbar);
            Vector3 point = default, normal = default;
            Vector3 frame = default;
            bool target = holding && WorkPoint(shown.Id, cam, out point, out normal, out frame);
            work = Mathf.MoveTowards(work, target ? 1f : 0f, dt / (target ? 0.22f : 0.18f));
            if (target) { lastPoint = point; lastNormal = normal; lastSide = frame; }
            float w = Smooth(work);
            viewCamera.fieldOfView = ViewFov;   // ruling W: the held layer is always drawn at 55 deg
            ProceduralMotion(dt, w, out Vector3 offset, out Quaternion turn);
            shown.Pose(toView, player, w, HoldProgress, HoldSeconds(holding), lastPoint, lastNormal, lastSide, offset, turn);
        }

        float HoldProgress => interactor.IsHolding ? interactor.HoldProgress : 0f;

        float HoldSeconds(bool holding)
        {
            float seconds = 0f;
            if (holding && interactor.Current is Component c && c.GetComponentInParent<Lock>() is Lock l) seconds = l.SecondsWith(inventory.Equipped);
            if (seconds <= 0f && inventory.Equipped != null) seconds = inventory.Equipped.glazingSeconds;
            return seconds;
        }

        Vector3 lastPoint, lastNormal, lastSide;

        // Where the working end goes, in world space: the keyway (lock pick) or the latch-side gap (crowbar) of a door's lock,
        // else the point the eye's ray hits on the thing worked (a pane, a hatch).
        // side: along the face, from the lock toward the frame it shuts against (zero when there is no frame).
        bool WorkPoint(ToolId id, Transform cam, out Vector3 point, out Vector3 normal, out Vector3 side)
        {
            point = normal = side = default;
            IInteractable current = interactor.Current;
            if (current is Door door && !door.IsOpen && DoorPoints(door, cam.position, out Vector3 keyway, out Vector3 gap, out normal))
            {
                point = id == ToolId.LockPick ? keyway : gap;
                side = (gap - keyway - Vector3.Project(gap - keyway, normal) - Vector3.Project(gap - keyway, Vector3.up)).normalized;
                return true;
            }

            if (!Physics.Raycast(cam.position, cam.forward, out RaycastHit hit, interactor.range, interactor.mask, QueryTriggerInteraction.Collide)) return false;
            point = hit.point;
            normal = hit.normal;
            return true;
        }

        // Door-local axes (JewellerBuilder.BuildDoor): origin on the hinge axis at floor level, x along the closed leaf,
        // z through it. The lock is on the free edge: a euro cylinder 60 mm in from it at 0.98 m, the latch gap beside it.
        public const float KeywayHeight = 0.98f, Backset = 0.06f, GapHeight = 1.0f;

        public static bool DoorPoints(Door door, Vector3 eye, out Vector3 keyway, out Vector3 gap, out Vector3 normal)
        {
            keyway = gap = normal = default;
            if (door.leaf == null) return false;
            Transform root = door.transform;
            Vector3 centre = root.InverseTransformPoint(door.DoorwayCenter);
            float along = centre.x >= 0f ? 1f : -1f;
            float edge = along * door.LeafReach;
            float half = Mathf.Abs(door.leaf.transform.lossyScale.z) * 0.5f;
            float face = root.InverseTransformPoint(eye).z >= centre.z ? 1f : -1f;
            keyway = root.TransformPoint(new Vector3(edge - along * Backset, KeywayHeight, centre.z + face * half));
            gap = root.TransformPoint(new Vector3(edge + along * 0.004f, GapHeight, centre.z + face * half * 0.4f));
            normal = root.TransformDirection(new Vector3(0f, 0f, face)).normalized;
            return true;
        }

        // ---- Arms (TDD 8e.14) ----

        // The arms under the view rig, once, from the kit's prefab: on the held layer, lit like the tools, their clips in
        // one graph; the held-view fill and the held layer's reflection probe beside them.
        bool BuildArms(GearKit kit)
        {
            if (armsRoot != null) return true;
            if (kit == null || kit.arms == null || rig == null) return false;
            var data = kit.arms.GetComponent<ArmsRig>();
            if (data == null || !data.Complete) return false;
            GameObject instance = Instantiate(kit.arms, rig, false);
            instance.name = "Held Arms";
            instance.SetActive(false);
            armsRoot = instance.transform;
            armsData = instance.GetComponent<ArmsRig>();
            socketR = ArmsRig.Find(armsRoot, ArmsRig.RightSocket);
            socketL = ArmsRig.Find(armsRoot, ArmsRig.LeftSocket);
            foreach (Transform t in armsRoot.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Layer;
            foreach (Collider c in armsRoot.GetComponentsInChildren<Collider>(true)) Destroy(c);
            foreach (Renderer r in armsRoot.GetComponentsInChildren<Renderer>(true))
            {
                r.shadowCastingMode = ShadowCastingMode.Off;
                r.receiveShadows = false;
                r.renderingLayerMask = LitMask;
                r.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
                r.allowOcclusionWhenDynamic = false;
                r.forceRenderingOff = forcedOff;
                renderers.Add(r);
                armsRenderers.Add(r);
            }

            var clips = new List<AnimationClip> { armsData.empty };
            foreach (ArmsTool t in armsData.tools)
                clips.AddRange(new[] { t.rest, t.restIdle, t.equip, t.unequip, t.toWork, t.work, t.workLoop, t.workProgress, t.toRest });
            armsData.model.applyRootMotion = false;
            anim = new ArmsAnimator(armsData.model, clips);

            var light = new GameObject("Held Fill") { layer = Layer };
            light.transform.SetParent(rig, false);
            light.transform.localPosition = FillAt;
            light.transform.localRotation = Quaternion.Euler(35f, 0f, 0f);
            fill = light.AddComponent<Light>();
            fill.type = LightType.Spot;
            fill.color = FillColour;
            fill.range = FillRange;
            fill.spotAngle = FillAngle;
            fill.innerSpotAngle = FillAngle * 0.5f;
            fill.shadows = LightShadows.None;
            fill.intensity = Session.Phase == LevelPhase.Day ? FillDay : FillNight;
            fill.enabled = viewOn;
            light.AddComponent<UniversalAdditionalLightData>().renderingLayers = LitMask;
            lights?.Remove(fill);

            var probeObject = new GameObject("Held Probe") { layer = Layer };
            probeObject.transform.SetParent(rig, false);
            probeObject.transform.localPosition = ProbeCentre;
            probe = probeObject.AddComponent<ReflectionProbe>();
            // Custom mode on a cubemap the view rig renders itself (UpdateProbe): URP did not complete a realtime probe's
            // scripted render in the test player (IsFinishedRendering stayed false, no texture).
            probe.mode = ReflectionProbeMode.Custom;
            probe.size = ProbeBox;
            probe.resolution = ProbeSize;
            probe.hdr = true;
            probe.importance = 100;
            probe.blendDistance = 0f;
            probe.boxProjection = false;
            probeCube = new RenderTexture(ProbeSize, ProbeSize, 16, RenderTextureFormat.DefaultHDR) { dimension = TextureDimension.Cube, useMipMap = true, autoGenerateMips = true, name = "Held Probe" };
            probe.customBakedTexture = probeCube;
            var shooter = new GameObject("Held Probe Camera") { layer = Layer };
            shooter.transform.SetParent(probeObject.transform, false);
            probeCamera = shooter.AddComponent<Camera>();
            probeCamera.enabled = false;
            probeCamera.cullingMask = WorldMask;
            probeCamera.nearClipPlane = 0.05f;
            probeCamera.farClipPlane = 30f;
            probeCamera.allowHDR = true;
            probe.enabled = viewOn;
            return true;
        }

        // The probe: only round the hands (the world's own probes light everything else), re-rendered when the player
        // enters another room or has moved ProbeStep since its last render.
        public static readonly Vector3 ProbeCentre = new Vector3(0.05f, -0.12f, 0.32f), ProbeBox = new Vector3(0.45f, 0.4f, 0.4f);
        public const float ProbeStep = 2f;
        public const int ProbeSize = 64;
        public bool ProbeRendered { get; private set; }
        RenderTexture probeCube;
        Camera probeCamera;

        void UpdateProbe()
        {
            if (probe == null || !probe.enabled) return;
            Vector3 eye = player.EyePosition;
            RoomVolume room = RoomVolume.At(eye);
            if (room == probeRoom && (eye - probeAt).sqrMagnitude < ProbeStep * ProbeStep) return;
            probeRoom = room;
            probeAt = eye;
            probeCamera.transform.rotation = Quaternion.identity;
            ProbeRendered = probeCamera.RenderToCubemap(probeCube);
        }

        // Which socket holds each part, and the part's fixed pose in it (TDD 8e.14.4): rest from the rest transform and the
        // rest clip; work, by ruling W the same way, from the work transform (poses.<Tool>_Work.work_transform_unity_cam,
        // camera space at 55 deg) and the work clip. The part a hand closes on has its grip on that hand's socket.
        void Bind(Model model)
        {
            ArmsTool data = armsData.For(model.Id);
            if (data == null) return;
            bool lockPick = model.Id == ToolId.LockPick;
            var binds = new Binding[model.Items.Length];
            Matrix4x4 correction = Matrix4x4.TRS(data.restOffset, data.restRotation, Vector3.one);

            // The graph writes only to an active skeleton.
            bool active = armsRoot.gameObject.activeSelf;
            armsRoot.gameObject.SetActive(true);
            anim.Sample(data.rest, 0f);
            Pose(socketR, out Vector3 restR, out Quaternion restRR);
            anim.Sample(data.work, 0f);
            Pose(socketR, out Vector3 workR, out Quaternion workRR);
            Pose(socketL, out Vector3 workL, out Quaternion workLR);
            armsRoot.gameObject.SetActive(active);

            for (int i = 0; i < model.Items.Length; i++)
            {
                Item item = model.Items[i];
                bool left = lockPick && i == 1;   // the tension tool goes to the left hand at work
                var b = new Binding { RestSocket = socketR, WorkSocket = left ? socketL : socketR, RestOnSocket = i == 0 };
                b.WorkGrip = model.Id == ToolId.Crowbar ? item.T.InverseTransformPoint(CrowbarEnd(item)) : item.Grip;

                // Rest: the part at the transform its rest clip was solved at (metrics.json), in the rest clip's socket, the
                // hand's grip on the socket.
                ArmsItemRest ruled = i < data.items.Length ? data.items[i] : default;
                if (ruled.dir == Vector3.zero) model.Rest(i, out ruled.at, out ruled.dir, out ruled.up);
                item.Place(item.Grip, ruled.at, ruled.dir.normalized, ruled.up.normalized, out Vector3 restPos, out Quaternion restRot, true);
                // In arms-root space: the rest root is the correction (the motion comes on top each frame).
                Vector3 inArmsPos = correction.inverse.MultiplyPoint3x4(restPos);
                Quaternion inArmsRot = Quaternion.Inverse(data.restRotation) * restRot;
                b.RestRotation = Quaternion.Inverse(restRR) * inArmsRot;
                b.RestPosition = Quaternion.Inverse(restRR) * (inArmsPos - restR);
                if (b.RestOnSocket) b.RestPosition = -(b.RestRotation * Vector3.Scale(item.Grip, item.Scale));

                // Work: the part at its work transform (a stand-in may anchor it by another marker), in the work clip's
                // socket of its hand; the grip it is held by on that socket (the crowbar by its end, Grip_R).
                ArmsItemRest placed = i < data.workItems.Length ? data.workItems[i] : ruled;
                Vector3 anchor = placed.anchor != null && item.Marks.TryGetValue(placed.anchor, out Vector3 marked) ? marked : item.Grip;
                item.Place(anchor, placed.at, placed.dir.normalized, placed.up.normalized, out Vector3 workPos, out Quaternion workRot, true);
                Vector3 sp = left ? workL : workR;
                Quaternion sr = left ? workLR : workRR;
                b.WorkOnSocket = true;
                b.WorkRotation = Quaternion.Inverse(sr) * workRot;
                b.WorkPosition = -(b.WorkRotation * Vector3.Scale(b.WorkGrip, item.Scale));
                // Where the transform puts the working end, camera space (the pivot of the interim rake and lever), and how
                // far the grip is from the work clip's socket there (a disagreement of clip and transform, reported).
                b.WorkEnd = workPos + workRot * Vector3.Scale(item.End, item.Scale);
                b.WorkSocketGap = Vector3.Distance(workPos + workRot * Vector3.Scale(b.WorkGrip, item.Scale), sp);
                binds[i] = b;
            }

            model.Binds = binds;
        }

        // The crowbar's end (Grip_R, behind the gooseneck) on the instance, world: the right fist at work.
        static Vector3 CrowbarEnd(Item item)
        {
            Transform end = GearPart.Find(item.T, "Grip_R");
            return end != null ? end.position : item.T.TransformPoint(item.Grip);
        }

        // A socket's pose in the arms root's space.
        void Pose(Transform socket, out Vector3 position, out Quaternion rotation)
        {
            position = armsRoot.InverseTransformPoint(socket.position);
            rotation = Quaternion.Inverse(armsRoot.rotation) * socket.rotation;
        }

        // One frame of the arms (ruling W): the rest and the work clip blended by the work weight, both camera-space poses at
        // the held view's 55 deg; the arms root moved by the procedural motion at rest and, at work, only by the game's own
        // rake (lock pick) or lever (crowbar) about the working end while the clips have no _Work_Loop / _Work_Progress;
        // every part at its socket. The drill's and the cutter's moving parts follow the hold's progress on the held model.
        void ArmsPose(float dt)
        {
            ViewFrame(out Vector3 viewAt, out Quaternion viewRotation);
            Matrix4x4 toView = Matrix4x4.TRS(viewAt, viewRotation, Vector3.one).inverse;
            Transform cam = worldCamera.transform;
            ToolId id = shown.Id;
            ArmsTool data = armsData.For(id);
            bool doorTool = id == ToolId.LockPick || id == ToolId.Crowbar;
            bool holding = interactor.IsHolding;

            Vector3 point = default, normal = default, frame = default;
            bool target = false;
            if (holding && doorTool) target = WorkPoint(id, cam, out point, out normal, out frame);
            else if (holding && id == ToolId.Drill && world != null && world.DrillShown) { target = true; point = world.DrillMount.Point; normal = world.DrillMount.Normal; }
            else if (holding && id == ToolId.GlassCutter && world != null && world.CutterShown && world.Cut == GearPresenter.CutState.Cutting) { target = true; point = world.CutMount.Point; normal = world.CutMount.Normal; }
            work = Mathf.MoveTowards(work, target ? 1f : 0f, dt / (target ? 0.22f : 0.18f));
            if (target) { lastPoint = point; lastNormal = normal; lastSide = frame; }
            float w = Smooth(work);
            viewCamera.fieldOfView = ViewFov;   // ruling W: no blend to the world camera's field of view
            float progress = HoldProgress;
            float seconds = HoldSeconds(holding);
            ProceduralMotion(dt, w, out Vector3 offset, out Quaternion turn);

            AnimationClip workClip = data.workProgress != null ? data.workProgress : data.workLoop != null ? data.workLoop : data.work;
            float workTime = data.workProgress != null ? ArmsAnimator.At(data.workProgress, progress) : ArmsAnimator.Loop(data.workLoop, clock);
            anim.Clear();
            bool raising = shown == Wanted && raised < 1f, lowering = shown != Wanted;
            if (raising && data.equip != null) anim.Add(data.equip, 1f - w, ArmsAnimator.At(data.equip, raised));
            else if (lowering && data.unequip != null) anim.Add(data.unequip, 1f - w, ArmsAnimator.At(data.unequip, 1f - raised));
            else if (data.restIdle != null) anim.Add(data.restIdle, 1f - w, ArmsAnimator.Loop(data.restIdle, clock));
            else anim.Add(data.rest, 1f - w, 0f);
            bool toWork = target && work < 1f && data.toWork != null, toRest = !target && work > 0f && data.toRest != null;
            if (toWork) { anim.Clear(); anim.Add(data.toWork, 1f, ArmsAnimator.At(data.toWork, work)); }
            else if (toRest) { anim.Clear(); anim.Add(data.toRest, 1f, ArmsAnimator.At(data.toRest, 1f - work)); }
            else anim.Add(workClip, w, workTime);
            anim.Evaluate();

            // Rest root: the round 1 correction, the motion about the hand.
            Vector3 pivot = data.items.Length > 0 ? data.items[0].at : Vector3.zero;
            Quaternion restRot = turn * data.restRotation;
            Vector3 restPos = pivot + offset + turn * (data.restOffset - pivot);
            if (data.equip != null && raising) { restRot = data.restRotation; restPos = data.restOffset; }

            // Work root: identity (the work pose is the art's, camera space), but for the game's own motion of a door hold
            // while the clips have none: the rake or the lever as the floating pose has it, turned about the working end.
            Vector3 workPos = Vector3.zero;
            Quaternion workRot = Quaternion.identity;
            bool animated = id == ToolId.LockPick ? data.workLoop != null : data.workProgress != null;
            if (w > 0f && doorTool && !animated)
            {
                Vector3 p = toView.MultiplyPoint3x4(lastPoint);
                Vector3 n = toView.MultiplyVector(lastNormal).normalized;
                Vector3 sideView = toView.MultiplyVector(lastSide);
                Vector3 camUp = toView.MultiplyVector(Vector3.up).normalized;
                Item item = shown.Items[0];
                shown.Work(0, p, n, sideView, camUp, 0f, 0f, out Vector3 tip0, out Vector3 dir0, out Vector3 up0);
                shown.Work(0, p, n, sideView, camUp, progress, Model.Phase(progress, seconds), out Vector3 tipNow, out Vector3 dir, out Vector3 up);
                item.Place(item.Tip, tip0, dir0, up0, out Vector3 _, out Quaternion game0);
                item.Place(item.Tip, tipNow, dir, up, out Vector3 _, out Quaternion gameNow);
                workRot = gameNow * Quaternion.Inverse(game0);
                Vector3 end = shown.Binds[0].WorkEnd;
                workPos = end + (tipNow - tip0) - workRot * end;
            }

            armsRoot.localPosition = Vector3.Lerp(restPos, workPos, w);
            armsRoot.localRotation = Quaternion.Slerp(restRot, workRot, w);

            // Every part at its socket.
            for (int i = 0; i < shown.Items.Length; i++)
            {
                Item item = shown.Items[i];
                Binding b = shown.Binds[i];
                SocketPose(b.RestSocket, b.RestPosition, b.RestRotation, out Vector3 rp, out Quaternion rr);
                SocketPose(b.WorkSocket, b.WorkPosition, b.WorkRotation, out Vector3 wp, out Quaternion wrr);
                item.Set(Vector3.Lerp(rp, wp, w), Quaternion.Slerp(rr, wrr, w));
            }

            // The moving parts by the hold's progress (W4): the drill's carriage, capstan and chuck; the cutter's arm round the
            // cup at the pane's cut radius. At rest they sit at progress 0.
            float p01 = target ? progress : 0f;
            shown.Drill?.Pose(p01, seconds);
            if (shown.Cutter != null)
            {
                if (world != null && world.CutterShown && world.CutMount.Radius > 0f) shown.Cutter.SetRadius(world.CutMount.Radius);
                shown.Cutter.Pose(p01);
            }

            // The screen-space match (W5): the held working end by the held camera, the world's work point by the world
            // camera as the view renders it, against the work target.
            WorkMeasured = target && work >= 1f;
            WorkTargetPixel = data.workPixel;
            if (WorkMeasured)
            {
                Item first = shown.Items[0];
                Vector3 endCam = rig.InverseTransformPoint(first.T.TransformPoint(first.End));
                HeldEndPixel = StanceView.Pixel(Quaternion.identity, Vector3.zero, endCam, Mathf.Tan(ViewFov * 0.5f * Mathf.Deg2Rad), StanceView.ScreenWidth / StanceView.ScreenHeight);
                WorldPointPixel = StanceView.Pixel(viewRotation, viewAt, lastPoint, Mathf.Tan(worldCamera.fieldOfView * 0.5f * Mathf.Deg2Rad), StanceView.ScreenWidth / StanceView.ScreenHeight);
            }
        }

        Model Wanted => inventory.Equipped != null && models.TryGetValue(inventory.Equipped.id, out Model m) ? m : null;

        // A part's pose under the view rig from its socket and its fixed pose in it.
        void SocketPose(Transform socket, Vector3 position, Quaternion rotation, out Vector3 at, out Quaternion turned)
        {
            Quaternion s = Quaternion.Inverse(rig.rotation) * socket.rotation;
            Vector3 p = rig.InverseTransformPoint(socket.position);
            turned = s * rotation;
            at = p + s * position;
        }

        static float Smooth(float t) => t * t * (3f - 2f * t);

        // ---- One held tool: its parts, where each is held, and its poses ----

        // A held part on the arms: the socket it is in at rest and at work, its fixed pose in that socket (part origin,
        // socket space), and the grip point that sits on the socket at work (and at rest for the part the hand closes on).
        sealed class Binding
        {
            public Transform RestSocket, WorkSocket;
            public Vector3 RestPosition, WorkPosition;
            public Quaternion RestRotation = Quaternion.identity, WorkRotation = Quaternion.identity;
            public Vector3 WorkGrip;
            public bool RestOnSocket, WorkOnSocket;
            public bool WorkWithFirst;     // unused since ruling W (every part is at its socket at work)
            public Vector3 WorkEnd;        // the working end where the work transform puts it, camera space
            public float WorkSocketGap;    // metres from the grip at the work transform to the work clip's socket
        }

        sealed class Item
        {
            public Transform T;
            public Vector3 Grip, Tip;           // in the item's own space: where the hand holds it, its working end
            public Vector3 End;                 // the working end the work target is about (Tip; the drill's and cutter's Use_Point)
            public Dictionary<string, Vector3> Marks = new Dictionary<string, Vector3>();   // the model's markers, own space
            public Quaternion Frame;            // the item's own axes: forward from grip to tip, up
            public Quaternion RestFrame;        // the axes it is carried by (the tension tool: its long leg)
            public Vector3 Scale;

            public static Item Make(Transform t, Vector3 gripWorld, Vector3 tipWorld, Vector3 upLocal)
            {
                var item = new Item { T = t, Scale = t.localScale };
                item.Grip = t.InverseTransformPoint(gripWorld);
                item.Tip = t.InverseTransformPoint(tipWorld);
                item.Frame = item.RestFrame = Quaternion.LookRotation(Vector3.Scale(item.Tip - item.Grip, t.localScale).normalized, upLocal);
                item.End = item.Tip;
                return item;
            }

            // The item with its anchor (in its own space) at a camera-space point, its forward and up along dir and up.
            public void Place(Vector3 anchor, Vector3 at, Vector3 dir, Vector3 up, out Vector3 position, out Quaternion rotation, bool rest = false)
            {
                rotation = Quaternion.LookRotation(dir, up) * Quaternion.Inverse(rest ? RestFrame : Frame);
                position = at - rotation * Vector3.Scale(anchor, Scale);
            }

            public void Set(Vector3 position, Quaternion rotation)
            {
                T.localPosition = position;
                T.localRotation = rotation;
            }

            public float Length => Vector3.Scale(Tip - Grip, Scale).magnitude;
        }

        sealed class Model
        {
            public ToolId Id;
            public GameObject Root;
            public Item[] Items;
            public Binding[] Binds;   // null: no arms, the parts float
            public DrillRig Drill;    // the held drill's moving parts (W4)
            public CutterRig Cutter;  // the held cutter's moving parts (W4)

            // The rake's phase: strokes over the hold, as the floating pose has it.
            public static float Phase(float progress, float seconds) => progress * Mathf.Max(2f, seconds * 1.2f) * Mathf.PI * 2f;

            public static Model Build(ToolId id, GameObject root, GameObject instance)
            {
                var model = new Model { Id = id, Root = root };
                Transform t = instance.transform;
                // Every marker (Use_Point*, Grip_*) where it is now, world: the parts' own copies are made below.
                var marks = new List<(string name, Vector3 at)>();
                foreach (Transform m in t.GetComponentsInChildren<Transform>(true))
                    if (m.name.StartsWith("Use_Point", StringComparison.Ordinal) || m.name.StartsWith("Grip_", StringComparison.Ordinal)) marks.Add((m.name, m.position));
                switch (id)
                {
                    case ToolId.LockPick:
                    {
                        // The short hook and the bottom-of-keyway tension tool out of the wallet; the wallet stays packed.
                        Transform pick = GearPart.Find(t, "LockPick_Pick_HookShort");
                        Transform wrench = GearPart.Find(t, "LockPick_Wrench_BOK");
                        Vector3 pickGrip = Marker(t, "Grip_R_HookShort", pick), pickTip = Marker(t, "Use_Point_HookShort", pick);
                        Vector3 wrenchGrip = Marker(t, "Grip_L_BOK", wrench), wrenchTip = Marker(t, "Use_Point_BOK", wrench);
                        var items = new List<Item>();
                        if (pick != null)
                        {
                            pick.SetParent(root.transform, true);
                            items.Add(Item.Make(pick, pickGrip, pickTip, Vector3.up));
                        }

                        if (wrench != null)
                        {
                            wrench.SetParent(root.transform, true);
                            // Its short leg is the working end: forward along the short leg, the long leg is what the finger presses.
                            var item = new Item { T = wrench, Scale = wrench.localScale };
                            item.Grip = wrench.InverseTransformPoint(wrenchGrip);
                            item.Tip = wrench.InverseTransformPoint(wrenchTip);
                            Vector3 bend = new Vector3(item.Grip.x, item.Grip.y, item.Tip.z);
                            item.Frame = Quaternion.LookRotation((item.Tip - bend).normalized, Vector3.up);
                            item.RestFrame = Quaternion.LookRotation((bend - item.Grip).normalized, (item.Tip - bend).normalized);
                            item.End = item.Tip;
                            items.Add(item);
                        }

                        instance.transform.SetParent(null, false);   // not counted as held renderers on its way out
                        Destroy(instance);
                        model.Items = items.ToArray();
                        break;
                    }
                    case ToolId.Crowbar:
                        // Held at the balance point (the bar's middle, Grip_L); the chisel is the working end.
                        model.Items = new[] { Item.Make(t, Marker(t, "Grip_L", null), Marker(t, "Use_Point", null), Vector3.up) };
                        break;
                    case ToolId.Drill:
                        // Carried by the handle on top (Grip_L), the drill hanging under it; forward is the spindle side.
                        model.Items = new[] { FromAxes(t, Marker(t, "Grip_L", null), Vector3.forward, Vector3.up) };
                        break;
                    default:
                        // Glass cutter by its rod behind the head, the cup forward; the cut disc is not on it yet.
                        foreach (Renderer r in t.GetComponentsInChildren<Renderer>(true))
                            if (r.transform.name.StartsWith("Cutter_Disc", StringComparison.Ordinal)) r.enabled = false;
                        model.Items = new[] { FromAxes(t, t.TransformPoint(RodGrip), Vector3.back, Vector3.up) };
                        break;
                }

                foreach (Item item in model.Items)
                {
                    foreach ((string name, Vector3 at) in marks)
                        if (!item.Marks.ContainsKey(name)) item.Marks.Add(name, item.T.InverseTransformPoint(at));
                    // The drill's bit and the cutter's cup: their Use_Point.
                    if ((id == ToolId.Drill || id == ToolId.GlassCutter) && item.Marks.TryGetValue("Use_Point", out Vector3 use)) item.End = use;
                }

                return model;
            }

            static readonly Vector3 RodGrip = new Vector3(0f, 0.03f, 0.175f);

            static Item FromAxes(Transform t, Vector3 gripWorld, Vector3 forward, Vector3 up)
            {
                var item = new Item { T = t, Scale = t.localScale };
                item.Grip = t.InverseTransformPoint(gripWorld);
                item.Tip = item.Grip + forward * 0.1f;
                item.End = item.Tip;
                item.Frame = item.RestFrame = Quaternion.LookRotation(forward, up);
                return item;
            }

            static Vector3 Marker(Transform root, string name, Transform fallback)
            {
                Transform m = GearPart.Find(root, name);
                return m != null ? m.position : fallback != null ? fallback.position : root.position;
            }

            // Camera space: x right, y up, z forward, metres from the eye.
            public void Pose(Matrix4x4 toView, FirstPersonController player, float w, float progress, float seconds,
                Vector3 pointWorld, Vector3 normalWorld, Vector3 sideWorld, Vector3 offset, Quaternion turn)
            {
                Vector3 point = toView.MultiplyPoint3x4(pointWorld);
                Vector3 n = toView.MultiplyVector(normalWorld).normalized;
                Vector3 frameSide = toView.MultiplyVector(sideWorld);
                // The right shoulder, body-fixed: the working end cannot be further than an arm from it.
                Vector3 shoulder = toView.MultiplyPoint3x4(player.transform.position + Vector3.up * 1.42f + player.transform.right * 0.19f);
                if (w > 0f && (point - shoulder).magnitude > Reach) point = shoulder + (point - shoulder).normalized * Reach;
                Vector3 camUp = toView.MultiplyVector(Vector3.up).normalized;
                float strokes = Mathf.Max(2f, seconds * 1.2f);
                float phase = progress * strokes * Mathf.PI * 2f;

                for (int i = 0; i < Items.Length; i++)
                {
                    Item item = Items[i];
                    Rest(i, out Vector3 at, out Vector3 dir, out Vector3 up);
                    item.Place(item.Grip, at, dir, up, out Vector3 restPos, out Quaternion restRot, true);
                    // The motion turns the tool about where it is held.
                    restRot = turn * restRot;
                    restPos = at + offset + turn * (restPos - at);

                    Vector3 pos = restPos;
                    Quaternion rot = restRot;
                    if (w > 0f && Work(i, point, n, frameSide, camUp, progress, phase, out Vector3 tip, out Vector3 wdir, out Vector3 wup))
                    {
                        item.Place(item.Tip, tip, wdir, wup, out Vector3 workPos, out Quaternion workRot);
                        pos = Vector3.Lerp(restPos, workPos, w);
                        rot = Quaternion.Slerp(restRot, workRot, w);
                    }

                    item.Set(pos, rot);
                }
            }

            public void Rest(int index, out Vector3 at, out Vector3 dir, out Vector3 up)
            {
                switch (Id)
                {
                    // Camera space at the view camera's own field of view (ViewFov). Lower right, clear of the slot strip
                    // (bottom centre), the prompt and the crosshair.
                    case ToolId.LockPick when index == 0:
                        // The hook between thumb and fingers like a pen, tip up and in.
                        at = new Vector3(0.135f, -0.13f, 0.3f); dir = new Vector3(-0.3f, 0.42f, 1f).normalized; up = new Vector3(0.3f, 1f, 0f);
                        return;
                    case ToolId.LockPick:
                        // The tension tool in the same fingers, long leg along the pick, short leg out to the left.
                        at = new Vector3(0.124f, -0.142f, 0.296f); dir = new Vector3(-0.26f, 0.38f, 1f).normalized; up = new Vector3(-1f, 0.3f, 0f);
                        return;
                    case ToolId.Crowbar:
                        // One hand at the balance point, the bar hanging at the side, the claw end up in the corner.
                        at = new Vector3(0.26f, -0.39f, 0.4f); dir = new Vector3(0.1f, -1f, 0.3f).normalized; up = new Vector3(-1f, 0f, -0.2f);
                        return;
                    case ToolId.Drill:
                        // 12 kg by the carry handle at the hip: the handle and the top of the motor at the bottom edge.
                        at = new Vector3(0.26f, -0.2f, 0.46f); dir = new Vector3(-0.25f, -0.05f, 1f).normalized; up = new Vector3(0.05f, 1f, 0.1f);
                        return;
                    default:
                        // By the rod behind the head, the cup forward.
                        at = new Vector3(0.185f, -0.15f, 0.32f); dir = new Vector3(-0.18f, 0.12f, 1f).normalized; up = new Vector3(0.05f, 1f, 0f);
                        return;
                }
            }

            // The working end on the lock: the pick in the keyway raking with the progress, the tension tool in the bottom
            // of the keyway turning a little; the crowbar's chisel in the latch gap, levering round it with the progress.
            public bool Work(int index, Vector3 point, Vector3 n, Vector3 frameSide, Vector3 camUp, float progress, float phase, out Vector3 tip, out Vector3 dir, out Vector3 up)
            {
                Vector3 into = -n;
                Vector3 across = Vector3.Cross(n, camUp).normalized;   // along the door, to the camera's right
                up = Vector3.Cross(across, n).normalized;
                switch (Id)
                {
                    case ToolId.LockPick when index == 0:
                    {
                        dir = (into * 1f - across * 0.22f + up * 0.12f).normalized;
                        Vector3 axis = Vector3.Cross(dir, up).normalized;
                        dir = Quaternion.AngleAxis(Mathf.Sin(phase) * 6f, axis) * dir;
                        tip = point + into * (0.018f + 0.004f * Mathf.Sin(phase * 2f));
                        return true;
                    }
                    case ToolId.LockPick:
                        dir = into;
                        tip = point + into * 0.006f - up * 0.0035f;
                        up = Quaternion.AngleAxis(-progress * 10f, into) * up;
                        return true;
                    case ToolId.Crowbar:
                    {
                        // Level at the lock, the chisel in the latch gap, the bar along the leaf toward the hinge (the side the
                        // player stands on, Batch11 review 7) and swung 30 degrees off the leaf in plan; levering pulls the
                        // handle out from the door, round the chisel, a further 20 degrees with the progress. A pane or
                        // hatch: the handle to the left.
                        Vector3 s = Vector3.ProjectOnPlane(frameSide, camUp);
                        s = s.sqrMagnitude > 1e-4f ? s.normalized : across;
                        Vector3 flatInto = Vector3.ProjectOnPlane(into, camUp).normalized;
                        float angle = (30f + progress * 20f) * Mathf.Deg2Rad;
                        dir = (flatInto * Mathf.Sin(angle) + s * Mathf.Cos(angle)).normalized;
                        tip = point + into * 0.012f;
                        up = camUp;
                        return true;
                    }
                }

                tip = point;
                dir = into;
                return false;
            }
        }
    }
}
