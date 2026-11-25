using System.Collections.Generic;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Puts an IntelSubject on everything in a built level the player can learn about: rooms, locked doors, entries,
    // cameras, guards, loot, the safe, key cards, the fuse box, getaway spots. Called by the level builder once the
    // heist objects exist. M3.04.
    public static class IntelPass
    {
        public static void Apply(Transform level, List<string> problems)
        {
        }
    }
}
