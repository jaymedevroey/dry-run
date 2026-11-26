using System;
using System.Collections.Generic;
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
            ("art_front_door_open_in", new Vector3(5.6f, 1.6f, 2.4f), new Vector3(12f, 200f, 0f), "Doors/Front Door", 90f),
            ("art_front_door_hinge_in", new Vector3(4.95f, 1.1f, 0.75f), new Vector3(30f, 235f, 0f), "Doors/Front Door", 90f),
            ("art_front_door_street", new Vector3(5.3f, 1.65f, -2.6f), new Vector3(6f, 0f, 0f), null, 0f),
            ("art_front_door_open_out", new Vector3(5.6f, 1.6f, -2.4f), new Vector3(12f, -20f, 0f), "Doors/Front Door", 90f),
            ("art_grille_west_down_street", new Vector3(2.0f, 1.65f, -2.2f), new Vector3(8f, 0f, 0f), "Security/Alarm/Grille West", 0f),
            ("art_grille_east_down_inside", new Vector3(8.0f, 1.65f, 2.2f), new Vector3(15f, 180f, 0f), "Security/Alarm/Grille East", 0f),
            ("art_consultation", new Vector3(3.2f, 1.6f, 7.3f), new Vector3(24f, -55f, 0f), null, 0f),
        };

        // Batch 02 doors (and the front door) in the level: the corridor, the workshop with the stockroom door, the back
        // door from the alley; every door from both faces is added by DoorViews.
        static readonly (string name, Vector3 eye, Vector3 euler, string open, float angle)[] Places =
        {
            ("art_corridor_north", new Vector3(4.4f, 1.65f, 7.45f), new Vector3(6f, 0f, 0f), null, 0f),
            ("art_corridor_south", new Vector3(4.4f, 1.65f, 13.0f), new Vector3(6f, 180f, 0f), null, 0f),
            ("art_corridor_back_door_open", new Vector3(4.6f, 1.65f, 11.6f), new Vector3(6f, -10f, 0f), "Doors/Back Door", 90f),
            ("art_workshop_stockroom", new Vector3(6.2f, 1.65f, 7.3f), new Vector3(8f, 30f, 0f), null, 0f),
            ("art_workshop_readers", new Vector3(7.9f, 1.4f, 8.6f), new Vector3(10f, 35f, 0f), null, 0f),
            ("art_alley_back_door", new Vector3(4.4f, 1.65f, 16.6f), new Vector3(4f, 180f, 0f), null, 0f),
            ("art_staff_room_door_open", new Vector3(2.0f, 1.65f, 12.4f), new Vector3(8f, 45f, 0f), "Doors/Staff Room Door", 90f),
            ("art_reader_a_corridor_close", new Vector3(5.03f, 1.15f, 7.65f), new Vector3(14f, 180f, 0f), null, 0f),
            ("art_reader_b_corridor_close", new Vector3(4.15f, 1.15f, 11.39f), new Vector3(14f, -90f, 0f), null, 0f),
        };

        // Each door of the refit file, both faces, from 2.5 m on the doorway's axis (or as near as the room allows, then
        // stepped along the wall to keep 2.5 m to the door), eye 1.65 m, looking at the leaf's centre at 1.2 m; and its leaf
        // open, seen from the side it is pushed from.
        static IEnumerable<(string name, Vector3 eye, Vector3 euler, string open, float angle)> DoorViews()
        {
            Physics.SyncTransforms();
            foreach (DoorRefit.Entry e in DoorRefit.Doors)
            {
                Vector3 across = e.Rotation * Vector3.forward, along = e.Rotation * Vector3.right;
                Vector3 centre = e.World(new Vector3(0.53f, 1.2f, 0f));
                string slug = e.name.Replace(" Door", "").Replace(" ", "").ToLowerInvariant();
                foreach (float side in new[] { 1f, -1f })
                {
                    string room = (side > 0f ? e.stopSide : e.opensInto).Replace(" ", "").ToLowerInvariant();
                    Vector3 eye = Stand(centre, across * side, along, 2.5f);
                    yield return ($"art_door_{slug}_{room}", eye, Look(eye, centre), null, 0f);
                    if (side > 0f) yield return ($"art_door_{slug}_{room}_open", eye, Look(eye, centre), e.Path, e.openAngle);
                }
            }
        }

        static Vector3 Stand(Vector3 centre, Vector3 normal, Vector3 along, float distance)
        {
            Vector3 eyeLevel = new Vector3(centre.x, centre.y + 0.45f, centre.z);
            float free = distance;
            foreach (float drop in new[] { 0f, 0.75f })
            {
                Vector3 from = eyeLevel + normal * 0.15f - Vector3.up * drop;
                if (Physics.Raycast(from, normal, out RaycastHit hit, distance, ~0, QueryTriggerInteraction.Ignore)) free = Mathf.Min(free, hit.distance - 0.3f);
            }

            free = Mathf.Max(0.6f, Mathf.Min(free, distance));
            if (free >= distance - 0.01f) return eyeLevel + normal * distance;
            float sideways = Mathf.Sqrt(distance * distance - free * free);
            foreach (float sign in new[] { 1f, -1f })
            {
                Vector3 at = eyeLevel + normal * free;
                Vector3 dir = along * sign;
                float room = Physics.Raycast(at, dir, out RaycastHit h, sideways + 0.3f, ~0, QueryTriggerInteraction.Ignore) ? h.distance - 0.3f : sideways;
                if (room >= sideways * 0.6f) return at + dir * Mathf.Min(room, sideways);
            }

            return eyeLevel + normal * free;
        }

        static Vector3 Look(Vector3 eye, Vector3 target)
        {
            Vector3 e = Quaternion.LookRotation(target - eye).eulerAngles;
            return new Vector3(e.x, e.y, 0f);
        }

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
                var all = new List<(string name, Vector3 eye, Vector3 euler, string open, float angle)>(Views);
                all.AddRange(Places);
                all.AddRange(DoorViews());
                foreach (var view in all)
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
