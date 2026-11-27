using UnityEngine;

namespace DryRun.Gear
{
    // A moving part of a batch 08 model, on the axis metrics.json gives in the model's root space (Unity axes). The rest
    // pose is read once, so a pose is a pure function of the value set: the same progress gives the same picture.
    public sealed class GearPart
    {
        public readonly Transform Transform;
        readonly Vector3 restPosition;
        readonly Quaternion restRotation;
        readonly Vector3 move;    // one metre along the axis, in the parent's space
        readonly Vector3 turn;    // the axis in the part's own rest space

        public GearPart(Transform root, string name, Vector3 rootAxis)
        {
            Transform = Find(root, name);
            if (Transform == null) return;
            restPosition = Transform.localPosition;
            restRotation = Transform.localRotation;
            Vector3 world = root.TransformDirection(rootAxis.normalized);
            move = Transform.parent.InverseTransformVector(world);
            turn = (Quaternion.Inverse(Transform.rotation) * world).normalized;
        }

        public bool Found => Transform != null;

        // Metres the part has slid from its rest pose, in the world.
        public float Slid => Transform != null ? Transform.parent.TransformVector(Transform.localPosition - restPosition).magnitude : 0f;

        // Degrees the part has turned from its rest pose.
        public float Turned => Transform != null ? Quaternion.Angle(restRotation, Transform.localRotation) : 0f;

        public void Slide(float metres)
        {
            if (Transform != null) Transform.localPosition = restPosition + move * metres;
        }

        public void Turn(float degrees)
        {
            if (Transform != null) Transform.localRotation = restRotation * Quaternion.AngleAxis(degrees, turn);
        }

        public static Transform Find(Transform root, string name)
        {
            if (root.name == name) return root;
            foreach (Transform child in root)
            {
                Transform found = Find(child, name);
                if (found != null) return found;
            }

            return null;
        }
    }

    // SM_Tool_Drill_Mag_A on a safe door (metrics.json): the magnet base's face is the root's y = 0 plane, its normal -y,
    // the feed axis; the spindle is the root's y axis through x = z = 0, so the root sits on the drill point with +y out of
    // the door. The base hangs below the point (Mount_Point at z -0.1375), as in the approved in-use shot.
    public sealed class DrillRig
    {
        public const float Stroke = 0.135f;           // carriage travel, metres (FEIN AJMU 137 data sheet)
        public const float CapstanDegrees = 430f;     // capstan turn over the stroke
        public const float MagnetOn = 180f;           // magnet lever: 0 off, 180 on
        public const float SpindleRpm = 300f;         // inside the drill's 130 to 520 rpm

        public readonly GameObject Root;
        public readonly GearPart Carriage, Chuck, Capstan, Magnet;
        public readonly Transform UsePoint, MountPoint;
        public float Progress { get; private set; }

        public DrillRig(GameObject root)
        {
            Root = root;
            Transform t = root.transform;
            Carriage = new GearPart(t, "Drill_Carriage", Vector3.down);
            Chuck = new GearPart(t, "Drill_Chuck", Vector3.up);
            Capstan = new GearPart(t, "Drill_Feed_Handles", Vector3.right);
            Magnet = new GearPart(t, "Drill_Magnet_Lever", Vector3.left);
            UsePoint = GearPart.Find(t, "Use_Point");
            MountPoint = GearPart.Find(t, "Mount_Point");
        }

        public void Place(Mount mount)
        {
            Root.transform.SetPositionAndRotation(mount.Point, Rotation(mount.Normal));
        }

        // The root's forward (the base's long side, toward the bit) points up the door; its up is the door's normal.
        public static Quaternion Rotation(Vector3 normal)
        {
            Vector3 up = Vector3.ProjectOnPlane(Vector3.up, normal);
            if (up.sqrMagnitude < 1e-6f) up = Vector3.ProjectOnPlane(Vector3.forward, normal);
            return Quaternion.LookRotation(up.normalized, normal);
        }

        // Progress of the hold (0..1) over its seconds: the carriage fed along the stroke, the capstan turned with it, the
        // chuck turning at the spindle speed for the seconds worked. Nothing here reads a clock.
        public void Pose(float progress, float seconds)
        {
            Progress = Mathf.Clamp01(progress);
            Magnet.Turn(MagnetOn);
            Carriage.Slide(Progress * Stroke);
            Capstan.Turn(Progress * CapstanDegrees);
            Chuck.Turn(Mathf.Repeat(Progress * seconds * SpindleRpm / 60f * 360f, 360f));
        }
    }

    // SM_Tool_Drill_Bits_A open on the floor: its lid on the hinge, the 8 mm cradle empty (that bit is in the chuck).
    // The hinge is the case's back (+z) edge and the lid reaches forward (-z) from it, so the lid opens up about +x.
    // metrics.json gives the axis as -x, which under Unity's AngleAxis swings the lid down through the case and the floor
    // (seen in the gear snapshots, 27-11-2026).
    public static class BitCaseRig
    {
        public const float LidOpen = 110f;

        public static void Pose(GameObject root) => new GearPart(root.transform, "Bits_Case_Lid", Vector3.right).Turn(LidOpen);
    }

    // SM_Tool_GlassCutter_A on a pane (metrics.json): the cup's face is the root's y = 0 plane on the glass, the pivot at
    // the root; the arm swings round the root's y axis, the head on the rod at the cut radius along the arm's z.
    public sealed class CutterRig
    {
        public const float MinRadius = 0.0325f, MaxRadius = 0.15f;   // the rod's travel

        public readonly GameObject Root;
        public readonly GearPart Arm, Head, Lever;
        public readonly Transform UsePoint, Disc;
        public float Radius { get; private set; }

        public CutterRig(GameObject root)
        {
            Root = root;
            Transform t = root.transform;
            Arm = new GearPart(t, "Cutter_Arm", Vector3.up);
            Head = new GearPart(t, "Cutter_Head", Vector3.forward);
            Lever = new GearPart(t, "Cutter_Cup_Lever", Vector3.right);
            UsePoint = GearPart.Find(t, "Use_Point");
            Disc = GearPart.Find(t, "Cutter_Disc");
        }

        // As exported the head is clamped at 90 mm (a 180 mm hole).
        public const float ExportedRadius = 0.09f;

        public void Place(Mount mount)
        {
            Root.transform.SetPositionAndRotation(mount.Point, DrillRig.Rotation(mount.Normal));
            SetRadius(mount.Radius > 0f ? mount.Radius : ExportedRadius);
        }

        public void SetRadius(float radius)
        {
            Radius = Mathf.Clamp(radius, MinRadius, MaxRadius);
            Head.Slide(Radius - ExportedRadius);
        }

        // The head swept once round the cup over the hold; the cup holding (cam lever down), the disc not yet free.
        public void Pose(float progress)
        {
            Lever.Turn(0f);
            Arm.Turn(Mathf.Clamp01(progress) * 360f);
            ShowDisc(false);
        }

        // Set down flat on a floor with the disc under the cup: the lowest point of any mesh (the disc's underside) 1 mm
        // above the floor, so no face lies in the floor's plane.
        public void SetDown(Vector3 floor, Quaternion lay)
        {
            Root.transform.SetPositionAndRotation(floor, lay);
            float lowest = 0f;
            foreach (MeshFilter f in Root.GetComponentsInChildren<MeshFilter>(true))
            {
                if (f.sharedMesh == null) continue;
                Bounds m = f.sharedMesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    Vector3 corner = m.center + Vector3.Scale(m.extents, new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1));
                    lowest = Mathf.Min(lowest, Root.transform.InverseTransformPoint(f.transform.TransformPoint(corner)).y);
                }
            }

            Root.transform.position = floor + lay * Vector3.up * (0.001f - lowest);
        }

        // The cut is through: the disc rides on the cup.
        public void ShowDisc(bool show)
        {
            if (Disc == null) return;
            foreach (Renderer r in Disc.GetComponentsInChildren<Renderer>(true)) r.enabled = show;
        }

        public bool DiscShown
        {
            get
            {
                Renderer r = Disc != null ? Disc.GetComponentInChildren<Renderer>(true) : null;
                return r != null && r.enabled && r.gameObject.activeInHierarchy;
            }
        }
    }
}
