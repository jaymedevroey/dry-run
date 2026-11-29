using System.Collections.Generic;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;
using UnityEngine.Rendering;

namespace DryRun.Gear
{
    // The stance camera (TDD 8e.14.6): for the length of a hold the view goes to the tool's stance at the target (eye
    // height, distance off the face, side offset, pitch: ArmsRig data from metrics.json, else the rulings) and comes back
    // when the hold ends, however it ends. It moves the view only: the camera pivot is set to the stance pose for the
    // rendering of a frame (RenderPipelineManager.beginContextRendering) and put back after it (endContextRendering).
    // Everything else, the body, its capsule, EyePosition, the Interactor's ray, the guards' and cameras' Sight, noise,
    // reads the real pose at every other moment, so the game plays exactly as without it (-no-held-gear proves it).
    // Look: the aim keeps reading the mouse (looking off the target ends the hold, as before); the view adds half of the
    // aim's turn since the hold began, clamped, so a glance reads without leaving the stance.
    [PlayerPart(705), DefaultExecutionOrder(25)]
    public sealed class StanceView : MonoBehaviour
    {
        public const float InSeconds = 0.30f, OutSeconds = 0.25f;
        public const float Clearance = 0.12f;            // sphere radius kept free round the view and along its path
        public const float GlanceShare = 0.5f, GlanceYaw = 10f, GlancePitch = 8f;

        public const int AimSteps = 8;                   // yaw and pitch corrections toward the work target's pixel
        public const float ScreenWidth = 1920f, ScreenHeight = 1080f;   // the pixel space of work_target.screen_px

        FirstPersonController player;
        Interactor interactor;
        Inventory inventory;
        GearPresenter gear;
        Transform pivot;
        float weight, glanceYaw0, glancePitch0;
        bool holding, applied;
        Vector3 savedPosition, lastEye;
        Quaternion savedRotation;

        public float Weight => weight;                       // 0 at the real eye, 1 at the stance (eased)
        public bool HasStance { get; private set; }          // a hold with a stance runs this frame
        public ToolId? Tool { get; private set; }            // whose stance
        public Vector3 StanceEye { get; private set; }       // the stance, where the view goes (world)
        public Quaternion StanceRotation { get; private set; }
        public Vector3 Target { get; private set; }          // the point the stance is taken from
        public Vector3 ViewPosition { get; private set; }    // the pose the camera renders from this frame
        public Quaternion ViewRotation { get; private set; }
        public bool Clamped { get; private set; }            // the stance was moved for clearance
        // Ruling W: the pixel (1920 x 1080, y down) the world's work point is turned onto, and how far from it the world
        // camera projects the point at the stance (pixels of that space), after the aim.
        public Vector2 TargetPixel { get; private set; }
        public float AimErrorPx { get; private set; }
        public int Renders { get; private set; }             // frames rendered from a moved view (tests)

        public static StanceView Of(FirstPersonController by) => by != null ? by.GetComponent<StanceView>() : null;

        void Awake()
        {
            player = GetComponent<FirstPersonController>();
            interactor = GetComponent<Interactor>();
            inventory = GetComponent<Inventory>();
            gear = GetComponent<GearPresenter>();
            pivot = player != null ? player.cameraPivot : null;
            if (player == null || interactor == null || inventory == null || pivot == null) enabled = false;
        }

        void OnEnable()
        {
            RenderPipelineManager.beginContextRendering += OnBegin;
            RenderPipelineManager.endContextRendering += OnEnd;
        }

        void OnDisable()
        {
            RenderPipelineManager.beginContextRendering -= OnBegin;
            RenderPipelineManager.endContextRendering -= OnEnd;
            Restore();
            weight = 0f;
        }

        // The tool's work data (stance hint, target pixel); null without the arms: no stance (the floating tools of the
        // held view have none).
        static ArmsTool DataFor(ToolId id)
        {
            GearKit kit = GearKit.Instance;
            ArmsRig rig = kit != null && kit.arms != null ? kit.arms.GetComponent<ArmsRig>() : null;
            ArmsTool tool = rig != null && rig.Complete ? rig.For(id) : null;
            return tool;
        }

        void LateUpdate()
        {
            Vector3 eye = pivot.position;
            Quaternion look = pivot.rotation;
            bool jumped = (eye - lastEye).sqrMagnitude > 1f || player.IsTraversing;
            lastEye = eye;

            bool found = Find(out Vector3 point, out Vector3 normal, out ToolId id);
            ArmsTool data = found ? DataFor(id) : null;
            HasStance = !HeldGearView.Off && found && data != null;
            if (HasStance)
            {
                if (!holding)
                {
                    glanceYaw0 = player.Yaw;
                    glancePitch0 = player.Pitch;
                }

                Tool = id;
                Target = point;
                TargetPixel = data.workPixel;
                Pose(data.stance, point, normal, eye, out Vector3 stanceEye, out Quaternion stanceRotation);
                float yaw = Mathf.Clamp(Mathf.DeltaAngle(glanceYaw0, player.Yaw) * GlanceShare, -GlanceYaw, GlanceYaw);
                float pitch = Mathf.Clamp((player.Pitch - glancePitch0) * GlanceShare, -GlancePitch, GlancePitch);
                StanceEye = stanceEye;
                StanceRotation = Quaternion.AngleAxis(yaw, Vector3.up) * stanceRotation * Quaternion.Euler(pitch, 0f, 0f);
            }
            else Tool = null;

            holding = HasStance;
            if (jumped) weight = 0f;
            else weight = Mathf.MoveTowards(weight, HasStance ? 1f : 0f, Time.deltaTime / (HasStance ? InSeconds : OutSeconds));
            float s = weight * weight * (3f - 2f * weight);
            ViewPosition = eye;
            ViewRotation = look;
            Blocked = false;
            if (s > 0f)
            {
                // The path from the real eye: across at eye height, then up or down to the stance (into a light well over
                // its edge), never through a wall; where it is stopped the view aims at the target from there.
                Vector3 corner = new Vector3(StanceEye.x, eye.y, StanceEye.z);
                float first = (corner - eye).magnitude, second = (StanceEye - corner).magnitude;
                float travel = s * (first + second);
                Vector3 at = Leg(eye, corner, Mathf.Min(travel, first));
                if (!Blocked && travel > first) at = Leg(corner, StanceEye, travel - first);
                ViewPosition = at;
                Quaternion toward = StanceRotation;
                // Stopped short: turned from there until the work point is on its pixel.
                if (Blocked && HasStance) toward = Aim(at, Target, StanceRotation, TargetPixel, out float _);

                ViewRotation = Quaternion.Slerp(look, toward, s);
            }
        }

        // Moves along a leg of the path by a distance, stopped short of the first thing in the way.
        Vector3 Leg(Vector3 from, Vector3 to, float distance)
        {
            Vector3 path = to - from;
            float length = path.magnitude;
            if (length < 1e-4f || distance <= 0f) return from;
            Vector3 dir = path / length;
            distance = Mathf.Min(distance, length);
            if (Physics.SphereCast(from, Clearance * 0.5f, dir, out RaycastHit hit, distance, Mask, QueryTriggerInteraction.Ignore))
            {
                Blocked = true;
                return from + dir * Mathf.Max(0f, hit.distance - 0.01f);
            }

            return from + dir * distance;
        }

        public bool Blocked { get; private set; }              // the path to the stance was stopped by geometry

        // The hold this frame and its target: the lock's keyway or latch gap on a door, the drill point on the safe, the cut
        // centre on the pane; else the point the aim hits on what is worked (a hatch, a pane forced with the bar).
        bool Find(out Vector3 point, out Vector3 normal, out ToolId id)
        {
            point = normal = default;
            id = default;
            ToolDef tool = inventory.Equipped;
            if (!interactor.IsHolding || tool == null || player.HiddenIn != null || player.IsTraversing) return false;
            id = tool.id;
            if (id == ToolId.Drill)
            {
                if (gear == null || !gear.DrillShown) return false;
                point = gear.DrillMount.Point;
                normal = gear.DrillMount.Normal;
                return true;
            }

            if (id == ToolId.GlassCutter)
            {
                if (gear == null || !gear.CutterShown) return false;
                point = gear.CutMount.Point;
                normal = gear.CutMount.Normal;
                return true;
            }

            Vector3 eye = pivot.position;
            if (interactor.Current is Door door && !door.IsOpen && HeldGearView.DoorPoints(door, eye, out Vector3 keyway, out Vector3 gap, out normal))
            {
                point = id == ToolId.LockPick ? keyway : gap;
                return true;
            }

            if (!Physics.Raycast(eye, pivot.forward, out RaycastHit hit, interactor.range, interactor.mask, QueryTriggerInteraction.Collide)) return false;
            point = hit.point;
            normal = hit.normal;
            return true;
        }

        // The stance pose in the world (ruling W, TDD 8e.14.6): the hint's eye over the floor under it, off the face along
        // its normal, along the face by the side offset (positive: right of the work point seen facing the surface), moved
        // toward the real eye until it has clearance; then turned, from the hint's pitch, until the world camera projects
        // the work point on the work target's pixel.
        void Pose(ArmsStance stance, Vector3 point, Vector3 normal, Vector3 realEye, out Vector3 eye, out Quaternion rotation)
        {
            Vector3 flat = Vector3.ProjectOnPlane(normal, Vector3.up);
            flat = flat.sqrMagnitude > 1e-4f ? flat.normalized : Vector3.ProjectOnPlane(realEye - point, Vector3.up).normalized;
            Vector3 right = Vector3.Cross(Vector3.up, -flat);
            eye = point + flat * stance.distance + right * stance.side;
            // Over the floor under the stance (the light well's floor at the basement pane), else the player's own.
            float floor = player.transform.position.y;
            if (Physics.Raycast(new Vector3(eye.x, point.y + 0.3f, eye.z), Vector3.down, out RaycastHit ground, 3f, Mask, QueryTriggerInteraction.Ignore))
                floor = ground.point.y;
            eye.y = floor + stance.eyeHeight;
            Clamped = false;
            for (int i = 0; i < 10 && Physics.CheckSphere(eye, Clearance, Mask, QueryTriggerInteraction.Ignore); i++)
            {
                eye = Vector3.Lerp(eye, realEye, 0.2f);
                Clamped = true;
            }

            Vector3 toward = Vector3.ProjectOnPlane(point - eye, Vector3.up);
            if (toward.sqrMagnitude < 1e-6f) toward = -flat;
            Quaternion start = Quaternion.LookRotation(toward.normalized, Vector3.up) * Quaternion.Euler(-stance.pitch, 0f, 0f);
            rotation = Aim(eye, point, start, TargetPixel, out float error);
            AimErrorPx = error;
        }

        // Yaw and pitch (no roll) from a start until the world camera at eye projects point on pixel (1920 x 1080, y down),
        // a few corrections of the angle between where the point is and where the pixel's ray is. error: pixels left.
        public Quaternion Aim(Vector3 eye, Vector3 point, Quaternion start, Vector2 pixel, out float error)
        {
            Camera cam = pivot.GetComponent<Camera>();
            float tanV = Mathf.Tan((cam != null ? cam.fieldOfView : 75f) * 0.5f * Mathf.Deg2Rad);
            float aspect = ScreenWidth / ScreenHeight;
            float wantX = Mathf.Atan((pixel.x / (ScreenWidth * 0.5f) - 1f) * tanV * aspect) * Mathf.Rad2Deg;
            float wantY = Mathf.Atan(-(pixel.y / (ScreenHeight * 0.5f) - 1f) * tanV) * Mathf.Rad2Deg;
            Vector3 e = start.eulerAngles;
            float yaw = e.y, pitch = Mathf.DeltaAngle(0f, e.x);
            Quaternion r = start;
            for (int i = 0; i < AimSteps; i++)
            {
                r = Quaternion.Euler(pitch, yaw, 0f);
                Vector3 local = Quaternion.Inverse(r) * (point - eye);
                if (local.z <= 1e-4f) break;
                float haveX = Mathf.Atan2(local.x, local.z) * Mathf.Rad2Deg;
                float haveY = Mathf.Atan2(local.y, new Vector2(local.x, local.z).magnitude) * Mathf.Rad2Deg;
                yaw += haveX - wantX;
                pitch = Mathf.Clamp(pitch - (haveY - wantY), -85f, 85f);
            }

            r = Quaternion.Euler(pitch, yaw, 0f);
            error = Mathf.Abs(Pixel(r, eye, point, tanV, aspect).x) > 1e6f ? float.PositiveInfinity : (Pixel(r, eye, point, tanV, aspect) - pixel).magnitude;
            return r;
        }

        // Where a camera at eye turned by r draws point, in the 1920 x 1080 pixel space (y down).
        public static Vector2 Pixel(Quaternion r, Vector3 eye, Vector3 point, float tanV, float aspect)
        {
            Vector3 local = Quaternion.Inverse(r) * (point - eye);
            if (local.z <= 1e-4f) return new Vector2(float.MaxValue, float.MaxValue);
            float x = local.x / local.z / (tanV * aspect), y = local.y / local.z / tanV;
            return new Vector2((x + 1f) * ScreenWidth * 0.5f, (1f - y) * ScreenHeight * 0.5f);
        }

        static int Mask => ~((1 << PlayerFactory.PlayerLayer) | (1 << HeldGearView.Layer));

        void OnBegin(ScriptableRenderContext context, List<Camera> cameras)
        {
            if (applied || weight <= 0f || pivot == null) return;
            savedPosition = pivot.localPosition;
            savedRotation = pivot.localRotation;
            pivot.SetPositionAndRotation(ViewPosition, ViewRotation);
            applied = true;
            Renders++;
        }

        void OnEnd(ScriptableRenderContext context, List<Camera> cameras) => Restore();

        void Restore()
        {
            if (!applied || pivot == null) return;
            pivot.localPosition = savedPosition;
            pivot.localRotation = savedRotation;
            applied = false;
        }
    }
}
