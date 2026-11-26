using System.Collections;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DryRun.Tests
{
    // Opens the building for suites that test something other than locks (reachability, guards, the mission).
    public static class TestWorld
    {
        // Level suites leave the Jeweller scene loaded. A suite that builds its own world calls this first,
        // so no wall, guard or mission state from the level is standing in its test.
        public static IEnumerator Empty()
        {
            Session.Begin(LevelPhase.Night);
            Scene empty = SceneManager.GetSceneByName("Empty Test World");
            if (!empty.IsValid()) empty = SceneManager.CreateScene("Empty Test World");
            SceneManager.SetActiveScene(empty);
            for (int i = SceneManager.sceneCount - 1; i >= 0; i--)
            {
                Scene scene = SceneManager.GetSceneAt(i);
                if (scene.name == "Jeweller") yield return SceneManager.UnloadSceneAsync(scene);
            }

            yield return null;
        }

        // M4 contract: unsets every alarm panel in the scene, for suites that test something other than the alarm.
        public static void DisarmAlarm()
        {
            foreach (AlarmPanel panel in Object.FindObjectsByType<AlarmPanel>(FindObjectsInactive.Include))
                panel.ForceDisarm();
        }

        // Unlocks every Lock in the scene without forcing it, and opens each safe through its own interaction
        // with the code known, so loot inside is active. `openSafes: false` leaves safes closed.
        public static void UnlockAll(bool openSafes = true)
        {
            foreach (Lock padlock in Object.FindObjectsByType<Lock>(FindObjectsInactive.Include))
            {
                bool isSafe = padlock.GetComponent<Safe>() != null;
                if (padlock.IsLocked && (openSafes || !isSafe)) padlock.Unlock(false);
            }

            if (!openSafes) return;
            var player = Object.FindAnyObjectByType<FirstPersonController>();
            Inventory inventory = Inventory.Of(player);
            bool knew = inventory.KnowsSafeCode;
            inventory.KnowsSafeCode = true;
            foreach (Safe safe in Object.FindObjectsByType<Safe>(FindObjectsInactive.Include))
                if (!safe.IsOpen) safe.Interact(player);
            inventory.KnowsSafeCode = knew;
        }
    }
}
