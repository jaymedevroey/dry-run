using System.Collections.Generic;
using UnityEngine;

namespace DryRun.EditorTools
{
    // M4 contract hook, owned by the level package (M4.11, M4.04 placement). Called by JewellerBuilder.Build after the
    // day pass and before IntelPass, so the IntelSubjects of what it places are made in the same build.
    // Places on L1, under Level/Security/Alarm unless a component must sit on its door: the AlarmPanel, a Sensor per
    // zone (GDD 13.3), the Keypad, the AlarmCodeNote on the staff room board, the guard's PanicButton, Maglocks on
    // the stockroom and strong room doors with a BreakGlass on each egress side, a Shutter in each shop window,
    // a GlassPane on each shop window, and the window display loot with its showcase lock. Empty until then.
    public static class SecurityPass
    {
        public static void Apply(Transform level, List<string> problems) { }
    }
}
