using DryRun.Heist;
using UnityEngine;

namespace DryRun.Art
{
    // Batch 04, the fuse box as the power route's hero prop (docs/art-review/Batch04_SecurityFittings.md, B6). The model's
    // door and its red rotary main switch show the building's power: with the power on the door is shut and the switch
    // stands at I (vertical); once the power is cut (FuseBox.Interact) the door is open at 110 degrees and the switch
    // lies at O (horizontal, -90); the night guard's repair turns it back to I and shuts the door. The pose follows
    // HeistState.PowerOn and nothing else: no timer, no gameplay value. The parts move at a hand's pace, the door
    // first and then the switch on a cut, the switch first and then the door on the repair. Every LOD's parts move.
    public sealed class FuseBoxPose : MonoBehaviour
    {
        public const float DoorOpen = 110f, SwitchCut = -90f;
        public const float DoorSpeed = 330f, SwitchSpeed = 450f;   // degrees per second

        public Transform[] doors, switches;
        public Quaternion[] doorRest, switchRest;
        public Vector3 doorAxis, switchAxis;   // in each part's parent space (the same for every LOD)

        public float DoorAngle { get; private set; }
        public float SwitchAngle { get; private set; }

        // The pose this power state ends in: the door open and the switch at O when the power is cut.
        public static (float door, float main) PoseFor(bool powerOn) => powerOn ? (0f, 0f) : (DoorOpen, SwitchCut);

        void Start() => Snap(Power());

        void Update()
        {
            bool on = Power();
            float dt = Time.deltaTime;
            if (!on)
            {
                DoorAngle = Mathf.MoveTowards(DoorAngle, DoorOpen, DoorSpeed * dt);
                if (DoorAngle >= DoorOpen - 0.01f) SwitchAngle = Mathf.MoveTowards(SwitchAngle, SwitchCut, SwitchSpeed * dt);
            }
            else
            {
                SwitchAngle = Mathf.MoveTowards(SwitchAngle, 0f, SwitchSpeed * dt);
                if (SwitchAngle >= -0.01f) DoorAngle = Mathf.MoveTowards(DoorAngle, 0f, DoorSpeed * dt);
            }

            Apply();
        }

        static bool Power() => HeistState.Instance == null || HeistState.Instance.PowerOn;

        // Straight to the pose of a power state (scene start, snapshots).
        public void Snap(bool powerOn)
        {
            (DoorAngle, SwitchAngle) = PoseFor(powerOn);
            Apply();
        }

        void Apply()
        {
            for (int i = 0; doors != null && i < doors.Length; i++)
                if (doors[i] != null) doors[i].localRotation = Quaternion.AngleAxis(DoorAngle, doorAxis) * doorRest[i];
            for (int i = 0; switches != null && i < switches.Length; i++)
                if (switches[i] != null) switches[i].localRotation = Quaternion.AngleAxis(SwitchAngle, switchAxis) * switchRest[i];
        }
    }
}