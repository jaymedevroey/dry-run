namespace DryRun
{
    // M6 contract (TDD 8e.2): what the tutorial asks the screens to point at. The tutorial writes it, ui reads it.
    public static class GuidanceFocus
    {
        public static string BoardIntelId;   // the plan board rings this record (brass halo, 1 Hz); null: none
        public static string ScreenElement;  // a named element the open screen pulses; null: none

        public static void Clear()
        {
            BoardIntelId = null;
            ScreenElement = null;
        }
    }
}
