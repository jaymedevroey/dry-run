using System;
using System.Collections;
using System.IO;
using DryRun.Heist;
using DryRun.Level;
using DryRun.Player;
using UnityEngine;

namespace DryRun.UI
{
    // Automated smoke run of a built player: `DryRun.exe -smoke <folder>` drives the phases itself and saves one frame
    // of each IMGUI screen, then quits. It is how the screens get looked at without a person playing.
    //   day.png          the day HUD at the level's spawn (room, zone)
    //   day-warning.png  the day HUD in the first staff zone after a sighting (warning, countdown, witness);
    //                    skipped with a log line while the level has no staff zone
    //   planboard.png    the Planning phase (the plan board, or whatever it draws while it is a stub)
    //   loadout.png      the night loadout screen (night without a plan)
    //   hud.png          the night HUD at a locked door
    //   held.png         the night HUD with the second loadout tool in the hands, facing away from the door
    //   pause.png        the pause screen over the night
    //   end.png          the end screen after an arrest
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
            Session.Begin(LevelPhase.Day);
            yield return Load(LevelPhase.Day);
            yield return Shot("day.png");

            // A slow look around from the pavement, so the plan board later shows what that much scouting is worth.
            var player = FindAnyObjectByType<FirstPersonController>();
            if (player != null)
                for (float turned = 0f; turned < 360f; turned += 60f * Time.deltaTime)
                {
                    player.SetLook(player.Yaw + 60f * Time.deltaTime, 0f);
                    yield return null;
                }

            RoomVolume staff = FirstRoom(ZoneAccess.Staff);
            if (staff != null && player != null && Recon.Instance != null)
            {
                player.Teleport(staff.anchor + Vector3.up * 0.02f, player.Yaw);
                yield return Frames(5);
                Recon.Instance.ReportSeen(ZoneAccess.Staff, "Smoke Capture");
                yield return Frames(10);
                yield return new WaitForSecondsRealtime(0.4f);   // the banner's 200 ms fade in
                yield return Shot("day-warning.png");
            }
            else Debug.Log("[DryRun] Smoke capture: no staff zone in the level, day-warning.png skipped.");

            yield return Load(LevelPhase.Planning);
            yield return Shot("planboard.png");

            Session.Plan = null;
            yield return Load(LevelPhase.Night);
            yield return Shot("loadout.png");

            var screen = FindAnyObjectByType<LoadoutScreen>();
            player = FindAnyObjectByType<FirstPersonController>();
            if (screen != null && screen.IsOpen) screen.Confirm();
            if (player != null)
            {
                Inventory.Of(player).SetLoadout(new[] { ToolId.LockPick, ToolId.GlassCutter });
                FaceFirstOneSidedLock(player);
            }

            yield return Frames(30);
            yield return Shot("hud.png");

            // The tool in the hands, as the built player draws it: turned away from the door so nothing lowers it.
            if (player != null)
            {
                player.SetLook(player.Yaw + 180f, 0f);
                Inventory.Of(player).Equip(2);
                yield return Frames(10);
                yield return new WaitForSecondsRealtime(1f);   // the raise takes 0.28 s of game time, whatever the frame rate
                yield return Shot("held.png");
                Inventory.Of(player).Equip(0);
                player.SetLook(player.Yaw + 180f, 0f);
                yield return Frames(20);
            }

            var pause = player != null ? player.GetComponent<PauseScreen>() : null;
            if (pause != null)
            {
                pause.Open();
                yield return Frames(10);
                yield return Shot("pause.png");
                pause.Resume();
                yield return Frames(5);
            }
            else Debug.Log("[DryRun] Smoke capture: no pause screen, pause.png skipped.");

            if (HeistState.Instance != null)
            {
                HeistState.Instance.Arrest("An officer");
                yield return Frames(20);
                yield return Shot("end.png");
            }
            Debug.Log("[DryRun] Smoke capture done: " + folder);
            Application.Quit();
        }

        // Loads the level in a phase and waits until it has settled.
        static IEnumerator Load(LevelPhase phase)
        {
            HeistState before = HeistState.Instance;
            Session.Load(phase);
            for (int i = 0; i < 600 && (HeistState.Instance == null || HeistState.Instance == before); i++) yield return null;
            yield return Frames(30);
        }

        static RoomVolume FirstRoom(ZoneAccess access)
        {
            foreach (RoomVolume room in RoomVolume.All)
                if (room.access == access) return room;
            return null;
        }

        // Stands the player outside the first mechanical door, looking at it, so the lock prompt is on screen.
        static void FaceFirstOneSidedLock(FirstPersonController player)
        {
            foreach (Lock padlock in FindObjectsByType<Lock>(FindObjectsInactive.Exclude))
            {
                if (!padlock.oneSided || padlock.glazing || padlock.GetComponent<Door>() == null) continue;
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
