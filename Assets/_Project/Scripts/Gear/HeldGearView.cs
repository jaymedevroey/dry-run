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

        // The tool drawn in the hands this frame (null: empty hands, or it is in the world rig).
        public ToolId? InHands => shown != null && shown.Root.activeSelf ? shown.Id : (ToolId?)null;
        public float Raised => raised;
        public float Work => work;
        public bool HandedOver => handedOver;
        public Camera ViewCamera => viewCamera;
        public Transform Rig => rig;
        public IReadOnlyList<Renderer> Renderers => renderers;
        public Transform Part(ToolId id, int index) => models.TryGetValue(id, out Model m) && index < m.Items.Length ? m.Items[index].T : null;
        // The working end of a held part in world space (the pick's tip, the tension tool's short leg, the crowbar's chisel).
        public Vector3 WorkingEnd(ToolId id, int index)
        {
            Item item = models.TryGetValue(id, out Model m) && index < m.Items.Length ? m.Items[index] : null;
            return item != null ? item.T.TransformPoint(item.Tip) : Vector3.zero;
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
        }

        void OnDestroy()
        {
            ClearLightBits();
            if (worldData != null && viewCamera != null) worldData.cameraStack?.Remove(viewCamera);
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

            // The drill and the cutter go to the world rig the presenter shows, in the same frame, and come back with it.
            bool inWorld = world != null && world.enabled && (shown.Id == ToolId.Drill && world.DrillShown || shown.Id == ToolId.GlassCutter && world.CutterShown);
            if (inWorld) handedOver = true;
            else if (handedOver)
            {
                handedOver = false;
                raised = Mathf.Max(raised, ReturnRaise);
            }

            bool drawn = !handedOver && (raised > 0f || shown == wanted);
            if (shown.Root.activeSelf != drawn) shown.Root.SetActive(drawn);
            SetView(drawn);
            if (!drawn) return;

            Pose(dt);
            UpdateLights();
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
            // Post once, on the last camera of the stack (URP camera stacking): the overlay while it draws.
            if (on)
            {
                baseHadPost = worldData.renderPostProcessing;
                worldData.renderPostProcessing = false;
                viewData.renderPostProcessing = baseHadPost;
                // an overlay camera cannot run TAA (it has no history of its own): SMAA on the stack's final image
                viewData.antialiasing = worldData.antialiasing == AntialiasingMode.TemporalAntiAliasing
                    ? AntialiasingMode.SubpixelMorphologicalAntiAliasing : worldData.antialiasing;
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
            shown = null;
            handedOver = false;
            raised = work = 0f;
            SetView(false);
        }

        // Every camera but the view camera is refused the held renderers (snapshot tools, test cameras, reflection probes).
        void OnBeginCamera(ScriptableRenderContext context, Camera camera)
        {
            bool mine = camera == viewCamera;
            if (mine == !forcedOff) return;
            forcedOff = !mine;
            foreach (Renderer r in renderers)
                if (r != null) r.forceRenderingOff = forcedOff;
        }

        // ---- Lights that reach the eye ----

        void UpdateLights()
        {
            if (lights == null) lights = new List<Light>(FindObjectsByType<Light>(FindObjectsInactive.Include));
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

        void Pose(float dt)
        {
            Transform cam = worldCamera.transform;

            // Work: the hold the Interactor keeps, on a target this tool reaches with its working end.
            bool holding = interactor.IsHolding && (shown.Id == ToolId.LockPick || shown.Id == ToolId.Crowbar);
            Vector3 point = default, normal = default;
            Vector3 frame = default;
            bool target = holding && WorkPoint(shown.Id, cam, out point, out normal, out frame);
            work = Mathf.MoveTowards(work, target ? 1f : 0f, dt / (target ? 0.22f : 0.18f));
            if (target) { lastPoint = point; lastNormal = normal; lastSide = frame; }
            float w = Smooth(work);
            viewCamera.fieldOfView = Mathf.Lerp(ViewFov, worldCamera.fieldOfView, w);

            // Movement, read from the controller: the step phase is its own footstep stride.
            Vector3 velocity = body.velocity;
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

            // Out of the way: right against a wall, or at a keypad.
            float wall = 0f;
            if (Physics.SphereCast(cam.position, 0.07f, cam.forward, out RaycastHit hit, 0.6f, WorldMask, QueryTriggerInteraction.Ignore))
                wall = Mathf.InverseLerp(0.5f, 0.2f, hit.distance);
            lowerWall = Mathf.MoveTowards(lowerWall, wall, dt * 4f);
            lowerPad = Mathf.MoveTowards(lowerPad, interactor.Current is Keypad ? 1f : 0f, dt * 4f);

            float down = Mathf.Max(1f - Smooth(raised), Mathf.Max(lowerWall, lowerPad) * 0.85f * (1f - w));
            float idle = 1f - w;
            float motion = Motion ? idle : 0f;

            // Bob on the real step: lowest as a foot lands (phase 0), alternating sideways.
            float dip = Mathf.Cos(Mathf.PI * stepPhase);
            float side = Mathf.Sin(Mathf.PI * (stepPhase + (stepCount & 1)));
            float bobAmount = moving * motion * (1f - crouch * 0.5f) * (1f + sprint * 0.8f);
            var offset = new Vector3(side * 0.006f, -dip * dip * 0.008f, 0f) * bobAmount;
            offset += new Vector3(-sway.x * 0.0005f, -sway.y * 0.0005f, 0f) * motion;
            offset += new Vector3(0.025f, -0.06f, -0.03f) * sprint * motion;
            offset += new Vector3(-0.012f, -0.025f, -0.035f) * crouch * motion;
            offset += new Vector3(0.08f, -0.34f, -0.06f) * down;   // down and out to the right, past the slot strip
            Quaternion turn = Quaternion.Euler(down * 32f + sprint * 16f * motion - sway.y * 0.05f * motion, -sway.x * 0.08f * motion, -sprint * 12f * motion + side * bobAmount * 1.2f);

            float progress = interactor.IsHolding ? interactor.HoldProgress : 0f;
            float seconds = 0f;
            if (holding && interactor.Current is Component c && c.GetComponentInParent<Lock>() is Lock l) seconds = l.SecondsWith(inventory.Equipped);
            if (seconds <= 0f && inventory.Equipped != null) seconds = inventory.Equipped.glazingSeconds;
            shown.Pose(cam, player, w, progress, seconds, lastPoint, lastNormal, lastSide, offset, turn);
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

        static float Smooth(float t) => t * t * (3f - 2f * t);

        // ---- One held tool: its parts, where each is held, and its poses ----

        sealed class Item
        {
            public Transform T;
            public Vector3 Grip, Tip;           // in the item's own space: where the hand holds it, its working end
            public Quaternion Frame;            // the item's own axes: forward from grip to tip, up
            public Quaternion RestFrame;        // the axes it is carried by (the tension tool: its long leg)
            public Vector3 Scale;

            public static Item Make(Transform t, Vector3 gripWorld, Vector3 tipWorld, Vector3 upLocal)
            {
                var item = new Item { T = t, Scale = t.localScale };
                item.Grip = t.InverseTransformPoint(gripWorld);
                item.Tip = t.InverseTransformPoint(tipWorld);
                item.Frame = item.RestFrame = Quaternion.LookRotation(Vector3.Scale(item.Tip - item.Grip, t.localScale).normalized, upLocal);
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

            public static Model Build(ToolId id, GameObject root, GameObject instance)
            {
                var model = new Model { Id = id, Root = root };
                Transform t = instance.transform;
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

                return model;
            }

            static readonly Vector3 RodGrip = new Vector3(0f, 0.03f, 0.175f);

            static Item FromAxes(Transform t, Vector3 gripWorld, Vector3 forward, Vector3 up)
            {
                var item = new Item { T = t, Scale = t.localScale };
                item.Grip = t.InverseTransformPoint(gripWorld);
                item.Tip = item.Grip + forward * 0.1f;
                item.Frame = item.RestFrame = Quaternion.LookRotation(forward, up);
                return item;
            }

            static Vector3 Marker(Transform root, string name, Transform fallback)
            {
                Transform m = GearPart.Find(root, name);
                return m != null ? m.position : fallback != null ? fallback.position : root.position;
            }

            // Camera space: x right, y up, z forward, metres from the eye.
            public void Pose(Transform cam, FirstPersonController player, float w, float progress, float seconds,
                Vector3 pointWorld, Vector3 normalWorld, Vector3 sideWorld, Vector3 offset, Quaternion turn)
            {
                Vector3 point = cam.InverseTransformPoint(pointWorld);
                Vector3 n = cam.InverseTransformDirection(normalWorld);
                Vector3 frameSide = cam.InverseTransformDirection(sideWorld);
                // The right shoulder, body-fixed: the working end cannot be further than an arm from it.
                Vector3 shoulder = cam.InverseTransformPoint(player.transform.position + Vector3.up * 1.42f + player.transform.right * 0.19f);
                if (w > 0f && (point - shoulder).magnitude > Reach) point = shoulder + (point - shoulder).normalized * Reach;
                Vector3 camUp = cam.InverseTransformDirection(Vector3.up);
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

            void Rest(int index, out Vector3 at, out Vector3 dir, out Vector3 up)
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
            bool Work(int index, Vector3 point, Vector3 n, Vector3 frameSide, Vector3 camUp, float progress, float phase, out Vector3 tip, out Vector3 dir, out Vector3 up)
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
                        // Level at the lock, the chisel in the latch gap, the bar along the face on the frame's side and swung
                        // 30 degrees off the leaf in plan (Batch08 in-use set #1); levering pulls the handle out from the
                        // door, round the chisel, a further 20 degrees with the progress. A pane or hatch: the right side.
                        Vector3 s = Vector3.ProjectOnPlane(frameSide, camUp);
                        s = s.sqrMagnitude > 1e-4f ? s.normalized : across;
                        Vector3 flatInto = Vector3.ProjectOnPlane(into, camUp).normalized;
                        float angle = (30f + progress * 20f) * Mathf.Deg2Rad;
                        dir = (flatInto * Mathf.Sin(angle) - s * Mathf.Cos(angle)).normalized;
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
