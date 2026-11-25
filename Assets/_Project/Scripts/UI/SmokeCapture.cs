using System;
using System.Collections;
using System.IO;
using DryRun.Heist;
using DryRun.Player;
using UnityEngine;

namespace DryRun.UI
{
    // Automated smoke run of a built player: `DryRun.exe -smoke <folder>` saves one frame of the loadout screen and
    // one of the HUD at a locked door, then quits. It is how the IMGUI screens get looked at without a person playing.
    public sealed class SmokeCapture : MonoBehaviour
    {
        string folder;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-smoke");
            if (at < 0 || at + 1 >= args.Length) return;
            var host = new GameObject("Smoke Capture");
            DontDestroyOnLoad(host);
            host.AddComponent<SmokeCapture>().folder = args[at + 1];
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(folder);
            yield return Frames(30);
            yield return Shot("loadout.png");

            var screen = FindAnyObjectByType<LoadoutScreen>();
            var player = FindAnyObjectByType<FirstPersonController>();
            if (screen != null && screen.IsOpen) screen.Confirm();
            if (player != null)
            {
                Inventory.Of(player).SetLoadout(new[] { ToolId.LockPick, ToolId.GlassCutter });
                FaceFirstOneSidedLock(player);
            }

            yield return Frames(30);
            yield return Shot("hud.png");
            Debug.Log("[DryRun] Smoke capture done: " + folder);
            Application.Quit();
        }

        // Stands the player outside the first mechanical door, looking at it, so the lock prompt is on screen.
        static void FaceFirstOneSidedLock(FirstPersonController player)
        {
            foreach (Lock padlock in FindObjectsByType<Lock>(FindObjectsInactive.Exclude))
            {
                if (!padlock.oneSided || padlock.glazing || padlock.GetComponent<Level.Door>() == null) continue;
                Vector3 stand = padlock.outsidePoint;
                stand.y = padlock.transform.position.y + 0.02f;
                Vector3 to = padlock.insidePoint - padlock.outsidePoint;
                player.Teleport(stand, Mathf.Atan2(to.x, to.z) * Mathf.Rad2Deg);
                return;
            }
        }

        IEnumerator Shot(string file)
        {
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, file));
            yield return null;
            yield return null;
        }

        static IEnumerator Frames(int count)
        {
            for (int i = 0; i < count; i++) yield return null;
        }
    }
}
