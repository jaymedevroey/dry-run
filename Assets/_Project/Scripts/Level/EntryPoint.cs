using UnityEngine;

namespace DryRun.Level
{
    // A place the night run can start from. Sits next to an IntelSubject of kind Entry; a plan names it by that id.
    public sealed class EntryPoint : MonoBehaviour
    {
        public Vector3 spawn;
        public float yaw;
    }

    // A place the getaway van can wait. Sits next to an IntelSubject of kind Getaway; a plan names it by that id.
    public sealed class GetawaySpot : MonoBehaviour
    {
        public int cost;
        public Vector3 vanPosition;
        public float vanYaw;
    }
}
