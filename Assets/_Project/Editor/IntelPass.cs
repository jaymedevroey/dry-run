using System.Collections.Generic;
using DryRun.Heist;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Puts an IntelSubject on everything in a built level the player can learn about: rooms, locked doors, entries,
    // cameras, guards, loot outside a safe, the safe, key cards, the fuse box, the safe code note, getaway spots.
    // Called by the level builder once the heist objects exist. The rules live in IntelPlacement, so PlayMode tests
    // run the same code on worlds they build. M3.04.
    public static class IntelPass
    {
        public static void Apply(Transform level, List<string> problems) => IntelPlacement.Apply(level, problems);
    }
}
