using DryRun.Level;
using UnityEngine;

namespace DryRun.Heist
{
    // Sits on anything the player can learn about. The level builder places these; the Observer on the player reads them.
    public sealed class IntelSubject : MonoBehaviour
    {
        public string id;
        public IntelKind kind;
        public string label;
        public Transform focus;            // the point that has to be seen; this transform when null
        public float range = 12f;
        public bool closeOnly;             // readable from 2.5 m only: the make of a lock, a note on a board
        public IntelSubject[] reveals;     // learning this one teaches these too (the rota reveals the night guard)

        public Vector3 Focus => focus != null ? focus.position : transform.position;
        public float Range => closeOnly ? 2.5f : range;

        // The truth about this subject as the level stands, in either phase and whether or not the object is active.
        // M3.04 fills in facts and path per kind.
        public IntelRecord Describe()
        {
            RoomVolume room = RoomVolume.At(Focus);
            return new IntelRecord { id = id, kind = kind, label = label, position = Focus, room = room != null ? room.roomName : null };
        }
    }
}
