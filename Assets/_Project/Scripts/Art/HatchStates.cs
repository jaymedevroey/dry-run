using DryRun.Heist;
using DryRun.Level;
using UnityEngine;

namespace DryRun.Art
{
    // Batch 06: a hinged cover whose latch, once released, lets it rest a few degrees off its seal: the roof hatch on its
    // gas struts (8 degrees) and the basement window's bottom-hung vent (5 degrees). It is the visible tell of an opening
    // left unlatched by day (GDD 13.3: ajar, omitted at closing). Shut and latched, or swung open by its Door, it shows
    // the Door's own angle. Visual only: the Door, its collider and its contact do not move. The hatch's gas struts aim
    // at each other every frame the lid moves (metrics.json integration).
    public sealed class HatchStates : MonoBehaviour
    {
        public Door door;
        public Lock latch;
        public Transform cover;            // the model part on the Door's pivot
        public float ajarAngle = 8f;
        public Transform[] strutBodies = new Transform[0], strutRods = new Transform[0];

        Vector3 restPosition, bodyAxis0, rodAxis0;
        Quaternion restRotation;
        Vector3[] bodyAxes, rodAxes;
        bool ready;

        public bool Ajar => door != null && !door.IsOpen && !door.IsMoving && latch != null && !latch.IsLocked && !latch.WasForced;

        public float ShownAngle { get; private set; }

        void Awake()
        {
            if (cover == null) return;
            restPosition = cover.localPosition;
            restRotation = cover.localRotation;
            bodyAxes = new Vector3[strutBodies.Length];
            rodAxes = new Vector3[strutRods.Length];
            for (int i = 0; i < strutBodies.Length && i < strutRods.Length; i++)
            {
                if (strutBodies[i] == null || strutRods[i] == null) continue;
                bodyAxes[i] = strutBodies[i].InverseTransformDirection(strutRods[i].position - strutBodies[i].position).normalized;
                rodAxes[i] = strutRods[i].InverseTransformDirection(strutBodies[i].position - strutRods[i].position).normalized;
            }

            ready = true;
        }

        void LateUpdate()
        {
            if (!ready) return;
            float angle = Ajar ? ajarAngle : 0f;
            if (!Mathf.Approximately(angle, ShownAngle))
            {
                ShownAngle = angle;
                Quaternion turn = Quaternion.AngleAxis(angle, door.axis);
                cover.localPosition = turn * restPosition;
                cover.localRotation = turn * restRotation;
            }

            for (int i = 0; i < bodyAxes.Length && i < rodAxes.Length; i++)
            {
                Transform body = strutBodies[i], rod = strutRods[i];
                if (body == null || rod == null) continue;
                Vector3 along = rod.position - body.position;
                if (along.sqrMagnitude < 1e-8f) continue;
                body.rotation = Quaternion.FromToRotation(body.TransformDirection(bodyAxes[i]), along) * body.rotation;
                rod.rotation = Quaternion.FromToRotation(rod.TransformDirection(rodAxes[i]), -along) * rod.rotation;
            }
        }
    }
}
