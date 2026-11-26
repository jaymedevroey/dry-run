namespace DryRun.Heist
{
    // M4 contract. The building's alert ladder (GDD section 13.1). Ordered: a higher value is a worse state.
    // Below Alarm the level follows the guards and can fall back; from Alarm on it never falls (police are not recalled).
    public enum AlertLevel { Unaware, Suspicious, Search, Alarm, Lockdown, Police1, Police2, Police3 }

    // Loud: siren and lockdown at the building, the guard responds. Silent: the police are called and nothing on site
    // changes; the player gets no cue (GDD 13.2).
    public enum AlarmKind { Silent, Loud }

    // How a night ended (GDD 13.8). Arrested is the only failure; leaving with any take is a win, full or partial.
    public enum RunOutcome { None, Clean, Hot, Pursued, Identified, Empty, Arrested }

    // How an obstacle is defeated (GDD 13.10). The route solver labels solutions with these (M4.13).
    public enum ApproachClass { Force, Finesse, Access, Preparation, Bypass }

    // GDD section 13. Tune here only. Every package reads its numbers from this table.
    public static class EscalationRules
    {
        // 13.5 police: seconds after the first alarm signal of the night, by stage 1..3 (index 0 unused).
        public static readonly float[] PoliceStageSeconds = { 0f, 60f, 150f, 240f };
        public const float PoliceScaleAtHeat3 = 0.75f;

        // 13.3 alarm panel
        public const float EntryDelaySeconds = 30f;
        public const float SeismicSeconds = 3f;          // continuous drilling on the safe before the sensor trips
        public const float ResumeTripSeconds = 1f;       // power back: an open zone trips after this
        public const string L1AlarmCode = "2481";

        // 13.4 lockdown
        public const float GrilleDropSeconds = 3f;

        // 13.6 guard
        public const float RespondSpeed = 3.2f;
        public const float SearchLookSeconds = 4f;
        public const int SearchRooms = 3;
        public const float SearchGiveUpSeconds = 60f;
        public const float SearchGiveUpSecondsVigilant = 90f;
        public const float LostContactSeconds = 2f;
        public const float VigilantDetectionScale = 0.75f;   // detection time multiplier once vigilant
        public const int OpenDoorsForReport = 3;              // weak signs before a silent report
        public static readonly UnityEngine.Vector3 L1GuardPost = new UnityEngine.Vector3(5f, 0f, 1.3f);

        // 13.5 officers
        public const float OfficerWalk = 1.4f;
        public const float OfficerRun = 5.0f;
        public const float OfficerFov = 100f;
        public const float OfficerRange = 15f;
        public const float OfficerCatch = 1.3f;
        public const float OfficerLoseSeconds = 4f;

        // 13.7 hiding
        public const float HideExposure = 1.0f;          // a watcher's eye this close to the spot's opening sees in
        public const float HideCheckSeconds = 1.5f;
        public const float HideCheckReach = 2.0f;        // a guard checks a spot only if his last known position is this close

        // 13.8 heat
        public const int HeatCap = 5;
        public const int HeatAlarm = 1;
        public const int HeatAfterPolice = 2;
        public const int HeatIdentified = 3;
        public const int HeatArrested = 3;
        public const int HeatDayCardMissing = 1;
        public const int HeatCheckEverything = 1;        // from this heat the closing check covers every opening
        public const int HeatVigilantGuard = 2;          // from this heat the night guard starts vigilant
        public const int HeatFasterPolice = 3;           // from this heat police stages scale by PoliceScaleAtHeat3

        public static float StageSeconds(int stage, int heat)
        {
            if (stage < 1 || stage >= PoliceStageSeconds.Length) return float.MaxValue;
            return PoliceStageSeconds[stage] * (heat >= HeatFasterPolice ? PoliceScaleAtHeat3 : 1f);
        }

        // 13.8: the heat a night adds, from how loud it went.
        public static int HeatFor(bool alarmed, bool policeOnScene, bool seenByPolice, bool arrested)
        {
            if (arrested) return HeatArrested;
            if (seenByPolice) return HeatIdentified;
            if (policeOnScene) return HeatAfterPolice;
            return alarmed ? HeatAlarm : 0;
        }
    }
}
