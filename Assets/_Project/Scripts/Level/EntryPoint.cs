using UnityEngine;

namespace DryRun.Level
{
    // A place the night run can start from. Sits next to an IntelSubject of kind Entry; a plan names it by that id.
    public sealed class EntryPoint : MonoBehaviour
    {
        public Vector3 spawn;
        public float yaw;
    }
}
