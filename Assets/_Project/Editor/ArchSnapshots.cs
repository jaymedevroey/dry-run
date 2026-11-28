using System;
using System.Collections.Generic;
using System.Reflection;
using DryRun.Art;
using DryRun.Heist;
using DryRun.Level;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Batch 06 in the level by night and by day, into Builds/Snapshots/b06_{night,day}_*.jpg, with the level's own lights
    // (no stand-in torch): the shopfront and the front door from the street and from inside (the door sign follows the
    // phase), the shop windows and the door pane whole, cracked and smashed; the stair from the landing and from the
    // basement; the roof hatch shut, ajar and open from the roof and from the staff room; the caged ladder from the alley;
    // the light well with the grate shut and lifted, and the basement window whole, cut and broken from the well and from
    // the utility. The states are posed in edit mode the way the runtime components (Scripts/Art) pose them.
    //   Unity -quit -executeMethod DryRun.EditorTools.ArchSnapshots.Capture
    public static class ArchSnapshots
    {
        const BindingFlags Private = BindingFlags.NonPublic | BindingFlags.Static;
        const float Eye = 1.65f;
        static MethodInfo shot;
        static bool night;

        public static void Capture()
        {
            MethodInfo apply = typeof(LevelSnapshot).GetMethod("ApplyPhase", Private);
            shot = typeof(LevelSnapshot).GetMethod("Shot", Private);
            if (apply == null || shot == null) throw new InvalidOperationException("LevelSnapshot.ApplyPhase or Shot not found");
            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                night = phase == LevelPhase.Night;
                EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
                Transform level = GameObject.Find("Level").transform;
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                foreach (Civilian person in UnityEngine.Object.FindObjectsByType<Civilian>(FindObjectsInactive.Exclude)) person.gameObject.SetActive(false);
                Guard guard = level.GetComponentInChildren<Guard>(true);
                if (guard != null) guard.gameObject.SetActive(false);
                Physics.SyncTransforms();

                Shopfront(level);
                Stair();
                Hatch(level);
                Shoot("alley_roof_ladder", new Vector3(3.6f, Eye, 17.2f), new Vector3(1.8f, 2.4f, 14.1f), 70f);
                Well(level);
            }

            System.IO.File.Delete("Builds/Snapshots/warmup.jpg");
            Debug.Log("[DryRun] Architecture snapshots written to Builds/Snapshots");
        }

        static void Shopfront(Transform level)
        {
            foreach (PhaseSign sign in level.GetComponentsInChildren<PhaseSign>(true))
                if (sign.sign != null) sign.sign.localRotation = night ? sign.open * Quaternion.AngleAxis(180f, sign.axis) : sign.open;
            var panes = new List<PaneStates>(level.GetComponentsInChildren<PaneStates>(true));
            Shoot("shopfront_street", new Vector3(5f, Eye, -5f), new Vector3(5f, 1.5f, 0f), 75f);
            Shoot("front_door_street", new Vector3(5.1f, Eye, -2.2f), new Vector3(5f, 1.2f, 0f), 60f);
            Shoot("front_door_street_scouting", new Vector3(5.0f, Eye, -1.0f), new Vector3(5f, 1.4f, 6f), 70f);
            Shoot("shopfront_inside", new Vector3(5f, Eye, 5.2f), new Vector3(5f, 1.4f, 0f), 75f);
            Shoot("front_door_inside", new Vector3(4.9f, Eye, 2.2f), new Vector3(5f, 1.2f, 0f), 60f);
            foreach (PaneStates.State state in new[] { PaneStates.State.Cracked, PaneStates.State.Broken })
            {
                foreach (PaneStates p in panes) Pose(p, state);
                string s = state.ToString().ToLowerInvariant();
                Shoot("shopfront_street_glass_" + s, new Vector3(5f, Eye, -3.5f), new Vector3(5f, 1.3f, 0f), 80f);
                Shoot("window_east_glass_" + s + "_2.5m", new Vector3(7.4f, Eye, -2.5f), new Vector3(7.7f, 1.2f, 0f), 60f);
                Shoot("front_door_glass_" + s + "_inside", new Vector3(4.9f, Eye, 2.0f), new Vector3(5f, 1.2f, 0f), 60f);
            }

            foreach (PaneStates p in panes) Pose(p, PaneStates.State.Intact);
        }

        static void Pose(PaneStates p, PaneStates.State state)
        {
            if (p.intact != null) p.intact.SetActive(state == PaneStates.State.Intact);
            if (p.cracked != null) p.cracked.SetActive(state == PaneStates.State.Cracked);
            if (p.broken != null) p.broken.SetActive(state == PaneStates.State.Broken);
        }

        static void Stair()
        {
            Shoot("stair_from_landing", new Vector3(6.0f, Eye, 13.7f), new Vector3(6.0f, -1.6f, 10.2f), 75f);
            Shoot("stair_from_basement", new Vector3(6.1f, -2.6f + Eye, 8.6f), new Vector3(6.0f, -0.8f, 12.2f), 75f);
        }

        static void Hatch(Transform level)
        {
            HatchStates hatch = level.Find("Traversals/Roof Hatch/SM_Roof_Hatch_A").GetComponent<HatchStates>();
            Vector3 roof = new Vector3(2.7f, 3.2f + Eye, 11.6f), below = new Vector3(2.9f, Eye, 12.5f);
            Vector3 lid = new Vector3(0.75f, 3.45f, 13.05f);
            Quaternion rest = hatch.cover.localRotation;
            Vector3 restAt = hatch.cover.localPosition;
            typeof(HatchStates).GetMethod("Awake", BindingFlags.NonPublic | BindingFlags.Instance)?.Invoke(hatch, null);
            foreach ((string name, float angle, bool coverOnly) in new[] { ("shut", 0f, true), ("ajar", hatch.ajarAngle, true), ("open", 88f, false) })
            {
                Quaternion turn = Quaternion.AngleAxis(angle, hatch.door.axis);
                if (coverOnly)
                {
                    hatch.door.pivot.localRotation = Quaternion.identity;
                    hatch.cover.localPosition = turn * restAt;
                    hatch.cover.localRotation = turn * rest;
                }
                else
                {
                    hatch.cover.localPosition = restAt;
                    hatch.cover.localRotation = rest;
                    hatch.door.pivot.localRotation = turn;
                }

                Struts(hatch);
                Shoot("hatch_" + name + "_roof", roof, lid, 65f);
                Shoot("hatch_" + name + "_staff_room", below, new Vector3(0.75f, 3.0f, 13.05f), 70f);
            }

            hatch.cover.localPosition = restAt;
            hatch.cover.localRotation = rest;
            hatch.door.pivot.localRotation = Quaternion.identity;
        }

        // HatchStates aims the struts in LateUpdate; in edit mode the snapshot aims them once the same way.
        static void Struts(HatchStates hatch)
        {
            MethodInfo late = typeof(HatchStates).GetMethod("LateUpdate", BindingFlags.NonPublic | BindingFlags.Instance);
            if (late == null) return;
            Quaternion r = hatch.cover.localRotation;
            Vector3 p = hatch.cover.localPosition;
            late.Invoke(hatch, null);
            hatch.cover.localRotation = r;
            hatch.cover.localPosition = p;
        }

        static void Well(Transform level)
        {
            Door grate = level.Find("Traversals/Basement Window/Well Grate").GetComponent<Door>();
            WindowStates window = level.Find("Traversals/Basement Window/SM_Window_Basement_A").GetComponent<WindowStates>();
            Vector3 alley = new Vector3(6.6f, Eye, 15.9f), pane = new Vector3(8.35f, -0.65f, 14.0f);
            Shoot("well_grate_shut", alley, new Vector3(8.35f, 0f, 14.55f), 70f);
            grate.pivot.localRotation = Quaternion.AngleAxis(grate.openAngle, grate.axis);
            Shoot("well_grate_lifted", alley, new Vector3(8.35f, -0.2f, 14.55f), 70f);
            foreach (WindowStates.State state in new[] { WindowStates.State.Intact, WindowStates.State.Cut, WindowStates.State.Broken })
            {
                if (window.intact != null) window.intact.SetActive(state == WindowStates.State.Intact);
                if (window.cut != null) window.cut.SetActive(state == WindowStates.State.Cut);
                if (window.broken != null) window.broken.SetActive(state == WindowStates.State.Broken);
                if (window.splinters != null) window.splinters.SetActive(state == WindowStates.State.Broken);
                string s = state.ToString().ToLowerInvariant();
                Shoot("well_window_" + s + "_in_well", new Vector3(8.2f, -0.35f, 14.85f), pane, 70f);
                Shoot("well_window_" + s + "_from_alley", new Vector3(8.0f, Eye, 15.9f), pane, 60f);
                Shoot("well_window_" + s + "_from_utility", new Vector3(8.3f, -2.6f + Eye, 12.4f), new Vector3(8.35f, -0.7f, 14.0f), 70f);
            }

            grate.pivot.localRotation = Quaternion.identity;
        }

        static void Shoot(string name, Vector3 eye, Vector3 target, float fov)
        {
            Vector3 e = Quaternion.LookRotation(target - eye).eulerAngles;
            shot.Invoke(null, new object[] { (night ? "b06_night_" : "b06_day_") + name, eye, new Vector3(e.x, e.y, 0f), 0f, fov });
        }
    }
}
