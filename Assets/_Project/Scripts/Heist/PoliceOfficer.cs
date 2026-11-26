using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // M4 contract stub, owned by the police package (M4.05). GDD 13.5.
    // One officer, spawned by PoliceResponse at his stage. Perimeter roles walk to their PolicePost and watch with
    // Sight (OfficerFov, OfficerRange, through glass); seeing the player they run at OfficerRun and arrest at
    // OfficerCatch with a clear line (HeistState.Arrest). Entry roles come in through the front door at stage 3 and
    // sweep RoomGraph rooms in order, checking every HidingSpot. Officers hold every key: they pass any door that is
    // not held shut.
    public sealed class PoliceOfficer : MonoBehaviour
    {
        public PolicePost post;

        public bool SeesPlayer => false;
    }
}
