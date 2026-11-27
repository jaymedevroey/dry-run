using UnityEngine;

namespace DryRun.Heist
{
    // Batch 05: the safe's door as a body in the room (GDD 8, 13.10; docs/art-review/Batch05_SafeLoot.md, level tickets).
    // Shut, the safe is one box (its own collider, the builder's footprint of the model). Once it opens, however it was
    // opened, the box shrinks to the safe's back wall, its side walls, top and plinth come on, so the trays on the middle
    // shelf can be reached through the opening and only through it, and the open leaf stands at its open angle on the
    // hinge as a collider no one walks through. All of that is set on the frame it opens: nothing waits for the swing.
    // The model (when the art pass placed one) swings its door on the hinge over swingSeconds, lifts the handle and draws
    // the bolts; its LODGroup is held at LOD0 once the door has moved, because the LOD meshes are the shut safe.
    [DefaultExecutionOrder(20)]
    [RequireComponent(typeof(Safe))]
    public sealed class SafeDoor : MonoBehaviour
    {
        public BoxCollider body;              // the Safe's own collider
        public Vector3 closedCenter = Vector3.zero, closedSize = Vector3.one;   // the body collider shut (local): the whole box
        public Vector3 openCenter, openSize;  // the body collider once open (local to it): the back wall
        public GameObject[] openColliders;    // inactive while shut: the side walls, top and plinth, and the open leaf's pivot
        public Transform leafPivot;           // the gameplay leaf's hinge (world yaw about +y); its child is the leaf box
        public float openAngle = 105f;        // degrees of yaw about the hinge, seen from above clockwise (metrics door_swing)
        public float swingSeconds = 1.2f;

        // The model, wired by the art pass; all optional.
        public Transform doorPart, handlePart;
        public Quaternion doorOpen, handleOpen;   // local rotations at the open angle
        public Transform[] bolts;
        public Vector3[] boltsOpen;               // local positions with the bolts drawn
        public LODGroup lods;
        public DryRun.Art.DamageMarks damage;     // drilled: the LOD meshes are undrilled, so LOD0 is held

        Safe safe;
        Quaternion doorShut, handleShut;
        Vector3[] boltsShut;
        bool heldAtLod0;

        public bool Opened { get; private set; }
        public float Swing { get; private set; }   // 0 shut .. 1 at the open angle (the model's pose)

        void Awake()
        {
            safe = GetComponent<Safe>();
            if (body == null) body = GetComponent<BoxCollider>();
            if (doorPart != null) doorShut = doorPart.localRotation;
            if (handlePart != null) handleShut = handlePart.localRotation;
            if (bolts != null)
            {
                boltsShut = new Vector3[bolts.Length];
                for (int i = 0; i < bolts.Length; i++) boltsShut[i] = bolts[i] != null ? bolts[i].localPosition : Vector3.zero;
            }

            SetColliders(false);
        }

        void Update()
        {
            if (!Opened && safe.IsOpen)
            {
                Opened = true;
                SetColliders(true);
            }

            if (!heldAtLod0 && lods != null && (Opened || (damage != null && damage.Shown)))
            {
                heldAtLod0 = true;
                lods.ForceLOD(0);
            }

            if (Opened && Swing < 1f)
            {
                Swing = swingSeconds > 0f ? Mathf.Min(1f, Swing + Time.deltaTime / swingSeconds) : 1f;
                Pose(Mathf.SmoothStep(0f, 1f, Swing));
            }
        }

        // The gameplay bodies of the open or the shut safe. Also called in edit mode by the encounter audit, which checks
        // the safe's contents with the safe open, as a player meets them.
        public void SetColliders(bool open)
        {
            if (body != null)
            {
                body.center = open ? openCenter : closedCenter;
                body.size = open ? openSize : closedSize;
            }

            if (leafPivot != null) leafPivot.localRotation = Quaternion.Euler(0f, open ? openAngle : 0f, 0f);
            if (openColliders != null)
                foreach (GameObject c in openColliders)
                    if (c != null) c.SetActive(open);
        }

        // The model at t of the way open: handle first (the first fifth), then the bolts, then the door.
        void Pose(float t)
        {
            float lever = Mathf.Clamp01(t / 0.2f), door = Mathf.Clamp01((t - 0.2f) / 0.8f);
            if (handlePart != null) handlePart.localRotation = Quaternion.Slerp(handleShut, handleOpen, lever);
            if (bolts != null && boltsOpen != null && boltsShut != null)
                for (int i = 0; i < bolts.Length && i < boltsOpen.Length; i++)
                    if (bolts[i] != null) bolts[i].localPosition = Vector3.Lerp(boltsShut[i], boltsOpen[i], lever);
            if (doorPart != null) doorPart.localRotation = Quaternion.Slerp(doorShut, doorOpen, door);
        }
    }
}