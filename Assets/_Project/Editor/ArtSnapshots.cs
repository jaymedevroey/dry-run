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

        // Batch 08 tools and gear where the player meets them (GearPass rows): the level 1 card on the staff room counter,
        // the night guard's torch and belt card (the guard is there at night only); and the whole kit on the workshop
        // bench, placed for the shot only (Kit).
        static readonly (string name, Vector3 eye, Vector3 euler, float fov, bool nightOnly)[] ToolViews =
        {
            ("tools_bench_kit", new Vector3(6.9f, 1.75f, 8.3f), new Vector3(30f, 90f, 0f), 55f, false),
            ("tools_bench_close", new Vector3(8.85f, 1.45f, 8.25f), new Vector3(52f, 90f, 0f), 62f, false),
            ("tools_bench_crowbar_claw", new Vector3(9.37f, 1.15f, 7.75f), new Vector3(33f, 62f, 0f), 35f, false),
            ("tools_bench_crowbar_chisel", new Vector3(9.37f, 1.1f, 8.6f), new Vector3(31f, 123f, 0f), 35f, false),
            ("tools_bench_drill", new Vector3(9.0f, 1.2f, 7.85f), new Vector3(25f, 115f, 0f), 45f, false),
            ("tools_bench_lockpick", new Vector3(9.2f, 1.15f, 8.3f), new Vector3(44f, 61f, 0f), 35f, false),
            ("tools_bench_cutter", new Vector3(9.2f, 1.1f, 8.25f), new Vector3(33f, 130f, 0f), 35f, false),
            ("tools_card_l1_counter", new Vector3(2.0f, 1.55f, 13.4f), new Vector3(35f, 180f, 0f), 60f, false),
            ("tools_card_l1_counter_close", new Vector3(2.0f, 1.2f, 12.95f), new Vector3(27f, 180f, 0f), 45f, false),
            ("tools_guard_torch", new Vector3(5.35f, 1.65f, 2.9f), new Vector3(4f, 195f, 0f), 50f, true),
            ("tools_guard_torch_close", new Vector3(5.15f, 1.62f, 2.25f), new Vector3(2f, 190f, 0f), 40f, true),
            ("tools_guard_belt_card", new Vector3(5.2f, 1.2f, 0.3f), new Vector3(10f, -12f, 0f), 50f, true),
        };

        // The kit as a crew lays it out on the workshop bench (top 0.9 m, x 9.2 to 9.9, z 7.3 to 9.2) with the bags on the
        // floor in front of it: each model resting on its lowest point (metrics.json bounds), at rest.
        static readonly (string model, Vector3 at, float yaw)[] Kit =
        {
            ("SM_Tool_Drill_Mag_A", new Vector3(9.52f, 0.9f, 7.6f), -90f),
            ("SM_Tool_Drill_Bits_A", new Vector3(9.38f, 0.9f, 7.84f), 0f),
            ("SM_Tool_Crowbar_A", new Vector3(9.62f, 0.9191f, 7.9f), 0f),
            ("SM_Tool_GlassCutter_A", new Vector3(9.42f, 0.9f, 7.98f), 0f),
            ("SM_Tool_LockPick_Set", new Vector3(9.42f, 0.9f, 8.42f), 0f),
            ("SM_Gear_Torch_A", new Vector3(9.55f, 0.9127f, 8.66f), 90f),
            ("SM_Tool_KeyCard_L1", new Vector3(9.3f, 0.9039f, 8.82f), 90f),
            ("SM_Tool_KeyCard_L2", new Vector3(9.45f, 0.909f, 9.08f), 0f),
            ("SM_Gear_Bag_Folded", new Vector3(8.15f, 0.0039f, 9.25f), 0f),
            // Batch 08b's open and full bags rest on their body at 0 (the folded bag, batch 08's, 3.9 mm below).
            ("SM_Gear_Bag_Open", new Vector3(8.6f, 0f, 7.75f), 0f),
            ("SM_Gear_Bag_Full", new Vector3(8.6f, 0f, 8.85f), 0f),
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

        // The tool views only (CaptureTools) or as part of Capture.
        public static void CaptureTools()
        {
            MethodInfo apply = typeof(LevelSnapshot).GetMethod("ApplyPhase", Private);
            MethodInfo shot = typeof(LevelSnapshot).GetMethod("Shot", Private);
            if (apply == null || shot == null) throw new InvalidOperationException("LevelSnapshot.ApplyPhase or Shot not found");
            ToolShots(apply, shot);
            System.IO.File.Delete("Builds/Snapshots/warmup.jpg");
            Debug.Log("[DryRun] Tool snapshots written to Builds/Snapshots");
        }

        // Each phase from a freshly opened scene, so the tool views never switch phase in a scene.
        static void ToolShots(MethodInfo apply, MethodInfo shot)
        {
            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
                Transform level = GameObject.Find("Level").transform;
                var kit = new GameObject("Snapshot Kit").transform;
                kit.SetParent(level, false);
                var problems = new List<string>();
                foreach (var item in Kit) GearPass.Instantiate(item.model, kit, item.at, Quaternion.Euler(0f, item.yaw, 0f), false, problems);
                foreach (string problem in problems) Debug.LogError("[DryRun] " + problem);
                // The phase twice around a first render: the reflection probes take their phase's cubemaps only before
                // the first render after opening (assigned later, the metals kept the other phase's: black steel by day),
                // and the probe volume picks its scenario only after that render has registered its baking set (applied
                // before it, the night came out with the day's light probes). Both seen 27-11-2026.
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                foreach (var view in ToolViews)
                {
                    if (view.nightOnly && phase == LevelPhase.Day) continue;
                    // The bench shots show the kit, not the day staff working at the bench.
                    var hidden = new List<GameObject>();
                    if (view.name.StartsWith("tools_bench", StringComparison.Ordinal))
                        foreach (Civilian person in UnityEngine.Object.FindObjectsByType<Civilian>(FindObjectsSortMode.None))
                        {
                            hidden.Add(person.gameObject);
                            person.gameObject.SetActive(false);
                        }

                    shot.Invoke(null, new object[] { (phase == LevelPhase.Day ? "day_" : "night_") + view.name, view.eye, view.euler, 0f, view.fov });
                    foreach (GameObject person in hidden) person.SetActive(true);
                }

                UnityEngine.Object.DestroyImmediate(kit.gameObject);
            }
        }

        // Batch 04 (security devices and fittings) in the states play shows, into Builds/Snapshots/sec_*.jpg. Edit mode
        // runs no Practical or FuseBoxPose, so each state is set here as the game sets it: power on or cut (mains and
        // standby practicals, the camera beams, the fuse box pose), the loud alarm's strobe on its lit phase. "torch":
        // a hand torch at the eye, a stand-in (the player's torch is GDD 12 question 2), for the views a player can only
        // read by torchlight.
        static readonly (string name, LevelPhase phase, bool power, bool strobe, bool torch, Vector3 eye, Vector3 target, float fov)[] SecurityViews =
        {
            ("sec_fusebox_2m5_I_night", LevelPhase.Night, true, false, false, new Vector3(7.4f, -0.95f, 11.3f), new Vector3(9.85f, -1.1f, 11.3f), 60f),
            ("sec_fusebox_2m5_O_night", LevelPhase.Night, false, false, false, new Vector3(7.4f, -0.95f, 11.3f), new Vector3(9.85f, -1.1f, 11.3f), 60f),
            ("sec_fusebox_2m5_I_night_torch", LevelPhase.Night, true, false, true, new Vector3(7.4f, -0.95f, 11.3f), new Vector3(9.85f, -1.1f, 11.3f), 60f),
            ("sec_fusebox_2m5_O_night_torch", LevelPhase.Night, false, false, true, new Vector3(7.4f, -0.95f, 11.3f), new Vector3(9.85f, -1.1f, 11.3f), 60f),
            ("sec_fusebox_0m4_I_night_torch", LevelPhase.Night, true, false, true, new Vector3(9.4f, -0.92f, 11.45f), new Vector3(9.8f, -0.92f, 11.5175f), 60f),
            ("sec_fusebox_0m4_O_night_torch", LevelPhase.Night, false, false, true, new Vector3(9.4f, -0.92f, 11.45f), new Vector3(9.8f, -0.92f, 11.5175f), 60f),
            ("sec_showroom_mains_on_night", LevelPhase.Night, true, false, false, new Vector3(5f, 1.65f, 0.6f), new Vector3(5f, 1.2f, 6f), 75f),
            ("sec_showroom_mains_cut_night", LevelPhase.Night, false, false, false, new Vector3(5f, 1.65f, 0.6f), new Vector3(5f, 1.2f, 6f), 75f),
            ("sec_alarm_panel_night_torch", LevelPhase.Night, true, false, true, new Vector3(8.6f, -0.95f, 11.9f), new Vector3(9.85f, -1.3f, 12.0f), 55f),
            ("sec_alarm_panel_day", LevelPhase.Day, true, false, false, new Vector3(8.6f, -0.95f, 11.9f), new Vector3(9.85f, -1.3f, 12.0f), 55f),
            ("sec_camera_showroom_below_day", LevelPhase.Day, true, false, false, new Vector3(8.5f, 1.65f, 5.4f), new Vector3(9.5f, 2.72f, 6.45f), 45f),
            ("sec_camera_showroom_below_night", LevelPhase.Night, true, false, false, new Vector3(8.5f, 1.65f, 5.4f), new Vector3(9.5f, 2.72f, 6.45f), 45f),
            ("sec_bellbox_street_day", LevelPhase.Day, true, false, false, new Vector3(8.5f, 1.65f, -8.5f), new Vector3(8.5f, 2.6f, -0.1f), 45f),
            ("sec_bellbox_street_strobe_night", LevelPhase.Night, true, true, false, new Vector3(8.5f, 1.65f, -8.5f), new Vector3(8.5f, 2.6f, -0.1f), 45f),
            ("sec_bellbox_street_quiet_night", LevelPhase.Night, true, false, false, new Vector3(8.5f, 1.65f, -8.5f), new Vector3(8.5f, 2.6f, -0.1f), 45f),
            ("sec_exit_sign_front_night", LevelPhase.Night, true, false, false, new Vector3(5f, 1.65f, 3.2f), new Vector3(5f, 2.35f, 0.1f), 45f),
            ("sec_exit_sign_front_close_night", LevelPhase.Night, true, false, false, new Vector3(5f, 1.9f, 1.4f), new Vector3(5f, 2.35f, 0.1f), 35f),
            ("sec_glassbreak_west_street_day", LevelPhase.Day, true, false, false, new Vector3(1.2f, 1.65f, -1.6f), new Vector3(0.96f, 1.75f, 0.84f), 35f),
            ("sec_contact_window_night_torch", LevelPhase.Night, true, false, true, new Vector3(8.1f, -0.9f, 13.2f), new Vector3(8.84f, -0.7f, 13.96f), 50f),
            ("sec_contact_hatch_day", LevelPhase.Day, true, false, false, new Vector3(1.6f, 1.65f, 12.4f), new Vector3(1.25f, 3.0f, 13.05f), 55f),
            ("sec_corridor_battens_day", LevelPhase.Day, true, false, false, new Vector3(4.4f, 1.65f, 7.5f), new Vector3(4.4f, 2.6f, 12f), 70f),
        };

        public static void CaptureSecurity()
        {
            MethodInfo apply = typeof(LevelSnapshot).GetMethod("ApplyPhase", Private);
            MethodInfo shot = typeof(LevelSnapshot).GetMethod("Shot", Private);
            if (apply == null || shot == null) throw new InvalidOperationException("LevelSnapshot.ApplyPhase or Shot not found");
            foreach (LevelPhase phase in new[] { LevelPhase.Night, LevelPhase.Day })
            {
                EditorSceneManager.OpenScene(JewellerBuilder.ScenePath);
                Transform level = GameObject.Find("Level").transform;
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                apply.Invoke(null, new object[] { level, phase });
                shot.Invoke(null, new object[] { "warmup", new Vector3(5f, 40f, 5f), new Vector3(90f, 0f, 0f), 11f, 75f });
                foreach (var view in SecurityViews)
                {
                    if (view.phase != phase) continue;
                    ShowState(level, phase, view.power, view.strobe);
                    GameObject torch = null;
                    if (view.torch)
                    {
                        torch = new GameObject("Snapshot Torch");
                        Light light = torch.AddComponent<Light>();
                        light.type = LightType.Spot;
                        light.spotAngle = 40f;
                        light.innerSpotAngle = 18f;
                        light.range = 8f;
                        light.intensity = 3f;
                        light.color = new Color(1f, 0.96f, 0.9f);
                        torch.transform.SetPositionAndRotation(view.eye + new Vector3(0f, -0.25f, 0f), Quaternion.LookRotation(view.target - view.eye));
                    }

                    shot.Invoke(null, new object[] { view.name, view.eye, Look(view.eye, view.target), 0f, view.fov });
                    if (torch != null) UnityEngine.Object.DestroyImmediate(torch);
                }

                ShowState(level, phase, true, false);
            }

            System.IO.File.Delete("Builds/Snapshots/warmup.jpg");
            Debug.Log("[DryRun] Security snapshots written to Builds/Snapshots");
        }

        // The building's state as the practicals, cameras and fuse box show it at runtime (Practical.Refresh, SecurityCamera,
        // FuseBoxPose), set by hand for an edit-mode render.
        static void ShowState(Transform level, LevelPhase phase, bool power, bool strobe)
        {
            bool day = phase == LevelPhase.Day;
            foreach (Practical p in level.GetComponentsInChildren<Practical>(true))
            {
                bool lit;
                switch (p.kind)
                {
                    case Practical.Kind.Mains: lit = power && (day ? p.day : p.night); break;
                    case Practical.Kind.ExitSign: lit = true; break;
                    case Practical.Kind.Strobe: lit = strobe; break;
                    case Practical.Kind.PoliceBar: lit = false; break;
                    case Practical.Kind.CameraLed: lit = power && p.securityCamera != null && p.securityCamera.enabled; break;
                    default: lit = power; break;
                }

                foreach (Light light in p.lights) if (light != null) light.enabled = lit;
                Material want = lit ? p.onMaterial : p.offMaterial;
                foreach (Renderer r in p.emitters)
                {
                    if (r == null || want == null) continue;
                    Material[] m = r.sharedMaterials;
                    for (int i = 0; i < m.Length; i++)
                        if (m.Length == 1 || m[i] == p.onMaterial || m[i] == p.offMaterial) m[i] = want;
                    r.sharedMaterials = m;
                }
            }

            foreach (SecurityCamera camera in level.GetComponentsInChildren<SecurityCamera>(true))
                if (camera.beam != null) camera.beam.enabled = power && !day;
            foreach (DryRun.Art.FuseBoxPose pose in level.GetComponentsInChildren<DryRun.Art.FuseBoxPose>(true)) pose.Snap(power);
        }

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

            apply.Invoke(null, new object[] { level, LevelPhase.Night });
            ToolShots(apply, shot);
            System.IO.File.Delete("Builds/Snapshots/warmup.jpg");
            Debug.Log("[DryRun] Art snapshots written to Builds/Snapshots");
        }
    }
}
