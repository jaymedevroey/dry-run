using System.Collections;
using System.Collections.Generic;
using DryRun.Heist;
using UnityEngine;

namespace DryRun.Player
{
    [RequireComponent(typeof(CharacterController))]
    // Moves before every watcher looks (guard, cameras, civilians), so each sees this frame's position whatever the
    // scene's object order is.
    [DefaultExecutionOrder(-50)]
    public sealed class FirstPersonController : MonoBehaviour
    {
        public Transform cameraPivot;
        public float walkSpeed = 3.2f;
        public float sprintSpeed = 5.5f;
        public float crouchSpeed = 1.6f;
        public float standHeight = 1.8f;
        public float crouchHeight = 1.1f;
        public float standEye = 1.65f;
        public float crouchEye = 0.95f;
        public float lookSensitivity = 0.12f;
        public float gravity = -20f;

        public IInputSource InputSource { get; set; }
        public InputFrame LastInput { get; private set; }
        public bool IsCrouching { get; private set; }
        public bool IsTraversing { get; private set; }
        // In a hiding spot's own posture (HidingSpot.NeedsPose): held there until interact crawls him out.
        public HidingSpot HiddenIn { get; private set; }
        public float crawlSpeed = 1f;
        public bool Frozen { get; set; }
        // Developer admin flight (AdminMode): the capsule is off and AdminMode moves the body; no walking, crouching or
        // footsteps while it lasts.
        public bool Flying
        {
            get => flying;
            set
            {
                if (flying == value) return;
                flying = value;
                verticalVelocity = 0f;
                if (!IsTraversing) controller.enabled = !value;
            }
        }
        public bool IsGrounded => controller.enabled && controller.isGrounded;
        public float Yaw { get; private set; }
        public float Pitch { get; private set; }
        public Vector3 EyePosition => cameraPivot.position;
        // How far through the current footstep the player is, 0..1 (the stride Footsteps measures); read by the held view.
        public float StridePhase => Mathf.Clamp01(stride / 1.6f);

        CharacterController controller;
        Inventory inventory;
        readonly Collider[] overlaps = new Collider[8];
        float verticalVelocity;
        float eyeHeight;
        float eyeOverride = -1f;
        bool wasGrounded;
        bool flying;
        float stride;

        void Awake()
        {
            controller = GetComponent<CharacterController>();
            inventory = GetComponent<Inventory>();
            Yaw = transform.eulerAngles.y;
            eyeHeight = standEye;
            ApplyHeight(standHeight);
            SetLook(Yaw, 0f);
        }

        void Start()
        {
            if (InputSource != null) return;
            InputSource = new KeyboardMouseInput();
            KeyboardMouseInput.SetCursorLocked(true);
        }

        void Update()
        {
            var input = InputSource.Read();
            LastInput = input;
            if (Frozen) return;
            SetLook(Yaw + input.look.x * lookSensitivity, Pitch - input.look.y * lookSensitivity);

            if (HiddenIn != null && !IsTraversing)
            {
                if (input.interact) StartCoroutine(Crawl(HiddenIn, false));
                UpdateEye();
                return;
            }

            if (!IsTraversing && !flying)
            {
                UpdateCrouch(input.crouch);
                Move(input.move, input.sprint);
            }

            UpdateEye();
        }

        public void SetLook(float yaw, float pitch)
        {
            Yaw = yaw;
            Pitch = Mathf.Clamp(pitch, -85f, 85f);
            transform.rotation = Quaternion.Euler(0f, Yaw, 0f);
            cameraPivot.localRotation = Quaternion.Euler(Pitch, 0f, 0f);
        }

        public void Teleport(Vector3 position, float yaw)
        {
            if (HiddenIn != null)
            {
                HiddenIn = null;
                eyeOverride = -1f;
                ApplyHeight(IsCrouching ? crouchHeight : standHeight);
            }

            controller.enabled = false;
            transform.position = position;
            controller.enabled = !flying;
            verticalVelocity = 0f;
            SetLook(yaw, 0f);
        }

        public void StartTraversal(IReadOnlyList<Vector3> path, float speed, float eye, float delay)
        {
            if (IsTraversing) return;
            StartCoroutine(Traverse(path, speed, eye, delay));
        }

        IEnumerator Traverse(IReadOnlyList<Vector3> path, float speed, float eye, float delay)
        {
            IsTraversing = true;
            controller.enabled = false;
            if (delay > 0f) yield return new WaitForSeconds(delay);
            eyeOverride = eye;

            for (int i = 0; i < path.Count; i++)
            {
                while ((transform.position - path[i]).sqrMagnitude > 1e-6f)
                {
                    transform.position = Vector3.MoveTowards(transform.position, path[i], speed * Time.deltaTime);
                    yield return null;
                }
            }

            eyeOverride = -1f;
            verticalVelocity = 0f;
            controller.enabled = !flying;
            IsTraversing = false;
        }

        // Crawls from the opening into a low hiding spot and stays there in its posture: the capsule and the eye under
        // the spot's clearance, crouching, no movement.
        public void HideIn(HidingSpot spot)
        {
            if (IsTraversing || HiddenIn != null || spot == null || !spot.NeedsPose) return;
            StartCoroutine(Crawl(spot, true));
        }

        IEnumerator Crawl(HidingSpot spot, bool into)
        {
            IsTraversing = true;
            controller.enabled = false;
            float floor = transform.position.y;
            Vector3 opening = new Vector3(spot.opening.x, floor, spot.opening.z);
            Vector3 inside = spot.Inside;
            inside.y = floor;
            float posture = spot.clearance - 0.04f;
            IsCrouching = true;
            if (into) eyeOverride = posture - 0.08f;

            foreach (Vector3 point in into ? new[] { opening, inside } : new[] { opening })
                while ((transform.position - point).sqrMagnitude > 1e-6f)
                {
                    transform.position = Vector3.MoveTowards(transform.position, point, crawlSpeed * Time.deltaTime);
                    yield return null;
                }

            if (into)
            {
                ApplyHeight(posture);
                HiddenIn = spot;
            }
            else
            {
                ApplyHeight(crouchHeight);
                HiddenIn = null;
                eyeOverride = -1f;
            }

            verticalVelocity = 0f;
            controller.enabled = !flying;
            IsTraversing = false;
        }

        void UpdateCrouch(bool wantCrouch)
        {
            if (!wantCrouch && IsCrouching && !CanStand()) wantCrouch = true;
            if (wantCrouch == IsCrouching) return;
            IsCrouching = wantCrouch;
            ApplyHeight(IsCrouching ? crouchHeight : standHeight);
        }

        void ApplyHeight(float height)
        {
            controller.height = height;
            controller.center = new Vector3(0f, height * 0.5f, 0f);
        }

        bool CanStand()
        {
            float radius = controller.radius - 0.02f;
            Vector3 bottom = transform.position + Vector3.up * (controller.radius + 0.02f);
            Vector3 top = transform.position + Vector3.up * (standHeight - controller.radius);
            int count = Physics.OverlapCapsuleNonAlloc(bottom, top, radius, overlaps, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
                if (!overlaps[i].transform.IsChildOf(transform)) return false;
            return true;
        }

        void Move(Vector2 move, bool sprint)
        {
            Vector3 wish = Vector3.ClampMagnitude(transform.right * move.x + transform.forward * move.y, 1f);
            bool sprinting = !IsCrouching && sprint && move.y > 0f;
            float speed = IsCrouching ? crouchSpeed : sprinting ? sprintSpeed : walkSpeed;
            if (inventory != null) speed *= inventory.SpeedMultiplier;

            // Constant downward push while grounded keeps the capsule glued to ramps and stairs.
            if (controller.isGrounded) verticalVelocity = -sprintSpeed * 1.2f;
            else if (wasGrounded && verticalVelocity < 0f) verticalVelocity = 0f;
            verticalVelocity += gravity * Time.deltaTime;

            wasGrounded = controller.isGrounded;
            controller.Move((wish * speed + Vector3.up * verticalVelocity) * Time.deltaTime);
            Footsteps(sprinting);
        }

        // Crouching is silent unless loaded. Walking is heard nearby, sprinting through most of a building.
        // Every unit of load adds to the stride radius (GDD 8).
        void Footsteps(bool sprinting)
        {
            float bonus = inventory != null ? inventory.StrideNoiseBonus : 0f;
            if (!controller.isGrounded || (IsCrouching && bonus <= 0f)) return;
            Vector3 velocity = controller.velocity;
            velocity.y = 0f;
            stride += velocity.magnitude * Time.deltaTime;
            if (stride < 1.6f) return;
            stride = 0f;
            float baseRadius = IsCrouching ? 0f : sprinting ? 9f : 3.5f;
            Noise.Emit(new NoiseEvent(transform.position, baseRadius + bonus, NoiseSource.Footstep, this, true));
        }

        void UpdateEye()
        {
            float target = eyeOverride > 0f ? eyeOverride : IsCrouching ? crouchEye : standEye;
            eyeHeight = Mathf.MoveTowards(eyeHeight, target, 4f * Time.deltaTime);
            cameraPivot.localPosition = new Vector3(0f, eyeHeight, 0f);
        }
    }
}
