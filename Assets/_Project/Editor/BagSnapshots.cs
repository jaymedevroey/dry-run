using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Reflection;
using DryRun.Gear;
using DryRun.Heist;
using DryRun.Level;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Batch 08b's loot bags in the level, into Builds/Snapshots/{night,day}_bag_*.jpg (docs/art-review/
    // Batch08_ToolsGear_UnityImport.md, "Batch 08b"). Placed as the game places them (GearPresenter.BagPlace on the
    // GearKit prefabs): the open bag by the safe and by the tray stand, the full bag by the safe, each from the player's
    // eye at 1.2 m and close from 0.5 m; the three bags in front of the workshop bench (ArtSnapshots.Kit's spots) with
    // batch 08's folded bag beside the two new ones; and the full and open bag by the safe at night, close under a raking
    // light from the side and from the end, with and without the unique map. Each placed bag's lowest point against the floor under it goes to the log.
    //   Unity -quit -executeMethod DryRun.EditorTools.BagSnapshots.Capture
    public static class BagSnapshots
    {
        const BindingFlags Private = BindingFlags.NonPublic | BindingFlags.Static;
        const float Eye = 1.65f;
        static MethodInfo shot;
        static readonly List<string> report = new List<string>();

        // ArtSnapshots.Kit's bag spots on the workshop floor in front of the bench.
        static readonly (string model, Vector3 at)[] Bench =
        {
            ("SM_Gear_Bag_Folded", new Vector3(8.15f, 0.0039f, 9.25f)),
            ("SM_Gear_Bag_Open", new Vector3(8.6f, 0f, 7.75f)),
            ("SM_Gear_Bag_Full", new Vector3(8.6f, 0f, 8.85f)),
        };

        public static void Capture()
        {
            MethodInfo apply = typeof(LevelSnapshot).GetMethod("ApplyPhase", Private);
            shot = typeof(LevelSnapshot).GetMethod("Shot", Private);
            if (apply == null || shot == null) throw new InvalidOperationException("LevelSnapshot.ApplyPhase or Shot not found");
            report.Clear();
            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
                Transform level = GameObject.Find("Level").transform;
                GearKit kit = level.GetComponentInChildren<GearKit>(true);
                if (kit == null || !kit.Complete) throw new InvalidOperationException("No complete GearKit in the level: rebuild it");
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                foreach (Civilian person in UnityEngine.Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude)) person.gameObject.SetActive(false);
                Physics.SyncTransforms();
                string p = phase == LevelPhase.Day ? "day_bag_" : "night_bag_";
                Safe safe = level.GetComponentInChildren<Safe>(true);
                foreach (GameObject t in safe.contents) t.SetActive(true);

                // By the safe: the player at the open door, a meter out, taking the first tray (as GearSnapshots.Bag).
                Mount mount = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
                Vector3 feet = Floor(new Vector3(mount.Point.x, 0f, mount.Point.z) + mount.Normal * 1.0f);
                safe.contents[0].SetActive(false);
                Placed(kit.bagOpen, feet, safe.contents[0].transform.position, p + "open_safe", phase);
                Placed(kit.bagFull, feet, safe.contents[0].transform.position, p + "full_safe", phase);
                safe.contents[0].SetActive(true);

                // By the tray stand: the player west of it, facing the middle tray.
                Vector3 tray = safe.contents[1].transform.position;
                Vector3 trayFeet = Floor(new Vector3(tray.x - 0.6f, 0f, tray.z));
                safe.contents[1].SetActive(false);
                Placed(kit.bagOpen, trayFeet, tray, p + "open_trays", phase);
                safe.contents[1].SetActive(true);
                foreach (GameObject t in safe.contents) t.SetActive(false);
                if (phase == LevelPhase.Night)
                {
                    Raking(kit.bagFull, feet, safe.contents[0].transform.position, p + "full");
                    Raking(kit.bagOpen, feet, safe.contents[0].transform.position, p + "open");
                }

                BenchViews(p, phase);
            }

            System.IO.File.Delete("Builds/Snapshots/warmup.jpg");
            foreach (string line in report) Debug.Log("[DryRun] Bag snapshots: " + line);
            Debug.Log("[DryRun] Bag snapshots written to Builds/Snapshots");
        }

        static Vector3 Floor(Vector3 at)
        {
            if (Physics.Raycast(at + Vector3.up, Vector3.down, out RaycastHit hit, 3f, ~0, QueryTriggerInteraction.Ignore)) at.y = hit.point.y;
            return at;
        }

        static void Placed(GameObject prefab, Vector3 feet, Vector3 toward, string name, LevelPhase phase)
        {
            if (!GearPresenter.BagPlace(feet, toward, out Vector3 spot, out Quaternion rotation))
                throw new InvalidOperationException("No floor for the bag: " + name);
            GameObject bag = Spawn(prefab);
            bag.transform.SetPositionAndRotation(spot, rotation);
            Contact(bag, name);
            Vector3 centre = Centre(bag);
            // The player's side of the bag: from the bag toward his feet.
            Vector3 side = feet - spot;
            side.y = 0f;
            side = side.sqrMagnitude > 1e-4f ? side.normalized : Vector3.forward;
            Shoot(name + "_eye_1.2m", new Vector3(centre.x, feet.y + Eye, centre.z) + side * 1.2f, centre);
            Shoot(name + "_close_0.5m", centre + (side * 0.35f + Vector3.up * 0.36f).normalized * 0.5f, centre, 60f);
            UnityEngine.Object.DestroyImmediate(bag);
        }

        static void BenchViews(string p, LevelPhase phase)
        {
            var bags = new List<GameObject>();
            var problems = new List<string>();
            foreach (var item in Bench)
            {
                GameObject bag = GearPass.Instantiate(item.model, null, item.at, Quaternion.identity, false, problems);
                if (bag != null) { bags.Add(bag); Contact(bag, p + "bench " + item.model); }
            }

            foreach (string problem in problems) Debug.LogError("[DryRun] " + problem);
            Physics.SyncTransforms();
            Vector3 middle = new Vector3(8.45f, 0.15f, 8.5f);
            Shoot(p + "bench_three", new Vector3(6.95f, Eye, 8.5f), middle, 75f);
            Shoot(p + "bench_three_low", new Vector3(7.35f, 0.75f, 8.7f), new Vector3(8.4f, 0.12f, 8.6f), 70f);
            Shoot(p + "bench_folded_full", new Vector3(7.45f, 0.95f, 9.1f), new Vector3(8.4f, 0.12f, 9.05f), 55f);

            foreach (GameObject bag in bags) UnityEngine.Object.DestroyImmediate(bag);
        }

        // Close (0.5 m) under one raking spot, 6 cm over the floor beside the bag's long side and then from above its
        // end, the strong room as at night: each with the unique map and with the map switched off on the same materials.
        static void Raking(GameObject prefab, Vector3 feet, Vector3 toward, string name)
        {
            if (!GearPresenter.BagPlace(feet, toward, out Vector3 spot, out Quaternion rotation)) return;
            GameObject bag = Spawn(prefab);
            bag.transform.SetPositionAndRotation(spot, rotation);
            Vector3 c = Centre(bag);
            Vector3 right = bag.transform.right, forward = bag.transform.forward;
            var lights = new (string tag, Vector3 at)[]
            {
                ("side", new Vector3(c.x, spot.y + 0.06f, c.z) + right * 0.9f),
                ("end", c + forward * 0.9f + Vector3.up * 0.35f),
            };
            Vector3 eye = c + (right * 0.55f + forward * 0.25f + Vector3.up * 0.55f).normalized * 0.5f;
            foreach (var l in lights)
            {
                var holder = new GameObject("Raking Light");
                var light = holder.AddComponent<Light>();
                light.type = LightType.Spot;
                light.spotAngle = 80f;
                light.range = 3f;
                light.intensity = 1.2f;
                light.color = new Color(1f, 0.97f, 0.92f);
                light.shadows = LightShadows.Soft;
                holder.transform.position = l.at;
                holder.transform.LookAt(c);
                Shoot($"{name}_raking_{l.tag}_map", eye, c, 60f);
                var saved = new Dictionary<Renderer, Material[]>();
                foreach (MeshRenderer r in bag.GetComponentsInChildren<MeshRenderer>(true))
                {
                    saved[r] = r.sharedMaterials;
                    r.sharedMaterials = r.sharedMaterials.Select(m =>
                    {
                        if (m == null || !m.IsKeywordEnabled("_BAGNORMALMAP")) return m;
                        var copy = new Material(m);
                        copy.DisableKeyword("_BAGNORMALMAP");
                        return copy;
                    }).ToArray();
                }

                Shoot($"{name}_raking_{l.tag}_nomap", eye, c, 60f);
                foreach (var kv in saved) kv.Key.sharedMaterials = kv.Value;
                UnityEngine.Object.DestroyImmediate(holder);
            }

            UnityEngine.Object.DestroyImmediate(bag);
        }

        static Vector3 Centre(GameObject bag)
        {
            Renderer[] rs = bag.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.enabled && !r.name.Contains("_LOD")).ToArray();
            Bounds b = rs[0].bounds;
            foreach (Renderer r in rs) b.Encapsulate(r.bounds);
            return b.center;
        }

        // The bag's lowest point (LOD0, upright) against the floor under its pivot.
        static void Contact(GameObject bag, string name)
        {
            float lowest = bag.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.enabled && !r.name.Contains("_LOD")).Min(r => r.bounds.min.y);
            Physics.SyncTransforms();
            bool hit = Physics.Raycast(bag.transform.position + Vector3.up * 0.3f, Vector3.down, out RaycastHit floor, 1f, ~0, QueryTriggerInteraction.Ignore);
            report.Add(string.Format(CultureInfo.InvariantCulture, "{0} ({1}) at {2}: lowest point {3:F4}, floor {4}, gap {5}", name, bag.name,
                bag.transform.position.ToString("F3"), lowest, hit ? floor.point.y.ToString("F4", CultureInfo.InvariantCulture) : "none",
                hit ? ((lowest - floor.point.y) * 1000f).ToString("F1", CultureInfo.InvariantCulture) + " mm" : "-"));
        }

        static GameObject Spawn(GameObject prefab)
        {
            GameObject go = UnityEngine.Object.Instantiate(prefab);
            go.name = prefab.name;
            return go;
        }

        static void Shoot(string name, Vector3 eye, Vector3 target, float fov = 75f)
        {
            Vector3 e = Quaternion.LookRotation(target - eye).eulerAngles;
            shot.Invoke(null, new object[] { name, eye, new Vector3(e.x, e.y, 0f), 0f, fov });
        }
    }
}
