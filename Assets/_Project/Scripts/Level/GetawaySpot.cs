using UnityEngine;

namespace DryRun.Level
{
    // A place the getaway van can wait. Sits next to an IntelSubject of kind Getaway; a plan names it by that id.
    // In its own file: Unity serializes a MonoBehaviour only when its class and file names match.
    public sealed class GetawaySpot : MonoBehaviour
    {
        public int cost;
        public Vector3 vanPosition;
        public float vanYaw;
    }
}
