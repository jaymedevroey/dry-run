using UnityEngine;

namespace DryRun
{
    // Developer admin mode: the level is walked to look at it, not to play it. Editor and development builds only.
    // On: nothing sees or hears the player, no alarm starts, no arrest ends the night and the day visit does not throw
    // him out. Fly: he moves where he looks, through walls and locked doors. AdminMode (Player) reads the keys and moves
    // him; this is the state the game rules read.
    public static class Admin
    {
        public static bool Available => Application.isEditor || Debug.isDebugBuild;
        public static bool On { get; private set; }
        public static bool Fly { get; private set; }

        // A fresh game starts without it, also when the editor enters play mode without a domain reload.
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Reset() => Set(false, false);

        // Flight is part of the mode: off with it, and never on without it.
        public static void Set(bool on, bool fly)
        {
            On = on && Available;
            Fly = On && fly;
        }
    }
}