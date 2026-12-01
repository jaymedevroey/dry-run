using System.Collections;
using DryRun.UI;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;

namespace DryRun.Player
{
    // The keys and the body of the developer admin mode (Admin), editor and development builds only. F1 switches the
    // mode; F4 switches flight and takes the mode with it: Space up, crouch down, sprint fast. In a level with a mission
    // F2 loads the other phase, day or night, and puts the player back where he stood (L1Walk). One object for the whole
    // run, made at start-up; the label exists only while the mode is on, so a normal run has no trace of it.
    [DefaultExecutionOrder(-40)]   // after the controller read this frame's input (-50), before anything looks at him
    public sealed class AdminMode : MonoBehaviour
    {
        public const float FlySpeed = 6f, FastFlySpeed = 20f;

        public static AdminMode Instance { get; private set; }

        static bool hasPose;
        static Vector3 posePosition;
        static float poseYaw, posePitch;

        FirstPersonController player;
        UIDocument document;
        Label label;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Make()
        {
            hasPose = false;
            if (!Admin.Available || Instance != null) return;
            new GameObject("Admin Mode").AddComponent<AdminMode>();
        }

        void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }

            Instance = this;
            DontDestroyOnLoad(gameObject);
        }

        void OnEnable() => SceneManager.sceneLoaded += Loaded;

        void OnDisable() => SceneManager.sceneLoaded -= Loaded;

        void OnDestroy()
        {
            if (Instance == this) Instance = null;
        }

        void Update()
        {
            Keyboard keyboard = Keyboard.current;
            if (keyboard != null)
            {
                if (keyboard.f1Key.wasPressedThisFrame) Admin.Set(!Admin.On, false);
                if (keyboard.f4Key.wasPressedThisFrame) Admin.Set(true, !Admin.Fly);
            }

            ShowLabel();
            if (player == null) player = FindAnyObjectByType<FirstPersonController>();
            if (player == null) return;
            player.Flying = Admin.Fly;
            if (Admin.Fly) FlyStep(keyboard);
        }

        // Where he looks, at walking pace or fast; a screen that froze him, a climb and a hiding spot keep him.
        void FlyStep(Keyboard keyboard)
        {
            if (player.Frozen || player.IsTraversing || player.HiddenIn != null) return;
            InputFrame input = player.LastInput;
            float lift = (keyboard != null && keyboard.spaceKey.isPressed ? 1f : 0f) - (input.crouch ? 1f : 0f);
            Transform eye = player.cameraPivot;
            Vector3 wish = Vector3.ClampMagnitude(eye.right * input.move.x + eye.forward * input.move.y + Vector3.up * lift, 1f);
            player.transform.position += wish * ((input.sprint ? FastFlySpeed : FlySpeed) * Time.deltaTime);
        }

        void ShowLabel()
        {
            if (!Admin.On)
            {
                if (document != null) Destroy(document.gameObject);
                document = null;
                label = null;
                return;
            }

            if (document == null)
            {
                document = Ui.Document("Admin Label", transform, UiLayer.Pause + 100, out VisualElement root);
                label = new Label { name = "admin-label", pickingMode = PickingMode.Ignore, enableRichText = false };
                label.style.position = Position.Absolute;
                label.style.left = 16f;
                label.style.top = 12f;
                label.style.paddingLeft = 10f;
                label.style.paddingRight = 10f;
                label.style.paddingTop = 4f;
                label.style.paddingBottom = 4f;
                label.style.fontSize = 18f;
                label.style.color = new Color(1f, 0.85f, 0.2f);
                label.style.backgroundColor = new Color(0f, 0f, 0f, 0.6f);
                root.Add(label);
            }

            label.text = Admin.Fly
                ? "ADMIN | flying: Space up, Ctrl down, Shift fast | F4 walk | F2 day/night | F3 start | F1 off"
                : "ADMIN | unseen, no alarm, no arrest | F4 fly | F2 day/night | F3 start | F1 off";
        }

        // The other phase of the same level, and he stands where he stood.
        public static void LoadPhaseInPlace(LevelPhase phase)
        {
            FirstPersonController body = FindAnyObjectByType<FirstPersonController>();
            if (body != null)
            {
                hasPose = true;
                posePosition = body.transform.position;
                poseYaw = body.Yaw;
                posePitch = body.Pitch;
            }

            Session.Load(phase);
        }

        void Loaded(Scene scene, LoadSceneMode mode)
        {
            player = null;
            if (hasPose) StartCoroutine(Restore());
        }

        // After the level's own Start put him on its start or on the planned entry.
        IEnumerator Restore()
        {
            yield return null;
            yield return null;
            if (!hasPose) yield break;
            hasPose = false;
            FirstPersonController body = FindAnyObjectByType<FirstPersonController>();
            if (body == null) yield break;
            body.Flying = Admin.Fly;
            body.Teleport(posePosition, poseYaw);
            body.SetLook(poseYaw, posePitch);
        }
    }
}