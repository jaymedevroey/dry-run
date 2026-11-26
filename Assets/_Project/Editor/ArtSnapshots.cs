using System;
using System.Reflection;
using DryRun.Heist;
using DryRun.Level;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DryRun.EditorTools
{
    // Close views of the Blender models in the level, day and night, into Builds/Snapshots/art_*.jpg, through
    // LevelSnapshot's own camera and phase set-up (reached by reflection: that file belongs to the lighting package).
    // Includes the hinged leaves at full swing and the grilles down. Camera points avoid the guard's first rota point. Run after LevelSnapshot.Capture or on its own.
    public static class ArtSnapshots
    {
        static readonly (string name, Vector3 eye, Vector3 euler, string open, float angle)[] Views =
        {
            ("art_showroom_island", new Vector3(6.2f, 1.65f, 1.7f), new Vector3(24f, -30f, 0f), null, 0f),
            ("art_counter_west", new Vector3(2.6f, 1.6f, 2.0f), new Vector3(22f, -60f, 0f), null, 0f),
            ("art_counter_east_till", new Vector3(6.4f, 1.6f, 2.2f), new Vector3(18f, 50f, 0f), null, 0f),
            ("art_till_customer", new Vector3(6.6f, 1.65f, 3.9f), new Vector3(20f, 20f, 0f), null, 0f),
            ("art_window_west_inside", new Vector3(2.6f, 1.65f, 3.2f), new Vector3(10f, 200f, 0f), null, 0f),
            ("art_showcase_west_open", new Vector3(3.4f, 1.55f, 2.6f), new Vector3(15f, 215f, 0f), "Ground/Props/Window West/Showcase West", 90f),
            ("art_showcase_east_open", new Vector3(7.0f, 1.55f, 2.4f), new Vector3(15f, 150f, 0f), "Ground/Props/Window East/Showcase East", 90f),
            ("art_front_door_inside", new Vector3(6.6f, 1.65f, 2.6f), new Vector3(8f, 215f, 0f), null, 0f),
            ("art_front_door_open_in", new Vector3(5.6f, 1.6f, 2.4f), new Vector3(12f, 200f, 0f), "Doors/Front Door", -90f),
            ("art_front_door_hinge_in", new Vector3(4.95f, 1.1f, 0.75f), new Vector3(30f, 235f, 0f), "Doors/Front Door", -90f),
            ("art_front_door_street", new Vector3(5.3f, 1.65f, -2.6f), new Vector3(6f, 0f, 0f), null, 0f),
            ("art_front_door_open_out", new Vector3(5.6f, 1.6f, -2.4f), new Vector3(12f, -20f, 0f), "Doors/Front Door", 90f),
            ("art_grille_west_down_street", new Vector3(2.0f, 1.65f, -2.2f), new Vector3(8f, 0f, 0f), "Security/Alarm/Grille West", 0f),
            ("art_grille_east_down_inside", new Vector3(8.0f, 1.65f, 2.2f), new Vector3(15f, 180f, 0f), "Security/Alarm/Grille East", 0f),
            ("art_consultation", new Vector3(3.2f, 1.6f, 7.3f), new Vector3(24f, -55f, 0f), null, 0f),
        };

        const BindingFlags Private = BindingFlags.NonPublic | BindingFlags.Static;

        public static void Capture()
        {
            EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
            Transform level = GameObject.Find("Level").transform;
            MethodInfo apply = typeof(LevelSnapshot).GetMethod("ApplyPhase", Private);
            MethodInfo shot = typeof(LevelSnapshot).GetMethod("Shot", Private);
            if (apply == null || shot == null) throw new InvalidOperationException("LevelSnapshot.ApplyPhase or Shot not found");
            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                foreach (var view in Views)
                {
                    Transform moving = view.open != null ? level.Find(view.open) : null;
                    Door door = moving != null ? moving.GetComponent<Door>() : null;
                    Shutter shutter = moving != null ? moving.GetComponent<Shutter>() : null;
                    Quaternion closed = door != null ? door.pivot.localRotation : Quaternion.identity;
                    Vector3 up = shutter != null ? shutter.leaf.localPosition : Vector3.zero;
                    if (door != null) door.pivot.localRotation = Quaternion.AngleAxis(view.angle, door.axis);
                    if (shutter != null) shutter.leaf.localPosition = shutter.downPosition;
                    shot.Invoke(null, new object[] { (phase == LevelPhase.Day ? "day_" : "night_") + view.name, view.eye, view.euler, 0f, 75f });
                    if (door != null) door.pivot.localRotation = closed;
                    if (shutter != null) shutter.leaf.localPosition = up;
                }
            }

            System.IO.File.Delete("Builds/Snapshots/warmup.jpg");
            apply.Invoke(null, new object[] { level, LevelPhase.Night });
            Debug.Log("[DryRun] Art snapshots written to Builds/Snapshots");
        }
    }
}
