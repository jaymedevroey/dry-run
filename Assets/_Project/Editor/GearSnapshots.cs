using System;
using System.Collections.Generic;
using System.Reflection;
using DryRun.Art;
using DryRun.Gear;
using DryRun.Heist;
using DryRun.Level;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // The runtime gear presenter's states in the level, into Builds/Snapshots/{night,day}_gear_*.jpg: the drill on the safe
    // at 0, 50 and 100 percent of the hold, the cutter mid-cut and the disc out, the bag open by the safe and full. Posed
    // with the presenter's own code (GearMounts, DrillRig, CutterRig, GearPresenter.BagPlace) on the level's GearKit
    // prefabs; camera and phase through LevelSnapshot (reached by reflection, as ArtSnapshots does).
    //   Unity -quit -executeMethod DryRun.EditorTools.GearSnapshots.Capture
    public static class GearSnapshots
    {
        const BindingFlags Private = BindingFlags.NonPublic | BindingFlags.Static;
        const float Eye = 1.65f;

        public static void Capture()
        {
            MethodInfo apply = typeof(LevelSnapshot).GetMethod("ApplyPhase", Private);
            MethodInfo shot = typeof(LevelSnapshot).GetMethod("Shot", Private);
            if (apply == null || shot == null) throw new InvalidOperationException("LevelSnapshot.ApplyPhase or Shot not found");
            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
                Transform level = GameObject.Find("Level").transform;
                GearKit kit = level.GetComponentInChildren<GearKit>(true);
                if (kit == null || !kit.Complete) throw new InvalidOperationException("No complete GearKit in the level: rebuild it");
                // As ArtSnapshots: the phase twice around a first render (reflection probes and the probe scenario).
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                foreach (Civilian person in UnityEngine.Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude)) person.gameObject.SetActive(false);
                Physics.SyncTransforms();
                string p = phase == LevelPhase.Day ? "day_gear_" : "night_gear_";
                Drill(kit, level, p, shot);
                Cutter(kit, level, p, shot);
                Bag(kit, level, p, shot);
            }

            System.IO.File.Delete("Builds/Snapshots/warmup.jpg");
            Debug.Log("[DryRun] Gear snapshots written to Builds/Snapshots");
        }

        static void Drill(GearKit kit, Transform level, string prefix, MethodInfo shot)
        {
            Safe safe = level.GetComponentInChildren<Safe>(true);
            Mount mount = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
            Vector3 along = Vector3.Cross(Vector3.up, mount.Normal).normalized;
            // The trays stay inactive in the game until the safe opens (Safe.Awake); the saved scene has them showing.
            foreach (GameObject tray in safe.contents) tray.SetActive(false);
            var drill = new DrillRig(Spawn(kit.drill));
            drill.Place(mount);
            GameObject bits = Spawn(kit.bitCase);
            BitCaseRig.Pose(bits);
            if (GearPresenter.BitCasePlace(mount, 0f, out Vector3 caseAt, out Quaternion caseRotation)) bits.transform.SetPositionAndRotation(caseAt, caseRotation);
            else bits.SetActive(false);
            Vector3 work = mount.Point + mount.Normal * 0.2f - Vector3.up * 0.08f;
            Vector3 close = mount.Point + mount.Normal * 0.8f - along * 0.45f + Vector3.up * 0.1f;
            Vector3 player = new Vector3(mount.Point.x, 0f, mount.Point.z) + mount.Normal * 1.0f + Vector3.up * Eye;
            foreach (int percent in new[] { 0, 50, 100 })
            {
                drill.Pose(percent / 100f, 45f);
                Shoot(shot, $"{prefix}drill_{percent:000}", close, work, 50f);
            }

            drill.Pose(0.5f, 45f);
            Shoot(shot, prefix + "drill_050_player", player, mount.Point - Vector3.up * 0.1f, 75f);
            Shoot(shot, prefix + "drill_050_side", mount.Point + along * 0.6f + mount.Normal * 0.12f, mount.Point + mount.Normal * 0.12f, 50f);
            if (bits.activeSelf)
            {
                Vector3 c = bits.transform.position;
                // From the room side of the case (toward the drill's other side), so the camera stays inside the room.
                float side = Vector3.Dot(c - mount.Point, along) >= 0f ? 1f : -1f;
                Shoot(shot, prefix + "drill_050_bit_case", c + mount.Normal * 0.55f - along * side * 0.3f + Vector3.up * 0.55f, c, 45f);
            }
            UnityEngine.Object.DestroyImmediate(drill.Root);
            UnityEngine.Object.DestroyImmediate(bits);
        }

        static void Cutter(GearKit kit, Transform level, string prefix, MethodInfo shot)
        {
            TraversalLink window = level.Find("Traversals/Basement Window").GetComponent<TraversalLink>();
            Vector3 alley = new Vector3(7f, Eye, 14.6f);
            if (!GearMounts.CutPoint(window, alley, out Mount mount)) throw new InvalidOperationException("No cut mark on the basement window");
            Vector3 along = Vector3.Cross(Vector3.up, mount.Normal).normalized;
            var cutter = new CutterRig(Spawn(kit.cutter));
            cutter.Place(mount);
            cutter.Pose(0.5f);
            Vector3 close = mount.Point + mount.Normal * 0.55f + along * 0.25f + Vector3.up * 0.2f;
            Shoot(shot, prefix + "cutter_050", close, mount.Point, 50f);
            Shoot(shot, prefix + "cutter_050_player", alley, mount.Point, 75f);

            // Through: the hole decal shows, the disc rides on the cup and the cutter is set down on the floor below.
            DamageMarks marks = window.GetComponent<DamageMarks>();
            foreach (GameObject mark in marks.marks) mark.SetActive(true);
            cutter.Pose(0f);
            cutter.ShowDisc(true);
            if (!GearPresenter.SetDownPlace(mount, out Vector3 setAt, out Quaternion setRotation)) throw new InvalidOperationException("No floor below the cut");
            cutter.SetDown(setAt, setRotation);
            Vector3 floor = setAt;
            Shoot(shot, prefix + "cutter_disc_out", floor + mount.Normal * 0.45f + along * 0.3f + Vector3.up * 0.75f, Vector3.Lerp(floor, mount.Point, 0.5f), 55f);
            Shoot(shot, prefix + "cutter_disc_out_player", alley, Vector3.Lerp(floor, mount.Point, 0.5f), 75f);
            foreach (GameObject mark in marks.marks) mark.SetActive(false);
            UnityEngine.Object.DestroyImmediate(cutter.Root);
        }

        static void Bag(GearKit kit, Transform level, string prefix, MethodInfo shot)
        {
            Safe safe = level.GetComponentInChildren<Safe>(true);
            Mount mount = GearMounts.DrillPoint(safe, safe.transform.position + Vector3.left * 3f);
            Vector3 feet = new Vector3(mount.Point.x, 0f, mount.Point.z) + mount.Normal * 1.0f;
            if (Physics.Raycast(feet + Vector3.up, Vector3.down, out RaycastHit hit, 3f, ~0, QueryTriggerInteraction.Ignore)) feet.y = hit.point.y;
            foreach (GameObject tray in safe.contents) tray.SetActive(true);
            safe.contents[0].SetActive(false);
            if (!GearPresenter.BagPlace(feet, safe.contents[0].transform.position, out Vector3 spot, out Quaternion rotation))
                throw new InvalidOperationException("No floor for the bag by the safe");
            Vector3 eye = feet + Vector3.up * Eye;
            Vector3 high = feet - mount.Normal * 0.2f + (spot - feet).normalized * -0.6f + Vector3.up * 1.9f;
            foreach ((GameObject prefab, string name) in new[] { (kit.bagOpen, "bag_open_safe"), (kit.bagFull, "bag_full_safe") })
            {
                GameObject bag = Spawn(prefab);
                bag.transform.SetPositionAndRotation(spot, rotation);
                Shoot(shot, prefix + name, high, spot + Vector3.up * 0.2f, 60f);
                Shoot(shot, prefix + name + "_player", eye, spot + Vector3.up * 0.15f, 75f);
                UnityEngine.Object.DestroyImmediate(bag);
            }

            foreach (GameObject tray in safe.contents) tray.SetActive(false);
        }

        static GameObject Spawn(GameObject prefab)
        {
            GameObject go = UnityEngine.Object.Instantiate(prefab);
            go.name = prefab.name;
            return go;
        }

        static void Shoot(MethodInfo shot, string name, Vector3 eye, Vector3 target, float fov)
        {
            Vector3 e = Quaternion.LookRotation(target - eye).eulerAngles;
            shot.Invoke(null, new object[] { name, eye, new Vector3(e.x, e.y, 0f), 0f, fov });
        }
    }
}
