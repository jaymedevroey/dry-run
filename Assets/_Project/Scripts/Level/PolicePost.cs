using UnityEngine;

namespace DryRun.Level
{
    // M4 contract, complete. Level data placed by the level package (EscapePass): where an officer of a stage stands
    // and which way he faces. Entry posts are where the entry team gathers before it goes in (GDD 13.5).
    public sealed class PolicePost : MonoBehaviour
    {
        public enum Role { Perimeter, Entry }

        public int stage = 1;           // 1..3
        public Role role;
        public Vector3 position;
        public float yaw;
        public float sweep = 45f;       // half-angle the officer looks around his facing
        public string watches;          // the exits this post covers, for the audit and the briefs

        // M4.05 addition: the street point where the car or van of this post's officer stops; he gets out there and
        // walks to `position`. Zero means none: the officer uses the car stand of another post of his stage, then of
        // a stage-1 post (the level gives it on its stage-1 posts at least).
        public Vector3 carStand;
    }
}
