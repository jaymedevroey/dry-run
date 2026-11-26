using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the alarm package (M4.04). GDD 13.4.
    // A motorised security grille (L1: inside each shop window). Drops over EscalationRules.GrilleDropSeconds when
    // lockdown is commanded with power on; without power it stays where it is. Down, its collider blocks reach and
    // passage through the opening it covers.
    public sealed class Shutter : MonoBehaviour
    {
        public Transform leaf;
        public Vector3 upPosition;      // local
        public Vector3 downPosition;    // local

        public bool IsDown => false;
        public float Progress => 0f;    // 0 up, 1 down
    }
}
