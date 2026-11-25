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
    }
}
