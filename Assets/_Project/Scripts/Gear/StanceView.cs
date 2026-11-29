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

        // Used when the arms carry no stance (no arms prefab): the rulings (TDD 8e.14.4).
        static readonly Dictionary<ToolId, ArmsStance> Ruled = new Dictionary<ToolId, ArmsStance>
        {
            [ToolId.LockPick] = new ArmsStance { crouched = true, eyeHeight = 0.975f, distance = 0.40f, aim = true },
            [ToolId.Crowbar] = new ArmsStance { eyeHeight = 1.65f, distance = 0.50f, side = 0.30f, sideRef = SideRef.Hinge, pitch = -30f },
            [ToolId.Drill] = new ArmsStance { eyeHeight = 1.65f, distance = 0.60f, side = 0.20f, sideRef = SideRef.Capstan, pitch = -20f },
            [ToolId.GlassCutter] = new ArmsStance { crouched = true, eyeHeight = 0.95f, distance = 0.40f, pitch = -30f },
        };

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

        ArmsStance StanceFor(ToolId id)
        {
            GearKit kit = GearKit.Instance;
            ArmsRig rig = kit != null && kit.arms != null ? kit.arms.GetComponent<ArmsRig>() : null;
            ArmsTool tool = rig != null ? rig.For(id) : null;
            return tool != null ? tool.stance : Ruled[id];
        }

        void LateUpdate()
        {
            Vector3 eye = pivot.position;
            Quaternion look = pivot.rotation;
            bool jumped = (eye - lastEye).sqrMagnitude > 1f || player.IsTraversing;
            lastEye = eye;

            bool found = Find(out Vector3 point, out Vector3 normal, out Vector3 side, out ToolId id);
            HasStance = !HeldGearView.Off && found;
            if (HasStance)
            {
                if (!holding)
                {
                    glanceYaw0 = player.Yaw;
                    glancePitch0 = player.Pitch;
                }

                Tool = id;
                Target = point;
                Pose(StanceFor(id), point, normal, side, eye, out Vector3 stanceEye, out Quaternion stanceRotation);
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
                if (Blocked && HasStance)
                {
                    Vector3 d = Target - at;
                    if (d.sqrMagnitude > 1e-4f) toward = Quaternion.LookRotation(d.normalized, Vector3.up);
                }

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
        bool Find(out Vector3 point, out Vector3 normal, out Vector3 side, out ToolId id)
        {
            point = normal = side = default;
            id = default;
            ToolDef tool = inventory.Equipped;
            if (!interactor.IsHolding || tool == null || player.HiddenIn != null || player.IsTraversing) return false;
            id = tool.id;
            if (id == ToolId.Drill)
            {
                if (gear == null || !gear.DrillShown) return false;
                point = gear.DrillMount.Point;
                normal = gear.DrillMount.Normal;
                side = DrillRig.Rotation(normal) * Vector3.right;   // the capstan's side (the knobs are at +x)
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
                Vector3 along = gap - keyway;
                side = (along - Vector3.Project(along, normal) - Vector3.Project(along, Vector3.up)).normalized;   // toward the latch-side frame
                return true;
            }

            if (!Physics.Raycast(eye, pivot.forward, out RaycastHit hit, interactor.range, interactor.mask, QueryTriggerInteraction.Collide)) return false;
            point = hit.point;
            normal = hit.normal;
            return true;
        }

        // The stance pose in the world: eye over the floor under it, off the face along its normal, along the face by the
        // side offset, facing the target in plan, pitched as the stance says or aimed at the target; then moved toward
        // the real eye until it has clearance.
        void Pose(ArmsStance stance, Vector3 point, Vector3 normal, Vector3 side, Vector3 realEye, out Vector3 eye, out Quaternion rotation)
        {
            Vector3 flat = Vector3.ProjectOnPlane(normal, Vector3.up);
            flat = flat.sqrMagnitude > 1e-4f ? flat.normalized : Vector3.ProjectOnPlane(realEye - point, Vector3.up).normalized;
            Vector3 along = Vector3.ProjectOnPlane(side, Vector3.up);
            along = along.sqrMagnitude > 1e-4f ? along.normalized : Vector3.zero;
            float sign = stance.sideRef == SideRef.Hinge ? -1f : stance.sideRef == SideRef.Capstan ? 1f : 0f;
            eye = point + flat * stance.distance + along * (sign * stance.side);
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
            Quaternion yaw = Quaternion.LookRotation(toward.normalized, Vector3.up);
            // Aimed at the target when the stance says so, or when the stance had to move for clearance (its pitch was
            // meant for a view from the stance itself).
            float pitch = stance.aim || Clamped ? Mathf.Atan2(eye.y - point.y, toward.magnitude) * Mathf.Rad2Deg : -stance.pitch;
            rotation = yaw * Quaternion.Euler(pitch, 0f, 0f);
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
