using UnityEditor;
using UnityEditor.SceneManagement;

namespace DryRun.EditorTools
{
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
