using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using DryRun.Heist;
using DryRun.Level;
using UnityEngine;

namespace DryRun.UI
{
    // Automated look at the plan board in a built player: `DryRun.exe -planboard <folder>` seeds Session.Intel with a
    // representative set, loads the level in the Planning phase, saves one frame per storey tab, one with a selection,
    // a hover and a drawn route, and one over budget, then quits. A batch-mode editor renders nothing; this is how the
    // board gets looked at without a person playing.
    //
    // The seed is capture scaffolding, not game logic. Every IntelSubject in the scene is described through Describe();
    // kinds the level has no subject for yet get a hand-made record from the scene's own components, with the facts and
    // path the board expects (Room: bounds min and max; Camera: the two floor points at the ends of its sweep; Guard:
    // his route; Getaway: "price N"). A few things are left out on purpose, so the frames also show unknown space.
    public sealed class PlanBoardCapture : MonoBehaviour
    {
        static readonly string[] Unseen = { "Stockroom", "Utility", "Camera Strong Room" };

        string folder;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            string[] args = Environment.GetCommandLineArgs();
            int at = Array.IndexOf(args, "-planboard");
            if (at < 0 || at + 1 >= args.Length) return;
            var host = new GameObject("Plan Board Capture");
            DontDestroyOnLoad(host);
            host.AddComponent<PlanBoardCapture>().folder = args[at + 1];
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(folder);
            yield return Frames(5);

            Session.Begin(LevelPhase.Planning);
            int seeded = Seed(Session.Intel);
            Debug.Log($"[DryRun] Plan board capture: {seeded} records seeded");
            Session.Load(LevelPhase.Planning);
            yield return Frames(30);

            var board = FindAnyObjectByType<PlanBoard>();
            if (board == null || !board.IsOpen)
            {
                Debug.LogError("[DryRun] Plan board capture: the board did not open in the Planning phase");
                Application.Quit(1);
                yield break;
            }

            board.HoverLocked = true;
            PlanBoardModel model = board.Model;
            foreach (BoardStorey storey in model.Storeys.Storeys)
            {
                model.Tab = storey;
                yield return Shot(SheetFile(storey));
            }

            model.Tab = BoardStorey.Ground;
            model.Focus(new Vector3(5.5f, 0f, 8f), 2f);
            yield return Shot("planboard_ground_zoom.png");

            model.ChooseEntry("Entry/Back Door");
            model.ChooseGetaway("Getaway/Alley");
            model.ToggleTool(ToolId.LockPick);
            model.ToggleTool(ToolId.GlassCutter);
            foreach (Vector3 point in new[]
                     {
                         new Vector3(4.4f, 0f, 16.0f), new Vector3(4.4f, 0f, 13.2f), new Vector3(4.4f, 0f, 10.6f),
                         new Vector3(6.0f, 0f, 10.0f), new Vector3(7.6f, 0f, 10.5f), new Vector3(8.3f, 0f, 12.4f),
                     })
                model.AddRoutePoint(point);
            model.SelectedId = FirstOfKind(model.Intel, IntelKind.Safe);
            model.HoveredId = "Level/Security/Camera Corridor";
            yield return Shot("planboard_plan.png");

            model.ToggleTool(ToolId.LockPick);
            model.ToggleTool(ToolId.Drill);
            model.FitAll();
            model.HoveredId = "Getaway/Alley";
            model.SelectedId = "Getaway/Alley";
            yield return Shot("planboard_over_budget.png");

            Debug.Log("[DryRun] Plan board capture done: " + folder);
            Application.Quit();
        }

        // planboard_<storey>.png: planboard_basement.png, planboard_ground.png, planboard_first.png, planboard_basement_2.png.
        public static string SheetFile(BoardStorey storey) => "planboard_" + storey.Name.ToLowerInvariant().Replace(' ', '_') + ".png";

        static string FirstOfKind(Intel intel, IntelKind kind)
        {
            foreach (IntelRecord record in intel.OfKind(kind)) return record.id;
            return null;
        }

        // ---- the seed ----

        static int Seed(Intel intel)
        {
            storeys = StoreyLayout.FromLevel() ?? StoreyLayout.Default;
            var have = new HashSet<IntelKind>();
            foreach (IntelSubject subject in FindObjectsByType<IntelSubject>(FindObjectsInactive.Include))
            {
                IntelRecord record = subject.Describe();
                if (Skip(record.label)) continue;
                intel.Learn(record);
                have.Add(record.kind);
            }

            if (!have.Contains(IntelKind.Room))
                foreach (RoomVolume room in FindObjectsByType<RoomVolume>(FindObjectsInactive.Include))
                    Learn(intel, room.transform, IntelKind.Room, room.roomName, room.bounds.center, null, new[] { room.bounds.min, room.bounds.max });

            if (!have.Contains(IntelKind.Door) || !have.Contains(IntelKind.Entry))
                foreach (Lock padlock in FindObjectsByType<Lock>(FindObjectsInactive.Include))
                {
                    if (padlock.GetComponent<Safe>() != null) continue;
                    string name = padlock.gameObject.name;
                    bool entry = name == "Front Door" || name == "Back Door" || name == "Roof Hatch" || name == "Basement Window";
                    if (entry && !have.Contains(IntelKind.Entry))
                        intel.Learn(new IntelRecord
                        {
                            id = "Entry/" + name, kind = IntelKind.Entry, label = name, position = padlock.outsidePoint,
                            room = RoomAt(padlock.outsidePoint), facts = LockFacts(padlock),
                        });
                    else if (!entry && !have.Contains(IntelKind.Door))
                    {
                        var door = padlock.GetComponent<Door>();
                        Vector3 at = door != null ? door.DoorwayCenter : padlock.transform.position;
                        Learn(intel, padlock.transform, IntelKind.Door, name, at, LockFacts(padlock), null);
                    }
                }

            if (!have.Contains(IntelKind.Camera))
                foreach (SecurityCamera camera in FindObjectsByType<SecurityCamera>(FindObjectsInactive.Include))
                {
                    Vector3 p = camera.transform.position;
                    float reach = Mathf.Min(camera.range, (p.y - FloorUnder(p)) / Mathf.Tan(Mathf.Max(camera.pitch, 5f) * Mathf.Deg2Rad));
                    Vector3 End(float yaw) => new Vector3(p.x + Mathf.Sin(yaw * Mathf.Deg2Rad) * reach, FloorUnder(p), p.z + Mathf.Cos(yaw * Mathf.Deg2Rad) * reach);
                    Learn(intel, camera.transform, IntelKind.Camera, camera.gameObject.name, p, $"sweeps {camera.sweep * 2f:0} degrees every {camera.period:0} s",
                        new[] { End(camera.baseYaw - camera.sweep), End(camera.baseYaw + camera.sweep) });
                }

            if (!have.Contains(IntelKind.Guard))
                foreach (Guard guard in FindObjectsByType<Guard>(FindObjectsInactive.Include))
                    Learn(intel, guard.transform, IntelKind.Guard, "Night guard", guard.route[0], $"patrol loop of {guard.route.Length} stops, waits {guard.waitAtPoint:0} s at each",
                        (Vector3[])guard.route.Clone());

            if (!have.Contains(IntelKind.Loot))
                foreach (Loot loot in FindObjectsByType<Loot>(FindObjectsInactive.Include))
                {
                    if (loot.transform.parent != null && FindAnySafeHolding(loot.gameObject)) continue;
                    Learn(intel, loot.transform, IntelKind.Loot, loot.label, Centre(loot.gameObject), HeistState.Money(loot.value), null);
                }

            if (!have.Contains(IntelKind.Safe))
                foreach (Safe safe in FindObjectsByType<Safe>(FindObjectsInactive.Include))
                    Learn(intel, safe.transform, IntelKind.Safe, "Safe", Centre(safe.gameObject), "tier 3: the drill or the code", null);

            if (!have.Contains(IntelKind.KeyCard))
                foreach (KeyCard card in FindObjectsByType<KeyCard>(FindObjectsInactive.Include))
                    Learn(intel, card.transform, IntelKind.KeyCard, "Key card", Centre(card.gameObject), "level " + card.level, null);

            if (!have.Contains(IntelKind.FuseBox))
                foreach (FuseBox box in FindObjectsByType<FuseBox>(FindObjectsInactive.Include))
                    Learn(intel, box.transform, IntelKind.FuseBox, "Fuse box", Centre(box.gameObject), "cuts the power to cameras and lights", null);

            if (!have.Contains(IntelKind.Note))
                foreach (SafeCodeNote note in FindObjectsByType<SafeCodeNote>(FindObjectsInactive.Include))
                    Learn(intel, note.transform, IntelKind.Note, "Safe code note", Centre(note.gameObject), "code read: the safe opens without the note", null);

            if (!have.Contains(IntelKind.Getaway))
            {
                Getaway(intel, "Street", new Vector3(13.5f, 0f, -4.5f), 0);
                Getaway(intel, "Side street", new Vector3(16.5f, 0f, 16.1f), 800);
                Getaway(intel, "Alley", new Vector3(3.0f, 0f, 16.4f), 1500);
            }

            return intel.Count;
        }

        static bool FindAnySafeHolding(GameObject loot)
        {
            foreach (Safe safe in FindObjectsByType<Safe>(FindObjectsInactive.Include))
                if (safe.contents != null && Array.IndexOf(safe.contents, loot) >= 0) return true;
            return false;
        }

        static void Getaway(Intel intel, string label, Vector3 at, int price) =>
            intel.Learn(new IntelRecord { id = "Getaway/" + label, kind = IntelKind.Getaway, label = label, position = at, room = RoomAt(at), facts = "price " + price.ToString("N0", System.Globalization.CultureInfo.InvariantCulture) });

        static void Learn(Intel intel, Transform subject, IntelKind kind, string label, Vector3 at, string facts, Vector3[] path)
        {
            if (Skip(label) || Skip(subject.name)) return;
            // A camera hangs under the ceiling, where the room volume check would already find the roof.
            Vector3 feet = kind == IntelKind.Camera ? new Vector3(at.x, FloorUnder(at), at.z) : at;
            intel.Learn(new IntelRecord { id = PathOf(subject), kind = kind, label = label, position = at, room = RoomAt(feet), facts = facts, path = path });
        }

        static bool Skip(string label) => label != null && Array.IndexOf(Unseen, label) >= 0;

        static string LockFacts(Lock padlock)
        {
            var parts = new List<string>();
            if (padlock.glazing) parts.Add("glazing");
            parts.Add("tier " + padlock.tier);
            if (padlock.keyLevel > 0) parts.Add("card level " + padlock.keyLevel);
            else if (padlock.oneSided) parts.Add("opens by hand from inside");
            return string.Join(", ", parts);
        }

        static string RoomAt(Vector3 at)
        {
            RoomVolume room = RoomVolume.At(at);
            return room != null ? room.roomName : null;
        }

        static Vector3 Centre(GameObject thing)
        {
            var renderer = thing.GetComponentInChildren<Renderer>(true);
            return renderer != null ? renderer.bounds.center : thing.transform.position;
        }

        static StoreyLayout storeys = StoreyLayout.Default;

        static float FloorUnder(Vector3 p) => storeys.FloorOf(storeys.Of(p.y));

        static string PathOf(Transform t)
        {
            string path = t.name;
            for (Transform p = t.parent; p != null; p = p.parent) path = p.name + "/" + path;
            return path;
        }

        IEnumerator Shot(string file)
        {
            yield return null;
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
