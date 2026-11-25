using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.Tests
{
    // Opens the building for suites that test something other than locks (reachability, guards, the mission).
    public static class TestWorld
    {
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
