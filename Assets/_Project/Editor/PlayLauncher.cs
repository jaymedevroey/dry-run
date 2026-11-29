using DryRun.Level;
using UnityEditor;
using UnityEditor.SceneManagement;

namespace DryRun.EditorTools
{
    // Opens the Jeweller and plays it from the start of a fresh game: the day visit (Session resets on entering play mode).
    public static class PlayLauncher
    {
        [MenuItem("Dry Run/Play Jeweller")]
        public static void Play()
        {
            EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
            EditorApplication.delayCall += EditorApplication.EnterPlaymode;
        }

        // M6-L1 dev entries: the L1 grey-box walk by night or by day (F2 switches the light, F3 goes back to the start).
        [MenuItem("Dry Run/Play L1 grey-box (night)")]
        public static void PlayL1Night() => PlayL1("night");

        [MenuItem("Dry Run/Play L1 grey-box (day)")]
        public static void PlayL1Day() => PlayL1("day");

        static void PlayL1(string phase)
        {
            SessionState.SetString(DevLaunch.EditorPhaseKey, phase);
            EditorSceneManager.OpenScene(L1Builder.ScenePath);
            EditorApplication.delayCall += EditorApplication.EnterPlaymode;
        }
    }
}
