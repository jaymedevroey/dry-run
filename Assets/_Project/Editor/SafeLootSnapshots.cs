using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using DryRun.Art;
using DryRun.Gear;
using DryRun.Heist;
using DryRun.Level;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Batch 05 in the level by night and by day, into Builds/Snapshots/b05_{night,day}_*.jpg: the shut safe; the safe from
    // where the player drills it with the drill seated at 0, 50 and 100 percent; the drilled face at 0.5 m with and without
    // the drill; the open safe with its trays; each loot piece where it lies; the bag beside the open safe. The player has
    // no torch in the game (the tool catalogue has none, GDD 12): night "_torch" views carry the night guard's own torch
    // light (its spot angle, range, colour and intensity) at the player's eye as the stand-in; "_level" views and every
    // day view have the level's lights only. Posed with the game's code (GearMounts, DrillRig, SafeDoor's open pose,
    // GearPresenter.BagPlace) on the level's GearKit prefabs.
    //   Unity -quit -executeMethod DryRun.EditorTools.SafeLootSnapshots.Capture
    public static class SafeLootSnapshots
    {
        const BindingFlags Private = BindingFlags.NonPublic | BindingFlags.Static;
        const float Eye = 1.65f, CrouchEye = 1.0f;
        static MethodInfo shot;
        static Light guardTorch;
        static bool night;
        static readonly List<string> report = new List<string>();

        public static void Capture()
        {
            MethodInfo apply = typeof(LevelSnapshot).GetMethod("ApplyPhase", Private);
            shot = typeof(LevelSnapshot).GetMethod("Shot", Private);
            if (apply == null || shot == null) throw new InvalidOperationException("LevelSnapshot.ApplyPhase or Shot not found");
            report.Clear();
            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                night = phase == LevelPhase.Night;
                EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
                Transform level = GameObject.Find("Level").transform;
                GearKit kit = level.GetComponentInChildren<GearKit>(true);
                if (kit == null || !kit.Complete) throw new InvalidOperationException("No complete GearKit in the level: rebuild it");
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                foreach (Civilian person in UnityEngine.Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude)) person.gameObject.SetActive(false);
                Guard guard = level.GetComponentInChildren<Guard>(true);
                if (night)
                {
                    guardTorch = guard != null && guard.eye != null ? guard.eye.GetComponent<Light>() : null;
                    if (guardTorch == null) throw new InvalidOperationException("No guard torch to copy");
                    report.Add($"torch stand-in: spot {guardTorch.spotAngle:0} deg, range {guardTorch.range:0.0} m, intensity {guardTorch.intensity:0.00}, colour {guardTorch.color}");
                }

                // The guard (and his torch) out of the strong room's views.
                if (guard != null) guard.gameObject.SetActive(false);
                Physics.SyncTransforms();

                Safe safe = level.GetComponentInChildren<Safe>(true);
                foreach (GameObject tray in safe.contents) tray.SetActive(false);
                Closed(safe);
                Drill(kit, safe);
                Open(kit, safe);
                Pieces(level);
            }

            System.IO.File.Delete("Builds/Snapshots/warmup.jpg");
            foreach (string line in report) Debug.Log("[DryRun] Safe and loot snapshots: " + line);
            Debug.Log("[DryRun] Safe and loot snapshots written to Builds/Snapshots");
        }

        // The shut safe as he finds it: from the strong room door, and from where he stands to work the dial.
        static void Closed(Safe safe)
        {
            Mount mount = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
            Vector3 stand = new Vector3(mount.Point.x, 0f, mount.Point.z) + mount.Normal * 0.9f;
            Shoot("b05_night_safe_closed_player_torch", stand + Vector3.up * Eye, mount.Point - Vector3.up * 0.3f, 75f, true);
            Shoot("b05_night_safe_closed_room_torch", new Vector3(7.6f, Eye, 12.2f), new Vector3(9.1f, 0.9f, 13.2f), 75f, true);
            Shoot("b05_night_safe_closed_room_level", new Vector3(7.6f, Eye, 12.2f), new Vector3(9.1f, 0.9f, 13.2f), 75f, false);
        }

        static void Drill(GearKit kit, Safe safe)
        {
            Mount mount = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
            var drill = new DrillRig(Spawn(kit.drill));
            drill.Place(mount);
            Transform safeMount = GearMounts.Find(safe.transform, GearMounts.SafeMountPoint);
            report.Add($"drill Mount_Point {drill.MountPoint.position:F4}, safe Mount_Point {safeMount.position:F4}, off {(drill.MountPoint.position - safeMount.position).magnitude * 1000f:F2} mm");
            // Where he stands to drill: 0.9 m out from the drill point, standing and crouched to the dial's height.
            Vector3 stand = new Vector3(mount.Point.x, 0f, mount.Point.z) + mount.Normal * 0.9f;
            Vector3 eye = stand + Vector3.up * Eye, low = stand + Vector3.up * CrouchEye;
            foreach (int percent in new[] { 0, 50, 100 })
            {
                drill.Pose(percent / 100f, 45f);
                Shoot($"b05_night_drill_{percent:000}_player_torch", eye, mount.Point - Vector3.up * 0.1f, 75f, true);
                Shoot($"b05_night_drill_{percent:000}_crouched_torch", low, mount.Point, 75f, true);
            }

            drill.Pose(0.5f, 45f);
            Shoot("b05_night_drill_050_player_level", eye, mount.Point - Vector3.up * 0.1f, 75f, false);

            // Drilled: the model's own drilled state (DamageMarks), at 0.5 m, with the drill still seated and without it.
            DamageMarks damage = safe.GetComponent<DamageMarks>();
            Show(damage, true);
            Vector3 along = Vector3.Cross(Vector3.up, mount.Normal).normalized;
            Vector3 close = mount.Point + (mount.Normal * 0.45f + along * 0.15f + Vector3.up * 0.15f).normalized * 0.5f;
            drill.Pose(1f, 45f);
            Shoot("b05_night_drilled_0.5m_drill_seated_torch", close, mount.Point, 55f, true);
            drill.Root.SetActive(false);
            Shoot("b05_night_drilled_0.5m_torch", close, mount.Point, 55f, true);
            Shoot("b05_night_drilled_0.5m_level", close, mount.Point, 55f, false);
            Shoot("b05_night_drilled_player_torch", eye, mount.Point - Vector3.up * 0.1f, 75f, true);
            Show(damage, false);
            UnityEngine.Object.DestroyImmediate(drill.Root);
        }

        static void Show(DamageMarks damage, bool drilled)
        {
            foreach (GameObject m in damage.marks) if (m != null) m.SetActive(drilled);
            if (damage.intact != null) foreach (GameObject m in damage.intact) if (m != null) m.SetActive(!drilled);
        }
        // SafeDoor's open pose, set by hand in edit mode (its Update does not run here).
        static void Open(GearKit kit, Safe safe)
        {
            SafeDoor door = safe.GetComponent<SafeDoor>();
            Quaternion shutDoor = door.doorPart.localRotation, shutHandle = door.handlePart.localRotation;
            Vector3[] shutBolts = door.bolts.Select(b => b.localPosition).ToArray();
            door.doorPart.localRotation = door.doorOpen;
            door.handlePart.localRotation = door.handleOpen;
            for (int i = 0; i < door.bolts.Length; i++) door.bolts[i].localPosition = door.boltsOpen[i];
            if (door.lods != null) door.lods.ForceLOD(0);
            foreach (GameObject tray in safe.contents) tray.SetActive(true);
            Physics.SyncTransforms();
            Bounds drawn = Union(door.doorPart.GetComponentsInChildren<MeshRenderer>());
            report.Add($"open door drawn {drawn.min:F3}..{drawn.max:F3} (metrics 8.309..8.996, 13.397..13.730)");

            Vector3 stand = new Vector3(8.68f, 0f, 13.12f);   // PreparedPlayer.TrayStand
            Vector3 middle = safe.contents[1].GetComponent<Collider>().bounds.center;
            Shoot("b05_night_safe_open_trays_torch", stand + Vector3.up * Eye, middle, 75f, true);
            Shoot("b05_night_safe_open_trays_crouched_torch", stand + Vector3.up * CrouchEye, middle, 75f, true);
            Shoot("b05_night_safe_open_trays_level", stand + Vector3.up * Eye, middle, 75f, false);
            Shoot("b05_night_trays_arm_torch", middle + new Vector3(-0.55f, 0.25f, -0.1f), middle, 60f, true);
            Shoot("b05_night_safe_open_room_torch", new Vector3(7.6f, Eye, 12.2f), new Vector3(9.1f, 0.9f, 13.2f), 75f, true);

            // The bag beside the open safe, put down where he stands to empty it.
            Vector3 feet = stand;
            if (Physics.Raycast(feet + Vector3.up, Vector3.down, out RaycastHit floor, 3f, ~0, QueryTriggerInteraction.Ignore)) feet.y = floor.point.y;
            foreach ((GameObject prefab, string name) in new[] { (kit.bagOpen, "open"), (kit.bagFull, "full") })
            {
                if (!GearPresenter.BagPlace(feet, middle, out Vector3 spot, out Quaternion rotation)) { report.Add("no floor for the bag"); break; }
                GameObject bag = Spawn(prefab);
                bag.transform.SetPositionAndRotation(spot, rotation);
                Shoot($"b05_night_bag_{name}_beside_open_safe_torch", new Vector3(7.7f, Eye, 12.4f), Vector3.Lerp(spot, middle, 0.4f), 70f, true);
                UnityEngine.Object.DestroyImmediate(bag);
            }

            foreach (GameObject tray in safe.contents) tray.SetActive(false);
            door.doorPart.localRotation = shutDoor;
            door.handlePart.localRotation = shutHandle;
            for (int i = 0; i < door.bolts.Length; i++) door.bolts[i].localPosition = shutBolts[i];
        }

        // Every other piece where the level has it, from where a player takes it, under the torch stand-in.
        static void Pieces(Transform level)
        {
            foreach (Loot item in level.GetComponentsInChildren<Loot>(true))
            {
                if (item.label == "jewellery tray") continue;
                Bounds b = item.GetComponent<Collider>().bounds;
                Vector3 from;
                switch (item.label)
                {
                    case "watch box": from = new Vector3(7.95f, 1.55f, b.center.z - 0.15f); break;
                    case "gold bar case": from = new Vector3(7.95f, 1.55f, b.center.z - 0.2f); break;
                    case "cash box": from = new Vector3(1.55f, 1.5f, b.center.z + 0.25f); break;
                    case "display watch": from = new Vector3(b.center.x - 0.25f, 1.25f, b.center.z + 0.55f); break;
                    default: from = b.center + new Vector3(-0.8f, 0.6f, 0f); break;
                }

                Shoot($"b05_night_{item.label.Replace(' ', '_')}_{b.center.z:0.0}_torch", from, b.center, 55f, true);
                float lowest = item.GetComponentsInChildren<MeshRenderer>().Where(r => r.enabled && !r.name.Contains("_LOD")).Select(r => r.bounds.min.y).DefaultIfEmpty(float.NaN).Min();
                report.Add($"{item.label} at {item.transform.position:F3}: box bottom {b.min.y:F4}, model lowest {lowest:F4}");
            }

            Shoot("b05_night_display_watch_street_torch", new Vector3(7.8f, 1.6f, -1.2f), new Vector3(7.8f, 0.94f, 0.5f), 40f, true);
        }

        static GameObject Spawn(GameObject prefab)
        {
            GameObject go = UnityEngine.Object.Instantiate(prefab);
            go.name = prefab.name;
            return go;
        }

        static Bounds Union(IEnumerable<Renderer> renderers)
        {
            Bounds b = default;
            bool first = true;
            foreach (Renderer r in renderers)
            {
                if (!r.enabled || !r.gameObject.activeInHierarchy) continue;
                if (first) { b = r.bounds; first = false; }
                else b.Encapsulate(r.bounds);
            }

            return b;
        }

        static void Shoot(string name, Vector3 eye, Vector3 target, float fov, bool torch)
        {
            if (!night)
            {
                torch = false;
                name = name.Replace("b05_night_", "b05_day_").Replace("_torch", "_level");
            }

            GameObject holder = null;
            if (torch)
            {
                holder = new GameObject("Torch Stand-in");
                Light light = holder.AddComponent<Light>();
                light.type = LightType.Spot;
                light.spotAngle = guardTorch.spotAngle;
                light.innerSpotAngle = guardTorch.innerSpotAngle;
                light.range = guardTorch.range;
                light.intensity = guardTorch.intensity;
                light.color = guardTorch.color;
                light.shadows = LightShadows.Soft;
                holder.transform.position = eye + Vector3.down * 0.15f + Vector3.Cross(Vector3.up, target - eye).normalized * 0.1f;
                holder.transform.LookAt(target);
            }

            Vector3 e = Quaternion.LookRotation(target - eye).eulerAngles;
            shot.Invoke(null, new object[] { name, eye, new Vector3(e.x, e.y, 0f), 0f, fov });
            if (holder != null) UnityEngine.Object.DestroyImmediate(holder);
        }
    }
}