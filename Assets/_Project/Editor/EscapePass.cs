using System.Collections.Generic;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M4 contract hook, owned by the level package (M4.08, M4.06 and M4.05 placement). Called by JewellerBuilder.Build
    // right after SecurityPass. Places the HidingSpots (GDD 13.7) and the PolicePosts of each stage (GDD 13.5), and
    // adds the ESCAPE section to the encounter audit (two exits per room per lockdown state, every exit in view of a
    // stage-2 post). Empty until then.
    public static class EscapePass
    {
        public static void Apply(Transform level, List<string> problems) { }
    }
}
